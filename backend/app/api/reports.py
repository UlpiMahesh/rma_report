from io import BytesIO
from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from typing import Optional
import pandas as pd
from app.services.rma_service import require_data, apply_filters

router = APIRouter()
class Filters(BaseModel):
    market: Optional[str] = None
    dm: Optional[str] = None
    store_name: Optional[str] = None
    serial: Optional[str] = None
    age_bucket: Optional[str] = None
    age_buckets: Optional[str] = None
    min_age: Optional[int] = Field(default=None, ge=0)
    max_age: Optional[int] = Field(default=None, ge=0)

@router.get("/details")
def details(market=None, dm=None, store=None, serial=None, age_bucket=None,
            min_age: Optional[int]=None, max_age: Optional[int]=None,
            age_buckets: Optional[str]=None, page: int=1, page_size: int=25, sort_by: str="age", sort_order: str="desc"):

    try: df = require_data()
    except RuntimeError as exc: raise HTTPException(status_code=503, detail=str(exc))
    if page < 1 or page_size < 1 or page_size > 500: raise HTTPException(status_code=400, detail="Invalid pagination.")
    if min_age is not None and min_age < 0 or max_age is not None and max_age < 0:
        raise HTTPException(status_code=400, detail="Age cannot be negative.")
    params = Filters(market=market, dm=dm, store_name=store, serial=serial,
                     age_bucket=age_bucket, age_buckets=age_buckets, min_age=min_age, max_age=max_age)
    out = apply_filters(df, params)
    allowed = {"market","dm","store_name","item","item_desc","serial","age"}
    if sort_by not in allowed: sort_by = "age"
    out = out.sort_values(sort_by, ascending=(sort_order.lower()=="asc"), kind="stable")
    total = len(out)
    cols = ["market","dm","store_name","item","item_desc","serial","age"]
    chunk = out[cols].iloc[(page-1)*page_size:page*page_size]
    # Each dropdown's options are calculated using every OTHER active filter.
    # This makes the filter controls cascade in both directions.
    option_filters = {}
    for field, column in (("market", "market"), ("dm", "dm"), ("store", "store_name")):
        option_params = params.model_copy(update={field if field != "store" else "store_name": None})
        option_df = apply_filters(df, option_params)
        option_filters[{"market": "markets", "dm": "dms", "store": "stores"}[field]] = sorted(
            str(x) for x in option_df[column].dropna().unique() if str(x).strip()
        )
    return {"total": total, "page": page, "page_size": page_size,
            "pages": (total + page_size - 1)//page_size,
            "results": chunk.where(pd.notna(chunk), None).to_dict(orient="records"),
            "filters": option_filters}

@router.get("/export")
def export(mode: str="filtered", market=None, dm=None, store=None, serial=None,
           age_bucket=None, age_buckets: Optional[str]=None, min_age: Optional[int]=None, max_age: Optional[int]=None):
    try: df = require_data()
    except RuntimeError as exc: raise HTTPException(status_code=503, detail=str(exc))
    if mode not in ("filtered","all"): raise HTTPException(status_code=400, detail="mode must be filtered or all.")
    params = Filters(market=market, dm=dm, store_name=store, serial=serial,
                     age_bucket=age_bucket, age_buckets=age_buckets, min_age=min_age, max_age=max_age)
    out = apply_filters(df, params) if mode == "filtered" else df[df.rma.eq("")]
    out = out[["market","dm","store_name","item","item_desc","serial","age"]].rename(columns={
        "market":"Market","dm":"DM","store_name":"Store Name","item":"Item",
        "item_desc":"Item Description","serial":"Serial","age":"Age"})
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        out.to_excel(writer, index=False, sheet_name="Blank RMA Devices")
    buffer.seek(0)
    return StreamingResponse(buffer, media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="rma_{mode}_report.xlsx"'})

@router.get("/copy")
def copy_filtered(market=None, dm=None, store=None, serial=None, age_bucket=None,
                 age_buckets: Optional[str]=None, min_age: Optional[int]=None, max_age: Optional[int]=None):
    try: df = require_data()
    except RuntimeError as exc: raise HTTPException(status_code=503, detail=str(exc))
    params = Filters(market=market, dm=dm, store_name=store, serial=serial,
                     age_bucket=age_bucket, age_buckets=age_buckets, min_age=min_age, max_age=max_age)
    out = apply_filters(df, params)[["market","dm","store_name","item","item_desc","serial","age"]]
    return {"results": out.where(pd.notna(out), None).to_dict(orient="records"), "total": len(out)}

from fastapi import APIRouter, HTTPException, Query
from app.services.rma_service import require_data

router = APIRouter()

@router.get("/search")
def search(serial: str = Query(..., min_length=1, max_length=100)):
    try: df = require_data()
    except RuntimeError as exc: raise HTTPException(status_code=503, detail=str(exc))
    result = df[df["serial"].str.casefold() == serial.strip().casefold()]
    records = result[["market","dm","store_name","item","item_desc","serial","rma","age"]]
    return {"count": len(records), "results": records.where(records.notna(), None).to_dict(orient="records")}

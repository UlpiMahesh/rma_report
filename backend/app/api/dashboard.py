from fastapi import APIRouter, HTTPException
import pandas as pd
from app.services.data_manager import store
from app.services.rma_service import require_data, blank_mask

router = APIRouter()

@router.get("/dashboard")
def dashboard():
    try: df = require_data()
    except RuntimeError as exc: raise HTTPException(status_code=503, detail=str(exc))
    blank = blank_mask(df)
    target = blank & (df.age > 10) & (df.age <= 30)
    over_30 = blank & (df.age > 30)
    recent = blank & (df.age >= 0) & (df.age <= 10)
    dm_summary = (
        df.loc[target].groupby("dm", dropna=False).size()
        .sort_values(ascending=False)
    )
    dm_rows = [
        {"dm": str(name) if pd.notna(name) and str(name).strip() else "Unassigned DM",
         "devices": int(count)}
        for name, count in dm_summary.items()
    ]
    return {
        "total_devices": int(len(df)),
        "blank_rma": int(blank.sum()),
        "blank_rma_0_10": int(recent.sum()),
        "blank_rma_10_30": int(target.sum()),
        "blank_rma_over_30": int(over_30.sum()),
        "dm_10_30": dm_rows,
        "report": store.meta()
    }

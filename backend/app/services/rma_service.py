import pandas as pd
from app.services.data_manager import store

def require_data():
    df = store.active()
    if df is None:
        raise RuntimeError("No report has been published yet. Ask an administrator to upload and publish a report.")
    return df

def blank_mask(df):
    return df["rma"].fillna("").astype(str).str.strip().eq("")

def apply_filters(df, params):
    out = df.loc[blank_mask(df)].copy()
    for field in ("market", "dm", "store_name"):
        value = getattr(params, field, None)
        if value:
            if field == "dm" and value.strip().casefold() == "unassigned dm":
                out = out[out[field].fillna("").astype(str).str.strip().eq("")]
            else:
                out = out[out[field].str.casefold() == value.casefold()]
    if getattr(params, "serial", None):
        out = out[out["serial"].str.contains(params.serial.strip(), case=False, na=False)]
    selected = getattr(params, "age_buckets", None)
    buckets = [x.strip() for x in selected.split(",") if x.strip()] if selected else []
    bucket = getattr(params, "age_bucket", None)
    if bucket and not buckets:
        buckets = [bucket]
    if buckets:
        mask = pd.Series(False, index=out.index)
        for item in buckets:
            if item == "0-10": mask |= (out.age >= 0) & (out.age <= 10)
            elif item == "10-30": mask |= (out.age > 10) & (out.age <= 30)
            elif item == "0-30": mask |= (out.age >= 0) & (out.age <= 30)
            elif item == "30+": mask |= (out.age > 30)
        out = out[mask]
    min_age = getattr(params, "min_age", None)
    max_age = getattr(params, "max_age", None)
    if min_age is not None: out = out[out.age >= min_age]
    if max_age is not None: out = out[out.age <= max_age]
    return out

def public_records(df):
    cols = ["market", "dm", "store_name", "item", "item_desc", "serial", "rma", "age"]
    return df[cols].where(pd.notna(df[cols]), None).to_dict(orient="records")

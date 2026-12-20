from io import BytesIO
from datetime import datetime, date
import pandas as pd

REQUIRED = ["market", "dm", "store_name", "item", "item_desc", "serial", "rma", "age"]
ALIASES = {
    "market": ["market"],
    "dm": ["dm"],
    "store_name": ["store name", "store_name", "storename"],
    "item": ["item", "sku"],
    "item_desc": ["itmdesc", "item desc", "item description", "item_desc"],
    "serial": ["serial", "serial number", "serial_number"],
    "rma": ["rma"],
    "age": ["age"],
}
DISPLAY = {
    "market": "Market", "dm": "DM", "store_name": "Store Name",
    "item": "Item", "item_desc": "Item Description",
    "serial": "Serial", "age": "Age"
}

def _norm(value):
    return " ".join(str(value).strip().lower().replace("_", " ").split())

def _is_candidate(columns):
    normalized = {_norm(c) for c in columns if not str(c).startswith("Unnamed")}
    for key, aliases in ALIASES.items():
        if not any(_norm(a) in normalized for a in aliases):
            return False
    return True

def process_workbook(filename: str, content: bytes):
    if not filename.lower().endswith((".xls", ".xlsx")):
        raise ValueError("Upload an .xls or .xlsx workbook.")
    try:
        book = pd.ExcelFile(BytesIO(content))
    except Exception as exc:
        raise ValueError("Could not read this workbook. Check that it is a valid Excel file.") from exc

    chosen = None
    raw = None
    for sheet in book.sheet_names:
        # Read headers as data to tolerate title rows above the real header.
        try:
            probe = pd.read_excel(BytesIO(content), sheet_name=sheet, header=None, nrows=12)
        except Exception:
            continue
        header_idx = None
        for idx, row in probe.iterrows():
            if _is_candidate(row.tolist()):
                header_idx = idx
                break
        if header_idx is not None:
            raw = pd.read_excel(BytesIO(content), sheet_name=sheet, header=header_idx, dtype=str)
            chosen = sheet
            break
    if raw is None:
        raise ValueError("No worksheet contains all required columns: MARKET, DM, Store Name, item, itmdesc, serial, RMA, age.")

    mapping = {}
    for col in raw.columns:
        n = _norm(col)
        for key, aliases in ALIASES.items():
            if n in [_norm(a) for a in aliases]:
                mapping[key] = col
                break
    missing = [k for k in REQUIRED if k not in mapping]
    if missing:
        raise ValueError("Missing required fields: " + ", ".join(missing))

    df = pd.DataFrame({key: raw[col] for key, col in mapping.items()})
    for col in ["market", "dm", "store_name", "item", "item_desc", "serial", "rma"]:
        df[col] = df[col].fillna("").astype(str).str.strip()
        df[col] = df[col].replace({"nan": "", "None": ""})
    df["age"] = pd.to_numeric(df["age"], errors="coerce")
    df = df.dropna(how="all", subset=REQUIRED).copy()
    df = df[df["serial"].astype(str).str.strip() != ""].copy()
    invalid_age = int(df["age"].isna().sum())
    df["age"] = df["age"].fillna(-1).astype(int)
    df["rma_blank"] = df["rma"].eq("")
    duplicate_rows = int(df.duplicated(subset=["serial"], keep=False).sum())
    # Count unique serials duplicated, not all repeated rows.
    duplicate_serials = int(df.loc[df.duplicated("serial", keep=False), "serial"].nunique())
    df = df.reset_index(drop=True)
    meta = {
        "filename": filename,
        "sheet": chosen,
        "total_records": int(len(df)),
        "invalid_age_records": invalid_age,
        "duplicate_rows": duplicate_rows,
        "duplicate_serials": duplicate_serials,
        "blank_rma": int(df["rma_blank"].sum()),
        "blank_rma_10_30": int((df["rma_blank"] & (df["age"] > 10) & (df["age"] <= 30)).sum()),
        "processed_at": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    return df, meta

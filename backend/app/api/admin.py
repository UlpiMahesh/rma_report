from fastapi import APIRouter, UploadFile, File, Header, HTTPException
from app.core.config import settings
from app.services.excel_processor import process_workbook
from app.services.data_manager import store
from app.services.storage import storage, restore_published_report

router = APIRouter()

def check_admin(x_admin_token):
    # Prototype safeguard. Configure ADMIN_TOKEN in the backend environment.
    if settings.admin_token and x_admin_token != settings.admin_token:
        raise HTTPException(status_code=401, detail="Administrator authorization failed.")
    if not settings.admin_token:
        raise HTTPException(status_code=503, detail="Admin upload is disabled until ADMIN_TOKEN is configured.")

@router.post("/upload")
async def upload(file: UploadFile = File(...), x_admin_token: str = Header(default="")):
    check_admin(x_admin_token)
    limit = settings.max_upload_mb * 1024 * 1024
    content = await file.read(limit + 1)
    if len(content) > limit:
        raise HTTPException(status_code=413, detail=f"File exceeds {settings.max_upload_mb} MB.")
    try:
        df, meta = process_workbook(file.filename or "upload.xlsx", content)
        store.set_pending(df, meta, raw=(file.filename or "upload.xlsx", content))
        preview = df[["market","dm","store_name","item","item_desc","serial","rma","age"]].head(10)
        meta["preview"] = preview.where(preview.notna(), None).to_dict(orient="records")
        return {"message": "Upload validated. Review the preview and publish when ready.", "report": meta}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@router.get("/preview")
def preview(x_admin_token: str = Header(default="")):
    check_admin(x_admin_token)
    df, meta = store.pending(), store.meta(pending=True)
    if df is None:
        raise HTTPException(status_code=404, detail="No pending upload.")
    records = df[["market","dm","store_name","item","item_desc","serial","rma","age"]].head(20)
    return {"report": meta, "preview": records.where(records.notna(), None).to_dict(orient="records")}

@router.post("/publish")
def publish(x_admin_token: str = Header(default="")):
    check_admin(x_admin_token)
    try:
        meta = store.publish()
        raw = store.active_raw()
        saved = bool(raw) and storage.save(raw[0], raw[1], meta)
        if saved:
            message = "Report published and saved. It will survive server restarts."
        elif storage.enabled:
            message = "Report published, but saving to permanent storage failed. It will be lost if the server restarts. Check the backend logs."
        else:
            message = "Report published. Permanent storage is not configured, so it will be lost if the server restarts."
        return {"message": message, "report": meta, "persistent": saved}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

@router.get("/status")
def status():
    restore_published_report(store)
    return {"published": store.is_ready(), "report": store.meta(), "persistent_storage": storage.enabled}

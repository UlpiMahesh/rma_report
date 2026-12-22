"""Optional persistent copy of the published report (Cloudflare R2 / any S3-compatible bucket).

Render's free tier forgets everything in memory when the service sleeps or restarts, so on Publish the
original workbook is also saved to a private bucket and re-read on startup. If the R2_* variables are not
set (for example on a laptop), storage is disabled and the app behaves exactly as before.
"""
import json
import logging
import os
import time

log = logging.getLogger("rma.storage")

REPORT_KEY = "active/report.bin"
META_KEY = "active/meta.json"


class Storage:
    def __init__(self):
        self.account = os.getenv("R2_ACCOUNT_ID", "").strip()
        self.key_id = os.getenv("R2_ACCESS_KEY_ID", "").strip()
        self.secret = os.getenv("R2_SECRET_ACCESS_KEY", "").strip()
        self.bucket = os.getenv("R2_BUCKET", "").strip()
        self.enabled = all([self.account, self.key_id, self.secret, self.bucket])
        self._client_obj = None
        self._last_restore_try = 0.0

    def _client(self):
        if self._client_obj is None:
            import boto3
            self._client_obj = boto3.client(
                "s3",
                endpoint_url=f"https://{self.account}.r2.cloudflarestorage.com",
                aws_access_key_id=self.key_id,
                aws_secret_access_key=self.secret,
                region_name="auto",
            )
        return self._client_obj

    def save(self, filename: str, content: bytes, meta: dict) -> bool:
        """Save the published workbook. The meta file is written last and acts as the commit marker."""
        if not self.enabled:
            return False
        try:
            c = self._client()
            c.put_object(Bucket=self.bucket, Key=REPORT_KEY, Body=content)
            payload = json.dumps({"filename": filename, "meta": meta}).encode("utf-8")
            c.put_object(Bucket=self.bucket, Key=META_KEY, Body=payload, ContentType="application/json")
            return True
        except Exception:
            log.exception("Could not save the published report to storage.")
            return False

    def load(self):
        """Return (filename, content, meta) or None when nothing is saved or storage is unavailable."""
        if not self.enabled:
            return None
        try:
            c = self._client()
            try:
                head = c.get_object(Bucket=self.bucket, Key=META_KEY)["Body"].read()
            except Exception as exc:  # no saved report yet
                if "NoSuchKey" in repr(exc) or "404" in repr(exc):
                    return None
                raise
            saved = json.loads(head.decode("utf-8"))
            content = c.get_object(Bucket=self.bucket, Key=REPORT_KEY)["Body"].read()
            return saved["filename"], content, saved["meta"]
        except Exception:
            log.exception("Could not read the saved report from storage.")
            return None


storage = Storage()


def restore_published_report(store, force=False) -> bool:
    """Load the saved report into memory if nothing is published yet. Safe to call repeatedly."""
    if store.is_ready() or not storage.enabled:
        return store.is_ready()
    now = time.monotonic()
    if not force and now - storage._last_restore_try < 30:
        return False
    storage._last_restore_try = now
    loaded = storage.load()
    if not loaded:
        return False
    filename, content, meta = loaded
    try:
        from app.services.excel_processor import process_workbook
        df, _fresh_meta = process_workbook(filename, content)
        store.load_active(df, meta, (filename, content))
        log.info("Restored published report %s from storage.", filename)
        return True
    except Exception:
        log.exception("Saved report could not be processed.")
        return False

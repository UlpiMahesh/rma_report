from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import admin, dashboard, devices, reports
from app.core.config import settings
from app.services.data_manager import store
from app.services.storage import restore_published_report

@asynccontextmanager
async def lifespan(_app):
    restore_published_report(store, force=True)
    yield

app = FastAPI(title="RMA Client Portal API", version="1.0.0",
              description="Excel-driven RMA reporting portal. No database.", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)
app.include_router(admin.router, prefix="/api/admin", tags=["Administration"])
app.include_router(dashboard.router, prefix="/api", tags=["Dashboard"])
app.include_router(devices.router, prefix="/api/devices", tags=["Devices"])
app.include_router(reports.router, prefix="/api/rma", tags=["RMA Reports"])

@app.get("/api/health")
def health():
    return {"status": "ok", "service": "rma-client-portal"}

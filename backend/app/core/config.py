import os
from pathlib import Path

from dotenv import load_dotenv

# Resolve backend/.env independent of the shell's current working directory.
BACKEND_ENV = Path(__file__).resolve().parents[2] / ".env"
load_dotenv(BACKEND_ENV)


class Settings:
    cors_origins = [
        value.strip()
        for value in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:5173,http://127.0.0.1:5173",
        ).split(",")
        if value.strip()
    ]
    admin_token = os.getenv("ADMIN_TOKEN", "")
    max_upload_mb = int(os.getenv("MAX_UPLOAD_MB", "25"))


settings = Settings()

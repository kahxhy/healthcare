"""
backend/app/core/config.py
--------------------------
Centralized environment-driven configuration for HealthCare AI.
Avoids hardcoding secrets, tokens, or external API keys.
"""

import os
import secrets
from pathlib import Path
from typing import List


def _load_dotenv_if_present() -> None:
    """Lightweight .env loader so no extra python-dotenv dependency is required."""
    env_path = Path(__file__).resolve().parents[2] / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


_load_dotenv_if_present()

BASE_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BASE_DIR.parent

APP_NAME: str = os.getenv("APP_NAME", "HealthCare AI")
APP_ENV: str = os.getenv("APP_ENV", "development")

DATABASE_URL: str = os.getenv(
    "DATABASE_URL",
    f"sqlite:///{(BASE_DIR / 'healthcare.db').as_posix()}",
)

# Ephemeral fallback secret for local dev if SECRET_KEY is not provided
_DEV_FALLBACK_SECRET = secrets.token_urlsafe(32)
SECRET_KEY: str = os.getenv("SECRET_KEY") or _DEV_FALLBACK_SECRET
JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "120"))

CORS_ORIGINS: List[str] = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173,http://localhost:8000,http://127.0.0.1:8000",
    ).split(",")
    if origin.strip()
]

UPLOAD_DIR: Path = Path(os.getenv("UPLOAD_DIR", str(BASE_DIR / "uploads")))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

MAX_UPLOAD_SIZE_MB: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "10"))
MAX_UPLOAD_SIZE_BYTES: int = MAX_UPLOAD_SIZE_MB * 1024 * 1024
REPORT_RETENTION_DAYS: int = int(os.getenv("REPORT_RETENTION_DAYS", "30"))

# Optional external LLM configuration (safe rule-based fallback used when unset)
OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip()

MEDICAL_DISCLAIMER: str = (
    "HealthCare AI is an educational healthcare assistance tool. It does not provide a "
    "confirmed medical diagnosis, replace a qualified healthcare professional, or prescribe "
    "treatment. Seek professional medical advice for health concerns. In an emergency, "
    "contact emergency services immediately (112 in India)."
)

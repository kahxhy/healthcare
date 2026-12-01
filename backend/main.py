"""
backend/main.py
---------------
Main FastAPI application entry point for HealthCare AI.
Configures CORS, creates SQLite/SQLAlchemy tables, mounts REST API routes,
and serves a built-in fallback web portal (or built React `web/dist` if present).
"""

import sys
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles

# Ensure monorepo root is on sys.path when launched from backend/ or root
BACKEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BACKEND_DIR.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.api.routes import router as api_router
from backend.app.core.config import APP_NAME, CORS_ORIGINS
from backend.app.core.database import Base, engine

# Create all database tables on startup
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=f"{APP_NAME} API",
    description=(
        "AI-Powered Healthcare Diagnosis Assistant Agent REST API. "
        "Provides preliminary educational health insights only — never a confirmed diagnosis."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)

WEB_DIST_DIR = PROJECT_ROOT / "web" / "dist"
BACKEND_PORTAL_FILE = BACKEND_DIR / "portal.html"

if WEB_DIST_DIR.exists() and (WEB_DIST_DIR / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=str(WEB_DIST_DIR / "assets")), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_react_spa(full_path: str):
        return FileResponse(str(WEB_DIST_DIR / "index.html"))
else:
    @app.get("/", include_in_schema=False)
    def serve_fallback_portal():
        if BACKEND_PORTAL_FILE.exists():
            return HTMLResponse(BACKEND_PORTAL_FILE.read_text(encoding="utf-8"))
        return {"message": "HealthCare AI API is running. Visit /docs for Swagger UI."}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)

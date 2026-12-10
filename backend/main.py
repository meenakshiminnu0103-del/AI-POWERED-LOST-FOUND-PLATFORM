"""FastAPI main application for FindIt - Smart Lost & Found Platform."""
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.api import (
    admin_routes,
    auth_routes,
    items_routes,
    matches_routes,
    notifications_routes,
    recovery_routes,
    verification_routes,
)
from backend.config import BASE_DIR, settings
from backend.models.database import init_db
from backend.services.seed_service import seed_demo_data_if_empty


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    seed_demo_data_if_empty(force_reset=False)
    yield


app = FastAPI(
    title="FindIt AI Lost & Found API",
    version="1.0.0",
    description="Multi-Agent LangGraph & FastAPI backend for FindIt Smart Lost & Found Platform.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.FRONTEND_ORIGIN, "http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/uploads", StaticFiles(directory=str(settings.UPLOAD_DIR)), name="uploads")

app.include_router(auth_routes.router)
app.include_router(items_routes.router)
app.include_router(matches_routes.router)
app.include_router(verification_routes.router)
app.include_router(recovery_routes.router)
app.include_router(notifications_routes.router)
app.include_router(admin_routes.router)


@app.get("/api/health")
def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "execution_mode": settings.execution_mode,
        "openai_configured": settings.is_openai_configured,
    }


# Serve compiled Vite SPA when dist/ is present (for Render / Docker production)
DIST_DIR = Path(BASE_DIR) / "dist"
if DIST_DIR.exists() and (DIST_DIR / "index.html").exists():
    assets_dir = DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path.startswith("uploads/"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = (DIST_DIR / full_path).resolve()
        if full_path and candidate.is_file() and str(candidate).startswith(str(DIST_DIR.resolve())):
            return FileResponse(candidate)
        return FileResponse(DIST_DIR / "index.html")

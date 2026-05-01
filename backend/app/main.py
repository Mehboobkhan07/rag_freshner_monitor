from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import (
    routes_alerts,
    routes_auth,
    routes_chat,
    routes_dashboard,
    routes_documents,
    routes_freshness,
    routes_reports,
)
from app.config import settings
from app.database import init_db


def allowed_origins() -> list[str]:
    origins = {
        settings.frontend_url,
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    }
    if settings.cors_origins:
        origins.update(
            origin.strip()
            for origin in settings.cors_origins.split(",")
            if origin.strip()
        )
    return sorted(origins)


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(title=settings.app_name, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def root():
    return {
        "name": settings.app_name,
        "status": "running",
        "docs": "/docs",
        "api": "/api",
    }


app.include_router(routes_auth.router, prefix="/api")
app.include_router(routes_documents.router, prefix="/api")
app.include_router(routes_freshness.router, prefix="/api")
app.include_router(routes_dashboard.router, prefix="/api")
app.include_router(routes_alerts.router, prefix="/api")
app.include_router(routes_reports.router, prefix="/api")
app.include_router(routes_chat.router, prefix="/api")

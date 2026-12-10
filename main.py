"""Combined single-server entrypoint (serves both FastAPI backend and built React frontend)."""

import os
import sys

ROOT_DIR = os.path.dirname(os.path.abspath(__file__))
BACKEND_DIR = os.path.join(ROOT_DIR, "backend")
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402
from fastapi.responses import FileResponse  # noqa: E402
from fastapi.staticfiles import StaticFiles  # noqa: E402

from app.main import get_dashboard_summary, health_check, lifespan  # noqa: E402
from app.routers import agents, alerts, assistance, auth, feed, logistics, saferoute, supply  # noqa: E402

app = FastAPI(
    title="SurakshaGrid API",
    description="AI-Powered Global Disaster Intelligence, Emergency Response & Supply Chain Coordination Platform",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(alerts.router)
app.include_router(feed.router)
app.include_router(saferoute.router)
app.include_router(assistance.router)
app.include_router(supply.router)
app.include_router(logistics.router)
app.include_router(agents.router)

app.get("/health")(health_check)
app.get("/api/v1/dashboard/summary")(get_dashboard_summary)

# Serve built React frontend when running as a combined single server
DIST_DIR = os.path.join(ROOT_DIR, "frontend", "dist")
if os.path.isdir(DIST_DIR):
    assets_dir = os.path.join(DIST_DIR, "assets")
    if os.path.isdir(assets_dir):
        app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        index_path = os.path.join(DIST_DIR, "index.html")
        return FileResponse(index_path)

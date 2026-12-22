"""FastAPI Application Entrypoint for Lantern 2.0."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)

from app.api.routes import router  # noqa: E402

app = FastAPI(
    title="Lantern 2.0 — Delivery Resilience Intelligence API",
    description=(
        "Disruption-aware delivery decision intelligence backend powered by a "
        "deterministic Python optimization core and optional AWS integrations."
    ),
    version="2.0.0",
)

allowed_origins = os.getenv(
    "LANTERN_CORS_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,http://localhost:4173,http://127.0.0.1:4173",
).split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in allowed_origins if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

FRONTEND_DIST_DIR = Path(__file__).resolve().parents[2] / "frontend" / "dist"
FRONTEND_ASSETS_DIR = FRONTEND_DIST_DIR / "assets"
FRONTEND_INDEX_FILE = FRONTEND_DIST_DIR / "index.html"

if FRONTEND_ASSETS_DIR.is_dir():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_ASSETS_DIR)), name="assets")


@app.get("/favicon.ico", include_in_schema=False)
def favicon() -> Response:
    return Response(status_code=204)


@app.get("/", include_in_schema=False)
def serve_root() -> Response:
    if FRONTEND_INDEX_FILE.is_file():
        return FileResponse(str(FRONTEND_INDEX_FILE))
    return JSONResponse(
        {
            "service": "lantern-2-backend",
            "status": "ok",
            "docs": "/docs",
            "health": "/api/health",
            "frontend_dev_url": "http://localhost:5173",
        }
    )

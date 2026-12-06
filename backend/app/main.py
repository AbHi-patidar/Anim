from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.config import CHARACTERS_DIR, RENDERS_DIR, ROOT_DIR, UPLOADS_DIR
from app.routers import assets, audio, characters, projects, render, system

app = FastAPI(title="Anim 3D Video Studio API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(system.router)
app.include_router(projects.router)
app.include_router(audio.router)
app.include_router(render.router)
app.include_router(assets.router)
app.include_router(characters.router)

app.mount("/media/renders", StaticFiles(directory=str(RENDERS_DIR)), name="renders")
app.mount("/media/uploads", StaticFiles(directory=str(UPLOADS_DIR)), name="uploads")
app.mount("/media/characters", StaticFiles(directory=str(CHARACTERS_DIR)), name="characters")


@app.get("/api/health")
def health() -> dict:
    return {"ok": True, "service": "anim-3d-studio"}


_FRONTEND_DIST = ROOT_DIR / "frontend" / "dist"
if _FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=str(_FRONTEND_DIST), html=True), name="frontend")

from __future__ import annotations

from typing import Optional
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from app.config import PROJECTS_DIR
from app.models.project import AspectRatio, Project, RenderJobStatus, VisualStyle, VoiceProvider
from app.services.colab_pack_service import build_colab_render_pack
from app.services.render_manager import render_manager

router = APIRouter(prefix="/api/render", tags=["render"])


class StartRenderRequest(BaseModel):
    project_id: str
    mode: str = "final"  # "draft" or "final"
    only_scene_index: Optional[int] = None
    force_rerender: bool = False


class AutoGenerateRequest(BaseModel):
    project_id: str
    script_text: str
    visual_style: VisualStyle = "toon_story"
    aspect_ratio: AspectRatio = "16:9"
    provider: VoiceProvider = "edge_tts"
    tts_voice: str = "en-US-ChristopherNeural"
    elevenlabs_voice_id: Optional[str] = None
    elevenlabs_api_key: Optional[str] = None
    gemini_api_key: Optional[str] = None
    mode: str = "draft"


@router.post("/start", response_model=RenderJobStatus)
def start_render(req: StartRenderRequest) -> RenderJobStatus:
    proj_file = PROJECTS_DIR / f"{req.project_id}.json"
    if not proj_file.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    project = Project.model_validate_json(proj_file.read_text(encoding="utf-8"))
    if not project.scenes:
        raise HTTPException(status_code=400, detail="Project has no scenes to render")
    return render_manager.start_render(
        project,
        mode=req.mode,
        only_scene_index=req.only_scene_index,
        force_rerender=req.force_rerender,
    )


@router.post("/auto-generate", response_model=RenderJobStatus)
def auto_generate_full_video(req: AutoGenerateRequest) -> RenderJobStatus:
    proj_file = PROJECTS_DIR / f"{req.project_id}.json"
    if not proj_file.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    project = Project.model_validate_json(proj_file.read_text(encoding="utf-8"))
    return render_manager.start_auto_generate(
        project=project,
        script_text=req.script_text,
        visual_style=req.visual_style,
        aspect_ratio=req.aspect_ratio,
        provider=req.provider,
        tts_voice=req.tts_voice,
        elevenlabs_voice_id=req.elevenlabs_voice_id,
        elevenlabs_api_key=req.elevenlabs_api_key,
        gemini_api_key=req.gemini_api_key,
        mode=req.mode,
    )


@router.get("/jobs", response_model=list[RenderJobStatus])
def list_render_jobs() -> list[RenderJobStatus]:
    return render_manager.list_jobs()


@router.get("/jobs/{job_id}", response_model=RenderJobStatus)
def get_render_job(job_id: str) -> RenderJobStatus:
    job = render_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Render job not found")
    return job


@router.post("/jobs/{job_id}/cancel", response_model=RenderJobStatus)
def cancel_render_job(job_id: str) -> RenderJobStatus:
    job = render_manager.cancel_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Render job not found")
    return job


@router.get("/export-pack/{project_id}")
def export_colab_pack(project_id: str):
    proj_file = PROJECTS_DIR / f"{project_id}.json"
    if not proj_file.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    project = Project.model_validate_json(proj_file.read_text(encoding="utf-8"))
    if not project.scenes:
        raise HTTPException(status_code=400, detail="Project has no scenes to export")
    zip_path = build_colab_render_pack(project)
    return FileResponse(
        path=str(zip_path),
        media_type="application/zip",
        filename=zip_path.name,
    )

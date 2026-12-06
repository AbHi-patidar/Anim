from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Optional

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.config import PROJECTS_DIR
from app.models.project import AspectRatio, Project, SceneSpec, TemplateType, VisualStyle
from app.services.scene_director import ai_direct_scenes_gemini, create_starter_project, parse_timestamped_script

router = APIRouter(prefix="/api/projects", tags=["projects"])


class CreateProjectRequest(BaseModel):
    name: str = "Untitled 3D Video"
    template: TemplateType = "explainer_chart"
    aspect_ratio: AspectRatio = "16:9"


class AutoPlanRequest(BaseModel):
    script_text: str
    use_existing_captions: bool = True
    preferred_template: Optional[TemplateType] = None
    visual_style: Optional[VisualStyle] = None
    gemini_api_key: Optional[str] = None


def _project_path(project_id: str):
    return PROJECTS_DIR / f"{project_id}.json"


def _ensure_starter_projects() -> None:
    if any(PROJECTS_DIR.glob("*.json")):
        return
    p1 = create_starter_project("Sample 3D Chart Explainer (16:9)", "explainer_chart", "16:9")
    p2 = create_starter_project("Sample 3D Character Short (9:16)", "character_stage", "9:16")
    for p in (p1, p2):
        _project_path(p.id).write_text(p.model_dump_json(indent=2), encoding="utf-8")


@router.get("", response_model=list[Project])
def list_projects() -> list[Project]:
    _ensure_starter_projects()
    items: list[Project] = []
    for f in sorted(PROJECTS_DIR.glob("*.json"), key=lambda x: x.stat().st_mtime, reverse=True):
        try:
            items.append(Project.model_validate_json(f.read_text(encoding="utf-8")))
        except Exception:
            continue
    return items


@router.post("", response_model=Project)
def create_project(req: CreateProjectRequest) -> Project:
    proj = create_starter_project(req.name, req.template, req.aspect_ratio)
    _project_path(proj.id).write_text(proj.model_dump_json(indent=2), encoding="utf-8")
    return proj


@router.get("/{project_id}", response_model=Project)
def get_project(project_id: str) -> Project:
    path = _project_path(project_id)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    return Project.model_validate_json(path.read_text(encoding="utf-8"))


@router.put("/{project_id}", response_model=Project)
def save_project(project_id: str, project: Project) -> Project:
    if project.id != project_id:
        project.id = project_id
    project.updated_at = datetime.now(timezone.utc).isoformat()
    _project_path(project_id).write_text(project.model_dump_json(indent=2), encoding="utf-8")
    return project


@router.delete("/{project_id}")
def delete_project(project_id: str) -> dict:
    path = _project_path(project_id)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    path.unlink()
    return {"deleted": project_id}


@router.post("/{project_id}/auto-scenes", response_model=Project)
async def auto_generate_scenes(project_id: str, req: AutoPlanRequest) -> Project:
    path = _project_path(project_id)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    proj = Project.model_validate_json(path.read_text(encoding="utf-8"))

    vstyle = req.visual_style or proj.visual_style
    captions = proj.audio.captions if (req.use_existing_captions and proj.audio.captions) else None
    scenes: list[SceneSpec] = parse_timestamped_script(
        script_text=req.script_text,
        captions=captions,
        total_audio_duration=proj.audio.voiceover_duration,
        preferred_template=req.preferred_template,
        visual_style=vstyle,
    )
    if req.gemini_api_key and req.gemini_api_key.strip():
        scenes = await ai_direct_scenes_gemini(scenes, req.gemini_api_key)
    proj.visual_style = vstyle
    proj.script_raw = req.script_text
    proj.scenes = scenes
    proj.updated_at = datetime.now(timezone.utc).isoformat()
    path.write_text(proj.model_dump_json(indent=2), encoding="utf-8")
    return proj

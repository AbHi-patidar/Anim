from __future__ import annotations

import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import BaseModel

from app.config import PROJECTS_DIR, UPLOADS_DIR
from app.models.project import Project, VoiceProvider
from app.services.audio_service import (
    TTS_VOICES,
    clone_voice_elevenlabs,
    convert_to_wav_16k,
    generate_edge_tts,
    generate_offline_tts,
    list_saved_cloned_voices,
    probe_audio_duration,
    synthesize_elevenlabs,
    transcribe_word_level,
)
from app.services.system_service import find_ffmpeg_executable, get_hardware_info

router = APIRouter(prefix="/api/audio", tags=["audio"])


class GenerateTTSRequest(BaseModel):
    project_id: str
    text: str
    provider: VoiceProvider = "edge_tts"
    tts_voice: str = "en-US-ChristopherNeural"
    elevenlabs_voice_id: Optional[str] = None
    elevenlabs_api_key: Optional[str] = None
    auto_transcribe: bool = True


class TranscribeRequest(BaseModel):
    project_id: str
    whisper_model: Optional[str] = None


def _load_project(project_id: str) -> tuple[Project, Path]:
    p = PROJECTS_DIR / f"{project_id}.json"
    if not p.exists():
        raise HTTPException(status_code=404, detail="Project not found")
    return Project.model_validate_json(p.read_text(encoding="utf-8")), p


@router.get("/voices")
def get_voices() -> dict:
    return {
        "edge_tts": TTS_VOICES,
        "cloned_voices": list_saved_cloned_voices(),
    }


@router.post("/upload-voiceover/{project_id}", response_model=Project)
async def upload_voiceover(project_id: str, file: UploadFile = File(...)) -> Project:
    proj, proj_path = _load_project(project_id)
    proj_upload_dir = UPLOADS_DIR / project_id
    proj_upload_dir.mkdir(parents=True, exist_ok=True)

    ext = Path(file.filename or "voiceover.wav").suffix or ".wav"
    raw_dest = proj_upload_dir / f"voiceover_raw_{uuid.uuid4().hex[:6]}{ext}"
    with raw_dest.open("wb") as out:
        shutil.copyfileobj(file.file, out)

    final_path = raw_dest
    if ext.lower() != ".wav" and find_ffmpeg_executable():
        wav_dest = raw_dest.with_suffix(".wav")
        convert_to_wav_16k(str(raw_dest), str(wav_dest))
        final_path = wav_dest

    duration = probe_audio_duration(str(final_path))
    proj.audio.provider = "upload"
    proj.audio.voiceover_path = str(final_path)
    proj.audio.voiceover_duration = duration
    proj.updated_at = datetime.now(timezone.utc).isoformat()
    proj_path.write_text(proj.model_dump_json(indent=2), encoding="utf-8")
    return proj


@router.post("/upload-bgm/{project_id}", response_model=Project)
async def upload_bgm(project_id: str, file: UploadFile = File(...)) -> Project:
    proj, proj_path = _load_project(project_id)
    proj_upload_dir = UPLOADS_DIR / project_id
    proj_upload_dir.mkdir(parents=True, exist_ok=True)

    ext = Path(file.filename or "bgm.mp3").suffix or ".mp3"
    dest = proj_upload_dir / f"bgm_{uuid.uuid4().hex[:6]}{ext}"
    with dest.open("wb") as out:
        shutil.copyfileobj(file.file, out)

    proj.audio.bgm_path = str(dest)
    proj.updated_at = datetime.now(timezone.utc).isoformat()
    proj_path.write_text(proj.model_dump_json(indent=2), encoding="utf-8")
    return proj


@router.post("/clone-voice")
async def clone_my_voice(
    name: str = Form(...),
    api_key: str = Form(""),
    sample: UploadFile = File(...),
) -> dict:
    clone_dir = UPLOADS_DIR / "voice_samples"
    clone_dir.mkdir(parents=True, exist_ok=True)
    ext = Path(sample.filename or "sample.wav").suffix or ".wav"
    raw_sample = clone_dir / f"sample_{uuid.uuid4().hex[:8]}{ext}"
    with raw_sample.open("wb") as out:
        shutil.copyfileobj(sample.file, out)

    sample_wav = raw_sample
    if ext.lower() != ".wav" and find_ffmpeg_executable():
        sample_wav = raw_sample.with_suffix(".wav")
        convert_to_wav_16k(str(raw_sample), str(sample_wav))

    try:
        entry = await clone_voice_elevenlabs(name=name, sample_path=sample_wav, api_key=api_key)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return entry


@router.post("/generate-tts", response_model=Project)
async def generate_tts(req: GenerateTTSRequest) -> Project:
    proj, proj_path = _load_project(req.project_id)
    proj_upload_dir = UPLOADS_DIR / req.project_id
    proj_upload_dir.mkdir(parents=True, exist_ok=True)

    text = req.text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="Script text cannot be empty")

    out_base = proj_upload_dir / f"tts_{uuid.uuid4().hex[:8]}"
    try:
        if req.provider == "elevenlabs_clone":
            if not req.elevenlabs_voice_id:
                raise ValueError("Select or create a cloned ElevenLabs voice first.")
            audio_path, duration = await synthesize_elevenlabs(
                text=text,
                voice_id=req.elevenlabs_voice_id,
                api_key=req.elevenlabs_api_key or "",
                out_path=out_base,
            )
            proj.audio.elevenlabs_voice_id = req.elevenlabs_voice_id
        elif req.provider == "offline_tts":
            audio_path, duration = generate_offline_tts(text=text, out_path=out_base)
        else:
            try:
                audio_path, duration = await generate_edge_tts(text=text, voice=req.tts_voice, out_path=out_base)
            except Exception:
                # Graceful offline fallback if network is unavailable
                audio_path, duration = generate_offline_tts(text=text, out_path=out_base)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    proj.audio.provider = req.provider
    proj.audio.tts_voice = req.tts_voice
    proj.audio.voiceover_path = audio_path
    proj.audio.voiceover_duration = duration

    if req.auto_transcribe:
        hw = get_hardware_info()
        try:
            proj.audio.captions = transcribe_word_level(audio_path, model_size=hw.active_settings.whisper_model)
        except Exception:
            pass

    proj.updated_at = datetime.now(timezone.utc).isoformat()
    proj_path.write_text(proj.model_dump_json(indent=2), encoding="utf-8")
    return proj


@router.post("/transcribe", response_model=Project)
def transcribe_project_audio(req: TranscribeRequest) -> Project:
    proj, proj_path = _load_project(req.project_id)
    if not proj.audio.voiceover_path or not Path(proj.audio.voiceover_path).exists():
        raise HTTPException(status_code=400, detail="No voiceover audio uploaded or generated yet")

    hw = get_hardware_info()
    model_size = req.whisper_model or hw.active_settings.whisper_model
    try:
        captions = transcribe_word_level(proj.audio.voiceover_path, model_size=model_size)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Whisper transcription failed: {exc}")

    proj.audio.captions = captions
    proj.updated_at = datetime.now(timezone.utc).isoformat()
    proj_path.write_text(proj.model_dump_json(indent=2), encoding="utf-8")
    return proj

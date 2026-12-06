from __future__ import annotations

import asyncio
import hashlib
import json
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from app.config import PROJECTS_DIR, RENDERS_DIR, UPLOADS_DIR
from app.models.project import (
    AspectRatio,
    Project,
    RenderJobStatus,
    SceneSpec,
    VisualStyle,
    VoiceProvider,
)
from app.services.audio_service import (
    generate_edge_tts,
    generate_offline_tts,
    slice_audio_to_wav,
    synthesize_elevenlabs,
    transcribe_word_level,
    write_ass_subtitles,
)
from app.services.blender_runner import run_blender_scene
from app.services.ffmpeg_service import concat_scene_videos, encode_scene_frames, finalize_video
from app.services.lipsync_service import generate_lipsync_cues
from app.services.scene_director import ai_direct_scenes_gemini, parse_timestamped_script
from app.services.sfx_service import build_bgm_track, build_sfx_track
from app.services.story2d_renderer import render_story2d_scene
from app.services.system_service import get_hardware_info


def _compute_scene_hash(scene: SceneSpec, render_cfg: dict, vo_path: Optional[str]) -> str:
    scene_data = scene.model_dump(exclude={"cached_clip_path", "cached_clip_hash", "title"})
    payload = {
        "scene": scene_data,
        "render": render_cfg,
        "vo_mtime": Path(vo_path).stat().st_mtime if vo_path and Path(vo_path).exists() else 0,
    }
    raw = json.dumps(payload, sort_keys=True)
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()[:16]


class RenderManager:
    def __init__(self) -> None:
        self._jobs: dict[str, RenderJobStatus] = {}
        self._lock = threading.Lock()
        self._render_semaphore = threading.Semaphore(1)
        self._cancelled_jobs: set[str] = set()

    def is_cancelled(self, job_id: str) -> bool:
        with self._lock:
            return job_id in self._cancelled_jobs

    def cancel_job(self, job_id: str) -> Optional[RenderJobStatus]:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return None
            self._cancelled_jobs.add(job_id)
            if job.status in ("queued", "preparing", "lipsync", "rendering", "compositing"):
                job.status = "failed"
                job.error = "Cancelled by user"
                job.message = "Render cancelled by user"
            return job.model_copy(deep=True)

    def _acquire_render_slot(self, job_id: str) -> bool:
        waited = False
        while not self._render_semaphore.acquire(timeout=0.5):
            if self.is_cancelled(job_id):
                return False
            if not waited:
                waited = True
                self._log(job_id, "Waiting in queue (another render is running)...")
                self._update(job_id, status="queued", message="Queued — waiting for active render to finish...")
        if self.is_cancelled(job_id):
            self._render_semaphore.release()
            return False
        return True

    def get_job(self, job_id: str) -> Optional[RenderJobStatus]:
        with self._lock:
            job = self._jobs.get(job_id)
            return job.model_copy(deep=True) if job else None

    def list_jobs(self) -> list[RenderJobStatus]:
        with self._lock:
            return [j.model_copy(deep=True) for j in reversed(list(self._jobs.values()))]

    def _update(self, job_id: str, **kwargs) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return
            for k, v in kwargs.items():
                setattr(job, k, v)

    def _log(self, job_id: str, msg: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if not job:
                return
            ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
            job.logs.append(f"[{ts}] {msg}")
            if len(job.logs) > 100:
                job.logs = job.logs[-100:]
            job.message = msg

    def start_render(
        self,
        project: Project,
        mode: str = "final",
        only_scene_index: Optional[int] = None,
        force_rerender: bool = False,
    ) -> RenderJobStatus:
        job_id = f"job-{uuid.uuid4().hex[:8]}"
        hw = get_hardware_info()
        settings = hw.active_settings

        fps = project.render.fps or settings.default_fps
        if mode == "draft" and settings.profile_id == "eco_laptop":
            fps = min(fps, 16)
        scale = settings.draft_scale if mode == "draft" else project.render.resolution_scale
        samples = (
            min(project.render.samples, settings.eevee_samples)
            if mode == "draft"
            else project.render.samples
        )

        total_frames = sum(
            max(12, int(round((s.end_sec - s.start_sec) * fps))) for s in project.scenes
        )
        job = RenderJobStatus(
            job_id=job_id,
            project_id=project.id,
            status="queued",
            progress_percent=0.0,
            current_scene_index=0,
            total_scenes=len(project.scenes),
            current_frame=0,
            total_frames=total_frames,
            message="Render job queued",
            mode="draft" if mode == "draft" else "final",
        )
        with self._lock:
            self._jobs[job_id] = job

        t = threading.Thread(
            target=self._run_job,
            args=(job_id, project.model_copy(deep=True), mode, scale, samples, only_scene_index, force_rerender),
            daemon=True,
        )
        t.start()
        return job.model_copy(deep=True)

    def start_auto_generate(
        self,
        project: Project,
        script_text: str,
        visual_style: VisualStyle = "toon_story",
        aspect_ratio: AspectRatio = "16:9",
        provider: VoiceProvider = "edge_tts",
        tts_voice: str = "en-US-ChristopherNeural",
        elevenlabs_voice_id: Optional[str] = None,
        elevenlabs_api_key: Optional[str] = None,
        gemini_api_key: Optional[str] = None,
        mode: str = "draft",
    ) -> RenderJobStatus:
        job_id = f"job-{uuid.uuid4().hex[:8]}"
        job = RenderJobStatus(
            job_id=job_id,
            project_id=project.id,
            status="preparing",
            progress_percent=2.0,
            current_scene_index=0,
            total_scenes=1,
            current_frame=0,
            total_frames=1,
            message="Starting one-click script → 3D video auto-generation...",
            mode="draft" if mode == "draft" else "final",
        )
        with self._lock:
            self._jobs[job_id] = job

        t = threading.Thread(
            target=self._run_auto_generate,
            args=(
                job_id,
                project.model_copy(deep=True),
                script_text,
                visual_style,
                aspect_ratio,
                provider,
                tts_voice,
                elevenlabs_voice_id,
                elevenlabs_api_key,
                gemini_api_key,
                mode,
            ),
            daemon=True,
        )
        t.start()
        return job.model_copy(deep=True)

    def _run_auto_generate(
        self,
        job_id: str,
        project: Project,
        script_text: str,
        visual_style: VisualStyle,
        aspect_ratio: AspectRatio,
        provider: VoiceProvider,
        tts_voice: str,
        elevenlabs_voice_id: Optional[str],
        elevenlabs_api_key: Optional[str],
        gemini_api_key: Optional[str],
        mode: str,
    ) -> None:
        acquired = self._acquire_render_slot(job_id)
        if not acquired:
            self._update(job_id, status="failed", error="Cancelled by user", message="Cancelled while queued")
            return
        try:
            hw = get_hardware_info()
            sys_cfg = hw.active_settings
            clean_script = (script_text or "").strip()
            if not clean_script:
                raise ValueError("Please enter or upload a script first.")

            project.script_raw = clean_script
            project.visual_style = visual_style
            project.render.aspect_ratio = aspect_ratio

            # Step 1: Voiceover synthesis (unless using existing uploaded audio)
            proj_upload_dir = UPLOADS_DIR / project.id
            proj_upload_dir.mkdir(parents=True, exist_ok=True)
            # Strip inline [00:00 - 00:04] markers when speaking TTS
            spoken_lines = []
            import re
            ts_re = re.compile(r"^\s*\[?\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?\s*[-–>to]+\s*\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?\]?\s*[:\-|]?\s*")
            for line in clean_script.splitlines():
                stripped = ts_re.sub("", line.strip()).strip()
                if stripped and not stripped.isdigit() and "-->" not in stripped:
                    spoken_lines.append(stripped)
            spoken_text = " ".join(spoken_lines) or clean_script

            if provider != "upload" or not project.audio.voiceover_path or not Path(project.audio.voiceover_path).exists():
                self._log(job_id, f"Step 1/4: Generating voiceover ({provider})...")
                self._update(job_id, progress_percent=5.0)
                out_base = proj_upload_dir / f"auto_tts_{uuid.uuid4().hex[:6]}"
                if provider == "elevenlabs_clone" and elevenlabs_voice_id:
                    audio_path, dur = asyncio.run(
                        synthesize_elevenlabs(spoken_text, elevenlabs_voice_id, elevenlabs_api_key or "", out_base)
                    )
                    project.audio.elevenlabs_voice_id = elevenlabs_voice_id
                elif provider == "offline_tts":
                    audio_path, dur = generate_offline_tts(spoken_text, out_base)
                else:
                    try:
                        audio_path, dur = asyncio.run(generate_edge_tts(spoken_text, tts_voice, out_base))
                    except Exception:
                        audio_path, dur = generate_offline_tts(spoken_text, out_base)
                project.audio.provider = provider
                project.audio.tts_voice = tts_voice
                project.audio.voiceover_path = audio_path
                project.audio.voiceover_duration = dur
            else:
                self._log(job_id, "Step 1/4: Using uploaded voiceover audio...")

            # Step 2: Word-level timestamps via Whisper
            self._log(job_id, f"Step 2/4: Extracting word-level timestamps (Whisper {sys_cfg.whisper_model})...")
            self._update(job_id, progress_percent=10.0)
            if project.audio.voiceover_path and Path(project.audio.voiceover_path).exists():
                try:
                    project.audio.captions = transcribe_word_level(
                        project.audio.voiceover_path, model_size=sys_cfg.whisper_model
                    )
                except Exception as exc:
                    self._log(job_id, f"Whisper warning: {exc}")

            # Step 3: Auto-Scene Director (+ optional Gemini refinement)
            self._log(job_id, "Step 3/4: Planning 3D scenes, environments, props & camera cuts...")
            self._update(job_id, progress_percent=14.0)
            scenes = parse_timestamped_script(
                script_text=clean_script,
                captions=project.audio.captions or None,
                total_audio_duration=project.audio.voiceover_duration,
                visual_style=visual_style,
            )
            if gemini_api_key and gemini_api_key.strip():
                self._log(job_id, "Refining scene direction with Gemini AI Director...")
                scenes = asyncio.run(ai_direct_scenes_gemini(scenes, gemini_api_key))

            project.scenes = scenes
            project.updated_at = datetime.now(timezone.utc).isoformat()
            (PROJECTS_DIR / f"{project.id}.json").write_text(project.model_dump_json(indent=2), encoding="utf-8")

            # Step 4: Hand off to the 3D Blender + FFmpeg render loop (reuse held render slot)
            fps = project.render.fps or sys_cfg.default_fps
            if mode == "draft" and sys_cfg.profile_id == "eco_laptop":
                fps = min(fps, 16)
            scale = sys_cfg.draft_scale if mode == "draft" else project.render.resolution_scale
            samples = (
                min(project.render.samples, sys_cfg.eevee_samples)
                if mode == "draft"
                else project.render.samples
            )
            total_frames = sum(
                max(12, int(round((s.end_sec - s.start_sec) * fps))) for s in project.scenes
            )
            self._update(job_id, total_scenes=len(project.scenes), total_frames=total_frames)
            self._run_job(job_id, project, mode, scale, samples, None, True, _owns_semaphore=True)
        except Exception as exc:
            self._log(job_id, f"Auto-generate failed: {exc}")
            self._update(job_id, status="failed", error=str(exc), message=f"Failed: {exc}")
        finally:
            self._render_semaphore.release()

    def _run_job(
        self,
        job_id: str,
        project: Project,
        mode: str,
        scale: int,
        samples: int,
        only_scene_index: Optional[int] = None,
        force_rerender: bool = False,
        _owns_semaphore: bool = False,
    ) -> None:
        if not _owns_semaphore:
            if not self._acquire_render_slot(job_id):
                self._update(job_id, status="failed", error="Cancelled by user", message="Cancelled while queued")
                return

        job_dir = RENDERS_DIR / job_id
        job_dir.mkdir(parents=True, exist_ok=True)

        try:
            hw = get_hardware_info()
            sys_cfg = hw.active_settings

            fps = project.render.fps or sys_cfg.default_fps
            if mode == "draft" and sys_cfg.profile_id == "eco_laptop":
                fps = min(fps, 16)
            is_vertical = project.render.aspect_ratio == "9:16"
            base_h = project.render.resolution_height or 1080
            width = base_h if is_vertical else int(round(base_h * 16 / 9))
            height = int(round(base_h * 16 / 9)) if is_vertical else base_h
            width = (width // 2) * 2
            height = (height // 2) * 2

            self._update(job_id, status="preparing", progress_percent=16.0)
            self._log(
                job_id,
                f"Rendering {mode.upper()} ({width}x{height} @ {scale}%, {fps}fps, {project.render.engine}, {samples} samples)",
            )

            vo_path = project.audio.voiceover_path
            has_vo = bool(vo_path and Path(vo_path).exists())

            scene_mp4s: list[Path] = []
            blend_paths: list[str] = []
            frames_done_before = 0
            total_frames_all = max(
                1,
                sum(max(12, int(round((s.end_sec - s.start_sec) * fps))) for s in project.scenes),
            )

            for idx, scene in enumerate(project.scenes):
                duration = max(0.5, scene.end_sec - scene.start_sec)
                scene_frames = max(12, int(round(duration * fps)))
                scene_dir = job_dir / f"scene_{idx:03d}"
                frames_dir = scene_dir / "frames"
                scene_dir.mkdir(parents=True, exist_ok=True)

                render_cfg = {
                    "width": width,
                    "height": height,
                    "scale": scale,
                    "fps": fps,
                    "frames": scene_frames,
                    "engine": project.render.engine,
                    "samples": samples,
                    "use_gpu": project.render.use_gpu or (sys_cfg.compute_device != "CPU"),
                    "compute_device": sys_cfg.compute_device,
                    "shadow_resolution": sys_cfg.shadow_resolution,
                    "subdivision_level": sys_cfg.subdivision_level,
                }
                cur_hash = _compute_scene_hash(scene, render_cfg, vo_path)

                skip_for_single_mode = only_scene_index is not None and idx != only_scene_index
                can_use_cache = (
                    not force_rerender
                    and scene.cached_clip_path
                    and Path(scene.cached_clip_path).exists()
                    and (skip_for_single_mode or scene.cached_clip_hash == cur_hash)
                )

                if can_use_cache and scene.cached_clip_path:
                    self._log(job_id, f"Scene {idx + 1}/{len(project.scenes)}: reusing cached clip (unchanged)")
                    scene_mp4s.append(Path(scene.cached_clip_path))
                    frames_done_before += scene_frames
                    pct = min(88.0, 16.0 + (frames_done_before / total_frames_all) * 72.0)
                    self._update(job_id, current_scene_index=idx + 1, current_frame=frames_done_before, progress_percent=round(pct, 1))
                    continue

                # Step A: Lip-sync prep for character / dialogue / 2D story scenes
                lipsync_json_path: Optional[Path] = None
                if scene.template in ("character_stage", "dialogue_skit", "story_2d"):
                    self._update(job_id, status="lipsync", current_scene_index=idx + 1)
                    self._log(job_id, f"Scene {idx + 1}/{len(project.scenes)}: generating lip-sync cues...")
                    slice_wav: Optional[str] = None
                    if has_vo and vo_path:
                        slice_wav_path = scene_dir / "slice.wav"
                        try:
                            slice_audio_to_wav(vo_path, scene.start_sec, scene.end_sec, str(slice_wav_path))
                            slice_wav = str(slice_wav_path)
                        except Exception as exc:
                            self._log(job_id, f"Audio slice warning: {exc}")
                    lipsync_json_path = generate_lipsync_cues(
                        slice_wav,
                        duration,
                        scene_dir / "lipsync.json",
                        fast_mode=(mode == "draft"),
                    )

                # Step B: Render scene (fast 2D Storytime Puppet OR Headless Blender 3D)
                self._update(job_id, status="rendering", current_scene_index=idx + 1)

                def _on_frame(frame_num: int, _line: str = "") -> None:
                    overall = frames_done_before + frame_num
                    pct = min(88.0, 16.0 + (overall / total_frames_all) * 72.0)
                    self._update(
                        job_id,
                        current_frame=overall,
                        total_frames=total_frames_all,
                        progress_percent=round(pct, 1),
                        message=f"Scene {idx + 1}/{len(project.scenes)} — frame {frame_num}/{scene_frames}",
                    )

                if scene.template == "story_2d":
                    out_w = max(2, ((int(width * scale / 100)) // 2) * 2)
                    out_h = max(2, ((int(height * scale / 100)) // 2) * 2)
                    self._log(
                        job_id,
                        f"Scene {idx + 1}/{len(project.scenes)}: rendering {scene_frames} 2D Storytime frames ({scene.environment}, pose={scene.pose})...",
                    )
                    render_story2d_scene(
                        scene=scene,
                        width=out_w,
                        height=out_h,
                        fps=fps,
                        total_frames=scene_frames,
                        out_frames_dir=frames_dir,
                        lipsync_path=lipsync_json_path,
                        progress_cb=lambda f: _on_frame(f),
                        cancel_check=lambda: self.is_cancelled(job_id),
                    )
                else:
                    self._log(
                        job_id,
                        f"Scene {idx + 1}/{len(project.scenes)}: rendering {scene_frames} 3D frames ({scene.template}, {scene.environment}, {scene.visual_style})...",
                    )
                    blend_out = scene_dir / f"scene_{idx:03d}.blend"
                    payload = {
                        "scene": scene.model_dump(),
                        "render": render_cfg,
                        "lipsync_path": str(lipsync_json_path) if lipsync_json_path else None,
                    }
                    run_blender_scene(
                        payload,
                        frames_dir,
                        blend_out,
                        progress_cb=_on_frame,
                        cancel_check=lambda: self.is_cancelled(job_id),
                    )
                    blend_paths.append(str(blend_out))
                frames_done_before += scene_frames

                # Step C: Encode PNG sequence & update cache metadata
                scene_mp4 = scene_dir / f"scene_{idx:03d}.mp4"
                encode_scene_frames(frames_dir, fps, scene_mp4)
                scene.cached_clip_path = str(scene_mp4)
                scene.cached_clip_hash = cur_hash
                scene_mp4s.append(scene_mp4)

            # Step D: Stitch scenes + mux audio + burn optional styled captions
            self._update(job_id, status="compositing", progress_percent=90.0)
            self._log(job_id, "Compositing scenes, audio & styled captions with FFmpeg...")

            stitched_mp4 = job_dir / "stitched_video.mp4"
            concat_scene_videos(scene_mp4s, stitched_mp4)

            ass_path: Optional[Path] = None
            if project.audio.captions_enabled and project.audio.captions and project.audio.caption_style != "none":
                out_w = max(2, ((int(width * scale / 100)) // 2) * 2)
                out_h = max(2, ((int(height * scale / 100)) // 2) * 2)
                ass_path = write_ass_subtitles(
                    project.audio.captions,
                    job_dir / "captions.ass",
                    out_w,
                    out_h,
                    project.audio.caption_style,
                )

            # Build optional procedural SFX audio track synced to scene cuts/cues
            sfx_cues = [(sc.start_sec, sc.sfx_cue) for sc in project.scenes if sc.sfx_cue != "none"]
            total_dur = max([sc.end_sec for sc in project.scenes], default=4.0)
            sfx_wav_path = build_sfx_track(sfx_cues, total_dur, job_dir / "sfx_mix.wav")

            # Use uploaded BGM if present, otherwise auto-generate pleasant story BGM preset
            effective_bgm = project.audio.bgm_path
            if (not effective_bgm or not Path(effective_bgm).exists()) and project.audio.bgm_preset != "none":
                chosen_preset = project.audio.bgm_preset
                if chosen_preset == "auto":
                    has_emotion = any(
                        sc.character_mood in ("sad", "warm") or sc.comic_fx in ("rain", "tear_drop", "heart")
                        for sc in project.scenes
                    )
                    chosen_preset = "emotional_piano" if has_emotion else "lofi_chill"
                auto_bgm_wav = build_bgm_track(chosen_preset, total_dur + 0.5, job_dir / "bgm_auto.wav")
                if auto_bgm_wav and auto_bgm_wav.exists():
                    effective_bgm = str(auto_bgm_wav)

            final_mp4 = job_dir / "final_output.mp4"
            finalize_video(
                video_only_mp4=stitched_mp4,
                out_final_mp4=final_mp4,
                voiceover_path=project.audio.voiceover_path,
                bgm_path=effective_bgm,
                bgm_volume=project.audio.bgm_volume,
                ass_subtitle_path=ass_path,
                sfx_path=sfx_wav_path,
            )

            video_url = f"/media/renders/{job_id}/final_output.mp4"

            proj_file = PROJECTS_DIR / f"{project.id}.json"
            if proj_file.exists():
                p_obj = Project.model_validate_json(proj_file.read_text(encoding="utf-8"))
                p_obj.scenes = project.scenes
                p_obj.audio = project.audio
                p_obj.render = project.render
                p_obj.visual_style = project.visual_style
                p_obj.script_raw = project.script_raw
                p_obj.last_render_url = video_url
                if blend_paths:
                    p_obj.last_blend_paths = blend_paths
                p_obj.updated_at = datetime.now(timezone.utc).isoformat()
                proj_file.write_text(p_obj.model_dump_json(indent=2), encoding="utf-8")

            self._log(job_id, f"Render complete! Output ready at {video_url}")
            self._update(
                job_id,
                status="completed",
                progress_percent=100.0,
                current_frame=total_frames_all,
                total_frames=total_frames_all,
                output_video_url=video_url,
                blend_files=blend_paths,
                message="Render completed successfully",
            )
        except Exception as exc:
            self._log(job_id, f"Render failed: {exc}")
            self._update(job_id, status="failed", error=str(exc), message=f"Failed: {exc}")
        finally:
            if not _owns_semaphore:
                self._render_semaphore.release()


render_manager = RenderManager()

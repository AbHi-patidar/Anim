from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Optional

from app.services.system_service import find_ffmpeg_executable


def encode_scene_frames(
    frames_dir: Path,
    fps: int,
    out_mp4: Path,
) -> Path:
    ffmpeg = find_ffmpeg_executable()
    if not ffmpeg:
        raise RuntimeError("FFmpeg not found. Install FFmpeg to encode video.")

    pattern = str(frames_dir / "frame_%04d.png")
    cmd = [
        ffmpeg,
        "-y",
        "-framerate",
        str(fps),
        "-i",
        pattern,
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "fast",
        "-crf",
        "18",
        str(out_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg scene encode failed: {res.stderr}")
    return out_mp4


def concat_scene_videos(scene_videos: list[Path], out_mp4: Path) -> Path:
    ffmpeg = find_ffmpeg_executable()
    if not ffmpeg:
        raise RuntimeError("FFmpeg not found.")

    if len(scene_videos) == 1:
        out_mp4.write_bytes(scene_videos[0].read_bytes())
        return out_mp4

    concat_list = out_mp4.parent / "concat_list.txt"
    lines = [f"file '{p.resolve().as_posix()}'" for p in scene_videos]
    concat_list.write_text("\n".join(lines) + "\n", encoding="utf-8")

    cmd = [
        ffmpeg,
        "-y",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(concat_list),
        "-c",
        "copy",
        str(out_mp4),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=180)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg concat failed: {res.stderr}")
    return out_mp4


def finalize_video(
    video_only_mp4: Path,
    out_final_mp4: Path,
    voiceover_path: Optional[str] = None,
    bgm_path: Optional[str] = None,
    bgm_volume: float = 0.15,
    ass_subtitle_path: Optional[Path] = None,
    sfx_path: Optional[Path] = None,
) -> Path:
    ffmpeg = find_ffmpeg_executable()
    if not ffmpeg:
        raise RuntimeError("FFmpeg not found.")

    work_dir = out_final_mp4.parent
    has_vo = bool(voiceover_path and Path(voiceover_path).exists())
    has_bgm = bool(bgm_path and Path(bgm_path).exists())
    has_sfx = bool(sfx_path and sfx_path.exists())
    has_subs = bool(ass_subtitle_path and ass_subtitle_path.exists())

    cmd: list[str] = [ffmpeg, "-y", "-i", str(video_only_mp4.name)]
    next_idx = 1
    vo_idx = bgm_idx = sfx_idx = None

    if has_vo:
        cmd.extend(["-i", str(Path(voiceover_path).resolve())])
        vo_idx = next_idx
        next_idx += 1
    if has_bgm:
        cmd.extend(["-stream_loop", "-1", "-i", str(Path(bgm_path).resolve())])
        bgm_idx = next_idx
        next_idx += 1
    if has_sfx and sfx_path:
        cmd.extend(["-i", str(sfx_path.resolve())])
        sfx_idx = next_idx
        next_idx += 1

    filter_parts: list[str] = []
    if has_subs and ass_subtitle_path:
        filter_parts.append(f"[0:v]ass={ass_subtitle_path.name},format=yuv420p[vout]")

    audio_inputs: list[str] = []
    if vo_idx is not None:
        filter_parts.append(f"[{vo_idx}:a]volume=1.0[vo]")
        audio_inputs.append("[vo]")
    if bgm_idx is not None:
        filter_parts.append(f"[{bgm_idx}:a]volume={bgm_volume:.2f}[bgm]")
        audio_inputs.append("[bgm]")
    if sfx_idx is not None:
        filter_parts.append(f"[{sfx_idx}:a]volume=0.85[sfx]")
        audio_inputs.append("[sfx]")

    audio_map: Optional[str] = None
    if len(audio_inputs) > 1:
        filter_parts.append(
            f"{''.join(audio_inputs)}amix=inputs={len(audio_inputs)}:duration=first:dropout_transition=2[aout]"
        )
        audio_map = "[aout]"
    elif len(audio_inputs) == 1:
        audio_map = audio_inputs[0]

    if filter_parts:
        cmd.extend(["-filter_complex", ";".join(filter_parts)])

    if has_subs:
        cmd.extend(["-map", "[vout]", "-c:v", "libx264", "-preset", "medium", "-crf", "18"])
    else:
        cmd.extend(["-map", "0:v", "-c:v", "copy"])

    if audio_map:
        cmd.extend(["-map", audio_map, "-c:a", "aac", "-b:a", "192k", "-shortest"])

    cmd.extend(["-movflags", "+faststart", str(out_final_mp4.name)])

    res = subprocess.run(cmd, cwd=str(work_dir), capture_output=True, text=True, timeout=300)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg final mux failed: {res.stderr}")
    return out_final_mp4

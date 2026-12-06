from __future__ import annotations

import json
import shutil
import zipfile
from pathlib import Path
from typing import Optional

from app.config import BLENDER_ENGINE_DIR, EXPORT_PACKS_DIR
from app.models.project import Project
from app.services.audio_service import slice_audio_to_wav, write_ass_subtitles
from app.services.lipsync_service import generate_lipsync_cues


COLAB_RUNNER_PY = '''#!/usr/bin/env python3
"""
Headless Blender + FFmpeg Render Runner for Google Colab Free GPU (or any Linux/Windows GPU server).
Usage: python render_colab.py --blender /path/to/blender --engine CYCLES --samples 64
"""
import argparse
import json
import shutil
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blender", default="blender")
    parser.add_argument("--engine", default="CYCLES", choices=["CYCLES", "EEVEE"])
    parser.add_argument("--samples", type=int, default=64)
    parser.add_argument("--scale", type=int, default=100)
    args = parser.parse_args()

    pack_dir = Path(__file__).resolve().parent
    manifest = json.loads((pack_dir / "manifest.json").read_text(encoding="utf-8"))
    fps = int(manifest["fps"])

    work_dir = pack_dir / "work"
    work_dir.mkdir(exist_ok=True)
    scene_mp4s = []

    for idx, entry in enumerate(manifest["scenes"]):
        spec_path = pack_dir / entry["spec_rel"]
        spec_data = json.loads(spec_path.read_text(encoding="utf-8"))
        spec_data["render"]["engine"] = args.engine
        spec_data["render"]["samples"] = args.samples
        spec_data["render"]["scale"] = args.scale
        spec_data["render"]["use_gpu"] = True
        spec_data["render"]["compute_device"] = "OPTIX"

        if spec_data.get("lipsync_rel"):
            spec_data["lipsync_path"] = str((pack_dir / spec_data["lipsync_rel"]).resolve())
        if spec_data["scene"].get("custom_asset_rel"):
            spec_data["scene"]["custom_asset_path"] = str((pack_dir / spec_data["scene"]["custom_asset_rel"]).resolve())

        patched_spec = work_dir / f"spec_{idx:03d}.json"
        patched_spec.write_text(json.dumps(spec_data, indent=2), encoding="utf-8")

        frames_dir = work_dir / f"frames_{idx:03d}"
        frames_dir.mkdir(exist_ok=True)
        blend_out = work_dir / f"scene_{idx:03d}.blend"

        cmd = [
            args.blender,
            "-b",
            "--factory-startup",
            "-P",
            str(pack_dir / "blender_engine" / "generate_scene.py"),
            "--",
            "--spec",
            str(patched_spec),
            "--out-dir",
            str(frames_dir),
            "--save-blend",
            str(blend_out),
        ]
        print(f"Rendering Scene {idx + 1}/{len(manifest['scenes'])} with {args.engine}...")
        subprocess.run(cmd, check=True)

        clip_mp4 = work_dir / f"scene_{idx:03d}.mp4"
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-framerate", str(fps),
                "-i", str(frames_dir / "frame_%04d.png"),
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "fast", "-crf", "18",
                str(clip_mp4),
            ],
            check=True,
        )
        scene_mp4s.append(clip_mp4)

    stitched = work_dir / "stitched.mp4"
    if len(scene_mp4s) == 1:
        shutil.copy2(scene_mp4s[0], stitched)
    else:
        clist = work_dir / "concat.txt"
        clist.write_text("\\n".join(f"file '{p.resolve().as_posix()}'" for p in scene_mp4s) + "\\n", encoding="utf-8")
        subprocess.run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(clist), "-c", "copy", str(stitched)], check=True)

    final_mp4 = pack_dir / "final_output.mp4"
    vo_rel = manifest.get("voiceover_rel")
    bgm_rel = manifest.get("bgm_rel")
    ass_rel = manifest.get("ass_rel")
    bgm_vol = float(manifest.get("bgm_volume", 0.15))

    cmd = ["ffmpeg", "-y", "-i", str(stitched)]
    if vo_rel:
        cmd += ["-i", str(pack_dir / vo_rel)]
    if bgm_rel:
        cmd += ["-stream_loop", "-1", "-i", str(pack_dir / bgm_rel)]

    filters = []
    if ass_rel:
        filters.append(f"[0:v]ass={ass_rel},format=yuv420p[vout]")

    audio_map = None
    if vo_rel and bgm_rel:
        filters.append(f"[1:a]volume=1.0[vo];[2:a]volume={bgm_vol:.2f}[bgm];[vo][bgm]amix=inputs=2:duration=first[aout]")
        audio_map = "[aout]"
    elif vo_rel:
        audio_map = "1:a"
    elif bgm_rel:
        filters.append(f"[1:a]volume={bgm_vol:.2f}[aout]")
        audio_map = "[aout]"

    if filters:
        cmd += ["-filter_complex", ";".join(filters)]
    if ass_rel:
        cmd += ["-map", "[vout]", "-c:v", "libx264", "-preset", "medium", "-crf", "18"]
    else:
        cmd += ["-map", "0:v", "-c:v", "copy"]
    if audio_map:
        cmd += ["-map", audio_map, "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-movflags", "+faststart", str(final_mp4.name)]

    subprocess.run(cmd, cwd=str(pack_dir), check=True)
    print(f"DONE! Output saved to {final_mp4}")


if __name__ == "__main__":
    main()
'''


def _build_colab_notebook() -> dict:
    return {
        "nbformat": 4,
        "nbformat_minor": 0,
        "metadata": {
            "colab": {"provenance": [], "gpuType": "T4"},
            "accelerator": "GPU",
            "kernelspec": {"name": "python3", "display_name": "Python 3"},
        },
        "cells": [
            {
                "cell_type": "markdown",
                "metadata": {},
                "source": [
                    "# Anim 3D Studio — Free Google Colab GPU Renderer\n",
                    "1. In Colab, set **Runtime → Change runtime type → T4 GPU**.\n",
                    "2. Run Cell 1 to install Blender + FFmpeg + Devanagari fonts.\n",
                    "3. Run Cell 2 to upload your `render_pack_*.zip`.\n",
                    "4. Run Cell 3 to render on GPU and download `final_output.mp4`!",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "!apt-get update -qq && apt-get install -y -qq ffmpeg fonts-noto-core fonts-lohit-deva wget xz-utils > /dev/null\n",
                    "!wget -q https://download.blender.org/release/Blender4.3/blender-4.3.2-linux-x64.tar.xz -O /tmp/blender.tar.xz\n",
                    "!mkdir -p /opt/blender && tar -xf /tmp/blender.tar.xz -C /opt/blender --strip-components=1\n",
                    "!/opt/blender/blender --version",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "from google.colab import files\n",
                    "import zipfile, pathlib\n",
                    "uploaded = files.upload()\n",
                    "zip_name = next(iter(uploaded.keys()))\n",
                    "pack_dir = pathlib.Path('/content/render_pack')\n",
                    "pack_dir.mkdir(exist_ok=True)\n",
                    "with zipfile.ZipFile(zip_name, 'r') as zf:\n",
                    "    zf.extractall(pack_dir)\n",
                    "print('Extracted to', pack_dir)",
                ],
            },
            {
                "cell_type": "code",
                "execution_count": None,
                "metadata": {},
                "outputs": [],
                "source": [
                    "!python3 /content/render_pack/render_colab.py --blender /opt/blender/blender --engine CYCLES --samples 64 --scale 100\n",
                    "from google.colab import files\n",
                    "files.download('/content/render_pack/final_output.mp4')",
                ],
            },
        ],
    }


def build_colab_render_pack(project: Project) -> Path:
    pack_dir = EXPORT_PACKS_DIR / f"pack_{project.id}"
    if pack_dir.exists():
        shutil.rmtree(pack_dir, ignore_errors=True)
    pack_dir.mkdir(parents=True, exist_ok=True)

    # Copy blender_engine
    shutil.copytree(
        BLENDER_ENGINE_DIR,
        pack_dir / "blender_engine",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
    )

    specs_dir = pack_dir / "specs"
    lipsync_dir = pack_dir / "lipsync"
    assets_dir = pack_dir / "assets"
    audio_dir = pack_dir / "audio"
    for d in (specs_dir, lipsync_dir, assets_dir, audio_dir):
        d.mkdir(parents=True, exist_ok=True)

    fps = project.render.fps or 24
    is_vertical = project.render.aspect_ratio == "9:16"
    base_h = project.render.resolution_height or 1080
    width = ((base_h if is_vertical else int(round(base_h * 16 / 9))) // 2) * 2
    height = ((int(round(base_h * 16 / 9)) if is_vertical else base_h) // 2) * 2

    vo_path = project.audio.voiceover_path
    has_vo = bool(vo_path and Path(vo_path).exists())
    vo_rel: Optional[str] = None
    if has_vo and vo_path:
        vo_dest = audio_dir / Path(vo_path).name
        shutil.copy2(vo_path, vo_dest)
        vo_rel = f"audio/{vo_dest.name}"

    bgm_rel: Optional[str] = None
    if project.audio.bgm_path and Path(project.audio.bgm_path).exists():
        bgm_dest = audio_dir / Path(project.audio.bgm_path).name
        shutil.copy2(project.audio.bgm_path, bgm_dest)
        bgm_rel = f"audio/{bgm_dest.name}"

    ass_rel: Optional[str] = None
    if project.audio.captions_enabled and project.audio.captions and project.audio.caption_style != "none":
        ass_path = write_ass_subtitles(
            project.audio.captions,
            pack_dir / "captions.ass",
            width,
            height,
            project.audio.caption_style,
        )
        if ass_path:
            ass_rel = "captions.ass"

    scene_entries = []
    for idx, sc in enumerate(project.scenes):
        duration = max(0.5, sc.end_sec - sc.start_sec)
        frames = max(12, int(round(duration * fps)))
        sc_dict = sc.model_dump()

        if sc.custom_asset_path and Path(sc.custom_asset_path).exists():
            asset_dest = assets_dir / Path(sc.custom_asset_path).name
            shutil.copy2(sc.custom_asset_path, asset_dest)
            sc_dict["custom_asset_rel"] = f"assets/{asset_dest.name}"

        lipsync_rel: Optional[str] = None
        if sc.template in ("character_stage", "dialogue_skit"):
            slice_wav = None
            if has_vo and vo_path:
                sw = lipsync_dir / f"slice_{idx:03d}.wav"
                try:
                    slice_audio_to_wav(vo_path, sc.start_sec, sc.end_sec, str(sw))
                    slice_wav = str(sw)
                except Exception:
                    slice_wav = None
            ls_json = lipsync_dir / f"lipsync_{idx:03d}.json"
            generate_lipsync_cues(slice_wav, duration, ls_json)
            lipsync_rel = f"lipsync/{ls_json.name}"

        spec_payload = {
            "scene": sc_dict,
            "render": {
                "width": width,
                "height": height,
                "scale": 100,
                "fps": fps,
                "frames": frames,
                "engine": "CYCLES",
                "samples": 64,
                "use_gpu": True,
                "compute_device": "OPTIX",
                "subdivision_level": 2,
            },
            "lipsync_rel": lipsync_rel,
        }
        spec_file = specs_dir / f"scene_{idx:03d}_spec.json"
        spec_file.write_text(json.dumps(spec_payload, indent=2), encoding="utf-8")
        scene_entries.append({"index": idx, "spec_rel": f"specs/{spec_file.name}"})

    manifest = {
        "project_id": project.id,
        "project_name": project.name,
        "fps": fps,
        "width": width,
        "height": height,
        "voiceover_rel": vo_rel,
        "bgm_rel": bgm_rel,
        "bgm_volume": project.audio.bgm_volume,
        "ass_rel": ass_rel,
        "scenes": scene_entries,
    }
    (pack_dir / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    (pack_dir / "render_colab.py").write_text(COLAB_RUNNER_PY, encoding="utf-8")
    (pack_dir / "Anim_Colab_Renderer.ipynb").write_text(
        json.dumps(_build_colab_notebook(), indent=2),
        encoding="utf-8",
    )

    zip_path = EXPORT_PACKS_DIR / f"render_pack_{project.id}.zip"
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for file_path in pack_dir.rglob("*"):
            if file_path.is_file():
                zf.write(file_path, file_path.relative_to(pack_dir).as_posix())
    return zip_path

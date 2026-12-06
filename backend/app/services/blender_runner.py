from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path
from typing import Callable, Optional

from app.config import BLENDER_ENGINE_DIR
from app.services.system_service import find_blender_executable


FRAME_RE = re.compile(r"Fra:(\d+)")


def run_blender_scene(
    scene_payload: dict,
    out_frames_dir: Path,
    out_blend_path: Path,
    progress_cb: Optional[Callable[[int, str], None]] = None,
    cancel_check: Optional[Callable[[], bool]] = None,
) -> Path:
    blender_exe = find_blender_executable()
    if not blender_exe:
        raise RuntimeError("Blender executable not found. Please install Blender first.")

    out_frames_dir.mkdir(parents=True, exist_ok=True)
    spec_path = out_frames_dir.parent / f"{out_blend_path.stem}_spec.json"
    spec_path.write_text(json.dumps(scene_payload, indent=2), encoding="utf-8")

    script_path = BLENDER_ENGINE_DIR / "generate_scene.py"
    cmd = [
        blender_exe,
        "-b",
        "--factory-startup",
        "-P",
        str(script_path),
        "--",
        "--spec",
        str(spec_path),
        "--out-dir",
        str(out_frames_dir),
        "--save-blend",
        str(out_blend_path),
    ]

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )

    import threading
    import time

    stop_watch = threading.Event()
    last_reported = 0

    def _watch_frames() -> None:
        nonlocal last_reported
        while not stop_watch.is_set():
            try:
                if cancel_check and cancel_check():
                    proc.terminate()
                    break
                cnt = len(list(out_frames_dir.glob("frame_*.png")))
                if cnt > last_reported and progress_cb:
                    last_reported = cnt
                    progress_cb(cnt, f"Rendered frame {cnt}")
            except Exception:
                pass
            time.sleep(0.8)

    watcher = threading.Thread(target=_watch_frames, daemon=True)
    watcher.start()

    last_lines: list[str] = []
    assert proc.stdout is not None
    for line in proc.stdout:
        if cancel_check and cancel_check():
            proc.terminate()
            stop_watch.set()
            proc.wait(timeout=5)
            raise RuntimeError("Render cancelled by user.")
        stripped = line.strip()
        if stripped:
            last_lines.append(stripped)
            if len(last_lines) > 40:
                last_lines.pop(0)
        m = FRAME_RE.search(stripped)
        if m and progress_cb:
            fnum = int(m.group(1))
            if fnum > last_reported:
                last_reported = fnum
                progress_cb(fnum, stripped)

    rc = proc.wait(timeout=3600)
    stop_watch.set()
    watcher.join(timeout=1.0)
    if rc != 0:
        tail = "\n".join(last_lines[-15:])
        raise RuntimeError(f"Blender exited with code {rc}.\n{tail}")

    return out_blend_path

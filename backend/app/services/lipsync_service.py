from __future__ import annotations

import json
import subprocess
import wave
from pathlib import Path
from typing import Optional

import numpy as np

from app.services.system_service import find_rhubarb_executable


# Maps Rhubarb visemes (A-H, X) to mouth openness (0..1) and mouth width (0.5..1.2)
VISEME_OPENNESS = {
    "X": (0.0, 0.9),   # Idle / closed
    "A": (0.05, 0.95), # Closed P/B/M
    "B": (0.28, 1.0),  # Slightly open K/S/T
    "C": (0.55, 1.05), # Open E/AE
    "D": (0.95, 1.1),  # Wide open AA
    "E": (0.65, 0.78), # Rounded O/AO
    "F": (0.35, 0.65), # Pursed U/W/OO
    "G": (0.22, 0.95), # F/V
    "H": (0.45, 1.0),  # L
}


def generate_lipsync_cues(
    wav_path: Optional[str],
    duration_sec: float,
    out_json_path: Path,
    fast_mode: bool = False,
) -> Path:
    """
    Produces a Rhubarb-compatible mouthCues JSON file.
    Uses Rhubarb CLI in final mode when available; uses instant RMS amplitude
    envelope in draft/fast_mode (or when Rhubarb isn't installed).
    """
    rhubarb_exe = None if fast_mode else find_rhubarb_executable()
    if rhubarb_exe and wav_path and Path(wav_path).exists():
        try:
            res = subprocess.run(
                [rhubarb_exe, "-f", "json", "-o", str(out_json_path), str(wav_path)],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if res.returncode == 0 and out_json_path.exists():
                return out_json_path
        except Exception:
            pass

    cues: list[dict] = []
    if wav_path and Path(wav_path).exists() and Path(wav_path).suffix.lower() == ".wav":
        try:
            with wave.open(wav_path, "rb") as wf:
                rate = wf.getframerate()
                n_channels = wf.getnchannels()
                sampwidth = wf.getsampwidth()
                raw = wf.readframes(wf.getnframes())

            if sampwidth == 2 and rate > 0:
                samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
                if n_channels > 1:
                    samples = samples.reshape(-1, n_channels).mean(axis=1)
                step_sec = 1.0 / 20.0
                step_samples = max(1, int(rate * step_sec))
                peak = max(0.02, float(np.percentile(np.abs(samples), 98)))
                t = 0.0
                for i in range(0, len(samples), step_samples):
                    chunk = samples[i : i + step_samples]
                    rms = float(np.sqrt(np.mean(chunk ** 2))) / peak
                    if rms < 0.08:
                        v = "X"
                    elif rms < 0.22:
                        v = "B"
                    elif rms < 0.42:
                        v = "C"
                    elif rms < 0.65:
                        v = "E"
                    else:
                        v = "D"
                    end_t = min(duration_sec, t + step_sec)
                    cues.append({"start": round(t, 3), "end": round(end_t, 3), "value": v})
                    t = end_t
        except Exception:
            cues = []

    if not cues:
        # Clean synthetic speech cadence fallback when no audio is attached
        pattern = ["X", "C", "D", "B", "E", "C", "X", "D", "F", "B"]
        step = 0.14
        t = 0.0
        idx = 0
        while t < duration_sec:
            nxt = min(duration_sec, t + step)
            cues.append({"start": round(t, 3), "end": round(nxt, 3), "value": pattern[idx % len(pattern)]})
            t = nxt
            idx += 1

    out_json_path.write_text(json.dumps({"mouthCues": cues}, indent=2), encoding="utf-8")
    return out_json_path

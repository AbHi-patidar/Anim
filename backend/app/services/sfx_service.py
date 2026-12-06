from __future__ import annotations

import wave
from pathlib import Path
from typing import Optional

import numpy as np

from app.config import SFX_DIR


def _write_wav(path: Path, samples: np.ndarray, rate: int = 24000) -> None:
    clipped = np.clip(samples, -0.95, 0.95)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(pcm.tobytes())


def ensure_sfx_library() -> dict[str, Path]:
    rate = 24000
    files: dict[str, Path] = {}

    pop_path = SFX_DIR / "pop.wav"
    if not pop_path.exists():
        t = np.linspace(0, 0.14, int(rate * 0.14), endpoint=False)
        freq = 320 + 680 * np.exp(-t * 28.0)
        sig = 0.65 * np.sin(2 * np.pi * freq * t) * np.exp(-t * 26.0)
        _write_wav(pop_path, sig, rate)
    files["pop"] = pop_path

    whoosh_path = SFX_DIR / "whoosh.wav"
    if not whoosh_path.exists():
        rng = np.random.default_rng(42)
        n = int(rate * 0.35)
        t = np.linspace(0, 0.35, n, endpoint=False)
        noise = rng.normal(0, 1, n)
        # Simple moving-average lowpass sweep feel
        kernel = np.ones(18) / 18.0
        smooth = np.convolve(noise, kernel, mode="same")
        env = np.sin(np.pi * t / 0.35) ** 1.4
        _write_wav(whoosh_path, 0.45 * smooth * env, rate)
    files["whoosh"] = whoosh_path

    boom_path = SFX_DIR / "boom.wav"
    if not boom_path.exists():
        t = np.linspace(0, 0.55, int(rate * 0.55), endpoint=False)
        freq = 120 * np.exp(-t * 5.0) + 42
        sig = 0.75 * np.sin(2 * np.pi * freq * t) * np.exp(-t * 5.2)
        _write_wav(boom_path, sig, rate)
    files["boom"] = boom_path

    ding_path = SFX_DIR / "ding.wav"
    if not ding_path.exists():
        t = np.linspace(0, 0.45, int(rate * 0.45), endpoint=False)
        sig = 0.45 * (np.sin(2 * np.pi * 880 * t) + 0.5 * np.sin(2 * np.pi * 1320 * t)) * np.exp(-t * 7.5)
        _write_wav(ding_path, sig, rate)
    files["ding"] = ding_path

    bell_path = SFX_DIR / "bike_bell.wav"
    if not bell_path.exists():
        dur = 0.65
        t = np.linspace(0, dur, int(rate * dur), endpoint=False)
        sig = np.zeros_like(t)
        for offset in (0.0, 0.16):
            mask = t >= offset
            lt = np.maximum(0.0, t - offset)
            ring = (
                0.55 * np.sin(2 * np.pi * 2150 * lt)
                + 0.30 * np.sin(2 * np.pi * 3225 * lt)
                + 0.15 * np.sin(2 * np.pi * 4300 * lt)
            ) * np.exp(-lt * 10.5)
            sig[mask] += ring[mask]
        _write_wav(bell_path, 0.55 * sig, rate)
    files["bike_bell"] = bell_path

    return files


def build_sfx_track(cues: list[tuple[float, str]], total_duration: float, out_wav: Path) -> Optional[Path]:
    active = [(t, cue) for (t, cue) in cues if cue and cue != "none"]
    if not active or total_duration <= 0.2:
        return None

    lib = ensure_sfx_library()
    rate = 24000
    total_samples = max(1, int(total_duration * rate))
    mix = np.zeros(total_samples, dtype=np.float32)

    for start_sec, cue_name in active:
        wav_p = lib.get(cue_name)
        if not wav_p or not wav_p.exists():
            continue
        with wave.open(str(wav_p), "rb") as wf:
            raw = wf.readframes(wf.getnframes())
        sfx_arr = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        idx = max(0, min(total_samples - 1, int(start_sec * rate)))
        end_idx = min(total_samples, idx + len(sfx_arr))
        mix[idx:end_idx] += sfx_arr[: end_idx - idx] * 0.65

    _write_wav(out_wav, mix, rate)
    return out_wav


def build_bgm_track(preset: str, total_duration: float, out_wav: Path) -> Optional[Path]:
    """
    Synthesizes a warm, non-intrusive background music bed tailored to story mood.
    Supported presets: emotional_piano, lofi_chill, upbeat_story.
    """
    if not preset or preset == "none" or total_duration <= 0.5:
        return None

    rate = 24000
    n_samples = max(1, int(total_duration * rate))
    t = np.linspace(0.0, total_duration, n_samples, endpoint=False, dtype=np.float32)

    if preset == "upbeat_story":
        # C - G - Am - F lively plucked progression (~2.0s per chord)
        chords = [(261.63, 329.63, 392.00), (196.00, 246.94, 392.00), (220.00, 261.63, 329.63), (174.61, 220.00, 349.23)]
        chord_dur = 2.0
    elif preset == "lofi_chill":
        # Warm electric piano 7th voicings (~3.0s per chord)
        chords = [(220.00, 261.63, 329.63, 392.00), (174.61, 220.00, 261.63, 329.63), (261.63, 329.63, 392.00, 493.88), (196.00, 246.94, 293.66, 349.23)]
        chord_dur = 3.0
    else:  # emotional_piano
        # Tender Am - F - C - G felt piano progression (~3.2s per chord)
        chords = [(220.00, 261.63, 329.63), (174.61, 220.00, 261.63), (261.63, 329.63, 392.00), (196.00, 246.94, 293.66)]
        chord_dur = 3.2

    music = np.zeros(n_samples, dtype=np.float32)
    step = int(chord_dur * rate)
    chord_t = np.linspace(0.0, chord_dur, step, endpoint=False, dtype=np.float32)

    # Felt piano envelope: soft attack, gentle decay + warm octave pad
    env_pad = np.minimum(1.0, chord_t / 0.12) * np.exp(-chord_t * 0.45)

    for idx_start in range(0, n_samples, step):
        seg_len = min(step, n_samples - idx_start)
        seg_t = chord_t[:seg_len]
        seg_env = env_pad[:seg_len]
        c_idx = (idx_start // step) % len(chords)
        freqs = chords[c_idx]
        block = np.zeros(seg_len, dtype=np.float32)

        for n_i, f in enumerate(freqs):
            # Stagger arpeggio notes slightly for human piano feel
            delay = n_i * (0.28 if preset == "emotional_piano" else 0.16)
            nt = np.maximum(0.0, seg_t - delay)
            active = (seg_t >= delay).astype(np.float32)
            note_env = active * np.minimum(1.0, nt / 0.035) * np.exp(-nt * 0.72)
            tone = 0.70 * np.sin(2.0 * np.pi * f * nt) + 0.18 * np.sin(4.0 * np.pi * f * nt)
            block += tone * note_env * 0.24

        # Subtle warm bass root note
        root_f = freqs[0] * 0.5
        block += 0.22 * np.sin(2.0 * np.pi * root_f * seg_t) * seg_env
        music[idx_start : idx_start + seg_len] += block

    # Smooth overall fade in (0.6s) and fade out (1.4s)
    fade_in = min(n_samples, int(0.6 * rate))
    fade_out = min(n_samples, int(1.4 * rate))
    if fade_in > 0:
        music[:fade_in] *= np.linspace(0.0, 1.0, fade_in, dtype=np.float32)
    if fade_out > 0:
        music[-fade_out:] *= np.linspace(1.0, 0.0, fade_out, dtype=np.float32)

    # Soft normalize so mixing at bgm_volume=0.14 is consistent
    peak = float(np.max(np.abs(music)))
    if peak > 0.01:
        music = (music / peak) * 0.65

    _write_wav(out_wav, music, rate)
    return out_wav

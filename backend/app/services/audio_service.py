from __future__ import annotations

import json
import os
import subprocess
import uuid
import wave
from pathlib import Path
from typing import Optional

import edge_tts
import httpx

from app.config import UPLOADS_DIR, VOICES_FILE
from app.models.project import CaptionSegment, CaptionStyle, CaptionWord
from app.services.system_service import find_ffmpeg_executable, find_ffprobe_executable


TTS_VOICES = [
    {"id": "en-US-ChristopherNeural", "label": "Christopher (US Male - Crisp)"},
    {"id": "en-US-AriaNeural", "label": "Aria (US Female - Expressive)"},
    {"id": "en-US-GuyNeural", "label": "Guy (US Male - Narrator)"},
    {"id": "en-GB-RyanNeural", "label": "Ryan (UK Male - Explainer)"},
    {"id": "en-IN-PrabhatNeural", "label": "Prabhat (IN English Male)"},
    {"id": "en-IN-NeerjaNeural", "label": "Neerja (IN English Female)"},
    {"id": "hi-IN-MadhurNeural", "label": "Madhur (Hindi / Hinglish Male)"},
    {"id": "hi-IN-SwaraNeural", "label": "Swara (Hindi / Hinglish Female)"},
]


def probe_audio_duration(audio_path: str) -> float:
    path = Path(audio_path)
    if not path.exists():
        return 0.0

    if path.suffix.lower() == ".wav":
        try:
            with wave.open(str(path), "rb") as wf:
                frames = wf.getnframes()
                rate = wf.getframerate()
                if rate > 0:
                    return round(frames / float(rate), 3)
        except Exception:
            pass

    ffprobe = find_ffprobe_executable()
    if ffprobe:
        try:
            res = subprocess.run(
                [
                    ffprobe,
                    "-v",
                    "error",
                    "-show_entries",
                    "format=duration",
                    "-of",
                    "default=noprint_wrappers=1:nokey=1",
                    str(path),
                ],
                capture_output=True,
                text=True,
                timeout=15,
            )
            if res.returncode == 0 and res.stdout.strip():
                return round(float(res.stdout.strip()), 3)
        except Exception:
            pass
    return 0.0


def convert_to_wav_16k(input_path: str, output_wav: str) -> str:
    ffmpeg = find_ffmpeg_executable()
    if not ffmpeg:
        raise RuntimeError("FFmpeg not found. Please install FFmpeg first.")
    res = subprocess.run(
        [
            ffmpeg,
            "-y",
            "-i",
            input_path,
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            output_wav,
        ],
        capture_output=True,
        text=True,
        timeout=120,
    )
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg audio conversion failed: {res.stderr}")
    return output_wav


def slice_audio_to_wav(input_path: str, start_sec: float, end_sec: float, output_wav: str) -> str:
    ffmpeg = find_ffmpeg_executable()
    if not ffmpeg:
        raise RuntimeError("FFmpeg not found.")
    duration = max(0.25, end_sec - start_sec)
    res = subprocess.run(
        [
            ffmpeg,
            "-y",
            "-ss",
            f"{start_sec:.3f}",
            "-t",
            f"{duration:.3f}",
            "-i",
            input_path,
            "-ac",
            "1",
            "-ar",
            "16000",
            "-c:a",
            "pcm_s16le",
            output_wav,
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg audio slice failed: {res.stderr}")
    return output_wav


async def generate_edge_tts(text: str, voice: str, out_path: Path) -> tuple[str, float]:
    mp3_path = out_path.with_suffix(".mp3")
    communicate = edge_tts.Communicate(text=text, voice=voice)
    await communicate.save(str(mp3_path))
    wav_path = out_path.with_suffix(".wav")
    if find_ffmpeg_executable():
        convert_to_wav_16k(str(mp3_path), str(wav_path))
        dur = probe_audio_duration(str(wav_path))
        return str(wav_path), dur
    dur = probe_audio_duration(str(mp3_path))
    return str(mp3_path), dur


def generate_offline_tts(text: str, out_path: Path) -> tuple[str, float]:
    import pyttsx3

    wav_path = out_path.with_suffix(".wav")
    engine = pyttsx3.init()
    engine.setProperty("rate", 165)
    engine.save_to_file(text, str(wav_path))
    engine.runAndWait()
    dur = probe_audio_duration(str(wav_path))
    return str(wav_path), dur


def list_saved_cloned_voices() -> list[dict]:
    if not VOICES_FILE.exists():
        return []
    try:
        return json.loads(VOICES_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def _save_cloned_voice_entry(entry: dict) -> None:
    voices = list_saved_cloned_voices()
    voices = [v for v in voices if v.get("voice_id") != entry.get("voice_id")]
    voices.insert(0, entry)
    VOICES_FILE.write_text(json.dumps(voices, indent=2), encoding="utf-8")


async def clone_voice_elevenlabs(name: str, sample_path: Path, api_key: str) -> dict:
    key = (api_key or os.environ.get("ELEVENLABS_API_KEY", "")).strip()
    if not key:
        raise ValueError("ElevenLabs API key is required for cloud voice cloning.")

    async with httpx.AsyncClient(timeout=60.0) as client:
        with sample_path.open("rb") as f:
            files = {"files": (sample_path.name, f, "audio/wav")}
            data = {"name": name, "description": "Created via Anim 3D Video Studio"}
            resp = await client.post(
                "https://api.elevenlabs.io/v1/voices/add",
                headers={"xi-api-key": key},
                data=data,
                files=files,
            )
    if resp.status_code >= 400:
        raise RuntimeError(f"ElevenLabs voice clone error ({resp.status_code}): {resp.text}")

    payload = resp.json()
    entry = {
        "voice_id": payload["voice_id"],
        "name": name,
        "provider": "elevenlabs",
    }
    _save_cloned_voice_entry(entry)
    return entry


async def synthesize_elevenlabs(text: str, voice_id: str, api_key: str, out_path: Path) -> tuple[str, float]:
    key = (api_key or os.environ.get("ELEVENLABS_API_KEY", "")).strip()
    if not key:
        raise ValueError("ElevenLabs API key is required to synthesize in your cloned voice.")

    url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}"
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(
            url,
            headers={
                "xi-api-key": key,
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
            },
            json={
                "text": text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {"stability": 0.45, "similarity_boost": 0.8},
            },
        )
    if resp.status_code >= 400:
        raise RuntimeError(f"ElevenLabs TTS error ({resp.status_code}): {resp.text}")

    mp3_path = out_path.with_suffix(".mp3")
    mp3_path.write_bytes(resp.content)
    wav_path = out_path.with_suffix(".wav")
    if find_ffmpeg_executable():
        convert_to_wav_16k(str(mp3_path), str(wav_path))
        return str(wav_path), probe_audio_duration(str(wav_path))
    return str(mp3_path), probe_audio_duration(str(mp3_path))


def transcribe_word_level(audio_path: str, model_size: str = "tiny") -> list[CaptionSegment]:
    os.environ.setdefault("HF_HUB_DISABLE_XET", "1")
    import numpy as np
    from faster_whisper import WhisperModel

    src = Path(audio_path)
    wav_path = src
    if src.suffix.lower() != ".wav":
        wav_path = src.with_suffix(".16k.wav")
        convert_to_wav_16k(str(src), str(wav_path))

    with wave.open(str(wav_path), "rb") as wf:
        rate = wf.getframerate()
        n_channels = wf.getnchannels()
        sampwidth = wf.getsampwidth()
        raw = wf.readframes(wf.getnframes())

    if sampwidth != 2:
        wav_16k = src.with_suffix(".16k.wav")
        convert_to_wav_16k(str(src), str(wav_16k))
        with wave.open(str(wav_16k), "rb") as wf:
            rate = wf.getframerate()
            n_channels = wf.getnchannels()
            raw = wf.readframes(wf.getnframes())

    audio_np = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
    if n_channels > 1:
        audio_np = audio_np.reshape(-1, n_channels).mean(axis=1)
    if rate != 16000 and rate > 0:
        target_len = int(len(audio_np) * 16000 / rate)
        audio_np = np.interp(
            np.linspace(0, len(audio_np) - 1, target_len),
            np.arange(len(audio_np)),
            audio_np,
        ).astype(np.float32)

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments_iter, _info = model.transcribe(audio_np, word_timestamps=True, vad_filter=True)

    results: list[CaptionSegment] = []
    for idx, seg in enumerate(segments_iter):
        words: list[CaptionWord] = []
        if seg.words:
            for w in seg.words:
                txt = (w.word or "").strip()
                if txt:
                    words.append(CaptionWord(word=txt, start=round(float(w.start), 3), end=round(float(w.end), 3)))
        text = (seg.text or "").strip()
        if text:
            results.append(
                CaptionSegment(
                    id=f"cap-{idx + 1}-{uuid.uuid4().hex[:4]}",
                    start=round(float(seg.start), 3),
                    end=round(float(seg.end), 3),
                    text=text,
                    words=words,
                )
            )
    return results


def _fmt_ass_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = seconds % 60
    cs = int(round((s - int(s)) * 100))
    sec_int = int(s)
    if cs >= 100:
        cs = 99
    return f"{h}:{m:02d}:{sec_int:02d}.{cs:02d}"


def write_ass_subtitles(
    captions: list[CaptionSegment],
    out_ass_path: Path,
    width: int,
    height: int,
    style_name: CaptionStyle,
) -> Optional[Path]:
    if style_name == "none" or not captions:
        return None

    is_vertical = height > width
    if style_name == "shorts_highlight":
        font_size = 74 if is_vertical else 58
        margin_v = 320 if is_vertical else 90
        primary_col = "&H00FFFFFF"
        highlight_col = "&H0000E5FF"  # Bright yellow-cyan in ASS BGR
        outline = 5
    elif style_name == "youtube_bold":
        font_size = 64 if is_vertical else 52
        margin_v = 220 if is_vertical else 75
        primary_col = "&H00FFFFFF"
        highlight_col = "&H0000D4FF"
        outline = 4
    else:  # clean_minimal
        font_size = 48 if is_vertical else 38
        margin_v = 180 if is_vertical else 55
        primary_col = "&H00F8FAFC"
        highlight_col = "&H00F8FAFC"
        outline = 2

    has_devanagari = any("\u0900" <= ch <= "\u097f" for seg in captions for ch in (seg.text or ""))
    font_name = "Nirmala UI" if has_devanagari else "Arial"

    header = f"""[Script Info]
Title: Anim 3D Captions
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font_name},{font_size},{highlight_col},{primary_col},&H000B0F19,&H80000000,-1,0,0,0,100,100,0,0,1,{outline},2,2,40,40,{margin_v},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events: list[str] = []
    for seg in captions:
        if seg.words and style_name in ("shorts_highlight", "youtube_bold"):
            # Group into 3-4 words per visual beat for punchy YouTube/Shorts pacing
            chunk_size = 3 if is_vertical else 5
            for i in range(0, len(seg.words), chunk_size):
                chunk = seg.words[i : i + chunk_size]
                c_start = chunk[0].start
                c_end = chunk[-1].end
                parts = []
                for w in chunk:
                    dur_cs = max(8, int(round((w.end - w.start) * 100)))
                    parts.append(f"{{\\kf{dur_cs}}}{w.word}")
                line_text = " ".join(parts)
                events.append(
                    f"Dialogue: 0,{_fmt_ass_time(c_start)},{_fmt_ass_time(c_end)},Default,,0,0,0,,{line_text}"
                )
        else:
            events.append(
                f"Dialogue: 0,{_fmt_ass_time(seg.start)},{_fmt_ass_time(seg.end)},Default,,0,0,0,,{seg.text}"
            )

    out_ass_path.write_text(header + "\n".join(events) + "\n", encoding="utf-8")
    return out_ass_path

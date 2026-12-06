from __future__ import annotations

import base64
import json
import shutil
import uuid
from pathlib import Path
from typing import Optional

from app.config import CHARACTERS_DIR, CHARACTERS_MANIFEST_FILE
from app.models.project import CharacterPack


CHARACTER_SLOTS = [
    {"id": "head_base", "label": "Head Base"},
    {"id": "hair_front", "label": "Hair"},
    {"id": "body_standing", "label": "Body (Standing)"},
    {"id": "body_sitting", "label": "Body (Sitting)"},
    {"id": "eyes_normal", "label": "Eyes: Normal"},
    {"id": "eyes_half_lidded", "label": "Eyes: Half-Lidded (Bored)"},
    {"id": "eyes_wide", "label": "Eyes: Wide (Shocked)"},
    {"id": "eyes_angry", "label": "Eyes: Angry"},
    {"id": "eyes_blink", "label": "Eyes: Blink"},
    {"id": "mouth_closed", "label": "Mouth: Closed"},
    {"id": "mouth_open", "label": "Mouth: Open (O)"},
    {"id": "mouth_wide", "label": "Mouth: Wide Talk"},
    {"id": "mouth_grin", "label": "Mouth: Toothy Grin"},
    {"id": "mouth_round", "label": "Mouth: Round (U/O)"},
]


def _ensure_starter_characters() -> None:
    if CHARACTERS_MANIFEST_FILE.exists():
        return
    starters = [
        CharacterPack(
            id="char-chibi-hero",
            name="Chibi Hero (Messy Hair)",
            shirt_color="#38BDF8",
            hair_color="#3E2723",
            skin_color="#F5C6A5",
            hair_style="messy",
        ),
        CharacterPack(
            id="char-curly-friend",
            name="Curly Friend (Red Hair)",
            shirt_color="#EC4899",
            hair_color="#7F1D1D",
            skin_color="#FBD5C0",
            hair_style="curly",
        ),
    ]
    _save_manifest(starters)


def _save_manifest(items: list[CharacterPack]) -> None:
    CHARACTERS_MANIFEST_FILE.write_text(
        json.dumps([i.model_dump() for i in items], indent=2),
        encoding="utf-8",
    )


def list_characters() -> list[CharacterPack]:
    _ensure_starter_characters()
    try:
        raw = json.loads(CHARACTERS_MANIFEST_FILE.read_text(encoding="utf-8"))
        return [CharacterPack.model_validate(item) for item in raw]
    except Exception:
        return []


def get_character(char_id: Optional[str]) -> Optional[CharacterPack]:
    chars = list_characters()
    if not char_id:
        return chars[0] if chars else None
    return next((c for c in chars if c.id == char_id), chars[0] if chars else None)


def create_character(
    name: str,
    shirt_color: str = "#38BDF8",
    hair_color: str = "#3E2723",
    skin_color: str = "#F5C6A5",
    hair_style: str = "messy",
) -> CharacterPack:
    _ensure_starter_characters()
    cid = f"char-{uuid.uuid4().hex[:8]}"
    (CHARACTERS_DIR / cid).mkdir(parents=True, exist_ok=True)
    hs = hair_style if hair_style in ("messy", "curly", "spiky", "bob") else "messy"
    pack = CharacterPack(
        id=cid,
        name=name.strip() or "Custom Character",
        shirt_color=shirt_color,
        hair_color=hair_color,
        skin_color=skin_color,
        hair_style=hs,  # type: ignore[arg-type]
    )
    items = list_characters()
    items.insert(0, pack)
    _save_manifest(items)
    return pack


def save_slot_base64(char_id: str, slot_name: str, data_url: str) -> CharacterPack:
    items = list_characters()
    target = next((c for c in items if c.id == char_id), None)
    if not target:
        raise ValueError("Character not found")

    if "," in data_url:
        _, b64 = data_url.split(",", 1)
    else:
        b64 = data_url
    raw_bytes = base64.b64decode(b64)

    cdir = CHARACTERS_DIR / char_id
    cdir.mkdir(parents=True, exist_ok=True)
    slot_path = cdir / f"{slot_name}.png"
    slot_path.write_bytes(raw_bytes)

    target.slots[slot_name] = str(slot_path)
    _save_manifest(items)
    return target


def save_slot_upload(char_id: str, slot_name: str, file_obj) -> CharacterPack:
    items = list_characters()
    target = next((c for c in items if c.id == char_id), None)
    if not target:
        raise ValueError("Character not found")

    cdir = CHARACTERS_DIR / char_id
    cdir.mkdir(parents=True, exist_ok=True)
    slot_path = cdir / f"{slot_name}.png"
    with slot_path.open("wb") as out:
        shutil.copyfileobj(file_obj, out)

    target.slots[slot_name] = str(slot_path)
    _save_manifest(items)
    return target


def delete_character(char_id: str) -> bool:
    items = list_characters()
    target = next((c for c in items if c.id == char_id), None)
    if not target:
        return False
    cdir = CHARACTERS_DIR / char_id
    if cdir.exists():
        shutil.rmtree(cdir, ignore_errors=True)
    _save_manifest([c for c in items if c.id != char_id])
    return True

from __future__ import annotations

from fastapi import APIRouter, File, HTTPException, UploadFile
from pydantic import BaseModel

from app.models.project import CharacterPack
from app.services.characters_service import (
    CHARACTER_SLOTS,
    create_character,
    delete_character,
    list_characters,
    save_slot_base64,
    save_slot_upload,
)

router = APIRouter(prefix="/api/characters", tags=["characters"])


class CreateCharacterRequest(BaseModel):
    name: str = "My Drawn Character"
    shirt_color: str = "#38BDF8"
    hair_color: str = "#3E2723"
    skin_color: str = "#F5C6A5"
    hair_style: str = "messy"


class SaveSlotRequest(BaseModel):
    data_url: str


@router.get("")
def get_characters() -> dict:
    return {
        "characters": [c.model_dump() for c in list_characters()],
        "slots": CHARACTER_SLOTS,
    }


@router.post("", response_model=CharacterPack)
def new_character(req: CreateCharacterRequest) -> CharacterPack:
    return create_character(
        name=req.name,
        shirt_color=req.shirt_color,
        hair_color=req.hair_color,
        skin_color=req.skin_color,
        hair_style=req.hair_style,
    )


@router.post("/{char_id}/slot/{slot_name}", response_model=CharacterPack)
def update_slot_canvas(char_id: str, slot_name: str, req: SaveSlotRequest) -> CharacterPack:
    try:
        return save_slot_base64(char_id, slot_name, req.data_url)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.post("/{char_id}/slot-upload/{slot_name}", response_model=CharacterPack)
async def upload_slot_png(char_id: str, slot_name: str, file: UploadFile = File(...)) -> CharacterPack:
    try:
        return save_slot_upload(char_id, slot_name, file.file)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc))


@router.delete("/{char_id}")
def remove_character(char_id: str) -> dict:
    if not delete_character(char_id):
        raise HTTPException(status_code=404, detail="Character not found")
    return {"deleted": char_id}

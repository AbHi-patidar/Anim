from __future__ import annotations

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from app.models.project import AssetItem
from app.services.assets_service import (
    FREE_ASSET_SOURCES,
    delete_asset,
    list_assets,
    save_uploaded_asset,
)

router = APIRouter(prefix="/api/assets", tags=["assets"])


@router.get("")
def get_assets() -> dict:
    return {
        "assets": [a.model_dump() for a in list_assets()],
        "free_sources": FREE_ASSET_SOURCES,
    }


@router.post("/upload", response_model=AssetItem)
async def upload_asset(
    name: str = Form(""),
    category: str = Form("prop"),
    tags: str = Form(""),
    file: UploadFile = File(...),
) -> AssetItem:
    try:
        return save_uploaded_asset(
            filename=file.filename or "asset.glb",
            file_obj=file.file,
            name=name,
            category=category,
            tags_raw=tags,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.delete("/{asset_id}")
def remove_asset(asset_id: str) -> dict:
    if not delete_asset(asset_id):
        raise HTTPException(status_code=404, detail="Asset not found")
    return {"deleted": asset_id}

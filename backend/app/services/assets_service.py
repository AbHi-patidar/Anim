from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path
from typing import Optional

from app.config import ASSETS_DIR, ASSETS_MANIFEST_FILE
from app.models.project import AssetItem


FREE_ASSET_SOURCES = [
    {
        "name": "Quaternius (CC0 3D Packs)",
        "url": "https://quaternius.com",
        "note": "Free stylized characters, animals, food, nature & modular buildings (.glb/.fbx)",
    },
    {
        "name": "Kenney.nl (CC0 3D Assets)",
        "url": "https://kenney.nl/assets?q=3d",
        "note": "Free low-poly city, furniture, food, UI & character kits (.glb/.fbx)",
    },
    {
        "name": "Poly.pizza (CC0 / CC-BY)",
        "url": "https://poly.pizza",
        "note": "Search thousands of lightweight 3D props & animals as .glb",
    },
    {
        "name": "Adobe Mixamo (Free Characters & Animations)",
        "url": "https://www.mixamo.com",
        "note": "Free rigged 3D characters + walk/talk/dance/sit animations (.fbx)",
    },
]


def list_assets() -> list[AssetItem]:
    if not ASSETS_MANIFEST_FILE.exists():
        return []
    try:
        raw = json.loads(ASSETS_MANIFEST_FILE.read_text(encoding="utf-8"))
        items = [AssetItem.model_validate(item) for item in raw]
        return [it for it in items if Path(it.file_path).exists()]
    except Exception:
        return []


def _save_manifest(items: list[AssetItem]) -> None:
    ASSETS_MANIFEST_FILE.write_text(
        json.dumps([i.model_dump() for i in items], indent=2),
        encoding="utf-8",
    )


def save_uploaded_asset(
    filename: str,
    file_obj,
    name: str,
    category: str,
    tags_raw: str,
) -> AssetItem:
    ext = Path(filename).suffix.lower()
    if ext not in {".glb", ".gltf", ".fbx", ".obj", ".blend"}:
        raise ValueError("Supported 3D asset formats: .glb, .gltf, .fbx, .obj, .blend")

    asset_id = f"asset-{uuid.uuid4().hex[:8]}"
    cat = category if category in ("character", "prop", "environment") else "prop"
    dest_dir = ASSETS_DIR / cat
    dest_dir.mkdir(parents=True, exist_ok=True)
    dest_path = dest_dir / f"{asset_id}_{Path(filename).name}"

    with dest_path.open("wb") as out:
        shutil.copyfileobj(file_obj, out)

    tags = [t.strip().lower() for t in tags_raw.split(",") if t.strip()]
    for w in Path(name).stem.lower().replace("-", " ").replace("_", " ").split():
        if w not in tags:
            tags.append(w)

    item = AssetItem(
        id=asset_id,
        name=name.strip() or Path(filename).stem,
        category=cat,  # type: ignore[arg-type]
        tags=tags,
        file_path=str(dest_path),
        file_ext=ext,
        size_bytes=dest_path.stat().st_size,
    )
    items = list_assets()
    items.insert(0, item)
    _save_manifest(items)
    return item


def delete_asset(asset_id: str) -> bool:
    items = list_assets()
    target = next((i for i in items if i.id == asset_id), None)
    if not target:
        return False
    try:
        Path(target.file_path).unlink(missing_ok=True)
    except Exception:
        pass
    _save_manifest([i for i in items if i.id != asset_id])
    return True


def match_asset_by_text(text: str) -> Optional[AssetItem]:
    lower = (text or "").lower()
    for item in list_assets():
        for tag in item.tags:
            if tag and tag in lower:
                return item
    return None

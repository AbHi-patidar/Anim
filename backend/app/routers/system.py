from __future__ import annotations

from fastapi import APIRouter

from app.models.project import HardwareInfo, SystemProfileId, SystemProfileSettings
from app.services.system_service import (
    PROFILE_PRESETS,
    get_hardware_info,
    save_active_settings,
)

router = APIRouter(prefix="/api/system", tags=["system"])


@router.get("/info", response_model=HardwareInfo)
def system_info() -> HardwareInfo:
    return get_hardware_info()


@router.get("/presets")
def system_presets() -> dict[str, dict]:
    return {k: v.model_dump() for k, v in PROFILE_PRESETS.items()}


@router.post("/profile/{profile_id}", response_model=SystemProfileSettings)
def apply_preset(profile_id: SystemProfileId) -> SystemProfileSettings:
    preset = PROFILE_PRESETS[profile_id].model_copy(deep=True)
    return save_active_settings(preset)


@router.put("/settings", response_model=SystemProfileSettings)
def update_custom_settings(settings: SystemProfileSettings) -> SystemProfileSettings:
    return save_active_settings(settings)

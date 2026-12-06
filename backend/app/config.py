from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
BLENDER_ENGINE_DIR = BACKEND_DIR / "blender_engine"
STORAGE_DIR = BACKEND_DIR / "app" / "storage"
PROJECTS_DIR = STORAGE_DIR / "projects"
UPLOADS_DIR = STORAGE_DIR / "uploads"
RENDERS_DIR = STORAGE_DIR / "renders"
ASSETS_DIR = STORAGE_DIR / "assets"
CHARACTERS_DIR = STORAGE_DIR / "characters"
SFX_DIR = STORAGE_DIR / "sfx"
EXPORT_PACKS_DIR = STORAGE_DIR / "export_packs"
TOOLS_DIR = ROOT_DIR / "tools"
SYSTEM_SETTINGS_FILE = STORAGE_DIR / "system_settings.json"
VOICES_FILE = STORAGE_DIR / "cloned_voices.json"
ASSETS_MANIFEST_FILE = STORAGE_DIR / "assets_manifest.json"
CHARACTERS_MANIFEST_FILE = STORAGE_DIR / "characters_manifest.json"

for _d in (PROJECTS_DIR, UPLOADS_DIR, RENDERS_DIR, ASSETS_DIR, CHARACTERS_DIR, SFX_DIR, EXPORT_PACKS_DIR, TOOLS_DIR):
    _d.mkdir(parents=True, exist_ok=True)

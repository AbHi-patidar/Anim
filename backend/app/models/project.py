from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal, Optional
from pydantic import BaseModel, Field


TemplateType = Literal[
    "explainer_chart",
    "character_stage",
    "dialogue_skit",
    "comparison_split",
    "timeline_map",
    "story_2d",
]
VisualStyle = Literal["story_2d", "toon_story", "studio_3d"]
PoseType = Literal["standing", "sitting_bed", "sitting_chair", "riding_bike"]
EyeState = Literal["normal", "half_lidded", "wide", "angry", "wink", "sad", "teary"]
ComicFx = Literal["none", "speed_lines", "sweat_drop", "sparkle", "rain", "heart", "tear_drop", "chain_arrows"]
CameraFx = Literal["none", "impact_zoom", "camera_shake", "whip_pan"]
SfxCue = Literal["none", "pop", "whoosh", "boom", "ding", "bike_bell"]
PartnerRole = Literal["none", "elder", "friend", "student", "shopkeeper"]
BgmPreset = Literal["auto", "none", "emotional_piano", "lofi_chill", "upbeat_story"]

HeadAction = Literal["auto", "idle_bob", "nod_yes", "shake_no", "tilt_curious", "excited_bob"]
TorsoPosture = Literal["auto", "upright", "lean_forward", "slouch", "bounce"]
ArmAction = Literal[
    "auto",
    "relaxed",
    "wave",
    "point_out",
    "point_up",
    "on_hip",
    "crossed",
    "on_head",
    "rest_on_table",
    "hold_prop",
    "thumbs_up",
]
LegsAction = Literal["auto", "standing", "walk_cycle", "sitting_bed", "sitting_chair", "jump"]
MouthMode = Literal["auto_lipsync", "toothy_grin", "flat_bored", "shocked_o", "warm_smile", "sad_frown"]
EnvironmentType = Literal[
    "studio",
    "cozy_room",
    "city_street",
    "nature_park",
    "mountains",
    "garage",
    "city_lookout",
    "classroom",
    "kitchen",
    "cafe",
    "office",
    "space",
    "stage_podcast",
]
PropType = Literal["none", "laptop", "phone", "megaphone", "trophy", "coffee_cup", "coin", "rupee_note", "umbrella", "bag", "bike", "helmet"]
CameraAngle = Literal["pan", "zoom", "orbit", "close_up"]
LightingPreset = Literal["studio", "neon_dark", "warm_key", "clean_daylight"]
AnimationAction = Literal[
    "chart_grow",
    "chart_pulse",
    "title_reveal",
    "character_talk",
    "character_present",
    "character_celebrate",
]
AspectRatio = Literal["16:9", "9:16"]
RenderEngine = Literal["EEVEE", "CYCLES"]
SystemProfileId = Literal["eco_laptop", "balanced_workstation", "studio_gpu", "custom"]
CaptionStyle = Literal["youtube_bold", "shorts_highlight", "clean_minimal", "none"]
VoiceProvider = Literal["upload", "edge_tts", "offline_tts", "elevenlabs_clone"]


class ChartBarItem(BaseModel):
    label: str
    value: float
    color: Optional[str] = None


class TimelineNode(BaseModel):
    label: str
    detail: str = ""


class ComparisonSide(BaseModel):
    label: str
    value: str = ""
    points: list[str] = Field(default_factory=list)
    color: str = "#3B82F6"


class SceneSpec(BaseModel):
    id: str
    title: str = "Scene 1"
    narration: str = ""
    start_sec: float = 0.0
    end_sec: float = 4.0
    template: TemplateType = "explainer_chart"
    visual_style: VisualStyle = "toon_story"
    environment: EnvironmentType = "studio"
    prop: PropType = "none"
    camera_angle: CameraAngle = "orbit"
    lighting: LightingPreset = "studio"
    action: AnimationAction = "chart_grow"
    headline: str = "Key Insight"
    subtitle_text: str = ""
    accent_color: str = "#3B82F6"
    bg_color: str = "#0F172A"
    chart_bars: list[ChartBarItem] = Field(
        default_factory=lambda: [
            ChartBarItem(label="Q1", value=35.0),
            ChartBarItem(label="Q2", value=58.0),
            ChartBarItem(label="Q3", value=82.0),
            ChartBarItem(label="Q4", value=100.0),
        ]
    )
    # 2-Character Dialogue fields
    speaker_turn: Literal["A", "B", "both"] = "A"
    show_partner: bool = False
    partner_role: PartnerRole = "none"
    speech_bubble: str = ""
    partner_shirt_color: str = "#EC4899"
    partner_mood: Literal["neutral", "excited", "explaining", "shocked", "thinking", "sad", "warm"] = "neutral"
    # Comparison Split fields
    compare_left: ComparisonSide = Field(
        default_factory=lambda: ComparisonSide(label="Option A", value="2x", points=["Fast Setup", "Low Cost"], color="#3B82F6")
    )
    compare_right: ComparisonSide = Field(
        default_factory=lambda: ComparisonSide(label="Option B", value="10x", points=["Full Scale", "Pro Quality"], color="#10B981")
    )
    # Timeline Map fields
    timeline_steps: list[TimelineNode] = Field(
        default_factory=lambda: [
            TimelineNode(label="2024", detail="Idea"),
            TimelineNode(label="2025", detail="Launch"),
            TimelineNode(label="2026", detail="Scale"),
        ]
    )
    # Optional custom uploaded .glb / .blend / .fbx asset
    custom_asset_id: Optional[str] = None
    custom_asset_path: Optional[str] = None

    character_shirt_color: str = "#2563EB"
    character_hair_color: str = "#3E2723"
    character_mood: Literal["neutral", "excited", "explaining", "shocked", "thinking", "sad", "warm"] = "explaining"
    # 2D Storytime / Animate / AE FX + Per-Body-Part Controls
    pose: PoseType = "standing"
    has_helmet: bool = False
    eye_state: EyeState = "normal"
    head_action: HeadAction = "auto"
    torso_posture: TorsoPosture = "auto"
    left_arm_action: ArmAction = "auto"
    right_arm_action: ArmAction = "auto"
    legs_action: LegsAction = "auto"
    mouth_mode: MouthMode = "auto_lipsync"
    comic_fx: ComicFx = "none"
    camera_fx: CameraFx = "none"
    sfx_cue: SfxCue = "none"
    paper_grain: bool = True
    character_id: Optional[str] = None
    cached_clip_path: Optional[str] = None
    cached_clip_hash: Optional[str] = None


class CharacterPack(BaseModel):
    id: str
    name: str
    shirt_color: str = "#38BDF8"
    hair_color: str = "#3E2723"
    skin_color: str = "#F5C6A5"
    hair_style: Literal["messy", "curly", "spiky", "bob"] = "messy"
    slots: dict[str, str] = Field(default_factory=dict)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class AssetItem(BaseModel):
    id: str
    name: str
    category: Literal["character", "prop", "environment"] = "prop"
    tags: list[str] = Field(default_factory=list)
    file_path: str
    file_ext: str
    size_bytes: int = 0
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class CaptionWord(BaseModel):
    word: str
    start: float
    end: float


class CaptionSegment(BaseModel):
    id: str
    start: float
    end: float
    text: str
    words: list[CaptionWord] = Field(default_factory=list)


class AudioConfig(BaseModel):
    provider: VoiceProvider = "edge_tts"
    voiceover_path: Optional[str] = None
    voiceover_duration: float = 0.0
    bgm_path: Optional[str] = None
    bgm_preset: BgmPreset = "auto"
    bgm_volume: float = 0.14
    tts_voice: str = "en-US-ChristopherNeural"
    elevenlabs_voice_id: Optional[str] = None
    elevenlabs_voice_name: Optional[str] = None
    captions_enabled: bool = True
    caption_style: CaptionStyle = "shorts_highlight"
    captions: list[CaptionSegment] = Field(default_factory=list)


class RenderConfig(BaseModel):
    aspect_ratio: AspectRatio = "16:9"
    resolution_height: int = 1080
    resolution_scale: int = 100
    fps: int = 24
    engine: RenderEngine = "EEVEE"
    samples: int = 16
    use_gpu: bool = False


class Project(BaseModel):
    id: str
    name: str
    description: str = ""
    default_template: TemplateType = "explainer_chart"
    visual_style: VisualStyle = "toon_story"
    script_raw: str = ""
    scenes: list[SceneSpec] = Field(default_factory=list)
    audio: AudioConfig = Field(default_factory=AudioConfig)
    render: RenderConfig = Field(default_factory=RenderConfig)
    last_render_url: Optional[str] = None
    last_blend_paths: list[str] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    updated_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class SystemProfileSettings(BaseModel):
    profile_id: SystemProfileId = "eco_laptop"
    engine: RenderEngine = "EEVEE"
    compute_device: Literal["CPU", "CUDA", "OPTIX", "HIP"] = "CPU"
    draft_scale: int = 50
    final_scale: int = 100
    eevee_samples: int = 16
    cycles_samples: int = 32
    default_fps: int = 24
    shadow_resolution: int = 1024
    subdivision_level: int = 1
    whisper_model: Literal["tiny", "base", "small", "medium"] = "tiny"
    max_concurrent_renders: int = 1
    local_voice_clone_allowed: bool = False


class HardwareInfo(BaseModel):
    cpu_name: str
    cpu_cores: int
    cpu_threads: int
    ram_gb: float
    gpu_name: str
    has_nvidia_gpu: bool
    blender_path: Optional[str]
    blender_version: Optional[str]
    ffmpeg_path: Optional[str]
    ffmpeg_version: Optional[str]
    rhubarb_path: Optional[str]
    recommended_profile: SystemProfileId
    active_settings: SystemProfileSettings


class RenderJobStatus(BaseModel):
    job_id: str
    project_id: str
    status: Literal["queued", "preparing", "lipsync", "rendering", "compositing", "completed", "failed"] = "queued"
    progress_percent: float = 0.0
    current_scene_index: int = 0
    total_scenes: int = 0
    current_frame: int = 0
    total_frames: int = 0
    message: str = "Queued"
    logs: list[str] = Field(default_factory=list)
    output_video_url: Optional[str] = None
    blend_files: list[str] = Field(default_factory=list)
    error: Optional[str] = None
    mode: Literal["draft", "final"] = "final"

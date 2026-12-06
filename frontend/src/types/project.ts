export type TemplateType =
  | "explainer_chart"
  | "character_stage"
  | "dialogue_skit"
  | "comparison_split"
  | "timeline_map"
  | "story_2d";
export type VisualStyle = "story_2d" | "toon_story" | "studio_3d";
export type PoseType = "standing" | "sitting_bed" | "sitting_chair" | "riding_bike";
export type EyeState = "normal" | "half_lidded" | "wide" | "angry" | "wink" | "sad" | "teary";
export type ComicFx = "none" | "speed_lines" | "sweat_drop" | "sparkle" | "rain" | "heart" | "tear_drop" | "chain_arrows";
export type CameraFx = "none" | "impact_zoom" | "camera_shake" | "whip_pan";
export type SfxCue = "none" | "pop" | "whoosh" | "boom" | "ding" | "bike_bell";
export type PartnerRole = "none" | "elder" | "friend" | "student" | "shopkeeper";
export type BgmPreset = "auto" | "none" | "emotional_piano" | "lofi_chill" | "upbeat_story";
export type HeadAction = "auto" | "idle_bob" | "nod_yes" | "shake_no" | "tilt_curious" | "excited_bob";
export type TorsoPosture = "auto" | "upright" | "lean_forward" | "slouch" | "bounce";
export type ArmAction =
  | "auto"
  | "relaxed"
  | "wave"
  | "point_out"
  | "point_up"
  | "on_hip"
  | "crossed"
  | "on_head"
  | "rest_on_table"
  | "hold_prop"
  | "thumbs_up";
export type LegsAction = "auto" | "standing" | "walk_cycle" | "sitting_bed" | "sitting_chair" | "jump";
export type MouthMode = "auto_lipsync" | "toothy_grin" | "flat_bored" | "shocked_o" | "warm_smile" | "sad_frown";

export interface CharacterPack {
  id: string;
  name: string;
  shirt_color: string;
  hair_color: string;
  skin_color: string;
  hair_style: "messy" | "curly" | "spiky" | "bob";
  slots: Record<string, string>;
  created_at: string;
}
export type EnvironmentType =
  | "studio"
  | "cozy_room"
  | "city_street"
  | "nature_park"
  | "mountains"
  | "garage"
  | "city_lookout"
  | "classroom"
  | "kitchen"
  | "cafe"
  | "office"
  | "space"
  | "stage_podcast";
export type PropType = "none" | "laptop" | "phone" | "megaphone" | "trophy" | "coffee_cup" | "coin" | "rupee_note" | "umbrella" | "bag" | "bike" | "helmet";
export type CameraAngle = "pan" | "zoom" | "orbit" | "close_up";
export type LightingPreset = "studio" | "neon_dark" | "warm_key" | "clean_daylight";
export type AnimationAction =
  | "chart_grow"
  | "chart_pulse"
  | "title_reveal"
  | "character_talk"
  | "character_present"
  | "character_celebrate";
export type AspectRatio = "16:9" | "9:16";
export type RenderEngine = "EEVEE" | "CYCLES";
export type SystemProfileId = "eco_laptop" | "balanced_workstation" | "studio_gpu" | "custom";
export type CaptionStyle = "youtube_bold" | "shorts_highlight" | "clean_minimal" | "none";
export type VoiceProvider = "upload" | "edge_tts" | "offline_tts" | "elevenlabs_clone";
export type MoodType = "neutral" | "excited" | "explaining" | "shocked" | "thinking" | "sad" | "warm";

export interface ChartBarItem {
  label: string;
  value: number;
  color?: string | null;
}

export interface TimelineNode {
  label: string;
  detail: string;
}

export interface ComparisonSide {
  label: string;
  value: string;
  points: string[];
  color: string;
}

export interface AssetItem {
  id: string;
  name: string;
  category: "character" | "prop" | "environment";
  tags: string[];
  file_path: string;
  file_ext: string;
  size_bytes: number;
  created_at: string;
}

export interface SceneSpec {
  id: string;
  title: string;
  narration: string;
  start_sec: number;
  end_sec: number;
  template: TemplateType;
  visual_style: VisualStyle;
  environment: EnvironmentType;
  prop: PropType;
  camera_angle: CameraAngle;
  lighting: LightingPreset;
  action: AnimationAction;
  headline: string;
  subtitle_text: string;
  accent_color: string;
  bg_color: string;
  chart_bars: ChartBarItem[];
  speaker_turn: "A" | "B" | "both";
  show_partner?: boolean;
  partner_role?: PartnerRole;
  speech_bubble?: string;
  partner_shirt_color: string;
  partner_mood: MoodType;
  compare_left: ComparisonSide;
  compare_right: ComparisonSide;
  timeline_steps: TimelineNode[];
  custom_asset_id?: string | null;
  custom_asset_path?: string | null;
  character_shirt_color: string;
  character_hair_color?: string;
  character_mood: MoodType;
  pose?: PoseType;
  has_helmet?: boolean;
  eye_state?: EyeState;
  head_action?: HeadAction;
  torso_posture?: TorsoPosture;
  left_arm_action?: ArmAction;
  right_arm_action?: ArmAction;
  legs_action?: LegsAction;
  mouth_mode?: MouthMode;
  comic_fx?: ComicFx;
  camera_fx?: CameraFx;
  sfx_cue?: SfxCue;
  paper_grain?: boolean;
  character_id?: string | null;
  cached_clip_path?: string | null;
  cached_clip_hash?: string | null;
}

export interface CaptionWord {
  word: string;
  start: number;
  end: number;
}

export interface CaptionSegment {
  id: string;
  start: number;
  end: number;
  text: string;
  words: CaptionWord[];
}

export interface AudioConfig {
  provider: VoiceProvider;
  voiceover_path?: string | null;
  voiceover_duration: number;
  bgm_path?: string | null;
  bgm_preset?: BgmPreset;
  bgm_volume: number;
  tts_voice: string;
  elevenlabs_voice_id?: string | null;
  elevenlabs_voice_name?: string | null;
  captions_enabled: boolean;
  caption_style: CaptionStyle;
  captions: CaptionSegment[];
}

export interface RenderConfig {
  aspect_ratio: AspectRatio;
  resolution_height: number;
  resolution_scale: number;
  fps: number;
  engine: RenderEngine;
  samples: number;
  use_gpu: boolean;
}

export interface Project {
  id: string;
  name: string;
  description: string;
  default_template: TemplateType;
  visual_style: VisualStyle;
  script_raw: string;
  scenes: SceneSpec[];
  audio: AudioConfig;
  render: RenderConfig;
  last_render_url?: string | null;
  last_blend_paths: string[];
  created_at: string;
  updated_at: string;
}

export interface SystemProfileSettings {
  profile_id: SystemProfileId;
  engine: RenderEngine;
  compute_device: "CPU" | "CUDA" | "OPTIX" | "HIP";
  draft_scale: number;
  final_scale: number;
  eevee_samples: number;
  cycles_samples: number;
  default_fps: number;
  shadow_resolution: number;
  subdivision_level: number;
  whisper_model: "tiny" | "base" | "small" | "medium";
  max_concurrent_renders: number;
  local_voice_clone_allowed: boolean;
}

export interface HardwareInfo {
  cpu_name: string;
  cpu_cores: number;
  cpu_threads: number;
  ram_gb: number;
  gpu_name: string;
  has_nvidia_gpu: boolean;
  blender_path?: string | null;
  blender_version?: string | null;
  ffmpeg_path?: string | null;
  ffmpeg_version?: string | null;
  rhubarb_path?: string | null;
  recommended_profile: SystemProfileId;
  active_settings: SystemProfileSettings;
}

export interface RenderJobStatus {
  job_id: string;
  project_id: string;
  status: "queued" | "preparing" | "lipsync" | "rendering" | "compositing" | "completed" | "failed";
  progress_percent: number;
  current_scene_index: number;
  total_scenes: number;
  current_frame: number;
  total_frames: number;
  message: string;
  logs: string[];
  output_video_url?: string | null;
  blend_files: string[];
  error?: string | null;
  mode: "draft" | "final";
}

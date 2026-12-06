import type {
  AspectRatio,
  AssetItem,
  CharacterPack,
  HardwareInfo,
  Project,
  RenderJobStatus,
  SystemProfileId,
  SystemProfileSettings,
  TemplateType,
  VisualStyle,
  VoiceProvider,
} from "../types/project";

async function req<T>(url: string, init?: RequestInit): Promise<T> {
  const res = await fetch(url, init);
  if (!res.ok) {
    const rawText = await res.text().catch(() => "");
    let msg = `HTTP ${res.status}`;
    if (rawText) {
      try {
        const data = JSON.parse(rawText);
        msg = data.detail || msg;
      } catch {
        msg = rawText;
      }
    }
    throw new Error(msg);
  }
  return res.json();
}

export const api = {
  getSystemInfo: () => req<HardwareInfo>("/api/system/info"),
  applySystemProfile: (profileId: SystemProfileId) =>
    req<SystemProfileSettings>(`/api/system/profile/${profileId}`, { method: "POST" }),
  saveSystemSettings: (settings: SystemProfileSettings) =>
    req<SystemProfileSettings>("/api/system/settings", {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(settings),
    }),

  listProjects: () => req<Project[]>("/api/projects"),
  getProject: (id: string) => req<Project>(`/api/projects/${id}`),
  createProject: (name: string, template: TemplateType, aspect_ratio: AspectRatio) =>
    req<Project>("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, template, aspect_ratio }),
    }),
  saveProject: (project: Project) =>
    req<Project>(`/api/projects/${project.id}`, {
      method: "PUT",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(project),
    }),
  deleteProject: (id: string) => req<{ deleted: string }>(`/api/projects/${id}`, { method: "DELETE" }),
  autoGenerateScenes: (
    projectId: string,
    scriptText: string,
    useExistingCaptions = true,
    preferredTemplate?: TemplateType
  ) =>
    req<Project>(`/api/projects/${projectId}/auto-scenes`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        script_text: scriptText,
        use_existing_captions: useExistingCaptions,
        preferred_template: preferredTemplate || null,
      }),
    }),

  listVoices: () =>
    req<{
      edge_tts: { id: string; label: string }[];
      cloned_voices: { voice_id: string; name: string; provider: string }[];
    }>("/api/audio/voices"),

  uploadVoiceover: (projectId: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return req<Project>(`/api/audio/upload-voiceover/${projectId}`, { method: "POST", body: fd });
  },
  uploadBgm: (projectId: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return req<Project>(`/api/audio/upload-bgm/${projectId}`, { method: "POST", body: fd });
  },
  cloneVoice: (name: string, apiKey: string, sample: File) => {
    const fd = new FormData();
    fd.append("name", name);
    fd.append("api_key", apiKey);
    fd.append("sample", sample);
    return req<{ voice_id: string; name: string; provider: string }>("/api/audio/clone-voice", {
      method: "POST",
      body: fd,
    });
  },
  generateTts: (payload: {
    project_id: string;
    text: string;
    provider: VoiceProvider;
    tts_voice: string;
    elevenlabs_voice_id?: string | null;
    elevenlabs_api_key?: string;
    auto_transcribe: boolean;
  }) =>
    req<Project>("/api/audio/generate-tts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  transcribeAudio: (projectId: string, whisperModel?: string) =>
    req<Project>("/api/audio/transcribe", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ project_id: projectId, whisper_model: whisperModel || null }),
    }),

  startRender: (
    projectId: string,
    mode: "draft" | "final",
    onlySceneIndex?: number,
    forceRerender = false
  ) =>
    req<RenderJobStatus>("/api/render/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        project_id: projectId,
        mode,
        only_scene_index: onlySceneIndex ?? null,
        force_rerender: forceRerender,
      }),
    }),
  autoGenerateVideo: (payload: {
    project_id: string;
    script_text: string;
    visual_style: VisualStyle;
    aspect_ratio: AspectRatio;
    provider: VoiceProvider;
    tts_voice: string;
    elevenlabs_voice_id?: string | null;
    elevenlabs_api_key?: string;
    gemini_api_key?: string;
    mode: "draft" | "final";
  }) =>
    req<RenderJobStatus>("/api/render/auto-generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  getRenderJob: (jobId: string) => req<RenderJobStatus>(`/api/render/jobs/${jobId}`),
  listRenderJobs: () => req<RenderJobStatus[]>("/api/render/jobs"),
  exportColabPackUrl: (projectId: string) => `/api/render/export-pack/${projectId}`,

  listAssets: () =>
    req<{
      assets: AssetItem[];
      free_sources: { name: string; url: string; note: string }[];
    }>("/api/assets"),
  uploadAsset: (name: string, category: string, tags: string, file: File) => {
    const fd = new FormData();
    fd.append("name", name);
    fd.append("category", category);
    fd.append("tags", tags);
    fd.append("file", file);
    return req<AssetItem>("/api/assets/upload", { method: "POST", body: fd });
  },
  deleteAsset: (assetId: string) =>
    req<{ deleted: string }>(`/api/assets/${assetId}`, { method: "DELETE" }),

  listCharacters: () =>
    req<{
      characters: CharacterPack[];
      slots: { id: string; label: string }[];
    }>("/api/characters"),
  createCharacter: (payload: {
    name: string;
    shirt_color: string;
    hair_color: string;
    skin_color: string;
    hair_style: string;
  }) =>
    req<CharacterPack>("/api/characters", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  saveCharacterSlot: (charId: string, slotName: string, dataUrl: string) =>
    req<CharacterPack>(`/api/characters/${charId}/slot/${slotName}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ data_url: dataUrl }),
    }),
  uploadCharacterSlot: (charId: string, slotName: string, file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return req<CharacterPack>(`/api/characters/${charId}/slot-upload/${slotName}`, {
      method: "POST",
      body: fd,
    });
  },
  deleteCharacter: (charId: string) =>
    req<{ deleted: string }>(`/api/characters/${charId}`, { method: "DELETE" }),
};

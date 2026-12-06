import React, { useEffect, useState } from "react";
import { Box, Clapperboard, Cpu, Film, FolderPlus, Mic, Palette, Save, Trash2, Wand2 } from "lucide-react";
import { api } from "./api/client";
import { AssetLibraryPanel } from "./components/AssetLibraryPanel";
import { AudioCaptions } from "./components/AudioCaptions";
import { AutoGeneratePanel } from "./components/AutoGeneratePanel";
import { CharacterStudio } from "./components/CharacterStudio";
import { RenderQueue } from "./components/RenderQueue";
import { SceneEditor } from "./components/SceneEditor";
import { SystemProfilePanel } from "./components/SystemProfilePanel";
import { TemplatePicker } from "./components/TemplatePicker";
import type {
  AspectRatio,
  AssetItem,
  CharacterPack,
  HardwareInfo,
  Project,
  SystemProfileId,
  SystemProfileSettings,
  TemplateType,
} from "./types/project";

type Tab = "auto" | "scenes" | "draw" | "audio" | "assets" | "render" | "templates" | "system";

export default function App() {
  const [hw, setHw] = useState<HardwareInfo | null>(null);
  const [projects, setProjects] = useState<Project[]>([]);
  const [assets, setAssets] = useState<AssetItem[]>([]);
  const [freeSources, setFreeSources] = useState<{ name: string; url: string; note: string }[]>([]);
  const [characters, setCharacters] = useState<CharacterPack[]>([]);
  const [charSlots, setCharSlots] = useState<{ id: string; label: string }[]>([]);
  const [activeId, setActiveId] = useState<string | null>(null);
  const [tab, setTab] = useState<Tab>("auto");
  const [saving, setSaving] = useState(false);
  const [toast, setToast] = useState<string | null>(null);

  const showToast = (msg: string) => {
    setToast(msg);
    setTimeout(() => setToast(null), 3000);
  };

  const refreshAssets = async () => {
    const res = await api.listAssets();
    setAssets(res.assets);
    setFreeSources(res.free_sources);
  };

  const refreshCharacters = async () => {
    const res = await api.listCharacters();
    setCharacters(res.characters);
    setCharSlots(res.slots);
  };

  const refreshAll = async () => {
    const [h, list, assetRes, charRes] = await Promise.all([
      api.getSystemInfo(),
      api.listProjects(),
      api.listAssets(),
      api.listCharacters(),
    ]);
    setHw(h);
    setProjects(list);
    setAssets(assetRes.assets);
    setFreeSources(assetRes.free_sources);
    setCharacters(charRes.characters);
    setCharSlots(charRes.slots);
    if (!activeId && list.length > 0) setActiveId(list[0].id);
  };

  useEffect(() => {
    refreshAll().catch((e) => showToast(e.message));
  }, []);

  const activeProject = projects.find((p) => p.id === activeId) || null;

  const updateActiveLocal = (updated: Project) => {
    setProjects((prev) => prev.map((p) => (p.id === updated.id ? updated : p)));
  };

  const saveProject = async (proj: Project) => {
    setSaving(true);
    try {
      const saved = await api.saveProject(proj);
      updateActiveLocal(saved);
      showToast("Project saved.");
    } finally {
      setSaving(false);
    }
  };

  const handleCreateProject = async (name: string, tpl: TemplateType, aspect: AspectRatio) => {
    const created = await api.createProject(name, tpl, aspect);
    setProjects((prev) => [created, ...prev]);
    setActiveId(created.id);
    setTab("auto");
    showToast(`Created "${created.name}"`);
  };

  const handleDeleteProject = async (id: string) => {
    await api.deleteProject(id);
    const remaining = projects.filter((p) => p.id !== id);
    setProjects(remaining);
    setActiveId(remaining[0]?.id || null);
  };

  const handleAutoScenes = async (scriptText: string, preferred?: TemplateType) => {
    if (!activeProject) return;
    await api.saveProject(activeProject);
    const updated = await api.autoGenerateScenes(activeProject.id, scriptText, true, preferred);
    updateActiveLocal(updated);
    showToast(`Planned ${updated.scenes.length} editable scenes.`);
  };

  const handleApplyPreset = async (pid: SystemProfileId) => {
    await api.applySystemProfile(pid);
    const h = await api.getSystemInfo();
    setHw(h);
    showToast(`Switched system profile to ${pid}`);
  };

  const handleSaveCustomSettings = async (s: SystemProfileSettings) => {
    await api.saveSystemSettings(s);
    const h = await api.getSystemInfo();
    setHw(h);
    showToast("Saved custom machine settings.");
  };

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-badge">2D+3D</span>
          <div>
            <div>Anim Studio</div>
            <div className="muted">Storytime + Blender bpy</div>
          </div>
        </div>

        <button className="btn btn-primary" onClick={() => setTab("templates")}>
          <FolderPlus size={15} /> New Video Project
        </button>

        <div style={{ display: "flex", flexDirection: "column", gap: 8, overflowY: "auto" }}>
          <div className="muted" style={{ fontWeight: 600 }}>PROJECTS ({projects.length})</div>
          {projects.map((p) => (
            <div
              key={p.id}
              className={`project-item ${p.id === activeId && tab !== "templates" ? "active" : ""}`}
              onClick={() => {
                setActiveId(p.id);
                if (tab === "templates" || tab === "system") setTab("auto");
              }}
            >
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <strong style={{ fontSize: 13 }}>{p.name}</strong>
                <button
                  className="btn btn-danger"
                  style={{ padding: "2px 6px", fontSize: 11 }}
                  onClick={(e) => {
                    e.stopPropagation();
                    handleDeleteProject(p.id);
                  }}
                >
                  <Trash2 size={11} />
                </button>
              </div>
              <div className="muted">
                {p.render.aspect_ratio} • {p.scenes.length} scenes • {p.visual_style || "story_2d"}
              </div>
            </div>
          ))}
        </div>

        {hw && (
          <div className="scene-card" style={{ marginTop: "auto" }}>
            <div style={{ fontSize: 12, fontWeight: 600, marginBottom: 4 }}>
              Profile: {hw.active_settings.profile_id}
            </div>
            <div className="muted">
              {hw.ram_gb} GB RAM • {hw.active_settings.engine} ({hw.active_settings.compute_device})
            </div>
            <button
              className="btn"
              style={{ marginTop: 8, width: "100%", fontSize: 12 }}
              onClick={() => setTab("system")}
            >
              <Cpu size={13} /> Hardware Settings
            </button>
          </div>
        )}
      </aside>

      <main className="main-area">
        <header className="topbar">
          <div className="tabs">
            <button className={`tab-btn ${tab === "auto" ? "active" : ""}`} onClick={() => setTab("auto")}>
              <Wand2 size={14} /> Auto-Generate
            </button>
            <button className={`tab-btn ${tab === "scenes" ? "active" : ""}`} onClick={() => setTab("scenes")}>
              <Clapperboard size={14} /> Edit Scenes ({activeProject?.scenes.length || 0})
            </button>
            <button className={`tab-btn ${tab === "draw" ? "active" : ""}`} onClick={() => setTab("draw")}>
              <Palette size={14} /> Draw Character ({characters.length})
            </button>
            <button className={`tab-btn ${tab === "audio" ? "active" : ""}`} onClick={() => setTab("audio")}>
              <Mic size={14} /> Audio &amp; Captions
            </button>
            <button className={`tab-btn ${tab === "assets" ? "active" : ""}`} onClick={() => setTab("assets")}>
              <Box size={14} /> 3D Assets ({assets.length})
            </button>
            <button className={`tab-btn ${tab === "render" ? "active" : ""}`} onClick={() => setTab("render")}>
              <Film size={14} /> Render &amp; Colab
            </button>
            <button className={`tab-btn ${tab === "templates" ? "active" : ""}`} onClick={() => setTab("templates")}>
              <FolderPlus size={14} /> Templates
            </button>
            <button className={`tab-btn ${tab === "system" ? "active" : ""}`} onClick={() => setTab("system")}>
              <Cpu size={14} /> System
            </button>
          </div>

          <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
            {toast && <span className="pill ok">{toast}</span>}
            {activeProject && (
              <button className="btn btn-primary" disabled={saving} onClick={() => saveProject(activeProject)}>
                <Save size={14} /> {saving ? "Saving..." : "Save Project"}
              </button>
            )}
          </div>
        </header>

        {tab === "templates" && <TemplatePicker onCreate={handleCreateProject} />}

        {tab === "system" && (
          <SystemProfilePanel
            hw={hw}
            onRefresh={() => refreshAll()}
            onApplyPreset={handleApplyPreset}
            onSaveCustom={handleSaveCustomSettings}
          />
        )}

        {tab === "draw" && (
          <CharacterStudio characters={characters} slots={charSlots} onRefresh={refreshCharacters} />
        )}

        {tab === "assets" && (
          <AssetLibraryPanel assets={assets} freeSources={freeSources} onRefresh={refreshAssets} />
        )}

        {tab === "auto" && activeProject && (
          <AutoGeneratePanel
            project={activeProject}
            onProjectUpdated={updateActiveLocal}
            onJumpToEdit={() => setTab("scenes")}
          />
        )}

        {tab === "scenes" && activeProject && (
          <SceneEditor
            project={activeProject}
            assets={assets}
            characters={characters}
            onChange={updateActiveLocal}
            onSaveProject={saveProject}
            onAutoGenerate={handleAutoScenes}
          />
        )}

        {tab === "audio" && activeProject && (
          <AudioCaptions project={activeProject} hw={hw} onChange={updateActiveLocal} />
        )}

        {tab === "render" && activeProject && (
          <RenderQueue
            project={activeProject}
            hw={hw}
            onChange={updateActiveLocal}
            onSaveProject={saveProject}
          />
        )}
      </main>
    </div>
  );
}

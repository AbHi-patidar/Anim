import React, { useState } from "react";
import { Cpu, HardDrive, Monitor, RefreshCw, Sliders } from "lucide-react";
import type { HardwareInfo, SystemProfileId, SystemProfileSettings } from "../types/project";

interface Props {
  hw: HardwareInfo | null;
  onRefresh: () => void;
  onApplyPreset: (id: SystemProfileId) => Promise<void>;
  onSaveCustom: (s: SystemProfileSettings) => Promise<void>;
}

const PROFILE_LABELS: Record<SystemProfileId, { title: string; desc: string }> = {
  eco_laptop: {
    title: "Eco / Laptop (8 GB RAM, iGPU)",
    desc: "EEVEE fast rasterization, 50% draft previews, Whisper tiny (int8), low-memory geometry.",
  },
  balanced_workstation: {
    title: "Balanced Workstation (16 GB+ RAM)",
    desc: "Higher EEVEE/Cycles samples, 75% draft previews, Whisper small, 2048px shadows.",
  },
  studio_gpu: {
    title: "Studio GPU (NVIDIA RTX / Dedicated)",
    desc: "Cycles GPU (OPTIX/CUDA) + denoiser, high samples, Whisper medium, 4096px shadows.",
  },
  custom: {
    title: "Custom Machine Override",
    desc: "Manually tune engine, device, resolution scale, samples, FPS, and Whisper model.",
  },
};

export const SystemProfilePanel: React.FC<Props> = ({
  hw,
  onRefresh,
  onApplyPreset,
  onSaveCustom,
}) => {
  const [draft, setDraft] = useState<SystemProfileSettings | null>(hw?.active_settings || null);
  const [saving, setSaving] = useState(false);

  React.useEffect(() => {
    if (hw?.active_settings) setDraft(hw.active_settings);
  }, [hw]);

  if (!hw || !draft) return <div className="card">Detecting system hardware...</div>;

  const updateField = <K extends keyof SystemProfileSettings>(k: K, v: SystemProfileSettings[K]) => {
    setDraft((prev) => (prev ? { ...prev, profile_id: "custom", [k]: v } : prev));
  };

  return (
    <div className="content">
      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
          <h3 style={{ margin: 0 }}>
            <Monitor size={17} /> Local Machine & Tooling Check
          </h3>
          <button className="btn" onClick={onRefresh}>
            <RefreshCw size={14} /> Re-Detect Hardware
          </button>
        </div>

        <div className="grid-3">
          <div className="scene-card">
            <div className="muted"><Cpu size={13} /> CPU & RAM</div>
            <div style={{ fontWeight: 600, marginTop: 4, fontSize: 13 }}>{hw.cpu_name}</div>
            <div className="muted" style={{ marginTop: 4 }}>
              {hw.cpu_cores} cores / {hw.cpu_threads} threads • {hw.ram_gb} GB RAM
            </div>
          </div>

          <div className="scene-card">
            <div className="muted"><HardDrive size={13} /> GPU & Acceleration</div>
            <div style={{ fontWeight: 600, marginTop: 4, fontSize: 13 }}>{hw.gpu_name}</div>
            <div style={{ marginTop: 6 }}>
              <span className={`pill ${hw.has_nvidia_gpu ? "ok" : "warn"}`}>
                {hw.has_nvidia_gpu ? "CUDA/OptiX Ready" : "Integrated / CPU Mode"}
              </span>
            </div>
          </div>

          <div className="scene-card">
            <div className="muted">Installed Binaries</div>
            <div style={{ display: "flex", flexDirection: "column", gap: 4, marginTop: 6, fontSize: 12 }}>
              <div>
                Blender:{" "}
                <span className={`pill ${hw.blender_path ? "ok" : "warn"}`}>
                  {hw.blender_version || "Missing"}
                </span>
              </div>
              <div>
                FFmpeg:{" "}
                <span className={`pill ${hw.ffmpeg_path ? "ok" : "warn"}`}>
                  {hw.ffmpeg_path ? "Installed" : "Missing"}
                </span>
              </div>
              <div>
                Rhubarb Lip-Sync:{" "}
                <span className={`pill ${hw.rhubarb_path ? "ok" : "warn"}`}>
                  {hw.rhubarb_path ? "Installed" : "Envelope Fallback"}
                </span>
              </div>
            </div>
          </div>
        </div>
      </div>

      <div className="card">
        <h3>
          <Sliders size={17} /> Adaptive Hardware Profile (Per-Machine Settings)
        </h3>
        <p className="muted" style={{ marginTop: 0 }}>
          Recommended for this machine: <strong>{PROFILE_LABELS[hw.recommended_profile].title}</strong>.
          Settings are saved locally so each team member renders with optimal settings for their own PC.
        </p>

        <div className="grid-2" style={{ marginBottom: 16 }}>
          {(["eco_laptop", "balanced_workstation", "studio_gpu"] as SystemProfileId[]).map((pid) => {
            const active = draft.profile_id === pid;
            return (
              <button
                key={pid}
                className={`project-item ${active ? "active" : ""}`}
                onClick={() => onApplyPreset(pid)}
              >
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <strong style={{ fontSize: 13 }}>{PROFILE_LABELS[pid].title}</strong>
                  {pid === hw.recommended_profile && <span className="pill ok">Recommended</span>}
                </div>
                <span className="muted">{PROFILE_LABELS[pid].desc}</span>
              </button>
            );
          })}
        </div>

        <div className="grid-3">
          <div className="field">
            <label>Default Render Engine</label>
            <select
              className="select"
              value={draft.engine}
              onChange={(e) => updateField("engine", e.target.value as "EEVEE" | "CYCLES")}
            >
              <option value="EEVEE">EEVEE (Fast Raster PBR)</option>
              <option value="CYCLES">Cycles (Ray-Traced)</option>
            </select>
          </div>
          <div className="field">
            <label>Compute Device</label>
            <select
              className="select"
              value={draft.compute_device}
              onChange={(e) =>
                updateField("compute_device", e.target.value as SystemProfileSettings["compute_device"])
              }
            >
              <option value="CPU">CPU</option>
              <option value="CUDA">NVIDIA CUDA</option>
              <option value="OPTIX">NVIDIA OptiX</option>
              <option value="HIP">AMD HIP</option>
            </select>
          </div>
          <div className="field">
            <label>Whisper Caption Model</label>
            <select
              className="select"
              value={draft.whisper_model}
              onChange={(e) =>
                updateField("whisper_model", e.target.value as SystemProfileSettings["whisper_model"])
              }
            >
              <option value="tiny">tiny (Fastest, Low RAM)</option>
              <option value="base">base (Balanced)</option>
              <option value="small">small (Higher Accuracy)</option>
              <option value="medium">medium (Workstation/GPU)</option>
            </select>
          </div>
          <div className="field">
            <label>Draft Resolution Scale (%)</label>
            <input
              type="number"
              className="input"
              min={25}
              max={100}
              value={draft.draft_scale}
              onChange={(e) => updateField("draft_scale", Number(e.target.value))}
            />
          </div>
          <div className="field">
            <label>EEVEE Samples</label>
            <input
              type="number"
              className="input"
              min={4}
              max={128}
              value={draft.eevee_samples}
              onChange={(e) => updateField("eevee_samples", Number(e.target.value))}
            />
          </div>
          <div className="field">
            <label>Default FPS</label>
            <select
              className="select"
              value={draft.default_fps}
              onChange={(e) => updateField("default_fps", Number(e.target.value))}
            >
              <option value={24}>24 fps (Cinematic / Fast)</option>
              <option value={30}>30 fps (Standard YouTube)</option>
              <option value={60}>60 fps (High Motion)</option>
            </select>
          </div>
        </div>

        <button
          className="btn btn-primary"
          disabled={saving}
          onClick={async () => {
            setSaving(true);
            try {
              await onSaveCustom(draft);
            } finally {
              setSaving(false);
            }
          }}
        >
          {saving ? "Saving..." : "Save Machine Profile"}
        </button>
      </div>
    </div>
  );
};

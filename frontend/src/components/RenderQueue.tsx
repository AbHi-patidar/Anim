import React, { useEffect, useState } from "react";
import { CloudDownload, Film, Play, Rocket, Sparkles } from "lucide-react";
import { api } from "../api/client";
import type { AspectRatio, HardwareInfo, Project, RenderEngine, RenderJobStatus } from "../types/project";

interface Props {
  project: Project;
  hw: HardwareInfo | null;
  onChange: (updated: Project) => void;
  onSaveProject: (proj: Project) => Promise<void>;
}

export const RenderQueue: React.FC<Props> = ({ project, hw, onChange, onSaveProject }) => {
  const [activeJob, setActiveJob] = useState<RenderJobStatus | null>(null);
  const [starting, setStarting] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    if (!activeJob) return;
    if (activeJob.status === "completed" || activeJob.status === "failed") return;
    const timer = setInterval(async () => {
      try {
        const fresh = await api.getRenderJob(activeJob.job_id);
        setActiveJob(fresh);
      } catch {
        // ignore transient poll error
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [activeJob]);

  const triggerRender = async (mode: "draft" | "final") => {
    setErr(null);
    setStarting(true);
    try {
      await onSaveProject(project);
      const job = await api.startRender(project.id, mode);
      setActiveJob(job);
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setStarting(false);
    }
  };

  const r = project.render;
  const previewVideoUrl = activeJob?.output_video_url || project.last_render_url;
  const isVertical = r.aspect_ratio === "9:16";
  const resText = isVertical ? `1080×1920 (9:16 Shorts)` : `1920×1080 (16:9 YouTube)`;
  const needsBlender =
    project.scenes.length > 0
      ? project.scenes.some((sc) => sc.template !== "story_2d")
      : project.visual_style !== "story_2d";
  const missingFfmpeg = !hw?.ffmpeg_path;
  const missingBlenderFor3d = needsBlender && !hw?.blender_path;
  const renderLocked = starting || missingFfmpeg || missingBlenderFor3d;

  return (
    <div className="content">
      <div className="card">
        <h3>
          <Film size={17} /> Export Settings ({resText})
        </h3>
        <div className="grid-3">
          <div className="field">
            <label>Aspect Ratio</label>
            <select
              className="select"
              value={r.aspect_ratio}
              onChange={(e) =>
                onChange({
                  ...project,
                  render: { ...r, aspect_ratio: e.target.value as AspectRatio },
                })
              }
            >
              <option value="16:9">16:9 Long-Form (1920×1080)</option>
              <option value="9:16">9:16 YouTube Shorts (1080×1920)</option>
            </select>
          </div>

          <div className="field">
            <label>Render Engine</label>
            <select
              className="select"
              value={r.engine}
              onChange={(e) =>
                onChange({
                  ...project,
                  render: { ...r, engine: e.target.value as RenderEngine },
                })
              }
            >
              <option value="EEVEE">EEVEE (Fast Draft & Motion Graphics)</option>
              <option value="CYCLES">Cycles (Ray-Traced High Quality)</option>
            </select>
          </div>

          <div className="field">
            <label>Frame Rate (FPS)</label>
            <select
              className="select"
              value={r.fps}
              onChange={(e) =>
                onChange({ ...project, render: { ...r, fps: Number(e.target.value) } })
              }
            >
              <option value={24}>24 fps</option>
              <option value={30}>30 fps</option>
              <option value={60}>60 fps</option>
            </select>
          </div>

          <div className="field">
            <label>Final Resolution Scale (%)</label>
            <select
              className="select"
              value={r.resolution_scale}
              onChange={(e) =>
                onChange({
                  ...project,
                  render: { ...r, resolution_scale: Number(e.target.value) },
                })
              }
            >
              <option value={50}>50% (540p fast)</option>
              <option value={75}>75% (810p HD)</option>
              <option value={100}>100% (Full 1080p)</option>
            </select>
          </div>

          <div className="field">
            <label>Render Samples</label>
            <input
              type="number"
              className="input"
              min={4}
              max={256}
              value={r.samples}
              onChange={(e) =>
                onChange({ ...project, render: { ...r, samples: Number(e.target.value) } })
              }
            />
          </div>

          <div className="field">
            <label>GPU Acceleration</label>
            <select
              className="select"
              value={r.use_gpu ? "yes" : "no"}
              onChange={(e) =>
                onChange({ ...project, render: { ...r, use_gpu: e.target.value === "yes" } })
              }
            >
              <option value="no">Use System Profile ({hw?.active_settings.compute_device || "CPU"})</option>
              <option value="yes">Force GPU When Available</option>
            </select>
          </div>
        </div>

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 8 }}>
          <button
            className="btn btn-primary"
            disabled={renderLocked}
            onClick={() => triggerRender("draft")}
          >
            <Play size={14} /> Render Fast Draft ({hw?.active_settings.draft_scale || 50}%)
          </button>
          <button
            className="btn btn-accent"
            disabled={renderLocked}
            onClick={() => triggerRender("final")}
          >
            <Rocket size={14} /> Render Final 1080p MP4
          </button>
          <a
            className="btn"
            href={api.exportColabPackUrl(project.id)}
            download={`render_pack_${project.id}.zip`}
            onClick={async () => {
              await onSaveProject(project);
            }}
          >
            <CloudDownload size={14} /> Export Free Colab GPU Pack (.zip)
          </a>
        </div>

        <div className="muted" style={{ marginTop: 8 }}>
          <strong>Free Cloud GPU option (\$0):</strong> Click <em>Export Free Colab GPU Pack</em> to download a
          zip containing <code>Anim_Colab_Renderer.ipynb</code>, all 3D scene specs, audio, and captions — upload it
          to Google Colab (T4 GPU) to render 1080p Cycles 10–20× faster for free!
        </div>

        {(missingFfmpeg || missingBlenderFor3d) && (
          <div className="muted" style={{ color: "#fcd34d", marginTop: 8 }}>
            {missingFfmpeg
              ? "FFmpeg was not detected yet. Check the System Profile tab to verify installation."
              : "Blender was not detected yet for 3D scenes. Check System Profile, switch scenes to 2D Storytime, or use Export Free Colab GPU Pack."}
          </div>
        )}
        {err && <div style={{ color: "#fca5a5", marginTop: 8 }}>{err}</div>}
      </div>

      {activeJob && (
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <h3 style={{ margin: 0 }}>
              <Sparkles size={16} /> Live Render Progress ({activeJob.status.toUpperCase()})
            </h3>
            <span className="pill">{activeJob.progress_percent.toFixed(1)}%</span>
          </div>

          <div className="progress-bar" style={{ marginBottom: 8 }}>
            <div className="progress-fill" style={{ width: `${activeJob.progress_percent}%` }} />
          </div>

          <div className="muted" style={{ marginBottom: 10 }}>
            {activeJob.message} • Scene {activeJob.current_scene_index}/{activeJob.total_scenes} • Frame{" "}
            {activeJob.current_frame}/{activeJob.total_frames}
          </div>

          <div className="logs-box">
            {activeJob.logs.map((l, i) => (
              <div key={i}>{l}</div>
            ))}
          </div>
        </div>
      )}

      {previewVideoUrl && (
        <div className="card">
          <h3>Rendered Video Preview (.mp4)</h3>
          <video
            key={previewVideoUrl}
            src={previewVideoUrl}
            controls
            style={{
              width: "100%",
              maxHeight: 460,
              borderRadius: 10,
              background: "#000",
            }}
          />
          <div style={{ marginTop: 10, display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
            <a className="btn btn-primary" href={previewVideoUrl} download>
              Download MP4
            </a>
            <span className="muted">
              Generated .blend files saved in backend storage ({project.last_blend_paths.length} scene files).
            </span>
          </div>
        </div>
      )}
    </div>
  );
};

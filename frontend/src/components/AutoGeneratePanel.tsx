import React, { useEffect, useState } from "react";
import { Clapperboard, Sparkles, Upload, Wand2 } from "lucide-react";
import { api } from "../api/client";
import type {
  AspectRatio,
  Project,
  RenderJobStatus,
  VisualStyle,
  VoiceProvider,
} from "../types/project";

interface Props {
  project: Project;
  onProjectUpdated: (proj: Project) => void;
  onJumpToEdit: () => void;
}

export const AutoGeneratePanel: React.FC<Props> = ({
  project,
  onProjectUpdated,
  onJumpToEdit,
}) => {
  const [scriptText, setScriptText] = useState(project.script_raw);
  const [visualStyle, setVisualStyle] = useState<VisualStyle>(project.visual_style || "story_2d");
  const [aspectRatio, setAspectRatio] = useState<AspectRatio>(project.render.aspect_ratio || "16:9");
  const [provider, setProvider] = useState<VoiceProvider>(project.audio.provider || "edge_tts");
  const [ttsVoice, setTtsVoice] = useState(project.audio.tts_voice || "en-US-ChristopherNeural");
  const [clonedVoiceId, setClonedVoiceId] = useState(project.audio.elevenlabs_voice_id || "");
  const [elevenKey, setElevenKey] = useState("");
  const [geminiKey, setGeminiKey] = useState("");
  const [mode, setMode] = useState<"draft" | "final">("draft");

  const [voices, setVoices] = useState<{ id: string; label: string }[]>([]);
  const [clonedVoices, setClonedVoices] = useState<{ voice_id: string; name: string }[]>([]);
  const [job, setJob] = useState<RenderJobStatus | null>(null);
  const [starting, setStarting] = useState(false);
  const [err, setErr] = useState<string | null>(null);

  useEffect(() => {
    setScriptText(project.script_raw);
    setVisualStyle(project.visual_style || "toon_story");
    setAspectRatio(project.render.aspect_ratio || "16:9");
  }, [project.id]);

  useEffect(() => {
    api
      .listVoices()
      .then((res) => {
        setVoices(res.edge_tts);
        setClonedVoices(res.cloned_voices);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!job || job.status === "completed" || job.status === "failed") return;
    const timer = setInterval(async () => {
      try {
        const fresh = await api.getRenderJob(job.job_id);
        setJob(fresh);
        if (fresh.status === "completed") {
          const updatedProj = await api.getProject(project.id);
          onProjectUpdated(updatedProj);
        }
      } catch {
        // ignore transient poll error
      }
    }, 1000);
    return () => clearInterval(timer);
  }, [job, project.id]);

  const handleUploadScript = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setScriptText(await f.text());
  };

  const handleRunAuto = async () => {
    setErr(null);
    setStarting(true);
    try {
      const started = await api.autoGenerateVideo({
        project_id: project.id,
        script_text: scriptText,
        visual_style: visualStyle,
        aspect_ratio: aspectRatio,
        provider,
        tts_voice: ttsVoice,
        elevenlabs_voice_id: clonedVoiceId || null,
        elevenlabs_api_key: elevenKey,
        gemini_api_key: geminiKey,
        mode,
      });
      setJob(started);
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setStarting(false);
    }
  };

  const videoUrl = job?.output_video_url || project.last_render_url;

  return (
    <div className="content">
      <div className="card">
        <h3>
          <Wand2 size={18} /> One-Click Script → Editable 3D Animated Video
        </h3>
        <p className="muted" style={{ marginTop: 0 }}>
          Upload or paste any script (plain story, narration, or timestamped <code>[00:00 - 00:04]</code> /{" "}
          <code>.srt</code>). The app automatically generates voiceover, word-level timestamps, 3D scenes,
          character expressions &amp; environments, lip-sync, and final MP4 — and keeps every scene editable.
        </p>

        <div className="field">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
            <label>Your Script</label>
            <label className="btn" style={{ padding: "4px 10px", fontSize: 12 }}>
              <Upload size={12} /> Upload .txt / .srt
              <input type="file" accept=".txt,.srt" hidden onChange={handleUploadScript} />
            </label>
          </div>
          <textarea
            className="textarea"
            style={{ minHeight: 140 }}
            value={scriptText}
            onChange={(e) => setScriptText(e.target.value)}
            placeholder="Paste your script here! Example:&#10;I walked down the busy street craving hot street food!&#10;Wait, what? The price jumped from 20 to 80 in one year!&#10;So I opened my laptop at home and built my own 3D studio."
          />
        </div>

        <div className="grid-3">
          <div className="field">
            <label>3D Visual Style</label>
            <select
              className="select"
              value={visualStyle}
              onChange={(e) => setVisualStyle(e.target.value as VisualStyle)}
            >
              <option value="story_2d">2D Storytime Puppet (NOT YOUR TYPE Style — Fastest)</option>
              <option value="toon_story">Toon / Cartoon 3D Cel-Shaded (Blender)</option>
              <option value="studio_3d">Studio 3D PBR (Blender Smooth)</option>
            </select>
          </div>

          <div className="field">
            <label>Video Format</label>
            <select
              className="select"
              value={aspectRatio}
              onChange={(e) => setAspectRatio(e.target.value as AspectRatio)}
            >
              <option value="16:9">16:9 YouTube Long-Form (1080p)</option>
              <option value="9:16">9:16 YouTube Shorts (1080×1920)</option>
            </select>
          </div>

          <div className="field">
            <label>Render Quality Mode</label>
            <select
              className="select"
              value={mode}
              onChange={(e) => setMode(e.target.value as "draft" | "final")}
            >
              <option value="draft">Fast Draft Preview (Recommended First)</option>
              <option value="final">Final Full 1080p Quality</option>
            </select>
          </div>

          <div className="field">
            <label>Voiceover Source</label>
            <select
              className="select"
              value={provider}
              onChange={(e) => setProvider(e.target.value as VoiceProvider)}
            >
              <option value="edge_tts">Fast Neural TTS (Free)</option>
              <option value="offline_tts">Offline System TTS</option>
              <option value="elevenlabs_clone">My Cloned Voice (ElevenLabs)</option>
              <option value="upload">Use Already-Uploaded Audio</option>
            </select>
          </div>

          {provider === "edge_tts" && (
            <div className="field">
              <label>Narrator Voice</label>
              <select
                className="select"
                value={ttsVoice}
                onChange={(e) => setTtsVoice(e.target.value)}
              >
                {voices.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.label}
                  </option>
                ))}
              </select>
            </div>
          )}

          {provider === "elevenlabs_clone" && (
            <>
              <div className="field">
                <label>Cloned Voice</label>
                <select
                  className="select"
                  value={clonedVoiceId}
                  onChange={(e) => setClonedVoiceId(e.target.value)}
                >
                  <option value="">-- Pick cloned voice --</option>
                  {clonedVoices.map((cv) => (
                    <option key={cv.voice_id} value={cv.voice_id}>
                      {cv.name}
                    </option>
                  ))}
                </select>
              </div>
              <div className="field">
                <label>ElevenLabs API Key</label>
                <input
                  type="password"
                  className="input"
                  placeholder="sk_..."
                  value={elevenKey}
                  onChange={(e) => setElevenKey(e.target.value)}
                />
              </div>
            </>
          )}

          <div className="field">
            <label>Optional Gemini API Key (Smarter AI Director)</label>
            <input
              type="password"
              className="input"
              placeholder="Leave blank for 100% local auto-director"
              value={geminiKey}
              onChange={(e) => setGeminiKey(e.target.value)}
            />
          </div>
        </div>

        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 6 }}>
          <button className="btn btn-accent" disabled={starting} onClick={handleRunAuto}>
            <Sparkles size={15} /> {starting ? "Starting..." : "Auto-Generate Full 3D Video"}
          </button>
          <button className="btn" onClick={onJumpToEdit}>
            <Clapperboard size={14} /> Open Editable Scene Timeline ({project.scenes.length} scenes)
          </button>
        </div>

        {err && <div style={{ color: "#fca5a5", marginTop: 8 }}>{err}</div>}
      </div>

      {job && (
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 8 }}>
            <h3 style={{ margin: 0 }}>Auto-Generation Progress ({job.status.toUpperCase()})</h3>
            <span className="pill">{job.progress_percent.toFixed(1)}%</span>
          </div>
          <div className="progress-bar" style={{ marginBottom: 8 }}>
            <div className="progress-fill" style={{ width: `${job.progress_percent}%` }} />
          </div>
          <div className="muted" style={{ marginBottom: 8 }}>
            {job.message} • Scene {job.current_scene_index}/{job.total_scenes} • Frame {job.current_frame}/
            {job.total_frames}
          </div>
          <div className="logs-box">
            {job.logs.map((l, i) => (
              <div key={i}>{l}</div>
            ))}
          </div>
        </div>
      )}

      {videoUrl && (
        <div className="card">
          <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
            <h3 style={{ margin: 0 }}>Latest Generated Video</h3>
            <div style={{ display: "flex", gap: 8 }}>
              <button className="btn btn-primary" onClick={onJumpToEdit}>
                Edit Any Scene &amp; Re-Render
              </button>
              <a className="btn" href={videoUrl} download>
                Download MP4
              </a>
            </div>
          </div>
          <video
            key={videoUrl}
            src={videoUrl}
            controls
            style={{ width: "100%", maxHeight: 440, borderRadius: 10, background: "#000" }}
          />
        </div>
      )}
    </div>
  );
};

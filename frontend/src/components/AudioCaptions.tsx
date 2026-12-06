import React, { useEffect, useState } from "react";
import { Captions, Mic, Music, Upload, Volume2 } from "lucide-react";
import { api } from "../api/client";
import type { BgmPreset, CaptionStyle, HardwareInfo, Project, VoiceProvider } from "../types/project";

interface Props {
  project: Project;
  hw: HardwareInfo | null;
  onChange: (updated: Project) => void;
}

export const AudioCaptions: React.FC<Props> = ({ project, hw, onChange }) => {
  const [voices, setVoices] = useState<{ id: string; label: string }[]>([]);
  const [clonedVoices, setClonedVoices] = useState<{ voice_id: string; name: string }[]>([]);
  const [apiKey, setApiKey] = useState("");
  const [cloneName, setCloneName] = useState("My Studio Voice");
  const [cloneFile, setCloneFile] = useState<File | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);

  const loadVoices = async () => {
    try {
      const res = await api.listVoices();
      setVoices(res.edge_tts);
      setClonedVoices(res.cloned_voices);
    } catch {
      // ignore
    }
  };

  useEffect(() => {
    loadVoices();
  }, []);

  const combinedNarration = project.scenes
    .map((s) => s.narration.trim())
    .filter(Boolean)
    .join(" ");

  const handleUploadVo = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setBusy("Uploading voiceover...");
    try {
      const updated = await api.uploadVoiceover(project.id, f);
      onChange(updated);
      setStatusMsg(`Uploaded voiceover (${updated.audio.voiceover_duration.toFixed(1)}s)`);
    } catch (err: any) {
      setStatusMsg(`Error: ${err.message}`);
    } finally {
      setBusy(null);
    }
  };

  const handleUploadBgm = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f) return;
    setBusy("Uploading BGM...");
    try {
      const updated = await api.uploadBgm(project.id, f);
      onChange(updated);
      setStatusMsg("Background music uploaded.");
    } catch (err: any) {
      setStatusMsg(`Error: ${err.message}`);
    } finally {
      setBusy(null);
    }
  };

  const handleCloneVoice = async () => {
    if (!cloneFile || !apiKey.trim()) {
      setStatusMsg("Provide your ElevenLabs API key and a 10–30s voice sample (.wav/.mp3).");
      return;
    }
    setBusy("Cloning your voice via ElevenLabs...");
    try {
      const entry = await api.cloneVoice(cloneName, apiKey, cloneFile);
      await loadVoices();
      onChange({
        ...project,
        audio: {
          ...project.audio,
          provider: "elevenlabs_clone",
          elevenlabs_voice_id: entry.voice_id,
          elevenlabs_voice_name: entry.name,
        },
      });
      setStatusMsg(`Cloned voice ready: ${entry.name}`);
    } catch (err: any) {
      setStatusMsg(`Clone error: ${err.message}`);
    } finally {
      setBusy(null);
    }
  };

  const handleGenerateTts = async () => {
    setBusy("Generating voiceover + word-level captions...");
    try {
      const updated = await api.generateTts({
        project_id: project.id,
        text: combinedNarration || project.script_raw,
        provider: project.audio.provider === "upload" ? "edge_tts" : project.audio.provider,
        tts_voice: project.audio.tts_voice,
        elevenlabs_voice_id: project.audio.elevenlabs_voice_id,
        elevenlabs_api_key: apiKey,
        auto_transcribe: true,
      });
      onChange(updated);
      setStatusMsg(
        `Generated voiceover (${updated.audio.voiceover_duration.toFixed(1)}s) & ${updated.audio.captions.length} caption segments.`
      );
    } catch (err: any) {
      setStatusMsg(`TTS error: ${err.message}`);
    } finally {
      setBusy(null);
    }
  };

  const handleTranscribe = async () => {
    setBusy("Running Whisper word-level transcription...");
    try {
      const updated = await api.transcribeAudio(project.id, hw?.active_settings.whisper_model);
      onChange(updated);
      setStatusMsg(`Transcribed ${updated.audio.captions.length} segments with word timestamps.`);
    } catch (err: any) {
      setStatusMsg(`Transcribe error: ${err.message}`);
    } finally {
      setBusy(null);
    }
  };

  return (
    <div className="content">
      {statusMsg && (
        <div className="card" style={{ borderColor: "var(--accent)", padding: "10px 14px" }}>
          {statusMsg}
        </div>
      )}

      <div className="grid-2">
        <div className="card">
          <h3>
            <Mic size={17} /> Voiceover Input & Voice Cloning
          </h3>

          <div className="field">
            <label>Voiceover Mode</label>
            <select
              className="select"
              value={project.audio.provider}
              onChange={(e) =>
                onChange({
                  ...project,
                  audio: { ...project.audio, provider: e.target.value as VoiceProvider },
                })
              }
            >
              <option value="edge_tts">Fast Neural TTS (edge-tts — Free)</option>
              <option value="offline_tts">Offline System TTS (pyttsx3)</option>
              <option value="elevenlabs_clone">My Cloned Voice (ElevenLabs Cloud API)</option>
              <option value="upload">Upload Pre-Recorded Audio (.wav / .mp3)</option>
            </select>
          </div>

          {project.audio.provider === "edge_tts" && (
            <div className="field">
              <label>Neural Voice</label>
              <select
                className="select"
                value={project.audio.tts_voice}
                onChange={(e) =>
                  onChange({ ...project, audio: { ...project.audio, tts_voice: e.target.value } })
                }
              >
                {voices.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.label}
                  </option>
                ))}
              </select>
            </div>
          )}

          {project.audio.provider === "elevenlabs_clone" && (
            <div className="scene-card" style={{ marginBottom: 12 }}>
              <div className="field">
                <label>ElevenLabs API Key (kept in memory for requests)</label>
                <input
                  type="password"
                  className="input"
                  placeholder="sk_..."
                  value={apiKey}
                  onChange={(e) => setApiKey(e.target.value)}
                />
              </div>

              {clonedVoices.length > 0 && (
                <div className="field">
                  <label>Select Saved Cloned Voice</label>
                  <select
                    className="select"
                    value={project.audio.elevenlabs_voice_id || ""}
                    onChange={(e) =>
                      onChange({
                        ...project,
                        audio: { ...project.audio, elevenlabs_voice_id: e.target.value },
                      })
                    }
                  >
                    <option value="">-- Choose cloned voice --</option>
                    {clonedVoices.map((cv) => (
                      <option key={cv.voice_id} value={cv.voice_id}>
                        {cv.name}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <div className="grid-2">
                <div className="field">
                  <label>New Voice Name</label>
                  <input
                    className="input"
                    value={cloneName}
                    onChange={(e) => setCloneName(e.target.value)}
                  />
                </div>
                <div className="field">
                  <label>10–30s Clean Voice Sample</label>
                  <input
                    type="file"
                    accept=".wav,.mp3,.m4a"
                    className="input"
                    onChange={(e) => setCloneFile(e.target.files?.[0] || null)}
                  />
                </div>
              </div>
              <button className="btn btn-primary" disabled={!!busy} onClick={handleCloneVoice}>
                Clone My Voice Now
              </button>
            </div>
          )}

          <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
            <label className="btn" style={{ cursor: "pointer" }}>
              <Upload size={14} /> Upload .wav / .mp3
              <input type="file" accept=".wav,.mp3,.m4a,.ogg" hidden onChange={handleUploadVo} />
            </label>

            {project.audio.provider !== "upload" && (
              <button className="btn btn-accent" disabled={!!busy} onClick={handleGenerateTts}>
                <Volume2 size={14} /> {busy ? busy : "Generate Voiceover from Script"}
              </button>
            )}
          </div>

          <div className="muted" style={{ marginTop: 10 }}>
            Current voiceover:{" "}
            {project.audio.voiceover_path
              ? `${project.audio.voiceover_duration.toFixed(2)}s ready`
              : "None attached yet"}
          </div>
        </div>

        <div className="card">
          <h3>
            <Music size={17} /> Background Music & Subtitles
          </h3>
          <div style={{ display: "flex", gap: 10, alignItems: "center", marginBottom: 12 }}>
            <label className="btn" style={{ cursor: "pointer" }}>
              <Upload size={14} /> Upload BGM (.mp3/.wav)
              <input type="file" accept=".wav,.mp3,.m4a" hidden onChange={handleUploadBgm} />
            </label>
            <span className="muted">
              {project.audio.bgm_path ? "BGM attached" : "Optional"}
            </span>
          </div>

          <div className="field">
            <label>Built-in Auto Background Music</label>
            <select
              className="select"
              value={project.audio.bgm_preset || "auto"}
              onChange={(e) =>
                onChange({
                  ...project,
                  audio: { ...project.audio, bgm_preset: e.target.value as BgmPreset },
                })
              }
            >
              <option value="auto">Auto Match Story Mood (Recommended)</option>
              <option value="emotional_piano">Emotional Piano</option>
              <option value="lofi_chill">Lo-Fi Chill Storytelling</option>
              <option value="upbeat_story">Upbeat Bright Story</option>
              <option value="none">No Built-in Music</option>
            </select>
          </div>

          <div className="field">
            <label>BGM Mix Volume ({Math.round(project.audio.bgm_volume * 100)}%)</label>
            <input
              type="range"
              min={0}
              max={0.5}
              step={0.02}
              value={project.audio.bgm_volume}
              onChange={(e) =>
                onChange({
                  ...project,
                  audio: { ...project.audio, bgm_volume: Number(e.target.value) },
                })
              }
            />
          </div>

          <div className="grid-2">
            <div className="field">
              <label>Burned-In Caption Style</label>
              <select
                className="select"
                value={project.audio.caption_style}
                onChange={(e) =>
                  onChange({
                    ...project,
                    audio: {
                      ...project.audio,
                      caption_style: e.target.value as CaptionStyle,
                      captions_enabled: e.target.value !== "none",
                    },
                  })
                }
              >
                <option value="shorts_highlight">Shorts Word-Highlight (Bold)</option>
                <option value="youtube_bold">YouTube Bold</option>
                <option value="clean_minimal">Clean Minimal</option>
                <option value="none">No Burned-In Captions</option>
              </select>
            </div>
            <div className="field">
              <label>Whisper Transcription</label>
              <button
                className="btn btn-primary"
                disabled={!!busy || !project.audio.voiceover_path}
                onClick={handleTranscribe}
              >
                <Captions size={14} /> Generate Word Captions ({hw?.active_settings.whisper_model || "tiny"})
              </button>
            </div>
          </div>
        </div>
      </div>

      <div className="card">
        <h3>Word-Level Captions ({project.audio.captions.length} segments)</h3>
        {project.audio.captions.length === 0 ? (
          <div className="muted">
            Generate TTS or upload audio and click "Generate Word Captions" to extract word-level timestamps via Whisper.
          </div>
        ) : (
          <div style={{ display: "flex", flexDirection: "column", gap: 8 }}>
            {project.audio.captions.map((seg, i) => (
              <div key={seg.id} style={{ display: "grid", gridTemplateColumns: "130px 1fr", gap: 10, alignItems: "center" }}>
                <span className="pill">
                  {seg.start.toFixed(2)}s → {seg.end.toFixed(2)}s
                </span>
                <input
                  className="input"
                  value={seg.text}
                  onChange={(e) => {
                    const next = [...project.audio.captions];
                    next[i] = { ...next[i], text: e.target.value };
                    onChange({ ...project, audio: { ...project.audio, captions: next } });
                  }}
                />
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
};

import React, { useState } from "react";
import { Play, Plus, Sparkles, Trash2, Upload } from "lucide-react";
import { api } from "../api/client";
import { PosePreview } from "./PosePreview";
import type {
  AnimationAction,
  ArmAction,
  AssetItem,
  CameraAngle,
  CameraFx,
  CharacterPack,
  ChartBarItem,
  ComicFx,
  EnvironmentType,
  EyeState,
  HeadAction,
  LegsAction,
  LightingPreset,
  MoodType,
  MouthMode,
  PartnerRole,
  PoseType,
  Project,
  PropType,
  RenderJobStatus,
  SceneSpec,
  SfxCue,
  TemplateType,
  TimelineNode,
  TorsoPosture,
  VisualStyle,
} from "../types/project";

interface Props {
  project: Project;
  assets: AssetItem[];
  characters: CharacterPack[];
  onChange: (updated: Project) => void;
  onSaveProject: (proj: Project) => Promise<void>;
  onAutoGenerate: (scriptText: string, preferred?: TemplateType) => Promise<void>;
}

export const SceneEditor: React.FC<Props> = ({
  project,
  assets,
  characters,
  onChange,
  onSaveProject,
  onAutoGenerate,
}) => {
  const [generating, setGenerating] = useState(false);
  const [preferredTpl, setPreferredTpl] = useState<string>("auto");
  const [singleJob, setSingleJob] = useState<RenderJobStatus | null>(null);

  React.useEffect(() => {
    if (!singleJob || singleJob.status === "completed" || singleJob.status === "failed") return;
    const t = setInterval(async () => {
      try {
        const fresh = await api.getRenderJob(singleJob.job_id);
        setSingleJob(fresh);
        if (fresh.status === "completed") {
          const refreshed = await api.getProject(project.id);
          onChange(refreshed);
        }
      } catch {
        // ignore
      }
    }, 1000);
    return () => clearInterval(t);
  }, [singleJob, project.id]);

  const updateScene = (idx: number, patch: Partial<SceneSpec>) => {
    const next = [...project.scenes];
    next[idx] = { ...next[idx], ...patch };
    onChange({ ...project, scenes: next });
  };

  const rerenderSingleScene = async (idx: number) => {
    await onSaveProject(project);
    const job = await api.startRender(project.id, "draft", idx, false);
    setSingleJob(job);
  };

  const addScene = () => {
    const lastEnd = project.scenes.length ? project.scenes[project.scenes.length - 1].end_sec : 0;
    const newScene: SceneSpec = {
      id: `scene-${Math.random().toString(36).slice(2, 9)}`,
      title: `Scene ${project.scenes.length + 1}`,
      narration: "New scene narration.",
      start_sec: lastEnd,
      end_sec: lastEnd + 3.5,
      template: project.default_template,
      visual_style: project.visual_style || "toon_story",
      environment: "studio",
      prop: "none",
      camera_angle: "orbit",
      lighting: "studio",
      action: project.default_template === "explainer_chart" ? "chart_grow" : "character_present",
      headline: "NEW SCENE",
      subtitle_text: "3D Motion Graphic",
      accent_color: "#3B82F6",
      bg_color: "#0F172A",
      chart_bars: [
        { label: "A", value: 40 },
        { label: "B", value: 70 },
        { label: "C", value: 100 },
      ],
      speaker_turn: "A",
      partner_shirt_color: "#EC4899",
      partner_mood: "neutral",
      compare_left: { label: "BEFORE", value: "1x", points: ["Manual"], color: "#EF4444" },
      compare_right: { label: "AFTER", value: "10x", points: ["Automated"], color: "#10B981" },
      timeline_steps: [
        { label: "2024", detail: "Start" },
        { label: "2025", detail: "Build" },
        { label: "2026", detail: "Scale" },
      ],
      character_shirt_color: "#2563EB",
      character_mood: "explaining",
    };
    onChange({ ...project, scenes: [...project.scenes, newScene] });
  };

  const removeScene = (idx: number) => {
    onChange({ ...project, scenes: project.scenes.filter((_, i) => i !== idx) });
  };

  const handleScriptFile = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    onChange({ ...project, script_raw: await file.text() });
  };

  const parseBarsString = (raw: string): ChartBarItem[] =>
    raw
      .split(",")
      .map((p) => p.trim())
      .filter(Boolean)
      .map((p, i) => {
        const [lbl, val] = p.split(":").map((s) => s.trim());
        return { label: (lbl || `B${i + 1}`).slice(0, 8), value: Number(val) || 50 };
      });

  const parseTimelineString = (raw: string): TimelineNode[] =>
    raw
      .split(",")
      .map((p) => p.trim())
      .filter(Boolean)
      .map((p, i) => {
        const [lbl, det] = p.split(":").map((s) => s.trim());
        return { label: (lbl || `Step ${i + 1}`).slice(0, 12), detail: (det || "").slice(0, 18) };
      });

  return (
    <div className="content">
      <div className="card">
        <h3>
          <Sparkles size={17} /> Script → Editable 3D Scene Plan (English / Hindi / Hinglish)
        </h3>
        <div className="field">
          <textarea
            className="textarea"
            value={project.script_raw}
            onChange={(e) => onChange({ ...project, script_raw: e.target.value })}
          />
        </div>
        <div style={{ display: "flex", gap: 10, flexWrap: "wrap", alignItems: "center" }}>
          <label className="btn" style={{ cursor: "pointer" }}>
            <Upload size={14} /> Upload .txt / .srt
            <input type="file" accept=".txt,.srt" hidden onChange={handleScriptFile} />
          </label>
          <select
            className="select"
            style={{ width: 240 }}
            value={preferredTpl}
            onChange={(e) => setPreferredTpl(e.target.value)}
          >
            <option value="auto">Auto-Pick Best Template</option>
            <option value="story_2d">Prefer 2D Storytime Puppet</option>
            <option value="explainer_chart">Prefer 3D Explainer / Chart</option>
            <option value="character_stage">Prefer 3D Character / Stage</option>
            <option value="dialogue_skit">Prefer 2-Character Dialogue</option>
            <option value="comparison_split">Prefer Split Comparison (A vs B)</option>
            <option value="timeline_map">Prefer 3D Timeline / Roadmap</option>
          </select>
          <button
            className="btn btn-accent"
            disabled={generating}
            onClick={async () => {
              setGenerating(true);
              try {
                await onAutoGenerate(
                  project.script_raw,
                  preferredTpl === "auto" ? undefined : (preferredTpl as TemplateType)
                );
              } finally {
                setGenerating(false);
              }
            }}
          >
            <Sparkles size={14} /> {generating ? "Planning..." : "Plan Scenes from Script"}
          </button>
        </div>
      </div>

      {singleJob && (
        <div className="card" style={{ borderColor: "var(--accent)" }}>
          <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
            <strong>Incremental Scene Re-Render ({singleJob.status.toUpperCase()})</strong>
            <span className="pill">{singleJob.progress_percent.toFixed(1)}%</span>
          </div>
          <div className="progress-bar" style={{ marginBottom: 6 }}>
            <div className="progress-fill" style={{ width: `${singleJob.progress_percent}%` }} />
          </div>
          <div className="muted">{singleJob.message}</div>
        </div>
      )}

      <div className="card">
        <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 12 }}>
          <h3 style={{ margin: 0 }}>Editable 3D Scene Timeline ({project.scenes.length} scenes)</h3>
          <button className="btn btn-primary" onClick={addScene}>
            <Plus size={14} /> Add Scene
          </button>
        </div>

        <div style={{ display: "flex", flexDirection: "column", gap: 12 }}>
          {project.scenes.map((sc, idx) => (
            <div key={sc.id} className="scene-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10, gap: 10, flexWrap: "wrap" }}>
                <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                  <span className="pill">#{idx + 1}</span>
                  <input
                    className="input"
                    style={{ width: 230, fontWeight: 600 }}
                    value={sc.title}
                    onChange={(e) => updateScene(idx, { title: e.target.value })}
                  />
                  <span className="muted">({(sc.end_sec - sc.start_sec).toFixed(1)}s)</span>
                  {sc.cached_clip_path && <span className="pill ok">Cached</span>}
                </div>
                <div style={{ display: "flex", gap: 8 }}>
                  <button className="btn btn-primary" onClick={() => rerenderSingleScene(idx)}>
                    <Play size={13} /> Re-Render This Scene
                  </button>
                  <button className="btn btn-danger" onClick={() => removeScene(idx)}>
                    <Trash2 size={14} /> Remove
                  </button>
                </div>
              </div>

              <div className="grid-3">
                <div className="field">
                  <label>Start (sec)</label>
                  <input
                    type="number"
                    step="0.1"
                    className="input"
                    value={sc.start_sec}
                    onChange={(e) => updateScene(idx, { start_sec: Number(e.target.value) })}
                  />
                </div>
                <div className="field">
                  <label>End (sec)</label>
                  <input
                    type="number"
                    step="0.1"
                    className="input"
                    value={sc.end_sec}
                    onChange={(e) => updateScene(idx, { end_sec: Number(e.target.value) })}
                  />
                </div>
                <div className="field">
                  <label>Template</label>
                  <select
                    className="select"
                    value={sc.template}
                    onChange={(e) => updateScene(idx, { template: e.target.value as TemplateType })}
                  >
                    <option value="story_2d">2D Storytime Puppet (Fast)</option>
                    <option value="explainer_chart">3D Explainer / Chart</option>
                    <option value="character_stage">3D Character / Stage</option>
                    <option value="dialogue_skit">2-Character Dialogue Skit</option>
                    <option value="comparison_split">Split Comparison (A vs B)</option>
                    <option value="timeline_map">3D Timeline / Roadmap</option>
                  </select>
                </div>

                <div className="field">
                  <label>Visual Style</label>
                  <select
                    className="select"
                    value={sc.visual_style || "story_2d"}
                    onChange={(e) => updateScene(idx, { visual_style: e.target.value as VisualStyle })}
                  >
                    <option value="story_2d">2D Storytime (NOT YOUR TYPE)</option>
                    <option value="toon_story">Toon / Cartoon 3D Cel-Shaded</option>
                    <option value="studio_3d">Studio 3D PBR</option>
                  </select>
                </div>
                <div className="field">
                  <label>3D Environment (10 Sets)</label>
                  <select
                    className="select"
                    value={sc.environment || "studio"}
                    onChange={(e) => updateScene(idx, { environment: e.target.value as EnvironmentType })}
                  >
                    <option value="studio">Studio Stage</option>
                    <option value="cozy_room">Cozy Room</option>
                    <option value="city_street">City Street</option>
                    <option value="nature_park">Nature / Park</option>
                    <option value="mountains">Mountains</option>
                    <option value="garage">Animated Garage</option>
                    <option value="city_lookout">Sunny City Lookout</option>
                    <option value="classroom">Classroom</option>
                    <option value="kitchen">Kitchen</option>
                    <option value="cafe">Cafe</option>
                    <option value="office">Modern Office</option>
                    <option value="space">Outer Space</option>
                    <option value="stage_podcast">Podcast Stage</option>
                  </select>
                </div>
                <div className="field">
                  <label>3D Prop</label>
                  <select
                    className="select"
                    value={sc.prop || "none"}
                    onChange={(e) => updateScene(idx, { prop: e.target.value as PropType })}
                  >
                    <option value="none">No Prop</option>
                    <option value="laptop">Laptop</option>
                    <option value="phone">Smartphone</option>
                    <option value="megaphone">Megaphone</option>
                    <option value="trophy">Trophy</option>
                    <option value="coffee_cup">Coffee / Chai Cup</option>
                    <option value="coin">Coin (Sikka)</option>
                    <option value="rupee_note">Rupee Cash Note</option>
                    <option value="umbrella">Rain Umbrella</option>
                    <option value="bag">Backpack / Bag</option>
                    <option value="bike">Bicycle</option>
                    <option value="helmet">Cycling Helmet</option>
                  </select>
                </div>

                <div className="field">
                  <label>Camera Angle</label>
                  <select
                    className="select"
                    value={sc.camera_angle}
                    onChange={(e) => updateScene(idx, { camera_angle: e.target.value as CameraAngle })}
                  >
                    <option value="orbit">Orbit Arc</option>
                    <option value="pan">Lateral Pan</option>
                    <option value="zoom">Smooth Zoom In</option>
                    <option value="close_up">Close-Up Drift</option>
                  </select>
                </div>
                <div className="field">
                  <label>Lighting Preset</label>
                  <select
                    className="select"
                    value={sc.lighting}
                    onChange={(e) => updateScene(idx, { lighting: e.target.value as LightingPreset })}
                  >
                    <option value="studio">Studio 3-Point</option>
                    <option value="neon_dark">Neon Dark Tech</option>
                    <option value="warm_key">Warm Key</option>
                    <option value="clean_daylight">Clean Daylight</option>
                  </select>
                </div>
                <div className="field">
                  <label>Custom Uploaded 3D Asset</label>
                  <select
                    className="select"
                    value={sc.custom_asset_id || ""}
                    onChange={(e) => {
                      const picked = assets.find((a) => a.id === e.target.value);
                      updateScene(idx, {
                        custom_asset_id: picked?.id || null,
                        custom_asset_path: picked?.file_path || null,
                      });
                    }}
                  >
                    <option value="">None</option>
                    {assets.map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.name} ({a.file_ext})
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="grid-3">
                <div className="field">
                  <label>3D Headline</label>
                  <input
                    className="input"
                    value={sc.headline}
                    onChange={(e) => updateScene(idx, { headline: e.target.value })}
                  />
                </div>
                <div className="field">
                  <label>3D Subtitle</label>
                  <input
                    className="input"
                    value={sc.subtitle_text}
                    onChange={(e) => updateScene(idx, { subtitle_text: e.target.value })}
                  />
                </div>
                <div className="field">
                  <label>Accent Color</label>
                  <input
                    type="color"
                    className="input"
                    style={{ height: 36, padding: 2 }}
                    value={sc.accent_color}
                    onChange={(e) => updateScene(idx, { accent_color: e.target.value })}
                  />
                </div>
              </div>

              {sc.template === "explainer_chart" && (
                <div className="field">
                  <label>3D Chart Data (Label:Value, comma-separated)</label>
                  <input
                    className="input"
                    defaultValue={sc.chart_bars.map((b) => `${b.label}:${b.value}`).join(", ")}
                    onBlur={(e) => updateScene(idx, { chart_bars: parseBarsString(e.target.value) })}
                  />
                </div>
              )}

              {sc.template === "timeline_map" && (
                <div className="field">
                  <label>3D Timeline Steps (Label:Detail, comma-separated)</label>
                  <input
                    className="input"
                    defaultValue={(sc.timeline_steps || []).map((t) => `${t.label}:${t.detail}`).join(", ")}
                    onBlur={(e) => updateScene(idx, { timeline_steps: parseTimelineString(e.target.value) })}
                  />
                </div>
              )}

              {sc.template === "comparison_split" && (
                <div className="grid-2">
                  <div className="field">
                    <label>Left Card (Label | Value | Point)</label>
                    <input
                      className="input"
                      defaultValue={`${sc.compare_left?.label || "BEFORE"} | ${sc.compare_left?.value || "1x"} | ${sc.compare_left?.points?.[0] || ""}`}
                      onBlur={(e) => {
                        const [l, v, p] = e.target.value.split("|").map((s) => s.trim());
                        updateScene(idx, {
                          compare_left: {
                            ...(sc.compare_left || { color: "#EF4444", points: [] }),
                            label: l || "BEFORE",
                            value: v || "",
                            points: p ? [p] : [],
                          },
                        });
                      }}
                    />
                  </div>
                  <div className="field">
                    <label>Right Card (Label | Value | Point)</label>
                    <input
                      className="input"
                      defaultValue={`${sc.compare_right?.label || "AFTER"} | ${sc.compare_right?.value || "10x"} | ${sc.compare_right?.points?.[0] || ""}`}
                      onBlur={(e) => {
                        const [l, v, p] = e.target.value.split("|").map((s) => s.trim());
                        updateScene(idx, {
                          compare_right: {
                            ...(sc.compare_right || { color: "#10B981", points: [] }),
                            label: l || "AFTER",
                            value: v || "",
                            points: p ? [p] : [],
                          },
                        });
                      }}
                    />
                  </div>
                </div>
              )}

              {(sc.template === "story_2d" || sc.template === "character_stage" || sc.template === "dialogue_skit") && (
                <div style={{ display: "flex", gap: 14, alignItems: "flex-start", marginBottom: 10, flexWrap: "wrap" }}>
                  <PosePreview scene={sc} />
                  <div style={{ flex: 1, minWidth: 260 }}>
                    <div className="grid-3">
                      <div className="field">
                        <label>Head Motion</label>
                        <select
                          className="select"
                          value={sc.head_action || "auto"}
                          onChange={(e) => updateScene(idx, { head_action: e.target.value as HeadAction })}
                        >
                          <option value="auto">Auto (From Mood)</option>
                          <option value="idle_bob">Gentle Idle Bob</option>
                          <option value="nod_yes">Nodding (Yes)</option>
                          <option value="shake_no">Shaking Head (No)</option>
                          <option value="tilt_curious">Tilt Curious</option>
                          <option value="excited_bob">Fast Excited Bob</option>
                        </select>
                      </div>
                      <div className="field">
                        <label>Torso Posture</label>
                        <select
                          className="select"
                          value={sc.torso_posture || "auto"}
                          onChange={(e) => updateScene(idx, { torso_posture: e.target.value as TorsoPosture })}
                        >
                          <option value="auto">Auto (From Mood)</option>
                          <option value="upright">Upright</option>
                          <option value="lean_forward">Lean Forward (Intense)</option>
                          <option value="slouch">Slouch (Tired/Bored)</option>
                          <option value="bounce">Upbeat Bounce</option>
                        </select>
                      </div>
                      <div className="field">
                        <label>Legs / Lower Body</label>
                        <select
                          className="select"
                          value={sc.legs_action || "auto"}
                          onChange={(e) => updateScene(idx, { legs_action: e.target.value as LegsAction })}
                        >
                          <option value="auto">Auto (Match Pose)</option>
                          <option value="standing">Standing</option>
                          <option value="walk_cycle">Walking Cycle</option>
                          <option value="sitting_bed">Sitting on Bed</option>
                          <option value="sitting_chair">Sitting at Table</option>
                          <option value="jump">Excited Jump</option>
                        </select>
                      </div>
                      <div className="field">
                        <label>Left Arm Action</label>
                        <select
                          className="select"
                          value={sc.left_arm_action || "auto"}
                          onChange={(e) => updateScene(idx, { left_arm_action: e.target.value as ArmAction })}
                        >
                          <option value="auto">Auto</option>
                          <option value="relaxed">Relaxed at Side</option>
                          <option value="wave">Wave Hand</option>
                          <option value="point_out">Point Out</option>
                          <option value="point_up">Point Up (Idea/Cheer)</option>
                          <option value="on_hip">Hand on Hip</option>
                          <option value="crossed">Arms Crossed</option>
                          <option value="on_head">Hand on Head (Shocked)</option>
                          <option value="rest_on_table">Rest on Table</option>
                          <option value="hold_prop">Hold Prop</option>
                          <option value="thumbs_up">Thumbs Up</option>
                        </select>
                      </div>
                      <div className="field">
                        <label>Right Arm Action</label>
                        <select
                          className="select"
                          value={sc.right_arm_action || "auto"}
                          onChange={(e) => updateScene(idx, { right_arm_action: e.target.value as ArmAction })}
                        >
                          <option value="auto">Auto</option>
                          <option value="relaxed">Relaxed at Side</option>
                          <option value="wave">Wave Hand</option>
                          <option value="point_out">Point Out</option>
                          <option value="point_up">Point Up (Idea/Cheer)</option>
                          <option value="on_hip">Hand on Hip</option>
                          <option value="crossed">Arms Crossed</option>
                          <option value="on_head">Hand on Head (Shocked)</option>
                          <option value="rest_on_table">Rest on Table</option>
                          <option value="hold_prop">Hold Prop</option>
                          <option value="thumbs_up">Thumbs Up</option>
                        </select>
                      </div>
                      <div className="field">
                        <label>Mouth Override</label>
                        <select
                          className="select"
                          value={sc.mouth_mode || "auto_lipsync"}
                          onChange={(e) => updateScene(idx, { mouth_mode: e.target.value as MouthMode })}
                        >
                          <option value="auto_lipsync">Auto Lip-Sync (Voice)</option>
                          <option value="warm_smile">Warm Gentle Smile</option>
                          <option value="toothy_grin">Big Toothy Grin</option>
                          <option value="sad_frown">Sad Frown</option>
                          <option value="flat_bored">Flat Line (Bored)</option>
                          <option value="shocked_o">Shocked Open O</option>
                        </select>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {sc.template === "story_2d" && (
                <div className="grid-3">
                  <div className="field">
                    <label>Drawn Character Pack</label>
                    <select
                      className="select"
                      value={sc.character_id || ""}
                      onChange={(e) => updateScene(idx, { character_id: e.target.value || null })}
                    >
                      <option value="">Default Starter Chibi</option>
                      {characters.map((ch) => (
                        <option key={ch.id} value={ch.id}>
                          {ch.name}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="field">
                    <label>Room Pose Preset</label>
                    <select
                      className="select"
                      value={sc.pose || "standing"}
                      onChange={(e) => updateScene(idx, { pose: e.target.value as PoseType })}
                    >
                      <option value="standing">Standing</option>
                      <option value="sitting_bed">Sitting on Bed</option>
                      <option value="sitting_chair">Sitting at Table</option>
                      <option value="riding_bike">Riding Bicycle</option>
                    </select>
                  </div>
                  <div className="field">
                    <label>Eye Expression</label>
                    <select
                      className="select"
                      value={sc.eye_state || "normal"}
                      onChange={(e) => updateScene(idx, { eye_state: e.target.value as EyeState })}
                    >
                      <option value="normal">Normal</option>
                      <option value="half_lidded">Half-Lidded (Bored)</option>
                      <option value="wide">Wide (Shocked)</option>
                      <option value="angry">Angry</option>
                      <option value="wink">Wink</option>
                      <option value="sad">Sad / Worried</option>
                      <option value="teary">Teary Eyes</option>
                    </select>
                  </div>
                  <div className="field">
                    <label>After Effects Camera FX</label>
                    <select
                      className="select"
                      value={sc.camera_fx || "none"}
                      onChange={(e) => updateScene(idx, { camera_fx: e.target.value as CameraFx })}
                    >
                      <option value="none">None</option>
                      <option value="impact_zoom">Impact Pop Zoom</option>
                      <option value="camera_shake">Camera Shake</option>
                      <option value="whip_pan">Whip Pan In</option>
                    </select>
                  </div>
                  <div className="field">
                    <label>Comic Overlay FX</label>
                    <select
                      className="select"
                      value={sc.comic_fx || "none"}
                      onChange={(e) => updateScene(idx, { comic_fx: e.target.value as ComicFx })}
                    >
                      <option value="none">None</option>
                      <option value="rain">Rain Storm Overlay</option>
                      <option value="tear_drop">Emotional Tear Drop</option>
                      <option value="heart">Warm Hearts</option>
                      <option value="speed_lines">Anime Speed Lines</option>
                      <option value="sweat_drop">Sweat Drop</option>
                      <option value="sparkle">Sparkle Stars</option>
                      <option value="chain_arrows">Chain Energy Arrows</option>
                    </select>
                  </div>
                  <div className="field">
                    <label>Auto SFX Cue</label>
                    <select
                      className="select"
                      value={sc.sfx_cue || "none"}
                      onChange={(e) => updateScene(idx, { sfx_cue: e.target.value as SfxCue })}
                    >
                      <option value="none">No SFX</option>
                      <option value="pop">Pop</option>
                      <option value="whoosh">Whoosh</option>
                      <option value="boom">Dramatic Boom</option>
                      <option value="ding">Sparkle Ding</option>
                      <option value="bike_bell">Bicycle Bell</option>
                    </select>
                  </div>
                </div>
              )}

              {(sc.template === "character_stage" || sc.template === "dialogue_skit" || sc.template === "story_2d") && (
                <div className="grid-3">
                  <div className="field">
                    <label>Host Shirt Color</label>
                    <input
                      type="color"
                      className="input"
                      style={{ height: 36, padding: 2 }}
                      value={sc.character_shirt_color}
                      onChange={(e) => updateScene(idx, { character_shirt_color: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label>Host Expression / Mood</label>
                    <select
                      className="select"
                      value={sc.character_mood}
                      onChange={(e) => updateScene(idx, { character_mood: e.target.value as MoodType })}
                    >
                      <option value="explaining">Explaining</option>
                      <option value="warm">Warm / Kind</option>
                      <option value="sad">Sad / Emotional</option>
                      <option value="excited">Excited</option>
                      <option value="shocked">Shocked / Surprised</option>
                      <option value="thinking">Thinking / Curious</option>
                      <option value="neutral">Neutral</option>
                    </select>
                  </div>
                  {sc.template === "story_2d" && (
                    <>
                      <div className="field">
                        <label>2nd Character (Partner)</label>
                        <select
                          className="select"
                          value={sc.show_partner ? (sc.partner_role || "friend") : "none"}
                          onChange={(e) => {
                            const val = e.target.value as PartnerRole;
                            updateScene(idx, {
                              show_partner: val !== "none",
                              partner_role: val,
                            });
                          }}
                        >
                          <option value="none">Solo Scene</option>
                          <option value="elder">Elder Uncle (Glasses + Silver Hair)</option>
                          <option value="student">Student / Youth</option>
                          <option value="shopkeeper">Shopkeeper / Chai Wala</option>
                          <option value="friend">Friend (Curly)</option>
                        </select>
                      </div>
                      <div className="field">
                        <label>Comic Speech Bubble (Quote)</label>
                        <input
                          className="input"
                          placeholder='e.g. "Bas kisi aur ki madad kar dena"'
                          value={sc.speech_bubble || ""}
                          onChange={(e) => updateScene(idx, { speech_bubble: e.target.value })}
                        />
                      </div>
                    </>
                  )}
                  <div className="field">
                    <label>Character Action</label>
                    <select
                      className="select"
                      value={sc.action}
                      onChange={(e) => updateScene(idx, { action: e.target.value as AnimationAction })}
                    >
                      <option value="character_present">Present</option>
                      <option value="character_talk">Talk</option>
                      <option value="character_celebrate">Celebrate</option>
                    </select>
                  </div>
                </div>
              )}

              {sc.template === "dialogue_skit" && (
                <div className="grid-3">
                  <div className="field">
                    <label>Active Speaker</label>
                    <select
                      className="select"
                      value={sc.speaker_turn || "A"}
                      onChange={(e) => updateScene(idx, { speaker_turn: e.target.value as "A" | "B" | "both" })}
                    >
                      <option value="A">Speaker A (Left)</option>
                      <option value="B">Speaker B (Right)</option>
                      <option value="both">Both Speaking</option>
                    </select>
                  </div>
                  <div className="field">
                    <label>Partner Shirt Color</label>
                    <input
                      type="color"
                      className="input"
                      style={{ height: 36, padding: 2 }}
                      value={sc.partner_shirt_color || "#EC4899"}
                      onChange={(e) => updateScene(idx, { partner_shirt_color: e.target.value })}
                    />
                  </div>
                  <div className="field">
                    <label>Partner Mood</label>
                    <select
                      className="select"
                      value={sc.partner_mood || "neutral"}
                      onChange={(e) => updateScene(idx, { partner_mood: e.target.value as MoodType })}
                    >
                      <option value="neutral">Neutral</option>
                      <option value="explaining">Explaining</option>
                      <option value="excited">Excited</option>
                      <option value="shocked">Shocked</option>
                      <option value="thinking">Thinking</option>
                    </select>
                  </div>
                </div>
              )}

              <div className="field" style={{ marginBottom: 0 }}>
                <label>Narration Line</label>
                <input
                  className="input"
                  value={sc.narration}
                  onChange={(e) => updateScene(idx, { narration: e.target.value })}
                />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

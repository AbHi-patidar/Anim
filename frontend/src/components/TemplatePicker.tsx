import React, { useState } from "react";
import { BarChart3, BookOpen, GitCompare, Milestone, Plus, User, Users } from "lucide-react";
import type { AspectRatio, TemplateType } from "../types/project";

interface Props {
  onCreate: (name: string, template: TemplateType, aspect: AspectRatio) => Promise<void>;
}

const TEMPLATES: {
  id: TemplateType;
  title: string;
  desc: string;
  color: string;
  icon: React.ReactNode;
}[] = [
  {
    id: "story_2d",
    title: "2D Storytime Puppet (NOT YOUR TYPE Style)",
    desc: "Fastest! Layered illustrated rooms, sitting/standing poses, toothy grins, camera shakes & SFX.",
    color: "#22c55e",
    icon: <BookOpen size={18} color="#22c55e" />,
  },
  {
    id: "explainer_chart",
    title: "3D Explainer / Bar Chart",
    desc: "Beveled 3D bar columns, glowing studio podium, floating 3D headlines & value labels.",
    color: "#38bdf8",
    icon: <BarChart3 size={18} color="#38bdf8" />,
  },
  {
    id: "character_stage",
    title: "3D Presenter / Story Character",
    desc: "Stylized character with Rhubarb lip-sync, blinks, eyebrow moods, props & 10 environments.",
    color: "#f59e0b",
    icon: <User size={18} color="#f59e0b" />,
  },
  {
    id: "dialogue_skit",
    title: "2-Character Dialogue Skit",
    desc: "Two characters facing each other with speaker-turn lip-sync, gestures & reactions.",
    color: "#ec4899",
    icon: <Users size={18} color="#ec4899" />,
  },
  {
    id: "comparison_split",
    title: "3D Split Comparison (A vs B)",
    desc: "Side-by-side animated 3D comparison cards with center VS badge for reviews & benchmarks.",
    color: "#8b5cf6",
    icon: <GitCompare size={18} color="#8b5cf6" />,
  },
  {
    id: "timeline_map",
    title: "3D Timeline / Milestone Journey",
    desc: "3D milestone nodes along a track with an animated glowing marker moving through stages.",
    color: "#10b981",
    icon: <Milestone size={18} color="#10b981" />,
  },
];

export const TemplatePicker: React.FC<Props> = ({ onCreate }) => {
  const [name, setName] = useState("New 3D Video Project");
  const [aspect, setAspect] = useState<AspectRatio>("16:9");
  const [creating, setCreating] = useState<TemplateType | null>(null);

  const handlePick = async (tpl: TemplateType) => {
    setCreating(tpl);
    try {
      await onCreate(name.trim() || "Untitled 3D Video", tpl, aspect);
    } finally {
      setCreating(null);
    }
  };

  return (
    <div className="content">
      <div className="card">
        <h3>Create New 3D Video Project</h3>
        <div className="grid-2">
          <div className="field">
            <label>Project Name</label>
            <input className="input" value={name} onChange={(e) => setName(e.target.value)} />
          </div>
          <div className="field">
            <label>Target Format</label>
            <select
              className="select"
              value={aspect}
              onChange={(e) => setAspect(e.target.value as AspectRatio)}
            >
              <option value="16:9">16:9 YouTube Long-Form (1920×1080)</option>
              <option value="9:16">9:16 YouTube Shorts (1080×1920)</option>
            </select>
          </div>
        </div>

        <div className="grid-2" style={{ marginTop: 8 }}>
          {TEMPLATES.map((t) => (
            <div key={t.id} className="scene-card">
              <div style={{ display: "flex", alignItems: "center", gap: 8, marginBottom: 6 }}>
                {t.icon}
                <strong>{t.title}</strong>
              </div>
              <p className="muted" style={{ marginTop: 0 }}>{t.desc}</p>
              <button
                className="btn btn-primary"
                disabled={creating !== null}
                onClick={() => handlePick(t.id)}
              >
                <Plus size={14} /> {creating === t.id ? "Creating..." : `Start with ${t.title}`}
              </button>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

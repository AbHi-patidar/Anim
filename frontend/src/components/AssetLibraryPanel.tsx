import React, { useState } from "react";
import { Box, ExternalLink, Trash2, Upload } from "lucide-react";
import { api } from "../api/client";
import type { AssetItem } from "../types/project";

interface Props {
  assets: AssetItem[];
  freeSources: { name: string; url: string; note: string }[];
  onRefresh: () => Promise<void>;
}

export const AssetLibraryPanel: React.FC<Props> = ({ assets, freeSources, onRefresh }) => {
  const [name, setName] = useState("");
  const [category, setCategory] = useState<"character" | "prop" | "environment">("prop");
  const [tags, setTags] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  const handleUpload = async () => {
    if (!file) {
      setMsg("Select a .glb, .gltf, .fbx, .obj, or .blend file first.");
      return;
    }
    setUploading(true);
    setMsg(null);
    try {
      await api.uploadAsset(name || file.name, category, tags, file);
      setName("");
      setTags("");
      setFile(null);
      await onRefresh();
      setMsg("3D asset uploaded! Matching tags in future scripts will auto-import this model.");
    } catch (e: any) {
      setMsg(`Upload failed: ${e.message}`);
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="content">
      <div className="card">
        <h3>
          <Box size={17} /> Free 3D Asset Library (.glb / .gltf / .fbx / .obj / .blend)
        </h3>
        <p className="muted" style={{ marginTop: 0 }}>
          Upload any 3D character, animal, prop, or set here. Add comma-separated keywords (e.g.{" "}
          <code>elephant, jungle</code> or <code>food cart, street</code>) so the Auto-Scene Director
          automatically imports the 3D model whenever your script mentions those words—or attach it manually
          to any scene.
        </p>

        <div className="grid-3">
          <div className="field">
            <label>Asset Name</label>
            <input
              className="input"
              placeholder="e.g. Street Food Cart"
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </div>
          <div className="field">
            <label>Category</label>
            <select
              className="select"
              value={category}
              onChange={(e) => setCategory(e.target.value as "character" | "prop" | "environment")}
            >
              <option value="prop">3D Prop</option>
              <option value="character">3D Character / Animal</option>
              <option value="environment">3D Set / Environment</option>
            </select>
          </div>
          <div className="field">
            <label>Auto-Match Script Tags (comma-separated)</label>
            <input
              className="input"
              placeholder="e.g. street, food, stall, chaat"
              value={tags}
              onChange={(e) => setTags(e.target.value)}
            />
          </div>
        </div>

        <div style={{ display: "flex", gap: 10, alignItems: "center", flexWrap: "wrap" }}>
          <input
            type="file"
            accept=".glb,.gltf,.fbx,.obj,.blend"
            className="input"
            style={{ maxWidth: 340 }}
            onChange={(e) => setFile(e.target.files?.[0] || null)}
          />
          <button className="btn btn-primary" disabled={uploading} onClick={handleUpload}>
            <Upload size={14} /> {uploading ? "Uploading..." : "Upload 3D Asset"}
          </button>
        </div>
        {msg && <div style={{ marginTop: 8, color: "#93c5fd" }}>{msg}</div>}
      </div>

      <div className="card">
        <h3>Uploaded Project Assets ({assets.length})</h3>
        {assets.length === 0 ? (
          <div className="muted">No custom 3D assets uploaded yet. Download free CC0 models from the sources below!</div>
        ) : (
          <div className="grid-2">
            {assets.map((a) => (
              <div key={a.id} className="scene-card">
                <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                  <strong>{a.name}</strong>
                  <button
                    className="btn btn-danger"
                    style={{ padding: "4px 8px" }}
                    onClick={async () => {
                      await api.deleteAsset(a.id);
                      await onRefresh();
                    }}
                  >
                    <Trash2 size={13} />
                  </button>
                </div>
                <div className="muted" style={{ marginTop: 4 }}>
                  {a.category} • {a.file_ext} • {(a.size_bytes / 1024).toFixed(1)} KB
                </div>
                <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginTop: 6 }}>
                  {a.tags.map((t) => (
                    <span key={t} className="pill">
                      {t}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <div className="card">
        <h3>Free (\$0 / CC0) 3D Model Sources for Your Team</h3>
        <div className="grid-2">
          {freeSources.map((s) => (
            <div key={s.name} className="scene-card">
              <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <strong>{s.name}</strong>
                <a className="btn" style={{ padding: "4px 8px", fontSize: 12 }} href={s.url} target="_blank" rel="noreferrer">
                  <ExternalLink size={12} /> Open
                </a>
              </div>
              <div className="muted" style={{ marginTop: 4 }}>{s.note}</div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};

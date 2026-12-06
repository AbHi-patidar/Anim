import React, { useEffect, useRef, useState } from "react";
import { Brush, Eraser, Eye, Palette, Plus, RotateCcw, Save, Trash2, Upload } from "lucide-react";
import { api } from "../api/client";
import type { CharacterPack } from "../types/project";

interface Props {
  characters: CharacterPack[];
  slots: { id: string; label: string }[];
  onRefresh: () => Promise<void>;
}

const SWATCHES = [
  "#1C1917", // Comic ink
  "#F5C6A5", // Skin light
  "#D99B78", // Skin warm
  "#3E2723", // Brown hair
  "#7F1D1D", // Dark red hair
  "#38BDF8", // Cyan shirt
  "#EC4899", // Pink shirt
  "#FFFFFF", // Eye white / teeth
  "#691818", // Mouth interior
  "#EF7878", // Tongue
];

export const CharacterStudio: React.FC<Props> = ({ characters, slots, onRefresh }) => {
  const [selectedId, setSelectedId] = useState<string>(characters[0]?.id || "");
  const [activeSlot, setActiveSlot] = useState<string>("mouth_grin");
  const [tool, setTool] = useState<"brush" | "eraser">("brush");
  const [color, setColor] = useState<string>("#1C1917");
  const [brushSize, setBrushSize] = useState<number>(8);
  const [onionSkin, setOnionSkin] = useState<boolean>(true);

  const [newName, setNewName] = useState("My Custom Chibi");
  const [newHairStyle, setNewHairStyle] = useState<"messy" | "curly" | "spiky" | "bob">("messy");
  const [newShirt, setNewShirt] = useState("#38BDF8");
  const [newHair, setNewHair] = useState("#3E2723");
  const [msg, setMsg] = useState<string | null>(null);

  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const drawingRef = useRef<boolean>(false);
  const historyRef = useRef<ImageData[]>([]);

  useEffect(() => {
    if (!selectedId && characters.length > 0) {
      setSelectedId(characters[0].id);
    }
  }, [characters, selectedId]);

  const activeChar = characters.find((c) => c.id === selectedId) || characters[0] || null;

  // Load existing slot PNG into canvas if present, otherwise clear transparent
  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    historyRef.current = [];

    const hasSlot = activeChar?.slots?.[activeSlot];
    if (hasSlot && activeChar) {
      const img = new Image();
      img.crossOrigin = "anonymous";
      img.onload = () => {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
      };
      img.src = `/media/characters/${activeChar.id}/${activeSlot}.png?t=${Date.now()}`;
    }
  }, [activeChar?.id, activeSlot]);

  const pushHistory = () => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    historyRef.current.push(ctx.getImageData(0, 0, canvas.width, canvas.height));
    if (historyRef.current.length > 25) historyRef.current.shift();
  };

  const getCoords = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current!;
    const rect = canvas.getBoundingClientRect();
    return {
      x: ((e.clientX - rect.left) * canvas.width) / rect.width,
      y: ((e.clientY - rect.top) * canvas.height) / rect.height,
    };
  };

  const onPointerDown = (e: React.PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    pushHistory();
    drawingRef.current = true;
    const { x, y } = getCoords(e);
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineCap = "round";
    ctx.lineJoin = "round";
    ctx.lineWidth = brushSize;
    ctx.globalCompositeOperation = tool === "eraser" ? "destination-out" : "source-over";
    ctx.strokeStyle = color;
    ctx.lineTo(x + 0.1, y + 0.1);
    ctx.stroke();
  };

  const onPointerMove = (e: React.PointerEvent<HTMLCanvasElement>) => {
    if (!drawingRef.current) return;
    const ctx = canvasRef.current?.getContext("2d");
    if (!ctx) return;
    const { x, y } = getCoords(e);
    ctx.lineTo(x, y);
    ctx.stroke();
  };

  const onPointerUp = () => {
    drawingRef.current = false;
  };

  const handleUndo = () => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx || historyRef.current.length === 0) return;
    const prev = historyRef.current.pop()!;
    ctx.putImageData(prev, 0, 0);
  };

  const handleClear = () => {
    const canvas = canvasRef.current;
    const ctx = canvas?.getContext("2d");
    if (!canvas || !ctx) return;
    pushHistory();
    ctx.clearRect(0, 0, canvas.width, canvas.height);
  };

  const handleSaveSlot = async () => {
    if (!activeChar || !canvasRef.current) return;
    const dataUrl = canvasRef.current.toDataURL("image/png");
    await api.saveCharacterSlot(activeChar.id, activeSlot, dataUrl);
    await onRefresh();
    setMsg(`Saved drawn "${activeSlot}" onto ${activeChar.name}!`);
  };

  const handleUploadSlot = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const f = e.target.files?.[0];
    if (!f || !activeChar) return;
    await api.uploadCharacterSlot(activeChar.id, activeSlot, f);
    await onRefresh();
    setMsg(`Imported PNG into "${activeSlot}"!`);
  };

  const handleCreateChar = async () => {
    const created = await api.createCharacter({
      name: newName,
      shirt_color: newShirt,
      hair_color: newHair,
      skin_color: "#F5C6A5",
      hair_style: newHairStyle,
    });
    await onRefresh();
    setSelectedId(created.id);
    setMsg(`Created "${created.name}". Draw any custom eyes/mouths/poses below, or use it immediately!`);
  };

  return (
    <div className="content">
      <div className="card">
        <h3>
          <Palette size={17} /> 2D Puppet Character Drawing Studio (Draw Once → Animate Everywhere)
        </h3>
        <p className="muted" style={{ marginTop: 0 }}>
          Create your own cartoon character or customize an existing chibi pack. Draw directly onto any expression/pose
          slot (or upload transparent PNGs from Krita/Photoshop/Adobe Animate), and the Auto-Generate pipeline uses
          your art with automatic Rhubarb lip-sync &amp; eye blinks!
        </p>

        <div className="grid-3">
          <div className="field">
            <label>New Character Name</label>
            <input className="input" value={newName} onChange={(e) => setNewName(e.target.value)} />
          </div>
          <div className="field">
            <label>Base Hair Style</label>
            <select
              className="select"
              value={newHairStyle}
              onChange={(e) => setNewHairStyle(e.target.value as "messy" | "curly" | "spiky" | "bob")}
            >
              <option value="messy">Messy Chibi Bangs</option>
              <option value="curly">Curly Puff Hair</option>
              <option value="spiky">Spiky</option>
              <option value="bob">Bob Cut</option>
            </select>
          </div>
          <div style={{ display: "flex", gap: 8, alignItems: "flex-end", marginBottom: 10 }}>
            <div className="field" style={{ marginBottom: 0, width: 70 }}>
              <label>Shirt</label>
              <input type="color" className="input" style={{ height: 34, padding: 2 }} value={newShirt} onChange={(e) => setNewShirt(e.target.value)} />
            </div>
            <div className="field" style={{ marginBottom: 0, width: 70 }}>
              <label>Hair</label>
              <input type="color" className="input" style={{ height: 34, padding: 2 }} value={newHair} onChange={(e) => setNewHair(e.target.value)} />
            </div>
            <button className="btn btn-primary" onClick={handleCreateChar}>
              <Plus size={14} /> Create Pack
            </button>
          </div>
        </div>
        {msg && <div style={{ color: "#93c5fd", marginTop: 4 }}>{msg}</div>}
      </div>

      {activeChar && (
        <div className="grid-2">
          <div className="card">
            <div style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 10 }}>
              <select
                className="select"
                style={{ width: 250, fontWeight: 600 }}
                value={activeChar.id}
                onChange={(e) => setSelectedId(e.target.value)}
              >
                {characters.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.name} ({Object.keys(c.slots).length} custom slots)
                  </option>
                ))}
              </select>
              {characters.length > 1 && (
                <button
                  className="btn btn-danger"
                  onClick={async () => {
                    await api.deleteCharacter(activeChar.id);
                    await onRefresh();
                  }}
                >
                  <Trash2 size={13} /> Delete
                </button>
              )}
            </div>

            <div className="field">
              <label>Puppet Slot to Draw / Import</label>
              <select
                className="select"
                value={activeSlot}
                onChange={(e) => setActiveSlot(e.target.value)}
              >
                {slots.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.label} {activeChar.slots[s.id] ? "✓ (Custom Drawn)" : "(Uses Starter Base)"}
                  </option>
                ))}
              </select>
            </div>

            <div style={{ display: "flex", gap: 8, flexWrap: "wrap", marginBottom: 10, alignItems: "center" }}>
              <button className={`btn ${tool === "brush" ? "btn-primary" : ""}`} onClick={() => setTool("brush")}>
                <Brush size={13} /> Ink Brush
              </button>
              <button className={`btn ${tool === "eraser" ? "btn-primary" : ""}`} onClick={() => setTool("eraser")}>
                <Eraser size={13} /> Eraser
              </button>
              <button className="btn" onClick={handleUndo}>
                <RotateCcw size={13} /> Undo
              </button>
              <button className="btn" onClick={handleClear}>
                Clear
              </button>
              <button className={`btn ${onionSkin ? "btn-primary" : ""}`} onClick={() => setOnionSkin(!onionSkin)}>
                <Eye size={13} /> Guide
              </button>
            </div>

            <div style={{ display: "flex", gap: 6, flexWrap: "wrap", marginBottom: 10, alignItems: "center" }}>
              {SWATCHES.map((sw) => (
                <button
                  key={sw}
                  onClick={() => {
                    setColor(sw);
                    setTool("brush");
                  }}
                  style={{
                    width: 24,
                    height: 24,
                    borderRadius: 6,
                    background: sw,
                    border: color === sw ? "2px solid #fff" : "1px solid #475569",
                    cursor: "pointer",
                  }}
                />
              ))}
              <input
                type="color"
                value={color}
                onChange={(e) => {
                  setColor(e.target.value);
                  setTool("brush");
                }}
                style={{ width: 32, height: 24, padding: 0, border: "none", background: "transparent" }}
              />
              <span className="muted" style={{ marginLeft: 6 }}>Size: {brushSize}px</span>
              <input type="range" min={2} max={36} value={brushSize} onChange={(e) => setBrushSize(Number(e.target.value))} />
            </div>

            <div style={{ display: "flex", gap: 10, flexWrap: "wrap" }}>
              <button className="btn btn-accent" onClick={handleSaveSlot}>
                <Save size={14} /> Save Drawing to Slot
              </button>
              <label className="btn" style={{ cursor: "pointer" }}>
                <Upload size={14} /> Import PNG Layer
                <input type="file" accept=".png,.webp,.svg" hidden onChange={handleUploadSlot} />
              </label>
            </div>
          </div>

          <div className="card" style={{ display: "flex", flexDirection: "column", alignItems: "center" }}>
            <div className="muted" style={{ marginBottom: 8 }}>
              Drawing Canvas — <strong>{activeSlot}</strong> (Transparent PNG)
            </div>
            <div
              style={{
                position: "relative",
                width: 360,
                height: 360,
                background:
                  "repeating-conic-gradient(#1e293b 0% 25%, #0f172a 0% 50%) 50% / 20px 20px",
                border: "2px solid var(--border)",
                borderRadius: 12,
                overflow: "hidden",
              }}
            >
              {onionSkin && (
                <svg
                  viewBox="0 0 400 400"
                  style={{ position: "absolute", inset: 0, width: "100%", height: "100%", pointerEvents: "none", opacity: 0.28 }}
                >
                  <rect x="60" y="50" width="280" height="300" rx="110" fill="none" stroke="#93c5fd" strokeWidth="3" strokeDasharray="6 6" />
                  <circle cx="150" cy="180" r="24" fill="none" stroke="#93c5fd" strokeWidth="2" strokeDasharray="4 4" />
                  <circle cx="250" cy="180" r="24" fill="none" stroke="#93c5fd" strokeWidth="2" strokeDasharray="4 4" />
                  <ellipse cx="200" cy="270" rx="55" ry="28" fill="none" stroke="#fcd34d" strokeWidth="2" strokeDasharray="4 4" />
                </svg>
              )}
              <canvas
                ref={canvasRef}
                width={400}
                height={400}
                style={{ width: "100%", height: "100%", cursor: "crosshair", touchAction: "none" }}
                onPointerDown={onPointerDown}
                onPointerMove={onPointerMove}
                onPointerUp={onPointerUp}
                onPointerLeave={onPointerUp}
              />
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

# Anim Studio (2D Storytime + 3D Blender)

Local & team studio for turning skits and scripts (English / Hindi / Hinglish) into animated `16:9` YouTube videos and `9:16` Shorts powered by **Pillow 2D Storytime**, **Blender (`bpy`)**, **FFmpeg**, **FastAPI**, **React**, **faster-whisper**, **edge-tts / ElevenLabs**, and **Rhubarb Lip Sync**.

---

## Option 1: Share on Same Wi-Fi / Office Network (Zero Install)
Because the backend serves the built frontend directly (`frontend/dist`), once the studio is running on one PC:
1. Run `start_studio.bat` (or `.\start_studio.ps1`).
2. Find your local IP (`ipconfig` → IPv4 Address, e.g. `192.168.1.25`).
3. Teammates open **`http://192.168.1.25:8000/`** in their browser and renders execute on your host machine.

---

## Option 2: Transfer to Each Teammate's PC (Git / Zip)
This repo includes `.gitignore` so heavy/machine-local folders (`backend/.venv`, `frontend/node_modules`, `tools/rhubarb`, `renders/`) are excluded automatically.

### First-Time Setup on a Teammate's Windows PC
1. Install **Python 3.11+** and **FFmpeg** (`winget install Gyan.FFmpeg`).
   - *(Optional)* Install **Blender 4.x / 5.x** only if you plan to render 3D templates (`toon_story`, `explainer_chart`). Fast **2D Storytime (`story_2d`)** works without Blender.
   - *(Node.js is NOT required to run — `frontend/dist` is pre-built, though needed if editing React files.)*
2. Double-click **`setup_team.bat`** (or run `.\setup_team.ps1`).
3. Double-click **`start_studio.bat`** and open **`http://localhost:8000/`**.

---

## Option 3: "Drop Skit on Antigravity → Generate Video" Team Workflow
This workspace ships with a shared Antigravity skill at `.agents/skills/make-video-from-skit/SKILL.md`.
When any teammate opens this folder in Antigravity and shares a skit:
1. Antigravity automatically detects the skit language/tone (Hindi, Hinglish, or English) and recommends/uses the matching neural voice (`hi-IN-MadhurNeural`, `hi-IN-SwaraNeural`, `en-IN-PrabhatNeural`, `en-US-ChristopherNeural`, etc.).
2. Creates a project on `http://127.0.0.1:8000`, plans ~4–7s story cuts, enriches dialogue scenes with two characters (`elder`, `student`, `shopkeeper`, `friend`), props (`coin`, `rupee_note`, `umbrella`, `coffee_cup`, etc.), speech bubbles, emotions (`sad`, `teary`, `warm_smile`), rain/FX, per-body-part actions, and built-in background music presets.
3. Renders Draft (`16 fps`) for quick review or Final `1080p`, visually inspects frames, and returns the MP4 link.

---

## Frontend Development Mode (Optional, UI Edits Only)
If editing files inside `frontend/src/`:
```powershell
cd frontend
npm install
npm run build   # updates frontend/dist served at http://localhost:8000
```
Or run Vite dev server (`npm run dev -- --host --port 5173`) alongside FastAPI (`:8000`).

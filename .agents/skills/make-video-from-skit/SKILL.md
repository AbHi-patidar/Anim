---
name: make-video-from-skit
description: >-
  Turns a team-provided skit, story, or script (English, Hindi, or Hinglish) into
  an animated 2D Storytime or 3D Blender video using the local Anim Studio API.
  Use whenever a user uploads or pastes a skit/script or asks to generate a video from a story.
---

# Make Video from Skit (Team Runbook)

Follow this procedure whenever a teammate provides a skit, `.txt`/`.srt` script, or dialogue story to turn into a video.

## 1. Ensure Anim Studio Server Is Live
Check `http://127.0.0.1:8000/api/health` (always bypass system proxies with `curl.exe --noproxy "*"` or `httpx.Client(trust_env=False)`).
If not running, start the single-origin studio daemon from `backend/`:
```powershell
cd backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

## 2. Select Defaults from the Skit
- **Visual Style**: Default to `story_2d` (fast 2D Storytime cartoon, ~2–3 min per 85s video) unless the user specifically asks for 3D (`toon_story` or `studio_3d`).
- **Voice (`edge_tts`)**:
  - Hindi / Hinglish: `hi-IN-MadhurNeural` (male) or `hi-IN-SwaraNeural` (female)
  - Indian English: `en-IN-PrabhatNeural` / `en-IN-NeerjaNeural`
  - US / UK English: `en-US-ChristopherNeural`, `en-US-AriaNeural`, `en-GB-RyanNeural`
- **Aspect Ratio**: `16:9` (YouTube) or `9:16` (Shorts/Reels).
- **BGM Preset**: `auto` (selects `emotional_piano` for emotional/warm/sad stories, `lofi_chill` otherwise), or explicit `emotional_piano`, `lofi_chill`, `upbeat_story`, `none`.
- **Render Mode**: `draft` (`16 fps`, fast RMS lip-sync) for fast team previews, `final` (`1080p`, Rhubarb phoneme lip-sync) for publishing.

## 3. Direct Scenes Smartly & Render
Run the helper script [render_skit.py](./scripts/render_skit.py):
- Option A (One-shot):
  ```powershell
  backend\.venv\Scripts\python.exe .agents\skills\make-video-from-skit\scripts\render_skit.py --title "My Skit" --script-file path\to\skit.txt --voice hi-IN-MadhurNeural --style story_2d --mode draft
  ```
- Option B (LLM Hand-Directed — Best Quality):
  1. Run with `--plan-only` to generate TTS, Whisper word timestamps, and initial scenes JSON.
  2. Read the planned scenes JSON and refine any scene beats via `--scenes-override <edited_json>` before rendering:
     - Set `show_partner: true` + `partner_role` (`elder`, `student`, `shopkeeper`, `friend`) and alternate `speaker_turn` (`"A"` / `"B"`) for dialogues.
     - Put spoken quotes into `speech_bubble`.
     - Match `environment` (`city_street`, `cafe`, `office`, `cozy_room`, `kitchen`, `nature_park`, `classroom`, `stage_podcast`, `space`, `studio`), `prop` (`coin`, `rupee_note`, `umbrella`, `coffee_cup`, `bag`, `laptop`, `phone`, `trophy`, `megaphone`), `eye_state` (`normal`, `half_lidded`, `wide`, `angry`, `wink`, `sad`, `teary`), `mouth_mode` (`auto_lipsync`, `warm_smile`, `toothy_grin`, `sad_frown`, `flat_bored`, `shocked_o`), and `comic_fx` (`rain`, `tear_drop`, `heart`, `speed_lines`, `sweat_drop`, `sparkle`).
     - Vary `head_action`, `torso_posture`, `left_arm_action`, `right_arm_action`, and `legs_action` across cuts.

## 4. Visual Verification & Delivery
1. Verify `final_output.mp4` exists under `backend/app/storage/renders/<job_id>/final_output.mp4`.
2. Inspect 2 rendered PNG frames from `backend/app/storage/renders/<job_id>/scene_*/frames/` with `read_file` to confirm staging, expressions, and speech bubbles look clean.
3. Reply with:
   - Direct MP4 URL: `http://localhost:8000/media/renders/<job_id>/final_output.mp4`
   - Clickable local MP4 link
   - Studio edit link: `http://localhost:8000/` (mentioning the project name in the sidebar so the team can fine-tune in **Edit Scenes** or click **Render 1080p**)

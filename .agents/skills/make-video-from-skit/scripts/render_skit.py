from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import httpx


def main() -> None:
    parser = argparse.ArgumentParser(description="Create and render an Anim Studio video from a skit.")
    parser.add_argument("--title", default="Team Skit Video")
    parser.add_argument("--script", default=None, help="Raw skit/script text")
    parser.add_argument("--script-file", default=None, help="Path to .txt or .srt script file")
    parser.add_argument("--style", default="story_2d", choices=["story_2d", "toon_story", "studio_3d"])
    parser.add_argument("--aspect", default="16:9", choices=["16:9", "9:16"])
    parser.add_argument("--voice", default="hi-IN-MadhurNeural")
    parser.add_argument("--bgm", default="auto", choices=["auto", "emotional_piano", "lofi_chill", "upbeat_story", "none"])
    parser.add_argument("--mode", default="draft", choices=["draft", "final"])
    parser.add_argument("--plan-only", action="store_true", help="Generate voiceover + Whisper + scene plan JSON and stop before rendering")
    parser.add_argument("--project-id", default=None, help="Reuse existing project id (useful with --scenes-override)")
    parser.add_argument("--scenes-override", default=None, help="Path to JSON file containing edited SceneSpec list")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    args = parser.parse_args()

    script_text = args.script or ""
    if args.script_file:
        script_text = Path(args.script_file).read_text(encoding="utf-8")
    if not script_text.strip() and not args.project_id:
        raise SystemExit("Provide --script, --script-file, or --project-id.")

    with httpx.Client(base_url=args.base_url, timeout=60.0, trust_env=False) as client:
        health = client.get("/api/health")
        health.raise_for_status()

        if args.project_id:
            proj = client.get(f"/api/projects/{args.project_id}").json()
            pid = proj["id"]
        else:
            proj = client.post(
                "/api/projects",
                json={"name": args.title, "template": args.style if args.style == "story_2d" else "character_stage", "aspect_ratio": args.aspect},
            ).json()
            pid = proj["id"]
            proj["visual_style"] = args.style
            proj["script_raw"] = script_text
            proj["audio"]["tts_voice"] = args.voice
            proj["audio"]["bgm_preset"] = args.bgm
            proj = client.put(f"/api/projects/{pid}", json=proj).json()
            print(f"CREATED_PROJECT={pid}")

        if args.scenes_override:
            override_scenes = json.loads(Path(args.scenes_override).read_text(encoding="utf-8"))
            proj["scenes"] = override_scenes
            proj = client.put(f"/api/projects/{pid}", json=proj).json()
            print(f"APPLIED_SCENES_OVERRIDE count={len(override_scenes)}")
        elif args.plan_only:
            client.post(
                "/api/audio/generate-tts",
                json={
                    "project_id": pid,
                    "text": script_text,
                    "provider": "edge_tts",
                    "tts_voice": args.voice,
                    "auto_transcribe": True,
                },
            ).raise_for_status()
            planned = client.post(
                f"/api/projects/{pid}/auto-scenes",
                json={"script_text": script_text, "use_existing_captions": True, "visual_style": args.style},
            ).json()
            out_plan = Path(f"{pid}_plan.json")
            out_plan.write_text(json.dumps(planned["scenes"], indent=2), encoding="utf-8")
            print(f"PLAN_SAVED={out_plan.resolve()} SCENES={len(planned['scenes'])}")
            return

        if args.project_id or args.scenes_override:
            job = client.post("/api/render/start", json={"project_id": pid, "mode": args.mode, "force_rerender": True}).json()
        else:
            job = client.post(
                "/api/render/auto-generate",
                json={
                    "project_id": pid,
                    "script_text": script_text,
                    "visual_style": args.style,
                    "aspect_ratio": args.aspect,
                    "provider": "edge_tts",
                    "tts_voice": args.voice,
                    "mode": args.mode,
                },
            ).json()

        jid = job["job_id"]
        print(f"JOB_ID={jid}", flush=True)
        last_msg = ""
        while True:
            st = client.get(f"/api/render/jobs/{jid}").json()
            if st["message"] != last_msg:
                last_msg = st["message"]
                print(f"[{st['status']} {st['progress_percent']:.1f}%] {last_msg}", flush=True)
            if st["status"] in ("completed", "failed"):
                print(f"FINAL_STATUS={st['status']} OUTPUT_URL={st.get('output_video_url')} ERROR={st.get('error')}", flush=True)
                if st["status"] != "completed":
                    raise SystemExit(1)
                break
            time.sleep(2.0)


if __name__ == "__main__":
    main()

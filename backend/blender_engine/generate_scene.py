import argparse
import json
import sys
from pathlib import Path

ENGINE_DIR = Path(__file__).resolve().parent
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

import bpy
from common.camera import setup_camera
from common.lighting import setup_lighting
from common.render_setup import configure_render
from common.utils import clear_scene
from templates.character_stage import build_character_stage
from templates.comparison_split import build_comparison_split
from templates.dialogue_skit import build_dialogue_skit
from templates.explainer_chart import build_explainer_chart
from templates.timeline_map import build_timeline_map


def main() -> None:
    if "--" in sys.argv:
        argv = sys.argv[sys.argv.index("--") + 1 :]
    else:
        argv = []

    parser = argparse.ArgumentParser()
    parser.add_argument("--spec", required=True)
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--save-blend", required=False)
    parser.add_argument("--build-only", action="store_true")
    args = parser.parse_args(argv)

    payload = json.loads(Path(args.spec).read_text(encoding="utf-8"))
    scene_spec = payload["scene"]
    render_cfg = payload["render"]
    lipsync_path = payload.get("lipsync_path")

    clear_scene()

    total_frames = max(12, int(render_cfg.get("frames", 72)))
    fps = int(render_cfg.get("fps", 24))
    is_vertical = int(render_cfg.get("height", 1080)) > int(render_cfg.get("width", 1920))
    subsurf_level = int(render_cfg.get("subdivision_level", 1))

    configure_render(render_cfg, args.out_dir)

    setup_lighting(
        preset=scene_spec.get("lighting", "studio"),
        bg_color=scene_spec.get("bg_color", "#0F172A"),
        accent_color=scene_spec.get("accent_color", "#3B82F6"),
    )

    template = scene_spec.get("template", "explainer_chart")
    if template == "character_stage":
        target_loc = build_character_stage(
            scene_spec=scene_spec,
            total_frames=total_frames,
            fps=fps,
            lipsync_path=lipsync_path,
            subsurf_level=subsurf_level,
        )
    elif template == "dialogue_skit":
        target_loc = build_dialogue_skit(
            scene_spec=scene_spec,
            total_frames=total_frames,
            fps=fps,
            lipsync_path=lipsync_path,
            subsurf_level=subsurf_level,
        )
    elif template == "comparison_split":
        target_loc = build_comparison_split(
            scene_spec=scene_spec,
            total_frames=total_frames,
            subsurf_level=subsurf_level,
        )
    elif template == "timeline_map":
        target_loc = build_timeline_map(
            scene_spec=scene_spec,
            total_frames=total_frames,
            subsurf_level=subsurf_level,
        )
    else:
        target_loc = build_explainer_chart(
            scene_spec=scene_spec,
            total_frames=total_frames,
            subsurf_level=subsurf_level,
        )

    setup_camera(
        angle=scene_spec.get("camera_angle", "orbit"),
        total_frames=total_frames,
        is_vertical=is_vertical,
        target_loc=target_loc,
    )

    if args.save_blend:
        blend_path = Path(args.save_blend)
        blend_path.parent.mkdir(parents=True, exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(blend_path))

    if not args.build_only:
        bpy.ops.render.render(animation=True)


if __name__ == "__main__":
    main()

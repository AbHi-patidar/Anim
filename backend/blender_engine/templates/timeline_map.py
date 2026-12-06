import bpy
from common.asset_loader import import_custom_asset
from common.environments import build_environment
from common.utils import (
    add_toon_outline,
    create_3d_text,
    make_material,
    make_styled_material,
    set_bezier_easing,
)


def build_timeline_map(scene_spec: dict, total_frames: int, subsurf_level: int = 1) -> tuple[float, float, float]:
    accent = scene_spec.get("accent_color", "#10B981")
    visual_style = scene_spec.get("visual_style", "toon_story")
    env_name = scene_spec.get("environment", "studio")
    is_toon = visual_style == "toon_story"
    headline = (scene_spec.get("headline") or "TIMELINE")[:32]
    steps = scene_spec.get("timeline_steps") or [
        {"label": "STEP 1", "detail": "Start"},
        {"label": "STEP 2", "detail": "Build"},
        {"label": "STEP 3", "detail": "Launch"},
    ]
    steps = steps[:5]

    build_environment(env_name, visual_style=visual_style, accent_color=accent)
    import_custom_asset(scene_spec.get("custom_asset_path"), location=(0.0, 1.3, 0.0), target_height=1.2, visual_style=visual_style)

    n = len(steps)
    span = 4.2
    start_x = -span / 2.0
    spacing = span / max(1, n - 1) if n > 1 else 0.0

    # Horizontal 3D track bar
    mat_track = make_styled_material("TrackMat", "#334155", visual_style)
    bpy.ops.mesh.primitive_cylinder_add(vertices=16, radius=0.06, depth=span + 0.6, location=(0.0, 0.0, 0.85))
    track = bpy.context.active_object
    track.rotation_euler = (0.0, 1.5708, 0.0)
    track.data.materials.append(mat_track)

    mat_node = make_styled_material("NodeMat", accent, visual_style)
    mat_white = make_material("TlWhite", "#F8FAFC", emission_strength=1.3)
    mat_orb = make_material("TlRunner", "#F59E0B", emission_strength=3.2)

    node_xs = []
    for idx, st in enumerate(steps):
        nx = 0.0 if n == 1 else start_x + idx * spacing
        node_xs.append(nx)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=14, radius=0.22, location=(nx, 0.0, 0.85))
        sph = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        sph.data.materials.append(mat_node)
        if is_toon:
            add_toon_outline(sph, 0.014)

        create_3d_text(f"TlLbl_{idx}", str(st.get("label", f"S{idx+1}"))[:12], location=(nx, -0.1, 1.42), size=0.22, extrude=0.02, material=mat_white)
        det = str(st.get("detail", ""))[:18]
        if det:
            create_3d_text(f"TlDet_{idx}", det, location=(nx, -0.1, 0.42), size=0.14, extrude=0.01, material=mat_white)

    # Animated glowing runner orb gliding along the timeline nodes
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.28, location=(node_xs[0], -0.25, 0.85))
    runner = bpy.context.active_object
    runner.data.materials.append(mat_orb)
    for idx, nx in enumerate(node_xs):
        fr = 1 if n == 1 else max(1, int(round((idx / (n - 1)) * (total_frames - 4))) + 2)
        runner.location = (nx, -0.28, 0.85)
        runner.keyframe_insert(data_path="location", frame=fr)
    set_bezier_easing(runner)

    head_size = min(0.28, 4.2 / max(len(headline), 10))
    create_3d_text("TlHeadline", headline, location=(0.0, 0.2, 2.55), size=head_size, extrude=0.025, material=make_material("TlHeadMat", accent, emission_strength=2.2))

    return (0.0, 0.0, 1.25)

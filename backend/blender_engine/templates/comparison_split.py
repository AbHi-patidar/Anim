import bpy
from common.asset_loader import import_custom_asset
from common.environments import build_environment
from common.utils import (
    add_bevel,
    add_toon_outline,
    create_3d_text,
    make_material,
    make_styled_material,
    set_bezier_easing,
)


def build_comparison_split(scene_spec: dict, total_frames: int, subsurf_level: int = 1) -> tuple[float, float, float]:
    accent = scene_spec.get("accent_color", "#8B5CF6")
    visual_style = scene_spec.get("visual_style", "toon_story")
    env_name = scene_spec.get("environment", "studio")
    is_toon = visual_style == "toon_story"
    headline = (scene_spec.get("headline") or "COMPARISON")[:32]

    left = scene_spec.get("compare_left") or {"label": "BEFORE", "value": "1x", "points": ["Slow"], "color": "#EF4444"}
    right = scene_spec.get("compare_right") or {"label": "AFTER", "value": "10x", "points": ["Fast"], "color": "#10B981"}

    build_environment(env_name, visual_style=visual_style, accent_color=accent)
    import_custom_asset(scene_spec.get("custom_asset_path"), location=(0.0, 1.1, 0.0), target_height=1.2, visual_style=visual_style)

    mat_white = make_material("CmpWhite", "#F8FAFC", emission_strength=1.3)
    mat_vs = make_material("CmpVS", "#F59E0B", emission_strength=2.6)

    for idx, (cx, side_data) in enumerate([(-1.55, left), (1.55, right)]):
        col = side_data.get("color", "#3B82F6")
        mat_card = make_styled_material(f"CmpCard_{idx}", col, visual_style, roughness=0.25)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, 0.0, 1.25))
        card = bpy.context.active_object
        card.scale = (2.1, 0.28, 1.85)
        add_bevel(card, 0.04, 2)
        card.data.materials.append(mat_card)
        if is_toon:
            add_toon_outline(card, 0.015)

        start_f = 2 if idx == 0 else min(total_frames // 3, 12)
        end_f = min(total_frames, start_f + 12)
        card.scale = (0.05, 0.05, 0.05)
        card.keyframe_insert(data_path="scale", frame=1)
        card.keyframe_insert(data_path="scale", frame=start_f)
        card.scale = (2.1, 0.28, 1.85)
        card.keyframe_insert(data_path="scale", frame=end_f)
        set_bezier_easing(card)

        create_3d_text(f"CmpLbl_{idx}", str(side_data.get("label", "ITEM"))[:14], location=(cx, -0.18, 1.80), size=0.22, extrude=0.02, material=mat_white)
        create_3d_text(f"CmpVal_{idx}", str(side_data.get("value", ""))[:10], location=(cx, -0.18, 1.25), size=0.38, extrude=0.03, material=mat_white)
        pts = side_data.get("points") or []
        if pts:
            create_3d_text(f"CmpPt_{idx}", str(pts[0])[:24], location=(cx, -0.18, 0.72), size=0.14, extrude=0.01, material=mat_white)

    # Center VS badge
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=0.38, depth=0.14, location=(0.0, -0.1, 1.25))
    vs_disc = bpy.context.active_object
    vs_disc.rotation_euler = (1.5708, 0.0, 0.0)
    vs_disc.data.materials.append(make_styled_material("VsDisc", "#0F172A", visual_style))
    create_3d_text("VsText", "VS", location=(0.0, -0.20, 1.25), size=0.26, extrude=0.03, material=mat_vs)

    head_size = min(0.28, 4.2 / max(len(headline), 10))
    create_3d_text("CmpHeadline", headline, location=(0.0, 0.2, 2.75), size=head_size, extrude=0.025, material=make_material("CmpHeadMat", accent, emission_strength=2.2))

    return (0.0, 0.0, 1.35)

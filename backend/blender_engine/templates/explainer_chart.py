import math
import bpy
from common.utils import (
    add_bevel,
    add_toon_outline,
    create_3d_text,
    make_material,
    make_styled_material,
    set_bezier_easing,
)


BAR_PALETTE = ["#3B82F6", "#06B6D4", "#8B5CF6", "#10B981", "#F59E0B"]


def build_explainer_chart(scene_spec: dict, total_frames: int, subsurf_level: int = 1) -> tuple[float, float, float]:
    accent = scene_spec.get("accent_color", "#3B82F6")
    visual_style = scene_spec.get("visual_style", "toon_story")
    is_toon = visual_style == "toon_story"
    action = scene_spec.get("action", "chart_grow")
    headline = (scene_spec.get("headline") or "KEY INSIGHT")[:34]
    subtitle = (scene_spec.get("subtitle_text") or "")[:48]
    bars = scene_spec.get("chart_bars") or [
        {"label": "Q1", "value": 35},
        {"label": "Q2", "value": 60},
        {"label": "Q3", "value": 85},
        {"label": "Q4", "value": 100},
    ]
    bars = bars[:6]

    # Floor & studio stage disc
    mat_floor = make_material("StageFloor", "#0B1120", roughness=0.22, metallic=0.15)
    bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, 0.0))
    floor = bpy.context.active_object
    floor.data.materials.append(mat_floor)

    mat_podium = make_material("PodiumBase", "#1E293B", roughness=0.35, metallic=0.3)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=3.3, depth=0.18, location=(0.0, 0.0, 0.09))
    podium = bpy.context.active_object
    add_bevel(podium, 0.02, 2)
    podium.data.materials.append(mat_podium)

    mat_ring = make_material("AccentRing", accent, roughness=0.2, emission_strength=3.5)
    bpy.ops.mesh.primitive_torus_add(
        major_radius=3.32,
        minor_radius=0.03,
        major_segments=64,
        minor_segments=12,
        location=(0.0, 0.0, 0.18),
    )
    ring = bpy.context.active_object
    ring.data.materials.append(mat_ring)

    # Chart bars
    max_val = max(max(float(b.get("value", 1.0)) for b in bars), 1.0)
    n = len(bars)
    spacing = 1.05 if n <= 4 else 0.85
    start_x = -((n - 1) * spacing) / 2.0

    mat_text_white = make_material("TextWhite", "#F8FAFC", roughness=0.2, emission_strength=1.2)
    mat_text_accent = make_material("TextAccent", accent, roughness=0.2, emission_strength=2.2)

    for idx, b in enumerate(bars):
        x = start_x + idx * spacing
        val = float(b.get("value", 10.0))
        norm_h = max(0.35, (val / max_val) * 1.80)
        col_hex = b.get("color") or BAR_PALETTE[idx % len(BAR_PALETTE)]

        mat_bar = make_styled_material(f"BarMat_{idx}", col_hex, visual_style, roughness=0.22, metallic=0.25)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x, 0.0, 0.18))
        bar = bpy.context.active_object
        bar.name = f"ChartBar_{idx}"
        # Shift origin so scaling Z grows upward from podium top
        bar.data.transform(bpy.context.scene.cursor.matrix.Translation((0.0, 0.0, 0.5)))
        bar.scale = (0.52, 0.52, 0.02)
        add_bevel(bar, 0.04, 2)
        bar.data.materials.append(mat_bar)
        if is_toon:
            add_toon_outline(bar, 0.015)

        grow_start = 2 + idx * max(2, total_frames // (n * 3))
        grow_end = min(total_frames - 4, grow_start + max(8, total_frames // 3))
        if grow_end <= grow_start:
            grow_end = min(total_frames, grow_start + 6)

        bar.scale = (0.52, 0.52, 0.02)
        bar.keyframe_insert(data_path="scale", frame=1)
        bar.keyframe_insert(data_path="scale", frame=grow_start)
        bar.scale = (0.52, 0.52, norm_h)
        bar.keyframe_insert(data_path="scale", frame=grow_end)

        if action == "chart_pulse" and grow_end + 8 < total_frames:
            mid_p = (grow_end + total_frames) // 2
            bar.scale = (0.56, 0.56, norm_h * 1.12)
            bar.keyframe_insert(data_path="scale", frame=mid_p)
            bar.scale = (0.52, 0.52, norm_h)
            bar.keyframe_insert(data_path="scale", frame=total_frames)

        set_bezier_easing(bar)

        # Value label floating above bar
        val_str = f"{int(val)}" if abs(val - round(val)) < 0.05 else f"{val:.1f}"
        val_obj = create_3d_text(
            f"BarVal_{idx}",
            val_str,
            location=(x, -0.05, 0.35),
            size=0.24,
            extrude=0.02,
            material=mat_text_white,
        )
        val_obj.scale = (0.01, 0.01, 0.01)
        val_obj.keyframe_insert(data_path="scale", frame=grow_start)
        val_obj.location = (x, -0.05, 0.18 + norm_h + 0.25)
        val_obj.scale = (1.0, 1.0, 1.0)
        val_obj.keyframe_insert(data_path="location", frame=grow_end)
        val_obj.keyframe_insert(data_path="scale", frame=grow_end)
        set_bezier_easing(val_obj)

        # Category label in front of bar
        lbl = str(b.get("label", f"B{idx+1}"))[:8]
        create_3d_text(
            f"BarLabel_{idx}",
            lbl,
            location=(x, -0.58, 0.26),
            rotation_euler=(math.radians(68.0), 0.0, 0.0),
            size=0.20,
            extrude=0.015,
            material=mat_text_white,
        )

    # Floating 3D Headline & Subtitle
    title_size = min(0.28, 4.2 / max(len(headline), 10))
    title_obj = create_3d_text(
        "Headline3D",
        headline,
        location=(0.0, 0.35, 2.82),
        size=title_size,
        extrude=0.025,
        material=mat_text_accent,
    )
    title_obj.scale = (0.01, 0.01, 0.01)
    title_obj.keyframe_insert(data_path="scale", frame=1)
    title_obj.scale = (1.0, 1.0, 1.0)
    title_obj.keyframe_insert(data_path="scale", frame=min(14, total_frames))
    set_bezier_easing(title_obj)

    if subtitle:
        create_3d_text(
            "Subtitle3D",
            subtitle,
            location=(0.0, 0.35, 2.48),
            size=0.145,
            extrude=0.015,
            material=mat_text_white,
        )

    # Ambient 3D floating geometric orbs for parallax depth
    mat_orb = make_material("AmbientOrb", accent, roughness=0.15, metallic=0.6, emission_strength=1.5)
    orb_coords = [(-3.2, 1.8, 2.6), (3.4, 2.0, 2.2), (-2.6, 2.5, 1.2), (2.9, 1.6, 3.1)]
    for i, (ox, oy, oz) in enumerate(orb_coords):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=max(1, subsurf_level), radius=0.14, location=(ox, oy, oz))
        orb = bpy.context.active_object
        orb.name = f"Orb_{i}"
        orb.data.materials.append(mat_orb)
        orb.keyframe_insert(data_path="location", frame=1)
        orb.location = (ox, oy, oz + (0.35 if i % 2 == 0 else -0.35))
        orb.keyframe_insert(data_path="location", frame=max(2, total_frames // 2))
        orb.location = (ox, oy, oz)
        orb.keyframe_insert(data_path="location", frame=total_frames)
        set_bezier_easing(orb)

    return (0.0, 0.0, 1.35)

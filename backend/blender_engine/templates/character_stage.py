import json
import math
from pathlib import Path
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


VISEME_MAP = {
    "X": (0.0, 0.0, 0.0),
    "A": (0.05, 0.0, 0.0),
    "B": (0.28, 0.15, 0.0),
    "C": (0.55, 0.45, 0.0),
    "D": (0.95, 0.35, 0.0),
    "E": (0.60, 0.0, 0.70),
    "F": (0.30, 0.0, 0.90),
    "G": (0.20, 0.10, 0.0),
    "H": (0.45, 0.20, 0.0),
}


def _add_mouth_with_shapekeys(prefix: str, parent_head, mat_mouth):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, radius=0.092, location=(0.0, -0.43, 1.54))
    mouth = bpy.context.active_object
    mouth.name = f"{prefix}_Mouth"
    bpy.ops.object.shade_smooth()
    mouth.scale = (1.12, 0.28, 0.10)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    mouth.data.materials.append(mat_mouth)
    mouth.parent = parent_head
    mouth.matrix_parent_inverse = parent_head.matrix_world.inverted()

    basis = mouth.shape_key_add(name="Basis")
    basis.interpolation = "KEY_LINEAR"

    sk_open = mouth.shape_key_add(name="MouthOpen")
    for v in sk_open.data:
        v.co.z *= (2.8 if v.co.z < 0 else 1.2)

    sk_wide = mouth.shape_key_add(name="MouthWide")
    for v in sk_wide.data:
        v.co.x *= 1.38

    sk_round = mouth.shape_key_add(name="MouthRound")
    for v in sk_round.data:
        v.co.x *= 0.65
        v.co.z *= 2.0

    return mouth


def build_prop(prop_name: str, visual_style: str, accent: str, total_frames: int, px: float = 1.15) -> None:
    if not prop_name or prop_name == "none":
        return
    is_toon = visual_style == "toon_story"
    py, pz = -0.25, 0.95

    mat_ped = make_styled_material("PropPedestal", "#1E293B", visual_style)
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.45, depth=0.85, location=(px, py, 0.425))
    ped = bpy.context.active_object
    ped.data.materials.append(mat_ped)
    if is_toon:
        add_toon_outline(ped, 0.012)

    if prop_name == "laptop":
        mat_body = make_styled_material("LaptopBody", "#64748B", visual_style, metallic=0.4)
        mat_scr = make_material("LaptopScreen", accent, emission_strength=2.2)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, pz - 0.06))
        base = bpy.context.active_object
        base.scale = (0.55, 0.38, 0.04)
        base.data.materials.append(mat_body)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py + 0.16, pz + 0.14))
        lid = bpy.context.active_object
        lid.scale = (0.55, 0.03, 0.36)
        lid.rotation_euler = (math.radians(-18.0), 0.0, 0.0)
        lid.data.materials.append(mat_scr)
        if is_toon:
            add_toon_outline(base, 0.01)
            add_toon_outline(lid, 0.01)
    elif prop_name == "phone":
        mat_ph = make_styled_material("PhoneCase", "#0F172A", visual_style)
        mat_scr = make_material("PhoneScr", accent, emission_strength=2.5)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, py, pz + 0.12))
        ph = bpy.context.active_object
        ph.scale = (0.28, 0.04, 0.50)
        ph.rotation_euler = (0.0, 0.0, math.radians(-20.0))
        ph.data.materials.append(mat_ph)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px - 0.01, py - 0.025, pz + 0.12))
        sc = bpy.context.active_object
        sc.scale = (0.24, 0.01, 0.44)
        sc.rotation_euler = (0.0, 0.0, math.radians(-20.0))
        sc.data.materials.append(mat_scr)
        ph.keyframe_insert(data_path="location", frame=1)
        ph.location = (px, py, pz + 0.22)
        ph.keyframe_insert(data_path="location", frame=max(2, total_frames // 2))
        ph.location = (px, py, pz + 0.12)
        ph.keyframe_insert(data_path="location", frame=total_frames)
        set_bezier_easing(ph)
    elif prop_name == "trophy":
        mat_gold = make_styled_material("TrophyGold", "#F59E0B", visual_style, roughness=0.2, metallic=0.6)
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.06, radius2=0.22, depth=0.36, location=(px, py, pz + 0.15))
        cup = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        cup.data.materials.append(mat_gold)
        if is_toon:
            add_toon_outline(cup, 0.012)
    elif prop_name == "megaphone":
        mat_meg = make_styled_material("MegaphoneMat", "#EF4444", visual_style)
        bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=0.07, radius2=0.24, depth=0.45, location=(px, py, pz + 0.12))
        cone = bpy.context.active_object
        cone.rotation_euler = (math.radians(75.0), 0.0, math.radians(25.0))
        bpy.ops.object.shade_smooth()
        cone.data.materials.append(mat_meg)
        if is_toon:
            add_toon_outline(cone, 0.012)
    elif prop_name == "coffee_cup":
        mat_cup = make_styled_material("CoffeeCup", "#F8FAFC", visual_style)
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.14, depth=0.26, location=(px, py, pz + 0.05))
        mug = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        mug.data.materials.append(mat_cup)
        if is_toon:
            add_toon_outline(mug, 0.01)


def spawn_character(
    prefix: str,
    x_offset: float,
    yaw_deg: float,
    shirt_hex: str,
    mood: str,
    action: str,
    base_z: float,
    visual_style: str,
    total_frames: int,
    fps: int,
    lipsync_path: str | None = None,
    is_speaking: bool = True,
    hair_hex: str = "#1F1B24",
    head_action: str = "auto",
    torso_posture: str = "auto",
    left_arm_action: str = "auto",
    right_arm_action: str = "auto",
    legs_action: str = "auto",
):
    is_toon = visual_style == "toon_story"
    char_root = bpy.data.objects.new(f"{prefix}_Root", None)
    char_root.location = (0.0, 0.0, base_z)
    bpy.context.scene.collection.objects.link(char_root)

    mat_skin = make_styled_material(f"{prefix}_Skin", "#F5C6A5", visual_style, roughness=0.45)
    mat_shirt = make_styled_material(f"{prefix}_Shirt", shirt_hex, visual_style, roughness=0.42)
    mat_pants = make_styled_material(f"{prefix}_Pants", "#1E293B", visual_style, roughness=0.55)
    mat_shoe = make_styled_material(f"{prefix}_Shoes", "#0F172A", visual_style, roughness=0.3)
    mat_hair = make_styled_material(f"{prefix}_Hair", hair_hex, visual_style, roughness=0.5)
    mat_eye_w = make_material(f"{prefix}_EyeW", "#FFFFFF", roughness=0.1, emission_strength=0.4)
    mat_pupil = make_material(f"{prefix}_Pupil", "#0B1120", roughness=0.05)
    mat_catch = make_material(f"{prefix}_Catch", "#FFFFFF", emission_strength=3.0)
    mat_mouth = make_material(f"{prefix}_Mouth", "#7F1D1D", roughness=0.35)

    for side, lx in (("L", -0.18), ("R", 0.18)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.115, depth=0.62, location=(lx, 0.0, 0.50))
        leg = bpy.context.active_object
        leg.name = f"{prefix}_Leg_{side}"
        bpy.ops.object.shade_smooth()
        leg.data.materials.append(mat_pants)
        if is_toon:
            add_toon_outline(leg, 0.012)
        leg.parent = char_root
        leg.matrix_parent_inverse = char_root.matrix_world.inverted()

        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.13, location=(lx, -0.05, 0.14))
        shoe = bpy.context.active_object
        shoe.name = f"{prefix}_Shoe_{side}"
        shoe.scale = (0.95, 1.35, 0.65)
        bpy.ops.object.shade_smooth()
        shoe.data.materials.append(mat_shoe)
        shoe.parent = char_root
        shoe.matrix_parent_inverse = char_root.matrix_world.inverted()

    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=20, radius=0.38, location=(0.0, 0.0, 1.05))
    torso = bpy.context.active_object
    torso.name = f"{prefix}_Torso"
    bpy.ops.object.shade_smooth()
    torso.scale = (1.05, 0.72, 1.15)
    torso.data.materials.append(mat_shirt)
    if is_toon:
        add_toon_outline(torso, 0.015)
    torso.parent = char_root
    torso.matrix_parent_inverse = char_root.matrix_world.inverted()

    head_pivot = bpy.data.objects.new(f"{prefix}_HeadPivot", None)
    head_pivot.location = (0.0, 0.0, 1.48)
    bpy.context.scene.collection.objects.link(head_pivot)
    head_pivot.parent = torso
    head_pivot.matrix_parent_inverse = torso.matrix_world.inverted()

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=24, radius=0.45, location=(0.0, 0.0, 1.68))
    head = bpy.context.active_object
    head.name = f"{prefix}_Head"
    bpy.ops.object.shade_smooth()
    head.scale = (0.96, 0.94, 1.05)
    head.data.materials.append(mat_skin)
    if is_toon:
        add_toon_outline(head, 0.015)
    head.parent = head_pivot
    head.matrix_parent_inverse = head_pivot.matrix_world.inverted()

    bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=20, radius=0.47, location=(0.0, 0.04, 1.77))
    hair = bpy.context.active_object
    hair.name = f"{prefix}_Hair"
    bpy.ops.object.shade_smooth()
    hair.scale = (0.98, 0.95, 0.88)
    hair.data.materials.append(mat_hair)
    if is_toon:
        add_toon_outline(hair, 0.014)
    hair.parent = head_pivot
    hair.matrix_parent_inverse = head_pivot.matrix_world.inverted()

    bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.05, location=(0.0, -0.44, 1.66))
    nose = bpy.context.active_object
    nose.name = f"{prefix}_Nose"
    bpy.ops.object.shade_smooth()
    nose.data.materials.append(mat_skin)
    nose.parent = head_pivot
    nose.matrix_parent_inverse = head_pivot.matrix_world.inverted()

    eyelids = []
    brows = {}
    for side, ex in (("L", -0.155), ("R", 0.155)):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=18, ring_count=14, radius=0.082, location=(ex, -0.39, 1.73))
        eye = bpy.context.active_object
        eye.name = f"{prefix}_Eye_{side}"
        bpy.ops.object.shade_smooth()
        eye.data.materials.append(mat_eye_w)
        eye.parent = head_pivot
        eye.matrix_parent_inverse = head_pivot.matrix_world.inverted()

        bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.042, location=(ex, -0.455, 1.73))
        pupil = bpy.context.active_object
        pupil.name = f"{prefix}_Pupil_{side}"
        bpy.ops.object.shade_smooth()
        pupil.data.materials.append(mat_pupil)
        pupil.parent = head_pivot
        pupil.matrix_parent_inverse = head_pivot.matrix_world.inverted()

        bpy.ops.mesh.primitive_uv_sphere_add(segments=10, ring_count=8, radius=0.014, location=(ex + 0.016, -0.485, 1.748))
        catch = bpy.context.active_object
        catch.name = f"{prefix}_Catch_{side}"
        catch.data.materials.append(mat_catch)
        catch.parent = head_pivot
        catch.matrix_parent_inverse = head_pivot.matrix_world.inverted()

        bpy.ops.mesh.primitive_cube_add(size=0.17, location=(ex, -0.40, 1.80))
        lid = bpy.context.active_object
        lid.name = f"{prefix}_Lid_{side}"
        lid.scale = (1.0, 0.55, 0.10)
        lid.data.materials.append(mat_skin)
        lid.parent = head_pivot
        lid.matrix_parent_inverse = head_pivot.matrix_world.inverted()
        eyelids.append(lid)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ex, -0.42, 1.86))
        brow = bpy.context.active_object
        brow.name = f"{prefix}_Brow_{side}"
        brow.scale = (0.14, 0.04, 0.03)
        add_bevel(brow, 0.01, 1)
        brow.data.materials.append(mat_hair)
        brow.parent = head_pivot
        brow.matrix_parent_inverse = head_pivot.matrix_world.inverted()
        brows[side] = brow

    for side, brow in brows.items():
        sign = 1.0 if side == "L" else -1.0
        if mood == "shocked":
            brow.location.z = 1.91
            brow.rotation_euler = (0.0, math.radians(-12.0 * sign), 0.0)
        elif mood == "excited":
            brow.location.z = 1.89
            brow.rotation_euler = (0.0, math.radians(-6.0 * sign), 0.0)
        elif mood == "thinking":
            brow.location.z = 1.90 if side == "L" else 1.84
            brow.rotation_euler = (0.0, math.radians(10.0 if side == "R" else -8.0), 0.0)
        else:
            brow.location.z = 1.86
            brow.rotation_euler = (0.0, math.radians(4.0 * sign), 0.0)

    mouth = _add_mouth_with_shapekeys(prefix, head_pivot, mat_mouth)

    arm_pivots = {}
    for side, ax in (("L", -0.42), ("R", 0.42)):
        piv = bpy.data.objects.new(f"{prefix}_ArmPivot_{side}", None)
        piv.location = (ax, 0.0, 1.30)
        bpy.context.scene.collection.objects.link(piv)
        piv.parent = torso
        piv.matrix_parent_inverse = torso.matrix_world.inverted()

        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.11, location=(ax, 0.0, 1.28))
        shoulder = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        shoulder.data.materials.append(mat_shirt)
        shoulder.parent = piv
        shoulder.matrix_parent_inverse = piv.matrix_world.inverted()

        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.10, depth=0.52, location=(ax, 0.0, 1.02))
        arm = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        arm.data.materials.append(mat_shirt)
        if is_toon:
            add_toon_outline(arm, 0.012)
        arm.parent = piv
        arm.matrix_parent_inverse = piv.matrix_world.inverted()

        bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=12, radius=0.105, location=(ax, 0.0, 0.74))
        hand = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        hand.data.materials.append(mat_skin)
        if is_toon:
            add_toon_outline(hand, 0.011)
        hand.parent = piv
        hand.matrix_parent_inverse = piv.matrix_world.inverted()
        arm_pivots[side] = piv

    # Position and orient root after parenting children at origin
    char_root.location = (x_offset, 0.0, base_z)
    char_root.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))

    # Animate lip-sync only when this character is speaking
    if is_speaking:
        cues = []
        if lipsync_path and Path(lipsync_path).exists():
            try:
                cues = json.loads(Path(lipsync_path).read_text(encoding="utf-8")).get("mouthCues", [])
            except Exception:
                cues = []
        sk_blocks = mouth.data.shape_keys.key_blocks
        for cue in cues:
            fr = max(1, min(total_frames, int(round(float(cue.get("start", 0.0)) * fps)) + 1))
            val = str(cue.get("value", "X")).upper()
            w_open, w_wide, w_round = VISEME_MAP.get(val, (0.25, 0.1, 0.0))
            sk_blocks["MouthOpen"].value = w_open
            sk_blocks["MouthWide"].value = w_wide
            sk_blocks["MouthRound"].value = w_round
            sk_blocks["MouthOpen"].keyframe_insert(data_path="value", frame=fr)
            sk_blocks["MouthWide"].keyframe_insert(data_path="value", frame=fr)
            sk_blocks["MouthRound"].keyframe_insert(data_path="value", frame=fr)

    # Eye blinks
    blink_interval = max(24, int(fps * 2.5))
    for bf in range(blink_interval, total_frames - 4, blink_interval):
        for lid in eyelids:
            lid.scale = (1.0, 0.55, 0.10)
            lid.keyframe_insert(data_path="scale", frame=bf - 2)
            lid.scale = (1.0, 0.55, 1.15)
            lid.keyframe_insert(data_path="scale", frame=bf)
            lid.scale = (1.0, 0.55, 0.10)
            lid.keyframe_insert(data_path="scale", frame=bf + 2)

    piv_l = arm_pivots["L"]
    piv_r = arm_pivots["R"]
    beat = max(10, fps // 2)

    def _arm_euler(arm_act: str, side: str, phase: int) -> tuple[float, float, float]:
        s = 1.0 if side == "L" else -1.0
        if arm_act == "wave":
            return (math.radians(-125.0 if phase % 2 == 0 else -100.0), math.radians(18.0 * s), 0.0)
        if arm_act == "point_out":
            return (math.radians(-68.0 if phase % 2 == 0 else -50.0), math.radians(-12.0 * s), 0.0)
        if arm_act == "point_up":
            return (math.radians(-135.0 if phase % 2 == 0 else -115.0), math.radians(12.0 * s), 0.0)
        if arm_act == "on_hip":
            return (math.radians(-18.0), math.radians(-26.0 * s), 0.0)
        if arm_act == "crossed":
            return (math.radians(-42.0), math.radians(32.0 * s), math.radians(24.0 * s))
        if arm_act == "on_head":
            return (math.radians(-145.0), math.radians(22.0 * s), math.radians(15.0 * s))
        if arm_act == "rest_on_table":
            return (math.radians(-52.0), math.radians(8.0 * s), 0.0)
        if arm_act == "hold_prop":
            return (math.radians(-58.0), math.radians(16.0 * s), 0.0)
        return (math.radians(-10.0 if phase % 2 == 0 else -4.0), math.radians(6.0 * s), 0.0)

    # Resolve auto body-part actions
    h_act = head_action if head_action != "auto" else ("shake_no" if mood == "shocked" else ("excited_bob" if mood == "excited" else ("tilt_curious" if mood == "thinking" else "nod_yes")))
    t_act = torso_posture if torso_posture != "auto" else ("lean_forward" if mood == "shocked" else ("bounce" if mood == "excited" else ("slouch" if mood == "thinking" else "upright")))
    l_act = left_arm_action if left_arm_action != "auto" else ("on_head" if mood == "shocked" else ("point_up" if action == "character_celebrate" else "on_hip"))
    r_act = right_arm_action if right_arm_action != "auto" else ("on_head" if mood == "shocked" else ("point_up" if action == "character_celebrate" else "point_out"))
    lg_act = legs_action if legs_action != "auto" else ("jump" if action == "character_celebrate" else "standing")

    for fr in range(1, total_frames + 1, beat):
        phase = (fr // beat) % 4
        if h_act == "shake_no":
            head_pivot.rotation_euler = (0.0, 0.0, math.radians(14.0 if phase % 2 == 0 else -14.0))
        elif h_act == "tilt_curious":
            head_pivot.rotation_euler = (math.radians(4.0), math.radians(12.0), math.radians(6.0))
        elif h_act == "excited_bob":
            head_pivot.rotation_euler = (math.radians(9.0 if phase % 2 == 0 else -7.0), 0.0, math.radians(6.0 if phase == 1 else -6.0))
        elif h_act == "idle_bob":
            head_pivot.rotation_euler = (math.radians(2.0 if phase % 2 == 0 else -2.0), 0.0, 0.0)
        else:  # nod_yes
            head_pivot.rotation_euler = (math.radians(7.0 if phase % 2 == 0 else -4.0), math.radians(3.0 if phase == 1 else 0.0), 0.0)
        head_pivot.keyframe_insert(data_path="rotation_euler", frame=fr)

        if t_act == "lean_forward":
            torso.rotation_euler = (math.radians(12.0), 0.0, 0.0)
        elif t_act == "slouch":
            torso.rotation_euler = (math.radians(-6.0), 0.0, 0.0)
        else:
            torso.rotation_euler = (0.0, 0.0, 0.0)
        torso.keyframe_insert(data_path="rotation_euler", frame=fr)

        if lg_act == "jump" or t_act == "bounce":
            z_off = base_z + (0.14 if phase % 2 == 1 else 0.0)
            char_root.location = (x_offset, 0.0, z_off)
            char_root.keyframe_insert(data_path="location", frame=fr)
        elif lg_act == "walk_cycle":
            z_off = base_z + (0.05 if phase % 2 == 1 else 0.0)
            char_root.location = (x_offset, 0.0, z_off)
            char_root.keyframe_insert(data_path="location", frame=fr)

        if is_speaking:
            piv_l.rotation_euler = _arm_euler(l_act, "L", phase)
            piv_r.rotation_euler = _arm_euler(r_act, "R", phase)
        else:
            piv_l.rotation_euler = _arm_euler("relaxed", "L", phase)
            piv_r.rotation_euler = _arm_euler("relaxed", "R", phase)

        piv_l.keyframe_insert(data_path="rotation_euler", frame=fr)
        piv_r.keyframe_insert(data_path="rotation_euler", frame=fr)

    set_bezier_easing(torso)

    set_bezier_easing(head_pivot)
    set_bezier_easing(char_root)
    set_bezier_easing(piv_l)
    set_bezier_easing(piv_r)
    return char_root


def build_character_stage(
    scene_spec: dict,
    total_frames: int,
    fps: int,
    lipsync_path: str | None = None,
    subsurf_level: int = 1,
) -> tuple[float, float, float]:
    accent = scene_spec.get("accent_color", "#3B82F6")
    shirt_hex = scene_spec.get("character_shirt_color", "#2563EB")
    action = scene_spec.get("action", "character_present")
    mood = scene_spec.get("character_mood", "explaining")
    visual_style = scene_spec.get("visual_style", "toon_story")
    env_name = scene_spec.get("environment", "studio")
    prop_name = scene_spec.get("prop", "none")
    headline = (scene_spec.get("headline") or "3D STUDIO")[:32]
    subtitle = (scene_spec.get("subtitle_text") or "")[:44]

    build_environment(env_name, visual_style=visual_style, accent_color=accent)
    build_prop(prop_name, visual_style=visual_style, accent=accent, total_frames=total_frames)
    import_custom_asset(scene_spec.get("custom_asset_path"), location=(-1.45, -0.2, 0.0), target_height=1.45, visual_style=visual_style)

    base_z = 0.18 if env_name == "studio" else 0.02
    spawn_character(
        prefix="Host",
        x_offset=0.0,
        yaw_deg=0.0,
        shirt_hex=shirt_hex,
        mood=mood,
        action=action,
        base_z=base_z,
        visual_style=visual_style,
        total_frames=total_frames,
        fps=fps,
        lipsync_path=lipsync_path,
        is_speaking=True,
        head_action=scene_spec.get("head_action", "auto"),
        torso_posture=scene_spec.get("torso_posture", "auto"),
        left_arm_action=scene_spec.get("left_arm_action", "auto"),
        right_arm_action=scene_spec.get("right_arm_action", "auto"),
        legs_action=scene_spec.get("legs_action", "auto"),
    )

    mat_text_accent = make_material("CharHeadlineMat", accent, roughness=0.2, emission_strength=2.2)
    mat_text_white = make_material("CharSubMat", "#F8FAFC", roughness=0.2, emission_strength=1.1)
    head_size = min(0.28, 4.0 / max(len(headline), 10))
    create_3d_text("StageHeadline", headline, location=(0.0, 1.3, 2.75), size=head_size, extrude=0.025, material=mat_text_accent)
    if subtitle:
        create_3d_text("StageSubtitle", subtitle, location=(0.0, 1.3, 2.38), size=0.15, extrude=0.015, material=mat_text_white)

    return (0.0, 0.0, 1.35)

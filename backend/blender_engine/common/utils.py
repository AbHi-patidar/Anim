import bpy


def clear_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def hex_to_rgba(hex_color: str, alpha: float = 1.0) -> tuple[float, float, float, float]:
    h = (hex_color or "#3B82F6").strip().lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    if len(h) != 6:
        return (0.23, 0.51, 0.96, alpha)
    r = int(h[0:2], 16) / 255.0
    g = int(h[2:4], 16) / 255.0
    b = int(h[4:6], 16) / 255.0

    def to_lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    return (to_lin(r), to_lin(g), to_lin(b), alpha)


def _darken_rgba(rgba: tuple[float, float, float, float], factor: float = 0.52) -> tuple[float, float, float, float]:
    return (rgba[0] * factor, rgba[1] * factor, rgba[2] * factor, rgba[3])


def _ensure_node_tree(mat):
    if hasattr(mat, "use_nodes") and not mat.use_nodes:
        try:
            mat.use_nodes = True
        except Exception:
            pass
    return mat.node_tree


def make_material(
    name: str,
    color_hex: str,
    roughness: float = 0.35,
    metallic: float = 0.0,
    emission_strength: float = 0.0,
    emission_hex: str | None = None,
):
    mat = bpy.data.materials.new(name=name)
    nt = _ensure_node_tree(mat)
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        rgba = hex_to_rgba(color_hex)
        if "Base Color" in bsdf.inputs:
            bsdf.inputs["Base Color"].default_value = rgba
        if "Roughness" in bsdf.inputs:
            bsdf.inputs["Roughness"].default_value = roughness
        if "Metallic" in bsdf.inputs:
            bsdf.inputs["Metallic"].default_value = metallic
        if emission_strength > 0.0:
            em_rgba = hex_to_rgba(emission_hex or color_hex)
            if "Emission Color" in bsdf.inputs:
                bsdf.inputs["Emission Color"].default_value = em_rgba
            elif "Emission" in bsdf.inputs:
                bsdf.inputs["Emission"].default_value = em_rgba
            if "Emission Strength" in bsdf.inputs:
                bsdf.inputs["Emission Strength"].default_value = emission_strength
    return mat


def make_toon_material(
    name: str,
    color_hex: str,
    shadow_factor: float = 0.52,
    emission_strength: float = 0.0,
):
    if emission_strength > 0.0:
        return make_material(name, color_hex, roughness=0.2, emission_strength=emission_strength)

    mat = bpy.data.materials.new(name=name)
    nt = _ensure_node_tree(mat)
    nt.nodes.clear()

    out = nt.nodes.new("ShaderNodeOutputMaterial")
    diffuse = nt.nodes.new("ShaderNodeBsdfDiffuse")
    s2rgb = nt.nodes.new("ShaderNodeShaderToRGB")
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    em = nt.nodes.new("ShaderNodeEmission")

    lit_col = hex_to_rgba(color_hex)
    shad_col = _darken_rgba(lit_col, shadow_factor)

    ramp.color_ramp.interpolation = "CONSTANT"
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = shad_col
    ramp.color_ramp.elements[1].position = 0.28
    ramp.color_ramp.elements[1].color = lit_col

    em.inputs["Strength"].default_value = 1.0

    nt.links.new(diffuse.outputs["BSDF"], s2rgb.inputs["Shader"])
    nt.links.new(s2rgb.outputs["Color"], ramp.inputs["Fac"])
    nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    return mat


def make_styled_material(
    name: str,
    color_hex: str,
    visual_style: str = "toon_story",
    roughness: float = 0.35,
    metallic: float = 0.0,
    emission_strength: float = 0.0,
):
    if visual_style == "toon_story" and emission_strength == 0.0 and metallic < 0.5:
        return make_toon_material(name, color_hex)
    return make_material(
        name,
        color_hex,
        roughness=roughness,
        metallic=metallic,
        emission_strength=emission_strength,
    )


def get_outline_material():
    existing = bpy.data.materials.get("ToonOutlineBlack")
    if existing:
        return existing
    mat = bpy.data.materials.new(name="ToonOutlineBlack")
    nt = _ensure_node_tree(mat)
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.01, 0.01, 0.015, 1.0)
    em.inputs["Strength"].default_value = 1.0
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    if hasattr(mat, "use_backface_culling"):
        mat.use_backface_culling = True
    return mat


def add_toon_outline(obj, thickness: float = 0.014) -> None:
    if not obj or obj.type != "MESH":
        return
    outline_mat = get_outline_material()
    if outline_mat.name not in [m.name for m in obj.data.materials if m]:
        obj.data.materials.append(outline_mat)
    mat_idx = len(obj.data.materials) - 1
    mod = obj.modifiers.new(name="ToonOutline", type="SOLIDIFY")
    mod.thickness = thickness
    mod.offset = 1.0
    mod.use_flip_normals = True
    mod.material_offset = mat_idx


def add_bevel(obj, width: float = 0.02, segments: int = 2) -> None:
    mod = obj.modifiers.new(name="Bevel", type="BEVEL")
    mod.width = width
    mod.segments = segments


def _load_devanagari_font():
    from pathlib import Path
    cached = bpy.data.fonts.get("Nirmala UI Regular") or bpy.data.fonts.get("Nirmala")
    if cached:
        return cached
    candidates = [
        Path(r"C:\Windows\Fonts\Nirmala.ttc"),
        Path(r"C:\Windows\Fonts\Nirmala.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansDevanagari-Regular.ttf"),
    ]
    for p in candidates:
        if p.exists():
            try:
                return bpy.data.fonts.load(str(p))
            except Exception:
                pass
    return None


def create_3d_text(
    name: str,
    body: str,
    location: tuple[float, float, float],
    rotation_euler: tuple[float, float, float] = (1.5708, 0.0, 0.0),
    size: float = 0.35,
    extrude: float = 0.03,
    material=None,
    align_x: str = "CENTER",
):
    curve = bpy.data.curves.new(name=f"{name}_curve", type="FONT")
    curve.body = body
    curve.size = size
    curve.extrude = extrude
    curve.bevel_depth = min(0.006, extrude * 0.25)
    curve.align_x = align_x
    curve.align_y = "CENTER"
    if any(ord(ch) > 127 for ch in (body or "")):
        font = _load_devanagari_font()
        if font:
            curve.font = font
    obj = bpy.data.objects.new(name=name, object_data=curve)
    obj.location = location
    obj.rotation_euler = rotation_euler
    bpy.context.scene.collection.objects.link(obj)
    if material:
        obj.data.materials.append(material)
    return obj


def set_bezier_easing(obj) -> None:
    if not obj or not obj.animation_data or not obj.animation_data.action:
        return
    action = obj.animation_data.action
    fcurves = getattr(action, "fcurves", None)
    if not fcurves and hasattr(action, "layers"):
        slot = getattr(obj.animation_data, "action_slot", None)
        collected = []
        for layer in action.layers:
            for strip in getattr(layer, "strips", []):
                if hasattr(strip, "channelbag") and slot is not None:
                    cb = strip.channelbag(slot)
                    if cb and hasattr(cb, "fcurves"):
                        collected.extend(cb.fcurves)
                elif hasattr(strip, "channelbags"):
                    for cb in strip.channelbags:
                        if hasattr(cb, "fcurves"):
                            collected.extend(cb.fcurves)
        fcurves = collected
    if not fcurves:
        return
    for fc in fcurves:
        for kp in fc.keyframe_points:
            kp.interpolation = "BEZIER"
            kp.handle_left_type = "AUTO_CLAMPED"
            kp.handle_right_type = "AUTO_CLAMPED"

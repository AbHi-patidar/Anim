from pathlib import Path
import bpy
from mathutils import Vector
from common.utils import add_toon_outline


def import_custom_asset(
    asset_path: str | None,
    location: tuple[float, float, float] = (1.6, -0.1, 0.0),
    target_height: float = 1.4,
    visual_style: str = "toon_story",
):
    if not asset_path:
        return None
    path = Path(asset_path)
    if not path.exists():
        return None

    before = set(bpy.data.objects)
    ext = path.suffix.lower()

    try:
        if ext in (".glb", ".gltf"):
            bpy.ops.import_scene.gltf(filepath=str(path))
        elif ext == ".fbx":
            bpy.ops.import_scene.fbx(filepath=str(path))
        elif ext == ".obj":
            if hasattr(bpy.ops.wm, "obj_import"):
                bpy.ops.wm.obj_import(filepath=str(path))
            else:
                bpy.ops.import_scene.obj(filepath=str(path))
        elif ext == ".blend":
            with bpy.data.libraries.load(str(path), link=False) as (data_from, data_to):
                data_to.objects = list(data_from.objects)
            for obj in data_to.objects:
                if obj is not None:
                    bpy.context.scene.collection.objects.link(obj)
        else:
            return None
    except Exception:
        return None

    imported = [obj for obj in bpy.data.objects if obj not in before]
    if not imported:
        return None

    root = bpy.data.objects.new(f"CustomAsset_{path.stem}", None)
    bpy.context.scene.collection.objects.link(root)

    # Compute combined world bounding box
    min_v = Vector((1e9, 1e9, 1e9))
    max_v = Vector((-1e9, -1e9, -1e9))
    has_mesh = False
    for obj in imported:
        if obj.parent is None:
            obj.parent = root
        if obj.type == "MESH":
            has_mesh = True
            for corner in obj.bound_box:
                wc = obj.matrix_world @ Vector(corner)
                min_v.x = min(min_v.x, wc.x)
                min_v.y = min(min_v.y, wc.y)
                min_v.z = min(min_v.z, wc.z)
                max_v.x = max(max_v.x, wc.x)
                max_v.y = max(max_v.y, wc.y)
                max_v.z = max(max_v.z, wc.z)
            if visual_style == "toon_story":
                add_toon_outline(obj, 0.012)

    if has_mesh:
        cur_h = max(0.05, max_v.z - min_v.z)
        scale_f = target_height / cur_h
        root.scale = (scale_f, scale_f, scale_f)
        cx = (min_v.x + max_v.x) * 0.5 * scale_f
        cy = (min_v.y + max_v.y) * 0.5 * scale_f
        mz = min_v.z * scale_f
        root.location = (location[0] - cx, location[1] - cy, location[2] - mz)
    else:
        root.location = location

    return root

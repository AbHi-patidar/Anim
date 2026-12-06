import math
import bpy
from common.utils import set_bezier_easing


def setup_camera(
    angle: str,
    total_frames: int,
    is_vertical: bool,
    target_loc: tuple[float, float, float] = (0.0, 0.0, 1.15),
):
    scene = bpy.context.scene
    cam_data = bpy.data.cameras.new("MainCamera")
    cam_data.lens = 42.0 if not is_vertical else 38.0
    cam_data.dof.use_dof = False

    cam_obj = bpy.data.objects.new("MainCamera", cam_data)
    scene.collection.objects.link(cam_obj)
    scene.camera = cam_obj

    target = bpy.data.objects.new("CamTarget", None)
    target.location = target_loc
    scene.collection.objects.link(target)

    track = cam_obj.constraints.new(type="TRACK_TO")
    track.target = target
    track.track_axis = "TRACK_NEGATIVE_Z"
    track.up_axis = "UP_Y"

    # Pull back slightly in 9:16 portrait so full 3D charts/character fit comfortably
    dist_mult = 1.42 if is_vertical else 1.0
    f1 = 1
    f_mid = max(2, total_frames // 2)
    f_end = max(3, total_frames)

    if angle == "pan":
        p1 = (-2.4 * dist_mult, -7.2 * dist_mult, 2.05)
        p2 = (2.4 * dist_mult, -7.2 * dist_mult, 2.05)
        cam_obj.location = p1
        cam_obj.keyframe_insert(data_path="location", frame=f1)
        cam_obj.location = p2
        cam_obj.keyframe_insert(data_path="location", frame=f_end)

    elif angle == "zoom":
        p1 = (0.5 * dist_mult, -8.2 * dist_mult, 2.25)
        p2 = (0.15 * dist_mult, -5.6 * dist_mult, 1.75)
        cam_obj.location = p1
        cam_obj.keyframe_insert(data_path="location", frame=f1)
        cam_obj.location = p2
        cam_obj.keyframe_insert(data_path="location", frame=f_end)

    elif angle == "close_up":
        p1 = (-0.7 * dist_mult, -4.8 * dist_mult, 1.65)
        p2 = (0.7 * dist_mult, -4.5 * dist_mult, 1.70)
        cam_obj.location = p1
        cam_obj.keyframe_insert(data_path="location", frame=f1)
        cam_obj.location = p2
        cam_obj.keyframe_insert(data_path="location", frame=f_end)

    else:  # orbit
        radius = 7.4 * dist_mult
        angles_deg = [-26.0, 0.0, 26.0]
        frames = [f1, f_mid, f_end]
        for deg, fr in zip(angles_deg, frames):
            rad = math.radians(deg)
            x = math.sin(rad) * radius
            y = -math.cos(rad) * radius
            z = 2.15 + (0.2 if fr == f_mid else 0.0)
            cam_obj.location = (x, y, z)
            cam_obj.keyframe_insert(data_path="location", frame=fr)

    set_bezier_easing(cam_obj)
    return cam_obj, target

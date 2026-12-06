import math
import bpy
from common.utils import hex_to_rgba


def _add_area_light(name: str, location: tuple[float, float, float], target: tuple[float, float, float], energy: float, color_hex: str, size: float = 3.0):
    light_data = bpy.data.lights.new(name=name, type="AREA")
    light_data.energy = energy
    light_data.color = hex_to_rgba(color_hex)[:3]
    light_data.size = size

    light_obj = bpy.data.objects.new(name=name, object_data=light_data)
    light_obj.location = location
    bpy.context.scene.collection.objects.link(light_obj)

    # Point at target
    empty = bpy.data.objects.new(name=f"{name}_tgt", object_data=None)
    empty.location = target
    bpy.context.scene.collection.objects.link(empty)
    c = light_obj.constraints.new(type="TRACK_TO")
    c.target = empty
    c.track_axis = "TRACK_NEGATIVE_Z"
    c.up_axis = "UP_Y"
    return light_obj


def setup_lighting(preset: str, bg_color: str = "#0F172A", accent_color: str = "#3B82F6") -> None:
    scene = bpy.context.scene
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg_node = world.node_tree.nodes.get("Background")

    target = (0.0, 0.0, 1.1)

    if preset == "neon_dark":
        if bg_node:
            bg_node.inputs["Color"].default_value = hex_to_rgba("#060913")
            bg_node.inputs["Strength"].default_value = 0.25
        _add_area_light("KeyLight", (4.5, -5.0, 4.5), target, 260.0, "#E0F2FE", 2.8)
        _add_area_light("FillLight", (-5.0, -3.5, 2.8), target, 140.0, accent_color, 3.5)
        _add_area_light("RimLight", (0.5, 4.8, 3.8), target, 320.0, "#A855F7", 2.2)
    elif preset == "warm_key":
        if bg_node:
            bg_node.inputs["Color"].default_value = hex_to_rgba("#161014")
            bg_node.inputs["Strength"].default_value = 0.35
        _add_area_light("KeyLight", (4.2, -4.8, 4.4), target, 300.0, "#FFE4B5", 3.2)
        _add_area_light("FillLight", (-4.8, -3.0, 2.5), target, 110.0, "#93C5FD", 4.0)
        _add_area_light("RimLight", (-1.5, 4.6, 3.6), target, 240.0, "#FB923C", 2.4)
    elif preset == "clean_daylight":
        if bg_node:
            bg_node.inputs["Color"].default_value = hex_to_rgba("#DCE7F5")
            bg_node.inputs["Strength"].default_value = 0.9
        _add_area_light("KeyLight", (5.0, -5.0, 6.0), target, 380.0, "#FFFFFF", 4.5)
        _add_area_light("FillLight", (-5.0, -4.0, 3.5), target, 180.0, "#E0F2FE", 5.0)
        _add_area_light("RimLight", (0.0, 5.0, 4.0), target, 200.0, "#FFFFFF", 3.0)
    else:  # studio
        if bg_node:
            bg_node.inputs["Color"].default_value = hex_to_rgba(bg_color)
            bg_node.inputs["Strength"].default_value = 0.4
        _add_area_light("KeyLight", (4.8, -4.8, 4.8), target, 310.0, "#FFFFFF", 3.2)
        _add_area_light("FillLight", (-4.8, -3.5, 2.8), target, 145.0, "#BFDBFE", 4.2)
        _add_area_light("RimLight", (0.0, 4.8, 3.8), target, 260.0, accent_color, 2.5)

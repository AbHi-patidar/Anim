import math
import bpy
from common.utils import add_bevel, add_toon_outline, make_material, make_styled_material


def build_environment(env_name: str, visual_style: str = "toon_story", accent_color: str = "#3B82F6") -> None:
    is_toon = visual_style == "toon_story"

    if env_name == "cozy_room":
        mat_floor = make_styled_material("RoomFloor", "#784F33", visual_style, roughness=0.45)
        mat_wall = make_styled_material("RoomWall", "#243047", visual_style, roughness=0.6)
        mat_win = make_material("RoomWindow", "#93C5FD", emission_strength=2.2)
        mat_desk = make_styled_material("RoomDesk", "#475569", visual_style, roughness=0.35)

        bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, 0.0))
        bpy.context.active_object.data.materials.append(mat_floor)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.6, 2.5))
        wall = bpy.context.active_object
        wall.scale = (14.0, 0.25, 6.0)
        wall.data.materials.append(mat_wall)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-2.4, 3.42, 2.2))
        win = bpy.context.active_object
        win.scale = (2.1, 0.1, 1.5)
        win.data.materials.append(mat_win)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(2.6, 2.8, 1.0))
        shelf = bpy.context.active_object
        shelf.scale = (1.5, 0.7, 2.0)
        add_bevel(shelf, 0.03, 2)
        shelf.data.materials.append(mat_desk)
        if is_toon:
            add_toon_outline(shelf, 0.015)

    elif env_name == "city_street":
        mat_road = make_styled_material("StreetRoad", "#1E293B", visual_style, roughness=0.5)
        mat_walk = make_styled_material("Sidewalk", "#475569", visual_style, roughness=0.55)
        mat_lamp = make_material("LampGlow", "#FDE047", emission_strength=3.5)

        bpy.ops.mesh.primitive_plane_add(size=28.0, location=(0.0, 0.0, 0.0))
        bpy.context.active_object.data.materials.append(mat_road)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 1.2, 0.07))
        walk = bpy.context.active_object
        walk.scale = (18.0, 3.6, 0.14)
        walk.data.materials.append(mat_walk)

        b_colors = ["#334155", "#3B4A6B", "#2D3B55", "#3F4E6C"]
        b_positions = [(-4.2, 4.4, 2.3, 1.8, 4.6), (-1.8, 4.8, 3.0, 1.6, 6.0), (1.9, 4.6, 2.7, 1.7, 5.4), (4.3, 4.3, 2.1, 1.8, 4.2)]
        for i, (bx, by, bz, bw, bh) in enumerate(b_positions):
            mat_b = make_styled_material(f"Bldg_{i}", b_colors[i % len(b_colors)], visual_style)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by, bz))
            b = bpy.context.active_object
            b.scale = (bw, 1.6, bh)
            add_bevel(b, 0.03, 1)
            b.data.materials.append(mat_b)
            if is_toon:
                add_toon_outline(b, 0.018)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by - 0.82, bz + 0.3))
            w = bpy.context.active_object
            w.scale = (bw * 0.55, 0.05, bh * 0.45)
            w.data.materials.append(mat_lamp)

        mat_pole = make_styled_material("LampPole", "#0F172A", visual_style)
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.06, depth=3.2, location=(-2.3, 2.2, 1.6))
        bpy.context.active_object.data.materials.append(mat_pole)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.18, location=(-2.3, 2.2, 3.25))
        bpy.context.active_object.data.materials.append(mat_lamp)

    elif env_name == "nature_park":
        mat_grass = make_styled_material("ParkGrass", "#2E7D32", visual_style, roughness=0.6)
        mat_hill = make_styled_material("ParkHill", "#388E3C", visual_style, roughness=0.6)
        mat_trunk = make_styled_material("TreeTrunk", "#6D4C41", visual_style, roughness=0.65)
        mat_leaf = make_styled_material("TreeLeaf", "#43A047", visual_style, roughness=0.5)
        mat_cloud = make_styled_material("CloudMat", "#F8FAFC", visual_style, roughness=0.4)

        bpy.ops.mesh.primitive_plane_add(size=30.0, location=(0.0, 0.0, 0.0))
        bpy.context.active_object.data.materials.append(mat_grass)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=4.5, location=(0.0, 5.2, -2.5))
        hill = bpy.context.active_object
        hill.scale = (2.2, 1.0, 0.8)
        bpy.ops.object.shade_smooth()
        hill.data.materials.append(mat_hill)

        for tx, ty, ts in [(-3.0, 2.8, 1.0), (3.1, 3.0, 1.15), (-1.6, 4.2, 0.85)]:
            bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.14 * ts, depth=1.3 * ts, location=(tx, ty, 0.65 * ts))
            tr = bpy.context.active_object
            tr.data.materials.append(mat_trunk)
            if is_toon:
                add_toon_outline(tr, 0.012)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.72 * ts, location=(tx, ty, 1.65 * ts))
            lf = bpy.context.active_object
            bpy.ops.object.shade_smooth()
            lf.data.materials.append(mat_leaf)
            if is_toon:
                add_toon_outline(lf, 0.016)

        for cx, cy, cz in [(-2.6, 5.2, 3.5), (2.4, 5.5, 3.7)]:
            bpy.ops.mesh.primitive_uv_sphere_add(segments=14, ring_count=10, radius=0.55, location=(cx, cy, cz))
            cl = bpy.context.active_object
            cl.scale = (1.8, 0.7, 0.75)
            bpy.ops.object.shade_smooth()
            cl.data.materials.append(mat_cloud)

    elif env_name == "classroom":
        mat_floor = make_styled_material("ClassFloor", "#B48A60", visual_style)
        mat_wall = make_styled_material("ClassWall", "#E2E8F0", visual_style)
        mat_board = make_styled_material("ChalkBoard", "#14532D", visual_style)
        mat_frame = make_styled_material("BoardFrame", "#78350F", visual_style)
        bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, 0.0))
        bpy.context.active_object.data.materials.append(mat_floor)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.6, 2.5))
        w = bpy.context.active_object
        w.scale = (14.0, 0.25, 6.0)
        w.data.materials.append(mat_wall)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.4, 2.1))
        fr = bpy.context.active_object
        fr.scale = (4.6, 0.12, 2.1)
        fr.data.materials.append(mat_frame)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.33, 2.1))
        bd = bpy.context.active_object
        bd.scale = (4.3, 0.05, 1.85)
        bd.data.materials.append(mat_board)
        for dx in (-2.2, 2.2):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(dx, 1.8, 0.55))
            desk = bpy.context.active_object
            desk.scale = (1.2, 0.7, 0.85)
            desk.data.materials.append(mat_frame)
            if is_toon:
                add_toon_outline(desk, 0.012)

    elif env_name == "kitchen":
        mat_floor = make_styled_material("KitchenFloor", "#CBD5E1", visual_style)
        mat_wall = make_styled_material("KitchenWall", "#334155", visual_style)
        mat_cab = make_styled_material("KitchenCab", "#F59E0B", visual_style)
        mat_top = make_styled_material("CounterTop", "#F8FAFC", visual_style)
        bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, 0.0))
        bpy.context.active_object.data.materials.append(mat_floor)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.6, 2.5))
        w = bpy.context.active_object
        w.scale = (14.0, 0.25, 6.0)
        w.data.materials.append(mat_wall)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 2.7, 0.55))
        cab = bpy.context.active_object
        cab.scale = (6.4, 0.9, 1.1)
        cab.data.materials.append(mat_cab)
        if is_toon:
            add_toon_outline(cab, 0.014)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 2.7, 1.13))
        top = bpy.context.active_object
        top.scale = (6.6, 1.0, 0.08)
        top.data.materials.append(mat_top)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-1.8, 3.1, 2.6))
        ucab = bpy.context.active_object
        ucab.scale = (2.4, 0.6, 1.0)
        ucab.data.materials.append(mat_cab)

    elif env_name == "cafe":
        mat_floor = make_styled_material("CafeFloor", "#451A03", visual_style)
        mat_wall = make_styled_material("CafeWall", "#292524", visual_style)
        mat_wood = make_styled_material("CafeWood", "#92400E", visual_style)
        mat_glow = make_material("CafeGlow", "#FDBA74", emission_strength=3.0)
        bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, 0.0))
        bpy.context.active_object.data.materials.append(mat_floor)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.6, 2.5))
        w = bpy.context.active_object
        w.scale = (14.0, 0.25, 6.0)
        w.data.materials.append(mat_wall)
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.65, depth=0.08, location=(0.0, 1.5, 0.85))
        tbl = bpy.context.active_object
        tbl.data.materials.append(mat_wood)
        if is_toon:
            add_toon_outline(tbl, 0.012)
        for lx in (-2.0, 0.0, 2.0):
            bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=0.22, location=(lx, 2.4, 3.1))
            bpy.context.active_object.data.materials.append(mat_glow)

    elif env_name == "office":
        mat_floor = make_styled_material("OfficeFloor", "#1E293B", visual_style)
        mat_wall = make_styled_material("OfficeWall", "#0F172A", visual_style)
        mat_desk = make_styled_material("OfficeDesk", "#CBD5E1", visual_style)
        mat_scr = make_material("MonitorGlow", accent_color, emission_strength=2.5)
        bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, 0.0))
        bpy.context.active_object.data.materials.append(mat_floor)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.6, 2.5))
        w = bpy.context.active_object
        w.scale = (14.0, 0.25, 6.0)
        w.data.materials.append(mat_wall)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 2.0, 0.75))
        d = bpy.context.active_object
        d.scale = (3.4, 0.9, 0.08)
        d.data.materials.append(mat_desk)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 2.15, 1.25))
        m = bpy.context.active_object
        m.scale = (1.3, 0.05, 0.72)
        m.data.materials.append(mat_scr)

    elif env_name == "space":
        mat_floor = make_material("SpaceGrid", "#090D16", roughness=0.2, metallic=0.5)
        mat_planet = make_styled_material("Planet", accent_color, visual_style)
        mat_ring = make_material("PlanetRing", "#A855F7", emission_strength=2.2)
        mat_star = make_material("StarGlow", "#F8FAFC", emission_strength=4.0)
        bpy.ops.mesh.primitive_plane_add(size=30.0, location=(0.0, 0.0, 0.0))
        bpy.context.active_object.data.materials.append(mat_floor)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=1.6, location=(3.0, 6.0, 3.0))
        pl = bpy.context.active_object
        bpy.ops.object.shade_smooth()
        pl.data.materials.append(mat_planet)
        bpy.ops.mesh.primitive_torus_add(major_radius=2.5, minor_radius=0.06, location=(3.0, 6.0, 3.0))
        rg = bpy.context.active_object
        rg.rotation_euler = (math.radians(72.0), math.radians(20.0), 0.0)
        rg.data.materials.append(mat_ring)
        for sx, sy, sz in [(-4.0, 6.5, 4.2), (-2.2, 7.2, 2.8), (0.5, 7.5, 4.5), (-3.5, 5.8, 2.1), (4.4, 6.2, 1.8)]:
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1, radius=0.07, location=(sx, sy, sz))
            bpy.context.active_object.data.materials.append(mat_star)

    elif env_name == "stage_podcast":
        mat_floor = make_styled_material("PodFloor", "#111827", visual_style)
        mat_wall = make_styled_material("PodWall", "#1F2937", visual_style)
        mat_desk = make_styled_material("PodDesk", "#374151", visual_style)
        mat_neon = make_material("PodNeon", accent_color, emission_strength=3.5)
        bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, 0.0))
        bpy.context.active_object.data.materials.append(mat_floor)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.4, 2.5))
        w = bpy.context.active_object
        w.scale = (14.0, 0.25, 6.0)
        w.data.materials.append(mat_wall)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 3.22, 2.1))
        n = bpy.context.active_object
        n.scale = (5.5, 0.05, 0.10)
        n.data.materials.append(mat_neon)
        bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.8, depth=0.82, location=(0.0, -0.5, 0.41))
        d = bpy.context.active_object
        d.scale = (1.3, 0.55, 1.0)
        d.data.materials.append(mat_desk)
        if is_toon:
            add_toon_outline(d, 0.012)

    else:  # studio
        mat_floor = make_material("StageFloor", "#0B1120", roughness=0.25, metallic=0.1)
        bpy.ops.mesh.primitive_plane_add(size=24.0, location=(0.0, 0.0, 0.0))
        bpy.context.active_object.data.materials.append(mat_floor)

        mat_podium = make_styled_material("StagePodium", "#1E293B", visual_style, roughness=0.35, metallic=0.2)
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=2.3, depth=0.18, location=(0.0, 0.0, 0.09))
        podium = bpy.context.active_object
        add_bevel(podium, 0.02, 2)
        podium.data.materials.append(mat_podium)

        mat_ring = make_material("StageRing", accent_color, roughness=0.2, emission_strength=3.5)
        bpy.ops.mesh.primitive_torus_add(
            major_radius=2.32,
            minor_radius=0.03,
            major_segments=64,
            minor_segments=12,
            location=(0.0, 0.0, 0.18),
        )
        bpy.context.active_object.data.materials.append(mat_ring)

        mat_pillar = make_styled_material("BackdropPillar", "#172033", visual_style, roughness=0.35, metallic=0.35)
        for px in (-2.5, 2.5):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, 2.3, 1.8))
            pil = bpy.context.active_object
            pil.scale = (0.35, 0.35, 3.6)
            add_bevel(pil, 0.03, 2)
            pil.data.materials.append(mat_pillar)

            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(px, 2.08, 1.8))
            strip = bpy.context.active_object
            strip.scale = (0.06, 0.04, 3.2)
            strip.data.materials.append(mat_ring)

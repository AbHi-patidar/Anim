import bpy


def _available_engines() -> list[str]:
    prop = bpy.types.RenderSettings.bl_rna.properties.get("engine")
    if not prop:
        return ["BLENDER_EEVEE", "CYCLES"]
    return [item.identifier for item in prop.enum_items]


def configure_render(render_cfg: dict, out_dir: str) -> None:
    scene = bpy.context.scene
    req_engine = str(render_cfg.get("engine", "EEVEE")).upper()

    if req_engine == "CYCLES":
        try:
            bpy.ops.preferences.addon_enable(module="cycles")
        except Exception:
            pass
        try:
            scene.render.engine = "CYCLES"
        except Exception:
            req_engine = "EEVEE"

    if req_engine == "CYCLES" and scene.render.engine == "CYCLES":
        scene.cycles.samples = int(render_cfg.get("samples", 32))
        if hasattr(scene.cycles, "use_denoising"):
            scene.cycles.use_denoising = True

        use_gpu = bool(render_cfg.get("use_gpu", False))
        compute_dev = str(render_cfg.get("compute_device", "CPU")).upper()
        scene.cycles.device = "CPU"
        if use_gpu and compute_dev in ("OPTIX", "CUDA", "HIP"):
            try:
                prefs = bpy.context.preferences.addons["cycles"].preferences
                prefs.compute_device_type = compute_dev
                prefs.get_devices()
                enabled_any = False
                for dev in prefs.devices:
                    if dev.type != "CPU":
                        dev.use = True
                        enabled_any = True
                if enabled_any:
                    scene.cycles.device = "GPU"
            except Exception:
                scene.cycles.device = "CPU"
    else:
        avail = _available_engines()
        if "BLENDER_EEVEE_NEXT" in avail:
            scene.render.engine = "BLENDER_EEVEE_NEXT"
        elif "BLENDER_EEVEE" in avail:
            scene.render.engine = "BLENDER_EEVEE"
        else:
            scene.render.engine = avail[0]

        samples = int(render_cfg.get("samples", 16))
        if hasattr(scene.eevee, "taa_render_samples"):
            scene.eevee.taa_render_samples = samples
        if hasattr(scene.eevee, "samples"):
            scene.eevee.samples = samples
        if hasattr(scene.eevee, "use_gtao"):
            scene.eevee.use_gtao = True
        if hasattr(scene.eevee, "use_bloom"):
            scene.eevee.use_bloom = True
            scene.eevee.bloom_intensity = 0.08
        if hasattr(scene.eevee, "shadow_pool_size"):
            pass

    scene.render.resolution_x = int(render_cfg.get("width", 1920))
    scene.render.resolution_y = int(render_cfg.get("height", 1080))
    scene.render.resolution_percentage = int(render_cfg.get("scale", 100))
    scene.render.fps = int(render_cfg.get("fps", 24))
    scene.frame_start = 1
    scene.frame_end = max(12, int(render_cfg.get("frames", 72)))

    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.filepath = out_dir.rstrip("/\\") + "/frame_####"

    # Color management
    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        try:
            scene.view_settings.view_transform = "Filmic"
        except Exception:
            pass

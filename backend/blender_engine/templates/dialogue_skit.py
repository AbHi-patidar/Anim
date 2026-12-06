from common.asset_loader import import_custom_asset
from common.environments import build_environment
from common.utils import create_3d_text, make_material
from templates.character_stage import build_prop, spawn_character


def build_dialogue_skit(
    scene_spec: dict,
    total_frames: int,
    fps: int,
    lipsync_path: str | None = None,
    subsurf_level: int = 1,
) -> tuple[float, float, float]:
    accent = scene_spec.get("accent_color", "#3B82F6")
    visual_style = scene_spec.get("visual_style", "toon_story")
    env_name = scene_spec.get("environment", "cafe")
    prop_name = scene_spec.get("prop", "none")
    speaker_turn = scene_spec.get("speaker_turn", "A")
    headline = (scene_spec.get("headline") or "DIALOGUE")[:32]
    subtitle = (scene_spec.get("subtitle_text") or "")[:44]

    build_environment(env_name, visual_style=visual_style, accent_color=accent)
    build_prop(prop_name, visual_style=visual_style, accent=accent, total_frames=total_frames, px=0.0)
    import_custom_asset(scene_spec.get("custom_asset_path"), location=(0.0, 0.8, 0.0), target_height=1.35, visual_style=visual_style)

    base_z = 0.18 if env_name == "studio" else 0.02

    # Speaker A (Left, turned slightly right toward Speaker B)
    spawn_character(
        prefix="SpeakerA",
        x_offset=-1.05,
        yaw_deg=24.0,
        shirt_hex=scene_spec.get("character_shirt_color", "#2563EB"),
        mood=scene_spec.get("character_mood", "explaining"),
        action=scene_spec.get("action", "character_present"),
        base_z=base_z,
        visual_style=visual_style,
        total_frames=total_frames,
        fps=fps,
        lipsync_path=lipsync_path,
        is_speaking=(speaker_turn in ("A", "both")),
        hair_hex="#1F1B24",
    )

    # Speaker B (Right, turned slightly left toward Speaker A)
    spawn_character(
        prefix="SpeakerB",
        x_offset=1.05,
        yaw_deg=-24.0,
        shirt_hex=scene_spec.get("partner_shirt_color", "#EC4899"),
        mood=scene_spec.get("partner_mood", "neutral"),
        action=scene_spec.get("action", "character_talk"),
        base_z=base_z,
        visual_style=visual_style,
        total_frames=total_frames,
        fps=fps,
        lipsync_path=lipsync_path,
        is_speaking=(speaker_turn in ("B", "both")),
        hair_hex="#5C3A21",
    )

    mat_text_accent = make_material("DlgHeadlineMat", accent, roughness=0.2, emission_strength=2.2)
    mat_text_white = make_material("DlgSubMat", "#F8FAFC", roughness=0.2, emission_strength=1.1)
    head_size = min(0.28, 4.0 / max(len(headline), 10))
    create_3d_text("StageHeadline", headline, location=(0.0, 1.2, 2.75), size=head_size, extrude=0.025, material=mat_text_accent)
    if subtitle:
        create_3d_text("StageSubtitle", subtitle, location=(0.0, 1.2, 2.38), size=0.145, extrude=0.015, material=mat_text_white)

    return (0.0, 0.0, 1.35)

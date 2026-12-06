from __future__ import annotations

import json
import re
import uuid
from typing import Optional

import httpx

from app.models.project import (
    AnimationAction,
    CameraAngle,
    CaptionSegment,
    ChartBarItem,
    ComparisonSide,
    EnvironmentType,
    LightingPreset,
    Project,
    PropType,
    RenderConfig,
    SceneSpec,
    TemplateType,
    TimelineNode,
    VisualStyle,
)
from app.services.assets_service import match_asset_by_text

CHART_KEYWORDS = {
    "percent", "growth", "revenue", "sales", "users", "views", "subscribers",
    "profit", "cost", "chart", "data", "metric", "metrics", "rate", "score",
    "market", "million", "billion", "thousand", "q1", "q2", "q3", "q4",
    "2024", "2025", "2026", "double", "triple", "2x", "3x",
    # Hindi & Hinglish
    "कमाई", "बढ़ोतरी", "ग्रोथ", "लाख", "करोड़", "प्रतिशत", "डेटा", "kamai", "badhotari", "paisa", "views",
}

COMPARE_KEYWORDS = {"vs", "versus", "compare", "difference", "better", "बनाम", "तुलना", "फर्क", "banam"}
TIMELINE_KEYWORDS = {"timeline", "roadmap", "history", "step", "phase", "journey", "पहले", "फिर", "कदम", "इतिहास", "pehle", "phir"}
DIALOGUE_KEYWORDS = {"said", "asked", "replied", "friend", "guest", "host", "बोला", "कहा", "पूछा", "दोस्त", "bola", "kaha", "pucha", "dost"}

CELEBRATE_KEYWORDS = {"win", "won", "launch", "milestone", "record", "amazing", "boom", "success", "unlocked", "hit", "trophy", "जीत", "जीता", "कमाल", "jeet"}
SHOCKED_KEYWORDS = {"wait", "what", "shocking", "crazy", "never", "unbelievable", "omg", "suddenly", "mistake", "oops", "अरे", "क्या", "हैरान", "चौंक", "kya", "arey"}
THINKING_KEYWORDS = {"why", "how", "wonder", "think", "question", "imagine", "secret", "maybe", "क्यों", "कैसे", "सोच", "kyun", "kaise", "socho"}

DARK_TECH_KEYWORDS = {"ai", "tech", "future", "code", "cyber", "system", "gpu", "3d", "neon", "algorithm", "space", "अंतरिक्ष", "टेक"}
WARM_KEYWORDS = {"story", "team", "people", "creator", "welcome", "you", "human", "community", "food", "home", "friend", "कहानी", "दोस्त", "खाना", "kahani"}

STREET_KEYWORDS = {"street", "city", "market", "stall", "food", "chaat", "traffic", "road", "outside", "bus", "signal", "auto", "gaadi", "car", "baarish", "barish", "rain", "ghar", "गली", "बाजार", "सड़क", "खाना", "gali", "bazaar", "sadak"}
ROOM_KEYWORDS = {"room", "home", "bedroom", "morning", "sleep", "घर", "कमरा", "सुबह", "kamra"}
NATURE_KEYWORDS = {"wild", "forest", "nature", "park", "tree", "jungle", "elephant", "trunk", "animal", "sun", "river", "जंगल", "पेड़", "हाथी", "प्रकृति", "nadi", "jangal", "ped"}
MOUNTAIN_KEYWORDS = {"mountain", "mountains", "hill", "hills", "peak", "alps", "ridge", "पहाड़", "पर्वत"}
CLASSROOM_KEYWORDS = {"school", "class", "classroom", "teacher", "exam", "study", "स्कूल", "कक्षा", "पढ़ाई", "टीचर", "padhai"}
KITCHEN_KEYWORDS = {"kitchen", "cook", "cooking", "recipe", "breakfast", "dinner", "रसोई", "बनाना", "rasoi"}
CAFE_KEYWORDS = {"cafe", "coffee", "restaurant", "latte", "waiter", "chai", "tea", "dukaan", "दुकान", "चाय", "कैफे", "कॉफी", "रेस्टोरेंट"}
OFFICE_KEYWORDS = {"office", "meeting", "boss", "work", "job", "desk", "startup", "company", "manager", "ऑफिस", "काम", "मीटिंग", "नौकरी"}
SPACE_KEYWORDS = {"space", "planet", "moon", "mars", "rocket", "galaxy", "astronaut", "universe", "अंतरिक्ष", "चांद", "मंगल", "रॉकेट"}
PODCAST_KEYWORDS = {"podcast", "mic", "interview", "episode", "show", "पॉडकास्ट", "इंटरव्यू"}

RAIN_KEYWORDS = {"rain", "raining", "storm", "baarish", "barish", "monsoon", "umbrella", "बारिश", "बरसात"}
SAD_TEARY_KEYWORDS = {"aankhein", "bhar", "tear", "tears", "cry", "crying", "sad", "sorry", "ignore", "kam", "pain", "hurt", "alone", "रो", "आंसू", "दुख"}
WARM_SMILES_KEYWORDS = {"muskuraye", "muskura", "smile", "smiled", "karma", "madad", "help", "kind", "dil", "beta", "pyaar", "hug", "मदद", "मुस्कुरा"}
ELDER_KEYWORDS = {"uncle", "buzurg", "grandpa", "grandfather", "dadaji", "baba", "chacha", "अंकल", "बुजुर्ग"}
SHOPKEEPER_KEYWORDS = {"dukaan", "chaiwala", "shopkeeper", "moongphali", "auto", "rickshaw", "wale", "दुकान"}

CAMERA_ROTATION: list[CameraAngle] = ["orbit", "zoom", "pan", "close_up"]


def _parse_time_str(ts: str) -> float:
    ts = ts.strip().replace(",", ".")
    parts = ts.split(":")
    if len(parts) == 3:
        return int(parts[0]) * 3600 + int(parts[1]) * 60 + float(parts[2])
    if len(parts) == 2:
        return int(parts[0]) * 60 + float(parts[1])
    return float(parts[0])


def _split_sentences(text: str) -> list[str]:
    # Supports Latin (. ! ?) AND Devanagari danda (। |)
    parts = re.split(r"(?<=[.!?।|])\s+|\r?\n+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _extract_headline(text: str) -> str:
    clean = re.sub(r"[^\w\s%$+\-\u0900-\u097F]", "", text).strip()
    words = clean.split()
    if not words:
        return "Scene Highlight"
    return " ".join(words[:5])


def _extract_chart_bars(text: str) -> list[ChartBarItem]:
    pairs = re.findall(r"\b([A-Za-z0-9\u0900-\u097F]{1,10})\s*[:=-]?\s*(\d+(?:\.\d+)?)\s*(%|x|k|m|b)?", text, re.IGNORECASE)
    bars: list[ChartBarItem] = []
    skip = {"in", "at", "by", "to", "of", "for", "and", "the", "a", "an", "is", "was", "over", "from", "से", "में", "को"}
    for label, num_str, _suffix in pairs:
        if label.lower() in skip:
            continue
        val = float(num_str)
        if val <= 0:
            val = 10.0
        bars.append(ChartBarItem(label=label.upper()[:8], value=min(val, 1000.0)))
        if len(bars) >= 5:
            break

    if len(bars) >= 2:
        return bars

    nums = [float(n) for n in re.findall(r"\b(\d+(?:\.\d+)?)\b", text)]
    if nums:
        base = nums[0] if nums[0] > 0 else 50.0
        return [
            ChartBarItem(label="PREV", value=round(max(10.0, base * 0.45), 1)),
            ChartBarItem(label="MID", value=round(max(15.0, base * 0.72), 1)),
            ChartBarItem(label="NOW", value=round(max(20.0, base), 1)),
            ChartBarItem(label="GOAL", value=round(max(25.0, base * 1.25), 1)),
        ]

    return [
        ChartBarItem(label="STEP 1", value=30.0),
        ChartBarItem(label="STEP 2", value=55.0),
        ChartBarItem(label="STEP 3", value=80.0),
        ChartBarItem(label="PEAK", value=100.0),
    ]


def _extract_comparison(text: str) -> tuple[ComparisonSide, ComparisonSide]:
    m = re.split(r"\b(?:vs\.?|versus|बनाम|banam)\b", text, maxsplit=1, flags=re.IGNORECASE)
    if len(m) == 2:
        left_raw = m[0].strip(" .!?।:-")
        right_raw = m[1].strip(" .!?।:-")
        l_words = left_raw.split()[-2:] or ["Option A"]
        r_words = right_raw.split()[:2] or ["Option B"]
        l_nums = re.findall(r"\d+(?:\.\d+)?[%xkm]?", left_raw)
        r_nums = re.findall(r"\d+(?:\.\d+)?[%xkm]?", right_raw)
        return (
            ComparisonSide(label=" ".join(l_words)[:14], value=l_nums[0] if l_nums else "PRO", points=[left_raw[:28]], color="#3B82F6"),
            ComparisonSide(label=" ".join(r_words)[:14], value=r_nums[0] if r_nums else "MAX", points=[right_raw[:28]], color="#10B981"),
        )
    return (
        ComparisonSide(label="BEFORE", value="1x", points=["Manual Work"], color="#EF4444"),
        ComparisonSide(label="AFTER", value="10x", points=["Auto 3D Pipeline"], color="#10B981"),
    )


def _extract_timeline(text: str) -> list[TimelineNode]:
    parts = [p.strip() for p in re.split(r",|->|→|\bthen\b|\bfinally\b|फिर", text, flags=re.IGNORECASE) if p.strip()]
    if len(parts) >= 2:
        nodes = []
        for idx, p in enumerate(parts[:4]):
            words = p.split()
            lbl = " ".join(words[:2]) if words else f"Step {idx + 1}"
            nodes.append(TimelineNode(label=lbl[:12], detail=" ".join(words[2:6])[:20]))
        return nodes
    return [
        TimelineNode(label="STEP 1", detail="Script"),
        TimelineNode(label="STEP 2", detail="3D Scene"),
        TimelineNode(label="STEP 3", detail="Final MP4"),
    ]


def _choose_lighting(tokens: set[str], env: EnvironmentType, index: int) -> LightingPreset:
    if env in ("nature_park", "classroom"):
        return "clean_daylight"
    if env in ("cozy_room", "cafe", "kitchen"):
        return "warm_key"
    if env in ("space", "stage_podcast") or (tokens & DARK_TECH_KEYWORDS):
        return "neon_dark"
    if tokens & WARM_KEYWORDS:
        return "warm_key"
    presets: list[LightingPreset] = ["studio", "neon_dark", "warm_key", "clean_daylight"]
    return presets[index % len(presets)]


def _choose_environment(tokens: set[str], index: int) -> EnvironmentType:
    if tokens & SPACE_KEYWORDS:
        return "space"
    # Chai / cafe stall beats generic street or classroom
    if tokens & CAFE_KEYWORDS:
        return "cafe"
    # Traffic / street / rain / road / auto beats "student" -> classroom
    if tokens & STREET_KEYWORDS:
        return "city_street"
    if tokens & OFFICE_KEYWORDS:
        return "office"
    if tokens & CLASSROOM_KEYWORDS:
        return "classroom"
    if tokens & KITCHEN_KEYWORDS:
        return "kitchen"
    if tokens & PODCAST_KEYWORDS:
        return "stage_podcast"
    if tokens & MOUNTAIN_KEYWORDS:
        return "mountains"
    if tokens & NATURE_KEYWORDS:
        return "nature_park"
    if tokens & ROOM_KEYWORDS:
        return "cozy_room"
    envs: list[EnvironmentType] = ["city_street", "cozy_room", "nature_park", "studio"]
    return envs[index % len(envs)]


def _choose_prop(tokens: set[str]) -> PropType:
    if tokens & {"sikka", "sikke", "coin", "coins", "rupaye", "rupees"}:
        return "coin"
    if tokens & {"note", "500", "100", "cash", "paisa", "paise", "wallet"}:
        return "rupee_note"
    if tokens & {"umbrella", "chhata", "baarish", "barish", "rain"}:
        return "umbrella"
    if tokens & {"chai", "tea", "coffee", "cup", "morning", "break", "चाय", "कॉफी"}:
        return "coffee_cup"
    if tokens & {"college", "bag", "school", "backpack", "student"}:
        return "bag"
    if tokens & {"laptop", "computer", "code", "app", "website", "work", "manager", "लैपटॉप"}:
        return "laptop"
    if tokens & {"phone", "call", "mobile", "video", "youtube", "scroll", "shorts", "फोन", "मोबाइल"}:
        return "phone"
    if tokens & {"win", "winner", "trophy", "milestone", "record", "award", "first", "ट्रॉफी", "जीत"}:
        return "trophy"
    if tokens & {"announce", "news", "launch", "subscribe", "shout", "megaphone", "खबर", "ऐलान"}:
        return "megaphone"
    if tokens & {"bike", "bicycle", "cycle", "cycling", "pedal", "pedals", "wheels"}:
        return "bike"
    if tokens & {"helmet"}:
        return "helmet"
    return "none"


def _tokenize(text: str) -> set[str]:
    return set(re.findall(r"[a-z0-9%\u0900-\u097F]+", text.lower()))


def _build_scene_from_segment(
    index: int,
    text: str,
    start_sec: float,
    end_sec: float,
    preferred_template: Optional[TemplateType] = None,
    visual_style: VisualStyle = "toon_story",
) -> SceneSpec:
    lower = text.lower()
    tokens = _tokenize(text)
    has_numbers = bool(re.search(r"\d+(?:\.\d+)?\s*(%|x|k|m|b)?", lower))
    is_compare = bool(tokens & COMPARE_KEYWORDS) or (" vs " in lower)
    is_timeline = bool(tokens & TIMELINE_KEYWORDS)
    is_dialogue = bool(tokens & DIALOGUE_KEYWORDS) or ('"' in text) or bool(re.match(r"^[A-Za-z\u0900-\u097F]+\s*:", text))
    is_chart = bool(tokens & CHART_KEYWORDS) or (has_numbers and len(re.findall(r"\d+", lower)) >= 2)

    if visual_style == "story_2d" and (preferred_template is None or preferred_template == "story_2d"):
        template: TemplateType = "story_2d"
    elif preferred_template is not None and not is_chart and not is_compare:
        template = preferred_template
    elif is_compare:
        template = "comparison_split"
    elif is_chart:
        template = "explainer_chart"
    elif is_timeline:
        template = "timeline_map"
    elif is_dialogue:
        template = "dialogue_skit"
    else:
        template = "character_stage"

    env = _choose_environment(tokens, index)
    prop = _choose_prop(tokens)
    camera = CAMERA_ROTATION[index % len(CAMERA_ROTATION)]
    lighting = _choose_lighting(tokens, env, index)

    matched_asset = match_asset_by_text(text)

    speaker_turn = "B" if (is_dialogue and index % 2 == 1) else "A"
    mood = "explaining"

    if template == "explainer_chart":
        action: AnimationAction = "chart_pulse" if index % 2 == 1 else "chart_grow"
        accent = "#06B6D4" if lighting == "neon_dark" else "#3B82F6"
        bg = "#090D16" if lighting == "neon_dark" else "#0F172A"
    elif template in ("comparison_split", "timeline_map"):
        action = "title_reveal"
        accent = "#8B5CF6" if template == "comparison_split" else "#10B981"
        bg = "#0B1120"
    else:
        if (tokens & SHOCKED_KEYWORDS) or ("?" in text and "!" in text):
            action = "character_talk"
            mood = "shocked"
            camera = "close_up"
        elif (tokens & CELEBRATE_KEYWORDS) or "!" in text:
            action = "character_celebrate"
            mood = "excited"
        elif (tokens & THINKING_KEYWORDS) or "?" in text:
            action = "character_talk"
            mood = "thinking"
        elif index % 2 == 0:
            action = "character_present"
            mood = "explaining"
        else:
            action = "character_talk"
            mood = "neutral"

        accent = "#F59E0B" if lighting == "warm_key" else "#6366F1"
        bg = "#141118" if lighting == "warm_key" else "#0F172A"

    c_left, c_right = _extract_comparison(text)

    # Smart pose + per-body-part variety (no repetitive arm wave across scenes!)
    pose = "standing"
    if tokens & {"bed", "sleep", "scrolling", "bedroom", "बिस्तर", "bistar"} or (env == "cozy_room" and prop == "phone"):
        pose = "sitting_bed"
    elif env in ("kitchen", "cafe", "classroom", "office") or (tokens & {"table", "chair", "eat", "eating", "breakfast", "dinner", "कुर्सी", "मेज"}):
        pose = "sitting_chair"

    eye_state = "normal"
    comic_fx = "none"
    camera_fx = "none"
    sfx_cue = "pop" if index > 0 else "none"

    head_action = "nod_yes" if index % 2 == 0 else "idle_bob"
    torso_posture = "upright"
    left_arm_action = "relaxed"
    right_arm_action = "point_out"
    legs_action = pose if pose != "standing" else ("walk_cycle" if (tokens & {"walk", "walked", "street", "road", "paas", "jaane", "चला", "गया"}) else "standing")
    mouth_mode = "auto_lipsync"

    # Extract quoted dialogue into comic speech bubble
    quotes = re.findall(r'"([^"]+)"|“([^”]+)”', text)
    speech_bubble = ""
    if quotes:
        speech_bubble = (quotes[0][0] or quotes[0][1]).strip()[:64]

    # Detect two-character story staging (elder uncle / student / shopkeeper / friend)
    show_partner = False
    partner_role = "none"
    partner_mood = "neutral"
    if tokens & ELDER_KEYWORDS:
        show_partner = True
        partner_role = "elder"
        partner_mood = "warm" if (tokens & WARM_SMILES_KEYWORDS) else ("sad" if (tokens & SAD_TEARY_KEYWORDS) else "explaining")
        if re.search(r"buzurg|uncle.*bole|muskuraye", lower):
            speaker_turn = "B"
    elif tokens & SHOPKEEPER_KEYWORDS:
        show_partner = True
        partner_role = "shopkeeper"
    elif tokens & {"student", "college"}:
        show_partner = True
        partner_role = "student"
    elif is_dialogue or speech_bubble:
        show_partner = True
        partner_role = "friend"

    if pose == "sitting_bed":
        left_arm_action = "hold_prop"
        right_arm_action = "hold_prop"
    elif pose == "sitting_chair":
        left_arm_action = "rest_on_table"
        right_arm_action = "point_out" if mood == "explaining" else "rest_on_table"

    if tokens & RAIN_KEYWORDS:
        comic_fx = "rain"
        lighting = "neon_dark"

    if tokens & SAD_TEARY_KEYWORDS:
        mood = "sad"
        eye_state = "teary" if (tokens & {"aankhein", "bhar", "tear", "tears", "cry"}) else "sad"
        mouth_mode = "sad_frown"
        if comic_fx == "none" and (tokens & {"aankhein", "bhar", "tear", "tears"}):
            comic_fx = "tear_drop"
        head_action = "tilt_curious"
        torso_posture = "slouch"
        left_arm_action, right_arm_action = "relaxed", "relaxed"
    elif tokens & WARM_SMILES_KEYWORDS:
        mood = "warm"
        eye_state = "normal"
        mouth_mode = "warm_smile"
        if comic_fx == "none":
            comic_fx = "heart"
        head_action = "nod_yes"
        left_arm_action, right_arm_action = "on_hip", "point_out"
    elif mood == "shocked":
        eye_state = "wide"
        if comic_fx == "none":
            comic_fx = "speed_lines"
        camera_fx = "camera_shake"
        sfx_cue = "boom"
        head_action = "shake_no"
        torso_posture = "lean_forward"
        left_arm_action = "on_head"
        right_arm_action = "on_head"
    elif mood == "excited":
        eye_state = "normal"
        if comic_fx == "none":
            comic_fx = "sparkle"
        camera_fx = "impact_zoom"
        sfx_cue = "ding"
        head_action = "excited_bob"
        torso_posture = "bounce"
        left_arm_action = "point_up"
        right_arm_action = "point_up"
        legs_action = "jump" if pose == "standing" else pose
    elif mood == "thinking" or (tokens & {"bored", "scroll", "scrolling", "tired", "meh", "बोर"}):
        eye_state = "half_lidded"
        if comic_fx == "none" and mood == "thinking":
            comic_fx = "sweat_drop"
        head_action = "tilt_curious"
        torso_posture = "slouch"
        if pose == "standing":
            left_arm_action = "crossed" if index % 2 == 0 else "on_hip"
            right_arm_action = "crossed" if index % 2 == 0 else "point_up"
    elif tokens & {"angry", "mad", "hate", "annoying", "गुस्सा", "gussa"}:
        eye_state = "angry"
        if comic_fx == "none":
            comic_fx = "speed_lines"
        camera_fx = "camera_shake"
        sfx_cue = "whoosh"
        head_action = "shake_no"
        torso_posture = "lean_forward"
        left_arm_action = "on_hip"
        right_arm_action = "on_hip"
    elif pose == "standing":
        # Rotate natural presenter stances across scenes
        stance = index % 4
        if stance == 0:
            left_arm_action, right_arm_action = "on_hip", "point_out"
        elif stance == 1:
            left_arm_action, right_arm_action = "crossed", "crossed"
        elif stance == 2:
            left_arm_action, right_arm_action = "wave", "on_hip"
        else:
            left_arm_action, right_arm_action = "relaxed", "point_up"

    if prop != "none" and pose == "standing":
        right_arm_action = "hold_prop"

    return SceneSpec(
        id=f"scene-{uuid.uuid4().hex[:8]}",
        title=f"Scene {index + 1}: {_extract_headline(text)[:24]}",
        narration=text.strip(),
        start_sec=round(start_sec, 2),
        end_sec=round(max(start_sec + 1.0, end_sec), 2),
        template=template,
        visual_style=visual_style,
        environment=env,
        prop=prop,
        camera_angle=camera,
        lighting=lighting,
        action=action,
        headline=_extract_headline(text) if template != "story_2d" else "",
        subtitle_text=text.strip()[:90],
        accent_color=accent,
        bg_color=bg,
        chart_bars=_extract_chart_bars(text),
        speaker_turn=speaker_turn,
        show_partner=show_partner,
        partner_role=partner_role,  # type: ignore[arg-type]
        partner_mood=partner_mood,  # type: ignore[arg-type]
        speech_bubble=speech_bubble,
        compare_left=c_left,
        compare_right=c_right,
        timeline_steps=_extract_timeline(text),
        custom_asset_id=matched_asset.id if matched_asset else None,
        custom_asset_path=matched_asset.file_path if matched_asset else None,
        character_shirt_color=accent,
        character_mood=mood,
        pose=pose,  # type: ignore[arg-type]
        eye_state=eye_state,  # type: ignore[arg-type]
        head_action=head_action,  # type: ignore[arg-type]
        torso_posture=torso_posture,  # type: ignore[arg-type]
        left_arm_action=left_arm_action,  # type: ignore[arg-type]
        right_arm_action=right_arm_action,  # type: ignore[arg-type]
        legs_action=legs_action,  # type: ignore[arg-type]
        mouth_mode=mouth_mode,  # type: ignore[arg-type]
        comic_fx=comic_fx,  # type: ignore[arg-type]
        camera_fx=camera_fx,  # type: ignore[arg-type]
        sfx_cue=sfx_cue,  # type: ignore[arg-type]
    )


def _cap_segment_durations(
    segments: list[tuple[float, float, str]],
    max_dur: float = 7.5,
) -> list[tuple[float, float, str]]:
    """Splits long narration segments into brisk ~4-6.5s story beats."""
    capped: list[tuple[float, float, str]] = []
    for s, e, text in segments:
        dur = e - s
        if dur <= max_dur or len(text.split()) < 6:
            capped.append((s, e, text))
            continue
        words = text.split()
        parts_count = max(2, min(4, int((dur + max_dur - 1.0) // 5.5)))
        chunk_len = max(2, (len(words) + parts_count - 1) // parts_count)
        sub_texts = [
            " ".join(words[i : i + chunk_len]).strip()
            for i in range(0, len(words), chunk_len)
        ]
        sub_texts = [t for t in sub_texts if t]
        total_chars = max(1, sum(len(t) for t in sub_texts))
        cur = s
        for idx, st in enumerate(sub_texts):
            if idx == len(sub_texts) - 1:
                nxt = e
            else:
                nxt = round(cur + dur * (len(st) / total_chars), 2)
            capped.append((round(cur, 2), round(max(cur + 1.0, nxt), 2), st))
            cur = nxt
    return capped


def parse_timestamped_script(
    script_text: str,
    captions: Optional[list[CaptionSegment]] = None,
    total_audio_duration: float = 0.0,
    preferred_template: Optional[TemplateType] = None,
    visual_style: VisualStyle = "toon_story",
) -> list[SceneSpec]:
    raw = (script_text or "").strip()

    # 1) SRT blocks
    srt_pattern = re.compile(
        r"\d+\s*\r?\n(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}[,\.]\d{3})\s*\r?\n([\s\S]*?)(?=\r?\n\r?\n|\Z)"
    )
    srt_matches = srt_pattern.findall(raw)
    if srt_matches:
        scenes: list[SceneSpec] = []
        for idx, (s, e, body) in enumerate(srt_matches):
            text = " ".join(line.strip() for line in body.splitlines() if line.strip())
            if text:
                scenes.append(
                    _build_scene_from_segment(
                        idx, text, _parse_time_str(s), _parse_time_str(e), preferred_template, visual_style
                    )
                )
        if scenes:
            return scenes

    # 2) Inline [00:00 - 00:04]
    line_pattern = re.compile(
        r"^\s*\[?(\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?)\s*[-–>to]+\s*(\d{1,2}:\d{2}(?::\d{2})?(?:\.\d+)?)\]?\s*[:\-|]?\s*(.+)$"
    )
    timed_rows: list[tuple[float, float, str]] = []
    for line in raw.splitlines():
        m = line_pattern.match(line.strip())
        if m:
            timed_rows.append((_parse_time_str(m.group(1)), _parse_time_str(m.group(2)), m.group(3).strip()))

    if timed_rows:
        return [
            _build_scene_from_segment(idx, text, s, e, preferred_template, visual_style)
            for idx, (s, e, text) in enumerate(timed_rows)
        ]

    # 3) Whisper captions + clean script alignment (supports English + Hindi ।)
    if captions:
        all_words = [w for seg in captions for w in (seg.words or [])]
        script_chunks = _split_sentences(raw) if raw else []
        if len(script_chunks) >= 2 and all_words:
            total_audio_end = max(all_words[-1].end, total_audio_duration or all_words[-1].end)
            script_word_counts = [max(1, len(c.split())) for c in script_chunks]
            total_sw = sum(script_word_counts)
            aligned: list[tuple[float, float, str]] = []
            w_cursor = 0
            prev_t = all_words[0].start
            for idx, chunk in enumerate(script_chunks):
                if idx == len(script_chunks) - 1:
                    end_t = total_audio_end
                else:
                    take = max(1, round(len(all_words) * (script_word_counts[idx] / total_sw)))
                    w_idx = min(len(all_words) - 1, w_cursor + take - 1)
                    for probe in range(max(w_cursor, w_idx - 2), min(len(all_words), w_idx + 3)):
                        if all_words[probe].word.rstrip().endswith((".", "!", "?", "।", "|")):
                            w_idx = probe
                            break
                    end_t = all_words[w_idx].end
                    w_cursor = min(len(all_words) - 1, w_idx + 1)
                aligned.append((prev_t, max(prev_t + 1.0, end_t), chunk))
                prev_t = end_t
            aligned = _cap_segment_durations(aligned, max_dur=7.5)
            return [
                _build_scene_from_segment(idx, text, s, e, preferred_template, visual_style)
                for idx, (s, e, text) in enumerate(aligned)
            ]

        if all_words:
            grouped: list[tuple[float, float, str]] = []
            buf_words: list[str] = []
            cur_start = all_words[0].start
            for wi, w in enumerate(all_words):
                buf_words.append(w.word)
                ends_sentence = w.word.rstrip().endswith((".", "!", "?", "।", "|"))
                if ends_sentence or (w.end - cur_start) >= 4.0 or wi == len(all_words) - 1:
                    grouped.append((cur_start, w.end, " ".join(buf_words).strip()))
                    buf_words = []
                    if wi + 1 < len(all_words):
                        cur_start = all_words[wi + 1].start
            if grouped:
                return [
                    _build_scene_from_segment(idx, text, s, e, preferred_template, visual_style)
                    for idx, (s, e, text) in enumerate(grouped)
                ]

    # 4) Plain script fallback
    if not raw:
        raw = "Welcome to our 3D studio. Our growth jumped from Q1 30% to Q4 95%!"

    chunks = _split_sentences(raw)
    if not chunks:
        chunks = [raw]

    weights = [max(len(c), 12) for c in chunks]
    total_weight = sum(weights)
    target_total = (
        total_audio_duration
        if total_audio_duration > 1.0
        else max(4.0, sum(max(2.5, len(c) / 14.0) for c in chunks))
    )

    scenes = []
    cursor = 0.0
    for idx, chunk in enumerate(chunks):
        dur = round(target_total * (weights[idx] / total_weight), 2)
        dur = max(1.5, dur)
        scenes.append(
            _build_scene_from_segment(idx, chunk, cursor, cursor + dur, preferred_template, visual_style)
        )
        cursor += dur

    if total_audio_duration > 1.0 and scenes:
        scenes[-1].end_sec = round(total_audio_duration, 2)

    return scenes


async def ai_direct_scenes_gemini(
    scenes: list[SceneSpec],
    gemini_api_key: str,
) -> list[SceneSpec]:
    if not gemini_api_key.strip() or not scenes:
        return scenes

    prompt_items = [
        {"index": i, "narration": s.narration, "duration": round(s.end_sec - s.start_sec, 2)}
        for i, s in enumerate(scenes)
    ]
    instruction = (
        "You are a 3D YouTube animation director (understands English, Hindi, and Hinglish). For each scene item, return a JSON array of objects with keys:\n"
        "index (int), template ('explainer_chart'|'character_stage'|'dialogue_skit'|'comparison_split'|'timeline_map'), "
        "environment ('studio'|'cozy_room'|'city_street'|'nature_park'|'classroom'|'kitchen'|'cafe'|'office'|'space'|'stage_podcast'), "
        "prop ('none'|'laptop'|'phone'|'megaphone'|'trophy'|'coffee_cup'), camera_angle ('orbit'|'pan'|'zoom'|'close_up'), "
        "lighting ('studio'|'neon_dark'|'warm_key'|'clean_daylight'), action ('chart_grow'|'chart_pulse'|'title_reveal'|'character_talk'|'character_present'|'character_celebrate'), "
        "character_mood ('neutral'|'excited'|'explaining'|'shocked'|'thinking'), headline (short 2-4 words).\n"
        f"Scenes: {json.dumps(prompt_items)}"
    )

    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={gemini_api_key.strip()}"
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                url,
                json={
                    "contents": [{"parts": [{"text": instruction}]}],
                    "generationConfig": {"responseMimeType": "application/json"},
                },
            )
        if resp.status_code >= 400:
            return scenes
        raw_txt = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        directed = json.loads(raw_txt)
        by_idx = {int(d["index"]): d for d in directed if "index" in d}
        for i, sc in enumerate(scenes):
            d = by_idx.get(i)
            if not d:
                continue
            keep_story_2d = sc.visual_style == "story_2d" or sc.template == "story_2d"
            for field, allowed in [
                ("template", {"explainer_chart", "character_stage", "dialogue_skit", "comparison_split", "timeline_map", "story_2d"}),
                ("environment", {"studio", "cozy_room", "city_street", "nature_park", "classroom", "kitchen", "cafe", "office", "space", "stage_podcast"}),
                ("prop", {"none", "laptop", "phone", "megaphone", "trophy", "coffee_cup"}),
                ("camera_angle", {"orbit", "pan", "zoom", "close_up"}),
                ("lighting", {"studio", "neon_dark", "warm_key", "clean_daylight"}),
                ("action", {"chart_grow", "chart_pulse", "title_reveal", "character_talk", "character_present", "character_celebrate"}),
                ("character_mood", {"neutral", "excited", "explaining", "shocked", "thinking"}),
            ]:
                if field == "template" and keep_story_2d:
                    sc.template = "story_2d"
                    continue
                if d.get(field) in allowed:
                    setattr(sc, field, d[field])
            if d.get("headline"):
                sc.headline = str(d["headline"])[:32]
    except Exception:
        return scenes
    return scenes


def create_starter_project(name: str, template: TemplateType, aspect_ratio: str = "16:9") -> Project:
    proj_id = f"proj-{uuid.uuid4().hex[:8]}"
    if template == "explainer_chart":
        script = (
            "[00:00 - 00:03.5] Our 3D pipeline boosted output: Q1 35, Q2 58, Q3 82, Q4 100.\n"
            "[00:03.5 - 00:07] Real-time Blender EEVEE scenes render fast on any team workstation!"
        )
        scenes = [
            SceneSpec(
                id=f"scene-{uuid.uuid4().hex[:8]}",
                title="Scene 1: Quarterly Growth",
                narration="Our 3D pipeline boosted output from 35 percent in Q1 to 100 percent in Q4.",
                start_sec=0.0,
                end_sec=3.5,
                template="explainer_chart",
                visual_style="toon_story",
                environment="studio",
                prop="none",
                camera_angle="orbit",
                lighting="neon_dark",
                action="chart_grow",
                headline="Q1 TO Q4 GROWTH",
                subtitle_text="3D Pipeline Output (+185%)",
                accent_color="#06B6D4",
                bg_color="#090D16",
                chart_bars=[
                    ChartBarItem(label="Q1", value=35),
                    ChartBarItem(label="Q2", value=58),
                    ChartBarItem(label="Q3", value=82),
                    ChartBarItem(label="Q4", value=100),
                ],
            ),
            SceneSpec(
                id=f"scene-{uuid.uuid4().hex[:8]}",
                title="Scene 2: Studio Presenter",
                narration="Real-time Blender EEVEE scenes render fast on any team workstation!",
                start_sec=3.5,
                end_sec=7.0,
                template="character_stage",
                visual_style="toon_story",
                environment="office",
                prop="laptop",
                camera_angle="zoom",
                lighting="warm_key",
                action="character_celebrate",
                headline="BUILT FOR TEAMS",
                subtitle_text="Adaptive Hardware Profiles",
                accent_color="#3B82F6",
                bg_color="#0F172A",
                character_shirt_color="#2563EB",
                character_mood="excited",
            ),
        ]
    else:
        script = (
            "[00:00 - 00:03.5] Welcome to our 3D Character Stage built with Blender Python.\n"
            "[00:03.5 - 00:07] Watch key numbers climb: 2024 40, 2025 75, 2026 120!"
        )
        scenes = [
            SceneSpec(
                id=f"scene-{uuid.uuid4().hex[:8]}",
                title="Scene 1: Host Intro",
                narration="Welcome to our 3D Character Stage built with Blender Python.",
                start_sec=0.0,
                end_sec=3.5,
                template=template,
                visual_style="toon_story",
                environment="city_street",
                prop="megaphone",
                camera_angle="close_up",
                lighting="warm_key",
                action="character_present",
                headline="3D STUDIO HOST",
                subtitle_text="Automated Lip-Sync & Gestures",
                accent_color="#F59E0B",
                bg_color="#141118",
                character_shirt_color="#EA580C",
                character_mood="explaining",
            ),
            SceneSpec(
                id=f"scene-{uuid.uuid4().hex[:8]}",
                title="Scene 2: Yearly Trajectory",
                narration="Watch key numbers climb from 40 in 2024 to 120 in 2026!",
                start_sec=3.5,
                end_sec=7.0,
                template="explainer_chart",
                visual_style="toon_story",
                environment="studio",
                prop="none",
                camera_angle="pan",
                lighting="studio",
                action="chart_pulse",
                headline="3-YEAR TRAJECTORY",
                subtitle_text="2024 -> 2026 Momentum",
                accent_color="#10B981",
                bg_color="#0F172A",
                chart_bars=[
                    ChartBarItem(label="2024", value=40),
                    ChartBarItem(label="2025", value=75),
                    ChartBarItem(label="2026", value=120),
                ],
            ),
        ]

    return Project(
        id=proj_id,
        name=name,
        description=f"Starter 3D project ({template.replace('_', ' ').title()})",
        default_template=template,
        visual_style="toon_story",
        script_raw=script,
        scenes=scenes,
        render=RenderConfig(aspect_ratio="9:16" if aspect_ratio == "9:16" else "16:9"),
    )

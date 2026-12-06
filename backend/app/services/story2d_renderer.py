from __future__ import annotations

import json
import math
import random
from pathlib import Path
from typing import Callable, Optional

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from app.models.project import CharacterPack, SceneSpec
from app.services.characters_service import get_character


INK = (24, 24, 27, 255)


def _hex_rgb(h: str, alpha: int = 255) -> tuple[int, int, int, int]:
    s = (h or "#3B82F6").strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if len(s) != 6:
        return (59, 130, 246, alpha)
    return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16), alpha)


def _shade(col: tuple[int, int, int, int], factor: float = 0.78) -> tuple[int, int, int, int]:
    return (
        max(0, min(255, int(col[0] * factor))),
        max(0, min(255, int(col[1] * factor))),
        max(0, min(255, int(col[2] * factor))),
        col[3],
    )


def _tint(col: tuple[int, int, int, int], factor: float = 1.18) -> tuple[int, int, int, int]:
    return (
        max(0, min(255, int(col[0] + (255 - col[0]) * (factor - 1.0)))),
        max(0, min(255, int(col[1] + (255 - col[1]) * (factor - 1.0)))),
        max(0, min(255, int(col[2] + (255 - col[2]) * (factor - 1.0)))),
        col[3],
    )


def _load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for p in [
        r"C:\Windows\Fonts\NirmalaB.ttf",
        r"C:\Windows\Fonts\Nirmala.ttc",
        r"C:\Windows\Fonts\arialbd.ttf",
        r"C:\Windows\Fonts\arial.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansDevanagari-Bold.ttf",
    ]:
        if Path(p).exists():
            try:
                return ImageFont.truetype(p, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _draw_sky_gradient(d: ImageDraw.ImageDraw, w: int, h_end: int, top: tuple[int, int, int], bot: tuple[int, int, int]) -> None:
    steps = 24
    for i in range(steps):
        t = i / float(steps - 1)
        y1 = int(h_end * (i / float(steps)))
        y2 = int(h_end * ((i + 1) / float(steps))) + 1
        c = (
            int(top[0] + (bot[0] - top[0]) * t),
            int(top[1] + (bot[1] - top[1]) * t),
            int(top[2] + (bot[2] - top[2]) * t),
            255,
        )
        d.rectangle([0, y1, w, y2], fill=c)


def _draw_room_layers(
    env_name: str,
    w: int,
    h: int,
    accent: str,
    moody_rain: bool = False,
    pose: str = "standing",
) -> tuple[Image.Image, Image.Image]:
    bg = Image.new("RGBA", (w, h), (235, 240, 248, 255))
    fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(bg)
    dfg = ImageDraw.Draw(fg)
    lw = max(2, int(w * 0.0026))

    if env_name == "cozy_room":
        floor_y = int(h * 0.78)
        _draw_sky_gradient(d, w, floor_y, (244, 240, 178), (222, 212, 134))
        d.rectangle([0, floor_y, w, h], fill=(104, 172, 198, 255))
        d.rectangle([0, floor_y - int(h * 0.025), w, floor_y], fill=(192, 180, 108, 255), outline=INK, width=lw)

        wx1, wy1, wx2, wy2 = int(w * 0.25), int(h * 0.14), int(w * 0.53), int(h * 0.57)
        sky_top = (100, 120, 148, 255) if moody_rain else (182, 224, 248, 255)
        d.rectangle([wx1, wy1, wx2, wy2], fill=sky_top, outline=(120, 135, 155, 255), width=lw + 2)
        d.line([int((wx1 + wx2) / 2), wy1, int((wx1 + wx2) / 2), wy2], fill=(120, 135, 155, 255), width=lw)
        d.polygon([(wx1 - 24, wy1 - 12), (wx1 + 60, wy1 - 12), (wx1 + 42, wy2 + 40), (wx1 - 24, wy2 + 30)], fill=(54, 136, 138, 255), outline=INK, width=lw)
        d.polygon([(wx2 - 60, wy1 - 12), (wx2 + 24, wy1 - 12), (wx2 + 24, wy2 + 34), (wx2 - 42, wy2 + 40)], fill=(54, 136, 138, 255), outline=INK, width=lw)
        d.line([wx1 - 34, wy1 - 14, wx2 + 34, wy1 - 14], fill=(90, 102, 122, 255), width=lw + 2)

        d.rectangle([int(w * 0.62), int(h * 0.28), int(w * 0.72), int(h * 0.40)], fill=(180, 120, 82, 255), outline=INK, width=lw)
        d.rectangle([int(w * 0.74), int(h * 0.15), int(w * 0.90), int(h * 0.38)], fill=(178, 152, 206, 255), outline=INK, width=lw)

        dx1, dy1, dx2, dy2 = int(w * 0.03), int(h * 0.48), int(w * 0.20), int(h * 0.83)
        d.rounded_rectangle([dx1, dy1, dx2, dy2], radius=10, fill=(88, 148, 106, 255), outline=INK, width=lw)
        for row in range(3):
            ry = dy1 + int((dy2 - dy1) * (0.1 + row * 0.3))
            d.line([dx1 + 10, ry, dx2 - 10, ry], fill=INK, width=max(1, lw - 1))
        lx = int(w * 0.12)
        d.ellipse([lx - 18, dy1 - 36, lx + 18, dy1], fill=(125, 165, 224, 255), outline=INK, width=lw)
        d.polygon([(lx - 30, dy1 - 32), (lx + 30, dy1 - 32), (lx + 20, dy1 - 95), (lx - 20, dy1 - 95)], fill=(254, 243, 199, 255), outline=INK, width=lw)

        bx1, by1, bx2, by2 = int(w * 0.50), int(h * 0.46), int(w * 0.96), int(h * 0.85)
        d.rounded_rectangle([bx1 + 35, by1, bx2 - 20, by1 + int(h * 0.18)], radius=18, fill=(139, 107, 97, 255), outline=INK, width=lw)
        d.ellipse([bx1 + 65, by1 + int(h * 0.08), bx1 + 210, by1 + int(h * 0.19)], fill=(195, 92, 134, 255), outline=INK, width=lw)
        d.ellipse([bx2 - 210, by1 + int(h * 0.08), bx2 - 65, by1 + int(h * 0.19)], fill=(195, 92, 134, 255), outline=INK, width=lw)
        d.rounded_rectangle([bx1, by1 + int(h * 0.14), bx2, by2 - 25], radius=16, fill=(158, 62, 104, 255), outline=INK, width=lw)
        d.rectangle([bx1 + 10, by2 - 25, bx2 - 10, by2], fill=(139, 107, 97, 255), outline=INK, width=lw)

    elif env_name == "kitchen":
        floor_y = int(h * 0.78)
        _draw_sky_gradient(d, w, floor_y, (238, 226, 152), (218, 200, 120))
        d.rectangle([0, floor_y, w, h], fill=(145, 165, 118, 255), outline=INK, width=lw)
        fx1, fy1, fx2, fy2 = int(w * 0.08), int(h * 0.25), int(w * 0.26), int(h * 0.80)
        d.rounded_rectangle([fx1, fy1, fx2, fy2], radius=12, fill=(220, 232, 213, 255), outline=INK, width=lw)
        d.line([fx1, int(h * 0.45), fx2, int(h * 0.45)], fill=INK, width=lw)
        wx1, wy1, wx2, wy2 = int(w * 0.59), int(h * 0.18), int(w * 0.92), int(h * 0.54)
        d.rectangle([wx1, wy1, wx2, wy2], fill=(125, 205, 248, 255), outline=(148, 163, 184, 255), width=lw + 2)
        d.ellipse([int(w * 0.72), int(h * 0.22), int(w * 0.80), int(h * 0.34)], fill=(254, 240, 138, 255))
        if pose == "sitting_chair":
            dfg.rounded_rectangle([int(w * 0.16), int(h * 0.70), int(w * 0.84), int(h * 0.80)], radius=12, fill=(198, 150, 74, 255), outline=INK, width=lw)
            dfg.rectangle([int(w * 0.24), int(h * 0.80), int(w * 0.29), h], fill=(138, 102, 52, 255), outline=INK, width=lw)
            dfg.rectangle([int(w * 0.71), int(h * 0.80), int(w * 0.76), h], fill=(138, 102, 52, 255), outline=INK, width=lw)

    elif env_name == "city_street":
        hor_y = int(h * 0.72)
        if moody_rain:
            _draw_sky_gradient(d, w, hor_y, (48, 62, 86), (104, 122, 148))
        else:
            _draw_sky_gradient(d, w, hor_y, (92, 156, 224), (186, 218, 246))

        # Distant buildings silhouette
        b_cols = (
            [(71, 85, 105, 255), (84, 96, 122, 255), (65, 79, 104, 255), (90, 105, 125, 255)]
            if moody_rain
            else [(140, 162, 188, 255), (192, 158, 128, 255), (124, 140, 180, 255), (154, 178, 166, 255)]
        )
        for i, bx in enumerate([0.02, 0.20, 0.44, 0.66, 0.84]):
            x1, x2 = int(w * bx), int(w * (bx + 0.15))
            y1 = int(h * (0.20 + (i % 3) * 0.08))
            col = b_cols[i % len(b_cols)]
            d.rectangle([x1, y1, x2, hor_y], fill=col, outline=INK, width=lw)
            win_c = (253, 224, 71, 255) if moody_rain else (254, 243, 199, 255)
            for wy in range(y1 + 22, hor_y - 36, 44):
                d.rectangle([x1 + 14, wy, x1 + int((x2 - x1) * 0.42), wy + 22], fill=win_c, outline=INK, width=1)
                d.rectangle([x1 + int((x2 - x1) * 0.56), wy, x2 - 14, wy + 22], fill=win_c, outline=INK, width=1)

        # Roadside streetlamp + warm glow cone
        lamp_x = int(w * 0.12)
        d.line([lamp_x, int(h * 0.16), lamp_x, hor_y], fill=(30, 41, 59, 255), width=max(5, lw + 3))
        d.line([lamp_x, int(h * 0.16), lamp_x + int(w * 0.06), int(h * 0.16)], fill=(30, 41, 59, 255), width=max(4, lw + 2))
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        ImageDraw.Draw(glow).polygon(
            [(lamp_x + int(w * 0.03), int(h * 0.19)), (lamp_x + int(w * 0.09), int(h * 0.19)), (lamp_x + int(w * 0.22), hor_y), (lamp_x - int(w * 0.08), hor_y)],
            fill=(254, 240, 138, 65 if moody_rain else 35),
        )
        bg = Image.alpha_composite(bg, glow)
        d = ImageDraw.Draw(bg)
        d.ellipse([lamp_x + int(w * 0.035), int(h * 0.15), lamp_x + int(w * 0.075), int(h * 0.20)], fill=(254, 240, 138, 255), outline=INK, width=lw)

        # Small roadside stall awning on right side for depth
        st_x1, st_x2 = int(w * 0.78), int(w * 0.98)
        d.rectangle([st_x1, int(h * 0.44), st_x2, hor_y], fill=(120, 74, 48, 255), outline=INK, width=lw)
        d.polygon([(st_x1 - 14, int(h * 0.44)), (st_x2 + 6, int(h * 0.44)), (st_x2 + 6, int(h * 0.36)), (st_x1, int(h * 0.36))], fill=(220, 38, 38, 255), outline=INK, width=lw)

        # Pavement & asphalt road with dashed stripes
        d.rectangle([0, hor_y, w, int(h * 0.83)], fill=(156, 163, 175, 255), outline=INK, width=lw)
        d.rectangle([0, int(h * 0.83), w, h], fill=(51, 65, 85, 255), outline=INK, width=lw)
        for rx in range(int(w * 0.06), w, int(w * 0.18)):
            d.rectangle([rx, int(h * 0.90), rx + int(w * 0.09), int(h * 0.93)], fill=(241, 245, 249, 210))

    elif env_name == "cafe":
        floor_y = int(h * 0.77)
        _draw_sky_gradient(d, w, floor_y, (72, 46, 36), (112, 72, 50))
        d.rectangle([0, floor_y, w, h], fill=(134, 84, 48, 255), outline=INK, width=lw)

        # Hanging warm pendant lamps + light pools
        glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        dg = ImageDraw.Draw(glow)
        for lx in [0.22, 0.50, 0.78]:
            cx_l = int(w * lx)
            d.line([cx_l, 0, cx_l, int(h * 0.16)], fill=INK, width=lw)
            dg.polygon([(cx_l - 22, int(h * 0.21)), (cx_l + 22, int(h * 0.21)), (cx_l + 110, floor_y), (cx_l - 110, floor_y)], fill=(254, 215, 170, 42))
            d.chord([cx_l - 32, int(h * 0.14), cx_l + 32, int(h * 0.23)], 180, 360, fill=(245, 158, 11, 255), outline=INK, width=lw)
        bg = Image.alpha_composite(bg, glow)
        d = ImageDraw.Draw(bg)

        # Menu board ("CHAI • TEA") + shelf
        d.rounded_rectangle([int(w * 0.34), int(h * 0.20), int(w * 0.66), int(h * 0.42)], radius=8, fill=(20, 44, 34, 255), outline=(146, 64, 14, 255), width=lw + 2)
        f_menu = _load_font(max(16, int(h * 0.042)))
        d.text((int(w * 0.40), int(h * 0.27)), "CHAI  •  TEA", font=f_menu, fill=(254, 243, 199, 255))

        # Counter / foreground wooden table
        if pose == "sitting_chair":
            dfg.rounded_rectangle([int(w * 0.14), int(h * 0.69), int(w * 0.86), int(h * 0.79)], radius=12, fill=(146, 64, 14, 255), outline=INK, width=lw)
            dfg.rectangle([int(w * 0.46), int(h * 0.79), int(w * 0.54), h], fill=(92, 42, 14, 255), outline=INK, width=lw)

    elif env_name == "office":
        floor_y = int(h * 0.77)
        _draw_sky_gradient(d, w, floor_y, (232, 238, 248), (206, 218, 234))
        d.rectangle([0, floor_y, w, h], fill=(100, 116, 139, 255), outline=INK, width=lw)
        # Wide office glass window + skyline
        wx1, wy1, wx2, wy2 = int(w * 0.14), int(h * 0.12), int(w * 0.56), int(h * 0.54)
        d.rectangle([wx1, wy1, wx2, wy2], fill=(165, 212, 246, 255), outline=(71, 85, 105, 255), width=lw + 2)
        for bx in [0.17, 0.27, 0.38, 0.46]:
            d.rectangle([int(w * bx), int(h * 0.28), int(w * (bx + 0.07)), wy2], fill=(100, 128, 162, 255))
        # Framed growth chart + potted plant
        d.rounded_rectangle([int(w * 0.65), int(h * 0.16), int(w * 0.88), int(h * 0.44)], radius=8, fill=(255, 255, 255, 255), outline=INK, width=lw)
        d.line([int(w * 0.68), int(h * 0.38), int(w * 0.75), int(h * 0.30), int(w * 0.80), int(h * 0.33), int(w * 0.85), int(h * 0.22)], fill=_hex_rgb(accent), width=lw + 2)
        d.polygon([(int(w * 0.86), floor_y), (int(w * 0.94), floor_y), (int(w * 0.92), int(h * 0.66)), (int(w * 0.88), int(h * 0.66))], fill=(180, 96, 54, 255), outline=INK, width=lw)
        d.ellipse([int(w * 0.85), int(h * 0.52), int(w * 0.95), int(h * 0.68)], fill=(34, 150, 74, 255), outline=INK, width=lw)
        if pose == "sitting_chair":
            dfg.rounded_rectangle([int(w * 0.15), int(h * 0.69), int(w * 0.85), int(h * 0.80)], radius=10, fill=(138, 92, 58, 255), outline=INK, width=lw)
            dfg.rectangle([int(w * 0.22), int(h * 0.80), int(w * 0.27), h], fill=(71, 85, 105, 255), outline=INK, width=lw)
            dfg.rectangle([int(w * 0.73), int(h * 0.80), int(w * 0.78), h], fill=(71, 85, 105, 255), outline=INK, width=lw)

    elif env_name == "classroom":
        floor_y = int(h * 0.77)
        _draw_sky_gradient(d, w, floor_y, (242, 238, 224), (222, 214, 194))
        d.rectangle([0, floor_y, w, h], fill=(182, 138, 92, 255), outline=INK, width=lw)
        d.rectangle([int(w * 0.18), int(h * 0.14), int(w * 0.82), int(h * 0.52)], fill=(22, 101, 52, 255), outline=(120, 53, 15, 255), width=lw + 4)
        d.ellipse([int(w * 0.86), int(h * 0.14), int(w * 0.94), int(h * 0.28)], fill=(255, 255, 255, 255), outline=INK, width=lw)
        if pose == "sitting_chair":
            dfg.rounded_rectangle([int(w * 0.16), int(h * 0.69), int(w * 0.84), int(h * 0.79)], radius=10, fill=(196, 148, 86, 255), outline=INK, width=lw)
            dfg.rectangle([int(w * 0.22), int(h * 0.79), int(w * 0.26), h], fill=(71, 85, 105, 255), outline=INK, width=lw)
            dfg.rectangle([int(w * 0.74), int(h * 0.79), int(w * 0.78), h], fill=(71, 85, 105, 255), outline=INK, width=lw)

    elif env_name == "nature_park":
        hor_y = int(h * 0.72)
        if moody_rain:
            _draw_sky_gradient(d, w, hor_y, (72, 92, 118), (132, 152, 174))
        else:
            _draw_sky_gradient(d, w, hor_y, (96, 178, 240), (192, 232, 254))
        d.ellipse([int(w * 0.12), int(h * 0.12), int(w * 0.28), int(h * 0.22)], fill=(255, 255, 255, 235))
        d.ellipse([int(w * 0.68), int(h * 0.16), int(w * 0.86), int(h * 0.26)], fill=(255, 255, 255, 235))
        d.chord([-int(w * 0.1), int(h * 0.56), int(w * 0.65), h], 180, 360, fill=(84, 172, 88, 255), outline=INK, width=lw)
        d.chord([int(w * 0.38), int(h * 0.58), int(w * 1.1), h], 180, 360, fill=(68, 156, 76, 255), outline=INK, width=lw)
        d.rectangle([0, hor_y, w, h], fill=(74, 178, 92, 255), outline=INK, width=lw)
        # Scenic paved park path for riding
        d.rectangle([0, int(h * 0.78), w, int(h * 0.94)], fill=(214, 198, 168, 255), outline=INK, width=lw)
        for px in range(int(w * 0.04), w, int(w * 0.20)):
            d.rectangle([px, int(h * 0.85), px + int(w * 0.10), int(h * 0.87)], fill=(248, 244, 232, 210))
        for tx in (0.10, 0.88):
            cx_t = int(w * tx)
            d.rectangle([cx_t - 16, int(h * 0.42), cx_t + 16, hor_y + 10], fill=(120, 74, 48, 255), outline=INK, width=lw)
            d.ellipse([cx_t - 70, int(h * 0.22), cx_t + 70, int(h * 0.48)], fill=(34, 139, 64, 255), outline=INK, width=lw)

    elif env_name == "garage":
        floor_y = int(h * 0.76)
        _draw_sky_gradient(d, w, floor_y, (254, 243, 199), (253, 230, 138))
        # Colorful garage concrete floor + bright accent rug/mat
        d.rectangle([0, floor_y, w, h], fill=(148, 163, 184, 255), outline=INK, width=lw)
        d.rectangle([0, floor_y - int(h * 0.025), w, floor_y], fill=(59, 130, 246, 255), outline=INK, width=lw)
        # Garage workbench & red toolbox on left
        d.rounded_rectangle([int(w * 0.04), int(h * 0.48), int(w * 0.25), floor_y + 10], radius=8, fill=(56, 189, 248, 255), outline=INK, width=lw)
        d.rectangle([int(w * 0.03), int(h * 0.45), int(w * 0.26), int(h * 0.50)], fill=(180, 120, 68, 255), outline=INK, width=lw)
        d.rounded_rectangle([int(w * 0.08), int(h * 0.36), int(w * 0.18), int(h * 0.45)], radius=6, fill=(239, 68, 68, 255), outline=INK, width=lw)
        # Pegboard with colorful tools
        d.rounded_rectangle([int(w * 0.05), int(h * 0.13), int(w * 0.26), int(h * 0.33)], radius=8, fill=(249, 115, 22, 255), outline=INK, width=lw)
        for tx_p in (0.09, 0.14, 0.19, 0.23):
            d.line([int(w * tx_p), int(h * 0.17), int(w * tx_p), int(h * 0.29)], fill=(226, 232, 240, 255), width=max(4, lw + 2))
            d.ellipse([int(w * tx_p) - 6, int(h * 0.16), int(w * tx_p) + 6, int(h * 0.20)], fill=(250, 204, 21, 255), outline=INK, width=1)
        # Sunny garage window on right
        wx1, wy1, wx2, wy2 = int(w * 0.68), int(h * 0.14), int(w * 0.93), int(h * 0.44)
        d.rectangle([wx1, wy1, wx2, wy2], fill=(125, 211, 252, 255), outline=(59, 130, 246, 255), width=lw + 3)
        d.line([int((wx1 + wx2) / 2), wy1, int((wx1 + wx2) / 2), wy2], fill=(59, 130, 246, 255), width=lw)
        d.line([wx1, int((wy1 + wy2) / 2), wx2, int((wy1 + wy2) / 2)], fill=(59, 130, 246, 255), width=lw)
        d.ellipse([int(w * 0.84), int(h * 0.17), int(w * 0.90), int(h * 0.27)], fill=(253, 224, 71, 255))

    elif env_name == "city_lookout":
        hor_y = int(h * 0.72)
        _draw_sky_gradient(d, w, hor_y, (56, 164, 242), (254, 240, 138))
        d.ellipse([int(w * 0.78), int(h * 0.09), int(w * 0.89), int(h * 0.26)], fill=(253, 224, 71, 255), outline=INK, width=lw)
        for cx_c, cy_c, cw_c in ((0.12, 0.13, 0.16), (0.46, 0.11, 0.17)):
            px, py, pw = int(w * cx_c), int(h * cy_c), int(w * cw_c)
            ph = int(h * 0.08)
            d.ellipse([px, py, px + pw, py + ph], fill=(255, 255, 255, 235))
            d.ellipse([px + int(pw * 0.22), py - int(ph * 0.35), px + int(pw * 0.78), py + int(ph * 0.75)], fill=(255, 255, 255, 240))
        # Sunny distant city skyline below the lookout
        skyline_cols = [(99, 128, 174, 255), (124, 152, 196, 255), (84, 112, 158, 255), (140, 168, 206, 255)]
        for i, bx in enumerate([0.02, 0.13, 0.24, 0.36, 0.48, 0.60, 0.72, 0.83, 0.92]):
            x1, x2 = int(w * bx), int(w * (bx + 0.10))
            top_b = int(h * (0.34 + (i % 4) * 0.06))
            d.rectangle([x1, top_b, x2, hor_y], fill=skyline_cols[i % len(skyline_cols)], outline=INK, width=max(1, lw - 1))
            for wy in range(top_b + 14, int(h * 0.64), 24):
                d.rectangle([x1 + 8, wy, x2 - 8, wy + 10], fill=(254, 249, 195, 215))
        # Scenic lookout railing + stone terrace
        rail_y = int(h * 0.63)
        d.line([0, rail_y, w, rail_y], fill=(120, 74, 48, 255), width=max(6, lw + 4))
        for rx in range(int(w * 0.06), w, int(w * 0.12)):
            d.rectangle([rx - 5, rail_y, rx + 5, hor_y], fill=(146, 94, 58, 255), outline=INK, width=max(1, lw - 1))
        d.rectangle([0, hor_y, w, int(h * 0.76)], fill=(148, 163, 184, 255), outline=INK, width=lw)
        d.rectangle([0, int(h * 0.76), w, h], fill=(100, 116, 139, 255), outline=INK, width=lw)

    elif env_name == "mountains":
        hor_y = int(h * 0.72)
        if moody_rain:
            _draw_sky_gradient(d, w, hor_y, (56, 76, 104), (118, 140, 166))
        else:
            _draw_sky_gradient(d, w, hor_y, (72, 152, 232), (186, 228, 254))
            d.ellipse([int(w * 0.80), int(h * 0.08), int(w * 0.90), int(h * 0.24)], fill=(253, 224, 71, 255), outline=INK, width=lw)

        for cx_c, cy_c, cw_c in ((0.14, 0.14, 0.16), (0.48, 0.10, 0.18)):
            px, py, pw = int(w * cx_c), int(h * cy_c), int(w * cw_c)
            ph = int(h * 0.09)
            d.ellipse([px, py, px + pw, py + ph], fill=(255, 255, 255, 230))
            d.ellipse([px + int(pw * 0.22), py - int(ph * 0.35), px + int(pw * 0.78), py + int(ph * 0.75)], fill=(255, 255, 255, 235))

        far_peaks = [
            (-0.04, 0.72), (0.12, 0.24), (0.28, 0.56), (0.44, 0.18),
            (0.60, 0.52), (0.76, 0.21), (0.94, 0.50), (1.06, 0.32), (1.06, 0.72),
        ]
        d.polygon([(int(w * px), int(h * py)) for px, py in far_peaks], fill=(116, 144, 184, 255), outline=INK, width=lw)
        for pkx, pky, span in ((0.12, 0.24, 0.065), (0.44, 0.18, 0.075), (0.76, 0.21, 0.070)):
            d.polygon([
                (int(w * pkx), int(h * pky)),
                (int(w * (pkx - span)), int(h * (pky + 0.13))),
                (int(w * (pkx - span * 0.3)), int(h * (pky + 0.10))),
                (int(w * pkx), int(h * (pky + 0.14))),
                (int(w * (pkx + span * 0.35)), int(h * (pky + 0.10))),
                (int(w * (pkx + span)), int(h * (pky + 0.13))),
            ], fill=(248, 250, 252, 255), outline=INK, width=max(1, lw - 1))

        mid_peaks = [
            (-0.04, 0.72), (0.04, 0.44), (0.20, 0.62), (0.34, 0.38),
            (0.52, 0.64), (0.68, 0.40), (0.86, 0.60), (1.04, 0.42), (1.04, 0.72),
        ]
        d.polygon([(int(w * px), int(h * py)) for px, py in mid_peaks], fill=(64, 118, 112, 255), outline=INK, width=lw)

        d.chord([-int(w * 0.08), int(h * 0.57), int(w * 0.62), h], 180, 360, fill=(72, 162, 86, 255), outline=INK, width=lw)
        d.chord([int(w * 0.40), int(h * 0.59), int(w * 1.08), h], 180, 360, fill=(58, 144, 74, 255), outline=INK, width=lw)
        for tx, th in ((0.08, 0.22), (0.16, 0.18), (0.84, 0.20), (0.92, 0.24)):
            cx_t = int(w * tx)
            base_t = hor_y + 4
            top_t = int(h * (0.72 - th))
            d.rectangle([cx_t - 6, base_t - 22, cx_t + 6, base_t], fill=(120, 74, 48, 255), outline=INK, width=max(1, lw - 1))
            d.polygon([(cx_t, top_t), (cx_t - 30, base_t - 18), (cx_t + 30, base_t - 18)], fill=(22, 128, 66, 255), outline=INK, width=lw)
            d.polygon([(cx_t, top_t - 16), (cx_t - 22, base_t - 44), (cx_t + 22, base_t - 44)], fill=(34, 150, 76, 255), outline=INK, width=lw)

        d.rectangle([0, hor_y, w, int(h * 0.79)], fill=(74, 178, 92, 255), outline=INK, width=lw)
        d.rectangle([0, int(h * 0.79), w, h], fill=(51, 65, 85, 255), outline=INK, width=lw)
        for rx in range(int(w * 0.05), w, int(w * 0.18)):
            d.rectangle([rx, int(h * 0.88), rx + int(w * 0.09), int(h * 0.91)], fill=(250, 204, 21, 225))

    else:  # studio / space / stage_podcast
        floor_y = int(h * 0.77)
        if env_name == "space":
            _draw_sky_gradient(d, w, floor_y, (10, 14, 34), (24, 36, 68))
            d.rectangle([0, floor_y, w, h], fill=(30, 41, 59, 255), outline=INK, width=lw)
            d.ellipse([int(w * 0.72), int(h * 0.14), int(w * 0.88), int(h * 0.40)], fill=(245, 158, 11, 255), outline=INK, width=lw)
        elif env_name == "stage_podcast":
            _draw_sky_gradient(d, w, floor_y, (30, 41, 59), (49, 46, 129))
            d.rectangle([0, floor_y, w, h], fill=(17, 24, 39, 255), outline=INK, width=lw)
        else:
            acc = _hex_rgb(accent, 255)
            _draw_sky_gradient(d, w, floor_y, (248, 250, 252), (226, 232, 240))
            d.rectangle([0, floor_y, w, h], fill=_tint(acc, 1.35), outline=INK, width=lw)
            # Framed wall art + soft lamp + indoor plant for warm illustrated look
            d.rounded_rectangle([int(w * 0.10), int(h * 0.16), int(w * 0.28), int(h * 0.44)], radius=10, fill=(254, 243, 199, 255), outline=INK, width=lw)
            d.ellipse([int(w * 0.15), int(h * 0.24), int(w * 0.23), int(h * 0.36)], fill=_hex_rgb(accent), outline=INK, width=lw)
            d.rounded_rectangle([int(w * 0.72), int(h * 0.18), int(w * 0.90), int(h * 0.42)], radius=10, fill=(224, 242, 254, 255), outline=INK, width=lw)
            d.polygon([(int(w * 0.84), floor_y), (int(w * 0.92), floor_y), (int(w * 0.90), int(h * 0.64)), (int(w * 0.86), int(h * 0.64))], fill=(180, 96, 54, 255), outline=INK, width=lw)
            d.ellipse([int(w * 0.82), int(h * 0.48), int(w * 0.94), int(h * 0.67)], fill=(34, 150, 74, 255), outline=INK, width=lw)

    return bg, fg


def _paste_slot(canvas: Image.Image, slot_path: str | None, box: tuple[int, int, int, int]) -> bool:
    if not slot_path or not Path(slot_path).exists():
        return False
    try:
        im = Image.open(slot_path).convert("RGBA")
        tw = max(4, box[2] - box[0])
        th = max(4, box[3] - box[1])
        im = im.resize((tw, th), Image.Resampling.LANCZOS)
        canvas.alpha_composite(im, dest=(box[0], box[1]))
        return True
    except Exception:
        return False


def _draw_prop(d: ImageDraw.ImageDraw, prop: str, hx: int, hy: int, lw: int, fr: int, s: int) -> None:
    if prop == "coffee_cup":
        # Warm steaming chai kulhad / cup
        d.polygon([(hx - 11, hy - 14), (hx + 11, hy - 14), (hx + 8, hy + 6), (hx - 8, hy + 6)], fill=(194, 120, 68, 255), outline=INK, width=lw)
        d.ellipse([hx - 11, hy - 18, hx + 11, hy - 10], fill=(245, 222, 179, 255), outline=INK, width=max(1, lw - 1))
        so = int(math.sin(fr * 0.25) * 4)
        d.arc([hx - 6 + so, hy - 34, hx + 4 + so, hy - 18], 100, 280, fill=(255, 255, 255, 200), width=2)
    elif prop == "coin":
        d.ellipse([hx - 14, hy - 22, hx + 14, hy + 6], fill=(250, 204, 21, 255), outline=INK, width=lw)
        d.ellipse([hx - 9, hy - 17, hx + 9, hy + 1], fill=(254, 240, 138, 255), outline=(180, 120, 10, 255), width=max(1, lw - 1))
    elif prop == "rupee_note":
        d.rounded_rectangle([hx - 20, hy - 16, hx + 22, hy + 6], radius=4, fill=(134, 239, 172, 255), outline=INK, width=lw)
        d.ellipse([hx - 6, hy - 11, hx + 6, hy + 1], fill=(34, 197, 94, 255), outline=INK, width=1)
    elif prop == "umbrella":
        d.line([hx, hy, hx, hy - int(s * 0.78)], fill=INK, width=lw + 1)
        ux1, ux2 = hx - int(s * 0.42), hx + int(s * 0.42)
        uy1, uy2 = hy - int(s * 1.04), hy - int(s * 0.56)
        d.chord([ux1, uy1, ux2, uy2], 180, 360, fill=(37, 99, 235, 255), outline=INK, width=lw)
    elif prop == "megaphone":
        d.polygon([(hx, hy - 8), (hx + 30, hy - 22), (hx + 30, hy + 8)], fill=(239, 68, 68, 255), outline=INK, width=lw)
    elif prop == "trophy":
        d.polygon([(hx - 14, hy - 24), (hx + 14, hy - 24), (hx + 6, hy - 4), (hx - 6, hy - 4)], fill=(245, 158, 11, 255), outline=INK, width=lw)
    elif prop == "laptop":
        d.rounded_rectangle([hx - 24, hy - 18, hx + 24, hy + 6], radius=5, fill=(148, 163, 184, 255), outline=INK, width=lw)
    elif prop == "helmet":
        d.chord([hx - 22, hy - 22, hx + 22, hy + 10], 180, 360, fill=(245, 158, 11, 255), outline=INK, width=lw)
        d.rounded_rectangle([hx - 24, hy - 7, hx + 26, hy - 1], radius=3, fill=(239, 68, 68, 255), outline=INK, width=max(1, lw - 1))
        d.arc([hx - 14, hy - 18, hx + 14, hy - 4], 195, 345, fill=(255, 255, 255, 220), width=max(2, lw - 1))
    else:
        d.rounded_rectangle([hx - 11, hy - 20, hx + 11, hy + 4], radius=5, fill=(71, 85, 105, 255), outline=INK, width=lw)


def _draw_bicycle(
    d: ImageDraw.ImageDraw,
    bx: int,
    ground_y: int,
    s: int,
    lw: int,
    fr: int,
    spin_speed: float = 0.0,
    frame_color: tuple[int, int, int, int] = (239, 68, 68, 255),
) -> tuple[tuple[int, int], tuple[int, int], tuple[int, int]]:
    """Draw a detailed 2D cartoon bicycle and return (saddle_pos, handlebar_pos, crank_pos)."""
    wr = max(18, int(s * 0.29))
    rx, ry = bx - int(s * 0.44), ground_y - wr
    fx, fy = bx + int(s * 0.44), ground_y - wr
    kx, ky = bx - int(s * 0.04), ground_y - wr + int(s * 0.04)
    seat_top = (bx - int(s * 0.16), ground_y - wr - int(s * 0.30))
    head_top = (bx + int(s * 0.24), ground_y - wr - int(s * 0.33))
    head_bot = (bx + int(s * 0.29), ground_y - wr - int(s * 0.20))
    hbar_grip = (bx + int(s * 0.20), ground_y - wr - int(s * 0.46))

    # Ground shadows under tires
    d.ellipse([rx - wr, ground_y - int(s * 0.04), rx + wr, ground_y + int(s * 0.06)], fill=(15, 23, 42, 60))
    d.ellipse([fx - wr, ground_y - int(s * 0.04), fx + wr, ground_y + int(s * 0.06)], fill=(15, 23, 42, 60))

    # Wheels with tires, rims, and rotating spokes
    tire_w = max(5, int(s * 0.055))
    angle_off = fr * spin_speed
    for wx, wy in ((rx, ry), (fx, fy)):
        d.ellipse([wx - wr, wy - wr, wx + wr, wy + wr], outline=INK, width=tire_w + 4)
        d.ellipse([wx - wr + 2, wy - wr + 2, wx + wr - 2, wy + wr - 2], outline=(30, 41, 59, 255), width=tire_w)
        inner_r = max(8, wr - tire_w)
        d.ellipse([wx - inner_r, wy - inner_r, wx + inner_r, wy + inner_r], outline=(203, 213, 225, 255), width=max(2, lw))
        for sp in range(6):
            ang = angle_off + sp * (math.pi / 3.0)
            sx2 = wx + int(math.cos(ang) * inner_r)
            sy2 = wy + int(math.sin(ang) * inner_r)
            d.line([wx, wy, sx2, sy2], fill=(226, 232, 240, 230), width=max(1, lw - 1))
        hub_r = max(4, int(s * 0.04))
        d.ellipse([wx - hub_r, wy - hub_r, wx + hub_r, wy + hub_r], fill=(148, 163, 184, 255), outline=INK, width=max(1, lw - 1))

    # Chain loop from rear hub to chainring
    d.line([rx, ry - int(s * 0.04), kx, ky - int(s * 0.07)], fill=(51, 65, 85, 255), width=max(2, lw))
    d.line([rx, ry + int(s * 0.04), kx, ky + int(s * 0.07)], fill=(51, 65, 85, 255), width=max(2, lw))

    # Bicycle diamond frame (INK outline + colored tube)
    tube_w = max(5, int(s * 0.042))
    tubes = [
        ((rx, ry), (kx, ky)),
        ((rx, ry), seat_top),
        ((kx, ky), seat_top),
        ((kx, ky), head_bot),
        (seat_top, head_top),
        (head_top, head_bot),
        (head_bot, (fx, fy)),
    ]
    for p1, p2 in tubes:
        d.line([p1, p2], fill=INK, width=tube_w + lw * 2)
    for p1, p2 in tubes:
        d.line([p1, p2], fill=frame_color, width=tube_w)

    # Seat post + saddle
    saddle_y = seat_top[1] - int(s * 0.06)
    d.line([seat_top, (seat_top[0] - int(s * 0.02), saddle_y)], fill=(148, 163, 184, 255), width=max(4, lw + 1))
    d.rounded_rectangle(
        [seat_top[0] - int(s * 0.11), saddle_y - int(s * 0.04), seat_top[0] + int(s * 0.08), saddle_y + int(s * 0.03)],
        radius=6,
        fill=(30, 41, 59, 255),
        outline=INK,
        width=max(2, lw),
    )

    # Stem + handlebars
    d.line([head_top, hbar_grip], fill=INK, width=max(5, lw + 3))
    d.line([head_top, hbar_grip], fill=(203, 213, 225, 255), width=max(3, lw + 1))
    d.line([hbar_grip[0] - int(s * 0.06), hbar_grip[1], hbar_grip[0] + int(s * 0.04), hbar_grip[1]], fill=INK, width=max(6, lw + 3))

    # Chainring gear + spinning crank
    gear_r = max(8, int(s * 0.085))
    d.ellipse([kx - gear_r, ky - gear_r, kx + gear_r, ky + gear_r], fill=(203, 213, 225, 255), outline=INK, width=max(2, lw))
    cr_len = int(s * 0.11)
    px_f = kx + int(math.cos(angle_off) * cr_len)
    py_f = ky + int(math.sin(angle_off) * cr_len)
    d.line([kx, ky, px_f, py_f], fill=INK, width=max(4, lw + 1))
    d.rounded_rectangle([px_f - int(s * 0.04), py_f - 3, px_f + int(s * 0.04), py_f + 4], radius=2, fill=(30, 41, 59, 255), outline=INK, width=1)

    return (seat_top[0] - int(s * 0.02), saddle_y), hbar_grip, (kx, ky)


def _draw_cycling_helmet(
    d: ImageDraw.ImageDraw,
    hx1: int,
    hy1: int,
    hx2: int,
    hcy: int,
    s: int,
    lw: int,
    helmet_color: tuple[int, int, int, int] = (245, 158, 11, 255),
) -> None:
    """Draw a snug cycling helmet with visor, vents, and chin strap over the character's head."""
    # Chin strap curving beneath the chin
    d.arc([hx1 + int(s * 0.08), hcy - int(s * 0.30), hx2 - int(s * 0.08), hcy + int(s * 0.09)], 20, 160, fill=INK, width=max(2, lw))
    # Main aerodynamic helmet dome
    pad_x = int(s * 0.07)
    d.chord([hx1 - pad_x, hy1 - int(s * 0.18), hx2 + pad_x, hy1 + int(s * 0.42)], 180, 360, fill=helmet_color, outline=INK, width=lw)
    # Racing stripe & highlight
    d.arc([hx1 + int(s * 0.06), hy1 - int(s * 0.12), hx2 - int(s * 0.06), hy1 + int(s * 0.26)], 195, 340, fill=_tint(helmet_color, 1.45), width=max(3, lw + 1))
    # Vent cutouts
    for vx in (-0.16, 0.0, 0.16):
        cx_v = (hx1 + hx2) // 2 + int(vx * s)
        d.rounded_rectangle([cx_v - int(s * 0.04), hy1 - int(s * 0.06), cx_v + int(s * 0.04), hy1 + int(s * 0.03)], radius=3, fill=(30, 41, 59, 255), outline=INK, width=1)
    # Front brim / visor peak
    d.rounded_rectangle([hx1 - pad_x - int(s * 0.02), hy1 + int(s * 0.16), hx2 + pad_x + int(s * 0.08), hy1 + int(s * 0.24)], radius=4, fill=_shade(helmet_color, 0.80), outline=INK, width=lw)


def _draw_arm(
    d: ImageDraw.ImageDraw,
    side: str,
    sx: int,
    sy: int,
    action: str,
    s: int,
    lw: int,
    shirt: tuple[int, int, int, int],
    skin: tuple[int, int, int, int],
    fr: int,
    prop: str,
    draw_prop_on_arm: bool = True,
) -> None:
    sign = -1 if side == "L" else 1
    arm_w = max(8, int(s * 0.115))
    hand_r = max(7, int(s * 0.088))
    phase = math.sin(fr * 0.28 + (0.0 if side == "L" else 1.4))

    def limb(pts: list[tuple[int, int]], draw_hand: bool = True):
        d.line(pts, fill=INK, width=arm_w + lw * 2, joint="curve")
        d.line(pts, fill=_shade(shirt, 0.94), width=arm_w, joint="curve")
        # Wrist cuff ring
        ex, ey = pts[-1]
        if draw_hand:
            d.ellipse([ex - hand_r, ey - hand_r, ex + hand_r, ey + hand_r], fill=skin, outline=INK, width=lw)
            # Thumb silhouette for natural cartoon hand
            tx0, tx1 = sorted([ex - sign * int(hand_r * 0.9), ex - sign * int(hand_r * 0.1)])
            d.ellipse([tx0, ey - int(hand_r * 0.6), tx1, ey + int(hand_r * 0.2)], fill=skin, outline=INK, width=max(1, lw - 1))

    if action == "wave":
        ex, ey = sx + sign * int(s * 0.16), sy - int(s * 0.02)
        hx, hy = sx + sign * int(s * 0.26) + int(phase * s * 0.06), sy - int(s * 0.28) + int(abs(phase) * s * 0.05)
        limb([(sx, sy), (ex, ey), (hx, hy)])
    elif action == "point_out":
        ex, ey = sx + sign * int(s * 0.18), sy + int(s * 0.04)
        hx, hy = sx + sign * int(s * 0.38), sy - int(s * 0.04) + int(phase * s * 0.04)
        limb([(sx, sy), (ex, ey), (hx, hy)])
    elif action == "point_up":
        ex, ey = sx + sign * int(s * 0.14), sy - int(s * 0.10)
        hx, hy = sx + sign * int(s * 0.20), sy - int(s * 0.34) + int(phase * s * 0.04)
        limb([(sx, sy), (ex, ey), (hx, hy)])
    elif action == "on_hip":
        ex, ey = sx + sign * int(s * 0.21), sy + int(s * 0.13)
        hx, hy = sx + sign * int(s * 0.03), sy + int(s * 0.26)
        limb([(sx, sy), (ex, ey), (hx, hy)])
    elif action == "crossed":
        ex, ey = sx + sign * int(s * 0.12), sy + int(s * 0.14)
        hx, hy = sx - sign * int(s * 0.16), sy + int(s * 0.18)
        limb([(sx, sy), (ex, ey), (hx, hy)], draw_hand=False)
    elif action == "on_head":
        ex, ey = sx + sign * int(s * 0.24), sy - int(s * 0.18)
        hx, hy = sx + sign * int(s * 0.10), sy - int(s * 0.42) + int(phase * s * 0.02)
        limb([(sx, sy), (ex, ey), (hx, hy)])
    elif action == "rest_on_table":
        ex, ey = sx + sign * int(s * 0.14), sy + int(s * 0.14)
        hx, hy = sx + sign * int(s * 0.05), sy + int(s * 0.22)
        limb([(sx, sy), (ex, ey), (hx, hy)])
    elif action == "hold_prop":
        hx, hy = sx + sign * int(s * 0.12), sy + int(s * 0.08)
        limb([(sx, sy), (sx + sign * int(s * 0.16), sy + int(s * 0.16)), (hx, hy)])
        if draw_prop_on_arm and prop != "none":
            _draw_prop(d, prop, hx, hy, lw, fr, s)
    elif action == "thumbs_up":
        ex, ey = sx + sign * int(s * 0.18), sy + int(s * 0.02)
        hx, hy = sx + sign * int(s * 0.28), sy - int(s * 0.14) + int(phase * s * 0.02)
        limb([(sx, sy), (ex, ey), (hx, hy)], draw_hand=False)
        # Fist palm + finger creases
        d.rounded_rectangle([hx - hand_r, hy - int(hand_r * 0.85), hx + hand_r, hy + int(hand_r * 0.85)], radius=5, fill=skin, outline=INK, width=lw)
        for fy in (-0.28, 0.25):
            fx0, fx1 = sorted([hx - sign * int(hand_r * 0.2), hx + sign * int(hand_r * 0.85)])
            d.line([fx0, hy + int(hand_r * fy), fx1, hy + int(hand_r * fy)], fill=INK, width=max(1, lw - 1))
        # Thumb clearly extending upward from the inner (body-facing) side of the fist
        tx0, tx1 = sorted([hx - sign * int(hand_r * 0.95), hx - sign * int(hand_r * 0.22)])
        d.rounded_rectangle([tx0, hy - int(hand_r * 1.95), tx1, hy - int(hand_r * 0.45)], radius=4, fill=skin, outline=INK, width=lw)
    else:
        hx, hy = sx + sign * int(s * 0.08), sy + int(s * 0.28) + int(phase * s * 0.02)
        limb([(sx, sy), (hx, hy)])


def _resolve_body_actions(scene: SceneSpec) -> tuple[str, str, str, str, str]:
    mood = scene.character_mood
    pose = scene.pose

    head_act = scene.head_action
    if head_act == "auto":
        if mood == "shocked":
            head_act = "shake_no"
        elif mood == "excited":
            head_act = "excited_bob"
        elif mood in ("thinking", "sad"):
            head_act = "tilt_curious"
        else:
            head_act = "nod_yes"

    torso_act = scene.torso_posture
    if torso_act == "auto":
        if mood == "shocked":
            torso_act = "lean_forward"
        elif mood == "excited":
            torso_act = "bounce"
        elif mood in ("thinking", "sad"):
            torso_act = "slouch"
        else:
            torso_act = "upright"

    legs_act = scene.legs_action
    if legs_act == "auto":
        legs_act = pose if pose != "standing" else ("jump" if mood == "excited" else "standing")

    def _pick_arm(val: str, default_val: str) -> str:
        return default_val if val == "auto" else val

    if pose == "sitting_bed":
        def_l, def_r = "hold_prop", "hold_prop"
    elif pose == "sitting_chair":
        def_l, def_r = "rest_on_table", ("point_out" if mood == "explaining" else "rest_on_table")
    elif mood == "shocked":
        def_l, def_r = "on_head", "on_head"
    elif mood == "excited":
        def_l, def_r = "point_up", "point_up"
    elif mood == "sad":
        def_l, def_r = "relaxed", "relaxed"
    elif mood == "thinking":
        def_l, def_r = "on_hip", "point_up"
    else:
        def_l, def_r = "on_hip", "point_out"

    return head_act, torso_act, _pick_arm(scene.left_arm_action, def_l), _pick_arm(scene.right_arm_action, def_r), legs_act


def _draw_cartoon_character(
    canvas: Image.Image,
    cx: int,
    cy: int,
    scale_px: int,
    scene: SceneSpec,
    fr: int,
    fps: int,
    viseme: str,
    char_pack: Optional[CharacterPack],
    is_partner: bool = False,
) -> None:
    d = ImageDraw.Draw(canvas)
    lw = max(2, int(scale_px * 0.025))
    slots = {} if is_partner else (char_pack.slots if char_pack else {})

    if is_partner:
        role = scene.partner_role
        if role == "elder":
            shirt = (217, 119, 6, 255)
            hair = (212, 212, 216, 255)
            skin = (232, 182, 146, 255)
            hair_style = "elder"
        elif role == "student":
            shirt = (16, 185, 129, 255)
            hair = (41, 37, 36, 255)
            skin = (242, 194, 160, 255)
            hair_style = "messy"
        elif role == "shopkeeper":
            shirt = (180, 83, 9, 255)
            hair = (161, 161, 170, 255)
            skin = (224, 172, 136, 255)
            hair_style = "elder"
        else:
            shirt = _hex_rgb(scene.partner_shirt_color)
            hair = (88, 28, 135, 255)
            skin = (245, 198, 165, 255)
            hair_style = "curly"
        mood = scene.partner_mood
        is_speaking = scene.speaker_turn in ("B", "both")
        head_act = "nod_yes" if is_speaking else "idle_bob"
        torso_act = "upright"
        l_arm = "point_out" if is_speaking else "on_hip"
        r_arm = "relaxed"
        legs_act = "sitting_chair" if scene.pose == "sitting_chair" else "standing"
        eye_state = "teary" if mood == "sad" else ("normal" if mood != "thinking" else "half_lidded")
        mouth_mode = "warm_smile" if not is_speaking and mood == "warm" else ("sad_frown" if mood == "sad" else "auto_lipsync")
        cur_viseme = viseme if is_speaking else "X"
        cur_prop = "none"
    else:
        shirt = _hex_rgb(char_pack.shirt_color if char_pack else scene.character_shirt_color)
        hair = _hex_rgb(char_pack.hair_color if char_pack else scene.character_hair_color)
        skin = _hex_rgb(char_pack.skin_color if char_pack else "#F5C6A5")
        hair_style = char_pack.hair_style if char_pack else "messy"
        mood = scene.character_mood
        is_speaking = scene.speaker_turn in ("A", "both")
        head_act, torso_act, l_arm, r_arm, legs_act = _resolve_body_actions(scene)
        eye_state = scene.eye_state
        mouth_mode = scene.mouth_mode
        cur_viseme = viseme if is_speaking else "X"
        cur_prop = scene.prop

    s = scale_px

    # Torso & Jump offsets
    body_dx, body_dy = 0, 0
    if torso_act == "lean_forward":
        body_dx = int(s * 0.05) * (-1 if is_partner else 1)
        body_dy = int(s * 0.03)
    elif torso_act == "slouch":
        body_dy = int(s * 0.06)
    elif torso_act == "bounce":
        body_dy = -int(abs(math.sin(fr * 0.30)) * s * 0.08)

    if legs_act == "jump":
        body_dy -= int(abs(math.sin(fr * 0.28)) * s * 0.12)
    elif legs_act == "walk_cycle":
        body_dy -= int(abs(math.sin(fr * 0.34)) * s * 0.04)

    is_riding = not is_partner and scene.pose == "riding_bike"
    if is_riding:
        # Draw bicycle on the ground plane beneath the seated rider
        ground_y = cy + int(s * 0.88)
        saddle_pt, hbar_pt, crank_pt = _draw_bicycle(
            d,
            bx=cx,
            ground_y=ground_y,
            s=s,
            lw=lw,
            fr=fr,
            spin_speed=0.35,
            frame_color=(239, 68, 68, 255),
        )
        # Align torso hips right onto the saddle with subtle pedaling bounce
        body_dx = (saddle_pt[0] - cx) + int(s * 0.04)
        body_dy = (saddle_pt[1] - (cy + int(s * 0.42))) + int(math.sin(fr * 0.35) * s * 0.015)

    tx = cx + body_dx
    ty = cy + body_dy

    # Ground contact shadow so characters never look floating
    if not legs_act.startswith("sitting") and not is_riding:
        d.ellipse([cx - int(s * 0.34), cy + int(s * 0.80), cx + int(s * 0.34), cy + int(s * 0.94)], fill=(15, 23, 42, 55))

    # Legs / Lower Body + Shoes
    body_slot = "body_sitting" if legs_act.startswith("sitting") else "body_standing"
    if is_riding:
        pants = (30, 41, 59, 255)
        shoes = (241, 245, 249, 255)
        ang = fr * 0.35
        cr_len = int(s * 0.11)
        hip_x, hip_y = tx - int(s * 0.04), ty + int(s * 0.40)
        leg_w = max(8, int(s * 0.14))
        for phase_off in (math.pi, 0.0):
            px_p = crank_pt[0] + int(math.cos(ang + phase_off) * cr_len)
            py_p = crank_pt[1] + int(math.sin(ang + phase_off) * cr_len)
            knee_x = int((hip_x + px_p) * 0.5) + int(s * 0.11)
            knee_y = int((hip_y + py_p) * 0.5) - int(s * 0.05)
            d.line([(hip_x, hip_y), (knee_x, knee_y), (px_p, py_p)], fill=INK, width=leg_w + lw * 2, joint="curve")
            d.line([(hip_x, hip_y), (knee_x, knee_y), (px_p, py_p)], fill=pants, width=leg_w, joint="curve")
            d.rounded_rectangle([px_p - int(s * 0.06), py_p - int(s * 0.04), px_p + int(s * 0.10), py_p + int(s * 0.05)], radius=5, fill=shoes, outline=INK, width=lw)

        d.rounded_rectangle([tx - int(s * 0.24), ty + int(s * 0.02), tx + int(s * 0.24), ty + int(s * 0.46)], radius=18, fill=shirt, outline=INK, width=lw)
        d.chord([tx - int(s * 0.15), ty - int(s * 0.02), tx + int(s * 0.15), ty + int(s * 0.12)], 0, 180, fill=_tint(shirt, 1.25), outline=INK, width=max(1, lw - 1))
        d.rectangle([tx - int(s * 0.08), ty - int(s * 0.08), tx + int(s * 0.08), ty + int(s * 0.04)], fill=_shade(skin, 0.90), outline=INK, width=max(1, lw - 1))

        # Left arm grips handlebar (unless overridden to wave/point_up), right arm grips handlebar or gestures
        arm_w = max(8, int(s * 0.11))
        hand_r = max(7, int(s * 0.085))
        l_sx, l_sy = tx + int(s * 0.10), ty + int(s * 0.14)
        l_ex, l_ey = int((l_sx + hbar_pt[0]) * 0.5), int((l_sy + hbar_pt[1]) * 0.5) + int(s * 0.04)
        d.line([(l_sx, l_sy), (l_ex, l_ey), hbar_pt], fill=INK, width=arm_w + lw * 2, joint="curve")
        d.line([(l_sx, l_sy), (l_ex, l_ey), hbar_pt], fill=_shade(shirt, 0.94), width=arm_w, joint="curve")
        d.ellipse([hbar_pt[0] - hand_r, hbar_pt[1] - hand_r, hbar_pt[0] + hand_r, hbar_pt[1] + hand_r], fill=skin, outline=INK, width=lw)
        if scene.right_arm_action in ("wave", "point_up", "point_out", "thumbs_up"):
            _draw_arm(d, "R", tx + int(s * 0.22), ty + int(s * 0.14), r_arm, s, lw, shirt, skin, fr, cur_prop, draw_prop_on_arm=False)
        else:
            r_sx, r_sy = tx + int(s * 0.20), ty + int(s * 0.14)
            r_ex, r_ey = int((r_sx + hbar_pt[0]) * 0.5) + int(s * 0.03), int((r_sy + hbar_pt[1]) * 0.5) + int(s * 0.05)
            d.line([(r_sx, r_sy), (r_ex, r_ey), hbar_pt], fill=INK, width=arm_w + lw * 2, joint="curve")
            d.line([(r_sx, r_sy), (r_ex, r_ey), hbar_pt], fill=_shade(shirt, 0.94), width=arm_w, joint="curve")
            d.ellipse([hbar_pt[0] - hand_r, hbar_pt[1] - hand_r, hbar_pt[0] + hand_r, hbar_pt[1] + hand_r], fill=skin, outline=INK, width=lw)
    elif not _paste_slot(canvas, slots.get(body_slot), (tx - int(s * 0.55), ty - int(s * 0.25), tx + int(s * 0.55), ty + int(s * 0.95))):
        pants = (30, 41, 59, 255)
        shoes = (241, 245, 249, 255)
        if legs_act == "sitting_bed":
            d.rounded_rectangle([tx - int(s * 0.28), ty + int(s * 0.05), tx + int(s * 0.28), ty + int(s * 0.45)], radius=18, fill=shirt, outline=INK, width=lw)
            d.rounded_rectangle([tx - int(s * 0.30), ty + int(s * 0.38), tx + int(s * 0.30), ty + int(s * 0.58)], radius=14, fill=(51, 65, 85, 255), outline=INK, width=lw)
        elif legs_act == "sitting_chair":
            d.rounded_rectangle([tx - int(s * 0.30), ty + int(s * 0.02), tx + int(s * 0.30), ty + int(s * 0.54)], radius=20, fill=shirt, outline=INK, width=lw)
        elif legs_act == "walk_cycle":
            stride = int(math.sin(fr * 0.34) * s * 0.12)
            for lx, off in ((-int(s * 0.14), stride), (int(s * 0.14), -stride)):
                d.rounded_rectangle([tx + lx - int(s * 0.09) + off, ty + int(s * 0.40), tx + lx + int(s * 0.09) + off, ty + int(s * 0.82)], radius=8, fill=pants, outline=INK, width=lw)
                d.rounded_rectangle([tx + lx - int(s * 0.11) + off, ty + int(s * 0.77), tx + lx + int(s * 0.13) + off, ty + int(s * 0.88)], radius=6, fill=shoes, outline=INK, width=lw)
            d.rounded_rectangle([tx - int(s * 0.28), ty + int(s * 0.02), tx + int(s * 0.28), ty + int(s * 0.48)], radius=20, fill=shirt, outline=INK, width=lw)
        else:
            for lx in (-int(s * 0.14), int(s * 0.14)):
                d.rounded_rectangle([tx + lx - int(s * 0.09), ty + int(s * 0.40), tx + lx + int(s * 0.09), ty + int(s * 0.82)], radius=8, fill=pants, outline=INK, width=lw)
                d.rounded_rectangle([tx + lx - int(s * 0.11), ty + int(s * 0.77), tx + lx + int(s * 0.13), ty + int(s * 0.88)], radius=6, fill=shoes, outline=INK, width=lw)
            d.rounded_rectangle([tx - int(s * 0.28), ty + int(s * 0.02), tx + int(s * 0.28), ty + int(s * 0.48)], radius=20, fill=shirt, outline=INK, width=lw)

        # Shirt cel-shading highlight + neck collar
        d.chord([tx - int(s * 0.16), ty - int(s * 0.02), tx + int(s * 0.16), ty + int(s * 0.12)], 0, 180, fill=_tint(shirt, 1.25), outline=INK, width=max(1, lw - 1))
        d.rectangle([tx - int(s * 0.08), ty - int(s * 0.08), tx + int(s * 0.08), ty + int(s * 0.04)], fill=_shade(skin, 0.90), outline=INK, width=max(1, lw - 1))

        # Left & Right Arms
        _draw_arm(d, "L", tx - int(s * 0.26), ty + int(s * 0.14), l_arm, s, lw, shirt, skin, fr, cur_prop, draw_prop_on_arm=(cur_prop == "phone"))
        _draw_arm(d, "R", tx + int(s * 0.26), ty + int(s * 0.14), r_arm, s, lw, shirt, skin, fr, cur_prop, draw_prop_on_arm=(cur_prop != "bike"))

    # Head Motion Offsets
    h_dx, h_dy = body_dx, body_dy
    if head_act == "nod_yes":
        h_dy += int(math.sin(fr * 0.35 + (1.0 if is_partner else 0.0)) * s * 0.032)
    elif head_act == "shake_no":
        h_dx += int(math.sin(fr * 0.45) * s * 0.045)
    elif head_act == "tilt_curious":
        h_dx += int(s * 0.03)
        h_dy -= int(s * 0.02)
    elif head_act == "excited_bob":
        h_dy -= int(abs(math.sin(fr * 0.45)) * s * 0.05)
    else:
        h_dy += int(math.sin(fr * 0.16 + (0.8 if is_partner else 0.0)) * s * 0.015)

    hcx = cx + h_dx
    hcy = cy + h_dy

    hx1, hy1, hx2, hy2 = hcx - int(s * 0.40), hcy - int(s * 0.72), hcx + int(s * 0.40), hcy + int(s * 0.06)
    if not _paste_slot(canvas, slots.get("head_base"), (hx1, hy1, hx2, hy2)):
        # Ears on both sides
        d.ellipse([hx1 - int(s * 0.08), hcy - int(s * 0.40), hx1 + int(s * 0.06), hcy - int(s * 0.24)], fill=_shade(skin, 0.94), outline=INK, width=lw)
        d.ellipse([hx2 - int(s * 0.06), hcy - int(s * 0.40), hx2 + int(s * 0.08), hcy - int(s * 0.24)], fill=_shade(skin, 0.94), outline=INK, width=lw)
        d.rounded_rectangle([hx1, hy1, hx2, hy2], radius=int(s * 0.35), fill=skin, outline=INK, width=lw)
        # Subtle warm blush on cheeks
        d.ellipse([hcx - int(s * 0.28), hcy - int(s * 0.22), hcx - int(s * 0.14), hcy - int(s * 0.14)], fill=(244, 114, 182, 65))
        d.ellipse([hcx + int(s * 0.14), hcy - int(s * 0.22), hcx + int(s * 0.28), hcy - int(s * 0.14)], fill=(244, 114, 182, 65))

    if not _paste_slot(canvas, slots.get("hair_front"), (hx1 - int(s * 0.12), hy1 - int(s * 0.25), hx2 + int(s * 0.12), hy1 + int(s * 0.45))):
        if hair_style == "curly":
            for ox, oy, r in [(-0.28, -0.58, 0.22), (0.0, -0.68, 0.26), (0.28, -0.58, 0.22), (-0.36, -0.42, 0.16), (0.36, -0.42, 0.16)]:
                d.ellipse([hcx + int((ox - r) * s), hcy + int((oy - r) * s), hcx + int((ox + r) * s), hcy + int((oy + r) * s)], fill=hair, outline=INK, width=lw)
        elif hair_style == "elder":
            # Side-parted silver hair + glasses + mustache
            d.chord([hx1 - 2, hy1 - int(s * 0.05), hx2 + 2, hy1 + int(s * 0.32)], 180, 360, fill=hair, outline=INK, width=lw)
            d.chord([hcx - int(s * 0.16), hcy - int(s * 0.22), hcx + int(s * 0.16), hcy - int(s * 0.10)], 180, 360, fill=hair, outline=INK, width=max(1, lw - 1))
        else:
            d.chord([hx1 - 4, hy1 - int(s * 0.07), hx2 + 4, hy1 + int(s * 0.46)], 180, 360, fill=hair, outline=INK, width=lw)
            for bx in (-0.22, -0.02, 0.18):
                d.polygon([(hcx + int(bx * s), hy1 + int(s * 0.17)), (hcx + int((bx + 0.12) * s), hy1 + int(s * 0.17)), (hcx + int((bx + 0.06) * s), hy1 + int(s * 0.31))], fill=hair, outline=INK, width=max(2, lw - 1))
            # Hair shine streak
            d.arc([hx1 + int(s * 0.14), hy1 + int(s * 0.04), hx2 - int(s * 0.14), hy1 + int(s * 0.22)], 195, 295, fill=_tint(hair, 1.35), width=max(2, lw))

    if not is_partner and getattr(scene, "has_helmet", False):
        _draw_cycling_helmet(d, hx1, hy1, hx2, hcy, s, lw)

    # Eyes (including wink, sad, teary & white specular highlights!)
    is_blink = (fr % max(24, int(fps * 2.6))) in (0, 1)
    eye_key = "eyes_blink" if is_blink else f"eyes_{eye_state}"
    if not _paste_slot(canvas, slots.get(eye_key), (hcx - int(s * 0.36), hcy - int(s * 0.50), hcx + int(s * 0.36), hcy - int(s * 0.22))):
        ey = hcy - int(s * 0.36)
        look_shift = int(s * 0.02) * (-1 if is_partner else (1 if scene.show_partner else 0))
        for idx_e, ex in enumerate((hcx - int(s * 0.15), hcx + int(s * 0.15))):
            if is_blink or (eye_state == "wink" and idx_e == 1):
                d.line([ex - int(s * 0.09), ey, ex + int(s * 0.09), ey], fill=INK, width=lw + 1)
            elif eye_state == "half_lidded":
                d.ellipse([ex - int(s * 0.10), ey - int(s * 0.045), ex + int(s * 0.10), ey + int(s * 0.055)], fill=(255, 255, 255, 255), outline=INK, width=lw)
                d.ellipse([ex - int(s * 0.035) + look_shift, ey - int(s * 0.02), ex + int(s * 0.035) + look_shift, ey + int(s * 0.04)], fill=INK)
            elif eye_state == "wide":
                d.ellipse([ex - int(s * 0.11), ey - int(s * 0.10), ex + int(s * 0.11), ey + int(s * 0.10)], fill=(255, 255, 255, 255), outline=INK, width=lw)
                d.ellipse([ex - int(s * 0.038) + look_shift, ey - int(s * 0.038), ex + int(s * 0.038) + look_shift, ey + int(s * 0.038)], fill=INK)
                d.ellipse([ex - int(s * 0.022) + look_shift, ey - int(s * 0.032), ex + look_shift, ey - int(s * 0.010)], fill=(255, 255, 255, 255))
            else:
                d.ellipse([ex - int(s * 0.10), ey - int(s * 0.08), ex + int(s * 0.10), ey + int(s * 0.08)], fill=(255, 255, 255, 255), outline=INK, width=lw)
                d.ellipse([ex - int(s * 0.042) + look_shift, ey - int(s * 0.042), ex + int(s * 0.042) + look_shift, ey + int(s * 0.042)], fill=INK)
                # Bright specular catchlight!
                d.ellipse([ex - int(s * 0.025) + look_shift, ey - int(s * 0.035), ex + look_shift, ey - int(s * 0.010)], fill=(255, 255, 255, 255))
                if eye_state == "teary":
                    d.chord([ex - int(s * 0.09), ey + int(s * 0.02), ex + int(s * 0.09), ey + int(s * 0.10)], 0, 180, fill=(125, 211, 252, 230))
                    d.ellipse([ex + int(s * 0.02), ey + int(s * 0.06), ex + int(s * 0.08), ey + int(s * 0.12)], fill=(56, 189, 248, 255), outline=INK, width=1)

        if hair_style == "elder":
            for ex in (hcx - int(s * 0.15), hcx + int(s * 0.15)):
                d.ellipse([ex - int(s * 0.12), ey - int(s * 0.10), ex + int(s * 0.12), ey + int(s * 0.10)], outline=(71, 85, 105, 255), width=max(2, lw - 1))
            d.line([hcx - int(s * 0.03), ey, hcx + int(s * 0.03), ey], fill=(71, 85, 105, 255), width=max(2, lw - 1))

        by = hcy - int(s * 0.50)
        if eye_state == "angry":
            d.line([hcx - int(s * 0.25), by - int(s * 0.04), hcx - int(s * 0.06), by + int(s * 0.04)], fill=INK, width=lw + 1)
            d.line([hcx + int(s * 0.06), by + int(s * 0.04), hcx + int(s * 0.25), by - int(s * 0.04)], fill=INK, width=lw + 1)
        elif eye_state in ("sad", "teary"):
            d.line([hcx - int(s * 0.25), by + int(s * 0.04), hcx - int(s * 0.06), by - int(s * 0.04)], fill=INK, width=lw + 1)
            d.line([hcx + int(s * 0.06), by - int(s * 0.04), hcx + int(s * 0.25), by + int(s * 0.04)], fill=INK, width=lw + 1)
        elif eye_state == "wide":
            d.arc([hcx - int(s * 0.26), by - int(s * 0.09), hcx - int(s * 0.05), by], 180, 360, fill=INK, width=lw + 1)
            d.arc([hcx + int(s * 0.05), by - int(s * 0.09), hcx + int(s * 0.26), by], 180, 360, fill=INK, width=lw + 1)
        else:
            d.line([hcx - int(s * 0.24), by, hcx - int(s * 0.06), by], fill=INK, width=lw + 1)
            d.line([hcx + int(s * 0.06), by, hcx + int(s * 0.24), by], fill=INK, width=lw + 1)

    # Mouth (warm_smile, sad_frown, toothy_grin, shocked_o, auto_lipsync)
    my = hcy - int(s * 0.14)
    if mouth_mode == "toothy_grin" or (mouth_mode == "auto_lipsync" and mood == "excited" and cur_viseme in ("C", "D", "B")):
        d.rounded_rectangle([hcx - int(s * 0.22), my - int(s * 0.05), hcx + int(s * 0.22), my + int(s * 0.07)], radius=10, fill=(255, 255, 255, 255), outline=INK, width=lw)
        d.line([hcx - int(s * 0.20), my + int(s * 0.01), hcx + int(s * 0.20), my + int(s * 0.01)], fill=INK, width=max(1, lw - 1))
    elif mouth_mode == "warm_smile" or (mouth_mode == "auto_lipsync" and mood == "warm" and cur_viseme in ("X", "A")):
        d.arc([hcx - int(s * 0.13), my - int(s * 0.08), hcx + int(s * 0.13), my + int(s * 0.06)], 15, 165, fill=INK, width=lw + 1)
    elif mouth_mode == "sad_frown" or (mouth_mode == "auto_lipsync" and mood == "sad" and cur_viseme in ("X", "A")):
        d.arc([hcx - int(s * 0.12), my - int(s * 0.01), hcx + int(s * 0.12), my + int(s * 0.11)], 195, 345, fill=INK, width=lw + 1)
    elif mouth_mode == "flat_bored" or (mouth_mode == "auto_lipsync" and cur_viseme in ("X", "A")):
        d.line([hcx - int(s * 0.11), my, hcx + int(s * 0.11), my], fill=INK, width=lw + 1)
    elif mouth_mode == "shocked_o" or cur_viseme in ("D", "E"):
        d.ellipse([hcx - int(s * 0.12), my - int(s * 0.08), hcx + int(s * 0.12), my + int(s * 0.09)], fill=(120, 28, 32, 255), outline=INK, width=lw)
        d.chord([hcx - int(s * 0.08), my + int(s * 0.01), hcx + int(s * 0.08), my + int(s * 0.09)], 180, 360, fill=(244, 114, 132, 255))
    else:
        d.rounded_rectangle([hcx - int(s * 0.13), my - int(s * 0.045), hcx + int(s * 0.13), my + int(s * 0.055)], radius=8, fill=(120, 28, 32, 255), outline=INK, width=lw)


def _draw_speech_bubble(frame: Image.Image, text: str, speaker_turn: str, w: int, h: int, font) -> None:
    clean = (text or "").strip()
    if not clean:
        return
    d = ImageDraw.Draw(frame)
    lw = max(2, int(w * 0.0024))
    # Wrap cleanly into max 2 lines
    words = clean.split()
    lines: list[str] = []
    cur = ""
    for wd in words:
        cand = (cur + " " + wd).strip()
        if len(cand) <= 32:
            cur = cand
        else:
            lines.append(cur)
            cur = wd
            if len(lines) == 2:
                break
    if cur and len(lines) < 2:
        lines.append(cur)
    if not lines:
        return

    bw = int(w * 0.44)
    bh = int(h * (0.14 if len(lines) == 1 else 0.19))
    bx1 = int(w * 0.48) if speaker_turn == "B" else int(w * 0.08)
    by1 = int(h * 0.07)
    bx2, by2 = bx1 + bw, by1 + bh

    d.rounded_rectangle([bx1 + 4, by1 + 5, bx2 + 4, by2 + 5], radius=18, fill=(15, 23, 42, 70))
    d.rounded_rectangle([bx1, by1, bx2, by2], radius=18, fill=(255, 255, 255, 245), outline=INK, width=lw)
    tx_tip = int(w * 0.64) if speaker_turn == "B" else int(w * 0.34)
    d.polygon([(tx_tip - 12, by2 - 2), (tx_tip + 14, by2 - 2), (tx_tip, by2 + 20)], fill=(255, 255, 255, 245), outline=INK, width=lw)

    y_txt = by1 + int(bh * 0.22)
    for ln in lines:
        d.text((bx1 + 20, y_txt), ln, font=font, fill=INK)
        y_txt += int(bh * 0.40)


def _apply_comic_fx(frame: Image.Image, comic_fx: str, fr_idx: int, cx: int, cy: int, s: int) -> None:
    if comic_fx == "none":
        return
    d = ImageDraw.Draw(frame)
    w, h = frame.size
    if comic_fx == "rain":
        rng = random.Random(fr_idx * 17)
        for _ in range(36):
            rx = rng.randint(0, w)
            ry = rng.randint(0, h)
            d.line([rx, ry, rx - 10, ry + 32], fill=(186, 230, 253, 175), width=2)
    elif comic_fx == "speed_lines":
        angle_offset = (fr_idx % 4) * 4.0
        for deg in range(0, 360, 12):
            rad = math.radians(deg + angle_offset)
            r1 = min(w, h) * (0.42 + (deg % 3) * 0.04)
            r2 = max(w, h) * 0.85
            d.line([int(w / 2 + math.cos(rad) * r1), int(h / 2 + math.sin(rad) * r1), int(w / 2 + math.cos(rad) * r2), int(h / 2 + math.sin(rad) * r2)], fill=(28, 25, 23, 175), width=3)
    elif comic_fx == "sweat_drop":
        dy = (fr_idx % 12) * 2
        sx, sy = cx + int(s * 0.36), cy - int(s * 0.45) + dy
        d.polygon([(sx, sy), (sx - 9, sy + 20), (sx + 9, sy + 20)], fill=(56, 189, 248, 255), outline=INK, width=2)
    elif comic_fx == "tear_drop":
        dy = (fr_idx % 16) * 2
        for side in (-1, 1):
            tx, ty = cx + side * int(s * 0.18), cy - int(s * 0.24) + dy
            d.ellipse([tx - 5, ty, tx + 5, ty + 14], fill=(56, 189, 248, 235), outline=INK, width=1)
    elif comic_fx == "heart":
        for i, (ox, oy) in enumerate([(-0.46, -0.70), (0.44, -0.62)]):
            dy = -((fr_idx + i * 5) % 14)
            px, py = cx + int(ox * s), cy + int(oy * s) + dy
            d.ellipse([px - 10, py - 8, px + 2, py + 4], fill=(244, 63, 94, 235))
            d.ellipse([px - 2, py - 8, px + 10, py + 4], fill=(244, 63, 94, 235))
            d.polygon([(px - 10, py), (px + 10, py), (px, py + 12)], fill=(244, 63, 94, 235))
    elif comic_fx == "sparkle":
        for i, (ox, oy) in enumerate([(-0.55, -0.65), (0.55, -0.55), (-0.48, 0.15)]):
            r = 12 + ((fr_idx + i * 3) % 6) * 2
            px, py = cx + int(ox * s), cy + int(oy * s)
            d.polygon([(px, py - r), (px + 4, py - 4), (px + r, py), (px + 4, py + 4), (px, py + r), (px - 4, py + 4), (px - r, py), (px - 4, py - 4)], fill=(250, 204, 21, 255), outline=INK, width=2)
    elif comic_fx == "chain_arrows":
        # Glowing yellow energy arrows flowing along the bicycle chain from crank to rear wheel
        ground_y = cy + int(s * 0.88)
        wr = max(18, int(s * 0.29))
        rx, ry = cx - int(s * 0.44), ground_y - wr
        kx, ky = cx - int(s * 0.04), ground_y - wr + int(s * 0.04)
        # Soft golden glow around crank & upper chain
        d.line([kx, ky - int(s * 0.07), rx, ry - int(s * 0.04)], fill=(253, 224, 71, 140), width=max(8, int(s * 0.055)))
        d.ellipse([kx - int(s * 0.14), ky - int(s * 0.14), kx + int(s * 0.14), ky + int(s * 0.14)], outline=(250, 204, 21, 220), width=max(4, int(s * 0.025)))
        for k in range(3):
            t_flow = ((fr_idx * 0.08 + k / 3.0) % 1.0)
            ax = int(kx + (rx - kx) * t_flow)
            ay = int((ky - int(s * 0.07)) + ((ry - int(s * 0.04)) - (ky - int(s * 0.07))) * t_flow)
            aw = max(10, int(s * 0.065))
            d.polygon([(ax - aw, ay), (ax + aw // 2, ay - aw // 2), (ax + aw // 2, ay + aw // 2)], fill=(250, 204, 21, 255), outline=INK, width=2)


def render_story2d_scene(
    scene: SceneSpec,
    width: int,
    height: int,
    fps: int,
    total_frames: int,
    out_frames_dir: Path,
    lipsync_path: Optional[Path] = None,
    progress_cb: Optional[Callable[[int], None]] = None,
    cancel_check: Optional[Callable[[], bool]] = None,
) -> None:
    out_frames_dir.mkdir(parents=True, exist_ok=True)
    char_pack = get_character(scene.character_id)

    cues = []
    if lipsync_path and lipsync_path.exists():
        try:
            cues = json.loads(lipsync_path.read_text(encoding="utf-8")).get("mouthCues", [])
        except Exception:
            cues = []

    bg_base, fg_base = _draw_room_layers(
        scene.environment,
        width,
        height,
        scene.accent_color,
        moody_rain=(scene.comic_fx == "rain"),
        pose=scene.pose,
    )
    has_fg = fg_base.getbbox() is not None

    if scene.paper_grain:
        rng = np.random.default_rng(7)
        grain_mask = rng.integers(-6, 7, size=(height, width, 1), dtype=np.int16)
        bg_rgb = bg_base.convert("RGB")
        bg_arr = np.asarray(bg_rgb, dtype=np.int16) + grain_mask
        bg_base = Image.fromarray(np.clip(bg_arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    is_vertical = height > width
    two_chars = bool(scene.show_partner or scene.speaker_turn == "both")
    if two_chars:
        cx_a = int(width * 0.33)
        cx_b = int(width * 0.67)
        cy = int(height * (0.58 if is_vertical else 0.59))
    elif scene.pose == "sitting_bed" and scene.environment == "cozy_room":
        cx_a, cx_b = int(width * 0.64), 0
        cy = int(height * 0.48)
    elif scene.pose == "sitting_chair" and scene.environment == "kitchen":
        cx_a, cx_b = int(width * 0.72), 0
        cy = int(height * 0.56)
    elif scene.prop == "bike" and scene.pose != "riding_bike":
        cx_a, cx_b = int(width * 0.38), 0
        cy = int(height * (0.57 if is_vertical else 0.58))
    else:
        cx_a, cx_b = int(width * 0.50), 0
        cy = int(height * (0.57 if is_vertical else 0.58))

    scale_px = int(min(width, height) * (0.25 if two_chars else 0.29))
    font_head = _load_font(max(22, int(height * 0.040)))
    font_bubble = _load_font(max(16, int(height * 0.032)))

    for fr in range(1, total_frames + 1):
        if cancel_check and cancel_check():
            raise RuntimeError("Render cancelled by user.")

        t_sec = (fr - 1) / float(fps)
        t_norm = (fr - 1) / float(max(1, total_frames - 1))

        viseme = "X"
        for c in cues:
            if float(c.get("start", 0.0)) <= t_sec <= float(c.get("end", 0.0)):
                viseme = str(c.get("value", "X")).upper()
                break

        frame = bg_base.copy()
        if scene.prop == "bike" and scene.pose != "riding_bike":
            _draw_bicycle(
                ImageDraw.Draw(frame),
                bx=cx_a + int(scale_px * 0.88),
                ground_y=cy + int(scale_px * 0.88),
                s=scale_px,
                lw=max(2, int(scale_px * 0.025)),
                fr=fr,
                spin_speed=0.0,
                frame_color=(239, 68, 68, 255),
            )
        _draw_cartoon_character(
            canvas=frame,
            cx=cx_a,
            cy=cy,
            scale_px=scale_px,
            scene=scene,
            fr=fr,
            fps=fps,
            viseme=viseme,
            char_pack=char_pack,
            is_partner=False,
        )
        if two_chars:
            _draw_cartoon_character(
                canvas=frame,
                cx=cx_b,
                cy=cy,
                scale_px=scale_px,
                scene=scene,
                fr=fr,
                fps=fps,
                viseme=viseme,
                char_pack=None,
                is_partner=True,
            )

        if has_fg:
            frame.paste(fg_base, (0, 0), fg_base)

        fx_x = cx_b if (two_chars and scene.speaker_turn == "B") else cx_a
        _apply_comic_fx(frame, scene.comic_fx, fr, fx_x, cy, scale_px)

        zoom = 1.0
        ox, oy = 0, 0
        if scene.comic_fx == "chain_arrows" and scene.pose == "riding_bike":
            zoom = 1.24 + 0.06 * t_norm
            ox = -int(width * 0.02)
            oy = int(height * 0.08)
        elif scene.camera_angle == "zoom":
            zoom = 1.0 + 0.12 * t_norm
        elif scene.camera_angle == "close_up":
            zoom = 1.22
            oy = int(-height * 0.03)
        elif scene.camera_angle == "pan":
            zoom = 1.08
            ox = int((t_norm - 0.5) * width * 0.06)

        if scene.camera_fx == "impact_zoom" and fr <= 8:
            zoom += 0.16 * (1.0 - (fr - 1) / 8.0)
        elif scene.camera_fx == "camera_shake":
            zoom = max(zoom, 1.06)
            amp = max(3, int(min(width, height) * 0.014 * (1.0 - 0.5 * t_norm)))
            ox += random.Random(fr * 31).randint(-amp, amp)
            oy += random.Random(fr * 97).randint(-amp, amp)
        elif scene.camera_fx == "whip_pan" and fr <= 6:
            ox += int((1.0 - fr / 6.0) * width * 0.15)

        if zoom > 1.001 or ox != 0 or oy != 0:
            cw = max(2, int(width / zoom))
            ch = max(2, int(height / zoom))
            left = max(0, min(width - cw, (width - cw) // 2 + ox))
            top = max(0, min(height - ch, (height - ch) // 2 + oy))
            frame = frame.crop((left, top, left + cw, top + ch)).resize((width, height), Image.Resampling.BILINEAR)

        if scene.speech_bubble and scene.speech_bubble.strip():
            _draw_speech_bubble(frame, scene.speech_bubble, scene.speaker_turn, width, height, font_bubble)
        elif scene.headline and scene.headline.strip():
            d_top = ImageDraw.Draw(frame)
            d_top.text((int(width * 0.04), int(height * 0.04)), scene.headline[:36], font=font_head, fill=INK)

        frame.convert("RGB").save(out_frames_dir / f"frame_{fr:04d}.png", compress_level=1)
        if progress_cb and (fr % 4 == 0 or fr == total_frames):
            progress_cb(fr)

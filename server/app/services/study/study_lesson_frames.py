"""Deterministic, source-grounded frames for narrated study lessons."""

from __future__ import annotations

import io
import re
from typing import Any

from PIL import Image, ImageDraw, ImageFont, ImageOps

SIZE = (1280, 720)
FONT_PATHS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
)


def _font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in FONT_PATHS:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    return ImageFont.load_default()


def _lines(draw: ImageDraw.ImageDraw, value: str, font: ImageFont.ImageFont, width: int) -> list[str]:
    words = re.sub(r"\s+", " ", value).strip().split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and draw.textlength(candidate, font=font) > width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def _write(
    draw: ImageDraw.ImageDraw,
    value: str,
    *,
    x: int,
    y: int,
    width: int,
    font: ImageFont.ImageFont,
    fill: str,
    line_height: int,
    max_lines: int,
) -> int:
    for line in _lines(draw, value, font, width)[:max_lines]:
        draw.text((x, y), line, font=font, fill=fill)
        y += line_height
    return y


def _encode(image: Image.Image) -> bytes:
    output = io.BytesIO()
    image.convert("RGB").save(output, format="PNG", optimize=True)
    return output.getvalue()


def render_scene_card(scene: dict[str, Any], lesson_title: str, scene_index: int) -> bytes:
    """Render the authored message and bullets, without inventing an illustration."""
    image = Image.new("RGB", SIZE, "#f5f8f7")
    draw = ImageDraw.Draw(image)
    draw.rectangle((0, 0, 24, 720), fill="#168b83")
    draw.rectangle((24, 0, 1280, 96), fill="#182a37")
    scene_title = str(scene.get("title") or scene.get("message") or "")
    draw.text((66, 29), f"{scene_index + 1:02d}  /  {scene_title[:68]}", font=_font(30), fill="#ffffff")
    y = _write(draw, scene_title or str(scene.get("narration") or ""), x=68, y=130, width=1130,
               font=_font(46), fill="#142632", line_height=62, max_lines=2)
    y = _write(draw, str(scene.get("message") or ""), x=68, y=y + 32, width=1110,
               font=_font(34), fill="#136d68", line_height=47, max_lines=3)
    bullets = [str(value).strip() for value in (scene.get("bullets") or []) if str(value).strip()]
    for bullet in bullets[:3]:
        if y > 620:
            break
        draw.ellipse((73, y + 14, 87, y + 28), fill="#e29932")
        y = _write(draw, bullet, x=104, y=y, width=1070,
                   font=_font(29), fill="#273a45", line_height=40, max_lines=2) + 18
    return _encode(image)


def render_narration_frame(
    image_bytes: bytes,
    scene: dict[str, Any],
    lesson_title: str,
    scene_index: int,
    narration: str,
    *,
    detail: bool,
) -> bytes:
    """Pair one speech segment with its own readable, scene-specific visual."""
    if detail:
        image = Image.new("RGB", SIZE, "#f5f8f7")
        draw = ImageDraw.Draw(image)
        draw.rectangle((0, 0, 1280, 100), fill="#182a37")
        draw.rectangle((0, 100, 18, 720), fill="#e29932")
        scene_title = str(scene.get("title") or scene.get("message") or narration)
        draw.text((60, 28), f"{scene_index + 1:02d}  /  {scene_title[:65]}", font=_font(29), fill="#ffffff")
        y = _write(draw, str(scene.get("title") or ""), x=60, y=136, width=1150,
                   font=_font(43), fill="#182a37", line_height=58, max_lines=2)
        y = _write(draw, narration, x=60, y=y + 25, width=1150,
                   font=_font(34), fill="#263d49", line_height=48, max_lines=8)
        if y < 610:
            bullets = [str(value).strip() for value in (scene.get("bullets") or []) if str(value).strip()]
            if bullets:
                draw.rectangle((60, 614, 1215, 686), fill="#dceeea")
                _write(draw, bullets[0], x=85, y=627, width=1090,
                       font=_font(25), fill="#146b65", line_height=32, max_lines=2)
        return _encode(image)

    with Image.open(io.BytesIO(image_bytes)) as source:
        image = ImageOps.fit(source.convert("RGB"), SIZE, method=Image.Resampling.LANCZOS)
    overlay = Image.new("RGBA", SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    draw.rectangle((0, 0, 1280, 83), fill=(12, 26, 35, 225))
    draw.rectangle((0, 486, 1280, 720), fill=(12, 26, 35, 225))
    draw.text((48, 24), f"{scene_index + 1:02d}  {str(scene.get('title') or '')[:65]}",
              font=_font(30), fill="#ffffff")
    _write(draw, narration, x=48, y=509, width=1180,
           font=_font(31), fill="#ffffff", line_height=43, max_lines=4)
    return _encode(Image.alpha_composite(image.convert("RGBA"), overlay))

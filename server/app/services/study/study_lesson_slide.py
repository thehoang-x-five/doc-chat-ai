"""Source-extractive typography and layout for AI-illustrated lesson frames."""

from __future__ import annotations

import io
import re
import unicodedata
from typing import Any

from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

SLIDE_POLICY_VERSION = "lesson-explainer:v1"
SIZE = (1280, 720)
INK = "#172126"
ACCENTS = ("#087e83", "#ce574b", "#3568ac", "#997314")


def _normalized(value: str) -> str:
    return re.sub(r"\s+", " ", unicodedata.normalize("NFC", value)).strip()


def slide_text_candidates(narration: str, scene_title: str) -> dict[str, Any]:
    """Offer bounded source spans; the planner chooses indexes instead of rewriting copy."""
    speech = _normalized(narration)

    def spans(text: str, limit: int) -> list[str]:
        found: list[str] = []
        for phrase in re.split(r"(?<=[.!?:])\s+|[,;]\s*", text):
            start = None
            end = 0
            for word in re.finditer(r"\S+", phrase):
                if start is not None and word.end() - start > limit:
                    found.append(phrase[start:end])
                    start = None
                if start is None:
                    start = word.start()
                end = word.end()
            if start is not None:
                found.append(phrase[start:end])
        return list(dict.fromkeys(
            part for part in found if len(part) <= limit and re.search(r"\w", part)
            and not any(symbol in part for symbol in ("$", "\\", "`"))
        ))

    takeaways = spans(speech, 170)
    headlines = list(dict.fromkeys([*spans(_normalized(scene_title), 90), *spans(speech, 90)]))
    if not takeaways or not headlines:
        raise ValueError("Lesson slide has no usable source text")
    label_choices = []
    for phrase in re.split(r"[.!?:;,]\s*", speech):
        words = list(re.finditer(r"\S+", phrase))
        for start in range(0, len(words), 3):
            for size in (4, 2):
                end = min(start + size, len(words))
                if end - start < 2:
                    continue
                part = phrase[words[start].start():words[end - 1].end()]
                if len(part) <= 64 and not any(symbol in part for symbol in ("$", "\\", "`")) and part not in label_choices:
                    label_choices.append(part)
    if not label_choices:
        label_choices = [part for part in spans(speech, 64) if part][:1]
    return {"headlines": headlines[:32], "takeaways": takeaways[:32], "label_choices": label_choices[:32]}


def resolve_slide_spec(value: Any, narration: str, scene_title: str) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("Lesson slide needs source references")
    options = slide_text_candidates(narration, scene_title)

    def choose(reference: Any, field: str) -> str:
        if type(reference) is not int or not 0 <= reference < len(options[field]):
            raise ValueError(f"Lesson slide {field} reference must be an in-range integer")
        return options[field][reference]

    labels = value.get("labels")
    if "label_ids" in value:
        indexes = value["label_ids"]
        if not isinstance(indexes, list) or not 1 <= len(indexes) <= 4:
            raise ValueError("Lesson slide needs one to four label references")
        labels = [choose(index, "label_choices") for index in indexes]
    if not isinstance(labels, list) or not 1 <= len(labels) <= 4:
        raise ValueError("Lesson slide needs one to four label references")
    speech = _normalized(narration)
    source_tokens = list(re.finditer(r"\w+|[^\w\s]", speech))
    source_values = [token.group().casefold() for token in source_tokens]

    def label_quote(quote: Any) -> str:
        if not isinstance(quote, str) or not 1 <= len(quote.strip()) <= 64:
            raise ValueError("Lesson slide label reference must be a short source quote")
        tokens = re.findall(r"\w+|[^\w\s]", _normalized(quote).strip(".,;:!?\"'"))
        wanted = [token.casefold() for token in tokens]
        if not wanted:
            raise ValueError("Lesson slide label reference is empty")
        for start in range(len(source_tokens) - len(wanted) + 1):
            if source_values[start:start + len(wanted)] == wanted:
                return speech[source_tokens[start].start():source_tokens[start + len(wanted) - 1].end()]
        raise ValueError(f"Lesson slide label reference is not a source quote: {quote!r}")

    return validate_slide_spec({
        "layout": value.get("layout"),
        "headline": choose(value.get("headline"), "headlines"),
        "labels": [label_quote(item) for item in labels],
        "takeaway": choose(value.get("takeaway"), "takeaways"),
    }, narration, scene_title)


def validate_slide_spec(value: Any, narration: str, scene_title: str) -> dict[str, Any]:
    """Require short, contiguous source excerpts rather than new generated claims."""
    if not isinstance(value, dict) or value.get("layout") not in ("process", "comparison", "focus"):
        raise ValueError("Lesson slide needs a valid layout")
    layout = value["layout"]
    labels = value.get("labels")
    if (not isinstance(labels, list) or not 1 <= len(labels) <= 4
            or layout == "comparison" and len(labels) != 2
            or layout == "process" and len(labels) < 2):
        required = "exactly two labels" if layout == "comparison" else "two to four labels" if layout == "process" else "one to four labels"
        received = str(len(labels)) if isinstance(labels, list) else "a non-list value"
        raise ValueError(f"Lesson slide needs labels matching its layout: {layout} requires {required}; received {received}")
    speech = _normalized(narration)
    title_source = _normalized(scene_title)

    def excerpt(text: Any, limit: int, *, title: bool = False) -> str:
        if not isinstance(text, str):
            raise ValueError("Lesson slide text must be a source excerpt")
        clean = _normalized(text)
        if (not clean or len(clean) > limit or any(symbol in clean for symbol in ("$", "\\", "`"))
                or clean not in speech and not (title and clean in title_source)):
            raise ValueError("Lesson slide text must be a bounded verbatim source excerpt without math markup")
        return clean

    result = {
        "layout": layout,
        "headline": excerpt(value.get("headline"), 90, title=True),
        "labels": [excerpt(label, 64 if len(labels) == 4 else 85) for label in labels],
        "takeaway": excerpt(value.get("takeaway"), 170),
    }
    if len(set(result["labels"])) != len(result["labels"]):
        raise ValueError("Lesson slide labels must be distinct")
    return result


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont:
    paths = (
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Bold.ttf" if bold else
        "/usr/share/fonts/truetype/liberation2/LiberationSans-Regular.ttf",
    )
    for path in paths:
        try:
            return ImageFont.truetype(path, size)
        except OSError:
            continue
    raise RuntimeError("A Unicode lesson slide font is unavailable")


def _wrap(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, width: int) -> list[str]:
    lines: list[str] = []
    line = ""
    for word in text.split():
        candidate = f"{line} {word}".strip()
        if draw.textlength(candidate, font=font) <= width:
            line = candidate
            continue
        if line:
            lines.append(line)
            line = ""
        for char in word:
            if line and draw.textlength(line + char, font=font) > width:
                lines.append(line)
                line = ""
            line += char
    if line:
        lines.append(line)
    return lines


def _text(draw: ImageDraw.ImageDraw, text: str, box: tuple[int, int, int, int], *,
          size: int, minimum: int, bold: bool = False, color: str = INK) -> None:
    left, top, right, bottom = box
    for point_size in range(size, minimum - 1, -1):
        font = _font(point_size, bold)
        lines = _wrap(draw, text, font, right - left)
        line_height = sum(font.getmetrics()) + 4
        if len(lines) * line_height <= bottom - top:
            for index, line in enumerate(lines):
                draw.text((left, top + index * line_height), line, font=font, fill=color)
            return
    raise ValueError("Lesson slide text cannot fit without clipping")


def render_lesson_slide(illustration: bytes, spec: dict[str, Any]) -> bytes:
    """Compose the stored preview/export image; OCR is applied to the input, not this text."""
    canvas = Image.new("RGB", SIZE, "white")
    draw = ImageDraw.Draw(canvas)
    with Image.open(io.BytesIO(illustration)) as original:
        source = original.convert("RGB")
        # Trim only a near-white outer margin; retain all illustration foreground.
        difference = ImageChops.difference(source, Image.new("RGB", source.size, "white"))
        foreground = difference.convert("L").point(lambda pixel: 255 if pixel > 28 else 0)
        bounds = foreground.getbbox()
        if bounds:
            source = source.crop(bounds)
        visual_box = (48, 185, 834, 612) if spec["layout"] == "focus" else (48, 185, 1232, 527)
        left, top, right, bottom = visual_box
        source = ImageOps.contain(source, (right - left, bottom - top), Image.Resampling.LANCZOS)
        canvas.paste(source, (left + (right - left - source.width) // 2,
                              top + (bottom - top - source.height) // 2))
    draw.rectangle((48, 29, 120, 35), fill="#efd569")
    _text(draw, spec["headline"], (48, 47, 1232, 171), size=48, minimum=30, bold=True)
    labels = spec["labels"]
    if spec["layout"] == "focus":
        for index, label in enumerate(labels):
            top = 192 + index * (416 // len(labels))
            bottom = 192 + (index + 1) * (416 // len(labels)) - 10
            draw.rectangle((872, top + 6, 877, bottom - 5), fill=ACCENTS[index])
            _text(draw, label, (894, top, 1232, bottom), size=29, minimum=22,
                  bold=True, color=ACCENTS[index])
    else:
        width = 1184 // len(labels)
        for index, label in enumerate(labels):
            left = 48 + index * width
            if spec["layout"] == "process":
                draw.ellipse((left, 527, left + 28, 555), fill=ACCENTS[index])
                draw.text((left + 9, 528), str(index + 1), font=_font(17, True), fill="white")
                text_top = 556
            else:
                draw.rectangle((left, 551, left + 34, 557), fill=ACCENTS[index])
                text_top = 567
            _text(draw, label, (left, text_top, left + width - 20, 642),
                  size=27, minimum=20, bold=True)
    draw.line((48, 649, 1232, 649), fill="#cbd5d6", width=1)
    _text(draw, spec["takeaway"], (48, 658, 1232, 716), size=22, minimum=18, color="#3b5053")
    output = io.BytesIO()
    canvas.save(output, format="PNG", optimize=True)
    return output.getvalue()

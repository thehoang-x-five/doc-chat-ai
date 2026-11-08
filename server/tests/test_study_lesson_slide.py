import io
from copy import deepcopy

from PIL import Image
import pytest

from app.services.study.study_lesson_slide import (
    render_lesson_slide, resolve_slide_spec, slide_text_candidates, validate_slide_spec,
)


SPEECH = ("Đọc từng phần dữ liệu. Cập nhật mô hình. Lặp với phần tiếp theo. "
          "Không cần nạp toàn bộ dữ liệu vào RAM. x = 2.")
SPEC = {"layout": "process", "headline": "Học tăng dần", "labels": [
    "Đọc từng phần dữ liệu", "Cập nhật mô hình", "Lặp với phần tiếp theo"],
    "takeaway": "Không cần nạp toàn bộ dữ liệu vào RAM."}


def test_slide_reference_choices_resolve_to_server_owned_source_spans():
    options = slide_text_candidates(SPEECH, "Học tăng dần")
    assert options["headlines"][0] == "Học tăng dần"
    assert all(phrase in SPEECH or phrase == "Học tăng dần" for phrase in options["headlines"])
    assert all(item in SPEECH and len(item) <= 170 for item in options["takeaways"])
    result = resolve_slide_spec({"layout": "process", "headline": 0,
                                 "labels": ["đọc từng phần dữ liệu", "Cập nhật mô hình", "Lặp với phần tiếp theo"],
                                 "takeaway": 0}, SPEECH, "Học tăng dần")
    assert result["headline"] == "Học tăng dần"
    assert result["labels"] == ["Đọc từng phần dữ liệu", "Cập nhật mô hình", "Lặp với phần tiếp theo"]
    assert result["takeaway"] == options["takeaways"][0]


@pytest.mark.parametrize("value", [-1, 999, True, False, "0", None, 1.0, "new claim"])
@pytest.mark.parametrize("field", ["headline", "labels", "takeaway"])
def test_slide_references_reject_invalid_ids_and_generated_text(field, value):
    spec = {"layout": "focus", "headline": 0, "labels": ["dữ liệu"], "takeaway": 0}
    spec[field] = [value] if field == "labels" else value
    with pytest.raises(ValueError, match="reference"):
        resolve_slide_spec(spec, SPEECH, "Học tăng dần")


@pytest.mark.parametrize("span", ["0", [], [0], [0, 999], [3, 1], [0, 12], [False, 2], [0, 2.0]])
def test_slide_label_quote_rejects_ranges_and_nontext_or_unmatched_values(span):
    with pytest.raises(ValueError, match="reference"):
        resolve_slide_spec({"layout": "focus", "headline": 0, "labels": [span], "takeaway": 0},
                           SPEECH, "Học tăng dần")


def test_slide_label_quotes_preserve_operators_and_restore_source_case():
    resolved = resolve_slide_spec({"layout": "focus", "headline": 0,
                                   "labels": ["x = 2", "ram"], "takeaway": 0}, SPEECH, "Học tăng dần")
    assert resolved["labels"] == ["x = 2", "RAM"]
    for unsupported in ("x = 3", "x 2", "Không cần RAM", "dữ liệu cực lớn"):
        with pytest.raises(ValueError, match="source quote"):
            resolve_slide_spec({"layout": "focus", "headline": 0,
                                "labels": [unsupported], "takeaway": 0}, SPEECH, "Học tăng dần")


def test_slide_labels_are_matched_from_narration_not_forced_to_presegmented_chunks():
    text = "Dữ liệu và mô hình."
    assert "labels" not in slide_text_candidates(text, "Học tăng dần")
    resolved = resolve_slide_spec({"layout": "focus", "headline": 0,
                                   "labels": ["dữ liệu", "mô hình"], "takeaway": 0}, text, "Học tăng dần")
    assert resolved["labels"] == ["Dữ liệu", "mô hình"]


def test_slide_label_ids_select_only_server_owned_contiguous_narration():
    options = slide_text_candidates(SPEECH, "Học tăng dần")
    assert options["label_choices"] and all(item in SPEECH and len(item) <= 64 for item in options["label_choices"])
    resolved = resolve_slide_spec({"layout": "focus", "headline": 0, "label_ids": [0], "takeaway": 0}, SPEECH, "Học tăng dần")
    assert resolved["labels"] == [options["label_choices"][0]]


@pytest.mark.parametrize("indexes", [[-1], [999], [True], ["0"], [0.0], [], [0, 0]])
def test_slide_label_ids_reject_invalid_or_duplicate_references(indexes):
    with pytest.raises(ValueError):
        resolve_slide_spec({"layout": "focus", "headline": 0, "label_ids": indexes, "takeaway": 0}, SPEECH, "Học tăng dần")


def test_slide_source_options_are_bounded_for_a_long_narration():
    text = " ".join(f"word{index}" for index in range(400))
    options = slide_text_candidates(text, "Long source")
    assert all(len(options[key]) <= 32 for key in options)
    assert all(phrase in text and len(phrase) <= 170 for phrase in options["takeaways"])


def test_slide_text_is_extractive_not_a_generated_claim():
    assert validate_slide_spec(SPEC, SPEECH, "Học tăng dần") == SPEC
    assert validate_slide_spec({**SPEC, "labels": ["x = 2", "Cập nhật mô hình"]}, SPEECH,
                               "Học tăng dần")["labels"][0] == "x = 2"


@pytest.mark.parametrize("field,value", [
    ("headline", "RAM luôn đủ cho mọi dữ liệu"),
    ("labels", ["Độ chính xác tăng 99%", "Cập nhật mô hình"]),
    ("takeaway", "Mô hình chắc chắn hội tụ"),
    ("takeaway", None), ("labels", "not a list"),
    ("labels", ["Cập nhật mô hình", "Cập nhật mô hình"]),
    ("layout", "arbitrary_html"), ("labels", []),
])
def test_slide_rejects_unsupported_or_malformed_copy(field, value):
    with pytest.raises(ValueError, match="slide"):
        validate_slide_spec({**SPEC, field: value}, SPEECH, "Học tăng dần")


@pytest.mark.parametrize("layout,count", [("comparison", 1), ("comparison", 3), ("process", 1)])
def test_slide_layout_enforces_label_cardinality(layout, count):
    with pytest.raises(ValueError, match="layout"):
        validate_slide_spec({**SPEC, "layout": layout, "labels": SPEC["labels"][:count]}, SPEECH,
                            "Học tăng dần")


@pytest.mark.parametrize("markup", ["$x=2$", "\\frac{x}{2}", "`code`"])
def test_slide_does_not_render_unprocessed_math_markup(markup):
    with pytest.raises(ValueError, match="markup"):
        validate_slide_spec({**SPEC, "takeaway": markup}, SPEECH + markup, "Học tăng dần")


@pytest.mark.parametrize("layout,count", [("process", 4), ("comparison", 2), ("focus", 1), ("focus", 4)])
def test_slide_renders_readable_bounded_text_without_truncation(monkeypatch, layout, count):
    from app.services.study import study_lesson_slide as renderer
    spec = deepcopy(SPEC)
    spec.update(layout=layout, labels=["Chi tiết tiếng Việt dài " + chr(97 + i) * 33 for i in range(count)],
                headline="Giải thích dữ liệu và bộ nhớ: từng phần nhỏ giúp xử lý nguồn học liệu lớn",
                takeaway="Thông tin đã kiểm chứng trong lời dẫn: " + "dữ liệu " * 16)
    data = io.BytesIO()
    Image.new("RGB", (1280, 720), "white").save(data, format="PNG")
    seen = []
    original = renderer._text

    def recorded(draw, value, box, **kwargs):
        seen.append((value, box))
        return original(draw, value, box, **kwargs)

    monkeypatch.setattr(renderer, "_text", recorded)
    output = render_lesson_slide(data.getvalue(), spec)
    assert [item[0] for item in seen] == [spec["headline"], *spec["labels"], spec["takeaway"]]
    assert all(0 <= box[0] < box[2] <= 1280 and 0 <= box[1] < box[3] <= 720 for _, box in seen)
    with Image.open(io.BytesIO(output)) as frame:
        assert frame.size == (1280, 720)
        assert frame.getpixel((60, 32)) != (255, 255, 255)
        assert frame.getpixel((0, 0)) == (255, 255, 255)


def test_slide_does_not_crop_illustration_foreground():
    from PIL import ImageDraw
    data = io.BytesIO()
    image = Image.new("RGB", (1280, 720), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((20, 20, 100, 100), fill="red")
    draw.rectangle((1170, 600, 1260, 700), fill="blue")
    image.save(data, format="PNG")
    result = render_lesson_slide(data.getvalue(), SPEC)
    with Image.open(io.BytesIO(result)) as frame:
        colors = set(frame.crop((48, 185, 1232, 527)).getdata())
        assert (255, 0, 0) in colors
        assert (0, 0, 255) in colors


def test_export_frame_preserves_the_composed_preview_typography():
    from app.services.study.study_lesson_frames import render_narration_frame
    image = io.BytesIO()
    Image.new("RGB", (1280, 720), "white").save(image, format="PNG")
    preview = render_lesson_slide(image.getvalue(), SPEC)
    exported = render_narration_frame(preview, {"title": "Do not add another title"},
                                      "Another title", 0, SPEECH, detail=False)
    with Image.open(io.BytesIO(preview)) as before, Image.open(io.BytesIO(exported)) as after:
        assert before.tobytes() == after.tobytes()

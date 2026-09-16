"""Deterministic, localized presentation of executed tool results."""
import re

_TITLES = {
    "summary": ("Bản tóm tắt", "Summary"),
    "quiz": ("Quiz ôn tập", "Practice quiz"),
    "flashcards": ("Flashcard ôn tập", "Flashcards"),
    "mind_map": ("Sơ đồ tư duy", "Mind map"),
    "mock_exam": ("Đề thi thử", "Mock exam"),
    "exam_outline": ("Đề cương ôn thi", "Exam outline"),
    "annotated_reading": ("Bản đọc có chú thích", "Annotated reading"),
    "compare_sources": ("So sánh nguồn", "Source comparison"),
    "study_plan": ("Kế hoạch học tập", "Study plan"),
    "case_study": ("Tình huống học tập", "Case study"),
    "audio_script": ("Podcast học tập", "Learning podcast"),
    "five_min_lesson": ("Bài giảng 5 phút", "Five-minute lesson"),
    "canvas_board": ("Bảng học tập", "Study board"),
    "key_concepts": ("Khái niệm trọng tâm", "Key concepts"),
    "study_guide": ("Sổ tay học tập", "Study guide"),
    "faq": ("Hỏi đáp có hướng dẫn", "Guided Q&A"),
}
_STATUSES = {
    "READY": ("Sẵn sàng", "Ready"), "READY_BASIC": ("Sẵn sàng", "Ready"),
    "READY_ENRICHED": ("Đã làm giàu", "Enriched"), "NEW": ("Mới thêm", "New"),
    "ERROR": ("Xử lý lỗi", "Processing failed"), "FAILED": ("Xử lý lỗi", "Processing failed"),
    "PROCESSING": ("Đang xử lý", "Processing"), "QUEUED": ("Đang chờ xử lý", "Queued"),
    "ARCHIVED": ("Đã lưu trữ", "Archived"), "DELETED": ("Đã xóa", "Deleted"),
}


def study_title(kind: str, language: str) -> str:
    return _TITLES.get(kind, ("Nội dung học tập", "Learning material"))[language == "en"]


def _safe_text(value) -> str:
    # Names from uploaded documents are data, not executable Markdown links/HTML.
    return re.sub(r"([\\`*_{}\[\]()<>#!|])", r"\\\1", str(value or "").replace("\n", " "))


def _number(value, language: str) -> str:
    rendered = f"{int(value or 0):,}"
    return rendered.replace(",", ".") if language == "vi" else rendered


def _file_type_label(value) -> str:
    label = str(value or "").strip().lstrip(".")
    return label.upper() if label else "OTHER"


def _size_label(size_mb) -> str:
    value = float(size_mb or 0)
    if value >= 1024:
        return f"{value / 1024:.2f} GB"
    return f"{value:.1f} MB"


def format_tool_batch_answer(outcomes: list[dict], language: str = "vi") -> str:
    """Render several executed tools as one concise, non-repetitive response."""
    if len(outcomes) == 1:
        item = outcomes[0]
        return format_tool_answer(item["tool"], item["result"], language)

    study_outcomes = [item for item in outcomes if item.get("tool") == "create_study_artifact"]
    if len(study_outcomes) != len(outcomes):
        return "\n\n".join(
            format_tool_answer(item["tool"], item["result"], language)
            for item in outcomes
        )

    en = language == "en"
    successful = [item for item in study_outcomes if item.get("outcome") != "error"]
    failed = [item for item in study_outcomes if item.get("outcome") == "error"]
    lines: list[str] = []

    if successful:
        activity_label = "learning activity" if len(successful) == 1 else "learning activities"
        lines.append(
            f"I've started **{len(successful)} {activity_label}** from your selected materials:"
            if en else
            f"Mình đã bắt đầu tạo **{len(successful)} nội dung học tập** từ học liệu bạn đã chọn:"
        )
        lines.extend(
            f"- **{_safe_text(item['result'].get('title') or study_title(item['result'].get('artifact_type', ''), language))}**"
            for item in successful
        )
        lines.extend([
            "",
            "You can track each activity below or open [Study Tools](/transformations)."
            if en else
            "Bạn có thể theo dõi từng tác vụ bên dưới hoặc mở [Công cụ học tập](/transformations).",
        ])

    if failed:
        if lines:
            lines.append("")
        names = ", ".join(
            f"**{_safe_text(item['result'].get('title') or study_title(item['result'].get('artifact_type', ''), language))}**"
            for item in failed
        )
        lines.append(
            f"I couldn't start {names}. Please review the error shown on each activity before retrying."
            if en else
            f"Riêng {names} chưa thể khởi tạo. Bạn xem lỗi trên từng tác vụ trước khi thử lại nhé."
        )

    return "\n".join(lines)


def format_tool_answer(tool_name: str, result: dict, language: str = None) -> str:
    language = language or result.get("output_language") or "vi"
    if tool_name in {"create_quiz", "create_flashcards"} and result.get("run_id"):
        tool_name = "create_study_artifact"
    en = language == "en"
    if result.get("error_code"):
        if tool_name == "create_study_artifact":
            return ("I couldn't start " if en else "Mình chưa thể khởi tạo ") + "**" + _safe_text(result.get("title") or study_title("", language)) + "**. " + (
                "Please check Study Tools before retrying." if en else "Bạn kiểm tra Công cụ học tập trước khi thử lại nhé."
            )
        return "I couldn't retrieve the library data right now. Please try again." if en else "Mình chưa lấy được dữ liệu kho học liệu lúc này. Bạn thử lại nhé."

    if tool_name == "count_documents":
        total = result["total"]
        status = str(result.get("status_filter") or "ACTIVE").upper()
        if status in {"ACTIVE", "ALL"}:
            return (
                f"I checked your current workspace. Its learning library contains **{_number(total, language)} documents**."
                if en else
                f"Mình đã kiểm tra workspace hiện tại: Kho học liệu đang có **{_number(total, language)} tài liệu**."
            )
        if status == "READY":
            return (
                f"Your current workspace has **{_number(total, language)} documents ready for retrieval**."
                if en else
                f"Workspace hiện tại có **{_number(total, language)} tài liệu đã sẵn sàng để truy xuất**."
            )
        label = _STATUSES.get(status, ("Đang xử lý", "Processing"))[en]
        return f"**{_number(total, language)} documents** are {label.lower()}." if en else f"Có **{_number(total, language)} tài liệu** ở trạng thái **{label}**."

    if tool_name in {"list_documents", "search_documents", "get_recent_documents"}:
        documents = result.get("documents") or []
        if not documents:
            return "No matching documents were found in this workspace." if en else "Chưa tìm thấy tài liệu phù hợp trong không gian này."
        total = result.get("total", len(documents))
        if tool_name == "search_documents":
            query = _safe_text(result.get("query"))
            header = (
                f"I found **{_number(total, language)} documents** matching **{query}**. Here are the first {len(documents)}:"
                if en else
                f"Mình tìm thấy **{_number(total, language)} tài liệu** phù hợp với **{query}**. Dưới đây là {len(documents)} kết quả đầu tiên:"
            )
        elif tool_name == "get_recent_documents":
            header = (
                f"Here are the **{len(documents)} most recently added documents** in this workspace:"
                if en else
                f"Đây là **{len(documents)} tài liệu được thêm gần đây nhất** trong workspace:"
            )
        elif total > len(documents):
            header = (
                f"This workspace has **{_number(total, language)} documents**. Here are the first {len(documents)}:"
                if en else
                f"Workspace hiện có **{_number(total, language)} tài liệu**. Dưới đây là {len(documents)} tài liệu đầu tiên:"
            )
        else:
            header = (
                f"I found **{_number(total, language)} documents** in this workspace:"
                if en else
                f"Mình tìm thấy **{_number(total, language)} tài liệu** trong workspace:"
            )
        lines = [header, ""]
        for index, doc in enumerate(documents, 1):
            label = _STATUSES.get(doc.get("status"), ("Đang xử lý", "Processing"))[en]
            file_type = _file_type_label(doc.get("doc_type") or doc.get("mime_type") or "other")
            lines.append(f"{index}. **{_safe_text(doc['title'])}** · {file_type} · {label}")
        return "\n".join(lines)

    if tool_name == "get_document_info":
        if not result.get("found"):
            return "I couldn't find that document in this workspace." if en else "Mình chưa tìm thấy tài liệu đó trong không gian này."
        doc = result["document"]
        status = _STATUSES.get(doc.get("status"), ("Đang xử lý", "Processing"))[en]
        summary = doc.get("summary") or ("No summary is available yet." if en else "Tài liệu chưa có bản tóm tắt.")
        doc_type = _file_type_label(doc.get("doc_type"))
        details = [
            f"**{_safe_text(doc['title'])}**",
            "",
            f"- {'Status' if en else 'Trạng thái'}: **{status}**",
            f"- {'Format' if en else 'Định dạng'}: **{doc_type}**",
            f"- {'Indexed passages' if en else 'Đoạn đã lập chỉ mục'}: **{_number(doc.get('chunk_count'), language)}**",
        ]
        details.extend(["", ("Summary: " if en else "Tóm tắt: ") + _safe_text(summary)])
        return "\n".join(details)

    if tool_name == "get_document_stats":
        header = (
            f"I checked the current workspace. Its library contains **{_number(result['total_documents'], language)} documents** "
            f"with **{_number(result['total_chunks'], language)} indexed passages**."
            if en else
            f"Mình đã kiểm tra workspace hiện tại. Kho học liệu có **{_number(result['total_documents'], language)} tài liệu**, "
            f"gồm **{_number(result['total_chunks'], language)} đoạn nội dung đã lập chỉ mục**."
        )
        grouped = {}
        for status, count in result.get("by_status", {}).items():
            label = _STATUSES.get(status, ("Đang xử lý", "Processing"))[en]
            grouped[label] = grouped.get(label, 0) + count
        lines = [header]
        if grouped:
            lines.extend(["", "**Status**" if en else "**Theo trạng thái**"])
            lines.extend(f"- {label}: {_number(count, language)}" for label, count in grouped.items())
        by_type = sorted(
            ((str(kind or "other"), count) for kind, count in (result.get("by_type") or {}).items()),
            key=lambda item: (-int(item[1]), item[0]),
        )
        if by_type:
            lines.extend(["", "**File formats**" if en else "**Theo định dạng**"])
            lines.append(", ".join(f"{_file_type_label(kind)} ({_number(count, language)})" for kind, count in by_type[:8]))
        lines.extend(["", ("Stored size: " if en else "Dung lượng đang lưu: ") + f"**{_size_label(result.get('total_size_mb'))}**."])
        return "\n".join(lines)

    if tool_name == "create_study_artifact":
        title = _safe_text(result.get("title") or study_title(result.get("artifact_type", ""), language))
        status = str(result.get("status") or "QUEUED").upper()
        url = result.get("url") or "/transformations"
        if not str(url).startswith("/transformations"):
            url = "/transformations"
        if status == "DONE":
            return f"**{title}** is ready. [Start learning]({url})." if en else f"**{title}** đã sẵn sàng. Bạn có thể [học ngay]({url})."
        if status in {"ERROR", "FAILED", "CANCELED"}:
            return f"**{title}** wasn't completed. Check [Study Tools]({url}) for details." if en else f"**{title}** chưa hoàn thành. Bạn xem chi tiết trong [Công cụ học tập]({url}) nhé."
        return (
            f"I'm creating **{title}** from your selected learning materials. You can follow its progress below or open [Study Tools]({url})."
            if en else f"Mình đang tạo **{title}** từ học liệu bạn đã chọn. Bạn có thể theo dõi tiến độ bên dưới hoặc mở [Công cụ học tập]({url})."
        )
    if tool_name in {"get_document_chunks", "search_document_content"}:
        return "I couldn't find matching passages in the selected materials." if en else "Mình chưa tìm thấy đoạn nội dung phù hợp trong học liệu đã chọn."
    if tool_name in {"create_quiz", "create_flashcards"}:
        title = _safe_text(result.get("title"))
        return f"**{title}** is ready in [Study Tools](/transformations)." if en else f"**{title}** đã sẵn sàng trong [Công cụ học tập](/transformations)."
    raise ValueError(f"Missing tool formatter: {tool_name}")

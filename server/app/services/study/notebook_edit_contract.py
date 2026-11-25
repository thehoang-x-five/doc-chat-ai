"""Exact Unicode-codepoint anchors. Never guess a new location after an edit."""


def apply_notebook_edit(content: str, *, operation: str, start: int, end: int,
                        original: str, replacement: str) -> str:
    if operation not in {"insert", "replace", "delete", "comment"}:
        raise ValueError("NOTE_EDIT_OPERATION")
    if type(start) is not int or type(end) is not int or not 0 <= start <= end <= len(content):
        raise ValueError("NOTE_EDIT_ANCHOR")
    if content[start:end] != original:
        raise ValueError("NOTE_EDIT_ANCHOR_CHANGED")
    if (operation == "insert") != (start == end):
        raise ValueError("NOTE_EDIT_ANCHOR")
    if operation == "comment":
        return content
    result = content[:start] + ("" if operation == "delete" else replacement) + content[end:]
    if not result.strip() or len(result) > 60000:
        raise ValueError("NOTE_EDIT_SIZE")
    return result

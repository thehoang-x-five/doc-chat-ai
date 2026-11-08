"""Map the historical 55-row scope to current criteria without inheriting PASS."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "docs/reports/history/FULL_FLOW_55_TEST_MATRIX_2026_10_05.md"
PLAN = ROOT / "docs/reports/acceptance/FINAL_PROJECT_VERIFICATION_PLAN_2026_10_24.md"
MAPPING = {
    1: "AUTH-01 AUTH-04 AUTH-06 AUTH-07 AUTH-08 AUTH-09 AUTH-11",
    2: "OAUTH-01 OAUTH-03 OAUTH-04 OAUTH-06 OAUTH-08",
    3: "ACL-02 ACL-03 ACL-04 ACL-17", 4: "ACL-07 ACL-09 ACL-10 SEC-02",
    5: "MODEL-01 MODEL-05 SEC-11", 6: "MODEL-09 MODEL-10 MODEL-12 MODEL-13 MODEL-14 MODEL-16",
    7: "MODEL-05 MODEL-07 MODEL-08 STUDY-11 MEM-18", 8: "UPLOAD-03 UPLOAD-04 UPLOAD-05",
    9: "UPLOAD-06 UPLOAD-07 UPLOAD-11 UPLOAD-12", 10: "UPLOAD-08 UPLOAD-09",
    11: "PIPE-01 PIPE-02 PIPE-03 PIPE-10 GATE-B", 12: "PIPE-04 PIPE-06 PIPE-07 PIPE-08 PIPE-11 PIPE-12 PIPE-13",
    13: "INDEX-01 INDEX-02 INDEX-03 INDEX-04 INDEX-06 INDEX-08 INDEX-11",
    14: "PIPE-14 PIPE-17 PIPE-18 RECOVER-10", 15: "PIPE-15 PIPE-16 INDEX-10 INDEX-13",
    16: "RAG-01 RAG-04 RAG-06 RAG-07 RAG-09", 17: "RAG-03 ACL-07 CHAT-06",
    18: "RAG-05 RAG-12 RAG-16", 19: "RAG-10 RAG-14 INDEX-12",
    20: "CITE-01 CITE-02 CITE-03 CITE-06 CITE-07 CITE-08 CITE-09 CITE-10",
    21: "CHAT-04 CHAT-07 TOOL-01 TOOL-04 TOOL-05", 22: "RAG-08 CHAT-17 CHAT-18",
    23: "CHAT-02 CHAT-08 RAG-14", 24: "CHAT-03 CHAT-05 CHAT-18 GATE-C",
    25: "CHAT-01 CHAT-08", 26: "CHAT-09 CHAT-10 CHAT-11 CHAT-12 TOOL-09 TOOL-10",
    27: "TOOL-01 TOOL-02 TOOL-03 TOOL-04 TOOL-05 TOOL-07", 28: "TOOL-05 TOOL-06",
    29: "CHAT-15 SEC-06 SEC-16", 30: "STREAM-02 STREAM-03 STREAM-04 STREAM-05",
    31: "STREAM-07 STREAM-08 STREAM-09", 32: "STREAM-01 STREAM-06 STREAM-10 STREAM-11 RAG-15",
    33: "CHAT-07 AGENT-01 AGENT-02", 34: "BASE-07 BASE-08 BASE-09 BASE-12",
    35: "AGENT-02 AGENT-03 AGENT-04", 36: "AGENT-05 AGENT-09 AGENT-17 CITE-07",
    37: "DECISION-05 DECISION-13", 38: "CITE-11 CITE-12 CITE-13 CITE-14 CITE-15",
    39: "AGENT-06 AGENT-07 MODEL-17 PERF-10", 40: "AGENT-12 AGENT-14 AGENT-15 RECOVER-09",
    41: "APPROVAL-04 APPROVAL-05 APPROVAL-06 APPROVAL-07 APPROVAL-08 APPROVAL-10",
    42: "MEM-06 MEM-07 MEM-08 MEM-09 MEM-10 MEM-12 MEM-16",
    43: "MEM-08 MEM-09", 44: "MEM-16 MEM-17 MEM-18 SEC-13",
    45: "STUDY-13 GATE-D", 46: "STUDY-02 STUDY-03 STUDY-05 MODEL-13",
    47: "STUDY-07 STUDY-08 STUDY-10 STUDY-12", 48: "DECISION-01 DECISION-02 DECISION-03 TASK-QUIZ-04 TASK-CARD-04",
    49: "TASK-POD-01 TASK-POD-02 TASK-POD-03 TASK-POD-04 TASK-VIDEO-01 TASK-VIDEO-02 TASK-VIDEO-03 TASK-VIDEO-04 MEDIA-13",
    50: "FE-02 FE-09 FE-13 FE-20", 51: "OPSUI-01 OPSUI-02 OPSUI-04 OPSUI-06 OPSUI-07 OPSUI-08",
    52: "RECOVER-01 RECOVER-02 RECOVER-03 RECOVER-04 RECOVER-05 RECOVER-06 RECOVER-07 RECOVER-08",
    53: "SEC-02 SEC-05 SEC-07 SEC-09 SEC-10", 54: "GATE-F BASE-01 BASE-12 HUMAN-02 HUMAN-04 RESEARCH-03",
    55: "PERF-01 PERF-02 PERF-03 PERF-06 PERF-07 PERF-08 GATE-E",
}


def build():
    source = SOURCE.read_text(encoding="utf-8")
    old = re.findall(r"^\| (\d+) \| ([^|]+) \| ([^|]+) \|", source, re.M)
    ids = set(re.findall(r"^- \[[ x]\] \x60([^\x60]+)\x60", PLAN.read_text(encoding="utf-8"), re.M))
    assert len(old) == 55 and {int(row[0]) for row in old} == set(MAPPING) == set(range(1, 56))
    assert len(ids) == 644 and all(set(group.split()) <= ids for group in MAPPING.values())
    rows = [{"legacy_id": int(i), "title": title.strip(), "historical_status": status.strip(),
             "current_case_ids": MAPPING[int(i)].split(), "current_result_inherited": False} for i, title, status in old]
    return dict(passed=True, scope="Scope crosswalk only; no old AUTO/LIVE/partial row becomes current full PASS.",
                historical_sha256=hashlib.sha256(SOURCE.read_bytes()).hexdigest(), rows=rows)


def main(label):
    assert re.fullmatch(r"[A-Za-z0-9_-]+", label)
    result = build()
    out = ROOT / "server/evaluation/results/final_verification_campaign" / label
    out.mkdir(exist_ok=False)
    (out / "crosswalk.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    body = ["# Đối chiếu phạm vi 55 tiêu chí cũ", "", "Bảng này nối phạm vi kiểm, không kế thừa kết quả PASS. Trạng thái hiện tại phải xem ledger 644 mã.", "", "| Mục cũ | Phạm vi | Trạng thái lịch sử | Mã kiểm hiện tại |", "|---|---|---|---|"]
    body += [f"| {r['legacy_id']} | {r['title']} | {r['historical_status']} | " + ", ".join(f"`{c}`" for c in r["current_case_ids"]) + " |" for r in result["rows"]]
    (out / "crosswalk.md").write_text("\n".join(body) + "\n", encoding="utf-8")
    print(json.dumps(dict(passed=True, historical_rows=len(result["rows"]))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--label", required=True)
    main(parser.parse_args().label)

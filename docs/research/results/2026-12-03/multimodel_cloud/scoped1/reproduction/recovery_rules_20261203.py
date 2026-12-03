"""Pure selection rules: never replay an unknown generation outcome."""
from collections import defaultdict


def classify_calls(calls, outcomes):
    by_id = defaultdict(list)
    by_key = defaultdict(list)
    for outcome in outcomes:
        by_id[outcome.get("logical_id")].append(outcome)
    for call in calls:
        by_key[call["key"]].append(call)
    decisions = {}
    for key, history in by_key.items():
        call = history[-1]
        if key.startswith("product:"):
            continue
        sent = by_id.get(call.get("request_id"), [])
        if not call.get("error"):
            decisions[key] = "keep_existing_result"
        elif (sent and all(row.get("http_status") == 503 for row in sent)
              and call.get("physical_attempts") == len(sent)):
            decisions[key] = "recover_confirmed_503"
        elif call.get("physical_attempts") == 0 and not sent:
            decisions[key] = "resume_proven_unsent"
        else:
            decisions[key] = "hold_unknown_or_other_error"
    return decisions


def merged_rows(original, recovery):
    result = {row["key"]: {**row, "result_origin": "original"} for row in original}
    for row in recovery:
        result[row["key"]] = {**row, "result_origin": "recovery"}
    return list(result.values())


def product_coverage(cases):
    """Publication is not completion of the requested team work."""
    return {
        "finished": sum(row.get("status") != "started" for row in cases),
        "published": sum(row.get("status") == "published" for row in cases),
        "published_all_tasks_completed": sum(
            row.get("status") == "published"
            and all(task.get("status") == "completed" for task in row.get("team_tasks", []))
            for row in cases),
    }

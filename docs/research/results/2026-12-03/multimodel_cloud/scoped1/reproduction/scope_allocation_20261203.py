"""One model within a comparison; separate experiments may use other models."""
from copy import deepcopy
from collections import defaultdict
import hashlib

ALLOCATION = {
    "qa": ["gemini-2.5-flash", "gemini-3.1-flash-image"],
    "critic": ["gemini-2.5-flash-thinking"],
    "policy": ["gemini-3.5-flash-lite"],
    "product": ["gemini-3-flash"],
}
QA_SAMPLE_SEED = 20261203


def half_qa_cases(cases):
    """Hash-ranked half of each modality, without consulting answers or scores."""
    groups = defaultdict(list)
    seen = set()
    for case in cases:
        if case["case_id"] in seen:
            raise ValueError("DUPLICATE_CASE_ID")
        seen.add(case["case_id"])
        groups[case["modality"]].append(case)
    selected = set()
    for modality, group in groups.items():
        if len(group) % 2:
            raise ValueError("HALF_SAMPLE_REQUIRES_EVEN_MODALITY_GROUPS")
        ordered = sorted(group, key=lambda c: hashlib.sha256(
            (str(QA_SAMPLE_SEED) + "\0" + modality + "\0" + c["case_id"]).encode()).hexdigest())
        selected.update(c["case_id"] for c in ordered[:len(group) // 2])
    return [deepcopy(case) for case in cases if case["case_id"] in selected]


def restrict_selection(selection):
    value = deepcopy(selection)
    for model, record in value.items():
        for stage in ("recover_confirmed_503", "resume_unsent_or_unattempted"):
            for phase in record[stage]:
                if model not in ALLOCATION.get(phase, []):
                    record[stage][phase] = []
        if model not in ALLOCATION["product"]:
            record["unattempted_product"] = []
    return value


def selected_groups(groups):
    result = []
    for group in groups:
        for phase, models in ALLOCATION.items():
            if group["model"] in models and phase in group:
                result.append({"model": group["model"], "phase": phase, **group[phase]})
    return result

"""Select transport recovery from model-bound physical request evidence."""


def transport_recovery_keys(model, expected, calls, sends, outcomes, recorded):
    latest = {r["key"]: r for r in calls if r.get("model") == model}
    selected = []
    held = []
    for key in sorted(expected):
        call = latest.get(key)
        if call is None:
            held.append({"key": key, "reason": "no_audited_call"})
            continue
        if not call.get("error"):
            continue
        request_id = call.get("request_id")
        physical = {r["physical_id"]: r for r in sends
                    if r.get("model") == model and r.get("logical_id") == request_id}
        finished = {r["physical_id"]: r for r in outcomes
                    if r.get("model") == model and r.get("logical_id") == request_id}
        if (physical and physical.keys() == finished.keys()
                and call.get("physical_attempts") == len(physical)
                and all(r.get("http_status") == 503 and not r.get("transport_error_type")
                        for r in finished.values())):
            selected.append(key)
        elif not physical and not finished and call.get("physical_attempts") == 0:
            selected.append(key)
        elif key not in recorded:
            held.append({"key": key, "reason": "unknown_or_nonrecoverable_outcome"})
    return {"selected": selected, "held": held}


def merge_product_measurements(states, cloud_rerun, model):
    """Exclude a local misroute; overlay only provider-audited cloud reruns."""
    combined = {}
    excluded = []
    for name, state in states:
        calls = state.get("calls", [])
        if calls and any(c.get("provider") != "cloudcode" or c.get("model") != model for c in calls):
            excluded.extend({"key": r["key"], "measurement_attempt": name,
                             "reason": "provider_or_model_mismatch"} for r in state.get("cases", []))
            continue
        for row in state.get("cases", []):
            combined[row["key"]] = {**row, "measurement_attempt": name}
    if cloud_rerun:
        name, state = cloud_rerun
        calls = state.get("calls", [])
        if not calls or any(c.get("provider") != "cloudcode" or c.get("model") != model for c in calls):
            raise ValueError("CLOUD_RERUN_PROVIDER_NOT_VERIFIED")
        for row in state.get("cases", []):
            combined[row["key"]] = {**row, "measurement_attempt": name}
    return list(combined.values()), excluded


def account_attempt_paths(results):
    return sorted((p.parent for p in results.glob('multimodel_20261203_v6_accounts*/job.json')),
                  key=lambda p: int(p.name.rsplit('accounts', 1)[1]))


def account_continuation_decision(outcome):
    """Skip only this account's explicit block, never a service/global gate."""
    status = outcome.get('http_status')
    reasons = set(outcome.get('reason_codes') or [])
    if status == 429 and 'QUOTA_EXHAUSTED' in reasons:
        return 'exclude_quota_account'
    if status == 403 and 'VALIDATION_REQUIRED' in reasons:
        return 'exclude_account_requiring_manual_validation'
    return 'stop_and_inspect'

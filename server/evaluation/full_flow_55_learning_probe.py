"""Exercise Quiz, Flashcard, and Agent approval writes in the test workspace."""

from __future__ import annotations

import argparse
import asyncio
import json
from datetime import datetime, timezone
from pathlib import Path

import httpx

from evaluation.upload_chat_e2e import DEFAULT_USER_ID, _auth


async def run(args: argparse.Namespace) -> dict:
    headers = {"Authorization": f"Bearer {await _auth(DEFAULT_USER_ID)}"}
    base = args.base_url.rstrip("/")
    output: dict = {"tested_at": datetime.now(timezone.utc).isoformat(), "checks": {}}
    checks = output["checks"]

    async with httpx.AsyncClient(base_url=base, timeout=30.0, trust_env=False) as client:
        quiz_path = f"/api/v1/study/quizzes/{args.quiz_id}"
        deck_path = f"/api/v1/study/flashcards/{args.deck_id}"
        quiz = (await client.get(quiz_path, headers=headers)).json()
        deck = (await client.get(deck_path, headers=headers)).json()
        checks["quiz_loaded"] = len(quiz.get("questions") or []) > 0
        checks["flashcards_loaded"] = len(deck.get("cards") or []) > 0

        attempt = {
            "answers": [question["correct_index"] if index < 2 else (question["correct_index"] + 1) % len(question["options"])
                        for index, question in enumerate(quiz["questions"])],
            "duration_seconds": 90,
            "idempotency_key": "full55-server-graded-quiz-attempt-v1",
        }
        first = await client.patch(quiz_path + "/attempt", headers=headers, json=attempt)
        second = await client.patch(quiz_path + "/attempt", headers=headers, json=attempt)
        checks["quiz_attempt_idempotent"] = (
            first.status_code == second.status_code == 200
            and first.json().get("meta", {}).get("attempts") == second.json().get("meta", {}).get("attempts")
            and len(second.json().get("meta", {}).get("attempts") or []) == 1
            and second.json().get("last_score") == 2
            and second.json().get("last_total") == 3
        )
        output["quiz_attempt_statuses"] = [first.status_code, second.status_code]

        card_id = str((deck.get("cards") or [{}])[0].get("id") or "")
        card_path = deck_path + f"/cards/{card_id}"
        card_payload = {"status": "known", "idempotency_key": "full55-flashcard-review-20261005"}
        card_first = await client.patch(card_path, headers=headers, json=card_payload)
        card_second = await client.patch(card_path, headers=headers, json=card_payload)
        checks["flashcard_review_idempotent"] = (
            card_first.status_code == card_second.status_code == 200
            and card_first.json().get("cards") == card_second.json().get("cards")
            and (card_second.json().get("cards") or [{}])[0].get("review_count") == 1
            and (card_second.json().get("cards") or [{}])[0].get("status") == "known"
        )
        output["flashcard_statuses"] = [card_first.status_code, card_second.status_code]

        approval_path = f"/api/v1/agent-runs/{args.run_id}/approvals"
        approvals_response = await client.get(approval_path, headers=headers)
        approvals = approvals_response.json() if approvals_response.is_success else []
        approval = next(
            (item for item in approvals if item.get("status") in {"pending", "approved"}),
            None,
        )
        if approval is None:
            checks["approval_exists"] = False
            output["approval_status"] = approvals_response.status_code
        else:
            checks["approval_exists"] = True
            resolve_path = approval_path + f"/{approval['id']}"
            approval_payload = {"action": "approve", "comment": "Full55 workspace test"}
            resolved = await client.post(resolve_path, headers=headers, json=approval_payload)
            repeated = await client.post(resolve_path, headers=headers, json=approval_payload)
            checks["approval_idempotent"] = (
                resolved.status_code == repeated.status_code == 200
                and resolved.json().get("execution_job_id")
                == repeated.json().get("execution_job_id")
                and resolved.json().get("status") == "approved"
            )
            output["approval_statuses"] = [resolved.status_code, repeated.status_code]
            output["execution_job_id"] = resolved.json().get("execution_job_id") if resolved.is_success else None

    output["passed"] = sum(bool(value) for value in checks.values())
    output["total"] = len(checks)
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"SUMMARY {output['passed']}/{output['total']} {path}", flush=True)
    print(json.dumps({"checks": checks, "execution_job_id": output.get("execution_job_id")}), flush=True)
    return output


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--quiz-id", required=True)
    parser.add_argument("--deck-id", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    return parser.parse_args()


if __name__ == "__main__":
    asyncio.run(run(parse_args()))

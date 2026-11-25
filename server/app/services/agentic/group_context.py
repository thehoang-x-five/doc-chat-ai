"""Operational group state projected from authorized public work, not private traces.

The append-only outbox/Message ledger is authoritative. Rebuilding a projection
cannot overwrite a concurrent contribution or turn model prose into a decision.
"""
from app.services.agentic.chat_context import public_work_context


def assemble_group_context(context, transcript=()):
    group = context.group_snapshot
    if group is None:
        return None
    members = {str(member.agent_id): member for member in group.members}
    public = public_work_context(list(transcript), context, max_chars=6000)
    tasks = []
    for row in public:
        if row["kind"] == "request" and row.get("recipient_id") in members:
            tasks.append({"assignee_id": row["recipient_id"], "requester_id": row["author_id"],
                "task": row["content"], "exchange_id": row["exchange_id"], "status": "requested"})
        elif row["kind"] in {"response", "question", "file"}:
            tasks.append({"author_id": row["author_id"],
                "exchange_id": row["exchange_id"], "reply_to": row["reply_to"],
                **({"artifact_id": row["artifact_id"]} if row.get("artifact_id") else {}),
                "status": {"response": "response_published", "question": "question_published", "file": "file_published"}[row["kind"]]})
    replies = {task["reply_to"]: task for task in tasks if task.get("reply_to")}
    for task in tasks:
        if task.get("status") == "requested" and task["exchange_id"] in replies:
            reply = replies[task["exchange_id"]]
            task["status"] = reply["status"]
            task["result_exchange_id"] = reply["exchange_id"]
    return {"version": "group-context:v2", "room_id": str(context.conversation_id),
        "group_id": str(context.conversation_id), "group_identity": "room_bound",
        "config_revision": group.revision, "purpose": group.config.description,
        "coordinator_id": str(group.config.coordinator_id),
        "assignments": [{"agent_id": str(key), "focus": value}
            for key, value in group.config.member_instructions.items()
            if context.agent_snapshot and key == context.agent_snapshot.agent_id],
        "work_status": tasks[-16:],
        "pinned_sources": [str(entry.id) for entry in group.config.whiteboard],
        "status_semantics": "Publication is not proof of task completion or user approval. No private sessions are included."}

"""Local-only provider boundary with durable attempts and image-aware admission."""
import asyncio
import copy
import json
import sys
import time

import mixed_campaign as campaign

LOCK = asyncio.Lock()
QA_SCHEMA = {"type": "object", "properties": {
    "answers": {"type": "array", "items": {"type": "string"}},
    "citations": {"type": "string"}}, "required": ["answers", "citations"], "additionalProperties": False}


def prompt_estimate(messages, encoder):
    text_messages, images = [], 0
    for message in messages:
        content = message.get("content", "")
        if isinstance(content, list):
            text = []
            for part in content:
                if part.get("type") == "image_url":
                    images += 1
                elif part.get("type") == "text":
                    text.append(part["text"])
                else:
                    raise ValueError("LOCAL_UNKNOWN_CONTENT_PART")
            content = "\n".join(text)
        text_messages.append({"role": message["role"], "content": content})
    # Conservative admission estimate, not the model's billing/tokenizer count.
    return len(encoder.encode(json.dumps(text_messages, ensure_ascii=False), disallowed_special=())) + images * 2048, images


def action_schema(messages):
    for message in messages:
        content = message.get("content")
        if isinstance(content, str):
            try:
                value = json.loads(content)
                if isinstance(value, dict) and "action_schema" in value:
                    return value["action_schema"]
            except ValueError:
                pass
    return None


async def complete(messages, max_tokens=1536, schema=None, timeout_seconds=600, **kwargs):
    from app.services.core.tokenizer_cache import load_encoding
    from app.services.infrastructure.ai_providers.manager import record_generation_usage, current_model_used
    async with LOCK:
        estimate, images = prompt_estimate(messages, load_encoding("cl100k_base"))
        if estimate + max_tokens + 1024 > 16384:
            raise RuntimeError("LOCAL_CONTEXT_CAPACITY_REJECTED")
        payload = {"key": campaign.CURRENT["key"], "messages": messages, "max_tokens": max_tokens,
                   "schema": schema or action_schema(messages), "seed": 20261201,
                   "timeout": min(600, timeout_seconds or 600), "num_ctx": 16384}
        start = time.monotonic()
        row = {"key": payload["key"], "provider": "ollama", "model": "qwen3.5:9b",
               "request_sha256": campaign.digest(messages), "max_tokens": max_tokens,
               "estimated_input_tokens": estimate, "image_count": images,
               "estimator": "cl100k_text_plus_2048_per_image_not_provider_usage"}
        campaign.append("calls_started.jsonl", row)
        print("LOCAL_RPC " + json.dumps(payload, ensure_ascii=False), flush=True)
        line = await asyncio.to_thread(sys.stdin.readline)
        if not line:
            raise RuntimeError("LOCAL_BRIDGE_DISCONNECTED")
        result = json.loads(line)
        row = {**row, "wall_seconds": time.monotonic()-start,
               "error": result.get("error"), "usage": result.get("usage"),
               "done_reason": result.get("done_reason"),
               "load_seconds": result.get("load_seconds"), "eval_seconds": result.get("eval_seconds")}
        campaign.append("calls.jsonl", row)
        if result.get("error"):
            # A dead server stops the cohort; never turn subsequent cases into mass failures.
            raise ConnectionError(result["error"])
        record_generation_usage(**result["usage"])
        current_model_used.set("qwen3.5:9b")
        if result.get("done_reason") == "length":
            campaign.append("truncated_outputs.jsonl", {"key": payload["key"], "content": result["content"]})
            raise RuntimeError("LOCAL_OUTPUT_TRUNCATED")
        return result["content"], "ollama", "qwen3.5:9b"

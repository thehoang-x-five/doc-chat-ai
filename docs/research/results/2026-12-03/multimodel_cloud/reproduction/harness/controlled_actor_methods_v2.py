"""UNFROZEN candidate: whole ```json fences for action decisions only.

No inference, retries, field repair, prompt changes, or semantic relaxation.
This wraps the frozen v1 producer without modifying its module or globals.
Only whitespace-surrounded, complete, lowercase-json fenced blocks are
unwrapped. JSON parsing, duplicate-key rejection, schemas, scope, budgets,
pixels, and final answering remain v1 behavior. Final answers are untouched.
V7 is not modified; a new caller-owned pilot/admission is required to use this.
An observed fence failure is NOT established by this candidate's existence.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re

import controlled_actor_methods_v1 as parent


VERSION = 'controlled-actor-methods:v2-json-fence-candidate'
PARENT_SHA256 = '749c0749bc2cf9eb70e7b0165101df047041f8dd4ee5013aaeb02edb8e1991f5'
_WHOLE_FENCE = re.compile(r'```json[ \t]*\r?\n([\s\S]*?)\r?\n```')


def _unwrap_decision(raw):
    # Check the ORIGINAL response size, so fencing cannot bypass v1's bound.
    if not isinstance(raw, str) or len(raw.encode('utf-8')) > 4096:
        return raw
    match = _WHOLE_FENCE.fullmatch(raw.strip())
    return match[1] if match else raw


def parse_action(raw, variant, source_count):
    """Format-only normalization followed by the exact frozen strict parser."""
    return parent.parse_action(_unwrap_decision(raw), variant, source_count)


def method_declaration(variant='M03', *, model=parent.MODEL):
    declaration = parent.method_declaration(variant, model=model)
    declaration.update(schema=VERSION, candidate_only=True,
        parent_declaration_sha256=declaration.pop('declaration_sha256'),
        parent_adapter_sha256=PARENT_SHA256,
        action_format_policy='bare strict JSON or one whole lowercase-json fenced block; no prose',
        semantic_parser='unchanged frozen v1 strict JSON/schema/scope validation',
        action_size_limit='4096 UTF-8 bytes including any surrounding fence/whitespace',
        prompts_unchanged=True, final_answer_format_unchanged=True)
    declaration['declaration_sha256'] = hashlib.sha256(json.dumps(
        declaration, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()
    return declaration


async def run(question, evidence, transport_call, variant='M03', *, plan=None,
              budget_state=None, input_estimator=None, deadline_monotonic=None):
    if hashlib.sha256(Path(parent.__file__).read_bytes()).hexdigest() != PARENT_SHA256:
        raise parent.ActorProtocolError('PARENT_ADAPTER_FINGERPRINT_MISMATCH')
    action_system = parent._action_system(variant)

    async def decision_format_transport(messages, max_tokens=1536):
        # Exactly one original callback invocation; never normalize final text.
        is_decision = bool(messages and messages[0].get('role') == 'system'
                           and messages[0].get('content') == action_system)
        raw = await transport_call(messages, max_tokens=max_tokens)
        return _unwrap_decision(raw) if is_decision else raw

    result = await parent.run(question, evidence, decision_format_transport, variant,
        plan=plan, budget_state=budget_state, input_estimator=input_estimator,
        deadline_monotonic=deadline_monotonic)
    if result.get('method') is not None:
        result['method'] = method_declaration(variant, model=result['method']['model'])
    return result

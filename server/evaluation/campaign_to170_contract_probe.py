"""Actual planner and memory scheduling gate, with labelled queue/DB doubles."""
import argparse
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

from app.services.agentic.contracts import ExecutionContext
from app.services.agents.coordinator_agent import CoordinatorAgent
from app.services.conversation.chat_pipeline import ChatPipeline
from evaluation.runner import _source_fingerprint


async def run(output):
    out = Path(output)
    out.mkdir(parents=True, exist_ok=False)
    before = _source_fingerprint()
    checks = []
    error = None
    try:
        context = ExecutionContext(user_id=uuid4(), workspace_id=uuid4(), chat_mode='hybrid', workflow_variant='p3')
        for goal in ('Compare two documents and verify their differences', 'Define an exact formula', 'What should I learn next?'):
            plan = CoordinatorAgent().create_typed_plan(goal, context, 8, needs_learning_decision='learn next' in goal)
            keys = {s.step_key for s in plan.tasks}
            checks.append({'name': 'typed_goal_plan_' + str(len(checks)), 'passed': plan.goal == goal
                and all(s.objective and s.task_type and set(s.depends_on) <= keys for s in plan.tasks)
                and any(s.step_key == 'draft_answer' and s.depends_on for s in plan.tasks)
                and plan.tasks[-1].agent == 'CriticVerificationAgent', 'case_ids': ['AGENT-01']})
        from app.queue.tasks import memori_tasks
        for content, expected in [('Hãy nhớ rằng tôi đang học JavaScript mỗi tối', 1),
                                  ('My goal is to pass the machine learning exam', 1),
                                  ('Tóm tắt chương này giúp tôi', 0), ('Xin chào', 0)]:
            session = AsyncMock()
            session.in_transaction = MagicMock(return_value=False)
            pipeline = ChatPipeline(session)
            pipeline._current_runtime_metadata = {}
            pipeline._current_request_metadata = {'mode': 'hybrid'}
            pipeline._memory_extraction_context = (uuid4(), context.workspace_id, context.user_id)
            pipeline._current_user_content = content
            pipeline._current_user_message_id = uuid4()
            pipeline._memory_extraction_queued = False
            message = SimpleNamespace(id=uuid4(), provider='fixture', model='fixture', latency_ms=1, message_metadata={})
            with patch.object(memori_tasks.extract_memori_facts_task, 'delay') as extract, \
                 patch.object(memori_tasks.create_rolling_summary_task, 'delay'), \
                 patch.object(memori_tasks.auto_title_conversation_task, 'delay'):
                await pipeline._emit_saved_and_schedule_summary(message, pipeline._memory_extraction_context[0])
                await pipeline._emit_saved_and_schedule_summary(message, pipeline._memory_extraction_context[0])
                okay = extract.call_count == expected
                if expected:
                    okay = okay and extract.call_args.kwargs['user_id'] == str(context.user_id)
                    okay = okay and extract.call_args.kwargs['trigger_message_id'] == str(pipeline._current_user_message_id)
            checks.append({'name': 'memory_signal_queues_once_' + str(len(checks)), 'passed': okay, 'case_ids': ['MEM-06'],
                'scope': 'Actual save/schedule gate; message persistence and queue delivery are labelled doubles, no extraction model called.'})
    except Exception as exc:
        error = type(exc).__name__
    result = {'source_before': before, 'source_after': _source_fingerprint(), 'checks': checks, 'error_type': error,
        'passed': error is None and len(checks) == 7 and all(c['passed'] for c in checks) and before == _source_fingerprint(),
        'scope': 'Actual typed coordinator plan and background memory scheduling. Labelled DB/queue doubles; no conversation generation or worker extraction claim.'}
    (out / 'probe.json').write_text(json.dumps(result, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(result))
    return result['passed']


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', required=True)
    raise SystemExit(0 if asyncio.run(run(parser.parse_args().output_dir)) else 1)

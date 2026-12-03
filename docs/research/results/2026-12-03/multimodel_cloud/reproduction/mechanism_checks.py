"""Seeded checks of real budget leases; not a benchmark of model intelligence."""
import json
import random
from pathlib import Path
import sys
sys.path.insert(0, '/app')
from app.services.agentic.contracts import RunBudget
from app.services.agentic.budget import BudgetTracker, BudgetExceeded
from app.services.agentic.team_budget import reserve_team_budget, settle_team_budget, TeamCapacityError

ROOT = Path('/tmp/thedocai-mixed-evaluation-20261201/results/offline_20261202')
ROOT.mkdir(exist_ok=True)
rng = random.Random(20261201)
rows = []
for case in range(500):
    count = rng.randint(1, 7)
    root = BudgetTracker(RunBudget(max_steps=20, max_tool_calls=12, max_input_tokens=64000,
                                  max_output_tokens=10000, max_cost_usd=10, timeout_seconds=240))
    before = dict(vars(root.usage))
    row = {'case': case, 'workers': count, 'evaluation_type': 'seeded_software_check'}
    try:
        leases = reserve_team_budget(root, count, input_reserve=6000)
        disjoint = (sum(c.budget.max_input_tokens for c in leases)+6000 <= root.budget.max_input_tokens
                    and sum(c.budget.max_output_tokens for c in leases)+1500 <= root.budget.max_output_tokens)
        deadline = all(c.started == root.started for c in leases)
        expected_inputs = expected_outputs = 0
        for child in leases:
            child.consume_step()
            inputs = rng.randint(0, child.budget.max_input_tokens)
            outputs = rng.randint(0, child.budget.max_output_tokens)
            child.consume_tokens(inputs, outputs)
            expected_inputs += inputs
            expected_outputs += outputs
        settle_team_budget(root, leases)
        row['checks'] = {'disjoint_capacity': disjoint, 'shared_deadline': deadline,
            'input_reservation_refunded': root.usage.input_tokens == expected_inputs,
            'output_reservation_refunded': root.usage.output_tokens == expected_outputs,
            'dispatch_tool_accounted': root.usage.tool_calls == count}
        probe = BudgetTracker(RunBudget(max_input_tokens=1000))
        probe.consume_tokens(1000)
        try:
            probe.consume_tokens(1)
            row['checks']['reject_unsent_overflow'] = False
        except BudgetExceeded:
            row['checks']['reject_unsent_overflow'] = probe.usage.input_tokens == 1000
        row['passed'] = all(row['checks'].values())
    except Exception as exc:
        row.update(passed=False, error_type=type(exc).__name__, error_code=str(exc))
    rows.append(row)
(ROOT/'budget_raw.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows), encoding='utf-8')
summary = {'seed': 20261201, 'type': 'software_checks_not_live_team_quality', 'cases': 500,
    'passed': sum(r['passed'] for r in rows), 'failed': sum(not r['passed'] for r in rows), 'cloud_calls': 0}
(ROOT/'budget_summary.json').write_text(json.dumps(summary, indent=2), encoding='utf-8')
print(json.dumps(summary), flush=True)

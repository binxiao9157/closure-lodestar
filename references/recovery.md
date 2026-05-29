# Recovery Protocol

Run recovery when the user says continue, resume, status, or when context may have been compacted.

## Files To Read

1. `task_plan.md`
2. `findings.md`
3. `progress.md`
4. `docs/plans/impl_plan_index.md`
5. `.closure-lodestar/task-ledgers.json`

Then run:

```bash
python3 ~/.codex/skills/closure-lodestar/scripts/recover.py --workspace .
```

Use `--write` when the recovery report should become a durable progress checkpoint.

## Decision Rules

- If any mapped recursive ledger has `next_action` other than `none`, continue that exact recursive action.
- If a ledger is invalid, fix the ledger issue before editing project code.
- If all mapped ledgers are closed, run Lodestar Review before final delivery.
- If a recursive next action implies scope drift, update Lodestar files and return to Plan before continuing implementation.

## Status Response Shape

Report:

- Current Lodestar goal, mode, phase, task, and blocker.
- Each mapped task ledger and its `next_action`.
- The single next action the agent will perform.
- Any validation failure or scope drift.

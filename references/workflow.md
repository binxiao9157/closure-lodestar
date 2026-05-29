# Closure Lodestar Workflow

## Core Loop

The user should not have to remember this loop. Codex runs it after the user invokes `$closure-lodestar` with a goal.

Use Lodestar as the outer loop:

1. Explore: clarify the project goal and record confirmed requirements in Lodestar files.
2. Plan: create `docs/plans/impl_plan_index.md` and `task_N.md` files.
3. Execute: for each complex task, optionally attach a recursive ledger.
4. Review: perform Lodestar-level code review, simplification pass, and test plan after tasks close.

Use Recursive Closure as the inner loop for one task:

1. `ledger.py next`
2. Do the current `next_action`
3. Record the action through `ledger.py`
4. `ledger.py next`
5. Sync summary to `progress.md`
6. Repeat until `next_action=none`

After project bootstrap, continue into the first current task action. Do not end the turn merely because Lodestar files and ledgers were created, unless the user explicitly requested setup only.

## Bootstrap A Project

Prefer the wrapper:

```bash
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py init \
  --goal "Deliver the requested complex code change" \
  --task "Implement core behavior::Build the smallest complete implementation slice" \
  --task "Verify delivery::Run tests, close gaps, and prepare review"
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py ledgers
```

Create Lodestar files and task files:

```bash
python3 ~/.codex/skills/closure-lodestar/scripts/init_lodestar_project.py \
  --goal "Deliver the requested complex code change" \
  --task "Implement core behavior::Build the smallest complete implementation slice" \
  --task "Verify delivery::Run tests, close gaps, and prepare review"
```

Create ledgers for all generated task files:

```bash
python3 ~/.codex/skills/closure-lodestar/scripts/init_task_ledgers.py --workspace . --language zh
```

The mapping file lives at `.closure-lodestar/task-ledgers.json`.

`closure.py next` should route to the ledger mapped from `task_plan.md`'s current `Task`. The recursive workspace active ledger is an implementation detail and may point at the last ledger created during batch initialization.

## When To Start A Recursive Ledger

Start a ledger when the current Lodestar Task has any of these properties:

- Broad implementation scope or multiple unknowns.
- Natural subproblems that may need their own result/check cycle.
- Verification could discover follow-up work.
- The user cares about resumability or a dashboard.
- The task would otherwise make `task_N.md` too detailed or too volatile.

Keep a simple Lodestar Step without a ledger when the work is a small, direct edit with obvious verification.

## Completion Rule

A recursive ledger is closed when `ledger.py next` reports `next_action=none` after validation. A Lodestar Step or Task may then be marked complete if:

- The recursive root problem is done.
- `ledger.py validate` passes.
- A summary checkpoint has been appended to `progress.md`.
- Any artifacts, tests, or known residual risks are reflected in Lodestar files.

Do not skip Lodestar Review just because recursive `check_success` passed.

## Dashboard

Render a static dashboard:

```bash
python3 ~/.codex/skills/closure-lodestar/scripts/render_dashboard.py --workspace .
```

Serve a live dashboard:

```bash
python3 ~/.codex/skills/closure-lodestar/scripts/render_dashboard.py --workspace . --serve --open
```

The dashboard reads `.complex-problems/`; Lodestar files remain the project memory.

## Drift Rule

If recursive execution discovers that the task goal, architecture, dependencies, or file scope changed, pause the inner loop and update Lodestar. Project-level drift belongs to Lodestar Explore/Plan, not to ad hoc recursive follow-ups.

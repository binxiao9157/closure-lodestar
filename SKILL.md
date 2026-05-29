---
name: closure-lodestar
description: "Coordinate complex development work by combining Lodestar's project-level Explore/Plan/Execute/Review protocol with Closure Lodestar's own CLI ledger, next_action scheduler, recursive subproblems, results, checks, follow-ups, and dashboard. Use when a task is multi-step, ambiguous, resumable, implementation-heavy, needs both durable Lodestar files and recursive ticket/result/check closure, or when the user asks to fuse Lodestar with recursive closure."
---

# Closure Lodestar

## Mission

Use this skill as a source-owned workflow: Lodestar remains the outer project protocol, and Closure Lodestar's own ledger engine becomes the inner task-closure engine.

```text
Lodestar files decide: goal, phase, scope, project progress, review readiness.
Recursive ledger decides: legal next action for one complex task or subproblem.
```

Do not let both systems act as the same authority. A Lodestar Task may own one recursive ledger, but a recursive ledger must not replace Lodestar's project-level status files.

## Quick Start For Users

Normal usage is one sentence. The user describes the goal; Codex runs the workflow.

Say:

```text
[$closure-lodestar] 用 Closure Lodestar 管理这个复杂代码任务：<目标>
```

Codex should then:

1. Initialize or read Lodestar files.
2. Create recursive ledgers for tasks that need closure tracking.
3. Follow `ledger.py next` one action at a time.
4. Sync progress after state changes.
5. Keep going until the current bounded task is closed, blocked, or needs user input.
6. Report the current task, ledger, next action, evidence, and remaining risk.

Codex should not stop after scaffolding unless the user explicitly asked only to initialize. After `init` and `ledgers`, immediately inspect the current task's `next_action` and continue the first useful action.

## Installation Reference

For human installation or distribution in Codex, read [references/install-codex.zh-CN.md](references/install-codex.zh-CN.md). Keep installation details there; this file should stay focused on runtime behavior after the skill has triggered.

## Manual Shortcut

Manual use is optional. If a human wants to drive the workflow directly, use only `closure.py`:

```bash
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py init \
  --workspace . \
  --goal "Ship the requested complex code change" \
  --task "Implement feature::Build the core behavior" \
  --task "Verify delivery::Run tests and close gaps"

python3 ~/.codex/skills/closure-lodestar/scripts/closure.py ledgers --workspace .
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py next --workspace . --json
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py sync --workspace . --task-file docs/plans/task_01_example.md
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py recover --workspace .
python3 ~/.codex/skills/closure-lodestar/scripts/closure.py dashboard --workspace .
```

Do not ask the user to run the internal scripts unless debugging requires it.

## Codex Operating Flow

When this skill triggers, Codex should do the operational work:

1. Run `closure.py check` or `closure.py recover` if state already exists.
2. If no Lodestar files exist, run `closure.py init` with a small task breakdown.
3. Run `closure.py ledgers` for task files that need recursive closure.
4. Run `closure.py next --json` and perform exactly that recursive action.
5. Run `closure.py sync` after each state-changing recursive action.
6. Run `closure.py dashboard` after meaningful progress or when the user asks.
7. Continue until the current task ledger reports `next_action=none`, then advance Lodestar to the next task.

Completion is not "we reached the next task." Completion requires every mapped task ledger to report `next_action=none`, `closure.py check` to pass, the smoke test to pass, and Lodestar to enter Review/final reporting.

## Internal Commands

These are implementation details for Codex or debugging. Prefer `closure.py` in normal use.

1. Initialize or read Lodestar context first:

   ```bash
   python3 ~/.codex/skills/closure-lodestar/scripts/init_lodestar_project.py \
     --goal "Ship the requested complex code change" \
     --task "Implement feature::Build the core behavior" \
     --task "Verify delivery::Run tests and close gaps"
   ```

   When files already exist, read:
   - `task_plan.md`
   - `findings.md`
   - `progress.md`
   - `docs/plans/impl_plan_index.md`
   - the current `docs/plans/task_N*.md`
2. Create ledgers for task files:

   ```bash
   python3 ~/.codex/skills/closure-lodestar/scripts/init_task_ledgers.py --language zh
   ```

   Or initialize a single current task:

   ```bash
   python3 ~/.codex/skills/closure-lodestar/scripts/init_task_ledger.py --task-file docs/plans/task_01_example.md --language zh
   ```

3. Drive implementation through recursive closure:

   ```bash
   python3 ~/.codex/skills/closure-lodestar/scripts/closure_ledger.py next --json
   ```

   Do exactly one returned `next_action`, record it through `ledger.py`, then run `next` again.

4. After every state-changing recursive command bundle, sync a short summary back to Lodestar:

   ```bash
   python3 ~/.codex/skills/closure-lodestar/scripts/sync_recursive_to_lodestar.py --task-file docs/plans/task_01_example.md
   ```

5. When `ledger.py next` returns `next_action=none`, run recursive validation/render/status, then finish the corresponding Lodestar Step or Task and continue Lodestar Review as usual.
6. Render a dashboard when the user wants visibility:

   ```bash
   python3 ~/.codex/skills/closure-lodestar/scripts/render_dashboard.py --workspace . --out .complex-problems/dashboard.html
   ```

7. Resume from disk with the recovery report:

   ```bash
   python3 ~/.codex/skills/closure-lodestar/scripts/recover.py --workspace . --write
   ```

## Authority Boundaries

- Lodestar owns project intent, phase transitions, scope guard, architectural decisions, code review, final test plan, and session recovery.
- Recursive Closure owns problem/ticket/result/check/follow-up legality inside a single bounded work package.
- `state.json` is machine state; recursive Markdown package files are semantic evidence; Lodestar Markdown files are project-level memory.
- `.complex-problems/` is not the only truth for the project. Treat it as the inner ledger for the current complex task.
- Recursive `check_success` does not replace Lodestar Review. It proves a problem package closed; Lodestar Review proves the project remains coherent.

Read [references/workflow.md](references/workflow.md) for the full loop, [references/mapping.md](references/mapping.md) for state mapping, [references/sync-policy.md](references/sync-policy.md) for what to sync, and [references/recovery.md](references/recovery.md) for resume behavior.

## Operating Rules

- Run `ledger.py next` before any recursive state-changing command.
- Default `closure.py next` and `closure.py sync` to the ledger mapped from `task_plan.md`'s current `Task`, not to recursive-closure's global active ledger.
- Do exactly one `next_action` at a time.
- Do not edit `.complex-problems/**/state.json` or `views/*.md` directly.
- Write complete Markdown bodies for recursive problem, ticket, result, and check commands.
- Update Lodestar progress after recursive state changes, but keep summaries compact.
- Mark a Lodestar Step complete only after the relevant recursive ledger reaches `next_action=none` or the task explicitly decides the ledger is no longer needed.
- Do not claim final completion until every mapped task ledger is closed and `closure.py check` reports `all-task-ledgers-closed`.
- If recursive work discovers project-level scope drift, stop the recursive loop, record the blocker in Lodestar, and return to Lodestar Explore or Plan.

## Bundled Scripts

- `scripts/init_task_ledger.py`: create a recursive ledger from a Lodestar task file or standalone problem body.
- `scripts/closure.py`: friendly wrapper for init, ledgers, next, sync, recover, dashboard, and check.
- `scripts/init_task_ledgers.py`: create recursive ledgers for every `docs/plans/task_*.md` file.
- `scripts/init_lodestar_project.py`: initialize Lodestar files, plan index, task files, and the task-ledger mapping.
- `scripts/sync_recursive_to_lodestar.py`: append a compact recursive ledger status checkpoint to `progress.md`.
- `scripts/render_dashboard.py`: call the Closure Lodestar dashboard renderer for the workspace.
- `scripts/render_dashboard.mjs`: render or serve the dashboard from `.complex-problems/`.
- `scripts/closure_ledger.py`: Closure Lodestar's source-owned ledger engine.
- `scripts/recover.py`: print or write a complete resume report from Lodestar files plus mapped ledgers.
- `scripts/check_closure_lodestar.py`: verify the wrapper setup, self-owned ledger runtime, ledger validity, and Lodestar sync signals.

These scripts use Closure Lodestar's own runtime in `scripts/` and `references/workers/` by default. The legacy `--recursive-skill-dir` option and `RECURSIVE_CLOSURE_SKILL_DIR` environment variable are kept only for compatibility/debugging with alternate ledger runtimes.

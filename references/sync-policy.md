# Sync Policy

## What To Sync

After recursive state changes, append a compact checkpoint to `progress.md`:

- Timestamp.
- Ledger ID.
- Linked Lodestar task file if known.
- Root problem status.
- Current `next_action`.
- Current `next_instruction` summary.
- Open problem counts.

Also update `.closure-lodestar/task-ledgers.json` with:

- Task file path.
- Ledger ID and ledger path.
- Last seen `next_action`.
- Last seen scheduler status.

## What Not To Sync

Do not copy full recursive problem, ticket, result, or check bodies into Lodestar files. Keep detailed recursive evidence inside the ledger package. Only copy summaries, decisions, blockers, and final outcomes.

Do not edit Lodestar plan files automatically from sync unless the user explicitly asks. The agent should still perform Lodestar Step marking and Review intentionally.

## Sync Timing

Sync:

- After `init_task_ledger.py`.
- After each state-changing recursive command bundle.
- Before ending the session.
- Before marking a Lodestar Step or Task complete.

Use `recover.py --write` after context compression or a new session to add a recovery checkpoint to `progress.md`.

Skip sync only for read-only commands such as `next`, `status`, `validate`, and `render`, unless the user asked for a status checkpoint.

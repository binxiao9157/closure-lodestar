#!/usr/bin/env python3
"""Append a compact recursive-ledger checkpoint to Lodestar progress.md."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from common import active_ledger_path, ledger_state, recursive_ledger_script, relpath, run_ledger_next, update_task_mapping


def summarize_state(state: dict[str, Any]) -> dict[str, int]:
    problems = state.get("problems", {})
    tickets = state.get("tickets", {})
    return {
        "problems_total": len(problems),
        "problems_done": sum(1 for p in problems.values() if p.get("status") == "done"),
        "problems_open": sum(1 for p in problems.values() if p.get("status") != "done"),
        "problems_blocked": sum(1 for p in problems.values() if p.get("status") == "blocked"),
        "tickets_total": len(tickets),
        "tickets_done": sum(1 for t in tickets.values() if t.get("status") == "done"),
    }


def append_checkpoint(progress_file: Path, text: str) -> None:
    if progress_file.exists():
        old = progress_file.read_text(encoding="utf-8")
        sep = "\n\n" if not old.endswith("\n\n") else ""
        if old.endswith("\n") and not old.endswith("\n\n"):
            sep = "\n"
        progress_file.write_text(old + sep + text, encoding="utf-8")
    else:
        progress_file.write_text("# Progress\n\n" + text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", default=".", help="Workspace root, usually the Lodestar project root.")
    parser.add_argument("--ledger", help="Ledger path or ID directory. Defaults to active ledger.")
    parser.add_argument("--dir", default=".complex-problems", help="Ledger base directory relative to workspace.")
    parser.add_argument("--progress-file", default="progress.md", help="Lodestar progress file path.")
    parser.add_argument("--task-file", help="Linked Lodestar task file to mention in the checkpoint.")
    parser.add_argument("--dry-run", action="store_true", help="Print checkpoint without writing progress.md.")
    parser.add_argument("--recursive-skill-dir")
    args = parser.parse_args()

    workspace = Path(args.workspace).expanduser().resolve()
    ledger_script = recursive_ledger_script(args.recursive_skill_dir)
    if not ledger_script.exists():
        print(f"recursive ledger script not found: {ledger_script}", file=sys.stderr)
        return 2

    try:
        ledger_path = active_ledger_path(workspace, args.dir, args.ledger)
        state = ledger_state(ledger_path)
        next_item = run_ledger_next(workspace, ledger_script, ledger_path)
    except Exception as exc:  # noqa: BLE001 - command-line utility should report concise failures.
        print(f"sync failed: {exc}", file=sys.stderr)
        return 1

    counts = summarize_state(state)
    timestamp = datetime.now().astimezone().isoformat(timespec="seconds")
    task_line = f"- Lodestar task: `{args.task_file}`\n" if args.task_file else ""
    instruction = next_item.get("next_instruction", "").replace("\n", " ").strip()
    if len(instruction) > 500:
        instruction = instruction[:497] + "..."

    checkpoint = (
        f"## Recursive Closure Checkpoint - {timestamp}\n\n"
        f"- Ledger: `{state.get('ledger_id', ledger_path.name)}`\n"
        f"{task_line}"
        f"- Root: `{state.get('root_id')}` / {state.get('problems', {}).get(state.get('root_id'), {}).get('status', 'unknown')}\n"
        f"- Next action: `{next_item.get('next_action')}`\n"
        f"- Counts: {counts['problems_done']}/{counts['problems_total']} problems done, "
        f"{counts['problems_blocked']} blocked, {counts['tickets_done']}/{counts['tickets_total']} tickets done\n"
        f"- Next instruction: {instruction}\n\n"
    )

    if args.dry_run:
        print(checkpoint, end="")
        return 0

    if args.task_file:
        update_task_mapping(
            workspace,
            args.task_file,
            state.get("ledger_id", ledger_path.name),
            relpath(ledger_path, workspace),
            next_action=next_item.get("next_action"),
            status=next_item.get("status"),
        )

    progress_file = (workspace / args.progress_file).resolve()
    append_checkpoint(progress_file, checkpoint)
    print(f"synced recursive checkpoint to {progress_file}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

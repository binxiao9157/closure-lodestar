#!/usr/bin/env python3
"""Recover Closure Lodestar context from Lodestar files and recursive ledgers."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

from common import (
    ledger_state,
    load_mapping,
    lodestar_status,
    now_iso,
    recursive_ledger_script,
    relpath,
    run_ledger_next,
    validate_ledger,
)


def progress_append(workspace: Path, report: str) -> None:
    path = workspace / "progress.md"
    prefix = "" if path.exists() else "# Progress\n\n"
    old = path.read_text(encoding="utf-8") if path.exists() else ""
    sep = "\n\n" if old and not old.endswith("\n\n") else ""
    if old.endswith("\n") and not old.endswith("\n\n"):
        sep = "\n"
    path.write_text(prefix + old + sep + report + "\n", encoding="utf-8")


def ledger_report(workspace: Path, ledger_script: Path, entry: dict[str, Any]) -> list[str]:
    lines: list[str] = []
    ledger_path_value = entry.get("ledger_path")
    if not ledger_path_value:
        lines.append("- Ledger: pending")
        return lines
    ledger_path = (workspace / ledger_path_value).resolve()
    if not (ledger_path / "state.json").exists():
        lines.append(f"- Ledger: `{ledger_path_value}` missing")
        return lines
    state = ledger_state(ledger_path)
    ok, validation = validate_ledger(workspace, ledger_script, ledger_path)
    try:
        next_item = run_ledger_next(workspace, ledger_script, ledger_path)
        next_action = next_item.get("next_action")
        title = next_item.get("title")
    except Exception as exc:  # noqa: BLE001
        next_action = f"error: {exc}"
        title = state.get("problems", {}).get(state.get("root_id"), {}).get("title", "unknown")
    problems = state.get("problems", {})
    done = sum(1 for p in problems.values() if p.get("status") == "done")
    blocked = sum(1 for p in problems.values() if p.get("status") == "blocked")
    lines.append(f"- Ledger: `{relpath(ledger_path, workspace)}`")
    lines.append(f"- Root: {title}")
    lines.append(f"- Next action: `{next_action}`")
    lines.append(f"- Problems: {done}/{len(problems)} done, {blocked} blocked")
    lines.append(f"- Validate: {'ok' if ok else validation}")
    return lines


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", default=".")
    parser.add_argument("--write", action="store_true", help="Append the recovery report to progress.md.")
    parser.add_argument("--recursive-skill-dir")
    args = parser.parse_args()

    workspace = Path(args.workspace).expanduser().resolve()
    ledger_script = recursive_ledger_script(args.recursive_skill_dir)
    if not ledger_script.exists():
        print(f"recursive ledger script not found: {ledger_script}", file=sys.stderr)
        return 2

    status = lodestar_status(workspace)
    mapping = load_mapping(workspace)
    lines = [f"## Closure Lodestar Recovery - {now_iso()}", ""]
    if status:
        lines.extend([
            f"- Goal: {status.get('Goal', status.get('Current Goal', '?'))}",
            f"- Mode: {status.get('Mode', status.get('Current Mode', '?'))}",
            f"- Phase: {status.get('Phase', status.get('Current Phase', '?'))}",
            f"- Task: {status.get('Task', status.get('Current Task', '?'))}",
            f"- Blockers: {status.get('Blockers', status.get('Blocker', 'None'))}",
            "",
        ])
    else:
        lines.extend(["- Lodestar status: not initialized", ""])

    tasks = mapping.get("tasks", {})
    if not tasks:
        lines.append("- Recursive task mapping: none")
    for task_file, entry in sorted(tasks.items()):
        lines.append(f"### {task_file}")
        lines.extend(ledger_report(workspace, ledger_script, entry))
        lines.append("")

    lines.extend([
        "### Resume Protocol",
        "1. If a ledger has a non-`none` next action, run `ledger.py next` and perform exactly that action.",
        "2. After each recursive state change, run `sync_recursive_to_lodestar.py`.",
        "3. If all mapped ledgers report `next_action=none`, run Lodestar Review before final delivery.",
    ])
    report = "\n".join(lines).rstrip() + "\n"
    print(report, end="")
    if args.write:
        progress_append(workspace, report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

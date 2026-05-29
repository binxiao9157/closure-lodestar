#!/usr/bin/env python3
"""Create recursive ledgers for Lodestar task files and record the mapping."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

from common import active_ledger_path, relpath, recursive_ledger_script, run_ledger_next, update_task_mapping


def task_files(workspace: Path, pattern: str) -> list[Path]:
    return sorted(path for path in workspace.glob(pattern) if path.is_file())


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", default=".")
    parser.add_argument("--tasks-glob", default="docs/plans/task_*.md")
    parser.add_argument("--task-file", action="append", help="Specific task file. Repeatable.")
    parser.add_argument("--language", default="zh")
    parser.add_argument("--effort", default="medium", choices=["low", "medium", "high", "extra-high"])
    parser.add_argument("--dir", default=".complex-problems")
    parser.add_argument("--force", action="store_true", help="Create a new ledger even if mapping already exists.")
    parser.add_argument("--recursive-skill-dir")
    args = parser.parse_args()

    workspace = Path(args.workspace).expanduser().resolve()
    ledger_script = recursive_ledger_script(args.recursive_skill_dir)
    if not ledger_script.exists():
        print(f"recursive ledger script not found: {ledger_script}", file=sys.stderr)
        return 2

    selected = [(workspace / item).resolve() for item in args.task_file] if args.task_file else task_files(workspace, args.tasks_glob)
    if not selected:
        print("no task files found", file=sys.stderr)
        return 1

    init_one = Path(__file__).resolve().parent / "init_task_ledger.py"
    failures = 0
    batch_stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    for index, task in enumerate(selected, start=1):
        rel_task = relpath(task, workspace)
        mapping_path = workspace / ".closure-lodestar" / "task-ledgers.json"
        mapped = {}
        if mapping_path.exists():
            mapped = json.loads(mapping_path.read_text(encoding="utf-8")).get("tasks", {}).get(rel_task, {})
        ledger_path_value = mapped.get("ledger_path")
        if ledger_path_value and not args.force and (workspace / ledger_path_value / "state.json").exists():
            print(f"skip existing ledger for {rel_task}: {ledger_path_value}")
            continue

        result = subprocess.run(
            [
                sys.executable,
                str(init_one),
                "--workspace",
                str(workspace),
                "--task-file",
                rel_task,
                "--language",
                args.language,
                "--effort",
                args.effort,
                "--dir",
                args.dir,
                "--ledger-id",
                f"L{batch_stamp}-{index:02d}",
            ] + (["--recursive-skill-dir", args.recursive_skill_dir] if args.recursive_skill_dir else []),
            text=True,
            capture_output=True,
            check=False,
        )
        if result.stdout:
            print(result.stdout, end="")
        if result.stderr:
            print(result.stderr, end="", file=sys.stderr)
        if result.returncode != 0:
            failures += 1
            continue

        try:
            ledger_path = active_ledger_path(workspace, args.dir)
            next_item = run_ledger_next(workspace, ledger_script, ledger_path)
            update_task_mapping(
                workspace,
                rel_task,
                ledger_path.name,
                relpath(ledger_path, workspace),
                next_action=next_item.get("next_action"),
                status=next_item.get("status"),
            )
            print(f"mapped {rel_task} -> {ledger_path.name}")
        except Exception as exc:  # noqa: BLE001
            print(f"failed to map {rel_task}: {exc}", file=sys.stderr)
            failures += 1

    return 1 if failures else 0


if __name__ == "__main__":
    raise SystemExit(main())

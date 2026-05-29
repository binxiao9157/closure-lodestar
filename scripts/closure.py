#!/usr/bin/env python3
"""Friendly command wrapper for Closure Lodestar."""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

from common import current_task_file, mapped_ledger_for_task, recursive_ledger_script


SCRIPT_DIR = Path(__file__).resolve().parent


def add_common_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--workspace", default=".", help="Workspace root.")
    parser.add_argument("--recursive-skill-dir", help="Legacy debug override for an alternate ledger runtime directory.")


def run_script(name: str, args: list[str]) -> int:
    script = SCRIPT_DIR / name
    result = subprocess.run([sys.executable, str(script), *args], text=True, check=False)
    return result.returncode


def run_next(args: argparse.Namespace) -> int:
    ledger_script = recursive_ledger_script(args.recursive_skill_dir)
    cmd = [sys.executable, str(ledger_script), "next"]
    workspace = Path(args.workspace).expanduser().resolve()
    ledger = args.ledger
    if not ledger:
        mapped = mapped_ledger_for_task(workspace, args.task_file)
        if mapped:
            ledger = str(mapped)
    if ledger:
        cmd.extend(["--ledger", ledger])
    if args.json:
        cmd.append("--json")
    return subprocess.run(cmd, cwd=workspace, text=True, check=False).returncode


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Use Closure Lodestar without remembering the underlying script names."
    )
    add_common_args(parser)
    common_parent = argparse.ArgumentParser(add_help=False)
    add_common_args(common_parent)
    sub = parser.add_subparsers(dest="command", required=True)

    init = sub.add_parser("init", parents=[common_parent], help="Initialize Lodestar files for a complex project.")
    init.add_argument("--goal", required=True)
    init.add_argument("--task", action="append", default=[], help="Task as 'Title::Description'. Repeatable.")
    init.add_argument("--force", action="store_true")

    sub.add_parser("ledgers", parents=[common_parent], help="Create recursive ledgers for task files.")

    next_cmd = sub.add_parser("next", parents=[common_parent], help="Show the next recursive action.")
    next_cmd.add_argument("--ledger")
    next_cmd.add_argument("--task-file", help="Use the ledger mapped to this Lodestar task file.")
    next_cmd.add_argument("--json", action="store_true")

    sync = sub.add_parser("sync", parents=[common_parent], help="Sync recursive state back to Lodestar progress.")
    sync.add_argument("--task-file")
    sync.add_argument("--ledger")
    sync.add_argument("--dry-run", action="store_true")

    recover = sub.add_parser("recover", parents=[common_parent], help="Print or write a recovery report.")
    recover.add_argument("--write", action="store_true")

    dashboard = sub.add_parser("dashboard", parents=[common_parent], help="Render or serve the recursive dashboard.")
    dashboard.add_argument("--serve", action="store_true")
    dashboard.add_argument("--open", action="store_true")

    sub.add_parser("check", parents=[common_parent], help="Check setup and current workspace state.")

    args = parser.parse_args()
    base = ["--workspace", args.workspace]
    if args.recursive_skill_dir:
        base.extend(["--recursive-skill-dir", args.recursive_skill_dir])

    if args.command == "init":
        cmd_args = [*base, "--goal", args.goal]
        for task in args.task:
            cmd_args.extend(["--task", task])
        if args.force:
            cmd_args.append("--force")
        return run_script("init_lodestar_project.py", cmd_args)
    if args.command == "ledgers":
        return run_script("init_task_ledgers.py", base)
    if args.command == "next":
        return run_next(args)
    if args.command == "sync":
        cmd_args = [*base]
        task_file = args.task_file
        ledger = args.ledger
        workspace = Path(args.workspace).expanduser().resolve()
        if not task_file:
            task_file = current_task_file(workspace)
        if not ledger and task_file:
            mapped = mapped_ledger_for_task(workspace, task_file)
            if mapped:
                ledger = str(mapped)
        if task_file:
            cmd_args.extend(["--task-file", task_file])
        if ledger:
            cmd_args.extend(["--ledger", ledger])
        if args.dry_run:
            cmd_args.append("--dry-run")
        return run_script("sync_recursive_to_lodestar.py", cmd_args)
    if args.command == "recover":
        cmd_args = [*base]
        if args.write:
            cmd_args.append("--write")
        return run_script("recover.py", cmd_args)
    if args.command == "dashboard":
        cmd_args = [*base]
        if args.serve:
            cmd_args.append("--serve")
        if args.open:
            cmd_args.append("--open")
        return run_script("render_dashboard.py", cmd_args)
    if args.command == "check":
        return run_script("check_closure_lodestar.py", base)
    parser.error(f"unknown command: {args.command}")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

#!/usr/bin/env python3
"""Check Closure Lodestar setup and current workspace state."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from common import current_task_file, default_recursive_skill_dir, load_mapping, lodestar_status, mapped_ledger_for_task, recursive_ledger_script


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, check=False)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", default=".")
    parser.add_argument("--dir", default=".complex-problems")
    parser.add_argument("--recursive-skill-dir", default=str(default_recursive_skill_dir()))
    args = parser.parse_args()

    workspace = Path(args.workspace).expanduser().resolve()
    ledger_script = recursive_ledger_script(args.recursive_skill_dir)
    errors: list[str] = []
    warnings: list[str] = []

    if not workspace.exists():
        errors.append(f"workspace missing: {workspace}")
    if not ledger_script.exists():
        errors.append(f"Closure Lodestar ledger script missing: {ledger_script}")

    lodestar_files = ["task_plan.md", "findings.md", "progress.md"]
    existing_lodestar = [name for name in lodestar_files if (workspace / name).exists()]
    if existing_lodestar and len(existing_lodestar) < len(lodestar_files):
        missing = sorted(set(lodestar_files) - set(existing_lodestar))
        warnings.append(f"partial Lodestar files present; missing: {', '.join(missing)}")

    ledger_root = workspace / args.dir
    index_path = ledger_root / "INDEX.json"
    active_path: Path | None = None
    if index_path.exists():
        try:
            index = json.loads(index_path.read_text(encoding="utf-8"))
            active = index.get("active_ledger_id")
            if active:
                active_path = ledger_root / active
        except json.JSONDecodeError as exc:
            errors.append(f"cannot parse {index_path}: {exc}")
    elif ledger_root.exists():
        candidates = sorted(p for p in ledger_root.glob("*") if (p / "state.json").exists())
        if candidates:
            active_path = candidates[-1]
    else:
        warnings.append(f"no recursive ledger directory at {ledger_root}")

    if active_path and ledger_script.exists():
        validate = run([sys.executable, str(ledger_script), "validate", "--ledger", str(active_path)], workspace)
        if validate.returncode != 0:
            errors.append(f"ledger validate failed: {validate.stderr.strip() or validate.stdout.strip()}")
        next_result = run([sys.executable, str(ledger_script), "next", "--ledger", str(active_path), "--json"], workspace)
        if next_result.returncode != 0:
            errors.append(f"ledger next failed: {next_result.stderr.strip() or next_result.stdout.strip()}")
        else:
            item = json.loads(next_result.stdout)
            print(f"active_ledger={active_path.name} next_action={item.get('next_action')} title={item.get('title')}")

    mapping = load_mapping(workspace)
    status = lodestar_status(workspace)
    current_task = current_task_file(workspace)
    if current_task:
        mapped = mapped_ledger_for_task(workspace, current_task)
        if mapped:
            next_result = run([sys.executable, str(ledger_script), "next", "--ledger", str(mapped), "--json"], workspace)
            if next_result.returncode == 0:
                item = json.loads(next_result.stdout)
                print(f"current_task={current_task} ledger={mapped.name} next_action={item.get('next_action')}")
            else:
                errors.append(f"current task ledger next failed: {next_result.stderr.strip() or next_result.stdout.strip()}")
        elif status.get("Mode") == "Review":
            print(f"current_task={current_task} review-mode-no-ledger")
        else:
            warnings.append(f"current task has no mapped ledger: {current_task}")
    open_mapped_ledgers: list[str] = []
    closed_mapped_ledgers = 0
    for task_file, entry in sorted(mapping.get("tasks", {}).items()):
        ledger_path_value = entry.get("ledger_path")
        if not ledger_path_value:
            warnings.append(f"{task_file} has no recursive ledger yet")
            continue
        ledger_path = workspace / ledger_path_value
        if not (ledger_path / "state.json").exists():
            errors.append(f"{task_file} mapped ledger missing: {ledger_path_value}")
            continue
        if ledger_script.exists():
            validate = run([sys.executable, str(ledger_script), "validate", "--ledger", str(ledger_path)], workspace)
            if validate.returncode != 0:
                errors.append(f"{task_file} mapped ledger invalid: {validate.stderr.strip() or validate.stdout.strip()}")
                continue
            next_result = run([sys.executable, str(ledger_script), "next", "--ledger", str(ledger_path), "--json"], workspace)
            if next_result.returncode != 0:
                errors.append(f"{task_file} mapped ledger next failed: {next_result.stderr.strip() or next_result.stdout.strip()}")
                continue
            item = json.loads(next_result.stdout)
            if item.get("next_action") == "none":
                closed_mapped_ledgers += 1
            else:
                open_mapped_ledgers.append(f"{task_file}:{item.get('next_action')}")

    if mapping.get("tasks"):
        total = len(mapping.get("tasks", {}))
        if open_mapped_ledgers:
            print(f"task_ledgers_closed={closed_mapped_ledgers}/{total}")
            if status.get("Mode") == "Review":
                errors.append("Review mode requires all mapped ledgers closed; open: " + ", ".join(open_mapped_ledgers))
        else:
            print(f"task_ledgers_closed={closed_mapped_ledgers}/{total} all-task-ledgers-closed")

    for warning in warnings:
        print(f"warning: {warning}")
    for error in errors:
        print(f"error: {error}", file=sys.stderr)
    if errors:
        return 1
    print("closure-lodestar check passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

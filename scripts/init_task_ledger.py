#!/usr/bin/env python3
"""Initialize a recursive-closure ledger for a Lodestar task."""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from common import active_ledger_path, default_recursive_skill_dir, recursive_ledger_script, relpath, update_task_mapping


def first_heading(text: str, fallback: str) -> str:
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("# "):
            return line[2:].strip() or fallback
    return fallback


def extract_success_criteria(text: str) -> list[str]:
    lines = text.splitlines()
    capture = False
    items: list[str] = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("## "):
            title = stripped[3:].strip().lower()
            capture = title in {"success criteria", "acceptance criteria", "验收标准", "成功标准"}
            continue
        if capture and stripped.startswith(("-", "*")):
            item = stripped[1:].strip()
            if item:
                items.append(item)
    return items


def build_problem_body(task_file: Path, title_override: str | None) -> str:
    text = task_file.read_text(encoding="utf-8")
    title = title_override or first_heading(text, task_file.stem.replace("_", " ").replace("-", " "))
    criteria = extract_success_criteria(text)
    if not criteria:
        criteria = [
            "Recursive ledger reaches next_action=none.",
            "Relevant implementation and verification evidence is recorded.",
            "A compact status checkpoint is synced back to Lodestar progress.md.",
        ]

    bullet_criteria = "\n".join(f"- {item}" for item in criteria)
    return (
        f"# {title}\n\n"
        "## Problem\n\n"
        f"Close the Lodestar task represented by `{task_file}` using recursive problem, ticket, result, and check state.\n\n"
        "Task context:\n\n"
        f"{text}\n\n"
        "## Success Criteria\n\n"
        f"{bullet_criteria}\n"
    )


def run(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, check=False)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", default=".", help="Workspace root, usually the Lodestar project root.")
    parser.add_argument("--task-file", help="Lodestar task_N.md file to convert into a recursive root problem.")
    parser.add_argument("--problem-file", help="Existing recursive problem body. Use instead of --task-file.")
    parser.add_argument("--title", help="Optional root problem title override.")
    parser.add_argument("--language", default="zh", help="Recursive body language, e.g. zh or en.")
    parser.add_argument("--effort", default="medium", choices=["low", "medium", "high", "extra-high"])
    parser.add_argument("--ledger-id", help="Optional explicit ledger ID.")
    parser.add_argument("--dir", default=".complex-problems", help="Ledger base directory relative to workspace.")
    parser.add_argument("--recursive-skill-dir", default=str(default_recursive_skill_dir()))
    args = parser.parse_args()

    workspace = Path(args.workspace).expanduser().resolve()
    ledger = recursive_ledger_script(args.recursive_skill_dir)
    if not ledger.exists():
        print(f"Closure Lodestar ledger script not found: {ledger}", file=sys.stderr)
        return 2
    if not workspace.exists():
        print(f"workspace not found: {workspace}", file=sys.stderr)
        return 2
    if bool(args.task_file) == bool(args.problem_file):
        print("provide exactly one of --task-file or --problem-file", file=sys.stderr)
        return 2

    temp_path: str | None = None
    if args.problem_file:
        raw_problem_file = Path(args.problem_file).expanduser()
        problem_file = raw_problem_file.resolve() if raw_problem_file.is_absolute() else (workspace / raw_problem_file).resolve()
    else:
        task_file = (workspace / args.task_file).resolve()
        if not task_file.exists():
            print(f"task file not found: {task_file}", file=sys.stderr)
            return 2
        body = build_problem_body(task_file, args.title)
        tmp = tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".md", delete=False)
        with tmp:
            tmp.write(body)
        temp_path = tmp.name
        problem_file = Path(temp_path)

    cmd = [
        sys.executable,
        str(ledger),
        "init",
        "--from-file",
        str(problem_file),
        "--dir",
        args.dir,
        "--effort",
        args.effort,
        "--language",
        args.language,
    ]
    if args.ledger_id:
        cmd.extend(["--ledger-id", args.ledger_id])
    if args.title:
        cmd.append(args.title)

    result = run(cmd, workspace)
    if temp_path:
        Path(temp_path).unlink(missing_ok=True)
    if result.stdout:
        print(result.stdout, end="")
    if result.stderr:
        print(result.stderr, end="", file=sys.stderr)
    if result.returncode != 0:
        return result.returncode

    next_result = run([sys.executable, str(ledger), "next", "--json"], workspace)
    if next_result.stdout:
        print(next_result.stdout, end="")
    if next_result.stderr:
        print(next_result.stderr, end="", file=sys.stderr)
    if next_result.returncode == 0 and args.task_file:
        try:
            next_item = json.loads(next_result.stdout)
            ledger_path = active_ledger_path(workspace, args.dir)
            update_task_mapping(
                workspace,
                args.task_file,
                next_item.get("ledger_id", ledger_path.name),
                relpath(ledger_path, workspace),
                next_action=next_item.get("next_action"),
                status=next_item.get("status"),
            )
        except Exception as exc:  # noqa: BLE001
            print(f"warning: could not update task-ledger mapping: {exc}", file=sys.stderr)
    return next_result.returncode


if __name__ == "__main__":
    raise SystemExit(main())

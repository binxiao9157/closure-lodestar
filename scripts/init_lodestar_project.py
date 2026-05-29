#!/usr/bin/env python3
"""Initialize Lodestar project files for Closure Lodestar."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from common import now_iso, save_mapping, slugify


SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent
TEMPLATE_DIR = SKILL_DIR / "templates"


def render_template(name: str, values: dict[str, str]) -> str:
    text = (TEMPLATE_DIR / name).read_text(encoding="utf-8")
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


def parse_task(value: str) -> tuple[str, str]:
    if "::" in value:
        title, description = value.split("::", 1)
    else:
        title, description = value, value
    title = title.strip()
    description = description.strip()
    if not title:
        raise ValueError("task title cannot be empty")
    return title, description or title


def write_file(path: Path, content: str, force: bool) -> bool:
    if path.exists() and not force:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    return True


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", default=".")
    parser.add_argument("--goal", required=True)
    parser.add_argument("--task", action="append", default=[], help="Task as 'Title::Description'. Repeatable.")
    parser.add_argument("--mode", choices=["Explore", "Plan", "Execute"], help="Defaults to Execute when tasks are provided, else Explore.")
    parser.add_argument("--phase", default="Implementation")
    parser.add_argument("--scope", default="To be refined in docs/plans/task_N.md files.")
    parser.add_argument("--planned-files", default="To be confirmed before execution.")
    parser.add_argument("--force", action="store_true", help="Overwrite existing Lodestar files.")
    args = parser.parse_args()

    workspace = Path(args.workspace).expanduser().resolve()
    workspace.mkdir(parents=True, exist_ok=True)
    tasks = [parse_task(item) for item in args.task]
    if not tasks:
        tasks = [("Define implementation plan", "Clarify requirements, decompose tasks, and initialize recursive ledgers.")]
    mode = args.mode or ("Execute" if args.task else "Explore")
    current_task = "docs/plans/task_01_" + slugify(tasks[0][0]) + ".md"

    task_rows: list[str] = []
    task_files: list[Path] = []
    for index, (title, description) in enumerate(tasks, start=1):
        task_file = workspace / "docs" / "plans" / f"task_{index:02d}_{slugify(title)}.md"
        task_files.append(task_file)
        task_rows.append(f"| {index} | pending | {title} | `{task_file.relative_to(workspace).as_posix()}` | pending |")
        body = render_template("task_template.md", {
            "TITLE": title,
            "DESCRIPTION": description,
            "PLANNED_FILES": args.planned_files,
        })
        write_file(task_file, body, args.force)

    values = {
        "GOAL": args.goal,
        "MODE": mode,
        "PHASE": args.phase,
        "CURRENT_TASK": current_task,
        "SCOPE": args.scope,
        "TIMESTAMP": now_iso(),
        "TASK_ROWS": "\n".join(task_rows),
    }

    writes = {
        "task_plan.md": render_template("task_plan.md", values),
        "findings.md": render_template("findings.md", values),
        "progress.md": render_template("progress.md", values),
        "docs/plans/impl_plan_index.md": render_template("impl_plan_index.md", values),
    }

    changed: list[str] = []
    skipped: list[str] = []
    for rel, content in writes.items():
        if write_file(workspace / rel, content, args.force):
            changed.append(rel)
        else:
            skipped.append(rel)

    mapping = {
        "schema_version": 1,
        "created_at": now_iso(),
        "updated_at": now_iso(),
        "goal": args.goal,
        "tasks": {
            task_file.relative_to(workspace).as_posix(): {
                "task_file": task_file.relative_to(workspace).as_posix(),
                "title": tasks[index][0],
                "ledger_id": None,
                "ledger_path": None,
                "status": "pending-ledger",
            }
            for index, task_file in enumerate(task_files)
        },
    }
    mapping_path = workspace / ".closure-lodestar" / "task-ledgers.json"
    if not mapping_path.exists() or args.force:
        save_mapping(workspace, mapping)
        changed.append(".closure-lodestar/task-ledgers.json")
    else:
        skipped.append(".closure-lodestar/task-ledgers.json")

    print("initialized Closure Lodestar project")
    if changed:
        print("created/updated:")
        for item in changed:
            print(f"- {item}")
    if skipped:
        print("skipped existing files; pass --force to overwrite:")
        for item in skipped:
            print(f"- {item}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

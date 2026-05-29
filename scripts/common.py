#!/usr/bin/env python3
"""Shared helpers for Closure Lodestar scripts."""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Any


MAPPING_DIR = ".closure-lodestar"
MAPPING_FILE = "task-ledgers.json"
SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent


def now_iso() -> str:
    return datetime.now().astimezone().isoformat(timespec="seconds")


def default_recursive_skill_dir() -> Path:
    override = os.environ.get("RECURSIVE_CLOSURE_SKILL_DIR")
    if override:
        return Path(override).expanduser()
    return SKILL_DIR


def recursive_ledger_script(skill_dir: str | Path | None = None) -> Path:
    base = Path(skill_dir).expanduser() if skill_dir else default_recursive_skill_dir()
    base = base.resolve()
    owned = base / "scripts" / "closure_ledger.py"
    if owned.exists() or not skill_dir:
        return owned
    return base / "scripts" / "ledger.py"


def recursive_dashboard_script(skill_dir: str | Path | None = None) -> Path:
    base = Path(skill_dir).expanduser() if skill_dir else default_recursive_skill_dir()
    base = base.resolve()
    owned = base / "scripts" / "render_dashboard.mjs"
    if owned.exists() or not skill_dir:
        return owned
    return base / "scripts" / "render-dashboard.mjs"


def relpath(path: Path, workspace: Path) -> str:
    try:
        return path.resolve().relative_to(workspace.resolve()).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def slugify(value: str, limit: int = 48) -> str:
    lowered = value.lower()
    lowered = re.sub(r"[^a-z0-9\u4e00-\u9fff]+", "-", lowered)
    lowered = lowered.strip("-")
    if not lowered:
        lowered = "task"
    return lowered[:limit].strip("-") or "task"


def load_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def save_json(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    tmp.replace(path)


def mapping_path(workspace: Path) -> Path:
    return workspace / MAPPING_DIR / MAPPING_FILE


def load_mapping(workspace: Path) -> dict[str, Any]:
    return load_json(mapping_path(workspace), {"schema_version": 1, "tasks": {}, "updated_at": None})


def save_mapping(workspace: Path, mapping: dict[str, Any]) -> None:
    mapping["schema_version"] = 1
    mapping["updated_at"] = now_iso()
    save_json(mapping_path(workspace), mapping)


def lodestar_status(workspace: Path) -> dict[str, str]:
    path = workspace / "task_plan.md"
    if not path.exists():
        return {}
    status: dict[str, str] = {}
    pattern = re.compile(r"^- \*\*(?P<key>[^:*]+):?\*\*:?\s*(?P<value>.*)$")
    for line in path.read_text(encoding="utf-8").splitlines():
        match = pattern.match(line.strip())
        if match:
            status[match.group("key").strip()] = match.group("value").strip()
    return status


def current_task_file(workspace: Path) -> str | None:
    status = lodestar_status(workspace)
    value = status.get("Task") or status.get("Current Task")
    if not value or value.lower() in {"none", "n/a", "?"}:
        return None
    return value.strip("` ")


def mapped_ledger_for_task(workspace: Path, task_file: str | None = None) -> Path | None:
    task = task_file or current_task_file(workspace)
    if not task:
        return None
    entry = load_mapping(workspace).get("tasks", {}).get(task)
    if not entry or not entry.get("ledger_path"):
        return None
    ledger_path = workspace / entry["ledger_path"]
    return ledger_path.resolve() if (ledger_path / "state.json").exists() else None


def update_task_mapping(
    workspace: Path,
    task_file: str,
    ledger_id: str,
    ledger_path: str,
    next_action: str | None = None,
    status: str | None = None,
) -> None:
    mapping = load_mapping(workspace)
    tasks = mapping.setdefault("tasks", {})
    entry = tasks.setdefault(task_file, {})
    entry.update({
        "task_file": task_file,
        "ledger_id": ledger_id,
        "ledger_path": ledger_path,
        "updated_at": now_iso(),
    })
    if next_action is not None:
        entry["next_action"] = next_action
    if status is not None:
        entry["status"] = status
    save_mapping(workspace, mapping)
    display_status = "done" if next_action == "none" else (next_action or status or "ledger-ready")
    update_impl_plan_index(workspace, task_file, ledger_id, display_status)


def update_impl_plan_index(workspace: Path, task_file: str, ledger_id: str, status: str) -> None:
    path = workspace / "docs" / "plans" / "impl_plan_index.md"
    if not path.exists():
        return
    lines = path.read_text(encoding="utf-8").splitlines()
    target = f"`{task_file}`"
    updated: list[str] = []
    for line in lines:
        if target not in line or not line.strip().startswith("|"):
            updated.append(line)
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) != 5 or cells[3] != target:
            updated.append(line)
            continue
        cells[1] = status
        cells[4] = f"`{ledger_id}`"
        updated.append("| " + " | ".join(cells) + " |")
    path.write_text("\n".join(updated) + "\n", encoding="utf-8")


def run_cmd(cmd: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, cwd=cwd, text=True, capture_output=True, check=False)


def active_ledger_path(workspace: Path, base_dir: str = ".complex-problems", ledger_arg: str | None = None) -> Path:
    if ledger_arg:
        path = Path(ledger_arg).expanduser()
        if not path.is_absolute():
            if (workspace / base_dir / path / "state.json").exists():
                path = workspace / base_dir / path
            else:
                path = workspace / path
        return path.resolve()

    root = workspace / base_dir
    index_path = root / "INDEX.json"
    if index_path.exists():
        index = load_json(index_path, {})
        active = index.get("active_ledger_id")
        if active:
            candidate = root / active
            if (candidate / "state.json").exists():
                return candidate.resolve()

    candidates = sorted(p for p in root.glob("*") if (p / "state.json").exists())
    if not candidates:
        raise FileNotFoundError(f"no recursive ledger found under {root}")
    return candidates[-1].resolve()


def run_ledger_next(workspace: Path, ledger_script: Path, ledger_path: Path) -> dict[str, Any]:
    result = run_cmd([sys.executable, str(ledger_script), "next", "--ledger", str(ledger_path), "--json"], workspace)
    if result.returncode != 0:
        raise RuntimeError(result.stderr.strip() or result.stdout.strip())
    return json.loads(result.stdout)


def validate_ledger(workspace: Path, ledger_script: Path, ledger_path: Path) -> tuple[bool, str]:
    result = run_cmd([sys.executable, str(ledger_script), "validate", "--ledger", str(ledger_path)], workspace)
    output = (result.stdout + result.stderr).strip()
    return result.returncode == 0, output


def ledger_state(ledger_path: Path) -> dict[str, Any]:
    return load_json(ledger_path / "state.json", {})

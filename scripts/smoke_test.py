#!/usr/bin/env python3
"""Run a smoke/regression test for Closure Lodestar in a temp workspace."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path


SCRIPT_DIR = Path(__file__).resolve().parent
SKILL_DIR = SCRIPT_DIR.parent


def run(cmd: list[str], cwd: Path | None = None, env: dict[str, str] | None = None) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(cmd, cwd=cwd, env=env, text=True, capture_output=True, check=False)
    if result.returncode != 0:
        print(f"command failed: {' '.join(cmd)}", file=sys.stderr)
        if result.stdout:
            print(result.stdout, file=sys.stderr)
        if result.stderr:
            print(result.stderr, file=sys.stderr)
        raise SystemExit(result.returncode)
    return result


def assert_exists(path: Path) -> None:
    if not path.exists():
        raise SystemExit(f"expected path missing: {path}")


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="closure-lodestar-smoke-") as tmp:
        root = Path(tmp)
        install_home = root / "home"
        installed_skill = install_home / ".codex" / "skills" / "closure-lodestar"
        workspace = root / "workspace"
        workspace.mkdir()
        installed_skill.parent.mkdir(parents=True)
        shutil.copytree(
            SKILL_DIR,
            installed_skill,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", ".DS_Store"),
        )
        closure = installed_skill / "scripts" / "closure.py"
        env = {
            **os.environ,
            "HOME": str(install_home),
        }
        env.pop("RECURSIVE_CLOSURE_SKILL_DIR", None)
        if (install_home / ".codex" / "skills" / "recursive-closure-skill").exists():
            raise SystemExit("isolated smoke home unexpectedly has external recursive-closure-skill")

        assert_exists(installed_skill / "scripts" / "closure_ledger.py")
        assert_exists(installed_skill / "scripts" / "render_dashboard.mjs")
        assert_exists(installed_skill / "references" / "workers" / "create-solution-ticket.md")

        run([
            sys.executable,
            str(closure),
            "init",
            "--workspace",
            str(workspace),
            "--goal",
            "Smoke test Closure Lodestar",
            "--task",
            "Build smoke slice::Create a bounded implementation slice",
            "--task",
            "Verify smoke slice::Run checks and dashboard",
        ], env=env)
        run([sys.executable, str(closure), "ledgers", "--workspace", str(workspace)], env=env)

        for rel in [
            "task_plan.md",
            "findings.md",
            "progress.md",
            "docs/plans/impl_plan_index.md",
            ".closure-lodestar/task-ledgers.json",
        ]:
            assert_exists(workspace / rel)

        mapping = json.loads((workspace / ".closure-lodestar" / "task-ledgers.json").read_text(encoding="utf-8"))
        tasks = mapping.get("tasks", {})
        if len(tasks) != 2:
            raise SystemExit(f"expected 2 mapped tasks, got {len(tasks)}")

        next_result = run([sys.executable, str(closure), "next", "--workspace", str(workspace), "--json"], env=env)
        next_item = json.loads(next_result.stdout)
        if next_item.get("title") != "Build smoke slice":
            raise SystemExit(f"expected current-task next for first task, got {next_item.get('title')}")
        if next_item.get("next_action") != "create-solution-ticket":
            raise SystemExit(f"unexpected next_action: {next_item.get('next_action')}")

        first_task = "docs/plans/task_01_build-smoke-slice.md"
        run([sys.executable, str(closure), "sync", "--workspace", str(workspace), "--task-file", first_task], env=env)
        run([sys.executable, str(closure), "recover", "--workspace", str(workspace)], env=env)
        run([sys.executable, str(closure), "dashboard", "--workspace", str(workspace)], env=env)
        check_result = run([sys.executable, str(closure), "check", "--workspace", str(workspace)], env=env)
        if "task_ledgers_closed=0/2" not in check_result.stdout:
            raise SystemExit("expected check to report 0/2 task ledgers closed in fresh smoke workspace")
        assert_exists(workspace / ".complex-problems" / "dashboard.html")

        run([sys.executable, "-m", "py_compile", *[str(path) for path in (installed_skill / "scripts").glob("*.py")]], env=env)

        validator = Path.home() / ".codex" / "venvs" / "skill-validator" / "bin" / "python"
        quick_validate = Path.home() / ".codex" / "skills" / ".system" / "skill-creator" / "scripts" / "quick_validate.py"
        if validator.exists() and quick_validate.exists():
            run([str(validator), str(quick_validate), str(installed_skill)], env=env)
        else:
            print("warning: skill-validator venv not found; skipped quick_validate", file=sys.stderr)

        if not shutil.which("node"):
            print("warning: node not found on PATH; dashboard command may rely on configured runtime", file=sys.stderr)

    print("closure-lodestar smoke test passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

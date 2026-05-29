#!/usr/bin/env python3
"""Render or serve the recursive Closure dashboard for a Lodestar workspace."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

from common import recursive_dashboard_script


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--workspace", default=".")
    parser.add_argument("--ledger-dir", default=".complex-problems")
    parser.add_argument("--out", help="Static dashboard output path.")
    parser.add_argument("--serve", action="store_true")
    parser.add_argument("--open", action="store_true")
    parser.add_argument("--port", default="3000")
    parser.add_argument("--node", default=shutil.which("node") or "node")
    parser.add_argument("--recursive-skill-dir")
    args = parser.parse_args()

    workspace = Path(args.workspace).expanduser().resolve()
    dashboard = recursive_dashboard_script(args.recursive_skill_dir)
    if not dashboard.exists():
        print(f"Closure Lodestar dashboard script not found: {dashboard}", file=sys.stderr)
        return 2

    cmd = [
        args.node,
        str(dashboard),
        "--workspace",
        str(workspace),
        "--ledger-dir",
        args.ledger_dir,
        "--port",
        str(args.port),
    ]
    if args.out:
        cmd.extend(["--out", args.out])
    if args.serve:
        cmd.append("--serve")
    if args.open:
        cmd.append("--open")

    result = subprocess.run(cmd, cwd=workspace, text=True, capture_output=not args.serve, check=False)
    if not args.serve:
        if result.stdout:
            print(result.stdout, end="")
        if result.stderr:
            print(result.stderr, end="", file=sys.stderr)
    return result.returncode


if __name__ == "__main__":
    raise SystemExit(main())

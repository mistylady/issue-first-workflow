#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

if sys.version_info < (3, 11):
    raise SystemExit("Python 3.11+ is required. Run with: uv run python ...")

if "UV" not in os.environ and "UV_RUN_RECURSION_DEPTH" not in os.environ:
    raise SystemExit("uv is required. Run with: uv run python ...")


def find_repo_root(start: Path) -> Path:
    for path in (start, *start.parents):
        if (path / ".git").exists() or (path / "issues").exists():
            return path
    raise SystemExit("repo root not found from skill script path")


SCRIPT_DIR = Path(__file__).resolve().parent
ROOT = find_repo_root(Path(__file__).resolve())


def pending_issues(root: Path) -> list[Path]:
    pending_dir = root / "issues" / "pending"
    if not pending_dir.exists():
        return []
    return sorted(pending_dir.glob("*.md"))


def resolve_pending_issue(root: Path, selector: str) -> Path:
    pending_dir = root / "issues" / "pending"
    candidate = Path(selector)
    if candidate.exists():
        return candidate.resolve()
    if re.fullmatch(r"\d{1,4}", selector):
        prefix = f"{int(selector):04d}-"
        matches = sorted(pending_dir.glob(f"{prefix}*.md"))
        if len(matches) == 1:
            return matches[0].resolve()
        if not matches:
            raise SystemExit(f"pending issue not found: {selector}")
        raise SystemExit(f"ambiguous pending issue number: {selector}")
    matches = sorted(pending_dir.glob(f"*{selector}*.md"))
    if len(matches) == 1:
        return matches[0].resolve()
    if not matches:
        raise SystemExit(f"pending issue not found: {selector}")
    raise SystemExit(f"ambiguous pending issue selector: {selector}")


def select_issue(root: Path, selector: str | None) -> Path:
    if selector:
        return resolve_pending_issue(root, selector)
    issues = pending_issues(root)
    if len(issues) == 1:
        return issues[0].resolve()
    if not issues:
        raise SystemExit("no pending issues to finish")
    names = "\n".join(f"- {path.name}" for path in issues)
    raise SystemExit(f"multiple pending issues; specify one:\n{names}")


def extract_section(text: str, heading: str) -> str:
    pattern = rf"^## {re.escape(heading)}\s*$"
    match = re.search(pattern, text, flags=re.MULTILINE)
    if not match:
        return ""
    rest = text[match.end() :].strip()
    next_heading = re.search(r"^##\s+", rest, flags=re.MULTILINE)
    if next_heading:
        rest = rest[: next_heading.start()].strip()
    return rest


def existing_resolution(issue_path: Path) -> str:
    text = issue_path.read_text(encoding="utf-8")
    resolution = extract_section(text, "解決方法")
    if resolution and resolution.strip() not in {"TBD", "未記入"}:
        return resolution
    return ""


def run_command(args: list[str], root: Path) -> None:
    result = subprocess.run(args, cwd=root, text=True)
    if result.returncode != 0:
        raise SystemExit(result.returncode)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Validate and close the selected issue. If only one pending issue exists, it is selected automatically.",
    )
    parser.add_argument("issue", nargs="?", help="Issue number, path, or filename fragment")
    parser.add_argument("--resolution", help="Resolution text. Defaults to the issue's 解決方法 section.")
    parser.add_argument("--root", default=str(ROOT), help="Repository root. Primarily for tests.")
    parser.add_argument(
        "--skip-guard",
        action="store_true",
        help="Close without running issue_guard before and after. Use only for recovery.",
    )
    args = parser.parse_args()

    root = Path(args.root).resolve()
    selected_path = select_issue(root, args.issue)
    resolution = args.resolution
    if resolution is not None:
        resolution = resolution.strip()
        if not resolution:
            raise SystemExit("--resolution must not be empty")
    elif not existing_resolution(selected_path):
        raise SystemExit(
            "issue 解決方法 is empty; update the issue or pass --resolution before closing"
        )

    issue_guard = SCRIPT_DIR / "issue_guard.py"
    close_issue = SCRIPT_DIR / "close_issue.py"
    closing_issue = f"issues/closed/{selected_path.name}"

    if not args.skip_guard:
        run_command([sys.executable, str(issue_guard), "--root", str(root)], root)
    close_args = [sys.executable, str(close_issue), str(selected_path), "--root", str(root)]
    if resolution:
        close_args.extend(["--resolution", resolution])
    run_command(close_args, root)
    if not args.skip_guard:
        run_command(
            [
                sys.executable,
                str(issue_guard),
                "--root",
                str(root),
                "--allow-closing-issue",
                closing_issue,
            ],
            root,
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

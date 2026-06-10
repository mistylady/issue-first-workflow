#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path

if sys.version_info < (3, 11):
    raise SystemExit("Python 3.11+ is required. Run with: uv run python ...")

if "UV" not in os.environ and "UV_RUN_RECURSION_DEPTH" not in os.environ:
    raise SystemExit("uv is required. Run with: uv run python ...")

VALID_PREFIXES = {
    "add",
    "change",
    "feat",
    "style",
    "refactor",
    "fix",
    "remove",
    "test",
    "chore",
}


def find_repo_root(start: Path) -> Path:
    for path in (start, *start.parents):
        if (path / ".git").exists() or (path / "issues").exists():
            return path
    raise SystemExit("repo root not found from skill script path")


ROOT = find_repo_root(Path(__file__).resolve())


def slugify(value: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")
    slug = re.sub(r"-{2,}", "-", slug)
    return slug or "issue"


def read_sequence(sequence_path: Path) -> tuple[int, int]:
    if not sequence_path.exists():
        return 0, 0
    numbers = [int(value) for value in re.findall(r"\d+", sequence_path.read_text(encoding="utf-8"))]
    if len(numbers) < 2:
        raise SystemExit(f"invalid SEQUENCE format: {sequence_path}")
    return numbers[0], numbers[1]


def write_sequence(sequence_path: Path, closed: int, pending: int) -> None:
    sequence_path.write_text(f"{closed}   {pending}\n", encoding="utf-8")


def existing_issue_numbers(issues_dir: Path) -> set[int]:
    numbers: set[int] = set()
    for base in (issues_dir / "pending", issues_dir / "closed"):
        if not base.exists():
            continue
        for path in base.glob("*.md"):
            match = re.match(r"^(\d{4})-", path.name)
            if match:
                numbers.add(int(match.group(1)))
    return numbers


def next_issue_number(issues_dir: Path) -> int:
    numbers = existing_issue_numbers(issues_dir)
    return (max(numbers) + 1) if numbers else 1


def render_issue(args: argparse.Namespace, created: str) -> str:
    return f"""# {args.title}

Created:
{created}

Completed:

AI-Model:
{args.model}

## 概要

{args.summary}

## 理由

{args.reason}

## 対応方針

{args.plan}

## 解決方法

未記入
"""


def main() -> int:
    parser = argparse.ArgumentParser(description="Create a repo-local issue in issues/pending.")
    parser.add_argument("title", help="Issue title")
    parser.add_argument("--prefix", default="chore", choices=sorted(VALID_PREFIXES))
    parser.add_argument("--slug", help="Filename slug. Defaults to an ASCII slug from title.")
    parser.add_argument("--summary", default="未記入")
    parser.add_argument("--reason", default="未記入")
    parser.add_argument("--plan", default="未記入")
    parser.add_argument("--model", default="GPT-5")
    parser.add_argument("--root", default=str(ROOT), help="Repository root. Primarily for tests.")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    issues_dir = root / "issues"
    pending_dir = issues_dir / "pending"
    closed_dir = issues_dir / "closed"
    sequence_path = issues_dir / "SEQUENCE"

    pending_dir.mkdir(parents=True, exist_ok=True)
    closed_dir.mkdir(parents=True, exist_ok=True)

    issue_number = next_issue_number(issues_dir)
    slug = slugify(args.slug or args.title)
    path = pending_dir / f"{issue_number:04d}-{args.prefix}-{slug}.md"
    if path.exists():
        raise SystemExit(f"issue already exists: {path}")

    closed_count, pending_count = read_sequence(sequence_path)
    content = render_issue(args, datetime.now().strftime("%y-%m-%d"))
    path.write_text(content, encoding="utf-8")
    write_sequence(sequence_path, closed_count, pending_count + 1)

    print(path.relative_to(root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

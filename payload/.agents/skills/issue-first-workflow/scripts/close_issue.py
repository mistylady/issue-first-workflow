#!/usr/bin/env python3
from __future__ import annotations

import argparse
import os
import re
import shutil
import sys
from datetime import datetime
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


ROOT = find_repo_root(Path(__file__).resolve())


def read_sequence(sequence_path: Path) -> tuple[int, int]:
    numbers = [int(value) for value in re.findall(r"\d+", sequence_path.read_text(encoding="utf-8"))]
    if len(numbers) < 2:
        raise SystemExit(f"invalid SEQUENCE format: {sequence_path}")
    return numbers[0], numbers[1]


def write_sequence(sequence_path: Path, closed: int, pending: int) -> None:
    sequence_path.write_text(f"{closed}   {pending}\n", encoding="utf-8")


def resolve_pending_issue(root: Path, issue: str) -> Path:
    pending_dir = root / "issues" / "pending"
    candidate = Path(issue)
    if candidate.exists():
        return candidate.resolve()
    if re.fullmatch(r"\d{1,4}", issue):
        prefix = f"{int(issue):04d}-"
        matches = sorted(pending_dir.glob(f"{prefix}*.md"))
        if len(matches) == 1:
            return matches[0].resolve()
        if not matches:
            raise SystemExit(f"pending issue not found: {issue}")
        raise SystemExit(f"ambiguous pending issue number: {issue}")
    matches = sorted(pending_dir.glob(f"*{issue}*.md"))
    if len(matches) == 1:
        return matches[0].resolve()
    if not matches:
        raise SystemExit(f"pending issue not found: {issue}")
    raise SystemExit(f"ambiguous pending issue selector: {issue}")


def fill_completed(text: str, completed: str) -> str:
    return re.sub(r"(Completed:\n)(?:[^\n]*)", rf"\g<1>{completed}", text, count=1)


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


def append_resolution(text: str, resolution: str | None) -> str:
    if not resolution:
        return text
    marker = "## 解決方法"
    if marker not in text:
        return text.rstrip() + f"\n\n{marker}\n\n{resolution}\n"
    head, tail = text.split(marker, 1)
    body = tail.strip()
    if not body or body in {"TBD", "未記入"}:
        return head.rstrip() + f"\n\n{marker}\n\n{resolution}\n"
    return text.rstrip() + f"\n\n### Close note\n\n{resolution}\n"


def has_resolution(text: str) -> bool:
    resolution = extract_section(text, "解決方法")
    return bool(resolution) and resolution.strip() not in {"TBD", "未記入"}


def main() -> int:
    parser = argparse.ArgumentParser(description="Move a pending issue to issues/closed.")
    parser.add_argument("issue", help="Issue number, path, or filename fragment")
    parser.add_argument("--resolution", help="Resolution text to write before closing")
    parser.add_argument("--root", default=str(ROOT), help="Repository root. Primarily for tests.")
    args = parser.parse_args()

    root = Path(args.root).resolve()
    source = resolve_pending_issue(root, args.issue)
    pending_dir = (root / "issues" / "pending").resolve()
    closed_dir = root / "issues" / "closed"
    if pending_dir not in source.parents:
        raise SystemExit(f"issue is not under issues/pending: {source}")

    closed_dir.mkdir(parents=True, exist_ok=True)
    target = closed_dir / source.name
    if target.exists():
        raise SystemExit(f"closed issue already exists: {target}")

    text = source.read_text(encoding="utf-8")
    text = fill_completed(text, datetime.now().strftime("%y-%m-%d"))
    text = append_resolution(text, args.resolution)
    if not has_resolution(text):
        raise SystemExit(
            "issue 解決方法 is empty; update the issue or pass --resolution before closing"
        )
    source.write_text(text, encoding="utf-8")

    sequence_path = root / "issues" / "SEQUENCE"
    closed_count, pending_count = read_sequence(sequence_path)
    write_sequence(sequence_path, closed_count + 1, max(0, pending_count - 1))
    shutil.move(str(source), str(target))

    print(target.relative_to(root))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

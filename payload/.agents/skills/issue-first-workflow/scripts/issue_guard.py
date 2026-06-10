#!/usr/bin/env python3
from __future__ import annotations

import re
import os
import sys
import subprocess
from pathlib import Path

if sys.version_info < (3, 11):
    raise SystemExit("Python 3.11+ is required. Run with: uv run python ...")

if "UV" not in os.environ and "UV_RUN_RECURSION_DEPTH" not in os.environ:
    raise SystemExit("uv is required. Run with: uv run python ...")

VALID_PREFIXES = "add|change|feat|style|refactor|fix|remove|test|chore"
ISSUE_NAME_RE = re.compile(rf"^\d{{4}}-({VALID_PREFIXES})-[a-z0-9][a-z0-9-]*\.md$")
ISSUE_ONLY_PATHS = (
    "issues/SEQUENCE",
    "issues/pending/",
    "issues/closed/",
)
REQUIRED_MARKERS = (
    "Created:\n",
    "Completed:\n",
    "AI-Model:\n",
    "## 概要",
    "## 理由",
    "## 対応方針",
    "## 解決方法",
)
JAPANESE_SECTIONS = (
    "概要",
    "理由",
    "対応方針",
    "解決方法",
)
JAPANESE_RE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")


def find_repo_root(start: Path) -> Path:
    for path in (start, *start.parents):
        if (path / ".git").exists() or (path / "issues").exists():
            return path
    raise SystemExit("repo root not found from skill script path")


ROOT = find_repo_root(Path(__file__).resolve())


def relative(path: Path, root: Path) -> str:
    return path.resolve().relative_to(root).as_posix()


def read_sequence(root: Path) -> tuple[int, int]:
    sequence_path = root / "issues" / "SEQUENCE"
    if not sequence_path.exists():
        raise ValueError("issues/SEQUENCE is missing")
    numbers = [int(value) for value in re.findall(r"\d+", sequence_path.read_text(encoding="utf-8"))]
    if len(numbers) < 2:
        raise ValueError("issues/SEQUENCE must contain closed and pending counts")
    return numbers[0], numbers[1]


def issue_files(root: Path, bucket: str) -> list[Path]:
    issue_dir = root / "issues" / bucket
    if not issue_dir.exists():
        return []
    return sorted(issue_dir.glob("*.md"))


def validate_issue_file(path: Path) -> list[str]:
    errors: list[str] = []
    if not ISSUE_NAME_RE.fullmatch(path.name):
        errors.append(f"invalid issue filename: {path}")
    text = path.read_text(encoding="utf-8")
    for marker in REQUIRED_MARKERS:
        if marker not in text:
            errors.append(f"missing marker {marker.strip()}: {path}")
    for section in JAPANESE_SECTIONS:
        body = extract_section(text, section)
        if not body:
            continue
        if not JAPANESE_RE.search(body):
            errors.append(f"section must be written in Japanese: {section}: {path}")
    return errors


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


def decode_path(value: bytes) -> str:
    return os.fsdecode(value)


def git_changed_paths(root: Path) -> list[str]:
    result = subprocess.run(
        ["git", "status", "--porcelain=v1", "-z", "--untracked-files=all"],
        cwd=root,
        capture_output=True,
        check=False,
    )
    if result.returncode != 0:
        stderr = decode_path(result.stderr).strip()
        raise ValueError(stderr or "git status failed")
    paths: list[str] = []
    entries = result.stdout.split(b"\0")
    index = 0
    while index < len(entries):
        entry = entries[index]
        index += 1
        if not entry:
            continue
        status = decode_path(entry[:2])
        paths.append(decode_path(entry[3:]))
        if "R" in status or "C" in status:
            if index < len(entries) and entries[index]:
                paths.append(decode_path(entries[index]))
            index += 1
    expanded: list[str] = []
    for path in paths:
        if path == "issues/":
            expanded.extend(relative(issue, root) for issue in issue_files(root, "pending"))
            expanded.extend(relative(issue, root) for issue in issue_files(root, "closed"))
        else:
            expanded.append(path)
    return sorted(set(expanded))


def is_issue_only_path(path: str) -> bool:
    return any(path == marker or path.startswith(marker) for marker in ISSUE_ONLY_PATHS)


def is_guarded_path(path: str) -> bool:
    return not is_issue_only_path(path)


def normalize_allowed_closing_issue(ref: str, root: Path) -> str:
    path = Path(ref)
    if not path.is_absolute():
        path = root / path
    try:
        normalized = relative(path, root)
    except ValueError as exc:
        raise ValueError(f"allowed closing issue is outside repo: {ref}") from exc
    if not (normalized.startswith("issues/closed/") and normalized.endswith(".md")):
        raise ValueError(f"allowed closing issue must be under issues/closed: {ref}")
    return normalized


def main() -> int:
    import argparse

    parser = argparse.ArgumentParser(description="Validate repo-local issue-first workflow state.")
    parser.add_argument("--root", default=str(ROOT), help="Repository root. Primarily for tests.")
    parser.add_argument(
        "--allow-closing-issue",
        action="append",
        default=[],
        help="Allow a specific changed issues/closed/*.md file to cover repo changes during finish_issue.",
    )
    args = parser.parse_args()

    root = Path(args.root).resolve()
    errors: list[str] = []
    pending = issue_files(root, "pending")
    closed = issue_files(root, "closed")

    try:
        closed_count, pending_count = read_sequence(root)
    except ValueError as exc:
        errors.append(str(exc))
        closed_count, pending_count = -1, -1

    if closed_count != len(closed):
        errors.append(f"issues/SEQUENCE closed count {closed_count} != files {len(closed)}")
    if pending_count != len(pending):
        errors.append(f"issues/SEQUENCE pending count {pending_count} != files {len(pending)}")

    for path in pending + closed:
        errors.extend(validate_issue_file(path))

    try:
        changed_paths = git_changed_paths(root)
    except ValueError as exc:
        errors.append(str(exc))
        changed_paths = []
    try:
        allowed_closing_issues = {
            normalize_allowed_closing_issue(ref, root)
            for ref in args.allow_closing_issue
        }
    except ValueError as exc:
        errors.append(str(exc))
        allowed_closing_issues = set()

    guarded_changes = [path for path in changed_paths if is_guarded_path(path)]
    closing_issue_changes = sorted(set(changed_paths) & allowed_closing_issues)
    if allowed_closing_issues and not closing_issue_changes:
        errors.append(
            "allowed closing issue was not changed: "
            + ", ".join(sorted(allowed_closing_issues))
        )
    has_issue_cover = bool(pending) or bool(closing_issue_changes)
    if guarded_changes and not has_issue_cover:
        errors.append(
            "repo files changed without an issue in issues/pending"
        )

    print("# issue-guard")
    if errors:
        for error in errors:
            print(f"- {error}")
        if guarded_changes:
            print("- repo file changes:")
            for path in guarded_changes:
                print(f"  - {path}")
        return 1

    print(f"- sequence ok (closed={len(closed)}, pending={len(pending)})")
    if guarded_changes:
        if closing_issue_changes and not pending:
            print("- repo file changes covered by allowed closing issue")
        else:
            print("- repo file changes covered by pending issue")
    else:
        print("- no repo file changes detected")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

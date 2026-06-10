---
name: issue-first-workflow
description: Use before creating, modifying, refactoring, removing, or validating changes to repository files. Create or confirm a repo-local issue in `issues/pending/` before changing repo files, except issue ledger internals. Pure read-only inspection or review does not require an issue.
---

# Issue First Workflow

## Purpose
Ensure repo file changes start with a durable issue under `issues/`, mirroring a lightweight GitHub Issues flow inside the repo.

This skill is for repo file changes. Do not require a separate issue only for issue ledger internals: `issues/SEQUENCE`, `issues/pending/`, and `issues/closed/`.

Pure read-only inspection or review may happen before an issue exists. Create or identify an issue before the first repo file edit, and before validation that is part of a repo change or writes generated artifacts.

## Triggered File Areas
Treat every repo file as issue-first except:
- `issues/SEQUENCE`
- `issues/pending/`
- `issues/closed/`

## Workflow
1. Create or identify an issue before editing repo files.
2. Prefer the helper:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/create_issue.py "<title>" --prefix feat --slug "<short-ascii-slug>" --summary "<日本語の概要>" --reason "<日本語の理由>" --plan "<日本語の対応方針>"
```

The helper arguments may be concise. If the change has prior discussion, multiple tasks, or non-obvious scope boundaries, expand the created issue body before or during the work so it follows the detailed issue standard below.

3. Write `## 概要`, `## 理由`, `## 対応方針`, and `## 解決方法` in Japanese. Follow the issue body writing rules below. English technical terms and paths may appear inside Japanese prose.
4. If an appropriate issue already exists under `issues/pending/`, use it and mention its path in the work summary.
5. Make the requested repo changes.
6. Update the issue's `## 解決方法` in Japanese with what actually changed, intentional non-changes when relevant, and validation commands.
7. Run:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/issue_guard.py
```

## Issue Body Writing
Use the chat interaction as the source for issue body text. Do not paste raw chat logs; compress the agreed intent into a short durable work note.

For single-instruction requests without prior discussion, use the instruction text itself as the source. Fill missing details only with minimal task-local inference. If the background is not explicit, write `ユーザー指示により...` rather than inventing a motive.

Use the detailed issue form every time. A very small one-step chore may have only one or two bullets per subsection, but it should still preserve the same durable structure so a later worker can understand why the issue existed, what was planned, what changed, what effect was expected, and what validation passed without reading the chat.

If the helper creates a concise issue, expand it to the detailed form before editing repo files, or during the work before the first substantive patch if the exact scope is still being discovered.

Write the four body sections this way:
- `概要`: State what the issue changes. Add `主な変更対象:` followed by bullets for target files, workflow behaviors, skill sections, scripts, or concepts affected.
- `理由`: Preserve why it is needed, especially the user's problem awareness. Start with `ユーザーとのやり取りで、以下の問題意識が確認されたため。` when the chat supplies a reason; otherwise use a narrow reason such as `ユーザー指示により...`. Add bullets for the stated need, failure mode, desired future behavior, source artifacts considered, and scope boundaries. Add `期待する効果:` with bullets for the expected operational benefit.
- `対応方針`: Record the pre-work approach. Name the target file(s) first, then add `実施タスク:` with bullets for concrete planned edits. Include planned validation commands at the end when known.
- `解決方法`: After the work, start with changed files. Add bullets for the actual edits made, then add `得られる効果:` when the change alters workflow behavior. Add `意図的に入れなかったもの:` when scope boundaries, rejected alternatives, or non-changes matter. End with `Validation:` and exact commands that passed.

Use bullets for task lists and changed-item lists. Prefer exact paths, command strings, section names, and technical keywords over vague summaries. Keep each bullet compact; the issue should be scannable, not a transcript.

Keep issue text concise. Include exact paths, commands, and technical terms when useful, but keep the surrounding sentence Japanese. Do not include hidden reasoning, private speculation, or every intermediate correction from the chat.

## Closing
When the workflow change is complete, prefer the finish helper. If exactly one pending issue exists, no issue number is needed:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/finish_issue.py
```

`finish_issue.py` runs `issue_guard.py`, closes the issue, then runs `issue_guard.py` again with a narrow allowance for that closed issue. If multiple pending issues exist, pass the issue number:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/finish_issue.py 0001
```

For explicit low-level close without the finalization wrapper, use:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/close_issue.py 0001 --resolution "<what resolved it>"
```

Closing moves the file from `issues/pending/` to `issues/closed/` and updates `issues/SEQUENCE`.

`finish_issue.py` and `close_issue.py` fail if `## 解決方法` is empty, `TBD`, or `未記入`. Update the issue with actual changes and validation, or pass an explicit `--resolution`, before closing.

## Guardrails
- Create or identify an issue before repo file changes. Issue ledger internals are exempt.
- Do not treat changed files under `issues/closed/` as normal coverage for new repo changes. Only `finish_issue.py` may use its explicit post-close allowance.
- Do not invent completed work in the issue. Write `未記入` until the change is done.
- Keep issue titles and summaries short enough to scan.
- Use the existing prefix list in `issues/README.md`; choose `feat` for new workflow behavior and `chore` for maintenance.
- If `.agents/skills/issue-first-workflow/scripts/issue_guard.py` fails, fix the issue structure or add the missing issue before continuing.

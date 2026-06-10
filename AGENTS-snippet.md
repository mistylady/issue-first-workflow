## Issue-first Workflow

このセクションを対象 repo の `AGENTS.md` など agent instruction file へ追記する。

repo 内の通常ファイルを変更する前に、`issues/pending/` へ repo-local issue を作成または確認する。

`issues/SEQUENCE`、`issues/pending/`、`issues/closed/` は issue 台帳内部として除外する。それ以外の repo 内ファイルはすべて issue-first 対象にする。

read-only の確認やレビューだけなら issue は不要。repo file を編集する前、または変更作業に紐づく validation や生成物を書き出す検証の前に issue を作成または確認する。

helper scripts は Python 3.11 以降かつ `uv run python ...` で実行する。直接 `python3 ...` では起動しない。

issue作成:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/create_issue.py "<title>" \
  --prefix feat \
  --slug "<short-ascii-slug>" \
  --summary "<日本語の概要>" \
  --reason "<日本語の理由>" \
  --plan "<日本語の対応方針>"
```

issue-first検査:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/issue_guard.py
```

issue close:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/finish_issue.py
```

`finish_issue.py` と `close_issue.py` は `## 解決方法` が空、`TBD`、`未記入` の場合は失敗する。close 前に実際の変更内容と validation command を記録する。

issue本文ルール:

- `## 概要`、`## 理由`、`## 対応方針`、`## 解決方法` を残す。
- 本文はチャット生ログではなく、後続作業者が読める短い durable work note にする。
- 作業完了までは `## 解決方法` を `未記入` にしておく。
- 作業完了後は、変更ファイル、実施内容、validation command を `## 解決方法` に記録する。
- 通常の guard では `issues/closed/` の変更を repo 変更の cover とみなさない。close 後の guard は `finish_issue.py` に任せる。

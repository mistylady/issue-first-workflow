# issue-first-workflow output module

この module は、repo-local な `issues/` 運用を他プロジェクトへ移植するための配布物です。

## 要件

- `uv`
- Python 3.11 以降

helper scripts は必ず `uv run python ...` で実行します。直接 `python3 ...` で起動した場合はエラーになります。

## 何が入っているか

- 空の `issues/` 台帳
  - `pending/`
  - `closed/`
  - `SEQUENCE`
- issue 作成、検査、close、finish 用 helper scripts
- repo file 変更全体を対象にした `SKILL.md`
- 他 repo の `AGENTS.md` に貼れる `AGENTS-snippet.md`

## フォルダ構成

```txt
issue-first-workflow/
  README.md
  AGENTS-snippet.md
  payload/
    issues/
      README.md
      SEQUENCE
      pending/.gitkeep
      closed/.gitkeep
    .agents/
      skills/
        issue-first-workflow/
          SKILL.md
          agents/openai.yaml
          scripts/
            create_issue.py
            issue_guard.py
            close_issue.py
            finish_issue.py
```

他プロジェクトへ導入する場合は、`payload/` の中身を対象 repo の root へコピーします。

## 導入

```bash
cp -R .output-modules/issue-first-workflow/payload/. /path/to/target-repo/
cd /path/to/target-repo
uv python pin 3.11
uv run python .agents/skills/issue-first-workflow/scripts/create_issue.py "Install issue-first workflow" \
  --prefix chore \
  --slug install-issue-first-workflow \
  --summary "issue-first workflow を導入する。" \
  --reason "repo-local issue 運用を追加するため。" \
  --plan "payload を配置し、agent instruction に運用ルールを追記して guard を通過させる。"
uv run python .agents/skills/issue-first-workflow/scripts/issue_guard.py
```

すでに対象 repo が Python 3.11 以降を pin している場合、`uv python pin 3.11` は不要です。

`issue_guard.py` は repo 内の通常ファイルすべてを対象にするため、payload をコピーした直後に導入用 issue を作成します。

その後、この module root の `AGENTS-snippet.md` の内容を対象 repo の `AGENTS.md` など agent instruction file へ追記し、導入作業が完了したら `finish_issue.py` で issue を close します。

## helper scripts

issue作成:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/create_issue.py "Issue title" \
  --prefix feat \
  --slug short-ascii-slug \
  --summary "日本語の概要" \
  --reason "日本語の理由" \
  --plan "日本語の対応方針"
```

issue-first検査:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/issue_guard.py
```

issue close:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/finish_issue.py
```

単一のpending issueだけがある場合、`finish_issue.py` は issue番号を自動選択し、`issue_guard.py` -> close -> `issue_guard.py` の順で実行します。

明示的に番号を指定する場合:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/finish_issue.py 0001
```

低レベルのclose helperを直接使う場合:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/close_issue.py 0001 --resolution "解決方法"
```

## 汎用化している点

- repo root 検出は `.git` または `issues/` を基準にします。
- issue-first 対象は repo 内の通常ファイルすべてです。
- 対象 path を絞る設定はありません。
- Python 3.11 以降と `uv run python ...` を必須にしています。

## issue-first 対象

`issue_guard.py` は、`issues/SEQUENCE`、`issues/pending/`、`issues/closed/` 以外の repo 内ファイルすべてを issue-first 対象にします。

対象 path を絞る設定はありません。repo 内の通常ファイルを変更する場合は、事前に `issues/pending/` の issue を作成してください。

## 注意

- 既存 repo の `issues/closed/` 履歴は payload に含めていません。
- 新規導入先では `issues/SEQUENCE` は `0   0` から始めます。
- README と helper の基本挙動は、payload 内の issue-first 運用に合わせています。

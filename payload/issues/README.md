# issues

## フォルダ説明

- `pending/`
  - クローズしておらず、対応中・保留中のissueを配置する
- `closed/`
  - クローズしたissueを配置する

## issue-first 運用

repo 内の通常ファイルを変更する前に、`issues/pending/`へissueファイルを作成する。

`issues/SEQUENCE`、`issues/pending/`、`issues/closed/` は issue 台帳内部として除外する。それ以外の repo 内ファイルはすべて issue-first 対象にする。

read-only の確認やレビューだけなら issue は不要。repo file を編集する前、または変更作業に紐づく validation や生成物を書き出す検証の前に issue を作成または確認する。

対象 path を絞る設定はない。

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

単一のpending issueだけがある場合、`finish_issue.py` は issue番号を自動選択し、`issue_guard.py` -> close -> `issue_guard.py` の順で実行する。

close 前に `## 解決方法` へ実際の変更内容と validation command を記録する。`finish_issue.py` と `close_issue.py` は `## 解決方法` が空、`TBD`、`未記入` の場合は失敗する。

明示的に番号を指定する場合:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/finish_issue.py 0001
```

低レベルのclose helperを直接使う場合:

```bash
uv run python .agents/skills/issue-first-workflow/scripts/close_issue.py 0001 --resolution "解決方法"
```

通常の `issue_guard.py` は `issues/closed/` の変更だけでは repo file 変更の cover とみなさない。`finish_issue.py` は close 後の検査時だけ、対象の closed issue を `--allow-closing-issue` で明示的に許可する。

## issueファイル

### ファイル形式

- Markdownファイルにて作成する

### ファイル名

- `0001`から始まる4桁連番を先頭に置く
- 形式は `0001-{prefix}-{short-ascii-slug}.md`

例:
- `0001-feat-add-export-command.md`
- `0002-chore-update-ci-settings.md`

### ファイルのテンプレート

`## 概要`、`## 理由`、`## 対応方針`、`## 解決方法` の4項目は日本語で記載する。英語の技術用語、path、command は日本語文中に含めてよい。

### 本文4項目の作り方

issue本文のsourceは、原則としてチャットでのやりとりとする。ただし、生ログをそのまま貼らず、合意した意図だけを短い作業メモへ圧縮する。

単発指示でチャットの往復がない場合は、その指示文自体をsourceにする。足りない背景は作業内容から自然に出る最小限だけ補い、理由が不明な場合は `ユーザー指示により...` と書いて、動機を捏造しない。

- `概要`: 何を変えるissueかを書く。
- `理由`: なぜ必要か、ユーザーの問題意識を書く。背景が明示されていない場合は `ユーザー指示により、<作業内容>を行うため。` 程度に留める。
- `対応方針`: 作業前の方針を書く。対象ファイル、想定する変更、validation を簡潔に記録する。設計が未確定なら、対象を確認して既存運用に合う最小変更で進めると書く。
- `解決方法`: 作業後の実績を書く。実際に変更した内容と、通過したvalidationを記録する。

途中の迷い、非採用案、hidden reasoning、長い生ログは入れない。後続作業者が「なぜ・何を・どう進めたか」を追える粒度に留める。

```md
# {issueのタイトル}

Created:
YY-MM-DD

Completed:
YY-MM-DD

AI-Model:
{used-AI-Model-Name}

## 概要

{issueの概要を記載する}

## 理由

{issueを立てた理由を記載する}

## 対応方針

{対応方針を詳細に記載する}

## 解決方法

未記入
```

## ファイル名に入れるPrefix

| Prefix | 意味 |
|:-------|:-----|
| add | ちょっとしたファイル・コードの追加 ex) 画像ファイル |
| change | ちょっとしたファイル・コードの変更 ex) 画像差し替え |
| feat | ユーザーが利用する機能の追加。`add/change`を内包しても良い |
| style | 機能部分を変更しない、コードの見た目の変化 |
| refactor | リファクタリング |
| fix | バグ修正 |
| remove | ファイルなどの削除 |
| test | テスト関連 |
| chore | ビルド、補助ツール、ライブラリ関連 |

## SEQUENCE

`issues/SEQUENCE` は、closed と pending の件数をこの順番で管理する。

```txt
{closed_count}   {pending_count}
```

issue-first skill の helper scripts を使う場合、`SEQUENCE`は自動更新される。

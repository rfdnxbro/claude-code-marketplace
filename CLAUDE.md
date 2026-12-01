# CLAUDE.md

このファイルはClaude Codeがこのリポジトリで作業する際のガイダンスを提供します。

## プロジェクト概要

Claude Codeのマーケットプレイスプラグイン。Claude Codeの拡張機能やプラグインを管理・配布するためのプラットフォームを提供します。

## 開発ガイドライン

- すべてのコミュニケーション・コミットメッセージ・コード内コメントは日本語で記述する
- 複数の選択肢を提示する場合は `AskUserQuestion` ツールを使用する
- 並列実行しても副作用がない調査・検証タスクはサブエージェント（Taskツール）で並列実行する
- セキュリティに関わる機密情報（APIキー、認証情報など）はコミットしない
- `.env`ファイルや`credentials.json`などはgitignoreに追加すること

## プロジェクト構造

| ディレクトリ | 説明 |
|-------------|------|
| `.claude/rules/` | Claude Code機能の仕様ドキュメント |
| `scripts/validators/` | 各定義ファイルのバリデーター |
| `scripts/tests/` | バリデーターのテスト |
| `.github/workflows/` | GitHub Actionsワークフロー |

## コマンド

### プラグイン検証

```bash
# 単一ファイルを検証
python3 scripts/validate_plugin.py plugins/my-plugin/commands/review.md

# プラグイン全体を検証
python3 scripts/validate_plugin.py plugins/my-plugin/**/*.md plugins/my-plugin/**/*.json
```

#### `claude plugin validate` コマンド

`claude plugin validate` コマンドは以下を検証します:

- スキルのfrontmatter（フィールド形式・必須項目）
- エージェントのfrontmatter（フィールド形式・必須項目）
- コマンドのfrontmatter（フィールド形式・必須項目）
- `hooks/hooks.json`（JSONスキーマ・イベント名・フックタイプ）
- YAMLパースエラー（frontmatter構文の妥当性）
- スキーマ違反（未知フィールドや不正な値）
- Claude Desktopの管理マーケットプレイス同期で拒否されるマーケットプレイス名／プラグイン名（警告）

TODO: 要確認 — Claude Desktopの管理マーケットプレイス同期がどのような名前を拒否するか（使用できない文字、長さの上限など）は未調査。

```bash
# プラグインディレクトリを検証
claude plugin validate .

# 検証結果を1つのJSONオブジェクトとして出力（CI・自動化向け）
claude plugin validate . --json

# 警告もエラーとして扱う（未知フィールドや不足メタデータで失敗させる）
claude plugin validate . --strict
```

| オプション | 説明 |
|-----------|------|
| `--json` | 検証レポートを stdout に1つのJSONオブジェクトとして出力する。終了コードは通常時と同じ |
| `--strict` | ランタイムが許容する警告（未知フィールド、メタデータ不足など）もエラーとして扱う |

`claude plugin validate` は、プラグインやマーケットプレイスのファイルが名指すコマンド・サーバーを `Runs` リストに表示します。Mod については、`$.command.register` / `$.tool.register` / `$.agent.register` の呼び出しで登録される名前を一覧表示し、`--json` の出力にも含めます。他の名前を登録しうる呼び出しには印が付きます。また、プロンプト欄で Enter を取りうる `ui.key` フックを持つ Mod も一覧表示します。

`--json` の出力のトップレベルには `success`（終了コードと同じ判定）、`strict`、`target`、`manifest`（マニフェストの検証結果。無い場合は `null`）、`contents`（ファイルごとの `file` / `errors` / `warnings` / `notes`。問題のないファイルは含まれない）などのフィールドが入ります。

| 終了コード | 意味 |
|-----------|------|
| `0` | 検証に成功 |
| `1` | 検証に失敗 |
| `2` | 検証中の予期しないエラー。`--json` 指定時も stdout には何も出力されず、エラーは stderr に出る |

> 出典: 公式ドキュメント [Plugins CLI reference](https://code.claude.com/docs/en/plugins/cli-reference) の「plugin validate」節

#### 警告のスキップ

ファイル内にHTMLコメントを追加してバリデーター警告をスキップ:

```markdown
<!-- validator-disable dangerous-operation -->
```

| 警告ID | 説明 |
|--------|------|
| `dangerous-operation` | 危険なキーワード（deploy, delete等）検出時 |
| `broad-bash-wildcard` | `Bash(*)`使用時 |

詳細は `.claude/rules/slash-commands.md` を参照。

### テスト実行

```bash
# テストを実行（uvを使用）
uvx pytest scripts/tests/ -v

# カバレッジ付きでテストを実行
uvx --with pytest-cov pytest scripts/tests/ -v --cov=scripts/validators --cov-report=term
```

### Linter/Formatter

品質チェックはpre-commitで一括管理。基本的に `pre-commit run --all-files` で全チェックを実行する。

```bash
# 初回セットアップ
brew install pre-commit  # または pip install pre-commit
pre-commit install

# 手動で全ファイルに実行
pre-commit run --all-files
```

含まれるチェック: gitleaks（機密情報検出）、ruff（Python lint/format）、markdownlint、yamllint、validate-plugin、pytest（push時のみ）

## .claude/rules/ の変更ガイドライン

詳細は `.claude/rules/contribution-guide.md` を参照。

## GitHub Actionsワークフロー

### 自動実装ワークフロー（auto-implement.yml）

Issueに特定のラベルが付与されると、Claude Codeが自動で実装を行う。

- `claude-code-update`: Claude Codeのアップデートに伴うドキュメント・バリデーター更新
- `plugin-update`: プラグインの改善提案を実装

### claude-code-actionでのIssue作成

`claude-code-action`でIssueを作成する際は、シェルエスケープの問題を避けるため`--body-file`オプションを使用すること。

```bash
# NG: シェルエスケープの問題で本文が欠落する可能性がある
gh issue create --title "..." --body "複雑なマークダウン..."

# OK: ファイル経由で本文を渡す
gh issue create --title "..." --body-file /tmp/issue.md
```

`allowed-tools`に`Write`を追加し、Writeツールでissue本文を一時ファイルに書き込んでから`--body-file`で渡す。

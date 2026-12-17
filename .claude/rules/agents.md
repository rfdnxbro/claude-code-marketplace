---
paths: plugins/*/agents/**/*.md, .claude/agents/**/*.md
---

# サブエージェント

Markdown + YAML Frontmatter形式で記述します。

## ファイル配置

エージェント定義ファイルは以下のパスに配置します:

- `plugins/*/agents/**/*.md` - プラグイン内のエージェント
- `.claude/agents/**/*.md` - プロジェクト固有のエージェント
- `~/.claude/agents/**/*.md` - ユーザー固有のエージェント（全プロジェクトで利用可能）

**注意**:

- `.claude/agents/`ディレクトリ内には、エージェント定義以外のMarkdownファイル（README.mdなど）も配置できます
- エージェント定義として認識されるのは、frontmatterに`name`フィールドを持つMarkdownファイルのみです
- ドキュメント用のMarkdownファイルには警告は表示されません
- プラグインの`agents`フィールドで指定するエージェントファイルへのパスがシンボリックリンクで、リンク先がプラグインディレクトリ外を指している場合、エラーで拒否されます（詳細は[plugin-manifest.md](plugin-manifest.md)の「パスの重要なルール」を参照）

## 形式

```markdown
---
name: agent-name
description: エージェントの説明。いつ使うべきかを明確に記述。
tools: Read, Grep, Glob, Bash
model: sonnet
permissionMode: default
skills: skill-name
---

エージェントのシステムプロンプト
```

## Frontmatterオプション

| フィールド | 必須 | 説明 |
|-----------|------|------|
| `name` | Yes | 識別子（小文字・ハイフンのみ）。最大256文字で、超過するとエージェントは拒否される |
| `description` | Yes | 目的と使用タイミングを説明 |
| `tools` | No | アクセス可能なツール（カンマ/YAML形式）。省略時は全ツール継承。`--print` モードでも尊重される |
| `disallowedTools` | No | 使用禁止ツール（カンマ/YAML形式）。`--print` モードでも尊重される |
| `model` | No | `sonnet`, `opus`, `haiku`, `inherit`、またはフルモデルID（例: `claude-opus-4-5`, `claude-sonnet-4-6`）。`--model` と同じ値が使用可能。省略時は`inherit`（親スレッドのモデルを継承）。Agent ツール呼び出し時に `model` パラメータで上書き可能（[per-invocation オーバーライド](#model-per-invocation-オーバーライド)参照） |
| `permissionMode` | No | `default`（表示名は"Manual"。`manual`という値も同じ意味で使用可能）, `acceptEdits`, `bypassPermissions`, `plan`, `dontAsk`。組み込みエージェントを `--agent <name>` で起動した場合にも適用される |
| `skills` | No | 自動ロードするスキル名（カンマ/YAML形式）。プラグインスキルは完全修飾名（`plugin-name:skill-name`）で指定 |
| `hooks` | No | フック定義（[hooks.md](hooks.md)参照） |
| `memory` | No | 永続的メモリのスコープ：`user`, `project`, `local` |
| `effort` | No | 思考努力レベル：`low`, `medium`, `high`, `xhigh`, `max`（`xhigh` / `max` は対応モデルでのみ利用可能。非対応モデルでは`high`にフォールバック） |
| `initialPrompt` | No | エージェント起動時に自動送信される最初のプロンプト |
| `maxTurns` | No | エージェントの最大ターン数。省略時は制限なし |
| `mcpServers` | No | エージェントが利用可能なMCPサーバーを制限（カンマ/YAML形式） |
| `isolation` | No | 実行分離モード：`worktree` |
| `background` | No | バックグラウンドタスクとして常に実行：`true`/`false` |
| `omitClaudeMd` | No | `true`にすると、ユーザー・プロジェクト・ローカルのCLAUDE.mdを読み込まずにエージェントを実行する：`true`/`false`。管理ポリシーファイルは`omitClaudeMd`指定時も読み込まれる。`--agents` 定義でも指定可能。詳細は[omitClaudeMd](#omitclaudemd)節を参照 |
| `autoCompactWindow` | No | このサブエージェントの auto-compact ウィンドウをトークン数で指定し、メイン会話より早く compact させる。`100000`〜`1000000` の整数で書く（`200k` は 200 と読まれて範囲外になる）。範囲外の値は無視され、フィールドが無いのと同じ扱いになる。環境変数 `CLAUDE_CODE_AUTO_COMPACT_WINDOW` が設定されている場合はそちらが優先される。`--agents` 定義でも指定可能 |
| `experimental` | No | 実験的なエージェント別オプション（ネストされたオブジェクト。未知キーは無視される）。[experimental.cacheTtl](#experimentalcachettl)参照 |

## description のベストプラクティス

- **いつ使うべきか**を明確に記述
- 具体的なキーワードを含める（自動委譲の判断に使用）

良い例:

```yaml
description: コードレビュー専門家。品質・セキュリティ・保守性を確認。コード変更後に積極的に使用。
```

悪い例:

```yaml
description: コードレビュー  # 曖昧で自動委譲されにくい
```

## tools のガイドライン

- 省略時: 親スレッドの全ツールを継承（MCPツール含む）
- 指定時: 指定したツールのみアクセス可能
- **最小限のツールを付与**することを推奨（セキュリティ向上）

カンマ区切り形式:

```yaml
tools: Read, Grep, Glob, Bash(git:*)
```

YAML形式のリスト:

```yaml
tools:
  - Read
  - Grep
  - Glob
  - Bash(git:*)
```

**注意**: `Bash(*)`は`Bash`と同等に扱われます。すべてのBashコマンドへのアクセスを許可する場合は、どちらの記法でも同じ意味になります。セキュリティ上の理由から、可能な限り具体的なパターンを指定することを推奨します。

**注意 (macOS/Linux ネイティブビルド)**: macOS および Linux のネイティブビルドでは、`Glob` と `Grep` ツールは提供されず、Bash ツール経由で提供される組み込みの `bfs` および `ugrep` コマンドを使用します。Windows および npm インストールビルドでは `Glob` / `Grep` ツールが利用できます。

- `tools: Glob` や `tools: Grep` を指定した場合、ネイティブビルドではこれらのツールが利用できません
- クロスプラットフォームで動作するプラグインを作成する場合は、`Glob`/`Grep` の代わりに `Bash` ツールを使用することを推奨します

### MCPサーバーの指定

`tools` リストでMCPサーバーを指定した場合、そのサーバーのツールのみが対象になります。名前に `__` を含むサーバーは、`mcp__<正規化された完全なサーバー名>__*` の形式で指定してください。

```yaml
# github サーバーと、名前に __ を含む my__server サーバーのツール
tools: Read, mcp__github__*, mcp__my__server__*
```

### 未知のツール名のみを指定した場合

`tools` に指定したツール名がすべて存在しない/認識されないものだった場合、エージェントは起動に失敗し、認識されないエントリ名を列挙したエラーになります。ツール名のタイプミスがないか確認してください。

### サブエージェントの制限

`Task(agent_type)` 構文を使用して、起動可能なサブエージェントを制限できます。

**カンマ区切り形式:**

```yaml
tools: Read, Grep, Task(code-reviewer), Task(test-runner)
```

**YAML形式のリスト:**

```yaml
tools:
  - Read
  - Grep
  - Task(code-reviewer)
  - Task(test-runner)
```

この設定により、エージェントは `code-reviewer` と `test-runner` という名前のサブエージェントのみを起動できます。他のサブエージェントを起動しようとすると、権限エラーが発生します。

**使用例:**

```yaml
---
name: restricted-reviewer
description: 特定のサブエージェントのみ起動可能なレビューエージェント
tools:
  - Read
  - Grep
  - Task(security-checker)
  - Task(style-checker)
---

コードレビューを実行し、必要に応じて security-checker または style-checker のみを起動します。
```

**セキュリティのベストプラクティス:**

- エージェントが必要とするサブエージェントのみを明示的に許可
- `Task` を無制限に許可すると、任意のサブエージェントを起動できてしまうため注意
- ワークフロー全体のツール使用を制御する場合に有効

**パーミッション優先順位:**

content-level（具体的パターン）の`ask`設定は、tool-level（ツール全体）の`allow`設定より優先されます。

```json
{
  "allow": ["Bash"],
  "ask": ["Bash(rm *)"]
}
```

上記の設定では:

- `Bash`ツール全体は許可（`allow`）されていますが
- `rm`コマンドは確認プロンプトが表示されます（`ask`が優先）

この仕組みにより、ツール全体を許可しつつ、危険な操作のみ個別に制限できます。

**`Tool(pattern)`構文に関する注意点**: `tools`/`disallowedTools`の`Tool(pattern)`形式は、スラッシュコマンド/スキルの`allowed-tools`と共通の構文です。閉じ括弧の後に余分な文字列を書かない等の注意点は[slash-commands.md](slash-commands.md)の「`Tool(pattern)`構文に関する注意点」を参照してください。

## memory

エージェントに永続的なメモリを付与し、セッション間で情報を保持できます。

```yaml
---
name: stateful-agent
description: 状態を保持するエージェント
memory: project
---
```

### スコープの種類

| スコープ | 説明 | 保存範囲 | 使用例 |
|---------|------|----------|--------|
| `user` | ユーザー全体で共有 | すべてのプロジェクト | ユーザー設定、学習した好み |
| `project` | プロジェクト内で共有 | 現在のプロジェクト | プロジェクト固有の知識、パターン |
| `local` | プロジェクト内ローカル | `.claude/agent-memory-local/<name>/`に永続保存（gitignore推奨） | プロジェクト固有だがgit管理しない個人メモ |

### 使用例

**プロジェクト固有の知識を保持:**

```yaml
---
name: architecture-expert
description: プロジェクトのアーキテクチャ知識を保持する専門家
memory: project
tools:
  - Read
  - Grep
---

プロジェクトのアーキテクチャ設計を理解し、過去の決定事項を記憶します。
```

**ユーザー設定を保持:**

```yaml
---
name: personal-assistant
description: ユーザーの好みを学習するアシスタント
memory: user
---

ユーザーのコーディングスタイルや好みを学習し、すべてのプロジェクトで活用します。
```

### ベストプラクティス

- **userスコープ**: 個人的な設定や好みの保存に使用
- **projectスコープ**: プロジェクト固有のパターンや決定事項の記録に使用
- **localスコープ**: プロジェクト固有だがgit管理しない個人メモの保存に使用
- メモリには必要最小限の情報のみを保存（パフォーマンスへの影響を考慮）

## skills の完全修飾名

プラグインエージェントでスキルを参照する場合は、ベア名（例: `my-skill`）ではなく、完全修飾プラグイン名（例: `my-plugin:my-skill`）を使用してください。

**理由**: 確実にスキルをロードするために、完全修飾名の使用を推奨します。

**推奨（完全修飾名）:**

```yaml
---
name: my-agent
description: プラグインスキルを使用するエージェント
skills:
  - my-plugin:my-skill        # 完全修飾名（推奨）
  - other-plugin:other-skill
---
```

**非推奨（ベア名）:**

```yaml
---
name: my-agent
description: プラグインスキルを使用するエージェント
skills:
  - my-skill        # ベア名（ロードに失敗する可能性あり）
---
```

**注意**: 同一プラグイン内のスキルであってもプラグイン名を明示することを推奨します。

## isolation

エージェントを隔離されたgit worktreeで実行するよう宣言的に設定できます。

```yaml
---
name: isolated-agent
description: 隔離されたworktreeで実行するエージェント
isolation: worktree
---

隔離されたgit worktreeで作業するエージェントのシステムプロンプト
```

### isolation: worktree

エージェントが起動すると、自動的に新しいgit worktreeが作成され、その中でエージェントが実行されます。エージェント終了後はworktreeが削除されます。

**特徴:**

- メインブランチへの影響を受けずに独立した作業が可能
- 並列エージェント実行時の競合を防止
- `WorktreeCreate` / `WorktreeRemove` フックで作成・削除時の処理をカスタマイズ可能

**使用例:**

```yaml
---
name: safe-refactoring-agent
description: 安全なリファクタリング専門エージェント。コードの大規模変更時に使用。
isolation: worktree
tools:
  - Read
  - Edit
  - Bash(git:*)
---

隔離されたworktreeでコードのリファクタリングを安全に実施します。
```

**EnterWorktree / ExitWorktree ツール:**

worktreeセッションを手動で制御するためのツールが利用可能です:

- `EnterWorktree`: worktreeセッションを開始し、隔離された作業環境に入る
- `ExitWorktree`: `EnterWorktree` で開始したworktreeセッションを終了し、元の作業環境に戻る

`isolation: worktree` を使用したエージェントでは、worktreeの作成・終了は自動的に管理されます。手動で `EnterWorktree` / `ExitWorktree` を使用するケースは、エージェント定義外でworktreeセッションを制御する場合に有用です。

**関連:**

- CLIフラグ `--worktree` / `-w` でも同様の動作が可能
- `WorktreeCreate` / `WorktreeRemove` フックとの組み合わせで、セットアップ・クリーンアップ処理を自動化できます（[hooks.md](hooks.md)参照）

## background

`background: true` を指定することで、エージェントが常にバックグラウンドタスクとして実行されます。

```yaml
---
name: background-agent
description: バックグラウンドで動作するエージェント
background: true
---

バックグラウンドで非同期処理を実行します。
```

**ユースケース:**

- 長時間かかる処理を非同期で実行する
- メインの会話フローをブロックせずにタスクを実行する
- 監視・ログ収集などの常駐型タスク

## omitClaudeMd

`omitClaudeMd: true` を指定すると、エージェントはユーザー・プロジェクト・ローカルのCLAUDE.mdファイルを読み込まずに実行されます。管理ポリシーファイルは`omitClaudeMd`指定時も読み込まれます。

- frontmatterのほか、`--agents` で渡すJSON定義でも同じ `omitClaudeMd: true` を指定できる
- このフィールドが効くのはサブエージェントとして起動されたときだけで、エージェントをメインセッションのエージェントとして実行した場合は無視される

```yaml
---
name: isolated-context-agent
description: CLAUDE.mdの内容に影響されずに動作させたいエージェント
omitClaudeMd: true
---

CLAUDE.mdの指示を継承せず、このエージェント自身のシステムプロンプトのみに従って動作します。
```

**ユースケース:**

- カスタム・プラグインサブエージェントを、親プロジェクトのCLAUDE.mdの指示に影響されずに動作させる

## experimental.cacheTtl

エージェントごとのプロンプトキャッシュTTL（有効期間）を設定します。

```yaml
---
name: cache-aware-agent
description: プロンプトキャッシュを長時間維持したいエージェント
experimental:
  cacheTtl: 1h
---
```

- 値: `5m` または `1h`
- `subagentPromptCacheTtl` 設定（または対応する環境変数）が別途構成されていない場合にのみ使用される
- Claudeサブスクリプションがオーバーレージ（利用上限超過）状態の間は、`1h`を指定していても無視される

> **注（パーサーの制限）**: `experimental` はネストされたオブジェクトのため、本リポジトリの簡易フロントマターパーサー（`scripts/validators/base.py`）はその値を取得できず、検証時に「ネストされたオブジェクトはサポートされていません」という**非致命的な警告**を出します（`hooks`/`metadata`フィールドと同じ制限）。この警告はエラーではなく、`experimental.cacheTtl`の記述自体は有効です。

## hooks

エージェント実行時のフックを定義。詳細は[hooks.md](hooks.md)を参照:

```yaml
---
name: code-reviewer
description: コードレビュー専門家
hooks:
  PreToolUse:
    - matcher: "Edit|Write"
      hooks:
        - type: command
          command: "${CLAUDE_PLUGIN_ROOT}/scripts/check-style.sh"
  Stop:
    - hooks:
        - type: prompt
          prompt: "レビュー結果を要約"
---
```

## model per-invocation オーバーライド

Agent ツールを呼び出す際に、エージェント定義の `model` フィールドで設定したデフォルトモデルを、呼び出しごとに上書きできます。

**使用例:**

エージェント定義でデフォルトモデルを `sonnet` に設定していても、特定の呼び出しのみ `opus` を使用したい場合:

```markdown
# エージェント定義（agents/code-reviewer.md）
---
name: code-reviewer
description: コードレビュー専門家
model: sonnet
---
```

このエージェントを呼び出す際に、特定の呼び出しのみモデルを変更できます。

**優先順位:**

1. Agent ツール呼び出し時の `model` パラメータ（最優先）
2. エージェント定義 frontmatter の `model` フィールド
3. `CLAUDE_CODE_SUBAGENT_MODEL` 環境変数（デフォルトのサブエージェントモデルを設定）
4. `inherit`（親スレッドのモデルを継承）

この機能により、通常は軽量なモデルを使いながら、複雑なタスクのみ高性能なモデルに切り替えるといったコスト最適化が可能です。

### `CLAUDE_CODE_SUBAGENT_MODEL` 環境変数

`CLAUDE_CODE_SUBAGENT_MODEL` を設定すると、サブエージェントのデフォルトモデルを指定できます。エージェント定義の `model` フィールドや、Agent ツール呼び出し時の `model` パラメータで明示的にモデルを指定した場合は、そちらが優先されます（上記「優先順位」参照）。

```bash
export CLAUDE_CODE_SUBAGENT_MODEL=haiku
```

### `CLAUDE_CODE_SUBAGENT_EFFORT` 環境変数

`CLAUDE_CODE_SUBAGENT_EFFORT` を設定すると、他でeffortが指定されていない場合にサブエージェントが動作するeffortレベルを指定できます。設定しない場合と異なり、セッションのeffortは継承されません。

### `CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` 環境変数

`CLAUDE_CODE_MAX_CONCURRENT_SUBAGENTS` を正の整数で設定すると、1セッションで同時に実行できるサブエージェント数の上限を変更できます。上限に達すると、Agent ツールでの新規起動は `Concurrent subagent limit reached` で失敗します。

TODO: 要確認 — デフォルト値が未解決。CHANGELOG は 64（メモリ4GB以下は32）、公式ドキュメント（sub-agents.md / env-vars.md）は「at least 20」と記載しており食い違う。

## CLIコマンド

### claude agents

設定済みのエージェント一覧を確認するコマンド:

```bash
claude agents
```

プラグイン開発時に定義したエージェントが正しく認識されているかを確認できます。

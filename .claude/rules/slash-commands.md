---
paths: plugins/*/commands/**/*.md, .claude/commands/**/*.md
---

# スラッシュコマンド

Markdown + YAML Frontmatter形式で記述します。

## スキルとの関係

スラッシュコマンドとスキルは統一されたコンセプトです。

| 種類 | ファイル | 用途 |
|------|----------|------|
| スラッシュコマンド | `commands/**/*.md` | シンプルなプロンプト展開 |
| スキル | `skills/**/SKILL.md` | 複雑なワークフロー、サポートファイル付き |

どちらも同じfrontmatterオプション（`allowed-tools`、`hooks`等）を使用できます。詳細は[skill-authoring.md](skill-authoring.md)を参照。

## 形式

```markdown
---
description: コマンドの説明
allowed-tools: Bash(git add:*), Bash(git commit:*)
model: haiku
argument-hint: [message]
disable-model-invocation: false
context: fork
---

コマンドの本体プロンプト

$ARGUMENTS で引数を受け取れます
```

## Frontmatterオプション

| フィールド | 必須 | 説明 | デフォルト |
|-----------|------|------|-----------|
| `description` | No | コマンドの説明（`/help`で表示） | プロンプトの最初の行 |
| `allowed-tools` | No | 使用可能なツール（カンマ/YAML形式） | 会話から継承 |
| `model` | No | 使用するモデル（`sonnet`, `opus`, `haiku`）| 未指定時は会話のモデルを使用 |
| `argument-hint` | No | 引数のヒント（オートコンプリート表示） | なし |
| `disable-model-invocation` | No | SlashCommandツール経由の実行を防止 | `false` |
| `context` | No | 実行コンテキスト（`fork`でサブエージェント実行） | 省略時はメインコンテキスト |
| `agent` | No | 使用するサブエージェント名 | なし |
| `hooks` | No | フック定義（[hooks.md](hooks.md)参照） | なし |
| `disallowed-tools` | No | スキルがアクティブな間、モデルから除外するツール（カンマ/YAML形式） | なし |
| `effort` | No | モデルエフォートレベル（`low` / `medium` / `high` / `xhigh`（対応モデルでのみ利用可能。非対応モデルでは `high` にフォールバック） / `max`） | 会話から継承 |

## 引数と環境変数

コマンド内で以下の構文で引数にアクセスできます:

| 構文 | 説明 | 例 |
|------|------|-----|
| `$ARGUMENTS` | 全ての引数を1つの文字列として取得 | `hello world` |
| `$ARGUMENTS[0]` | 最初の引数を取得（ブラケット記法） | `hello` |
| `$ARGUMENTS[1]` | 2番目の引数を取得 | `world` |
| `$0` | コマンド名自体 | `/mycommand` |
| `$1`, `$2`, `$3`... | 個別の位置指定引数のショートハンド（`$N` の `N` は1桁のみ。10番目以降は `$ARGUMENTS[10]` を使う） | `$1` = `hello` |
| `\$1`, `\$2`... | 数字の前の `$` をリテラルとして出力（エスケープ構文） | `\$1` → `$1`（展開されない） |
| `${CLAUDE_SESSION_ID}` | 現在のセッションID | セッション固有ID |

**使用例:**

```markdown
---
description: 引数を処理するコマンド
---

コマンド名: $0
全引数: $ARGUMENTS
1番目の引数: $1（または $ARGUMENTS[0]）
2番目の引数: $2（または $ARGUMENTS[1]）
```

`/mycommand hello world`を実行すると:

- `$0` = `/mycommand`
- `$ARGUMENTS` = `hello world`
- `$1` または `$ARGUMENTS[0]` = `hello`
- `$2` または `$ARGUMENTS[1]` = `world`

**対応する引数が渡されなかった場合の挙動**: テンプレートに `$1`、`$2` 等の位置指定プレースホルダーが含まれているが、コマンド実行時に対応する引数が渡されなかった場合、そのプレースホルダーはリテラル文字列としてそのまま出力に残ります（無言で削除されることはありません）。

例えば `$2` を参照するコマンドを引数1つだけで実行すると、出力中の `$2` はリテラルの `$2` という文字列のまま残ります。

**`\$` エスケープ構文**: `$` の直後に数字が続く場合（`$1`, `$2` 等）、`\$` を使うと引数展開されずにリテラルの `$` として出力されます。シェルスクリプトのサンプルコードなど、`$1` をリテラルとして表示したい場合に使用します。

**`$N` の展開ルール**: `$N` の `N` は1桁の数字のみが対象です。`$20` のような価格表記は `$2` + `0` として解釈されず、そのまま残ります。10番目以降の引数は `$ARGUMENTS[10]` のように添字記法で指定します。また、大文字1〜2文字の直後に書かれた `$N`（例: `ID$1`）は展開されずそのまま残ります。この位置で展開したい場合は `$ARGUMENTS[1]` を使います。

**引数値自体は再展開されない**: 引数の値そのものに`$ARGUMENTS`や`$1`のようなテンプレートマーカーと同じ文字列が含まれていても、その値が再度展開されることはありません。例えば `/mycommand '$1'` を実行した場合、`$1` の展開結果は文字列 `$1`（リテラル）であり、さらにそれが別の引数として再展開されることはありません。

```markdown
---
description: シェルスクリプトの引数例を表示するコマンド
---

スクリプト引数の例: \$1, \$2, \$3
（上記は \$ エスケープにより、引数展開されずリテラルとして表示されます）
```

## 環境変数

スラッシュコマンド内で使用可能な環境変数:

| 変数 | 説明 | 使用例 |
|------|------|--------|
| `${CLAUDE_SESSION_ID}` | 現在のセッションID | セッション固有のログファイル名生成 |
| `${CLAUDE_PLUGIN_ROOT}` | プラグインルートへの絶対パス | スクリプト実行パスの指定 |

**使用例:**

```markdown
---
description: セッション固有のログを記録する
allowed-tools:
  - Bash(echo:*,tee:*)
---

セッション${CLAUDE_SESSION_ID}のログを記録します。

ログファイルパス: `/tmp/claude-session-${CLAUDE_SESSION_ID}.log`

すべての出力をログファイルに保存してください。
```

## allowed-tools のベストプラクティス

**管理設定 `allowManagedPermissionRulesOnly` 下での事前承認:**

管理設定 `allowManagedPermissionRulesOnly` が有効な場合、マーケットプレイス、claude.ai、npm 由来のプラグインは `allowed-tools` で自身のツールを事前承認できません。公式Anthropic由来のプラグインと、管理設定が信頼を認めたソースのプラグインだけが事前承認を維持します。リポジトリ・ユーザー・`--add-dir` のスキル／コマンドも、`allowed-tools` による事前承認は行われません（管理側の許可ルールが別途必要です）。

TODO: 要確認 - 管理設定で「信頼を認めたソース」をどのように指定するかは未確認。

**必要最小限のツールのみ指定**（セキュリティ向上）:

カンマ区切り形式:

```yaml
# 良い例: 特定のコマンドパターンのみ許可
allowed-tools: Bash(git add:*), Bash(git commit:*)

# 注意: 広範なワイルドカード（Bash(*)はBashと同等に扱われる）
allowed-tools: Bash(*)  # Bashと同じ意味
```

YAML形式のリスト:

```yaml
# 良い例: 特定のツールのみ許可
allowed-tools:
  - Bash(git add:*)
  - Bash(git commit:*)
  - Read
  - Edit

# 注意: 広範なワイルドカード（Bash(*)はBashと同等に扱われる）
allowed-tools:
  - Bash(*)  # Bashと同じ意味
```

**注意**: `Bash(*)`は`Bash`と同等に扱われます。すべてのBashコマンドへのアクセスを許可する場合は、どちらの記法でも同じ意味になります。セキュリティ上の理由から、可能な限り具体的なパターンを指定することを推奨します。

**注意（`Write`/`NotebookEdit`/`Glob`はパス指定が効かない）**: `Write(path)`・`NotebookEdit(path)`・`Glob(path)`のように括弧内にパスを指定しても、パス単位の絞り込みは機能しません（起動時に警告が表示されます）。特定のパスに対する操作を許可・制限したい場合は、代わりに`Edit(path)`や`Read(path)`を使用してください。

```yaml
# 悪い例: Write/NotebookEdit/Globはパス指定が効かない
allowed-tools: Write(src/**), NotebookEdit(notebooks/**), Glob(docs/**)

# 良い例: パス単位の絞り込みが必要な場合はEdit/Readを使用
allowed-tools: Edit(src/**), Read(docs/**)
```

**`Tool(param:value)` 構文:**

ツールの入力パラメータでマッチングするパターンを指定できます。`*` ワイルドカードも使用可能です。

```yaml
# allowed-tools: Sonnetモデルのサブエージェントのみ許可
allowed-tools: Agent(model:sonnet)

# disallowed-tools: Opusモデルのサブエージェントをブロック
disallowed-tools: Agent(model:opus)
```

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

**`Tool(pattern)`構文に関する注意点:**

`allowed-tools`/`disallowed-tools`の`Tool(pattern)`形式（`hooks`のmatcher等、他のパーミッションルール記述箇所でも共通の構文）には、以下の点に注意してください。

- **閉じ括弧の後に余分な文字列を書かない**: `Bash(ls) x`のように閉じ括弧`)`の後に文字列が続くルールは、無効な設定として扱われ、意図したマッチングは行われません。本リポジトリのバリデーターはこのパターンを検出し警告します（警告ID: `trailing-text-after-paren`）。
- **パスパターンがコンパイルできない場合の挙動**: `Edit`/`Write`/`Read`のパスパターンに閉じられていない`[`のような、正規表現/グロブとしてコンパイルできない記述を含めると、そのルールはパターンとしてではなく、記述した文字列そのものをリテラルなパスとして扱う形でガードします（意図した範囲より狭い一致になる可能性があります）。
- **パスに括弧`()`を含める場合**: `Edit(path)`/`Write(path)`/`Read(path)`のパス部分に`()`を含むパターン（例: `Edit(src/(legacy)/**)`）を指定できます。この種のパターンはBashサンドボックス（`Bash`ツール経由のファイルアクセス制限）にも正しく反映されます。
- **Windowsパスでバックスラッシュと括弧を併用する場合の曖昧さ**: `Edit(C:\dir\(name)\**)`のように、バックスラッシュの直後に`(`が続く記法は、パスの区切り文字ではなく「エスケープされた括弧」として解釈されます。曖昧さを避けるため、パスの区切りにはバックスラッシュではなくスラッシュ`/`の使用を推奨します（[skill-authoring.md](skill-authoring.md)の「避けるべきこと」節も参照）。

## context

実行コンテキストを指定:

```yaml
---
context: fork
---
```

- `main`（デフォルト）: メインスレッドで実行
- `fork`: フォークされたサブエージェントコンテキストで実行

## hooks

コマンド実行時のフックを定義。詳細は[hooks.md](hooks.md)を参照:

```yaml
---
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: "${CLAUDE_PLUGIN_ROOT}/scripts/validate.sh"
  Stop:
    - hooks:
        - type: prompt
          prompt: "処理完了を確認"
---
```

### UserPromptSubmit フックとの実行順序

`UserPromptSubmit` フックは、スキル／カスタムスラッシュコマンドの展開前に実行されます。フックがプロンプトをブロックした場合、コマンド本文に埋め込まれたシェルコマンドも実行されません。詳細は[hooks.md](hooks.md)を参照してください。

## disable-model-invocation

危険な操作を手動実行のみに制限:

```yaml
---
disable-model-invocation: true
description: 本番デプロイ（手動実行のみ）
allowed-tools: Bash(deploy:*)
---
```

- `true`: Claudeの自動実行を禁止（ユーザーの手動実行のみ可能）
- `false`: Claudeが会話中に自動実行可能

## インラインシェル実行の無効化

スラッシュコマンドやプラグインコマンド内で `` !`command` `` 構文を使用したインラインシェル実行は、`disableSkillShellExecution` 設定により無効化できます。

この設定はユーザー側（`settings.json`）で制御するものです。プラグイン開発者は、インラインシェル実行が無効化されている環境でもコマンドが適切に動作するよう設計することを推奨します。

ファイル内のいずれかの `` !`command` `` にタブ・改行以外の生の制御文字が含まれると、そのファイルの `!` コマンドは1つも実行されません（`No shell command in <name> was run` と表示される）。コマンド文字列に制御文字を含めないでください。

## バリデーター警告のスキップ

バリデーターが出す警告を意図的にスキップするには、本文中にHTMLコメントを追加します:

```markdown
---
description: REST API作成
---

<!-- validator-disable dangerous-operation -->

APIエンドポイントを作成...
```

### 警告ID一覧

| 警告ID | 説明 |
|--------|------|
| `dangerous-operation` | 危険なキーワード（deploy, delete, drop, production, 本番）検出時の警告 |
| `broad-bash-wildcard` | `Bash(*)`使用時の警告（`Bash(*)`は`Bash`と同等に扱われますが、より具体的なパターンの使用を推奨） |
| `unscoped-path-tool` | `Write(path)`/`NotebookEdit(path)`/`Glob(path)`使用時の警告（これらのツールはパス単位の絞り込みに対応していないため、`Edit(path)`や`Read(path)`の使用を推奨） |
| `trailing-text-after-paren` | `Bash(ls) x`のように、`Tool(pattern)`の閉じ括弧の後に余分な文字列が続くパターンを検出した際の警告（このようなルールは無効な設定として扱われ、意図したマッチングは行われない） |

**注意**:

- キーワード検出は大文字小文字を区別しません（`DELETE`も`delete`として検出）。
- キーワード検出は単語境界を考慮したマッチングです。`dropdown`や`reproduction`のようにキーワードを部分文字列として含むだけの単語では警告は出ません。一方、`delete_all_records`や`production_env`のようなアンダースコア区切りの複合語や、`deletes`/`deployed`/`deploying`のような一般的な活用形（`s`/`es`/`d`/`ed`/`ing`）は引き続き検出されます。`drop`は子音重複を伴う活用形（`dropped`/`dropping`）も個別に検出対象です。
- 日本語キーワード「本番」については、単語境界の判定が英数字のみを対象としているため、前後が日本語同士の場合は実質的に機能せず、部分一致に近い挙動になります（例: 「台本番組」の「本番」も検出されます）。
- `Bash(*)`は`Bash`と同等に扱われます。バリデーターは依然として警告を出しますが、これはより具体的なパターンの使用を推奨するためです。

### HTML コメントと CLAUDE.md 自動注入

CLAUDE.md が Claude に自動注入される際、`<!-- ... -->` 形式の HTML コメントは Claude から**隠されます**。`Read` ツールで明示的にファイルを読む場合は引き続き表示されます。

**影響:**

- `<!-- validator-disable dangerous-operation -->` 等のバリデーター無効化コメントは、自動注入時に Claude には見えなくなります
- バリデーターはファイルを直接読んで検証するため、バリデーション自体には影響ありません
- コメントはファイル内に引き続き存在し、`Read` ツールで確認可能です

**用途:**

この仕様を活用して、Claude に見せたくない開発者向けのメモや設定を HTML コメントとして CLAUDE.md や `.claude/rules/*.md` に記述できます。

## サンドボックスモードでの制限

サンドボックスモードで実行されるスラッシュコマンドは、`.claude/skills`ディレクトリへの書き込みがブロックされます。

**制限される操作:**

- `.claude/skills`ディレクトリ内のスキルファイルの作成・変更・削除
- スラッシュコマンドからのスキル動的生成

**代替アプローチ:**

- スキルの動的生成が必要な場合は、プラグインの`Setup`フックを使用して初期セットアップ時に生成する
- 実行時の設定変更は、`.claude/skills`外のディレクトリに保存する
- スラッシュコマンドは既存のスキルを参照するのみにとどめる

詳細は[skill-authoring.md](skill-authoring.md)および[hooks.md](hooks.md)のセキュリティ注意事項を参照してください。

## シンボリックリンクパスの制限

プラグインの`commands`フィールドで指定するコマンドファイルへのパスがシンボリックリンクで、リンク先がプラグインディレクトリ外を指している場合、エラーで拒否されます（プラグインディレクトリ外のファイルを読み取れてしまうことを防ぐため）。詳細は[plugin-manifest.md](plugin-manifest.md)の「パスの重要なルール」を参照してください。

## ファイル名・フォルダ名の制限

隠し文字、文字方向を変える文字、空白に見える文字、`<`、`>` を含むファイル名／フォルダ名のスキル・コマンドは、リネームするまで提供されません。そのような文字を含む `name:` は無視されます。名前には通常の可視文字（kebab-case 推奨）のみを使用してください。本リポジトリのバリデーターは、スキル・コマンドのファイル名・フォルダ名とコマンドの `name:` に含まれるこれらの文字をエラーとして検出します。

## バンドルコマンドとの名前衝突に関する注意

Claude Codeには組み込みのバンドルコマンド（`/clear`, `/model`, `/memory`, `/code-review`, `/batch` 等）が存在します。バンドルコマンドとユーザー定義コマンドで名前が衝突した場合の動作は保証されないため、これらと同名のコマンドをプラグインで定義することは避けてください。

## `anthropic-skills` 名前空間に関する注意

名前空間が `anthropic-skills` になるコマンドファイル・workflowコマンドは読み込まれません。詳細は[skill-authoring.md](skill-authoring.md#スキルの自動検出)を参照してください。

## frontmatterフィールドにYAMLブール値キーワードを使う場合の注意

YAMLのブール値として解釈されるキーワード（`true`、`false`、`on`、`off`、`yes`、`no` 等）をfrontmatterの文字列フィールドに使用する場合は、文字列として引用符で囲む必要があります。

```yaml
# 正しい: 引用符で囲む
name: "on"
description: "off"

# 注意: YAMLではブール値として解釈される可能性がある
name: on
description: off
```

これはYAMLの仕様に由来する制約です。特に `on`、`off`、`yes`、`no` はYAML 1.1でブール値として扱われるため、コマンド名や説明文として使用する際は引用符で囲んでください。

## フィールド命名規則について

フロントマターのフィールド名は**Claude Code本体の仕様**に従っています。

- `allowed-tools`, `argument-hint`, `disable-model-invocation`: kebab-case（Claude Code公式仕様）

この命名規則は当プロジェクト独自のものではなく、Claude Codeでそのまま使用できる形式です。`agents.md`の`permissionMode`（camelCase）も同様にClaude Code本体の仕様に従っています。

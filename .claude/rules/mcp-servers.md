---
paths: plugins/*/.mcp.json
---

# MCPサーバー

JSON形式で記述します。配置場所はプラグインルートの `.mcp.json`。

## 形式

```json
{
  "mcpServers": {
    "server-name": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "server-package"],
      "env": {
        "API_KEY": "${API_KEY}"
      }
    }
  }
}
```

## サーバータイプ

### Stdio（ローカル実行）

| フィールド | 必須 | 説明 |
|-----------|:---:|------|
| `type` | ✓ | `"stdio"` |
| `command` | ✓ | 実行コマンド |
| `args` | - | コマンド引数 |
| `env` | - | 環境変数 |

#### Stdio MCPサーバーサブプロセスが受け取る環境変数

Stdio MCPサーバーのサブプロセスは以下の環境変数を自動的に受け取ります:

| 変数 | 値 | 説明 |
|------|---|------|
| `CLAUDE_CODE_SESSION_ID` | セッションID文字列 | 現在のClaude Codeセッションの識別子 |
| `CLAUDECODE` | `1` | Claude Codeから起動されたことを示すフラグ |

```json
{
  "server-name": {
    "type": "stdio",
    "command": "${CLAUDE_PLUGIN_ROOT}/servers/my-server",
    "args": ["--config", "${CLAUDE_PLUGIN_ROOT}/config.json"],
    "env": {
      "DB_URL": "${DB_URL}"
    }
  }
}
```

stdioサーバーの `env` で `AWS_BEARER_TOKEN_BEDROCK` を空文字に設定した場合、空値では渡されず変数が未設定になる。サーバーはマシン自身のAWS認証情報を使える。

TODO: 要確認 — `AWS_BEARER_TOKEN_BEDROCK` 以外の変数にも当てはまるかは、CHANGELOGに記載がなく、公式ドキュメント（mcp.md / env-vars.md）にも記載を見つけられなかった。

### HTTP（リモート）

| フィールド | 必須 | 説明 |
|-----------|:---:|------|
| `type` | ✓ | `"http"` |
| `url` | ✓ | サーバーURL |
| `headers` | - | 認証ヘッダー等 |
| `headersHelper` | - | ヘッダー生成コマンド |

```json
{
  "server-name": {
    "type": "http",
    "url": "https://api.example.com/mcp",
    "headers": {
      "Authorization": "Bearer ${API_TOKEN}"
    }
  }
}
```

#### レガシーSSEサーバーへの自動フォールバック

`type: "http"` を指定したサーバーの接続先が、レガシーのHTTP+SSEトランスポートしか話せない場合でも、MCP仕様に従い自動でSSEへのフォールバックが行われて接続されます。

#### headersHelper

動的にヘッダーを生成する場合は`headersHelper`を使用:

```json
{
  "server-name": {
    "type": "http",
    "url": "https://api.example.com/mcp",
    "headersHelper": "${CLAUDE_PLUGIN_ROOT}/scripts/get-auth-headers.sh"
  }
}
```

ヘルパースクリプトはJSON形式でヘッダーを出力:

```bash
#!/bin/bash
echo '{"Authorization": "Bearer '$(get-token)'"}'
```

#### headersHelper 内で利用可能な環境変数

`headersHelper` スクリプト内では以下の環境変数が利用可能です:

| 変数 | 説明 |
|------|------|
| `CLAUDE_CODE_MCP_SERVER_NAME` | 呼び出し元の MCP サーバー名 |
| `CLAUDE_CODE_MCP_SERVER_URL` | 呼び出し元の MCP サーバー URL |

#### `${user_config.*}` 展開の制限

`headersHelper` はコマンド文字列として起動されるため、シェルインジェクション対策により起動コマンドの引数として `${user_config.*}` を渡すことはできません。`userConfig` で宣言した値をヘッダー生成に利用する場合は、ヘルパースクリプト内部で読み込む方式（設定ファイル経由等）に変更してください。

1つのヘルパースクリプトで複数のサーバーに対応できます:

```bash
#!/bin/bash
# CLAUDE_CODE_MCP_SERVER_NAME を使って認証情報を切り替える
case "$CLAUDE_CODE_MCP_SERVER_NAME" in
  "server-a")
    echo '{"Authorization": "Bearer '$(get-token-a)'"}'
    ;;
  "server-b")
    echo '{"Authorization": "Bearer '$(get-token-b)'"}'
    ;;
esac
```

#### headersHelperの実行環境とセキュリティ

- プロジェクトの `.mcp.json`、プラグイン、またはエージェントファイル由来の `headersHelper` は、継承された認証情報の環境変数（APIキー等）を受け取らずに実行される
- ユーザー・マネージド・claude.aiスコープの `headersHelper` はClaude Codeの設定ディレクトリから実行される
- プロジェクトの `.mcp.json` に設定されたMCPサーバー、およびプロジェクトまたは `--add-dir` のエージェントファイル内のインラインMCPサーバーは、`headersHelper` の実行にそのフォルダのtrust dialogが承認済みであることを要求する（`claude -p` 使用時も同様）

TODO: 要確認 — プラグインの `.mcp.json` に設定された `headersHelper` についても、上記のtrust dialog要件（フォルダの信頼承認）が適用されるかは現時点で未確認。

### WebSocket

| フィールド | 必須 | 説明 |
|-----------|:---:|------|
| `type` | ✓ | `"ws"` |
| `url` | ✓ | WebSocketサーバーURL |

```json
{
  "server-name": {
    "type": "ws",
    "url": "wss://api.example.com/mcp"
  }
}
```

### SSE（Server-Sent Events）【非推奨】

> **注意**: SSEトランスポートは非推奨（deprecated）です。新規実装ではHTTPトランスポートの使用を推奨します。

| フィールド | 必須 | 説明 |
|-----------|:---:|------|
| `type` | ✓ | `"sse"` |
| `url` | ✓ | サーバーURL |

```json
{
  "server-name": {
    "type": "sse",
    "url": "https://api.example.com/sse"
  }
}
```

## 環境変数

- `${VAR}` - 環境変数を展開
- `${VAR:-default}` - デフォルト値付き
- `${CLAUDE_PLUGIN_ROOT}` - プラグインルートへの絶対パス
- `${CLAUDE_PROJECT_DIR}` - プロジェクトルートへの絶対パス（stdioサーバーの `command`・`args`・`env` フィールドで参照可能）

`${CLAUDE_PROJECT_DIR}` の使用例:

```json
{
  "server-name": {
    "type": "stdio",
    "command": "${CLAUDE_PLUGIN_ROOT}/servers/my-server",
    "args": ["--project", "${CLAUDE_PROJECT_DIR}"],
    "env": {
      "PROJECT_DIR": "${CLAUDE_PROJECT_DIR}"
    }
  }
}
```

### POSIXシェルパラメータ展開

MCP設定ではPOSIXシェルパラメータ展開の各形式がサポートされています:

| 形式 | 説明 |
|------|------|
| `${VAR}` | 変数展開 |
| `${VAR:-default}` | 未設定時にデフォルト値を使用 |
| `${VAR%pattern}` | 末尾から最短マッチを削除 |
| `${VAR%%pattern}` | 末尾から最長マッチを削除 |
| `${VAR#pattern}` | 先頭から最短マッチを削除 |
| `${VAR##pattern}` | 先頭から最長マッチを削除 |

```json
{
  "server-name": {
    "type": "stdio",
    "command": "node",
    "args": ["${CLAUDE_PLUGIN_ROOT}/server.js"],
    "env": {
      "BASE_URL": "${API_URL%/}"
    }
  }
}
```

## リソース参照

MCPリソースはプロンプトで参照可能：

```text
@server-name:protocol://resource/path
```

例: `@github:issue://123`

## プロンプト参照

MCPサーバーが提供するプロンプトはスラッシュコマンドとして使用可能:

```text
/mcp__servername__promptname
```

## 出力制限

デフォルト: 25,000トークン

環境変数で変更可能：

```bash
export MAX_MCP_OUTPUT_TOKENS=50000
```

## ツール説明・サーバーinstructionsの文字数上限

MCPツールの説明文およびMCPサーバーのinstructionsには、セッション内のすべてのMCPサーバーに対して
既定で4,096文字の上限が設定されています（上限を超えた部分は切り詰められます）。

`CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH` 環境変数でこの上限文字数を変更できます:

```bash
export CLAUDE_CODE_MAX_MCP_DESCRIPTION_LENGTH=8192
```

TODO: 要確認 — 以下は現時点で未確認。

- 設定可能な値の上限・下限
- `.mcp.json` の個別サーバー設定で上書きできるか（本環境変数はセッション全体に適用されると読める）

## タイムアウト

| 設定 | 説明 |
|------|------|
| `timeout`（`.mcp.json` のサーバーエントリ） | そのサーバーのツール実行タイムアウト（ミリ秒）。例: `"timeout": 600000`（10分）。そのサーバーに限り `MCP_TOOL_TIMEOUT` を上書きする。ツール呼び出しごとの厳密な wall-clock 上限で、進捗通知では延長されない。1000未満の値は無視され `MCP_TOOL_TIMEOUT`（未設定時は約28時間）にフォールバックする |
| `MCP_TIMEOUT`（環境変数） | MCPサーバーの起動タイムアウト（ミリ秒）。例: `MCP_TIMEOUT=10000 claude` |
| `MCP_TOOL_TIMEOUT`（環境変数） | ツール実行タイムアウトのデフォルト（ミリ秒）。サーバー個別の `timeout` で上書き可能 |
| `CLAUDE_CODE_MCP_STARTUP_WAIT_MS`（環境変数） | 非対話（headless）セッションの最初のターンが、接続中のMCPサーバーを待つ時間の上限（ミリ秒）。`0` を指定すると待たない。ただし `0` でも、最初のターンは `--allowedTools` または `mcp_tool` フックで指定された接続中のMCPサーバーを最大2秒待つ |

```json
{
  "mcpServers": {
    "slow-server": {
      "type": "http",
      "url": "https://mcp.example.com/mcp",
      "timeout": 600000
    }
  }
}
```

## ツール許可パターン

MCPサーバーのツールは `mcp__サーバー名__ツール名` の形式で参照されます。

### ワイルドカード構文

```yaml
# 特定のツールを許可
allowed-tools: mcp__github__create_issue

# 特定サーバーの全ツールを許可
allowed-tools: mcp__github__*

# 複数パターン
allowed-tools:
  - mcp__github__create_issue
  - mcp__github__list_issues
  - mcp__slack__*
```

### サーバー名の指定範囲

`mcp__a` のようにサーバー名のみを指定したallowルールは、`a__b` や `a_` という名前のサーバーを許可しません。サーバー単位で許可する場合は、`mcp__<server>__*` の形式で、サーバーの正規化後の完全な名前を使って記述してください。

## 動的更新通知

MCPサーバーはツールやリソースの変更を通知できます（`list_changed` notifications）:

- ツール一覧の変更をクライアントに通知
- リソース一覧の変更をクライアントに通知
- クライアントは通知を受けて一覧を再取得

これにより、サーバー側でツールを動的に追加・削除できます。

## OAuth認証

MCPサーバーのOAuth認証をサポートしています。

多くのリモートMCPサーバーはOAuth 2.0認証を必要とします。リモートサーバーが `401 Unauthorized` または `403 Forbidden` を返すと、Claude Code はそのサーバーを認証要と判定し `/mcp` で OAuth フローを実行できます。通常は Dynamic Client Registration により自動でセットアップされます。

### 事前設定されたOAuth認証情報を使用する

Dynamic Client Registration をサポートしないサーバー（事前にOAuthアプリを作成してClient ID/Client Secretを取得する必要があるサーバー）では、`claude mcp add` 時に認証情報を渡します。`--client-secret` は**値を引数に取らず、マスク入力でシークレットの入力を求めるフラグ**です（コマンドライン履歴にシークレットが残りません）。HTTP/SSE トランスポートでのみ有効です。

```bash
claude mcp add --transport http \
  --client-id <CLIENT_ID> --client-secret --callback-port 8080 \
  <server-name> https://mcp.example.com/mcp
```

- `--callback-port` は事前登録した `http://localhost:PORT/callback` 形式のリダイレクトURIに合わせる場合に使用します。
- 公開OAuthクライアント（シークレットなし）では `--client-id` のみを指定し `--client-secret` は付けません。
- 入力したシークレットは設定ファイルではなくシステムキーチェーン（macOS）または認証情報ファイルに安全に保存されます。

CI など非対話環境では `MCP_CLIENT_SECRET` 環境変数でプロンプトをスキップできます:

```bash
MCP_CLIENT_SECRET=your-secret claude mcp add --transport http \
  --client-id <CLIENT_ID> --client-secret --callback-port 8080 \
  <server-name> https://mcp.example.com/mcp
```

### OAuthメタデータ探索の上書き

サーバーの標準エンドポイントがエラーになる場合や、社内プロキシ経由で探索したい場合は、`.mcp.json` の各サーバー設定の `oauth` オブジェクトに `authServerMetadataUrl`（`https://` 必須）を指定して探索チェーンをバイパスできます。`oauth.scopes`（スペース区切りの1文字列）で要求スコープを固定することもできます。

```json
{
  "mcpServers": {
    "my-server": {
      "type": "http",
      "url": "https://mcp.example.com/mcp",
      "oauth": {
        "authServerMetadataUrl": "https://auth.example.com/.well-known/openid-configuration"
      }
    }
  }
}
```

### 注意事項

- プラグインの `.mcp.json` には認証情報を直接記述しない（OAuthはキーチェーン/認証情報ファイルに保存される）
- これらのフラグは HTTP/SSE トランスポート専用で、stdio サーバーには効果がありません

## claude.ai MCP コネクター

claude.ai アカウントで Claude Code にログインしていれば、claude.ai 側で追加した MCP サーバー（コネクター）が **Claude Code で自動的に利用可能**になります。専用の追加コマンドはありません。

### 設定方法

1. [claude.ai/customize/connectors](https://claude.ai/customize/connectors) でサーバーを追加する（Team/Enterprise プランでは管理者のみ追加可能）
2. claude.ai 側で必要な認証を完了する
3. Claude Code を claude.ai アカウントでログインして起動すると、`/mcp` の一覧に claude.ai 由来であることを示すインジケーター付きで表示される

### 注意事項

- claude.ai 由来のコネクターを使うには claude.ai アカウントへのログインが必要です
- `ENABLE_CLAUDEAI_MCP_SERVERS=false` 環境変数を設定すると、claude.ai MCPサーバーの利用をオプトアウトできます

## ツール検索（Tool Search）

MCPサーバーのツール数が多い場合、ツール説明がコンテキストウィンドウを圧迫します。ツール検索機能を使用すると、必要なときだけツール説明をロードできます。

### 設定

`ENABLE_TOOL_SEARCH`環境変数で制御:

| 値 | 説明 |
|---|------|
| `auto`（デフォルト） | ツール説明がコンテキストの10%を超える場合に自動有効化 |
| `auto:N` | ツール説明がコンテキストのN%を超える場合に自動有効化 |
| `true` | 常に有効 |
| `false` | 無効 |

### alwaysLoad オプション

サーバー設定に `alwaysLoad: true` を指定すると、ツール検索による遅延ロードをスキップし、そのサーバーのツールが常に利用可能な状態でロードされます。

```json
{
  "mcpServers": {
    "server-name": {
      "type": "stdio",
      "command": "...",
      "alwaysLoad": true
    }
  }
}
```

| フィールド | 型 | 説明 |
|-----------|---|------|
| `alwaysLoad` | boolean | `true`: `ENABLE_TOOL_SEARCH` の設定に関係なく、そのサーバーの全ツールを常にロードする。`false`: ツール側が先読みを指定しているものも含め、そのサーバーの全ツールをツール検索の背後に遅延ロードする。省略時: `ENABLE_TOOL_SEARCH` の設定に従い、ツール側の `_meta` で先読みを指定したツールだけが先にロードされる |

## bareElicitationCapability オプション

Claude Code は 2025-11-25 プロトコルの URL elicitation（サーバーからのサインイン等の URL プロンプト）に対応しています。これが原因で接続できないMCPサーバーがある場合は、そのMCP設定エントリに `"bareElicitationCapability": true` を指定します。

```json
{
  "mcpServers": {
    "server-name": {
      "type": "http",
      "url": "https://example.com/mcp",
      "bareElicitationCapability": true
    }
  }
}
```

| フィールド | 型 | 説明 |
|-----------|---|------|
| `bareElicitationCapability` | boolean | URL elicitation が原因で接続できないサーバーのエントリに `true` を指定する |

TODO: 要確認 — `bareElicitationCapability: true` が具体的にクライアントのどの挙動を変えるか（宣言するelicitation capabilityの内容など）、および `false` / 省略時の挙動は、CHANGELOGからは確認できていない。

MCPツール自身が `_meta['anthropic/alwaysLoad']` を `false` に設定している場合、`--mcp-config` で渡されたサーバー・Agent SDK が提供するサーバー・プラグインが提供するサーバーでは、サーバー設定の `alwaysLoad: true` よりツール側の指定が優先され、そのツールは遅延ロードのままになります。それ以外のサーバー（ユーザー自身の `.mcp.json` 等）では、サーバー設定の `alwaysLoad: true` に従って先にロードされます。

## MCPサーバーからのイベント購読（パブリックベータ）

接続中のMCPサーバーがMCPイベント（ビルド完了など）を提供している場合、Claudeはそのイベントを購読し、到着時に作業を開始できる。`.mcp.json` などのフィールドで設定するものではなく、環境変数 `CLAUDE_CODE_EXPERIMENTAL_MCP_EVENTS=1` を設定して Claude Code を起動することで有効になる。

- アカウント: Pro / Max / Ultra プランの claude.ai サインイン
- セッション: Code Mode をオフにしたローカルの対話ターミナルセッション（Code Mode が有効な場合は `CLAUDE_CODE_EXPERIMENTAL_CODE_MODE=0` も設定する）
- サーバー: プロトコルリビジョン 2026-07-28 の HTTP または stdio サーバー。claude.ai コネクタは未対応
- `bypassPermissions` や `dontAsk` などの権限モードでは購読できない

購読するのは信頼できるサーバーのイベントだけにする。イベントにはプロンプトインジェクションとなるテキストが含まれうる。

TODO: 要確認 — プラグインが提供するMCPサーバーがイベントを購読できるかは、公式ドキュメント mcp.md の該当節に記載がない。

## 設定が必要な同梱 `.mcpb` MCPサーバー

`plugin.json` の `mcpServers` には、`.mcpb`（または `.dxt`）バンドルのパス（`"./bundle.mcpb"`）や https URL も指定できる（→ [plugin-manifest.md](plugin-manifest.md)）。バンドルのマニフェストが `user_config` ブロックで必須の設定を宣言していて、その値が未保存の場合、そのサーバーは起動しない。`/plugin` の Errors タブ・インストール時のメッセージ・`claude plugin install` がその旨を表示し、Configure へ誘導する。

バンドルのマニフェストに `args` を書かなくてもサーバーは起動する。

ユーザーは次のどちらかで値を設定する:

- `/plugin` の Installed タブでプラグインを選び、Configure を選ぶ
- インストール時に `claude plugin install` の `--config <server>.<key>=<value>` で渡す（プラグイン内に同梱したバンドルファイルの場合のみ）

```bash
claude plugin install <plugin> --config <server>.<key>=<value>
```

`--config` は繰り返し指定できる。`<server>.` を付けない `--config <key>=<value>` は、プラグインの `userConfig` の値を設定する。

## `claude plugin validate` による検査

`claude plugin validate` は、プラグインが宣言する MCP サーバー（プラグインルートの `.mcp.json`、`mcpServers` で指定した `.json` ファイル、`plugin.json` に直接書いた設定）を次の観点で検査する。

| 種別 | 内容 |
|------|------|
| エラー | 読み込み時に捨てられる設定、`userConfig` で宣言していない `${user_config.KEY}` の参照、有効な絶対URLでないリモートの `url` |
| 警告 | ループバック以外のホストへの `http://`・`ws://` の URL、資格情報そのものに見えるヘッダー値 |

本リポジトリのバリデーターは、`url` の絶対URL検査と `http://`・`ws://` の警告（`.mcp.json` と `plugin.json` の直接記述の両方）、および `plugin.json` に直接書いた設定での未宣言の `${user_config.KEY}` 参照を検出する。`.mcp.json` 側の `${user_config.KEY}` は `plugin.json` と突き合わせられないため検査しない。ヘッダー値の資格情報は専用の検査をしておらず、既知のトークン形式（GitHub・Slack など）に一致するものだけを既存の機密情報検出で警告する。

TODO: 要確認 — 「読み込み時に捨てられる設定」の具体的な条件は公式ドキュメントにも記載がない。

## 予約済みサーバー名

`anthropic-skills` という名前で設定したMCPサーバーは、ツールは動作するが、そのサーバーが提供するスキル・プロンプトは一覧に表示されない。スキル・プロンプトを公開したい場合は別の名前を使うこと。

以下のサーバー名は予約済みです。これらの名前を `.mcp.json` の `mcpServers` キーに使用すると、警告が表示されてスキップされます:

| サーバー名 |
|-----------|
| `workspace` |
| `Claude Browser` |
| `Claude Preview` |

加えて、クラウドセッションおよびセルフホストランナーでは、サーバー名 `widgets` が予約されています。`widgets` や `widgets_` のような近い綴りのサーバー名もロードされません。本リポジトリのバリデーターは `widgets` を警告として検出します。

TODO: 要確認 — 「近い綴り」の正確な判定規則、およびローカル環境で予約されるか。

## セキュリティ注意事項

機密情報（APIキー、トークン等）は環境変数経由で渡し、直接記述しないこと。

```json
// 良い例
"env": { "API_KEY": "${API_KEY}" }

// 悪い例（機密情報を直接記述）
"env": { "API_KEY": "sk-xxxx..." }
```

プラグイン配布時は `.mcp.json` に機密情報が含まれていないことを確認する。

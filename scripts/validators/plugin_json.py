"""
plugin.json のバリデーター
"""

import os
import re
from pathlib import Path
from typing import Any

from .base import (
    LISTING_FIELDS,
    ValidationResult,
    find_reserved_plugin_name,
    parse_json_safe,
    validate_kebab_case,
)
from .mcp_json import find_user_config_references, validate_server_url
from .monitors_json import validate_monitors_entries

USER_CONFIG_TYPES = {"string", "number", "boolean", "directory", "file"}

# パス先頭の環境変数プレースホルダ（${VAR} / $VAR）
LEADING_VARIABLE_PATTERN = re.compile(r"^(?:\$\{[^}]*\}|\$[A-Za-z_][A-Za-z0-9_]*)")


def _is_path_traversal(path_str: str) -> bool:
    r"""パスがプラグインディレクトリ外を指すか（パストラバーサル）を判定する

    `../` による上位参照に加えて、絶対パスもプラグインディレクトリ外を指すものとして
    扱う。POSIXの `/etc/commands` だけでなく、Windowsのドライブレター付きパス
    （`C:\commands`）とUNCパス（`\\server\share`）も対象になる。

    Windowsではバックスラッシュもパス区切りとして扱われる。区切り文字を `/` に
    寄せてから判定しないと、Linux上の検証で `..\outside` のようなWindows形式の
    パストラバーサルを見逃してしまう。

    先頭の `${CLAUDE_PLUGIN_ROOT}` のような変数はランタイムで絶対パスに展開されるため、
    プラグインルートを指す基点として扱う。字句的に正規化すると
    `${CLAUDE_PLUGIN_ROOT}/../outside` の `..` が変数セグメントを相殺して `outside`
    になり、実際には親ディレクトリを指すパスを見逃してしまう。

    基点として扱うのは先頭にある変数だけに限る。文字列のどこかに変数があれば基点扱い
    にすると、`/etc/passwd${X}` のような絶対パスが変数トークン1つで絶対パス判定を
    すり抜けてしまう。
    """
    unified = path_str.replace("\\", "/")
    leading_variable = LEADING_VARIABLE_PATTERN.match(unified)
    if leading_variable:
        # 先頭の変数を基点とみなし、それ以降の相対移動だけを見る
        unified = unified[leading_variable.end() :].lstrip("/")
        if not unified:
            return False
    elif unified.startswith("/") or re.match(r"^[A-Za-z]:/", unified):
        # 絶対パス（POSIX / UNC / Windowsドライブレター）
        return True
    normalized = os.path.normpath(unified).replace("\\", "/")
    return normalized == ".." or normalized.startswith("../")


def _validate_no_path_traversal(
    result: ValidationResult, file_path: Path, field_label: str, value: Any
) -> None:
    """パス指定フィールドがプラグインディレクトリ外を指していないか検証する

    文字列または文字列の配列のみを対象とする。オブジェクト（`lspServers`/`hooks`の
    インライン設定、`monitors`のインライン定義エントリ等）はファイルパスではないため
    対象外とする。
    """
    if isinstance(value, str):
        candidates = [value]
    elif isinstance(value, list):
        candidates = [v for v in value if isinstance(v, str)]
    else:
        return
    for p in candidates:
        if _is_path_traversal(p):
            result.add_error(
                f"{file_path.name}: {field_label}はプラグインディレクトリ外を指すパスを"
                f"指定できません（パストラバーサル）: {p}"
            )


def _validate_dependency_object(
    result: ValidationResult,
    file_path: Path,
    dep: dict[str, Any],
    index: int,
) -> None:
    """dependencies配列内のオブジェクト形式エントリを検証する"""
    label = f"dependencies[{index}]"
    dep_name = dep.get("name")
    if "name" not in dep:
        result.add_error(f"{file_path.name}: {label}.nameが必須です")
    elif not isinstance(dep_name, str) or not dep_name:
        result.add_error(f"{file_path.name}: {label}.nameは文字列が必要です")
    else:
        dep_error = validate_kebab_case(dep_name)
        if dep_error:
            msg = f"{label}.nameはkebab-case（小文字とハイフン）のみ: {dep_name}"
            result.add_warning(f"{file_path.name}: {msg}")

    dep_version = dep.get("version")
    if dep_version is not None and (not isinstance(dep_version, str) or not dep_version):
        result.add_error(f"{file_path.name}: {label}.versionは文字列が必要です")

    dep_marketplace = dep.get("marketplace")
    if dep_marketplace is not None and (
        not isinstance(dep_marketplace, str) or not dep_marketplace
    ):
        result.add_error(f"{file_path.name}: {label}.marketplaceは文字列が必要です")


def _validate_user_config_mapping(
    result: ValidationResult,
    file_path: Path,
    user_config: Any,
    label: str,
) -> None:
    """userConfig のスキーマを検証する（トップレベルと per-channel で共通使用）"""
    if not isinstance(user_config, dict):
        result.add_error(
            f"{file_path.name}: {label}はオブジェクト（キーと設定項目のマッピング）が必要です"
        )
        return
    for config_key, config_value in user_config.items():
        if not isinstance(config_value, dict):
            result.add_error(f"{file_path.name}: {label}.{config_key}はオブジェクトが必要です")
            continue
        config_type = config_value.get("type")
        if "type" not in config_value:
            result.add_error(f"{file_path.name}: {label}.{config_key}.typeが必須です")
        elif config_type not in USER_CONFIG_TYPES:
            result.add_error(
                f"{file_path.name}: {label}.{config_key}.typeは"
                "string/number/boolean/directory/fileのいずれかが必要です"
            )
        if "title" not in config_value:
            result.add_error(f"{file_path.name}: {label}.{config_key}.titleが必須です")
        elif not isinstance(config_value["title"], str) or not config_value["title"]:
            result.add_error(f"{file_path.name}: {label}.{config_key}.titleは文字列が必要です")
        if "description" not in config_value:
            result.add_error(f"{file_path.name}: {label}.{config_key}.descriptionが必須です")
        elif not isinstance(config_value["description"], str) or not config_value["description"]:
            result.add_error(
                f"{file_path.name}: {label}.{config_key}.descriptionは文字列が必要です"
            )
        # sensitiveはブール値のみ
        sensitive = config_value.get("sensitive")
        if sensitive is not None and not isinstance(sensitive, bool):
            result.add_error(
                f"{file_path.name}: {label}.{config_key}.sensitiveはブール値が必要です"
            )
        # defaultの型がtypeと整合するかをチェック
        if "default" in config_value and config_type in USER_CONFIG_TYPES:
            default_value = config_value["default"]
            if config_type == "number":
                # boolはintのサブクラスなので除外
                if isinstance(default_value, bool) or not isinstance(default_value, (int, float)):
                    result.add_error(
                        f"{file_path.name}: {label}.{config_key}.defaultは"
                        "数値（type: number）が必要です"
                    )
            elif config_type == "boolean":
                if not isinstance(default_value, bool):
                    result.add_error(
                        f"{file_path.name}: {label}.{config_key}.defaultは"
                        "真偽値（type: boolean）が必要です"
                    )
            elif config_type in {"string", "directory", "file"}:
                if not isinstance(default_value, str):
                    result.add_error(
                        f"{file_path.name}: {label}.{config_key}.defaultは"
                        f"文字列（type: {config_type}）が必要です"
                    )


# ファイルパスで指定できるコンポーネントフィールドと、読み込まれるファイルの拡張子
_FILE_EXTENSION_RULES = {
    "commands": ".md",
    "outputStyles": ".md",
    "workflows": ".js",
}


def validate_plugin_json(file_path: Path, content: str) -> ValidationResult:
    """plugin.jsonを検証する"""
    result = ValidationResult()

    data = parse_json_safe(content, file_path, result)
    if data is None:
        return result

    # 必須フィールド
    if not data.get("name"):
        result.add_error(f"{file_path.name}: nameが必須です")
    else:
        name = data["name"]
        # kebab-caseチェック
        kebab_error = validate_kebab_case(name)
        if kebab_error:
            result.add_error(f"{file_path.name}: {kebab_error}")
        if " " in name:
            result.add_error(f"{file_path.name}: nameにスペースは使用できません")
        reserved_error = find_reserved_plugin_name(name)
        if reserved_error:
            result.add_error(f"{file_path.name}: {reserved_error}")

    # バージョン形式
    version = data.get("version", "")
    if version and not re.match(r"^\d+\.\d+\.\d+", version):
        result.add_warning(
            f"{file_path.name}: versionはセマンティックバージョニング（x.y.z）を推奨: {version}"
        )

    # userConfigの確認（v2.1.83以降）
    user_config = data.get("userConfig")
    if user_config is not None:
        _validate_user_config_mapping(result, file_path, user_config, "userConfig")

    # ディレクトリ掲載用フィールドの確認（icon はプラグイン内の画像パス、他は https URL）
    for field in LISTING_FIELDS:
        value = data.get(field)
        if value is None:
            continue
        if field == "icon":
            if not isinstance(value, str) or not value.startswith("./"):
                result.add_warning(
                    f"{file_path.name}: iconはプラグイン内の画像ファイルへのパス（./で始まる）を"
                    f"指定してください: {value}"
                )
        elif not isinstance(value, str) or not value.startswith("https://"):
            result.add_warning(
                f"{file_path.name}: {field}はhttps://のURLを指定してください: {value}"
            )

    # plugin.json に直接書いた MCP サーバー設定の確認
    _validate_inline_mcp_servers(result, file_path, data.get("mcpServers"), user_config)

    # channelsの確認（v2.1.80以降）
    channels = data.get("channels")
    if channels is not None:
        if not isinstance(channels, list):
            result.add_error(f"{file_path.name}: channelsは配列が必要です")
        else:
            mcp_servers = data.get("mcpServers")
            # mcp_keys が空 set のままなら mcpServers が未宣言。
            # mcpServers: {} と未宣言は動作上どちらも整合性チェックの根拠が無いため同一扱い。
            mcp_keys: set[str] = set(mcp_servers.keys()) if isinstance(mcp_servers, dict) else set()
            for i, entry in enumerate(channels):
                prefix = f"{file_path.name}: channels[{i}]"
                if not isinstance(entry, dict):
                    result.add_error(f"{prefix}: エントリはオブジェクトが必要です")
                    continue

                # serverの検証: 存在→型→値の順
                server = entry.get("server")
                if server is None:
                    result.add_error(f"{prefix}: serverは必須です")
                elif not isinstance(server, str):
                    result.add_error(f"{prefix}: serverは文字列が必要です")
                elif not server:
                    result.add_error(f"{prefix}: serverは空文字列にできません")
                elif mcp_keys and server not in mcp_keys:
                    # mcpServers が同じ plugin.json 内に宣言されている場合のみ整合性チェック
                    result.add_warning(
                        f"{prefix}: server '{server}' が mcpServers のキーと一致しません"
                        f"（mcpServers: {sorted(mcp_keys)}）"
                    )

                # per-channel userConfig はトップレベル userConfig と同じスキーマ
                channel_user_config = entry.get("userConfig")
                if channel_user_config is not None:
                    _validate_user_config_mapping(
                        result,
                        file_path,
                        channel_user_config,
                        f"channels[{i}].userConfig",
                    )

    # defaultEnabled の確認（v2.1.154以降）
    default_enabled = data.get("defaultEnabled")
    if default_enabled is not None and not isinstance(default_enabled, bool):
        result.add_error(f"{file_path.name}: defaultEnabledはブール値（true/false）が必要です")

    # 公式スキーマに存在しないフィールドを警告
    # settings は plugin.json のフィールドではなく、settings.json はプラグインルート
    # 直下に配置すれば自動検出される。誤って指定された場合にサイレント無視を防ぐ。
    if "settings" in data:
        result.add_warning(
            f"{file_path.name}: settingsはplugin.jsonの公式フィールドではありません。"
            f"settings.jsonはプラグインルート直下に配置すれば自動検出されます"
        )

    # dependenciesの確認
    dependencies = data.get("dependencies")
    if dependencies is not None:
        if not isinstance(dependencies, list):
            result.add_error(f"{file_path.name}: dependenciesは配列が必要です")
        else:
            for i, dep in enumerate(dependencies):
                if isinstance(dep, str):
                    if not dep:
                        result.add_error(f"{file_path.name}: dependencies[{i}]は空文字列です")
                    else:
                        dep_error = validate_kebab_case(dep)
                        if dep_error:
                            msg = f"dependencies[{i}]はkebab-case（小文字とハイフン）のみ: {dep}"
                            result.add_warning(f"{file_path.name}: {msg}")
                elif isinstance(dep, dict):
                    _validate_dependency_object(result, file_path, dep, i)
                else:
                    result.add_error(
                        f"{file_path.name}: dependencies[{i}]は文字列またはオブジェクトが必要です"
                    )

    # monitors がインライン配列の場合はエントリを検証（v2.1.105以降）
    monitors = data.get("monitors")
    if isinstance(monitors, list):
        validate_monitors_entries(monitors, file_path, result)

    # experimental ブロックの確認（v2.1.129以降）
    experimental = data.get("experimental")
    if experimental is not None:
        if not isinstance(experimental, dict):
            result.add_error(f"{file_path.name}: experimentalはオブジェクトが必要です")
        else:
            # experimental.monitors がインライン配列の場合はエントリを検証
            exp_monitors = experimental.get("monitors")
            if isinstance(exp_monitors, list):
                validate_monitors_entries(exp_monitors, file_path, result)
            # experimental 内パスのパストラバーサル確認・./プレフィックスチェック
            for field in ["monitors", "themes"]:
                value = experimental.get(field)
                _validate_no_path_traversal(result, file_path, f"experimental.{field}", value)
                if value and isinstance(value, str) and not value.startswith("./"):
                    result.add_warning(
                        f"{file_path.name}: experimental.{field}"
                        f"のパスは./で始めることを推奨: {value}"
                    )
            # experimental 内デフォルトパスの冗長チェック
            exp_default_paths = {
                "monitors": ["./monitors/monitors.json"],
                "themes": ["./themes/", "./themes"],
            }
            for field, defaults in exp_default_paths.items():
                value = experimental.get(field)
                if isinstance(value, str) and value in defaults:
                    result.add_warning(
                        f"{file_path.name}: experimental.{field}"
                        f"はデフォルトパス（{value}）と同一のため指定不要です。削除してください"
                    )

    # パス指定フィールドのパストラバーサル確認（プラグインディレクトリ外を指すパスは拒否）
    # lspServersはstring/objectの両方が有効だが、objectの場合はインライン設定のため対象外
    for field in ["commands", "outputStyles", "themes", "monitors", "lspServers"]:
        _validate_no_path_traversal(result, file_path, field, data.get(field))

    # types（Mod の型宣言 .d.ts ファイル）はパス文字列のみ
    types_value = data.get("types")
    if types_value is not None and not isinstance(types_value, str):
        result.add_error(f"{file_path.name}: typesは文字列（.d.tsファイルのパス）が必要です")

    # パスの確認
    path_fields = [
        "commands",
        "agents",
        "skills",
        "hooks",
        "mcpServers",
        "lspServers",
        "outputStyles",
        "monitors",
        "themes",
        "types",
    ]
    for field in path_fields:
        value = data.get(field)
        if value and isinstance(value, str) and not value.startswith("./"):
            # skills はプラグインルートを指す "." も正式に許容されるパス
            if field == "skills" and value == ".":
                continue
            # mcpServers は .mcpb/.dxt バンドルの https URL も指定できる
            if field == "mcpServers" and value.startswith("https://"):
                continue
            result.add_warning(f"{file_path.name}: {field}のパスは./で始めることを推奨: {value}")

    # skills フィールドはディレクトリパスのみ有効（ファイルパス指定はエラー、v2.1.145以降）
    skills_value = data.get("skills")
    if skills_value is not None:
        skills_paths = [skills_value] if isinstance(skills_value, str) else skills_value
        if isinstance(skills_paths, list):
            for skill_path in skills_paths:
                if isinstance(skill_path, str) and Path(skill_path).suffix:
                    result.add_error(
                        f"{file_path.name}: skillsにはディレクトリパスを指定してください。"
                        f"ファイルパス（{skill_path}）を指定するとエラーになります"
                    )

    # 拡張子が原因で読み込まれないファイルパス（ディレクトリは拡張子なしのパスとして扱う）
    for field, allowed_ext in _FILE_EXTENSION_RULES.items():
        value = data.get(field)
        paths = [value] if isinstance(value, str) else value
        if not isinstance(paths, list):
            continue
        for item in paths:
            if not isinstance(item, str):
                continue
            suffix = Path(item).suffix
            if suffix and suffix != allowed_ext:
                result.add_warning(
                    f"{file_path.name}: {field}のファイル（{item}）は拡張子が{allowed_ext}"
                    f"ではないため読み込まれません"
                )

    # デフォルトパスと同一のコンポーネント参照は冗長
    default_paths = {
        "commands": ["./commands/", "./commands"],
        "agents": ["./agents/", "./agents"],
        "skills": ["./skills/", "./skills"],
        "hooks": ["./hooks/hooks.json"],
        "mcpServers": ["./.mcp.json"],
        "lspServers": ["./.lsp.json"],
        "monitors": ["./monitors/monitors.json"],
        "themes": ["./themes/", "./themes"],
    }
    for field, defaults in default_paths.items():
        value = data.get(field)
        if isinstance(value, str) and value in defaults:
            result.add_warning(
                f"{file_path.name}: {field}はデフォルトパス（{value}）と同一のため"
                f"指定不要です。削除してください"
            )

    # v2.1.129以降: monitors, themes はトップレベルではなく experimental ブロック配下を推奨
    for field in ["monitors", "themes"]:
        if field in data:
            result.add_warning(
                f"{file_path.name}: {field}はトップレベルではなくexperimentalブロック配下に"
                f"宣言することを推奨します（v2.1.129以降）。トップレベル宣言も引き続き動作します"
            )

    return result


def _validate_inline_mcp_servers(
    result: ValidationResult, file_path: Path, mcp_servers: Any, user_config: Any
) -> None:
    """インラインの mcpServers について、url と ${user_config.KEY} の参照を検証する

    mcpServers は配列でも指定でき、その中のインライン設定（オブジェクト）も対象にする。
    パス文字列やバンドルの指定は対象外。
    """
    if isinstance(mcp_servers, dict):
        server_maps = [mcp_servers]
    elif isinstance(mcp_servers, list):
        server_maps = [item for item in mcp_servers if isinstance(item, dict)]
    else:
        return
    declared = set(user_config) if isinstance(user_config, dict) else set()
    for server_name, config in (pair for m in server_maps for pair in m.items()):
        if not isinstance(config, dict):
            continue
        if config.get("type") in ("http", "sse", "ws"):
            validate_server_url(result, file_path, f"mcpServers.{server_name}", config.get("url"))
        for key in sorted(find_user_config_references(config) - declared):
            result.add_error(
                f"{file_path.name}: mcpServers.{server_name}: userConfigで宣言されていない"
                f"${{user_config.{key}}} を参照しています"
            )

"""
スキルのバリデーター
"""

import re
from pathlib import Path

from .base import (
    ValidationResult,
    add_yaml_warnings,
    get_disabled_warnings,
    is_valid_boolean_value,
    name_dirs_under,
    parse_frontmatter,
    to_str,
    validate_agent_field,
    validate_allow_ask_glob_fields,
    validate_allowed_tools,
    validate_context_field,
    validate_effort_field,
    validate_frontmatter_size,
    validate_name_chars,
    validate_string_or_list_field,
    validate_tool_pattern_field,
)

# ブール値フィールドの許可値ヒント（yes/no/on/off/1/0を大文字小文字区別なしで許可）
_BOOLEAN_HINT = "true/false/yes/no/on/off/1/0のいずれか（大文字小文字区別なし）"


def validate_skill(file_path: Path, content: str) -> ValidationResult:
    """スキルを検証する"""
    result = ValidationResult()
    frontmatter, body, yaml_warnings = parse_frontmatter(content)
    disabled_warnings = get_disabled_warnings(content)

    add_yaml_warnings(result, file_path, yaml_warnings)
    validate_frontmatter_size(result, file_path, content)

    # nameの確認
    name = frontmatter.get("name", "")
    name_str = to_str(name)
    if not name_str:
        result.add_error(f"{file_path.name}: nameが必須です")
    else:
        # 形式チェック
        if len(name_str) > 64:
            result.add_error(
                f"{file_path.name}: nameは64文字以内にしてください: {len(name_str)}文字"
            )
        # fullmatch を使う。match だと `$` が末尾改行の直前にもマッチし、
        # "my-skill\n" のような制御文字付きの名前を通してしまう
        if not re.fullmatch(r"[a-z0-9-]+", name_str):
            result.add_error(f"{file_path.name}: nameは小文字、数字、ハイフンのみ使用可能です")
        # 予約語チェック
        if "anthropic" in name_str.lower() or "claude" in name_str.lower():
            result.add_error(f"{file_path.name}: nameに予約語（anthropic, claude）は使用できません")

    # フォルダ名の確認（使用できない文字を含むスキルは提供されない）
    for dir_name in name_dirs_under(file_path, "skills"):
        validate_name_chars(result, file_path, f"フォルダ名 '{dir_name}'", dir_name)

    # descriptionの確認
    description = frontmatter.get("description", "")
    description_str = to_str(description)
    if not description_str:
        result.add_error(f"{file_path.name}: descriptionが必須です")
    elif len(description_str) > 1536:
        result.add_error(
            f"{file_path.name}: descriptionは1536文字以内にしてください: {len(description_str)}文字"
        )

    # contextの確認（forkのみサポート、省略時はメインコンテキスト）
    validate_context_field(result, file_path, frontmatter)

    # backgroundの確認（context: forkはデフォルトでバックグラウンド実行され、
    # background: falseで個別にオプトアウト可能）
    background = frontmatter.get("background")
    if background is not None and not is_valid_boolean_value(background):
        result.add_error(f"{file_path.name}: backgroundはブール値が必要です（{_BOOLEAN_HINT}）")

    # modelの値チェック
    model = frontmatter.get("model", "")
    model_str = to_str(model)
    valid_models = ["sonnet", "opus", "haiku", ""]
    if model_str and model_str not in valid_models:
        result.add_warning(f"{file_path.name}: modelが不正: {model_str}（sonnet/opus/haiku）")

    # user-invocableの確認（boolean型。yes/no/on/off/1/0も許可）
    user_invocable = frontmatter.get("user-invocable")
    if user_invocable is not None and not is_valid_boolean_value(user_invocable):
        result.add_error(f"{file_path.name}: user-invocableはブール値が必要です（{_BOOLEAN_HINT}）")

    # agentの確認（空でない文字列）
    validate_agent_field(result, file_path, frontmatter)

    # allow/askのツール名位置グロブを検証（v2.1.166以降）
    validate_allow_ask_glob_fields(result, file_path, frontmatter)

    # allowed-toolsの確認（リスト形式対応）
    validate_allowed_tools(result, file_path, frontmatter, disabled_warnings)
    validate_tool_pattern_field(
        result, file_path, "allowed-tools", frontmatter.get("allowed-tools"), disabled_warnings
    )

    # disallowed-toolsの確認（文字列またはリスト形式、v2.1.152以降）
    validate_string_or_list_field(
        result, file_path, "disallowed-tools", frontmatter.get("disallowed-tools")
    )
    validate_tool_pattern_field(
        result,
        file_path,
        "disallowed-tools",
        frontmatter.get("disallowed-tools"),
        disabled_warnings,
    )

    # effortの確認（v2.1.80以降。v2.1.111でxhigh追加、maxも従来から有効）
    validate_effort_field(
        result,
        file_path,
        frontmatter,
        ["low", "medium", "high", "xhigh", "max"],
        hint="low/medium/high/xhigh/max",
    )

    # display-name の確認（v2.1.186以降: kebab-case/snake_case/camelCase対応）
    display_name_variants = [
        (k, frontmatter[k])
        for k in ("display-name", "display_name", "displayName")
        if k in frontmatter
    ]
    if display_name_variants:
        field_key, display_name_val = display_name_variants[0]
        if not to_str(display_name_val):
            result.add_error(f"{file_path.name}: {field_key}は空にできません")

    # default-enabled の確認（v2.1.186以降: kebab-case/snake_case/camelCase対応）
    default_enabled_variants = [
        (k, frontmatter[k])
        for k in ("default-enabled", "default_enabled", "defaultEnabled")
        if k in frontmatter
    ]
    if default_enabled_variants:
        field_key, default_enabled_val = default_enabled_variants[0]
        if not is_valid_boolean_value(default_enabled_val):
            result.add_error(
                f"{file_path.name}: {field_key}はブール値が必要です（{_BOOLEAN_HINT}）"
            )

    # fallback（v2.1.186以降）: 1単語のためkebab-case/snake_case/camelCaseすべて同形。
    # display-name/default-enabledのようなバリアント処理は不要。
    # 任意の値を受け付けるため型チェックもなし。

    # metadata の確認（v2.1.186以降: 任意のキーと値のペア）
    # metadataはネストされたオブジェクトのため、本リポジトリの簡易パーサー
    # （base.py の _FrontmatterParser）では値を取得できず、解析時に
    # 「ネストされたオブジェクトはサポートされていません」警告が出る（hooksと同じ制限・非致命的）。
    # そのため frontmatter["metadata"] の値を使った検証はできない。
    # metadata.* サブキーの命名規則（kebab-case/snake_case/camelCase）はClaude Code
    # ランタイム側の仕様であり、このバリデーターでは検証対象外。

    # hooksの確認（形式警告のみ）
    hooks = frontmatter.get("hooks")
    if hooks is not None:
        # hooksはYAML形式で定義されるため、フロントマターで直接設定されている場合は警告
        result.add_warning(f"{file_path.name}: hooksはhooks.jsonでの定義を推奨します")

    # 本文の行数チェック
    body_lines = body.strip().split("\n")
    if len(body_lines) > 500:
        result.add_warning(f"{file_path.name}: 本文が500行超（{len(body_lines)}行）。分割を検討")

    return result

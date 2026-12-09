"""
スラッシュコマンドのバリデーター
"""

import re
from pathlib import Path

from .base import (
    WARNING_DANGEROUS_OPERATION,
    ValidationResult,
    add_yaml_warnings,
    get_disabled_warnings,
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

# 引用符なしのYAMLブール値キーワードを検出するパターン
# 文字列フィールド（description, name）で引用符なしのブール値キーワードを検出する
_UNQUOTED_BOOL_PATTERN = re.compile(
    r"^(description|name)\s*:\s*(?![\"'])(true|false|on|off|yes|no|y|n)\s*$",
    re.IGNORECASE | re.MULTILINE,
)

# 危険そうなキーワード（disable-model-invocationの検討を促す警告用）
# 単語境界を考慮したマッチングにより、"dropdown"や"reproduction"のような
# キーワードを部分文字列として含むだけの単語への誤検知を避ける。
# 単語構成文字にアンダースコアを含めないため、delete_all_records や
# production_env のようなスネークケースの複合語も引き続き検知できる。
# 右側境界は一般的な活用形サフィックス（s/es/d/ed/ing）を許容するため、
# "Deletes all records"や"Deploys the app"のような、実際のコマンド
# 説明で普通に使われる活用形も引き続き検知できる。"drop"は子音重複を
# 伴う活用形（dropped/dropping）を持つため、_KEYWORD_EXTRA_SUFFIXES で
# 個別に追加サフィックスを許容する。
# 注意: 単語構成文字クラスはASCII英数字のみ（[A-Za-z0-9]）のため、
# 日本語キーワード「本番」については前後が日本語同士だと境界が常に
# 成立し、単純な部分文字列一致とほぼ同じ挙動になる（例:
# 「台本番組」の「本番」も引き続き誤検知される）。日本語の形態素解析
# までは対応しておらず、ハイフン・スペース・カタカナ等で区切られた
# ケースのみ改善される
_DANGEROUS_KEYWORDS = ["deploy", "delete", "drop", "production", "本番"]
# 規則活用（s/es/d/ed/ing）でカバーできない、子音重複等を伴う活用形の追加パターン
_KEYWORD_EXTRA_SUFFIXES = {
    "drop": ["ped", "ping"],
}
_DANGEROUS_KEYWORD_PATTERNS = []
for _kw in _DANGEROUS_KEYWORDS:
    _suffixes = ["e?s", "e?d", "ing", *_KEYWORD_EXTRA_SUFFIXES.get(_kw, [])]
    _suffix_group = "|".join(_suffixes)
    _DANGEROUS_KEYWORD_PATTERNS.append(
        re.compile(rf"(?<![A-Za-z0-9]){re.escape(_kw)}(?:{_suffix_group})?(?![A-Za-z0-9])")
    )


def _find_unquoted_bool_fields(content: str) -> list[tuple[str, str]]:
    """frontmatterで引用符なしのYAMLブール値キーワードを持つフィールドを検出する"""
    if not content.startswith("---"):
        return []
    lines = content.split("\n")
    end_idx = -1
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            end_idx = i
            break
    if end_idx == -1:
        return []
    frontmatter_text = "\n".join(lines[1:end_idx])
    return _UNQUOTED_BOOL_PATTERN.findall(frontmatter_text)


def validate_slash_command(file_path: Path, content: str) -> ValidationResult:
    """スラッシュコマンドを検証する"""
    result = ValidationResult()
    frontmatter, body, yaml_warnings = parse_frontmatter(content)
    disabled_warnings = get_disabled_warnings(content)

    add_yaml_warnings(result, file_path, yaml_warnings)
    validate_frontmatter_size(result, file_path, content)

    # description / name フィールドに引用符なしのYAMLブール値キーワードが使われていないか確認
    bool_fields = _find_unquoted_bool_fields(content)
    bool_field_names = {field for field, _ in bool_fields}
    for field, keyword in bool_fields:
        result.add_warning(
            f"{file_path.name}: {field}にYAMLブール値キーワードが使用されています。"
            f'引用符で囲んでください（例: {field}: "{keyword}"）'
        )

    # ファイル名・フォルダ名・nameの確認（使用できない文字を含むコマンドは提供されない）
    validate_name_chars(result, file_path, f"ファイル名 '{file_path.stem}'", file_path.stem)
    for dir_name in name_dirs_under(file_path, "commands"):
        validate_name_chars(result, file_path, f"フォルダ名 '{dir_name}'", dir_name)
    name = frontmatter.get("name")
    if isinstance(name, str):
        validate_name_chars(result, file_path, "name", name)

    # descriptionの確認
    description_raw = frontmatter.get("description")
    if "description" not in bool_field_names and not description_raw:
        # 本文の最初の行がデフォルトになるが、明示的に設定することを推奨
        if body.strip():
            result.add_warning(
                f"{file_path.name}: descriptionが未設定（本文の最初の行がデフォルトで使用される）"
            )
        else:
            result.add_error(f"{file_path.name}: descriptionが未設定で本文も空")

    # argument-hintの確認（文字列型）
    argument_hint = frontmatter.get("argument-hint")
    if argument_hint is not None:
        if not isinstance(argument_hint, str) or not argument_hint.strip():
            result.add_warning(f"{file_path.name}: argument-hintは空でない文字列が必要です")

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

    # contextの確認（forkのみサポート、省略時はメインコンテキスト）
    validate_context_field(result, file_path, frontmatter)

    # agentの確認（空でない文字列）
    validate_agent_field(result, file_path, frontmatter)

    # disable-model-invocationの確認
    disable_model = frontmatter.get("disable-model-invocation", False)
    # 危険そうなキーワードが含まれる場合は警告
    description = frontmatter.get("description", "")
    description_str = to_str(description)
    body_lower = body.lower()
    description_lower = description_str.lower()
    if any(
        pattern.search(body_lower) or pattern.search(description_lower)
        for pattern in _DANGEROUS_KEYWORD_PATTERNS
    ):
        if disable_model is not True:
            if WARNING_DANGEROUS_OPERATION not in disabled_warnings:
                result.add_warning(
                    f"{file_path.name}: 危険な操作の可能性。disable-model-invocation: trueを検討"
                )

    # modelの値チェック（短縮形のみ許可、inheritは不可）
    model = frontmatter.get("model")
    model_str = str(model).strip() if model is not None else ""
    valid_models = {"sonnet", "opus", "haiku"}
    if model_str and model_str not in valid_models:
        result.add_warning(f"{file_path.name}: modelが不正: {model_str}（sonnet/opus/haiku）")

    # effortの確認（v2.1.80以降。v2.1.111でxhigh追加、maxも従来から有効）
    validate_effort_field(
        result,
        file_path,
        frontmatter,
        ["low", "medium", "high", "xhigh", "max"],
        hint="low/medium/high/xhigh/max",
    )

    return result

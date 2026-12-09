"""
サブエージェントのバリデーター
"""

import re
from pathlib import Path

from .base import (
    ValidationResult,
    add_yaml_warnings,
    get_disabled_warnings,
    parse_frontmatter,
    to_str,
    validate_allow_ask_glob_fields,
    validate_effort_field,
    validate_frontmatter_size,
    validate_kebab_case,
    validate_string_or_list_field,
    validate_tool_pattern_field,
)


def _validate_task_syntax(tools_str: str) -> bool:
    """Task(agent_type)構文の妥当性を検証する"""
    # Task(xxx) の形式をチェック（xxxは空でない）
    pattern = r"Task\([^)]+\)"
    matches = re.findall(pattern, tools_str)
    if not matches:
        return False
    # すべてのマッチが有効な形式かチェック
    for match in matches:
        # Task() の中身が空でないことを確認
        inner = match[5:-1]  # "Task(" と ")" を除去
        if not inner.strip():
            return False
    return True


def validate_agent(file_path: Path, content: str) -> ValidationResult:
    """サブエージェントを検証する"""
    result = ValidationResult()
    frontmatter, body, yaml_warnings = parse_frontmatter(content)

    # nameフィールドを持たない.mdはエージェント定義として扱わない
    # （agents/配下のREADME.md等のドキュメント用ファイルには警告を一切出さない。
    # .claude/rules/agents.md参照）
    name = frontmatter.get("name", "")
    name_str = to_str(name)
    if not name_str:
        return result

    validate_frontmatter_size(result, file_path, content)

    add_yaml_warnings(result, file_path, yaml_warnings)
    disabled_warnings = get_disabled_warnings(content)

    # kebab-case（小文字とハイフンのみ）チェック
    kebab_error = validate_kebab_case(name_str)
    if kebab_error:
        result.add_error(f"{file_path.name}: {kebab_error}")

    # 256文字を超えるnameはエージェントが拒否される
    if len(name_str) > 256:
        result.add_error(f"{file_path.name}: nameは256文字以内にしてください: {len(name_str)}文字")

    # descriptionの確認
    description = frontmatter.get("description", "")
    description_str = to_str(description)
    if not description_str:
        result.add_error(f"{file_path.name}: descriptionが必須です")
    elif len(description_str) < 20:
        result.add_warning(
            f"{file_path.name}: descriptionが短すぎます。いつ使うべきかを明確に記述してください"
        )

    # modelの値チェック（v2.1.74以降: フルモデルIDも使用可能）
    model = frontmatter.get("model", "")
    model_str = to_str(model)
    valid_shorthand_models = ["sonnet", "opus", "haiku", "inherit"]
    # フルモデルID（例: claude-opus-4-5, claude-sonnet-4-6, claude-haiku-4-5-20251001）のパターン
    # 照合には fullmatch を使う（match だと末尾改行を通してしまうため）
    full_model_id_pattern = re.compile(r"claude-[a-z]+-[0-9][a-z0-9-]*")
    if (
        model_str
        and model_str not in valid_shorthand_models
        and not full_model_id_pattern.fullmatch(model_str)
    ):
        result.add_warning(
            f"{file_path.name}: modelが不正: {model_str}"
            f"（sonnet/opus/haiku/inherit またはフルモデルID例: claude-sonnet-4-6）"
        )

    # permissionModeの値チェック
    permission_mode = frontmatter.get("permissionMode", "")
    permission_mode_str = to_str(permission_mode)
    valid_modes = ["default", "manual", "acceptEdits", "bypassPermissions", "plan", "dontAsk", ""]
    if permission_mode_str and permission_mode_str not in valid_modes:
        result.add_error(f"{file_path.name}: permissionModeの値が不正です: {permission_mode_str}")

    # memoryの値チェック（v2.1.33以降）
    memory = frontmatter.get("memory", "")
    memory_str = to_str(memory)
    valid_memory_scopes = ["user", "project", "local", ""]
    if memory_str and memory_str not in valid_memory_scopes:
        result.add_error(
            f"{file_path.name}: memoryの値が不正です: {memory_str}（user/project/local）"
        )

    # isolationの値チェック（v2.1.50以降）
    isolation = frontmatter.get("isolation", "")
    isolation_str = to_str(isolation)
    valid_isolation_modes = ["worktree", ""]
    if isolation_str and isolation_str not in valid_isolation_modes:
        result.add_error(f"{file_path.name}: isolationの値が不正です: {isolation_str}（worktree）")

    # effortの値チェック（v2.1.78以降、xhighはv2.1.111以降）
    validate_effort_field(
        result,
        file_path,
        frontmatter,
        ["low", "medium", "high", "xhigh", "max"],
        level="error",
        hint="low/medium/high/xhigh/max",
    )

    # backgroundの値チェック（v2.1.49以降）
    background = frontmatter.get("background")
    if background is not None and not isinstance(background, bool):
        result.add_error(
            f"{file_path.name}: backgroundはブール値（true/false）が必要です: {background}"
        )

    # initialPromptの値チェック（v2.1.83以降）
    initial_prompt = frontmatter.get("initialPrompt")
    if initial_prompt is not None and not isinstance(initial_prompt, str):
        result.add_error(f"{file_path.name}: initialPromptは文字列が必要です: {initial_prompt}")

    # omitClaudeMdの値チェック
    omit_claude_md = frontmatter.get("omitClaudeMd")
    if omit_claude_md is not None and not isinstance(omit_claude_md, bool):
        result.add_error(
            f"{file_path.name}: omitClaudeMdはブール値（true/false）が必要です: {omit_claude_md}"
        )

    # autoCompactWindowの値チェック（100000〜1000000 の整数。範囲外は無視される）
    auto_compact_window = frontmatter.get("autoCompactWindow")
    if auto_compact_window is not None and (
        isinstance(auto_compact_window, bool)
        or not isinstance(auto_compact_window, int)
        or not (100000 <= auto_compact_window <= 1000000)
    ):
        result.add_error(
            f"{file_path.name}: autoCompactWindowは100000〜1000000の整数が必要です"
            f"（範囲外の値は無視されます）: {auto_compact_window}"
        )

    # allow/askのツール名位置グロブを検証（v2.1.166以降）
    validate_allow_ask_glob_fields(result, file_path, frontmatter)

    # experimental.cacheTtlの確認（v2.1.248以降: プロンプトキャッシュTTL "5m"/"1h"）
    # experimentalはネストされたオブジェクトのため、本リポジトリの簡易パーサー
    # （base.py の _FrontmatterParser）では値を取得できず、解析時に
    # 「ネストされたオブジェクトはサポートされていません」警告が出る（hooks/metadataと同じ制限・非致命的）。
    # そのため frontmatter["experimental"] の値を使ったcacheTtlの値検証はできない。

    # toolsの確認（リスト形式検証）
    tools = frontmatter.get("tools")
    validate_string_or_list_field(result, file_path, "tools", tools)
    validate_tool_pattern_field(result, file_path, "tools", tools, disabled_warnings)
    # Task(agent_type) 構文の検証
    if tools is not None:
        tools_str = (
            tools if isinstance(tools, str) else " ".join(tools) if isinstance(tools, list) else ""
        )
        if "Task(" in tools_str and not _validate_task_syntax(tools_str):
            result.add_warning(
                f"{file_path.name}: Task()構文の形式を確認してください（例: Task(agent-name)）"
            )

    # disallowedToolsの確認（リスト形式検証）
    disallowed_tools = frontmatter.get("disallowedTools")
    validate_string_or_list_field(result, file_path, "disallowedTools", disallowed_tools)
    validate_tool_pattern_field(
        result, file_path, "disallowedTools", disallowed_tools, disabled_warnings
    )

    # skillsの確認（リスト形式検証）
    validate_string_or_list_field(result, file_path, "skills", frontmatter.get("skills"))

    # 本文（システムプロンプト）の確認
    if not body.strip():
        result.add_warning(f"{file_path.name}: システムプロンプト（本文）が空です")

    return result

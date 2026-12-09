"""
skill.py のテスト
"""

from pathlib import Path
from textwrap import dedent

from scripts.validators.skill import validate_skill


class TestValidateSkill:
    """スキル検証のテスト"""

    def test_valid_skill(self):
        content = dedent("""
            ---
            name: processing-pdfs
            description: PDFファイルを処理する。ユーザーがPDFについて言及した時に使用。
            ---
            スキル本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert len(result.warnings) == 0

    def test_missing_name(self):
        content = dedent("""
            ---
            description: 説明
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("name" in e for e in result.errors)

    def test_name_too_long(self):
        content = dedent(f"""
            ---
            name: {"a" * 65}
            description: 説明
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("64文字" in e for e in result.errors)

    def test_name_invalid_format(self):
        content = dedent("""
            ---
            name: Invalid_Name
            description: 説明
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("小文字" in e for e in result.errors)

    def test_name_reserved_word_claude(self):
        content = dedent("""
            ---
            name: my-claude-plugin
            description: 説明
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("予約語" in e for e in result.errors)

    def test_name_reserved_word_anthropic(self):
        content = dedent("""
            ---
            name: anthropic-helper
            description: 説明
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("予約語" in e for e in result.errors)

    def test_missing_description(self):
        content = dedent("""
            ---
            name: test-skill
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("description" in e for e in result.errors)

    def test_description_too_long(self):
        content = dedent(f"""
            ---
            name: test-skill
            description: {"あ" * 1537}
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("1536文字" in e for e in result.errors)

    def test_description_exactly_1536_no_error(self):
        """descriptionがちょうど1536文字の場合はエラーが出ないことを確認（v2.1.105以降）"""
        content = dedent(f"""
            ---
            name: test-skill
            description: {"あ" * 1536}
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_description_over_1024_no_error(self):
        """descriptionが1025文字（旧上限超）でもエラーが出ないことを確認（v2.1.105以降）"""
        content = dedent(f"""
            ---
            name: test-skill
            description: {"あ" * 1025}
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_body_too_long(self):
        long_body = "\n".join([f"行 {i}" for i in range(501)])
        content = f"""---
name: test-skill
description: 説明
---
{long_body}"""
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert any("500行" in w for w in result.warnings)

    def test_yaml_warning_multiline(self):
        """YAMLの複数行構文で警告が出ることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: >
              折り畳み形式の説明
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert any("複数行" in w for w in result.warnings)

    def test_valid_context_fork(self):
        """context: forkが有効であることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            context: fork
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_invalid_context(self):
        """無効なcontext値でエラーが出ることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            context: invalid
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("context" in e for e in result.errors)

    def test_context_main_invalid(self):
        """context: mainは無効（forkのみサポート）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            context: main
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("context" in e and "fork" in e for e in result.errors)

    def test_user_invocable_boolean(self):
        """user-invocableがブール値であることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            user-invocable: true
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_user_invocable_boolean_like_string(self):
        """user-invocableはyes/no/on/off/1/0も有効なブール値として扱う"""
        for value in ("yes", "no", "on", "off", "1", "0", "YES", "Off"):
            content = dedent(f"""
                ---
                name: test-skill
                description: テストスキルの説明
                user-invocable: {value}
                ---
                本文
            """).strip()
            result = validate_skill(Path("SKILL.md"), content)
            assert not result.has_errors(), f"{value}: {result.errors}"

    def test_user_invocable_invalid(self):
        """user-invocableがブール値でない場合エラー"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            user-invocable: maybe
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("user-invocable" in e for e in result.errors)

    def test_background_valid(self):
        """backgroundがブール値の場合はエラーにならない"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            context: fork
            background: false
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_background_invalid(self):
        """backgroundがブール値でない場合エラー"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            background: maybe
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("background" in e for e in result.errors)

    def test_agent_valid(self):
        """agentが空でない文字列であることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            agent: my-agent
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_agent_empty_error(self):
        """agentが空の場合エラー"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            agent:
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("agent" in e for e in result.errors)

    def test_allowed_tools_list_format(self):
        """allowed-toolsがリスト形式で指定できることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            allowed-tools:
              - Read
              - Write
              - Bash(git:*)
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_allowed_tools_list_bash_wildcard_warning(self):
        """allowed-toolsリスト形式でBash(*)警告が出ることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            allowed-tools:
              - Read
              - Bash(*)
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert any("Bash(*)" in w for w in result.warnings)

    def test_hooks_warning(self):
        """hooksが設定されている場合に警告が出ることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            hooks: some-hooks
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert any("hooks" in w for w in result.warnings)

    def test_allowed_tools_string_format(self):
        """allowed-toolsが文字列形式で指定できることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            allowed-tools: Read, Write, Grep
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_allowed_tools_string_bash_wildcard_warning(self):
        """allowed-tools文字列形式でBash(*)警告が出ることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            allowed-tools: Read, Bash(*)
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert any("Bash(*)" in w for w in result.warnings)

    def test_allowed_tools_param_value_syntax(self):
        """Tool(param:value)構文がallowed-toolsで受け入れられることを確認（v2.1.178以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            allowed-tools:
              - Agent(model:sonnet)
              - Bash(git:*)
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert not result.warnings

    def test_disallowed_tools_param_value_syntax(self):
        """Tool(param:value)構文がdisallowed-toolsで受け入れられることを確認（v2.1.178以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            disallowed-tools:
              - Agent(model:opus)
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_allowed_tools_trailing_text_after_paren_warning(self):
        """閉じ括弧の後に余分な文字列があるパターンで警告が出ることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            allowed-tools: Bash(ls) x
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert any("Bash(ls) x" in w for w in result.warnings)

    def test_disallowed_tools_trailing_text_after_paren_warning(self):
        """disallowed-toolsでも閉じ括弧の後に余分な文字列があるパターンを検出することを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            disallowed-tools: Bash(ls) x
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert any("Bash(ls) x" in w for w in result.warnings)

    def test_valid_model_sonnet(self):
        """model: sonnetが有効であることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            model: sonnet
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert not any("model" in w for w in result.warnings)

    def test_valid_model_opus(self):
        """model: opusが有効であることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            model: opus
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert not any("model" in w for w in result.warnings)

    def test_valid_model_haiku(self):
        """model: haikuが有効であることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            model: haiku
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert not any("model" in w for w in result.warnings)

    def test_invalid_model(self):
        """無効なmodel値で警告が出ることを確認"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            model: gpt-4
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert any("model" in w for w in result.warnings)

    def test_valid_effort_low(self):
        """effort: lowが有効であることを確認（v2.1.80以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            effort: low
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert not any("effort" in w for w in result.warnings)

    def test_valid_effort_medium(self):
        """effort: mediumが有効であることを確認（v2.1.80以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            effort: medium
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert not any("effort" in w for w in result.warnings)

    def test_valid_effort_high(self):
        """effort: highが有効であることを確認（v2.1.80以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            effort: high
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert not any("effort" in w for w in result.warnings)

    def test_valid_effort_xhigh(self):
        """effort: xhighが有効であることを確認（v2.1.111以降、Opus 4.7専用）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            effort: xhigh
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert not any("effort" in w for w in result.warnings)

    def test_valid_effort_max(self):
        """effort: maxが有効であることを確認（v2.1.80以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            effort: max
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert not any("effort" in w for w in result.warnings)

    def test_invalid_effort(self):
        """無効なeffort値で警告が出ることを確認（v2.1.80以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            effort: ultra
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert any("effort" in w for w in result.warnings)

    def test_invalid_effort_normal(self):
        """effort: normalは無効（公式仕様に存在しない値、v2.1.120時点）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            effort: normal
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert any("effort" in w for w in result.warnings)

    def test_disallowed_tools_list(self):
        """disallowed-toolsがリスト形式で指定できることを確認（v2.1.152以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            disallowed-tools:
              - Agent
              - WebSearch
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert len(result.warnings) == 0

    def test_disallowed_tools_string(self):
        """disallowed-toolsが文字列形式で指定できることを確認（v2.1.152以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            disallowed-tools: Agent, WebSearch
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert len(result.warnings) == 0

    def test_allow_simple_tool_name_valid(self):
        """allowに単純なツール名（グロブなし）は有効（v2.1.166以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            allow:
              - Bash
              - Read
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_ask_content_pattern_valid(self):
        """askにコンテンツパターン（括弧あり）は有効（v2.1.166以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            ask:
              - Bash(rm *)
              - Bash(dd *)
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_allow_non_mcp_glob_tool_name_error(self):
        """allowのツール名位置に非MCPグロブはエラー（v2.1.166以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            allow:
              - Bash*
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("allow" in e and "グロブ" in e for e in result.errors)

    def test_allow_wildcard_all_error(self):
        """allowに'*'（全ツールワイルドカード）はエラー（v2.1.166以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            allow:
              - "*"
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("allow" in e and "グロブ" in e for e in result.errors)

    def test_ask_non_mcp_glob_tool_name_error(self):
        """askのツール名位置に非MCPグロブはエラー（v2.1.166以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            ask:
              - Read*
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("ask" in e and "グロブ" in e for e in result.errors)

    def test_allow_mcp_tool_pattern_valid(self):
        """allowにMCPツールパターン（server:tool形式）はグロブ制限対象外（v2.1.166以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            allow:
              - myserver:my_tool*
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_display_name_kebab_case_valid(self):
        """display-name（kebab-case）が有効であることを確認（v2.1.186以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            display-name: PDFを処理する
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_display_name_snake_case_valid(self):
        """display_name（snake_case）が有効であることを確認（v2.1.186以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            display_name: PDFを処理する
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_display_name_camel_case_valid(self):
        """displayName（camelCase）が有効であることを確認（v2.1.186以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            displayName: PDFを処理する
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_display_name_empty_error(self):
        """display-nameが空の場合エラー（v2.1.186以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            display-name:
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("display-name" in e for e in result.errors)

    def test_display_name_snake_case_empty_error(self):
        """display_name（snake_case）が空の場合エラー（v2.1.186以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            display_name:
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("display_name" in e for e in result.errors)

    def test_display_name_camel_case_empty_error(self):
        """displayName（camelCase）が空の場合エラー（v2.1.186以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            displayName:
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("displayName" in e for e in result.errors)

    def test_default_enabled_kebab_case_valid(self):
        """default-enabled（kebab-case）にブール値が有効であることを確認（v2.1.186以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            default-enabled: false
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_default_enabled_snake_case_valid(self):
        """default_enabled（snake_case）にブール値が有効であることを確認（v2.1.186以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            default_enabled: true
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_default_enabled_camel_case_valid(self):
        """defaultEnabled（camelCase）にブール値が有効であることを確認（v2.1.186以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            defaultEnabled: false
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_default_enabled_non_boolean_error(self):
        """default-enabledがブール値でない場合エラー（v2.1.186以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            default-enabled: maybe
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("default-enabled" in e for e in result.errors)

    def test_default_enabled_snake_case_non_boolean_error(self):
        """default_enabled（snake_case）がブール値でない場合エラー（v2.1.186以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            default_enabled: maybe
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("default_enabled" in e for e in result.errors)

    def test_default_enabled_camel_case_non_boolean_error(self):
        """defaultEnabled（camelCase）がブール値でない場合エラー（v2.1.186以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            defaultEnabled: maybe
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("defaultEnabled" in e for e in result.errors)

    def test_fallback_valid(self):
        """fallbackフィールドが有効であることを確認（v2.1.186以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            fallback: true
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_metadata_nested_parser_warning(self):
        """metadataのネスト構造は簡易パーサーの制限で非致命的な警告が出る（v2.1.186以降）

        本リポジトリのフロントマターパーサーはネストされたオブジェクトを
        サポートしないため、metadataのサブキー行ごとに警告が出る（エラーではない）。
        hooksフィールドと同じ制限。
        """
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            metadata:
              author: my-team
              version: 1.0.0
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()
        assert any("ネストされたオブジェクト" in w for w in result.warnings)

    def test_allow_mcp_double_underscore_pattern_valid(self):
        """allowにmcp__server__tool形式のMCPツールはグロブ制限対象外（v2.1.166以降）"""
        content = dedent("""
            ---
            name: test-skill
            description: テストスキルの説明
            allow:
              - mcp__myserver__tool*
            ---
            本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert not result.has_errors()

    def test_name_with_trailing_newline_rejected(self):
        """末尾に改行を含むnameは拒否される（fullmatchで照合）"""
        content = dedent("""
            ---
            name: "my-skill\\n"
            description: PDFファイルを処理する。ユーザーがPDFについて言及した時に使用。
            ---
            スキル本文
        """).strip()
        result = validate_skill(Path("SKILL.md"), content)
        assert result.has_errors()
        assert any("小文字、数字、ハイフン" in e for e in result.errors)


class TestSkillFolderNameChars:
    """スキルのフォルダ名に使用できない文字のテスト"""

    CONTENT = (
        "---\nname: my-skill\ndescription: PDFファイルを処理する。PDFの話題で使用。\n---\n本文"
    )

    def test_valid_folder_name(self):
        result = validate_skill(Path("plugins/p/skills/my-skill/SKILL.md"), self.CONTENT)
        assert not result.has_errors()

    def test_folder_name_with_bidi_char(self):
        """文字方向を変える文字を含むフォルダ名はエラー"""
        result = validate_skill(Path("plugins/p/skills/my\u202eskill/SKILL.md"), self.CONTENT)
        assert any("U+202E" in e for e in result.errors)

    def test_nested_folder_name_with_angle_bracket(self):
        """skills より下のネストしたフォルダ名も検査する"""
        result = validate_skill(Path("plugins/p/skills/bad<dir/my-skill/SKILL.md"), self.CONTENT)
        assert any("U+003C" in e for e in result.errors)

    def test_folder_name_without_skills_dir(self):
        """skills ディレクトリ外では親フォルダ名だけを検査する"""
        result = validate_skill(Path("my\u200bskill/SKILL.md"), self.CONTENT)
        assert any("U+200B" in e for e in result.errors)


class TestFrontmatterSizeLimit:
    """frontmatter 64 KB 上限のテスト"""

    def test_oversized_frontmatter_is_error(self):
        content = "---\nname: big-skill\ndescription: " + "a" * 70000 + "\n---\n本文"
        result = validate_skill(Path("SKILL.md"), content)
        assert any("64 KB" in e for e in result.errors)

    def test_normal_frontmatter_has_no_size_error(self):
        content = "---\nname: small-skill\ndescription: 説明\n---\n本文"
        result = validate_skill(Path("SKILL.md"), content)
        assert not any("64 KB" in e for e in result.errors)

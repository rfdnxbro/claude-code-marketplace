"""
agent.py のテスト
"""

from pathlib import Path
from textwrap import dedent

from scripts.validators.agent import validate_agent


class TestValidateAgent:
    """サブエージェント検証のテスト"""

    def test_valid_agent(self):
        content = dedent("""
            ---
            name: code-reviewer
            description: コードレビュー専門家。品質・セキュリティ・保守性を確認。
            model: sonnet
            ---
            システムプロンプト
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()
        assert len(result.warnings) == 0

    def test_missing_name(self):
        """nameフィールドがないfrontmatterはエージェント定義として扱われず、
        エラー・警告を一切出さないことを確認（agents.md仕様: ドキュメント用.md扱い）"""
        content = dedent("""
            ---
            description: 説明
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()
        assert len(result.warnings) == 0

    def test_no_frontmatter_at_all(self):
        """frontmatter自体がない素のMarkdown（README.md等）は
        エラー・警告を一切出さないことを確認（agents.md仕様: ドキュメント用.md扱い）"""
        content = dedent("""
            # エージェント一覧

            このディレクトリにはエージェント定義が含まれます。
        """).strip()
        result = validate_agent(Path("README.md"), content)
        assert not result.has_errors()
        assert len(result.warnings) == 0

    def test_missing_name_with_invalid_other_fields(self):
        """nameがなければ、他のフィールド（description等）が不正な値でも
        一切エラー・警告が出ないことを確認（agents.md仕様: ドキュメント用.md扱い）"""
        content = dedent("""
            ---
            description:
            model: invalid-model
            permissionMode: invalid
            memory: global
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()
        assert len(result.warnings) == 0

    def test_invalid_name_format(self):
        content = dedent("""
            ---
            name: Code_Reviewer
            description: 説明があります
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("kebab-case" in e for e in result.errors)

    def test_name_too_long(self):
        name = "a" * 257
        content = f"---\nname: {name}\ndescription: 説明があります\n---\n本文"
        result = validate_agent(Path("agent.md"), content)
        assert any("256文字以内" in e for e in result.errors)

    def test_name_max_length_ok(self):
        name = "a" * 256
        content = f"---\nname: {name}\ndescription: 説明があります\n---\n本文"
        result = validate_agent(Path("agent.md"), content)
        assert not any("256文字" in e for e in result.errors)

    def test_missing_description(self):
        content = dedent("""
            ---
            name: test-agent
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("description" in e for e in result.errors)

    def test_short_description(self):
        content = dedent("""
            ---
            name: test-agent
            description: 短い
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()
        assert any("短すぎ" in w for w in result.warnings)

    def test_invalid_model(self):
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            model: invalid-model
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert any("model" in w for w in result.warnings)

    def test_full_model_id_opus(self):
        """フルモデルID（claude-opus-4-5）が有効であることを確認（v2.1.74以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            model: claude-opus-4-5
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()
        assert not any("model" in w for w in result.warnings)

    def test_full_model_id_sonnet(self):
        """フルモデルID（claude-sonnet-4-6）が有効であることを確認（v2.1.74以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            model: claude-sonnet-4-6
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()
        assert not any("model" in w for w in result.warnings)

    def test_full_model_id_haiku(self):
        """フルモデルID（claude-haiku-4-5-20251001）が有効であることを確認（v2.1.74以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            model: claude-haiku-4-5-20251001
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()
        assert not any("model" in w for w in result.warnings)

    def test_invalid_permission_mode(self):
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            permissionMode: invalid
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("permissionMode" in e for e in result.errors)

    def test_empty_body_warning(self):
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            ---
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()
        assert any("システムプロンプト" in w for w in result.warnings)

    def test_yaml_warning_multiline(self):
        """YAMLの複数行構文で警告が出ることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: |
              複数行の説明
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert any("複数行" in w for w in result.warnings)

    def test_tools_string_format(self):
        """toolsが文字列形式で指定できることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            tools: Read, Grep, Glob
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_tools_list_format(self):
        """toolsがリスト形式で指定できることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            tools:
              - Read
              - Grep
              - Glob
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_tools_list_empty_item(self):
        """toolsリストに空アイテムがある場合エラー"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            tools:
              - Read
              -
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("tools" in e for e in result.errors)

    def test_disallowed_tools_string_format(self):
        """disallowedToolsが文字列形式で指定できることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            disallowedTools: Edit, Write
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_disallowed_tools_list_format(self):
        """disallowedToolsがリスト形式で指定できることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            disallowedTools:
              - Edit
              - Write
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_disallowed_tools_list_empty_item(self):
        """disallowedToolsリストに空アイテムがある場合エラー"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            disallowedTools:
              - Edit
              -
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("disallowedTools" in e for e in result.errors)

    def test_tools_trailing_text_after_paren_warning(self):
        """toolsで閉じ括弧の後に余分な文字列があるパターンで警告が出ることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            tools: Bash(ls) x
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()
        assert any("Bash(ls) x" in w for w in result.warnings)

    def test_disallowed_tools_trailing_text_after_paren_warning(self):
        """disallowedToolsでも閉じ括弧の後に余分な文字列があるパターンを検出することを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            disallowedTools: Bash(ls) x
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()
        assert any("Bash(ls) x" in w for w in result.warnings)

    def test_skills_string_format(self):
        """skillsが文字列形式で指定できることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            skills: skill-one, skill-two
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_skills_list_format(self):
        """skillsがリスト形式で指定できることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            skills:
              - skill-one
              - skill-two
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_skills_list_empty_item(self):
        """skillsリストに空アイテムがある場合エラー"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            skills:
              - skill-one
              -
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("skills" in e for e in result.errors)

    def test_tools_invalid_type(self):
        """toolsが文字列でもリストでもない場合エラー"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            tools: 123
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("tools" in e and "文字列またはリスト" in e for e in result.errors)

    def test_disallowed_tools_invalid_type(self):
        """disallowedToolsが文字列でもリストでもない場合エラー"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            disallowedTools: 456
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("disallowedTools" in e and "文字列またはリスト" in e for e in result.errors)

    def test_skills_invalid_type(self):
        """skillsが文字列でもリストでもない場合エラー"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            skills: 789
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("skills" in e and "文字列またはリスト" in e for e in result.errors)

    def test_task_agent_type_syntax_string_format(self):
        """Task(agent_type)構文が文字列形式で有効であることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            tools: Read, Grep, Task(code-reviewer)
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_task_agent_type_syntax_list_format(self):
        """Task(agent_type)構文がリスト形式で有効であることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            tools:
              - Read
              - Grep
              - Task(code-reviewer)
              - Task(test-runner)
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_task_agent_type_syntax_empty_parentheses(self):
        """Task()の括弧が空の場合に警告"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            tools: Read, Task()
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert any("Task()" in w for w in result.warnings)

    def test_task_agent_type_syntax_whitespace_only_parentheses(self):
        """Task( )のようにスペースのみの括弧内の場合に警告"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            tools: Read, Task(   )
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert any("Task()" in w for w in result.warnings)

    def test_memory_valid_user_scope(self):
        """memory: userが有効であることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            memory: user
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_memory_valid_project_scope(self):
        """memory: projectが有効であることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            memory: project
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_memory_valid_local_scope(self):
        """memory: localが有効であることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            memory: local
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_memory_invalid_scope(self):
        """memory: に不正な値が指定された場合エラー"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            memory: global
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("memory" in e and "不正" in e for e in result.errors)

    def test_isolation_valid_worktree(self):
        """isolation: worktreeが有効であることを確認（v2.1.50以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            isolation: worktree
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_isolation_invalid_value(self):
        """isolation: に不正な値が指定された場合エラー"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            isolation: container
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("isolation" in e and "不正" in e for e in result.errors)

    def test_background_valid_true(self):
        """background: trueが有効であることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            background: true
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_background_valid_false(self):
        """background: falseが有効であることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            background: false
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_background_invalid_string(self):
        """background: にブール値以外の文字列が指定された場合エラー"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            background: yes
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("background" in e for e in result.errors)

    def test_omit_claude_md_valid_true(self):
        """omitClaudeMd: trueが有効であることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            omitClaudeMd: true
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_omit_claude_md_valid_false(self):
        """omitClaudeMd: falseが有効であることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            omitClaudeMd: false
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_auto_compact_window_valid_bounds(self):
        """autoCompactWindow は 100000 と 1000000 の境界値を含めて有効"""
        for value in ("100000", "1000000"):
            content = f"---\nname: test-agent\ndescription: これは十分に長い説明です\nautoCompactWindow: {value}\n---\n本文"
            result = validate_agent(Path("agent.md"), content)
            assert not any("autoCompactWindow" in e for e in result.errors), value

    def test_auto_compact_window_invalid(self):
        """autoCompactWindow の範囲外・200k 表記・真偽値はエラー"""
        for value in ("99999", "1000001", "200k", "true"):
            content = f"---\nname: test-agent\ndescription: これは十分に長い説明です\nautoCompactWindow: {value}\n---\n本文"
            result = validate_agent(Path("agent.md"), content)
            assert any("autoCompactWindow" in e for e in result.errors), value

    def test_omit_claude_md_invalid_string(self):
        """omitClaudeMd: にブール値以外の文字列が指定された場合エラー"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            omitClaudeMd: yes
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("omitClaudeMd" in e for e in result.errors)

    def test_isolation_and_background_combined(self):
        """isolationとbackgroundを同時に指定できることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            isolation: worktree
            background: true
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_valid_permission_mode_dont_ask(self):
        """permissionMode: dontAskが有効であることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            permissionMode: dontAsk
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_valid_permission_mode_manual(self):
        """permissionMode: manualが有効であることを確認（defaultと並んで使用可能な値）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            permissionMode: manual
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_invalid_permission_mode_ignore(self):
        """permissionMode: ignoreは廃止されエラーになることを確認"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            permissionMode: ignore
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("permissionMode" in e for e in result.errors)

    def test_effort_valid_low(self):
        """effort: lowが有効であることを確認（v2.1.78以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            effort: low
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_effort_valid_medium(self):
        """effort: mediumが有効であることを確認（v2.1.78以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            effort: medium
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_effort_valid_high(self):
        """effort: highが有効であることを確認（v2.1.78以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            effort: high
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_effort_valid_max(self):
        """effort: maxが有効であることを確認（Opus 4.6のみ、v2.1.78以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            effort: max
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_effort_valid_xhigh(self):
        """effort: xhighが有効であることを確認（Opus 4.7のみ、v2.1.111以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            effort: xhigh
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_effort_invalid_value(self):
        """effort: に不正な値が指定された場合エラー（v2.1.78以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            effort: ultra
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("effort" in e and "不正" in e for e in result.errors)

    def test_initial_prompt_valid_string(self):
        """initialPrompt: 文字列が有効であることを確認（v2.1.83以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            initialPrompt: 現在のコードベースを分析して改善点を提案してください
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_initial_prompt_invalid_non_string(self):
        """initialPrompt: に文字列以外の値が指定された場合エラー（v2.1.83以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            initialPrompt: 123
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("initialPrompt" in e for e in result.errors)

    def test_allow_simple_tool_name_valid(self):
        """allowに単純なツール名（グロブなし）は有効（v2.1.166以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            allow:
              - Bash
              - Read
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_allow_non_mcp_glob_tool_name_error(self):
        """allowのツール名位置に非MCPグロブはエラー（v2.1.166以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            allow:
              - Bash*
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert result.has_errors()
        assert any("allow" in e and "グロブ" in e for e in result.errors)

    def test_experimental_cache_ttl_nested_parser_warning(self):
        """experimental.cacheTtlのネスト構造は簡易パーサーの制限で非致命的な警告が出る（v2.1.248以降）

        本リポジトリのフロントマターパーサーはネストされたオブジェクトを
        サポートしないため、experimentalのサブキー行ごとに警告が出る（エラーではない）。
        hooks/metadataフィールドと同じ制限。
        """
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            experimental:
              cacheTtl: 1h
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()
        assert any("ネストされたオブジェクト" in w for w in result.warnings)

    def test_ask_content_pattern_valid(self):
        """askにコンテンツパターン（括弧あり）は有効（v2.1.166以降）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            ask:
              - Bash(rm *)
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert not result.has_errors()

    def test_full_model_id_with_trailing_newline_warns(self):
        """末尾に改行を含むフルモデルIDは警告される（fullmatchで照合）"""
        content = dedent("""
            ---
            name: test-agent
            description: これは十分に長い説明です
            model: "claude-opus-4-5\\n"
            ---
            本文
        """).strip()
        result = validate_agent(Path("agent.md"), content)
        assert any("model" in w for w in result.warnings)


class TestFrontmatterSizeLimit:
    """frontmatter 64 KB 上限のテスト"""

    def test_oversized_frontmatter_is_error(self):
        content = "---\nname: big-agent\ndescription: " + "a" * 70000 + "\n---\n本文"
        result = validate_agent(Path("big-agent.md"), content)
        assert any("64 KB" in e for e in result.errors)

    def test_normal_frontmatter_has_no_size_error(self):
        content = "---\nname: small-agent\ndescription: 説明\n---\n本文"
        result = validate_agent(Path("small-agent.md"), content)
        assert not any("64 KB" in e for e in result.errors)

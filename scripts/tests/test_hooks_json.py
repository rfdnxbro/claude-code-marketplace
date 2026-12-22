"""
hooks_json.py のテスト
"""

import json
from pathlib import Path

from scripts.validators.hooks_json import validate_hooks_json


class TestValidateHooksJson:
    """hooks.json検証のテスト"""

    def test_valid_hooks(self):
        content = json.dumps(
            {
                "hooks": {
                    "PostToolUse": [
                        {
                            "matcher": "Edit|Write",
                            "hooks": [{"type": "command", "command": "echo test"}],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_invalid_json(self):
        content = "{ invalid json }"
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("JSON" in e for e in result.errors)

    def test_empty_hooks(self):
        content = json.dumps({"hooks": {}})
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert any("空" in w for w in result.warnings)

    def test_invalid_event_name(self):
        content = json.dumps({"hooks": {"InvalidEvent": [{"matcher": "*", "hooks": []}]}})
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("無効なイベント名" in e for e in result.errors)

    def test_all_valid_events(self):
        """すべての有効なイベント名をテスト"""
        valid_events = [
            "PreToolUse",
            "PostToolUse",
            "PostToolUseFailure",
            "PermissionRequest",
            "UserPromptSubmit",
            "Notification",
            "Stop",
            "SubagentStart",
            "SubagentStop",
            "PreCompact",
            "PostCompact",
            "SessionStart",
            "SessionEnd",
            "Setup",
            "TeammateIdle",
            "TaskCompleted",
            "TaskCreated",
            "ConfigChange",
            "CwdChanged",
            "FileChanged",
            "DirectoryAdded",
            "WorktreeCreate",
            "WorktreeRemove",
            "InstructionsLoaded",
            "Elicitation",
            "ElicitationResult",
            "StopFailure",
            "PermissionDenied",
            "MessageDisplay",
            "PreModelSwitch",
            "PostModelSwitch",
        ]
        for event in valid_events:
            content = json.dumps(
                {"hooks": {event: [{"hooks": [{"type": "command", "command": "test"}]}]}}
            )
            result = validate_hooks_json(Path("hooks.json"), content)
            assert not result.has_errors(), f"Event {event} should be valid"

    def test_permission_denied_event(self):
        """PermissionDeniedイベント（v2.1.88以降）が有効であることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PermissionDenied": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/handle-denied.sh',
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_invalid_hook_type(self):
        content = json.dumps(
            {"hooks": {"PostToolUse": [{"matcher": "*", "hooks": [{"type": "invalid"}]}]}}
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("type" in e for e in result.errors)

    def test_missing_command_field(self):
        content = json.dumps(
            {"hooks": {"PostToolUse": [{"matcher": "*", "hooks": [{"type": "command"}]}]}}
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("command" in e for e in result.errors)

    def test_missing_prompt_field(self):
        content = json.dumps(
            {"hooks": {"PostToolUse": [{"matcher": "*", "hooks": [{"type": "prompt"}]}]}}
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("prompt" in e for e in result.errors)

    def test_valid_agent_type(self):
        """agentタイプのフックが有効であることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PostToolUse": [
                        {
                            "matcher": "*",
                            "hooks": [
                                {
                                    "type": "agent",
                                    "agent": "code-reviewer",
                                    "prompt": "コードレビューを実施してください: $ARGUMENTS",
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def _model_hook_result(self, hook):
        content = json.dumps({"hooks": {"Stop": [{"hooks": [hook]}]}})
        return validate_hooks_json(Path("hooks.json"), content)

    def test_agent_and_prompt_model_string(self):
        """agent/promptタイプのmodelに文字列（エイリアス）を指定できる"""
        for hook in (
            {"type": "agent", "agent": "reviewer", "prompt": "確認", "model": "haiku"},
            {"type": "prompt", "prompt": "確認", "model": "haiku"},
        ):
            assert not self._model_hook_result(hook).has_errors()

    def test_agent_and_prompt_model_invalid(self):
        """agent/promptタイプのmodelが文字列でない・空の場合はエラー"""
        for model in (123, True, ""):
            for hook in (
                {"type": "agent", "agent": "reviewer", "prompt": "確認", "model": model},
                {"type": "prompt", "prompt": "確認", "model": model},
            ):
                result = self._model_hook_result(hook)
                assert any("model" in e for e in result.errors), hook

    def test_missing_agent_field(self):
        """agentタイプでagentフィールドが無い場合のテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PostToolUse": [
                        {
                            "matcher": "*",
                            "hooks": [{"type": "agent", "prompt": "テスト"}],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("agent" in e for e in result.errors)

    def test_missing_agent_prompt_field(self):
        """agentタイプでpromptフィールドが無い場合のテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PostToolUse": [
                        {
                            "matcher": "*",
                            "hooks": [{"type": "agent", "agent": "code-reviewer"}],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("agentタイプにprompt" in e for e in result.errors)

    def test_missing_agent_both_fields(self):
        """agentタイプでagentとprompt両方が無い場合のテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PostToolUse": [
                        {
                            "matcher": "*",
                            "hooks": [{"type": "agent"}],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("agentタイプにagent" in e for e in result.errors)
        assert any("agentタイプにprompt" in e for e in result.errors)

    def test_missing_matcher_warning(self):
        content = json.dumps(
            {"hooks": {"PostToolUse": [{"hooks": [{"type": "command", "command": "test"}]}]}}
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert any("matcher" in w for w in result.warnings)

    def test_valid_setup_hook(self):
        """Setupフックが有効であることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "Setup": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/setup.sh',
                                    "timeout": 60,
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_once_boolean_true(self):
        """once: trueが有効であることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PostToolUse": [
                        {
                            "matcher": "Edit",
                            "hooks": [{"type": "command", "command": "echo test", "once": True}],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_once_boolean_false(self):
        """once: falseが有効であることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PostToolUse": [
                        {
                            "matcher": "Edit",
                            "hooks": [{"type": "command", "command": "echo test", "once": False}],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_valid_config_change_hook(self):
        """ConfigChangeフックが有効であることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "ConfigChange": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/audit-config.sh',
                                    "timeout": 30,
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_once_invalid_type(self):
        """onceがブール値でない場合エラー"""
        content = json.dumps(
            {
                "hooks": {
                    "PostToolUse": [
                        {
                            "matcher": "Edit",
                            "hooks": [{"type": "command", "command": "echo test", "once": "true"}],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("once" in e for e in result.errors)

    def test_valid_directory_added_hook(self):
        """DirectoryAddedフックが有効であることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "DirectoryAdded": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/on-directory-added.sh',
                                    "timeout": 10,
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_valid_worktree_create_hook(self):
        """WorktreeCreateフックが有効であることをテスト（v2.1.50以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "WorktreeCreate": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/worktree-setup.sh',
                                    "timeout": 60,
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_valid_worktree_remove_hook(self):
        """WorktreeRemoveフックが有効であることをテスト（v2.1.50以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "WorktreeRemove": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/worktree-cleanup.sh',
                                    "timeout": 30,
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_valid_post_tool_use_failure_hook(self):
        """PostToolUseFailureフックが有効であることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PostToolUseFailure": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": "echo tool failed",
                                    "timeout": 10,
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_valid_subagent_start_hook(self):
        """SubagentStartフックが有効であることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "SubagentStart": [
                        {
                            "matcher": "code-reviewer",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": "echo subagent starting",
                                    "timeout": 10,
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_config_change_missing_matcher_warning(self):
        """ConfigChangeでmatcher未設定時に警告が出ることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "ConfigChange": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": "echo config changed",
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert any("matcher" in w for w in result.warnings)

    def test_valid_http_type(self):
        """httpタイプのフックが有効であることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {
                                    "type": "http",
                                    "url": "https://api.example.com/webhook",
                                    "timeout": 30,
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_missing_url_field(self):
        """httpタイプでurlフィールドが無い場合のテスト"""
        content = json.dumps(
            {"hooks": {"PreToolUse": [{"matcher": "Bash", "hooks": [{"type": "http"}]}]}}
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("url" in e for e in result.errors)

    def test_valid_instructions_loaded_hook(self):
        """InstructionsLoadedフックが有効であることをテスト（v2.1.64以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "InstructionsLoaded": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/on-instructions.sh',
                                    "timeout": 10,
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_subagent_stop_missing_matcher_warning(self):
        """SubagentStopでmatcher未設定時に警告が出ることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "SubagentStop": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": "echo subagent stopped",
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert any("matcher" in w for w in result.warnings)

    def test_valid_post_compact_hook(self):
        """PostCompactフックが有効であることをテスト（v2.1.76以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "PostCompact": [
                        {
                            "matcher": "auto",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/post-compact.sh',
                                    "timeout": 10,
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert not result.warnings

    def test_post_compact_without_matcher_warns(self):
        """PostCompactフックでmatcher未設定時に警告が出ることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PostCompact": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/post-compact.sh',
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert any("PostCompact" in w for w in result.warnings)

    def test_post_compact_rejects_prompt_type(self):
        """PostCompactフックでpromptタイプがエラーになることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PostCompact": [
                        {
                            "matcher": "auto",
                            "hooks": [
                                {
                                    "type": "prompt",
                                    "prompt": "テスト",
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("PostCompact" in e and "command" in e for e in result.errors)

    def test_post_compact_rejects_agent_type(self):
        """PostCompactフックでagentタイプがエラーになることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PostCompact": [
                        {
                            "matcher": "manual",
                            "hooks": [
                                {
                                    "type": "agent",
                                    "agent": "test-agent",
                                    "prompt": "テスト",
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("PostCompact" in e and "command" in e for e in result.errors)

    def test_post_compact_rejects_http_type(self):
        """PostCompactフックでhttpタイプがエラーになることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PostCompact": [
                        {
                            "matcher": "auto",
                            "hooks": [
                                {
                                    "type": "http",
                                    "url": "https://example.com/hook",
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("PostCompact" in e and "command" in e for e in result.errors)

    def test_valid_elicitation_hook(self):
        """Elicitationフックが有効であることをテスト（v2.1.76以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "Elicitation": [
                        {
                            "matcher": "my-auth-server",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/elicitation.sh',
                                    "timeout": 30,
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert not result.warnings

    def test_elicitation_without_matcher_warns(self):
        """Elicitationフックでmatcher未設定時に警告が出ることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "Elicitation": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/elicitation.sh',
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert any("Elicitation" in w for w in result.warnings)

    def test_valid_elicitation_result_hook(self):
        """ElicitationResultフックが有効であることをテスト（v2.1.76以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "ElicitationResult": [
                        {
                            "matcher": "my-auth-server",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/elicit-result.sh',
                                    "timeout": 30,
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert not result.warnings

    def test_elicitation_result_without_matcher_warns(self):
        """ElicitationResultフックでmatcher未設定時に警告が出ることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "ElicitationResult": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/elicit-result.sh',
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert any("ElicitationResult" in w for w in result.warnings)

    def test_valid_cwd_changed_hook(self):
        """CwdChangedフックが有効であることをテスト（v2.1.83以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "CwdChanged": [
                        {
                            "matcher": "/path/to/project",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/on-cwd-change.sh',
                                    "timeout": 10,
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert not result.warnings

    def test_cwd_changed_without_matcher_warns(self):
        """CwdChangedフックでmatcher未設定時に警告が出ることをテスト（v2.1.83以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "CwdChanged": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/on-cwd-change.sh',
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert any("CwdChanged" in w for w in result.warnings)

    def test_valid_file_changed_hook(self):
        """FileChangedフックが有効であることをテスト（v2.1.83以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "FileChanged": [
                        {
                            "matcher": ".envrc",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/on-file-change.sh',
                                    "timeout": 10,
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert not result.warnings

    def test_file_changed_without_matcher_warns(self):
        """FileChangedフックでmatcher未設定時に警告が出ることをテスト（v2.1.83以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "FileChanged": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/on-file-change.sh',
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert any("FileChanged" in w for w in result.warnings)

    def test_valid_if_field(self):
        """`if`フィールドが文字列の場合は有効（v2.1.85以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "if": "Bash(git *)",
                            "hooks": [{"type": "command", "command": "echo test"}],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_if_field_invalid_type(self):
        """`if`フィールドが文字列でない場合はエラー（v2.1.85以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "if": 123,
                            "hooks": [{"type": "command", "command": "echo test"}],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("if" in e for e in result.errors)

    def test_permission_denied_no_matcher_warning(self):
        """PermissionDeniedフックはmatcher対応なので未設定時は警告が出る（v2.1.88以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "PermissionDenied": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": "echo permission denied",
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert any("matcher" in w for w in result.warnings)

    def test_valid_mcp_tool_type(self):
        """mcp_toolタイプのフックが有効であることをテスト（v2.1.118以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {
                                    "type": "mcp_tool",
                                    "server": "my-mcp-server",
                                    "tool": "tool-name",
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_mcp_tool_missing_server(self):
        """mcp_toolタイプでserverフィールドが無い場合のテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "hooks": [{"type": "mcp_tool", "tool": "tool-name"}],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("mcp_toolタイプにserver" in e for e in result.errors)

    def test_mcp_tool_missing_tool(self):
        """mcp_toolタイプでtoolフィールドが無い場合のテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "hooks": [{"type": "mcp_tool", "server": "my-mcp-server"}],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("mcp_toolタイプにtool" in e for e in result.errors)

    def test_mcp_tool_missing_both_fields(self):
        """mcp_toolタイプでserverとtool両方が無い場合のテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "hooks": [{"type": "mcp_tool"}],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("mcp_toolタイプにserver" in e for e in result.errors)
        assert any("mcp_toolタイプにtool" in e for e in result.errors)

    def test_valid_command_args(self):
        """commandタイプにargs（文字列配列）が有効であることをテスト（v2.1.139以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": "${CLAUDE_PLUGIN_ROOT}/scripts/check.sh",
                                    "args": ["--config", "${CLAUDE_PLUGIN_ROOT}/config.json"],
                                    "timeout": 30,
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_command_args_invalid_type(self):
        """commandタイプのargsが文字列配列でない場合エラー（v2.1.139以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": "echo test",
                                    "args": "not-a-list",
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("args" in e for e in result.errors)

    def test_command_args_non_string_elements(self):
        """commandタイプのargsに文字列以外が含まれる場合エラー（v2.1.139以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": "echo test",
                                    "args": ["--flag", 123],
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("args" in e for e in result.errors)

    def test_valid_continue_on_block(self):
        """continueOnBlock: trueが有効であることをテスト（v2.1.139以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "PostToolUse": [
                        {
                            "matcher": "Bash",
                            "continueOnBlock": True,
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/audit.sh',
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_valid_continue_on_block_false(self):
        """continueOnBlock: falseが有効であることをテスト（v2.1.139以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "PostToolUse": [
                        {
                            "matcher": "Bash",
                            "continueOnBlock": False,
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": "echo test",
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_continue_on_block_invalid_type(self):
        """continueOnBlockがブール値でない場合エラー（v2.1.139以降）"""
        content = json.dumps(
            {
                "hooks": {
                    "PostToolUse": [
                        {
                            "matcher": "Bash",
                            "continueOnBlock": "true",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": "echo test",
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("continueOnBlock" in e for e in result.errors)

    def test_on_failure_valid_values(self):
        """onFailureが"continue"/"block"で有効であることをテスト"""
        for value in ("continue", "block"):
            content = json.dumps(
                {
                    "hooks": {
                        "PreToolUse": [
                            {
                                "matcher": "Bash",
                                "hooks": [
                                    {
                                        "type": "mcp_tool",
                                        "server": "s",
                                        "tool": "t",
                                        "onFailure": value,
                                    }
                                ],
                            }
                        ]
                    }
                }
            )
            result = validate_hooks_json(Path("hooks.json"), content)
            assert not result.has_errors()

    def test_on_failure_invalid_value(self):
        """onFailureが不正な値の場合エラーになることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {"type": "command", "command": "echo test", "onFailure": "retry"}
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("onFailure" in e for e in result.errors)

    def test_session_start_rejects_prompt_type(self):
        """SessionStartフックでpromptタイプがエラーになることをテスト（v2.1.142）"""
        content = json.dumps(
            {
                "hooks": {
                    "SessionStart": [
                        {
                            "hooks": [
                                {
                                    "type": "prompt",
                                    "prompt": "セッション開始を評価",
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("SessionStart" in e and "command" in e for e in result.errors)

    def test_session_start_rejects_agent_type(self):
        """SessionStartフックでagentタイプがエラーになることをテスト（v2.1.142）"""
        content = json.dumps(
            {
                "hooks": {
                    "SessionStart": [
                        {
                            "hooks": [
                                {
                                    "type": "agent",
                                    "agent": "my-agent",
                                    "prompt": "セッション開始処理",
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("SessionStart" in e and "command" in e for e in result.errors)

    def test_setup_rejects_prompt_type(self):
        """Setupフックでpromptタイプがエラーになることをテスト（v2.1.142）"""
        content = json.dumps(
            {
                "hooks": {
                    "Setup": [
                        {
                            "hooks": [
                                {
                                    "type": "prompt",
                                    "prompt": "セットアップを評価",
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("Setup" in e and "command" in e for e in result.errors)

    def test_setup_rejects_agent_type(self):
        """Setupフックでagentタイプがエラーになることをテスト（v2.1.142）"""
        content = json.dumps(
            {
                "hooks": {
                    "Setup": [
                        {
                            "hooks": [
                                {
                                    "type": "agent",
                                    "agent": "setup-agent",
                                    "prompt": "セットアップ処理",
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("Setup" in e and "command" in e for e in result.errors)

    def test_subagent_start_rejects_prompt_type(self):
        """SubagentStartフックでpromptタイプがエラーになることをテスト（v2.1.142）"""
        content = json.dumps(
            {
                "hooks": {
                    "SubagentStart": [
                        {
                            "matcher": "code-reviewer",
                            "hooks": [
                                {
                                    "type": "prompt",
                                    "prompt": "サブエージェント起動を評価",
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("SubagentStart" in e and "command" in e for e in result.errors)

    def test_subagent_start_rejects_agent_type(self):
        """SubagentStartフックでagentタイプがエラーになることをテスト（v2.1.142）"""
        content = json.dumps(
            {
                "hooks": {
                    "SubagentStart": [
                        {
                            "matcher": "code-reviewer",
                            "hooks": [
                                {
                                    "type": "agent",
                                    "agent": "meta-agent",
                                    "prompt": "サブエージェント起動処理",
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("SubagentStart" in e and "command" in e for e in result.errors)

    def test_session_start_allows_command_type(self):
        """SessionStartフックでcommandタイプは有効であることをテスト（v2.1.142）"""
        content = json.dumps(
            {
                "hooks": {
                    "SessionStart": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/session-init.sh',
                                    "timeout": 30,
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_setup_allows_command_type(self):
        """Setupフックでcommandタイプは有効であることをテスト（v2.1.142）"""
        content = json.dumps(
            {
                "hooks": {
                    "Setup": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/setup.sh',
                                    "timeout": 60,
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_subagent_start_allows_command_type(self):
        """SubagentStartフックでcommandタイプは有効であることをテスト（v2.1.142）"""
        content = json.dumps(
            {
                "hooks": {
                    "SubagentStart": [
                        {
                            "matcher": "code-reviewer",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/on-subagent-start.sh',
                                    "timeout": 10,
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_message_display_event(self):
        """MessageDisplayイベント（v2.1.152以降）が有効であることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "MessageDisplay": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/filter-message.sh',
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_pre_model_switch_event(self):
        """PreModelSwitchイベントが有効であることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PreModelSwitch": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/on-model-switch.sh',
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_post_model_switch_event(self):
        """PostModelSwitchイベントが有効であることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PostModelSwitch": [
                        {
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/after-model-switch.sh',
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    # --- 構造不正なJSONに対する型ガードのテスト ---

    def test_hooks_not_dict(self):
        """hooks自体がオブジェクトでない場合（配列）、クラッシュせずエラーになることをテスト"""
        content = json.dumps({"hooks": ["invalid"]})
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("hooksはオブジェクトが必要です" in e for e in result.errors)

    def test_hooks_not_dict_string(self):
        """hooks自体がオブジェクトでない場合（文字列）、クラッシュせずエラーになることをテスト"""
        content = json.dumps({"hooks": "invalid"})
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("hooksはオブジェクトが必要です" in e for e in result.errors)

    def test_event_hooks_not_list(self):
        """イベントのフック設定が配列でない場合、クラッシュせずエラーになることをテスト"""
        content = json.dumps({"hooks": {"PreToolUse": "invalid"}})
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("配列が必要です" in e for e in result.errors)

    def test_hook_config_not_dict(self):
        """hook_configがオブジェクトでない場合、クラッシュせずエラーになることをテスト"""
        content = json.dumps({"hooks": {"PreToolUse": ["invalid"]}})
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("オブジェクトが必要です" in e for e in result.errors)

    def test_inner_hooks_not_list(self):
        """hooks配列（inner_hooks）が配列でない場合、クラッシュせずエラーになることをテスト"""
        content = json.dumps({"hooks": {"PreToolUse": [{"matcher": "*", "hooks": "invalid"}]}})
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("hooksは配列が必要です" in e for e in result.errors)

    def test_inner_hook_not_dict(self):
        """hooks配列の要素がオブジェクトでない場合、クラッシュせずエラーになることをテスト"""
        content = json.dumps({"hooks": {"PreToolUse": [{"matcher": "*", "hooks": ["invalid"]}]}})
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("hooks要素はオブジェクトが必要です" in e for e in result.errors)

    # --- SessionStart/Setup/SubagentStartのhttpタイプ制約のテスト ---

    def test_session_start_rejects_http_type(self):
        """SessionStartフックでhttpタイプがエラーになることをテスト（hooks.mdの対応表に準拠）"""
        content = json.dumps(
            {
                "hooks": {
                    "SessionStart": [
                        {
                            "hooks": [
                                {
                                    "type": "http",
                                    "url": "https://example.com/session-start",
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("SessionStart" in e and "command" in e for e in result.errors)

    def test_setup_rejects_http_type(self):
        """Setupフックでhttpタイプがエラーになることをテスト（hooks.mdの対応表に準拠）"""
        content = json.dumps(
            {
                "hooks": {
                    "Setup": [
                        {
                            "hooks": [
                                {
                                    "type": "http",
                                    "url": "https://example.com/setup",
                                }
                            ]
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("Setup" in e and "command" in e for e in result.errors)

    def test_subagent_start_allows_http_type(self):
        """SubagentStartフックでhttpタイプは引き続き有効であることをテスト（回帰テスト）"""
        content = json.dumps(
            {
                "hooks": {
                    "SubagentStart": [
                        {
                            "matcher": "code-reviewer",
                            "hooks": [
                                {
                                    "type": "http",
                                    "url": "https://example.com/subagent-start",
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    # --- PermissionRequestのagentタイプ制約のテスト ---

    def test_permission_request_rejects_agent_type(self):
        """PermissionRequestフックでagentタイプがエラーになることをテスト（v2.1.280）"""
        content = json.dumps(
            {
                "hooks": {
                    "PermissionRequest": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {
                                    "type": "agent",
                                    "agent": "permission-checker",
                                    "prompt": "この操作を許可すべきか判断してください",
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("PermissionRequest" in e and "command" in e for e in result.errors)

    def test_permission_request_allows_command_type(self):
        """PermissionRequestフックでcommandタイプは有効であることをテスト（v2.1.280）"""
        content = json.dumps(
            {
                "hooks": {
                    "PermissionRequest": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {
                                    "type": "command",
                                    "command": '"${CLAUDE_PLUGIN_ROOT}"/scripts/check-permission.sh',
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_permission_request_allows_http_type(self):
        """PermissionRequestフックでhttpタイプは有効であることをテスト（v2.1.280）"""
        content = json.dumps(
            {
                "hooks": {
                    "PermissionRequest": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {
                                    "type": "http",
                                    "url": "https://example.com/permission-check",
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    # --- httpタイプのallowedEnvVars検証のテスト ---

    def test_http_headers_without_placeholder_valid(self):
        """headersに環境変数プレースホルダーが無ければallowedEnvVars未指定でも有効（回帰テスト）"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {
                                    "type": "http",
                                    "url": "https://api.example.com/webhook",
                                    "headers": {"Content-Type": "application/json"},
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_http_headers_unauthorized_env_var(self):
        """headersの環境変数プレースホルダーがallowedEnvVarsに無い場合エラーになることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {
                                    "type": "http",
                                    "url": "https://api.example.com/webhook",
                                    "headers": {"Authorization": "Bearer ${API_TOKEN}"},
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("API_TOKEN" in e and "allowedEnvVars" in e for e in result.errors)

    def test_http_headers_multiple_unauthorized_env_vars(self):
        """headersに複数の未許可環境変数がある場合、両方がエラーメッセージに含まれることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {
                                    "type": "http",
                                    "url": "https://api.example.com/webhook",
                                    "headers": {
                                        "X-Auth-Token": "${MY_SECRET_TOKEN}",
                                        "X-Team-ID": "${TEAM_ID}",
                                    },
                                    "allowedEnvVars": ["MY_SECRET_TOKEN"],
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("TEAM_ID" in e and "allowedEnvVars" in e for e in result.errors)
        assert not any("MY_SECRET_TOKEN" in e for e in result.errors)

    def test_http_headers_allowed_env_var_valid(self):
        """headersの環境変数プレースホルダーがallowedEnvVarsに含まれていれば有効であることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {
                                    "type": "http",
                                    "url": "https://api.example.com/webhook",
                                    "headers": {"Authorization": "Bearer ${API_TOKEN}"},
                                    "allowedEnvVars": ["API_TOKEN"],
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_http_allowed_env_vars_invalid_type(self):
        """allowedEnvVarsが配列でない場合エラーになることをテスト"""
        content = json.dumps(
            {
                "hooks": {
                    "PreToolUse": [
                        {
                            "matcher": "Bash",
                            "hooks": [
                                {
                                    "type": "http",
                                    "url": "https://api.example.com/webhook",
                                    "headers": {"Authorization": "Bearer ${API_TOKEN}"},
                                    "allowedEnvVars": "API_TOKEN",
                                }
                            ],
                        }
                    ]
                }
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert result.has_errors()
        assert any("allowedEnvVarsは配列が必要です" in e for e in result.errors)
        # allowedEnvVarsの型エラーが出た場合、後続の未許可変数チェックは
        # 行わずエラー1件に留めることを確認（同一設定ミスの二重報告防止）
        assert len(result.errors) == 1


class TestUnquotedPluginVariables:
    """シェル形式のフックでクォートされていないプラグイン変数の警告テスト"""

    def _result(self, hook):
        content = json.dumps({"hooks": {"Stop": [{"hooks": [hook]}]}})
        return validate_hooks_json(Path("hooks.json"), content)

    def _warned(self, result, name):
        return any(name in w and "クォート" in w for w in result.warnings)

    def test_unquoted_plugin_root_warns(self):
        result = self._result({"type": "command", "command": "${CLAUDE_PLUGIN_ROOT}/a.sh"})
        assert not result.has_errors()
        assert self._warned(result, "CLAUDE_PLUGIN_ROOT")

    def test_quoted_variables_no_warning(self):
        for command in (
            '"${CLAUDE_PLUGIN_ROOT}"/a.sh',
            'bash "${CLAUDE_PLUGIN_DATA}/run.sh"',
            '"$CLAUDE_PROJECT_DIR"/x',
            "echo \\$CLAUDE_PLUGIN_ROOT $CLAUDE_PLUGIN_ROOTX",
        ):
            result = self._result({"type": "command", "command": command})
            assert not any("クォート" in w for w in result.warnings), command

    def test_unquoted_data_and_project_dir_warn_once_each(self):
        command = 'bash "${CLAUDE_PLUGIN_ROOT}/a.sh" ${CLAUDE_PLUGIN_DATA} ${CLAUDE_PLUGIN_DATA}'
        command += ' \\"${CLAUDE_PROJECT_DIR}'
        result = self._result({"type": "command", "command": command})
        assert self._warned(result, "CLAUDE_PLUGIN_DATA")
        assert self._warned(result, "CLAUDE_PROJECT_DIR")
        assert not self._warned(result, "CLAUDE_PLUGIN_ROOT")
        assert sum("CLAUDE_PLUGIN_DATA" in w for w in result.warnings) == 1

    def test_exec_form_and_powershell_excluded(self):
        for hook in (
            {"type": "command", "command": "${CLAUDE_PLUGIN_ROOT}/a.sh", "args": ["x"]},
            {"type": "command", "command": "${CLAUDE_PLUGIN_ROOT}/a.ps1", "shell": "powershell"},
        ):
            assert not any("クォート" in w for w in self._result(hook).warnings), hook

    def test_unbraced_variable_warns(self):
        """波括弧なしの $CLAUDE_PLUGIN_ROOT もクォートされていなければ警告"""
        result = self._result({"type": "command", "command": "$CLAUDE_PLUGIN_ROOT/a.sh"})
        assert self._warned(result, "CLAUDE_PLUGIN_ROOT")

    def test_single_quoted_variable_warns_not_expanded(self):
        """シングルクォート内はシェルが展開しないため警告（同じ変数は1回だけ）"""
        command = "cat '${CLAUDE_PLUGIN_ROOT}/x' '${CLAUDE_PLUGIN_ROOT}/y'"
        result = self._result({"type": "command", "command": command})
        warnings = [w for w in result.warnings if "展開されません" in w]
        assert len(warnings) == 1
        assert "CLAUDE_PLUGIN_ROOT" in warnings[0]

    def test_other_placeholder_not_warned(self):
        result = self._result({"type": "command", "command": "${HOME}/a.sh"})
        assert not any("クォート" in w for w in result.warnings)


class TestHooksModules:
    """Mod の modules（hooks モジュール指定）のテスト"""

    def test_modules_only_no_warning(self):
        """modulesだけのhooks.jsonは、hooksが空でも警告しない"""
        content = json.dumps({"description": "mod", "modules": ["./register.js"]})
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()
        assert not result.warnings

    def test_modules_with_settings_hooks(self):
        """modulesとsettings hook（hooks）を併記できる"""
        content = json.dumps(
            {
                "modules": ["./register.ts"],
                "hooks": {
                    "Stop": [{"hooks": [{"type": "command", "command": "echo done"}]}],
                },
            }
        )
        result = validate_hooks_json(Path("hooks.json"), content)
        assert not result.has_errors()

    def test_modules_not_list(self):
        """modulesが配列でない場合はエラー"""
        content = json.dumps({"modules": "./register.js"})
        result = validate_hooks_json(Path("hooks.json"), content)
        assert any("modulesは配列が必要" in e for e in result.errors)

    def test_modules_multiple_paths_warns(self):
        """modulesに複数パスを指定すると警告"""
        content = json.dumps({"modules": ["./a.js", "./b.js"]})
        result = validate_hooks_json(Path("hooks.json"), content)
        assert any("1つだけ" in w for w in result.warnings)

    def test_modules_empty_list_warns(self):
        """modulesが空配列の場合も警告"""
        content = json.dumps({"modules": []})
        result = validate_hooks_json(Path("hooks.json"), content)
        assert any("1つだけ" in w for w in result.warnings)

    def test_modules_element_not_string(self):
        """modulesの要素が文字列でない場合はエラー"""
        content = json.dumps({"modules": [123]})
        result = validate_hooks_json(Path("hooks.json"), content)
        assert any("空でない文字列" in e for e in result.errors)

    def test_modules_invalid_extension(self):
        """hooksモジュールの拡張子がJS/TS以外ならエラー"""
        content = json.dumps({"modules": ["./register.py"]})
        result = validate_hooks_json(Path("hooks.json"), content)
        assert any("拡張子が不正" in e and "register.py" in e for e in result.errors)

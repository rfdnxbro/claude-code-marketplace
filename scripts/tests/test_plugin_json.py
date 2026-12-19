"""
plugin_json.py のテスト
"""

import json
from pathlib import Path

import pytest

from scripts.validators.plugin_json import validate_plugin_json


class TestValidatePluginJson:
    """plugin.json検証のテスト"""

    def test_valid_plugin(self):
        content = json.dumps(
            {
                "name": "my-plugin",
                "version": "1.0.0",
                "description": "テストプラグイン",
                "commands": "./commands/",
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_minimal_valid(self):
        """最小限の有効な設定"""
        content = json.dumps({"name": "my-plugin"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_invalid_json(self):
        content = "{ invalid json }"
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("JSON" in e for e in result.errors)

    def test_missing_name(self):
        content = json.dumps({"version": "1.0.0"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("name" in e for e in result.errors)

    def test_invalid_name_uppercase(self):
        content = json.dumps({"name": "MyPlugin"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("kebab-case" in e for e in result.errors)

    def test_invalid_name_underscore(self):
        content = json.dumps({"name": "my_plugin"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("kebab-case" in e for e in result.errors)

    def test_invalid_name_space(self):
        content = json.dumps({"name": "My Plugin"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("スペース" in e for e in result.errors)

    @pytest.mark.parametrize(
        "name",
        [
            "claude",
            "anthropic",
            "anthropics",
            "claude-code",
            "claude-mods",
            "claude-code-workflow",
            "anthropic-tools",
            "anthropics-tools",
            "cc-plugin-foo",
            "official-claude",
            "claude-official",
            "my-anthropic-official-kit",
        ],
    )
    def test_reserved_plugin_name(self, name):
        """Anthropic のプラグインと紛らわしい名前はエラー"""
        content = json.dumps({"name": name})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("予約済み" in e for e in result.errors)

    @pytest.mark.parametrize(
        "name",
        ["workflow-kit", "my-claude-helper", "official-tools", "claudette", "usage-gauge"],
    )
    def test_non_reserved_plugin_name(self, name):
        """途中に claude を含む名前や、claude と隣り合わない official は使える"""
        content = json.dumps({"name": name})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("予約済み" in e for e in result.errors)

    def test_invalid_version_format(self):
        content = json.dumps({"name": "my-plugin", "version": "v1"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("セマンティックバージョニング" in w for w in result.warnings)

    def test_valid_version_formats(self):
        """有効なバージョン形式"""
        for version in ["1.0.0", "0.1.0", "2.3.4", "1.0.0-alpha", "1.0.0-beta.1"]:
            content = json.dumps({"name": "my-plugin", "version": version})
            result = validate_plugin_json(Path("plugin.json"), content)
            assert not any("セマンティックバージョニング" in w for w in result.warnings), (
                f"Version {version} should be valid"
            )

    def test_path_without_prefix(self):
        content = json.dumps({"name": "my-plugin", "commands": "commands/"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("./" in w for w in result.warnings)

    def test_path_with_prefix_custom(self):
        """カスタムパスに./プレフィックスがある場合は警告なし"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "commands": "./src/commands/",
                "agents": "./src/agents/",
                "skills": "./src/skills/",
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("./" in w for w in result.warnings)

    def test_all_path_fields(self):
        """すべてのパスフィールドをテスト"""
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
        ]
        for field in path_fields:
            content = json.dumps({"name": "my-plugin", field: "some/path"})
            result = validate_plugin_json(Path("plugin.json"), content)
            assert any("./" in w for w in result.warnings), (
                f"Field {field} should trigger path warning"
            )

    def test_redundant_default_path_hooks(self):
        """hooksにデフォルトパスを指定した場合に警告が出ることを確認"""
        content = json.dumps({"name": "my-plugin", "hooks": "./hooks/hooks.json"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("デフォルトパス" in w for w in result.warnings)

    def test_commands_path_traversal_rejected(self):
        """commandsがプラグインディレクトリ外を指す場合エラー（パストラバーサル）"""
        content = json.dumps({"name": "my-plugin", "commands": "../outside/commands/"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("パストラバーサル" in e for e in result.errors)

    def test_commands_path_traversal_rejected_in_array(self):
        """commandsが配列でパストラバーサルを含む場合エラー"""
        content = json.dumps(
            {"name": "my-plugin", "commands": ["./commands/", "../../etc/commands/"]}
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("パストラバーサル" in e for e in result.errors)

    def test_commands_windows_path_traversal_rejected(self):
        """Windows形式（バックスラッシュ区切り）のパストラバーサルもエラー"""
        content = json.dumps({"name": "my-plugin", "commands": "..\\outside\\commands"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("パストラバーサル" in e for e in result.errors)

    def test_commands_mixed_separator_path_traversal_rejected(self):
        """バックスラッシュとスラッシュが混在するパストラバーサルもエラー"""
        content = json.dumps({"name": "my-plugin", "commands": "sub\\..\\../etc/commands"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("パストラバーサル" in e for e in result.errors)

    def test_commands_absolute_posix_path_rejected(self):
        """POSIXの絶対パスもプラグインディレクトリ外としてエラー"""
        content = json.dumps({"name": "my-plugin", "commands": "/etc/commands"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("パストラバーサル" in e for e in result.errors)

    def test_commands_absolute_windows_path_rejected(self):
        """Windowsのドライブレター付き絶対パスもエラー"""
        content = json.dumps({"name": "my-plugin", "commands": "C:\\commands"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("パストラバーサル" in e for e in result.errors)

    def test_commands_unc_path_rejected(self):
        """UNCパスもエラー"""
        content = json.dumps({"name": "my-plugin", "commands": "\\\\server\\share\\commands"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("パストラバーサル" in e for e in result.errors)

    def test_commands_plugin_root_variable_not_rejected(self):
        """${CLAUDE_PLUGIN_ROOT} を使ったパスはエラーにしない"""
        content = json.dumps({"name": "my-plugin", "commands": "${CLAUDE_PLUGIN_ROOT}/commands"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("パストラバーサル" in e for e in result.errors)

    def test_commands_plugin_root_variable_with_traversal_rejected(self):
        """${CLAUDE_PLUGIN_ROOT} の後ろに ../ が続く場合はエラー"""
        content = json.dumps({"name": "my-plugin", "commands": "${CLAUDE_PLUGIN_ROOT}/../outside"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("パストラバーサル" in e for e in result.errors)

    def test_commands_bare_variable_with_traversal_rejected(self):
        """ブレースなしの $CLAUDE_PLUGIN_ROOT でも ../ が続く場合はエラー"""
        content = json.dumps({"name": "my-plugin", "commands": "$CLAUDE_PLUGIN_ROOT/../outside"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("パストラバーサル" in e for e in result.errors)

    def test_commands_plugin_root_variable_only_not_rejected(self):
        """${CLAUDE_PLUGIN_ROOT} 単体はエラーにしない"""
        content = json.dumps({"name": "my-plugin", "commands": "${CLAUDE_PLUGIN_ROOT}"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("パストラバーサル" in e for e in result.errors)

    def test_commands_absolute_path_with_trailing_variable_rejected(self):
        """変数トークンを含んでいても先頭が絶対パスならエラー"""
        content = json.dumps({"name": "my-plugin", "commands": "/etc/passwd${X}"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("パストラバーサル" in e for e in result.errors)

    def test_commands_absolute_path_of_only_variable_rejected(self):
        """スラッシュ始まりで残りが変数だけでもエラー"""
        content = json.dumps({"name": "my-plugin", "commands": "/${FOO}"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("パストラバーサル" in e for e in result.errors)

    def test_commands_non_string_non_list_skips_traversal_check(self):
        """commandsが文字列でも配列でもない場合、パストラバーサル検証はスキップされる"""
        content = json.dumps({"name": "my-plugin", "commands": 123})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("パストラバーサル" in e for e in result.errors)

    def test_commands_path_within_plugin_root_no_error(self):
        """commandsがプラグインディレクトリ内を指す場合はパストラバーサルエラーなし"""
        content = json.dumps({"name": "my-plugin", "commands": "./nested/../commands/"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("パストラバーサル" in e for e in result.errors)

    def test_output_styles_path_traversal_rejected(self):
        """outputStylesがプラグインディレクトリ外を指す場合エラー（パストラバーサル）"""
        content = json.dumps({"name": "my-plugin", "outputStyles": "../outside/styles/"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("outputStyles" in e and "パストラバーサル" in e for e in result.errors)

    def test_output_styles_path_within_plugin_root_no_error(self):
        """outputStylesがプラグインディレクトリ内を指す場合はエラーなし"""
        content = json.dumps({"name": "my-plugin", "outputStyles": "./styles/"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("パストラバーサル" in e for e in result.errors)

    def test_themes_path_traversal_rejected(self):
        """themesがプラグインディレクトリ外を指す場合エラー（パストラバーサル）"""
        content = json.dumps({"name": "my-plugin", "themes": "/etc/themes"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("themes" in e and "パストラバーサル" in e for e in result.errors)

    def test_experimental_themes_path_traversal_rejected(self):
        """experimental.themesがプラグインディレクトリ外を指す場合エラー（パストラバーサル）"""
        content = json.dumps(
            {"name": "my-plugin", "experimental": {"themes": "../outside/themes/"}}
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("experimental.themes" in e and "パストラバーサル" in e for e in result.errors)

    def test_monitors_path_traversal_rejected(self):
        """monitorsが文字列パスでプラグインディレクトリ外を指す場合エラー（パストラバーサル）"""
        content = json.dumps({"name": "my-plugin", "monitors": "../outside/monitors.json"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("monitors" in e and "パストラバーサル" in e for e in result.errors)

    def test_experimental_monitors_path_traversal_rejected(self):
        """experimental.monitorsが文字列パスでプラグインディレクトリ外を指す場合エラー"""
        content = json.dumps(
            {"name": "my-plugin", "experimental": {"monitors": "../outside/monitors.json"}}
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("experimental.monitors" in e and "パストラバーサル" in e for e in result.errors)

    def test_monitors_inline_array_not_treated_as_path(self):
        """monitorsがインライン配列（モニター定義オブジェクト）の場合パストラバーサル検証対象外"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "monitors": [
                    {"name": "deploy", "command": "./scripts/poll.sh", "description": "d"}
                ],
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("パストラバーサル" in e for e in result.errors)

    def test_lsp_servers_string_path_traversal_rejected(self):
        """lspServersが文字列パスでプラグインディレクトリ外を指す場合エラー（パストラバーサル）"""
        content = json.dumps({"name": "my-plugin", "lspServers": "../outside/.lsp.json"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("lspServers" in e and "パストラバーサル" in e for e in result.errors)

    def test_lsp_servers_inline_object_not_treated_as_path(self):
        """lspServersがインラインオブジェクトの場合パストラバーサル検証対象外"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "lspServers": {"go": {"command": "gopls", "extensionToLanguage": {".go": "go"}}},
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("パストラバーサル" in e for e in result.errors)

    def test_redundant_default_path_commands(self):
        """commandsにデフォルトパスを指定した場合に警告が出ることを確認"""
        content = json.dumps({"name": "my-plugin", "commands": "./commands/"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("デフォルトパス" in w for w in result.warnings)

    def test_custom_path_no_redundant_warning(self):
        """カスタムパスの場合はデフォルトパス警告が出ないことを確認"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "hooks": "./custom/hooks.json",
                "mcpServers": "./config/mcp.json",
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("デフォルトパス" in w for w in result.warnings)

    def test_redundant_default_path_lsp_servers(self):
        """lspServersにデフォルトパスを指定した場合に警告が出ることを確認"""
        content = json.dumps({"name": "my-plugin", "lspServers": "./.lsp.json"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("デフォルトパス" in w for w in result.warnings)

    def test_redundant_default_path_mcp_servers(self):
        """mcpServersにデフォルトパスを指定した場合に警告が出ることを確認"""
        content = json.dumps({"name": "my-plugin", "mcpServers": "./.mcp.json"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("デフォルトパス" in w for w in result.warnings)

    def test_redundant_default_path_monitors(self):
        """monitorsにデフォルトパスを指定した場合に警告が出ることを確認（v2.1.105以降）"""
        content = json.dumps({"name": "my-plugin", "monitors": "./monitors/monitors.json"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("デフォルトパス" in w for w in result.warnings)

    def test_unofficial_settings_field_warning(self):
        """settingsフィールド指定に対する非公式警告（plugin.jsonの公式スキーマに存在しない）"""
        content = json.dumps({"name": "my-plugin", "settings": "./config/settings.json"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()
        assert any("settings" in w and "公式フィールドではありません" in w for w in result.warnings)

    def test_unofficial_settings_field_with_empty_value(self):
        """settingsを空文字で指定した場合も警告（値に関わらずフィールド名で検出）"""
        content = json.dumps({"name": "my-plugin", "settings": ""})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("settings" in w and "公式フィールドではありません" in w for w in result.warnings)

    def test_user_config_valid(self):
        """userConfigが有効なオブジェクトの場合はエラーなし（v2.1.83以降）"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {
                    "apiKey": {
                        "type": "string",
                        "title": "API認証キー",
                        "description": "API認証キー",
                        "sensitive": True,
                    },
                    "serverUrl": {
                        "type": "string",
                        "title": "サーバーURL",
                        "description": "サーバーURL",
                        "default": "https://api.example.com",
                    },
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_user_config_not_object(self):
        """userConfigがオブジェクト以外の場合エラー（v2.1.83以降）"""
        content = json.dumps({"name": "my-plugin", "userConfig": "invalid"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("userConfig" in e for e in result.errors)

    def test_user_config_item_not_object(self):
        """userConfigの設定項目がオブジェクト以外の場合エラー（v2.1.83以降）"""
        content = json.dumps({"name": "my-plugin", "userConfig": {"apiKey": "invalid"}})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("userConfig.apiKey" in e for e in result.errors)

    def test_user_config_sensitive_non_boolean(self):
        """userConfigのsensitiveがブール値以外の場合エラー（v2.1.83以降）"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {
                    "apiKey": {
                        "type": "string",
                        "title": "API Key",
                        "description": "API Key",
                        "sensitive": "true",
                    }
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("sensitive" in e for e in result.errors)

    def test_user_config_missing_type(self):
        """userConfigのtypeが欠落した場合は「必須です」エラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {"apiKey": {"title": "API Key", "description": "API Key"}},
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("userConfig.apiKey.type" in e and "必須" in e for e in result.errors)

    def test_user_config_invalid_type(self):
        """userConfigのtypeが許可値以外の場合エラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {
                    "apiKey": {
                        "type": "secret",
                        "title": "API Key",
                        "description": "API Key",
                    }
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("userConfig.apiKey.type" in e for e in result.errors)

    def test_user_config_missing_title(self):
        """userConfigのtitleが欠落した場合は「必須です」エラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {
                    "apiKey": {"type": "string", "description": "API Key"},
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("userConfig.apiKey.title" in e and "必須" in e for e in result.errors)

    def test_user_config_title_not_string(self):
        """userConfigのtitleが非文字列の場合は「文字列が必要です」エラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {
                    "apiKey": {"type": "string", "title": 1, "description": "API Key"},
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("userConfig.apiKey.title" in e and "文字列" in e for e in result.errors)

    def test_user_config_missing_description(self):
        """userConfigのdescriptionが欠落した場合は「必須です」エラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {"apiKey": {"type": "string", "title": "API Key"}},
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("userConfig.apiKey.description" in e and "必須" in e for e in result.errors)

    def test_user_config_description_not_string(self):
        """userConfigのdescriptionが非文字列の場合は「文字列が必要です」エラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {
                    "apiKey": {"type": "string", "title": "API Key", "description": 0},
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("userConfig.apiKey.description" in e and "文字列" in e for e in result.errors)

    def test_user_config_default_number_string_mismatch(self):
        """type: numberに対しdefaultが文字列の場合エラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {
                    "interval": {
                        "type": "number",
                        "title": "間隔",
                        "description": "ポーリング間隔（秒）",
                        "default": "45",
                    }
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("userConfig.interval.default" in e and "数値" in e for e in result.errors)

    def test_user_config_default_number_bool_mismatch(self):
        """type: numberに対しdefaultが真偽値の場合エラー（bool は int のサブクラスでも除外）"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {
                    "interval": {
                        "type": "number",
                        "title": "間隔",
                        "description": "ポーリング間隔（秒）",
                        "default": True,
                    }
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("userConfig.interval.default" in e and "数値" in e for e in result.errors)

    def test_user_config_default_number_valid(self):
        """type: numberにdefaultが数値ならOK"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {
                    "interval": {
                        "type": "number",
                        "title": "間隔",
                        "description": "ポーリング間隔（秒）",
                        "default": 45,
                    }
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_user_config_default_boolean_string_mismatch(self):
        """type: booleanに対しdefaultが文字列の場合エラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {
                    "enabled": {
                        "type": "boolean",
                        "title": "有効化",
                        "description": "機能を有効化",
                        "default": "true",
                    }
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("userConfig.enabled.default" in e and "真偽値" in e for e in result.errors)

    def test_user_config_default_boolean_valid(self):
        """type: booleanにdefaultが真偽値ならOK"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {
                    "enabled": {
                        "type": "boolean",
                        "title": "有効化",
                        "description": "機能を有効化",
                        "default": False,
                    }
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_user_config_default_string_number_mismatch(self):
        """type: stringに対しdefaultが数値の場合エラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {
                    "name": {
                        "type": "string",
                        "title": "名前",
                        "description": "ユーザー名",
                        "default": 42,
                    }
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("userConfig.name.default" in e and "文字列" in e for e in result.errors)

    def test_user_config_sensitive_valid_true(self):
        """userConfigのsensitive: trueが有効であることを確認（v2.1.83以降）"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {
                    "apiKey": {
                        "type": "string",
                        "title": "API Key",
                        "description": "API Key",
                        "sensitive": True,
                    }
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_user_config_sensitive_valid_false(self):
        """userConfigのsensitive: falseが有効であることを確認（v2.1.83以降）"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "userConfig": {
                    "serverUrl": {
                        "type": "string",
                        "title": "Server URL",
                        "description": "Server URL",
                        "sensitive": False,
                    }
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_dependencies_valid(self):
        """dependenciesが有効な配列の場合はエラーなし（v2.1.110以降）"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "dependencies": ["base-plugin", "shared-tools"],
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_dependencies_empty_array(self):
        """dependenciesが空配列の場合はエラーなし（v2.1.110以降）"""
        content = json.dumps({"name": "my-plugin", "dependencies": []})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_dependencies_not_array(self):
        """dependenciesが配列以外の場合エラー（v2.1.110以降）"""
        content = json.dumps({"name": "my-plugin", "dependencies": "base-plugin"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("dependencies" in e for e in result.errors)

    def test_dependencies_item_not_string_or_object(self):
        """dependenciesの要素が文字列でもオブジェクトでもない場合エラー"""
        content = json.dumps({"name": "my-plugin", "dependencies": [123]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("dependencies" in e for e in result.errors)

    def test_dependencies_item_not_kebab_case(self):
        """dependenciesの要素がkebab-caseでない場合に警告（v2.1.110以降）"""
        content = json.dumps({"name": "my-plugin", "dependencies": ["MyPlugin"]})
        result = validate_plugin_json(Path("plugin.json"), content)
        dep_warnings = [w for w in result.warnings if "dependencies" in w]
        assert dep_warnings
        assert not any("name" in w for w in dep_warnings)

    def test_dependencies_item_empty_string(self):
        """dependenciesの要素が空文字列の場合エラー（v2.1.110以降）"""
        content = json.dumps({"name": "my-plugin", "dependencies": [""]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("dependencies" in e for e in result.errors)

    def test_dependencies_object_valid(self):
        """dependenciesの要素がオブジェクト形式（name/version/marketplace）の場合エラーなし"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "dependencies": [
                    "base-plugin",
                    {"name": "shared-tools", "version": "~2.1.0"},
                    {"name": "audit-logger", "marketplace": "acme-shared"},
                ],
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_dependencies_object_missing_name(self):
        """dependenciesのオブジェクト要素にnameがない場合エラー"""
        content = json.dumps({"name": "my-plugin", "dependencies": [{"version": "~2.1.0"}]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("dependencies[0].name" in e for e in result.errors)

    def test_dependencies_object_name_not_string(self):
        """dependenciesのオブジェクト要素のnameが文字列以外の場合エラー"""
        content = json.dumps({"name": "my-plugin", "dependencies": [{"name": 123}]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("dependencies[0].name" in e for e in result.errors)

    def test_dependencies_object_name_not_kebab_case(self):
        """dependenciesのオブジェクト要素のnameがkebab-caseでない場合に警告"""
        content = json.dumps({"name": "my-plugin", "dependencies": [{"name": "MyPlugin"}]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("dependencies[0].name" in w for w in result.warnings)

    def test_dependencies_object_version_not_string(self):
        """dependenciesのオブジェクト要素のversionが文字列以外の場合エラー"""
        content = json.dumps(
            {"name": "my-plugin", "dependencies": [{"name": "base-plugin", "version": 2}]}
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("dependencies[0].version" in e for e in result.errors)

    def test_dependencies_object_marketplace_not_string(self):
        """dependenciesのオブジェクト要素のmarketplaceが文字列以外の場合エラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "dependencies": [{"name": "base-plugin", "marketplace": 123}],
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("dependencies[0].marketplace" in e for e in result.errors)

    # channels フィールドのテスト（v2.1.80以降）

    def test_channels_valid_server_matches_mcp_servers(self):
        """channelsの server が mcpServers キーと一致する場合、整合性警告が出ない"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "mcpServers": {"telegram": {"command": "node", "args": ["server.js"]}},
                "channels": [
                    {
                        "server": "telegram",
                        "userConfig": {
                            "bot_token": {
                                "type": "string",
                                "title": "Bot token",
                                "description": "Bot token",
                                "sensitive": True,
                            }
                        },
                    }
                ],
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()
        assert not any("mcpServers のキーと一致しません" in w for w in result.warnings)

    def test_channels_not_array(self):
        """channelsが配列以外の場合エラー"""
        content = json.dumps({"name": "my-plugin", "channels": {"server": "telegram"}})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("channels" in e for e in result.errors)

    def test_channels_entry_not_object(self):
        """channelsのエントリがオブジェクト以外の場合エラー"""
        content = json.dumps({"name": "my-plugin", "channels": ["telegram"]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("channels[0]" in e for e in result.errors)

    def test_channels_missing_server(self):
        """channelsのserverが欠落した場合エラー"""
        content = json.dumps({"name": "my-plugin", "channels": [{"userConfig": {}}]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("server" in e for e in result.errors)

    def test_channels_server_not_string(self):
        """channelsのserverが文字列以外の場合エラー"""
        content = json.dumps({"name": "my-plugin", "channels": [{"server": 123}]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("server" in e for e in result.errors)

    def test_channels_server_not_in_mcp_servers(self):
        """channelsのserverがmcpServersに存在しない場合に警告"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "mcpServers": {"slack": {"command": "node"}},
                "channels": [{"server": "telegram"}],
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("server" in w and "telegram" in w for w in result.warnings)

    def test_channels_server_no_mcp_servers_declared(self):
        """mcpServersが未宣言の場合、serverの整合性チェックは行わない"""
        content = json.dumps({"name": "my-plugin", "channels": [{"server": "telegram"}]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()
        assert not any("server" in w and "telegram" in w for w in result.warnings)

    def test_channels_user_config_not_object(self):
        """per-channel userConfigがオブジェクト以外の場合エラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "mcpServers": {"telegram": {"command": "node"}},
                "channels": [{"server": "telegram", "userConfig": "invalid"}],
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("userConfig" in e for e in result.errors)

    def test_channels_user_config_item_not_object(self):
        """per-channel userConfig の設定項目がオブジェクトでない場合エラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "mcpServers": {"telegram": {"command": "node"}},
                "channels": [
                    {
                        "server": "telegram",
                        "userConfig": {"bot_token": "invalid"},
                    }
                ],
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("channels[0].userConfig.bot_token" in e for e in result.errors)

    def test_channels_user_config_sensitive_non_boolean(self):
        """per-channel userConfig の sensitive がブール値でない場合エラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "mcpServers": {"telegram": {"command": "node"}},
                "channels": [
                    {
                        "server": "telegram",
                        "userConfig": {
                            "bot_token": {
                                "type": "string",
                                "title": "Token",
                                "description": "Token",
                                "sensitive": "true",
                            }
                        },
                    }
                ],
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("channels[0].userConfig.bot_token.sensitive" in e for e in result.errors)

    def test_channels_server_empty_string(self):
        """channelsのserverが空文字列の場合エラー（必須ではなく空禁止エラー）"""
        content = json.dumps({"name": "my-plugin", "channels": [{"server": ""}]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("空文字列" in e for e in result.errors)

    def test_channels_server_integer_zero(self):
        """server=0 の場合は必須ではなく型エラーを返す"""
        content = json.dumps({"name": "my-plugin", "channels": [{"server": 0}]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("文字列" in e for e in result.errors)

    def test_channels_multiple_entries_error_index(self):
        """複数チャンネルのうち特定のエントリが不正ならインデックス付きエラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "mcpServers": {"telegram": {"command": "node"}, "slack": {"command": "node"}},
                "channels": [
                    {"server": "telegram"},
                    {"userConfig": {}},
                    {"server": "slack"},
                ],
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("channels[1]" in e and "server" in e for e in result.errors)

    def test_channels_user_config_without_description(self):
        """description がない userConfig エントリはエラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "mcpServers": {"telegram": {"command": "node"}},
                "channels": [
                    {
                        "server": "telegram",
                        "userConfig": {"bot_token": {"type": "string", "title": "Bot token"}},
                    }
                ],
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("channels[0].userConfig.bot_token.description" in e for e in result.errors)

    def test_channels_mcp_servers_empty_dict(self):
        """mcpServers: {} の場合は整合性チェックをスキップ（未宣言と同扱い）"""
        content = json.dumps(
            {"name": "my-plugin", "mcpServers": {}, "channels": [{"server": "telegram"}]}
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()
        assert not any("server" in w and "telegram" in w for w in result.warnings)

    def test_channels_empty_array(self):
        """channelsが空配列の場合はエラーなし"""
        content = json.dumps({"name": "my-plugin", "channels": []})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    # monitors インライン配列のテスト（v2.1.105以降）

    def test_monitors_inline_valid(self):
        """monitorsがインライン配列で有効な場合エラーなし"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "monitors": [
                    {
                        "name": "deploy",
                        "command": "./scripts/poll.sh",
                        "description": "Deploy monitor",
                    }
                ],
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_monitors_inline_missing_required(self):
        """monitorsインラインで必須フィールド欠落はエラー"""
        content = json.dumps({"name": "my-plugin", "monitors": [{"name": "only-name"}]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("command" in e for e in result.errors)

    def test_monitors_inline_duplicate_names(self):
        """monitorsインラインでname重複はエラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "monitors": [
                    {"name": "dup", "command": "a", "description": "a"},
                    {"name": "dup", "command": "b", "description": "b"},
                ],
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("重複" in e for e in result.errors)

    def test_monitors_string_path_skips_entry_validation(self):
        """monitorsが文字列パスの場合はエントリ検証をスキップ（ファイル解決は別途）"""
        content = json.dumps({"name": "my-plugin", "monitors": "./config/monitors.json"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_themes_valid_custom_path(self):
        """themesにカスタムパスを指定した場合はエラーなし（v2.1.118以降）"""
        content = json.dumps({"name": "my-plugin", "themes": "./custom-themes/"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()
        assert not any("デフォルトパス" in w for w in result.warnings)

    def test_themes_redundant_default_path(self):
        """themesにデフォルトパスを指定した場合に警告が出ることを確認（v2.1.118以降）"""
        content = json.dumps({"name": "my-plugin", "themes": "./themes/"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("デフォルトパス" in w for w in result.warnings)

    def test_themes_path_without_prefix_warning(self):
        """themesにパスを指定する場合は./プレフィックスを推奨"""
        content = json.dumps({"name": "my-plugin", "themes": "themes/"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("./" in w for w in result.warnings)

    def test_schema_field_valid(self):
        """$schema フィールドが有効であることを確認（v2.1.120以降）"""
        content = json.dumps(
            {
                "$schema": "https://example.com/plugin-schema.json",
                "name": "my-plugin",
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    # experimental ブロックのテスト（v2.1.129以降）

    def test_top_level_monitors_deprecated_warning(self):
        """monitorsをトップレベルに指定した場合に非推奨警告が出る（v2.1.129以降）"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "monitors": [
                    {"name": "deploy", "command": "./poll.sh", "description": "Deploy monitor"}
                ],
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()
        assert any("experimentalブロック" in w and "monitors" in w for w in result.warnings)

    def test_top_level_themes_deprecated_warning(self):
        """themesをトップレベルに指定した場合に非推奨警告が出る（v2.1.129以降）"""
        content = json.dumps({"name": "my-plugin", "themes": "./custom-themes/"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()
        assert any("experimentalブロック" in w and "themes" in w for w in result.warnings)

    def test_experimental_monitors_string_path_valid(self):
        """experimental.monitorsに文字列パスを指定した場合はエラーも非推奨警告も出ない"""
        content = json.dumps(
            {"name": "my-plugin", "experimental": {"monitors": "./config/monitors.json"}}
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()
        assert not any("experimentalブロック" in w for w in result.warnings)

    def test_experimental_themes_string_path_valid(self):
        """experimental.themesに文字列パスを指定した場合はエラーも非推奨警告も出ない"""
        content = json.dumps({"name": "my-plugin", "experimental": {"themes": "./custom-themes/"}})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()
        assert not any("experimentalブロック" in w for w in result.warnings)

    def test_experimental_monitors_inline_valid(self):
        """experimental.monitorsにインライン配列を指定した場合はエラーなし"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "experimental": {
                    "monitors": [
                        {
                            "name": "deploy-status",
                            "command": "./scripts/poll.sh",
                            "description": "Deploy monitor",
                        }
                    ]
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_experimental_monitors_inline_missing_required(self):
        """experimental.monitorsインラインで必須フィールド欠落はエラー"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "experimental": {"monitors": [{"name": "only-name"}]},
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("command" in e for e in result.errors)

    def test_experimental_monitors_path_without_prefix(self):
        """experimental.monitorsにパスを指定する場合は./プレフィックスを推奨"""
        content = json.dumps(
            {"name": "my-plugin", "experimental": {"monitors": "config/monitors.json"}}
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("experimental.monitors" in w and "./" in w for w in result.warnings)

    def test_experimental_themes_path_without_prefix(self):
        """experimental.themesにパスを指定する場合は./プレフィックスを推奨"""
        content = json.dumps({"name": "my-plugin", "experimental": {"themes": "themes/"}})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("experimental.themes" in w and "./" in w for w in result.warnings)

    def test_experimental_monitors_redundant_default_path(self):
        """experimental.monitorsにデフォルトパスを指定した場合に警告"""
        content = json.dumps(
            {"name": "my-plugin", "experimental": {"monitors": "./monitors/monitors.json"}}
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("experimental.monitors" in w and "デフォルトパス" in w for w in result.warnings)

    def test_experimental_themes_redundant_default_path(self):
        """experimental.themesにデフォルトパスを指定した場合に警告"""
        content = json.dumps({"name": "my-plugin", "experimental": {"themes": "./themes/"}})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("experimental.themes" in w and "デフォルトパス" in w for w in result.warnings)

    def test_experimental_not_object(self):
        """experimentalがオブジェクト以外の場合エラー"""
        content = json.dumps({"name": "my-plugin", "experimental": "invalid"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("experimental" in e for e in result.errors)

    def test_experimental_both_monitors_and_themes_valid(self):
        """experimental ブロックにmonitorsとthemesを両方指定しても有効"""
        content = json.dumps(
            {
                "name": "my-plugin",
                "experimental": {
                    "monitors": "./config/monitors.json",
                    "themes": "./custom-themes/",
                },
            }
        )
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()
        assert not any("experimentalブロック" in w for w in result.warnings)

    # skills フィールドのディレクトリ/ファイルパス検証（v2.1.145以降はエラー）

    def test_skills_directory_path_no_error(self):
        """skillsにディレクトリパスを指定した場合はエラーなし（v2.1.145以降）"""
        content = json.dumps({"name": "my-plugin", "skills": "./my-skills/"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("ディレクトリパス" in e for e in result.errors)

    def test_skills_directory_path_no_extension_no_error(self):
        """skillsに拡張子なしのカスタムパスを指定した場合はエラーなし（v2.1.145以降）"""
        content = json.dumps({"name": "my-plugin", "skills": "./custom-skills"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("ディレクトリパス" in e for e in result.errors)

    def test_skills_file_path_errors(self):
        """skillsにファイルパスを指定した場合はエラー（v2.1.145以降）"""
        content = json.dumps({"name": "my-plugin", "skills": "./my-skill.md"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("ディレクトリパス" in e and "my-skill.md" in e for e in result.errors)

    def test_skills_json_file_path_errors(self):
        """skillsに.jsonファイルパスを指定した場合もエラー（v2.1.145以降）"""
        content = json.dumps({"name": "my-plugin", "skills": "./skills.json"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("ディレクトリパス" in e for e in result.errors)

    def test_skills_array_with_file_path_errors(self):
        """skillsが配列でファイルパスを含む場合もエラー（v2.1.145以降）"""
        content = json.dumps({"name": "my-plugin", "skills": ["./skills/", "./extra-skill.md"]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("ディレクトリパス" in e and "extra-skill.md" in e for e in result.errors)

    def test_skills_array_all_directories_no_error(self):
        """skillsが配列でディレクトリパスのみの場合はエラーなし（v2.1.145以降）"""
        content = json.dumps({"name": "my-plugin", "skills": ["./skills/", "./extra-skills/"]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("ディレクトリパス" in e for e in result.errors)

    def test_skills_dot_path_no_error_no_prefix_warning(self):
        """skillsに"."（プラグインルート）を指定した場合はエラー・./プレフィックス警告なし"""
        content = json.dumps({"name": "my-plugin", "skills": "."})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()
        assert not any("./で始めることを推奨" in w for w in result.warnings)

    def test_mcp_servers_bundle_url_no_prefix_warning(self):
        """mcpServersに.mcpbバンドルのhttps URLを指定した場合は./プレフィックス警告なし"""
        content = json.dumps({"name": "my-plugin", "mcpServers": "https://example.com/server.mcpb"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()
        assert not any("./で始めることを推奨" in w for w in result.warnings)

    def test_skills_dot_array_no_error(self):
        """skillsが配列で"."を含む場合もエラーなし"""
        content = json.dumps({"name": "my-plugin", "skills": ["."]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("ディレクトリパス" in e for e in result.errors)


class TestDefaultEnabled:
    """defaultEnabled フィールドのテスト（v2.1.154以降）"""

    def test_default_enabled_false(self):
        """defaultEnabled: false は有効"""
        content = json.dumps({"name": "my-plugin", "defaultEnabled": False})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_default_enabled_true(self):
        """defaultEnabled: true は有効"""
        content = json.dumps({"name": "my-plugin", "defaultEnabled": True})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()

    def test_default_enabled_string_error(self):
        """defaultEnabled に文字列を指定するとエラー"""
        content = json.dumps({"name": "my-plugin", "defaultEnabled": "false"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("defaultEnabled" in e and "ブール値" in e for e in result.errors)

    def test_default_enabled_number_error(self):
        """defaultEnabled に数値を指定するとエラー"""
        content = json.dumps({"name": "my-plugin", "defaultEnabled": 0})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert result.has_errors()
        assert any("defaultEnabled" in e and "ブール値" in e for e in result.errors)


class TestInlineMcpServers:
    """plugin.json に直接書いた mcpServers の検証"""

    def _result(self, mcp_servers, user_config=None):
        data = {"name": "my-plugin", "mcpServers": mcp_servers}
        if user_config is not None:
            data["userConfig"] = user_config
        return validate_plugin_json(Path("plugin.json"), json.dumps(data))

    def test_declared_user_config_reference_ok(self):
        result = self._result(
            {"api": {"command": "node", "env": {"TOKEN": "${user_config.token}"}}},
            {"token": {"type": "string", "title": "Token", "description": "API token"}},
        )
        assert not any("user_config" in e for e in result.errors)

    def test_undeclared_user_config_reference_error(self):
        result = self._result({"api": {"command": "node", "args": ["${user_config.region}"]}})
        assert any("user_config.region" in e for e in result.errors)

    def test_inline_remote_url_checked(self):
        result = self._result({"remote": {"type": "http", "url": "example.com/mcp"}})
        assert any("絶対URL" in e for e in result.errors)

    def test_array_form_inline_entries_checked(self):
        """配列で指定した mcpServers のうちインライン設定も検証する"""
        result = self._result(
            [
                "./.mcp.json",
                {"remote": {"type": "http", "url": "not-a-url"}},
                {"api": {"command": "node", "env": {"K": "${user_config.missing}"}}},
            ]
        )
        assert any("mcpServers.remote" in e and "絶対URL" in e for e in result.errors)
        assert any("user_config.missing" in e for e in result.errors)

    def test_non_dict_entries_ignored(self):
        result = self._result({"bad": "not-an-object"})
        assert not any("user_config" in e or "絶対URL" in e for e in result.errors)
        result = validate_plugin_json(
            Path("plugin.json"), json.dumps({"name": "my-plugin", "mcpServers": "./.mcp.json"})
        )
        assert not result.has_errors()


class TestListingFields:
    """ディレクトリ掲載用フィールド（icon / *Url）の検証"""

    def _warnings(self, **fields):
        content = json.dumps({"name": "my-plugin", **fields})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()
        return result.warnings

    def test_valid_listing_fields(self):
        warnings = self._warnings(
            icon="./logo.png",
            documentationUrl="https://example.com/docs",
            supportUrl="https://example.com/support",
            privacyPolicyUrl="https://example.com/privacy",
            termsOfServiceUrl="https://example.com/terms",
        )
        assert not warnings

    def test_icon_must_be_plugin_relative_path(self):
        for icon in ("https://example.com/logo.png", 123):
            assert any("icon" in w for w in self._warnings(icon=icon)), icon

    def test_url_fields_must_be_https(self):
        for value in ("http://example.com/privacy", ["https://example.com"]):
            warnings = self._warnings(privacyPolicyUrl=value)
            assert any("privacyPolicyUrl" in w for w in warnings), value


class TestModTypes:
    """Mod の types フィールドのテスト"""

    def test_types_valid_path(self):
        """typesに./始まりの.d.tsパスを指定（エラー・警告なし）"""
        content = json.dumps({"name": "my-mod", "types": "./types/index.d.ts"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not result.has_errors()
        assert not any("types" in w for w in result.warnings)

    def test_types_without_dot_slash_warns(self):
        """typesが./で始まらない場合は推奨の警告"""
        content = json.dumps({"name": "my-mod", "types": "types/index.d.ts"})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("types" in w and "./で始めることを推奨" in w for w in result.warnings)

    def test_types_not_string(self):
        """typesが文字列でない場合はエラー"""
        content = json.dumps({"name": "my-mod", "types": ["./types/index.d.ts"]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("types" in e and "文字列" in e for e in result.errors)


class TestComponentFileExtension:
    """commands / outputStyles / workflows のファイル拡張子の検証"""

    @pytest.mark.parametrize(
        ("field", "value"),
        [
            ("commands", "./commands/review.txt"),
            ("outputStyles", "./styles/terse.json"),
            ("workflows", "./workflows/audit.md"),
        ],
    )
    def test_wrong_extension_warns(self, field, value):
        content = json.dumps({"name": "my-plugin", field: value})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any(field in w and "読み込まれません" in w for w in result.warnings)

    @pytest.mark.parametrize(
        ("field", "value"),
        [
            ("commands", ["./commands/", "./extra/review.md"]),
            ("outputStyles", "./styles/terse.md"),
            ("workflows", "./workflows/audit.js"),
            ("workflows", "./workflows/"),
        ],
    )
    def test_valid_extension_no_warning(self, field, value):
        content = json.dumps({"name": "my-plugin", field: value})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("読み込まれません" in w for w in result.warnings)

    def test_wrong_extension_in_array_warns(self):
        content = json.dumps({"name": "my-plugin", "workflows": ["./a.js", "./b.ts", 1]})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert any("b.ts" in w for w in result.warnings)

    def test_commands_object_map_skipped(self):
        content = json.dumps({"name": "my-plugin", "commands": {"s": {"source": "./s.txt"}}})
        result = validate_plugin_json(Path("plugin.json"), content)
        assert not any("読み込まれません" in w for w in result.warnings)

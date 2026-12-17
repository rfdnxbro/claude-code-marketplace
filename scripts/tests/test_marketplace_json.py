"""
marketplace_json.py のテスト
"""

import json
from pathlib import Path

import pytest

from scripts.validators.marketplace_json import validate_marketplace_json


class TestValidateMarketplaceJson:
    """marketplace.json検証のテスト"""

    def test_valid_minimal(self):
        """最小限の有効な設定"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    @pytest.mark.parametrize("name", ["claude-code-workflow", "anthropic-tools", "claude-official"])
    def test_reserved_plugin_entry_name(self, name):
        """プラグインエントリ名に Anthropic のプラグインと紛らわしい名前は使えない"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": name, "source": "./plugins/x"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("plugins[0]" in e and "予約済み" in e for e in result.errors)

    def test_valid_full(self):
        """すべてのオプションを含む有効な設定"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name", "email": "team@example.com"},
                "metadata": {
                    "description": "マーケットプレイスの説明",
                    "version": "1.0.0",
                    "pluginRoot": "./plugins",
                },
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": "./plugins/plugin-one",
                        "description": "プラグインの説明",
                        "version": "1.0.0",
                    },
                    {
                        "name": "plugin-two",
                        "source": {"source": "github", "repo": "owner/repo"},
                    },
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_invalid_json(self):
        """不正なJSON"""
        content = "{ invalid json }"
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("JSON" in e for e in result.errors)

    def test_missing_name(self):
        """nameがない（エラー）"""
        content = json.dumps(
            {
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("name" in e and "必須" in e for e in result.errors)

    def test_invalid_name_format(self):
        """nameがkebab-caseでない（エラー）"""
        content = json.dumps(
            {
                "name": "My_Marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("kebab-case" in e for e in result.errors)

    def test_reserved_name(self):
        """予約済み名前（エラー）"""
        content = json.dumps(
            {
                "name": "anthropic-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("予約済み" in e for e in result.errors)

    @pytest.mark.parametrize(
        "name",
        [
            "anthropic-agent-skills",
            "knowledge-work-plugins",
            "claude-community",
            "healthcare",
            "claude-plugin-directory",
            "inline",
            "builtin",
            "skills-dir",
            "synced",
            "claude-plugin-test",
            "constructor",
            "npm",
            "gh",
        ],
    )
    def test_reserved_name_variants(self, name):
        """公式・コミュニティ名、内部用の名前、JSメンバー名、パッケージマネージャー名は予約済み"""
        content = json.dumps(
            {
                "name": name,
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert any("予約済み" in e and name in e for e in result.errors)

    def test_reserved_name_case_insensitive(self):
        """npm/pip/uv/cargo/github/gh は大文字小文字を問わず予約済み"""
        content = json.dumps(
            {
                "name": "GitHub",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert any("予約済み" in e and "GitHub" in e for e in result.errors)

    def test_reserved_name_claudeai_prefix(self):
        """claudeai- で始まる名前は claude.ai ホスト用に予約済み"""
        content = json.dumps(
            {
                "name": "claudeai-team-tools",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert any("claudeai-" in e and "予約済み" in e for e in result.errors)

    @pytest.mark.parametrize("name", ["npm-tools", "my-github-plugins", "claude-ai-tools"])
    def test_name_containing_reserved_word_is_allowed(self, name):
        """予約名を一部に含むだけの名前は予約済み扱いしない"""
        content = json.dumps(
            {
                "name": name,
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not any("予約済み" in e for e in result.errors)

    def test_missing_owner(self):
        """ownerがない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("owner" in e and "必須" in e for e in result.errors)

    def test_missing_owner_name(self):
        """owner.nameがない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"email": "team@example.com"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("owner.name" in e for e in result.errors)

    def test_missing_plugins(self):
        """pluginsがない（エラー）"""
        content = json.dumps({"name": "my-marketplace", "owner": {"name": "Team Name"}})
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("plugins" in e and "必須" in e for e in result.errors)

    def test_plugins_not_array(self):
        """pluginsが配列でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": "invalid",
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("plugins" in e and "配列" in e for e in result.errors)

    def test_plugin_missing_name(self):
        """プラグインにnameがない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("plugins[0].name" in e for e in result.errors)

    def test_plugin_invalid_name_format(self):
        """プラグインのnameがkebab-caseでない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "Plugin_One", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("kebab-case" in e for e in result.errors)

    def test_plugin_missing_source(self):
        """プラグインにsourceがない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("plugins[0].source" in e for e in result.errors)

    def test_plugin_source_object(self):
        """プラグインのsourceがオブジェクト形式でも有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {"name": "plugin-one", "source": {"source": "github", "repo": "owner/repo"}}
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_github_with_branch(self):
        """GitHub sourceでbranch指定（fragment構文）が有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {"source": "github", "repo": "owner/repo#develop"},
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_github_with_tag(self):
        """GitHub sourceでtag指定（fragment構文）が有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {"source": "github", "repo": "owner/repo#v1.2.3"},
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_github_with_commit_sha(self):
        """GitHub sourceでcommit SHA指定（fragment構文）が有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "github",
                            "repo": "owner/repo#abc123def456789",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_url_with_branch(self):
        """Git URL sourceでbranch指定（fragment構文）が有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "url",
                            "url": "https://gitlab.com/team/plugin.git#develop",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_url_with_tag(self):
        """Git URL sourceでtag指定（fragment構文）が有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "url",
                            "url": "https://gitlab.com/team/plugin.git#v1.2.3",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_url_with_commit_sha(self):
        """Git URL sourceでcommit SHA指定（fragment構文）が有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "url",
                            "url": "https://gitlab.com/team/plugin.git#abc123def456789",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_root_not_object(self):
        """ルートがオブジェクトでない"""
        content = json.dumps(["invalid"])
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("ルートはオブジェクト" in e for e in result.errors)

    def test_name_not_string(self):
        """nameが文字列でない（エラー）"""
        content = json.dumps(
            {
                "name": 123,
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("name" in e and "文字列が必要" in e for e in result.errors)

    def test_owner_not_object(self):
        """ownerがオブジェクトでない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": "string-owner",
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("owner" in e and "オブジェクトが必要" in e for e in result.errors)

    def test_owner_name_not_string(self):
        """owner.nameが文字列でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": 123},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("owner.name" in e and "文字列が必要" in e for e in result.errors)

    def test_plugin_not_object(self):
        """プラグインエントリがオブジェクトでない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": ["invalid-plugin"],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("plugins[0]" in e and "オブジェクトが必要" in e for e in result.errors)

    def test_plugin_name_not_string(self):
        """プラグインのnameが文字列でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": 123, "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("plugins[0].name" in e and "文字列が必要" in e for e in result.errors)

    def test_plugin_source_invalid_type(self):
        """プラグインのsourceが文字列でもオブジェクトでもない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": 123}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any(
            "plugins[0].source" in e and "文字列またはオブジェクト" in e for e in result.errors
        )

    def test_plugin_source_git_subdir(self):
        """git-subdirソースタイプが有効であることをテスト（v2.1.64以降）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "git-subdir",
                            "url": "https://github.com/owner/monorepo.git",
                            "path": "packages/my-plugin",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_git_subdir_with_branch(self):
        """git-subdirソースタイプでbranch指定が有効であることをテスト"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "git-subdir",
                            "url": "https://github.com/owner/monorepo.git#develop",
                            "path": "packages/my-plugin",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_missing_source_field(self):
        """sourceオブジェクトにsourceフィールドがない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {"url": "https://example.com"},
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.source" in e and "必須" in e for e in result.errors)

    def test_plugin_source_empty_source_field(self):
        """sourceオブジェクトのsourceフィールドが空文字列（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {"source": "", "url": "https://example.com"},
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.source" in e and "必須" in e for e in result.errors)

    def test_plugin_source_invalid_source_type(self):
        """無効なソースタイプ（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {"source": "invalid-type", "url": "https://example.com"},
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("無効な値" in e for e in result.errors)

    def test_plugin_source_settings(self):
        """settingsソースタイプが有効であることをテスト（v2.1.80以降）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {"source": "settings"},
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_top_level_schema_field(self):
        """トップレベルの $schema フィールドが有効であることを確認（v2.1.120以降）"""
        content = json.dumps(
            {
                "$schema": "https://example.com/marketplace-schema.json",
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_top_level_version_field(self):
        """トップレベルの version フィールドが有効であることを確認（v2.1.120以降）"""
        content = json.dumps(
            {
                "version": "1.0.0",
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_top_level_description_field(self):
        """トップレベルの description フィールドが有効であることを確認（v2.1.120以降）"""
        content = json.dumps(
            {
                "description": "マーケットプレイスの説明",
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_top_level_all_new_fields(self):
        """トップレベルの $schema, version, description が同時に指定可能（v2.1.120以降）"""
        content = json.dumps(
            {
                "$schema": "https://example.com/marketplace-schema.json",
                "version": "1.0.0",
                "description": "マーケットプレイスの説明",
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_github_skip_lfs_true(self):
        """githubソースでskipLfs: trueが有効（v2.1.153以降）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "github",
                            "repo": "owner/repo",
                            "skipLfs": True,
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_github_skip_lfs_false(self):
        """githubソースでskipLfs: falseが有効（v2.1.153以降）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "github",
                            "repo": "owner/repo",
                            "skipLfs": False,
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_github_skip_lfs_invalid_type(self):
        """githubソースでskipLfsが文字列（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "github",
                            "repo": "owner/repo",
                            "skipLfs": "true",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("skipLfs" in e and "boolean" in e for e in result.errors)

    def test_plugin_source_url_skip_lfs_true(self):
        """urlソースでskipLfs: trueが有効（v2.1.153以降）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "url",
                            "url": "https://gitlab.com/team/plugin.git",
                            "skipLfs": True,
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_url_skip_lfs_invalid_type(self):
        """urlソースでskipLfsが数値（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "url",
                            "url": "https://gitlab.com/team/plugin.git",
                            "skipLfs": 1,
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("skipLfs" in e and "boolean" in e for e in result.errors)

    def test_plugin_source_url_headers_helper_valid(self):
        """urlソースでheadersHelperが文字列なら有効（v2.1.238以降）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "url",
                            "url": "https://gitlab.com/team/plugin.git",
                            "headersHelper": "./scripts/get-auth-headers.sh",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_url_headers_helper_invalid_type(self):
        """urlソースでheadersHelperが文字列でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "url",
                            "url": "https://gitlab.com/team/plugin.git",
                            "headersHelper": 123,
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("headersHelper" in e and "文字列が必要" in e for e in result.errors)


class TestSourceTypeRequiredFields:
    """source_type別の必須サブフィールド検証のテスト"""

    def test_source_github_missing_repo(self):
        """source: githubでrepoが欠けている（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": {"source": "github"}}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.repo" in e and "必須" in e for e in result.errors)

    def test_source_github_repo_not_string(self):
        """source: githubでrepoが文字列でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": {"source": "github", "repo": 123}}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.repo" in e and "文字列が必要" in e for e in result.errors)

    def test_source_url_missing_url(self):
        """source: urlでurlが欠けている（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": {"source": "url"}}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.url" in e and "必須" in e for e in result.errors)

    def test_source_url_url_not_string(self):
        """source: urlでurlが文字列でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": {"source": "url", "url": 123}}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.url" in e and "文字列が必要" in e for e in result.errors)

    def test_plugin_source_npm(self):
        """source: npmが有効であることをテスト"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {"source": "npm", "package": "my-claude-plugin"},
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_npm_with_version_and_registry(self):
        """source: npmでversion・registryを指定しても有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "npm",
                            "package": "@company/my-claude-plugin",
                            "version": "1.2.3",
                            "registry": "https://registry.company.internal",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_source_npm_missing_package(self):
        """source: npmでpackageが欠けている（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": {"source": "npm"}}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.package" in e and "必須" in e for e in result.errors)

    def test_source_npm_package_not_string(self):
        """source: npmでpackageが文字列でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": {"source": "npm", "package": 123}}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.package" in e and "文字列が必要" in e for e in result.errors)

    def _npm_package_result(self, package):
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {"name": "plugin-one", "source": {"source": "npm", "package": package}}
                ],
            }
        )
        return validate_marketplace_json(Path("marketplace.json"), content)

    def test_source_npm_package_valid_forms(self):
        """レジストリのパッケージ名・バージョン付き・httpsのtarballリンクは有効"""
        for package in (
            "my-plugin",
            "@scope/my-plugin",
            "@scope/my-plugin@2.0.0",
            "https://npm.example.com/my-plugin-1.0.0.tgz",
            "https://gitlab.com/api/v4/projects/1/packages/npm/my-plugin-1.0.0.tgz",
        ):
            result = self._npm_package_result(package)
            assert not result.has_errors(), package
            assert not result.warnings, package

    def test_source_npm_package_refused_forms(self):
        """gitアドレス・フォルダ・file:・npm:エイリアス・owner/repo形式はエラー"""
        for package in (
            "git+https://github.com/owner/repo.git",
            "github:owner/repo",
            "file:plugin",
            "./plugin",
            "/abs/plugin",
            "npm:other-package",
            "owner/repo",
        ):
            result = self._npm_package_result(package)
            assert any("gitアドレス" in e for e in result.errors), package

    def test_source_npm_package_dotdot(self):
        """packageに '..' を含む場合はエラー"""
        result = self._npm_package_result("my..plugin")
        assert any("'..'" in e for e in result.errors)

    def test_source_npm_package_refused_tarball_host(self):
        """github.com等のtarballリンクはエラー"""
        result = self._npm_package_result(
            "https://github.com/owner/repo/releases/download/v1/plugin.tgz"
        )
        assert any("github.com上のtarball" in e for e in result.errors)

    def test_source_npm_package_http_tarball_warning(self):
        """httpのtarballリンクは警告"""
        result = self._npm_package_result("http://npm.example.com/my-plugin-1.0.0.tgz")
        assert not result.has_errors()
        assert any("http" in w for w in result.warnings)

    def test_source_git_subdir_missing_url(self):
        """source: git-subdirでurlが欠けている（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {"source": "git-subdir", "path": "packages/my-plugin"},
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.url" in e and "必須" in e for e in result.errors)

    def test_source_git_subdir_missing_path(self):
        """source: git-subdirでpathが欠けている（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "git-subdir",
                            "url": "https://github.com/owner/monorepo.git",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.path" in e and "必須" in e for e in result.errors)

    def test_source_git_subdir_missing_both(self):
        """source: git-subdirでurl・pathの両方が欠けている（両方エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": {"source": "git-subdir"}}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.url" in e and "必須" in e for e in result.errors)
        assert any("source.path" in e and "必須" in e for e in result.errors)

    def test_source_git_subdir_url_not_string(self):
        """source: git-subdirでurlが文字列でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "git-subdir",
                            "url": 123,
                            "path": "packages/my-plugin",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.url" in e and "文字列が必要" in e for e in result.errors)

    def test_source_git_subdir_path_not_string(self):
        """source: git-subdirでpathが文字列でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "git-subdir",
                            "url": "https://github.com/owner/monorepo.git",
                            "path": 123,
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.path" in e and "文字列が必要" in e for e in result.errors)

    def test_plugin_source_archive(self):
        """source: archiveが有効であることをテスト"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "archive",
                            "url": "https://artifacts.example.com/my-plugin.zip",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_archive_with_sha256(self):
        """source: archiveでsha256ピン留めが有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "archive",
                            "url": "https://artifacts.example.com/my-plugin.zip",
                            "sha256": "65b29a9fd3ff6a671e185d4deaeb5c42afb57ec1dd86f334b92f2e374f4344b5",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_source_archive_missing_url(self):
        """source: archiveでurlが欠けている（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": {"source": "archive"}}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.url" in e and "必須" in e for e in result.errors)

    def test_source_archive_url_not_string(self):
        """source: archiveでurlが文字列でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": {"source": "archive", "url": 123}}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.url" in e and "文字列が必要" in e for e in result.errors)

    def test_source_archive_sha256_not_string(self):
        """source: archiveでsha256が文字列でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "archive",
                            "url": "https://artifacts.example.com/my-plugin.zip",
                            "sha256": 123,
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.sha256" in e and "文字列が必要" in e for e in result.errors)

    def test_source_archive_sha256_invalid_format(self):
        """source: archiveでsha256が16進数64文字でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "archive",
                            "url": "https://artifacts.example.com/my-plugin.zip",
                            "sha256": "not-a-valid-digest",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.sha256" in e and "16進数64文字" in e for e in result.errors)

    def test_source_archive_sha256_uppercase_valid(self):
        """source: archiveでsha256が大文字16進数64文字でも有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "archive",
                            "url": "https://artifacts.example.com/my-plugin.zip",
                            "sha256": "65B29A9FD3FF6A671E185D4DEAEB5C42AFB57EC1DD86F334B92F2E374F4344B5",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_settings_no_extra_fields_required(self):
        """source: settingsは追加フィールドなしで有効（回帰確認）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": {"source": "settings"}}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()


class TestRenames:
    """marketplace.json の renames フィールドのテスト（v2.1.193以降）"""

    def test_renames_valid(self):
        """有効な renames フィールド"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "renames": {
                    "old-plugin-name": "new-plugin-name",
                    "another-old-name": "another-new-name",
                },
                "plugins": [{"name": "new-plugin-name", "source": "./plugins/new-plugin-name"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_renames_single_entry(self):
        """renames フィールドに1エントリ"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "renames": {"old-name": "new-name"},
                "plugins": [{"name": "new-name", "source": "./plugins/new-name"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_renames_empty_object(self):
        """renames が空オブジェクト（有効）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "renames": {},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_renames_absent(self):
        """renames フィールドがない（省略可能）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_renames_not_object(self):
        """renames がオブジェクトでない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "renames": ["old-name", "new-name"],
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("renames" in e and "オブジェクト" in e for e in result.errors)

    def test_renames_value_not_string(self):
        """renames の値が文字列でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "renames": {"old-name": 123},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("renames" in e and "文字列が必要" in e for e in result.errors)

    def test_renames_key_not_kebab_case(self):
        """renames のキーが kebab-case でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "renames": {"OldPluginName": "new-plugin-name"},
                "plugins": [{"name": "new-plugin-name", "source": "./plugins/new-plugin-name"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("renames" in e and "kebab-case" in e for e in result.errors)

    def test_renames_value_not_kebab_case(self):
        """renames の値が kebab-case でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "renames": {"old-plugin-name": "NewPluginName"},
                "plugins": [{"name": "plugin-one", "source": "./plugins/plugin-one"}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("renames" in e and "kebab-case" in e for e in result.errors)


class TestCommandSource:
    """source: command のテスト"""

    def test_plugin_source_command_minimal(self):
        """commandソースが最小構成で有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {"source": "command", "command": "my-ide-tool print-dir"},
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_plugin_source_command_with_timeout_and_mode(self):
        """commandソースでtimeout・modeを指定しても有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "command",
                            "command": "my-ide-tool print-dir",
                            "timeout": 30,
                            "mode": "link",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def _command_source(self, command):
        """commandソース1件だけを持つmarketplace.jsonを組み立てる"""
        return json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {"source": "command", "command": command},
                    }
                ],
            }
        )

    def test_command_at_max_length(self):
        """commandが500文字ちょうどなら有効（境界値）"""
        content = self._command_source("e" * 500)
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_command_too_long(self):
        """commandが500文字を超える（エラー）"""
        content = self._command_source("e" * 501)
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("500文字以内" in e for e in result.errors)

    def test_command_non_ascii(self):
        """commandに印字可能なASCII以外が含まれる（エラー）"""
        content = self._command_source("my-ide-tool ディレクトリ表示")
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("印字可能なASCII文字" in e for e in result.errors)

    def test_command_control_character(self):
        """commandに制御文字（タブ）が含まれる（エラー）"""
        content = self._command_source("my-ide-tool\tprint-dir")
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("印字可能なASCII文字" in e for e in result.errors)

    def test_command_four_consecutive_spaces(self):
        """commandに4個連続する空白が含まれる（エラー）"""
        content = self._command_source("my-ide-tool    print-dir")
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("4個以上連続する空白" in e for e in result.errors)

    def test_command_three_consecutive_spaces(self):
        """commandの3個連続する空白は許容される（境界値）"""
        content = self._command_source("my-ide-tool   print-dir")
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_command_non_string_skips_content_checks(self):
        """commandが文字列でない場合は型エラーのみで内容チェックは行わない"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {"source": "command", "command": 123},
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("文字列が必要" in e for e in result.errors)
        assert not any("印字可能なASCII文字" in e for e in result.errors)

    def test_source_command_missing_command(self):
        """source: commandでcommandが欠けている（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [{"name": "plugin-one", "source": {"source": "command"}}],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.command" in e and "必須" in e for e in result.errors)

    def test_source_command_command_not_string(self):
        """source: commandでcommandが文字列でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {"name": "plugin-one", "source": {"source": "command", "command": 123}}
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.command" in e and "文字列が必要" in e for e in result.errors)

    def test_source_command_timeout_not_int(self):
        """commandソースでtimeoutが整数でない（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "command",
                            "command": "my-ide-tool print-dir",
                            "timeout": "30",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.timeout" in e and "整数が必要" in e for e in result.errors)

    def test_source_command_timeout_bool_error(self):
        """commandソースでtimeoutがbool（エラー、bool is int対策の確認）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "command",
                            "command": "my-ide-tool print-dir",
                            "timeout": True,
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.timeout" in e and "整数が必要" in e for e in result.errors)

    def test_source_command_timeout_zero_error(self):
        """commandソースでtimeoutが0（範囲外エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "command",
                            "command": "my-ide-tool print-dir",
                            "timeout": 0,
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.timeout" in e and "範囲" in e for e in result.errors)

    def test_source_command_timeout_over_max_error(self):
        """commandソースでtimeoutが600超過（範囲外エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "command",
                            "command": "my-ide-tool print-dir",
                            "timeout": 601,
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.timeout" in e and "範囲" in e for e in result.errors)

    def test_source_command_mode_invalid(self):
        """commandソースでmodeが無効な値（エラー）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "command",
                            "command": "my-ide-tool print-dir",
                            "mode": "invalid-mode",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.mode" in e and "無効な値" in e for e in result.errors)

    def test_source_command_mode_copy(self):
        """commandソースでmode: copyが有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "command",
                            "command": "my-ide-tool print-dir",
                            "mode": "copy",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()


class TestEntryHooks:
    """プラグインエントリの hooks フィールドのテスト"""

    @staticmethod
    def _validate(hooks):
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {"name": "plugin-one", "source": "./plugins/plugin-one", "hooks": hooks}
                ],
            }
        )
        return validate_marketplace_json(Path("marketplace.json"), content)

    def test_inline_object_is_valid(self):
        """インラインオブジェクトは警告なし"""
        result = self._validate({"PreToolUse": [{"matcher": "Bash", "hooks": []}]})
        assert not result.has_errors()
        assert not result.warnings

    def test_file_path_warns(self):
        """ファイルパスは警告"""
        result = self._validate("./hooks/hooks.json")
        assert not result.has_errors()
        assert any("plugins[0].hooks" in w for w in result.warnings)

    def test_array_warns(self):
        """配列は警告"""
        result = self._validate(["./hooks/hooks.json"])
        assert not result.has_errors()
        assert any("plugins[0].hooks" in w for w in result.warnings)


class TestDefaultEnabled:
    """プラグインエントリの defaultEnabled フィールドのテスト（v2.1.154以降）"""

    def test_default_enabled_false(self):
        """defaultEnabled: false は有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": "./plugins/plugin-one",
                        "defaultEnabled": False,
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_default_enabled_true(self):
        """defaultEnabled: true は有効"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {"name": "plugin-one", "source": "./plugins/plugin-one", "defaultEnabled": True}
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()

    def test_default_enabled_string_error(self):
        """defaultEnabled に文字列を指定するとエラー"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": "./plugins/plugin-one",
                        "defaultEnabled": "false",
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("defaultEnabled" in e and "ブール値" in e for e in result.errors)

    def test_default_enabled_number_error(self):
        """defaultEnabled に数値を指定するとエラー"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {"name": "plugin-one", "source": "./plugins/plugin-one", "defaultEnabled": 0}
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("defaultEnabled" in e and "ブール値" in e for e in result.errors)

    def test_source_archive_sha256_trailing_newline(self):
        """sha256の末尾に改行が付く場合はエラー（fullmatchで照合）"""
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": {
                            "source": "archive",
                            "url": "https://artifacts.example.com/my-plugin.zip",
                            "sha256": "65b29a9fd3ff6a671e185d4deaeb5c42afb57ec1dd86f334b92f2e374f4344b5\n",
                        },
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert result.has_errors()
        assert any("source.sha256" in e and "16進数64文字" in e for e in result.errors)


class TestListingFieldsInMarketplaceEntry:
    """掲載用フィールドをマーケットプレイスのエントリに書いた場合の警告"""

    def test_listing_field_in_entry_warns(self):
        content = json.dumps(
            {
                "name": "my-marketplace",
                "owner": {"name": "Team Name"},
                "plugins": [
                    {
                        "name": "plugin-one",
                        "source": "./plugins/plugin-one",
                        "supportUrl": "https://example.com/support",
                    }
                ],
            }
        )
        result = validate_marketplace_json(Path("marketplace.json"), content)
        assert not result.has_errors()
        assert any("supportUrl" in w and "plugin.json" in w for w in result.warnings)

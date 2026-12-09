"""
slash_command.py のテスト
"""

from pathlib import Path
from textwrap import dedent

from scripts.validators.slash_command import validate_slash_command


class TestValidateSlashCommand:
    """スラッシュコマンド検証のテスト"""

    def test_valid_command(self):
        content = dedent("""
            ---
            description: テストコマンド
            allowed-tools: Bash(git add:*)
            ---
            コマンド本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert len(result.warnings) == 0

    def test_missing_description_with_body(self):
        content = dedent("""
            ---
            allowed-tools: Read(*)
            ---
            本文があるのでデフォルトが使われる
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert len(result.warnings) == 1
        assert "description" in result.warnings[0]

    def test_missing_description_empty_body(self):
        content = dedent("""
            ---
            allowed-tools: Read(*)
            ---
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert result.has_errors()
        assert "description" in result.errors[0]

    def test_broad_bash_wildcard(self):
        content = dedent("""
            ---
            description: テスト
            allowed-tools: Bash(*)
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert len(result.warnings) == 1
        assert "Bash(*)" in result.warnings[0]

    def test_dangerous_command_without_disable(self):
        content = dedent("""
            ---
            description: 本番デプロイ
            ---
            deployコマンドを実行
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert any("disable-model-invocation" in w for w in result.warnings)

    def test_dangerous_command_with_disable(self):
        content = dedent("""
            ---
            description: 本番デプロイ
            disable-model-invocation: true
            ---
            deployコマンドを実行
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert not any("disable-model-invocation" in w for w in result.warnings)

    def test_invalid_model(self):
        content = dedent("""
            ---
            description: テスト
            model: invalid-model
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert any("model" in w for w in result.warnings)

    def test_valid_short_models(self):
        """短縮形のmodelが受け入れられることを確認"""
        for model in ["sonnet", "opus", "haiku"]:
            content = dedent(f"""
                ---
                description: テスト
                model: {model}
                ---
                本文
            """).strip()
            result = validate_slash_command(Path("test.md"), content)
            assert not result.has_errors(), f"model={model} でエラーが発生"
            assert not any("model" in w for w in result.warnings), f"model={model} で警告が発生"

    def test_inherit_not_allowed(self):
        """スラッシュコマンドではinheritは使用不可"""
        content = dedent("""
            ---
            description: テスト
            model: inherit
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert any("model" in w for w in result.warnings)

    def test_full_model_id_not_allowed(self):
        """完全なモデルIDは警告される"""
        content = dedent("""
            ---
            description: テスト
            model: claude-3-5-haiku-20241022
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert any("model" in w for w in result.warnings)

    def test_yaml_warning_nested(self):
        """YAMLのネスト構文で警告が出ることを確認"""
        content = dedent("""
            ---
            description: テスト
            options:
              key: value
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert any("ネスト" in w for w in result.warnings)

    def test_disable_dangerous_operation_warning(self):
        """validator-disableコメントでdangerous-operation警告をスキップ"""
        content = dedent("""
            ---
            description: API作成
            ---

            <!-- validator-disable dangerous-operation -->

            本番環境へdeployを実行します
        """).strip()
        result = validate_slash_command(Path("api.md"), content)
        assert not result.has_errors()
        # deployキーワードがあるが、スキップコメントにより警告なし
        assert not any("disable-model-invocation" in w for w in result.warnings)

    def test_dangerous_operation_warning_not_skipped_without_comment(self):
        """スキップコメントがなければ警告が出ることを確認"""
        content = dedent("""
            ---
            description: API作成
            ---

            本番環境へdeployを実行します
        """).strip()
        result = validate_slash_command(Path("api.md"), content)
        assert not result.has_errors()
        # スキップコメントがないので警告が出る
        assert any("disable-model-invocation" in w for w in result.warnings)

    def test_dangerous_keyword_word_boundary_dropdown_no_warning(self):
        """'drop'が'dropdown'の部分文字列である場合は警告が出ないことを確認（単語境界チェック）"""
        content = dedent("""
            ---
            description: UIコンポーネント
            ---

            dropdown選択肢を追加する機能
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert not any("disable-model-invocation" in w for w in result.warnings)

    def test_dangerous_keyword_word_boundary_reproduction_no_warning(self):
        """'production'が'reproduction'の部分文字列である場合は警告が出ないことを確認（単語境界チェック）"""
        content = dedent("""
            ---
            description: 画像処理
            ---

            画像のreproductionを行う
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert not any("disable-model-invocation" in w for w in result.warnings)

    def test_dangerous_keyword_word_boundary_deployment_no_warning(self):
        """'deploy'が'deployment'の部分文字列である場合は警告が出ないことを確認（単語境界チェック）"""
        content = dedent("""
            ---
            description: パイプライン整備
            ---

            deploymentパイプラインを整備する
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert not any("disable-model-invocation" in w for w in result.warnings)

    def test_dangerous_keyword_snake_case_delete_detected(self):
        """'delete_all_records'のようなスネークケース複合語は
        アンダースコアを単語構成文字から除外しているため検知されることを確認"""
        content = dedent("""
            ---
            description: 危険なコマンド
            ---

            delete_all_recordsを実行する
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert any("disable-model-invocation" in w for w in result.warnings)

    def test_dangerous_keyword_snake_case_production_detected(self):
        """'production_env'のようなスネークケース複合語が検知されることを確認"""
        content = dedent("""
            ---
            description: 環境変数
            ---

            production_envを設定する
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert any("disable-model-invocation" in w for w in result.warnings)

    def test_dangerous_keyword_verb_form_deletes_detected(self):
        """'Deletes'のような三人称単数の活用形が検知されることを確認
        （単語境界厳格化による活用形の検知漏れ回帰の修正確認）"""
        content = dedent("""
            ---
            description: レコード削除
            ---

            Deletes all user records
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert any("disable-model-invocation" in w for w in result.warnings)

    def test_dangerous_keyword_verb_form_deploys_detected(self):
        """'Deploys'のような三人称単数の活用形が検知されることを確認"""
        content = dedent("""
            ---
            description: デプロイコマンド
            ---

            Deploys the app to staging
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert any("disable-model-invocation" in w for w in result.warnings)

    def test_dangerous_keyword_verb_form_deleted_detected(self):
        """'Deleted'のような過去形の活用形が検知されることを確認"""
        content = dedent("""
            ---
            description: バックアップ削除
            ---

            Deleted the old backup
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert any("disable-model-invocation" in w for w in result.warnings)

    def test_dangerous_keyword_verb_form_deploying_detected(self):
        """'Deploying'のような進行形の活用形が検知されることを確認"""
        content = dedent("""
            ---
            description: デプロイ中
            ---

            Deploying the new version
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert any("disable-model-invocation" in w for w in result.warnings)

    def test_dangerous_keyword_drop_past_tense_detected(self):
        """'dropped'のような子音重複を伴う活用形が検知されることを確認
        （drop固有の追加サフィックスパターンによる回帰修正確認）"""
        content = dedent("""
            ---
            description: テーブル削除
            ---

            dropped the table
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert any("disable-model-invocation" in w for w in result.warnings)

    def test_dangerous_keyword_drop_gerund_detected(self):
        """'dropping'のような子音重複を伴う進行形が検知されることを確認"""
        content = dedent("""
            ---
            description: インデックス削除
            ---

            dropping the index
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert any("disable-model-invocation" in w for w in result.warnings)

    def test_disable_broad_bash_wildcard_warning(self):
        """validator-disableコメントでbroad-bash-wildcard警告をスキップ"""
        content = dedent("""
            ---
            description: テスト
            allowed-tools: Bash(*)
            ---

            <!-- validator-disable broad-bash-wildcard -->

            任意のコマンドを実行
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert not any("Bash(*)" in w for w in result.warnings)

    def test_valid_context_fork(self):
        """context: forkが有効であることを確認"""
        content = dedent("""
            ---
            description: テストコマンド
            context: fork
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()

    def test_invalid_context(self):
        """無効なcontext値でエラーが出ることを確認"""
        content = dedent("""
            ---
            description: テストコマンド
            context: invalid
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert result.has_errors()
        assert any("context" in e for e in result.errors)

    def test_context_main_invalid(self):
        """context: mainは無効（forkのみサポート）"""
        content = dedent("""
            ---
            description: テストコマンド
            context: main
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert result.has_errors()
        assert any("context" in e and "fork" in e for e in result.errors)

    def test_agent_valid(self):
        """agentが空でない文字列であることを確認"""
        content = dedent("""
            ---
            description: テストコマンド
            agent: my-agent
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()

    def test_agent_empty_error(self):
        """agentが空の場合エラー"""
        content = dedent("""
            ---
            description: テストコマンド
            agent:
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert result.has_errors()
        assert any("agent" in e for e in result.errors)

    def test_allowed_tools_list_format(self):
        """allowed-toolsがリスト形式で指定できることを確認"""
        content = dedent("""
            ---
            description: テストコマンド
            allowed-tools:
              - Read
              - Write
              - Bash(git:*)
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()

    def test_allowed_tools_list_bash_wildcard_warning(self):
        """allowed-toolsリスト形式でBash(*)警告が出ることを確認"""
        content = dedent("""
            ---
            description: テストコマンド
            allowed-tools:
              - Read
              - Bash(*)
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert any("Bash(*)" in w for w in result.warnings)

    def test_allowed_tools_param_value_syntax(self):
        """Tool(param:value)構文がallowed-toolsで受け入れられることを確認（v2.1.178以降）"""
        content = dedent("""
            ---
            description: テストコマンド
            allowed-tools:
              - Agent(model:sonnet)
              - Bash(git:*)
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert not any("Agent(model:sonnet)" in w for w in result.warnings)

    def test_disallowed_tools_param_value_syntax(self):
        """Tool(param:value)構文がdisallowed-toolsで受け入れられることを確認（v2.1.178以降）"""
        content = dedent("""
            ---
            description: テストコマンド
            disallowed-tools:
              - Agent(model:opus)
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()

    def test_allowed_tools_trailing_text_after_paren_warning(self):
        """閉じ括弧の後に余分な文字列があるパターンで警告が出ることを確認"""
        content = dedent("""
            ---
            description: テストコマンド
            allowed-tools: Bash(ls) x
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert any("Bash(ls) x" in w for w in result.warnings)

    def test_disallowed_tools_trailing_text_after_paren_warning(self):
        """disallowed-toolsでも閉じ括弧の後に余分な文字列があるパターンを検出することを確認"""
        content = dedent("""
            ---
            description: テストコマンド
            disallowed-tools: Bash(ls) x
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert any("Bash(ls) x" in w for w in result.warnings)

    def test_allowed_tools_trailing_text_warning_disabled(self):
        """validator-disableコメントでtrailing-text-after-paren警告を無効化できることを確認"""
        content = dedent("""
            ---
            description: テストコマンド
            allowed-tools: Bash(ls) x
            ---
            <!-- validator-disable trailing-text-after-paren -->
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not any("Bash(ls) x" in w for w in result.warnings)

    def test_valid_effort_low(self):
        """effort: lowが有効であることを確認（v2.1.80以降）"""
        content = dedent("""
            ---
            description: テストコマンド
            effort: low
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert not any("effort" in w for w in result.warnings)

    def test_valid_effort_medium(self):
        """effort: mediumが有効であることを確認（v2.1.80以降）"""
        content = dedent("""
            ---
            description: テストコマンド
            effort: medium
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert not any("effort" in w for w in result.warnings)

    def test_valid_effort_high(self):
        """effort: highが有効であることを確認（v2.1.80以降）"""
        content = dedent("""
            ---
            description: テストコマンド
            effort: high
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert not any("effort" in w for w in result.warnings)

    def test_valid_effort_xhigh(self):
        """effort: xhighが有効であることを確認（v2.1.111以降、Opus 4.7専用）"""
        content = dedent("""
            ---
            description: テストコマンド
            effort: xhigh
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert not any("effort" in w for w in result.warnings)

    def test_valid_effort_max(self):
        """effort: maxが有効であることを確認（v2.1.80以降）"""
        content = dedent("""
            ---
            description: テストコマンド
            effort: max
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert not any("effort" in w for w in result.warnings)

    def test_invalid_effort_normal(self):
        """effort: normalは無効（公式仕様に存在しない値、v2.1.120時点）"""
        content = dedent("""
            ---
            description: テストコマンド
            effort: normal
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert any("effort" in w for w in result.warnings)

    def test_valid_argument_hint(self):
        """argument-hintが文字列で指定できることを確認"""
        content = dedent("""
            ---
            description: テストコマンド
            argument-hint: "[message]"
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert not any("argument-hint" in w for w in result.warnings)

    def test_argument_hint_empty_warning(self):
        """argument-hintが空の場合に警告"""
        content = dedent("""
            ---
            description: テストコマンド
            argument-hint:
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert any("argument-hint" in w for w in result.warnings)

    def test_invalid_effort(self):
        """無効なeffort値で警告が出ることを確認（v2.1.80以降）"""
        content = dedent("""
            ---
            description: テストコマンド
            effort: ultra
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert any("effort" in w for w in result.warnings)

    def test_description_yaml_bool_keyword_on(self):
        """descriptionに'on'がYAMLブール値キーワードとして警告される"""
        content = dedent("""
            ---
            description: on
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert any("YAML" in w or "ブール" in w for w in result.warnings)

    def test_description_yaml_bool_keyword_off(self):
        """descriptionに'off'がYAMLブール値キーワードとして警告される"""
        content = dedent("""
            ---
            description: off
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert any("YAML" in w or "ブール" in w for w in result.warnings)

    def test_description_yaml_bool_keyword_yes(self):
        """descriptionに'yes'がYAMLブール値キーワードとして警告される"""
        content = dedent("""
            ---
            description: yes
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert any("YAML" in w or "ブール" in w for w in result.warnings)

    def test_description_yaml_bool_keyword_quoted(self):
        """descriptionに'on'を引用符で囲めば警告されない"""
        content = dedent("""
            ---
            description: "on"
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not any("ブール" in w for w in result.warnings)

    def test_description_yaml_bool_true_warns(self):
        """descriptionにtrue（引用符なし）が使われた場合に警告される"""
        content = dedent("""
            ---
            description: true
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert any("YAML" in w or "ブール" in w for w in result.warnings)

    def test_name_yaml_bool_keyword_warns(self):
        """nameにYAMLブール値キーワードが使われた場合に警告される"""
        content = dedent("""
            ---
            description: テストコマンド
            name: on
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert any("name" in w and "ブール" in w for w in result.warnings)

    def test_name_yaml_bool_keyword_quoted_no_warn(self):
        """nameに引用符付きYAMLブール値キーワードが使われた場合は警告されない"""
        content = dedent("""
            ---
            description: テストコマンド
            name: "on"
            ---
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not any("name" in w and "ブール" in w for w in result.warnings)

    def test_no_frontmatter_no_bool_warning(self):
        """frontmatterがない（`---`で始まらない）場合はブール値警告が出ないことを確認"""
        content = "description: on\n本文のみ"
        result = validate_slash_command(Path("test.md"), content)
        assert not any("ブール" in w for w in result.warnings)

    def test_unclosed_frontmatter_no_bool_warning(self):
        """frontmatterの閉じ`---`がない場合はブール値警告が出ないことを確認"""
        content = dedent("""
            ---
            description: on
            name: off
            本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not any("ブール" in w for w in result.warnings)

    def test_disallowed_tools_list(self):
        """disallowed-toolsがリスト形式で指定できることを確認（v2.1.152以降）"""
        content = dedent("""
            ---
            description: テストコマンド
            disallowed-tools:
              - Agent
              - WebSearch
            ---
            コマンド本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert len(result.warnings) == 0

    def test_disallowed_tools_string(self):
        """disallowed-toolsが文字列形式で指定できることを確認（v2.1.152以降）"""
        content = dedent("""
            ---
            description: テストコマンド
            disallowed-tools: Agent, WebSearch
            ---
            コマンド本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()
        assert len(result.warnings) == 0

    def test_allow_simple_tool_name_valid(self):
        """allowに単純なツール名（グロブなし）は有効（v2.1.166以降）"""
        content = dedent("""
            ---
            description: テストコマンド
            allow:
              - Bash
              - Read
            ---
            コマンド本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()

    def test_ask_content_pattern_valid(self):
        """askにコンテンツパターン（括弧あり）は有効（v2.1.166以降）"""
        content = dedent("""
            ---
            description: テストコマンド
            ask:
              - Bash(rm *)
              - Bash(dd *)
            ---
            コマンド本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert not result.has_errors()

    def test_allow_non_mcp_glob_tool_name_error(self):
        """allowのツール名位置に非MCPグロブはエラー（v2.1.166以降）"""
        content = dedent("""
            ---
            description: テストコマンド
            allow:
              - Bash*
            ---
            コマンド本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert result.has_errors()
        assert any("allow" in e and "グロブ" in e for e in result.errors)

    def test_allow_wildcard_all_error(self):
        """allowに'*'（全ツールワイルドカード）はエラー（v2.1.166以降）"""
        content = dedent("""
            ---
            description: テストコマンド
            allow:
              - "*"
            ---
            コマンド本文
        """).strip()
        result = validate_slash_command(Path("test.md"), content)
        assert result.has_errors()
        assert any("allow" in e and "グロブ" in e for e in result.errors)


class TestCommandNameChars:
    """コマンドのファイル名・フォルダ名・nameに使用できない文字のテスト"""

    CONTENT = "---\ndescription: テスト用のコマンド\n---\n本文"

    def test_valid_names(self):
        content = "---\nname: safe-name\ndescription: テスト用のコマンド\n---\n本文"
        result = validate_slash_command(Path("plugins/p/commands/sub/deploy.md"), content)
        assert not result.has_errors()

    def test_file_name_with_angle_bracket(self):
        result = validate_slash_command(Path("plugins/p/commands/bad<name>.md"), self.CONTENT)
        assert any("ファイル名" in e and "U+003C" in e for e in result.errors)

    def test_folder_name_with_blank_like_char(self):
        """空白に見える文字（U+3164）を含むフォルダ名はエラー"""
        result = validate_slash_command(Path("plugins/p/commands/a\u3164b/run.md"), self.CONTENT)
        assert any("フォルダ名" in e and "U+3164" in e for e in result.errors)

    def test_name_with_non_ascii_space(self):
        """通常の半角スペース以外の空白を含む name はエラー"""
        content = "---\nname: my\u3000command\ndescription: テスト用のコマンド\n---\n本文"
        result = validate_slash_command(Path("commands/run.md"), content)
        assert any("name" in e and "U+3000" in e for e in result.errors)

    def test_file_name_with_control_char_reports_once(self):
        """同じ文字が複数回現れてもコードは1回だけ表示する"""
        result = validate_slash_command(Path("a\u0007b\u0007.md"), self.CONTENT)
        errors = [e for e in result.errors if "U+0007" in e]
        assert len(errors) == 1
        assert errors[0].count("U+0007") == 1


class TestFrontmatterSizeLimit:
    """frontmatter 64 KB 上限のテスト"""

    def test_oversized_frontmatter_is_error(self):
        content = "---\ndescription: " + "a" * 70000 + "\n---\n本文"
        result = validate_slash_command(Path("cmd.md"), content)
        assert any("64 KB" in e for e in result.errors)

    def test_normal_frontmatter_has_no_size_error(self):
        content = "---\ndescription: 説明\n---\n本文"
        result = validate_slash_command(Path("cmd.md"), content)
        assert not any("64 KB" in e for e in result.errors)

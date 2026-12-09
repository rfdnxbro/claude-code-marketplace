"""
共通ユーティリティ: ValidationResult と parse_frontmatter
"""

import json
import re
import unicodedata
from pathlib import Path
from typing import Any

# kebab-case検証用の正規表現（プリコンパイル）
# 照合には fullmatch を使う。match だと `$` が末尾改行の直前にもマッチするため
# "my-plugin\n" のような制御文字付きの名前を通してしまう
KEBAB_CASE_PATTERN = re.compile(r"[a-z0-9]+(-[a-z0-9]+)*")

# 警告スキップコメントの正規表現
# 形式: <!-- validator-disable warning-id -->
DISABLE_PATTERN = re.compile(r"<!--\s*validator-disable\s+([\w-]+)\s*-->")

# 警告ID定数
WARNING_DANGEROUS_OPERATION = "dangerous-operation"
WARNING_BROAD_BASH_WILDCARD = "broad-bash-wildcard"
WARNING_UNSCOPED_PATH_TOOL = "unscoped-path-tool"
WARNING_TRAILING_TEXT_AFTER_PAREN = "trailing-text-after-paren"

# allowed-toolsで `Tool(path)` 形式のパス指定を書いてもパス単位の絞り込みが
# 機能しないツール。代わりにEdit(path)やRead(path)を使う必要がある。
UNSCOPED_PATH_TOOLS = ("Write", "NotebookEdit", "Glob")
_UNSCOPED_PATH_TOOL_PATTERN = re.compile(r"\b(" + "|".join(UNSCOPED_PATH_TOOLS) + r")\(")

# ブール値として有効な文字列表現（true/false に加え、大文字小文字区別なしで許可）
BOOLEAN_LIKE_STRINGS = {"true", "false", "yes", "no", "on", "off", "1", "0"}


class ValidationResult:
    """検証結果を管理するクラス"""

    def __init__(self):
        self.errors: list[str] = []
        self.warnings: list[str] = []

    def add_error(self, message: str):
        self.errors.append(message)

    def add_warning(self, message: str):
        self.warnings.append(message)

    def has_errors(self) -> bool:
        return bool(self.errors)

    def to_message(self) -> str:
        lines = []
        if self.errors:
            lines.append("❌ エラー:")
            for e in self.errors:
                lines.append(f"  - {e}")
        if self.warnings:
            lines.append("⚠️ 警告:")
            for w in self.warnings:
                lines.append(f"  - {w}")
        return "\n".join(lines)


def _strip_quotes(value: str) -> str:
    """文字列からクォート（'または"）を除去する"""
    if len(value) >= 2:
        if (value[0] == '"' and value[-1] == '"') or (value[0] == "'" and value[-1] == "'"):
            return value[1:-1]
    return value


def _strip_inline_comment(value: str) -> str:
    """値の末尾に付いたインラインコメント（半角スペース+シャープ記号）を除去する"""
    value = value.strip()
    if not value:
        return value

    if value[0] in ('"', "'"):
        quote = value[0]
        close_idx = value.find(quote, 1)
        if close_idx == -1:
            # 閉じクォートが見つからない場合は値全体をそのまま返す
            return value
        # 閉じクォート後に本当のインラインコメント（半角スペース+シャープ記号）が
        # 続く場合のみコメントとして切り詰める（非クォート値の規約と統一する。
        # 例: "text"#anchor のようにスペースなしで#が続く場合はコメット扱いしない）
        if " #" not in value[close_idx + 1 :]:
            return value
        return value[: close_idx + 1]

    if value.startswith("#"):
        # 値全体がコメントだったケース
        return ""

    # 非クォート値の途中に埋め込まれたクォート文字列（例: Bash(git commit -m "chore: update #123")）
    # の中の#をコメントとして誤除去しないよう、クォート区間をスキップしながら走査する
    in_quote: str | None = None
    i = 0
    while i < len(value) - 1:
        ch = value[i]
        if in_quote:
            if ch == in_quote:
                in_quote = None
        elif ch in ('"', "'"):
            in_quote = ch
        elif ch == " " and value[i + 1] == "#":
            return value[:i].rstrip()
        i += 1
    return value


def _convert_yaml_value(value: str) -> Any:
    """YAML値を適切なPython型に変換する"""
    unquoted = _strip_quotes(value)
    if unquoted != value:
        return unquoted
    if value.lower() == "true":
        return True
    if value.lower() == "false":
        return False
    if value.isdigit():
        return int(value)
    return value


def _find_frontmatter_boundary(lines: list[str]) -> int:
    """フロントマターの終了行インデックスを返す。見つからなければ-1"""
    for i, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            return i
    return -1


class _FrontmatterParser:
    """簡易YAMLフロントマターパーサー（PyYAMLを使わない）"""

    def __init__(self):
        self.frontmatter: dict[str, Any] = {}
        self.warnings: list[str] = []
        self._list_key: str | None = None
        self._list_items: list[str] = []

    def _save_pending_list(self):
        """収集中のリストを保存する"""
        if self._list_key:
            self.frontmatter[self._list_key] = self._list_items if self._list_items else ""
            self._list_key = None
            self._list_items = []

    def _handle_list_item(self, stripped: str):
        """リストアイテムを処理する"""
        if not self._list_key:
            self.warnings.append("リスト/配列はキーの後に続く必要があります")
            return
        item = "" if stripped == "-" else _strip_quotes(_strip_inline_comment(stripped[2:].strip()))
        self._list_items.append(item)

    def _handle_key_value(self, line: str):
        """キー: 値の行を処理する"""
        self._save_pending_list()
        key, value = line.split(":", 1)
        key = key.strip()
        value = _strip_inline_comment(value.strip())

        if not value:
            self._list_key = key
            self._list_items = []
        else:
            self.frontmatter[key] = _convert_yaml_value(value)

    def parse_line(self, line: str):
        """1行を解析する"""
        stripped = line.strip()
        if not stripped or stripped.startswith("#"):
            return

        if stripped in ("|", ">") or stripped.endswith("|") or stripped.endswith(">"):
            self.warnings.append("複数行の値（|, >）はサポートされていません")
            self._save_pending_list()
            return

        if stripped.startswith("- ") or stripped == "-":
            self._handle_list_item(stripped)
            return

        if line.startswith("  ") and ":" in line:
            self.warnings.append("ネストされたオブジェクトはサポートされていません")
            self._save_pending_list()
            return

        if ":" in line:
            self._handle_key_value(line)

    def finalize(self):
        """解析を完了し、残りのリストを保存する"""
        self._save_pending_list()


def parse_frontmatter(content: str) -> tuple[dict[str, Any], str, list[str]]:
    """
    YAMLフロントマターを解析する

    サポートする機能:
    - 単純なキー: 値
    - リスト/配列（YAML形式とカンマ区切り）

    制限事項（サポートしていない機能）:
    - 複数行の値（|, >）
    - ネストされたオブジェクト

    Returns:
        tuple: (frontmatter辞書, 本文, 警告リスト)
    """
    if not content.startswith("---"):
        return {}, content, []

    lines = content.split("\n")
    end_idx = _find_frontmatter_boundary(lines)
    if end_idx == -1:
        return {}, content, []

    body = "\n".join(lines[end_idx + 1 :])
    parser = _FrontmatterParser()
    for line in lines[1:end_idx]:
        parser.parse_line(line)
    parser.finalize()

    return parser.frontmatter, body, parser.warnings


# frontmatter（ファイル冒頭の `---` から閉じ `---` まで）の上限サイズ（64 KB）
MAX_FRONTMATTER_BYTES = 64 * 1024


def validate_frontmatter_size(result: ValidationResult, file_path: Path, content: str) -> None:
    """
    frontmatterが64 KBを超えていないか検証する

    超過したスキル・コマンド・エージェントは Claude Code に読み込まれない。
    サイズは開始 `---` 行から閉じ `---` 行までをUTF-8のバイト数で数える。
    """
    if not content.startswith("---"):
        return
    lines = content.split("\n")
    end_idx = _find_frontmatter_boundary(lines)
    if end_idx == -1:
        return
    size = len("\n".join(lines[: end_idx + 1]).encode("utf-8"))
    if size > MAX_FRONTMATTER_BYTES:
        result.add_error(
            f"{file_path.name}: frontmatterが64 KBを超えているため読み込まれません: {size}バイト"
        )


def validate_kebab_case(name: str) -> str | None:
    """
    kebab-case形式（小文字とハイフン）を検証する

    Args:
        name: 検証する文字列

    Returns:
        エラーメッセージ。問題なければNone
    """
    if not KEBAB_CASE_PATTERN.fullmatch(name):
        return f"nameはkebab-case（小文字とハイフン）のみ: {name}"
    return None


# Anthropic のプラグインと紛らわしいため、サードパーティが使えないプラグイン名
RESERVED_PLUGIN_NAME_PREFIXES = ("claude-", "anthropic-", "anthropics-", "cc-plugin-")
RESERVED_PLUGIN_NAMES = {"claude", "anthropic", "anthropics", "claude-code", "claude-mods"}
# "official" と隣り合わせにできない語
OFFICIAL_ADJACENT_WORDS = {"claude", "anthropic", "anthropics"}


def find_reserved_plugin_name(name: str) -> str | None:
    """
    Anthropic のプラグインに見える予約済みのプラグイン名かを判定する

    `claude-` などで始まる名前、`claude` などそのものの名前、
    `official` を `claude` / `anthropic` と隣り合わせにした名前は使えない。

    `claude plugin validate` のエラーメッセージから組み立てた近似的な判定で、
    `official` の隣接はハイフン区切りの単語単位でのみ見る（`officialclaude` の
    ような連結は検出しない）。最終的な判定は `claude plugin validate` に任せる。

    Args:
        name: 検証するプラグイン名

    Returns:
        エラーメッセージ。問題なければNone
    """
    lowered = name.lower()
    if lowered in RESERVED_PLUGIN_NAMES:
        return f"プラグイン名「{name}」は予約済みです（Anthropic のプラグインと紛らわしい名前）"
    for prefix in RESERVED_PLUGIN_NAME_PREFIXES:
        if lowered.startswith(prefix):
            return (
                f"プラグイン名「{name}」は予約済みです（{prefix} で始まる名前は"
                "Anthropic のプラグインと紛らわしいため使えない）"
            )
    words = lowered.split("-")
    for i, word in enumerate(words):
        if word != "official":
            continue
        neighbors = words[max(i - 1, 0) : i] + words[i + 1 : i + 2]
        if any(neighbor in OFFICIAL_ADJACENT_WORDS for neighbor in neighbors):
            return (
                f"プラグイン名「{name}」は予約済みです（official を claude / anthropic と"
                "隣り合わせにした名前は使えない）"
            )
    return None


def parse_json_safe(content: str, file_path: Path, result: ValidationResult) -> dict | None:
    """
    JSON文字列を安全にパースする

    Args:
        content: JSON文字列
        file_path: エラーメッセージ用のファイルパス
        result: 検証結果オブジェクト

    Returns:
        パース成功時はdict、失敗時はNone（resultにエラーを追加）
    """
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        result.add_error(f"{file_path.name}: JSONパースエラー: {e}")
        return None


def normalize_path(path: str) -> str:
    """
    プラグインパスを正規化する

    先頭・末尾のスラッシュを除去し、連続スラッシュを単一にする。

    Args:
        path: 正規化するパス文字列

    Returns:
        正規化されたパス
    """
    # 連続スラッシュを単一に
    normalized = re.sub(r"/+", "/", path)
    # 先頭・末尾のスラッシュを除去
    return normalized.strip("/")


def get_disabled_warnings(content: str) -> set[str]:
    """
    ファイル内容から無効化された警告IDを取得する

    形式: <!-- validator-disable warning-id -->

    Args:
        content: ファイル全体の内容

    Returns:
        無効化されている警告IDのset
    """
    return set(DISABLE_PATTERN.findall(content))


# ---------------------------------------------------------------------------
# 共通バリデーションヘルパー
# ---------------------------------------------------------------------------


def to_str(value: Any) -> str:
    """フロントマター値を安全に文字列化する"""
    return str(value) if value else ""


def add_yaml_warnings(result: ValidationResult, file_path: Path, yaml_warnings: list[str]) -> None:
    """YAML警告をValidationResultに追加する"""
    for w in yaml_warnings:
        result.add_warning(f"{file_path.name}: {w}")


def is_valid_boolean_value(value: Any) -> bool:
    """
    ブール値として有効な値かどうかを判定する（スキル・プラグインfrontmatter用）

    Python の bool 型（true/false）に加え、yes/no/on/off/1/0
    （大文字小文字区別なし）も有効なブール値として扱う。

    適用範囲はフロントマター（YAML）のブール値フィールドに限る。
    CHANGELOGの記述は「skill and plugin frontmatter booleans」であり、
    yes/no/on/off はYAMLにおける慣用的なブール値表記のため。

    plugin.json や marketplace.json はJSONでネイティブのブール値を持つため
    対象外とし、それらのバリデーターでは isinstance(value, bool) を使う。
    JSONで文字列 "false" や数値 0 を許容すると、Claude Codeが解釈しない値を
    バリデーターが見逃すことになる。
    """
    if isinstance(value, bool):
        return True
    if isinstance(value, int):
        return value in (0, 1)
    if isinstance(value, str):
        return value.lower() in BOOLEAN_LIKE_STRINGS
    return False


def validate_context_field(
    result: ValidationResult, file_path: Path, frontmatter: dict[str, Any]
) -> None:
    """contextフィールドを検証する（forkのみ有効）"""
    context = frontmatter.get("context")
    if context is not None:
        context_str = to_str(context)
        if context_str and context_str != "fork":
            result.add_error(
                f"{file_path.name}: contextの値が不正です: {context_str}（forkのみ有効）"
            )


def validate_agent_field(
    result: ValidationResult, file_path: Path, frontmatter: dict[str, Any]
) -> None:
    """agentフィールドを検証する（空でない文字列が必要）"""
    agent = frontmatter.get("agent")
    if agent is not None:
        if not to_str(agent):
            result.add_error(f"{file_path.name}: agentは空でない文字列が必要です")


def validate_allowed_tools(
    result: ValidationResult,
    file_path: Path,
    frontmatter: dict[str, Any],
    disabled_warnings: set[str],
) -> None:
    """
    allowed-toolsフィールドを検証する

    - Bash(*)の広範なワイルドカードを警告
    - Write(path)/NotebookEdit(path)/Glob(path)のパス指定パターンを警告
      （これらのツールはパス単位の絞り込みに対応していない）
    """
    allowed_tools = frontmatter.get("allowed-tools")
    if allowed_tools is not None:
        tools_str = ""
        if isinstance(allowed_tools, list):
            tools_str = ", ".join(str(t) for t in allowed_tools)
        else:
            tools_str = str(allowed_tools)

        if "Bash(*)" in tools_str:
            if WARNING_BROAD_BASH_WILDCARD not in disabled_warnings:
                result.add_warning(
                    f"{file_path.name}: allowed-toolsにBash(*)が指定。"
                    "v2.1.20以降Bash(*)はBashと同等に扱われますが、具体的なパターンを推奨"
                )

        unscoped_tools = sorted(set(_UNSCOPED_PATH_TOOL_PATTERN.findall(tools_str)))
        if unscoped_tools and WARNING_UNSCOPED_PATH_TOOL not in disabled_warnings:
            tools_display = "/".join(unscoped_tools)
            result.add_warning(
                f"{file_path.name}: allowed-toolsに{tools_display}(...)のパス指定パターンが検出。"
                f"{tools_display}はパス単位の絞り込みに対応していません。"
                "代わりにEdit(path)やRead(path)を使用してください"
            )


def _split_top_level_commas(text: str) -> list[str]:
    """カンマ区切り文字列を、括弧の外側のカンマのみで分割する

    `Bash(git add:*, git commit:*)` のように、括弧内のカンマで
    誤って分割しないようにする。
    """
    items = []
    depth = 0
    current: list[str] = []
    for ch in text:
        if ch == "(":
            depth += 1
            current.append(ch)
        elif ch == ")":
            depth = max(0, depth - 1)
            current.append(ch)
        elif ch == "," and depth == 0:
            items.append("".join(current))
            current = []
        else:
            current.append(ch)
    if current:
        items.append("".join(current))
    return items


def _tool_pattern_items(value: Any) -> list[str]:
    """allowed-tools等のフィールド値を個々のツールパターン文字列のリストに分解する"""
    if isinstance(value, list):
        return [str(v) for v in value]
    if isinstance(value, str):
        return _split_top_level_commas(value)
    return []


def find_trailing_text_after_paren(items: list[str]) -> list[str]:
    """`Bash(ls) x` のように、閉じ括弧の後に余分な文字列が続くパターンを検出する

    Args:
        items: ツールパターン文字列のリスト（`_tool_pattern_items` の戻り値等）

    Returns:
        閉じ括弧の後に余分な文字列があったパターンのリスト（元の表記のまま）
    """
    found = []
    for raw_item in items:
        item = raw_item.strip()
        open_idx = item.find("(")
        if open_idx == -1:
            continue
        depth = 0
        close_idx = -1
        for i in range(open_idx, len(item)):
            if item[i] == "(":
                depth += 1
            elif item[i] == ")":
                depth -= 1
                if depth == 0:
                    close_idx = i
                    break
        if close_idx == -1:
            # 閉じ括弧がない場合は別の問題であり、ここでは検出しない
            continue
        if item[close_idx + 1 :].strip():
            found.append(item)
    return found


def validate_tool_pattern_field(
    result: ValidationResult,
    file_path: Path,
    field_name: str,
    value: Any,
    disabled_warnings: set[str],
) -> None:
    """
    `Tool(pattern)` 構文を使うフィールド（allowed-tools/disallowed-tools/tools/
    disallowedTools）で、閉じ括弧の後に余分な文字列が続くパターン
    （例: `Bash(ls) x`）を検出する。このようなルールは無効な設定として扱われ、
    意図したマッチングは行われない。
    """
    if value is None:
        return
    bad_items = find_trailing_text_after_paren(_tool_pattern_items(value))
    if bad_items and WARNING_TRAILING_TEXT_AFTER_PAREN not in disabled_warnings:
        bad_display = ", ".join(bad_items)
        result.add_warning(
            f"{file_path.name}: {field_name}に閉じ括弧の後に余分な文字列があるパターンを検出: "
            f"{bad_display}（無効な設定として扱われます）"
        )


def validate_effort_field(
    result: ValidationResult,
    file_path: Path,
    frontmatter: dict[str, Any],
    valid_values: list[str],
    *,
    level: str = "warning",
    hint: str = "",
) -> None:
    """effortフィールドを検証する"""
    effort = frontmatter.get("effort")
    if effort is not None:
        effort_str = to_str(effort)
        display = hint or "/".join(valid_values)
        if effort_str and effort_str not in valid_values:
            if level == "error":
                result.add_error(
                    f"{file_path.name}: effortの値が不正です: {effort_str}（{display}）"
                )
            else:
                result.add_warning(f"{file_path.name}: effortが不正: {effort_str}（{display}）")


def validate_string_or_list_field(
    result: ValidationResult, file_path: Path, field_name: str, value: Any
) -> None:
    """文字列またはリスト形式のフィールドを検証する"""
    if value is None:
        return
    if not isinstance(value, (str, list)):
        result.add_error(f"{file_path.name}: {field_name}は文字列またはリストが必要です")
    elif isinstance(value, list):
        for item in value:
            if not isinstance(item, str) or not item:
                result.add_error(
                    f"{file_path.name}: {field_name}の各要素は空でない文字列が必要です"
                )
                break


def _is_non_mcp_tool_name_glob(tool_str: str) -> bool:
    """ツール名位置の非MCPグロブかどうかを判定する"""
    if "*" not in tool_str:
        return False
    # コンテンツパターン（括弧あり）はツール名位置のグロブではない
    if "(" in tool_str:
        return False
    # MCPツールパターン（server:tool や mcp__server__tool）は対象外
    if ":" in tool_str or tool_str.startswith("mcp__"):
        return False
    return True


def validate_allow_ask_glob_fields(
    result: ValidationResult,
    file_path: Path,
    frontmatter: dict[str, Any],
) -> None:
    """allow/askフィールドのツール名位置の非MCPグロブを検証する（v2.1.166以降）"""
    for field_name in ("allow", "ask"):
        value = frontmatter.get(field_name)
        if value is None:
            continue
        if isinstance(value, list):
            tools = [str(t) for t in value]
        elif isinstance(value, str):
            tools = [t.strip() for t in value.split(",") if t.strip()]
        else:
            continue
        for tool in tools:
            tool_str = tool.strip()
            if _is_non_mcp_tool_name_glob(tool_str):
                result.add_error(
                    f"{file_path.name}: {field_name}のツール名位置にグロブパターンは使用不可: "
                    f'"{tool_str}"（v2.1.166以降、非MCPツール。'
                    f"Bash(rm *)のようなコンテンツパターンは有効）"
                )


# 空白に見えるがUnicodeの空白カテゴリに属さない文字
_BLANK_LIKE_CHARS = {"\u115f", "\u1160", "\u2800", "\u3164", "\uffa0"}


def find_unsafe_name_chars(name: str) -> list[str]:
    """スキル・コマンドの名前として提供されなくなる文字を U+XXXX 形式で返す

    隠し文字・制御文字（Cc/Cf。文字方向を変える文字やゼロ幅文字を含む）、
    通常の半角スペース以外の空白、空白に見える文字、`<`、`>` が対象。
    """
    found = []
    for ch in name:
        category = unicodedata.category(ch)
        if (
            category in ("Cc", "Cf", "Zl", "Zp")
            or (category == "Zs" and ch != " ")
            or ch in _BLANK_LIKE_CHARS
            or ch in "<>"
        ):
            code = f"U+{ord(ch):04X}"
            if code not in found:
                found.append(code)
    return found


def validate_name_chars(result: ValidationResult, file_path: Path, label: str, value: str) -> None:
    """名前に使用できない文字が含まれていればエラーを追加する"""
    unsafe = find_unsafe_name_chars(value)
    if unsafe:
        result.add_error(
            f"{file_path.name}: {label}に使用できない文字が含まれています"
            f"（隠し文字・文字方向を変える文字・空白に見える文字・<・>）: {', '.join(unsafe)}"
        )


def name_dirs_under(file_path: Path, anchor: str) -> list[str]:
    """anchor ディレクトリ（skills/commands）より下にあるディレクトリ名の一覧を返す"""
    parts = file_path.parts[:-1]
    if anchor in parts:
        index = len(parts) - 1 - parts[::-1].index(anchor)
        return list(parts[index + 1 :])
    return [file_path.parent.name] if file_path.parent.name else []


# Anthropic のディレクトリ掲載用に plugin.json だけで使うフィールド（Claude Code 本体は読まない）
LISTING_URL_FIELDS = ("documentationUrl", "supportUrl", "privacyPolicyUrl", "termsOfServiceUrl")
LISTING_FIELDS = ("icon", *LISTING_URL_FIELDS)

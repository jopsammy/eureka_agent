"""代码库搜索工具（grep / glob / list）单测：读面（全仓）+ 有界预算 + 编码回退。

红先证：本文件先于实现提交运行——彼时 ``grep``/``glob``/``list`` 不在
``ALLOWED_TOOL_NAMES``，``dispatch_tool`` 一律返回 ``tool_not_allowed``，
``entry["ok"] is True`` 与 ``content`` 断言全红（输出见
``test_reports/search_capability/w1a/RESULT.md``「红先证」段）。实现后转绿。

全部用例把 ``builtin_tools.REPO_ROOT`` 注入临时根，**不触碰真实 public/**；
搜索相关 env 由 autouse fixture 清理，避免宿主环境串味。
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools  # noqa: E402

_SEARCH_ENVS = (
    "EUREKA_SEARCH_EXCLUDE",
    "EUREKA_SEARCH_MAX_FILES",
    "EUREKA_SEARCH_TIMEOUT_S",
    "EUREKA_SEARCH_MAX_FILE_BYTES",
)


def _ctx(agent, halt=None):
    session = SimpleNamespace(agent=agent)
    if halt is not None:
        session.halt = halt
    return {"session": session}


def _dot(name, args, agent="eureka", halt=None):
    return builtin_tools.dispatch_tool(name, args, context=_ctx(agent, halt))


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for key in _SEARCH_ENVS:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture()
def root(tmp_path, monkeypatch):
    (tmp_path / "public").mkdir()
    (tmp_path / ".anchors").mkdir()
    (tmp_path / ".eureka" / ".anchors").mkdir(parents=True)
    src = tmp_path / "src"
    src.mkdir()
    (src / "app.py").write_text(
        "def build_system_text():\n    return 'needle'\n", encoding="utf-8")
    (src / "notes.md").write_text("# notes\nneedle here\n", encoding="utf-8")
    pkg = src / "pkg"
    pkg.mkdir()
    (pkg / "mod.py").write_text("NEEDLE upper\n", encoding="utf-8")
    (src / "data.bin").write_bytes(b"\x00\x01needle\x02binary")
    (tmp_path / "public" / "x.py").write_text("needle in public\n", encoding="utf-8")
    (tmp_path / ".anchors" / "a.txt").write_text("needle anchor\n", encoding="utf-8")
    (tmp_path / ".eureka" / ".anchors" / "b.txt").write_text(
        "needle eureka\n", encoding="utf-8")
    (tmp_path / "docs").mkdir()
    (tmp_path / "docs" / "readme.md").write_text("doc needle\n", encoding="utf-8")
    excluded = tmp_path / "node_modules"
    excluded.mkdir()
    (excluded / "skip.py").write_text("needle should not be seen\n", encoding="utf-8")
    reports = tmp_path / "test_reports"
    reports.mkdir()
    (reports / "report.md").write_text("needle report\n", encoding="utf-8")
    many = tmp_path / "many"
    many.mkdir()
    for index in range(5):
        (many / f"f{index}.txt").write_text("needle line\n", encoding="utf-8")
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(tmp_path))
    return tmp_path


# ------------------------------------------------------------ grep：命中与未命中
def test_grep_hit_shape_and_default_excludes(root):
    result = _dot("grep", {"pattern": "needle", "path": "."})
    assert result["ok"] is True, result
    assert result["name"] == "grep"
    content = result["content"]
    paths = {m["path"] for m in content["matches"]}
    assert "src/app.py" in paths
    assert "src/notes.md" in paths
    assert "docs/readme.md" in paths
    # 默认排除目录在遍历途中生效
    assert "node_modules/skip.py" not in paths
    assert "test_reports/report.md" not in paths
    # 形状钉死（供下游消费）
    assert content["match_count"] == len(content["matches"])
    assert content["truncated"] is False and content["truncate_reason"] is None
    assert content["scanned_files"] > 0
    assert isinstance(content["elapsed_ms"], int)
    first = content["matches"][0]
    assert set(first) == {"path", "line", "text"}
    app_hit = next(m for m in content["matches"] if m["path"] == "src/app.py")
    assert app_hit["line"] == 2 and app_hit["text"] == "    return 'needle'"


def test_grep_explicit_path_enters_excluded_dir(root):
    """显式把 path 指到被排除目录内部 → 允许进入（排除只作用于遍历途中遇到者）。"""
    result = _dot("grep", {"pattern": "needle", "path": "test_reports"})
    assert result["ok"] is True, result
    assert {m["path"] for m in result["content"]["matches"]} == {"test_reports/report.md"}


def test_grep_no_match_is_ok(root):
    result = _dot("grep", {"pattern": "zzz_absent_zzz", "path": "src"})
    assert result["ok"] is True, result
    assert result["content"]["match_count"] == 0
    assert result["content"]["matches"] == []
    assert result["content"]["truncated"] is False


def test_grep_bad_pattern(root):
    result = _dot("grep", {"pattern": "(unclosed", "path": "src"})
    assert result["ok"] is False
    assert result["error_code"] == "grep_bad_pattern", result


def test_grep_include_filter(root):
    result = _dot("grep", {"pattern": "needle", "path": ".", "include": "*.py"})
    assert result["ok"] is True, result
    paths = {m["path"] for m in result["content"]["matches"]}
    assert paths == {"src/app.py", "public/x.py"}


def test_grep_max_results_truncation(root):
    result = _dot("grep", {"pattern": "needle", "path": "many", "max_results": 2})
    assert result["ok"] is True, result
    content = result["content"]
    assert content["match_count"] == 2
    assert content["truncated"] is True
    assert content["truncate_reason"] == "max_results"


def test_grep_binary_file_skipped(root):
    result = _dot("grep", {"pattern": "needle", "path": "src", "include": "*.bin"})
    assert result["ok"] is True, result
    assert result["content"]["match_count"] == 0
    assert result["content"]["scanned_files"] >= 1


def test_grep_cancelled(root):
    halt = threading.Event()
    halt.set()
    result = _dot("grep", {"pattern": "needle", "path": "."}, halt=halt)
    assert result["ok"] is False
    assert result["error_code"] == "grep_cancelled", result


@pytest.mark.skipif(os.name != "nt", reason="mbcs 回退仅 Windows 有意义")
def test_grep_mbcs_fallback(root):
    (root / "src" / "gbk.txt").write_bytes("中文针\n".encode("gbk"))
    result = _dot("grep", {"pattern": "中文针", "path": "src", "include": "gbk.txt"})
    assert result["ok"] is True, result
    assert result["content"]["match_count"] == 1, result["content"]


# ------------------------------------------------- UTF-16 / BOM 文本解码
def test_grep_utf16_bom_hit(root):
    (root / "src" / "u16.txt").write_bytes("中文针\n".encode("utf-16"))
    result = _dot("grep", {"pattern": "中文针", "path": "src", "include": "u16.txt"})
    assert result["ok"] is True, result
    assert result["content"]["match_count"] == 1, result["content"]


def test_grep_utf16_be_bom_hit(root):
    import codecs
    (root / "src" / "u16be.txt").write_bytes(codecs.BOM_UTF16_BE + "中文针\n".encode("utf-16-be"))
    result = _dot("grep", {"pattern": "中文针", "path": "src", "include": "u16be.txt"})
    assert result["ok"] is True, result
    assert result["content"]["match_count"] == 1, result["content"]


def test_grep_utf8_bom_hit(root):
    (root / "src" / "u8bom.txt").write_bytes("中文针\n".encode("utf-8-sig"))
    result = _dot("grep", {"pattern": "中文针", "path": "src", "include": "u8bom.txt"})
    assert result["ok"] is True, result
    assert result["content"]["match_count"] == 1, result["content"]


def test_grep_utf16_cjk_exact_phrase(root):
    # 精确复刻用户报告串，确定性回归
    (root / "src" / "phrase.md").write_bytes("前言\n这是彗星计划第115a次的记录\n后记\n".encode("utf-16"))
    result = _dot("grep", {"pattern": "彗星计划第115a次", "path": "src", "include": "phrase.md"})
    assert result["ok"] is True, result
    assert result["content"]["match_count"] == 1, result["content"]


def test_grep_long_line_truncated(root):
    (root / "src" / "long.txt").write_text("needle" + "x" * 900 + "\n", encoding="utf-8")
    result = _dot("grep", {"pattern": "needle", "path": "src", "include": "long.txt"})
    assert result["ok"] is True, result
    text = result["content"]["matches"][0]["text"]
    assert len(text) <= 501 and text.endswith("…"), len(text)


# -------------------------------------------------------------------- glob
def test_glob_double_star_and_excludes(root):
    result = _dot("glob", {"pattern": "**/*.py", "path": "."})
    assert result["ok"] is True, result
    content = result["content"]
    paths = content["paths"]
    assert paths == sorted(paths)
    assert set(paths) == {"src/app.py", "src/pkg/mod.py", "public/x.py"}
    assert content["count"] == len(paths)


def test_glob_basename_pattern_md(root):
    result = _dot("glob", {"pattern": "*.md", "path": "."})
    assert result["ok"] is True, result
    assert set(result["content"]["paths"]) == {"docs/readme.md", "src/notes.md"}


def test_glob_max_results_truncation(root):
    result = _dot("glob", {"pattern": "**/*.txt", "path": ".", "max_results": 2})
    assert result["ok"] is True, result
    content = result["content"]
    assert content["count"] == 2
    assert content["truncated"] is True
    assert content["truncate_reason"] == "max_results"
    assert content["paths"] == sorted(content["paths"])


def test_glob_requires_pattern(root):
    result = _dot("glob", {"path": "."})
    assert result["ok"] is False
    assert result["error_code"] == "tool_bad_arguments", result


def test_glob_cancelled(root):
    halt = threading.Event()
    halt.set()
    result = _dot("glob", {"pattern": "**/*.py", "path": "."}, halt=halt)
    assert result["ok"] is False
    assert result["error_code"] == "glob_cancelled", result


# -------------------------------------------------------------------- list
def test_list_sorted_dirs_first_with_trailing_slash(root):
    result = _dot("list", {"path": "."})
    assert result["ok"] is True, result
    content = result["content"]
    entries = content["entries"]
    assert content["count"] == len(entries)
    types = [entry["type"] for entry in entries]
    assert types == sorted(types, key=lambda t: 0 if t == "dir" else 1), types
    names = [entry["name"] for entry in entries]
    for entry in entries:
        if entry["type"] == "dir":
            assert entry["name"].endswith("/") and entry["bytes"] is None
        else:
            assert not entry["name"].endswith("/")
            assert isinstance(entry["bytes"], int)
    dir_names = [n for n in names if n.endswith("/")]
    assert dir_names == sorted(dir_names)
    assert "src/" in names and ".anchors/" in names


def test_list_single_level_only(root):
    result = _dot("list", {"path": "src"})
    assert result["ok"] is True, result
    names = {entry["name"] for entry in result["content"]["entries"]}
    assert names == {"app.py", "notes.md", "pkg/", "data.bin"}


def test_list_max_results_truncation(root):
    result = _dot("list", {"path": ".", "max_results": 2})
    assert result["ok"] is True, result
    content = result["content"]
    assert content["count"] == 2
    assert content["truncated"] is True
    assert content["truncate_reason"] == "max_results"


def test_list_missing_path(root):
    result = _dot("list", {"path": "nope"})
    assert result["ok"] is False
    assert result["error_code"] == "path_not_allowed", result


# --------------------------------------------------------------- 权限矩阵
def test_permission_geass_repo_wide(root):
    assert _dot("grep", {"pattern": "needle", "path": "public"}, "Geass")["ok"] is True
    assert _dot("glob", {"pattern": "*.py", "path": "public"}, "Geass")["ok"] is True
    assert _dot("list", {"path": "public"}, "Geass")["ok"] is True
    # G-TOOL-1 / D4：读面放开，Geass 可 grep/glob/list 全仓（不再仅 public/）。
    assert _dot("grep", {"pattern": "needle", "path": "src"}, "Geass")["ok"] is True
    assert _dot("glob", {"pattern": "**/*.py", "path": "src"}, "Geass")["ok"] is True
    assert _dot("list", {"path": "."}, "Geass")["ok"] is True


def test_permission_homura_repo_wide(root):
    assert _dot("grep", {"pattern": "needle", "path": ".anchors"}, "Homura")["ok"] is True
    assert _dot("grep", {"pattern": "needle", "path": ".eureka/.anchors"}, "Homura")["ok"] is True
    # G-TOOL-1 / D4：读面放开，Homura 可读锚点外全仓（不再仅锚点根）。
    assert _dot("grep", {"pattern": "needle", "path": "public"}, "Homura")["ok"] is True
    assert _dot("list", {"path": "src"}, "Homura")["ok"] is True


@pytest.mark.parametrize("agent", ["GN-004", "eureka", "general"])
def test_permission_read_only_agents_repo_wide(root, agent):
    result = _dot("grep", {"pattern": "needle", "path": "."}, agent)
    assert result["ok"] is True, result
    assert result["content"]["match_count"] > 0


def test_missing_agent_denied():
    for tool, args in (
        ("grep", {"pattern": "x", "path": "."}),
        ("glob", {"pattern": "*.py", "path": "."}),
        ("list", {"path": "."}),
    ):
        result = builtin_tools.dispatch_tool(tool, args, context={"session": SimpleNamespace(agent="")})
        assert result["ok"] is False
        assert result["error_code"] == "tool_not_allowed", result


# ------------------------------------------------------------ 路径逃逸
@pytest.mark.parametrize("path", ["../escape", "..\\escape", ""])
def test_escape_paths_denied(root, path):
    result = _dot("grep", {"pattern": "needle", "path": path})
    assert result["ok"] is False
    assert result["error_code"] in ("path_not_allowed", "tool_bad_arguments"), result


def test_absolute_outside_denied(root):
    outside = str(root.parent / "outside_dir")
    assert _dot("list", {"path": outside})["error_code"] == "path_not_allowed"
    assert _dot("glob", {"pattern": "**/*.py", "path": outside})["error_code"] == "path_not_allowed"


# ---------------------------------------------------------- 有界预算（budget）
def test_budget_max_files_truncates(root, monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "1")
    result = _dot("grep", {"pattern": "needle", "path": "many"})
    assert result["ok"] is True, result
    content = result["content"]
    assert content["truncated"] is True
    assert content["truncate_reason"] == "budget"
    assert content["match_count"] == 1, content


def test_budget_deadline_env_is_clamped_low(root, monkeypatch):
    """A2：deadline 下限 1s——env 负值被夹取，不再「立即截断」。"""
    monkeypatch.setenv("EUREKA_SEARCH_TIMEOUT_S", "-1")
    result = _dot("glob", {"pattern": "**/*.py", "path": "."})
    assert result["ok"] is True, result
    assert result["content"]["truncated"] is False
    assert set(result["content"]["paths"]) == {
        "src/app.py", "src/pkg/mod.py", "public/x.py"}


def test_budget_env_bounds(monkeypatch):
    """A2：max_files ≤200000、timeout ∈[1,120]；非法值回落默认。"""
    clamp_int = lambda: builtin_tools._search_env_int(
        builtin_tools.ENV_SEARCH_MAX_FILES,
        builtin_tools.SEARCH_MAX_SCANNED_FILES, 1,
        builtin_tools.SEARCH_MAX_SCANNED_FILES_CAP)
    clamp_float = lambda: builtin_tools._search_env_float(
        builtin_tools.ENV_SEARCH_TIMEOUT_S,
        builtin_tools.SEARCH_TIMEOUT_S,
        builtin_tools.SEARCH_TIMEOUT_MIN_S,
        builtin_tools.SEARCH_TIMEOUT_MAX_S)

    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "1000000000")
    assert clamp_int() == 200000
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "abc")
    assert clamp_int() == builtin_tools.SEARCH_MAX_SCANNED_FILES
    monkeypatch.setenv("EUREKA_SEARCH_TIMEOUT_S", "1e9")
    assert clamp_float() == 120.0
    monkeypatch.setenv("EUREKA_SEARCH_TIMEOUT_S", "-5")
    assert clamp_float() == 1.0
    monkeypatch.setenv("EUREKA_SEARCH_TIMEOUT_S", "not-a-number")
    assert clamp_float() == builtin_tools.SEARCH_TIMEOUT_S


def test_grep_budget_is_utf8_bytes_not_chars(root):
    """A3：CJK 大命中必须按 UTF-8 字节截断（旧实现按字符，超 200KB 约 2.8×）。"""
    cjk = root / "cjk"
    cjk.mkdir()
    big = "针" * 500
    (cjk / "big.txt").write_text("\n".join(big for _ in range(200)) + "\n",
                                 encoding="utf-8")
    result = _dot("grep", {"pattern": "针", "path": "cjk", "max_results": 500})
    assert result["ok"] is True, result
    content = result["content"]
    assert len(json.dumps(content, ensure_ascii=False).encode("utf-8")) <= 204800
    assert content["truncated"] is True
    assert content["truncate_reason"] == "bytes"


def test_grep_order_deterministic(root):
    first = _dot("grep", {"pattern": "needle", "path": "."})
    second = _dot("grep", {"pattern": "needle", "path": "."})
    assert first["content"]["matches"] == second["content"]["matches"]
    per_file: dict[str, list[int]] = {}
    for match in first["content"]["matches"]:
        per_file.setdefault(match["path"], []).append(match["line"])
    for lines in per_file.values():
        assert lines == sorted(lines)


def test_grep_include_full_relative_path(root):
    """A-补充：include 含 ``/`` 时按完整相对路径匹配（``*`` 不跨 ``/``，贴 ripgrep -g）。"""
    result = _dot("grep", {"pattern": "needle", "path": ".", "include": "src/*.py"})
    assert result["ok"] is True, result
    assert {m["path"] for m in result["content"]["matches"]} == {"src/app.py"}


def test_budget_exclude_env_override(root, monkeypatch):
    monkeypatch.setenv("EUREKA_SEARCH_EXCLUDE", "docs")
    result = _dot("glob", {"pattern": "**/*.md", "path": "."})
    assert result["ok"] is True, result
    assert "docs/readme.md" not in result["content"]["paths"]
    assert "src/notes.md" in result["content"]["paths"]


# ------------------------------------------------------------ 登记表与 spec
def test_registry_contains_search_tools():
    for tool in ("grep", "glob", "list"):
        assert tool in builtin_tools.ALLOWED_TOOL_NAMES
    names = [spec["function"]["name"] for spec in builtin_tools.TOOL_SPECS]
    for tool in ("grep", "glob", "list"):
        assert tool in names


def test_specs_required_fields():
    specs = {spec["function"]["name"]: spec for spec in builtin_tools.TOOL_SPECS}
    grep_params = specs["grep"]["function"]["parameters"]
    assert grep_params["required"] == ["pattern"]
    # add-only 扩展：新增 page_size / cursor（分页），max_results 保留为兼容别名。
    assert set(grep_params["properties"]) == {
        "pattern", "path", "include", "max_results", "page_size", "cursor"}
    glob_params = specs["glob"]["function"]["parameters"]
    assert glob_params["required"] == ["pattern"]
    assert set(glob_params["properties"]) == {
        "pattern", "path", "max_results", "page_size", "cursor"}
    list_params = specs["list"]["function"]["parameters"]
    assert list_params["required"] == []
    assert set(list_params["properties"]) == {
        "path", "max_results", "page_size", "cursor", "depth", "summary"}
    for tool in ("grep", "glob", "list"):
        assert specs[tool]["function"]["parameters"]["additionalProperties"] is False


# ------------------------------------------------ A4：正则灾难性回溯（硬边界）
def test_grep_catastrophic_pattern_fast(root):
    """``(a+)+$`` 对 29 字符行：必须秒回 typed 错误，不得挂死。"""
    (root / "src" / "redos.txt").write_text("a" * 28 + "!\n", encoding="utf-8")
    started = time.monotonic()
    result = _dot("grep", {"pattern": "(a+)+$", "path": "src"})
    elapsed = time.monotonic() - started
    assert elapsed <= 3.0, elapsed
    assert result["ok"] is False
    assert result["error_code"] in ("grep_pattern_too_complex", "grep_timeout"), result


def test_grep_too_long_pattern_rejected(root):
    result = _dot("grep", {"pattern": "a" * 501, "path": "src"})
    assert result["ok"] is False
    assert result["error_code"] == "grep_pattern_too_complex", result


def test_grep_child_timeout_no_orphan(root, monkeypatch):
    """子进程超时即 kill + 回收：typed ``grep_timeout`` 且无孤儿进程。"""
    monkeypatch.setattr(builtin_tools, "_SEARCH_RUNNER",
                        "import time\ntime.sleep(30)\n")
    monkeypatch.setattr(builtin_tools, "SEARCH_CHILD_GRACE_S", 0.5)
    monkeypatch.setenv("EUREKA_SEARCH_TIMEOUT_S", "1")
    started = time.monotonic()
    result = _dot("grep", {"pattern": "needle", "path": "src"})
    elapsed = time.monotonic() - started
    assert result["ok"] is False
    assert result["error_code"] == "grep_timeout", result
    assert elapsed <= 5.0, elapsed
    proc = builtin_tools._SEARCH_LAST_PROC
    assert proc is not None and proc.poll() is not None


def test_grep_glob_literal_and_regex_still_work(root):
    """快路径无副作用：字面量用 str.find、正则仍正常。"""
    literal = _dot("grep", {"pattern": "needle", "path": "src"})
    regex = _dot("grep", {"pattern": "nee.+", "path": "src"})
    assert literal["ok"] is True and literal["content"]["match_count"] >= 1
    assert regex["ok"] is True and regex["content"]["match_count"] >= 1


# --------------------------------------------------------- A4b：畸形 glob
@pytest.mark.parametrize("pattern", ["[", "\\", "[z-a]", "[!]"])
def test_glob_bad_pattern(root, pattern):
    result = _dot("glob", {"pattern": pattern, "path": "."})
    assert result["ok"] is False
    assert result["error_code"] == "glob_bad_pattern", result


def test_glob_catastrophic_pattern_fast(root):
    """``*a*a*…*b`` 对 34 字符文件名：硬超时或快速拒绝，不得挂死。"""
    redos = root / "src" / ("a" * 34 + "c.txt")
    redos.write_text("x\n", encoding="utf-8")
    macro = root / "src" / ("a" * 34 + "b.txt")
    macro.write_text("x\n", encoding="utf-8")
    pattern = "*a" * 12 + "*b"
    started = time.monotonic()
    result = _dot("glob", {"pattern": pattern, "path": "src"})
    elapsed = time.monotonic() - started
    assert elapsed <= 5.0, elapsed
    assert result["ok"] is True or result["error_code"] in (
        "glob_timeout", "glob_bad_pattern"), result


# --------------------------------------------- A1：junction / reparse point
def _make_junction(link: Path, target: Path) -> bool:
    if os.name != "nt":
        try:
            link.symlink_to(target, target_is_directory=True)
            return True
        except OSError:
            return False
    completed = subprocess.run(
        ["cmd", "/c", "mklink", "/J", str(link), str(target)],
        capture_output=True, text=True, creationflags=0x08000000)
    return completed.returncode == 0 and link.exists()


def _drop_junction(link: Path) -> None:
    try:
        if link.is_dir() and not link.is_symlink():
            os.rmdir(link)
        elif link.exists() or link.is_symlink():
            link.unlink()
    except OSError:
        pass


def test_grep_and_glob_skip_junction_outside_root(root):
    """Windows 目录 junction 不是 symlink——必须跳过，不得读到仓外内容。"""
    outside = root.parent / (root.name + "_junction_secret")
    outside.mkdir()
    link = root / "public" / "link"
    try:
        (outside / "evil.txt").write_text("out_of_root_needle\n", encoding="utf-8")
        if not _make_junction(link, outside):
            pytest.skip("无法创建目录 junction/symlink（权限或平台限制）")
        result = _dot("grep", {"pattern": "needle", "path": "public"}, "Geass")
        assert result["ok"] is True, result
        paths = {m["path"] for m in result["content"]["matches"]}
        assert paths == {"public/x.py"}, paths
        texts = [m["text"] for m in result["content"]["matches"]]
        assert not any("out_of_root_needle" in text for text in texts)

        globbed = _dot("glob", {"pattern": "**/*", "path": "public"}, "Geass")
        assert globbed["ok"] is True, globbed
        assert not any(path.startswith("public/link") for path in globbed["content"]["paths"])

        listed = _dot("list", {"path": "public"}, "Geass")
        assert "link/" not in {entry["name"] for entry in listed["content"]["entries"]}
    finally:
        _drop_junction(link)
        try:
            evil = outside / "evil.txt"
            if evil.exists():
                evil.unlink()
            outside.rmdir()
        except OSError:
            pass


def test_absolute_junction_target_stays_out(root):
    """真实路径归属校验：即使绕过遍历层，realpath 也不得落在允许根外。"""
    outside = root.parent / (root.name + "_junction_secret2")
    outside.mkdir()
    link = root / "public" / "link2"
    try:
        (outside / "leak.txt").write_text("leak_needle\n", encoding="utf-8")
        if not _make_junction(link, outside):
            pytest.skip("无法创建目录 junction/symlink（权限或平台限制）")
        assert not builtin_tools._search_within(
            str(link / "leak.txt"), os.path.realpath(str(root / "public")))
        assert builtin_tools._search_within(
            str(root / "public" / "x.py"), os.path.realpath(str(root / "public")))
    finally:
        _drop_junction(link)
        try:
            leak = outside / "leak.txt"
            if leak.exists():
                leak.unlink()
            outside.rmdir()
        except OSError:
            pass

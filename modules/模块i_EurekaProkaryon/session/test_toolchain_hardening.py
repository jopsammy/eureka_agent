"""T 簇 · 独立对抗测试（红先证阶段）：工具链加固行为断言。

来源：
- 复验报告 ``.trae/documents/20261208_模块0_工具链修复复验报告.md``（H1–H10 + §二 A1–A11）
- 变更档 ``.trae/documents/20261208_模块i_工具链缺陷续修.md``（五条冻结不变量）

本文件只断言**磁盘代码 in-process**（``dispatch_tool`` + 临时 ``CURRENT_REPO_ROOT``）的
**行为**，不锁死具体编码别名（``mbcs`` / ``gb18030`` 均可接受）。改前大量用例应为 RED；
实现簇（W/R/D/V）由其他叶负责，本文件不为了让测试变绿而放松断言。

时间墙：``session/conftest.py``（单用例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import os
import sys
import threading
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools as bt  # noqa: E402


# ------------------------------------------------------------ 公共脚手架
def _ctx(agent: str | None = "eureka") -> dict:
    session = SimpleNamespace(halt=threading.Event())
    if agent is not None:
        session.agent = agent
    return {"service": object(), "session": session}


def _call(root, name: str, arguments: dict) -> dict:
    token = bt.CURRENT_REPO_ROOT.set(str(root))
    try:
        return bt.dispatch_tool(name, dict(arguments), context=_ctx())
    finally:
        bt.CURRENT_REPO_ROOT.reset(token)


def _content(result: dict) -> dict:
    return result.get("content") or {}


def _error_detail(result: dict) -> str:
    detail = result.get("detail")
    if not detail:
        detail = _content(result).get("detail")
    return str(detail or "")


def _eol_stats(path) -> tuple[bytes, int, int]:
    data = path.read_bytes()
    crlf = data.count(b"\r\n")
    lf_only = data.count(b"\n") - crlf
    return data, crlf, lf_only


# ------------------------------------------------------------ W1：write 保 EOL + 版本可观测
def test_w1_write_preserves_crlf_and_reports_version(tmp_path):
    target = tmp_path / "w1.txt"
    target.write_bytes(b"a\r\nb\r\nc\r\n")  # 原纯 CRLF

    result = _call(tmp_path, "write", {"path": "w1.txt", "content": "x\ny\nz\n"})

    assert result.get("ok") is True, result
    data, crlf, lf_only = _eol_stats(target)
    assert crlf == 3, data
    assert lf_only == 0, data
    content = _content(result)
    assert "tool_impl_version" in content, content


# ------------------------------------------------------------ W2：write 二进制默认拒绝 + opt-in
def test_w2_write_refuses_binary_by_default_and_allows_optin(tmp_path):
    target = tmp_path / "w2.bin"
    original = b"ab\x00cd"
    target.write_bytes(original)

    result = _call(tmp_path, "write", {"path": "w2.bin", "content": "hello\n"})
    assert result.get("ok") is False, result
    assert result.get("error_code") == "binary_overwrite_refused", result
    assert target.read_bytes() == original, "默认拒绝时文件字节不得变化"

    # 逃生口 1：force=true
    target.write_bytes(original)
    forced = _call(tmp_path, "write",
                   {"path": "w2.bin", "content": "hello\n", "force": True})
    assert forced.get("ok") is True, forced

    # 逃生口 2：显式 encoding
    target.write_bytes(original)
    explicit = _call(tmp_path, "write",
                     {"path": "w2.bin", "content": "hello\n", "encoding": "utf-8"})
    assert explicit.get("ok") is True, explicit
    assert target.read_bytes() == "hello\n".encode("utf-8"), target.read_bytes()


# ------------------------------------------------------------ W3：write BOM + CRLF
def test_w3_write_preserves_bom_and_crlf(tmp_path):
    target = tmp_path / "w3.md"
    target.write_bytes(b"\xef\xbb\xbfa\r\nb\r\nc\r\n")  # BOM + CRLF

    result = _call(tmp_path, "write", {"path": "w3.md", "content": "n1\nn2\n"})

    assert result.get("ok") is True, result
    data, crlf, lf_only = _eol_stats(target)
    assert data.startswith(b"\xef\xbb\xbf"), data[:8]
    assert crlf >= 2, data
    assert lf_only == 0, data


# ------------------------------------------------------------ P1：patch 逐行 EOL
def test_p1_patch_preserves_per_line_eol(tmp_path):
    target = tmp_path / "p1.txt"
    target.write_bytes(b"line1\nline2\nline3\r\nline4\n")

    patch = (
        "--- a/p1.txt\n"
        "+++ b/p1.txt\n"
        "@@ -1,4 +1,4 @@\n"
        " line1\n"
        "-line2\n"
        "+LINE2\n"
        " line3\n"
        " line4\n"
    )
    result = _call(tmp_path, "patch", {"path": "p1.txt", "patch": patch})

    assert result.get("ok") is True, result
    data, crlf, lf_only = _eol_stats(target)
    assert b"LINE2" in data, data
    assert crlf == 1, data
    assert lf_only == 3, data


# ------------------------------------------------------------ E1：edit CRLF 多行匹配 / 文案含 CRLF
def test_e1_edit_matches_crlf_multiline_or_mentions_crlf(tmp_path):
    target = tmp_path / "e1.txt"
    target.write_bytes("第一行\r\n第二行\r\n第三行\r\n".encode("utf-8"))

    result = _call(tmp_path, "edit", {
        "path": "e1.txt",
        "oldString": "第二行\n第三行",
        "newString": "乙\n丙",
    })

    if result.get("ok") is True:
        text = target.read_bytes().decode("utf-8")
        assert "乙" in text and "丙" in text, text
    else:
        assert result.get("error_code") == "edit_no_match", result
        assert "CRLF" in _error_detail(result), result


# ------------------------------------------------------------ H8：write 显式 encoding 逃生
def test_h8_write_encoding_escape_for_low_confidence(tmp_path):
    target = tmp_path / "h8.txt"
    target.write_bytes(b"caf\xe9 na\xefve\n")  # 低置信 / 难判定

    result = _call(tmp_path, "write", {
        "path": "h8.txt",
        "content": "中文\n",
        "encoding": "utf-8",
    })

    assert result.get("ok") is True, result
    assert target.read_bytes() == "中文\n".encode("utf-8"), target.read_bytes()


# ------------------------------------------------------------ H6：read 末页 truncated=false
def test_h6_read_last_page_is_not_truncated(tmp_path):
    target = tmp_path / "h6.txt"
    target.write_bytes(b"a\nb\nc\nd\ne\n")

    content = _content(_call(tmp_path, "read",
                             {"path": "h6.txt", "offset": 3, "limit": 2}))

    assert content.get("truncated") is False, content
    assert content.get("next_offset") is None, content


# ------------------------------------------------------------ H3：大文件 ASCII 头 + GBK 正文不谎报
def test_h3_large_ascii_head_gbk_body_low_confidence(tmp_path):
    target = tmp_path / "h3.txt"
    body = "这是GBK中文正文\n".encode("gbk")
    target.write_bytes((b"A" * 1000 + b"\n") * 5000 + body)

    content = _content(_call(tmp_path, "read",
                             {"path": "h3.txt", "offset": 4998, "limit": 10}))
    text = content.get("text") or ""

    # 观察窗口必须真的覆盖到 GBK 正文（否则下面 low 断言无意义）。
    assert "\ufffd" in text, repr(text[:120])
    assert content.get("confidence") == "low", content
    assert content.get("warning"), content


# ------------------------------------------------------------ H3b：gb18030 四字节往返（磁盘已修，锁定）
def test_h3b_gb18030_four_byte_roundtrip(tmp_path):
    sample = "\U00020000" * 10
    target = tmp_path / "h3b.txt"
    target.write_bytes(sample.encode("gb18030"))

    content = _content(_call(tmp_path, "read", {"path": "h3b.txt"}))

    assert content.get("binary") is not True, content
    assert content.get("text") == sample, content


# ------------------------------------------------------------ H5：grep 预算正向信号（磁盘已修，锁定）
def test_h5_grep_budget_positive_signal(tmp_path, monkeypatch):
    search_dir = tmp_path / "grepb"
    search_dir.mkdir()
    for index in range(27):
        (search_dir / f"f{index:02d}.txt").write_bytes(b"nothing here\n")

    monkeypatch.setenv("EUREKA_SEARCH_MANIFEST", "0")
    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "5")
    monkeypatch.setenv("EUREKA_SEARCH_RG", "0")
    monkeypatch.setenv("EUREKA_SEARCH_PARALLEL", "0")

    content = _content(_call(tmp_path, "grep", {
        "pattern": "ZZZ_ABSENT_TOKEN", "path": "grepb", "max_results": 100}))
    assert content.get("match_count") == 0, content
    assert content.get("truncated") is True, content
    assert content.get("truncate_reason") == "budget", content

    # claim 关闭时也不得反转成 truncated=false / reason=null。
    monkeypatch.setenv("EUREKA_SEARCH_CLAIM", "0")
    content2 = _content(_call(tmp_path, "grep", {
        "pattern": "ZZZ_ABSENT_TOKEN", "path": "grepb", "max_results": 100}))
    assert content2.get("match_count") == 0, content2
    assert content2.get("truncated") is True, content2
    assert content2.get("truncate_reason") == "budget", content2


# ------------------------------------------------------------ H10：path 传文件 → typed 错误码 + 下一步
@pytest.mark.parametrize("tool,extra", [
    ("grep", {"pattern": "x"}),
    ("glob", {"pattern": "*"}),
    ("list", {}),
])
def test_h10_path_is_file_typed_error(tmp_path, tool, extra):
    target = tmp_path / "single.txt"
    target.write_bytes(b"x")

    result = _call(tmp_path, tool, {"path": "single.txt", **extra})

    assert result.get("ok") is False, result
    assert result.get("error_code") == "path_not_a_directory", result
    detail = _error_detail(result)
    assert detail, result
    if tool == "grep":
        assert "include" in detail, detail


# ------------------------------------------------------------ H7：list 分页无 livelock
def test_h7_list_pagination_no_livelock(tmp_path, monkeypatch):
    base = tmp_path / "ld"
    deep = base / "deep"
    deep.mkdir(parents=True)
    for index in range(20):
        (deep / f"d{index:02d}").mkdir()
        (deep / f"d{index:02d}" / f"f{index:02d}.txt").write_bytes(b"x")

    monkeypatch.setenv("EUREKA_SEARCH_MAX_FILES", "3")

    cursor = None
    for _page in range(5):
        args = {"path": "ld", "depth": 2}
        if cursor is not None:
            args["cursor"] = cursor
        content = _content(_call(tmp_path, "list", args))
        count = content.get("count")
        has_more = content.get("has_more")
        next_cursor = content.get("next_cursor")

        if count == 0:
            # 空页不得声称还有更多（否则就是 livelock）。
            assert has_more is False, content
            break
        if not has_more:
            break
        assert next_cursor, content
        assert next_cursor != cursor, f"cursor 未前进 -> livelock: {content}"
        cursor = next_cursor


# ------------------------------------------------------------ H9：glob 根级不被深层淹没
def test_h9_glob_root_level_not_masked(tmp_path):
    (tmp_path / "ROOTLEVEL_TARGET.md").write_bytes(b"root")
    deep = tmp_path / ".deeplarge"
    for index in range(30):
        (deep / f"d{index:02d}").mkdir(parents=True)
        (deep / f"d{index:02d}" / f"f{index:02d}.txt").write_bytes(b"x")

    content = _content(_call(tmp_path, "glob", {
        "pattern": "*", "path": ".", "max_results": 8}))
    paths = content.get("paths") or []
    if "ROOTLEVEL_TARGET.md" in paths:
        return

    # 允许「给出截断信号 + 可经游标到达根级」的形态。
    assert content.get("truncate_reason") is not None, content
    cursor = content.get("next_cursor")
    found = False
    for _page in range(20):
        if not cursor:
            break
        page = _content(_call(tmp_path, "glob", {
            "pattern": "*", "path": ".", "max_results": 8, "cursor": cursor}))
        if "ROOTLEVEL_TARGET.md" in (page.get("paths") or []):
            found = True
            break
        nxt = page.get("next_cursor")
        if not nxt or nxt == cursor:
            break
        cursor = nxt
    assert found, "根级文件既不在首页、也不能经游标到达"


# ------------------------------------------------------------ H2：glob 同入参结果稳定
def test_h2_glob_stable_across_repeats(tmp_path):
    (tmp_path / "UNIQUE_TARGET_XYZ.md").write_bytes(b"u")
    for index in range(12):
        (tmp_path / f"n{index:02d}.txt").write_bytes(b"x")

    observations = []
    for _run in range(3):
        content = _content(_call(tmp_path, "glob", {
            "pattern": "UNIQUE_TARGET_XYZ.md", "path": "."}))
        hit = "UNIQUE_TARGET_XYZ.md" in (content.get("paths") or [])
        observations.append((hit, bool(content.get("truncated")),
                             content.get("truncate_reason")))

    hits = [item[0] for item in observations]
    if all(hits):
        return
    assert not any(hits), f"结果集合不稳定（一次 0 命中一次命中）: {observations}"
    for _hit, truncated, reason in observations:
        assert truncated and reason, observations


# ------------------------------------------------------------ P3：bash capture_stderr + 空输出诊断
def test_p3_bash_capture_stderr_and_empty_output_diagnosis(tmp_path, monkeypatch):
    monkeypatch.setenv("EUREKA_BASH_TIMEOUT_S", "5")

    stderr_result = _call(tmp_path, "bash", {
        "script": "pass\n", "interpreter": "python",
        "capture_stderr": True, "timeout_s": 5})
    assert stderr_result.get("ok") is True, stderr_result
    stderr_content = _content(stderr_result)
    assert "stderr" in stderr_content, stderr_content
    assert isinstance(stderr_content.get("stderr"), str), stderr_content

    blank = _call(tmp_path, "bash", {
        "script": "pass\n", "interpreter": "python", "timeout_s": 5})
    assert blank.get("ok") is True, blank
    blank_content = _content(blank)
    assert blank_content.get("exit_code") == 0, blank_content
    assert blank_content.get("stdout") == "", blank_content
    assert blank_content.get("failure_class") or blank_content.get("diagnosis"), blank_content


# ------------------------------------------------------------ A4：read UTF-16LE 不再判 binary（磁盘已修，锁定）
def test_a4_read_utf16le_not_binary(tmp_path):
    text = "UTF16 文本行一\n第二行\n"
    target = tmp_path / "u16le.md"
    target.write_bytes(text.encode("utf-16"))  # 带 BOM，Windows/跨平台一致

    content = _content(_call(tmp_path, "read", {"path": "u16le.md"}))

    assert content.get("binary") is not True, content
    assert content.get("text") == text, content


# ------------------------------------------------------------ A5：read 混编不静默（warning 或 low）
def test_a5_read_mixed_encoding_not_silent(tmp_path):
    raw = "# 头部 UTF8 段\n".encode("utf-8") + "主线程乙标记GBK段\n".encode("gbk")
    target = tmp_path / "mixed.md"
    target.write_bytes(raw)

    content = _content(_call(tmp_path, "read", {"path": "mixed.md"}))

    # 混编无法两全时，至少要给 low 置信或 warning，不得静默。
    assert content.get("warning") or content.get("confidence") == "low", content

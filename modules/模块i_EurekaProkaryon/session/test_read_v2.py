"""P2 read v2（结构化只读）+ 通道路由断言（INJ02 W2 后叶 P2）。

覆盖：
1. 默认行为逐字兼容：``{"path": ...}`` 返回完整 text（新字段 additive）。
2. ``offset`` / ``limit`` 0-based 行截取 + ``truncated`` / ``lines_total``。
3. ``line_numbers=true``：1-based 行号前缀（含 offset 起点）。
4. 编码：GBK 文件 ``auto`` / ``native`` 可读（Windows）；``utf-8`` 严格失败。
5. 权限不变：缺 agent → ``tool_not_allowed``；任意 agent 全仓可读。
6. 二进制 / 超大：``binary=true`` + 空 text；4MB 上限 ``file_too_large``。
7. 通道路由：bash 工具描述含结构化文件工具 / argv / script 指引。

红先证（两跑制）：改前（无 offset/limit/encoding 语义）本文件 5+ 用例 RED；
改后 GREEN。时间墙：session/conftest.py（单用例 ≤30s、整轮 ≤120s）。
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


def _ctx(agent: str | None = "eureka") -> dict:
    session = SimpleNamespace(halt=threading.Event())
    if agent is not None:
        session.agent = agent
    return {"service": object(), "session": session}


def _call(root, rel: str, **args) -> dict:
    token = bt.CURRENT_REPO_ROOT.set(str(root))
    try:
        return bt.dispatch_tool("read", {"path": rel, **args}, context=_ctx())
    finally:
        bt.CURRENT_REPO_ROOT.reset(token)


# ------------------------------------------------------------ 1. 默认兼容
def test_default_returns_full_text_and_additive_fields(tmp_path):
    (tmp_path / "sample.txt").write_bytes("第一行\n第二行\n".encode("utf-8"))

    result = _call(tmp_path, "sample.txt")

    assert result["ok"] is True, result
    content = result["content"]
    assert content["path"] == "sample.txt"
    assert content["text"] == "第一行\n第二行\n"
    assert content["offset"] == 0
    assert content["limit"] is None
    assert content["truncated"] is False
    assert content["lines_total"] == 2
    assert content["encoding_used"]


# ------------------------------------------------------------ 2. offset / limit
def test_offset_limit_slice(tmp_path):
    (tmp_path / "lines.txt").write_bytes("L0\nL1\nL2\nL3\n".encode("utf-8"))

    result = _call(tmp_path, "lines.txt", offset=1, limit=2)

    assert result["ok"] is True, result
    content = result["content"]
    assert content["text"] == "L1\nL2\n"
    assert content["lines_total"] == 4
    assert content["offset"] == 1
    assert content["limit"] == 2
    assert content["truncated"] is True


def test_offset_beyond_eof_is_empty(tmp_path):
    (tmp_path / "short.txt").write_bytes(b"only\n")

    content = _call(tmp_path, "short.txt", offset=5)["content"]

    assert content["text"] == ""
    assert content["truncated"] is True


# ------------------------------------------------------------ 3. line_numbers
def test_line_numbers_one_based_with_offset(tmp_path):
    (tmp_path / "numbered.txt").write_bytes(b"a\nb\nc\n")

    content = _call(tmp_path, "numbered.txt", offset=1, limit=2,
                    line_numbers=True)["content"]

    assert content["text"] == "2: b\n3: c\n"


def test_line_numbers_default_off(tmp_path):
    (tmp_path / "plain.txt").write_bytes(b"a\nb\n")

    content = _call(tmp_path, "plain.txt")["content"]

    assert content["text"] == "a\nb\n"


# ------------------------------------------------------------ 4. 编码
@pytest.mark.skipif(os.name != "nt", reason="native=mbcs 仅在 Windows 可复算")
def test_gbk_file_auto_and_native(tmp_path):
    raw = "中文行\n第二行\n".encode("gbk")
    (tmp_path / "gbk.txt").write_bytes(raw)

    auto = _call(tmp_path, "gbk.txt")["content"]
    assert "中文行" in auto["text"], auto
    assert auto["encoding_used"] in ("mbcs", "gbk", "cp936")

    native = _call(tmp_path, "gbk.txt", encoding="native")["content"]
    assert native["text"] == "中文行\n第二行\n"


def test_utf8_strict_encoding_rejects_gbk(tmp_path):
    (tmp_path / "gbk2.txt").write_bytes("中文".encode("gbk"))

    content = _call(tmp_path, "gbk2.txt", encoding="utf-8")["content"]

    assert content["binary"] is True
    assert content["text"] == ""
    assert "utf-8" in content["hint"]


# ------------------------------------------------------------ 5. 权限不变
def test_missing_agent_is_tool_not_allowed(tmp_path):
    (tmp_path / "x.txt").write_text("x", encoding="utf-8")

    token = bt.CURRENT_REPO_ROOT.set(str(tmp_path))
    try:
        result = bt.dispatch_tool("read", {"path": "x.txt"}, context=_ctx(None))
    finally:
        bt.CURRENT_REPO_ROOT.reset(token)

    assert result["ok"] is False
    assert result["error_code"] == "tool_not_allowed"


def test_any_agent_can_read_repo_wide(tmp_path):
    (tmp_path / "public_note.txt").write_bytes(b"readable")

    result = _call(tmp_path, "public_note.txt")

    assert result["ok"] is True, result
    assert result["content"]["text"] == "readable"


# ------------------------------------------------------------ 6. 二进制 / 超大
def test_binary_nul_returns_empty_text(tmp_path):
    (tmp_path / "bin.dat").write_bytes(b"\x00\x01\x02abc")

    content = _call(tmp_path, "bin.dat")["content"]

    assert content["binary"] is True
    assert content["text"] == ""
    assert content["hint"]


def test_large_file_is_paginated_not_rejected(tmp_path):
    # 人类裁决（翻页轮）：>MAX_READ_BYTES 不再 file_too_large，改为分页可读（含 next_offset）。
    line = b"x" * 1023 + b"\n"
    data = line * ((bt.MAX_READ_BYTES // 1024) + 20)
    (tmp_path / "big.txt").write_bytes(data)

    result = _call(tmp_path, "big.txt")

    assert result["ok"] is True, result
    content = result["content"]
    assert content.get("large_file") is True
    assert content["truncated"] is True
    assert content["next_offset"] is not None
    assert len(content["text"].splitlines()) <= bt.READ_DEFAULT_LIMIT


# ------------------------------------------------------------ 7. 通道路由
def test_bash_description_routes_to_structured_tools(tmp_path):
    spec = next(item for item in bt._BASE_TOOL_SPECS
                if item["function"]["name"] == "bash")
    description = spec["function"]["description"]

    assert "read/write/edit/grep/glob/list" in description
    assert "argv" in description
    assert "script" in description


def test_read_spec_has_v2_parameters():
    spec = next(item for item in bt._BASE_TOOL_SPECS
                if item["function"]["name"] == "read")
    properties = spec["function"]["parameters"]["properties"]

    assert set(properties) == {"path", "offset", "limit", "line_numbers", "encoding"}
    assert spec["function"]["parameters"]["required"] == ["path"]
    assert properties["encoding"]["enum"] == ["auto", "utf-8", "native"]

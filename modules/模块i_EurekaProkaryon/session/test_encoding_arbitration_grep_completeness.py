"""P0 红先证：编码候选仲裁（PUA）+ grep 完备性（uncertain_encoding）。

覆盖：
- P0-2 read：Big5 字节按 gb18030 误吞 → 经 PUA 仲裁落 big5、confident、无 PUA。
- P0-2 grep：只放 Big5 文件 → 1 命中、state=FOUND。
- P0-1 grep：混编不可解文件 → 0 命中但 INCOMPLETE（不反向担保 trust）。
- 回归：GBK read/grep 正常；UTF-8/UTF-16 read 不变；runner `_read_text` 等价于 decode_text。

全部走 walk 路径（清空 rg/parallel/manifest/claim 相关 env）。
"""

from __future__ import annotations

import os
import sys
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools  # noqa: E402
import encoding_utils as eu  # noqa: E402

_ENVS = ("EUREKA_SEARCH_RG", "EUREKA_RG_PATH", "EUREKA_SEARCH_MANIFEST",
         "EUREKA_SEARCH_PARALLEL", "EUREKA_SEARCH_EXCLUDE",
         "EUREKA_SEARCH_MAX_FILES", "EUREKA_SEARCH_TIMEOUT_S",
         "EUREKA_SEARCH_CLAIM")

BIG5_TEXT = "\u85cf\u66f8\u95a3\u6a13\u4e01\u7e41\u9ad4\u4e2d\u6587\n"  # 藏書閣樓丁繁體中文
BIG5_NEEDLE = "\u85cf\u66f8\u95a3\u6a13\u4e01"                           # 藏書閣樓丁
MIXED = "ASCII\u5934\n".encode("utf-8") + "\u9e92\u9e9f\u8d1f\u4e66\u5c3e\u6bb5\u4e11\n".encode("gbk")
MIXED_NEEDLE = "\u9e92\u9e9f\u8d1f\u4e66\u5c3e\u6bb5\u4e11"             # 麒麟负书尾段丑

_BIG = 10 * 1024 * 1024


def _pua(text: str) -> int:
    return sum(1 for ch in text if 0xE000 <= ord(ch) <= 0xF8FF)


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for key in _ENVS:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture()
def repo(tmp_path, monkeypatch):
    monkeypatch.setattr(builtin_tools, "REPO_ROOT", str(tmp_path))
    return tmp_path


def _dot(name, args):
    return builtin_tools.dispatch_tool(
        name, args, context={"session": SimpleNamespace(agent="eureka")})


# ------------------------------------------------------------- P0-2 read 仲裁
def test_big5_decode_arbitrated_to_big5_no_pua():
    raw = BIG5_TEXT.encode("big5")
    d = eu.decode_text(raw)
    assert d.is_binary is False, d
    assert d.encoding == "big5", d
    assert d.confident is True, d
    assert BIG5_NEEDLE in d.text, d.text
    assert _pua(d.text) == 0, d.text


def test_big5_read_tool_reports_big5(repo):
    (repo / "b5.txt").write_bytes(BIG5_TEXT.encode("big5"))
    content = _dot("read", {"path": "b5.txt"})["content"]
    assert content.get("binary") is not True, content
    assert content["text"] == BIG5_TEXT, content
    assert content["encoding_used"] == "big5", content


# ------------------------------------------------------------- P0-2 grep 命中
def test_big5_grep_finds_needle(repo):
    (repo / "b5.txt").write_bytes(BIG5_TEXT.encode("big5"))
    r = _dot("grep", {"pattern": BIG5_NEEDLE, "path": "."})
    assert r["ok"] is True, r
    c = r["content"]
    assert c["engine"] == "walk", c
    assert c["match_count"] == 1, c
    assert c["state"] == "FOUND", c


# --------------------------------------------- P0-1 反向担保假阴性 → INCOMPLETE
def test_mixed_encoding_grep_not_trusted(repo):
    (repo / "mixed.txt").write_bytes(MIXED)
    r = _dot("grep", {"pattern": MIXED_NEEDLE, "path": "."})
    c = r["content"]
    assert c["match_count"] == 0, c
    assert r["ok"] is False, r
    assert c["state"] == "INCOMPLETE", c
    assert c["claim"] == "no_match_not_proven", c
    assert r.get("error_code") == "search_incomplete", r
    assert c["next_action"] != "trust", c
    assert c["coverage"]["skipped"]["uncertain_encoding"] >= 1, c["coverage"]


# --------------------------------------------------------------------- 回归
def test_gbk_read_still_confident_gb18030(repo):
    raw = "\u4e2d\u6587\u884c\n\u7b2c\u4e8c\u884c\n".encode("gbk")
    (repo / "gbk.txt").write_bytes(raw)
    content = _dot("read", {"path": "gbk.txt"})["content"]
    assert content.get("binary") is not True, content
    assert content["text"] == "\u4e2d\u6587\u884c\n\u7b2c\u4e8c\u884c\n", content
    assert content["encoding_used"] in ("gb18030", "mbcs"), content
    d = eu.decode_text(raw)
    assert d.confident is True and d.encoding == "gb18030", d


def test_gbk_grep_finds_needle(repo):
    (repo / "gbk.txt").write_bytes("\u4e2d\u6587\u884c\n\u7b2c\u4e8c\u884c\n".encode("gbk"))
    r = _dot("grep", {"pattern": "\u4e2d\u6587\u884c", "path": "."})
    c = r["content"]
    assert r["ok"] is True, r
    assert c["match_count"] == 1, c
    assert c["state"] == "FOUND", c


def test_utf8_and_utf16_read_unchanged(repo):
    (repo / "u8.txt").write_bytes("\u6587\u672c\n".encode("utf-8"))
    (repo / "u16.txt").write_bytes("\u4e2d\u6587\u5185\u5bb9\n".encode("utf-16"))
    r8 = _dot("read", {"path": "u8.txt"})["content"]
    r16 = _dot("read", {"path": "u16.txt"})["content"]
    assert r8.get("binary") is not True and r8["text"] == "\u6587\u672c\n", r8
    assert r16.get("binary") is not True and r16["text"] == "\u4e2d\u6587\u5185\u5bb9\n", r16
    assert r16["encoding_used"].lower().startswith("utf-16"), r16


def test_runner_read_text_equivalent_to_decode_text(tmp_path):
    src = builtin_tools._SEARCH_RUNNER
    prefix = src.split("\ndef main(")[0]
    ns: dict = {}
    exec(prefix, ns)  # noqa: S102 - 测试内运行冻结 runner 前缀
    read_text = ns["_read_text"]
    corpora = {
        "utf8": "\u4e2d\u6587\u884c\n".encode("utf-8"),
        "gbk": "\u4e2d\u6587\u884c\n".encode("gbk"),
        "big5": BIG5_TEXT.encode("big5"),
        "utf16": "\u4e2d\u6587\u884c\n".encode("utf-16"),
        "latin1": b"caf\xe9 r\xe9sum\xe9\n",
        "binary": b"\x00\x01\x02abc\x00",
    }
    for tag, raw in corpora.items():
        path = tmp_path / ("corpus_" + tag + ".bin")
        path.write_bytes(raw)
        decoded = eu.decode_text(raw)
        got = read_text(str(path), _BIG)
        if decoded.is_binary:
            assert got is None, (tag, got)
        else:
            assert got == decoded.text, (tag, got, decoded.text)

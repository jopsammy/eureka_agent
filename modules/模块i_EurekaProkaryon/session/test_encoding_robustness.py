"""编码鲁棒性端到端回归（Leaf-D · 独立对抗 / 红先证测试作者）。

背景：read / write / edit / patch / bash / glob / list 正在并行接线到共享编码层
``encoding_utils.py``（已存在且冻结）。本文件针对**目标行为**编写，实现落地前应大量
RED——这正是红先证证据。**本文件不改动任何源码**。

冻结契约（实现与测试共享，逐条断言）：
- 写入：edit / patch / write 对**已存在文本文件保留原编码 + 原 BOM**；新建文件 UTF-8。
- 写侧 fail-loud typed 错误码：edit/patch 目标二进制 → ``encoding_binary``；
  edit/patch 编码低置信（latin-1 等）→ ``encoding_undetected``；
  encode 不可表示 → ``encoding_unrepresentable``。
- ``write`` 返回 ``content["encoding"]``：新建 / 覆盖二进制 → ``utf-8``；
  覆盖文本 → 原编码（以共享层判定名为准）。
- read：UTF-16/32（含 BOM）不当二进制；UTF-8 BOM 去除；GBK auto 正确；
  ``encoding="utf-8"`` 严格拒绝 GBK → binary；大文件窗口 ``encoding_used`` 不谎报
  ``utf-8``；二进制(NUL) → ``binary=True``；低置信 latin-1 不阻断。
- bash：UTF-16 BOM / GBK 输出正确解码。
- glob / list：中文文件名正确呈现（精确字符串相等）。
- 等价性：``_SEARCH_RUNNER._read_text`` 与 ``encoding_utils.decode_text`` 等价。

红先证（两跑制）：实现接线前 → 多数用例 RED；接线后 → 全绿。
时间墙：session/conftest.py（单用例 ≤30s、整轮 ≤120s）。
"""

from __future__ import annotations

import codecs
import os
import sys
import threading
from types import SimpleNamespace

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import builtin_tools as bt  # noqa: E402
import encoding_utils as eu  # noqa: E402

_BIG = 10 * 1024 * 1024


def _ctx(agent: str | None = "eureka") -> dict:
    session = SimpleNamespace(halt=threading.Event())
    if agent is not None:
        session.agent = agent
    return {"service": object(), "session": session}


def _dispatch(root, name: str, args: dict, agent: str | None = "eureka") -> dict:
    token = bt.CURRENT_REPO_ROOT.set(str(root))
    try:
        return bt.dispatch_tool(name, args, context=_ctx(agent))
    finally:
        bt.CURRENT_REPO_ROOT.reset(token)


# =============================================================== read
def test_read_utf16_le_bom_not_binary(tmp_path):
    raw = "中文内容\n".encode("utf-16")  # 自带 LE BOM
    (tmp_path / "u16.txt").write_bytes(raw)

    content = _dispatch(tmp_path, "read", {"path": "u16.txt"})["content"]

    assert content.get("binary") is not True, content
    assert content["text"] == "中文内容\n"
    assert content["encoding_used"].lower().startswith("utf-16"), content


def test_read_utf32_bom_not_binary(tmp_path):
    raw = "宽字符\n".encode("utf-32")  # 自带 BOM
    (tmp_path / "u32.txt").write_bytes(raw)

    content = _dispatch(tmp_path, "read", {"path": "u32.txt"})["content"]

    assert content.get("binary") is not True, content
    assert content["text"] == "宽字符\n"
    assert content["encoding_used"].lower().startswith("utf-32"), content


def test_read_utf8_bom_stripped(tmp_path):
    (tmp_path / "u8bom.txt").write_bytes("文本\n".encode("utf-8-sig"))

    content = _dispatch(tmp_path, "read", {"path": "u8bom.txt"})["content"]

    assert content.get("binary") is not True, content
    assert content["text"] == "文本\n"
    assert "\ufeff" not in content["text"]


def test_read_gbk_auto_correct_encoding_used(tmp_path):
    (tmp_path / "gbk.txt").write_bytes("中文行\n第二行\n".encode("gbk"))

    content = _dispatch(tmp_path, "read", {"path": "gbk.txt"})["content"]

    assert content.get("binary") is not True, content
    assert content["text"] == "中文行\n第二行\n"
    assert content["encoding_used"] in ("gb18030", "mbcs"), content


def test_read_utf8_strict_rejects_gbk_as_binary(tmp_path):
    (tmp_path / "gbk_strict.txt").write_bytes("中文".encode("gbk"))

    content = _dispatch(tmp_path, "read",
                        {"path": "gbk_strict.txt", "encoding": "utf-8"})["content"]

    assert content["binary"] is True, content
    assert content["text"] == ""


def test_read_binary_nul_is_binary(tmp_path):
    (tmp_path / "bin.dat").write_bytes(b"\x00\x01\x02abc\x00")

    content = _dispatch(tmp_path, "read", {"path": "bin.dat"})["content"]

    assert content["binary"] is True, content
    assert content["text"] == ""


def test_read_low_confidence_latin1_not_blocking(tmp_path):
    raw = b"caf\xe9 r\xe9sum\xe9\n"
    (tmp_path / "latin1.txt").write_bytes(raw)

    result = _dispatch(tmp_path, "read", {"path": "latin1.txt"})
    content = result["content"]

    assert result["ok"] is True, result
    assert content.get("binary") is not True, content
    assert content["text"] == raw.decode("latin-1")
    # 契约允许（非强制）附带 warning；若存在必须是非空字符串。
    if "warning" in content:
        assert isinstance(content["warning"], str) and content["warning"]


def test_read_large_gbk_encoding_not_lie(tmp_path):
    line = "中文行\n".encode("gbk")
    data = line * (bt.MAX_READ_BYTES // len(line) + 100)
    assert len(data) > bt.MAX_READ_BYTES
    (tmp_path / "big_gbk.txt").write_bytes(data)

    content = _dispatch(tmp_path, "read", {"path": "big_gbk.txt"})["content"]

    assert content.get("large_file") is True, content
    assert content["encoding_used"] != "utf-8", content
    assert content["encoding_used"] in ("gb18030", "mbcs"), content
    assert content["text"].split("\n")[0] == "中文行", content["text"][:80]


def test_read_large_utf16_encoding_not_lie(tmp_path):
    line = "中文行\n".encode("utf-16-le")
    data = codecs.BOM_UTF16_LE + line * (bt.MAX_READ_BYTES // len(line) + 100)
    assert len(data) > bt.MAX_READ_BYTES
    (tmp_path / "big_u16.txt").write_bytes(data)

    content = _dispatch(tmp_path, "read", {"path": "big_u16.txt"})["content"]

    assert content.get("large_file") is True, content
    assert content["encoding_used"].lower().startswith("utf-16"), content
    assert content["text"].split("\n")[0] == "中文行", content["text"][:80]


# =============================================================== write
def test_write_new_file_reports_utf8(tmp_path):
    result = _dispatch(tmp_path, "write", {"path": "new.txt", "content": "新建内容\n"})

    assert result["ok"] is True, result
    assert result["content"]["encoding"] == "utf-8", result
    assert (tmp_path / "new.txt").read_bytes() == "新建内容\n".encode("utf-8")


def test_write_overwrite_utf8_text_reports_utf8(tmp_path):
    target = tmp_path / "utf8.txt"
    target.write_bytes("旧内容\n".encode("utf-8"))

    result = _dispatch(tmp_path, "write", {"path": "utf8.txt", "content": "新内容\n"})

    assert result["ok"] is True, result
    assert result["content"]["encoding"] == "utf-8", result
    assert target.read_bytes() == "新内容\n".encode("utf-8")


def test_write_overwrite_gbk_text_preserves_encoding(tmp_path):
    target = tmp_path / "gbk_w.txt"
    original = "原始行\n".encode("gbk")
    target.write_bytes(original)
    expected = eu.decode_text(original).encoding  # 共享层判定名（gb18030）
    new_text = "替换内容行\n"

    result = _dispatch(tmp_path, "write", {"path": "gbk_w.txt", "content": new_text})

    assert result["ok"] is True, result
    assert result["content"]["encoding"] == expected, result
    assert target.read_bytes().decode("gbk") == new_text


def test_write_overwrite_binary_refused_then_optin(tmp_path):
    """H1b 冻结不变量 3：二进制默认拒绝；force / 显式 encoding 才可覆盖。"""
    target = tmp_path / "bin_w.dat"
    original = b"\x00\x01\x02\xff"
    target.write_bytes(original)

    refused = _dispatch(tmp_path, "write", {"path": "bin_w.dat", "content": "文本\n"})
    assert refused["ok"] is False, refused
    assert refused["error_code"] == "binary_overwrite_refused", refused
    assert target.read_bytes() == original, "默认拒绝时文件字节不得变化"

    target.write_bytes(original)
    forced = _dispatch(
        tmp_path, "write", {"path": "bin_w.dat", "content": "文本\n", "force": True})
    assert forced["ok"] is True, forced
    assert forced["content"]["encoding"] == "utf-8", forced
    assert target.read_bytes() == "文本\n".encode("utf-8")

    target.write_bytes(original)
    explicit = _dispatch(
        tmp_path, "write", {"path": "bin_w.dat", "content": "文本\n", "encoding": "utf-8"})
    assert explicit["ok"] is True, explicit
    assert explicit["content"]["encoding"] == "utf-8", explicit
    assert target.read_bytes() == "文本\n".encode("utf-8")


def test_write_overwrite_utf16_preserves_bom(tmp_path):
    target = tmp_path / "u16_w.txt"
    original = "旧行\n".encode("utf-16")
    target.write_bytes(original)
    expected = eu.decode_text(original).encoding  # "utf-16"

    result = _dispatch(tmp_path, "write", {"path": "u16_w.txt", "content": "新行\n"})

    assert result["ok"] is True, result
    assert result["content"]["encoding"] == expected, result
    raw = target.read_bytes()
    assert raw.startswith(codecs.BOM_UTF16_LE), raw[:4]
    assert raw.decode("utf-16") == "新行\n"


# =============================================================== edit
def test_edit_utf16_preserves_encoding_and_bom(tmp_path):
    target = tmp_path / "edit_u16.txt"
    target.write_bytes("abc 旧\n".encode("utf-16"))

    result = _dispatch(tmp_path, "edit",
                       {"path": "edit_u16.txt", "oldString": "旧", "newString": "新"})

    assert result["ok"] is True, result
    assert result["content"]["replacements"] == 1, result
    raw = target.read_bytes()
    assert raw.startswith(codecs.BOM_UTF16_LE), raw[:4]
    assert raw.decode("utf-16") == "abc 新\n"


def test_edit_binary_target_raises_encoding_binary(tmp_path):
    (tmp_path / "edit_bin.dat").write_bytes(b"\x00\x01\x02\xff abc")

    result = _dispatch(tmp_path, "edit",
                       {"path": "edit_bin.dat", "oldString": "abc", "newString": "x"})

    assert result["ok"] is False, result
    assert result["error_code"] == "encoding_binary", result


def test_edit_low_confidence_latin1_raises_encoding_undetected(tmp_path):
    (tmp_path / "edit_l1.txt").write_bytes(b"caf\xe9 r\xe9sum\xe9\n")

    result = _dispatch(tmp_path, "edit",
                       {"path": "edit_l1.txt", "oldString": "caf",
                        "newString": "CAF"})

    assert result["ok"] is False, result
    assert result["error_code"] == "encoding_undetected", result


def _install_fake_latin1_decoder(monkeypatch):
    """让 decode_text 对任意字节返回「latin-1 且高置信」的 Decoded（仅测试内）。

    兼容两种常见导入形态：``encoding_utils.decode_text`` 模块属性调用，以及
    ``from encoding_utils import decode_text`` 直接绑定到 builtin_tools 属性。
    """
    real = eu.decode_text

    def fake(data):
        return eu.Decoded(text=bytes(data).decode("latin-1"), encoding="latin-1",
                          bom=b"", is_binary=False, confident=True)

    monkeypatch.setattr(eu, "decode_text", fake)
    for attr in list(vars(bt)):
        try:
            value = getattr(bt, attr)
        except AttributeError:
            continue
        if value is real:
            monkeypatch.setattr(bt, attr, fake)


def test_edit_unrepresentable_raises_typed_error(tmp_path, monkeypatch):
    (tmp_path / "edit_repr.txt").write_bytes(b"abc\n")
    _install_fake_latin1_decoder(monkeypatch)

    result = _dispatch(tmp_path, "edit",
                       {"path": "edit_repr.txt", "oldString": "abc",
                        "newString": "abc\U0001F600"})  # 😀 不在 latin-1

    assert result["ok"] is False, result
    assert result["error_code"] == "encoding_unrepresentable", result


# =============================================================== patch
def test_patch_utf16_preserves_encoding_and_bom(tmp_path):
    target = tmp_path / "patch_u16.txt"
    target.write_bytes("a\nb\nc\n".encode("utf-16"))
    diff = ("--- a/patch_u16.txt\n+++ b/patch_u16.txt\n"
            "@@ -1,3 +1,3 @@\n a\n-b\n+B\n c\n")

    result = _dispatch(tmp_path, "patch", {"path": "patch_u16.txt", "patch": diff})

    assert result["ok"] is True, result
    assert result["content"]["hunks"] == 1, result
    raw = target.read_bytes()
    assert raw.startswith(codecs.BOM_UTF16_LE), raw[:4]
    assert raw.decode("utf-16") == "a\nB\nc\n"


def test_patch_binary_target_raises_encoding_binary(tmp_path):
    (tmp_path / "patch_bin.dat").write_bytes(b"\x00\x01\x02\xff\nabc\n")
    diff = ("--- a/patch_bin.dat\n+++ b/patch_bin.dat\n"
            "@@ -2 +2 @@\n-abc\n+xyz\n")

    result = _dispatch(tmp_path, "patch", {"path": "patch_bin.dat", "patch": diff})

    assert result["ok"] is False, result
    assert result["error_code"] == "encoding_binary", result


def test_patch_low_confidence_latin1_raises_encoding_undetected(tmp_path):
    (tmp_path / "patch_l1.txt").write_bytes(b"caf\xe9\n")
    diff = ("--- a/patch_l1.txt\n+++ b/patch_l1.txt\n"
            "@@ -1 +1 @@\n-caf\xe9\n+CAF\n")

    result = _dispatch(tmp_path, "patch", {"path": "patch_l1.txt", "patch": diff})

    assert result["ok"] is False, result
    assert result["error_code"] == "encoding_undetected", result


def test_patch_unrepresentable_raises_typed_error(tmp_path, monkeypatch):
    (tmp_path / "patch_repr.txt").write_bytes(b"abc\n")
    _install_fake_latin1_decoder(monkeypatch)
    diff = ("--- a/patch_repr.txt\n+++ b/patch_repr.txt\n"
            "@@ -1 +1 @@\n-abc\n+abc\U0001F600\n")

    result = _dispatch(tmp_path, "patch", {"path": "patch_repr.txt", "patch": diff})

    assert result["ok"] is False, result
    assert result["error_code"] == "encoding_unrepresentable", result


# =============================================================== bash
def test_bash_utf16_bom_output_decoded(tmp_path):
    argv = [sys.executable, "-c",
            "import sys;sys.stdout.buffer.write('中文输出'.encode('utf-16'))"]

    result = _dispatch(tmp_path, "bash", {"argv": argv})

    assert result["ok"] is True, result
    assert result["content"]["stdout"].strip() == "中文输出", result["content"]["stdout"]


def test_bash_gbk_output_decoded(tmp_path):
    argv = [sys.executable, "-c",
            "import sys;sys.stdout.buffer.write('中文输出'.encode('gbk'))"]

    result = _dispatch(tmp_path, "bash", {"argv": argv})

    assert result["ok"] is True, result
    assert result["content"]["stdout"].strip() == "中文输出", result["content"]["stdout"]


# =============================================================== glob / list
def test_glob_chinese_filename_exact(tmp_path):
    (tmp_path / "中文文件.txt").write_bytes(b"x")

    result = _dispatch(tmp_path, "glob", {"path": ".", "pattern": "*.txt"})

    assert result["ok"] is True, result
    assert "中文文件.txt" in result["content"]["paths"], result["content"]


def test_list_chinese_filename_exact(tmp_path):
    (tmp_path / "中文文件.txt").write_bytes(b"x")
    (tmp_path / "中文目录").mkdir()

    result = _dispatch(tmp_path, "list", {"path": ".", "depth": 1})

    assert result["ok"] is True, result
    names = [entry["name"] for entry in result["content"]["entries"]]
    assert "中文文件.txt" in names, names
    assert "中文目录/" in names, names


# =============================================================== runner 等价性
def _load_search_runner_read_text():
    src = bt._SEARCH_RUNNER
    prefix = src.split("\ndef main(")[0]
    ns: dict = {}
    exec(prefix, ns)  # noqa: S102 - 测试内运行冻结 runner 前缀
    return ns["_read_text"]


def test_search_runner_read_text_equivalent_to_decode_text(tmp_path):
    read_text = _load_search_runner_read_text()
    corpora = {
        "utf8": "中文行\n".encode("utf-8"),
        "gbk": "中文行\n".encode("gbk"),
        "utf16": "中文行\n".encode("utf-16"),
        "utf8bom": "x\n".encode("utf-8-sig"),
        "latin1": b"caf\xe9 r\xe9sum\xe9\n",
        "binary": b"\x00\x01\x02abc\x00",
    }
    for tag, raw in corpora.items():
        path = tmp_path / f"corpus_{tag}.bin"
        path.write_bytes(raw)
        decoded = eu.decode_text(raw)
        got = read_text(str(path), _BIG)
        if decoded.is_binary:
            assert got is None, (tag, got)
        else:
            assert got is not None, (tag, decoded)
            assert got == decoded.text, (tag, got, decoded.text)

# =============================================== 大文件头部边界截断（group-lead 整合加固）
def test_read_large_gbk_head_boundary_split_not_mojibake(tmp_path):
    # 行字节长 5（"中AB\n" gbk）；65536 % 5 == 1 -> 头部 64KB 恰在"中"中间截断。
    # 头部探测若直接 decode_text(head) 会落 latin-1 乱码；_probe_stream_codec 去尾重探修正。
    line = "中AB\n".encode("gbk")
    assert len(line) == 5 and 65536 % len(line) == 1
    data = line * (bt.MAX_READ_BYTES // len(line) + 100)
    assert len(data) > bt.MAX_READ_BYTES
    (tmp_path / "big_gbk_split.txt").write_bytes(data)

    content = _dispatch(tmp_path, "read", {"path": "big_gbk_split.txt"})["content"]

    assert content.get("large_file") is True, content
    assert content["encoding_used"] in ("gb18030", "mbcs"), content
    assert content["text"].split("\n")[0] == "中AB", content["text"][:80]

# =============================================== 窄编码 fail-loud（GBK 原字节 · 精化）
def test_edit_gbk_file_emoji_fails_loud(tmp_path):
    target = tmp_path / "gbk_edit.txt"
    original = "中文行\n".encode("gbk")
    target.write_bytes(original)

    result = _dispatch(tmp_path, "edit",
                       {"path": "gbk_edit.txt", "oldString": "中文", "newString": "中文😀"})

    assert result["ok"] is False, result
    assert result["error_code"] == "encoding_unrepresentable", result
    assert target.read_bytes() == original  # fail-loud：文件未被修改


def test_write_overwrite_gbk_emoji_fails_loud(tmp_path):
    target = tmp_path / "gbk_write.txt"
    original = "中文行\n".encode("gbk")
    target.write_bytes(original)

    result = _dispatch(tmp_path, "write",
                       {"path": "gbk_write.txt", "content": "新😀\n"})

    assert result["ok"] is False, result
    assert result["error_code"] == "encoding_unrepresentable", result
    assert target.read_bytes() == original


def test_edit_gb18030_4byte_file_emoji_ok(tmp_path):
    target = tmp_path / "gb18030_edit.txt"
    target.write_bytes("中文😀\n".encode("gb18030"))  # 真 gb18030 4 字节

    result = _dispatch(tmp_path, "edit",
                       {"path": "gb18030_edit.txt", "oldString": "中文",
                        "newString": "汉字😀"})

    assert result["ok"] is True, result
    assert target.read_bytes().decode("gb18030") == "汉字😀😀\n"


def test_write_overwrite_gb18030_4byte_file_emoji_ok(tmp_path):
    target = tmp_path / "gb18030_write.txt"
    target.write_bytes("旧😀\n".encode("gb18030"))

    result = _dispatch(tmp_path, "write",
                       {"path": "gb18030_write.txt", "content": "新😀\n"})

    assert result["ok"] is True, result
    assert target.read_bytes() == "新😀\n".encode("gb18030")

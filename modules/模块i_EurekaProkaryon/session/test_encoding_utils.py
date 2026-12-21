"""encoding_utils 单元测试（组级共享编码层，红先证）。

红先证（两跑制）：
1. RED：本文件先于 ``encoding_utils.py`` 落地前运行 → 集合期 ``ModuleNotFoundError``。
2. GREEN：实现落地后再运行 → 全绿。

覆盖：BOM 各态（UTF-32/16/8）/ 无 BOM UTF-16 启发 / 严格 utf-8 /
gb18030 / big5 直通 / 二进制 / 低置信 latin-1 / encode_like 保留 BOM 与不可表示 /
encode_new UTF-8 / classify_binary。纯标准库断言，无外部依赖。
"""

from __future__ import annotations

import codecs
import os
import sys

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

import encoding_utils as eu  # noqa: E402


# --------------------------------------------------------------- BOM 各态
def test_utf8_bom_decode_and_roundtrip():
    raw = "第一行\n第二行\n".encode("utf-8-sig")
    d = eu.decode_text(raw)
    assert d.is_binary is False
    assert d.confident is True
    assert d.encoding == "utf-8-sig"
    assert d.bom == codecs.BOM_UTF8
    assert d.text == "第一行\n第二行\n"
    # 保留原 BOM 回写
    assert eu.encode_like(d.text, d) == raw


def test_utf16_le_bom_decode_and_roundtrip():
    raw = "中文内容\n".encode("utf-16")  # 自带 LE BOM
    d = eu.decode_text(raw)
    assert d.is_binary is False
    assert d.confident is True
    assert d.encoding == "utf-16"
    assert d.bom == codecs.BOM_UTF16_LE
    assert d.text == "中文内容\n"
    assert eu.encode_like(d.text, d) == raw


def test_utf16_be_bom_decode_and_roundtrip():
    raw = codecs.BOM_UTF16_BE + "中文内容\n".encode("utf-16-be")
    d = eu.decode_text(raw)
    assert d.encoding == "utf-16"
    assert d.bom == codecs.BOM_UTF16_BE
    assert d.text == "中文内容\n"
    assert eu.encode_like(d.text, d) == raw


def test_utf32_bom_decode_and_roundtrip():
    raw = "wide\n".encode("utf-32")  # 自带 LE BOM（平台相关），用 decode 再编码校验
    d = eu.decode_text(raw)
    assert d.encoding == "utf-32"
    assert d.is_binary is False
    assert d.text == "wide\n"
    assert eu.encode_like(d.text, d) == raw


# ---------------------------------------------------- 无 BOM UTF-16 启发 / 二进制
def test_no_bom_utf16_le_ascii_not_binary():
    raw = "hello world\n".encode("utf-16-le")  # 无 BOM，NUL 在奇位
    d = eu.decode_text(raw)
    assert d.is_binary is False, d
    assert d.text == "hello world\n"
    assert d.encoding in ("utf-16-le", "utf-16-be")
    assert eu.encode_like(d.text, d) == raw


def test_binary_nul_is_binary():
    d = eu.decode_text(b"\x00\x01\x02\x03abc\x00")
    assert d.is_binary is True
    assert d.text == ""
    assert eu.classify_binary(b"\x00\x01\x02") is True


# --------------------------------------------------------------- 严格 utf-8 / gbk
def test_plain_utf8():
    raw = "plain utf8 文本\n".encode("utf-8")
    d = eu.decode_text(raw)
    assert d.encoding == "utf-8"
    assert d.bom == b""
    assert d.text == "plain utf8 文本\n"
    assert eu.encode_like(d.text, d) == raw


def test_gbk_decodes_as_gb18030_and_roundtrip():
    raw = "中文行\n第二行\n".encode("gbk")
    d = eu.decode_text(raw)
    assert d.is_binary is False
    assert d.confident is True
    assert d.encoding == "gb18030"
    assert d.text == "中文行\n第二行\n"
    assert eu.encode_like(d.text, d) == raw


# --------------------------------------------------------------- big5 直通（可行性）
def test_big5_encode_like_passthrough():
    # GBK 与 Big5 字节域重叠，自动探测优先 gb18030；这里验证 big5 作为编码能力可直通回写。
    text = "繁體中文"
    decoded = eu.Decoded(text=text, encoding="big5", bom=b"", is_binary=False,
                         confident=True, warning=None)
    body = eu.encode_like(text, decoded)
    assert body.decode("big5") == text


# --------------------------------------------------------------- 不可表示 fail-loud
def test_encode_like_unrepresentable_raises():
    # big5 不含表情 → 不可表示 → typed error（gb18030 为 Unicode 全集，几乎总能表示，
    # 故这里用 big5 明确验证 fail-loud 通路）。
    d = eu.Decoded(text="", encoding="big5", bom=b"", is_binary=False,
                   confident=True, warning=None)
    with pytest.raises(eu.EncodingError) as exc:
        eu.encode_like("含表情😀\n", d)
    assert exc.value.code == "encoding_unrepresentable"


def test_encode_like_unknown_encoding_raises():
    d = eu.Decoded(text="x", encoding="binary", bom=b"", is_binary=True,
                   confident=False, warning="w")
    with pytest.raises(eu.EncodingError) as exc:
        eu.encode_like("x", d)
    assert exc.value.code == "encoding_unrepresentable"


# --------------------------------------------------------------- 低置信 latin-1
def test_undetectable_latin1_low_confidence():
    # 单字节高位字节序列，gb18030/utf-8 都不成立 → latin-1 低置信，不阻断
    raw = b"caf\xe9 r\xe9sum\xe9\n"
    d = eu.decode_text(raw)
    assert d.is_binary is False
    assert d.confident is False
    assert d.encoding == "latin-1"
    assert d.warning
    assert d.text == raw.decode("latin-1")


# --------------------------------------------------------------- 新建文件 UTF-8
def test_encode_new_is_utf8():
    assert eu.encode_new("新建内容\n") == "新建内容\n".encode("utf-8")


def test_empty_is_utf8():
    d = eu.decode_text(b"")
    assert d.is_binary is False
    assert d.encoding == "utf-8"
    assert d.text == ""

# --------------------------------------------------------------- 窄编码 fail-loud（精化）
def test_narrow_codec_gbk_roundtrip_and_unrepresentable():
    raw = "中文行\n".encode("gbk")
    d = eu.decode_text(raw)
    # 对外记账仍为 gb18030（不破坏既有契约）
    assert d.encoding == "gb18030"
    # 写侧收窄到 gbk（能精确回写原字节）
    assert d.narrow_codec == "gbk", d
    assert eu.encode_like(d.text, d) == raw
    # GBK 不可表示 emoji → fail-loud（不再静默按 gb18030 4 字节写入）
    with pytest.raises(eu.EncodingError) as exc:
        eu.encode_like("含表情😀\n", d)
    assert exc.value.code == "encoding_unrepresentable"


def test_gb18030_4byte_not_narrowed_and_accepts_emoji():
    raw = "中文😀\n".encode("gb18030")  # 含 4 字节 emoji，非 GBK 可表示
    d = eu.decode_text(raw)
    assert d.encoding == "gb18030"
    assert d.narrow_codec is None, d          # 真 gb18030 字节不误收窄
    assert eu.encode_like(d.text, d) == raw
    # 真 gb18030 文件可表示 emoji → 成功
    assert eu.encode_like("新😀\n", d) == "新😀\n".encode("gb18030")

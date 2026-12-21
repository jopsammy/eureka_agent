"""共享编码层：Eureka Prokaryon 工具面编码判定的唯一真相源（纯标准库）。

探测优先级（BOM 必须先于 NUL/二进制判定）：

1. UTF-32 BOM（LE ``FF FE 00 00`` / BE ``00 00 FE FF``）
2. UTF-16 BOM（LE ``FF FE`` / BE ``FE FF``）
3. UTF-8 BOM（``EF BB BF``）
4. 严格 utf-8（含 NUL 的字节不当作纯 utf-8：真 UTF-8 文本不含 0x00）
5. 无 BOM 的 UTF-16 启发（NUL 字节奇偶分布，能判定才判）
6. NUL 仍然存在 → 二进制
7. 中文代码页候选 gb18030 / big5 / mbcs：同文去重后按 PUA（私用区）计数仲裁，最少者胜；
   并列按 gb18030 > big5 > mbcs；仅当胜者 PUA=0 且无并列时才 confident。
8. 仍不可 / 高控制 → 二进制；否则 latin-1 低置信度（``confident=False`` + warning）

设计取向：
- ``read`` 非破坏性 → best-effort：即使低置信也返回文本 + ``warning``，由调用方决定是否提示。
- 写侧（edit / patch / write）由调用方据 ``is_binary`` / ``confident`` 做 fail-loud；
  ``encode_like`` 只负责「按原编码严格回写并拼回原 BOM」，不可表示时抛 ``EncodingError``。

本模块不依赖任何第三方库。
"""

from __future__ import annotations

import dataclasses

__all__ = [
    "Decoded",
    "EncodingError",
    "decode_text",
    "encode_like",
    "encode_new",
    "classify_binary",
]

# BOM 常量（与 codecs 对齐，显式写死避免平台歧义）
_BOM_UTF32_BE = b"\x00\x00\xfe\xff"
_BOM_UTF32_LE = b"\xff\xfe\x00\x00"
_BOM_UTF16_BE = b"\xfe\xff"
_BOM_UTF16_LE = b"\xff\xfe"
_BOM_UTF8 = b"\xef\xbb\xbf"

# 文本允许出现的控制字符（其余控制字符计入「可疑」）
_CTRL_ALLOWED = "\t\n\r\f\b"


@dataclasses.dataclass
class Decoded:
    """一次解码结果。

    - ``text``：解码出的文本（``is_binary`` 时为空串）。
    - ``encoding``：判定/使用的编码名（``utf-8`` / ``utf-8-sig`` / ``utf-16`` /
      ``utf-16-le`` / ``utf-16-be`` / ``utf-32`` / ``gb18030`` / ``big5`` / ``mbcs`` /
      ``latin-1``；二进制时为 ``binary``）。
    - ``bom``：原文 BOM 字节（无 BOM 为 ``b""``），``encode_like`` 据此原样回写。
    - ``is_binary``：是否为二进制（不可解为文本）。
    - ``confident``：编码判定是否可靠（``False`` 时写侧应 fail-loud）。
    - ``warning``：给 LLM 的诊断说明（可空）。
    - ``narrow_codec``：能精确回写原字节的最窄编码（仅当记账编码是更宽的超集时用，
      如 gb18030 记账但原字节是合法 GBK → ``"gbk"``）。写侧据此 fail-loud；对外
      ``encoding`` 记账名不变。
    """

    text: str
    encoding: str
    bom: bytes
    is_binary: bool
    confident: bool
    warning: str | None = None
    narrow_codec: str | None = None


class EncodingError(Exception):
    """编码相关显式错误（typed）。

    ``code`` 取值：``encoding_unrepresentable``（内容无法用原编码表示）/
    ``encoding_undetected``（编码无法可靠判定，写侧使用）。
    """

    def __init__(self, code: str, message: str, *, encoding: str | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.encoding = encoding

    def __repr__(self) -> str:  # pragma: no cover - 诊断用
        return f"EncodingError(code={self.code!r}, encoding={self.encoding!r}, message={self.message!r})"


# --------------------------------------------------------------------- 辅助
def _as_bytes(data: bytes | bytearray) -> bytes:
    return data if isinstance(data, bytes) else bytes(data)


def _control_ratio(text: str) -> float:
    """可疑控制字符占位（排除 \\t\\n\\r\\f\\b）。"""
    sample = text[:4096]
    if not sample:
        return 0.0
    bad = sum(1 for ch in sample
              if (ord(ch) < 32 and ch not in _CTRL_ALLOWED) or ord(ch) == 0x7F)
    return bad / len(sample)


def _text_quality_ok(text: str) -> bool:
    """多字节编码（gb18030/big5/mbcs）接受前的质量门：无替换符、控制字符为零。

    真文本文件不应含游离控制字符；含 NUL / 控制字节的输入应走二进制判定。
    """
    if "\ufffd" in text:
        return False
    return _control_ratio(text) == 0.0


def _pua_count(text: str) -> int:
    """落在 Unicode 私用区（U+E000–U+F8FF）的字符数——候选编码仲裁信号。

    Big5 字节按 gb18030 解码合法但含 PUA，按 big5 解码则 PUA=0；故 PUA 最少者更可信。
    """
    return sum(1 for ch in text if 0xE000 <= ord(ch) <= 0xF8FF)


# 中文代码页候选：插入顺序即并列时的优先级（gb18030 > big5 > mbcs）。
_CHINESE_CODECS = ("gb18030", "big5", "mbcs")


def _probe_utf16_no_bom(data: bytes) -> tuple[str, str] | None:
    """无 BOM UTF-16 启发：按 NUL 字节奇偶分布判定端序，能判定才判。

    仅覆盖「ASCII 区间为主的 UTF-16」（NUL 富集）；CJK 密集的无 BOM UTF-16 无法
    可靠判定，交由二进制/latin-1 兜底（已知边界，不谎报）。
    """
    if len(data) < 4 or len(data) % 2 != 0:
        return None
    sample = data[:8192]
    total = len(sample)
    even = sample[0::2]
    odd = sample[1::2]
    nul_even = even.count(0)
    nul_odd = odd.count(0)
    total_nul = nul_even + nul_odd
    if total_nul / total < 0.10:
        return None
    if nul_odd > nul_even * 3 and nul_odd >= 2:
        codec = "utf-16-le"
    elif nul_even > nul_odd * 3 and nul_even >= 2:
        codec = "utf-16-be"
    else:
        return None
    try:
        text = data.decode(codec)
    except (UnicodeDecodeError, LookupError):
        return None
    if _control_ratio(text) > 0.0:
        return None
    return text, codec


def _binary(reason: str) -> Decoded:
    return Decoded(text="", encoding="binary", bom=b"", is_binary=True,
                   confident=False, warning=reason)


def _narrow_codec(data: bytes, text: str, codec: str) -> str | None:
    """能精确回写原字节的最窄编码（写侧用；不改变对外 ``encoding`` 记账名）。

    gb18030 是 GBK 超集：若原字节同时是合法 GBK 且解码结果一致（即原字节本就是 GBK），
    则写侧应按更窄的 GBK 编码——这样「原编码不可表示」（如 emoji）时 fail-loud，而不是
    静默按 gb18030 的 4 字节写入。
    - big5：记账名本身即 big5（无更窄超集），显式标注 ``"big5"``（等同不改变行为）。
    - mbcs / 其它：返回 None（沿用记账编码）。
    """
    if codec == "gb18030":
        try:
            if data.decode("gbk") == text:
                return "gbk"
        except (UnicodeDecodeError, LookupError):
            return None
        return None
    if codec == "big5":
        return "big5"
    return None


# --------------------------------------------------------------------- 解码
def decode_text(data: bytes | bytearray) -> Decoded:
    """字节 → :class:`Decoded`（自动探测；BOM 先于二进制判定）。"""
    data = _as_bytes(data)

    # 1) UTF-32 BOM
    if data.startswith(_BOM_UTF32_BE) or data.startswith(_BOM_UTF32_LE):
        try:
            return Decoded(text=data.decode("utf-32"), encoding="utf-32",
                           bom=data[:4], is_binary=False, confident=True)
        except (UnicodeDecodeError, LookupError):
            pass
    # 2) UTF-16 BOM
    if data.startswith(_BOM_UTF16_BE) or data.startswith(_BOM_UTF16_LE):
        try:
            return Decoded(text=data.decode("utf-16"), encoding="utf-16",
                           bom=data[:2], is_binary=False, confident=True)
        except (UnicodeDecodeError, LookupError):
            pass
    # 3) UTF-8 BOM
    if data.startswith(_BOM_UTF8):
        try:
            return Decoded(text=data.decode("utf-8-sig"), encoding="utf-8-sig",
                           bom=_BOM_UTF8, is_binary=False, confident=True)
        except UnicodeDecodeError:
            pass
    # 4) 严格 utf-8（真 UTF-8 文本不含 0x00；含 NUL 留给 UTF-16 启发 / 二进制）
    if b"\x00" not in data:
        try:
            return Decoded(text=data.decode("utf-8"), encoding="utf-8",
                           bom=b"", is_binary=False, confident=True)
        except UnicodeDecodeError:
            pass
    # 5) 无 BOM UTF-16 启发
    probe = _probe_utf16_no_bom(data)
    if probe is not None:
        text, codec = probe
        return Decoded(text=text, encoding=codec, bom=b"",
                       is_binary=False, confident=True)
    # 6) 仍有 NUL → 二进制（UTF-16 启发已失败）
    if b"\x00" in data:
        return _binary("binary content (NUL bytes); not decoded")
    # 7) 中文代码页候选收集 + PUA 仲裁（gb18030/big5/mbcs 字节域重叠）
    candidates: list[tuple[str, str]] = []
    seen_texts: list[str] = []
    for codec in _CHINESE_CODECS:
        try:
            text = data.decode(codec)
        except (UnicodeDecodeError, LookupError):
            continue
        if not _text_quality_ok(text):
            continue
        if any(text == seen for seen in seen_texts):
            continue  # 同文去重：保留插入顺序中首个 codec（gb18030 优先）
        seen_texts.append(text)
        candidates.append((codec, text))
    if candidates:
        best_codec, best_text, best_pua = None, None, None
        for codec, text in candidates:  # 插入顺序天然满足并列优先级
            pua = _pua_count(text)
            if best_pua is None or pua < best_pua:
                best_codec, best_text, best_pua = codec, text, pua
        tie = any(text != best_text and _pua_count(text) == best_pua
                  for _, text in candidates)
        # gb18030 为默认超集：其结果即「普通 GBK 字节」的既定记账契约（PUA=0 即可信），
        # 不因 big5 域重叠巧合解出同 PUA=0 的异文而降级（否则既有 GBK 回归破坏）。
        # 仅对非默认胜出者（big5/mbcs）保留 tie 降级，捕捉真正的多编码歧义。
        confident = (best_pua == 0 and (best_codec == "gb18030" or not tie))
        if confident:
            return Decoded(text=best_text, encoding=best_codec, bom=b"",
                           is_binary=False, confident=True,
                           narrow_codec=_narrow_codec(data, best_text, best_codec))
        return Decoded(
            text=best_text, encoding=best_codec, bom=b"",
            is_binary=False, confident=False,
            narrow_codec=_narrow_codec(data, best_text, best_codec),
            warning="multiple candidate codecs are equally valid or contain private-use "
                    "area characters; decoding may be uncertain (chosen=%s)" % best_codec)
    # 8) 兜底：高控制 → 二进制；否则 latin-1 低置信（字节保真映射，可能看着乱码）
    latin = data.decode("latin-1")
    if _control_ratio(latin) > 0.30:
        return _binary("binary content (high control-byte ratio); not decoded")
    return Decoded(
        text=latin, encoding="latin-1", bom=b"", is_binary=False, confident=False,
        warning="encoding could not be reliably detected; decoded as latin-1 "
                "(byte-preserving, may appear garbled)")


# --------------------------------------------------------------------- 编码
def _codec_for(decoded: Decoded) -> str:
    """返回用于 body 编码的 codec（不含 BOM 发射；BOM 由调用方另拼）。

    优先用 ``decoded.narrow_codec``（能精确回写原字节的最窄编码），使写侧对「原编码
    不可表示」fail-loud；否则按 ``decoded.encoding``。
    """
    if decoded.narrow_codec:
        return decoded.narrow_codec
    enc = decoded.encoding
    bom = decoded.bom or b""
    if enc == "utf-8-sig":
        return "utf-8"
    if enc == "utf-16":
        return "utf-16-le" if bom.startswith(_BOM_UTF16_LE) else "utf-16-be"
    if enc == "utf-32":
        return "utf-32-le" if bom.startswith(_BOM_UTF32_LE) else "utf-32-be"
    if enc in ("utf-8", "utf-16-le", "utf-16-be", "gb18030", "big5", "mbcs", "latin-1"):
        return enc
    raise EncodingError("encoding_unrepresentable",
                        f"unknown/unsupported encoding {enc!r}", encoding=enc)


def encode_like(text: str, decoded: Decoded) -> bytes:
    """按 ``decoded.encoding`` 严格编码为新内容，并原样拼回 ``decoded.bom``。

    不可表示（如原 gb18030 文件写入表情）→ 抛 ``EncodingError(code='encoding_unrepresentable')``。
    """
    codec = _codec_for(decoded)
    try:
        body = text.encode(codec)
    except (UnicodeEncodeError, LookupError) as exc:
        raise EncodingError(
            "encoding_unrepresentable",
            f"content cannot be encoded as {decoded.encoding!r}: {exc}",
            encoding=decoded.encoding) from exc
    return (decoded.bom or b"") + body


def encode_new(text: str) -> bytes:
    """新建文件：UTF-8（无 BOM）。"""
    return text.encode("utf-8")


def classify_binary(data: bytes | bytearray) -> bool:
    """快速判定字节是否二进制（BOM 文本恒非二进制）。"""
    return decode_text(data).is_binary

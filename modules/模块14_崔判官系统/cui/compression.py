"""CompressionService — concrete ``CompressionPort``.

``raw`` is always available.  The two zstd profiles are only advertised when
``zstandard`` is importable; requesting a missing codec raises ``CUI-E-906``
instead of silently downgrading to ``raw``.  Decompression is bounded by
``max_out_bytes`` so a malicious frame cannot expand without limit.
"""

from __future__ import annotations

import io
from typing import Sequence

from .errors import CuiError

try:  # optional dependency (12 §5.7)
    import zstandard as _zstandard  # type: ignore
except Exception:  # pragma: no cover - exercised by the missing-zstd test
    _zstandard = None

_CODEC_IDS = {"raw": 0, "zstd-9": 1, "zstd-19": 2}
_ID_CODECS = {0: "raw", 1: "zstd-9", 2: "zstd-19"}
_ZSTD_LEVELS = {"zstd-9": 9, "zstd-19": 19}


class CompressionService:
    def __init__(self, *, enable_zstd: bool = True) -> None:
        self._zstd = _zstandard if enable_zstd else None

    def codecs(self) -> Sequence[str]:
        if self._zstd is None:
            return ("raw",)
        return ("raw", "zstd-9", "zstd-19")

    def available(self, codec: str) -> bool:
        if codec == "raw":
            return True
        if codec in _ZSTD_LEVELS:
            return self._zstd is not None
        return False

    def compress(self, data: bytes, codec: str) -> bytes:
        raw = bytes(data)
        if codec == "raw":
            return raw
        level = _ZSTD_LEVELS.get(codec)
        if level is None:
            raise CuiError("CUI-E-108", f"unsupported compression codec: {codec}")
        if self._zstd is None:
            raise CuiError(
                "CUI-E-906",
                f"compression codec {codec} requested but zstandard is unavailable",
            )
        compressor = self._zstd.ZstdCompressor(level=level)
        return compressor.compress(raw)

    def decompress(self, data: bytes, codec: str, *, max_out_bytes: int) -> bytes:
        if not isinstance(max_out_bytes, int) or max_out_bytes <= 0:
            raise CuiError("CUI-E-100", "max_out_bytes must be a positive integer")
        stored = bytes(data)
        if codec == "raw":
            if len(stored) > max_out_bytes:
                raise CuiError("CUI-E-204", "decompressed payload exceeds max_out_bytes")
            return stored
        if codec not in _ZSTD_LEVELS:
            raise CuiError("CUI-E-108", f"unsupported compression codec: {codec}")
        if self._zstd is None:
            raise CuiError(
                "CUI-E-906",
                f"compression codec {codec} requested but zstandard is unavailable",
            )
        decompressor = self._zstd.ZstdDecompressor()
        try:
            # zstandard's one-shot decompress() ignores max_output_size when the
            # frame embeds its content size, so stream with a hard read cap.
            with decompressor.stream_reader(io.BytesIO(stored)) as reader:
                out = reader.read(max_out_bytes + 1)
                if len(out) > max_out_bytes:
                    raise CuiError("CUI-E-204", "decompressed payload exceeds max_out_bytes")
                if reader.read(1):
                    raise CuiError("CUI-E-204", "decompressed payload exceeds max_out_bytes")
                return out
        except CuiError:
            raise
        except Exception as exc:  # zstandard.ZstdError and friends
            raise CuiError("CUI-E-203", f"zstd decompression failed: {exc}") from exc

    @staticmethod
    def codec_id(codec: str) -> int:
        try:
            return _CODEC_IDS[codec]
        except KeyError as exc:
            raise CuiError("CUI-E-108", f"unsupported compression codec: {codec}") from exc

    @staticmethod
    def codec_name(codec_id: int) -> str:
        try:
            return _ID_CODECS[int(codec_id)]
        except (KeyError, ValueError) as exc:
            raise CuiError("CUI-E-108", f"unknown codec id: {codec_id}") from exc

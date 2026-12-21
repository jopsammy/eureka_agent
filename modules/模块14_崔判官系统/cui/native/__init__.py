"""Native hot-path selector.

``CUI_NATIVE`` values:

* unset / ``off`` / ``0`` / ``false`` / ``no`` -> pure-Python fallback
  (backward-compatible default; native is opt-in)
* ``require``                                   -> extension mandatory;
  missing -> ``CUI-E-906``
* ``1`` / ``true`` / ``on`` / ``auto`` / ``native`` -> use the extension if
  importable, otherwise fall back

Selection is per function: if the extension is present but does not export a
name, that name comes from the fallback.  This keeps the pure-Python path fully
usable.
"""

from __future__ import annotations

import os
from typing import Any

from ..errors import CuiError
from . import fallback as _fallback

_FUNCTION_NAMES = (
    "sha256_hex",
    "content_oid",
    "object_oid",
    "h_leaf",
    "h_internal",
    "h_shard",
    "h_shardnode",
    "h_root",
    "batch_content_oid",
    "canonical_node_bytes",
)

_mode = os.environ.get("CUI_NATIVE", "").strip().lower()
_impl: Any = None
_native_requested = _mode not in ("", "off", "0", "false", "no")
if _native_requested:
    try:
        from . import _cui_native as _impl  # type: ignore
    except Exception:  # pragma: no cover - extension is absent on this host
        if _mode == "require":
            raise CuiError("CUI-E-906", "CUI_NATIVE=require but the native extension is unavailable")
        _impl = None

IS_NATIVE = _impl is not None

sha256_hex = getattr(_impl, "sha256_hex", _fallback.sha256_hex)
content_oid = getattr(_impl, "content_oid", _fallback.content_oid)
object_oid = getattr(_impl, "object_oid", _fallback.object_oid)
h_leaf = getattr(_impl, "h_leaf", _fallback.h_leaf)
h_internal = getattr(_impl, "h_internal", _fallback.h_internal)
h_shard = getattr(_impl, "h_shard", _fallback.h_shard)
h_shardnode = getattr(_impl, "h_shardnode", _fallback.h_shardnode)
h_root = getattr(_impl, "h_root", _fallback.h_root)
batch_content_oid = getattr(_impl, "batch_content_oid", _fallback.batch_content_oid)
canonical_node_bytes = getattr(_impl, "canonical_node_bytes", _fallback.canonical_node_bytes)
native_version = getattr(_impl, "native_version", _fallback.native_version)

__all__ = [*_FUNCTION_NAMES, "native_version", "IS_NATIVE"]

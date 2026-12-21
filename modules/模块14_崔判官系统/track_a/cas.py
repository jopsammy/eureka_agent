"""Content-addressed blob store with two-phase atomic writes (06 §1.3.3 / §A.4.7)."""

from __future__ import annotations

import os
import tempfile
from typing import Any

from cui_contract import CuiError

from .util import canonical_json, ensure_dir, fsync_dir, read_bytes, sha256_bytes


class Cas:
    """256-bit content-addressed store rooted at ``<data-dir>/blobs``."""

    def __init__(self, root: str) -> None:
        self.root = os.path.abspath(root)
        self.tmp_dir = os.path.join(os.path.dirname(self.root), "tmp")
        ensure_dir(self.root)
        ensure_dir(self.tmp_dir)

    def oid_of(self, data: bytes) -> str:
        return sha256_bytes(data)

    def blob_path(self, oid: str) -> str:
        if len(oid) != 64:
            raise CuiError("CUI-E-109", "oid must be 256-bit / 64 hex", field="oid")
        return os.path.join(self.root, oid[:2], oid)

    def exists(self, oid: str) -> bool:
        return os.path.exists(self.blob_path(oid))

    def put_bytes(self, data: bytes) -> str:
        """Store bytes and return the 64-hex OID; duplicate writes are idempotent."""
        oid = sha256_bytes(data)
        path = self.blob_path(oid)
        if os.path.exists(path):
            if sha256_bytes(read_bytes(path)) != oid:
                raise CuiError("CUI-E-203", "oid mismatch on existing blob", field="oid")
            return oid
        parent = os.path.dirname(path)
        ensure_dir(parent)
        fd, tmp = tempfile.mkstemp(prefix=f"{oid}.", dir=self.tmp_dir)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
                f.flush()
                os.fsync(f.fileno())
            try:
                os.replace(tmp, path)
            except OSError as exc:  # pragma: no cover - platform dependent
                raise CuiError("CUI-E-205", f"atomic rename failed: {exc}", field="oid") from exc
            fsync_dir(parent)
        except BaseException:
            try:
                os.unlink(tmp)
            except OSError:
                pass
            raise
        return oid

    def put_json(self, obj: Any) -> str:
        return self.put_bytes(canonical_json(obj))

    def get_bytes(self, oid: str) -> bytes:
        path = self.blob_path(oid)
        if not os.path.exists(path):
            raise CuiError("CUI-E-202", "cas miss", field="oid", details={"oid": oid})
        data = read_bytes(path)
        if sha256_bytes(data) != oid:
            raise CuiError("CUI-E-203", "oid mismatch", field="oid", details={"oid": oid})
        return data

    def get_json(self, oid: str) -> Any:
        import json

        return json.loads(self.get_bytes(oid).decode("utf-8"))

    def size(self, oid: str) -> int:
        return os.path.getsize(self.blob_path(oid))

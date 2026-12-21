"""Rebuildable ``export_index`` for the optional Git export adapter.

The index is a derived cache.  ``global_root_hash`` remains the only authority;
losing or corrupting this index is recoverable by re-exporting or by scanning
the private ``exports/<export_id>/export_meta.json`` files.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
import uuid
from typing import Any, Iterable, Mapping

from ...errors import CuiError
from .plumbing import force_rmtree
from .scope import EXPORT_SCHEMA_VERSION, ExportIndexRow, GcExportReport

_EXPORT_ID_RE = re.compile(r"^[0-9a-f]{64}$")


def compute_export_id(
    root_hash: str,
    scope_hash: str,
    object_format: str,
    export_schema_version: str = EXPORT_SCHEMA_VERSION,
) -> str:
    """Deterministic export id from the four index-key dimensions."""

    for name, value in (
        ("root_hash", root_hash),
        ("scope_hash", scope_hash),
        ("object_format", object_format),
        ("export_schema_version", export_schema_version),
    ):
        if not isinstance(value, str) or not value:
            raise CuiError("CUI-E-100", f"{name} must be a non-empty string", field=name)
    try:
        preimage = (
            b"cui.git.export\x00"
            + root_hash.encode("ascii", errors="strict")
            + scope_hash.encode("ascii", errors="strict")
            + object_format.encode("ascii", errors="strict")
            + export_schema_version.encode("utf-8", errors="strict")
        )
    except UnicodeEncodeError as exc:
        raise CuiError("CUI-E-100", "export id inputs must be ASCII/UTF-8") from exc
    return hashlib.sha256(preimage).hexdigest()


def meta_path(export_dir: str) -> str:
    return os.path.join(export_dir, "export_meta.json")


class ExportIndex:
    def __init__(self, data_dir: str) -> None:
        if not data_dir:
            raise CuiError("CUI-E-100", "data_dir is required for the export index")
        self.data_dir = os.path.realpath(os.path.abspath(data_dir))
        self.exports_dir = os.path.join(self.data_dir, "exports")
        self.path = os.path.join(self.exports_dir, "export_index.jsonl")
        try:
            os.makedirs(self.exports_dir, exist_ok=True)
        except OSError as exc:
            raise CuiError("CUI-E-200", "failed to create export directory", details={"error": type(exc).__name__}) from exc

    def append(self, row: ExportIndexRow) -> None:
        if not isinstance(row, ExportIndexRow):
            raise CuiError("CUI-E-100", "index row must be an ExportIndexRow")
        line = json.dumps(
            row.to_dict(),
            sort_keys=True,
            separators=(",", ":"),
            ensure_ascii=False,
        ).encode("utf-8") + b"\n"
        try:
            with open(self.path, "ab") as handle:
                handle.write(line)
                handle.flush()
                os.fsync(handle.fileno())
        except OSError as exc:
            raise CuiError("CUI-E-200", "failed to append export index", details={"error": type(exc).__name__}) from exc

    def rows(self) -> list[ExportIndexRow]:
        if not os.path.exists(self.path):
            return []
        try:
            with open(self.path, "rb") as handle:
                data = handle.read()
        except OSError as exc:
            raise CuiError("CUI-E-200", "failed to read export index", details={"error": type(exc).__name__}) from exc
        out: list[ExportIndexRow] = []
        for raw_line in data.split(b"\n"):
            if not raw_line.strip():
                continue
            try:
                decoded = json.loads(raw_line.decode("utf-8"))
                if not isinstance(decoded, Mapping):
                    continue
                out.append(ExportIndexRow.from_dict(decoded))
            except Exception:
                # Derived cache: a torn or corrupt line is skipped, never fatal.
                continue
        return out

    def latest(self, *, root_hash: str | None = None) -> list[ExportIndexRow]:
        by_id: dict[str, ExportIndexRow] = {}
        for row in self.rows():
            by_id[row.export_id] = row
        items = list(by_id.values())
        if root_hash is not None:
            items = [row for row in items if row.root_hash == root_hash]
        items.sort(key=lambda row: (row.exported_at, row.export_id))
        return items

    def get(self, export_id: str) -> ExportIndexRow | None:
        for row in reversed(self.rows()):
            if row.export_id == export_id:
                return row
        return None

    def remove(self, export_id: str) -> None:
        rows = [row for row in self.rows() if row.export_id != export_id]
        self._write_rows(rows)

    def rebuild(self, *, write: bool = False) -> list[ExportIndexRow]:
        by_id: dict[str, ExportIndexRow] = {}
        if os.path.isdir(self.exports_dir):
            try:
                names = sorted(os.listdir(self.exports_dir))
            except OSError as exc:
                raise CuiError("CUI-E-200", "failed to list exports", details={"error": type(exc).__name__}) from exc
            for name in names:
                if not _EXPORT_ID_RE.match(name):
                    continue
                export_dir = os.path.join(self.exports_dir, name)
                if not os.path.isdir(export_dir) or os.path.islink(export_dir):
                    continue
                try:
                    with open(meta_path(export_dir), "rb") as handle:
                        payload = json.loads(handle.read().decode("utf-8"))
                    row = ExportIndexRow.from_dict(payload)
                except Exception:
                    continue
                by_id[row.export_id] = row
        rows = sorted(by_id.values(), key=lambda row: (row.exported_at, row.export_id))
        if write:
            self._write_rows(rows)
        return rows

    def _write_rows(self, rows: Iterable[ExportIndexRow]) -> None:
        os.makedirs(self.exports_dir, exist_ok=True)
        temp = os.path.join(self.exports_dir, f".export_index.tmp.{uuid.uuid4().hex}")
        try:
            with open(temp, "wb") as handle:
                for row in rows:
                    line = json.dumps(
                        row.to_dict(),
                        sort_keys=True,
                        separators=(",", ":"),
                        ensure_ascii=False,
                    ).encode("utf-8") + b"\n"
                    handle.write(line)
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp, self.path)
        except OSError as exc:
            raise CuiError("CUI-E-205", "failed to rewrite export index", details={"error": type(exc).__name__}) from exc
        finally:
            if os.path.exists(temp):
                try:
                    os.unlink(temp)
                except OSError:
                    pass


def gc_export_dirs(
    exports_dir: str,
    *,
    older_than_s: int = 86400,
    dry_run: bool = True,
    now: float | None = None,
) -> GcExportReport:
    """Plan/execute cleanup of private export directories only."""

    if not isinstance(older_than_s, int) or isinstance(older_than_s, bool) or older_than_s < 0:
        raise CuiError("CUI-E-100", "older_than_s must be a non-negative integer", field="older_than_s")
    if not isinstance(dry_run, bool):
        raise CuiError("CUI-E-100", "dry_run must be a bool", field="dry_run")
    root = os.path.realpath(os.path.abspath(exports_dir))
    if not os.path.isdir(root):
        return GcExportReport(dry_run=dry_run)
    current = time.time() if now is None else float(now)
    candidates: list[str] = []
    deleted: list[str] = []
    skipped: list[str] = []
    try:
        names = sorted(os.listdir(root))
    except OSError as exc:
        raise CuiError("CUI-E-200", "failed to list exports", details={"error": type(exc).__name__}) from exc
    for name in names:
        full = os.path.join(root, name)
        if not os.path.isdir(full):
            continue
        if os.path.islink(full) or not _EXPORT_ID_RE.match(name):
            skipped.append(name)
            continue
        if os.path.exists(os.path.join(full, "export.lock")):
            skipped.append(name)
            continue
        try:
            age = current - os.path.getmtime(full)
        except OSError:
            skipped.append(name)
            continue
        if age < older_than_s:
            continue
        candidates.append(name)
    if not dry_run:
        prefix = root + os.sep
        for name in candidates:
            target = os.path.realpath(os.path.join(root, name))
            if not target.startswith(prefix):
                skipped.append(name)
                continue
            try:
                force_rmtree(target)
                deleted.append(name)
            except OSError:
                skipped.append(name)
    return GcExportReport(
        dry_run=dry_run,
        candidates=candidates,
        deleted=deleted,
        skipped=skipped,
    )


__all__ = ["ExportIndex", "compute_export_id", "gc_export_dirs", "meta_path"]

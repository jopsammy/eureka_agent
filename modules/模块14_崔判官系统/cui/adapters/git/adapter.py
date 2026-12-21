"""Optional read-only Git export adapter (``cui.adapters.git/1.0.0``).

This adapter projects a CUI root into an *isolated* temporary git object
database.  It is deliberately not part of the core: it never changes a
``global_root_hash``, never writes a checkpoint/ROOT/rollback path, and never
touches a user repository, its index, or its locks.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import time
import uuid
from dataclasses import replace
from datetime import datetime, timezone
from typing import Any, Callable, Mapping, Protocol, Sequence

from ...errors import CuiError
from .errors import git_unavailable, tree_root_undecidable, unsupported, wrap_unexpected
from .index import ExportIndex, compute_export_id, gc_export_dirs, meta_path
from .plumbing import (
    Deadline,
    GitPlumbing,
    force_rmtree,
    init_isolated_repo,
    parse_git_version,
    probe_git_version,
)
from .scope import (
    EXPORT_SCHEMA_VERSION,
    ExportIndexRow,
    ExportOptions,
    ExportResult,
    GitCapabilities,
    GitExportScope,
    GcExportReport,
    LossMatrix,
    VerifyReport,
    coerce_scope,
    is_hard_excluded,
)

_HEX40 = re.compile(r"^[0-9a-f]{40}$")
_HEX64 = re.compile(r"^[0-9a-f]{64}$")
_EXPORT_ID_RE = re.compile(r"^[0-9a-f]{64}$")


class GitExportPort(Protocol):
    """Adapter-local collaboration interface (not a core port)."""

    def export(
        self,
        root_hash: str,
        scope: GitExportScope,
        object_format: str,
        *,
        options: ExportOptions | None = None,
    ) -> ExportResult: ...

    def root_to_git(
        self,
        root_hash: str,
        scope: GitExportScope,
        object_format: str,
        *,
        options: ExportOptions | None = None,
    ) -> ExportResult: ...

    def verify_export(self, export_ref: str) -> VerifyReport: ...

    def list_exports(self, *, root_hash: str | None = None) -> list[ExportIndexRow]: ...

    def gc_exports(self, *, older_than_s: int = 86400, dry_run: bool = True) -> GcExportReport: ...

    def capabilities(self) -> GitCapabilities: ...


class _ExportLock:
    def __init__(self, path: str, deadline: Deadline) -> None:
        self._path = path
        self._deadline = deadline
        self._held = False

    def __enter__(self) -> "_ExportLock":
        wait_end = time.monotonic() + min(5.0, self._deadline.remaining_s())
        while True:
            try:
                fd = os.open(self._path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                try:
                    os.write(fd, str(os.getpid()).encode("ascii"))
                finally:
                    os.close(fd)
                self._held = True
                return self
            except FileExistsError:
                try:
                    age = time.time() - os.path.getmtime(self._path)
                except OSError:
                    age = 0.0
                if age > 3600.0:
                    try:
                        os.unlink(self._path)
                        continue
                    except OSError:
                        pass
                if time.monotonic() >= wait_end or self._deadline.expired():
                    raise CuiError("CUI-E-216", "export lock is held by another export")
                time.sleep(0.05)
            except OSError as exc:
                raise CuiError("CUI-E-200", "failed to create export lock", details={"error": type(exc).__name__}) from exc

    def __exit__(self, exc_type, exc, tb) -> None:
        if self._held:
            try:
                os.unlink(self._path)
            except OSError:
                pass
            self._held = False


class GitExportAdapter:
    def __init__(
        self,
        *,
        cas: Any,
        tree: Any,
        data_dir: str,
        git_binary: str | None = None,
        clock: Any | None = None,
        journal: Any | None = None,
        root_resolver: Callable[[str], Any] | None = None,
        capability_verifier: Callable[[str, Sequence[str]], bool] | None = None,
        operator: str = "system",
        default_object_format: str = "sha1",
    ) -> None:
        if not data_dir:
            raise CuiError("CUI-E-100", "data_dir is required", field="data_dir")
        if default_object_format not in ("sha1", "sha256"):
            raise CuiError("CUI-E-914", "unsupported object format", details={"object_format": default_object_format})
        self._cas = cas
        self._tree = tree
        self._data_dir = os.path.realpath(os.path.abspath(data_dir))
        self._git_binary = git_binary
        self._clock = clock
        self._journal = journal
        self._root_resolver = root_resolver
        self._capability_verifier = capability_verifier
        self._operator = operator if operator in ("human", "agent", "system") else "system"
        self._default_object_format = default_object_format
        self._index = ExportIndex(self._data_dir)
        self._capabilities_cache: GitCapabilities | None = None
        self._resolved_git: tuple[str | None, str | None, tuple[str, ...]] | None = None

    # ------------------------------------------------------------------
    # capabilities
    # ------------------------------------------------------------------
    def _resolve_git(self) -> tuple[str | None, str | None, tuple[str, ...]]:
        if self._resolved_git is not None:
            return self._resolved_git
        explicit = self._git_binary
        binary: str | None
        if explicit:
            if os.path.isfile(explicit):
                binary = explicit
            else:
                binary = shutil.which(explicit)
        else:
            binary = shutil.which("git")
        if not binary:
            self._resolved_git = (None, None, ())
            return self._resolved_git
        raw = probe_git_version(binary)
        if raw is None:
            self._resolved_git = (None, None, ())
            return self._resolved_git
        parsed = parse_git_version(raw)
        formats: tuple[str, ...] = ("sha1", "sha256") if parsed is not None and parsed >= (2, 29, 0) else ("sha1",)
        self._resolved_git = (binary, raw, formats)
        return self._resolved_git

    def capabilities(self) -> GitCapabilities:
        if self._capabilities_cache is not None:
            return self._capabilities_cache
        binary, version, formats = self._resolve_git()
        caps = GitCapabilities(
            git_binary="present" if binary else "absent",
            git_version=version,
            object_formats=formats,
        )
        self._capabilities_cache = caps
        return caps

    def _require_available(self, object_format: str) -> tuple[str, tuple[str, ...]]:
        caps = self.capabilities()
        if not caps.available:
            raise git_unavailable(details={"git_binary": "absent"})
        if object_format not in caps.object_formats:
            raise unsupported("object_format", {"object_format": object_format})
        binary, _version, _formats = self._resolve_git()
        if binary is None:
            raise git_unavailable(details={"git_binary": "absent"})
        return binary, caps.object_formats

    # ------------------------------------------------------------------
    # export
    # ------------------------------------------------------------------
    def export(
        self,
        root_hash: str,
        scope: GitExportScope,
        object_format: str = "sha1",
        *,
        options: ExportOptions | None = None,
    ) -> ExportResult:
        opts = self._coerce_options(options)
        try:
            return self._export(root_hash, coerce_scope(scope), object_format, opts)
        except CuiError:
            raise
        except Exception as exc:
            raise wrap_unexpected(exc) from exc

    @staticmethod
    def _coerce_options(options: ExportOptions | Mapping[str, Any] | None) -> ExportOptions:
        if options is None:
            return ExportOptions()
        if isinstance(options, ExportOptions):
            return options
        if isinstance(options, Mapping):
            try:
                return ExportOptions(**dict(options))
            except TypeError as exc:
                raise CuiError("CUI-E-100", "invalid export options", details={"reason": type(exc).__name__}) from exc
        raise CuiError("CUI-E-100", "options must be ExportOptions or a mapping", field="options")

    def _export(
        self,
        root_hash: str,
        scope: GitExportScope,
        object_format: str,
        opts: ExportOptions,
    ) -> ExportResult:
        root = self._validate_root_hash(root_hash)
        if object_format not in ("sha1", "sha256"):
            raise unsupported("object_format", {"object_format": object_format})
        normalized_paths = scope.normalized_paths()
        scope_hash = scope.scope_hash()
        binary, _formats = self._require_available(object_format)
        if self._capability_verifier is not None:
            try:
                allowed = bool(self._capability_verifier(root, normalized_paths))
            except CuiError:
                raise
            except Exception as exc:
                raise wrap_unexpected(exc) from exc
            if not allowed:
                raise CuiError(
                    "CUI-E-401",
                    "export capability is missing, expired, already used, or out of scope",
                    details={"root": root, "scope_hash": scope_hash},
                )

        export_id = compute_export_id(root, scope_hash, object_format)
        export_dir = os.path.join(self._index.exports_dir, export_id)
        repo_dir = os.path.join(export_dir, "repo.git")
        work_tree = os.path.join(export_dir, "work")
        index_file = os.path.join(export_dir, "index")
        hooks_dir = os.path.join(export_dir, "hooks_empty")
        global_config = os.path.join(export_dir, "empty.gitconfig")
        deadline = Deadline(opts.deadline_ms)
        os.makedirs(export_dir, exist_ok=True)
        with _ExportLock(os.path.join(export_dir, "export.lock"), deadline):
            self._reset_export_dir(export_dir)
            os.makedirs(work_tree, exist_ok=True)
            os.makedirs(hooks_dir, exist_ok=True)
            init_isolated_repo(repo_dir, object_format)
            if not os.path.exists(global_config):
                with open(global_config, "wb") as handle:
                    handle.write(b"")

            plumbing = GitPlumbing(
                git_binary=binary,
                repo_dir=repo_dir,
                work_tree=work_tree,
                index_file=index_file,
                hooks_dir=hooks_dir,
                global_config=global_config,
                deadline=deadline,
                object_format=object_format,
            )
            now = self._now_rfc3339()
            key = {
                "root_hash": root,
                "scope_hash": scope_hash,
                "object_format": object_format,
                "export_schema_version": EXPORT_SCHEMA_VERSION,
            }
            temp_hint = f"exports/{export_id}"
            self._record(
                ExportIndexRow(
                    export_id=export_id,
                    root_hash=root,
                    scope_hash=scope_hash,
                    object_format=object_format,
                    export_schema_version=EXPORT_SCHEMA_VERSION,
                    git_tree_oid=None,
                    exported_at=now,
                    tool_version=EXPORT_SCHEMA_VERSION,
                    loss_count=0,
                    coverage="undecidable",
                    status="temp",
                    temp_dir_hint=temp_hint,
                ),
                export_dir,
            )
            try:
                result = self._do_export(
                    root=root,
                    scope=scope,
                    normalized_paths=normalized_paths,
                    scope_hash=scope_hash,
                    object_format=object_format,
                    options=opts,
                    plumbing=plumbing,
                    export_id=export_id,
                    export_dir=export_dir,
                    temp_hint=temp_hint,
                    key=key,
                    deadline=deadline,
                )
                return result
            except CuiError as exc:
                self._mark_failed(export_id, root, scope_hash, object_format, export_dir, temp_hint, exc)
                raise
            except Exception as exc:
                error = wrap_unexpected(exc)
                self._mark_failed(export_id, root, scope_hash, object_format, export_dir, temp_hint, error)
                raise error from exc

    def _do_export(
        self,
        *,
        root: str,
        scope: GitExportScope,
        normalized_paths: tuple[str, ...],
        scope_hash: str,
        object_format: str,
        options: ExportOptions,
        plumbing: GitPlumbing,
        export_id: str,
        export_dir: str,
        temp_hint: str,
        key: Mapping[str, str],
        deadline: Deadline,
    ) -> ExportResult:
        entries = self._entries(root)
        losses = LossMatrix()
        warnings: list[str] = []
        if options.allow_linked_worktree:
            warnings.append("allow_linked_worktree has no effect on an isolated export")
        if not normalized_paths:
            warnings.append("empty scope selects the whole CUI tree (hard excludes still apply)")

        count = 0
        total_bytes = 0
        excludes = scope.effective_excludes
        case_seen: dict[str, str] = {}
        for path in sorted(entries, key=lambda item: item.encode("utf-8")):
            if deadline.expired():
                losses.add(path, "unknown", "deadline", "dropped")
                warnings.append("export deadline reached")
                break
            if not scope.includes(path, normalized_paths):
                continue
            entry = entries[path]
            kind = str(entry.get("kind", "unknown"))
            if is_hard_excluded(path, excludes):
                losses.add(path, kind if kind in ("file", "symlink", "dir") else "unknown", "unsupported", "dropped")
                continue
            if kind == "dir":
                losses.add(path, "dir", "empty_dir", "undecidable")
                continue
            if kind not in ("file", "chunked", "symlink"):
                losses.add(path, kind if kind in ("file", "symlink", "dir") else "unknown", "mode_unsupported", "dropped")
                continue

            folded = path.casefold()
            other = case_seen.get(folded)
            if other is not None and other != path:
                raise CuiError("CUI-E-106", "path casefold collision", details={"path": path, "collides_with": other})
            case_seen[folded] = path

            if count >= options.max_files:
                losses.add(path, kind, "budget", "dropped")
                warnings.append("max_files budget reached")
                break
            try:
                data = self._entry_bytes(entry)
            except CuiError:
                losses.add(path, kind, "other", "dropped")
                warnings.append("a CUI object could not be read")
                continue
            if options.max_bytes is not None and total_bytes + len(data) > options.max_bytes:
                losses.add(path, kind, "budget", "dropped")
                warnings.append("max_bytes budget reached")
                break
            mode = self._git_mode(kind, entry.get("mode", 0o644))
            if kind != "symlink":
                try:
                    mode_int = int(entry.get("mode", 0o644))
                except (TypeError, ValueError):
                    mode_int = 0o644
                if mode_int & 0o7000:
                    losses.add(path, kind, "mode_unsupported", "degraded")
            oid = plumbing.hash_object(data)
            plumbing.update_index_cacheinfo(mode, oid, path)
            count += 1
            total_bytes += len(data)

        tree_oid = plumbing.write_tree()
        fsck_ok = True
        if options.verify_after:
            fsck = plumbing.fsck(tree_oid)
            fsck_ok = fsck.ok
            if not fsck_ok:
                raise unsupported(
                    "exported tree failed read-only fsck",
                    details={"fsck_exit": fsck.exit_code, "tree_oid": tree_oid},
                )
        if normalized_paths and count == 0:
            warnings.append("scope matched no entries")
        coverage = "undecidable" if tree_oid is None else ("complete" if len(losses) == 0 else "partial")

        audit_ok = self._audit(root, scope_hash, object_format, tree_oid)
        if not audit_ok:
            if coverage == "complete":
                coverage = "partial"
            warnings.append("audit journal append failed; coverage downgraded")

        status = "verified" if options.verify_after and fsck_ok else "temp"
        row = ExportIndexRow(
            export_id=export_id,
            root_hash=root,
            scope_hash=scope_hash,
            object_format=object_format,
            export_schema_version=EXPORT_SCHEMA_VERSION,
            git_tree_oid=tree_oid,
            exported_at=self._now_rfc3339(),
            tool_version=EXPORT_SCHEMA_VERSION,
            loss_count=len(losses),
            coverage=coverage,
            status=status,
            temp_dir_hint=temp_hint,
        )
        self._record(row, export_dir)
        return ExportResult(
            git_tree_oid=tree_oid,
            git_object_format=object_format,
            loss_matrix=losses,
            export_schema_version=EXPORT_SCHEMA_VERSION,
            export_ref=export_id,
            export_index_key=dict(key),
            coverage=coverage,
            authoritative=False,
            warnings=tuple(warnings),
        )

    def root_to_git(
        self,
        root_hash: str,
        scope: GitExportScope,
        object_format: str = "sha1",
        *,
        options: ExportOptions | None = None,
    ) -> ExportResult:
        result = self.export(root_hash, scope, object_format, options=options)
        return replace(
            result,
            authoritative=False,
            warnings=tuple(result.warnings) + (
                "root_to_git is a deprecated alias of export; it is never authoritative",
            ),
        )

    # ------------------------------------------------------------------
    # verification / index / gc
    # ------------------------------------------------------------------
    def verify_export(self, export_ref: str) -> VerifyReport:
        if not isinstance(export_ref, str) or not export_ref:
            raise CuiError("CUI-E-100", "export_ref must be a non-empty string", field="export_ref")
        if not _EXPORT_ID_RE.match(export_ref):
            raise CuiError("CUI-E-100", "export_ref must be a 64-hex export id", field="export_ref")
        row = self._index.get(export_ref)
        if row is None:
            row = self._row_from_meta(export_ref)
        if row is None:
            raise CuiError("CUI-E-304", "export_ref was not found", details={"export_ref": export_ref})
        if row.git_tree_oid is None or row.status == "failed":
            return VerifyReport(
                ok=False,
                fsck_exit=None,
                checked_tree_oid=row.git_tree_oid,
                git_object_format=row.object_format,
            )
        binary, _version, _formats = self._resolve_git()
        if binary is None:
            raise git_unavailable(details={"git_binary": "absent"})
        export_dir = os.path.join(self._index.exports_dir, export_ref)
        if not os.path.isdir(export_dir):
            raise CuiError("CUI-E-304", "export directory is missing", details={"export_ref": export_ref})
        deadline = Deadline(120_000)
        try:
            plumbing = GitPlumbing(
                git_binary=binary,
                repo_dir=os.path.join(export_dir, "repo.git"),
                work_tree=os.path.join(export_dir, "work"),
                index_file=os.path.join(export_dir, "index"),
                hooks_dir=os.path.join(export_dir, "hooks_empty"),
                global_config=os.path.join(export_dir, "empty.gitconfig"),
                deadline=deadline,
                object_format=row.object_format,
            )
            fsck = plumbing.fsck(row.git_tree_oid)
        except CuiError:
            raise
        except Exception as exc:
            raise wrap_unexpected(exc) from exc
        return VerifyReport(
            ok=fsck.ok,
            fsck_exit=fsck.exit_code,
            checked_tree_oid=row.git_tree_oid,
            git_object_format=row.object_format,
            missing_objects=fsck.missing_objects,
            dangling_ignored=fsck.dangling_ignored,
            readonly=True,
        )

    def list_exports(self, *, root_hash: str | None = None) -> list[ExportIndexRow]:
        try:
            return self._index.latest(root_hash=root_hash)
        except CuiError:
            raise
        except Exception as exc:
            raise wrap_unexpected(exc) from exc

    def gc_exports(self, *, older_than_s: int = 86400, dry_run: bool = True) -> GcExportReport:
        try:
            report = gc_export_dirs(
                self._index.exports_dir,
                older_than_s=older_than_s,
                dry_run=dry_run,
            )
            if not dry_run:
                for export_id in report.deleted:
                    try:
                        self._index.remove(export_id)
                    except CuiError:
                        pass
            return report
        except CuiError:
            raise
        except Exception as exc:
            raise wrap_unexpected(exc) from exc

    # ------------------------------------------------------------------
    # internal helpers
    # ------------------------------------------------------------------
    @staticmethod
    def _validate_root_hash(root_hash: str) -> str:
        if not isinstance(root_hash, str) or not root_hash:
            raise CuiError("CUI-E-100", "root_hash must be a non-empty string", field="root_hash")
        text = root_hash[7:] if root_hash.startswith("sha256:") else root_hash
        text = text.lower()
        if _HEX40.match(text):
            raise tree_root_undecidable("a 40-hex git tree OID is not a CUI global_root_hash")
        if not _HEX64.match(text):
            raise CuiError(
                "CUI-E-109",
                "root_hash must be a 64-hex CUI global_root_hash",
                field="root_hash",
                details={"length": len(text)},
            )
        return text

    @staticmethod
    def _git_mode(kind: str, mode: Any) -> str:
        if kind == "symlink":
            return "120000"
        try:
            value = int(mode)
        except (TypeError, ValueError):
            value = 0o644
        return "100755" if value & 0o111 else "100644"

    def _entries(self, root: str) -> dict[str, Mapping[str, Any]]:
        root_arg: Any = root
        if self._root_resolver is not None:
            try:
                root_arg = self._root_resolver(root)
            except CuiError:
                raise
            except Exception as exc:
                raise wrap_unexpected(exc) from exc
        try:
            entries = self._tree.entries(root_arg)
        except CuiError as exc:
            if exc.code in ("CUI-E-202", "CUI-E-304"):
                raise CuiError(
                    "CUI-E-304",
                    "root_hash could not be resolved to a CUI tree",
                    details={"source_code": exc.code},
                ) from exc
            raise
        if not isinstance(entries, Mapping):
            raise CuiError("CUI-E-304", "tree.entries did not return a mapping")
        return dict(entries)

    def _entry_bytes(self, entry: Mapping[str, Any]) -> bytes:
        kind = entry.get("kind")
        if kind == "symlink":
            target = entry.get("target", "")
            if not isinstance(target, str):
                raise CuiError("CUI-E-100", "symlink target must be a string")
            return target.encode("utf-8")
        if kind == "chunked":
            chunks = entry.get("chunk_oids") or ()
            return b"".join(self._read_blob(str(oid)) for oid in chunks)
        if kind == "file":
            oid = entry.get("object_oid") or entry.get("content_oid")
            if not oid:
                raise CuiError("CUI-E-202", "file entry has no object oid")
            return self._read_blob(str(oid))
        raise CuiError("CUI-E-100", f"unsupported entry kind: {kind!r}")

    def _read_blob(self, oid: str) -> bytes:
        text = oid[7:] if oid.startswith("sha256:") else oid
        try:
            return bytes(self._cas.get(text))
        except CuiError:
            raise
        except Exception as exc:
            raise CuiError("CUI-E-202", "CUI CAS object could not be read", details={"error": type(exc).__name__}) from exc

    def _reset_export_dir(self, export_dir: str) -> None:
        for name in ("repo.git", "work", "hooks_empty", "empty.gitconfig", "index"):
            path = os.path.join(export_dir, name)
            if os.path.isdir(path) and not os.path.islink(path):
                force_rmtree(path)
            elif os.path.exists(path) or os.path.islink(path):
                try:
                    os.unlink(path)
                except OSError:
                    pass

    def _record(self, row: ExportIndexRow, export_dir: str) -> None:
        self._write_meta(export_dir, row.to_dict())
        self._index.append(row)

    def _mark_failed(
        self,
        export_id: str,
        root: str,
        scope_hash: str,
        object_format: str,
        export_dir: str,
        temp_hint: str,
        error: CuiError,
    ) -> None:
        row = ExportIndexRow(
            export_id=export_id,
            root_hash=root,
            scope_hash=scope_hash,
            object_format=object_format,
            export_schema_version=EXPORT_SCHEMA_VERSION,
            git_tree_oid=None,
            exported_at=self._now_rfc3339(),
            tool_version=EXPORT_SCHEMA_VERSION,
            loss_count=0,
            coverage="undecidable",
            status="failed",
            temp_dir_hint=temp_hint,
        )
        payload = row.to_dict()
        payload["error_code"] = error.code
        try:
            self._write_meta(export_dir, payload)
        except Exception:
            pass
        try:
            self._index.append(row)
        except Exception:
            pass

    @staticmethod
    def _write_meta(export_dir: str, payload: Mapping[str, Any]) -> None:
        os.makedirs(export_dir, exist_ok=True)
        target = meta_path(export_dir)
        temp = os.path.join(export_dir, f".export_meta.tmp.{uuid.uuid4().hex}")
        try:
            with open(temp, "wb") as handle:
                handle.write(
                    json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")
                )
                handle.flush()
                os.fsync(handle.fileno())
            os.replace(temp, target)
        finally:
            if os.path.exists(temp):
                try:
                    os.unlink(temp)
                except OSError:
                    pass

    def _row_from_meta(self, export_id: str) -> ExportIndexRow | None:
        if not _EXPORT_ID_RE.match(export_id):
            return None
        export_dir = os.path.join(self._index.exports_dir, export_id)
        try:
            with open(meta_path(export_dir), "rb") as handle:
                payload = json.loads(handle.read().decode("utf-8"))
            if not isinstance(payload, Mapping):
                return None
            return ExportIndexRow.from_dict(payload)
        except Exception:
            return None

    def _audit(self, root: str, scope_hash: str, object_format: str, tree_oid: str | None) -> bool:
        if self._journal is None:
            return True
        digest = hashlib.sha256(
            f"export\x00{root}\x00{scope_hash}\x00{object_format}".encode("utf-8")
        ).hexdigest()[:32]
        record = {
            "event": "git.export",
            "root": root,
            "git_tree_oid": tree_oid,
            "git_object_format": object_format,
            "scope_hash": scope_hash,
            "export_schema_version": EXPORT_SCHEMA_VERSION,
            "cmd_digest": digest,
            "exit_code": 0,
            "operator": self._operator,
        }
        try:
            append = getattr(self._journal, "append_journal", None)
            if not callable(append):
                return False
            append(record)
            return True
        except Exception:
            return False

    def _now_rfc3339(self) -> str:
        value: Any = None
        if self._clock is not None:
            now = getattr(self._clock, "now_utc", None)
            if callable(now):
                try:
                    value = now()
                except Exception:
                    value = None
        if not isinstance(value, datetime):
            value = datetime.now(timezone.utc)
        if value.tzinfo is None:
            value = value.replace(tzinfo=timezone.utc)
        return value.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")


def create_git_adapter(
    *,
    cas: Any,
    tree: Any,
    data_dir: str,
    git_binary: str | None = None,
    clock: Any | None = None,
    journal: Any | None = None,
    root_resolver: Callable[[str], Any] | None = None,
    capability_verifier: Callable[[str, Sequence[str]], bool] | None = None,
    operator: str = "system",
    default_object_format: str = "sha1",
) -> GitExportAdapter:
    return GitExportAdapter(
        cas=cas,
        tree=tree,
        data_dir=data_dir,
        git_binary=git_binary,
        clock=clock,
        journal=journal,
        root_resolver=root_resolver,
        capability_verifier=capability_verifier,
        operator=operator,
        default_object_format=default_object_format,
    )


__all__ = ["GitExportAdapter", "GitExportPort", "create_git_adapter"]

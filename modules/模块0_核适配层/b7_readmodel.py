# -*- coding: utf-8 -*-
"""B7 读模型 / 索引（f37 W2）。

本模块是 B7 的派生读侧：只读治理账本（JSONL）与锚点目录（``.anchors/*.json``），
把「按 ref 的增量折叠」物化为 SQLite(WAL) 读模型。它不写账本、不写锚点、
不写 ``public/``，也不产生治理语义——语义（evidence 四值 / basis / 发射）
归 W4，本模块只提供结构位、不透明字段存储与记忆化。

设计要点（见 ``test_reports/f37/w2/schema.md``）：
- 冷建：单遍二进制解析，offset/seq 为水位；时间戳不参与水位；CRLF 与尾半行安全。
- 增量：从 ``committed_bytes`` 读新字节；``support_mask`` 增量按位或维护。
- 折叠：``support_mask`` 为 3 来源 × 3 状态的 9 bit 结构编码（bit = src*3 + status），
  谓词与 ``test_reports/f27/r9/audit/B7_ARCH_DESIGN.md §2.3`` 一致。
- ``gn004_argmax``：可空数据列；G1-C 下不接线、恒空；本模块不解释取值。
- 记忆化：``(ref, last_seq, anchor_hash, policy_version)``；``reason_code`` 只做不透明透传。
- 可重建：删 DB / DB 损坏 / 账本被替换，均从 ``L + A`` 重建；分片键 =
  ``(账本 realpath, 锚点目录 realpath)``。

不跨模块导入任何实现代码。
"""

from __future__ import annotations

import hashlib
import json
import os
import sqlite3
from datetime import datetime, timezone
from typing import Any, Dict, Iterator, List, Optional, Tuple, TypedDict

SCHEMA_VERSION = 1
BUILDER_VERSION = "1"
# 与 W4 `u2_annotation_span.B7_POLICY_VERSION` 同值（契约对齐）；W2 不导入 W4。
DEFAULT_POLICY_VERSION = "b7-policy/1"

# 2026-11-16：GN-004 位保留仅为历史位布局兼容；不再作为 support source 参与求值。
SUPPORT_SOURCES: Tuple[str, ...] = ("人类裁决", "规则引擎", "GN-004")
SUPPORT_STATUSES: Tuple[str, ...] = ("已闭合", "未闭合", "当前不可判定")
LEGACY_SOURCE_ALIASES: Dict[str, str] = {"gn004": "GN-004", "gn-004": "GN-004"}

_AFFIRMATIVE_DECISIONS: Dict[str, frozenset] = {
    "permission_裁决": frozenset({"allow"}),
}
_ANCHOR_DOMAIN_MARKER = "【锚点域】"

# 与 W4 `u2_annotation_span` 逐字一致的锚点哈希口径（f37 CONTRACT §4）。
_ANCHOR_FINGERPRINT_PATHS: Tuple[Tuple[str, ...], ...] = (
    ("content_fingerprint",),
    ("final_result", "content_fingerprint"),
    ("handover_sections", "final_result", "content_fingerprint"),
)
_ANCHOR_VOLATILE_FIELDS = frozenset(
    {
        "updated_at",
        "mtime",
        "mtime_ns",
        "file_mtime",
        "file_mtime_ns",
        "size",
        "file_size",
        "observed_at",
    }
)

_WATERMARK_KEYS = (
    "ledger_path",
    "ledger_size",
    "committed_bytes",
    "last_seq",
    "generation",
)
_FOLD_KEYS = (
    "ref",
    "last_seq",
    "support_mask",
    "gn004_argmax",
    "anchor_hash",
    "policy_version",
    "event_count",
)

_SCHEMA_DDL = """
CREATE TABLE IF NOT EXISTS meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS ref_fold (
    ref TEXT PRIMARY KEY,
    first_seq INTEGER NOT NULL DEFAULT 0,
    last_seq INTEGER NOT NULL DEFAULT 0,
    support_mask INTEGER NOT NULL DEFAULT 0,
    gn004_argmax TEXT NULL,
    anchor_hash TEXT NULL,
    policy_version TEXT NOT NULL,
    event_count INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS anchor (
    ref TEXT PRIMARY KEY,
    path TEXT NOT NULL,
    size INTEGER,
    mtime_ns INTEGER,
    content_sha TEXT,
    anchor_status TEXT,
    observed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS reconcile (
    ref TEXT PRIMARY KEY,
    anchor_status TEXT,
    projected_status TEXT,
    consistent INTEGER,
    has_governance_record INTEGER,
    human_intervention INTEGER,
    evidence_state TEXT,
    reason_code TEXT,
    basis_key TEXT,
    last_seq INTEGER,
    memo_anchor_hash TEXT,
    memo_policy_version TEXT,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS annotation_span (
    basis_key TEXT PRIMARY KEY,
    ref TEXT,
    opened_at TEXT,
    closed_at TEXT,
    count_ledger INTEGER,
    count_observed INTEGER,
    evidence_state TEXT,
    reason_code TEXT,
    first_event_id TEXT,
    close_event_id TEXT,
    open INTEGER,
    updated_at TEXT
);
CREATE TABLE IF NOT EXISTS integrity (
    segment TEXT PRIMARY KEY,
    sha256 TEXT,
    rows INTEGER,
    bytes INTEGER,
    verified_at TEXT,
    status TEXT
);
CREATE TABLE IF NOT EXISTS telemetry (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts TEXT,
    dur_ms REAL,
    delta_bytes INTEGER,
    dirty_refs INTEGER,
    emitted INTEGER,
    coalesced INTEGER,
    queue_depth INTEGER,
    cpu_ms REAL
);
CREATE INDEX IF NOT EXISTS idx_ref_fold_last_seq ON ref_fold(last_seq);
CREATE INDEX IF NOT EXISTS idx_anchor_content_sha ON anchor(content_sha);
"""


class ReadModelError(Exception):
    """读模型通用错误基类。"""


class SchemaVersionError(ReadModelError):
    """数据库 schema_version 为未知 major（拒绝打开，不静默重建）。"""


class LedgerParseError(ReadModelError):
    """账本解析失败（非法 JSON / 非对象 / 编码异常）。"""


class FoldSnapshot(TypedDict):
    """单 ref 的折叠快照（与 CH-1 草案 FoldSnapshot 字段一致）。"""

    ref: str
    last_seq: int
    support_mask: int
    gn004_argmax: Optional[str]
    anchor_hash: Optional[str]
    policy_version: str
    event_count: int


class Watermark(TypedDict):
    """账本读取水位（与 CH-1 草案 Watermark 字段一致）。"""

    ledger_path: str
    ledger_size: int
    committed_bytes: int
    last_seq: int
    generation: int


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


def canonical_json(obj: Any) -> str:
    """规范 JSON（排序键、紧凑分隔、不转义非 ASCII；拒绝 NaN/Infinity）。"""
    return json.dumps(
        obj,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
        allow_nan=False,
    )


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def support_bit_index(event: Dict[str, Any]) -> Optional[int]:
    """事件对 ``support_mask`` 的位索引；不是肯定性锚点裁决则返回 None。

    位布局：bit = source_index * 3 + status_index。
    谓词（2026-11-16 语义切薄）：仅人类裁决 / 规则引擎的 `permission_裁决+allow`
    可置 support 位；GN-004 与 `审查_结论` 不再参与 support（历史位保留但不置位）。
    返回值只由结构字段决定，不解释治理语义。
    """
    source = LEGACY_SOURCE_ALIASES.get(
        str(event.get("source") or ""), str(event.get("source") or "")
    )
    status = str(event.get("closure_status") or "")
    if source not in ("人类裁决", "规则引擎") or status not in SUPPORT_STATUSES:
        return None
    event_type = str(event.get("event_type") or "")
    if event_type != "permission_裁决":
        return None
    if str(event.get("decision") or "") not in _AFFIRMATIVE_DECISIONS.get(event_type, ()):
        return None
    if _ANCHOR_DOMAIN_MARKER not in str(event.get("rationale") or ""):
        return None
    return SUPPORT_SOURCES.index(source) * 3 + SUPPORT_STATUSES.index(status)


def mask_for_status(mask: int, status: str) -> int:
    """取某状态对应的 3 个来源位（用于 has_governance_record 结构判定）。"""
    if status not in SUPPORT_STATUSES:
        return 0
    idx = SUPPORT_STATUSES.index(status)
    return (1 << idx) | (1 << (3 + idx)) | (1 << (6 + idx))


def anchor_content_fingerprint(payload: Dict[str, Any]) -> Optional[str]:
    """取 ``content_fingerprint``（兼容三条路径），与 W4 逐字一致。"""
    for path in _ANCHOR_FINGERPRINT_PATHS:
        node: Any = payload
        for key in path:
            if not isinstance(node, dict) or key not in node:
                node = None
                break
            node = node[key]
        if isinstance(node, str) and node.strip():
            return node.strip()
    return None


def anchor_canonical_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """锚点规范载荷（剔除与 W4 相同的顶层易变字段）。"""
    return {
        key: value
        for key, value in payload.items()
        if key not in _ANCHOR_VOLATILE_FIELDS
    }


def anchor_basis_hash(payload: Dict[str, Any]) -> str:
    """锚点依据哈希，与 W4 ``u2_annotation_span.anchor_basis_hash`` 完全一致。

    - 命中 ``content_fingerprint`` → **原值**（strip 后返回，不再二次哈希）；
    - 缺失 → ``"sha256:" + sha256_hex(canonical_json(stable_payload))``；
    - 规范载荷剔除顶层 ``updated_at`` / ``observed_at`` / mtime / size 等易变字段。
    """
    fingerprint = anchor_content_fingerprint(payload)
    if fingerprint is not None:
        return fingerprint
    return "sha256:" + sha256_text(canonical_json(anchor_canonical_payload(payload)))


def iter_ledger_records(
    ledger_path: str,
    start: int = 0,
    start_seq: int = 0,
) -> Iterator[Tuple[int, int, int, Dict[str, Any]]]:
    """单遍二进制解析账本，产出 ``(seq, line_start, line_end, event)``。

    - 只消费以 ``\\n`` 结尾的完整行；尾半行（无换行）不消费、不推进水位。
    - 兼容 CRLF（去掉行尾 ``\\r``）。
    - 空行跳过且不占 seq。
    - 不解析/比较时间戳（时间戳不参与水位）。
    """
    pos = start
    seq = start_seq
    with open(ledger_path, "rb") as handle:
        handle.seek(start)
        while True:
            raw = handle.readline()
            if not raw:
                break
            line_start = pos
            line_end = pos + len(raw)
            if not raw.endswith(b"\n"):
                break
            pos = line_end
            body = raw[:-1]
            if body.endswith(b"\r"):
                body = body[:-1]
            if not body.strip():
                continue
            try:
                event = json.loads(body.decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise LedgerParseError(
                    "账本解析失败：offset={0} 行不是合法 JSON（{1}）".format(
                        line_start, exc
                    )
                ) from exc
            if not isinstance(event, dict):
                raise LedgerParseError(
                    "账本解析失败：offset={0} 行不是 JSON 对象".format(line_start)
                )
            seq += 1
            yield seq, line_start, line_end, event


def fold_events(events: List[Dict[str, Any]], policy_version: str) -> Dict[str, FoldSnapshot]:
    """从事件序列全量计算 fold（差分 oracle；不依赖增量累积路径）。"""
    state: Dict[str, Dict[str, Any]] = {}
    last_seq = 0
    for seq, _start, _end, event in events:
        last_seq = seq
        ref = str(event.get("checkpoint_ref") or "")
        if not ref:
            continue
        entry = state.get(ref)
        if entry is None:
            entry = {"first_seq": seq, "last_seq": seq, "bits": set(), "count": 0}
            state[ref] = entry
        entry["last_seq"] = seq
        entry["count"] += 1
        bit = support_bit_index(event)
        if bit is not None:
            entry["bits"].add(bit)
    result: Dict[str, FoldSnapshot] = {}
    for ref, entry in state.items():
        mask = 0
        for bit in entry["bits"]:
            mask |= 1 << bit
        result[ref] = FoldSnapshot(
            ref=ref,
            last_seq=entry["last_seq"],
            support_mask=mask,
            gn004_argmax=None,
            anchor_hash=None,
            policy_version=policy_version,
            event_count=entry["count"],
        )
    return result


class ReadModel(object):
    """SQLite(WAL) 读模型。单写多读；实例不是线程安全的写者。"""

    def __init__(
        self,
        db_path: str,
        ledger_path: str,
        anchors_dir: Optional[str] = None,
        policy_version: str = DEFAULT_POLICY_VERSION,
        auto_build: bool = False,
    ) -> None:
        self.db_path = os.path.abspath(db_path)
        self.ledger_path = os.path.abspath(ledger_path)
        self.anchors_dir = os.path.abspath(anchors_dir) if anchors_dir else None
        self.policy_version = policy_version
        self.recovered = False
        self._conn: Optional[sqlite3.Connection] = None
        try:
            self._open()
            self._ensure_schema()
        except SchemaVersionError:
            self._close()
            raise
        except sqlite3.DatabaseError:
            self.recovered = True
            self._quarantine_and_reopen()
        if auto_build and not self.fold_count():
            self.cold_build()

    # -- lifecycle -----------------------------------------------------
    @property
    def conn(self) -> sqlite3.Connection:
        if self._conn is None:
            raise ReadModelError("读模型已关闭")
        return self._conn

    def _open(self) -> None:
        directory = os.path.dirname(self.db_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        self._conn = sqlite3.connect(self.db_path, timeout=30.0)
        self._conn.row_factory = sqlite3.Row
        self._conn.execute("PRAGMA journal_mode=WAL")
        self._conn.execute("PRAGMA synchronous=NORMAL")
        self._conn.execute("PRAGMA foreign_keys=ON")

    def _close(self) -> None:
        if self._conn is not None:
            try:
                self._conn.close()
            except sqlite3.Error:
                pass
            self._conn = None

    def close(self) -> None:
        self._close()

    def __enter__(self) -> "ReadModel":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    @staticmethod
    def _sidecar_paths(db_path: str) -> List[str]:
        return [db_path, db_path + "-wal", db_path + "-shm"]

    def _remove_db_files(self) -> None:
        for path in self._sidecar_paths(self.db_path):
            try:
                if os.path.exists(path):
                    os.remove(path)
            except OSError:
                pass

    def _quarantine_and_reopen(self) -> None:
        self._close()
        self._remove_db_files()
        self._open()
        self._ensure_schema()
        if os.path.isfile(self.ledger_path):
            self.cold_build()

    # -- meta ----------------------------------------------------------
    def _meta_get(self, key: str, default: Optional[str] = None) -> Optional[str]:
        try:
            row = self.conn.execute(
                "SELECT value FROM meta WHERE key=?", (key,)
            ).fetchone()
        except sqlite3.OperationalError:
            return default
        return row["value"] if row is not None else default

    def _meta_set(self, key: str, value: str) -> None:
        self.conn.execute(
            "INSERT INTO meta(key, value) VALUES(?, ?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
            (key, str(value)),
        )

    def _ensure_schema(self) -> None:
        self.conn.executescript(_SCHEMA_DDL)
        raw_version = self._meta_get("schema_version")
        if raw_version is None:
            self._meta_set("schema_version", str(SCHEMA_VERSION))
            self._meta_set("builder_version", BUILDER_VERSION)
            self._meta_set("policy_version", self.policy_version)
            self._meta_set("shard_key", self.shard_key())
            self._meta_set("generation", "0")
            self._meta_set("committed_bytes", "0")
            self._meta_set("last_seq", "0")
            self._meta_set("created_at", _utcnow())
            self.conn.commit()
            return
        try:
            version = int(raw_version)
        except (TypeError, ValueError) as exc:
            raise SchemaVersionError(
                "未知 schema_version: {0!r}（拒绝打开）".format(raw_version)
            ) from exc
        if version > SCHEMA_VERSION:
            raise SchemaVersionError(
                "未知 schema major={0}（本实现只支持 {1}，拒绝打开）".format(
                    version, SCHEMA_VERSION
                )
            )
        if version < SCHEMA_VERSION:
            self._drop_derived_tables()
            self.conn.executescript(_SCHEMA_DDL)
            self._meta_set("schema_version", str(SCHEMA_VERSION))
            self._meta_set("builder_version", BUILDER_VERSION)
            self.conn.commit()

    def _drop_derived_tables(self) -> None:
        for table in (
            "meta",
            "ref_fold",
            "anchor",
            "reconcile",
            "annotation_span",
            "integrity",
            "telemetry",
        ):
            self.conn.execute("DROP TABLE IF EXISTS {0}".format(table))
        self.conn.commit()

    # -- identity / watermark -----------------------------------------
    def file_identity(self) -> Dict[str, int]:
        stat = os.stat(self.ledger_path)
        return {
            "dev": int(getattr(stat, "st_dev", 0)),
            "ino": int(getattr(stat, "st_ino", 0)),
            "size": int(stat.st_size),
        }

    def shard_key(self) -> str:
        material = "{0}|{1}".format(
            os.path.realpath(self.ledger_path),
            os.path.realpath(self.anchors_dir) if self.anchors_dir else "",
        )
        return sha256_text(material)

    def _head_prefix_sha(self, size: int) -> str:
        limit = max(0, min(int(size), 4096))
        with open(self.ledger_path, "rb") as handle:
            return hashlib.sha256(handle.read(limit)).hexdigest()

    def watermark(self) -> Watermark:
        size = os.path.getsize(self.ledger_path)
        return Watermark(
            ledger_path=self.ledger_path,
            ledger_size=int(size),
            committed_bytes=int(self._meta_get("committed_bytes", "0") or 0),
            last_seq=int(self._meta_get("last_seq", "0") or 0),
            generation=int(self._meta_get("generation", "0") or 0),
        )

    def _memo_policy_matches(self) -> bool:
        return self._meta_get("policy_version") == self.policy_version

    def _identity_matches(self) -> bool:
        try:
            identity = self.file_identity()
        except OSError:
            return False
        stored = {
            "dev": int(self._meta_get("ledger_dev", "-1") or -1),
            "ino": int(self._meta_get("ledger_ino", "-1") or -1),
            "size": int(self._meta_get("ledger_size", "-1") or -1),
        }
        committed = int(self._meta_get("committed_bytes", "0") or 0)
        if identity["size"] < committed:
            return False
        if stored["dev"] != identity["dev"] or stored["ino"] != identity["ino"]:
            return False
        stored_prefix = self._meta_get("head_prefix_sha256", "")
        if stored_prefix:
            try:
                if self._head_prefix_sha(committed) != stored_prefix:
                    return False
            except OSError:
                return False
        return True

    # -- build ---------------------------------------------------------
    def fold_count(self) -> int:
        row = self.conn.execute("SELECT COUNT(*) AS n FROM ref_fold").fetchone()
        return int(row["n"]) if row is not None else 0

    def cold_build(self) -> Dict[str, Any]:
        """单遍二进制解析并全量折叠。"""
        started = datetime.now(timezone.utc)
        folds: Dict[str, Dict[str, Any]] = {}
        last_seq = 0
        committed = 0
        record_count = 0
        try:
            for seq, _start, end, event in iter_ledger_records(self.ledger_path):
                last_seq = seq
                committed = end
                record_count += 1
                ref = str(event.get("checkpoint_ref") or "")
                if not ref:
                    continue
                entry = folds.get(ref)
                if entry is None:
                    entry = {
                        "first_seq": seq,
                        "last_seq": seq,
                        "mask": 0,
                        "count": 0,
                    }
                    folds[ref] = entry
                entry["last_seq"] = seq
                entry["count"] += 1
                bit = support_bit_index(event)
                if bit is not None:
                    entry["mask"] |= 1 << bit
        except OSError as exc:
            raise ReadModelError(
                "账本读取失败: {0} ({1})".format(self.ledger_path, exc)
            ) from exc

        generation = int(self._meta_get("generation", "0") or 0) + 1
        now = _utcnow()
        with self.conn:
            self.conn.execute("DELETE FROM ref_fold")
            self.conn.execute("DELETE FROM reconcile")
            rows = [
                (
                    ref,
                    entry["first_seq"],
                    entry["last_seq"],
                    entry["mask"],
                    None,
                    None,
                    self.policy_version,
                    entry["count"],
                    now,
                )
                for ref, entry in folds.items()
            ]
            self.conn.executemany(
                "INSERT INTO ref_fold(ref, first_seq, last_seq, support_mask, "
                "gn004_argmax, anchor_hash, policy_version, event_count, updated_at) "
                "VALUES(?,?,?,?,?,?,?,?,?)",
                rows,
            )
            identity = self.file_identity()
            self._meta_set("ledger_path", self.ledger_path)
            self._meta_set("anchors_path", self.anchors_dir or "")
            self._meta_set("ledger_dev", str(identity["dev"]))
            self._meta_set("ledger_ino", str(identity["ino"]))
            self._meta_set("ledger_size", str(identity["size"]))
            self._meta_set("committed_bytes", str(committed))
            self._meta_set("last_seq", str(last_seq))
            self._meta_set("head_prefix_sha256", self._head_prefix_sha(committed))
            self._meta_set("generation", str(generation))
            self._meta_set("policy_version", self.policy_version)
            self._meta_set("builder_version", BUILDER_VERSION)
            self._meta_set("shard_key", self.shard_key())
            self._meta_set("built_at", now)
        elapsed_ms = (datetime.now(timezone.utc) - started).total_seconds() * 1000.0
        return {
            "mode": "cold",
            "records": record_count,
            "refs": len(folds),
            "committed_bytes": committed,
            "last_seq": last_seq,
            "generation": generation,
            "dur_ms": elapsed_ms,
        }

    def update(self) -> Dict[str, Any]:
        """从 ``committed_bytes`` 读新字节并增量折叠（O(Δ)）。"""
        if not self._memo_policy_matches() or not self._identity_matches():
            result = self.cold_build()
            result["rebuilt"] = True
            return result
        start = int(self._meta_get("committed_bytes", "0") or 0)
        last_seq = int(self._meta_get("last_seq", "0") or 0)
        size = os.path.getsize(self.ledger_path)
        if size <= start:
            result = {
                "mode": "incremental",
                "delta_bytes": 0,
                "events": 0,
                "refs": 0,
                "committed_bytes": start,
                "last_seq": last_seq,
                "generation": int(self._meta_get("generation", "0") or 0),
                "rebuilt": False,
            }
            return result

        deltas: Dict[str, Dict[str, Any]] = {}
        committed = start
        new_last_seq = last_seq
        events = 0
        try:
            for seq, _line_start, end, event in iter_ledger_records(
                self.ledger_path, start=start, start_seq=last_seq
            ):
                events += 1
                committed = end
                new_last_seq = seq
                ref = str(event.get("checkpoint_ref") or "")
                if not ref:
                    continue
                entry = deltas.get(ref)
                if entry is None:
                    entry = {
                        "first_seq": seq,
                        "last_seq": seq,
                        "mask": 0,
                        "count": 0,
                    }
                    deltas[ref] = entry
                entry["last_seq"] = seq
                entry["count"] += 1
                bit = support_bit_index(event)
                if bit is not None:
                    entry["mask"] |= 1 << bit
        except OSError as exc:
            raise ReadModelError(
                "账本读取失败: {0} ({1})".format(self.ledger_path, exc)
            ) from exc

        generation = int(self._meta_get("generation", "0") or 0) + 1
        now = _utcnow()
        with self.conn:
            for ref, entry in deltas.items():
                self.conn.execute(
                    "INSERT INTO ref_fold(ref, first_seq, last_seq, support_mask, "
                    "gn004_argmax, anchor_hash, policy_version, event_count, updated_at) "
                    "VALUES(?,?,?,?,?,?,?,?,?) "
                    "ON CONFLICT(ref) DO UPDATE SET "
                    "support_mask = ref_fold.support_mask | excluded.support_mask, "
                    "event_count = ref_fold.event_count + excluded.event_count, "
                    "last_seq = max(ref_fold.last_seq, excluded.last_seq), "
                    "first_seq = min(ref_fold.first_seq, excluded.first_seq), "
                    "policy_version = excluded.policy_version, "
                    "updated_at = excluded.updated_at",
                    (
                        ref,
                        entry["first_seq"],
                        entry["last_seq"],
                        entry["mask"],
                        None,
                        None,
                        self.policy_version,
                        entry["count"],
                        now,
                    ),
                )
            identity = self.file_identity()
            self._meta_set("ledger_size", str(identity["size"]))
            self._meta_set("ledger_dev", str(identity["dev"]))
            self._meta_set("ledger_ino", str(identity["ino"]))
            self._meta_set("committed_bytes", str(committed))
            self._meta_set("last_seq", str(new_last_seq))
            self._meta_set("head_prefix_sha256", self._head_prefix_sha(committed))
            self._meta_set("generation", str(generation))
        return {
            "mode": "incremental",
            "delta_bytes": committed - start,
            "events": events,
            "refs": len(deltas),
            "committed_bytes": committed,
            "last_seq": new_last_seq,
            "generation": generation,
            "rebuilt": False,
        }

    def replay_fold(self, ref: str) -> FoldSnapshot:
        row = self.conn.execute(
            "SELECT ref, last_seq, support_mask, gn004_argmax, anchor_hash, "
            "policy_version, event_count FROM ref_fold WHERE ref=?",
            (ref,),
        ).fetchone()
        if row is None:
            raise KeyError("读模型中无该 ref 的折叠: {0!r}".format(ref))
        return FoldSnapshot(
            ref=row["ref"],
            last_seq=int(row["last_seq"]),
            support_mask=int(row["support_mask"]),
            gn004_argmax=row["gn004_argmax"],
            anchor_hash=row["anchor_hash"],
            policy_version=row["policy_version"],
            event_count=int(row["event_count"]),
        )

    def all_folds(self) -> Dict[str, FoldSnapshot]:
        rows = self.conn.execute(
            "SELECT ref, last_seq, support_mask, gn004_argmax, anchor_hash, "
            "policy_version, event_count FROM ref_fold ORDER BY ref"
        ).fetchall()
        return {
            row["ref"]: FoldSnapshot(
                ref=row["ref"],
                last_seq=int(row["last_seq"]),
                support_mask=int(row["support_mask"]),
                gn004_argmax=row["gn004_argmax"],
                anchor_hash=row["anchor_hash"],
                policy_version=row["policy_version"],
                event_count=int(row["event_count"]),
            )
            for row in rows
        }

    def full_replay(self, ref: str) -> FoldSnapshot:
        """从账本全量重算单 ref（差分 oracle；不读 DB 折叠表）。"""
        records = list(iter_ledger_records(self.ledger_path))
        folds = fold_events(records, self.policy_version)
        if ref not in folds:
            raise KeyError("账本中无该 ref: {0!r}".format(ref))
        snapshot = folds[ref]
        anchor_hash = None
        row = self.conn.execute(
            "SELECT content_sha FROM anchor WHERE ref=?", (ref,)
        ).fetchone()
        if row is not None:
            anchor_hash = row["content_sha"]
        snapshot["anchor_hash"] = anchor_hash
        return snapshot

    def support_for_status(self, ref: str, status: str) -> bool:
        """结构位判定：该 ref 是否存在某状态的任一来源支撑位。"""
        fold = self.replay_fold(ref)
        return bool(fold["support_mask"] & mask_for_status(status))

    # -- anchors -------------------------------------------------------
    def scan_anchors(self) -> Dict[str, Any]:
        """全扫锚点目录；stat/hash 缓存；半写不稳定时不更新行、不发射新结论。

        返回（add-only，既有键不变）：
        - ``anchors``：``{ref: status}``（源 A 状态映射，沿用旧形状）；
        - ``payloads``：``{ref: 完整 JSON payload}``（W4 ``reconcile_from_fold`` 输入）；
        - ``updated``：本次实际更新锚点行的 ref；
        - ``unstable``：半写/不可解析的 ref（**不**提供 payload，也不更新行）。
        """
        result: Dict[str, Any] = {
            "scanned": 0,
            "cached": 0,
            "updated": [],
            "unstable": [],
            "anchors": {},
            "payloads": {},
        }
        if not self.anchors_dir or not os.path.isdir(self.anchors_dir):
            return result
        names = sorted(os.listdir(self.anchors_dir))
        now = _utcnow()
        with self.conn:
            for name in names:
                if not name.endswith(".json"):
                    continue
                path = os.path.join(self.anchors_dir, name)
                if not os.path.isfile(path):
                    continue
                result["scanned"] += 1
                stem = os.path.splitext(name)[0]
                try:
                    stat1 = os.stat(path)
                except OSError:
                    result["unstable"].append(stem)
                    continue
                row = self.conn.execute(
                    "SELECT size, mtime_ns FROM anchor WHERE ref=?", (stem,)
                ).fetchone()
                cached = (
                    row is not None
                    and int(row["size"] or -1) == int(stat1.st_size)
                    and int(row["mtime_ns"] or -1) == int(stat1.st_mtime_ns)
                )
                try:
                    with open(path, "rb") as handle:
                        raw = handle.read()
                    stat2 = os.stat(path)
                except OSError:
                    result["unstable"].append(stem)
                    continue
                if (stat1.st_size, stat1.st_mtime_ns) != (
                    stat2.st_size,
                    stat2.st_mtime_ns,
                ):
                    result["unstable"].append(stem)
                    continue
                try:
                    payload = json.loads(raw.decode("utf-8"))
                except (UnicodeDecodeError, json.JSONDecodeError):
                    result["unstable"].append(stem)
                    continue
                if not isinstance(payload, dict):
                    result["unstable"].append(stem)
                    continue
                status = payload.get("status")
                if status is None:
                    status = payload.get("anchor_status")
                if not isinstance(status, str) or not status.strip():
                    result["unstable"].append(stem)
                    continue
                status = status.strip()
                ref = str(payload.get("id") or stem)
                result["anchors"][ref] = status
                # cached 且 ref 与文件名一致：payload 可返回（W4 需要），但不重算 hash/不写行。
                if cached and ref == stem:
                    result["cached"] += 1
                    result["payloads"][ref] = payload
                    continue
                basis = anchor_basis_hash(payload)
                self.conn.execute(
                    "INSERT INTO anchor(ref, path, size, mtime_ns, content_sha, "
                    "anchor_status, observed_at) VALUES(?,?,?,?,?,?,?) "
                    "ON CONFLICT(ref) DO UPDATE SET "
                    "path=excluded.path, size=excluded.size, mtime_ns=excluded.mtime_ns, "
                    "content_sha=excluded.content_sha, "
                    "anchor_status=excluded.anchor_status, "
                    "observed_at=excluded.observed_at",
                    (
                        ref,
                        path,
                        int(stat2.st_size),
                        int(stat2.st_mtime_ns),
                        basis,
                        status,
                        now,
                    ),
                )
                self.conn.execute(
                    "UPDATE ref_fold SET anchor_hash=? WHERE ref=?", (basis, ref)
                )
                result["updated"].append(ref)
                result["payloads"][ref] = payload
        return result

    def get_anchor(self, ref: str) -> Optional[Dict[str, Any]]:
        row = self.conn.execute(
            "SELECT ref, path, size, mtime_ns, content_sha, anchor_status, observed_at "
            "FROM anchor WHERE ref=?",
            (ref,),
        ).fetchone()
        if row is None:
            return None
        return {key: row[key] for key in row.keys()}

    def get_anchor_payload(self, ref: str) -> Optional[Dict[str, Any]]:
        """读取锚点完整 JSON payload（可选；半写/不可解析返回 None，不返回新结论）。"""
        row = self.conn.execute(
            "SELECT path FROM anchor WHERE ref=?", (ref,)
        ).fetchone()
        if row is None:
            return None
        path = row["path"]
        try:
            stat1 = os.stat(path)
            with open(path, "rb") as handle:
                raw = handle.read()
            stat2 = os.stat(path)
        except OSError:
            return None
        if (stat1.st_size, stat1.st_mtime_ns) != (stat2.st_size, stat2.st_mtime_ns):
            return None
        try:
            payload = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            return None
        return payload if isinstance(payload, dict) else None

    def anchor_hash(self, ref: str) -> Optional[str]:
        row = self.conn.execute(
            "SELECT content_sha FROM anchor WHERE ref=?", (ref,)
        ).fetchone()
        return row["content_sha"] if row is not None else None

    # -- memoized reconcile (storage only; semantics = W4) -------------
    def memo_key(self, ref: str) -> Dict[str, Any]:
        fold = self.replay_fold(ref)
        return {
            "ref": ref,
            "last_seq": fold["last_seq"],
            "anchor_hash": fold["anchor_hash"],
            "policy_version": self.policy_version,
        }

    def get_reconcile(self, ref: str) -> Optional[Dict[str, Any]]:
        row = self.conn.execute(
            "SELECT ref, anchor_status, projected_status, consistent, "
            "has_governance_record, human_intervention, evidence_state, reason_code, "
            "basis_key, last_seq, memo_anchor_hash, memo_policy_version, updated_at "
            "FROM reconcile WHERE ref=?",
            (ref,),
        ).fetchone()
        if row is None:
            return None
        data = {key: row[key] for key in row.keys()}
        for key in ("consistent", "has_governance_record", "human_intervention"):
            if data[key] is not None:
                data[key] = bool(data[key])
        return data

    def reconcile(
        self,
        ref: str,
        anchor_status: str,
        *,
        projected_status: Optional[str] = None,
        consistent: Optional[bool] = None,
        has_governance_record: Optional[bool] = None,
        human_intervention: Optional[bool] = None,
        evidence_state: Optional[str] = None,
        reason_code: Optional[str] = None,
        basis_key: Optional[str] = None,
    ) -> Tuple[Dict[str, Any], bool]:
        """记忆化写入/读取对账结论。

        - 键 = ``(ref, last_seq, anchor_hash, policy_version)``；
        - 缓存命中返回 ``(row, True)``，不重算、不覆盖已存语义字段；
        - ``reason_code`` 等字段为**不透明透传**：本模块不校验、不解释其取值。
        """
        fold = self.replay_fold(ref)
        anchor_hash = self.anchor_hash(ref)
        cached = self.get_reconcile(ref)
        if (
            cached is not None
            and int(cached["last_seq"] if cached["last_seq"] is not None else -1)
            == int(fold["last_seq"])
            and cached["memo_anchor_hash"] == anchor_hash
            and cached["memo_policy_version"] == self.policy_version
            and cached["anchor_status"] == anchor_status
        ):
            return cached, True
        if has_governance_record is None:
            has_governance_record = bool(
                fold["support_mask"] & mask_for_status(fold["support_mask"], anchor_status)
            )
        if consistent is None:
            consistent = bool(anchor_status == projected_status)
        if human_intervention is None:
            human_intervention = bool((not consistent) and (not has_governance_record))
        now = _utcnow()
        with self.conn:
            self.conn.execute(
                "INSERT INTO reconcile(ref, anchor_status, projected_status, consistent, "
                "has_governance_record, human_intervention, evidence_state, reason_code, "
                "basis_key, last_seq, memo_anchor_hash, memo_policy_version, updated_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?) "
                "ON CONFLICT(ref) DO UPDATE SET "
                "anchor_status=excluded.anchor_status, "
                "projected_status=excluded.projected_status, "
                "consistent=excluded.consistent, "
                "has_governance_record=excluded.has_governance_record, "
                "human_intervention=excluded.human_intervention, "
                "evidence_state=excluded.evidence_state, "
                "reason_code=excluded.reason_code, "
                "basis_key=excluded.basis_key, "
                "last_seq=excluded.last_seq, "
                "memo_anchor_hash=excluded.memo_anchor_hash, "
                "memo_policy_version=excluded.memo_policy_version, "
                "updated_at=excluded.updated_at",
                (
                    ref,
                    anchor_status,
                    projected_status,
                    int(bool(consistent)),
                    int(bool(has_governance_record)),
                    int(bool(human_intervention)),
                    evidence_state,
                    reason_code,
                    basis_key,
                    int(fold["last_seq"]),
                    anchor_hash,
                    self.policy_version,
                    now,
                ),
            )
        return self.get_reconcile(ref), False

    # -- spans / integrity / telemetry (storage only) ------------------
    def upsert_span(self, span: Dict[str, Any]) -> None:
        """存 annotation span（语义归 W4；本模块只做字段存储）。"""
        self.conn.execute(
            "INSERT INTO annotation_span(basis_key, ref, opened_at, closed_at, "
            "count_ledger, count_observed, evidence_state, reason_code, "
            "first_event_id, close_event_id, open, updated_at) "
            "VALUES(?,?,?,?,?,?,?,?,?,?,?,?) "
            "ON CONFLICT(basis_key) DO UPDATE SET "
            "ref=excluded.ref, opened_at=excluded.opened_at, "
            "closed_at=excluded.closed_at, count_ledger=excluded.count_ledger, "
            "count_observed=excluded.count_observed, "
            "evidence_state=excluded.evidence_state, "
            "reason_code=excluded.reason_code, "
            "first_event_id=excluded.first_event_id, "
            "close_event_id=excluded.close_event_id, open=excluded.open, "
            "updated_at=excluded.updated_at",
            (
                span["basis_key"],
                span.get("ref"),
                span.get("opened_at"),
                span.get("closed_at"),
                span.get("count_ledger"),
                span.get("count_observed"),
                span.get("evidence_state"),
                span.get("reason_code"),
                span.get("first_event_id"),
                span.get("close_event_id"),
                int(bool(span.get("open", True))),
                span.get("updated_at") or _utcnow(),
            ),
        )
        self.conn.commit()

    def get_span(self, basis_key: str) -> Optional[Dict[str, Any]]:
        row = self.conn.execute(
            "SELECT * FROM annotation_span WHERE basis_key=?", (basis_key,)
        ).fetchone()
        return {key: row[key] for key in row.keys()} if row is not None else None

    def record_integrity(
        self,
        segment: str,
        sha256: str,
        rows: int,
        bytes_: int,
        status: str = "ok",
        verified_at: Optional[str] = None,
    ) -> None:
        self.conn.execute(
            "INSERT INTO integrity(segment, sha256, rows, bytes, verified_at, status) "
            "VALUES(?,?,?,?,?,?) "
            "ON CONFLICT(segment) DO UPDATE SET sha256=excluded.sha256, "
            "rows=excluded.rows, bytes=excluded.bytes, "
            "verified_at=excluded.verified_at, status=excluded.status",
            (segment, sha256, int(rows), int(bytes_), verified_at or _utcnow(), status),
        )
        self.conn.commit()

    def get_integrity(self, segment: Optional[str] = None) -> List[Dict[str, Any]]:
        if segment is None:
            cursor = self.conn.execute("SELECT * FROM integrity ORDER BY segment")
        else:
            cursor = self.conn.execute(
                "SELECT * FROM integrity WHERE segment=?", (segment,)
            )
        return [{key: row[key] for key in row.keys()} for row in cursor.fetchall()]

    def record_telemetry(
        self,
        *,
        dur_ms: float,
        delta_bytes: int,
        dirty_refs: int,
        emitted: int = 0,
        coalesced: int = 0,
        queue_depth: int = 0,
        cpu_ms: float = 0.0,
        ts: Optional[str] = None,
    ) -> None:
        self.conn.execute(
            "INSERT INTO telemetry(ts, dur_ms, delta_bytes, dirty_refs, emitted, "
            "coalesced, queue_depth, cpu_ms) VALUES(?,?,?,?,?,?,?,?)",
            (
                ts or _utcnow(),
                float(dur_ms),
                int(delta_bytes),
                int(dirty_refs),
                int(emitted),
                int(coalesced),
                int(queue_depth),
                float(cpu_ms),
            ),
        )
        self.conn.commit()

    def get_telemetry(self, limit: int = 50) -> List[Dict[str, Any]]:
        cursor = self.conn.execute(
            "SELECT * FROM telemetry ORDER BY id DESC LIMIT ?", (int(limit),)
        )
        return [{key: row[key] for key in row.keys()} for row in cursor.fetchall()]

    # -- rebuild / corruption -----------------------------------------
    def integrity_check(self) -> str:
        row = self.conn.execute("PRAGMA quick_check").fetchone()
        return str(row[0]) if row is not None else "unknown"

    def rebuild(self) -> Dict[str, Any]:
        """清空派生表并从账本重建（DB 文件保留）。"""
        with self.conn:
            self.conn.execute("DELETE FROM ref_fold")
            self.conn.execute("DELETE FROM reconcile")
            self.conn.execute("DELETE FROM telemetry")
            self.conn.execute("DELETE FROM integrity")
        result = self.cold_build()
        result["rebuild"] = True
        return result

    def reset_and_rebuild(self) -> Dict[str, Any]:
        """删除 DB（含 -wal/-shm）并从账本重建。"""
        self._close()
        self._remove_db_files()
        self._open()
        self._ensure_schema()
        result = self.cold_build()
        result["reset"] = True
        return result


class F9bLedgerView(object):
    """F9-b 回退视图：不依赖 CH-1 落地，按 U1 账本文件内部暴露 fold/水位。

    这是 ``spec §6.2`` 允许的回退（登记「内部导入/存储细节泄漏」偏差），
    不是 public 契约。每次 ``replay_fold`` 全量扫描账本（无索引）。
    """

    def __init__(
        self,
        ledger_path: str,
        policy_version: str = DEFAULT_POLICY_VERSION,
    ) -> None:
        self.ledger_path = os.path.abspath(ledger_path)
        self.policy_version = policy_version

    def replay_fold(self, ref: str) -> FoldSnapshot:
        records = list(iter_ledger_records(self.ledger_path))
        folds = fold_events(records, self.policy_version)
        if ref not in folds:
            raise KeyError("账本中无该 ref: {0!r}".format(ref))
        return folds[ref]

    def watermark(self) -> Watermark:
        last_seq = 0
        committed = 0
        for seq, _start, end, _event in iter_ledger_records(self.ledger_path):
            last_seq = seq
            committed = end
        return Watermark(
            ledger_path=self.ledger_path,
            ledger_size=int(os.path.getsize(self.ledger_path)),
            committed_bytes=committed,
            last_seq=last_seq,
            generation=0,
        )


__all__ = [
    "SCHEMA_VERSION",
    "BUILDER_VERSION",
    "DEFAULT_POLICY_VERSION",
    "SUPPORT_SOURCES",
    "SUPPORT_STATUSES",
    "ReadModel",
    "ReadModelError",
    "SchemaVersionError",
    "LedgerParseError",
    "FoldSnapshot",
    "Watermark",
    "F9bLedgerView",
    "canonical_json",
    "sha256_text",
    "support_bit_index",
    "mask_for_status",
    "anchor_basis_hash",
    "iter_ledger_records",
    "fold_events",
]

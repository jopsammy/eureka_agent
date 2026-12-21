"""U1 治理事件日志——账本完整性侧车（manifest format/1）。

职责（W1-02 / C-f37-2）：
    - 维护账本的**逻辑段表**（字节区间）、每段 SHA-256、尾段、`committed_bytes`、
      `sealed_head_hash`、`schema_sha`；
    - 段阈值（4 MiB / 20k 行 / 段龄 7 日 / 干净关机）触发封段；
    - 原子写（tmp + os.replace）+ 保留 5 代（当前 + `.1`..`.4`）；
    - 损坏 manifest 的 quarantine（移出原位、不静默重建覆盖）。

设计边界：
    - **不改账本**：本模块只读账本字节，写 manifest 侧车。
    - append-only 语义由 U1 保证；本模块不做任何回写/重排/删除。
    - 侧车失败**不得阻断** U1 append（由 `u1_governance_ledger` best-effort 调用兜底）。

manifest `format/1` 字段见 `test_reports/f37/w1/manifest_format.md`。
"""

from __future__ import annotations

import hashlib
import json
import logging
import os
import threading
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

FORMAT = "1"
MANIFEST_SUFFIX = ".manifest.json"
MANIFEST_ENV = "EUREKA_B7_MANIFEST"
MANIFEST_PATH_ENV = "EUREKA_LEDGER_MANIFEST_PATH"

DEFAULT_SEGMENT_MAX_BYTES = 4 * 1024 * 1024
DEFAULT_SEGMENT_MAX_ROWS = 20000
DEFAULT_SEGMENT_MAX_AGE_SECONDS = 7 * 24 * 3600
DEFAULT_GENERATIONS = 5

EMPTY_SHA256 = "sha256:" + hashlib.sha256(b"").hexdigest()

_LOG = logging.getLogger(__name__)

# 进程内并发保护（2026-12-05 L-C1）：桥接多线程（SSE loop / 治理消费线程 /
# reconcile executor）都可能触发 U1 append → manifest 增量更新。原子写的「读-改-
# 写 + 5 代轮转」临界区及固定 `.tmp` 名在多线程下相互竞争会损坏 manifest。
# RLock 串行化同进程全部 update_after_append（跨进程同账本不在支持拓扑内，
# 每实例独立账本 = 单写者；见 change doc 20261205_模块1_manifest并发更新安全.md）。
_UPDATE_LOCK = threading.RLock()

_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_MODULE_DIR))
_SCHEMA_PATH = os.path.join(
    _PROJECT_ROOT, "public", "schema", "governance_event_log", "governance_event_log.schema.json"
)

_REQUIRED_TOP = (
    "format",
    "generation",
    "committed_bytes",
    "sealed_head_hash",
    "schema_sha",
    "segments",
    "tail",
    "updated_at",
)
_REQUIRED_SEGMENT = ("path", "start", "end", "rows", "sha256")
_REQUIRED_TAIL = ("start", "end", "rows", "sha256")


class ManifestError(Exception):
    """manifest 侧车通用错误。"""


class ManifestCorruptError(ManifestError):
    """manifest 缺失关键字段 / 未知 major format / 无法解析（应 quarantine）。"""


class ManifestConservationError(ManifestError):
    """守恒断言失败（字节和/行数和/段链不连续）。"""


@dataclass
class Validation:
    """`validate_manifest()` 的结构化结果。"""

    ok: bool
    errors: list[str] = field(default_factory=list)
    checks: dict[str, Any] = field(default_factory=dict)

    def __bool__(self) -> bool:  # 便于 `assert validate_manifest(...)`
        return self.ok


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------
def enabled() -> bool:
    """manifest 侧车开关（`EUREKA_B7_MANIFEST=0` 关闭；缺省开启）。"""
    return os.environ.get(MANIFEST_ENV, "1").strip().lower() not in (
        "0",
        "false",
        "off",
        "no",
    )


def manifest_path_for(ledger_path: str) -> str:
    """由账本路径推导侧车路径（`events.jsonl` -> `events.manifest.json`）。"""
    override = os.environ.get(MANIFEST_PATH_ENV)
    if override:
        return override
    root, _ext = os.path.splitext(ledger_path)
    return root + MANIFEST_SUFFIX


def schema_path() -> str:
    return _SCHEMA_PATH


def _now(now: datetime | None) -> datetime:
    return now or datetime.now(timezone.utc)


def _now_iso(now: datetime | None = None) -> str:
    return _now(now).isoformat()


def _tag(hexdigest: str) -> str:
    return "sha256:" + hexdigest


def schema_sha(path: str | None = None) -> str:
    """数据契约 schema 的 SHA-256（漂移检测基线）。"""
    target = path or _SCHEMA_PATH
    try:
        with open(target, "rb") as f:
            return _tag(hashlib.sha256(f.read()).hexdigest())
    except OSError as exc:
        raise ManifestError(f"schema 读取失败: {target} ({exc})") from exc


def sealed_head_hash(segments: list[dict]) -> str:
    """已封段链哈希：`sha256("\\n".join(seg.sha256))`（空链 = sha256(b"")）。"""
    payload = "\n".join(str(seg.get("sha256", "")) for seg in segments)
    return _tag(hashlib.sha256(payload.encode("utf-8")).hexdigest())


def _hash_range(path: str, start: int, end: int) -> str:
    hasher = hashlib.sha256()
    with open(path, "rb") as f:
        f.seek(start)
        remaining = end - start
        while remaining > 0:
            chunk = f.read(min(1024 * 1024, remaining))
            if not chunk:
                break
            hasher.update(chunk)
            remaining -= len(chunk)
    return _tag(hasher.hexdigest())


def _count_newlines(path: str, start: int, end: int) -> int:
    count = 0
    with open(path, "rb") as f:
        f.seek(start)
        remaining = end - start
        while remaining > 0:
            chunk = f.read(min(1024 * 1024, remaining))
            if not chunk:
                break
            count += chunk.count(b"\n")
            remaining -= len(chunk)
    return count


def _last_complete_end(path: str, start: int, size: int) -> int:
    """返回 [start, size) 内最后一个完整行（以 `\\n` 结束）之后的偏移；无完整行则返回 start。"""
    last_nl = -1
    with open(path, "rb") as f:
        f.seek(start)
        remaining = size - start
        offset = start
        while remaining > 0:
            chunk = f.read(min(1024 * 1024, remaining))
            if not chunk:
                break
            idx = chunk.rfind(b"\n")
            if idx >= 0:
                last_nl = offset + idx
            offset += len(chunk)
            remaining -= len(chunk)
    return last_nl + 1 if last_nl >= 0 else start


def _empty_tail(start: int, now_iso: str) -> dict:
    return {
        "start": start,
        "end": start,
        "rows": 0,
        "sha256": EMPTY_SHA256,
        "hash_mode": "sha256",
        "started_at": now_iso,
    }


def _read_manifest_raw(path: str) -> dict:
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        raise ManifestCorruptError(f"manifest 无法解析: {path} ({exc})") from exc
    if not isinstance(data, dict):
        raise ManifestCorruptError(f"manifest 顶层不是对象: {path}")
    fmt = str(data.get("format"))
    if fmt != FORMAT:
        raise ManifestCorruptError(f"manifest 未知 major format: {fmt!r}（期望 {FORMAT!r}）")
    for key in _REQUIRED_TOP:
        if key not in data:
            raise ManifestCorruptError(f"manifest 缺少字段: {key}")
    if not isinstance(data["segments"], list) or not isinstance(data["tail"], dict):
        raise ManifestCorruptError("manifest segments/tail 类型非法")
    for key in _REQUIRED_TAIL:
        if key not in data["tail"]:
            raise ManifestCorruptError(f"manifest tail 缺少字段: {key}")
    for idx, seg in enumerate(data["segments"]):
        if not isinstance(seg, dict):
            raise ManifestCorruptError(f"manifest segments[{idx}] 不是对象")
        for key in _REQUIRED_SEGMENT:
            if key not in seg:
                raise ManifestCorruptError(f"manifest segments[{idx}] 缺少字段: {key}")
    return data


def load_manifest(path: str) -> dict:
    """读取并做最小结构校验；损坏 / 未知 major 抛 `ManifestCorruptError`。"""
    return _read_manifest_raw(path)


# ---------------------------------------------------------------------------
# 构建 / 更新
# ---------------------------------------------------------------------------
def build_manifest(
    ledger_path: str,
    *,
    segment_max_bytes: int = DEFAULT_SEGMENT_MAX_BYTES,
    segment_max_rows: int = DEFAULT_SEGMENT_MAX_ROWS,
    schema_path_override: str | None = None,
    now: datetime | None = None,
) -> dict:
    """从零全扫账本，构建内存 manifest（**不写盘**；审计 / 首次喂侧车用）。

    只统计以 `\\n` 结尾的完整行；文件尾部半行记为未提交（torn tail）。
    """
    size = os.path.getsize(ledger_path)
    label = os.path.basename(ledger_path)
    segments: list[dict] = []
    seg_start = 0
    seg_rows = 0
    hasher = hashlib.sha256()
    pos = 0

    with open(ledger_path, "rb") as f:
        while True:
            line = f.readline()
            if not line:
                break
            if not line.endswith(b"\n"):
                break
            hasher.update(line)
            seg_rows += 1
            pos += len(line)
            if seg_rows >= segment_max_rows or (pos - seg_start) >= segment_max_bytes:
                segments.append(
                    {
                        "path": label,
                        "start": seg_start,
                        "end": pos,
                        "rows": seg_rows,
                        "sha256": _tag(hasher.hexdigest()),
                    }
                )
                seg_start = pos
                seg_rows = 0
                hasher = hashlib.sha256()

    now_iso = _now_iso(now)
    tail = {
        "start": seg_start,
        "end": pos,
        "rows": seg_rows,
        "sha256": _tag(hasher.hexdigest()),
        "hash_mode": "sha256",
        "started_at": now_iso,
    }
    manifest = {
        "format": FORMAT,
        "generation": 0,
        "committed_bytes": pos,
        "sealed_head_hash": sealed_head_hash(segments),
        "schema_sha": schema_sha(schema_path_override),
        "segments": segments,
        "tail": tail,
        "updated_at": now_iso,
    }
    _LOG.debug(
        "build_manifest: size=%s committed=%s segments=%s rows=%s torn_tail=%s",
        size,
        pos,
        len(segments),
        sum(s["rows"] for s in segments) + seg_rows,
        size > pos,
    )
    return manifest


def _parse_iso(value: Any) -> datetime | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def update_after_append(
    ledger_path: str,
    manifest_path: str | None = None,
    *,
    now: datetime | None = None,
    seal: bool = False,
    segment_max_bytes: int = DEFAULT_SEGMENT_MAX_BYTES,
    segment_max_rows: int = DEFAULT_SEGMENT_MAX_ROWS,
    segment_max_age_seconds: int = DEFAULT_SEGMENT_MAX_AGE_SECONDS,
    generations: int = DEFAULT_GENERATIONS,
    schema_path_override: str | None = None,
) -> dict:
    """append 成功后的 best-effort 增量更新（原子写 + 5 代轮转）。

    进程内串行化（`_UPDATE_LOCK`）：同进程多线程并发调用下，「读 manifest →
    计算 → 原子写 + 轮转」作为一个临界区执行，避免固定 `.tmp` 争用与轮转竞争。

    失败抛异常，由调用方（U1）吞掉并置 `manifest_stale`——**不得阻断 append**。
    """
    with _UPDATE_LOCK:
        return _update_after_append_impl(
            ledger_path,
            manifest_path,
            now=now,
            seal=seal,
            segment_max_bytes=segment_max_bytes,
            segment_max_rows=segment_max_rows,
            segment_max_age_seconds=segment_max_age_seconds,
            generations=generations,
            schema_path_override=schema_path_override,
        )


def _update_after_append_impl(
    ledger_path: str,
    manifest_path: str | None = None,
    *,
    now: datetime | None = None,
    seal: bool = False,
    segment_max_bytes: int = DEFAULT_SEGMENT_MAX_BYTES,
    segment_max_rows: int = DEFAULT_SEGMENT_MAX_ROWS,
    segment_max_age_seconds: int = DEFAULT_SEGMENT_MAX_AGE_SECONDS,
    generations: int = DEFAULT_GENERATIONS,
    schema_path_override: str | None = None,
) -> dict:
    target = manifest_path or manifest_path_for(ledger_path)
    now_dt = _now(now)
    now_iso = now_dt.isoformat()
    size = os.path.getsize(ledger_path)
    label = os.path.basename(ledger_path)

    previous: dict | None = None
    if os.path.isfile(target):
        try:
            previous = load_manifest(target)
        except ManifestCorruptError as exc:
            quarantine_manifest(target, reason=str(exc))
            previous = None

    if previous is None:
        manifest = build_manifest(
            ledger_path,
            segment_max_bytes=segment_max_bytes,
            segment_max_rows=segment_max_rows,
            schema_path_override=schema_path_override,
            now=now_dt,
        )
        manifest["generation"] = 0
        manifest["updated_at"] = now_iso
    else:
        tail = previous["tail"]
        start = int(tail["start"])
        committed_prev = int(tail["end"])
        if size < committed_prev:
            raise ManifestError(
                f"账本收缩（{size} < 已提交 {committed_prev}），拒绝更新 manifest: {ledger_path}"
            )
        committed = _last_complete_end(ledger_path, committed_prev, size)
        if committed < start:
            raise ManifestError(
                f"账本尾部区间异常（committed={committed} < tail.start={start}）"
            )
        tail_bytes = committed - start
        rows = _count_newlines(ledger_path, start, committed)
        digest = _hash_range(ledger_path, start, committed)

        started_at = _parse_iso(tail.get("started_at"))
        age_seconds = (now_dt - started_at).total_seconds() if started_at else 0.0

        segments = [dict(seg) for seg in previous["segments"]]
        if seal or tail_bytes >= segment_max_bytes or rows >= segment_max_rows or age_seconds >= segment_max_age_seconds:
            segments.append(
                {
                    "path": label,
                    "start": start,
                    "end": committed,
                    "rows": rows,
                    "sha256": digest,
                }
            )
            tail = _empty_tail(committed, now_iso)
        else:
            tail = {
                "start": start,
                "end": committed,
                "rows": rows,
                "sha256": digest,
                "hash_mode": "sha256",
                "started_at": tail.get("started_at") or now_iso,
            }

        manifest = {
            "format": FORMAT,
            "generation": int(previous["generation"]) + 1,
            "committed_bytes": committed,
            "sealed_head_hash": sealed_head_hash(segments),
            "schema_sha": schema_sha(schema_path_override),
            "segments": segments,
            "tail": tail,
            "updated_at": now_iso,
        }

    _atomic_write_manifest(target, manifest, generations=generations)
    return manifest


def _atomic_write_manifest(path: str, manifest: dict, *, generations: int = DEFAULT_GENERATIONS) -> None:
    """tmp + fsync + os.replace；保留当前 + `.1`..`.{generations-1}`。"""
    directory = os.path.dirname(path) or "."
    os.makedirs(directory, exist_ok=True)
    # 唯一临时名（pid + tid + uuid）：避免并发写者争用同一 `.tmp`；崩溃残留也不会
    # 遮蔽后续写（每次写入独立临时文件）。
    tmp = f"{path}.{os.getpid()}.{threading.get_ident()}.{uuid.uuid4().hex}.tmp"
    payload = json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=False) + "\n"
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            f.write(payload)
            f.flush()
            os.fsync(f.fileno())
        if generations > 1:
            last = f"{path}.{generations - 1}"
            if os.path.exists(last):
                os.remove(last)
            for idx in range(generations - 2, 0, -1):
                src = f"{path}.{idx}"
                if os.path.exists(src):
                    os.replace(src, f"{path}.{idx + 1}")
            if os.path.exists(path):
                os.replace(path, f"{path}.1")
        os.replace(tmp, path)
    except OSError as exc:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
        raise ManifestError(f"manifest 原子写失败: {path} ({exc})") from exc


def quarantine_manifest(manifest_path: str, reason: str = "invalid") -> str:
    """把损坏 / 未知格式的 manifest 移出原位（不删除、不静默覆盖）。"""
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    dest = f"{manifest_path}.quarantine-{stamp}"
    counter = 0
    while os.path.exists(dest):
        counter += 1
        dest = f"{manifest_path}.quarantine-{stamp}-{counter}"
    try:
        os.replace(manifest_path, dest)
    except OSError as exc:
        raise ManifestError(f"manifest quarantine 失败: {manifest_path} ({exc})") from exc
    _LOG.warning("manifest 已 quarantine: %s（原因: %s）", dest, reason)
    return dest


# ---------------------------------------------------------------------------
# 校验
# ---------------------------------------------------------------------------
def validate_manifest(
    manifest: dict,
    ledger_path: str | None = None,
    *,
    schema_path_override: str | None = None,
    verify_hashes: bool = True,
) -> Validation:
    """守恒断言 + 段链 + 段哈希 + schema 漂移。

    - `Σ段长 + 尾长 == committed_bytes`，且 `committed_bytes` 落在完整行边界；
    - 有 `ledger_path` 时：`committed_bytes <= file_size`（尾部残余 = torn tail，不判红），
      `Σ行数 + 尾行数 == 文件内完整行数`；
    - `sealed_head_hash` 由段表复算；
    - 段 / 尾 `sha256` 复算（`verify_hashes`）；
    - `schema_sha` 与当前 schema 比对（漂移 = fail-closed）。
    """
    errors: list[str] = []
    checks: dict[str, Any] = {}

    if not isinstance(manifest, dict):
        return Validation(False, ["manifest 不是对象"], checks)

    fmt = manifest.get("format")
    if fmt != FORMAT:
        errors.append(f"unknown_format:{fmt!r}")
        return Validation(False, errors, checks)

    for key in _REQUIRED_TOP:
        if key not in manifest:
            errors.append(f"missing_field:{key}")
    if errors:
        return Validation(False, errors, checks)

    segments = manifest["segments"]
    tail = manifest["tail"]
    if not isinstance(segments, list) or not isinstance(tail, dict):
        return Validation(False, ["segments/tail 类型非法"], checks)
    for key in _REQUIRED_TAIL:
        if key not in tail:
            errors.append(f"missing_tail_field:{key}")
    if errors:
        return Validation(False, errors, checks)

    try:
        generation = int(manifest["generation"])
        committed = int(manifest["committed_bytes"])
    except (TypeError, ValueError):
        return Validation(False, ["generation/committed_bytes 不是整数"], checks)

    if generation < 0:
        errors.append("negative_generation")
    if committed < 0:
        errors.append("negative_committed_bytes")

    seg_bytes = 0
    seg_rows = 0
    cursor = 0
    for idx, seg in enumerate(segments):
        if not isinstance(seg, dict):
            errors.append(f"segment_not_object:{idx}")
            continue
        try:
            s_start = int(seg["start"])
            s_end = int(seg["end"])
            s_rows = int(seg["rows"])
        except (KeyError, TypeError, ValueError):
            errors.append(f"segment_field_type:{idx}")
            continue
        if s_end < s_start or s_rows < 0:
            errors.append(f"segment_range_invalid:{idx}")
        if s_start != cursor:
            errors.append(f"segment_chain_gap:{idx}:{s_start}!={cursor}")
        cursor = s_end
        seg_bytes += s_end - s_start
        seg_rows += s_rows
        sha = seg.get("sha256")
        if not (isinstance(sha, str) and sha.startswith("sha256:")):
            errors.append(f"segment_sha_format:{idx}")

    try:
        t_start = int(tail["start"])
        t_end = int(tail["end"])
        t_rows = int(tail["rows"])
    except (TypeError, ValueError):
        return Validation(False, errors + ["tail_field_type"], checks)

    if t_start != cursor:
        errors.append(f"tail_chain_gap:{t_start}!={cursor}")
    if t_end < t_start or t_rows < 0:
        errors.append("tail_range_invalid")

    total_bytes = seg_bytes + (t_end - t_start)
    total_rows = seg_rows + t_rows
    checks.update(
        {
            "generation": generation,
            "committed_bytes": committed,
            "segments_bytes": seg_bytes,
            "tail_bytes": t_end - t_start,
            "total_bytes": total_bytes,
            "segments_rows": seg_rows,
            "tail_rows": t_rows,
            "total_rows": total_rows,
            "segment_count": len(segments),
        }
    )

    if committed != t_end:
        errors.append(f"committed_bytes_mismatch:{committed}!={t_end}")
    if total_bytes != committed:
        errors.append(f"bytes_conservation:{total_bytes}!={committed}")

    expected_head = sealed_head_hash(segments)
    checks["sealed_head_hash"] = expected_head
    if manifest.get("sealed_head_hash") != expected_head:
        errors.append("sealed_head_hash_mismatch")

    try:
        current_schema_sha = schema_sha(schema_path_override)
        checks["schema_sha"] = current_schema_sha
        if manifest.get("schema_sha") != current_schema_sha:
            errors.append("schema_drift")
    except ManifestError as exc:
        checks["schema_sha"] = None
        errors.append(f"schema_sha_unreadable:{exc}")

    if ledger_path is not None:
        try:
            file_size = os.path.getsize(ledger_path)
        except OSError as exc:
            return Validation(False, errors + [f"ledger_stat_failed:{exc}"], checks)
        checks["file_size"] = file_size
        checks["pending_bytes"] = file_size - committed
        checks["torn_tail"] = file_size > committed
        if committed > file_size:
            errors.append(f"committed_exceeds_file:{committed}>{file_size}")
        else:
            rows_counted = _count_newlines(ledger_path, 0, committed)
            checks["rows_counted"] = rows_counted
            if rows_counted != total_rows:
                errors.append(f"rows_conservation:{total_rows}!={rows_counted}")
            if verify_hashes:
                for idx, seg in enumerate(segments):
                    try:
                        actual = _hash_range(ledger_path, int(seg["start"]), int(seg["end"]))
                    except (OSError, TypeError, ValueError) as exc:
                        errors.append(f"segment_hash_unreadable:{idx}:{exc}")
                        continue
                    if actual != seg.get("sha256"):
                        errors.append(f"segment_sha_mismatch:{idx}")
                try:
                    tail_actual = _hash_range(ledger_path, t_start, t_end)
                except (OSError, TypeError, ValueError) as exc:
                    errors.append(f"tail_hash_unreadable:{exc}")
                else:
                    if tail_actual != tail.get("sha256"):
                        errors.append("tail_sha_mismatch")

    return Validation(not errors, errors, checks)


def assert_manifest_valid(
    manifest: dict,
    ledger_path: str | None = None,
    **kwargs: Any,
) -> Validation:
    """`validate_manifest` + 失败即抛 `ManifestConservationError`。"""
    result = validate_manifest(manifest, ledger_path, **kwargs)
    if not result.ok:
        raise ManifestConservationError("; ".join(result.errors))
    return result

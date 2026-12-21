# -*- coding: utf-8 -*-
"""B7 内部协议 v1（W3-00 冻结面）：tick / outbox / status / trips / shard.lock。

职责边界（f37 spec §六.3 / CONTRACT §3）：
- 本模块只定义**落盘形状**、常量、校验，以及原子写 / 节流 / 分片锁等协议工具。
- **不做对账求值**、不写 U1、不写 `.anchors`、不写 `public/`、不 import U1/U2。
- 生产端（W3B 桥侧 kick、W3A worker）与消费端（W3A worker、W3B 轻提交器、W5 healthz）
  共用同一套 `validate_*`：版本不匹配一律拒绝，不做「尽量兼容」猜测。

版本：
- `PROTOCOL_VERSION = 1`（tick/outbox/status/trips/shard.lock 同一版本面）。
- 跨进程版本锚 = `b7/protocol.json`；缺失时由 worker 首写，已存在且 major 不同即拒绝启动。
- 单文档可选携带 `"protocol": 1`；出现且不等于 1 ⇒ `ProtocolVersionMismatch`。

协议文件形状（CONTRACT §3）：
- `tick.json`      `{generation, reason, ts}`            容量 1 / latest-wins / 200 ms 节流 / tmp+replace
- `outbox.jsonl`   `{basis_key, event, idempotency_key, ts}`  键幂等 / ≤12 行每趟 / 桥单写者提交
- `status.json`    见 `Status`                            原子覆盖 / worker 写 / 桥只读
- `trips.jsonl`    `{ts, durMs, deltaBytes, dirtyRefs, emitted, coalesced, queueDepth, pid}`
- `shard.lock`     `{ledger_realpath, anchors_realpath, pid, start_time}`  单活 / 第二个 worker 退出
"""

from __future__ import annotations

import ctypes
import json
import os
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, TypedDict

PROTOCOL_VERSION = 1
PROTOCOL_VERSION_STR = str(PROTOCOL_VERSION)

B7_DIRNAME = "b7"
TICK_FILENAME = "tick.json"
OUTBOX_FILENAME = "outbox.jsonl"
STATUS_FILENAME = "status.json"
RESULT_FILENAME = "result.json"
TRIPS_FILENAME = "trips.jsonl"
SHARD_LOCK_FILENAME = "shard.lock"
PROTOCOL_STAMP_FILENAME = "protocol.json"
STOP_FLAG_FILENAME = "stop.flag"

TICK_THROTTLE_MS = 200
SAFETY_TICK_S = 300
TRIP_DEADLINE_S = 5.0
OUTBOX_MAX_ROWS_PER_TRIP = 12
# W5 trips 契约（test_reports/f37/w5/trips.md §3）：按字节轮转 + 5 代 + archive 不删。
TRIPS_MAX_BYTES = 4 * 1024 * 1024
TRIPS_BACKUP_COUNT = 5
TRIPS_MAX_LINES = 0  # 已弃用（保留常量名防旧引用；0 = 不使用行数上限）

STATUS_STATES: Tuple[str, ...] = ("idle", "running", "degraded", "failed")
INTEGRITY_STATES: Tuple[str, ...] = ("ok", "off", "failed")

_REPLACE_RETRIES = 50
_REPLACE_RETRY_SLEEP_S = 0.01
_LOCK_READ_RETRIES = 10
_LOCK_READ_RETRY_SLEEP_S = 0.005

_WINDOWS_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
_WINDOWS_STILL_ACTIVE = 259
#: 进程创建时刻与锁 start_time 的容差（秒）。start_time 由持锁进程在取锁时写入，
#: 恒晚于该进程创建时刻；故「活进程创建时刻 > start_time + 容差」只能是 PID 复用。
PROCESS_START_TIME_TOLERANCE_S = 5.0

INSTANCE_TAG_ENV = "EUREKA_INSTANCE_TAG"
SPECTRUM_OFFSET_ENV = "EUREKA_SPECTRUM_OFFSET"


class ProtocolError(RuntimeError):
    """B7 协议层错误基类。"""


class ProtocolVersionMismatch(ProtocolError):
    """协议版本不一致（拒绝启动 / 拒绝消费）。"""


class ProtocolValidationError(ProtocolError):
    """文档形状 / 取值不符合协议 v1。"""


class ShardLockError(ProtocolError):
    """分片锁基础错误。"""


class ShardLockHeld(ShardLockError):
    """同一分片已有存活 worker。"""


class ShardLockConflict(ShardLockError):
    """锁归属的分片键与当前分片不同。"""


class OutboxOverflow(ProtocolError):
    """单趟 outbox 行数超过协议上限。"""


# ---------------------------------------------------------------------------
# 形状（TypedDict 供静态投影；dataclass 供运行期构造/校验）
# ---------------------------------------------------------------------------


class TickDict(TypedDict):
    generation: int
    reason: str
    ts: str


class OutboxRecordDict(TypedDict):
    basis_key: str
    event: Dict[str, Any]
    idempotency_key: str
    ts: str


class WatermarkDict(TypedDict):
    last_seq: int
    committed_bytes: int


class StatusDict(TypedDict):
    state: str
    lagMs: int
    queueDepth: int
    coalesced: int
    annotationsEmitted: int
    persistentInconsistencies: int
    supportedCount: int
    watermark: WatermarkDict
    integrity: str
    pid: int
    startedAt: str


class TripDict(TypedDict):
    ts: str
    durMs: int
    deltaBytes: int
    dirtyRefs: int
    emitted: int
    coalesced: int
    queueDepth: int
    pid: int


class ShardLockDict(TypedDict):
    ledger_realpath: str
    anchors_realpath: str
    pid: int
    start_time: str


TICK_KEYS = ("generation", "reason", "ts")
OUTBOX_KEYS = ("basis_key", "event", "idempotency_key", "ts")
STATUS_KEYS = (
    "state",
    "lagMs",
    "queueDepth",
    "coalesced",
    "annotationsEmitted",
    "persistentInconsistencies",
    "watermark",
    "integrity",
    "pid",
    "startedAt",
)
# add-only 可选状态字段（P1 增补：W5 healthz b7 块要求 supportedCount 透传）
STATUS_OPTIONAL_KEYS = ("supportedCount",)
TRIP_KEYS = (
    "ts",
    "durMs",
    "deltaBytes",
    "dirtyRefs",
    "emitted",
    "coalesced",
    "queueDepth",
    "pid",
)
SHARD_LOCK_KEYS = ("ledger_realpath", "anchors_realpath", "pid", "start_time")
WATERMARK_KEYS = ("last_seq", "committed_bytes")

_OPTIONAL_PROTOCOL_KEY = "protocol"


# ---------------------------------------------------------------------------
# 基础工具
# ---------------------------------------------------------------------------


def utc_now_iso() -> str:
    """UTC ISO-8601（毫秒 + Z），协议统一时间戳形态。"""
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def canonical_json(obj: Any) -> str:
    """规范 JSON：键排序、无多余空白、UTF-8 语义。"""
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def sha256_hex(text: str) -> str:
    import hashlib

    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def idempotency_key(basis_key: str, event: Dict[str, Any]) -> str:
    """B7 注记幂等键：同一 (basis_key, event) ⇒ 同一键。"""
    return "sha256:" + sha256_hex(canonical_json({"basis_key": basis_key, "event": event}))


def b7_dir(root: str) -> str:
    """在给定根目录下解析 B7 侧车目录（不创建）。"""
    return os.path.join(root, B7_DIRNAME)


def default_b7_dir() -> str:
    """本模块缺省 B7 目录：userData/b7（打包态）或 `<模块0>/data/b7`（dev）。"""
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return os.path.join(os.path.abspath(os.path.expanduser(user_data)), B7_DIRNAME)
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", B7_DIRNAME)


def _sanitize_instance_token(value: str) -> str:
    """把实例标识收敛为目录安全 token（仅保留字母数字与 `-`/`_`，防路径穿越）。"""
    kept = []
    for char in str(value or "").strip():
        if char.isalnum() or char in ("-", "_"):
            kept.append(char)
        else:
            kept.append("_")
    return "".join(kept).strip("_")


def instance_isolation_active(env: Optional[Mapping[str, str]] = None) -> bool:
    """实例是否处于「独占隔离」语义（决定是否启用每实例 B7 目录派生）。

    `EUREKA_ISOLATION=full` 或 `EUREKA_SELF_ITERATION=1` ⇒ 独占；默认共享 ⇒ False。
    """
    source = os.environ if env is None else env
    isolation = str(source.get("EUREKA_ISOLATION") or "").strip().lower()
    self_iter = str(source.get("EUREKA_SELF_ITERATION") or "").strip() == "1"
    return isolation == "full" or self_iter


def instance_b7_dirname(base_b7_dir: str, env: Optional[Mapping[str, str]] = None) -> str:
    """按实例标识派生每实例 B7 目录；无标识 → 空串（保持默认共享语义）。

    派生规则：`<base 的父目录>/b7-<token>`；token 取 `EUREKA_INSTANCE_TAG`，缺失时取
    `EUREKA_SPECTRUM_OFFSET`（前缀 `offset-`）。仅给**显式隔离**实例使用；共享缺省下
    调用方不应传入（或 env 无标识即返回空串）。
    """
    source = os.environ if env is None else env
    tag = str(source.get(INSTANCE_TAG_ENV) or "").strip()
    if tag:
        token = _sanitize_instance_token(tag)
    else:
        offset = str(source.get(SPECTRUM_OFFSET_ENV) or "").strip()
        token = ("offset-" + _sanitize_instance_token(offset)) if offset else ""
    if not token:
        return ""
    parent = os.path.dirname(os.path.abspath(base_b7_dir))
    return os.path.join(parent, "%s-%s" % (B7_DIRNAME, token))


def ensure_b7_dir(path: str) -> str:
    os.makedirs(path, exist_ok=True)
    return path


def protocol_path(b7_path: str, filename: str) -> str:
    return os.path.join(b7_path, filename)


# ---------------------------------------------------------------------------
# 原子写 / 读取
# ---------------------------------------------------------------------------


def _replace_with_retry(src: str, dst: str) -> None:
    last: Optional[BaseException] = None
    for attempt in range(_REPLACE_RETRIES):
        try:
            os.replace(src, dst)
            return
        except PermissionError as exc:  # Windows 上读者短暂持有句柄
            last = exc
            if attempt == _REPLACE_RETRIES - 1:
                raise
            time.sleep(_REPLACE_RETRY_SLEEP_S)
    if last is not None:  # pragma: no cover - 防御
        raise last


def atomic_write_json(path: str, doc: Dict[str, Any]) -> None:
    """tmp + os.replace 原子覆盖；读者永远看不到半份 JSON。"""
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    tmp = "%s.tmp.%d.%d" % (path, os.getpid(), threading.get_ident())
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(canonical_json(doc))
            handle.flush()
            os.fsync(handle.fileno())
        _replace_with_retry(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:  # pragma: no cover - 清理尽力而为
                pass


def atomic_write_text(path: str, text: str) -> None:
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    tmp = "%s.tmp.%d.%d" % (path, os.getpid(), threading.get_ident())
    try:
        with open(tmp, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(text)
            handle.flush()
            os.fsync(handle.fileno())
        _replace_with_retry(tmp, path)
    finally:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:  # pragma: no cover
                pass


def read_json(path: str, default: Optional[Any] = None) -> Any:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return json.load(handle)
    except FileNotFoundError:
        return default
    except (ValueError, OSError):
        return default


def append_jsonl(path: str, records: Iterable[Dict[str, Any]]) -> int:
    """追加 JSONL（单次 open + flush + fsync），返回写入行数。"""
    rows = list(records)
    if not rows:
        return 0
    directory = os.path.dirname(os.path.abspath(path))
    os.makedirs(directory, exist_ok=True)
    payload = "".join(canonical_json(row) + "\n" for row in rows)
    with open(path, "a", encoding="utf-8", newline="\n") as handle:
        handle.write(payload)
        handle.flush()
        os.fsync(handle.fileno())
    return len(rows)


def write_jsonl_atomic(path: str, records: Sequence[Dict[str, Any]]) -> None:
    """整文件原子覆盖 JSONL（用于 outbox 提交后收敛/裁剪）。"""
    payload = "".join(canonical_json(row) + "\n" for row in records)
    atomic_write_text(path, payload)


def read_jsonl(path: str) -> Tuple[List[Dict[str, Any]], int]:
    """读 JSONL；返回 (有效行, 丢弃行数)。只容忍**尾半行**，中段坏行计数丢弃。"""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            lines = handle.read().splitlines()
    except FileNotFoundError:
        return [], 0
    records: List[Dict[str, Any]] = []
    invalid = 0
    for index, line in enumerate(lines):
        if not line.strip():
            continue
        try:
            value = json.loads(line)
        except ValueError:
            if index == len(lines) - 1:
                continue  # 撕裂尾（崩溃安全）
            invalid += 1
            continue
        if isinstance(value, dict):
            records.append(value)
        else:
            invalid += 1
    return records, invalid


def count_jsonl_lines(path: str) -> int:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return sum(1 for line in handle if line.strip())
    except FileNotFoundError:
        return 0


# ---------------------------------------------------------------------------
# 校验原语
# ---------------------------------------------------------------------------


def _require_mapping(doc: Any, kind: str) -> Dict[str, Any]:
    if not isinstance(doc, dict):
        raise ProtocolValidationError("%s 必须是 JSON 对象，实际 %s" % (kind, type(doc).__name__))
    return doc


def _check_protocol_field(doc: Dict[str, Any], kind: str) -> None:
    if _OPTIONAL_PROTOCOL_KEY not in doc:
        return
    value = doc[_OPTIONAL_PROTOCOL_KEY]
    if not isinstance(value, int) or isinstance(value, bool):
        raise ProtocolValidationError("%s.protocol 必须是整数" % kind)
    if value != PROTOCOL_VERSION:
        raise ProtocolVersionMismatch(
            "%s.protocol=%s 与当前协议 v%s 不匹配" % (kind, value, PROTOCOL_VERSION_STR)
        )


def _check_keys(
    doc: Dict[str, Any],
    kind: str,
    required: Sequence[str],
    optional: Sequence[str] = (),
) -> None:
    required_set = set(required)
    allowed = required_set | set(optional) | {_OPTIONAL_PROTOCOL_KEY}
    missing = [key for key in required if key not in doc]
    if missing:
        raise ProtocolValidationError("%s 缺字段: %s" % (kind, ",".join(missing)))
    extra = sorted(set(doc) - allowed)
    if extra:
        raise ProtocolValidationError("%s 含未知字段: %s" % (kind, ",".join(extra)))


def _require_str(doc: Dict[str, Any], key: str, kind: str, allow_empty: bool = False) -> str:
    value = doc[key]
    if not isinstance(value, str):
        raise ProtocolValidationError("%s.%s 必须是字符串" % (kind, key))
    if not allow_empty and not value:
        raise ProtocolValidationError("%s.%s 不得为空" % (kind, key))
    return value


def _require_int(
    doc: Dict[str, Any], key: str, kind: str, *, minimum: int = 0, maximum: Optional[int] = None
) -> int:
    value = doc[key]
    if isinstance(value, bool) or not isinstance(value, int):
        raise ProtocolValidationError("%s.%s 必须是整数" % (kind, key))
    if value < minimum:
        raise ProtocolValidationError("%s.%s 必须 >= %d（实际 %d）" % (kind, key, minimum, value))
    if maximum is not None and value > maximum:
        raise ProtocolValidationError("%s.%s 必须 <= %d（实际 %d）" % (kind, key, maximum, value))
    return value


def _require_iso(doc: Dict[str, Any], key: str, kind: str) -> str:
    value = _require_str(doc, key, kind)
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ProtocolValidationError("%s.%s 不是 ISO-8601: %r" % (kind, key, value)) from exc
    return value


# ---------------------------------------------------------------------------
# tick
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Tick:
    generation: int
    reason: str
    ts: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> TickDict:
        return {"generation": self.generation, "reason": self.reason, "ts": self.ts}

    @classmethod
    def from_dict(cls, doc: Dict[str, Any]) -> "Tick":
        return validate_tick(doc)


def validate_tick(doc: Any) -> Tick:
    data = _require_mapping(doc, "tick")
    _check_keys(data, "tick", TICK_KEYS)
    _check_protocol_field(data, "tick")
    generation = _require_int(data, "generation", "tick", minimum=0)
    reason = _require_str(data, "reason", "tick")
    ts = _require_iso(data, "ts", "tick")
    return Tick(generation=generation, reason=reason, ts=ts)


def write_tick(b7_path: str, tick: Tick) -> str:
    path = protocol_path(b7_path, TICK_FILENAME)
    atomic_write_json(path, tick.to_dict())
    return path


def read_tick(b7_path: str) -> Optional[Tick]:
    raw = read_json(protocol_path(b7_path, TICK_FILENAME))
    if raw is None:
        return None
    return validate_tick(raw)


class Throttle:
    """固定窗节流器：窗口内只放行一次。窗口默认 200 ms。"""

    def __init__(
        self,
        window_ms: int = TICK_THROTTLE_MS,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.window_s = max(0, int(window_ms)) / 1000.0
        self._clock = clock
        self._last_emitted: Optional[float] = None

    def ready(self, now: Optional[float] = None) -> bool:
        moment = self._clock() if now is None else now
        if self._last_emitted is None:
            return True
        return (moment - self._last_emitted) >= self.window_s

    def mark(self, now: Optional[float] = None) -> None:
        self._last_emitted = self._clock() if now is None else now

    def remaining_s(self, now: Optional[float] = None) -> float:
        moment = self._clock() if now is None else now
        if self._last_emitted is None:
            return 0.0
        return max(0.0, self.window_s - (moment - self._last_emitted))

    def reset(self) -> None:
        """清除上一个节流窗口（F37 D4a：`TickBuffer.reset()` 代际对账的一部分）。"""
        self._last_emitted = None


class TickBuffer:
    """容量 1 / latest-wins 的 tick 缓冲（桥侧 O(1) kick，W3B 消费）。

    `record()` 只做内存自增与理由覆盖（O(1)，不落盘、不加锁）；
    `flush()` 在节流窗口到期（或 force）时把**最新** generation/reason 原子写入 tick.json。
    `coalesced` = 自上次落盘以来被覆盖掉的 submit 数（latest-wins 的合并计数）。
    """

    def __init__(self, throttle: Optional[Throttle] = None) -> None:
        self._throttle = throttle or Throttle(TICK_THROTTLE_MS)
        self._generation = 0
        self._pending_reason: Optional[str] = None
        self._pending_generation = 0
        self._coalesced = 0
        self._lock = threading.Lock()

    @property
    def generation(self) -> int:
        with self._lock:
            return self._generation

    @property
    def coalesced(self) -> int:
        with self._lock:
            return self._coalesced

    @property
    def pending(self) -> bool:
        with self._lock:
            return self._pending_reason is not None

    def record(self, reason: str) -> int:
        if not isinstance(reason, str) or not reason:
            raise ProtocolValidationError("tick.reason 不得为空")
        with self._lock:
            self._generation += 1
            if self._pending_reason is not None:
                self._coalesced += 1
            self._pending_reason = reason
            self._pending_generation = self._generation
            return self._generation

    def reset(self) -> None:
        """代际对账（F37 D4a）：generation / pending / coalesced 归零并复位节流窗口。

        用途：桥进程重启后 `tick.json` 仍持久着上一进程的 generation（现场 109），
        worker 的 `last_generation` 却从 0 起——旧值会把新 tick 判旧。桥经
        `u0_governance_consumer.b7_reset_tick_generation()` 调本方法，使首个真实
        tick 从 generation=1 起算。持本 buffer 锁执行（与 record/flush 互斥）。
        """
        with self._lock:
            self._generation = 0
            self._pending_reason = None
            self._pending_generation = 0
            self._coalesced = 0
            self._throttle.reset()
        return None

    def flush(self, b7_path: str, *, force: bool = False, now: Optional[float] = None) -> Optional[Tick]:
        with self._lock:
            if self._pending_reason is None:
                return None
            if not force and not self._throttle.ready(now):
                return None
            tick = Tick(
                generation=self._pending_generation,
                reason=self._pending_reason,
                ts=utc_now_iso(),
            )
            self._pending_reason = None
            self._coalesced = 0
        self._throttle.mark(now)
        write_tick(b7_path, tick)
        return tick


# ---------------------------------------------------------------------------
# outbox
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class OutboxRecord:
    basis_key: str
    event: Dict[str, Any]
    idempotency_key: str
    ts: str = field(default_factory=utc_now_iso)

    def to_dict(self) -> OutboxRecordDict:
        return {
            "basis_key": self.basis_key,
            "event": self.event,
            "idempotency_key": self.idempotency_key,
            "ts": self.ts,
        }

    @classmethod
    def build(cls, basis_key: str, event: Dict[str, Any], ts: Optional[str] = None) -> "OutboxRecord":
        key = idempotency_key(basis_key, event)
        return cls(basis_key=basis_key, event=dict(event), idempotency_key=key, ts=ts or utc_now_iso())


def validate_outbox_record(doc: Any) -> OutboxRecord:
    data = _require_mapping(doc, "outbox")
    _check_keys(data, "outbox", OUTBOX_KEYS)
    _check_protocol_field(data, "outbox")
    basis_key = _require_str(data, "basis_key", "outbox")
    event = data["event"]
    if not isinstance(event, dict) or not event:
        raise ProtocolValidationError("outbox.event 必须是非空 JSON 对象")
    key = _require_str(data, "idempotency_key", "outbox")
    ts = _require_iso(data, "ts", "outbox")
    return OutboxRecord(basis_key=basis_key, event=event, idempotency_key=key, ts=ts)


def enforce_outbox_rows(
    records: Sequence[Dict[str, Any]], maximum: int = OUTBOX_MAX_ROWS_PER_TRIP
) -> Tuple[List[Dict[str, Any]], int]:
    """单趟 outbox 上限：超出即截断并返回丢弃数（调用方据此置 degraded）。"""
    if len(records) <= maximum:
        return list(records), 0
    return list(records[:maximum]), len(records) - maximum


def append_outbox(b7_path: str, records: Sequence[Dict[str, Any]]) -> int:
    """写一趟 outbox；超过 12 行直接拒绝（调用方须置 degraded 并截断重发）。"""
    if len(records) > OUTBOX_MAX_ROWS_PER_TRIP:
        raise OutboxOverflow(
            "单趟 outbox %d 行超过上限 %d" % (len(records), OUTBOX_MAX_ROWS_PER_TRIP)
        )
    for row in records:
        validate_outbox_record(row)
    if not records:
        return 0
    return append_jsonl(protocol_path(b7_path, OUTBOX_FILENAME), records)


def read_outbox(b7_path: str) -> Tuple[List[OutboxRecord], int]:
    raw, invalid = read_jsonl(protocol_path(b7_path, OUTBOX_FILENAME))
    records: List[OutboxRecord] = []
    for row in raw:
        try:
            records.append(validate_outbox_record(row))
        except ProtocolError:
            invalid += 1
    return records, invalid


# ---------------------------------------------------------------------------
# status
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Status:
    state: str
    pid: int
    started_at: str
    lag_ms: int = 0
    queue_depth: int = 0
    coalesced: int = 0
    annotations_emitted: int = 0
    persistent_inconsistencies: int = 0
    supported_count: int = 0
    watermark: Dict[str, int] = field(default_factory=lambda: {"last_seq": 0, "committed_bytes": 0})
    integrity: str = "ok"

    def to_dict(self) -> StatusDict:
        return {
            "state": self.state,
            "lagMs": self.lag_ms,
            "queueDepth": self.queue_depth,
            "coalesced": self.coalesced,
            "annotationsEmitted": self.annotations_emitted,
            "persistentInconsistencies": self.persistent_inconsistencies,
            "supportedCount": self.supported_count,
            "watermark": {
                "last_seq": self.watermark["last_seq"],
                "committed_bytes": self.watermark["committed_bytes"],
            },
            "integrity": self.integrity,
            "pid": self.pid,
            "startedAt": self.started_at,
        }


def validate_status(doc: Any) -> Status:
    data = _require_mapping(doc, "status")
    _check_keys(data, "status", STATUS_KEYS, STATUS_OPTIONAL_KEYS)
    _check_protocol_field(data, "status")
    state = _require_str(data, "state", "status")
    if state not in STATUS_STATES:
        raise ProtocolValidationError("status.state=%r 不在 %s" % (state, STATUS_STATES))
    integrity = _require_str(data, "integrity", "status")
    if integrity not in INTEGRITY_STATES:
        raise ProtocolValidationError(
            "status.integrity=%r 不在 %s" % (integrity, INTEGRITY_STATES)
        )
    watermark = data["watermark"]
    if not isinstance(watermark, dict):
        raise ProtocolValidationError("status.watermark 必须是对象")
    missing = [key for key in WATERMARK_KEYS if key not in watermark]
    if missing:
        raise ProtocolValidationError("status.watermark 缺字段: %s" % ",".join(missing))
    extra = sorted(set(watermark) - set(WATERMARK_KEYS))
    if extra:
        raise ProtocolValidationError("status.watermark 含未知字段: %s" % ",".join(extra))
    watermark_int = {
        "last_seq": _require_int(watermark, "last_seq", "status.watermark", minimum=0),
        "committed_bytes": _require_int(watermark, "committed_bytes", "status.watermark", minimum=0),
    }
    return Status(
        state=state,
        pid=_require_int(data, "pid", "status", minimum=1),
        started_at=_require_iso(data, "startedAt", "status"),
        lag_ms=_require_int(data, "lagMs", "status", minimum=0),
        queue_depth=_require_int(data, "queueDepth", "status", minimum=0, maximum=1),
        coalesced=_require_int(data, "coalesced", "status", minimum=0),
        annotations_emitted=_require_int(data, "annotationsEmitted", "status", minimum=0),
        persistent_inconsistencies=_require_int(
            data, "persistentInconsistencies", "status", minimum=0
        ),
        supported_count=(
            _require_int(data, "supportedCount", "status", minimum=0)
            if "supportedCount" in data
            else 0
        ),
        watermark=watermark_int,
        integrity=integrity,
    )


def write_status(b7_path: str, status: Status) -> str:
    path = protocol_path(b7_path, STATUS_FILENAME)
    atomic_write_json(path, status.to_dict())
    return path


def read_status(b7_path: str) -> Optional[Status]:
    raw = read_json(protocol_path(b7_path, STATUS_FILENAME))
    if raw is None:
        return None
    return validate_status(raw)


def status_is_stale(b7_path: str, max_age_s: float, now: Optional[float] = None) -> bool:
    """心跳 stale 判定 = status.json 的 mtime 距现在超过阈值（W5 只用，不定义阈值）。

    用文件 mtime 而不是 `startedAt`：心跳是「文件被重写」这一动作，而非进程启动时刻。
    """
    moment = time.time() if now is None else now
    try:
        mtime = os.path.getmtime(protocol_path(b7_path, STATUS_FILENAME))
    except OSError:
        return True
    return (moment - mtime) > max_age_s


# ---------------------------------------------------------------------------
# trips
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Trip:
    dur_ms: int
    pid: int
    ts: str = field(default_factory=utc_now_iso)
    delta_bytes: int = 0
    dirty_refs: int = 0
    emitted: int = 0
    coalesced: int = 0
    queue_depth: int = 0

    def to_dict(self) -> TripDict:
        return {
            "ts": self.ts,
            "durMs": self.dur_ms,
            "deltaBytes": self.delta_bytes,
            "dirtyRefs": self.dirty_refs,
            "emitted": self.emitted,
            "coalesced": self.coalesced,
            "queueDepth": self.queue_depth,
            "pid": self.pid,
        }


def validate_trip(doc: Any) -> Trip:
    data = _require_mapping(doc, "trip")
    _check_keys(data, "trip", TRIP_KEYS)
    _check_protocol_field(data, "trip")
    return Trip(
        ts=_require_iso(data, "ts", "trip"),
        dur_ms=_require_int(data, "durMs", "trip", minimum=0),
        delta_bytes=_require_int(data, "deltaBytes", "trip", minimum=0),
        dirty_refs=_require_int(data, "dirtyRefs", "trip", minimum=0),
        emitted=_require_int(data, "emitted", "trip", minimum=0),
        coalesced=_require_int(data, "coalesced", "trip", minimum=0),
        queue_depth=_require_int(data, "queueDepth", "trip", minimum=0, maximum=1),
        pid=_require_int(data, "pid", "trip", minimum=1),
    )


def _trips_rotation_module():
    try:
        from . import u0_log_rotation as rotation  # type: ignore
    except ImportError:  # pragma: no cover - 脚本方式运行兜底
        import u0_log_rotation as rotation  # type: ignore
    return rotation


def append_trip(b7_path: str, trip: Trip, *, policy: Any = None) -> str:
    """追加一趟观测（W5 trips 契约）：按字节轮转 + 5 代 + archive 不删。

    复用 W5 `u0_log_rotation.append_line`（单点轮转实现，避免两套语义漂移）；
    轮转/写入失败**向上抛 OSError**，由调用方降级（不得静默吞）。
    """
    rotation = _trips_rotation_module()
    resolved = policy or rotation.resolve_policy(TRIPS_MAX_BYTES, TRIPS_BACKUP_COUNT)
    path = protocol_path(b7_path, TRIPS_FILENAME)
    rotation.append_line(path, canonical_json(trip.to_dict()), resolved)
    return path


def annotation_idempotency_key(kind: str, basis_key: str) -> str:
    """B7 注记**逻辑意图**幂等键：同一 (kind, basis) 跨重启/重算恒同键。

    kind ∈ {open, close}；basis 变化本身会换 basis ⇒ 新开区间天然换键。
    该键与 outbox 行 `idempotency_key` 一致，供桥提交器跨重启去重。
    """
    if kind not in ("open", "close"):
        raise ProtocolValidationError("annotation kind 非法: %r（open / close）" % (kind,))
    if not isinstance(basis_key, str) or not basis_key:
        raise ProtocolValidationError("annotation basis_key 不得为空")
    return "sha256:" + sha256_hex(canonical_json({"kind": kind, "basis_key": basis_key}))


def read_trips(b7_path: str) -> Tuple[List[Trip], int]:
    raw, invalid = read_jsonl(protocol_path(b7_path, TRIPS_FILENAME))
    trips: List[Trip] = []
    for row in raw:
        try:
            trips.append(validate_trip(row))
        except ProtocolError:
            invalid += 1
    return trips, invalid


# ---------------------------------------------------------------------------
# result.json（最近一趟求值快照；worker 写、桥只读）
# ---------------------------------------------------------------------------


def result_path(b7_path: str) -> str:
    return protocol_path(b7_path, RESULT_FILENAME)


def validate_result(doc: Any) -> Dict[str, Any]:
    """快照的**宽松**校验：只钉协议性字段，`results` 内语义归 W4（不解释）。"""
    data = _require_mapping(doc, "result")
    _check_protocol_field(data, "result")
    for key, expected in (("protocol", int), ("results", dict), ("gauge", dict)):
        if key not in data:
            raise ProtocolValidationError("result 缺字段: %s" % key)
        if not isinstance(data[key], expected) or isinstance(data[key], bool):
            raise ProtocolValidationError("result.%s 类型非法" % key)
    if data["protocol"] != PROTOCOL_VERSION:
        raise ProtocolVersionMismatch(
            "result.protocol=%s 与当前协议 v%s 不匹配"
            % (data["protocol"], PROTOCOL_VERSION_STR)
        )
    watermark = data.get("watermark")
    if watermark is not None:
        if not isinstance(watermark, dict):
            raise ProtocolValidationError("result.watermark 必须是对象")
        for key in WATERMARK_KEYS:
            if key in watermark:
                _require_int(watermark, key, "result.watermark", minimum=0)
    return data


def write_result(b7_path: str, doc: Dict[str, Any]) -> str:
    path = result_path(b7_path)
    atomic_write_json(path, doc)
    return path


def read_result(b7_path: str) -> Optional[Dict[str, Any]]:
    raw = read_json(result_path(b7_path))
    if raw is None:
        return None
    return validate_result(raw)


# ---------------------------------------------------------------------------
# 协议版本锚
# ---------------------------------------------------------------------------


def read_protocol_stamp(b7_path: str) -> Optional[Dict[str, Any]]:
    raw = read_json(protocol_path(b7_path, PROTOCOL_STAMP_FILENAME))
    if raw is None:
        return None
    data = _require_mapping(raw, "protocol")
    if "protocol" not in data:
        raise ProtocolValidationError("protocol.json 缺 protocol 字段")
    _check_protocol_field(data, "protocol")
    return data


def write_protocol_stamp(
    b7_path: str, *, pid: Optional[int] = None, started_at: Optional[str] = None
) -> Dict[str, Any]:
    doc = {
        "protocol": PROTOCOL_VERSION,
        "pid": int(pid if pid is not None else os.getpid()),
        "startedAt": started_at or utc_now_iso(),
    }
    atomic_write_json(protocol_path(b7_path, PROTOCOL_STAMP_FILENAME), doc)
    return doc


def require_protocol_compatibility(
    b7_path: str, expected: int = PROTOCOL_VERSION
) -> Dict[str, Any]:
    """双端版本门：缺失则写入本端版本；存在且不符即抛 `ProtocolVersionMismatch`。"""
    try:
        stamp = read_protocol_stamp(b7_path)
    except ProtocolVersionMismatch:
        raise
    except ProtocolValidationError:
        raise
    if stamp is None:
        return write_protocol_stamp(b7_path)
    value = stamp.get("protocol")
    if value != expected:
        raise ProtocolVersionMismatch(
            "protocol.json=%s 与期望协议 v%s 不匹配" % (value, expected)
        )
    return stamp


# ---------------------------------------------------------------------------
# shard.lock（单活）
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class ShardLock:
    ledger_realpath: str
    anchors_realpath: str
    pid: int
    start_time: str

    def to_dict(self) -> ShardLockDict:
        return {
            "ledger_realpath": self.ledger_realpath,
            "anchors_realpath": self.anchors_realpath,
            "pid": self.pid,
            "start_time": self.start_time,
        }

    @property
    def shard_key(self) -> str:
        return shard_key(self.ledger_realpath, self.anchors_realpath)


def normalize_realpath(path: str) -> str:
    try:
        return os.path.normcase(os.path.realpath(os.path.abspath(path)))
    except OSError:  # pragma: no cover - 极端路径
        return os.path.normcase(os.path.abspath(path))


def shard_key(ledger_realpath: str, anchors_realpath: str) -> str:
    return "%s|%s" % (normalize_realpath(ledger_realpath), normalize_realpath(anchors_realpath))


def pid_alive(pid: int) -> bool:
    if not isinstance(pid, int) or isinstance(pid, bool) or pid <= 0:
        return False
    if os.name == "nt":
        try:
            kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        except AttributeError:  # pragma: no cover - 非 Windows 内核
            return False
        kernel32.OpenProcess.argtypes = [ctypes.c_uint, ctypes.c_bool, ctypes.c_uint]
        kernel32.OpenProcess.restype = ctypes.c_void_p
        kernel32.GetExitCodeProcess.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_ulong)]
        kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
        handle = kernel32.OpenProcess(_WINDOWS_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
        if not handle:
            return False
        try:
            code = ctypes.c_ulong()
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return False
            return code.value == _WINDOWS_STILL_ACTIVE
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def validate_shard_lock(doc: Any) -> ShardLock:
    data = _require_mapping(doc, "shard.lock")
    _check_keys(data, "shard.lock", SHARD_LOCK_KEYS)
    _check_protocol_field(data, "shard.lock")
    return ShardLock(
        ledger_realpath=_require_str(data, "ledger_realpath", "shard.lock"),
        anchors_realpath=_require_str(data, "anchors_realpath", "shard.lock"),
        pid=_require_int(data, "pid", "shard.lock", minimum=1),
        start_time=_require_iso(data, "start_time", "shard.lock"),
    )


def read_shard_lock(b7_path: str) -> Optional[ShardLock]:
    path = protocol_path(b7_path, SHARD_LOCK_FILENAME)
    for attempt in range(_LOCK_READ_RETRIES):
        try:
            with open(path, "r", encoding="utf-8") as handle:
                raw = handle.read()
        except FileNotFoundError:
            return None
        if not raw.strip():
            if attempt == _LOCK_READ_RETRIES - 1:
                raise ProtocolValidationError("shard.lock 为空（写者未完成）")
            time.sleep(_LOCK_READ_RETRY_SLEEP_S)
            continue
        try:
            return validate_shard_lock(json.loads(raw))
        except ValueError as exc:
            if attempt == _LOCK_READ_RETRIES - 1:
                raise ProtocolValidationError("shard.lock 不是合法 JSON") from exc
            time.sleep(_LOCK_READ_RETRY_SLEEP_S)
    raise ProtocolValidationError("shard.lock 不可读")  # pragma: no cover - 防御


def parse_iso_epoch(value: Optional[str]) -> Optional[float]:
    """ISO-8601（含 `Z`/偏移）→ epoch 秒；不可解析 → None（不伪造）。"""
    if not value or not isinstance(value, str):
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except (ValueError, TypeError, OverflowError):
        return None


def process_start_time_epoch(pid: int) -> Optional[float]:
    """进程创建时刻（epoch 秒）；不可得 → None（调用方按「不据此判 stale」保守处理）。

    Windows 优先 `GetProcessTimes`（100ns FILETIME），psutil 兜底；POSIX 走 psutil。
    不可得（权限/进程消失/缺 psutil）一律 None，绝不猜测。
    """
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0:
        return None
    if os.name == "nt":
        try:
            kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        except AttributeError:  # pragma: no cover - 极端环境
            kernel32 = None
        if kernel32 is not None:

            class _FileTime(ctypes.Structure):
                _fields_ = [
                    ("dwLowDateTime", ctypes.c_ulong),
                    ("dwHighDateTime", ctypes.c_ulong),
                ]

            kernel32.OpenProcess.argtypes = [ctypes.c_uint, ctypes.c_bool, ctypes.c_uint]
            kernel32.OpenProcess.restype = ctypes.c_void_p
            kernel32.GetProcessTimes.argtypes = [
                ctypes.c_void_p,
                ctypes.POINTER(_FileTime),
                ctypes.POINTER(_FileTime),
                ctypes.POINTER(_FileTime),
                ctypes.POINTER(_FileTime),
            ]
            kernel32.GetProcessTimes.restype = ctypes.c_bool
            kernel32.CloseHandle.argtypes = [ctypes.c_void_p]

            handle = kernel32.OpenProcess(
                _WINDOWS_PROCESS_QUERY_LIMITED_INFORMATION, False, pid
            )
            if handle:
                try:
                    creation = _FileTime()
                    exit_t = _FileTime()
                    kernel_t = _FileTime()
                    user_t = _FileTime()
                    ok = kernel32.GetProcessTimes(
                        handle,
                        ctypes.byref(creation),
                        ctypes.byref(exit_t),
                        ctypes.byref(kernel_t),
                        ctypes.byref(user_t),
                    )
                    if ok:
                        value = (creation.dwHighDateTime << 32) | creation.dwLowDateTime
                        return value / 1e7 - 11644473600.0
                finally:
                    kernel32.CloseHandle(handle)
        # 内核路径不可得 → 尝试 psutil 兜底（仍不可得则由下方统一返回 None）
    try:  # pragma: no cover - 非 Windows 或 Windows 内核路径不可得时
        import psutil  # type: ignore

        return float(psutil.Process(pid).create_time())
    except Exception:  # noqa: BLE001 - 缺库/权限/进程消失均按不可得
        return None


def is_shard_lock_stale(
    lock: ShardLock,
    *,
    creation_time_fn: Optional[Callable[[int], Optional[float]]] = None,
    tolerance_s: float = PROCESS_START_TIME_TOLERANCE_S,
) -> bool:
    """锁是否可接管（stale）。

    判定顺序：
    1. `pid` 不存活 → stale（死锁可接管）。
    2. `pid` 存活，但**当前活进程创建时刻 > 锁记录 start_time + 容差** → Windows PID 复用
       （锁是更早的进程写的，当前持有该 pid 的是另一个新进程）→ stale。
    3. 其余（无法取创建时刻 / 无法解析 start_time / 活进程早于锁写入）→ **不 stale**（保守，
       绝不抢正常活锁）。

    方向为单侧：持锁进程在取锁时写入 start_time，必然晚于其自身创建时刻，故正常活锁
    永不命中第 2 条；只有「活进程比锁还新」才是复用。
    """
    if not pid_alive(lock.pid):
        return True
    resolver = creation_time_fn or process_start_time_epoch
    try:
        creation = resolver(lock.pid)
    except Exception:  # noqa: BLE001 - 注入解析失败按不可得
        creation = None
    if creation is None:
        return False
    lock_epoch = parse_iso_epoch(lock.start_time)
    if lock_epoch is None:
        return False
    return creation > (lock_epoch + max(0.0, float(tolerance_s)))


def acquire_shard_lock(
    b7_path: str,
    ledger_realpath: str,
    anchors_realpath: str,
    *,
    pid: Optional[int] = None,
    start_time: Optional[str] = None,
    take_over_stale: bool = True,
    creation_time_fn: Optional[Callable[[int], Optional[float]]] = None,
    tolerance_s: float = PROCESS_START_TIME_TOLERANCE_S,
) -> ShardLock:
    """O_CREAT|O_EXCL 抢占；同分片活锁 ⇒ ShardLockHeld；异分片 ⇒ ShardLockConflict。

    活锁判定统一走 `is_shard_lock_stale()`（含 start_time / PID 复用校验）；`creation_time_fn`
    供测试注入进程创建时刻解析器。
    """
    ensure_b7_dir(b7_path)
    path = protocol_path(b7_path, SHARD_LOCK_FILENAME)
    lock = ShardLock(
        ledger_realpath=ledger_realpath,
        anchors_realpath=anchors_realpath,
        pid=int(pid if pid is not None else os.getpid()),
        start_time=start_time or utc_now_iso(),
    )

    def _stale(candidate: ShardLock) -> bool:
        return is_shard_lock_stale(
            candidate, creation_time_fn=creation_time_fn, tolerance_s=tolerance_s
        )

    existing: Optional[ShardLock] = None
    if os.path.exists(path):
        try:
            existing = read_shard_lock(b7_path)
        except ProtocolValidationError:
            existing = None
    if existing is not None:
        same_shard = existing.shard_key == lock.shard_key
        stale = _stale(existing)
        if not stale and same_shard:
            raise ShardLockHeld(
                "分片已被 pid=%d 占用（shard=%s）" % (existing.pid, existing.shard_key)
            )
        if not stale and not same_shard:
            raise ShardLockConflict(
                "shard.lock 归属其他分片（pid=%d, shard=%s）"
                % (existing.pid, existing.shard_key)
            )
        if stale and not take_over_stale:
            raise ShardLockHeld("陈旧锁（pid=%d 已退出）且未允许接管" % existing.pid)
        if stale:
            atomic_write_json(path, lock.to_dict())
            return lock
    for _ in range(_LOCK_READ_RETRIES):
        try:
            handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        except FileExistsError:
            time.sleep(_LOCK_READ_RETRY_SLEEP_S)
            current = read_shard_lock(b7_path)
            if current is not None and not _stale(current):
                if current.shard_key == lock.shard_key:
                    raise ShardLockHeld(
                        "分片已被 pid=%d 占用（并发抢占）" % current.pid
                    )
                raise ShardLockConflict(
                    "shard.lock 归属其他分片（pid=%d）" % current.pid
                )
            try:
                os.remove(path)
            except OSError:  # pragma: no cover
                pass
            continue
        try:
            payload = canonical_json(lock.to_dict()).encode("utf-8")
            os.write(handle, payload)
        finally:
            os.close(handle)
        return lock
    raise ShardLockError("shard.lock 抢占重试耗尽")


def release_shard_lock(b7_path: str, *, pid: Optional[int] = None) -> bool:
    """只释放自己持有的锁；别人的锁不动（防误删）。"""
    path = protocol_path(b7_path, SHARD_LOCK_FILENAME)
    try:
        lock = read_shard_lock(b7_path)
    except ProtocolValidationError:
        return False
    if lock is None:
        return False
    expected_pid = int(pid if pid is not None else os.getpid())
    if lock.pid != expected_pid:
        return False
    try:
        os.remove(path)
    except FileNotFoundError:  # pragma: no cover
        return False
    return True


# ---------------------------------------------------------------------------
# deadline（单趟硬上限 5 s）
# ---------------------------------------------------------------------------


@dataclass
class DeadlineResult:
    ok: bool
    value: Any = None
    error: Optional[str] = None
    timed_out: bool = False
    elapsed_ms: int = 0
    thread: Optional[threading.Thread] = None

    @property
    def thread_alive(self) -> bool:
        return bool(self.thread is not None and self.thread.is_alive())


def run_with_deadline(fn: Callable[..., Any], timeout_s: float, *args: Any, **kwargs: Any) -> DeadlineResult:
    """线程级 deadline：到点即返回 `timed_out=True`（线程无法强杀，由调用方拒绝并发新趟）。"""
    box: Dict[str, Any] = {"ok": False, "value": None, "error": None}

    def _target() -> None:
        try:
            box["value"] = fn(*args, **kwargs)
            box["ok"] = True
        except BaseException as exc:  # noqa: BLE001 - 求值异常只登记不下判
            box["error"] = "%s: %s" % (type(exc).__name__, exc)

    worker = threading.Thread(target=_target, name="b7-eval", daemon=True)
    started = time.monotonic()
    worker.start()
    worker.join(timeout_s)
    elapsed_ms = int((time.monotonic() - started) * 1000)
    timed_out = worker.is_alive()
    return DeadlineResult(
        ok=bool(box["ok"]) and not timed_out,
        value=box["value"],
        error=box["error"],
        timed_out=timed_out,
        elapsed_ms=elapsed_ms,
        thread=worker,
    )


# ---------------------------------------------------------------------------
# 文档派发校验（双端 fixture 共用入口）
# ---------------------------------------------------------------------------


DOC_VALIDATORS: Dict[str, Callable[[Any], Any]] = {
    "tick": validate_tick,
    "outbox": validate_outbox_record,
    "status": validate_status,
    "trip": validate_trip,
    "shard.lock": validate_shard_lock,
}


def validate_document(kind: str, doc: Any) -> Any:
    try:
        validator = DOC_VALIDATORS[kind]
    except KeyError as exc:
        raise ProtocolValidationError("未知协议文档类型: %s" % kind) from exc
    return validator(doc)


__all__ = [
    "PROTOCOL_VERSION",
    "PROTOCOL_VERSION_STR",
    "B7_DIRNAME",
    "TICK_FILENAME",
    "OUTBOX_FILENAME",
    "STATUS_FILENAME",
    "RESULT_FILENAME",
    "TRIPS_FILENAME",
    "SHARD_LOCK_FILENAME",
    "PROTOCOL_STAMP_FILENAME",
    "STOP_FLAG_FILENAME",
    "TICK_THROTTLE_MS",
    "SAFETY_TICK_S",
    "TRIP_DEADLINE_S",
    "OUTBOX_MAX_ROWS_PER_TRIP",
    "TRIPS_MAX_BYTES",
    "TRIPS_MAX_LINES",
    "TRIPS_BACKUP_COUNT",
    "PROCESS_START_TIME_TOLERANCE_S",
    "INSTANCE_TAG_ENV",
    "SPECTRUM_OFFSET_ENV",
    "STATUS_STATES",
    "STATUS_OPTIONAL_KEYS",
    "INTEGRITY_STATES",
    "ProtocolError",
    "ProtocolVersionMismatch",
    "ProtocolValidationError",
    "ShardLockError",
    "ShardLockHeld",
    "ShardLockConflict",
    "OutboxOverflow",
    "Tick",
    "OutboxRecord",
    "Status",
    "Trip",
    "ShardLock",
    "DeadlineResult",
    "Throttle",
    "TickBuffer",
    "utc_now_iso",
    "canonical_json",
    "sha256_hex",
    "idempotency_key",
    "b7_dir",
    "default_b7_dir",
    "instance_b7_dirname",
    "instance_isolation_active",
    "ensure_b7_dir",
    "protocol_path",
    "atomic_write_json",
    "atomic_write_text",
    "read_json",
    "append_jsonl",
    "write_jsonl_atomic",
    "read_jsonl",
    "count_jsonl_lines",
    "validate_tick",
    "write_tick",
    "read_tick",
    "validate_outbox_record",
    "enforce_outbox_rows",
    "append_outbox",
    "read_outbox",
    "validate_status",
    "write_status",
    "read_status",
    "status_is_stale",
    "validate_trip",
    "append_trip",
    "read_trips",
    "annotation_idempotency_key",
    "result_path",
    "validate_result",
    "write_result",
    "read_result",
    "read_protocol_stamp",
    "write_protocol_stamp",
    "require_protocol_compatibility",
    "normalize_realpath",
    "shard_key",
    "pid_alive",
    "parse_iso_epoch",
    "process_start_time_epoch",
    "validate_shard_lock",
    "read_shard_lock",
    "is_shard_lock_stale",
    "acquire_shard_lock",
    "release_shard_lock",
    "run_with_deadline",
    "validate_document",
    "DOC_VALIDATORS",
    "TickDict",
    "OutboxRecordDict",
    "StatusDict",
    "TripDict",
    "ShardLockDict",
]

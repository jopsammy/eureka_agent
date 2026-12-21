"""U1 治理事件日志——append-only 留痕脊梁实现。

以"治理决策"为单元的不可变事件日志，全系统唯一留痕脊梁（被 U2-U6 全程消费）。

契约来源:
    - 接口契约: public/interface_stub/U1_governance_ledger.pyi（实现必须严格匹配签名）
    - 数据契约: public/schema/governance_event_log/governance_event_log.schema.json（写入前必须校验）

存储: JSON lines 文件（{模块目录}/data/events.jsonl，每行一条事件，追加写入）。
设计原则: append 为不可逆操作——写入后不可修改、不可删除，本模块不提供任何
update/delete 能力，从结构上保证 append-only 语义。
"""

import contextlib
import errno
import json
import logging
import os
import time
import uuid as uuid_mod
from datetime import datetime
from typing import Literal, TypedDict

import jsonschema

_LOG = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 路径解析（rules-0 §三 file_pathing：以 __file__ 为基座，禁止相对路径）
# ---------------------------------------------------------------------------
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_MODULE_DIR))  # modules/ 上一级即项目根
_SCHEMA_PATH = os.path.join(
    _PROJECT_ROOT, "public", "schema", "governance_event_log", "governance_event_log.schema.json"
)
# E59（F14d/SB8·L1）：账本落点 env 化（EUREKA_LEDGER_PATH）——多实例各写各自账本。
_USER_DATA_DIR = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
_DATA_FILE = (
    os.environ.get("EUREKA_LEDGER_PATH")
    or (os.path.join(os.path.abspath(os.path.expanduser(_USER_DATA_DIR)),
                     "events.jsonl") if _USER_DATA_DIR else None)
    or os.path.join(_MODULE_DIR, "data", "events.jsonl")
)

# W1-03（f37/B7）：manifest 侧车状态。侧车是 best-effort 观测面，失败只置
# `manifest_stale` 并记日志，**绝不阻断 append**（append-only 脊梁优先）。
_MANIFEST_STALE = False
_MANIFEST_LAST_ERROR = None

# Wave 5 · L-U1（2026-12-05）：共享账本跨进程写。默认开启；`EUREKA_LEDGER_SHARED_WRITE=0`
# 回退逐字节旧行为（无跨进程锁，单写者拓扑）。锁文件默认与账本同目录 `events.jsonl.lock`
# （`EUREKA_LEDGER_LOCK_PATH` 覆盖，禁止落 public/）。有界等待默认 10s（`EUREKA_LEDGER_LOCK_WAIT_S`）。
_SHARED_WRITE_ENV = "EUREKA_LEDGER_SHARED_WRITE"
_LOCK_PATH_ENV = "EUREKA_LEDGER_LOCK_PATH"
_LOCK_WAIT_ENV = "EUREKA_LEDGER_LOCK_WAIT_S"
_DEFAULT_LOCK_WAIT_S = 10.0
_LOCK_POLL_INTERVAL_S = 0.02
# 同进程串行化「文件锁 → append → manifest」整段：避免同进程多线程忙轮询 OS 锁，
# 并保持与 manifest `_UPDATE_LOCK` 的固定锁序（先本锁，后 manifest 锁）。
_SHARED_WRITE_LOCK = None  # type: ignore[assignment]
try:  # 延迟构造，便于既有单测在没有 threading 依赖时仍可导入
    import threading as _threading

    _SHARED_WRITE_LOCK = _threading.Lock()
except Exception:  # pragma: no cover - threading 为标准库，正常不会失败
    _SHARED_WRITE_LOCK = None

# W1-05（f37/B7）：读侧降级。默认轻量校验（与写侧契约检测力等价、成本 ~µs/行）；
# `EUREKA_LEDGER_STRICT=1` 回退逐行 jsonschema 并在坏行处抛 ReplayError。
_REQUIRED_EVENT_FIELDS = (
    "event_type",
    "checkpoint_ref",
    "decision",
    "rationale",
    "source",
    "closure_status",
    "id",
    "timestamp",
)
_EVENT_TYPES = ("permission_裁决", "状态_标注", "审查_结论", "档位_切换", "契约_违规")
_EVENT_SOURCES = ("人类裁决", "规则引擎", "GN-004", "系统自动")
_CLOSURE_STATUSES = ("已闭合", "未闭合", "当前不可判定")
_BADLINE_REGISTRY_MAX = 500
_READ_DIAGNOSTICS: dict = {}

# CH-1（f37 W2-08，add-only）：折叠与水位口径（与 W2 `b7_readmodel` / W4 `u2_annotation_span` 同序同位）。
DEFAULT_POLICY_VERSION = "b7-policy/1"
# 2026-11-16：GN-004 位保留仅为历史位布局兼容；不再作为 support source 参与求值。
_SUPPORT_SOURCES = ("人类裁决", "规则引擎", "GN-004")
_SUPPORT_STATUSES = ("已闭合", "未闭合", "当前不可判定")
_LEGACY_SOURCE_ALIASES = {"gn004": "GN-004", "gn-004": "GN-004"}
_AFFIRMATIVE_DECISIONS = {
    "permission_裁决": frozenset({"allow"}),
}
_ANCHOR_DOMAIN_MARKER = "【锚点域】"


class GovernanceEvent(TypedDict):
    """治理事件日志条目（与 public/schema/governance_event_log/governance_event_log.schema.json 字段一致）。"""

    event_type: Literal["permission_裁决", "状态_标注", "审查_结论", "档位_切换", "契约_违规"]
    checkpoint_ref: str
    decision: str
    rationale: str
    source: Literal["人类裁决", "规则引擎", "GN-004", "系统自动"]
    closure_status: Literal["已闭合", "未闭合", "当前不可判定"]
    id: str
    timestamp: str  # ISO 8601


class FoldSnapshot(TypedDict):
    """单 ref 的折叠快照（CH-1 add-only；与 W2 `b7_readmodel.FoldSnapshot` 同字段）。"""

    ref: str
    last_seq: int
    support_mask: int  # 9 bit 结构编码（bit = source_index*3 + status_index）
    gn004_argmax: str | None  # G1-C 下恒 None
    anchor_hash: str | None  # U1 不读锚点，恒 None
    policy_version: str
    event_count: int


class Watermark(TypedDict):
    """账本读取水位（CH-1 add-only；offset/seq 口径，时间戳不参与）。"""

    ledger_path: str
    ledger_size: int
    committed_bytes: int
    last_seq: int
    generation: int


class LedgerWriteError(Exception):
    """治理事件写入失败（append 失败）。"""


class LedgerLockTimeoutError(LedgerWriteError):
    """共享账本跨进程锁等待超时（显式错误，不得静默丢事件）。

    Attributes:
        lock_path: 超时的锁文件路径。
        wait_seconds: 本次允许的最长等待秒数。
    """

    def __init__(self, lock_path: str, wait_seconds: float) -> None:
        self.lock_path = lock_path
        self.wait_seconds = wait_seconds
        super().__init__(
            f"获取共享账本写锁超时（{wait_seconds:g}s）: {lock_path}"
            "（未写入事件；检查是否存在持锁进程或增大 EUREKA_LEDGER_LOCK_WAIT_S）"
        )


class CheckpointNotFoundError(Exception):
    """回放目标 checkpoint 不存在或日志为空。"""


class ReplayError(Exception):
    """回放过程失败（日志损坏/顺序异常）。"""


# ---------------------------------------------------------------------------
# 内部工具
# ---------------------------------------------------------------------------
_SCHEMA_CACHE = None


def _load_schema() -> dict:
    """加载数据契约 Schema（只读公共区契约，进程内缓存）。"""
    global _SCHEMA_CACHE
    if _SCHEMA_CACHE is not None:
        return _SCHEMA_CACHE
    try:
        with open(_SCHEMA_PATH, "r", encoding="utf-8") as f:
            _SCHEMA_CACHE = json.load(f)
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"数据契约 Schema 加载失败: {_SCHEMA_PATH} ({exc})") from exc
    return _SCHEMA_CACHE


def _validate_event(event: GovernanceEvent) -> None:
    """对事件执行数据契约校验，不通过抛 LedgerWriteError（调用方保证不写入）。"""
    try:
        schema = _load_schema()
    except RuntimeError as exc:
        raise LedgerWriteError(str(exc)) from exc

    try:
        jsonschema.validate(instance=event, schema=schema)
    except jsonschema.ValidationError as exc:
        path = ".".join(str(p) for p in exc.absolute_path) or "<root>"
        raise LedgerWriteError(f"治理事件不符合数据契约（路径: {path}）: {exc.message}") from exc

    # 加固校验：jsonschema.validate 默认不启用 format 校验，此处手动落实
    # schema 描述性约束——id 必须为 RFC 4122 UUID、timestamp 必须为可解析的 ISO 8601。
    try:
        uuid_mod.UUID(str(event.get("id")))
    except (ValueError, TypeError, AttributeError) as exc:
        raise LedgerWriteError(f"治理事件 id 不是合法 UUID: {event.get('id')!r}") from exc

    ts = event.get("timestamp")
    try:
        datetime.fromisoformat(str(ts))
    except (ValueError, TypeError) as exc:
        raise LedgerWriteError(f"治理事件 timestamp 不是合法 ISO 8601: {ts!r}") from exc


# ---------------------------------------------------------------------------
# 对外接口（签名与 U1_governance_ledger.pyi 严格一致）
# ---------------------------------------------------------------------------
def append(event: GovernanceEvent) -> None:
    """追加一条治理事件（append-only，不可变；写入前须通过数据契约校验）。

    Args:
        event: 治理事件，8 个必含字段（event_type/checkpoint_ref/decision/rationale/
            source/closure_status/id/timestamp），写入前经 jsonschema 校验。

    Raises:
        LedgerWriteError: 校验失败或写入失败（不写入、不回滚已写入条目）。
    """
    _append(event, _DATA_FILE)

def replay(checkpoint_ref: str) -> list[GovernanceEvent]:
    """回放指定 checkpoint 的治理事件序列（按 timestamp 升序返回）。

    Args:
        checkpoint_ref: 目标 checkpoint 的唯一引用标识（事件不指向 checkpoint 时为空字符串）。

    Raises:
        CheckpointNotFoundError: 目标 checkpoint 无记录。
        ReplayError: 回放失败（日志损坏/格式异常）。
    """
    return _replay(checkpoint_ref, _DATA_FILE)


def replay_fold(checkpoint_ref: str) -> FoldSnapshot:
    """返回单 ref 的折叠快照（CH-1 add-only；9-bit support_mask）。

    与 W2 `b7_readmodel.fold_events` **同序同位**：
        `bit = source_index*3 + status_index`；
        source = 人类裁决(0) / 规则引擎(1) / GN-004(2)；
        status = 已闭合(0) / 未闭合(1) / 当前不可判定(2)。
        只统计「【锚点域】 + 肯定裁决」事件（permission_裁决+allow / 审查_结论+通过|警示放行）。
    `gn004_argmax` 恒 None（G1-C）；`anchor_hash` 恒 None（U1 不读锚点目录）。

    Raises:
        CheckpointNotFoundError: 目标 checkpoint 无记录（空 ref 不产生 fold）。
        ReplayError: 账本损坏/解析失败（读侧策略同 `replay`）。
    """
    return _replay_fold(checkpoint_ref, _DATA_FILE)


def watermark() -> Watermark:
    """返回账本读取水位（CH-1 add-only；字节 offset / seq，时间戳不参与）。

    `committed_bytes` = 最后一条完整行末字节；尾半行不计、不推进水位。
    `generation` 取 manifest 侧车 generation；侧车缺失/损坏 → 0（不报错）。
    """
    return _watermark(_DATA_FILE)


def strict_mode() -> bool:
    """读侧是否处于严格模式（`EUREKA_LEDGER_STRICT=1`）。"""
    return _strict_enabled()


def read_diagnostics() -> dict:
    """最近一次 `replay()` 的读侧诊断快照（浅拷贝；未 replay 过则为空 dict）。

    字段：`strict / schema_drift / bad_lines / lines_total / lines_valid /
    lines_skipped / matched / ok / registry_path` 等。
    """
    return dict(_READ_DIAGNOSTICS)


def read_integrity_ok() -> bool:
    """读侧完整性是否成立（最近一次 replay 无坏行、无 schema 漂移）。

    **B7 消费约定**：本函数为 `False`（或未 replay 过）时，**不得输出「一致」**；
    未决按 gauge 呈现（I7 fail-closed）。
    """
    return bool(_READ_DIAGNOSTICS.get("ok", False))


def manifest_stale() -> bool:
    """最近一次 append 后 manifest 侧车是否失败（`True` = 侧车落后，账本本身正常）。"""
    return _MANIFEST_STALE


def manifest_last_error() -> str | None:
    """最近一次侧车失败的摘要（`None` = 无失败）。"""
    return _MANIFEST_LAST_ERROR


def reset_manifest_state() -> None:
    """复位侧车状态位（仅测试 / 运维诊断用，不触碰账本）。"""
    global _MANIFEST_STALE, _MANIFEST_LAST_ERROR
    _MANIFEST_STALE = False
    _MANIFEST_LAST_ERROR = None


# ---------------------------------------------------------------------------
# 内部实现（data_file 可注入，供测试以临时目录隔离，不污染真实 data/）
# ---------------------------------------------------------------------------
def _shared_write_enabled() -> bool:
    """共享账本跨进程写是否开启（`EUREKA_LEDGER_SHARED_WRITE`，默认 1=开）。

    `=0` 回退逐字节旧行为：不加跨进程锁（仅推荐单写者拓扑）。
    """
    value = os.environ.get(_SHARED_WRITE_ENV, "1").strip().lower()
    return value not in ("0", "false", "off", "no")


def _lock_wait_seconds() -> float:
    """跨进程锁有界等待秒数（`EUREKA_LEDGER_LOCK_WAIT_S`，默认 10；非法/负值退默认）。"""
    raw = os.environ.get(_LOCK_WAIT_ENV)
    if raw is None or str(raw).strip() == "":
        return _DEFAULT_LOCK_WAIT_S
    try:
        value = float(str(raw).strip())
    except (TypeError, ValueError):
        return _DEFAULT_LOCK_WAIT_S
    return value if value >= 0 else _DEFAULT_LOCK_WAIT_S


def _lock_path_for(data_file: str) -> str:
    """锁文件路径：默认账本同目录 `<账本>.lock`；`EUREKA_LEDGER_LOCK_PATH` 覆盖。"""
    override = os.environ.get(_LOCK_PATH_ENV)
    if override:
        return override
    return data_file + ".lock"


def _ensure_lock_file(lock_path: str) -> None:
    """确保锁文件存在且至少 1 字节（win32 字节区间锁需要可锁字节）。"""
    directory = os.path.dirname(lock_path)
    if directory:
        os.makedirs(directory, exist_ok=True)
    try:
        if os.path.exists(lock_path) and os.path.getsize(lock_path) > 0:
            return
    except OSError:
        pass
    # 空文件 / 不存在：追加 1 个零字节（并发下最多多出几字节，无害）。
    with open(lock_path, "a+b") as f:
        f.seek(0, os.SEEK_END)
        if f.tell() == 0:
            f.write(b"\0")
            f.flush()


def _try_acquire_lock(fd: int) -> bool:
    """尝试非阻塞独占锁第 0 字节；失败（被占用）返回 False。"""
    if os.name == "nt":
        import msvcrt

        try:
            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_NBLCK, 1)
            return True
        except OSError:
            return False
    import fcntl

    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError as exc:
        if exc.errno in (errno.EWOULDBLOCK, errno.EAGAIN, errno.EACCES):
            return False
        raise


def _release_lock(fd: int) -> None:
    """释放第 0 字节锁（best-effort；进程退出时 OS 亦会释放）。"""
    try:
        if os.name == "nt":
            import msvcrt

            os.lseek(fd, 0, os.SEEK_SET)
            msvcrt.locking(fd, msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(fd, fcntl.LOCK_UN)
    except OSError:
        pass


@contextlib.contextmanager
def _interprocess_lock(lock_path: str, wait_seconds: float):
    """跨进程独占锁（Windows `msvcrt` / POSIX `fcntl.flock`，有界等待，finally 释放）。

    超时抛 `LedgerLockTimeoutError`（显式，不静默丢事件）；进程崩溃时 OS 释放 advisory 锁。
    """
    _ensure_lock_file(lock_path)
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o666)
    acquired = False
    try:
        deadline = time.monotonic() + max(0.0, float(wait_seconds))
        while True:
            if _try_acquire_lock(fd):
                acquired = True
                break
            if time.monotonic() >= deadline:
                raise LedgerLockTimeoutError(lock_path, wait_seconds)
            time.sleep(_LOCK_POLL_INTERVAL_S)
        yield
    finally:
        if acquired:
            _release_lock(fd)
        os.close(fd)


def _manifest_enabled() -> bool:
    value = os.environ.get("EUREKA_B7_MANIFEST", "1").strip().lower()
    return value not in ("0", "false", "off", "no")


def _feed_manifest(data_file: str, manifest_path: str | None = None) -> None:
    """append 成功后 best-effort 喂 manifest；任何失败只记日志 + 置 stale。"""
    global _MANIFEST_STALE, _MANIFEST_LAST_ERROR
    if not _manifest_enabled():
        return
    try:
        try:
            from . import u1_ledger_manifest as ledger_manifest
        except ImportError:  # 作为脚本 / 平铺模块导入
            import u1_ledger_manifest as ledger_manifest
        ledger_manifest.update_after_append(data_file, manifest_path)
        _MANIFEST_STALE = False
        _MANIFEST_LAST_ERROR = None
    except Exception as exc:  # 侧车故障绝不能阻断留痕脊梁
        _MANIFEST_STALE = True
        _MANIFEST_LAST_ERROR = f"{type(exc).__name__}: {exc}"
        _LOG.warning(
            "U1 manifest 侧车更新失败（append 已成功，manifest_stale=true）: %s", exc
        )


def _append(
    event: GovernanceEvent,
    data_file: str,
    *,
    manifest_path: str | None = None,
    update_manifest: bool = True,
) -> None:
    """append 的实现体。data_file 注入便于测试隔离。"""
    if not isinstance(event, dict):
        raise LedgerWriteError(f"治理事件必须是 dict（实际类型: {type(event).__name__}）")
    _validate_event(event)

    data_dir = os.path.dirname(data_file)

    def _write_and_feed() -> None:
        try:
            os.makedirs(data_dir, exist_ok=True)
            # newline="\n" 固定行分隔符，保证跨平台 JSONL 行独立
            with open(data_file, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(event, ensure_ascii=False) + "\n")
        except OSError as exc:
            raise LedgerWriteError(f"治理事件写入文件失败: {data_file} ({exc})") from exc
        # W1-03（f37/B7）：append 成功 → best-effort 更新完整性侧车（失败不阻断）。
        # Wave 5 · L-U1：manifest 更新与 append 处于**同一临界区**（同一跨进程锁），
        # 使共享账本下 manifest 侧车与账本一致、无交叉覆盖。
        if update_manifest:
            _feed_manifest(data_file, manifest_path)

    if _shared_write_enabled():
        # 同进程串行化在前，跨进程文件锁在后（固定锁序：本锁 → manifest `_UPDATE_LOCK`）。
        lock = _SHARED_WRITE_LOCK
        if lock is not None:
            with lock:
                with _interprocess_lock(_lock_path_for(data_file), _lock_wait_seconds()):
                    _write_and_feed()
        else:  # pragma: no cover - threading 不可用时的退化路径
            with _interprocess_lock(_lock_path_for(data_file), _lock_wait_seconds()):
                _write_and_feed()
    else:
        # 回退开关：逐字节旧行为（无跨进程锁；仅推荐单写者拓扑）。
        _write_and_feed()

    # N2 U1 自报（f9-blackbox 存量 U-2 补埋，2026-09-21）：账本落盘成功 = U1
    # 真实活动；延迟 import + 静默降级（观测面故障不得阻断留痕脊梁）。
    try:
        from 模块0_核适配层.u0_http_bridge import touch_unit
        touch_unit("U1")
    except Exception:
        pass


def _strict_enabled() -> bool:
    value = os.environ.get("EUREKA_LEDGER_STRICT", "").strip().lower()
    return value in ("1", "true", "yes", "on")


def _ledger_manifest_module():
    try:
        from . import u1_ledger_manifest as ledger_manifest

        return ledger_manifest
    except ImportError:  # 作为脚本 / 平铺模块导入
        import u1_ledger_manifest as ledger_manifest

        return ledger_manifest


def _schema_drift_info(data_file: str) -> tuple[bool, str | None, str | None]:
    """比对 manifest 侧车 `schema_sha` 与当前 schema（无侧车 / 损坏侧车 → 不判漂移）。"""
    try:
        ledger_manifest = _ledger_manifest_module()
        current_sha = ledger_manifest.schema_sha()
    except Exception:
        return False, None, None
    manifest_sha = None
    try:
        manifest_path = ledger_manifest.manifest_path_for(data_file)
        if os.path.isfile(manifest_path):
            manifest_sha = ledger_manifest.load_manifest(manifest_path).get("schema_sha")
    except Exception:
        manifest_sha = None
    drift = bool(manifest_sha and current_sha and manifest_sha != current_sha)
    return drift, manifest_sha, current_sha


def _light_contract_error(record: dict) -> str | None:
    """读侧轻量契约校验（与 `jsonschema` 契约检测力等价，成本 ~µs/行）。

    覆盖：字段集合（additionalProperties=false）、字符串类型、三处枚举、
    timestamp 可解析（回放排序前置；jsonschema 不校验 `format`，此为本层唯一收紧项）。

    刻意**不校验 id 的 UUID 形态**：历史账本存在早期 `evt_*` 形态 id（13 行），
    写侧加固只约束新写入；读侧若收紧会把合法历史判成坏行。
    """
    if set(record.keys()) != set(_REQUIRED_EVENT_FIELDS):
        missing = sorted(set(_REQUIRED_EVENT_FIELDS) - set(record.keys()))
        extra = sorted(set(record.keys()) - set(_REQUIRED_EVENT_FIELDS))
        return f"字段集合不匹配（缺失={missing}，多余={extra}）"
    for field in _REQUIRED_EVENT_FIELDS:
        if not isinstance(record[field], str):
            return f"字段 {field} 类型非字符串（{type(record[field]).__name__}）"
    if record["event_type"] not in _EVENT_TYPES:
        return f"event_type 非法枚举: {record['event_type']!r}"
    if record["source"] not in _EVENT_SOURCES:
        return f"source 非法枚举: {record['source']!r}"
    if record["closure_status"] not in _CLOSURE_STATUSES:
        return f"closure_status 非法枚举: {record['closure_status']!r}"
    try:
        datetime.fromisoformat(str(record["timestamp"]))
    except (ValueError, TypeError):
        return f"timestamp 不是合法 ISO 8601: {record['timestamp']!r}"
    return None


def _contract_error(record: dict) -> str | None:
    """严格模式 / 漂移重验：逐行 `jsonschema`（等价于 W1 之前的 replay 语义）。

    不额外施加写侧加固（UUID / ISO），以免把历史账本判成坏行；时间戳可解析性
    由回放排序阶段（`datetime.fromisoformat`）按既有语义处理。
    """
    try:
        schema = _load_schema()
    except RuntimeError as exc:
        return str(exc)
    try:
        jsonschema.validate(instance=record, schema=schema)
    except jsonschema.ValidationError as exc:
        path = ".".join(str(p) for p in exc.absolute_path) or "<root>"
        return f"schema@{path}: {exc.message}"
    return None


def _support_bit_index(event: dict) -> int | None:
    """事件对 `support_mask` 的位索引；非「锚点域 + 肯定裁决」返回 None。

    与 W2 `b7_readmodel.support_bit_index` / W4 `u2_annotation_span.support_bit_index`
    同一谓词、同一布局；本函数只做结构编码，不解释治理语义。2026-11-16 起
    GN-004 / `审查_结论` 不再置 support 位（历史位保留但不参与求值）。
    """
    source = str(event.get("source") or "")
    source = _LEGACY_SOURCE_ALIASES.get(source, source)
    status = str(event.get("closure_status") or "")
    if source not in ("人类裁决", "规则引擎") or status not in _SUPPORT_STATUSES:
        return None
    if str(event.get("event_type") or "") != "permission_裁决":
        return None
    if str(event.get("decision") or "") not in _AFFIRMATIVE_DECISIONS.get("permission_裁决", ()):
        return None
    if _ANCHOR_DOMAIN_MARKER not in str(event.get("rationale") or ""):
        return None
    return _SUPPORT_SOURCES.index(source) * 3 + _SUPPORT_STATUSES.index(status)


def _badline_registry_path(data_file: str) -> str | None:
    override = os.environ.get("EUREKA_LEDGER_BADLINE_REGISTRY")
    if override:
        return override
    return data_file + ".badlines.json"


def _persist_badline_registry(data_file: str, diagnostics: dict) -> str | None:
    """坏行 / 漂移登记（best-effort 原子写；失败不阻断回放）。"""
    if not diagnostics.get("bad_lines") and not diagnostics.get("schema_drift"):
        return None
    target = _badline_registry_path(data_file)
    if not target:
        return None
    payload = {
        "ledger": os.path.abspath(data_file),
        "generated_at": diagnostics.get("completed_at"),
        "strict": diagnostics.get("strict"),
        "schema_drift": diagnostics.get("schema_drift"),
        "schema_sha_manifest": diagnostics.get("schema_sha_manifest"),
        "schema_sha_current": diagnostics.get("schema_sha_current"),
        "lines_total": diagnostics.get("lines_total"),
        "lines_valid": diagnostics.get("lines_valid"),
        "lines_skipped": diagnostics.get("lines_skipped"),
        "bad_line_total": len(diagnostics.get("bad_lines") or []),
        "bad_lines": (diagnostics.get("bad_lines") or [])[:_BADLINE_REGISTRY_MAX],
        "truncated": len(diagnostics.get("bad_lines") or []) > _BADLINE_REGISTRY_MAX,
    }
    tmp = target + ".tmp"
    try:
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(tmp, "w", encoding="utf-8", newline="\n") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp, target)
        return target
    except OSError as exc:
        _LOG.warning("U1 坏行登记写入失败（回放继续）: %s (%s)", target, exc)
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
        return None


def _finalize_read_diagnostics(
    *,
    data_file: str,
    strict: bool,
    drift: bool,
    manifest_sha: str | None,
    current_sha: str | None,
    lines_total: int,
    lines_valid: int,
    bad_lines: list[dict],
    matched: int,
    completed_at: str,
) -> dict:
    diagnostics = {
        "ledger_path": os.path.abspath(data_file),
        "strict": strict,
        "schema_drift": drift,
        "schema_sha_manifest": manifest_sha,
        "schema_sha_current": current_sha,
        "lines_total": lines_total,
        "lines_valid": lines_valid,
        "lines_skipped": len(bad_lines),
        "bad_lines": list(bad_lines),
        "matched": matched,
        "ok": (not bad_lines) and (not drift),
        "completed_at": completed_at,
    }
    _READ_DIAGNOSTICS.clear()
    _READ_DIAGNOSTICS.update(diagnostics)
    registry_path = _persist_badline_registry(data_file, diagnostics)
    _READ_DIAGNOSTICS["registry_path"] = registry_path
    diagnostics["registry_path"] = registry_path
    return diagnostics


def _collect_valid_records(data_file: str) -> list[tuple[int, dict]]:
    """按读侧策略单遍扫描账本，返回 `(seq, record)`（seq 1 基、空行不占位）。

    读侧降级（W1-05）：
        - 默认：轻量契约校验；坏行**跳过并登记**，`read_integrity_ok()` 置 False。
        - `EUREKA_LEDGER_STRICT=1`：逐行 jsonschema，坏行即抛 `ReplayError`；
          schema 漂移亦抛（fail-closed）。
        - `schema_drift`：非严格模式对该账本**强制重验**（jsonschema），不合规行跳过并登记。
    """
    if not os.path.isfile(data_file):
        raise CheckpointNotFoundError(
            f"目标 checkpoint 无记录（日志文件不存在: {data_file}）"
        )

    strict = _strict_enabled()
    drift, manifest_sha, current_sha = _schema_drift_info(data_file)
    use_contract_validator = strict or drift

    records: list[tuple[int, dict]] = []
    bad_lines: list[dict] = []
    lines_total = 0
    lines_valid = 0
    seq = 0
    completed_at = datetime.now().astimezone().isoformat()

    # 先置「进行中 / 未成立」诊断：任何提前抛错都不会留下上一次的陈旧结论。
    _READ_DIAGNOSTICS.clear()
    _READ_DIAGNOSTICS.update(
        {
            "ledger_path": os.path.abspath(data_file),
            "strict": strict,
            "schema_drift": drift,
            "schema_sha_manifest": manifest_sha,
            "schema_sha_current": current_sha,
            "lines_total": 0,
            "lines_valid": 0,
            "lines_skipped": 0,
            "bad_lines": [],
            "matched": 0,
            "ok": False,
            "completed_at": completed_at,
            "registry_path": None,
        }
    )

    try:
        with open(data_file, "r", encoding="utf-8") as f:
            for line_no, line in enumerate(f, start=1):
                stripped = line.strip()
                if not stripped:  # 跳过空行（空行不占 seq，与 W2 同口径）
                    continue
                lines_total += 1
                seq += 1
                try:
                    record = json.loads(stripped)
                except json.JSONDecodeError as exc:
                    # JSON 结构损坏 = 硬错误（两种模式一致；保留既有语义）
                    raise ReplayError(
                        f"治理事件日志损坏（第 {line_no} 行不是合法 JSON）: {exc}"
                    ) from exc
                if not isinstance(record, dict):
                    raise ReplayError(f"治理事件日志损坏（第 {line_no} 行不是 JSON 对象）")

                error = (
                    _contract_error(record)
                    if use_contract_validator
                    else _light_contract_error(record)
                )
                if error is not None:
                    if strict:
                        _finalize_read_diagnostics(
                            data_file=data_file,
                            strict=strict,
                            drift=drift,
                            manifest_sha=manifest_sha,
                            current_sha=current_sha,
                            lines_total=lines_total,
                            lines_valid=lines_valid,
                            bad_lines=[
                                {
                                    "line": line_no,
                                    "reason": "strict_contract_violation",
                                    "error": error,
                                    "checkpoint_ref": str(record.get("checkpoint_ref", "")),
                                }
                            ],
                            matched=0,
                            completed_at=completed_at,
                        )
                        raise ReplayError(
                            f"治理事件日志不符合数据契约（第 {line_no} 行）: {error}"
                        )
                    reason = "schema_drift_revalidation" if drift else "contract_violation"
                    bad_lines.append(
                        {
                            "line": line_no,
                            "reason": reason,
                            "error": error,
                            "checkpoint_ref": str(record.get("checkpoint_ref", "")),
                        }
                    )
                    continue
                lines_valid += 1
                records.append((seq, record))
    except OSError as exc:
        raise ReplayError(f"治理事件日志读取失败: {data_file} ({exc})") from exc
    except UnicodeDecodeError as exc:
        raise ReplayError(f"治理事件日志编码异常: {data_file} ({exc})") from exc

    _finalize_read_diagnostics(
        data_file=data_file,
        strict=strict,
        drift=drift,
        manifest_sha=manifest_sha,
        current_sha=current_sha,
        lines_total=lines_total,
        lines_valid=lines_valid,
        bad_lines=bad_lines,
        matched=0,
        completed_at=completed_at,
    )

    if strict and drift:
        raise ReplayError(
            "治理事件日志 schema 漂移（manifest.schema_sha != 当前 schema）: "
            f"{manifest_sha} != {current_sha}（strict 模式 fail-closed）"
        )

    return records


def _replay(checkpoint_ref: str, data_file: str) -> list[GovernanceEvent]:
    """replay 的实现体。data_file 注入便于测试隔离（读侧降级见 `_collect_valid_records`）。"""
    records = _collect_valid_records(data_file)
    matched = [event for _seq, event in records if event.get("checkpoint_ref") == checkpoint_ref]
    _READ_DIAGNOSTICS["matched"] = len(matched)

    if not matched:
        raise CheckpointNotFoundError(f"目标 checkpoint 无记录: {checkpoint_ref!r}")

    # 按绝对时刻升序（解析为 datetime 后比较，跨时区仍正确；sorted 稳定保留同刻顺序）
    try:
        return sorted(matched, key=lambda e: datetime.fromisoformat(str(e["timestamp"])))
    except (ValueError, TypeError, KeyError) as exc:
        raise ReplayError(f"治理事件日志时间戳异常，无法按时间序回放: {exc}") from exc


def _replay_fold(checkpoint_ref: str, data_file: str) -> FoldSnapshot:
    """`replay_fold` 实现体（add-only；全扫该 ref 并折叠为 9-bit 快照）。"""
    if not checkpoint_ref:
        raise CheckpointNotFoundError(
            "目标 checkpoint 无记录: ''（空 ref 不产生 fold，与 W2 折叠口径一致）"
        )
    records = _collect_valid_records(data_file)

    last_seq = 0
    mask = 0
    count = 0
    for seq, event in records:
        if event.get("checkpoint_ref") != checkpoint_ref:
            continue
        last_seq = seq
        count += 1
        bit = _support_bit_index(event)
        if bit is not None:
            mask |= 1 << bit

    _READ_DIAGNOSTICS["matched"] = count
    if count == 0:
        raise CheckpointNotFoundError(f"目标 checkpoint 无记录: {checkpoint_ref!r}")

    return FoldSnapshot(
        ref=checkpoint_ref,
        last_seq=last_seq,
        support_mask=mask,
        gn004_argmax=None,
        anchor_hash=None,
        policy_version=DEFAULT_POLICY_VERSION,
        event_count=count,
    )


def _watermark(data_file: str) -> Watermark:
    """`watermark` 实现体：offset/seq 口径（时间戳不参与；manifest 缺失不报错）。"""
    ledger_path = os.path.abspath(data_file)
    ledger_size = 0
    committed_bytes = 0
    last_seq = 0

    if os.path.isfile(data_file):
        ledger_size = os.path.getsize(data_file)
        pos = 0
        try:
            with open(data_file, "rb") as f:
                while True:
                    raw = f.readline()
                    if not raw:
                        break
                    if not raw.endswith(b"\n"):  # 尾半行：不消费、不推进水位
                        break
                    pos += len(raw)
                    body = raw[:-1]
                    if body.endswith(b"\r"):
                        body = body[:-1]
                    if not body.strip():  # 空行不占 seq，也不推进 committed
                        continue
                    last_seq += 1
                    committed_bytes = pos
        except OSError:
            # 读取失败时退化为「仅文件大小」的水位（不抛错，避免拖垮 worker 启动）
            committed_bytes = 0
            last_seq = 0

    generation = 0
    try:
        ledger_manifest = _ledger_manifest_module()
        manifest_path = ledger_manifest.manifest_path_for(data_file)
        if os.path.isfile(manifest_path):
            generation = int(ledger_manifest.load_manifest(manifest_path).get("generation") or 0)
    except Exception:
        generation = 0  # manifest 缺失 / 损坏 / 不可导入 → 0，不报错

    return Watermark(
        ledger_path=ledger_path,
        ledger_size=int(ledger_size),
        committed_bytes=int(committed_bytes),
        last_seq=int(last_seq),
        generation=int(generation),
    )

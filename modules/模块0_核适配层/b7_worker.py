# -*- coding: utf-8 -*-
"""B7 worker（W3A-01 骨架）：独立进程 / 低优先级 / 无窗 / 单趟 deadline 5 s / 可强杀。

范围（f37 topology §二 W3A / CONTRACT §3）：
- 本文件 = worker 进程本体：tick 轮询（容量 1 latest-wins）、status 心跳、shard.lock 单活、
  trips 观测、单趟 deadline；CLI `--once / --run / --status`。
- **不写 U1、不写 `.anchors`、不写 `public/`**；outbox 提交在 P1（W3A-03/W3B-03）接入。
- `evaluate()` 是 P0 占位钩子：P1 由 W2 fold + W4 语义实现；P0 只产出占位结果，不发射。
- 桥热路径（W3B）在 P1 接入 `b7_kick`；本进程不感知桥，仅消费 tick 文件。

进程纪律（AGENTS §4.15/§4.16）：
- 低优先级 = `BELOW_NORMAL_PRIORITY_CLASS`；无窗 = 调用方 `CREATE_NO_WINDOW` + 本进程自隐控制台。
- 单趟硬上限 5 s：`b7_protocol.run_with_deadline`；超时趟记 `degraded` 且不再并发新趟。
- 可强杀：硬杀后 shard.lock 保留陈旧 pid，下一次启动按「pid 已死」接管。
- 单活：同分片第二个 worker 立即退出（rc=4）；不同分片撞同一 b7 目录 ⇒ rc=4（冲突）。

退出码：0 正常；1 未预期错误；3 协议版本不匹配；4 单活/分片冲突；5 单趟 deadline 超时。
"""

from __future__ import annotations

import argparse
import ctypes
import json
import logging
import os
import sys
import time
from dataclasses import dataclass, field
from typing import Any, Dict, Optional

_MODULE_ROOT = os.path.dirname(os.path.abspath(__file__))
_PACKAGE_ROOT = os.path.dirname(_MODULE_ROOT)
for _p in (_PACKAGE_ROOT, _MODULE_ROOT):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import 模块0_核适配层.b7_protocol as proto  # noqa: E402

PROG = "b7-worker"

logger = logging.getLogger("b7_worker")

EXIT_OK = 0
EXIT_ERROR = 1
EXIT_PROTOCOL = 3
EXIT_SHARD = 4
EXIT_DEADLINE = 5

BELOW_NORMAL_PRIORITY_CLASS = 0x00004000
SW_HIDE = 0

DEFAULT_INTERVAL_MS = 100
DEFAULT_HEARTBEAT_MS = 1000
PERSISTENT_INCONSISTENCIES_ENV = "EUREKA_B7_PERSISTENT_INCONSISTENCIES"
POLICY_VERSION_ENV = "EUREKA_B7_POLICY_VERSION"
PARENT_PID_ENV = "EUREKA_B7_PARENT_PID"
TEST_HOOKS_ENV = "EUREKA_B7_WORKER_TEST_HOOKS"
LOCK_WAIT_ENV = "EUREKA_B7_LOCK_WAIT_S"
READMODEL_DB_FILENAME = "readmodel.sqlite"
OUTBOX_BACKLOG_LIMIT = 500
#: 异分片活锁时的进程内**有界**等待窗口（秒）缺省值：窗口内冲突解除即接管继续，
#: 超窗才 exit 4（避免立即退出 + supervisor 热循环）。可用 `--lock-wait-s` / env 覆盖。
DEFAULT_LOCK_WAIT_S = 5.0
_LOCK_WAIT_SLEEP_S = 0.25
#: F37 D4c 代际判据的启动容差（秒）：见 `_tick_is_previous_generation` 的标定注释。
_TICK_PREVIOUS_GENERATION_GRACE_S = 5.0
_OPEN_PREFIX = "B7 依据注记"
_CLOSE_PREFIX = "B7 依据解除"


@dataclass
class WorkerConfig:
    b7_path: str
    ledger: str
    anchors: str
    interval_ms: int = DEFAULT_INTERVAL_MS
    heartbeat_ms: int = DEFAULT_HEARTBEAT_MS
    deadline_s: float = proto.TRIP_DEADLINE_S
    max_runtime_s: float = 0.0
    max_trips: int = 0
    evaluate_sleep_ms: float = 0.0
    lock_wait_s: float = DEFAULT_LOCK_WAIT_S
    persistent_inconsistencies: int = 0
    policy_version: str = "b7-policy/1"


@dataclass
class RuntimeState:
    started_at: str
    last_generation: int = 0
    last_tick_ts: Optional[str] = None
    trips: int = 0
    coalesced: int = 0
    annotations_emitted: int = 0
    persistent_inconsistencies: int = 0
    supported_count: int = 0
    watermark: Dict[str, int] = field(default_factory=lambda: {"last_seq": 0, "committed_bytes": 0})
    integrity: str = "ok"
    state: str = "idle"
    deadline_blocked: bool = False
    deadline_thread: Optional[Any] = None
    #: F37 D4c：上一进程代际遗留 tick 的 WARN 去重键（`<generation>|<ts>`）
    stale_tick_warned: Optional[str] = None


# ---------------------------------------------------------------------------
# 进程属性
# ---------------------------------------------------------------------------


def set_low_priority() -> int:
    """BELOW_NORMAL（Windows）；非 Windows 退 nice(10)。返回生效的优先级类。"""
    if os.name != "nt":
        try:
            os.nice(10)
        except (AttributeError, OSError):  # pragma: no cover - 非 POSIX
            return 0
        return 10
    kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
    kernel32.GetCurrentProcess.restype = ctypes.c_void_p
    kernel32.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint]
    kernel32.SetPriorityClass.restype = ctypes.c_bool
    handle = kernel32.GetCurrentProcess()
    ok = kernel32.SetPriorityClass(handle, BELOW_NORMAL_PRIORITY_CLASS)
    return BELOW_NORMAL_PRIORITY_CLASS if ok else 0


def hide_console_window() -> bool:
    """隐藏本进程自有控制台（无窗兜底；主约束仍是调用方 CREATE_NO_WINDOW）。"""
    if os.name != "nt":
        return False
    try:
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        user32 = ctypes.windll.user32  # type: ignore[attr-defined]
    except AttributeError:  # pragma: no cover
        return False
    kernel32.GetConsoleWindow.restype = ctypes.c_void_p
    user32.ShowWindow.argtypes = [ctypes.c_void_p, ctypes.c_int]
    hwnd = kernel32.GetConsoleWindow()
    if not hwnd:
        return False
    user32.ShowWindow(hwnd, SW_HIDE)
    return True


# ---------------------------------------------------------------------------
# 求值（W2 fold + W4 语义 + outbox；worker 绝不写 U1）
# ---------------------------------------------------------------------------


class _DryRunLedger(object):
    """U2 落账注入点替身：收集事件、**绝不写 U1**（worker 只写 outbox）。"""

    def __init__(self) -> None:
        self.events: list = []

    def append(self, event: Dict[str, Any]) -> None:
        self.events.append(dict(event))

    def replay(self, checkpoint_ref: str) -> list:  # 满足 set_ledger 的 Ledger 协议
        return []


def _annotation_kind(event: Dict[str, Any]) -> str:
    decision = str(event.get("decision") or "")
    return "close" if decision.startswith(_CLOSE_PREFIX) else "open"


def _build_outbox_row(event: Dict[str, Any], spans_mod: Any) -> Optional[Dict[str, Any]]:
    basis = spans_mod.extract_basis_key(event.get("rationale"))
    if not basis:
        return None
    kind = _annotation_kind(event)
    return {
        "basis_key": basis,
        "event": dict(event),
        "idempotency_key": proto.annotation_idempotency_key(kind, basis),
        "ts": proto.utc_now_iso(),
    }


def _rebuild_spans(
    semantics: Any,
    spans_mod: Any,
    prior_rows: list,
    effective_events: list,
    result_by_basis: Dict[str, Dict[str, Any]],
    results: Dict[str, Dict[str, Any]],
) -> Any:
    """按**已进入 outbox（含 pending 复用）的事件**重建 span 表。

    只有事件确实可提交（本趟写入 outbox 或已在 outbox 待提交）才更新 span；
    被截断（>12 行/趟）的事件不落 span，下一趟会重新推导并补发。
    """
    store = semantics.AnnotationStore.from_rows(prior_rows)
    kept_open = set()
    for event in effective_events:
        basis = spans_mod.extract_basis_key(event.get("rationale"))
        if not basis:
            continue
        if _annotation_kind(event) == "close":
            span = store.get(basis)
            if span is not None:
                spans_mod.close_span(
                    span,
                    close_event_id=str(event.get("id") or ""),
                    closed_at=event.get("timestamp"),
                )
            continue
        result = result_by_basis.get(basis)
        if result is None:
            continue
        store.put(
            spans_mod.new_span(
                basis_key=basis,
                ref=str(result.get("checkpoint_ref") or ""),
                evidence_state=str(result.get("evidence_state") or ""),
                reason_code=str(result.get("reason_code") or ""),
                count_ledger=1,
                count_observed=1,
                first_event_id=str(event.get("id") or ""),
                opened_at=event.get("timestamp"),
            )
        )
        kept_open.add(basis)
    for span in store.spans():
        if (
            span.get("open")
            and span.get("ref") in results
            and span.get("basis_key") not in kept_open
        ):
            try:
                spans_mod.observe_span(span, 1)
            except ValueError:
                continue
    return store


def _result_doc(
    results: Dict[str, Dict[str, Any]],
    gauge: Dict[str, Any],
    *,
    watermark: Dict[str, int],
    policy_version: str,
    lag_ms: int,
    integrity: str = "ok",
    integrity_error: str = "",
) -> Dict[str, Any]:
    doc = {
        "protocol": proto.PROTOCOL_VERSION,
        "ts": proto.utc_now_iso(),
        "lagMs": int(lag_ms),
        "policyVersion": policy_version,
        "integrity": integrity,
        "watermark": {
            "last_seq": int(watermark.get("last_seq", 0)),
            "committed_bytes": int(watermark.get("committed_bytes", 0)),
        },
        "evidenceTrusted": integrity == "ok",
        "gauge": dict(gauge),
        "results": {ref: dict(result) for ref, result in results.items()},
    }
    if integrity_error:
        doc["integrityError"] = integrity_error
    return doc


#: 完整性校验结果缓存：key = (ledger size/mtime_ns, manifest size/mtime_ns)。
#: 稳态（无 append/篡改）复用上次结论；任何尺寸/时间变化都强制重验（fail-closed 不缓存旧绿）。
_INTEGRITY_CACHE: Dict[str, tuple] = {}


def _integrity_gate(ledger_path: str) -> tuple:
    """W1 manifest 完整性门（A-L5-02）：返回 `(integrity, reason)`。

    - 侧车关闭 / 侧车不存在 → `off`（允许对账，但不得声称「有证据一致」）；
    - 侧车存在但读取/校验失败 → `failed`（fail-closed：不发射、不出结论）；
    - 侧车有效 → `ok`。
    """
    try:
        from 模块1_治理事件日志 import u1_ledger_manifest as manifest_mod
    except Exception as exc:  # noqa: BLE001 —— 依赖缺失退化 off（不臆造完整性）
        return "off", "manifest_unavailable: %s: %s" % (type(exc).__name__, exc)
    try:
        if not manifest_mod.enabled():
            return "off", "manifest_disabled"
        path = manifest_mod.manifest_path_for(ledger_path)
        if not os.path.isfile(path):
            return "off", "manifest_absent"
        ledger_stat = os.stat(ledger_path)
        manifest_stat = os.stat(path)
        cache_key = (
            int(ledger_stat.st_size),
            int(ledger_stat.st_mtime_ns),
            int(manifest_stat.st_size),
            int(manifest_stat.st_mtime_ns),
        )
        cached = _INTEGRITY_CACHE.get(ledger_path)
        if cached is not None and cached[0] == cache_key:
            return str(cached[1]), str(cached[2])
        document = manifest_mod.load_manifest(path)
        validation = manifest_mod.validate_manifest(document, ledger_path=ledger_path)
    except Exception as exc:  # noqa: BLE001 —— 任何读取/校验异常都 fail-closed
        return "failed", "%s: %s" % (type(exc).__name__, exc)
    if not validation.ok:
        reason = "; ".join(list(validation.errors)[:5]) or "validate_failed"
        _INTEGRITY_CACHE[ledger_path] = (cache_key, "failed", reason)
        return "failed", reason
    _INTEGRITY_CACHE[ledger_path] = (cache_key, "ok", "")
    return "ok", ""


def _write_failed_result(
    b7_path: str, *, policy_version: str, lag_ms: int, reason: str
) -> None:
    """fail-closed 快照：清空 results（不得回放旧结论冒充当前）。"""
    proto.write_result(
        b7_path,
        _result_doc(
            {},
            {
                "anchorCount": 0,
                "supportedCount": 0,
                "contradictedCount": 0,
                "unverifiedCount": 0,
                "noClaimCount": 0,
                "unknownCount": 0,
                "persistentInconsistencies": 0,
                "policyVersion": policy_version,
            },
            watermark={"last_seq": 0, "committed_bytes": 0},
            policy_version=policy_version,
            lag_ms=lag_ms,
            integrity="failed",
            integrity_error=reason,
        ),
    )


def evaluate(ctx: Dict[str, Any]) -> Dict[str, Any]:
    """单趟 LDR 求值：W2 增量 fold + W4 依据对账 + outbox 发射（不写 U1）。

    失败一律 `degraded=True`（cold/incremental 失败不得假绿）；异常不逃逸出 trip。
    """
    b7_path = str(ctx.get("b7_path") or "")
    ledger = str(ctx.get("ledger") or "")
    anchors = str(ctx.get("anchors") or "")
    policy = str(ctx.get("policy_version") or "b7-policy/1")
    coalesced = int(ctx.get("coalesced") or 0)
    queue_depth = int(ctx.get("queue_depth") or 0)
    start = time.perf_counter()
    cpu_start = time.process_time()

    sleep_ms = float(ctx.get("evaluate_sleep_ms") or 0.0)
    if sleep_ms > 0:
        time.sleep(sleep_ms / 1000.0)

    out: Dict[str, Any] = {
        "evaluated": False,
        "stage": "ldr",
        "policy_version": policy,
        "delta_bytes": 0,
        "dirty_refs": 0,
        "emitted": 0,
        "degraded": False,
        "integrity": "ok",
        "watermark": {"last_seq": 0, "committed_bytes": 0},
        "gauge": None,
    }
    try:
        from 模块0_核适配层 import b7_readmodel
        from 模块2_状态投影引擎 import u2_annotation_span as spans_mod
        from 模块2_状态投影引擎 import u2_state_projection as projection
        from 模块2_状态投影引擎 import u2_upgrade_reconcile as semantics
    except Exception as exc:  # noqa: BLE001 - 依赖缺失 = 显式降级
        out.update(evaluated=False, degraded=True, integrity="failed",
                   error="import_failed: %s: %s" % (type(exc).__name__, exc))
        return out

    if not ledger or not os.path.isfile(ledger):
        out.update(degraded=True, integrity="failed", error="ledger_missing")
        return out

    # W1 manifest 完整性门（A-L5-02）：fail-closed 时不发射、不出结论。
    integrity, integrity_reason = _integrity_gate(ledger)
    if integrity == "failed":
        out.update(
            evaluated=True,
            degraded=True,
            integrity="failed",
            error="integrity_failed: " + integrity_reason,
            integrity_reason=integrity_reason,
        )
        try:
            _write_failed_result(
                b7_path,
                policy_version=policy,
                lag_ms=int(ctx.get("lag_ms") or 0),
                reason=integrity_reason,
            )
        except Exception:  # noqa: BLE001 —— 快照写失败不得影响 fail-closed 判定
            pass
        return out
    out["integrity"] = integrity
    out["integrity_reason"] = integrity_reason

    model = None
    try:
        model = b7_readmodel.ReadModel(
            db_path=os.path.join(b7_path, READMODEL_DB_FILENAME),
            ledger_path=ledger,
            anchors_dir=anchors or None,
            policy_version=policy,
        )
        update = model.update()
        scan = model.scan_anchors()
        folds = model.all_folds()
        payloads = dict(scan.get("payloads") or {})
        prior_rows = [dict(row) for row in model.conn.execute("SELECT * FROM annotation_span")]
        results = semantics.reconcile_from_fold(
            folds, payloads, policy, prior_spans=prior_rows
        )

        dry = _DryRunLedger()
        previous = getattr(projection, "_LEDGER", None)
        projection._LEDGER = dry
        try:
            store_probe = semantics.AnnotationStore.from_rows(prior_rows)
            outcome = semantics.emit_annotations(results, store_probe)
        finally:
            projection._LEDGER = previous

        pending_rows, _invalid_outbox = proto.read_outbox(b7_path)
        pending_by_key = {row.idempotency_key: row for row in pending_rows}
        new_rows = []
        for event in outcome.get("events") or []:
            row = _build_outbox_row(event, spans_mod)
            if row is not None:
                new_rows.append(row)

        to_append: list = []
        effective_events: list = []
        for row in new_rows:
            key = row["idempotency_key"]
            pending = pending_by_key.get(key)
            if pending is not None:
                effective_events.append(dict(pending.event))
                continue
            if len(to_append) >= proto.OUTBOX_MAX_ROWS_PER_TRIP:
                continue  # 本趟截断：下一趟重新推导并补发
            to_append.append(row)
            effective_events.append(row["event"])

        if to_append:
            proto.append_outbox(b7_path, to_append)

        result_by_basis = {
            str(result.get("basis_key")): result for result in results.values()
        }
        store = _rebuild_spans(
            semantics, spans_mod, prior_rows, effective_events, result_by_basis, results
        )
        for span in store.spans():
            if span.get("basis_key"):
                model.upsert_span(span)

        for ref, result in results.items():
            try:
                model.reconcile(
                    ref,
                    str(result.get("anchor_status") or ""),
                    projected_status=str(result.get("projected_status") or ""),
                    consistent=bool(result.get("consistent")),
                    has_governance_record=bool(result.get("has_governance_record")),
                    human_intervention=bool(result.get("human_intervention")),
                    evidence_state=str(result.get("evidence_state") or ""),
                    reason_code=str(result.get("reason_code") or ""),
                    basis_key=str(result.get("basis_key") or ""),
                )
            except KeyError:
                continue  # 无 fold 的 ref（锚点有声明、账本无事件）不写 reconcile 行

        gauge = semantics.reconcile_gauge(results, policy_version=policy)
        watermark = model.watermark()
        lag_ms = int(ctx.get("lag_ms") or 0)
        final_integrity = "failed" if model.recovered else integrity
        proto.write_result(
            b7_path,
            _result_doc(
                results,
                gauge,
                watermark=watermark,
                policy_version=policy,
                lag_ms=lag_ms,
                integrity=final_integrity,
                integrity_error="" if final_integrity == "ok" else integrity_reason,
            ),
        )

        backlog = proto.count_jsonl_lines(proto.protocol_path(b7_path, proto.OUTBOX_FILENAME))
        backlog_limit = int(
            os.environ.get("EUREKA_B7_OUTBOX_BACKLOG_LIMIT", OUTBOX_BACKLOG_LIMIT)
        )
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        cpu_ms = (time.process_time() - cpu_start) * 1000.0
        emitted = len(to_append)
        try:
            model.record_telemetry(
                dur_ms=elapsed_ms,
                delta_bytes=int(update.get("delta_bytes") or 0),
                dirty_refs=len(scan.get("updated") or []) + int(update.get("refs") or 0),
                emitted=emitted,
                coalesced=coalesced,
                queue_depth=queue_depth,
                cpu_ms=cpu_ms,
            )
        except Exception:  # noqa: BLE001 - telemetry 失败不得影响对账
            pass

        out.update(
            evaluated=True,
            delta_bytes=int(update.get("delta_bytes") or 0),
            dirty_refs=len(scan.get("updated") or []) + int(update.get("refs") or 0),
            emitted=emitted,
            degraded=bool(backlog > backlog_limit) or bool(model.recovered),
            integrity=final_integrity,
            watermark={
                "last_seq": int(watermark.get("last_seq", 0)),
                "committed_bytes": int(watermark.get("committed_bytes", 0)),
            },
            gauge=dict(gauge),
            annotations_total=sum(
                1 for span in store.spans() if span.get("open")
            ),
            outbox_backlog=backlog,
            spans=len(store.spans()),
            dur_ms=int(elapsed_ms),
        )
        return out
    except Exception as exc:  # noqa: BLE001 - 求值失败 = degraded（不假绿）
        out.update(
            evaluated=False,
            degraded=True,
            integrity="failed",
            error="%s: %s" % (type(exc).__name__, exc),
        )
        return out
    finally:
        if model is not None:
            try:
                model.close()
            except Exception:  # noqa: BLE001
                pass


# ---------------------------------------------------------------------------
# status / trips
# ---------------------------------------------------------------------------


def _now_iso_ms() -> str:
    return proto.utc_now_iso()


def _iso_to_epoch(value: Optional[str]) -> Optional[float]:
    if not value:
        return None
    try:
        from datetime import datetime

        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _lag_ms(state: RuntimeState) -> int:
    stamp = _iso_to_epoch(state.last_tick_ts)
    if stamp is None:
        return 0
    return max(0, int((time.time() - stamp) * 1000))


def _build_status(cfg: WorkerConfig, state: RuntimeState, *, queue_depth: int = 0) -> proto.Status:
    return proto.Status(
        state=state.state,
        pid=os.getpid(),
        started_at=state.started_at,
        lag_ms=_lag_ms(state),
        queue_depth=1 if queue_depth else 0,
        coalesced=state.coalesced,
        annotations_emitted=state.annotations_emitted,
        persistent_inconsistencies=state.persistent_inconsistencies,
        supported_count=state.supported_count,
        watermark=dict(state.watermark),
        integrity=state.integrity,
    )


def write_heartbeat(cfg: WorkerConfig, state: RuntimeState, *, queue_depth: int = 0) -> proto.Status:
    status = _build_status(cfg, state, queue_depth=queue_depth)
    proto.write_status(cfg.b7_path, status)
    return status


# ---------------------------------------------------------------------------
# 单趟
# ---------------------------------------------------------------------------


def _run_trip(cfg: WorkerConfig, state: RuntimeState, tick: proto.Tick) -> proto.DeadlineResult:
    gap = max(0, tick.generation - state.last_generation - 1)
    state.coalesced += gap
    state.last_generation = max(state.last_generation, tick.generation)
    state.last_tick_ts = tick.ts

    ctx = {
        "b7_path": cfg.b7_path,
        "ledger": cfg.ledger,
        "anchors": cfg.anchors,
        "tick": tick.to_dict(),
        "evaluate_sleep_ms": cfg.evaluate_sleep_ms,
        "policy_version": cfg.policy_version,
        "coalesced": gap,
        "queue_depth": 1,
        "lag_ms": _lag_ms(state),
    }
    outcome = proto.run_with_deadline(evaluate, cfg.deadline_s, ctx)
    result = outcome.value if isinstance(outcome.value, dict) else {}

    if outcome.timed_out:
        state.state = "degraded"
        state.deadline_blocked = True
        state.deadline_thread = outcome.thread
    elif outcome.ok:
        state.state = "running"
        state.deadline_blocked = False
        state.deadline_thread = None
        if result.get("degraded"):
            state.state = "degraded"
        if result.get("integrity"):
            state.integrity = result["integrity"]
        if isinstance(result.get("watermark"), dict):
            state.watermark = {
                "last_seq": int(result["watermark"].get("last_seq", 0)),
                "committed_bytes": int(result["watermark"].get("committed_bytes", 0)),
            }
        gauge = result.get("gauge")
        if isinstance(gauge, dict):
            state.persistent_inconsistencies = int(
                gauge.get("persistentInconsistencies", 0) or 0
            )
            state.supported_count = int(gauge.get("supportedCount", 0) or 0)
        state.annotations_emitted += int(result.get("emitted", 0) or 0)
    else:
        state.state = "degraded"

    trip = proto.Trip(
        dur_ms=outcome.elapsed_ms,
        pid=os.getpid(),
        delta_bytes=int(result.get("delta_bytes", 0) or 0),
        dirty_refs=int(result.get("dirty_refs", 0) or 0),
        emitted=int(result.get("emitted", 0) or 0),
        coalesced=gap,
        queue_depth=0,
    )
    try:
        proto.append_trip(cfg.b7_path, trip)
    except OSError:
        state.state = "degraded"
    state.trips += 1
    write_heartbeat(cfg, state)
    return outcome


def _tick_is_new(state: RuntimeState, tick: Optional[proto.Tick]) -> bool:
    if tick is None:
        return False
    return tick.generation > state.last_generation


def _tick_is_previous_generation(state: RuntimeState, tick: Optional[proto.Tick]) -> bool:
    """`tick.ts` 早于本进程启动 ⇒ **疑似**上一进程代际遗留的 tick（F37 D4c）。

    `tick.json` 跨进程持久，而 `last_generation` 每进程从 0 起：桥清理失败时旧 tick 的
    generation 远大于新桥产出（现场 109 vs 1），若照常 `_run_trip` 会把 `last_generation`
    抬到旧值，真实 tick 随后被 `_tick_is_new` 判旧而静默忽略。本判据只识别代际，不改
    正常回合（tick.ts >= started_at）行为；ISO 解析用既有 `_iso_to_epoch`。

    **启动容差（`_TICK_PREVIOUS_GENERATION_GRACE_S`）**：tick 可能由**同一桥代际**在
    worker 拉起前写入——`--once` 同步单趟模式即「先写 tick 再起进程」，当前每案实测
    进程启动（解释器 + 导入 + 取锁）<1s。若按字面 `ts < started_at` 直接判遗留，同代际
    真实 tick 会被误判跳过（实证：test_b7_worker.py 20 案全红）。故要求早于启动**超过**
    容差：底噪 = 冷启动实测 <1s（重负载 ≤3s），取 5.0s ≈ 启动窗上限 × 1.7 余量，与
    `TRIP_DEADLINE_S` 同量级。失效条件：worker 冷启动 >5s（极端负载）时同代际 tick 可能
    被误判 → 按新实测重标定（桥侧归档 = 叶 A `_b7_archive_stale_tick` 为主防线，本条为
    清理失败时的兜底）。
    """
    if tick is None:
        return False
    tick_epoch = _iso_to_epoch(tick.ts)
    started_epoch = _iso_to_epoch(state.started_at)
    if tick_epoch is None or started_epoch is None:
        return False
    return tick_epoch < (started_epoch - _TICK_PREVIOUS_GENERATION_GRACE_S)


def _warn_previous_generation_tick(state: RuntimeState, tick: proto.Tick) -> None:
    """每个遗留 tick 只 WARN 一次（按 (generation, ts) 去重，防 run_loop 刷屏）。"""
    key = "%s|%s" % (tick.generation, tick.ts)
    if state.stale_tick_warned == key:
        return
    state.stale_tick_warned = key
    logger.warning(
        "[WARN] B7 上一进程代际遗留 tick 已跳过（不抬升 last_generation）："
        "generation=%s ts=%s started_at=%s",
        tick.generation, tick.ts, state.started_at,
    )


# ---------------------------------------------------------------------------
# 运行形态
# ---------------------------------------------------------------------------


def run_once(cfg: WorkerConfig, state: RuntimeState) -> int:
    tick = proto.read_tick(cfg.b7_path)
    if _tick_is_previous_generation(state, tick):
        _warn_previous_generation_tick(state, tick)
        tick = None
    if not _tick_is_new(state, tick):
        state.state = "idle"
        write_heartbeat(cfg, state)
        return EXIT_OK
    outcome = _run_trip(cfg, state, tick)
    if outcome.timed_out:
        return EXIT_DEADLINE
    return EXIT_OK


def run_loop(cfg: WorkerConfig, state: RuntimeState) -> int:
    stop_path = proto.protocol_path(cfg.b7_path, proto.STOP_FLAG_FILENAME)
    try:
        os.remove(stop_path)  # 清掉上一次运行遗留的停止标记
    except FileNotFoundError:
        pass
    started = time.monotonic()
    next_heartbeat = 0.0
    parent_pid = _parent_pid()
    try:
        while True:
            if os.path.exists(stop_path):
                break
            # 宿主死亡看护：父进程被强杀时不得留孤儿 worker（锁/状态/计算资源）
            if parent_pid and not proto.pid_alive(parent_pid):
                break
            if cfg.max_runtime_s > 0 and (time.monotonic() - started) >= cfg.max_runtime_s:
                break
            if cfg.max_trips > 0 and state.trips >= cfg.max_trips:
                break

            if state.deadline_blocked and not (
                state.deadline_thread is not None and state.deadline_thread.is_alive()
            ):
                state.deadline_blocked = False
                state.deadline_thread = None

            tick = proto.read_tick(cfg.b7_path)
            if _tick_is_previous_generation(state, tick):
                # F37 D4c：上一进程代际遗留（tick.ts < started_at）跳过——
                # 不抬 last_generation，随后更小的真实 generation 仍可处理。
                _warn_previous_generation_tick(state, tick)
                tick = None
            if _tick_is_new(state, tick) and not state.deadline_blocked:
                _run_trip(cfg, state, tick)
            elif state.deadline_blocked:
                state.state = "degraded"

            now = time.monotonic()
            if now >= next_heartbeat:
                write_heartbeat(cfg, state, queue_depth=1 if _tick_is_new(state, tick) else 0)
                next_heartbeat = now + max(0.05, cfg.heartbeat_ms / 1000.0)
            time.sleep(max(0.01, cfg.interval_ms / 1000.0))
    except KeyboardInterrupt:  # pragma: no cover - 交互终止
        pass
    return EXIT_OK


# ---------------------------------------------------------------------------
# `--status`
# ---------------------------------------------------------------------------


def status_snapshot(cfg: WorkerConfig) -> Dict[str, Any]:
    status = None
    status_error = None
    try:
        status = proto.read_status(cfg.b7_path)
    except proto.ProtocolError as exc:
        status_error = str(exc)
    lock = None
    lock_error = None
    try:
        lock = proto.read_shard_lock(cfg.b7_path)
    except proto.ProtocolError as exc:
        lock_error = str(exc)
    tick = None
    tick_error = None
    try:
        tick = proto.read_tick(cfg.b7_path)
    except proto.ProtocolError as exc:
        tick_error = str(exc)
    trips, invalid = proto.read_trips(cfg.b7_path)
    return {
        "protocol": proto.PROTOCOL_VERSION,
        "b7": cfg.b7_path,
        "lock": lock.to_dict() if lock else None,
        "lockError": lock_error,
        "status": status.to_dict() if status else None,
        "statusError": status_error,
        "tick": tick.to_dict() if tick else None,
        "tickError": tick_error,
        "trips": {"count": len(trips), "invalid": invalid},
        "pid": os.getpid(),
    }


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=PROG, description="B7 worker（f37 W3A）")
    mode = parser.add_mutually_exclusive_group(required=False)
    mode.add_argument("--once", action="store_true", help="至多跑一趟后退出")
    mode.add_argument("--run", action="store_true", help="常驻轮询 tick（stop.flag / max-* 收敛）")
    mode.add_argument("--status", action="store_true", help="只读快照（不取锁、不写文件）")
    parser.add_argument("--b7-dir", default=None, help="B7 侧车目录（默认 <ledger 同级>/b7）")
    parser.add_argument("--ledger", default=None, help="账本路径（worker 只读）")
    parser.add_argument("--anchors", default=None, help="锚点目录（worker 只读）")
    parser.add_argument("--interval-ms", type=int, default=DEFAULT_INTERVAL_MS)
    parser.add_argument("--heartbeat-ms", type=int, default=DEFAULT_HEARTBEAT_MS)
    parser.add_argument("--deadline-s", type=float, default=proto.TRIP_DEADLINE_S)
    parser.add_argument("--max-runtime-s", type=float, default=0.0)
    parser.add_argument("--max-trips", type=int, default=0)
    parser.add_argument("--evaluate-sleep-ms", type=float, default=0.0,
                        help="仅测试钩子（需 EUREKA_B7_WORKER_TEST_HOOKS=1）")
    parser.add_argument("--lock-wait-s", type=float, default=None,
                        help="异分片活锁时的进程内有界等待秒（缺省 %s / env %s）"
                             % (DEFAULT_LOCK_WAIT_S, LOCK_WAIT_ENV))
    parser.add_argument("--json", action="store_true", help="机器可读输出")
    return parser


def _parent_pid() -> int:
    """宿主父进程 PID（bridge 注入）；0 = 无父进程看护（guard 独立拉起）。"""
    raw = os.environ.get(PARENT_PID_ENV)
    if not raw:
        return 0
    try:
        return max(0, int(raw))
    except ValueError:
        return 0


def _user_data_dir() -> str:
    raw = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    return os.path.abspath(os.path.expanduser(raw)) if raw else ""


def _default_ledger_path() -> str:
    """未显式给 ledger 时按 U1 真相源解析（与 bridge/guard 同源，不猜 cwd）。"""
    configured = os.environ.get("EUREKA_LEDGER_PATH")
    if configured:
        return os.path.abspath(configured)
    user_data = _user_data_dir()
    if user_data:
        return os.path.join(user_data, "events.jsonl")
    return os.path.join(_PACKAGE_ROOT, "模块1_治理事件日志", "data", "events.jsonl")


def _default_anchors_path() -> str:
    configured = os.environ.get("EUREKA_BRIDGE_ANCHORS_DIR")
    if configured:
        return os.path.abspath(configured)
    user_data = _user_data_dir()
    if user_data:
        return os.path.join(user_data, "anchors", "state")
    return os.path.join(os.path.dirname(_PACKAGE_ROOT), ".eureka", ".anchors", "state")


def _selected_mode(args: argparse.Namespace) -> str:
    """无显式模式时默认 `run`（W5 guard 以 `python -m ...b7_worker` 无参拉起）。"""
    if args.status:
        return "status"
    if args.once:
        return "once"
    return "run"


def _resolve_b7(args: argparse.Namespace) -> str:
    if args.b7_dir:
        return os.path.abspath(args.b7_dir)
    env_dir = os.environ.get("EUREKA_B7_DIR")
    if env_dir:
        return os.path.abspath(env_dir)
    # 独占隔离实例：按 tag/offset 派生每实例目录（默认共享不派生，保持逐字兼容）。
    if proto.instance_isolation_active(os.environ):
        derived = proto.instance_b7_dirname(proto.default_b7_dir(), os.environ)
        if derived:
            return derived
    # 回落与 cfg.ledger 同源（修正旧版用 cwd/events.jsonl 与 ledger 缺省不一致的分片错配）。
    ledger = (
        args.ledger
        or os.environ.get("EUREKA_B7_LEDGER")
        or _default_ledger_path()
    )
    return os.path.join(os.path.dirname(os.path.abspath(ledger)), proto.B7_DIRNAME)


def _acquire_lock_with_wait(
    cfg: WorkerConfig,
    *,
    wait_s: Optional[float] = None,
    acquire_fn: Optional[Any] = None,
    sleep_fn: Any = time.sleep,
    monotonic_fn: Any = time.monotonic,
) -> "proto.ShardLock":
    """取分片锁；异分片活锁时**进程内有界等待**（代码级 deadline），超窗才向上抛。

    - `ShardLockHeld`（同分片活锁）**不**等待：保持立即 `exit 4`（既有语义不变）。
    - `ShardLockConflict`（异分片活锁）：在 `wait_s` 窗口内按固定间隔重试取锁；
      期间冲突解除 ⇒ 直接返回接管锁；超窗仍冲突 ⇒ 原样抛出（由 main 转 `exit 4`）。
    - 有界：循环次数受 `wait_s / _LOCK_WAIT_SLEEP_S` 约束，无无界循环。
    """
    window = float(cfg.lock_wait_s if wait_s is None else wait_s)
    acquire = acquire_fn or proto.acquire_shard_lock
    deadline = monotonic_fn() + max(0.0, window)
    while True:
        try:
            return acquire(cfg.b7_path, cfg.ledger, cfg.anchors)
        except proto.ShardLockConflict:
            remaining = deadline - monotonic_fn()
            if remaining <= 0:
                raise
            sleep_fn(min(_LOCK_WAIT_SLEEP_S, remaining))


def _config_from_args(args: argparse.Namespace) -> WorkerConfig:
    test_hooks = os.environ.get(TEST_HOOKS_ENV) == "1"
    sleep_ms = float(args.evaluate_sleep_ms or 0.0) if test_hooks else 0.0
    gauge = os.environ.get(PERSISTENT_INCONSISTENCIES_ENV, "0")
    try:
        persistent = int(gauge)
    except ValueError:
        persistent = 0
    lock_wait_s = args.lock_wait_s
    if lock_wait_s is None:
        try:
            lock_wait_s = float(os.environ.get(LOCK_WAIT_ENV, DEFAULT_LOCK_WAIT_S))
        except ValueError:
            lock_wait_s = DEFAULT_LOCK_WAIT_S
    return WorkerConfig(
        b7_path=_resolve_b7(args),
        ledger=(
            args.ledger
            or os.environ.get("EUREKA_B7_LEDGER")
            or _default_ledger_path()
        ),
        anchors=(
            args.anchors
            or os.environ.get("EUREKA_B7_ANCHORS")
            or _default_anchors_path()
        ),
        policy_version=os.environ.get(POLICY_VERSION_ENV) or "b7-policy/1",
        interval_ms=int(args.interval_ms),
        heartbeat_ms=int(args.heartbeat_ms),
        deadline_s=float(args.deadline_s),
        max_runtime_s=float(args.max_runtime_s),
        max_trips=int(args.max_trips),
        evaluate_sleep_ms=sleep_ms,
        lock_wait_s=max(0.0, float(lock_wait_s)),
        persistent_inconsistencies=persistent,
    )


def _emit(payload: Dict[str, Any], as_json: bool) -> None:
    text = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    if as_json:
        sys.stdout.write(text + "\n")
        sys.stdout.flush()
        return
    sys.stdout.write(text + "\n")
    sys.stdout.flush()


def main(argv: Optional[list] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    cfg = _config_from_args(args)
    mode = _selected_mode(args)

    if mode == "status":
        _emit(status_snapshot(cfg), args.json)
        return EXIT_OK

    set_low_priority()
    hide_console_window()
    proto.ensure_b7_dir(cfg.b7_path)

    try:
        proto.require_protocol_compatibility(cfg.b7_path)
    except proto.ProtocolVersionMismatch as exc:
        _emit({"ok": False, "error": "protocol_mismatch", "detail": str(exc),
               "protocol": proto.PROTOCOL_VERSION}, args.json)
        return EXIT_PROTOCOL
    except proto.ProtocolError as exc:
        _emit({"ok": False, "error": "protocol_invalid", "detail": str(exc)}, args.json)
        return EXIT_PROTOCOL

    try:
        lock = _acquire_lock_with_wait(cfg)
    except proto.ShardLockHeld as exc:
        _emit({"ok": False, "error": "shard_lock_held", "detail": str(exc)}, args.json)
        return EXIT_SHARD
    except proto.ShardLockConflict as exc:
        _emit({"ok": False, "error": "shard_lock_conflict", "detail": str(exc)}, args.json)
        return EXIT_SHARD
    except proto.ProtocolError as exc:
        _emit({"ok": False, "error": "shard_lock_error", "detail": str(exc)}, args.json)
        return EXIT_ERROR

    state = RuntimeState(
        started_at=lock.start_time,
        state="running",
        persistent_inconsistencies=cfg.persistent_inconsistencies,
    )
    code = EXIT_OK
    try:
        write_heartbeat(cfg, state)
        if mode == "once":
            code = run_once(cfg, state)
        else:
            code = run_loop(cfg, state)
    except Exception as exc:  # noqa: BLE001 - worker 崩溃须落盘状态后退出
        state.state = "failed"
        try:
            write_heartbeat(cfg, state)
        except Exception:  # noqa: BLE001
            pass
        _emit({"ok": False, "error": "worker_failed", "detail": "%s: %s" % (type(exc).__name__, exc)},
              args.json)
        code = EXIT_ERROR
    finally:
        try:
            if state.state != "failed":
                if code != EXIT_OK:
                    state.state = "degraded"
                elif state.state == "running":
                    state.state = "idle"
            write_heartbeat(cfg, state)
        except Exception:  # noqa: BLE001
            pass
        proto.release_shard_lock(cfg.b7_path)
    _emit({"ok": code == EXIT_OK, "code": code, "pid": os.getpid(), "trips": state.trips,
           "state": state.state, "protocol": proto.PROTOCOL_VERSION}, args.json)
    return code


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())

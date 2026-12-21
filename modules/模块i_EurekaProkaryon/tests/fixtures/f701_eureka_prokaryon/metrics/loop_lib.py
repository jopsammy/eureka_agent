"""F701 E0b · closed-loop 压载引擎（closed-loop load generator）。

把 M2 从「注入完再测尾流」改为 **closed-loop 持续压载**：

    worker_i :=
        while now < window_deadline:
            POST /session               (新会话)
            POST /session/{id}/prompt   (短 prompt)
            poll GET /session/{id}/state 直到「完成」
            立刻下一轮（新会话）

**完成判定（臂差异唯一分支）**：
  - baseline（opencode adapter）：state != busy ∧ GET /session/{id}/message 消息数 >= 2
  - fixed / adaptive（A0 网关）  ：state == terminal

窗口：
  - warmup：起点 = t0；窗口开始 = 全部 worker 至少完成 1 轮（或 warmup_ms 用尽）
  - steady：--steady-ms（默认 5000）；窗口内 worker 持续发，不是「先注入再等」
  - 截止即停：窗口 deadline 后不再发起新 turn；在途等待 <= --drain-ms，未完成记 in_flight_at_end

数据面：
  - events_total / events_in_window：读 DB `event` 表（与探测 `--db` 同一文件）
  - effective 规则复用 `run_0/diag/diaglib.py`（只读 import；失败则内联同规则并注明）

本文件只提供引擎；不自行起臂、不写 verdict / manifest。
"""

from __future__ import annotations

import json
import os
import secrets
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Mapping

import probe_lib as lib

# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------


@dataclass
class LoopConfig:
    arm: str = "baseline"
    n: int = 100
    steady_ms: int = 5000
    warmup_ms: int = 1000
    drain_ms: int = 3000
    poll_ms: int = 20
    turn_timeout_s: float = 30.0
    max_api_calls: int = 0
    window_end_grace_ms: int = 250
    hard_exit_s: float = 110.0
    health_sample_ms: int = 100
    prompt_text: str = "Reply with exactly: OK"
    min_window_share: float = 0.07


class _Capped(RuntimeError):
    """API 费用 / 调用上限触发（立刻停，标 capped=True）。"""


# ---------------------------------------------------------------------------
# effective 事件规则（复用 diaglib，失败则内联）
# ---------------------------------------------------------------------------


def _import_diaglib() -> tuple[Any, str]:
    """只读 import run_0/diag/diaglib.py；失败返回 (None, 'inline_fallback')。"""
    try:
        here = os.path.dirname(os.path.abspath(__file__))
        diag_dir = os.path.join(os.path.dirname(here), "run_0", "diag")
        if os.path.isdir(diag_dir) and diag_dir not in sys.path:
            sys.path.insert(0, diag_dir)
        import diaglib  # type: ignore

        return diaglib, "diaglib_import"
    except Exception:  # noqa: BLE001
        return None, "inline_fallback"


def _classify_event(type_: str) -> str:
    t = str(type_ or "")
    if t.startswith("session.created"):
        return "session.created"
    if t.startswith("session.terminal"):
        return "session.terminal"
    if t.startswith("message.part.") or t.startswith("part."):
        return "part.*"
    if t.startswith("message."):
        return "message.*"
    if t.startswith("tool."):
        return "tool.*"
    if t.startswith("permission."):
        return "permission.*"
    if t.startswith("session.updated") or t.startswith("session.status") or t.startswith("session.idle"):
        return "session.status|idle"
    if t.startswith("arm."):
        return "arm.audit"
    return "other"


def _as_mapping(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _key_of(cls: str, data: Mapping[str, Any]) -> str | None:
    if cls == "message.*":
        info = _as_mapping(data.get("info"))
        part = _as_mapping(data.get("part"))
        value = (data.get("messageID") or data.get("message_id")
                 or part.get("messageID") or part.get("message_id") or info.get("id"))
    elif cls == "part.*":
        part = _as_mapping(data.get("part"))
        value = part.get("id") or data.get("part_id")
    elif cls == "tool.*":
        call = _as_mapping(data.get("call"))
        value = (data.get("tool_call_id") or data.get("callID") or data.get("call_id")
                 or call.get("id") or data.get("id"))
    elif cls == "permission.*":
        value = data.get("request_id") or data.get("requestID") or data.get("id")
    else:
        return None
    return str(value) if value not in (None, "") else None


def _inline_taxonomy(events: list[dict[str, Any]]) -> dict[str, int]:
    """内联复刻 diaglib.compute_taxonomy 的 effective 规则（逐字对齐）。"""
    buckets: dict[str, list[dict[str, Any]]] = {}
    for idx, ev in enumerate(events):
        agg = str(ev.get("aggregate_id"))
        data = _as_mapping(ev.get("data"))
        cls = _classify_event(str(ev.get("type")))
        buckets.setdefault(cls, []).append({
            "idx": idx,
            "aggregate_id": agg,
            "seq": ev.get("seq"),
            "key": _key_of(cls, data),
            "effective": False,
        })
    for cls, items in buckets.items():
        if cls in ("session.created", "session.terminal"):
            seen: set[str] = set()
            for item in items:
                if item["aggregate_id"] not in seen:
                    seen.add(item["aggregate_id"])
                    item["effective"] = True
        elif cls in ("message.*", "part.*", "tool.*", "permission.*"):
            last: dict[str, int] = {}
            for pos, item in enumerate(items):
                if item["key"] is None:
                    continue
                slot = last.get(item["key"])
                if slot is None or int(item["seq"] or 0) >= int(items[slot]["seq"] or 0):
                    last[item["key"]] = pos
            for pos in last.values():
                items[pos]["effective"] = True
    total = sum(len(v) for v in buckets.values())
    effective = sum(1 for v in buckets.values() for item in v if item["effective"])
    return {"total": total, "effective": effective, "invalid": total - effective}


def _read_events(db_path: str) -> list[dict[str, Any]]:
    conn = lib.open_db_readonly(db_path)
    try:
        rows = conn.execute(
            "SELECT event_id, aggregate_id, seq, type, data, appended_at_ms "
            "FROM event ORDER BY aggregate_id, seq"
        ).fetchall()
    finally:
        conn.close()
    out: list[dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        raw = item.get("data")
        if isinstance(raw, str):
            try:
                item["data"] = json.loads(raw)
            except json.JSONDecodeError:
                item["data"] = {"_raw": raw}
        out.append(item)
    return out


def compute_effective(events: list[dict[str, Any]], diaglib: Any) -> dict[str, Any]:
    if diaglib is not None:
        tax = diaglib.compute_taxonomy(events)
        totals = tax.get("totals") or {}
        return {
            "total": int(totals.get("all_events") or 0),
            "effective": int(totals.get("effective_events") or 0),
            "invalid": int(totals.get("invalid_events") or 0),
            "source": "diaglib_import",
        }
    result = _inline_taxonomy(events)
    result["source"] = "inline_fallback"
    return result


# ---------------------------------------------------------------------------
# 引擎
# ---------------------------------------------------------------------------


@dataclass
class _Counters:
    api_calls: int = 0
    billable_calls: int = 0
    completed_sessions: int = 0
    completed_turns: int = 0
    turns_failed: int = 0
    in_flight: int = 0
    inflight_max: int = 0
    health_depth_max: int = 0
    health_depth_max_reported: int = 0
    workers_done: int = 0
    capped: bool = False
    ready_workers: set[int] = field(default_factory=set)
    errors: list[str] = field(default_factory=list)
    health_samples: int = 0
    outcomes: dict[str, int] = field(default_factory=dict)
    turn_samples: list[dict[str, Any]] = field(default_factory=list)


class LoopEngine:
    def __init__(self, client: lib.HttpClient, wall: lib.Wall, cfg: LoopConfig) -> None:
        self.client = client
        self.wall = wall
        self.cfg = cfg
        self.base_url = client.base_url
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._monitor_stop = threading.Event()
        self.c = _Counters()
        self.window_opened = False
        self.warmup_ready_all = False
        self.warmup_wait_s: float | None = None
        self.window_start_mono: float | None = None
        self.window_deadline_mono: float | None = None
        self.drain_deadline_mono: float | None = None
        self.window_start_epoch_ms: int | None = None
        self.window_end_epoch_ms: int | None = None
        self.run_start_mono = time.monotonic()
        self.total_elapsed_s: float | None = None
        self.in_flight_at_end = 0
        self.wall_exc: BaseException | None = None
        self._monitor_client: lib.HttpClient | None = None

    # -- helpers -----------------------------------------------------------
    def _error(self, message: str) -> None:
        with self._lock:
            if len(self.c.errors) < 200:
                self.c.errors.append(message)

    def _call(self, method: str, path: str, body: Any = None) -> lib.HttpResult:
        is_prompt = method.upper() == "POST" and path.rstrip("/").endswith("/prompt")
        with self._lock:
            # v3（2026-11-10，real 实测修正）：`max_api_calls` 是**费用上限**，只统计会触发模型的
            # `POST .../prompt`；旧实现把所有 HTTP 请求（含 state/message 轮询）计入，导致 20ms 轮询下
            # 立即触顶 → completed=0。诊断轮实证。
            if self.cfg.max_api_calls and self.c.billable_calls >= self.cfg.max_api_calls:
                self.c.capped = True
                self._stop.set()
                raise _Capped(f"max_billable_calls={self.cfg.max_api_calls} reached")
            self.c.api_calls += 1
            if is_prompt:
                self.c.billable_calls += 1
        return self.client.request(method, path, body=body)

    def _state_body(self, sid: str) -> Mapping[str, Any] | None:
        res = self._call("GET", f"/session/{sid}/state")
        if res.status != 200 or not isinstance(res.body, Mapping):
            return None
        return res.body

    def _state(self, sid: str) -> str | None:
        res = self._call("GET", f"/session/{sid}/state")
        if res.status != 200 or not isinstance(res.body, Mapping):
            return None
        return str(res.body.get("state")) if res.body.get("state") is not None else None

    def _message_count(self, sid: str) -> int:
        res = self._call("GET", f"/session/{sid}/message")
        if res.status != 200 or not isinstance(res.body, Mapping):
            return 0
        messages = res.body.get("messages")
        return len(messages) if isinstance(messages, list) else 0

    def _turn_limit(self, turn_deadline: float) -> float:
        limit = turn_deadline
        drain = self.drain_deadline_mono
        if drain is not None:
            limit = min(limit, drain)
        return limit

    def _wait_complete(self, sid: str, turn_deadline: float) -> str:
        poll = max(0.005, self.cfg.poll_ms / 1000.0)
        self._seen_busy = False
        while True:
            # 每轮重算 limit：窗口/排空 deadline 可能在 turn 进行中途才建立
            # （warmup 期间启动的 turn 必须随 drain deadline 一起截断，不得挂到 turn_timeout）。
            limit = self._turn_limit(turn_deadline)
            now = time.monotonic()
            if now >= limit:
                return "aborted"
            self.wall.check()
            if self.cfg.arm == "baseline":
                state = self._state(sid)
                if state == "busy":
                    self._seen_busy = True
                if state is not None and state != "busy":
                    # v2（2026-11-10，real 实测修正）：以「观测到 busy → 回到非 busy」为完成，
                    # 不要求 messages>=2（真实模型下 assistant 消息落盘可能晚于 idle；
                    # 旧判据会使 worker 卡到 turn_deadline → completed=0）。
                    if self._seen_busy:
                        return "completed"
            else:
                body = self._state_body(sid)
                if body is not None and body.get("state") == "terminal":
                    reason = body.get("terminal_reason") or body.get("reason")
                    # 只有 completed/None 计为完成；failed/其它 → 记为失败轮（不得算吞吐）
                    if reason in (None, "", "completed"):
                        return "completed"
                    return "failed"
            if now < limit:
                self.wall.sleep(min(poll, max(0.0, limit - time.monotonic())))

    def _run_turn(self, idx: int) -> str:
        sid = "ses_" + secrets.token_hex(12)
        created = self._call("POST", "/session", {
            "session_id": sid,
            "agent": "eureka",
            "model": {"provider": "probe", "model_id": "probe"},
            "metadata": {"f701_probe": "M2LOOP", "worker": idx},
        })
        if created.status not in (200, 201):
            self._error(f"create:{idx}:status={created.status}:code={created.code()}")
            return "error"
        prompted = self._call("POST", f"/session/{sid}/prompt", {
            "message_id": "msg_" + secrets.token_hex(12),
            "text": self.cfg.prompt_text,
            "parts": None,
            "delivery": "steer",
            "agent": None,
            "model": None,
        })
        if prompted.status not in (200, 202):
            self._error(f"prompt:{idx}:status={prompted.status}:code={prompted.code()}")
            return "error"
        with self._lock:
            self.c.in_flight += 1
            if self.c.in_flight > self.c.inflight_max:
                self.c.inflight_max = self.c.in_flight
        turn_t0 = time.monotonic()
        try:
            outcome = self._wait_complete(sid, turn_t0 + float(self.cfg.turn_timeout_s))
            with self._lock:
                if len(self.c.turn_samples) < 12:
                    self.c.turn_samples.append({
                        "worker": idx, "outcome": outcome,
                        "elapsed_ms": int((time.monotonic() - turn_t0) * 1000),
                        "window_open": bool(self.window_opened),
                    })
            return outcome
        finally:
            with self._lock:
                self.c.in_flight -= 1

    def _worker(self, idx: int) -> None:
        try:
            while not self._stop.is_set():
                deadline = self.window_deadline_mono
                if deadline is not None and time.monotonic() >= deadline:
                    break
                self.wall.check()
                outcome = self._run_turn(idx)
                with self._lock:
                    self.c.outcomes[outcome] = int(self.c.outcomes.get(outcome, 0)) + 1
                if outcome == "completed":
                    with self._lock:
                        self.c.completed_sessions += 1
                        self.c.completed_turns += 1
                        self.c.ready_workers.add(idx)
                elif outcome in ("error", "failed"):
                    with self._lock:
                        self.c.turns_failed += 1
        except _Capped:
            pass
        except lib.WallExceeded as exc:
            with self._lock:
                if self.wall_exc is None:
                    self.wall_exc = exc
            self._stop.set()
        except lib.ObservationUnavailable as exc:
            # D-T2：10048/10061 等在 probe_lib 内已重试；只有重试耗尽才走到这里，
            # 必须带 transient_exhausted=true 标记，避免与产品失败混同。
            marker = " transient_exhausted=true" if getattr(exc, "transient_exhausted", False) else ""
            self._error(f"worker:{idx}:{type(exc).__name__}:{exc}{marker}")
        except Exception as exc:  # noqa: BLE001
            self._error(f"worker:{idx}:{type(exc).__name__}:{exc}")
        finally:
            with self._lock:
                self.c.workers_done += 1

    def _monitor(self) -> None:
        """采样 /healthz 的 queue_depth / queue_depth_max（无墙客户端，不作 heartbeat）。"""
        monitor = lib.HttpClient(self.base_url, wall=None)
        self._monitor_client = monitor
        interval = max(0.02, self.cfg.health_sample_ms / 1000.0)
        while not self._monitor_stop.is_set():
            try:
                health = monitor.healthz()
                counters = health.get("counters") if isinstance(health, Mapping) else {}
                counters = counters if isinstance(counters, Mapping) else {}
                depth = counters.get("queue_depth")
                depth_max = counters.get("queue_depth_max")
                with self._lock:
                    self.c.health_samples += 1
                    if isinstance(depth, int) and depth > self.c.health_depth_max:
                        self.c.health_depth_max = depth
                    if isinstance(depth_max, int) and depth_max > self.c.health_depth_max_reported:
                        self.c.health_depth_max_reported = depth_max
            except Exception:  # noqa: BLE001
                pass
            self._monitor_stop.wait(interval)

    # -- main --------------------------------------------------------------
    def run(self) -> dict[str, Any]:
        hard_timer = threading.Timer(float(self.cfg.hard_exit_s), lambda: os._exit(97))
        hard_timer.daemon = True
        hard_timer.start()
        monitor = threading.Thread(target=self._monitor, name="f701-m2loop-monitor", daemon=True)
        monitor.start()
        threads = [
            threading.Thread(target=self._worker, args=(i,), name=f"f701-m2loop-{i}", daemon=True)
            for i in range(max(1, int(self.cfg.n)))
        ]
        try:
            for thread in threads:
                thread.start()
            self._warmup()
            self._open_window()
            self._hold_window()
            self._set_stop_at_deadline()
            self._drain(threads)
        finally:
            self._stop.set()
            self._monitor_stop.set()
            join_deadline = time.monotonic() + 5.0
            for thread in threads:
                thread.join(timeout=max(0.05, join_deadline - time.monotonic()))
            hard_timer.cancel()
            # D-T2：worker 已 join，安全关闭所有 keep-alive 连接（防句柄/TIME_WAIT 残留）。
            self.client.close_all()
            if self._monitor_client is not None:
                self._monitor_client.close_all()
            with self._lock:
                self.in_flight_at_end = int(self.c.in_flight)
                self.total_elapsed_s = time.monotonic() - self.run_start_mono
        if self.wall_exc is not None:
            raise self.wall_exc
        return self._summary()

    def _warmup(self) -> None:
        deadline = time.monotonic() + max(0, int(self.cfg.warmup_ms)) / 1000.0
        started = time.monotonic()
        ready = False
        while time.monotonic() < deadline:
            self.wall.check()
            with self._lock:
                ready = len(self.c.ready_workers) >= max(1, int(self.cfg.n))
            if ready:
                break
            self.wall.sleep(0.02)
        self.warmup_ready_all = ready
        self.warmup_wait_s = round(time.monotonic() - started, 3)

    def _open_window(self) -> None:
        with self._lock:
            now = time.monotonic()
            self.window_start_mono = now
            self.window_start_epoch_ms = int(time.time() * 1000)
            self.window_deadline_mono = now + max(0, int(self.cfg.steady_ms)) / 1000.0
            self.drain_deadline_mono = self.window_deadline_mono + max(0, int(self.cfg.drain_ms)) / 1000.0
            self.window_opened = True

    def _hold_window(self) -> None:
        assert self.window_deadline_mono is not None
        while True:
            self.wall.check()
            remaining = self.window_deadline_mono - time.monotonic()
            if remaining <= 0:
                return
            self.wall.sleep(min(0.02, remaining))

    def _set_stop_at_deadline(self) -> None:
        with self._lock:
            self.window_end_epoch_ms = int(time.time() * 1000) + max(0, int(self.cfg.window_end_grace_ms))
        self._stop.set()  # 窗口截止：不再发起新 turn

    def _drain(self, threads: list[threading.Thread]) -> None:
        assert self.drain_deadline_mono is not None
        while time.monotonic() < self.drain_deadline_mono:
            with self._lock:
                if self.c.workers_done >= len(threads):
                    return
            self.wall.check()
            self.wall.sleep(0.02)

    # -- summary -----------------------------------------------------------
    def _summary(self) -> dict[str, Any]:
        http_stats = self.client.stats
        with self._lock:
            return {
                "arm": self.cfg.arm,
                "n": int(self.cfg.n),
                "steady_ms": int(self.cfg.steady_ms),
                "warmup_ms": int(self.cfg.warmup_ms),
                "drain_ms": int(self.cfg.drain_ms),
                "warmup_ready_all": bool(self.warmup_ready_all),
            "outcomes": dict(self.c.outcomes),
            "turn_samples": list(self.c.turn_samples),
                "warmup_wait_s": self.warmup_wait_s,
                "window_opened": bool(self.window_opened),
                "window_start_epoch_ms": self.window_start_epoch_ms,
                "window_end_epoch_ms": self.window_end_epoch_ms,
                "api_calls": int(self.c.api_calls),
                "billable_calls": int(self.c.billable_calls),
                "capped": bool(self.c.capped),
                "completed_sessions": int(self.c.completed_sessions),
                "completed_turns": int(self.c.completed_turns),
                "turns_failed": int(self.c.turns_failed),
                "in_flight_at_end": int(self.in_flight_at_end),
                "queue_depth_max": max(int(self.c.health_depth_max),
                                       int(self.c.health_depth_max_reported),
                                       int(self.c.inflight_max)),
                "queue_depth_max_local": int(self.c.inflight_max),
                "queue_depth_max_health": int(self.c.health_depth_max),
                "queue_depth_max_reported": int(self.c.health_depth_max_reported),
                "health_samples": int(self.c.health_samples),
                "total_elapsed_s": round(float(self.total_elapsed_s or 0.0), 3),
                "errors": list(self.c.errors),
                # D-T2：连接复用 / 瞬态重试观测面
                "reuse_enabled": bool(self.client.reuse),
                "http_requests": int(http_stats.get("requests") or 0),
                "http_attempts": int(http_stats.get("attempts") or 0),
                "http_connections": int(http_stats.get("connections") or 0),
                "http_reuse_hits": int(http_stats.get("reuse_hits") or 0),
                "transient_retries": int(http_stats.get("retries") or 0),
                "transient_resource_retries": int(http_stats.get("transient_retries") or 0),
                "transient_exhausted": int(http_stats.get("transient_exhausted") or 0),
                "http_reconnects": int(http_stats.get("reconnects") or 0),
            }


# ---------------------------------------------------------------------------
# 指标装配
# ---------------------------------------------------------------------------


def _ratio(num: int | None, den: int | None) -> float | None:
    if num is None or den in (None, 0):
        return None
    return round(float(num) / float(den), 6)


def build_metrics(summary: Mapping[str, Any], db_path: str, window_s: float,
                  diaglib: Any) -> dict[str, Any]:
    events = _read_events(db_path)
    events_total = len(events)
    start = summary.get("window_start_epoch_ms")
    end = summary.get("window_end_epoch_ms")
    if isinstance(start, int) and isinstance(end, int):
        in_window = [e for e in events if start <= int(e.get("appended_at_ms") or 0) <= end]
    else:
        in_window = []
    events_in_window = len(in_window)
    eff_all = compute_effective(events, diaglib)
    eff_win = compute_effective(in_window, diaglib)
    completed_sessions = int(summary.get("completed_sessions") or 0)
    completed_turns = int(summary.get("completed_turns") or 0)
    total_elapsed_s = float(summary.get("total_elapsed_s") or 0.0)
    metrics = {
        # 原始
        "n": int(summary.get("n") or 0),
        "completed_sessions": completed_sessions,
        "completed_turns": completed_turns,
        "events_total": events_total,
        "events_in_window": events_in_window,
        "window_s": round(float(window_s), 3),
        "queue_depth_max": int(summary.get("queue_depth_max") or 0),
        "in_flight_at_end": int(summary.get("in_flight_at_end") or 0),
        "errors": list(summary.get("errors") or []),
        # D-T2：连接复用 / 瞬态端口耗尽观测面（修复前后对比口径）
        "reuse_enabled": bool(summary.get("reuse_enabled")),
        "http_requests": int(summary.get("http_requests") or 0),
        "http_attempts": int(summary.get("http_attempts") or 0),
        "http_connections": int(summary.get("http_connections") or 0),
        "http_reuse_hits": int(summary.get("http_reuse_hits") or 0),
        "transient_retries": int(summary.get("transient_retries") or 0),
        "transient_resource_retries": int(summary.get("transient_resource_retries") or 0),
        "transient_exhausted": int(summary.get("transient_exhausted") or 0),
        "http_reconnects": int(summary.get("http_reconnects") or 0),
        # 归一化
        "completed_sessions_per_s": _ratio(completed_sessions, window_s),
        "completed_turns_per_s": _ratio(completed_turns, window_s),
        "events_per_s_window": _ratio(events_in_window, window_s),
        "events_per_s_total": _ratio(events_total, total_elapsed_s),
        "events_per_session": _ratio(events_total, completed_sessions),
        "events_per_turn": _ratio(events_total, completed_turns),
        # 窗口占比（上一轮 12.9x 的核心解释项）
        "window_share": _ratio(events_in_window, events_total),
        # effective（diaglib 规则）
        "effective_events": int(eff_all["effective"]),
        "invalid_events": int(eff_all["invalid"]),
        "effective_per_s": _ratio(int(eff_all["effective"]), window_s),
        "effective_events_in_window": int(eff_win["effective"]),
        "effective_invalid_in_window": int(eff_win["invalid"]),
        "effective_rule_source": eff_all["source"],
    }
    return metrics

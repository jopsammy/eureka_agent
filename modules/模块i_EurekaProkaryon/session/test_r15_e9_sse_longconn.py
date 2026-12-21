"""R15 W1-E9：核侧 SSE 长连 / 心跳 / 写超时 / 跨聚合游标（RED → GREEN）。

被测（写面 = ``session/**``）：
- ``session/http_api.py::_serve_sse``：写超时服从心跳、心跳按配置发出、跨聚合取游标；
- ``session/config.py::sse_write_timeout_s``：超时不变式（> heartbeat + margin）；
- ``session/router.py::fetch_events_multi(default_after)`` / ``resolve_event_cursor``。

上游缺陷（E5R 实证）：45.7min 内 546 次 ``/api/event`` 建连（≈每 5.02s），96.1% 原生帧是
历史回放（每次重连 ``after_seq=-1`` 全量），canonical 送达 ≈7.8s。假设：固定
``settimeout(5.0)`` 与心跳 15s 互不知情 → 写阻塞即掉流 → 重连再全量回放（自反馈）。

本脚本不启动真实核 / 桥 / dev：http_api 层 in-process http.server + 桩服务。
F40 唯一入口：``--script .../test_r15_e9_sse_longconn.py --script-arg --out --script-arg <dir>``。
"""
from __future__ import annotations

import argparse
import http.client
import json
import os
import socket
import sys
import threading
import time
import traceback
from pathlib import Path
from types import SimpleNamespace

_HERE = os.path.dirname(os.path.abspath(__file__))
_MODULE_DIR = os.path.dirname(_HERE)
_MODULES_DIR = os.path.dirname(_MODULE_DIR)
for _path in (_HERE, os.path.join(_MODULE_DIR, "aep"), _MODULES_DIR):
    if _path not in sys.path:
        sys.path.insert(0, _path)

import http_api  # noqa: E402
from config import ExecConfig, sse_heartbeat_s, sse_write_timeout_s  # noqa: E402
from http_api import ExecutionApp, _Handler, make_server  # noqa: E402
from errors import ExecutionError  # noqa: E402

SID_A = "ses_" + "a" * 23 + "1"
SID_B = "ses_" + "b" * 23 + "2"
# E5R 观测到的重连节奏 ≈5.02s；旧实现固定 settimeout(5.0) —— 写阻塞跨过该量级即掉流。
OBSERVED_STALL_S = 5.05
LEGACY_FIXED_TIMEOUT_S = 5.0
HARD_DEADLINE_S = 110.0

_WATCHDOG_STATE: dict = {"armed": False, "daemon": None, "interval_s": None, "triggered": False}


def _arm_watchdog(seconds: float = HARD_DEADLINE_S) -> threading.Timer:
    def _abort() -> None:
        _WATCHDOG_STATE["triggered"] = True
        heartbeat("watchdog_timeout", {"deadline_s": seconds})
        try:
            sys.stderr.write(f"WATCHDOG hard deadline {seconds}s exceeded; aborting\n")
            sys.stderr.flush()
        except Exception:  # noqa: BLE001
            pass
        os._exit(97)

    timer = threading.Timer(seconds, _abort)
    timer.daemon = True
    timer.start()
    _WATCHDOG_STATE.update({"armed": timer.is_alive(), "daemon": timer.daemon,
                            "interval_s": timer.interval, "triggered": False})
    return timer


def heartbeat(step: str, extra: dict | None = None) -> None:
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    payload = {"step": step}
    if extra:
        payload.update(extra)
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("PROGRESS " + json.dumps(payload, ensure_ascii=False) + "\n")
    except OSError:
        pass


# --------------------------------------------------------------------------- 行构造


def _event(agg: str, seq: int, etype: str = "message.user") -> dict:
    return {
        "event_id": f"evt_e9_{agg[-3:]}_{seq:08d}",
        "aggregate_id": agg,
        "seq": seq,
        "type": etype,
        "data": {},
        "durable": True,
        "causation_id": None,
        "correlation_id": "corr_e9",
        "fencing_token": 1,
        "schema_version": 1,
        "appended_at_ms": 1760000000000 + seq * 10 + (0 if agg == SID_A else 1),
    }


# --------------------------------------------------------------------------- 桩服务


class MultiStubService:
    """跨聚合只读桩：语义对齐 RouterService.fetch_events_multi（每会话独立游标）。"""

    def __init__(self, rows: list[dict]) -> None:
        self.rows = list(rows)
        self.fetch_calls = 0
        self.multi_calls = 0
        self.default_afters: list[int] = []
        self.anchor_calls = 0
        self.sse_drops = 0
        self.sse_dropped_total = 0

    def aggregates(self) -> list[str]:
        return sorted({row["aggregate_id"] for row in self.rows})

    def exists(self, session_id: str) -> bool:
        return any(row["aggregate_id"] == session_id for row in self.rows)

    def fetch_events(self, *, session_id=None, after_seq=-1, after_event_id=None, limit=200):
        self.fetch_calls += 1
        rows = list(self.rows)
        if session_id is not None:
            rows = [row for row in rows if row["aggregate_id"] == session_id]
        if after_event_id is not None:
            anchor = next((row for row in rows if row["event_id"] == after_event_id), None)
            if anchor is None:
                raise ExecutionError("EUREKA_BAD_REQUEST", "Last-Event-ID 不存在于该聚合",
                                     session_id, {"event_id": after_event_id})
            after_seq = int(anchor["seq"])
        rows = [row for row in rows if int(row["seq"]) > int(after_seq)]
        rows.sort(key=lambda row: (int(row["appended_at_ms"]), row["aggregate_id"], int(row["seq"])))
        return rows[: int(limit)]

    def fetch_events_multi(self, cursors: dict, limit: int = 200, *, default_after: int = -1):
        self.multi_calls += 1
        self.default_afters.append(int(default_after))
        remaining = max(1, int(limit))
        fetched: list[dict] = []
        for sid in self.aggregates():
            after = int(cursors.get(sid, int(default_after)))
            fetched.extend(row for row in self.rows
                           if row["aggregate_id"] == sid and int(row["seq"]) > after)
        fetched.sort(key=lambda row: (int(row["appended_at_ms"]), row["aggregate_id"], int(row["seq"])))
        out = fetched[:remaining]
        advanced: dict[str, int] = {}
        for row in out:
            agg = str(row["aggregate_id"])
            advanced[agg] = max(advanced.get(agg, -1), int(row["seq"]))
        cursors.update(advanced)
        return out

    def resolve_event_cursor(self, event_id: str) -> tuple[str, int]:
        self.anchor_calls += 1
        for row in self.rows:
            if row["event_id"] == event_id:
                return str(row["aggregate_id"]), int(row["seq"])
        raise ExecutionError("EUREKA_BAD_REQUEST", "Last-Event-ID 不存在于任何可发现聚合",
                             details={"event_id": event_id})

    def note_sse_drop(self) -> None:
        self.sse_drops += 1

    def note_rejection(self) -> None:
        return None

    def shutdown(self) -> None:
        return None


# --------------------------------------------------------------------------- 假时钟 / 假 socket（A 段）


class FakeClock:
    def __init__(self, start: float = 1000.0) -> None:
        self.t = float(start)

    def monotonic(self) -> float:
        return self.t

    def sleep(self, seconds: float) -> None:
        self.t += max(0.0, float(seconds))


class FakeConnection:
    """只提供 _serve_sse 用到的 settimeout；记录生效值（观测面）。"""

    def __init__(self) -> None:
        self.timeout: float | None = None
        self.timeouts: list[float] = []

    def settimeout(self, value: float) -> None:
        self.timeout = float(value)
        self.timeouts.append(float(value))


class FakeWfile:
    """模型化 socket 写语义：写阻塞时长 > settimeout ⇒ ``socket.timeout``。

    这里模拟的是 **OS/socket 契约**（不是被测实现内部）：客户慢读导致的 ``sendall``
    阻塞不会自己消失，超过 ``settimeout`` 即抛超时——旧实现固定 5s 时，
    E5R 量级的 5.05s 写阻塞必然掉流。
    """

    def __init__(self, clock: FakeClock, conn: FakeConnection) -> None:
        self.clock = clock
        self.conn = conn
        self.frames: list[bytes] = []
        self.flushes = 0
        self._stall_s = 0.0
        self._stall_armed = False
        self.stall_at: float | None = None
        self.stall_frame_index: int | None = None

    def arm_stall(self, seconds: float) -> None:
        self._stall_s = float(seconds)
        self._stall_armed = True
        self.stall_at = None

    def write(self, data: bytes) -> int:
        if self._stall_armed:
            self._stall_armed = False
            stall = self._stall_s
            self.stall_frame_index = len(self.frames)
            self.stall_at = self.clock.t + stall
            self.clock.t += stall
            if self.conn.timeout is not None and stall > self.conn.timeout:
                raise socket.timeout("fake write stall exceeded settimeout")
        self.frames.append(bytes(data))
        return len(data)

    def flush(self) -> None:
        self.flushes += 1


class QuietService:
    """永不产出数据；第 ``iterations`` 次取事件时置 stopping（确定性终止，不靠 sleep 撞运气）。"""

    def __init__(self, iterations: int) -> None:
        self.iterations = int(iterations)
        self.fetch_calls = 0
        self.sse_drops = 0
        self.app: ExecutionApp | None = None

    def exists(self, session_id: str) -> bool:
        return True

    def fetch_events(self, *, session_id=None, after_seq=-1, after_event_id=None, limit=200):
        self.fetch_calls += 1
        if self.app is not None and self.fetch_calls >= self.iterations:
            self.app.stopping.set()
        return []

    def note_sse_drop(self) -> None:
        self.sse_drops += 1

    def note_rejection(self) -> None:
        return None

    def shutdown(self) -> None:
        return None


def _build_handler(app: ExecutionApp, clock: FakeClock) -> tuple[_Handler, FakeConnection, FakeWfile]:
    conn = FakeConnection()
    wfile = FakeWfile(clock, conn)
    handler = object.__new__(_Handler)
    handler.server = SimpleNamespace(app=app)
    handler.headers = {}
    handler.wfile = wfile
    handler.connection = conn
    handler.close_connection = False
    handler.headers_out: list[tuple] = []
    handler.send_response = lambda code, message=None: handler.headers_out.append(("status", code))
    handler.send_header = lambda key, value: handler.headers_out.append((key, value))
    handler.end_headers = lambda: handler.headers_out.append(("end", None))
    return handler, conn, wfile


def _run_handler_stream(*, heartbeat_ms: int, iterations: int, write_timeout_ms: int = 0,
                        stall_s: float | None = None,
                        timeout_override: float | None = None) -> dict:
    """直接驱动真实 ``_Handler._serve_sse``（假时钟 + 假 socket），返回观测事实。

    ``timeout_override``：**变因对照（消融）** 用——把写超时强制回旧固定值（5.0s），
    看行为是否如预期改变（改回旧值 ⇒ 5.05s 写阻塞掉流）。不修改被测实现。
    """
    cfg = ExecConfig(sse_heartbeat_ms=heartbeat_ms, sse_max_backlog=64,
                     sse_write_timeout_ms=write_timeout_ms)
    service = QuietService(iterations)
    app = ExecutionApp(service=service, config=cfg)
    service.app = app
    clock = FakeClock()
    handler, conn, wfile = _build_handler(app, clock)
    if stall_s:
        wfile.arm_stall(stall_s)
    real_time = http_api.time
    real_timeout_fn = http_api.sse_write_timeout_s
    http_api.time = clock  # 仅本模块符号替换：假时钟不外溢到进程其余部分
    if timeout_override is not None:
        http_api.sse_write_timeout_s = lambda *args, **kwargs: float(timeout_override)
    try:
        handler._serve_sse({})  # 跨聚合无游标；QuietService 无 fetch_events_multi → single-cursor
    finally:
        http_api.sse_write_timeout_s = real_timeout_fn
        http_api.time = real_time
    heartbeats = [index for index, frame in enumerate(wfile.frames) if frame == b": hb\n\n"]
    stall_index = wfile.stall_frame_index if wfile.stall_frame_index is not None else -1
    return {
        "frames": len(wfile.frames),
        "heartbeats": len(heartbeats),
        "heartbeat_indices": heartbeats,
        "framed_after_stall": sum(1 for index in heartbeats if index > stall_index),
        "sse_drops": service.sse_drops,
        "app_sse_dropped_total": app.sse_dropped_total,
        "settimeout_values": list(conn.timeouts),
        "heartbeat_s": sse_heartbeat_s(heartbeat_ms),
        "write_timeout_s": (conn.timeouts[0] if conn.timeouts else None),
        "headers": list(handler.headers_out),
        "stall_s": stall_s,
        "stall_at": wfile.stall_at,
        "stall_frame_index": stall_index,
        "fake_clock_end": clock.t,
        "fetch_calls": service.fetch_calls,
    }


def _stall_index(wfile: FakeWfile) -> int:
    """写阻塞发生时最后一帧的下标（=-1 表示尚未发生）。"""
    return -1 if wfile.stall_frame_index is None else int(wfile.stall_frame_index)


# --------------------------------------------------------------------------- 真服务器（B/C 段）


class Runtime:
    def __init__(self, service, *, heartbeat_ms: int = 200) -> None:
        cfg = ExecConfig(sse_heartbeat_ms=heartbeat_ms, sse_max_backlog=64)
        self.app = ExecutionApp(service=service, config=cfg)
        self.server = make_server(self.app, "127.0.0.1", 0)
        self.host = self.server.server_address[0]
        self.port = int(self.server.server_address[1])
        self.thread = threading.Thread(target=self.server.serve_forever,
                                       kwargs={"poll_interval": 0.02}, daemon=True)
        self.thread.start()

    def close(self) -> None:
        self.app.stop()
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=5)


def _collect(rt: Runtime, query: str, *, headers: dict | None = None, want: int = 10,
             timeout: float = 2.0) -> dict:
    conn = http.client.HTTPConnection(rt.host, rt.port, timeout=min(1.0, timeout))
    frames: list[dict] = []
    out = {"status": None, "seqs": [], "types": [], "headers": {}, "body": None}
    try:
        conn.request("GET", query, headers=headers or {})
        resp = conn.getresponse()
        out["status"] = int(resp.status)
        out["headers"] = {
            "cursor_mode": resp.getheader("X-Eureka-Sse-Cursor-Mode"),
            "heartbeat_ms": resp.getheader("X-Eureka-Sse-Heartbeat-Ms"),
            "write_timeout_ms": resp.getheader("X-Eureka-Sse-Write-Timeout-Ms"),
        }
        if out["status"] != 200:
            raw = resp.read()
            try:
                out["body"] = json.loads(raw.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                out["body"] = raw.decode("utf-8", "replace")[:300]
            return out
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline and len(frames) < want:
            try:
                line = resp.readline()
            except (socket.timeout, TimeoutError):
                break
            if not line:
                break
            text = line.decode("utf-8", "replace").rstrip("\r\n")
            if text.startswith("data: "):
                payload = json.loads(text[len("data: "):])
                frames.append(payload)
        out["seqs"] = [int(frame["seq"]) for frame in frames if "seq" in frame]
        out["types"] = [frame.get("type") for frame in frames]
        out["agg_seqs"] = sorted((str(frame.get("aggregate_id")), int(frame["seq"]))
                                 for frame in frames if "seq" in frame)
        return out
    finally:
        conn.close()


def _wait_idle(rt: Runtime, timeout: float = 1.0) -> None:
    """有界等待：客户端关闭后服务端流必须真正退出（否则 live 游标仍在推进）。"""
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if rt.app.sse_active_streams == 0:
            return
        time.sleep(0.01)
    raise AssertionError(
        f"fixture: sse stream not reaped within {timeout}s "
        f"(active={rt.app.sse_active_streams})")


class _Flat:
    """单 Runtime 承载多组「单发」查询（少开监听端口，避免测试自身加剧端口抖动）。"""

    def __init__(self, rows: list[dict], *, heartbeat_ms: int = 200) -> None:
        self.service = MultiStubService(rows)
        self.rt = Runtime(self.service, heartbeat_ms=heartbeat_ms)

    def get(self, query: str, *, headers: dict | None = None, want: int = 10,
            timeout: float = 0.6) -> dict:
        result = _collect(self.rt, query, headers=headers, want=want, timeout=timeout)
        result["multi_calls"] = self.service.multi_calls
        result["default_afters"] = list(self.service.default_afters)
        result["anchor_calls"] = self.service.anchor_calls
        _wait_idle(self.rt)
        return result

    def close(self) -> None:
        self.rt.close()


class _LivePair:
    """同一 Runtime 上两次连接：用于 tail / 无重复 判据（live 游标必须跨连接保留）。"""

    def __init__(self, rows: list[dict], *, heartbeat_ms: int = 200) -> None:
        self.service = MultiStubService(rows)
        self.rt = Runtime(self.service, heartbeat_ms=heartbeat_ms)

    def connect(self, query: str = "/api/event", *, headers: dict | None = None,
                want: int = 10, timeout: float = 1.0) -> dict:
        result = _collect(self.rt, query, headers=headers, want=want, timeout=timeout)
        result["multi_calls"] = self.service.multi_calls
        result["default_afters"] = list(self.service.default_afters)
        result["anchor_calls"] = self.service.anchor_calls
        self.wait_idle()
        return result

    def wait_idle(self, timeout: float = 1.0) -> None:
        _wait_idle(self.rt, timeout)

    def reset_live_cursors(self) -> None:
        """消融：清空跨聚合 live 游标（回到旧实现「无游标记忆」语义）。"""
        self.rt.app.sse_live_cursors_reset()

    def close(self) -> None:
        self.rt.close()


# --------------------------------------------------------------------------- facts


def _build_facts() -> dict:
    heartbeat_facts = _run_handler_stream(heartbeat_ms=1000, iterations=260)
    stall_facts = _run_handler_stream(heartbeat_ms=1000, iterations=260,
                                      stall_s=OBSERVED_STALL_S)
    # 变因对照（消融）：同一注入下把写超时强制回旧固定 5.0s → 应掉流（证明修复承重）。
    legacy_stall = _run_handler_stream(heartbeat_ms=1000, iterations=260,
                                       stall_s=OBSERVED_STALL_S,
                                       timeout_override=LEGACY_FIXED_TIMEOUT_S)

    base_rows = [_event(SID_A, 0), _event(SID_A, 1), _event(SID_A, 2),
                 _event(SID_B, 0), _event(SID_B, 1)]
    new_rows = [_event(SID_A, 3), _event(SID_B, 2)]

    pair = _LivePair(base_rows)
    try:
        first = pair.connect(want=5, timeout=0.6)
        pair.service.rows.extend(new_rows)  # 首连之后产生的新行
        second = pair.connect(want=5, timeout=0.6)
        third = pair.connect(want=5, timeout=0.6)
    finally:
        pair.close()

    # 变因对照（消融）：清空 live 游标（= 旧「无游标记忆」）→ 第二次连接应全量回放。
    ablation_pair = _LivePair(base_rows)
    try:
        ablation_first = ablation_pair.connect(want=5, timeout=0.6)
        ablation_pair.service.rows.extend(new_rows)
        ablation_pair.reset_live_cursors()
        ablation_second = ablation_pair.connect(want=5, timeout=0.6)
    finally:
        ablation_pair.close()

    # 单发查询共用 1 个 Runtime（每案 Runtimes 会加剧 Windows 临时端口抖动）。
    flat = _Flat(base_rows)
    try:
        after_seq = flat.get("/api/event?after_seq=1", want=2)
        last_id = flat.get("/api/event",
                           headers={"Last-Event-ID": _event(SID_A, 1)["event_id"]}, want=3)
        compat = flat.get("/event", want=2)
        session_exclusive = flat.get(f"/api/event?session_id={SID_A}&after_seq=2", want=1,
                                     timeout=0.5)
        session_live = flat.get(f"/api/event?session_id={SID_A}", want=3)
        unknown_anchor = flat.get("/api/event",
                                  headers={"Last-Event-ID": "evt_does_not_exist"}, want=1,
                                  timeout=0.5)
    finally:
        flat.close()

    compat_pair = _LivePair(base_rows)
    try:
        compat_first = compat_pair.connect("/event", want=2, timeout=0.6)
        compat_pair.service.rows.extend(new_rows)
        compat_second = compat_pair.connect("/event", want=2, timeout=0.6)
    finally:
        compat_pair.close()

    return {
        "A": {
            "heartbeat": heartbeat_facts,
            "stall": stall_facts,
            "stall_legacy": legacy_stall,
            "config_default": {
                "heartbeat_ms": 15000,
                "heartbeat_s": sse_heartbeat_s(15000),
                "write_timeout_s": sse_write_timeout_s(15000),
            },
        },
        "B": {
            "first": first, "second": second, "third": third,
            "after_seq": after_seq, "last_event_id": last_id,
            "unknown_anchor": unknown_anchor,
            "ablation_first": ablation_first, "ablation_second": ablation_second,
        },
        "C": {"session_exclusive": session_exclusive, "session_live": session_live},
        "D": {"compat": compat, "compat_first": compat_first, "compat_second": compat_second},
        "meta": {
            "observed_stall_s": OBSERVED_STALL_S,
            "legacy_fixed_timeout_s": LEGACY_FIXED_TIMEOUT_S,
            "base_agg_seqs": [[row["aggregate_id"], int(row["seq"])] for row in base_rows],
            "new_agg_seqs": [[row["aggregate_id"], int(row["seq"])] for row in new_rows],
        },
    }


def _seqs_of(result: dict) -> list[int]:
    return [int(value) for value in result["seqs"]]


def _agg_pairs(result: dict) -> list[tuple]:
    return [(agg, int(seq)) for agg, seq in result.get("agg_seqs", [])]


# --------------------------------------------------------------------------- RED（反事实断言：必须 AssertionError）


def _red_default_timeout_le_heartbeat(facts: dict) -> None:
    # 反事实：出厂默认对（heartbeat 15000ms）若写超时 <= 心跳，则长连必然被误判断连
    cfg = facts["A"]["config_default"]
    assert cfg["write_timeout_s"] <= cfg["heartbeat_s"]


def _red_write_timeout_le_heartbeat(facts: dict) -> None:
    a = facts["A"]["heartbeat"]
    assert a["write_timeout_s"] is not None and a["write_timeout_s"] <= a["heartbeat_s"]


def _red_write_timeout_le_legacy(facts: dict) -> None:
    # 旧固定 5s：若写超时仍 <= 5.05s，则 E5R 量级写阻塞仍会掉流
    a = facts["A"]["heartbeat"]
    assert a["write_timeout_s"] is not None and a["write_timeout_s"] <= OBSERVED_STALL_S


def _red_stall_drops_stream(facts: dict) -> None:
    # 反事实：5.05s 写阻塞应掉流（旧实现成立；新实现应保持连接）
    assert facts["A"]["stall"]["sse_drops"] >= 1


def _red_no_heartbeat(facts: dict) -> None:
    assert facts["A"]["heartbeat"]["heartbeats"] == 0


def _red_second_connection_replays_all(facts: dict) -> None:
    # 反事实：无游标重连每次从 -1 全量回放 → 第二连接应收到首连全部 5 行（旧实现成立）
    assert len(facts["B"]["second"]["seqs"]) == 5


def _red_second_connection_duplicates(facts: dict) -> None:
    first = set(_agg_pairs(facts["B"]["first"]))
    second = set(_agg_pairs(facts["B"]["second"]))
    assert bool(first & second)


def _red_after_seq_ignored(facts: dict) -> None:
    # 反事实：跨聚合 after_seq 被静默忽略 → 仍收到 seq<=1
    assert any(seq <= 1 for seq in _seqs_of(facts["B"]["after_seq"]))


def _red_last_event_id_repeats_anchor(facts: dict) -> None:
    pairs = _agg_pairs(facts["B"]["last_event_id"])
    assert (SID_A, 1) in pairs


def _red_third_connection_replays_tail(facts: dict) -> None:
    assert len(facts["B"]["third"]["seqs"]) > 0


# --------------------------------------------------------------------------- GREEN


def _green_timeout_above_heartbeat(facts: dict) -> None:
    cfg = facts["A"]["config_default"]
    # 出厂默认（heartbeat 15000ms）也必须满足不变式
    assert cfg["write_timeout_s"] > cfg["heartbeat_s"] + 4.0
    a = facts["A"]["heartbeat"]
    assert a["write_timeout_s"] is not None
    assert a["write_timeout_s"] > a["heartbeat_s"]
    assert a["write_timeout_s"] >= a["heartbeat_s"] + 4.0  # margin（配置余量）
    assert a["write_timeout_s"] >= OBSERVED_STALL_S * 2
    assert a["settimeout_values"] == [a["write_timeout_s"]]


def _green_heartbeat_emitted(facts: dict) -> None:
    a = facts["A"]["heartbeat"]
    # 假时钟 260 拍 × 0.05s = 13s，心跳 1s → 至少 10 次；无数据等待不掉流。
    assert a["heartbeats"] >= 3, a["heartbeats"]
    assert a["sse_drops"] == 0
    assert a["app_sse_dropped_total"] == 0


def _green_stall_survives(facts: dict) -> None:
    a = facts["A"]["stall"]
    assert a["stall_s"] == OBSERVED_STALL_S
    assert a["stall_at"] is not None
    assert a["sse_drops"] == 0
    assert a["framed_after_stall"] >= 3, a
    # 观测动作确实发生：写阻塞之后仍有心跳写出
    assert a["fake_clock_end"] >= a["stall_at"] + 1.0


def _green_ablation_legacy_timeout_drops(facts: dict) -> None:
    """变因对照：把写超时改回旧固定 5.0s ⇒ 同一 5.05s 写阻塞必须掉流（修复承重）。"""
    legacy = facts["A"]["stall_legacy"]
    assert legacy["settimeout_values"] == [LEGACY_FIXED_TIMEOUT_S], legacy["settimeout_values"]
    assert legacy["sse_drops"] >= 1, legacy


def _green_ablation_no_cursor_replays(facts: dict) -> None:
    """变因对照：清空 live 游标（= 旧「无游标记忆」）⇒ 第二连接全量回放（修复承重）。"""
    ablation = facts["B"]
    assert _agg_pairs(ablation["ablation_second"]) == _agg_pairs(ablation["ablation_first"])
    assert len(ablation["ablation_second"]["seqs"]) == len(ablation["ablation_first"]["seqs"])


def _green_headers_expose_config(facts: dict) -> None:
    headers = dict(facts["A"]["heartbeat"]["headers"])
    assert headers.get("X-Eureka-Sse-Heartbeat-Ms") == "1000", headers
    assert int(headers.get("X-Eureka-Sse-Write-Timeout-Ms")) >= 30000
    assert headers.get("X-Eureka-Sse-Cursor-Mode") == "single-cursor"


def _green_first_connection_full(facts: dict) -> None:
    first = facts["B"]["first"]
    assert first["status"] == 200
    assert first["headers"]["cursor_mode"] == "full", first["headers"]
    assert _agg_pairs(first) == [(SID_A, 0), (SID_A, 1), (SID_A, 2),
                                 (SID_B, 0), (SID_B, 1)]


def _green_second_connection_tail(facts: dict) -> None:
    second = facts["B"]["second"]
    assert second["status"] == 200
    assert second["headers"]["cursor_mode"] == "tail", second["headers"]
    assert _agg_pairs(second) == [(SID_A, 3), (SID_B, 2)]


def _green_no_duplicates(facts: dict) -> None:
    first = set(_agg_pairs(facts["B"]["first"]))
    second = set(_agg_pairs(facts["B"]["second"]))
    assert not (first & second), (first, second)
    # 第三次连接 = 已无新行 → 0 帧（不重复发送）
    assert facts["B"]["third"]["seqs"] == [], facts["B"]["third"]


def _green_after_seq_floor(facts: dict) -> None:
    result = facts["B"]["after_seq"]
    assert result["status"] == 200
    assert result["headers"]["cursor_mode"] == "after-seq"
    assert all(seq > 1 for seq in _seqs_of(result)), result
    assert _agg_pairs(result) == [(SID_A, 2)], result
    assert 1 in result["default_afters"]


def _green_last_event_id_resumes(facts: dict) -> None:
    result = facts["B"]["last_event_id"]
    assert result["status"] == 200
    assert result["headers"]["cursor_mode"] == "last-event-id"
    pairs = _agg_pairs(result)
    assert (SID_A, 1) not in pairs
    assert (SID_A, 2) in pairs
    assert (SID_B, 0) in pairs and (SID_B, 1) in pairs


def _green_unknown_anchor_is_400(facts: dict) -> None:
    result = facts["B"]["unknown_anchor"]
    assert result["status"] == 400, result
    assert (result["body"] or {}).get("code") == "EUREKA_BAD_REQUEST"


def _green_session_cursor_exclusive(facts: dict) -> None:
    result = facts["C"]["session_exclusive"]
    assert result["status"] == 200
    assert result["headers"]["cursor_mode"] == "session"
    assert _agg_pairs(result) == [], result  # after_seq=2 之后无新行（A 只有 0..2）


def _green_session_live_full(facts: dict) -> None:
    result = facts["C"]["session_live"]
    assert result["status"] == 200
    assert _agg_pairs(result) == [(SID_A, 0), (SID_A, 1), (SID_A, 2)]


def _green_compat_event_unchanged(facts: dict) -> None:
    result = facts["D"]["compat"]
    assert result["status"] == 200, result
    assert result["types"][0] == "server.connected", result["types"]
    assert result["headers"]["cursor_mode"] == "compat-full", result["headers"]
    # compat `/event` 语义不变：envelope 无 seq（opencode 形状），第二次连接仍全量回放。
    first = facts["D"]["compat_first"]
    second = facts["D"]["compat_second"]
    assert first["headers"]["cursor_mode"] == "compat-full"
    assert first["types"][:2] == ["server.connected", "message.user"], first["types"]
    assert second["status"] == 200
    assert second["headers"]["cursor_mode"] == "compat-full"
    assert second["types"][:2] == first["types"][:2], second["types"]


RED = {
    "default_timeout_le_heartbeat": _red_default_timeout_le_heartbeat,
    "write_timeout_le_heartbeat": _red_write_timeout_le_heartbeat,
    "write_timeout_le_legacy_five_s": _red_write_timeout_le_legacy,
    "stall_drops_stream": _red_stall_drops_stream,
    "no_heartbeat": _red_no_heartbeat,
    "second_connection_replays_all": _red_second_connection_replays_all,
    "second_connection_duplicates": _red_second_connection_duplicates,
    "after_seq_ignored": _red_after_seq_ignored,
    "last_event_id_repeats_anchor": _red_last_event_id_repeats_anchor,
    "third_connection_replays_tail": _red_third_connection_replays_tail,
}

GREEN = {
    "timeout_above_heartbeat": _green_timeout_above_heartbeat,
    "heartbeat_emitted": _green_heartbeat_emitted,
    "stall_survives": _green_stall_survives,
    "ablation_legacy_timeout_drops": _green_ablation_legacy_timeout_drops,
    "ablation_no_cursor_replays": _green_ablation_no_cursor_replays,
    "headers_expose_config": _green_headers_expose_config,
    "first_connection_full": _green_first_connection_full,
    "second_connection_tail": _green_second_connection_tail,
    "no_duplicates": _green_no_duplicates,
    "after_seq_floor": _green_after_seq_floor,
    "last_event_id_resumes": _green_last_event_id_resumes,
    "unknown_anchor_is_400": _green_unknown_anchor_is_400,
    "session_cursor_exclusive": _green_session_cursor_exclusive,
    "session_live_full": _green_session_live_full,
    "compat_event_unchanged": _green_compat_event_unchanged,
}


# --------------------------------------------------------------------------- evidence


def _write_evidence(out: Path, facts: dict, rows: list[dict], red_hits: int,
                    green_pass: int, wall_s: float) -> None:
    a_hb = facts["A"]["heartbeat"]
    a_stall = facts["A"]["stall"]
    self_check = {
        "heartbeat_frames_observed": a_hb["heartbeats"],
        "heartbeat_observation_occurred": a_hb["heartbeats"] > 0,
        "cursor_header_observed": facts["B"]["first"]["headers"].get("cursor_mode") == "full"
                                  and facts["B"]["second"]["headers"].get("cursor_mode") == "tail",
        "cursor_parse_occurred": (facts["B"]["after_seq"]["default_afters"] != []
                                  or facts["B"]["last_event_id"]["anchor_calls"] > 0),
        "stall_observed": a_stall["stall_at"] is not None,
        "writes_after_stall": a_stall["framed_after_stall"],
        "ablation_legacy_timeout_drops": facts["A"]["stall_legacy"]["sse_drops"] >= 1,
        "ablation_no_cursor_replays": (
            _agg_pairs(facts["B"]["ablation_second"]) == _agg_pairs(facts["B"]["ablation_first"])),
        "multi_fetch_calls": facts["B"]["first"].get("multi_calls", 0),
    }
    code_wall = {
        "hard_deadline_s": HARD_DEADLINE_S,
        "backend": "threading.Timer + os._exit",
        "armed": _WATCHDOG_STATE["armed"],
        "daemon": _WATCHDOG_STATE["daemon"],
        "interval_s": _WATCHDOG_STATE["interval_s"],
        "triggered": _WATCHDOG_STATE["triggered"],
    }
    assertions = {
        "schema_version": "1.0.0",
        "case": "R15 W1-E9 SSE long-connection / heartbeat / cursor",
        "instrument_self_check": self_check,
        "code_wall": code_wall,
        "facts": {
            "A_heartbeat": {key: a_hb[key] for key in
                            ("heartbeats", "sse_drops", "settimeout_values",
                             "heartbeat_s", "write_timeout_s", "fetch_calls")},
            "A_stall": {key: a_stall[key] for key in
                        ("stall_s", "stall_at", "sse_drops", "framed_after_stall",
                         "fake_clock_end")},
            "A_stall_legacy_ablation": {
                "settimeout_values": facts["A"]["stall_legacy"]["settimeout_values"],
                "sse_drops": facts["A"]["stall_legacy"]["sse_drops"]},
            "B_ablation_no_cursor": {
                "first_agg_seqs": _agg_pairs(facts["B"]["ablation_first"]),
                "second_agg_seqs": _agg_pairs(facts["B"]["ablation_second"])},
            "B_first": {"mode": facts["B"]["first"]["headers"]["cursor_mode"],
                        "agg_seqs": _agg_pairs(facts["B"]["first"])},
            "B_second": {"mode": facts["B"]["second"]["headers"]["cursor_mode"],
                         "agg_seqs": _agg_pairs(facts["B"]["second"])},
            "B_third": {"frames": len(facts["B"]["third"]["seqs"])},
            "B_after_seq": {"mode": facts["B"]["after_seq"]["headers"]["cursor_mode"],
                            "agg_seqs": _agg_pairs(facts["B"]["after_seq"]),
                            "default_afters": facts["B"]["after_seq"]["default_afters"][:3]},
            "B_last_event_id": {"mode": facts["B"]["last_event_id"]["headers"]["cursor_mode"],
                                "agg_seqs": _agg_pairs(facts["B"]["last_event_id"]),
                                "anchor_calls": facts["B"]["last_event_id"]["anchor_calls"]},
            "B_unknown_anchor": {"status": facts["B"]["unknown_anchor"]["status"]},
            "D_compat": {"status": facts["D"]["compat"]["status"],
                         "types": facts["D"]["compat"]["types"][:2],
                         "mode": facts["D"]["compat"]["headers"]["cursor_mode"],
                         "second_mode": facts["D"]["compat_second"]["headers"]["cursor_mode"],
                         "second_types": facts["D"]["compat_second"]["types"][:2]},
            "meta": facts["meta"],
        },
        "assertions": rows,
        "counts": {"red_hit": red_hits, "red_total": len(RED),
                   "green_pass": green_pass, "green_total": len(GREEN)},
        "wall_actual_s": round(wall_s, 3),
    }
    (out / "assertions.json").write_text(
        json.dumps(assertions, ensure_ascii=False, indent=2), encoding="utf-8")
    red_green = {
        "red": {"expected": "AssertionError on all", "hit": red_hits, "total": len(RED),
                "passed": red_hits == len(RED)},
        "green": {"expected": "pass on all", "passed_count": green_pass, "total": len(GREEN),
                  "passed": green_pass == len(GREEN)},
        "non_tautological": red_hits == len(RED) and green_pass == len(GREEN),
        "verdict": "PASS" if (red_hits == len(RED) and green_pass == len(GREEN)) else "FAIL",
    }
    (out / "red_green.json").write_text(
        json.dumps(red_green, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "result.json").write_text(
        json.dumps({"schema_version": "1.0.0", "verdict": red_green["verdict"],
                    "red": f"{red_hits}/{len(RED)}", "green": f"{green_pass}/{len(GREEN)}",
                    "wall_actual_s": round(wall_s, 3)}, ensure_ascii=False, indent=2),
        encoding="utf-8")


def run(out: Path | None = None) -> int:
    if out is None:
        ap = argparse.ArgumentParser()
        ap.add_argument("--out", required=True)
        out = Path(ap.parse_args().out)
    out.mkdir(parents=True, exist_ok=True)
    start = time.monotonic()
    watchdog = _arm_watchdog()
    try:
        heartbeat("start")
        facts = _build_facts()
        heartbeat("collected")
        rows: list[dict] = []
        red_hits = 0
        for name, fn in RED.items():
            try:
                fn(facts)
            except AssertionError as exc:
                rows.append({"id": f"R-{name}", "phase": "RED", "expected": "AssertionError",
                             "actual": "AssertionError", "passed": True, "note": str(exc)})
                red_hits += 1
            except BaseException as exc:  # noqa: BLE001
                rows.append({"id": f"R-{name}", "phase": "RED", "passed": False,
                             "note": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-700:]}"})
            else:
                rows.append({"id": f"R-{name}", "phase": "RED", "passed": False,
                             "note": "no exception (恒真判据)"})
        green_pass = 0
        for name, fn in GREEN.items():
            try:
                fn(facts)
            except BaseException as exc:  # noqa: BLE001
                rows.append({"id": f"G-{name}", "phase": "GREEN", "passed": False,
                             "note": f"{type(exc).__name__}: {exc}\n{traceback.format_exc()[-700:]}"})
            else:
                rows.append({"id": f"G-{name}", "phase": "GREEN", "passed": True})
                green_pass += 1
        wall = time.monotonic() - start
        _write_evidence(out, facts, rows, red_hits, green_pass, wall)
        heartbeat("done", {"red": red_hits, "green": green_pass})
        ok = red_hits == len(RED) and green_pass == len(GREEN)
        print(json.dumps({"case": "R15-W1-E9", "red": f"{red_hits}/{len(RED)}",
                          "green": f"{green_pass}/{len(GREEN)}",
                          "wall_s": round(wall, 3)}, ensure_ascii=False))
        return 0 if ok else 1
    finally:
        watchdog.cancel()


def test_r15_e9_sse_longconn(tmp_path):
    assert run(out=Path(tmp_path)) == 0


def main() -> int:
    return run()


if __name__ == "__main__":
    raise SystemExit(main())

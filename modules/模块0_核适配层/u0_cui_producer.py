# -*- coding: utf-8 -*-
"""CUI checkpoint 生产端入口：消费桥 ``GET /api/event`` → 发布真实 checkpoint。

运行
----
    python -m 模块0_核适配层.u0_cui_producer \\
        --bridge-url http://127.0.0.1:<port> \\
        --workspace <工作区> --data-dir <CUI 数据目录>

只使用 stdlib（``http.client`` / ``urllib.parse``），不新增依赖、不启动共享端口、
不写 ``start_dev.py``。无可见窗由调用方负责（本入口不 spawn 子进程）。

停止条件（代码级，非外部 shell）
------------------------------
- ``--max-events N``：消费 N 条 SSE 帧后正常结束；
- ``--idle-timeout S``：连续 S 秒无帧（socket timeout）→ 视为事件源静默/断连；
- ``--timeout S``：整轮硬墙（``time.monotonic``），到点即停；
- 上游 EOF → 正常结束。

断连 / 超时 / EOF 时调用 ``producer.mark_disconnected``：**pending 窗口以 partial
发布**（不冒充 complete）。退出码：0 = 正常；2 = 参数错误；3 = 连接/上游错误。
"""

from __future__ import annotations

import argparse
import json
import os
import queue
import socket
import sys
import threading
import time
from typing import Any, Optional
from urllib.parse import quote, urlsplit

_MODULES_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if _MODULES_DIR not in sys.path:
    sys.path.insert(0, _MODULES_DIR)

from 模块14_崔判官系统.cui.producer import (  # noqa: E402
    CheckpointProducer,
    normalize_event,
)

EVENT_SHAPE_NOTE = (
    "SSE frames are the bridge's raw kernel passthrough ({id,type,data,durable} / "
    "compat {id,type,data} / legacy {type,properties}); the same entry also accepts "
    "prokaryon vocabulary (tool.call / tool.result / session.terminal) and normalizes "
    "it in cui/producer.normalize_event. Terminal backfill uses the bridge session "
    "replay face (GET /api/event?session_id&after_seq) when the live stream misses a "
    "terminal — no bridge/kernel change. Not hand-seeded checkpoints."
)


def _session_url(base_url: str, session_id: str, after_seq: int) -> str:
    joiner = "&" if "?" in base_url else "?"
    return (
        base_url
        + joiner
        + "session_id="
        + quote(str(session_id), safe="")
        + "&after_seq="
        + str(int(after_seq))
    )


class _SseClient:
    def __init__(self, url: str, *, timeout_s: float) -> None:
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https"):
            raise ValueError("unsupported scheme: %s" % parts.scheme)
        self.host = parts.hostname or "127.0.0.1"
        self.port = int(parts.port or (443 if parts.scheme == "https" else 80))
        self.scheme = parts.scheme
        self.path = parts.path or "/"
        if parts.query:
            self.path += "?" + parts.query
        self.timeout_s = max(0.1, float(timeout_s))
        self._conn: Any = None
        self._response: Any = None

    def open(self) -> int:
        if self.scheme == "https":
            import http.client as http_client

            self._conn = http_client.HTTPSConnection(self.host, self.port, timeout=self.timeout_s)
        else:
            import http.client as http_client

            self._conn = http_client.HTTPConnection(self.host, self.port, timeout=self.timeout_s)
        self._conn.request(
            "GET",
            self.path,
            headers={"Accept": "text/event-stream", "Cache-Control": "no-cache"},
        )
        self._response = self._conn.getresponse()
        return int(self._response.status)

    def set_timeout(self, timeout_s: float) -> None:
        # R2: 生产响应常是 `Connection: close`（until-close 体），http.client 在
        # getresponse() 后把 ``self._conn.sock`` 置 None —— 旧实现改的是 None，成为
        # no-op。这里改为定位真正的流套接字（``response.fp.raw._sock``）。
        sock = self._stream_socket()
        if sock is None:
            return
        try:
            sock.settimeout(max(0.1, float(timeout_s)))
        except (OSError, ValueError):
            pass

    def _stream_socket(self) -> Any:
        """返回承载 SSE 体的真实 socket（conn.sock 可能为 None）。"""
        sock = getattr(self._conn, "sock", None)
        if sock is not None:
            return sock
        fp = getattr(self._response, "fp", None)
        raw = getattr(fp, "raw", None)
        return getattr(raw, "_sock", None)

    def wait_readable(self, timeout_s: float) -> bool:
        """等待流套接字可读（``select``）；超时/关闭返回 False。

        仅用于推进/空闲计时，不读缓冲；避免 ``http.client`` 读器因超时被毒化。
        """
        sock = self._stream_socket()
        if sock is None:
            return False
        try:
            import select

            ready, _, _ = select.select([sock], [], [], max(0.0, float(timeout_s)))
            return bool(ready)
        except (OSError, ValueError):
            return False

    def readline(self) -> Optional[str]:
        """读一行；EOF 返回 ``None``，socket 超时向上抛（调用方据此轮询/判静默）。

        不用生成器：生成器内抛超时会终结迭代器，后续无法继续读同一连接。
        """

        raw = self._response.readline()
        if not raw:
            return None
        return raw.decode("utf-8", "replace").rstrip("\r\n")

    def close(self) -> None:
        try:
            if self._response is not None:
                self._response.close()
        except Exception:  # noqa: BLE001
            pass
        try:
            if self._conn is not None:
                self._conn.close()
        except Exception:  # noqa: BLE001
            pass


def _maybe_strip_post_exec_write(producer: CheckpointProducer, raw: dict) -> None:
    """f38-b (gated, arm-only): prokaryon writes are appended AFTER execution, so
    the redundant ``arguments.content`` in ``tool.call`` only feeds the producer's
    declared-vs-disk mismatch check (`after_mismatch:write`). Dropping it lets the
    real producer reconstruct before/after from baseline/disk cleanly. The after
    image is still taken from the REAL disk (nothing fabricated). Strictly gated to
    strategy-active S2/S3 so the S0 (default-off) path is byte-for-byte unchanged.
    """

    try:
        if not (getattr(producer, "_strategy_active", False)
                and getattr(producer, "_arm", "S0") in ("S2", "S3", "F1", "F1-v1", "F1-v2")):
            return
        if str(raw.get("type") or "") != "tool.call":
            return
        data = raw.get("data")
        if not isinstance(data, dict) or str(data.get("name") or "") != "write":
            return
        arguments = data.get("arguments")
        if isinstance(arguments, str) and arguments.strip():
            try:
                parsed = json.loads(arguments)
            except ValueError:
                return
            if isinstance(parsed, dict) and "content" in parsed:
                parsed["content"] = None
                data["arguments"] = json.dumps(parsed, ensure_ascii=False)
        elif isinstance(arguments, dict) and "content" in arguments:
            arguments["content"] = None
    except Exception:  # noqa: BLE001 —— 绝不因剥离失败影响采集
        return


# W99 · live observability (ops): alert events + periodic status.
# Rationale: the product producer is long-running and is normally reaped by the
# stack's own PID tree, so the exit report (``--report``) may never be written.
# The critical F1 alerts (f1_stale_q / f1_load_failed / f1_b4_failclosed) would
# then stay only in memory.  These two sinks make them observable live without
# touching checkpoint semantics.
F1_EVENTS_FILE = "f1_events.jsonl"
F1_STATUS_FILE = "f1_status.json"

# S8：父守护死亡时清理当前 producer 的 B4 learner。watchdog 在 producer 创建前启动，
# 故 cleanup 读**当前**持有者（不捕获初始空值）。
_CURRENT_PRODUCER: Any = None


def _set_current_producer(producer: Any) -> None:
    global _CURRENT_PRODUCER
    _CURRENT_PRODUCER = producer


def _cleanup_current_producer() -> None:
    producer = _CURRENT_PRODUCER
    if producer is None:
        return
    close_learner = getattr(producer, "close_learner", None)
    if callable(close_learner):
        try:
            close_learner(timeout=2.0)
        except Exception:  # noqa: BLE001 —— 清理失败不得阻止退出
            pass
# W100: fields owned by the start_dev producer watchdog.  ``_write_status`` must
# preserve them (both sides write the same atomic file).
_WATCHDOG_STATUS_KEYS = (
    "restart_count",
    "last_exit_reason",
    "next_restart_in_s",
    "exhausted",
    "watchdog",
)
_ALERT_PREFIXES = ("f1_", "verify_", "baseline_", "budget_", "malformed", "attestation_")
_STATUS_INTERVAL_S = 10.0


def _append_alert(path: str, entry: dict) -> None:
    """Append one *alert-class* record to the live events ledger (best effort)."""

    kind = str(entry.get("kind") or "")
    if not kind.startswith(_ALERT_PREFIXES):
        return
    try:
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
    except OSError:
        pass


def _bounded_connect_timeout(value: float) -> float:
    """W100: clamp the SSE connect/response-header timeout into [1, 30] seconds.

    A bridge that is down or half-dead must fail fast; otherwise the producer
    would block on ``open()`` for ``--idle-timeout`` (product default 86400s).
    """

    try:
        raw = float(value)
    except (TypeError, ValueError):
        return 10.0
    return max(1.0, min(30.0, raw))


def _write_status(path: str, producer: CheckpointProducer) -> None:
    """Atomically dump a small live-status payload (best effort, never raises).

    W100: the start_dev watchdog also writes into this same file
    (``restart_count`` / ``last_exit_reason`` / ``next_restart_in_s`` /
    ``exhausted`` / ``watchdog``).  Those keys are owned by the watchdog, so the
    producer must carry them over instead of clobbering them.
    """

    try:
        payload = producer.status_payload()
        try:
            with open(path, "r", encoding="utf-8") as handle:
                existing = json.load(handle)
            if isinstance(existing, dict):
                for key in _WATCHDOG_STATUS_KEYS:
                    if key in existing:
                        payload[key] = existing[key]
        except (OSError, ValueError):
            pass
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, ensure_ascii=False, indent=2, default=str)
        os.replace(tmp, path)
    except (OSError, AttributeError, TypeError):
        pass


def _consume(producer: CheckpointProducer, client: _SseClient, args: argparse.Namespace) -> dict:
    counters = {
        "frames": 0, "events": 0, "data_lines": 0, "fed": 0, "filtered": 0,
        "malformed": 0, "duplicate_skipped": 0, "drain_calls": 0,
        "drain_frames": 0, "drain_errors": 0,
    }
    by_type: dict[str, int] = {}
    exit_reason = "max_events"
    started = time.monotonic()
    deadline = started + float(args.timeout)
    idle_limit = max(0.5, float(args.idle_timeout))
    step_limit = max(0.1, float(args.step_timeout))
    poll_interval = max(0.0, float(getattr(args, "terminal_poll", 0.0) or 0.0))
    backfill_window = max(0.3, float(getattr(args, "backfill_window", 3.0) or 3.0))
    backfill_quiet = max(0.2, min(float(getattr(args, "backfill_quiet", 0.8) or 0.8),
                                  backfill_window))
    base_url = getattr(args, "_event_url", "")
    last_frame = started
    # W99: periodic live status (never blocks the consume loop on failure).
    status_path = os.path.join(producer.data_dir, F1_STATUS_FILE)
    last_status = started
    data_buffer: list[str] = []
    cursors: dict[str, int] = {}
    terminal_seq: dict[str, int] = {}
    dirty: set[str] = set()
    session_mode = bool(args.session_id) and getattr(args, "after_seq", None) is not None
    if session_mode:
        cursors[str(args.session_id)] = int(args.after_seq)
        dirty.add(str(args.session_id))
    # gated：session 定向 + 终态轮询时，只吃**带 seq 的连续帧**（drain 重放面）。
    # live 全局流会回放历史且部分帧无 seq；直接喂会污染 before/after 与 seq 连续性。
    gated = session_mode and poll_interval > 0

    def _feed_frame(payload: str, source: str) -> None:
        nonlocal dirty
        counters["data_lines"] += 1
        try:
            raw = json.loads(payload)
        except ValueError:
            counters["malformed"] += 1
            producer._note("malformed_frame", {"head": payload[:160]})
            return
        if not isinstance(raw, dict):
            counters["malformed"] += 1
            return
        event = normalize_event(raw)
        sid = event.get("session_id")
        if args.session_id and sid not in (None, args.session_id):
            counters["filtered"] += 1
            return
        seq = event.get("durable_seq")
        if sid:
            dirty.add(str(sid))
        if gated:
            if not isinstance(seq, int):
                counters["seqless_ignored"] = counters.get("seqless_ignored", 0) + 1
                return
            cursor = cursors.get(str(sid)) if sid else None
            if cursor is not None:
                if int(seq) <= int(cursor):
                    counters["duplicate_skipped"] += 1
                    return
                if int(seq) > int(cursor) + 1:
                    # 缺洞：不喂，交给下一次 replay drain 从 cursor 连续补齐。
                    counters["gap_deferred"] = counters.get("gap_deferred", 0) + 1
                    return
                cursors[str(sid)] = int(seq)
        elif sid and isinstance(seq, int):
            cursor = cursors.get(sid)
            if cursor is not None and int(seq) <= int(cursor):
                counters["duplicate_skipped"] += 1
                return
            cursors[sid] = int(seq)
        counters["fed"] += 1
        if source == "backfill":
            counters["drain_frames"] += 1
        event_type = str(raw.get("type") or "")
        by_type[event_type] = by_type.get(event_type, 0) + 1
        _maybe_strip_post_exec_write(producer, raw)
        producer.feed(raw)
        cap = getattr(producer, "_capture_handle", None)
        if cap is not None:
            try:
                cap.write(json.dumps(raw, ensure_ascii=False) + "\n")
                cap.flush()
            except Exception:  # noqa: BLE001 — capture must never break collection
                pass
        if event.get("kind") == "idle" and sid:
            terminal_seq[str(sid)] = (
                int(seq) if isinstance(seq, int) else cursors.get(str(sid), -1)
            )

    def _drain(session_id: str, after_seq: int, *, window_s: float) -> dict:
        if not base_url:
            return {"status": -1, "frames": 0, "error": "no_event_url"}
        # 连接/等响应头用较宽超时（桥需先做核 replay 校验才回 200）；读帧时再收窄。
        client = _SseClient(_session_url(base_url, session_id, after_seq),
                            timeout_s=max(3.0, backfill_window))
        counters["drain_calls"] += 1
        frames = 0
        buf: list[str] = []
        try:
            status = client.open()
            if status != 200:
                if status in (503, 504):
                    # 桥 replay 面在「无新帧且未确认 drain」/ 上游瞬时不可用时返回
                    # 503/504；对轮询是「本轮无新数据」，下一轮再试，不算器械错误。
                    counters["drain_empty"] = counters.get("drain_empty", 0) + 1
                else:
                    counters["drain_errors"] += 1
                return {"status": status, "frames": 0}
            stop_at = time.monotonic() + max(0.3, window_s)
            last = time.monotonic()
            while True:
                remaining = stop_at - time.monotonic()
                if remaining <= 0:
                    break
                client.set_timeout(max(0.2, min(backfill_quiet, remaining)))
                try:
                    line = client.readline()
                except (socket.timeout, TimeoutError):
                    if time.monotonic() - last >= backfill_quiet:
                        break
                    continue
                if line is None:
                    break
                last = time.monotonic()
                if not line:
                    if buf:
                        _feed_frame("\n".join(buf), "backfill")
                        buf = []
                        frames += 1
                    continue
                if line.startswith(":"):
                    continue
                if line.startswith("data:"):
                    buf.append(line[len("data:"):].lstrip())
                elif line.startswith(("event:", "id:", "retry:")):
                    continue
                else:
                    buf.append(line)
            if buf:
                _feed_frame("\n".join(buf), "backfill")
                frames += 1
            return {"status": status, "frames": frames}
        except (OSError, ValueError) as exc:
            counters["drain_errors"] += 1
            return {"status": -1, "frames": frames,
                    "error": "%s: %s" % (type(exc).__name__, exc)}
        finally:
            client.close()

    def _poll_terminals(queue: list[dict], *, force: bool = False) -> None:
        """对「末条 terminal 之后仍有活动」的会话做 bridge 重放面终态补读。

        初始订阅常回放旧 terminal（seq=T）；之后新回合事件 seq>T 说明已进入新窗
        口，需要重新守候其新的 terminal。live 流可能漏投 terminal，故经重放面补读。
        """
        targets = list(cursors) if force else list(dirty)
        for session_id in targets:
            cursor = cursors.get(session_id)
            if cursor is None:
                continue
            result = _drain(session_id, cursor, window_s=backfill_window)
            queue.append({"session_id": session_id, "after_seq": cursor, **result})
            if cursors.get(session_id, -1) <= terminal_seq.get(session_id, -1):
                # 已到 terminal（或确认无新帧）→ 停止；新回合的 live 活动会再置脏。
                dirty.discard(session_id)

    # R2 (2026-12-08)：SSE 读模型去毒化。长驻 live 流由**单个阻塞读线程**排空，
    # 消费主循环带**有界超时**从队列取行。这样空闲 / deadline / stop_file 仍能响应，
    # 但 socket 读**永不中途超时**——避免 http.client 缓冲读器被毒化后下一次读抛
    # ``OSError: cannot read from timed out object`` → transport_error → 退出。
    line_q: "queue.Queue[Any]" = queue.Queue()
    reader_stop = threading.Event()
    try:
        _reader_sock = client._stream_socket()
        if _reader_sock is not None:
            _reader_sock.settimeout(None)  # 阻塞读：交给读线程；空闲由队列超时判定
    except (OSError, ValueError):
        pass

    def _reader_loop() -> None:
        while not reader_stop.is_set():
            try:
                item = client.readline()
            except BaseException as exc:  # noqa: BLE001 —— 含 shutdown/close 引发的读错误
                # 停止中或套接字被关闭时不外泄（避免守护线程在解释器收尾期打印回溯）。
                if not reader_stop.is_set() and isinstance(exc, (OSError, ValueError)):
                    line_q.put(("error", exc))
                return
            if item is None:
                line_q.put(("eof", None))
                return
            line_q.put(("line", item))

    _reader = threading.Thread(target=_reader_loop, name="cui-sse-reader", daemon=True)
    _reader.start()

    poll_log: list[dict] = []
    try:
        while True:
            now = time.monotonic()
            if now - last_status >= _STATUS_INTERVAL_S:
                _write_status(status_path, producer)
                last_status = now
            remaining = deadline - now
            if remaining <= 0:
                exit_reason = "deadline"
                break
            if getattr(args, "stop_file", "") and os.path.isfile(args.stop_file):
                exit_reason = "stop_file"
                break
            if poll_interval > 0 and cursors:
                _poll_terminals(poll_log)
            wait_s = remaining
            if poll_interval > 0 and cursors:
                wait_s = min(wait_s, poll_interval)
            step_wait = max(0.05, min(step_limit, wait_s))
            try:
                _kind, _payload = line_q.get(timeout=step_wait)
            except queue.Empty:
                # 无帧：正常空闲 tick（step 粒度），仅真到 idle_limit 才断。
                if time.monotonic() - last_frame >= idle_limit:
                    exit_reason = "idle_timeout"
                    break
                continue
            if _kind == "eof":
                exit_reason = "eof"
                break
            if _kind == "error":
                exc = _payload
                exit_reason = "transport_error:%s" % type(exc).__name__
                counters["error"] = "%s: %s" % (type(exc).__name__, exc)
                break
            line = _payload
            last_frame = time.monotonic()
            counters["frames"] += 1
            if not line:
                if data_buffer:
                    _feed_frame("\n".join(data_buffer), "live")
                    data_buffer = []
                counters["events"] += 1
                if args.max_events and counters["events"] >= int(args.max_events):
                    exit_reason = "max_events"
                    break
            elif line.startswith(":"):
                continue
            elif line.startswith("data:"):
                data_buffer.append(line[len("data:"):].lstrip())
            elif line.startswith(("event:", "id:", "retry:")):
                continue
            else:
                data_buffer.append(line)
    except (OSError, ValueError) as exc:
        exit_reason = "transport_error:%s" % type(exc).__name__
        counters["error"] = "%s: %s" % (type(exc).__name__, exc)
    finally:
        # R2：停读线程并解开其阻塞读（shutdown 套接字）。close 由 main 再做一次（幂等）。
        reader_stop.set()
        try:
            _reader_sock = client._stream_socket()
            if _reader_sock is not None:
                try:
                    _reader_sock.shutdown(socket.SHUT_RDWR)
                except OSError:
                    pass
        except (OSError, ValueError):
            pass
        try:
            client.close()  # 解开读线程阻塞（reader 静默退出；main 再 close 幂等）
        except Exception:  # noqa: BLE001
            pass
        try:
            _reader.join(timeout=3.0)
        except Exception:  # noqa: BLE001
            pass
        if data_buffer:
            _feed_frame("\n".join(data_buffer), "live")
            data_buffer = []

    # 退出前最后一次终态补读：live 流漏投 terminal 时由 bridge 重放面补上。
    if cursors and exit_reason != "max_events":
        _poll_terminals(poll_log, force=True)

    snapshot = producer.snapshot()
    pending_sessions = [
        sid for sid, info in (snapshot.get("sessions") or {}).items()
        if info.get("pending_changes")
    ]
    terminal_missing = [
        sid for sid in cursors if cursors[sid] > terminal_seq.get(sid, -1)
    ]
    terminal_seen = sorted(terminal_seq)
    require_terminal = bool(getattr(args, "require_terminal", False))
    disconnected = []
    if exit_reason != "max_events" and not (require_terminal and pending_sessions):
        disconnected = producer.mark_disconnected(exit_reason)
    elapsed = round(time.monotonic() - started, 3)
    return {
        "exit_reason": exit_reason,
        "elapsed_s": elapsed,
        "counters": counters,
        "frames_by_type": dict(sorted(by_type.items())),
        "terminal_seen": sorted(terminal_seen),
        "terminal_missing": terminal_missing,
        "pending_sessions": pending_sessions,
        "require_terminal": require_terminal,
        "terminal_polls": poll_log[-12:],
        "disconnect_publishes": [item.to_dict() for item in disconnected],
    }


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Consume bridge /api/event and publish real CUI checkpoints per turn."
    )
    parser.add_argument("--bridge-url", required=True)
    parser.add_argument("--workspace", required=True)
    parser.add_argument("--data-dir", required=True)
    parser.add_argument("--event-path", default="/api/event")
    parser.add_argument("--session-id", default="")
    parser.add_argument("--after-seq", type=int, default=None)
    parser.add_argument("--max-events", type=int, default=0)
    parser.add_argument("--idle-timeout", type=float, default=30.0)
    parser.add_argument("--connect-timeout", type=float, default=10.0,
                        help="W100: bounded connect/response-header timeout (s); "
                             "a bridge that is down must fail fast, not block startup")
    parser.add_argument("--step-timeout", type=float, default=10.0)
    parser.add_argument("--timeout", type=float, default=120.0)
    parser.add_argument("--terminal-poll", type=float, default=0.0,
                        help="秒；>0 时周期性经 bridge after_seq 重放面补读 terminal（默认关）")
    parser.add_argument("--backfill-window", type=float, default=3.0)
    parser.add_argument("--backfill-quiet", type=float, default=0.8)
    parser.add_argument("--require-terminal", action="store_true",
                        help="未观测到 terminal 时不把 pending 窗口以 partial 发布")
    parser.add_argument("--baseline-prefix", action="append", default=[],
                        help="启动基线快照前缀（可重复；相对工作区）")
    parser.add_argument("--stop-file", default="")
    parser.add_argument("--parent-pid", type=int, default=0,
                        help="parent (guardian) pid; exit when it dies (no-orphan; 0=off)")
    parser.add_argument("--lock-attempts", type=int, default=5)
    parser.add_argument("--retry-base-s", type=float, default=0.15)
    parser.add_argument("--report", default="")
    parser.add_argument("--quiet", action="store_true")
    # f38-b real arm wiring (default off / S0: product behavior unchanged)
    parser.add_argument("--strategy-enabled", action="store_true", default=False,
                        help="f38-b: enable S2/S3 per-step strategy (default off = S0)")
    parser.add_argument("--arm", default="F1-v2",
                        choices=["S0", "S2", "S3", "F1", "F1-v1", "F1-v2"],
                        help="strategy arm (default F1-v2 = signal-layer v2 + Hawkes; "
                             "F1/S0/S2/S3/F1-v1 switchable; EUREKA_F1_DISABLE=1 forces S0)")
    parser.add_argument("--k", type=int, default=0, help="f38-b S2/S3 k (per-k tool events)")
    parser.add_argument("--b-bytes", type=int, default=0, help="f38-b S2 per-B bytes")
    parser.add_argument("--budget-tier", type=float, default=0.0, help="f38-b budget tier")
    parser.add_argument("--seed", type=int, default=0, help="f38-b pairing/random seed")
    parser.add_argument("--f1-snapshot", default="",
                        help="f38-b F1: path to a frozen F1Policy snapshot (.json); "
                             "load failure fails closed to S0")
    parser.add_argument("--f1-v2", action="store_true", default=False,
                        help="f38-b W75: use the signal-layer-v2 F1PolicyV2; requires "
                             "--arm F1/F1-v2 (architecture via --f1-arch)")
    parser.add_argument("--f1-arch", default="b4",
                        choices=["b4", "b3", "inline"],
                        help="W81: live-learner architecture. b4 = independent "
                             "learning process (default, product); b3 = in-process "
                             "ring+thread; inline = synchronous observe")
    parser.add_argument("--no-live-learning", action="store_true", default=False,
                        help="f38-b W75: disable the live learner (queries only; "
                             "for red-first frozen comparison)")
    parser.add_argument("--capture-raw", default="",
                        help="f38-b W75: dump every fed raw SSE frame (JSONL) for "
                             "deterministic S0-control replay")
    return parser


def main(argv: Optional[list] = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    # 2026-12-04：无孤儿兜底——父守护消失即硬退出（Job Object 不可用时的 fallback）。
    try:
        from 模块0_核适配层.u0_parent_watchdog import start_parent_watchdog
        start_parent_watchdog(int(getattr(args, "parent_pid", 0) or 0),
                              logger=lambda m: print(m, flush=True),
                              cleanup_fn=_cleanup_current_producer)
    except Exception:  # noqa: BLE001 —— 看门狗不可用不影响采集
        pass
    base_url = args.bridge_url.rstrip("/")
    parts = urlsplit(base_url)
    if not parts.path or parts.path == "/":
        base_url = base_url + args.event_path
    url = base_url
    if args.session_id:
        after_seq = -1 if args.after_seq is None else int(args.after_seq)
        url = _session_url(base_url, args.session_id, after_seq)
    args._event_url = base_url

    report: dict = {
        "v": "eureka.cui.producer.run/1",
        "started_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "bridge_url": url,
        "event_url": base_url,
        "workspace": os.path.abspath(args.workspace),
        "data_dir": os.path.abspath(args.data_dir),
        "session_id": args.session_id or None,
        "after_seq": args.after_seq,
        "event_shape_note": EVENT_SHAPE_NOTE,
        "warnings": [],
        "errors": [],
    }
    # W99: persist alert-class records (f1_stale_q / f1_load_failed /
    # f1_b4_failclosed / ...) as they happen; the exit report may never run.
    event_path = os.path.join(os.path.abspath(args.data_dir), F1_EVENTS_FILE)

    def _event_sink(entry: dict) -> None:
        _append_alert(event_path, entry)

    producer = CheckpointProducer(
        args.workspace,
        args.data_dir,
        bridge_url=url,
        on_event=_event_sink,
        baseline_prefixes=list(args.baseline_prefix or []),
        max_attempts=max(1, int(args.lock_attempts)),
        retry_base_s=max(0.0, float(args.retry_base_s)),
        strategy_enabled=bool(args.strategy_enabled) or str(args.arm) in (
            "F1", "F1-v1", "F1-v2",
        ),
        arm=str(args.arm),
        k=int(args.k),
        b_bytes=int(args.b_bytes),
        budget_tier=float(args.budget_tier),
        seed=int(args.seed),
        f1_snapshot_path=(args.f1_snapshot or None),
        f1_v2=bool(getattr(args, "f1_v2", False)),
        live_learning=not bool(getattr(args, "no_live_learning", False)),
        f1_arch=str(getattr(args, "f1_arch", "b4") or "b4"),
    )
    # S8：登记当前 producer，供 parent watchdog 的 cleanup 读取（防 learner 孤儿）。
    _set_current_producer(producer)
    # W99: expose arm/arch/disabled immediately, even if the process is later
    # reaped before a clean exit (and before the first SSE frame arrives).
    try:
        os.makedirs(producer.data_dir, exist_ok=True)
    except OSError:
        pass
    _write_status(os.path.join(producer.data_dir, F1_STATUS_FILE), producer)
    if getattr(args, "capture_raw", ""):
        try:
            _cap_dir = os.path.dirname(os.path.abspath(args.capture_raw))
            if _cap_dir:
                os.makedirs(_cap_dir, exist_ok=True)
            producer._capture_handle = open(args.capture_raw, "a", encoding="utf-8")
        except OSError:
            producer._capture_handle = None
    # W76: write a live arm-state marker immediately (long-running producer is
    # killed by the product stack's own PID tree; the exit report may never run).
    try:
        _arm_state = {
            "v": "eureka.cui.f1.arm_state/1",
            "arm": getattr(producer, "_arm", None),
            "strategy_active": bool(getattr(producer, "_strategy_active", False)),
            "f1_v2": bool(getattr(producer, "_f1_v2", False)),
            "f1_arch": getattr(producer, "_f1_arch", None),
            "f1_version": getattr(getattr(producer, "_f1_arm", None), "VERSION", None),
            "disabled": bool(getattr(producer, "_f1_disabled", False)),
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        }
        os.makedirs(args.data_dir, exist_ok=True)
        with open(os.path.join(args.data_dir, "f1_arm_state.json"), "w", encoding="utf-8") as _fh:
            json.dump(_arm_state, _fh, ensure_ascii=False, indent=2)
        report["f1_arm_state"] = _arm_state
    except Exception as exc:  # noqa: BLE001 — marker is evidence-only, never break the run
        report["warnings"].append("f1_arm_state: %s: %s" % (type(exc).__name__, exc))
    # W100 快速失败：连接/等响应头用**有界**超时（默认 10s，最多 30s），避免桥
    # 不可用/假死时 producer 在 open() 上挂到 --idle-timeout（产品默认 86400s）。
    # 连上后再把读超时放宽到 idle_timeout（长驻消费）。EOF/断连仍走既有退出语义。
    connect_timeout = _bounded_connect_timeout(getattr(args, "connect_timeout", 10.0))
    client = _SseClient(url, timeout_s=connect_timeout)
    exit_code = 0
    try:
        status = client.open()
        report["http_status"] = status
        if status != 200:
            report["errors"].append("upstream_status_%d" % status)
            exit_code = 3
        else:
            client.set_timeout(max(1.0, float(args.idle_timeout)))
            report.update(_consume(producer, client, args))
            # R2：传输层错误归非 0，区别于防空转的正常结束（eof/deadline/
            # idle_timeout/max_events 仍 0）。守护按死亡重启，语义不变。
            if str(report.get("exit_reason") or "").startswith("transport_error"):
                exit_code = 3
    except (OSError, ValueError) as exc:
        report["errors"].append("%s: %s" % (type(exc).__name__, exc))
        exit_code = 3
    finally:
        client.close()
        # W75: stop the live learner (final drain + snapshot) BEFORE reporting.
        try:
            report["f1_learner"] = producer.close_learner()
        except Exception as exc:  # noqa: BLE001
            report["warnings"].append("learner_close: %s: %s" % (type(exc).__name__, exc))
        try:
            report["f1_live_snapshot"] = producer.f1_live_snapshot()
        except Exception as exc:  # noqa: BLE001
            report["warnings"].append("learner_snapshot: %s: %s" % (type(exc).__name__, exc))
        _write_status(os.path.join(producer.data_dir, F1_STATUS_FILE), producer)
        cap = getattr(producer, "_capture_handle", None)
        if cap is not None:
            try:
                cap.close()
            except Exception:  # noqa: BLE001
                pass
        snapshot = producer.snapshot()
        report["producer"] = snapshot
        report["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S%z")
        if args.report:
            directory = os.path.dirname(os.path.abspath(args.report))
            if directory:
                os.makedirs(directory, exist_ok=True)
            with open(os.path.abspath(args.report), "w", encoding="utf-8") as handle:
                json.dump(report, handle, ensure_ascii=False, indent=2)
        if not args.quiet:
            print(
                "PROGRESS "
                + json.dumps(
                    {
                        "msg": "cui_producer_done",
                        "exit_reason": report.get("exit_reason"),
                        "published": len(snapshot.get("published") or []),
                        "dropped": len(snapshot.get("dropped") or []),
                    },
                    ensure_ascii=False,
                ),
                flush=True,
            )
    return exit_code


if __name__ == "__main__":
    sys.exit(main())

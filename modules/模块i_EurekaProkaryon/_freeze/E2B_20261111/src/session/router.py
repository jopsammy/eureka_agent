"""exec 主平面（router）：gateway + 真进程分片之上的路由 / 聚合 / 故障恢复。

拓扑：
    gateway（event/，单写者 + lease 权威）
        ↑ HTTP 写通道
    shard_worker 子进程 × N（持有分配到的 session，运行 turn）
        ↑ HTTP（127.0.0.1:随机端口）
    exec router（本文件，主进程；对客户端暴露 session/http_api）

纪律：
- 本平面**不写账本**：session 事实由 shard 经 gateway 追加；终态由生命周期写入器路径
  （`port.request_terminal`）请求落账。
- 分片死亡 → 受影响 session **fail-closed**（409 `EUREKA_SHARD_DOWN`），不静默假就绪；
  随后按账本恢复：终态 `failed` 恰好一次 + 重新放置 + `seq` 无空洞。
- 只 kill / 清理**本实例记录**的分片 PID（由 `aep/pool.py` 管理）。
"""

from __future__ import annotations

import json
import os
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field
from typing import Any

from errors import ERROR_CODES, ExecutionError
from ids import SESSION_RE, new_message_id, new_session_id

_IDLE, _BUSY, _TERMINAL = "idle", "busy", "terminal"
_TERMINAL_EVENT = "session.terminal"
_CLOSED_CODES = set(ERROR_CODES)


@dataclass
class SessionMeta:
    session_id: str
    agent: str
    model: dict
    created_at_ms: int
    shard_id: str
    state: str = _IDLE
    version: int = 0
    seq: int = -1
    fencing_token: int = 1
    active_message_id: str | None = None
    terminal_reason: str | None = None
    terminal_event_id: str | None = None
    updated_at_ms: int = 0
    executor_pid: int | None = None
    recovered_from: str | None = None

    def frame(self) -> dict:
        return {
            "session_id": self.session_id,
            "state": self.state,
            "version": int(self.version),
            "seq": int(self.seq),
            "fencing_token": int(self.fencing_token),
            "executor_shard_id": self.shard_id or None,
            "executor_pid": self.executor_pid,
            "active_message_id": self.active_message_id,
            "terminal_reason": self.terminal_reason,
            "terminal_event_id": self.terminal_event_id,
            "updated_at_ms": int(self.updated_at_ms),
        }

    def creation_frame(self) -> dict:
        return {
            "session_id": self.session_id,
            "created_at_ms": int(self.created_at_ms),
            "state": self.state,
            "version": int(self.version),
            "seq": int(self.seq),
            "fencing_token": int(self.fencing_token),
            "executor_shard_id": self.shard_id or None,
            "executor_pid": self.executor_pid,
        }

    def list_row(self) -> dict:
        return {
            "session_id": self.session_id,
            "state": self.state,
            "version": int(self.version),
            "seq": int(self.seq),
            "created_at_ms": int(self.created_at_ms),
            "updated_at_ms": int(self.updated_at_ms),
            "agent": self.agent,
            "executor_shard_id": self.shard_id or None,
            "terminal_reason": self.terminal_reason,
        }


class RouterService:
    def __init__(self, *, pool: Any, port: Any, config: Any, controller: Any = None) -> None:
        self.pool = pool
        self.port = port
        self.config = config
        self.controller = controller
        self._meta: dict[str, SessionMeta] = {}
        self._lock = threading.RLock()
        self._started_mono = time.monotonic()
        self._counters = {"rejected_total": 0, "sse_dropped_total": 0, "interrupts_total": 0}

    # ---------------------------------------------------------------- helpers
    def exists(self, session_id: str) -> bool:
        with self._lock:
            return session_id in self._meta

    def note_rejection(self) -> None:
        self._counters["rejected_total"] += 1

    def note_sse_drop(self) -> None:
        self._counters["sse_dropped_total"] += 1

    @property
    def ready(self) -> bool:
        return bool(self.pool.alive_shards())

    def _meta_of(self, session_id: str) -> SessionMeta:
        with self._lock:
            meta = self._meta.get(session_id)
        if meta is None:
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
        return meta

    def _http(self, shard_id: str, method: str, path: str, body: Any = None,
              timeout: float = 8.0) -> tuple[int, dict]:
        port = int(self.pool.shard_port(shard_id))
        if port <= 0:
            self.pool.mark_dead(shard_id)
            raise ExecutionError("EUREKA_SHARD_DOWN", f"分片 {shard_id} 无端口/不可达",
                                 details={"shard_id": shard_id})
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            f"http://127.0.0.1:{port}{path}", data=data, method=method,
            headers={"Content-Type": "application/json; charset=utf-8"},
        )
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return int(response.status), json.loads(response.read().decode("utf-8") or "{}")
        except urllib.error.HTTPError as exc:
            raw = exc.read()
            try:
                payload = json.loads(raw.decode("utf-8") or "{}")
            except Exception:  # noqa: BLE001
                payload = {}
            return int(exc.code), payload if isinstance(payload, dict) else {}
        except (urllib.error.URLError, OSError) as exc:
            self.pool.mark_dead(shard_id)
            raise ExecutionError("EUREKA_SHARD_DOWN", f"分片 {shard_id} 不可达（fail-closed）",
                                 details={"shard_id": shard_id, "reason": str(exc)}) from exc

    def _fail(self, status: int, payload: dict, session_id: str | None = None) -> None:
        code = payload.get("code")
        if isinstance(code, str) and code in _CLOSED_CODES:
            raise ExecutionError(code, str(payload.get("message") or code), session_id,
                                 payload.get("details"), status=status)
        raise ExecutionError("EUREKA_BAD_REQUEST", f"分片返回 {status}: {payload}", session_id)

    def _sync(self, meta: SessionMeta, frame: dict) -> None:
        if not isinstance(frame, dict):
            return
        if frame.get("state") in (_IDLE, _BUSY, _TERMINAL):
            meta.state = frame["state"]
        for key, attr in (("version", "version"), ("seq", "seq"), ("fencing_token", "fencing_token")):
            if isinstance(frame.get(key), int):
                setattr(meta, attr, int(frame[key]))
        for key in ("active_message_id", "terminal_reason", "terminal_event_id", "executor_pid"):
            if key in frame:
                setattr(meta, key, frame[key])
        if isinstance(frame.get("updated_at_ms"), int):
            meta.updated_at_ms = int(frame["updated_at_ms"])
        if frame.get("executor_shard_id"):
            meta.shard_id = str(frame["executor_shard_id"])

    # ----------------------------------------------------------------- create
    def create_session(self, body: Any) -> tuple[int, dict]:
        if not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object")
        agent = body.get("agent")
        model = body.get("model")
        if not isinstance(agent, str) or not agent.strip():
            raise ExecutionError("EUREKA_BAD_REQUEST", "agent 缺失或类型错", details={"field": "agent"})
        if not isinstance(model, dict) or not isinstance(model.get("provider"), str) or \
                not isinstance(model.get("model_id"), str):
            raise ExecutionError("EUREKA_BAD_REQUEST", "model 缺失或类型错", details={"field": "model"})
        raw_sid = body.get("session_id")
        if raw_sid is None:
            session_id = new_session_id()
        elif isinstance(raw_sid, str) and SESSION_RE.match(raw_sid):
            session_id = raw_sid
        else:
            raise ExecutionError("EUREKA_BAD_REQUEST", "session_id 格式非法",
                                 details={"field": "session_id"})

        with self._lock:
            existing = self._meta.get(session_id)
        if existing is not None:
            same = existing.agent == agent and \
                existing.model.get("provider") == model.get("provider") and \
                existing.model.get("model_id") == model.get("model_id")
            if not same:
                raise ExecutionError("EUREKA_SESSION_CONFLICT", "同 session_id 的 agent/model 不一致",
                                     session_id)
            return 200, existing.creation_frame()

        shard_id = self.pool.place(session_id)
        request = dict(body)
        request["session_id"] = session_id
        status, payload = self._http(shard_id, "POST", "/session", request)
        if status >= 400:
            self._fail(status, payload, session_id)
        meta = SessionMeta(
            session_id=session_id,
            agent=agent,
            model={"provider": model["provider"], "model_id": model["model_id"]},
            created_at_ms=int(payload.get("created_at_ms", int(time.time() * 1000))),
            shard_id=shard_id,
        )
        self._sync(meta, payload)
        meta.shard_id = shard_id
        with self._lock:
            self._meta[session_id] = meta
        self.pool.bind_session(session_id, shard_id, meta.state)
        return 201, meta.creation_frame()

    # ----------------------------------------------------------------- prompt
    def prompt(self, session_id: str, body: Any) -> tuple[int, dict]:
        meta = self._meta_of(session_id)
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError(
                "EUREKA_SHARD_DOWN",
                "分片不可达：session 已 fail-closed（终态 failed 已按账本落账）",
                session_id,
                {"failed_shard_id": meta.recovered_from or meta.shard_id,
                 "terminal_reason": meta.terminal_reason, "recovered": True},
            )
        if meta.state == _TERMINAL:
            raise ExecutionError("EUREKA_SESSION_TERMINAL", "终态后不可再 prompt", session_id,
                                 {"terminal_reason": meta.terminal_reason})
        status, payload = self._http(meta.shard_id, "POST", f"/session/{session_id}/prompt", body)
        if status >= 400:
            self._fail(status, payload, session_id)
        self._refresh_state(meta)
        return status, payload

    # -------------------------------------------------------------- interrupt
    def interrupt(self, session_id: str, body: Any) -> tuple[int, dict]:
        meta = self._meta_of(session_id)
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError("EUREKA_SHARD_DOWN", "分片不可达：interrupt 失败关闭", session_id,
                                 {"failed_shard_id": meta.recovered_from or meta.shard_id,
                                  "terminal_reason": meta.terminal_reason})
        status, payload = self._http(meta.shard_id, "POST", f"/session/{session_id}/interrupt", body)
        if status >= 400:
            self._fail(status, payload, session_id)
        if status < 400:
            # exec 前端的 interrupt 受理计数（200 noop / 202 accepted 均为受理成功）。
            with self._lock:
                self._counters["interrupts_total"] += 1
        if status == 202:
            for key, attr in (("accepted_at_ms", "updated_at_ms"),
                              ("fencing_token", "fencing_token")):
                if isinstance(payload.get(key), int):
                    setattr(meta, attr, int(payload[key]))
        self._refresh_state(meta)
        return status, payload

    # ------------------------------------------------------------------ state
    def state(self, session_id: str) -> dict:
        meta = self._meta_of(session_id)
        if self._shard_dead(meta):
            self._recover(meta)
            if meta.state == _TERMINAL:
                return meta.frame()
            raise ExecutionError("EUREKA_SHARD_DOWN", "分片不可达，状态不可判定", session_id,
                                 {"failed_shard_id": meta.shard_id})
        status, payload = self._http(meta.shard_id, "GET", f"/session/{session_id}/state",
                                     timeout=5.0)
        if status >= 400:
            self._fail(status, payload, session_id)
        self._sync(meta, payload)
        meta.shard_id = self.pool.shard_of(session_id) or meta.shard_id
        return meta.frame()

    def _refresh_state(self, meta: SessionMeta) -> None:
        try:
            status, payload = self._http(meta.shard_id, "GET",
                                         f"/session/{meta.session_id}/state", timeout=5.0)
        except ExecutionError:
            return
        if status < 400:
            self._sync(meta, payload)

    # --------------------------------------------------------------- messages
    def messages(self, session_id: str, after_seq: int, limit: int) -> dict:
        if limit < 1 or limit > 200:
            raise ExecutionError("EUREKA_BAD_REQUEST", "limit 必须在 1..200", details={"field": "limit"})
        meta = self._meta_of(session_id)
        if not self._shard_dead(meta):
            status, payload = self._http(meta.shard_id, "GET",
                                         f"/session/{session_id}/message?after_seq={int(after_seq)}"
                                         f"&limit={int(limit)}", timeout=5.0)
            if status < 400:
                return payload
            if status != 404:
                self._fail(status, payload, session_id)
        return self._replay_messages(session_id, after_seq, limit)

    def _replay_messages(self, session_id: str, after_seq: int, limit: int) -> dict:
        events = self.port.fetch_events(session_id=session_id, after_seq=-1, limit=5000)
        nodes: list[dict] = []
        assistant: dict | None = None
        for row in events:
            data = row.get("data") or {}
            if row.get("type") == "message.user":
                assistant = None
                nodes.append({
                    "message_id": data.get("message_id") or "",
                    "role": "user",
                    "seq": int(row["seq"]),
                    "created_at_ms": int(row["appended_at_ms"]),
                    "parts": [{"part_id": f"prt_{row['seq']:08d}", "type": "text",
                               "data": {"text": data.get("text")}}],
                })
            elif row.get("type") == "part.text.delta":
                if assistant is None:
                    assistant = {"message_id": f"msg_assist_{row['seq']:08d}",
                                 "role": "assistant", "seq": int(row["seq"]),
                                 "created_at_ms": int(row["appended_at_ms"]), "parts": []}
                    nodes.append(assistant)
                assistant["parts"].append({"part_id": f"prt_{row['seq']:08d}", "type": "text",
                                           "data": {"text": data.get("text"),
                                                    "step": data.get("step")}})
        nodes = [node for node in nodes if int(node["seq"]) > int(after_seq)]
        nodes.sort(key=lambda node: int(node["seq"]))
        page = nodes[:limit]
        next_cursor = str(int(page[-1]["seq"])) if len(nodes) > limit and page else None
        return {"session_id": session_id, "messages": page, "next_cursor": next_cursor}

    # ------------------------------------------------------------------- list
    def list_sessions(self, cursor: str | None, limit: int, state_filter: str | None) -> dict:
        if limit < 1 or limit > 200:
            raise ExecutionError("EUREKA_BAD_REQUEST", "limit 必须在 1..200", details={"field": "limit"})
        if state_filter is not None and state_filter not in (_IDLE, _BUSY, _TERMINAL):
            raise ExecutionError("EUREKA_BAD_REQUEST", "state 过滤值非法", details={"field": "state"})
        with self._lock:
            rows = [meta.list_row() for meta in self._meta.values()]
        if state_filter is not None:
            rows = [row for row in rows if row["state"] == state_filter]
        rows.sort(key=lambda row: (-int(row["created_at_ms"]), row["session_id"]))
        if cursor:
            try:
                cts_raw, csid = cursor.split(":", 1)
                cts = int(cts_raw)
            except Exception as exc:
                raise ExecutionError("EUREKA_BAD_REQUEST", "cursor 非法",
                                     details={"field": "cursor"}) from exc
            rows = [row for row in rows
                    if int(row["created_at_ms"]) < cts or
                    (int(row["created_at_ms"]) == cts and row["session_id"] > csid)]
        page = rows[:limit]
        next_cursor = f"{int(page[-1]['created_at_ms'])}:{page[-1]['session_id']}" \
            if len(rows) > limit and page else None
        return {"sessions": page, "next_cursor": next_cursor}

    # ------------------------------------------------------------------- misc
    def leases(self) -> list:
        if self.controller is not None:
            return self.controller.leases()
        return self.port.list_leases()

    def fetch_events(self, *, session_id: str | None = None, after_seq: int = -1,
                     after_event_id: str | None = None, limit: int = 200) -> list[dict]:
        if session_id is not None:
            return self.port.fetch_events(session_id=session_id, after_seq=after_seq,
                                          after_event_id=after_event_id, limit=limit)
        if after_event_id is not None:
            raise ExecutionError("EUREKA_BAD_REQUEST", "跨聚合 SSE 不支持 Last-Event-ID")
        with self._lock:
            session_ids = sorted(self._meta)
        merged: list[dict] = []
        for sid in session_ids:
            merged.extend(self.port.fetch_events(session_id=sid, after_seq=after_seq,
                                                 limit=limit))
        merged.sort(key=lambda row: (int(row["appended_at_ms"]), row["aggregate_id"], int(row["seq"])))
        return merged[: int(limit)]

    # ----------------------------------------------------------------- healthz
    def healthz(self) -> dict:
        pool_block = self.pool.snapshot()
        try:
            gateway = self.port.counters()
        except Exception:  # noqa: BLE001
            gateway = {}
        ready = bool(self.pool.alive_shards())
        if self.controller is not None:
            migrations = int(getattr(self.controller, "migrations_total", 0) or 0)
        else:
            migrations = int(getattr(self.pool, "migrations_total", 0) or 0)
        lag = gateway.get("event_append_lag_ms")
        lag_ms = int(lag) if isinstance(lag, int) and not isinstance(lag, bool) else None
        counters = {
            "events_appended_total": int(gateway.get("events_appended_total", 0)),
            "queue_depth": int(gateway.get("queue_depth", 0)),
            "queue_depth_max": int(gateway.get("queue_depth_max", 0)),
            "rejected_total": int(gateway.get("rejected_total", 0)),
            "terminal_total": int(gateway.get("terminal_total", 0)),
            "scale_events_total": int(getattr(self.pool, "scale_events_total", 0) or 0),
            "events_appended_since_start": int(gateway.get("events_appended_since_start", 0) or 0),
            "interrupts_total": int(self._counters.get("interrupts_total", 0)),
            "lease_acquired_total": int(gateway.get("lease_acquired_total", 0) or 0),
            "lease_conflicts_total": int(gateway.get("lease_conflicts_total", 0) or 0),
            "migrations_total": migrations,
            "event_append_lag_ms": lag_ms,
        }
        return {
            "ok": True,
            "role": "executor",
            "instance_id": self.config.instance_id,
            "pid": os.getpid(),
            "uptime_ms": int((time.monotonic() - self._started_mono) * 1000),
            "ready": ready,
            "now_ms": int(time.time() * 1000),
            "pool": pool_block,
            "counters": counters,
            "instance": {
                "offset": self.config.instance_offset,
                "http_port": int(self.config.port),
                "pid": os.getpid(),
            },
        }

    # ---------------------------------------------------------------- control
    def scale(self, n_target: int, reason: str = "manual") -> dict:
        result = self.pool.scale(n_target, reason)
        self.pool.refresh()
        return result

    def drain(self, session_id: str, target_shard_id: str | None = None) -> dict:
        meta = self._meta_of(session_id)
        if meta.state == _TERMINAL:
            return {"session_id": session_id, "from_shard_id": meta.shard_id,
                    "state": "terminal", "terminal_reason": meta.terminal_reason}
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError("EUREKA_SHARD_DOWN", "分片不可达，无法 drain", session_id,
                                 {"failed_shard_id": meta.recovered_from or meta.shard_id})

        if meta.state == _BUSY:
            status, payload = self._http(meta.shard_id, "POST",
                                         f"/session/{session_id}/interrupt", {})
            if status >= 400:
                self._fail(status, payload, session_id)
            self._refresh_state(meta)
            return {"session_id": session_id, "from_shard_id": meta.shard_id,
                    "state": "draining", "terminal_reason": meta.terminal_reason,
                    "handoff": False}

        candidates = [sid for sid in self.pool.eligible_shards()
                      if sid != meta.shard_id and not self._shard_dead(meta)]
        to_shard = target_shard_id or (candidates[0] if candidates else None)
        if not to_shard:
            raise ExecutionError("EUREKA_SHARD_DOWN", "无可用目标分片", session_id)
        if meta.shard_id == to_shard:
            return {"session_id": session_id, "from_shard_id": meta.shard_id,
                    "to_shard_id": to_shard, "state": "draining", "idempotent": True}

        self._refresh_state(meta)
        result = self.controller.handoff(session_id, meta.shard_id, to_shard,
                                         seq_watermark=meta.seq)
        meta.shard_id = to_shard
        meta.fencing_token = int(result["fencing_token"])
        meta.recovered_from = None
        self._adopt(meta, to_shard)
        return {"session_id": session_id, "from_shard_id": result["from_shard_id"],
                "to_shard_id": to_shard, "state": "draining",
                "fencing_token": int(result["fencing_token"]),
                "next_expected_seq": int(result["next_expected_seq"])}

    # --------------------------------------------------------------- recovery
    def _shard_dead(self, meta: SessionMeta) -> bool:
        self.pool.refresh()
        if not meta.shard_id:
            return True
        handle_dead = meta.shard_id in self.pool.dead_shards()
        return handle_dead

    def _adopt(self, meta: SessionMeta, shard_id: str) -> dict:
        status, payload = self._http(shard_id, "POST", "/session/adopt",
                                     {"session_id": meta.session_id, "agent": meta.agent,
                                      "model": meta.model})
        if status >= 400:
            self._fail(status, payload, meta.session_id)
        self._sync(meta, payload)
        meta.shard_id = shard_id
        self.pool.bind_session(meta.session_id, shard_id, meta.state)
        return payload

    def _recover(self, meta: SessionMeta) -> None:
        """分片死亡恢复：终态 failed 恰好一次 + 释放旧 lease + 重新放置（幂等）。"""
        failed_shard = meta.recovered_from or meta.shard_id
        meta.recovered_from = failed_shard
        events = self.port.fetch_events(session_id=meta.session_id, after_seq=-1, limit=5000)
        terminal = next((row for row in events if row.get("type") == _TERMINAL_EVENT), None)
        if terminal is None:
            token = int(meta.fencing_token)
            lease = self.port.get_lease(meta.session_id)
            if lease is not None and lease.state == "active":
                token = int(lease.fencing_token)
            try:
                result = self.port.request_terminal(
                    session_id=meta.session_id, fencing_token=token, reason="failed",
                    failed_shard_id=failed_shard)
                terminal = {"event_id": result.event_id, "seq": result.seq,
                            "appended_at_ms": result.appended_at_ms,
                            "data": {"reason": "failed", "failed_shard_id": failed_shard}}
            except ExecutionError as exc:
                if exc.code != "EUREKA_SESSION_TERMINAL":
                    raise
                terminal = next((row for row in
                                 self.port.fetch_events(session_id=meta.session_id, after_seq=-1,
                                                        limit=5000)
                                 if row.get("type") == _TERMINAL_EVENT), None)
        lease = self.port.get_lease(meta.session_id)
        if lease is not None and lease.state == "active":
            try:
                self.port.release(session_id=meta.session_id, executor_id=lease.executor_id,
                                  shard_id=lease.shard_id, fencing_token=lease.fencing_token)
            except ExecutionError:
                pass
        if terminal is not None:
            meta.state = _TERMINAL
            meta.terminal_reason = (terminal.get("data") or {}).get("reason", "failed")
            meta.terminal_event_id = terminal.get("event_id")
            meta.seq = int(terminal.get("seq", meta.seq))
            meta.updated_at_ms = int(terminal.get("appended_at_ms", meta.updated_at_ms))
            meta.active_message_id = None
        live = self.pool.alive_shards()
        if live:
            target = self.pool.place(meta.session_id)
            try:
                self._adopt(meta, target)
            except Exception:  # noqa: BLE001
                pass

    # ---------------------------------------------------------------- teardown
    def shutdown(self) -> None:
        try:
            self.pool.shutdown()
        finally:
            try:
                self.port.close()
            except Exception:  # noqa: BLE001
                pass

"""A0 执行面核心：session 生命周期 / prompt / interrupt / 状态帧 / 消息投影。

纪律：
- 执行面**只发事实**；`session.terminal` 只经 `EventPort.request_terminal`（生命周期写入器）
  请求落账，执行面不直接写该 type，也不判定闭合。
- 未持有 lease / token 过期 → 显式失败（409），不静默。
- interrupt 的 `accepted_at_ms` 在受理时、持 session 写锁内记录；写锁与执行事实 append 互斥，
  因此 t0 之后不会再有既有执行事件（terminal 由写入器追加，是唯一允许的后续事件）。
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Any

from builtin_tools import TOOL_SPECS, dispatch_tool
from errors import ExecutionError
from event_port import Envelope, EventPort
from ids import (INTERRUPT_RE, MESSAGE_RE, SESSION_RE, new_interrupt_id,
                 new_message_id, new_part_id, new_session_id)
from model_runner import ModelBlockedError, ModelCallError, ModelCancelled
from tool_intent import has_tool_intent

_TERMINAL = "terminal"
_IDLE = "idle"
_BUSY = "busy"

# 多 tool 轮硬上限（env 由 ExecConfig 解析：EUREKA_MAX_TOOL_ROUNDS / EUREKA_MAX_MODEL_CALLS）。
DEFAULT_MAX_TOOL_ROUNDS = 3
DEFAULT_MAX_MODEL_CALLS = 4
TOOL_ROUND_LIMIT_CODE = "TOOL_ROUND_LIMIT"


def payload_fingerprint(*parts: Any) -> str:
    raw = json.dumps(parts, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


@dataclass
class MessageNode:
    message_id: str
    role: str
    seq: int
    created_at_ms: int
    parts: list[dict] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "message_id": self.message_id,
            "role": self.role,
            "seq": int(self.seq),
            "created_at_ms": int(self.created_at_ms),
            "parts": [dict(p) for p in self.parts],
        }


@dataclass
class SessionState:
    session_id: str
    agent: str
    model: dict
    metadata: dict
    created_at_ms: int
    state: str = _IDLE
    version: int = 0
    seq: int = -1
    fencing_token: int = 1
    lease_expires_at_ms: int = 0
    executor_id: str = ""
    shard_id: str = ""
    executor_shard_id: str | None = None
    executor_pid: int | None = None
    active_message_id: str | None = None
    terminal_reason: str | None = None
    terminal_event_id: str | None = None
    updated_at_ms: int = 0
    expected_next_seq: int | None = None
    assistant_message_id: str | None = None
    last_error: str | None = None
    lock: threading.RLock = field(default_factory=threading.RLock, repr=False)
    halt: threading.Event = field(default_factory=threading.Event, repr=False)
    # in-flight 模型流的取消信号（interrupt / shutdown 置位）；与 halt 分离：
    # halt 是「执行面停止推进」的闸门，cancel_event 直接打断阻塞中的 provider 读。
    cancel_event: threading.Event = field(default_factory=threading.Event, repr=False)
    worker: threading.Thread | None = field(default=None, repr=False)
    pending: list[dict] = field(default_factory=list, repr=False)
    prompts: dict[str, dict] = field(default_factory=dict, repr=False)
    messages: list[MessageNode] = field(default_factory=list, repr=False)

    def frame(self) -> dict:
        return {
            "session_id": self.session_id,
            "state": self.state,
            "version": int(self.version),
            "seq": int(self.seq),
            "fencing_token": int(self.fencing_token),
            "executor_shard_id": self.executor_shard_id,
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
            "executor_shard_id": self.executor_shard_id,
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
            "executor_shard_id": self.executor_shard_id,
            "terminal_reason": self.terminal_reason,
        }


class ExecutionService:
    def __init__(self, *, port: EventPort, pool: Any, controller: Any, config: Any,
                 runner: Any = None) -> None:
        self.port = port
        self.pool = pool
        self.controller = controller
        self.config = config
        # runner=None → 合成事实路径（仅生命周期测试用）；生产分片注入 ModelRunner。
        self.runner = runner
        self._sessions: dict[str, SessionState] = {}
        self._lock = threading.RLock()
        self._started_mono = time.monotonic()
        self._counters = {
            "queue_depth_max": 0,
            "rejected_total": 0,
            "interrupts_total": 0,
            "interrupt_noop_total": 0,
            "sse_dropped_total": 0,
            "model_calls_total": 0,
            "model_tokens_prompt": 0,
            "model_tokens_completion": 0,
            "model_failures_total": 0,
        }
        self._closing = False

    # ------------------------------------------------------------------ utils
    def _get(self, session_id: str) -> SessionState:
        with self._lock:
            sess = self._sessions.get(session_id)
        if sess is None:
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
        return sess

    def exists(self, session_id: str) -> bool:
        with self._lock:
            return session_id in self._sessions

    @property
    def ready(self) -> bool:
        snapshot = self.pool.snapshot() if self.pool is not None else None
        if snapshot is None:
            return False
        return bool(snapshot.get("shards"))

    def note_rejection(self) -> None:
        self._counters["rejected_total"] += 1

    def note_sse_drop(self) -> None:
        self._counters["sse_dropped_total"] += 1

    # --------------------------------------------------------------- create
    def create_session(self, body: Any) -> tuple[int, dict]:
        if not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object")
        agent = body.get("agent")
        model = body.get("model")
        metadata = body.get("metadata")
        if not isinstance(agent, str) or not agent.strip():
            raise ExecutionError("EUREKA_BAD_REQUEST", "agent 缺失或类型错", details={"field": "agent"})
        if not isinstance(model, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "model 缺失或类型错", details={"field": "model"})
        provider = model.get("provider")
        model_id = model.get("model_id")
        if not isinstance(provider, str) or not provider.strip() or \
                not isinstance(model_id, str) or not model_id.strip():
            raise ExecutionError("EUREKA_BAD_REQUEST", "model.provider / model.model_id 缺失",
                                 details={"field": "model"})
        if metadata is not None and not isinstance(metadata, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "metadata 必须是 object|null", details={"field": "metadata"})
        metadata = dict(metadata or {})

        raw_sid = body.get("session_id")
        if raw_sid is None:
            session_id = new_session_id()
        elif isinstance(raw_sid, str) and SESSION_RE.match(raw_sid):
            session_id = raw_sid
        else:
            raise ExecutionError("EUREKA_BAD_REQUEST", "session_id 格式非法", details={"field": "session_id"})

        model_key = {"provider": provider, "model_id": model_id}
        with self._lock:
            existing = self._sessions.get(session_id)
            if existing is not None:
                same = existing.agent == agent and \
                    existing.model.get("provider") == provider and \
                    existing.model.get("model_id") == model_id
                if not same:
                    raise ExecutionError("EUREKA_SESSION_CONFLICT",
                                         "同 session_id 的 agent/model 不一致", session_id,
                                         {"existing": {"agent": existing.agent, "model": existing.model},
                                          "request": {"agent": agent, "model": model_key}})
                return 200, existing.creation_frame()

            shard_id = self._placement_for(session_id)
            lease = self._acquire_lease(session_id, shard_id) if shard_id else None
            fencing_token = lease.fencing_token if lease else 1
            created = self._existing_created_event(session_id)
            if created is None:
                try:
                    result = self.port.append(Envelope(
                        aggregate_id=session_id,
                        type="session.created",
                        data={
                            "session_id": session_id,
                            "agent": agent,
                            "model_provider": provider,
                            "model_id": model_id,
                            "created_at_ms": self.port.now_ms(),
                        },
                        fencing_token=fencing_token,
                    ))
                except Exception:
                    # fail-closed：出生事实未能落账 ⇒ 会话不得进入可用态。
                    self._release_lease_quietly(session_id, shard_id, lease)
                    raise
                created_at_ms = int(result.appended_at_ms)
                created_seq = int(result.seq)
            else:
                created_at_ms = int(created["appended_at_ms"])
                created_seq = int(created["seq"])
            sess = SessionState(
                session_id=session_id,
                agent=agent,
                model=model_key,
                metadata=metadata,
                created_at_ms=created_at_ms,
                seq=created_seq,
                fencing_token=fencing_token,
                lease_expires_at_ms=lease.expires_at_ms if lease else 0,
                executor_id=lease.executor_id if lease else "",
                shard_id=shard_id or "",
                updated_at_ms=created_at_ms,
            )
            self._sessions[session_id] = sess
            if self.pool is not None and shard_id:
                self.pool.bind_session(session_id, shard_id)
            return 201, sess.creation_frame()

    def _placement_for(self, session_id: str) -> str | None:
        if self.pool is None:
            return None
        return self.pool.place(session_id)

    def _acquire_lease(self, session_id: str, shard_id: str | None):
        if self.controller is None or not shard_id:
            return None
        return self.controller.acquire(session_id, shard_id)

    def _existing_created_event(self, session_id: str) -> dict | None:
        """账本去重：重启/接手后同 id create 不得再追加第二条 ``session.created``。"""
        try:
            rows = self.port.fetch_events(session_id=session_id, after_seq=-1, limit=200)
        except Exception:  # noqa: BLE001 - 读失败不掩盖；后面 append 会 fail-closed
            return None
        return next((row for row in rows if row.get("type") == "session.created"), None)

    def _release_lease_quietly(self, session_id: str, shard_id: str | None, lease) -> None:
        if lease is None or self.controller is None:
            return
        try:
            self.controller.release(session_id, lease.fencing_token,
                                    executor_id=lease.executor_id, shard_id=lease.shard_id)
        except Exception:  # noqa: BLE001 - 失败清理不掩盖主错误
            pass

    # ---------------------------------------------------------------- prompt
    def prompt(self, session_id: str, body: Any) -> tuple[int, dict]:
        sess = self._get(session_id)
        if not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object", session_id)
        text = body.get("text")
        parts = body.get("parts")
        has_text = isinstance(text, str) and text.strip() != ""
        has_parts = isinstance(parts, list) and len(parts) > 0
        if has_text == has_parts:
            raise ExecutionError("EUREKA_BAD_REQUEST", "text 与 parts 必须恰好一个非空", session_id,
                                 {"field": "text|parts"})
        if has_parts:
            for item in parts:
                if not isinstance(item, dict) or item.get("type") != "text" or \
                        not isinstance(item.get("text"), str):
                    raise ExecutionError("EUREKA_BAD_REQUEST", "parts 仅支持 {type:'text', text:string}",
                                         session_id, {"field": "parts"})
        delivery = body.get("delivery", "steer")
        if delivery not in ("steer", "queue"):
            raise ExecutionError("EUREKA_BAD_REQUEST", "delivery 必须是 steer|queue", session_id,
                                 {"field": "delivery"})
        raw_mid = body.get("message_id")
        if raw_mid is None:
            message_id = new_message_id()
        elif isinstance(raw_mid, str) and MESSAGE_RE.match(raw_mid):
            message_id = raw_mid
        else:
            raise ExecutionError("EUREKA_BAD_REQUEST", "message_id 格式非法", session_id,
                                 {"field": "message_id"})

        fingerprint = payload_fingerprint(text if has_text else None, parts, delivery)
        with sess.lock:
            # 幂等重放优先：同一 message_id 同载荷是「已受理请求的重试」，
            # 即使会话已终态也返回既有受理结果（不得二次入队、不得误报 409）。
            prev = sess.prompts.get(message_id)
            if prev is not None:
                if prev["fingerprint"] == fingerprint:
                    return 200, dict(prev["result"])
                raise ExecutionError("EUREKA_PROMPT_CONFLICT", "同 message_id 异载荷", session_id,
                                     {"message_id": message_id})
            if sess.state == _TERMINAL:
                raise ExecutionError("EUREKA_SESSION_TERMINAL", "终态后不可再 prompt", session_id,
                                     {"terminal_reason": sess.terminal_reason})
            self._ensure_lease_locked(sess)
            result = self._admit_locked(sess, message_id, text if has_text else None,
                                        parts if has_parts else None, delivery)
            sess.prompts[message_id] = {"fingerprint": fingerprint, "result": dict(result)}
            return 202, result

    def _ensure_lease_locked(self, sess: SessionState) -> None:
        if self.pool is None or self.controller is None:
            return
        shard_id = sess.shard_id or self.pool.place(sess.session_id)
        lease = self.controller.acquire(sess.session_id, shard_id)
        if lease.fencing_token < sess.fencing_token:
            raise ExecutionError("EUREKA_FENCING_STALE", "lease token 回退（split-brain 防护）",
                                 sess.session_id,
                                 {"expected_token": sess.fencing_token,
                                  "actual_token": lease.fencing_token})
        sess.fencing_token = lease.fencing_token
        sess.lease_expires_at_ms = lease.expires_at_ms
        sess.executor_id = lease.executor_id
        if lease.shard_id != sess.shard_id:
            self.pool.migrate_session(sess.session_id, lease.shard_id)
            sess.shard_id = lease.shard_id

    def _maybe_renew_locked(self, sess: SessionState, *, margin_ms: int = 5000) -> None:
        """接近过期才 renew；renew 会轮换 token，必须把新 token 写回缓存。"""
        if self.controller is None:
            return
        now = self.port.now_ms()
        if sess.lease_expires_at_ms and now + margin_ms < sess.lease_expires_at_ms:
            return
        lease = self.controller.renew(sess.session_id, sess.fencing_token)
        sess.fencing_token = lease.fencing_token
        sess.lease_expires_at_ms = lease.expires_at_ms
        sess.executor_id = lease.executor_id

    def _admit_locked(self, sess: SessionState, message_id: str, text: str | None,
                      parts: list | None, delivery: str) -> dict:
        env = Envelope(
            aggregate_id=sess.session_id,
            type="message.user",
            data={"message_id": message_id, "role": "user", "text": text,
                  "parts": parts, "delivery": delivery},
            fencing_token=sess.fencing_token,
            correlation_id=message_id,
            expected_seq=sess.expected_next_seq,
        )
        result = self.port.append(env)
        sess.expected_next_seq = None
        self._apply_append(sess, result)
        sess.messages.append(MessageNode(
            message_id=message_id, role="user", seq=result.seq,
            created_at_ms=result.appended_at_ms,
            parts=[{"part_id": new_part_id(), "type": "text",
                    "data": {"text": text if text is not None else json.dumps(parts, ensure_ascii=False)}}],
        ))
        if sess.state == _IDLE:
            sess.state = _BUSY
            sess.version += 1
            sess.active_message_id = message_id
            sess.executor_shard_id = sess.shard_id or None
            sess.executor_pid = os.getpid()
            sess.assistant_message_id = None
            if self.pool is not None:
                self.pool.mark_state(sess.session_id, _BUSY)
            self._start_worker(sess, message_id)
        else:
            sess.pending.append({"message_id": message_id})
            depth = self._queue_depth()
            self._counters["queue_depth_max"] = max(self._counters["queue_depth_max"], depth)
        return {
            "session_id": sess.session_id,
            "message_id": message_id,
            "admitted_seq": int(result.seq),
            "delivery": delivery,
            "admitted_at_ms": int(result.appended_at_ms),
            "state": _BUSY,
            "version": int(sess.version),
        }

    def _apply_append(self, sess: SessionState, result) -> None:
        sess.seq = int(result.seq)
        sess.updated_at_ms = int(result.appended_at_ms)

    def _start_worker(self, sess: SessionState, message_id: str) -> None:
        thread = threading.Thread(target=self._run_turn, args=(sess, message_id),
                                  name=f"turn-{sess.session_id}", daemon=True)
        sess.worker = thread
        thread.start()

    def _run_turn(self, sess: SessionState, message_id: str) -> None:
        if self.runner is None:
            self._run_turn_legacy(sess, message_id)
            return
        try:
            self._run_turn_model(sess, message_id)
        except ModelCancelled:
            # interrupt / shutdown 打断 in-flight 模型流：走既有 interrupt 终态路径
            # （不写 part.text、不发 post-terminal 事实、tool 循环不再继续）。
            self._on_model_cancelled(sess)
        except ModelBlockedError as exc:
            self._fail_model(sess, exc.code)
        except ModelCallError as exc:
            self._fail_model(sess, exc.code, http_status=exc.http_status,
                             latency_ms=exc.latency_ms,
                             ttft_ms=getattr(exc, "ttft_ms", None))
        except ExecutionError as exc:
            self._fail_locked(sess, exc)
        except Exception:  # noqa: BLE001 - 任何未知异常都必须 fail-closed
            self._fail_model(sess, "model_internal_error")

    def _on_model_cancelled(self, sess: SessionState) -> None:
        """模型流被取消：终态恰一次（interrupt 已落则 no-op），不产生任何执行事实。"""
        with sess.lock:
            if sess.state == _TERMINAL:
                return
            sess.halt.set()
            try:
                self._terminate_locked(sess, "interrupted")
            except ExecutionError as exc:
                self._fail_locked(sess, exc)

    def _run_turn_legacy(self, sess: SessionState, message_id: str) -> None:
        """合成事实路径：仅用于生命周期 / AEP 回归测试（runner=None，非生产）。"""
        steps = int(self.config.turn_steps)
        step_ms = int(self.config.turn_step_ms)
        for index in range(steps):
            if sess.halt.wait(step_ms / 1000.0):
                return
            with sess.lock:
                if sess.halt.is_set() or sess.state == _TERMINAL:
                    return
                if sess.active_message_id != message_id:
                    return
                try:
                    self._maybe_renew_locked(sess)
                    result = self.port.append(Envelope(
                        aggregate_id=sess.session_id,
                        type="part.text.delta",
                        data={"message_id": message_id, "step": index, "text": f"step-{index}"},
                        fencing_token=sess.fencing_token,
                        correlation_id=message_id,
                        expected_seq=sess.expected_next_seq,
                    ))
                except ExecutionError as exc:
                    self._fail_locked(sess, exc)
                    return
                sess.expected_next_seq = None
                self._apply_append(sess, result)
                self._project_part(sess, result, index)
        self._finish_turn(sess, message_id)

    # ------------------------------------------------------- model execution
    def _run_turn_model(self, sess: SessionState, message_id: str) -> None:
        status = self.runner.status() if hasattr(self.runner, "status") else {}
        blocked = status.get("blocked_reason")
        if blocked:
            self._fail_model(sess, str(blocked))
            return

        messages = self._model_messages(sess)
        # 硬门：本轮用户文本无工具意图 ⇒ 不向模型提供工具（tools=None）。
        tool_intent = has_tool_intent(self._turn_user_text(sess, message_id))
        tools = TOOL_SPECS if tool_intent else None
        max_tool_rounds = max(1, int(getattr(self.config, "max_tool_rounds",
                                             DEFAULT_MAX_TOOL_ROUNDS)))
        max_model_calls = max(1, int(getattr(self.config, "max_model_calls",
                                             DEFAULT_MAX_MODEL_CALLS)))
        tool_rounds = 0
        model_calls = 0
        # 幂等：同一 turn 内重复 tool_call_id 不重复执行（复用缓存结果）。
        tool_cache: dict[str, dict] = {}

        while True:
            if self._turn_cancelled(sess, message_id):
                return
            if model_calls >= max_model_calls:
                self._fail_model(sess, TOOL_ROUND_LIMIT_CODE)
                return
            with sess.lock:
                self._maybe_renew_locked(sess)
            response = self.runner.chat(messages, tools=tools, cancel=sess.cancel_event)
            model_calls += 1
            if self._turn_cancelled(sess, message_id):
                return
            # 超限判定在追加事实之前：宁可显式失败，也不落一条「有 tool_calls 但无
            # 对应 tool.result」的悬空 assistant（防静默截断）。
            if response.tool_calls and (tool_rounds + 1 > max_tool_rounds or
                                        model_calls >= max_model_calls):
                self._fail_model(sess, TOOL_ROUND_LIMIT_CODE)
                return
            with sess.lock:
                self._maybe_renew_locked(sess)
            appended = self._append_assistant(sess, message_id, response,
                                              tool_intent=tool_intent)
            if appended is None:
                return
            assistant_mid, assistant_event_id = appended
            messages = messages + self._assistant_model_message(response)
            if not response.tool_calls:
                break
            # 一轮可含 N 个 tool_calls：按返回顺序逐个执行、按同序追加事实。
            tool_rounds += 1
            for tool_call in response.tool_calls:
                if self._turn_cancelled(sess, message_id):
                    return
                call_id = tool_call["tool_call_id"]
                if call_id in tool_cache:
                    result = dict(tool_cache[call_id])
                else:
                    result = dispatch_tool(tool_call["name"], tool_call["arguments"])
                    tool_cache[call_id] = dict(result)
                if not self._append_tool(sess, message_id, assistant_mid,
                                         assistant_event_id, tool_call, result):
                    return
                messages.append({
                    "role": "tool",
                    "tool_call_id": call_id,
                    "content": json.dumps(
                        {"ok": result.get("ok"), "content": result.get("content"),
                         "error_code": result.get("error_code")},
                        ensure_ascii=False),
                })
        with sess.lock:
            if self._turn_cancelled_locked(sess, message_id):
                return
            self._finish_turn(sess, message_id)

    def _model_messages(self, sess: SessionState) -> list[dict]:
        with sess.lock:
            items: list[dict] = []
            for node in sess.messages:
                if node.role == "user":
                    text = ""
                    for part in node.parts:
                        if part.get("type") == "text":
                            text = str((part.get("data") or {}).get("text") or "")
                            break
                    items.append({"role": "user", "content": text})
            return items

    def _turn_user_text(self, sess: SessionState, message_id: str) -> str:
        """本轮 user 文本拼接（仅当前 turn 的 user 消息；用于工具意图判定）。"""
        with sess.lock:
            for node in sess.messages:
                if node.role != "user" or node.message_id != message_id:
                    continue
                texts = [str((part.get("data") or {}).get("text") or "")
                         for part in node.parts if part.get("type") == "text"]
                return "\n".join(text for text in texts if text)
        return ""

    @staticmethod
    def _assistant_model_message(response) -> list[dict]:
        message: dict = {"role": "assistant", "content": response.text or ""}
        if response.tool_calls:
            message["tool_calls"] = [
                {"id": call["tool_call_id"], "type": "function",
                 "function": {"name": call["name"], "arguments": call["arguments"]}}
                for call in response.tool_calls
            ]
        return [message]

    def _turn_cancelled(self, sess: SessionState, message_id: str) -> bool:
        with sess.lock:
            return self._turn_cancelled_locked(sess, message_id)

    @staticmethod
    def _turn_cancelled_locked(sess: SessionState, message_id: str) -> bool:
        return sess.halt.is_set() or sess.state == _TERMINAL or \
            sess.active_message_id != message_id

    def _append_assistant(self, sess: SessionState, message_id: str, response,
                          *, tool_intent: bool = False) -> tuple[str, str] | None:
        with sess.lock:
            if self._turn_cancelled_locked(sess, message_id):
                return None
            # 每轮模型响应是一条独立的 assistant 消息（tool 轮 + 最终轮各自成条）。
            assistant_mid = new_message_id()
            result = self.port.append(Envelope(
                aggregate_id=sess.session_id,
                type="message.assistant",
                data={
                    "message_id": assistant_mid,
                    "role": "assistant",
                    "created_at_ms": self.port.now_ms(),
                    "text": response.text or "",
                    "model": response.model,
                    "usage": dict(response.usage),
                    "latency_ms": int(response.latency_ms),
                    "http_status": int(response.http_status),
                    "tool_calls": [dict(call) for call in response.tool_calls],
                    "tool_intent": bool(tool_intent),
                    # 流式元数据（事件粒度不变：仍是一条 assistant + 一条 part.text）。
                    "ttft_ms": int(getattr(response, "ttft_ms", 0) or 0),
                    "stream": bool(getattr(response, "stream", False)),
                    "chunks": int(getattr(response, "chunks", 0) or 0),
                },
                fencing_token=sess.fencing_token,
                correlation_id=message_id,
                expected_seq=sess.expected_next_seq,
            ))
            sess.expected_next_seq = None
            self._apply_append(sess, result)
            self._counters["model_calls_total"] += 1
            self._counters["model_tokens_prompt"] += int(response.usage.get("prompt_tokens", 0))
            self._counters["model_tokens_completion"] += int(
                response.usage.get("completion_tokens", 0))
            sess.assistant_message_id = assistant_mid
            sess.messages.append(MessageNode(
                message_id=assistant_mid, role="assistant", seq=result.seq,
                created_at_ms=result.appended_at_ms))
            if response.text:
                try:
                    part_result = self.port.append(Envelope(
                        aggregate_id=sess.session_id,
                        type="part.text",
                        data={"message_id": assistant_mid, "part_id": new_part_id(),
                              "type": "text", "text": response.text},
                        fencing_token=sess.fencing_token,
                        correlation_id=message_id,
                        expected_seq=sess.expected_next_seq,
                    ))
                except ExecutionError as exc:
                    self._fail_locked(sess, exc)
                    return None
                sess.expected_next_seq = None
                self._apply_append(sess, part_result)
                for node in sess.messages:
                    if node.message_id == assistant_mid:
                        node.parts.append({"part_id": new_part_id(), "type": "text",
                                           "data": {"text": response.text}})
                        break
            return assistant_mid, result.event_id

    def _append_tool(self, sess: SessionState, message_id: str, assistant_mid: str,
                     assistant_event_id: str, tool_call: dict, result: dict) -> bool:
        with sess.lock:
            if self._turn_cancelled_locked(sess, message_id):
                return False
            try:
                call_result = self.port.append(Envelope(
                    aggregate_id=sess.session_id,
                    type="tool.call",
                    data={"message_id": assistant_mid,
                          "tool_call_id": tool_call["tool_call_id"],
                          "name": tool_call["name"],
                          "arguments": tool_call["arguments"]},
                    fencing_token=sess.fencing_token,
                    causation_id=assistant_event_id,
                    correlation_id=message_id,
                    expected_seq=sess.expected_next_seq,
                ))
                sess.expected_next_seq = None
                self._apply_append(sess, call_result)
                result_result = self.port.append(Envelope(
                    aggregate_id=sess.session_id,
                    type="tool.result",
                    data={"message_id": assistant_mid,
                          "tool_call_id": tool_call["tool_call_id"],
                          "name": tool_call["name"],
                          "ok": bool(result.get("ok")),
                          "content": result.get("content"),
                          "error_code": result.get("error_code")},
                    fencing_token=sess.fencing_token,
                    causation_id=call_result.event_id,
                    correlation_id=message_id,
                    expected_seq=sess.expected_next_seq,
                ))
            except ExecutionError as exc:
                self._fail_locked(sess, exc)
                return False
            sess.expected_next_seq = None
            self._apply_append(sess, result_result)
            return True

    def _fail_model(self, sess: SessionState, error_code: str, *,
                    http_status: int | None = None, latency_ms: int | None = None,
                    ttft_ms: int | None = None) -> None:
        with sess.lock:
            if sess.state == _TERMINAL:
                return
            sess.last_error = error_code
            self._counters["model_failures_total"] += 1
            details = None
            if http_status is not None or latency_ms is not None or ttft_ms is not None:
                details = {"http_status": http_status, "latency_ms": latency_ms}
                if ttft_ms is not None:
                    details["ttft_ms"] = int(ttft_ms)
            try:
                self._terminate_locked(sess, "failed", error_code=error_code,
                                       error_details=details)
            except ExecutionError as exc:
                self._fail_locked(sess, exc)

    def _project_part(self, sess: SessionState, result, index: int) -> None:
        if sess.assistant_message_id is None:
            sess.assistant_message_id = new_message_id()
            sess.messages.append(MessageNode(
                message_id=sess.assistant_message_id, role="assistant",
                seq=result.seq, created_at_ms=result.appended_at_ms))
        for node in sess.messages:
            if node.message_id == sess.assistant_message_id:
                node.parts.append({"part_id": new_part_id(), "type": "text",
                                   "data": {"text": f"step-{index}", "step": index}})
                break

    def _finish_turn(self, sess: SessionState, message_id: str) -> None:
        with sess.lock:
            if sess.halt.is_set() or sess.state == _TERMINAL:
                return
            if sess.pending:
                nxt = sess.pending.pop(0)
                sess.active_message_id = nxt["message_id"]
                sess.assistant_message_id = None
                self._start_worker(sess, sess.active_message_id)
                return
            try:
                self._terminate_locked(sess, "completed")
            except ExecutionError as exc:
                self._fail_locked(sess, exc)

    def _fail_locked(self, sess: SessionState, exc: ExecutionError) -> None:
        sess.last_error = f"{exc.code}: {exc.message}"
        sess.halt.set()
        try:
            self._terminate_locked(sess, "failed")
        except Exception as secondary:  # pragma: no cover - 事件面同时故障
            print(f"[exec] terminal(failed) 写入失败 session={sess.session_id}: {secondary}",
                  file=sys.stderr, flush=True)

    def _terminate_locked(self, sess: SessionState, reason: str,
                          interrupt_id: str | None = None,
                          error_code: str | None = None,
                          error_details: dict | None = None) -> None:
        if sess.state == _TERMINAL:
            return
        sess.halt.set()
        result = self.port.request_terminal(
            session_id=sess.session_id,
            fencing_token=sess.fencing_token,
            reason=reason,
            interrupt_id=interrupt_id,
            final_message_id=sess.active_message_id,
            error_code=error_code,
            error_details=error_details,
        )
        sess.state = _TERMINAL
        sess.version += 1
        sess.seq = int(result.seq)
        sess.terminal_reason = reason
        sess.terminal_event_id = result.event_id
        sess.updated_at_ms = int(result.appended_at_ms)
        sess.active_message_id = None
        sess.pending.clear()
        if self.pool is not None:
            self.pool.mark_state(sess.session_id, _TERMINAL)

    # ------------------------------------------------------------- interrupt
    def interrupt(self, session_id: str, body: Any) -> tuple[int, dict]:
        sess = self._get(session_id)
        if body is None:
            body = {}
        if not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object", session_id)
        raw_iid = body.get("interrupt_id")
        if raw_iid is None:
            interrupt_id = new_interrupt_id()
        elif isinstance(raw_iid, str) and INTERRUPT_RE.match(raw_iid):
            interrupt_id = raw_iid
        else:
            raise ExecutionError("EUREKA_BAD_REQUEST", "interrupt_id 格式非法", session_id,
                                 {"field": "interrupt_id"})

        with sess.lock:
            if sess.state in (_IDLE, _TERMINAL):
                accepted_at = self.port.now_ms()
                self._counters["interrupts_total"] += 1
                self._counters["interrupt_noop_total"] += 1
                return 200, {
                    "session_id": session_id,
                    "interrupt_id": interrupt_id,
                    "accepted_at_ms": accepted_at,
                    "state_at_accept": sess.state,
                    "noop": True,
                }
            if self.controller is not None:
                holder = self.controller.lease(sess.session_id)
                if holder is None or holder.fencing_token != sess.fencing_token or \
                        holder.state not in ("active", "draining"):
                    raise ExecutionError(
                        "EUREKA_SHARD_DOWN",
                        "持有 lease 的执行分片不可达（不得静默成功）",
                        session_id,
                        {"holder_shard_id": None if holder is None else holder.shard_id,
                         "expected_token": sess.fencing_token,
                         "actual_token": None if holder is None else holder.fencing_token},
                    )
            sess.cancel_event.set()
            sess.halt.set()
            accepted_at = self.port.now_ms()
            self._terminate_locked(sess, "interrupted", interrupt_id)
            fencing_token = sess.fencing_token
            self._counters["interrupts_total"] += 1
            result = {
                "session_id": session_id,
                "interrupt_id": interrupt_id,
                "accepted_at_ms": accepted_at,
                "state_at_accept": _BUSY,
                "fencing_token": int(fencing_token),
                "terminal_pending": True,
            }
        self._join_worker(sess)
        return 202, result

    def _join_worker(self, sess: SessionState, timeout_s: float | None = None) -> None:
        worker = sess.worker
        if worker is None or not worker.is_alive() or worker is threading.current_thread():
            return
        if timeout_s is None:
            timeout_s = max(0.0, float(getattr(self.config, "interrupt_join_ms", 500)) / 1000.0)
        worker.join(timeout=timeout_s)

    # ------------------------------------------------------------------ read
    def state(self, session_id: str) -> dict:
        sess = self._get(session_id)
        with sess.lock:
            return sess.frame()

    def list_sessions(self, cursor: str | None, limit: int, state_filter: str | None) -> dict:
        if limit < 1 or limit > 200:
            raise ExecutionError("EUREKA_BAD_REQUEST", "limit 必须在 1..200", details={"field": "limit"})
        if state_filter is not None and state_filter not in (_IDLE, _BUSY, _TERMINAL):
            raise ExecutionError("EUREKA_BAD_REQUEST", "state 过滤值非法", details={"field": "state"})
        with self._lock:
            rows = [sess.list_row() for sess in self._sessions.values()]
        if state_filter is not None:
            rows = [row for row in rows if row["state"] == state_filter]
        rows.sort(key=lambda row: (-int(row["created_at_ms"]), row["session_id"]))
        if cursor:
            try:
                cts_raw, csid = cursor.split(":", 1)
                cts = int(cts_raw)
            except Exception as exc:
                raise ExecutionError("EUREKA_BAD_REQUEST", "cursor 非法", details={"field": "cursor"}) from exc
            rows = [row for row in rows
                    if int(row["created_at_ms"]) < cts or
                    (int(row["created_at_ms"]) == cts and row["session_id"] > csid)]
        page = rows[:limit]
        next_cursor = None
        if len(rows) > limit and page:
            last = page[-1]
            next_cursor = f"{int(last['created_at_ms'])}:{last['session_id']}"
        return {"sessions": page, "next_cursor": next_cursor}

    def messages(self, session_id: str, after_seq: int, limit: int) -> dict:
        if limit < 1 or limit > 200:
            raise ExecutionError("EUREKA_BAD_REQUEST", "limit 必须在 1..200", details={"field": "limit"})
        sess = self._get(session_id)
        with sess.lock:
            nodes = [node for node in sess.messages if int(node.seq) > int(after_seq)]
            nodes.sort(key=lambda node: int(node.seq))
            page = nodes[:limit]
            next_cursor = str(int(page[-1].seq)) if len(nodes) > limit and page else None
            return {
                "session_id": session_id,
                "messages": [node.to_dict() for node in page],
                "next_cursor": next_cursor,
            }

    def _queue_depth(self) -> int:
        with self._lock:
            return sum(len(sess.pending) for sess in self._sessions.values())

    def healthz(self) -> dict:
        pool_block = self.pool.snapshot()
        port_counters = self.port.counters() if hasattr(self.port, "counters") else {}
        queue_depth = self._queue_depth()
        self._counters["queue_depth_max"] = max(self._counters["queue_depth_max"], queue_depth)
        if self.controller is not None:
            migrations = int(getattr(self.controller, "migrations_total", 0) or 0)
        elif self.pool is not None:
            migrations = int(getattr(self.pool, "migrations_total", 0) or 0)
        else:
            migrations = 0
        lag = port_counters.get("event_append_lag_ms")
        lag_ms = int(lag) if isinstance(lag, int) and not isinstance(lag, bool) else None
        return {
            "ok": True,
            "role": "executor",
            "instance_id": self.config.instance_id,
            "pid": os.getpid(),
            "uptime_ms": int((time.monotonic() - self._started_mono) * 1000),
            "ready": self.ready,
            "now_ms": self.port.now_ms(),
            "pool": pool_block,
            "counters": {
                "events_appended_total": int(port_counters.get("events_appended_total", 0)),
                "queue_depth": int(port_counters.get("queue_depth", queue_depth)),
                "queue_depth_max": max(int(port_counters.get("queue_depth_max", 0)),
                                       int(self._counters["queue_depth_max"])),
                "rejected_total": int(port_counters.get("rejected_total",
                                                        self._counters["rejected_total"])),
                "terminal_total": int(port_counters.get("terminal_total", 0)),
                "events_appended_since_start": int(
                    port_counters.get("events_appended_since_start", 0) or 0),
                "interrupts_total": int(self._counters["interrupts_total"]),
                "lease_acquired_total": int(port_counters.get("lease_acquired_total", 0) or 0),
                "lease_conflicts_total": int(port_counters.get("lease_conflicts_total", 0) or 0),
                "migrations_total": int(migrations),
                "event_append_lag_ms": lag_ms,
                "model_calls_total": int(self._counters["model_calls_total"]),
                "model_tokens_prompt": int(self._counters["model_tokens_prompt"]),
                "model_tokens_completion": int(self._counters["model_tokens_completion"]),
                "model_failures_total": int(self._counters["model_failures_total"]),
            },
            "model": self._model_status(),
            "instance": {
                "offset": self.config.instance_offset,
                "http_port": int(self.config.port),
                "pid": os.getpid(),
            },
        }

    def _model_status(self) -> dict:
        if self.runner is None:
            return {"mode": "legacy", "enabled": False, "credential_present": False,
                    "blocked_reason": "model_runner_not_configured"}
        if hasattr(self.runner, "status"):
            return dict(self.runner.status())
        return {"mode": "active", "enabled": True, "blocked_reason": None}

    def fetch_events(self, *, session_id: str | None = None, after_seq: int = -1,
                     after_event_id: str | None = None, limit: int = 200) -> list[dict]:
        return self.port.fetch_events(session_id=session_id, after_seq=after_seq,
                                      after_event_id=after_event_id, limit=limit)

    def leases(self) -> list:
        return self.port.list_leases()

    # ------------------------------------------------------------ adoption
    def adopt_session(self, body: Any) -> tuple[int, dict]:
        """接手一个已存在的 session（迁移 / 重放置）：从账本重建状态，不重写历史。

        - 若本地已有 → 返回当前帧；
        - 若账本已有 terminal → 直接呈现终态（prompt 由上层返回 409 SESSION_TERMINAL）；
        - 否则 acquire lease（旧 holder 须已 release），按账本 seq 继续。
        """
        if not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object")
        session_id = body.get("session_id")
        if not isinstance(session_id, str) or not SESSION_RE.match(session_id):
            raise ExecutionError("EUREKA_BAD_REQUEST", "session_id 格式非法",
                                 details={"field": "session_id"})
        agent = body.get("agent") or "eureka"
        model = body.get("model") or {"provider": "unknown", "model_id": "unknown"}

        with self._lock:
            existing = self._sessions.get(session_id)
            if existing is not None:
                return 200, existing.creation_frame()

        events = self.port.fetch_events(session_id=session_id, after_seq=-1, limit=5000)
        shard_id = self._placement_for(session_id)
        lease = self._acquire_lease(session_id, shard_id) if shard_id else None
        last = events[-1] if events else None
        terminal = next((row for row in events if row.get("type") == "session.terminal"), None)
        version = sum(1 for row in events if row.get("type") == "message.user") + (1 if terminal else 0)
        now = self.port.now_ms()
        sess = SessionState(
            session_id=session_id,
            agent=str(agent),
            model=model if isinstance(model, dict) else {"provider": "unknown", "model_id": "unknown"},
            metadata={},
            created_at_ms=int(events[0]["appended_at_ms"]) if events else now,
            state="terminal" if terminal else "idle",
            version=int(version),
            seq=int(last["seq"]) if last is not None else -1,
            fencing_token=lease.fencing_token if lease else 1,
            lease_expires_at_ms=lease.expires_at_ms if lease else 0,
            executor_id=lease.executor_id if lease else "",
            shard_id=shard_id or "",
            executor_shard_id=(shard_id or None) if lease else None,
            executor_pid=os.getpid() if lease else None,
            terminal_reason=(terminal["data"].get("reason") if terminal else None),
            terminal_event_id=(terminal["event_id"] if terminal else None),
            updated_at_ms=int(last["appended_at_ms"]) if last is not None else now,
        )
        for row in events:
            if row.get("type") == "message.user":
                data = row.get("data") or {}
                sess.messages.append(MessageNode(
                    message_id=data.get("message_id") or "", role="user",
                    seq=int(row["seq"]), created_at_ms=int(row["appended_at_ms"]),
                    parts=[{"part_id": new_part_id(), "type": "text",
                            "data": {"text": data.get("text")}}],
                ))
        with self._lock:
            self._sessions[session_id] = sess
        if self.pool is not None and shard_id:
            self.pool.bind_session(session_id, shard_id, sess.state)
        return 200, sess.creation_frame()

    # ---------------------------------------------------------------- control
    def note_handoff(self, session_id: str, lease, next_expected_seq: int) -> None:
        sess = self._get(session_id)
        with sess.lock:
            sess.fencing_token = int(lease.fencing_token)
            sess.executor_id = lease.executor_id
            sess.shard_id = lease.shard_id
            sess.executor_shard_id = lease.shard_id
            sess.expected_next_seq = int(next_expected_seq)
            sess.updated_at_ms = self.port.now_ms()
            if self.pool is not None:
                self.pool.migrate_session(session_id, lease.shard_id)

    def note_rollback(self, session_id: str, lease) -> None:
        sess = self._get(session_id)
        with sess.lock:
            sess.fencing_token = int(lease.fencing_token)
            sess.executor_id = lease.executor_id
            sess.shard_id = lease.shard_id
            sess.executor_shard_id = lease.shard_id
            sess.expected_next_seq = None

    def shutdown(self) -> None:
        self._closing = True
        with self._lock:
            sessions = list(self._sessions.values())
        for sess in sessions:
            sess.cancel_event.set()
            sess.halt.set()
        for sess in sessions:
            self._join_worker(sess)
        try:
            self.port.close()
        except Exception:  # pragma: no cover
            pass

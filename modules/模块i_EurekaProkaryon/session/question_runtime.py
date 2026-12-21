"""Prokaryon 原生 question 运行时（EC-7 选择题后端）。

职责（W3 question 运行时）：
- 线程安全的 request registry（request_id -> 等待中的问题）；
- ``ask(context, questions, timeout_s=...)``：登记 → 发射 ``question.v2.asked``（durable）
  → 阻塞等待人类 reply/reject；超时 / 父 halt 取消 → typed error；finally 清理，不泄漏；
- ``reply(request_id, answers)`` / ``reject(request_id)``：由 HTTP 端点线程调用，唤醒等待方；
  重复提交 → typed conflict（不二次唤醒）；
- 每次终局由等待方（turn worker 线程）自己发射 ``question.v2.replied`` /
  ``question.v2.rejected``，避免 HTTP 线程与 worker 争抢会话写锁 / seq。

事件契约（不得改动，见 legacy ``opencode/packages/schema/src/question.ts``）：
- ``question.v2.asked``   data = {id, sessionID, questions, tool?}
- ``question.v2.replied`` data = {sessionID, requestID, answers}
- ``question.v2.rejected``data = {sessionID, requestID, reason?}  # reason = add-only

工具侧 error_code（``builtin_tools._run_question`` 读取 ``exc.error_code``）：
- ``question_rejected`` / ``question_timeout`` / ``question_cancelled`` / ``question_failed``

实现纪律：
- 事件发射经 ``context["service"].emit_question_event(sess, type, data)``（durable append）；
- 默认**无 deadline**（永续等待人类答复）；仅显式 ``timeout_s`` 为正（测试用）时为**代码级
  deadline + 可中断等待**（短轮询，检测 halt / cancel_event）；``EUREKA_QUESTION_TIMEOUT_S``
  不再影响等待（不得静默旁路绝对等待）；
- 任何异常路径 finally 清理 registry。
"""

from __future__ import annotations

import threading
import time
from dataclasses import dataclass, field
from typing import Any

from ids import new_id

# question 默认**无 deadline**（永续等待人类答复）；仅显式 ``timeout_s``（测试用）生效。
# 注意：不再保留 300s 默认常量、不再读 ``EUREKA_QUESTION_TIMEOUT_S``——防止未来误用
# 重新引入时间墙，或经 env 静默旁路「绝对等待」。
_MAX_TIMEOUT_S = 3600.0
# 短轮询步长：上限用于检测 halt/cancel；不占用会话、不睡眠长循环。
_POLL_S = 0.15

# 工具侧 typed error codes（非 HTTP 闭集；由 _run_question 直接消费）。
QUESTION_REJECTED = "question_rejected"
QUESTION_TIMEOUT = "question_timeout"
QUESTION_CANCELLED = "question_cancelled"
QUESTION_FAILED = "question_failed"
# HTTP 端点侧 typed error codes（handler 映射到既有 ExecutionError 闭集）。
QUESTION_BAD_ARGUMENTS = "question_bad_arguments"
QUESTION_NOT_FOUND = "question_not_found"
QUESTION_CONFLICT = "question_conflict"


class QuestionError(Exception):
    """question 运行时的显式错误；``error_code`` 供工具面 / HTTP 端点分类。"""

    def __init__(self, error_code: str, message: str, *,
                 request_id: str | None = None) -> None:
        super().__init__(message)
        self.error_code = str(error_code)
        self.message = str(message)
        self.request_id = request_id


@dataclass
class _Pending:
    request_id: str
    session_id: str
    questions: list[dict]
    event: threading.Event = field(default_factory=threading.Event)
    answers: list[list[str]] | None = None
    answered: bool = False
    rejected: bool = False
    reason: str = "rejected"
    created_mono: float = field(default_factory=time.monotonic)


_REGISTRY_LOCK = threading.Lock()
_PENDING: dict[str, _Pending] = {}


def _resolve_timeout(timeout_s: Any) -> "float | None":
    """解析等待 timeout。

    **仅显式正 ``timeout_s``（测试用）** → 采用（夹到 ``(0, 3600]``）；
    缺省 / 非正 → ``None``（无 deadline，永续等待人类答复）。

    环境变量 ``EUREKA_QUESTION_TIMEOUT_S`` **不再影响** question 等待——绝对等待不得被
    env 静默旁路；生产 ``_run_question`` 不传 ``timeout_s`` → 永续。
    """
    if timeout_s is None:
        return None
    try:
        value = float(timeout_s)
    except (TypeError, ValueError):
        return None
    if value <= 0:
        return None
    return min(value, _MAX_TIMEOUT_S)


def _normalize_questions(questions: Any) -> list[dict]:
    """校验 / 规范化工具参数为事件载荷（只保留契约字段，防任意透传）。"""
    if not isinstance(questions, list) or not questions:
        raise QuestionError(QUESTION_BAD_ARGUMENTS, "questions 必须是非空数组")
    normalized: list[dict] = []
    for item in questions:
        if not isinstance(item, dict):
            raise QuestionError(QUESTION_BAD_ARGUMENTS, "每个 question 必须是 object")
        text = item.get("question")
        if not isinstance(text, str) or not text.strip():
            raise QuestionError(QUESTION_BAD_ARGUMENTS, "每个 question 须含非空 question 字段")
        header = item.get("header")
        options_raw = item.get("options")
        options: list[dict] = []
        if options_raw is not None:
            if not isinstance(options_raw, list):
                raise QuestionError(QUESTION_BAD_ARGUMENTS, "options 必须是数组")
            for option in options_raw:
                if not isinstance(option, dict):
                    raise QuestionError(QUESTION_BAD_ARGUMENTS, "options 项必须是 object")
                label = option.get("label")
                if not isinstance(label, str) or not label:
                    raise QuestionError(QUESTION_BAD_ARGUMENTS, "options[].label 必须是非空字符串")
                entry = {"label": label}
                description = option.get("description")
                if isinstance(description, str):
                    entry["description"] = description
                options.append(entry)
        normalized.append({
            "question": text,
            "header": header if isinstance(header, str) else "",
            "options": options,
            "multiple": bool(item.get("multiple")),
        })
    return normalized


def _validate_answers(answers: Any) -> list[list[str]]:
    if not isinstance(answers, list) or not answers:
        raise QuestionError(QUESTION_BAD_ARGUMENTS, "answers 须为非空 list[list[str]]")
    out: list[list[str]] = []
    for row in answers:
        if not isinstance(row, list):
            raise QuestionError(QUESTION_BAD_ARGUMENTS, "answers 内层须为数组（list[str]）")
        labels: list[str] = []
        for label in row:
            if not isinstance(label, str):
                raise QuestionError(QUESTION_BAD_ARGUMENTS, "answers 标签须为字符串")
            labels.append(label)
        out.append(labels)
    return out


def _emit(service: Any, session: Any, event_type: str, data: dict) -> None:
    """经执行面 durable append 发射 question 事件（不可用时显式失败）。"""
    emitter = getattr(service, "emit_question_event", None)
    if not callable(emitter):
        raise QuestionError(QUESTION_FAILED, "执行面缺少 emit_question_event，无法发射 question 事件")
    try:
        emitter(session, event_type, data)
    except QuestionError:
        raise
    except Exception as exc:  # noqa: BLE001 - 运行期任何失败都收敛为 typed error
        raise QuestionError(QUESTION_FAILED, f"question 事件发射失败: {type(exc).__name__}: {exc}") from exc


def _emit_best_effort(service: Any, session: Any, event_type: str, data: dict) -> None:
    """终局清理路径的事件发射：失败不覆盖已确定的 typed 结果。"""
    try:
        _emit(service, session, event_type, data)
    except Exception:  # noqa: BLE001 - 终局语义已定，发射失败只影响 UI 清理
        pass


def _is_cancelled(session: Any) -> bool:
    if str(getattr(session, "state", "") or "") == "terminal":
        return True
    for name in ("halt", "cancel_event"):
        flag = getattr(session, name, None)
        if flag is not None and getattr(flag, "is_set", None) and flag.is_set():
            return True
    return False


def _emit_suspend_status(service: Any, session: Any, liveness: str,
                         suspend_kind: str | None = None) -> None:
    """模块17 §0.4-8：question 等待 0→1 / 1→0 各发一次 ``session.status``（观测性）。

    执行面 helper 自身 fail-safe（append 失败只 probe）；fake service 无 helper → no-op。
    观测事件不得中断 question 等待主体。
    """
    emitter = getattr(service, "emit_suspend_status", None)
    if not callable(emitter):
        return
    try:
        emitter(session, liveness, suspend_kind)
    except Exception:  # noqa: BLE001 - 观测失败不影响等待主体
        pass


def _wait_begin(session: Any, service: Any = None) -> None:
    """进入 question 等待：在 ``session.lock`` 下维护等待深度 / 起点（无 lock → no-op）。

    执行面安全阀读取这些字段以冻结 V1/V2 预算；fake session（无 ``lock``）保持兼容。
    模块17 §0.4-8：depth 0→1 发一次 ``session.status(busy, liveness=suspended, question)``。
    """
    lock = getattr(session, "lock", None)
    if lock is None:
        return
    entered = False
    try:
        with lock:
            depth = int(getattr(session, "question_waiting_depth", 0) or 0)
            session.question_waiting_depth = depth + 1
            if depth == 0:
                session.question_wait_started_mono = time.monotonic()
                entered = True
        if entered and service is not None:
            _emit_suspend_status(service, session, "suspended", "question")
    except Exception:  # noqa: BLE001 - 记账失败不影响等待主体
        pass


def _wait_end(session: Any, service: Any = None) -> None:
    """退出 question 等待：深度归零时把本段等待秒累计进 ``question_wait_accum_s``。

    模块17 §0.4-8：depth 1→0 发一次 ``session.status(busy, liveness=active)``。
    """
    lock = getattr(session, "lock", None)
    if lock is None:
        return
    ended = False
    try:
        with lock:
            depth = int(getattr(session, "question_waiting_depth", 0) or 0)
            if depth <= 0:
                return
            depth -= 1
            session.question_waiting_depth = depth
            if depth == 0:
                started = float(getattr(session, "question_wait_started_mono", 0.0) or 0.0)
                if started > 0:
                    accum = float(getattr(session, "question_wait_accum_s", 0.0) or 0.0)
                    session.question_wait_accum_s = accum + (time.monotonic() - started)
                session.question_wait_started_mono = 0.0
                ended = True
        if ended and service is not None:
            _emit_suspend_status(service, session, "active")
    except Exception:  # noqa: BLE001 - 记账失败不影响等待主体
        pass


def ask(context: Any, questions: Any, timeout_s: Any = None) -> dict:
    """登记并阻塞等待人类答复。

    Returns:
        ``{"answers": [[label, ...], ...]}``（按题序）。

    Raises:
        QuestionError: ``question_timeout`` / ``question_rejected`` / ``question_cancelled``
        / ``question_failed`` / ``question_bad_arguments``。
    """
    if not isinstance(context, dict):
        raise QuestionError(QUESTION_FAILED, "question 需要执行上下文 context")
    service = context.get("service")
    session = context.get("session")
    if service is None or session is None:
        raise QuestionError(QUESTION_FAILED, "question 上下文缺少 service/session")
    session_id = str(getattr(session, "session_id", "") or "")
    if not session_id:
        raise QuestionError(QUESTION_FAILED, "question 上下文缺少 session_id")

    normalized = _normalize_questions(questions)
    if _is_cancelled(session):
        raise QuestionError(QUESTION_CANCELLED, "question 被取消（会话已中断）")

    timeout = _resolve_timeout(timeout_s)
    request_id = new_id("que_")
    pending = _Pending(request_id=request_id, session_id=session_id, questions=normalized)
    with _REGISTRY_LOCK:
        _PENDING[request_id] = pending
    try:
        asked = {
            "id": request_id,
            "sessionID": session_id,
            "questions": normalized,
        }
        tool = _tool_ref(context)
        if tool is not None:
            asked["tool"] = tool
        _emit(service, session, "question.v2.asked", asked)
        _wait_begin(session, service)
        return _await(service, session, pending, timeout)
    finally:
        _wait_end(session, service)
        with _REGISTRY_LOCK:
            _PENDING.pop(request_id, None)


def _tool_ref(context: dict) -> dict | None:
    """取 tool.callID / messageID（cherry 卡回传按 callID 寻址）。缺失不伪造。"""
    call_id = context.get("tool_call_id")
    if not isinstance(call_id, str) or not call_id:
        return None
    ref: dict[str, str] = {"callID": call_id}
    message_id = context.get("message_id")
    if isinstance(message_id, str) and message_id:
        ref["messageID"] = message_id
    return ref


def _await(service: Any, session: Any, pending: _Pending,
           timeout: "float | None") -> dict:
    deadline = None if timeout is None else time.monotonic() + float(timeout)
    while True:
        if deadline is None:
            # 无 deadline：短轮询答复事件，持续检测 halt / cancel（可中断、不挂长循环）。
            if pending.event.wait(_POLL_S):
                break
        else:
            remaining = deadline - time.monotonic()
            if remaining <= 0:
                # 边界竞态：答复/拒绝恰好随 deadline 到达时优先采纳（不丢人类答案）。
                if pending.event.is_set():
                    break
                _emit_best_effort(service, session, "question.v2.rejected",
                                  {"sessionID": pending.session_id,
                                   "requestID": pending.request_id, "reason": "timeout"})
                raise QuestionError(QUESTION_TIMEOUT,
                                    f"question 等待人类回复超时（{timeout:.0f}s）",
                                    request_id=pending.request_id)
            if pending.event.wait(min(_POLL_S, remaining)):
                break
        if _is_cancelled(session):
            _emit_best_effort(service, session, "question.v2.rejected",
                              {"sessionID": pending.session_id,
                               "requestID": pending.request_id, "reason": "cancelled"})
            raise QuestionError(QUESTION_CANCELLED, "question 被取消（会话已中断）",
                                request_id=pending.request_id)
    if pending.rejected:
        _emit_best_effort(service, session, "question.v2.rejected",
                          {"sessionID": pending.session_id,
                           "requestID": pending.request_id, "reason": pending.reason})
        raise QuestionError(QUESTION_REJECTED, "The user dismissed this question",
                            request_id=pending.request_id)
    answers = pending.answers if pending.answers is not None else []
    _emit(service, session, "question.v2.replied",
          {"sessionID": pending.session_id,
           "requestID": pending.request_id,
           "answers": answers})
    return {"answers": answers}


def reply(request_id: str, answers: Any) -> str:
    """答复挂起中的 question（HTTP 端点调用）。返回所属 session_id。"""
    rid = str(request_id or "")
    if not rid:
        raise QuestionError(QUESTION_BAD_ARGUMENTS, "request_id 不能为空")
    validated = _validate_answers(answers)
    with _REGISTRY_LOCK:
        pending = _PENDING.get(rid)
        if pending is None:
            raise QuestionError(QUESTION_NOT_FOUND, "question 请求不存在或已结束",
                                request_id=rid)
        if pending.rejected or pending.answered:
            raise QuestionError(QUESTION_CONFLICT, "question 请求已答复/已拒绝",
                                request_id=rid)
        pending.answers = validated
        pending.answered = True
        pending.event.set()
        return pending.session_id


def reject(request_id: str, reason: str = "rejected") -> str:
    """拒绝挂起中的 question（HTTP 端点调用）。返回所属 session_id。"""
    rid = str(request_id or "")
    if not rid:
        raise QuestionError(QUESTION_BAD_ARGUMENTS, "request_id 不能为空")
    with _REGISTRY_LOCK:
        pending = _PENDING.get(rid)
        if pending is None:
            raise QuestionError(QUESTION_NOT_FOUND, "question 请求不存在或已结束",
                                request_id=rid)
        if pending.rejected or pending.answered:
            raise QuestionError(QUESTION_CONFLICT, "question 请求已答复/已拒绝",
                                request_id=rid)
        pending.rejected = True
        pending.reason = str(reason or "rejected")
        pending.event.set()
        return pending.session_id


def pending_count() -> int:
    """诊断面：当前挂起请求数（测试 / 观测用）。"""
    with _REGISTRY_LOCK:
        return len(_PENDING)


def clear() -> None:
    """测试面：清空 registry（运行期不调用）。"""
    with _REGISTRY_LOCK:
        _PENDING.clear()

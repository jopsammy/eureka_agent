"""A0 执行面核心：session 生命周期 / prompt / interrupt / 状态帧 / 消息投影。

纪律：
- 执行面**只发事实**；`session.terminal` 只经 `EventPort.request_terminal`（生命周期写入器）
  请求落账，执行面不直接写该 type，也不判定闭合。
- 未持有 lease / token 过期 → 显式失败（409），不静默。
- interrupt 的 `accepted_at_ms` 在受理时、持 session 写锁内记录；写锁与执行事实 append 互斥，
  因此 t0 之后不会再有既有执行事件（terminal 由写入器追加，是唯一允许的后续事件）。
"""

from __future__ import annotations

import concurrent.futures
import contextvars
import hashlib
import inspect
import json
import os
import re
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Any

from agent_registry import AgentRegistry
from builtin_tools import (ALLOWED_TOOL_NAMES, CURRENT_REPO_ROOT, TOOL_SPECS,
                           await_child_terminal, dispatch_tool)
from errors import AgentRegistryError, ExecutionError
from event_port import Envelope, EventPort
from ids import (INTERRUPT_RE, MESSAGE_RE, SESSION_RE, new_compaction_operation_id,
                 new_interrupt_id, new_message_id, new_part_id, new_session_id)
from model_runner import (ModelBlockedError, ModelCallError, ModelCancelled,
                          ProviderContractError)
from prompt_assembly import (_repo_root, _workspace_root, build_system_text,
                             is_local_chat_agent)
from tool_intent import has_tool_intent, should_provide_tools

# 模块17 anyaforger 公开契约轻量适配（K1a 2026-12-15）：
# 只经公开入口 anyaforger_public（create_provider / build_envelope / canonical_axes）消费，
# 不 import 模块17 私有实现；把核 canonical 四轴帧映射为 session_state_view 1.4.0 `axes`。
_ANYAFORGER_PUBLIC = None
_ANYAFORGER_PROVIDER = None


def _load_anyaforger_public():
    global _ANYAFORGER_PUBLIC
    if _ANYAFORGER_PUBLIC is None:
        # K2 修正：execution.py 在 modules/模块i/session/ 下，需上溯 4 层到工程根（原 3 层只到
        # modules/，单独运行/未预先注入 sys.path 时 import anyaforger_public 失败）。
        repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__)))))
        m17_dir = os.path.join(repo_root, "modules", "模块17_anyaforger-system")
        if m17_dir not in sys.path:
            sys.path.insert(0, m17_dir)
        import anyaforger_public  # noqa: PLC0415
        _ANYAFORGER_PUBLIC = anyaforger_public
    return _ANYAFORGER_PUBLIC


def _get_anyaforger_provider():
    global _ANYAFORGER_PROVIDER
    if _ANYAFORGER_PROVIDER is None:
        pub = _load_anyaforger_public()
        _ANYAFORGER_PROVIDER = pub.create_provider({
            "transport_health_view": None,
            "transport_channel": None,
            "kernel_client": None,
        })
    return _ANYAFORGER_PROVIDER


def build_canonical_axes(frame: dict) -> dict | None:
    """生产调用点：核状态帧 → 模块17 公开契约 → canonical `axes`（session_state_view 1.4.0）。

    `run_id` 跨层语义单源：本帧 `run_id = "rs<run_start_seq>"`（事件 seq 域 run 起点字符串）；
    readmodel/事件层 `run_id` 是整数 run 计数（0/1/2...），`rm_session.run_start_seq` 才是与
    `rs<seq>` 同源的事件 seq 边界。整数 run 计数不得射入 frame `run_id`。
    不可派生 / 公开契约不可用时返回 None（不伪造、不反噬读面）。
    """
    try:
        pub = _load_anyaforger_public()
        provider = _get_anyaforger_provider()
        envelope = provider.build_envelope(frame)
        return pub.canonical_axes(envelope)
    except Exception:  # noqa: BLE001 - 不伪造 axes、不使 /state 崩溃
        return None


def _anyaforger_threshold(key: str):
    """阈值单点读取（K2）：只经 module17 公开入口 anyaforger_public.get_thresholds()。"""
    return _load_anyaforger_public().get_thresholds()[key]


def _anyaforger_decide_frame(frame: dict, *, evidence: dict, now_ms: int,
                             exemptions: list | tuple = ()) -> dict:
    """模块17 policy 生产决策调用点（K2）：核状态帧 → StateEnvelope → provider.decide。

    只经公开入口（provider.build_envelope / provider.decide）；不 import 模块17 私有实现。
    返回 Decision（dict 投影）；调用方按 action/terminal/resumable/evidence 处置，不自造判死。
    """
    provider = _get_anyaforger_provider()
    envelope = provider.build_envelope(frame)
    return dict(provider.decide(
        envelope=envelope,
        evidence=dict(evidence),
        now_ms=int(now_ms),
        exemptions=list(exemptions),
    ))

# f45 P6：会话可直接绑定的内置 agent 名（大小写不敏感）。自定义 agent 以
# ``.eureka/agents/<id>.md`` 为唯一真相源；治理三族/内核内置名不查 registry。
_BUILTIN_SESSION_AGENTS = frozenset(
    {"eureka", "general", "geass", "homura", "gn-004", "local-chat"})

# f45 P6 durable 绑定事件（V6=A：add-only，不新增公开 schema）。
EVENT_AGENT_BOUND = "session.agent.bound"
EVENT_MODEL_SELECTED = "session.model.selected"

_TERMINAL = "terminal"
_IDLE = "idle"
_BUSY = "busy"

# 压缩摘要的固定指令（追加在完整历史之后，作为最后一次 user 输入）。
_COMPACTION_SUMMARY_PROMPT = (
    "你是一个对话压缩器。请把上面的完整对话压缩成一份可供后续继续工作的结构化摘要。\n"
    "必须保留：\n"
    "1. 用户的原始目标、约束与偏好；\n"
    "2. 已做出的关键决定及其理由；\n"
    "3. 具体的文件绝对路径、命令、工具调用与结果；\n"
    "4. 当前进度、未解决问题、风险与下一步。\n"
    "要求：只输出摘要正文；不要输出寒暄、Markdown 代码围栏或“以下是摘要”等前后缀；不得编造事实。"
)

# ---------------------------------------------------------------------------
# 压缩 operation（2026-12-10，事务化生命周期）
# 语义：压缩是**异步、可观测、可取消、可重试、事务性提交**的操作；模型调用期间绝不
# 截断旧上下文；只有 committed ``session.compaction`` 原子落账后才设置 ``sess.compaction``。
# 事件面（truth store）在关闭态只接受新 run opener（``message.user``），故独立
# ``session.compaction`` 无法在 terminal/idle 会话直写（实证：``EUREKA_SESSION_TERMINAL``）；
# 选型 = **carrier run**（隐藏 opener 承载生命周期事件 + terminal 收口），即冻结契约给出的
# “terminal 事务承载 compaction payload”落法。committed 事件仍是单条原子 ``session.compaction``。
# ---------------------------------------------------------------------------
_COMPACTION_DEADLINE_ENV = "EUREKA_COMPACTION_DEADLINE_S"
_COMPACTION_DEADLINE_DEFAULT = 180.0
_COMPACTION_DEADLINE_MIN = 30.0


def _compaction_deadline_s() -> float:
    """内核级压缩 deadline（秒）：默认 180，下限 30；非法/空回退 180。"""
    raw = os.environ.get(_COMPACTION_DEADLINE_ENV)
    if raw is None or not str(raw).strip():
        return _COMPACTION_DEADLINE_DEFAULT
    try:
        value = float(str(raw).strip())
    except (TypeError, ValueError):
        return _COMPACTION_DEADLINE_DEFAULT
    return value if value >= _COMPACTION_DEADLINE_MIN else _COMPACTION_DEADLINE_MIN


# 压缩 operation 生命周期事件类型（durable、additive；committed 沿用旧 ``session.compaction``）。
EVENT_COMPACTION_STARTED = "session.compaction.started"
EVENT_COMPACTION_PREPARED = "session.compaction.prepared"
EVENT_COMPACTION_COMMITTED = "session.compaction"
EVENT_COMPACTION_FAILED = "session.compaction.failed"
EVENT_COMPACTION_CANCELLED = "session.compaction.cancelled"

# 自动强制压缩（CONTRACT A2/A3）：同一 turn 自动压缩尝试上限。
MAX_AUTO_COMPACTION_PER_TURN = 2


def _positive_int_value(value: Any) -> int | None:
    """仅合法正整数（排除 bool / 非 int / <=0）→ int，否则 None。"""
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        return None
    return int(value)


def _latest_prompt_tokens_from_events(events: list[dict]) -> int | None:
    """从 durable 账本回溯最近一次合法 ``message.assistant.data.usage.prompt_tokens``。

    CONTRACT A3（2026-12-18 第二轮独立复核补）：只采信最新已提交 ``session.compaction``
    边界（其 ``upto_seq`` 之后）的 assistant usage；压缩前旧 usage 不得在 adopt / 重载 /
    rewind 后复活。无 committed compaction 时保持原有行为（最新合法 usage）。
    兼容无 ``seq`` 的旧测试夹具：有 compaction 时按「最新 committed 事件之后」的列表顺序
    取行，若行带合法 int ``seq`` 则再跳过 ``seq <= upto_seq`` 的旧 usage。
    """
    last_compaction_index = -1
    compaction_upto: int | None = None
    for index, row in enumerate(events):
        if row.get("type") != EVENT_COMPACTION_COMMITTED:
            continue
        data = row.get("data")
        if not isinstance(data, dict):
            continue
        summary = data.get("summary")
        upto = data.get("upto_seq")
        if not isinstance(summary, str) or not summary:
            continue
        if isinstance(upto, bool) or not isinstance(upto, int):
            continue
        last_compaction_index = index
        compaction_upto = int(upto)
    start = last_compaction_index + 1 if last_compaction_index >= 0 else 0
    for row in reversed(events[start:]):
        if row.get("type") != "message.assistant":
            continue
        if compaction_upto is not None:
            seq = row.get("seq")
            if isinstance(seq, int) and not isinstance(seq, bool) and \
                    int(seq) <= compaction_upto:
                continue
        data = row.get("data")
        if not isinstance(data, dict):
            continue
        usage = data.get("usage")
        if not isinstance(usage, dict):
            continue
        value = _positive_int_value(usage.get("prompt_tokens"))
        if value is not None:
            return value
    return None


def _error_code(exc: BaseException, default: str) -> str:
    """取异常的类型化错误码（有非空 ``code`` 用之，否则回退 default）。"""
    code = getattr(exc, "code", None)
    return str(code) if isinstance(code, str) and code else default


def _compaction_operation_view(sess) -> dict | None:
    """当前内存压缩 operation 的只读形状（GET / POST 202 共用）。

    保守 fallback（2026-12-11）：当 ``compaction_state is None`` 但会话已有 applied
    ``sess.compaction``（如 fork 子会话合成摘要、旧历史无 lifecycle 事件）时，合成
    ``state="succeeded"`` 视图，使 GUI 摘要块可渲染 / 可经 ``cmp_<op>`` fork。正常会话
    （有 lifecycle → state 非 None）走原有路径，语义不变。
    """
    state = getattr(sess, "compaction_state", None)
    if state is None:
        applied = getattr(sess, "compaction", None)
        if not isinstance(applied, dict):
            return None
        summary = applied.get("summary")
        upto = applied.get("upto_seq")
        if not isinstance(summary, str) or not summary:
            return None
        if isinstance(upto, bool) or not isinstance(upto, int):
            return None
        operation_id = applied.get("operation_id")
        return {
            "operation_id": operation_id if isinstance(operation_id, str) and operation_id else None,
            "state": "succeeded",
            "phase": None,
            "started_at_ms": 0,
            "updated_at_ms": int(getattr(sess, "updated_at_ms", 0) or 0),
            "upto_seq": int(upto),
            "summary": summary,
            "error": None,
            "can_cancel": False,
            "initiator": getattr(sess, "compaction_initiator", "agent") or "agent",
        }
    upto = getattr(sess, "compaction_upto_seq", None)
    error = getattr(sess, "compaction_error", None)
    return {
        "operation_id": getattr(sess, "compaction_operation_id", None),
        "state": state,
        "phase": getattr(sess, "compaction_phase", None),
        "started_at_ms": int(getattr(sess, "compaction_started_at_ms", 0) or 0),
        "updated_at_ms": int(getattr(sess, "compaction_updated_at_ms", 0) or 0),
        "upto_seq": int(upto) if isinstance(upto, int) and not isinstance(upto, bool) else -1,
        "summary": getattr(sess, "compaction_summary", None),
        "error": dict(error) if isinstance(error, dict) else None,
        "can_cancel": bool(state == "compacting"),
        "initiator": getattr(sess, "compaction_initiator", "agent") or "agent",
    }


def _is_child_session(sess) -> bool:
    """子会话判定：``parent_id`` 非空，或 ``metadata.task_depth > 0``。"""
    if str(getattr(sess, "parent_id", "") or ""):
        return True
    metadata = getattr(sess, "metadata", None)
    if isinstance(metadata, dict):
        try:
            if int(metadata.get("task_depth", 0) or 0) > 0:
                return True
        except (TypeError, ValueError):
            return False
    return False


def _strip_question_for_child(sess, tools):
    """子会话剔除 ``question`` tool spec（为空返回 ``None``）；根会话原样返回。

    需求：question 是第一等交互手段，**仅根会话**可见；子会话模型侧不应看到该工具
    （不是调用时拒绝）。根会话返回原对象（保持 ``tools is TOOL_SPECS`` 的既有断言）。
    """
    if tools is None or not _is_child_session(sess):
        return tools
    filtered = [spec for spec in tools
                if (spec.get("function") or {}).get("name") != "question"]
    return filtered or None


# ---- MCP 工具注入（K2）：hub 可用才追加；不可用/超时 → 本轮无 MCP，不阻断对话 ----
# Wave B：工具面按 session.agent 过滤（hub `/tools?agent=`），缓存必须按 agent 隔离，
# 否则不同 agent 之间会串味。
_MCP_SPEC_CACHE: dict = {}
_MCP_SPEC_LOCK = threading.Lock()
_MCP_SPEC_TTL_S = 5.0
_MCP_HUB_ENV = "EUREKA_MCP_HUB_URL"


def _mcp_tool_specs_for_turn(agent: str | None = None) -> list[dict]:
    """从 hub ``/tools?agent=`` 取当前 agent 可见的工具 spec（短超时 + 短 TTL 缓存）。

    hub 不可用 / 超时 / 非法响应 → 返回空列表（本轮不追加，不阻断对话）。
    缓存 key = (hub_url, agent)；缺省 agent（None/空）不串到显式列表服务器。
    """
    hub_url = (os.environ.get(_MCP_HUB_ENV) or "").strip()
    if not hub_url:
        return []
    agent_key = agent.strip() if isinstance(agent, str) and agent.strip() else ""
    cache_key = (hub_url, agent_key)
    now = time.monotonic()
    with _MCP_SPEC_LOCK:
        cached = _MCP_SPEC_CACHE.get(cache_key)
        if cached and now < cached["expires"]:
            return list(cached["specs"])
    specs: list[dict] = []
    try:
        import urllib.parse
        import urllib.request
        url = hub_url.rstrip("/") + "/tools"
        if agent_key:
            url += "?agent=" + urllib.parse.quote(agent_key, safe="")
        request = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(request, timeout=0.5) as response:
            payload = json.loads(response.read().decode("utf-8") or "{}")
        raw_tools = payload.get("tools") if isinstance(payload, dict) else None
        for item in raw_tools or []:
            if not isinstance(item, dict):
                continue
            name = item.get("name")
            if not isinstance(name, str) or not name:
                continue
            parameters = item.get("inputSchema")
            if not isinstance(parameters, dict) or parameters.get("type") != "object":
                parameters = {"type": "object", "properties": {}}
            description = item.get("description") or ""
            server = item.get("server") or ""
            specs.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": f"[MCP:{server}] {description}",
                    "parameters": parameters,
                },
            })
    except Exception:  # noqa: BLE001 - hub 不可用不得阻断对话
        specs = []
    with _MCP_SPEC_LOCK:
        _MCP_SPEC_CACHE[cache_key] = {
            "expires": now + _MCP_SPEC_TTL_S,
            "specs": specs,
        }
    return list(specs)


def _append_mcp_tool_specs(tools, agent: str | None = None):
    """tools 非 None 时追加 MCP specs；无 MCP 时原样返回（保持对象身份）。"""
    if tools is None:
        return None
    mcp_specs = _mcp_tool_specs_for_turn(agent)
    if not mcp_specs:
        return tools
    return list(tools) + mcp_specs


def _turn_system_and_tools(sess, config, user_text, *, system_builder=None):
    """单轮 system / tools 注入决策（纯逻辑，便于单测）。

    ``local-chat`` 纯对话旁路：**不装配 system**（不调用 ``build_system_text``）且
    **强制 tools=None**（不下发任何工具 schema）；其余 agent 行为逐字不变。
    子会话不暴露 ``question``（从 tools 中剔除 spec；为空则 None）。
    MCP 工具仅在 hub 可用时追加（hub 不可用 → 本轮无 MCP，不阻断对话）。
    """
    if is_local_chat_agent(getattr(sess, "agent", "") or ""):
        return None, None
    builder = system_builder or build_system_text
    system_text = builder(sess, config)
    tools = TOOL_SPECS if should_provide_tools(user_text) else None
    tools = _strip_question_for_child(sess, tools)
    tools = _append_mcp_tool_specs(tools, getattr(sess, "agent", None))
    return system_text, tools


def _emit_kernel_recv_timing(session_id: str, recv_epoch_ms: float,
                             own_ms: float, status: int) -> None:
    """F702 面-E F2（additive-only）：kernel-recv 逐跳观测（abort 真落点）。

    与 `session/router.py:interrupt` 的既有打点**完全同格式**，供 child-stop 八段采集。
    shard 为独立 OS 子进程（`aep/pool.py`），其 stderr 被排空丢弃 ⇒ 额外在测试隔离实例
    （truth_db 命中 `runtime/instances/dev-`）追加到同目录 `kernel_recv_timing.log`；
    生产路径（非测试实例）行为 = 仅 stderr。纯观测：不改返回值/控制流，异常全部吞掉。
    """
    try:
        line = (
            "[eureka-timing] hop=kernel-recv sid=%s recv_epoch_ms=%.3f "
            "own_ms=%.3f status=%d" % (
                session_id, float(recv_epoch_ms), float(own_ms), int(status))
        )
        try:
            print(line, file=sys.stderr, flush=True)
        except Exception:  # noqa: BLE001 —— 观测面异常不影响中断
            pass
        try:
            tdb = os.environ.get("EUREKA_TRUTH_DB") or ""
            norm = tdb.replace("\\", "/").lower()
            if "/runtime/instances/dev-" in norm:
                sink = os.path.join(os.path.dirname(tdb), "kernel_recv_timing.log")
                with open(sink, "a", encoding="utf-8") as fh:
                    fh.write(line + "\n")
        except Exception:  # noqa: BLE001 —— 落盘失败不影响中断
            pass
    except Exception:  # noqa: BLE001 —— 观测面异常不影响中断
        pass

# R15 W1-E12：过期 lease 回收（独立于 interrupt 的路径；不改 fencing 语义）。
# 回收事实落到既有 event 类型 `session.status`（add-only 字段 reason），不新增事件类型、
# 不改 `TERMINAL_REASONS` 冻结契约。扫描上限 = 有界（不做全表无界循环）。
LEASE_RECLAIM_REASON = "lease_expired"
DEFAULT_LEASE_RECLAIM_SCAN_LIMIT = 256
# 模块17 §六-4（never-orphan）：启动孤儿对账有界扫描上限（不建全表无界循环）。
DEFAULT_ORPHAN_SCAN_LIMIT = 256
# 模块17 §三 P3 / §九 INV-4（resume-not-redo）：中断(可续)会话的续跑入口 + requeue 消费者。
# 「不重来铁律」= 同一 session / 同一子会话（task_id）续跑：新代 run 从账本断点 seq 续，
# 旧代 fencing token 作废（superseded），**不重投已完成副作用**（续跑 prompt 明示）。
ENV_AUTO_RESUME_INTERRUPTED = "EUREKA_AUTO_RESUME_INTERRUPTED"
ENV_RESUME_DRAIN_INTERVAL_MS = "EUREKA_RESUME_DRAIN_INTERVAL_MS"
ENV_RESUME_DRAIN_BATCH = "EUREKA_RESUME_DRAIN_BATCH"
ENV_RESUME_MAX_CONCURRENT = "EUREKA_RESUME_MAX_CONCURRENT"
ENV_RESUME_MAX_ATTEMPTS = "EUREKA_RESUME_MAX_ATTEMPTS"
DEFAULT_AUTO_RESUME_INTERRUPTED = True
DEFAULT_RESUME_DRAIN_INTERVAL_MS = 5000
DEFAULT_RESUME_DRAIN_BATCH = 1
DEFAULT_RESUME_MAX_CONCURRENT = 2
DEFAULT_RESUME_MAX_ATTEMPTS = 2
# 续跑指令（根起搏 / 子会话续推共用）：显式「不重来、不重投副作用」。
TASK_RESUME_PROMPT = (
    "[续跑] 上一次运行因传输/进程中断（中断(可续)）而停止。请基于已有对话历史与工具结果，"
    "从断点继续推进：不要重复已完成的步骤与副作用，不要从头重来；只做尚未完成的部分，"
    "并在完成后正常收尾。"
)
# Phase0 K2：读路径回收开关（默认关 = 读只观察、无副作用；回收只走独立扫描）。
# 置 1 仅作回退对照（恢复「读触发回收」旧语义），不恢复持锁网络（K1 已解耦）。
ENV_RECLAIM_ON_READ = "EUREKA_RECLAIM_ON_READ"

# F701-a：turn 级租约心跳的续租 margin / 失败容忍。
# 不变式（承重）：心跳间隔必须 **严格小于** margin（本实现留 2x 抖动余量 ⇒ interval ≤ margin/2），
# 否则 beat 只落在到期时刻，`renew` 因 `expires_at_ms <= now` 必 `EUREKA_FENCING_STALE`，
# 心跳永久停跳。默认 TTL=30000ms ⇒ interval=2.5s（旧 ttl/3=10s 会失效）。
LEASE_RENEW_MARGIN_MS = 5000
LEASE_HEARTBEAT_MAX_CONSECUTIVE_FAILURES = 3
# 第四轮（B3 红队）：续租容错窗内的退避重试。
# 默认 margin=5s / interval=2.5s ⇒ 一个到期窗口内原本只有约 2 拍；瞬时失败 k≥2 即
# 第 3 拍落在 `expires_at<=now` 判 STALE → idle(lease_expired)。这里在**同一到期窗口内**
# 做有界退避重试（每次尝试单独抢锁，绝不在持锁时 sleep），把窗口内的续租尝试数抬到 5。
LEASE_RENEW_MAX_ATTEMPTS = 5
LEASE_RENEW_BACKOFF_S = (0.2, 0.4, 0.8, 0.8)
# 仅内部字段 / probe 标记：窗口内重试耗尽（不新增产品事件类型）。
LEASE_RENEW_RETRY_EXHAUSTED = "retry_exhausted"

# 2026-12-11（模块17 anyaforger · 写平面鲁棒化）：续租失败分类 + 有界顺延（stall-aware）。
# 事故真根：append 的 commit() 在同一把 RLock 内 fsync（event/store.py `with self._lock`
# → `conn.commit()`），租约续租（event/lease.py）用同一连接同一锁；一次 ~53.5s 的 WAL
# fsync 停顿 → 全网关冻结 → 每会话 lease 续不上 → `_renew_exhausted` /
# `EUREKA_FENCING_STALE` → cancel/halt → `_ensure_turn_terminal` → `_terminate_locked(failed)`：
# 把「整机在卡」误判成「会话真死」。
# 本节把「判死」从续租路径剥离：
#   * stall（不可达/超时/抢锁超时/网关未就绪/分片暂时下线）= 写平面整体卡，**不得据此判死**；
#     改为**有界顺延**（保回合、标记 fenced/unknown、恢复后重拿租约继续）。
#   * stale（EUREKA_FENCING_STALE = 租约 DB 判过期/不符）= 先尝试**重取所有权**
#     （acquire token+1，旧 token 立即失效 ⇒ 窗口内旧写被拒，不双写）；取不到才顺延。
#   * 真死只认：独立死亡证据，或「观察者健康 + 有界宽限后回合仍零进展」（安全阀 V1/V2）。
# 关键不变式：「大家一起卡」≠「你死了」；unknown ≠ dead；heartbeat ≠ progress。
# 保持 synchronous=FULL 与 append 单连接串行化，不改写盘方式。
LEASE_STALL_CODES = frozenset({
    "EUREKA_NOT_READY",
    "EUREKA_SHARD_DOWN",
    "EUREKA_POOL_NOT_READY",
})
LEASE_STALL_EXC_NAMES = frozenset({
    "TimeoutError", "URLError", "ConnectionError", "TimeoutException",
})
# 有界顺延上界（B_def）：写平面卡顿时保持回合、不判死；超此上界转 unknown 并升级（不无限续命）。
# 标定：2026-12-11 事故实测单次 WAL fsync 停顿 ~53.5s；默认值单源 = 模块17 阈值
# anyaforger-thresholds/1（lease_defer_max_s），不在本文件写常量；env 覆盖见 config。
DEFAULT_LEASE_DEFER_MAX_S = float(_anyaforger_threshold("lease_defer_max_s"))
LEASE_DEFER_REASON = "lease_fenced"
LEASE_UNKNOWN_REASON = "lease_unknown"


def classify_renew_failure(exc: BaseException) -> str:
    """续租失败分类（纯函数，便于不依赖真实等待的 RED/GREEN 判据）。

    - ``"stale"``：``EUREKA_FENCING_STALE``（租约行过期 / token 不符 / 非 active）。
    - ``"stall"``：写平面整体卡（网关不可达/超时/未就绪、分片暂时不可用、连接错误）。
    - ``"other"``：其余瞬时错误。

    语义（承重）：「stall」= 大家一起卡，≠ 本会话死了；「stale」= 丢了 fencing（可能仍活着）。
    """
    code = getattr(exc, "code", None)
    if code == "EUREKA_FENCING_STALE":
        return "stale"
    if isinstance(code, str) and code in LEASE_STALL_CODES:
        return "stall"
    if type(exc).__name__ in LEASE_STALL_EXC_NAMES:
        return "stall"
    if code is None and isinstance(exc, (TimeoutError, OSError)):
        return "stall"
    return "other"


def lease_heartbeat_interval_s(ttl_ms: int,
                               margin_ms: int = LEASE_RENEW_MARGIN_MS) -> float:
    """心跳 cadence（纯函数，便于不依赖真实等待的 RED/GREEN 判据）。

    不变式：``interval <= margin/2``（严格小于 margin）⇒ 任意
    ``[expires_at-margin, expires_at)`` 续租窗口内至少一个 beat。默认 TTL=30000ms
    ⇒ 2.5s（旧 ``ttl/3=10s`` 会把 beat 落在到期点，renew 必 STALE）。
    公式与抽取前逐字等价（默认 TTL 结果不变）。
    """
    ttl_ms = max(1000, int(ttl_ms))
    return max(0.2, min(10.0, ttl_ms / 3000.0, margin_ms / 2000.0))


def _exception_code(exc: BaseException) -> str:
    """续租异常的错误码（优先 ``exc.code``，否则异常类名）；仅用于诊断，不改变异常语义。"""
    code = getattr(exc, "code", None)
    if code:
        return str(code)
    return type(exc).__name__

# B9 / G10：`_sessions` 有界淘汰。容量上限来自 `config.max_sessions`（env EUREKA_MAX_SESSIONS；
# 0 = 关闭 = 回退开关）。超上限时按 LRU 淘汰「非活跃」会话（terminal/idle 且无活跃引用），
# 批量淘汰到低水位以摊薄扫描成本；**活跃 run 永不淘汰**（busy / worker 存活 / 有未完成事务 /
# 非终态且持有 active lease）。淘汰后读面回落 durable 账本，语义不变。
DEFAULT_MAX_SESSIONS = 2048
# L-KM（2026-12-05）：`sess.prompts` 幂等热缓存上限（0 = 关闭上限 = 旧行为）。
# 该缓存仅用于同 message_id 的幂等重放；保留全部历史并非语义必需。仅约束**内存热缓存**，
# durable 账本（message.user 全量落盘）与消息历史读取语义不变。超限按插入顺序 FIFO 淘汰最旧。
DEFAULT_PROMPT_CACHE_MAX = 512
# L-MSG（2026-12-05）：`sess.messages` 每会话内存热窗口上限（0 = 关闭 = 旧行为）。
# 仅约束执行面**内存热窗口**：超窗旧消息从 durable 账本按需分页回读，模型回放 / 读面语义不变。
# 当前 run 消息受保护（不淘汰），活跃回合流式/工具/终态路径不受影响。
DEFAULT_SESSION_MESSAGES_HOT_MAX = 512
# durable 全量回读分页上限（gateway 单请求 MAX_QUERY_LIMIT=5000）。
_HISTORY_FETCH_PAGE_LIMIT = 5000
# 分页硬护栏（防无界循环）：至多 20000 页 × 5000 = 1 亿事件。
_HISTORY_FETCH_MAX_PAGES = 20000
# W6（2026-12-15）：逐会话 durable 全量回读事件预算（默认 200000，须大于既有分页测试需求）。
# 累计返回行数 >= 预算即停止取页（不静默成功；strict=True 仍抛 EUREKA_NOT_READY）。
ENV_HISTORY_FETCH_MAX_EVENTS = "EUREKA_HISTORY_FETCH_MAX_EVENTS"
DEFAULT_HISTORY_FETCH_MAX_EVENTS = 200000
_LATEST_EVENT_UNAVAILABLE = object()


# E2 / G06 delta_sink（流式增量投影；part.text.started -> part.text.delta* -> part.text.ended）。
# 回退 = delta_sink=None/False ⇒ 逐字旧行为（单条 part.text / runner=None 合成形）。
# 自适应：短回复在起始窗口内完成 ⇒ 从不提交生命周期 ⇒ 保持单条 part.text（≈0 额外写）。
ENV_DELTA_SINK = "EUREKA_DELTA_SINK"
ENV_DELTA_START_MS = "EUREKA_DELTA_START_MS"
ENV_DELTA_START_CHARS = "EUREKA_DELTA_START_CHARS"
ENV_DELTA_FLUSH_MS = "EUREKA_DELTA_FLUSH_MS"
ENV_DELTA_FLUSH_CHARS = "EUREKA_DELTA_FLUSH_CHARS"
ENV_DELTA_FLUSH_BYTES = "EUREKA_DELTA_FLUSH_BYTES"
ENV_DELTA_MAX_ROWS = "EUREKA_DELTA_MAX_ROWS"
ENV_DELTA_MAX_FLUSH_MS = "EUREKA_DELTA_MAX_FLUSH_MS"
DEFAULT_DELTA_START_MS = 180
DEFAULT_DELTA_START_CHARS = 48
DEFAULT_DELTA_FLUSH_MS = 120
# 0 = 停用字符触发（改由字节预算主导；显式 env/delta_cfg 仍可启用）。
DEFAULT_DELTA_FLUSH_CHARS = 0
# R-9：字节预算自适应——累计 >= flush_bytes（UTF-8 字节）或 >= flush_ms 才 flush。
DEFAULT_DELTA_FLUSH_BYTES = 256
# R-9（2026-12-07 修订）：单 turn delta 行数**阈值**——达到后不再停流，改为放宽落账节奏
# （自适应间隔，封顶 max_flush_ms）；行数不再硬上限，改为 ≤1 行 / max_flush_ms 的速率上限。
DEFAULT_DELTA_MAX_ROWS = 8
# 行预算达到后的落账间隔上限（自适应 interval 的封顶）：保证 max_flush_ms 内有增量落账。
# 0 = 不封顶（interval 退化为 0，即每片落账）；max_delta_rows<=0 时本项不参与。
DEFAULT_DELTA_MAX_FLUSH_MS = 250

# 模型调用「零输出瞬态失败」有界重试（2026-12-07）。
# 背景：真实事故中第二次模型调用零响应头/零 chunk 超时（model_timeout / http_status=null），
# 单连接瞬态失败直接让整 turn failed。仅当**本次尝试零输出**才重试——已落账 part 之后
# 重试会重复渲染（reasoning/text 双写）。
ENV_MODEL_RETRY_ATTEMPTS = "EUREKA_MODEL_RETRY_ATTEMPTS"
ENV_MODEL_RETRY_BACKOFF_MS = "EUREKA_MODEL_RETRY_BACKOFF_MS"
ENV_MODEL_RETRY_BUDGET_MS = "EUREKA_MODEL_RETRY_BUDGET_MS"
# wave-8a（2026-12-11）：默认总尝试次数 3→7（即最多 6 次重试）。仍为有界重试，退避序列不变。
DEFAULT_MODEL_RETRY_ATTEMPTS = 7  # 即最多 6 次重试
DEFAULT_MODEL_RETRY_BACKOFF_MS = (300, 1000)
# 重试总预算（从第一次尝试开始计时）。**批②起与单次模型墙解耦**：原 60000ms 是按旧
# 「60s 总时长墙」设的；总墙删除后，单次调用由 TTFT/流间隔墙收口，turn 级由 V1 兜底，
# 故默认 **0 = 关闭预算**（由新墙 + V1 兜底）。如需保留预算作为额外护栏，可按 app 侧
# 90s 终态看门狗窗口显式设 env（详见变更档「重试预算口径」）。
DEFAULT_MODEL_RETRY_BUDGET_MS = 0
# 可重试错误闭集：瞬态传输 / 网关 5xx。4xx、取消、阻断、坏响应与未知异常不重试。
# 批②：新增 TTFT / 流间隔墙 code（零输出 TTFT 可重试；已输出后的 stalled 由 emitted_fn 拦截）。
MODEL_RETRYABLE_CODES = frozenset({
    "model_timeout",
    "model_first_byte_timeout",
    "model_stream_stalled",
    "model_network_error",
    "model_stream_interrupted",
    "model_stream_incomplete",
    "model_http_502",
    "model_http_503",
    "model_http_504",
    # provider 过载 = 瞬态（529）；仅此一项新增 5xx。500 语义含非瞬态应用错误，不纳入
    # （见 .trae/documents/20261211_模块i_模型流重试与529可见.md FIX-1）。
    "model_http_529",
    # wave-9：业务层瞬态——provider 限流（HTTP 429 / MiniMax base_resp 1002）与
    # 生成被中断（finish_reason insufficient_system_resource / aborted）可有限退避重试；
    # 内容审核（model_content_filtered）与 provider 业务错误（model_provider_error）不重试。
    "model_http_429",
    "model_generation_interrupted",
})


def _is_transient_model_failure(code: str | None) -> bool:
    """模块17 §0.4-5 瞬态闭集：可重试模型码（含重试耗尽）+ 传输不可用 ``TX_UNAVAILABLE``。

    ``_fail_model`` / ``_fail_locked`` 共用同一判定，避免两处漂移。blocked（如
    ``model_runner_not_configured``）与未知内部错误不在闭集 → 仍为 failed。
    """
    return isinstance(code, str) and (
        code in MODEL_RETRYABLE_CODES or code == "TX_UNAVAILABLE")


def _model_retry_policy() -> tuple[int, tuple[int, ...], int]:
    """解析重试配置；任何解析失败都回落默认值（不得抛异常）。

    ``EUREKA_MODEL_RETRY_ATTEMPTS``：总尝试次数，0/1 均表示关闭重试（逐字旧行为）。
    ``EUREKA_MODEL_RETRY_BACKOFF_MS``：逗号分隔毫秒退避序列（如 ``300,1000``）。
    ``EUREKA_MODEL_RETRY_BUDGET_MS``：单次模型调用重试总预算毫秒；0 = 关闭预算。
    """
    try:
        attempts = int(str(os.environ.get(ENV_MODEL_RETRY_ATTEMPTS, "")).strip())
    except (TypeError, ValueError):
        attempts = DEFAULT_MODEL_RETRY_ATTEMPTS
    if attempts < 1:
        attempts = 1
    raw = str(os.environ.get(ENV_MODEL_RETRY_BACKOFF_MS, "")).strip()
    backoff: tuple[int, ...] = DEFAULT_MODEL_RETRY_BACKOFF_MS
    if raw:
        try:
            parsed = tuple(int(piece.strip()) for piece in raw.split(",") if piece.strip())
        except (TypeError, ValueError):
            parsed = ()
        if parsed:
            backoff = parsed
    try:
        budget_ms = int(str(os.environ.get(ENV_MODEL_RETRY_BUDGET_MS, "")).strip())
    except (TypeError, ValueError):
        budget_ms = DEFAULT_MODEL_RETRY_BUDGET_MS
    if budget_ms < 0:
        budget_ms = DEFAULT_MODEL_RETRY_BUDGET_MS
    return attempts, tuple(max(0, value) for value in backoff), budget_ms


def _env_flag(name: str) -> bool:
    return str(os.environ.get(name, "")).strip().lower() in ("1", "true", "yes", "on")


def _env_flag_default(name: str, default: bool) -> bool:
    """布尔 env，未设置 / 空串 → ``default``（区别于 ``_env_flag`` 的未设置=False）。"""
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return bool(default)
    return str(raw).strip().lower() in ("1", "true", "yes", "on")


def _env_int(name: str, default: int) -> int:
    try:
        return int(str(os.environ.get(name, "")).strip())
    except (TypeError, ValueError):
        return int(default)


# 只读工具**分段**批内并行（缩短工具墙钟，不改模型 turn / HTTP / SSE）。
# 连续只读调用（len>1）组成并行段；非只读调用（task/bash/write/edit/patch/
# attach_file/governance_submit/question 等）是**顺序屏障**——屏障前后只读段不交叉，
# 保持原序副作用语义。线程数/工作目录上下文/事件回落：worker 只算 result，
# 缓存/事件/回填全在主线程。
READ_ONLY_TOOLS = frozenset({
    "glob", "grep", "list", "read",      # 文件只读
    "websearch", "webfetch", "skill",     # 外部只读 / skill 只读
})
EXTERNAL_READ_TOOLS = frozenset({"websearch", "webfetch"})
# 兼容名：PARALLEL_SAFE_TOOLS 即 READ_ONLY_TOOLS（既有导入/测试名不变）。
PARALLEL_SAFE_TOOLS = READ_ONLY_TOOLS
DEFAULT_TOOL_PARALLEL_MAX = 4
TOOL_PARALLEL_MAX_CAP = 8
# 外部只读（websearch/webfetch）并发默认 2、硬 cap 4——防 provider 限流。
DEFAULT_EXTERNAL_IO_PARALLEL_MAX = 2
EXTERNAL_IO_PARALLEL_MAX_CAP = 4


def _tool_parallel_enabled() -> bool:
    """默认开启；``EUREKA_TOOL_PARALLEL=0/false/no/off`` 关闭（回顺序路径）。"""
    raw = str(os.environ.get("EUREKA_TOOL_PARALLEL", "")).strip().lower()
    return raw not in ("0", "false", "no", "off")


def _tool_parallel_max() -> int:
    """并发上限：默认 4，钳制到 1..8（``EUREKA_TOOL_PARALLEL_MAX``；1 = 顺序）。"""
    value = _env_int("EUREKA_TOOL_PARALLEL_MAX", DEFAULT_TOOL_PARALLEL_MAX)
    return max(1, min(TOOL_PARALLEL_MAX_CAP, value))


def _external_io_parallel_max() -> int:
    """外部只读并发上限：默认 2，钳制到 1..4（``EUREKA_EXTERNAL_IO_PARALLEL_MAX``）。"""
    value = _env_int("EUREKA_EXTERNAL_IO_PARALLEL_MAX", DEFAULT_EXTERNAL_IO_PARALLEL_MAX)
    return max(1, min(EXTERNAL_IO_PARALLEL_MAX_CAP, value))


def _segment_workers(names: list[str]) -> int:
    """段内 worker 数：含外部只读 → min(总上限, 外部上限)；否则总上限。"""
    if any(name in EXTERNAL_READ_TOOLS for name in names):
        return min(_tool_parallel_max(), _external_io_parallel_max())
    return _tool_parallel_max()


def _plan_tool_segments(
        calls_to_run: list[tuple[dict, str]],
        order: list[int]) -> list[dict]:
    """把本轮调用按 ``order``（C2 结果）切成并行/单发段（纯函数，不改状态）。

    - 连续只读索引（len>1）→ ``{"kind":"parallel","indices":[...]}``；
    - 单个只读 / 非只读 → ``{"kind":"single","indices":[i]}``；
    - 非只读前 flush 当前只读段（屏障：前后只读段不交叉）。

    只返回分段描述，不回填、不执行；结果仍按原 ``calls_to_run`` 索引装配。
    """
    segments: list[dict] = []
    run: list[int] = []

    def _flush() -> None:
        nonlocal run
        if not run:
            return
        kind = "parallel" if len(run) > 1 else "single"
        segments.append({"kind": kind, "indices": list(run)})
        run = []

    for i in order:
        name = calls_to_run[i][0].get("name")
        if name in READ_ONLY_TOOLS:
            run.append(i)
        else:
            _flush()
            segments.append({"kind": "single", "indices": [i]})
    _flush()
    return segments


def _dispatch_order_for_batch(calls_to_run: list[tuple[dict, str]]) -> list[int]:
    """顺序路径的 dispatch 排列（C2：混合批 task spawn 提前）。

    - 批内非 task 调用全部命中 ``READ_ONLY_TOOLS``（含空集，真空成立）时，
      把 task 调用提前（task 间保持原相对序），只读工具随后（保持原相对序）；
    - 否则（含 bash/write/edit/patch/question 等副作用工具）返回原序。

    纯函数，只返回**原索引的排列**；事件/回填仍按原 ``calls_to_run`` 顺序，不受影响。
    """
    task_idx: list[int] = []
    non_task_idx: list[int] = []
    for i, (tc, _ev) in enumerate(calls_to_run):
        (task_idx if tc.get("name") == "task" else non_task_idx).append(i)
    if all(calls_to_run[i][0].get("name") in PARALLEL_SAFE_TOOLS for i in non_task_idx):
        return task_idx + non_task_idx
    return list(range(len(calls_to_run)))


def _session_eviction_ignore_active() -> bool:
    """红先证消融开关（仅探针 RED 臂；生产默认 False）。"""
    return str(os.environ.get("EUREKA_SESSION_EVICT_IGNORE_ACTIVE", "")).strip().lower() in (
        "1", "true", "yes", "on")

# F701-a（人类裁决）：工具调度不设硬上限——以下常量保留为「无上限」语义，
# 仅用于历史兼容；执行路径不再以任何固定轮次/调用数拒绝工具。
DEFAULT_MAX_TOOL_ROUNDS = None
DEFAULT_MAX_MODEL_CALLS = None
TOOL_ROUND_LIMIT_CODE = "TOOL_ROUND_LIMIT"  # 历史错误码（不再触发）


def payload_fingerprint(*parts: Any) -> str:
    raw = json.dumps(parts, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


# W1c（DeepSeek 文件输入）：附件形状（桥/核/GUI 三处冻结契约）。
MAX_PROMPT_ATTACHMENTS = 20
ATTACHMENT_FILE_ID_RE = re.compile(r"^file-api-[A-Za-z0-9_-]+$")
ATTACHMENT_PURPOSES = ("text_recognition", "rich_layout_recognition", "user_data")


def _canonical_attachments(raw: Any, session_id: str | None = None) -> list[dict]:
    """把请求体 ``attachments`` 归一为冻结形状；非法即显式 400（fail-loud）。

    无附件（None / 空列表）→ ``[]``，调用方据此保持旧行为（事件形状/指纹逐字不变）。
    """
    if raw is None:
        return []
    if not isinstance(raw, list):
        raise ExecutionError("EUREKA_BAD_REQUEST", "attachments 必须是数组",
                             session_id, {"field": "attachments"})
    if len(raw) > MAX_PROMPT_ATTACHMENTS:
        raise ExecutionError("EUREKA_BAD_REQUEST",
                             f"attachments 最多 {MAX_PROMPT_ATTACHMENTS} 条",
                             session_id, {"field": "attachments"})
    out: list[dict] = []
    for index, item in enumerate(raw):
        field = f"attachments[{index}]"
        if not isinstance(item, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", f"{field} 必须是 object",
                                 session_id, {"field": field})
        file_id = item.get("file_id")
        if not isinstance(file_id, str) or not ATTACHMENT_FILE_ID_RE.match(file_id):
            raise ExecutionError("EUREKA_BAD_REQUEST",
                                 f"{field}.file_id 必须是 file-api-… 形态",
                                 session_id, {"field": f"{field}.file_id"})
        filename = item.get("filename")
        if not isinstance(filename, str) or len(filename) > 512:
            raise ExecutionError("EUREKA_BAD_REQUEST",
                                 f"{field}.filename 必须是 ≤512 的字符串",
                                 session_id, {"field": f"{field}.filename"})
        purpose = item.get("purpose")
        if purpose not in ATTACHMENT_PURPOSES:
            raise ExecutionError("EUREKA_BAD_REQUEST", f"{field}.purpose 非法",
                                 session_id, {"field": f"{field}.purpose"})
        size = item.get("bytes")
        if isinstance(size, bool) or not isinstance(size, int) or size < 0:
            raise ExecutionError("EUREKA_BAD_REQUEST",
                                 f"{field}.bytes 必须是 ≥0 的整数",
                                 session_id, {"field": f"{field}.bytes"})
        mime_type = item.get("mime_type")
        if mime_type is not None and not isinstance(mime_type, str):
            raise ExecutionError("EUREKA_BAD_REQUEST",
                                 f"{field}.mime_type 必须是字符串或 null",
                                 session_id, {"field": f"{field}.mime_type"})
        out.append({"file_id": file_id, "filename": filename, "purpose": purpose,
                    "bytes": size, "mime_type": mime_type})
    return out


# TX4-EXEC（HARD-2）：terminal error_code 目录（public schema，只读加载；不改契约）。
# 仅强制 **interrupt/override 路径**：内部模型失败码（model_* / TOOL_ROUND_LIMIT）属
# 另一命名空间，迁移需契约 owner/s0601，不在本叶写面内（登记残余）。
_TERMINAL_ERROR_CODES_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__))))),
    "public", "schema", "terminal", "terminal_error_codes.json",
)


def _load_terminal_error_codes() -> frozenset[str]:
    try:
        with open(_TERMINAL_ERROR_CODES_FILE, "r", encoding="utf-8") as handle:
            data = json.load(handle)
    except Exception:  # noqa: BLE001 - 目录不可读 → 空集（fail-closed：拒所有码）
        return frozenset()
    codes = data.get("codes") if isinstance(data, dict) else None
    if not isinstance(codes, list):
        return frozenset()
    return frozenset(
        str(item["code"]) for item in codes
        if isinstance(item, dict) and isinstance(item.get("code"), str) and item["code"]
    )


TERMINAL_ERROR_CODES = _load_terminal_error_codes()
INTERRUPT_OVERRIDE_REASONS = ("interrupted", "failed")

# B1 / G02 非计数安全阀（F702）：断路判据按「无进展 / 墙钟 / 资源 / interrupt」，
# 不按「第 N 轮 / 第 N 次调用」。阀触发经既有唯一 durable writer（_terminate_locked →
# EventPort.request_terminal）收口，不新增第二条终态写路。
SAFETY_VALVE_NO_PROGRESS = "no_progress"
SAFETY_VALVE_WALL_CLOCK = "wall_clock"
SAFETY_VALVE_RESOURCE = "resource_budget"
# 墙钟/无进展 = 执行未在截止内静止/完成（目录内 error_code）。
SAFETY_ERROR_CODE_TIMEOUT = "TX_STOP_TIMEOUT"
# 资源预算越限 = 无法在当前资源条件下继续（目录内 error_code，retryable）。
SAFETY_ERROR_CODE_RESOURCE = "TX_UNAVAILABLE"

# 批③（2026-12-09）：liveness 状态机投影值（ACTIVE / SUSPENDED / STALLED）。
# 仅描述「当前 run 的活跃判定」，不代表会话终态；终态仍由唯一 durable writer 收口。
LIVENESS_ACTIVE = "active"
LIVENESS_SUSPENDED = "suspended"
LIVENESS_STALLED = "stalled"
# suspend 类别（与设计 §4 SU-01..07 对齐；批③实现 SU-01 task / SU-04 外部 IO）。
SUSPEND_KIND_TASK = "SU-01"
SUSPEND_KIND_EXTERNAL_IO = "SU-04"


def _read_resource_usage() -> "tuple[float, float] | None":
    """返回 ``(rss_mb, avail_mb)``；不可测 → ``None``（fail-open：测不了不误杀）。

    作为模块级函数以便故障注入（确定性越限读数）；生产默认走 psutil。
    """
    try:
        import psutil  # 局部导入：缺失时安全阀降级为「不可测」
    except Exception:  # noqa: BLE001
        return None
    try:
        rss_mb = float(psutil.Process().memory_info().rss) / (1024.0 * 1024.0)
        avail_mb = float(psutil.virtual_memory().available) / (1024.0 * 1024.0)
        return rss_mb, avail_mb
    except Exception:  # noqa: BLE001
        return None


def _assert_terminal_contract(
    reason: str, error_code: str | None, session_id: str, *, source: str
) -> None:
    """`reason=failed ⇔ error_code ∈ 目录`（双向钉死；非 failed 必须 null）。"""
    if source == "interrupt" and reason not in INTERRUPT_OVERRIDE_REASONS:
        raise ExecutionError(
            "EUREKA_BAD_REQUEST", f"{source}: terminal_reason 仅允许 interrupted|failed",
            session_id,
            {"field": "terminal_reason", "allowed": list(INTERRUPT_OVERRIDE_REASONS)},
        )
    if reason == "failed":
        if not isinstance(error_code, str) or not error_code:
            raise ExecutionError(
                "EUREKA_BAD_REQUEST", f"{source}: failed 必须携带 error_code", session_id,
                {"field": "error_code", "reason": reason},
            )
        if error_code not in TERMINAL_ERROR_CODES:
            raise ExecutionError(
                "EUREKA_BAD_REQUEST", f"{source}: error_code 不在 terminal 错误码目录",
                session_id,
                {"field": "error_code", "error_code": error_code,
                 "allowed_count": len(TERMINAL_ERROR_CODES)},
            )
    elif error_code is not None:
        raise ExecutionError(
            "EUREKA_BAD_REQUEST", f"{source}: 非 failed 不得携带 error_code", session_id,
            {"field": "error_code", "reason": reason},
        )


def _catalog_code_for_failure(code: str | None) -> str:
    """把内部失败码归入 terminal 错误码目录（不新造码，保真实语义于 details）。

    - 已在目录内 → 原样返回（目录语义优先）；
    - 其它命名空间（``EUREKA_*`` 等内部失败码）→ 统一 ``TX_UNAVAILABLE``
      （依赖不可读 / 无法判定；不得凭空造非目录码）。
    """
    if isinstance(code, str) and code in TERMINAL_ERROR_CODES:
        return code
    return SAFETY_ERROR_CODE_RESOURCE


def _derive_interrupted_resumable(closed: bool, terminal: dict | None,
                                  events: list[dict],
                                  last_status_reason: str | None) -> bool | None:
    """账本重建时的「可续」读面（模块17 四轴，读侧与写侧一致，tri-state）。

    - 非关闭态且最后 status reason = lease_expired（reclaim 非终态）→ 可续 True；
    - 关闭态 interrupted：显式 ``data.resumable`` 优先（用户 stop=false 不得复活）；
      缺字段（legacy 旧账本）→ **None（不可判定，保留 null，不臆测 false）**；
    - 其余（非 interrupted 终态 / 非关闭）→ False（terminal_resumable 对非 interrupted 为 null）。
    """
    if not closed and last_status_reason == LEASE_RECLAIM_REASON:
        return True
    if not (closed and terminal is not None):
        return False
    data = terminal.get("data") or {}
    if data.get("reason") != "interrupted":
        return False
    explicit = data.get("resumable")
    if isinstance(explicit, bool):
        return explicit
    # G12（2026-12-15 红队加固）+ K1a 三态：legacy interrupted 缺 resumable 字段 →
    # None（不可判定）。既不自愈成 True（防误复活旧用户中断），也不压成 False（保真 null）。
    return None


def _validate_interrupt_overrides(
    body: dict, session_id: str
) -> tuple[str, str | None, dict | None]:
    """校验 optional cascade 失败语义（TX4-EXEC）；默认 `interrupted`（fail-closed）。

    只决定 terminal 的语义字段；terminal 仍由 executor 经 `_terminate_locked` 唯一写。
    HARD-1/2：**禁止 `completed`**（外部不可伪造正常完成）；`failed` 必须带目录内
    error_code；非 failed 不得带 error_code/error_details。
    """
    raw_reason = body.get("terminal_reason")
    terminal_reason = "interrupted" if raw_reason is None else raw_reason
    if terminal_reason not in INTERRUPT_OVERRIDE_REASONS:
        raise ExecutionError(
            "EUREKA_BAD_REQUEST", "terminal_reason 仅允许 interrupted|failed", session_id,
            {"field": "terminal_reason", "allowed": list(INTERRUPT_OVERRIDE_REASONS)},
        )
    error_code = body.get("error_code")
    error_details = body.get("error_details")
    if error_details is not None and not isinstance(error_details, dict):
        raise ExecutionError(
            "EUREKA_BAD_REQUEST", "error_details 必须是 object/null", session_id,
            {"field": "error_details"},
        )
    _assert_terminal_contract(terminal_reason, error_code, session_id, source="interrupt")
    if terminal_reason != "failed" and error_details is not None:
        raise ExecutionError(
            "EUREKA_BAD_REQUEST", "非 failed 不得携带 error_details", session_id,
            {"field": "error_details"},
        )
    if terminal_reason != "failed":
        error_details = None
    return terminal_reason, error_code, error_details


# 镜像登记安全白名单：session.created / frame 只投影这些 metadata 键。
# parentCherryId = Cherry 侧父会话 id（治理 spawn 的非 kernel parentID 载体）；
# title / parent_session_id 为既有公开语义键。
_PUBLIC_METADATA_KEYS = ("parentCherryId", "parent_session_id", "title", "workspace_root")

# R-1-b（面-C×面-B 协同 §11.1）：结构化会话来历。仅这些合法值才投影（add-only）；
# 缺省/未知不写（消费方兜底 spawn，不伪造）。**不并入** `_PUBLIC_METADATA_KEYS`。
_SESSION_KIND_VALUES = ("fork", "branch", "compact", "spawn")

# 会话分叉（POST /session/:sid/fork）：只复制 durable 消息/工具类事件；其余
# session.* / question.* / governance.* 等控制事件一律不复制（避免子会话被克隆成
# 带终态/状态机的残缺历史）。
# 2026-12-11 生产加固：**不复制流式帧**（part.*.started / *.delta / *.ended）。
# 生产父会话 14k 事件中 13,183 个 reasoning.delta 逐条 append 致 fork 超 120s 超时
# （EUREKA_SHARD_DOWN）；只保留 durable 终态，文本全文由 message.assistant.data.text
# 经 `_project_history_nodes` 兜底回填（见该函数尾部）。
_FORK_COPY_TYPES = frozenset({
    "message.user", "message.assistant",
    "part.text", "part.reasoning",
    "tool.call", "tool.result",
})
_FORK_TITLE_RE = re.compile(r"^(.*) \(fork #(\d+)\)$")

# fork 来历四元组（2026-12-11 用户裁决）：随 ``session.created`` 的 data 顶层持久化，
# 并在 ``_rebuild_readonly`` / ``adopt_session`` 重建时回填到 ``SessionState.metadata``。
# 不用 ``_PUBLIC_METADATA_KEYS``（其只投影字符串值；fork_boundary_seq 为 int）。
# **fork child 是根对话分支**：``session.created.parentID`` 必须为 None；父锚只走
# ``fork_parent_session_id``（避免 Cherry 判 delegation / 核判 task 子会话）。
_FORK_LINEAGE_KEYS = ("fork_source_message_id", "fork_boundary_seq", "fork_mode",
                      "fork_parent_session_id")


def _fork_title(parent_title: str) -> str:
    """分叉标题（对齐 legacy opencode ``getForkedTitle``）。

    - 父标题为空 → ``fork #1``；
    - 已含 ``... (fork #n)`` → n+1；
    - 其余 → ``父标题 (fork #1)``。
    截断到 ≤200（与 create_session 的 title 上限一致）。
    """
    title = str(parent_title or "").strip()
    if not title:
        return "fork #1"
    match = _FORK_TITLE_RE.match(title)
    if match:
        return f"{match.group(1)} (fork #{int(match.group(2)) + 1})"[:200]
    return f"{title} (fork #1)"[:200]


def _public_metadata(metadata: dict | None) -> dict:
    """metadata → 安全白名单投影（只保留字符串非空值；空 dict 不伪造）。"""
    if not isinstance(metadata, dict):
        return {}
    out: dict = {}
    for key in _PUBLIC_METADATA_KEYS:
        value = metadata.get(key)
        if isinstance(value, str) and value:
            out[key] = value
    return out


def _rewind_reject(status: int, code: str, message: str) -> tuple[int, dict]:
    """撤回拒绝的统一错误信封：``{"error": {"code", "message"}}``（与桥/渲染消费形状一致）。"""
    return int(status), {"error": {"code": str(code), "message": str(message)}}


def _purge_reject(status: int, code: str, message: str, session_id: str) -> tuple[int, dict]:
    """整会话物理硬删拒绝的统一错误信封（与撤回同形）。"""
    return int(status), {
        "error": {"code": str(code), "message": str(message), "session_id": str(session_id)}
    }


def _purge_partial(status: int, code: str, message: str, session_id: str,
                   purged: list[str], failed_session_id: str,
                   removed_events: int) -> tuple[int, dict]:
    """级联中途失败的 partial 信封：**不静默丢弃已删集合**，可据此重试。"""
    return (int(status) if int(status) >= 400 else 503), {
        "ok": False,
        "partial": True,
        "session_id": str(session_id),
        "purged": list(purged),
        "failed_session_id": str(failed_session_id),
        "removed_events": int(removed_events),
        "error": {
            "code": str(code),
            "message": str(message),
            "session_id": str(failed_session_id),
        },
    }


def _created_repo_root(created_data: dict | None) -> str:
    """从出生事实恢复会话工作目录（data.workspace_root 优先，回退 info.metadata）。"""
    if not isinstance(created_data, dict):
        return ""
    root = created_data.get("workspace_root")
    if isinstance(root, str) and root:
        return root
    info = created_data.get("info")
    metadata = info.get("metadata") if isinstance(info, dict) else None
    if isinstance(metadata, dict):
        value = metadata.get("workspace_root")
        if isinstance(value, str) and value:
            return value
    return ""


_WORKSPACE_DRIVE_RE = re.compile(r"^[A-Za-z]:($|/)")


def _default_workspace_root(config) -> str:
    """核默认有效工程仓根：与 prompt_assembly._repo_root(config) 同源。"""
    try:
        return str(_repo_root(config))
    except Exception:  # noqa: BLE001 - 极端 config 形态兜底同源
        raw = getattr(config, "repo_root", "") or ""
        if raw:
            return str(raw)
        return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
            os.path.abspath(__file__)))))


def _effective_workspace_root(metadata, repo_root, default_root: str) -> str:
    """有效工程仓根（顶层 workspace_root 投影用）。

    metadata.workspace_root（非空 str）优先；否则会话 repo_root（非空 str）；
    否则核默认根（``_repo_root(config)``）。展示保留原路径，不做归一化。
    """
    if isinstance(metadata, dict):
        value = metadata.get("workspace_root")
        if isinstance(value, str) and value.strip():
            return value
    if isinstance(repo_root, str) and repo_root.strip():
        return repo_root
    return str(default_root or "")


def _normalize_workspace_key(raw) -> str:
    """跨仓比较用 key 归一化（仅匹配，不改显示路径）。

    trim + ``\\``→``/`` + 去尾 ``/`` + 盘符小写 + Windows 路径全小写
    （对齐 main ``workspaceKeyOf`` / renderer ``normalizeWorkspaceKeyForCompare``）。
    """
    if raw is None:
        return ""
    text = raw if isinstance(raw, str) else str(raw)
    s = text.strip()
    if not s:
        return ""
    s = s.replace("\\", "/")
    # 保留 POSIX 根 "/"（单个或多个斜杠归一为 "/"）；Windows 盘符根仍去尾（C:\ → c:）。
    if s.strip("/") == "":
        s = "/"
    else:
        s = s.rstrip("/")
    has_windows_drive = bool(_WORKSPACE_DRIVE_RE.match(s))
    if has_windows_drive:
        s = s[0].lower() + s[1:]
    if os.name == "nt" or has_windows_drive:
        s = s.lower()
    return s


def _fork_lineage_metadata(created_data: dict | None) -> dict:
    """从出生事实恢复 fork 来历三元组（契约 6；缺省/空值不伪造）。"""
    if not isinstance(created_data, dict):
        return {}
    out: dict = {}
    for key in _FORK_LINEAGE_KEYS:
        value = created_data.get(key)
        if value is not None and value != "":
            out[key] = value
    return out


@dataclass
class MessageNode:
    message_id: str
    role: str
    seq: int
    created_at_ms: int
    parts: list[dict] = field(default_factory=list)
    # 多轮回放元数据（K-1b）：仅用于向模型重建 assistant(tool_calls)+tool 结果，
    # **不进 to_dict()**（对外 /message 投影保持原形，system / tool 细节不落盘）。
    tool_calls: list[dict] = field(default_factory=list)
    tool_results: list[dict] = field(default_factory=list)
    # W1c：user message 的 DeepSeek 文件附件（冻结形状；无附件 = []，不进 to_dict()）。
    attachments: list[dict] = field(default_factory=list)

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
    # F701-a（add-only，内部诊断）：本 run 心跳连续续租失败次数（0 = 健康）。
    lease_renew_failures: int = 0
    # F701-a 第三轮（add-only，内部诊断；不进 frame/healthz）：
    # - lease_lost_reason：历史诊断位（保留字段）；K2 起 EUREKA_FENCING_STALE = 丢 fencing
    #   而非死亡：心跳路径先尝试重取所有权（token+1），不再把 stale 当终态失租记录。
    # - lease_heartbeat_lock_timeouts：心跳抢 sess.lock 超时次数（锁饿死可观测）。
    # - lease_renew_last_error：最近一次续租失败的错误码（成功后清空）。
    lease_lost_reason: str | None = None
    lease_heartbeat_lock_timeouts: int = 0
    lease_renew_last_error: str | None = None
    # 2026-12-11（模块17 anyaforger）：stall-aware 租约顺延（add-only，内部诊断；进 frame 的
    # `lease_fenced`）。lease_fenced=True = 写权限被挡（旧 token 作废）但**回合保留（非 dead）**；
    # 恢复后重拿租约（token+1）时清除。lease_deferred_since_mono = 本轮顺延起点
    # （monotonic；0 = 未顺延）。顺延有界（config.lease_defer_max_s），到顶转 unknown+升级。
    lease_fenced: bool = False
    lease_deferred_since_mono: float = 0.0
    executor_id: str = ""
    shard_id: str = ""
    executor_shard_id: str | None = None
    executor_pid: int | None = None
    active_message_id: str | None = None
    terminal_reason: str | None = None
    # Phase0 K3（add-only，读面）：最近一次 ``session.status`` 生命周期事实的 reason。
    # 用于让 reconcile 区分「lease 回收（lease_expired）」与「从未运行 / 真正结束」。
    # 只由真实 status 事实（当前 = reclaim）写入；新 run 打开时清空。**不伪造终态**。
    # 例外（2026-12-11 stall-aware）：写平面 fenced 时无法落 durable 事实，此处承载内存级
    # ``lease_fenced`` / ``lease_unknown`` 标记（供 reconcile 区分 active/fenced/unknown）。
    last_status_reason: str | None = None
    terminal_event_id: str | None = None
    # 2026-12-04（add-only）：本 run 终态的 error_code（failed 时非空），供 app 错误映射。
    terminal_error_code: str | None = None
    # 模块17 #3.2（add-only，内部诊断；进 frame 的 `terminal_pending`）：
    # 终态兜底写入遭遇非 SESSION_TERMINAL 错误（fence / append 失败）时置 True —— 本 run
    # 已应终态却未落账。**不静默假绿**：保持非 terminal、留待启动孤儿对账补写可续中断。
    terminal_pending: bool = False
    # 模块17 #3.3（add-only，读面）：本 run 处于「中断(可续)」（lease 回收 / 启动孤儿对账）。
    # 与 last_status_reason 互补：前者表达可续语义，后者保留原始事实原因（lease_expired）。
    # K1a tri-state：新 interrupted 写路径恒 bool；legacy 账本缺 resumable → None（不可判定，
    # 不压成 False）；仅 lifecycle=interrupted 时经 `terminal_resumable` 读面透出。
    interrupted_resumable: bool | None = False
    updated_at_ms: int = 0
    expected_next_seq: int | None = None
    assistant_message_id: str | None = None
    last_error: str | None = None
    # P11（add-only）：委派子会话的展示 / 归属锚（title 带 `(@<agent> subagent)` 签名）。
    title: str = ""
    parent_id: str = ""
    # W6-A（add-only）：会话级工作目录（空 = 回退应用根 / 进程根，旧行为不变）。
    repo_root: str = ""
    # W6-A 列表行（add-only）：默认有效工程仓根（由 ExecutionService 构造注入，与
    # prompt_assembly._repo_root(config) 同源；直接构造时回退同源默认）。
    workspace_root_default: str = ""
    # f45 P6（add-only）：自定义 agent 绑定 / 锁定语义（由 AgentRegistry 的 md 派生，
    # 绑定变更时落 durable 事件；缺省 = eureka，无锁、全量工具）。
    agent_model: str | None = None
    agent_variant: str | None = None
    lock_model: bool = False
    lock_variant: bool = False
    restrict_tools: bool = False
    allowed_tools: list[str] = field(default_factory=list)
    # 会话级选定的 variant（prompt/bind 可选；None = provider 默认）。
    variant: str | None = None
    # 2026-12-09（add-only，内部）：终态会话上 bind_agent 的绑定事件暂存。
    # 关闭态（最新事件 = session.terminal）只接受新 run opener（message.user），
    # 故绑定事件延后到下一次 prompt 的 opener 之后再 durable 落账（见 prompt / bind_agent）。
    # 元素 = (event_type, data_snapshot)；同一 event_type 仅保留最新一条。不进 frame。
    deferred_binding_events: list[tuple[str, dict]] = field(
        default_factory=list, repr=False)
    # R15 W1-E7（run 级复活）：当前 run 的起点 seq（run 1 = 0；run k = 上一 terminal 的 seq）。
    # run_id = f"rs{run_start_seq}"，与 R15 Q-3 / 桥 BP-4 口径一致（新 run 事件 seq > 起点）。
    run_start_seq: int = 0
    # L1（2026-12-14）A 方案：run 身份证 = 开 run 的 message.user 事件 seq（与 run_start_seq 的
    # "事件过滤边界"语义分离；恢复路径两者可能不同）。
    run_opener_seq: int = 0
    lock: threading.RLock = field(default_factory=threading.RLock, repr=False)
    halt: threading.Event = field(default_factory=threading.Event, repr=False)
    # in-flight 模型流的取消信号（interrupt / shutdown 置位）；与 halt 分离：
    # halt 是「执行面停止推进」的闸门，cancel_event 直接打断阻塞中的 provider 读。
    cancel_event: threading.Event = field(default_factory=threading.Event, repr=False)
    worker: threading.Thread | None = field(default=None, repr=False)
    # Phase0 K1（add-only，内部；不进 frame）：reclaim 网络段单飞占位。
    # 由 ``sess.lock`` 保护；置位后同一会话只有一路 reclaim 进入网络段（acquire/append），
    # 防止两路并发 reclaim 同时 apply。完成后（含异常）在 finally 清除。
    reclaim_inflight: bool = field(default=False, repr=False)
    # 2026-12-15（add-only，内部；不进 frame）：整会话物理硬删进行中标记。
    # 由 ``sess.lock`` 保护：删除预检通过后置位；期间并发 prompt/rewind/interrupt/压缩/
    # 删除一律 409 拒绝（防删除窗口内开 run / 复活 / 租约泄漏）；删除失败回滚清除。
    purging: bool = field(default=False, repr=False)
    pending: list[dict] = field(default_factory=list, repr=False)
    # W1d（attach_file）：本 turn 内经 attach_file 上传、待并入**最后一条 user 消息**
    # 的附件（冻结形状同 MessageNode.attachments）。由 sess.lock 保护；turn 终态清理。
    pending_attachments: list[dict] = field(default_factory=list, repr=False)
    prompts: dict[str, dict] = field(default_factory=dict, repr=False)
    messages: list[MessageNode] = field(default_factory=list, repr=False)
    # 压缩态（add-only，内部；不进 frame）：最新一条合法 ``session.compaction`` 的投影。
    # ``{"summary", "upto_seq", "provider", "model_id"}``；None = 未压缩（旧行为不变）。
    compaction: dict | None = None
    # 会话级最近用量记录（CONTRACT A2；add-only 内部；不进 frame）：最后一次 provider 上报的
    # 合法正整数 ``usage.prompt_tokens``；缺失/非法不覆盖旧值、不伪造；adopt 可从 durable 重建。
    last_prompt_tokens: int | None = None
    # 压缩单飞（add-only，内部；不进 frame）：True = 本会话有一次 summarize 正在跑
    # （尤其锁外的同步模型调用窗口）。默认 False，构造不破坏。并发第二次 → join 同一 op。
    compaction_inflight: bool = False
    # 压缩 operation 生命周期（2026-12-10，add-only 内部；不进 frame，经 GET /compaction 暴露）：
    # - compaction_state：None / "compacting" / "succeeded" / "failed" / "cancelled"
    # - compaction_operation_id：``cmp_`` 标识（join / cancel / 事件关联）
    # - compaction_phase："model_call" / "committing"（None = 终态）
    # - started/updated_at_ms：operation 时间戳（毫秒）
    # - compaction_upto_seq / compaction_summary：边界与摘要（成功后 = applied 摘要）
    # - compaction_error：{code,message,retryable} | None
    # - compaction_cancel：本次模型的取消信号（用户 cancel / deadline）；与 sess.cancel_event 分离
    # - compaction_initiator："human" | "agent"
    # - compaction_worker：后台 daemon worker 线程引用（收尾清空；不 join 自身）
    compaction_state: str | None = None
    compaction_operation_id: str | None = None
    compaction_phase: str | None = None
    compaction_started_at_ms: int = 0
    compaction_updated_at_ms: int = 0
    compaction_upto_seq: int | None = None
    compaction_summary: str | None = None
    compaction_error: dict | None = None
    compaction_cancel: threading.Event | None = field(default=None, repr=False)
    compaction_initiator: str = "agent"
    compaction_worker: threading.Thread | None = field(default=None, repr=False)
    # L-MSG（2026-12-05，内部诊断；不进 frame）：内存热窗口已淘汰的最高 seq。
    # 语义：`sess.messages` 仅保留 seq > 本值的节点；seq <= 本值的旧消息按需从 durable 账本回读。
    # -1 = 从未淘汰（旧行为：内存持有全量）。
    messages_evicted_upto_seq: int = -1
    # B1 / G02 安全阀（add-only，内部诊断；不进 frame/read 面）：
    # turn_started_mono / last_progress_mono 为单调时钟；safety_* 记录本 run 是否被阀收口。
    turn_started_mono: float = 0.0
    last_progress_mono: float = 0.0
    safety_valve: str | None = None
    safety_error_code: str | None = None
    safety_detail: str | None = None
    # K2（add-only，内部；不进 frame）：安全阀触发时 module17 provider.decide 的决策快照
    # （action/terminal/resumable/evidence/threshold_version），供终态收口消费同一 policy 结论。
    safety_policy: dict | None = None
    # question 绝对等待（2026-12-08，add-only 内部字段；不进 frame）：
    # - question_waiting_depth：当前 question 等待嵌套深度（0 = 未等待）；
    # - question_wait_started_mono：当前等待区间起点（monotonic；0 = 无进行中等待）；
    # - question_wait_accum_s：已结束等待区间的累计秒（安全阀 V1/V2 扣除用）。
    question_waiting_depth: int = 0
    question_wait_started_mono: float = 0.0
    question_wait_accum_s: float = 0.0
    # 批③（2026-12-09，add-only 内部诊断；activity_epoch 经 frame 暴露）：
    # - activity_epoch：会话生命周期内单调递增的「真实进展」计数器（初值 0，跨 turn 不重置）。
    #   供父会话等待 child 时判断「child 是否有新进展」；父每观测到严格前进即 +1（幂等）。
    #   跨 shard / LRU 重建态不重建该字段（默认 0），联动据此降级为无联动（task 600s 兜底）。
    # - suspend_kind / suspend_started_mono / suspend_depth：当前合法 suspend（SU-01 task /
    #   SU-04 外部 IO 等）的类别、起点与嵌套深度；V1/V2 预算扣除依据。
    # - suspend_accum_s：已结束的非 SU-01 suspend 累计秒（V2 扣除）。
    # - task_wait_accum_s：已结束的 SU-01 task 等待累计秒（与 question_wait_accum_s 同构）。
    # - liveness_state：ACTIVE / SUSPENDED / STALLED（看护线程投影，非终态）。
    # 注：与 router.py 私有 `_activity_epoch`（SSE 事件唤醒）无关，勿混。
    activity_epoch: int = 0
    suspend_kind: str | None = None
    suspend_started_mono: float = 0.0
    suspend_depth: int = 0
    suspend_accum_s: float = 0.0
    task_wait_accum_s: float = 0.0
    liveness_state: str = LIVENESS_ACTIVE
    # B9 / G10：LRU 时间戳（monotonic）。创建 / 终态 / 读访问时刷新；淘汰时取最久未访问者。
    last_access_mono: float = 0.0

    def frame(self) -> dict:
        frame = {
            "session_id": self.session_id,
            "state": self.state,
            "version": int(self.version),
            "seq": int(self.seq),
            "fencing_token": int(self.fencing_token),
            "executor_shard_id": self.executor_shard_id,
            "executor_pid": self.executor_pid,
            "active_message_id": self.active_message_id,
            "terminal_reason": self.terminal_reason,
            # Phase0 K3（add-only）：最近一次 session.status 的 reason（lease 回收对账面）。
            # 无 = None（从未发生带 reason 的状态事实），不伪造。
            "last_status_reason": self.last_status_reason,
            # 2026-12-11（add-only）：stall-aware 租约写权限门禁态。
            # False = active（可写）；True = fenced（旧 token 作废、写被挡，但回合保留，非 dead）。
            "lease_fenced": bool(self.lease_fenced),
            "terminal_event_id": self.terminal_event_id,
            # 2026-12-04（add-only）：终态 error_code（无 = None），供 app 超时前错误映射。
            "terminal_error_code": self.terminal_error_code,
            # 模块17 #3（add-only，读面）：可续中断标记 / 终态待补写标记。
            # resumable=True 表示「中断(可续)」（lease 回收或启动孤儿对账命中的中断），
            # 读面据此呈现「中断(可续)」而非裸 idle；terminal_pending=True 表示本 run
            # 应终态但 durable 写入未成功（跨核重启由孤儿对账补写）。均不伪造终态。
            "resumable": bool(self.interrupted_resumable),
            "terminal_pending": bool(self.terminal_pending),
            "updated_at_ms": int(self.updated_at_ms),
            # f45 P6（add-only）：绑定语义读面（router 经 frame 同步 agent/model/variant）。
            "agent": self.agent,
            "model": dict(self.model) if isinstance(self.model, dict) else self.model,
            "variant": self.variant,
            # P11（add-only）：投影面暴露 title / parentID（缺失 = None，不伪造）。
            "title": self.title or None,
            "parentID": self.parent_id or None,
            # FIX（2026-11-18）：读面 metadata（父 Cherry 锚等），供 SSE 丢弃后镜像自愈。
            "metadata": _public_metadata(self.metadata) or None,
            # R15 W1-E7（add-only）：run 起点 seq（runId = "rs<run_start_seq>"，见 R15 Q-3）。
            "run_start_seq": int(self.run_start_seq),
            # 批③（add-only）：会话进展 epoch（父子联动只读面；不扩到 creation_frame/list_row）。
            "activity_epoch": int(self.activity_epoch),
            # 批③（add-only）：suspend / liveness 可观测投影（无 suspend 且无累计 = None）。
            "suspend": self._suspend_frame(),
            # 模块17 四轴（add-only，读面正交轴）：不改既有键/形状。
            # lifecycle: terminal→terminal_reason / busy→running / idle→starting；
            # liveness: active|suspended|stalled；suspend_kind: task|question|io|phase；
            # run_id: "rs<run_start_seq>"（事件 seq 域 run 起点身份，与既有 run 语义一致）。
            # 跨层单源：readmodel/事件层 run_id 为整数 run 计数，勿与本字符串混用；
            # rm_session.run_start_seq / event_run_terminal.run_start_seq 与 rs<seq> 同源。
            "lifecycle": self._lifecycle_value(),
            "liveness": self.liveness_state,
            "suspend_kind": self._mapped_suspend_kind(),
            "run_id": f"rs{int(self.run_start_seq)}",
            # 模块17 叶1（add-only，读面别名）：terminal_resumable 显式键（仅 interrupted 有意义）。
            # 与既有 "resumable" 同源（interrupted → interrupted_resumable；其余 → null），
            # 三态：true 可续 / false 用户 stop / None legacy 未回填或不可判定（不臆测 false）。
            "terminal_resumable": self._terminal_resumable_value(),
        }
        # K1a：canonical `axes`（session_state_view 1.4.0）经模块17 公开契约真实消费；
        # legacy 三轴 `axes_shadow` 已退役（不再与 canonical 四轴并列输出）。
        axes = build_canonical_axes(frame)
        if axes is not None:
            frame["axes"] = axes
        return frame

    def _lifecycle_value(self) -> str | None:
        """模块17 lifecycle 正交轴（由既有 state/terminal_reason 派生，不新增写面）。"""
        if self.state == _TERMINAL:
            return self.terminal_reason or None
        if self.state == _BUSY:
            return "running"
        return "starting"

    def _terminal_resumable_value(self) -> bool | None:
        """模块17 terminal_resumable 读面（仅 lifecycle=interrupted 有意义，tri-state）。

        - interrupted → ``interrupted_resumable`` 原值保真：True 可续 / False 用户 stop /
          None（legacy 未回填或不可判定，不得臆测 false）；
        - completed/failed/starting/running → ``None``（不得解释为 true）。
        """
        if self._lifecycle_value() == "interrupted":
            if isinstance(self.interrupted_resumable, bool):
                return self.interrupted_resumable
            return None
        return None

    def _mapped_suspend_kind(self) -> str | None:
        """模块17 suspend_kind 正交轴：SU-01→task / SU-04→io / 其它→phase。

        question 等待（``question_waiting_depth>0``）无 ``suspend_kind`` 记录时映射为
        ``question``；无等待/无 suspend → None（不伪造）。
        """
        kind = self.suspend_kind
        if kind is None:
            if int(getattr(self, "question_waiting_depth", 0) or 0) > 0:
                return "question"
            return None
        if kind == SUSPEND_KIND_TASK:
            return "task"
        if kind == SUSPEND_KIND_EXTERNAL_IO:
            return "io"
        return "phase"

    def _suspend_frame(self) -> dict | None:
        """suspend / liveness 只读投影（内部诊断；不进 list_row/creation_frame）。"""
        if (self.suspend_kind is None and int(self.suspend_depth) == 0
                and float(self.suspend_accum_s) <= 0.0
                and float(self.task_wait_accum_s) <= 0.0
                and self.liveness_state == LIVENESS_ACTIVE):
            return None
        return {
            "kind": self.suspend_kind,
            "depth": int(self.suspend_depth),
            "liveness": self.liveness_state,
            "task_wait_accum_s": float(self.task_wait_accum_s),
            "suspend_accum_s": float(self.suspend_accum_s),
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
            "title": self.title or None,
            "parentID": self.parent_id or None,
            # f45 P6（add-only）：出生帧即带 agent/model/variant（读面一致）。
            "agent": self.agent,
            "model": dict(self.model) if isinstance(self.model, dict) else self.model,
            "variant": self.variant,
            # FIX（2026-11-18）：creation_frame 同步带 metadata（POST /session 响应读面）。
            "metadata": _public_metadata(self.metadata) or None,
            # R15 W1-E7（add-only）：run 起点 seq（新 run 起始帧）。
            "run_start_seq": int(self.run_start_seq),
        }

    def list_row(self) -> dict:
        row = {
            "session_id": self.session_id,
            "state": self.state,
            "version": int(self.version),
            "seq": int(self.seq),
            "created_at_ms": int(self.created_at_ms),
            "updated_at_ms": int(self.updated_at_ms),
            "agent": self.agent,
            "model": dict(self.model) if isinstance(self.model, dict) else self.model,
            "variant": self.variant,
            "executor_shard_id": self.executor_shard_id,
            "terminal_reason": self.terminal_reason,
            "title": self.title or None,
            "parentID": self.parent_id or None,
            # W6-A 列表行（add-only）：有效工程仓根（metadata.workspace_root → repo_root →
            # 核默认根）；仅用于仓匹配/展示，不参与分页。
            "workspace_root": _effective_workspace_root(
                self.metadata, self.repo_root,
                self.workspace_root_default or _default_workspace_root(None)),
            # FIX（2026-11-18）：列表读面 metadata（reconcile 源可读父 Cherry 锚）。
            "metadata": _public_metadata(self.metadata) or None,
            # Phase0 K3（add-only）：列表读面同步 last_status_reason（reconcile 对账面）。
            "last_status_reason": self.last_status_reason,
            # 模块17 #3（add-only）：可续中断 / 终态待补写（读面呈现「中断(可续)」）。
            "resumable": bool(self.interrupted_resumable),
            "terminal_pending": bool(self.terminal_pending),
            # 模块17 叶1（add-only，列表读面四轴透出，供 /session/status 消费）：
            # 与 frame() 同源；不改既有键/形状。
            "lifecycle": self._lifecycle_value(),
            "liveness": self.liveness_state,
            "suspend_kind": self._mapped_suspend_kind(),
            "terminal_resumable": self._terminal_resumable_value(),
            # R15 W1-E7（add-only）：run 身份（router 发现/重启重建时保持正确）。
            # run_id = rs<run_start_seq>；readmodel 整数 run 计数不得射入本字段。
            "run_start_seq": int(self.run_start_seq),
            "run_id": f"rs{int(self.run_start_seq)}",
        }
        # K1a：列表读面同源产出 canonical axes（经模块17 公开契约适配）。
        axes = build_canonical_axes(row)
        if axes is not None:
            row["axes"] = axes
        return row


def _project_history_nodes(events: list[dict]) -> list[MessageNode]:
    """从 durable 账本事件重建消息节点（与实时 `sess.messages` 同形：user + assistant + part.text）。

    F701-a Fork-C=A：adopt 复活时必须读到**完整**历史（不只 user），否则 root 读取会静默丢
    assistant 回复。不伪造：只投影账本里真实存在的 `message.user`/`message.assistant`/
    `part.text`（`part.text.delta` 按文本片段追加）；tool 事件不入节点（与实时 /message 一致）。

    E2 / G06（additive）：支持显式双形文本——单条 `part.text` 形与
    `part.text.started -> part.text.delta* -> part.text.ended` 生命周期形。同一
    `(message_id, part_id)` 的 delta 累积进**同一个** part（part_id 在场=流式形；
    缺省=runner=None 合成旧形，按历史行为逐 step 追加）。delta_sink 在生产路径上会先落
    part 生命周期、后落 `message.assistant`，故 `message.assistant` 若晚到须并入已存在的
    节点（不得产生重复 assistant 节点）。

    2026-12-11（durable-only fork 兜底）：无任何非空 text part 的 assistant 节点，若其
    `message.assistant` 事件 `data.text` 非空，则回填一个 text part（流式父会话 fork 后
    不含流式帧时模型投影仍完整；已有 non-empty text part 的节点不重复回填）。
    """
    nodes: list[MessageNode] = []
    by_message: dict[str, MessageNode] = {}
    parts_by_key: dict[tuple[str, str], dict] = {}
    assistant_fallback_text: dict[str, str] = {}

    def _assistant(mid: str, seq: int, created: int) -> MessageNode:
        node = by_message.get(mid)
        if node is None:
            node = MessageNode(message_id=mid, role="assistant", seq=seq, created_at_ms=created)
            nodes.append(node)
            by_message[mid] = node
        return node

    for row in events:
        etype = row.get("type")
        data = row.get("data") or {}
        seq = int(row.get("seq", -1))
        created = int(row.get("appended_at_ms", 0))
        if etype == "message.user":
            # 隐藏压缩 opener（compaction=True）只承载 run 起跑事实，不建消息节点
            # （否则 UI / 模型会看到一条空 user 消息）。
            if bool(data.get("compaction")):
                continue
            mid = str(data.get("message_id") or f"msg_user_{seq}")
            raw_atts = data.get("attachments")
            user_text = data.get("text")
            # 2026-12-10 修复（#2 模型上下文重建）：message.user 事件正文可能只落
            # data.parts（text 字段为 None）。回退拼接 parts 文本，避免会话淘汰后
            # 重建把旧 user 变空、模型回答"之前没有 user 消息"。
            if not (isinstance(user_text, str) and user_text.strip()):
                msg_parts = data.get("parts")
                if isinstance(msg_parts, list):
                    chunks = [
                        str(p.get("text"))
                        for p in msg_parts
                        if isinstance(p, dict)
                        and (p.get("type") in (None, "", "text"))
                        and isinstance(p.get("text"), str) and p.get("text").strip()
                    ]
                    if chunks:
                        user_text = "".join(chunks)
            node = MessageNode(
                message_id=mid, role="user", seq=seq, created_at_ms=created,
                parts=[{"part_id": f"prt_{seq:08d}", "type": "text",
                        "data": {"text": user_text}}],
                attachments=[dict(a) for a in raw_atts if isinstance(a, dict)]
                if isinstance(raw_atts, list) else [],
            )
            nodes.append(node)
            by_message[mid] = node
        elif etype == "message.assistant":
            mid = str(data.get("message_id") or f"msg_assist_{seq}")
            # 2026-12-11：durable-only fork 复制后可能没有 part.text（流式父会话全文只在
            # message.assistant.data.text）。记录非空全文，循环结束后对「无非空 text part」
            # 的 assistant 节点保守回填一个 text part；已有 part.text 的非流式父会话不重复。
            raw_text = data.get("text")
            if isinstance(raw_text, str) and raw_text:
                assistant_fallback_text[mid] = raw_text
            node = by_message.get(mid)
            if node is not None:
                # 已被先到的 part 生命周期建节点：并入，不产生重复 assistant。
                node.role = "assistant"
                if not node.created_at_ms:
                    node.created_at_ms = created
                continue
            node = MessageNode(message_id=mid, role="assistant", seq=seq, created_at_ms=created)
            nodes.append(node)
            by_message[mid] = node
        elif etype in ("part.text", "part.text.started", "part.text.delta", "part.text.ended"):
            mid = str(data.get("message_id") or "")
            if not mid:
                continue
            node = by_message.get(mid)
            if node is None:
                node = _assistant(mid, seq, created)
            pid = data.get("part_id")
            if etype == "part.text":
                pid = str(pid or f"prt_{seq:08d}")
                key = (mid, pid)
                part = parts_by_key.get(key)
                if part is None:
                    part = {"part_id": pid, "type": "text",
                            "data": {"text": data.get("text"), "step": data.get("step")}}
                    parts_by_key[key] = part
                    node.parts.append(part)
                else:
                    part["data"] = {"text": data.get("text"), "step": data.get("step")}
            elif etype == "part.text.started":
                pid = str(pid or f"prt_{seq:08d}")
                key = (mid, pid)
                if key not in parts_by_key:
                    part = {"part_id": pid, "type": "text", "data": {"text": ""}}
                    parts_by_key[key] = part
                    node.parts.append(part)
            elif etype == "part.text.delta":
                if isinstance(pid, str) and pid:
                    key = (mid, pid)
                    part = parts_by_key.get(key)
                    if part is None:
                        part = {"part_id": pid, "type": "text", "data": {"text": ""}}
                        parts_by_key[key] = part
                        node.parts.append(part)
                    prev = str((part.get("data") or {}).get("text") or "")
                    part["data"] = {"text": prev + str(data.get("text") or "")}
                else:
                    # runner=None 合成旧形：按历史行为逐 step 追加独立 part。
                    node.parts.append({
                        "part_id": data.get("part_id") or f"prt_{seq:08d}",
                        "type": "text",
                        "data": {"text": data.get("text"), "step": data.get("step")},
                    })
            else:  # part.text.ended
                pid = str(pid or f"prt_{seq:08d}")
                key = (mid, pid)
                part = parts_by_key.get(key)
                if part is None:
                    part = {"part_id": pid, "type": "text", "data": {"text": ""}}
                    parts_by_key[key] = part
                    node.parts.append(part)
                full = data.get("text")
                if isinstance(full, str):
                    part["data"] = {"text": full}
        elif etype == "tool.call":
            # K-1b：复活 / 采纳后仍能重建 assistant(tool_calls)；仅内部回放字段。
            mid = str(data.get("message_id") or "")
            if not mid:
                continue
            node = _assistant(mid, seq, created)
            cid = data.get("tool_call_id")
            if cid and not any(c.get("tool_call_id") == cid for c in node.tool_calls):
                node.tool_calls.append({
                    "tool_call_id": cid,
                    "name": data.get("name"),
                    "arguments": data.get("arguments"),
                })
        elif etype == "tool.result":
            mid = str(data.get("message_id") or "")
            if not mid:
                continue
            node = _assistant(mid, seq, created)
            cid = data.get("tool_call_id")
            if cid and not any(r.get("tool_call_id") == cid for r in node.tool_results):
                node.tool_results.append({
                    "tool_call_id": cid,
                    "name": data.get("name"),
                    "content": data.get("content"),
                    "ok": data.get("ok"),
                    "error_code": data.get("error_code"),
                })
    # 保守兜底（2026-12-11）：assistant 节点若没有任何非空 text part（durable-only fork /
    # 仅流式帧的父会话 / 旧历史），用其 message.assistant 事件 data.text 回填一个 text part。
    # 已有非空 text part（非流式 part.text 或流式 delta 投影）的节点不动，避免重复文本。
    if assistant_fallback_text:
        for node in nodes:
            if node.role != "assistant":
                continue
            fallback_text = assistant_fallback_text.get(node.message_id)
            if not fallback_text:
                continue
            has_text = any(
                p.get("type") == "text" and str((p.get("data") or {}).get("text") or "")
                for p in node.parts)
            if has_text:
                continue
            node.parts.append({
                "part_id": f"prt_txt_{int(node.seq):08d}",
                "type": "text",
                "data": {"text": fallback_text},
            })
    return nodes


def _project_compaction(events: list[dict]) -> dict | None:
    """投影最新一条合法 ``session.compaction``（摘要 + 压缩边界）。

    只读 ``event.type == "session.compaction"``：``data.summary`` 必须非空 str、
    ``data.upto_seq`` 必须 int（非 bool）；非法忽略。取最后一条合法事件。
    返回 ``{"summary", "upto_seq", "provider", "model_id", "operation_id"?}``；无则 None。
    ``operation_id`` 仅当 data 有非空 str 时并入（fork child 无 lifecycle 时，读面 fallback
    据此取得合成 ``cmp_`` id）。
    """
    result: dict | None = None
    for row in events:
        if row.get("type") != "session.compaction":
            continue
        data = row.get("data") or {}
        summary = data.get("summary")
        upto = data.get("upto_seq")
        if not isinstance(summary, str) or not summary:
            continue
        if isinstance(upto, bool) or not isinstance(upto, int):
            continue
        result = {
            "summary": summary,
            "upto_seq": int(upto),
            "provider": data.get("provider"),
            "model_id": data.get("model_id"),
        }
        operation_id = data.get("operation_id")
        if isinstance(operation_id, str) and operation_id:
            result["operation_id"] = operation_id
    return result


def _compaction_snapshot_from_row(row: dict) -> dict | None:
    """把单条 ``session.compaction`` 事件投影为 fork 复制用的摘要快照（含 operation_id）。

    与 ``_project_compaction`` 的合法性判据一致（summary 非空 str、upto_seq int 非 bool）；
    ``operation_id`` 仅当为非空 str 时并入（summary target 匹配用）。
    """
    data = row.get("data") or {}
    if not isinstance(data, dict):
        return None
    summary = data.get("summary")
    upto = data.get("upto_seq")
    if not isinstance(summary, str) or not summary:
        return None
    if isinstance(upto, bool) or not isinstance(upto, int):
        return None
    snapshot: dict = {
        "summary": summary,
        "upto_seq": int(upto),
        "provider": data.get("provider"),
        "model_id": data.get("model_id"),
    }
    operation_id = data.get("operation_id")
    if isinstance(operation_id, str) and operation_id:
        snapshot["operation_id"] = operation_id
    return snapshot


def _project_compaction_operation(events: list[dict]) -> dict | None:
    """从 durable 事件重建**最后一个压缩 operation** 的可观测状态（GET / 恢复用）。

    只读 ``session.compaction.*`` 生命周期事件；committed 事件带 ``operation_id`` 时并入对应
    operation（旧历史无 ``operation_id`` 的 committed 不参与 operation 重建，但仍由
    ``_project_compaction`` 正常投影为 applied）。``started`` 但无任何终态（prepared 后崩溃 /
    进程重启 / cancelled 未及落账）→ 标 ``failed``（**不截断**：只有 committed 才设置
    ``sess.compaction``，此函数不写任何裁剪状态）。
    """
    order: list[str] = []
    ops: dict[str, dict] = {}
    for row in events:
        etype = row.get("type")
        data = row.get("data")
        if not isinstance(data, dict):
            continue
        oid = data.get("operation_id")
        if not isinstance(oid, str) or not oid:
            continue
        at = int(row.get("appended_at_ms") or 0)
        if etype == EVENT_COMPACTION_STARTED:
            boundary = data.get("boundary")
            ops[oid] = {
                "operation_id": oid,
                "state": "compacting",
                "phase": "model_call",
                "started_at_ms": at,
                "updated_at_ms": at,
                "upto_seq": int(boundary) if isinstance(boundary, int)
                and not isinstance(boundary, bool) else -1,
                "summary": None,
                "error": None,
                "can_cancel": False,
                "initiator": data.get("initiator") or "agent",
            }
            order.append(oid)
            continue
        op = ops.get(oid)
        if op is None:
            continue
        op["updated_at_ms"] = at
        if etype == EVENT_COMPACTION_PREPARED:
            op["summary"] = data.get("summary")
            op["phase"] = "committing"
        elif etype == EVENT_COMPACTION_COMMITTED:
            op["state"] = "succeeded"
            op["phase"] = None
            op["summary"] = data.get("summary")
        elif etype == EVENT_COMPACTION_FAILED:
            op["state"] = "failed"
            op["phase"] = None
            op["error"] = {
                "code": str(data.get("error_code") or "compaction_failed"),
                "message": str(data.get("reason") or ""),
                "retryable": bool(data.get("retryable", True)),
            }
        elif etype == EVENT_COMPACTION_CANCELLED:
            op["state"] = "cancelled"
            op["phase"] = None
    if not order:
        return None
    last = ops[order[-1]]
    if last["state"] == "compacting":
        # started 但无终态（崩溃 / 重启 / cancelled 未落账）→ 标 failed；不截断。
        last["state"] = "failed"
        last["phase"] = None
        last["error"] = {
            "code": "interrupted",
            "message": "未完成的压缩（进程重启或中断）",
            "retryable": True,
        }
    return last


def _apply_compaction_operation_overlay(sess, events: list[dict]) -> None:
    """把最后一个压缩 operation 的可观测状态回填到 ``sess``（重建 / adopt 恢复用）。

    只用于读面可见性（GET /compaction）；**不触碰** ``sess.compaction``（applied 摘要由
    ``_project_compaction`` 决定，只有 committed 才生效）。无 operation 时保持默认 None。
    """
    op = _project_compaction_operation(events)
    if op is None:
        return
    sess.compaction_state = op["state"]
    sess.compaction_operation_id = op["operation_id"]
    sess.compaction_phase = op["phase"]
    sess.compaction_started_at_ms = int(op["started_at_ms"])
    sess.compaction_updated_at_ms = int(op["updated_at_ms"])
    sess.compaction_upto_seq = op["upto_seq"]
    sess.compaction_summary = op["summary"]
    sess.compaction_error = op["error"]
    sess.compaction_initiator = op["initiator"] or "agent"


# L-MSG（2026-12-05）：消息「开首」事件类型（标记某 message 从该事件起才拥有完整片段）。
_MESSAGE_OPEN_TYPES = frozenset({
    "message.user", "message.assistant", "part.text", "part.text.started"})


def _project_history_nodes_after(events: list[dict], after_seq: int, *,
                                 build_floor: int | None = None) -> list[MessageNode]:
    """从 durable 事件按 ``seq > after_seq`` 投影消息节点（**保真**且**有界**）。

    ``build_floor``（默认 = ``after_seq``）决定参与**构建**的最低事件 seq。按需分页时调用方
    传 ``build_floor = after_seq - 1``，把边界消息的**真实开首**事件也纳入构建——否则边界
    消息的 ``part.text``/``message.assistant`` 尾事件会被误当成新消息（产生重复节点）。
    返回节点仅含 ``seq > after_seq``（边界消息本身已被上一页返回，故排除）。
    """
    after = int(after_seq)
    floor = after if build_floor is None else int(build_floor)
    filtered = [row for row in events if int(row.get("seq", -1)) > floor]
    opened: set[str] = set()
    for row in filtered:
        if row.get("type") in _MESSAGE_OPEN_TYPES:
            mid = str((row.get("data") or {}).get("message_id") or "")
            if mid:
                opened.add(mid)
    keep: list[dict] = []
    for row in filtered:
        etype = row.get("type")
        mid = str((row.get("data") or {}).get("message_id") or "")
        if etype in _MESSAGE_OPEN_TYPES or (mid and mid in opened):
            keep.append(row)
        # 否则：边界消息碎片（开首在 build_floor 之内、本不在范围内）→ 丢弃。
    nodes = _project_history_nodes(keep)
    return [node for node in nodes if int(node.seq) > after]


def _project_binding_events(events: list[dict]) -> dict:
    """从 durable 账本重建会话绑定（f45 P6：重放不信任 body）。

    只读投影 ``session.agent.bound`` / ``session.model.selected``（add-only 事件）；
    按 seq 顺序后写覆盖先写。返回字段子集（缺省字段不出现，调用方保留基线值）。
    """
    out: dict = {}
    ordered = sorted(events, key=lambda row: int(row.get("seq", -1)))
    for row in ordered:
        etype = row.get("type")
        data = row.get("data") or {}
        if not isinstance(data, dict):
            continue
        if etype == EVENT_AGENT_BOUND:
            agent = data.get("agent")
            if isinstance(agent, str) and agent:
                out["agent"] = agent
            if "agent_model" in data:
                value = data.get("agent_model")
                out["agent_model"] = value if isinstance(value, str) and value else None
            if "agent_variant" in data:
                value = data.get("agent_variant")
                out["agent_variant"] = value if isinstance(value, str) and value else None
            for key in ("lock_model", "lock_variant", "restrict_tools"):
                if key in data:
                    out[key] = bool(data.get(key))
            if isinstance(data.get("allowed_tools"), list):
                out["allowed_tools"] = [str(item) for item in data["allowed_tools"]
                                        if isinstance(item, str) and item]
        elif etype == EVENT_MODEL_SELECTED:
            provider = data.get("provider")
            model_id = data.get("model_id")
            if isinstance(provider, str) and provider and \
                    isinstance(model_id, str) and model_id:
                out["model"] = {"provider": provider, "model_id": model_id}
            if "variant" in data:
                value = data.get("variant")
                out["variant"] = value if isinstance(value, str) and value else None
    return out


def _apply_binding_overlay(sess: SessionState, binding: dict) -> None:
    """把 durable 绑定投影落回 ``SessionState``（只覆盖出现的字段）。"""
    if not binding:
        return
    if isinstance(binding.get("agent"), str) and binding["agent"]:
        sess.agent = binding["agent"]
    if "agent_model" in binding:
        sess.agent_model = binding.get("agent_model")
    if "agent_variant" in binding:
        sess.agent_variant = binding.get("agent_variant")
    for key in ("lock_model", "lock_variant", "restrict_tools"):
        if key in binding:
            setattr(sess, key, bool(binding.get(key)))
    if "allowed_tools" in binding:
        sess.allowed_tools = list(binding.get("allowed_tools") or [])
    if isinstance(binding.get("model"), dict):
        sess.model = dict(binding["model"])
    if "variant" in binding:
        sess.variant = binding.get("variant")


def _warm_search_manifest(root: str) -> None:
    """会话工作区根确定后后台预热 search manifest（非阻塞 / 静默；失败不影响会话）。"""
    if not root:
        return
    try:
        import search_manifest as _sm
        from builtin_tools import _search_exclude_names
        _sm.warm_manifest(root, exclude=_search_exclude_names())
    except Exception:  # noqa: BLE001 - 预热失败不得影响会话创建/prompt
        pass


def _maybe_warm_workspace(sess: Any, root: str) -> None:
    """仅在 workspace 根切换时预热（同根重复 prompt 不重复触发）。"""
    try:
        if root and root != (getattr(sess, "repo_root", "") or ""):
            _warm_search_manifest(root)
    except Exception:  # noqa: BLE001
        pass


class ExecutionService:
    def __init__(self, *, port: EventPort, pool: Any, controller: Any, config: Any,
                 runner: Any = None, delta_sink: bool | None = None,
                 delta_cfg: dict | None = None, agent_registry: Any = None,
                 provider_pool: Any = None, auto_resume: bool | None = None) -> None:
        self.port = port
        self.pool = pool
        self.controller = controller
        self.config = config
        # runner=None → 合成事实路径（仅生命周期测试用）；生产分片注入 ModelRunner。
        self.runner = runner
        # f45 P6：自定义 agent registry 与多 provider runner 池（惰性 / 可注入）。
        # 未注入时按 config 惰性构造；均不可用时保持旧单 runner 行为（向后兼容）。
        self.agent_registry = agent_registry
        self.provider_pool = provider_pool
        self._agent_registry_lazy: Any = None
        self._provider_pool_lazy: Any = None
        # E2 / G06：delta_sink 开关。None ⇒ 读 env（默认关=逐字旧行为）；False ⇒ 强制回退。
        self.delta_sink = _env_flag(ENV_DELTA_SINK) if delta_sink is None else bool(delta_sink)
        # Phase0 K2：读路径是否回收（默认关 = 只观察；独立扫描负责回收）。
        self._reclaim_on_read = _env_flag(ENV_RECLAIM_ON_READ)
        base_cfg = {
            "start_ms": _env_int(ENV_DELTA_START_MS, DEFAULT_DELTA_START_MS),
            "start_chars": _env_int(ENV_DELTA_START_CHARS, DEFAULT_DELTA_START_CHARS),
            "flush_ms": _env_int(ENV_DELTA_FLUSH_MS, DEFAULT_DELTA_FLUSH_MS),
            "flush_chars": _env_int(ENV_DELTA_FLUSH_CHARS, DEFAULT_DELTA_FLUSH_CHARS),
            "flush_bytes": _env_int(ENV_DELTA_FLUSH_BYTES, DEFAULT_DELTA_FLUSH_BYTES),
            "max_delta_rows": _env_int(ENV_DELTA_MAX_ROWS, DEFAULT_DELTA_MAX_ROWS),
            "max_flush_ms": _env_int(ENV_DELTA_MAX_FLUSH_MS, DEFAULT_DELTA_MAX_FLUSH_MS),
        }
        if delta_cfg:
            base_cfg.update({k: int(v) for k, v in delta_cfg.items() if v is not None})
        self._delta_cfg = base_cfg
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
            # B9 / G10 有界淘汰观测（add-only）。
            "sessions_evicted_total": 0,
            "sessions_evict_rejected_total": 0,
            "sessions_rebuilt_total": 0,
            # L-MSG（2026-12-05，add-only）：消息内存热窗口累计淘汰节点数（观测/器械自检）。
            "messages_window_evicted_total": 0,
            # 第四轮（B3）：租约续租容错观测（add-only，exec 本地计数，healthz additive）。
            "lease_renew_failures_total": 0,
            "lease_heartbeat_lock_timeouts_total": 0,
            "lease_lost_total": 0,
            # 2026-12-11（stall-aware）：有界顺延观测（add-only，healthz additive）。
            "lease_deferred_total": 0,
            "lease_deferred_exhausted_total": 0,
            # 模块17 §三 P3（resume-not-redo）：续跑消费者观测（add-only，本地计数）。
            "resume_started_total": 0,
            "resume_skipped_total": 0,
            "resume_failed_total": 0,
            # W6（2026-12-15）：durable 全量读预算观测（add-only，healthz additive）。
            "history_fetch_events_total": 0,
            "history_fetch_over_budget_total": 0,
        }
        self._closing = False
        # 模块17 §三 P3（resume-not-redo）：中断(可续)续跑入口 + 自动 requeue 消费者。
        # 注册与消费分离：reconcile 只登记可续会话；若开启自动续跑，lazy 起单个节奏线程
        # 按批（有界、有并发上限、每会话有限尝试）消费。默认开启（env 可关）。
        self._auto_resume = (bool(auto_resume) if auto_resume is not None
                             else _env_flag_default(ENV_AUTO_RESUME_INTERRUPTED,
                                                    DEFAULT_AUTO_RESUME_INTERRUPTED))
        self._resume_requeue: list[str] = []
        self._resume_queued: set[str] = set()
        self._resume_attempts: dict[str, int] = {}
        self._resume_active: set[str] = set()
        self._resume_state_lock = threading.Lock()
        self._resume_session_locks: dict[str, threading.Lock] = {}
        # G20：per-session 锁/尝试字典有界（LRU 淘汰未持有锁；attempts 容量裁剪）。
        self._resume_session_lock_max = max(
            1, _env_int("EUREKA_RESUME_SESSION_LOCK_MAX", 64))
        self._resume_attempts_max = max(
            16, _env_int("EUREKA_RESUME_ATTEMPTS_MAX", 512))
        self._resume_consumer: threading.Thread | None = None
        self._resume_stop = threading.Event()
        # 会话分叉幂等：同一显式 child_id 的并发/HTTP 重试请求串行化，覆盖
        # 「预检 → create_session → 复制完成」整段；使重试在锁内等待首请求完成后
        # 直接幂等返回同一子会话（不再 409 / 不双写）。
        self._fork_guard = threading.Lock()
        self._fork_locks: dict[str, threading.Lock] = {}

    # ------------------------------------------------------------------ utils
    def _get(self, session_id: str) -> SessionState:
        with self._lock:
            sess = self._sessions.get(session_id)
            if sess is not None:
                sess.last_access_mono = time.monotonic()
        if sess is None:
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
        return sess

    def exists(self, session_id: str) -> bool:
        with self._lock:
            return session_id in self._sessions

    def _session_purging(self, session_id: str) -> bool:
        """驻留会话是否处于整会话物理硬删临界区（只读；非驻留返回 False）。"""
        with self._lock:
            sess = self._sessions.get(session_id)
        if sess is None:
            return False
        with sess.lock:
            return bool(getattr(sess, "purging", False))

    # ---------------------------------------------- L-KM bounded prompt cache
    def _remember_prompt_locked(self, sess: SessionState, message_id: str,
                                entry: dict) -> None:
        """记录幂等重放条目（调用方已持 ``sess.lock``）。

        有界热缓存：``config.prompt_cache_max``（env ``EUREKA_PROMPT_CACHE_MAX``；
        0 = 无界 = 旧行为）。超限按插入顺序 FIFO 淘汰最旧条目；durable 账本不动、
        消息历史读取语义不变。仅收敛幂等重放窗口，不影响 append/terminal/lease/读面。
        """
        sess.prompts[message_id] = entry
        cap = int(getattr(self.config, "prompt_cache_max", DEFAULT_PROMPT_CACHE_MAX) or 0)
        if cap <= 0:
            return
        while len(sess.prompts) > cap:
            oldest = next(iter(sess.prompts))
            if oldest == message_id:  # 防御：绝不在插入后立即淘汰自身
                break
            sess.prompts.pop(oldest, None)

    # ------------------------------------------- L-MSG bounded message window
    def _message_hot_max(self) -> int:
        """当前生效的消息内存热窗口上限（0 = 关闭 = 旧行为）。"""
        return int(getattr(self.config, "session_messages_hot_max",
                           DEFAULT_SESSION_MESSAGES_HOT_MAX) or 0)

    def _enforce_message_window_locked(self, sess: SessionState) -> None:
        """把 ``sess.messages`` 收敛到最近 ``session_messages_hot_max`` 条（调用方已持 ``sess.lock``）。

        仅淘汰**最旧**节点（从队头），并**保护当前 run 消息**（``seq >= sess.run_start_seq``）——
        活跃回合的 user/assistant/tool 节点绝不因淘汰读不到，保证流式/工具/终态路径不受影响。
        淘汰仅动内存热窗口：durable 账本不动，旧消息按需经 ``_full_history_nodes`` 回读。
        ``cap <= 0`` ⇒ 旧行为（不淘汰，全量常驻）。
        """
        cap = self._message_hot_max()
        if cap <= 0:
            return
        overflow = len(sess.messages) - cap
        if overflow <= 0:
            return
        run_start = int(getattr(sess, "run_start_seq", 0) or 0)
        keep_from = 0
        for node in sess.messages:
            if keep_from >= overflow:
                break
            # 当前 run 消息受保护：遇到即停（允许临时超窗，绝不淘汰活跃回合消息）。
            if int(node.seq) >= run_start:
                break
            keep_from += 1
        if keep_from <= 0:
            return
        evicted = sess.messages[:keep_from]
        del sess.messages[:keep_from]
        last_seq = max(int(n.seq) for n in evicted)
        sess.messages_evicted_upto_seq = max(
            int(getattr(sess, "messages_evicted_upto_seq", -1)), last_seq)
        self._counters["messages_window_evicted_total"] = (
            int(self._counters.get("messages_window_evicted_total", 0)) + keep_from)

    def _fetch_session_events_full(self, session_id: str, *,
                                   strict: bool = False) -> list[dict]:
        """分页拉取单会话全量 durable 事件（绕过 gateway 单请求 5000 上限）。

        以 ``after_seq`` 游标逐页推进；带代码级页数护栏（``_HISTORY_FETCH_MAX_PAGES``），
        异常/无进展即停（返回已取部分，不抛）。修既有 ``limit=5000`` 对超长会话的静默截断。

        ``strict=True``（fork 专用）：任何「读取失败 / 无进展 / 达到页数上限可能不完整」
        一律抛 ``EUREKA_NOT_READY``，**不静默返回截断历史**。默认 ``False`` 保持所有旧调用
        逐字不变。
        """
        rows: list[dict] = []
        after = -1
        complete = False
        max_events = _env_int(ENV_HISTORY_FETCH_MAX_EVENTS,
                              DEFAULT_HISTORY_FETCH_MAX_EVENTS)
        over_budget = False
        for _ in range(_HISTORY_FETCH_MAX_PAGES):
            try:
                page = self.port.fetch_events(
                    session_id=session_id, after_seq=after, limit=_HISTORY_FETCH_PAGE_LIMIT)
            except Exception as exc:  # noqa: BLE001 - strict: fail-closed；默认返回已取部分
                if strict:
                    raise ExecutionError(
                        "EUREKA_NOT_READY", "fork 读父历史失败（不静默截断）",
                        session_id) from exc
                break
            if not page:
                complete = True
                break
            if max_events > 0:
                remaining = max_events - len(rows)
                if len(page) > remaining:
                    page = page[:remaining]
            if page:
                rows.extend(page)
                with self._lock:
                    self._counters["history_fetch_events_total"] = (
                        int(self._counters.get("history_fetch_events_total", 0)) + len(page))
            if max_events > 0 and len(rows) >= max_events:
                over_budget = True
                with self._lock:
                    self._counters["history_fetch_over_budget_total"] = (
                        int(self._counters.get("history_fetch_over_budget_total", 0)) + 1)
                break
            try:
                last_seq = max(int(row.get("seq", -1)) for row in page)
            except Exception as exc:  # noqa: BLE001
                if strict:
                    raise ExecutionError(
                        "EUREKA_NOT_READY", "fork 读父历史失败（不静默截断）",
                        session_id) from exc
                break
            if last_seq <= after:  # 无进展 → 停（防死循环）
                if strict:
                    raise ExecutionError(
                        "EUREKA_NOT_READY", "fork 读父历史无进展（不静默截断）",
                        session_id)
                break
            after = last_seq
            if len(page) < _HISTORY_FETCH_PAGE_LIMIT:
                complete = True
                break
        if over_budget:
            if strict:
                raise ExecutionError(
                    "EUREKA_NOT_READY", "fork 读父历史超事件预算（不静默截断）",
                    session_id)
            return rows
        if strict and not complete:
            raise ExecutionError(
                "EUREKA_NOT_READY", "fork 读父历史可能不完整（达到页上限，不静默截断）",
                session_id)
        return rows

    def _full_history_nodes(self, session_id: str) -> list[MessageNode]:
        """从 durable 账本重建该会话**全量**消息节点（热窗口淘汰后的按需回读源）。"""
        return _project_history_nodes(self._fetch_session_events_full(session_id))

    def _messages_page_from_durable(self, session_id: str, after_seq: int,
                                    limit: int) -> tuple[list[MessageNode], bool]:
        """按需分页回读：仅读取覆盖 ``limit+1`` 条消息所需的事件区间（O(limit)，非 O(n)）。

        以 ``after_seq`` 为游标逐事件页拉取，统计「开首消息 mid」数；一旦超过 ``limit``
        （多一条作边界保护，确保第 ``limit`` 条完整），停止拉取，再走
        ``_project_history_nodes_after``（丢弃边界碎片）。返回 ``(nodes<=limit, 是否还有更多)``。
        """
        after = int(after_seq)
        buf: list[dict] = []
        opened: set[str] = set()
        # 按页需求定事件页大小（≈6 事件/消息，覆盖 ~2×limit 消息），避免为小页拉 5000 事件。
        fetch_limit = min(_HISTORY_FETCH_PAGE_LIMIT,
                          max(64, int(limit) * 6 + 16))
        # 从 after-1 起拉取：把边界消息（node.seq == after）的真实开首事件纳入构建。
        # 首屏 after=-1 时无边界消息，且 gateway 不接受 after_seq<-1 → 夹到 -1。
        build_floor = max(-1, after - 1)
        cursor = build_floor
        for _ in range(_HISTORY_FETCH_MAX_PAGES):
            try:
                page = self.port.fetch_events(
                    session_id=session_id, after_seq=cursor, limit=fetch_limit)
            except Exception:  # noqa: BLE001
                break
            if not page:
                break
            buf.extend(page)
            for row in page:
                if row.get("type") in _MESSAGE_OPEN_TYPES:
                    mid = str((row.get("data") or {}).get("message_id") or "")
                    if mid and int(row.get("seq", -1)) > after:
                        opened.add(mid)
            cursor = max(int(row.get("seq", -1)) for row in page)
            # 已观测到 > limit 个不同**新**消息开首 ⇒ 前 limit 条必完整；停止拉取。
            if len(opened) > int(limit):
                break
            if len(page) < fetch_limit:
                break
        nodes = _project_history_nodes_after(buf, after, build_floor=build_floor)
        nodes.sort(key=lambda node: int(node.seq))
        return nodes[:int(limit)], len(nodes) > int(limit)


    def _session_is_active_locked(self, sess: SessionState, now_ms: int) -> bool:
        """活跃 run 判据（受保护，永不淘汰）。调用方已持 ``self._lock``。

        任一条成立即「活跃」：busy / worker 存活 / 有 pending / 有未完成 append
        （expected_next_seq）/ 非终态且持有 active lease（controller 判定或内存未到期）。
        """
        if sess.state == _BUSY:
            return True
        worker = sess.worker
        if worker is not None and worker.is_alive():
            return True
        if sess.pending:
            return True
        if sess.expected_next_seq is not None:
            return True
        # 终态 ⇒ B3 已释放 lease（active→released），不视为活跃；其余状态查 lease。
        if sess.state != _TERMINAL:
            if self.controller is not None:
                try:
                    lease = self.controller.lease(sess.session_id)
                except Exception:  # noqa: BLE001 - 判定不了就保守保护（不误淘汰）
                    return True
                if lease is not None and lease.state in ("active", "draining"):
                    return True
            if sess.lease_expires_at_ms and int(sess.lease_expires_at_ms) > int(now_ms) and \
                    sess.executor_id:
                return True
        return False

    def _enforce_session_bound_locked(self, keep: str | None = None) -> int:
        """超上限时按 LRU 淘汰非活跃会话；返回本轮淘汰数。调用方已持 ``self._lock``。

        - 只淘汰 ``state ∈ {terminal, idle}`` 且无活跃引用者（topology §八「终态/空闲会话」）；
        - 批量淘汰到低水位（``max_sessions - batch``）以摊薄扫描；``keep`` 永不淘汰；
        - 所有会话都活跃 → 记 ``sessions_evict_rejected_total`` 并保持现状（绝不误淘汰）；
        - ``max_sessions <= 0`` 或 shutdown 中 → 不动作（回退开关）。
        """
        max_sessions = int(getattr(self.config, "max_sessions", DEFAULT_MAX_SESSIONS) or 0)
        if max_sessions <= 0 or self._closing:
            return 0
        total = len(self._sessions)
        if total <= max_sessions:
            return 0
        ignore_active = bool(getattr(self.config, "session_evict_ignore_active", False)) or \
            _session_eviction_ignore_active()
        batch = max(1, max_sessions // 8)
        low = max(1, max_sessions - batch)
        need = max(1, total - low)
        now_ms = self.port.now_ms()
        candidates: list[tuple[float, str]] = []
        for sid, sess in self._sessions.items():
            if sid == keep:
                continue
            if not ignore_active and self._session_is_active_locked(sess, now_ms):
                continue
            candidates.append((float(sess.last_access_mono or 0.0), sid))
        if not candidates:
            self._counters["sessions_evict_rejected_total"] += 1
            return 0
        candidates.sort(key=lambda item: (item[0], item[1]))
        evicted = 0
        for _, sid in candidates:
            if evicted >= need:
                break
            sess = self._sessions.get(sid)
            if sess is None or sid == keep:
                continue
            if not ignore_active and self._session_is_active_locked(sess, now_ms):
                continue
            # 只删内存驻留；终态已 durable、lease 已由 B3 释放 → 不丢事务、不改语义。
            del self._sessions[sid]
            evicted += 1
        self._counters["sessions_evicted_total"] += evicted
        return evicted

    def _rebuild_readonly(self, session_id: str) -> SessionState | None:
        """B9 读面回落：从 durable 账本只读重建（不取 lease、不落缓存，保持有界）。

        与 ``adopt_session`` 的派生规则同源；返回仅供读面投影的临时 ``SessionState``。
        `executor_shard_id` / `executor_pid` 属运行时驻留字段（非 durable），重建后为 None。
        """
        try:
            events = self._fetch_session_events_full(session_id)
        except Exception:  # noqa: BLE001 - 读失败不伪装成存在
            return None
        if not events:
            return None
        created = next((row for row in events if row.get("type") == "session.created"), None)
        if created is None:
            return None
        last = events[-1]
        created_data = created.get("data") or {}
        terminal_rows = [row for row in events if row.get("type") == "session.terminal"]
        terminal = terminal_rows[-1] if terminal_rows else None
        closed = bool(terminal is not None and last.get("type") == "session.terminal")
        version = sum(1 for row in events if row.get("type") == "message.user") + len(terminal_rows)
        # Phase0 K3：投影最近一条 session.status 的 reason（lease 回收事实 rebuild 后仍可读）。
        status_rows = [row for row in events if row.get("type") == "session.status"]
        last_status_reason = None
        if status_rows:
            raw_reason = (status_rows[-1].get("data") or {}).get("reason")
            last_status_reason = raw_reason if isinstance(raw_reason, str) and raw_reason else None
        run_start_seq = 0
        if terminal_rows:
            last_i = max(i for i, row in enumerate(events)
                         if row.get("type") == "session.terminal")
            if last_i == len(events) - 1:
                prev = [i for i, row in enumerate(events[:last_i])
                        if row.get("type") == "session.terminal"]
                run_start_seq = int(events[prev[-1]]["seq"]) if prev else 0
            else:
                run_start_seq = int(events[last_i]["seq"])
        fencing_token = 1
        if closed and terminal is not None:
            try:
                fencing_token = int((terminal.get("data") or {}).get("fencing_token") or 1)
            except Exception:  # noqa: BLE001
                fencing_token = 1
        sess = SessionState(
            session_id=session_id,
            agent=str(created_data.get("agent") or "eureka"),
            model={"provider": str(created_data.get("model_provider") or "unknown"),
                   "model_id": str(created_data.get("model_id") or "unknown")},
            metadata={},
            created_at_ms=int(created.get("appended_at_ms") or 0),
            state=_TERMINAL if closed else _IDLE,
            version=int(version),
            seq=int(last.get("seq", -1)),
            fencing_token=fencing_token,
            run_start_seq=run_start_seq,
            terminal_reason=(terminal["data"].get("reason") if closed else None),
            terminal_event_id=(terminal.get("event_id") if closed else None),
            terminal_error_code=(terminal["data"].get("error_code") if closed else None),
            last_status_reason=last_status_reason,
            # 模块17 #3.3：账本重建时还原「中断(可续)」读面（lease_expired 回收 ≠ 死亡/终态；
            # 已收口的 interrupted 以显式 resumable 为准，旧账本回落持久 user 历史）。
            interrupted_resumable=_derive_interrupted_resumable(
                closed, terminal, events, last_status_reason),
            updated_at_ms=int(last.get("appended_at_ms") or 0),
            title=str(created_data.get("title") or ""),
            parent_id=str(created_data.get("parentID") or ""),
            repo_root=_created_repo_root(created_data),
            workspace_root_default=_default_workspace_root(self.config),
        )
        sess.messages = _project_history_nodes(events)
        sess.compaction = _project_compaction(events)
        sess.last_prompt_tokens = _latest_prompt_tokens_from_events(events)
        _apply_compaction_operation_overlay(sess, events)
        sess.metadata.update(_fork_lineage_metadata(created_data))
        _apply_binding_overlay(sess, _project_binding_events(events))
        with self._lock:
            self._counters["sessions_rebuilt_total"] += 1
        return sess

    def _get_or_rebuild_readonly(self, session_id: str) -> SessionState:
        """读面取会话：命中内存则返回；否则从账本只读重建（淘汰后回落）。"""
        with self._lock:
            sess = self._sessions.get(session_id)
            if sess is not None:
                sess.last_access_mono = time.monotonic()
        if sess is not None:
            return sess
        rebuilt = self._rebuild_readonly(session_id)
        if rebuilt is None:
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
        return rebuilt

    def _get_for_write(self, session_id: str) -> SessionState:
        """写面取会话：命中内存则返回；否则从账本接手（与 adopt 同语义，run 复活不破）。"""
        with self._lock:
            sess = self._sessions.get(session_id)
            if sess is not None:
                sess.last_access_mono = time.monotonic()
                return sess
        self.adopt_session({"session_id": session_id})
        return self._get(session_id)

    # ------------------------------------------------- f45 P6 agent binding
    def _registry(self) -> AgentRegistry:
        if self.agent_registry is not None:
            return self.agent_registry
        if self._agent_registry_lazy is None:
            self._agent_registry_lazy = AgentRegistry(self.config)
        return self._agent_registry_lazy

    def _runner_pool(self):
        """返回多 provider 池；未配置 provider 契约 → None（回退旧单 runner）。

        注意：契约**已配置但非法**时不在此处静默降级——``resolve`` 抛 typed
        ``ProviderContractError``（``_resolve_runner`` 转为可见的 ModelBlockedError）。
        """
        if self.provider_pool is not None:
            return self.provider_pool
        if self._provider_pool_lazy is not None:
            return self._provider_pool_lazy
        path = str(os.environ.get("EUREKA_PROVIDER_CONTRACT") or "").strip()
        if not path:
            return None
        from provider_runner_pool import ProviderRunnerPool
        self._provider_pool_lazy = ProviderRunnerPool(path)
        return self._provider_pool_lazy

    def _agent_profile(self, agent: str, *, allow_subagent: bool = False) -> dict:
        """校验 agent 并返回其绑定描述；未知 / 非法 / subagent-only → 400。"""
        text = str(agent or "").strip()
        if not text:
            raise ExecutionError("EUREKA_BAD_REQUEST", "agent 不得为空",
                                 details={"field": "agent"})
        if text.lower() in _BUILTIN_SESSION_AGENTS:
            return {"agent_model": None, "agent_variant": None, "lock_model": False,
                    "lock_variant": False, "restrict_tools": False, "allowed_tools": []}
        try:
            record = self._registry().get_agent(text)
        except AgentRegistryError as exc:
            raise ExecutionError("EUREKA_BAD_REQUEST", f"未知或非法 agent: {text}",
                                 details={"field": "agent", "agent_error": exc.code}) from exc
        except Exception as exc:  # noqa: BLE001 - registry 不可用 → fail-loud（不静默）
            raise ExecutionError("EUREKA_BAD_REQUEST", f"agent registry 不可用: {text}",
                                 details={"field": "agent",
                                          "reason": type(exc).__name__}) from exc
        if record.get("mode") == "subagent" and not allow_subagent:
            raise ExecutionError("EUREKA_BAD_REQUEST",
                                 "subagent 模式 agent 不能直接绑定到会话",
                                 details={"field": "agent", "mode": "subagent"})
        eureka = record.get("eureka") or {}
        return {
            "agent_model": record.get("model"),
            "agent_variant": record.get("variant"),
            "lock_model": bool(eureka.get("lock_model")),
            "lock_variant": bool(eureka.get("lock_variant")),
            "restrict_tools": bool(eureka.get("restrict_tools")),
            "allowed_tools": [str(item) for item in (eureka.get("allowed_tools") or [])
                              if isinstance(item, str)],
        }

    def _apply_agent_profile(self, sess: SessionState, agent: str) -> dict:
        profile = self._agent_profile(agent)
        sess.agent = str(agent).strip()
        sess.agent_model = profile["agent_model"]
        sess.agent_variant = profile["agent_variant"]
        sess.lock_model = profile["lock_model"]
        sess.lock_variant = profile["lock_variant"]
        sess.restrict_tools = profile["restrict_tools"]
        sess.allowed_tools = list(profile["allowed_tools"])
        return profile

    def _agent_record(self, agent: str) -> dict | None:
        text = str(agent or "").strip()
        if not text or text.lower() in _BUILTIN_SESSION_AGENTS:
            return None
        try:
            return self._registry().get_agent(text)
        except Exception:  # noqa: BLE001 - 未知 / registry 故障 → 视为不可解析
            return None

    @staticmethod
    def _normalize_model(raw: Any, fallback_provider: str = "") -> dict:
        """把绑定请求的 model 归一为 ``{provider, model_id}``；非法 → 400。"""
        if isinstance(raw, str):
            text = raw.strip()
            if not text:
                raise ExecutionError("EUREKA_BAD_REQUEST", "model 不得为空",
                                     details={"field": "model"})
            if "/" in text or ":" in text:
                sep = ":" if ":" in text else "/"
                provider, _, model_id = text.partition(sep)
                if provider.strip() and model_id.strip():
                    return {"provider": provider.strip(), "model_id": model_id.strip()}
            provider = fallback_provider.strip()
            if not provider:
                raise ExecutionError("EUREKA_BAD_REQUEST", "model 缺少 provider 前缀",
                                     details={"field": "model"})
            return {"provider": provider, "model_id": text}
        if not isinstance(raw, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "model 必须是 object 或字符串",
                                 details={"field": "model"})
        provider = raw.get("provider") or raw.get("providerID")
        model_id = raw.get("model_id") or raw.get("modelID") or raw.get("id")
        if not isinstance(provider, str) or not provider.strip():
            provider = fallback_provider
        if not isinstance(provider, str) or not provider.strip():
            raise ExecutionError("EUREKA_BAD_REQUEST", "model.provider 缺失",
                                 details={"field": "model.provider"})
        if not isinstance(model_id, str) or not model_id.strip():
            raise ExecutionError("EUREKA_BAD_REQUEST", "model.model_id 缺失",
                                 details={"field": "model.model_id"})
        return {"provider": provider.strip(), "model_id": model_id.strip()}

    @staticmethod
    def _normalize_variant(raw: Any) -> str | None:
        if raw is None:
            return None
        if not isinstance(raw, str):
            raise ExecutionError("EUREKA_BAD_REQUEST", "variant 必须是字符串或 null",
                                 details={"field": "variant"})
        return raw.strip() or None

    def _binding_event_data(self, sess: SessionState, *, source: str) -> dict:
        return {
            "session_id": sess.session_id,
            "agent": sess.agent,
            "agent_model": sess.agent_model,
            "agent_variant": sess.agent_variant,
            "lock_model": bool(sess.lock_model),
            "lock_variant": bool(sess.lock_variant),
            "restrict_tools": bool(sess.restrict_tools),
            "allowed_tools": list(sess.allowed_tools),
            "source": source,
            "bound_at_ms": self.port.now_ms(),
        }

    def _model_event_data(self, sess: SessionState, *, source: str) -> dict:
        model = sess.model if isinstance(sess.model, dict) else {}
        return {
            "session_id": sess.session_id,
            "provider": str(model.get("provider") or ""),
            "model_id": str(model.get("model_id") or ""),
            "variant": sess.variant,
            "source": source,
            "selected_at_ms": self.port.now_ms(),
        }

    def _durable_append_locked(self, sess: SessionState, event_type: str,
                               data: dict) -> None:
        """在会话写锁内追加一条 durable 绑定事件（必要时临时取租约）。

        说明：终态会话的 run 租约已释放，但绑定需要 durable 落账；此处**临时**
        取一个租约用于 append，写后立即释放，保持「terminal ⇒ lease released」不变式。
        删除临界区（``purging``）fail-closed 拒绝（防绑定/压缩收口等回写复活）。
        """
        if bool(getattr(sess, "purging", False)):
            raise ExecutionError("EUREKA_SESSION_CONFLICT", "会话正在删除（purging）",
                                 sess.session_id, {"reason": "purging"})
        temp_lease = None
        if self.controller is not None:
            try:
                self._maybe_renew_locked(sess)
            except Exception:  # noqa: BLE001 - 续租失败不阻断，下面按 lease 状态补取
                pass
            try:
                lease = self.controller.lease(sess.session_id)
            except Exception:  # noqa: BLE001
                lease = None
            if lease is None or lease.state not in ("active", "draining"):
                shard_id = sess.shard_id or (
                    self.pool.place(sess.session_id) if self.pool is not None else None)
                lease = self.controller.acquire(sess.session_id, shard_id)
                sess.fencing_token = int(lease.fencing_token)
                sess.lease_expires_at_ms = int(lease.expires_at_ms)
                sess.executor_id = lease.executor_id
                if lease.shard_id != sess.shard_id:
                    if self.pool is not None:
                        try:
                            self.pool.migrate_session(sess.session_id, lease.shard_id)
                        except Exception:  # noqa: BLE001
                            pass
                    sess.shard_id = lease.shard_id
                temp_lease = lease
        try:
            result = self.port.append(Envelope(
                aggregate_id=sess.session_id,
                type=event_type,
                data=data,
                fencing_token=sess.fencing_token,
                expected_seq=sess.expected_next_seq,
            ))
            sess.expected_next_seq = None
            self._apply_append(sess, result)
        finally:
            if temp_lease is not None and self.controller is not None:
                try:
                    self.controller.release(
                        sess.session_id, int(sess.fencing_token),
                        executor_id=temp_lease.executor_id,
                        shard_id=temp_lease.shard_id)
                except Exception:  # noqa: BLE001 - 释放失败不改绑定结果
                    pass

    def effective_tool_names(self, session: Any) -> set:
        """本轮可下发 / 可用的工具名集合（单一来源；dispatch 二次校验在 P8）。

        - 未绑定 / 内置 agent（含 eureka / 治理三族）→ 全量；
        - ``restrict_tools=False`` → 全量；
        - ``restrict_tools=True`` → ``ALLOWED_TOOL_NAMES ∩ allowed_tools``；
        - 未知 agent（自定义但当前不可解析）→ 拒绝全部（fail-closed，不静默给全量）。
        """
        if isinstance(session, str):
            sess = self._sessions.get(session)
        else:
            sess = session
        if sess is None:
            return set()
        agent = str(getattr(sess, "agent", "") or "").strip()
        if not agent or agent.lower() in _BUILTIN_SESSION_AGENTS:
            return set(ALLOWED_TOOL_NAMES)
        if self._agent_record(agent) is None:
            return set()
        if not bool(getattr(sess, "restrict_tools", False)):
            return set(ALLOWED_TOOL_NAMES)
        allowed = set(getattr(sess, "allowed_tools", []) or [])
        return {name for name in ALLOWED_TOOL_NAMES if name in allowed}

    @staticmethod
    def _split_locked_model(model: str, fallback_provider: str) -> tuple[str, str]:
        text = str(model or "").strip()
        if "/" in text or ":" in text:
            sep = ":" if ":" in text else "/"
            provider, _, model_id = text.partition(sep)
            if provider.strip() and model_id.strip():
                return provider.strip(), model_id.strip()
        return fallback_provider, text

    def _effective_model(self, sess: SessionState) -> tuple[str, str, str | None]:
        """解析本轮 provider / model_id / variant（锁覆盖 > 会话绑定）。"""
        model = sess.model if isinstance(sess.model, dict) else {}
        provider = str(model.get("provider") or "")
        model_id = str(model.get("model_id") or "")
        variant = getattr(sess, "variant", None)
        if bool(getattr(sess, "lock_model", False)):
            locked = getattr(sess, "agent_model", None)
            if not isinstance(locked, str) or not locked.strip():
                raise ModelBlockedError(
                    "agent_model_locked_missing",
                    f"agent {sess.agent!r} lock_model=true 但未声明 model（不回落会话模型）")
            provider, model_id = self._split_locked_model(locked, provider)
        if bool(getattr(sess, "lock_variant", False)):
            locked_variant = getattr(sess, "agent_variant", None)
            if not isinstance(locked_variant, str) or not locked_variant.strip():
                raise ModelBlockedError(
                    "agent_variant_locked_missing",
                    f"agent {sess.agent!r} lock_variant=true 但未声明 variant（不回落会话）")
            variant = locked_variant.strip()
        return provider, model_id, variant

    def _resolve_runner(self, sess: SessionState) -> tuple[Any, dict | None]:
        """返回 (runner, options)：配置 provider 契约时经池解析；否则旧单 runner。"""
        pool = self._runner_pool()
        if pool is None:
            return self.runner, None
        provider, model_id, variant = self._effective_model(sess)
        try:
            resolved = pool.resolve(provider, model_id, variant)
        except ProviderContractError as exc:
            # typed 错误可见（不回落 self.runner / 其它 provider）。
            raise ModelBlockedError(exc.code, exc.message) from exc
        return resolved.runner, resolved.options

    def _context_limit_for_session(self, sess: SessionState) -> int | None:
        """当前会话有效 provider/model 的合法 ``limit.context``；不可得 → None。

        唯一来源 = provider 契约池只读 ``context_limit``；legacy 单 runner（无池）→ None；
        非法/缺失/解析失败一律 None（**不默认兜底**）。
        """
        pool = self._runner_pool()
        if pool is None:
            return None
        getter = getattr(pool, "context_limit", None)
        if not callable(getter):
            return None
        try:
            provider, model_id, _variant = self._effective_model(sess)
            value = getter(provider, model_id)
        except Exception:  # noqa: BLE001 - 上下文窗口不可读 = 不自动压缩
            return None
        return _positive_int_value(value)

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
        if agent is None:
            agent = "eureka"  # f45 P6：缺省绑定内置 eureka（旧行为不变）
        if not isinstance(agent, str) or not agent.strip():
            raise ExecutionError("EUREKA_BAD_REQUEST", "agent 缺失或类型错", details={"field": "agent"})
        agent = agent.strip()
        if not isinstance(model, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "model 缺失或类型错", details={"field": "model"})
        normalized_model = self._normalize_model(model)
        provider = normalized_model["provider"]
        model_id = normalized_model["model_id"]
        variant = self._normalize_variant(model.get("variant"))
        if metadata is not None and not isinstance(metadata, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "metadata 必须是 object|null", details={"field": "metadata"})
        metadata = dict(metadata or {})

        # W6-A（add-only）：会话级工作目录。优先 location.directory，其次
        # metadata.workspace_root；无则空（旧行为不变）。非法 → 显式拒绝（不静默）。
        root = ""
        root_field = ""
        location = body.get("location")
        if isinstance(location, dict):
            loc_dir = location.get("directory")
            if isinstance(loc_dir, str) and loc_dir.strip():
                root = loc_dir.strip()
                root_field = "location.directory"
        if not root:
            meta_root = metadata.get("workspace_root")
            if isinstance(meta_root, str) and meta_root.strip():
                root = meta_root.strip()
                root_field = "metadata.workspace_root"
        if root:
            if not (os.path.isabs(root) and os.path.isdir(root)):
                raise ExecutionError("EUREKA_BAD_REQUEST", "工作目录非法",
                                     details={"field": root_field})
            metadata.setdefault("workspace_root", root)
            # 第二批③：会话工作区根一确定 → 后台预热 manifest（非阻塞；失败静默）。
            _warm_search_manifest(root)

        # R-1-b：独立读取会话来历（不经 `_public_metadata`，不并入父子锚白名单）。
        # 仅合法值投影到 session.created 的 info 顶层 + data 顶层；缺省/未知不写。
        raw_session_kind = metadata.get("session_kind")
        session_kind = (
            raw_session_kind
            if isinstance(raw_session_kind, str) and raw_session_kind in _SESSION_KIND_VALUES
            else None
        )

        # P11（add-only）：委派子会话的两个锚点。
        # - title：核 task 签名形态 `<description> (@<agent> subagent)`（桥合成器判据）；
        # - parentID：父会话 id（桥/CHERRY 的委派归属锚）。
        # 兼容既有调用形态：顶层缺省时回退 metadata.parent_session_id / metadata.title。
        raw_title = body.get("title")
        if raw_title is None and isinstance(metadata.get("title"), str):
            raw_title = metadata.get("title")
        title = raw_title.strip()[:200] if isinstance(raw_title, str) else ""
        raw_parent = body.get("parentID")
        if raw_parent is None:
            raw_parent = body.get("parent_id")
        if raw_parent is None:
            raw_parent = metadata.get("parent_session_id")
        parent_id = ""
        if raw_parent is not None:
            if not isinstance(raw_parent, str) or not SESSION_RE.match(raw_parent):
                raise ExecutionError("EUREKA_BAD_REQUEST", "parentID 格式非法",
                                     details={"field": "parentID"})
            parent_id = raw_parent
        if parent_id:
            metadata.setdefault("parent_session_id", parent_id)
        if title:
            metadata.setdefault("title", title)

        raw_sid = body.get("session_id")
        if raw_sid is None:
            session_id = new_session_id()
        elif isinstance(raw_sid, str) and SESSION_RE.match(raw_sid):
            session_id = raw_sid
        else:
            raise ExecutionError("EUREKA_BAD_REQUEST", "session_id 格式非法", details={"field": "session_id"})

        model_key = {"provider": provider, "model_id": model_id}
        # f45 P6：校验 agent 并派生锁定/工具描述。subagent-only agent 仅允许作为
        # task 子会话（有 parentID）出生；直接会话绑定 → 400（V8）。
        agent_profile = self._agent_profile(agent, allow_subagent=bool(parent_id))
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
                info_block = {
                    "id": session_id,
                    "agent": agent,
                    "title": title or None,
                    "parentID": parent_id or None,
                    "model": {"id": model_id, "providerID": provider},
                    # FIX（2026-11-18）：出生事件 info 携带安全白名单 metadata——
                    # 治理 spawn 的 parentCherryId 随核 session 持久化，SSE 丢弃后
                    # 镜像登记可经事件或读面自愈父锚（不伪造 kernel parentID）。
                    "metadata": _public_metadata(metadata) or None,
                }
                created_data = {
                    "session_id": session_id,
                    "agent": agent,
                    "model_provider": provider,
                    "model_id": model_id,
                    "created_at_ms": self.port.now_ms(),
                    # P11（add-only）：出生即带委派锚 + opencode `info` 投影
                    # （桥 TaskSubagentSynthesizer 消费 data.info；扁平字段供读面直取）。
                    "title": title or None,
                    "parentID": parent_id or None,
                    "info": info_block,
                    # W6-A（add-only）：工作目录随出生事实持久化（可跨分片恢复）。
                    "workspace_root": root or None,
                }
                # R-1-b（add-only）：合法 session_kind 才写 info 顶层 + data 顶层；
                # 缺省/未知不写（不伪造，消费方兜底 spawn）。
                if session_kind:
                    created_data["session_kind"] = session_kind
                    info_block["session_kind"] = session_kind
                # 契约 6：fork 来历三元组随出生事实持久化（data 顶层），供重建恢复。
                for key in _FORK_LINEAGE_KEYS:
                    value = metadata.get(key)
                    if value is not None and value != "":
                        created_data[key] = value
                try:
                    result = self.port.append(Envelope(
                        aggregate_id=session_id,
                        type="session.created",
                        data=created_data,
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
                title=title,
                parent_id=parent_id,
                repo_root=root,
                workspace_root_default=_default_workspace_root(self.config),
                # f45 P6：创建即固化 agent 描述（锁定 / 工具限制随会话保持，J4）。
                agent_model=agent_profile["agent_model"],
                agent_variant=agent_profile["agent_variant"],
                lock_model=agent_profile["lock_model"],
                lock_variant=agent_profile["lock_variant"],
                restrict_tools=agent_profile["restrict_tools"],
                allowed_tools=list(agent_profile["allowed_tools"]),
                variant=variant,
            )
            sess.last_access_mono = time.monotonic()
            self._sessions[session_id] = sess
            self._enforce_session_bound_locked(keep=session_id)
            if self.pool is not None and shard_id:
                self.pool.bind_session(session_id, shard_id)
            return 201, sess.creation_frame()

    def _fork_lock_for(self, child_id: str) -> threading.Lock:
        """取（或惰性创建）某 child_id 的进程内 fork 互斥锁。"""
        with self._fork_guard:
            lock = self._fork_locks.get(child_id)
            if lock is None:
                lock = threading.Lock()
                self._fork_locks[child_id] = lock
            return lock

    def _fork_idempotent_result(self, session_id: str,
                                child_id: str,
                                message_id: str | None = None) -> tuple[int, dict] | None:
        """持该 child_id 的 fork 锁时调用：已存在则幂等解析（否则 None）。

        - 不存在 → ``None``（调用方继续 create+copy）。
        - 存在且为 **fork 子会话**且非 ``terminal failed`` → ``(201, creation_frame)``；
        - 存在但**非 fork 子会话** → 409（防误传任意已存在会话）；
        - 存在但 ``terminal && terminal_reason=="failed"`` → 409（失败会话不得伪装成功）。
        - 契约 7：新式 fork 子会话（durable 带 ``fork_mode``）来源 messageID 不一致 → 409；
          legacy 子会话（无 ``fork_mode``）保持 201 幂等，不无故 409。
        """
        created_row = self._existing_created_event(child_id, strict=True)
        in_memory = self.exists(child_id)
        if created_row is None and not in_memory:
            return None
        sess = self._get_or_rebuild_readonly(child_id)
        row_data = (created_row or {}).get("data") or {}
        kind = row_data.get("session_kind")
        if kind is None:
            kind = (sess.metadata or {}).get("session_kind")
        if kind != "fork":
            raise ExecutionError(
                "EUREKA_SESSION_CONFLICT", "fork session_id 已存在且非 fork 子会话（拒绝复用）",
                session_id, {"field": "session_id", "child_id": child_id})
        if sess.state == _TERMINAL and sess.terminal_reason == "failed":
            raise ExecutionError(
                "EUREKA_SESSION_CONFLICT", "fork 子会话创建失败，请重试",
                session_id, {"field": "session_id", "child_id": child_id})
        recorded_mode = row_data.get("fork_mode")
        if recorded_mode is None:
            recorded_mode = (sess.metadata or {}).get("fork_mode")
        if recorded_mode is not None:
            recorded_source = row_data.get("fork_source_message_id")
            if recorded_source is None:
                recorded_source = (sess.metadata or {}).get("fork_source_message_id")
            normalized_recorded = recorded_source or None
            if normalized_recorded != message_id:
                raise ExecutionError(
                    "EUREKA_SESSION_CONFLICT",
                    "fork 子会话的显式 session_id 已用于另一来源消息",
                    session_id, {"field": "messageID", "child_id": child_id,
                                 "recorded_message_id": normalized_recorded,
                                 "request_message_id": message_id})
        return 201, {**sess.creation_frame(), "id": child_id}

    def fork_session(self, session_id: str, body: Any) -> tuple[int, dict]:
        """分叉会话：复制父会话 durable 历史（可到 messageID 之前）到新会话。

        幂等（显式 ``session_id``）：同一 child_id 的并发 / HTTP 重试请求经 per-child 锁
        串行化，覆盖「预检 → create_session → 复制完成」整段；重试在锁内命中已完成的
        fork 子会话即返回其 creation_frame（201），不再 409 / 不二次复制。非 fork 已存在
        会话仍 409；terminal failed 的 fork 子会话仍 409。未显式带 session_id 时行为不变。
        """
        if not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object")
        raw_child = body.get("session_id")
        explicit_child: str | None = None
        if isinstance(raw_child, str) and SESSION_RE.match(raw_child):
            explicit_child = raw_child
        if explicit_child is not None:
            if explicit_child == session_id:
                raise ExecutionError("EUREKA_BAD_REQUEST", "fork 子会话 id 不得与父会话相同",
                                     session_id, {"field": "session_id"})
            lock = self._fork_lock_for(explicit_child)
            with lock:
                return self._fork_create_and_copy(session_id, body, explicit_child)
        return self._fork_create_and_copy(session_id, body, None)

    def _fork_create_and_copy(self, session_id: str, body: Any,
                              explicit_child: str | None) -> tuple[int, dict]:
        """fork 主体：读父历史 → 解析边界/压缩模式 → 幂等预检 → create_session → 复制。

        explicit_child 非空时假定调用方已持该 child_id 的 fork 锁（并发/重试串行化）。
        语义对齐 legacy opencode ``Session.fork``：新 ``ses_``、标题 ``原题 (fork #n)``、
        承继 agent/最新 model/workspace_root、``parentID=parent``；复制白名单消息事件并
        重映射 message_id / part_id（tool_call_id 保持不变以维持 tool.call/result 与
        assistant.tool_calls 对齐）。

        ``messageID``（兼容 ``messageId``）语义（2026-12-11 用户裁决）：
        - 普通过消息 id → 复制目标消息**之前**（exclusive，boundary = message.user /
          message.assistant 事件 seq；并额外跳过目标 message_id 的所有行）；
        - ``cmp_`` 前缀 → summary target，匹配 durable ``session.compaction.operation_id``；
        - 未给出 → 无压缩时全量原始复制；有 applied compaction 时有效模式全量。
        有 applied compaction 时按「混合有效上下文」：压缩点后 fork 复制摘要（upto_seq=0）
        + 压缩后消息；压缩点前 fork 复制原始消息、不复制摘要。
        父会话不存在 / messageID 不存在 / 无 summary 且无可复制历史 → 显式 4xx（fail-closed）；
        父 busy / compacting → 409。
        """
        if not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object")
        if self._session_purging(session_id):
            raise ExecutionError(
                "EUREKA_SESSION_CONFLICT", "父会话正在删除（purging）禁止 fork",
                session_id, {"reason": "purging"})
        raw_message_id = body.get("messageID")
        if raw_message_id is None:
            raw_message_id = body.get("messageId")
        message_id = None
        if raw_message_id is not None:
            if not isinstance(raw_message_id, str) or not raw_message_id.strip():
                raise ExecutionError("EUREKA_BAD_REQUEST", "messageID 必须是非空字符串",
                                     session_id, {"field": "messageID"})
            message_id = raw_message_id.strip()
            # 渲染层回合键前缀 `round_<kernel msg id>`：客户端通常已剥，服务端兜底再剥。
            if message_id.startswith("round_"):
                message_id = message_id[len("round_"):]
            if not message_id:
                raise ExecutionError("EUREKA_BAD_REQUEST", "messageID 必须是非空字符串",
                                     session_id, {"field": "messageID"})

        # D3：strict 读取父历史——读失败 / 可能截断一律 fail-closed，不静默 201。
        events = self._fetch_session_events_full(session_id, strict=True)
        created = next((row for row in events if row.get("type") == "session.created"), None)
        if created is None:
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
        created_data = created.get("data") or {}
        agent = str(created_data.get("agent") or "eureka")
        provider = str(created_data.get("model_provider") or "")
        model_id = str(created_data.get("model_id") or "")
        if not provider or not model_id:
            raise ExecutionError("EUREKA_BAD_REQUEST", "父会话模型信息缺失", session_id,
                                 {"field": "model"})

        is_summary_target = bool(
            message_id is not None and message_id.startswith("cmp_"))
        boundary: int | None = None
        if message_id is not None and not is_summary_target:
            # 契约 1：boundary = 目标消息的 message.user / message.assistant 事件 seq
            # （不取 part / tool 的 min seq，防流式 part 先落账导致边界漂移）。
            # 间歇性窗口：目标消息可能尚未 durable 落账，最多重读 3 次（0.15s，strict）。
            for attempt in range(4):
                seqs: list[int] = []
                for row in events:
                    if row.get("type") not in ("message.user", "message.assistant"):
                        continue
                    data = row.get("data")
                    if isinstance(data, dict) and data.get("message_id") == message_id:
                        try:
                            seqs.append(int(row.get("seq", -1)))
                        except (TypeError, ValueError):
                            continue
                if seqs:
                    boundary = min(seqs)
                    break
                if attempt < 3:
                    time.sleep(0.15)
                    events = self._fetch_session_events_full(session_id, strict=True)
            if boundary is None:
                raise ExecutionError("EUREKA_BAD_REQUEST", "fork messageID 不存在",
                                     session_id, {"field": "messageID",
                                                  "message_id": message_id})

        # 契约 3/4：解析 applied compaction 与复制模式（raw / effective / full）。
        compaction = _project_compaction(events)
        copy_summary: dict | None = None
        lower_exclusive: int | None = None
        upper_exclusive: int | None = None
        if is_summary_target:
            target_summary: dict | None = None
            for row in events:
                if row.get("type") != EVENT_COMPACTION_COMMITTED:
                    continue
                data = row.get("data") or {}
                if data.get("operation_id") != message_id:
                    continue
                snapshot = _compaction_snapshot_from_row(row)
                if snapshot is not None:
                    target_summary = snapshot
            if target_summary is None:
                raise ExecutionError("EUREKA_BAD_REQUEST", "fork messageID 不存在",
                                     session_id, {"field": "messageID",
                                                  "message_id": message_id})
            copy_summary = target_summary
            lower_exclusive = int(target_summary["upto_seq"])
            mode = "effective"
        elif compaction is not None and (
                boundary is None or boundary > int(compaction["upto_seq"])):
            # 有效模式：压缩点后 boundary（或全量）= 摘要 + 压缩后消息。
            copy_summary = compaction
            lower_exclusive = int(compaction["upto_seq"])
            upper_exclusive = boundary
            mode = "effective"
        else:
            # 原始模式（无压缩 / boundary 落在压缩点之前）：复制 boundary 前原始消息。
            upper_exclusive = boundary
            mode = "raw" if boundary is not None else "full"

        # 契约 8：父 busy / compacting → 409（只读重建/读面判定，不抢租约，create 前）。
        parent = self._get_or_rebuild_readonly(session_id)
        with parent.lock:
            parent_state = parent.state
            parent_compacting = parent.compaction_state == "compacting"
            parent_purging = bool(getattr(parent, "purging", False))
        if parent_purging:
            raise ExecutionError(
                "EUREKA_SESSION_CONFLICT", "父会话正在删除（purging）禁止 fork",
                session_id, {"reason": "purging"})
        if parent_state == _BUSY or parent_compacting:
            reason = "busy" if parent_state == _BUSY else "compacting"
            raise ExecutionError(
                "EUREKA_SESSION_CONFLICT", f"父会话 {reason} 禁止 fork",
                session_id, {"reason": reason})

        # 契约 9：child 采用父最新 model.selected（durable 绑定投影，读面一致）。
        binding = _project_binding_events(events)
        latest_model = binding.get("model")
        if isinstance(latest_model, dict):
            provider = str(latest_model.get("provider") or provider)
            model_id = str(latest_model.get("model_id") or model_id)
        latest_variant = binding.get("variant") if "variant" in binding else None

        create_body: dict[str, Any] = {
            "agent": agent,
            "model": {"provider": provider, "model_id": model_id},
            "title": _fork_title(str(created_data.get("title") or "")),
            # fork 是根对话分支：parentID 必须为空（不写 create_body["parentID"]）；
            # 父锚改由 metadata.fork_parent_session_id 承载（见下方 metadata）。
        }
        if latest_variant:
            create_body["model"]["variant"] = latest_variant
        if explicit_child is not None:
            create_body["session_id"] = explicit_child
        metadata: dict[str, Any] = {
            "session_kind": "fork",
            "fork_parent_session_id": session_id,
            "fork_source_message_id": message_id or "",
            "fork_boundary_seq": boundary if boundary is not None else "",
            "fork_mode": mode,
        }
        workspace_root = _created_repo_root(created_data)
        if workspace_root:
            metadata["workspace_root"] = workspace_root
        create_body["metadata"] = metadata

        # 幂等预检（调用方已持该 child_id 的 fork 锁）：已存在的 fork 子会话 → 直接返回；
        # 非 fork 已存在会话 / terminal failed / 来源消息不一致 → 409。
        if explicit_child is not None:
            existing = self._fork_idempotent_result(
                session_id, explicit_child, message_id)
            if existing is not None:
                return existing

        # 契约 1/2/3：筛选最终复制行（exclusive + 目标 message_id 全排 + 压缩裁剪）。
        copied: list[dict] = []
        for row in events:
            etype = str(row.get("type") or "")
            if etype not in _FORK_COPY_TYPES:
                continue
            try:
                seq = int(row.get("seq", -1))
            except (TypeError, ValueError):
                continue
            if upper_exclusive is not None and not seq < upper_exclusive:
                continue
            if lower_exclusive is not None and not seq > lower_exclusive:
                continue
            data = row.get("data") or {}
            # 隐藏压缩 opener 不复制（否则子会话继承一条空 user 消息）。
            if etype == "message.user" and data.get("compaction"):
                continue
            # 契约 1/2：跳过目标 message_id 的所有行（防流式 part 先于 assistant 泄漏）。
            if message_id is not None and data.get("message_id") == message_id:
                continue
            copied.append(row)

        # 契约 5：无摘要且无任何可复制消息 → 400，且不得创建 child（先判后建）。
        if copy_summary is None and not _project_history_nodes(copied):
            raise ExecutionError(
                "EUREKA_BAD_REQUEST", "fork target has no copyable history",
                session_id, {"field": "messageID", "message_id": message_id})

        create_status, frame = self.create_session(create_body)
        child_id = str(frame.get("session_id") or "")
        # 保留 create_session 200 / 误传父 id 的竞态兜底（建会话后二次判定）。
        if child_id and child_id == session_id:
            raise ExecutionError("EUREKA_BAD_REQUEST", "fork 子会话 id 不得与父会话相同",
                                 session_id, {"field": "session_id"})
        if create_status == 200:
            raise ExecutionError("EUREKA_SESSION_CONFLICT",
                                 "fork session_id 已存在（拒绝重复复制）", session_id,
                                 {"field": "session_id"})
        child = self._get(child_id)

        message_map: dict[str, str] = {}
        part_map: dict[str, str] = {}
        user_count = 0
        try:
            with child.lock:
                # 契约 3/4：有效模式先把映射后的摘要落为 child 的 session.compaction
                # （upto_seq=0：child 的全部复制消息都在摘要之后，模型回放 = 摘要 + 全部消息）。
                if copy_summary is not None:
                    self._maybe_renew_locked(child)
                    synthetic_op_id = new_compaction_operation_id()
                    comp_data = {
                        "operation_id": synthetic_op_id,
                        "summary": copy_summary["summary"],
                        "upto_seq": 0,
                        "provider": copy_summary.get("provider"),
                        "model_id": copy_summary.get("model_id"),
                        "status": "committed",
                        "initiator": "agent",
                        "auto": False,
                    }
                    result = self.port.append(Envelope(
                        aggregate_id=child_id,
                        type=EVENT_COMPACTION_COMMITTED,
                        data=comp_data,
                        fencing_token=child.fencing_token,
                    ))
                    self._apply_append(child, result)
                    child.compaction = {
                        "summary": copy_summary["summary"],
                        "upto_seq": 0,
                        "provider": copy_summary.get("provider"),
                        "model_id": copy_summary.get("model_id"),
                        "operation_id": synthetic_op_id,
                    }
                    # 契约 3/4 + GUI：合成 operation 视图（无 lifecycle 事件，但摘要块 /
                    # cmp_ fork 依赖 GET /compaction 的 operation）。started_at_ms=0 ⇒
                    # findCompactionBoundaryMessageId 不选中任何已复制消息（摘要置于顶部）。
                    now_ms = self.port.now_ms()
                    child.compaction_state = "succeeded"
                    child.compaction_operation_id = synthetic_op_id
                    child.compaction_summary = copy_summary["summary"]
                    child.compaction_upto_seq = 0
                    child.compaction_phase = None
                    child.compaction_error = None
                    child.compaction_started_at_ms = 0
                    child.compaction_updated_at_ms = now_ms
                    child.compaction_initiator = "agent"
                for index, row in enumerate(copied):
                    # 长历史复制可能跨越 lease TTL（默认 30s）：周期续租，避免中途过期后
                    # 后续 append 触发 EUREKA_FENCING_STALE 留下半复制子会话。续租失败上抛
                    # （fail-closed，不吞）；`_maybe_renew_locked` 仅在接近过期时真正 renew。
                    if index % 64 == 0:
                        self._maybe_renew_locked(child)
                    etype = str(row.get("type") or "")
                    data = dict(row.get("data") or {})
                    # 隐藏压缩 opener 不复制（否则子会话继承一条空 user 消息）。
                    if etype == "message.user" and data.get("compaction"):
                        continue
                    # 2026-12-16：消息级时间戳随复制保留。readmodel rm_message.created_at_ms
                    # 优先取 data.created_at_ms，缺省回落 fork 时 appended_at_ms；生产
                    # message.user 原事件无该字段 → child 内 user 晚于 assistant，GUI 按
                    # createdAt 排序逆序（45/432 处）。缺省时回填源行 appended_at_ms；
                    # 已有有效 int 不覆盖。
                    if etype in ("message.user", "message.assistant"):
                        ts = data.get("created_at_ms")
                        if isinstance(ts, bool) or not isinstance(ts, int):
                            src_ts = row.get("appended_at_ms")
                            if isinstance(src_ts, int) and not isinstance(src_ts, bool):
                                data["created_at_ms"] = src_ts
                    old_mid = data.get("message_id")
                    if isinstance(old_mid, str) and old_mid:
                        new_mid = message_map.get(old_mid)
                        if new_mid is None:
                            new_mid = new_message_id()
                            message_map[old_mid] = new_mid
                        data["message_id"] = new_mid
                    old_pid = data.get("part_id")
                    if isinstance(old_pid, str) and old_pid:
                        new_pid = part_map.get(old_pid)
                        if new_pid is None:
                            new_pid = new_part_id()
                            part_map[old_pid] = new_pid
                        data["part_id"] = new_pid
                    result = self.port.append(Envelope(
                        aggregate_id=child_id,
                        type=etype,
                        data=data,
                        fencing_token=child.fencing_token,
                    ))
                    self._apply_append(child, result)
                    if etype == "message.user":
                        user_count += 1
                child.version = user_count
                child.messages = self._full_history_nodes(child_id)
                child.messages_evicted_upto_seq = -1
        except BaseException:
            # D2：复制中途失败不得留下 idle + 半复制子会话；best-effort 收口为
            # terminal(failed)。terminate 自身失败时吞掉并原样上抛主异常。
            # 收口前 best-effort 重建读面消息，使失败子会话的 /message 与 durable 部分一致。
            try:
                with child.lock:
                    child.messages = self._full_history_nodes(child_id)
                    child.messages_evicted_upto_seq = -1
            except BaseException:  # noqa: BLE001 - 读面重建失败不阻断收口
                pass
            try:
                self._terminate_locked(
                    child, "failed", error_code="fork_copy_failed",
                    error_details={"stage": "copy"})
            except BaseException:  # noqa: BLE001 - 不遮蔽主异常
                pass
            raise
        return 201, {**child.creation_frame(), "id": child_id}

    def _placement_for(self, session_id: str) -> str | None:
        if self.pool is None:
            return None
        return self.pool.place(session_id)

    def _preferred_shard_for(self, session_id: str) -> str | None:
        """接手/续跑选分片：优先沿用**仍 active** 的租约分片，否则按放置器。

        生产语义不变（终态租约已 release ⇒ 回落 placement）；仅保证「接管同一会话」时
        executor 身份与遗留 active 租约一致，避免自持租约被误判为 ``EUREKA_LEASE_HELD``。
        """
        if self.controller is not None:
            try:
                lease = self.controller.lease(session_id)
            except Exception:  # noqa: BLE001 - 读租约失败 → 回落放置器
                lease = None
            if lease is not None and lease.state in ("active", "draining"):
                shard = getattr(lease, "shard_id", None)
                if isinstance(shard, str) and shard:
                    return shard
        return self._placement_for(session_id)

    def _acquire_lease(self, session_id: str, shard_id: str | None):
        if self.controller is None or not shard_id:
            return None
        return self.controller.acquire(session_id, shard_id)

    def _existing_created_event(self, session_id: str, *,
                                strict: bool = False) -> dict | None:
        """账本去重：重启/接手后同 id create 不得再追加第二条 ``session.created``。

        ``strict=True``（fork 预检专用）：读失败抛 ``EUREKA_NOT_READY``，不得吞错返回
        ``None``（否则瞬时读故障会被误判为「不存在」，导致重复 fork 双写）。默认
        ``False`` 保持 ``create_session`` 等旧调用逐字不变。
        """
        try:
            rows = self.port.fetch_events(session_id=session_id, after_seq=-1, limit=200)
        except Exception as exc:  # noqa: BLE001 - 读失败不掩盖；后面 append 会 fail-closed
            if strict:
                raise ExecutionError(
                    "EUREKA_NOT_READY", "fork 预检读失败（不静默放行）",
                    session_id) from exc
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

    def _release_lease_on_terminal_locked(self, sess: SessionState) -> None:
        """B3/G09：终态 durable 事实落账**之后**释放 lease（active→released）。

        - 只由唯一 durable 终态写路（``_terminate_locked``）在 ``request_terminal`` 返回后调用，
          保证「release 发生在最后一条 durable 事实之后」（不得先 release 后写终态）。
        - 释放失败不掩盖主错误、不改终态语义（terminal 已 durable，不可回退）；仅探针记录。
        - 释放后同 run 迟到写入由 fencing 拒绝（lease 非 active），fencing 不放宽；
          ``_maybe_renew_locked`` 已加终态守卫，release 后不会被心跳误续租。
        - **不触碰 E12 过期回收路径**（``reclaim_expired_leases`` 独立接管 busy+过期会话）。
        """
        if self.controller is None:
            return
        try:
            self.controller.release(sess.session_id, int(sess.fencing_token),
                                    executor_id=sess.executor_id or None,
                                    shard_id=sess.shard_id or None)
        except Exception as exc:  # noqa: BLE001 - 终态已落账，不得因释放失败回退
            self._probe("lease.release_on_terminal_failed", sess,
                        err=str(getattr(exc, "code", type(exc).__name__)))

    # ---------------------------------------------------------------- prompt
    def prompt(self, session_id: str, body: Any, *,
               attachments: list[dict] | None = None) -> tuple[int, dict]:
        # B9：内存未驻留（被有界淘汰）→ 从账本接手后继续（与 adopt 同语义）。
        sess = self._get_for_write(session_id)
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
        # W1c：附件（可经关键字参数或请求体 `attachments` 传入；空 = 旧行为逐字不变）。
        attachment_list = _canonical_attachments(
            attachments if attachments is not None else body.get("attachments"),
            session_id,
        )
        if attachment_list:
            # 同文本不同附件不得被误判为重复提交：file_id 顺序纳入指纹。
            fingerprint = payload_fingerprint(
                text if has_text else None, parts, delivery,
                [item["file_id"] for item in attachment_list])
        # W6-A2（add-only）：同一会话内切工程仓——prompt 级 location / workspace_root
        # 覆盖会话根；不传两者时逐字旧行为（不触碰 sess.repo_root）。非法 → 显式拒绝。
        root = ""
        root_field = ""
        location = body.get("location")
        if isinstance(location, dict):
            loc_dir = location.get("directory")
            if isinstance(loc_dir, str) and loc_dir.strip():
                root = loc_dir.strip()
                root_field = "location.directory"
        if not root:
            raw_ws = body.get("workspace_root")
            if isinstance(raw_ws, str) and raw_ws.strip():
                root = raw_ws.strip()
                root_field = "workspace_root"
        if root and not (os.path.isabs(root) and os.path.isdir(root)):
            raise ExecutionError("EUREKA_BAD_REQUEST", "工作目录非法", session_id,
                                 {"field": root_field})
        # 第二批③：prompt 携带新工作区根（切换）→ 后台预热 manifest（同根不重复）。
        _maybe_warm_workspace(sess, root)
        # f45 P6：prompt 可选携带 agent / model / variant——给出即更新会话绑定并用于本轮；
        # 未给出沿用会话绑定。回合进行中（busy）切换绑定 → V3 409。
        requested_agent: str | None = None
        if "agent" in body and body.get("agent") is not None:
            raw_agent = body.get("agent")
            if not isinstance(raw_agent, str) or not raw_agent.strip():
                raise ExecutionError("EUREKA_BAD_REQUEST", "agent 缺失或类型错", session_id,
                                     {"field": "agent"})
            requested_agent = raw_agent.strip()
        requested_model: dict | None = None
        if "model" in body and body.get("model") is not None:
            fallback_provider = ""
            if isinstance(sess.model, dict):
                fallback_provider = str(sess.model.get("provider") or "")
            requested_model = self._normalize_model(body.get("model"), fallback_provider)
        has_variant = "variant" in body
        requested_variant = self._normalize_variant(body.get("variant")) if has_variant else None
        with sess.lock:
            if bool(getattr(sess, "purging", False)):
                raise ExecutionError("EUREKA_SESSION_CONFLICT", "会话正在删除（purging）",
                                     session_id, {"reason": "purging"})
            # W6-A2：更新会话根须先于幂等检查——重放与新 run 都以最新根为准。
            if root:
                sess.repo_root = root
                sess.metadata["workspace_root"] = root
            # 幂等重放优先：同一 message_id 同载荷是「已受理请求的重试」，
            # 即使会话已终态也返回既有受理结果（不得二次入队、不得误报 409）。
            prev = sess.prompts.get(message_id)
            if prev is not None:
                if prev["fingerprint"] == fingerprint:
                    return 200, dict(prev["result"])
                raise ExecutionError("EUREKA_PROMPT_CONFLICT", "同 message_id 异载荷", session_id,
                                     {"message_id": message_id})
            # 压缩进行中：carrier run 已开，禁止真实回合进入同一 run（不伪造 busy 状态，
            # 仅显式拒绝；压缩完成后可重试）。
            if sess.compaction_state == "compacting":
                raise ExecutionError("EUREKA_SESSION_CONFLICT",
                                     "压缩进行中禁止新回合", session_id,
                                     {"reason": "compaction_inflight"})
            current_model = sess.model if isinstance(sess.model, dict) else {}
            agent_change = requested_agent is not None and requested_agent != sess.agent
            model_change = bool(requested_model) and (
                current_model.get("provider") != requested_model["provider"] or
                current_model.get("model_id") != requested_model["model_id"])
            variant_change = has_variant and requested_variant != sess.variant
            if (agent_change or model_change or variant_change) and sess.state == _BUSY:
                raise ExecutionError("EUREKA_SESSION_CONFLICT",
                                     "回合进行中禁止切换 agent/model/variant（busy）",
                                     session_id,
                                     {"reason": "busy", "field": "agent|model|variant"})
            was_terminal = sess.state == _TERMINAL
            if was_terminal:
                # R15 W1-E7 / U-1：同 session 新 prompt = 新 run（旧 run terminal 不变）。
                self._reopen_run_locked(sess)
            # 绑定变更先落内存（本轮即生效；锁覆盖在 _effective_model）。
            if agent_change:
                self._apply_agent_profile(sess, requested_agent)
            if model_change or variant_change:
                if model_change:
                    sess.model = dict(requested_model)
                if has_variant:
                    sess.variant = requested_variant
            # 绑定事件（当前 prompt + 终态 bind 暂存）统一在此装配。终态会话的旧 run 已
            # 关闭——EventStore 关闭态只接受新 run opener（message.user），因此这类绑定
            # 事件必须在新 run opener 落账之后再 append（否则 EUREKA_SESSION_TERMINAL，
            # 导致「换 provider 后新回合失败、锁死首轮模型」）。非终态（idle）维持原顺序。
            pending: list[tuple[str, dict]] = list(sess.deferred_binding_events)
            sess.deferred_binding_events = []
            if agent_change:
                pending = [(t, d) for (t, d) in pending if t != EVENT_AGENT_BOUND]
                pending.append((EVENT_AGENT_BOUND,
                                self._binding_event_data(sess, source="prompt")))
            if model_change or variant_change:
                pending = [(t, d) for (t, d) in pending if t != EVENT_MODEL_SELECTED]
                pending.append((EVENT_MODEL_SELECTED,
                                self._model_event_data(sess, source="prompt")))
            self._ensure_lease_locked(sess)
            if was_terminal:
                # 先落新 run opener（解锁关闭态），再落绑定事件。
                result = self._admit_locked(sess, message_id, text if has_text else None,
                                            parts if has_parts else None, delivery,
                                            attachment_list)
                for etype, edata in pending:
                    self._durable_append_locked(sess, etype, edata)
            else:
                for etype, edata in pending:
                    self._durable_append_locked(sess, etype, edata)
                result = self._admit_locked(sess, message_id, text if has_text else None,
                                            parts if has_parts else None, delivery,
                                            attachment_list)
            self._remember_prompt_locked(
                sess, message_id, {"fingerprint": fingerprint, "result": dict(result)})
            return 202, result

    def bind_agent(self, session_id: str, agent: str, model: Any = None,
                   variant: Any = None, *, source: str = "bind") -> tuple[int, dict]:
        """绑定 / 解绑会话 agent（f45 P6；P2 路由调用）。

        - ``agent="eureka"`` = 解绑回内置（J4/V3）；
        - 未知 / 非法 / subagent-only agent → 400；
        - **回合进行中（busy）→ 409**（V3 回合冻结）；
        - 变更落 durable ``session.agent.bound`` / ``session.model.selected``（add-only）。
        """
        sess = self._get_for_write(session_id)
        if not isinstance(agent, str) or not agent.strip():
            raise ExecutionError("EUREKA_BAD_REQUEST", "agent 缺失或类型错", session_id,
                                 {"field": "agent"})
        agent = agent.strip()
        if not isinstance(sess.model, dict):
            sess.model = {"provider": "unknown", "model_id": "unknown"}
        fallback_provider = str(sess.model.get("provider") or "")
        requested_model = self._normalize_model(model, fallback_provider) if model is not None else None
        has_variant = variant is not None
        requested_variant = self._normalize_variant(variant) if has_variant else None
        with sess.lock:
            if bool(getattr(sess, "purging", False)):
                raise ExecutionError("EUREKA_SESSION_CONFLICT", "会话正在删除（purging）",
                                     session_id, {"reason": "purging"})
            if sess.state == _BUSY:
                raise ExecutionError("EUREKA_SESSION_CONFLICT",
                                     "回合进行中禁止切换绑定（busy）", session_id,
                                     {"reason": "busy", "field": "agent"})
            agent_change = agent != sess.agent
            current_model = sess.model if isinstance(sess.model, dict) else {}
            model_change = bool(requested_model) and (
                current_model.get("provider") != requested_model["provider"] or
                current_model.get("model_id") != requested_model["model_id"])
            variant_change = has_variant and requested_variant != sess.variant
            # 终态会话（旧 run 已关闭）不在此直接 append 绑定事件——关闭态只接受新 run
            # opener（message.user），直接 append 会 EUREKA_SESSION_TERMINAL（换 provider
            # 失败、锁死首轮模型）。改为暂存，等下一次 prompt 的 opener 之后再 durable 落账。
            deferred: list[tuple[str, dict]] = []
            if agent_change:
                self._apply_agent_profile(sess, agent)
                data = self._binding_event_data(sess, source=source)
                if sess.state == _TERMINAL:
                    deferred.append((EVENT_AGENT_BOUND, data))
                else:
                    self._durable_append_locked(sess, EVENT_AGENT_BOUND, data)
            if model_change or variant_change:
                if model_change:
                    sess.model = dict(requested_model)
                if has_variant:
                    sess.variant = requested_variant
                data = self._model_event_data(sess, source=source)
                if sess.state == _TERMINAL:
                    deferred.append((EVENT_MODEL_SELECTED, data))
                else:
                    self._durable_append_locked(sess, EVENT_MODEL_SELECTED, data)
            if deferred:
                for etype, data in deferred:
                    sess.deferred_binding_events = [
                        (t, d) for (t, d) in sess.deferred_binding_events if t != etype]
                    sess.deferred_binding_events.append((etype, data))
            sess.updated_at_ms = self.port.now_ms()
            return 200, sess.frame()

    def _reopen_run_locked(self, sess: SessionState) -> None:
        """终止后的新 prompt 开启新 run（R15 W1-E7；调用方已持 ``sess.lock``）。

        - 旧 run 的 ``session.terminal`` 行**只读不动**；本 run 的终态字段清零；
        - **轮换 fencing token**（renew 使 token +1）：旧 run 的迟到写入 → ``EUREKA_FENCING_STALE``，
          这是不依赖时间窗的结构性第二证据源；
        - halt / cancel_event 换新实例：旧 worker 持有的旧 Event 保持置位，in-flight 模型流不复活。
        """
        if self.controller is not None:
            try:
                lease = self.controller.renew(sess.session_id, sess.fencing_token)
            except Exception:  # noqa: BLE001 - 续租失败退化为 acquire（写门仍 fail-closed）
                shard_id = sess.shard_id or (self.pool.place(sess.session_id) if self.pool else None)
                lease = self.controller.acquire(sess.session_id, shard_id)
            sess.fencing_token = int(lease.fencing_token)
            sess.lease_expires_at_ms = int(lease.expires_at_ms)
            sess.executor_id = lease.executor_id
            if lease.shard_id != sess.shard_id:
                if self.pool is not None:
                    self.pool.migrate_session(sess.session_id, lease.shard_id)
                sess.shard_id = lease.shard_id
        sess.run_start_seq = max(0, int(sess.seq))
        sess.run_opener_seq = max(0, int(sess.seq))
        sess.state = _IDLE
        sess.halt = threading.Event()
        sess.cancel_event = threading.Event()
        sess.terminal_reason = None
        sess.terminal_event_id = None
        sess.terminal_error_code = None
        # Phase0 K3：新 run 打开 = 上一段生命周期（含 lease 回收）已翻篇，清空对账面 reason。
        sess.last_status_reason = None
        # 模块17 #3：新 run = 上一 run 的可续中断 / 待补写终态已翻篇。
        sess.interrupted_resumable = False
        sess.terminal_pending = False
        sess.active_message_id = None
        sess.assistant_message_id = None
        sess.pending.clear()
        sess.expected_next_seq = None
        sess.last_error = None
        sess.turn_started_mono = 0.0
        sess.last_progress_mono = 0.0
        sess.question_waiting_depth = 0
        sess.question_wait_started_mono = 0.0
        sess.question_wait_accum_s = 0.0
        sess.safety_valve = None
        sess.safety_error_code = None
        sess.safety_detail = None
        sess.safety_policy = None
        # 批③：run 级 suspend 记账随 run 重置；activity_epoch 会话级单调，不在此重置。
        sess.suspend_kind = None
        sess.suspend_started_mono = 0.0
        sess.suspend_depth = 0
        sess.suspend_accum_s = 0.0
        sess.task_wait_accum_s = 0.0
        sess.liveness_state = LIVENESS_ACTIVE
        sess.lease_renew_failures = 0
        sess.lease_lost_reason = None
        sess.lease_heartbeat_lock_timeouts = 0
        sess.lease_renew_last_error = None
        sess.updated_at_ms = self.port.now_ms()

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

    def _maybe_renew_locked(self, sess: SessionState,
                            *, margin_ms: int = LEASE_RENEW_MARGIN_MS) -> None:
        """接近过期才 renew；renew 会轮换 token，必须把新 token 写回缓存。

        B3/G09：终态后 lease 已被释放（active→released），此处不得再续租——否则会对
        released lease 发起 renew 触发 ``EUREKA_FENCING_STALE``。终态守卫先于一切。

        2026-12-11（stall-aware，模块17 anyaforger）：
        - ``stale``（租约 DB 判过期/不符）= **丢了 fencing，不是死亡**：在写平面可达时
          尝试 ``acquire`` **重取所有权**（token+1 ⇒ 旧 token 立即失效，窗口内旧写被拒），
          成功后清 fenced、回合继续（恢复后续写）。
        - ``stall`` / ``other`` 仍**上抛**：由 ``_renew_with_backoff`` 做窗口内退避 / 有界顺延，
          本函数不在续租路径自行判死。
        """
        if self.controller is None:
            return
        if sess.state == _TERMINAL:
            return
        now = self.port.now_ms()
        if sess.lease_expires_at_ms and now + margin_ms < sess.lease_expires_at_ms:
            return
        try:
            lease = self.controller.renew(sess.session_id, sess.fencing_token)
        except Exception as exc:  # noqa: BLE001 —— 显式分类，不静默
            if classify_renew_failure(exc) != "stale":
                raise
            # 真过期 / token 不符：尝试重取所有权（不判死）。取不到（stall/LEASE_HELD）上抛，
            # 交退避 / 顺延层处置。
            lease = self._reacquire_lease_locked(sess)
            self._note_lease_recovered(sess, via="reacquire")
            return
        self._apply_lease_view(sess, lease)
        self._note_lease_recovered(sess, via="renew")

    def _apply_lease_view(self, sess: SessionState, lease: Any) -> None:
        """把租约视图写回内存缓存（token 轮换必须同步，否则后续 append 用旧 token 被拒）。"""
        sess.fencing_token = int(lease.fencing_token)
        sess.lease_expires_at_ms = int(lease.expires_at_ms)
        sess.executor_id = lease.executor_id

    def _reacquire_lease_locked(self, sess: SessionState) -> Any:
        """租约过期/不符后**重取所有权**（acquire → token+1；旧 token 立即失效，防双写）。

        调用方持 ``sess.lock``（与既有 renew-under-lock 的串行语义一致）；不在锁内判死。
        """
        if self.controller is None or self.pool is None:
            raise ExecutionError("EUREKA_SHARD_DOWN", "无放置器，无法重取租约",
                                 sess.session_id)
        shard_id = sess.shard_id or self.pool.place(sess.session_id)
        lease = self.controller.acquire(sess.session_id, shard_id)
        if int(lease.fencing_token) < int(sess.fencing_token):
            raise ExecutionError(
                "EUREKA_FENCING_STALE", "重取租约 token 回退（split-brain 防护）",
                sess.session_id,
                {"expected_token": sess.fencing_token,
                 "actual_token": int(lease.fencing_token)},
            )
        self._apply_lease_view(sess, lease)
        if lease.shard_id != sess.shard_id:
            if self.pool is not None:
                self.pool.migrate_session(sess.session_id, lease.shard_id)
            sess.shard_id = lease.shard_id
        return lease

    def _note_lease_recovered(self, sess: SessionState, *, via: str) -> None:
        """续租/重取成功：清 fenced + 顺延起点 + 失败计数，并在转正时清读面 reason。"""
        was_fenced = bool(getattr(sess, "lease_fenced", False))
        sess.lease_fenced = False
        sess.lease_deferred_since_mono = 0.0
        sess.lease_renew_failures = 0
        sess.lease_renew_last_error = None
        if was_fenced:
            # fenced 窗口内无法落 durable status；恢复时清内存读面标记（不伪造终态）。
            if sess.last_status_reason in (LEASE_DEFER_REASON, LEASE_UNKNOWN_REASON):
                sess.last_status_reason = None
            self._probe("lease.recovered", sess, via=via,
                        token=int(sess.fencing_token))

    def _admit_locked(self, sess: SessionState, message_id: str, text: str | None,
                      parts: list | None, delivery: str,
                      attachments: list[dict] | None = None) -> dict:
        if bool(getattr(sess, "purging", False)):
            raise ExecutionError("EUREKA_SESSION_CONFLICT", "会话正在删除（purging）",
                                 sess.session_id, {"reason": "purging"})
        data: dict = {"message_id": message_id, "role": "user", "text": text,
                      "parts": parts, "delivery": delivery}
        if attachments:
            # W1c：附件只在 message 级 data 落账（不进 part.* 流式事件）。
            data["attachments"] = [dict(item) for item in attachments]
        env = Envelope(
            aggregate_id=sess.session_id,
            type="message.user",
            data=data,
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
            attachments=[dict(item) for item in attachments] if attachments else [],
        ))
        self._enforce_message_window_locked(sess)
        if sess.state == _IDLE:
            # P11（add-only）：busy 生命周期帧（真实 idle→busy 跃迁点，非伪造）。
            # 先落账再改内存态：写失败则不改态（fail-closed，不留"忙而无 worker"的悬挂）。
            # 桥 `_map_v1_event` 直接读 `data.status`（字符串形）；idle 侧由既有
            # `session.terminal` 映射为 `session.idle` → `session.status(idle)`。
            self._append_status_locked(sess, _BUSY)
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

    def _append_status_locked(self, sess: SessionState, status: str,
                              *, data_extra: dict | None = None) -> None:
        """追加 ``session.status`` 生命周期事实（P11；调用方已持 ``sess.lock``）。

        只在真实状态跃迁点调用；写失败一世上抛（fail-closed，不静默丢帧）。

        ``data_extra``（C1，add-only）：把额外字段并入 ``data``（如
        ``phase`` / ``tools`` / ``message_id`` / ``phase_started_at_ms``），
        不改变既有 ``{sessionID, status}`` 形。
        """
        data: dict = {"sessionID": sess.session_id, "status": status}
        if data_extra:
            for key, value in data_extra.items():
                data[key] = value
        # Phase0 K3：状态事实带 reason 时同步到读面对账面（无 reason 的常规 busy/idle 不覆盖）。
        reason = data.get("reason")
        if isinstance(reason, str) and reason:
            sess.last_status_reason = reason
        result = self.port.append(Envelope(
            aggregate_id=sess.session_id,
            type="session.status",
            data=data,
            fencing_token=sess.fencing_token,
            expected_seq=sess.expected_next_seq,
        ))
        sess.expected_next_seq = None
        self._apply_append(sess, result)

    def emit_question_event(self, sess: SessionState, event_type: str,
                            data: dict) -> Any | None:
        """追加 question 控制事件（durable）——由 ``question_runtime`` 调用。

        在会话写锁内续租 + append，保持 seq / 租约不变式。终态 / halt 下不再发射
        （返回 None，调用方按取消处理）；append 失败按既有 fail-closed 上抛。
        """
        with sess.lock:
            if bool(getattr(sess, "purging", False)):
                return None
            if sess.halt.is_set() or sess.state == _TERMINAL:
                return None
            self._maybe_renew_locked(sess)
            result = self.port.append(Envelope(
                aggregate_id=sess.session_id,
                type=event_type,
                data=data,
                fencing_token=sess.fencing_token,
                expected_seq=sess.expected_next_seq,
            ))
            sess.expected_next_seq = None
            self._apply_append(sess, result)
            self._probe("question.event.appended", sess, etype=event_type,
                        seq=int(result.seq))
            return result

    def emit_suspend_status(self, sess: SessionState, liveness: str,
                            suspend_kind: str | None = None) -> None:
        """模块17 §0.4-8：question 等待的 suspend 事件入口（由 ``question_runtime`` 调用）。

        持会话锁发一次 ``session.status``；append 失败只 probe（观测性事件不得中断等待）。
        """
        with sess.lock:
            if bool(getattr(sess, "purging", False)):
                return
            self._emit_liveness_locked(sess, liveness, suspend_kind)

    def _start_worker(self, sess: SessionState, message_id: str) -> None:
        thread = threading.Thread(target=self._run_turn, args=(sess, message_id),
                                  name=f"turn-{sess.session_id}", daemon=True)
        sess.worker = thread
        thread.start()

    def _run_turn(self, sess: SessionState, message_id: str) -> None:
        # F701-a：turn 级租约心跳——长模型调用 / 长工具阻塞期间持续续租，
        # 避免租约过期后被 fence、append 失败、最终留下 idle+无 terminal。
        # R3（第三轮）：**无条件**起心跳（含 runner=None 的 legacy 合成事实路径）；
        # `_start_lease_heartbeat` 在 controller is None 时返回 None（无租约面则无心跳）。
        stop_beat = self._start_lease_heartbeat(sess)
        stop_valves: threading.Event | None = None
        try:
            if self.runner is None:
                self._run_turn_legacy(sess, message_id)
                return
            # B1：记录本 run 墙钟起点 / 进度起点，再启动非计数安全阀看护线程。
            now_mono = time.monotonic()
            with sess.lock:
                sess.turn_started_mono = now_mono
                sess.last_progress_mono = now_mono
                # 等待记账按 turn 重置：上一 run 的 question 等待不占用本 run 的 V1/V2 预算。
                sess.question_waiting_depth = 0
                sess.question_wait_started_mono = 0.0
                sess.question_wait_accum_s = 0.0
                sess.safety_valve = None
                sess.safety_error_code = None
                sess.safety_detail = None
                # 批③：suspend 记账按 turn 重置（activity_epoch 是会话级单调计数，不重置）。
                sess.suspend_kind = None
                sess.suspend_started_mono = 0.0
                sess.suspend_depth = 0
                sess.suspend_accum_s = 0.0
                sess.task_wait_accum_s = 0.0
                sess.liveness_state = LIVENESS_ACTIVE
            stop_valves = self._start_safety_watchdog(sess, message_id)
            try:
                self._run_turn_model(sess, message_id)
            except ModelCancelled:
                # interrupt / shutdown / 安全阀打断 in-flight 模型流：走既有终态路径
                # （不写 part.text、不发 post-terminal 事实、tool 循环不再继续）。
                self._on_model_cancelled(sess)
            except ModelBlockedError as exc:
                self._fail_model(sess, exc.code)
            except ModelCallError as exc:
                self._fail_model(sess, exc.code, http_status=exc.http_status,
                                 latency_ms=exc.latency_ms,
                                 ttft_ms=getattr(exc, "ttft_ms", None),
                                 error_details=getattr(exc, "error_details", None))
            except ExecutionError as exc:
                self._fail_locked(sess, exc)
            except Exception:  # noqa: BLE001 - 任何未知异常都必须 fail-closed
                self._fail_model(sess, "model_internal_error")
        finally:
            if stop_valves is not None:
                stop_valves.set()
            if stop_beat is not None:
                stop_beat.set()
            # F701-a：任何退出路径都必须有终态（不得 idle+无 terminal）；已 terminal 不重复写。
            self._ensure_turn_terminal(sess, message_id)

    def _lease_clock_view(self, sess: SessionState) -> tuple[int | None, int, int | None]:
        """心跳诊断用的时间视图：(now_ms, expires_at_ms, remaining_ms)。

        只读观测面；不改 margin / 过期判定。``remaining_ms<=0`` 明确暴露
        「墙钟前跳 / 远端 TTL 错配 / 真过期」，供 probe 归因。
        """
        try:
            now_ms: int | None = int(self.port.now_ms())
        except Exception:  # noqa: BLE001 - 观测失败不得影响心跳
            now_ms = None
        try:
            expires_ms = int(sess.lease_expires_at_ms or 0)
        except Exception:  # noqa: BLE001
            expires_ms = 0
        remaining_ms = None if now_ms is None else expires_ms - now_ms
        return now_ms, expires_ms, remaining_ms

    def _renew_with_backoff(self, sess: SessionState, *, margin_ms: int,
                            interval_s: float, stop: threading.Event,
                            sleep_fn=time.sleep) -> str:
        """同一个到期窗口内的有界退避续租（stall-aware：耗尽 = 顺延，**不判死**）。

        返回 ``"renewed" | "outside" | "deferred" | "lost" | "aborted"``：
        - 每次尝试**单独** ``sess.lock.acquire(timeout=interval_s)``；锁超时计为
          ``outside``（不消耗 renew 尝试、不停跳；锁争用属「整机在卡」，不判死）。
        - ``stale`` 由 ``_maybe_renew_locked`` 先行**重取所有权**（token+1）；仍失败按瞬时处理。
        - 其它失败 = 瞬时：未达 ``LEASE_RENEW_MAX_ATTEMPTS`` 则**释放锁后**退避重试；
          耗尽 → ``_renew_defer`` 有界顺延（保回合、标 fenced/unknown、不写终态）。
        - ``"lost"`` 不再由续租路径产生（真死由独立证据 / 安全阀收口）；保留返回值为兼容。
        - **绝不在持锁时 sleep**（避免阻塞 append）；renew 轮换 token 仍与 append 串行。
        """
        attempt = 0
        while True:
            if stop.is_set() or sess.state == _TERMINAL or sess.halt.is_set():
                return "aborted"
            now_ms, expires_ms, remaining_ms = self._lease_clock_view(sess)
            if now_ms is not None and expires_ms and now_ms + margin_ms < expires_ms:
                return "outside"
            if not sess.lock.acquire(timeout=interval_s):
                sess.lease_heartbeat_lock_timeouts += 1
                self._counters["lease_heartbeat_lock_timeouts_total"] += 1
                self._probe("lease.heartbeat_lock_timeout", sess, interval_s=interval_s)
                return "outside"
            transient = False
            try:
                if stop.is_set() or sess.state == _TERMINAL or sess.halt.is_set():
                    return "aborted"
                before_token = int(sess.fencing_token)
                before_expires = int(sess.lease_expires_at_ms)
                try:
                    self._maybe_renew_locked(sess, margin_ms=margin_ms)
                except Exception as exc:  # noqa: BLE001 —— 失败显式记录，不静默
                    code = _exception_code(exc)
                    kind = classify_renew_failure(exc)
                    attempt += 1
                    sess.lease_renew_failures = int(
                        getattr(sess, "lease_renew_failures", 0) or 0) + 1
                    sess.lease_renew_last_error = code
                    now_ms, expires_ms, remaining_ms = self._lease_clock_view(sess)
                    self._probe("lease.renew_failed", sess, err=code, kind=kind,
                                attempt=attempt, interval_s=interval_s, now_ms=now_ms,
                                expires_at_ms=expires_ms, remaining_ms=remaining_ms)
                    self._counters["lease_renew_failures_total"] += 1
                    transient = True
                else:
                    if (int(sess.fencing_token) > before_token
                            or int(sess.lease_expires_at_ms) > before_expires):
                        sess.lease_renew_failures = 0
                        sess.lease_renew_last_error = None
                        return "renewed"
                    return "outside"
            finally:
                sess.lock.release()
            if not transient:  # pragma: no cover - 上面的分支已 return
                return "outside"
            if stop.is_set() or sess.state == _TERMINAL or sess.halt.is_set():
                return "aborted"
            if attempt >= LEASE_RENEW_MAX_ATTEMPTS:
                self._probe("lease.renew_retry_exhausted", sess, attempts=attempt,
                            interval_s=interval_s)
                return self._renew_defer(sess, attempt=attempt, interval_s=interval_s)
            backoff = LEASE_RENEW_BACKOFF_S[min(attempt - 1,
                                                len(LEASE_RENEW_BACKOFF_S) - 1)]
            sleep_fn(backoff)

    def _renew_defer(self, sess: SessionState, *, attempt: int, interval_s: float) -> str:
        """写平面卡顿/瞬时失败的有界顺延（**不判死**）。

        - 首次进入：记顺延起点 + 标 ``lease_fenced``（写权限被挡，回合保留），probe
          ``lease.deferring``。
        - 未越 B_def：返回 ``"deferred"``（心跳下一拍继续尝试续租/重取）。
        - 越 B_def：转 ``unknown``（``last_status_reason=lease_unknown``）+ 升级
          ``lease.defer_exhausted``，仍**不**写终态。lease_expired/lease_fenced 经
          module17 policy 只给 ``fence``（fencing 非死亡，无独立死亡证据不写终态）；
          真死只由独立死亡证据（reclaim）或安全阀 V1/V2/V3（经 module17 policy 决策：
          V1/V2 → interrupted(resumable=true)，V3 → failed）收口。unknown ≠ dead。
        """
        now_mono = time.monotonic()
        if not float(getattr(sess, "lease_deferred_since_mono", 0.0) or 0.0):
            sess.lease_deferred_since_mono = now_mono
        sess.lease_fenced = True
        deferred_s = max(0.0, now_mono - float(sess.lease_deferred_since_mono))
        defer_max = float(getattr(self.config, "lease_defer_max_s",
                                  DEFAULT_LEASE_DEFER_MAX_S) or 0.0)
        now_ms, expires_ms, remaining_ms = self._lease_clock_view(sess)
        exhausted = bool(defer_max > 0 and deferred_s >= defer_max)
        # K2：lease fencing 判死处置经 module17 policy（lease_fenced → action=fence，
        # 永不给 terminal=true；本路径只记录决策，不写终态、不 halt）。
        try:
            lease_decision = self._policy_decide_for_session(
                sess,
                evidence={"lease_fenced": True,
                          "observer_health": "healthy",
                          "coverage_status": "complete"},
                now_ms=int(self.port.now_ms()))
            policy_action = str(lease_decision.get("action") or "")
            policy_terminal = bool(lease_decision.get("terminal"))
        except Exception as exc:  # noqa: BLE001 - policy 不可用不改变“不判死”语义
            policy_action = "unavailable"
            policy_terminal = False
            self._probe("lease.policy_decide_failed", sess,
                        err=f"{type(exc).__name__}: {exc}")
        if exhausted:
            if sess.last_status_reason != LEASE_UNKNOWN_REASON:
                sess.last_status_reason = LEASE_UNKNOWN_REASON
            self._probe("lease.defer_exhausted", sess, attempts=attempt,
                        interval_s=interval_s, deferred_s=round(deferred_s, 3),
                        defer_max_s=defer_max, now_ms=now_ms,
                        expires_at_ms=expires_ms, remaining_ms=remaining_ms,
                        policy_action=policy_action, policy_terminal=policy_terminal)
            self._counters["lease_deferred_exhausted_total"] += 1
        else:
            if sess.last_status_reason not in (LEASE_DEFER_REASON, LEASE_UNKNOWN_REASON):
                sess.last_status_reason = LEASE_DEFER_REASON
            self._probe("lease.deferring", sess, attempts=attempt,
                        interval_s=interval_s, deferred_s=round(deferred_s, 3),
                        defer_max_s=defer_max, now_ms=now_ms,
                        expires_at_ms=expires_ms, remaining_ms=remaining_ms,
                        policy_action=policy_action, policy_terminal=policy_terminal)
        self._counters["lease_deferred_total"] += 1
        return "deferred"

    def _start_lease_heartbeat(self, sess: SessionState) -> threading.Event | None:
        """turn 存续期续租心跳（cadence 由 margin 推导；失败显式计数、不静默假绿）。

        cadence 不变式：``interval <= margin/2``（严格小于 margin）——保证任意一个
        ``[expires_at-margin, expires_at)`` 续租窗口内至少有一个 beat；否则 beat 落在
        到期时刻，``renew`` 必因 ``expires_at_ms <= now`` 判 STALE，心跳永久停跳。
        同时保留 ``ttl/3`` 上限（每 TTL 至少 3 次机会）与 10s 封顶。

        真实行为（K2 对齐代码，清除旧版 stale 不自愈矛盾文案）：
        - ``EUREKA_FENCING_STALE``（租约真过期 / token 不符 / 非 active）= **丢了 fencing，
          不是死亡**：``_maybe_renew_locked`` 在写平面可达时尝试重取所有权（re-acquire：
          ``controller.acquire`` token+1，旧 token 立即失效防双写），成功后清 fenced、
          回合继续，并 probe ``lease.recovered(via="reacquire")``；取不到才上抛进入退避。
        - stall / 瞬时失败（网关抖动 / 超时 / 锁超时等）⇒ 计数 + probe 后在**同一窗口内**
          有界退避重试（LEASE_RENEW_MAX_ATTEMPTS），耗尽 → ``_renew_defer`` 有界顺延
          （``lease_fenced`` → 越 defer_max 转 ``lease_unknown``），**永不写终态/不判死**。
        - 真死只由独立死亡证据（reclaim）或安全阀 V1/V2/V3 经 module17 policy 收口；
          lease 续租路径不产生死亡终态（unknown ≠ dead / fencing ≠ death）。
        - 抢 ``sess.lock`` 带 ``timeout=interval``：锁饿死可观测（计数 + probe），
          仍不放宽「renew 轮换 token 必须与 append 串行」。
        """
        if self.controller is None:
            return None
        stop = threading.Event()
        ttl_default = getattr(self.config, "lease_ttl_ms", None)
        if ttl_default is None:
            ttl_default = _anyaforger_threshold("lease_ttl_ms")
        ttl_ms = max(1000, int(ttl_default))
        margin_ms = LEASE_RENEW_MARGIN_MS
        interval = lease_heartbeat_interval_s(ttl_ms, margin_ms)

        def _beat() -> None:
            while not stop.wait(interval):
                outcome = self._renew_with_backoff(
                    sess, margin_ms=margin_ms, interval_s=interval, stop=stop)
                if outcome in ("lost", "aborted"):
                    return

        threading.Thread(target=_beat, name=f"lease-{sess.session_id}", daemon=True).start()
        return stop

    def _emit_liveness_locked(self, sess: SessionState, liveness: str,
                              suspend_kind: str | None = None) -> None:
        """模块17 §0.4-8：suspend 节流事件（depth 0→1 / 1→0 各一次）。

        观测性事件失败**不得中断工具执行**（只 probe，不静默）；终态/关闭态下
        append 会被账本拒绝，同样只 probe。
        """
        extra: dict = {"liveness": liveness}
        if suspend_kind:
            extra["suspend_kind"] = suspend_kind
        try:
            self._append_status_locked(sess, _BUSY, data_extra=extra)
        except ExecutionError as exc:
            self._probe("suspend.status_append_failed", sess,
                        err=str(getattr(exc, "code", type(exc).__name__)),
                        liveness=liveness, suspend_kind=suspend_kind)
        except Exception as exc:  # noqa: BLE001 - 观测事件不得拖垮工具执行
            self._probe("suspend.status_append_failed", sess,
                        err=f"{type(exc).__name__}: {exc}",
                        liveness=liveness, suspend_kind=suspend_kind)

    def _suspend_begin(self, sess: SessionState, kind: str) -> None:
        """进入一段合法 suspend（批③，O(1)；持 ``sess.lock``）。

        depth 0→1 时记录类别 / 起点并投影 ``liveness_state=suspended``；嵌套只增 depth。
        V1/V2 由看护线程按 ``suspend_*`` + ``task_wait_accum_s`` / ``suspend_accum_s`` 扣除。
        模块17 §0.4-8：0→1 发一次 ``session.status(busy, liveness=suspended, suspend_kind)``。
        """
        now = time.monotonic()
        with sess.lock:
            entered = int(getattr(sess, "suspend_depth", 0) or 0) == 0
            if entered:
                sess.suspend_kind = str(kind)
                sess.suspend_started_mono = now
            sess.suspend_depth = int(getattr(sess, "suspend_depth", 0) or 0) + 1
            sess.liveness_state = LIVENESS_SUSPENDED
            if entered:
                self._emit_liveness_locked(
                    sess, LIVENESS_SUSPENDED, sess._mapped_suspend_kind())

    def _suspend_end(self, sess: SessionState, kind: str) -> None:
        """结束一段 suspend（批③，O(1)；持 ``sess.lock``）。

        到 depth 0 时把区间时长累计到 ``task_wait_accum_s``（SU-01）或 ``suspend_accum_s``
        （其它 kind），清空当前 suspend 并回到 ACTIVE。depth<=0 时幂等 no-op。
        """
        now = time.monotonic()
        with sess.lock:
            depth = int(getattr(sess, "suspend_depth", 0) or 0)
            if depth <= 0:
                return
            depth -= 1
            sess.suspend_depth = depth
            if depth == 0:
                started = float(getattr(sess, "suspend_started_mono", 0.0) or 0.0)
                if started > 0:
                    elapsed = max(0.0, now - started)
                    if str(kind) == SUSPEND_KIND_TASK:
                        sess.task_wait_accum_s = float(
                            getattr(sess, "task_wait_accum_s", 0.0) or 0.0) + elapsed
                    else:
                        sess.suspend_accum_s = float(
                            getattr(sess, "suspend_accum_s", 0.0) or 0.0) + elapsed
                sess.suspend_kind = None
                sess.suspend_started_mono = 0.0
                sess.liveness_state = LIVENESS_ACTIVE
                # 模块17 §0.4-8：1→0 发一次 session.status(busy, liveness=active)。
                self._emit_liveness_locked(sess, LIVENESS_ACTIVE)
            else:
                sess.liveness_state = LIVENESS_SUSPENDED

    def is_resident(self, session_id: str) -> bool:
        """会话是否在本 executor 内存（批③：父子 epoch 联动只认真实内存帧）。

        淘汰 / 跨 shard 时返回 False；调用方据此降级为「无联动」（不得把重建态
        ``activity_epoch=0`` 当基线）。
        """
        with self._lock:
            return session_id in self._sessions

    def _policy_decide_for_session(self, sess: SessionState, *, evidence: dict,
                                   now_ms: int, exemptions: list | tuple = ()) -> dict:
        """K2：对当前会话帧经 module17 provider.decide 做策略决策（真实生产调用点）。

        失败（帧缺 canonical 轴 / policy 不可用）→ 返回 ``action="escalate"``（不判死，
        fail-safe）。只经公开入口 anyaforger_public / provider，不 import 私有实现。
        """
        try:
            with sess.lock:
                frame = sess.frame()
            return _anyaforger_decide_frame(
                frame, evidence=evidence, now_ms=now_ms, exemptions=exemptions)
        except Exception as exc:  # noqa: BLE001 - policy 不可用 → 不判死（escalate）
            return {
                "action": "escalate",
                "reason_code": "policy_unavailable",
                "terminal": False,
                "resumable": None,
                "evidence": {"error": f"{type(exc).__name__}: {exc}"},
                "threshold_version": "",
                "exemption_id": None,
            }

    def _safety_policy_decision(self, sess: SessionState) -> dict | None:
        """安全阀终态收口用的 module17 policy 决策（优先触发时快照，缺失则经 decide 复算）。"""
        valve = getattr(sess, "safety_valve", None)
        if not valve:
            return None
        stored = getattr(sess, "safety_policy", None)
        if isinstance(stored, dict) and stored.get("action"):
            return stored
        evidence: dict = {"observer_health": "healthy", "coverage_status": "complete"}
        if valve == SAFETY_VALVE_NO_PROGRESS:
            raw = getattr(self.config, "safety_progress_timeout_s", None)
            if raw is None:
                raw = _anyaforger_threshold("safety_progress_timeout_s")
            limit_ms = int(round(max(0.0, float(raw or 0.0)) * 1000))
            evidence.update({"safety_valve": "V1",
                             "progress_age_ms": limit_ms + 1})
        elif valve == SAFETY_VALVE_WALL_CLOCK:
            raw = getattr(self.config, "safety_run_wall_clock_s", None)
            if raw is None:
                raw = _anyaforger_threshold("safety_run_wall_clock_s")
            limit_ms = int(round(max(0.0, float(raw or 0.0)) * 1000))
            evidence.update({"safety_valve": "V2",
                             "wall_clock_elapsed_ms": limit_ms + 1})
        elif valve == SAFETY_VALVE_RESOURCE:
            raw = getattr(self.config, "safety_rss_limit_mb", None)
            if raw is None:
                raw = _anyaforger_threshold("safety_rss_limit_mb")
            evidence.update({"safety_valve": "V3",
                             "rss_mb": max(0.0, float(raw or 0.0)) + 1.0})
        else:
            return None
        decision = self._policy_decide_for_session(
            sess, evidence=evidence, now_ms=int(self.port.now_ms()))
        return decision if decision.get("action") == "mark_interrupted" else None

    def _start_safety_watchdog(self, sess: SessionState,
                               message_id: str) -> threading.Event | None:
        """非计数安全阀看护线程（V1 无进展 / V2 墙钟 / V3 资源）。

        K2：候选触发由 config 阈值（默认 module17 单源 + env 覆盖）计算 evidence，
        最终判死处置**经 module17 provider.decide**：
        - ``action == "mark_interrupted"`` 才置阀；V1/V2 → ``interrupted(resumable=true)``
          （终态收口时 enqueue_resume）；V3 → policy evidence
          ``proposed_terminal_lifecycle=failed`` → ``failed``（TX_UNAVAILABLE）。
        - policy 未给 mark_interrupted（escalate/wait/observe，如观察者不可靠/豁免）→
          不置阀、不杀（unknown/slow ≠ dead）。
        触发后**不直接写终态**：只置阀标记 + cancel/halt，打断阻塞中的 provider 读；
        终态仍由 turn 退出路径经唯一 durable writer 收口（exactly-once / 单写者不破）。
        无任何阀开启 → 返回 ``None``（RED 消融臂：无阀即挂住）。
        """
        cfg = self.config
        progress_s = max(0.0, float(getattr(cfg, "safety_progress_timeout_s", 0.0) or 0.0))
        wall_s = max(0.0, float(getattr(cfg, "safety_run_wall_clock_s", 0.0) or 0.0))
        rss_limit = max(0, int(getattr(cfg, "safety_rss_limit_mb", 0) or 0))
        avail_floor = max(0, int(getattr(cfg, "safety_avail_floor_mb", 0) or 0))
        if not (progress_s > 0 or wall_s > 0 or rss_limit > 0 or avail_floor > 0):
            return None
        raw_interval = getattr(cfg, "safety_check_interval_s", None)
        if raw_interval is None:
            raw_interval = _anyaforger_threshold("safety_check_interval_s")
        interval = max(0.05, float(raw_interval or 0.0))
        stop = threading.Event()

        def _trip(valve: str, code: str, detail: str, *,
                  decision: dict | None = None) -> None:
            sess.safety_valve = valve
            sess.safety_error_code = code
            sess.safety_detail = detail
            sess.safety_policy = dict(decision) if decision is not None else None
            sess.last_error = f"{valve}: {detail}"
            # 打断阻塞中的 provider 读；主循环退出时由 _ensure_turn_terminal 收口。
            sess.cancel_event.set()
            sess.halt.set()
            self._probe("safety_valve.triggered", sess, valve=valve, detail=detail,
                        policy_action=(decision or {}).get("action"),
                        policy_reason_code=(decision or {}).get("reason_code"),
                        threshold_version=(decision or {}).get("threshold_version"))

        def _watch() -> None:
            while not stop.wait(interval):
                try:
                    with sess.lock:
                        if sess.state == _TERMINAL or sess.halt.is_set():
                            return
                        if sess.active_message_id != message_id:
                            return
                        if sess.safety_valve is not None:
                            return
                        now = time.monotonic()
                        started = float(sess.turn_started_mono or now)
                        progressed = float(sess.last_progress_mono or started)
                        # 批③：活动墙 + suspend 扣除（V2 扣全部 suspend：question/task/IO/...）。
                        # SUSPENDED：合法无进展（绑定外部必然结束源），不判 STALL、不计入 V1/V2。
                        wait_total = float(getattr(sess, "question_wait_accum_s", 0.0) or 0.0)
                        wait_depth = int(getattr(sess, "question_waiting_depth", 0) or 0)
                        wait_started = float(getattr(sess, "question_wait_started_mono", 0.0) or 0.0)
                        if wait_depth > 0 and wait_started > 0:
                            wait_total += now - wait_started
                        wait_total += float(getattr(sess, "task_wait_accum_s", 0.0) or 0.0)
                        wait_total += float(getattr(sess, "suspend_accum_s", 0.0) or 0.0)
                        suspend_kind = getattr(sess, "suspend_kind", None)
                        suspend_started = float(
                            getattr(sess, "suspend_started_mono", 0.0) or 0.0)
                        if suspend_kind is not None and suspend_started > 0:
                            wait_total += now - suspend_started
                        suspended = (wait_depth > 0) or (suspend_kind is not None)
                        progress_age_s = (now - progressed) - wait_total
                        wall_age_s = (now - started) - wait_total
                        if suspended:
                            sess.liveness_state = LIVENESS_SUSPENDED
                        else:
                            candidate = None
                            if progress_s > 0 and progress_age_s >= progress_s:
                                candidate = (
                                    "V1", SAFETY_VALVE_NO_PROGRESS,
                                    SAFETY_ERROR_CODE_TIMEOUT,
                                    f"no progress for {progress_age_s:.3f}s "
                                    f"(limit {progress_s:.3f}s)")
                            elif wall_s > 0 and wall_age_s >= wall_s:
                                candidate = (
                                    "V2", SAFETY_VALVE_WALL_CLOCK,
                                    SAFETY_ERROR_CODE_TIMEOUT,
                                    f"run wall-clock {wall_age_s:.3f}s "
                                    f"(limit {wall_s:.3f}s)")
                            if candidate is not None:
                                valve_hint, valve, code, detail = candidate
                                sess.liveness_state = LIVENESS_STALLED
                                decision = self._policy_decide_for_session(
                                    sess,
                                    evidence={
                                        "safety_valve": valve_hint,
                                        "observer_health": "healthy",
                                        "coverage_status": "complete",
                                        "progress_age_ms": int(max(0.0, progress_age_s) * 1000),
                                        "wall_clock_elapsed_ms": int(max(0.0, wall_age_s) * 1000),
                                    },
                                    now_ms=self.port.now_ms())
                                if decision.get("action") == "mark_interrupted":
                                    _trip(valve, code, detail, decision=decision)
                                    return
                                sess.liveness_state = LIVENESS_ACTIVE
                                self._probe("safety_valve.policy_denied", sess,
                                            valve=valve_hint,
                                            action=decision.get("action"),
                                            reason_code=decision.get("reason_code"))
                            else:
                                sess.liveness_state = LIVENESS_ACTIVE
                        if rss_limit > 0 or avail_floor > 0:
                            usage = _read_resource_usage()
                            if usage is not None:
                                rss_mb, avail_mb = usage
                                candidate = None
                                if rss_limit > 0 and rss_mb > rss_limit:
                                    candidate = (f"rss {rss_mb:.0f}MB > {rss_limit}MB")
                                elif avail_floor > 0 and avail_mb < avail_floor:
                                    candidate = (f"avail {avail_mb:.0f}MB < {avail_floor}MB")
                                if candidate is not None:
                                    decision = self._policy_decide_for_session(
                                        sess,
                                        evidence={
                                            "safety_valve": "V3",
                                            "observer_health": "healthy",
                                            "coverage_status": "complete",
                                            "rss_mb": float(rss_mb),
                                            "avail_mb": float(avail_mb),
                                        },
                                        now_ms=self.port.now_ms())
                                    if decision.get("action") == "mark_interrupted":
                                        _trip(SAFETY_VALVE_RESOURCE,
                                              SAFETY_ERROR_CODE_RESOURCE, candidate,
                                              decision=decision)
                                        return
                                    self._probe("safety_valve.policy_denied", sess,
                                                valve="V3",
                                                action=decision.get("action"),
                                                reason_code=decision.get("reason_code"))
                except Exception as exc:  # noqa: BLE001 - 看护线程故障不得拖垮执行面
                    self._probe("safety_valve.watch_error", sess,
                                err=f"{type(exc).__name__}: {exc}")
                    return

        threading.Thread(target=_watch, name=f"safety-{sess.session_id}",
                         daemon=True).start()
        return stop

    def _ensure_turn_terminal(self, sess: SessionState, message_id: str) -> None:
        """终态兜底：turn 退出时若既非 terminal 又无新 turn 接管，补写真实终态。

        - 已 terminal → 不重复写（R15 run 级恰好一次）。
        - 新 turn 已接管（active_message_id 变更且未 halt）→ 不代写（归新 turn）。
        - reason：V1/V2 安全阀→interrupted(resumable)；取消(cancel_event/halt)→interrupted；
          有错误/V3 资源阀→failed；否则 completed。
        - fence/资源竞争导致写不进 → 标 `terminal_pending` + 显式 probe + 保持非 terminal
          （不静默假绿；由启动孤儿对账补写「中断(可续)」）。
        """
        with sess.lock:
            if sess.state == _TERMINAL:
                return
            if sess.active_message_id != message_id and not sess.halt.is_set():
                return
            if sess.halt.is_set() and not sess.last_error:
                # halt 但无错误且未写 terminal：属租约冻结/回收路径（E12），终态归 reclaim
                # （session.terminal interrupted, resumable=true）/ 真实 interrupt（已先写 terminal）。
                # 不在此代写，避免与 reclaim 竞写同一终态。
                self._probe("terminal.fallback_defer_reclaim", sess)
                return
            # 模块17 §0.4-4/5：V1 无进展 / V2 墙钟 = 进度停滞（transient）→
            # terminal(interrupted, resumable=true)+requeue；**不再写 failed 再补 resumable 标记**。
            # V3 资源阀 / 真实错误仍为 failed（带目录内 error_code）。
            # K2：安全阀终态语义消费 module17 provider.decide 决策（sess.safety_policy 快照；
            # 缺失时复算 decide）：mark_interrupted + proposed failed → V3 failed；否则 V1/V2
            # → interrupted(resumable=policy.resumable 默认 true) + enqueue_resume。
            policy_decision = self._safety_policy_decision(sess)
            stalled_valve = sess.safety_valve in (
                SAFETY_VALVE_NO_PROGRESS, SAFETY_VALVE_WALL_CLOCK)
            if policy_decision is not None:
                ev_out = policy_decision.get("evidence")
                ev_out = ev_out if isinstance(ev_out, dict) else {}
                if ev_out.get("proposed_terminal_lifecycle") == "failed":
                    reason = "failed"
                    resumable_flag: bool | None = None
                    stalled_valve = False
                else:
                    reason = "interrupted"
                    raw_res = policy_decision.get("resumable")
                    resumable_flag = (raw_res if isinstance(raw_res, bool) else True)
                    stalled_valve = True
            elif stalled_valve:
                reason = "interrupted"
                resumable_flag = True
            else:
                resumable_flag = None
                if sess.halt.is_set() or sess.cancel_event.is_set():
                    reason = "interrupted" if not sess.last_error else "failed"
                elif sess.last_error:
                    reason = "failed"
                else:
                    reason = "completed"
            # B1：安全阀收口时携带目录内 error_code（failed 的硬约束）。
            valve_code = sess.safety_error_code if reason == "failed" else None
            try:
                self._terminate_locked(sess, reason, error_code=valve_code,
                                       resumable=resumable_flag)
                self._probe("terminal.fallback", sess, reason=reason,
                            safety_valve=sess.safety_valve)
                # 模块17 运行时 stall 回收：V1/V2 是「传输/进度停滞」而非硬失败——
                # 收口为「中断(可续)」并入 requeue，由 P3 续跑（不弃子、不重来）。
                # V3 资源阀与用户显式 interrupt 不续跑（前者资源不足、后者人类意图）。
                if stalled_valve:
                    self.enqueue_resume(sess.session_id)
            except ExecutionError as exc:
                if str(getattr(exc, "code", "")) == "EUREKA_SESSION_TERMINAL":
                    return
                # 模块17 #3.2（B4）：非 SESSION_TERMINAL（fence / append 失败）不得静默吞。
                # 落「待补写」事实（内部标记 + 显式 probe + 保持非 terminal），由启动孤儿
                # 对账补写「中断(可续)」——不伪造 completed/failed 的假绿。
                sess.terminal_pending = True
                if not sess.last_error:
                    sess.last_error = f"{getattr(exc, 'code', type(exc).__name__)}: {exc}"
                self._probe("terminal.fallback_failed", sess, reason=reason,
                            err=str(exc), terminal_pending=True)
            except Exception as exc:  # noqa: BLE001 - 非 ExecutionError 同样不得静默
                sess.terminal_pending = True
                if not sess.last_error:
                    sess.last_error = f"{type(exc).__name__}: {exc}"
                self._probe("terminal.fallback_failed", sess, reason=reason,
                            err=f"{type(exc).__name__}: {exc}", terminal_pending=True)

    @staticmethod
    def _probe(event: str, sess: SessionState, **fields: Any) -> None:
        """结构化诊断探针（stderr；单行、有界）。默认关闭，仅 EUREKA_EXEC_PROBE=1 时输出，
        避免高体量 stderr 写入（shard stderr 为 PIPE）造成阻塞/噪声。"""
        if str(os.environ.get("EUREKA_EXEC_PROBE", "")).strip().lower() not in (
                "1", "true", "yes", "on"):
            return
        try:
            extra = " ".join(f"{key}={value}" for key, value in fields.items())
            print(f"[exec-probe] {event} session={sess.session_id} {extra}".rstrip(),
                  file=sys.stderr, flush=True)
        except Exception:  # noqa: BLE001 —— 探针失败不得影响执行
            pass

    def _on_model_cancelled(self, sess: SessionState) -> None:
        """模型流被取消：终态恰一次（interrupt 已落则 no-op），不产生任何执行事实。

        K2：安全阀取消的终态语义经 module17 provider.decide（V1/V2 → interrupted
        resumable=true + requeue；V3 → proposed failed + error_code）。
        """
        with sess.lock:
            if sess.state == _TERMINAL:
                return
            sess.halt.set()
            try:
                decision = self._safety_policy_decision(sess)
                if decision is not None:
                    ev_out = decision.get("evidence")
                    ev_out = ev_out if isinstance(ev_out, dict) else {}
                    if ev_out.get("proposed_terminal_lifecycle") == "failed":
                        self._terminate_locked(
                            sess, "failed", error_code=sess.safety_error_code)
                    else:
                        raw_res = decision.get("resumable")
                        self._terminate_locked(
                            sess, "interrupted",
                            resumable=(raw_res if isinstance(raw_res, bool) else True))
                        self.enqueue_resume(sess.session_id)
                elif sess.safety_valve in (
                        SAFETY_VALVE_NO_PROGRESS, SAFETY_VALVE_WALL_CLOCK):
                    # V1/V2 = 进度停滞（transient）→ 中断(可续) + requeue（不弃子）。
                    self._terminate_locked(sess, "interrupted", resumable=True)
                    self.enqueue_resume(sess.session_id)
                elif sess.safety_valve is not None:
                    # V3 资源阀：真实资源越限 → failed + 目录内 error_code。
                    self._terminate_locked(sess, "failed",
                                           error_code=sess.safety_error_code)
                else:
                    # 其它取消（传输断 / shutdown；用户 interrupt 已提前落终态并在此 no-op）
                    # → 中断(可续)。
                    self._terminate_locked(sess, "interrupted", resumable=True)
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
                except Exception as exc:  # noqa: BLE001 - 非 ExecutionError（如 AepError 租约过期）安全收敛
                    # 续租失败抛的是 controller.AepError（非 ExecutionError）；若不收敛会逃逸
                    # turn 线程 → `_ensure_turn_terminal` 可能写「假 completed」。此处只 halt，
                    # 不写终态；终态归独立死亡证据 reclaim / 安全阀 policy / 启动孤儿对账。
                    self._probe("legacy.renew_failed", sess, err=_exception_code(exc))
                    sess.halt.set()
                    return
                sess.expected_next_seq = None
                self._apply_append(sess, result)
                self._project_part(sess, result, index)
        self._finish_turn(sess, message_id)

    # ------------------------------------------------------- model execution
    @staticmethod
    def _is_reasoning_only_response(response) -> bool:
        """模型本轮只产出 reasoning/CoT：无 tool_call，且 text 为空、等同或以 reasoning 为前缀。

        "只思考、没行动"的 stop 属过早收束（MiniMax-M4 常见：text 是 reasoning 的轻微扩展，
        下一步才行动），**不得**判 completed（模块17 · 不假绿 / unknown≠completed）。
        """
        reasoning = str(getattr(response, "reasoning", "") or "").strip()
        if not reasoning:
            return False
        text = str(getattr(response, "text", "") or "").strip()
        if not text or text == reasoning:
            return True
        return text.startswith(reasoning)

    def _reasoning_only_context_overflow(self, sess: SessionState, message_id: str,
                                         response) -> bool:
        """reasoning-only 分支的上下文满判定（CONTRACT B3）。

        命中时走 ``_fail_model("model_context_overflow", ...)``（不 enqueue_resume）；
        返回 True 表示已处理（调用方直接 return）。未命中返回 False（走原可续中断）。
        """
        limit_context = self._context_limit_for_session(sess)
        if limit_context is None or limit_context <= 0:
            return False
        raw_usage = getattr(response, "usage", None)
        usage = dict(raw_usage) if isinstance(raw_usage, dict) else {}
        resp_prompt = _positive_int_value(usage.get("prompt_tokens"))
        with sess.lock:
            session_prompt = _positive_int_value(
                getattr(sess, "last_prompt_tokens", None))
        effective_prompt = resp_prompt if resp_prompt is not None else session_prompt
        raw_total = usage.get("total_tokens")
        total_valid = (int(raw_total)
                       if isinstance(raw_total, int) and not isinstance(raw_total, bool)
                       and raw_total >= 0 else None)
        hit = False
        if effective_prompt is not None and \
                effective_prompt * 10 >= int(limit_context) * 9:
            hit = True
        elif total_valid is not None and total_valid >= int(limit_context):
            # CONTRACT B3 修订：total_tokens >= limit 无论 prompt 是否存在/是否低于 90% 均命中。
            hit = True
        if not hit:
            return False
        details: dict[str, Any] = {
            "category": "context_overflow",
            "message": "模型仅返回推理内容且上下文已达上限，无法产出最终答复",
            "trigger": "reasoning_only_at_context_limit",
            "limit_context": int(limit_context),
        }
        if effective_prompt is not None:
            details["prompt_tokens"] = int(effective_prompt)
        http_status = getattr(response, "http_status", None)
        if isinstance(http_status, int) and not isinstance(http_status, bool):
            details["http_status"] = int(http_status)
        with sess.lock:
            if self._turn_cancelled_locked(sess, message_id):
                return True
            self._fail_model(
                sess, "model_context_overflow", error_details=details)
        return True

    def _run_turn_model(self, sess: SessionState, message_id: str) -> None:
        """turn 级工作目录绑定（W6-A）：工具面经 CURRENT_REPO_ROOT 落到会话根。"""
        token = CURRENT_REPO_ROOT.set(str(_workspace_root(sess, self.config)))
        try:
            self._run_turn_model_inner(sess, message_id)
        finally:
            CURRENT_REPO_ROOT.reset(token)

    def _run_turn_model_inner(self, sess: SessionState, message_id: str) -> None:
        # 凭据门按「本轮实际 provider」判定：
        # - provider 池路径（EUREKA_PROVIDER_CONTRACT 已配置）→ 由 `_resolve_runner` 的
        #   `pool.resolve` 按会话 provider fail-closed；**不得**用 legacy `self.runner`
        #   （默认 EUREKA_MODEL_REF，如 deepseek）的凭据误杀。
        #   否则「无云 provider、仅 eureka-local」的降级纯对话会因缺 DEEPSEEK key 被阻断。
        # - 仅 legacy 单 runner 路径（池未配置）→ 保留原回合前 blocked 拦截。
        if self._runner_pool() is None:
            status = self.runner.status() if hasattr(self.runner, "status") else {}
            blocked = status.get("blocked_reason")
            if blocked:
                self._fail_model(sess, str(blocked))
                return

        messages = self._model_messages(sess)
        # V5=A（人类裁决 2026-11-24）：默认向模型提供工具，仅在「明显不需要」时不给。
        # tool_intent（词表）降为观测/提示——写入 message.assistant，不再作放行门；
        # EUREKA_TOOL_POLICY=legacy 逐字回退旧硬门（无词表意图即 tools=None）。
        user_text = self._turn_user_text(sess, message_id)
        tool_intent = has_tool_intent(user_text)
        # K-1/K-2/K-5/K-6：system 文本仅注入**本地模型请求对象**，不写 durable 事件、
        # 不改对外 /message 投影（system 永不落盘）。
        # local-chat 纯对话旁路：不装配 system、强制 tools=None（其余 agent 逐字不变）。
        system_text, tools = _turn_system_and_tools(
            sess, self.config, user_text)
        if system_text:
            messages = [{"role": "system", "content": system_text}] + messages
        if tools:
            # f45 P6（下发子集）：工具限制在本轮**下发面**生效（dispatch 二次校验归 P8）。
            allowed = self.effective_tool_names(sess)
            if allowed != set(ALLOWED_TOOL_NAMES):
                tools = [spec for spec in TOOL_SPECS
                         if (spec.get("function") or {}).get("name") in allowed]
                if not tools:
                    tools = None
                # 受限重建会丢弃 _turn_system_and_tools 已追加的 MCP spec：补回
                # （人类裁决「启用即全允许」；dispatch 对 mcp__* 已放行，避免可调用但不可见）。
                tools = _append_mcp_tool_specs(tools, getattr(sess, "agent", None))
            # 子会话不暴露 question：restrict 从全量重建时再次剔除（协同不破坏）。
            tools = _strip_question_for_child(sess, tools)
        # F701-a（人类裁决）：工具/模型轮次不设硬上限——保留计数用于观测，不做拒绝。
        tool_rounds = 0
        model_calls = 0
        # CONTRACT A3：同一 turn 自动压缩尝试上限（有界防死循环）。
        auto_compaction_attempts = 0
        # 幂等：同一 turn 内重复 tool_call_id 不重复执行（复用缓存结果）。
        tool_cache: dict[str, dict] = {}

        while True:
            if self._turn_cancelled(sess, message_id):
                return
            # W1d：工具轮次内 attach_file 登记的附件并入最后一条 user 消息。
            self._merge_pending_attachments(sess, messages)
            # CONTRACT A2/A3：每次 _model_chat 前检查 90% 阈值并做有界自动压缩。
            if auto_compaction_attempts < MAX_AUTO_COMPACTION_PER_TURN:
                attempted, compacted = self._maybe_auto_compact_in_turn(
                    sess, message_id)
                if attempted:
                    auto_compaction_attempts += 1
                if compacted:
                    messages = self._model_messages(sess)
                    if system_text:
                        messages = [{"role": "system", "content": system_text}] + messages
                if attempted and self._turn_cancelled(sess, message_id):
                    return
            with sess.lock:
                self._maybe_renew_locked(sess)
            response, stream_state = self._model_chat(sess, message_id, messages, tools)
            model_calls += 1
            if self._turn_cancelled(sess, message_id):
                return
            with sess.lock:
                self._maybe_renew_locked(sess)
            appended = self._append_assistant(sess, message_id, response,
                                              tool_intent=tool_intent, stream_state=stream_state)
            if appended is None:
                return
            assistant_mid, assistant_event_id = appended
            messages = messages + self._assistant_model_message(response)
            if not response.tool_calls:
                # 模块17：reasoning-only 守卫——仅 CoT/无实质最终答复的 stop 是过早收束，
                # 收口为「中断(可续)」并入 requeue（P3 续跑），绝不写 completed（不假绿）。
                # CONTRACT B3：若同时上下文已满 → 上下文溢出失败（不续跑，防死循环）。
                if self._is_reasoning_only_response(response):
                    if self._reasoning_only_context_overflow(
                            sess, message_id, response):
                        return
                    with sess.lock:
                        if self._turn_cancelled_locked(sess, message_id):
                            return
                        try:
                            self._terminate_locked(sess, "interrupted", resumable=True)
                        except ExecutionError as exc:
                            self._fail_locked(sess, exc)
                            return
                    self.enqueue_resume(sess.session_id)
                    return
                break
            # F701-a：先朴素记录全部 tool.call（模型请求了什么），再执行。
            # 这样即使 task 等工具长时间阻塞，调用事实也不再“迟到缺席”。
            tool_rounds += 1
            calls_to_run: list[tuple[dict, str]] = []
            for tool_call in response.tool_calls:
                if self._turn_cancelled(sess, message_id):
                    return
                call_ev = self._append_tool_call(
                    sess, message_id, assistant_mid, assistant_event_id, tool_call)
                if call_ev is None:
                    return
                calls_to_run.append((tool_call, call_ev))
            # 第一遍：按序**执行**本轮全部调用（async task 立即启动，保证 fan-out>1），
            # 此时不回填 tool.result，以便在第二遍按原序回填（消息顺序稳定）。
            # D：仅读发现工具同批并行，缩短工具墙钟（不改模型 turn / HTTP / SSE）。
            # 批⑤：分段——连续只读段并行，副作用/人机交互按顺序屏障串行。
            workers = _tool_parallel_max()
            segments = _plan_tool_segments(
                calls_to_run, _dispatch_order_for_batch(calls_to_run))
            use_segmented = (
                _tool_parallel_enabled()
                and workers >= 2
                and any(seg["kind"] == "parallel" for seg in segments)
            )
            # 批③：外部 IO 工具（bash/search/fetch/upload/...）按 SU-04 逐调用记账，期间
            # V1/V2 预算扣除。**question 不套 SU-04**：其已有 `question_wait_*` 独立记账，
            # 再套会同一区间双扣（安全阀过宽、重复提问可掩盖真 stall）。**task 不套 SU-04**：
            # 同步臂由 `await_child_terminal` 记 SU-01，async 臂的 child 等待在第二遍按 SU-01 记。
            if use_segmented:
                # parallel 段在 `_execute_tool_segmented` 内按 SU-04 记账；
                # single 段复用 `_dispatch_tool_guarded` 的既有 SU-04（排除 question/task）。
                executed = self._execute_tool_segmented(
                    sess, message_id, assistant_mid, calls_to_run, tool_cache)
                if executed is None:
                    return
            else:
                # C2：按 `_dispatch_order_for_batch` 的索引序执行 dispatch（混合批 task 提前），
                # 但结果按原 `calls_to_run` 原序装配 executed，事件/消息顺序不变。
                results_by_index: dict[int, dict] = {}
                for i in _dispatch_order_for_batch(calls_to_run):
                    tool_call, _call_ev = calls_to_run[i]
                    if self._turn_cancelled(sess, message_id):
                        return
                    call_id = tool_call["tool_call_id"]
                    if call_id in tool_cache:
                        result = dict(tool_cache[call_id])
                    else:
                        result = self._dispatch_tool_guarded(
                            sess, message_id, assistant_mid, tool_call)
                        tool_cache[call_id] = dict(result)
                    results_by_index[i] = result
                executed: list[tuple[dict, str, dict]] = [
                    (calls_to_run[i][0], calls_to_run[i][1], results_by_index[i])
                    for i in range(len(calls_to_run))
                ]
            # 第二遍：先对所有 async-running 结果**并发** await（C3），再按原序回填
            # tool.result。并发等待只发生在第二遍；第一遍 dispatch 语义不变。
            await_indices = [
                i for i, (_tc, _ev, result) in enumerate(executed)
                if self._async_task_child_id(result) is not None
            ]
            awaited_results: dict[int, dict] = {}
            if await_indices:
                if self._turn_cancelled(sess, message_id):
                    return
                waiter = concurrent.futures.ThreadPoolExecutor(
                    max_workers=len(await_indices),
                    thread_name_prefix="task-await")
                try:
                    futures = {
                        i: waiter.submit(self._await_async_task_guarded, sess,
                                         executed[i][0], executed[i][2])
                        for i in await_indices
                    }
                    for i, fut in futures.items():
                        awaited_results[i] = fut.result()
                finally:
                    waiter.shutdown(wait=True)
            for idx, (tool_call, call_ev, result) in enumerate(executed):
                if self._turn_cancelled(sess, message_id):
                    return
                if idx in awaited_results:
                    result = awaited_results[idx]
                if not self._append_tool_result(sess, message_id, assistant_mid,
                                                tool_call, call_ev, result):
                    return
                messages.append({
                    "role": "tool",
                    "tool_call_id": tool_call["tool_call_id"],
                    "content": json.dumps(
                        {"ok": result.get("ok"), "content": result.get("content"),
                         "error_code": result.get("error_code")},
                        ensure_ascii=False),
                })
        with sess.lock:
            if self._turn_cancelled_locked(sess, message_id):
                return
            self._finish_turn(sess, message_id)

    def _execute_tool_batch_parallel(
            self, sess: SessionState, message_id: str, assistant_mid: str,
            calls_to_run: list[tuple[dict, str]], tool_cache: dict[str, dict],
            workers: int) -> list[tuple[dict, str, dict]] | None:
        """只读发现工具同批并行执行（主线程装配，worker 仅算 result）。

        - 缓存命中不提交；未命中才 submit，worker 内 ``copy_context().run`` 保留
          ``CURRENT_REPO_ROOT`` 等上下文；**worker 不写事件、不写缓存、不 append**。
        - 结果按 ``calls_to_run`` 原序装配入 ``executed``（第二遍据此按序回填）。
        - 提交前/等待期间检查取消：halt → 取消未启动 future 并返回 ``None``
          （上层按现有语义收口，不新增事件写）。
        工具自带时限（search 20s / 子进程 kill；read/list/grep/glob 快速），故不新增
        批级硬 deadline，仅以 0.1s 周期检查取消（不阻塞超过工具自带上限）。
        """
        results_by_pos: dict[int, dict] = {}
        pending_calls: list[tuple[int, dict]] = []
        for pos, (tool_call, _ev) in enumerate(calls_to_run):
            call_id = tool_call["tool_call_id"]
            if call_id in tool_cache:  # 命中缓存：不重复执行
                results_by_pos[pos] = dict(tool_cache[call_id])
            else:
                pending_calls.append((pos, tool_call))
        if pending_calls:
            executor = concurrent.futures.ThreadPoolExecutor(
                max_workers=min(workers, len(pending_calls)),
                thread_name_prefix="tool-par")
            halted = False
            futures: list[tuple[Any, int, dict]] = []
            try:
                for pos, tool_call in pending_calls:
                    if self._turn_cancelled(sess, message_id):
                        halted = True
                        return None
                    call_id = tool_call["tool_call_id"]
                    ctx = contextvars.copy_context()
                    context = {"service": self, "session": sess,
                               "tool_call_id": call_id, "message_id": assistant_mid}
                    fut = executor.submit(ctx.run, self._dispatch_tool_safe,
                                          tool_call, context)
                    futures.append((fut, pos, tool_call))
                wait_pending = [fut for fut, _pos, _tc in futures]
                while wait_pending:
                    if self._turn_cancelled(sess, message_id):
                        halted = True
                        break
                    _done, wait_pending = concurrent.futures.wait(
                        wait_pending, timeout=0.1)
                if halted:
                    for fut in wait_pending:
                        fut.cancel()
                    return None
                for fut, pos, tool_call in futures:
                    ok, payload = fut.result()
                    call_id = tool_call["tool_call_id"]
                    result = (payload if ok
                              else self._tool_failure_result(sess, tool_call, payload))
                    tool_cache[call_id] = dict(result)
                    results_by_pos[pos] = result
            finally:
                executor.shutdown(wait=not halted, cancel_futures=halted)
        return [(tc, ev, results_by_pos[pos])
                for pos, (tc, ev) in enumerate(calls_to_run)]

    def _execute_tool_segmented(
            self, sess: SessionState, message_id: str, assistant_mid: str,
            calls_to_run: list[tuple[dict, str]],
            tool_cache: dict[str, dict]) -> list[tuple[dict, str, dict]] | None:
        """分段执行：连续只读段并行、副作用/人机交互按顺序屏障串行。

        - 段顺序按 ``_dispatch_order_for_batch``（C2 混合批 task 提前）；
        - parallel 段复用 ``_execute_tool_batch_parallel``（段内 subset + ``_segment_workers``），
          记为 SU-04（finally 结算）；仅含 ``READ_ONLY_TOOLS``；
        - single 段用 ``_dispatch_tool_guarded``（既有 SU-04，排除 question/task）；
        - 结果按**原 calls_to_run 索引**装配（第二遍据此原序回填）；取消返回 ``None``。
        """
        order = _dispatch_order_for_batch(calls_to_run)
        segments = _plan_tool_segments(calls_to_run, order)
        results_by_index: dict[int, dict] = {}
        for segment in segments:
            if self._turn_cancelled(sess, message_id):
                return None
            indices = segment["indices"]
            if segment["kind"] == "parallel":
                subset = [calls_to_run[i] for i in indices]
                names = [calls_to_run[i][0].get("name", "") for i in indices]
                workers = _segment_workers(names)
                self._suspend_begin(sess, SUSPEND_KIND_EXTERNAL_IO)
                try:
                    executed = self._execute_tool_batch_parallel(
                        sess, message_id, assistant_mid, subset, tool_cache, workers)
                finally:
                    self._suspend_end(sess, SUSPEND_KIND_EXTERNAL_IO)
                if executed is None:
                    return None
                for orig_idx, (_tc, _ev, result) in zip(indices, executed):
                    results_by_index[orig_idx] = result
            else:
                i = indices[0]
                tool_call, _call_ev = calls_to_run[i]
                call_id = tool_call["tool_call_id"]
                if call_id in tool_cache:
                    result = dict(tool_cache[call_id])
                else:
                    result = self._dispatch_tool_guarded(
                        sess, message_id, assistant_mid, tool_call)
                    tool_cache[call_id] = dict(result)
                results_by_index[i] = result
        return [(calls_to_run[i][0], calls_to_run[i][1], results_by_index[i])
                for i in range(len(calls_to_run))]

    @staticmethod
    def _dispatch_tool_safe(tool_call: dict, context: dict) -> tuple[bool, Any]:
        """worker：仅调用工具；**不写事件/缓存**。异常原样回传主线程处置。"""
        try:
            return True, dispatch_tool(tool_call["name"], tool_call["arguments"],
                                       context=context)
        except Exception as exc:  # noqa: BLE001
            return False, exc

    def _tool_failure_result(self, sess: SessionState, tool_call: dict,
                             exc: BaseException) -> dict:
        """主线程：按既有 ``tool_dispatch_exception`` 兜底构造失败结果。"""
        self._probe("tool.dispatch_exception", sess,
                    call=tool_call["tool_call_id"],
                    err=f"{type(exc).__name__}: {exc}")
        return {"ok": False, "error_code": "tool_dispatch_exception",
                "content": {"error": f"{type(exc).__name__}: {exc}"},
                "name": tool_call["name"]}

    def _dispatch_tool_guarded(self, sess: SessionState, message_id: str,
                               assistant_mid: str, tool_call: dict) -> dict:
        """批③：串行 dispatch 单个工具；非 question/task 外部 IO 按 SU-04 记账。

        - ``question``：已有 ``question_wait_*`` 独立记账，**不**套 SU-04（防同一区间双扣）。
        - ``task``：同步臂由 ``await_child_terminal`` 记 SU-01；**不**套 SU-04。
        - 其它（bash/search/fetch/upload/...）：SU-04 begin/end（finally，异常也结算）。
        工具面契约「永不抛」：dispatch 异常兜底为真实失败结果（不丢调用、不假成功）。
        """
        call_id = tool_call["tool_call_id"]
        tool_name = tool_call.get("name")
        suspend = tool_name not in ("question", "task")
        if suspend:
            self._suspend_begin(sess, SUSPEND_KIND_EXTERNAL_IO)
        try:
            return dispatch_tool(tool_name, tool_call["arguments"],
                                 context={"service": self, "session": sess,
                                          "tool_call_id": call_id,
                                          "message_id": assistant_mid})
        except Exception as exc:  # noqa: BLE001
            self._probe("tool.dispatch_exception", sess, call=call_id,
                        err=f"{type(exc).__name__}: {exc}")
            return {"ok": False, "error_code": "tool_dispatch_exception",
                    "content": {"error": f"{type(exc).__name__}: {exc}"},
                    "name": tool_name}
        finally:
            if suspend:
                self._suspend_end(sess, SUSPEND_KIND_EXTERNAL_IO)

    @staticmethod
    def _async_task_child_id(result: dict) -> str | None:
        """识别 async 臂 task 的「running」结果，返回 child_session_id（否则 None）。

        只认 ``content.arm == 'async'`` 且 ``status == 'running'`` 且带 child id 的形态；
        同步臂（已含最终 text）/ 失败结果不走合成路径。
        """
        content = result.get("content")
        if not isinstance(content, dict):
            return None
        if content.get("arm") != "async" or content.get("status") != "running":
            return None
        child_sid = content.get("child_session_id")
        return child_sid if isinstance(child_sid, str) and child_sid else None

    def _await_async_task(self, sess: SessionState, running_result: dict) -> dict:
        """等待 async task 的 child 终态，返回可回填父回合的合成结果（含 child 最终文本）。

        child 在独立 worker 中运行（不持父锁）；父 halt 时中断 child 并返回
        ``task_cancelled``（Turn 收口由既有取消路径处理）。结果形态对齐同步臂 +
        ``arm/status``，保持 ``arm='async'`` 语义。
        """
        child_sid = self._async_task_child_id(running_result)
        if child_sid is None:  # pragma: no cover - 调用方已判定
            return running_result
        subagent_type = "general"
        child = self._sessions.get(child_sid)
        metadata = getattr(child, "metadata", None) if child is not None else None
        if isinstance(metadata, dict):
            value = metadata.get("subagent_type")
            if isinstance(value, str) and value:
                subagent_type = value
        return await_child_terminal(self, child_sid, halt=sess.halt, name="task",
                                    subagent_type=subagent_type, arm="async",
                                    parent=sess)

    def _await_async_task_guarded(self, sess: SessionState, tool_call: dict,
                                  running_result: dict) -> dict:
        """C3：并发 await 的单任务兜底——异常不丢调用、不假成功。

        某 await 抛异常时，该 result 替换为 ``task_failed``（保留原始 error detail）。
        """
        try:
            return self._await_async_task(sess, running_result)
        except Exception as exc:  # noqa: BLE001
            return {
                "ok": False,
                "error_code": "task_failed",
                "name": tool_call.get("name", "task"),
                "content": {"detail": f"{type(exc).__name__}: {exc}"},
            }

    @staticmethod
    def _runner_accepts_on_delta(runner: Any) -> bool:
        """是否可向 runner.chat 传 on_delta（生产 ModelRunner 已支持；旧 stub 自动回退）。"""
        try:
            params = inspect.signature(runner.chat).parameters
        except (TypeError, ValueError):
            return False
        if "on_delta" in params:
            return True
        return any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())

    @staticmethod
    def _runner_accepts_on_reasoning(runner: Any) -> bool:
        """是否可向 runner.chat 传 on_reasoning（旧 stub 不认则回退单条 part.reasoning）。"""
        try:
            params = inspect.signature(runner.chat).parameters
        except (TypeError, ValueError):
            return False
        if "on_reasoning" in params:
            return True
        return any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())

    @staticmethod
    def _runner_accepts_on_activity(runner: Any) -> bool:
        """是否可向 runner.chat 传 on_activity（AC-03；旧 stub 无则自动回退）。"""
        try:
            params = inspect.signature(runner.chat).parameters
        except (TypeError, ValueError):
            return False
        if "on_activity" in params:
            return True
        return any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())

    @staticmethod
    def _runner_accepts_on_tool_call(runner: Any) -> bool:
        """是否可向 runner.chat 传 on_tool_call（C1；旧 stub 无则自动回退）。"""
        try:
            params = inspect.signature(runner.chat).parameters
        except (TypeError, ValueError):
            return False
        if "on_tool_call" in params:
            return True
        return any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())

    @staticmethod
    def _runner_accepts_options(runner: Any) -> bool:
        """是否可向 runner.chat 传 variant options（旧 stub 自动回退，不传）。"""
        try:
            params = inspect.signature(runner.chat).parameters
        except (TypeError, ValueError):
            return False
        if "options" in params:
            return True
        return any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())

    @staticmethod
    def _runner_accepts_session_id(runner: Any) -> bool:
        """是否可向 runner.chat 传 session_id（旧 stub 自动回退，不传）。"""
        try:
            params = inspect.signature(runner.chat).parameters
        except (TypeError, ValueError):
            return False
        if "session_id" in params:
            return True
        return any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())

    def _model_chat(self, sess: SessionState, message_id: str, messages: list[dict],
                    tools: list[dict] | None) -> tuple[Any, dict | None]:
        """调用模型；delta_sink 开启且 runner 支持流式回调时走生命周期增量写路。

        返回 ``(response, stream_state)``。``stream_state`` 为 None = 旧单条 part.text 形；
        非 None 且 ``started`` = 已写 started/delta*/ended（``assistant_mid``/``part_id`` 供
        ``_append_assistant`` 复用，避免重复 assistant 节点与双形混发）。
        """
        runner, options = self._resolve_runner(sess)
        if runner is None:
            raise ModelBlockedError("model_runner_not_configured",
                                    "模型面未配置 runner（不得伪造结果）")
        options_kw: dict = {}
        if options is not None and self._runner_accepts_options(runner):
            options_kw["options"] = options
        session_kw: dict = {}
        if self._runner_accepts_session_id(runner):
            session_kw["session_id"] = sess.session_id
        if (not self.delta_sink or

                not bool(getattr(runner, "stream", False)) or
                not self._runner_accepts_on_delta(runner)):
            # 旧一次性路径天然零输出：同一重试策略直接包装 runner.chat。
            def _legacy_attempt() -> tuple[Any, None]:
                return runner.chat(messages, tools=tools, cancel=sess.cancel_event,
                                   **options_kw, **session_kw), None

            return self._chat_with_retry(sess, message_id, _legacy_attempt)

        cfg = self._delta_cfg
        state: dict = {
            "assistant_mid": new_message_id(), "part_id": new_part_id(),
            "started": False, "ended": False, "aborted": False,
            "text": [], "chunks": 0, "index": 0,
            "buf": [], "buf_len": 0, "buf_bytes": 0,
            "first_mono": None, "last_flush_mono": None,
        }
        # reasoning 生命周期：独立 part_id，**不写入 node.parts**（不新增对外投影 part）。
        rstate: dict = {
            "part_id": new_part_id(),
            "started": False, "ended": False, "aborted": False,
            "text": [], "chunks": 0, "index": 0,
            "buf": [], "buf_len": 0, "buf_bytes": 0,
            "last_flush_mono": None,
        }
        # C1：每个模型响应（= 每个 attempt）至多发射一条 ``session.status(phase=tool_call)``。
        # 由 ``_reset_attempt_buffers`` 在重试同点重置（一个 attempt = 一个模型响应）。
        tool_phase: dict = {"emitted": False}

        def _feed(piece: str) -> None:
            if state["aborted"]:
                return
            # 治本「思考链尾部乱序」：本 step 首个 text 增量到达前，先把 reasoning
            # （含缓冲尾部 / 短 reasoning）全部落账并收口，保证 reasoning 先于 text。
            _flush_reasoning_before_text()
            now = time.monotonic()
            if state["first_mono"] is None:
                state["first_mono"] = now
            state["buf"].append(piece)
            state["buf_len"] += len(piece)
            state["buf_bytes"] += len(piece.encode("utf-8"))
            if not state["started"]:
                elapsed_ms = (now - state["first_mono"]) * 1000.0
                if state["buf_len"] >= cfg["start_chars"] or elapsed_ms >= cfg["start_ms"]:
                    if self._delta_start(sess, message_id, state):
                        self._delta_flush(sess, message_id, state, now)
                return
            max_rows = cfg["max_delta_rows"]
            if max_rows > 0 and state["chunks"] >= max_rows:
                # R-9（2026-12-07 修订）：「行数上限 = 停流」→「行数阈值 = 放宽节奏、永不停流」。
                # 行数不再硬上限，改为 ≤1 行 / max_flush_ms 的速率上限：
                #   k = chunks // max_delta_rows
                #   interval_ms = min(flush_ms * 2**min(k, 8), max_flush_ms)
                k = state["chunks"] // max_rows
                interval_ms = min(cfg["flush_ms"] * (2 ** min(k, 8)), cfg["max_flush_ms"])
                since = now - (state["last_flush_mono"] or state["first_mono"])
                if since * 1000.0 >= interval_ms:
                    self._delta_flush(sess, message_id, state, now)
                return
            since = now - (state["last_flush_mono"] or state["first_mono"])
            byte_hit = cfg["flush_bytes"] > 0 and state["buf_bytes"] >= cfg["flush_bytes"]
            char_hit = cfg["flush_chars"] > 0 and state["buf_len"] >= cfg["flush_chars"]
            time_hit = cfg["flush_ms"] > 0 and since * 1000.0 >= cfg["flush_ms"]
            if byte_hit or char_hit or time_hit:
                self._delta_flush(sess, message_id, state, now)

        def _feed_reasoning(piece: str) -> None:
            if rstate["ended"] or rstate["aborted"]:
                return
            if not isinstance(piece, str) or not piece:
                return
            now = time.monotonic()
            rstate["buf"].append(piece)
            rstate["buf_len"] += len(piece)
            rstate["buf_bytes"] += len(piece.encode("utf-8"))
            if not rstate["started"]:
                if self._r_delta_start(sess, message_id, state, rstate):
                    self._r_delta_flush(sess, message_id, state["assistant_mid"], rstate, now)
                return
            max_rows = cfg["max_delta_rows"]
            if max_rows > 0 and rstate["chunks"] >= max_rows:
                # R-9（2026-12-07 修订）：reasoning 同 text——行阈值达到后放宽节奏、永不停流。
                k = rstate["chunks"] // max_rows
                interval_ms = min(cfg["flush_ms"] * (2 ** min(k, 8)), cfg["max_flush_ms"])
                last = rstate["last_flush_mono"]
                since = (now - last) if last is not None else None
                if since is None or since * 1000.0 >= interval_ms:
                    self._r_delta_flush(sess, message_id, state["assistant_mid"], rstate, now)
                return
            since = now - (rstate["last_flush_mono"] or now)
            byte_hit = cfg["flush_bytes"] > 0 and rstate["buf_bytes"] >= cfg["flush_bytes"]
            char_hit = cfg["flush_chars"] > 0 and rstate["buf_len"] >= cfg["flush_chars"]
            time_hit = cfg["flush_ms"] > 0 and since * 1000.0 >= cfg["flush_ms"]
            if byte_hit or char_hit or time_hit:
                self._r_delta_flush(sess, message_id, state["assistant_mid"], rstate, now)

        def _finalize_reasoning(safe: bool) -> None:
            try:
                if rstate["started"] and not rstate["ended"]:
                    if rstate["buf_len"]:
                        self._r_delta_flush(sess, message_id, state["assistant_mid"],
                                            rstate, time.monotonic())
                    self._r_delta_end(sess, message_id, state["assistant_mid"], rstate)
            except ExecutionError:
                if not safe:
                    raise
            except Exception:  # noqa: BLE001 - 失败收口路径尽力而为，不掩盖主错误
                if not safe:
                    raise

        def _flush_reasoning_before_text() -> None:
            """本 step 首个 text 增量前，先把 reasoning（含缓冲尾部 / 短 reasoning）收口。

            治本「思考链尾部乱序」：保证同一 step 内 reasoning 全部先于该 step 的 text
            落账，避免渲染层在正文后又长出思考块（多 step 之间各自独立，不影响合法顺序）。
            """
            if rstate["ended"] or rstate["aborted"]:
                return
            if not rstate["started"]:
                if rstate["buf_len"] == 0:
                    return
                # 未达 start 阈值但已有缓冲：强制开首（text 已到，reasoning 必须先收口）。
                if not self._r_delta_start(sess, message_id, state, rstate):
                    rstate["aborted"] = True
                    return
            _finalize_reasoning(safe=True)

        def _finalize(safe: bool) -> None:
            try:
                if state["started"] and not state["ended"]:
                    if state["buf_len"]:
                        self._delta_flush(sess, message_id, state, time.monotonic())
                    self._delta_end(sess, message_id, state)
            except ExecutionError:
                if not safe:
                    raise
            except Exception:  # noqa: BLE001 - 失败收口路径尽力而为，不掩盖主错误
                if not safe:
                    raise

        def _activity() -> None:
            # AC-03：任意携带 delta 的原始 chunk（含 tool_calls-only）统一刷新 liveness。
            # 批③：同时 +1 activity_epoch（供父会话等待 child 时观测；见 await_child_terminal）。
            # content/reasoning 与 AC-01/AC-02 的既有刷新重复无害（单调）。
            sess.last_progress_mono = time.monotonic()
            sess.activity_epoch += 1

        def _tool_call(deltas: Any) -> None:
            """C1：首个可识别工具名出现时，为本模型响应发射至多一条 ``session.status``。

            ``deltas`` = 本轮 ``delta.tool_calls`` 列表（可能含多条 / 同批多个工具骨架）。
            ``tools`` 按出现序去重、≤3；``message_id`` 用本轮 assistant message id；
            ``phase_started_at_ms`` 用墙钟 epoch ms（``self.port.now_ms()``）。
            append 走既有 fail-closed（持 ``sess.lock`` + 续租 + expected_seq 不变式）。
            """
            if tool_phase["emitted"]:
                return
            names: list[str] = []
            if isinstance(deltas, list):
                for item in deltas:
                    if not isinstance(item, dict):
                        continue
                    fn = item.get("function")
                    name = fn.get("name") if isinstance(fn, dict) else None
                    if not (isinstance(name, str) and name):
                        raw = item.get("name")
                        name = raw if isinstance(raw, str) and raw else None
                    if name is not None and name not in names:
                        names.append(name)
            if not names:
                return
            tool_phase["emitted"] = True
            tools = names[:3]
            phase_started_at_ms = int(self.port.now_ms())
            assistant_mid = state["assistant_mid"]
            with sess.lock:
                if self._turn_cancelled_locked(sess, message_id):
                    return
                self._maybe_renew_locked(sess)
                self._append_status_locked(sess, _BUSY, data_extra={
                    "phase": "tool_call",
                    "tools": tools,
                    "message_id": assistant_mid,
                    "phase_started_at_ms": phase_started_at_ms,
                })

        chat_kwargs: dict = {"on_delta": _feed}
        if self._runner_accepts_on_reasoning(runner):
            chat_kwargs["on_reasoning"] = _feed_reasoning
        if self._runner_accepts_on_activity(runner):
            chat_kwargs["on_activity"] = _activity
        if self._runner_accepts_on_tool_call(runner):
            chat_kwargs["on_tool_call"] = _tool_call
        chat_kwargs.update(options_kw)
        chat_kwargs.update(session_kw)

        def _reset_attempt_buffers() -> None:
            # 零输出重试：本次尝试未落账的缓冲片段可丢弃（started 一旦为 True 就不重试）。
            state["buf"], state["buf_len"], state["buf_bytes"] = [], 0, 0
            state["first_mono"] = None
            rstate["buf"], rstate["buf_len"], rstate["buf_bytes"] = [], 0, 0
            rstate["last_flush_mono"] = None
            # C1：一个 attempt = 一个模型响应 → 重试时允许新一轮再次发射 phase。
            tool_phase["emitted"] = False

        def _reset_for_new_attempt() -> None:
            """FIX-2：仅 reasoning 失败且重试时，把 attempt 级状态重置为全新。

            旧 attempt 的 reasoning/text 已由 ``_on_attempt_error`` 收口（ended），作为
            独立片段保留；这里给新 attempt 全新的 assistant_mid / part_id / started / 缓冲，
            保证新 attempt 干净重写、两次 reasoning 不合并、不重复 text/tool。
            """
            state.update({
                "assistant_mid": new_message_id(),
                "part_id": new_part_id(),
                "started": False, "ended": False, "aborted": False,
                "text": [], "chunks": 0, "index": 0,
                "buf": [], "buf_len": 0, "buf_bytes": 0,
                "first_mono": None, "last_flush_mono": None,
            })
            rstate.update({
                "part_id": new_part_id(),
                "started": False, "ended": False, "aborted": False,
                "text": [], "chunks": 0, "index": 0,
                "buf": [], "buf_len": 0, "buf_bytes": 0,
                "last_flush_mono": None,
            })
            tool_phase["emitted"] = False

        def _on_attempt_error() -> None:
            # 任何退出（取消 / 失败）：若已提交生命周期则尽力收口，避免悬挂 part；
            # 随后清掉未落账缓冲，供零输出重试复用同一组生命周期状态。
            _finalize_reasoning(safe=True)
            _finalize(safe=True)
            _reset_attempt_buffers()

        def _delta_attempt() -> tuple[Any, dict]:
            response = runner.chat(messages, tools=tools, cancel=sess.cancel_event,
                                   **chat_kwargs)
            _finalize_reasoning(safe=False)
            _finalize(safe=False)
            return response, {
                "assistant_mid": state["assistant_mid"], "part_id": state["part_id"],
                "started": bool(state["started"]), "text": "".join(state["text"]),
                "reasoning_started": bool(rstate["started"]),
            }

        return self._chat_with_retry(
            sess, message_id, _delta_attempt,
            # FIX-2：text 或 tool_call 已发 → 不重试；仅 reasoning 允许重试。
            emitted_fn=lambda: bool(state["started"] or tool_phase["emitted"]),
            on_error=_on_attempt_error,
            on_retry=_reset_for_new_attempt)

    def _retry_backoff_wait(self, sess: SessionState, message_id: str, delay_ms: int) -> None:
        """可取消退避等待：≤50ms 粒度检查 cancel_event；取消按 ``ModelCancelled`` 语义。

        **绝不**用 ``sleep N`` 长阻塞——取消时最迟约 50ms 内响应，且始终有界（delay_ms 有界）。
        """
        deadline = time.monotonic() + max(0, int(delay_ms)) / 1000.0
        while True:
            if sess.cancel_event.is_set() or self._turn_cancelled(sess, message_id):
                raise ModelCancelled(0, None)
            remain = deadline - time.monotonic()
            if remain <= 0:
                return
            sess.cancel_event.wait(min(remain, 0.05))

    def _chat_with_retry(self, sess: SessionState, message_id: str, attempt,
                         *, emitted_fn=None, on_error=None, on_retry=None) -> Any:
        """共用重试策略：仅「本次尝试零输出 + 可重试错误」才重试。

        - 重试前检查 ``cancel_event`` / ``turn_cancelled``（取消走 ``ModelCancelled``，
          不写成 failed/model_timeout）；退避等待本身可取消。
        - 单次模型调用总重试预算（``budget_ms``，从第一次尝试开始计时）：每轮重试前若
          ``elapsed_ms >= budget_ms`` 则不再发起新尝试，直接抛最后一次 ``ModelCallError``。
          **预算是“发起下一轮尝试前”的门，不是硬墙**——在飞的一次尝试仍可跑满 provider 超时，
          故最坏静默仍可能越过 app 侧 90s 终态看门狗（见变更档「残余风险」）。0 = 关闭预算。
        - ``emitted_fn()`` 为真（text / tool_call 已发）后禁止重试，避免重复渲染/重复工具；
          **仅 reasoning** 不算已发（FIX-2：reasoning 不是用户可见答案）。
        - 决定重试时（``on_retry``）在发起下一次 attempt **之前**重置 attempt 级状态为全新，
          使新 attempt 干净重写、旧片段由 ``on_error`` 已收口。
        - 耗尽后原样抛出最后一次 ``ModelCallError``，保持既有 terminal failed 语义。
        """
        max_attempts, backoff_ms, budget_ms = _model_retry_policy()
        started_mono = time.monotonic()
        last_exc: ModelCallError | None = None
        for attempt_index in range(max_attempts):
            if attempt_index > 0:
                if sess.cancel_event.is_set() or self._turn_cancelled(sess, message_id):
                    raise ModelCancelled(0, None)
                elapsed_ms = int((time.monotonic() - started_mono) * 1000)
                if budget_ms > 0 and elapsed_ms >= budget_ms:
                    # 预算耗尽：不再发起新尝试，也不发“即将重试”的 probe（那次重试未发生），
                    # 直接原样抛最后一次失败（既有 failed 语义）。预算是发起前门，非硬墙：
                    # 在飞的一次尝试仍可跑满 provider 超时（详见变更档「残余风险」）。
                    raise last_exc
                self._probe("model.retry", sess, attempt=attempt_index + 1,
                            elapsed_ms=elapsed_ms, budget_ms=budget_ms,
                            code=getattr(last_exc, "code", None),
                            http_status=getattr(last_exc, "http_status", None),
                            latency_ms=getattr(last_exc, "latency_ms", None),
                            ttft_ms=getattr(last_exc, "ttft_ms", None))
                delay_ms = (backoff_ms[min(attempt_index - 1, len(backoff_ms) - 1)]
                            if backoff_ms else 0)
                self._retry_backoff_wait(sess, message_id, delay_ms)
            try:
                return attempt()
            except ModelCallError as exc:
                # FIX-2：emitted 在 on_error 之前取值——on_error 可能清 attempt 级
                # tool_phase/缓冲；若延后取值会把「已发 tool_call」误判为可重试。
                emitted = bool(emitted_fn()) if emitted_fn is not None else False
                if on_error is not None:
                    on_error()
                last_exc = exc
                if (emitted or exc.code not in MODEL_RETRYABLE_CODES
                        or attempt_index + 1 >= max_attempts):
                    raise
                # 决定重试：新 attempt 前把 attempt 级状态重置为全新（delta 路径）。
                if on_retry is not None:
                    on_retry()
            except BaseException:
                # 取消 / 阻断 / 未知异常：不重试，按既有语义向上抛。
                if on_error is not None:
                    on_error()
                raise
        raise last_exc if last_exc is not None else ModelCallError(
            "model_internal_error", "retry loop exhausted without error")

    def _delta_start(self, sess: SessionState, message_id: str, state: dict) -> bool:
        """首写 ``part.text.started``（幂等：仅一次）+ 建内存 assistant 节点。"""
        with sess.lock:
            if self._turn_cancelled_locked(sess, message_id):
                state["aborted"] = True
                return False
            self._maybe_renew_locked(sess)
            result = self.port.append(Envelope(
                aggregate_id=sess.session_id,
                type="part.text.started",
                data={"message_id": state["assistant_mid"], "part_id": state["part_id"],
                      "type": "text"},
                fencing_token=sess.fencing_token,
                correlation_id=message_id,
                expected_seq=sess.expected_next_seq,
            ))
            sess.expected_next_seq = None
            self._apply_append(sess, result)
            sess.last_progress_mono = time.monotonic()
            sess.activity_epoch += 1
            node = self._ensure_assistant_node_locked(sess, state["assistant_mid"], result)
            node.parts.append({"part_id": state["part_id"], "type": "text",
                               "data": {"text": ""}})
            state["started"] = True
            return True

    def _delta_flush(self, sess: SessionState, message_id: str, state: dict, now: float) -> None:
        """窗口合并落账 ``part.text.delta``（非逐 token）；更新内存 part 文本。"""
        chunk = "".join(state["buf"])
        state["buf"] = []
        state["buf_len"] = 0
        state["buf_bytes"] = 0
        if not chunk:
            return
        with sess.lock:
            if self._turn_cancelled_locked(sess, message_id):
                state["aborted"] = True
                return
            self._maybe_renew_locked(sess)
            result = self.port.append(Envelope(
                aggregate_id=sess.session_id,
                type="part.text.delta",
                data={"message_id": state["assistant_mid"], "part_id": state["part_id"],
                      "text": chunk, "index": state["index"]},
                fencing_token=sess.fencing_token,
                correlation_id=message_id,
                expected_seq=sess.expected_next_seq,
            ))
            sess.expected_next_seq = None
            self._apply_append(sess, result)
            state["index"] += 1
            state["chunks"] += 1
            state["text"].append(chunk)
            state["last_flush_mono"] = now
            sess.last_progress_mono = time.monotonic()
            sess.activity_epoch += 1
            self._update_assistant_part_text_locked(
                sess, state["assistant_mid"], state["part_id"], "".join(state["text"]))

    def _delta_end(self, sess: SessionState, message_id: str, state: dict) -> None:
        """收口 ``part.text.ended``（携全文快照；幂等）。取消/失败收口路径亦尽力关闭。"""
        with sess.lock:
            if state["ended"] or sess.state == _TERMINAL:
                return
            if sess.active_message_id is not None and sess.active_message_id != message_id:
                return
            self._maybe_renew_locked(sess)
            full = "".join(state["text"])
            result = self.port.append(Envelope(
                aggregate_id=sess.session_id,
                type="part.text.ended",
                data={"message_id": state["assistant_mid"], "part_id": state["part_id"],
                      "type": "text", "text": full, "chunks": state["chunks"]},
                fencing_token=sess.fencing_token,
                correlation_id=message_id,
                expected_seq=sess.expected_next_seq,
            ))
            sess.expected_next_seq = None
            self._apply_append(sess, result)
            state["ended"] = True
            sess.last_progress_mono = time.monotonic()
            sess.activity_epoch += 1
            self._update_assistant_part_text_locked(
                sess, state["assistant_mid"], state["part_id"], full)

    def _r_delta_start(self, sess: SessionState, message_id: str, state: dict,
                       rstate: dict) -> bool:
        """首写 ``part.reasoning.started``（幂等）；reasoning part 不写入 node.parts。"""
        with sess.lock:
            if self._turn_cancelled_locked(sess, message_id):
                rstate["aborted"] = True
                return False
            self._maybe_renew_locked(sess)
            result = self.port.append(Envelope(
                aggregate_id=sess.session_id,
                type="part.reasoning.started",
                data={"message_id": state["assistant_mid"], "part_id": rstate["part_id"],
                      "type": "reasoning"},
                fencing_token=sess.fencing_token,
                correlation_id=message_id,
                expected_seq=sess.expected_next_seq,
            ))
            sess.expected_next_seq = None
            self._apply_append(sess, result)
            sess.last_progress_mono = time.monotonic()
            sess.activity_epoch += 1
            rstate["started"] = True
            return True

    def _r_delta_flush(self, sess: SessionState, message_id: str, assistant_mid: str,
                       rstate: dict, now: float) -> None:
        """窗口合并落账 ``part.reasoning.delta``（非逐 token）。"""
        chunk = "".join(rstate["buf"])
        rstate["buf"] = []
        rstate["buf_len"] = 0
        rstate["buf_bytes"] = 0
        if not chunk:
            return
        with sess.lock:
            if self._turn_cancelled_locked(sess, message_id):
                rstate["aborted"] = True
                return
            self._maybe_renew_locked(sess)
            result = self.port.append(Envelope(
                aggregate_id=sess.session_id,
                type="part.reasoning.delta",
                data={"message_id": assistant_mid, "part_id": rstate["part_id"],
                      "text": chunk, "index": rstate["index"]},
                fencing_token=sess.fencing_token,
                correlation_id=message_id,
                expected_seq=sess.expected_next_seq,
            ))
            sess.expected_next_seq = None
            self._apply_append(sess, result)
            rstate["index"] += 1
            rstate["chunks"] += 1
            rstate["text"].append(chunk)
            rstate["last_flush_mono"] = now
            sess.last_progress_mono = time.monotonic()
            sess.activity_epoch += 1

    def _r_delta_end(self, sess: SessionState, message_id: str, assistant_mid: str,
                     rstate: dict) -> None:
        """收口 ``part.reasoning.ended``（携全文快照；幂等）。"""
        with sess.lock:
            if rstate["ended"] or sess.state == _TERMINAL:
                return
            if sess.active_message_id is not None and sess.active_message_id != message_id:
                return
            self._maybe_renew_locked(sess)
            full = "".join(rstate["text"])
            result = self.port.append(Envelope(
                aggregate_id=sess.session_id,
                type="part.reasoning.ended",
                data={"message_id": assistant_mid, "part_id": rstate["part_id"],
                      "type": "reasoning", "text": full, "chunks": rstate["chunks"]},
                fencing_token=sess.fencing_token,
                correlation_id=message_id,
                expected_seq=sess.expected_next_seq,
            ))
            sess.expected_next_seq = None
            self._apply_append(sess, result)
            rstate["ended"] = True
            sess.last_progress_mono = time.monotonic()
            sess.activity_epoch += 1

    def _ensure_assistant_node_locked(self, sess: SessionState, assistant_mid: str,
                                      result) -> MessageNode:
        for node in sess.messages:
            if node.message_id == assistant_mid:
                return node
        node = MessageNode(message_id=assistant_mid, role="assistant",
                           seq=int(result.seq), created_at_ms=int(result.appended_at_ms))
        sess.messages.append(node)
        self._enforce_message_window_locked(sess)
        sess.assistant_message_id = assistant_mid
        return node

    @staticmethod
    def _update_assistant_part_text_locked(sess: SessionState, assistant_mid: str,
                                           part_id: str, text: str) -> None:
        for node in sess.messages:
            if node.message_id != assistant_mid:
                continue
            for part in node.parts:
                if part.get("part_id") == part_id:
                    part["data"] = {"text": text}
                    return
            node.parts.append({"part_id": part_id, "type": "text", "data": {"text": text}})
            return

    def _model_messages(self, sess: SessionState) -> list[dict]:
        """按 seq 回放会话历史为 OpenAI chat messages。

        K-1b：user + assistant（含 tool_calls 形）+ tool 结果节点都回放；tool_call 与
        tool_result 配对缺失时**只回放有结果的调用**（跳过孤儿，防 provider 400）。
        仅用于模型请求，不改变对外 /message 投影（tool_calls / tool_results 不落盘）。
        """
        # L-MSG（2026-12-05）：内存热窗口淘汰后，模型回放须从 durable 账本重建**全量**
        # （否则旧 user/assistant/tool 上下文会因淘汰丢失 → prompt 与非淘汰时不等价）。
        # durable 拉取在锁外（避免网络阻塞会话锁），渲染在锁内。
        evicted = int(getattr(sess, "messages_evicted_upto_seq", -1))
        if evicted >= 0:
            _nodes = self._full_history_nodes(sess.session_id)
        else:
            with sess.lock:
                _nodes = list(sess.messages)
        with sess.lock:
            items: list[dict] = []
            ordered = sorted(_nodes, key=lambda n: int(n.seq))
            compaction = sess.compaction if isinstance(
                getattr(sess, "compaction", None), dict) else None
            if compaction is not None:
                # 压缩边界生效：只向模型发送边界后消息（旧文本已被摘要替代）。
                ordered = [n for n in ordered if int(n.seq) > int(compaction["upto_seq"])]
            # W1d：本 turn 内 attach_file 上传的附件只并入**最后一条 user 消息**。
            last_user_seq = None
            for node in ordered:
                if node.role == "user":
                    last_user_seq = node.seq
            pending_atts = list(getattr(sess, "pending_attachments", None) or [])
            for node in ordered:
                if node.role == "user":
                    text = ""
                    for part in node.parts:
                        if part.get("type") == "text":
                            text = str((part.get("data") or {}).get("text") or "")
                            break
                    node_atts = list(getattr(node, "attachments", None) or [])
                    if node.seq == last_user_seq and pending_atts:
                        seen = {str(att.get("file_id")) for att in node_atts}
                        for att in pending_atts:
                            file_id = str(att.get("file_id") or "")
                            if file_id and file_id not in seen:
                                node_atts.append(att)
                                seen.add(file_id)
                    if node_atts:
                        # W1c：带附件 user 消息 -> 多段 content（file 段在前、text 在尾）。
                        content: Any = [
                            {"type": "file", "file_id": str(item.get("file_id"))}
                            for item in node_atts
                        ]
                        content.append({"type": "text", "text": text})
                        items.append({"role": "user", "content": content})
                    else:
                        items.append({"role": "user", "content": text})
                    continue
                if node.role != "assistant":
                    continue
                text = "".join(
                    str((part.get("data") or {}).get("text") or "")
                    for part in node.parts if part.get("type") == "text")
                results = {r.get("tool_call_id"): r for r in node.tool_results}
                paired = [c for c in node.tool_calls if c.get("tool_call_id") in results]
                if not text and not paired:
                    continue
                message: dict = {"role": "assistant", "content": text}
                if paired:
                    message["tool_calls"] = [
                        {"id": c["tool_call_id"], "type": "function",
                         "function": {"name": c.get("name"),
                                      "arguments": c.get("arguments")}}
                        for c in paired
                    ]
                items.append(message)
                for call in paired:
                    result = results[call["tool_call_id"]]
                    items.append({
                        "role": "tool",
                        "tool_call_id": call["tool_call_id"],
                        "content": json.dumps(
                            {"ok": result.get("ok"), "content": result.get("content"),
                             "error_code": result.get("error_code")},
                            ensure_ascii=False),
                    })
            if compaction is not None:
                summary = compaction.get("summary")
                if isinstance(summary, str) and summary:
                    items.insert(0, {"role": "user",
                                     "content": "[此前对话压缩摘要]\n\n" + summary})
            return items

    def _merge_pending_attachments(self, sess: SessionState, messages: list[dict]) -> None:
        """把本 turn 的 pending 附件并入 ``messages`` 中**最后一条 user 消息**。

        ``_run_turn_model`` 只在 turn 开始时构造一次 ``messages``，工具轮次间复用该列表；
        ``attach_file`` 在工具轮次内登记 pending 后，下一次模型请求前须经本方法同步，
        使 file 段出现在最后一条 user 消息（去重按 file_id；无 pending 时零改动）。
        """
        with sess.lock:
            pending = list(getattr(sess, "pending_attachments", None) or [])
        if not pending or not messages:
            return
        for item in reversed(messages):
            if item.get("role") != "user":
                continue
            content = item.get("content")
            if isinstance(content, list):
                seen = {
                    str(part.get("file_id")) for part in content
                    if isinstance(part, dict) and part.get("type") == "file"
                }
                new_files = []
                for att in pending:
                    file_id = str(att.get("file_id") or "")
                    if file_id and file_id not in seen:
                        seen.add(file_id)
                        new_files.append({"type": "file", "file_id": file_id})
                if new_files:
                    item["content"] = new_files + content
            elif isinstance(content, str):
                files = []
                seen: set[str] = set()
                for att in pending:
                    file_id = str(att.get("file_id") or "")
                    if file_id and file_id not in seen:
                        seen.add(file_id)
                        files.append({"type": "file", "file_id": file_id})
                if files:
                    item["content"] = files + [{"type": "text", "text": content}]
            return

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
                          *, tool_intent: bool = False,
                          stream_state: dict | None = None) -> tuple[str, str] | None:
        with sess.lock:
            if self._turn_cancelled_locked(sess, message_id):
                return None
            # 每轮模型响应是一条独立的 assistant 消息（tool 轮 + 最终轮各自成条）。
            # E2：delta_sink 已提交生命周期时复用其 assistant_mid（durable part 已引用它）。
            text_lifecycle = bool(stream_state and stream_state.get("started"))
            reasoning_lifecycle = bool(stream_state and stream_state.get("reasoning_started"))
            assistant_mid = (str(stream_state["assistant_mid"])
                             if (text_lifecycle or reasoning_lifecycle) else new_message_id())
            reasoning_text = getattr(response, "reasoning", "") or ""
            raw_usage = getattr(response, "usage", None)
            usage_snapshot = dict(raw_usage) if isinstance(raw_usage, dict) else {}
            prompt_tokens = _positive_int_value(usage_snapshot.get("prompt_tokens"))
            if prompt_tokens is not None:
                sess.last_prompt_tokens = prompt_tokens
            assistant_data: dict = {
                "message_id": assistant_mid,
                "role": "assistant",
                "created_at_ms": self.port.now_ms(),
                "text": response.text or "",
                "model": response.model,
                "usage": usage_snapshot,
                "latency_ms": int(response.latency_ms),
                "http_status": int(response.http_status),
                "tool_calls": [dict(call) for call in response.tool_calls],
                "tool_intent": bool(tool_intent),
                # 流式元数据（事件粒度不变：仍是一条 assistant + 一条 part.text）。
                "ttft_ms": int(getattr(response, "ttft_ms", 0) or 0),
                "stream": bool(getattr(response, "stream", False)),
                "chunks": int(getattr(response, "chunks", 0) or 0),
            }
            # add-only：仅当非空时写入 reasoning（空则不写键）。
            if reasoning_text:
                assistant_data["reasoning"] = reasoning_text
            result = self.port.append(Envelope(
                aggregate_id=sess.session_id,
                type="message.assistant",
                data=assistant_data,
                fencing_token=sess.fencing_token,
                correlation_id=message_id,
                expected_seq=sess.expected_next_seq,
            ))
            sess.expected_next_seq = None
            self._apply_append(sess, result)
            # B1：新 assistant 输出 = 观测到的进展（重置 V1 无进展计时）。
            sess.last_progress_mono = time.monotonic()
            sess.activity_epoch += 1
            self._counters["model_calls_total"] += 1
            self._counters["model_tokens_prompt"] += int(
                usage_snapshot.get("prompt_tokens", 0) or 0)
            self._counters["model_tokens_completion"] += int(
                usage_snapshot.get("completion_tokens", 0) or 0)
            sess.assistant_message_id = assistant_mid
            node = self._ensure_assistant_node_locked(sess, assistant_mid, result)
            # K-1b：记录本轮 assistant 的 tool_calls（供下一轮多轮回放；不进 to_dict）。
            if response.tool_calls:
                existing = {c.get("tool_call_id") for c in node.tool_calls}
                for call in response.tool_calls:
                    cid = call.get("tool_call_id")
                    if cid and cid not in existing:
                        node.tool_calls.append({
                            "tool_call_id": cid,
                            "name": call.get("name"),
                            "arguments": call.get("arguments"),
                        })
                        existing.add(cid)
            # reasoning 单条形：生命周期形已落账则跳过；**不写入 node.parts**（不新增投影 part）。
            if reasoning_text and not reasoning_lifecycle:
                reasoning_part_id = new_part_id()
                try:
                    reasoning_result = self.port.append(Envelope(
                        aggregate_id=sess.session_id,
                        type="part.reasoning",
                        data={"message_id": assistant_mid, "part_id": reasoning_part_id,
                              "type": "reasoning", "text": reasoning_text},
                        fencing_token=sess.fencing_token,
                        correlation_id=message_id,
                        expected_seq=sess.expected_next_seq,
                    ))
                except ExecutionError as exc:
                    self._fail_locked(sess, exc)
                    return None
                sess.expected_next_seq = None
                self._apply_append(sess, reasoning_result)
            if text_lifecycle:
                # 生命周期 part 已在流式期落账；仅把最终全文同步进内存 part（不改双形）。
                self._update_assistant_part_text_locked(
                    sess, assistant_mid, str(stream_state["part_id"]), response.text or "")
            elif response.text:
                part_id = new_part_id()
                try:
                    part_result = self.port.append(Envelope(
                        aggregate_id=sess.session_id,
                        type="part.text",
                        data={"message_id": assistant_mid, "part_id": part_id,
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
                node.parts.append({"part_id": part_id, "type": "text",
                                   "data": {"text": response.text}})
            return assistant_mid, result.event_id

    def _append_tool_call(self, sess: SessionState, message_id: str, assistant_mid: str,
                          assistant_event_id: str, tool_call: dict) -> str | None:
        """F701-a：在执行**之前**先落 `tool.call`（真实记录模型请求的调用）。

        返回 tool.call 事件 id（供 tool.result 作 causation）；失败 → fail_locked 且返回 None。
        """
        with sess.lock:
            if self._turn_cancelled_locked(sess, message_id):
                return None
            try:
                self._maybe_renew_locked(sess)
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
            except ExecutionError as exc:
                self._probe("tool.call.append_failed", sess,
                            call=tool_call.get("tool_call_id"), err=str(exc))
                self._fail_locked(sess, exc)
                return None
            sess.expected_next_seq = None
            self._apply_append(sess, call_result)
            # B1：新 tool.call = 进展。
            sess.last_progress_mono = time.monotonic()
            sess.activity_epoch += 1
            self._probe("tool.call.appended", sess, call=tool_call.get("tool_call_id"),
                        name=tool_call.get("name"), seq=int(call_result.seq))
            return call_result.event_id

    def _append_tool_result(self, sess: SessionState, message_id: str, assistant_mid: str,
                            tool_call: dict, call_event_id: str, result: dict) -> bool:
        """执行后落 `tool.result`（causation = 对应 tool.call；失败也如实 ok=false）。"""
        with sess.lock:
            if self._turn_cancelled_locked(sess, message_id):
                return False
            try:
                self._maybe_renew_locked(sess)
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
                    causation_id=call_event_id,
                    correlation_id=message_id,
                    expected_seq=sess.expected_next_seq,
                ))
            except ExecutionError as exc:
                self._probe("tool.result.append_failed", sess,
                            call=tool_call.get("tool_call_id"), err=str(exc))
                self._fail_locked(sess, exc)
                return False
            sess.expected_next_seq = None
            self._apply_append(sess, result_result)
            # K-1b：记录工具结果到对应 assistant 节点（供多轮回放；不进 to_dict）。
            for node in sess.messages:
                if node.message_id != assistant_mid:
                    continue
                cid = tool_call.get("tool_call_id")
                if not any(r.get("tool_call_id") == cid for r in node.tool_results):
                    node.tool_results.append({
                        "tool_call_id": cid,
                        "name": tool_call.get("name"),
                        "content": result.get("content"),
                        "ok": bool(result.get("ok")),
                        "error_code": result.get("error_code"),
                    })
                break
            # B1：新 tool.result = 进展。
            sess.last_progress_mono = time.monotonic()
            sess.activity_epoch += 1
            self._probe("tool.result.appended", sess, call=tool_call.get("tool_call_id"),
                        ok=bool(result.get("ok")), seq=int(result_result.seq))
            return True

    def _fail_model(self, sess: SessionState, error_code: str, *,
                    http_status: int | None = None, latency_ms: int | None = None,
                    ttft_ms: int | None = None,
                    error_details: dict | None = None) -> None:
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
            # provider 分类附加字段（provider / base_resp_status / finish_reason / message），
            # 并入终态 error_details 供父模型与人类读取；绝不覆盖既有 http/latency 字段。
            is_context_overflow = (
                error_code == "model_context_overflow"
                or (isinstance(error_details, dict)
                    and error_details.get("category") == "context_overflow"))
            if is_context_overflow:
                # CONTRACT B1/B2：上下文溢出终态规范化 + 富化（不伪造、可得时补齐）。
                error_code = "model_context_overflow"
                enriched: dict[str, Any] = (
                    dict(error_details) if isinstance(error_details, dict) else {})
                enriched["category"] = "context_overflow"
                msg = enriched.get("message")
                if not isinstance(msg, str) or not msg:
                    msg = "上下文已超出模型上限"
                enriched["message"] = msg[:1000]
                if _positive_int_value(enriched.get("prompt_tokens")) is None:
                    with sess.lock:
                        recorded = _positive_int_value(
                            getattr(sess, "last_prompt_tokens", None))
                    if recorded is not None:
                        enriched["prompt_tokens"] = recorded
                if _positive_int_value(enriched.get("limit_context")) is None:
                    limit_value = self._context_limit_for_session(sess)
                    if limit_value is not None:
                        enriched["limit_context"] = limit_value
                error_details = enriched
            elif isinstance(error_details, dict) and error_details:
                # CONTRACT B1：非超限错误保留 message（≤1000 字符）。
                error_details = dict(error_details)
                if isinstance(error_details.get("message"), str):
                    error_details["message"] = error_details["message"][:1000]
            if isinstance(error_details, dict) and error_details:
                if details is None:
                    details = {}
                details.update(error_details)
            # 模块17 §0.4-5：瞬态（MODEL_RETRYABLE_CODES 重试耗尽 / TX_UNAVAILABLE 传输
            # 瞬态）≠ 硬失败 → terminal(interrupted, resumable=true) + requeue；
            # 真实异常 / blocked / 未知内部错误仍为 failed（带 error_code）。
            transient = _is_transient_model_failure(error_code)
            self._probe("terminal.classify", sess, source_code=error_code,
                        transient=bool(transient), http_status=http_status,
                        latency_ms=latency_ms)
            if transient:
                try:
                    self._terminate_locked(sess, "interrupted", resumable=True)
                except ExecutionError as exc:
                    self._fail_locked(sess, exc)
                    return
                self.enqueue_resume(sess.session_id)
                return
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
            self._enforce_message_window_locked(sess)
        for node in sess.messages:
            if node.message_id == sess.assistant_message_id:
                node.parts.append({"part_id": new_part_id(), "type": "text",
                                   "data": {"text": f"step-{index}", "step": index}})
                break

    def _finish_turn(self, sess: SessionState, message_id: str) -> None:
        with sess.lock:
            if sess.halt.is_set() or sess.state == _TERMINAL:
                return
            # W1d：本 turn 结束（含转入下一条 pending turn 前）清理待附加文件，防泄漏。
            sess.pending_attachments.clear()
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
        # reclaim/中断已写终态后，在飞 worker 的迟到异常（多为 append 被
        # EUREKA_SESSION_TERMINAL 拒绝）不得污染已收口事实（不置 last_error/terminal_pending）。
        if sess.state == _TERMINAL:
            return
        sess.last_error = f"{exc.code}: {exc.message}"
        sess.halt.set()
        # 模块17 §0.4-5：瞬态（重试耗尽 / 传输不可用）≠ 硬失败 → 中断(可续) + requeue。
        # 真实异常仍走 failed（带目录内 error_code）。原因保留于 probe / last_error 供取证。
        transient = _is_transient_model_failure(exc.code)
        self._probe("terminal.classify", sess, source_code=exc.code,
                    transient=bool(transient))
        if transient:
            try:
                self._terminate_locked(sess, "interrupted", resumable=True)
            except Exception as secondary:  # pragma: no cover - 事件面同时故障
                sess.terminal_pending = True
                print(f"[exec] terminal(interrupted) 写入失败 session={sess.session_id}: "
                      f"{secondary}", file=sys.stderr, flush=True)
                return
            self.enqueue_resume(sess.session_id)
            return
        # reason=failed 必须携带目录内非空 error_code（不得 null 掩盖为 run_failed）。
        # 内部 ExecutionError 码（EUREKA_*）映射为目录码，原码保留于 details 供取证。
        try:
            self._terminate_locked(sess, "failed",
                                   error_code=_catalog_code_for_failure(exc.code),
                                   error_details={"source_code": exc.code})
        except Exception as secondary:  # pragma: no cover - 事件面同时故障
            # 模块17 #3.2：终态写入失败不得静默假绿——标记待补写，留启动孤儿对账补写可续中断。
            sess.terminal_pending = True
            print(f"[exec] terminal(failed) 写入失败 session={sess.session_id}: {secondary}",
                  file=sys.stderr, flush=True)

    def _terminate_locked(self, sess: SessionState, reason: str,
                          interrupt_id: str | None = None,
                          error_code: str | None = None,
                          error_details: dict | None = None,
                          resumable: bool | None = None) -> None:
        # B3/G09：持有 sess.lock 使「durable 终态写入 + lease 释放」与续租/重开互斥，
        # 保证 release 使用与终态一致的 token 且晚于最后一条 durable 事实。
        with sess.lock:
            if sess.state == _TERMINAL:
                return
            # HARD-2：interrupt/override 路径的终态契约前置校验（写 terminal 前 fail-closed）。
            if interrupt_id is not None:
                _assert_terminal_contract(reason, error_code, sess.session_id, source="interrupt")
            # failed 硬约束：任何 reason=failed 的终态都必须带非空 error_code。
            # 内部去码路径（如安全阀 _ensure_turn_terminal）统一补目录默认码；
            # 已有非空码（含 model_* 既有命名空间）原样保留，不在本处改语义。
            if reason == "failed" and not (isinstance(error_code, str) and error_code):
                error_code = SAFETY_ERROR_CODE_RESOURCE
            # 2026-12-11（stall-aware）：写终态前尽力续租/重取（写平面已恢复但心跳尚未重取时
            # 补齐 token，避免已完成的回合因旧 token 写不进）；仍是 stall 时交由上层/安全阀
            # 收口，不在此伪造失败。
            if self.controller is not None:
                try:
                    self._maybe_renew_locked(sess)
                except Exception:  # noqa: BLE001 - 续租不可用不阻断终态尝试（下面仍显式写）
                    pass
            sess.halt.set()
            # 模块17 四轴：resumable 仅 interrupted 携带；缺省 True（传输断/半成品/超时均可续），
            # 用户显式 stop 由调用方传 False；completed/failed 一律 None（不落键）。
            if reason == "interrupted":
                effective_resumable: bool | None = True if resumable is None else bool(resumable)
            else:
                effective_resumable = None
            result = self.port.request_terminal(
                session_id=sess.session_id,
                fencing_token=sess.fencing_token,
                reason=reason,
                interrupt_id=interrupt_id,
                final_message_id=sess.active_message_id,
                error_code=error_code,
                error_details=error_details,
                resumable=effective_resumable,
                run_opener_seq=int(getattr(sess, "run_opener_seq", 0) or 0),
            )
            sess.state = _TERMINAL
            sess.version += 1
            sess.seq = int(result.seq)
            sess.terminal_reason = reason
            sess.terminal_event_id = result.event_id
            sess.terminal_error_code = error_code
            # 模块17 #3.2 / §0.4：终态已 durable 落账 → 清待补写标记；record 可续语义
            # （由显式 resumable 决定，不再以 reason=interrupted 一概推断）。
            sess.terminal_pending = False
            sess.interrupted_resumable = (
                bool(effective_resumable) if reason == "interrupted" else False)
            sess.updated_at_ms = int(result.appended_at_ms)
            sess.last_access_mono = time.monotonic()
            sess.active_message_id = None
            sess.pending.clear()
            sess.pending_attachments.clear()
            if self.pool is not None:
                self.pool.mark_state(sess.session_id, _TERMINAL)
            # 终态 durable 已落账（request_terminal 已返回）→ 释放 lease（active→released）。
            self._release_lease_on_terminal_locked(sess)

    # ------------------------------------------------------------- rewind
    def rewind(self, session_id: str, body: Any) -> tuple[int, dict]:
        """撤回某条 user 消息及其后全部（人类裁决 2026-12-09）。

        - 目标：``before_seq`` 或 ``before_message_id`` 二选一（指向 ``message.user``）；
        - 语义：单受控事务删除 ``seq >= before_seq`` 的事件/派生行，保留 ``seq < before_seq``；
        - 撤回后重建内存消息并复位执行态字段，下一次 prompt / ``_model_messages`` 不再看到被删内容；
        - 拒绝：会话活跃/busy 409 ``EUREKA_REWIND_BUSY``；目标非法 409
          ``EUREKA_REWIND_FORBIDDEN_TARGET``；请求非法 400；会话不存在 404。
        """
        if not isinstance(body, dict):
            return _rewind_reject(400, "EUREKA_BAD_REQUEST", "请求体必须是 JSON object")
        has_seq = body.get("before_seq") is not None
        has_mid = body.get("before_message_id") is not None
        if has_seq == has_mid:
            return _rewind_reject(
                400, "EUREKA_BAD_REQUEST", "before_seq 与 before_message_id 必须恰好一个")
        raw_seq = body.get("before_seq")
        raw_mid = body.get("before_message_id")
        if has_seq and (isinstance(raw_seq, bool) or not isinstance(raw_seq, int) or raw_seq < 0):
            return _rewind_reject(400, "EUREKA_BAD_REQUEST", "before_seq 必须是非负整数")
        if has_mid and (not isinstance(raw_mid, str) or not raw_mid):
            return _rewind_reject(
                400, "EUREKA_BAD_REQUEST", "before_message_id 必须是非空字符串")

        try:
            sess = self._get_for_write(session_id)
        except ExecutionError as exc:
            if exc.code == "EUREKA_SESSION_NOT_FOUND":
                return _rewind_reject(404, "EUREKA_SESSION_NOT_FOUND", "session 不存在")
            raise

        with sess.lock:
            if bool(getattr(sess, "purging", False)):
                return _rewind_reject(
                    409, "EUREKA_REWIND_BUSY", "会话正在删除，禁止撤回")
            if self._rewind_busy_locked(sess):
                return _rewind_reject(
                    409, "EUREKA_REWIND_BUSY", "会话活跃/busy，禁止撤回")
            events = self._fetch_session_events_full(session_id)
            created = next(
                (row for row in events if row.get("type") == "session.created"), None)
            if created is None:
                return _rewind_reject(404, "EUREKA_SESSION_NOT_FOUND", "session 不存在")
            created_seq = int(created.get("seq", -1))
            if has_mid:
                target = next(
                    (row for row in events
                     if row.get("type") == "message.user"
                     and str((row.get("data") or {}).get("message_id") or "") == raw_mid),
                    None,
                )
                if target is None:
                    return _rewind_reject(
                        409, "EUREKA_REWIND_FORBIDDEN_TARGET",
                        "before_message_id 不是该会话的 user 消息")
                before_seq = int(target.get("seq", -1))
            else:
                before_seq = int(raw_seq)
            if before_seq <= created_seq:
                return _rewind_reject(
                    409, "EUREKA_REWIND_FORBIDDEN_TARGET", "before_seq 未越过 session.created")
            target_event = next(
                (row for row in events if int(row.get("seq", -1)) == before_seq), None)
            if target_event is None:
                return _rewind_reject(
                    409, "EUREKA_REWIND_FORBIDDEN_TARGET", "before_seq 越界")
            if target_event.get("type") != "message.user":
                return _rewind_reject(
                    409, "EUREKA_REWIND_FORBIDDEN_TARGET", "before_seq 未指向 user 消息")

            try:
                result = self.port.rewind(session_id=session_id, before_seq=before_seq)
            except ExecutionError as exc:
                if exc.code == "EUREKA_BAD_REQUEST":
                    return _rewind_reject(
                        409, "EUREKA_REWIND_FORBIDDEN_TARGET", str(exc.message or exc))
                return _rewind_reject(int(exc.status), exc.code, str(exc.message or exc))

            removed = int(result.get("removed_events", 0))
            new_head = int(result.get("new_head_seq", before_seq - 1))
            self._apply_rewind_locked(sess, session_id, new_head)
            return 200, {
                "ok": True,
                "session_id": session_id,
                "before_seq": before_seq,
                "removed_events": removed,
                "new_head_seq": new_head,
            }

    # -------------------------------------------------------- purge (hard delete)
    def purge_session(self, session_id: str) -> tuple[int, dict]:
        """整会话**物理硬删**（人类裁决 2026-12-14；子会话级联，子→父顺序）。

        - 目标：``session_id`` 及其全部子孙（``SessionState.parent_id`` 内存源 +
          ``session.created.data.parentID`` 账本源，双源 BFS）；
        - 预检：任一目标 busy/活跃 → 409 ``EUREKA_PURGE_BUSY``（保守拒绝，不擅杀进行中会话）；
        - 顺序：先子后父（每个目标经 ``EventPort.purge_session`` 单会话物理删除）；
        - 附件：purge 前从 ``message.user`` 事件 ``data.attachments[].file_id`` 收集 id；
          best-effort 交注入的 ``file_purge_client``（缺省不阻断，失败不阻断真相 purge）；
        - 幂等：根会话不存在（无 ``session.created``）→ 200 ``{already_absent: true}``；
        - 跨 shard 级联无法单事务（残差 R5）：本 shard 内存可见的子孙一次删；不可见者由
          router / 上层登记残差，不静默。
        """
        if not isinstance(session_id, str) or not session_id:
            return _purge_reject(400, "EUREKA_BAD_REQUEST", "session_id 非法", str(session_id))

        events = self._fetch_session_events_full(session_id)
        created = next((row for row in events if row.get("type") == "session.created"), None)
        if created is None:
            return 200, {
                "ok": True,
                "session_id": session_id,
                "already_absent": True,
                "purged": [],
                "removed_events": 0,
                "attachments": [],
            }

        with self._lock:
            snapshot = dict(self._sessions)
        children = self._purge_children_map(snapshot)
        ordered = self._purge_postorder(session_id, children)  # 子 → 父

        # 预检（全部目标真正在途执行/待答问题/正在删除 → 409 保守拒绝，不半删）。
        # idle 元数据租约（create 留下、未发 prompt）不阻塞删除；见 _purge_busy_locked。
        marked: list[SessionState] = []
        busy_sid: str | None = None
        for sid in ordered:
            sess = snapshot.get(sid)
            if sess is None:
                continue
            with sess.lock:
                if self._purge_busy_locked(sess):
                    busy_sid = sid
                    break
                sess.purging = True
                marked.append(sess)
        if busy_sid is not None:
            for sess in marked:
                with sess.lock:
                    sess.purging = False
            return _purge_reject(
                409, "EUREKA_PURGE_BUSY",
                f"会话 {busy_sid} 活跃/busy 或正在删除，禁止删除", session_id)

        def _clear_purging() -> None:
            for sess in marked:
                with sess.lock:
                    sess.purging = False

        attachments = self._collect_purge_attachments(ordered)

        removed_total = 0
        purged: list[str] = []
        for sid in ordered:
            try:
                result = self.port.purge_session(session_id=sid)
            except ExecutionError as exc:
                status = int(getattr(exc, "status", 0) or 0) or 409
                _clear_purging()
                return _purge_partial(
                    status, getattr(exc, "code", "EUREKA_PURGE_FAILED"),
                    str(getattr(exc, "message", None) or exc),
                    session_id, purged, sid, removed_total)
            except Exception as exc:  # noqa: BLE001 - 显式 partial，不静默
                _clear_purging()
                return _purge_partial(
                    503, "EUREKA_NOT_READY",
                    f"purge 失败: {type(exc).__name__}: {exc}",
                    session_id, purged, sid, removed_total)
            removed_total += int((result or {}).get("removed_events", 0))
            purged.append(sid)
            with self._lock:
                self._sessions.pop(sid, None)

        _clear_purging()
        self._purge_attachments_best_effort(attachments)
        return 200, {
            "ok": True,
            "session_id": session_id,
            "already_absent": False,
            "purged": purged,
            "removed_events": removed_total,
            "attachments": attachments,
        }

    def _purge_children_map(self, snapshot: dict) -> dict[str, list[str]]:
        """构建 ``parent -> [children]``（内存 parent_id 主源 + 小规模时账本 parentID 补源）。"""
        children: dict[str, list[str]] = {}
        ledger_fallback = len(snapshot) <= 200
        for sid, sess in snapshot.items():
            parent = str(getattr(sess, "parent_id", "") or "")
            if not parent and ledger_fallback:
                try:
                    evs = self._fetch_session_events_full(sid)
                    created = next(
                        (row for row in evs if row.get("type") == "session.created"), None)
                    parent = str(((created or {}).get("data") or {}).get("parentID") or "")
                except Exception:  # noqa: BLE001 - 读失败不臆造父子关系
                    parent = ""
            if parent:
                children.setdefault(parent, []).append(sid)
        return children

    @staticmethod
    def _purge_postorder(root: str, children: dict[str, list[str]]) -> list[str]:
        """后序遍历：子先于父（含环守卫）；返回删除顺序。"""
        ordered: list[str] = []
        seen: set[str] = set()

        def walk(node: str) -> None:
            if node in seen:
                return
            seen.add(node)
            for child in sorted(children.get(node, [])):
                walk(child)
            ordered.append(node)

        walk(root)
        return ordered

    def _collect_purge_attachments(self, targets: list[str]) -> list[str]:
        """收集目标会话 ``message.user`` 事件的附件 id（去重；读失败跳过，不阻断）。"""
        ids: list[str] = []
        seen: set[str] = set()
        for sid in targets:
            try:
                evs = self._fetch_session_events_full(sid)
            except Exception:  # noqa: BLE001
                continue
            for row in evs:
                if row.get("type") != "message.user":
                    continue
                for att in ((row.get("data") or {}).get("attachments") or []):
                    fid = att.get("file_id") if isinstance(att, dict) else None
                    if isinstance(fid, str) and fid and fid not in seen:
                        seen.add(fid)
                        ids.append(fid)
        return ids

    def _purge_attachments_best_effort(self, file_ids: list[str]) -> None:
        """best-effort 附件删除（注入 ``file_purge_client`` 才生效；失败不阻断真相 purge）。"""
        if not file_ids:
            return
        client = getattr(self, "file_purge_client", None)
        if client is None:
            return
        try:
            client.delete_files(list(file_ids))
        except Exception:  # noqa: BLE001 - 附件删除失败登记残差，不阻断真相 purge
            pass

    # --------------------------------------------- auto compaction (A1-A3)
    def _current_turn_user_seq(self, sess: SessionState, message_id: str) -> int | None:
        """定位当前回合 user 消息 seq（内存优先，失败回读 durable；定位不到返回 None）。"""
        with sess.lock:
            for node in sess.messages:
                if node.role == "user" and node.message_id == message_id:
                    try:
                        return int(node.seq)
                    except (TypeError, ValueError):
                        return None
        try:
            events = self._fetch_session_events_full(sess.session_id)
        except Exception:  # noqa: BLE001 - 回读失败按无法定位处理（安全跳过）
            return None
        for row in events:
            if row.get("type") != "message.user":
                continue
            data = row.get("data") or {}
            if bool(data.get("compaction")):
                continue
            if str(data.get("message_id") or "") == message_id:
                try:
                    return int(row.get("seq", -1))
                except (TypeError, ValueError):
                    return None
        return None

    def _maybe_auto_compact_in_turn(self, sess: SessionState,
                                    message_id: str) -> tuple[bool, bool]:
        """活动 turn 内每次模型调用前的自动压缩门。

        返回 ``(attempted, compacted)``：仅当条件满足并真正发起一次自动压缩时
        ``attempted=True``（计入同 turn 上限）；成功提交 ``compacted=True``。
        """
        limit = self._context_limit_for_session(sess)
        if limit is None or limit <= 0:
            return False, False
        with sess.lock:
            if sess.state == _TERMINAL or sess.halt.is_set() or \
                    sess.active_message_id != message_id:
                return False, False
            if sess.compaction_state == "compacting":
                # 他路正在压缩：本轮跳过，不并发写。
                return False, False
            prompt_tokens = _positive_int_value(getattr(sess, "last_prompt_tokens", None))
        if prompt_tokens is None or prompt_tokens * 10 < int(limit) * 9:
            return False, False
        # 压缩成功后无新内容不再触发（避免对陈旧 last_prompt_tokens 反复压缩）。
        try:
            if not self._has_new_content_since_compaction(sess):
                return False, False
        except Exception:  # noqa: BLE001 - 判定失败保守不触发
            return False, False
        user_seq = self._current_turn_user_seq(sess, message_id)
        if not isinstance(user_seq, int) or isinstance(user_seq, bool) or user_seq <= 0:
            # 无法定位当前 user 或之前无内容 → 安全边界：不触发/不吞当前 turn。
            return False, False
        boundary = int(user_seq) - 1
        try:
            provider, model_id, _variant = self._effective_model(sess)
        except ModelBlockedError:
            return False, False
        committed = self._auto_compact_in_turn(
            sess, message_id, boundary, provider, model_id)
        return True, bool(committed)

    def _auto_compaction_finish_failed_locked(
            self, sess: SessionState, op_id: str, code: str, message: str, *,
            already_locked: bool = False) -> None:
        """自动压缩失败收口（**不调用会结束 turn 的 helper / 不关 carrier run**）。"""
        if not already_locked:
            sess.lock.acquire()
        try:
            if not self._compaction_is_current_locked(sess, op_id):
                return
            sess.compaction_state = "failed"
            sess.compaction_phase = None
            sess.compaction_error = {
                "code": code, "message": message, "retryable": True}
            sess.compaction_updated_at_ms = self.port.now_ms()
            sess.compaction_inflight = False
            sess.compaction_cancel = None
            try:
                self._durable_append_locked(sess, EVENT_COMPACTION_FAILED, {
                    "operation_id": op_id, "error_code": code,
                    "reason": message, "retryable": True, "auto": True})
            except Exception as exc:  # noqa: BLE001 - failed 落账失败不挂死 turn
                self._probe("compaction.auto_failed_append_error", sess, err=str(exc))
        finally:
            if not already_locked:
                sess.lock.release()

    def _auto_compact_in_turn(self, sess: SessionState, message_id: str,
                              boundary: int, provider: str, model_id: str) -> bool:
        """活动 turn 内同步驱动一次自动压缩（复用既有压缩协议与语义）。

        载体适配（CONTRACT A3）：当前 turn worker 同步驱动，在当前 run 内通过
        ``_durable_append_locked`` 写 started/prepared/committed（失败 failed）；
        **不打开/不关闭 carrier run、不调用 ``_terminate_locked``**。
        返回 True 仅当 committed 并应用 ``sess.compaction``。
        """
        op_id = new_compaction_operation_id()
        now = self.port.now_ms()
        cancel_event = threading.Event()
        with sess.lock:
            if sess.state == _TERMINAL or sess.halt.is_set() or \
                    sess.active_message_id != message_id:
                return False
            if sess.compaction_state == "compacting":
                return False
            sess.compaction_state = "compacting"
            sess.compaction_operation_id = op_id
            sess.compaction_phase = "model_call"
            sess.compaction_started_at_ms = now
            sess.compaction_updated_at_ms = now
            sess.compaction_upto_seq = int(boundary)
            sess.compaction_summary = None
            sess.compaction_error = None
            sess.compaction_cancel = cancel_event
            sess.compaction_initiator = "agent"
            sess.compaction_inflight = True
            try:
                self._durable_append_locked(sess, EVENT_COMPACTION_STARTED, {
                    "operation_id": op_id,
                    "initiator": "agent",
                    "boundary": int(boundary),
                    "provider": provider,
                    "model_id": model_id,
                    "auto": True,
                })
            except Exception as exc:  # noqa: BLE001 - 启动落账失败按失败处理
                self._probe("compaction.auto_start_failed", sess, err=str(exc))
                self._auto_compaction_finish_failed_locked(
                    sess, op_id, _error_code(exc, "started_failed"),
                    f"压缩启动落账失败: {exc}", already_locked=True)
                return False

        deadline_hit = {"v": False}
        timer: threading.Timer | None = None
        try:
            messages = self._model_messages(sess)
            if not messages:
                with sess.lock:
                    self._auto_compaction_finish_failed_locked(
                        sess, op_id, "no_content", "无可压缩内容",
                        already_locked=True)
                return False
            messages = list(messages)
            messages.append({"role": "user", "content": _COMPACTION_SUMMARY_PROMPT})
            runner, options = self._resolve_runner(sess)
            if runner is None:
                raise ExecutionError(
                    "EUREKA_NOT_READY", "模型面未配置 runner", sess.session_id,
                    {"reason": "model_runner_not_configured"}, status=503)
            options_kw: dict = {}
            if options is not None and self._runner_accepts_options(runner):
                options_kw["options"] = options
            session_kw: dict = {}
            if self._runner_accepts_session_id(runner):
                session_kw["session_id"] = sess.session_id

            class _AutoCancel:
                """本地压缩取消信号 OR 会话取消/halt（模型调用期间可中断）。"""

                def __init__(self, local, session_cancel, halt):
                    self._local = local
                    self._session_cancel = session_cancel
                    self._halt = halt

                def is_set(self) -> bool:
                    return (self._local.is_set()
                            or self._session_cancel.is_set()
                            or self._halt.is_set())

                def set(self) -> None:
                    self._local.set()

                def wait(self, timeout: float | None = None) -> bool:
                    deadline = None if timeout is None else time.monotonic() + float(timeout)
                    while not self.is_set():
                        if deadline is not None and time.monotonic() >= deadline:
                            return False
                        time.sleep(0.01)
                    return True

            with sess.lock:
                cancel_proxy = _AutoCancel(
                    cancel_event, sess.cancel_event, sess.halt)

            def _on_deadline() -> None:
                deadline_hit["v"] = True
                cancel_event.set()

            timer = threading.Timer(_compaction_deadline_s(), _on_deadline)
            timer.daemon = True
            timer.start()
            try:
                response = runner.chat(
                    messages, tools=None, cancel=cancel_proxy,
                    **options_kw, **session_kw)
            finally:
                timer.cancel()
        except ModelCancelled:
            code = "deadline" if deadline_hit["v"] else "cancelled"
            reason = "压缩超时" if deadline_hit["v"] else "压缩已取消"
            with sess.lock:
                self._auto_compaction_finish_failed_locked(
                    sess, op_id, code, reason, already_locked=True)
            self._probe("compaction.auto_failed", sess, code=code)
            return False
        except (ModelBlockedError, ModelCallError) as exc:
            code = str(getattr(exc, "code", None) or "model_error")
            with sess.lock:
                self._auto_compaction_finish_failed_locked(
                    sess, op_id, code, f"压缩模型调用失败: {exc}",
                    already_locked=True)
            self._probe("compaction.auto_failed", sess, code=code)
            return False
        except Exception as exc:  # noqa: BLE001 - 失败不挂死 turn
            code = _error_code(exc, "compaction_error")
            with sess.lock:
                self._auto_compaction_finish_failed_locked(
                    sess, op_id, code, f"自动压缩失败: {exc}",
                    already_locked=True)
            self._probe("compaction.auto_failed", sess, code=code)
            return False
        finally:
            if timer is not None:
                timer.cancel()

        if deadline_hit["v"]:
            with sess.lock:
                self._auto_compaction_finish_failed_locked(
                    sess, op_id, "deadline", "压缩超时", already_locked=True)
            self._probe("compaction.auto_failed", sess, code="deadline")
            return False
        if cancel_event.is_set() or sess.cancel_event.is_set() or sess.halt.is_set():
            with sess.lock:
                self._auto_compaction_finish_failed_locked(
                    sess, op_id, "cancelled", "压缩已取消", already_locked=True)
            self._probe("compaction.auto_failed", sess, code="cancelled")
            return False
        summary = str(getattr(response, "text", "") or "").strip()
        if not summary:
            with sess.lock:
                self._auto_compaction_finish_failed_locked(
                    sess, op_id, "empty_summary", "压缩未产生摘要",
                    already_locked=True)
            self._probe("compaction.auto_failed", sess, code="empty_summary")
            return False
        try:
            provider, model_id, _variant = self._effective_model(sess)
        except ModelBlockedError as exc:
            with sess.lock:
                self._auto_compaction_finish_failed_locked(
                    sess, op_id, str(getattr(exc, "code", None) or "model_error"),
                    f"压缩模型不可用: {exc}", already_locked=True)
            return False
        with sess.lock:
            if not self._compaction_is_current_locked(sess, op_id):
                return False
            if sess.halt.is_set() or sess.cancel_event.is_set() or cancel_event.is_set():
                self._auto_compaction_finish_failed_locked(
                    sess, op_id, "cancelled", "压缩已取消", already_locked=True)
                return False
            sess.compaction_phase = "committing"
            sess.compaction_updated_at_ms = self.port.now_ms()
            try:
                self._durable_append_locked(sess, EVENT_COMPACTION_PREPARED, {
                    "operation_id": op_id, "summary": summary,
                    "upto_seq": int(boundary),
                    "provider": provider, "model_id": model_id,
                    "initiator": "agent", "auto": True})
                sess.compaction_summary = summary
            except Exception as exc:  # noqa: BLE001 - prepared 失败不提交
                self._auto_compaction_finish_failed_locked(
                    sess, op_id, _error_code(exc, "prepared_failed"),
                    f"prepared 落账失败: {exc}", already_locked=True)
                return False
            if sess.halt.is_set() or sess.cancel_event.is_set() or cancel_event.is_set():
                self._auto_compaction_finish_failed_locked(
                    sess, op_id, "cancelled", "压缩已取消", already_locked=True)
                return False
            try:
                self._durable_append_locked(sess, EVENT_COMPACTION_COMMITTED, {
                    "operation_id": op_id, "summary": summary,
                    "upto_seq": int(boundary),
                    "provider": provider, "model_id": model_id,
                    "initiator": "agent", "auto": True, "status": "committed"})
            except Exception as exc:  # noqa: BLE001 - commit 失败不应用摘要
                self._auto_compaction_finish_failed_locked(
                    sess, op_id, _error_code(exc, "commit_failed"),
                    f"commit 落账失败: {exc}", already_locked=True)
                return False
            sess.compaction = {
                "summary": summary, "upto_seq": int(boundary),
                "provider": provider, "model_id": model_id}
            sess.compaction_state = "succeeded"
            sess.compaction_phase = None
            sess.compaction_summary = summary
            sess.compaction_updated_at_ms = self.port.now_ms()
            sess.compaction_inflight = False
            sess.compaction_cancel = None
            # CONTRACT A3（2026-12-18 独立复核补）：成功提交后陈旧 usage 清零/失效；
            # provider 再次上报合法 usage.prompt_tokens 前不得基于压缩前旧值重复触发。
            sess.last_prompt_tokens = None
            return True

    # ----------------------------------------------------------- compaction
    def summarize(self, session_id: str, body: Any) -> tuple[int, Any]:
        """兼容入口（测试 / 内部）：启动异步压缩并**同步等待** worker 收口。

        HTTP 路径**不得**走此入口（须立即 202，见 ``start_compaction``）。成功 → 200 ``True``；
        无历史 / only_summary → 200 ``True``；模型失败 / 取消 / 超时 → 503 ``EUREKA_NOT_READY``。
        """
        status, payload = self.start_compaction(session_id, body)
        if status == 200 and isinstance(payload, dict) and payload.get("noop"):
            return 200, True
        if status != 202:
            return status, payload
        sess = self._get_for_write(session_id)
        deadline = time.monotonic() + _compaction_deadline_s() + 30.0
        while time.monotonic() < deadline:
            with sess.lock:
                state = sess.compaction_state
                worker = sess.compaction_worker
            if state != "compacting":
                break
            if worker is not None:
                worker.join(timeout=0.1)
            else:
                time.sleep(0.01)
        with sess.lock:
            state = sess.compaction_state
            error = sess.compaction_error
        if state == "succeeded":
            return 200, True
        if state == "cancelled":
            raise ExecutionError("EUREKA_NOT_READY", "压缩被取消", session_id,
                                 {"reason": "cancelled"}, status=503)
        reason = (error or {}).get("code") if isinstance(error, dict) else None
        raise ExecutionError("EUREKA_NOT_READY", f"压缩失败: {reason or 'compaction_failed'}",
                             session_id, {"reason": reason or "compaction_failed"}, status=503)

    def start_compaction(self, session_id: str, body: Any) -> tuple[int, dict]:
        """异步启动压缩 operation（HTTP 主路径；立即返回 202）。

        冻结语义：
        - 真实回合进行中（state==busy，且非本压缩）→ 409 ``EUREKA_SESSION_CONFLICT``(reason=busy)；
        - 已有 active operation → **join**，返回同一 operation（不启动第二次、不 409）；
        - 无新内容（已压缩且边界后无新 user/assistant）→ 200 ``{ok,noop,reason:only_summary}``；
        - 无任何历史 → 200 ``{ok,noop,reason:no_history}``；
        - 否则打开 carrier run（隐藏 opener + started 事件）+ 拉起 daemon worker → 202。
        """
        if body is not None and not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object", session_id)
        initiator = "agent"
        op_requested: str | None = None
        if isinstance(body, dict):
            raw_init = body.get("initiator")
            if raw_init is not None:
                if raw_init not in ("human", "agent"):
                    raise ExecutionError("EUREKA_BAD_REQUEST",
                                         "initiator 必须是 human|agent", session_id,
                                         {"field": "initiator"})
                initiator = raw_init
            raw_op = body.get("operation_id")
            if raw_op is not None:
                if not isinstance(raw_op, str) or not raw_op.strip():
                    raise ExecutionError("EUREKA_BAD_REQUEST",
                                         "operation_id 必须是非空字符串", session_id,
                                         {"field": "operation_id"})
                op_requested = raw_op.strip()
        sess = self._get_for_write(session_id)
        with sess.lock:
            if bool(getattr(sess, "purging", False)):
                raise ExecutionError("EUREKA_SESSION_CONFLICT", "会话正在删除（purging）",
                                     session_id, {"reason": "purging"})
            if sess.state == _BUSY and sess.compaction_state != "compacting":
                raise ExecutionError("EUREKA_SESSION_CONFLICT",
                                     "回合进行中禁止压缩（busy）", session_id,
                                     {"reason": "busy"})
            if sess.compaction_state == "compacting":
                # 单飞 join：返回同一 operation，不启动第二次 worker。
                return 202, {"ok": True, "inflight": True,
                             "operation": _compaction_operation_view(sess)}
            if not self._has_new_content_since_compaction(sess):
                has_applied = isinstance(sess.compaction, dict)
                return 200, {"ok": True, "noop": True,
                             "reason": "only_summary" if has_applied else "no_history",
                             "operation": None}
            try:
                provider, model_id, _variant = self._effective_model(sess)
            except ModelBlockedError as exc:
                raise ExecutionError("EUREKA_NOT_READY",
                                     f"压缩模型不可用: {exc.code}", session_id,
                                     {"reason": getattr(exc, "code", None)}, status=503) from exc
            op_id = op_requested or new_compaction_operation_id()
            boundary = int(sess.seq)
            try:
                self._begin_compaction_carrier_locked(
                    sess, op_id, initiator, boundary, provider, model_id)
            except Exception:
                # carrier 起手失败：尽量收口（不留下“opener 无 terminal”的悬挂 run）。
                try:
                    self._ensure_lease_locked(sess)
                    if sess.state != _TERMINAL:
                        self._terminate_locked(sess, "completed")
                except Exception:  # noqa: BLE001 - 收口失败不掩盖主错误
                    pass
                raise
            now = self.port.now_ms()
            sess.compaction_state = "compacting"
            sess.compaction_operation_id = op_id
            sess.compaction_phase = "model_call"
            sess.compaction_started_at_ms = now
            sess.compaction_updated_at_ms = now
            sess.compaction_upto_seq = boundary
            sess.compaction_summary = None
            sess.compaction_error = None
            sess.compaction_cancel = threading.Event()
            sess.compaction_initiator = initiator
            sess.compaction_inflight = True
            worker = threading.Thread(
                target=self._run_compaction_worker,
                args=(sess, op_id, boundary, initiator),
                name=f"compaction-{session_id}", daemon=True)
            sess.compaction_worker = worker
            worker.start()
            return 202, {"ok": True, "inflight": True,
                         "operation": _compaction_operation_view(sess)}

    def _begin_compaction_carrier_locked(self, sess: SessionState, op_id: str,
                                         initiator: str, boundary: int,
                                         provider: str, model_id: str) -> None:
        """在会话写锁内打开 carrier run（隐藏 opener + started 事件），随后释放租约。

        事件面在关闭态只接受新 run opener，故用隐藏 opener（compaction=True，不建消息节点）
        解锁；生命周期事件全部落在该 carrier run 内。模型调用期间不持有租约、不改
        ``sess.compaction``、不截断上下文。
        """
        was_terminal = sess.state == _TERMINAL
        if was_terminal:
            self._reopen_run_locked(sess)
        else:
            self._ensure_lease_locked(sess)
        mid = new_message_id()
        result = self.port.append(Envelope(
            aggregate_id=sess.session_id,
            type="message.user",
            data={"message_id": mid, "role": "user", "text": "",
                  "parts": None, "delivery": "steer", "compaction": True},
            fencing_token=sess.fencing_token,
            correlation_id=mid,
            expected_seq=sess.expected_next_seq,
        ))
        sess.expected_next_seq = None
        self._apply_append(sess, result)
        sess.active_message_id = None
        sess.assistant_message_id = None
        self._durable_append_locked(sess, EVENT_COMPACTION_STARTED, {
            "operation_id": op_id,
            "initiator": initiator,
            "boundary": int(boundary),
            "provider": provider,
            "model_id": model_id,
        })
        self._release_current_lease_locked(sess)

    def _release_current_lease_locked(self, sess: SessionState) -> None:
        """释放当前持有的租约（模型调用期间不持租约，避免 TTL 过期 + 释放给他人）。"""
        if self.controller is None:
            return
        try:
            self.controller.release(sess.session_id, int(sess.fencing_token),
                                    executor_id=sess.executor_id or None,
                                    shard_id=sess.shard_id or None)
        except Exception:  # noqa: BLE001 - 释放失败不改后续 acquire/fail-closed
            pass
        sess.lease_expires_at_ms = 0

    def _run_compaction_worker(self, sess: SessionState, op_id: str,
                               boundary: int, initiator: str) -> None:
        """后台 worker：模型调用（不持锁、不截断）→ prepared → 原子 commit → 收口。"""
        finished = False
        deadline_hit = {"v": False}
        try:
            messages = self._model_messages(sess)
            if not messages:
                self._finish_compaction_failed_locked(
                    sess, op_id, "no_content", "无可压缩内容", retryable=True)
                finished = True
                return
            messages = list(messages)
            messages.append({"role": "user", "content": _COMPACTION_SUMMARY_PROMPT})
            runner, options = self._resolve_runner(sess)
            if runner is None:
                raise ExecutionError("EUREKA_NOT_READY", "模型面未配置 runner",
                                     sess.session_id, {"reason": "model_runner_not_configured"},
                                     status=503)
            options_kw: dict = {}
            if options is not None and self._runner_accepts_options(runner):
                options_kw["options"] = options
            session_kw: dict = {}
            if self._runner_accepts_session_id(runner):
                session_kw["session_id"] = sess.session_id
            with sess.lock:
                cancel_event = sess.compaction_cancel or threading.Event()

            def _on_deadline() -> None:
                deadline_hit["v"] = True
                cancel_event.set()

            timer = threading.Timer(_compaction_deadline_s(), _on_deadline)
            timer.daemon = True
            timer.start()
            try:
                response = runner.chat(messages, tools=None, cancel=cancel_event,
                                       **options_kw, **session_kw)
            finally:
                timer.cancel()
            if cancel_event.is_set():
                if deadline_hit["v"]:
                    self._finish_compaction_failed_locked(
                        sess, op_id, "deadline", "压缩超时", retryable=True)
                else:
                    self._finish_compaction_cancelled_locked(sess, op_id, "cancelled")
                finished = True
                return
            summary = str(getattr(response, "text", "") or "").strip()
            if not summary:
                self._finish_compaction_failed_locked(
                    sess, op_id, "empty_summary", "压缩未产生摘要", retryable=True)
                finished = True
                return
            provider, model_id, _variant = self._effective_model(sess)
            with sess.lock:
                if not self._compaction_is_current_locked(sess, op_id):
                    return
                self._ensure_lease_locked(sess)
                sess.compaction_phase = "committing"
                sess.compaction_updated_at_ms = self.port.now_ms()
                try:
                    # prepared：完整摘要落账，但**不**设置 sess.compaction、不截断。
                    self._durable_append_locked(sess, EVENT_COMPACTION_PREPARED, {
                        "operation_id": op_id, "summary": summary, "upto_seq": int(boundary),
                        "provider": provider, "model_id": model_id,
                        "initiator": initiator, "auto": False})
                    sess.compaction_summary = summary
                except Exception as exc:  # noqa: BLE001 - prepared 失败 => operation failed
                    self._finish_compaction_failed_locked(
                        sess, op_id, _error_code(exc, "prepared_failed"),
                        f"prepared 落账失败: {exc}", retryable=True, already_locked=True)
                    finished = True
                    return
                if cancel_event.is_set():
                    self._finish_compaction_cancelled_locked(
                        sess, op_id, "cancelled", already_locked=True)
                    finished = True
                    return
                # 原子 commit：单条 ``session.compaction``（committed）；失败则旧摘要保持。
                try:
                    self._durable_append_locked(sess, EVENT_COMPACTION_COMMITTED, {
                        "operation_id": op_id, "summary": summary, "upto_seq": int(boundary),
                        "provider": provider, "model_id": model_id,
                        "initiator": initiator, "auto": False, "status": "committed"})
                except Exception as exc:  # noqa: BLE001 - commit 失败 => 不设置 applied 摘要
                    self._finish_compaction_failed_locked(
                        sess, op_id, _error_code(exc, "commit_failed"),
                        f"commit 落账失败: {exc}", retryable=True, already_locked=True)
                    finished = True
                    return
                # commit 成功：先设置 applied 摘要，再收口 carrier；收尾失败不得回滚/改 failed。
                sess.compaction = {"summary": summary, "upto_seq": int(boundary),
                                   "provider": provider, "model_id": model_id}
                sess.compaction_state = "succeeded"
                sess.compaction_phase = None
                sess.compaction_summary = summary
                sess.compaction_updated_at_ms = self.port.now_ms()
                # CONTRACT A3：手动 compaction 成功提交后同样清零陈旧 usage（与自动路径对齐）。
                sess.last_prompt_tokens = None
                try:
                    self._terminate_locked(sess, "completed")
                except Exception as exc:  # noqa: BLE001 - commit 已成功：只补收尾，不回落
                    self._probe("compaction.closeout_failed", sess, err=str(exc))
                finished = True
        except ModelCancelled:
            if deadline_hit["v"]:
                self._finish_compaction_failed_locked(
                    sess, op_id, "deadline", "压缩超时", retryable=True)
            else:
                self._finish_compaction_cancelled_locked(sess, op_id, "cancelled")
            finished = True
        except (ModelBlockedError, ModelCallError) as exc:
            self._finish_compaction_failed_locked(
                sess, op_id, str(getattr(exc, "code", None) or "model_error"),
                f"压缩模型调用失败: {exc}", retryable=True)
            finished = True
        except ExecutionError as exc:
            self._finish_compaction_failed_locked(
                sess, op_id, str(getattr(exc, "code", None) or "compaction_error"),
                str(exc), retryable=True)
            finished = True
        except Exception as exc:  # noqa: BLE001 - 未知异常：显式 failed，不静默悬挂
            self._finish_compaction_failed_locked(
                sess, op_id, _error_code(exc, "compaction_error"), str(exc), retryable=True)
            finished = True
        finally:
            with sess.lock:
                if sess.compaction_operation_id == op_id:
                    sess.compaction_inflight = False
                    sess.compaction_worker = None
                    sess.compaction_cancel = None
                    sess.compaction_updated_at_ms = self.port.now_ms()
                    if not finished and sess.compaction_state == "compacting":
                        # 兜底：未走任一终态分支也不得留下 compacting 悬挂。
                        sess.compaction_state = "failed"
                        sess.compaction_phase = None
                        if not isinstance(sess.compaction_error, dict):
                            sess.compaction_error = {
                                "code": "compaction_incomplete",
                                "message": "压缩未完成", "retryable": True}

    @staticmethod
    def _compaction_is_current_locked(sess: SessionState, op_id: str) -> bool:
        return (sess.compaction_state == "compacting"
                and sess.compaction_operation_id == op_id)

    def _finish_compaction_failed_locked(self, sess: SessionState, op_id: str,
                                         code: str, message: str, *,
                                         retryable: bool = True,
                                         already_locked: bool = False) -> None:
        """压缩失败收口：写 failed 事件 + 关闭 carrier；**不**触碰 applied 摘要、不截断。"""
        if not already_locked:
            sess.lock.acquire()
        try:
            if not self._compaction_is_current_locked(sess, op_id):
                return
            sess.compaction_state = "failed"
            sess.compaction_phase = None
            sess.compaction_error = {"code": code, "message": message, "retryable": retryable}
            sess.compaction_updated_at_ms = self.port.now_ms()
            try:
                self._ensure_lease_locked(sess)
                self._durable_append_locked(sess, EVENT_COMPACTION_FAILED, {
                    "operation_id": op_id, "error_code": code,
                    "reason": message, "retryable": retryable})
                if sess.state != _TERMINAL:
                    self._terminate_locked(sess, "completed")
            except Exception as exc:  # noqa: BLE001 - 收口失败不掩盖错误语义（operation 已 failed）
                self._probe("compaction.failed_closeout_error", sess, err=str(exc))
        finally:
            if not already_locked:
                sess.lock.release()

    def _finish_compaction_cancelled_locked(self, sess: SessionState, op_id: str,
                                            reason: str, *,
                                            already_locked: bool = False) -> None:
        """压缩取消收口：写 cancelled 事件 + 关闭 carrier；不 commit、不截断、旧摘要保持。"""
        if not already_locked:
            sess.lock.acquire()
        try:
            if not self._compaction_is_current_locked(sess, op_id):
                return
            sess.compaction_state = "cancelled"
            sess.compaction_phase = None
            sess.compaction_updated_at_ms = self.port.now_ms()
            try:
                self._ensure_lease_locked(sess)
                self._durable_append_locked(sess, EVENT_COMPACTION_CANCELLED, {
                    "operation_id": op_id, "reason": reason})
                if sess.state != _TERMINAL:
                    self._terminate_locked(sess, "completed")
            except Exception as exc:  # noqa: BLE001 - 收口失败不掩盖取消语义
                self._probe("compaction.cancelled_closeout_error", sess, err=str(exc))
        finally:
            if not already_locked:
                sess.lock.release()

    def compaction_state(self, session_id: str) -> dict:
        """读面：GET /session/:sid/compaction（operation + 可压缩性）。"""
        sess = self._get_or_rebuild_readonly(session_id)
        with sess.lock:
            has_applied = isinstance(sess.compaction, dict)
            has_new = self._has_new_content_since_compaction(sess)
            active = sess.compaction_state == "compacting"
            can_compact = bool(has_new) and not active
            if has_new:
                block_reason = None
            elif has_applied:
                block_reason = "only_summary"
            else:
                block_reason = None
            operation = _compaction_operation_view(sess)
        return {
            "ok": True,
            "operation": operation,
            "can_compact": bool(can_compact),
            "block_reason": block_reason,
            "has_applied_compaction": bool(has_applied),
            "has_new_content": bool(has_new),
        }

    def cancel_compaction(self, session_id: str, body: Any) -> tuple[int, dict]:
        """取消当前压缩 operation（POST /session/:sid/compaction/cancel）。"""
        if not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object", session_id)
        op_id = body.get("operation_id")
        if not isinstance(op_id, str) or not op_id.strip():
            raise ExecutionError("EUREKA_BAD_REQUEST", "operation_id 必须是非空字符串",
                                 session_id, {"field": "operation_id"})
        op_id = op_id.strip()
        sess = self._get_for_write(session_id)
        with sess.lock:
            if bool(getattr(sess, "purging", False)):
                raise ExecutionError("EUREKA_SESSION_CONFLICT", "会话正在删除（purging）",
                                     session_id, {"reason": "purging"})
            if sess.compaction_state != "compacting" or \
                    sess.compaction_operation_id != op_id:
                raise ExecutionError("EUREKA_SESSION_CONFLICT",
                                     "压缩未在进行或 operation 不匹配", session_id,
                                     {"reason": "compaction_not_active"}, status=409)
            if sess.compaction_cancel is not None:
                sess.compaction_cancel.set()
            sess.compaction_updated_at_ms = self.port.now_ms()
            return 202, {"ok": True, "state": "cancelling",
                         "operation": _compaction_operation_view(sess)}

    def _has_new_content_since_compaction(self, sess: SessionState) -> bool:
        """压缩边界后是否出现新的 user/assistant 内容（内存 + durable 回读；隐藏 opener 不算）。"""
        compaction = sess.compaction if isinstance(getattr(sess, "compaction", None), dict) else None
        if compaction is None:
            return self._has_any_content(sess)
        try:
            upto = int(compaction.get("upto_seq", -1))
        except (TypeError, ValueError):
            upto = -1
        with sess.lock:
            for node in sess.messages:
                if node.role in ("user", "assistant") and int(node.seq) > upto:
                    return True
            evicted = int(getattr(sess, "messages_evicted_upto_seq", -1))
        if evicted >= 0:
            for row in self._fetch_session_events_full(sess.session_id):
                seq = int(row.get("seq", -1))
                if seq <= upto:
                    continue
                etype = row.get("type")
                data = row.get("data") or {}
                if etype == "message.user" and not bool(data.get("compaction")):
                    return True
                if etype == "message.assistant":
                    return True
        return False

    def _has_any_content(self, sess: SessionState) -> bool:
        """会话是否已有任何真实 user/assistant 内容（内存 + durable 回读）。"""
        with sess.lock:
            if any(n.role in ("user", "assistant") for n in sess.messages):
                return True
            evicted = int(getattr(sess, "messages_evicted_upto_seq", -1))
        if evicted >= 0:
            for row in self._fetch_session_events_full(sess.session_id):
                etype = row.get("type")
                data = row.get("data") or {}
                if etype == "message.user" and not bool(data.get("compaction")):
                    return True
                if etype == "message.assistant":
                    return True
        return False

    def _purge_busy_locked(self, sess: SessionState) -> bool:
        """整会话物理硬删前置门（调用方持 ``sess.lock``）。

        区分「活跃执行」与「idle 元数据租约」：

        - busy 判据 = 真正在途执行 / 待答问题 / 未完成写入：``state==busy``、``purging``
          （删除进行中）、压缩进行中、worker 存活、pending 队列非空、``expected_next_seq``
          未落、``active_message_id`` 非空、``question_waiting_depth>0``、``terminal_pending``；
        - **不查 controller active/draining lease**：create 时取得的租约在 idle（未发 prompt）
          期间只是元数据租约（且过期后行状态仍为 active），不得永久阻塞删除；真正 running
          由 ``state==busy`` + worker/pending/active_message/question 等信号保护，prompt 在
          ``sess.lock`` 内同步置 busy（无逃逸窗口）；已过期 lease 同样不阻塞。
        """
        if sess.state == _BUSY:
            return True
        if bool(getattr(sess, "purging", False)):
            return True
        if sess.compaction_state == "compacting" or bool(
                getattr(sess, "compaction_inflight", False)):
            return True
        comp_worker = getattr(sess, "compaction_worker", None)
        if comp_worker is not None and comp_worker.is_alive():
            return True
        worker = sess.worker
        if worker is not None and worker.is_alive():
            return True
        if sess.pending:
            return True
        if sess.expected_next_seq is not None:
            return True
        if sess.active_message_id is not None:
            return True
        if int(getattr(sess, "question_waiting_depth", 0) or 0) > 0:
            return True
        if bool(getattr(sess, "terminal_pending", False)):
            return True
        return False

    def _rewind_busy_locked(self, sess: SessionState) -> bool:
        """撤回前置门（语义同 ``_session_is_active_locked``，但调用方持 ``sess.lock``）。

        任一成立即拒绝：busy / worker 存活 / 有 pending / 未完成 append（expected_next_seq）/
        非终态且持有 active/draining 租约或内存租约未到期。
        """
        if sess.state == _BUSY:
            return True
        # 压缩进行中亦视为 busy（carrier run 开着，撤回会破坏生命周期事件原子性）。
        if sess.compaction_state == "compacting":
            return True
        worker = sess.worker
        if worker is not None and worker.is_alive():
            return True
        if sess.pending:
            return True
        if sess.expected_next_seq is not None:
            return True
        if sess.state != _TERMINAL:
            if self.controller is not None:
                try:
                    lease = self.controller.lease(sess.session_id)
                except Exception:  # noqa: BLE001 - 判定不了就保守拒绝
                    return True
                if lease is not None and lease.state in ("active", "draining"):
                    return True
            if sess.lease_expires_at_ms and \
                    int(sess.lease_expires_at_ms) > int(self.port.now_ms()) and \
                    sess.executor_id:
                return True
        return False

    def _apply_rewind_locked(self, sess: SessionState, session_id: str,
                             new_head_seq: int) -> None:
        """撤回成功后从截断后 durable 重建内存消息并复位执行态字段（调用方持 ``sess.lock``）。"""
        events = self._fetch_session_events_full(session_id)
        sess.messages = _project_history_nodes(events)
        sess.compaction = _project_compaction(events)
        sess.last_prompt_tokens = _latest_prompt_tokens_from_events(events)
        _apply_compaction_operation_overlay(sess, events)
        sess.messages_evicted_upto_seq = -1
        last = events[-1] if events else None
        terminal_rows = [row for row in events if row.get("type") == "session.terminal"]
        closed = bool(terminal_rows and last is not None
                      and last.get("type") == "session.terminal")
        run_start_seq = 0
        if terminal_rows:
            last_i = max(i for i, row in enumerate(events)
                         if row.get("type") == "session.terminal")
            if last_i == len(events) - 1:
                prev = [i for i, row in enumerate(events[:last_i])
                        if row.get("type") == "session.terminal"]
                run_start_seq = int(events[prev[-1]]["seq"]) if prev else 0
            else:
                run_start_seq = int(events[last_i]["seq"])
        terminal = terminal_rows[-1] if terminal_rows else None
        sess.seq = int(new_head_seq)
        sess.run_start_seq = int(run_start_seq)
        # L1-A：run 身份证单独算——当前 run = 最后一条（非压缩）message.user 的 seq。
        sess.run_opener_seq = 0
        for _row in events:
            if _row.get("type") == "message.user" and not (
                    (_row.get("data") or {}).get("compaction")):
                sess.run_opener_seq = int(_row.get("seq") or 0)
        sess.expected_next_seq = None
        sess.active_message_id = None
        sess.assistant_message_id = None
        sess.pending.clear()
        sess.prompts.clear()
        sess.pending_attachments.clear()
        sess.version = sum(1 for row in events if row.get("type") == "message.user") \
            + len(terminal_rows)
        sess.state = _TERMINAL if closed else _IDLE
        sess.terminal_reason = ((terminal.get("data") or {}).get("reason")
                                if closed and terminal is not None else None)
        sess.terminal_event_id = (terminal.get("event_id")
                                  if closed and terminal is not None else None)
        sess.terminal_error_code = ((terminal.get("data") or {}).get("error_code")
                                    if closed and terminal is not None else None)
        sess.last_error = None
        # 撤回前置门保证无 active 租约；清掉内存过期位，避免 idle 态二次撤回/重建被误判 busy。
        sess.lease_expires_at_ms = 0
        sess.halt = threading.Event()
        sess.cancel_event = threading.Event()
        sess.updated_at_ms = self.port.now_ms()
        if self.pool is not None:
            self.pool.mark_state(session_id, sess.state)

    # ------------------------------------------------------------- interrupt
    def interrupt(self, session_id: str, body: Any) -> tuple[int, dict]:
        # F702 面-E F2（additive-only）：记录 abort 真落点进入时刻（不改控制流/语义）。
        _t0 = time.perf_counter()
        _recv_epoch = time.time() * 1000.0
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

        # TX4-EXEC：内部级联失败语义（可选）。默认仍为 interrupted；terminal 只由本
        # executor 经 `_terminate_locked` 写，外部不得借此伪造成功/失败。
        terminal_reason, error_code, error_details = _validate_interrupt_overrides(
            body, session_id
        )

        with sess.lock:
            if bool(getattr(sess, "purging", False)):
                raise ExecutionError("EUREKA_SESSION_CONFLICT", "会话正在删除（purging）",
                                     session_id, {"reason": "purging"})
            if sess.state in (_IDLE, _TERMINAL):
                accepted_at = self.port.now_ms()
                self._counters["interrupts_total"] += 1
                self._counters["interrupt_noop_total"] += 1
                _emit_kernel_recv_timing(
                    session_id, _recv_epoch,
                    (time.perf_counter() - _t0) * 1000.0, 200)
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
            # 模块17 §0.4-7：用户显式 stop → interrupted(resumable=false)（永久，不续跑）；
            # cascade failed override 保持失败语义（不带 resumable）。
            self._terminate_locked(
                sess, terminal_reason, interrupt_id,
                error_code=error_code, error_details=error_details,
                resumable=False if terminal_reason == "interrupted" else None)
            fencing_token = sess.fencing_token
            self._counters["interrupts_total"] += 1
            result = {
                "session_id": session_id,
                "interrupt_id": interrupt_id,
                "accepted_at_ms": accepted_at,
                "state_at_accept": _BUSY,
                "fencing_token": int(fencing_token),
                "terminal_pending": True,
                "terminal_reason": terminal_reason,
            }
        # R18：terminal 在 _terminate_locked 已 durable（state=_TERMINAL），/session/status
        # 立即投影 idle；把 worker 回收移出 202 关键路径（默认后台），仅当
        # EUREKA_INTERRUPT_JOIN_SYNC=1 时保留旧的同步等待（消融/回退控制）。
        if str(os.environ.get("EUREKA_INTERRUPT_JOIN_SYNC", "")).strip().lower() in (
                "1", "true", "yes", "on"):
            self._join_worker(sess)
        else:
            self._join_worker_background(sess)
        _emit_kernel_recv_timing(
            session_id, _recv_epoch,
            (time.perf_counter() - _t0) * 1000.0, 202)
        return 202, result

    def _join_worker(self, sess: SessionState, timeout_s: float | None = None) -> None:
        worker = sess.worker
        if worker is None or not worker.is_alive() or worker is threading.current_thread():
            return
        if timeout_s is None:
            timeout_s = max(0.0, float(getattr(self.config, "interrupt_join_ms", 500)) / 1000.0)
        worker.join(timeout=timeout_s)

    def _join_worker_background(self, sess: SessionState) -> None:
        """R18：把 worker 回收移出 interrupt 的 202 响应关键路径。

        terminal 在 `_terminate_locked` 已落账（state=_TERMINAL），`GET /session/status`
        立即投影 idle；因此阻塞 202 等待 `_join_worker` 只增加停止延迟（R17+ 实测 B_bridge
        新核比旧核多 ~0.33s，其中内核 append 后 `_join_worker`（≤500ms）在 202 关键路径上），
        不改变终态语义（`config.interrupt_join_ms` 注释即此口径）。

        并发安全：重开新 run 时 `_reopen_run_locked` 轮换 halt/cancel Event，但旧 worker 的
        取消判据含 `active_message_id != message_id`（`_turn_cancelled_locked`），旧 message_id
        不匹配即自行退出，不会与新 worker 并发 —— 与同步 join 既有 best-effort（500ms 上限
        本身超时即放行）语义一致，不新增并发窗口。
        """
        worker = sess.worker
        if worker is None or not worker.is_alive() or worker is threading.current_thread():
            return
        timeout_s = max(0.0, float(getattr(self.config, "interrupt_join_ms", 500)) / 1000.0)

        def _reap() -> None:
            try:
                worker.join(timeout=timeout_s)
            except Exception:  # noqa: BLE001 - 回收线程失败不得影响执行面
                pass

        threading.Thread(target=_reap, name=f"reap-{sess.session_id}", daemon=True).start()

    # -------------------------------------------------------- lease reclaim
    def reclaim_expired_leases(
        self,
        *,
        now_ms: int | None = None,
        max_sessions: int | None = None,
        session_ids: list[str] | None = None,
        death_evidence: dict | None = None,
    ) -> dict:
        """回收「lease 已过期但仍 busy」的会话（有界、幂等、可重放；独立于 interrupt）。

        K2 · 判死处置统一经 module17 policy（``provider.decide``，真实生产调用点）：
        - **lease_expired = fencing 非死亡**：无独立死亡证据时 policy 返回 ``action=fence``
          → 不接管、不写终态、不 halt；仅标 ``lease_fenced`` / ``last_status_reason=lease_unknown``
          （fencing/顺延/未知）并入 summary ``fenced``。unknown/slow ≠ dead。
        - **仅独立死亡证据才允许 reclaim**：调用方显式提供 ``death_evidence``
          （如 ``{"independent": True, "reason": "process_exit"}``）→ policy 返回
          ``action=reclaim(terminal=true)`` → 才接管并落 ``session.terminal(interrupted,
          resumable=true)`` + ``enqueue_resume`` 唤醒 P3（不再写 ``session.status(idle)``）。
        - **独立路径**：不触碰 `interrupt` / 终态门，旧 token 写入仍 409（fencing 不放宽）。
        - **有界**：只扫内存会话的前 ``max_sessions`` 个（默认 ``DEFAULT_LEASE_RECLAIM_SCAN_LIMIT``），
          不建定时器 / 后台线程；按需触发（读面默认不触发，见 list_sessions）。
        - **不误伤**：仅处理 ``state == busy`` 且 lease 已过期（或缺失）者；未过期 lease / 活跃 run 跳过。
        - **幂等**：状态守卫（第二次见非 busy 即跳过）+ 账本 run 级「终态恰一次」双保险。
        """
        now = int(self.port.now_ms() if now_ms is None else now_ms)
        limit = (DEFAULT_LEASE_RECLAIM_SCAN_LIMIT if max_sessions is None
                 else max(0, int(max_sessions)))
        with self._lock:
            targets = list(self._sessions.values())
        if session_ids is not None:
            wanted = set(session_ids)
            targets = [sess for sess in targets if sess.session_id in wanted]
        targets = targets[:limit]
        summary: dict = {
            "scanned": 0,
            "reclaimed": 0,
            "fenced": 0,
            "skipped": 0,
            "scan_limit": limit,
            # 组级包 v2：回收终态 reason = interrupted；lease_expired 作为触发原因保留。
            "reason": "interrupted",
            "cause": LEASE_RECLAIM_REASON,
            "sessions": [],
            "fenced_sessions": [],
        }
        for sess in targets:
            summary["scanned"] += 1
            outcome = self._reclaim_if_expired(
                sess, now, death_evidence=death_evidence)
            if outcome is not None and outcome.get("reclaimed"):
                summary["reclaimed"] += 1
                summary["sessions"].append(outcome)
            elif outcome is not None and outcome.get("fenced"):
                summary["fenced"] += 1
                summary["fenced_sessions"].append(outcome)
            else:
                summary["skipped"] += 1
                if outcome is not None:
                    summary.setdefault("errors", []).append(outcome)
        return summary

    def _reclaim_eligible(self, sess: SessionState, now: int) -> bool:
        """回收判据（幂等守卫接缝；消融测试可覆写）。

        先做**廉价的**内存状态检查，避免对 idle/terminal 会话发起 lease 读取；
        仅 busy 会话才查询 lease 过期。
        """
        if sess.state != _BUSY:
            return False
        if self.controller is None:
            return False
        # 2026-12-11（stall-aware）：写平面卡顿的顺延窗口内，心跳正在重取租约；此间回收会让
        # 在飞回合误死（「根会话被回收成 idle 无终态」事故路径之一）。给有界宽限：
        # 顺延未越 B_def 时不回收（真死由越界后 / 独立证据 / 安全阀收口）。
        if bool(getattr(sess, "lease_fenced", False)):
            deferred_since = float(getattr(sess, "lease_deferred_since_mono", 0.0) or 0.0)
            defer_max = float(getattr(self.config, "lease_defer_max_s",
                                      DEFAULT_LEASE_DEFER_MAX_S) or 0.0)
            # 仅当顺延有上界且未越界时保护；无上界（<=0）交由回收/安全阀收口，防「永远不回收」。
            if defer_max > 0 and deferred_since and (time.monotonic() - deferred_since) < defer_max:
                return False
        try:
            lease = self.controller.lease(sess.session_id)
        except Exception:  # noqa: BLE001 - 判定不了就绝不动（防误回收）
            return False
        return lease is None or int(lease.expires_at_ms) <= now

    def _reclaim_is_busy(self, sess: SessionState) -> bool:
        """锁内状态复核（Phase0 K1 并发/幂等双检；消融测试可覆写以复现旧缺陷）。

        ``_reclaim_eligible`` 的权威判定发生在**锁外网络段**；本 seam 在**锁内**再判一次：
        ① 并发 reclaim 在 A 已 apply、B 迟入锁时被拦截；② 网络窗口内回合已收口
        （state 变化）时不重复 apply。
        """
        return sess.state == _BUSY

    def _reclaim_if_expired(self, sess: SessionState, now: int, *,
                            death_evidence: dict | None = None) -> dict | None:
        """过期 lease 处置（Phase0 K1：网络调用全部移出 ``sess.lock``；K2：policy 门禁）。

        锁时序（承重）：
        1. **放锁**做廉价资格判定 + 权威 lease 读取（``_reclaim_eligible`` 内含 ~10s 网络）；
        1b. **放锁**调 module17 ``provider.decide``：
            - ``lease_expired`` → ``fence``（仅 fencing/unknown，不写终态、不接管）；
            - 仅显式 ``death_evidence(independent=true)`` → ``reclaim``（terminal=true）才继续；
        2. **短临界区**做状态复核 + 单飞占位（``reclaim_inflight``）；
        3. **放锁**由 ``_reclaim_locked`` 做 acquire/append；
        4. **短临界区**复核代际（version 未变）后才 apply。
        """
        if self.controller is None:
            return None
        # Phase 1（锁外，含网络）：不合格直接跳过，绝不持锁发网络。
        if not self._reclaim_eligible(sess, now):
            return None
        # Phase 1b（锁外）：module17 policy 判死门禁（lease_expired=fence；仅独立死亡证据=reclaim）。
        evidence: dict = {"lease_expired": True}
        if isinstance(death_evidence, dict) and death_evidence:
            de = dict(death_evidence)
            # 兼容调用方简写 {independent:true, reason:...} → 模块17 policy 证据键。
            if (de.get("independent") is True
                    and not de.get("independent_death_evidence")
                    and not de.get("death_evidence")
                    and not de.get("independent_death")):
                de["independent_death_evidence"] = True
            if de.get("reason") is not None and de.get("death_reason") is None:
                de["death_reason"] = de["reason"]
            evidence.update(de)
        decision = self._policy_decide_for_session(sess, evidence=evidence, now_ms=now)
        action = str(decision.get("action") or "")
        if action != "reclaim":
            if action == "fence":
                with sess.lock:
                    if sess.state != _BUSY:
                        return None
                    sess.lease_fenced = True
                    if sess.last_status_reason not in (
                            LEASE_DEFER_REASON, LEASE_UNKNOWN_REASON):
                        sess.last_status_reason = LEASE_UNKNOWN_REASON
                self._probe("reclaim.fenced_not_dead", sess,
                            policy_action=action,
                            policy_reason_code=decision.get("reason_code"))
                return {
                    "session_id": sess.session_id,
                    "reclaimed": False,
                    "fenced": True,
                    "policy_action": action,
                    "policy_reason_code": decision.get("reason_code"),
                    "policy_threshold_version": decision.get("threshold_version"),
                }
            # policy 未授权 reclaim（escalate/wait/observe/no_op…）→ 不写终态、不接管。
            return {
                "session_id": sess.session_id,
                "reclaimed": False,
                "skipped": f"policy_{action or 'unknown'}",
                "policy_action": action or "unknown",
                "policy_reason_code": decision.get("reason_code"),
            }
        # Phase 2（锁内，只读 + 占位）：并发 B 在 A 收敛后被状态复核拦截；单飞防双 apply。
        with sess.lock:
            if not self._reclaim_is_busy(sess) or sess.reclaim_inflight:
                return None
            sess.reclaim_inflight = True
        try:
            result = self._reclaim_locked(sess, None, now)
            if isinstance(result, dict) and result.get("reclaimed"):
                result.setdefault("policy_action", "reclaim")
                result.setdefault("policy_threshold_version",
                                  decision.get("threshold_version"))
                ev_out = decision.get("evidence")
                if isinstance(ev_out, dict):
                    result.setdefault("independent_death_evidence",
                                      bool(ev_out.get("independent_death_evidence")))
            return result
        finally:
            with sess.lock:
                sess.reclaim_inflight = False

    def _reclaim_locked(self, sess: SessionState, lease: Any, now: int) -> dict:
        """接管过期 lease → 落 **可续中断终态** → 内存/pool 缓存镜像（Phase0 K1 锁解耦）。

        K2 · policy 门禁：仅当 module17 ``provider.decide`` 给出 ``action=reclaim``
        （terminal=true，仅独立死亡证据）才进入本函数；lease_expired 单证只走 fence
        （不写终态）。本函数落 ``interrupted(resumable=true)``（P3 续跑不丢轮），
        **不再**写 ``session.status(idle, lease_expired)``。
        网络段（``controller.acquire`` / ``port.request_terminal``）**不持 ``sess.lock``**，
        只在两处短临界区持锁：① 快速快照（旧 token / version / worker）；② 代际复核后 apply。
        **不变**：写通道的单连接串行化在端口/客户端内部，不改 append 与 lease renew 的串行语义。
        """
        with sess.lock:
            old_token = int(sess.fencing_token)
            snap_version = int(sess.version)
            worker = sess.worker
        new_token = old_token
        new_lease: Any = None
        # ---- 网络段①（锁外）：fencing 接管 ----
        # F701-a：接管成功之前不得 halt/cancel 在飞回合（失败 reclaim 会令回合静默冻结）。
        if self.controller is not None:
            shard_id = sess.shard_id or (self.pool.place(sess.session_id) if self.pool else None)
            try:
                new_lease = self.controller.acquire(sess.session_id, shard_id)
            except Exception as exc:  # noqa: BLE001 - 显式失败，不改状态、不中止回合（留给下次重试）
                self._probe("reclaim.takeover_failed", sess,
                            err=str(getattr(exc, "code", type(exc).__name__)))
                return {"session_id": sess.session_id, "reclaimed": False,
                        "error": getattr(exc, "code", type(exc).__name__)}
            new_token = int(new_lease.fencing_token)
            # 短临界区（无网络）：接管已成功 → 立刻把新 token 落内存，使 acquire→append 窗口内
            # 并发心跳续租用新 token（否则旧 token 被判 EUREKA_FENCING_STALE）。
            with sess.lock:
                sess.fencing_token = new_token
                sess.lease_expires_at_ms = int(new_lease.expires_at_ms)
                sess.executor_id = new_lease.executor_id
                if new_lease.shard_id != sess.shard_id:
                    if self.pool is not None:
                        self.pool.migrate_session(sess.session_id, new_lease.shard_id)
                    sess.shard_id = new_lease.shard_id
        # ---- 网络段②（锁外）：durable 终态事实（reclaim = interrupted(resumable=true)）----
        # 组级包 v2：租约过期视为**可续中断**，P3 续跑不丢轮；每 run 恰一次（账本兜底）。
        try:
            result = self.port.request_terminal(
                session_id=sess.session_id,
                fencing_token=new_token,
                reason="interrupted",
                resumable=True,
                run_opener_seq=int(getattr(sess, "run_opener_seq", 0) or 0),
            )
        except Exception as exc:  # noqa: BLE001
            code = getattr(exc, "code", None)
            if code != "EUREKA_SESSION_TERMINAL":
                # 终态未落账 → 不改内存态、**不中止回合**（fail-closed，避免「halted 但无账」）；
                # 下一轮扫描重试。
                self._probe("reclaim.terminal_append_failed", sess,
                            err=code or type(exc).__name__)
                return {"session_id": sess.session_id, "reclaimed": False,
                        "error": code or type(exc).__name__}
            # 账本已关闭该 run（并发/他路已终态）→ 不重复写、不改内存（幂等收敛）。
            self._probe("reclaim.already_terminal", sess)
            return {"session_id": sess.session_id, "reclaimed": False,
                    "skipped": "already_terminal"}
        # ---- apply（短临界区，复核代际）----
        with sess.lock:
            if not self._reclaim_is_busy(sess) or int(sess.version) != snap_version:
                # 网络窗口内回合已收口 / 已由他路收敛 → 不重复 apply（幂等）。
                return {"session_id": sess.session_id, "reclaimed": False,
                        "error": "generation_changed"}
            # 接管已成功且终态已 durable：此时才中止在飞回合，并做**事件后的缓存镜像**。
            sess.cancel_event.set()
            sess.halt.set()
            sess.state = _TERMINAL
            sess.version += 1
            sess.seq = int(result.seq)
            sess.terminal_reason = "interrupted"
            sess.terminal_event_id = result.event_id
            sess.terminal_error_code = None
            sess.interrupted_resumable = True
            sess.terminal_pending = False
            sess.updated_at_ms = int(result.appended_at_ms)
            sess.active_message_id = None
            sess.assistant_message_id = None
            sess.pending.clear()
            # W1d 修正：reclaim 与 _finish_turn/_terminate_locked 一致地清附件，
            # 否则下一 turn 的 _merge_pending_attachments 会把陈旧附件并入新 user 消息。
            sess.pending_attachments.clear()
            sess.expected_next_seq = None
        if self.pool is not None:
            # append 后的缓存镜像（pool 不是真相源）。
            self.pool.mark_state(sess.session_id, _TERMINAL)
        if worker is not None and worker.is_alive() and worker is not threading.current_thread():
            worker.join(timeout=0)
        # 模块17 §三 P3：可续中断落账后唤醒续跑（幂等；auto_resume=False 时只入队）。
        self.enqueue_resume(sess.session_id)
        return {"session_id": sess.session_id, "reclaimed": True,
                "reason": "interrupted", "resumable": True,
                "terminal_event_id": result.event_id,
                "previous_token": old_token, "fencing_token": new_token,
                "previous_state": _BUSY, "state": _TERMINAL}

    # ------------------------------------------------ startup orphan reconcile
    def reconcile_startup_orphans(
        self,
        *,
        session_ids: list[str] | None = None,
        max_sessions: int | None = None,
        now_ms: int | None = None,
    ) -> dict:
        """启动孤儿对账（模块17 §六-4 `never-orphan`；有界、幂等、不打断活回合）。

        扫描「曾 running（opened run）却无 ``session.terminal``」的会话，补写
        ``session.terminal(reason=interrupted)``（**可续中断**，既有事件类型/字段，不新增字段），
        并给驻留会话打 ``interrupted_resumable`` 标记。**绝不留 idle+无终态**。

        判定（`_classify_ledger_run`）：
        - ``closed``：最新事件 = ``session.terminal`` → 跳过（已恰一次收口）。
        - ``never_started``：无 ``message.user`` / ``session.status(busy)`` → 跳过（新建未跑）。
        - ``open_without_terminal``：曾 opened 且最新事件非 terminal → **对账对象**。

        安全边界（B1/B3）：
        - **不打断活回合**：租约仍 active/draining 且未过期 → 归活执行者，跳过。
        - 过期 / 缺失租约 → 接管（token+1）后写可续中断；LEASE_HELD 等接管失败 → 记 blocked。
        - 只写 ``interrupted`` 终态（run 显式终态入口），**不**由传输/租约事件造终态。
        - 幂等：对账后最新事件 = terminal → 再次调用归 ``closed`` 跳过；重复 append 由
          ledger 的 run 级「终态恰一次」拒绝（EUREKA_SESSION_TERMINAL → 视为已收口）。
        """
        limit = (DEFAULT_ORPHAN_SCAN_LIMIT if max_sessions is None
                 else max(0, int(max_sessions)))
        now = int(self.port.now_ms() if now_ms is None else now_ms)
        candidates = self._orphan_candidates(session_ids)[:limit]
        summary: dict = {
            "scanned": 0,
            "interrupted": 0,
            "skipped": 0,
            "blocked": 0,
            "requeued": 0,
            "scan_limit": limit,
            "sessions": [],
        }
        for session_id in candidates:
            summary["scanned"] += 1
            outcome = self._reconcile_orphan_one(session_id, now)
            summary["sessions"].append(outcome)
            if outcome.get("interrupted"):
                summary["interrupted"] += 1
            elif outcome.get("blocked"):
                summary["blocked"] += 1
            else:
                summary["skipped"] += 1
        # 模块17 §三 P3：对账写「中断(可续)」后**登记 requeue**（不弃子）。
        # 只登记 resumable=true 的对账命中项；消费由 `drain_resume_queue` / 自动节奏线程执行。
        for outcome in summary["sessions"]:
            if outcome.get("interrupted") and outcome.get("resumable"):
                if self.enqueue_resume(outcome.get("session_id")):
                    summary["requeued"] += 1
        return summary

    def _orphan_candidates(self, session_ids: list[str] | None) -> list[str]:
        """候选会话（去重、有界）：显式传入 > 驻留会话 + 账本遗留 lease（best-effort）。

        遗留 lease 覆盖「硬杀/重启后 aep_lease 仍有行、但运行中内存已空」的孤儿；读租约失败
        不阻断对账（降级为仅内存候选，不伪造）。
        """
        ordered: list[str] = []
        seen: set[str] = set()

        def _add(sid: Any) -> None:
            if isinstance(sid, str) and sid and sid not in seen:
                seen.add(sid)
                ordered.append(sid)

        if session_ids is not None:
            for sid in session_ids:
                _add(sid)
            return ordered
        with self._lock:
            for sid in self._sessions:
                _add(sid)
        try:
            leases = self.port.list_leases()
        except Exception:  # noqa: BLE001 - 租约面不可读 → 降级（不阻断）
            leases = []
        for lease in leases:
            _add(getattr(lease, "session_id", None))
        return ordered

    @staticmethod
    def _classify_ledger_run(events: list[dict]) -> tuple[str, bool]:
        """从 durable 账本判定 run 状态：``(kind, resumable)``。

        kind ∈ {``closed``, ``never_started``, ``open_without_terminal``}。
        resumable = 该 run 是否有持久断点（存在 ``message.user``），依 truth ledger 持久历史定；
        本函数只派生、不写任何事件字段。
        """
        if not events:
            return "never_started", False
        last = events[-1]
        opened = False
        resumable = False
        for row in events:
            etype = row.get("type")
            if etype == "message.user":
                opened = True
                resumable = True
            elif etype == "session.status":
                if (row.get("data") or {}).get("status") == "busy":
                    opened = True
        if last.get("type") == "session.terminal":
            return "closed", resumable
        if opened:
            return "open_without_terminal", resumable
        return "never_started", resumable

    def _session_in_task_wait(self, session_id: str, *,
                              events: list[dict] | None = None,
                              _seen: set[str] | None = None) -> bool:
        """同步 `task` 等待豁免（模块17 · 递归到任意嵌套深度）。

        一个会话在**合法等待其同步 `task` 子叶**时，父自身无新事件属正常（父 `tool.call`
        挂起、子叶在跑），**不得判为僵死/中断**：

        - **驻留**：``liveness_state==SUSPENDED`` 且 ``suspend_kind==SU-01(task)``，且仍有
          非 terminal 子叶（该子叶自身也可能是嵌套 ``SUSPENDED(task)``，递归判定 → 活子叶）。
        - **非驻留**（重启后内存空）：账本最后事件为 ``session.status`` 且 ``tools`` 含
          ``task``（尚无 ``session.terminal``）——合法等待，不写中断。

        递归天然成立：每个（嵌套）subagent 各判自身 ``task`` suspend；父叶 → 子叶 → …
        逐层回溯到"确有活子叶"，任一活子叶即整体豁免。
        """
        seen = _seen if _seen is not None else set()
        if not isinstance(session_id, str) or not session_id or session_id in seen:
            return False
        seen.add(session_id)
        with self._lock:
            sess = self._sessions.get(session_id)
            children = [s for s in self._sessions.values()
                        if str(getattr(s, "parent_id", "") or "") == session_id]
        if sess is not None:
            with sess.lock:
                in_task = (getattr(sess, "liveness_state", "") == LIVENESS_SUSPENDED
                           and str(getattr(sess, "suspend_kind", "")) == SUSPEND_KIND_TASK)
            if not in_task:
                return False
            for child in children:
                with child.lock:
                    child_state = getattr(child, "state", "")
                if child_state != _TERMINAL:
                    return True
                if self._session_in_task_wait(child.session_id, _seen=seen):
                    return True
            return False
        evs = events if events is not None else self._fetch_session_events_full(session_id)
        if not evs:
            return False
        last = evs[-1]
        if last.get("type") == "session.terminal":
            return False
        if last.get("type") == "session.status":
            return "task" in ((last.get("data") or {}).get("tools") or [])
        return False

    def _peek_latest_event(self, session_id: str) -> Any:
        """W6 轻量读面：若端口提供 ``latest_event`` 则廉价取 head；不可用返回哨兵。"""
        fn = getattr(self.port, "latest_event", None)
        if not callable(fn):
            return _LATEST_EVENT_UNAVAILABLE
        try:
            return fn(session_id)
        except TypeError:
            try:
                return fn(session_id=session_id)
            except Exception:  # noqa: BLE001 - 读失败回退全量路径（不伪造结论）
                return _LATEST_EVENT_UNAVAILABLE
        except Exception:  # noqa: BLE001 - 读失败回退全量路径（不伪造结论）
            return _LATEST_EVENT_UNAVAILABLE

    def _reconcile_orphan_one(self, session_id: str, now: int) -> dict:
        """单个会话对账：读账本 → 分类 → 接管过期租约 → 写可续中断（幂等）。

        删除临界区（``purging``）中的会话跳过：不得抢租约/写终态（防与 purge 交错复活）。
        """
        if self._session_purging(session_id):
            return {"session_id": session_id, "interrupted": False,
                    "skipped": "purging"}
        # W6：先做 O(1) 轻量 head 过滤——已关闭 / 无事件会话不得再扫全史。
        head = self._peek_latest_event(session_id)
        if head is not _LATEST_EVENT_UNAVAILABLE:
            if head is None:
                return {"session_id": session_id, "interrupted": False,
                        "skipped": "no_events"}
            if isinstance(head, dict) and head.get("type") == "session.terminal":
                return {"session_id": session_id, "interrupted": False,
                        "skipped": "closed"}
        try:
            events = self._fetch_session_events_full(session_id)
        except Exception as exc:  # noqa: BLE001 - 读失败不伪造，记 blocked
            return {"session_id": session_id, "interrupted": False, "blocked": True,
                    "error": getattr(exc, "code", type(exc).__name__)}
        if not events:
            return {"session_id": session_id, "interrupted": False, "skipped": "no_events"}
        kind, resumable = self._classify_ledger_run(events)
        if kind != "open_without_terminal":
            return {"session_id": session_id, "interrupted": False, "skipped": kind}
        # 模块17：同步 task 等待豁免——父等子（子叶在跑/嵌套）属合法等待，绝不以 interrupted 打断。
        if self._session_in_task_wait(session_id, events=events):
            return {"session_id": session_id, "interrupted": False,
                    "skipped": "task_wait", "resumable": resumable}
        # 删除临界区（purging）跳过：不得在删除中接管租约/写终态。
        if self._session_purging(session_id):
            return {"session_id": session_id, "interrupted": False,
                    "skipped": "purging"}
        # 不打断活回合：租约仍 active/draining 且未过期 → 归活执行者。
        lease = None
        if self.controller is not None:
            try:
                lease = self.controller.lease(session_id)
            except Exception:  # noqa: BLE001 - 判定不了就绝不代写（防误伤活回合）
                lease = None
        if lease is not None and lease.state in ("active", "draining") \
                and int(getattr(lease, "expires_at_ms", 0) or 0) > now:
            return {"session_id": session_id, "interrupted": False,
                    "skipped": "live_lease", "resumable": resumable}
        # 接管过期/缺失租约（token+1，旧 token 立即失效；取不到 → blocked）。
        takeover = None
        if self.controller is not None and self.pool is not None:
            shard_id = (getattr(lease, "shard_id", None)
                        or self._placement_for(session_id))
            try:
                takeover = self._acquire_lease(session_id, shard_id)
            except Exception as exc:  # noqa: BLE001 - 接管失败不改账本、留给下次重试
                return {"session_id": session_id, "interrupted": False, "blocked": True,
                        "error": getattr(exc, "code", type(exc).__name__)}
        token = int(takeover.fencing_token) if takeover is not None else \
            int(getattr(lease, "fencing_token", 1) or 1)
        # L1（2026-12-14）：当前 run 起点 = 本 run 的 message.user opener seq（无则 0）。
        run_start_seq = 0
        for _ev in events:
            if _ev.get("type") == "message.user":
                run_start_seq = int(_ev.get("seq") or 0)
        if self._session_purging(session_id):
            if takeover is not None:
                self._release_lease_quietly(session_id, takeover.shard_id, takeover)
            return {"session_id": session_id, "interrupted": False,
                    "skipped": "purging"}
        try:
            result = self.port.request_terminal(
                session_id=session_id,
                fencing_token=token,
                reason="interrupted",
                # 模块17 §0.4-4：启动孤儿（硬杀/重启）中断均可续（P3 续跑）。
                resumable=True,
                run_opener_seq=run_start_seq,
            )
        except Exception as exc:  # noqa: BLE001
            code = getattr(exc, "code", type(exc).__name__)
            if takeover is not None:
                self._release_lease_quietly(session_id, takeover.shard_id, takeover)
            if code == "EUREKA_SESSION_TERMINAL":
                # 并发已收口（run 级恰一次）→ 视为已终态，不重复写。
                return {"session_id": session_id, "interrupted": False,
                        "skipped": "already_terminal", "resumable": resumable}
            return {"session_id": session_id, "interrupted": False, "blocked": True,
                    "error": code}
        if takeover is not None:
            self._release_lease_quietly(session_id, takeover.shard_id, takeover)
        # 驻留会话同步内存读面（非驻留会话读面由账本重建）。
        sess = None
        with self._lock:
            sess = self._sessions.get(session_id)
        if sess is not None:
            with sess.lock:
                sess.state = _TERMINAL
                sess.version += 1
                sess.seq = int(result.seq)
                sess.terminal_reason = "interrupted"
                sess.terminal_event_id = result.event_id
                sess.interrupted_resumable = bool(resumable)
                sess.terminal_pending = False
                sess.active_message_id = None
                sess.updated_at_ms = int(result.appended_at_ms)
            if self.pool is not None:
                self.pool.mark_state(session_id, _TERMINAL)
        return {"session_id": session_id, "interrupted": True,
                "reason": "interrupted", "resumable": bool(resumable),
                "fencing_token": token, "terminal_event_id": result.event_id}

    # ------------------------------------------- resume interrupted (P3)
    def _resume_session_lock(self, session_id: str) -> threading.Lock:
        """每会话续跑互斥（同会话并发 requeue 只允许一路进入）；有界 LRU（G20）。"""
        max_n = int(getattr(self, "_resume_session_lock_max", 64) or 64)
        with self._resume_state_lock:
            locks = self._resume_session_locks
            lock = locks.get(session_id)
            if lock is not None:
                try:
                    locks[session_id] = locks.pop(session_id)  # touch (LRU)
                except Exception:  # noqa: BLE001
                    pass
                return lock
            lock = threading.Lock()
            locks[session_id] = lock
            if len(locks) > max_n:
                for key in list(locks):
                    if len(locks) <= max_n:
                        break
                    if key == session_id:
                        continue
                    old = locks.get(key)
                    if old is not None and not old.locked():
                        locks.pop(key, None)
            return lock

    @staticmethod
    def _resumable_state_locked(sess: SessionState) -> tuple[bool, str]:
        """只读判定：该会话是否可执行「中断(可续)」续跑（调用方已持 ``sess.lock``）。

        ``purging``（整会话物理硬删临界区）优先拒绝：不得在删除中续跑/写事件/建租约/起 worker。
        """
        if bool(getattr(sess, "purging", False)):
            return False, "purging"
        if sess.state == _BUSY:
            return False, "busy"
        worker = sess.worker
        if worker is not None and worker.is_alive() and worker is not threading.current_thread():
            return False, "worker_alive"
        if not bool(sess.interrupted_resumable):
            return False, "not_resumable"
        if sess.state not in (_TERMINAL, _IDLE):
            return False, f"state:{sess.state}"
        return True, ""

    def enqueue_resume(self, session_id: str | None) -> bool:
        """登记一个可续会话到 requeue 队列（幂等；不重复登记活跃/已排队项）。

        删除临界区（``purging``）中的会话拒绝入队（不续跑已/正在物理删除的会话）。
        """
        if not isinstance(session_id, str) or not session_id:
            return False
        if self._session_purging(session_id):
            return False
        with self._resume_state_lock:
            if session_id in self._resume_queued or session_id in self._resume_active:
                return False
            self._resume_queued.add(session_id)
            self._resume_requeue.append(session_id)
            should_start = bool(self._auto_resume) and not self._closing
        if should_start:
            self._ensure_resume_consumer()
        return True

    def _ensure_resume_consumer(self) -> None:
        """lazy 起续跑节奏线程（单实例；daemon；shutdown 可停）。"""
        with self._resume_state_lock:
            if self._closing or not self._auto_resume:
                return
            thread = self._resume_consumer
            if thread is not None and thread.is_alive():
                return
            thread = threading.Thread(target=self._resume_consumer_loop,
                                      name="resume-consumer", daemon=True)
            self._resume_consumer = thread
        thread.start()

    def _resume_consumer_loop(self) -> None:
        interval_s = max(0.05, _env_int(ENV_RESUME_DRAIN_INTERVAL_MS,
                                        DEFAULT_RESUME_DRAIN_INTERVAL_MS) / 1000.0)
        while not self._resume_stop.wait(interval_s):
            if self._closing:
                return
            try:
                self.drain_resume_queue()
            except Exception:  # noqa: BLE001 - 消费失败不得拖垮节奏线程
                pass

    def resume_interrupted_session(self, session_id: str, *, reason: str = "resume",
                                   text: str | None = None) -> dict:
        """续跑「中断(可续)」会话（模块17 §三 P3 / §九 INV-4 resume-not-redo）。

        不重来铁律的实现口径：
        - **同一会话**续跑（不做新 spawn / 新 session）：`_reopen_run_locked` 开新代 run，
          ``run_start_seq`` = 断点 seq，seq 从断点续（+1 单调，无空洞）；
        - **新代 fencing**：token 轮换使旧代写入 ``EUREKA_FENCING_STALE``（superseded）；
        - **不重投已完成副作用**：只追加一条**续跑指令**（非原始 user 文本重放），提示模型
          基于既有历史/工具结果从断点继续、不重复已完成步骤；
        - 非可续 / 忙碌 / 活 worker → 幂等跳过（不重复入队、不双跑）。
        """
        sess = self._get_for_write(session_id)
        with self._resume_session_lock(session_id):
            with sess.lock:
                ok, why = self._resumable_state_locked(sess)
                if not ok:
                    return {"session_id": session_id, "resumed": False, "skipped": why}
                prev_state = sess.state
                prev_seq = int(sess.seq)
                prev_token = int(sess.fencing_token)
                prev_terminal_reason = sess.terminal_reason
                prev_terminal_event_id = sess.terminal_event_id
                prev_terminal_error_code = sess.terminal_error_code
                prev_resumable = bool(sess.interrupted_resumable)
                prev_status_reason = sess.last_status_reason
                message_id = new_message_id()
                resume_text = text if isinstance(text, str) and text.strip() else TASK_RESUME_PROMPT
                try:
                    self._reopen_run_locked(sess)
                    self._ensure_lease_locked(sess)
                    result = self._admit_locked(sess, message_id, resume_text, None,
                                                "steer", None)
                    self._remember_prompt_locked(
                        sess, message_id,
                        {"fingerprint": payload_fingerprint(resume_text, None, "steer"),
                         "result": dict(result)})
                except Exception as exc:  # noqa: BLE001
                    if int(sess.seq) > prev_seq:
                        # run opener 已落账（durable message.user 存在）：绝不回滚成「未续跑」
                        # ——否则下次续跑会再追加一条 opener（= 重复 message.user）。
                        # 内存态补成 busy 并 best-effort 起 worker，避免 idle+opener 悬挂。
                        sess.state = _BUSY
                        sess.version += 1
                        sess.active_message_id = message_id
                        sess.assistant_message_id = None
                        sess.executor_pid = os.getpid()
                        if self.pool is not None:
                            self.pool.mark_state(session_id, _BUSY)
                        try:
                            self._start_worker(sess, message_id)
                        except Exception:  # noqa: BLE001 - worker 起不来由对账兜底
                            pass
                        self._probe("resume.opener_landed_worker_best_effort", sess,
                                    err=getattr(exc, "code", type(exc).__name__))
                        return {"session_id": session_id, "resumed": True,
                                "reason": reason, "message_id": message_id,
                                "run_start_seq": int(sess.run_start_seq),
                                "seq": int(sess.seq),
                                "fencing_token": int(sess.fencing_token),
                                "previous_fencing_token": prev_token,
                                "previous_seq": prev_seq, "previous_state": prev_state,
                                "note": "opener_landed_worker_best_effort"}
                    # 未产生 durable 事实：把内存读面回滚为「中断(可续)」，交给下次重试。
                    sess.state = prev_state
                    sess.seq = prev_seq
                    sess.terminal_reason = prev_terminal_reason
                    sess.terminal_event_id = prev_terminal_event_id
                    sess.terminal_error_code = prev_terminal_error_code
                    sess.interrupted_resumable = prev_resumable
                    sess.last_status_reason = prev_status_reason
                    sess.updated_at_ms = self.port.now_ms()
                    raise
                return {"session_id": session_id, "resumed": True, "reason": reason,
                        "message_id": message_id,
                        "run_start_seq": int(sess.run_start_seq),
                        "seq": int(result.get("admitted_seq", sess.seq)),
                        "fencing_token": int(sess.fencing_token),
                        "previous_fencing_token": prev_token,
                        "previous_seq": prev_seq, "previous_state": prev_state}

    def drain_resume_queue(self, *, max_items: int | None = None) -> dict:
        """消费 requeue 队列：有界批量续跑（并发上限 + 每会话有限尝试）。"""
        batch = (max(1, _env_int(ENV_RESUME_DRAIN_BATCH, DEFAULT_RESUME_DRAIN_BATCH))
                 if max_items is None else max(0, int(max_items)))
        cap = max(1, _env_int(ENV_RESUME_MAX_CONCURRENT, DEFAULT_RESUME_MAX_CONCURRENT))
        max_attempts = max(1, _env_int(ENV_RESUME_MAX_ATTEMPTS,
                                       DEFAULT_RESUME_MAX_ATTEMPTS))
        started: list[dict] = []
        skipped: list[dict] = []
        for _ in range(batch):
            # 活跃槽位 = 已续跑且仍 busy 的会话（完成即释放槽位）。
            with self._lock:
                live = {sid for sid in self._resume_active
                        if (state := self._sessions.get(sid)) is not None
                        and state.state == _BUSY}
            with self._resume_state_lock:
                self._resume_active = live
                if len(self._resume_active) >= cap:
                    break
                sid: str | None = None
                while self._resume_requeue:
                    cand = self._resume_requeue.pop(0)
                    self._resume_queued.discard(cand)
                    if self._resume_attempts.get(cand, 0) >= max_attempts:
                        skipped.append({"session_id": cand,
                                        "skipped": "attempts_exhausted"})
                        continue
                    sid = cand
                    break
                if sid is None:
                    break
                self._resume_attempts[sid] = self._resume_attempts.get(sid, 0) + 1
                # G20：attempts 字典容量裁剪（只淘汰非 active/非 queued 的最旧项）。
                max_att = int(getattr(self, "_resume_attempts_max", 512) or 512)
                if len(self._resume_attempts) > max_att:
                    for old_sid in list(self._resume_attempts):
                        if len(self._resume_attempts) <= max_att:
                            break
                        if old_sid in self._resume_active or old_sid in self._resume_queued \
                                or old_sid == sid:
                            continue
                        self._resume_attempts.pop(old_sid, None)
                self._resume_active.add(sid)
            try:
                outcome = self.resume_interrupted_session(sid)
            except Exception as exc:  # noqa: BLE001 - 单会话失败隔离，不影响后续
                with self._resume_state_lock:
                    self._resume_active.discard(sid)
                with self._lock:
                    self._counters["resume_failed_total"] += 1
                skipped.append({"session_id": sid, "skipped": "error",
                                "error": getattr(exc, "code", type(exc).__name__)})
                continue
            if outcome.get("resumed"):
                started.append(outcome)
                with self._lock:
                    self._counters["resume_started_total"] += 1
            else:
                with self._resume_state_lock:
                    self._resume_active.discard(sid)
                with self._lock:
                    self._counters["resume_skipped_total"] += 1
                skipped.append(outcome)
                # 忙碌 / 活 worker = 瞬时态（并非不可续）：仍有尝试预算则稍后重试，
                # 不做「一次 skip 即遗弃」。
                if (outcome.get("skipped") in ("busy", "worker_alive")
                        and self._resume_attempts.get(sid, 0) < max_attempts):
                    with self._resume_state_lock:
                        if sid not in self._resume_queued and sid not in self._resume_active:
                            self._resume_queued.add(sid)
                            self._resume_requeue.append(sid)
        with self._resume_state_lock:
            active = len(self._resume_active)
        return {"drained": len(started), "started": started,
                "skipped": skipped, "active": active}

    # ------------------------------------------------------------------ read
    def state(self, session_id: str) -> dict:
        # B9：读面回落账本（淘汰后仍可读，不伪造）。
        sess = self._get_or_rebuild_readonly(session_id)
        # Phase0 K2：读路径只观察、不回收（默认）。
        # 旧行为下每次 GET /session/{id} 都会触发 reclaim 并可在核卡时抢占 sess.lock 发网络；
        # 现改为无副作用读；回收只走显式维护入口 reclaim_expired_leases（读面首屏不再触发）。
        # EUREKA_RECLAIM_ON_READ=1 仅作回退对照（恢复读触发回收，不恢复持锁网络）。
        if self._reclaim_on_read:
            self._reclaim_if_expired(sess, self.port.now_ms())
        with sess.lock:
            return sess.frame()

    def active_session_ids(self) -> tuple[set[str], bool]:
        """本分片内存执行态中 busy 的会话 id 集合 + 完整性信号（K1，O(busy)，分片权威）。

        返回 `(busy_ids, True)`：分片内存是**本分片**的完整真相，扫描天然完整。
        `GET /session/status`（经 router）快速路径的来源之一：`sess.state` 在 prompt
        开始时同步置 busy，直接反映 active_message / in-flight bash，规避列表/读模型行滞后。
        只读内存，不加锁做 IO，不触发 reclaim。
        """
        with self._lock:
            busy = {sid for sid, sess in self._sessions.items() if sess.state == _BUSY}
        return busy, True

    def _session_list_row(self, sess: SessionState) -> dict:
        """列表行（有效 workspace_root 以本服务配置默认根兜底）。"""
        row = sess.list_row()
        row["workspace_root"] = _effective_workspace_root(
            getattr(sess, "metadata", None), getattr(sess, "repo_root", ""),
            getattr(sess, "workspace_root_default", "")
            or _default_workspace_root(getattr(self, "config", None)))
        return row

    def list_sessions(self, cursor: str | None, limit: int, state_filter: str | None,
                      workspace_root: str | None = None) -> dict:
        """只读列表页（默认只观察：不 reclaim、不写终态、不入队）。

        K2：读路径只观察（spec J4 / K2 brief⑶）——默认**不**触发 reclaim 扫描；仅当显式
        ``EUREKA_RECLAIM_ON_READ=1``（``self._reclaim_on_read=True``，回退对照）时首屏才
        触发一次有界扫描。显式维护入口 = 直接调用 :meth:`reclaim_expired_leases`；
        纯只读路径 = :meth:`list_sessions_no_reclaim`。

        ``workspace_root``（add-only 可选）：提供时只返回有效工程仓归一化后相等的会话；
        空串归一化后匹配不到任何行（返回空列表，不 400）。无该参数行为逐字不变。
        """
        if cursor is None and self._reclaim_on_read:
            # 显式回退开关（EUREKA_RECLAIM_ON_READ=1）：恢复「首屏触发回收扫描」旧语义。
            self.reclaim_expired_leases(max_sessions=DEFAULT_LEASE_RECLAIM_SCAN_LIMIT)
        return self._list_sessions_page(cursor, limit, state_filter,
                                        workspace_root=workspace_root)

    def list_sessions_no_reclaim(
        self, cursor: str | None, limit: int, state_filter: str | None,
        workspace_root: str | None = None,
    ) -> dict:
        """只读列表专用路径（``GET /session?...&reclaim=0``）：永不触发 reclaim sweep。

        Leaf K（2026-12-15）：``/session/status`` 的 busy 扫描只需读内存列表，不应顺带
        触发逐 busy 会话 lease 读取（网关 HTTP）；K2 起 ``list_sessions`` 默认亦只观察，
        本入口用于显式声明「即使打开回退开关也绝不触发扫描」；其余校验 / 过滤 / 排序 /
        分页语义与 :meth:`list_sessions` 完全一致。
        """
        return self._list_sessions_page(cursor, limit, state_filter,
                                        workspace_root=workspace_root)

    def _list_sessions_page(
        self, cursor: str | None, limit: int, state_filter: str | None,
        workspace_root: str | None = None,
    ) -> dict:
        if limit < 1 or limit > 200:
            raise ExecutionError("EUREKA_BAD_REQUEST", "limit 必须在 1..200", details={"field": "limit"})
        if state_filter is not None and state_filter not in (_IDLE, _BUSY, _TERMINAL):
            raise ExecutionError("EUREKA_BAD_REQUEST", "state 过滤值非法", details={"field": "state"})
        with self._lock:
            rows = [self._session_list_row(sess) for sess in self._sessions.values()]
        if workspace_root is not None:
            target = _normalize_workspace_key(workspace_root)
            if not target:
                rows = []
            else:
                rows = [row for row in rows
                        if _normalize_workspace_key(row.get("workspace_root")) == target]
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

    def list_sessions_start(self, cursor: str | None, limit: int, state_filter: str | None,
                            start_ms: int, workspace_root: str | None = None) -> dict:
        """R-3-wiring（分片执行面）：``GET /session?start=`` 增量列表。

        ``start`` = ``updated_at_ms`` **含**下界（与 EAS ``time_updated`` 增量参数同义），
        仅当显式带 ``start`` 时使用；不带 ``start`` 仍走 :meth:`list_sessions`（逐字不变）。
        排序契约（``created_at_ms DESC, session_id ASC``）与 ``limit ≤ 200`` 不变；
        ``start`` 不产生无界查询（先收窄再按同一稳定序取前 ``limit``）。
        K2：读面默认只观察——首屏**不**触发 reclaim 扫描；仅显式 ``EUREKA_RECLAIM_ON_READ=1``
        （``self._reclaim_on_read=True`` 回退对照）才扫描；显式维护走 reclaim_expired_leases。
        """
        if limit < 1 or limit > 200:
            raise ExecutionError("EUREKA_BAD_REQUEST", "limit 必须在 1..200", details={"field": "limit"})
        if state_filter is not None and state_filter not in (_IDLE, _BUSY, _TERMINAL):
            raise ExecutionError("EUREKA_BAD_REQUEST", "state 过滤值非法", details={"field": "state"})
        if isinstance(start_ms, bool) or not isinstance(start_ms, int) or start_ms < 0:
            raise ExecutionError("EUREKA_BAD_REQUEST", "start 必须为非负整数（epoch-ms）",
                                 details={"field": "start"})
        if cursor is None and self._reclaim_on_read:
            self.reclaim_expired_leases(max_sessions=DEFAULT_LEASE_RECLAIM_SCAN_LIMIT)
        with self._lock:
            rows = [self._session_list_row(sess) for sess in self._sessions.values()]
        if workspace_root is not None:
            target = _normalize_workspace_key(workspace_root)
            if not target:
                rows = []
            else:
                rows = [row for row in rows
                        if _normalize_workspace_key(row.get("workspace_root")) == target]
        if state_filter is not None:
            rows = [row for row in rows if row["state"] == state_filter]
        rows = [row for row in rows if int(row["updated_at_ms"]) >= int(start_ms)]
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
        # B9：读面回落账本（淘汰后仍可读）。
        sess = self._get_or_rebuild_readonly(session_id)
        with sess.lock:
            terminal = sess.state == _TERMINAL
            terminal_reason = sess.terminal_reason
            evicted = int(getattr(sess, "messages_evicted_upto_seq", -1))
            # 请求区间落入热窗口「已淘汰区」⇒ 按需从 durable 账本分页回读（O(limit)）；
            # 否则近页走内存热窗口（零额外成本）。
            need_durable = evicted >= 0 and int(after_seq) < evicted
            if not need_durable:
                nodes = [node for node in sess.messages if int(node.seq) > int(after_seq)]
        if need_durable:
            page, has_more = self._messages_page_from_durable(session_id, after_seq, limit)
        else:
            nodes.sort(key=lambda node: int(node.seq))
            page = nodes[:limit]
            has_more = len(nodes) > limit
        next_cursor = str(int(page[-1].seq)) if has_more and page else None
        messages = [node.to_dict() for node in page]
        if terminal:
            # C2 读时防御性归一：兼容「修复前已投影」的旧会话——即便节点历史里残留
            # 未收口的流式片，也在 history 装配面收回（只动仍 streaming 的 text/reasoning）。
            aborted = terminal_reason != "completed"
            messages = [self._close_streaming_history_node(node, aborted) for node in messages]
        return {
            "session_id": session_id,
            "messages": messages,
            "next_cursor": next_cursor,
        }

    @staticmethod
    def _close_streaming_history_node(node: dict, aborted: bool) -> dict:
        """把 history 节点里仍 ``streaming`` 的 text/reasoning part 收口（读时归一，幂等）。

        只改仍 ``data.streaming is True`` 的 text/reasoning part：``streaming=False``、
        ``aborted``、``closed_by_terminal=True``，保留已累积 ``text``；非流式 / 已完成
        part 原样返回（不伪造、不改动）。
        """
        parts = node.get("parts")
        if not isinstance(parts, list):
            return node
        changed = False
        new_parts: list = []
        for part in parts:
            if isinstance(part, dict) and part.get("type") in ("text", "reasoning"):
                data = part.get("data")
                if isinstance(data, dict) and data.get("streaming") is True:
                    new_data = dict(data)
                    new_data["streaming"] = False
                    new_data["aborted"] = bool(aborted)
                    new_data["closed_by_terminal"] = True
                    new_part = dict(part)
                    new_part["data"] = new_data
                    new_parts.append(new_part)
                    changed = True
                    continue
            new_parts.append(part)
        if not changed:
            return node
        out = dict(node)
        out["parts"] = new_parts
        return out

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
        with self._lock:
            sessions_resident = len(self._sessions)
            history_fetch_events_total = int(
                self._counters.get("history_fetch_events_total", 0))
            history_fetch_over_budget_total = int(
                self._counters.get("history_fetch_over_budget_total", 0))
        with self._resume_state_lock:
            resume_queue_len = len(self._resume_queued)
            resume_active_len = len(self._resume_active)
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
                # B9 / G10：有界淘汰观测（add-only，exec 侧本地计数）。
                "sessions_resident": int(sessions_resident),
                "sessions_max": int(getattr(self.config, "max_sessions", DEFAULT_MAX_SESSIONS) or 0),
                "sessions_evicted_total": int(self._counters["sessions_evicted_total"]),
                "sessions_evict_rejected_total": int(self._counters["sessions_evict_rejected_total"]),
                "sessions_rebuilt_total": int(self._counters["sessions_rebuilt_total"]),
                # 第四轮（B3）：租约续租容错观测（add-only；仅 exec 侧，不动 public schema）。
                "lease_renew_failures_total": int(self._counters["lease_renew_failures_total"]),
                "lease_heartbeat_lock_timeouts_total": int(
                    self._counters["lease_heartbeat_lock_timeouts_total"]),
                "lease_lost_total": int(self._counters["lease_lost_total"]),
                # 2026-12-11（stall-aware，add-only）：有界顺延 / 到顶升级观测。
                "lease_deferred_total": int(self._counters["lease_deferred_total"]),
                "lease_deferred_exhausted_total": int(
                    self._counters["lease_deferred_exhausted_total"]),
                # W6/W7（2026-12-15，add-only）：读预算 / 续跑队列观测。
                "history_fetch_events_total": history_fetch_events_total,
                "history_fetch_over_budget_total": history_fetch_over_budget_total,
                "resume_queue_len": int(resume_queue_len),
                "resume_active_len": int(resume_active_len),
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

        auto_resume_interrupted = body.get("auto_resume_interrupted") is True
        with self._lock:
            existing = self._sessions.get(session_id)
            if existing is not None:
                return 200, existing.creation_frame()

        events = self._fetch_session_events_full(session_id)
        created = next((row for row in events if row.get("type") == "session.created"), None)
        if created is None:
            # F701-a Fork-C=A：durable 账本无该会话 → 绝不复活为幻影空会话（不伪造历史）。
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND",
                                 "adopt: 账本中不存在该会话（拒绝凭空创建）", session_id)
        shard_id = self._preferred_shard_for(session_id)
        lease = self._acquire_lease(session_id, shard_id) if shard_id else None
        last = events[-1] if events else None
        created_data = created.get("data") or {}
        # f45 P6：agent/model 以 durable 出生事实为准（不信任 adopt body）。
        info = created_data.get("info") if isinstance(created_data.get("info"), dict) else {}
        info_model = info.get("model") if isinstance(info.get("model"), dict) else {}
        body_model = body.get("model") if isinstance(body.get("model"), dict) else {}
        agent = str(created_data.get("agent") or body.get("agent") or "eureka")
        model = {
            "provider": str(info_model.get("providerID")
                            or created_data.get("model_provider")
                            or body_model.get("provider") or "unknown"),
            "model_id": str(info_model.get("id")
                            or created_data.get("model_id")
                            or body_model.get("model_id") or "unknown"),
        }
        # R15 W1-E7：run 级终态——最后一条 terminal 结束的只是它所属的 run；
        # 仅当**最新事件**是 terminal 时 session 才处于关闭态。
        terminal_rows = [row for row in events if row.get("type") == "session.terminal"]
        terminal = terminal_rows[-1] if terminal_rows else None
        closed = bool(terminal is not None and last is not None
                      and last.get("type") == "session.terminal")
        version = sum(1 for row in events if row.get("type") == "message.user") + len(terminal_rows)
        run_start_seq = 0
        if terminal_rows:
            last_i = max(index for index, row in enumerate(events)
                         if row.get("type") == "session.terminal")
            if last_i == len(events) - 1:
                prev_indices = [index for index, row in enumerate(events[:last_i])
                                if row.get("type") == "session.terminal"]
                run_start_seq = (int(events[prev_indices[-1]]["seq"]) if prev_indices else 0)
            else:
                run_start_seq = int(events[last_i]["seq"])
        # Phase0 K3：adopt 投影最近一条 session.status 的 reason（lease 回收事实重放可还原）。
        status_rows = [row for row in events if row.get("type") == "session.status"]
        last_status_reason = None
        if status_rows:
            raw_reason = (status_rows[-1].get("data") or {}).get("reason")
            last_status_reason = raw_reason if isinstance(raw_reason, str) and raw_reason else None
        now = self.port.now_ms()
        sess = SessionState(
            session_id=session_id,
            agent=str(agent),
            model=model if isinstance(model, dict) else {"provider": "unknown", "model_id": "unknown"},
            metadata={},
            created_at_ms=int(events[0]["appended_at_ms"]) if events else now,
            state="terminal" if closed else "idle",
            version=int(version),
            seq=int(last["seq"]) if last is not None else -1,
            fencing_token=lease.fencing_token if lease else 1,
            lease_expires_at_ms=lease.expires_at_ms if lease else 0,
            executor_id=lease.executor_id if lease else "",
            shard_id=shard_id or "",
            executor_shard_id=(shard_id or None) if lease else None,
            executor_pid=os.getpid() if lease else None,
            terminal_reason=(terminal["data"].get("reason") if closed else None),
            terminal_event_id=(terminal["event_id"] if closed else None),
            last_status_reason=last_status_reason,
            # 模块17 #3.3：adopt 重放还原「中断(可续)」（lease 回收非终态；已收口 interrupted
            # 以显式 resumable 为准，旧账本回落持久 user 历史）。
            interrupted_resumable=_derive_interrupted_resumable(
                closed, terminal, events, last_status_reason),
            run_start_seq=run_start_seq,
            updated_at_ms=int(last["appended_at_ms"]) if last is not None else now,
            # P11（add-only）：从账本出生事实还原委派锚（重放可还原，不依赖内存）。
            title=str(created_data.get("title") or ""),
            parent_id=str(created_data.get("parentID") or ""),
            repo_root=_created_repo_root(created_data),
            workspace_root_default=_default_workspace_root(self.config),
        )
        sess.messages = _project_history_nodes(events)
        sess.compaction = _project_compaction(events)
        sess.last_prompt_tokens = _latest_prompt_tokens_from_events(events)
        _apply_compaction_operation_overlay(sess, events)
        sess.metadata.update(_fork_lineage_metadata(created_data))
        # L-MSG：adopt 驻留前即收敛到热窗口（否则接手即全量常驻，违背有界目标）。
        # 会话尚未发布到 `_sessions`，无并发持有，可直接收敛（无需 sess.lock）。
        self._enforce_message_window_locked(sess)
        # f45 P6：绑定以 durable 事件为准（不信任 adopt body 的 agent/model）。
        _apply_binding_overlay(sess, _project_binding_events(events))
        sess.last_access_mono = time.monotonic()
        with self._lock:
            self._sessions[session_id] = sess
            self._enforce_session_bound_locked(keep=session_id)
        if closed and lease is not None:
            # B3/G09：adopt 的是「账本最新=terminal」的已关闭会话 → 立即释放在 adopt 时
            # 取得的 lease，保证「terminal ⇒ lease released」（死分片恢复/迁移重放不泄漏
            # active lease）；后续 prompt 走 run 复活（renew 失败→acquire 新 token）。
            self._release_lease_quietly(session_id, lease.shard_id, lease)
            sess.executor_shard_id = None
            sess.executor_pid = None
        if self.pool is not None and shard_id:
            self.pool.bind_session(session_id, shard_id, sess.state)
        # W5（2026-12-15）：显式开关下 adopt 到「中断(可续)」已关闭会话 → 自动入有界续跑队列。
        # 缺省 / 非 interrupted / 非 resumable / 非 closed → 不入队（避免误触发陈旧 busy）。
        if (auto_resume_interrupted and closed and terminal is not None
                and (terminal.get("data") or {}).get("reason") == "interrupted"
                and bool(sess.interrupted_resumable)):
            self.enqueue_resume(session_id)
        return 200, sess.creation_frame()

    # ---------------------------------------------------------------- control
    def note_handoff(self, session_id: str, lease, next_expected_seq: int) -> None:
        sess = self._get(session_id)
        with sess.lock:
            if bool(getattr(sess, "purging", False)):
                raise ExecutionError("EUREKA_SESSION_CONFLICT", "会话正在删除（purging）",
                                     session_id, {"reason": "purging"})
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
            if bool(getattr(sess, "purging", False)):
                raise ExecutionError("EUREKA_SESSION_CONFLICT", "会话正在删除（purging）",
                                     session_id, {"reason": "purging"})
            sess.fencing_token = int(lease.fencing_token)
            sess.executor_id = lease.executor_id
            sess.shard_id = lease.shard_id
            sess.executor_shard_id = lease.shard_id
            sess.expected_next_seq = None

    def shutdown(self) -> None:
        self._closing = True
        # 模块17 §三 P3：先停续跑节奏线程（避免 shutdown 期间新起续跑 worker）。
        self._resume_stop.set()
        consumer = self._resume_consumer
        if consumer is not None and consumer.is_alive() and consumer is not threading.current_thread():
            consumer.join(timeout=2.0)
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

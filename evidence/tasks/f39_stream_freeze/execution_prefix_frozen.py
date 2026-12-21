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
from ids import (INTERRUPT_RE, MESSAGE_RE, SESSION_RE, new_interrupt_id,
                 new_message_id, new_part_id, new_session_id)
from model_runner import (ModelBlockedError, ModelCallError, ModelCancelled,
                          ProviderContractError)
from prompt_assembly import (_workspace_root, build_system_text,
                             is_local_chat_agent)
from tool_intent import has_tool_intent, should_provide_tools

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


def _turn_system_and_tools(sess, config, user_text, *, system_builder=None):
    """单轮 system / tools 注入决策（纯逻辑，便于单测）。

    ``local-chat`` 纯对话旁路：**不装配 system**（不调用 ``build_system_text``）且
    **强制 tools=None**（不下发任何工具 schema）；其余 agent 行为逐字不变。
    """
    if is_local_chat_agent(getattr(sess, "agent", "") or ""):
        return None, None
    builder = system_builder or build_system_text
    system_text = builder(sess, config)
    tools = TOOL_SPECS if should_provide_tools(user_text) else None
    return system_text, tools


def _emit_kernel_recv_timing(session_id: str, recv_epoch_ms: float,
                             own_ms: float, status: int) -> None:
    """F702 面-E F2（additive-only）：kernel-recv 逐跳观测（abort 真落点）。

    与 `session/router.py:interrupt` 的既有打点**完全同格式**，供 child-stop 八段采集。
    shard 为独立 OS 子进程（`aep/pool.py`），其 stderr 被排空丢弃 ⇒ 额外在测试隔离实例
    （truth_db 命中 `test_reports/instances/dev-`）追加到同目录 `kernel_recv_timing.log`；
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
            if "/test_reports/instances/dev-" in norm:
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
DEFAULT_DELTA_START_MS = 180
DEFAULT_DELTA_START_CHARS = 48
DEFAULT_DELTA_FLUSH_MS = 120
# 0 = 停用字符触发（改由字节预算主导；显式 env/delta_cfg 仍可启用）。
DEFAULT_DELTA_FLUSH_CHARS = 0
# R-9：字节预算自适应——累计 >= flush_bytes（UTF-8 字节）或 >= flush_ms 才 flush。
DEFAULT_DELTA_FLUSH_BYTES = 256
# R-9：单 turn delta 行数预算——达到后停止流中 flush，剩余缓冲 finalize 一次落账。
DEFAULT_DELTA_MAX_ROWS = 8

# 模型调用「零输出瞬态失败」有界重试（2026-12-07）。
# 背景：真实事故中第二次模型调用零响应头/零 chunk 超时（model_timeout / http_status=null），
# 单连接瞬态失败直接让整 turn failed。仅当**本次尝试零输出**才重试——已落账 part 之后
# 重试会重复渲染（reasoning/text 双写）。
ENV_MODEL_RETRY_ATTEMPTS = "EUREKA_MODEL_RETRY_ATTEMPTS"
ENV_MODEL_RETRY_BACKOFF_MS = "EUREKA_MODEL_RETRY_BACKOFF_MS"
ENV_MODEL_RETRY_BUDGET_MS = "EUREKA_MODEL_RETRY_BUDGET_MS"
DEFAULT_MODEL_RETRY_ATTEMPTS = 3  # 即最多 2 次重试
DEFAULT_MODEL_RETRY_BACKOFF_MS = (300, 1000)
# 单次模型调用的重试总预算（从第一次尝试开始计时）：防「多次长超时」叠加出
# 超出 app 侧 90s 终态看门狗窗口的静默（详见变更档「与 app 90s 终态看门狗的关系」）。
# 0 = 关闭预算（仅消融/测试用）；默认 60s = F701_MODEL_TIMEOUT_S 默认值。
DEFAULT_MODEL_RETRY_BUDGET_MS = 60000
# 可重试错误闭集：瞬态传输 / 网关 5xx。4xx、取消、阻断、坏响应与未知异常不重试。
MODEL_RETRYABLE_CODES = frozenset({
    "model_timeout",
    "model_network_error",
    "model_stream_interrupted",
    "model_stream_incomplete",
    "model_http_502",
    "model_http_503",
    "model_http_504",
})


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


def _env_int(name: str, default: int) -> int:
    try:
        return int(str(os.environ.get(name, "")).strip())
    except (TypeError, ValueError):
        return int(default)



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
    # - lease_lost_reason：终态续租失败（EUREKA_FENCING_STALE）时置为错误码，null = 未丢租约。
    # - lease_heartbeat_lock_timeouts：心跳抢 sess.lock 超时次数（锁饿死可观测）。
    # - lease_renew_last_error：最近一次续租失败的错误码（成功后清空）。
    lease_lost_reason: str | None = None
    lease_heartbeat_lock_timeouts: int = 0
    lease_renew_last_error: str | None = None
    executor_id: str = ""
    shard_id: str = ""
    executor_shard_id: str | None = None
    executor_pid: int | None = None
    active_message_id: str | None = None
    terminal_reason: str | None = None
    terminal_event_id: str | None = None
    # 2026-12-04（add-only）：本 run 终态的 error_code（failed 时非空），供 app 错误映射。
    terminal_error_code: str | None = None
    updated_at_ms: int = 0
    expected_next_seq: int | None = None
    assistant_message_id: str | None = None
    last_error: str | None = None
    # P11（add-only）：委派子会话的展示 / 归属锚（title 带 `(@<agent> subagent)` 签名）。
    title: str = ""
    parent_id: str = ""
    # W6-A（add-only）：会话级工作目录（空 = 回退应用根 / 进程根，旧行为不变）。
    repo_root: str = ""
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
    # R15 W1-E7（run 级复活）：当前 run 的起点 seq（run 1 = 0；run k = 上一 terminal 的 seq）。
    # run_id = f"rs{run_start_seq}"，与 R15 Q-3 / 桥 BP-4 口径一致（新 run 事件 seq > 起点）。
    run_start_seq: int = 0
    lock: threading.RLock = field(default_factory=threading.RLock, repr=False)
    halt: threading.Event = field(default_factory=threading.Event, repr=False)
    # in-flight 模型流的取消信号（interrupt / shutdown 置位）；与 halt 分离：
    # halt 是「执行面停止推进」的闸门，cancel_event 直接打断阻塞中的 provider 读。
    cancel_event: threading.Event = field(default_factory=threading.Event, repr=False)
    worker: threading.Thread | None = field(default=None, repr=False)
    pending: list[dict] = field(default_factory=list, repr=False)
    # W1d（attach_file）：本 turn 内经 attach_file 上传、待并入**最后一条 user 消息**
    # 的附件（冻结形状同 MessageNode.attachments）。由 sess.lock 保护；turn 终态清理。
    pending_attachments: list[dict] = field(default_factory=list, repr=False)
    prompts: dict[str, dict] = field(default_factory=dict, repr=False)
    messages: list[MessageNode] = field(default_factory=list, repr=False)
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
    # B9 / G10：LRU 时间戳（monotonic）。创建 / 终态 / 读访问时刷新；淘汰时取最久未访问者。
    last_access_mono: float = 0.0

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
            # 2026-12-04（add-only）：终态 error_code（无 = None），供 app 超时前错误映射。
            "terminal_error_code": self.terminal_error_code,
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
        return {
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
            # FIX（2026-11-18）：列表读面 metadata（reconcile 源可读父 Cherry 锚）。
            "metadata": _public_metadata(self.metadata) or None,
            # R15 W1-E7（add-only）：run 身份（router 发现/重启重建时保持正确）。
            "run_start_seq": int(self.run_start_seq),
        }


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
    """
    nodes: list[MessageNode] = []
    by_message: dict[str, MessageNode] = {}
    parts_by_key: dict[tuple[str, str], dict] = {}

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
            mid = str(data.get("message_id") or f"msg_user_{seq}")
            raw_atts = data.get("attachments")
            node = MessageNode(
                message_id=mid, role="user", seq=seq, created_at_ms=created,
                parts=[{"part_id": f"prt_{seq:08d}", "type": "text",
                        "data": {"text": data.get("text")}}],
                attachments=[dict(a) for a in raw_atts if isinstance(a, dict)]
                if isinstance(raw_atts, list) else [],
            )
            nodes.append(node)
            by_message[mid] = node
        elif etype == "message.assistant":
            mid = str(data.get("message_id") or f"msg_assist_{seq}")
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
    return nodes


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


class ExecutionService:
    def __init__(self, *, port: EventPort, pool: Any, controller: Any, config: Any,
                 runner: Any = None, delta_sink: bool | None = None,
                 delta_cfg: dict | None = None, agent_registry: Any = None,
                 provider_pool: Any = None) -> None:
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
        base_cfg = {
            "start_ms": _env_int(ENV_DELTA_START_MS, DEFAULT_DELTA_START_MS),
            "start_chars": _env_int(ENV_DELTA_START_CHARS, DEFAULT_DELTA_START_CHARS),
            "flush_ms": _env_int(ENV_DELTA_FLUSH_MS, DEFAULT_DELTA_FLUSH_MS),
            "flush_chars": _env_int(ENV_DELTA_FLUSH_CHARS, DEFAULT_DELTA_FLUSH_CHARS),
            "flush_bytes": _env_int(ENV_DELTA_FLUSH_BYTES, DEFAULT_DELTA_FLUSH_BYTES),
            "max_delta_rows": _env_int(ENV_DELTA_MAX_ROWS, DEFAULT_DELTA_MAX_ROWS),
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
        }
        self._closing = False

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

    def _fetch_session_events_full(self, session_id: str) -> list[dict]:
        """分页拉取单会话全量 durable 事件（绕过 gateway 单请求 5000 上限）。

        以 ``after_seq`` 游标逐页推进；带代码级页数护栏（``_HISTORY_FETCH_MAX_PAGES``），
        异常/无进展即停（返回已取部分，不抛）。修既有 ``limit=5000`` 对超长会话的静默截断。
        """
        rows: list[dict] = []
        after = -1
        for _ in range(_HISTORY_FETCH_MAX_PAGES):
            try:
                page = self.port.fetch_events(
                    session_id=session_id, after_seq=after, limit=_HISTORY_FETCH_PAGE_LIMIT)
            except Exception:  # noqa: BLE001 - 读失败返回已取部分（不伪装全量）
                break
            if not page:
                break
            rows.extend(page)
            try:
                last_seq = max(int(row.get("seq", -1)) for row in page)
            except Exception:  # noqa: BLE001
                break
            if last_seq <= after:  # 无进展 → 停（防死循环）
                break
            after = last_seq
            if len(page) < _HISTORY_FETCH_PAGE_LIMIT:
                break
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
            updated_at_ms=int(last.get("appended_at_ms") or 0),
            title=str(created_data.get("title") or ""),
            parent_id=str(created_data.get("parentID") or ""),
            repo_root=_created_repo_root(created_data),
        )
        sess.messages = _project_history_nodes(events)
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
        """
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
            if sess.state == _TERMINAL:
                # R15 W1-E7 / U-1：同 session 新 prompt = 新 run（旧 run terminal 不变）。
                self._reopen_run_locked(sess)
            # 绑定变更落 durable（add-only）并在本轮即生效（锁覆盖在 _effective_model）。
            if agent_change:
                self._apply_agent_profile(sess, requested_agent)
                self._durable_append_locked(
                    sess, EVENT_AGENT_BOUND,
                    self._binding_event_data(sess, source="prompt"))
            if model_change or variant_change:
                if model_change:
                    sess.model = dict(requested_model)
                if has_variant:
                    sess.variant = requested_variant
                self._durable_append_locked(
                    sess, EVENT_MODEL_SELECTED,
                    self._model_event_data(sess, source="prompt"))
            self._ensure_lease_locked(sess)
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
            if agent_change:
                self._apply_agent_profile(sess, agent)
                self._durable_append_locked(
                    sess, EVENT_AGENT_BOUND,
                    self._binding_event_data(sess, source=source))
            if model_change or variant_change:
                if model_change:
                    sess.model = dict(requested_model)
                if has_variant:
                    sess.variant = requested_variant
                self._durable_append_locked(
                    sess, EVENT_MODEL_SELECTED,
                    self._model_event_data(sess, source=source))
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
        sess.state = _IDLE
        sess.halt = threading.Event()
        sess.cancel_event = threading.Event()
        sess.terminal_reason = None
        sess.terminal_event_id = None
        sess.terminal_error_code = None
        sess.active_message_id = None
        sess.assistant_message_id = None
        sess.pending.clear()
        sess.expected_next_seq = None
        sess.last_error = None
        sess.turn_started_mono = 0.0
        sess.last_progress_mono = 0.0
        sess.safety_valve = None
        sess.safety_error_code = None
        sess.safety_detail = None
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
        """
        if self.controller is None:
            return
        if sess.state == _TERMINAL:
            return
        now = self.port.now_ms()
        if sess.lease_expires_at_ms and now + margin_ms < sess.lease_expires_at_ms:
            return
        lease = self.controller.renew(sess.session_id, sess.fencing_token)
        sess.fencing_token = lease.fencing_token
        sess.lease_expires_at_ms = lease.expires_at_ms
        sess.executor_id = lease.executor_id

    def _admit_locked(self, sess: SessionState, message_id: str, text: str | None,
                      parts: list | None, delivery: str,
                      attachments: list[dict] | None = None) -> dict:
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

    def _append_status_locked(self, sess: SessionState, status: str) -> None:
        """追加 ``session.status`` 生命周期事实（P11；调用方已持 ``sess.lock``）。

        只在真实状态跃迁点调用；写失败一世上抛（fail-closed，不静默丢帧）。
        """
        result = self.port.append(Envelope(
            aggregate_id=sess.session_id,
            type="session.status",
            data={"sessionID": sess.session_id, "status": status},
            fencing_token=sess.fencing_token,
            expected_seq=sess.expected_next_seq,
        ))
        sess.expected_next_seq = None
        self._apply_append(sess, result)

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
                sess.safety_valve = None
                sess.safety_error_code = None
                sess.safety_detail = None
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
                                 ttft_ms=getattr(exc, "ttft_ms", None))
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
        """同一个到期窗口内的有界退避续租。

        返回 ``"renewed" | "outside" | "lost" | "aborted"``：
        - 每次尝试**单独** ``sess.lock.acquire(timeout=interval_s)``；锁超时计为
          ``outside``（不消耗 renew 尝试、不停跳）。
        - ``EUREKA_FENCING_STALE`` = 终态 → fail-closed（不 re-acquire）。
        - 其它失败 = 瞬时：未达 ``LEASE_RENEW_MAX_ATTEMPTS`` 则在**释放锁后**退避重试；
          耗尽 → ``retry_exhausted`` 可见化（有界等到严格过期）。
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
                    attempt += 1
                    sess.lease_renew_failures = int(
                        getattr(sess, "lease_renew_failures", 0) or 0) + 1
                    sess.lease_renew_last_error = code
                    now_ms, expires_ms, remaining_ms = self._lease_clock_view(sess)
                    self._probe("lease.renew_failed", sess, err=code, attempt=attempt,
                                interval_s=interval_s, now_ms=now_ms,
                                expires_at_ms=expires_ms, remaining_ms=remaining_ms)
                    self._counters["lease_renew_failures_total"] += 1
                    if code == "EUREKA_FENCING_STALE":
                        sess.lease_lost_reason = code
                        self._probe("lease.lost", sess, err=code, attempt=attempt,
                                    interval_s=interval_s, now_ms=now_ms,
                                    expires_at_ms=expires_ms, remaining_ms=remaining_ms)
                        self._counters["lease_lost_total"] += 1
                        sess.cancel_event.set()
                        sess.halt.set()
                        sess.last_error = f"lease_lost:{code}"
                        return "lost"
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
                return self._renew_exhausted(
                    sess, attempt=attempt, interval_s=interval_s, stop=stop,
                    sleep_fn=sleep_fn)
            backoff = LEASE_RENEW_BACKOFF_S[min(attempt - 1,
                                                len(LEASE_RENEW_BACKOFF_S) - 1)]
            sleep_fn(backoff)

    def _renew_exhausted(self, sess: SessionState, *, attempt: int, interval_s: float,
                         stop: threading.Event, sleep_fn=time.sleep) -> str:
        """窗口内重试耗尽：有界等到严格过期（remaining<=-1）后可见 fail-closed。"""
        now_ms, expires_ms, remaining_ms = self._lease_clock_view(sess)
        self._probe("lease.renew_retry_exhausted", sess, attempts=attempt,
                    interval_s=interval_s, now_ms=now_ms,
                    expires_at_ms=expires_ms, remaining_ms=remaining_ms)
        deadline = (2.0 if remaining_ms is None
                    else max(0.0, remaining_ms / 1000.0) + 2.0)
        waited = 0.0
        while True:
            if stop.is_set() or sess.state == _TERMINAL or sess.halt.is_set():
                return "aborted"
            now_ms, expires_ms, remaining_ms = self._lease_clock_view(sess)
            if remaining_ms is not None and remaining_ms <= -1:
                break
            if waited >= deadline:
                break
            step = 0.1
            if remaining_ms is not None and remaining_ms > 0:
                step = max(0.01, min(0.1, remaining_ms / 1000.0))
            sleep_fn(step)
            waited += step
        now_ms, expires_ms, remaining_ms = self._lease_clock_view(sess)
        sess.lease_lost_reason = LEASE_RENEW_RETRY_EXHAUSTED
        self._probe("lease.lost", sess, err=LEASE_RENEW_RETRY_EXHAUSTED,
                    attempt=attempt, interval_s=interval_s, now_ms=now_ms,
                    expires_at_ms=expires_ms, remaining_ms=remaining_ms)
        self._counters["lease_lost_total"] += 1
        sess.cancel_event.set()
        sess.halt.set()
        sess.last_error = f"lease_lost:{LEASE_RENEW_RETRY_EXHAUSTED}"
        return "lost"

    def _start_lease_heartbeat(self, sess: SessionState) -> threading.Event | None:
        """turn 存续期续租心跳（cadence 由 margin 推导；失败显式计数、不静默假绿）。

        cadence 不变式：``interval <= margin/2``（严格小于 margin）——保证任意一个
        ``[expires_at-margin, expires_at)`` 续租窗口内至少有一个 beat；否则 beat 落在
        到期时刻，``renew`` 必因 ``expires_at_ms <= now`` 判 STALE，心跳永久停跳。
        同时保留 ``ttl/3`` 上限（每 TTL 至少 3 次机会）与 10s 封顶。

        R1/R2（第三轮）：
        - **终态失败**（``EUREKA_FENCING_STALE`` = 租约真过期 / token 不符 / 非 active）
          ⇒ fail-closed：记 ``lease_lost_reason``、probe ``lease.lost``、置 cancel/halt/
          last_error 后停跳（**不 re-acquire 自愈**）。在飞 turn 走既有
          ``_on_model_cancelled`` / ``_ensure_turn_terminal`` 收口。
        - **瞬时失败**（网关抖动 / 超时 / 锁超时等）⇒ 计数 + probe 后在**同一窗口内**
          有界退避重试（第四轮 B3），不再「连续 N 次即静默 return」。
        - 抢 ``sess.lock`` 带 ``timeout=interval``：锁饿死可观测（计数 + probe），
          仍不放宽「renew 轮换 token 必须与 append 串行」。
        """
        if self.controller is None:
            return None
        stop = threading.Event()
        ttl_ms = max(1000, int(getattr(self.config, "lease_ttl_ms", 30000)))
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

    def _start_safety_watchdog(self, sess: SessionState,
                               message_id: str) -> threading.Event | None:
        """非计数安全阀看护线程（V1 无进展 / V2 墙钟 / V3 资源）。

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
        interval = max(0.05, float(getattr(cfg, "safety_check_interval_s", 5.0) or 5.0))
        stop = threading.Event()

        def _trip(valve: str, code: str, detail: str) -> None:
            sess.safety_valve = valve
            sess.safety_error_code = code
            sess.safety_detail = detail
            sess.last_error = f"{valve}: {detail}"
            # 打断阻塞中的 provider 读；主循环退出时由 _ensure_turn_terminal 收口。
            sess.cancel_event.set()
            sess.halt.set()
            self._probe("safety_valve.triggered", sess, valve=valve, detail=detail)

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
                        if progress_s > 0 and now - progressed >= progress_s:
                            _trip(SAFETY_VALVE_NO_PROGRESS, SAFETY_ERROR_CODE_TIMEOUT,
                                  f"no progress for {now - progressed:.3f}s (limit {progress_s:.3f}s)")
                            return
                        if wall_s > 0 and now - started >= wall_s:
                            _trip(SAFETY_VALVE_WALL_CLOCK, SAFETY_ERROR_CODE_TIMEOUT,
                                  f"run wall-clock {now - started:.3f}s (limit {wall_s:.3f}s)")
                            return
                        if rss_limit > 0 or avail_floor > 0:
                            usage = _read_resource_usage()
                            if usage is not None:
                                rss_mb, avail_mb = usage
                                if rss_limit > 0 and rss_mb > rss_limit:
                                    _trip(SAFETY_VALVE_RESOURCE, SAFETY_ERROR_CODE_RESOURCE,
                                          f"rss {rss_mb:.0f}MB > {rss_limit}MB")
                                    return
                                if avail_floor > 0 and avail_mb < avail_floor:
                                    _trip(SAFETY_VALVE_RESOURCE, SAFETY_ERROR_CODE_RESOURCE,
                                          f"avail {avail_mb:.0f}MB < {avail_floor}MB")
                                    return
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
        - reason：取消(cancel_event/halt)→interrupted；有错误→failed；否则 completed。
        - fence/资源竞争导致写不进 → 显式日志（不静默假绿）。
        """
        with sess.lock:
            if sess.state == _TERMINAL:
                return
            if sess.active_message_id != message_id and not sess.halt.is_set():
                return
            if sess.halt.is_set() and not sess.last_error:
                # halt 但无错误且未写 terminal：属租约冻结/回收路径（E12），终态归 reclaim
                # （session.status idle reason=lease_expired）/ 真实 interrupt（已先写 terminal）。
                # 不在此代写，避免把可回收会话误判为终态。
                self._probe("terminal.fallback_defer_reclaim", sess)
                return
            if sess.halt.is_set() or sess.cancel_event.is_set():
                reason = "interrupted" if not sess.last_error else "failed"
            elif sess.last_error:
                reason = "failed"
            else:
                reason = "completed"
            # B1：安全阀收口时携带目录内 error_code（failed 的硬约束）。
            valve_code = sess.safety_error_code if reason == "failed" else None
            try:
                self._terminate_locked(sess, reason, error_code=valve_code)
                self._probe("terminal.fallback", sess, reason=reason,
                            safety_valve=sess.safety_valve)
            except ExecutionError as exc:
                if str(getattr(exc, "code", "")) == "EUREKA_SESSION_TERMINAL":
                    return
                self._probe("terminal.fallback_failed", sess, reason=reason, err=str(exc))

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
        """模型流被取消：终态恰一次（interrupt 已落则 no-op），不产生任何执行事实。"""
        with sess.lock:
            if sess.state == _TERMINAL:
                return
            sess.halt.set()
            try:
                if sess.safety_valve is not None:
                    # 安全阀触发导致取消：收口为 failed + 目录内 error_code（不是用户 interrupt）。
                    self._terminate_locked(sess, "failed",
                                           error_code=sess.safety_error_code)
                else:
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
                except Exception as exc:  # noqa: BLE001 - 非 ExecutionError（如 AepError 租约过期）安全收敛
                    # 续租失败抛的是 controller.AepError（非 ExecutionError）；若不收敛会逃逸
                    # turn 线程 → `_ensure_turn_terminal` 可能写「假 completed」。此处只 halt，
                    # 不写终态、不 re-acquire；终态归既有 reclaim / 读路径。
                    self._probe("legacy.renew_failed", sess, err=_exception_code(exc))
                    sess.halt.set()
                    return
                sess.expected_next_seq = None
                self._apply_append(sess, result)
                self._project_part(sess, result, index)
        self._finish_turn(sess, message_id)

    # ------------------------------------------------------- model execution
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
        # F701-a（人类裁决）：工具/模型轮次不设硬上限——保留计数用于观测，不做拒绝。
        tool_rounds = 0
        model_calls = 0
        # 幂等：同一 turn 内重复 tool_call_id 不重复执行（复用缓存结果）。
        tool_cache: dict[str, dict] = {}

        while True:
            if self._turn_cancelled(sess, message_id):
                return
            # W1d：工具轮次内 attach_file 登记的附件并入最后一条 user 消息。
            self._merge_pending_attachments(sess, messages)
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
            executed: list[tuple[dict, str, dict]] = []
            for tool_call, call_ev in calls_to_run:
                if self._turn_cancelled(sess, message_id):
                    return
                call_id = tool_call["tool_call_id"]
                if call_id in tool_cache:
                    result = dict(tool_cache[call_id])
                else:
                    # 工具面契约“永不抛”；仍兜底异常 -> 真实失败结果（不丢调用、不假成功）。
                    try:
                        result = dispatch_tool(tool_call["name"], tool_call["arguments"],
                                               context={"service": self, "session": sess})
                    except Exception as exc:  # noqa: BLE001
                        self._probe("tool.dispatch_exception", sess, call=call_id,
                                    err=f"{type(exc).__name__}: {exc}")
                        result = {"ok": False, "error_code": "tool_dispatch_exception",
                                  "content": {"error": f"{type(exc).__name__}: {exc}"},
                                  "name": tool_call["name"]}
                    tool_cache[call_id] = dict(result)
                executed.append((tool_call, call_ev, result))
            # 第二遍：按原序回填 tool.result。async task 在此等待 child 进入终态并合成其
            # 最终文本（修复「父回合拿 running 即收口、子代理结果丢失」）。
            for tool_call, call_ev, result in executed:
                if self._turn_cancelled(sess, message_id):
                    return
                if self._async_task_child_id(result) is not None:
                    result = self._await_async_task(sess, result)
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
                                    subagent_type=subagent_type, arm="async")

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
    def _runner_accepts_options(runner: Any) -> bool:
        """是否可向 runner.chat 传 variant options（旧 stub 自动回退，不传）。"""
        try:
            params = inspect.signature(runner.chat).parameters
        except (TypeError, ValueError):
            return False
        if "options" in params:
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
        if (not self.delta_sink or

                not bool(getattr(runner, "stream", False)) or
                not self._runner_accepts_on_delta(runner)):
            # 旧一次性路径天然零输出：同一重试策略直接包装 runner.chat。
            def _legacy_attempt() -> tuple[Any, None]:
                return runner.chat(messages, tools=tools, cancel=sess.cancel_event,
                                   **options_kw), None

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
            if state["chunks"] >= cfg["max_delta_rows"]:
                # R-9：单 turn 行数预算已满——停止流中 flush，剩余缓冲 finalize 一次落账。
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
            if rstate["chunks"] >= cfg["max_delta_rows"]:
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

        chat_kwargs: dict = {"on_delta": _feed}
        if self._runner_accepts_on_reasoning(runner):
            chat_kwargs["on_reasoning"] = _feed_reasoning
        chat_kwargs.update(options_kw)

        def _reset_attempt_buffers() -> None:
            # 零输出重试：本次尝试未落账的缓冲片段可丢弃（started 一旦为 True 就不重试）。
            state["buf"], state["buf_len"], state["buf_bytes"] = [], 0, 0
            state["first_mono"] = None
            rstate["buf"], rstate["buf_len"], rstate["buf_bytes"] = [], 0, 0
            rstate["last_flush_mono"] = None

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
            emitted_fn=lambda: bool(state["started"] or rstate["started"]),
            on_error=_on_attempt_error)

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
                         *, emitted_fn=None, on_error=None) -> Any:
        """共用重试策略：仅「本次尝试零输出 + 可重试错误」才重试。

        - 重试前检查 ``cancel_event`` / ``turn_cancelled``（取消走 ``ModelCancelled``，
          不写成 failed/model_timeout）；退避等待本身可取消。
        - 单次模型调用总重试预算（``budget_ms``，从第一次尝试开始计时）：每轮重试前若
          ``elapsed_ms >= budget_ms`` 则不再发起新尝试，直接抛最后一次 ``ModelCallError``。
          **预算是“发起下一轮尝试前”的门，不是硬墙**——在飞的一次尝试仍可跑满 provider 超时，
          故最坏静默仍可能越过 app 侧 90s 终态看门狗（见变更档「残余风险」）。0 = 关闭预算。
        - 已落账任何 reasoning/text part（``emitted_fn()`` 为真）后禁止重试，避免重复渲染。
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
                if on_error is not None:
                    on_error()
                last_exc = exc
                emitted = bool(emitted_fn()) if emitted_fn is not None else False
                if (emitted or exc.code not in MODEL_RETRYABLE_CODES
                        or attempt_index + 1 >= max_attempts):
                    raise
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
            assistant_data: dict = {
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
            self._counters["model_calls_total"] += 1
            self._counters["model_tokens_prompt"] += int(response.usage.get("prompt_tokens", 0))
            self._counters["model_tokens_completion"] += int(
                response.usage.get("completion_tokens", 0))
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
            self._probe("tool.result.appended", sess, call=tool_call.get("tool_call_id"),
                        ok=bool(result.get("ok")), seq=int(result_result.seq))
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
        # B3/G09：持有 sess.lock 使「durable 终态写入 + lease 释放」与续租/重开互斥，
        # 保证 release 使用与终态一致的 token 且晚于最后一条 durable 事实。
        with sess.lock:
            if sess.state == _TERMINAL:
                return
            # HARD-2：interrupt/override 路径的终态契约前置校验（写 terminal 前 fail-closed）。
            if interrupt_id is not None:
                _assert_terminal_contract(reason, error_code, sess.session_id, source="interrupt")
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
            sess.terminal_error_code = error_code
            sess.updated_at_ms = int(result.appended_at_ms)
            sess.last_access_mono = time.monotonic()
            sess.active_message_id = None
            sess.pending.clear()
            sess.pending_attachments.clear()
            if self.pool is not None:
                self.pool.mark_state(sess.session_id, _TERMINAL)
            # 终态 durable 已落账（request_terminal 已返回）→ 释放 lease（active→released）。
            self._release_lease_on_terminal_locked(sess)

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
            self._terminate_locked(sess, terminal_reason, interrupt_id,
                                   error_code=error_code, error_details=error_details)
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
    ) -> dict:
        """回收「lease 已过期但仍 busy」的会话（有界、幂等、可重放；独立于 interrupt）。

        - **独立路径**：不触碰 `interrupt` / 终态门，旧 token 写入仍 409（fencing 不放宽）。
        - **有界**：只扫内存会话的前 ``max_sessions`` 个（默认 ``DEFAULT_LEASE_RECLAIM_SCAN_LIMIT``），
          不建定时器 / 后台线程；按需触发。
        - **不误伤**：仅处理 ``state == busy`` 且 lease 已过期（或缺失）者；未过期 lease / 活跃 run 跳过。
        - **幂等**：状态守卫（第二次见非 busy 即跳过）+ 确定性 event_id（账本级去重）双保险。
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
            "skipped": 0,
            "scan_limit": limit,
            "reason": LEASE_RECLAIM_REASON,
            "sessions": [],
        }
        for sess in targets:
            summary["scanned"] += 1
            outcome = self._reclaim_if_expired(sess, now)
            if outcome is None or not outcome.get("reclaimed"):
                summary["skipped"] += 1
                if outcome is not None:
                    summary.setdefault("errors", []).append(outcome)
            else:
                summary["reclaimed"] += 1
                summary["sessions"].append(outcome)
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
        try:
            lease = self.controller.lease(sess.session_id)
        except Exception:  # noqa: BLE001 - 判定不了就绝不动（防误回收）
            return False
        return lease is None or int(lease.expires_at_ms) <= now

    def _reclaim_event_id(self, sess: SessionState, old_token: int) -> str | None:
        """确定性 event_id：同一 (session, 旧 token) 的重放复用同 id → 账本去重。"""
        digest = hashlib.sha256(
            f"{sess.session_id}:{LEASE_RECLAIM_REASON}:{int(old_token)}".encode("utf-8")
        ).hexdigest()[:24]
        return f"evt_{digest}"

    def _reclaim_if_expired(self, sess: SessionState, now: int) -> dict | None:
        if self.controller is None:
            return None
        with sess.lock:
            if not self._reclaim_eligible(sess, now):
                return None
            try:
                lease = self.controller.lease(sess.session_id)
            except Exception:  # noqa: BLE001
                return None
            return self._reclaim_locked(sess, lease, now)

    def _reclaim_locked(self, sess: SessionState, lease: Any, now: int) -> dict:
        """（调用方已持 ``sess.lock``）重取 lease → 落回收事实 → 内存态转 idle。"""
        old_token = int(sess.fencing_token)
        worker = sess.worker
        new_token = old_token
        # F701-a：接管**成功之前不得 halt/cancel 在飞回合**（否则租约抖动/网关繁忙导致的
        # 一次失败 reclaim 会令回合在已落 N 个 tool.call 后静默冻结：丢调用 + 无终态）。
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
            sess.fencing_token = new_token
            sess.lease_expires_at_ms = int(new_lease.expires_at_ms)
            sess.executor_id = new_lease.executor_id
            if new_lease.shard_id != sess.shard_id:
                if self.pool is not None:
                    self.pool.migrate_session(sess.session_id, new_lease.shard_id)
                sess.shard_id = new_lease.shard_id
        # durable 回收事实（add-only：既有 session.status 类型 + reason 字段）
        try:
            self.port.append(Envelope(
                aggregate_id=sess.session_id,
                type="session.status",
                data={"sessionID": sess.session_id, "status": _IDLE,
                      "reason": LEASE_RECLAIM_REASON},
                fencing_token=new_token,
                event_id=self._reclaim_event_id(sess, old_token),
            ))
        except Exception as exc:  # noqa: BLE001
            code = getattr(exc, "code", None)
            if code != "EUREKA_SESSION_TERMINAL":
                # 事实未落账 → 不改内存态、**不中止回合**（fail-closed，避免「idle 但无账」/
                # 「halted 但无终态」）；下一轮读路径重试。
                self._probe("reclaim.idle_append_failed", sess,
                            err=code or type(exc).__name__)
                return {"session_id": sess.session_id, "reclaimed": False,
                        "error": code or type(exc).__name__}
            # 账本已关闭该 run（已存在终态）→ 无需新事实，照常收敛内存态。
        # 接管已成功（lease 已取得 / 已落 idle 事实）：此时才中止在飞回合。
        sess.cancel_event.set()
        sess.halt.set()
        sess.state = _IDLE
        sess.version += 1
        sess.active_message_id = None
        sess.assistant_message_id = None
        sess.pending.clear()
        # W1d 修正：reclaim 与 _finish_turn/_terminate_locked 一致地清附件，
        # 否则下一 turn 的 _merge_pending_attachments 会把陈旧附件并入新 user 消息。
        sess.pending_attachments.clear()
        sess.expected_next_seq = None
        sess.updated_at_ms = now
        if self.pool is not None:
            self.pool.mark_state(sess.session_id, _IDLE)
        if worker is not None and worker.is_alive() and worker is not threading.current_thread():
            worker.join(timeout=0)
        return {"session_id": sess.session_id, "reclaimed": True, "reason": LEASE_RECLAIM_REASON,
                "previous_token": old_token, "fencing_token": new_token,
                "previous_state": _BUSY, "state": _IDLE}

    # ------------------------------------------------------------------ read
    def state(self, session_id: str) -> dict:
        # B9：读面回落账本（淘汰后仍可读，不伪造）。
        sess = self._get_or_rebuild_readonly(session_id)
        # 按需触发（单会话、有界）：GET /session/{id} 自愈过期 busy。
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

    def list_sessions(self, cursor: str | None, limit: int, state_filter: str | None) -> dict:
        if cursor is None:
            # GET /session/status / GET /session 首屏：一次有界 sweep（后续分页不再触发）。
            self.reclaim_expired_leases(max_sessions=DEFAULT_LEASE_RECLAIM_SCAN_LIMIT)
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

    def list_sessions_start(self, cursor: str | None, limit: int, state_filter: str | None,
                            start_ms: int) -> dict:
        """R-3-wiring（分片执行面）：``GET /session?start=`` 增量列表。

        ``start`` = ``updated_at_ms`` **含**下界（与 EAS ``time_updated`` 增量参数同义），
        仅当显式带 ``start`` 时使用；不带 ``start`` 仍走 :meth:`list_sessions`（逐字不变）。
        排序契约（``created_at_ms DESC, session_id ASC``）与 ``limit ≤ 200`` 不变；
        ``start`` 不产生无界查询（先收窄再按同一稳定序取前 ``limit``）。
        """
        if limit < 1 or limit > 200:
            raise ExecutionError("EUREKA_BAD_REQUEST", "limit 必须在 1..200", details={"field": "limit"})
        if state_filter is not None and state_filter not in (_IDLE, _BUSY, _TERMINAL):
            raise ExecutionError("EUREKA_BAD_REQUEST", "state 过滤值非法", details={"field": "state"})
        if isinstance(start_ms, bool) or not isinstance(start_ms, int) or start_ms < 0:
            raise ExecutionError("EUREKA_BAD_REQUEST", "start 必须为非负整数（epoch-ms）",
                                 details={"field": "start"})
        if cursor is None:
            self.reclaim_expired_leases(max_sessions=DEFAULT_LEASE_RECLAIM_SCAN_LIMIT)
        with self._lock:
            rows = [sess.list_row() for sess in self._sessions.values()]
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
        with self._lock:
            sessions_resident = len(self._sessions)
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
        shard_id = self._placement_for(session_id)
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
            run_start_seq=run_start_seq,
            updated_at_ms=int(last["appended_at_ms"]) if last is not None else now,
            # P11（add-only）：从账本出生事实还原委派锚（重放可还原，不依赖内存）。
            title=str(created_data.get("title") or ""),
            parent_id=str(created_data.get("parentID") or ""),
            repo_root=_created_repo_root(created_data),
        )
        sess.messages = _project_history_nodes(events)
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

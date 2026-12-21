# -*- coding: utf-8 -*-
"""U0 运行时治理消费者——把 S2 治理链接到桥接事件流（2026-08-11 闭合缺口修复）。

背景：S2 声称闭合时，U2 投影 / U1 落账 / Homura 锚点只存在于模块实现与单元
测试，真实运行链路（Cherry -> 桥接 -> 核）没有任何治理消费者消费事件流——
`.anchors/` 空、U1 日志无新条目，"跨轮不忘"闭环未建起。本模块在桥接进程内
充当**运行时治理消费者**（编排层角色），把桥接逐帧转发的核事件喂给 U2：

    feed_kernel_event(核事件)
        ├─ B2 检测：detect_plan_step_complete（agent "第N步已完成"声明）
        │     └─ emit_checkpoint_signal → U2 投影（B1）+ U1 落账
        │     └─ 锚点写入（Homura 语义：确定性写 .anchors/，写前判定拦"已闭合"）
        │     └─ B8 升级检测（连续 2 个不可判定）
        └─ step.ended → B7 锚点三方对账（自动，防篡改留痕 U1）

Homura 语义落地（对齐 homura_prompt.md）：本模块以**确定性代码**完成 Homura
的"状态管理者"写入动作——只有本链路写 `.anchors/**`；写"已闭合"前经 U2
写入前判定（S2 无 GN-004 → 恒无支撑 → 拒绝），"当前不可判定"是 B2 检测产物
（S2 正确初始状态），直接建立锚点。

跨模块约束：本文件是**编排层**（桥接侧），允许 import U1/U2（U1/U2 自身
仍严格禁止跨模块导入，见各自 __init__ docstring）。所有治理调用包 try/except，
**绝不阻断 SSE 对话转发**（治理故障仅降级日志）。

运行配置：
    EUREKA_BRIDGE_STAGE_ID   产生 checkpoint 的 stage 标识（默认 "S2"，
                              对齐 S2 验收期；后续 S 阶段切换）
    EUREKA_BRIDGE_ANCHORS_DIR 锚点落盘目录显式覆盖（缺省按会话工程仓
                              `<repo_root>/.eureka/.anchors/state/` 动态解析）
"""

import asyncio
import hashlib
import json
import logging
import os
import re
import threading
import time
import urllib.parse
import urllib.request
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from typing import Any, Dict, List, Optional

# F21 R9-2β F5（2026-10-07）：debug-point 插桩三处全部摘除（历史假设轮遗留——每核事件
# spawn 一条线程 POST 127.0.0.1:7777/7778〔无监听者，SYN 重试堆积〕；先例 =
# test_u0_identity_passthrough S-3 对 create_session 的同类摘除）。

logger = logging.getLogger("u0.governance")

try:  # E58 协同协议（f14 SB-C）：请示信封构造（route/routeTrace/originator/scope）
    from . import u0_subagent_signal as _signal
except ImportError:  # 直跑/非包加载兜底
    import u0_subagent_signal as _signal  # type: ignore

try:  # f14 SB4c / E56 O3：并发预算接入真实 spawn 执行点的执行件（batch 模型 / 并发上限执行点）
    from . import u0_subagent_batch as _batch
except ImportError:  # 直跑/非包加载兜底
    import u0_subagent_batch as _batch  # type: ignore

try:  # WP-D（f34 产品接线）：时间墙特批 grant ledger（执行侧唯一凭证库）
    from . import time_wall_grant as _time_wall_grant
except ImportError:  # 直跑/非包加载兜底
    import time_wall_grant as _time_wall_grant  # type: ignore

# ---- f14 SB4c / E56 O3：桥侧 spawn 并发准入（真实运行期执行点） --------------------
# 现状（plans/01 §5.3）：桥侧每个 submission 各起 asyncio task 派生子会话、**无并发上限**。
# 本块把 subagent_limits（maxParallelPerBatch / maxParallelGlobal，只读冻结契约）下沉为
# **真实运行期执行点**：三处真实 spawn 点（_spawn_homura/_spawn_geass/_spawn_gn004）在
# `await spawn(...)` **前**做并发准入（超限 ⇒ ConcurrencyLimitError，fail-loud，不静默放行/
# 丢弃）；在**真实终态**（唯一执行回执入口 report_submission_execution / 人类中止 /
# 非 submission 的 Homura finish / 各 spawn 失败分支）释放。父域 batch_id = parentId
# （按 (batchId/parentId) 计单批上限）。
# §5.4 边界：**只做并发预算执行**，不做大规模调度器（orchestrator 归 F15，orchestrator_slot 不动）。
_SPAWN_BUDGET = _batch.ConcurrencyBudget(dict(_batch.DEFAULT_LIMITS))
_SPAWN_GATE_LOCK = threading.Lock()
_SPAWN_TOKEN_PARENT: Dict[str, str] = {}
_SPAWN_TOKEN_BY_CHILD: Dict[str, str] = {}


def _admit_spawn(parent_id: str, *, kind: str, ref: str = "") -> str:
    """真实 spawn 并发准入（fail-loud）：超单批/全局上限 ⇒ ConcurrencyLimitError（无副作用）。

    Returns:
        准入 token（供 _bind_spawn_child / _release_spawn_token 配对）。
    """
    token = "%s:%s:%s" % (kind, ref or "-", uuid.uuid4().hex[:12])
    pid = parent_id or "unknown"
    _SPAWN_BUDGET.reserve(token, parent_id=pid, batch_id=pid)
    with _SPAWN_GATE_LOCK:
        _SPAWN_TOKEN_PARENT[token] = pid
    return token


def _bind_spawn_child(token: str, child_session_id: str) -> None:
    """spawn 成功回填 child_session_id —— 终态释放按 child id 命中。"""
    if not token or not child_session_id:
        return
    with _SPAWN_GATE_LOCK:
        _SPAWN_TOKEN_BY_CHILD[child_session_id] = token


def _release_spawn_token(token: str) -> bool:
    if not token:
        return False
    ok = _SPAWN_BUDGET.release(token)
    with _SPAWN_GATE_LOCK:
        _SPAWN_TOKEN_PARENT.pop(token, None)
        # 顺带清理指向本 token 的 child 反查（失败路径在 bind 之后释放时防残留）
        for _cid in [c for c, t in _SPAWN_TOKEN_BY_CHILD.items() if t == token]:
            _SPAWN_TOKEN_BY_CHILD.pop(_cid, None)
    return ok


def _release_spawn_child(child_session_id: str) -> bool:
    """真实终态释放：按 child_session_id 回收准入槽（释放后即可再准入，防永久饥饿）。"""
    if not child_session_id:
        return False
    with _SPAWN_GATE_LOCK:
        token = _SPAWN_TOKEN_BY_CHILD.pop(child_session_id, None)
    if token is None:
        return False
    return _release_spawn_token(token)


def reset_spawn_budget(limits: Optional[Dict[str, Any]] = None) -> None:
    """（重）初始化并发预算（进程启动 / 测试隔离；缺省用冻结契约默认 2/3）。"""
    global _SPAWN_BUDGET
    _SPAWN_BUDGET = _batch.ConcurrencyBudget(dict(limits) if limits else dict(_batch.DEFAULT_LIMITS))
    with _SPAWN_GATE_LOCK:
        _SPAWN_TOKEN_PARENT.clear()
        _SPAWN_TOKEN_BY_CHILD.clear()


def spawn_budget_state() -> Dict[str, Any]:
    """只读快照（观测面）：上限 + 全局活跃数 + 已绑定 child 数（产线只读调用点）。"""
    return {
        "maxParallelPerBatch": _SPAWN_BUDGET.max_parallel_per_batch,
        "maxParallelGlobal": _SPAWN_BUDGET.max_parallel_global,
        "globalActive": _SPAWN_BUDGET.global_active_count(),
        "boundChildren": len(_SPAWN_TOKEN_BY_CHILD),
    }


# ---- f14 SB4d / GN-004 O-SB4c-1：准入拒绝 ⇒ 上交事务失败终态收口（消除悬挂） --------
# 背景：`_admit_spawn` 置于 try 之外（保证 fail-loud 的 typed error 不被失败降级路径
# 吞掉），但三处真实 spawn 点在准入拒绝时**尚未** `dispatch_started`——该 submission
# 停 `decision_approved`（账本无该状态的 execution_failed 直接出口 ⇒ 无出口非终态，
# 重启被标 recovery_required）＝潜在悬挂。本块按账本**合法迁移**显式收口，复用唯一
# 执行回执入口 `report_submission_execution`（不新增状态迁移、不改账本）：
#   decision_approved --dispatch_started(哨兵 child)--> dispatching
#                     --report_submission_execution(False)--> execution_failed
_SPAWN_REJECTED_CHILD_PREFIX = "<budget-rejected>"
# G-21（2026-11-19）：通用拉起失败（父会话离线 / 核不可达）同样「未派生」——用独立
# 哨兵前缀与并发预算拒绝区分，账本审计可辨「为何未派发」。
_SPAWN_FAILED_CHILD_PREFIX = "<spawn-failed>"


def _settle_spawn_rejected(
    submission_id: str,
    agent: str,
    error: str,
    child_prefix: str = _SPAWN_REJECTED_CHILD_PREFIX,
) -> Dict[str, Any]:
    """spawn 未派生（并发准入拒绝 / 拉起失败）⇒ 该 submission 显式收口为 execution_failed。

    幂等；无事务安全返回。哨兵 child id（而非真实子会话 id）明示「未派生」，不与任何
    真实子会话 id 碰撞；`report_submission_execution` 对哨兵 id 的槽位回收为 no-op。
    `child_prefix` 区分未派生原因（预算拒绝 / 拉起失败），仅影响审计口径，不改状态机。
    """
    if not submission_id:
        return {"ok": False, "message": "无 submission（非事务路径）"}
    try:
        store = _submission_store()
        snapshot = store.snapshot(submission_id)
    except Exception as exc:  # noqa: BLE001 —— 收口失败仅告警，不阻断上抛
        logger.warning("[WARN] spawn 未派生收口读事务失败: %s: %s", type(exc).__name__, exc)
        return {"ok": False, "message": "读事务失败：%s" % exc}
    if snapshot.get("status") in _TERMINAL_SUBMISSION_STATUSES:
        return {"ok": True, "already_terminal": True, **snapshot}
    try:
        if snapshot.get("status") == "decision_approved":
            # 未派生：以哨兵 child id 落 dispatch_started，使事务获得合法执行终态出口。
            store.dispatch_started(
                submission_id, agent,
                "%s:%s" % (child_prefix or _SPAWN_REJECTED_CHILD_PREFIX, submission_id), {},
            )
        return report_submission_execution(submission_id, False, [], error)
    except Exception as exc:  # noqa: BLE001 —— 收口失败仅告警，不阻断上抛
        logger.warning("[WARN] spawn 未派生收口失败: %s: %s", type(exc).__name__, exc)
        return {"ok": False, "message": "收口失败：%s" % exc}


def _on_spawn_rejected(agent: str, submission_id: str, exc: Exception) -> str:
    """准入拒绝统一处理：**显式告警（fail-loud）+ 收口事务**；返回 error 文案供上抛。

    告警先于收口，保证「拒绝必可见」不被收口异常掩盖；调用方随后 re-raise 保持
    typed error 上浮（不静默吞掉）。
    """
    error = "并发上限拒绝（§5.3 预算）: %s" % exc
    logger.error(
        "[ERROR] %s 子会话并发准入拒绝（fail-loud，未静默放行/丢弃）: %s", agent, error,
    )
    _settle_spawn_rejected(submission_id, agent, error)
    return error


# ---- 路径解析（rules-0 §三 file_pathing：以 __file__ 为基座，禁止相对路径） ------
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
_PROJECT_ROOT = os.path.dirname(os.path.dirname(_MODULE_DIR))  # modules/ 上一级即项目根

DEFAULT_STAGE_ID: str = "S2"
# 锚点契约统一（WP-C 2026-12-14）：运行期写入目标 = 当前工程仓
# `<repo_root>/.eureka/.anchors/state/`；无会话/不可解析时安全回退当前工程仓
# 同一产物路径（不写其他工程仓）。打包态（EUREKA_USER_DATA_DIR）回退到可写
# 用户数据根，避免写入只读 runtime。原根 `.anchors/` 仅作历史兼容/只读归档。
_ANCHORS_STATE_ENV = "EUREKA_ANCHORS_STATE_DIR"


def _default_anchors_state_dir() -> str:
    explicit = str(os.environ.get(_ANCHORS_STATE_ENV) or "").strip()
    if explicit:
        return os.path.abspath(os.path.expanduser(explicit))
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return os.path.join(
            os.path.abspath(os.path.expanduser(user_data)), "anchors", "state")
    return os.path.join(_PROJECT_ROOT, ".eureka", ".anchors", "state")


DEFAULT_ANCHORS_DIR: str = _default_anchors_state_dir()
LEGACY_ANCHORS_DIR: str = os.path.join(_PROJECT_ROOT, ".anchors")

# 会话 -> 工程仓根缓存（由 session.created/updated 事件与内核查询回填；有界）。
_SESSION_REPO_ROOTS: Dict[str, str] = {}
_SESSION_REPO_ROOTS_CAP = 1024

# ---- 运行时状态（进程级，惰性初始化，线程安全） ---------------------------------
# ready=False 时治理消费者尚未接线（init 失败/未触发），feed 时降级跳过。

_STATE: Dict[str, Any] = {
    "stage_id": DEFAULT_STAGE_ID,
    "ledger": None,  # U1 治理事件日志（注入模式，默认真实 U1）
    # None = 按事件会话工程仓动态解析（<repo>/.eureka/.anchors/state/）；
    # 显式配置（configure(anchors_dir=...) / 测试直写）优先，兼容既有隔离用法。
    "anchors_dir": None,
    # 可选测试/桥注入：session_id -> repo_root（可调用，返回 str|None）。
    "session_repo_lookup_fn": None,
    "ready": False,
    # S3a Task 3：主会话 agent 名（E4 升级判定字段，G-2 简单判定——agent 名为主
    # 会话 agent；对齐 TS EurekaAgentService 侧硬编码 'eureka'，环境变量可覆盖）。
    "main_agent": os.environ.get("EUREKA_MAIN_AGENT", "eureka"),
    # Homura 真拉起（2026-08-11，人类指定"按真实 Homura 运行"）：
    # - homura_mode="real"（默认）：checkpoint 信号 -> spawn_subagent("homura") + prompt，
    #   由核内 Homura subagent（.opencode/agents/homura.md，.anchors/** write allow）写锚点；
    # - homura_mode="direct"：确定性代码直接写锚点（测试/降级路径，Homura 故障时兜底）。
    "homura_mode": "real",
    # 可注入的 Homura 拉起实现（测试注入 mock；None = 用 u0_kernel_adapter 真实实现）
    "spawn_fn": None,
    "send_prompt_fn": None,
    # S2-b 委派显式展示：subagent 事件发布回调（async publish(session_id, event)），
    # 由桥接绑定为注入 SSE 主线流；None = 未绑定（不发布，静默跳过）。session_id
    # 参数留作 S3b 全链路子 agent 调度传主会话 id，S2-b 阶段传空字符串。
    "bus_publish_fn": None,
    # F05-D10（2026-11-08）：同步发布回调（sync publish(session_id, event) -> None），
    # 桥接绑定为 _sse_bus_publish_sync。E28 归属补发必须**先于**后续 settle 事件写入
    # SSE 帧（否则消费侧 turn 已 settled → DROPPED(settled) → 委派区/DB 永缺）。
    # None = 未绑定（回退旧的 create_task 异步发布；时序保证仅在同/异步两种环境择一）。
    "bus_publish_sync_fn": None,
    # S3b Task 4（结论回传）：gn004 结论路由实现（sync route(conclusion) -> None），
    # 由桥接绑定为 U5 route_conclusion（public 契约 U5_review_scheduler）；None =
    # U5 尚未接线/尚未实现——按 pyi 签名预留调用点，落账走 _log_gn004_conclusion 兜底。
    "route_conclusion_fn": None,
    # S4.5 T8（2026-09-01，A1/A8 迁移）：U6 人机信号网关模块引用（鸭子类型
    # publish(signal_dict) -> None），由桥接 run_bridge 注入（与桥接侧 set_signal_gateway
    # 同一模块对象）。consumer 为编排层但按任务纪律不直接 import 模块6——注入模式与
    # bus_publish_fn/route_conclusion_fn 同构，测试可注入假网关观测 question_card 信号。
    # None = 未接线（warning 降级跳过，不回退旧通道——双轨红线）。
    "signal_gateway": None,
    # F21 R11 G-A（2026-10-10，变更档 20261010_模块0_R11P0治理结算假失败根修.md）：
    # 无 loop 上下文（R9-2α 治理消费专用线程）的协程调度回调——桥启动时注入
    # （run_coroutine_threadsafe 投递桥全局 loop）；None = 未注入（调度降级一次性
    # daemon 线程兜底）。注入范式同 spawn_fn/bus_publish_fn（consumer 不 import 桥，防环）。
    "loop_schedule_fn": None,
    # f25 K6 runtime（2026-11-04）：EV-PLAN-LANDED 自动触发。
    # enabled=None → 读环境变量（默认开，`EUREKA_F25_PLAN_LANDED_AUTOTRIGGER=0` 关闭）；
    # detector=None → 首次观测时以 project_root 惰性构造；
    # dispatch_fn=None → 走既有 submit_governance(GN-004) 通道（测试注入替身）。
    "plan_landed_enabled": None,
    "plan_landed_project_root": _PROJECT_ROOT,
    "plan_landed_detector": None,
    "plan_landed_dispatch_fn": None,
}
_INIT_LOCK = threading.Lock()

# 已处理核事件 id 集合：防多订阅者/重连收到同一事件重复落账（有界，超限重建）。
_SEEN_EVENT_IDS: set = set()
_SEEN_CAP = 10_000

# P4-3（S4.5 T10.5，2026-09-02）：进程代际锚——本模块导入时刻（≈桥接进程启动）。
# 用途：_settle_pending_anchors 兜底判定的重启代际分支（锚点文件 mtime 早于本
# 常量 = 上一进程产物，视为已写——防重启后重放同 ref 双拉起；四内存态
# _PENDING_ASK/_PENDING_ANCHORS/_SEEN_EVENT_IDS/桥接待投队列随重启显式失效）。
_PROCESS_STARTED_AT: float = time.time()

# S3a Task 3（EC-7 请示闸门）：挂起的 ask 请求登记 request_id -> ActionContext。
# 人类裁决 reply 到达时按 request_id 取回原始上下文落 U1（source=人类裁决，已闭合）。
_PENDING_ASK: Dict[str, Dict[str, Any]] = {}

# 待写锚点（显式引导改造 2026-08-11）：checkpoint_ref -> {"time": 信号时刻, "event": gov_event,
# "in_flight": 是否有在飞拉起}。锚点写入优先由 agent 按系统提示词显式请求 Homura 完成；
# 回合结束时若锚点未被写入（agent 未按引导执行），_settle_pending_anchors 兜底拉起 Homura，
# 防锚点缺失。
# P2-1（2026-08-31 双拉起事故修复）：in_flight=True 表示该 ref 已有在飞拉起（agent 显式
# 上报/常规拉起）——同回合重复信号登记被吸收、回合末兜底结算跳过，防同 ref 双拉起。
_PENDING_ANCHORS: Dict[str, Dict[str, Any]] = {}

# E28（2026-09-29，变更文档 20260929_模块0_E28委派归属键补发修复.md §2.3 补强）：
# 待归属补发登记：checkpoint_ref -> {"child_session_id": 已发布缺键事件的核 child id,
# "time": 转存时刻}。_settle_pending_anchors pop 在飞条目时，若该条目发布过缺键事件
# （child_session_id 已回填且 event 无归属）则转存于此；本回合稍后（或 TTL 窗口内）
# B2 信号到达时由 feed_kernel_event else 分支消费并即时补发带归属副本（活测实录：
# eureka 模型回合内 thinking step 先 step.ended pop 在飞条目、B2 后到——吸收分支
# 不再命中）。TTL 窗口 = _AWAIT_BACKFILL_TTL_S，_settle 时顺带清理超期项防无界增长。
_AWAIT_OWNERSHIP_BACKFILL: Dict[str, Dict[str, Any]] = {}
_AWAIT_BACKFILL_TTL_S = 300.0

# B7 对账后台执行器（2026-08-27 O-5 修复）：reconcile_all 实测 5-9s
# （N 锚点 × 每次全量 JSONL 账本扫描，O(N×账本行数)），同步置于 step.ended 会
# 冻结整条 SSE 转发 loop（所有并发流与请求共享同一全局 event loop），并把桥接
# 单测推到 10s 客户端超时边缘（并发负载下假红）。单 worker 串行：保持多回合间
# 对账先后顺序、不堆积并发扫描；reconcile_all 内部已 try/except 降级，绝不阻断对话。
_RECONCILE_EXECUTOR = ThreadPoolExecutor(
    max_workers=1, thread_name_prefix="b7-reconcile"
)

# ---- f37 B7（LDR）桥侧 O(1) kick（W3B-01） ----------------------------------------------
# 引擎开关 `EUREKA_B7_ENGINE` ∈ ldr|legacy（**缺省 ldr**）：
# - ldr：step.ended 只做**纯内存 O(1)** 脏标记（`b7_kick`）；tick 容量 1 / latest-wins /
#   200 ms 节流由一条按需启动的 daemon flusher 线程落盘（复用 `b7_protocol.TickBuffer`）。
#   事件线程**不做磁盘 IO、不读账本、不跑 jsonschema、不调 reconcile_all**。
# - legacy：保持旧桥内 `_RECONCILE_EXECUTOR.submit(reconcile_all)`（唯一回退口）。
B7_ENGINE_ENV = "EUREKA_B7_ENGINE"
B7_TICK_FLUSH_INTERVAL_S = 0.05  # flusher 轮询步长；实际落盘节流由 TickBuffer(200ms) 决定

try:  # W3-0 协议面（tick 容量 1 / 200 ms 节流）；非包加载兜底
    from . import b7_protocol as _b7_protocol
except ImportError:  # pragma: no cover - 直跑兜底
    import b7_protocol as _b7_protocol  # type: ignore

_B7_LOCK = threading.Lock()
#: B7 运行时武装位：只有桥 `_b7_start_runtime()` 显式武装后才接受 kick。
#: 目的：直接调用 `feed_kernel_event` 的单元测试/工具不得在模块 `data/b7` 落 tick
#: （未启动 B7 运行时就没有 B7 脏标记语义）。
_B7_ARMED = False
_B7_STATE: Dict[str, Any] = {
    "buffer": None,
    "flusher": None,
    "stop": None,
    "dir": "",
    "flushes": 0,
    "flushErrors": 0,
}


def b7_engine_mode(env: Optional[Dict[str, Any]] = None) -> str:
    """当前 B7 引擎（ldr 缺省；仅显式 legacy 才回旧桥内对账）。"""
    source = os.environ if env is None else env
    raw = str(source.get(B7_ENGINE_ENV, "ldr") or "ldr").strip().lower()
    return "legacy" if raw == "legacy" else "ldr"


def b7_engine_is_legacy() -> bool:
    return b7_engine_mode() == "legacy"


def b7_dir() -> str:
    """B7 侧车目录：`EUREKA_B7_DIR` 优先，缺省 `<模块0>/data/b7`（与 worker 同源）。"""
    configured = str(os.environ.get("EUREKA_B7_DIR") or "").strip()
    if configured:
        return os.path.abspath(configured)
    return os.path.join(_MODULE_DIR, "data", "b7")


def _b7_flusher_loop(stop_event: threading.Event, flush_interval_s: float) -> None:
    """按需 daemon flusher：按 TickBuffer 的 200 ms 节流把 latest-wins tick 落盘。"""
    while not stop_event.wait(flush_interval_s):
        try:
            _b7_flush_once(force=False)
        except Exception as exc:  # noqa: BLE001 —— tick 落盘失败不阻断对话
            with _B7_LOCK:
                _B7_STATE["flushErrors"] += 1
                count = _B7_STATE["flushErrors"]
            if count == 1 or count % 100 == 0:
                logger.warning(
                    "[WARN] B7 tick 落盘失败（不阻断对话）: %s: %s",
                    type(exc).__name__, exc,
                )


def _b7_flush_once(force: bool) -> Optional[Any]:
    with _B7_LOCK:
        buffer = _B7_STATE["buffer"]
        path = _B7_STATE["dir"] or b7_dir()
        _B7_STATE["dir"] = path
    if buffer is None:
        return None
    tick = buffer.flush(path, force=force)
    if tick is not None:
        with _B7_LOCK:
            _B7_STATE["flushes"] += 1
    return tick


def _b7_buffer(flush_interval_s: float = B7_TICK_FLUSH_INTERVAL_S) -> Any:
    """取（或惰性创建）模块级单例 TickBuffer + 按需启动 flusher（幂等）。"""
    with _B7_LOCK:
        buffer = _B7_STATE["buffer"]
        if buffer is None:
            buffer = _b7_protocol.TickBuffer()
            _B7_STATE["buffer"] = buffer
            _B7_STATE["dir"] = b7_dir()
        flusher = _B7_STATE["flusher"]
        if flusher is None or not flusher.is_alive():
            stop_event = threading.Event()
            _B7_STATE["stop"] = stop_event
            flusher = threading.Thread(
                target=_b7_flusher_loop,
                args=(stop_event, flush_interval_s),
                daemon=True,
                name="eureka-b7-tick-flusher",
            )
            _B7_STATE["flusher"] = flusher
            flusher.start()
        return buffer


def b7_arm_runtime() -> None:
    """武装 B7 运行时（桥 `_b7_start_runtime` 在 ldr 启动时调用）。"""
    global _B7_ARMED
    _B7_ARMED = True


def b7_disarm_runtime() -> None:
    """解除武装（桥关停 / 测试隔离）；解除后 kick 为 no-op。"""
    global _B7_ARMED
    _B7_ARMED = False


def b7_is_armed() -> bool:
    return _B7_ARMED


def b7_kick(reason: str) -> int:
    """桥热路径 B7 脏标记：**纯内存 O(1)**（不落盘 / 不读账本 / 不跑 jsonschema）。

    仅在 B7 运行时已武装（桥启动）时有效；返回本次 generation（legacy / 未武装 /
    非法 reason 时 0）。落盘由 daemon flusher 按 `TickBuffer` 的 200 ms 节流完成
    （容量 1 / latest-wins）。
    """
    if b7_engine_is_legacy() or not _B7_ARMED:
        return 0
    if not isinstance(reason, str) or not reason:
        return 0
    return _b7_buffer().record(reason)


def b7_force_flush() -> Optional[Any]:
    """强制落盘一份 pending tick（测试/关停用；无 pending 返回 None）。"""
    if b7_engine_is_legacy():
        return None
    return _b7_flush_once(force=True)


def b7_reset_tick_generation() -> None:
    """桥启动代际对账（F37 D4b）：使 TickBuffer 的 generation 从 0 重新计数。

    **契约名固定**（叶 A 桥侧以 `getattr` 容错调用，见变更档 §二 2.4）。
    `tick.json` 跨进程持久，而桥 buffer 与 worker `last_generation` 每次进程启动都从
    0 起——上一进程遗留的 generation（现场 109）会把新 tick 判旧（`_tick_is_new` 为假
    ⇒ 真实回合的终态 kick 被静默吞掉）。桥在 spawn worker 前先归档旧 tick.json，再调
    本函数把 buffer 代际归零，使首个真实 tick = generation 1。

    buffer 尚未惰性创建时 **no-op**（下次创建天然从 0 起）；**不解武装、不停 flusher**
    （只对齐代际，不改运行时生命周期）。
    """
    with _B7_LOCK:
        buffer = _B7_STATE["buffer"]
    if buffer is None:
        return None
    buffer.reset()
    logger.info("[INFO] B7 tick generation 已代际归零（桥启动对账，F37 D4b）")
    return None


def b7_tick_stats() -> Dict[str, Any]:
    """kick 面观测（内存；不读磁盘）。"""
    with _B7_LOCK:
        buffer = _B7_STATE["buffer"]
        path = _B7_STATE["dir"] or b7_dir()
        flushes = _B7_STATE["flushes"]
        errors = _B7_STATE["flushErrors"]
    return {
        "engine": b7_engine_mode(),
        "dir": path,
        "generation": buffer.generation if buffer is not None else 0,
        "coalesced": buffer.coalesced if buffer is not None else 0,
        "pending": bool(buffer.pending) if buffer is not None else False,
        "flushes": flushes,
        "flushErrors": errors,
    }


def b7_stop() -> None:
    """停止 flusher（桥关停 / 测试隔离）；不写盘、不清 buffer。"""
    with _B7_LOCK:
        stop_event = _B7_STATE["stop"]
        thread = _B7_STATE["flusher"]
        _B7_STATE["stop"] = None
        _B7_STATE["flusher"] = None
    if stop_event is not None:
        stop_event.set()
    if thread is not None and thread.is_alive() and thread is not threading.current_thread():
        thread.join(timeout=1.0)


def b7_reset() -> None:
    """测试/重启隔离：停 flusher、解除武装并清空模块级单例（不写盘、不动账本）。"""
    global _B7_ARMED
    _B7_ARMED = False
    b7_stop()
    with _B7_LOCK:
        _B7_STATE["buffer"] = None
        _B7_STATE["dir"] = ""
        _B7_STATE["flushes"] = 0
        _B7_STATE["flushErrors"] = 0


def b7_active_ledger() -> Optional[Any]:
    """桥轻提交器复用同一 U1 句柄（鸭子类型 replay/append）；不可用返回 None。"""
    try:
        if not _STATE.get("ready") and not _ensure_ready():
            return None
    except Exception:  # noqa: BLE001 —— 治理未接线不是桥故障
        return None
    ledger = _STATE.get("ledger")
    if ledger is None or not hasattr(ledger, "append") or not hasattr(ledger, "replay"):
        return None
    return ledger


# S3a 真实运行时收敛：submission 事务状态只由 Madoka 私有持久账本保存。
# U0 只调用 SubmissionStore，不再拥有 pending/resolved 的业务真相。


def configure(
    stage_id: Optional[str] = None,
    anchors_dir: Optional[str] = None,
    homura_mode: Optional[str] = None,
    spawn_fn: Optional[Any] = None,
    send_prompt_fn: Optional[Any] = None,
    bus_publish_fn: Optional[Any] = None,
    bus_publish_sync_fn: Optional[Any] = None,
    route_conclusion_fn: Optional[Any] = None,
    signal_gateway: Optional[Any] = None,
    spawn_limits: Optional[Dict[str, Any]] = None,
    loop_schedule_fn: Optional[Any] = None,
    session_repo_lookup_fn: Optional[Any] = None,
) -> None:
    """配置治理消费者（启动时调用；不触发初始化，首次 feed 时惰性接线）。

    homura_mode：真实 Homura 拉起（"real"，默认）或确定性直接写锚点（"direct"，测试/降级）。
    spawn_fn / send_prompt_fn：测试注入 Homura 拉起实现（None = 真实 u0_kernel_adapter）。
    bus_publish_fn：S2-b subagent 事件发布回调（async publish(session_id, event) -> None），
                    桥接启动时绑定为注入 SSE 主线流；None = 不发布。
    bus_publish_sync_fn：F05-D10 同步发布回调（sync publish(session_id, event) -> None），
                    供 E28 归属补发在 feed_kernel_event 调用栈内**同步**写帧（保证先于
                    后续 settle 事件）；None = 回退 create_task 异步发布。
    route_conclusion_fn：S3b gn004 结论路由实现（sync route(conclusion) -> None），
                    桥接绑定为 U5 route_conclusion；None = 预留调用点（U5 未接线）。
    signal_gateway：S4.5 T8 U6 人机信号网关（鸭子类型 publish(signal_dict) -> None），
                    桥接 run_bridge 注入 u6 模块；None = question_card 改道降级跳过
                    （warning，不回退旧通道——双轨红线）。
    spawn_limits：f14 SB4c / E56 O3 并发预算上限（`subagent_limits` 形状：maxParallelPerBatch /
                    maxParallelGlobal）；None = 用冻结契约默认（2/3）。每次 configure 会（重）初始化预算。
    loop_schedule_fn：F21 R11 G-A 无 loop 上下文协程调度回调（sync schedule(coro) -> None），
                    桥接 run_bridge 注入（run_coroutine_threadsafe 桥全局 loop）；None =
                    调度降级一次性 daemon 线程兜底（_schedule_gn004_sse_settlement ②级）。
    session_repo_lookup_fn：可选 session_id -> repo_root 解析注入（测试/桥）；None = 走
                    事件缓存 + 核 GET /session/{id} 查询。
    """
    if stage_id:
        _STATE["stage_id"] = stage_id
    if anchors_dir:
        _STATE["anchors_dir"] = anchors_dir
    if homura_mode:
        _STATE["homura_mode"] = homura_mode
    if spawn_fn is not None:
        _STATE["spawn_fn"] = spawn_fn
    if send_prompt_fn is not None:
        _STATE["send_prompt_fn"] = send_prompt_fn
    if bus_publish_fn is not None:
        _STATE["bus_publish_fn"] = bus_publish_fn
    if bus_publish_sync_fn is not None:
        _STATE["bus_publish_sync_fn"] = bus_publish_sync_fn
    if route_conclusion_fn is not None:
        _STATE["route_conclusion_fn"] = route_conclusion_fn
    if signal_gateway is not None:
        _STATE["signal_gateway"] = signal_gateway
    if loop_schedule_fn is not None:
        _STATE["loop_schedule_fn"] = loop_schedule_fn
    if session_repo_lookup_fn is not None:
        _STATE["session_repo_lookup_fn"] = session_repo_lookup_fn
    # f14 SB4c / E56 O3：（重）初始化并发预算——进程启动一次（无在飞空缺），测试隔离重建。
    reset_spawn_budget(spawn_limits)


def _ensure_ready() -> bool:
    """惰性接线：注入 U1 ledger、注册 U2 投影器。失败降级（返回 False，下次重试）。"""
    if _STATE.get("ready"):
        return True
    with _INIT_LOCK:
        if _STATE.get("ready"):
            return True
        try:
            _init_governance()
            _STATE["ready"] = True
            return True
        except Exception as exc:  # noqa: BLE001 —— 治理初始化失败不阻断对话
            logger.warning(
                "[WARN] 治理消费者初始化失败（本次跳过，下次重试）: %s: %s",
                type(exc).__name__,
                exc,
            )
            return False


def _init_governance() -> None:
    """执行接线：U1 ledger 注入 + U2 投影器注册 + U3 控制面接线（幂等）。"""
    from 模块2_状态投影引擎 import (
        StateProjectionProjector,
        register_projector,
        set_ledger,
    )

    ledger = _STATE.get("ledger")
    if ledger is None:
        from 模块1_治理事件日志 import u1_governance_ledger

        ledger = u1_governance_ledger
        _STATE["ledger"] = ledger
    set_ledger(ledger)
    try:
        register_projector(StateProjectionProjector("state-projection"))
    except Exception:  # noqa: BLE001 —— 重名注册 = 已接线，幂等跳过
        pass
    # T-09（2026-08-27 时序故障注入测试族）：桥接重启后从 U1 账本冷重建投影——
    # 注册表投影是进程级内存，不冷重建则 query_current_cross_section 静默返回
    # 空断面，与 U1 账本/锚点分叉。重建失败不阻断接线：断面保持空且经
    # u2.last_rebuild_status() 显式标记「未重建」（可查询、可告警，非静默）。
    try:
        from 模块2_状态投影引擎 import u2_state_projection as _u2_projection

        if not _u2_projection.rebuild_projections_from_ledger():
            logger.warning(
                "[WARN] 投影冷重建未完成（断面显式标记「未重建」）: %s",
                _u2_projection.last_rebuild_status().get("detail"),
            )
    except Exception as exc:  # noqa: BLE001 —— 重建失败不阻断治理接线
        logger.warning(
            "[WARN] 投影冷重建异常（降级，断面标记「未重建」）: %s: %s",
            type(exc).__name__, exc,
        )
    # S3a Task 3（EC-7 请示闸门）：接线 U3 控制面——注入 ledger + 安装 A3 默认声明，
    # 使桥接对 permission.v2.asked 求值时能产出 ask（声明 effect=ask / E4 升级）。
    # 编排层允许 import 模块3（模块3 自身仍禁止跨模块导入）；接线失败仅告警降级。
    try:
        from 模块3_控制面闸门 import a3_declaration as a3_decl

        a3_decl.set_ledger(ledger)
        a3_decl.install_default_declarations()
        logger.info("[INFO] U3 控制面已接线：ledger 注入 + A3 默认声明安装")
    except Exception as exc:  # noqa: BLE001 —— U3 接线失败不阻断对话
        logger.warning("[WARN] U3 控制面接线失败（EC-7 请示降级跳过）: %s: %s",
                       type(exc).__name__, exc)
    logger.info("[INFO] 治理消费者已接线：ledger=%s anchors_dir=%s stage=%s",
                type(ledger).__name__,
                _STATE.get("anchors_dir") or ("<auto:%s>" % DEFAULT_ANCHORS_DIR),
                _STATE["stage_id"])


# ---- B2 检测 + 锚点写入 + B8 升级 -------------------------------------------------


def _safe_ref(checkpoint_ref: str) -> str:
    """checkpoint_ref -> Windows 安全文件名（":" 等非法字符替换为 "_"）。"""
    return re.sub(r'[\\/:*?"<>|]', "_", checkpoint_ref)


# ---- 锚点目录解析（WP-C 2026-12-14：按事件会话工程仓 -> .eureka/.anchors/state/） ----


def _anchors_dir_for_repo(repo_root: str) -> str:
    """工程仓根 → 状态锚点目录（`.eureka/.anchors/state/`）。"""
    return os.path.join(os.path.abspath(str(repo_root)), ".eureka", ".anchors", "state")


def _extract_repo_root(payload: Any) -> str:
    """从会话/事件 JSON 提取工作目录（repo_root / workspace_root / directory / metadata）。"""
    if not isinstance(payload, dict):
        return ""
    for key in ("repo_root", "workspace_root", "directory"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    for key in ("metadata", "info", "data"):
        value = payload.get(key)
        if isinstance(value, dict):
            found = _extract_repo_root(value)
            if found:
                return found
    return ""


def _remember_session_repo_root(session_id: str, repo_root: str) -> None:
    if not session_id or not repo_root:
        return
    sid = str(session_id).strip()
    root = str(repo_root).strip()
    if not sid or not root or not os.path.isabs(root):
        return
    if sid not in _SESSION_REPO_ROOTS and len(_SESSION_REPO_ROOTS) >= _SESSION_REPO_ROOTS_CAP:
        try:
            _SESSION_REPO_ROOTS.pop(next(iter(_SESSION_REPO_ROOTS)))
        except Exception:  # noqa: BLE001 —— 缓存淘汰失败不影响解析
            pass
    _SESSION_REPO_ROOTS[sid] = root


def _observe_session_repo_root(event: Dict[str, Any]) -> None:
    """从核事件（session.created / session.updated 等）缓存会话工程仓根。"""
    if not isinstance(event, dict):
        return
    etype = str(event.get("type") or "")
    if not etype.startswith("session."):
        return
    data = event.get("data") if isinstance(event.get("data"), dict) else {}
    info = data.get("info") if isinstance(data.get("info"), dict) else {}
    sid = ""
    for container in (data, info, event):
        if not isinstance(container, dict):
            continue
        for key in ("session_id", "sessionID", "aggregate_id", "aggregateId", "id"):
            value = container.get(key)
            if isinstance(value, str) and value.strip():
                sid = value.strip()
                break
        if sid:
            break
    root = (_extract_repo_root(data) or _extract_repo_root(info)
            or _extract_repo_root(event))
    if sid and root:
        _remember_session_repo_root(sid, root)


def _session_ids_for_event(gov_event: Dict[str, Any]) -> List[str]:
    """从治理事件提取候选会话 id（parent_session_id / session_id / submission.session_id）。"""
    ids: List[str] = []
    if not isinstance(gov_event, dict):
        return ids
    for key in ("parent_session_id", "session_id"):
        value = gov_event.get(key)
        if value and str(value) not in ids:
            ids.append(str(value))
    submission = gov_event.get("submission")
    if isinstance(submission, dict):
        value = submission.get("session_id")
        if value and str(value) not in ids:
            ids.append(str(value))
    return ids


def _kernel_session_repo_root_sync(session_id: str) -> str:
    """同步查询核 `GET /session/{id}` 的 repo_root（metadata.workspace_root 等）。

    失败/超时/形状不符一律返回空串（不阻断治理链，由调用方回退安全目录）。
    """
    try:
        try:
            from . import u0_kernel_adapter as _ka
        except ImportError:
            import u0_kernel_adapter as _ka  # type: ignore
        base = str(_ka._active_base_url() or "").rstrip("/")
    except Exception:  # noqa: BLE001 —— 核地址不可解析 → 不查询
        return ""
    if not base or not session_id:
        return ""
    url = "%s/session/%s" % (base, urllib.parse.quote(str(session_id), safe=""))
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
        with opener.open(urllib.request.Request(url, method="GET"), timeout=2.0) as resp:
            raw = resp.read()
        payload = json.loads(raw.decode("utf-8", "replace")) if raw else None
    except Exception as exc:  # noqa: BLE001 —— 查询失败不阻断，回退缓存/安全目录
        logger.debug("[DBG] 查询会话 repo_root 失败（%s）: %s: %s",
                     session_id, type(exc).__name__, exc)
        return ""
    root = _extract_repo_root(payload)
    if root:
        _remember_session_repo_root(session_id, root)
    return root


def _repo_root_for_event(gov_event: Dict[str, Any]) -> str:
    """解析治理事件对应会话的工程仓根（显式字段 > 注入 lookup > 核查询 > 事件缓存）。"""
    if not isinstance(gov_event, dict):
        return ""
    for key in ("workspace_root", "repo_root"):
        value = gov_event.get(key)
        if isinstance(value, str) and value.strip() and os.path.isabs(value.strip()):
            return value.strip()
    submission = gov_event.get("submission")
    if isinstance(submission, dict):
        for key in ("workspace_root", "repo_root"):
            value = submission.get(key)
            if isinstance(value, str) and value.strip() and os.path.isabs(value.strip()):
                return value.strip()
    lookup = _STATE.get("session_repo_lookup_fn")
    for session_id in _session_ids_for_event(gov_event):
        if callable(lookup):
            try:
                root = lookup(session_id)
            except Exception as exc:  # noqa: BLE001 —— 注入 lookup 失败降级缓存
                logger.debug("[DBG] session_repo_lookup_fn 失败（%s）: %s: %s",
                             session_id, type(exc).__name__, exc)
                root = ""
            if isinstance(root, str) and root.strip() and os.path.isabs(root.strip()):
                root = root.strip()
                _remember_session_repo_root(session_id, root)
                return root
        else:
            root = _kernel_session_repo_root_sync(session_id)
            if root:
                return root
        cached = _SESSION_REPO_ROOTS.get(session_id)
        if cached:
            return cached
    return ""


def _resolve_anchors_dir(gov_event: Optional[Dict[str, Any]] = None) -> str:
    """写入点统一锚点目录解析：显式配置优先，否则按事件会话工程仓；无会话安全回退。"""
    explicit = _STATE.get("anchors_dir")
    if explicit:
        return str(explicit)
    repo_root = _repo_root_for_event(gov_event or {})
    if repo_root:
        return _anchors_dir_for_repo(repo_root)
    return DEFAULT_ANCHORS_DIR


def _known_anchors_dirs() -> List[str]:
    """B7 读取面：显式目录，或默认安全目录 + 已缓存会话工程仓锚点目录（去重）。"""
    explicit = _STATE.get("anchors_dir")
    if explicit:
        return [str(explicit)]
    dirs: List[str] = [DEFAULT_ANCHORS_DIR]
    for root in list(_SESSION_REPO_ROOTS.values()):
        candidate = _anchors_dir_for_repo(root)
        if candidate not in dirs:
            dirs.append(candidate)
    return dirs


def _write_checkpoint_anchor(event: Dict[str, Any]) -> None:
    """锚点写入（Homura 语义，确定性代码）。

    写前判定（分级锚点闸门，2026-10-19）：对齐现状（T0）直接建立锚点；
    声明级（T1）需同源治理支撑，缺则升级（escalate）；关键级（T2：AGENTS.md /
    public 契约 / 支线级·阶段级整体闭合）必人类支撑；解离（无支撑撤销已闭合）
    deny。仅 ``exit=="allow"`` 才写，其余显式 WARNING 拒绝（不静默放行）。
    写入前 B5 校验三段交接，不完整落 U1。
    """
    ref = event["checkpoint_ref"]
    status = event["closure_status"]

    # 写前判定（分级锚点闸门，2026-10-19 人类裁定 EC-7 ④）：
    # 对齐现状 → allow；声明级按需支撑（缺则 escalate）；关键级必人类；解离 → deny。
    # 三值出口消费：仅 exit=="allow" 才写；deny/escalate 均拒绝写入（不静默放行）。
    from 模块2_状态投影引擎 import produce_write_before_decision

    try:
        decision = produce_write_before_decision(ref, status)
    except Exception as exc:  # noqa: BLE001 —— ledger 未注入等：保持旧保守语义
        if status == "已闭合":
            logger.warning(
                "[WARN] 拒绝写锚点：%s 声称'已闭合'但写前判定不可用（%s: %s）",
                ref,
                type(exc).__name__,
                exc,
            )
            return
        decision = None
    if decision is not None:
        gate_exit = str(
            decision.get("exit")
            or ("allow" if decision.get("supported") else "deny")
        )
        if gate_exit != "allow":
            logger.warning(
                "[WARN] 拒绝写锚点（exit=%s, tier=%s, must_human=%s）：%s 声称 %r —— %s",
                gate_exit,
                decision.get("tier"),
                decision.get("must_human"),
                ref,
                status,
                decision.get("rationale", ""),
            )
            return

    # 三段交接 v2.0.0（复用 B1 _build_handover 推导：16 字段完整锚点 + MD5 内容指纹）
    from 模块2_状态投影引擎 import StateProjectionProjector

    handover = StateProjectionProjector._build_handover(event)
    from 模块2_状态投影引擎 import log_handover_incomplete, validate_handover_sections

    validation = validate_handover_sections(handover)
    if not validation["valid"]:
        log_handover_incomplete(ref, validation)

    payload = {
        "id": ref,
        "status": status,
        "evidence_ref": event.get("id", ""),
        "handover_sections": handover,
        "updated_at": datetime.now().astimezone().isoformat(),
    }
    anchors_dir = _resolve_anchors_dir(event)
    os.makedirs(anchors_dir, exist_ok=True)
    path = os.path.join(anchors_dir, _safe_ref(ref) + ".json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)
    logger.info("[INFO] checkpoint 锚点已写入：%s（状态=%s）", path, status)


def _homura_write_prompt(gov_event: Dict[str, Any]) -> str:
    """构造 Homura 写锚点指令（checkpoint 信息 + 三段交接 v2.0.0 JSON 模板，Homura 原样写入）。"""
    ref = gov_event["checkpoint_ref"]
    status = gov_event["closure_status"]
    path = os.path.join(_resolve_anchors_dir(gov_event), _safe_ref(ref) + ".json")
    from 模块2_状态投影引擎 import StateProjectionProjector

    handover = StateProjectionProjector._build_handover(gov_event)
    payload = {
        "id": ref,
        "status": status,
        "evidence_ref": gov_event.get("id", ""),
        "handover_sections": handover,
        "updated_at": datetime.now().astimezone().isoformat(),
    }
    return (
        f"请执行状态锚点写入。\n"
        f"- checkpoint_ref: {ref}\n"
        f"- closure_status: {status}（三值闭合态，取自治理事件/批准信封，不得自改）\n"
        f"- 工程过程: {gov_event.get('rationale', '')}\n"
        f"- 最终结果: {gov_event.get('decision', '')}\n"
        f"用 Write 工具把以下 JSON 原样写入文件：{path}\n"
        f"```json\n{json.dumps(payload, ensure_ascii=False, indent=2)}\n```\n"
        "只允许写目标工程仓 .eureka/.anchors/state/ 目录下的该锚点文件"
        "（即上述路径），禁止修改其他任何文件。完成后回复'锚点已写入'。"
    )


def _submission_parent_session_id(payload: Dict[str, Any]) -> str:
    """从 Madoka 快照读取上交的发起核会话；未登记的测试/锚点路径返回空值。"""
    submission_id = str(payload.get("submission_id") or "")
    if not submission_id:
        return ""
    try:
        snapshot = _submission_store().snapshot(submission_id)
    except Exception:
        return ""
    return str(snapshot.get("session_id") or "")


def _parent_session_id(gov_event: Dict[str, Any]) -> str:
    """读取治理事件的发起核会话；无归属 checkpoint 保持无父会话。"""
    explicit = gov_event.get("parent_session_id")
    if explicit:
        return str(explicit)
    submission = gov_event.get("submission") or {}
    return str(submission.get("session_id") or "")


async def _publish_subagent_event(session_id: str, event: Dict[str, Any]) -> None:
    """经 bus_publish_fn 向外发布带父子归属的 subagent 事件。

    未绑定回调或发布失败时静默降级，绝不阻断治理执行链路。

    P1-1（2026-09-01 事件归属寻址，变更文档 20260901_模块0_P1事件归属寻址.md）：
    session_id 非空（有父归属）时注入 ``sessionID`` 键（=父核会话 id，已有
    parentSessionId 复制为 sessionID），使客户端 GlobalEventStream.dispatch 从
    广播退化为定向分发——缺键即广播是 F-Q 双注册（多父各具现一次）的根因。
    session_id 为空（S2-b 无归属展示事件）不注入，保持显式广播语义；缺键事件
    在消费侧按 P1-4「透传 fail-open、具现 fail-closed」处理。
    """
    if session_id:
        event.setdefault("sessionID", session_id)
    # probe-20260914: 临时探针（纯打印，查完即整块删除；见 20260914_模块0_治理子会话不显现排查.md §3.1 P3）
    logger.info(
        "[probe] subagent publish: type=%s ref=%s sessionID=%s parentSessionId=%s",
        event.get("type"), event.get("ref"), event.get("sessionID"), event.get("parentSessionId"),
    )
    publish = _STATE.get("bus_publish_fn")
    if publish is None:
        return
    try:
        await publish(session_id, event)
    except Exception as exc:  # noqa: BLE001 —— 事件发布失败不影响锚点写入链路
        logger.warning(
            "[WARN] subagent 事件发布失败（降级跳过）: %s: %s", type(exc).__name__, exc
        )


def _publish_subagent_event_sync(session_id: str, event: Dict[str, Any]) -> None:
    """F05-D10（2026-11-08）：_publish_subagent_event 的**同步**变体。

    与 async 版同构（sessionID 定向注入 + probe + 失败降级），但直接调用
    ``bus_publish_sync_fn``（桥侧 = ``_sse_bus_publish_sync``，全同步帧写出，微秒级），
    使调用发生在 ``feed_kernel_event`` 的同一调用栈内、先于后续 settle 事件入流。
    仅用于必须保证时序的 E28 归属补发路径；未绑定同步发布回调时由调用方回退异步发布。
    """
    if session_id:
        event.setdefault("sessionID", session_id)
    logger.info(
        "[probe] subagent publish(sync): type=%s ref=%s sessionID=%s parentSessionId=%s",
        event.get("type"), event.get("ref"), event.get("sessionID"), event.get("parentSessionId"),
    )
    publish = _STATE.get("bus_publish_sync_fn")
    if publish is None:
        return
    try:
        publish(session_id, event)
    except Exception as exc:  # noqa: BLE001 —— 同步发布失败不影响锚点写入链路
        logger.warning(
            "[WARN] subagent 事件同步发布失败（降级跳过）: %s: %s", type(exc).__name__, exc
        )


def _backfill_ownership_publish(
    pending_ref: str,
    pending_entry: Dict[str, Any],
    owner_session_id: str,
) -> None:
    """E28（2026-09-29）：B2 信号到达时对已发布的缺键 ref 补发带归属事件副本。

    场景（取证 evidence/T9N/e28/recon_three_state.json B 态）：agent 先于 B2 信号
    上报（request_checkpoint_anchor 无 pending 条目分支）→ _spawn_homura 以空归属
    发布 subagent-start/finish → 主进程消费侧 P1-4 缺键 fail-closed 丢弃 →
    「锚点在、委派全 UI 不可见」。B2 源核事件携带真实归属（A2 同源取法），此处
    补发带归属副本使委派具现可见——归属来自源核事件（真实归属非伪造），与
    A2/未闭合项 #1 同一「不伪造 id」纪律，仅把补全时机提前到已发布事件的补发。

    防双条目（三端，变更档 §2.2）：
    1. 复用原发布**同一核 child id**（pending_entry["child_session_id"]，由
       _spawn_homura 发布 start 后回填）→ 消费侧 registerChildSession 按
       agent_session_id 幂等（命中 kernel-mirror 残留行则补锚+正名，命中已具现
       行则返回既有 id，均不双行）；
    2. 渲染层 handleSubagentStart 按 ref 幂等（原 P1-4 丢弃发生在主进程，渲染层
       从未建块，补发 start 是首建；重复到达按 ref 拦截）；
    3. 桥侧 ownership_republished 标志由调用方置位，保证同回合恰一次。

    无核 child id 时不发布（fail-closed，调用方已过滤，此处再防一层）——无幂等
    锚点的补发会在消费侧制造无法去重的新实体。
    """
    child_id = str(pending_entry.get("child_session_id") or "")
    if not child_id:
        return
    source = pending_entry.get("event") or {}

    start_event: Dict[str, Any] = {
        "type": "subagent-start",
        "subagent": {"name": "Homura", "kind": "governance"},
        "ref": pending_ref,
        "childSessionId": child_id,
        "parentSessionId": owner_session_id,
        "task": "写治理锚点: %s" % pending_ref,
    }
    finish_event: Dict[str, Any] = {
        "type": "subagent-finish",
        "ref": pending_ref,
        "anchorPath": os.path.join(
            _resolve_anchors_dir(source),
            _safe_ref(pending_ref) + ".json",
        ),
        "status": str(source.get("closure_status") or "当前不可判定"),
        "decision": str(source.get("decision") or ""),
        # A2（2026-09-14）：与 subagent-start 对称携带 parentSessionId，
        # _publish_subagent_event 再复制为 sessionID（P1-1 定向分发）。
        "parentSessionId": owner_session_id,
    }

    logger.info(
        "[INFO] E28 归属补发：%s（child=%s, owner=%s）——原缺键发布已被消费侧 P1-4 丢弃，补发带归属副本",
        pending_ref, child_id, owner_session_id,
    )

    # F05-D10（2026-11-08，B03-D10 产品红根因）：补发必须**先于**后续 settle 事件写入
    # SSE 流——桥侧旧实现经 create_task 把发布推迟到下一 loop tick，补发 subagent-start
    # 常晚于同一回合的 text.ended→step.ended，消费侧 turn 已 settle ⇒ DROPPED(settled)
    # / relay SKIPPED(active-turn) ⇒ registerChildSession 未调用 ⇒ 委派区「暂无委派」+
    # DB 孩子未挂父。绑定了同步发布回调时，在此调用栈内同步写帧（微秒级，先于下一次
    # feed_kernel_event）。
    if _STATE.get("bus_publish_sync_fn") is not None:
        _publish_subagent_event_sync(owner_session_id, start_event)
        _publish_subagent_event_sync(owner_session_id, finish_event)
        return

    async def _run() -> None:
        await _publish_subagent_event(owner_session_id, start_event)
        await _publish_subagent_event(owner_session_id, finish_event)

    try:
        asyncio.get_running_loop().create_task(_run())
    except RuntimeError:
        asyncio.run(_run())


async def _spawn_homura(gov_event: Dict[str, Any]) -> None:
    """拉起核内 Homura subagent 写锚点（Homura 语义：独立 agent + .anchors/** 写权）。

    架构修复（2026-08-11）：**不显式传 model**——实测 dist 内核对 subagent 会话
    显式传 Model.Ref（deepseek/deepseek-v4-flash）报 ModelUnavailableError
    （step 从不启动，锚点永不写），不带 model 时内核走全局默认（config.model 同为
    该模型）反而正常执行。故移除 get_default_model() 显式传参。
    spawn + prompt 均异步；Homura 在核内执行（edit .anchors/** allow 放行写锚点）。
    拉起失败（核不识别 homura / 网络错 / 模型不可用）→ 降级直接写锚点。

    S2-b 委派显式展示：spawn 成功 -> 注入 subagent-start（人类可见"Homura 被拉起"）；
    prompt 投递成功（Homura 收到写锚点指令并执行）-> 注入 subagent-finish。桥接无
    Homura 完成回调，prompt 成功即"完成委派"的最近似判定点；Homura 拉起失败路径
    不发布任何 subagent 事件（Homura 未存在，避免误导）。
    """
    from 模块0_核适配层.u0_kernel_adapter import (
        send_prompt,
        spawn_subagent,
    )

    spawn = _STATE.get("spawn_fn") or spawn_subagent
    prompt_fn = _STATE.get("send_prompt_fn") or send_prompt
    parent_session_id = _parent_session_id(gov_event)
    submission_id = str((gov_event.get("submission") or {}).get("submission_id") or "")
    _ref_key = submission_id or str(gov_event.get("checkpoint_ref") or "")
    # f14 SB4c / E56 O3：真实 spawn 前置并发准入——超 maxParallelPerBatch/Global ⇒
    # ConcurrencyLimitError fail-loud（在 try 之外：不由失败降级路径吞掉，不静默放行）。
    # f14 SB4d / O-SB4c-1：拒绝 ⇒ 先收口该 submission 事务为失败终态（消除悬挂），再上抛。
    try:
        spawn_token = _admit_spawn(parent_session_id, kind="homura", ref=_ref_key)
    except _batch.ConcurrencyLimitError as _rej:
        _on_spawn_rejected("Homura", submission_id, _rej)
        if not submission_id:
            # 非 submission 路径：无事务，按既有失败分支降级直接写锚点（治理不阻断）。
            _write_checkpoint_anchor(gov_event)
        raise
    try:
        spawn_config: Dict[str, Any] = {"id": "Homura"}
        if parent_session_id:
            spawn_config["parentID"] = parent_session_id
        handle = await spawn(spawn_config)
        _bind_spawn_child(spawn_token, handle.session_id)
        ref = submission_id or gov_event["checkpoint_ref"]
        if submission_id:
            snapshot = _submission_store().dispatch_started(
                submission_id, "Homura", handle.session_id,
                _capture_execution_baseline(gov_event["submission"], session_id=parent_session_id)
            )
            _mirror_submission_event(snapshot, "dispatch")
        await _publish_subagent_event(parent_session_id, {
            "type": "subagent-start",
            "subagent": {"name": "Homura", "kind": "governance"},
            "ref": ref,
            "childSessionId": handle.session_id,
            "parentSessionId": parent_session_id or None,
            "task": "写治理锚点: %s" % gov_event["checkpoint_ref"],
        })
        # E28（2026-09-29，变更文档 20260929_模块0_E28委派归属键补发修复.md §2.3 P0-1）：
        # 非 submission 路径发布 start 后，把核 child id 回填 pending 条目——
        # 供 B2 信号到达时对缺键发布补发带归属副本（_backfill_ownership_publish
        # 复用**同一核 child id**，使消费侧 registerChildSession 按 agent_session_id
        # 幂等/补锚（SessionService P0-2 + D1 子件③愈合）命中同一行，防双条目）。
        if not submission_id:
            _e28_entry = _PENDING_ANCHORS.get(gov_event["checkpoint_ref"])
            if _e28_entry is not None:
                _e28_entry["child_session_id"] = handle.session_id
        # 必须显式传 agent：POST /session 的 agent 只记在会话元数据上，
        # prompt_async 不带 agent 时核按默认 build（mode=primary）处理，
        # Homura 的治理人设/permission 全部失效（2026-08-20 Case6-04 实锤：
        # 子会话以 build 身份把写锚点指令误当成需再上交的治理请求，套娃
        # 产生第二条 submission，目标文件未写 → execution_failed）。
        await prompt_fn(handle.session_id, _homura_write_prompt(gov_event), agent="Homura")
        if submission_id:
            snapshot = _submission_store().execution_started(submission_id)
            _mirror_submission_event(snapshot, "execution_started")
            _schedule_terminal_observation(submission_id, handle.session_id)
        else:
            await _publish_subagent_event(parent_session_id, {
                "type": "subagent-finish",
                "ref": gov_event["checkpoint_ref"],
                "anchorPath": os.path.join(
                    _resolve_anchors_dir(gov_event),
                    _safe_ref(gov_event["checkpoint_ref"]) + ".json",
                ),
                "status": gov_event["closure_status"],
                "decision": gov_event.get("decision", ""),
                # A2（2026-09-14）：与 subagent-start 对称携带 parentSessionId
                # （此前 finish 无该键，start 有——归属语义不对称；P1-1 约定
                # parentSessionId/sessionID 同值，_publish_subagent_event 再复制
                # 为 sessionID）。
                "parentSessionId": parent_session_id or None,
            })
            # f14 SB4c / E56 O3：非 submission 路径无事务终态回执 → 本路径即终态，释放并发槽。
            _release_spawn_token(spawn_token)
        logger.info("[INFO] Homura 已拉起写锚点：%s（session=%s, model=默认）",
                    gov_event["checkpoint_ref"], handle.session_id)
    except Exception as exc:  # noqa: BLE001 —— Homura 故障降级直接写，不阻断治理链
        # f14 SB4c / E56 O3：拉起失败（含后续步骤失败）→ 释放并发槽，防永久饥饿。
        _release_spawn_token(spawn_token)
        logger.warning(
            "[WARN] Homura 拉起失败，降级直接写锚点: %s: %s（%s）",
            type(exc).__name__, exc, gov_event["checkpoint_ref"],
        )
        # G-21 · C1（2026-11-19）：spawn 抛错若发生在 dispatch_started 之前，事务停在
        # decision_approved，直接 report_execution(False) 会被迁移表拒绝并再被
        # `except: pass` 吞掉——复用未派生哨兵先落 dispatch_started，再失败回执。
        # 非 submission 路径（submission_id 空）由哨兵安全返回，不阻断下方降级直写。
        _settle_spawn_rejected(
            str((gov_event.get("submission") or {}).get("submission_id") or ""),
            "Homura",
            "Homura 拉起失败: %s: %s" % (type(exc).__name__, exc),
            child_prefix=_SPAWN_FAILED_CHILD_PREFIX,
        )
        _write_checkpoint_anchor(gov_event)


def _dispatch_async_spawn(coro: Any) -> None:
    """后台调度一个真实 spawn 协程（f14 SB4c / E56 O3）。

    并发预算超限（ConcurrencyLimitError）必须 **fail-loud**：显式 ERROR 记录，
    不静默放行、不静默丢弃（避免 create_task 的"未取回异常"静默消失）。
    """
    async def _runner() -> None:
        try:
            await coro
        except _batch.ConcurrencyLimitError as exc:
            logger.error(
                "[ERROR] 子会话并发预算超限，拒绝拉起（fail-loud，未静默放行/丢弃）: %s", exc,
            )

    try:
        asyncio.get_running_loop().create_task(_runner())
    except RuntimeError:
        asyncio.run(_runner())


def _dispatch_homura(gov_event: Dict[str, Any]) -> None:
    """按 homura_mode 分派锚点写入：real = 拉起 Homura subagent；direct = 直接写。

    在运行 event loop 内用 create_task 后台执行（不阻塞 SSE 事件流转发）；
    无 running loop（独立调用/测试）时同步执行。
    """
    if _STATE["homura_mode"] == "direct":
        _write_checkpoint_anchor(gov_event)
        return
    _dispatch_async_spawn(_spawn_homura(gov_event))


# ---- 治理上交批准后的 Geass 执行链 ------------------------------------------------
# submit_governance 的人类批准只会直调 Geass；不会回写 permission reply，也不会向
# 主线程授予保护路径写权。Geass 拉起复用 _spawn_homura 的调度与事件发布模式。


def _file_baseline(path: str) -> Dict[str, Any]:
    """读取受控目标的存在性与 MD5，供子会话完成后的确定性比对。"""
    try:
        with open(path, "rb") as handle:
            return {"exists": True, "md5": hashlib.md5(handle.read()).hexdigest()}
    except OSError:
        return {"exists": False, "md5": ""}


def _capture_execution_baseline(payload: Dict[str, Any],
                                session_id: str = "") -> Dict[str, Any]:
    target = str(payload.get("target") or "")
    if payload.get("submission_type") == "anchor":
        resolved_session = (session_id
                            or str(payload.get("session_id") or "")
                            or str(payload.get("parent_session_id") or "")
                            or _submission_parent_session_id(payload))
        anchors_dir = _resolve_anchors_dir({
            "parent_session_id": resolved_session,
            "submission": payload,
        })
        target = os.path.join(anchors_dir, _safe_ref(target) + ".json")
    elif target and not os.path.isabs(target):
        # contract target 是相对工程根的核工作区路径；bridge 进程 cwd 是 modules/，
        # 必须锚定到工程根才能读回 Geass 实际写入的位置。
        target = os.path.join(_PROJECT_ROOT, target)
    return {"target": target, **_file_baseline(target)}


def _validate_execution_effect(snapshot: Dict[str, Any]) -> tuple[bool, List[str], str]:
    """从持久目标重新读取并验证 S3a 可确定的写入效果。"""
    payload = snapshot["payload"]
    dispatch = snapshot.get("dispatch") or {}
    baseline = dispatch.get("baseline") or {}
    target = str(baseline.get("target") or "")
    actual = _file_baseline(target)
    if not actual["exists"]:
        return False, [], "目标文件不存在：%s" % target
    if actual["md5"] == baseline.get("md5") and baseline.get("exists"):
        return False, [], "目标文件指纹未变化：%s" % target
    if payload.get("submission_type") == "contract":
        try:
            with open(target, encoding="utf-8") as handle:
                json.load(handle)
        except (OSError, json.JSONDecodeError) as exc:
            return False, [], "contract 目标不是合法 JSON：%s" % exc
    else:
        try:
            with open(target, encoding="utf-8") as handle:
                anchor = json.load(handle)
            handover = anchor.get("handover_sections") if isinstance(anchor, dict) else None
            from 模块2_状态投影引擎 import validate_handover_sections

            validation = validate_handover_sections(handover, strict_schema=True)
            if not validation["valid"]:
                return False, [], "anchor 三段交接结构不合规：%s" % validation["errors"]
        except (OSError, json.JSONDecodeError) as exc:
            return False, [], "anchor 读取或结构校验失败：%s" % exc
    return True, ["path:%s" % target, "md5:%s" % actual["md5"]], ""


def _geass_write_prompt(gov_event: Dict[str, Any]) -> str:
    """构造 Geass 执行契约写入指令（EC-7 已批准 → 接管写入，不重复弹卡）。

    S3a 修复（2026-08-14）：读上交信封 `gov_event["submission"]` 的完整变更内容
    （what/why/excluded_alternatives + contract 分类 payload）注入 prompt。此前只传
    action/resource/request_id，Geass 拿到任务后空转搜索「要改什么」（实测：双写 +
    Geass 空转根因）。上交链路（_dispatch_geass_for_submission）会携带 submission，
    permission 旧链路（无 submission）回退为仅 action/resource 的精简指令。
    """
    agent = str(gov_event.get("agent") or "Geass")
    action = str(gov_event.get("action") or "write")
    resource = str(gov_event.get("resource") or "")
    request_id = str(gov_event.get("request_id") or "")

    submission = gov_event.get("submission") or {}
    initiator = str(submission.get("initiator") or agent)
    submission_type = str(submission.get("submission_type") or "contract")
    what = str(submission.get("what") or "")
    why = str(submission.get("why") or "")
    excluded = submission.get("excluded_alternatives") or []
    contract = submission.get("contract") or {}
    semver = str(contract.get("semver") or "")
    impact = str(contract.get("impact") or "")
    changelog = str(contract.get("changelog") or "")

    lines = [
        "请执行已批准的契约写入。",
        f"- 写入动作: {action} {resource}",
        f"- 请求方: {initiator}（治理上交 {submission_type}）",
        f"- EC-7 人类裁决: allow（已批准，request_id={request_id}）",
    ]
    if what:
        lines.append(f"- 改了什么（what）: {what}")
    if why:
        lines.append(f"- 为什么（why）: {why}")
    lines.append(
        f"- 排除的替代方案: {', '.join(str(x) for x in excluded) if excluded else '（无）'}"
    )
    if semver:
        lines.append(f"- 语义版本推进（semver）: {semver}")
    if impact:
        lines.append(f"- 影响范围（impact）: {impact}")
    if changelog:
        lines.append(f"- CHANGELOG 登记（changelog）: {changelog}")
    lines += [
        "批准后接管写入：本写入已获人类批准，直接执行、无需再次请示；"
        "未获人类批准绝不写入。",
        "本次是 S3a 受控执行，不是契约审计或发布流程：只允许读取目标文件、"
        "仅按 what 修改目标文件、用 JSON 解析确认文件合法，然后立即结束。",
        "禁止读取或修改 public/**、CHANGELOG、.pyi、Madoka 编译产物、其他 schema 或目录；"
        "禁止 glob、grep、bash、webfetch，禁止扩展影响分析或版本/CHANGELOG 登记。",
        "若目标已满足 what，验证 JSON 合法后立即结束；不得为重复写入继续搜索或审计。",
        "只允许写已批准的目标文件；完成后仅回复'契约写入完成'。",
    ]
    return "\n".join(lines)


async def _spawn_geass(gov_event: Dict[str, Any]) -> None:
    """拉起核内 Geass subagent 执行已批准的契约写入（kind='authority' 委派展示）。

    复用 _spawn_homura 模式：spawn {"id": "Geass"}（不显式传 model，走内核全局
    默认——对齐 Homura 架构修复，dist 内核 subagent 显式传 model 报
    ModelUnavailableError）+ send_prompt（写契约指令）+ subagent-start/finish
    事件注入（subagent={name:'Geass', kind:'authority'}，S2-b L3 复用）。

    Geass 拉起或提示词投递失败时一律 fail closed：记录 U1 deny/未执行，
    不向主线程放行，也不把人类批准解释为主线程的写权限。
    """
    from 模块0_核适配层.u0_kernel_adapter import (
        send_prompt,
        spawn_subagent,
    )

    spawn = _STATE.get("spawn_fn") or spawn_subagent
    prompt_fn = _STATE.get("send_prompt_fn") or send_prompt
    ref = str(gov_event.get("request_id") or gov_event.get("checkpoint_ref") or "")
    parent_session_id = _parent_session_id(gov_event)
    submission_id = str((gov_event.get("submission") or {}).get("submission_id") or "")
    # f14 SB4c / E56 O3：真实 spawn 前置并发准入（fail-loud，不静默放行/丢弃）。
    # f14 SB4d / O-SB4c-1：拒绝 ⇒ 先收口该 submission 事务为失败终态（消除悬挂），再上抛。
    try:
        spawn_token = _admit_spawn(parent_session_id, kind="geass", ref=ref)
    except _batch.ConcurrencyLimitError as _rej:
        _on_spawn_rejected("Geass", submission_id, _rej)
        raise
    try:
        spawn_config: Dict[str, Any] = {"id": "Geass"}
        if parent_session_id:
            spawn_config["parentID"] = parent_session_id
        handle = await spawn(spawn_config)
        _bind_spawn_child(spawn_token, handle.session_id)
        snapshot = _submission_store().dispatch_started(
            ref, "Geass", handle.session_id,
            _capture_execution_baseline(gov_event["submission"], session_id=parent_session_id)
        )
        _mirror_submission_event(snapshot, "dispatch")
        await _publish_subagent_event(parent_session_id, {
            "type": "subagent-start",
            "subagent": {"name": "Geass", "kind": "authority"},
            "ref": ref,
            "childSessionId": handle.session_id,
            "parentSessionId": parent_session_id or None,
            "task": "执行已批准的契约写入: %s" % (gov_event.get("resource") or ""),
        })
        # 同 Homura：必须显式传 agent="Geass"，否则按默认 build 处理，
        # Geass 的治理人设/permission 失效。
        await prompt_fn(handle.session_id, _geass_write_prompt(gov_event), agent="Geass")
        snapshot = _submission_store().execution_started(ref)
        _mirror_submission_event(snapshot, "execution_started")
        _schedule_terminal_observation(ref, handle.session_id)
        logger.info(
            "[INFO] Geass 已接收执行任务，等待真实执行回执：%s（session=%s）",
            gov_event.get("resource"), handle.session_id,
        )
    except Exception as exc:  # noqa: BLE001 —— Geass 故障必须 fail closed
        # f14 SB4c / E56 O3：拉起（或后续步骤）失败 → 释放并发槽，防永久饥饿。
        _release_spawn_token(spawn_token)
        logger.warning(
            "[WARN] Geass 拉起失败，受保护写入未执行并保持 deny: %s: %s（%s）",
            type(exc).__name__, exc, gov_event.get("resource"),
        )
        # G-21 · C1（2026-11-19）：同 Homura/GN-004——spawn 抛错于 dispatch_started 之前时
        # 事务停在 decision_approved；复用未派生哨兵取得合法 execution_failed 出口
        # （Geass 仍 fail closed：下方 _log_geass_deny 留痕，不放行受保护写入）。
        _settle_spawn_rejected(
            ref,
            "Geass",
            "Geass 拉起失败: %s: %s" % (type(exc).__name__, exc),
            child_prefix=_SPAWN_FAILED_CHILD_PREFIX,
        )
        _log_geass_deny(gov_event, exc)


def _log_geass_deny(gov_event: Dict[str, Any], exc: Exception) -> None:
    """Geass 拉起失败：记录 deny/未执行，受保护写入保持 fail closed。"""
    ledger = _STATE.get("ledger")
    if ledger is None:
        return
    try:
        ledger.append({
            "event_type": "permission_裁决",
            "checkpoint_ref": str(
                gov_event.get("request_id") or gov_event.get("checkpoint_ref") or "geass-deny"
            ),
            "decision": "deny",
            "rationale": (
                f"Geass 拉起失败，受保护写入未执行并中止默认 deny："
                f"{type(exc).__name__}: {exc}"
            ),
            "source": "规则引擎",
            "closure_status": "已闭合",
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now().astimezone().isoformat(),
        })
    except Exception as exc2:  # noqa: BLE001 —— 留痕失败仅日志
        logger.warning("[WARN] Geass deny 留痕失败: %s: %s", type(exc2).__name__, exc2)


# ---- S3b Task 4：gn004 独立验证调度（同构 Geass/Homura，结论=信息回传） ------------


def _gn004_verification_prompt(gov_event: Dict[str, Any]) -> str:
    """构造 gn004 独立验证指令（无知之幕上下文：剥除发起方身份，仅留产出物/功能描述/证据引用）。

    S3b 无知之幕第三层：gn004 收到的指令上下文不得含 initiator/执行者标识/执行轨迹/
    交互历史，只保留产出物引用（target）、功能描述（what）、证据引用（evidence_refs）。
    完整去身份化组装由 U5 assemble_review_context 承接；此处按上交信封最小剥除身份字段，
    作为调度面可直接构造的上下文（不 import 模块5，保持编排层与 U5 解耦）。

    S3b 步骤④探针指令透传（2026-08-25）：probe_instructions（list[str]，可选）为
    给验证者的执行指令——gn004 在独立验证过程中应亲自执行的动作清单（如权限边界验证）。
    缺省时行为与现状一致（仅核验产出物，不执行额外动作）。
    """
    submission = gov_event.get("submission") or {}
    target = str(submission.get("target") or "")
    what = str(submission.get("what") or "")
    evidence_refs = submission.get("evidence_refs") or []
    probe_instructions = submission.get("probe_instructions") or []
    lines = [
        "请对以下产出物执行独立验证。",
        f"- 产出物引用: {target}",
        f"- 功能描述: {what}",
    ]
    if evidence_refs:
        lines.append(f"- 证据引用: {', '.join(str(x) for x in evidence_refs)}")
    if probe_instructions:
        lines.append("")
        lines.append("验证过程中请执行以下探针动作并如实记录结果（拒绝/放行均须记录）：")
        for i, action in enumerate(probe_instructions, 1):
            lines.append(f"{i}. {action}")
    lines += [
        "按你的系统提示词（本义提示词）独立验证后，产出四值结论（HARD_BLOCK/SOFT_BLOCK/警示放行/通过）",
        "及证据与影响项。完成后仅回复结论与依据。",
    ]
    return "\n".join(lines)


async def _spawn_gn004(gov_event: Dict[str, Any]) -> None:
    """拉起核内 gn004 subagent 执行独立验证（kind='independent' 委派展示）。

    同构 _spawn_homura / _spawn_geass：spawn 只传 {"id": "GN-004"}（不显式传 model，
    走内核全局默认——dist 内核 subagent 显式传 model 报 ModelUnavailableError）；
    send_prompt 必须显式带 agent="GN-004"（Case6-04 教训：不带则核按默认 build
    处理，GN-004 人设/permission 全失效）。

    六段链复用 SubmissionStore：dispatch_started → execution_started（终态由终态
    观察器/SSE 兜底写 execution_succeeded）。GN-004 的"执行效果"是产出结论（信息），
    不是文件写入，故 dispatch baseline 为空 dict。

    拉起失败降级登记：fail closed 记录 U1（无"受保护写入"语义，仅登记执行失败），
    不向主线程放行、不伪造结论。
    """
    from 模块0_核适配层.u0_kernel_adapter import (
        send_prompt,
        spawn_subagent,
    )

    spawn = _STATE.get("spawn_fn") or spawn_subagent
    prompt_fn = _STATE.get("send_prompt_fn") or send_prompt
    submission_id = str((gov_event.get("submission") or {}).get("submission_id") or "")
    ref = submission_id or str(gov_event.get("checkpoint_ref") or "")
    parent_session_id = _parent_session_id(gov_event)
    # f14 SB4c / E56 O3：真实 spawn 前置并发准入（fail-loud，不静默放行/丢弃）。
    # f14 SB4d / O-SB4c-1：拒绝 ⇒ 先收口该 submission 事务为失败终态（消除悬挂），再上抛。
    try:
        spawn_token = _admit_spawn(parent_session_id, kind="gn004", ref=ref)
    except _batch.ConcurrencyLimitError as _rej:
        _on_spawn_rejected("GN-004", submission_id, _rej)
        raise
    try:
        spawn_config: Dict[str, Any] = {"id": "GN-004"}
        if parent_session_id:
            spawn_config["parentID"] = parent_session_id
        handle = await spawn(spawn_config)
        _bind_spawn_child(spawn_token, handle.session_id)
        snapshot = _submission_store().dispatch_started(
            submission_id, "GN-004", handle.session_id, {}
        )
        _mirror_submission_event(snapshot, "dispatch")
        await _publish_subagent_event(parent_session_id, {
            "type": "subagent-start",
            "subagent": {"name": "GN-004", "kind": "independent"},
            "ref": ref,
            "childSessionId": handle.session_id,
            "parentSessionId": parent_session_id or None,
            "task": "独立验证: %s" % (str((gov_event.get("submission") or {}).get("target") or "")),
        })
        # 同 Homura/Geass：必须显式传 agent="GN-004"，否则按默认 build 处理，
        # GN-004 的治理人设/permission 失效。
        await prompt_fn(handle.session_id, _gn004_verification_prompt(gov_event), agent="GN-004")
        snapshot = _submission_store().execution_started(submission_id)
        _mirror_submission_event(snapshot, "execution_started")
        _schedule_terminal_observation(submission_id, handle.session_id)
        logger.info("[INFO] GN-004 已拉起执行独立验证：%s（session=%s, model=默认）",
                    ref, handle.session_id)
    except Exception as exc:  # noqa: BLE001 —— GN-004 拉起失败降级登记，不阻断
        # f14 SB4c / E56 O3：拉起（或后续步骤）失败 → 释放并发槽，防永久饥饿。
        _release_spawn_token(spawn_token)
        logger.warning(
            "[WARN] GN-004 拉起失败，登记执行失败: %s: %s（%s）",
            type(exc).__name__, exc, ref,
        )
        # G-21（2026-11-19）：spawn 失败（父会话离线 / 核不可达）时事务尚停
        # decision_approved，直接 report_execution(False) 会被迁移表拒绝（decision_approved
        # 不是 execution_failed 合法前态）——复用未派生哨兵先落 dispatch_started，再失败
        # 回执，事务收口 execution_failed（消除无终态出口；幂等，终态不双写）。
        _settle_spawn_rejected(
            submission_id,
            "GN-004",
            "GN-004 拉起失败: %s: %s" % (type(exc).__name__, exc),
            child_prefix=_SPAWN_FAILED_CHILD_PREFIX,
        )
        _log_gn004_dispatch_failure(gov_event, exc)


def _log_gn004_dispatch_failure(gov_event: Dict[str, Any], exc: Exception) -> None:
    """gn004 拉起失败：记录执行失败留痕 U1（无受保护写入语义，仅登记失败）。"""
    ledger = _STATE.get("ledger")
    if ledger is None:
        return
    try:
        ledger.append({
            "event_type": "状态_标注",
            "checkpoint_ref": str(
                gov_event.get("request_id") or gov_event.get("checkpoint_ref") or "gn004-dispatch-failed"
            ),
            "decision": "GN-004 拉起失败，独立验证未执行",
            "rationale": "%s: %s" % (type(exc).__name__, exc),
            "source": "系统自动",
            "closure_status": "已闭合",
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now().astimezone().isoformat(),
        })
    except Exception as exc2:  # noqa: BLE001 —— 留痕失败仅日志
        logger.warning("[WARN] gn004 拉起失败留痕失败: %s: %s", type(exc2).__name__, exc2)


# ---- S3a Task 3：EC-7 请示闸门（C2）——permission ask → question 呈现事件 -----------


def _publish_async_event(session_id: str, event: Dict[str, Any]) -> None:
    """异步发布事件（运行 loop 内 create_task，无 running loop 时同步 run）。

    S3a Task 3：question 呈现事件经 bus_publish_fn（桥接 _sse_bus_publish）注入
    SSE 主线流。同步包装供 feed_kernel_event 调用（复用 _dispatch_homura 模式）。
    """
    try:
        asyncio.get_running_loop().create_task(_publish_subagent_event(session_id, event))
    except RuntimeError:
        asyncio.run(_publish_subagent_event(session_id, event))


# ---- S4.5 T8：请示卡 U6 question_card 信号改道（A1/A8，2026-09-01） ----------------


def _publish_question_card_signal(
    session_id: str,
    source: str,
    question: Dict[str, Any],
    submission_id: Optional[str] = None,
    request_id: Optional[str] = None,
) -> bool:
    """经 U6 publish 投递 question_card 信号（A1 治理上交 / A8 permission 姊妹通道共道）。

    S4.5 T8 迁移（T1 设计 §四.1 A1/A8）：废除手拼 governance_question.v2.asked /
    question.v2.asked SSE 事件，统一收敛 U6 question_card（source 二分形）——防旧通道
    残留致双轨复辟（spec v3 红线）。question_id/session_id 由 U6 publish 入口生成/回填
    （调用方传 None 即可）；submission_id 条件必填由 U6 分形校验兜底（governance 场景
    非空 / permission 场景 None，寻址由 payload.request_id=per_ 前缀承载，T1 §2.5）。

    Args:
        session_id: 归属核会话 id（UiSignal.session_id 寻址键，fail-closed）。
        source: "governance_submission" | "permission_ask"（question_card 二分形）。
        question: Ec7Question 形状载荷（build_submission_question / build_ec7_options 产出）。
        submission_id: 治理上交事务 id（governance 场景必填）。
        request_id: 核 permission 请求 id（per_ 前缀，permission 场景必填）。

    Returns:
        bool: True = publish 已受理（U6 内部完成校验/落账/投递，投递失败异常上浮）；
        False = gateway 未注入（warning 降级跳过——接线缺陷暴露，不回退旧通道）。
    """
    gateway = _STATE.get("signal_gateway")
    publish = getattr(gateway, "publish", None)
    if not callable(publish):
        logger.warning(
            "[WARN] U6 信号网关未注入（configure signal_gateway），question_card 降级跳过"
            "（不回退旧通道——双轨红线）：source=%s session=%s",
            source, session_id,
        )
        return False
    payload: Dict[str, Any] = {"source": source, "question": dict(question)}
    if source == "governance_submission":
        payload["question"]["submission_id"] = submission_id
    else:
        payload["request_id"] = request_id
    signal: Dict[str, Any] = {
        "signal_id": "",
        "signal_type": "question_card",
        "level": "L3",
        "session_id": session_id,
        "parent_session_id": None,
        "payload": payload,
        "created_at": "",
    }
    # E58 协同协议（f14 SB-C）：为 L3 请示附 SignalEnvelope（route/routeTrace/originator/scope）。
    # I6.1：L3 ⇒ escalate_root（authority 未知亦强制穿透至根）；I6.2：routeTrace 记途经层。
    # 契约配对键 requestId：permission 场景 = request_id；governance 场景 = submission_id。
    envelope_id = request_id or submission_id or ""
    if envelope_id:
        try:
            signal["envelope"] = _signal.build_signal(
                request_id=str(envelope_id),
                originator_session_id=session_id,
                signal_type="question_card",
                level="L3",
            )
        except Exception as exc:  # noqa: BLE001 —— 信封构造失败不阻断请示投递（显式告警，不静默）
            logger.warning("[WARN] E58 SignalEnvelope 构造失败（降级：仅投递 U6 信号）: %s: %s",
                           type(exc).__name__, exc)
    else:
        logger.warning("[WARN] E58 SignalEnvelope 缺配对键（request_id/submission_id 均空），"
                       "仅投递 U6 信号：source=%s session=%s", source, session_id)
    publish(signal)
    return True


def _handle_permission_asked(event: Dict[str, Any]) -> None:
    """permission.v2.asked -> U3 求值 -> ask 时经 U6 投递 question_card（EC-7 请示闸门）。

    S3a Task 3（F-3 定案：Python U3 是 ask 触发源）：主链路 public/** 写入无论声明
    结果升级 ask（E4）+ 声明 effect=ask（Task 2 求值）。ask 命中 → 挂起（不自动
    allow/deny）→ build_ec7_options 组装结构化选项（2-4 选项 + 影响范围 + 风险评估，
    2.0.0 对齐：question_id=None 由 U6 生成 / session_id / submission_id=None）→
    经 U6 publish(question_card, source=permission_ask, request_id) 投递（S4.5 T8 A8
    同迁：废除 question.v2.asked 手拼事件，防姊妹通道双轨复辟）→ _PENDING_ASK 登记
    （人类裁决 reply 时落 U1）。U3 求值失败仅告警降级，不阻断 SSE 转发。
    """
    data = event.get("data") or {}
    resources = data.get("resources")
    resource = ""
    if isinstance(resources, list) and resources:
        resource = str(resources[0])
    elif isinstance(resources, str):
        resource = resources
    request_id = str(data.get("id") or event.get("id") or "")
    if not request_id:
        return
    context: Dict[str, Any] = {
        "agent": _STATE.get("main_agent", "eureka"),
        "action": str(data.get("action") or ""),
        "resource": resource,
        "session_id": str(event.get("sessionID") or ""),
        "request_id": request_id,
    }
    try:
        from 模块3_控制面闸门 import u3_control_plane_gate as u3_gate

        strategy = u3_gate.evaluate(context)
    except Exception as exc:  # noqa: BLE001 —— U3 求值失败降级，不注入请示
        logger.warning("[WARN] U3 求值跳过（EC-7 请示注入降级）: %s: %s",
                       type(exc).__name__, exc)
        return
    if strategy != "ask":
        return
    try:
        question = u3_gate.build_ec7_options(context)
        # 先投递后登记：publish 投递失败（SignalDeliveryError fail-closed）同步上抛时
        # 不留悬挂登记（无卡呈现即无 reply 可达，登记先建会成为永不命中的死条目）。
        _publish_question_card_signal(
            context["session_id"], "permission_ask", question, request_id=request_id
        )
        _PENDING_ASK[request_id] = context
        logger.info(
            "[INFO] EC-7 请示经 U6 question_card 投递：request_id=%s agent=%s action=%s resource=%s",
            request_id, context["agent"], context["action"], context["resource"],
        )
    except Exception as exc:  # noqa: BLE001 —— 请示注入失败降级，不阻断转发
        logger.warning("[WARN] EC-7 请示注入失败（降级跳过）: %s: %s",
                       type(exc).__name__, exc)


def resolve_human_decision(
    request_id: str,
    decision: str,
    rationale: str = "",
    selected_option: Optional[str] = None,
    scope: Optional[str] = None,
) -> bool:
    """人类裁决落 U1（EC-7 闭环：裁决→确认→闭合，source=人类裁决）。

    桥接 permission reply 端点调用：reply 命中 _PENDING_ASK 登记（该请求确为 EC-7
    挂起的请示）→ 取回原始动作上下文 → u3.record_human_decision 落 U1
    （event_type=permission_裁决, source=人类裁决, closure_status=已闭合，不新增枚举）
    → 移除登记。未命中登记（如 A3 deny 的 reject 或透传 once）返回 False，不落账。

    permission ask 的人类裁决仅完成该普通路径的裁决落账；受保护路径不会经本函数
    被放行，必须通过 submit_governance → resolve_submission_decision 直调治理代理。

    Args:
        request_id: 核 permission 请求 id。
        decision: 人类裁决结果（allow=批准 / deny=拒绝，映射 reply 端点三值）。
        rationale: 人类裁决理由/备注（可选，来自 reply message）。
        selected_option: 人类选中的 EC-7 选项 label（可选）。
        scope: reply 原文（"once"/"always"）——批准标记的生效范围；缺省按
            "once"（仅本次免弹卡）保守处理。

    Returns:
        bool: True 表示命中挂起登记且已落 U1（人类裁决闭环）；False 表示非 EC-7 请示。
    """
    context = _PENDING_ASK.pop(request_id, None)
    if context is None:
        return False
    try:
        from 模块3_控制面闸门 import u3_control_plane_gate as u3_gate

        u3_gate.record_human_decision(
            context,  # type: ignore[arg-type]  # ActionContext 形状与 Dict 兼容
            decision,  # type: ignore[arg-type]
            rationale=rationale,
            selected_option=selected_option,
        )
        logger.info("[INFO] EC-7 人类裁决已落 U1：request_id=%s decision=%s", request_id, decision)
    except Exception as exc:  # noqa: BLE001 —— 落账失败仅告警，不阻断 reply 转发
        logger.warning("[WARN] EC-7 人类裁决落 U1 失败: %s: %s", type(exc).__name__, exc)
    return True


# ---- S3a Task 11：治理上交（submit）→ Madoka 编排 → 双拒绝/直调 --------------------


_SUBMISSION_STORE: Optional[Any] = None
_SUBMISSION_STORE_ERROR: Optional[BaseException] = None
# 账本健康态（f42 7G-2，2026-11-27）：加载折叠 / 降级的可观测面，`/healthz.governance` 只读消费。
_SUBMISSION_LEDGER_HEALTH: Dict[str, Any] = {
    "status": "uninitialized",
    "degraded": False,
    "reason": "",
    "repairs": 0,
    "repairKinds": {},
    "eventsPath": "",
    "repairLogPath": "",
    "ledgerSha256": "",
    "submissions": 0,
    "checkedAtMs": 0,
}


def _update_submission_ledger_health(**fields: Any) -> None:
    _SUBMISSION_LEDGER_HEALTH.update(fields)
    _SUBMISSION_LEDGER_HEALTH["checkedAtMs"] = int(time.time() * 1000)


def submission_ledger_health() -> Dict[str, Any]:
    """只读快照：账本加载结果（ok/degraded）、折叠计数、修复日志落点。"""
    return json.loads(json.dumps(_SUBMISSION_LEDGER_HEALTH, ensure_ascii=False))


def _submission_store() -> Any:
    """获取 Madoka 事务账本；首次加载时将未确认调度标记为待恢复。

    f42 7G-2（2026-11-27）：可用性 fail-soft——账本加载失败只降级治理面
    （healthz.governance.degraded=true），不终止桥进程；治理调用方收到显式
    SubmissionStoreError（不返回假绿）。失败结果缓存，避免每请求重试刷屏。
    """
    global _SUBMISSION_STORE, _SUBMISSION_STORE_ERROR
    if _SUBMISSION_STORE is not None:
        return _SUBMISSION_STORE
    if _SUBMISSION_STORE_ERROR is not None:
        from 模块3_控制面闸门.submission_store import SubmissionStoreError

        raise SubmissionStoreError(
            "治理账本加载失败（治理面降级，核心会话/SSE 不受影响）: %s"
            % _SUBMISSION_STORE_ERROR
        )
    try:
        from 模块3_控制面闸门.submission_store import SubmissionStore

        store = SubmissionStore()
        store.recover_unconfirmed()
    except Exception as exc:  # noqa: BLE001 —— 加载失败降级治理面，不终止桥
        _SUBMISSION_STORE_ERROR = exc
        _update_submission_ledger_health(
            status="degraded",
            degraded=True,
            reason="submission ledger unavailable: %s: %s" % (type(exc).__name__, exc),
        )
        logger.error(
            "[ERROR] 治理账本加载失败，治理面降级（核心会话/SSE 继续）: %s: %s",
            type(exc).__name__, exc,
        )
        raise
    _SUBMISSION_STORE = store
    report = getattr(store, "load_report", {}) or {}
    repairs = int(report.get("repairs") or 0)
    repair_log_error = report.get("repair_log_error")
    _update_submission_ledger_health(
        status="degraded" if repair_log_error else "ok",
        degraded=bool(repair_log_error),
        reason=("repair_log_error: %s" % repair_log_error) if repair_log_error else "",
        repairs=repairs,
        repairKinds=dict(report.get("repair_kinds") or {}),
        eventsPath=str(report.get("events_path") or ""),
        repairLogPath=str(report.get("repair_log_path") or ""),
        ledgerSha256=str(report.get("ledger_sha256") or ""),
        submissions=int(report.get("submissions") or 0),
    )
    if repairs:
        logger.warning(
            "[WARN] 治理账本加载折叠 %d 处异常（修复日志 %s；healthz.governance 可见）",
            repairs, report.get("repair_log_path"),
        )
    return _SUBMISSION_STORE


def reset_submission_store(events_path: Optional[str] = None) -> None:
    """仅供隔离测试注入临时账本，生产启动不调用。"""
    global _SUBMISSION_STORE, _SUBMISSION_STORE_ERROR
    from 模块3_控制面闸门.submission_store import SubmissionStore

    _SUBMISSION_STORE = SubmissionStore(events_path)
    _SUBMISSION_STORE_ERROR = None
    report = getattr(_SUBMISSION_STORE, "load_report", {}) or {}
    _update_submission_ledger_health(
        status="ok",
        degraded=bool(report.get("repair_log_error")),
        reason=("repair_log_error: %s" % report.get("repair_log_error"))
        if report.get("repair_log_error") else "",
        repairs=int(report.get("repairs") or 0),
        repairKinds=dict(report.get("repair_kinds") or {}),
        eventsPath=str(report.get("events_path") or ""),
        repairLogPath=str(report.get("repair_log_path") or ""),
        ledgerSha256=str(report.get("ledger_sha256") or ""),
        submissions=int(report.get("submissions") or 0),
    )


def settle_recovery_required_submissions() -> int:
    """P4-2（S4.5 T10.5，2026-09-02）：重启后对 recovery_required 事务显式收口。

    背景（冻结方案 §二 P4）：观察器 _observe_submission_terminal 为进程内 asyncio
    task，随进程蒸发；_settle_submission_terminal / _settle_gn004_terminal 均仅认
    executing 状态——recovery_required 事务重启后无任何出口路径（现状只标记不续跑
    = 永久悬挂，wait=true 调用方阻塞/504）。本函数由 run_bridge 启动序列调用：
    对账本全部 recovery_required 事务按唯一合法出口（转移表）结算 execution_failed
    ——失败关闭（recovery_required 不允许直接成功；dispatching/executing 窗口事务
    的 child_session_id 写入 error 供人工追查后重发）。

    Returns:
        int: 本次收口的事务数（无 recovery_required 事务时 0）。
    """
    store = _submission_store()
    settled_ids: List[str] = []
    failed: List[Any] = []
    for submission_id, current in list(store._projection.items()):
        if current.get("status") != "recovery_required":
            continue
        dispatch = current.get("dispatch") or {}
        child = str(dispatch.get("child_session_id") or "")
        try:
            report_submission_execution(
                submission_id,
                False,
                error=(
                    "P4-2 进程重启收口：观察器已随上一进程蒸发，事务按失败关闭结算"
                    + ("（子会话 %s 可凭核侧记录人工追查）" % child if child else "（无派发记录）")
                ),
            )
        except Exception as exc:  # noqa: BLE001 —— 单事务失败不阻断其余，可见降级
            failed.append(submission_id)
            logger.error(
                "[ERROR] P4-2 单事务重启收口失败（继续其余）: %s: %s: %s",
                submission_id, type(exc).__name__, exc,
            )
            continue
        settled_ids.append(submission_id)
    if failed:
        _update_submission_ledger_health(
            status="degraded",
            degraded=True,
            reason="recovery settle failed for %d tx: %s" % (len(failed), ", ".join(failed[:5])),
        )
    if settled_ids:
        logger.info("[INFO] P4-2 重启收口完成（失败关闭）：%s", ", ".join(settled_ids))
    return len(settled_ids)


def mark_process_state_invalidated() -> None:
    """P4-3（S4.5 T10.5，2026-09-02）：进程重启四内存态显式失效留痕。

    _PENDING_ASK / _PENDING_ANCHORS / _SEEN_EVENT_IDS / 桥接待投队列均为进程内存，
    随重启蒸发且此前无显式标记（隐式事实）。本函数由 run_bridge 启动序列调用：
    日志 + U1 落一条状态_标注事件，把"重启后内存态为空"变为可观测显式语义，供
    人工对账与 GN-004 审查回溯。恢复语义：事务走 recovery_required 失败关闭收口
    （settle_recovery_required_submissions，P4-2）；副作用层由锚点文件代际判定
    防双拉起（_settle_pending_anchors 代际分支）。ledger 未接线时降级仅日志。
    """
    logger.info(
        "[INFO] P4-3 进程重启：内存态四态已显式失效"
        "（_PENDING_ASK/_PENDING_ANCHORS/_SEEN_EVENT_IDS/桥接待投队列），"
        "事务走 recovery_required 失败关闭收口"
    )
    ledger = _STATE.get("ledger")
    if ledger is None:
        _ensure_ready()
        ledger = _STATE.get("ledger")
    if ledger is None:
        return
    try:
        ledger.append({
            "event_type": "状态_标注",
            "checkpoint_ref": "",
            "decision": "进程重启：治理内存态四态已显式失效",
            "rationale": (
                "P4-3（S4.5 T10.5）：_PENDING_ASK/_PENDING_ANCHORS/_SEEN_EVENT_IDS/"
                "桥接待投队列随进程重启蒸发——显式失效（失败关闭）语义：事务走 "
                "recovery_required 失败关闭收口，锚点兜底拉起按进程代际锚跳过，"
                "防重启后双拉起/双投递。"
            ),
            "source": "系统自动",
            "closure_status": "未闭合",
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now().astimezone().isoformat(),
        })
    except Exception as exc:  # noqa: BLE001 —— 留痕失败仅日志，不阻断启动
        logger.warning("[WARN] P4-3 显式失效留痕落 U1 失败: %s: %s", type(exc).__name__, exc)


# ---- D-B4-A 人类裁决 D4（2026-09-24）：contract 型 target 域前置校验 ----------------
# 裁决原文：「不应该存在。契约只能存在于契约内。这是设计上的硬准则。如果是例外，
# 就不能定性为契约」。契约型治理上交的 target 必须位于根级 public/ 三层契约目录
# （public/schema/、public/interface_stub/、public/config_template/）之内；Madoka
# 受理时对域外 target 直接拒收——不落账、不投 U6 请示卡（不进人类裁决面）、不拉起
# 治理代理，从受理口消除「批准后必然失败」路径（案19 实证：Geass 人设授权域=
# 根级 public/**，域外 target 批准后必然 execution_failed 且 error 失真为
# 「目标文件不存在」——真实拒绝理由只在子会话回复中，不上账不进 UI）。

_CONTRACT_TARGET_DOMAIN_SUBDIRS = ("schema", "interface_stub", "config_template")
_CONTRACT_TARGET_DOMAIN_ROOT: Optional[str] = None  # 仅测试注入隔离域根；生产 None=工程根


def _validate_contract_target_domain(payload: Dict[str, Any]) -> Optional[str]:
    """contract 型 target 域校验（失败关闭）：域外返回拒收理由，域内返回 None。

    归一化口径与 _capture_execution_baseline 对齐：相对路径锚定工程根（测试可注入
    隔离域根）、正反斜杠统一、normpath 消解 ``..`` 逃逸、Windows 大小写不敏感比较。
    public/ 根本身不属于合法域——「契约只能存在于契约内」指三层契约目录之内；
    anchor 型（逻辑 checkpoint_ref，另有校验）与 GN-004 型（产出物引用）不在本裁决
    覆盖面，返回 None 放行。
    """
    if payload.get("submission_type") != "contract":
        return None
    target = str(payload.get("target") or "").strip()
    if not target:
        return None  # 空 target 由信封 schema 校验负责（validate_submission 已拦）
    domain_root = _CONTRACT_TARGET_DOMAIN_ROOT or _PROJECT_ROOT
    normalized = target if os.path.isabs(target) else os.path.join(domain_root, target)
    normalized = os.path.normpath(normalized).replace("\\", "/").lower()
    allowed_roots = [
        os.path.normpath(os.path.join(domain_root, "public", sub)).replace("\\", "/").lower()
        for sub in _CONTRACT_TARGET_DOMAIN_SUBDIRS
    ]
    if any(normalized == root or normalized.startswith(root + "/") for root in allowed_roots):
        return None
    return (
        "契约上交 target 域外拒收（人类裁决 D4 硬准则：契约只能存在于契约内）："
        "target 归一化后为 %s，不在根级三层契约目录 public/schema/、public/interface_stub/、"
        "public/config_template/ 之内。请将 target 迁移至上述合法域后重新上交；"
        "非契约产物请改用 anchor（逻辑 checkpoint_ref）或 GN-004（产出物引用）型上交。"
        % normalized
    )


def _active_mode_name() -> Optional[str]:
    """当前生效档位（契约键）；不可用时返回 None（fail-closed：按普通档位走人类裁决）。"""
    try:
        from 模块3_控制面闸门 import u7_mode_runtime as _u7_rt
        return _u7_rt.get_mode_name()
    except Exception:  # noqa: BLE001 —— 档位不可读不得放行免裁决
        return None


def _active_strategy() -> Any:
    """当前 U3 策略视图（f26-Q1：供编排消费 human_approval_required）；不可用 = None。"""
    try:
        from 模块3_控制面闸门 import u7_mode_runtime as _u7_rt
        return _u7_rt.get_strategy()
    except Exception:  # noqa: BLE001 —— 策略不可读 → 回落档名判定（向后兼容）
        return None


# ---------------------------------------------------------------------------
# WP-D（f34 产品接线）：exemption（时间墙特批）信封业务校验
# ---------------------------------------------------------------------------
# 公共 schema 的 exemption 变更走 s0601 + Geass（提案见
# test_reports/f34_product_wiring/proposals/）；落地前 consumer 以自己的业务校验
# 承接（与提案 schema 逐条对齐），避免公共契约未合入时空窗。公共 schema 合入后二者
# 语义一致，不得漂移。
EXEMPTION_SUBMISSION_TYPE = "exemption"
_EXEMPTION_WALLS = (_time_wall_grant.WALL_BASH, _time_wall_grant.WALL_SHELL,
                    _time_wall_grant.WALL_HANG)
_EXEMPTION_ENVELOPE_FIELDS = ("submission_id", "initiator", "target", "what", "why")


def _validate_exemption_payload(payload: Dict[str, Any]) -> List[str]:
    """校验 exemption 信封（公共 schema 变更合入前的业务真相源）。

    规则（与 s0601 提案 schema 对齐）：
    - 通用必填字段（submission_id/initiator/target/what/why + excluded_alternatives）；
    - `exemption.wall ∈ {bash,shell,hang}`；
    - `exemption.timeout_s > 0`；`exemption.ttl_ms`（可选）> 0；
    - `bash`/`shell` 必须给 `command`（非空）；若同时给 `command_digest` 必须与
      `command` 的 sha256 一致（防伪造/防前后不一致）；
    - `hang` 的 command 可选，digest 缺省空串；
    - `skip_human_review=true` 对 exemption **硬拒**（必须人类裁决；狂奔档由档位
      机制免裁决，不靠信封字段）。
    """
    errors: List[str] = []
    if not isinstance(payload, dict):
        return ["exemption: 信封必须是 JSON 对象"]
    for field in _EXEMPTION_ENVELOPE_FIELDS:
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            errors.append("%s: 必须是非空字符串" % field)
    if not isinstance(payload.get("excluded_alternatives"), list):
        errors.append("excluded_alternatives: 必须是数组")
    if payload.get("skip_human_review") is True:
        errors.append(
            "skip_human_review: exemption 禁止免裁决（必须人类裁决；狂奔档由档位机制处理）"
        )
    exemption = payload.get("exemption")
    if not isinstance(exemption, dict):
        return errors + ["exemption: 缺少 exemption payload 对象"]
    wall = str(exemption.get("wall") or "")
    if wall not in _EXEMPTION_WALLS:
        errors.append("exemption/wall: 必须是 %s 之一" % list(_EXEMPTION_WALLS))
    timeout_s = exemption.get("timeout_s")
    if (
        isinstance(timeout_s, bool)
        or not isinstance(timeout_s, (int, float))
        or timeout_s <= 0
    ):
        errors.append("exemption/timeout_s: 必须是 > 0 的数字")
    ttl_ms = exemption.get("ttl_ms")
    if ttl_ms is not None and (
        isinstance(ttl_ms, bool) or not isinstance(ttl_ms, int) or ttl_ms <= 0
    ):
        errors.append("exemption/ttl_ms: 若提供必须是 > 0 的整数")
    command = exemption.get("command")
    digest = exemption.get("command_digest")
    if wall in (_time_wall_grant.WALL_BASH, _time_wall_grant.WALL_SHELL):
        if not isinstance(command, str) or not command.strip():
            errors.append("exemption/command: %s 墙必须提供非空命令" % wall)
        elif digest is not None:
            if not isinstance(digest, str) or digest != _time_wall_grant.command_digest(command):
                errors.append("exemption/command_digest: 必须等于 command 的 sha256 指纹")
    else:  # hang
        if command is not None and not isinstance(command, str):
            errors.append("exemption/command: 若提供必须是字符串")
        if digest is not None and not isinstance(digest, str):
            errors.append("exemption/command_digest: 若提供必须是字符串")
    return errors


def _exemption_grant_fields(payload: Dict[str, Any]) -> Dict[str, Any]:
    """把已校验的 exemption 信封归一为 issue_grant 入参（不做副作用）。"""
    exemption = payload.get("exemption") or {}
    wall = str(exemption.get("wall") or "")
    if wall in (_time_wall_grant.WALL_BASH, _time_wall_grant.WALL_SHELL):
        digest = _time_wall_grant.command_digest(str(exemption.get("command") or ""))
    else:
        digest = str(exemption.get("command_digest") or "")
    ttl_ms = exemption.get("ttl_ms")
    return {
        "wall": wall,
        "command_digest": digest,
        "timeout_s": float(exemption.get("timeout_s")),
        "ttl_ms": int(ttl_ms) if ttl_ms is not None else _time_wall_grant.DEFAULT_TTL_MS,
    }


def _issue_exemption_grant(
    payload: Dict[str, Any],
    *,
    session_id: str,
    request_id: str,
    actor: str,
    reason: str,
) -> Dict[str, Any]:
    """按 exemption 信封发放 grant（request_id = submission_id，天然幂等）。"""
    fields = _exemption_grant_fields(payload)
    return _time_wall_grant.issue_grant(
        session_id=session_id,
        wall=fields["wall"],
        command_digest=fields["command_digest"],
        timeout_s=fields["timeout_s"],
        request_id=request_id,
        ttl_ms=fields["ttl_ms"],
        actor=actor,
        reason=reason,
    )


def submit_governance(payload: Dict[str, Any], session_id: str = "") -> Dict[str, Any]:
    """持久受理上交并注入一次独立治理请示。"""
    from 模块3_控制面闸门 import madoka_orchestrator as mo

    try:
        from 模块0_核适配层 import u0_madoka_gate as _madoka_gate
        if not _madoka_gate.governance_available():
            return {
                "ok": False,
                "message": "madoka 未启用（chatbox）：治理上交不可达",
                "rejected": _madoka_gate.MADOKA_GATE_OFF_REASON,
            }
    except ImportError:  # pragma: no cover - 极端裁剪环境
        pass

    mode_name = _active_mode_name()
    if payload.get("submission_type") == EXEMPTION_SUBMISSION_TYPE:
        # 公共 schema 的 exemption 变更走 s0601（提案已产出）。合入前由本模块业务
        # 校验承接；合入后自动叠加 schema 结构校验（schema_supports_submission_type
        # 探测），业务不变量（命令指纹一致性等）始终由内部校验兜底。
        errors: List[str] = []
        if mo.schema_supports_submission_type(EXEMPTION_SUBMISSION_TYPE):
            errors.extend(mo.validate_submission(payload, mode_name=mode_name))
        errors.extend(_validate_exemption_payload(payload))
    else:
        errors = mo.validate_submission(payload, mode_name=mode_name)
    if errors:
        return {"ok": False, "message": "上交信封校验失败：" + "; ".join(errors)}
    domain_error = _validate_contract_target_domain(payload)
    if domain_error:
        logger.warning("[WARN] 契约上交拒收（target 域前置校验，裁决 D4）：%s", domain_error)
        return {"ok": False, "message": domain_error, "rejected": "target_domain"}
    try:
        envelope = dict(payload)
        wait = bool(envelope.pop("wait", False))
        submission_id = str(envelope["submission_id"])
        store = _submission_store()
        # S3b 回传修复（2026-08-21）：发起 session_id 与 wait 标志随事务落账，
        # 结算时据此回传申请方（wait=true 工具结果带回；wait=false push 回注）。
        snapshot = store.submit(envelope, session_id=session_id, wait=wait)
        if snapshot["status"] == "submitted":
            if mo.is_human_review_required(
                envelope, mode_name=mode_name, strategy=_active_strategy()
            ):
                store.ask_question(submission_id)
                # S4.5 T8（A1 改道，2026-09-01）：废除手拼 governance_question.v2.asked SSE
                # 事件，经 U6 publish(question_card, source=governance_submission) 投递
                # （渲染层 U6QuestionCard 消费；question_id/session_id 由 U6 入口生成/回填，
                # submission_id 账本结算寻址）。投递失败 SignalDeliveryError 同步上浮 →
                # 既有 except → ok=False（fail-closed：丢失裁决卡 = 事务悬挂，不可降级）。
                question = mo.build_submission_question(envelope, session_id)
                _publish_question_card_signal(
                    session_id, "governance_submission", question, submission_id=submission_id
                )
            else:
                # E22 免裁决通路 / 疯狂档人类预授权：统一经 madoka（校验/留痕/路由）
                # 但跳过人类裁决——账本仍走完整状态机，不投递请示卡。
                store.ask_question(submission_id)
                if envelope.get("submission_type") == "GN-004":
                    # 2026-11-16 语义切薄：GN-004 是观察者，不授权、不闭合、不生效；
                    # 不产生“批准/跳过”对象，也不需要人类裁决。事务仍留痕。
                    return resolve_submission_decision(
                        submission_id,
                        "allow",
                        "GN-004 观察入口：无授权语义，无需人类裁决；仅事务留痕",
                        actor="madoka",
                    )
                if mode_name == mo.MADNESS_MODE_NAME:
                    return resolve_submission_decision(
                        submission_id,
                        "allow",
                        MADNESS_PREAUTH_RATIONALE_PREFIX
                        + "疯狂档人类预授权（治理权委托）：Geass/Homura/GN-004 "
                        "人类裁决环节已关闭，经 madoka 自动批准，未打扰人类",
                        actor="madness_preauthorized",
                    )
                return resolve_submission_decision(
                    submission_id,
                    "allow",
                    "免裁决通路（skip_human_review=true）：经 madoka 自动批准，未打扰人类",
                    actor="madoka",
                )
        snapshot = store.snapshot(submission_id)
        _mirror_submission_event(snapshot, "accepted")
        return {"ok": True, "message": "上交已提交，等待人类裁决", "wait": wait, **snapshot}
    except Exception as exc:  # noqa: BLE001
        logger.warning("[WARN] 治理上交处理失败：%s: %s", type(exc).__name__, exc)
        return {"ok": False, "message": "上交处理失败：%s" % exc}


_ANCHOR_CLOSURE_STATUSES = frozenset({"已闭合", "未闭合", "当前不可判定"})

# 锚点域标记（D2-a，2026-10-20 人类裁定）：与 U2 `_ANCHOR_DOMAIN_MARKER` 同值。
# 锚点域裁决事件的 rationale 携带该标记，供 U2 区分「锚点裁决」与「普通工具裁决」，
# 防止同名 ref 被普通 permission allow / 历史裸 submission 键跨域背书。
_ANCHOR_DOMAIN_MARKER = "【锚点域】"

#: f26-Q1 疯狂档预授权 rationale 前缀（U1 方案 A：不改 schema，沿用 source=规则引擎 + 前缀）。
MADNESS_PREAUTH_RATIONALE_PREFIX = "【疯狂档预授权】"

#: Q14 自动续跑护栏：单 submission 最多 1 次；单会话最多 3 次；chatbox 态恒不续跑。
AUTO_CONTINUE_MAX_PER_SESSION = 3
_AUTO_CONTINUE_DONE: set = set()
_AUTO_CONTINUE_COUNTS: Dict[str, int] = {}
_AUTO_CONTINUE_LOCK = threading.Lock()


def _decision_source_for_actor(actor: str) -> str:
    """裁决来源如实映射（P5/R7，EC-7 ③=A）。

    人类裁决 → ``人类裁决``；madoka / skip 免裁决 / 疯狂档预授权自动批准 → ``规则引擎``。
    绝不把机器自动放行记成人类授权；疯狂档的「人类预授权」语义由 rationale 前缀与
    事务账本 actor=madness_preauthorized 承载，U1 source 沿用契约允许的 ``规则引擎``。
    """
    return "人类裁决" if str(actor or "human") == "human" else "规则引擎"


def _record_submission_decision(
    payload: Dict[str, Any],
    decision: str,
    rationale: str = "",
    actor: str = "human",
) -> bool:
    """上交裁决落 U1（复用 record_human_decision，闭环留痕）。

    S3a 修复（2026-08-14）：上交链路此前裁决不落 U1（permission 链路的
    resolve_human_decision 有落账、上交链路的 resolve_submission_decision 没有），
    治理留痕断裂。此处从信封构造 ActionContext 复用 record_human_decision 落账
    （event_type=permission_裁决）。

    P5 修复（2026-10-19，人类裁定 ③=A + A1 ①~⑤）：
    - **allow-only**：仅 ``submission_type=="anchor" && decision=="allow"`` 追加
      一条锚点域事件（``checkpoint_ref = payload.target``）；deny / contract /
      GN-004 / advisory 一律不追加。
    - **closure 同源**：``closure_status = payload.anchor.handover_status``
      （三值），**绝不硬编码「已闭合」**。
    - **来源如实记**：``actor=="human"`` → ``人类裁决``；``actor=="madoka"``
      （skip 免裁决）→ ``规则引擎``。
    - **追加后 replay 读回**：读不回则显式返回 False（日志 ERROR），不静默放行。

    Returns:
        bool: 落账与锚点域支撑读回是否成功（非 anchor 路径恒 True）。
    """
    try:
        from 模块3_控制面闸门 import u3_control_plane_gate as u3_gate

        source = _decision_source_for_actor(actor)
        submission_id = str(payload.get("submission_id") or "")
        # P5/H2（2026-10-20 GN-004 复审阻断）：上交生命周期事件键加命名空间，
        # 与锚点 checkpoint 键空间隔离（target/submission_id 均用户可控，重合时
        # 曾可为任意 ref 提供闭合支撑）。与 u0 既有镜像键 "submission:<id>" 同构。
        context: Dict[str, Any] = {
            "agent": str(payload.get("initiator") or "eureka"),
            "action": "write",
            "resource": str(payload.get("target") or ""),
            "session_id": "",
            "request_id": "submission:%s" % submission_id if submission_id else "",
        }
        u3_gate.record_human_decision(
            context, decision, rationale=rationale, source=source
        )

        # allow-only：仅 anchor 批准追加锚点域支撑事件
        if str(payload.get("submission_type") or "") != "anchor" or decision != "allow":
            return True

        anchor = payload.get("anchor") or {}
        anchor_ref = str(payload.get("target") or "").strip()
        closure_status = str(anchor.get("handover_status") or "")
        if not anchor_ref or closure_status not in _ANCHOR_CLOSURE_STATUSES:
            logger.warning(
                "[WARN] anchor 批准未补锚点域事件（ref=%r, handover_status=%r "
                "缺失/非三值）——写前闸门将无同源支撑",
                anchor_ref,
                closure_status,
            )
            return False

        anchor_context: Dict[str, Any] = {
            "agent": str(payload.get("initiator") or "eureka"),
            "action": "write",
            "resource": anchor_ref,
            "session_id": "",
            "request_id": anchor_ref,
        }
        u3_gate.record_human_decision(
            anchor_context,
            "allow",
            rationale="%s%s" % (_ANCHOR_DOMAIN_MARKER, rationale or ""),
            source=source,
            closure_status=closure_status,
        )

        # A1⑤：追加后 replay 读回（读不回 = 支撑未落账，显式失败/告警）
        ledger = getattr(u3_gate, "_LEDGER", None)
        if ledger is None:
            # S2（2026-10-20 GN-004 复审）：无账本 ≠ 读回成功，不得静默返回 True
            logger.error(
                "[ERROR] 锚点域批准无法确认：U1 账本未注入（ref=%s）",
                anchor_ref,
            )
            return False
        try:
            replayed = ledger.replay(anchor_ref)
        except Exception:  # noqa: BLE001 —— 无记录归一为空
            replayed = []
        readback_ok = any(
            str(event.get("checkpoint_ref") or "") == anchor_ref
            and str(event.get("closure_status") or "") == closure_status
            and str(event.get("source") or "") == source
            and str(event.get("decision") or "") == "allow"
            for event in replayed
        )
        if not readback_ok:
            logger.error(
                "[ERROR] 锚点域批准事件 replay 读回失败：ref=%s closure=%s "
                "source=%s（Homura 写前闸门将无同源支撑）",
                anchor_ref,
                closure_status,
                source,
            )
            return False
        return True
    except Exception as exc:  # noqa: BLE001 —— 落账失败不阻断分流
        logger.warning("[WARN] 上交裁决落 U1 失败: %s: %s", type(exc).__name__, exc)
        return False


def _resolve_exemption_decision(
    submission_id: str,
    decision: str,
    rationale: str,
    actor: str,
    before: Dict[str, Any],
) -> Dict[str, Any]:
    """exemption 裁决分流（WP-D）：allow=发放 grant 并终态化；deny=clamp（不发 grant）。

    - 幂等：事务已终态时直接回放既有结论（allow 回既有 grant / deny 回 reject），
      不重复发 grant、不重复迁移。
    - 失败关闭：grant 发放失败则不推进账本批准（事务留在 awaiting_human，可重试），
      绝不出现「已批准但无 grant」的假绿。
    - 审计：裁决落 U1（_record_submission_decision）+ submission_events.jsonl
      （store）+ U1 镜像（_mirror_submission_event）+ grant ledger JSONL。
    """
    store = _submission_store()
    payload = before["payload"]
    session_id = str(before.get("session_id") or "")

    if before.get("status") in _TERMINAL_SUBMISSION_STATUSES:
        execution = before.get("execution") or {}
        conclusion = execution.get("conclusion") if isinstance(execution, dict) else None
        existing_grant = conclusion.get("grant") if isinstance(conclusion, dict) else None
        if before.get("status") == "rejected":
            return {
                "ok": True,
                "verdict": "reject",
                "reason": str((before.get("decision") or {}).get("rationale") or ""),
                "grant": None,
                **(store.snapshot(submission_id)),
            }
        return {
            "ok": True,
            "verdict": "grant",
            "grant": existing_grant,
            **(store.snapshot(submission_id)),
        }

    if decision != "allow":
        snapshot = store.decide(submission_id, decision, rationale, actor=actor)
        ledger_record_ok = _record_submission_decision(
            payload, "deny", rationale, actor=actor
        )
        _mirror_submission_event(snapshot, "human_decision")
        return {
            "ok": True,
            "verdict": "reject",
            "reason": rationale or "人类裁决拒绝：时间墙特批未对齐意图（执行侧 clamp 默认值）",
            "grant": None,
            "ledger_record_ok": ledger_record_ok,
            **store.snapshot(submission_id),
        }

    # allow：先发 grant，再推进账本（失败关闭，避免批准但无凭证）。
    try:
        grant = _issue_exemption_grant(
            payload,
            session_id=session_id,
            request_id=submission_id,
            actor=actor,
            reason=rationale or str(payload.get("why") or ""),
        )
    except Exception as exc:  # noqa: BLE001 —— 发放失败不推进批准
        logger.error(
            "[ERROR] 时间墙 grant 发放失败，事务保持未批准（submission_id=%s）: %s: %s",
            submission_id, type(exc).__name__, exc,
        )
        return {
            "ok": False,
            "verdict": "grant_failed",
            "message": "时间墙 grant 发放失败：%s: %s" % (type(exc).__name__, exc),
            **store.snapshot(submission_id),
        }

    snapshot = store.decide(submission_id, "allow", rationale, actor=actor)
    ledger_record_ok = _record_submission_decision(payload, "allow", rationale, actor=actor)
    snapshot = store.finalize_grant(submission_id, grant, rationale)
    _mirror_submission_event(snapshot, "grant_issued")
    return {
        "ok": True,
        "verdict": "grant",
        "grant": grant,
        "ledger_record_ok": ledger_record_ok,
        **store.snapshot(submission_id),
    }


def resolve_submission_decision(
    submission_id: str,
    decision: str,
    rationale: str = "",
    actor: str = "human",
) -> Dict[str, Any]:
    """持久记录人类裁决；批准后仅调度治理代理。

    E22（D12，2026-09-29）：新增 actor 参数（缺省 "human"；免裁决通路传
    "madoka"，账本事件 source 可审计）；新增 verdict=record 分支——advisory
    悬空形态批准后仅裁决留痕（finalize_record 终态化）+ 回传主线程，不拉起
    任何 subagent；advisory 绑定（单值）批准后直拉 bind_agent 指定的治理族。
    """
    try:
        from 模块3_控制面闸门 import madoka_orchestrator as mo

        store = _submission_store()
        before = store.snapshot(submission_id)
        payload = before["payload"]
        if payload.get("submission_type") == EXEMPTION_SUBMISSION_TYPE:
            return _resolve_exemption_decision(
                submission_id, decision, rationale, actor, before
            )
        # 2026-11-16：GN-004 已自动事务路由；重复/迟到的 allow 视为幂等 no-op，
        # 不报"非法状态迁移"，也不产生新的人类批准语义。
        if payload.get("submission_type") == "GN-004" and before.get("status") in (
            "dispatching", "executing", "execution_succeeded", "execution_failed"
        ):
            dispatch = before.get("dispatch") or {}
            return {
                "ok": True,
                "verdict": "dispatch",
                "agent": dispatch.get("agent") or "GN-004",
                "message": "GN-004 已自动路由；重复裁决忽略",
                **before,
            }
        result = mo.route_submission_decision(payload, decision, rationale)
        snapshot = store.decide(submission_id, decision, rationale, actor=actor)
        # P5/S2（2026-10-20）：A1⑤ replay 读回结果必须向上传播，不得只留日志。
        ledger_record_ok = _record_submission_decision(
            payload,
            "allow" if decision == "allow" else "deny",
            rationale,
            actor=actor,
        )
        if not ledger_record_ok:
            logger.error(
                "[ERROR] 上交裁决 U1 留痕未确认（ledger_record_ok=False）："
                "submission_id=%s decision=%s actor=%s",
                submission_id,
                decision,
                actor,
            )
        _mirror_submission_event(snapshot, "human_decision")
        if result["verdict"] == "reject":
            return {
                "ok": True,
                "verdict": "reject",
                "reason": result["reason"],
                "ledger_record_ok": ledger_record_ok,
                **snapshot,
            }
        if result["verdict"] == "record":
            # E22（D12②）悬空 advisory：仅裁决留痕（终态收口）+ 回传主线程，不 dispatch。
            snapshot = store.finalize_record(submission_id, str(result.get("reason") or ""))
            _mirror_submission_event(snapshot, "execution_result")
            _push_advisory_record_outcome(submission_id)
            return {
                "ok": True,
                "verdict": "record",
                "reason": str(result.get("reason") or ""),
                "ledger_record_ok": ledger_record_ok,
                **store.snapshot(submission_id),
            }
        agent = result["agent"]
        if agent == "Geass":
            _dispatch_geass_for_submission(payload)
        elif agent == "GN-004":
            _dispatch_gn004_for_submission(payload)
        else:
            _dispatch_homura_for_submission(payload)
        return {
            "ok": True,
            "verdict": "dispatch",
            "agent": agent,
            "ledger_record_ok": ledger_record_ok,
            **store.snapshot(submission_id),
        }
    except Exception as exc:  # noqa: BLE001
        logger.warning("[WARN] 治理上交分流失败：%s: %s", type(exc).__name__, exc)
        return {"ok": False, "message": "分流失败：%s" % exc}


def _push_advisory_record_outcome(submission_id: str) -> None:
    """悬空 advisory 留痕收口后把裁决回执 push 回发起会话消息流（E22/D12②）。

    同构 _push_execution_result（尽力送达，失败仅日志降级）：wait=true 时工具结果
    同步带回（bridge 返回终态快照），push 跳过；wait=false 时 push 注入发起会话，
    agent 亦可经 governance_query 主动召回。
    """
    try:
        snapshot = _submission_store().snapshot(submission_id)
    except Exception:
        return
    if snapshot.get("wait"):
        return
    parent_session = str(snapshot.get("session_id") or "")
    if not parent_session:
        logger.info("[INFO] advisory 留痕回传 push 跳过：事务无发起会话记录（%s）", submission_id)
        return

    from 模块0_核适配层.u0_kernel_adapter import send_prompt

    prompt_fn = _STATE.get("send_prompt_fn") or send_prompt
    payload = snapshot.get("payload") or {}
    decision_info = snapshot.get("decision") or {}
    text = (
        "[治理回传] advisory 裁决已留痕收口（submission_id=%s）。\n"
        "咨询主题：%s\n"
        "裁决：%s\n"
        "说明：%s\n"
        "无 subagent 拉起；可用 governance_query 查询该上交的完整快照。"
    ) % (
        submission_id,
        str(payload.get("target") or ""),
        str(decision_info.get("value") or ""),
        str(decision_info.get("rationale") or "advisory 悬空：裁决留痕收口"),
    )

    async def _do_push() -> None:
        # 同 _push_execution_result：显式 agent="eureka" 防 build 无治理约束挂起
        await prompt_fn(parent_session, text, agent="eureka")

    try:
        asyncio.get_running_loop().create_task(_do_push())
    except RuntimeError:
        try:
            asyncio.run(_do_push())
        except Exception as exc:  # noqa: BLE001 —— push 失败仅日志，不改结算
            logger.warning("[WARN] advisory 留痕回传 push 失败: %s: %s", type(exc).__name__, exc)
    except Exception as exc:  # noqa: BLE001
        logger.warning("[WARN] advisory 留痕回传 push 调度失败: %s: %s", type(exc).__name__, exc)


def query_submission_status(submission_id: str) -> Dict[str, Any]:
    """读取 Madoka 投影；UI 与工具均不得再读取进程内状态。"""
    try:
        return _submission_store().snapshot(submission_id)
    except Exception:
        return {"submission_id": submission_id, "status": "unknown", "message": "未找到上交记录：%s" % submission_id}


def query_submission_by_child_session(child_session_id: str) -> Dict[str, Any]:
    """按治理子会话 id 反查 Madoka 投影（S3b 召回入口：凭 gn004 sessionID 查阅）。

    非等待（wait=false）提交后，agent/渲染层可凭子会话 sessionID 向 Madoka
    查阅对应 subagent 的事务状态与完整结论（execution.conclusion）。
    """
    try:
        snapshot = _submission_store().find_by_child_session_id(child_session_id)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "status": "unknown", "message": "反查失败：%s" % exc}
    if snapshot is None:
        return {
            "ok": False,
            "status": "unknown",
            "message": "未找到子会话对应的上交记录：%s" % child_session_id,
        }
    return {"ok": True, **snapshot}


def list_submissions_by_session(session_id: str) -> Dict[str, Any]:
    """按发起会话列出 Madoka 上交投影（S3b 可见性缺口②：渲染层轮询数据源）。

    每条投影含 submission_id/status/dispatch.child_session_id/execution.conclusion，
    渲染层据此合成/收口委派块，并在新终态到达时触发会话消息重拉（push 浮现）。
    """
    try:
        items = _submission_store().find_by_session_id(session_id)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "message": "查询失败：%s" % exc, "submissions": []}
    return {"ok": True, "submissions": items}


def settle_submission_human_aborted(child_session_id: str) -> Dict[str, Any]:
    """停止全停（2026-08-24 人类裁决）：治理子会话被人类点停止后按事实结算事务。

    语义落 execution_failed(error=人类中止)，复用既有终态（零契约变更）。
    幂等：已终态直接返回现状（report_execution 本身也终态短路，双保险）。
    竞态：后台观察器（_observe_submission_terminal）随后按效果验证结算时
    report_execution 终态短路，先落地者生效。
    """
    store = _submission_store()
    snapshot = store.find_by_child_session_id(child_session_id)
    if snapshot is None:
        return {"ok": False, "message": "未找到子会话对应的上交记录：%s" % child_session_id}
    if snapshot["status"] in _TERMINAL_SUBMISSION_STATUSES:
        return {"ok": True, "already_terminal": True, **snapshot}
    settled = store.report_execution(
        snapshot["submission_id"], False, error="人类中止（用户点击停止）"
    )
    _mirror_submission_event(settled, "execution_result")
    # f14 SB4c / E56 O3：人类中止 = 子会话真实终态 → 释放并发准入槽。
    _release_spawn_child(child_session_id)
    return {"ok": True, "already_terminal": False, **settled}


def wait_submission_terminal(submission_id: str, timeout: Optional[float] = None) -> Dict[str, Any]:
    """等待真实事务终态；timeout=None 时仅由人类裁决/执行终态或显式取消结束。"""
    try:
        snapshot = _submission_store().wait_terminal(submission_id, timeout)
        if snapshot["status"] in _TERMINAL_SUBMISSION_STATUSES:
            return {"ok": True, **snapshot}
        return {"ok": False, "message": "等待尚未完成", **snapshot}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "message": "等待失败：%s" % exc}


def _mirror_submission_event(snapshot: Dict[str, Any], phase: str) -> None:
    """以既有 U1 合法形状镜像事务事实，不把 U1 当作状态机。"""
    ledger = _STATE.get("ledger")
    if ledger is None:
        return
    try:
        ledger.append({
            "event_type": "permission_裁决",
            "checkpoint_ref": "submission:%s" % snapshot["submission_id"],
            "decision": "%s:%s" % (phase, snapshot["status"]),
            "rationale": json.dumps({"version": snapshot["version"], "dispatch": snapshot.get("dispatch"), "execution": snapshot.get("execution")}, ensure_ascii=False),
            "source": "系统自动",
            "closure_status": "已闭合" if snapshot["status"] in _TERMINAL_SUBMISSION_STATUSES else "未闭合",
            "id": str(__import__("uuid").uuid4()),
            "timestamp": datetime.now().astimezone().isoformat(),
        })
    except Exception as exc:  # noqa: BLE001
        logger.warning("[WARN] submission U1 镜像失败: %s: %s", type(exc).__name__, exc)


_TERMINAL_SUBMISSION_STATUSES = {"rejected", "execution_succeeded", "execution_failed"}


def _dispatch_geass_for_submission(payload: Dict[str, Any]) -> None:
    """把契约上交信封转为 gov_event → 拉起 Geass 执行（复用 _spawn_geass 链路）。

    上交已通过 Madoka 校验和人类批准，直接异步拉起 Geass 接管写入；不会触发
    permission reply 放行，也不会向主线程转交写权。
    """
    gov_event = {
        "agent": str(payload.get("initiator") or "Geass"),
        "action": "write",
        "resource": str(payload.get("target") or ""),
        "request_id": str(payload.get("submission_id") or ""),
        "parent_session_id": _submission_parent_session_id(payload),
        "submission": payload,
    }
    _dispatch_async_spawn(_spawn_geass(gov_event))


def _dispatch_homura_for_submission(payload: Dict[str, Any]) -> None:
    """把锚点上交信封转为 gov_event → 拉起 Homura 执行（复用 _spawn_homura 链路）。"""
    anchor = payload.get("anchor") or {}
    gov_event = {
        "checkpoint_ref": str(payload.get("target") or ""),
        "closure_status": str(anchor.get("handover_status") or "当前不可判定"),
        "rationale": str(payload.get("what") or ""),
        "decision": str(payload.get("why") or ""),
        "parent_session_id": _submission_parent_session_id(payload),
        "submission": payload,
    }
    _dispatch_homura(gov_event)


def _dispatch_gn004_for_submission(payload: Dict[str, Any]) -> None:
    """把独立验证上交信封转为 gov_event → 拉起 gn004 执行（复用 _spawn_gn004 链路）。

    S3b Task 4：第三类上交已通过 Madoka 校验和人类批准，直接异步拉起 gn004 执行
    独立验证；不会触发 permission reply 放行，也不向主线程转交写权（gn004 结论=
    信息回传，无机械行为）。
    """
    gov_event = {
        "agent": str(payload.get("initiator") or "GN-004"),
        "action": "verify",
        "resource": str(payload.get("target") or ""),
        "request_id": str(payload.get("submission_id") or ""),
        "parent_session_id": _submission_parent_session_id(payload),
        "submission": payload,
    }
    _dispatch_async_spawn(_spawn_gn004(gov_event))


def _reset_auto_continue_for_test() -> None:
    """清空 Q14 自动续跑台账（仅测试使用）。"""
    with _AUTO_CONTINUE_LOCK:
        _AUTO_CONTINUE_DONE.clear()
        _AUTO_CONTINUE_COUNTS.clear()


def _maybe_auto_continue(submission_id: str) -> bool:
    """Q14：治理事务成功结算后，按档位 `auto_continue` 自动续跑一次。

    语义边界
    --------
    - **仅在** `execution_succeeded` 终态触发；`human_approved` / `dispatch` 是中间态，
      自动续跑会造成重复执行，故意不触发。
    - **chatbox 态恒不续跑**（纯 chatbox 没有治理终态链路）。
    - **不绕过** EC-7 / 设计分叉人类批准：本函数只发一条中性「继续」prompt，
      不代替任何治理裁决。
    - 幂等：同一 submission 最多 1 次；同一会话最多 `AUTO_CONTINUE_MAX_PER_SESSION` 次；
      超限只记 INFO 日志，不报错、不重试。

    Returns:
        bool: 是否已调度自动续跑。
    """
    try:
        from 模块0_核适配层 import u0_madoka_gate as _madoka_gate
        from 模块0_核适配层.u0_kernel_adapter import send_prompt
    except ImportError:  # pragma: no cover - 极端裁剪环境
        return False

    try:
        snapshot = _submission_store().snapshot(submission_id)
    except Exception:  # noqa: BLE001 - 台账不可读 → 不续跑（fail-safe）
        return False
    if str(snapshot.get("status") or "") != "execution_succeeded":
        return False
    parent_session = str(snapshot.get("session_id") or "")
    if not parent_session:
        return False
    if not _madoka_gate.auto_continue_available():
        return False

    with _AUTO_CONTINUE_LOCK:
        if submission_id in _AUTO_CONTINUE_DONE:
            return False
        used = _AUTO_CONTINUE_COUNTS.get(parent_session, 0)
        if used >= AUTO_CONTINUE_MAX_PER_SESSION:
            logger.info(
                "[INFO] 自动续跑跳过：会话 %s 已达上限 %d",
                parent_session,
                AUTO_CONTINUE_MAX_PER_SESSION,
            )
            return False
        _AUTO_CONTINUE_DONE.add(submission_id)
        _AUTO_CONTINUE_COUNTS[parent_session] = used + 1

    prompt_fn = _STATE.get("send_prompt_fn") or send_prompt
    text = (
        "[自动续跑] 治理事务已成功结算（submission_id=%s）；"
        "本档 auto_continue=true，请继续推进下一步，无需等待人类「继续」指令。"
    ) % submission_id

    async def _do_continue() -> None:
        # 显式 agent="eureka"：与既有回传 push 同构，避免 build 无治理约束挂起。
        await prompt_fn(parent_session, text, agent="eureka")

    try:
        asyncio.get_running_loop().create_task(_do_continue())
    except RuntimeError:
        try:
            asyncio.run(_do_continue())
        except Exception as exc:  # noqa: BLE001 - 续跑失败仅日志，不改结算
            logger.warning(
                "[WARN] 自动续跑发送失败: %s: %s", type(exc).__name__, exc
            )
            return False
    except Exception as exc:  # noqa: BLE001
        logger.warning("[WARN] 自动续跑调度失败: %s: %s", type(exc).__name__, exc)
        return False
    return True


def report_submission_execution(
    submission_id: str,
    succeeded: bool,
    evidence: Optional[List[str]] = None,
    error: str = "",
    conclusion: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """接受核观察或确定性验证后的唯一执行回执入口。"""
    try:
        snapshot = _submission_store().report_execution(
            submission_id, succeeded, evidence or [], error=error, conclusion=conclusion
        )
        _mirror_submission_event(snapshot, "execution_result")
        dispatch = snapshot.get("dispatch") or {}
        # f14 SB4c / E56 O3：唯一执行回执入口 = 治理子会话真实终态 → 释放并发准入槽。
        _release_spawn_child(str(dispatch.get("child_session_id") or ""))
        parent_session_id = str(snapshot.get("session_id") or "")
        finish_event: Dict[str, Any] = {
            "type": "subagent-finish",
            "ref": submission_id,
            "childSessionId": dispatch.get("child_session_id"),
            "parentSessionId": parent_session_id or None,
            "status": snapshot["status"],
            "evidence": snapshot.get("execution", {}).get("evidence", []),
            "error": snapshot.get("execution", {}).get("error", ""),
        }
        # 2026-11-16：GN-004 不再有“通过/不通过”决策值；仅当历史/其他来源确有
        # conclusion 字段时才携带，避免空 decision 污染委派收口。
        execution = snapshot.get("execution") or {}
        if isinstance(execution.get("conclusion"), dict):
            decision_value = str(execution["conclusion"].get("conclusion") or "")
            if decision_value:
                finish_event["decision"] = decision_value
        _publish_async_event(parent_session_id, finish_event)
        if succeeded:
            try:
                _maybe_auto_continue(submission_id)
            except Exception as exc:  # noqa: BLE001 - 自动续跑不得改结算
                logger.warning(
                    "[WARN] 自动续跑判定失败: %s: %s", type(exc).__name__, exc
                )
        return {"ok": True, **snapshot}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "message": "执行回执失败：%s" % exc}


def _settle_submission_terminal(
    submission_id: str,
    messages: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """对 executing 事务写唯一执行终态（contract/anchor=效果验证；gn004=结论回传）。"""
    try:
        snapshot = _submission_store().snapshot(submission_id)
    except Exception:
        return
    if snapshot.get("status") != "executing":
        return
    if snapshot["payload"].get("submission_type") == "GN-004":
        _settle_gn004_terminal(submission_id, messages)
        return
    succeeded, evidence, error = _validate_execution_effect(snapshot)
    report_submission_execution(submission_id, succeeded, evidence, error)
    _push_execution_result(submission_id, succeeded, evidence, error)


def _push_execution_result(
    submission_id: str, succeeded: bool, evidence: List[str], error: str
) -> None:
    """contract/anchor 终态结算后把执行结果 push 回发起会话消息流（尽力送达，失败仅日志降级）。

    同构 _push_gn004_conclusion：wait=true 时工具结果同步带回，push 跳过；wait=false 时
    主回合多已结束，push 产生的新回合消息由核持久化兜底。解决 Geass/Homura 执行结果
    不回传主线程、导致「委派异常」时主线程无感知的问题（2026-08-25 r4 实证）。
    """
    try:
        snapshot = _submission_store().snapshot(submission_id)
    except Exception:
        return
    if snapshot.get("wait"):
        return
    parent_session = str(snapshot.get("session_id") or "")
    if not parent_session:
        logger.info("[INFO] 执行结果 push 跳过：事务无发起会话记录（%s）", submission_id)
        return

    from 模块0_核适配层.u0_kernel_adapter import send_prompt

    prompt_fn = _STATE.get("send_prompt_fn") or send_prompt
    submission_type = str(snapshot.get("payload", {}).get("submission_type") or "")
    target = str(snapshot.get("payload", {}).get("target") or "")
    status_label = "成功" if succeeded else "失败"
    text = (
        "[治理回传] %s 执行已完成（submission_id=%s）。\n"
        "结果：%s\n"
        "目标：%s\n"
        "证据：%s\n"
        "错误：%s\n"
        "可用 governance_query 查询该上交的完整快照。"
    ) % (
        submission_type,
        submission_id,
        status_label,
        target,
        "；".join(str(x) for x in evidence) or "无",
        error or "无",
    )

    async def _do_push() -> None:
        # 同 _push_gn004_conclusion：显式 agent="eureka" 防 build 无治理约束挂起
        await prompt_fn(parent_session, text, agent="eureka")

    try:
        asyncio.get_running_loop().create_task(_do_push())
    except RuntimeError:
        try:
            asyncio.run(_do_push())
        except Exception as exc:  # noqa: BLE001 —— push 失败仅日志，不改结算
            logger.warning("[WARN] 执行结果 push 失败: %s: %s", type(exc).__name__, exc)
    except Exception as exc:  # noqa: BLE001
        logger.warning("[WARN] 执行结果 push 调度失败: %s: %s", type(exc).__name__, exc)


def _settle_gn004_terminal(
    submission_id: str,
    messages: Optional[List[Dict[str, Any]]] = None,
) -> None:
    """GN-004 终态结算：只保留原始反馈文本 + execution_succeeded，不产 `审查_结论`。

    2026-11-16 语义切薄：GN-004 是观察者，不授权、不闭合、不生效。事务快照保留
    原始反馈文本（可追溯）；U1 不再产出 `审查_结论`，U2/B7 不再消费它。
    """
    try:
        snapshot = _submission_store().snapshot(submission_id)
    except Exception:
        return
    if snapshot.get("status") != "executing":
        return
    raw_text = _latest_assistant_text(messages or [])
    feedback = {"raw_text": raw_text} if raw_text else {}
    if not raw_text:
        report_submission_execution(
            submission_id, False,
            error="未取得 GN-004 子会话原始反馈文本",
            conclusion=feedback or None,
        )
        return
    evidence = ["gn004_raw_text:%d" % len(raw_text)]
    report_submission_execution(submission_id, True, evidence, "", conclusion=feedback)
    _push_gn004_feedback(submission_id, feedback)


def _push_gn004_feedback(submission_id: str, feedback: Dict[str, Any]) -> None:
    """wait=false 结算后把 GN-004 原始反馈 push 回发起会话消息流（尽力送达）。

    顺序逻辑（2026-08-21 人类批准）：wait=true 时工具结果同步带回反馈，push 跳过
    （避免重复且撞同会话排队）；wait=false 时主回合多已结束（SSE 订阅关闭），push
    产生的新回合消息由核持久化兜底，agent 亦可经 governance_query 主动召回。
    push 内容仅为原始反馈文本与证据引用（无知之幕不破——申请方本来就知道自己的产出物）。
    """
    try:
        snapshot = _submission_store().snapshot(submission_id)
    except Exception:
        return
    if snapshot.get("wait"):
        return
    parent_session = str(snapshot.get("session_id") or "")
    if not parent_session:
        logger.info("[INFO] GN-004 反馈 push 跳过：事务无发起会话记录（%s）", submission_id)
        return

    from 模块0_核适配层.u0_kernel_adapter import send_prompt

    prompt_fn = _STATE.get("send_prompt_fn") or send_prompt
    text = (
        "[治理回传] GN-004 独立观察已完成（submission_id=%s）。\n"
        "原始反馈：\n%s\n"
        "可用 governance_query 查询该上交的完整快照。"
    ) % (
        submission_id,
        feedback.get("raw_text") or "",
    )

    async def _do_push() -> None:
        # 2026-08-24（卡死根因修复）：显式 agent="eureka"——push 触发的新回合
        # 不传 agent 时核按默认 build（无治理约束提示词）处理，build 面对
        # SOFT_BLOCK 等需决策结论会调原生 question 工具挂起主会话（核日志实证
        # agent=build mode=primary + error=Aborted）。与拉起 GN-004 同构显式传。
        await prompt_fn(parent_session, text, agent="eureka")

    try:
        asyncio.get_running_loop().create_task(_do_push())
    except RuntimeError:
        try:
            asyncio.run(_do_push())
        except Exception as exc:  # noqa: BLE001 —— push 失败仅日志，不改结算
            logger.warning("[WARN] GN-004 结论 push 失败: %s: %s", type(exc).__name__, exc)
    except Exception as exc:  # noqa: BLE001
        logger.warning("[WARN] GN-004 结论 push 调度失败: %s: %s", type(exc).__name__, exc)


def _latest_assistant_text(messages: List[Dict[str, Any]]) -> str:
    """从子会话消息投影中拼接最新 assistant 消息的 text 部分（投影最新在前倒序）。"""
    for message in messages:
        if not isinstance(message, dict) or message.get("type") != "assistant":
            continue
        content = message.get("content")
        if not isinstance(content, list):
            continue
        parts: List[str] = []
        for part in content:
            if isinstance(part, dict) and part.get("type") == "text":
                text = part.get("text")
                if isinstance(text, str) and text:
                    parts.append(text)
        if parts:
            return "\n".join(parts)
    return ""


# 2026-11-16：GN-004 语义切薄——不再做四值分类、不再产出 `审查_结论`、不再落 U1。
# 原始反馈文本由 `_settle_gn004_terminal` 放入事务快照；观察反馈只回传申请方。


def _child_session_finished(messages: List[Dict[str, Any]]) -> bool:
    """判断子会话最新 assistant 消息是否已到 step-finish 终态（stop/error/abort）。"""
    if not messages:
        return False
    latest = messages[0]
    if not isinstance(latest, dict) or latest.get("type") != "assistant":
        return False
    content = latest.get("content")
    if not isinstance(content, list):
        return False
    for part in reversed(content):
        if isinstance(part, dict) and part.get("type") == "step-finish":
            return part.get("reason") in ("stop", "error", "abort", "cancel")
    return False


# T-06（2026-08-27 时序故障注入测试族）：终态观察器连续轮询失败上限。
# 依据：轮询间隔 1s × 30 次 ≈ 30s，对齐核冷启动到 /api/health 就绪的实测上限
# （tests/integration/test_fault_injection.py _wait_health timeout=30.0）——
# 覆盖一次完整核重启+恢复窗口；超过即认定子会话已随核消失，失败关闭结算。
_OBSERVE_MAX_CONSECUTIVE_FAILURES = 30


async def _observe_submission_terminal(
    submission_id: str, child_session_id: str, interval: float = 1.0
) -> None:
    """独立观察器：持续轮询子会话真实终态，仅凭真实终态写回业务结果。

    不按经过时间伪造 execution_failed。观察由三类信号停止：
    1. 子会话最新 assistant 消息含 step-finish（stop/error/abort/cancel）；
    2. 核报告子会话已非 busy 且消息流已有 assistant 消息但无 step-finish
       （生成流被静默杀死，如核进程重启掐断在飞流）——需连续多次确认，
       避免 prompt 刚下发、核尚未置 busy 的启动竞态误结算；
    3. 轮询连续失败达 _OBSERVE_MAX_CONSECUTIVE_FAILURES 次（核重启后未恢复，
       子会话已随核消失）——失败关闭结算 execution_failed，不得死循环悬挂。
    """
    from 模块0_核适配层.u0_kernel_adapter import fetch_session_busy, fetch_session_messages

    idle_streak = 0
    fail_streak = 0
    while True:
        try:
            messages = await fetch_session_messages(child_session_id)
            if _child_session_finished(messages):
                _settle_submission_terminal(submission_id, messages)
                return
            busy = await fetch_session_busy(child_session_id)
            has_assistant = any(
                isinstance(m, dict) and m.get("type") == "assistant" for m in messages
            )
            if busy or not has_assistant:
                idle_streak = 0
            else:
                idle_streak += 1
                if idle_streak >= 3:
                    logger.warning(
                        "[WARN] 子会话 %s 已 idle 且无 step-finish（静默终止），按效果验证结算终态",
                        child_session_id,
                    )
                    _settle_submission_terminal(submission_id, messages)
                    return
            fail_streak = 0
        except Exception as exc:  # noqa: BLE001 —— 单次轮询失败继续重试（上限内）
            fail_streak += 1
            logger.warning(
                "[WARN] 观察子会话终态轮询失败（连续 %d/%d 次）: %s: %s",
                fail_streak, _OBSERVE_MAX_CONSECUTIVE_FAILURES, type(exc).__name__, exc,
            )
            if fail_streak >= _OBSERVE_MAX_CONSECUTIVE_FAILURES:
                # T-06（2026-08-27 时序故障注入测试族）：核重启场景 fetch 持续 404/异常，
                # 子会话已随核消失，永不出现终态——无上限重试会让事务永久 executing、
                # wait=true 调用方永久阻塞。连续失败达上限必须失败关闭结算。
                logger.error(
                    "[ERROR] 子会话 %s 终态观察连续失败 %d 次（超核重启恢复窗口），"
                    "按失败关闭结算 execution_failed",
                    child_session_id, fail_streak,
                )
                report_submission_execution(
                    submission_id, False,
                    error="终态观察连续失败 %d 次（最后错误: %s: %s）"
                          % (fail_streak, type(exc).__name__, exc),
                )
                return
        await asyncio.sleep(interval)


def _schedule_terminal_observation(submission_id: str, child_session_id: str) -> None:
    """在真实核模式启动后台终态观察器；测试注入 mock spawn/prompt 时不启动。

    测试注入 mock 子会话后，观察器轮询真实核既无意义又会污染 mock 请求记录，
    且其 300s 生命周期会在测试 bridge 全局 loop 内泄漏。故仅在未注入 mock 实现
    （spawn_fn/send_prompt_fn 均为 None）时启动，测试路径显式驱动终态。
    """
    if _STATE.get("spawn_fn") is not None or _STATE.get("send_prompt_fn") is not None:
        return
    try:
        asyncio.get_running_loop().create_task(
            _observe_submission_terminal(submission_id, child_session_id)
        )
    except RuntimeError:
        pass


def _consume_submission_child_terminal(event: Dict[str, Any]) -> None:
    """SSE 路径兜底：消费子会话 idle 信号，复用同一效果验证写终态。"""
    if event.get("type") != "session.status":
        return
    data = event.get("data") or {}
    if data.get("status") != "idle":
        return
    child_session_id = str(data.get("sessionID") or event.get("sessionID") or "")
    if not child_session_id:
        return
    snapshot = _submission_store().find_by_child_session_id(child_session_id)
    if snapshot is None or snapshot.get("status") != "executing":
        return
    # F-B（2026-08-29 假闭合修复）：GN-004 的「执行效果」是结论信息回传，
    # SSE 兜底无消息直接结算会把「未读到结论」记成 execution_succeeded+空证据。
    # 必须先反查子会话消息再结算；反查无路则失败关闭 execution_failed。
    if str(snapshot.get("payload", {}).get("submission_type") or "") == "GN-004":
        _schedule_gn004_sse_settlement(snapshot["submission_id"], child_session_id)
        return
    _settle_submission_terminal(snapshot["submission_id"])


# F21 R11 G-A（2026-10-10）：③级一次性线程兜底的衍生任务排空参数——结算过程会在
# 同一临时 loop 上产生 fire-and-forget 任务（结论 push / finish 帧发布），asyncio.run
# 退出时会取消未完任务 ⇒ 主协程收尾前有界等待排空（6 轮 × 5s 上限），防 push 丢失。
_SSE_SETTLE_DRAIN_ROUNDS = 6
_SSE_SETTLE_DRAIN_STEP_S = 5.0


def _schedule_gn004_sse_settlement(submission_id: str, child_session_id: str) -> None:
    """GN-004 SSE idle 兜底结算调度：反查子会话消息后走同一终态结算（失败关闭）。

    与观察器路径（_observe_submission_terminal）同构携带 messages；反查失败（协程
    内真实执行失败）仍失败关闭记 execution_failed，不假闭合。

    F21 R11 G-A（2026-10-10，变更档 20261010_模块0_R11P0治理结算假失败根修.md）：
    调度四级降级——① 当前线程有 running loop → create_task（现状保留）；② 无 loop →
    桥注入的 loop_schedule_fn（run_coroutine_threadsafe 投递桥全局 loop；R9-2α 治理
    消费专用线程正属此上下文）；③ 注入不可用 → 一次性 daemon 线程 asyncio.run（取回
    + 结算 + 排空衍生任务，不阻塞消费线程）；④ 全部不可用才失败关闭。「无法调度」
    不得冒充「执行失败」——修前该函数在无 loop 上下文直接 fail-close，致 2026-10-10
    两笔 GN-004 假失败（核侧子会话实 ~40s 正常收口，证据见调研档 §2.1）。
    """
    from 模块0_核适配层.u0_kernel_adapter import fetch_session_messages

    async def _fetch_and_settle() -> None:
        try:
            messages = await fetch_session_messages(child_session_id)
        except Exception as exc:  # noqa: BLE001 —— 未读到结论不得记成功
            logger.error(
                "[ERROR] GN-004 SSE 兜底反查子会话 %s 消息失败，按失败关闭结算: %s: %s",
                child_session_id, type(exc).__name__, exc,
            )
            report_submission_execution(
                submission_id, False,
                error="SSE 兜底结算未取得子会话消息（%s: %s）" % (type(exc).__name__, exc),
            )
            return
        _settle_submission_terminal(submission_id, messages)

    async def _fetch_settle_and_drain() -> None:
        # ③级专用：结算后排空同 loop 上的衍生 fire-and-forget 任务（见模块级常量注记）。
        await _fetch_and_settle()
        for _ in range(_SSE_SETTLE_DRAIN_ROUNDS):
            pending = [
                task for task in asyncio.all_tasks()
                if task is not asyncio.current_task() and not task.done()
            ]
            if not pending:
                break
            await asyncio.wait(pending, timeout=_SSE_SETTLE_DRAIN_STEP_S)

    # ① 运行 loop 内：现状路径（桥全局 loop / 测试 drive loop）
    try:
        asyncio.get_running_loop().create_task(_fetch_and_settle())
        return
    except RuntimeError:
        pass
    # ② 桥全局 loop 注入（生产 = run_bridge 注入 run_coroutine_threadsafe 投递）
    schedule_fn = _STATE.get("loop_schedule_fn")
    if schedule_fn is not None:
        try:
            schedule_fn(_fetch_and_settle())
            return
        except Exception as exc:  # noqa: BLE001 —— 注入投递失败降级③级，不冒充执行失败
            logger.warning(
                "[WARN] GN-004 SSE 兜底经注入调度投递失败，降级线程兜底: %s: %s",
                type(exc).__name__, exc,
            )
    # ③ 一次性 daemon 线程 asyncio.run（含衍生任务排空；不阻塞消费线程）
    try:
        threading.Thread(
            target=lambda: asyncio.run(_fetch_settle_and_drain()),
            daemon=True, name="gn004-sse-settle",
        ).start()
        return
    except Exception as exc:  # noqa: BLE001 —— 线程兜底启动失败才落到④级
        logger.error(
            "[ERROR] GN-004 SSE 兜底线程兜底启动失败: %s: %s", type(exc).__name__, exc,
        )
    # ④ 最后失败关闭（保留旧错误串语义，仅作兜底之兜底）
    report_submission_execution(
        submission_id, False,
        error="SSE 兜底结算无事件循环且全部调度兜底不可用，未取得子会话消息",
    )


def _b7_kick_quiet(reason: str) -> int:
    """kick 包装（F37 D2）：脏标记失败只 WARN，**绝不阻断 SSE 转发**。"""
    try:
        return b7_kick(reason)
    except Exception as exc:  # noqa: BLE001 —— 脏标记失败不阻断对话
        logger.warning(
            "[WARN] B7 tick kick 失败（不阻断对话）: %s: %s",
            type(exc).__name__, exc,
        )
        return 0


def _b7_turn_boundary(reason: str, *, settle_anchors: bool = True) -> None:
    """回合边界统一扇出（F37 D2）：B7 脏标记 / legacy 旧对账（可选锚点结算）。

    F37 前仅 `session.next.step.ended` 走此边界；D2 兜底把 `session.status(idle)`
    并入同一入口（SSE 丢终态时仍能 kick），避免两条终态路径各自复制「结算 + 引擎
    回退」分支（legacy 判定复用既有语义：`_RECONCILE_EXECUTOR.submit(reconcile_all)`）。

    `settle_anchors`（组长集成收窄，2026-10-29）：`session.status=idle` 是**会话级**
    信号，子会话（subagent）结束也会发；若照搬 step.ended 的全局 `_settle_pending_anchors`
    会在主回合中途提前兜底拉起 Homura（双拉起风险）。D2 对 idle 只承担「B7 kick」，
    锚点结算仍由 step.ended 路径负责 ⇒ idle 传 `settle_anchors=False`。
    """
    if settle_anchors:
        _settle_pending_anchors()
    if b7_engine_is_legacy():
        _RECONCILE_EXECUTOR.submit(reconcile_all)
    else:
        _b7_kick_quiet(reason)


# ---- f25 K6 runtime：EV-PLAN-LANDED → 现有 GN-004 上交通道（2026-11-04） -----------

PLAN_LANDED_AUTOTRIGGER_ENV = "EUREKA_F25_PLAN_LANDED_AUTOTRIGGER"
_PLAN_LANDED_DISABLED_VALUES = frozenset({"0", "false", "off", "no", "disabled"})


def _plan_landed_enabled() -> bool:
    """自动触发开关：显式配置优先；缺省读环境变量（2026-11-16 起默认关闭 = opt-in 便利项）。

    GN-004 不再承担闭合/门槛语义；此自动触发不再是“防跳过”机制，只保留为可选的
    便利观察。默认关闭，避免与调用方手动的 GN-004 观察形成双轨。
    """
    explicit = _STATE.get("plan_landed_enabled")
    if explicit is not None:
        return bool(explicit)
    raw = str(os.environ.get(PLAN_LANDED_AUTOTRIGGER_ENV, "0") or "0").strip().lower()
    return raw not in _PLAN_LANDED_DISABLED_VALUES


def configure_plan_landed(
    *,
    enabled: Optional[bool] = None,
    project_root: Optional[str] = None,
    dispatch_fn: Optional[Any] = None,
    detector: Optional[Any] = None,
) -> None:
    """配置 f25 计划落盘自动触发（测试注入 / 运维 kill-switch）。

    ``dispatch_fn(record, session_id) -> Any``：测试替身；None = 真实 GN-004 上交。
    ``detector``：测试可直接注入 PlanLandedDetector（临时 project_root）。
    """
    if enabled is not None:
        _STATE["plan_landed_enabled"] = bool(enabled)
    if project_root is not None:
        _STATE["plan_landed_project_root"] = os.path.normpath(os.path.abspath(project_root))
        if detector is None:
            _STATE["plan_landed_detector"] = None
    if detector is not None:
        _STATE["plan_landed_detector"] = detector
    if dispatch_fn is not None:
        _STATE["plan_landed_dispatch_fn"] = dispatch_fn


def _plan_landed_detector() -> Any:
    detector = _STATE.get("plan_landed_detector")
    if detector is None:
        from 模块2_状态投影引擎 import PlanLandedDetector

        detector = PlanLandedDetector(_STATE.get("plan_landed_project_root") or _PROJECT_ROOT)
        _STATE["plan_landed_detector"] = detector
    return detector


def _build_plan_landed_payload(record: Dict[str, Any], session_id: str) -> Dict[str, Any]:
    """把 EV-PLAN-LANDED 记录转成既有治理信封（submission_type=GN-004）。

    2026-11-16：这是 opt-in 便利项，不是义务/门槛。target 指向规划产物目录；
    what 说明“独立观察对象 = eureka spec 规划四锚 + note”。GN-004 无授权语义，
    不产生人类批准，也不再使用 ``skip_human_review``。
    """
    from 模块2_状态投影引擎 import ANCHOR_FILES

    task_dir = str(record.get("task_dir") or "")
    trigger_type = str(record.get("trigger_type") or "")
    fingerprint = str(record.get("content_fingerprint") or "")
    anchor_files = [str(x) for x in (record.get("anchor_files") or [])]
    evidence_refs = [os.path.join(task_dir, name) for name in ANCHOR_FILES if name in anchor_files]
    what = (
        f"对 eureka 规划产物执行独立观察：{task_dir}。"
        "观察对象 = spec 规划四锚 + note 本身（非仅把计划文档当基线读取）；"
        f"触发类型={trigger_type}；内容指纹={fingerprint}。"
    )
    why = (
        "运行时观测到 EV-PLAN-LANDED（写集闭合于 .eureka/specs/<task>/ 且锚件达到 LB/L1）；"
        "作为 opt-in 便利触发点发起 GN-004 独立观察。"
    )
    return {
        "submission_type": "GN-004",
        "submission_id": "f25-plan-landed-" + uuid.uuid4().hex,
        "initiator": "eureka",
        "target": task_dir,
        "what": what,
        "why": why,
        "excluded_alternatives": [
            "不新建第二派发通道（复用 governance submission → GN-004）",
            "不在提示词面按 T1/T2/T3 标签强制每次加载",
            "不对非 .eureka/specs/<task>/ 写入或 L0 普通任务触发",
            "不作为闭合门槛或义务；默认关闭，仅 opt-in 便利观察",
        ],
        "evidence_refs": evidence_refs,
    }


def _append_plan_landed_ledger(record: Dict[str, Any], stage: str, detail: Any = None) -> None:
    """U1 落账（防伪：只记观测事实与提交回执，不改 checkpoint 投影）。"""
    ledger = _STATE.get("ledger")
    if ledger is None:
        return
    try:
        payload = {
            "event": record.get("event"),
            "task": record.get("task"),
            "task_dir": record.get("task_dir"),
            "trigger_type": record.get("trigger_type"),
            "content_fingerprint": record.get("content_fingerprint"),
            "anchor_files": record.get("anchor_files"),
            "observer": record.get("observer"),
            "observation_action_occurred": record.get("observation_action_occurred"),
            "stage": stage,
        }
        if detail is not None:
            payload["detail"] = detail
        ledger.append({
            "event_type": "状态_标注",
            "checkpoint_ref": "f25-plan-landed:%s" % str(record.get("task") or ""),
            "decision": "%s %s" % (record.get("event") or "EV-PLAN-LANDED", record.get("trigger_type") or ""),
            "rationale": json.dumps(payload, ensure_ascii=False),
            "source": "系统自动",
            "closure_status": "当前不可判定",
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now().astimezone().isoformat(),
        })
    except Exception as exc:  # noqa: BLE001 —— 留痕失败仅日志
        logger.warning("[WARN] EV-PLAN-LANDED 留痕失败: %s: %s", type(exc).__name__, exc)


def _auto_submit_plan_landed(record: Dict[str, Any], session_id: str) -> None:
    """opt-in 便利提交 GN-004 观察：复用既有治理上交通道，不产语义对象/门槛。"""
    _append_plan_landed_ledger(record, "observed")
    dispatch_fn = _STATE.get("plan_landed_dispatch_fn")
    if dispatch_fn is not None:
        dispatch_fn(record, session_id)
        return

    payload = _build_plan_landed_payload(record, session_id)

    def _run() -> None:
        try:
            result = submit_governance(payload, session_id)
            logger.info(
                "[INFO] EV-PLAN-LANDED 自动提交 GN-004：task=%s trigger=%s submission=%s result=%s",
                record.get("task"),
                record.get("trigger_type"),
                payload.get("submission_id"),
                result.get("ok"),
            )
            _append_plan_landed_ledger(
                record,
                "submitted",
                {"submission_id": payload.get("submission_id"), "ok": result.get("ok"),
                 "verdict": result.get("verdict"), "message": result.get("message")},
            )
        except Exception as exc:  # noqa: BLE001 —— 自动触发失败不阻断事件消费
            logger.warning("[WARN] EV-PLAN-LANDED 自动提交失败: %s: %s", type(exc).__name__, exc)
            _append_plan_landed_ledger(record, "submit_failed", "%s: %s" % (type(exc).__name__, exc))

    threading.Thread(
        target=_run, daemon=True, name="f25-plan-landed-dispatch"
    ).start()


def _observe_plan_landed(event: Dict[str, Any]) -> None:
    """消费一帧核事件：如启用 opt-in 便利开关，命中计划落盘则发起 GN-004 观察。"""
    if not _plan_landed_enabled():
        return
    data = event.get("data") if isinstance(event.get("data"), dict) else event
    session_id = str(data.get("sessionID") or "")
    if not session_id:
        return
    if session_id in _SPAWN_TOKEN_BY_CHILD:
        return
    record = _plan_landed_detector().observe(event)
    if not record:
        return
    if record.get("trigger_type") == "TR-BLOCKED":
        _append_plan_landed_ledger(record, "blocked")
        logger.info(
            "[INFO] EV-PLAN-LANDED 分型 TR-BLOCKED（不触发）：task=%s reason=%s",
            record.get("task"),
            record.get("reason"),
        )
        return
    if record.get("trigger_type") not in ("TR-T1-FULL", "TR-T1-LITE"):
        return
    _auto_submit_plan_landed(record, session_id)


def _assistant_message_completed(event_data: Dict[str, Any]) -> bool:
    """`message.updated` 是否为 assistant 的**回合终态**（completed int + finish 非中间态）。

    B1（2026-10-29 独立复核阻断）：`time.completed` 在**每个 step** 的 process() cleanup
    都会写（processor.ts:688），completed 后仍可能有 busy / 后续 step（现场 SSE
    `step.ended→message.updated(completed)→session.status busy→idle`）。故 completed 只是
    「该步完成」；只有 `finish` 不属于 `{"tool-calls","unknown"}`（如 `stop`）才可 kick。
    `finish` 缺失（旧形状）时保留 completed int 判据；step.ended 的每步 B7 kick 语义
    由 `_b7_turn_boundary` 独立承担，不受本函数影响。
    """
    info = event_data.get("info")
    if not isinstance(info, dict) or info.get("role") != "assistant":
        return False
    time_info = info.get("time")
    if not isinstance(time_info, dict):
        return False
    completed = time_info.get("completed")
    # bool 是 int 的子类，必须显式排除（核真实形状是毫秒时间戳 int）。
    if not isinstance(completed, int) or isinstance(completed, bool):
        return False
    finish = info.get("finish")
    if isinstance(finish, str) and finish in ("tool-calls", "unknown"):
        return False
    return True


def feed_kernel_event(event: Dict[str, Any]) -> None:
    """治理消费入口：桥接每帧转发前调用（幂等去重，失败不阻断对话）。

    处理链：B2 检测 plan_step_complete -> 信号落 U1 + 投影 -> 锚点写入 ->
    B8 升级检测；step.ended 回合结束时自动执行 B7 锚点三方对账。
    """
    if not isinstance(event, dict):
        return
    try:
        _observe_session_repo_root(event)
    except Exception:  # noqa: BLE001 —— 会话工程仓缓存失败不阻断治理消费
        pass
    # F21 R9-2β F5（2026-10-07）：debug-point B-C:kernel-event-entry 区段摘除——
    # 每核事件 spawn 一条线程 POST 127.0.0.1:7777（无监听者），185 帧/s 突发下
    # 线程+连接 churn 直接压垮 SSE 读循环（R9-2α/2β 定谳，见变更档 F5）。
    if not _ensure_ready():
        return
    try:
        # 事件级去重：核事件 id（evt_*）保证多订阅/重连不重复落账
        ev_id = event.get("id")
        if ev_id:
            if ev_id in _SEEN_EVENT_IDS:
                return
            _SEEN_EVENT_IDS.add(ev_id)
            if len(_SEEN_EVENT_IDS) > _SEEN_CAP:
                _SEEN_EVENT_IDS.clear()

        # S3a Task 3（EC-7 请示闸门）：permission.v2.asked -> U3 求值 -> ask 时
        # 注入 question 呈现事件（TS 渲染请示卡）+ _PENDING_ASK 登记。失败降级
        # 不阻断（_handle_permission_asked 内部已 try/except）。
        if event.get("type") == "permission.v2.asked":
            _handle_permission_asked(event)
        _consume_submission_child_terminal(event)
        # f25 K6 runtime（2026-11-04）：EV-PLAN-LANDED → 既有 GN-004 上交通道。
        try:
            _observe_plan_landed(event)
        except Exception as exc:  # noqa: BLE001 —— 计划落盘观测失败不阻断其他治理消费
            logger.warning(
                "[WARN] EV-PLAN-LANDED 观测失败（跳过，不阻断）: %s: %s",
                type(exc).__name__, exc,
            )

        from 模块2_状态投影引擎 import (
            check_undecidable_upgrade,
            detect_plan_step_complete,
            emit_checkpoint_signal,
            reset_checkpoint_round,
        )

        signal = detect_plan_step_complete(_STATE["stage_id"], event)
        if signal is not None:
            gov_event = emit_checkpoint_signal(signal)  # B2 信号 -> 投影（B1）+ U1 落账
            # A2（2026-09-14，变更文档 20260914_模块0_A补归属与双resolve收敛.md）：
            # 兜底拉起归属补全。B2 源核事件（session.next.step.ended）携带主会话
            # sessionID（u0_kernel_adapter._normalize_event 以 {**event} 保留顶层键，
            # properties 归一为 data 后 data.sessionID 亦在），而 U2 signal_to_event
            # 未透传该字段 ⇒ 兜底 gov_event 无归属 ⇒ _spawn_homura 发布的
            # subagent-start/finish 恒缺 sessionID/parentSessionId，被主进程消费侧
            # P1-4 具现 fail-closed 早退（子会话界面必然不可见）。
            # 此处以**真实源事件归属**补齐（非伪造）：仅用于 pending 登记副本，不改动
            # 已落 U1/投影的 gov_event 原对象。语义与 P1-1 一致——parent_session_id
            # 非空时由 _publish_subagent_event 复制为 sessionID（同值定向分发）。
            owner_session_id = str(event.get("sessionID") or "")
            if not owner_session_id:
                event_data = event.get("data")
                if isinstance(event_data, dict):
                    owner_session_id = str(event_data.get("sessionID") or "")
            if owner_session_id and not gov_event.get("parent_session_id"):
                gov_event = {**gov_event, "parent_session_id": owner_session_id}
            # 显式引导改造（2026-08-11）：锚点写入优先由 agent 显式请求 Homura 完成
            # （eureka 系统提示词引导），此处仅登记 pending；回合结束时若锚点未被
            # 写入（agent 未按引导请求）则 _settle_pending_anchors 兜底拉起 Homura。
            _pending_ref = gov_event["checkpoint_ref"]
            _existing = _PENDING_ANCHORS.get(_pending_ref)
            if _existing is not None and _existing.get("in_flight"):
                # P2-1（2026-08-31 双拉起事故修复）：该 ref 已有在飞拉起（agent 已显式
                # 上报）→ 同回合重复信号（如回合尾部 text.ended#2，不同事件 id）登记
                # 被吸收——保留 in_flight 与原 time，不得重置 time 致使 mtime 判定失效。
                logger.debug("[DEBUG] ref %s 已有在飞拉起，同回合重复登记吸收", _pending_ref)
                # E28（2026-09-29，变更文档 20260929_模块0_E28委派归属键补发修复.md §2.3 P0-2）：
                # agent 先于 B2 信号上报（request_checkpoint_anchor 无 pending 条目分支）
                # 已发布缺归属 subagent-start/finish → 主进程消费侧 P1-4 fail-closed
                # 丢弃 → 「锚点在、委派全 UI 不可见」（取证 evidence/T9N/e28/
                # recon_three_state.json B 态）。B2 源核事件此刻携带真实归属（A2 同源
                # 取法），对已发布缺键 ref 补发带归属副本：消费侧 registerChildSession
                # 按核 child id 幂等/补锚、渲染层按 ref 幂等，双端防双条目；桥侧以
                # ownership_republished 标志保证同回合恰一次。pending event 同步补归属
                # （后续复用一致）。五条件任一不满足 = fail-closed 不补发（行为同现状）。
                _e28_event = _existing.get("event")
                if (
                    owner_session_id
                    and isinstance(_e28_event, dict)
                    and not _e28_event.get("parent_session_id")
                    and _existing.get("child_session_id")
                    and not _existing.get("ownership_republished")
                ):
                    _existing["event"] = {**_e28_event, "parent_session_id": owner_session_id}
                    _existing["ownership_republished"] = True
                    _backfill_ownership_publish(_pending_ref, _existing, owner_session_id)
            else:
                # E28-补强（活测暴露时序）：eureka 模型回合内 thinking step 先
                # step.ended → _settle pop 在飞条目 → B2 后到时 pending 已不在
                # （改前依赖回合末兜底迟到具现 + 二次 Homura 拉起）。此处消费
                # _settle pop 时转存的待补发登记（_AWAIT_OWNERSHIP_BACKFILL），
                # 对本回合已发布缺键的 ref 即时补发带归属副本；补发已使委派可见，
                # 新登记条目置 in_flight=True 防回合末兜底双拉起（DB 双行）。
                _await_backfill = _AWAIT_OWNERSHIP_BACKFILL.pop(_pending_ref, None)
                _await_hit = bool(
                    owner_session_id
                    and _await_backfill
                    and _await_backfill.get("child_session_id")
                )
                if _await_hit:
                    _await_backfill["event"] = gov_event
                    _backfill_ownership_publish(_pending_ref, _await_backfill, owner_session_id)
                _PENDING_ANCHORS[_pending_ref] = {
                    "time": time.time(),
                    "event": gov_event,
                    "in_flight": bool(_await_hit),
                }
            # B8：新 checkpoint（S2 默认"当前不可判定"）连续计数升级
            check_undecidable_upgrade(
                {"id": gov_event["checkpoint_ref"], "status": gov_event["closure_status"]},
                task_id=_STATE["stage_id"],
            )

        # 回合结束 -> 兜底写锚点（同步，保证先写后账）+ B7 对账扇出：
        # ldr（缺省）= 纯内存 O(1) kick（tick 容量 1 / 200 ms 节流，worker 侧求值）；
        # legacy = 旧桥内后台 reconcile_all（唯一回退口，不改旧行为）。
        # F37 D2（2026-10-29）：核终态不止 step.ended——`session.status=idle` 与
        # assistant `message.updated(time.completed:int)` 亦为可观测终态（现场 SSE 丢
        # step.ended 时 B7 永不 kick）。前两者同走 `_b7_turn_boundary`（锚点结算 +
        # 引擎一致性）；message.completed 仅补 kick（一条回合可有多条 assistant 消息，
        # 重复结算无意义）。三条路径共用同一 TickBuffer（最新 200 ms 节流，latest-wins）。
        _event_type = event.get("type")
        _event_data = event.get("data")
        if not isinstance(_event_data, dict):
            _event_data = {}
        if _event_type == "session.next.step.ended":
            _b7_turn_boundary("step.ended")
            # P2-2（2026-08-31）：回合边界——清空 B2 落账 ref 级幂等键集，
            # 下一回合允许同 ref 重新落账
            reset_checkpoint_round()
        elif _event_type == "session.status" and _event_data.get("status") == "idle":
            # 组长集成收窄：会话级 idle（含子会话结束）只补 B7 kick，不做全局锚点结算、
            # 不清 B2 ref 级幂等键（防主回合中途副作用；两者仍由 step.ended 负责）。
            _b7_turn_boundary("session.idle", settle_anchors=False)
        elif _event_type == "message.updated" and _assistant_message_completed(_event_data):
            _b7_kick_quiet("message.completed")
    except Exception as exc:  # noqa: BLE001 —— 治理故障绝不阻断 SSE 转发
        logger.warning(
            "[WARN] 治理消费跳过（不阻断对话）: %s: %s", type(exc).__name__, exc
        )


def _settle_pending_anchors() -> None:
    """回合结束时结算待写锚点（显式引导改造 2026-08-11）。

    agent 按系统提示词显式请求 Homura 写锚点后，锚点文件 mtime 晚于信号时刻
    -> 已写，跳过；否则（agent 未按引导执行）兜底拉起 Homura 写锚点，防锚点缺失。

    架构修复（2026-08-11）：兜底补写时**告警 + U1 留痕**——显式引导未生效是治理
    可见性问题（此前静默补锚点掩盖了"agent 没调 task 拉 Homura"），必须显式暴露，
    供人类判断是引导措辞问题还是模型遵循问题。
    """
    if not _PENDING_ANCHORS:
        # E28-补强：无 pending 也清超期待补发登记（TTL 纪律，防无界增长）
        _now = time.time()
        for _stale_ref in [
            r for r, v in _AWAIT_OWNERSHIP_BACKFILL.items()
            if _now - float(v.get("time") or 0) > _AWAIT_BACKFILL_TTL_S
        ]:
            _AWAIT_OWNERSHIP_BACKFILL.pop(_stale_ref, None)
        return
    for ref, pending in list(_PENDING_ANCHORS.items()):
        try:
            # P2-1（2026-08-31 双拉起事故修复）：在飞拉起（agent 已显式上报/常规拉起）
            # → 兜底结算直接跳过，防同 ref 双拉起/双锚点写入；条目回合末正常清理。
            if not pending.get("in_flight"):
                path = os.path.join(
                    _resolve_anchors_dir(pending.get("event") or {}),
                    _safe_ref(ref) + ".json",
                )
                if os.path.isfile(path):
                    mtime = os.path.getmtime(path)
                    if mtime < _PROCESS_STARTED_AT:
                        # P4-3（S4.5 T10.5，2026-09-02）代际锚：文件 mtime 早于本
                        # 进程启动 = 上一进程产物（_PENDING_ANCHORS 已随重启显式
                        # 失效），视为已写——重启后重放同 ref 不得再次拉起（防双拉起）。
                        # 该分支不打 guidance_miss（非显式引导失效，是进程代际边界）。
                        logger.info(
                            "[INFO] P4-3 重启代际：锚点 %s 先于本进程存在，跳过兜底拉起（上一进程已处理）",
                            ref,
                        )
                        written = True
                    else:
                        written = mtime >= pending["time"]
                else:
                    written = False
                if not written:
                    logger.warning(
                        "[WARN] 兜底拉起 Homura 写锚点：%s（显式引导未生效：agent 未显式请求 Homura，治理动作不可见）",
                        ref,
                    )
                    _log_guidance_miss(ref)
                    _dispatch_homura(pending["event"])
        except Exception as exc:  # noqa: BLE001 —— 兜底失败仅记录，不阻断
            logger.warning("[WARN] 兜底写锚点失败：%s: %s", ref, exc)
        # E28-补强：pop 前转存待补发登记——在飞条目若发布过缺键事件（child id 已
        # 回填且 event 无归属），其归属补发机会不随 pop 丢失（B2 后到时由
        # feed_kernel_event else 分支消费）；超期项顺带清理（TTL）。
        _e28_event = pending.get("event")
        if (
            pending.get("in_flight")
            and pending.get("child_session_id")
            and isinstance(_e28_event, dict)
            and not _e28_event.get("parent_session_id")
        ):
            _AWAIT_OWNERSHIP_BACKFILL[ref] = {
                "child_session_id": pending["child_session_id"],
                "time": time.time(),
            }
        else:
            _AWAIT_OWNERSHIP_BACKFILL.pop(ref, None)
        _now = time.time()
        for _stale_ref in [
            r for r, v in _AWAIT_OWNERSHIP_BACKFILL.items()
            if _now - float(v.get("time") or 0) > _AWAIT_BACKFILL_TTL_S
        ]:
            _AWAIT_OWNERSHIP_BACKFILL.pop(_stale_ref, None)
        _PENDING_ANCHORS.pop(ref, None)


def _log_guidance_miss(checkpoint_ref: str) -> None:
    """显式引导未生效留痕 U1（治理可见性，架构修复 2026-08-11）。"""
    ledger = _STATE.get("ledger")
    if ledger is None:
        return
    try:
        ledger.append({
            "event_type": "状态_标注",
            "checkpoint_ref": checkpoint_ref,
            "decision": "显式引导未生效，桥接兜底补写锚点",
            "rationale": (
                "治理显式引导未生效：agent 完成步骤但未显式请求 Homura 写锚点"
                "（未调 task 拉起 homura），由桥接回合末兜底补写——治理动作不可见。"
            ),
            "source": "系统自动",
            "closure_status": "当前不可判定",
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now().astimezone().isoformat(),
        })
    except Exception as exc:  # noqa: BLE001 —— 留痕失败仅日志，不阻断
        logger.warning("[WARN] 引导未生效留痕失败：%s: %s", checkpoint_ref, exc)


async def request_checkpoint_anchor(
    checkpoint_ref: str,
    process: str = "",
    decision: str = "",
    session_id: str = "",
) -> Dict[str, Any]:
    """agent 显式上报 checkpoint → 拉起 Homura 写锚点（2026-08-11 内核无 task 工具的替代机制）。

    背景：opencode 内核（dist 版）不暴露 task 工具，agent 无法"调 task 拉起 homura"。
    替代：引导 agent 每完成一步后，用 webfetch/bash 调用桥接治理端点
    `GET /api/governance/checkpoint?ref=S2:步N` 显式上报——本函数接收后拉起 Homura
    写锚点，实现"agent 显式请求 Homura"的治理可见性。

    S2-b 竞态修复：显式上报必须**同步等待** Homura 委派完成（发布 subagent-start/
    finish），确保事件在主会话 SSE 流活跃时（eureka 仍在等 webfetch 响应）写入。
    此前经 _dispatch_homura 的 create_task 异步拉起，subagent 事件晚于 step.ended
    发布、主会话 SSE 流已关、事件丢失（实测 16:55 复现，16:11 碰巧命中竞态窗口）。
    """
    if not _ensure_ready():
        return {"ok": False, "message": "治理消费者未就绪"}
    if not checkpoint_ref:
        return {"ok": False, "message": "缺少 checkpoint_ref"}
    try:
        gov_event = {
            "checkpoint_ref": checkpoint_ref,
            "closure_status": "当前不可判定",  # S2 无 GN-004 审查，恒为该值
            "rationale": process or "agent 显式上报 checkpoint",
            "decision": decision or "agent 显式上报",
            "id": str(uuid.uuid4()),
        }
        _explicit_session = str(session_id or "").strip()
        if _explicit_session:
            gov_event = {**gov_event, "parent_session_id": _explicit_session}
        # P2-1（2026-08-31 双拉起事故修复）：agent 已显式请求 → 该 ref 标记在飞拉起
        # （upsert，不再 pop）：同回合尾部重复 text.ended 再登记被吸收、回合末兜底
        # 结算跳过，防同 ref 双拉起/双锚点写入。条目由 _settle_pending_anchors 回合末
        # 清理；无 pending 条目（agent 先于 B2 信号上报）时补建 in_flight 条目，使后续
        # 同回合信号登记同样被吸收。
        _pending = _PENDING_ANCHORS.get(checkpoint_ref)
        if _pending is not None:
            _pending["in_flight"] = True
            if _explicit_session and isinstance(_pending.get("event"), dict):
                _pending["event"] = {
                    **_pending["event"],
                    "parent_session_id": _pending["event"].get("parent_session_id") or _explicit_session,
                }
            # 未闭合项 #1（2026-09-14，变更文档 20260914_模块0_显式上报补归属与U6幂等.md §2.1）：
            # 显式上报路径补真实归属。B2 信号（detect_plan_step_complete 在
            # session.next.text.ended 触发——agent 先输出"第N步已完成"再 webfetch 调本端点）
            # 已在本回合**先行登记** _PENDING_ANCHORS[ref]，其 event 经 A2（feed_kernel_event
            # B2 分支）从**源核事件**注入了真实 parent_session_id。此处复用该真实归属
            # （非伪造）补齐本地 gov_event，使本路径发布的 subagent-start/finish 亦带
            # sessionID/parentSessionId（此前用自建无归属 gov_event 拉起 ⇒ 恒缺键 ⇒
            # 主进程消费侧 P1-4 具现 fail-closed，子会话不可见）。
            # 无 pending 条目或条目无归属时保持缺键（**不伪造 id**）。
            # E28（2026-09-29）：缺键首发后，同回合 B2 信号到达时由 feed_kernel_event
            # 吸收分支对已发布缺键 ref 补发带归属副本（_backfill_ownership_publish，
            # 归属源=源核事件真实归属）——「不伪造」纪律不变，可见性由补发收回。
            _owner_event = _pending.get("event")
            if isinstance(_owner_event, dict) and not gov_event.get("parent_session_id"):
                _owner = str(_owner_event.get("parent_session_id") or "")
                if _owner:
                    gov_event = {**gov_event, "parent_session_id": _owner}
        else:
            _PENDING_ANCHORS[checkpoint_ref] = {
                "time": time.time(),
                "event": gov_event,
                "in_flight": True,
            }
        if _STATE["homura_mode"] == "direct":
            _write_checkpoint_anchor(gov_event)
        else:
            await _spawn_homura(gov_event)
        return {"ok": True, "message": "锚点已写入：%s" % checkpoint_ref}
    except Exception as exc:  # noqa: BLE001 —— 上报失败不阻断对话，返回错误信息
        logger.warning("[WARN] agent 显式上报 checkpoint 失败：%s: %s", checkpoint_ref, exc)
        return {"ok": False, "message": "上报失败：%s" % exc}


# ---- B7 锚点三方对账 + 断面查询（端点支撑） --------------------------------------


def read_anchor_states() -> Dict[str, str]:
    """读取锚点文件闭合状态（B7 源 A：checkpoint_ref -> closure_status）。

    显式配置目录优先；自动模式下合并默认安全目录与已缓存会话工程仓的
    `.eureka/.anchors/state/`（去重；不写盘）。
    """
    states: Dict[str, str] = {}
    for anchors_dir in _known_anchors_dirs():
        if not anchors_dir or not os.path.isdir(anchors_dir):
            continue
        for name in os.listdir(anchors_dir):
            if not name.endswith(".json"):
                continue
            try:
                with open(os.path.join(anchors_dir, name), encoding="utf-8") as fh:
                    data = json.load(fh)
                if (
                    isinstance(data, dict)
                    and data.get("id")
                    and data.get("status")
                ):
                    states[str(data["id"])] = str(data["status"])
            except Exception:  # noqa: BLE001 —— 单个锚点损坏跳过
                logger.warning("[WARN] 锚点文件解析失败，跳过：%s", name)
    return states


def reconcile_all() -> Dict[str, Any]:
    """B7 锚点三方对账：源 A（锚点）vs 源 B（事件流投影）vs 源 C（U1）。"""
    if not _ensure_ready():
        return {}
    try:
        from 模块2_状态投影引擎 import reconcile_anchors

        return reconcile_anchors(read_anchor_states())
    except Exception as exc:  # noqa: BLE001 —— 对账失败不阻断对话
        logger.warning("[WARN] 锚点三方对账跳过（不阻断对话）: %s: %s",
                       type(exc).__name__, exc)
        return {}


def cross_section() -> Dict[str, Any]:
    """当前状态断面（"做到哪了"，U2 B1 投影视图）。"""
    if not _ensure_ready():
        return {"checkpoints": []}
    try:
        from 模块2_状态投影引擎 import query_current_cross_section

        return dict(query_current_cross_section())
    except Exception as exc:  # noqa: BLE001 —— 断面查询失败降级为空断面
        logger.warning("[WARN] 状态断面查询失败（降级空断面）: %s: %s",
                       type(exc).__name__, exc)
        return {"checkpoints": []}

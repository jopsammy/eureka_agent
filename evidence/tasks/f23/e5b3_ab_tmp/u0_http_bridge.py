# -*- coding: utf-8 -*-
"""U0 核适配层——跨进程桥接（Python U0 ↔ TS Cherry）。

背景：S1 过渡态下 Cherry 的 TS `EurekaAgentService` 用 fetch 直连
`opencode serve` HTTP API（http://localhost:4096），"唯一碰核"只是定义而非
事实。S2 Task 7 建立 Python U0 ↔ TS Cherry 跨进程通道：本模块在 localhost 起
HTTP server（标准库 http.server + 线程池，零新增依赖），把 U0 的 async 接口
暴露为 HTTP 端点，TS 侧仅需把 base URL 从 opencode serve 换成桥接地址即可
收敛直连过渡态。

端点映射（与 opencode serve 同构，TS 侧改动最小；U0 内部已迁移新 API
`/session/...` experimental HttpApi，本桥接对外形状不变）：
    POST /api/session                                          -> create_session
    POST /api/session/:sessionID/prompt                        -> send_prompt
    GET  /api/event                                            -> connect_event_stream（SSE 透传，就绪屏障）
    POST /api/session/:sessionID/permission/:requestID/reply   -> reply_permission
    POST /api/session/:sessionID/question/:requestID/reply     -> reply_question
    POST /api/session/:sessionID/interrupt                     -> interrupt_session（S3a Task 7 增量）
    GET  /api/session/:sessionID/message                       -> fetch_session_messages（S3a Task 7 增量）

黑盒观测端点（f9-blackbox T2/P1，2026-09-18 add-only 补口；契约锚点
public/schema/blackbox/probes.registry.json N1–N4，只读、不进业务关键路径）：
    GET  /healthz                      -> N1 桥接自身死活 {pid, uptimeMs, version, startedAt}
    GET  /api/blackbox/units           -> N2 各 Unit 真实末次活动时间戳（自报制 touch_unit）
    GET  /api/blackbox/ledger-tail?n=  -> N3 治理账本尾部 n 条（附 seq 游标）
    GET  /api/blackbox/pending         -> N4 待人类裁决清单（Madoka 投影 awaiting_human）

关键约束：
1. **只有 U0 碰核**：桥接是 U0 的薄封装——只调用 u0_kernel_adapter 的 async
   函数，不做语义转换；本模块不直接拼 httpx 调 opencode 端点。
2. **异常映射**：U0 异常 -> HTTP 4xx/5xx + JSON 错误体
   {"error": {"name": "<异常类名>", "message": "<message>"}}。
3. **SSE 透传**：事件流以 `data: <json>\\n\\n` 帧格式透传，事件形状不变
   （U0 内部已把新事件 {id, type, properties} 归一为旧形状 data=properties 并
   过滤 server.heartbeat），TS 侧 SSE 消费逻辑无需改动。
4. **响应同构**：JSON 响应形状与 opencode serve 一致（{"data": ...}），
   reply 端点返回 200 空 body，TS 侧 requestJson 读取路径无需改动。

运行方式（工程根目录）：
    python -m 模块0_核适配层.u0_http_bridge

环境变量：
    EUREKA_BRIDGE_HOST   桥接监听地址（默认 127.0.0.1）
    EUREKA_BRIDGE_PORT   桥接监听端口（默认 8770，0 = 随机端口，供测试/嵌入）
    EUREKA_BRIDGE_BIND_MODE=strict  共享模式严格绑定（F21 R9-3）：期望口忙即 OSError
                                     fail-fast（禁扫描回退、不写错口 sidecar）+ 错口自杀哨
    EUREKA_BRIDGE_MAX_WORKERS / EUREKA_BRIDGE_LISTEN_BACKLOG /
    EUREKA_BRIDGE_SSE_MAX_CONNECTIONS / EUREKA_BRIDGE_HTTP_MAX_CONNECTIONS
                                     桥容量参数（W10-2 缺省 24/48/32；W10-5 增
                                     backlog 缺省 128，env 置 5 = 旧行为回退；旧名
                                     U0_SSE_MAX_CONNECTIONS / U0_HTTP_MAX_CONNECTIONS
                                     兼容读取，新名优先；单点定义与预算口径见
                                     u0_capacity_params.py）
    /healthz 响应含 bridgeCounters 增量对象（W10-5 连接层计数器——accepted /
    rejected / queueDepth / workerBusy / listenBacklog 等；观测边界见
    _BridgeServerMetrics docstring）
    EUREKA_BRIDGE_COALESCE_FLUSH_MS / EUREKA_BRIDGE_COALESCE_MAX_SEND_BYTES /
    EUREKA_BRIDGE_COALESCE_MAX_BUFFER_BYTES / EUREKA_BRIDGE_CLIENT_CHECK_THROTTLE_MS
                                     SSE 写侧批量化与 liveness 节流参数（C′ 修复批次，
                                     2026-10-10；缺省 20 / 262144 / 4194304 / 500；
                                     单点定义见 u0_capacity_params.py）；healthz
                                     bridgeCounters 含 sseWrite*/sseClientCheck* 增量
    EUREKA_BRIDGE_SSE_CLIENT_MAX / EUREKA_BRIDGE_SLOT_PARTITION /
    EUREKA_BRIDGE_READ_COALESCE_TTL_MS / EUREKA_BRIDGE_HTTP_KEEPALIVE /
    EUREKA_BRIDGE_MAX_CONNECTIONS / EUREKA_BRIDGE_KEEPALIVE_IDLE_TIMEOUT_S
                                     F21 R17-B1 槽位解耦参数组（α/β/γ，2026-10-11；缺省
                                     8 / on / 500(ms) / on / 128 / 30(s)；单点定义见
                                     u0_capacity_params.py；SLOT_PARTITION=off /
                                     READ_COALESCE_TTL_MS=0 / HTTP_KEEPALIVE=off 为
                                     各案逐字节回退口）；healthz bridgeCounters 含
                                     sseClient*/sseHandoffs/sseRejected/readCoalesce*/
                                     keepalive*/connections* 增量（add-only）
    （U0 碰核地址沿用 EUREKA_KERNEL_BASE_URL，默认 http://localhost:4096）
"""

import asyncio
import errno
import json
import logging
import os
import queue
import re
import select
import socket
import threading
import time
import urllib.request
from collections import defaultdict, deque
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import parse_qs, urlsplit

from . import u0_kernel_adapter as _kernel_cfg  # 重连参数运行时读取（测试可热改）
from . import u0_capacity_params as _capacity  # W10-2 桥容量参数单点定义（env 前缀统一）
from .u0_kernel_adapter import (
    EventStreamHandle,
    KernelConnectionError,
    KernelTimeoutError,
    PermissionReplyError,
    QuestionReplyError,
    SubagentSpawnError,
    connect_event_stream,
    create_session,
    fetch_busy_session_ids,
    fetch_session_busy,
    fetch_session_messages,
    interrupt_session,
    prewarm,
    reply_permission,
    reply_question,
    reply_question_answers,
    reject_question,
    send_prompt,
)
from . import u0_governance_consumer as _gov_consumer  # N4 账本实例存取（同模块私有面，见 _blackbox_pending_submissions 注记）
from . import u0_task_subagent_synthesizer as _task_synthesizer  # T9-C.2 E4-A2 task 子会话合成器（2026-09-27）
from . import u0_subagent_state as _subagent_state  # f14 SB2b / E54 补强：桥侧唯一状态机（投影读取面）
from .u0_governance_consumer import (
    configure as configure_governance,
    cross_section as governance_cross_section,
    feed_kernel_event,
    mark_process_state_invalidated as governance_mark_state_invalidated,
    query_submission_status as governance_query_submission_status,
    query_submission_by_child_session as governance_query_by_child_session,
    list_submissions_by_session as governance_list_by_session,
    reconcile_all as governance_reconcile,
    report_submission_execution as governance_report_submission_execution,
    request_checkpoint_anchor as governance_request_checkpoint,
    settle_recovery_required_submissions as governance_settle_recovery,
    resolve_human_decision as governance_resolve_human_decision,
    resolve_submission_decision as governance_resolve_submission_decision,
    settle_submission_human_aborted,
    submit_governance as governance_submit,
    wait_submission_terminal as governance_wait_submission_terminal,
)


# ---- F17 R6-St1 全链插桩（env 门控，默认 OFF 零行为变化） ----------------------------
# 用途：St1a 全链归因——桥侧「核事件到达（in）/ 写出（out）/ 流统计（stat）」逐帧账本。
# 门控：F17R6_ST1_BRIDGE_TRACE=<jsonl 路径>；未设置时 _st1_trace 为零开销 no-op。
# 线程安全：桥为多线程 HTTP server（每 SSE 流一线程），写文件加锁。
# C′（2026-10-10，EP-F20F21）：逐帧行缓冲写 → **有界队列 + 后台写线程批刷（250ms）**
# ——消除逐帧文件写系统调用（放大态下同样冻结全局 loop；栈采样证据见协同锚点 §8.3）。
# 记录格式/字段不变（F17 器械与探针分析兼容）；进程终止可损失 ≤250ms 尾批。
_st1_trace_path: str = (os.environ.get("F17R6_ST1_BRIDGE_TRACE") or "").strip()
_st1_trace_lock = threading.Lock()
_st1_trace_queue: deque = deque()
_st1_trace_dropped = 0
_st1_trace_writer_started = False
_ST1_TRACE_QUEUE_CAP = 200000


def _st1_dlen(event: dict) -> int:
    """事件可展示增量长度（delta/text 载荷字符数；无法判定记 0）。"""
    data = event.get("data") if isinstance(event.get("data"), dict) else {}
    for key in ("delta", "text", "content"):
        v = data.get(key)
        if isinstance(v, str):
            return len(v)
    return 0


def _st1_trace_writer() -> None:
    """批刷线程：每 250ms 取空队列整批落盘（单次 write，格式不变）。"""
    fh = None
    while True:
        time.sleep(0.25)
        with _st1_trace_lock:
            if not _st1_trace_queue:
                continue
            lines = list(_st1_trace_queue)
            _st1_trace_queue.clear()
        try:
            if fh is None:
                d = os.path.dirname(_st1_trace_path)
                if d:
                    os.makedirs(d, exist_ok=True)
                fh = open(_st1_trace_path, "a", encoding="utf-8", buffering=65536)
            fh.write("\n".join(lines) + "\n")
            fh.flush()
        except Exception:  # noqa: BLE001 —— 探针静默失败
            pass


def _st1_trace(kind: str, **fields: Any) -> None:
    """St1 桥侧账本一行（env 门控；C′ 异步批刷；异常静默——探针绝不影响桥接业务）。"""
    global _st1_trace_writer_started, _st1_trace_dropped
    if not _st1_trace_path:
        return
    try:
        rec = {"k": kind, "tw": round(time.time() * 1000, 2),
               "tm": round(time.monotonic() * 1000, 3)}
        rec.update(fields)
        line = json.dumps(rec, ensure_ascii=False)
        with _st1_trace_lock:
            if len(_st1_trace_queue) >= _ST1_TRACE_QUEUE_CAP:
                _st1_trace_dropped += 1
                return  # 有界：满即丢新（诊断面不阻热路径）
            _st1_trace_queue.append(line)
        if not _st1_trace_writer_started:
            with _st1_trace_lock:
                if not _st1_trace_writer_started:
                    _st1_trace_writer_started = True
                    threading.Thread(target=_st1_trace_writer, daemon=True,
                                     name="st1-writer").start()
    except Exception:  # noqa: BLE001 —— 探针静默失败
        pass


def _route_gn004_conclusion(conclusion: dict) -> None:
    from 模块5_独立评测调度 import u5_review_scheduler

    u5_review_scheduler.route_conclusion(conclusion)


logger = logging.getLogger("u0.bridge")

# ---- 全局事件循环（性能关键：Windows 下 httpx.AsyncClient 构造约 1.85s） ------------
# ThreadingHTTPServer 每请求一线程，若每线程独立 asyncio.run + 每次新建 client，
# 一次 invoke（create+subscribe+prompt 3 次请求）会多付出约 5.5s 纯构造开销。
# 改为：常驻单 event loop（后台线程 run_forever），所有请求提交到同一 loop →
# U0 共享 client 只构造一次即全部复用。SSE 长连接也占同一 loop（async 迭代让出，
# loop 可并发服务多路请求）。
_global_loop: Optional[asyncio.AbstractEventLoop] = None
_loop_lock = threading.Lock()


def _get_global_loop() -> asyncio.AbstractEventLoop:
    """惰性创建常驻全局 event loop（后台线程驱动，线程安全）。"""
    global _global_loop
    if _global_loop is None:
        with _loop_lock:
            if _global_loop is None:
                _global_loop = asyncio.new_event_loop()
                threading.Thread(
                    target=_global_loop.run_forever,
                    daemon=True,
                    name="eureka-bridge-loop",
                ).start()
    return _global_loop


def _run_async(coro: Any) -> Any:
    """把协程提交到全局 event loop 并阻塞等待结果（handler 线程安全）。

    异常会原样 re-raise 到调用线程（_dispatch 统一映射为 4xx/5xx）。
    """
    loop = _get_global_loop()
    future = asyncio.run_coroutine_threadsafe(coro, loop)
    return future.result()


def _schedule_on_bridge_loop(coro: Any) -> Any:
    """F21 R11 G-A（2026-10-10）：把协程投递到桥全局 loop（fire-and-forget）。

    供 consumer 无 loop 上下文（R9-2α 治理消费专用线程）调度 GN-004 SSE 兜底结算
    （configure 注入 loop_schedule_fn）。只投递不等待——消费线程绝不能阻塞等结果；
    协程内异常由其自身闭环（反查失败失败关闭），投递面异常经 done-callback 取回
    留痕（防「exception was never retrieved」静默丢失）。
    """
    future = asyncio.run_coroutine_threadsafe(coro, _get_global_loop())

    def _reap(fut: Any) -> None:
        if fut.cancelled():
            return
        exc = fut.exception()
        if exc is not None:
            logger.warning("[WARN] 桥 loop 调度协程异常退出: %s: %s", type(exc).__name__, exc)

    future.add_done_callback(_reap)
    return future


# ---- F21 R9-2β F4（2026-10-07）：治理消费出 SSE 读循环 -------------------------------
# R9-2α 定谳（inv §H3/§四 P0-1b）：feed_kernel_event（含 U1 落盘/B2 检测/U2 checkpoint，
# 同步磁盘 IO）内联在 SSE 读循环 ⇒ 治理消费与事件透传共享饥饿面——核 20390 帧/110s
# 期间桥出口仅 1 帧。改为有界队列 + 单消费线程：透传热路径只做 put_nowait（微秒级），
# 溢出丢最新 + WARNING 计数（治理账本是第二证据源非实时面；计数可观测，不静默）。
# 顺序性：单队列单消费者，事件间 FIFO 保持（与先前单 loop 线程串行等价）。
# （常量在此内联解析——本块位于配置区 _env_int 定义之前，保持自包含。）
GOVERNANCE_EVENT_QUEUE_SIZE: int = 4096
try:
    GOVERNANCE_EVENT_QUEUE_SIZE = int(os.environ.get("EUREKA_BRIDGE_GOV_QUEUE_SIZE", "4096") or "4096")
except ValueError:
    pass
_governance_event_queue: Optional[queue.Queue] = None
_governance_event_dropped: int = 0


def _ensure_governance_consumer() -> queue.Queue:
    """惰性启动治理消费线程（首个 SSE 流建立时）；幂等。"""
    global _governance_event_queue
    if _governance_event_queue is None:
        q: queue.Queue = queue.Queue(maxsize=GOVERNANCE_EVENT_QUEUE_SIZE)
        threading.Thread(
            target=_governance_consumer_loop, args=(q,), daemon=True, name="eureka-gov-consumer"
        ).start()
        _governance_event_queue = q
    return _governance_event_queue


def _governance_consumer_loop(q: queue.Queue) -> None:
    while True:
        event = q.get()
        try:
            feed_kernel_event(event)
        except Exception as exc:  # noqa: BLE001 —— 消费线程不得死亡（feed_kernel_event 内部已降级，此为兜底）
            logger.warning("[WARN] 治理消费线程异常（已吞，继续消费）: %s: %s", type(exc).__name__, exc)


def _dispatch_governance_event(event: dict) -> None:
    """SSE 读循环内以 put_nowait 投递治理事件（不阻塞透传；溢出丢最新+计数）。"""
    global _governance_event_dropped
    try:
        _ensure_governance_consumer().put_nowait(event)
    except queue.Full:
        _governance_event_dropped += 1
        if _governance_event_dropped % 100 == 1:  # 首次与每百次 WARNING（防刷屏）
            logger.warning(
                "[WARN] 治理事件队列溢出（容量 %d），累计丢弃 %d 帧（账本/对账为第二证据源）",
                GOVERNANCE_EVENT_QUEUE_SIZE, _governance_event_dropped,
            )


def _sse_bus_publish_sync(session_id: str, event: dict) -> None:
    """把治理事件定向注入发起会话的 SSE 流（同步核心——本函数体全同步，无 await）。

    治理请示必须携带发起核会话；空会话仅保留给 S2-b 无归属委派展示事件，
    明确广播给所有订阅。带会话归属的事件找不到目标订阅时不降级广播，避免
    请示卡投递到错误会话。

    P1-3（2026-09-01 事件归属寻址，变更文档 20260901_模块0_P1事件归属寻址.md）：
    session_id 非空时把 session_id 注入载荷 ``sessionID`` 键（setdefault 不覆盖
    已有键），保证四端任何一端的消费者都能自校验；待投队列入队路径同样带键
    （补投重放只透传不具现的前提）。空 session_id 不注入（广播语义显式表达）。

    S4.5 T8（2026-09-01）：从 _sse_bus_publish 提取同步核心——U6 投递通道
    （_u6_delivery_channel._deliver）在全局 loop 线程上被同步调用（governance_submit
    于 _run 协程内 / feed_kernel_event 于 SSE 转发 loop 内）时不能再经 _run_async
    同步等待（run_coroutine_threadsafe 排队的协程永远得不到 loop 执行权 → 死锁），
    直调本同步核心（微秒级帧写出，异常原样上浮交 U6 失败关闭分级）。
    """
    if session_id:
        event.setdefault("sessionID", session_id)
    frame = "data: " + json.dumps(event, ensure_ascii=False) + "\n\n"
    with _sse_sinks_lock:
        if session_id:
            sinks = list(_active_sse_sinks.get(session_id, set()))
            if not sinks:
                # 2026-08-28 方案C 适配：全局透传连接登记在 "" 键（客户端
                # GlobalEventStream 按事件 sessionID 内存路由）。定向投递无按会话
                # 订阅时回退到全局连接——方案C 下按会话订阅永不建立，直接入待投
                # 队列即死信（请示卡永不出现，④-a 活测事故）。
                sinks = list(_active_sse_sinks.get("", set()))
            if not sinks:
                # T-04 修复（2026-08-27 时序故障注入测试族）：定向治理事件无订阅者
                # 不再丢弃——进每会话待投队列，该 session_id 的 SSE 订阅建立时补投
                # （见 _stream_events 注册路径）。调用方已先落账 awaiting_human，
                # 丢弃会让请示卡永不可见、事务悬挂。
                pending = _pending_governance_events[session_id]
                if len(pending) >= GOVERNANCE_PENDING_QUEUE_CAPACITY:
                    dropped = pending.popleft()
                    logger.warning("[WARN] 治理待投队列溢出，丢弃最旧事件：session_id=%s id=%s",
                                   session_id, dropped.get("id"))
                pending.append(event)
                logger.warning("[WARN] 治理 SSE 定向投递无活跃订阅，已入待投队列：session_id=%s type=%s",
                               session_id, event.get("type"))
                return
        else:
            sinks = [sink for group in _active_sse_sinks.values() for sink in group]
    raw = frame.encode("utf-8")
    for sink in sinks:
        try:
            sink.write(raw)
            sink.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass  # 客户端已断开：跳过该 sink，不阻断其他连接


async def _sse_bus_publish(session_id: str, event: dict) -> None:
    """把治理事件定向注入发起会话的 SSE 流（async 包装——核心逻辑见同步核心）。

    S4.5 T8：函数体提取为 _sse_bus_publish_sync（同步核心），本 async 形态保留供
    既有异步调用方（bus_publish_fn 注件/子 agent 事件发布/测试）零改动复用。
    """
    _sse_bus_publish_sync(session_id, event)


# ---- 有界 dropping 背压（2026-08-25 方案C 传输层） --------------------------------
# 逐 token 中间态事件（delta）在队列满时丢弃；终态/控制事件直通旁路绝不丢弃。
# 分类只认 delta 两类，其余（step.ended/step.failed/permission/question/tool.*/
# text.ended/reasoning.ended/session.*/server.* 等）一律直通。

DELTA_EVENT_TYPES: frozenset[str] = frozenset(
    {
        "session.next.text.delta",
        "session.next.reasoning.delta",
    }
)


def _is_delta_event(event: dict) -> bool:
    """判定事件是否为可丢弃的逐 token 中间态（delta）。"""
    return event.get("type") in DELTA_EVENT_TYPES


class _DroppingQueue:
    """有界 dropping 队列：满时丢弃 delta 并计数，终态/控制直通（突破容量保证顺序）。

    - `put_delta`：队列满时丢弃该帧并 `dropped += 1`，返回 False（不阻塞生产者）。
    - `put_terminal`：终态/控制帧永远入队（允许临时突破容量上限，绝不丢失），
      且与在队 delta 保持 FIFO 顺序——丢 delta 只丢中间态，不破坏终态到达顺序。
    """

    def __init__(self, capacity: int) -> None:
        self._items: deque[Any] = deque()
        self.capacity = capacity
        self.dropped = 0

    def put_delta(self, item: Any) -> bool:
        if len(self._items) >= self.capacity:
            self.dropped += 1
            return False
        self._items.append(item)
        return True

    def put_terminal(self, item: Any) -> None:
        self._items.append(item)

    def get(self) -> Optional[Any]:
        return self._items.popleft() if self._items else None

    def __len__(self) -> int:
        return len(self._items)


class _CoalescingWriter:
    """C′（2026-10-10，EP-F20F21 §8.3）：SSE 客户端写合并泵（写侧批量化）。

    背景：逐帧 ``wfile.write/flush``（sendall）在全局 loop 上执行；放大态下单次
    系统调用可达数十 ms ⇒ 全桥节拍被钉（读侧被单一全局 loop 连坐冻结）。本类把
    连接写路径改为「内存 append（微秒级）+ 独立泵线程按批 sendall」——loop 侧
    零 socket 写系统调用。

    语义：
    - ``write(b)``：追加到批缓冲（内部锁；任意线程安全——``_sse_bus_publish_sync``
      的跨线程直写与 drain 在此序列化，顺带消除「跨线程直写 vs drain 未序列化」
      的既有隐患）；泵失败后新帧丢弃并计数（连接将回收，内存有界）。
    - ``flush()``：no-op（接口兼容既有调用点；批发送由泵负责）。
    - 泵线程：每 ``SSE_COALESCE_FLUSH_MS`` 秒取空缓冲 → 单次批量 ``write+flush``
      （> ``SSE_COALESCE_MAX_SEND_BYTES`` 切片）；缓冲超 ``SSE_COALESCE_MAX_BUFFER_BYTES``
      时丢新计数；``OSError``（含 15s 写超时）→ 置 ``failed`` 并终止泵。
    - 连接回收：读循环经 ``failed`` 感知（``_client_closed_cached`` 短路 + 心跳
      失败检测）；``close(final_flush=True)`` 停泵 + 尽力同步冲刷剩余缓冲。
    - 观测：批次/帧/字节/单批最大耗时/失败/丢弃计数 → ``_BridgeServerMetrics``
      （healthz ``bridgeCounters`` add-only 出口）。
    """

    def __init__(self, real_wfile: Any, session_id: str = "", metrics: Any = None) -> None:
        self._real = real_wfile
        self._session_id = session_id
        self._metrics = metrics
        self._flush_interval = max(0.001, _capacity.SSE_COALESCE_FLUSH_MS / 1000.0)
        self._max_send = max(4096, _capacity.SSE_COALESCE_MAX_SEND_BYTES)
        self._max_buf = max(65536, _capacity.SSE_COALESCE_MAX_BUFFER_BYTES)
        self._lock = threading.Lock()
        self._buf: list = []
        self._buf_bytes = 0
        self._buf_frames = 0
        self._stop = False
        self._closed = False
        self._failed = False
        self._thread = threading.Thread(
            target=self._pump, daemon=True, name="sse-coal-pump")

    def start(self) -> None:
        self._thread.start()

    @property
    def failed(self) -> bool:
        return self._failed

    @property
    def closed(self) -> bool:
        # socketserver.StreamRequestHandler.finish() 读 wfile.closed 决定是否 flush
        # （C′ 写泵替换 wfile 后必须提供该接口；close 幂等，见下）。
        return self._closed

    def write(self, b: Any) -> int:
        n = len(b)
        with self._lock:
            if self._failed:
                if self._metrics is not None:
                    self._metrics.mark_sse_write_drop(1)
                return n
            if self._buf_bytes + n > self._max_buf:
                # 下游停读（泵阻塞）导致积压——丢新保界（连接回收由 failed/心跳路径）
                if self._metrics is not None:
                    self._metrics.mark_sse_write_drop(1)
                return n
            self._buf.append(b)
            self._buf_bytes += n
            self._buf_frames += 1
        return n

    def flush(self) -> None:
        return None

    def _take(self) -> tuple:
        with self._lock:
            if not self._buf:
                return b"", 0
            data = self._buf[0] if len(self._buf) == 1 else b"".join(self._buf)
            frames = self._buf_frames
            self._buf = []
            self._buf_bytes = 0
            self._buf_frames = 0
            return data, frames

    def _send(self, data: bytes) -> None:
        off = 0
        total = len(data)
        while off < total:
            piece = data[off:off + self._max_send]
            self._real.write(piece)
            self._real.flush()
            off += len(piece)

    def _pump(self) -> None:
        while not self._stop:
            time.sleep(self._flush_interval)
            data, frames = self._take()
            if not data:
                continue
            t0 = time.perf_counter()
            try:
                self._send(data)
            except OSError:
                self._failed = True
                if self._metrics is not None:
                    self._metrics.mark_sse_write_failure()
                logger.info("[INFO] SSE 写泵失败（%s），连接将由读循环回收", self._session_id or "-")
                return
            if self._metrics is not None:
                self._metrics.mark_sse_write_batch(
                    frames, len(data), (time.perf_counter() - t0) * 1000.0)

    def close(self, final_flush: bool = True) -> None:
        if self._closed:
            return
        self._closed = True
        self._stop = True
        try:
            self._thread.join(timeout=max(1.0, self._flush_interval * 3))
        except RuntimeError:
            pass
        if final_flush and not self._failed:
            data, frames = self._take()
            if data:
                try:
                    self._send(data)
                    if self._metrics is not None:
                        self._metrics.mark_sse_write_batch(frames, len(data), 0.0)
                except OSError:
                    self._failed = True
                    if self._metrics is not None:
                        self._metrics.mark_sse_write_failure()


# ---- 桥接运行配置（环境变量可覆盖，接口配置驱动） ----------------------------------
# 0 = 随机端口（测试/嵌入用）；默认 8770 与任务约定一致

BRIDGE_HOST: str = os.environ.get("EUREKA_BRIDGE_HOST", "127.0.0.1")


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, str(default)))
    except ValueError:
        return default


def _env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, str(default)))
    except ValueError:
        return default


BRIDGE_PORT: int = _env_int("EUREKA_BRIDGE_PORT", 8770)

# F14d/SB8·F-1（2026-10-03）：桥自身顺延扫描上限——期望口被占时按 +1 顺序探测上限。
# 与 port_spectrum.json bridge.scan_limit（20）同值，保证「绑定者扫描」与谱声明一致。
BRIDGE_SCAN_LIMIT: int = _env_int("EUREKA_BRIDGE_SCAN_LIMIT", 20)

# 有界线程池大小：SSE 长连接占一个 worker 线程（读流阻塞）。W10-2（2026-10-08，
# 变更档 20261008_模块0_桥容量参数化增强.md）：16 -> 24——多开 N 实例预算口径
# （N=6 实例 GES 6 + 探针/blackbox ~4 + 短请求余量；唯一来源
# test_reports/f21/r10/w10_1/budget.json）。env 可覆盖；单点定义见 u0_capacity_params.py。
# 仅作用于请求处理线程，非 asyncio 并发。
BRIDGE_MAX_WORKERS: int = _capacity.BRIDGE_MAX_WORKERS

# 桥 listen backlog（TCP accept 队列深度）。W10-5（2026-10-08，变更档
# 20261008_模块0_桥backlog与独立看护收敛.md）：socketserver 旧缺省 5 -> 128——
# worker 槽满时 accept 循环阻塞，新连接在内核 accept 队列排队；旧缺省 5 在点击
# 风暴下瞬时饱和 ⇒ 部分连接「连接级即拒」（F20 b6_3c 三源互证归因）。env
# EUREKA_BRIDGE_LISTEN_BACKLOG 可调，置 5 = 逐字节回退旧行为。生效点 =
# _BoundedThreadingHTTPServer.__init__ 的实例级 request_queue_size（先于 listen）。
BRIDGE_LISTEN_BACKLOG: int = _capacity.BRIDGE_LISTEN_BACKLOG

# ---- F21 R17-B1 槽位解耦参数接入（单点定义见 u0_capacity_params.py） ----------------
# 变更档 20261011_模块0_R17桥槽位解耦实施.md：[α] SSE 客户端 token 池 / 分离开关；
# [β] 只读端点微合流 TTL（0=关闭）；[γ] keep-alive 开关 / 连接准入上限 / 空闲超时。
# 模块级接入值（测试可 patch，同 BRIDGE_MAX_WORKERS 惯例）；桥内不得就地写常量。
BRIDGE_SSE_CLIENT_MAX: int = _capacity.BRIDGE_SSE_CLIENT_MAX
BRIDGE_SLOT_PARTITION: bool = _capacity.BRIDGE_SLOT_PARTITION
BRIDGE_READ_COALESCE_TTL_MS: int = _capacity.BRIDGE_READ_COALESCE_TTL_MS
BRIDGE_HTTP_KEEPALIVE: bool = _capacity.BRIDGE_HTTP_KEEPALIVE
BRIDGE_MAX_CONNECTIONS: int = _capacity.BRIDGE_MAX_CONNECTIONS
BRIDGE_KEEPALIVE_IDLE_TIMEOUT_S: float = _capacity.BRIDGE_KEEPALIVE_IDLE_TIMEOUT_S

# [γ] 未读请求体排水上限（字节；超限直接关连接，防借谎报 Content-Length 阻塞线程）。
_KEEPALIVE_MAX_DRAIN_BYTES: int = 1 * 1024 * 1024

# SSE 客户端断开探测周期（毫秒）。该周期只用于唤醒并检查 TCP EOF，
# 不得因“长时间无业务事件”结束仍存活的连接或人类等待。
SSE_CLIENT_CHECK_INTERVAL_MS: int = _env_int("EUREKA_BRIDGE_SSE_CLIENT_CHECK_INTERVAL_MS", 15_000)

# W8 ②（2026-10-08，变更档 20261008_模块0_桥SSE池缺陷修复.md）：SSE 写出有界等待（秒）。
# 客户端停读时套接字写会阻塞——修复前无任何上限，单客户端卡死可无限冻结全局
# event loop（所有 SSE 流/核请求排队；01:06-01:08 风暴后 30 条核连接滞留的同族
# 放大面）。超时（socket.timeout ∈ OSError）按「客户端不可写」由回收路径拆除流。
# 0 = 禁用（保留旧行为，仅供测试/熔断）。缺省 15s 与探测周期对齐：客户端停读
# ≥15s 即判定为不再消费流，拆除后可即刻由 GES 重连（重连延迟 1s）。
SSE_SEND_TIMEOUT_S: float = _env_float("EUREKA_BRIDGE_SSE_SEND_TIMEOUT_S", 15.0)

# 有界 dropping 背压队列容量（2026-08-25 方案C 传输层）：离核最近处丢弃逐 token
# 中间态（delta），队列满时新 delta 直接丢弃并计数；终态/控制事件直通旁路永不丢弃。
# 消费端跟不上时核不阻塞（丢弃而非阻塞），容量先固定不自适应。
EUREKA_SSE_DROP_QUEUE_SIZE: int = _env_int("EUREKA_SSE_DROP_QUEUE_SIZE", 256)

# T-12 修复（2026-08-27 时序故障注入测试族）：wait=true 等待终态上限。
# 此前 asyncio.to_thread(wait_submission_terminal, ..., None) 无超时——
# submission_store.wait_terminal 在 Condition.wait_for 上无限阻塞，客户端断开
# 无探测，handler 线程永久挂起、BoundedSemaphore(BRIDGE_MAX_WORKERS) 槽位泄漏
# （worker 槽耗尽可停摆全桥接）。取值 300s 依据：与核读超时 KERNEL_READ_TIMEOUT=300
# 对齐——单事务等待人类裁决的桥接侧持有上限；超时失败关闭（KernelTimeoutError
# -> 504），事务仍在账本 awaiting_human，可经 /status 端点续查或重新 wait，不丢状态。
GOVERNANCE_WAIT_TIMEOUT_S: int = _env_int("EUREKA_BRIDGE_GOVERNANCE_WAIT_TIMEOUT_S", 300)

# ---- SSE 事件注入：治理请示定向、无归属委派显式广播 -------------------------------
# 治理消费者通过 _sse_bus_publish 注入事件。订阅表保存发起核会话，确保治理请示
# 只发送到正确 Cherry 回合；历史无归属的委派展示事件才使用空会话明确广播。
_active_sse_sinks: dict[str, set[Any]] = defaultdict(set)
_sse_sinks_lock = threading.Lock()

# T-04 修复（2026-08-27）：每会话治理定向事件待投队列（发布时无订阅者的补投缓冲）。
# 容量 64 依据：治理请示为人类裁决节拍的低频事件，64 条/会话覆盖任何现实的订阅
# 重建前突发，同时把每会话滞留内存界在 ~64 帧（KB 级）；溢出丢最旧+warning 可
# 接受——账本 awaiting_human 与 /session/:sid/submissions 轮询是第二证据源，
# 丢帧不丢事务。普通广播事件（无 session_id）不进本队列，语义不变。
GOVERNANCE_PENDING_QUEUE_CAPACITY: int = _env_int("EUREKA_BRIDGE_GOVERNANCE_PENDING_CAPACITY", 64)
_pending_governance_events: dict[str, deque] = defaultdict(deque)


# ---- U6 人机信号网关注入点（S3b Task 3，2026-08-31） --------------------------------
# governance_submit(wait=true) 进入/离开人类裁决等待两时点经 U6 notify 注入
# awaiting_human 可见性信号（此前仅落 bridge.log，人类不可见——第六轮活测实证）。
# 鸭子类型 notify(level, content)，禁止跨模块导入 U6 实现；由编排层（run_bridge）
# 注入真实 U6 模块。未注入时降级 logger.warning，不阻断治理主链路。

# 治理上交等待超时的机器可读错误码（随 504 错误体 error.code 返回）
GOVERNANCE_WAIT_TIMEOUT_ERROR_CODE: str = "SUBMISSION_PENDING_TIMEOUT"

_SIGNAL_GATEWAY: Optional[object] = None


def set_signal_gateway(gateway: object) -> None:
    """注入 U6 人机信号网关（治理等待信号出口；鸭子类型，禁止跨模块导入 U6 实现）。

    与 set_ledger 注入惯例一致：由外部编排层将 U6 模块（或满足
    ``notify(level: str, content: str)`` 鸭子类型的替代实现）注入本接口。
    未注入即默认无 gateway，等待信号降级为日志记录，不阻断。

    Args:
        gateway: 满足 notify(level, content) 鸭子类型的信号出口实例。

    Raises:
        ValueError: 注入对象缺少可调用的 notify 方法，不满足 U6 信号网关鸭子类型。
    """
    global _SIGNAL_GATEWAY
    if not callable(getattr(gateway, "notify", None)):
        raise ValueError(
            f"gateway 类型不合法：'{type(gateway).__name__}' 缺少可调用的 notify 方法，"
            "不满足 U6 信号网关鸭子类型"
        )
    _SIGNAL_GATEWAY = gateway
    logger.info("[INFO] U6 人机信号网关已注入桥接：%s", type(gateway).__name__)


# ---- U6 投递通道接线（S4.5 T6，契约 2.0.0） ----------------------------------------
# U6 publish 的结构化 UiSignal 经本包装注入 SSE bus：信封帧 u6_signal.v2.published
# （复用既有事件帧结构 type/id/data，data=UiSignal JSON——pyi 2.0.0 冻结命名）。
# F-F 选型（变更文档 20260901_模块6_U6投递链路.md §2.4）：复用既有待投队列——
# 经 _sse_bus_publish 定向投递即自动获得「定向 → 全局回退（方案C）→ 每会话待投
# 队列 + 订阅建立补投（T-04）」三层保证，U6 信号不因渲染层短暂未订阅而静默丢。


def _u6_delivery_channel():
    """构造 U6 信号的 SSE bus 投递包装（set_delivery 注入件）。

    同步等待帧写出（微秒级）而非 fire-and-forget：question_card 投递失败必须同步
    上浮到 publish 的失败关闭分级（fire-and-forget 会把失败吞在 loop 线程，违反
    fail-closed 契约）。「非阻塞发布」语义指不等待人类响应、提交一帧即返，不持有
    事件循环。

    S4.5 T8（2026-09-01，线程感知防死锁）：governance_submit 在 _run 协程内
    （全局 loop 线程）与 feed_kernel_event 在 SSE 转发 loop 内同步调用 publish——
    此类场景若经 _run_async 同步等待即死锁（协程排在同一 loop 上永远得不到执行
    权）。检测到运行中 loop 时直调 _sse_bus_publish_sync 同步核心（帧写出微秒级、
    异常原样上浮交 U6 分级），其他线程维持 _run_async 语义。

    Returns:
        deliver(signal_dict) -> None 的投递函数（异常上浮交由 U6 分级处理）。
    """

    def _deliver(signal: dict) -> None:
        session_id = str(signal.get("session_id", "") or "")
        if not session_id:
            # 防御分支：U6 publish 校验已保证 session_id 非空，此处兜底 fail-closed
            raise ValueError("U6 信号缺少 session_id，拒绝匿名投递")
        envelope = {
            "type": "u6_signal.v2.published",
            "id": str(signal.get("signal_id", "") or ""),
            "data": signal,
        }
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            _run_async(_sse_bus_publish(session_id, envelope))
            return
        _sse_bus_publish_sync(session_id, envelope)

    return _deliver


def _wire_u6_delivery() -> None:
    """run_bridge 的 U6 信号出口接线段（提取为函数供测试真实执行，行为与内联等价）。

    S4.5 T6（2026-09-01）：
    - u6.set_ledger(u1)：信号落账数据源（既有语义）；
    - u6.set_delivery(_u6_delivery_channel())：投递通道注入（本任务新增）；
    - set_signal_gateway(u6)：桥接治理等待信号出口（既有语义）；
    - u2_upgrade_reconcile.set_gateway(u6)：**B8 补接线**——T1 §五-1 勘察实证
      生产从未接线（仅测试注入），B8 不可判定升级信号实际降级为日志；接线后
      B8 notify 经 U6 出口落账 U1，且 run_bridge 注入 delivery 后可投 UI。
    """
    from 模块1_治理事件日志 import u1_governance_ledger
    from 模块2_状态投影引擎 import u2_upgrade_reconcile
    from 模块6_人机信号网关 import u6_human_signal_gateway

    u6_human_signal_gateway.set_ledger(u1_governance_ledger)
    u6_human_signal_gateway.set_delivery(_u6_delivery_channel())
    set_signal_gateway(u6_human_signal_gateway)
    u2_upgrade_reconcile.set_gateway(u6_human_signal_gateway)
    logger.info("[INFO] U6 投递通道与 B8 升级出口已完成接线（u6_signal.v2.published）")


def _notify_governance_wait(content: str) -> None:
    """发出治理等待可见性信号（U6 L2：等待人类裁决属人类须知悉的非价值确认）。

    S4.5 T8 起：本函数降级为 _publish_governance_wait_signal 的兜底通道
    （gateway/publish 缺失或 publish 异常时落账降级）；P2a-d 四时点主路径
    已结构化为 awaiting_human / governance_status 信号。

    降级策略（不阻断治理主链路）：
    - gateway 未注入（未调用 set_signal_gateway）→ 记录 warning；
    - 已注入但缺少可调用的 notify 方法 → 记录 warning；
    - notify 自身抛错 → 捕获并 warning（信号出口故障不得影响事务等待）。
    """
    gateway = _SIGNAL_GATEWAY
    if gateway is None:
        logger.warning("[WARN] U6 信号网关未注入（set_signal_gateway），治理等待信号降级为日志记录：%s", content)
        return
    notify = getattr(gateway, "notify", None)
    if not callable(notify):
        logger.warning(
            "[WARN] 已注入 gateway（%s）缺少可调用的 notify 方法，治理等待信号降级为日志记录：%s",
            type(gateway).__name__, content,
        )
        return
    try:
        notify("L2", content)
    except Exception as exc:  # noqa: BLE001 —— 信号出口故障不阻断治理等待
        logger.warning("[WARN] U6 治理等待信号投递失败（降级为日志记录）：%s: %s；内容：%s",
                       type(exc).__name__, exc, content)


def _publish_governance_wait_signal(
    session_id: str,
    submission_id: str,
    state: str,
    reason: str,
    terminal_status: Optional[str] = None,
) -> None:
    """P2a-d 四时点结构化信号（S4.5 T8：awaiting_human UI 可见）。

    经 U6 publish 投递 awaiting_human（state=enter/clear，submission_id 入载荷，
    UiSignal.session_id 寻址）——替代旧 _notify_governance_wait 的无键 L2 落账
    （1.0.0 兼容态 UI 不可见，第六轮活测实证死寂）。终态时点附加 governance_status
    信号（status=事务终态，渲染层治理状态条数据源）。

    投递失败不阻断等待主链路：awaiting_human 在 U6 内部按契约「至少重试一次后
    降级 warn 落账」；本层再兜底捕获（gateway/publish 缺失或格式异常）降级回
    _notify_governance_wait（L2 落账），多请示并发按 submission_id 各自独立
    enter/clear，互不覆盖。
    """
    gateway = _SIGNAL_GATEWAY
    publish = getattr(gateway, "publish", None)
    if not callable(publish):
        _notify_governance_wait(reason)
        return
    try:
        publish({
            "signal_id": "",
            "signal_type": "awaiting_human",
            "level": "L2",
            "session_id": session_id,
            "parent_session_id": None,
            "payload": {"state": state, "submission_id": submission_id, "reason": reason},
            "created_at": "",
        })
        if terminal_status:
            publish({
                "signal_id": "",
                "signal_type": "governance_status",
                "level": "L2",
                "session_id": session_id,
                "parent_session_id": None,
                "payload": {
                    "status": terminal_status,
                    "detail": f"治理上交事务终态：submission_id={submission_id}",
                },
                "created_at": "",
            })
    except Exception as exc:  # noqa: BLE001 —— 等待可见性信号失败不阻断治理等待
        logger.warning("[WARN] awaiting_human 结构化信号投递失败（降级 L2 落账）：%s: %s",
                       type(exc).__name__, exc)
        _notify_governance_wait(reason)


def _resolve_pending_u6_question(
    question_id: str,
    decision: str,
    selected_option: Optional[str] = None,
    comment: Optional[str] = None,
) -> str:
    """决策回传终点钩子：调 u6.resolve(question_id, decision) 唤醒阻塞的 ask_user。

    S4.5 T8（T1 §2.5 三键路由终点）：reply 端点（governance submission / permission）
    收到渲染层提交的 question_id 后调用——渲染卡与决策回传永远同键。

    彻底幂等（2026-09-14，人类裁定；变更文档 20260914_模块0_显式上报补归属与U6幂等.md §2.2）：
    当前产线 submit 走 publish + wait_terminal（无阻塞 ask_user），无匹配条目为**正常**
    情况。U6 `resolve` 对无匹配/重复已改为零副作用空操作（不写 U1 噪声），本钩子据此
    返回**结构化处置语义**（不再回含糊的「唤醒=False」），为未来直连 ask_user 的调用方
    保留唤醒链。

    Returns:
        str: 结构化处置语义（幂等空操作可分辨）——
        - "resolved"：命中 pending ask 并唤醒阻塞线程；
        - "not_applicable"：无匹配 pending ask（含已 resolve/已弹出/空键）——真幂等空操作，零副作用；
        - "unavailable"：网关未注入 / 缺 resolve / 调用异常（降级跳过，不阻断结算链）。

    降级：gateway/resolve 缺失或调用异常仅 warning，不阻断既有账本结算/核转发链。
    """
    if not question_id:
        return "not_applicable"
    gateway = _SIGNAL_GATEWAY
    resolve = getattr(gateway, "resolve", None)
    if not callable(resolve):
        logger.warning(
            "[WARN] U6 信号网关未注入或缺少 resolve，跳过决策回传唤醒：question_id=%s",
            question_id,
        )
        return "unavailable"
    try:
        resolved = resolve(question_id, {
            "decision": decision,
            "selected_option": selected_option,
            "comment": comment,
        })
        if resolved:
            logger.info(
                "[INFO] U6 resolve: resolved（已唤醒阻塞的 ask_user）"
                "question_id=%s decision=%s",
                question_id, decision,
            )
            return "resolved"
        # False = 无匹配 pending ask（当前产线正常路径）——真幂等空操作，零副作用。
        logger.info(
            "[INFO] U6 resolve: not_applicable（无匹配 pending ask——真幂等空操作，"
            "零副作用）question_id=%s decision=%s",
            question_id, decision,
        )
        return "not_applicable"
    except Exception as exc:  # noqa: BLE001 —— 唤醒钩子失败不阻断既有结算链
        logger.warning("[WARN] U6 resolve 决策回传异常（不阻断结算链）：%s: %s",
                       type(exc).__name__, exc)
        return "unavailable"


# ---- 异常映射（U0 异常 -> HTTP 状态码） -------------------------------------------
# 4xx：调用方参数错误（ValueError）；5xx：桥接/U0 侧故障。
# 502 Bad Gateway：核不可达或核返回非 2xx（U0 各连接/投递异常）。
# 504 Gateway Timeout：U0 超时（不重连，直接上抛）。


def error_status(exc: BaseException) -> int:
    """将 U0 异常映射为 HTTP 状态码（4xx/5xx）。"""
    if isinstance(exc, ValueError):
        return 400
    if isinstance(exc, KernelTimeoutError):
        return 504
    if isinstance(exc, (KernelConnectionError, PermissionReplyError, QuestionReplyError, SubagentSpawnError)):
        return 502
    return 500


def _error_payload(exc: BaseException) -> dict:
    """构造 JSON 错误体：含异常类名与 message（TS 侧据此提升诊断可读性）。

    S3b Task 3（P2-4，2026-08-31）：异常实例携带 ``error_code`` 属性时写入
    ``error.code`` 机器可读错误码字段（如 SUBMISSION_PENDING_TIMEOUT）——
    TS/调用方判别超时语义不再依赖 message 文案。增量字段，旧消费方不读无害。
    """
    error: dict = {"name": type(exc).__name__, "message": str(exc)}
    error_code = getattr(exc, "error_code", None)
    if error_code:
        error["code"] = error_code
    return {"error": error}


# ---- 黑盒观测面（f9-blackbox T2/P1，2026-09-18 add-only 补口） ---------------------
# 契约锚点：public/schema/blackbox/probes.registry.json N1–N4（@1.0.0 冻结，只读引用）。
# 纪律（融合稿 §2.3 N2 纪律 1）：活跃度自报制——只允许模块内部真实写入点调
# touch_unit() 自报；本段实现全程零 stat/mtime 调用（机械化断言见 test_u0_blackbox.py），
# 禁止以 events.jsonl / .anchors/*.json 的文件元数据反推活跃度。
# 黑盒不进业务关键路径：本段任何故障只影响观测面，不阻断会话/治理主链路。

_BRIDGE_STARTED_AT_MS: int = int(time.time() * 1000)
BRIDGE_VERSION: str = "EurekaU0Bridge/1.0"  # N1 自报版本（与 _BridgeHandler.server_version 同源）

# N2 自报制活跃度登记表：unit_id -> 末次真实活动时刻（epoch 毫秒）。
# 只允许 touch_unit() 写入；未自报的 Unit 不出现在 /api/blackbox/units 输出中
# （消费侧按 not_instrumented 判 UNKNOWN——融合稿 §2.1「无声明源不得判 ABSENT」）。
_unit_last_seen: dict[str, int] = {}
_unit_last_seen_lock = threading.Lock()

# 跨进程 touch 上报（2026-09-21 变更档 20260921_模块0_touch_unit跨进程HTTP化.md）：
# BRG server 进程 PID（create_bridge_server 时记录）。touch_unit 据此分流——
# BRG 进程内直接写内存（快路径），其他进程经 HTTP POST 上报 BRG 注册表。
_BRIDGE_PID: Optional[int] = None

# N3 账本路径覆盖（仅供测试注入临时账本；生产 None = 按 __file__ 基座解析模块1 默认账本）
_BLACKBOX_LEDGER_PATH: Optional[str] = None

# N2 unitId 合法词表缓存（契约驱动：public/schema/blackbox/snapshot.schema.json
# moduleMatrix.cells[].unitId enum；进程内缓存，契约冻结期内不漂移）
_unit_id_enum_cache: Optional[frozenset] = None


def _blackbox_unit_id_enum() -> Optional[frozenset]:
    """加载 unitId 合法词表（只读 public 契约；契约不可读返回 None = fail-open 仅告警）。"""
    global _unit_id_enum_cache
    if _unit_id_enum_cache is not None:
        return _unit_id_enum_cache
    module_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(module_dir))
    schema_path = os.path.join(project_root, "public", "schema", "blackbox", "snapshot.schema.json")
    try:
        with open(schema_path, "r", encoding="utf-8") as fh:
            schema = json.load(fh)
        enum = (
            schema["properties"]["moduleMatrix"]["properties"]["cells"]["items"]
            ["properties"]["unitId"]["enum"]
        )
        _unit_id_enum_cache = frozenset(str(item) for item in enum)
    except Exception as exc:  # noqa: BLE001 —— 契约不可读不阻断黑盒自报（非关键路径）
        logger.warning("[WARN] blackbox unitId 词表契约加载失败（fail-open 仅告警）: %s: %s",
                       type(exc).__name__, exc)
        return None
    return _unit_id_enum_cache


def touch_unit(unit_id: str) -> None:
    """N2 自报制写入点：模块内部真实写入点调用，登记末次活动时刻（epoch 毫秒）。

    双路径（2026-09-21 变更档 20260921_模块0_touch_unit跨进程HTTP化.md）：本进程
    内存写始终保留；非 BRG 进程追加异步 HTTP 上报（跨进程，见
    _touch_unit_report_cross_process），调用点签名与行为不变。

    Args:
        unit_id: 模块短码，须在 snapshot.schema.json moduleMatrix unitId 枚举内
            （契约驱动校验，不硬编码词表；契约不可读时 fail-open 仅告警，不阻断业务侧）。

    Raises:
        ValueError: unit_id 非非空字符串，或不在契约枚举内（契约可读时）。
    """
    if not isinstance(unit_id, str) or not unit_id:
        raise ValueError("touch_unit 的 unit_id 须为非空字符串")
    enum = _blackbox_unit_id_enum()
    if enum is not None and unit_id not in enum:
        raise ValueError(f"touch_unit 的 unit_id 不在契约枚举内: {unit_id!r}")
    _touch_registry_write(unit_id)
    _touch_unit_report_cross_process(unit_id)


def _touch_registry_write(unit_id: str) -> None:
    """注册表内存写核心（F21 R9-2β：从 touch_unit 提取，供进程内 hook 直投）。"""
    with _unit_last_seen_lock:
        _unit_last_seen[unit_id] = int(time.time() * 1000)


def _install_touch_hook() -> None:
    """把注册表写入函数挂到进程全局槽（F21 R9-2β F1 配套）。

    `python -m` 双模块实例（__main__ / 规范名）下，u1/u2/u3/u6 惰性导入产生的
    第二实例无法直接引用服务实例的注册表；经 ``builtins`` 进程级槽转发，使
    BRG 进程内任何模块实例的 touch 都落到**服务实例**的注册表（零 HTTP、零线程）。
    """
    import builtins

    builtins._EUREKA_BRIDGE_TOUCH_HOOK = _touch_registry_write


def _touch_unit_report_cross_process(unit_id: str) -> None:
    """跨进程上报分派：BRG 进程跳过，其他进程合并 HTTP 转发（F21 R9-2β，2026-10-07）。

    根因（变更档 20260921_模块0_touch_unit跨进程HTTP化.md §一）：模块1/2/3/6 的
    touch 发生在其他进程（各自导入本模块副本），进程内内存写 BRG 永远看不到。

    F21 R9-2β 双修复（变更档 20261007_模块0_桥过载与实例可用性修复.md F1）：
    1. **双模块实例守卫**：`python -m 模块0_核适配层.u0_http_bridge` 运行时，本文件
       存在两个模块实例——`__main__`（create_bridge_server 在其上设 _BRIDGE_PID）与
       u1/u2/u3/u6 惰性导入产生的规范名实例（其 _BRIDGE_PID=None）。仅模块级守卫对
       后者恒放行 ⇒ 桥进程每个治理 touch 自发 HTTP（实测 3160 自连 8770 达 7.4/s，
       SYN_SENT 饱和）。修复：create_bridge_server 追加写 env
       ``EUREKA_BRIDGE_OWNER_PID``（进程级全局，两实例共见），守卫两查——模块级
       _BRIDGE_PID 或 env owner pid == os.getpid() 即短路。env 随子进程继承但
       pid 不同 ⇒ 正当跨进程上报不受影响。
    2. **单 worker 合并**：旧形态每调用 spawn 一线程（25.4/s 峰值 = 每秒 25 线程
       +25 连接）。改为单 daemon worker + pending 集合 + 每单元最小间隔
       TOUCH_MERGE_INTERVAL_S（N2 观测语义为秒级 lastSeen，合并窗无精度损失）。
    """
    if _BRIDGE_PID is not None and os.getpid() == _BRIDGE_PID:
        return
    try:
        _owner_env = int(os.environ.get("EUREKA_BRIDGE_OWNER_PID", "0") or "0")
    except ValueError:
        _owner_env = 0
    if _owner_env and _owner_env == os.getpid():
        # 双模块实例守卫：本进程就是 BRG（env 由 __main__ 实例写入）。touch 经
        # builtins 进程级槽**直投服务实例注册表**（防观测面丢失——第二实例自写
        # 自己的 _unit_last_seen 对服务实例不可见），零 HTTP 零线程。
        import builtins

        _hook = getattr(builtins, "_EUREKA_BRIDGE_TOUCH_HOOK", None)
        if callable(_hook):
            _hook(unit_id)
        return
    with _touch_post_cond:
        _touch_post_pending.add(unit_id)
        if not _touch_post_worker_started:
            _start_touch_post_worker()
        _touch_post_cond.notify_all()


# ---- F21 R9-2β F1/F2：touch 上报合并基建 + 端点节流（2026-10-07） ---------------------
# 标定依据：R9-2α inv §H5（touch 峰值 25.4/s）+ 本批 12s netstat 直方图（3160 自连
# x89 ≈ 7.4/s）。合并间隔 1s / 端点限速 5/s·单元：N2 lastSeen 为秒级观测语义，
# 5/s 上限仍 > 每单元真实活跃率（U1/U2 事件驱动，≤2/s），洪水源被截断而语义无损。
TOUCH_MERGE_INTERVAL_S: float = _env_int("EUREKA_BRIDGE_TOUCH_MERGE_MS", 1000) / 1000.0
BRIDGE_TOUCH_RATE_PER_SEC: int = _env_int("EUREKA_BRIDGE_TOUCH_RATE", 5)

_touch_post_pending: set = set()
_touch_post_last: dict = {}
_touch_post_cond = threading.Condition()
_touch_post_worker_started = False

# 端点节流状态（F2）：unit_id -> 1s 滑窗时间戳队列；超限 202 + 计数（fail-open 保留）
_touch_rate_state: dict[str, deque] = {}
_touch_rate_lock = threading.Lock()
_touch_throttled_total = 0


def _start_touch_post_worker() -> None:
    global _touch_post_worker_started
    _touch_post_worker_started = True
    threading.Thread(target=_touch_post_worker_loop, daemon=True, name="eureka-touch-poster").start()


def _touch_post_worker_loop() -> None:
    while True:
        batch = []
        with _touch_post_cond:
            while not _touch_post_pending:
                _touch_post_cond.wait()
            now = time.monotonic()
            for uid in list(_touch_post_pending):
                if now - _touch_post_last.get(uid, 0.0) >= TOUCH_MERGE_INTERVAL_S:
                    _touch_post_last[uid] = now
                    _touch_post_pending.discard(uid)
                    batch.append(uid)
            if not batch:
                _touch_post_cond.wait(TOUCH_MERGE_INTERVAL_S)
        for uid in batch:
            _touch_unit_post_http(uid)


def _touch_rate_allow(unit_id: str) -> bool:
    """F2 端点节流：每 unitId 1s 滑窗 BRIDGE_TOUCH_RATE_PER_SEC 上限（超限计 dropped）。"""
    global _touch_throttled_total
    now = time.monotonic()
    with _touch_rate_lock:
        window = _touch_rate_state.setdefault(unit_id, deque())
        while window and now - window[0] >= 1.0:
            window.popleft()
        if len(window) >= BRIDGE_TOUCH_RATE_PER_SEC:
            _touch_throttled_total += 1
            return False
        window.append(now)
        return True


def _touch_unit_post_http(unit_id: str) -> None:
    """单次 touch HTTP 上报（仅在 daemon 线程内执行；失败静默）。

    目标地址复用 EUREKA_BRIDGE_HOST/EUREKA_BRIDGE_PORT 环境变量（缺省
    127.0.0.1:8770，与 create_bridge_server 同源）；超时 300ms；黑盒不进
    业务关键路径——BRG 未启动/超时/拒绝一律静默（fail-open 仅影响观测面）。
    """
    try:
        host = os.environ.get("EUREKA_BRIDGE_HOST", BRIDGE_HOST)
        port = os.environ.get("EUREKA_BRIDGE_PORT", str(BRIDGE_PORT))
        url = f"http://{host}:{port}/api/blackbox/units/touch"
        payload = json.dumps({"unitId": unit_id}).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=payload,
            method="POST",
            headers={"Content-Type": "application/json; charset=utf-8"},
        )
        urllib.request.urlopen(request, timeout=0.3).close()
    except Exception:  # noqa: BLE001 —— 观测面 fail-open：上报失败不阻断业务侧
        pass


def _blackbox_units_snapshot() -> dict:
    """N2 输出组装：已自报 Unit 的末次活动时间戳（unitId 升序，rules-0 排序纪律）。"""
    with _unit_last_seen_lock:
        items = [
            {"unitId": unit_id, "lastActivityAtMs": seen_ms}
            for unit_id, seen_ms in sorted(_unit_last_seen.items())
        ]
    return {"units": items, "asOfMs": int(time.time() * 1000)}


def _blackbox_ledger_file() -> str:
    """N3 账本路径解析（__file__ 基座，禁止相对路径；测试经 _BLACKBOX_LEDGER_PATH 注入）。

    E59（F14d/SB8·L1）：EUREKA_LEDGER_PATH env 优先——与 u1_governance_ledger 同一真相源，
    否则多实例的黑盒直读会读到**别的实例账本**。
    """
    if _BLACKBOX_LEDGER_PATH:
        return _BLACKBOX_LEDGER_PATH
    env_path = os.environ.get("EUREKA_LEDGER_PATH")
    if env_path:
        return env_path
    module_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(os.path.dirname(module_dir))
    return os.path.join(project_root, "modules", "模块1_治理事件日志", "data", "events.jsonl")


def _blackbox_ledger_tail(n: int) -> dict:
    """N3 输出组装：治理账本尾部 n 条（seq = 账本物理行号，append-only 天然单调递增）。

    零 stat/mtime 调用（N2 纪律 1 机械化断言面）：逐行读 + 行号计数。
    账本不存在 = 源缺席而非桥接故障：events=[]、seqCursor=None（缺数语义交探针
    判定层裁决，本层不回填默认值、不伪造）；损坏行不静默——跳过并计数
    corruptLines 显式上曝。本层不改写事件内容（改写即失真；脱敏是面板/导出层
    职责，#9 裁决口径）。
    """
    path = _blackbox_ledger_file()
    if not os.path.isfile(path):
        return {"events": [], "seqCursor": None, "corruptLines": 0,
                "asOfMs": int(time.time() * 1000)}
    tail: deque = deque(maxlen=n)
    last_line_no = 0
    corrupt = 0
    with open(path, "r", encoding="utf-8") as fh:
        for line_no, line in enumerate(fh, start=1):
            stripped = line.strip()
            if not stripped:  # 跳过空行（含末尾换行产生的空行），行号计数保持物理口径
                continue
            last_line_no = line_no
            try:
                record = json.loads(stripped)
            except json.JSONDecodeError:
                corrupt += 1
                continue
            if isinstance(record, dict):
                tail.append({"seq": line_no, "event": record})
            else:
                corrupt += 1
    return {
        "events": list(tail),
        "seqCursor": last_line_no or None,
        "corruptLines": corrupt,
        "asOfMs": int(time.time() * 1000),
    }


def _blackbox_pending_submissions() -> dict:
    """N4 输出组装：Madoka 投影中 awaiting_human 事务清单（只读元数据，无 payload）。

    隐私口径（#9 裁决）：只输出元数据字段，信封 payload（可能含路径/提示词片段）
    不出观测面。按 updatedAt 升序（rules-0 排序纪律）。

    实现注记：SubmissionStore 无公开 pending 枚举查询面，经同模块
    u0_governance_consumer._submission_store() 取账本实例后锁内深拷贝投影
    （只读、不改状态）；公开查询面补口已登记为变更文档
    20260918_模块0_黑盒后端补口.md 未闭合项 U-1。
    """
    store = _gov_consumer._submission_store()
    with store._lock:
        items = [
            {
                "submissionId": str(entry.get("submission_id") or ""),
                "sessionId": str(entry.get("session_id") or ""),
                "status": str(entry.get("status") or ""),
                "version": int(entry.get("version") or 0),
                "updatedAt": str(entry.get("updated_at") or ""),
            }
            for entry in store._projection.values()
            if entry.get("status") == "awaiting_human"
        ]
    items.sort(key=lambda item: item["updatedAt"])
    return {"pending": items, "pendingCount": len(items), "asOfMs": int(time.time() * 1000)}


# ---- HTTP handler ----------------------------------------------------------------


# 2026-08-25 子会话消息 TTL 缓存（B 优化）：对 fetch_session_messages 的响应加 5s
# TTL 缓存，消除重复点击/轮询的核端重复序列化开销。运行中会话内容会变，但 5s 内
# 的过期风险可接受（轮询间隔 1s，最多多等 5s 看到新消息）；已闭合会话内容固定，
# 缓存完全安全。
# D-T9B-1 收束（2026-09-27）：缓存只供/只写**非空**结果——空结果被缓存后，核在
# TTL 窗口内死亡时桥会供出陈旧 200-empty（核不可达被消费侧误判 confirmed-empty）。
_message_cache: dict = {}  # session_id -> (timestamp, data)
_MESSAGE_CACHE_TTL = 5.0  # 秒


# ---- D-T9B-1 止血（2026-09-27，变更档 20260927_模块0_桥历史端点核不可达错误语义.md） ----
# 桥历史端点的 200-empty 唯二合法来源 = 核双源原始确证空（confirmed-empty）；
# 其余一切「取不到」形态（核不可达/会话未知/投影过滤为空/旧 API 形状漂移/缓存
# 陈旧空）必须返回错误——cherry 三值消费语义把桥 200 空数组判为 confirmed-empty
# （允许清空本地），200-empty 冒充确证空 = E3 类「取不到被当作确证空」桥侧复辟。


class KernelHistoryUnverifiableError(KernelConnectionError):
    """历史空结果未经核原始应答双源确证，拒绝 200-empty（继承 -> 自动映射 502）。"""


async def _verify_history_confirmed_empty(session_id: str) -> None:
    """空历史的确证闸：仅「新 API 空 list + 旧 API data 空 list」放行 confirmed-empty。

    fetch_session_messages 返回空列表存在三类「非确证空」来源（读码实证，
    红归因锚 evidence/T9B/b2b_red_anchor.md）：
    1. 新 API 有真实消息但全部投影失败（_project_message 过滤为空，shape 漂移）；
    2. 旧 API 应答形状漂移（非 dict / data 非 list -> return []）；
    3. 核不可达/会话未知的竞态窗口（连接在拉取与应答之间状态翻转）。
    本函数对核做**原始回查**（不经投影），任一形态异常即抛错：
    - 核不可达 / 非 2xx（含 404 会话未知）/ 超时：沿 _request_json 异常上浮
      （KernelConnectionError -> 502 / KernelTimeoutError -> 504）；
    - 原始载荷与「空」矛盾（新 API 非空 list / 旧 API data 非空）或形状不可判
      （新 API 非 list / 旧 API 无 data list）：KernelHistoryUnverifiableError -> 502。

    私有面使用登记：_request_json 为 u0_kernel_adapter 私有函数，同包内使用
    （先例：_gov_consumer._submission_store()，见 _blackbox_pending_submissions
    注记）；桥接仍只经 adapter 接口碰核，不新增 httpx 依赖（保薄封装断言）。
    """
    raw_new = await _kernel_cfg._request_json("GET", f"/session/{session_id}/message")
    if not isinstance(raw_new, list) or raw_new:
        raise KernelHistoryUnverifiableError(
            f"历史空结果不可确证：新 API /session/{session_id}/message 原始应答非空或非 list"
            f"（投影过滤/shape 漂移/竞态嫌疑），拒绝 200-empty"
        )
    raw_legacy = await _kernel_cfg._request_json("GET", f"/api/session/{session_id}/message")
    legacy_data = raw_legacy.get("data") if isinstance(raw_legacy, dict) else None
    if not isinstance(legacy_data, list) or legacy_data:
        raise KernelHistoryUnverifiableError(
            f"历史空结果不可确证：旧 API /api/session/{session_id}/message 原始应答"
            f"无空 data list（形状漂移/取不到嫌疑），拒绝 200-empty"
        )


class _BridgeHandler(BaseHTTPRequestHandler):
    """桥接请求处理器：路由匹配 -> _run_async 调 U0 async 函数 -> 响应。"""

    server_version = "EurekaU0Bridge/1.0"
    # HTTP/1.0：SSE 长连接保持（无 Content-Length 下连接维持），客户端断开即停
    protocol_version = "HTTP/1.0"
    # F21 R17-B1 [γ]：声明支持 keep-alive per-request 槽模型——server 据此启用
    # 连接准入 + 按请求 worker 槽（自定义/嵌入 handler 不声明即保持旧 per-connection 语义）。
    eureka_per_request_slots = True

    # (路径正则, HTTP 方法, 处理函数名)
    _ROUTES = [
        (re.compile(r"^/api/session$"), "POST", "_handle_create_session"),
        (re.compile(r"^/api/session/(?P<sid>[^/]+)/prompt$"), "POST", "_handle_send_prompt"),
        (re.compile(r"^/api/session/(?P<sid>[^/]+)/interrupt$"), "POST", "_handle_interrupt_session"),
        (re.compile(r"^/api/session/(?P<sid>[^/]+)/message$"), "GET", "_handle_fetch_session_messages"),
        (
            re.compile(r"^/api/session/(?P<sid>[^/]+)/permission/(?P<rid>[^/]+)/reply$"),
            "POST",
            "_handle_reply_permission",
        ),
        (
            re.compile(r"^/api/session/(?P<sid>[^/]+)/question/(?P<rid>[^/]+)/reply$"),
            "POST",
            "_handle_reply_question",
        ),
        (re.compile(r"^/api/event$"), "GET", "_handle_sse"),
        # 治理端点（S2 运行时接入：断面查询 / B7 锚点三方对账 / agent 显式上报 checkpoint）
        (re.compile(r"^/api/governance/cross-section$"), "GET", "_handle_cross_section"),
        (re.compile(r"^/api/governance/reconcile$"), "POST", "_handle_reconcile"),
        (re.compile(r"^/api/governance/checkpoint$"), "GET", "_handle_checkpoint"),
        # S3a Task 11 治理上交（submit）→ Madoka 编排 → 人类裁决 → 直调治理代理
        (re.compile(r"^/api/governance/submit$"), "POST", "_handle_governance_submit"),
        (
            re.compile(r"^/api/governance/submission/(?P<sid>[^/]+)/reply$"),
            "POST",
            "_handle_submission_reply",
        ),
        (
            re.compile(r"^/api/governance/submission/(?P<sid>[^/]+)/status$"),
            "GET",
            "_handle_submission_status",
        ),
        # S3b 回传修复（2026-08-21）：按治理子会话 id 反查事务（召回入口）
        (
            re.compile(r"^/api/governance/child/(?P<sid>[^/]+)/status$"),
            "GET",
            "_handle_child_submission_status",
        ),
        # 停止全停（2026-08-24 人类裁决）：中断治理子会话 + 事务落 execution_failed（人类中止）
        (
            re.compile(r"^/api/governance/child/(?P<sid>[^/]+)/interrupt$"),
            "POST",
            "_handle_child_interrupt",
        ),
        # S3b 可见性修复（2026-08-24）：按发起会话列出上交（渲染层轮询数据源）
        (
            re.compile(r"^/api/governance/session/(?P<sid>[^/]+)/submissions$"),
            "GET",
            "_handle_session_submissions",
        ),
        (
            re.compile(r"^/api/governance/submission/(?P<sid>[^/]+)/execution$"),
            "POST",
            "_handle_submission_execution",
        ),
        # 黑盒观测端点（f9-blackbox T2/P1，2026-09-18 add-only 补口；只读；
        # 契约锚点 probes.registry.json N1–N4；与既有 17 条路由路径前缀不相交）
        (re.compile(r"^/healthz$"), "GET", "_handle_healthz"),
        (re.compile(r"^/api/blackbox/units$"), "GET", "_handle_blackbox_units"),
        (re.compile(r"^/api/blackbox/ledger-tail$"), "GET", "_handle_blackbox_ledger_tail"),
        (re.compile(r"^/api/blackbox/pending$"), "GET", "_handle_blackbox_pending"),
        # touch 跨进程上报端点（2026-09-21 变更档 20260921_模块0_touch_unit跨进程HTTP化.md）：
        # 其他进程的 touch_unit() 经此写 BRG 注册表；黑盒端点自身不 touch（防轮询自嗨）
        (re.compile(r"^/api/blackbox/units/touch$"), "POST", "_handle_blackbox_units_touch"),
        # 门控 busy 腿核真相端点（2026-09-24 变更档 20260924_模块0_门控活跃信号核真相派生修复.md D-B6-F）：
        # 尾部 append（路由正序匹配且与既有模式不相交，位置无行为影响；守 test_u0_blackbox 冻结 17 条在前约定）
        (re.compile(r"^/api/session/status$"), "GET", "_handle_session_status"),
        # question 拒绝出口端点（2026-10-17 变更档 20261017_模块0_U0契约回传载荷扩展.md，f23 E5b-3）：
        # 尾部 append（同上约定）；核 /question/:rid/reject 桥接暴露面
        (
            re.compile(r"^/api/session/(?P<sid>[^/]+)/question/(?P<rid>[^/]+)/reject$"),
            "POST",
            "_handle_reject_question",
        ),
    ]

    # ---- 基础 IO ---------------------------------------------------------------

    def log_message(self, fmt: str, *args: Any) -> None:  # 覆盖默认 stderr 日志，走统一 logger
        logger.info("%s - %s", self.address_string(), fmt % args)

    def log_request(self, code: Any = "-", size: Any = "-") -> None:
        """F21 R9-2β F3（2026-10-07）请求行分级：观测面端点降 DEBUG。

        /healthz 与 /api/blackbox/* 在多实例下构成高频观测流量（实测 healthz
        17.3/s + touch 25.4/s 峰值，每行同步 append 是 460MB 日志与请求线程
        IO 占用的直接来源）；降 DEBUG 后 INFO 级不再落盘（排障时可调
        EUREKA_BRIDGE_LOG_LEVEL=DEBUG 打开）。业务请求行保持 INFO。
        """
        path_only = (self.path or "").split("?", 1)[0]
        level = logger.debug if (path_only == "/healthz" or path_only.startswith("/api/blackbox/")) else logger.info
        level('"%s" %s %s', self.requestline, code, size)

    # ---- F21 R17-B1 [γ]：keep-alive 连接生命周期与 per-request 槽位 ------------------

    def setup(self) -> None:
        super().setup()
        # 连接级状态初始化（R17-B1）：租约 / 请求槽标志 / SSE token 标志 / 请求计数。
        self._lease: Optional[_AdmissionLease] = None
        self._req_slot_held = False
        self._sse_token_held = False
        self._body_read_bytes = 0
        self._ka_requests_served = 0
        registry = getattr(self.server, "_lease_registry", None)
        if registry is not None:
            # 连接线程已在 _run_bounded 登记租约（同线程取回；SSE α 移交用）。
            self._lease = registry.get(threading.get_ident())

    def handle(self) -> None:
        """[γ]：keep-alive 开启时升级 HTTP/1.1 + 设空闲回收超时；off = 逐字节旧行为。

        空闲超时作用于连接套接字的读：静默等待下一请求超时（或对端关闭）后由
        BaseHTTPRequestHandler 的 TimeoutError 分支收尾（close_connection=True）。
        """
        if bool(getattr(self.server, "_keepalive_enabled", False)):
            self.protocol_version = "HTTP/1.1"
            idle_s = float(BRIDGE_KEEPALIVE_IDLE_TIMEOUT_S)
            if idle_s > 0:
                try:
                    self.connection.settimeout(idle_s)
                except OSError:
                    pass
        super().handle()

    def log_error(self, fmt: str, *args: Any) -> None:
        """[γ]：空闲超时关闭计数（BaseHTTPRequestHandler 超时路径经本回调留痕）。"""
        try:
            msg = fmt % args if args else str(fmt)
        except Exception:  # noqa: BLE001 —— 格式化失败不影响日志路径
            msg = str(fmt)
        if "timed out" in msg.lower():
            metrics = getattr(self.server, "_metrics", None)
            if metrics is not None:
                metrics.mark_keepalive_idle_closed()
        super().log_error(fmt, *args)

    def _per_request_mode(self) -> bool:
        return bool(getattr(self.server, "_per_request_slots", False))

    def parse_request(self) -> bool:
        """[γ]：请求解析成功后按请求领取 worker 槽（空闲窗口不占槽）。"""
        ok = super().parse_request()
        if ok and self._per_request_mode():
            server = self.server
            server._acquire_worker_slot()
            self._req_slot_held = True
            if self._ka_requests_served > 0:
                metrics = getattr(server, "_metrics", None)
                if metrics is not None:
                    metrics.mark_keepalive_request()
            self._ka_requests_served += 1
            self._body_read_bytes = 0
        return ok

    def handle_one_request(self) -> None:
        """[γ]：请求收尾释放槽位 + 排水未读体（防残余 body 被解析为下一请求）。"""
        self._body_read_bytes = 0
        try:
            super().handle_one_request()
        finally:
            self._release_req_slot()
            self._drain_unread_body()

    def _release_req_slot(self) -> None:
        if getattr(self, "_req_slot_held", False):
            self._req_slot_held = False
            self.server._release_worker_slot()

    def _drain_unread_body(self) -> None:
        """[γ]：keep-alive 连接未读请求体排水（上限外直接关连接——防谎报长度阻塞）。"""
        if not self._per_request_mode() or self.close_connection:
            return
        headers = getattr(self, "headers", None)
        if headers is None:
            return
        try:
            total = int(headers.get("Content-Length", "0") or "0")
        except ValueError:
            self.close_connection = True
            return
        remaining = total - getattr(self, "_body_read_bytes", 0)
        if remaining <= 0:
            return
        if remaining > _KEEPALIVE_MAX_DRAIN_BYTES:
            self.close_connection = True
            return
        try:
            self.rfile.read(remaining)
        except OSError:
            self.close_connection = True

    def _handoff_worker_quota(self) -> None:
        """[α]：SSE 核订阅就绪后的槽位移交（worker 配额归还一次，幂等）。

        - per-request 模式：释放本请求的 worker 槽（连接继续持有连接准入槽）；
        - 旧 per-connection 模式：释放连接租约的 worker 槽（_run_bounded 收尾为 no-op）。
        """
        if self._req_slot_held:
            self._release_req_slot()
        lease = getattr(self, "_lease", None)
        if lease is not None and lease.kind == _AdmissionLease.WORKER:
            lease.release()

    def _coalesced_read(self, key: str, fn: Any, cacheable: Any = None) -> Any:
        """[β]：经微合流器执行只读计算（无合流器 = 逐字节旧行为，直调）。"""
        coalescer = getattr(self.server, "_read_coalescer", None)
        if coalescer is None:
            return fn()
        return coalescer.run(key, fn, cacheable=cacheable)

    def _read_json_body(self) -> dict:
        """读取并解析 JSON 请求体；空 body 返回 {}；非 JSON 抛 ValueError（映射 400）。

        [γ] 记录已读字节数（_body_read_bytes）：keep-alive 收尾时据此排水未读残余。
        """
        try:
            length = int(self.headers.get("Content-Length", "0") or "0")
        except ValueError:
            raise ValueError("Content-Length 非法")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        self._body_read_bytes = getattr(self, "_body_read_bytes", 0) + len(raw)
        if not raw:
            return {}
        try:
            data = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError) as exc:
            raise ValueError("请求体不是合法 JSON") from exc
        if not isinstance(data, dict):
            raise ValueError("请求体必须是 JSON 对象")
        return data

    def _send_json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_success(self, result: Optional[dict]) -> None:
        """成功响应：非 None 结果包 {"data": ...}（与 opencode serve 同构）；None 返回 200 空 body。"""
        if result is None:
            self.send_response(200)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        self._send_json(200, {"data": result})

    def _send_error(self, exc: BaseException) -> None:
        self._send_json(error_status(exc), _error_payload(exc))

    # ---- 路由分发 --------------------------------------------------------------

    def _dispatch(self, method: str) -> None:
        parsed = urlsplit(self.path)
        path = parsed.path
        query = {key: values[0] for key, values in parse_qs(parsed.query).items() if values}
        for pattern, route_method, handler_name in self._ROUTES:
            if route_method != method:
                continue
            match = pattern.match(path)
            if match:
                try:
                    # N2 U0 自报（f9-blackbox 存量 U-2 补埋，2026-09-21）：非黑盒
                    # 观测端点的已路由请求 = 桥接真实活动（黑盒端点自身不 touch，
                    # 防面板轮询自嗨刷新 U0 活跃度）。
                    if not handler_name.startswith(("_handle_healthz", "_handle_blackbox_")):
                        try:
                            touch_unit("U0")
                        except Exception:
                            pass
                    handler = getattr(self, handler_name)
                    params = match.groupdict()
                    params["_query"] = query
                    handler(params)
                except (BrokenPipeError, ConnectionResetError):
                    pass  # 客户端提前断开，静默结束
                except Exception as exc:  # noqa: BLE001 —— 桥接边界：一切异常映射为 4xx/5xx
                    logger.error("[ERROR] 桥接处理异常 %s %s: %s: %s", method, path, type(exc).__name__, exc)
                    try:
                        self._send_error(exc)
                    except OSError:
                        pass
                return
        self._send_json(404, _error_payload(ValueError(f"桥接未暴露端点: {method} {path}")))

    def do_GET(self) -> None:
        self._dispatch("GET")

    def do_POST(self) -> None:
        self._dispatch("POST")

    # ---- 端点实现（薄封装：直接调 u0_kernel_adapter async 函数） -------------------

    def _handle_create_session(self, _params: dict) -> None:
        """POST /api/session -> create_session（薄封装：透传 id/agent/model）。"""

        async def _run(body: dict) -> Optional[dict]:
            # model 对齐核 Model.Ref（{id, providerID, variant?}），透传后核绑定该模型；
            # location 不在 U0 create_session 契约内（pyi: session_id/agent/model），桥接不承载。
            session_id = body.get("id")
            agent = body.get("agent")
            model = body.get("model")
            result = await create_session(session_id=session_id, agent=agent, model=model)
            return dict(result)

        body = self._read_json_body()
        self._send_success(_run_async(_run(body)))

    def _handle_session_status(self, _params: dict) -> None:
        """GET /api/session/status -> fetch_busy_session_ids（核真相 busy id 全集，D-B6-F）。

        E17 门控主会话活跃信号的核真相源：桥接直驱回合（与产品 sendKernelPrompt 同
        端点）不经渲染层 relay，核 GET /session/status 是驱动方无关权威。薄封装——
        异常映射走既有 U0 异常 -> 4xx/5xx 管道（消费侧 fail-closed 由 TS 门控承载）。

        F21 R17-B1 [β]：微合流（全局键；成功载荷 = list，异常/非 list 不缓存）。
        """

        async def _run() -> Optional[list]:
            return await fetch_busy_session_ids()

        result = self._coalesced_read(
            "session-status",
            lambda: _run_async(_run()),
            cacheable=lambda r: isinstance(r, list),
        )
        self._send_success(result)

    def _handle_send_prompt(self, params: dict) -> None:
        """POST /api/session/:sid/prompt -> send_prompt（body: {"prompt": {"text": ...}, "agent"?}）。"""

        async def _run(session_id: str, body: dict) -> Optional[dict]:
            prompt_obj = body.get("prompt")
            text = prompt_obj.get("text") if isinstance(prompt_obj, dict) else None
            if not isinstance(text, str) or not text:
                raise ValueError("请求体缺少 prompt.text（非空字符串）")
            raw_agent = body.get("agent")
            agent = raw_agent if isinstance(raw_agent, str) and raw_agent else None
            result = await send_prompt(session_id, text, agent=agent)
            return dict(result)

        body = self._read_json_body()
        self._send_success(_run_async(_run(params["sid"], body)))

    def _handle_reply_permission(self, params: dict) -> None:
        """POST /api/session/:sid/permission/:rid/reply -> reply_permission（body: {"reply", "message"?, "question_id"?}）。

        S3a Task 3（EC-7 闭环）：reply 命中治理侧挂起登记（_PENDING_ASK）时，先落 U1
        人类裁决事件（source=人类裁决, closure_status=已闭合），再透传核 reply——
        reply 转发语义不变（复用既有端点，不加新端点；/question/:rid/reply 端点保留
        为核原生 question 事件通道，O-1：核原生 question.asked 生产流存在）。

        S4.5 T8（决策回传对齐）：body 增携可选 question_id（渲染层 U6 请示卡提交
        载荷，T1 §2.5 三键路由主键）——透传核 reply 后调 u6.resolve(question_id)
        唤醒阻塞的 ask_user（现产线 permission ask 无阻塞注册，幂等 False 安全）。
        """

        async def _run(session_id: str, request_id: str, body: dict) -> Optional[dict]:
            decision = body.get("reply")
            if not isinstance(decision, str) or not decision:
                raise ValueError("请求体缺少 reply（once/always/reject 三值）")
            message = body.get("message")
            # EC-7 人类裁决落 U1：once/always -> allow（批准），reject -> deny（拒绝）。
            # 仅命中 _PENDING_ASK 登记（确为 EC-7 挂起的请示）时落账；A3 deny 的
            # reject / 透传 once 非人类裁决，不落账（TS 侧规则引擎落账已覆盖）。
            # S3a Task 6：scope 透传 reply 原文（once/always）——批准标记生效范围
            # （once=仅本次免弹卡 / always=持续有效）；reject 无 scope（deny 不登记）。
            human_decision = "allow" if decision in ("once", "always") else "deny"
            try:
                governance_resolve_human_decision(
                    request_id,
                    human_decision,
                    rationale=message,
                    scope=decision if decision in ("once", "always") else None,
                )
            except Exception as exc:  # noqa: BLE001 —— 落账失败不阻断 reply 转发
                logger.warning("[WARN] EC-7 人类裁决落账异常（不阻断转发）: %s: %s",
                               type(exc).__name__, exc)
            await reply_permission(session_id, request_id, decision, message=message)
            # S4.5 T8：U6 决策回传终点钩子（ask_ 分支转发后调用，pyi resolve 契约）。
            _resolve_pending_u6_question(
                str(body.get("question_id") or ""),
                human_decision,
                selected_option=message if isinstance(message, str) and message else None,
                comment=message if isinstance(message, str) and message else None,
            )
            return None

        body = self._read_json_body()
        self._send_success(_run_async(_run(params["sid"], params["rid"], body)))

    def _handle_reply_question(self, params: dict) -> None:
        """POST /api/session/:sid/question/:rid/reply -> reply_question_answers（body: {"answers": string[][]}）。

        f23 E5b-3（2026-10-17，变更档 20261017_模块0_U0契约回传载荷扩展.md）：接受完整
        `string[][]`（按题序、每题标签数组；多选 = 多标签；自定义填空文本作元素）并透传
        ——修前仅取 `answers[0][0]` 单串（多题/多选/填空降维丢失）。旧单串形态
        `{"answers": [["x"]]}` 语义不变（向后兼容：同结构同投递）。
        形状非法 -> ValueError -> 400（fail-closed，不向核投递降维/冒充载荷）。
        """

        async def _run(session_id: str, request_id: str, body: dict) -> Optional[dict]:
            answers = body.get("answers")
            if not isinstance(answers, list) or not answers:
                raise ValueError("请求体缺少 answers（核契约 string[][] 结构，按题序）")
            for row in answers:
                if not isinstance(row, list) or any(not isinstance(label, str) for label in row):
                    raise ValueError("answers 须为 string[][]（每题一个标签数组）")
            await reply_question_answers(session_id, request_id, answers)
            return None

        body = self._read_json_body()
        self._send_success(_run_async(_run(params["sid"], params["rid"], body)))

    def _handle_reject_question(self, params: dict) -> None:
        """POST /api/session/:sid/question/:rid/reject -> reject_question（无 payload）。

        f23 E5b-3（2026-10-17）：人类「拒绝回答」出口——核侧 pending 移除并向模型
        投递 RejectedError（"The user dismissed this question"），agent 继续判断。
        """

        async def _run(session_id: str, request_id: str) -> Optional[dict]:
            await reject_question(session_id, request_id)
            return None

        self._send_success(_run_async(_run(params["sid"], params["rid"])))

    def _handle_interrupt_session(self, params: dict) -> None:
        """POST /api/session/:sid/interrupt -> interrupt_session（无 payload，200 空 body）。

        S3a Task 7：interrupt 入桥接（U0 契约 1.1.0），TS 用户取消路径不再直连核。
        """

        async def _run(session_id: str) -> Optional[dict]:
            await interrupt_session(session_id)
            return None

        self._send_success(_run_async(_run(params["sid"])))

    def _handle_fetch_session_messages(self, params: dict) -> None:
        """GET /api/session/:sid/message -> fetch_session_messages（历史消息投影列表）。

        S3a Task 7：message 入桥接（U0 契约 1.1.0），响应 {"data": [...]} 与 opencode
        serve 投影端点同构（每条含 id/type/content/time/model 子集）。
        2026-08-25 B 优化：5s TTL 缓存——消除重复点击/轮询的核端重复序列化开销。
        D-T9B-1（2026-09-27）：200-empty 必须经核双源原始确证（禁冒充
        confirmed-empty）；缓存只供/只写非空结果（陈旧空会遮蔽核死亡）。
        """

        async def _run(session_id: str) -> Optional[dict]:
            now = time.time()
            cached = _message_cache.get(session_id)
            if cached and (now - cached[0]) < _MESSAGE_CACHE_TTL and cached[1]:
                return cached[1]
            result = await fetch_session_messages(session_id)
            if not result:
                # D-T9B-1：空结果先确证再返回——非确证空抛错 -> 502/504，
                # cherry 按 fetch-error -> unavailable 分流（本地保留）。
                await _verify_history_confirmed_empty(session_id)
                return result
            _message_cache[session_id] = (now, result)
            return result

        self._send_success(_run_async(_run(params["sid"])))

    def _handle_cross_section(self, _params: dict) -> None:
        """GET /api/governance/cross-section -> 当前状态断面（U2 B1 投影，"做到哪了"）。"""

        async def _run() -> Optional[dict]:
            return governance_cross_section()

        self._send_success(_run_async(_run()))

    def _handle_reconcile(self, _params: dict) -> None:
        """POST /api/governance/reconcile -> B7 锚点三方对账（源 A/B/C 比对结果）。"""

        async def _run() -> Optional[dict]:
            return governance_reconcile()

        self._send_success(_run_async(_run()))

    def _handle_checkpoint(self, _params: dict) -> None:
        """GET /api/governance/checkpoint?ref=S2:步N&process=...&decision=...

        agent 显式上报 checkpoint（2026-08-11：内核无 task 工具的替代机制）——
        引导 agent 每完成一步后用 webfetch 调此端点，桥接拉起 Homura 写锚点，
        实现"agent 显式请求 Homura"的治理可见性。query 参数 UTF-8 解码。
        """
        from urllib.parse import parse_qs, unquote

        query = self.path.split("?", 1)[1] if "?" in self.path else ""
        params = {k: (v[0] if v else "") for k, v in parse_qs(query).items()}
        ref = params.get("ref", "")
        process = unquote(params.get("process", ""))
        decision = unquote(params.get("decision", ""))

        async def _run() -> Optional[dict]:
            return await governance_request_checkpoint(ref, process, decision)

        self._send_success(_run_async(_run()))

    def _handle_governance_submit(self, _params: dict) -> None:
        """POST /api/governance/submit -> 治理上交（统一信封，body = 信封 JSON，支持 wait 等待终态）。

        S3a Task 11（治理上交 tool 编排）：主线程 agent 主动「上交」契约变更/状态锚点，
        桥接收信封 → Madoka 校验 + 组装独立治理请示（governance_question）→ 注入 SSE
        主线流（TS 渲染特殊请示卡）→ 登记 pending（人类裁决 reply 时分流）。

        S3a 增量（2026-08-15）：信封顶层 `wait` 字段（默认 false）——true 时本端点
        阻塞直到人类裁决完成（批准还须等 Geass/Homura 执行终态）再返回最终信号。
        T-12 修复（2026-08-27）：等待有上限 GOVERNANCE_WAIT_TIMEOUT_S（300s，与核
        读超时对齐）——此前无超时，永不到终态事务会让 handler 线程永久挂起、
        泄漏有界线程池槽位；超时失败关闭 KernelTimeoutError -> 504，事务仍在账本
        可经 /status 续查。语义落在端点层，不依赖发起方式（自定义 tool 或
        bash/webfetch 直调均生效）。
        """
        body = self._read_json_body()
        session_id = str(body.pop("session_id", "") or "")
        if not session_id:
            raise ValueError("治理上交缺少发起会话 session_id，拒绝匿名请示投递")

        async def _run() -> Optional[dict]:
            result = governance_submit(body, session_id=session_id)
            if not result.get("wait"):
                return result
            # wait=true 有上限等待（T-12）：超时失败关闭而非永久悬挂；事务未结算
            # 仍持账本 awaiting_human，可经 /status 端点续查或重新 wait。
            submission_id = str(result.get("submission_id") or "")
            # S4.5 T8（P2a 进入等待时点）：awaiting_human(state=enter) 结构化信号
            # ——UI「等待人类裁决」可见（此前仅落账，第六轮活测实证 UI 全程死寂）。
            _publish_governance_wait_signal(
                session_id, submission_id, "enter",
                f"治理上交进入人类裁决等待（等待上限 {GOVERNANCE_WAIT_TIMEOUT_S}s，"
                "状态 awaiting_human）",
            )
            waited = await asyncio.to_thread(
                governance_wait_submission_terminal, submission_id, GOVERNANCE_WAIT_TIMEOUT_S
            )
            if not waited.get("ok"):
                # S3b Task 3（P2-4）：超时判别去字符串匹配，改结构化判据——
                # 核 wait_submission_terminal 超时返回 ok=False + 事务快照（status
                # 键存在，如 awaiting_human）；异常路径返回 ok=False 无 status 键。
                # 「status 键存在」= 核确认事务仍在处理中 = 等待超时（504）。
                message = str(waited.get("message") or "")
                status = waited.get("status")
                # 兜底：旧版核响应无结构化 status 字段时退回文案子串判别（仅此一处
                # 保留字符串匹配，新核一律走上面的结构化分支）。
                is_pending = status is not None or "尚未完成" in message
                if is_pending:
                    # P2b 超时时点：等待态消散（事务仍 awaiting_human 可续查）。
                    _publish_governance_wait_signal(
                        session_id, submission_id, "clear",
                        f"治理上交等待人类裁决超时（{GOVERNANCE_WAIT_TIMEOUT_S}s 未决，"
                        "事务仍 awaiting_human，可经 /status 续查或重新 wait）",
                    )
                    timeout_exc = KernelTimeoutError(
                        f"治理上交等待终态超时（{GOVERNANCE_WAIT_TIMEOUT_S}s），事务未结算: {submission_id}"
                    )
                    # 机器可读错误码：随 504 错误体 error.code 返回（见 _error_payload）
                    timeout_exc.error_code = GOVERNANCE_WAIT_TIMEOUT_ERROR_CODE  # type: ignore[attr-defined]
                    raise timeout_exc
                # P2c 等待失败时点：等待态消散（失败关闭）。
                _publish_governance_wait_signal(
                    session_id, submission_id, "clear",
                    f"治理上交等待失败，原因={message}",
                )
                raise RuntimeError(f"治理上交等待失败: {message}")
            # P2d 终态时点（裁决到达/执行终态）：等待态消散 + 治理状态条终态可见。
            _publish_governance_wait_signal(
                session_id, submission_id, "clear",
                f"治理上交人类裁决等待结束，终态={waited.get('status')}",
                terminal_status=str(waited.get("status") or ""),
            )
            return waited

        self._send_success(_run_async(_run()))

    def _handle_submission_reply(self, params: dict) -> None:
        """POST /api/governance/submission/:sid/reply -> 人类裁决分流（body: {"decision", "rationale"?, "question_id"?}）。

        decision=allow → 直调 Geass（contract）/ Homura（anchor）实质执行；
        decision=deny → 软拒绝，理由返回发起方主线程。

        S4.5 T8（决策回传对齐，T1 §四.4 8 跳终点保留 + u6.resolve 唤醒）：body 增携
        可选 question_id（渲染层 U6 请示卡提交载荷）——账本结算链完成后调
        u6.resolve(question_id, decision) 唤醒阻塞的 ask_user（结算先行：仅当决策
        真实落账后才唤醒，避免结算失败却已放行等待方的半结算形态；现产线 submit
        走 publish + wait_terminal 无阻塞注册，resolve 幂等 False 安全）。
        """
        body = self._read_json_body()
        submission_id = params["sid"]

        async def _run() -> Optional[dict]:
            decision = body.get("decision")
            if decision not in ("allow", "deny"):
                raise ValueError("请求体 decision 须为 allow/deny")
            rationale = body.get("rationale") or ""
            result = governance_resolve_submission_decision(submission_id, decision, rationale)
            _resolve_pending_u6_question(
                str(body.get("question_id") or ""),
                decision,
                selected_option=None,
                comment=rationale if rationale else None,
            )
            return result

        self._send_success(_run_async(_run()))

    def _handle_submission_status(self, params: dict) -> None:
        """GET /api/governance/submission/:sid/status -> 读取 Madoka 事务投影。"""
        self._send_success(governance_query_submission_status(params["sid"]))

    def _handle_child_submission_status(self, params: dict) -> None:
        """GET /api/governance/child/:sid/status -> 按治理子会话 id 反查 Madoka 投影。

        S3b 回传修复（2026-08-21）：非等待提交后凭 gn004 子会话 sessionID 查阅
        事务状态与完整结论（召回入口之一）。

        F21 R17-B1 [β]：微合流（键 = 路由 + sid；仅 ok=True 成功载荷缓存——
        ok=False/unknown 不缓存，保留 fail-closed 语义纪律）。
        """
        sid = params["sid"]
        result = self._coalesced_read(
            "child-status:%s" % sid,
            lambda: governance_query_by_child_session(sid),
            cacheable=lambda r: isinstance(r, dict) and r.get("ok") is True,
        )
        self._send_success(result)

    def _handle_child_interrupt(self, params: dict) -> None:
        """POST /api/governance/child/:sid/interrupt -> 停止全停（2026-08-24 人类裁决）。

        顺序：先物理掐断核执行（interrupt_session，核不可达不阻断结算），
        再按事实结算事务 execution_failed（人类中止）+ U1 镜像；已终态幂等。
        竞态：后台观察器随后按效果验证结算时 report_execution 终态短路，
        先落地者生效。
        """

        async def _run(session_id: str) -> Optional[dict]:
            try:
                await interrupt_session(session_id)
                for _ in range(10):
                    if not await fetch_session_busy(session_id):
                        return settle_submission_human_aborted(session_id)
                    await asyncio.sleep(0.2)
                return {
                    "ok": False,
                    "status": "stopping",
                    "message": "中断请求已接受，但核端仍在确认停止",
                    "childSessionId": session_id,
                }
            except Exception as exc:  # noqa: BLE001 —— 无法取得核端确认时保持未闭合
                logger.warning("[WARN] 治理子会话停止确认失败: %s: %s", type(exc).__name__, exc)
                return {
                    "ok": False,
                    "status": "unknown",
                    "message": "无法确认核端已停止：%s" % exc,
                    "childSessionId": session_id,
                }

        self._send_success(_run_async(_run(params["sid"])))

    def _handle_session_submissions(self, params: dict) -> None:
        """GET /api/governance/session/:sid/submissions -> 按发起会话列出上交投影。

        S3b 可见性修复（2026-08-24）：渲染层轮询数据源——合成/收口委派块，
        并在新终态到达时触发会话消息重拉（push 浮现）。

        F21 R17-B1 [β]：微合流（键 = 路由 + sid；仅 ok=True 成功载荷缓存——
        ok=False/查询失败不缓存，保留 fail-closed 语义纪律）。
        """
        sid = params["sid"]
        result = self._coalesced_read(
            "session-subs:%s" % sid,
            lambda: governance_list_by_session(sid),
            cacheable=lambda r: isinstance(r, dict) and r.get("ok") is True,
        )
        self._send_success(result)

    def _handle_submission_execution(self, params: dict) -> None:
        """POST /api/governance/submission/:sid/execution -> 写入治理代理真实执行回执。"""
        body = self._read_json_body()
        succeeded = body.get("succeeded")
        if not isinstance(succeeded, bool):
            raise ValueError("请求体 succeeded 须为 bool")
        evidence = body.get("evidence") or []
        if not isinstance(evidence, list) or not all(isinstance(item, str) for item in evidence):
            raise ValueError("请求体 evidence 须为 string[]")
        error = body.get("error") or ""
        if not isinstance(error, str):
            raise ValueError("请求体 error 须为 string")
        self._send_success(governance_report_submission_execution(params["sid"], succeeded, evidence, error))

    # ---- 黑盒观测端点（f9-blackbox T2/P1 add-only 补口；只读，逻辑见模块级黑盒段） ----

    def _handle_healthz(self, _params: dict) -> None:
        """GET /healthz -> N1 桥接自身死活：{pid, uptimeMs, version, startedAt}。

        startedAt 为 epoch 毫秒整数（与 snapshot 契约 asOfMs 时间口径一致）。
        纯进程内自报，无任何外部依赖——本端点可达即桥接 handler 循环存活。

        F21 Wave3 F1（2026-10-07）：body 增补核通道健康三字段——
        kernelChannel（up|down|unknown，由 u0_kernel_adapter 维护：核请求成功=up、
        连接失败且重锚无活口=down）+ kernelBaseUrl（当前锚定核口）+ kernelCheckedAtMs。
        HTTP 状态保持 200（N1 契约 = 桥自身死活；核通道死不再被掩盖——消费方判
        kernelChannel 字段即可区分「桥活」与「核通道活」。否决 503 方案：guardian
        default_health_fn 以 <500 判活（bridge_guardian.py），503 连锁 = supervisor
        误清活桥 sidecar + probe_shared_bridge fail-loud 挡多开）。

        W10-5（2026-10-08）：body 增补 `bridgeCounters`（add-only 嵌套对象）——
        accepted/rejected/queueDepth/queueDepthMax/workerBusy/workerCapacity/
        listenBacklog（语义与观测边界见 _BridgeServerMetrics docstring）。消费者
        审计：bridge_guardian（读 pid/startedAt）、start_dev.bridge_health_ok（判
        2xx/4xx）、TS kernelTruth（判 res.ok）、blackbox executors（判 status）均
        为 dict/status 宽容消费，增字段无损。
        """
        now_ms = int(time.time() * 1000)
        channel = dict(getattr(_kernel_cfg, "KERNEL_CHANNEL_STATE", {}) or {})
        payload = {
            "pid": os.getpid(),
            "uptimeMs": now_ms - _BRIDGE_STARTED_AT_MS,
            "version": BRIDGE_VERSION,
            "startedAt": _BRIDGE_STARTED_AT_MS,
            "kernelChannel": channel.get("status", "unknown"),
            "kernelBaseUrl": channel.get("baseUrl") or getattr(_kernel_cfg, "KERNEL_BASE_URL", ""),
            "kernelCheckedAtMs": channel.get("checkedAtMs", 0),
        }
        # W10-5：桥连接层计数器（增量字段；自定义 server 无 _metrics 时省略本键）。
        metrics = getattr(self.server, "_metrics", None)
        if metrics is not None:
            payload["bridgeCounters"] = metrics.snapshot()
        self._send_success(payload)

    def _handle_blackbox_units(self, _params: dict) -> None:
        """GET /api/blackbox/units -> N2 各 Unit 真实末次活动时间戳（自报制 touch_unit）。"""
        self._send_success(_blackbox_units_snapshot())

    def _handle_blackbox_ledger_tail(self, params: dict) -> None:
        """GET /api/blackbox/ledger-tail?n=200 -> N3 治理账本尾部 n 条（附 seq 游标）。

        n 缺省 200（probes.registry.json N3 端点冻结值），合法域 1..2000
        （对齐 snapshot.schema.json eventTail maxItems）；越界/非整数 -> 400。
        """
        raw_n = str((params.get("_query") or {}).get("n") or "200")
        try:
            n = int(raw_n)
        except ValueError:
            raise ValueError(f"ledger-tail 的 n 须为整数: {raw_n!r}") from None
        if not 1 <= n <= 2000:
            raise ValueError(f"ledger-tail 的 n 须在 1..2000 内（对齐 snapshot 契约 maxItems）: {n}")
        self._send_success(_blackbox_ledger_tail(n))

    def _handle_blackbox_pending(self, _params: dict) -> None:
        """GET /api/blackbox/pending -> N4 待人类裁决清单（Madoka 投影 awaiting_human，元数据无 payload）。"""
        self._send_success(_blackbox_pending_submissions())

    def _handle_blackbox_units_touch(self, _params: dict) -> None:
        """POST /api/blackbox/units/touch -> 跨进程 touch 上报（body: {"unitId": "..."}）。

        校验与 touch_unit 同口径（非空 + 契约枚举，复用 _blackbox_unit_id_enum）；
        违规抛 ValueError -> 400（_dispatch 统一映射）。本 handler 运行于 BRG
        进程，touch_unit 经 PID 守卫直接写内存，不再回环 HTTP。

        F21 R9-2β F2（2026-10-07）端点节流：每 unitId 1s 滑窗
        BRIDGE_TOUCH_RATE_PER_SEC 上限（缺省 5），超限 **202 + throttled 计数**
        （非 429——调用方 urllib 对非 2xx 走异常路径，观测面 fail-open 语义保留；
        touch 只需「活跃」信号，丢弃超限样本无精度损失）。
        """
        body = self._read_json_body()
        unit_id = body.get("unitId")
        if not isinstance(unit_id, str) or not unit_id:
            raise ValueError("touch 请求体缺少 unitId（非空字符串）")
        enum = _blackbox_unit_id_enum()
        if enum is not None and unit_id not in enum:
            raise ValueError(f"touch 的 unitId 不在契约枚举内: {unit_id!r}")
        if not _touch_rate_allow(unit_id):
            self._send_json(202, {"touched": unit_id, "throttled": True,
                                  "droppedTotal": _touch_throttled_total})
            return
        touch_unit(unit_id)
        self._send_success({"touched": unit_id})

    def _handle_sse(self, params: dict) -> None:
        """GET /api/event[?session_id=<核会话>] -> SSE 透传（帧格式 data: <json>\\n\\n）。

        session_id 参数可选（2026-08-25 方案C 传输层）：缺省 = 全局透传订阅
        （主进程单条订阅 + 内存 Map 分发，连接 O(1)）；携带时仅保留治理定向投递
        注册（`_sse_bus_publish` 按 session_id 定向注入治理事件，与核事件透传是
        两条独立路径，互不影响）。核事件一律全局透传，不再按 session 过滤。

        就绪屏障（2026-08-11 修复）：核 /event 响应头存在固定延迟（实测约 2s），
        若先回 Cherry 200 再建核订阅，Cherry 收到 200 后立即发 prompt，核事件会在
        桥接订阅建立前产生并全部丢失（SSE 实时流不重放）。因此**先建立核订阅
        （connect_event_stream 等到核 200 响应头 = 事件通路就绪）再回 200**——
        Cherry 收到 200 即代表可安全下发 prompt。核不可达/超时时回 500（Cherry
        fetch reject -> 走取消路径，不产生悬挂订阅）。

        建连与流式转发必须在**同一个 event loop** 内（httpx response 绑定创建时
        的 loop，跨 loop 使用抛 RuntimeError: Event loop is closed）。
        """
        session_id = str((params.get("_query") or {}).get("session_id") or "")
        _run_async(self._sse_flow(session_id))

    async def _sse_flow(self, session_id: str) -> None:
        """单 event loop：先建核订阅（就绪屏障），回 200 头，再流式转发。

        W8 修复（2026-10-08，变更档 20261008_模块0_桥SSE池缺陷修复.md ①）：
        核订阅一旦建立，一切路径（含客户端在就绪屏障窗口内异常 abort、200 头
        写出失败）都必须经 finally 偿还 `handle.aclose()`——修复前 200 头写异常
        上抛 `_dispatch` 被静默吞掉，核订阅连接被永久占用（SSE 池槽不复还；
        W1 实证 30 条核连接 25 分钟不释放的代码可解释泄漏面）。

        F21 R17-B1 [α]（变更档 20261011_模块0_R17桥槽位解耦实施.md）：SSE 客户端
        token 池（`EUREKA_BRIDGE_SSE_CLIENT_MAX`）——领 token 失败立即 503 快速失败
        （不建核订阅，不给核加过载负载）；核订阅就绪后槽位移交（worker 配额归还，
        HTTP 池恒可回到 BRIDGE_MAX_WORKERS）；流结束无条件归还 token。
        env `EUREKA_BRIDGE_SLOT_PARTITION=off` -> 本段整体旁路（旧共享行为）。
        """
        server = getattr(self, "server", None)
        alpha = bool(getattr(server, "_slot_partition", False))
        metrics = getattr(server, "_metrics", None)
        if alpha:
            if not server._sse_slot.acquire(blocking=False):
                if metrics is not None:
                    metrics.mark_sse_rejected()
                body = json.dumps(
                    {"error": {
                        "name": "SseClientCapacityExceeded",
                        "message": "SSE 客户端并发已满（上限 %d），请按 Retry-After 重连"
                                   % BRIDGE_SSE_CLIENT_MAX,
                    }},
                    ensure_ascii=False).encode("utf-8")
                try:
                    self.send_response(503)
                    self.send_header("Content-Type", "application/json; charset=utf-8")
                    self.send_header("Retry-After", "1")
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                except OSError:
                    pass  # 客户端已断开：快速失败路径静默收尾
                return
            self._sse_token_held = True
            if metrics is not None:
                metrics.mark_sse_token_acquired()
        try:
            try:
                handle = await connect_event_stream()
            except Exception as exc:  # noqa: BLE001 —— 桥接边界：订阅建立失败回 500
                logger.error("[ERROR] SSE 核订阅建立失败: %s: %s", type(exc).__name__, exc)
                body = json.dumps(_error_payload(exc), ensure_ascii=False).encode("utf-8")
                self.send_response(500)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if alpha:
                # [α] 核订阅就绪（事件通路 established）-> worker 配额移交（幂等）。
                self._handoff_worker_quota()
                if metrics is not None:
                    metrics.mark_sse_handoff()
            try:
                # W8 ①：就绪屏障窗口内客户端已断开（异常 abort 早于 200）——
                # 不发 200 直接进入 finally 偿还核订阅（此窗口修复前是泄漏主路径）。
                if self._client_closed():
                    logger.info("[INFO] SSE 客户端在核订阅就绪前已断开，立即偿还核订阅（不发 200）")
                    return
                # W8 ②：写出有界化——客户端停读时阻塞写不得无限冻结全局 loop。
                if SSE_SEND_TIMEOUT_S > 0:
                    try:
                        self.connection.settimeout(SSE_SEND_TIMEOUT_S)
                    except OSError:  # 套接字已不可用：写路径自然失败，回收语义不变
                        pass
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                # 注意：HTTP/1.0 + Connection: keep-alive + 无 Content-Length 会让部分
                # 客户端（httpx/httpcore）把响应判为"无 body"或缓冲到 EOF 才 yield（2026-08-11
                # 实测：raw socket 收到完整流，httpx iter_lines 只 yield 首帧后 ReadTimeout）。
                # 移除 keep-alive 头 → 明确"body 直到 EOF"（SSE 流式语义），客户端边读边 yield。
                # F21 R17-B1 [γ]：HTTP/1.1 下显式 Connection: close——SSE body 以连接
                # EOF 结束（无 Content-Length/chunked 终止符），禁连接复用（与旧 1.0 语义等价）。
                if bool(getattr(server, "_keepalive_enabled", False)):
                    self.send_header("Connection", "close")
                    self.close_connection = True
                self.end_headers()
                # C′（2026-10-10，EP-F20F21 §8.3）：流式写路径换装合并泵——loop 侧写
                # 变为内存 append，泵线程按批 sendall（逐帧同步写系统调用清零）。
                # 拆流（含重连耗尽/客户端断开/异常）即停泵 + 尽力冲刷尾批。
                self.wfile = _CoalescingWriter(
                    self.wfile, session_id=session_id,
                    metrics=getattr(self.server, "_metrics", None))
                self.wfile.start()
                try:
                    await self._stream_events_with_reconnect(handle, session_id)
                finally:
                    self.wfile.close()
            except OSError:
                # W8 ①：200 头/流式写出窗口客户端异常 abort（BROKEN/RESET/ABORTED 均属
                # OSError）——异常路径也必须偿还核订阅（修复前此处泄漏 handle）。
                logger.info("[INFO] SSE 客户端异常断开（写失败），偿还核订阅")
            finally:
                # 幂等安全：_stream_events 内部已 aclose 时重复关闭无副作用；
                # 偿还失败仅告警登记（连接最终由核端超时/进程回收兜底）。
                try:
                    await handle.aclose()
                except Exception as exc:  # noqa: BLE001
                    logger.warning("[WARN] 核 SSE 订阅偿还失败（登记，等待核端超时回收）: %s: %s",
                                   type(exc).__name__, exc)
        finally:
            if getattr(self, "_sse_token_held", False):
                self._sse_token_held = False
                try:
                    server._sse_slot.release()
                except ValueError:  # pragma: no cover —— 双放防护兜底（flag 先行防双放）
                    pass
                if metrics is not None:
                    metrics.mark_sse_token_released()

    async def _stream_events_with_reconnect(self, handle: EventStreamHandle, session_id: str) -> None:
        """T-17 修复（2026-08-27 时序故障注入测试族）：核断流后自动指数退避重连。

        此前 _sse_flow 一次性建连，_stream_events 对 EOF 仅 break、对订阅异常仅
        warning 后终止——断流到 Cherry 重连成功窗口内核事件永久丢失（permission
        asked 丢失 → 请示卡不出现 → 核侧悬挂）。本包装复用 subscribe_events 同
        参数同语义（_kernel_cfg.RECONNECT_BASE_DELAY / MAX_RECONNECT_ATTEMPTS，
        有事件流过 = 连接曾健康、重置退避计数；连接超时不重连直接终止）；只有
        确认客户端断开（reason=client）才结束桥接流；重连耗尽记 warning 失败关闭。
        """
        retries = 0
        while True:
            reason, frames = await self._stream_events(handle, session_id)
            if reason == "client":
                return  # 客户端断开是唯一正常终止
            if frames > 0:
                retries = 0  # 有事件流过 = 连接曾健康（与 subscribe_events 对齐）
            retries += 1
            if retries > _kernel_cfg.MAX_RECONNECT_ATTEMPTS:
                logger.warning("[WARN] SSE 桥接流终止（断流重连 %d 次耗尽）", _kernel_cfg.MAX_RECONNECT_ATTEMPTS)
                return
            delay = _kernel_cfg.RECONNECT_BASE_DELAY * (2 ** (retries - 1))
            logger.info("[INFO] SSE 桥接流断流（%s），%.2f 秒后第 %d/%d 次重连",
                        reason, delay, retries, _kernel_cfg.MAX_RECONNECT_ATTEMPTS)
            await asyncio.sleep(delay)
            try:
                handle = await connect_event_stream()
            except KernelTimeoutError as exc:
                logger.warning("[WARN] SSE 重连超时（不重连，终止流）: %s", exc)
                return
            except KernelConnectionError as exc:
                logger.info("[INFO] SSE 重连失败（计入退避重试）: %s", exc)
                continue
            # W8 ②（2026-10-08）：重连窗口（睡眠+建连）内客户端可能已断开——
            # 立即偿还新核订阅，不再进入流循环（修复前需等首个事件/15s 周期才发现）。
            if self._client_closed():
                logger.info("[INFO] SSE 客户端已断开，偿还重连后的核订阅（不进入流循环）")
                await handle.aclose()
                return

    async def _stream_events(self, handle: EventStreamHandle, session_id: str) -> tuple:
        """消费核事件流并逐帧写 SSE；客户端断开即停（写异常静默退出）。

        回收策略：桥接单向写 SSE，客户端断开后若无事件可写无法立即感知。
        因此每帧写前及周期唤醒时用 select/MSG_PEEK 探测 TCP EOF；只有确认客户端
        已断开才回收。业务事件静默（包括等待人类）不是终止信号。

        有界 dropping 背压（2026-08-25 方案C 传输层）：读侧与写侧解耦——独立写
        协程从有界 dropping 队列取帧写客户端；delta 逐 token 中间态在队列满时
        丢弃并计数，终态/控制事件直通旁路（突破容量保证顺序，绝不丢弃）。

        Returns:
            (终止原因, 已转发帧数)：reason ∈ {"client", "kernel_eof", "kernel_error"}，
            供 _stream_events_with_reconnect 判定是否重连（T-17）。
        """
        reason = "client"
        frame_count = 0
        try:
            iterator = handle.aiter()
            # SSE 订阅按会话登记，治理请示只投递到其发起会话。全局透传订阅
            # （session_id 为空）登记在 "" 键，仅参与 _sse_bus_publish 无归属广播。
            with _sse_sinks_lock:
                _active_sse_sinks[session_id].add(self.wfile)
                # T-04：注册即取走本会话无订阅期间滞留的治理定向事件，立刻补投
                # （先补投再转核事件，保持 FIFO——滞留事件在时间上先于核新帧）。
                pending_events = list(_pending_governance_events.pop(session_id, ()))
            for evt in pending_events:
                frame = ("data: " + json.dumps(evt, ensure_ascii=False) + "\n\n").encode("utf-8")
                self.wfile.write(frame)
                self.wfile.flush()

            # 写协程：从有界 dropping 队列取帧写客户端；空队列时挂起等待唤醒。
            queue = _DroppingQueue(EUREKA_SSE_DROP_QUEUE_SIZE)
            wake = asyncio.Event()
            writer_stop = False

            async def _drain() -> None:
                while True:
                    frame = queue.get()
                    while frame is not None:
                        self.wfile.write(frame)
                        self.wfile.flush()
                        _st1_trace("out", sid=session_id, n=len(frame))
                        frame = queue.get()
                    if writer_stop:
                        return
                    wake.clear()
                    await wake.wait()

            drain_task = asyncio.create_task(_drain())

            def _enqueue(event: dict) -> None:
                frame = ("data: " + json.dumps(event, ensure_ascii=False) + "\n\n").encode("utf-8")
                if _is_delta_event(event):
                    queue.put_delta(frame)
                else:
                    queue.put_terminal(frame)
                wake.set()
                _st1_trace("in", sid=session_id, typ=event.get("type"),
                           dlen=_st1_dlen(event), qlen=len(queue), fn=frame_count)

            pending_event: Optional[asyncio.Task] = None
            try:
                while True:
                    try:
                        if pending_event is None:
                            pending_event = asyncio.create_task(anext(iterator))
                        event = await asyncio.wait_for(
                            asyncio.shield(pending_event),
                            timeout=SSE_CLIENT_CHECK_INTERVAL_MS / 1000,
                        )
                        pending_event = None
                    except StopAsyncIteration:
                        pending_event = None
                        reason = "kernel_eof"
                        break  # 核流正常结束（EOF）= 服务端断开，交由重连包装判定
                    except asyncio.TimeoutError:
                        if self._client_closed():
                            if pending_event is not None:
                                pending_event.cancel()
                            logger.debug("[DBG] 周期探测确认 SSE 客户端断开，回收核订阅")
                            break
                        # W8 ②（2026-10-08）：静默窗心跳写探——只做读探时，半开/
                        # 停读客户端的写侧永不探测（修复前仅在有核事件时才写）。
                        # 周期写 SSE 注释帧（`:` 开头，客户端按规范忽略；cherry
                        # GlobalEventStream 帧解码器对无 data 行帧返回 undefined）。
                        # 写失败 = 客户端已不可写 → 回收核订阅。
                        if not self._sse_heartbeat():
                            logger.debug("[DBG] 心跳写失败确认客户端不可写，回收核订阅")
                            break
                        continue
                    frame_count += 1
                    if self._client_closed_cached():
                        logger.debug("[DBG] _client_closed()=True 触发回收（已转发 %d 帧）", frame_count - 1)
                        break  # 客户端已断开（EOF），回收核订阅
                    # 治理消费（S2 运行时接入）：B2 检测/锚点写入/落 U1/B7 对账，
                    # 失败不阻断对话（feed_kernel_event 内部已降级）。治理层观测全局事件。
                    # F21 R9-2β F4（2026-10-07）：移出读循环——投有界队列由独立线程消费
                    # （同步落盘不再与 SSE 透传共享饥饿面，R9-2α inv §H3 定谳修复）。
                    _dispatch_governance_event(event)
                    # T9-C.2 E4-A2（2026-09-27 [V] 裁决「融合：A2主+B2兜底」）：task 子会话
                    # 合成器——tap 核既有 session.created/updated/status 帧为普通 task 委派
                    # 合成 subagent-start/finish，经与治理同一注入面（_sse_bus_publish）定向
                    # 投递父会话。判据 = task.ts:159 title 签名（治理桥 spawn 无签名 → 零
                    # 合成防双发）；开关 = EUREKA_SUBAGENT_DELEGATION（madoka 单一配置点，
                    # 关 = 零合成，普通子会话退回 markdown 回传基线）。多 SSE 客户端 loop
                    # 共享模块级幂等集（同帧恰一次合成）。见 u0_task_subagent_synthesizer.py。
                    for _synth_event in _task_synthesizer.consume(event):
                        _sse_bus_publish_sync(
                            str(_synth_event.get("parentSessionId") or ""),
                            _synth_event,
                        )
                    # 全局透传（2026-08-25 方案C 传输层）：不再按 session 过滤，所有
                    # 核事件透传给订阅方；session 过滤已迁移到主进程客户端侧（内存 Map 分发）。
                    _enqueue(event)
                    if frame_count <= 15 or frame_count % 100 == 0:
                        # f14 SB2b / E54 补强：**读**桥侧唯一状态机派生投影（生产读面）——
                        # 消除「只写不读 / 模块未接线」；产线读取调用可由 grep 独立验证。
                        logger.debug(
                            "[DBG] 帧#%d type=%s running_children=%s",
                            frame_count,
                            event.get("type"),
                            _subagent_state.running_sessions(),
                        )
            finally:
                writer_stop = True
                wake.set()
                await drain_task
                _st1_trace("stat", sid=session_id, frames=frame_count,
                           dropped=queue.dropped, reason=reason)
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass  # 客户端断开，正常退出
        except Exception as exc:  # noqa: BLE001 —— 桥接边界：核订阅异常，交由重连包装判定
            reason = "kernel_error"
            logger.warning("[WARN] SSE 桥接核订阅异常: %s: %s", type(exc).__name__, exc)
        finally:
            # 注销当前会话订阅（wfile 在 _run_async 返回前仍有效）。
            with _sse_sinks_lock:
                sinks = _active_sse_sinks.get(session_id)
                if sinks is not None:
                    sinks.discard(self.wfile)
                    if not sinks:
                        _active_sse_sinks.pop(session_id, None)
            await handle.aclose()
        return reason, frame_count

    def _sse_heartbeat(self) -> bool:
        """W8 ②（2026-10-08）：静默窗 SSE 注释帧心跳（`:` 开头，SSE 规范注释行）。

        返回 False = 客户端套接字已不可写（写失败/写超时）→ 调用方回收核订阅。
        修复前静默流只在有核事件时才写客户端，停读/半开客户端无法从写侧确认，
        僵尸连接可占池滞留至客户端 TCP 超时（W1 实证 30 条核连接 25 分钟不释放）。

        C′（2026-10-10）：写探经合并泵——写入即入批缓冲，「不可写」由泵 failed
        标志异步确认（真实 sendall 失败在 ≤15s 写超时内浮现）；标志为真时短路返回
        False（回收语义不变，确认时机后移至下一次心跳/探测，W8② 不变式保持）。
        """
        w = self.wfile
        if isinstance(w, _CoalescingWriter) and w.failed:
            return False
        try:
            w.write(b":hb\n\n")
            w.flush()
            return True
        except OSError:
            return False

    def _client_closed(self) -> bool:
        """探测客户端是否已断开（TCP EOF：select 可读 + recv(MSG_PEEK) 返回 b''）。"""
        try:
            readable, _, _ = select.select([self.connection], [], [], 0)
        except (OSError, ValueError):
            return True  # W8 ④：套接字已不可用（已关闭/RST）视为断开
        if not readable:
            return False  # 无可读数据（客户端活跃或静默）
        try:
            return self.connection.recv(1, socket.MSG_PEEK) == b""
        except OSError:
            return True  # 连接异常视为已断开

    def _client_closed_cached(self) -> bool:
        """C′（2026-10-10）：liveness 探测低频化——缓存上次 select/MSG_PEEK 结果，
        间隔（SSE_CLIENT_CHECK_THROTTLE_MS）内零系统调用；写泵 failed 标志短路为
        断开（异步写失败感知）。语义：断开检出 ≤ 节流间隔 + 泵失败 ≤15s 写超时的
        异步确认（W8② 不变式保持）。"""
        w = self.wfile
        if isinstance(w, _CoalescingWriter) and w.failed:
            return True
        server = getattr(self, "server", None)
        metrics = getattr(server, "_metrics", None) if server is not None else None
        now = time.monotonic()
        last = getattr(self, "_cc_last", 0.0)
        interval = _capacity.SSE_CLIENT_CHECK_THROTTLE_MS / 1000.0
        if now - last < interval:
            if metrics is not None:
                metrics.mark_sse_client_check(False)
            return getattr(self, "_cc_result", False)
        t0 = time.perf_counter()
        res = self._client_closed()
        self._cc_last = now
        self._cc_result = res
        if metrics is not None:
            metrics.mark_sse_client_check(True, (time.perf_counter() - t0) * 1000.0)
        return res


# ---- server 工厂与入口 -------------------------------------------------------------


class _BridgeServerMetrics:
    """W10-5：桥连接层计数器（最小、只增、单锁；`/healthz` `bridgeCounters` 出口）。

    观测边界（诚实标注）：内核 listen backlog 溢出拒连对服务端**不可见**（OS 级
    拒连，accept 永不返回该连接）——`rejected` 只承载「服务端可见的拒/失败」
    （accept 层 OSError + handler 线程启动失败）；内核拒连取证走饱和压测的客户端
    侧分型计数（W10-5 套件 C4）。

    字段语义：
    - accepted：accept 成功的连接累计数；
    - rejected：服务端拒/无法服务连接累计数；
    - queueDepth / queueDepthMax：已 accept、尚未取得 worker 槽的瞬时数 / 水位
      （本桥 accept 串行 + 阻塞取槽，队列主要在内核 backlog；本值反映应用层窗口）；
    - workerBusy / workerCapacity：在飞请求持有的 worker 槽数 / 上限——旧模式
      （per-connection）下一连接 = 一请求；keep-alive per-request 模式下 = 在飞请求数；
    - listenBacklog：生效 backlog（证据锚；与 server.request_queue_size 同源）。

    F21 R17-B1（2026-10-11，变更档 20261011_模块0_R17桥槽位解耦实施.md）增量（add-only）：
    - [α] sseClientBusy / sseClientCapacity / sseHandoffs / sseRejected——SSE 客户端
      token 池占用 / 上限 / 核订阅就绪后的槽位移交次数 / 池满快速 503 计数；
    - [β] readCoalesceLeaders / readCoalesceJoined / readCoalesceCacheHits /
      readCoalesceTtlMs——只读端点微合流：实算（领导者）/ 合流跟随 / TTL 缓存命中 / 生效 TTL；
    - [γ] connectionsBusy / connectionsCapacity / keepaliveRequests / keepaliveIdleClosed——
      连接准入占用 / 上限 / 复用连接上服务的请求数 / 空闲期关闭（客户端主动或空闲超时）计数。
    """

    def __init__(self, worker_capacity: int, listen_backlog: int,
                 sse_client_capacity: int = 0, connections_capacity: int = 0,
                 read_coalesce_ttl_ms: int = 0) -> None:
        self._lock = threading.Lock()
        self.worker_capacity = int(worker_capacity)
        self.listen_backlog = int(listen_backlog)
        self.sse_client_capacity = int(sse_client_capacity)
        self.connections_capacity = int(connections_capacity)
        self.read_coalesce_ttl_ms = int(read_coalesce_ttl_ms)
        self._accepted = 0
        self._rejected = 0
        self._queue_depth = 0
        self._queue_depth_max = 0
        self._worker_busy = 0
        # C′（2026-10-10）：SSE 写侧批量化观测（add-only；语义见各 mark 方法）。
        self._sse_write_batches = 0
        self._sse_write_frames = 0
        self._sse_write_bytes = 0
        self._sse_write_max_batch_ms = 0.0
        self._sse_write_failures = 0
        self._sse_write_drops = 0
        self._sse_client_checks = 0
        self._sse_client_check_skipped = 0
        self._sse_client_check_max_ms = 0.0
        # F21 R17-B1 增量（add-only）。
        self._sse_tokens_busy = 0
        self._sse_handoffs = 0
        self._sse_rejected = 0
        self._read_coalesce_leaders = 0
        self._read_coalesce_joined = 0
        self._read_coalesce_cache_hits = 0
        self._connections_busy = 0
        self._keepalive_requests = 0
        self._keepalive_idle_closed = 0

    def mark_accepted(self) -> None:
        with self._lock:
            self._accepted += 1

    def mark_rejected(self) -> None:
        with self._lock:
            self._rejected += 1

    def enter_queue(self) -> None:
        with self._lock:
            self._queue_depth += 1
            if self._queue_depth > self._queue_depth_max:
                self._queue_depth_max = self._queue_depth

    def leave_queue(self) -> None:
        with self._lock:
            if self._queue_depth > 0:
                self._queue_depth -= 1

    def worker_started(self) -> None:
        with self._lock:
            self._worker_busy += 1

    def worker_finished(self) -> None:
        with self._lock:
            if self._worker_busy > 0:
                self._worker_busy -= 1

    # ---- C′（2026-10-10）SSE 写侧批量化观测（add-only） ---------------------------

    def mark_sse_write_batch(self, frames: int, nbytes: int, ms: float) -> None:
        """一次写泵批发送完成（批经济性与单批耗时水位——放大态回归的观测锚）。"""
        with self._lock:
            self._sse_write_batches += 1
            self._sse_write_frames += frames
            self._sse_write_bytes += nbytes
            if ms > self._sse_write_max_batch_ms:
                self._sse_write_max_batch_ms = ms

    def mark_sse_write_failure(self) -> None:
        with self._lock:
            self._sse_write_failures += 1

    def mark_sse_write_drop(self, n: int = 1) -> None:
        with self._lock:
            self._sse_write_drops += n

    def mark_sse_client_check(self, ran: bool, ms: float = 0.0) -> None:
        """liveness 探测统计：ran=True 为真系统调用；False 为节流命中（零调用）。"""
        with self._lock:
            if ran:
                self._sse_client_checks += 1
                if ms > self._sse_client_check_max_ms:
                    self._sse_client_check_max_ms = ms
            else:
                self._sse_client_check_skipped += 1

    # ---- F21 R17-B1（α/β/γ）增量观测（add-only） ------------------------------------

    def mark_sse_token_acquired(self) -> None:
        with self._lock:
            self._sse_tokens_busy += 1

    def mark_sse_token_released(self) -> None:
        with self._lock:
            if self._sse_tokens_busy > 0:
                self._sse_tokens_busy -= 1

    def mark_sse_handoff(self) -> None:
        """SSE 订阅就绪后的槽位移交（[α]：worker 配额归还一次）。"""
        with self._lock:
            self._sse_handoffs += 1

    def mark_sse_rejected(self) -> None:
        """SSE token 池满快速 503（[α]；不建核订阅）。"""
        with self._lock:
            self._sse_rejected += 1

    def mark_read_coalesce_leader(self) -> None:
        with self._lock:
            self._read_coalesce_leaders += 1

    def mark_read_coalesce_joined(self) -> None:
        with self._lock:
            self._read_coalesce_joined += 1

    def mark_read_coalesce_cache_hit(self) -> None:
        with self._lock:
            self._read_coalesce_cache_hits += 1

    def conn_started(self) -> None:
        with self._lock:
            self._connections_busy += 1

    def conn_finished(self) -> None:
        with self._lock:
            if self._connections_busy > 0:
                self._connections_busy -= 1

    def mark_keepalive_request(self) -> None:
        """keep-alive 复用连接上服务的请求（[γ]；连接数 churn 降幅的直接读数）。"""
        with self._lock:
            self._keepalive_requests += 1

    def mark_keepalive_idle_closed(self) -> None:
        """连接在空闲等待下一请求期间关闭（[γ]；客户端主动关闭或空闲超时）。"""
        with self._lock:
            self._keepalive_idle_closed += 1

    def snapshot(self) -> dict:
        """一致快照（单锁内读全部字段，供 healthz 输出——读侧无撕裂）。"""
        with self._lock:
            return {
                "accepted": self._accepted,
                "rejected": self._rejected,
                "queueDepth": self._queue_depth,
                "queueDepthMax": self._queue_depth_max,
                "workerBusy": self._worker_busy,
                "workerCapacity": self.worker_capacity,
                "listenBacklog": self.listen_backlog,
                "sseWriteBatches": self._sse_write_batches,
                "sseWriteFrames": self._sse_write_frames,
                "sseWriteBytes": self._sse_write_bytes,
                "sseWriteMaxBatchMs": round(self._sse_write_max_batch_ms, 3),
                "sseWriteFailures": self._sse_write_failures,
                "sseWriteDrops": self._sse_write_drops,
                "sseClientChecks": self._sse_client_checks,
                "sseClientCheckSkipped": self._sse_client_check_skipped,
                "sseClientCheckMaxMs": round(self._sse_client_check_max_ms, 3),
                # F21 R17-B1（add-only）：
                "sseClientBusy": self._sse_tokens_busy,
                "sseClientCapacity": self.sse_client_capacity,
                "sseHandoffs": self._sse_handoffs,
                "sseRejected": self._sse_rejected,
                "readCoalesceLeaders": self._read_coalesce_leaders,
                "readCoalesceJoined": self._read_coalesce_joined,
                "readCoalesceCacheHits": self._read_coalesce_cache_hits,
                "readCoalesceTtlMs": self.read_coalesce_ttl_ms,
                "connectionsBusy": self._connections_busy,
                "connectionsCapacity": self.connections_capacity,
                "keepaliveRequests": self._keepalive_requests,
                "keepaliveIdleClosed": self._keepalive_idle_closed,
            }


class _ReadCoalescer:
    """F21 R17-B1 [β]：只读轮询端点微合流（in-flight 共享 + 微 TTL 成功载荷缓存）。

    依据（R15 B1 设计档 §2-β）：三类只读轮询端点占风暴请求量 ~91%；同 key 并发
    请求共享同一在途计算（领导者实算、跟随者等待），TTL 内成功结果直接复用。

    语义纪律（fail-closed 保留）：
    - 仅缓存「可缓存」成功载荷（由各端点 cacheable 判据裁定；错误/unknown 不缓存）；
    - 领导者异常向所有在途跟随者原样上浮（同刻同调用得同错误；下轮请求立即重算）；
    - key 维度 = 路由 + sid（session/status 为全局键）；条目有界（512）防无界增长。
    """

    _MAX_ENTRIES = 512
    _WAIT_TIMEOUT_S = 300.0  # 与核读超时对齐（防跟随者永久悬挂）

    def __init__(self, ttl_s: float, metrics: Any = None) -> None:
        self._ttl = max(0.0, float(ttl_s))
        self._metrics = metrics
        self._lock = threading.Lock()
        self._entries: dict = {}

    def clear(self) -> None:
        """清空全部条目（测试隔离 / 运维复位；不影响在途等待者持有的引用）。"""
        with self._lock:
            self._entries.clear()

    def run(self, key: str, fn: Any, cacheable: Any = None) -> Any:
        """执行（或合流/复用）一次只读计算。fn 的异常原样上浮到本调用线程。"""
        with self._lock:
            ent = self._entries.get(key)
            if ent is not None and ent["done"]:
                if ent["error"] is None and (time.monotonic() - ent["ts"]) < self._ttl:
                    self._mark("cache")
                    return ent["result"]
                ent = None  # 过期/错误条目：本次请求成为新领导者
            leader = ent is None
            if leader:
                ent = {"done": False, "event": threading.Event(),
                       "result": None, "error": None, "ts": 0.0}
                self._entries[key] = ent
        if leader:
            self._mark("leader")
            try:
                result = fn()
            except BaseException as exc:
                with self._lock:
                    self._entries.pop(key, None)
                ent["error"] = exc
                ent["done"] = True
                ent["event"].set()
                raise
            keep = True
            if cacheable is not None:
                try:
                    keep = bool(cacheable(result))
                except Exception:  # noqa: BLE001 —— 判据异常按不缓存处理（保守）
                    keep = False
            with self._lock:
                if keep and self._ttl > 0:
                    ent["result"] = result
                    ent["ts"] = time.monotonic()
                    ent["done"] = True
                    self._prune_locked()
                else:
                    self._entries.pop(key, None)
            ent["event"].set()
            return result
        # 跟随者：等待领导者在途结果（成功/异常均共享）
        self._mark("joined")
        if not ent["event"].wait(self._WAIT_TIMEOUT_S):
            raise KernelTimeoutError(
                f"只读合流等待超时（{self._WAIT_TIMEOUT_S}s，领导者在途未归）: {key}")
        if ent["error"] is not None:
            raise ent["error"]
        return ent["result"]

    def _mark(self, mode: str) -> None:
        if self._metrics is None:
            return
        if mode == "leader":
            self._metrics.mark_read_coalesce_leader()
        elif mode == "joined":
            self._metrics.mark_read_coalesce_joined()
        else:
            self._metrics.mark_read_coalesce_cache_hit()

    def _prune_locked(self) -> None:
        if len(self._entries) <= self._MAX_ENTRIES:
            return
        done = sorted((e["ts"], k) for k, e in self._entries.items() if e["done"])
        for _, key in done[:len(self._entries) - self._MAX_ENTRIES]:
            self._entries.pop(key, None)


class _AdmissionLease:
    """F21 R17-B1 [α/γ]：连接准入租约（幂等释放；SSE 槽位移交 / 线程收尾双重调用安全）。

    kind ∈ {worker, conn}：
    - worker：旧 per-connection 模式（HTTP/1.0）——持 worker 槽至连接终或 SSE 移交；
    - conn：keep-alive per-request 模式——持连接准入槽至连接终（worker 槽按请求另计）。
    """

    WORKER = "worker"
    CONN = "conn"

    __slots__ = ("_server", "_kind")

    def __init__(self, server: "_BoundedThreadingHTTPServer", kind: str) -> None:
        self._server = server
        self._kind = kind

    @property
    def kind(self) -> Optional[str]:
        return self._kind

    def release(self) -> None:
        kind, self._kind = self._kind, None
        if kind == self.WORKER:
            self._server._release_worker_slot()
        elif kind == self.CONN:
            self._server._release_conn_slot()


class _BoundedThreadingHTTPServer(ThreadingHTTPServer):
    """有界并发版 ThreadingHTTPServer。

    SSE 长连接占一个 handler 线程（读流阻塞），若每请求 spawn 线程会无界累积。
    用 BoundedSemaphore 限制并发 handler 数（BRIDGE_MAX_WORKERS）：达到上限时
    accept 循环阻塞，新连接进入内核 backlog 排队，不丢请求。
    线程仍为 daemon（进程退出不阻塞，与 ThreadingMixIn 语义一致）。

    W10-5：listen backlog（request_queue_size）由 u0_capacity_params 单点定义
    （缺省 128，旧缺省 5；env 置 5 回退旧行为）；连接层计数器装于实例
    （`self._metrics`，healthz `bridgeCounters` 出口）。

    F21 R17-B1（2026-10-11，变更档 20261011_模块0_R17桥槽位解耦实施.md）：
    - [α] `_sse_slot`：SSE 客户端专用 token 池（`EUREKA_BRIDGE_SSE_CLIENT_MAX`，
      `EUREKA_BRIDGE_SLOT_PARTITION=off` 回退旧共享行为）——SSE 核订阅就绪后由
      `_sse_flow` 经租约移交，worker 槽归还（HTTP 池不再被在流 SSE 挤占）；
    - [γ] `_per_request_slots`：keep-alive（`EUREKA_BRIDGE_HTTP_KEEPALIVE`）且
      handler 声明 `eureka_per_request_slots` 时——连接准入用 `_conn_slot`
      （`EUREKA_BRIDGE_MAX_CONNECTIONS`），worker 槽改为**按请求**持有
      （空闲 keep-alive 连接不占 worker 槽；背压链保持：请求槽等待 → 连接准入 →
      内核 backlog）。env off = 逐字节旧行为（HTTP/1.0 per-connection 槽）。
    - [β] `_read_coalescer`：只读端点微合流器（per-server 实例，防跨实例串境）。
    """

    daemon_threads = True  # handler 线程不阻塞进程退出

    # F14d/SB8·U-B1（2026-10-03）：**独占绑定**（修向乙）——禁用 SO_REUSEADDR。
    # 依据（自然环境实证，见 evidence/SB8/L1_e59_f1/batch1/raw/wintest4_matrix*）：
    #   - 未覆写时继承 http.server.HTTPServer.allow_reuse_address=1 → 对监听 socket 设
    #     SO_REUSEADDR。Windows 下与「已占口（非 REUSE 持有者）」冲突表现为 WSAEACCES
    #     **10013**（非 10048）；与「另一 REUSE 持有者」冲突则**静默劫持同口**（两进程都
    #     以为 bind 成功）⇒ B1 顺延在目标 OS 不可达且存在两桥共口隐患。
    #   - 禁止 REUSE 后，全部冲突统一回 WSAEADDRINUSE 10048（可被 `_is_addr_in_use` 识别
    #     顺延），且不再可能静默劫持。
    allow_reuse_address = False

    def server_bind(self) -> None:
        """覆写：Windows 追加 SO_EXCLUSIVEADDRUSE，令本 socket **独占**该口。

        SO_EXCLUSIVEADDRUSE 与 SO_REUSEADDR **互斥**（同设报 WSAEINVAL 10022，已实测），
        故仅在 Windows 且未启用 REUSE（allow_reuse_address=False）时设置；非 Windows 平台
        仅靠 `allow_reuse_address=False` 即可（Unix 的 SO_REUSEADDR 不与 LISTEN 口劫持相关）。
        设置须在 bind 之前（`super().server_bind()` 内执行 bind）。
        """
        if os.name == "nt" and hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        self._slot = threading.BoundedSemaphore(BRIDGE_MAX_WORKERS)
        # F21 R17-B1 [α]：SSE 客户端专用 token 池（env off 时保留实例但不可达使用）。
        self._sse_slot = threading.BoundedSemaphore(max(1, int(BRIDGE_SSE_CLIENT_MAX)))
        self._slot_partition = bool(BRIDGE_SLOT_PARTITION)
        # F21 R17-B1 [γ]：keep-alive 开关（handler 侧据此切换协议与槽模型）。
        self._keepalive_enabled = bool(BRIDGE_HTTP_KEEPALIVE)
        # 连接线程租约登记表（thread ident -> _AdmissionLease；SSE 移交与线程收尾共见）。
        self._lease_registry: dict = {}
        # W10-5：listen backlog 实例级生效——socketserver 于 server_activate() 内
        # `socket.listen(self.request_queue_size)`；实例属性须先于 super().__init__ 设置。
        self.request_queue_size = BRIDGE_LISTEN_BACKLOG
        super().__init__(*args, **kwargs)
        # per-request 槽模式 = keep-alive 开 且 handler 声明支持（自定义 handler 走旧语义）。
        self._per_request_slots = bool(
            self._keepalive_enabled
            and getattr(self.RequestHandlerClass, "eureka_per_request_slots", False)
        )
        self._conn_slot = (
            threading.BoundedSemaphore(max(1, int(BRIDGE_MAX_CONNECTIONS)))
            if self._per_request_slots else None
        )
        self._metrics = _BridgeServerMetrics(
            BRIDGE_MAX_WORKERS,
            BRIDGE_LISTEN_BACKLOG,
            sse_client_capacity=(int(BRIDGE_SSE_CLIENT_MAX) if self._slot_partition else 0),
            connections_capacity=(
                int(BRIDGE_MAX_CONNECTIONS) if self._per_request_slots else BRIDGE_MAX_WORKERS
            ),
            read_coalesce_ttl_ms=max(0, int(BRIDGE_READ_COALESCE_TTL_MS)),
        )
        # F21 R17-B1 [β]：只读微合流器（TTL=0 -> None = 逐字节旧行为）。
        self._read_coalescer = (
            _ReadCoalescer(BRIDGE_READ_COALESCE_TTL_MS / 1000.0, self._metrics)
            if BRIDGE_READ_COALESCE_TTL_MS > 0 else None
        )

    # ---- F21 R17-B1：槽位账本（worker / conn / SSE token） -------------------------

    def _acquire_worker_slot(self) -> None:
        self._slot.acquire()
        self._metrics.worker_started()

    def _release_worker_slot(self) -> None:
        self._slot.release()
        self._metrics.worker_finished()

    def _acquire_conn_slot(self) -> None:
        assert self._conn_slot is not None
        self._conn_slot.acquire()
        self._metrics.conn_started()

    def _release_conn_slot(self) -> None:
        assert self._conn_slot is not None
        self._conn_slot.release()
        self._metrics.conn_finished()

    def get_request(self) -> Any:
        """W10-5：accept 层计数——成功 = accepted，OSError = rejected（原样上抛）。

        `socketserver.BaseServer._handle_request_noblock` 对 get_request 的 OSError
        静默吞掉（该连接不可服务）；本覆写在其前登记计数后原样上抛，语义零变化。
        """
        try:
            request, client_address = super().get_request()
        except OSError:
            self._metrics.mark_rejected()
            raise
        self._metrics.mark_accepted()
        return request, client_address

    def process_request(self, request: Any, client_address: Any) -> None:
        """覆盖 ThreadingMixIn：准入槽限流 + daemon 线程（原实现无界 spawn）。

        W10-5：登记「已 accept、未取槽」队列深度（应用层排队窗口）。
        F21 R17-B1：准入槽按模式二选一——per-request 模式取连接准入槽（`_conn_slot`，
        空闲 keep-alive 连接占之、worker 槽按请求另计）；旧模式取 worker 槽（一连接
        一请求，逐字节旧行为）。满时本调用阻塞 accept 循环 → 新连接入内核 backlog
        排队（W10-5 背压语义保持，仅阈值按模式取值）。
        """
        metrics = self._metrics
        metrics.enter_queue()
        if self._conn_slot is not None:
            lease = _AdmissionLease(self, _AdmissionLease.CONN)
            self._acquire_conn_slot()
        else:
            lease = _AdmissionLease(self, _AdmissionLease.WORKER)
            self._acquire_worker_slot()
        metrics.leave_queue()
        try:
            threading.Thread(
                target=self._run_bounded,
                args=(request, client_address, lease),
                daemon=self.daemon_threads,
            ).start()
        except Exception:
            # W10-5：线程启动失败 = 桥自身无法服务该连接（归类 rejected）——
            # 计数 + 释放槽位（修复原实现的槽位泄漏），异常原样上抛。
            metrics.mark_rejected()
            lease.release()
            raise

    def _run_bounded(self, request: Any, client_address: Any,
                     lease: Optional[_AdmissionLease] = None) -> None:
        if lease is not None:
            # 连接线程登记租约（handler.setup 经线程 ident 取回，用于 SSE α 移交）。
            self._lease_registry[threading.get_ident()] = lease
        try:
            self.process_request_thread(request, client_address)
        finally:
            if lease is not None:
                self._lease_registry.pop(threading.get_ident(), None)
                # 幂等：SSE α 移交（worker）已释放时此处为 no-op。
                lease.release()


def _prewarm_shared_client() -> None:
    """后台预热 U0 共享 client（Windows 下 httpx.AsyncClient 构造约 1.85s）。

    在全局 loop 上触发一次 prewarm() 构造并缓存，让用户首次请求
    无冷启动延迟；预热失败（核未就绪等）静默忽略，首次真实请求自愈。
    """
    try:
        _run_async(prewarm())
        logger.info("[INFO] 共享 client 预热完成（首次请求无冷启动）")
    except Exception as exc:  # noqa: BLE001 —— 预热失败不影响启动，首次请求再构造
        logger.warning("[WARN] client 预热失败（首次请求自愈）: %s: %s", type(exc).__name__, exc)


def _is_addr_in_use(exc: OSError) -> bool:
    """判定 OSError 是否为「地址已占用」（跨平台 errno / WinError 归一）。

    F14d/SB8·F-1（2026-10-03，B1）：Windows 下 bind 已占口抛 WinError 10048
    （`winerror` 属性），Unix 为 `errno.EADDRINUSE`(98/48)——两者统一判定，
    只对「口被占」顺延，其余 bind 失败（权限/非法地址）必须原样上抛 fail-loud。

    F14d/SB8·U-B1（2026-10-03，修向甲）：并纳 Windows **WSAEACCES 10013**——
    在「绑定方设了 SO_REUSEADDR 而占用方未设」的语义下，Windows 以 10013（而非 10048）
    拒绝同口 bind（防劫持），此前被判为「非占用」以致顺延不可达。

    语义边界（诚实标注，见 batch1/U-B1 证据）：修向乙（独占绑定，见
    `_BoundedThreadingHTTPServer.allow_reuse_address=False` + `SO_EXCLUSIVEADDRUSE`）就位后，
    所有同口冲突在目标 OS 实测已统一回 10048（wintest4/5 矩阵），故 **10013 分支为防御性
    硬化、在自然路径非承重**；其存在用于覆盖「绑定方仍处 REUSE 语义」的兼容/回退路径。
    注：Windows「保留/排除端口段」bind 亦可能返回 10013，此分支会使桥跳过该段（仍受
    scan_limit 与 fail-loud 兜底约束），属可接受行为。
    """
    if exc.errno == errno.EADDRINUSE:
        return True
    winerr = getattr(exc, "winerror", None)
    if winerr in (10048, 10013):  # WSAEADDRINUSE / WSAEACCES（Windows 防劫持拒绝码）
        return True
    return False


def _strict_bind_enabled() -> bool:
    """共享模式严格绑定开关（F21 R9-3，2026-10-07）。

    env `EUREKA_BRIDGE_BIND_MODE=strict`（普通多开共享桥由 start_dev 注入）：
    期望口被占 = fail-fast（不扫描顺延），自迭代/缺省 = 保留 scan+offset。
    """
    return os.environ.get("EUREKA_BRIDGE_BIND_MODE", "").strip().lower() == "strict"


def _bind_server_with_scan(host: str, port: int, scan_limit: Optional[int] = None,
                           strict: Optional[bool] = None) -> ThreadingHTTPServer:
    """绑定监听口：期望口被占时由**绑定者自身**按 scan_limit 顺序 +1 探测顺延（B1）。

    内核（plans/03 §三.0）：free_scan 从「观察者（TS）」下移到「绑定者（Python 桥）」。
    - `port == 0`：随机口（测试/嵌入），不扫描。
    - **严格模式（F21 R9-3）**：`strict=True` 或 env `EUREKA_BRIDGE_BIND_MODE=strict` 时
      期望口被占 → 立即 `OSError` fail-fast——**禁止扫描回退**（16:33 孤儿桥
      8771/8773 的直接来源：共享口被活桥占着时旧行为顺延绑他口 + 写错口 sidecar）。
    - 非严格（自迭代）：期望口被占（EADDRINUSE）→ 自 `port` 起 +1 顺序探测，跳过的
      候选只有「被占」；成功即以**实际口**返回 server（调用方据此落 sidecar），
      并 `[WARN]` 显式记录。
    - 扫描耗尽 → 抛 `OSError`（fail-loud）——绝不静默改绑别的口。

    Returns:
        已绑定（bind+activate）的 `_BoundedThreadingHTTPServer` 实例。
    """
    if port == 0:
        return _BoundedThreadingHTTPServer((host, 0), _BridgeHandler)
    if strict is None:
        strict = _strict_bind_enabled()
    if strict:
        try:
            return _BoundedThreadingHTTPServer((host, port), _BridgeHandler)
        except OSError as exc:
            if _is_addr_in_use(exc):
                logger.error(
                    "[ERROR] 共享严格绑定：期望口 %d 被占，禁止扫描回退（fail-fast；"
                    "不绑他口、不写错口 sidecar）", port)
                raise OSError(
                    f"共享严格绑定：期望口 {port} 被占，禁止扫描回退（fail-fast）"
                ) from exc
            raise  # 非占用错误（权限/非法地址）：原样上抛
    limit = BRIDGE_SCAN_LIMIT if scan_limit is None else scan_limit
    last_exc: Optional[OSError] = None
    for offset in range(0, limit + 1):
        candidate = port + offset
        try:
            server = _BoundedThreadingHTTPServer((host, candidate), _BridgeHandler)
        except OSError as exc:  # noqa: PERF203 —— 逐个候选 bind，仅在占用时顺延
            if not _is_addr_in_use(exc):
                raise  # 非占用错误（权限/非法地址）：原样上抛，不误判为顺延
            last_exc = exc
            if offset == 0:
                logger.warning(
                    "[WARN] 桥期望口 %d 被占，按 scan_limit=%d 顺序 +1 探测顺延", port, limit)
            continue
        if offset > 0:
            logger.warning("[WARN] 桥期望口 %d 被占，顺延至实际口 %d（offset=%d）",
                           port, candidate, offset)
        return server
    raise OSError(
        f"桥期望口 {port} 被占，scan_limit={limit} 内 [%d, %d] 无可用口（fail-loud，"
        f"绝不静默改绑）: {last_exc}" % (port, port + limit)
    )


def create_bridge_server(host: Optional[str] = None, port: Optional[int] = None,
                         strict: Optional[bool] = None) -> ThreadingHTTPServer:
    """创建桥接 HTTP server（不阻塞，返回已就绪实例）。

    host/port 缺省时读取环境变量 EUREKA_BRIDGE_HOST / EUREKA_BRIDGE_PORT；
    port=0 时使用随机端口（供测试/嵌入取 server.server_address[1]）。

    F14d/SB8·F-1（2026-10-03，B1）：期望口被占时由桥**自身**按 BRIDGE_SCAN_LIMIT
    顺序 +1 顺延（free_scan 下移到绑定者），扫描耗尽 fail-loud。实际绑定口由
    `server.server_address[1]` 读出（可能与期望口不同）。

    F21 R9-3（2026-10-07）：`strict`（缺省读 env EUREKA_BRIDGE_BIND_MODE=strict）
    时禁止顺延——期望口忙即 OSError fail-fast（共享模式；见 `_bind_server_with_scan`）。
    """
    global _BRIDGE_PID
    bind_host = host or os.environ.get("EUREKA_BRIDGE_HOST", BRIDGE_HOST)
    bind_port = int(port) if port is not None else int(os.environ.get("EUREKA_BRIDGE_PORT", str(BRIDGE_PORT)))
    server = _bind_server_with_scan(bind_host, bind_port, strict=strict)
    # 记录 BRG 进程 PID（2026-09-21 变更档 20260921_模块0_touch_unit跨进程HTTP化.md）：
    # touch_unit 据此判定本进程即 BRG，跳过回环 HTTP（本进程内存写已生效）
    _BRIDGE_PID = os.getpid()
    # F21 R9-2β F1（2026-10-07）：**进程级** owner pid 落 env——`python -m` 运行时存在
    # __main__ / 规范名双模块实例，模块级 _BRIDGE_PID 仅前者可见；env 使 u1/u2/u3/u6
    # 惰性导入的规范名实例同样短路，堵死桥进程自我 touch POST 洪水（自连 7.4/s 实证）。
    # 子进程继承该 env 但 pid 不同 ⇒ 正当跨进程上报不受影响。配套 _install_touch_hook：
    # 注册表写入挂 builtins 进程槽，BRG 进程内任何模块实例的 touch 直投服务实例注册表。
    os.environ["EUREKA_BRIDGE_OWNER_PID"] = str(os.getpid())
    _install_touch_hook()
    return server


def _resolve_instance_tag() -> str:
    """E60（F14d/SB8·L3）：本实例标签——env 优先，否则按 self-iteration / offset / 缺省推导。

    与 TS 侧 portSpectrum.instanceTag() 同构（真相源 = runtime_ports.json.instanceTag）。
    """
    tag = os.environ.get("EUREKA_INSTANCE_TAG")
    if tag:
        return tag
    if os.environ.get("EUREKA_SELF_ITERATION") == "1":
        offset = os.environ.get("EUREKA_SPECTRUM_OFFSET") or "20000"
        return f"self-iteration-{offset}"
    offset = os.environ.get("EUREKA_SPECTRUM_OFFSET")
    if offset and offset not in ("", "0"):
        return f"dev-{offset}"
    return "dev-default"


def resolve_sidecar_path() -> str:
    """解析桥实例归属件（sidecar）的**唯一绝对路径**（B3，写方与读方共读）。

    F14d/SB8·F-1（2026-10-03）：新增 `EUREKA_BRIDGE_SIDECAR_PATH` env（每实例唯一）。
    缺省 = `<EUREKA_BRIDGE_LOG_DIR or <模块0>/data/logs>/bridge_instance.json`。
    与 TS 侧 `readBridgeSidecar()` 共读同一 env（跨语言文件契约，rules-0 §三 禁相对路径）。
    """
    env_path = os.environ.get("EUREKA_BRIDGE_SIDECAR_PATH")
    if env_path:
        return env_path
    log_dir = os.environ.get("EUREKA_BRIDGE_LOG_DIR") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "data", "logs"
    )
    return os.path.join(log_dir, "bridge_instance.json")


def write_bridge_instance_sidecar(bridge_port: int, ready: bool = True) -> Optional[str]:
    """E60（F14d/SB8·L3）：写「桥实例归属」**独立运行时件**（非事件信封）。

    用途：多开浅隔离允许共享核/桥时，「无跨实例串扰」第三条「副作用可辨认归属」需
    可按 instanceTag 归因到实例 A 或 B。本件落 env 驱动的桥日志目录（每实例各写各的），
    与 runtime_ports.json 同族（独立运行时件）⇒ 对 M1（子会话事件信封字节）零影响。

    F14d/SB8·F-1（2026-10-03，B2/B3）：真相源统一——
    - 路径经 `resolve_sidecar_path()` 统一（`EUREKA_BRIDGE_SIDECAR_PATH` env 化）；
    - **原子写**（写 `.tmp` → `os.replace`），避免消费者读到半截文件；
    - 增补 `schemaVersion:"1.0.0"` / `ready:true` / `boundAtMs`（epoch 毫秒，与
      `/healthz.pid` 构成第二证据源）；保留既有九字段；
    - 写失败 = **ERROR 显式**（此前仅 warning 静默）。
    """
    path = resolve_sidecar_path()
    tmp_path = path + ".tmp"
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        payload = {
            "schemaVersion": "1.0.0",
            "ready": bool(ready),
            "instanceTag": _resolve_instance_tag(),
            "pid": os.getpid(),
            "bridgeHost": os.environ.get("EUREKA_BRIDGE_HOST", BRIDGE_HOST),
            "bridgePort": bridge_port,
            "boundAtMs": int(time.time() * 1000),
            # F21 Wave3 F1：取**动态当前锚**（重锚后由 _sidecar_kernel_reconciler 刷新），
            # 非启动 env 快照——核迁口后 sidecar 不再指死口。
            "kernelBaseUrl": getattr(_kernel_cfg, "KERNEL_BASE_URL",
                                     os.environ.get("EUREKA_KERNEL_BASE_URL", "http://localhost:4096")),
            "runtimePortsFile": os.environ.get("EUREKA_RUNTIME_PORTS_FILE", ""),
            "spectrumOffset": os.environ.get("EUREKA_SPECTRUM_OFFSET", "0"),
            "selfIteration": os.environ.get("EUREKA_SELF_ITERATION") == "1",
            "asOf": datetime.now().astimezone().isoformat(),
        }
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, path)  # 原子替换（Windows 同卷原子）
        logger.info("[INFO] 桥实例归属件已落盘: %s (instanceTag=%s, bridgePort=%s)",
                    path, payload["instanceTag"], bridge_port)
        return path
    except OSError as exc:  # noqa: BLE001 —— 归属件写入失败须显式 ERROR（B2）
        logger.error("[ERROR] 桥实例归属件写入失败（真相源不可落盘，消费方将 fail-loud）: %s", exc)
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
        return None


def clear_bridge_instance_sidecar() -> None:
    """优雅退出时删除 sidecar（B4）——防陈旧 sidecar（旧 pid/口）被消费方读到。"""
    path = resolve_sidecar_path()
    try:
        os.remove(path)
        logger.info("[INFO] 桥实例归属件已清理（优雅退出）: %s", path)
    except FileNotFoundError:
        pass
    except OSError as exc:  # noqa: BLE001 —— 清理失败不阻断退出
        logger.warning("[WARN] 桥实例归属件清理失败: %s", exc)


def _sidecar_kernel_reconciler(bridge_port: int, interval_s: float = 60.0) -> None:
    """F21 Wave3 F1：周期对账 sidecar.kernelBaseUrl 与当前核锚——重锚后刷新 sidecar。

    窗口标定：60s = 核迁口为罕见事件（单机日级），sidecar.kernelBaseUrl 是
    诊断/消费参考字段（非寻址权威），分钟级一致性足够；对账为一次文件读 +
    条件重写（写仅发生在锚漂移后一次），稳态零写。
    """
    while True:
        time.sleep(interval_s)
        try:
            sc = None
            path = resolve_sidecar_path()
            try:
                with open(path, "r", encoding="utf-8") as f:
                    sc = json.load(f)
            except (OSError, ValueError):
                continue
            if not isinstance(sc, dict) or sc.get("ready") is not True:
                continue
            current = getattr(_kernel_cfg, "KERNEL_BASE_URL", None)
            if current and sc.get("kernelBaseUrl") != current:
                write_bridge_instance_sidecar(bridge_port)
                logger.info("[INFO] sidecar 核锚对账刷新：%s -> %s",
                            sc.get("kernelBaseUrl"), current)
        except Exception:  # noqa: BLE001 —— 对账线程永不退出（观测面，不承载正确性）
            pass


# ---- F21 R9-3：错口自杀哨（双保险） --------------------------------------------
# 正常路径由严格绑定（_bind_server_with_scan strict）在 bind 前拦下；本哨防任何
# **未来路径**（如新调用方显式 port=0/scan 复活/绑定后口被腾挪）再产出孤儿桥：
# 共享模式（env EUREKA_BRIDGE_BIND_MODE=strict）下 实绑口≠期望口 → 宽限后 exit(2)。
STRICT_EXIT_GRACE_S = 2.0


def strict_port_mismatch(expected_port, actual_port) -> bool:
    """错口判定（纯函数，供测试/审计）：严格模式 且 期望口非 0/None 且 实绑口不符 → True。"""
    if not _strict_bind_enabled():
        return False
    if not expected_port:
        return False
    try:
        return int(actual_port) != int(expected_port)
    except (TypeError, ValueError):
        return True


def enforce_strict_bound_port(expected_port, actual_port,
                              sleep_fn=time.sleep, exit_fn=os._exit) -> bool:
    """错口自杀哨执行体：判定成立 → CRITICAL 显式 + 短宽限 + exit(2)。返回是否触发。

    exit_fn/sleep_fn 可注入（测试观察真实决策与退出码；宽限不承载正确性时限）。
    """
    if not strict_port_mismatch(expected_port, actual_port):
        return False
    logger.critical(
        "[CRITICAL] 共享严格模式错口：期望口 %s 实绑 %s —— %.1fs 宽限后 exit(2)"
        "（双保险哨；防任何未来路径再产孤儿桥）",
        expected_port, actual_port, STRICT_EXIT_GRACE_S)
    sleep_fn(STRICT_EXIT_GRACE_S)
    exit_fn(2)
    return True


def run_bridge(host: Optional[str] = None, port: Optional[int] = None) -> None:
    """阻塞启动桥接（供 python -m 与编排脚本调用），Ctrl+C 优雅退出。"""
    server = create_bridge_server(host, port)
    actual_port = server.server_address[1]
    # F21 R9-3：错口自杀哨（双保险）——严格模式下 实绑口≠期望口 即退出（不冒领口）
    expected_port = int(port) if port is not None else int(
        os.environ.get("EUREKA_BRIDGE_PORT", str(BRIDGE_PORT)))
    enforce_strict_bound_port(expected_port, actual_port)
    # E60（F14d/SB8·L3）：落「桥实例归属」独立运行时件（instanceTag 承载，供无串扰实测）
    write_bridge_instance_sidecar(actual_port)
    logger.info("[INFO] U0 跨进程桥接已启动: http://%s:%s -> u0_kernel_adapter -> %s",
                server.server_address[0], actual_port, os.environ.get("EUREKA_KERNEL_BASE_URL", "http://localhost:4096"))
    # 治理消费者配置（S2 运行时接入）：stage 标识 + 锚点目录（环境变量可覆盖）
    # S2-b：bus_publish_fn 绑定 _sse_bus_publish——Homura 委派事件经 SSE raw 帧
    # 注入主线流（人类可见 subagent-start / subagent-finish）。
    from 模块1_治理事件日志 import u1_governance_ledger
    from 模块5_独立评测调度 import u5_review_scheduler

    u5_review_scheduler.set_ledger(u1_governance_ledger)
    # S3b Task 3（U6 网关注入，2026-08-31）→ S4.5 T6（2026-09-01 契约 2.0.0）：
    # U6 信号出口接线升级为 _wire_u6_delivery——set_ledger(u1) + set_delivery
    # （SSE bus 投递通道，信封 u6_signal.v2.published）+ set_signal_gateway +
    # B8 补接线 u2_upgrade_reconcile.set_gateway（T1 §五-1：生产从未接线）。
    # 编排层接线（唯一合法跨模块组装点）；提取为函数供测试真实执行。
    _wire_u6_delivery()
    # S4.5 T8（2026-09-01，A1/A8 迁移）：consumer 侧 question_card 改道注入——与
    # set_signal_gateway 注入同一 u6 模块对象（鸭子类型 publish；consumer 按任务
    # 纪律不直接 import 模块6，经 configure 注入与 bus_publish_fn 同构）。
    from 模块6_人机信号网关 import u6_human_signal_gateway

    configure_governance(
        stage_id=os.environ.get("EUREKA_BRIDGE_STAGE_ID", "S2"),
        anchors_dir=os.environ.get("EUREKA_BRIDGE_ANCHORS_DIR") or None,
        bus_publish_fn=_sse_bus_publish,
        route_conclusion_fn=_route_gn004_conclusion,
        signal_gateway=u6_human_signal_gateway,
        # F21 R11 G-A（2026-10-10）：无 loop 消费线程的协程调度回调——GN-004 SSE
        # 兜底结算经 run_coroutine_threadsafe 投递桥全局 loop（防「无事件循环」假失败）。
        loop_schedule_fn=_schedule_on_bridge_loop,
    )
    # P4（S4.5 T10.5，2026-09-02）：进程重启恢复语义——① 四内存态显式失效留痕
    # （_PENDING_ASK/_PENDING_ANCHORS/_SEEN_EVENT_IDS/待投队列随上一进程蒸发）；
    # ② recovery_required 事务失败关闭收口（观察器 task 已蒸发，只标记不收口 =
    # 永久悬挂，见 20260902_模块0_P4进程内存态恢复语义.md §2.2/§2.3）。
    governance_mark_state_invalidated()
    settled = governance_settle_recovery()
    if settled:
        logger.info("[INFO] P4-2 重启收口：%d 个 recovery_required 事务已按失败关闭结算", settled)
    # 后台预热共享 client（消除首次请求冷启动 1.85s）
    threading.Thread(target=_prewarm_shared_client, daemon=True, name="eureka-bridge-prewarm").start()
    # F21 Wave3 F1：sidecar 核锚对账线程——重锚后 sidecar.kernelBaseUrl 刷新
    # （60s 周期：核迁口为罕见事件，sidecar.kernelBaseUrl 为诊断/参考字段非寻址
    # 权威〔消费方 resolveBridgeActualBase 只读 bridgePort〕，分钟级刷新足够）。
    threading.Thread(target=_sidecar_kernel_reconciler, args=(actual_port,),
                     daemon=True, name="eureka-bridge-sidecar-reconciler").start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("[INFO] 桥接收到中断信号，正在关闭")
    finally:
        server.server_close()
        # B4（F-1）：优雅退出删除 sidecar——防陈旧 sidecar（旧 pid/口）被消费方读到。
        clear_bridge_instance_sidecar()


class _AsyncLogWriter(logging.Handler):
    """F21 R9-2β F3（2026-10-07）异步文件日志 writer——请求线程绝不直接做磁盘 IO。

    背景：旧 FileHandler 每次 emit 同步 append（460MB 累积 + 每请求线程阻塞，
    R9-2α inv §H5 定谳的放大器之一）。改为有界 deque（drop-oldest）+ 单 daemon
    writer 线程批量落盘；溢出丢弃计数（观测面可查，不静默）。格式化在 emit 线程
    完成（logging.Handler 约定），磁盘写全部收敛到 writer 线程。
    """

    _FLUSH_INTERVAL_S = 0.2
    _CAPACITY = 8192

    def __init__(self, path: str) -> None:
        super().__init__()
        self.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        self._buf: deque = deque(maxlen=self._CAPACITY)
        self._lock = threading.Lock()
        self._dropped = 0
        self._fh = open(path, "a", encoding="utf-8", buffering=1)
        threading.Thread(target=self._run, daemon=True, name="eureka-bridge-logwriter").start()

    def emit(self, record: logging.LogRecord) -> None:
        try:
            msg = self.format(record)
            with self._lock:
                if len(self._buf) == self._buf.maxlen:
                    self._dropped += 1  # drop-oldest（deque 自动覆盖，此处仅计数）
                self._buf.append(msg)
        except Exception:  # noqa: BLE001 —— 日志路径故障不进请求线程
            pass

    def _run(self) -> None:
        while True:
            time.sleep(self._FLUSH_INTERVAL_S)
            with self._lock:
                batch = list(self._buf)
                self._buf.clear()
            for line in batch:
                try:
                    self._fh.write(line + "\n")
                except Exception:  # noqa: BLE001 —— 单行失败不杀 writer
                    pass


def main() -> None:
    # EUREKA_BRIDGE_LOG_LEVEL（F3 配套）：观测面端点排障时置 DEBUG 可见 healthz/touch 行
    level_name = os.environ.get("EUREKA_BRIDGE_LOG_LEVEL", "INFO").upper()
    logging.basicConfig(level=getattr(logging, level_name, logging.INFO),
                        format="%(asctime)s [%(levelname)s] %(message)s")
    # E59（F14d/SB8·L1）：桥日志落点 env 化（EUREKA_BRIDGE_LOG_DIR）——多实例各写各自日志。
    # F3：FileHandler → _AsyncLogWriter（异步批量落盘，请求线程零磁盘 IO）。
    log_dir = os.environ.get("EUREKA_BRIDGE_LOG_DIR") or os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "data", "logs"
    )
    os.makedirs(log_dir, exist_ok=True)
    logging.getLogger().addHandler(_AsyncLogWriter(os.path.join(log_dir, "bridge.log")))
    run_bridge()


if __name__ == "__main__":
    main()

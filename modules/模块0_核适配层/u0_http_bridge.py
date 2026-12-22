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
    （U0 碰核地址沿用 EUREKA_KERNEL_BASE_URL / lease；D15 起消费方 lease 优先：
      `kernel_instance.json` 健康校验 → canonical 4096 单次探测；**不扫描、不读 runtime_ports 旧值**）
"""

import asyncio
import errno
import functools
import hashlib
import inspect
import importlib
import json
import copy
import logging
import os
import queue
import re
import select
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request
import uuid
from collections import defaultdict, deque, OrderedDict
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Optional
from urllib.parse import parse_qs, quote, urlencode, urlsplit

from . import u0_kernel_adapter as _kernel_cfg  # 懒加载：启动时立即取，避免首包慢改模块
from . import u0_capability_exposure as _exposure  # f26 WP3：自压缩暴露 fail-closed 准入门
from . import u0_capability_ledger as _cap_ledger
from . import u0_provider_catalog as _provider_catalog  # Phase B: provider 契约 context 上限只读投影
from . import u0_session_capability_bridge as _cap_bridge  # f28 C3: capability route table (single source, production consumer)  # f28 C3/C6：桥层幂等账本（键派生同源）
from . import u0_capacity_params as _capacity  # W10-2 桥容量参数单点定义（env 前缀统一）
from . import u0_prompt_segment_sink as _segment_sink  # f26 C9: mode prompt segment sink (eureka {file:})
from .prompt_segments import council_discipline as _council  # 2026-12-08: council prompt override (指挥·议会档)
from . import u0_mode_control as _mode_control  # F3-A: machine token + minimal mode-switch audit
from . import u0_madoka_gate as _madoka_gate  # f26 W4-M1: madoka 单一状态源门控（桥侧消费点）
from . import u0_madoka_capability_gate as _cap_gate  # f26 W4-M1b WP7: 桥面能力门控收敛点
from . import u0_hsg_signal as _hsg_signal  # f37 C-HSG-16 S5: four-boundary HSG observer/wiring
from . import u0_gb2_endpoints as _gb2  # GB2 Wave3: URSL / idempotency / children / HSG anchor 组合根
try:  # f37 W3-0 协议面（tick/outbox/status）；非包加载兜底
    from . import b7_protocol as _b7_protocol
except ImportError:  # pragma: no cover - 直跑兜底
    import b7_protocol as _b7_protocol  # type: ignore
try:  # f37 W5-03 日志轮转 helper（桥只接线，不改 helper 语义）
    from . import u0_log_rotation as _log_rotation
except ImportError:  # pragma: no cover - 直跑兜底
    import u0_log_rotation as _log_rotation  # type: ignore
from .u0_kernel_adapter import (
    EventStreamHandle,
    KernelConnectionError,
    KernelTimeoutError,
    PermissionReplyError,
    QuestionReplyError,
    SubagentSpawnError,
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
    submission_ledger_health as governance_ledger_health,
    resolve_human_decision as governance_resolve_human_decision,
    resolve_submission_decision as governance_resolve_submission_decision,
    settle_submission_human_aborted,
    submit_governance as governance_submit,
    wait_submission_terminal as governance_wait_submission_terminal,
)

# 模块17 公开契约消费（anyaforger_api.pyi 1.0.0；经 anyaforger_public 公开入口）。
_M17_MODULE_DIR = os.path.normpath(
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "模块17_anyaforger-system")
)
if _M17_MODULE_DIR not in sys.path:
    sys.path.insert(0, _M17_MODULE_DIR)
try:
    from anyaforger_public import (  # type: ignore[import-not-found]
        AnyAForgerProvider,
        build_envelope as _m17_build_envelope,
        canonical_axes as _m17_canonical_axes,
        create_provider,
        map_transport_health as _m17_map_transport_health,
    )
    _ANYA_PUBLIC_IMPORT_ERROR: Optional[str] = None
except Exception as _anya_import_exc:  # pragma: no cover - 安全退化
    AnyAForgerProvider = Any  # type: ignore[misc,assignment]
    _m17_build_envelope = None
    _m17_canonical_axes = None
    create_provider = None
    _m17_map_transport_health = None
    _ANYA_PUBLIC_IMPORT_ERROR = f"{type(_anya_import_exc).__name__}: {_anya_import_exc}"

_ANYA_PROVIDER_LOCK = threading.RLock()
_ANYA_PROVIDER: Optional[AnyAForgerProvider] = None
_ANYA_PROVIDER_SOURCE = "uninitialized"


def init_anyforger_provider(
    provider: Optional[AnyAForgerProvider] = None,
    *,
    config: Optional[dict] = None,
) -> Optional[AnyAForgerProvider]:
    """桥启动装配：构造/注入模块17 provider（公开工厂 create_provider）。"""
    global _ANYA_PROVIDER, _ANYA_PROVIDER_SOURCE
    with _ANYA_PROVIDER_LOCK:
        if provider is not None:
            _ANYA_PROVIDER = provider
            _ANYA_PROVIDER_SOURCE = "injected"
            return provider
        if create_provider is None:
            _ANYA_PROVIDER = None
            _ANYA_PROVIDER_SOURCE = "import_unavailable"
            return None
        try:
            normalized = (
                dict(config)
                if config is not None
                else {"transport_channel": "bridge_to_kernel"}
            )
            _ANYA_PROVIDER = create_provider(normalized)  # type: ignore[misc]
            _ANYA_PROVIDER_SOURCE = "create_provider"
        except Exception as exc:  # noqa: BLE001
            _ANYA_PROVIDER = None
            _ANYA_PROVIDER_SOURCE = f"create_provider_failed:{type(exc).__name__}"
        return _ANYA_PROVIDER


def get_anyforger_provider() -> Optional[AnyAForgerProvider]:
    provider = _ANYA_PROVIDER
    if provider is not None:
        return provider
    return init_anyforger_provider()


def _anyaforger_public_metadata() -> dict:
    """只读 anyaforger_public 公开元信息（version / threshold_version；绝不抛异常）。"""
    try:
        mod = importlib.import_module("anyaforger_public")
        version = getattr(mod, "__version__", None)
        threshold_version = getattr(mod, "DEFAULT_THRESHOLD_VERSION", None)
        version = version if isinstance(version, str) and version else None
        threshold_version = (
            threshold_version
            if isinstance(threshold_version, str) and threshold_version
            else None
        )
        available = version is not None and threshold_version is not None
        return {
            "version": version,
            "threshold_version": threshold_version,
            "available": available,
            "import_error": None,
        }
    except Exception as exc:  # noqa: BLE001 —— import/读取异常给安全空值不抛出
        return {
            "version": None,
            "threshold_version": None,
            "available": False,
            "import_error": f"{type(exc).__name__}: {exc}",
        }


def anyforger_provider_status() -> dict:
    meta = _anyaforger_public_metadata()
    provider_ready = _ANYA_PROVIDER is not None and (
        create_provider is not None or _ANYA_PROVIDER_SOURCE == "injected"
    )
    return {
        "provider_ready": provider_ready,
        "source": _ANYA_PROVIDER_SOURCE,
        "import_error": _ANYA_PUBLIC_IMPORT_ERROR or meta.get("import_error"),
        "version": meta.get("version"),
        "threshold_version": meta.get("threshold_version"),
        "available": meta.get("available", False),
    }


init_anyforger_provider()

# f28 C3（2026-11-04）：生产桥消费 `u0_session_capability_bridge` 的唯一路由表。
# 键派生仍只认机制层 `模块3.capability_keys`（经账本模块 `derive_key` 间接调用），
# 桥层不拼串；注册失败不影响其它路由（能力端点调用时 fail-closed）。
_cap_bridge.register_key_deriver(_cap_ledger.derive_key)

# f28 I4（2026-11-04）：只依赖 public 契约读取能力语义投影；不 import 模块3。
# 数据流：模块3 生产者写 artifact → 本消费者按 public schema 校验（fail-closed）
# → 桥面 `GET /api/capability/semantics` 原样返回。模块0 不复制能力清单/幂等分类。
try:  # 包加载（生产路径）
    from . import u0_capability_semantics_consumer as _cap_semantics_consumer  # type: ignore
except ImportError:  # pragma: no cover - 直跑兜底
    import u0_capability_semantics_consumer as _cap_semantics_consumer  # type: ignore


def capability_semantics_projection() -> dict:
    """只读投影：public 契约校验后的能力语义 → 桥面 JSON（纯函数）。"""
    return _cap_semantics_consumer.get_projection()


#: 导入期快照（生产消费的直接证据；artifact/schema 缺失或不合法 → 桥拒绝启动）。
CAPABILITY_SEMANTICS = capability_semantics_projection()


# ---- 上下文用量（Phase B，2026-12-09）：provider 契约 context 上限只读投影 ----------
# 分母 `limit.context` 的单一读出口（基线 §五）；供 GUI/TUI 消费。
# 消费者侧对未知/非法值一律 `null`（不伪造、不 500）；契约不可读由 handler 降级为空表。

def _context_from_model_value(value: Any) -> Optional[int]:
    """从契约 model 值（string | object）抽取合法正整数 `limit.context`；否则 None。"""
    if not isinstance(value, dict):
        return None
    limit = value.get("limit")
    if not isinstance(limit, dict):
        return None
    context = limit.get("context")
    if isinstance(context, bool) or not isinstance(context, int) or context <= 0:
        return None
    return context


def _provider_limits_projection(contract: Any, *, now_ms: Optional[int] = None) -> dict:
    """把生效 provider 契约投影为 ``{"models": {ref: {"context": int|null}}, "as_of": ms}``。

    - 汇总所有 provider 的 models（ref 冲突时后者覆盖前者；ref 用 provider 内 model ref）；
    - `context` 缺失/未知 → `null`（不伪造）；
    - 契约缺失/非 object → 空表（不抛、不 500）。
    """
    as_of = int(time.time() * 1000) if now_ms is None else int(now_ms)
    models_out: dict[str, dict] = {}
    providers = contract.get("providers") if isinstance(contract, dict) else None
    if isinstance(providers, dict):
        for entry in providers.values():
            if not isinstance(entry, dict):
                continue
            models = entry.get("models")
            if not isinstance(models, dict):
                continue
            for raw_ref, value in models.items():
                ref = str(raw_ref).strip()
                if not ref:
                    continue
                models_out[ref] = {"context": _context_from_model_value(value)}
    return {"models": models_out, "as_of": as_of}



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


# F702 面-E F5（add-only）：全局 loop 的调度滞后（loop-lag）采样器。
# 观测边界：仅度量该 event loop 的「期望定时 vs 实到」偏差（调度/阻塞滞后），
# 不改任何调度语义；无 metrics 消费者时 sinks 为空、零副作用。
_LOOP_LAG_INTERVAL_S = 0.05
_loop_lag_sinks: list = []
_loop_lag_started = False


def _register_loop_lag_sink(metrics: Any) -> None:
    """登记一个 metrics 消费端并（幂等）启动 loop-lag 采样器。"""
    global _loop_lag_started
    try:
        # F5（add-only）：可经 env 关闭（默认 ON；测试/隔离可置 0 复现旧行为）。
        if os.environ.get("EUREKA_BRIDGE_LOOP_LAG_PROFILE", "1").strip().lower() in ("0", "off", "false"):
            return
        if metrics is not None and metrics not in _loop_lag_sinks:
            _loop_lag_sinks.append(metrics)
        loop = _get_global_loop()
        if not _loop_lag_started:
            _loop_lag_started = True
            loop.call_soon_threadsafe(_loop_lag_bootstrap, loop)
    except Exception:  # noqa: BLE001 —— 观测面异常绝不干扰桥启动
        pass


def _loop_lag_bootstrap(loop: asyncio.AbstractEventLoop) -> None:
    state = {"expected": loop.time() + _LOOP_LAG_INTERVAL_S}
    loop.call_at(state["expected"], _loop_lag_tick, loop, state)


def _loop_lag_tick(loop: asyncio.AbstractEventLoop, state: dict) -> None:
    try:
        now = loop.time()
        lag_ms = max(0.0, (now - state["expected"]) * 1000.0)
        for m in list(_loop_lag_sinks):
            try:
                m.record_loop_lag(lag_ms)
            except Exception:  # noqa: BLE001
                pass
        state["expected"] += _LOOP_LAG_INTERVAL_S
        # 严重滞后（>1 个周期）时重锚，避免一次停顿后迸发补跑。
        if now - state["expected"] > _LOOP_LAG_INTERVAL_S:
            state["expected"] = now + _LOOP_LAG_INTERVAL_S
        loop.call_at(state["expected"], _loop_lag_tick, loop, state)
    except Exception:  # noqa: BLE001 —— 采样器自愈：异常即停止，不拖垮 loop
        pass


def _run_async(coro: Any) -> Any:
    """把协程提交到全局 event loop 并阻塞等待结果（handler 线程安全）。

    异常会原样 re-raise 到调用线程（_dispatch 统一映射为 4xx/5xx）。
    """
    loop = _get_global_loop()
    future = asyncio.run_coroutine_threadsafe(coro, loop)
    return future.result()


async def _await_status_read(coro: Any, timeout_s: float) -> Any:
    """B1（2026-12-04）：status/active 核读有界等待。

    `timeout_s > 0` → `asyncio.wait_for` 有界；超界取消底层请求并抛
    `KernelTimeoutError`（`_dispatch`/`_bp2_map_upstream_error` 映射 504）。
    `<= 0` → 不设界（逐字节旧行为，受核读超时 300s 约束）。底层协程异常原样上浮。
    """
    if timeout_s and timeout_s > 0:
        try:
            return await asyncio.wait_for(coro, timeout=timeout_s)
        except (asyncio.TimeoutError, TimeoutError) as exc:
            raise KernelTimeoutError(
                f"核 /session/status 读取有界超时（{timeout_s}s）") from exc
    return await coro


def _extract_model_ref(payload: Any) -> Optional[dict]:
    """从会话 Info / 消息 Info 中提取核 ``SummarizePayload`` 所需模型标识。

    兼容两种形状：
    - legacy opencode：``{"model": {"id"|"modelID", "providerID", ...}}``
    - Prokaryon：``{"model": {"model_id", "provider", ...}}``
    统一返回 ``{"providerID", "modelID"}``（空串不返回）。

    兜底（Prokaryon 消息形）：``data.model`` 为字符串（如 ``"deepseek-flash"``）且同一
    holder / ``data`` / 顶层可得 provider 时，拼成 ``{"providerID","modelID"}``；
    **无 provider 不返回**（不猜 provider）。
    """
    if not isinstance(payload, dict):
        return None
    data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
    holders = [payload]
    info = payload.get("info")
    if isinstance(info, dict):
        holders.insert(0, info)
    if data:
        holders.insert(0, data)
    for holder in holders:
        model = holder.get("model")
        if not isinstance(model, dict):
            continue
        model_id = model.get("id") or model.get("modelID") or model.get("model_id")
        provider_id = model.get("providerID") or model.get("provider")
        if isinstance(model_id, str) and model_id and isinstance(provider_id, str) and provider_id:
            return {"providerID": provider_id, "modelID": model_id}
    # Prokaryon 兜底：字符串 model + 同 holder / data / 顶层 provider（不猜 provider）。
    for holder in holders:
        model = holder.get("model")
        if not isinstance(model, str) or not model:
            continue
        provider = None
        for src in (holder, data, payload):
            if not isinstance(src, dict):
                continue
            candidate = (src.get("provider") or src.get("providerID")
                         or src.get("model_provider"))
            if isinstance(candidate, str) and candidate:
                provider = candidate
                break
        if provider:
            return {"providerID": provider, "modelID": model}
    return None


# ---- 桥侧 /message 全量分页（风险 A）-------------------------------------------
# 核 ``execution.messages`` 默认 ``limit=50``、校验上限 ``200``。桥若只取第一页，
# 对 >50 条消息的会话，后续新增消息只追加在末尾 → 内容边界键不变 → 重复 compact
# 命中旧账本记录回放（静默假成功、不压缩新内容）。故按 ``next_cursor`` 拉全量。
_COMPACT_MESSAGE_PAGE_SIZE = 200
_COMPACT_MESSAGE_MAX_PAGES = 100
# 标定依据：核 messages limit 上限 = 200（execution.messages 校验 1..200）；
# 100 页 × 200 = 20000 条，远超单会话实测规模（live ses_q7att... 共 83 条）。
# 达到页上限视为异常：调用方须把「已截断 + 最后 cursor」纳入键，不得静默取前 N 页。


def _fetch_accepts_params(fetch: Any) -> bool:
    """fetch 是否接受 ``params`` 关键字（真实核适配器接受；旧 fake 可能不接受）。"""
    try:
        params = inspect.signature(fetch).parameters
    except (TypeError, ValueError):
        return False
    if "params" in params:
        return True
    return any(p.kind is inspect.Parameter.VAR_KEYWORD for p in params.values())


def _message_rows(payload: Any) -> list:
    """把 ``/message`` 结果归一为 list（Prokaryon dict / legacy list 双形）。"""
    if isinstance(payload, dict):
        rows = payload.get("messages")
    elif isinstance(payload, list):
        rows = payload
    else:
        rows = None
    return rows if isinstance(rows, list) else []


def _projection_seq_from_messages(messages: Any) -> int:
    """历史信封顶层 ``projectionSeq`` = max(适用 message.seq)；无合法 seq → ``0``。

    2026-12-10（P1 投影鲁棒性地基，add-only）：版本源取核 per-aggregate 消息 ``seq``
    （基线 §三；非 DB updatedAt / 非主进程合成 epoch）。兼容两种消息形：桥投影数组
    条目（``id/type/.../seq``）与核原生条目（``message_id/role/seq/...``）。空历史 /
    全无 seq / 非 list → ``0``（INV-2 保守：不误清已应用内容）。只读、不改消息本身。
    """
    if not isinstance(messages, list):
        return 0
    best: Optional[int] = None
    for item in messages:
        if not isinstance(item, dict):
            continue
        seq = item.get("seq")
        if isinstance(seq, int) and not isinstance(seq, bool):
            if best is None or seq > best:
                best = seq
    return best if best is not None else 0


async def _fetch_all_messages(session_id: str, fetch: Any) -> tuple[list, bool, Any]:
    """拉取会话全量消息（分页）；返回 ``(rows, truncated, last_cursor)``。

    - 核 ``{messages, next_cursor}`` 形状：按 ``next_cursor`` 推进；
    - legacy list 形状 / 不支持 ``params`` 的 fetch：单页即全量（旧行为不变）；
    - 达到页上限、或 cursor 非前进/非法（无法继续分页）→ ``truncated=True``：
      调用方须把截断与 cursor 纳入键，**不得以部分内容冒充全量**（防 fail-open 回放）。
    """
    path = f"/session/{session_id}/message"
    if not _fetch_accepts_params(fetch):
        payload = await fetch("GET", path)
        return _message_rows(payload), False, None
    collected: list = []
    after_seq = -1
    seen: set = set()
    last_cursor = None
    for _ in range(_COMPACT_MESSAGE_MAX_PAGES):
        payload = await fetch("GET", path, params={
            "after_seq": after_seq, "limit": _COMPACT_MESSAGE_PAGE_SIZE})
        collected.extend(_message_rows(payload))
        next_cursor = payload.get("next_cursor") if isinstance(payload, dict) else None
        if not next_cursor:
            return collected, False, None
        try:
            nxt = int(next_cursor)
        except (TypeError, ValueError):
            # cursor 非法 → 无法确认已取全量：标记截断，不冒充全量。
            return collected, True, last_cursor
        if nxt in seen or nxt <= after_seq:
            # cursor 不前进 → 无法继续分页：标记截断，不冒充全量。
            return collected, True, last_cursor
        seen.add(nxt)
        last_cursor = next_cursor
        after_seq = nxt
    return collected, True, last_cursor


async def resolve_summarize_model(
    session_id: str,
    request_json: Any = None,
) -> Optional[dict]:
    """解析 compact 所需 ``{providerID, modelID}``（只读，不伪造）。

    1. 先读会话 Info 的 ``model``；
    2. 缺失则回退最后一个带 ``model`` 的消息（``/message`` 结果可为 list 或
       Prokaryon dict ``{messages: [...]}``）；
    3. 仍缺失返回 None（调用方映射 400）。
    """
    fetch = request_json or _kernel_cfg._request_json
    info = await fetch("GET", f"/session/{session_id}")
    resolved = _extract_model_ref(info)
    if resolved is not None:
        return resolved

    messages, _truncated, _cursor = await _fetch_all_messages(session_id, fetch)
    for item in reversed(messages):
        resolved = _extract_model_ref(item)
        if resolved is not None:
            return resolved
    return None


def _build_capability_request(
    capability: str,
    session_id: str,
    *,
    message_id: Optional[str] = None,
    part_id: Optional[str] = None,
    request_id: Optional[str] = None,
    body: Any = None,
    idempotency_key: Optional[str] = None,
    targets: Optional[Any] = None,
) -> dict:
    """f28 C3：生产桥的**唯一**能力请求构造点（消费 `CAPABILITY_ROUTES`）。

    返回 ``{capability, method, path, idempotency_key, body}``；``path`` 为核形状
    （不含 ``/api`` 前缀）。``targets`` 为 f28-C6 的显式键目标覆盖（compact
    内容边界键）。构造失败统一转 ``ValueError`` → 桥 400。
    """
    try:
        return _cap_bridge.build_request(
            capability,
            session_id,
            message_id=message_id,
            part_id=part_id,
            request_id=request_id,
            body=body,
            idempotency_key=idempotency_key,
            targets=targets,
        )
    except _cap_bridge.BridgeCapabilityError as exc:
        raise ValueError(str(exc)) from exc


# ---- f28-C6：compact 内容边界键 + 回放存活校验 + in-flight 互斥 ----------------------


def _message_info_parts(item: Any) -> tuple:
    if not isinstance(item, dict):
        return {}, []
    info = item.get("info")
    if not isinstance(info, dict):
        info = item
    parts = item.get("parts")
    if not isinstance(parts, list):
        parts = []
    return info, parts


def _is_compaction_message(info: dict, parts: list) -> bool:
    """识别 compaction 类消息（v2 ``type=compaction`` / v1 compaction part / summary 助手）。"""
    if str(info.get("type") or "") == "compaction":
        return True
    for part in parts:
        if isinstance(part, dict) and part.get("type") == "compaction":
            return True
    if info.get("role") == "assistant" and bool(info.get("summary")):
        return True
    return False


def compact_boundary_targets(messages: Any, model_ref: Any = None) -> list:
    """compact 的**内容边界键**：排除 compaction 类消息后的稳定内容指纹 + 模型维度。

    f28 Q6（2026-11-08，`content-v2`）：
    - **内容哈希**：签名含每条消息的 ``parts`` 内容（不只 message id）——编辑既有 part
      会改变指纹（修复 O3「编辑 part 不改键 → 回放旧摘要」盲区）；
    - **provider-model**：同一会话内容在不同模型下的摘要不可互换，纳入键维度
      （``<provider>_<model>``，无模型则 ``nomodel``）；
    - **排除 compaction 消息**：压缩追加 compaction 消息 / summary 助手 → 边界不变
      （重复压缩命中回放）；新增普通消息 → 指纹变化（允许再次压缩）。

    键格式：``content-v2-<contentCount>-<sha1(contentSig)[:16]>-<provider>_<model|nomodel>``。
    空内容：``content-v2-0-empty``。旧格式（无 ``v2``）由账本迁移判定为 legacy。
    """
    content = []
    for item in messages if isinstance(messages, list) else []:
        info, parts = _message_info_parts(item)
        if _is_compaction_message(info, parts):
            continue
        message_id = info.get("id")
        try:
            parts_sig = json.dumps(parts, ensure_ascii=False, sort_keys=True, default=str)
        except (TypeError, ValueError):
            parts_sig = repr(parts)
        if isinstance(message_id, str) and message_id:
            # 内容签名 = message id + parts 内容；编辑 part 改变 parts_sig → 键变化。
            content.append(f"{message_id}:{parts_sig}")
        else:
            content.append(parts_sig)
    if not content:
        return [f"content-{COMPACT_KEY_VERSION}-0-empty"]
    digest = hashlib.sha1("\n".join(content).encode("utf-8")).hexdigest()[:16]
    return [
        f"content-{COMPACT_KEY_VERSION}-{len(content)}-{digest}-{_compact_model_segment(model_ref)}"
    ]


#: compact 内容边界键格式版本（f28 Q6；v2 = 内容哈希 + provider-model）。
COMPACT_KEY_VERSION = "v2"


def _sanitize_key_segment(value: Any, fallback: str) -> str:
    """键段安全化：去除 ':'（幂等键分隔符）与空白等，避免键歧义。"""
    text = str(value or "").strip()
    text = re.sub(r"[^A-Za-z0-9._-]+", "_", text).strip("_")
    return text or fallback


def _compact_model_segment(model_ref: Any) -> str:
    """compact 键的 provider-model 段：``<provider>_<model>``；缺失 = ``nomodel``。"""
    if isinstance(model_ref, dict):
        provider = model_ref.get("providerID") or model_ref.get("provider")
        model = (model_ref.get("modelID") or model_ref.get("model_id")
                 or model_ref.get("id") or model_ref.get("model"))
        if provider and model:
            return (
                f"{_sanitize_key_segment(provider, 'provider')}_"
                f"{_sanitize_key_segment(model, 'model')}"
            )
    return "nomodel"


async def _fetch_compact_boundary_targets(
    session_id: str, model_ref: Any = None, fetch: Any = None
) -> list:
    fetch = fetch or _kernel_cfg._request_json
    messages, truncated, last_cursor = await _fetch_all_messages(session_id, fetch)
    targets = compact_boundary_targets(messages, model_ref=model_ref)
    if truncated:
        # 超页上限不得静默取前 N 页：把「已截断 + 最后 cursor/末条 seq」纳入键，
        # 使后续新增消息（落在未取页）仍能改变键、避免误回放。
        tail = messages[-1] if messages else None
        tail_seq = tail.get("seq") if isinstance(tail, dict) else None
        marker = last_cursor if last_cursor is not None else tail_seq
        targets = [f"{t}-truncated-{marker}" for t in targets]
    return targets


def _probe_session_alive(session_id: str) -> bool:
    """GET /session/:id（404 → 不存在）；网络异常上抛由调用方按不存活处理。"""

    async def _run() -> Any:
        return await _kernel_cfg._request_json("GET", f"/session/{session_id}", not_found_ok=True)

    return _run_async(_run()) is not None


def _extract_meta_repo_root(payload: Any) -> str:
    """Extract workspace root from a kernel session/metadata payload (tolerant)."""
    if not isinstance(payload, dict):
        return ""
    for key in ("workspace_root", "repo_root", "workspaceRoot"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    for key in ("metadata", "info", "data"):
        value = payload.get(key)
        if isinstance(value, dict):
            found = _extract_meta_repo_root(value)
            if found:
                return found
    return ""


def _resolve_prompt_repo(location: Any, meta_payload: Any = None) -> str:
    """纯函数：解析当前会话工程仓（请求体 location 优先，其次核 metadata）。

    不触碰文件系统、不发请求、不写盘；无命中返回空串（调用方按无 repo 处理）。
    """
    if isinstance(location, dict):
        directory = location.get("directory")
        if isinstance(directory, str) and directory.strip():
            return directory.strip()
    return _extract_meta_repo_root(meta_payload)


def _replay_is_alive(capability: str, row: Optional[dict], probe: Any = None) -> bool:
    """回放前校验资源存活（仅会话型资源能力；无资源 id 的旧行放行）。"""
    if capability not in _cap_ledger.SESSION_RESOURCE_CAPABILITIES:
        return True
    resource_ids = _cap_ledger.row_resource_ids(row)
    if not resource_ids:
        return True
    check = probe or _probe_session_alive
    for resource_id in resource_ids:
        try:
            if not check(resource_id):
                return False
        except Exception as exc:  # noqa: BLE001 - 校验失败按不存活处理（fail-closed）
            logger.warning(
                "[WARN] 回放前存活校验失败（按不存活处理）resource=%s: %s",
                resource_id,
                exc,
            )
            return False
    return True


_CAPABILITY_KEY_LOCKS: dict = {}
_CAPABILITY_KEY_LOCKS_GUARD = threading.Lock()
_CAPABILITY_KEY_LOCKS_CAP = 4096


def _capability_key_lock(key: str) -> threading.Lock:
    """同 key 的 in-flight 互斥（单进程内；跨进程仍按顺序幂等兜底）。"""
    with _CAPABILITY_KEY_LOCKS_GUARD:
        lock = _CAPABILITY_KEY_LOCKS.get(key)
        if lock is None:
            if len(_CAPABILITY_KEY_LOCKS) >= _CAPABILITY_KEY_LOCKS_CAP:
                for old_key, old_lock in list(_CAPABILITY_KEY_LOCKS.items()):
                    if not old_lock.locked():
                        _CAPABILITY_KEY_LOCKS.pop(old_key, None)
                        if len(_CAPABILITY_KEY_LOCKS) < _CAPABILITY_KEY_LOCKS_CAP // 2:
                            break
            lock = threading.Lock()
            _CAPABILITY_KEY_LOCKS[key] = lock
        return lock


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


_ANCHOR_D2: Any = None
_ANCHOR_D2_TRIED = False


def _get_anchor_d2() -> Any:
    """Lazy D2 boundary import (WP-04 wire).  Failure -> None, never blocks the bridge."""
    global _ANCHOR_D2, _ANCHOR_D2_TRIED
    if not _ANCHOR_D2_TRIED:
        _ANCHOR_D2_TRIED = True
        try:
            from . import u0_anchor_d2 as module
        except Exception as exc:  # noqa: BLE001 - fail-closed at the injection side
            logger.warning(
                "[WARN] anchor D2 导入失败（注入将 fail-closed）: %s: %s",
                type(exc).__name__, exc,
            )
            module = None
        _ANCHOR_D2 = module
    return _ANCHOR_D2


def _note_d2_error(exc: BaseException) -> None:
    """Record an explicit D2 rejection (never swallowed silently)."""
    code = getattr(exc, "code", type(exc).__name__)
    logger.warning("[WARN] D2 claim 观测拒绝（显式失败 %s）: %s", code, exc)


# ---- f37 W1-C2/C3/C4（2026-11-19）：anchor 运行时组合根（add-only） ---------------
# 本块只在 `run_bridge` 启动期执行一次（不在 import 期创建任何目录/引擎），
# 全部读 env、全部失败降级：任一装配失败都不得阻断桥主链路或治理消费线程。

_ANCHOR_INDEX_LOCK = threading.Lock()
_ANCHOR_INDEX_STATE: dict[str, Any] = {
    "enabled": False,
    "degraded": False,
    "last_error": None,
}
_ANCHOR_INDEX_BACKEND: Any = None
_ANCHOR_INDEX_ADAPTER: Any = None
# disabled（env 关闭/未启用）| unconfigured（尚未组合）| unavailable（工厂缺失）| wired
_HSG_LEAF_PROVIDER_STATUS = "unconfigured"

_TRUTHY = ("1", "true", "on", "yes")
_FALSY = ("0", "false", "off", "no")


def _env_flag(name: str, *, default: bool = True) -> bool:
    """Small env flag reader: explicit falsy disables, explicit truthy enables."""
    raw = str(os.environ.get(name, "") or "").strip().lower()
    if not raw:
        return bool(default)
    if raw in _FALSY:
        return False
    if raw in _TRUTHY:
        return True
    return bool(default)


def anchor_index_status() -> dict[str, Any]:
    """`anchorD2.index` 观测块的唯一读面（healthz / 测试共用；永不抛）。"""
    with _ANCHOR_INDEX_LOCK:
        return dict(_ANCHOR_INDEX_STATE)


def _anchor_index_mark(*, enabled: Any = None, degraded: Any = None,
                       last_error: Any = None) -> None:
    with _ANCHOR_INDEX_LOCK:
        if enabled is not None:
            _ANCHOR_INDEX_STATE["enabled"] = bool(enabled)
        if degraded is not None:
            _ANCHOR_INDEX_STATE["degraded"] = bool(degraded)
        if last_error is not None:
            _ANCHOR_INDEX_STATE["last_error"] = (
                f"{getattr(last_error, 'code', type(last_error).__name__)}: "
                f"{str(last_error)[:200]}"
            )


def _d2_index_locked(method: Any) -> Any:
    """Serialize `_PersistentD2Index` methods (shared by bridge/consumer threads)."""

    @functools.wraps(method)
    def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
        with self._lock:
            return method(self, *args, **kwargs)

    return wrapper


class _PersistentD2Index:
    """适配 D2 引擎索引面 ↔ `u0_anchor_index` 持久后端（W1-C4 组合件）。

    `u0_anchor_d2.AnchorD2` 通过一个很小的 in-memory 索引契约驱动自身
    （`upsert(row)` / `delete(path)` / `by_path` / `rows` / `anchor_map` /
    `rename` / `len`），而 `u0_anchor_index` 是 AnchorRecord 语义的持久后端
    （`upsert(row, validate=)` / `delete(anchor_id)` / `get_anchor` / …）。
    二者契约不同，直接互换会破坏 D2 的 delete/rename 语义。

    本适配件保留 D2 的本地镜像（D2 行为逐字不变），并把每次变更 **best-effort**
    镜像进持久后端。索引拒绝（`AnchorIndexError` / `IDX-E-BUSY`）只置
    `degraded` + `last_error`，**绝不**向治理消费线程抛异常。
    """

    def __init__(self, backend: Any) -> None:
        self._lock = threading.RLock()
        self._backend = backend
        self._rows: dict[str, dict[str, Any]] = {}
        self._counters = {"q_event": 0, "q_write": 0, "q_effect": 0}
        # AnchorRecord 冻结字段（与 u0_anchor_index.ROW_FIELDS 同源；导入失败时
        # 用本地兜底，避免把索引模块的导入失败扩散成 D2 导入失败）。
        try:
            from . import u0_anchor_index as _idx_mod
            fields = tuple(getattr(_idx_mod, "ROW_FIELDS", ()) or ())
        except Exception:  # noqa: BLE001 —— 兜底字段保证适配件本身可用
            fields = ()
        self._fields = fields or (
            "anchor_id", "path", "scope", "claim_type", "status", "body_hash",
            "content_oid", "generation", "origin", "source_state",
        )
        # 持久后端重启后预载（ShardedIndex 有 rows()；MemoryIndex 无预存行）。
        hydrate = getattr(backend, "rows", None)
        if callable(hydrate):
            try:
                with self._lock:
                    for row in hydrate():
                        if isinstance(row, dict) and row.get("path"):
                            self._rows[str(row["path"])] = dict(row)
            except Exception as exc:  # noqa: BLE001 —— 预载失败只降级观测
                _anchor_index_mark(degraded=True, last_error=exc)

    # -- D2 index surface -------------------------------------------------
    @_d2_index_locked
    def upsert(self, row: dict[str, Any]) -> dict[str, Any]:
        if not isinstance(row, dict) or not row.get("path"):
            raise ValueError("D2 index row requires a non-empty 'path'")
        stored = dict(row)
        self._rows[str(stored["path"])] = stored
        record = {name: stored.get(name) for name in self._fields}
        try:
            self._backend.upsert(record, validate=True)
        except Exception as exc:  # noqa: BLE001 —— 索引拒绝不得阻断消费线程
            _anchor_index_mark(degraded=True, last_error=exc)
        else:
            self._counters["q_event"] += 1
            self._counters["q_write"] += 1
            self._counters["q_effect"] += 1
        return self._rows[str(stored["path"])]

    @_d2_index_locked
    def delete(self, path: str) -> dict[str, Any] | None:
        key = str(path)
        row = self._rows.pop(key, None)
        anchor_id = (row or {}).get("anchor_id")
        if not anchor_id:
            lookup = getattr(self._backend, "get_path", None)
            if callable(lookup):
                try:
                    existing = lookup(key)
                except Exception as exc:  # noqa: BLE001
                    existing = None
                    _anchor_index_mark(degraded=True, last_error=exc)
                anchor_id = (existing or {}).get("anchor_id")
        if anchor_id:
            try:
                self._backend.delete(str(anchor_id))
            except Exception as exc:  # noqa: BLE001
                _anchor_index_mark(degraded=True, last_error=exc)
            else:
                self._counters["q_event"] += 1
                self._counters["q_write"] += 1
        return dict(row) if row is not None else None

    @_d2_index_locked
    def by_path(self, path: str) -> dict[str, Any] | None:
        key = str(path)
        row = self._rows.get(key)
        if row is not None:
            return dict(row)
        lookup = getattr(self._backend, "get_path", None)
        if callable(lookup):
            try:
                existing = lookup(key)
            except Exception:  # noqa: BLE001 —— 读面缺失按未知处理
                return None
            if isinstance(existing, dict):
                self._rows[key] = dict(existing)
                return dict(existing)
        return None

    @_d2_index_locked
    def anchor_map(self) -> dict[str, str]:
        return {
            row["anchor_id"]: path
            for path, row in self._rows.items()
            if row.get("anchor_id")
        }

    @_d2_index_locked
    def rows(self) -> list[dict[str, Any]]:
        return [dict(row) for _, row in sorted(self._rows.items())]

    @_d2_index_locked
    def rename(self, old: str, new: str) -> dict[str, Any] | None:
        old_key, new_key = str(old), str(new)
        row = self._rows.pop(old_key, None)
        if row is None:
            return None
        row["path"] = new_key  # 只迁 path：id / generation / body_hash 不动
        self._rows[new_key] = row
        if row.get("anchor_id"):
            try:
                self._backend.upsert({name: row.get(name) for name in self._fields},
                                     validate=True)
            except Exception as exc:  # noqa: BLE001
                _anchor_index_mark(degraded=True, last_error=exc)
            else:
                self._counters["q_event"] += 1
                self._counters["q_write"] += 1
        return dict(row)

    @_d2_index_locked
    def watermark(self) -> dict[str, int]:
        """formatter 需要的三元水位；来源 = 本组合件自己的变更计数。"""
        return dict(self._counters)

    @_d2_index_locked
    def __len__(self) -> int:
        return len(self._rows)


def _open_persistent_index(data_dir: str) -> Any:
    """惰性打开持久索引（env 指定目录 → 强制分片持久后端）。

    `u0_anchor_index.open_index(n_hint, data_dir)` 在 `n_hint <= cache_limit`
    时返回 **内存** 后端。既然 `EUREKA_ANCHOR_INDEX_DIR` 表达的是“持久”，
    缺省 hint 取 cache_limit+1 以选中分片后端；需要内存后端可显式设
    `EUREKA_ANCHOR_INDEX_N_HINT`。
    """
    from . import u0_anchor_index as _idx_mod

    raw_hint = str(os.environ.get("EUREKA_ANCHOR_INDEX_N_HINT", "") or "").strip()
    cache_limit = int(getattr(_idx_mod, "CACHE_LIMIT_DEFAULT", 100_000))
    n_hint = int(raw_hint) if raw_hint else cache_limit + 1
    return _idx_mod.open_index(n_hint, data_dir)


def _install_anchor_index_runtime(backend: Any) -> Any:
    """把持久后端装进组合件（组合根与单测共用；返回适配件）。"""
    global _ANCHOR_INDEX_BACKEND, _ANCHOR_INDEX_ADAPTER
    adapter = _PersistentD2Index(backend) if backend is not None else None
    _ANCHOR_INDEX_BACKEND = backend
    _ANCHOR_INDEX_ADAPTER = adapter
    return adapter


def _compose_anchor_runtime(module: Any = None, index_opener: Any = None) -> dict[str, Any]:
    """W1 启动组合：pending 激活 + 可选持久 index 注入 D2（失败只降级）。

    - `EUREKA_ANCHOR_PENDING=0` → 保持 `pending=None`（旧行为）；
    - `EUREKA_ANCHOR_INDEX_DIR` 非空且 ≠0 → 打开持久索引并以适配件注入
      `configure_default_engine(index=…)`；打开失败 → 内存 index（旧行为）+ degraded；
    - `u0_anchor_d2` 缺 `configure_default_engine` / D2 已 disabled → 完全不动现状。
    """
    result = {"pending": False, "index": False, "configured": False, "skipped": ""}
    target = module if module is not None else _get_anchor_d2()
    if target is None:
        result["skipped"] = "import_unavailable"
        return result
    configure = getattr(target, "configure_default_engine", None)
    if not callable(configure):
        result["skipped"] = "engine_api_missing"
        return result
    try:
        status = getattr(target, "wire_status", None)
        if callable(status) and bool(status().get("disabled")):
            result["skipped"] = "d2_disabled"
            return result
    except Exception:  # noqa: BLE001 —— 观测失败不改变装配判定
        pass

    pending_dir: Any = None
    if _env_flag("EUREKA_ANCHOR_PENDING", default=True):
        default_dir = getattr(target, "default_pending_dir", None)
        try:
            pending_dir = default_dir() if callable(default_dir) else None
        except Exception as exc:  # noqa: BLE001 —— 目录解析失败仅关闭 pending
            pending_dir = None
            logger.warning("[WARN] anchor pending 目录解析失败（保持 pending=None）: %s: %s",
                           type(exc).__name__, exc)
        result["pending"] = pending_dir is not None

    adapter = None
    raw_dir = str(os.environ.get("EUREKA_ANCHOR_INDEX_DIR", "") or "").strip()
    if raw_dir and raw_dir.lower() not in _FALSY:
        _anchor_index_mark(enabled=True, degraded=False, last_error=None)
        opener = index_opener or _open_persistent_index
        try:
            adapter = _install_anchor_index_runtime(opener(raw_dir))
            result["index"] = adapter is not None
        except Exception as exc:  # noqa: BLE001 —— 索引不可用不阻断桥/D2 内存路径
            _install_anchor_index_runtime(None)
            _anchor_index_mark(degraded=True, last_error=exc)
            logger.warning("[WARN] 持久 anchor index 打开失败（降级为内存 index）: %s: %s",
                           type(exc).__name__, exc)
    else:
        _install_anchor_index_runtime(None)
        _anchor_index_mark(enabled=False, degraded=False, last_error=None)

    try:
        configure(pending_dir=pending_dir, index=adapter)
        result["configured"] = True
    except TypeError:
        # 旧版 engine API 可能还没有 `index=` 形参：退一步只激活 pending，
        # 持久索引保持未注入（degraded），不把 pending 一并牺牲掉。
        try:
            configure(pending_dir=pending_dir)
            result["configured"] = True
            if adapter is not None:
                _anchor_index_mark(
                    degraded=True,
                    last_error=TypeError("engine index= kwarg unsupported"),
                )
        except Exception as exc:  # noqa: BLE001
            logger.warning("[WARN] anchor D2 engine 重组失败（保持旧 engine）: %s: %s",
                           type(exc).__name__, exc)
    except Exception as exc:  # noqa: BLE001 —— 组装失败保持旧 engine（import 时的默认）
        logger.warning("[WARN] anchor D2 engine 重组失败（保持旧 engine）: %s: %s",
                       type(exc).__name__, exc)
    return result


def _compose_hsg_signal(enabled: bool, publisher: Any,
                        signal_module: Any = None) -> str:
    """HSG 接线：既有 enabled/publisher 同次调用 + 可选真实 D2 leaf provider。

    返回 leaf provider 状态：``disabled`` / ``empty`` / ``unavailable`` / ``wired``。
    工厂（L4 `make_d2_leaf_provider`）不存在 → 保持空叶并记 ``unavailable``
    （fail-closed，不伪造“无锚点”）。配置异常向上抛，由启动方降级记录。
    """
    global _HSG_LEAF_PROVIDER_STATUS
    target = signal_module if signal_module is not None else _hsg_signal
    kwargs: dict[str, Any] = {"enabled": bool(enabled), "publisher": publisher}
    status = "disabled" if not enabled else "empty"
    if enabled and _env_flag("EUREKA_HSG_LEAF_PROVIDER", default=True):
        factory = getattr(target, "make_d2_leaf_provider", None)
        if callable(factory):
            try:
                provider = factory()
            except Exception as exc:  # noqa: BLE001 —— 工厂失败保持空叶
                provider = None
                logger.warning("[WARN] HSG leaf provider 构造失败（保持空叶）: %s: %s",
                               type(exc).__name__, exc)
            if provider is not None:
                kwargs["leaf_provider"] = provider
                status = "wired"
            else:
                status = "unavailable"
        else:
            status = "unavailable"
            logger.warning(
                "[WARN] HSG leaf provider 工厂缺失（保持空叶，fail-closed）: "
                "u0_hsg_signal.make_d2_leaf_provider"
            )
    configure = getattr(target, "configure", None)
    if not callable(configure):
        raise AttributeError("HSG signal module has no configure()")
    configure(**kwargs)
    _HSG_LEAF_PROVIDER_STATUS = status
    return status


def _injection_anchor_ids(backend: Any) -> list[str]:
    """段投影的 anchor_id 来源：D2 候选行优先（会话无关的全局索引面）。"""
    module = _get_anchor_d2()
    getter = getattr(module, "candidate_rows", None) if module is not None else None
    if callable(getter):
        try:
            rows = getter()
        except Exception as exc:  # noqa: BLE001 —— 读面异常上抛给端点显式失败
            raise RuntimeError(f"candidate_rows unavailable: {exc}") from exc
        return [str(row["anchor_id"]) for row in rows if row.get("anchor_id")]
    rows_fn = getattr(backend, "rows", None)
    if callable(rows_fn):
        return [str(row["anchor_id"]) for row in rows_fn() if row.get("anchor_id")]
    return []


def hsg_injection_segment_payload(query: dict[str, Any]) -> tuple[int, dict[str, Any]]:
    """`GET /api/hsg/injection/segment` 的纯投影（无端口，便于机测）。

    三态显式：
    - 200 `{"data": {session_id, segment}}`：index 可用且 segment 由真实 schema 校验；
    - 503 `{"error": {code: "hsg_injection_unavailable"}}`：index 未启用/不可用，
      **不返回空 items 冒充“无锚点”**；
    - 400：`max_items` 非整数 / 越界（由 ValueError 经 `_send_error` 映射）。
    """
    params = query or {}
    raw_max = str(params.get("max_items") or "").strip()
    try:
        from . import u0_injection_formatter as _fmt
        default_max = int(getattr(_fmt, "SEGMENT_MAX_ITEMS", 500))
    except Exception:  # noqa: BLE001 —— 导入失败时用契约常量兜底
        _fmt = None
        default_max = 500
    if raw_max:
        try:
            max_items = int(raw_max)
        except ValueError:
            raise ValueError(f"max_items 须为整数: {raw_max!r}") from None
    else:
        max_items = default_max
    if not 1 <= max_items <= default_max:
        raise ValueError(f"max_items 须在 1..{default_max} 内: {max_items}")

    backend = _ANCHOR_INDEX_BACKEND
    if backend is None or _fmt is None:
        return 503, {
            "error": {
                "code": "hsg_injection_unavailable",
                "capability": "hsg.injection.segment",
                "message": (
                    "持久 anchor index 未启用或不可用；拒绝以空 segment 冒充无锚点"
                ),
            }
        }
    # f37 W1-C11（2026-11-19）：修 P2-3 —— index 处于 degraded（BUSY / 写失败）时
    # 行可能已从本地镜像丢失；此时 200 空 `complete` 会被下游 `is_confirmed_empty`
    # 误读为「确认无锚点」。显式 503，保留未启用 503 / build 失败 503 / 400 语义。
    if bool(anchor_index_status().get("degraded")):
        return 503, {
            "error": {
                "code": "hsg_injection_degraded",
                "capability": "hsg.injection.segment",
                "message": (
                    "持久 anchor index 处于 degraded；拒绝以空 complete 段冒充无锚点"
                ),
            }
        }
    session_id = str(params.get("session_id") or "")
    adapter = _ANCHOR_INDEX_ADAPTER
    try:
        anchor_ids = _injection_anchor_ids(backend)
        watermark = (
            adapter.watermark() if adapter is not None and hasattr(adapter, "watermark")
            else {"q_event": 0, "q_write": 0, "q_effect": 0}
        )
        segment = _fmt.build_segment(
            backend, anchor_ids, watermark=watermark, max_items=max_items,
        )
    except Exception as exc:  # noqa: BLE001 —— 显式失败，不伪空段
        return 503, {
            "error": {
                "code": "hsg_injection_error",
                "capability": "hsg.injection.segment",
                "detail": f"{type(exc).__name__}: {str(exc)[:200]}",
            }
        }
    return 200, {"data": {"session_id": session_id, "segment": segment}}


# ---- f37 W1-C11（2026-11-19）：生产只读面 snapshot / pending ----------------------
# 全部为“观测面”：任何数据源缺失/异常都必须显式（503 或 state="unavailable"），
# 绝不以空 items / 空 rows 冒充「确认无锚点」，也绝不让 /healthz 变 5xx。

_HSG_SNAPSHOT_SCHEMA = "hsg-snapshot/v1"
_HSG_RELATIONS_SCHEMA = "anchor-relation/v2"
_HSG_PENDING_MAX_ROWS = 200


def _hsg_public_schema_fallback_paths() -> dict[str, str]:
    """D2 缺 `public_schema_paths()` 时的固定 public 路径（state=unavailable）。"""
    module_dir = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(os.path.dirname(module_dir))
    base = os.path.join(root, "public", "schema", "anchor")
    return {
        "change_record": os.path.join(base, "change_record.schema.json"),
        "header_v1": os.path.join(base, "anchor_header.schema.json"),
        "header_v2": os.path.join(base, "anchor_header_v2.schema.json"),
        "relations": os.path.join(base, "anchor_relations.schema.json"),
    }


def _hsg_schema_coverage(module: Any) -> dict[str, Any]:
    """`coverage.schema`：public_schema_paths()（缺符号 → 固定路径 + unavailable）。"""
    getter = getattr(module, "public_schema_paths", None) if module is not None else None
    if callable(getter):
        try:
            paths = getter()
        except Exception as exc:  # noqa: BLE001 —— 观测面异常显式降级
            block = _hsg_public_schema_fallback_paths()
            block["state"] = "unavailable"
            block["last_error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
            return block
        if isinstance(paths, dict):
            block = {
                str(key): paths.get(key)
                for key in ("change_record", "header_v1", "header_v2", "relations")
                if key in paths
            }
            block["state"] = "available"
            return block
    block = _hsg_public_schema_fallback_paths()
    block["state"] = "unavailable"
    return block


def _hsg_pending_coverage(module: Any) -> dict[str, Any]:
    """`coverage.pending`：pending_status()（缺符号 → state="unavailable"）。"""
    getter = getattr(module, "pending_status", None) if module is not None else None
    if not callable(getter):
        return {"state": "unavailable"}
    try:
        status = getter()
    except Exception as exc:  # noqa: BLE001
        return {
            "state": "unavailable",
            "last_error": f"{type(exc).__name__}: {str(exc)[:200]}",
        }
    if not isinstance(status, dict):
        return {"state": "unavailable"}
    block = dict(status)
    block.setdefault("state", "available")
    return block


def _hsg_relation_block(module: Any) -> dict[str, Any]:
    """`relations`：D2 relation_rows()；缺符号 unavailable / 空 none / 有 captured。"""
    getter = getattr(module, "relation_rows", None) if module is not None else None
    if not callable(getter):
        return {"schema": _HSG_RELATIONS_SCHEMA, "items": [], "state": "unavailable"}
    try:
        raw = getter()
    except Exception as exc:  # noqa: BLE001
        return {
            "schema": _HSG_RELATIONS_SCHEMA,
            "items": [],
            "state": "unavailable",
            "last_error": f"{type(exc).__name__}: {str(exc)[:200]}",
        }
    items = (
        [dict(row) for row in raw if isinstance(row, dict)]
        if isinstance(raw, (list, tuple)) else []
    )
    return {
        "schema": _HSG_RELATIONS_SCHEMA,
        "items": items,
        "state": "captured" if items else "none",
    }


def _hsg_snapshot_confirmed_empty(
    module: Any, rows: list[dict[str, Any]], blind: int,
) -> Optional[bool]:
    """D2 `is_confirmed_empty()` 探测（instance 方法优先，兼容模块级签名）。"""
    if module is None:
        return None
    try:
        engine_getter = getattr(module, "default_engine", None)
        engine = engine_getter() if callable(engine_getter) else None
        checker = getattr(engine, "is_confirmed_empty", None)
        if callable(checker):
            return bool(checker())
    except Exception:  # noqa: BLE001 —— 探测失败按“未确认”处理
        pass
    checker = getattr(module, "is_confirmed_empty", None)
    if not callable(checker):
        return None
    try:
        return bool(checker())
    except TypeError:
        try:
            return bool(checker({"rows": rows, "blind_count": blind}))
        except Exception:  # noqa: BLE001
            return None
    except Exception:  # noqa: BLE001
        return None


def _hsg_snapshot_d2_view(module: Any) -> dict[str, Any]:
    """D2 侧只读观测（候选行 / blind / confirmed_empty；异常显式记录）。"""
    view: dict[str, Any] = {
        "available": module is not None,
        "rows": [],
        "rows_available": False,
        "blind": 0,
        "wired": None,
        "disabled": None,
        "confirmed_empty": None,
        "last_error": None,
    }
    if module is None:
        return view
    status: Any = {}
    wire_getter = getattr(module, "wire_status", None)
    if callable(wire_getter):
        try:
            status = wire_getter()
        except Exception as exc:  # noqa: BLE001
            view["last_error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
            status = {}
    if isinstance(status, dict):
        try:
            view["blind"] = int(status.get("blind") or 0)
        except (TypeError, ValueError):
            view["blind"] = 0
        view["wired"] = status.get("wired")
        view["disabled"] = status.get("disabled")
    rows_getter = getattr(module, "candidate_rows", None)
    if callable(rows_getter):
        try:
            raw = rows_getter()
        except Exception as exc:  # noqa: BLE001
            view["last_error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        else:
            if isinstance(raw, (list, tuple)):
                view["rows"] = [dict(row) for row in raw if isinstance(row, dict)]
                view["rows_available"] = True
    view["confirmed_empty"] = _hsg_snapshot_confirmed_empty(
        module, view["rows"], view["blind"],
    )
    return view


def _hsg_snapshot_counts(rows: list[dict[str, Any]]) -> tuple[dict[str, int], dict[str, int]]:
    by_status: dict[str, int] = {}
    by_source_state: dict[str, int] = {}
    for row in rows:
        status = str(row.get("status") or "")
        if status:
            by_status[status] = by_status.get(status, 0) + 1
        source_state = str(row.get("source_state") or "")
        if source_state:
            by_source_state[source_state] = by_source_state.get(source_state, 0) + 1
    return by_status, by_source_state


def hsg_snapshot_payload(query: dict[str, Any] | None) -> tuple[int, dict[str, Any]]:
    """`GET /api/hsg/snapshot` 的纯投影（无端口，便于机测；GROUP_CONTRACT §13）。

    数据源优先级：持久 index（`_ANCHOR_INDEX_BACKEND.rows()`）→ D2
    `candidate_rows()`。两者皆不可用 → 503 `hsg_snapshot_unavailable`。

    空结果三值显式：
    - index `degraded` 或 `blind>0` → 503 `hsg_snapshot_degraded`；
    - 仅当来源可用且 D2 `is_confirmed_empty()` 为真 → 200 + `confirmed_empty=true`；
    - 其余「零行但无法确认」→ 503 `hsg_snapshot_degraded`（禁止空段冒充无锚点）。
    """
    params = query or {}
    session_id = str(params.get("session_id") or "")
    index_status = anchor_index_status()
    index_degraded = bool(index_status.get("degraded"))
    backend = _ANCHOR_INDEX_BACKEND

    index_rows: Optional[list[dict[str, Any]]] = None
    index_error: Optional[str] = None
    if backend is not None:
        rows_fn = getattr(backend, "rows", None)
        if callable(rows_fn):
            try:
                raw_rows = rows_fn()
            except Exception as exc:  # noqa: BLE001 —— 读面异常 → 回退 D2 并记录
                index_error = f"{type(exc).__name__}: {str(exc)[:200]}"
            else:
                if isinstance(raw_rows, (list, tuple)):
                    index_rows = [dict(row) for row in raw_rows if isinstance(row, dict)]

    module = _get_anchor_d2()
    d2_view = _hsg_snapshot_d2_view(module)

    if index_rows is not None:
        source = "index"
        anchors = index_rows
    elif d2_view["rows_available"]:
        source = "d2"
        anchors = d2_view["rows"]
    else:
        source = "unavailable"
        anchors = []

    coverage = {
        "index": {
            "enabled": bool(index_status.get("enabled")),
            "degraded": index_degraded,
            "backend": "persistent" if backend is not None else "none",
            "rows": len(index_rows) if index_rows is not None else None,
            "last_error": index_error or index_status.get("last_error"),
        },
        "d2": {
            "available": d2_view["available"],
            "rows": len(d2_view["rows"]),
            "rows_available": d2_view["rows_available"],
            "wired": d2_view["wired"],
            "disabled": d2_view["disabled"],
            "blind": d2_view["blind"],
            "confirmed_empty": d2_view["confirmed_empty"],
            "last_error": d2_view["last_error"],
        },
        "pending": _hsg_pending_coverage(module),
        "leaf": {"state": _HSG_LEAF_PROVIDER_STATUS},
        "schema": _hsg_schema_coverage(module),
    }

    if source == "unavailable":
        return 503, {
            "error": {
                "code": "hsg_snapshot_unavailable",
                "capability": "hsg.snapshot",
                "message": (
                    "持久 anchor index 与 D2 候选行均不可用；拒绝以空 anchors 冒充无锚点"
                ),
                "source": source,
                "coverage": coverage,
            }
        }

    if not anchors:
        if index_degraded or int(d2_view["blind"] or 0) > 0:
            return 503, {
                "error": {
                    "code": "hsg_snapshot_degraded",
                    "capability": "hsg.snapshot",
                    "message": (
                        "index degraded 或存在 blind 盲区；拒绝以空 anchors 冒充无锚点"
                    ),
                    "source": source,
                    "coverage": coverage,
                }
            }
        if d2_view["confirmed_empty"] is not True:
            return 503, {
                "error": {
                    "code": "hsg_snapshot_degraded",
                    "capability": "hsg.snapshot",
                    "message": (
                        "零行且 D2 未确认空（not_ready/timeout/不可读）；拒绝冒充无锚点"
                    ),
                    "source": source,
                    "coverage": coverage,
                }
            }

    by_status, by_source_state = _hsg_snapshot_counts(anchors)
    payload = {
        "schema": _HSG_SNAPSHOT_SCHEMA,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "session_id": session_id,
        "source": source,
        "anchors": anchors,
        "relations": _hsg_relation_block(module),
        "status": {
            "total": len(anchors),
            "by_status": by_status,
            "by_source_state": by_source_state,
            "blind": int(d2_view["blind"] or 0),
            "index_degraded": index_degraded,
        },
        "coverage": coverage,
        "confirmed_empty": (not anchors) and d2_view["confirmed_empty"] is True,
    }
    return 200, payload


def hsg_pending_payload(query: dict[str, Any] | None = None) -> tuple[int, dict[str, Any]]:
    """`GET /api/hsg/pending` 的纯投影（观测面：未配置 store 仍 200 available=false）。

    `pending_status` 缺符号 → `status.state="unavailable"`（不 ImportError、不伪造空）。
    rows 优先取 `pending_blocking_rows()`（运维直接关心的阻塞集），回退 `pending_rows()`；
    上限 200。
    """
    params = query or {}
    module = _get_anchor_d2()

    status_block: dict[str, Any] = {"state": "unavailable"}
    status_getter = getattr(module, "pending_status", None) if module is not None else None
    if callable(status_getter):
        try:
            raw_status = status_getter()
        except Exception as exc:  # noqa: BLE001
            status_block = {
                "state": "unavailable",
                "last_error": f"{type(exc).__name__}: {str(exc)[:200]}",
            }
        else:
            if isinstance(raw_status, dict):
                status_block = dict(raw_status)
                status_block.setdefault("state", "available")

    disabled: Optional[bool] = None
    disabled_getter = getattr(module, "pending_disabled", None) if module is not None else None
    if callable(disabled_getter):
        try:
            disabled = bool(disabled_getter())
        except Exception:  # noqa: BLE001 —— 观测面异常不阻断
            disabled = None

    store_dir = ""
    store_getter = getattr(module, "pending_store_dir", None) if module is not None else None
    has_store_getter = callable(store_getter)
    if has_store_getter:
        try:
            store_dir = str(store_getter() or "")
        except Exception:  # noqa: BLE001
            store_dir = ""
    if not has_store_getter:
        # 仅当模块尚未提供 `pending_store_dir()`（L5 未落盘）时回退默认目录；
        # L5 已提供且返回 "" = 明确未配置，不伪装成有默认 store。
        default_getter = getattr(module, "default_pending_dir", None) if module is not None else None
        if callable(default_getter) and not disabled:
            try:
                store_dir = str(default_getter() or "")
            except Exception:  # noqa: BLE001
                store_dir = ""
    if not store_dir and isinstance(status_block, dict):
        store_dir = str(status_block.get("store_dir") or "")

    rows: list[dict[str, Any]] = []
    rows_getter = getattr(module, "pending_blocking_rows", None) if module is not None else None
    if not callable(rows_getter):
        rows_getter = getattr(module, "pending_rows", None) if module is not None else None
    if callable(rows_getter):
        try:
            raw_rows = rows_getter()
        except Exception as exc:  # noqa: BLE001
            status_block = dict(status_block)
            status_block["rows_error"] = f"{type(exc).__name__}: {str(exc)[:200]}"
        else:
            if isinstance(raw_rows, (list, tuple)):
                rows = [dict(row) for row in raw_rows if isinstance(row, dict)]

    available = status_block.get("available") if isinstance(status_block, dict) else None
    data = {
        "status": status_block,
        "rows": rows[:_HSG_PENDING_MAX_ROWS],
        "disabled": disabled,
        "store_dir": store_dir,
        "available": available,
    }
    _ = params  # 预留查询参数（当前无过滤；签名与 snapshot 对齐）
    return 200, {"data": data}


def _d2_engine_uses_adapter(module: Any, adapter: Any) -> bool:
    """True when D2's current engine index *is* our persistent adapter.

    In that case `_record()` already mirrored the row into the backend; an
    explicit post-observation upsert would double-append version leaves.
    """
    if adapter is None:
        return False
    getter = getattr(module, "default_engine", None)
    if not callable(getter):
        return False
    try:
        return getattr(getter(), "index", None) is adapter
    except Exception:  # noqa: BLE001 —— 探测失败按“未接适配件”处理（显式镜像一次）
        return False


def _mirror_anchor_row(module: Any, observed: Any) -> None:
    """W1-C4：observe 返回带 anchor_id 后把候选行镜像进持久 index（best-effort）。"""
    adapter = _ANCHOR_INDEX_ADAPTER
    if adapter is None or not isinstance(observed, dict):
        return
    anchor_id = observed.get("anchor_id")
    if not anchor_id or _d2_engine_uses_adapter(module, adapter):
        return
    getter = getattr(module, "candidate_rows", None)
    if not callable(getter):
        return
    try:
        rows = getter()
    except Exception as exc:  # noqa: BLE001 —— 镜像失败只降级观测
        _anchor_index_mark(degraded=True, last_error=exc)
        return
    for row in rows:
        if row.get("anchor_id") == anchor_id:
            adapter.upsert(dict(row))
            return


def _consume_governance_event(event: dict) -> None:
    """One governance-consumer tick: ledger + HSG + D2, isolated from each other.

    WP-04 wire: every branch has its own ``try/except`` so a failure in one
    observer never starves the others or kills the consumer thread.
    """
    try:
        feed_kernel_event(event)
    except Exception as exc:  # noqa: BLE001 —— 消费线程不得死亡（feed_kernel_event 内部已降级，此为兜底）
        logger.warning("[WARN] 治理消费线程异常（已吞，继续消费）: %s: %s", type(exc).__name__, exc)
    try:
        _hsg_signal.observe_kernel_event(event)
    except Exception as exc:  # noqa: BLE001 —— HSG 观测失败不阻断治理消费
        logger.debug("[DBG] HSG 边界观测跳过: %s: %s", type(exc).__name__, exc)
    d2 = _get_anchor_d2()
    if d2 is None:
        return
    try:
        observed = d2.observe_kernel_event(event)
    except Exception as exc:  # noqa: BLE001 —— D2 显式拒绝只留痕，不阻断治理消费
        _note_d2_error(exc)
    else:
        # f37 W1-C4（add-only）：成功观察到带 anchor_id 的结果 → 镜像持久 index。
        # 适配件已作为 D2 engine index 时 `_record()` 已写入，跳过以免重复版本叶。
        _mirror_anchor_row(d2, observed)


def _governance_consumer_loop(q: queue.Queue) -> None:
    while True:
        event = q.get()
        _consume_governance_event(event)


def _dispatch_governance_event(event: dict) -> bool:
    """SSE 读循环内以 put_nowait 投递治理事件（不阻塞透传；溢出丢最新+计数）。

    Returns:
        True = 成功入队；False = 队列已满（该帧被丢弃）。
    W2（2026-10-29）：terminalSeen 只能在**成功入队**后置位——队列满时终态帧没进治理
    消费，必须保持未 terminal，交 D2 轮询兜底。
    """
    global _governance_event_dropped
    try:
        _ensure_governance_consumer().put_nowait(event)
        return True
    except queue.Full:
        _governance_event_dropped += 1
        if _governance_event_dropped % 100 == 1:  # 首次与每百次 WARNING（防刷屏）
            logger.warning(
                "[WARN] 治理事件队列溢出（容量 %d），累计丢弃 %d 帧（账本/对账为第二证据源）",
                GOVERNANCE_EVENT_QUEUE_SIZE, _governance_event_dropped,
            )
        return False


# ---- f37 W7 D1：SSE 帧活性跟踪（纯内存 O(1)；无锁——每流独立 dict，单 loop 线程内） ----


async def _cancel_pending_task(task: Any) -> None:
    """取消并**有界 await** 收束挂起的 `anext` task（W4，2026-10-29）。

    修复前 client-closed / kernel_frame_stall 两处只 `task.cancel()` 就 break：
    CancelledError/底层生成器收尾未被执行，可能留下 pending task 与句柄。
    本函数：cancel → `asyncio.wait(..., timeout=1.0)` 等 done → 取回异常（吞掉
    CancelledError），保证无「Task was destroyed but it is pending」。
    """
    if task is None:
        return
    try:
        task.cancel()
    except Exception:  # noqa: BLE001 —— 已结束/不可取消：无需收束
        return
    try:
        await asyncio.wait({task}, timeout=1.0)
    except Exception:  # noqa: BLE001 —— 收束失败不改变终止语义
        return
    if task.done():
        try:
            task.exception()
        except (asyncio.CancelledError, Exception):  # noqa: BLE001
            pass


def _sse_track_turn(active: dict, event: Any, now: float) -> Optional[str]:
    """按会话维护活跃回合；返回本帧携带的终态会话 ID（无终态则 None）。

    进入：`session.status` 且 `data.status == "busy"`；
    进入：`session.status` 且 `data.status == "busy"`；
    退出（**唯一真正终态**）：`session.status == "idle"`；
    其余帧（含 `session.next.step.ended` 与 `message.updated(time.completed)`）：若该
         会话处于 active，刷新 `last_frame`（活跃期帧间隔是看门底噪）。

    X1（2026-10-29 主线程走查）：`session.next.step.ended` **不是回合终态**——eureka
    回合内 thinking step 会先发 step.ended，之后仍有最终 step（见
    `u0_governance_consumer.py` 约 2738 行注释）。

    B1（2026-10-29 独立复核阻断）：`message.updated(time.completed)` **也不是回合终态**——
    `processor.ts:688` 每个 `process()`（每个 step）cleanup 都写 completed；
    `prompt.ts:1199-1216` 每步新建 assistant 消息；现场 SSE
    `sse_ses_e78e14debffe76lRnTT8Cb9EtM.log:561→563→567→569` 显示
    `step.ended → message.updated(completed) → session.status busy → idle`：
    completed 之后仍有 busy，说明它只是**该 step 完成**。故 completed 只刷 last_frame；
    回合终态与 D2 terminalSeen 一律只认 `session.status=idle`。

    只认核事件形状（v2 envelope 已由适配器归一为 `{type, data}`）；非法/无关帧静默忽略。
    """
    if not isinstance(event, dict) or not isinstance(active, dict):
        return None
    event_type = event.get("type")
    data = event.get("data") if isinstance(event.get("data"), dict) else {}
    session_id = data.get("sessionID")
    if not isinstance(session_id, str) or not session_id:
        return None

    if event_type == "session.status":
        status = data.get("status")
        if status == "busy":
            if session_id not in active:
                active[session_id] = {"last_frame": now}
        elif status == "idle":
            # 终态与 active 存在性解耦：快回合可能「先终态后 busy」（或 busy 帧丢失），
            # D2 兜底必须照常收到 terminal 信号（否则重复 kick）。
            active.pop(session_id, None)
            return session_id

    entry = active.get(session_id)
    if entry is not None:
        entry["last_frame"] = now
    return None


def _sse_detect_frame_stall(
    active: dict, now: float, stall_s: float
) -> Optional[tuple]:
    """返回 (静默最久的 sessionID, 静默秒数)；无 active / 未超阈 / 开关关闭 → None。"""
    if not active or not isinstance(stall_s, (int, float)) or stall_s <= 0:
        return None
    worst: Optional[tuple] = None
    for session_id, entry in active.items():
        try:
            last = float(entry.get("last_frame") or now)
        except (TypeError, ValueError):  # 形状异常不参与判定
            continue
        silent = now - last
        if silent > stall_s and (worst is None or silent > worst[1]):
            worst = (session_id, silent)
    return worst


def _sse_stream_alive(handle: Any, now: float, stall_s: float) -> bool:
    """核 SSE 流本身近期是否有任意行（含 `: hb` 注释 / event / id 行）。

    F701-a：用于区分「流活着但回合暂无领域帧」（长 task/子会话等待，不应判停流重连）
    与「流真死」（连注释心跳都没有 → 才允许 kernel_frame_stall 重连）。
    handle 无该属性（测试替身/旧宿主）→ False（保持既有停流判定，不改变测试语义）。
    """
    last = getattr(handle, "last_stream_activity_monotonic", None)
    try:
        return isinstance(last, (int, float)) and (now - float(last)) <= float(stall_s)
    except (TypeError, ValueError):
        return False


# ---- f37 B7（LDR）桥侧：worker 宿主 / outbox 轻提交器 / healthz 与快照投影 -----------
# 写面（f37 topology §三）：本文件 = 桥单写；b7_protocol / b7_worker 属 W3A（只读）；
# u0_log_rotation 属 W5（只读接线）。桥热路径只做 O(1) kick（见
# u0_governance_consumer.b7_kick）；本块的多线程装置（worker watchdog / outbox 提交器 /
# 日志 writer）全部在请求路径之外，请求线程零磁盘 IO。
#
# 引擎开关：EUREKA_B7_ENGINE ∈ ldr|legacy（缺省 ldr；legacy 回旧桥内 reconcile_all）。
# worker 宿主开关（避免与 W5 guard 双拉）：EUREKA_B7_WORKER_HOST ∈ bridge|guard|off，
# 缺省 bridge；EUREKA_B7_GUARD=1 或 host=guard 时桥不 spawn（W5 guard 负责）；off 不 spawn。

B7_ENGINE_ENV = "EUREKA_B7_ENGINE"
B7_WORKER_HOST_ENV = "EUREKA_B7_WORKER_HOST"
B7_GUARD_ENV = "EUREKA_B7_GUARD"

B7_RESULT_FILENAME = "result.json"
B7_STATUS_MAX_BYTES = 64 * 1024
B7_RESULT_MAX_BYTES = 8 * 1024 * 1024

B7_OUTBOX_POLL_S = 0.2
B7_OUTBOX_MAX_COMMIT_PER_PASS = 50
B7_OUTBOX_RECENT_CAP = 5000

B7_WATCHDOG_INTERVAL_S = 1.0
B7_RESTART_BASE_S = 1.0
B7_RESTART_MAX_S = 300.0
B7_RESTART_BUDGET = 12
B7_RESTART_WINDOW_S = 3600.0
B7_WORKER_STABLE_S = 60.0

_B7_NO_WINDOW = 0x08000000 if os.name == "nt" else 0
_B7_BELOW_NORMAL = 0x00004000 if os.name == "nt" else 0

_B7_FAILED_BLOCK = {
    "state": "failed",
    "lagMs": 0,
    "queueDepth": 0,
    "coalesced": 0,
    "annotationsEmitted": 0,
    "persistentInconsistencies": 0,
    "supportedCount": 0,
    "watermark": {"last_seq": 0, "committed_bytes": 0},
    "integrity": "failed",
    "pid": 0,
    "startedAt": "",
}

_B7_BLOCK_FIELDS = (
    "state",
    "lagMs",
    "queueDepth",
    "coalesced",
    "annotationsEmitted",
    "persistentInconsistencies",
    "supportedCount",
    "watermark",
    "integrity",
    "pid",
    "startedAt",
)

_B7_STATES = ("idle", "running", "degraded", "failed")
_B7_INTEGRITY = ("ok", "off", "failed")


def _b7_module_dir() -> str:
    return os.path.dirname(os.path.abspath(__file__))


def b7_engine_mode(env: Optional[dict] = None) -> str:
    source = os.environ if env is None else env
    raw = str(source.get(B7_ENGINE_ENV, "ldr") or "ldr").strip().lower()
    return "legacy" if raw == "legacy" else "ldr"


def b7_dir_path() -> str:
    configured = str(os.environ.get("EUREKA_B7_DIR") or "").strip()
    if configured:
        return os.path.abspath(configured)
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return os.path.join(os.path.abspath(os.path.expanduser(user_data)), "b7")
    return os.path.join(_b7_module_dir(), "data", "b7")


def b7_log_dir() -> str:
    configured = str(os.environ.get("EUREKA_B7_LOG_DIR") or "").strip()
    if configured:
        return os.path.abspath(configured)
    return os.path.join(b7_dir_path(), "logs")


def _b7_logger() -> logging.Logger:
    try:
        return _log_rotation.get_b7_logger(b7_log_dir())
    except Exception:  # noqa: BLE001 —— 日志面故障不影响桥
        return logger


def _read_capped_json(path: str, max_bytes: int) -> Optional[dict]:
    """读有界 JSON 对象；缺失/超限/坏 JSON/非对象 → None（绝不当半份解析）。"""
    try:
        if not os.path.isfile(path):
            return None
        with open(path, "rb") as handle:
            data = handle.read(max_bytes + 1)
        if not data or len(data) > max_bytes:
            return None
        doc = json.loads(data.decode("utf-8"))
        return doc if isinstance(doc, dict) else None
    except (OSError, ValueError):
        return None


def b7_failed_block() -> dict:
    """固定 failed 块（新对象；调用方可安全追加 add-only 字段）。"""
    block = dict(_B7_FAILED_BLOCK)
    block["watermark"] = dict(_B7_FAILED_BLOCK["watermark"])
    return block


def _b7_require_int(doc: dict, key: str, *, minimum: int = 0, maximum: Optional[int] = None) -> int:
    value = doc.get(key)
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError("status.%s 必须是 int" % key)
    if value < minimum or (maximum is not None and value > maximum):
        raise ValueError("status.%s=%r 越界" % (key, value))
    return value


def _normalize_started_at(started_at: str) -> str:
    """status.startedAt 严格 ISO-8601 规范化（W5 D1）。

    - 空串 = 未知（合法，原样空串）；
    - 必须含 `T`（空格分隔的 `datetime` 文本**不接收**）；
    - 可解析则输出 `datetime.isoformat()`；无时区按 UTC 补全（输出恒含时区）；
    - 非法抛 ValueError（调用方转固定 failed 块，**不原样透传**）。
    """
    if not started_at:
        return ""
    if "T" not in started_at:
        raise ValueError("status.startedAt 必须含 'T'（严格 ISO-8601）")
    try:
        stamp = datetime.fromisoformat(started_at.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValueError("status.startedAt 非 ISO-8601") from exc
    if stamp.tzinfo is None:
        stamp = stamp.replace(tzinfo=timezone.utc)
    return stamp.isoformat()


def normalize_b7_status(doc: Any) -> dict:
    """status.json → healthz `b7` 块（11 字段；未知字段丢弃，缺省 supportedCount=0）。

    非法（枚举/类型/越界/watermark 缺键/startedAt 非严格 ISO）→ ValueError
    （调用方转固定 failed 块）。
    """
    if not isinstance(doc, dict):
        raise ValueError("status 必须是 JSON object")
    state = doc.get("state")
    if state not in _B7_STATES:
        raise ValueError("status.state=%r 非法" % (state,))
    integrity = doc.get("integrity")
    if integrity not in _B7_INTEGRITY:
        raise ValueError("status.integrity=%r 非法" % (integrity,))
    watermark = doc.get("watermark")
    if not isinstance(watermark, dict):
        raise ValueError("status.watermark 必须是 object")
    started_at = doc.get("startedAt")
    if not isinstance(started_at, str):
        raise ValueError("status.startedAt 必须是 string")
    started_at = _normalize_started_at(started_at)
    supported = doc.get("supportedCount", 0)
    if isinstance(supported, bool) or not isinstance(supported, int) or supported < 0:
        raise ValueError("status.supportedCount 必须是非负 int")
    return {
        "state": state,
        "lagMs": _b7_require_int(doc, "lagMs"),
        "queueDepth": _b7_require_int(doc, "queueDepth", maximum=1),
        "coalesced": _b7_require_int(doc, "coalesced"),
        "annotationsEmitted": _b7_require_int(doc, "annotationsEmitted"),
        "persistentInconsistencies": _b7_require_int(doc, "persistentInconsistencies"),
        "supportedCount": supported,
        "watermark": {
            "last_seq": _b7_require_int(watermark, "last_seq"),
            "committed_bytes": _b7_require_int(watermark, "committed_bytes"),
        },
        "integrity": integrity,
        "pid": _b7_require_int(doc, "pid"),
        "startedAt": started_at,
    }


# ---- worker 宿主（spawn / watchdog；只杀自己 spawn 的 PID，不杀桥、不按名杀） ----------


def b7_worker_host_mode(env: Optional[dict] = None) -> str:
    source = os.environ if env is None else env
    guard_on = str(source.get(B7_GUARD_ENV, "0") or "0").strip().lower() not in (
        "", "0", "false", "no", "off",
    )
    if guard_on:
        return "guard"
    host = str(source.get(B7_WORKER_HOST_ENV, "bridge") or "bridge").strip().lower()
    if host in ("guard", "off"):
        return host
    return "bridge"


def b7_should_host_worker(env: Optional[dict] = None) -> bool:
    return b7_engine_mode(env) == "ldr" and b7_worker_host_mode(env) == "bridge"


def b7_worker_command() -> list:
    return [sys.executable, "-m", "模块0_核适配层.b7_worker"]


def _b7_creation_flags() -> int:
    return _B7_NO_WINDOW | _B7_BELOW_NORMAL


def _b7_worker_env() -> dict:
    env = dict(os.environ)
    modules_root = os.path.dirname(_b7_module_dir())
    existing = env.get("PYTHONPATH") or ""
    env["PYTHONPATH"] = modules_root + (os.pathsep + existing if existing else "")
    env["EUREKA_B7_DIR"] = b7_dir_path()
    # 宿主死亡看护：桥被强杀时 worker 自退，防孤儿进程/陈旧锁（W3A parent watch）。
    env["EUREKA_B7_PARENT_PID"] = str(os.getpid())
    if not env.get("EUREKA_B7_LEDGER"):
        env["EUREKA_B7_LEDGER"] = _blackbox_ledger_file()
    if not env.get("EUREKA_B7_ANCHORS"):
        anchors_dir = env.get("EUREKA_BRIDGE_ANCHORS_DIR")
        if not anchors_dir:
            user_data = str(env.get("EUREKA_USER_DATA_DIR") or "").strip()
            anchors_dir = (
                os.path.join(os.path.abspath(os.path.expanduser(user_data)),
                             "anchors", "state")
                if user_data else
                os.path.join(os.path.dirname(modules_root), ".eureka", ".anchors", "state")
            )
        env["EUREKA_B7_ANCHORS"] = anchors_dir
    return env


_B7_HOST_LOCK = threading.Lock()
_B7_HOST_STATE: dict = {
    "running": False,
    "proc": None,
    "pid": 0,
    "thread": None,
    "stop": None,
    "command": None,
    "logHandle": None,
    "spawned": 0,
    "restarts": 0,
    "streak": 0,
    "lastError": "",
    "lastExitCode": None,
    "spawnedAt": 0.0,
    "nextRestartAt": 0.0,
    "restartTimes": deque(),
    "exhausted": False,
    "statusMissTicks": 0,
}


def _b7_spawn_worker(command: Optional[list] = None) -> tuple:
    cmd = list(command) if command else b7_worker_command()
    log_dir = b7_log_dir()
    os.makedirs(log_dir, exist_ok=True)
    log_path = _log_rotation.b7_worker_log_path(log_dir)
    handle = _log_rotation.open_rotated_append(log_path, _log_rotation.resolve_policy())
    try:
        proc = subprocess.Popen(
            cmd,
            cwd=_b7_module_dir(),
            env=_b7_worker_env(),
            stdout=handle,
            stderr=subprocess.STDOUT,
            creationflags=_b7_creation_flags(),
            close_fds=True,
        )
    except Exception:
        try:
            handle.close()
        except OSError:
            pass
        raise
    return proc, handle


def _b7_schedule_restart_locked(now: float, reason: str) -> None:
    state = _B7_HOST_STATE
    state["restartTimes"].append(now)
    cutoff = now - B7_RESTART_WINDOW_S
    while state["restartTimes"] and state["restartTimes"][0] < cutoff:
        state["restartTimes"].popleft()
    if len(state["restartTimes"]) >= B7_RESTART_BUDGET:
        if not state["exhausted"]:
            state["exhausted"] = True
            _b7_logger().error(
                "[ERROR] B7 worker 重启预算耗尽（%d 次 / %.0fs），停止自动重启（%s）",
                B7_RESTART_BUDGET, B7_RESTART_WINDOW_S, reason,
            )
        return
    state["streak"] = min(state["streak"] + 1, 16)
    delay = min(B7_RESTART_BASE_S * (2 ** (state["streak"] - 1)), B7_RESTART_MAX_S)
    state["nextRestartAt"] = now + delay
    state["restarts"] += 1
    _b7_logger().warning(
        "[WARN] B7 worker 退出（%s），%.1fs 后重启（第 %d 次）", reason, delay,
        state["restarts"],
    )


def _b7_archive_stale_tick() -> Optional[str]:
    """f37 W7 D4（2026-10-29）：换代前归档遗留 `tick.json`，返回归档路径（无则 None）。

    缺陷（现场 E4，`test_reports/f37/w7/si/b7/tick.json`）：桥 `TickBuffer` 与 worker
    `RuntimeState.last_generation` 均**每次进程启动从 0 计数**，而 `tick.json` 持久在盘上。
    上一进程遗留 generation（现场 109）被新 worker 首轮读入 → `last_generation` 抬到 109 →
    新桥产出的 generation 1..n 全被 `_tick_is_new` 判旧而**静默忽略**。

    处置：拉起 worker **之前**把遗留 tick 原子改名归档为 `tick.stale.<UTC ts>.json`
    （保留证据供对账，不删除），确保原文件消失 ⇒ 新 worker 读到 None（idle），
    桥 TickBuffer 从 0 起 ⇒ 首个真实 tick = generation 1 > 0 必被处理。

    Returns:
        归档文件绝对路径；无遗留 tick 返回 None。
    Raises:
        OSError: 改名失败（调用方决定是否继续拉起——worker 侧另有代际兜底）。
    """
    directory = b7_dir_path()
    path = _b7_protocol.protocol_path(directory, _b7_protocol.TICK_FILENAME)
    if not os.path.isfile(path):
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    archived = os.path.join(directory, "tick.stale.%s.json" % stamp)
    os.replace(path, archived)  # 同卷原子 rename（保留证据，非删除）
    if os.path.exists(path):  # 兜底：跨卷/占位竞态下确保原文件消失
        os.remove(path)
    _b7_logger().warning(
        "[WARN] B7 遗留 tick 已归档（换代对账）：%s（旧 generation 不再抬升新 worker）",
        archived,
    )
    return archived


def _b7_reset_tick_generation() -> None:
    """调用消费面 `b7_reset_tick_generation()`（契约名固定；叶 B 未落地时容错 no-op）。"""
    try:
        getattr(_gov_consumer, "b7_reset_tick_generation", lambda: None)()
    except Exception as exc:  # noqa: BLE001 —— 代际重置失败不阻断拉起（归档已保证几何）
        _b7_logger().warning(
            "[WARN] B7 tick 代际重置失败（继续拉起，worker 侧代际兜底）: %s: %s",
            type(exc).__name__, exc,
        )


def _b7_spawn_worker_locked(now: float) -> int:
    state = _B7_HOST_STATE
    # f37 W7 D4：代际对账必须在拉起 worker **之前**完成（顺序敏感：旧 tick 先离盘）。
    try:
        _b7_archive_stale_tick()
    except OSError as exc:
        _b7_logger().warning(
            "[WARN] B7 遗留 tick 归档失败（继续拉起，worker 侧代际兜底）: %s: %s",
            type(exc).__name__, exc,
        )
    _b7_reset_tick_generation()
    try:
        proc, handle = _b7_spawn_worker(state.get("command"))
    except Exception as exc:  # noqa: BLE001 —— spawn 失败退避重试，不杀桥
        state["lastError"] = "%s: %s" % (type(exc).__name__, exc)
        _b7_schedule_restart_locked(now, "spawn failed: %s" % state["lastError"])
        return 0
    old_handle = state.get("logHandle")
    state.update({
        "proc": proc,
        "pid": int(proc.pid),
        "logHandle": handle,
        "lastError": "",
        "spawnedAt": now,
        "statusMissTicks": 0,
        "spawned": state["spawned"] + 1,
    })
    if old_handle is not None and old_handle is not handle:
        try:
            old_handle.close()
        except OSError:
            pass
    _b7_logger().info(
        "[INFO] B7 worker 已拉起：pid=%d cmd=%s b7=%s",
        proc.pid, " ".join(b7_worker_command()), b7_dir_path(),
    )
    return int(proc.pid)


def _b7_host_check_running_locked(proc, now: float) -> None:
    """进程在跑时的 status.pid 复核（worker 自报 pid；死 = 异常，重生自有 PID）。"""
    status = _read_capped_json(
        os.path.join(b7_dir_path(), _b7_protocol.STATUS_FILENAME), B7_STATUS_MAX_BYTES
    )
    pid = status.get("pid") if isinstance(status, dict) else None
    if isinstance(pid, bool) or not isinstance(pid, int) or pid != int(proc.pid):
        return
    if _b7_protocol.pid_alive(pid):
        _B7_HOST_STATE["statusMissTicks"] = 0
        return
    _B7_HOST_STATE["statusMissTicks"] += 1
    if _B7_HOST_STATE["statusMissTicks"] >= 3:
        _B7_HOST_STATE["statusMissTicks"] = 0
        _b7_logger().warning(
            "[WARN] B7 worker status.pid=%d 已死但进程句柄未退（受控重启自有 PID）", pid,
        )
        try:
            proc.kill()
        except OSError:
            pass


def _b7_host_tick() -> None:
    now = time.monotonic()
    with _B7_HOST_LOCK:
        state = _B7_HOST_STATE
        if not state["running"] or state["exhausted"]:
            return
        proc = state["proc"]
        if proc is None:
            if now >= state["nextRestartAt"]:
                _b7_spawn_worker_locked(now)
            return
        code = proc.poll()
        if code is None:
            _b7_host_check_running_locked(proc, now)
            return
        uptime = max(0.0, now - float(state.get("spawnedAt") or now))
        state["proc"] = None
        state["pid"] = 0
        state["lastExitCode"] = int(code) if isinstance(code, int) else None
        handle = state.get("logHandle")
        state["logHandle"] = None
        if handle is not None:
            try:
                handle.close()
            except OSError:
                pass
        if uptime >= B7_WORKER_STABLE_S:
            state["streak"] = 0
        _b7_schedule_restart_locked(now, "exit code=%s uptime=%.1fs" % (code, uptime))


def _b7_host_watchdog(stop_event: threading.Event) -> None:
    while not stop_event.wait(B7_WATCHDOG_INTERVAL_S):
        try:
            _b7_host_tick()
        except Exception as exc:  # noqa: BLE001 —— 看护线程不得死亡
            _b7_logger().warning(
                "[WARN] B7 worker 看护异常（已吞，继续看护）: %s: %s",
                type(exc).__name__, exc,
            )


def b7_worker_host_snapshot() -> dict:
    with _B7_HOST_LOCK:
        state = _B7_HOST_STATE
        return {
            "mode": b7_worker_host_mode(),
            "engine": b7_engine_mode(),
            "running": bool(state["running"]),
            "pid": int(state["pid"]),
            "spawned": int(state["spawned"]),
            "restarts": int(state["restarts"]),
            "lastError": str(state["lastError"]),
            "lastExitCode": state["lastExitCode"],
            "exhausted": bool(state["exhausted"]),
            "b7Dir": b7_dir_path(),
            "logDir": b7_log_dir(),
        }


def b7_start_worker_host(command: Optional[list] = None) -> dict:
    """启动桥侧 worker 宿主（幂等）。宿主开关不满足时不 spawn（guard/off/legacy）。"""
    if not b7_should_host_worker():
        return {
            "started": False,
            "reason": "host-disabled",
            "engine": b7_engine_mode(),
            "mode": b7_worker_host_mode(),
        }
    with _B7_HOST_LOCK:
        state = _B7_HOST_STATE
        if state["running"]:
            return {"started": True, "alreadyRunning": True, "pid": int(state["pid"])}
        state.update({
            "running": True,
            "command": list(command) if command else None,
            "exhausted": False,
            "streak": 0,
            "nextRestartAt": 0.0,
            "restartTimes": deque(),
        })
        stop_event = threading.Event()
        state["stop"] = stop_event
        pid = _b7_spawn_worker_locked(time.monotonic())
        thread = threading.Thread(
            target=_b7_host_watchdog, args=(stop_event,), daemon=True,
            name="eureka-b7-worker-host",
        )
        state["thread"] = thread
        thread.start()
    return {"started": True, "pid": pid, "logDir": b7_log_dir()}


def b7_stop_worker_host(timeout_s: float = 5.0) -> dict:
    """停自有 worker（只按自己 spawn 的 PID；不杀桥、不树杀、不按名杀）。"""
    with _B7_HOST_LOCK:
        state = _B7_HOST_STATE
        stop_event = state["stop"]
        thread = state["thread"]
        proc = state["proc"]
        pid = int(state["pid"])
        state["running"] = False
        state["stop"] = None
        state["thread"] = None
        state["proc"] = None
        state["pid"] = 0
        state["nextRestartAt"] = 0.0
    if stop_event is not None:
        stop_event.set()
    if thread is not None and thread.is_alive() and thread is not threading.current_thread():
        thread.join(timeout=2.0)
    stopped = False
    if proc is not None:
        try:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=max(1.0, timeout_s))
                except subprocess.TimeoutExpired:
                    proc.kill()
                    try:
                        proc.wait(timeout=2.0)
                    except subprocess.TimeoutExpired:  # pragma: no cover - 防御
                        pass
            stopped = True
        except OSError:
            stopped = False
    with _B7_HOST_LOCK:
        handle = _B7_HOST_STATE.get("logHandle")
        _B7_HOST_STATE["logHandle"] = None
    if handle is not None:
        try:
            handle.close()
        except OSError:
            pass
    return {"stopped": stopped, "pid": pid, "bridgePid": os.getpid()}


# ---- outbox 轻提交器（唯一 U1 写者；独立线程，非请求路径） ---------------------------


class _B7OutboxCommitter:
    """逐行提交 `outbox.jsonl` 到 U1（幂等键 + 账本回读去重；成功即原子移除该行）。

    - 轮询间隔 ≤200 ms；单趟最多 `max_rows` 行；失败行保留（下趟重发）。
    - 去重三源：内存 recent 集 + 首次见到的账本回读（`ledger.replay(ref)` 内
      `rationale` 含 `basis_key` 且 decision 前缀一致）+ 账本自身幂等（不由本层保证）。
    - 任何失败都不丢行；只影响进度（`stats.depth/lastError`，healthz add-only 上曝）。
    """

    def __init__(
        self,
        *,
        b7_dir: Optional[str] = None,
        ledger_provider: Optional[Any] = None,
        poll_s: float = B7_OUTBOX_POLL_S,
        max_rows: int = B7_OUTBOX_MAX_COMMIT_PER_PASS,
    ) -> None:
        self._b7_dir = b7_dir
        self._ledger_provider = ledger_provider or _gov_consumer.b7_active_ledger
        self._poll_s = max(0.05, float(poll_s))
        self._max_rows = max(1, int(max_rows))
        self._recent: "OrderedDict[str, int]" = OrderedDict()
        self._lock = threading.Lock()
        self._stop: Optional[threading.Event] = None
        self._thread: Optional[threading.Thread] = None
        self.stats = {
            "passes": 0,
            "committed": 0,
            "deduped": 0,
            "invalidDropped": 0,
            "failed": 0,
            "depth": 0,
            "lastError": "",
            "lastPassAt": 0.0,
        }

    def b7_dir(self) -> str:
        return self._b7_dir or b7_dir_path()

    def _remember(self, key: str) -> None:
        self._recent[key] = 1
        self._recent.move_to_end(key)
        while len(self._recent) > B7_OUTBOX_RECENT_CAP:
            self._recent.popitem(last=False)

    @staticmethod
    def _decision_matches(committed: str, intended: str) -> bool:
        if not intended:
            return True
        return committed == intended or committed.startswith(intended) or intended.startswith(committed)

    def _already_committed(self, ledger: Any, record: Any) -> bool:
        event = record.event if isinstance(record.event, dict) else {}
        ref = event.get("checkpoint_ref")
        if not isinstance(ref, str) or not ref:
            return False
        try:
            existing = ledger.replay(ref)
        except Exception:  # noqa: BLE001 —— 回读失败按「未提交」处理（宁可重试）
            return False
        if not isinstance(existing, list):
            return False
        basis_key = record.basis_key
        decision = str(event.get("decision") or "")
        for item in existing:
            if not isinstance(item, dict):
                continue
            rationale = item.get("rationale")
            if not isinstance(rationale, str) or basis_key not in rationale:
                continue
            if self._decision_matches(str(item.get("decision") or ""), decision):
                return True
        return False

    def run_once(self) -> dict:
        path = os.path.join(self.b7_dir(), _b7_protocol.OUTBOX_FILENAME)
        raw, invalid_lines = _b7_protocol.read_jsonl(path)
        with self._lock:
            self.stats["passes"] += 1
            self.stats["lastPassAt"] = time.time()
        if not raw:
            with self._lock:
                self.stats["depth"] = 0
                self.stats["invalidDropped"] += int(invalid_lines)
            return dict(self.stats)
        ledger = self._ledger_provider()
        if ledger is None:
            with self._lock:
                self.stats["depth"] = len(raw)
                self.stats["lastError"] = "ledger-unavailable"
            return dict(self.stats)

        committed = deduped = dropped = failed = 0
        remaining: list = []
        changed = invalid_lines > 0
        budget = self._max_rows
        for row in raw:
            if budget <= 0 or failed:
                remaining.append(row)
                continue
            try:
                record = _b7_protocol.validate_outbox_record(row)
            except Exception:  # noqa: BLE001 —— 坏信封永远提交不了，丢弃并计数
                dropped += 1
                changed = True
                continue
            budget -= 1
            key = record.idempotency_key
            if key in self._recent or self._already_committed(ledger, record):
                deduped += 1
                self._remember(key)
                changed = True
                continue
            try:
                ledger.append(dict(record.event))
            except Exception as exc:  # noqa: BLE001 —— 失败保留该行（下趟重发，不丢）
                failed += 1
                remaining.append(row)
                with self._lock:
                    self.stats["lastError"] = "%s: %s" % (type(exc).__name__, exc)
                continue
            committed += 1
            self._remember(key)
            changed = True

        if changed:
            try:
                _b7_protocol.write_jsonl_atomic(path, remaining)
            except OSError as exc:
                with self._lock:
                    self.stats["lastError"] = "outbox-rewrite: %s" % exc
                return dict(self.stats)

        with self._lock:
            self.stats["committed"] += committed
            self.stats["deduped"] += deduped
            self.stats["invalidDropped"] += dropped
            self.stats["failed"] += failed
            self.stats["depth"] = len(remaining)
            if failed == 0:
                self.stats["lastError"] = ""
        if committed or failed or dropped:
            _b7_logger().info(
                "[INFO] B7 outbox 提交趟：committed=%d deduped=%d dropped=%d failed=%d depth=%d",
                committed, deduped, dropped, failed, len(remaining),
            )
        if failed:
            _b7_logger().warning(
                "[WARN] B7 outbox 提交失败（行保留，下趟重发）：%s", self.stats["lastError"],
            )
        return dict(self.stats)

    def _loop(self, stop_event: threading.Event) -> None:
        while not stop_event.wait(self._poll_s):
            try:
                self.run_once()
            except Exception as exc:  # noqa: BLE001 —— 提交线程不得死亡
                with self._lock:
                    self.stats["lastError"] = "%s: %s" % (type(exc).__name__, exc)
                _b7_logger().warning(
                    "[WARN] B7 outbox 提交趟异常（已吞，继续轮询）: %s: %s",
                    type(exc).__name__, exc,
                )

    def start(self) -> bool:
        if self._thread is not None and self._thread.is_alive():
            return True
        self._stop = threading.Event()
        self._thread = threading.Thread(
            target=self._loop, args=(self._stop,), daemon=True,
            name="eureka-b7-outbox-committer",
        )
        self._thread.start()
        return True

    def stop(self, timeout_s: float = 3.0) -> None:
        stop_event = self._stop
        thread = self._thread
        self._stop = None
        self._thread = None
        if stop_event is not None:
            stop_event.set()
        if thread is not None and thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=timeout_s)


_B7_OUTBOX_COMMITTER: Optional[_B7OutboxCommitter] = None
_B7_OUTBOX_COMMITTER_LOCK = threading.Lock()


def _b7_outbox_committer() -> _B7OutboxCommitter:
    global _B7_OUTBOX_COMMITTER
    with _B7_OUTBOX_COMMITTER_LOCK:
        if _B7_OUTBOX_COMMITTER is None:
            _B7_OUTBOX_COMMITTER = _B7OutboxCommitter()
        return _B7_OUTBOX_COMMITTER


def _b7_outbox_snapshot() -> dict:
    committer = _b7_outbox_committer()
    with committer._lock:  # noqa: SLF001 —— 同模块观测面，只读拷贝
        return {
            "outboxDepth": int(committer.stats["depth"]),
            "outboxError": str(committer.stats["lastError"] or ""),
        }


# ---- f37 W7 D2：桥侧有界回合完成轮询（兜底；不替代事件路径） -------------------
# 20261029_模块0_F37事件活性与健康判定修复.md §2.2。
#
# 缺陷（现场 E1）：回合终态只有 `session.next.step.ended` 单一路径进入 B7；SSE 丢终态
# （帧停流/订阅悬挂）⇒ B7 永不 kick（trips 3→3 / watermark=0），而内核其实已完成。
# 桥侧兜底：核 prompt 受理（200）后登记活跃回合，daemon 线程每 1s 读核投影判完成；
# 若本回合期间桥已从 SSE 观测到终态（terminalSeen=True）⇒ **不 kick**（防重复触发）。
#
# 预算：每次 prompt ≤ 120 次 1s 轮询；deadline 120s 硬墙；只针对已登记会话；
# 线程名 `f37-b7-prompt-poll`（daemon，可经 `_b7_stop_prompt_polls()` 停止 / join）。
# 失效条件：核 `/session/{id}/message` 投影不再带 `time.completed` 时改读 `fetch_session_busy`
# （本实现已双路：completed 优先、busy=False 兜底）。
_ACTIVE_PROMPT_TURNS: dict = {}
_ACTIVE_PROMPT_TURNS_LOCK = threading.Lock()
_ACTIVE_PROMPT_THREADS: set = set()
_B7_PROMPT_POLL_STOP = threading.Event()
# X2（2026-10-29）：每次登记生成单调 turn token；旧轮询线程收束时只能注销自己的 token。
_B7_PROMPT_TURN_SEQ = 0


def _b7_register_prompt_turn(session_id: str) -> int:
    """登记活跃回合并返回**单调 turn token**（0 = 非法会话，未登记）。

    同一会话并发 prompt 为 latest-wins（与 TickBuffer 容量 1 语义一致）：后一回合覆盖
    前一回合的登记。X2（2026-10-29）：覆盖后旧轮询线程仍在跑，其 `finally` 不能无条件
    pop，否则会把新回合删掉（D2 兜底失效）——故每次登记生成递增 token，线程只注销自己的。

    `startedAtWallMs`（组长集成补强，2026-10-29）：核消息 `time.created` 是墙钟毫秒，
    轮询判定「当前回合」必须用它对齐——否则历史里上一条 assistant 的 `time.completed`
    会被误判成本回合完成（prompt 后立即假 kick，真正的回合末反而无人兜底）。
    """
    global _B7_PROMPT_TURN_SEQ
    if not isinstance(session_id, str) or not session_id:
        return 0
    with _ACTIVE_PROMPT_TURNS_LOCK:
        _B7_PROMPT_TURN_SEQ += 1
        turn = _B7_PROMPT_TURN_SEQ
        _ACTIVE_PROMPT_TURNS[session_id] = {
            "turn": turn,
            "startedAt": time.monotonic(),
            "startedAtWallMs": int(time.time() * 1000),
            "terminalSeen": False,
            "sawBusy": False,
        }
    return turn


def _b7_mark_prompt_turn_terminal(session_id: str, turn: Optional[int] = None) -> None:
    """SSE 侧观测到本回合终态 → 标记 terminalSeen（兜底轮询据此不 kick）。

    `turn` 非 None 时只在当前登记仍是同一 token 时标记（旧回合的终态不得误伤新回合）；
    SSE 事件路径没有 prompt token，传 None = 标记当前登记（保持既有语义）。
    """
    if not isinstance(session_id, str) or not session_id:
        return
    with _ACTIVE_PROMPT_TURNS_LOCK:
        entry = _ACTIVE_PROMPT_TURNS.get(session_id)
        if entry is not None and (turn is None or entry.get("turn") == turn):
            entry["terminalSeen"] = True


def _b7_forget_prompt_turn(session_id: str, turn: Optional[int] = None) -> None:
    """注销登记；给 token 时**仅当当前登记 token 相同**才 pop（防旧线程删新回合）。"""
    with _ACTIVE_PROMPT_TURNS_LOCK:
        entry = _ACTIVE_PROMPT_TURNS.get(session_id)
        if entry is None:
            return
        if turn is None or entry.get("turn") == turn:
            _ACTIVE_PROMPT_TURNS.pop(session_id, None)


def b7_prompt_turn_snapshot() -> dict:
    """观测面：活跃回合登记（只读拷贝；不含核往返）。"""
    with _ACTIVE_PROMPT_TURNS_LOCK:
        return {sid: dict(entry) for sid, entry in _ACTIVE_PROMPT_TURNS.items()}


def _b7_run_bounded(coro: Any, timeout_s: float = 5.0) -> Any:
    """在全局 loop 上执行核读协程并加**单次**硬超时（防轮询线程被核慢读拖过 deadline）。"""

    async def _bounded() -> Any:
        return await asyncio.wait_for(coro, timeout=timeout_s)

    return _run_async(_bounded())


def _b7_prompt_completed(session_id: str, turn: Optional[int] = None) -> bool:
    """核侧**本回合**是否已到终态：本回合 assistant `time.completed` 优先，busy 兜底。

    `turn` 非 None 时只对同一 token 求值；若当前登记已被新回合覆盖，返回 True 表示
    「本（旧）轮询收束」（superseded），**不得修改新回合的 `sawBusy`**（X2）。

    组长集成补强（2026-10-29）：不能只看「存在任一 completed 的 assistant 消息」——
    会话历史里上一回合的 completed 会立即命中 → prompt 后立刻假 kick，真回合反而漏。
    判据（B1，2026-10-29 独立复核）：
    - 当前回合 user 锚点 = 最新 user 消息且 `time.created >= 登记墙钟 - 1s`；
    - 取该锚点之后 **created 最大**的 assistant（每步一条），仅当它 `time.completed`
      为 int 且 `finish` 不属于 `{"tool-calls","unknown"}` 才具备完成资格；
    - **`fetch_session_busy(sid)==True` 一律 False**（completed 只是每步完成，
      completed 之后仍可能有 busy / 后续 step，见 processor.ts:688 与现场 SSE 顺序）；
    - busy=False + 最新 assistant 已完成 = 回合完成。
    - `finish` 缺失（旧投影）时退化为「最新 assistant completed + busy=False」。
    失败关闭：读投影失败不判完成；busy 查询失败向上抛，由轮询循环吞掉继续。
    """
    with _ACTIVE_PROMPT_TURNS_LOCK:
        entry = _ACTIVE_PROMPT_TURNS.get(session_id)
        if entry is None:
            return True  # 已注销/事件路径接管 → 轮询收束
        if turn is not None and entry.get("turn") != turn:
            return True  # 已被新回合覆盖（superseded）→ 旧轮询收束
        started_wall_ms = int(entry.get("startedAtWallMs") or 0)

    try:
        messages = _b7_run_bounded(fetch_session_messages(session_id))
    except Exception:  # noqa: BLE001 —— 读投影失败不判完成，交给 busy 兜底
        messages = None

    newest_user_created: Optional[int] = None
    latest_assistant: Optional[tuple] = None  # (created, message)
    for message in messages or ():
        if not isinstance(message, dict):
            continue
        time_info = message.get("time")
        if not isinstance(time_info, dict):
            continue
        created = time_info.get("created")
        if isinstance(created, bool) or not isinstance(created, int):
            continue
        if message.get("type") == "user":
            if newest_user_created is None or created > newest_user_created:
                newest_user_created = created
        elif message.get("type") == "assistant":
            # B1：必须取**最新** assistant（每步一条），不能 any(completed)。
            if latest_assistant is None or created >= latest_assistant[0]:
                latest_assistant = (created, message)

    # 当前回合 user 锚点：1s 容差吸收 kernel 受理与桥登记之间的毫秒偏差。
    current_user = (
        newest_user_created
        if newest_user_created is not None
        and started_wall_ms > 0
        and newest_user_created >= started_wall_ms - 1000
        else None
    )
    latest_completed = False
    finish_ok = True
    if current_user is not None and latest_assistant is not None \
            and latest_assistant[0] >= current_user:
        latest_message = latest_assistant[1]
        time_info = latest_message.get("time")
        if isinstance(time_info, dict):
            completed = time_info.get("completed")
            latest_completed = isinstance(completed, int) and not isinstance(completed, bool)
        finish = latest_message.get("finish")
        if isinstance(finish, str) and finish in ("tool-calls", "unknown"):
            finish_ok = False

    busy = _b7_run_bounded(fetch_session_busy(session_id))
    if busy:
        with _ACTIVE_PROMPT_TURNS_LOCK:
            live = _ACTIVE_PROMPT_TURNS.get(session_id)
            if live is not None and (turn is None or live.get("turn") == turn):
                live["sawBusy"] = True
        return False
    return bool(latest_completed and finish_ok)


def _b7_prompt_poll_loop(
    session_id: str,
    turn: Optional[int] = None,
    *,
    interval_s: Optional[float] = None,
    deadline_s: Optional[float] = None,
    probe=None,
    sleep_fn=None,
    monotonic_fn=None,
    kick=None,
) -> dict:
    """有界完成轮询主体（可注入以测试；生产走默认实现）。

    `turn` 非 None 时每轮校验当前登记 token：被新回合覆盖 → 返回 `superseded`（X2），
    旧线程不得继续、也不得在 finally 注销新条目。

    Returns:
        {"outcome": terminal_event|superseded|kicked|deadline|stopped|kick_failed,
         "kicked": bool, "polls": int}
    """
    interval = float(_B7_PROMPT_POLL_INTERVAL_S if interval_s is None else interval_s)
    deadline = float(_B7_PROMPT_POLL_DEADLINE_S if deadline_s is None else deadline_s)
    probe_fn = probe if probe is not None else (
        lambda sid: _b7_prompt_completed(sid, turn))
    clock = monotonic_fn if monotonic_fn is not None else time.monotonic
    sleeper = sleep_fn if sleep_fn is not None else _B7_PROMPT_POLL_STOP.wait
    kick_fn = kick if kick is not None else (lambda reason: _gov_consumer.b7_kick(reason))

    started = clock()
    polls = 0
    while True:
        with _ACTIVE_PROMPT_TURNS_LOCK:
            entry = _ACTIVE_PROMPT_TURNS.get(session_id)
            superseded = turn is not None and (
                entry is None or entry.get("turn") != turn)
            terminal = bool(entry and entry.get("terminalSeen"))
        if superseded:
            return {"outcome": "superseded", "kicked": False, "polls": polls}
        if entry is None or terminal:
            # 事件路径已 kick（或回合已注销）⇒ 兜底不重复触发
            return {"outcome": "terminal_event", "kicked": False, "polls": polls}
        if _B7_PROMPT_POLL_STOP.is_set():
            return {"outcome": "stopped", "kicked": False, "polls": polls}
        if clock() - started >= deadline:
            # 超硬墙：回合未终态（可能仍在长任务）→ 不 kick，交回事件路径/下次 prompt
            return {"outcome": "deadline", "kicked": False, "polls": polls}
        if sleeper(interval):
            return {"outcome": "stopped", "kicked": False, "polls": polls}
        polls += 1
        try:
            done = bool(probe_fn(session_id))
        except Exception as exc:  # noqa: BLE001 —— 核读异常不得打断回合
            logger.warning("[WARN] f37 prompt 完成轮询异常（已吞，继续轮询）: %s: %s",
                           type(exc).__name__, exc)
            continue
        if not done:
            continue
        with _ACTIVE_PROMPT_TURNS_LOCK:
            entry = _ACTIVE_PROMPT_TURNS.get(session_id)
            superseded = turn is not None and (
                entry is None or entry.get("turn") != turn)
            terminal = bool(entry and entry.get("terminalSeen"))
        if superseded:
            return {"outcome": "superseded", "kicked": False, "polls": polls}
        if terminal:
            return {"outcome": "terminal_event", "kicked": False, "polls": polls}
        try:
            kick_fn("prompt.poll.completed")
        except Exception as exc:  # noqa: BLE001 —— kick 失败不阻断（仅记日志）
            logger.warning("[WARN] f37 prompt 兜底 kick 失败: %s: %s", type(exc).__name__, exc)
            return {"outcome": "kick_failed", "kicked": False, "polls": polls}
        logger.info("[INFO] f37 prompt 兜底完成 kick：session=%s polls=%d（SSE 未给终态）",
                    session_id, polls)
        return {"outcome": "kicked", "kicked": True, "polls": polls}


def _b7_prompt_poll_worker(session_id: str, turn: Optional[int] = None) -> None:
    """daemon 线程体：跑有界轮询并最终**按 token**注销登记（不误删新回合）。"""
    try:
        stats = _b7_prompt_poll_loop(session_id, turn)
        logger.debug("[DBG] f37 prompt 轮询收束：session=%s %s", session_id, stats)
    except Exception as exc:  # noqa: BLE001 —— 线程不得静默死亡
        logger.warning("[WARN] f37 prompt 轮询线程异常退出: %s: %s", type(exc).__name__, exc)
    finally:
        _b7_forget_prompt_turn(session_id, turn)
        with _ACTIVE_PROMPT_TURNS_LOCK:
            _ACTIVE_PROMPT_THREADS.discard(threading.current_thread())


def _b7_start_prompt_poll(session_id: str, turn: Optional[int] = None) -> Optional[threading.Thread]:
    """为已登记会话起有界轮询线程；关闭开关 / legacy / 非法会话返回 None。"""
    if not B7_PROMPT_POLL_ENABLED:
        _b7_forget_prompt_turn(session_id, turn)
        return None
    # legacy = 旧桥内 reconcile 回退口，无 TickBuffer 可 kick → 不白跑 120s 轮询。
    if b7_engine_mode() == "legacy":
        _b7_forget_prompt_turn(session_id, turn)
        return None
    # B7 运行时未武装（纯桥单测 / 未启用 B7）：kick 必为 no-op，轮询无意义且会污染
    # 核请求观测；生产 `run_bridge` 在 serve 前已 `_b7_start_runtime()` 武装。
    try:
        armed = bool(_gov_consumer.b7_is_armed())
    except Exception:  # noqa: BLE001 —— 观测面异常按未武装处理
        armed = False
    if not armed:
        _b7_forget_prompt_turn(session_id, turn)
        return None
    if not isinstance(session_id, str) or not session_id:
        return None
    # 同进程重启（测试/受控重载）：清上一次关停留下的 stop 标志，轮询才能工作。
    if _B7_PROMPT_POLL_STOP.is_set():
        _B7_PROMPT_POLL_STOP.clear()
    thread = threading.Thread(
        target=_b7_prompt_poll_worker, args=(session_id, turn),
        daemon=True, name="f37-b7-prompt-poll",
    )
    with _ACTIVE_PROMPT_TURNS_LOCK:
        _ACTIVE_PROMPT_THREADS.add(thread)
    thread.start()
    return thread


def _b7_stop_prompt_polls(timeout_s: float = 2.0) -> None:
    """停止并 join 全部轮询线程（桥关停 / 测试隔离；幂等）。"""
    _B7_PROMPT_POLL_STOP.set()
    with _ACTIVE_PROMPT_TURNS_LOCK:
        threads = list(_ACTIVE_PROMPT_THREADS)
    for thread in threads:
        if thread.is_alive() and thread is not threading.current_thread():
            thread.join(timeout=timeout_s)


# ---- healthz `b7` 投影 / reconcile 快照 ------------------------------------------------


def _b7_status_stale_reason(block: dict) -> str:
    """f37 W7 D3：陈旧原因（`pid_dead` / `status_stale` / 空串=健康）。

    判据（2026-10-29，变更档 §2.3）：
    - `pid` 非存活进程（worker 已死，status.json 是上一代际遗留）→ `pid_dead`；
    - `status.json` mtime 距今 > `B7_STATUS_STALE_S`（心跳停摆）→ `status_stale`。
    """
    pid = block.get("pid")
    if isinstance(pid, bool) or not isinstance(pid, int) or pid <= 0 \
            or not _b7_protocol.pid_alive(pid):
        return "pid_dead"
    if _b7_protocol.status_is_stale(b7_dir_path(), B7_STATUS_STALE_S):
        return "status_stale"
    return ""


# B1（2026-12-04，Eureka 会话假死事故）：healthz.b7 陈旧 warning 去重。
# 事故现场 status.json 持续陈旧（worker 停摆），旧实现**每次 healthz 请求**都打印
# 一条 warning ⇒ 高频探针（1s 级）下成片刷屏、淹没真正信号。去重口径：同一
# (reason, pid) 每 ≥`_B7_STALE_WARN_INTERVAL_S` 至多一条；reason/pid 变化立即一条。
# 状态判定语义不变（仍降级 state=failed），仅日志节流（不改变返回值/形状）。
_B7_STALE_WARN_INTERVAL_S: float = 1.0
_B7_STALE_WARN_LOCK = threading.Lock()
_B7_STALE_WARN_STATE: dict = {"reason": None, "pid": None, "ts": 0.0}


def _b7_should_warn_stale(reason: str, pid: Any) -> bool:
    """B1：判断本次陈旧 warning 是否应打印（同 reason+pid 每 ~1s 至多一次）。"""
    now = time.monotonic()
    with _B7_STALE_WARN_LOCK:
        st = _B7_STALE_WARN_STATE
        if (st["reason"] != reason or st["pid"] != pid
                or (now - st["ts"]) >= _B7_STALE_WARN_INTERVAL_S):
            st["reason"] = reason
            st["pid"] = pid
            st["ts"] = now
            return True
        return False


def _b7_downgrade_if_stale(block: dict) -> dict:
    """陈旧 → **仅**把 `state` 改写为 `failed`；其余字段（pid/lagMs/...）原样保留可诊断。

    healthz 恒 200、线上块形状不变、不新增字段（W5 契约 C2/C3 不变）。
    B1（2026-12-04）：warning 去重（同 reason+pid 每 ~1s 至多一条），防刷屏。
    """
    reason = _b7_status_stale_reason(block)
    if not reason or block.get("state") == "failed":
        return block
    if _b7_should_warn_stale(reason, block.get("pid")):
        logger.warning(
            "[WARN] healthz.b7 判陈旧（%s）：pid=%s mtime阈值=%.1fs —— 仅降级 state，保留实际字段",
            reason, block.get("pid"), B7_STATUS_STALE_S,
        )
    downgraded = dict(block)
    downgraded["state"] = "failed"
    return downgraded


def b7_healthz_block() -> Optional[dict]:
    """现读 `status.json`（≤64 KiB）→ 11 字段块 + add-only outboxDepth/outboxError。

    - `ldr` 缺失/损坏/超限/非法 → 固定 failed 块（worker 缺失是真实故障，不回放旧值）。
    - `legacy` 且**无 status** → `None`（B7 **未启用**，省略 `b7` 键，保持旧 healthz
      形状；W5 D2 裁决「未启用 ≠ failed」）。
    - f37 W7 D3：normalize 成功后追加陈旧判定（worker pid 不存活 /
      status.json mtime 超 `B7_STATUS_STALE_S`）→ **只把 `state` 降为 `failed`**，保留
      实际 pid / lagMs 等字段，并 warning 一次原因（pid_dead / status_stale）。
      修复前死 worker 的旧文件继续投影 `state=running`（现场 E4）。
    - healthz 恒 200（HTTP 状态不受本函数影响）。
    """
    doc = _read_capped_json(
        os.path.join(b7_dir_path(), _b7_protocol.STATUS_FILENAME), B7_STATUS_MAX_BYTES
    )
    if doc is None:
        if b7_engine_mode() == "legacy":
            return None
        block = b7_failed_block()
    else:
        try:
            block = normalize_b7_status(doc)
        except ValueError:
            block = b7_failed_block()
        else:
            block = _b7_downgrade_if_stale(block)
    block.update(_b7_outbox_snapshot())
    return block


def _b7_status_lag_ms() -> int:
    doc = _read_capped_json(
        os.path.join(b7_dir_path(), _b7_protocol.STATUS_FILENAME), B7_STATUS_MAX_BYTES
    )
    if not isinstance(doc, dict):
        return 0
    value = doc.get("lagMs")
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return 0
    return value


def b7_reconcile_snapshot() -> tuple:
    """读 `result.json` → (`ref`→结果映射, lagMs)；缺失/损坏 → ({}, 0)（不回放旧值）。"""
    doc = _read_capped_json(
        os.path.join(b7_dir_path(), B7_RESULT_FILENAME), B7_RESULT_MAX_BYTES
    )
    if doc is None:
        return {}, 0
    results = doc.get("results")
    data: dict = {}
    if isinstance(results, dict):
        for ref, entry in results.items():
            if isinstance(ref, str) and isinstance(entry, dict):
                data[ref] = entry
    lag = _b7_status_lag_ms()
    if not lag:
        value = doc.get("lagMs")
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            lag = value
    return data, lag


# ---- 桥生命周期接线（run_bridge 调用；legacy 下全部不启用） ---------------------------


def _b7_start_runtime() -> dict:
    if b7_engine_mode() == "legacy":
        return {"engine": "legacy", "worker": False, "committer": False}
    # 只有真实桥运行时才武装 kick；直接 feed 事件的单测/工具不产生 B7 侧车写入。
    try:
        _gov_consumer.b7_arm_runtime()
    except Exception:  # noqa: BLE001 —— 武装失败退化为 no-op kick
        pass
    committer = _b7_outbox_committer()
    committer.start()
    # f37 W7 D2：清停止标志（同一进程内 stop→start 复用可达；轮询线程按回合自收束）。
    _B7_PROMPT_POLL_STOP.clear()
    host = b7_start_worker_host()
    return {"engine": "ldr", "committer": True, "worker": bool(host.get("started")),
            "workerPid": host.get("pid", 0), "hostMode": b7_worker_host_mode()}


def _b7_stop_runtime() -> dict:
    host = b7_stop_worker_host()
    committer = _b7_outbox_committer()
    committer.stop()
    # f37 W7 D2：停止并 join 回合完成轮询线程（有界，不泄漏）。
    try:
        _b7_stop_prompt_polls()
    except Exception:  # noqa: BLE001 —— 关停面 best-effort
        pass
    try:
        _gov_consumer.b7_disarm_runtime()
        _gov_consumer.b7_stop()
    except Exception:  # noqa: BLE001 —— 关停面 best-effort
        pass
    return {"worker": host, "committer": "stopped"}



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
# 分类只认逐 token 中间态三类：旧核 V1 `session.next.text.delta` /
# `session.next.reasoning.delta`，新核（Prokaryon）durable `part.text.delta`
# （A4 / F702-G16 补齐新核名）。其余（step.ended/step.failed/permission/question/
# tool.*/text.ended/reasoning.ended/session.*/server.* 等）一律直通。
# 注意：`part.text.started` / `part.text.ended` / `part.text`（单条终态形）**不可丢**
# ——started/ended 按契约永不可丢，ended 携可渲染全文（A3 `_DurableTextMapper` 保证）。

DELTA_EVENT_TYPES: frozenset[str] = frozenset(
    {
        "session.next.text.delta",
        "session.next.reasoning.delta",
        "part.text.delta",
        "part.reasoning.delta",
    }
)


def _is_delta_event(event: dict) -> bool:
    """判定事件是否为可丢弃的逐 token 中间态（delta）。"""
    return event.get("type") in DELTA_EVENT_TYPES


# L-DLR D-LR-1（2026-12-05）：回合「内容」事件面——用于终态 step.ended 与同回合内容
# 的相对排序（见 `_stream_events` held_terminal）。含 adapter 已映射的 session.next.*
# 内容帧与 durable 文本/思考/工具事件（后者经 mapper 产出非空帧时也算内容）。
_CONTENT_EVENT_TYPES: frozenset[str] = frozenset(
    {
        "session.next.text.started",
        "session.next.text.delta",
        "session.next.text.ended",
        "session.next.reasoning.started",
        "session.next.reasoning.delta",
        "session.next.reasoning.ended",
        "session.next.tool.called",
        "session.next.tool.success",
        "session.next.tool.failed",
        "part.text",
        "part.text.started",
        "part.text.delta",
        "part.text.ended",
        "part.reasoning",
        "part.reasoning.started",
        "part.reasoning.delta",
        "part.reasoning.ended",
    }
)


class _DroppingQueue:
    """有界 dropping 队列：满时丢弃 delta 并计数，终态/控制直通（突破容量保证顺序）。

    - `put_delta`：队列满时丢弃该帧并 `dropped += 1`，返回 False（不阻塞生产者）。
    - `put_terminal`：终态/控制帧永远入队（允许临时突破容量上限，绝不丢失），
      且与在队 delta 保持 FIFO 顺序——丢 delta 只丢中间态，不破坏终态到达顺序。
    """

    def __init__(self, capacity: int, on_drop: Any = None) -> None:
        self._items: deque[Any] = deque()
        self.capacity = capacity
        self.dropped = 0
        self._on_drop = on_drop

    def put_delta(self, item: Any) -> bool:
        if len(self._items) >= self.capacity:
            self.dropped += 1
            if self._on_drop is not None:
                try:
                    self._on_drop()
                except Exception:  # noqa: BLE001 —— 观测回调失败不得影响背压
                    pass
            return False
        self._items.append(item)
        return True

    def put_terminal(self, item: Any) -> None:
        self._items.append(item)

    def get(self) -> Optional[Any]:
        return self._items.popleft() if self._items else None

    def __len__(self) -> int:
        return len(self._items)


# ---- A3（F702 / G20）：durable 文本生命周期 -> session.next.text.* 帧映射 ----------
# 背景（面-B 事件链 A3，2026-11-25）：新核（Prokaryon）在 compat `/event` 上产 durable
# 文本事件 `part.text`（单条终态形）/ `part.text.started`·`part.text.delta`·
# `part.text.ended`（流式生命周期形）。adapter `_map_v1_event` 只翻译旧核 V1
# `message.part.updated`/`message.part.delta`，对 `part.text*` 走默认透传——Cherry
# `TYPE_MAPPERS` 只认 `session.next.text.*`，故 durable 文本在 UI 不可达（G20）。
# 本映射补最后一跳：durable 文本事件 -> `session.next.text.{started,delta,ended}`。
#
# 契约（event_envelope 1.1.0 x-lifecycle-invariants）：
#   - 同一 (message_id, part_id) 双形互斥：单条 `part.text` 形与生命周期形不得混发；
#   - ended 之后不得再追加该 part 的 delta；
#   - 生命周期间 delta 允许合并，ended.text 为全文快照（可回填丢帧）。
# 只产既有命名空间帧名（不私发未约定事件名）。DELTA 分类扩展属 A4，不在本类改：
# 本类只保证 started/ended（非 delta）走 `_DroppingQueue.put_terminal` 永不丢弃。
_DURABLE_TEXT_EVENT_TYPES: frozenset[str] = frozenset(
    {
        "part.text",
        "part.text.started",
        "part.text.delta",
        "part.text.ended",
    }
)


def _is_durable_text_event(event: Any) -> bool:
    """是否为新核 durable 文本事件（区别于 adapter 已映射的 session.next.text.*）。"""
    return isinstance(event, dict) and event.get("type") in _DURABLE_TEXT_EVENT_TYPES


def _durable_time_bounds(event: Any) -> tuple:
    """durable 事件 -> (start_ms, end_ms)。

    优先取事件顶层 ``appended_at_ms``（新核 compat 会补）；缺失时回退 ``data.time``
    的 ``start`` / ``end``（若 data 已带 time 直接沿用）。无可用值返回 ``None``（不伪造 0）。
    """
    if not isinstance(event, dict):
        return (None, None)
    top = event.get("appended_at_ms")
    if isinstance(top, (int, float)) and not isinstance(top, bool):
        return (top, top)
    data = event.get("data") if isinstance(event.get("data"), dict) else {}
    dtime = data.get("time") if isinstance(data.get("time"), dict) else {}
    start = dtime.get("start")
    end = dtime.get("end")
    start = start if isinstance(start, (int, float)) and not isinstance(start, bool) else None
    end = end if isinstance(end, (int, float)) and not isinstance(end, bool) else None
    return (start, end)


def _mk_time(start: Any = None, end: Any = None) -> Optional[dict]:
    """构造 ``data.time`` —— 仅纳入可用数值键；全无则返回 None（不写 time 键）。"""
    time_obj: dict = {}
    if isinstance(start, (int, float)) and not isinstance(start, bool):
        time_obj["start"] = start
    if isinstance(end, (int, float)) and not isinstance(end, bool):
        time_obj["end"] = end
    return time_obj or None


class _DurableTextMapper:
    """durable 文本事件 -> session.next.text.* 帧（幂等 + 双形互斥 + ended 携带全文）。

    - 幂等：同一 (message_id, part_id, seq|event_id[/index]) 重复投递不产重复帧；
      `ended` 后同 part 的 `delta` 一律丢弃。
    - 双形互斥：一个 part 先被判为「单条终态形」则忽略其后续生命周期事件；反之亦然，
      同一 part 只会产一种形态（不双发）。
    - 文本可达：`part.text`（单条终态形）按 started -> delta(全文) -> ended(全文) 产出。
      D5 渲染链（ChannelMessageHandler `text-delta` 累 currentBlockText；mapTextEnd 不带
      text）只从 delta 取文，无 delta 则单条终态文本在 UI 不可见；delta 承载全文使
      「可渲染文本」判据成立，ended 仍携带全文（delta 被丢时可回填）。
    """

    def __init__(self, max_parts: int = 4096) -> None:
        self._parts: dict = {}
        self._order: deque = deque()
        self._max_parts = max(1, int(max_parts))

    def _state(self, key: tuple) -> dict:
        state = self._parts.get(key)
        if state is None:
            state = {"form": None, "started": False, "ended": False,
                     "acc": [], "seen": set()}
            self._parts[key] = state
            self._order.append(key)
            while len(self._order) > self._max_parts:
                old = self._order.popleft()
                self._parts.pop(old, None)
        return state

    @staticmethod
    def _fields(event: dict) -> tuple:
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        sid = data.get("sessionID") or event.get("aggregate_id") or data.get("session_id")
        mid = data.get("message_id") or data.get("messageID")
        pid = data.get("part_id") or data.get("partID") or data.get("textID")
        text = data.get("text")
        seq = data.get("seq")
        if seq is None:
            seq = event.get("seq")
        eid = event.get("id") or event.get("event_id")
        index = data.get("index")
        return sid, mid, pid, text, seq, eid, index

    @staticmethod
    def _frame(kind: str, sid: Any, mid: Any, pid: Any,
               delta: Optional[str] = None, text: Optional[str] = None,
               time_obj: Optional[dict] = None) -> dict:
        if kind == "started":
            data = {"sessionID": sid, "textID": pid, "partID": pid,
                    "messageID": mid}
            ftype = "session.next.text.started"
        elif kind == "delta":
            chunk = delta or ""
            data = {"sessionID": sid, "delta": chunk, "text": chunk,
                    "partID": pid, "messageID": mid}
            ftype = "session.next.text.delta"
        else:
            data = {"sessionID": sid, "textID": pid, "partID": pid,
                    "text": text or "", "messageID": mid}
            ftype = "session.next.text.ended"
        if time_obj:
            data["time"] = dict(time_obj)
        return {"type": ftype, "data": data}

    def map(self, event: Any) -> list:
        if not _is_durable_text_event(event):
            return []
        etype = event.get("type")
        sid, mid, pid, text, seq, eid, index = self._fields(event)
        t_start, t_end = _durable_time_bounds(event)
        # 无 message_id / part_id：无法满足 (message_id, part_id) 幂等键——不臆造。
        # （`part.text.delta` 的 runner=None 合成旧形只有 {message_id, step, text}，非生产。）
        if not mid or not pid:
            return []
        key = (sid or "", mid, pid)
        state = self._state(key)
        idem = ("seq", seq) if seq is not None else (("id", eid) if eid else None)
        if etype == "part.text.delta" and index is not None:
            idem = (idem, ("idx", index)) if idem is not None else ("idx", index)
        if idem is not None:
            if idem in state["seen"]:
                return []
            state["seen"].add(idem)

        if etype == "part.text":
            if state["form"] is not None:
                return []
            state["form"] = "single"
            state["started"] = True
            state["ended"] = True
            full = text if isinstance(text, str) else ""
            state["acc"] = [full]
            single_time = _mk_time(t_start, t_end)
            frames = [self._frame("started", sid, mid, pid, time_obj=single_time)]
            if full:
                frames.append(self._frame("delta", sid, mid, pid, delta=full,
                                          time_obj=single_time))
            frames.append(self._frame("ended", sid, mid, pid, text=full,
                                      time_obj=single_time))
            return frames

        if state["form"] == "single":
            return []
        state["form"] = "lifecycle"

        if etype == "part.text.started":
            if state["started"]:
                return []
            state["started"] = True
            return [self._frame("started", sid, mid, pid,
                                time_obj=_mk_time(start=t_start))]
        if etype == "part.text.delta":
            if state["ended"]:
                return []
            frames = []
            if not state["started"]:
                state["started"] = True
                frames.append(self._frame("started", sid, mid, pid,
                                          time_obj=_mk_time(start=t_start)))
            chunk = text if isinstance(text, str) else ""
            state["acc"].append(chunk)
            frames.append(self._frame("delta", sid, mid, pid, delta=chunk,
                                      time_obj=_mk_time(start=t_start)))
            return frames
        # part.text.ended
        if state["ended"]:
            return []
        frames = []
        if not state["started"]:
            state["started"] = True
            frames.append(self._frame("started", sid, mid, pid,
                                      time_obj=_mk_time(start=t_start)))
        state["ended"] = True
        full = text if isinstance(text, str) and text else "".join(state["acc"])
        frames.append(self._frame("ended", sid, mid, pid, text=full,
                                  time_obj=_mk_time(end=t_end)))
        return frames


# ---- 思考（reasoning）durable 事件 -> session.next.reasoning.* 帧映射 ------------
# 背景：新核（Prokaryon）在 compat `/event` 上发 durable `part.reasoning`（单条终态形）/
# `part.reasoning.started`·`part.reasoning.delta`·`part.reasoning.ended`（生命周期形，
# 核 session/execution.py 仿 text 生命周期）。adapter `_map_v1_event` 只翻译旧核 V1
# `message.part.updated`/`message.part.delta`；Cherry `TYPE_MAPPERS` 只认
# `session.next.reasoning.*`，故 durable 思考在 UI 不可达。本映射补最后一跳。
#
# 冻结契约（与 `u0_kernel_adapter._map_reasoning_part` / `_map_part_delta` 逐字一致）：
#   - started data `{sessionID, reasoningID, messageID}`；
#   - delta   data `{sessionID, delta, messageID, partID}`；
#   - ended   data `{sessionID, reasoningID, text, messageID}`。
# 同 text mapper：幂等（(sid,mid,pid,seq|eid[/index]) 去重）+ 双形互斥 + ended 后不再
# 追加 delta；单条 `part.reasoning` 按 started -> delta(全文) -> ended(全文) 三帧。
_DURABLE_REASONING_EVENT_TYPES: frozenset[str] = frozenset(
    {
        "part.reasoning",
        "part.reasoning.started",
        "part.reasoning.delta",
        "part.reasoning.ended",
    }
)


def _is_durable_reasoning_event(event: Any) -> bool:
    """是否为新核 durable 思考事件（区别于 adapter 已映射的 session.next.reasoning.*）。"""
    return isinstance(event, dict) and event.get("type") in _DURABLE_REASONING_EVENT_TYPES


class _DurableReasoningMapper:
    """durable 思考事件 -> session.next.reasoning.* 帧（幂等 + 双形互斥 + ended 全文）。

    结构与 `_DurableTextMapper` 对称：单条 `part.reasoning` 与生命周期形同 part 只出其一。
    """

    def __init__(self, max_parts: int = 4096) -> None:
        self._parts: dict = {}
        self._order: deque = deque()
        self._max_parts = max(1, int(max_parts))

    def _state(self, key: tuple) -> dict:
        state = self._parts.get(key)
        if state is None:
            state = {"form": None, "started": False, "ended": False,
                     "acc": [], "seen": set()}
            self._parts[key] = state
            self._order.append(key)
            while len(self._order) > self._max_parts:
                old = self._order.popleft()
                self._parts.pop(old, None)
        return state

    @staticmethod
    def _fields(event: dict) -> tuple:
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        sid = data.get("sessionID") or event.get("aggregate_id") or data.get("session_id")
        mid = data.get("message_id") or data.get("messageID")
        pid = data.get("part_id") or data.get("partID") or data.get("reasoningID")
        text = data.get("text")
        seq = data.get("seq")
        if seq is None:
            seq = event.get("seq")
        eid = event.get("id") or event.get("event_id")
        index = data.get("index")
        return sid, mid, pid, text, seq, eid, index

    @staticmethod
    def _frame(kind: str, sid: Any, mid: Any, pid: Any,
               delta: Optional[str] = None, text: Optional[str] = None,
               time_obj: Optional[dict] = None) -> dict:
        if kind == "started":
            data = {"sessionID": sid, "reasoningID": pid, "messageID": mid}
            ftype = "session.next.reasoning.started"
        elif kind == "delta":
            data = {"sessionID": sid, "delta": delta or "", "messageID": mid,
                    "partID": pid}
            ftype = "session.next.reasoning.delta"
        else:
            data = {"sessionID": sid, "reasoningID": pid, "text": text or "",
                    "messageID": mid}
            ftype = "session.next.reasoning.ended"
        if time_obj:
            data["time"] = dict(time_obj)
        return {"type": ftype, "data": data}

    def map(self, event: Any) -> list:
        if not _is_durable_reasoning_event(event):
            return []
        etype = event.get("type")
        sid, mid, pid, text, seq, eid, index = self._fields(event)
        t_start, t_end = _durable_time_bounds(event)
        if not mid or not pid:
            return []
        key = (sid or "", mid, pid)
        state = self._state(key)
        idem = ("seq", seq) if seq is not None else (("id", eid) if eid else None)
        if etype == "part.reasoning.delta" and index is not None:
            idem = (idem, ("idx", index)) if idem is not None else ("idx", index)
        if idem is not None:
            if idem in state["seen"]:
                return []
            state["seen"].add(idem)

        if etype == "part.reasoning":
            if state["form"] is not None:
                return []
            state["form"] = "single"
            state["started"] = True
            state["ended"] = True
            full = text if isinstance(text, str) else ""
            state["acc"] = [full]
            single_time = _mk_time(t_start, t_end)
            frames = [self._frame("started", sid, mid, pid, time_obj=single_time)]
            if full:
                frames.append(self._frame("delta", sid, mid, pid, delta=full,
                                          time_obj=single_time))
            frames.append(self._frame("ended", sid, mid, pid, text=full,
                                      time_obj=single_time))
            return frames

        if state["form"] == "single":
            return []
        state["form"] = "lifecycle"

        if etype == "part.reasoning.started":
            if state["started"]:
                return []
            state["started"] = True
            return [self._frame("started", sid, mid, pid,
                                time_obj=_mk_time(start=t_start))]
        if etype == "part.reasoning.delta":
            if state["ended"]:
                return []
            frames = []
            if not state["started"]:
                state["started"] = True
                frames.append(self._frame("started", sid, mid, pid,
                                          time_obj=_mk_time(start=t_start)))
            chunk = text if isinstance(text, str) else ""
            state["acc"].append(chunk)
            frames.append(self._frame("delta", sid, mid, pid, delta=chunk,
                                      time_obj=_mk_time(start=t_start)))
            return frames
        # part.reasoning.ended
        if state["ended"]:
            return []
        frames = []
        if not state["started"]:
            state["started"] = True
            frames.append(self._frame("started", sid, mid, pid,
                                      time_obj=_mk_time(start=t_start)))
        state["ended"] = True
        full = text if isinstance(text, str) and text else "".join(state["acc"])
        frames.append(self._frame("ended", sid, mid, pid, text=full,
                                  time_obj=_mk_time(end=t_end)))
        return frames


# ---- W2-A（search capability）：durable 工具事件 -> session.next.tool.* 帧映射 -------
# 背景：核（Prokaryon）在 compat `/event` 上发 durable `tool.call`（data =
# `{message_id, tool_call_id, name, arguments}`，核 session/execution.py:1966-1972）与
# `tool.result`（data = `{message_id, tool_call_id, name, ok, content, error_code}`，
# :1999-2011）。adapter `_map_v1_event` 未命中任何分支 → 原样透传；Cherry
# `TYPE_MAPPERS` 只认 `session.next.tool.*`（EurekaAgentService.ts:785-800）⇒ GUI
# 实时看不到任何工具调用。本类补最后一跳。
#
# 契约（add-only）：
#   - 同一 (session, callID) 的重复 `tool.call`（SSE 重放）只发一次 called；重复终帧
#     只发一次（与 `_DurableTextMapper` 同风格的有界幂等集）；
#   - 被本类消费的事件由 `_stream_events` 跳过原样透传（不双帧）；
#   - 输入已是 `session.next.tool.*` 时原样返回（不重映射、不双发）；
#   - `arguments`（生产为 JSON 字符串）解析失败保留原文于 `input.raw`（不吞掉）。
_DURABLE_TOOL_EVENT_TYPES: frozenset[str] = frozenset({"tool.call", "tool.result"})
_MAPPED_TOOL_FRAME_TYPES: frozenset[str] = frozenset(
    {
        "session.next.tool.called",
        "session.next.tool.success",
        "session.next.tool.failed",
    }
)


class _DurableToolMapper:
    """durable 工具事件 -> session.next.tool.{called,success,failed}（幂等）。"""

    def __init__(self, max_calls: int = 4096) -> None:
        self._calls: dict = {}
        self._order: deque = deque()
        self._max_calls = max(1, int(max_calls))

    def _state(self, key: tuple) -> dict:
        state = self._calls.get(key)
        if state is None:
            state = {"called": False, "terminal": False, "tool": None,
                     "input": None}
            self._calls[key] = state
            self._order.append(key)
            while len(self._order) > self._max_calls:
                old = self._order.popleft()
                self._calls.pop(old, None)
        return state

    @staticmethod
    def _parse_input(arguments: Any) -> Any:
        """`arguments` -> dict（JSON 字符串解析；失败保留原文 `{"raw": ...}`）。"""
        if isinstance(arguments, str):
            try:
                parsed = json.loads(arguments)
            except (ValueError, TypeError):
                return {"raw": arguments}
            return parsed if isinstance(parsed, dict) else {"raw": arguments}
        if isinstance(arguments, dict):
            return arguments
        if arguments is None:
            return {}
        return {"raw": arguments}

    @staticmethod
    def _error_detail(content: Any) -> Any:
        if isinstance(content, dict):
            detail = content.get("detail") or content.get("error")
            if isinstance(detail, str) and detail:
                return detail
        return None

    def map(self, event: Any) -> list:
        if not isinstance(event, dict):
            return []
        etype = event.get("type")
        if etype in _MAPPED_TOOL_FRAME_TYPES:
            # 已映射帧：原样返回（调用方据此跳过原始透传，不双发）。
            return [event]
        if etype not in _DURABLE_TOOL_EVENT_TYPES:
            return []
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        sid = data.get("sessionID") or data.get("session_id") or event.get("aggregate_id")
        mid = data.get("message_id") or data.get("messageID")
        call_id = (data.get("tool_call_id") or data.get("callID")
                   or data.get("toolCallID"))
        name = data.get("name") or data.get("tool")
        # 无 call_id：无法满足 (session, callID) 幂等键——不臆造。
        if not (isinstance(call_id, str) and call_id):
            return []
        state = self._state((sid or "", call_id))
        tool = name or state.get("tool")
        t_start, t_end = _durable_time_bounds(event)
        if etype == "tool.call":
            if state["called"]:
                return []
            state["called"] = True
            state["tool"] = tool
            parsed_input = self._parse_input(data.get("arguments"))
            state["input"] = parsed_input
            called_data = {
                "sessionID": sid,
                "callID": call_id,
                "tool": tool,
                "input": parsed_input,
                "messageID": mid,
                "partID": call_id,
            }
            called_time = _mk_time(start=t_start)
            if called_time:
                called_data["time"] = called_time
            return [{
                "type": "session.next.tool.called",
                "data": called_data,
            }]
        # tool.result
        if state["terminal"]:
            return []
        state["terminal"] = True
        content = data.get("content")
        ok = data.get("ok")
        error_code = data.get("error_code")
        # 契约 4：success/failed 按 (session, callID) 关联此前 called 的 input；
        # 未见 called 则不臆造 input。
        linked_input = state.get("input") if state["called"] else None
        result_time = _mk_time(end=t_end)
        # V1 复核 B3：仅当 `ok is True` 才 success。`ok` 缺失 / None / 非 bool-true
        # （含字符串 "true"）一律 failed——契约放宽后不得静默吞错。error 取值顺序：
        # error_code -> content.detail(/error) -> "tool_result_not_ok"。
        if ok is not True:
            error = error_code or self._error_detail(content) or "tool_result_not_ok"
            failed_data = {
                "sessionID": sid,
                "callID": call_id,
                "tool": tool,
                "error": error,
                "result": content if content is not None else {},
                "messageID": mid,
                "partID": call_id,
            }
            if linked_input is not None:
                failed_data["input"] = linked_input
            if result_time:
                failed_data["time"] = result_time
            return [{
                "type": "session.next.tool.failed",
                "data": failed_data,
            }]
        success: dict = {
            "sessionID": sid,
            "callID": call_id,
            "tool": tool,
            "result": content if content is not None else {},
            "messageID": mid,
            "partID": call_id,
        }
        if linked_input is not None:
            success["input"] = linked_input
        if result_time:
            success["time"] = result_time
        # error_code=None 时不得出现在 success 帧（仅非 None 才条件透传）。
        if error_code is not None:
            success["error_code"] = error_code
        return [{"type": "session.next.tool.success", "data": success}]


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

# ---- B1 桥接 worker 饥饿修复（2026-12-04，变更档 ---
# 20261204_模块0_Eureka会话假死桥接线程饥饿修复.md） -------------------------------
# 单点定义见 u0_capacity_params.py；模块级接入值（测试可 patch，同 BRIDGE_MAX_WORKERS 惯例）。
# status/active 专用并发上限（0 = 关闭 = 旧行为）；status/active 有界失败上限（秒；<=0 = 不设界）。
BRIDGE_SESSION_STATUS_MAX_CONCURRENCY: int = _capacity.BRIDGE_SESSION_STATUS_MAX_CONCURRENCY
BRIDGE_SESSION_STATUS_TIMEOUT_S: float = _capacity.BRIDGE_SESSION_STATUS_TIMEOUT_S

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

# ---- f37 W7 D1：桥↔核 SSE 帧活性看门窗口（2026-10-29，变更档 ---------------
# 20261029_模块0_F37事件活性与健康判定修复.md §2.1/§2.5）
#
# 底噪与算式（出处可复算，不得凭直觉改）：
#   · 正常回合 21–25s 完成 —— test_reports/f37/w7/shared/bounded_real_turn.json
#     （内核 message time.completed 落在 21–25s）；
#   · 活跃期最大合法帧间隔 1.24s —— test_reports/f37/w7/shared/sse_compare.json
#     （25.57s → 26.81s 突发内最大间隔）。
#   ⇒ 合法静默底噪取 25s（正常回合最长合法静默）× 安全系数 1.2 = 30.0s。
#   ⇒ 检测延迟 = N + 一个检查周期（SSE_CLIENT_CHECK_INTERVAL_MS 默认 15s）= 30–45s，
#     远小于现场 120s 兜底硬墙（D2）。
#   `<= 0` 视为关闭（回退旧行为：静默只写心跳、不重连）。
#   失效条件：内核引入 >30s 的**合法**单帧静默（如超长单工具调用且无中途事件）
#   → 按新实测重标定（改此常量并同步本注释算式）。
B7_SSE_FRAME_STALL_S: float = _env_float("EUREKA_B7_SSE_FRAME_STALL_S", 30.0)

# ---- f37 W7 D3：healthz.b7 陈旧判定阈值（status.json mtime 距现在，秒） ------
# 20261029_模块0_F37事件活性与健康判定修复.md §2.3。
# 底噪：worker heartbeat 默认 1000ms（b7_worker.DEFAULT_HEARTBEAT_MS）；单趟 trip
# 最坏 5s（b7_protocol.TRIP_DEADLINE_S）期间不写心跳 ⇒ 5 × heartbeat = 5s 会在
# 满长 trip 期间假阳性。故取 max(5 × 1.0s, 8.0s) = 8.0s（5s deadline + 3 个心跳余量）。
# 失效条件：heartbeat / trip deadline 改变 → 按同式重算。
B7_STATUS_STALE_S: float = max(5 * 1.0, 8.0)

# ---- f37 W7 D2：桥侧有界回合完成轮询（仅兜底，不替代事件路径） ----------------
# 20261029_模块0_F37事件活性与健康判定修复.md §2.2。
# 底噪：B7 worker heartbeat 1000ms ⇒ 轮询间隔 1× = 1.0s；deadline = 现场硬墙上限 120s
# （超过即停，不无限轮询）。开关 EUREKA_B7_PROMPT_POLL=0 整体关闭。
_B7_PROMPT_POLL_INTERVAL_S: float = 1.0
_B7_PROMPT_POLL_DEADLINE_S: float = 120.0
B7_PROMPT_POLL_ENABLED: bool = _env_int("EUREKA_B7_PROMPT_POLL", 1) != 0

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


# f35（2026-11-09）：受限 U6 信号注入白名单——只允许 F34-E 根起搏事件
# （notification + payload.kind=root_pacing）经内部路由注入渲染层；四枚举与
# u6_human_signal_gateway 契约保持一致（此处只做注入侧最小校验，不复制网关语义）。
_U6_SIGNAL_TYPES: frozenset[str] = frozenset(
    {"question_card", "awaiting_human", "notification", "governance_status"}
)
U6_SIGNAL_INJECT_WHITELIST_KIND = "root_pacing"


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
    """将 U0 异常映射为 HTTP 状态码（4xx/5xx）。

    F701 R13.5 P2：strict backend（prokaryon）的 reply 能力缺失走 **501 Not Implemented**
    语义化 5xx（异常带 `error_code="EUREKA_CAPABILITY_MISSING"`）；其余既有映射逐字不变
    （普通 PermissionReplyError/QuestionReplyError 仍 502）。
    """
    if isinstance(exc, ValueError):
        return 400
    if getattr(exc, "error_code", None) == "EUREKA_CAPABILITY_MISSING":
        return 501
    # f37 W1-C6（2026-11-19）：上游 501 兜底。U0 适配层非 2xx 时附 `http_status`；
    # 显式 501（能力缺失）不得退回通用 502 分支。非 501 状态保持既有映射不变。
    if getattr(exc, "http_status", None) == 501:
        return 501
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
    # f37 W1-C6（2026-11-19，add-only）：上游 HTTP 状态 + 重试语义提示。
    # 仅当异常携带 `http_status` 时添加 `error.status`；`retryable` 只对
    # 501/502/504 给出（501 能力缺失不可重试，502/504 网关/超时可重试）。
    # 旧消费方只读 name/message/code，新增字段不改变既有判定。
    http_status = getattr(exc, "http_status", None)
    if isinstance(http_status, int) and not isinstance(http_status, bool):
        error["status"] = int(http_status)
        if int(http_status) in (501, 502, 504):
            error["retryable"] = int(http_status) != 501
    return {"error": error}


def f34_guard_healthz_block() -> dict:
    """`/healthz.f34_guard` 只读块（wave-6；add-only）。

    f34-E 守卫是 eureka 无响应仲裁/根起搏的唯一执行者；其「静默死亡」在事故中
    长期不可见。本块只读 pidfile/heartbeat（不联网、不 import 守卫运行体），
    暴露 present/alive/fresh/state，供运维与客户端健康面判断守卫是否在岗。
    异常绝不使 healthz 变 5xx（N1 = 桥自身死活）。
    """
    try:
        try:
            from . import guardian_config as _gc
            from . import f34_hang_guard as _f34
        except ImportError:  # pragma: no cover - 非包导入兜底
            import guardian_config as _gc  # type: ignore
            import f34_hang_guard as _f34  # type: ignore
        env = os.environ
        if _gc.isolation_mode(env) == "full":
            return {"enabled": False,
                    "reason": "full_isolation_owned_by_start_dev"}
        paths = _gc.f34_paths(env)
        pidfile = _f34.read_json(paths.get("pidfile", "")) or {}
        pid = pidfile.get("pid")
        alive = bool(pid and _f34.pid_alive(pid))
        heartbeat = _f34.read_json(paths.get("heartbeat", "")) or {}
        as_of = heartbeat.get("asOfMs")
        try:
            tick = int(heartbeat.get("tickMs") or 5000)
            factor = int(heartbeat.get("staleFactor") or 3)
        except (TypeError, ValueError):
            tick, factor = 5000, 3
        now = int(time.time() * 1000)
        age = (now - int(as_of)) if isinstance(as_of, (int, float)) else None
        fresh = bool(
            alive and age is not None and 0 <= age <= tick * factor
            and str(heartbeat.get("state") or "") != "stopped")
        return {
            "enabled": True,
            "present": bool(pidfile),
            "alive": alive,
            "fresh": fresh,
            "state": "running" if fresh else ("degraded" if alive else "absent"),
            "pid": pid,
            "heartbeatAgeMs": age,
            "heartbeatLimitMs": tick * factor,
        }
    except Exception as exc:  # noqa: BLE001 —— 观测面异常绝不打断 healthz
        return {"enabled": False, "observing": False,
                "reason": f"{type(exc).__name__}: {exc}"[:200]}


def comm_healthz_block(kernel_channel=None) -> dict:
    """`/healthz.comm` 只读块（模块17 §八#6；add-only）。

    `comm` 数据源 = `comm_health.healthz_block()`（**纯缓存读**——绝不触发同步探测，
    满足 §二 A2：观测通道不得与被观测通道重合）。返回
    ``{threshold_version, asOfMs, channels:{channel_id: 信号}}``。

    边界（承重）：
    - 桥**只重连核、不杀核**；本块仅暴露各进程间通道的旁路健康信号供消费方判断；
    - 观测面异常**绝不**使 healthz 变 5xx（N1 = 桥自身死活）；
    - `kernelChannel` 仍保持 up/down/unknown，语义不变（本块为额外通道视图）。
    """
    now_ms = int(time.time() * 1000)
    status = None
    if isinstance(kernel_channel, dict):
        status = kernel_channel.get("status")

    def _fill(base: dict) -> dict:
        # 不覆盖真实采样：channels 已有 bridge_to_kernel（真实上报/采样器）时原样保留。
        # 无真实采样时只给显式 unknown（不伪造 healthy/slow，更不冒称 disconnected_confirmed），
        # 避免与顶层 kernelChannel 形成「down vs slow」等词表矛盾（B ③-C7）。
        channels = dict(base.get("channels") or {})
        if "bridge_to_kernel" not in channels and isinstance(status, str) and status:
            channels["bridge_to_kernel"] = {
                "channel_id": "bridge_to_kernel",
                "state": "unknown",
                "reason": "kernel_channel:%s;unwired" % status,
                "sampled_at_ms": None,
                "threshold_version": base.get("threshold_version"),
                "kernel_channel": status,
            }
            transport = base.get("transport_health")
            if isinstance(transport, dict):
                tcopy = dict(transport)
                tchannels = dict(tcopy.get("channels") or {})
                tchannels.setdefault("bridge_to_kernel", "abnormal")
                tcopy["channels"] = tchannels
                base["transport_health"] = tcopy
        base["channels"] = channels
        return base

    try:
        try:
            from . import comm_health as _comm_health
        except ImportError:  # pragma: no cover - 非包导入兜底
            import comm_health as _comm_health  # type: ignore
    except Exception as exc:  # noqa: BLE001 —— 导入失败退化为最小块，不 5xx
        return _fill({
            "threshold_version": None,
            "asOfMs": now_ms,
            "channels": {},
            "reason": f"import_unavailable:{type(exc).__name__}",
        })
    try:
        return _fill(dict(_comm_health.healthz_block()))
    except Exception as exc:  # noqa: BLE001 —— 观测面异常绝不打断 healthz
        return _fill({
            "threshold_version": None,
            "asOfMs": now_ms,
            "channels": {},
            "error": f"{type(exc).__name__}: {str(exc)[:200]}",
        })


# ---- T1（2026-12-16）：桥进程 bridge_to_kernel 真实传输采样（方案 A） -----------
_BRIDGE_TRANSPORT_SAMPLER_LOCK = threading.Lock()
_BRIDGE_TRANSPORT_SAMPLER_STOP: Optional[threading.Event] = None
_BRIDGE_TRANSPORT_SAMPLER_THREAD: Optional[threading.Thread] = None
# 瞬态 hold 冷却窗（桥侧常量，不改 comm_health 阈值）：hold 后该窗内不再吸收失败。
BRIDGE_TRANSPORT_HOLD_COOLDOWN_S: float = _env_float(
    "EUREKA_BRIDGE_TRANSPORT_HOLD_COOLDOWN_S", 15.0
)
BRIDGE_TRANSPORT_HOLD_COOLDOWN_INTERVALS: float = 3.0


def _bridge_connection_refused(exc: BaseException) -> bool:
    seen: set[int] = set()
    cur: Optional[BaseException] = exc
    while cur is not None and id(cur) not in seen:
        seen.add(id(cur))
        if isinstance(cur, ConnectionRefusedError):
            return True
        text = str(cur).lower()
        if (
            "connection refused" in text
            or "10061" in text
            or "actively refused" in text
            or "积极拒绝" in text
        ):
            return True
        cur = (
            getattr(cur, "reason", None)
            or getattr(cur, "__cause__", None)
            or getattr(cur, "__context__", None)
        )
        if not isinstance(cur, BaseException):
            cur = None
    return False


def make_bridge_kernel_transport_sampler(
    *,
    timeout_s: Optional[float] = None,
    base_url_getter: Optional[Any] = None,
):
    """构造桥进程 `bridge_to_kernel` 真实旁路采样器（短超时、无子进程/无窗口）。

    往返探针：`GET <kernelBase>/healthz`，404/405 回退
    `GET <kernelBase>/session/status?busy_only=1`。成功返回真实 RTT；超时/网络异常
    返回不可观测（rtt None，绝不判死）；明确连接拒绝带 refusal 但不提供 peer_alive
    死亡证据（comm_health 不会升级为 dead / disconnected_confirmed）。
    """
    try:
        from . import comm_health as _comm_health
    except ImportError:  # pragma: no cover - 非包导入兜底
        import comm_health as _comm_health  # type: ignore

    def _sampler():
        if timeout_s is not None:
            timeout = max(0.05, float(timeout_s))
        else:
            timeout = max(0.05, _env_float(
                "EUREKA_BRIDGE_TRANSPORT_PROBE_TIMEOUT_S", 1.0
            ))
        if base_url_getter is not None:
            base = str(base_url_getter() or "").rstrip("/")
        else:
            active = getattr(_kernel_cfg, "_active_base_url", None)
            if callable(active):
                try:
                    base = str(active() or "").rstrip("/")
                except Exception:  # noqa: BLE001 —— 观测面异常不升级
                    base = ""
            else:
                base = str(getattr(_kernel_cfg, "KERNEL_BASE_URL", "") or "").rstrip("/")
            if not base:
                base = str(getattr(_kernel_cfg, "KERNEL_BASE_URL", "") or "").rstrip("/")
        if not base:
            return _comm_health.SampleResult(
                ok=False, rtt_ms=None, error="kernel_base_url_unavailable"
            )

        def _probe(path: str):
            opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
            req = urllib.request.Request(base + path, method="GET")
            started = time.monotonic()
            try:
                with opener.open(req, timeout=timeout) as resp:
                    status = int(getattr(resp, "status", 0) or 0)
                    resp.read(65536)
                    rtt_ms = (time.monotonic() - started) * 1000.0
                    return ("response", rtt_ms, None, status)
            except urllib.error.HTTPError as exc:
                rtt_ms = (time.monotonic() - started) * 1000.0
                status = int(getattr(exc, "code", 0) or 0)
                try:
                    exc.read(65536)
                except Exception as read_exc:  # noqa: BLE001 —— 响应未完整到达
                    return ("error", rtt_ms, read_exc, None)
                finally:
                    try:
                        exc.close()
                    except Exception:  # noqa: BLE001
                        pass
                return ("response", rtt_ms, None, status)
            except Exception as exc:  # noqa: BLE001 —— 观测异常不升级为请求/动作
                rtt_ms = (time.monotonic() - started) * 1000.0
                return ("error", rtt_ms, exc, None)

        kind, rtt_ms, detail, status = _probe("/healthz")
        if kind == "response" and status in (404, 405):
            kind, rtt_ms, detail, status = _probe("/session/status?busy_only=1")
        if kind == "response":
            return _comm_health.SampleResult(ok=True, rtt_ms=rtt_ms)
        exc = detail
        if isinstance(exc, (TimeoutError, socket.timeout)) or (
            isinstance(exc, urllib.error.URLError)
            and isinstance(getattr(exc, "reason", None), (TimeoutError, socket.timeout))
        ):
            return _comm_health.SampleResult(
                ok=False, rtt_ms=None, error=f"timeout:{type(exc).__name__}"
            )
        if isinstance(exc, BaseException) and _bridge_connection_refused(exc):
            return _comm_health.SampleResult(
                ok=False,
                refusal=True,
                rtt_ms=rtt_ms,
                peer_alive=None,
                error=str(exc)[:200],
            )
        return _comm_health.SampleResult(
            ok=False,
            rtt_ms=None,
            error=f"probe_error:{type(exc).__name__}",
        )

    return _sampler


def _wrap_bridge_transport_transient_hold(
    sampler: Any,
    *,
    hold_s: float,
    cooldown_s: Optional[float] = None,
    clock: Optional[Any] = None,
) -> Any:
    """有界瞬态保持包装：仅吸收冷却窗外的单个孤立失败。

    comm_health 契约/阈值不变：单次 timeout/网络失败若紧跟在上次真实成功之后（且上次
    成功后的有界 hold 窗内、且不在冷却窗内），复用该次成功结果一次以避免 1 间隔
    abnormal 脉冲；hold 后进入冷却窗（默认 max(3*interval, 15s)，env 可覆盖），窗内
    失败/连续第 2 次失败/交替失败立即返回真实 failure/unobservable/refusal；成功只更新
    真实成功样本，**不重置冷却窗**。不吞持续不可达，不伪造持续 healthy。
    """
    try:
        from . import comm_health as _comm_health
    except ImportError:  # pragma: no cover - 非包导入兜底
        import comm_health as _comm_health  # type: ignore
    clock_fn = clock or time.monotonic
    lock = threading.Lock()
    cooldown_limit_s = (
        max(0.0, float(BRIDGE_TRANSPORT_HOLD_COOLDOWN_S))
        if cooldown_s is None
        else max(0.0, float(cooldown_s))
    )
    state = {
        "last_ok_rtt": None,
        "last_ok_t": None,
        "failure_since_ok": False,
        "cooldown_until_t": None,
    }
    limit_s = max(0.0, float(hold_s))

    def _wrapped():
        result = sampler()
        now = clock_fn()
        with lock:
            if isinstance(result, _comm_health.SampleResult) and result.ok:
                state["last_ok_rtt"] = result.rtt_ms
                state["last_ok_t"] = now
                state["failure_since_ok"] = False
                return result
            if not isinstance(result, _comm_health.SampleResult):
                return result
            cooldown_active = (
                state["cooldown_until_t"] is not None
                and now < state["cooldown_until_t"]
            )
            if (
                not cooldown_active
                and not state["failure_since_ok"]
                and state["last_ok_t"] is not None
                and now - state["last_ok_t"] <= limit_s
            ):
                state["failure_since_ok"] = True
                state["cooldown_until_t"] = now + cooldown_limit_s
                return _comm_health.SampleResult(ok=True, rtt_ms=state["last_ok_rtt"])
            state["failure_since_ok"] = True
            return result

    if getattr(sampler, "_comm_health_stub", False):
        _wrapped._comm_health_stub = True  # type: ignore[attr-defined]
    return _wrapped


def start_bridge_transport_sampler(
    *,
    sampler: Optional[Any] = None,
    interval_ms: Optional[int] = None,
) -> threading.Thread:
    """接线并启动桥自有节奏采样线程（daemon；healthz 读面不触发）。"""
    global _BRIDGE_TRANSPORT_SAMPLER_STOP, _BRIDGE_TRANSPORT_SAMPLER_THREAD
    try:
        from . import comm_health as _comm_health
    except ImportError:  # pragma: no cover - 非包导入兜底
        import comm_health as _comm_health  # type: ignore
    raw_fn = sampler or make_bridge_kernel_transport_sampler()
    with _BRIDGE_TRANSPORT_SAMPLER_LOCK:
        if (
            _BRIDGE_TRANSPORT_SAMPLER_THREAD is not None
            and _BRIDGE_TRANSPORT_SAMPLER_THREAD.is_alive()
        ):
            return _BRIDGE_TRANSPORT_SAMPLER_THREAD
        raw_interval = (
            int(interval_ms)
            if interval_ms is not None
            else int(_comm_health.collect_interval_ms())
        )
        interval_s = max(0.01, raw_interval / 1000.0)
        probe_timeout_s = max(
            0.05, _env_float("EUREKA_BRIDGE_TRANSPORT_PROBE_TIMEOUT_S", 1.0)
        )
        hold_s = max(interval_s * 2.0, interval_s + probe_timeout_s) + 0.5
        hold_cooldown_s = max(
            interval_s * BRIDGE_TRANSPORT_HOLD_COOLDOWN_INTERVALS,
            BRIDGE_TRANSPORT_HOLD_COOLDOWN_S,
        )
        fn = _wrap_bridge_transport_transient_hold(
            raw_fn, hold_s=hold_s, cooldown_s=hold_cooldown_s
        )
        _comm_health.wire_samplers({"bridge_to_kernel": fn})
        stop_event = threading.Event()

        def _loop() -> None:
            while not stop_event.is_set():
                try:
                    _comm_health.collect_once()
                except Exception as exc:  # noqa: BLE001 —— 观测线程不得死亡
                    logger.warning(
                        "[WARN] 桥→核传输采样 collect_once 异常（继续）: %s: %s",
                        type(exc).__name__, exc,
                    )
                if stop_event.wait(interval_s):
                    break

        thread = threading.Thread(
            target=_loop, name="eureka-bridge-comm-sampler", daemon=True
        )
        _BRIDGE_TRANSPORT_SAMPLER_STOP = stop_event
        _BRIDGE_TRANSPORT_SAMPLER_THREAD = thread
        thread.start()
        return thread


def stop_bridge_transport_sampler(*, timeout_s: Optional[float] = None) -> bool:
    """停止并 join 采样线程；返回是否已完全停止。"""
    global _BRIDGE_TRANSPORT_SAMPLER_STOP, _BRIDGE_TRANSPORT_SAMPLER_THREAD
    with _BRIDGE_TRANSPORT_SAMPLER_LOCK:
        thread = _BRIDGE_TRANSPORT_SAMPLER_THREAD
        stop_event = _BRIDGE_TRANSPORT_SAMPLER_STOP
    if stop_event is not None:
        stop_event.set()
    if (
        thread is not None
        and thread.is_alive()
        and thread is not threading.current_thread()
    ):
        wait_s = 2.0 if timeout_s is None else max(0.0, float(timeout_s))
        thread.join(timeout=wait_s)
    stopped = thread is None or not thread.is_alive()
    if stopped:
        with _BRIDGE_TRANSPORT_SAMPLER_LOCK:
            if _BRIDGE_TRANSPORT_SAMPLER_THREAD is thread:
                _BRIDGE_TRANSPORT_SAMPLER_THREAD = None
                _BRIDGE_TRANSPORT_SAMPLER_STOP = None
    return stopped


KERNEL_CHANNEL_STALE_MS: int = 60_000


def effective_kernel_channel_block(channel, kernel_backend, now_ms=None) -> dict:
    """healthz 核通道读侧一致性护栏（兜底；不改底层 `KERNEL_CHANNEL_STATE`）。

    规则（2026-12-15；V5 复核回修 down+backend-up 矛盾护栏）：
    - `kernel_backend.health is False` 或 `state == "down"` 而 channel 仍 up
      ⇒ 有效状态 down（来源 `healthz_guard:kernel_backend_down`）；
    - channel down 但 `kernel_backend.health is True` 且 `state == "up"`
      ⇒ 降级 unknown（来源 `healthz_guard:channel_down_backend_up`）——
      杜绝同一载荷 `kernelChannel=down` + `kernel_backend up/health=true` 自相矛盾；
    - channel up 但 checkedAtMs 缺失/龄期 > `KERNEL_CHANNEL_STALE_MS`（60s），
      且无后端健康佐证（`kernel_backend.health is not True`）⇒ 降级 unknown
      （来源 `healthz_guard:channel_stale_without_backend_evidence`）；
    - raw=unknown 时保持 unknown（即使 `kernel_backend.health is True/state=up`
      也不伪造 up/down；来源 `kernel_channel`）——超时等观测盲区如实呈现；
    - 其余保持 channel 原状态（来源 `kernel_channel`）；取值域仍 up|down|unknown。
    纯读、不发起任何探测（R-2）；异常输入容错（非 dict / 非法字段 ⇒ 安全默认）。
    """
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    ch = channel if isinstance(channel, dict) else {}
    kb = kernel_backend if isinstance(kernel_backend, dict) else {}
    status = ch.get("status")
    if status not in ("up", "down", "unknown"):
        status = "unknown"
    checked_at = ch.get("checkedAtMs", 0)
    if isinstance(checked_at, bool) or not isinstance(checked_at, int) or checked_at < 0:
        checked_at = 0
    age_ms = (now_ms - checked_at) if checked_at > 0 else None
    source = "kernel_channel"
    kb_health = kb.get("health")
    if status == "up":
        if kb_health is False or kb.get("state") == "down":
            status = "down"
            source = "healthz_guard:kernel_backend_down"
        elif (age_ms is None or age_ms > KERNEL_CHANNEL_STALE_MS) and kb_health is not True:
            status = "unknown"
            source = "healthz_guard:channel_stale_without_backend_evidence"
    elif status == "down":
        if kb_health is True and kb.get("state") == "up":
            status = "unknown"
            source = "healthz_guard:channel_down_backend_up"
    return {
        "status": status,
        "checkedAtMs": checked_at,
        "ageMs": age_ms,
        "source": source,
    }


# ---- 2026-12-16 P1：`/healthz.readiness`（add-only；纯缓存读） ----------------------
# liveness 契约不变（healthz 恒 200）；readiness 只聚合既有诊断块字段，不采样/不探测。
READINESS_VERSION: str = "bridge-readiness/1"
READINESS_LOOP_LAG_DEGRADED_MS: float = _env_float(
    "EUREKA_BRIDGE_READINESS_LOOP_LAG_DEGRADED_MS", 200.0)
READINESS_LOOP_LAG_UNREADY_MS: float = _env_float(
    "EUREKA_BRIDGE_READINESS_LOOP_LAG_UNREADY_MS", 1000.0)
READINESS_QUEUE_DEPTH_DEGRADED: int = _env_int(
    "EUREKA_BRIDGE_READINESS_QUEUE_DEPTH_DEGRADED", 8)
READINESS_QUEUE_DEPTH_UNREADY: int = max(
    READINESS_QUEUE_DEPTH_DEGRADED,
    _env_int("EUREKA_BRIDGE_READINESS_QUEUE_DEPTH_UNREADY", 32),
)


def _readiness_number(value: Any) -> Optional[float]:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    try:
        out = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    return out if out == out else None


def build_readiness_block(payload: Any, now_ms: Optional[int] = None) -> dict:
    """基于 `/healthz` 既有诊断块聚合 readiness（add-only；**纯缓存读**）。

    - 绝不触发采样 / 探测 / 锁等待；只读已组装的 `kernelChannel` / `comm` /
      `bridgeCounters` / `build` 字段；
    - `ready` 语义：核通道可用（`up`，或 `unknown` 但 `comm.bridge_to_kernel`
      有真实 healthy sample —— 空闲 60s stale→unknown 不误判）；loop lag / 队列 /
      池饱和 / 构建漂移只降级不抹杀 liveness；
    - 状态机：任一 unready 原因 → `unready`；否则任一 degraded → `degraded`；
      否则 `ready`。
    """
    if now_ms is None:
        now_ms = int(time.time() * 1000)
    p = payload if isinstance(payload, dict) else {}
    unready: list = []
    degraded: list = []

    kernel_status = p.get("kernelChannel")
    if kernel_status not in ("up", "down", "unknown"):
        kernel_status = "unknown"
    kernel_source = p.get("kernelChannelSource")
    if not isinstance(kernel_source, str):
        kernel_source = None
    comm = p.get("comm") if isinstance(p.get("comm"), dict) else {}
    channels = comm.get("channels") if isinstance(comm.get("channels"), dict) else {}
    b2k = channels.get("bridge_to_kernel") if isinstance(
        channels.get("bridge_to_kernel"), dict) else {}
    comm_state = b2k.get("state") if isinstance(b2k.get("state"), str) else None
    sampled_at_ms = b2k.get("sampled_at_ms")
    comm_sampled = (
        isinstance(sampled_at_ms, (int, float))
        and not isinstance(sampled_at_ms, bool)
    )
    comm_healthy_sample = bool(comm_state == "healthy" and comm_sampled)

    if kernel_status == "down":
        unready.append("kernel_channel_down")
    elif kernel_status == "unknown":
        if not comm_healthy_sample:
            if kernel_source and "stale" in kernel_source:
                unready.append("kernel_channel_stale")
            else:
                unready.append("kernel_channel_unavailable")
    if comm_state == "dead":
        unready.append("comm_bridge_to_kernel_dead")

    counters = p.get("bridgeCounters") if isinstance(p.get("bridgeCounters"), dict) else {}
    queue_profile = counters.get("queueProfile") if isinstance(
        counters.get("queueProfile"), dict) else {}
    lag_p95 = _readiness_number(queue_profile.get("loopLagP95Ms"))
    lag_p50 = _readiness_number(queue_profile.get("loopLagP50Ms"))
    if lag_p95 is not None:
        if lag_p95 >= READINESS_LOOP_LAG_UNREADY_MS:
            unready.append("loop_lag_p95_critical")
        elif lag_p95 >= READINESS_LOOP_LAG_DEGRADED_MS:
            degraded.append("loop_lag_p95_high")

    queue_depth = _readiness_number(counters.get("queueDepth"))
    if queue_depth is not None:
        if queue_depth >= READINESS_QUEUE_DEPTH_UNREADY:
            unready.append("queue_backlog_critical")
        elif queue_depth >= READINESS_QUEUE_DEPTH_DEGRADED:
            degraded.append("queue_backlog")
    worker_busy = _readiness_number(counters.get("workerBusy"))
    worker_cap = _readiness_number(counters.get("workerCapacity"))
    if worker_cap is not None and worker_cap > 0 and worker_busy is not None \
            and worker_busy >= worker_cap:
        degraded.append("worker_saturated")
    sse_busy = _readiness_number(counters.get("sseClientBusy"))
    sse_cap = _readiness_number(counters.get("sseClientCapacity"))
    if sse_cap is not None and sse_cap > 0 and sse_busy is not None \
            and sse_busy >= sse_cap:
        degraded.append("sse_saturated")

    build = p.get("build") if isinstance(p.get("build"), dict) else {}
    build_stale = build.get("stale") is True
    if build_stale:
        degraded.append("build_stale")

    reasons = list(dict.fromkeys(unready + degraded))
    if unready:
        state = "unready"
    elif degraded:
        state = "degraded"
    else:
        state = "ready"
    return {
        "ready": state == "ready",
        "state": state,
        "reasons": reasons,
        "asOfMs": now_ms,
        "thresholdVersion": READINESS_VERSION,
        "signals": {
            "kernelChannel": kernel_status,
            "kernelChannelSource": kernel_source,
            "commBridgeToKernelState": comm_state,
            "commBridgeToKernelSampledAtMs": int(sampled_at_ms) if comm_sampled else None,
            "commBridgeToKernelHealthySample": comm_healthy_sample,
            "loopLagP95Ms": lag_p95,
            "loopLagP50Ms": lag_p50,
            "queueDepth": queue_depth,
            "workerBusy": worker_busy,
            "workerCapacity": worker_cap,
            "sseClientBusy": sse_busy,
            "sseClientCapacity": sse_cap,
            "buildStale": build_stale,
        },
    }


def kernel_backend_healthz_block() -> dict:
    """`/healthz.kernel_backend` 读回块（F701 R13.5 P2；add-only）。

    数据源 = `u0_kernel_adapter.kernel_backend_info(cached_only=True)`（{backend,
    base_url, source, health, strict, state}）。观测面异常**不得**打断 healthz
    （N1 = 桥自身死活）：异常时返回最小 fail-closed 块并带 `error` 诊断字段。

    R-2（2026-12-05，B1 独立复核）：healthz 路径**绝不**同步探测核——`cached_only=True`
    保证只读身份/健康缓存、不发起 `/healthz` / `/api/health` 网络探测；缓存缺失/过期
    时 `state="unknown"`（不 5xx）。此前（同函数）以缺省 `kernel_backend_info()`
    在「核挂起 + 探测缓存过期」时最坏会阻塞约 `_BACKEND_HEALTH_PROBE_TIMEOUT_S`（≈5s）。
    """
    try:
        return dict(_kernel_cfg.kernel_backend_info(cached_only=True))
    except Exception as exc:  # noqa: BLE001 —— 观测块异常不得升级 healthz 为 5xx
        return {
            "backend": "unknown",
            "base_url": "",
            "source": "absent",
            "health": None,
            "strict": False,
            "state": "unknown",
            "error": f"{type(exc).__name__}: {exc}"[:200],
        }


def kernel_timing_healthz_block() -> dict:
    """`/healthz.kernel_timing` 读回块（A_main_kernel；add-only；异常不打断 healthz）。"""
    try:
        return dict(_kernel_cfg.kernel_timing_snapshot())
    except Exception as exc:  # noqa: BLE001 —— 同上
        return {"metric": "A_main_kernel", "last": None, "count": 0, "sumMs": 0.0,
                "error": f"{type(exc).__name__}: {exc}"[:200]}


# ---- healthz 纯诊断块短 TTL 缓存（2026-12-15） --------------------------------------
# /healthz 核心字段（pid/uptimeMs/kernel*/kernel_backend/build）始终实时；b7 / f34_guard
# 属纯诊断块，每请求读盘 + pid 探活，用默认 1s 短 TTL 缓存降低每请求 I/O 与耗时抖动。
# 语义：仅缓存「成功且非降级」结果（失败不缓存 / 由调用方返回固定降级块）；
# 文件指纹（存在性 + 大小）变化即换 key 绕过缓存，保证文件增删/改写立即可见。
# env EUREKA_BRIDGE_HEALTHZ_DIAG_TTL_MS 可调（<=0 = 直通旧行为）。
HEALTHZ_DIAG_CACHE_TTL_MS: int = _env_int("EUREKA_BRIDGE_HEALTHZ_DIAG_TTL_MS", 1000)
_HEALTHZ_DIAG_CACHE: dict[str, tuple[int, Any]] = {}
_HEALTHZ_DIAG_CACHE_LOCK = threading.Lock()


def _healthz_diag_cached(key: Optional[str], fn: Any, cacheable: Any = None) -> Any:
    """纯诊断块短 TTL 缓存（默认 1s；失败/降级不缓存；TTL<=0 或 key=None 直通）。"""
    ttl_ms = int(HEALTHZ_DIAG_CACHE_TTL_MS)
    if key is None or ttl_ms <= 0:
        return fn()
    now_ms = int(time.time() * 1000)
    with _HEALTHZ_DIAG_CACHE_LOCK:
        entry = _HEALTHZ_DIAG_CACHE.get(key)
    if entry is not None and 0 <= now_ms - entry[0] < ttl_ms:
        value = entry[1]
        return dict(value) if isinstance(value, dict) else value
    value = fn()
    ok = True if cacheable is None else bool(cacheable(value))
    if ok:
        cached_val = dict(value) if isinstance(value, dict) else value
        with _HEALTHZ_DIAG_CACHE_LOCK:
            if len(_HEALTHZ_DIAG_CACHE) > 64:
                _HEALTHZ_DIAG_CACHE.clear()
            _HEALTHZ_DIAG_CACHE[key] = (now_ms, cached_val)
    return value


def _healthz_file_sig(path: str) -> str:
    """诊断缓存文件指纹（仅存在性 + 大小；避开 bridge 源码 stat/mtime 禁用模式）。"""
    try:
        if not os.path.isfile(path):
            return "missing"
        return "present:%d" % int(os.path.getsize(path))
    except OSError:
        return "missing"


def _b7_status_cache_key() -> str:
    status_path = os.path.join(b7_dir_path(), _b7_protocol.STATUS_FILENAME)
    return "b7|%s|%s|%s" % (
        b7_dir_path(), b7_engine_mode(), _healthz_file_sig(status_path))


def _f34_guard_cache_key() -> Optional[str]:
    """f34_guard 缓存键 = 解析路径（纯 env/配置读，不做文件 I/O）。

    仅缓存「running」态（见 `_handle_healthz` cacheable）：命中时零读盘/零 pid 探活；
    终态/降级/缺席不缓存，下一请求即时重算。健康态最多滞后 1s（远小于守卫心跳陈旧阈值）。
    """
    try:
        try:
            from . import guardian_config as _gc
        except ImportError:  # pragma: no cover - 非包导入兜底
            import guardian_config as _gc  # type: ignore
        paths = _gc.f34_paths(os.environ)
        try:
            mode = str(_gc.isolation_mode(os.environ))
        except Exception:  # noqa: BLE001
            mode = ""
    except Exception:  # noqa: BLE001 —— 无法算指纹则不走缓存（直通）
        return None
    return "f34|%s|%s|%s" % (mode, paths.get("pidfile", ""), paths.get("heartbeat", ""))


# ---- f28 Q3：生产能力 handler 消费 `map_error`（用户可见错误语义化） ------------------
# 关键约束：用户可见 message 取**分型语义文案**（不把核原始 body / 异常黑话直接当用户文案），
# 同时把内部诊断（异常类名、原始 message、核 HTTP 状态、error_code）保留在 `internal`，
# 不丢内部错误码。桥层不复制 map_error 的分型规则（唯一来源 = u0_session_capability_bridge）。
_KERNEL_HTTP_STATUS_RE = re.compile(r"HTTP\s+(\d{3})")


def _kernel_status_from_exc(exc: BaseException) -> Optional[int]:
    """从 U0 异常 message 中解析核 HTTP 状态码（``... HTTP <code> ...``）。"""
    match = _KERNEL_HTTP_STATUS_RE.search(str(exc))
    if not match:
        return None
    try:
        return int(match.group(1))
    except ValueError:  # pragma: no cover - 正则已限定 3 位数字
        return None


def _is_compaction_inflight_error(exc: BaseException) -> bool:
    """compact in-flight 判据：核 409 且原因为 ``compaction_inflight``（非失败）。

    2026-12-10：另一客户端 / 重复请求正在压缩时，核返回 409 ``compaction_inflight``；
    桥不得把它当网关失败（502），应以 202 表示「已在进行中」。``busy`` 等其他 409
    原因不命中本 helper，保持既有错误语义（不被一并吞）。
    """
    return _kernel_status_from_exc(exc) == 409 and "compaction_inflight" in str(exc)


def _capability_error_payload(exc: BaseException, capability: str) -> dict:
    """f28 Q3：能力端点错误 → 稳定语义载荷（消费 `map_error`，保留内部错误码）。

    - 用户可见：``code`` / ``category`` / ``retryable`` / ``message``（分型语义文案）。
    - 内部保留：``internal.name`` / ``internal.message`` / ``internal.status`` /
      ``internal.code``（异常自带 ``error_code`` 时）。
    - ``status`` = 桥层 HTTP 状态（``error_status``）；``internal.status`` = 核 HTTP 状态。
    """
    bridge_status = error_status(exc)
    kernel_status = _kernel_status_from_exc(exc)
    if kernel_status is not None:
        map_status: Optional[int] = kernel_status
    elif isinstance(exc, KernelConnectionError):
        # 连接失败（message 无 HTTP 码）→ network（可重试），不冒充核 4xx/5xx。
        map_status = None
    else:
        map_status = bridge_status
    # 传 body=None：让 map_error 返回**分型语义文案**，而不是把核原始 body 直接回给用户。
    mapped = _cap_bridge.map_error(map_status, None)
    internal: dict = {
        "name": type(exc).__name__,
        "message": str(exc),
        "status": kernel_status,
    }
    error_code = getattr(exc, "error_code", None)
    if error_code:
        internal["code"] = error_code
    return {
        "error": {
            "code": mapped["category"],
            "category": mapped["category"],
            "retryable": mapped["retryable"],
            "message": mapped["message"],
            "capability": capability,
            "status": bridge_status,
            "internal": internal,
        }
    }


# ---- 黑盒观测面（f9-blackbox T2/P1，2026-09-18 add-only 补口） ---------------------
# 契约锚点：public/schema/blackbox/probes.registry.json N1–N4（@1.0.0 冻结，只读引用）。
# 纪律（融合稿 §2.3 N2 纪律 1）：活跃度自报制——只允许模块内部真实写入点调
# touch_unit() 自报；本段实现全程零 stat/mtime 调用（机械化断言见 test_u0_blackbox.py），
# 禁止以 events.jsonl / .anchors/*.json 的文件元数据反推活跃度。
# 黑盒不进业务关键路径：本段任何故障只影响观测面，不阻断会话/治理主链路。

_BRIDGE_STARTED_AT_MS: int = int(time.time() * 1000)
BRIDGE_VERSION: str = "EurekaU0Bridge/1.0"  # N1 自报版本（与 _BridgeHandler.server_version 同源）

# ---- R6（wave-3，2026-12-10）：激活 / 版本握手（add-only 观测面） -----------------------
# 桥期望的 terminal 契约版本（与核 `session/activation.py::KERNEL_CONTRACT_VERSION` 对齐）。
BRIDGE_CONTRACT_VERSION: str = "terminal_event@1.1.0"
BRIDGE_TERMINAL_CONTRACTS: dict = {
    "terminal_event": "1.1.0",
    "terminal_view": "1.2.0",
    "session_state_view": "1.4.0",
    "terminal_error_codes": "1.1.0",
}
_BRIDGE_KEY_MODULES: tuple = (
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "u0_http_bridge.py"),
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "u0_kernel_adapter.py"),
)


def _bridge_module_snapshot() -> list:
    entries: list = []
    for path in _BRIDGE_KEY_MODULES:
        try:
            st = os.stat(path)
        except OSError:
            continue
        entries.append({"path": os.path.basename(path),
                        "mtime_ms": int(st.st_mtime * 1000), "size": int(st.st_size)})
    return entries


_BRIDGE_LOADED_SNAPSHOT: list = _bridge_module_snapshot()


def bridge_build_block() -> dict:
    """桥 build 块：加载时 mtime 快照 vs 请求时当前 mtime；`stale` = 磁盘比加载新。"""
    current = _bridge_module_snapshot()
    loaded_max = max((int(e["mtime_ms"]) for e in _BRIDGE_LOADED_SNAPSHOT), default=0)
    current_max = max((int(e["mtime_ms"]) for e in current), default=0)
    digest = hashlib.sha256()
    for entry in sorted(_BRIDGE_LOADED_SNAPSHOT, key=lambda item: str(item["path"])):
        digest.update(f"{entry['path']}:{entry['mtime_ms']}:{entry['size']};".encode("utf-8"))
    return {
        "started_at_ms": _BRIDGE_STARTED_AT_MS,
        "loaded_mtime_max_ms": loaded_max,
        "current_mtime_max_ms": current_max,
        "stale": bool(current_max > loaded_max),
        "loaded_fingerprint": digest.hexdigest()[:16],
        "contract_version": BRIDGE_CONTRACT_VERSION,
        "modules": {e["path"]: int(e["mtime_ms"]) for e in current},
    }

# R-4-b（2026-11-26，laneG）：`/healthz` 就绪闸门硬上限（ms）。
# 闸门默认上限 = adapter `EUREKA_PREWARM_WAIT_MS`（缺省 1800ms）；此常量只作**误配护栏**，
# 保证即便 env 被设为极大值，健康检查也不会被无限拖住（N1 恒 200、有界等待）。
_HEALTHZ_PREWARM_MAX_MS: int = 5000

# 桥是否已踢起后台预热线程。`run_bridge` 在 serve 前置 True；健康闸门据此在
# 「预热线程已踢起但尚未把 adapter 状态切到 warming」的启动微窗口内也等待，
# 从而让「启动后首次 /healthz」真正等到预热完成（而非在 idle 窗口提前放行）。
# 单测直建 `create_bridge_server`（不启预热）保持 False ⇒ healthz 不阻塞。
_BRIDGE_PREWARM_KICKED: bool = False


def _mark_prewarm_kicked() -> None:
    global _BRIDGE_PREWARM_KICKED
    _BRIDGE_PREWARM_KICKED = True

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
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return os.path.join(os.path.abspath(os.path.expanduser(user_data)), "events.jsonl")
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
_message_cache: dict = {}  # session_id -> {"cached_at_ms": int, "data": list}
_MESSAGE_CACHE_TTL = 5.0  # 秒
# soak L-BM（2026-12-05）：键容量上限。旧实现只做读时 TTL 判定、从不删除键，
# `_message_cache` 随历史会话数无界累积（每个键还持有消息列表）。写路径 sweep：
# 先删过期键，再按写入时刻 FIFO 淘汰超上限的旧键，保证驻留键有界。
_BP8_MESSAGE_CACHE_MAX = 512

# BP-8 8c（F701-a W14）：缓存年龄审计（有界、只读观测；**不作真值判断**）。
# `cached_at_ms` 必须是**实际缓存写入时刻**（time.time() at write），不是请求起始
# 时刻的伪年龄；TTL 判据与审计都只读该字段。审计仅用于观测/判据复算，不参与投影。
_BP8_CACHE_AUDIT_MAX = 64
_bp8_cache_audit: deque = deque(maxlen=_BP8_CACHE_AUDIT_MAX)


def _bp8_cache_audit_record(event: str, session_id: str, *,
                            cached_at_ms: Any = None,
                            age_ms: Any = None,
                            data_count: Any = None) -> None:
    """BP-8 8c 缓存审计（有界 deque；source=kernel = 数据来源，不是桥自造真值）。"""
    _bp8_cache_audit.append({
        "event": event,
        "session_id": session_id,
        "source": "kernel",
        "cached_at_ms": cached_at_ms,
        "age_ms": age_ms,
        "ttl_ms": int(_MESSAGE_CACHE_TTL * 1000),
        "data_count": data_count,
        "observed_at_ms": int(time.time() * 1000),
    })


def _bp8_message_cache_sweep() -> int:
    """清理 `_message_cache` 过期键并按上限 FIFO 淘汰；返回清理数量。

    soak L-BM：真正的 TTL 淘汰 + 有界容量。仅在写路径调用（_put），避免热读路径
    每次全表扫描；过期在读路径仍由 `_bp8_message_cache_get` 判定命中。
    """
    removed = 0
    ttl_ms = int(_MESSAGE_CACHE_TTL * 1000)
    now_ms = int(time.time() * 1000)
    expired = [
        sid for sid, entry in _message_cache.items()
        if not isinstance(entry, dict)
        or not isinstance(entry.get("cached_at_ms"), int)
        or isinstance(entry.get("cached_at_ms"), bool)
        or (now_ms - int(entry.get("cached_at_ms"))) >= ttl_ms
        or not entry.get("data")
    ]
    for sid in expired:
        if _message_cache.pop(sid, None) is not None:
            removed += 1
    overflow = len(_message_cache) - int(_BP8_MESSAGE_CACHE_MAX)
    if overflow > 0:
        oldest = sorted(
            _message_cache.items(),
            key=lambda kv: kv[1].get("cached_at_ms", 0)
            if isinstance(kv[1], dict) else 0,
        )
        for sid, _entry in oldest[:overflow]:
            if _message_cache.pop(sid, None) is not None:
                removed += 1
    return removed


def _bp8_message_cache_get(session_id: str) -> Optional[list]:
    """读取 TTL 缓存：年龄只由实际 `cached_at_ms` 计算；时钟回退/过期即失效。"""
    entry = _message_cache.get(session_id)
    if not isinstance(entry, dict):
        return None
    cached_at_ms = entry.get("cached_at_ms")
    data = entry.get("data")
    if not isinstance(cached_at_ms, int) or isinstance(cached_at_ms, bool):
        _bp8_cache_audit_record("invalid", session_id, cached_at_ms=cached_at_ms)
        return None
    now_ms = int(time.time() * 1000)
    age_ms = now_ms - cached_at_ms
    ttl_ms = int(_MESSAGE_CACHE_TTL * 1000)
    if age_ms < 0:
        # 时钟回退/未来时间戳：年龄不可判 -> 失效（不得伪造为命中）。
        _bp8_cache_audit_record("invalid_age", session_id,
                                cached_at_ms=cached_at_ms, age_ms=age_ms)
        return None
    if not data or age_ms >= ttl_ms:
        _bp8_cache_audit_record("miss", session_id, cached_at_ms=cached_at_ms,
                                age_ms=age_ms,
                                data_count=len(data) if isinstance(data, list) else None)
        # soak L-BM：过期/空值命中即删除，杜绝“只判不删”的键无界累积。
        _message_cache.pop(session_id, None)
        return None
    _bp8_cache_audit_record("hit", session_id, cached_at_ms=cached_at_ms,
                            age_ms=age_ms,
                            data_count=len(data) if isinstance(data, list) else None)
    return data


def _bp8_message_cache_put(session_id: str, data: list) -> int:
    """写入缓存并记录**实际写入时刻**；返回 cached_at_ms（供审计复算）。"""
    cached_at_ms = int(time.time() * 1000)
    _message_cache[session_id] = {"cached_at_ms": cached_at_ms, "data": data}
    _bp8_cache_audit_record("write", session_id, cached_at_ms=cached_at_ms,
                            age_ms=0,
                            data_count=len(data) if isinstance(data, list) else None)
    # soak L-BM：写后 sweep（过期淘汰 + 容量上限 FIFO），保证驻留键有界。
    _bp8_message_cache_sweep()
    return cached_at_ms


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


# ---- BP-2（F701-a W8，2026-11-16）：V3 原生语义投影只读路由 -------------------------
# 写面：仅本文件追加。真相源仍为核（/session/{id}/state、/session/status、
# /session/{id}/message、/api/event）；桥只归一/透传：
#   - 不建第二集合 / 第二 sqlite / 第二真值表；
#   - 不自行推断 confirmed（唯一投影来自 u0_kernel_adapter.fetch_session_state）；
#   - list/children 直连核（本桥不新增聚合路由，不暴露 AEP）；
#   - 事件重放/消息增量均以核 seq 为准，桥不重编号。
# 私有面使用登记（同包先例 = _verify_history_confirmed_empty 使用 _request_json）：
#   `_kernel_cfg._tx_replay_raw_events` / `_request_json` / `_normalize_prokaryon_message`
#   / `_project_message` 为 adapter 私有只读面；BP-2 写面禁止改 adapter，故仅只读消费。
_BP2_STATE_VALUES = frozenset({"idle", "running", "stopping", "terminal", "unavailable"})
_BP2_TERMINAL_STATUSES = frozenset({"none", "pending", "confirmed", "failed", "aborted"})
_BP2_INTEGRITY_VALUES = frozenset({"verified", "unverified", "corrupt"})
_BP2_MESSAGE_LIMIT_MAX = 200
# f42 7C-1（2026-11-27，owner=U0/F702）：会话列表只读代理 `GET /api/session`。
# 核单页上限 = 200（execution.py:2260 list_sessions）；桥对外上限 1000（有界翻页，禁止无界）。
_SESSION_LIST_LIMIT_DEFAULT = 200
_SESSION_LIST_LIMIT_MAX = 1000
_SESSION_LIST_PAGE_LIMIT = 200
_SESSION_LIST_MAX_PAGES = 5  # 200 * 5 = 1000
_BP2_MAX_DEDUPE = 10000
_BP2_STATE_REQUIRED = (
    "schema_version",
    "session_id",
    "state_seq",
    "state",
    "active",
    "active_executor",
    "last_event_seq",
    "last_event_id",
    "terminal",
    "terminal_confirmed",
    "accepted_at",
    "confirmed_at",
    "fencing_token",
    "lease_valid",
    "unavailable_reason",
    "source",
    "stale",
    "observed_at",
)


def _bp2_error(code: str, message: str, *, retryable: bool = False,
               extra: Optional[dict] = None) -> dict:
    """BP-2 稳定错误载荷（fail-closed；code 必填，不伪造成功）。"""
    error: dict = {
        "name": "BridgeNativeError",
        "code": code,
        "message": message,
        "retryable": bool(retryable),
    }
    if extra:
        error.update(extra)
    return {"error": error}


def _bp2_map_upstream_error(exc: BaseException) -> tuple:
    """BP-2 上游异常 -> (HTTP status, 错误载荷)；404/503/502/504 语义可区分。

    - TX_NOT_FOUND -> 404 EUREKA_SESSION_NOT_FOUND
    - TX_SCHEMA_UNSUPPORTED -> 502 BRIDGE_PROTOCOL_MISMATCH
    - TX_REPLAY_GAP -> 409 TX_REPLAY_GAP
    - 其它 TX_*（含 TX_UNAVAILABLE）-> 503 EUREKA_NOT_READY（附 tx_code）
    - KernelTimeoutError -> 504 BRIDGE_UPSTREAM_TIMEOUT
    - KernelShapeError -> 502 BRIDGE_PROTOCOL_MISMATCH
    - KernelConnectionError -> 503 BRIDGE_UPSTREAM_UNAVAILABLE
    - ValueError -> 400 EUREKA_BAD_REQUEST
    """
    kernel_status = _kernel_status_from_exc(exc)
    if isinstance(exc, _kernel_cfg.TerminationError):
        tx_code = str(getattr(exc, "code", "") or "")
        retryable = bool(getattr(exc, "retryable", True))
        if tx_code == "TX_NOT_FOUND":
            return 404, _bp2_error("EUREKA_SESSION_NOT_FOUND", str(exc), extra={"tx_code": tx_code})
        if tx_code == "TX_SCHEMA_UNSUPPORTED":
            return 502, _bp2_error("BRIDGE_PROTOCOL_MISMATCH", str(exc), extra={"tx_code": tx_code})
        if tx_code == "TX_REPLAY_GAP":
            return 409, _bp2_error("TX_REPLAY_GAP", str(exc), extra={"tx_code": tx_code})
        return 503, _bp2_error(
            "EUREKA_NOT_READY", str(exc), retryable=retryable, extra={"tx_code": tx_code})
    if isinstance(exc, KernelTimeoutError):
        return 504, _bp2_error("BRIDGE_UPSTREAM_TIMEOUT", str(exc), retryable=True)
    if isinstance(exc, _kernel_cfg.KernelShapeError):
        return 502, _bp2_error("BRIDGE_PROTOCOL_MISMATCH", str(exc))
    if isinstance(exc, KernelConnectionError):
        if kernel_status == 404:
            return 404, _bp2_error("EUREKA_SESSION_NOT_FOUND", str(exc))
        return 503, _bp2_error("BRIDGE_UPSTREAM_UNAVAILABLE", str(exc), retryable=True)
    if isinstance(exc, ValueError):
        return 400, _bp2_error("EUREKA_BAD_REQUEST", str(exc))
    return 500, _bp2_error("BRIDGE_INTERNAL_ERROR", str(exc))


_MESSAGES_ADOPT_NOT_FOUND = object()


def _run_messages_with_adopt(session_id: str, run) -> "object":
    """F701-a Fork-C=A：核 404（运行态无会话，多为核重启）→ 按需 adopt（幂等）→ 重读一次。

    纪律：
    - 只由用户读路径（GetHistory→/message）触发；失败不伪装 200 空。
    - adopt 成功 → 重读；重读失败抛原错误（由外层映射）。
    - adopt 明确 TX_NOT_FOUND（账本也无该会话）→ 返回哨兵，调用方映射 404。
    - 审计：桥日志 `[F701a-adopt]`（trigger=message，outcome=adopted|not_found|error）。
    """
    try:
        return _run_async(run(session_id))
    except _kernel_cfg.KernelConnectionError as exc:
        if _kernel_status_from_exc(exc) != 404:
            raise
        try:
            frame = _run_async(_kernel_cfg.adopt_session(session_id))
        except _kernel_cfg.TerminationError as adopt_exc:
            if str(getattr(adopt_exc, "code", "")) == "TX_NOT_FOUND":
                logger.info("[F701a-adopt] session=%s trigger=message outcome=not_found", session_id)
                return _MESSAGES_ADOPT_NOT_FOUND
            logger.warning("[F701a-adopt] session=%s trigger=message outcome=error %s: %s",
                           session_id, type(adopt_exc).__name__, adopt_exc)
            raise exc
        except Exception as adopt_exc:  # noqa: BLE001 —— adopt 上游失败：保留原 404 语义
            logger.warning("[F701a-adopt] session=%s trigger=message outcome=error %s: %s",
                           session_id, type(adopt_exc).__name__, adopt_exc)
            raise exc
        logger.info("[F701a-adopt] session=%s trigger=message outcome=adopted state=%s",
                    session_id, (frame or {}).get("state") if isinstance(frame, dict) else None)
        return _run_async(run(session_id))


def _bp2_int_query(query: dict, key: str, default: int) -> int:
    raw = (query or {}).get(key)
    if raw is None or raw == "":
        return int(default)
    try:
        return int(raw)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{key} 必须是整数") from exc


def _session_list_problem(body: Any) -> Optional[str]:
    """会话列表消费方最小不变量：只校验不修正；形状漂移 → 上游 502，不投影成空表。"""
    if not isinstance(body, dict):
        return "上游 /session 响应非 object"
    sessions = body.get("sessions")
    if not isinstance(sessions, list):
        return "sessions 非数组（prokaryon 方言应为 {sessions,next_cursor}）"
    for i, row in enumerate(sessions):
        if not isinstance(row, dict):
            return f"sessions[{i}] 非 object"
        sid = row.get("session_id") or row.get("id")
        if not isinstance(sid, str) or not sid:
            return f"sessions[{i}] 缺 session_id"
    next_cursor = body.get("next_cursor")
    if next_cursor is not None and not isinstance(next_cursor, str):
        return "next_cursor 非 string/null"
    return None


_SESSION_LIST_CANONICAL_KEYS = (
    "lifecycle",
    "liveness",
    "suspend_kind",
    "terminal_resumable",
    "run_id",
    "resumable",
)


def _canonical_axes_from_frame(frame: dict, session_id: Any) -> Optional[dict]:
    """经模块17公开 provider 把 canonical 帧映射为 axes；缺数据/失败返回 None（不伪造）。"""
    provider = get_anyforger_provider()
    if provider is None:
        return None
    if not isinstance(frame, dict) or not isinstance(session_id, str) or not session_id:
        return None
    payload = dict(frame)
    payload["session_id"] = session_id
    try:
        envelope = provider.build_envelope(payload)
        axes = provider.axes_payload(envelope)
    except Exception:  # noqa: BLE001 —— 缺 canonical 事实不伪造
        return None
    if not isinstance(axes, dict):
        return None
    if _kernel_cfg.validate_state_axes_payload(axes):
        return None
    return axes


def _session_list_axes(row: dict, session_id: Any) -> Optional[dict]:
    if not isinstance(row, dict):
        return None
    raw_axes = row.get("axes")
    if isinstance(raw_axes, dict):
        candidate = copy.deepcopy(raw_axes)
        if not _kernel_cfg.validate_state_axes_payload(candidate):
            provider = get_anyforger_provider()
            if provider is not None:
                try:
                    env = provider.build_envelope(
                        {"session_id": session_id, "axes": candidate}
                    )
                    provider.axes_payload(env)
                except Exception:  # noqa: BLE001
                    return None
            return candidate
        return None
    if row.get("lifecycle") is None:
        return None
    return _canonical_axes_from_frame(row, session_id)


def _session_list_row(row: dict) -> dict:
    """核 list_row → 桥最小投影（白名单；丢弃 metadata / executor_shard_id 等内部字段）。

    session_state_view 1.4.0 add-only：canonical 轴/`axes` 透传（缺数据省略、不伪造）。
    """
    sid = row.get("session_id") or row.get("id")
    parent = row.get("parentID")
    if parent is None:
        parent = row.get("parent_id")
    created = row.get("created_at_ms")
    if not isinstance(created, int) or isinstance(created, bool):
        created = None  # 缺失 / 非整数 -> null，不伪造 0
    updated = row.get("updated_at_ms")
    if not isinstance(updated, int) or isinstance(updated, bool):
        updated = None
    projected = {
        "id": sid,                    # TUI 首选键
        "session_id": sid,            # 核原生名（双键，避免二次映射）
        "title": row.get("title"),    # 缺失 = None，不伪造空串
        "parent_id": parent,          # 任务口径
        "parentID": parent,           # TUI 建树兼容键
        "created_at": created,        # epoch-ms（与核同值；缺失 null）
        "updated_at": updated,        # epoch-ms（与核同值；缺失 null）
        "state": row.get("state"),
        "agent": row.get("agent"),
    }
    # W6-A（add-only）：有效工程仓根投影（仅核行有非空字符串时；缺省不伪造）。
    workspace_root = row.get("workspace_root")
    if isinstance(workspace_root, str) and workspace_root:
        projected["workspace_root"] = workspace_root
    axes = _session_list_axes(row, sid)
    if isinstance(axes, dict):
        projected["axes"] = axes
    for key in _SESSION_LIST_CANONICAL_KEYS:
        if key in row:
            projected[key] = row.get(key)
        elif isinstance(axes, dict) and key in ("lifecycle", "liveness", "suspend_kind", "terminal_resumable"):
            projected[key] = axes.get(key)
    return projected


_SESSION_CATALOG_LIMIT_DEFAULT = 500
_SESSION_CATALOG_LIMIT_MAX = 5000

_DIRECTORY_CREATE_TABLE_SQL = """CREATE TABLE IF NOT EXISTS root_sessions (
  id TEXT PRIMARY KEY,
  agent_id TEXT,
  agent_type TEXT,
  name TEXT,
  model TEXT,
  source TEXT,
  parent_session_id TEXT,
  accessible_paths TEXT,
  workspace_key TEXT,
  agent_session_id TEXT,
  content_state TEXT,
  deleted INTEGER DEFAULT 0,
  sort_order INTEGER DEFAULT 0,
  created_at TEXT,
  updated_at TEXT
)"""
_DIRECTORY_AGENT_INDEX_SQL = """CREATE INDEX IF NOT EXISTS idx_root_sessions_ws_agent
  ON root_sessions(workspace_key, agent_id, deleted, parent_session_id, created_at DESC)"""
_DIRECTORY_WS_INDEX_SQL = """CREATE INDEX IF NOT EXISTS idx_root_sessions_ws
  ON root_sessions(workspace_key, deleted, parent_session_id, created_at DESC)"""
_DIRECTORY_ORDER_INDEX_SQL = """CREATE INDEX IF NOT EXISTS idx_root_sessions_ws_order
  ON root_sessions(workspace_key, deleted, parent_session_id, sort_order, created_at DESC)"""


def _normalize_workspace_key(raw: Any) -> str:
    """workspace_key 归一化（与 Cherry workspaceKey.ts::workspaceKeyOf 同构）。"""
    if not isinstance(raw, str):
        return ""
    s = raw.strip()
    if not s:
        return ""
    s = s.replace("\\", "/")
    s = re.sub(r"/+$", "", s)
    if re.match(r"^[A-Za-z]:($|/)", s):
        s = s[0].lower() + s[1:]
    if sys.platform.startswith("win"):
        s = s.lower()
    return s


def _sanitize_directory_token(value: Any) -> str:
    return re.sub(r"[^A-Za-z0-9._-]", "_", str(value or ""))


def _directory_scope_for_env() -> str:
    """SI 深隔离目录 scope：仅 self-iteration 使用；浅实例/默认返回 ''。"""
    tag = (os.environ.get("EUREKA_INSTANCE_TAG") or "").strip()
    si_env = (os.environ.get("EUREKA_SELF_ITERATION") or "").strip() == "1"
    if not si_env and not tag.startswith("self-iteration-"):
        return ""
    raw = tag if tag else "self-iteration-%s" % (
        os.environ.get("EUREKA_SPECTRUM_OFFSET") or "20000"
    )
    return _sanitize_directory_token(raw)


def _workspace_directory_path(workspace_root: str) -> str:
    """工作区目录 DB 路径（与 Cherry workspaceDirectoryPath 同口径）。"""
    native = _normalize_workspace_key(workspace_root).replace("/", os.sep)
    base = os.path.join(native, ".eureka")
    scope = _directory_scope_for_env()
    if scope:
        base = os.path.join(base, "instances", scope)
    return os.path.join(base, "sessions.index.db")


def _directory_ensure_schema(conn: Any) -> None:
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA busy_timeout=5000")
    conn.execute(_DIRECTORY_CREATE_TABLE_SQL)
    conn.execute(_DIRECTORY_AGENT_INDEX_SQL)
    conn.execute(_DIRECTORY_WS_INDEX_SQL)
    cols = {
        str(r[1]) for r in conn.execute("PRAGMA table_info(root_sessions)").fetchall()
    }
    if "agent_session_id" not in cols:
        conn.execute("ALTER TABLE root_sessions ADD COLUMN agent_session_id TEXT")
    if "content_state" not in cols:
        conn.execute("ALTER TABLE root_sessions ADD COLUMN content_state TEXT")
    if "sort_order" not in cols:
        conn.execute("ALTER TABLE root_sessions ADD COLUMN sort_order INTEGER DEFAULT 0")
    conn.execute(_DIRECTORY_ORDER_INDEX_SQL)


def _directory_utc_now_iso() -> str:
    now = datetime.now(timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%S.") + "%03dZ" % (now.microsecond // 1000)


def _directory_register_created_session(
    workspace_root: Any,
    kernel_session_id: Any,
    *,
    agent: Optional[str] = None,
    model: Optional[str] = None,
    title: Optional[str] = None,
) -> Optional[str]:
    """create 成功后幂等登记目录根用户行（best-effort，不抛异常）。"""
    try:
        if not isinstance(workspace_root, str) or not workspace_root.strip():
            return None
        ws = workspace_root.strip()
        if not os.path.isabs(ws):
            return None
        if not isinstance(kernel_session_id, str) or not kernel_session_id.strip():
            return None
        kid = kernel_session_id.strip()
        normalized = _normalize_workspace_key(ws)
        if not normalized:
            return None
        path = _workspace_directory_path(ws)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        import sqlite3

        conn = sqlite3.connect(path, timeout=5)
        try:
            _directory_ensure_schema(conn)
            hit = conn.execute(
                "SELECT id FROM root_sessions WHERE workspace_key = ?"
                " AND agent_session_id = ? AND deleted = 0"
                " AND parent_session_id IS NULL AND source = 'user'"
                " ORDER BY created_at DESC, id DESC LIMIT 1",
                (normalized, kid),
            ).fetchone()
            if hit is not None:
                return str(hit[0])
            base_id = "session_" + _sanitize_directory_token(kid)
            row_id = base_id
            for _ in range(8):
                taken = conn.execute(
                    "SELECT agent_session_id FROM root_sessions WHERE id = ?",
                    (row_id,),
                ).fetchone()
                if taken is None:
                    break
                if isinstance(taken[0], str) and taken[0] == kid:
                    return row_id
                row_id = "%s_%s" % (base_id, uuid.uuid4().hex[:6])
            now = _directory_utc_now_iso()
            agent_name = agent if isinstance(agent, str) and agent else None
            # 2026-12-22 第五轮 P2-B：桥写入的目录行 agent_id 一律为空（TUI 自定义
            # `agent_*` 亦不写入），仅 agent_type 保留原 agent 名/id——Cherry 侧
            # deterministic ghost 判定按「deterministic id + agent_id 空」保留 TUI 行。
            agent_id = ""
            agent_type = agent_name or "eureka"
            title_value = title.strip() if isinstance(title, str) and title.strip() else None
            # 2026-12-22 root 根治：无 title 的合法新建会话默认中性名 `未命名`
            # （不得继承 agent_name/eureka 造成幽灵名）。
            name = title_value or "未命名"
            model_value = model if isinstance(model, str) else ""
            conn.execute(
                "INSERT OR IGNORE INTO root_sessions ("
                "id, agent_id, agent_type, name, model, source,"
                " parent_session_id, accessible_paths, workspace_key,"
                " agent_session_id, content_state, deleted, sort_order,"
                " created_at, updated_at"
                ") VALUES (?, ?, ?, ?, ?, 'user', NULL, ?, ?, ?, 'available', 0, 0, ?, ?)",
                (
                    row_id,
                    agent_id,
                    agent_type,
                    name,
                    model_value,
                    json.dumps([ws], ensure_ascii=False),
                    normalized,
                    kid,
                    now,
                    now,
                ),
            )
            conn.commit()
            return row_id
        finally:
            conn.close()
    except Exception as exc:  # noqa: BLE001 —— 目录登记 best-effort，不影响 create 响应
        logger.warning("[WARN] 会话目录登记失败（best-effort 忽略）: %s: %s",
                       type(exc).__name__, exc)
        return None


def _directory_query_rows(conn: Any, workspace_root: str, limit: int, offset: int) -> dict:
    table = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='root_sessions'"
    ).fetchone()
    if table is None:
        raise ValueError("会话目录缺少 root_sessions 表")
    where = (
        "workspace_key = ? AND deleted = 0"
        " AND parent_session_id IS NULL AND source = 'user'"
    )
    params = (_normalize_workspace_key(workspace_root),)
    total = int(conn.execute(
        "SELECT COUNT(*) FROM root_sessions WHERE " + where, params
    ).fetchone()[0])
    raw_rows = conn.execute(
        "SELECT id, agent_id, agent_type, name, model, source,"
        " parent_session_id, accessible_paths, workspace_key,"
        " agent_session_id, content_state, deleted, sort_order,"
        " created_at, updated_at FROM root_sessions WHERE " + where
        + " ORDER BY COALESCE(sort_order, 0) ASC, created_at DESC, id DESC"
        " LIMIT ? OFFSET ?",
        params + (int(limit), int(offset)),
    ).fetchall()
    ws_echo = workspace_root.strip()
    rows = []
    for r in raw_rows:
        kid_raw = r[9]
        kernel_id = kid_raw.strip() if isinstance(kid_raw, str) else ""
        kernel_id = kernel_id or None
        stored_state = r[10] if isinstance(r[10], str) and r[10].strip() else None
        # 与 Cherry SessionService.listSessionsFromWorkspaceDirectory hydration 同口径：
        # 有 kernel 映射即 available；无 kernel 时存储值非空优先，否则 archived。
        content_state = "available" if kernel_id else (stored_state or "archived")
        try:
            sort_order = int(r[12]) if r[12] is not None else 0
        except (TypeError, ValueError):
            sort_order = 0
        rows.append({
            "id": r[0],
            "agent_id": r[1],
            "agent_type": r[2],
            "name": r[3],
            "title": r[3],
            "model": r[4],
            "source": r[5],
            "parent_id": None,
            "parentID": None,
            "workspace_key": r[8],
            "workspace_root": ws_echo,
            "agent_session_id": kernel_id,
            "content_state": content_state,
            "sort_order": sort_order,
            "created_at": r[13],
            "updated_at": r[14],
            "deleted": False,
            "openable": bool(kernel_id) and content_state != "archived",
        })
    return {
        "exists": True,
        "rows": rows,
        "total": total,
        "truncated": (int(offset) + len(rows)) < total,
    }


def _directory_read_sessions(workspace_root: str, limit: int, offset: int) -> dict:
    """只读查询工作区目录（缺失 DB -> 空；表缺失/损坏 -> ValueError）。"""
    path = _workspace_directory_path(workspace_root)
    if not os.path.exists(path):
        return {"exists": False, "rows": [], "total": 0, "truncated": False}
    import sqlite3

    uri = "file:%s?mode=ro" % quote(path.replace("\\", "/"), safe="/:")
    conn = None
    try:
        conn = sqlite3.connect(uri, uri=True, timeout=5)
    except sqlite3.Error:
        conn = None
    if conn is not None:
        try:
            return _directory_query_rows(conn, workspace_root, limit, offset)
        except sqlite3.Error:
            pass
        finally:
            try:
                conn.close()
            except Exception:  # noqa: BLE001
                pass
    try:
        conn2 = sqlite3.connect(path, timeout=5)
        try:
            conn2.execute("PRAGMA query_only=1")
            return _directory_query_rows(conn2, workspace_root, limit, offset)
        finally:
            conn2.close()
    except ValueError:
        raise
    except Exception as exc:  # noqa: BLE001
        raise ValueError("会话目录不可读: %s" % exc) from exc


def _status_axes_requested(query: Any) -> bool:
    if not isinstance(query, dict):
        return False
    for key in ("with_axes", "axes", "include_axes"):
        if str(query.get(key, "")).strip().lower() in ("1", "true", "yes", "on"):
            return True
    return str(query.get("include", "")).strip().lower() == "axes"


def _status_axes_for_view(session_id: str, view: Any) -> Optional[dict]:
    if not isinstance(view, dict):
        return None
    raw_axes = view.get("axes")
    if isinstance(raw_axes, dict):
        candidate = copy.deepcopy(raw_axes)
        if not _kernel_cfg.validate_state_axes_payload(candidate):
            return candidate
    return _canonical_axes_from_frame(view, session_id)


async def _fetch_status_axes_map(session_ids: list) -> dict:
    axes_map: dict = {}
    for sid in session_ids:
        if not isinstance(sid, str) or not sid:
            continue
        try:
            view = await _kernel_cfg.fetch_session_state(sid)
        except Exception:  # noqa: BLE001 —— 单会话缺 canonical 不伪造，记 None
            axes_map[sid] = None
            continue
        axes_map[sid] = _status_axes_for_view(sid, view)
    return axes_map


async def _fetch_session_list(
    kernel_cfg: Any,
    *,
    limit: int,
    cursor: Optional[str] = None,
    state: Optional[str] = None,
    workspace_root: Optional[str] = None,
) -> tuple:
    """有界拉取核 `GET /session`（每页 ≤200，最多 5 页 / 1000 条）。

    返回 `(rows, next_cursor, truncated)`：
    - 不无界翻页：`truncated=True` 表示仍有未返回会话（`next_cursor` 可续）；
    - 逐页 `page_limit = min(200, remaining)`，故整页被消费、`next_cursor` 是可靠续点；
    - 形状漂移 -> `KernelShapeError`（桥映射 502），绝不解析成空表冒充「无会话」。
    """
    rows: list = []
    seen: set = set()
    cur = cursor or None
    next_cursor: Optional[str] = None
    truncated = False
    for _page in range(_SESSION_LIST_MAX_PAGES):
        remaining = limit - len(rows)
        if remaining <= 0:
            break
        page_limit = min(_SESSION_LIST_PAGE_LIMIT, remaining)
        params: dict = {"limit": int(page_limit)}
        if cur:
            params["cursor"] = cur
        if state:
            params["state"] = state
        if workspace_root is not None:
            params["workspace_root"] = workspace_root
        body = await kernel_cfg._request_json("GET", "/session", params=params)
        problem = _session_list_problem(body)
        if problem:
            raise kernel_cfg.KernelShapeError(f"/session 列表形状漂移: {problem}")
        for row in body["sessions"]:
            sid = row.get("session_id") or row.get("id")
            if sid in seen:
                continue
            seen.add(sid)
            rows.append(row)
        raw_next = body.get("next_cursor")
        next_cursor = raw_next if isinstance(raw_next, str) and raw_next else None
        if len(rows) >= limit:
            truncated = next_cursor is not None
            break
        if next_cursor is None:
            truncated = False
            break
        cur = next_cursor
    else:
        truncated = next_cursor is not None
    return rows, next_cursor, truncated


def _bp2_state_view_problem(view: Any) -> Optional[str]:
    """消费方契约校验（最小不变量）：只校验，不计算/改写 confirmed。"""
    if not isinstance(view, dict):
        return "SessionStateView 非 object"
    missing = [key for key in _BP2_STATE_REQUIRED if key not in view]
    if missing:
        return f"缺少字段 {missing}"
    if view.get("state") not in _BP2_STATE_VALUES:
        return f"state 非五值: {view.get('state')!r}"
    terminal = view.get("terminal")
    if not isinstance(terminal, dict):
        return "terminal 非 object"
    if terminal.get("status") not in _BP2_TERMINAL_STATUSES:
        return f"terminal.status 非法: {terminal.get('status')!r}"
    if not isinstance(view.get("terminal_confirmed"), bool):
        return "terminal_confirmed 非 bool"
    if not isinstance(terminal.get("confirmed"), bool):
        return "terminal.confirmed 非 bool"
    if bool(terminal.get("confirmed")) != bool(view.get("terminal_confirmed")):
        return "terminal_confirmed 与 terminal.confirmed 不一致"
    state_value = view.get("state")
    if state_value == "terminal":
        if not (view.get("terminal_confirmed") is True
                and terminal.get("status") == "confirmed"
                and terminal.get("integrity") == "verified"):
            return "state=terminal 但终止未确认（status/integrity/confirmed 不齐）"
    elif state_value in ("idle", "running", "stopping"):
        if view.get("terminal_confirmed") is True or terminal.get("status") == "confirmed":
            return "非终止态却声称已确认"
    if state_value == "unavailable":
        reason = view.get("unavailable_reason")
        if not (isinstance(reason, str) and reason):
            return "unavailable 缺 unavailable_reason"
    if terminal.get("integrity") not in _BP2_INTEGRITY_VALUES:
        return f"terminal.integrity 非法: {terminal.get('integrity')!r}"
    if view.get("source") not in ("kernel", "bridge_compat"):
        return f"source 非法: {view.get('source')!r}"
    if not isinstance(view.get("stale"), bool):
        return "stale 非 bool"
    observed_at = view.get("observed_at")
    if not (isinstance(observed_at, str) and observed_at):
        return "observed_at 缺失"
    if "axes" in view:
        axes_errors = _kernel_cfg.validate_state_axes_payload(view.get("axes"))
        if axes_errors:
            return f"axes 契约不成立: {axes_errors[:3]}"
    return None


def _bp2_native_messages_problem(body: Any, session_id: str, after_seq: int) -> Optional[str]:
    """原生消息对象不变量：严格大于 / 无重复 / 升序 / next_cursor 合法。"""
    if not isinstance(body, dict):
        return "上游响应非 object（新核原生消息对象缺失）"
    body_sid = body.get("session_id")
    if body_sid is not None and body_sid != session_id:
        return f"响应 session_id 与请求不一致: {body_sid!r}"
    messages = body.get("messages")
    if not isinstance(messages, list):
        return "messages 非数组"
    seen: set = set()
    previous: Optional[int] = None
    for item in messages:
        if not isinstance(item, dict):
            return "messages 条目非 object"
        seq = item.get("seq")
        if not isinstance(seq, int) or isinstance(seq, bool):
            return "消息缺少合法 seq"
        if seq <= int(after_seq):
            return f"seq {seq} 未严格大于 after_seq {after_seq}"
        if seq in seen:
            return f"seq {seq} 重复"
        if previous is not None and seq < previous:
            return "seq 非升序"
        previous = seq
        seen.add(seq)
        role = item.get("role")
        if not (isinstance(role, str) and role):
            return "消息缺少 role"
        message_id = item.get("message_id")
        if not (isinstance(message_id, str) and message_id):
            return "消息缺少 message_id"
    next_cursor = body.get("next_cursor")
    if next_cursor is not None and not isinstance(next_cursor, str):
        return "next_cursor 非法"
    return None


async def _bp2_compat_messages_with_seq(session_id: str) -> Optional[list]:
    """兼容数组 additive 补 seq/role（复用 adapter 单一投影；单页有界）。

    - 新核原生对象（{session_id,messages,next_cursor}）且单页（next_cursor=null）：
      逐条经 adapter `_normalize_prokaryon_message` + `_project_message` 投影，
      再 additive 附 `seq`/`role`（同一 raw 行来源，不重算）。
    - 旧核数组 / 多页：返回 None，由调用方走既有全量投影（不伪造 seq/role）。
    """
    body = await _kernel_cfg._request_json(
        "GET", f"/session/{session_id}/message",
        params={"after_seq": -1, "limit": _BP2_MESSAGE_LIMIT_MAX},
    )
    if isinstance(body, list):
        return None
    if not isinstance(body, dict):
        raise _kernel_cfg.KernelShapeError("原生消息端点响应既非 object 也非 array")
    messages = body.get("messages")
    if not isinstance(messages, list):
        raise _kernel_cfg.KernelShapeError("原生消息端点缺 messages 数组")
    if body.get("next_cursor"):
        return None
    projected: list = []
    for index, raw in enumerate(messages):
        # S1（BP-2 复核）：畸形条目不得静默 skip——skip 完可能把畸形列表投影成
        # 「确认空」。形状漂移一律 fail-closed（KernelShapeError -> 502）。
        if not isinstance(raw, dict):
            raise _kernel_cfg.KernelShapeError(f"原生消息条目[{index}]非 object（形状漂移）")
        normalized = _kernel_cfg._normalize_prokaryon_message(raw)
        if normalized is None:
            raise _kernel_cfg.KernelShapeError(f"原生消息条目[{index}]无法归一（形状漂移）")
        item = _kernel_cfg._project_message(normalized)
        if item is None:
            raise _kernel_cfg.KernelShapeError(f"原生消息条目[{index}]无法投影（形状漂移）")
        # BP-8 7d（2026-11-16，BP7D-MODEL，additive）：原生消息 `data.model` 有源
        # （readmodel `list_messages` ← `rm_message.data.model`，assistant 为 str），
        # 旧消费者 Cherry 读 `record.model.id`。仅搬运、不伪造：
        #   str(非空) -> {"id": model}；dict -> 原样；缺失/空串/非 str|dict -> 不写。
        # 不读消息顶层 `model`（那是 `msg.model` 语义，与 native `data.model` 不同源）。
        raw_data = raw.get("data")
        native_model = raw_data.get("model") if isinstance(raw_data, dict) else None
        if isinstance(native_model, str):
            if native_model:
                item["model"] = {"id": native_model}
        elif isinstance(native_model, dict):
            item["model"] = native_model
        seq = raw.get("seq")
        if isinstance(seq, int) and not isinstance(seq, bool):
            item["seq"] = seq
        role = raw.get("role")
        if isinstance(role, str) and role:
            item["role"] = role
        projected.append(item)

    def _compat_order_key(message: dict) -> tuple:
        # 最新在前：created_ms 降序；等毫秒 tie 用 seq 降序（否则稳定排序保留
        # 读面 seq 升序 = 旧→新，tie 段与 newest-first 语义反转，rewind 边界会取旧 user）。
        seq = message.get("seq")
        seq_key = seq if isinstance(seq, int) and not isinstance(seq, bool) else -1
        return (_kernel_cfg._message_created_ms(message), seq_key)

    projected.sort(key=_compat_order_key, reverse=True)
    return projected


def _bp2_event_id(raw: Any) -> str:
    if isinstance(raw, dict):
        for key in ("event_id", "id"):
            value = raw.get(key)
            if isinstance(value, str) and value:
                return value
    return ""


def _bp2_event_seq(raw: Any) -> Optional[int]:
    if isinstance(raw, dict):
        seq = raw.get("seq")
        if isinstance(seq, int) and not isinstance(seq, bool):
            return seq
    return None


def _bp2_raw_session_id(raw: Any) -> str:
    if isinstance(raw, dict):
        for key in ("aggregate_id", "aggregateId", "sessionID", "sessionId"):
            value = raw.get(key)
            if isinstance(value, str) and value:
                return value
        data = raw.get("data")
        if isinstance(data, dict):
            for key in ("aggregate_id", "aggregateId", "sessionID", "sessionId"):
                value = data.get(key)
                if isinstance(value, str) and value:
                    return value
    return ""


def _bp2_live_session_id(event: Any) -> str:
    """归一化 SSE 事件（{id,type,data}）的会话归属；无法归属返回空串（不得跨会话泄漏）。"""
    if not isinstance(event, dict):
        return ""
    top = _bp2_raw_session_id(event)
    if top:
        return top
    data = event.get("data")
    if isinstance(data, dict):
        return _bp2_raw_session_id(data)
    return ""


def _bp2_sse_frame(event_id: Optional[str], event_type: Optional[str], payload: Any) -> bytes:
    lines: list = []
    if isinstance(event_id, str) and event_id:
        lines.append(f"id: {event_id}")
    if isinstance(event_type, str) and event_type:
        lines.append(f"event: {event_type}")
    lines.append("data: " + json.dumps(payload, ensure_ascii=False))
    return ("\n".join(lines) + "\n\n").encode("utf-8")


class _NativeMappedEvent(dict):
    """内部事件容器：保留来自 raw durable 行的 cursor 元数据（不进入 JSON 帧）。"""

    __slots__ = ("raw_event_id", "raw_session_id", "raw_seq", "raw_appended_at_ms")


class _TrackedFrame(dict):
    """下游帧内部容器：携带源 raw 事件 cursor 元数据（JSON 序列化仅输出 items）。"""

    __slots__ = ("_cursor_meta",)


class _SseFrame(bytes):
    """队列中的 SSE 字节帧：属性携带 cursor 元数据，等待下游写成功后再提交游标。"""


def _event_cursor_meta(event: Any) -> Optional[dict]:
    """提取事件对应的 raw cursor 元数据（优先内部属性，回退 event 字段）。"""
    if not isinstance(event, dict):
        return None
    eid = getattr(event, "raw_event_id", None)
    sid = getattr(event, "raw_session_id", None)
    seq = getattr(event, "raw_seq", None)
    ms = getattr(event, "raw_appended_at_ms", None)
    if not isinstance(eid, str) or not eid:
        eid = _bp2_event_id(event)
    if not isinstance(sid, str) or not sid:
        sid = _bp2_live_session_id(event)
    if not isinstance(seq, int) or isinstance(seq, bool):
        seq = _bp2_event_seq(event)
        if seq is None:
            data = event.get("data")
            if isinstance(data, dict):
                raw_seq = data.get("seq")
                if isinstance(raw_seq, int) and not isinstance(raw_seq, bool):
                    seq = raw_seq
    if isinstance(seq, bool) or not isinstance(seq, int):
        seq = None
    if not isinstance(ms, int) or isinstance(ms, bool):
        ms = event.get("appended_at_ms")
        if not isinstance(ms, int) or isinstance(ms, bool):
            ms = None
    if not eid and not sid:
        return None
    return {
        "event_id": eid or None,
        "sid": sid or None,
        "seq": seq,
        "appended_at_ms": ms,
    }


def _attach_frame_cursor_meta(frame: Any, meta: Optional[dict]) -> Any:
    if not isinstance(frame, dict) or not meta:
        return frame
    wrapped = _TrackedFrame(frame)
    wrapped._cursor_meta = meta
    return wrapped


def _wrap_mapped_event(event: Any, raw: Any) -> Any:
    """包装 adapter 映射事件，附带 raw durable 行 cursor（mapped 帧丢 seq 不影响跟踪）。"""
    if not isinstance(event, dict):
        return event
    wrapped = _NativeMappedEvent(event)
    raw_sid = _bp2_raw_session_id(raw)
    raw_seq = _bp2_event_seq(raw)
    raw_ms = raw.get("appended_at_ms") if isinstance(raw, dict) else None
    wrapped.raw_event_id = _bp2_event_id(raw) or _bp2_event_id(event)
    wrapped.raw_session_id = raw_sid or _bp2_live_session_id(event)
    if not isinstance(raw_seq, int) or isinstance(raw_seq, bool):
        data = event.get("data") if isinstance(event.get("data"), dict) else {}
        seq_val = data.get("seq")
        raw_seq = seq_val if isinstance(seq_val, int) and not isinstance(seq_val, bool) else None
    wrapped.raw_seq = raw_seq
    wrapped.raw_appended_at_ms = raw_ms if isinstance(raw_ms, int) and not isinstance(raw_ms, bool) else None
    return wrapped


class _NativeMappedEventStream:
    """桥全局事件流句柄：原生 durable `/api/event` 行 -> 既有下游事件形状。

    桥不再消费 legacy compat `/event`（每次建连从 seq 0 全量回放历史）。本包装
    直接消费原生 durable 行，经 adapter `map_native_event_row`（= kernel compat
    payload + `_normalize_event` + `_map_v1_event`）产出与旧通道逐字段一致的事件；
    同时记录 Last-Event-ID 锚点与每会话 raw 游标，供重连接续。
    """

    # 2026-12-17：fresh tail 流上早于建连超过该阈值的 raw 行 = 内核误回放历史帧（事故：
    # tail=1 冷启动快照为空退化为全量回放），必须在桥侧丢弃，不得进入合成器/治理/下游。
    # 无年龄上限豁免：任意早于建连 >5s 的历史帧一律丢弃（测试夹具用 connected_at_ms 注入时钟）。
    _TAIL_REPLAY_GRACE_MS = 5000

    def __init__(self, inner: EventStreamHandle,
                 initial_event_id: Optional[str] = None,
                 prelude_raw: Optional[list] = None,
                 tail_fresh: bool = False,
                 connected_at_ms: Optional[int] = None) -> None:
        self._inner = inner
        self.last_seen_event_id: Optional[str] = initial_event_id or None
        self.raw_cursors: dict = {}
        self._called_seen: set = set()
        self._prelude_raw: list = list(prelude_raw or [])
        self._seen_raw_ids: set = set()
        self._tail_fresh = bool(tail_fresh and not initial_event_id)
        if isinstance(connected_at_ms, int) and not isinstance(connected_at_ms, bool):
            self._connected_at_ms = connected_at_ms
        else:
            self._connected_at_ms = int(time.time() * 1000)
        self.replayed_skipped = 0

    def _is_old_replayed_raw(self, raw: Any) -> bool:
        if not self._tail_fresh or not isinstance(raw, dict):
            return False
        ms = raw.get("appended_at_ms")
        if not isinstance(ms, int) or isinstance(ms, bool):
            return False
        age = self._connected_at_ms - ms
        return age > self._TAIL_REPLAY_GRACE_MS

    def prepend_raw(self, rows: list) -> None:
        if rows:
            self._prelude_raw.extend(rows)

    @property
    def response(self):
        return getattr(self._inner, "response", None)

    @property
    def last_stream_activity_monotonic(self) -> float:
        value = getattr(self._inner, "last_stream_activity_monotonic", 0.0)
        return float(value) if isinstance(value, (int, float)) else 0.0

    def _accept_raw(self, raw: Any) -> bool:
        if not isinstance(raw, dict):
            return True
        event_id = _bp2_event_id(raw)
        if event_id:
            if event_id in self._seen_raw_ids:
                return False
            self._seen_raw_ids.add(event_id)
            if len(self._seen_raw_ids) > 20000:
                self._seen_raw_ids.clear()
            self.last_seen_event_id = event_id
        sid = _bp2_raw_session_id(raw)
        seq = _bp2_event_seq(raw)
        if sid and isinstance(seq, int) and not isinstance(seq, bool):
            if seq > self.raw_cursors.get(sid, -1):
                self.raw_cursors[sid] = seq
        return True

    async def aiter(self):
        while self._prelude_raw:
            raw = self._prelude_raw.pop(0)
            # 2026-12-17：tail_fresh 句柄上的 prelude（remembered 锚点补偿）同样不得注入
            # 历史回放帧（400 回落路径已在 _sse_flow 显式清空 auto_resume_cursors，此处再兜底）。
            if self._is_old_replayed_raw(raw):
                self.replayed_skipped += 1
                continue
            if not self._accept_raw(raw):
                continue
            for event in _kernel_cfg.map_native_event_row(raw, self._called_seen):
                yield _wrap_mapped_event(event, raw)
        async for raw in self._inner.aiter_raw():
            # 2026-12-17：先判回放丢弃，再 _accept_raw——被丢弃的历史帧不得推进
            # last_seen_event_id/raw_cursors（否则重连锚点被旧历史污染）。
            if self._is_old_replayed_raw(raw):
                self.replayed_skipped += 1
                continue
            if not self._accept_raw(raw):
                continue
            for event in _kernel_cfg.map_native_event_row(raw, self._called_seen):
                yield _wrap_mapped_event(event, raw)

    async def aclose(self) -> None:
        await self._inner.aclose()


def _remember_global_cursor_meta(server_obj: Any, meta: Optional[dict]) -> None:
    """桥侧记住已确认交付的全局流 raw event_id / per-session 游标 / 锚点元数据（有界）。"""
    if server_obj is None or not isinstance(meta, dict):
        return
    eid = meta.get("event_id")
    sid = meta.get("sid")
    seq = meta.get("seq")
    if not eid and not sid:
        return
    lock = getattr(server_obj, "_global_sse_cursor_lock", None)
    if lock is None:
        lock = threading.Lock()
        try:
            setattr(server_obj, "_global_sse_cursor_lock", lock)
        except Exception:  # noqa: BLE001
            lock = None
    try:
        if lock is not None:
            lock.acquire()
        if isinstance(eid, str) and eid:
            setattr(server_obj, "_global_sse_last_event_id", eid)
        if sid and isinstance(seq, int) and not isinstance(seq, bool):
            cursors = getattr(server_obj, "_global_sse_cursors", None)
            if not isinstance(cursors, dict):
                cursors = {}
                setattr(server_obj, "_global_sse_cursors", cursors)
            if seq > int(cursors.get(sid, -1)):
                cursors[sid] = int(seq)
            while len(cursors) > 4096:
                cursors.pop(next(iter(cursors)), None)
        if isinstance(eid, str) and eid:
            anchor = {
                "event_id": eid,
                "sid": sid if isinstance(sid, str) and sid else None,
                "seq": seq if isinstance(seq, int) and not isinstance(seq, bool) else None,
            }
            setattr(server_obj, "_global_sse_last_anchor", anchor)
    finally:
        if lock is not None:
            try:
                lock.release()
            except RuntimeError:
                pass


def _remember_global_event_cursor(server_obj: Any, event: Any) -> None:
    """兼容入口：从事件（内部属性优先）提取 cursor 元数据并提交。"""
    _remember_global_cursor_meta(server_obj, _event_cursor_meta(event))


def _snapshot_global_resume_anchor(server_obj: Any) -> Optional[dict]:
    if server_obj is None:
        return None
    lock = getattr(server_obj, "_global_sse_cursor_lock", None)
    try:
        if lock is not None:
            lock.acquire()
        anchor = getattr(server_obj, "_global_sse_last_anchor", None)
        if isinstance(anchor, dict):
            return dict(anchor)
        last_id = getattr(server_obj, "_global_sse_last_event_id", None)
        if isinstance(last_id, str) and last_id:
            return {"event_id": last_id, "sid": None, "seq": None}
    finally:
        if lock is not None:
            try:
                lock.release()
            except RuntimeError:
                pass
    return None


def _snapshot_global_resume_cursors(server_obj: Any, max_sessions: int = 32) -> list:
    if server_obj is None:
        return []
    cursors = getattr(server_obj, "_global_sse_cursors", None)
    if not isinstance(cursors, dict) or not cursors:
        return []
    lock = getattr(server_obj, "_global_sse_cursor_lock", None)
    try:
        if lock is not None:
            lock.acquire()
        items = list(cursors.items())
    finally:
        if lock is not None:
            try:
                lock.release()
            except RuntimeError:
                pass
    out = []
    for sid, seq in items[-max(1, int(max_sessions)):]:
        if isinstance(sid, str) and sid and isinstance(seq, int) \
                and not isinstance(seq, bool) and seq >= -1:
            out.append((sid, int(seq)))
    return out


async def _global_resume_prelude(server_obj: Any, *, budget_s: float = 2.5,
                                 max_sessions: int = 32,
                                 anchor_meta: Optional[dict] = None) -> list:
    """R1：桥侧有界缺口补偿（按 per-session 游标补读断窗 raw 行）。

    用于全局流续接（下游无 Last-Event-ID 时同进程隐性续接，或显式
    Last-Event-ID 与记录锚点一致时）：按游标单会话 after_seq 有界续读（不扫历史），
    并发有界（≤8），返回 raw 行列表供映射后先于 live 转发。
    严格排除已交付锚点及同会话 ≤ anchor seq / ≤ per-session 游标的行（防重复投递）。
    """
    snapshot = _snapshot_global_resume_cursors(server_obj, max_sessions=max_sessions)
    if not snapshot:
        return []
    cursor_map = {sid: int(cur) for sid, cur in snapshot}
    anchor_id = (anchor_meta or {}).get("event_id") if isinstance(anchor_meta, dict) else None
    anchor_sid = (anchor_meta or {}).get("sid") if isinstance(anchor_meta, dict) else None
    anchor_seq = (anchor_meta or {}).get("seq") if isinstance(anchor_meta, dict) else None
    sem = asyncio.Semaphore(8)
    budget = max(0.05, float(budget_s))
    try:
        replay_client = _kernel_cfg._get_shared_client(
            _kernel_cfg.SSE_TIMEOUT, _kernel_cfg.KERNEL_SSE_LIMITS)
    except Exception:  # noqa: BLE001
        replay_client = None

    async def _one(sid: str, cursor: int) -> list:
        async with sem:
            try:
                events, _drained, truncated = await asyncio.wait_for(
                    _kernel_cfg._tx_replay_raw_events(
                        sid, int(cursor), client=replay_client, idle_s=0.25),
                    timeout=min(3.0, budget),
                )
            except Exception:  # noqa: BLE001 —— 补偿失败不阻断重连 live
                return []
        if truncated:
            return []
        out: list = []
        for raw in events or []:
            if not isinstance(raw, dict):
                continue
            raw_sid = _bp2_raw_session_id(raw)
            if raw_sid and raw_sid != sid:
                continue
            out.append(raw)
        return out

    try:
        batches = await asyncio.wait_for(
            asyncio.gather(*(_one(sid, cur) for sid, cur in snapshot)),
            timeout=budget + 0.2,
        )
    except Exception:  # noqa: BLE001 —— 总体预算内失败不阻断 live
        return []
    rows: list = []
    seen_ids: set = set()
    for batch in batches:
        for raw in batch:
            if not isinstance(raw, dict):
                continue
            eid = _bp2_event_id(raw)
            sid = _bp2_raw_session_id(raw)
            seq = _bp2_event_seq(raw)
            if isinstance(eid, str) and eid:
                if isinstance(anchor_id, str) and anchor_id and eid == anchor_id:
                    continue  # 锚点自身已送达，禁止重复投递
                if eid in seen_ids:
                    continue
                seen_ids.add(eid)
            if sid and isinstance(seq, int) and not isinstance(seq, bool):
                if sid in cursor_map and seq <= cursor_map[sid]:
                    continue  # 该会话游标内已交付
                if (isinstance(anchor_sid, str) and sid == anchor_sid
                        and isinstance(anchor_seq, int)
                        and not isinstance(anchor_seq, bool)
                        and seq <= anchor_seq):
                    continue  # 同锚点会话 ≤ anchor seq 已送达
            rows.append(raw)
    return rows


async def connect_event_stream(
    *, last_event_id: Optional[str] = None,
) -> _NativeMappedEventStream:
    """桥全局事件流上游连接：原生 durable `/api/event`（tail/live）。

    - 首次无锚点：`tail=1`（内核按已有会话 head 快照起读，不回放历史；新建
      aggregate 仍从 seq 0 自然送达）；
    - 重连有锚点：`Last-Event-ID` 跨聚合续接（内核 live 游标 + head 快照兜底，
      不回放历史且接续断窗；锚点失效 HTTP 400 由调用方回落 tail）。

    保留旧函数名以兼容既有调用/测试 monkeypatch；legacy `/event` 不再使用。
    """
    inner = await _kernel_cfg.connect_native_event_stream(
        last_event_id=last_event_id,
        tail=(not last_event_id),
    )
    return _NativeMappedEventStream(
        inner,
        initial_event_id=last_event_id,
        tail_fresh=not last_event_id,
    )


def _bp2_replay_cursor_problem(events: list, baseline: int) -> Optional[str]:
    """单会话重放连续性：seq 必须从 baseline+1 起严格连续（不跳洞、不重复）。

    S2（BP-2 复核）：重复 seq 是契约违规（同一会话 seq 必须唯一），必须显式
    409 `TX_REPLAY_GAP`，不得 `continue` 静默吞掉（event_id 去重只覆盖同 id，
    不覆盖「同 seq 不同 id」的分叉）。
    """
    expected = int(baseline) + 1
    seen: set = set()
    for raw in events:
        seq = _bp2_event_seq(raw)
        if seq is None:
            return "replay 帧缺少合法 seq"
        if seq <= baseline:
            continue
        if seq in seen:
            return f"replay seq 重复: {seq}（同一会话 seq 必须唯一）"
        seen.add(seq)
        if seq != expected:
            return f"replay 存在空洞：期望 seq={expected}，实际 {seq}"
        expected = seq + 1
    return None


class _Bp2BoundedIds:
    """有界去重集合（SSE replay/live 同 id 不重复投递；防长连接无界增长）。"""

    def __init__(self, max_items: int = _BP2_MAX_DEDUPE) -> None:
        self._set: set = set()
        self._order: deque = deque()
        self._max = max(1, int(max_items))

    def __contains__(self, item: Any) -> bool:
        return item in self._set

    def add(self, item: str) -> None:
        if not item or item in self._set:
            return
        self._set.add(item)
        self._order.append(item)
        while len(self._order) > self._max:
            self._set.discard(self._order.popleft())


# ---- BP-3（F701-a W8，2026-11-16）：terminal 字段不丢（兼容 additive / 原生 envelope） ---
# 写面：仅本文件追加。终端语义唯一生产者 = TX/核（TerminalEvent/TerminalView）。
# 本层只做投影，不新增终止语义、不建第二真相：
#   1) 兼容视图 `session.idle` + additive `terminal` 对象（字段逐项保留，不压成 idle 布尔）；
#   2) `confirmed_at` 只取核终止事件已确认时刻（显式 confirmed_at 优先；缺失时由
#      envelope `appended_at_ms` 派生）；**绝不**把 accepted_at 当 confirmed；
#   3) exactly-once：同会话 terminal 只投影一次；terminal 之后的核事件不投影，报
#      `bridge.post_terminal_event`（交 INT/TX 归因）。
# 缺 V2 必需字段 -> fail-closed：不发 compat idle、不伪造 confirmed；发
# `bridge.terminal_projection_unavailable` 诊断（旧消费者忽略未知 type）。
# 说明：`_tx_terminal_view_from_event` 为 adapter 私有只读面（同包先例见 BP-2），
# 复用单一 TX 投影，避免桥自造 TerminalView（FC-BP-3 3f）。
_BP3_TERMINAL_REASONS = frozenset({"completed", "interrupted", "failed"})
_BP3_POST_TERMINAL_TYPE = "bridge.post_terminal_event"
_BP3_PROJECTION_UNAVAILABLE_TYPE = "bridge.terminal_projection_unavailable"
_BP3_MAX_TRACKED_SESSIONS = 10000


def _bp3_field(raw: Any, key: str) -> Any:
    """事件字段读取：data 优先、顶层回退（与 adapter `_tx_event_field` 同口径）。"""
    if not isinstance(raw, dict):
        return None
    data = raw.get("data")
    if isinstance(data, dict) and key in data:
        return data[key]
    return raw.get(key)


def _bp3_iso_from_ms(value: Any) -> Optional[str]:
    """epoch ms -> RFC3339 UTC（毫秒精度）；非 int 返回 None（不猜）。"""
    if isinstance(value, bool) or not isinstance(value, int):
        return None
    from datetime import datetime, timezone
    return datetime.fromtimestamp(value / 1000.0, tz=timezone.utc).isoformat(
        timespec="milliseconds").replace("+00:00", "Z")


def _bp3_iso_to_ms(value: Any) -> Optional[int]:
    """RFC3339 UTC -> epoch ms（仅用于时间顺序校验；不可解析返回 None，不猜）。"""
    if not isinstance(value, str) or not value:
        return None
    from datetime import datetime
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return int(parsed.timestamp() * 1000)


def _bp3_compat_terminal(session_id: str, raw: Any) -> tuple:
    """`session.terminal` -> (compat terminal 对象, 失败原因)。

    - 复用 adapter 单一 TX 投影（`_tx_terminal_view_from_event`），桥不自造 TerminalView；
    - 非 durable / seq 不一致 / 缺 V2 必需字段 -> fail-closed（不伪造 confirmed）；
    - `confirmed_at` 绝不用 accepted_at 顶替。
    """
    if not isinstance(raw, dict) or raw.get("type") != "session.terminal":
        return None, "非 session.terminal"
    try:
        view = _kernel_cfg._tx_terminal_view_from_event(session_id, raw)
    except Exception as exc:  # noqa: BLE001 —— TX 投影失败一律 fail-closed
        return None, f"{type(exc).__name__}: {exc}"
    if not isinstance(view, dict):
        return None, "TerminalView 非 object"

    event_id = _bp3_field(raw, "event_id") or _bp2_event_id(raw)
    seq = raw.get("seq")
    if not (isinstance(event_id, str) and event_id):
        return None, "terminal event 缺 event_id"
    if not isinstance(seq, int) or isinstance(seq, bool):
        return None, "terminal event 缺合法 seq"
    if view.get("terminal_event_id") != event_id:
        return None, "terminal_event_id 与 event_id 不一致"
    if view.get("seq") != seq:
        return None, f"TerminalView.seq {view.get('seq')!r} != event seq {seq!r}"
    if view.get("reason") not in _BP3_TERMINAL_REASONS:
        return None, f"terminal.reason 非法: {view.get('reason')!r}"
    if view.get("confirmed") is not True or view.get("status") != "confirmed":
        return None, "终止未确认（不得伪造 confirmed）"

    explicit_confirmed = _bp3_field(raw, "confirmed_at")
    if isinstance(explicit_confirmed, str) and explicit_confirmed:
        confirmed_at = explicit_confirmed
        confirmed_source = "event.confirmed_at"
    else:
        derived = _bp3_iso_from_ms(_bp3_field(raw, "appended_at_ms"))
        if not derived:
            return None, "confirmed_at 不可得（accepted_at 不得充当 confirmed）"
        confirmed_at = derived
        confirmed_source = "envelope.appended_at_ms"

    accepted_at = view.get("accepted_at")
    confirmed_ms = _bp3_iso_to_ms(confirmed_at)
    accepted_ms = _bp3_iso_to_ms(accepted_at)
    if confirmed_ms is not None and accepted_ms is not None and confirmed_ms < accepted_ms:
        return None, "confirmed_at < accepted_at（accepted≠confirmed 顺序违反）"

    data = raw.get("data") if isinstance(raw.get("data"), dict) else {}
    terminal = dict(view)
    terminal.update({
        "event_id": event_id,
        "terminal_seq": seq,
        "terminal_reason": view.get("reason"),
        "confirmed_at": confirmed_at,
        "confirmed_at_source": confirmed_source,
        "accepted_at_ms": accepted_ms,
        "interrupt_id": data.get("interrupt_id"),
        "final_message_id": data.get("final_message_id"),
        "failed_shard_id": data.get("failed_shard_id"),
        "error_details": data.get("error_details"),
    })
    for key in ("actor", "state"):
        terminal[key] = data.get(key)
    terminal["attribution_unavailable"] = not all(
        isinstance(terminal.get(key), str) and terminal.get(key)
        for key in ("actor", "state", "cause"))
    terminal["scope_unavailable"] = not isinstance(terminal.get("scope"), dict) \
        or not terminal.get("scope")
    return terminal, None


def _bp3_compat_idle_frame(session_id: str, raw: dict, terminal: dict) -> dict:
    """兼容回合终态 `session.idle`（携带 additive `terminal`，事件身份沿用核、不重编号）。"""
    event_id = terminal.get("event_id")
    seq = terminal.get("seq")
    reason = terminal.get("reason")
    confirmed_at = terminal.get("confirmed_at")
    frame: dict = {
        "id": event_id,
        "event_id": event_id,
        "type": "session.idle",
        "source_type": "session.terminal",
        "sessionID": session_id,
        "aggregate_id": session_id,
        "seq": seq,
        "durable": True,
        "terminal_reason": reason,
        "terminal_event_id": event_id,
        "confirmed_at": confirmed_at,
        "data": {
            "sessionID": session_id,
            "seq": seq,
            "terminal_reason": reason,
            "terminal_event_id": event_id,
            "confirmed_at": confirmed_at,
            "terminal": terminal,
        },
        "terminal": terminal,
    }
    appended = _bp3_field(raw, "appended_at_ms")
    if isinstance(appended, int) and not isinstance(appended, bool):
        frame["appended_at_ms"] = appended
    return frame


def _bp3_native_terminal_problem(raw: Any) -> Optional[str]:
    """原生 `session.terminal` envelope 最小契约（terminal_seq 必须等于 seq）。"""
    if not isinstance(raw, dict) or raw.get("type") != "session.terminal":
        return None
    event_id = _bp2_event_id(raw)
    if not (isinstance(event_id, str) and event_id):
        return "terminal 事件缺 event_id"
    seq = raw.get("seq")
    if not isinstance(seq, int) or isinstance(seq, bool):
        return "terminal 事件缺合法 seq"
    terminal_seq = _bp3_field(raw, "terminal_seq")
    if not isinstance(terminal_seq, int) or isinstance(terminal_seq, bool):
        return "terminal 事件缺 terminal_seq"
    if terminal_seq != seq:
        return f"terminal_seq {terminal_seq} != seq {seq}（不得静默修正）"
    if raw.get("durable") is not True:
        return "terminal 事件必须 durable=true"
    if not (_bp3_field(raw, "confirmed_at")
            or _bp3_field(raw, "appended_at_ms") is not None):
        return "terminal 事件缺 confirmed_at/appended_at_ms"
    return None


_BP3_COMPAT_TERMINAL_REQUIRED = (
    "transaction_id",
    "terminal_id",
    "terminal_event_id",
    "reason",
    "confirmed_at",
    "seq",
    "fencing_token",
    "scope",
    "cascade",
)


def _bp3_is_terminal_bearing(event: Any) -> bool:
    """是否为「承载终止」的事件：原生 `session.terminal` 或 compat terminal-bearing idle。

    TX-MAP（W10）采用**单一 compat 输出**：adapter 把 `session.terminal` 映射为
    `session.idle`（`source_type="session.terminal"` + `data.terminal` / 帧级 `terminal`），
    不再同时发原始 terminal。桥必须两条输入路径都能识别（legacy/其他生产者仍可发原始
    `session.terminal`），且 **不得双发 idle**（exactly-once 仍按 session 一次）。
    """
    if not isinstance(event, dict):
        return False
    if event.get("type") == "session.terminal":
        return True
    if event.get("type") != "session.idle":
        return False
    if event.get("source_type") == "session.terminal":
        return True
    if isinstance(event.get("terminal"), dict):
        return True
    data = event.get("data")
    return isinstance(data, dict) and isinstance(data.get("terminal"), dict)


def _bp3_compat_frame_terminal(event: Any) -> dict:
    """取 compat idle 的 `terminal` 对象（帧级优先、`data.terminal` 回退）。"""
    if not isinstance(event, dict):
        return {}
    terminal = event.get("terminal")
    if isinstance(terminal, dict):
        return terminal
    data = event.get("data")
    if isinstance(data, dict) and isinstance(data.get("terminal"), dict):
        return data["terminal"]
    return {}


def _bp3_compat_frame_problem(event: Any, session_id: str) -> Optional[str]:
    """compat terminal-bearing `session.idle` 的 V2 字段/不变量校验（fail-closed）。

    与 `_bp3_compat_terminal` 同等判据：字段逐项、`confirmed` 三元、accepted≠confirmed、
    `terminal_seq == seq`；缺 V2 必需字段 -> 不可采用（调用方不转发、不伪造 confirmed）。
    """
    terminal = _bp3_compat_frame_terminal(event)
    if not terminal:
        return "terminal 对象缺失"
    missing = [key for key in _BP3_COMPAT_TERMINAL_REQUIRED
               if terminal.get(key) is None]
    if missing:
        return f"terminal 缺 V2 必需字段: {missing}"
    event_id = terminal.get("terminal_event_id")
    if not (isinstance(event_id, str) and event_id):
        return "terminal_event_id 非法"
    frame_id = event.get("event_id") or event.get("id")
    if isinstance(frame_id, str) and frame_id and frame_id != event_id:
        return "帧 event_id 与 terminal_event_id 不一致"
    seq = terminal.get("seq")
    if not isinstance(seq, int) or isinstance(seq, bool):
        return "terminal.seq 非法"
    frame_seq = event.get("seq")
    if isinstance(frame_seq, int) and not isinstance(frame_seq, bool) and frame_seq != seq:
        return f"帧 seq {frame_seq} != terminal.seq {seq}"
    terminal_seq = terminal.get("terminal_seq")
    if isinstance(terminal_seq, int) and not isinstance(terminal_seq, bool) \
            and terminal_seq != seq:
        return f"terminal_seq {terminal_seq} != seq {seq}"
    if terminal.get("reason") not in _BP3_TERMINAL_REASONS:
        return f"terminal.reason 非法: {terminal.get('reason')!r}"
    if terminal.get("confirmed") is not True or terminal.get("status") != "confirmed":
        return "终止未确认（不得伪造 confirmed）"
    if terminal.get("integrity") != "verified":
        return "terminal.integrity != verified"
    confirmed_at = terminal.get("confirmed_at") or event.get("confirmed_at")
    if not (isinstance(confirmed_at, str) and confirmed_at):
        return "confirmed_at 缺失"
    frame_confirmed = event.get("confirmed_at")
    if isinstance(frame_confirmed, str) and frame_confirmed \
            and frame_confirmed != confirmed_at:
        return "帧 confirmed_at 与 terminal.confirmed_at 不一致"
    confirmed_ms = _bp3_iso_to_ms(confirmed_at)
    accepted_ms = _bp3_iso_to_ms(terminal.get("accepted_at"))
    if confirmed_ms is not None and accepted_ms is not None and confirmed_ms < accepted_ms:
        return "confirmed_at < accepted_at（accepted≠confirmed 顺序违反）"
    terminal_sid = terminal.get("session_id")
    if isinstance(terminal_sid, str) and terminal_sid and terminal_sid != session_id:
        return "terminal.session_id 与会话不一致"
    return None


def _bp3_state_terminal_problem(view: Any) -> Optional[str]:
    """`/state` 终止字段一致性（accepted ≠ confirmed；confirmed 字段逐项齐）。"""
    if not isinstance(view, dict):
        return None
    terminal = view.get("terminal")
    if not isinstance(terminal, dict):
        return None
    confirmed = view.get("terminal_confirmed")
    confirmed_at = view.get("confirmed_at")
    accepted_at = view.get("accepted_at")
    if confirmed is not True:
        if confirmed_at is not None:
            return "非 confirmed 却携带 confirmed_at（accepted≠confirmed 混淆）"
        if terminal.get("confirmed_at") is not None:
            return "未确认 terminal 却携带 terminal.confirmed_at"
        return None
    if terminal.get("status") != "confirmed":
        return f"terminal_confirmed=true 但 terminal.status={terminal.get('status')!r}"
    if terminal.get("confirmed") is not True:
        return "terminal_confirmed=true 但 terminal.confirmed!=true"
    if terminal.get("integrity") != "verified":
        return "terminal_confirmed=true 但 integrity!=verified"
    if terminal.get("reason") not in _BP3_TERMINAL_REASONS:
        return f"terminal.reason 非法: {terminal.get('reason')!r}"
    event_id = terminal.get("terminal_event_id")
    if not (isinstance(event_id, str) and event_id):
        return "confirmed terminal 缺 terminal_event_id"
    seq = terminal.get("seq")
    if not isinstance(seq, int) or isinstance(seq, bool):
        return "confirmed terminal 缺 seq"
    token = terminal.get("fencing_token")
    if not isinstance(token, int) or isinstance(token, bool) or token < 1:
        return "confirmed terminal 缺合法 fencing_token"
    term_confirmed_at = terminal.get("confirmed_at")
    if isinstance(term_confirmed_at, str) and term_confirmed_at:
        if isinstance(confirmed_at, str) and confirmed_at \
                and term_confirmed_at != confirmed_at:
            return "terminal.confirmed_at 与 view.confirmed_at 不一致"
    elif not (isinstance(confirmed_at, str) and confirmed_at):
        return "confirmed terminal 缺 confirmed_at"
    confirmed_ms = _bp3_iso_to_ms(confirmed_at or term_confirmed_at)
    accepted_ms = _bp3_iso_to_ms(accepted_at)
    if confirmed_ms is not None and accepted_ms is not None and confirmed_ms < accepted_ms:
        return "confirmed_at < accepted_at（accepted≠confirmed 顺序违反）"
    return None


# ---- BP-8（F701-a W10）：compat/native 同行事实对账（只读；不建第二真相） ----------
# 冲突语义（spec §八-7）：同一 `event_id` / `seq` 的 compat（terminal-bearing
# `session.idle`）与 native（原始 `session.terminal`）事实字段不一致 -> 停止投影、
# 显式升级、双方原文保留、会话标 current_undecidable；不同事件（id/seq 不同）的
# 重复 terminal 仍走 `bridge.post_terminal_event`（exactly-once，不误报冲突）。
_BP8_CONFLICT_TYPE = "bridge.compat_native_conflict"
_BP8_CONFLICT_CODE = "BRIDGE_COMPAT_NATIVE_CONFLICT"
_BP8_CONFLICT_FIELDS = ("event_id", "seq", "reason", "confirmed_at", "terminal_event_id")


def _bp8_payload_copy(event: Any) -> Any:
    """保留冲突双方**完整原文**（JSON 深拷贝；不可序列化时退回浅拷贝）。

    只用于审计/升级帧，不参与投影、不作真值；避免后续流处理改写到已保留的原文。
    """
    if not isinstance(event, dict):
        return event
    try:
        return json.loads(json.dumps(event, ensure_ascii=False))
    except (TypeError, ValueError):
        return dict(event)


def _bp8_view_kind(event: Any) -> str:
    """冲突侧视图：raw `session.terminal` = native；compat terminal-bearing = compat。"""
    if not isinstance(event, dict):
        return "unknown"
    if event.get("type") == "session.terminal":
        return "native"
    if _bp3_is_terminal_bearing(event):
        return "compat"
    return "unknown"


def _bp8_terminal_descriptor(event: Any) -> dict:
    """提取终止事件身份+事实（raw envelope / compat idle 两路径统一）。

    只读派生，不做投影；字段缺失写 None（不猜、不补默认值）。
    """
    if not isinstance(event, dict):
        return {}
    if event.get("type") == "session.terminal":
        session_id = _bp2_live_session_id(event)
        terminal, _reason = _bp3_compat_terminal(session_id, event)
        terminal = terminal if isinstance(terminal, dict) else {}
        seq = terminal.get("seq")
        if not isinstance(seq, int) or isinstance(seq, bool):
            seq = _bp2_event_seq(event)
        return {
            "event_id": terminal.get("event_id") or _bp2_event_id(event),
            "seq": seq,
            "reason": terminal.get("reason"),
            "confirmed_at": terminal.get("confirmed_at"),
            "terminal_event_id": terminal.get("terminal_event_id"),
        }
    terminal = _bp3_compat_frame_terminal(event)
    if not terminal:
        return {}
    seq = terminal.get("seq")
    if not isinstance(seq, int) or isinstance(seq, bool):
        seq = _bp2_event_seq(event)
    return {
        "event_id": terminal.get("terminal_event_id") or _bp2_event_id(event),
        "seq": seq,
        "reason": terminal.get("reason") or event.get("terminal_reason"),
        "confirmed_at": terminal.get("confirmed_at") or event.get("confirmed_at"),
        "terminal_event_id": terminal.get("terminal_event_id"),
    }


def _bp8_terminal_conflict_problem(first: Any, current: Any) -> Optional[str]:
    """同事件（event_id 或 seq 相同）但事实字段不一致 -> 冲突描述；否则 None。"""
    if not isinstance(first, dict) or not isinstance(current, dict):
        return None
    first_id = first.get("event_id")
    current_id = current.get("event_id")
    same_id = bool(first_id) and first_id == current_id
    first_seq = first.get("seq")
    current_seq = current.get("seq")
    same_seq = (isinstance(first_seq, int) and not isinstance(first_seq, bool)
                and first_seq == current_seq)
    if not (same_id or same_seq):
        return None
    fields = [key for key in _BP8_CONFLICT_FIELDS
              if first.get(key) != current.get(key)]
    if not fields:
        return None
    return "compat/native terminal 同事件事实不一致: " + ", ".join(fields)


def _bp3_run_scope(session_id: str, event: Any) -> Optional[str]:
    """事件所属 run 标识（`"rs<run_start_seq>"`）；不可判定 -> None（契约 A/D）。

    run 身份 = 「事件 seq 严格大于当前 run 起点」。C3-FIX：起点解析 = **核值优先、
    BP-4 回退、两者皆无 -> None**（不伪造 0）。核值来自显式 `/state` 出口缓存，
    **终态判定不预读 `/state`**（不复活白付）。以下一律 None：起点未登记 / 起点为
    None / 事件无合法 seq / 事件 seq <= 起点（上一 run 或边界事件）。None 表示
    **不可判定**，调用方不得据此按 session 封口。
    """
    if not session_id:
        return None
    try:
        run_start = _resolve_run_start_seq(session_id)
    except Exception:  # noqa: BLE001 —— 起点不可读 = 不可判定（不猜）
        return None
    if not isinstance(run_start, int) or isinstance(run_start, bool):
        return None
    seq = _bp2_event_seq(event)
    if not isinstance(seq, int) or isinstance(seq, bool):
        return None
    if seq <= run_start:
        return None
    return f"rs{run_start}"


class _Bp3TerminalTracker:
    """per-run terminal 投影/去重/无 post-terminal（有界；不承载第二真相）。

    - run 身份可判定：同 `(sessionId, runId)` 首个可投影 terminal -> 追加
      `session.idle`（含 additive terminal）；同 run 后续事件 -> 不转发、报
      `bridge.post_terminal_event`（exactly-once，诊断帧带 `runId`）。
    - run 身份不可判定（BP-4 无起点 / 事件无 seq / 事件属于上一 run）：**不按
      session 封口**，仅按 `terminal_event_id` 有界去重（契约 D）。
    - 兼容流 `observe` / 原生流 `observe_native` 两路径同一语义。
    """

    def __init__(self) -> None:
        self._terminated: dict = {}
        self._order: deque = deque()
        self._terminal_ids = _Bp2BoundedIds()
        self._diag_seen = _Bp2BoundedIds()

    def _mark_terminated(self, session_id: str, run_id: Optional[str],
                         event_id: Any, descriptor: Any, *,
                         raw: Any = None, view: str = "unknown") -> None:
        if isinstance(event_id, str) and event_id:
            self._terminal_ids.add(event_id)
        key = (session_id, run_id)
        entry = {
            "descriptor": (dict(descriptor) if isinstance(descriptor, dict)
                           else {"event_id": descriptor or ""}),
            # BP-8 8d：保留首个 terminal 的完整原文与视图身份，供冲突帧并置原文。
            "raw": _bp8_payload_copy(raw) if raw is not None else None,
            "view": view,
        }
        if key in self._terminated:
            # run 不可判定下的新终止事件：刷新基线，不重复占用有界队列。
            self._terminated[key] = entry
            return
        self._terminated[key] = entry
        self._order.append(key)
        while len(self._order) > _BP3_MAX_TRACKED_SESSIONS:
            self._terminated.pop(self._order.popleft(), None)

    @staticmethod
    def _first_descriptor(entry: Any) -> dict:
        """兼容旧扁平描述符与 BP-8 结构化条目。"""
        if isinstance(entry, dict):
            descriptor = entry.get("descriptor")
            if isinstance(descriptor, dict):
                return descriptor
            return entry
        return {}

    def _entry(self, session_id: str, run_id: Optional[str]) -> dict:
        entry = self._terminated.get((session_id, run_id))
        return entry if isinstance(entry, dict) else {}

    def _first_terminal_event_id(self, session_id: str,
                                 run_id: Optional[str]) -> Any:
        return self._first_descriptor(
            self._entry(session_id, run_id)).get("event_id")

    def _post_terminal_frame(self, event: dict, session_id: str,
                             run_id: Optional[str]) -> Optional[dict]:
        event_id = _bp2_event_id(event) or f"seq:{_bp2_event_seq(event)}"
        key = f"{session_id}:{run_id}:{event_id}:{event.get('type')}"
        if key in self._diag_seen:
            return None
        self._diag_seen.add(key)
        return {
            "type": _BP3_POST_TERMINAL_TYPE,
            "sessionID": session_id,
            "runId": run_id,
            "source_event_id": event_id,
            "source_event_type": event.get("type"),
            "seq": _bp2_event_seq(event),
            "first_terminal_event_id": self._first_terminal_event_id(
                session_id, run_id),
            "action": "not_projected",
        }

    def _post_terminal_gate(self, event: Any, session_id: str) -> Optional[tuple]:
        """已终止作用域判定：返回 `(False, frames)` 或 None（继续正常投影）。

        - run 可判定：同 `(session, runId)` 的终止后事件一律抑制+诊断（契约 B）。
        - run 不可判定：只有**同一 terminal_event_id** 被去重；其余放行（契约 D）。
        """
        run_id = _bp3_run_scope(session_id, event)
        terminal_bearing = _bp3_is_terminal_bearing(event)
        entry = self._entry(session_id, run_id)
        if terminal_bearing:
            descriptor = _bp8_terminal_descriptor(event)
            ident = (descriptor.get("event_id") or _bp2_event_id(event)
                     or f"seq:{_bp2_event_seq(event)}")
            if entry:
                problem = _bp8_terminal_conflict_problem(
                    self._first_descriptor(entry), descriptor)
                if problem:
                    frame = self._conflict_frame(
                        event, session_id, descriptor, problem, run_id)
                    return False, ([frame] if frame else [])
                if (run_id is not None or not ident
                        or ident == self._first_terminal_event_id(
                            session_id, run_id)):
                    frame = self._post_terminal_frame(event, session_id, run_id)
                    return False, ([frame] if frame else [])
                # run 不可判定且是不同终止事件：可能是新 run，不封口（契约 C/D）。
                return None
            if isinstance(ident, str) and ident in self._terminal_ids:
                frame = self._post_terminal_frame(event, session_id, run_id)
                return False, ([frame] if frame else [])
            return None
        if entry and run_id is not None:
            frame = self._post_terminal_frame(event, session_id, run_id)
            return False, ([frame] if frame else [])
        return None

    def _conflict_frame(self, event: dict, session_id: str, current: dict,
                        problem: str, run_id: Optional[str] = None) -> Optional[dict]:
        """BP-8：同事件 compat/native 不一致 -> 显式升级（双方原文、不投影）。

        8d：保留 compat/native **双方完整原文**（`first_raw` / `current_raw`）与
        描述符（`first` / `current`，向后兼容），并明确 native/kernel 胜
        （`winner` / `winner_source` / `winner_side` / `resolution`）；未决语义
        保持 `session_state=current_undecidable`。
        """
        event_id = _bp2_event_id(event) or f"seq:{_bp2_event_seq(event)}"
        key = f"{session_id}:{run_id}:{event_id}:conflict"
        if key in self._diag_seen:
            return None
        self._diag_seen.add(key)
        first_entry = self._entry(session_id, run_id)
        first_desc = self._first_descriptor(first_entry)
        first_raw = first_entry.get("raw") if isinstance(first_entry, dict) else None
        first_view = first_entry.get("view") if isinstance(first_entry, dict) else "unknown"
        current_raw = _bp8_payload_copy(event)
        current_view = _bp8_view_kind(event)
        if first_view == "native" and current_view != "native":
            winner_side = "first"
        elif current_view == "native" and first_view != "native":
            winner_side = "current"
        elif "native" in (first_view, current_view):
            winner_side = "first"
        else:
            winner_side = "kernel"
        native_present = "native" in (first_view, current_view)
        return {
            "type": _BP8_CONFLICT_TYPE,
            "code": _BP8_CONFLICT_CODE,
            "sessionID": session_id,
            "runId": run_id,
            "source_event_id": event_id,
            "source_event_type": event.get("type"),
            "reason": problem,
            "conflict": True,
            "action": "not_projected",
            "session_state": "current_undecidable",
            "first": dict(first_desc),
            "current": dict(current or {}),
            "first_raw": first_raw,
            "current_raw": current_raw,
            "first_view": first_view,
            "current_view": current_view,
            "winner": "native" if native_present else "kernel",
            "winner_source": "kernel",
            "winner_side": winner_side,
            "resolution": "native_wins" if native_present else "kernel_authoritative",
        }

    @staticmethod
    def _unavailable_frame(event: dict, session_id: str, reason: str) -> dict:
        return {
            "type": _BP3_PROJECTION_UNAVAILABLE_TYPE,
            "sessionID": session_id,
            "source_event_id": _bp2_event_id(event),
            "seq": _bp2_event_seq(event),
            "reason": reason,
            "fail_closed": True,
            "confirmed": False,
        }

    def observe(self, event: Any) -> tuple:
        """返回 (是否转发原始事件, 追加帧列表)。"""
        if not isinstance(event, dict):
            return True, []
        session_id = _bp2_live_session_id(event)
        if not session_id:
            return True, []
        gated = self._post_terminal_gate(event, session_id)
        if gated is not None:
            return gated
        if event.get("type") == "session.terminal":
            terminal, reason = _bp3_compat_terminal(session_id, event)
            if terminal is None:
                return True, [self._unavailable_frame(event, session_id, reason or "投影失败")]
            descriptor = _bp8_terminal_descriptor(event)
            self._mark_terminated(
                session_id, _bp3_run_scope(session_id, event),
                descriptor.get("event_id") or _bp2_event_id(event),
                descriptor, raw=event, view=_bp8_view_kind(event))
            return True, [_bp3_compat_idle_frame(session_id, event, terminal)]
        if _bp3_is_terminal_bearing(event):
            # TX-MAP 单一 compat 输出：adapter 已投影好 compat idle + terminal；
            # 桥只校验并采用（不二次投影、不双发 idle）。
            problem = _bp3_compat_frame_problem(event, session_id)
            if problem:
                return False, [self._unavailable_frame(event, session_id, problem)]
            descriptor = _bp8_terminal_descriptor(event)
            self._mark_terminated(
                session_id, _bp3_run_scope(session_id, event),
                descriptor.get("event_id") or _bp2_event_id(event),
                descriptor, raw=event, view=_bp8_view_kind(event))
            return True, []
        return True, []

    def observe_native(self, event: Any) -> tuple:
        """原生流：保留 terminal envelope；同 run 终止之后的事件不转发。"""
        if not isinstance(event, dict):
            return True, []
        session_id = _bp2_live_session_id(event)
        if not session_id:
            return True, []
        gated = self._post_terminal_gate(event, session_id)
        if gated is not None:
            return gated
        if _bp3_is_terminal_bearing(event):
            descriptor = _bp8_terminal_descriptor(event)
            self._mark_terminated(
                session_id, _bp3_run_scope(session_id, event),
                descriptor.get("event_id") or _bp2_event_id(event),
                descriptor, raw=event, view=_bp8_view_kind(event))
        return True, []


# ---- R15 W1-E6（2026-11-18）：原生 `session.terminal` -> canonical `session.status` ---
# 背景（E5b 取证）：compat `/event`（`session/http_api.py:155-168`）丢弃 envelope
# `seq/appended_at_ms/durable`，适配层 TX-MAP 无法构造 terminal 身份；桥另开**原生**
# `/api/event`（durable store-tail）增量通道，仅取 terminal，合成 canonical 帧。
# 约定：
#   - canonical（唯一真相）：
#     {sessionID, runId:"rs<run_start_seq>"|null, state:"terminal", status:"idle",
#      terminal:{reason,confirmedAt,eventId,seq,terminal_event_id}}
#   - legacy edge（旧视图）：`session.idle` + `source_type="session.terminal"`（幂等）。
#   - exactly-once：run 可判定按 `(sessionId,runId)`；不可判定按 `terminal_event_id`；
#     重复只出 `bridge.post_terminal_event`（action=duplicate_terminal_not_projected）。
#   - fail-closed：缺 event_id/seq/reason/confirmed 来源 -> `terminal_projection_unavailable`
#     （不含 status，不可清 busy）。
#   - 历史回放抑制：原生全局流从 `after_seq=-1` 起回放；run 不可判定时仅接受
#     `appended_at_ms >= 订阅基线` 的行（防历史 terminal 造成假 idle）。
_TERMINAL_NATIVE_MAX_TRACKED = 10000


def _bp3_canonical_status_frame(session_id: str, event_id: str, seq: int,
                                reason: str, confirmed_at: str,
                                run_id: Optional[str],
                                terminal_seq: Optional[int] = None) -> dict:
    """canonical `session.status`（适配器契约 A 的精确形状 + add-only 透传字段）。"""
    terminal: dict = {
        "reason": reason,
        "confirmedAt": confirmed_at,
        "eventId": event_id,
        "seq": seq,
        "terminal_event_id": event_id,
    }
    if terminal_seq is not None:
        terminal["terminal_seq"] = terminal_seq
    return {
        "id": event_id,
        "event_id": event_id,
        "type": "session.status",
        "canonical": True,
        "source_type": "session.terminal",
        "sessionID": session_id,
        "aggregate_id": session_id,
        "runId": run_id,
        "state": "terminal",
        "status": "idle",
        "seq": seq,
        "durable": True,
        "terminal": terminal,
        "data": {
            "sessionID": session_id,
            "status": "idle",
            "state": "terminal",
            "runId": run_id,
            "seq": seq,
            "terminal": terminal,
        },
    }


def _bp3_native_legacy_edge_frame(session_id: str, event_id: str, seq: int,
                                  reason: str, confirmed_at: str,
                                  run_id: Optional[str],
                                  terminal_seq: Optional[int] = None) -> dict:
    """legacy 边缘视图：`session.idle`（`source_type="session.terminal"`；幂等）。"""
    terminal = {
        "event_id": event_id,
        "terminal_event_id": event_id,
        "seq": seq,
        "terminal_seq": seq if terminal_seq is None else terminal_seq,
        "reason": reason,
        "confirmed_at": confirmed_at,
        "confirmedAt": confirmed_at,
        "session_id": session_id,
        "source": "kernel",
    }
    return {
        "id": event_id,
        "event_id": event_id,
        "type": "session.idle",
        "legacy": True,
        "canonical": False,
        "source_type": "session.terminal",
        "sessionID": session_id,
        "aggregate_id": session_id,
        "runId": run_id,
        "seq": seq,
        "durable": True,
        "terminal_reason": reason,
        "terminal_event_id": event_id,
        "confirmed_at": confirmed_at,
        "terminal": terminal,
        "data": {
            "sessionID": session_id,
            "status": "idle",
            "seq": seq,
            "terminal_reason": reason,
            "terminal_event_id": event_id,
            "confirmed_at": confirmed_at,
            "terminal": terminal,
        },
    }


class _Bp3NativeTerminalCanonicalizer:
    """原生 terminal 行 -> canonical + legacy edge（per-stream 有界；不承载第二真相）。"""

    def __init__(self, metrics: Any = None,
                 baseline_ms: Optional[int] = None) -> None:
        self._metrics = metrics
        self._baseline_ms = (int(time.time() * 1000)
                             if baseline_ms is None else int(baseline_ms))
        self._terminated: dict = {}
        self._order: deque = deque()
        self._terminal_ids = _Bp2BoundedIds()
        self._diag_seen = _Bp2BoundedIds()

    def _mark(self, name: str) -> None:
        fn = getattr(self._metrics, name, None)
        if callable(fn):
            try:
                fn()
            except Exception:  # noqa: BLE001 —— 观测面异常不得影响通道
                pass

    def _diag(self, key: str, frame: Optional[dict]) -> list:
        if not frame or key in self._diag_seen:
            return []
        self._diag_seen.add(key)
        return [frame]

    def _duplicate_frame(self, raw: dict, session_id: str, event_id: str,
                         seq: Optional[int], run_id: Optional[str]) -> dict:
        first_id = self._terminated.get((session_id, run_id)) if run_id else event_id
        self._mark("mark_terminal_duplicate_suppressed")
        return {
            "type": _BP3_POST_TERMINAL_TYPE,
            "sessionID": session_id,
            "runId": run_id,
            "source_event_id": event_id,
            "source_event_type": raw.get("type"),
            "seq": seq,
            "first_terminal_event_id": first_id,
            "action": "duplicate_terminal_not_projected",
            "duplicate": True,
        }

    def _unavailable_frame(self, session_id: str, event_id: Optional[str],
                           seq: Optional[int], run_id: Optional[str],
                           raw: dict, reason: str) -> dict:
        self._mark("mark_terminal_projection_unavailable")
        return {
            "type": _BP3_PROJECTION_UNAVAILABLE_TYPE,
            "sessionID": session_id,
            "runId": run_id,
            "source_event_id": event_id,
            "source_event_type": raw.get("type"),
            "seq": seq,
            "reason": reason,
            "fail_closed": True,
            "confirmed": False,
        }

    def observe(self, raw: Any, *, baseline_ms: Optional[int] = None) -> list:
        """返回应投递的帧（canonical/legacy/diagnostic）；非 terminal 行返回 []。"""
        if not isinstance(raw, dict) or not _bp3_is_terminal_bearing(raw):
            return []
        self._mark("mark_terminal_native_frame")
        session_id = _bp2_live_session_id(raw)
        event_id = _bp2_event_id(raw)
        seq = _bp2_event_seq(raw)
        reason = _bp3_field(raw, "reason")
        appended = _bp3_field(raw, "appended_at_ms")
        terminal_seq = _bp3_field(raw, "terminal_seq")
        run_id = _bp3_run_scope(session_id, raw) if session_id else None

        # 历史回放抑制（run 不可判定时才需要；run 可判定 = 当前 run 的 terminal）。
        if run_id is None and isinstance(appended, int) \
                and not isinstance(appended, bool):
            base = self._baseline_ms if baseline_ms is None else int(baseline_ms)
            if appended < base:
                self._mark("mark_terminal_historical_suppressed")
                return []

        # exactly-once（先于有效性：重复帧只出 diagnostic）。
        if not session_id:
            return self._diag(
                f"unavailable:no-session:{event_id or seq}",
                self._unavailable_frame("", event_id, seq, run_id, raw,
                                        "缺 session 标识（aggregate_id/sessionID）"))
        if event_id and event_id in self._terminal_ids:
            return self._diag(
                f"dup:{session_id}:{event_id}",
                self._duplicate_frame(raw, session_id, event_id, seq, run_id))
        if run_id is not None and (session_id, run_id) in self._terminated:
            return self._diag(
                f"dup:{session_id}:{run_id}:{event_id or seq}",
                self._duplicate_frame(raw, session_id, event_id or f"seq:{seq}",
                                      seq, run_id))

        problem = None
        if not event_id:
            problem = "缺 event_id"
        elif not isinstance(seq, int) or isinstance(seq, bool) or seq < 0:
            problem = "缺合法 seq"
        elif isinstance(terminal_seq, int) and not isinstance(terminal_seq, bool) \
                and terminal_seq != seq:
            problem = f"terminal_seq {terminal_seq} != seq {seq}（不得静默修正）"
        elif not (isinstance(reason, str) and reason):
            problem = "缺 terminal.reason"
        confirmed_at = None
        if problem is None:
            explicit = _bp3_field(raw, "confirmed_at")
            if isinstance(explicit, str) and explicit:
                confirmed_at = explicit
            else:
                confirmed_at = _bp3_iso_from_ms(appended)
            if not confirmed_at:
                problem = "confirmed_at 不可得（缺 appended_at_ms）"
        if problem:
            return self._diag(
                f"unavailable:{session_id}:{event_id or seq}",
                self._unavailable_frame(session_id, event_id, seq, run_id,
                                        raw, problem))

        frames = [
            _bp3_canonical_status_frame(session_id, event_id, seq, reason,
                                        confirmed_at, run_id, terminal_seq),
            _bp3_native_legacy_edge_frame(session_id, event_id, seq, reason,
                                          confirmed_at, run_id, terminal_seq),
        ]
        self._terminal_ids.add(event_id)
        if run_id is not None:
            if (session_id, run_id) not in self._terminated:
                self._order.append((session_id, run_id))
            self._terminated[(session_id, run_id)] = event_id
            while len(self._order) > _TERMINAL_NATIVE_MAX_TRACKED:
                self._terminated.pop(self._order.popleft(), None)
        self._mark("mark_terminal_canonical_emitted")
        self._mark("mark_terminal_legacy_edge_emitted")
        return frames


# ---- R15 W1-E10（2026-11-18）：原生 terminal 泵（单例 / 独立重连 / 每会话 cursor） -----
# E5R 实测：per-client 泵 + 每条连接 `after_seq=-1` 全量回放 → 45.7 分钟 546 次
# `/api/event` 建连、28013 原生帧中 26911（96.1%）为历史回放，canonical 到 mirror ≈7.8s。
# 本段把原生通道改为**桥内单例泵**：
#   - 一条上游 `/api/event` 供 N 个下游 `/api/event` 订阅者共享（建连数与订阅者解耦）；
#   - 独立守护循环：断流后指数退避重连（有硬上限 + 冷却），不依赖下游客户端 churn；
#   - 每会话持久 cursor：`seq <= cursor` 的行在 canonicalizer **之前**跳过；
#   - 断窗补偿：重连前对最近 K 个会话以**核真实支持**的 `after_seq=<cursor>` 续读
#     （`_tx_replay_raw_events`；核全局流不支持跨聚合游标，见 `http_api.py:640-656`）；
#   - 有界：cursor（4096）/ terminal 缓存（256）/ 订阅者（64）/ 续读会话（8）/ 去重集（既有 10000）。
_R15_PUMP_MAX_SESSIONS = 4096
_R15_PUMP_MAX_CACHE_SESSIONS = 256
_R15_PUMP_MAX_SUBSCRIBERS = 64
_R15_PUMP_BACKFILL_SESSIONS = 8


def _r15_pump_env_int(name: str, default: int) -> int:
    try:
        return max(1, int(os.environ.get(name, str(default)) or default))
    except (TypeError, ValueError):
        return int(default)


def _r15_pump_env_float(name: str, default: float) -> float:
    try:
        return max(0.0, float(os.environ.get(name, str(default)) or default))
    except (TypeError, ValueError):
        return float(default)


class _NativeTerminalPump:
    """R15 W1-E10：桥内单例原生 terminal 泵。

    观测/计数（add-only，经 `/healthz.bridgeCounters`）：
    - `terminalPumpConnects`：成功建立上游原生流次数（首次 + 重连）；
    - `terminalPumpReconnects`：进入退避重连次数；
    - `terminalPumpGaveUp`：连续失败超硬上限进入冷却次数；
    - `terminalPumpBackfills`：断窗续读轮次（携带真实 `after_seq`）；
    - `terminalCursorSkipped`：cursor 过滤跳过的行数（替代历史回放处理）；
    - `terminalPumpSubscribers`：当前下游订阅者数（gauge）。
    """

    def __init__(self, metrics: Any = None, **overrides: Any) -> None:
        self._metrics = metrics
        self._lock = threading.RLock()
        self._cursors: "OrderedDict[str, int]" = OrderedDict()
        self._cache: "OrderedDict[str, list]" = OrderedDict()
        self._subs: dict = {}
        self._next_token = 1
        self._canonicalizer = _Bp3NativeTerminalCanonicalizer(metrics=metrics)
        # 最近的 terminal event_id（有界）：仅用于把「同 seq 重放」识别为 duplicate
        # 诊断（E6 既有观测面）；历史回放行不在集合内 → 纯 cursor 跳过，不进 canonicalizer。
        self._recent_terminal_ids = _Bp2BoundedIds()
        # R15 W1-E10 + E9：最近一条**已处理**行的 event_id——重连作为 `Last-Event-ID`
        # 交给核（E9 全局 native 流的真实游标；锚点不存在 -> 400 -> 回落 tail）。
        self._last_event_id: Optional[str] = None
        self._last_cursor_mode = "unknown"
        self._stopping = False
        self._connected = False
        self._task_future: Any = None
        self._wake: Optional[asyncio.Event] = None
        self._base_delay = float(overrides.get(
            "backoff_base_s", _r15_pump_env_float("EUREKA_NATIVE_PUMP_BACKOFF_BASE_S", 1.0)))
        self._max_delay = float(overrides.get(
            "backoff_max_s", _r15_pump_env_float("EUREKA_NATIVE_PUMP_BACKOFF_MAX_S", 30.0)))
        self._max_attempts = int(overrides.get(
            "max_attempts", _r15_pump_env_int("EUREKA_NATIVE_PUMP_MAX_ATTEMPTS", 8)))
        self._giveup_cooldown_s = float(overrides.get(
            "giveup_cooldown_s", _r15_pump_env_float("EUREKA_NATIVE_PUMP_GIVEUP_COOLDOWN_S", 60.0)))
        # 「成功」判据 = 连接**健康存活**过至少该时长（防「accept 后立即 EOF」热重连风暴）。
        # 默认 30s > 核 SSE 心跳 15s：正常空闲连接必判健康；短命连接才累计失败/退避。
        self._min_healthy_s = float(overrides.get(
            "min_healthy_s", _r15_pump_env_float("EUREKA_NATIVE_PUMP_MIN_HEALTHY_S", 30.0)))
        self._max_sessions = int(overrides.get("max_sessions", _R15_PUMP_MAX_SESSIONS))
        self._max_cache = int(overrides.get("max_cache", _R15_PUMP_MAX_CACHE_SESSIONS))
        self._max_subscribers = int(overrides.get("max_subscribers", _R15_PUMP_MAX_SUBSCRIBERS))
        self._backfill_sessions = int(overrides.get(
            "backfill_sessions", _R15_PUMP_BACKFILL_SESSIONS))
        self._backfill_timeout_s = float(overrides.get(
            "backfill_timeout_s", _r15_pump_env_float("EUREKA_NATIVE_PUMP_BACKFILL_TIMEOUT_S", 5.0)))

    # ---- 订阅面 -------------------------------------------------------------
    def ensure_started(self) -> None:
        """惰性启动守护任务（幂等；同全局 loop，广播与客户端写队列同 loop）。"""
        with self._lock:
            if self._stopping:
                return
            fut = self._task_future
            if fut is not None and not fut.done():
                return
            loop = _get_global_loop()
            self._task_future = asyncio.run_coroutine_threadsafe(self._run(), loop)

    def subscribe(self, enqueue: Any) -> Optional[int]:
        """注册下游订阅者；同步重放最近 terminal 缓存（每订阅者至多一次）。"""
        snapshot: list = []
        with self._lock:
            if len(self._subs) >= self._max_subscribers:
                return None
            token = self._next_token
            self._next_token += 1
            self._subs[token] = enqueue
            snapshot = list(self._cache.values())
            self._mark("mark_terminal_pump_subscribe")
        for frames in snapshot:
            for frame in frames:
                self._safe_call(enqueue, frame)
        self.ensure_started()
        self._wake_pump()
        return token

    def unsubscribe(self, token: Optional[int]) -> None:
        if token is None:
            return
        with self._lock:
            if self._subs.pop(token, None) is not None:
                self._mark("mark_terminal_pump_unsubscribe")

    def _wake_pump(self) -> None:
        wake = self._wake
        if wake is None:
            return
        try:
            _get_global_loop().call_soon_threadsafe(wake.set)
        except RuntimeError:
            pass

    def stop(self) -> None:
        self._stopping = True
        self._wake_pump()
        fut = self._task_future
        if fut is not None:
            try:
                fut.cancel()
            except Exception:  # noqa: BLE001 —— 取消失败仅登记（服务关闭 best-effort）
                pass

    # ---- 观测面 -------------------------------------------------------------
    def _mark(self, name: str) -> None:
        fn = getattr(self._metrics, name, None)
        if callable(fn):
            try:
                fn()
            except Exception:  # noqa: BLE001 —— 观测异常不得影响通道
                pass

    def _mark_cursor_mode(self, mode: str) -> None:
        fn = getattr(self._metrics, "mark_terminal_pump_cursor_mode", None)
        if callable(fn):
            try:
                fn(mode)
            except Exception:  # noqa: BLE001
                pass

    def debug_state(self) -> dict:
        """有界性与计数快照（测试/诊断读面；只读）。"""
        with self._lock:
            return {
                "cursors": len(self._cursors),
                "cache": len(self._cache),
                "subscribers": len(self._subs),
                "connected": bool(self._connected),
                "backoffMaxS": self._max_delay,
                "maxAttempts": self._max_attempts,
                "maxSessions": self._max_sessions,
                "maxCache": self._max_cache,
                "maxSubscribers": self._max_subscribers,
            }

    # ---- cursor / 缓存（有界） ----------------------------------------------
    def _cursor_get(self, session_id: str) -> int:
        with self._lock:
            return int(self._cursors.get(session_id, -1))

    def _cursor_advance(self, session_id: str, seq: int) -> None:
        if not session_id or not isinstance(seq, int) or isinstance(seq, bool):
            return
        with self._lock:
            current = self._cursors.get(session_id)
            if current is None or seq > current:
                self._cursors[session_id] = int(seq)
            self._cursors.move_to_end(session_id)
            while len(self._cursors) > self._max_sessions:
                self._cursors.popitem(last=False)

    def _cache_frames(self, session_id: str, frames: list) -> None:
        if not session_id or not frames:
            return
        with self._lock:
            self._cache[session_id] = list(frames)
            self._cache.move_to_end(session_id)
            while len(self._cache) > self._max_cache:
                self._cache.popitem(last=False)

    # ---- 投递面 -------------------------------------------------------------
    def _safe_call(self, enqueue: Any, frame: dict) -> bool:
        try:
            enqueue(frame)
            return True
        except Exception:  # noqa: BLE001 —— 单订阅者异常不得中断广播
            return False

    def _broadcast(self, frames: list) -> None:
        with self._lock:
            targets = list(self._subs.items())
        for _token, enqueue in targets:
            for frame in frames:
                self._safe_call(enqueue, frame)

    def _ingest(self, raw: Any) -> None:
        """消费一条原生行：cursor 过滤 -> canonicalizer -> 缓存 + 广播（同步、微秒级）。"""
        session_id = _bp2_raw_session_id(raw)
        seq = _bp2_event_seq(raw)
        has_seq = isinstance(seq, int) and not isinstance(seq, bool)
        if session_id and has_seq and int(seq) <= self._cursor_get(session_id):
            # 已处理过：默认纯跳过（历史回放面）；**最近的** terminal 重放仍交
            # canonicalizer 出 duplicate 诊断（E6 观测面；bounded，历史行不会命中）。
            event_id = _bp2_event_id(raw)
            if not (event_id and event_id in self._recent_terminal_ids
                    and _bp3_is_terminal_bearing(raw)):
                self._mark("mark_terminal_cursor_skipped")
                return
            self._mark("mark_terminal_cursor_skipped")
            frames = self._canonicalizer.observe(raw)
            if frames:
                self._broadcast(frames)
            return
        if not _bp3_is_terminal_bearing(raw):
            if session_id and has_seq:
                self._cursor_advance(session_id, int(seq))
            event_id = _bp2_event_id(raw)
            if event_id:
                self._last_event_id = event_id
            return
        self._mark("mark_terminal_native_frame")
        frames = self._canonicalizer.observe(raw)
        if session_id and has_seq:
            self._cursor_advance(session_id, int(seq))
        event_id = _bp2_event_id(raw)
        if event_id:
            self._last_event_id = event_id
        if event_id and frames:
            self._recent_terminal_ids.add(event_id)
        if not frames:
            return
        self._cache_frames(session_id, frames)
        self._broadcast(frames)

    async def _backfill_gaps(self) -> None:
        """断窗补偿：对最近 K 个会话以真实 `after_seq=<cursor>` 有界续读（核单会话支持）。"""
        with self._lock:
            items = list(self._cursors.items())[-self._backfill_sessions:]
        if not items:
            return

        async def _one(session_id: str, cursor: int) -> None:
            try:
                events, drained, truncated = await asyncio.wait_for(
                    _kernel_cfg._tx_replay_raw_events(session_id, int(cursor)),
                    timeout=self._backfill_timeout_s,
                )
            except Exception:  # noqa: BLE001 —— 续读失败只登记（live 流仍覆盖）
                return
            if truncated or (not events and not drained):
                return
            for raw in events:
                self._ingest(raw)

        await asyncio.gather(*(_one(sid, cur) for sid, cur in items),
                             return_exceptions=True)
        self._mark("mark_terminal_pump_backfill")

    # ---- 守护循环 -----------------------------------------------------------
    async def _run(self) -> None:
        self._wake = asyncio.Event()
        attempt = 0
        while not self._stopping:
            handle: Optional[EventStreamHandle] = None
            connected_at = time.monotonic()
            frames = 0
            try:
                anchor = self._last_event_id
                handle = await _kernel_cfg.connect_native_event_stream(
                    last_event_id=anchor, tail=(anchor is None))
                self._mark("mark_terminal_pump_connect")
                mode = str(
                    handle.response.headers.get("X-Eureka-Sse-Cursor-Mode") or "unknown")
                self._last_cursor_mode = mode
                self._mark_cursor_mode(mode)
                with self._lock:
                    self._connected = True
                async for raw in handle.aiter_raw():
                    if self._stopping:
                        break
                    frames += 1
                    self._ingest(raw)
            except asyncio.CancelledError:
                raise
            except Exception as exc:  # noqa: BLE001 —— 通道异常只登记（compat 流不受影响）
                # Last-Event-ID 锚点不在核可解析窗口（E9：显式 400，不默认 0 重放）→
                # 丢弃锚点、下一轮按 tail 续读（不得丢 cursor 后仍假装有游标）。
                if self._last_event_id is not None and "HTTP 400" in str(exc):
                    self._last_event_id = None
                    self._mark("mark_terminal_pump_cursor_fallback")
                if attempt == 0:
                    self._mark("mark_terminal_native_unavailable")
                logger.info("[INFO] 原生 terminal 泵上游中断: %s: %s",
                            type(exc).__name__, exc)
            finally:
                with self._lock:
                    self._connected = False
                if handle is not None:
                    try:
                        await handle.aclose()
                    except Exception:  # noqa: BLE001 —— 偿还失败仅登记
                        logger.warning("[WARN] 原生 terminal 泵核订阅偿还失败（登记）")
            if self._stopping:
                break
            # 「连接曾健康」才重置退避：短命连接（立即 EOF/无帧）按失败累计，
            # 防 accept 后立即断开造成的热重连风暴（E5R 546 次同类形态）。
            # E9 的 tail / last-event-id / after-seq 续读不产生全量回放 → 可视为健康。
            healthy = frames > 0 and (
                (time.monotonic() - connected_at) >= self._min_healthy_s
                or self._last_cursor_mode in ("tail", "last-event-id", "after-seq"))
            if healthy:
                attempt = 0
            # 断窗补偿先行（真实 after_seq）；live 流随后覆盖其余。
            try:
                await self._backfill_gaps()
            except asyncio.CancelledError:
                raise
            except Exception:  # noqa: BLE001 —— 补偿失败不影响重连
                pass
            attempt += 1
            if attempt > self._max_attempts:
                self._mark("mark_terminal_pump_gave_up")
                logger.warning("[WARN] 原生 terminal 泵连续 %d 次重连失败，冷却 %.0fs 后重试",
                               self._max_attempts, self._giveup_cooldown_s)
                delay = self._giveup_cooldown_s
                attempt = 0
            else:
                self._mark("mark_terminal_pump_reconnect")
                delay = min(self._max_delay, self._base_delay * (2 ** (attempt - 1)))
            try:
                await asyncio.wait_for(self._wake.wait(), timeout=delay)
                self._wake.clear()
                attempt = 0  # 订阅者唤醒 = 立即重试（重置退避）
            except asyncio.TimeoutError:
                continue
            except asyncio.CancelledError:
                raise


def _r15_reset_native_pump_for_tests(server: Any) -> None:
    """测试隔离：停旧泵并**换新实例**（生产无调用者）。

    不就地复位同一实例：旧 `_run` 可能仍在冷却/退避等待，就地翻转 `_stopping`
    会让两个 `_run` 共享 `_wake`/状态（测试竞态）。新实例状态独立，旧实例只停。
    """
    old = getattr(server, "_native_pump", None)
    if old is not None:
        try:
            old.stop()
        except Exception:  # noqa: BLE001
            pass
    server._native_pump = _NativeTerminalPump(
        getattr(server, "_metrics", None))


# ---- BP-4（F701-a W17 / I-1=1C，2026-11-17）：`run_start_seq` 桥侧生产填充 -----------
# 契约（public `session_state_view` / `terminal_view` 1.1.0，Geass 落盘，人类 W17
# 裁决 I-1=1C）：`run_start_seq` = 当前 run 开始时该 session 的事件 seq（与
# `terminal_view.seq` 同域全序）；`null` = 无 prompt 历史 / 起点不可判定，**不得当 0**。
# 写面：仅本文件（不写 public、不改 adapter TX 字段集、不改 `/active`）；
# R15 追加：把 `_bp4_run_start_seq_get` 作为 run 作用域 provider 注入适配层
# （适配层只读消费，用于 terminal 作用域 run 级键；不反向 import 桥，避免循环依赖）。
#   - 捕获时机 = send_prompt **之前**（当时 `last_event_seq` 即本 run 起点；
#     缺失回退 `state_seq`；异常/无值 = unknown，不得阻断 prompt）；
#   - 新 prompt = 新 run：登记覆盖旧值，`None` 同样覆盖（旧值不沿用）；
#   - `/state` 出口 additive 写顶层与内嵌 terminal（map 缺失 -> null），不改其他字段。
_BP4_RUN_START_MAX_SESSIONS = 10000
_bp4_run_start_seq: dict = {}
_bp4_run_start_seq_order: deque = deque()
_bp4_run_start_seq_lock = threading.Lock()


def _bp4_run_start_seq_reset() -> None:
    """清空 run 起点登记（测试隔离用；不参与生产路径）。"""
    with _bp4_run_start_seq_lock:
        _bp4_run_start_seq.clear()
        _bp4_run_start_seq_order.clear()
    # C3-FIX：BP-4 reset 同步清核值采信缓存（测试隔离 / 不跨用例残留）。
    _kernel_run_start_seq_reset()


def _bp4_run_start_seq_record(session_id: str, value: Optional[int]) -> None:
    """登记当前 run 起点（有界，参照 `_BP3_MAX_TRACKED_SESSIONS` 的 dict+deque 清理）。

    `None` 也覆盖既有值——新 prompt 的起点不可判定时不得沿用旧 run 的 seq。
    """
    if not session_id:
        return
    with _bp4_run_start_seq_lock:
        if session_id not in _bp4_run_start_seq:
            _bp4_run_start_seq_order.append(session_id)
        _bp4_run_start_seq[session_id] = value
        while len(_bp4_run_start_seq_order) > _BP4_RUN_START_MAX_SESSIONS:
            _bp4_run_start_seq.pop(_bp4_run_start_seq_order.popleft(), None)


def _bp4_run_start_seq_get(session_id: str) -> Optional[int]:
    """读取 run 起点；未登记/不可判定一律返回 None（消费侧落 unknown）。"""
    if not session_id:
        return None
    with _bp4_run_start_seq_lock:
        return _bp4_run_start_seq.get(session_id)


def _bp4_install_run_scope_provider() -> None:
    """把桥侧 run 起点读取面注入适配层（R15 run 级 terminal 作用域）。

    单向依赖：桥 -> 适配层（适配层不 import 桥）；适配层仅只读消费该函数。
    """
    setter = getattr(_kernel_cfg, "_set_run_scope_provider", None)
    if callable(setter):
        setter(_bp4_run_start_seq_get)


_bp4_install_run_scope_provider()


def _bp4_state_seq_value(view: Any) -> Optional[int]:
    """从 `/state` 视图取当前 seq：`last_event_seq` 优先、`state_seq` 回退。

    非 int（含 bool）/ 负数 / 缺失 -> None（不猜、不当 0）。
    """
    if not isinstance(view, dict):
        return None
    for key in ("last_event_seq", "state_seq"):
        value = view.get(key)
        if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
            return int(value)
    return None


# ---- C3-FIX（2026-11-26）：核提供的 `run_start_seq` 采信缓存 -------------------------
# 语义（C3-FIX）：终态 run 作用域「**核值优先、BP-4 回退**」。
# - 来源 = 显式 `/state` 出口（`_handle_native_session_state`）读到的核视图 `run_start_seq`；
# - **不做终态判定期 `/state` 预读**（不复活白付：终态 observe 期 `/state` 调用恒 0）；
# - 新 prompt = 新 run -> 清空该 session 的核值（旧 run 起点不沿用）；
# - 缺失/None -> 清空（严格回退 BP-4）；两者皆无 -> None（不伪造 0、不按 session 封口）。
_KERNEL_RUN_START_MAX_SESSIONS = 10000
_kernel_run_start_seq: dict = {}
_kernel_run_start_seq_order: deque = deque()
_kernel_run_start_seq_lock = threading.Lock()


def _bp4_valid_run_start_seq(value: Any) -> Optional[int]:
    """`run_start_seq` 合法值：int（非 bool）且 >=0；其余（含 None）-> None。"""
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return int(value)
    return None


def _kernel_run_start_seq_reset() -> None:
    """清空核值采信缓存（BP-4 reset 联动 / 测试隔离）。"""
    with _kernel_run_start_seq_lock:
        _kernel_run_start_seq.clear()
        _kernel_run_start_seq_order.clear()


def _kernel_run_start_seq_record(session_id: str, value: Optional[int]) -> None:
    """登记核提供的 run 起点；`value=None` 表示清空该 session（缺失回退 BP-4）。"""
    if not session_id:
        return
    with _kernel_run_start_seq_lock:
        if value is None:
            _kernel_run_start_seq.pop(session_id, None)
            return
        if session_id not in _kernel_run_start_seq:
            _kernel_run_start_seq_order.append(session_id)
        _kernel_run_start_seq[session_id] = int(value)
        while len(_kernel_run_start_seq_order) > _KERNEL_RUN_START_MAX_SESSIONS:
            _kernel_run_start_seq.pop(_kernel_run_start_seq_order.popleft(), None)


def _kernel_run_start_seq_get(session_id: str) -> Optional[int]:
    """读核值采信缓存；未登记/非法 -> None（消费侧落 BP-4）。"""
    if not session_id:
        return None
    with _kernel_run_start_seq_lock:
        value = _kernel_run_start_seq.get(session_id)
    return _bp4_valid_run_start_seq(value)


def _resolve_run_start_seq(session_id: str) -> Optional[int]:
    """run 起点解析：核值与 BP-4 取 **monotonic max**（不伪造 0）。

    C3-FIX 原口径「核值优先 -> BP-4 回退」在陈旧 `/state` 核值（来自上一轮轮询、
    小于 prompt 时 BP-4 记录的新 run 起点）下会把 run 起点回退，使新 run 的
    post-terminal 边界误判成旧 run——durable 文本被吞（F702 G20 H1，桥/适配器
    run-scope 口径分叉）。run 起点只增不减：两值都合法取较大者，任一 None 取另一个，
    皆 None -> None（不伪造 0、不按 session 封口）。
    """
    kernel_value = _kernel_run_start_seq_get(session_id)
    bp4_value = _bp4_valid_run_start_seq(_bp4_run_start_seq_get(session_id))
    if kernel_value is None:
        return bp4_value
    if bp4_value is None:
        return kernel_value
    return max(kernel_value, bp4_value)


# R15 W1-E3（2026-11-18，变更档 20261118_模块0_停止确认fresh读.md）：
# 显式新鲜读取通道——停止确认不得复用 500ms 微缓存成功载荷。默认请求（无参数/头）
# 逐字节旧行为；`?fresh=1` 或 `X-Eureka-Fresh: 1` 才 bypass（值集固定，不做模糊匹配）。
_FRESH_FLAG_VALUES = frozenset(("1", "true", "yes", "on"))


def _is_fresh_flag(value: Any) -> bool:
    """显式 fresh 标志判据（非字符串 / 空串 / 其它值一律 False——不猜）。"""
    return isinstance(value, str) and value.strip().lower() in _FRESH_FLAG_VALUES


# ---- W2B（2026-11-29）：DeepSeek Files API 桥面代理（add-only） --------------------
# 纪律：
# 1. **只透传**——桥不解析 multipart、不重排字段、不改上游响应体；字段顺序
#    （`purpose` 在 `file` 之前）由客户端保证，桥原样转发原始 body 与 Content-Type。
# 2. **密钥只从 env / 只读 key overlay 文件读取、只进上游 Authorization 头**：绝不写日志、
#    绝不出现在响应体/响应头回传的敏感项里（客户端只收到上游 status + body + Content-Type）。
# 3. 上传/解析型请求超时 180s（`EUREKA_FILES_UPLOAD_TIMEOUT_S` 可覆写），其余 30s。
_FILES_UPLOAD_MAX_BYTES = 100 * 1024 * 1024
_FILES_UPLOAD_TIMEOUT_DEFAULT_S = 180.0
_FILES_OTHER_TIMEOUT_S = 30.0
_FILES_QUERY_KEYS = ("after", "limit", "order", "purpose")


class _FilesUpstreamUnreachable(Exception):
    """上游 Files API 网络不可达（映射 502 files_upstream_unreachable）。"""


class _FilesTimeout(Exception):
    """上游 Files API 超时（映射 504 files_timeout）。"""


def _files_provider_keys_path_candidates() -> list:
    """key overlay 候选路径：显式 env → userData → 临时目录默认（与核侧同口径）。"""
    candidates = []
    explicit = (os.environ.get("EUREKA_PROVIDER_KEYS_PATH") or "").strip()
    if explicit:
        candidates.append(explicit)
    user_data = (os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        candidates.append(os.path.join(
            user_data, "eureka", "provider", "provider_keys.json"))
    tag = (os.environ.get("EUREKA_INSTANCE_TAG") or "").strip() or "default"
    candidates.append(os.path.join(
        tempfile.gettempdir(), f"eureka-provider-keys-{tag}.json"))
    return candidates


def _files_provider_keys_overlay() -> dict:
    """只读 key overlay JSON（每次重读；缺失 / 坏 JSON / 非对象 fail-safe → `{}`）。

    取首个实际存在且可读的 JSON object；不打印、不落盘、不向客户端回显 key。
    """
    for path in _files_provider_keys_path_candidates():
        if not path or not os.path.isfile(path):
            continue
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
        except Exception:  # noqa: BLE001 - 缺失 / 坏 JSON / IO 异常继续下一候选
            continue
        if isinstance(data, dict):
            return data
    return {}


def _files_api_key() -> str:
    """Files API 密钥：env 优先，其次 key overlay 的 DeepSeek 项（每调用重读）。"""
    for name in ("EUREKA_DEEPSEEK_API_KEY", "DEEPSEEK_API_KEY"):
        value = (os.environ.get(name) or "").strip()
        if value:
            return value
    overlay = _files_provider_keys_overlay()
    for name in ("DEEPSEEK_API_KEY", "EUREKA_DEEPSEEK_API_KEY"):
        value = overlay.get(name)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


def _files_base_url() -> str:
    """Files API base（默认 `https://api.deepseek.com`；去尾斜杠）。"""
    raw = (os.environ.get("EUREKA_DEEPSEEK_BASE_URL") or "").strip() or "https://api.deepseek.com"
    return raw.rstrip("/")


def _files_upload_timeout_s() -> float:
    """上传/解析超时秒（env 覆写；非正/非法值回落 180s——不猜、不降到无保护）。"""
    raw = (os.environ.get("EUREKA_FILES_UPLOAD_TIMEOUT_S") or "").strip()
    if raw:
        try:
            value = float(raw)
        except ValueError:
            return _FILES_UPLOAD_TIMEOUT_DEFAULT_S
        if value > 0:
            return value
    return _FILES_UPLOAD_TIMEOUT_DEFAULT_S


def _files_query_pairs(query: Any) -> list:
    """仅透传白名单查询参数（after/limit/order/purpose；空值不转发）。"""
    if not isinstance(query, dict):
        return []
    pairs = []
    for key in _FILES_QUERY_KEYS:
        value = query.get(key)
        if isinstance(value, str) and value != "":
            pairs.append((key, value))
    return pairs


def _files_upstream_request(
    method: str,
    path: str,
    query: Any,
    body: Optional[bytes],
    content_type: Optional[str],
    timeout_s: float,
) -> tuple:
    """执行一次 Files API 透传，返回 `(status, body_bytes, content_type)`。

    上游 4xx/5xx **不抛异常**（原样返回，由调用方透传 status + body）；
    网络不可达抛 `_FilesUpstreamUnreachable`，超时抛 `_FilesTimeout`。
    """
    key = _files_api_key()
    if not key:
        raise _FilesUpstreamUnreachable("files provider unavailable")
    url = _files_base_url() + path
    pairs = _files_query_pairs(query)
    if pairs:
        url += "?" + urlencode(pairs)
    data = body if method in ("POST", "PUT", "PATCH") else None
    request = urllib.request.Request(url, data=data, method=method)
    # 密钥只进请求头；不打印、不允许随异常 message 外泄。
    request.add_header("Authorization", "Bearer " + key)
    if content_type:
        request.add_header("Content-Type", content_type)
    try:
        with urllib.request.urlopen(request, timeout=timeout_s) as response:
            return response.status, response.read(), response.headers.get("Content-Type")
    except urllib.error.HTTPError as exc:
        try:
            payload = exc.read()
        except Exception:  # noqa: BLE001 —— 读错体失败不改变上游 status 语义
            payload = b""
        resp_ctype = exc.headers.get("Content-Type") if exc.headers is not None else None
        return int(exc.code), payload or b"", resp_ctype
    except (urllib.error.URLError, OSError, ValueError) as exc:
        reason = getattr(exc, "reason", exc)
        timed_out = isinstance(reason, TimeoutError) or isinstance(exc, TimeoutError)
        if timed_out:
            raise _FilesTimeout("files upstream timeout") from exc
        raise _FilesUpstreamUnreachable("files upstream unreachable") from exc


async def _send_prompt_with_attachments(
    session_id: str,
    text: str,
    agent: Optional[str],
    attachments: list,
    location: Optional[dict] = None,
    model: Any = None,
    variant: Optional[str] = None,
) -> dict:
    """带 `attachments` 的 prompt 投递（add-only；字段原样透传，不改名）。

    复用适配层 `_request_json` 作为唯一核 HTTP 客户端，并沿用 `send_prompt` 的
    瞬态 503 有界重试语义（常量/判定函数同源，不复制规则值）。

    f45 P3：prokaryon（strict）下给出 ``model`` / ``variant`` 时改走原生
    ``POST /session/:id/prompt``（prompt_async 兼容层会丢弃 model/variant）；
    opencode 的 prompt_async 原生支持 model/variant，保持原路径。
    """
    payload: dict = {"parts": [{"type": "text", "text": text}]}
    if agent:
        payload["agent"] = agent
    payload["attachments"] = attachments
    # W6-A2：location 透传（add-only）——仅当 directory 为非空 str 时注入，缺省逐字旧行为。
    if isinstance(location, dict):
        directory = location.get("directory")
        if isinstance(directory, str) and directory:
            payload["location"] = location
    if model is not None:
        payload["model"] = model
    if variant is not None:
        payload["variant"] = variant
    _native = _kernel_cfg._is_strict_backend() and (
        model is not None or variant is not None)
    attempt_path = (f"/session/{session_id}/prompt" if _native
                    else f"/session/{session_id}/prompt_async")
    delays = tuple(getattr(_kernel_cfg, "SEND_PROMPT_TRANSIENT_RETRY_DELAYS", ()) or ())
    for delay in delays:
        try:
            await _kernel_cfg._request_json("POST", attempt_path, json_payload=payload)
            return {"id": session_id}
        except _kernel_cfg.KernelConnectionError as exc:
            if not _kernel_cfg._is_transient_send_prompt_503(exc):
                raise
            logger.debug(
                "[DBG] 带附件 prompt 瞬态 503，%.1fs 后重试（上限 %d 次） session=%s",
                delay, len(delays), session_id)
            await asyncio.sleep(delay)
    await _kernel_cfg._request_json("POST", attempt_path, json_payload=payload)
    return {"id": session_id}


# ---- 2026-12-08：指挥·议会档议会提示词读写（模块级 helper，不绑定 handler 实例） -

_COUNCIL_MODE_NAME = "指挥·议会档"


def _council_prompt_payload() -> dict:
    """议会提示词有效面的统一回显形状（GET / PUT / reset 共用）。"""
    override = _council.read_council_override()
    return {
        "effective": _council.resolve_council_text(),
        "default": _council.COUNCIL_DISCIPLINE_DEFAULT_TEXT,
        "override": override,
        "is_default": not override.strip(),
    }


def _rewrite_council_active_segment(mode_runtime: Any) -> None:
    """若当前档位为议会档，重写 active 段并 best-effort reload（失败仅告警）。

    ``mode_runtime`` 与档位端点同一解析口径：运行期档位 > 重启持久化档位 > 模块7 默认档。
    仅当解析结果为 ``指挥·议会档`` 时重写；其它档位不触碰 active 段。
    """
    try:
        runtime, u7 = mode_runtime()
        active = (
            runtime.get_mode_name()
            or _mode_control.load_persisted_mode()
            or u7.default_mode_name()
        )
    except Exception as exc:  # noqa: BLE001 - 档位解析失败不改已写入的覆盖
        logger.warning(
            "[WARN] 议会提示词写入后档位解析失败（覆盖已落盘）: %s: %s",
            type(exc).__name__,
            exc,
        )
        return
    if active != _COUNCIL_MODE_NAME:
        return
    try:
        _segment_sink.write_active_segment(
            _cap_gate.segment_mode_for_write(active, _madoka_gate.is_madoka_enabled())
        )
        _run_async(_kernel_cfg.reload_config_light())
    except Exception as exc:  # noqa: BLE001 - reload / 段写失败不改覆盖终态
        logger.warning(
            "[WARN] 议会提示词更新后段重写/重载失败（覆盖已落盘）: %s: %s",
            type(exc).__name__,
            exc,
        )


# ---- 2026-12-09：用户消息撤回（rewind）组合端点 helper（模块级，不绑定 handler 实例） --
#
# 语义（人类 2026-12-09 裁决）：撤回 = 撤回某条 user 消息及其后全部。桥的主通道 = 内核
# 受控截断（W1 POST /session/:sid/rewind）；CUI artifact 腿 best-effort（仅当目标为该会话
# 最后一条 user 消息时尝试 URSL undo），否则诚实 skipped。收据复用 eureka.undo.receipt/1
# 形状（渲染层 toUrslReceiptView 消费），不新增 public schema。


def _build_rewind_undo_intent(session_id: str, request_id: str) -> dict:
    """构造 URSL turn undo intent（artifact 腿用；与 UndoIntent DTO 字段一致）。"""
    return {
        "v": "eureka.undo.intent/1",
        "request_id": request_id,
        "actor": "human",
        "session_id": session_id,
        "kind": "turn",
        "scope": {"kind": "turn", "ref": None, "paths": None},
        "policy": {
            "version": "ursl.policy/1",
            "mode": "in_place",
            "allow_partial": True,
            "confirmation": "none",
            "max_latency_ms": 0,
        },
    }


def _rewind_verdict(session_ok: bool, artifact_status: str) -> str:
    """组合 verdict：session ok 且 artifact ok/not_required -> complete；其余 -> partial。

    artifact skipped/blocked 时**不得** complete（诚实边界，spec U5 / G-U5）。
    """
    if not session_ok:
        return "undecidable"
    if artifact_status in ("ok", "not_required"):
        return "complete"
    return "partial"


def _rewind_artifact_skipped(reason: str) -> dict:
    """artifact 腿诚实 skipped（无 artifact 目标 / 非最后 user 消息 / 无法解析）。"""
    return {
        "applied": [],
        "conflict": [],
        "skipped": [{"kind": "artifact", "reason": reason}],
        "status": "skipped",
    }


def _rewind_artifact_blocked(reason: str) -> dict:
    """artifact 腿 blocked（URSL 执行器 blocked / 不可用）。reason 来自既有枚举。"""
    return {
        "applied": [],
        "conflict": [],
        "skipped": [{"kind": "artifact", "reason": reason}],
        "status": "blocked",
    }


def _rewind_artifact_reason(artifact_leg: dict) -> str:
    """从 artifact 腿取可读原因（优先 skipped[].reason；否则退回 status）。"""
    skipped = artifact_leg.get("skipped") if isinstance(artifact_leg, dict) else None
    if isinstance(skipped, list):
        for item in skipped:
            if isinstance(item, dict):
                reason = item.get("reason")
                if isinstance(reason, str) and reason:
                    return reason
    status = str(artifact_leg.get("status") or "") if isinstance(artifact_leg, dict) else ""
    return status or "artifact_leg_unresolved"


def _rewind_error_message(text: str) -> str:
    """从内核错误异常文本里提取可读 message（best-effort；失败退回原文本截断）。"""
    start = text.find("{")
    if start >= 0:
        try:
            payload = json.loads(text[start:])
        except (ValueError, TypeError):
            payload = None
        if isinstance(payload, dict):
            err = payload.get("error")
            if isinstance(err, dict):
                message = err.get("message")
                if isinstance(message, str) and message.strip():
                    return message.strip()
            message = payload.get("message")
            if isinstance(message, str) and message.strip():
                return message.strip()
    return text[:200]


async def _rewind_fetch_last_user_message_id(session_id: str) -> Optional[str]:
    """读内核历史，返回**最后一条** role=user 的 message_id；取不到 -> None（按非最后处理）。

    注意：调用方须在**内核截断前**求值——截断后目标消息已不存在。历史列表倒序（最新在前），
    首个命中 role=user 即最后一条 user 消息。
    """
    messages: Any = None
    try:
        messages = await _bp2_compat_messages_with_seq(session_id)
    except Exception:  # noqa: BLE001 —— 形状/网络/后端差异：回落全量投影
        messages = None
    if messages is None:
        try:
            messages = await fetch_session_messages(session_id)
        except Exception:  # noqa: BLE001 —— 取不到 -> 诚实按非最后处理
            return None
    for item in messages or ():
        if not isinstance(item, dict):
            continue
        role = item.get("role") or item.get("type")
        if role != "user":
            continue
        mid = item.get("id") or item.get("message_id")
        if isinstance(mid, str) and mid:
            return mid
        return None
    return None


async def _rewind_call_kernel(session_id: str, before_message_id: str) -> Optional[dict]:
    """调用内核受控截断端点（W1 契约：POST /session/:sid/rewind）。"""
    return await _kernel_cfg._request_json(
        "POST",
        f"/session/{session_id}/rewind",
        json_payload={"before_message_id": before_message_id},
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
        # f26 WP5 档位应用端点（2026-11-02，M 车道）：尾部 append，不改既有路由。
        # POST /api/governance/mode {"mode": "贤者|指挥|疯狂|常规档|指挥档|狂奔档"}
        (re.compile(r"^/api/governance/mode$"), "POST", "_handle_apply_mode"),
        (re.compile(r"^/api/governance/mode$"), "GET", "_handle_get_mode"),
        # f26 W4-M1 WP1：madoka 抽象层启闭状态（GET 公开读 / POST 机器令牌门）。
        (re.compile(r"^/api/madoka/state$"), "GET", "_handle_get_madoka_state"),
        (re.compile(r"^/api/madoka/state$"), "POST", "_handle_set_madoka_state"),
        # f28 WP2 能力端点（2026-11-02，M 车道）：尾部 append；核形状直通。
        (re.compile(r"^/api/session/(?P<sid>[^/]+)/revert$"), "POST", "_handle_session_revert"),
        (re.compile(r"^/api/session/(?P<sid>[^/]+)/unrevert$"), "POST", "_handle_session_unrevert"),
        (re.compile(r"^/api/session/(?P<sid>[^/]+)/summarize$"), "POST", "_handle_session_summarize"),
        (re.compile(r"^/api/session/(?P<sid>[^/]+)/fork$"), "POST", "_handle_session_fork"),
        (re.compile(r"^/api/session/(?P<sid>[^/]+)$"), "PATCH", "_handle_session_title_update"),
        (re.compile(r"^/api/session/(?P<sid>[^/]+)$"), "DELETE", "_handle_session_delete"),
        (
            re.compile(r"^/api/session/(?P<sid>[^/]+)/message/(?P<mid>[^/]+)$"),
            "DELETE",
            "_handle_message_delete",
        ),
        (
            re.compile(r"^/api/session/(?P<sid>[^/]+)/message/(?P<mid>[^/]+)/part/(?P<pid>[^/]+)$"),
            "DELETE",
            "_handle_part_delete",
        ),
        (
            re.compile(r"^/api/session/(?P<sid>[^/]+)/message/(?P<mid>[^/]+)/part/(?P<pid>[^/]+)$"),
            "PATCH",
            "_handle_part_update",
        ),
        # f37 C-HSG-16 S5（2026-11-04）：HSG push 只读观测面（尾部 append，不改既有路由）。
        (re.compile(r"^/api/hsg/signal/latest$"), "GET", "_handle_hsg_signal_latest"),
        (re.compile(r"^/api/hsg/signal/log$"), "GET", "_handle_hsg_signal_log"),
        # f37 WP5（2026-11-11）：HSG 声明头段拼接面只读观测（尾部 append，不改既有路由）。
        (re.compile(r"^/api/hsg/header/context$"), "GET", "_handle_hsg_header_context"),
        # f28 C2（2026-11-04）：能力语义只读投影（供 C6 / 观测面消费；无副作用）
        (re.compile(r"^/api/capability/semantics$"), "GET", "_handle_capability_semantics"),
        # f35（2026-11-09，跨支线最小方案）：受限 U6 信号注入（root_pacing 白名单）。
        # 尾部 append，不改变既有 17 条在前路由的匹配行为；鉴权沿用机器令牌惯例。
        (re.compile(r"^/api/u6/signal$"), "POST", "_handle_u6_signal"),
    ]

    # BP-2（F701-a W8，2026-11-16）：V3 原生语义投影只读路由。
    # 独立列表 + `_dispatch` 尾部追加迭代：既有 `_ROUTES` 17 条冻结表/总数 42 不变
    # （test_u0_blackbox 的 add-only 红线保持），新路由只在此追加。
    # /state = TX-3 fetch_session_state 透传；/active = 核 busy 集合派生（与旧
    # /api/session/status 同源）。
    # GB2 Wave3（2026-11-18，f24）追加：URSL undo/recovery（渲染层 useMessageOperations
    # 真实调用路径）、幂等账本只读投影（含 alias）、children 派生（不新增内核端点）、
    # HSG anchor 骨架（on_hold_hsg：只探测 anchor_snapshot，未接线即 503）。
    # 注：list 直连核（GET /api/session 由 U0 消费者使用），本桥只为 above 四项新增路由。
    _BP2_NATIVE_ROUTES = [
        (re.compile(r"^/api/session/(?P<sid>[^/]+)/state$"), "GET", "_handle_native_session_state"),
        (re.compile(r"^/api/session/active$"), "GET", "_handle_native_active_sessions"),
        (re.compile(r"^/api/session/(?P<sid>[^/]+)/undo$"), "POST", "_handle_session_undo"),
        (re.compile(r"^/api/session/(?P<sid>[^/]+)/recovery$"), "POST", "_handle_session_recovery"),
        (re.compile(r"^/api/idempotency$"), "GET", "_handle_idempotency"),
        (re.compile(r"^/api/capability/ledger$"), "GET", "_handle_idempotency"),
        (re.compile(r"^/api/session/(?P<sid>[^/]+)/children$"), "GET", "_handle_session_children"),
        (re.compile(r"^/api/hsg/anchor$"), "GET", "_handle_hsg_anchor"),
        # f37 W1-C4（2026-11-19）：持久 index → InjectionSegment 只读投影。
        # 独立 BP2 追加（`_ROUTES` 的 17+25 冻结表不变，add-only 红线保持）；
        # index 不可用 → 503 显式错误，不以空 items 冒充「无锚点」。
        (re.compile(r"^/api/hsg/injection/segment$"), "GET", "_handle_hsg_injection_segment"),
        # f37 W1-C11（2026-11-19）：生产只读观测面（add-only；`_ROUTES` 冻结表不变）。
        # snapshot = index → D2 候选行快照；pending = pending_status / blocking rows。
        (re.compile(r"^/api/hsg/snapshot$"), "GET", "_handle_hsg_snapshot"),
        (re.compile(r"^/api/hsg/pending$"), "GET", "_handle_hsg_pending"),
        # f42 P1（2026-11-27，owner=U0/F702）：会话列表只读代理——核 GET /session 透传。
        # add-only；`_ROUTES` 42/17 冻结表不动（test_u0_blackbox 红线）。
        (re.compile(r"^/api/session$"), "GET", "_handle_session_list"),
        # W2B（2026-11-29）：DeepSeek Files API 透传（add-only；`_ROUTES` 冻结表不动）。
        # POST multipart 原始 body 直转（purpose 在 file 之前的顺序由客户端保证）；
        # GET 透传 after/limit/order/purpose；DELETE 透传 /files/:id。
        (re.compile(r"^/api/files$"), "POST", "_handle_files_upload"),
        (re.compile(r"^/api/files$"), "GET", "_handle_files_list"),
        (re.compile(r"^/api/files/(?P<fid>[^/]+)$"), "DELETE", "_handle_files_delete"),
    ]

    # f45 P3（2026-12-03）：自定义 agent 管理面代理（add-only）。
    # 独立列表 + `_dispatch` 尾部追加：`_ROUTES` 42 冻结表与 `_BP2_NATIVE_ROUTES`
    # 均不改动。核侧形状/状态码/错误信封原样转发（不套 `{"data": ...}`）。
    # `/api/agent/tools` 必须先于 item 匹配（同一列表按序匹配）。
    _F45_AGENT_ROUTES = [
        (re.compile(r"^/api/agent$"), "GET", "_handle_agent_list"),
        (re.compile(r"^/api/agent$"), "POST", "_handle_agent_create"),
        (re.compile(r"^/api/agent/tools$"), "GET", "_handle_agent_tools"),
        (re.compile(r"^/api/agent/(?P<aid>[^/]+)$"), "GET", "_handle_agent_get"),
        (re.compile(r"^/api/agent/(?P<aid>[^/]+)$"), "PUT", "_handle_agent_update"),
        (re.compile(r"^/api/agent/(?P<aid>[^/]+)$"), "DELETE", "_handle_agent_delete"),
        (
            re.compile(r"^/api/session/(?P<sid>[^/]+)/agent$"),
            "POST",
            "_handle_session_agent_bind",
        ),
    ]

    # 2026-12-08：指挥·议会档议会提示词读写（add-only）。独立列表 + `_dispatch`
    # 尾部追加：`_ROUTES` 42 冻结表、`_BP2_NATIVE_ROUTES` 15 冻结表、`_F45_AGENT_ROUTES`
    # 均不改动（守 test_u0_blackbox / test_u0_gb2_endpoints 的 add-only 红线）。
    # GET 公开只读；PUT / reset 走 `X-Eureka-Mode-Token` 机器令牌门（与档位端点同口径）。
    _COUNCIL_ROUTES = [
        (
            re.compile(r"^/api/governance/council-prompt$"),
            "GET",
            "_handle_get_council_prompt",
        ),
        (
            re.compile(r"^/api/governance/council-prompt$"),
            "PUT",
            "_handle_put_council_prompt",
        ),
        (
            re.compile(r"^/api/governance/council-prompt/reset$"),
            "POST",
            "_handle_reset_council_prompt",
        ),
    ]

    # 2026-12-09：上下文用量展示 Phase B——provider 契约 context 上限只读端点（add-only）。
    # 独立列表 + `_dispatch` 尾部追加：`_ROUTES` 42 冻结表、`_BP2_NATIVE_ROUTES` 15
    # 冻结表、`_F45_AGENT_ROUTES`、`_COUNCIL_ROUTES` 均不改动（守 add-only 红线）。
    _PROVIDER_LIMITS_ROUTES = [
        (
            re.compile(r"^/api/providers/limits$"),
            "GET",
            "_handle_provider_limits",
        ),
    ]

    # 2026-12-10：思考档位 catalog（add-only）。桥只代理核端点，不复制方言。
    _PROVIDER_CATALOG_ROUTES = [
        (
            re.compile(r"^/api/providers/catalog$"),
            "GET",
            "_handle_provider_catalog",
        ),
    ]

    # 2026-12-09：用户消息撤回（rewind）组合端点（add-only）。独立列表 + `_dispatch`
    # 尾部追加：`_ROUTES` 42 / `_BP2_NATIVE_ROUTES` 15 冻结表均不改动（守 add-only 红线）。
    # 主通道 = 内核受控截断（POST /session/:sid/rewind）；CUI artifact 腿 best-effort。
    _REWIND_ROUTES = [
        (
            re.compile(r"^/api/session/(?P<sid>[^/]+)/rewind$"),
            "POST",
            "_handle_session_rewind",
        ),
    ]

    # 2026-12-10：压缩生命周期状态/取消（add-only）。独立列表 + `_dispatch` 尾部追加：
    # `_ROUTES` / `_BP2_NATIVE_ROUTES` / `_F45_AGENT_ROUTES` 冻结表均不改动。
    # summarize（POST）已在 `_ROUTES`，由 `preserve_status` 保真转发 202/200/409；
    # 本列表只补 GET 状态与 cancel，核侧状态码/错误信封原样透传。
    _COMPACTION_ROUTES = [
        (
            re.compile(r"^/api/session/(?P<sid>[^/]+)/compaction$"),
            "GET",
            "_handle_session_compaction_state",
        ),
        (
            re.compile(r"^/api/session/(?P<sid>[^/]+)/compaction/cancel$"),
            "POST",
            "_handle_session_compaction_cancel",
        ),
    ]

    # 2026-12-10：MCP 管理面（add-only）。独立列表 + `_dispatch` 尾部追加；
    # `_ROUTES` / `_BP2_NATIVE_ROUTES` / `_F45_AGENT_ROUTES` 冻结表均不改动。
    # 只代理核端点，核侧状态码/错误信封原样透传。
    _MCP_ROUTES = [
        (re.compile(r"^/api/mcp$"), "GET", "_handle_mcp_snapshot"),
        (re.compile(r"^/api/mcp$"), "PUT", "_handle_mcp_update"),
        (re.compile(r"^/api/mcp/reload$"), "POST", "_handle_mcp_reload"),
        (re.compile(r"^/api/mcp/test$"), "POST", "_handle_mcp_test"),
        # v2（2026-12-10，add-only）：诊断快照 + artifact 二进制下载。
        (re.compile(r"^/api/mcp/diagnostics$"), "GET", "_handle_mcp_diagnostics"),
        (re.compile(r"^/api/mcp/artifact/(?P<aid>[^/]+)$"), "GET", "_handle_mcp_artifact"),
        # v2 Wave B（2026-12-10，add-only）：per-server resources/prompts 只读代理。
        (re.compile(r"^/api/mcp/servers/(?P<sid>[^/]+)/resources$"), "GET",
         "_handle_mcp_server_resources"),
        (re.compile(r"^/api/mcp/servers/(?P<sid>[^/]+)/resources/read$"), "POST",
         "_handle_mcp_server_resource_read"),
        (re.compile(r"^/api/mcp/servers/(?P<sid>[^/]+)/prompts$"), "GET",
         "_handle_mcp_server_prompts"),
        (re.compile(r"^/api/mcp/servers/(?P<sid>[^/]+)/prompts/get$"), "POST",
         "_handle_mcp_server_prompt_get"),
    ]

    # 2026-12-18：会话工作区目录只读 catalog（add-only）。独立列表 + `_dispatch` 尾部追加：
    # `_ROUTES` 42 冻结表、`_BP2_NATIVE_ROUTES` 15 冻结表均不改动（守 add-only 红线）。
    _SESSION_CATALOG_ROUTES = [
        (re.compile(r"^/api/session/catalog$"), "GET", "_handle_session_catalog"),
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
        """[γ]：请求解析成功后按请求领取 worker 槽（空闲窗口不占槽）。

        B1（2026-12-04）：`/healthz` 豁免 worker 槽——健康探针为纯进程内自报、无核
        依赖；若也取 worker 槽，慢核 + status 洪水占满 24 worker 时探针会连 `parse_request`
        都拿不到槽而超时（事故现场）。豁免后 healthz 始终可服务（连接准入仍受
        `_conn_slot`/`BRIDGE_MAX_CONNECTIONS` 约束，线程数有界）。
        """
        ok = super().parse_request()
        if ok and self._per_request_mode():
            server = self.server
            path_only = urlsplit(getattr(self, "path", "") or "").path
            if path_only != "/healthz":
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

    def _coalesced_read(self, key: str, fn: Any, cacheable: Any = None,
                        fresh: bool = False, wait_timeout_s: Optional[float] = None) -> Any:
        """[β]：经微合流器执行只读计算（无合流器 = 逐字节旧行为，直调）。

        `fresh=True`（R15 W1-E3）：不复用 TTL 微缓存载荷（停止确认专用）。
        `wait_timeout_s`（B1）：follower 有界等待；`None` = 类缺省 300s（旧行为）。
        """
        coalescer = getattr(self.server, "_read_coalescer", None)
        if coalescer is None:
            return fn()
        return coalescer.run(key, fn, cacheable=cacheable, fresh=fresh,
                             wait_timeout_s=wait_timeout_s)

    def _status_read_acquire(self) -> bool:
        """B1：status/active 专用并发准入（非阻塞；超上限快速 503）。

        `_status_slot is None`（关闭上限）= 旧行为，恒放行且不追踪 busy 计数。
        """
        slot = getattr(self.server, "_status_slot", None)
        if slot is None:
            return True
        if slot.acquire(blocking=False):
            metrics = getattr(self.server, "_metrics", None)
            if metrics is not None:
                metrics.mark_session_status("busy_start")
            return True
        metrics = getattr(self.server, "_metrics", None)
        if metrics is not None:
            metrics.mark_session_status("rejected")
        return False

    def _status_read_release(self) -> None:
        """B1：status/active 专用并发释放（幂等；与 `_status_read_acquire` 成对）。"""
        slot = getattr(self.server, "_status_slot", None)
        if slot is None:
            return
        try:
            slot.release()
        except ValueError:  # BoundedSemaphore 超放：防御性吞噬（不重复记账）
            return
        metrics = getattr(self.server, "_metrics", None)
        if metrics is not None:
            metrics.mark_session_status("busy_end")

    def _send_status_overloaded(self) -> None:
        """B1：status/active 并发上限已满 → 快速 503（可重试）。"""
        self._send_json(503, _bp2_error(
            "BRIDGE_SESSION_STATUS_OVERLOADED",
            "会话状态读取并发已满（有界快速失败），请稍后重试",
            retryable=True,
        ))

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

    def _send_json(self, status: int, payload: dict,
                   extra_headers: Optional[dict] = None) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        for name, value in (extra_headers or {}).items():
            self.send_header(str(name), str(value))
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

    def _reject_if_madoka_off(self, capability_id: str) -> bool:
        """f26 W4-M1b WP7：chat 态 bridge 面能力拒绝（503 + 结构化理由）。

        Returns:
            True = 已拒绝并写出响应（调用方应 return）；False = eureka 态，放行。
        """
        rejection = _cap_gate.bridge_rejection(capability_id)
        if rejection is None:
            return False
        self._send_json(503, rejection)
        return True

    # ---- 路由分发 --------------------------------------------------------------

    def _dispatch(self, method: str) -> None:
        parsed = urlsplit(self.path)
        path = parsed.path
        query = {key: values[0] for key, values in parse_qs(parsed.query).items() if values}
        # W6-A（add-only）：保留显式空串的 workspace_root（`?workspace_root=`）供核返回空表。
        if "workspace_root" not in query:
            _blank_ws = parse_qs(parsed.query, keep_blank_values=True).get("workspace_root")
            if _blank_ws:
                query["workspace_root"] = _blank_ws[0]
        for pattern, route_method, handler_name in (
                self._ROUTES + self._BP2_NATIVE_ROUTES + self._F45_AGENT_ROUTES
                + self._COUNCIL_ROUTES + self._PROVIDER_LIMITS_ROUTES
                + self._PROVIDER_CATALOG_ROUTES + self._REWIND_ROUTES
                + self._COMPACTION_ROUTES
                + self._MCP_ROUTES
                + self._SESSION_CATALOG_ROUTES):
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

    def do_PATCH(self) -> None:
        self._dispatch("PATCH")

    def do_PUT(self) -> None:
        self._dispatch("PUT")

    def do_DELETE(self) -> None:
        self._dispatch("DELETE")

    # ---- 端点实现（薄封装：直接调 u0_kernel_adapter async 函数） -------------------

    def _handle_create_session(self, _params: dict) -> None:
        """POST /api/session -> create_session（薄封装：透传 id/agent/model）。"""

        async def _run(body: dict) -> Optional[dict]:
            # model 对齐核 Model.Ref（{id, providerID, variant?}），透传后核绑定该模型；
            # location（W6-A）原样透传 create_session，由 adapter 侧判定 directory 非空后注入。
            session_id = body.get("id")
            agent = body.get("agent")
            model = body.get("model")
            location = body.get("location")
            result = await create_session(
                session_id=session_id, agent=agent, model=model, location=location
            )
            payload = dict(result)
            try:
                _hsg_signal.note_session_created(
                    _hsg_signal.session_id_from_result(payload),
                    agent=str(agent or ""),
                )
            except Exception as exc:  # noqa: BLE001 —— HSG 观测失败不阻断会话创建
                logger.debug("[DBG] HSG session_start 跳过: %s: %s", type(exc).__name__, exc)
            try:
                sid = payload.get("id") or payload.get("sessionID") or payload.get("session_id")
                if not sid and isinstance(payload.get("data"), dict):
                    nested = payload["data"]
                    sid = (
                        nested.get("id")
                        or nested.get("sessionID")
                        or nested.get("session_id")
                    )
                location_obj = location if isinstance(location, dict) else {}
                directory = location_obj.get("directory")
                if (
                    isinstance(sid, str) and sid
                    and isinstance(directory, str) and directory.strip()
                ):
                    model_obj = model if isinstance(model, dict) else {}
                    model_id = model_obj.get("id")
                    _directory_register_created_session(
                        directory,
                        sid,
                        agent=agent if isinstance(agent, str) else None,
                        model=model_id if isinstance(model_id, str) else None,
                        title=body.get("title") if isinstance(body.get("title"), str) else None,
                    )
            except Exception as exc:  # noqa: BLE001 —— 目录登记失败不影响创建响应
                logger.warning("[WARN] create_session 目录登记异常（忽略）: %s: %s",
                               type(exc).__name__, exc)
            return payload

        body = self._read_json_body()
        self._send_success(_run_async(_run(body)))

    def _handle_session_status(self, params: dict) -> None:
        """GET /api/session/status -> fetch_busy_session_ids（核真相 busy id 全集，D-B6-F）。

        E17 门控主会话活跃信号的核真相源：桥接直驱回合（与产品 sendKernelPrompt 同
        端点）不经渲染层 relay，核 GET /session/status 是驱动方无关权威。薄封装——
        异常映射走既有 U0 异常 -> 4xx/5xx 管道（消费侧 fail-closed 由 TS 门控承载）。

        F21 R17-B1 [β]：微合流（全局键；成功载荷 = list，异常/非 list 不缓存）。

        R15 W1-E3（2026-11-18）：显式新鲜通道 `?fresh=1` / `X-Eureka-Fresh: 1`——
        停止确认**不得**复用 TTL 微缓存成功载荷（允许加入同刻在途请求=新数据）。
        默认请求（无参数/头）逐字节旧行为。

        B1（2026-12-04，Eureka 会话假死事故）：专用并发上限（超限快速 503）+
        有界失败（leader 核读 + follower 等待同界，超界 504）——防慢核时本端点占满
        全部 worker 300s 拖垮全桥。
        """

        async def _run() -> Optional[list]:
            return await _await_status_read(
                fetch_busy_session_ids(), float(BRIDGE_SESSION_STATUS_TIMEOUT_S))

        query = params.get("_query") if isinstance(params, dict) else None
        query_fresh = query.get("fresh") if isinstance(query, dict) else None
        headers = getattr(self, "headers", None)
        header_fresh = headers.get("X-Eureka-Fresh") if headers is not None else None
        fresh = _is_fresh_flag(query_fresh) or _is_fresh_flag(header_fresh)
        if not self._status_read_acquire():
            self._send_status_overloaded()
            return
        try:
            timeout_s = float(BRIDGE_SESSION_STATUS_TIMEOUT_S)
            result = self._coalesced_read(
                "session-status",
                lambda: _run_async(_run()),
                cacheable=lambda r: isinstance(r, list),
                fresh=fresh,
                wait_timeout_s=(timeout_s if timeout_s > 0 else None),
            )
        except KernelTimeoutError:
            metrics = getattr(self.server, "_metrics", None)
            if metrics is not None:
                metrics.mark_session_status("timeout")
            raise
        finally:
            self._status_read_release()
        if _status_axes_requested(query) and isinstance(result, list):
            axes_map = _run_async(_fetch_status_axes_map(result))
            self._send_success({
                "session_ids": result,
                "axes": axes_map,
                "source": "kernel:/state",
            })
            return
        self._send_success(result)

    def _handle_send_prompt(self, params: dict) -> None:
        """POST /api/session/:sid/prompt -> send_prompt（body: {"prompt": {"text": ...}, "agent"?}）。

        f37 W7 D2（2026-10-29）：核受理（200）后登记活跃回合并起**有界完成轮询**（兜底，
        不替代事件路径）。若回合期间桥已从 SSE 观测到终态（terminalSeen=True）→ 轮询不
        kick（防重复触发）；否则读核投影判完成 → `b7_kick("prompt.poll.completed")`。
        登记/轮询失败不得影响 prompt 返回（异常吞掉记日志）。
        """

        async def _run(session_id: str, body: dict) -> Optional[dict]:
            prompt_obj = body.get("prompt")
            text = prompt_obj.get("text") if isinstance(prompt_obj, dict) else None
            if not isinstance(text, str) or not text:
                raise ValueError("请求体缺少 prompt.text（非空字符串）")
            raw_agent = body.get("agent")
            agent = raw_agent if isinstance(raw_agent, str) and raw_agent else None
            # f45 P3：模型/思考档位透传（add-only）。model 原样转发（核统一归一：
            # str / {provider,model_id} / opencode {id,providerID}）；variant 顶层优先，
            # 缺省时从 opencode Model.Ref 的 model.variant 提升（对齐 bind 端点语义）。
            model = body.get("model")
            variant = body.get("variant")
            if variant is None and isinstance(model, dict):
                embedded = model.get("variant")
                if isinstance(embedded, str) and embedded.strip():
                    variant = embedded.strip()
            # W6-A2（add-only）：可选 location 透传；仅原样转发，语义由 adapter 判定
            # （directory 非空 str 才注入核 payload，缺省逐字旧行为）。
            location = body.get("location")
            # W2B（2026-11-29，add-only）：可选 attachments 透传。仅 1 次浅校验
            # （list 且 ≤20），其余语义由核校验；字段名/形状原样转发，不改写。
            raw_attachments = body.get("attachments")
            attachments: Optional[list] = None
            if raw_attachments is not None:
                if not isinstance(raw_attachments, list) or len(raw_attachments) > 20:
                    raise ValueError("attachments 须为 list 且长度 ≤20")
                attachments = raw_attachments
            injected: list = []
            prompt_text = text
            # 2026-12-15：HSG 按工程仓注入 —— 优先请求体 location.directory，
            # 缺失时在 async 内查询核会话 metadata.workspace_root（限时且失败不阻断）。
            repo_root = _resolve_prompt_repo(location, None)
            if not repo_root:
                meta_payload: Any = None
                try:
                    meta_payload = await asyncio.wait_for(
                        _kernel_cfg._request_json(
                            "GET", f"/session/{session_id}", not_found_ok=True
                        ),
                        timeout=1.5,
                    )
                except Exception as exc:  # noqa: BLE001 —— 查询失败仅 debug，不阻断
                    logger.debug(
                        "[DBG] HSG 仓库解析：会话 metadata 查询跳过: %s: %s",
                        type(exc).__name__, exc,
                    )
                    meta_payload = None
                repo_root = _resolve_prompt_repo(None, meta_payload)
            try:
                if repo_root:
                    prompt_text, injected = _hsg_signal.prepare_prompt(
                        session_id, text, repo_root=repo_root
                    )
                else:
                    prompt_text, injected = _hsg_signal.prepare_prompt(session_id, text)
            except Exception as exc:  # noqa: BLE001 —— HSG 注入失败退回原文
                logger.debug("[DBG] HSG prompt 注入跳过: %s: %s", type(exc).__name__, exc)
            # BP-4（W17/I-1=1C）：send 前捕获本 run 起点（当前 seq）；失败 = unknown，
            # 不得阻断 prompt（prompt 路径优先）。
            run_start_seq: Optional[int] = None
            try:
                pre_state = await _kernel_cfg.fetch_session_state(session_id)
                run_start_seq = _bp4_state_seq_value(pre_state)
            except Exception as exc:  # noqa: BLE001 —— 捕获失败记 unknown，不阻断 prompt
                logger.warning(
                    "[WARN] run_start_seq 捕获失败（记为 unknown，不阻断 prompt）: %s: %s",
                    type(exc).__name__, exc)
                run_start_seq = None
            # 新 prompt = 新 run：登记在 send **之前**（R15）——事件侧 run 作用域必须
            # 先有起点；否则 await send 期间到达的新 run 事件会被归到上一 run（旧 run
            # 吞新 run）。捕获失败仍登记 None（旧值不沿用）；/state 出口语义不变。
            _bp4_run_start_seq_record(session_id, run_start_seq)
            # C3-FIX：新 run 起点 = 新身份 -> 清空该 session 的核值采信缓存（旧 run
            # 的核值不得沿用；随后由显式 `/state` 出口重新采信本 run 核值）。
            _kernel_run_start_seq_record(session_id, None)
            _extra: dict = {}
            if model is not None:
                _extra["model"] = model
            if variant is not None:
                _extra["variant"] = variant
            if attachments is None:
                result = await send_prompt(
                    session_id, prompt_text, agent=agent, location=location, **_extra)
            else:
                result = await _send_prompt_with_attachments(
                    session_id, prompt_text, agent, attachments, location=location, **_extra)
            try:
                token = _b7_register_prompt_turn(session_id)
                _b7_start_prompt_poll(session_id, token)
            except Exception as exc:  # noqa: BLE001 —— 兜底面故障不阻断 prompt 路径
                logger.warning("[WARN] f37 prompt 兜底登记/轮询启动异常（不阻断）: %s: %s",
                               type(exc).__name__, exc)
            payload = dict(result)
            if injected:
                payload["hsg_signal_injected"] = len(injected)
            return payload

        body = self._read_json_body()
        self._send_success(_run_async(_run(params["sid"], body)))

    # ---- f45 P3：自定义 agent 管理面代理（核 /api/agent* 原样转发） --------------

    def _send_kernel_proxy_result(self, status: int, payload: Any) -> None:
        """原样回传核状态码与 body（不套 `{"data": ...}` 包裹）。

        - 204 / 2xx 空体 -> 空响应体（DELETE 成功等）；
        - dict body -> 原样 JSON（含核错误信封）；
        - 非 dict（契约外）-> 包 `{"data": ...}` 保留原始值（不伪造形状）。
        """
        if status == 204 or (payload is None and 200 <= status < 300):
            code = status if isinstance(status, int) and status > 0 else 200
            self.send_response(code)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if isinstance(payload, dict):
            self._send_json(status, payload)
            return
        self._send_json(status, {"data": payload})

    def _proxy_kernel_json(self, method: str, path: str, *,
                           body: Optional[dict] = None,
                           has_body: bool = False) -> None:
        """转发到核并保留状态码/错误信封（>=400 不抛，原样回传核 body）。

        网络/超时异常经 `_bp2_map_upstream_error` 映射（503/504），不伪造成 200。
        """
        async def _run() -> Any:
            kwargs: dict = {}
            if has_body:
                kwargs["json_payload"] = body
            return await _kernel_cfg._tx_http_json(method, path, **kwargs)

        try:
            status, payload = _run_async(_run())
        except Exception as exc:  # noqa: BLE001 —— 桥接边界：统一映射 typed 错误
            status, payload = _bp2_map_upstream_error(exc)
            self._send_json(status, payload)
            return
        self._send_kernel_proxy_result(status, payload)

    def _proxy_kernel_raw(self, method: str, path: str) -> None:
        """转发到核并原样回传二进制 body（artifact 下载用；不套 JSON 信封）。"""
        async def _run() -> Any:
            strict = getattr(_kernel_cfg, "_is_strict_backend", None)
            ensure = getattr(_kernel_cfg, "_ensure_strict_ready", None)
            try:
                if callable(strict) and strict() and callable(ensure):
                    await ensure()
            except Exception:  # noqa: BLE001 - 严格后端探测失败不阻断
                pass
            client = _kernel_cfg._get_shared_client(_kernel_cfg.REQUEST_TIMEOUT)
            return await client.request(method, path)

        try:
            response = _run_async(_run())
        except Exception as exc:  # noqa: BLE001 —— 桥接边界：统一映射 typed 错误
            status, payload = _bp2_map_upstream_error(exc)
            self._send_json(status, payload)
            return
        raw = response.content
        content_type = response.headers.get("content-type") or "application/octet-stream"
        self.send_response(response.status_code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        try:
            self.wfile.write(raw)
        except OSError:
            pass

    def _handle_agent_list(self, _params: dict) -> None:
        """GET /api/agent -> 核 GET /api/agent（`{agents, errors}`）。"""
        self._proxy_kernel_json("GET", "/api/agent")

    def _handle_agent_create(self, _params: dict) -> None:
        """POST /api/agent -> 核 POST /api/agent（201/400/409 原样保留）。"""
        self._proxy_kernel_json(
            "POST", "/api/agent", body=self._read_json_body(), has_body=True)

    def _handle_agent_tools(self, _params: dict) -> None:
        """GET /api/agent/tools -> 核 GET /api/agent/tools（`{tools}`）。"""
        self._proxy_kernel_json("GET", "/api/agent/tools")

    def _handle_agent_get(self, params: dict) -> None:
        """GET /api/agent/:id -> 核 GET /api/agent/:id（含 prompt；未知 404）。"""
        agent_id = quote(str(params.get("aid") or ""), safe="")
        self._proxy_kernel_json("GET", f"/api/agent/{agent_id}")

    def _handle_agent_update(self, params: dict) -> None:
        """PUT /api/agent/:id -> 核 PUT /api/agent/:id（200/400/404）。"""
        agent_id = quote(str(params.get("aid") or ""), safe="")
        self._proxy_kernel_json(
            "PUT", f"/api/agent/{agent_id}", body=self._read_json_body(), has_body=True)

    def _handle_agent_delete(self, params: dict) -> None:
        """DELETE /api/agent/:id -> 核 DELETE /api/agent/:id（204/404/403）。"""
        agent_id = quote(str(params.get("aid") or ""), safe="")
        self._proxy_kernel_json("DELETE", f"/api/agent/{agent_id}")

    def _handle_session_agent_bind(self, params: dict) -> None:
        """POST /api/session/:sid/agent -> 核会话绑定（200/400/404/409/503 原样）。"""
        session_id = quote(str(params.get("sid") or ""), safe="")
        self._proxy_kernel_json(
            "POST", f"/api/session/{session_id}/agent",
            body=self._read_json_body(), has_body=True)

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

    # ---- f26 WP5：档位应用端点（U7 → U3） --------------------------------------
    #
    # 桥 = 组合根：模块3/模块7 的惰性导入是 U0 既有编排先例
    # （u0_governance_consumer 动态导入 U1/U2/U3，见其模块 docstring）。
    # 本端点不复制档位语义：映射/编译/门控全部来自模块7 与模块3。

    @staticmethod
    def _mode_runtime() -> Any:
        from 模块3_控制面闸门 import u7_mode_runtime as runtime
        from 模块7_档位配置器 import u7_mode_configurator as u7

        runtime.register_preset_compiler(
            lambda name: u7.compile_to_u3_strategy(u7.load_preset(name))
        )
        return runtime, u7

    def _handle_apply_mode(self, _params: dict) -> None:
        """POST /api/governance/mode {"mode": "贤者|指挥|疯狂|<契约键>"} -> 应用档位。

        F3-A：UI 拨动是唯一模式调整通道——请求必须携带 `X-Eureka-Mode-Token`。
        缺失/不匹配 → 403（JSON error，不应用档位、不写审计）；正确 → 应用档位
        → 写最简审计 → 返回原响应。段写/持久化/审计写失败 → 回滚档位并返回 500（不放行）。
        kernel 轻 reload 为 best-effort，失败仅告警不回滚（prokaryon 无 /config/reload）。
        """
        provided = self.headers.get("X-Eureka-Mode-Token") if self.headers is not None else None
        if not _mode_control.verify_token(provided):
            self._send_json(
                403,
                {
                    "error": {
                        "name": "ModeControlForbidden",
                        "message": "缺少或非法 X-Eureka-Mode-Token：档位切换仅允许 UI 通道",
                    }
                },
            )
            return

        body = self._read_json_body()
        raw = body.get("mode")
        if not isinstance(raw, str) or not raw.strip():
            raise ValueError("mode 必须是非空字符串（贤者|指挥|疯狂 或 常规档|指挥档|狂奔档）")
        runtime, u7 = self._mode_runtime()
        key = raw.strip()
        preset = u7.TIER_TO_PRESET.get(key) or u7.DISPLAY_TO_PRESET.get(key) or key
        previous_view = runtime.get_strategy()
        # 审计 from 一律用真实前档：运行期档位 > 重启持久化档位 > 模块7 默认档。
        previous_mode = (
            runtime.get_mode_name()
            or _mode_control.load_persisted_mode()
            or u7.default_mode_name()
        )
        view = runtime.apply_mode(preset)
        # f26 C9 + F3-A：段写 / 档位持久化 / 审计纳入同一成功事务（原子）。
        # 任一步失败 → 回滚档位与段文件、不写审计、返回失败（UI 可感知），禁止 200+审计。
        # kernel 轻 reload 已移出致命事务（见下 best-effort）：核能力面差异不得回滚已生效档位。
        try:
            # f26 W4-M1b WP7：chat 态纪律段不注入（active 段写空）。
            segment_text = _segment_sink.write_active_segment(
                _cap_gate.segment_mode_for_write(preset, _madoka_gate.is_madoka_enabled())
            )
            _mode_control.persist_mode(preset)
            instance_tag = _resolve_instance_tag()
            _mode_control.append_mode_switch_audit(
                previous_mode,
                preset,
                actor="ui",
                # 最简形状不变：仅在确有实例归属时附加 instance（dev-default 不写）。
                instance=None if instance_tag in ("", "dev-default") else instance_tag,
            )
        except Exception as exc:  # noqa: BLE001 - 任一步失败都不放行
            try:
                if previous_view is not None:
                    runtime.apply_strategy(previous_view, mode_name=previous_mode)
                else:
                    runtime.reset_runtime()
                _segment_sink.write_active_segment(
                    _cap_gate.segment_mode_for_write(
                        previous_mode, _madoka_gate.is_madoka_enabled()
                    )
                )
                _mode_control.persist_mode(previous_mode)
            except Exception as rollback_exc:  # noqa: BLE001 - 回滚尽力而为
                logger.error(
                    "[ERROR] 档位应用失败后的回滚失败: %s: %s",
                    type(rollback_exc).__name__,
                    rollback_exc,
                )
            raise RuntimeError(f"档位应用失败，档位已回滚: {exc}") from exc

        # 轻 reload 让核重读活跃提示段：核能力面差异（如 prokaryon 无 /config/reload）
        # 或核暂时不可达时，不得回滚已生效的档位状态；与 /api/madoka/state 同口径（失败仅告警）。
        try:
            _run_async(_kernel_cfg.reload_config_light())
            prompt_segment_reloaded = True
        except Exception as exc:  # noqa: BLE001 - reload 失败不改档位终态
            prompt_segment_reloaded = False
            logger.warning(
                "[WARN] 档位切换后段 reload 失败（档位已生效）: %s: %s",
                type(exc).__name__,
                exc,
            )

        self._send_success(
            {
                "mode": preset,
                "display": u7.PRESET_TO_DISPLAY.get(preset, preset),
                "default_reply": view.default_reply,
                "ec7_enabled": view.ec7_enabled,
                "auto_continue": view.auto_continue,
                "review_court_active": view.review_court_active,
                "self_compaction_exposed": _madoka_gate.compaction_available(
                    preset, gate=u7.self_compaction_gate
                ),
                "prompt_segment_chars": len(segment_text),
                "prompt_segment_reloaded": prompt_segment_reloaded,
                "madoka_enabled": _madoka_gate.is_madoka_enabled(),
                "decision_source": getattr(view, "decision_source", None),
                "human_approval_required": getattr(
                    view, "human_approval_required", None
                ),
            }
        )

    def _handle_get_mode(self, _params: dict) -> None:
        """GET /api/governance/mode -> 当前档位（未应用 = 模块7 默认档，fail-closed）。"""
        runtime, u7 = self._mode_runtime()
        view = runtime.get_strategy()
        mode = runtime.get_mode_name() or u7.default_mode_name()
        # F3-A：回读同时给出档位 id（sage|command|madness），供渲染层启动同步，
        # 避免渲染层自持「契约键 → 档位 id」映射（映射唯一落点 = 模块7）。
        tier = next(
            (tier_id for tier_id, preset_name in u7.TIER_TO_PRESET.items() if preset_name == mode),
            None,
        )
        exposed = _madoka_gate.compaction_available(
            mode, gate=u7.self_compaction_gate
        )
        self._send_success(
            {
                "mode": mode,
                "tier": tier,
                "active": view is not None,
                "default_reply": None if view is None else view.default_reply,
                "ec7_enabled": None if view is None else view.ec7_enabled,
                "auto_continue": None if view is None else view.auto_continue,
                "review_court_active": None if view is None else view.review_court_active,
                "self_compaction_exposed": exposed,
                # f26 W4-M1：外层启闭状态与档位生效面（chat 态 tier 不生效）。
                "madoka_enabled": _madoka_gate.is_madoka_enabled(),
                "effective_tier": (
                    None if not _madoka_gate.is_madoka_enabled() else tier
                ),
                "decision_source": (
                    None if view is None else getattr(view, "decision_source", None)
                ),
                "human_approval_required": _madoka_gate.human_approval_required(),
            }
        )

    # ---- 2026-12-08：指挥·议会档议会提示词端点 ---------------------------------

    def _handle_get_council_prompt(self, _params: dict) -> None:
        """GET /api/governance/council-prompt -> 议会提示词有效面（公开只读）。

        返回 effective（有效文本）/ default（默认文本）/ override（覆盖原文）/
        is_default（覆盖是否为空）。
        """
        self._send_success(_council_prompt_payload())

    def _handle_put_council_prompt(self, _params: dict) -> None:
        """PUT /api/governance/council-prompt {"text": str} -> 写议会提示词覆盖。

        与档位端点同口径的 ``X-Eureka-Mode-Token`` 机器令牌门：缺失/不匹配 → 403
        （不写、不重写 active 段）。写入后若当前档位为议会档，重写 active 段并
        best-effort reload（失败仅告警，不回滚已写入的覆盖）。
        """
        provided = self.headers.get("X-Eureka-Mode-Token") if self.headers is not None else None
        if not _mode_control.verify_token(provided):
            self._send_json(
                403,
                {
                    "error": {
                        "name": "ModeControlForbidden",
                        "message": "缺少或非法 X-Eureka-Mode-Token：议会提示词写入仅允许 UI 通道",
                    }
                },
            )
            return
        body = self._read_json_body()
        text = body.get("text")
        if not isinstance(text, str):
            raise ValueError("text 必须是字符串")
        _council.write_council_override(text)
        _rewrite_council_active_segment(self._mode_runtime)
        self._send_success(_council_prompt_payload())

    def _handle_reset_council_prompt(self, _params: dict) -> None:
        """POST /api/governance/council-prompt/reset -> 删除覆盖，恢复默认文本。

        同 ``X-Eureka-Mode-Token`` 机器令牌门；删除后若当前档位为议会档，
        重写 active 段并 best-effort reload（失败仅告警）。
        """
        provided = self.headers.get("X-Eureka-Mode-Token") if self.headers is not None else None
        if not _mode_control.verify_token(provided):
            self._send_json(
                403,
                {
                    "error": {
                        "name": "ModeControlForbidden",
                        "message": "缺少或非法 X-Eureka-Mode-Token：议会提示词还原仅允许 UI 通道",
                    }
                },
            )
            return
        _council.reset_council_override()
        _rewrite_council_active_segment(self._mode_runtime)
        self._send_success(_council_prompt_payload())

    # ---- f26 W4-M1 WP1：madoka 抽象层启闭状态端点 -------------------------------

    def _handle_get_madoka_state(self, _params: dict) -> None:
        """GET /api/madoka/state -> madoka 单一状态源快照（含能力逐项布尔）。

        chatbox 态下能力面逐项 False（启闭本体/挂点恒 True），供 WP7 后端面复核。
        """
        self._send_success(_madoka_gate.snapshot())

    def _handle_set_madoka_state(self, _params: dict) -> None:
        """POST /api/madoka/state -> 切换 madoka 层开/关（机器令牌门，幂等）。

        Body: ``{"enabled": bool, "session_id": optional str, "tier": optional str}``。
        与 F3-A 档位端点同一机器令牌（``X-Eureka-Mode-Token``）；缺/错令牌 → 403。
        切换只改 madoka 层生效与否，不清会话（I6 上下文保持）。
        """
        provided = self.headers.get("X-Eureka-Mode-Token") if self.headers is not None else None
        if not _mode_control.verify_token(provided):
            self._send_json(
                403,
                {
                    "error": {
                        "name": "ModeControlForbidden",
                        "message": "缺少或非法 X-Eureka-Mode-Token：madoka 启闭仅允许 UI 通道",
                    }
                },
            )
            return
        body = self._read_json_body()
        enabled = body.get("enabled")
        if not isinstance(enabled, bool):
            raise ValueError("enabled 必须是布尔值")
        raw_session = body.get("session_id")
        session_id = raw_session if isinstance(raw_session, str) and raw_session else None
        _madoka_gate.set_enabled(enabled, actor="ui", session_id=session_id)
        if "tier" in body:
            raw_tier = body.get("tier")
            if raw_tier is not None and (not isinstance(raw_tier, str) or not raw_tier):
                raise ValueError("tier 必须是非空字符串或 null")
            _madoka_gate.set_tier(raw_tier, actor="ui")
        # f26 W4-M1b WP7：启闭切换后同步活跃提示段（chat 写空段 ⇒ 纪律段不注入），
        # 并轻 reload 让核重读配置；失败仅记录、不改启闭终态（切换本身已成功）。
        try:
            runtime, u7 = self._mode_runtime()
            active = (
                runtime.get_mode_name()
                or _mode_control.load_persisted_mode()
                or u7.default_mode_name()
            )
            _segment_sink.write_active_segment(
                _cap_gate.segment_mode_for_write(
                    active, _madoka_gate.is_madoka_enabled()
                )
            )
            _run_async(_kernel_cfg.reload_config_light())
        except Exception as exc:  # noqa: BLE001 - 段/重载失败不改启闭终态
            logger.warning("[WARN] madoka 切换后段同步/重载失败: %s: %s", type(exc).__name__, exc)
        self._send_success(_madoka_gate.snapshot())

    # ---- f28 WP2：核能力端点（形状直通；幂等由核语义 + 键派生层承载） ------------

    def _forward_kernel(
        self,
        method: str,
        path: str,
        body: Optional[dict],
        *,
        capability: Optional[str] = None,
        canonical_key: Optional[str] = None,
        request_id: Optional[str] = None,
        session_id: Optional[str] = None,
        dedupe: bool = False,
        invalidate_session_id: Optional[str] = None,
        preserve_status: bool = False,
        not_found_ok: bool = False,
        empty_success_payload: Optional[dict] = None,
    ) -> None:
        """转发核请求；``capability`` 非空时经桥层幂等账本收敛。

        ``not_found_ok``：核返回 404 时视为成功（DELETE 终态幂等：会话已不存在即目标达成）。

        ``empty_success_payload``：成功且结果为空（如 ``not_found_ok`` 命中 404）时，
        以该 JSON 作为 200 响应体（会话删除归一为显式 ``{"already_absent": true, ...}``）；
        为 None 时沿用既有「200 空 body」语义。

        ``path`` 由 :func:`_build_capability_request` 从
        ``u0_session_capability_bridge.CAPABILITY_ROUTES`` 构造（生产唯一来源）；
        账本键同样由机制层 ``模块3.capability_keys`` 派生（桥层不拼串）。
        ``dedupe`` 用于可回放能力（fork/branch/compact），命中即回放同一响应；
        会话型资源（fork/branch）回放前校验子会话存活，失效即 tombstone 后重执行。
        ``invalidate_session_id`` 在成功后按被删 session id 失效所有引用行。
        """
        if capability is None:
            async def _run_plain() -> Any:
                return await _kernel_cfg._request_json(method, path, body)

            self._send_success(_run_async(_run_plain()))
            return

        if not canonical_key:
            raise ValueError(f"能力 {capability} 缺少 canonical 幂等键")
        key = canonical_key

        if preserve_status:
            # 2026-12-10（压缩生命周期事务化）：压缩端点（summarize/GET/cancel）语义由
            # 内核 operation 承载——202 inflight / 200 noop / 409 busy 必须**原样透传**，
            # 不得经 `_send_success` 塌成 200 `{"data": ...}`、也不得把 409 映射成 502。
            # 幂等/join/only_summary 由内核 operation 去重（同 op 原样返回），桥不再用
            # 账本回放旧 200（否则会把内核 202 覆盖成过期的 200）。
            async def _run_status() -> Any:
                return await _kernel_cfg._tx_http_json(method, path, json_payload=body)

            status, payload = _run_async(_run_status())
            self._send_kernel_proxy_result(status, payload)
            return

        async def _run() -> Any:
            return await _kernel_cfg._request_json(method, path, body, not_found_ok=not_found_ok)

        def _record(result: Any) -> None:
            try:
                _cap_ledger.record(
                    key,
                    capability,
                    result,
                    request_id=request_id,
                    session_id=session_id,
                )
            except Exception as exc:  # 副作用已发生：账本失败只告警，不反转成功响应
                logger.warning(
                    "[WARN] 桥层幂等账本写入失败 capability=%s key=%s: %s",
                    capability,
                    key,
                    exc,
                )

        def _invalidate_deleted() -> None:
            if not invalidate_session_id:
                return
            try:
                _cap_ledger.invalidate_session(invalidate_session_id)
            except Exception as exc:  # 删除已成功：失效失败只告警
                logger.warning(
                    "[WARN] 账本按删除失效失败 session=%s: %s",
                    invalidate_session_id,
                    exc,
                )

        def _send_result(result: Any) -> None:
            if result is None and empty_success_payload is not None:
                self._send_json(200, dict(empty_success_payload))
                return
            self._send_success(result)

        if dedupe and _cap_ledger.is_replayable(capability):
            # f28 Q6：进程内同 key 互斥 + 跨进程目录锁（多桥/多进程并发同 key 也收敛）。
            with _capability_key_lock(key):
                with _cap_ledger.interprocess_key_lock(key):
                    row = _cap_ledger.lookup(key)
                    if row is not None:
                        if _replay_is_alive(capability, row):
                            _send_result(row.get("response"))
                            return
                        _cap_ledger.invalidate(key, reason="resource_not_alive")
                    result = _run_async(_run())
                    _record(result)
                    _invalidate_deleted()
                    _send_result(result)
            return

        result = _run_async(_run())
        _record(result)
        _invalidate_deleted()
        _send_result(result)

    def _forward_capability(
        self,
        capability: str,
        session_id: str,
        *,
        message_id: Optional[str] = None,
        part_id: Optional[str] = None,
        request_id: Optional[str] = None,
        body: Any = None,
        idempotency_key: Optional[str] = None,
        dedupe: bool = False,
        targets: Optional[Any] = None,
        invalidate_session_id: Optional[str] = None,
        preserve_status: bool = False,
        not_found_ok: bool = False,
        empty_success_payload: Optional[dict] = None,
    ) -> None:
        """f28 C3：先由路由表构造核请求，再转发（生产消费全量能力路由表）。

        f28 W4-M2（2026-11-08）：
        - **madoka 令牌消费**：f28 能力属 eureka 特有面——chat 态一律 503
          ``madoka_inactive``（结构化拒绝，带 capability；不静默、不冒充可用）。
        - **Q3 错误语义化**：转发失败经 ``map_error`` 生成稳定分型载荷（用户可见语义
          文案 + ``internal`` 保留内部错误码），不再直接抛通用 ``{name,message}``。
        """
        # madoka 关闭（chatbox）→ eureka 能力不可达（消费 f26 单一状态源，不复制状态）。
        if not _madoka_gate.is_madoka_enabled():
            self._send_json(
                503,
                {
                    "error": {
                        "code": _cap_gate.MADOKA_INACTIVE_CODE,
                        "capability": capability,
                        "message": (
                            "madoka 未生效（chatbox）：该 eureka 能力不可达；"
                            "请先在 UI 拨到 eureka 再重试"
                        ),
                    }
                },
            )
            return
        try:
            request = _build_capability_request(
                capability,
                session_id,
                message_id=message_id,
                part_id=part_id,
                request_id=request_id,
                body=body,
                idempotency_key=idempotency_key,
                targets=targets,
            )
            self._forward_kernel(
                request["method"],
                request["path"],
                request["body"],
                capability=capability,
                canonical_key=request["idempotency_key"],
                request_id=request_id,
                session_id=session_id,
                dedupe=dedupe,
                invalidate_session_id=invalidate_session_id,
                preserve_status=preserve_status,
                not_found_ok=not_found_ok,
                empty_success_payload=empty_success_payload,
            )
        except (BrokenPipeError, ConnectionResetError):
            raise
        except Exception as exc:  # noqa: BLE001 —— 能力边界：错误语义化（Q3）
            # 2026-12-10：压缩 in-flight 409 不是失败——另一请求正在压缩，以 202 回执
            # 「已在进行中」，避免 GUI 误报「操作失败」（压缩实际会成功）。busy 等其他
            # 409 原因不命中 helper，仍走下方 502 错误语义。
            if capability == "compact" and _is_compaction_inflight_error(exc):
                self._send_json(
                    202,
                    {
                        "ok": True,
                        "inflight": True,
                        "capability": capability,
                        "session_id": session_id,
                    },
                )
                return
            http_status = getattr(exc, "http_status", None)
            if capability == "session.delete" and http_status in (409, 503):
                # 核侧拒绝（busy / 子会话 / terminal_txn in-flight / 能力不可用）原样透传，
                # 供 Cherry 侧判定「阻断且不动本地」；不得塌成 502。
                payload = _capability_error_payload(exc, capability)
                # ND1：透传核拒绝体里的 partial/purged/failed_session_id/removed_events，
                # 塞入 error.details（并顶层 partial，若真值），不得丢弃。
                response_json = getattr(exc, "response_json", None)
                if isinstance(response_json, dict):
                    details = {
                        field: response_json.get(field)
                        for field in ("partial", "purged", "failed_session_id", "removed_events")
                        if field in response_json
                    }
                    if details:
                        error_block = payload.get("error")
                        if isinstance(error_block, dict):
                            error_block["details"] = details
                        else:
                            payload["details"] = details
                    partial = response_json.get("partial")
                    if partial:
                        payload["partial"] = partial
                self._send_json(int(http_status), payload)
                return
            logger.error(
                "[ERROR] 能力转发失败 capability=%s session=%s: %s: %s",
                capability,
                session_id,
                type(exc).__name__,
                exc,
            )
            self._send_json(error_status(exc), _capability_error_payload(exc, capability))

    def _handle_session_revert(self, params: dict) -> None:
        """POST /api/session/:sid/revert -> POST /session/:sid/revert（body 直通）。"""
        body = self._read_json_body() or None
        message_id = None
        if isinstance(body, dict):
            message_id = body.get("messageID") or body.get("messageId")
        self._forward_capability(
            "revert", params["sid"], message_id=message_id, body=body
        )

    def _handle_session_unrevert(self, params: dict) -> None:
        """POST /api/session/:sid/unrevert -> POST /session/:sid/unrevert。"""
        self._forward_capability("unrevert", params["sid"])

    # ---- GB2 Wave3：URSL undo / recovery（渲染层真实调用路径） -------------------

    def _handle_session_undo(self, params: dict) -> None:
        """POST /api/session/:sid/undo -> URSL（模块3 语义 + 模块14 执行）。"""
        self._handle_ursl_action(params, _gb2.URS_UNDO)

    def _handle_session_recovery(self, params: dict) -> None:
        """POST /api/session/:sid/recovery -> URSL（恢复计划，语义/执行 owner 同 undo）。"""
        self._handle_ursl_action(params, _gb2.URS_RECOVERY)

    def _handle_ursl_action(self, params: dict, action: str) -> None:
        """URSL 请求薄封装：madoka 门 -> 组合根 -> **顶层** receipt/blocked 原样返回。

        - 响应**不包 `{"data": ...}`**：渲染层 `extractUrslPayload`
          (useMessageOperations.ts:900-909) 优先读顶层 `v`，顶层是变换最少、最不易漂移的形态。
        - madoka 门直接用 `_madoka_gate.is_madoka_enabled()`：`_reject_if_madoka_off`
          对未知 capability id fail-closed 拒绝，`ursl-undo` / `ursl-recovery` 未登记，
          走它会被误拒。
        - 执行器/视图不可用 -> 503 `ursl_executor_unavailable`（不伪 200、不伪装 blocked）。
        """
        if not _madoka_gate.is_madoka_enabled():
            self._send_json(
                503,
                {
                    "error": {
                        "code": _gb2.CODE_MADOKA_INACTIVE,
                        "capability": f"ursl-{action}",
                        "message": (
                            "madoka 未生效（chatbox）：URSL 撤销/恢复不可达；"
                            "请先在 UI 拨到 eureka 再重试"
                        ),
                    }
                },
            )
            return
        try:
            body = self._read_json_body()
        except ValueError as exc:
            # 与 UrsLBridgeRouter 的 400 形状一致（语义/形状错误 -> {"error": "..."}）。
            self._send_json(400, {"error": str(exc)})
            return
        status, payload = _gb2.handle_ursl(action, params["sid"], body)
        self._send_json(int(status), payload)

    def _handle_session_rewind(self, params: dict) -> None:
        """POST /api/session/:sid/rewind -> 内核受控截断 + 可选 CUI artifact 腿。

        语义（人类 2026-12-09 裁决）：撤回该 user 消息及其后全部。
        - 内核 rewind 为主通道，必须成功；409/404/400 映射为 ``eureka.undo.blocked/1``
          （reason 走既有枚举），网络/旧版端点 -> 503 ``rewind_executor_unavailable``；
        - artifact 腿 best-effort：仅当目标为**该会话最后一条 user 消息**（截断前判定）
          时调用 ``_gb2.handle_ursl("undo", ...)``，否则诚实 ``skipped``；
        - 收据复用 ``eureka.undo.receipt/1``（顶层，不包 data）；artifact skipped/blocked
          时 verdict 不得 ``complete``。
        """
        try:
            body = self._read_json_body()
        except ValueError as exc:
            self._send_json(400, _bp2_error("EUREKA_BAD_REQUEST", str(exc)))
            return
        before_message_id = body.get("before_message_id")
        if not isinstance(before_message_id, str) or not before_message_id.strip():
            self._send_json(
                400,
                _bp2_error("EUREKA_BAD_REQUEST", "before_message_id 必须是非空字符串"),
            )
            return
        before_message_id = before_message_id.strip()
        request_id = body.get("request_id")
        if not isinstance(request_id, str) or not request_id.strip():
            request_id = "rewind-" + uuid.uuid4().hex
        sid = params["sid"]

        # 最后一条 user 消息判定必须在截断前读取（截断后目标消息已不存在）。
        is_last_user = (
            _run_async(_rewind_fetch_last_user_message_id(sid)) == before_message_id
        )

        try:
            result = _run_async(_rewind_call_kernel(sid, before_message_id))
        except (KernelTimeoutError, KernelConnectionError) as exc:
            self._handle_rewind_kernel_error(exc, sid, request_id)
            return

        if not isinstance(result, dict):
            self._send_json(
                500,
                _bp2_error("rewind_failed", "内核 rewind 响应既非 object"),
            )
            return
        before_seq = result.get("before_seq")
        if not isinstance(before_seq, int) or isinstance(before_seq, bool):
            self._send_json(
                500,
                _bp2_error("rewind_failed", "内核 rewind 响应缺 before_seq（形状漂移）"),
            )
            return
        new_head_seq = result.get("new_head_seq")
        if not isinstance(new_head_seq, int) or isinstance(new_head_seq, bool):
            new_head_seq = before_seq - 1
        removed_events = result.get("removed_events")
        applied = [f"rewind:before_seq={before_seq}"]
        if isinstance(removed_events, int) and not isinstance(removed_events, bool):
            applied.append(f"rewind:removed_events={removed_events}")
        applied.append(f"rewind:new_head_seq={new_head_seq}")

        artifact_leg = self._rewind_artifact_leg(sid, request_id, is_last_user)
        artifact_status = str(artifact_leg.get("status") or "")
        verdict = _rewind_verdict(True, artifact_status)

        # D2：artifact skipped/blocked 的诚实原因须能被收据面板看到（顶层 skipped + residuals），
        # 但 verdict 仍为 partial（绝不因可见性假 complete）。
        top_skipped: list = []
        top_residuals: list = []
        if artifact_status in ("skipped", "blocked"):
            artifact_reason = _rewind_artifact_reason(artifact_leg)
            top_skipped.append(
                {"path": "artifact", "reason": artifact_reason, "leg": "artifact"}
            )
            top_residuals.append(
                {
                    "kind": "OBS",
                    "disposition": "IN_SCOPE_UNRESOLVED",
                    "ref": "artifact",
                    "description": f"CUI artifact leg {artifact_status}:{artifact_reason}",
                    "compensable": False,
                    "proposed_compensation": None,
                }
            )

        # D1：target/ref 的 root 必须是渲染层可消费的非空稳定串（空串会被 asString 判 null）。
        target_root = str(sid)
        receipt = {
            "v": "eureka.undo.receipt/1",
            "receipt_id": "rcpt_" + uuid.uuid4().hex,
            "request_id": request_id,
            "request_intent_key": "",
            "undo_key": "",
            "capability_key": None,
            "capability_id": None,
            "session_id": sid,
            "target": {"seq": before_seq, "root": target_root, "coverage": "complete"},
            "coverage": "complete",
            "applied": applied,
            "conflict": [],
            "skipped": top_skipped,
            "residuals": top_residuals,
            "out_of_scope": [],
            "undecidable": [],
            "legs": {
                "session": {
                    "applied": list(applied),
                    "conflict": [],
                    "skipped": [],
                    "status": "ok",
                },
                "artifact": artifact_leg,
            },
            "verdict": verdict,
            "new_ref": {"root": target_root, "seq": new_head_seq},
            "cognitive": {
                "decision_refs": [],
                "anchor_refs": [],
                "contract_refs": [],
                "superseded_decisions": [],
                "confirmation": "not_required",
            },
            "redo_ref": None,
            "status": "applied",
            "confirmation_of": None,
            "original_receipt_id": None,
            "ts": datetime.now(timezone.utc).isoformat(),
        }
        self._send_json(200, receipt)

    @staticmethod
    def _rewind_artifact_leg(sid: str, request_id: str, is_last_user: bool) -> dict:
        """CUI artifact 腿（best-effort）：非最后 user 消息 -> skipped；否则尝试 URSL undo。

        诚实边界：URSL 无安全 checkpoint / 执行器 blocked / 不可用 -> skipped/blocked，
        绝不伪造 ``ok``（spec U5 / G-U5）。
        """
        if not is_last_user:
            return _rewind_artifact_skipped("artifact_leg_unresolved")
        try:
            intent = _build_rewind_undo_intent(sid, request_id)
            art_status, art_payload = _gb2.handle_ursl("undo", sid, intent)
        except Exception:  # noqa: BLE001 —— artifact 腿 best-effort：异常不得反转主通道
            return _rewind_artifact_skipped("artifact_leg_unresolved")
        if art_status == 200 and isinstance(art_payload, dict):
            version = art_payload.get("v")
            if version == "eureka.undo.receipt/1":
                legs = art_payload.get("legs")
                artifact = legs.get("artifact") if isinstance(legs, dict) else None
                if isinstance(artifact, dict):
                    return artifact
                return _rewind_artifact_skipped("artifact_leg_unresolved")
            if version == "eureka.undo.blocked/1":
                reason = art_payload.get("reason")
                reason = reason if isinstance(reason, str) and reason else "no_safe_checkpoint"
                return _rewind_artifact_blocked(reason)
        if art_status == 503:
            return _rewind_artifact_blocked("ursl_executor_unavailable")
        return _rewind_artifact_skipped("artifact_leg_unresolved")

    def _handle_rewind_kernel_error(
        self, exc: BaseException, sid: str, request_id: str
    ) -> None:
        """内核 rewind 失败映射：BUSY/FORBIDDEN/404 -> 200 blocked；400 -> 400；网络/旧版 -> 503；其余 500。"""
        kernel_status = _kernel_status_from_exc(exc)
        text = str(exc)
        if kernel_status == 409 and "EUREKA_REWIND_BUSY" in text:
            self._send_json(
                200,
                _gb2._blocked_payload(
                    "rewind",
                    sid,
                    {"request_id": request_id},
                    "write_locked",
                    {"kernel_status": 409, "code": "EUREKA_REWIND_BUSY"},
                ),
            )
            return
        if kernel_status == 409 and "EUREKA_REWIND_FORBIDDEN_TARGET" in text:
            self._send_json(
                200,
                _gb2._blocked_payload(
                    "rewind",
                    sid,
                    {"request_id": request_id},
                    "no_action_target",
                    {"kernel_status": 409, "code": "EUREKA_REWIND_FORBIDDEN_TARGET"},
                ),
            )
            return
        if kernel_status == 404:
            if "EUREKA_SESSION_NOT_FOUND" in text or "EUREKA_REWIND" in text:
                # 会话 / 目标消息不存在 -> no_previous_turn（无撤回目标）。
                self._send_json(
                    200,
                    _gb2._blocked_payload(
                        "rewind",
                        sid,
                        {"request_id": request_id},
                        "no_previous_turn",
                        {"kernel_status": 404},
                    ),
                )
                return
            # 旧版内核无 rewind 端点（404 无内核 rewind/会话码）-> 执行器不可用。
            self._send_json(
                503,
                _bp2_error(
                    "rewind_executor_unavailable",
                    "内核 rewind 端点不可用（可能是旧版内核）",
                ),
            )
            return
        if kernel_status == 400:
            # 内核 eureka_bad_request（如 before_message_id 形状/越界非法）-> 桥 400，不产 receipt。
            self._send_json(
                400,
                _bp2_error("EUREKA_BAD_REQUEST", _rewind_error_message(text)),
            )
            return
        if kernel_status is None or kernel_status == 503:
            self._send_json(
                503,
                _bp2_error(
                    "rewind_executor_unavailable",
                    f"内核 rewind 不可达: {text[:200]}",
                ),
            )
            return
        self._send_json(
            500,
            _bp2_error(
                "rewind_failed",
                f"内核撤回失败（HTTP {kernel_status}）",
                extra={"internal": {"kernel_status": kernel_status}},
            ),
        )

    def _handle_session_summarize(self, params: dict) -> None:
        """POST /api/session/:sid/summarize -> 核压缩（对外能力 id = compact）。

        人类手动压缩入口（GUI/TUI「压缩对话」）与 agent 自压缩暴露**解耦**：
        本端点**不再受档位门约束**，任意档位都可用；仅保留 madoka（eureka 态）门
        ——chatbox 态不可达。（用户 2026-12-10 语义纠正；agent 自压缩暴露仍按档位，
        见 u0_capability_exposure 的 is_compaction_exposed。）
        """
        if not _madoka_gate.is_madoka_enabled():
            self._send_json(
                503,
                {
                    "error": {
                        "code": _cap_gate.MADOKA_INACTIVE_CODE,
                        "capability": "compact",
                        "message": "madoka 未生效（chatbox 态）；人类压缩入口仅在 eureka 态可用",
                    }
                },
            )
            return
        body = self._read_json_body() or {}
        # 兼容：旧内核通道需要 body 内模型；新异步内核从会话本身取模型。兼容解析
        # 失败**不得阻塞**内核 202（内核侧无可用模型时自会 503 显式失败）。
        if not body.get("providerID") or not body.get("modelID"):
            try:
                resolved = _run_async(resolve_summarize_model(params["sid"]))
            except Exception as exc:  # noqa: BLE001 —— 兼容解析失败不阻塞 202
                logger.warning(
                    "[WARN] compact 兼容模型解析失败（继续转发内核）: %s", exc)
                resolved = None
            if resolved:
                body = {**body, **resolved}
        # f28-C6 / Q6：内容边界键（保留兼容；内核 operation 已承载 join/only_summary，
        # 桥不再据此回放旧 200）。解析失败同样不阻塞 202。
        targets = None
        try:
            targets = _run_async(
                _fetch_compact_boundary_targets(
                    params["sid"],
                    model_ref={
                        "providerID": body.get("providerID"),
                        "modelID": body.get("modelID"),
                    },
                )
            )
        except Exception as exc:  # noqa: BLE001 —— 边界键失败不阻塞 202
            logger.warning(
                "[WARN] compact 内容边界键解析失败（继续转发内核）: %s", exc)
        self._forward_capability(
            "compact", params["sid"], body=body, targets=targets,
            dedupe=True, preserve_status=True,
        )

    def _handle_session_compaction_state(self, params: dict) -> None:
        """GET /api/session/:sid/compaction -> 核 GET /session/:sid/compaction。

        2026-12-10（压缩生命周期）：只读状态面，原样透传
        ``{ok,operation,can_compact,block_reason,has_applied_compaction,has_new_content}``；
        核不可达由 ``_proxy_kernel_json`` 映射 503，不伪造 idle / 空 operation。
        """
        sid = quote(str(params.get("sid") or ""), safe="")
        self._proxy_kernel_json("GET", f"/session/{sid}/compaction")

    def _handle_session_compaction_cancel(self, params: dict) -> None:
        """POST /api/session/:sid/compaction/cancel -> 核 cancel（202/409 原样透传）。

        body ``{operation_id}`` 直通；内核 202 ``state=cancelling`` 与 409
        ``compaction_not_active`` 均原样回传，桥不改写状态码。
        """
        sid = quote(str(params.get("sid") or ""), safe="")
        body = self._read_json_body()
        self._proxy_kernel_json(
            "POST", f"/session/{sid}/compaction/cancel", body=body, has_body=True
        )

    def _handle_session_fork(self, params: dict) -> None:
        """POST /api/session/:sid/fork（创意型：经桥层幂等账本去重）。

        幂等键材料：
        - ``X-Eureka-Idempotency-Key``：渲染层可传 canonical 键（同源校验）；
        - ``X-Eureka-Request-Id``：未传完整键时作为 requestID（缺省 ui-<messageID>）。
        """
        body = self._read_json_body() or None
        message_id = body.get("messageID") if isinstance(body, dict) else None
        request_id = (self.headers.get("X-Eureka-Request-Id") or "").strip() or None
        if not request_id:
            request_id = "ui-" + (str(message_id) if message_id else "session")
        idempotency_key = (self.headers.get("X-Eureka-Idempotency-Key") or "").strip() or None
        self._forward_capability(
            "fork",
            params["sid"],
            message_id=message_id,
            request_id=request_id,
            body=body,
            idempotency_key=idempotency_key,
            dedupe=True,
        )

    def _handle_session_title_update(self, params: dict) -> None:
        """PATCH /api/session/:sid -> PATCH /session/:sid（title 更新）。"""
        body = self._read_json_body()
        if not body:
            raise ValueError("title 更新需要非空 JSON body")
        self._forward_capability("title.update", params["sid"], body=body)

    def _handle_session_delete(self, params: dict) -> None:
        """DELETE /api/session/:sid -> DELETE /session/:sid（成功后账本 tombstone）。

        kernel-first 终态幂等：核返回 404（会话已不存在）视为成功（`not_found_ok`），
        并归一为显式 200 `{"already_absent": true, "attachments": [], "purged": []}`
        （Cherry 只有在 body `already_absent:true` 时才视为 absent）；
        核 409/503（busy / 子会话 / terminal_txn in-flight）原样透传阻断（含 partial 细节）。
        """
        self._forward_capability(
            "session.delete",
            params["sid"],
            invalidate_session_id=params["sid"],
            not_found_ok=True,
            empty_success_payload={"already_absent": True, "attachments": [], "purged": []},
        )

    def _handle_message_delete(self, params: dict) -> None:
        """DELETE /api/session/:sid/message/:mid -> DELETE 核消息（不回滚文件）。"""
        self._forward_capability(
            "message.delete", params["sid"], message_id=params["mid"]
        )

    def _handle_part_delete(self, params: dict) -> None:
        """DELETE .../message/:mid/part/:pid -> DELETE 核消息片段。"""
        self._forward_capability(
            "part.delete",
            params["sid"],
            message_id=params["mid"],
            part_id=params["pid"],
        )

    def _handle_part_update(self, params: dict) -> None:
        """PATCH .../message/:mid/part/:pid -> PATCH 核消息片段（编辑输入/输出）。"""
        body = self._read_json_body()
        if not body:
            raise ValueError("片段更新需要非空 JSON body")
        self._forward_capability(
            "part.update",
            params["sid"],
            message_id=params["mid"],
            part_id=params["pid"],
            body=body,
        )

    def _handle_interrupt_session(self, params: dict) -> None:
        """POST /api/session/:sid/interrupt -> interrupt_session(terminal?)（200 JSON）。

        S3a Task 7：interrupt 入桥接（U0 契约 1.1.0），TS 用户取消路径不再直连核。
        M13 R2-7（2026-10-24，变更档 20261024_模块0_M13终止透传.md）：body 可选
        `{"terminal": {...}}`（`CancelReason.Terminal` 投影）原样透传到核 abort optional body；
        无 body / 空 body / 缺 terminal ⇒ None ⇒ 适配器走 legacy 无 body abort。
        `terminal` 非 JSON 对象 ⇒ 400（fail-fast，不打核）；其余字段（source/owner/...）不透传
        ——核侧由 terminal.actor 推导 source，客户端不得伪造归属。

        f39 W1-B2（V2 核授权）：适配器返回核响应体（含 affectedSessionIds），桥以
        `{"data": ...}` 透传；**不得再返回 200 空 body**（空 body = K_target 传输链断）。
        """
        body = self._read_json_body()
        terminal = body.get("terminal")
        if terminal is not None and not isinstance(terminal, dict):
            raise ValueError("terminal 必须是 JSON 对象")

        async def _run(session_id: str, terminal_body: Optional[dict]) -> Optional[dict]:
            return await interrupt_session(session_id, terminal_body)

        # F702 面-E F2（add-only）：bridge-recv 逐跳观测——recv/forward 的进程内区间时长
        # 与 epoch 戳（同主机 wall clock，供 probe 可选统一时基；不改控制流）。
        _t0 = time.perf_counter()
        _recv_epoch = time.time() * 1000.0
        _fwd = time.perf_counter()
        _fwd_epoch = time.time() * 1000.0
        _result = _run_async(_run(params["sid"], terminal))
        _done = time.perf_counter()
        try:
            logger.info(
                "[eureka-timing] hop=bridge-recv sid=%s recv_epoch_ms=%.3f fwd_epoch_ms=%.3f "
                "own_ms=%.3f total_ms=%.3f",
                params["sid"], _recv_epoch, _fwd_epoch,
                (_fwd - _t0) * 1000.0, (_done - _t0) * 1000.0,
            )
        except Exception:  # noqa: BLE001 —— 观测面异常不影响响应
            pass
        self._send_success(_result)

    def _handle_fetch_session_messages(self, params: dict) -> None:
        """GET /api/session/:sid/message -> fetch_session_messages（历史消息投影列表）。

        S3a Task 7：message 入桥接（U0 契约 1.1.0），响应 {"data": [...]} 与 opencode
        serve 投影端点同构（每条含 id/type/content/time/model 子集）。
        2026-08-25 B 优化：5s TTL 缓存——消除重复点击/轮询的核端重复序列化开销。
        D-T9B-1（2026-09-27）：200-empty 必须经核双源原始确证（禁冒充
        confirmed-empty）；缓存只供/只写非空结果（陈旧空会遮蔽核死亡）。

        BP-2（2026-11-16）：
        - `?after_seq&limit` -> 原生对象 `{session_id,messages,next_cursor}`（严格大于核 seq）；
        - 无参旧数组路径沿用既有语义，另 additive 补 `seq`/`role`（仅新核单页；多页/旧核回落）。
        """
        query = params.get("_query") or {}
        if "after_seq" in query or "limit" in query:
            self._handle_native_session_messages(params)
            return

        async def _run(session_id: str) -> Optional[dict]:
            cached = _bp8_message_cache_get(session_id)
            if cached is not None:
                return cached
            # BP-2：新核单页原生消息可无损补 seq/role；旧核数组/多页 -> None（回落既有路径）。
            try:
                enriched = await _bp2_compat_messages_with_seq(session_id)
            except (KernelTimeoutError, _kernel_cfg.KernelShapeError):
                raise
            except KernelConnectionError:
                enriched = None  # 旧核兼容面：保持既有回退行为
            if enriched is not None:
                if enriched:
                    _bp8_message_cache_put(session_id, enriched)
                    return enriched
                # S1（BP-2 复核）：空结果不得短路 D-T9B-1 确证闸——200-empty 必须经
                # 原始应答双源确证；不可确证 -> KernelHistoryUnverifiableError(502)，
                # 不得把「取不到/形状漂移」冒充 confirmed-empty。
                await _verify_history_confirmed_empty(session_id)
                return enriched
            result = await fetch_session_messages(session_id)
            if not result:
                # D-T9B-1：空结果先确证再返回——非确证空抛错 -> 502/504，
                # cherry 按 fetch-error -> unavailable 分流（本地保留）。
                await _verify_history_confirmed_empty(session_id)
                return result
            _bp8_message_cache_put(session_id, result)
            return result

        try:
            result = _run_messages_with_adopt(params["sid"], _run)
            if result is _MESSAGES_ADOPT_NOT_FOUND:
                # F701-a Fork-C=A：运行态无该会话且账本也无 → 明确 404（不造假空/不 502）。
                self._send_json(404, _bp2_error("EUREKA_SESSION_NOT_FOUND",
                                                f"会话不在核运行态且账本无该会话: {params['sid']}"))
                return
        except _kernel_cfg.KernelShapeError as exc:
            # S1：原生/投影形状漂移 -> 显式 502（不得投影成空/成功）。
            self._send_json(502, _bp2_error("BRIDGE_PROTOCOL_MISMATCH", str(exc)))
            return
        # 2026-12-10（P1 投影鲁棒性地基，add-only）：顶层追加 `projectionSeq`
        # （= max(适用 message.seq)；空历史 → 0）。`data` 数组语义逐字不变，仅增顶层
        # 版本键供渲染侧 INV-2「版本门 + 差集归约」消费（cherry 忽略未知顶层键）。
        if result is None:
            self._send_success(None)
            return
        self._send_json(
            200,
            {"data": result,
             "projectionSeq": _projection_seq_from_messages(result)},
        )

    def _handle_native_session_state(self, params: dict) -> None:
        """GET /api/session/:sid/state -> V2 SessionStateView（TX-3 fetch_session_state 透传）。

        - 五值 + terminal(TerminalView) + terminal_confirmed + source/stale/observed_at；
        - `confirmed` 只由 adapter 从 TX 真值投影，本层只做消费方契约校验，不计算；
        - 404/503/502/504 语义可区分（见 `_bp2_map_upstream_error`）。
        """
        session_id = params.get("sid") or ""

        async def _run() -> Any:
            return await _kernel_cfg.fetch_session_state(session_id)

        try:
            view = _run_async(_run())
        except Exception as exc:  # noqa: BLE001 —— 桥接边界：统一映射 typed 错误
            status_code, payload = _bp2_map_upstream_error(exc)
            self._send_json(status_code, payload)
            return
        problem = _bp2_state_view_problem(view)
        if problem:
            self._send_json(
                502,
                _bp2_error("BRIDGE_PROTOCOL_MISMATCH", f"SessionStateView 契约不成立: {problem}"),
            )
            return
        # BP-3：终止字段逐项一致性（confirmed_at 不得由 accepted_at 顶替）。
        terminal_problem = _bp3_state_terminal_problem(view)
        if terminal_problem:
            self._send_json(
                502,
                _bp2_error(
                    "BRIDGE_PROTOCOL_MISMATCH",
                    f"terminal 投影契约不成立: {terminal_problem}",
                ),
            )
            return
        # BP-4（W17/I-1=1C）+ C3-FIX：核值优先、BP-4 回退、两者皆无 -> null（不得当 0）。
        # 核视图（compat 帧顶层 / native 顶层）携带合法 run_start_seq 时采信并缓存；
        # 缺失/None -> 清空核值缓存，严格回退 BP-4。仅补 `run_start_seq`；不改既有字段、
        # 不重算 confirmed、不预读第二个 `/state`。
        kernel_rss = _bp4_valid_run_start_seq(view.get("run_start_seq"))
        if kernel_rss is None:
            _kernel_run_start_seq_record(session_id, None)
            run_start_seq = _bp4_valid_run_start_seq(_bp4_run_start_seq_get(session_id))
        else:
            _kernel_run_start_seq_record(session_id, kernel_rss)
            run_start_seq = kernel_rss
        view["run_start_seq"] = run_start_seq
        terminal_view = view.get("terminal")
        if isinstance(terminal_view, dict):
            term_rss = _bp4_valid_run_start_seq(terminal_view.get("run_start_seq"))
            terminal_view["run_start_seq"] = (
                term_rss if term_rss is not None else run_start_seq)
        self._send_success(view)

    def _handle_native_active_sessions(self, _params: dict) -> None:
        """GET /api/session/active -> {session_ids, observed_at_ms, source:"kernel", stale}。

        active set = 核 busy 会话 id 集合（`fetch_busy_session_ids`，与旧
        `/api/session/status` 同源同缓存键）；terminal/idle 不在集合内（核 status 表
        `state != busy` -> idle），桥不维护第二集合、不写第二真相。

        B1（2026-12-04）：与 `/api/session/status` 共用专用并发上限 + 有界失败
        （超上限快速 503；超界 504），防慢核时本端点占满全部 worker。
        """

        async def _run() -> Optional[list]:
            return await _await_status_read(
                fetch_busy_session_ids(), float(BRIDGE_SESSION_STATUS_TIMEOUT_S))

        if not self._status_read_acquire():
            self._send_status_overloaded()
            return
        try:
            timeout_s = float(BRIDGE_SESSION_STATUS_TIMEOUT_S)
            session_ids = self._coalesced_read(
                "session-status",
                lambda: _run_async(_run()),
                cacheable=lambda result: isinstance(result, list),
                wait_timeout_s=(timeout_s if timeout_s > 0 else None),
            )
        except Exception as exc:  # noqa: BLE001
            if isinstance(exc, KernelTimeoutError):
                metrics = getattr(self.server, "_metrics", None)
                if metrics is not None:
                    metrics.mark_session_status("timeout")
            status_code, payload = _bp2_map_upstream_error(exc)
            self._send_json(status_code, payload)
            return
        finally:
            self._status_read_release()
        if not isinstance(session_ids, list) or any(
            not (isinstance(sid, str) and sid) for sid in session_ids
        ):
            self._send_json(
                502,
                _bp2_error("BRIDGE_PROTOCOL_MISMATCH", "核 /session/status busy 集合形状非法"),
            )
            return
        self._send_success({
            "session_ids": sorted(session_ids),
            "observed_at_ms": int(time.time() * 1000),
            "source": "kernel",
            "stale": False,
        })

    def _handle_session_list(self, params: dict) -> None:
        """GET /api/session -> 核 GET /session 只读代理（f42 P1，add-only）。

        - 透传 cursor/state；`limit` 缺省 200、上限 1000，有界翻页（每页 ≤200、≤5 页）；
        - 空列表 = 200 + `data.sessions=[]`（核确认空），不伪造 next_cursor；
        - 核不可达 503 / 超时 504 / 形状漂移 502 / 核未实现该路由（404）-> 501；
        - 只读；不新增鉴权面（与既有 GET 读面一致；桥默认绑定 127.0.0.1）；
        - 最小投影：只出 id/session_id/title/parent_id/parentID/created_at/updated_at/
          state/agent，丢弃 metadata 等内部字段，不打印 payload。
        """
        query = params.get("_query") or {}
        try:
            limit = _bp2_int_query(query, "limit", _SESSION_LIST_LIMIT_DEFAULT)
        except ValueError as exc:
            self._send_json(400, _bp2_error("EUREKA_BAD_REQUEST", str(exc)))
            return
        if limit < 1 or limit > _SESSION_LIST_LIMIT_MAX:
            self._send_json(
                400,
                _bp2_error("EUREKA_BAD_REQUEST", f"limit 必须在 1..{_SESSION_LIST_LIMIT_MAX}"),
            )
            return
        cursor = query.get("cursor") or None
        state = query.get("state") or None
        # W6-A（add-only）：可选 repo 过滤；缺省不转发该参数。
        workspace_root = query.get("workspace_root")
        fetch_kwargs: dict = {"limit": limit, "cursor": cursor, "state": state}
        if workspace_root is not None:
            fetch_kwargs["workspace_root"] = workspace_root

        async def _run() -> tuple:
            return await _fetch_session_list(_kernel_cfg, **fetch_kwargs)

        try:
            rows, next_cursor, truncated = _run_async(_run())
        except Exception as exc:  # noqa: BLE001 —— 桥接边界：统一映射 typed 错误
            # 列表端点的 404 只可能是「核未实现该路由」，不是「无会话」（无会话=200 []）。
            if _kernel_status_from_exc(exc) == 404:
                self._send_json(
                    501,
                    _bp2_error(
                        "BRIDGE_UPSTREAM_UNSUPPORTED",
                        "核未实现 GET /session（上游 404）；不以空列表冒充",
                    ),
                )
                return
            status_code, payload = _bp2_map_upstream_error(exc)
            self._send_json(status_code, payload)
            return
        self._send_success({
            "sessions": [_session_list_row(row) for row in rows],
            "next_cursor": next_cursor,
            "truncated": bool(truncated),
            "source": "kernel:/session",
        })

    def _handle_session_catalog(self, params: dict) -> None:
        """GET /api/session/catalog -> 工作区目录只读根会话列表（add-only）。"""
        query = params.get("_query") or {}
        raw_ws = query.get("workspace_root")
        if not isinstance(raw_ws, str) or not raw_ws.strip():
            self._send_json(
                400,
                _bp2_error("EUREKA_BAD_REQUEST", "workspace_root 必填（非空绝对路径）"),
            )
            return
        workspace_root = raw_ws.strip()
        if not os.path.isabs(workspace_root):
            self._send_json(
                400,
                _bp2_error("EUREKA_BAD_REQUEST", "workspace_root 必须是绝对路径"),
            )
            return
        try:
            limit = _bp2_int_query(query, "limit", _SESSION_CATALOG_LIMIT_DEFAULT)
            offset = _bp2_int_query(query, "offset", 0)
        except ValueError as exc:
            self._send_json(400, _bp2_error("EUREKA_BAD_REQUEST", str(exc)))
            return
        if limit < 1 or limit > _SESSION_CATALOG_LIMIT_MAX:
            self._send_json(
                400,
                _bp2_error(
                    "EUREKA_BAD_REQUEST",
                    f"limit 必须在 1..{_SESSION_CATALOG_LIMIT_MAX}",
                ),
            )
            return
        if offset < 0:
            self._send_json(
                400, _bp2_error("EUREKA_BAD_REQUEST", "offset 必须 >= 0")
            )
            return
        try:
            result = _directory_read_sessions(workspace_root, limit, offset)
        except Exception as exc:  # noqa: BLE001 —— 目录不可用 -> typed 503
            self._send_json(
                503,
                _bp2_error(
                    "EUREKA_DIRECTORY_UNAVAILABLE",
                    str(exc),
                    retryable=True,
                ),
            )
            return
        self._send_success({
            "sessions": result["rows"],
            "total": result["total"],
            "offset": offset,
            "limit": limit,
            "truncated": bool(result["truncated"]),
            "source": "workspace-directory",
            "directory_exists": bool(result["exists"]),
        })

    # ---- W2B（2026-11-29）：DeepSeek Files API 桥面透传（add-only） -------------

    def _files_count(self, key: str) -> None:
        """计数（server 无 _metrics 时静默跳过；观测不得改变代理语义）。"""
        metrics = getattr(self.server, "_metrics", None)
        if metrics is not None:
            try:
                metrics.mark_files_event(key)
            except Exception:  # noqa: BLE001 —— 观测面故障不影响透传
                pass

    @staticmethod
    def _files_error(code: str, message: str) -> dict:
        return {"error": {"code": code, "message": message}}

    def _send_files_upstream(self, status: int, payload: bytes, content_type: Optional[str]) -> None:
        """透传上游 status + body；只回 Content-Type（不回传上游其它响应头）。"""
        body = payload if isinstance(payload, (bytes, bytearray)) else b""
        self.send_response(int(status))
        self.send_header("Content-Type", content_type or "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        if body:
            self.wfile.write(bytes(body))

    def _files_provider_guard(self) -> bool:
        """缺 key -> 503 files_provider_unavailable（不得 500、不得静默）。"""
        if _files_api_key():
            return True
        self._send_json(503, self._files_error(
            "files_provider_unavailable",
            "未配置 DeepSeek 文件服务密钥；请在设置页配置 DeepSeek API Key"
            "（或设置 DEEPSEEK_API_KEY），也可改用 read 读取文本",
        ))
        return False

    def _handle_files_upload(self, _params: dict) -> None:
        """POST /api/files -> Files API `POST /files`（multipart 原始 body 直转）。

        大小前置检查：Content-Length 超 100MiB -> 413（**不读 body**、关闭连接）。
        缺/非法 Content-Length -> 411（不阻塞等待不可知长度的 body）。
        通过后用 180s（env 可覆写）超时透传；上游 4xx/5xx 原样回传。
        """
        raw_len = self.headers.get("Content-Length") if self.headers is not None else None
        try:
            length = int(raw_len) if raw_len is not None else -1
        except (TypeError, ValueError):
            length = -1
        if length < 0:
            self.close_connection = True
            self._send_json(411, self._files_error(
                "files_length_required", "POST /api/files 需要合法的 Content-Length（不支持分块上传）"))
            return
        if length > _FILES_UPLOAD_MAX_BYTES:
            # 前置拒绝：绝不把超大 body 读进内存（不读 rfile）。
            self.close_connection = True
            self._files_count("upload_failures")
            self._send_json(413, self._files_error(
                "files_file_too_large", "文件超过 100MiB 上限（上传前拒绝）"))
            return
        if not self._files_provider_guard():
            self._files_count("upload_failures")
            return
        content_type = (self.headers.get("Content-Type") or "") if self.headers is not None else ""
        if not content_type.lower().startswith("multipart/form-data"):
            self.close_connection = True
            self._files_count("upload_failures")
            self._send_json(415, self._files_error(
                "files_multipart_required", "POST /api/files 仅接受 multipart/form-data"))
            return
        body = self.rfile.read(length) if length else b""
        self._body_read_bytes = getattr(self, "_body_read_bytes", 0) + len(body)
        try:
            status, payload, resp_type = _files_upstream_request(
                "POST", "/files", None, body, content_type, _files_upload_timeout_s())
        except _FilesTimeout:
            self._files_count("upload_failures")
            self._files_count("upstream_errors")
            self._send_json(504, self._files_error("files_timeout", "Files API 上传/解析超时"))
            return
        except _FilesUpstreamUnreachable:
            self._files_count("upload_failures")
            self._files_count("upstream_errors")
            self._send_json(502, self._files_error(
                "files_upstream_unreachable", "Files API 不可达"))
            return
        if 200 <= status < 300:
            self._files_count("uploads")
        else:
            self._files_count("upload_failures")
            if status >= 400:
                self._files_count("upstream_errors")
        self._send_files_upstream(status, payload, resp_type)

    def _handle_files_list(self, params: dict) -> None:
        """GET /api/files -> Files API `GET /files`（透传 after/limit/order/purpose）。"""
        if not self._files_provider_guard():
            return
        query = params.get("_query") or {}
        try:
            status, payload, resp_type = _files_upstream_request(
                "GET", "/files", query, None, None, _FILES_OTHER_TIMEOUT_S)
        except _FilesTimeout:
            self._files_count("upstream_errors")
            self._send_json(504, self._files_error("files_timeout", "Files API 查询超时"))
            return
        except _FilesUpstreamUnreachable:
            self._files_count("upstream_errors")
            self._send_json(502, self._files_error(
                "files_upstream_unreachable", "Files API 不可达"))
            return
        self._files_count("lists")
        if status >= 400:
            self._files_count("upstream_errors")
        self._send_files_upstream(status, payload, resp_type)

    def _handle_files_delete(self, params: dict) -> None:
        """DELETE /api/files/:id -> Files API `DELETE /files/:id`（路径段透传）。"""
        if not self._files_provider_guard():
            return
        file_id = quote(str(params.get("fid") or ""), safe="")
        if not file_id:
            self._send_json(400, self._files_error(
                "files_bad_request", "缺少文件 id"))
            return
        try:
            status, payload, resp_type = _files_upstream_request(
                "DELETE", "/files/" + file_id, None, None, None, _FILES_OTHER_TIMEOUT_S)
        except _FilesTimeout:
            self._files_count("upstream_errors")
            self._send_json(504, self._files_error("files_timeout", "Files API 删除超时"))
            return
        except _FilesUpstreamUnreachable:
            self._files_count("upstream_errors")
            self._send_json(502, self._files_error(
                "files_upstream_unreachable", "Files API 不可达"))
            return
        self._files_count("deletes")
        if status >= 400:
            self._files_count("upstream_errors")
        self._send_files_upstream(status, payload, resp_type)

    def _handle_session_children(self, params: dict) -> None:
        """GET /api/session/:sid/children -> 由核 `/session` 的 parentID 派生（桥侧归约）。

        prokaryon 无 `/session/:id/children`（`session/http_api.py` handler 表不含），
        故本桥**不新增内核端点**：逐页拉 `GET /session?limit<=200&cursor=`（prokaryon
        方言 `{"sessions":[...], "next_cursor":...}`），按 `parentID == sid` 归约。

        诚实边界：
        - 每页 ≤200、最多 5 页 / 1000 会话；仍余 cursor -> `truncated=true`，
          此时 `target_found` 只表达**已枚举范围内**是否出现；
        - **404 仅当枚举完整且核列表中确无该 sid**（截断时不得断言不存在）;
        - 形状漂移 -> 502 `BRIDGE_PROTOCOL_MISMATCH`；上游不可达/超时 -> 503/504；
          绝不解析成空数组冒充「确认无」。
        """
        session_id = params.get("sid") or ""

        async def _run() -> dict:
            return await _gb2.fetch_children(_kernel_cfg, session_id)

        try:
            payload = _run_async(_run())
        except Exception as exc:  # noqa: BLE001 —— 桥接边界：统一映射 typed 错误
            status_code, error_payload = _bp2_map_upstream_error(exc)
            self._send_json(status_code, error_payload)
            return
        if not payload.get("target_found") and not payload.get("truncated"):
            self._send_json(
                404,
                _bp2_error(
                    "EUREKA_SESSION_NOT_FOUND",
                    f"核会话列表中不存在 {session_id}（枚举完整）",
                ),
            )
            return
        self._send_success(payload)

    def _handle_native_session_messages(self, params: dict) -> None:
        """GET /api/session/:sid/message?after_seq&limit -> 原生对象（核 seq 严格大于）。

        - 透传核 `/session/{id}/message?after_seq&limit`（`{session_id,messages,next_cursor}`）；
        - `after_seq` 严格大于、升序、无重复（违反 = 协议不匹配 502，不静默修正）；
        - 空 messages = 核确认空（confirmed_empty=true）；超时 = 504（不得空数组冒充）。
        """
        session_id = params.get("sid") or ""
        query = params.get("_query") or {}
        try:
            after_seq = _bp2_int_query(query, "after_seq", -1)
            limit = _bp2_int_query(query, "limit", 50)
        except ValueError as exc:
            self._send_json(400, _bp2_error("EUREKA_BAD_REQUEST", str(exc)))
            return
        if limit < 1 or limit > _BP2_MESSAGE_LIMIT_MAX:
            self._send_json(
                400,
                _bp2_error("EUREKA_BAD_REQUEST", f"limit 必须在 1..{_BP2_MESSAGE_LIMIT_MAX}"),
            )
            return

        async def _run() -> Any:
            return await _kernel_cfg._request_json(
                "GET",
                f"/session/{session_id}/message",
                params={"after_seq": int(after_seq), "limit": int(limit)},
            )

        try:
            body = _run_async(_run())
        except Exception as exc:  # noqa: BLE001
            status_code, payload = _bp2_map_upstream_error(exc)
            self._send_json(status_code, payload)
            return
        problem = _bp2_native_messages_problem(body, session_id, after_seq)
        if problem:
            self._send_json(
                502,
                _bp2_error("BRIDGE_PROTOCOL_MISMATCH", f"原生消息契约不成立: {problem}"),
            )
            return
        messages = body.get("messages") or []
        payload: dict = {
            "session_id": session_id,
            "messages": messages,
            "next_cursor": body.get("next_cursor"),
            # 2026-12-10（P1 投影鲁棒性地基，add-only）：顶层版本键 = max(适用 message.seq)。
            # 核原生条目天然带 seq（readmodel query.py）；空 messages → 0。
            "projectionSeq": _projection_seq_from_messages(messages),
        }
        if not messages:
            payload["confirmed_empty"] = True
        self._send_success(payload)

    def _handle_cross_section(self, _params: dict) -> None:
        """GET /api/governance/cross-section -> 当前状态断面（U2 B1 投影，"做到哪了"）。"""

        async def _run() -> Optional[dict]:
            return governance_cross_section()

        self._send_success(_run_async(_run()))

    def _handle_reconcile(self, _params: dict) -> None:
        """POST /api/governance/reconcile -> B7 锚点对账结果快照。

        f37 W3B-04：ldr（缺省）读 worker 写出的 `result.json`（形状与旧一致：
        `ref` → 五字段 + add-only），响应头 `X-B7-Lag: <status.lagMs>`；快照缺失/
        损坏 → `{"data": {}}` + `X-B7-Lag: 0`（不 5xx、不回放旧值）。
        legacy 保留原桥内 `reconcile_all`（唯一回退口）。
        """
        if b7_engine_mode() != "legacy":
            results, lag_ms = b7_reconcile_snapshot()
            self._send_json(
                200, {"data": results},
                extra_headers={"X-B7-Lag": str(max(0, int(lag_ms)))},
            )
            return

        async def _run() -> Optional[dict]:
            return governance_reconcile()

        self._send_success(_run_async(_run()))

    def _handle_checkpoint(self, _params: dict) -> None:
        """GET /api/governance/checkpoint?ref=S2:步N&process=...&decision=...[&session=<sid>]

        agent 显式上报 checkpoint（2026-08-11：内核无 task 工具的替代机制）——
        引导 agent 每完成一步后用 webfetch 调此端点，桥接拉起 Homura 写锚点，
        实现"agent 显式请求 Homura"的治理可见性。query 参数 UTF-8 解码。
        可选 `session`/`sessionID`/`session_id` 透传会话归属，供锚点目录按
        当前工程仓解析（缺省从 pending 事件复用归属；无归属安全回退）。
        """
        from urllib.parse import parse_qs, unquote

        query = self.path.split("?", 1)[1] if "?" in self.path else ""
        params = {k: (v[0] if v else "") for k, v in parse_qs(query).items()}
        ref = params.get("ref", "")
        process = unquote(params.get("process", ""))
        decision = unquote(params.get("decision", ""))
        session_id = (params.get("session") or params.get("sessionID")
                      or params.get("session_id") or "")

        # f26 W4-M1b WP7：chat 态 checkpoint 上报通道不可达（eureka 特有面）。
        if self._reject_if_madoka_off("bridge-checkpoint-prompt"):
            return

        async def _run() -> Optional[dict]:
            return await governance_request_checkpoint(
                ref, process, decision, session_id=session_id)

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
        泄漏有界线程池槽位；        超时失败关闭 KernelTimeoutError -> 504，事务仍在账本
        可经 /status 续查。语义落在端点层，不依赖发起方式（自定义 tool 或
        bash/webfetch 直调均生效）。
        """
        # f26 W4-M1b WP7：chat 态治理通路不可达（eureka 特有面；consumer 侧另有
        # `rejected=madoka_inactive` 双保险，此处给出可区分的 503 拒绝）。
        if self._reject_if_madoka_off("u0-bridge-spawn"):
            return
        body = self._read_json_body()
        session_id = str(body.pop("session_id", "") or "")
        if not session_id:
            raise ValueError("治理上交缺少发起会话 session_id，拒绝匿名请示投递")

        async def _run() -> Optional[dict]:
            hsg_card = None
            try:
                hsg_card = _hsg_signal.on_governance_submit(dict(body), session_id)
            except Exception as exc:  # noqa: BLE001 —— HSG 观测失败不阻断治理上交
                logger.debug("[DBG] HSG 治理边界跳过: %s: %s", type(exc).__name__, exc)
            result = governance_submit(body, session_id=session_id)
            if hsg_card:
                result = {**result, "hsg_signal": hsg_card}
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
            if hsg_card:
                waited = {**waited, "hsg_signal": hsg_card}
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

        async def _run(session_id: str, terminal: Optional[dict]) -> Optional[dict]:
            affected: list = []
            try:
                abort_result = await interrupt_session(session_id, terminal)
                if isinstance(abort_result, dict):
                    ids = abort_result.get("affectedSessionIds")
                    if isinstance(ids, list):
                        affected = [item for item in ids if isinstance(item, str)]
                for _ in range(10):
                    if not await fetch_session_busy(session_id):
                        settled = settle_submission_human_aborted(session_id)
                        if isinstance(settled, dict):
                            settled["affectedSessionIds"] = affected
                        return settled
                    await asyncio.sleep(0.2)
                return {
                    "ok": False,
                    "status": "stopping",
                    "message": "中断请求已接受，但核端仍在确认停止",
                    "childSessionId": session_id,
                    "affectedSessionIds": affected,
                }
            except Exception as exc:  # noqa: BLE001 —— 无法取得核端确认时保持未闭合
                logger.warning("[WARN] 治理子会话停止确认失败: %s: %s", type(exc).__name__, exc)
                return {
                    "ok": False,
                    "status": "unknown",
                    "message": "无法确认核端已停止：%s" % exc,
                    "childSessionId": session_id,
                    "affectedSessionIds": affected,
                }

        body = self._read_json_body()
        terminal = body.get("terminal")
        if terminal is not None and not isinstance(terminal, dict):
            raise ValueError("terminal 须为对象")
        self._send_success(_run_async(_run(params["sid"], terminal)))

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
        """GET /healthz 外层保险：任何未预期异常降级为恒 200 最小核心载荷（N1 不 5xx）。"""
        t0 = time.perf_counter()
        try:
            _BridgeHandler._handle_healthz_impl(self, _params)
        except Exception as exc:  # noqa: BLE001 —— 绝不把健康端点升级成 5xx
            try:
                now_ms = int(time.time() * 1000)
                channel = dict(getattr(_kernel_cfg, "KERNEL_CHANNEL_STATE", {}) or {})
                try:
                    build = bridge_build_block()
                except Exception:  # noqa: BLE001
                    build = {
                        "started_at_ms": _BRIDGE_STARTED_AT_MS,
                        "loaded_mtime_max_ms": 0,
                        "current_mtime_max_ms": 0,
                        "stale": True,
                        "loaded_fingerprint": "",
                        "contract_version": BRIDGE_CONTRACT_VERSION,
                        "modules": {},
                    }
                self._send_success({
                    "pid": os.getpid(),
                    "uptimeMs": now_ms - _BRIDGE_STARTED_AT_MS,
                    "version": BRIDGE_VERSION,
                    "startedAt": _BRIDGE_STARTED_AT_MS,
                    "kernelChannel": "unknown",
                    "kernelBaseUrl": channel.get("baseUrl") or getattr(_kernel_cfg, "KERNEL_BASE_URL", ""),
                    "kernelCheckedAtMs": 0,
                    "kernelChannelAgeMs": None,
                    "kernelChannelSource": "healthz_fallback",
                    "contract_version": BRIDGE_CONTRACT_VERSION,
                    "contracts": dict(BRIDGE_TERMINAL_CONTRACTS),
                    "build": build,
                    "healthz_error": f"{type(exc).__name__}: {str(exc)[:200]}",
                })
            except Exception:  # noqa: BLE001 —— 兜底路径也失败时静默（连接层已坏）
                pass
        finally:
            elapsed_ms = (time.perf_counter() - t0) * 1000.0
            if elapsed_ms >= 500.0:
                logger.warning("[WARN] /healthz 构建耗时 %.1fms（慢于 500ms 阈值）", elapsed_ms)

    def _handle_healthz_impl(self, _params: dict) -> None:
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
        try:
            kernel_backend = kernel_backend_healthz_block()
        except Exception as exc:  # noqa: BLE001 —— 观测块异常不升级为 5xx
            kernel_backend = {
                "backend": "unknown", "base_url": "", "source": "absent",
                "health": None, "strict": False, "state": "unknown",
                "error": f"{type(exc).__name__}: {str(exc)[:200]}",
            }
        effective = effective_kernel_channel_block(channel, kernel_backend, now_ms)
        payload = {
            "pid": os.getpid(),
            "uptimeMs": now_ms - _BRIDGE_STARTED_AT_MS,
            "version": BRIDGE_VERSION,
            "startedAt": _BRIDGE_STARTED_AT_MS,
            "kernelChannel": effective["status"],
            "kernelBaseUrl": channel.get("baseUrl") or getattr(_kernel_cfg, "KERNEL_BASE_URL", ""),
            "kernelCheckedAtMs": effective["checkedAtMs"],
            # 2026-12-15（add-only）：通道龄期 + 有效状态来源（healthz 读侧护栏可追溯）。
            "kernelChannelAgeMs": effective["ageMs"],
            "kernelChannelSource": effective["source"],
        }
        # R6（wave-3，add-only）：激活 / 版本握手——桥自身契约版本与构建快照，
        # 并透传（纯缓存、绝不联网）核 reported 的握手（若可达）。不改既有字段/语义。
        payload["contract_version"] = BRIDGE_CONTRACT_VERSION
        payload["contracts"] = dict(BRIDGE_TERMINAL_CONTRACTS)
        try:
            payload["build"] = bridge_build_block()
        except Exception as exc:  # noqa: BLE001 —— 观测块异常不升级为 5xx
            payload["build"] = {
                "started_at_ms": _BRIDGE_STARTED_AT_MS,
                "loaded_mtime_max_ms": 0,
                "current_mtime_max_ms": 0,
                "stale": True,
                "loaded_fingerprint": "",
                "contract_version": BRIDGE_CONTRACT_VERSION,
                "modules": {},
                "error": f"{type(exc).__name__}: {str(exc)[:200]}",
            }
        try:
            payload["kernel_handshake"] = _kernel_cfg.kernel_handshake_cached()
        except Exception as exc:  # noqa: BLE001 —— 观测面异常绝不使 healthz 变 5xx
            payload["kernel_handshake"] = {
                "error": f"{type(exc).__name__}: {str(exc)[:200]}",
            }
        # W10-5：桥连接层计数器（增量字段；自定义 server 无 _metrics 时省略本键）。
        metrics = getattr(self.server, "_metrics", None)
        if metrics is not None:
            try:
                payload["bridgeCounters"] = metrics.snapshot()
            except Exception:  # noqa: BLE001 —— 计数快照失败不打断 healthz
                pass
        # f37 W3B-05 / W5-01：B7 观测块（**add-only**；每次请求现读 status.json，
        # 上限 64 KiB；ldr 缺失/损坏/超限/非法 → 固定 failed 块，不回放旧值；
        # legacy 且无 status → 省略 `b7` 键（未启用 ≠ failed，W5 D2）。
        # healthz 恒 200（N1 = 桥自身死活），B7 故障不升级为 5xx。
        try:
            b7_block = _healthz_diag_cached(
                _b7_status_cache_key(),
                b7_healthz_block,
                cacheable=lambda block: (
                    isinstance(block, dict) and block.get("state") != "failed"
                ),
            )
        except Exception:  # noqa: BLE001 —— 观测面异常不得打断 healthz
            b7_block = b7_failed_block()
        if b7_block is not None:
            payload["b7"] = b7_block
        # F701 R13.5 P2（add-only）：显式 kernel backend 读回（backend/base_url/source/
        # health/strict/state）+ A_main_kernel 计时快照（独立于 F34 `A_main`）。
        payload["kernel_backend"] = kernel_backend
        try:
            payload["kernel_timing"] = kernel_timing_healthz_block()
        except Exception as exc:  # noqa: BLE001 —— 观测块异常不升级为 5xx
            payload["kernel_timing"] = {
                "metric": "A_main_kernel", "last": None, "count": 0, "sumMs": 0.0,
                "error": f"{type(exc).__name__}: {str(exc)[:200]}",
            }
        # anya 健康面（add-only）：模块17 provider 装配与公开契约元信息观测块。
        # 观测面异常绝不使 healthz 变 5xx（N1 = 桥自身死活）。
        try:
            payload["anyforger"] = anyforger_provider_status()
        except Exception as exc:  # noqa: BLE001
            payload["anyforger"] = {
                "provider_ready": False,
                "source": "status_failed",
                "import_error": f"{type(exc).__name__}: {str(exc)[:200]}",
                "version": None,
                "threshold_version": None,
                "available": False,
            }
        # 模块17 §八#6（add-only）：comm 通道健康块（每通道旁路信号 + TransportHealth
        # 上游四态）。桥只重连核、不杀核；`kernelChannel` 仍为 up/down/unknown。
        # 观测面异常绝不使 healthz 变 5xx（N1 = 桥自身死活）。
        try:
            # 传入有效通道状态（护栏兜底后），避免 comm.bridge_to_kernel 与顶层 kernelChannel 矛盾。
            payload["comm"] = comm_healthz_block({**channel, "status": effective["status"]})
        except Exception as exc:  # noqa: BLE001
            payload["comm"] = {
                "threshold_version": None,
                "asOfMs": int(time.time() * 1000),
                "channels": {},
                "error": f"{type(exc).__name__}: {str(exc)[:200]}",
            }
        # wave-6（add-only）：f34-E 守卫在岗可见（present/alive/fresh/state）——
        # 守卫静默死亡不再不可见；观测异常绝不使 healthz 变 5xx。
        try:
            payload["f34_guard"] = _healthz_diag_cached(
                _f34_guard_cache_key(),
                f34_guard_healthz_block,
                cacheable=lambda block: (
                    isinstance(block, dict)
                    and block.get("enabled") is True
                    and block.get("state") == "running"
                ),
            )
        except Exception as exc:  # noqa: BLE001
            payload["f34_guard"] = {
                "enabled": False, "observing": False,
                "reason": f"{type(exc).__name__}: {str(exc)[:200]}",
            }
        # f37 WP-04（add-only）：D2 claim 边界接线状态（wired/events_seen/rows/blind…）；
        # 观测异常绝不使 healthz 变 5xx（N1 = 桥自身死活）。
        try:
            d2 = _get_anchor_d2()
            if d2 is not None:
                d2_status = d2.wire_status()
            else:
                d2_status = {
                    "wired": False, "disabled": True, "reason": "import_unavailable",
                }
        except Exception as exc:  # noqa: BLE001 —— 观测面异常不得打断 healthz
            d2_status = {
                "wired": False,
                "disabled": False,
                "reason": f"status_error:{type(exc).__name__}",
                "error": str(exc)[:200],
            }
        # f37 W1-C4（add-only）：持久 index 观测块 `anchorD2.index`
        # {enabled,degraded,last_error}。同一 N1 规则：异常不升级为 5xx。
        try:
            d2_status["index"] = anchor_index_status()
        except Exception as exc:  # noqa: BLE001
            d2_status["index"] = {
                "enabled": False,
                "degraded": True,
                "last_error": f"{type(exc).__name__}: {str(exc)[:200]}",
            }
        payload["anchorD2"] = d2_status
        # f37 W1-C3（add-only）：HSG leaf provider 装配状态（缺失 → "unavailable"）。
        # 仅在组合根（`run_bridge`）实际执行过装配后出现：裸 `create_bridge_server`
        # （单测直建）保持 `unconfigured`，不新增未登记的顶层字段（add-only 红线）。
        if _HSG_LEAF_PROVIDER_STATUS not in ("", "unconfigured"):
            try:
                payload["hsg"] = {"leaf_provider": _HSG_LEAF_PROVIDER_STATUS}
            except Exception:  # noqa: BLE001
                payload["hsg"] = {"leaf_provider": "unknown"}
        # R-4-b 反转（2026-12-04，人类签收；见 prewarm暖机加速 §6.6）：`/healthz` **不再**
        # 同步等待启动预热完成。原闸门在 warming（或 idle+kicked 微窗口）时
        # `wait_prewarm_ready(min(prewarm_wait_ms, _HEALTHZ_PREWARM_MAX_MS))`，但生产 strict
        # prewarm ≈2250ms > 闸门上限 1800ms ⇒ 每次走满上限、只净增 ≈1.8s 就绪延迟、从未
        # 等到完整预热。现在只即时读回 `prewarm_healthz_block()`（add-only）——`prewarm_incomplete`
        # 仍可观测，消费方可自行读该块判断预热就绪。后台 `_prewarm_shared_client` 线程不变；
        # 健康语义（N1 = 桥自身死活）不变；观测异常绝不使 healthz 变 5xx。
        try:
            payload["prewarm"] = _kernel_cfg.prewarm_healthz_block()
        except Exception as exc:  # noqa: BLE001 —— 观测面异常绝不使 healthz 变 5xx
            payload["prewarm"] = {
                "status": "error",
                "complete": False,
                "incomplete": True,
                "prewarm_incomplete": True,
                "error": f"{type(exc).__name__}: {exc}"[:200],
            }
        # f42 7G-2（2026-11-27，add-only）：治理账本健康态——加载折叠 / 降级可观测。
        # 折叠不静默（repairs/repairKinds），加载失败 degraded=true + reason；
        # 仅当账本初始化已发生（或失败）时出现，未初始化不新增键（add-only 红线）。
        try:
            ledger_health = governance_ledger_health()
            if ledger_health.get("status") != "uninitialized":
                payload["governance"] = ledger_health
        except Exception as exc:  # noqa: BLE001 —— 观测面异常绝不使 healthz 变 5xx
            payload["governance"] = {
                "status": "degraded",
                "degraded": True,
                "reason": f"ledger_health_error:{type(exc).__name__}",
                "error": str(exc)[:200],
            }
        # 2026-12-16 P1（add-only）：readiness 聚合块（纯缓存读，不采样/不探测；
        # 观测面异常降级为 degraded，healthz 仍恒 200）。
        try:
            payload["readiness"] = build_readiness_block(payload, now_ms=now_ms)
        except Exception as exc:  # noqa: BLE001
            payload["readiness"] = {
                "ready": False,
                "state": "degraded",
                "reasons": [f"readiness_error:{type(exc).__name__}"],
                "asOfMs": int(time.time() * 1000),
                "thresholdVersion": READINESS_VERSION,
                "signals": {},
            }
        self._send_success(payload)

    def _handle_blackbox_units(self, _params: dict) -> None:
        """GET /api/blackbox/units -> N2 各 Unit 真实末次活动时间戳（自报制 touch_unit）。"""
        if self._reject_if_madoka_off("blackbox-capability"):
            return
        self._send_success(_blackbox_units_snapshot())

    def _handle_blackbox_ledger_tail(self, params: dict) -> None:
        """GET /api/blackbox/ledger-tail?n=200 -> N3 治理账本尾部 n 条（附 seq 游标）。

        n 缺省 200（probes.registry.json N3 端点冻结值），合法域 1..2000
        （对齐 snapshot.schema.json eventTail maxItems）；越界/非整数 -> 400。
        """
        if self._reject_if_madoka_off("blackbox-capability"):
            return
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
        if self._reject_if_madoka_off("blackbox-capability"):
            return
        self._send_success(_blackbox_pending_submissions())

    def _handle_hsg_signal_latest(self, params: dict) -> None:
        """GET /api/hsg/signal/latest?session_id= -> 最近一张 HSG 边界卡（只读）。"""
        if self._reject_if_madoka_off("u6-signal-gateway"):
            return
        session_id = str((params.get("_query") or {}).get("session_id") or "")
        self._send_success({"session_id": session_id, "card": _hsg_signal.latest(session_id)})

    def _handle_hsg_signal_log(self, params: dict) -> None:
        """GET /api/hsg/signal/log?limit=50 -> 最近 HSG 边界记录（只读，bounded）。"""
        if self._reject_if_madoka_off("u6-signal-gateway"):
            return
        raw_limit = str((params.get("_query") or {}).get("limit") or "50")
        try:
            limit = int(raw_limit)
        except ValueError:
            raise ValueError(f"HSG signal log 的 limit 须为整数: {raw_limit!r}") from None
        self._send_success({"entries": _hsg_signal.log_entries(limit)})

    def _handle_hsg_header_context(self, params: dict) -> None:
        """GET /api/hsg/header/context?session_id=&scope= -> 声明头段拼接快照（只读）。

        f37 WP5：capture -> splice 一侧的观测入口。只读观测（`record=False`）
        不消耗会话去重键集，也不改写任何 prompt；注入仍只发生在
        `prepare_prompt` 一个点（段序 header -> card -> user text）。
        """
        if self._reject_if_madoka_off("u6-signal-gateway"):
            return
        query = params.get("_query") or {}
        session_id = str(query.get("session_id") or "")
        scope = str(query.get("scope") or "").strip() or None
        self._send_success(
            {
                "session_id": session_id,
                "context": _hsg_signal.header_context(session_id, scope=scope, record=False),
            }
        )

    def _handle_hsg_injection_segment(self, params: dict) -> None:
        """GET /api/hsg/injection/segment?session_id=&max_items= -> W1-C4 只读投影。

        数据源 = 持久 `u0_anchor_index` 后端（经 D2 候选行取 anchor_id）+
        `u0_injection_formatter.build_segment`（真实 public schema 校验）。
        index 未启用/打开失败 → 503 显式 `hsg_injection_unavailable`，**不**返回
        空 items 冒充“无锚点”；`max_items` 非法/越界 → ValueError → 400。
        """
        if self._reject_if_madoka_off("u6-signal-gateway"):
            return
        status, payload = hsg_injection_segment_payload(params.get("_query") or {})
        self._send_json(status, payload)

    def _handle_hsg_snapshot(self, params: dict) -> None:
        """GET /api/hsg/snapshot?session_id= -> W1-C11 生产只读快照。

        数据源 = 持久 index → D2 候选行；皆不可用 → 503 `hsg_snapshot_unavailable`；
        零行且 index degraded / blind>0 / 无法确认空 → 503 `hsg_snapshot_degraded`。
        载荷含 anchors / relations / status 计数 / coverage / confirmed_empty。
        """
        if self._reject_if_madoka_off("u6-signal-gateway"):
            return
        status, payload = hsg_snapshot_payload(params.get("_query") or {})
        self._send_json(status, payload)

    def _handle_hsg_pending(self, params: dict) -> None:
        """GET /api/hsg/pending -> W1-C11 pending 只读观测面。

        `{data:{status, rows(≤200), disabled, store_dir, available}}`；store 未配置
        → 200 + `available=false`（观测面，不 503）；`pending_status` 缺符号 →
        200 + `status.state="unavailable"`。
        """
        if self._reject_if_madoka_off("u6-signal-gateway"):
            return
        status, payload = hsg_pending_payload(params.get("_query") or {})
        self._send_json(status, payload)

    def _handle_capability_semantics(self, _params: dict) -> None:
        """GET /api/capability/semantics -> f28 C2 能力语义只读投影（无副作用）。"""
        self._send_success(capability_semantics_projection())

    def _handle_provider_limits(self, _params: dict) -> None:
        """GET /api/providers/limits -> 生效 provider 契约的 `limit.context` 只读投影。

        形状（顶层，不包 data；供 GUI/TUI 统一消费）：
        ``{"models": {"<ref>": {"context": <int>|null}}, "as_of": <int_ms>}``。

        契约不可读/缺失 → ``{"models": {}, "as_of": ...}``（**不 500**，消费侧降级）；
        未知/非法 context → ``null``（不伪造）。只读，不触发任何写。
        """
        try:
            contract = _provider_catalog.load_provider_contract()
        except Exception:  # noqa: BLE001 —— 观测读面：不可读时降级为空表
            contract = None
        self._send_json(200, _provider_limits_projection(contract))

    def _handle_provider_catalog(self, _params: dict) -> None:
        """GET /api/providers/catalog -> 代理核 GET /api/provider/catalog。

        单一方言真源：桥不读契约、不复制 dialect；核不可达/超时由
        ``_proxy_kernel_json`` 映射为 503/504，不伪造空 catalog。
        """
        self._proxy_kernel_json("GET", "/api/provider/catalog")

    # ---- MCP 管理面代理（2026-12-10，add-only）--------------------------------
    def _handle_mcp_snapshot(self, _params: dict) -> None:
        """GET /api/mcp -> 核 GET /api/mcp（hub snapshot）。"""
        self._proxy_kernel_json("GET", "/api/mcp")

    def _handle_mcp_update(self, _params: dict) -> None:
        """PUT /api/mcp -> 核 PUT /api/mcp（整文件替换：校验+原子写+apply）。"""
        self._proxy_kernel_json(
            "PUT", "/api/mcp", body=self._read_json_body(), has_body=True)

    def _handle_mcp_reload(self, _params: dict) -> None:
        """POST /api/mcp/reload -> 核 reload。"""
        self._proxy_kernel_json("POST", "/api/mcp/reload")

    def _handle_mcp_test(self, _params: dict) -> None:
        """POST /api/mcp/test -> 核临时连接测试。"""
        self._proxy_kernel_json(
            "POST", "/api/mcp/test", body=self._read_json_body(), has_body=True)

    def _handle_mcp_diagnostics(self, _params: dict) -> None:
        """GET /api/mcp/diagnostics -> 核 MCP 诊断快照（只读）。"""
        self._proxy_kernel_json("GET", "/api/mcp/diagnostics")

    def _handle_mcp_artifact(self, params: dict) -> None:
        """GET /api/mcp/artifact/<id> -> 核 artifact 二进制（原样透传 content-type）。"""
        artifact_id = quote(str(params.get("aid") or ""), safe="")
        self._proxy_kernel_raw("GET", f"/api/mcp/artifact/{artifact_id}")

    def _handle_mcp_server_resources(self, params: dict) -> None:
        """GET /api/mcp/servers/<id>/resources -> 核同路径（只读）。"""
        server_id = quote(str(params.get("sid") or ""), safe="")
        self._proxy_kernel_json(
            "GET", f"/api/mcp/servers/{server_id}/resources")

    def _handle_mcp_server_resource_read(self, params: dict) -> None:
        """POST /api/mcp/servers/<id>/resources/read -> 核（body 原样）。"""
        server_id = quote(str(params.get("sid") or ""), safe="")
        self._proxy_kernel_json(
            "POST", f"/api/mcp/servers/{server_id}/resources/read",
            body=self._read_json_body(), has_body=True)

    def _handle_mcp_server_prompts(self, params: dict) -> None:
        """GET /api/mcp/servers/<id>/prompts -> 核同路径（只读）。"""
        server_id = quote(str(params.get("sid") or ""), safe="")
        self._proxy_kernel_json(
            "GET", f"/api/mcp/servers/{server_id}/prompts")

    def _handle_mcp_server_prompt_get(self, params: dict) -> None:
        """POST /api/mcp/servers/<id>/prompts/get -> 核（body 原样）。"""
        server_id = quote(str(params.get("sid") or ""), safe="")
        self._proxy_kernel_json(
            "POST", f"/api/mcp/servers/{server_id}/prompts/get",
            body=self._read_json_body(), has_body=True)


    def _handle_idempotency(self, params: dict) -> None:
        """GET /api/idempotency（alias GET /api/capability/ledger）-> 幂等账本只读投影。

        数据源唯一 = `u0_capability_ledger.active_rows()`（append-only JSONL +
        tombstone）；本端点**不新建第二存储、不复制状态**。键派生说明读模块3
        `capability_keys`（机制层唯一派生点）。

        - rows 剔除 `response`（体积 + 隐私）；
        - tombstone 行不在活跃表（`_load()` 已剔除）；
        - 过滤 `?capability=&session_id=&key=`；`limit` 缺省 50、上限 500、非法 -> 400。
        """
        query = params.get("_query") or {}
        try:
            payload = _gb2.idempotency_snapshot(_cap_ledger, query)
        except ValueError as exc:
            self._send_json(400, _bp2_error("EUREKA_BAD_REQUEST", str(exc)))
            return
        self._send_success(payload)

    def _handle_hsg_anchor(self, params: dict) -> None:
        """GET /api/hsg/anchor -> HSG 锚点骨架（**on_hold_hsg**：只探测，不接线数据源）。

        HSG 专项支线在飞：本 handler 只做 `getattr(_hsg_signal, "anchor_snapshot", None)`
        探测——未就绪回结构化 503 `hsg_not_ready`（不伪 200、不返回空对象冒充）；
        就绪后调 `anchor_snapshot(session_id)` 并 200 透传。**不修改 u0_hsg_signal.py**；
        该支线补 `anchor_snapshot(session_id=None)` 即自动点亮。
        """
        if self._reject_if_madoka_off("u6-signal-gateway"):
            return
        session_id = str((params.get("_query") or {}).get("session_id") or "").strip() or None
        try:
            ready, snapshot = _gb2.hsg_anchor_probe(_hsg_signal, session_id)
        except Exception as exc:  # noqa: BLE001 —— 数据源实现失败：结构化失败，不伪 200
            self._send_json(
                503,
                {
                    "error": {
                        "code": _gb2.CODE_HSG_ANCHOR_UNAVAILABLE,
                        "capability": "hsg.anchor",
                        "detail": f"{type(exc).__name__}: {exc}",
                    }
                },
            )
            return
        if not ready:
            self._send_json(
                503,
                {
                    "error": {
                        "code": _gb2.CODE_HSG_NOT_READY,
                        "capability": "hsg.anchor",
                        "status": "on_hold_hsg",
                        "message": (
                            "HSG anchor 数据源未接线（HSG 专项支线补 "
                            "anchor_snapshot(session_id=None) 即自动点亮）"
                        ),
                    }
                },
            )
            return
        # 显式 {"data": ...}（含 data:null）：200 必有可区分载荷，不与「不可用」同形。
        self._send_json(200, {"data": snapshot})

    def _handle_u6_signal(self, _params: dict) -> None:
        """POST /api/u6/signal -> 受限注入一条 U6 signal 到目标会话 SSE。

        f35（2026-11-09）：F34-E root 起搏事件 → 渲染层 `root_pacing` 音的跨支线
        接线。**白名单**：仅接受 ``signal_type=notification`` 且
        ``payload.kind=root_pacing``，防止被当作通用 U6 发布入口滥用。

        鉴权：沿用既有机器令牌惯例 ``X-Eureka-Mode-Token``（与档位 / madoka 端点
        同一 ``_mode_control.verify_token``），不新增全局鉴权语义。

        投递：与 ``_u6_delivery_channel`` 同信封
        （``{type, id=signal_id, data=signal}``），复用 ``_sse_bus_publish_sync``
        的「定向 → 全局回退 → 每会话待投队列」三层保证。既有路由行为不改。
        """
        provided = self.headers.get("X-Eureka-Mode-Token") if self.headers is not None else None
        if not _mode_control.verify_token(provided):
            self._send_json(
                403,
                {
                    "error": {
                        "name": "ModeControlForbidden",
                        "message": "缺少或非法 X-Eureka-Mode-Token：U6 信号注入仅允许内部/UI 通道",
                    }
                },
            )
            return
        body = self._read_json_body()
        signal_id = body.get("signal_id")
        signal_type = body.get("signal_type")
        session_id = body.get("session_id")
        if not isinstance(signal_id, str) or not signal_id:
            raise ValueError("U6 signal 缺少非空 signal_id")
        if not isinstance(signal_type, str) or signal_type not in _U6_SIGNAL_TYPES:
            raise ValueError("U6 signal signal_type 不合法：%r" % (signal_type,))
        if not isinstance(session_id, str) or not session_id:
            raise ValueError("U6 signal 缺少非空 session_id")
        payload = body.get("payload")
        if not isinstance(payload, dict):
            raise ValueError("U6 signal payload 必须是 JSON 对象")
        if signal_type != "notification" or payload.get("kind") != U6_SIGNAL_INJECT_WHITELIST_KIND:
            raise ValueError(
                "U6 signal 注入白名单仅接受 notification(root_pacing)"
            )
        signal = {
            "signal_id": signal_id,
            "signal_type": signal_type,
            "level": body.get("level") or "L2",
            "session_id": session_id,
            "parent_session_id": body.get("parent_session_id"),
            "payload": payload,
            "created_at": body.get("created_at"),
        }
        envelope = {
            "type": "u6_signal.v2.published",
            "id": signal_id,
            "data": signal,
        }
        _sse_bus_publish_sync(session_id, envelope)
        self._send_success(
            {"delivered": True, "signal_id": signal_id, "session_id": session_id}
        )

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
        if self._reject_if_madoka_off("blackbox-capability"):
            return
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

        BP-2（2026-11-16）：带 `after_seq` 或 `Last-Event-ID` 时进入单会话原生重放
        分支（`_handle_native_sse_replay`）；其余（无 replay 游标）保持既有全局实时
        透传语义不变。
        """
        query = params.get("_query") or {}
        # 输入校验前置：tail 非法值 / after_seq 非法值显式 400（不静默吞成 full）。
        if "tail" in query:
            raw_tail = query.get("tail")
            value = raw_tail[0] if isinstance(raw_tail, (list, tuple)) and raw_tail else raw_tail
            text = str(value if value is not None else "").strip().lower()
            if text not in ("1", "true", "yes", "on", "0", "false", "no", "off"):
                self._send_json(
                    400,
                    _bp2_error("EUREKA_BAD_REQUEST",
                               "tail 必须是合法布尔值（1/0/true/false）",
                               extra={"field": "tail"}),
                )
                return
        if "after_seq" in query:
            try:
                after_seq_check = _bp2_int_query(query, "after_seq", -1)
            except ValueError as exc:
                self._send_json(400, _bp2_error("EUREKA_BAD_REQUEST", str(exc)))
                return
            if after_seq_check < -1:
                self._send_json(
                    400,
                    _bp2_error("EUREKA_BAD_REQUEST", "after_seq 必须 >= -1",
                               extra={"field": "after_seq"}),
                )
                return
        session_id = str(query.get("session_id") or "")
        last_event_id = self.headers.get("Last-Event-ID") or ""
        if session_id:
            if "after_seq" in query or last_event_id:
                self._handle_native_sse_replay(params)
                return
            _run_async(self._sse_flow(session_id))
            return
        # 全局下游：Last-Event-ID = 跨会话断窗续接锚点（经内核锚点时刻游标重建，
        # 不丢断窗、不回放历史）；不再返回 501。
        if last_event_id:
            _run_async(self._sse_flow("", last_event_id=last_event_id))
            return
        if "after_seq" in query:
            # 仅全局 after_seq 单整数跨聚合无精确语义：保留显式 unsupported。
            self._handle_native_sse_replay(params)
            return
        _run_async(self._sse_flow(session_id))

    def _handle_native_sse_replay(self, params: dict) -> None:
        """GET /api/event?session_id&after_seq / Last-Event-ID -> 单会话原生 SSE 重放。

        - 帧：`id: <event_id>` / `event: <type>` / `data: <envelope>`；
        - 单会话 backlog 以核 seq 严格大于、无重复/无空洞（`TX_REPLAY_GAP` fail-closed）；
        - 全局流（无 session_id）不支持跨聚合 Last-Event-ID：显式 `global_unsupported`
          （501 `EUREKA_CAPABILITY_MISSING`），不得假装等价。
        """
        query = params.get("_query") or {}
        session_id = str(query.get("session_id") or "")
        last_event_id = self.headers.get("Last-Event-ID") or ""
        if not session_id:
            self._send_json(
                501,
                _bp2_error(
                    "EUREKA_CAPABILITY_MISSING",
                    "全局事件流不支持 Last-Event-ID/after_seq 跨聚合重放（核无跨聚合游标）",
                    extra={"replay_scope": "global_unsupported"},
                ),
            )
            return
        try:
            after_seq = _bp2_int_query(query, "after_seq", -1)
        except ValueError as exc:
            self._send_json(400, _bp2_error("EUREKA_BAD_REQUEST", str(exc)))
            return
        if after_seq < -1:
            self._send_json(400, _bp2_error("EUREKA_BAD_REQUEST", "after_seq 必须 >= -1"))
            return
        _run_async(self._native_sse_session_flow(session_id, after_seq, last_event_id))

    async def _native_sse_session_flow(
        self, session_id: str, after_seq: int, last_event_id: str,
    ) -> None:
        """单 event loop：先建实时订阅（避免重放→实时空窗），再读 backlog 并重放。"""
        handle: Optional[EventStreamHandle] = None
        try:
            try:
                # R2：live 段改原生 durable 单会话 tail（不回放历史；不再打开
                # legacy `/event` compat-full）；backlog 由 _tx_replay_raw_events 有界重放。
                handle = await _kernel_cfg.connect_native_event_stream(
                    session_id=session_id, tail=True)
            except KernelTimeoutError as exc:
                self._send_json(504, _bp2_error("BRIDGE_UPSTREAM_TIMEOUT", str(exc), retryable=True))
                return
            except KernelConnectionError as exc:
                self._send_json(503, _bp2_error("BRIDGE_UPSTREAM_UNAVAILABLE", str(exc), retryable=True))
                return

            baseline = int(after_seq)
            drain_after = -1 if last_event_id else baseline
            try:
                events, drained, truncated = await _kernel_cfg._tx_replay_raw_events(
                    session_id, drain_after)
            except Exception as exc:  # noqa: BLE001 —— 统一 mapped 错误
                status_code, payload = _bp2_map_upstream_error(exc)
                self._send_json(status_code, payload)
                return
            if truncated:
                self._send_json(
                    503,
                    _bp2_error(
                        "TX_UNAVAILABLE",
                        "replay 超过核显式上限（拒绝静默截断）",
                        retryable=True,
                        extra={"replay_scope": "session"},
                    ),
                )
                return
            # H1（BP-2 复核）：drained=False 且无任何帧 = 超时/不可判定。此前丢弃
            # drained 会把该情形 200 空重放，静默丢掉 after_seq 区间；必须显式
            # fail-closed（与 adapter replay_session_events 同口径 TX_UNAVAILABLE）。
            if not events and not drained:
                self._send_json(
                    503,
                    _bp2_error(
                        "EUREKA_NOT_READY",
                        "replay 无任何帧且未确认结束（不可判定；拒绝 200 空重放）",
                        retryable=True,
                        extra={"tx_code": "TX_UNAVAILABLE", "replay_scope": "session"},
                    ),
                )
                return
            if last_event_id:
                resolved: Optional[int] = None
                for raw in events:
                    if _bp2_event_id(raw) == last_event_id:
                        resolved = _bp2_event_seq(raw)
                        break
                if resolved is None:
                    self._send_json(
                        400,
                        _bp2_error(
                            "EUREKA_BAD_REQUEST",
                            "Last-Event-ID 不在可重放窗口内（拒绝从 0 静默重放）",
                            extra={"replay_scope": "session", "last_event_id": last_event_id},
                        ),
                    )
                    return
                baseline = int(resolved)

            session_events = [
                raw for raw in events
                if _bp2_raw_session_id(raw) in ("", session_id)
            ]
            problem = _bp2_replay_cursor_problem(session_events, baseline)
            if problem:
                self._send_json(
                    409,
                    _bp2_error(
                        "TX_REPLAY_GAP", problem,
                        extra={"replay_scope": "session", "after_seq": baseline},
                    ),
                )
                return
            # BP-3：原生 terminal envelope 最小契约（terminal_seq 必须等于 seq）。
            for raw in session_events:
                seq = _bp2_event_seq(raw)
                if seq is None or seq <= baseline:
                    continue
                terminal_problem = _bp3_native_terminal_problem(raw)
                if terminal_problem:
                    self._send_json(
                        502,
                        _bp2_error(
                            "BRIDGE_PROTOCOL_MISMATCH",
                            f"原生 terminal 契约不成立: {terminal_problem}",
                        ),
                    )
                    return

            # 头在重放数据全部校验通过后才写（错误路径不产生 200 假成功）。
            server = getattr(self, "server", None)
            self.send_response(200)
            self.send_header("Content-Type", "text/event-stream; charset=utf-8")
            self.send_header("Cache-Control", "no-cache")
            self.send_header("X-Eureka-Replay-Scope", "session")
            if bool(getattr(server, "_keepalive_enabled", False)):
                self.send_header("Connection", "close")
                self.close_connection = True
            self.end_headers()

            seen_ids = _Bp2BoundedIds()
            bp3_tracker = _Bp3TerminalTracker()
            last_forwarded = ""
            for raw in session_events:
                seq = _bp2_event_seq(raw)
                if seq is None or seq <= baseline:
                    continue
                event_id = _bp2_event_id(raw)
                if event_id and event_id in seen_ids:
                    continue
                if event_id:
                    seen_ids.add(event_id)
                forward, extra_frames = bp3_tracker.observe_native(raw)
                if forward:
                    self.wfile.write(_bp2_sse_frame(event_id, raw.get("type"), raw))
                    if event_id:
                        last_forwarded = event_id
                for extra in extra_frames:
                    if extra:
                        self.wfile.write(_bp2_sse_frame(None, extra.get("type"), extra))
            self.wfile.flush()

            iterator = handle.aiter_raw()
            pending_event: Optional[asyncio.Task] = None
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
                    self.wfile.write(_bp2_sse_frame(
                        None,
                        "bridge.upstream_eof",
                        {
                            "type": "bridge.upstream_eof",
                            "session_id": session_id,
                            "replay_scope": "session",
                            "last_event_id": last_forwarded or None,
                        },
                    ))
                    self.wfile.flush()
                    return
                except asyncio.TimeoutError:
                    if self._client_closed():
                        return
                    if not self._sse_heartbeat():
                        return
                    continue
                if self._client_closed_cached():
                    return
                if _bp2_live_session_id(event) != session_id:
                    continue
                event_id = _bp2_event_id(event)
                if event_id and event_id in seen_ids:
                    continue
                if event_id:
                    seen_ids.add(event_id)
                forward, extra_frames = bp3_tracker.observe_native(event)
                if forward:
                    if event_id:
                        last_forwarded = event_id
                    self.wfile.write(_bp2_sse_frame(event_id, event.get("type"), event))
                for extra in extra_frames:
                    if extra:
                        self.wfile.write(_bp2_sse_frame(None, extra.get("type"), extra))
                self.wfile.flush()
        except (BrokenPipeError, ConnectionResetError, OSError):
            pass  # 客户端断开：正常收尾
        finally:
            if handle is not None:
                try:
                    await handle.aclose()
                except Exception:  # noqa: BLE001 —— 偿还失败仅登记
                    logger.warning("[WARN] BP-2 native SSE 核订阅偿还失败（登记）")

    async def _sse_flow(self, session_id: str,
                        last_event_id: Optional[str] = None) -> None:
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
                # R1：全局下游无 Last-Event-ID 重连（Cherry 现状）时，桥侧在同进程内
                # 记住上次全局流最后送达的 raw event_id 作隐性续接锚点（桥重启即失效，
                # 故仍要求 Cherry 携带 Last-Event-ID 以跨桥重启/多实例可靠）。
                auto_resume_cursors = []
                resume_anchor_meta: Optional[dict] = None
                effective_anchor = last_event_id
                if session_id == "" and server is not None:
                    remembered = getattr(server, "_global_sse_last_event_id", None)
                    allow_resume = (
                        not last_event_id
                        or (isinstance(remembered, str) and remembered
                            and last_event_id == remembered)
                    )
                    if allow_resume:
                        auto_resume_cursors = _snapshot_global_resume_cursors(server)
                        resume_anchor_meta = _snapshot_global_resume_anchor(server)
                    if not effective_anchor and isinstance(remembered, str) and remembered:
                        effective_anchor = remembered
                if effective_anchor:
                    try:
                        handle = await connect_event_stream(last_event_id=effective_anchor)
                    except KernelConnectionError as exc:
                        if "HTTP 400" not in str(exc):
                            raise
                        # 下游/隐性锚点失效：回落 tail（不得从 0 回放历史）。
                        logger.info("[INFO] SSE 下游锚点失效（HTTP 400），回落 tail 建连: %s", exc)
                        effective_anchor = None
                        # 失效锚点的 prelude 补偿一并作废：tail_fresh 句柄不得注入历史缺口帧。
                        auto_resume_cursors = []
                        resume_anchor_meta = None
                        handle = await connect_event_stream()
                else:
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
                    if auto_resume_cursors and isinstance(handle, _NativeMappedEventStream):
                        try:
                            prelude_rows = await _global_resume_prelude(
                                server, anchor_meta=resume_anchor_meta)
                        except Exception:  # noqa: BLE001 —— 补偿失败不阻断 live
                            prelude_rows = []
                        if prelude_rows:
                            handle.prepend_raw(prelude_rows)
                    # R15 W1-E10：原生 terminal canonicalizer 由桥内单例泵持有
                    # （跨重连持久 exactly-once）；本流不再各自建 canonicalizer。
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

    async def _stream_events_with_reconnect(self, handle: EventStreamHandle, session_id: str,
                                            canonicalizer: Any = None) -> None:
        """T-17 修复（2026-08-27 时序故障注入测试族）：核断流后自动指数退避重连。

        此前 _sse_flow 一次性建连，_stream_events 对 EOF 仅 break、对订阅异常仅
        warning 后终止——断流到 Cherry 重连成功窗口内核事件永久丢失（permission
        asked 丢失 → 请示卡不出现 → 核侧悬挂）。本包装复用 subscribe_events 同
        参数同语义（_kernel_cfg.RECONNECT_BASE_DELAY / MAX_RECONNECT_ATTEMPTS，
        有事件流过 = 连接曾健康、重置退避计数；连接超时不重连直接终止）；只有
        确认客户端断开（reason=client）才结束桥接流；重连耗尽记 warning 失败关闭。

        f37 W7 D1（2026-10-29）：`reason="kernel_frame_stall"`（活跃回合上游帧停流
        > `B7_SSE_FRAME_STALL_S`）走**同一有界重连**路径（预算
        `_kernel_cfg.MAX_RECONNECT_ATTEMPTS` 默认 3，指数退避 1/2/4s）；重连后收到
        帧即 `retries=0`。空闲静默不走本路径（无 active 回合时 `_stream_events` 不 break）。
        """
        retries = 0
        anchor = getattr(handle, "last_seen_event_id", None) or None
        while True:
            reason, frames = await self._stream_events(handle, session_id, canonicalizer)
            new_anchor = getattr(handle, "last_seen_event_id", None)
            if isinstance(new_anchor, str) and new_anchor:
                anchor = new_anchor
            # 旧 handle 已在 _stream_events finally 偿还；显式再 aclose 一次（幂等）
            # 并在重连前切断对旧 handle 的任何引用（FAIL-400：不得复用已关闭句柄）。
            old_handle = handle
            try:
                await old_handle.aclose()
            except Exception:  # noqa: BLE001
                pass
            handle = None
            if reason == "client":
                # 续接锚点只由“已确认交付”的帧在 _drain 中提交，此处不得推进。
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
            # 重连（有界）：建连失败直接在本内层循环重试/退避，不再带着旧 handle
            # 回到 _stream_events（旧实现会读已消费响应并重复灌入失效锚点）。
            new_handle: Optional[EventStreamHandle] = None
            while new_handle is None:
                try:
                    if anchor:
                        new_handle = await connect_event_stream(last_event_id=anchor)
                    else:
                        new_handle = await connect_event_stream()
                except KernelTimeoutError as exc:
                    logger.warning("[WARN] SSE 重连超时（不重连，终止流）: %s", exc)
                    return
                except KernelConnectionError as exc:
                    if anchor and "HTTP 400" in str(exc):
                        # 锚点不在核可解析窗口（E9 显式 400）：彻底清掉 stale anchor /
                        # 旧句柄 last_seen_event_id，立刻按无锚 tail 续接（不耗失败预算，
                        # 且只回落一次；后续无锚失败按正常预算计）。
                        logger.info("[INFO] SSE 重连锚点失效（HTTP 400），回落 tail 续接: %s", exc)
                        anchor = None
                        if isinstance(old_handle, _NativeMappedEventStream):
                            old_handle.last_seen_event_id = None
                        continue
                    retries += 1
                    if retries > _kernel_cfg.MAX_RECONNECT_ATTEMPTS:
                        logger.warning("[WARN] SSE 桥接流终止（断流重连 %d 次耗尽）",
                                       _kernel_cfg.MAX_RECONNECT_ATTEMPTS)
                        return
                    retry_delay = _kernel_cfg.RECONNECT_BASE_DELAY * (2 ** (retries - 1))
                    logger.info("[INFO] SSE 重连失败（计入退避重试）: %s", exc)
                    await asyncio.sleep(retry_delay)
                    continue
            handle = new_handle
            # W8 ②（2026-10-08）：重连窗口（睡眠+建连）内客户端可能已断开——
            # 立即偿还新核订阅，不再进入流循环（修复前需等首个事件/15s 周期才发现）。
            if self._client_closed():
                logger.info("[INFO] SSE 客户端已断开，偿还重连后的核订阅（不进入流循环）")
                await handle.aclose()
                return

    async def _stream_events(self, handle: EventStreamHandle, session_id: str,
                             canonicalizer: Any = None) -> tuple:
        """消费核事件流并逐帧写 SSE；客户端断开即停（写异常静默退出）。

        回收策略：桥接单向写 SSE，客户端断开后若无事件可写无法立即感知。
        因此每帧写前及周期唤醒时用 select/MSG_PEEK 探测 TCP EOF；只有确认客户端
        已断开才回收。业务事件静默（包括等待人类）不是终止信号。

        有界 dropping 背压（2026-08-25 方案C 传输层）：读侧与写侧解耦——独立写
        协程从有界 dropping 队列取帧写客户端；delta 逐 token 中间态在队列满时
        丢弃并计数，终态/控制事件直通旁路（突破容量保证顺序，绝不丢弃）。

        Returns:
            (终止原因, 已转发帧数)：reason ∈ {"client", "kernel_eof", "kernel_error",
            "kernel_frame_stall"}，供 _stream_events_with_reconnect 判定是否重连（T-17）。

        f37 W7 D1（2026-10-29，变更档 §2.1）：**帧活性看门**。缺陷（现场 E1/E2）：
        本循环从不检测上游核帧是否停流——`asyncio.wait_for` 超时只写下游 `:hb` 心跳并
        探测客户端断开；核订阅悬挂后桥永久静默，B7 收不到终态，且静默停流不触发重连。
        修法：按会话跟踪活跃回合（`session.status=busy` 进；`session.next.step.ended` /
        `session.status=idle` / assistant `message.updated(time.completed)` 出；任意同会话
        帧刷新 `last_frame`）；检查周期超时时若存在活跃回合且静默 > `B7_SSE_FRAME_STALL_S`
        → 写 `kernel_frame_stall` 结构化日志 + 取消挂起读任务 + 返回
        `kernel_frame_stall`（由重连包装走既有有界重连）。**无 active 回合时行为完全不变**
        （空闲只心跳，不周期重连、不刷日志）。
        """
        reason = "client"
        frame_count = 0
        active_turns: dict = {}
        bp3_tracker = _Bp3TerminalTracker()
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
            # A4（F702 / G16）：丢帧计数可观测——把 delta 丢弃聚合进 healthz
            # `bridgeCounters.sseDeltaDrops`（宿主无 metrics 时退化为无回调）。
            _metrics = getattr(getattr(self, "server", None), "_metrics", None)
            _on_drop = (lambda: _metrics.mark_sse_delta_drop(1)) if (
                _metrics is not None and hasattr(_metrics, "mark_sse_delta_drop")
            ) else None
            queue = _DroppingQueue(EUREKA_SSE_DROP_QUEUE_SIZE, on_drop=_on_drop)
            # A3（F702 / G20）：per-stream durable 文本映射器（幂等集随本连接生命周期有界）。
            text_mapper = _DurableTextMapper()
            # W2-A：per-stream durable 工具映射器（同一 callID 幂等，随本连接有界）。
            tool_mapper = _DurableToolMapper()
            # B1：per-stream durable 思考映射器（同一 (mid,pid) 幂等，随本连接有界）。
            reasoning_mapper = _DurableReasoningMapper()
            wake = asyncio.Event()
            writer_stop = False

            async def _drain() -> None:
                while True:
                    frame = queue.get()
                    _delivered_metas: list = []
                    while frame is not None:
                        self.wfile.write(frame)
                        self.wfile.flush()
                        _st1_trace("out", sid=session_id, n=len(frame))
                        _meta = getattr(frame, "cursor_meta", None)
                        if isinstance(_meta, dict):
                            _delivered_metas.append(_meta)
                        frame = queue.get()
                    # RR2：仅当连接仍活且写泵未失败时才提交“已交付”游标/锚点；
                    # 旧连接客户端已断但读循环尚未感知时，读到/入队事件不得推进
                    # 隐性续接锚点（否则无 header 重连会跳过断窗事件）。
                    if _delivered_metas and session_id == "":
                        _writer_failed = (
                            isinstance(self.wfile, _CoalescingWriter) and self.wfile.failed
                        )
                        _alive = not _writer_failed
                        if _alive:
                            try:
                                _alive = not self._client_closed()
                            except Exception:  # noqa: BLE001
                                _alive = False
                        if _alive:
                            _srv = getattr(self, "server", None)
                            for _m in _delivered_metas:
                                _remember_global_cursor_meta(_srv, _m)
                    if writer_stop:
                        return
                    wake.clear()
                    await wake.wait()

            drain_task = asyncio.create_task(_drain())

            def _enqueue(event: dict) -> None:
                frame = _SseFrame(
                    ("data: " + json.dumps(event, ensure_ascii=False) + "\n\n").encode("utf-8"))
                _meta = getattr(event, "_cursor_meta", None)
                if isinstance(_meta, dict):
                    frame.cursor_meta = _meta
                if _is_delta_event(event):
                    queue.put_delta(frame)
                else:
                    queue.put_terminal(frame)
                wake.set()
                _st1_trace("in", sid=session_id, typ=event.get("type"),
                           dlen=_st1_dlen(event), qlen=len(queue), fn=frame_count)

            # R15 W1-E10：原生 terminal 增量通道改为**桥内单例泵**订阅——
            # 上游 `/api/event` 建连数与订阅者数量解耦（N 订阅者共享 1 条上游）；
            # 泵由桥守护循环独立重连，不随本客户端 SSE 生灭。
            # 宿主未提供泵（裸测试宿主直接绑定 `_stream_events`）时跳过原生通道。
            native_pump = getattr(getattr(self, "server", None), "_native_pump", None)
            native_token: Optional[int] = None
            if native_pump is not None:
                native_token = native_pump.subscribe(_enqueue)

            # L-DLR D-LR-1（2026-12-05）：per-stream 有界暂存——终态 `step.ended`
            # （finish≠tool-calls）暂存，待同会话内容帧先入队后冲刷（顺序修正，不丢帧）。
            held_terminal: dict = {}
            pending_event: Optional[asyncio.Task] = None
            try:
                while True:
                    try:
                        if pending_event is None:
                            pending_event = asyncio.create_task(anext(iterator))
                        # L-DLR D-LR-1：暂存终态等待同回合内容时用短轮询，避免终态为最后
                        # 一帧且上游不关流时被拖到 15s 检查周期（有界 ≤0.4s 冲刷）。
                        _wait_timeout_s = SSE_CLIENT_CHECK_INTERVAL_MS / 1000
                        if held_terminal:
                            _wait_timeout_s = min(_wait_timeout_s, 0.4)
                        event = await asyncio.wait_for(
                            asyncio.shield(pending_event),
                            timeout=_wait_timeout_s,
                        )
                        pending_event = None
                    except StopAsyncIteration:
                        pending_event = None
                        reason = "kernel_eof"
                        break  # 核流正常结束（EOF）= 服务端断开，交由重连包装判定
                    except asyncio.TimeoutError:
                        # L-DLR D-LR-1：暂存终态在短轮询到期仍无同回合内容 → 有界冲刷
                        # （终态必发、不丢帧；有内容时会在下一事件先于终态入队）。
                        if held_terminal:
                            for _held_frames in held_terminal.values():
                                for _f in _held_frames:
                                    _enqueue(_f)
                            held_terminal.clear()
                        if self._client_closed():
                            if pending_event is not None:
                                await _cancel_pending_task(pending_event)
                                pending_event = None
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
                        # f37 W7 D1：帧活性看门——活跃回合静默超 N 判「上游停流」。
                        # 无 active 回合（空闲/等人类）不触发：静默只心跳，行为与修复前一致。
                        stall = _sse_detect_frame_stall(
                            active_turns, time.monotonic(), B7_SSE_FRAME_STALL_S)
                        if stall is not None:
                            nowm = time.monotonic()
                            # F701-a（可观测心跳，不误判断流）：若核 SSE 流本身近期有任意行
                            # （`: hb` 注释 / event / id 行），则流仍活着，只是该回合暂无领域帧
                            # （如长 task/子会话执行）。此时刷新会话活性、不判停流、不重连；
                            # 绝不伪造事件或 terminal。仅当流自身也静默超阈（真死）才重连。
                            if _sse_stream_alive(handle, nowm, B7_SSE_FRAME_STALL_S):
                                entry = active_turns.get(stall[0])
                                if isinstance(entry, dict):
                                    entry["last_frame"] = nowm
                                continue
                            stalled_sid, silent_s = stall
                            logger.warning(
                                "[WARN] kernel_frame_stall %s",
                                json.dumps({
                                    "sessionID": stalled_sid,
                                    "silentS": round(float(silent_s), 3),
                                    "activeTurns": len(active_turns),
                                    "thresholdS": float(B7_SSE_FRAME_STALL_S),
                                }, ensure_ascii=False),
                            )
                            if pending_event is not None:
                                await _cancel_pending_task(pending_event)
                                pending_event = None
                            reason = "kernel_frame_stall"
                            break
                        continue
                    frame_count += 1
                    if self._client_closed_cached():
                        logger.debug("[DBG] _client_closed()=True 触发回收（已转发 %d 帧）", frame_count - 1)
                        break  # 客户端已断开（EOF），回收核订阅
                    # f37 W7 D1：活跃回合跟踪（busy 进 / 仅 idle 终态出 / 同会话帧刷新
                    # last_frame）。B1：message.updated(completed) 是每步完成，不在此终止。
                    _terminal_sid = _sse_track_turn(active_turns, event, time.monotonic())
                    # 治理消费（S2 运行时接入）：B2 检测/锚点写入/落 U1/B7 对账，
                    # 失败不阻断对话（feed_kernel_event 内部已降级）。治理层观测全局事件。
                    # F21 R9-2β F4（2026-10-07）：移出读循环——投有界队列由独立线程消费
                    # （同步落盘不再与 SSE 透传共享饥饿面，R9-2α inv §H3 定谳修复）。
                    _enqueued = _dispatch_governance_event(event)
                    # W2（2026-10-29）：只有终态帧**成功入队**才告知 D2「事件路径已覆盖」；
                    # 队列满时保持未 terminal，交 D2 轮询兜底（否则终态静默丢失）。
                    if _terminal_sid is not None and _enqueued:
                        _b7_mark_prompt_turn_terminal(_terminal_sid)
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
                    # BP-3：terminal -> compat `session.idle` + additive terminal（不压成布尔）；
                    # terminal 之后的核事件不投影（报 bridge.post_terminal_event，exactly-once）。
                    _bp3_forward, _bp3_extras = bp3_tracker.observe(event)
                    if _bp3_forward:
                        # W2-A：durable 工具事件 -> session.next.tool.* 帧。
                        # A3（F702 / G20）：durable 文本事件 -> session.next.text.*
                        # （幂等 + 双形互斥；started/ended 走 put_terminal 永不丢）。
                        # B1：durable 思考事件 -> session.next.reasoning.* 帧。
                        # 任一映射器消费该事件（返回非空帧）即不再原样透传（防双帧）；
                        # 未消费则保持既有透传不变（含已映射 session.next.* 帧）。
                        _tool_frames = tool_mapper.map(event)
                        _text_frames = text_mapper.map(event)
                        _reasoning_frames = reasoning_mapper.map(event)
                        _frames: list = []
                        if not (_tool_frames or _text_frames or _reasoning_frames):
                            _frames.append(event)
                        _frames.extend(_text_frames)
                        _frames.extend(_reasoning_frames)
                        _frames.extend(_tool_frames)
                    else:
                        _frames = []
                    _frames.extend(_x for _x in _bp3_extras if _x)
                    # R1：为源事件派生的所有下游帧补 additive id（= 内核 raw event_id），
                    # 使下游（Cherry）可用最后帧 id 作 Last-Event-ID 做断窗续接。
                    _src_event_id = _bp2_event_id(event)
                    if _src_event_id:
                        _frames = [
                            ({**_f, "id": _src_event_id}
                             if isinstance(_f, dict) and not _bp2_event_id(_f) else _f)
                            for _f in _frames
                        ]
                    # RR1：把源 raw cursor 元数据挂到所有派生帧（供写成功后再提交游标，
                    # 即便 mapped 帧丢顶层 seq 也不滞后）。
                    _cursor_meta = _event_cursor_meta(event)
                    if _cursor_meta and _frames:
                        _frames = [_attach_frame_cursor_meta(_f, _cursor_meta) for _f in _frames]
                    # L-DLR D-LR-1（2026-12-05）：终态不得先于同回合内容。
                    # `message.assistant` -> `session.next.step.ended`（finish≠tool-calls）
                    # 可能先于 durable `part.text(.*)` 到达；若立即投影终态，下游 turn
                    # listener 会 settle 并 `DROPPED(settled)` 后续 text.* ⇒ assistant 直播
                    # 不回显（仅重载回填，D-LR-1）。此处暂存终态帧，待同会话内容帧先入队后
                    # 冲刷；内容缺失时由紧随的非内容事件/流结束冲刷——终态必发，仅调顺序，
                    # 不丢帧、不新增事件、不改 terminal 语义。
                    _etype = event.get("type")
                    _sid = _bp2_live_session_id(event)
                    _is_final_step = (
                        _etype == "session.next.step.ended"
                        and str(event.get("finish") or "") != "tool-calls"
                        and bool(_sid)
                    )
                    _is_content = bool(
                        _text_frames or _reasoning_frames or _tool_frames
                        or _etype in _CONTENT_EVENT_TYPES
                    )
                    if _is_final_step:
                        held_terminal.setdefault(_sid, []).extend(_frames)
                    else:
                        _held = held_terminal.pop(_sid, None) if _sid else None
                        if _held and _is_content:
                            for _f in _frames:
                                _enqueue(_f)
                            for _f in _held:
                                _enqueue(_f)
                        elif _held:
                            for _f in _held:
                                _enqueue(_f)
                            for _f in _frames:
                                _enqueue(_f)
                        else:
                            for _f in _frames:
                                _enqueue(_f)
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
                # R15 W1-E10：只注销本订阅者；泵与上游连接继续存活（服务其余订阅者）。
                if native_pump is not None and native_token is not None:
                    native_pump.unsubscribe(native_token)
                # L-DLR D-LR-1：流结束/重连/客户端断开时冲刷暂存终态（终态必发、不丢帧）。
                for _held_frames in held_terminal.values():
                    for _f in _held_frames:
                        _enqueue(_f)
                held_terminal.clear()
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


def _pctl(values: Any, q: float) -> float:
    """F5：有界样本的最近秩分位（不清空、不改样本；空样本 -> 0.0）。

    最近秩法：排序后取 index=ceil(q*n)-1（夹取 [0, n-1]）。用于 healthz 快照
    的 p50/p95 直方图读数（单锁外对拷贝排序，避免持锁排序）。
    """
    try:
        n = len(values)
    except TypeError:
        return 0.0
    if n <= 0:
        return 0.0
    ordered = sorted(float(x) for x in values)
    import math as _math
    idx = int(_math.ceil(q * n)) - 1
    if idx < 0:
        idx = 0
    elif idx >= n:
        idx = n - 1
    return round(ordered[idx], 3)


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
      R15 W1-E3（add-only）追加 readCoalesceFreshRequests / readCoalesceFreshBypasses——
      显式 fresh 调用数 / 实际跳过有效缓存载荷数（停止确认 bypass 证据）；
    - [γ] connectionsBusy / connectionsCapacity / keepaliveRequests / keepaliveIdleClosed——
      连接准入占用 / 上限 / 复用连接上服务的请求数 / 空闲期关闭（客户端主动或空闲超时）计数。
    """

    def __init__(self, worker_capacity: int, listen_backlog: int,
                 sse_client_capacity: int = 0, connections_capacity: int = 0,
                 read_coalesce_ttl_ms: int = 0, session_status_capacity: int = 0) -> None:
        self._lock = threading.Lock()
        self.worker_capacity = int(worker_capacity)
        self.listen_backlog = int(listen_backlog)
        self.sse_client_capacity = int(sse_client_capacity)
        self.connections_capacity = int(connections_capacity)
        self.read_coalesce_ttl_ms = int(read_coalesce_ttl_ms)
        # B1（2026-12-04，add-only）：status/active 专用并发上限（0 = 未启用）。
        self.session_status_capacity = int(session_status_capacity)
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
        # A4（F702 / G16，add-only）：有界 dropping 背压丢弃的 delta 帧数。
        self._sse_delta_drops = 0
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
        # R15 W1-E3（add-only）：显式 fresh 读取通道计数（停止确认 bypass 证据）。
        self._read_coalesce_fresh_requests = 0
        self._read_coalesce_fresh_bypasses = 0
        self._connections_busy = 0
        self._keepalive_requests = 0
        self._keepalive_idle_closed = 0
        # R15 W1-E6（add-only）：原生 terminal 通道观测（canonical/legacy/diagnostic）。
        self._terminal_native_frames = 0
        self._terminal_canonical_emitted = 0
        self._terminal_legacy_edge_emitted = 0
        self._terminal_projection_unavailable = 0
        self._terminal_duplicate_suppressed = 0
        self._terminal_historical_suppressed = 0
        self._terminal_native_unavailable = 0
        # R15 W1-E10（add-only）：原生 terminal 单例泵 / cursor 过滤。
        self._terminal_pump_connects = 0
        self._terminal_pump_reconnects = 0
        self._terminal_pump_gave_up = 0
        self._terminal_pump_backfills = 0
        self._terminal_cursor_skipped = 0
        self._terminal_pump_subscribers = 0
        self._terminal_pump_cursor_modes: dict = {}
        self._terminal_pump_cursor_fallback = 0
        # F702 面-E F5（add-only）：桥内排队分位观测（loop-lag / executor 取槽等待 /
        # admission 等待有界样本 + dropped）。仅观测，不改准入/调度语义。
        self._loop_lag_samples: deque = deque(maxlen=1024)
        self._executor_wait_samples: deque = deque(maxlen=1024)
        self._admission_wait_samples: deque = deque(maxlen=1024)
        self._loop_lag_count = 0
        self._executor_wait_count = 0
        self._admission_wait_count = 0
        self._dropped = 0
        # W2B（2026-11-29，add-only）：Files API 代理计数（healthz `files` 块）。
        self._files_uploads = 0
        self._files_upload_failures = 0
        self._files_lists = 0
        self._files_deletes = 0
        self._files_upstream_errors = 0
        # B1（2026-12-04，add-only）：status/active 专用并发上限观测。
        self._session_status_busy = 0
        self._session_status_rejected = 0
        self._session_status_timeouts = 0

    def mark_session_status(self, event: str) -> None:
        """B1：status/active 专用并发上限观测（busy_start/busy_end/rejected/timeout）。

        `busy_start`/`busy_end` 在取得/释放 `_status_slot` 时成对计数（仅在启用上限时）；
        `rejected` = 超上限快速 503；`timeout` = 有界失败（504）。未知键忽略。
        """
        with self._lock:
            if event == "busy_start":
                self._session_status_busy += 1
            elif event == "busy_end":
                self._session_status_busy = max(0, self._session_status_busy - 1)
            elif event == "rejected":
                self._session_status_rejected += 1
            elif event == "timeout":
                self._session_status_timeouts += 1

    def mark_files_event(self, key: str) -> None:
        """Files API 代理计数（未知键忽略——观测面不做语义猜测）。"""
        with self._lock:
            if key == "uploads":
                self._files_uploads += 1
            elif key == "upload_failures":
                self._files_upload_failures += 1
            elif key == "lists":
                self._files_lists += 1
            elif key == "deletes":
                self._files_deletes += 1
            elif key == "upstream_errors":
                self._files_upstream_errors += 1

    def record_loop_lag(self, ms: float) -> None:
        """F5：一次 loop-lag 采样（期望定时 vs 实到；ms，>=0）。"""
        with self._lock:
            self._loop_lag_count += 1
            self._loop_lag_samples.append(max(0.0, float(ms)))

    def record_executor_wait(self, ms: float) -> None:
        """F5：executor 取槽等待（worker/conn 并发槽 acquire 阻塞时长，ms）。"""
        with self._lock:
            self._executor_wait_count += 1
            self._executor_wait_samples.append(max(0.0, float(ms)))

    def record_admission_wait(self, ms: float) -> None:
        """F5：admission 等待（accept→取得准入槽窗口，ms）。"""
        with self._lock:
            self._admission_wait_count += 1
            self._admission_wait_samples.append(max(0.0, float(ms)))

    def mark_dropped(self, n: int = 1) -> None:
        """F5：请求被丢弃/拒绝累计（含 accept 失败与 SSE 池满快速拒绝）。"""
        with self._lock:
            self._dropped += int(n)

    def mark_accepted(self) -> None:
        with self._lock:
            self._accepted += 1

    def mark_rejected(self) -> None:
        with self._lock:
            self._rejected += 1
            self._dropped += 1  # F5：被拒/不可服务连接计入 dropped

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

    def mark_sse_delta_drop(self, n: int = 1) -> None:
        """A4（F702 / G16）：有界 dropping 队列丢弃的逐 token delta 帧数（add-only）。"""
        with self._lock:
            self._sse_delta_drops += n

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
            self._dropped += 1  # F5：池满快速拒绝计入 dropped

    def mark_read_coalesce_leader(self) -> None:
        with self._lock:
            self._read_coalesce_leaders += 1

    def mark_read_coalesce_joined(self) -> None:
        with self._lock:
            self._read_coalesce_joined += 1

    def mark_read_coalesce_cache_hit(self) -> None:
        with self._lock:
            self._read_coalesce_cache_hits += 1

    # R15 W1-E3（add-only）：显式 fresh 通道——调用数 / 实际跳过有效缓存载荷数。
    def mark_read_coalesce_fresh_request(self) -> None:
        with self._lock:
            self._read_coalesce_fresh_requests += 1

    def mark_read_coalesce_fresh_bypass(self) -> None:
        with self._lock:
            self._read_coalesce_fresh_bypasses += 1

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

    # ---- R15 W1-E6（add-only）：原生 terminal 通道 -------------------------------

    def mark_terminal_native_frame(self) -> None:
        """原生 `/api/event` 通道观测到一条 terminal-bearing 行。"""
        with self._lock:
            self._terminal_native_frames += 1

    def mark_terminal_canonical_emitted(self) -> None:
        with self._lock:
            self._terminal_canonical_emitted += 1

    def mark_terminal_legacy_edge_emitted(self) -> None:
        with self._lock:
            self._terminal_legacy_edge_emitted += 1

    def mark_terminal_projection_unavailable(self) -> None:
        with self._lock:
            self._terminal_projection_unavailable += 1

    def mark_terminal_duplicate_suppressed(self) -> None:
        with self._lock:
            self._terminal_duplicate_suppressed += 1

    def mark_terminal_historical_suppressed(self) -> None:
        with self._lock:
            self._terminal_historical_suppressed += 1

    def mark_terminal_native_unavailable(self) -> None:
        """原生通道建立失败（核不支持/不可达；compat 流不受影响）。"""
        with self._lock:
            self._terminal_native_unavailable += 1

    # ---- R15 W1-E10（add-only）：单例泵 / 持久 cursor ---------------------------

    def mark_terminal_pump_connect(self) -> None:
        """成功建立上游原生流（首次 + 每次重连）。"""
        with self._lock:
            self._terminal_pump_connects += 1

    def mark_terminal_pump_reconnect(self) -> None:
        """进入一次有界退避重连。"""
        with self._lock:
            self._terminal_pump_reconnects += 1

    def mark_terminal_pump_gave_up(self) -> None:
        """连续重连失败超硬上限，进入冷却。"""
        with self._lock:
            self._terminal_pump_gave_up += 1

    def mark_terminal_pump_backfill(self) -> None:
        """一轮断窗续读（携带真实 `after_seq=<cursor>`）。"""
        with self._lock:
            self._terminal_pump_backfills += 1

    def mark_terminal_cursor_skipped(self) -> None:
        """cursor 过滤跳过的原生行（已处理过的 seq，不再进入 canonicalizer）。"""
        with self._lock:
            self._terminal_cursor_skipped += 1

    def mark_terminal_pump_subscribe(self) -> None:
        with self._lock:
            self._terminal_pump_subscribers += 1

    def mark_terminal_pump_unsubscribe(self) -> None:
        with self._lock:
            if self._terminal_pump_subscribers > 0:
                self._terminal_pump_subscribers -= 1

    def mark_terminal_pump_cursor_mode(self, mode: str) -> None:
        """核 SSE 响应头 `X-Eureka-Sse-Cursor-Mode` 计数（E9：full/tail/after-seq/...）。"""
        key = str(mode or "unknown")
        with self._lock:
            self._terminal_pump_cursor_modes[key] = (
                int(self._terminal_pump_cursor_modes.get(key, 0)) + 1)

    def mark_terminal_pump_cursor_fallback(self) -> None:
        """`Last-Event-ID` 锚点不可解析（400）→ 丢弃锚点并回落 tail 的次数。"""
        with self._lock:
            self._terminal_pump_cursor_fallback += 1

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
                # A4（F702 / G16，add-only）：delta 帧丢弃计数（有界 dropping 背压）。
                "sseDeltaDrops": self._sse_delta_drops,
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
                "readCoalesceFreshRequests": self._read_coalesce_fresh_requests,
                "readCoalesceFreshBypasses": self._read_coalesce_fresh_bypasses,
                "readCoalesceTtlMs": self.read_coalesce_ttl_ms,
                # B1（2026-12-04，add-only）：status/active 专用并发上限观测。
                "sessionStatusCapacity": self.session_status_capacity,
                "sessionStatusBusy": self._session_status_busy,
                "sessionStatusRejected": self._session_status_rejected,
                "sessionStatusTimeouts": self._session_status_timeouts,
                "connectionsBusy": self._connections_busy,
                "connectionsCapacity": self.connections_capacity,
                "keepaliveRequests": self._keepalive_requests,
                "keepaliveIdleClosed": self._keepalive_idle_closed,
                # R15 W1-E6（add-only）：原生 terminal 通道。
                "terminalNativeFrames": self._terminal_native_frames,
                "terminalCanonicalEmitted": self._terminal_canonical_emitted,
                "terminalLegacyEdgeEmitted": self._terminal_legacy_edge_emitted,
                "terminalProjectionUnavailable": self._terminal_projection_unavailable,
                "terminalDuplicateSuppressed": self._terminal_duplicate_suppressed,
                "terminalHistoricalSuppressed": self._terminal_historical_suppressed,
                "terminalNativeUnavailable": self._terminal_native_unavailable,
                # R15 W1-E10（add-only）：单例泵 / 持久 cursor。
                "terminalPumpConnects": self._terminal_pump_connects,
                "terminalPumpReconnects": self._terminal_pump_reconnects,
                "terminalPumpGaveUp": self._terminal_pump_gave_up,
                "terminalPumpBackfills": self._terminal_pump_backfills,
                "terminalCursorSkipped": self._terminal_cursor_skipped,
                "terminalPumpSubscribers": self._terminal_pump_subscribers,
                "terminalPumpCursorModes": dict(self._terminal_pump_cursor_modes),
                "terminalPumpCursorFallback": self._terminal_pump_cursor_fallback,
                # F702 面-E F5（add-only）：桥内排队分位观测块。
                "queueProfile": {
                    "loopLagP50Ms": _pctl(self._loop_lag_samples, 0.50),
                    "loopLagP95Ms": _pctl(self._loop_lag_samples, 0.95),
                    "loopLagCount": self._loop_lag_count,
                    "executorWaitP50Ms": _pctl(self._executor_wait_samples, 0.50),
                    "executorWaitP95Ms": _pctl(self._executor_wait_samples, 0.95),
                    "executorWaitCount": self._executor_wait_count,
                    "admissionWaitP50Ms": _pctl(self._admission_wait_samples, 0.50),
                    "admissionWaitP95Ms": _pctl(self._admission_wait_samples, 0.95),
                    "admissionWaitCount": self._admission_wait_count,
                    "dropped": self._dropped,
                },
                # W2B（2026-11-29，add-only）：Files API 代理计数。
                "files": {
                    "uploads": self._files_uploads,
                    "upload_failures": self._files_upload_failures,
                    "lists": self._files_lists,
                    "deletes": self._files_deletes,
                    "upstream_errors": self._files_upstream_errors,
                },
            }


class _ReadCoalescer:
    """F21 R17-B1 [β]：只读轮询端点微合流（in-flight 共享 + 微 TTL 成功载荷缓存）。

    依据（R15 B1 设计档 §2-β）：三类只读轮询端点占风暴请求量 ~91%；同 key 并发
    请求共享同一在途计算（领导者实算、跟随者等待），TTL 内成功结果直接复用。

    语义纪律（fail-closed 保留）：
    - 仅缓存「可缓存」成功载荷（由各端点 cacheable 判据裁定；错误/unknown 不缓存）；
    - 领导者异常向所有在途跟随者原样上浮（同刻同调用得同错误；下轮请求立即重算）；
    - key 维度 = 路由 + sid（session/status 为全局键）；条目有界（512）防无界增长。

    R15 W1-E3（add-only 语义）：`run(..., fresh=True)` 跳过已完成条目的 TTL 复用
    （停止确认必须新鲜）；同刻在途领导者仍可合流（在途=新数据）。计数
    `readCoalesceFreshRequests` / `readCoalesceFreshBypasses` 经 healthz 暴露。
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

    def run(self, key: str, fn: Any, cacheable: Any = None, fresh: bool = False,
            wait_timeout_s: Optional[float] = None) -> Any:
        """执行（或合流/复用）一次只读计算。fn 的异常原样上浮到本调用线程。

        R15 W1-E3：`fresh=True` = **不复用已完成条目的 TTL 缓存载荷**（停止确认必须取
        新鲜证据）；**允许**加入同刻在途领导者（在途即新数据，非旧缓存）。默认 False =
        逐字节旧行为（TTL 内成功载荷直接复用）。

        B1（2026-12-04）：`wait_timeout_s` = follower 有界等待上限（秒）；`None` = 用
        类缺省 `_WAIT_TIMEOUT_S`（300s，逐字节旧行为）。status/active 传有界值，防核慢
        时 follower 占 worker 300s（桥线程饥饿）。
        """
        with self._lock:
            ent = self._entries.get(key)
            if fresh:
                self._mark("fresh_request")
                if ent is not None and ent["done"]:
                    if ent["error"] is None and (time.monotonic() - ent["ts"]) < self._ttl:
                        self._mark("fresh_bypass")
                    ent = None  # fresh：不得复用已完成条目 ⇒ 本次成为新领导者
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
        wait_s = self._WAIT_TIMEOUT_S if wait_timeout_s is None else float(wait_timeout_s)
        if not ent["event"].wait(wait_s):
            raise KernelTimeoutError(
                f"只读合流等待超时（{wait_s}s，领导者在途未归）: {key}")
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
        elif mode == "fresh_request":
            self._metrics.mark_read_coalesce_fresh_request()
        elif mode == "fresh_bypass":
            self._metrics.mark_read_coalesce_fresh_bypass()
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
            session_status_capacity=max(0, int(BRIDGE_SESSION_STATUS_MAX_CONCURRENCY)),
        )
        # F5（add-only）：把本 server metrics 接入全局 loop-lag 采样器。
        try:
            _register_loop_lag_sink(self._metrics)
        except Exception:  # noqa: BLE001
            pass
        # R15 W1-E10：原生 terminal 单例泵（惰性启动；server_close 停止）。
        # 上游 `/api/event` 一条连接服务全部下游订阅者，独立于客户端 churn 重连。
        self._native_pump = _NativeTerminalPump(self._metrics)
        # F21 R17-B1 [β]：只读微合流器（TTL=0 -> None = 逐字节旧行为）。
        self._read_coalescer = (
            _ReadCoalescer(BRIDGE_READ_COALESCE_TTL_MS / 1000.0, self._metrics)
            if BRIDGE_READ_COALESCE_TTL_MS > 0 else None
        )
        # B1（2026-12-04）：status/active 专用并发上限（None/0 = 关闭 = 旧无界并发）。
        # 防核慢时 /api/session/status|active 占满全部 worker（桥线程饥饿）。
        _status_cap = max(0, int(BRIDGE_SESSION_STATUS_MAX_CONCURRENCY))
        self._status_slot = (
            threading.BoundedSemaphore(_status_cap) if _status_cap > 0 else None
        )

    # ---- F21 R17-B1：槽位账本（worker / conn / SSE token） -------------------------

    def _acquire_worker_slot(self) -> None:
        # F5（add-only）：executor 取槽等待 = worker 并发槽 acquire 阻塞时长。
        _t0 = time.perf_counter()
        self._slot.acquire()
        self._metrics.record_executor_wait((time.perf_counter() - _t0) * 1000.0)
        self._metrics.worker_started()

    def _release_worker_slot(self) -> None:
        self._slot.release()
        self._metrics.worker_finished()

    def _acquire_conn_slot(self) -> None:
        assert self._conn_slot is not None
        # F5（add-only）：连接准入槽 acquire 等待（per-request 模式 admission 等待主成分）。
        _t0 = time.perf_counter()
        self._conn_slot.acquire()
        self._metrics.record_executor_wait((time.perf_counter() - _t0) * 1000.0)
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

    def server_close(self) -> None:
        """R15 W1-E10：关闭前停止原生 terminal 单例泵（释放上游 SSE 连接）。

        泵任务在桥全局 loop；`stop()` 取消任务并触发 `finally` 偿还上游 handle。
        """
        pump = getattr(self, "_native_pump", None)
        if pump is not None:
            try:
                pump.stop()
            except Exception:  # noqa: BLE001 —— 关停 best-effort，不阻断 socket 关闭
                pass
        super().server_close()

    def process_request(self, request: Any, client_address: Any) -> None:
        """覆盖 ThreadingMixIn：准入槽限流 + daemon 线程（原实现无界 spawn）。

        W10-5：登记「已 accept、未取槽」队列深度（应用层排队窗口）。
        F21 R17-B1：准入槽按模式二选一——per-request 模式取连接准入槽（`_conn_slot`，
        空闲 keep-alive 连接占之、worker 槽按请求另计）；旧模式取 worker 槽（一连接
        一请求，逐字节旧行为）。满时本调用阻塞 accept 循环 → 新连接入内核 backlog
        排队（W10-5 背压语义保持，仅阈值按模式取值）。
        """
        metrics = self._metrics
        # F5（add-only）：admission 等待 = accept 后至取得准入槽的窗口时长。
        _adm_t0 = time.perf_counter()
        metrics.enter_queue()
        if self._conn_slot is not None:
            lease = _AdmissionLease(self, _AdmissionLease.CONN)
            self._acquire_conn_slot()
        else:
            lease = _AdmissionLease(self, _AdmissionLease.WORKER)
            self._acquire_worker_slot()
        metrics.leave_queue()
        metrics.record_admission_wait((time.perf_counter() - _adm_t0) * 1000.0)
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


_PREWARM_RETRY_MAX_ATTEMPTS: int = max(
    1, _env_int("EUREKA_BRIDGE_PREWARM_RETRY_ATTEMPTS", 4))
_PREWARM_RETRY_BASE_DELAY_S: float = max(
    0.0, _env_float("EUREKA_BRIDGE_PREWARM_RETRY_BASE_DELAY_S", 1.0))
_PREWARM_RETRY_MAX_DELAY_S: float = max(
    _PREWARM_RETRY_BASE_DELAY_S,
    _env_float("EUREKA_BRIDGE_PREWARM_RETRY_MAX_DELAY_S", 8.0))
_PREWARM_RETRY_MAX_TOTAL_S: float = max(
    0.0, _env_float("EUREKA_BRIDGE_PREWARM_RETRY_MAX_TOTAL_S", 30.0))


def _prewarm_shared_client() -> None:
    """后台预热 U0 共享 client（Windows 下 httpx.AsyncClient 构造约 1.85s）。

    在全局 loop 上触发 prewarm() 构造并缓存，让用户首次请求无冷启动延迟。
    2026-12-16（P1）：`prewarm()` 幂等（`warming/complete` 直接返回，`incomplete`
    才重入）；启动窗口核晚于桥就绪时按有界重试（次数/退避/总时长均封顶）刷新陈旧
    `incomplete/strict_not_ready` 快照，完成后退出；不新建线程、不阻塞 healthz。
    """
    started = time.monotonic()
    max_attempts = max(1, int(_PREWARM_RETRY_MAX_ATTEMPTS))
    delay_s = max(0.0, float(_PREWARM_RETRY_BASE_DELAY_S))
    max_delay_s = max(delay_s, float(_PREWARM_RETRY_MAX_DELAY_S))
    max_total_s = max(0.0, float(_PREWARM_RETRY_MAX_TOTAL_S))
    attempt = 0
    last_exc: Optional[BaseException] = None
    last_status: Any = None
    while True:
        attempt += 1
        try:
            _run_async(prewarm())
            last_exc = None
        except Exception as exc:  # noqa: BLE001 —— 预热失败不影响启动，首次请求再构造
            last_exc = exc
        try:
            st = _kernel_cfg.prewarm_state()
            if not isinstance(st, dict):
                st = {}
        except Exception:  # noqa: BLE001 —— 观测面异常不阻断重试/退出
            st = {}
        last_status = st.get("status")
        if bool(st.get("complete")) or last_status in ("complete", "disabled"):
            if attempt > 1:
                logger.info(
                    "[INFO] 共享 client 预热在重试后完成（attempt=%d；首次请求无冷启动）",
                    attempt,
                )
            else:
                logger.info("[INFO] 共享 client 预热完成（首次请求无冷启动）")
            return
        if attempt >= max_attempts:
            break
        remaining = max_total_s - (time.monotonic() - started)
        if remaining <= 0:
            break
        sleep_s = min(delay_s, max_delay_s, remaining)
        if sleep_s > 0:
            time.sleep(sleep_s)
        delay_s = min(max_delay_s, delay_s * 2.0)
    if last_exc is not None:
        logger.warning(
            "[WARN] client 预热失败（已尝试 %d 次，首次请求自愈）: %s: %s",
            attempt, type(last_exc).__name__, last_exc,
        )
    else:
        logger.warning(
            "[WARN] client 预热未完成（status=%s；已尝试 %d 次，首次请求自愈）",
            last_status, attempt,
        )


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
    # 启动装配：显式构造/注入模块17 provider（失败安全退化，不阻断桥启动）。
    try:
        init_anyforger_provider()
    except Exception as exc:  # noqa: BLE001
        logger.warning("[WARN] 模块17 provider 装配跳过: %s: %s", type(exc).__name__, exc)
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
    log_dir = os.environ.get("EUREKA_BRIDGE_LOG_DIR")
    if not log_dir:
        user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
        log_dir = (os.path.join(os.path.abspath(os.path.expanduser(user_data)), "bridge")
                   if user_data else os.path.join(
                       os.path.dirname(os.path.abspath(__file__)), "data", "logs"))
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
            # D15（f36 W8）：内核锚 = u0_kernel_adapter.KERNEL_BASE_URL（lease → canonical 单源）。
            "kernelBaseUrl": getattr(_kernel_cfg, "KERNEL_BASE_URL",
                                     os.environ.get("EUREKA_KERNEL_BASE_URL", "")),
            "runtimePortsFile": os.environ.get("EUREKA_RUNTIME_PORTS_FILE", ""),
            # F3-A：仅路径，不含令牌明文；主进程据此读取并只驻内存。
            "modeControlTokenPath": _mode_control.resolve_token_path(),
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


def _sidecar_kernel_reconcile_once(bridge_port: int) -> None:
    """F21 Wave3 F1：单次对账 sidecar.kernelBaseUrl 与当前核锚（从周期线程体提取，供复用/测试）。

    窗口标定：60s = 核迁口为罕见事件（单机日级），sidecar.kernelBaseUrl 是
    诊断/消费参考字段（非寻址权威），分钟级一致性足够；对账为一次文件读 +
    条件重写（写仅发生在锚漂移后一次），稳态零写。
    """
    sc = None
    path = resolve_sidecar_path()
    try:
        with open(path, "r", encoding="utf-8") as f:
            sc = json.load(f)
    except (OSError, ValueError):
        return
    if not isinstance(sc, dict) or sc.get("ready") is not True:
        return
    current = getattr(_kernel_cfg, "KERNEL_BASE_URL", None)
    if current and sc.get("kernelBaseUrl") != current:
        write_bridge_instance_sidecar(bridge_port)
        logger.info("[INFO] sidecar 核锚对账刷新：%s -> %s",
                    sc.get("kernelBaseUrl"), current)


# U5p（Wave 5）：子会话周期维护异常计数（有界捕获的观测面；不上抛、不重试）
_SUBAGENT_MAINT_ERR = [0]


def _bridge_subagent_maintenance() -> None:
    """U5p：子会话残留对账 + 终态淘汰（接既有周期看护；异常有界捕获不拖垮桥）。"""
    try:
        _subagent_state.periodic_maintenance()
    except Exception as exc:  # noqa: BLE001 —— 观测面维护绝不上抛/重试
        _SUBAGENT_MAINT_ERR[0] += 1
        logger.warning("[WARN] 子会话周期清理异常（有界捕获，桥周期看护继续）: %s: %s",
                       type(exc).__name__, exc)


def _bridge_periodic_tick(bridge_port: int) -> None:
    """既有周期看护单次 tick：① sidecar 核锚对账 ② U5p 子会话对账/终态淘汰。

    两子步各自独立有界捕获——任一异常都不逸出、不拖垮周期看护线程。
    """
    try:
        _sidecar_kernel_reconcile_once(bridge_port)
    except Exception:  # noqa: BLE001 —— 对账线程永不退出（观测面，不承载正确性）
        pass
    _bridge_subagent_maintenance()


def _sidecar_kernel_reconciler(bridge_port: int, interval_s: float = 60.0) -> None:
    """既有周期看护：每 interval_s 执行一次 tick（sidecar 对账 + 子会话淘汰/对账）。

    复用本线程承载 U5p 周期维护，**不新增任何定时器/线程**。
    """
    while True:
        time.sleep(interval_s)
        _bridge_periodic_tick(bridge_port)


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
    # 启动装配入口：显式 create_provider 构造并注入模块17 provider（安全退化）。
    try:
        init_anyforger_provider()
    except Exception as exc:  # noqa: BLE001
        logger.warning("[WARN] 模块17 provider 启动装配跳过: %s: %s", type(exc).__name__, exc)
    server = create_bridge_server(host, port)
    actual_port = server.server_address[1]
    # F21 R9-3：错口自杀哨（双保险）——严格模式下 实绑口≠期望口 即退出（不冒领口）
    expected_port = int(port) if port is not None else int(
        os.environ.get("EUREKA_BRIDGE_PORT", str(BRIDGE_PORT)))
    enforce_strict_bound_port(expected_port, actual_port)
    # E60（F14d/SB8·L3）：落「桥实例归属」独立运行时件（instanceTag 承载，供无串扰实测）
    # F3-A：先确保令牌落盘，sidecar 只发布路径（主进程启动后即可读取）。
    try:
        _mode_control.ensure_token()
    except OSError as exc:  # noqa: BLE001 - 令牌不可落盘不阻断桥启动（UI 通道将 fail-closed）
        logger.error("[ERROR] mode control token seed failed before sidecar: %s", exc)
    write_bridge_instance_sidecar(actual_port)
    logger.info("[INFO] U0 跨进程桥接已启动: http://%s:%s -> u0_kernel_adapter -> %s",
                server.server_address[0], actual_port, getattr(_kernel_cfg, "KERNEL_BASE_URL",
                                                               os.environ.get("EUREKA_KERNEL_BASE_URL", "")))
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
    # f37 C-HSG-16 S5（2026-11-04）：HSG 四边界观察器——SSE 帧走既有 bus 投递；
    # 开关 EUREKA_HSG_SIGNAL=0 可整体回退（默认开）。
    # f37 W1-C3（2026-11-19，add-only）：同一次 configure 调用装配真实 D2 leaf
    # provider（工厂缺失 → 保持空叶 + 记录 unavailable，不 ImportError 崩桥）。
    try:
        _compose_hsg_signal(
            enabled=str(os.environ.get("EUREKA_HSG_SIGNAL", "1")).strip() not in ("0", "false", "off", ""),
            publisher=_sse_bus_publish_sync,
        )
    except Exception as exc:  # noqa: BLE001 —— HSG 接线失败不阻断桥启动
        logger.warning("[WARN] HSG 信号接线跳过: %s: %s", type(exc).__name__, exc)
    # f37 WP-04（2026-11-16）：D2 claim 边界接入生产桥——治理消费线程逐事件喂入；
    # EUREKA_ANCHOR_D2=0 → disabled（注入侧 fail-closed）。导入失败不阻断桥启动。
    _anchor_d2_mod = None
    try:
        _anchor_d2_mod = _get_anchor_d2()
        if _anchor_d2_mod is not None:
            _anchor_d2_mod.set_wired(True)
    except Exception as exc:  # noqa: BLE001 —— D2 接线失败不阻断桥启动
        logger.warning("[WARN] anchor D2 接线跳过: %s: %s", type(exc).__name__, exc)
    # f37 W1-C2/C4（2026-11-19，add-only）：pending 激活 + 可选持久 index 注入。
    # 全部失败降级（warning），绝不改变桥启动结果；EUREKA_ANCHOR_PENDING=0 /
    # 未设 EUREKA_ANCHOR_INDEX_DIR 时保持旧行为。
    try:
        composed = _compose_anchor_runtime(_anchor_d2_mod)
        logger.info("[INFO] anchor 运行时组合: %s", composed)
    except Exception as exc:  # noqa: BLE001 —— 组合失败不阻断桥启动
        logger.warning("[WARN] anchor 运行时组合跳过: %s: %s", type(exc).__name__, exc)
    # S4.5 T8（2026-09-01，A1/A8 迁移）：consumer 侧 question_card 改道注入——与
    # set_signal_gateway 注入同一 u6 模块对象（鸭子类型 publish；consumer 按任务
    # 纪律不直接 import 模块6，经 configure 注入与 bus_publish_fn 同构）。
    from 模块6_人机信号网关 import u6_human_signal_gateway

    configure_governance(
        stage_id=os.environ.get("EUREKA_BRIDGE_STAGE_ID", "S2"),
        anchors_dir=os.environ.get("EUREKA_BRIDGE_ANCHORS_DIR") or None,
        bus_publish_fn=_sse_bus_publish,
        # F05-D10（2026-11-08）：同步发布回调——E28 归属补发须在 feed_kernel_event 调用栈内
        # 同步写帧，先于后续 settle 事件入流（否则消费侧 DROPPED(settled) 丢登记）。
        bus_publish_sync_fn=_sse_bus_publish_sync,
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
    # f42 7G-2（2026-11-27）：账本加载 / 治理恢复失败 **不得终止 HTTP 服务**——
    # 降级启动（healthz.governance.degraded=true + reason），核心会话/SSE 照常。
    try:
        settled = governance_settle_recovery()
    except Exception as exc:  # noqa: BLE001 —— 治理面故障不放大为全栈不可用
        settled = 0
        logger.error(
            "[ERROR] 治理账本加载/恢复失败，桥降级启动（核心会话/SSE 不受影响；"
            "见 /healthz.governance）: %s: %s",
            type(exc).__name__, exc,
        )
    if settled:
        logger.info("[INFO] P4-2 重启收口：%d 个 recovery_required 事务已按失败关闭结算", settled)
    # 后台预热共享 client（消除首次请求冷启动 1.85s）
    _mark_prewarm_kicked()
    threading.Thread(target=_prewarm_shared_client, daemon=True, name="eureka-bridge-prewarm").start()
    # R15 W1-E10：生产桥启动即拉起原生 terminal 单例泵（不等首个下游客户端）。
    # 核未就绪时泵按有界退避重试；`server_close` 停泵。
    native_pump = getattr(server, "_native_pump", None)
    if native_pump is not None:
        try:
            native_pump.ensure_started()
        except Exception as exc:  # noqa: BLE001 —— 泵启动失败不得阻断桥主链路
            logger.warning("[WARN] 原生 terminal 泵启动失败（降级：等待首个订阅者）: %s: %s",
                           type(exc).__name__, exc)
    # F21 Wave3 F1：sidecar 核锚对账线程——重锚后 sidecar.kernelBaseUrl 刷新
    # （60s 周期：核迁口为罕见事件，sidecar.kernelBaseUrl 为诊断/参考字段非寻址
    # 权威〔消费方 resolveBridgeActualBase 只读 bridgePort〕，分钟级刷新足够）。
    threading.Thread(target=_sidecar_kernel_reconciler, args=(actual_port,),
                     daemon=True, name="eureka-bridge-sidecar-reconciler").start()
    # f37 W3B（P1）：B7 桥宿主——worker 进程（无窗/低优先级/仅自有 PID + 退避重启）
    # + outbox 轻提交器（唯一 U1 写者，独立线程）。legacy 下两者都不启用。
    try:
        b7_runtime = _b7_start_runtime()
        if b7_runtime.get("engine") == "ldr":
            logger.info("[INFO] B7 ldr 运行时已接线: %s", b7_runtime)
    except Exception as exc:  # noqa: BLE001 —— B7 故障不阻断桥主链路
        logger.warning("[WARN] B7 运行时接线失败（桥继续，B7 观测降级）: %s: %s",
                       type(exc).__name__, exc)
    # T1（2026-12-16）：桥自有节奏真实采样 bridge_to_kernel（方案 A；healthz 读面纯缓存）。
    try:
        start_bridge_transport_sampler()
    except Exception as exc:  # noqa: BLE001 —— 采样接线失败不得阻断桥主链路
        logger.warning(
            "[WARN] 桥→核传输采样接线失败（healthz 保持诚实 unwired）: %s: %s",
            type(exc).__name__, exc,
        )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("[INFO] 桥接收到中断信号，正在关闭")
    finally:
        try:
            if not stop_bridge_transport_sampler():
                logger.warning(
                    "[WARN] 桥→核传输采样线程停止超时（daemon 线程将随进程退出）"
                )
        except Exception as exc:  # noqa: BLE001 —— 关停面 best-effort
            logger.warning("[WARN] 桥→核传输采样线程关停异常: %s: %s",
                           type(exc).__name__, exc)
        try:
            _b7_stop_runtime()
        except Exception as exc:  # noqa: BLE001 —— 关停面 best-effort
            logger.warning("[WARN] B7 运行时关停异常: %s: %s", type(exc).__name__, exc)
        server.server_close()
        # B4（F-1）：优雅退出删除 sidecar——防陈旧 sidecar（旧 pid/口）被消费方读到。
        clear_bridge_instance_sidecar()


class _NoPersistentLogHandle:
    """兼容旧调用面 `writer._fh.close()`（writer 已改为逐批 open/close → 无常驻句柄）。"""

    def close(self) -> None:
        return None

    def flush(self) -> None:
        return None


class _AsyncLogWriter(logging.Handler):
    """F21 R9-2β F3（2026-10-07）异步文件日志 writer——请求线程绝不直接做磁盘 IO。

    背景：旧 FileHandler 每次 emit 同步 append（460MB 累积 + 每请求线程阻塞，
    R9-2α inv §H5 定谳的放大器之一）。改为有界 deque（drop-oldest）+ 单 daemon
    writer 线程批量落盘；溢出丢弃计数（观测面可查，不静默）。格式化在 emit 线程
    完成（logging.Handler 约定），磁盘写全部收敛到 writer 线程。

    f37 W3B-06（2026-10-29）：**日志轮转接线**（消费 W5 `u0_log_rotation` helper）——
    writer 线程按批写前检查活动文件大小，达阈值（8 MiB / 5 代 / archive 不删）即
    `rotate_if_needed(force=True)`；请求线程仍零磁盘 IO。逐批 open/append/close，
    避免 Windows 上「打开句柄 + os.replace」的权限冲突；B7 日志走独立 logger
    （`u0_log_rotation.get_b7_logger`，propagate=False），不与此文件混写。
    """

    _FLUSH_INTERVAL_S = 0.2
    _CAPACITY = 8192

    def __init__(self, path: str, policy: Optional[Any] = None) -> None:
        super().__init__()
        self.setFormatter(logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
        self.path = os.path.abspath(path)
        self._policy = policy or _log_rotation.resolve_policy()
        self._buf: deque = deque(maxlen=self._CAPACITY)
        self._lock = threading.Lock()
        self._dropped = 0
        self._writeErrors = 0
        self._rotations = 0
        self._closed = False
        self._fh = _NoPersistentLogHandle()
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        try:  # 保持旧行为：handler 安装即存在 bridge.log（写仍在 writer 线程）
            with open(self.path, "a", encoding="utf-8"):
                pass
        except OSError:  # pragma: no cover - 日志面尽力而为
            pass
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

    def close(self) -> None:
        self._closed = True
        super().close()

    def _flush_batch(self, batch: list) -> None:
        if not batch:
            return
        payload = "".join(line + "\n" for line in batch)
        data = payload.encode("utf-8")
        try:
            if (os.path.isfile(self.path)
                    and os.path.getsize(self.path) + len(data) > self._policy.max_bytes):
                if _log_rotation.rotate_if_needed(self.path, self._policy, force=True):
                    self._rotations += 1
            with open(self.path, "a", encoding="utf-8") as handle:
                handle.write(payload)
        except OSError:
            # 批写失败逐行尽力（不静默丢整批）；单行失败只计数。
            for line in batch:
                try:
                    with open(self.path, "a", encoding="utf-8") as handle:
                        handle.write(line + "\n")
                except OSError:
                    self._writeErrors += 1

    def _run(self) -> None:
        while not self._closed:
            time.sleep(self._FLUSH_INTERVAL_S)
            with self._lock:
                batch = list(self._buf)
                self._buf.clear()
            try:
                self._flush_batch(batch)
            except Exception:  # noqa: BLE001 —— writer 线程不得死亡
                self._writeErrors += 1


def replay_persisted_mode() -> Optional[str]:
    """桥启动回放：加载持久化档位并 `apply_mode`（+ 写 active 段）。

    F3-A 重启一致性：重启后 runtime 是空的，若仅靠 runtime 会回落到默认档；
    持久化档位（`bridge_mode.json`）是重启真值源，使 GET 回读 / 审计 `from` /
    UI 同步三处一致。缺失/损坏 → 保持默认（不抛）。
    """
    persisted = _mode_control.load_persisted_mode()
    if not persisted:
        return None
    runtime, u7 = _BridgeHandler._mode_runtime()
    key = persisted.strip()
    preset = u7.TIER_TO_PRESET.get(key) or u7.DISPLAY_TO_PRESET.get(key) or key
    runtime.apply_mode(preset)
    try:
        # f26 W4-M1b WP7：重启回放同样遵守 madoka 外层门控（chat 态写空段）。
        _segment_sink.write_active_segment(
            _cap_gate.segment_mode_for_write(
                preset, _madoka_gate.is_madoka_enabled()
            )
        )
    except OSError as exc:  # noqa: BLE001 - 段文件失败不阻断启动（档位真相已恢复）
        logger.warning("[WARN] persisted mode active segment write failed: %s", exc)
    logger.info("[INFO] persisted mode replayed on startup: %s", preset)
    return preset


def configure_bridge_logging(level_name: str = "INFO", log_dir: Optional[str] = None,
                             *, stderr_stream: Any = None) -> logging.Logger:
    """配置桥 root logging（启动一次性安装；测试可注入 ``stderr_stream``）。

    **stderr 降噪（2026-12-10）**：INFO/DEBUG 只落 ``bridge.log``（``_AsyncLogWriter``），
    控制台/stderr 仅 ``WARNING+``——避免同一条 INFO 同时写文件与 stderr 被 Cherry 当
    ``warn`` 捕获放大（~28 万行，非证据、纯冗余）。文件侧**不降级** ⇒ **不丢证据**；
    ``EUREKA_BRIDGE_LOG_LEVEL=DEBUG`` 时 DEBUG 仍进文件，但同样不进 stderr。

    幂等：同一 ``bridge.log`` 落点只挂一个 writer（按 ``_eureka_bridge_log`` 属性去重）。
    """
    level = getattr(logging, str(level_name or "INFO").upper(), logging.INFO)
    logging.basicConfig(level=level,
                        format="%(asctime)s [%(levelname)s] %(message)s",
                        stream=stderr_stream)
    root = logging.getLogger()
    # basicConfig 安装的 StreamHandler = 控制台/stderr；降为 WARNING（文件 writer 不收此限）。
    for handler in list(root.handlers):
        if isinstance(handler, logging.StreamHandler) and not isinstance(handler, _AsyncLogWriter):
            handler.setLevel(max(int(getattr(handler, "level", 0) or 0), logging.WARNING))
    if log_dir:
        resolved = os.path.abspath(os.path.join(log_dir, "bridge.log"))
        already = any(getattr(h, "_eureka_bridge_log", None) == resolved
                      for h in root.handlers)
        if not already:
            os.makedirs(log_dir, exist_ok=True)
            writer = _AsyncLogWriter(resolved)
            writer._eureka_bridge_log = resolved
            root.addHandler(writer)
    return root


def main() -> None:
    # EUREKA_BRIDGE_LOG_LEVEL（F3 配套）：观测面端点排障时置 DEBUG 可见 healthz/touch 行
    level_name = os.environ.get("EUREKA_BRIDGE_LOG_LEVEL", "INFO").upper()
    # E59（F14d/SB8·L1）：桥日志落点 env 化（EUREKA_BRIDGE_LOG_DIR）——多实例各写各自日志。
    # F3：FileHandler → _AsyncLogWriter（异步批量落盘，请求线程零磁盘 IO）。
    log_dir = os.environ.get("EUREKA_BRIDGE_LOG_DIR")
    if not log_dir:
        user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
        log_dir = (os.path.join(os.path.abspath(os.path.expanduser(user_data)), "bridge")
                   if user_data else os.path.join(
                       os.path.dirname(os.path.abspath(__file__)), "data", "logs"))
    configure_bridge_logging(level_name, log_dir)
    # f26 C9: seed active segment so eureka prompt's {file:} always resolves.
    try:
        _segment_sink.ensure_active_segment_file()
    except OSError as exc:  # noqa: BLE001 - 段文件写入失败不阻断桥启动
        logger.warning("[WARN] active prompt segment seed failed: %s", exc)
    # F3-A: seed mode control token before sidecar is published (path only in sidecar).
    try:
        _mode_control.ensure_token()
    except OSError as exc:  # noqa: BLE001 - 令牌不可落盘时桥仍可启动（UI 通道将 403）
        logger.error("[ERROR] mode control token seed failed (UI mode channel fails closed): %s", exc)
    # F3-A: replay persisted tier so restart keeps bridge/UI/audit consistent.
    try:
        replay_persisted_mode()
    except Exception as exc:  # noqa: BLE001 - 回放失败不阻断启动（GET 回落默认档）
        logger.error("[ERROR] persisted mode replay failed: %s: %s", type(exc).__name__, exc)
    # f28 Q6（2026-11-08）：旧 compact 账本键迁移（append-only tombstone，防旧语义回放）。
    try:
        migrated = _cap_ledger.migrate_legacy_compact_keys()
        if migrated:
            logger.info(
                "[INFO] legacy compact 账本键已迁移（tombstone）%d 条", len(migrated)
            )
    except Exception as exc:  # noqa: BLE001 - 迁移失败不阻断桥启动（旧键最坏是未迁移）
        logger.warning("[WARN] legacy compact 账本键迁移失败：%s: %s", type(exc).__name__, exc)
    run_bridge()


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""U0 核适配层——唯一碰核的 Unit。

封装一切对 OpenCode 核（`opencode serve` HTTP API）的调用，把核重构风险
收敛到一处。本模块是治理层（Eukaryon）中唯一允许接触核的模块。

端点映射（2026-08-15 迁移：旧 `/api/session/...` protocol SDK 不扫描 custom tool，
新 `/session/...` experimental HttpApi 经 SessionPrompt → SessionTools.resolve →
registry.tools() 扫描 tool/*.ts，custom tool 进入模型 tools。源码锚点
opencode/packages/opencode/src/server/routes/instance/httpapi/）：
    POST /session                                  -> groups/session.ts      (session.create；CreateInput 无 id 字段，
                                                                             有 agent/model；成功返回裸 Session.Info)
    POST /session/:sessionID/prompt_async          -> promptAsync（payload = PromptPayload {messageID?, model?, ...,
                                                                             parts:[{type:"text", text}]}；成功 204）
    POST /permission/:requestID/reply              -> groups/permission.ts   (permission.reply，非 deprecated，带
                                                                             message；payload {reply, message?}；成功 Boolean)
    POST /question/:requestID/reply                -> groups/question.ts     (question.reply；payload {answers:
                                                                             [[decision]]} string[][]；成功 Boolean；URL 无 sessionID)
    POST /question/:requestID/reject               -> groups/question.ts     (question.reject；无 payload；成功 Boolean；
                                                                             URL 无 sessionID；f23 E5b-3 2.1.0 新增)
    POST /session/:sessionID/abort                 -> session.abort（成功 Boolean）
    GET  /session/:sessionID/message               -> session.messages（直接数组 Array({info: Session.Message, parts})）
    GET  /session/:sessionID                       -> session.get（会话复用探测；不存在返回 404）
    GET  /event                                    -> groups/event.ts        (event 实例事件流 SSE；事件 {id, type,
                                                                             properties}；每 10s server.heartbeat；
                                                                             server.instance.disposed 终止流)
    GET  /config                                   -> groups/config.ts       (get；ConfigV1.Info.model "provider/model")

事件归一：新事件 `{id, type, properties}` 归一为旧形状 `{id, type, data: properties}`；
`server.heartbeat` 不作为业务事件产出。连接生命周期由真实 EOF、连接错误或显式取消决定，
不得用业务静默时间推断回合结束。

重要工程决策：
1. **禁用环境代理（trust_env=False）**：本机代理会劫持对 localhost 的请求，
   导致核调用失败。对本地核的调用一律直连。
2. **SSE 断连重连**：指数退避（1s/2s/4s），最大 3 次；重连失败抛 KernelConnectionError；
   连接/首帧超时抛 KernelTimeoutError（不重连）。
3. **permission reply 三值（once/always/reject）与 question reply answers 结构**
   严格按核契约透传（见 .trae/documents/20260805_S1前置_二次刺探结论.md 附录 A），
   不做语义转换——治理语义映射由上层（U3）负责。
4. **spawn_subagent 经核 Task 机制**：核内 task 工具内部 = 创建子 session + 下发 prompt
   （opencode/packages/opencode/src/tool/task.ts）。U0 经 HTTP 复现同一模式：
   `POST /session`（CreateInput agent/model；agent = AgentConfig.id）拉起带核内
   agent 配置的子会话。
   AgentConfig.permissions/tools 由核内对应 agent 配置承载，HTTP 面无法注入。
"""

import asyncio
import json
import logging
import os
from dataclasses import dataclass
from typing import Any, AsyncIterator, Literal, Optional, TypedDict

import httpx

from .exceptions import (
    KernelConnectionError,
    KernelTimeoutError,
    PermissionReplyError,
    QuestionReplyError,
    SubagentSpawnError,
)
from . import u0_capacity_params as _capacity  # W10-2 桥容量参数单点定义（env 前缀统一）

logger = logging.getLogger("u0.kernel")


class KernelShapeError(KernelConnectionError):
    """核响应形状漂移（T9-B.3 S-1/S-2 失败关闭，2026-09-27）。

    触发场景：核 HTTP 2xx 但响应体形状违反端点契约（如 GET /session/status
    应返回 {sessionID: SessionStatus} 对象表，实际返回非 dict / 条目非 dict）。
    继承 KernelConnectionError：桥接 U0 异常 -> 4xx/5xx 管道与既有
    `except KernelConnectionError` 消费面零改动；fail-open 形态（形状漂移被
    当作「无繁忙会话」）自此显式失败关闭。定义于本模块而非 exceptions.py
    （interface_stub 契约面不动，内部异常子类）。
    """

# ---- 类型定义（与 public/interface_stub/U0_kernel_adapter.pyi 对齐） -----------


class Event(TypedDict, total=False):
    """opencode 核事件（`GET /event` SSE 载荷，新 API 已归一为 data=properties 旧形状）。完整字段以 opencode 源码为准。"""

    type: str
    sessionID: str
    requestID: str


class Session(TypedDict, total=False):
    """opencode 会话对象（`POST /session` 返回的裸 Session.Info）。完整字段以 opencode 源码为准。"""

    id: str
    agent: str
    model: str


class KernelMessage(TypedDict, total=False):
    """opencode 会话历史消息条目（`GET /session/:sessionID/message` 归一投影载荷）。

    字段子集对齐 opencode 消息投影端点（id/type/content/time/model）与 TS
    fetchKernelSessionMessages 消费形态（record.id/type/content/time.created/model.id）。
    完整字段以 opencode 源码为准。
    """

    id: str
    type: str
    content: list[dict]
    time: dict
    model: dict


class PermissionRule(TypedDict):
    """permission 三元组规则（对齐核 permission 模型：{agent, action, resource, effect}）。"""

    agent: str
    action: str
    resource: str
    effect: Literal["allow", "ask", "deny"]


class AgentConfig(TypedDict, total=False):
    """治理 agent 配置（对齐核 CreateInput，支持 parentID 子会话归属）。"""

    id: str
    permissions: list[PermissionRule]
    tools: list[str]
    model: str
    parentID: str


@dataclass
class AgentHandle:
    """subagent 拉起后的运行时句柄。"""

    agent_id: str
    session_id: str
    status: Literal["running", "idle", "error"] = "running"


# ---- 运行配置（接口配置驱动，环境变量可覆盖，便于测试与部署） --------------------


def _env_float(name: str, default: str) -> float:
    try:
        return float(os.environ.get(name, default))
    except ValueError:
        return float(default)


def _env_int(name: str, default: str) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return int(default)


KERNEL_BASE_URL: str = os.environ.get("EUREKA_KERNEL_BASE_URL", "http://localhost:4096")
KERNEL_CONNECT_TIMEOUT: float = _env_float("U0_CONNECT_TIMEOUT", "10")
KERNEL_READ_TIMEOUT: float = _env_float("U0_READ_TIMEOUT", "300")
KERNEL_WRITE_TIMEOUT: float = _env_float("U0_WRITE_TIMEOUT", "30")
SSE_CONNECT_TIMEOUT: float = _env_float("U0_SSE_CONNECT_TIMEOUT", "30")
MAX_RECONNECT_ATTEMPTS: int = _env_int("U0_MAX_RECONNECT_ATTEMPTS", "3")
RECONNECT_BASE_DELAY: float = _env_float("U0_RECONNECT_BASE_DELAY", "1.0")

REQUEST_TIMEOUT = httpx.Timeout(
    connect=KERNEL_CONNECT_TIMEOUT,
    read=KERNEL_READ_TIMEOUT,
    write=KERNEL_WRITE_TIMEOUT,
    pool=KERNEL_CONNECT_TIMEOUT,
)
# SSE 建立连接有边界；建立后读流无限等待，业务静默不是网络失败。
SSE_TIMEOUT = httpx.Timeout(
    connect=SSE_CONNECT_TIMEOUT,
    read=None,
    write=KERNEL_WRITE_TIMEOUT,
    pool=SSE_CONNECT_TIMEOUT,
)

# ---- D1 修复（2026-10-01，变更档 20261001_模块0_桥核连接池泄漏修复.md）：显式有界连接池 --
# 修前：_new_client **未设 httpx.Limits** ⇒ 采用 httpx 默认 max_connections=100（运行期内省实测）。
# 桥对核的长连接可累积至 ~101 条 ESTABLISHED（evidence/SB4b/o1/01_U1_live_allow_report.md §三），
# 池满后新核订阅请求排队等池槽 ⇒ pool 超时 ⇒ GET /api/event 无响应头 ⇒ GES 建连超时（U1 堵点根因）。
# 修复：① 普通请求池显式有界（远低于 100）；② SSE 长连接走**独立池**（不复用 keepalive），
#      使 SSE 订阅不再挤占普通请求池。连接在流关闭时由既有 handle.aclose() 释放（语义不变）。
# W10-2（2026-10-08，变更档 20261008_模块0_桥容量参数化增强.md）：池上限缺省上移——
# HTTP 20 -> 32；SSE 32 -> 48（= 2 x worker，W8 容量口径）。env 解析单点化到
# u0_capacity_params（统一 EUREKA_BRIDGE_ 前缀；旧 U0_ 名兼容，新名优先）；多开
# N 实例预算口径唯一来源 = test_reports/f21/r10/w10_1/budget.json。
KERNEL_HTTP_LIMITS = httpx.Limits(
    max_connections=_capacity.HTTP_MAX_CONNECTIONS,
    max_keepalive_connections=_env_int("U0_HTTP_MAX_KEEPALIVE_CONNECTIONS", "10"),
    keepalive_expiry=5.0,
)
KERNEL_SSE_LIMITS = httpx.Limits(
    max_connections=_capacity.SSE_MAX_CONNECTIONS,
    max_keepalive_connections=0,  # 流式长连接不复用：关闭即释放，避免连接滞留
    keepalive_expiry=5.0,
)

# 测试可注入的 transport（默认 None = 真实网络；测试时替换为 httpx.MockTransport）
KERNEL_TRANSPORT: Optional[httpx.AsyncBaseTransport] = None

# ---- F21 Wave3 F1（2026-10-07）：核口漂移重锚（核迁口后桥自愈，杜绝 SYN_SENT 永久死口） ----
# 背景：KERNEL_BASE_URL 为模块级常量（启动 env 锚定）；核 free_scan 迁口（4096->4097 实证）
# 后桥对死口永久重连，SSE 就绪屏障持续 500（u0_http_bridge._sse_flow），healthz 无从反映。
# 重锚 = 核通道**连接失败**时解析活核口（运行时真相源优先 + 候选口族探测）并重写全局锚。

REANCHOR_THROTTLE_S: float = _env_float("U0_REANCHOR_THROTTLE_S", "5.0")
REANCHOR_PROBE_TIMEOUT_S: float = _env_float("U0_REANCHOR_PROBE_TIMEOUT_S", "0.5")
# F21 Wave3 F1 补正（2026-10-07）：扫描总预算——防 hang 口拖长重锚（fail-closed 快速
# 返回语义保留；best-effort 自愈不做无限承诺）。单测/生产窗口标定见 reanchor 文档。
REANCHOR_SCAN_BUDGET_S: float = _env_float("U0_REANCHOR_SCAN_BUDGET_S", "3.0")

import threading  # noqa: E402 —— 重锚互斥（handler 多线程并发失败防双扫）
import time as _time_mod  # noqa: E402

_reanchor_lock = threading.Lock()
_reanchor_last_attempt = 0.0

# 核通道健康状态（healthz 消费；整体换新 dict 赋值，读侧无锁取引用快照）
KERNEL_CHANNEL_STATE: dict = {
    "status": "unknown",  # up | down | unknown
    "baseUrl": KERNEL_BASE_URL,
    "checkedAtMs": 0,
    "reanchorCount": 0,
}


def _channel_state(status: str, base_url: Optional[str] = None) -> None:
    global KERNEL_CHANNEL_STATE
    KERNEL_CHANNEL_STATE = {
        "status": status,
        "baseUrl": base_url if base_url is not None else KERNEL_BASE_URL,
        "checkedAtMs": int(_time_mod.time() * 1000),
        "reanchorCount": KERNEL_CHANNEL_STATE.get("reanchorCount", 0),
    }


def mark_kernel_channel_up() -> None:
    """核请求成功 -> 通道 up（仅状态非 up 时写，避免热路径每请求换 dict）。"""
    if KERNEL_CHANNEL_STATE.get("status") != "up":
        _channel_state("up")


def _project_root() -> str:
    env_root = os.environ.get("EUREKA_PROJECT_ROOT")
    if env_root:
        return env_root
    d = os.path.dirname(os.path.abspath(__file__))
    for _ in range(6):
        if os.path.isdir(os.path.join(d, "modules")) and os.path.isdir(os.path.join(d, "public")):
            return d
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _read_json_file(path: str) -> Optional[dict]:
    try:
        import json as _json
        with open(path, "r", encoding="utf-8") as f:
            obj = _json.load(f)
        return obj if isinstance(obj, dict) else None
    except (OSError, ValueError):
        return None


def _spectrum_kernel_scan() -> tuple[int, int]:
    """谱核口扫描族（base, scan_limit）；**self-iteration 实例偏移感知**（F21 fixf）。

    实弹暴露（2026-10-07）：SI 桥曾把候选扫到共享核族 4096..（baseline 核活口）并
    重锚过去——「独占核」语义越界（SI 回合错走共享核）。SI 实例的候选族 = 
    base + offset（EUREKA_SPECTRUM_OFFSET，start_dev 注入——SI 桥 env 携带）；
    shared 实例 offset 族 = base（共享核口族，行为不变）。谱缺席兜底 (4096, 20)。
    """
    base, limit = 4096, 20
    spec = _read_json_file(os.path.join(
        _project_root(), "cherry-studio-v1.9", "src", "main", "apiServer", "port_spectrum.json"))
    if spec:
        svc = (spec.get("services") or {}).get("kernel") or {}
        try:
            base = int(svc.get("base", 4096))
            limit = int(svc.get("scan_limit", 20))
        except (TypeError, ValueError):
            pass
    offset = 0
    if os.environ.get("EUREKA_SELF_ITERATION") == "1":
        try:
            offset = int(os.environ.get("EUREKA_SPECTRUM_OFFSET") or "0")
        except (TypeError, ValueError):
            offset = 0
        if offset <= 0:
            offset = 20000  # 谱 self_iteration.offset 兜底（start_dev 未注入时的保守值）
    return base + offset, max(1, limit)


def _runtime_kernel_port() -> Optional[int]:
    """运行时真相源核口：env EUREKA_RUNTIME_PORTS_FILE（自迭代 = 自身核权威）->
    dev-default test_reports/runtime_ports.json（共享核权威，与 TS resolveSharedKernelPort
    同源单读）；两处均无/非法 -> None（不伪造）。

    **self-iteration 过滤**（F21 fixf 实弹暴露）：SI 实例**不读** dev-default 共享
    文件（那是别的实例的核）——只认自身 runtime_ports（env 注入）——防越界重锚。
    """
    candidates: list[str] = []
    env_file = os.environ.get("EUREKA_RUNTIME_PORTS_FILE")
    if env_file:
        candidates.append(env_file)
    if os.environ.get("EUREKA_SELF_ITERATION") != "1":
        candidates.append(os.path.join(_project_root(), "test_reports", "runtime_ports.json"))
    for path in candidates:
        obj = _read_json_file(path)
        if not obj:
            continue
        port = (obj.get("ports") or {}).get("kernel")
        if isinstance(port, int) and not isinstance(port, bool) and port > 0:
            return port
    return None


def candidate_kernel_ports() -> list[int]:
    """活核口候选（有序去重）：运行时真相源口 + 谱扫描族。"""
    seen: list[int] = []

    def _add(p: Optional[int]) -> None:
        if isinstance(p, int) and p > 0 and p not in seen:
            seen.append(p)

    _add(_runtime_kernel_port())
    base, limit = _spectrum_kernel_scan()
    for p in range(base, base + limit):
        _add(p)
    return seen


async def _probe_kernel_port(port: int, client: "Optional[httpx.AsyncClient]" = None) -> bool:
    """探测口上是否有核：GET /api/health 2xx 即活（opencode serve 既定健康端点，
    wave3 phase2 实证「/api/health 200 healthy:true」）。

    **判据修正（F21 fixf 2026-10-07 实弹暴露）**：原判据 GET / == 200 —— 实机核的
    GET / 返回 403（Forbidden，实测），探测恒假 ⇒ 重锚永远扫不到活核（B2 实弹第一次
    重锚失败真因）。改用 /api/health 200。client 由调用方复用传入（Windows 下
    httpx.AsyncClient 构造约 1.85s——逐候选新建会拖爆桥 handler 响应窗口）；
    client=None 时自建（向后兼容单测调用形态）。
    """
    owns_client = client is None
    if owns_client:
        client = httpx.AsyncClient(
            timeout=httpx.Timeout(connect=REANCHOR_PROBE_TIMEOUT_S, read=REANCHOR_PROBE_TIMEOUT_S,
                                  write=REANCHOR_PROBE_TIMEOUT_S, pool=REANCHOR_PROBE_TIMEOUT_S),
            trust_env=False,
            transport=KERNEL_TRANSPORT,
        )
    try:
        response = await client.get(f"http://127.0.0.1:{port}/api/health")
        return response.status_code == 200
    except httpx.HTTPError:
        return False
    finally:
        if owns_client:
            try:
                await client.aclose()
            except Exception:  # noqa: BLE001 —— 探测 client 关闭失败不承载正确性
                pass


def _current_kernel_port() -> Optional[int]:
    try:
        text = KERNEL_BASE_URL.rsplit(":", 1)[-1].strip("/")
        return int(text)
    except (AttributeError, ValueError):
        return None


def _retire_clients_for_base(old_base: str) -> list:
    """摘除并返回旧 base 键的共享 client（调用方在 loop 内 aclose；失败仅告警）。"""
    retired = []
    for key in list(_client_cache.keys()):
        if key[1] == old_base:
            retired.append(_client_cache.pop(key))
    return retired


async def reanchor_kernel_base(reason: str) -> Optional[str]:
    """核通道连接失败后重锚：解析活核口，!= 当前锚则重写全局 KERNEL_BASE_URL。

    节流：距上次尝试 < REANCHOR_THROTTLE_S 直接返回 None（失败风暴不逐请求扫口）。
    返回：新 base URL（重锚成功）/ None（节流命中、无活口、或活口==当前锚）。
    窗口标定：单探测 client 复用（构造 ~1.85s 一次）+ 每候选 ≤ REANCHOR_PROBE_TIMEOUT_S
    （0.5s，localhost 活核实测 <50ms）+ 扫描总预算 REANCHOR_SCAN_BUDGET_S（3s，防
    hang 口拖长）⇒ 最坏 ~5s，主路径（真相源口首位命中）~2s 内；失败风暴由节流
    5s 兜底，fail-closed 快速返回语义保留（重锚是 best-effort 自愈，不做无限承诺）。
    """
    global KERNEL_BASE_URL, _reanchor_last_attempt
    with _reanchor_lock:
        now = _time_mod.monotonic()
        if now - _reanchor_last_attempt < REANCHOR_THROTTLE_S:
            return None
        _reanchor_last_attempt = now
    current_port = _current_kernel_port()
    deadline = _time_mod.monotonic() + REANCHOR_SCAN_BUDGET_S
    probe_client = httpx.AsyncClient(
        timeout=httpx.Timeout(connect=REANCHOR_PROBE_TIMEOUT_S, read=REANCHOR_PROBE_TIMEOUT_S,
                              write=REANCHOR_PROBE_TIMEOUT_S, pool=REANCHOR_PROBE_TIMEOUT_S),
        trust_env=False,
        transport=KERNEL_TRANSPORT,
    )
    try:
        truncated = False
        for port in candidate_kernel_ports():
            if port == current_port:
                continue  # 当前锚（刚失败）跳过；活口在别处
            if _time_mod.monotonic() > deadline:
                truncated = True
                break
            if await _probe_kernel_port(port, probe_client):
                old_base = KERNEL_BASE_URL
                new_base = f"http://127.0.0.1:{port}"
                KERNEL_BASE_URL = new_base
                retired = _retire_clients_for_base(old_base)
                for client in retired:
                    try:
                        await client.aclose()
                    except Exception:  # noqa: BLE001 —— 旧 client 关闭失败不阻断重锚
                        logger.warning("[WARN] 重锚后旧核 client 关闭失败（泄漏一次性，登记）")
                KERNEL_CHANNEL_STATE.update(
                    {"status": "up", "baseUrl": new_base,
                     "checkedAtMs": int(_time_mod.time() * 1000),
                     "reanchorCount": KERNEL_CHANNEL_STATE.get("reanchorCount", 0) + 1})
                logger.info("[INFO] 核口重锚：%s -> %s（原因：%s；退役 client %d 个）",
                            old_base, new_base, reason, len(retired))
                return new_base
    finally:
        try:
            await probe_client.aclose()
        except Exception:  # noqa: BLE001 —— 探测 client 关闭失败不承载正确性
            pass
    _channel_state("down")
    logger.warning("[WARN] 核口重锚失败：候选口族无活核（原因：%s；保持锚 %s，状态 down%s）",
                   reason, KERNEL_BASE_URL, "；扫描预算截断" if truncated else "")
    return None

# ---- 共享 HTTP 客户端（性能关键：Windows 下 httpx.AsyncClient 构造约 1.85s） ---------
# 每个请求新建 client 会让一次 invoke（create+subscribe+prompt 3 次请求）多付出约
# 5.5s 纯构造开销。httpx.AsyncClient 绑定创建它的 event loop，跨 loop 复用会抛错，
# 因此按 (loop, base_url, transport) 缓存：生产（桥接单 loop）只建一次即复用；
# 测试按 loop/base/transport 各建一个（构造慢但正确）。
_client_cache: dict[tuple, "httpx.AsyncClient"] = {}


def _get_shared_client(
    timeout: httpx.Timeout = REQUEST_TIMEOUT,
    limits: httpx.Limits = KERNEL_HTTP_LIMITS,
) -> "httpx.AsyncClient":
    """取当前 loop 绑定的共享 client；不同 (timeout, limits) profile 独立缓存。

    D1：缓存键纳入 `id(limits)`——SSE profile（`KERNEL_SSE_LIMITS`）与普通请求 profile
    （`KERNEL_HTTP_LIMITS`）**显式隔离**（而非仅靠 `id(timeout)` 偶然区分），
    使 SSE 长连接池独立于普通请求池。
    """
    loop = asyncio.get_running_loop()
    key = (id(loop), KERNEL_BASE_URL, id(KERNEL_TRANSPORT), id(timeout), id(limits))
    client = _client_cache.get(key)
    if client is None:
        client = _new_client(timeout, limits)
        _client_cache[key] = client
    return client


async def prewarm() -> None:
    """预热共享 HTTP client（性能辅助，非契约功能）。

    Windows 下 httpx.AsyncClient 构造约 1.85s，首个请求承担冷启动。桥接启动时
    调用本函数提前构造并缓存，让用户首次请求无冷启动延迟。
    """
    _get_shared_client()


# 核默认 model 缓存（config.model "provider/model" -> {"id", "providerID"}）
_DEFAULT_MODEL_CACHE: Optional[dict] = None


async def get_default_model() -> Optional[dict]:
    """读取核默认 model（/config 的 model 字段），解析为 Model.Ref {id, providerID}。

    subagent 会话（如 Homura）创建时不应用 agent 配置的字符串 model，也不继承
    主会话默认——须显式传 Model.Ref。本函数从核配置读取"当前默认模型"，
    跟随用户配置（换 provider 自动适配），供拉起治理 subagent 时使用。

    Returns:
        {"id": "<model>", "providerID": "<provider>"}；配置缺失/格式非法/读取
        失败返回 None（调用方降级不传 model）。
    """
    global _DEFAULT_MODEL_CACHE
    if _DEFAULT_MODEL_CACHE is not None:
        return dict(_DEFAULT_MODEL_CACHE)
    try:
        body = await _request_json("GET", "/config")
    except Exception:  # noqa: BLE001 —— 读配置失败降级（不传 model）
        return None
    data = body or {}
    ref = data.get("model")
    if not isinstance(ref, str) or "/" not in ref:
        return None
    provider_id, _, model_id = ref.rpartition("/")
    if not provider_id or not model_id:
        return None
    _DEFAULT_MODEL_CACHE = {"id": model_id, "providerID": provider_id}
    return dict(_DEFAULT_MODEL_CACHE)


# ---- HTTP 内部辅助 ------------------------------------------------------------


def _new_client(
    timeout: httpx.Timeout,
    limits: httpx.Limits = KERNEL_HTTP_LIMITS,
) -> httpx.AsyncClient:
    """构造核 HTTP 客户端。trust_env=False：本地核调用禁用环境代理（直连）。

    D1：显式传 `limits`（有界连接池）——修前未设 ⇒ httpx 默认 `max_connections=100`
    （桥对核长连接可累积 ~101 条 ESTABLISHED）。缺省用 `KERNEL_HTTP_LIMITS`（普通请求池）；
    SSE 长连接由 `connect_event_stream` 传 `KERNEL_SSE_LIMITS`（独立池）。
    """
    return httpx.AsyncClient(
        base_url=KERNEL_BASE_URL,
        timeout=timeout,
        trust_env=False,
        transport=KERNEL_TRANSPORT,
        limits=limits,
    )


async def _request_json(
    method: str,
    path: str,
    json_payload: Optional[dict] = None,
    *,
    timeout: Optional[httpx.Timeout] = None,
    network_error_factory: type[Exception] = KernelConnectionError,
    http_error_factory: type[Exception] = KernelConnectionError,
    not_found_ok: bool = False,
) -> Optional[dict]:
    """执行核 HTTP JSON 请求。

    Args:
        method: HTTP 方法。
        path: API 路径（不含 base URL）。
        json_payload: 请求体（可选）。
        timeout: 自定义超时（默认 REQUEST_TIMEOUT）。
        network_error_factory: 网络错误（不可达）映射异常类。
        http_error_factory: 核返回非 2xx 时映射异常类。
        not_found_ok: 404 时返回 None（其余 >=400 仍抛异常）。会话复用探测用
            （GET /session/:id 404 = 会话不存在 -> 走新建）。

    Returns:
        响应 JSON dict；204 NoContent 或无 body 返回 None；not_found_ok 且 404 返回 None。

    Raises:
        KernelTimeoutError: 连接/读写超时（不重连，直接上抛）。
        由 network_error_factory / http_error_factory 指定的异常类。
    """
    try:
        response = await _get_shared_client().request(method, path, json=json_payload)
    except httpx.TimeoutException as exc:
        raise KernelTimeoutError(f"核 HTTP 请求超时 {method} {path}: {exc}") from exc
    except httpx.HTTPError as exc:
        # F21 Wave3 F1（2026-10-07）：连接失败（非超时）-> 先重锚活核口（节流内不扫）
        # 再重试一次原请求（调用方透明自愈）；重锚不可得/重试仍败 -> 原失败关闭语义。
        new_base = await reanchor_kernel_base(f"核请求连接失败 {method} {path}: {type(exc).__name__}")
        if new_base is None:
            raise network_error_factory(f"核不可达 {method} {path}: {exc}") from exc
        try:
            response = await _get_shared_client().request(method, path, json=json_payload)
        except httpx.HTTPError as exc_retry:
            raise network_error_factory(f"核不可达（重锚 {new_base} 后重试仍败） {method} {path}: {exc_retry}") from exc_retry

    if response.status_code == 404 and not_found_ok:
        return None
    if response.status_code >= 400:
        body = response.text[:500]
        raise http_error_factory(f"核返回错误状态 {method} {path}: HTTP {response.status_code} {body}")
    mark_kernel_channel_up()  # F21 Wave3 F1：2xx 成功 -> 通道 up（healthz 消费）
    if response.status_code == 204 or not response.content:
        return None
    try:
        return response.json()
    except ValueError as exc:
        raise http_error_factory(f"核响应非 JSON {method} {path}: {exc}") from exc


# ---- 六个对外 async 函数 ------------------------------------------------------


async def create_session(
    session_id: Optional[str] = None,
    agent: Optional[str] = None,
    model: Optional[dict] = None,
) -> Session:
    """创建会话。

    对应 HTTP 路径：POST /session（源码锚点：groups/session.ts，CreateInput 无 id 字段，
    payload: {agent?, model?, parentID?, title?, metadata?, permission?, workspaceID?}；
    成功返回裸 Session.Info 含 id，无 {data} 包裹）。

    会话复用语义：传入 session_id 时先 `GET /session/:id` 探测——200（存在）直接
    复用返回该 id（不重新调 POST /session）；404（不存在）走 POST /session 新建。
    新 API CreateInput 无 id 字段，复用只能经 GET 探测实现。

    model 对齐核 Model.Ref 结构（{"id", "providerID", "variant"?}），透传后核绑定该模型；
    不传时核 fallback 到自身默认 model。

    Raises:
        KernelConnectionError: 核不可达或核返回非 2xx。
        KernelTimeoutError: 请求超时。
    """
    # 会话复用：session_id 非空 -> 先 GET 探测（404 时 not_found_ok 返回 None -> 走新建）
    if session_id:
        body = await _request_json("GET", f"/session/{session_id}", not_found_ok=True)
        if body is not None:
            result: Session = {"id": session_id}
            if agent:
                result["agent"] = agent
            return result

    payload: dict[str, Any] = {}
    if agent:
        payload["agent"] = agent
    if isinstance(model, dict):
        payload["model"] = model

    body = await _request_json("POST", "/session", json_payload=payload)
    # 新 API 确定裸对象；兼容旧 {data} 包裹容错
    data = (body or {}).get("data") if isinstance(body, dict) else None
    if not isinstance(data, dict):
        data = body or {}

    result: Session = {"id": data.get("id")}
    if agent:
        result["agent"] = agent
    if isinstance(data.get("model"), str):
        result["model"] = data["model"]
    return result


async def send_prompt(session_id: str, prompt: str, agent: Optional[str] = None) -> Session:
    """向会话下发 prompt。

    对应 HTTP 路径：POST /session/:sessionID/prompt_async（experimental HttpApi
    promptAsync；payload = PromptPayload {messageID?, model?, agent?, noReply?,
    tools?, format?, system?, variant?, parts:[{type:"text", text}]}；
    成功 204 NoContent）。

    Raises:
        ValueError: 参数缺失/非法。
        KernelConnectionError: 核不可达或核返回非 2xx。
        KernelTimeoutError: 请求超时。
    """
    if not session_id:
        raise ValueError("session_id 不能为空")
    if not isinstance(prompt, str) or not prompt:
        raise ValueError("prompt 不能为空字符串")

    payload: dict[str, Any] = {"parts": [{"type": "text", "text": prompt}]}
    if agent:
        payload["agent"] = agent
    # F21 R9-2β F5（2026-10-07）：debug-point H2:prompt-async-post 区段摘除（历史假设轮
    # 遗留插桩——每次 send_prompt 同步 POST 127.0.0.1:7777，无监听者纯损耗；先例 =
    # test_u0_identity_passthrough S-3 对 create_session 的同类摘除）。
    await _request_json("POST", f"/session/{session_id}/prompt_async", json_payload=payload)
    # 204 无 body -> result 保持 Session 形状（id = 目标会话）
    return {"id": session_id}


async def reply_permission(session_id: str, request_id: str, decision: str, message: Optional[str] = None) -> None:
    """对核的 permission 请求作出裁决（控制面主权所在）。

    对应 HTTP 路径：POST /permission/:requestID/reply（源码锚点：groups/permission.ts
    reply，非 deprecated，带 message；payload: {"reply": decision, "message"?}）。
    URL 无 sessionID——新 API 按 requestID 全局寻址，permission 事件与 session 无关
    （session_id 参数保留仅作校验，不拼 URL）。核契约 reply 三值：
    "once" / "always" / "reject"。U0 透传不做语义转换，治理语义映射由上层 U3 负责。

    Raises:
        ValueError: 参数缺失/非法。
        PermissionReplyError: 裁决投递失败（网络错误或核返回非 2xx）。
        KernelTimeoutError: 请求超时。
    """
    if not session_id or not request_id or not decision:
        raise ValueError("session_id / request_id / decision 均不能为空")

    payload: dict[str, Any] = {"reply": decision}
    if message is not None:
        payload["message"] = message

    await _request_json(
        "POST",
        f"/permission/{request_id}/reply",
        json_payload=payload,
        network_error_factory=PermissionReplyError,
        http_error_factory=PermissionReplyError,
    )


async def reply_question(session_id: str, request_id: str, decision: str) -> None:
    """对核的 question 请求作出答复（EC-7 回流通道；单问题单串便捷形态）。

    对应 HTTP 路径：POST /question/:requestID/reply（源码锚点：groups/question.ts
    reply；payload: {"answers": [[decision]]}——核契约为 string[][]（每问题一个选项
    label 数组），U0 将单值 decision 包装为单问题单选项；成功返回 Boolean）。
    URL 无 sessionID——新 API 按 requestID 全局寻址（session_id 参数保留仅作校验）。

    f23 E5b-3（2026-10-17）：本函数保留为旧单串兼容入口（委托
    reply_question_answers 组装 [[decision]]）；完整多题 × 多选 × 自定义载荷
    请直接使用 reply_question_answers。

    Raises:
        ValueError: 参数缺失/非法。
        QuestionReplyError: 答复投递失败（网络错误或核返回非 2xx）。
        KernelTimeoutError: 请求超时。
    """
    if decision is None:
        raise ValueError("session_id / request_id / decision 均不能为空")
    await reply_question_answers(session_id, request_id, [[decision]])


async def reply_question_answers(session_id: str, request_id: str, answers: list[list[str]]) -> None:
    """对核的 question 请求作出完整答复（f23 E5b-3 契约 2.1.0，2026-10-17）。

    对应 HTTP 路径：POST /question/:requestID/reply（源码锚点：groups/question.ts
    reply，ReplyPayload {answers: Array(Question.Answer)}；成功返回 Boolean）。
    URL 无 sessionID——新 API 按 requestID 全局寻址（session_id 参数保留仅作校验）。

    载荷语义（按题序、每题标签数组，与核 toModelOutput 一致）：answers[i] = 第 i 个
    问题的选中标签数组（多选 = 多标签；自定义填空文本作为元素；单问单串形如 [["是"]]）。
    形状非法 fail-closed（ValueError），不向核投递降维/冒充载荷。

    Raises:
        ValueError: 参数缺失/非法（answers 非 list[list[str]] 或为空）。
        QuestionReplyError: 答复投递失败（网络错误或核返回非 2xx）。
        KernelTimeoutError: 请求超时。
    """
    if not session_id or not request_id:
        raise ValueError("session_id / request_id 均不能为空")
    if not isinstance(answers, list) or not answers:
        raise ValueError("answers 须为非空 list[list[str]]（按题序、每题标签数组）")
    for row in answers:
        if not isinstance(row, list):
            raise ValueError("answers 内层须为数组（list[str]）")
        for label in row:
            if not isinstance(label, str):
                raise ValueError("answers 标签须为字符串（核 Answer = string[]）")

    payload = {"answers": [[label for label in row] for row in answers]}
    await _request_json(
        "POST",
        f"/question/{request_id}/reply",
        json_payload=payload,
        network_error_factory=QuestionReplyError,
        http_error_factory=QuestionReplyError,
    )


async def reject_question(session_id: str, request_id: str) -> None:
    """拒绝对核的 question 请求（拒绝回答出口；f23 E5b-3 契约 2.1.0，2026-10-17）。

    对应 HTTP 路径：POST /question/:requestID/reject（源码锚点：groups/question.ts
    reject；无 payload；成功返回 Boolean）。核侧 pending 移除并向模型的 question
    工具投递 RejectedError（"The user dismissed this question"），agent 收到拒绝
    后继续判断/换策略（人类裁决 2026-10-17「拒绝→reject 回核让 agent 继续」）。
    URL 无 sessionID——新 API 按 requestID 全局寻址（session_id 参数保留仅作校验）。

    Raises:
        ValueError: 参数缺失。
        QuestionReplyError: 拒绝投递失败（网络错误或核返回非 2xx）。
        KernelTimeoutError: 请求超时。
    """
    if not session_id or not request_id:
        raise ValueError("session_id / request_id 均不能为空")

    await _request_json(
        "POST",
        f"/question/{request_id}/reject",
        network_error_factory=QuestionReplyError,
        http_error_factory=QuestionReplyError,
    )


async def interrupt_session(session_id: str) -> None:
    """中断会话执行（用户取消路径）。

    对应 HTTP 路径：POST /session/:sessionID/abort（experimental HttpApi abort；
    成功返回 Boolean；空闲会话中断为 no-op）。

    Raises:
        ValueError: session_id 为空。
        KernelConnectionError: 核不可达或核返回非 2xx。
        KernelTimeoutError: 请求超时。
    """
    if not session_id:
        raise ValueError("session_id 不能为空")

    await _request_json("POST", f"/session/{session_id}/abort")


# ---- 消息投影归一（新 API Array({info, parts}) -> 旧投影 [{id, type, content, time, model}]） ----


def _project_message(item: Any) -> Optional[dict]:
    """把新 API 消息条目 `{info: Session.Message, parts: [...]}` 归一为旧投影条目。

    投影规则（对齐旧 V2 投影与 TS fetchKernelSessionMessages 消费形态）：
    - id ← info.id；type ← info.type；time ← info.time（含 created，单位毫秒）；
      model ← info.model（assistant 消息有，其余无则省略）。
    - content：user 消息 info.text → [{type:"text", text: info.text}]；
      assistant 消息 info.content（数组，元素 {type:"text"|"reasoning"|"tool", ...}）
      直接透传（TS 消费 text 的 text 字段 + tool 的 id/name/state）。
    结构非法（无 info / info 非 dict）返回 None（调用方跳过）。
    """
    if not isinstance(item, dict):
        return None
    info = item.get("info")
    if not isinstance(info, dict):
        return None

    # type 取 info.type（旧投影）或 info.role（新 API SessionV1.Message 用 role 表示角色）
    msg_type = info.get("type")
    if not isinstance(msg_type, str) or not msg_type:
        role = info.get("role")
        if isinstance(role, str):
            msg_type = role
    proj: dict[str, Any] = {"id": info.get("id"), "type": msg_type}
    time = info.get("time")
    if isinstance(time, dict):
        proj["time"] = time

    # content：优先 info.content（旧投影）；否则从 parts 组装（新 API {info,parts} 形状）。
    # parts 元素：text/reasoning 用 text；tool 用 {type:"tool", id:callID, name:tool, state}。
    content: Any = None
    if isinstance(info.get("content"), list):
        content = info["content"]
    elif isinstance(info.get("text"), str):
        content = [{"type": "text", "text": info["text"]}]
    else:
        parts = item.get("parts")
        if isinstance(parts, list):
            content = []
            for p in parts:
                if not isinstance(p, dict):
                    continue
                p_type = p.get("type")
                if p_type == "text":
                    # T9-B.3（add-only）：补 id + messageID（断点 B-5——历史侧 text
                    # part 身份键原料；核 parts 载荷 schema required 在场）
                    content.append({
                        "type": "text",
                        "text": p.get("text", ""),
                        "id": p.get("id"),
                        "messageID": p.get("messageID"),
                    })
                elif p_type == "reasoning":
                    # 2026-08-25：透传 part.time（start/end 毫秒）——渲染层思考块
                    # 时长（thinking_millsec）依赖它，缺失则历史投影思考时间恒显示 0
                    # T9-B.3（add-only）：补 messageID（B-5；既有 id/time 不动）
                    content.append({
                        "type": "reasoning",
                        "text": p.get("text", ""),
                        "id": p.get("id"),
                        "time": p.get("time"),
                        "messageID": p.get("messageID"),
                    })
                elif p_type == "tool":
                    content.append({
                        "type": "tool",
                        "id": p.get("callID", p.get("id")),
                        "name": p.get("tool"),
                        "state": p.get("state"),
                        # F20 批3 D-1（2026-10-12，add-only）：透传核 ToolPart.metadata
                        # （TaskTool 写 sessionId=子核id / parentSessionId=父核id，
                        # opencode task.ts:184-194）——cherry 侧父侧权威守卫
                        # settleFromParentTaskPart 的映射键。旧核缺失 → None（现状不变）。
                        # 变更档：20261012_模块0_F20子会话委派态修复批.md
                        "metadata": p.get("metadata"),
                        # T9-B.3（add-only）：保持 id=callID 优先（B-12 既有语义
                        # 不动），add-only 附 partID（核 part.id——与实时流同源的
                        # 身份原料）+ messageID（B-5）
                        "partID": p.get("id"),
                        "messageID": p.get("messageID"),
                    })
                elif p_type == "step-start" or p_type == "step-finish":
                    # 保留 step-finish 供 step 计数（Cherry 用 part.finish 判断回合）
                    # T9-B.3（add-only）：补 id + messageID（B-5；既有 reason 不动）
                    content.append({
                        "type": p_type,
                        "reason": p.get("reason"),
                        "id": p.get("id"),
                        "messageID": p.get("messageID"),
                    })
            if not content:
                content = None
    if content is not None:
        proj["content"] = content

    model = info.get("model")
    if isinstance(model, dict):
        proj["model"] = model
    return proj


def _message_created_ms(message: dict) -> float:
    """取投影消息 time.created（毫秒）作为排序 key；缺失视为最旧。"""
    time = message.get("time")
    if isinstance(time, dict):
        created = time.get("created")
        if isinstance(created, (int, float)):
            return float(created)
    return -1.0


async def fetch_session_messages(session_id: str) -> list[KernelMessage]:
    """读取会话历史消息（opencode 是消息唯一真相源，Cherry 不存副本）。

    对应 HTTP 路径：GET /session/:sessionID/message（experimental HttpApi
    session.messages；返回直接数组 Array({info: Session.Message, parts: [...]})，
    无 {data} 包裹）。按「消息投影归一」转换为旧投影列表 [{id, type, content,
    time, model}]；顺序保持旧投影一致「最新在前（倒序）」——TS
    fetchKernelSessionMessages 假设倒序后 reverse 转正序，按 time.created 降序输出。
    核返回空/非法结构时返回空列表。

    Raises:
        ValueError: session_id 为空。
        KernelConnectionError: 核不可达或核返回非 2xx。
        KernelTimeoutError: 请求超时。
    """
    if not session_id:
        raise ValueError("session_id 不能为空")

    # 优先走 serve 新 API `/session/:id/message`（读 message 表）：
    # 迁移后创建的新会话由 MessageV2 投影填充 message 表，此处有数据。
    # 但历史会话（8/15 迁移前创建，事件为 session.next.*）从未被回填到
    # message 表，新 API 返回空——此时回退到 serve 旧 API
    # `/api/session/:id/message`（读 session_message 表，包含全部历史）。
    # 读历史消息不涉及 custom tool 扫描，旧 API 安全（迁移原则仅约束
    # prompt_async 等写路径，不约束历史读取）。
    try:
        body = await _request_json("GET", f"/session/{session_id}/message")
        if isinstance(body, list) and len(body) > 0:
            projected = []
            for item in body:
                proj = _project_message(item)
                if proj is not None:
                    projected.append(proj)
            # 最新在前（倒序）：time.created 降序；缺失 created 视为最旧（放末尾）
            projected.sort(key=_message_created_ms, reverse=True)
            return projected
    except KernelConnectionError:
        # 核不可达：让旧 API 路径同样尝试（若同样失败则上抛），
        # 避免新 API 异常吞掉可恢复的历史读取。
        pass

    # 回退：serve 旧 API /api/session/:id/message，返回 {data: [旧投影]}，
    # 投影条目本身已是对外形状（{id, type, content, time, model}），
    # 直接透传并保持倒序语义。
    legacy = await _request_json("GET", f"/api/session/{session_id}/message")
    if not isinstance(legacy, dict):
        return []
    data = legacy.get("data")
    if not isinstance(data, list):
        return []
    projected = [item for item in data if isinstance(item, dict)]
    projected.sort(key=_message_created_ms, reverse=True)
    return projected


async def fetch_session_busy(session_id: str) -> bool:
    """查询核 GET /session/status，判断会话是否仍在处理（busy/retry）。

    核进程重启/替换后旧会话不在新进程状态表中，视为非 busy——这正是
    「生成流被掐断的静默死亡」场景需要识别的信号。

    Raises:
        ValueError: session_id 为空。
        KernelConnectionError: 核不可达或核返回非 2xx。
        KernelTimeoutError: 请求超时。
    """
    if not session_id:
        raise ValueError("session_id 不能为空")
    body = await _request_json("GET", "/session/status")
    if not isinstance(body, dict):
        # S-2（T9-B.3）：body 形状漂移 fail-open（→False=不繁忙）改失败关闭
        raise KernelShapeError(f"GET /session/status 响应体形状漂移（应对象表）: {type(body).__name__}")
    info = body.get(session_id)
    if info is None:
        # 保留语义（设计性判定①）：会话不在状态表 = 核重启后旧会话消失，
        # 视为非 busy——「生成流被掐断的静默死亡」识别信号（u0_governance_consumer
        # 终态观察器 :1748-1762 依赖该信号结算）。
        return False
    if not isinstance(info, dict):
        # S-2：条目在场但形状漂移 → 失败关闭（不得当作「不繁忙」）
        raise KernelShapeError(f"GET /session/status 条目形状漂移（session={session_id}）: {type(info).__name__}")
    return info.get("type") != "idle"


async def fetch_busy_session_ids() -> list[str]:
    """查询核 GET /session/status，返回处理中（busy/retry）会话 id 全集（D-B6-F）。

    与 fetch_session_busy 同源真相、同一 busy 谓词（type != "idle"），但单次取
    全集供门控状态源消费——E17 主会话活跃信号核真相派生（桥接直驱回合与产品
    UI 回合同表，驱动方无关）。空表 = 无任何处理中会话。

    Raises:
        KernelConnectionError: 核不可达或核返回非 2xx。
        KernelTimeoutError: 请求超时。
    """
    body = await _request_json("GET", "/session/status")
    if not isinstance(body, dict):
        # S-1（T9-B.3）：body 形状漂移 fail-open（→[]=无繁忙会话）改失败关闭——
        # 桥 _handle_session_status docstring 声明的「异常→4xx/5xx→TS 门控
        # fail-closed」契约自此兑现（KernelShapeError 继承 KernelConnectionError）。
        raise KernelShapeError(f"GET /session/status 响应体形状漂移（应对象表）: {type(body).__name__}")
    return [
        sid
        for sid, info in body.items()
        # 保留语义（设计性判定②）：条目级畸形跳过（test_u0.py:581-606 钉定）
        if isinstance(info, dict) and info.get("type") != "idle"
    ]


async def spawn_subagent(config: AgentConfig) -> AgentHandle:
    """经核 Task 机制拉起带治理配置的 subagent（⚠️ 非 CLI/终端 spawn——CLI 为已知歧路）。

    核内 task 工具内部即"创建子 session + 下发 prompt"（opencode 源码锚点
    opencode/packages/opencode/src/tool/task.ts），U0 经 HTTP 复现同一模式：
    `POST /session`（CreateInput 支持 agent/model；agent = AgentConfig.id）。
    permissions/tools 由核内对应 agent 配置承载，HTTP 面无法注入——
    AgentConfig 中它们是配置引用。

    Args:
        config: AgentConfig，id 必填（核内 agent 配置 ID，如 homura/geass/gn004）。

    Raises:
        ValueError: config 缺少 id。
        SubagentSpawnError: 拉起失败（网络错误、核返回非 2xx 或缺 session id）。
        KernelTimeoutError: 拉起超时。
    """
    agent_id = config.get("id")
    if not agent_id:
        raise ValueError("AgentConfig.id 不能为空（核内 agent 配置引用）")

    payload: dict[str, Any] = {"agent": agent_id}
    model = config.get("model")
    if isinstance(model, str) and model:
        payload["model"] = {"id": model}
    elif isinstance(model, dict) and model:
        payload["model"] = model
    parent_id = config.get("parentID")
    if isinstance(parent_id, str) and parent_id:
        payload["parentID"] = parent_id

    body = await _request_json(
        "POST",
        "/session",
        json_payload=payload,
        network_error_factory=SubagentSpawnError,
        http_error_factory=SubagentSpawnError,
    )
    # 新 API 确定裸对象；兼容旧 {data} 包裹容错
    data = (body or {}).get("data") if isinstance(body, dict) else None
    if not isinstance(data, dict):
        data = body or {}
    session_id = data.get("id")
    if not session_id:
        raise SubagentSpawnError("核返回的 session 数据缺少 id，无法构成 AgentHandle")

    return AgentHandle(agent_id=agent_id, session_id=session_id, status="running")


# ---- SSE 订阅与断连重连 ---------------------------------------------------------


class _StreamTerminated(Exception):
    """SSE 流终止（EOF 或网络错误），触发指数退避重连。"""


@dataclass
class EventStreamHandle:
    """核 SSE 订阅句柄：由 connect_event_stream 建立。

    response 已含核 200 响应头（= 核订阅就绪）。桥接侧"就绪屏障"载体：
    先建立本句柄，再向客户端回 200——客户端收到 200 即代表事件通路就绪，
    随后发送的 prompt 不会因订阅未就绪而丢失事件（SSE 实时流不重放）。

    client 为共享客户端（_get_shared_client），aclose 只归还连接，不关闭 client。
    """

    response: httpx.Response

    async def aiter(self) -> AsyncIterator[Event]:
        """迭代核事件（轻量 SSE 帧解析，与 subscribe_events 同构）。"""
        async for event in _iter_sse_events(self.response):
            yield event

    async def aclose(self) -> None:
        """归还 SSE 连接（幂等安全）。"""
        await self.response.aclose()


def _sse_pool_timeout_error(exc: BaseException, *, after_reanchor: bool = False) -> KernelTimeoutError:
    """构造 SSE「连接池等待超时」异常（W8 ③，2026-10-08；变更档 20261008_模块0_桥SSE池缺陷修复.md）。

    语义修正：池满/连接未归还导致新订阅在池上排队超时（httpx.PoolTimeout），
    不是「核连接/首帧超时」——W1 实证同刻核首帧 0.018s 而被误报。error_code
    机器可读（SSE_POOL_TIMEOUT），经桥接错误体 error.code 透出。
    """
    err = KernelTimeoutError(
        ("SSE 重锚后连接池等待超时" if after_reanchor else "SSE 连接池等待超时")
        + f"（SSE 池满/连接未归还，非核首帧）: {exc}"
    )
    err.error_code = "SSE_POOL_TIMEOUT"  # type: ignore[attr-defined]
    return err


def _sse_connect_timeout_error(message: str) -> KernelTimeoutError:
    """构造 SSE 连接/首帧超时异常（W8 ③：带机器可读错误码 SSE_CONNECT_TIMEOUT）。"""
    err = KernelTimeoutError(message)
    err.error_code = "SSE_CONNECT_TIMEOUT"  # type: ignore[attr-defined]
    return err


async def connect_event_stream() -> EventStreamHandle:
    """建立核 SSE 订阅连接并等待响应头（= 核订阅就绪）。

    对应 HTTP 路径：GET /event（源码锚点：groups/event.ts，experimental HttpApi
    实例事件流；事件 {id, type, properties}——U0 归一为旧形状 {id, type, data} 后产出）。
    核 /event 响应头存在固定延迟（实测约 2s，实验见
    .trae/documents/20260811_Cherry_SSE订阅时序修复.md），因此"连接建立完成"
    必须作为"事件通路就绪"的显式信号：调用方应在本函数返回后再让对端发送
    prompt，避免核事件在订阅建立前产生而全部丢失。

    Raises:
        KernelTimeoutError: 连接/首帧超时（不重连，契约不变）；``error_code`` 区分
            ``SSE_POOL_TIMEOUT``（池满排队超时，非核首帧）/ ``SSE_CONNECT_TIMEOUT``（连接/首帧）。
        KernelConnectionError: 核不可达或连接失败。
    """
    # D1：SSE 长连接走**独立连接池**（KERNEL_SSE_LIMITS），不挤占普通请求池。
    client = _get_shared_client(SSE_TIMEOUT, KERNEL_SSE_LIMITS)
    request = client.build_request("GET", "/event")

    try:
        response = await client.send(request, stream=True)
    except httpx.PoolTimeout as exc:
        # W8 ③：池等待超时独立分支（须早于 TimeoutException——PoolTimeout 是其子类）
        raise _sse_pool_timeout_error(exc) from exc
    except httpx.TimeoutException as exc:
        raise _sse_connect_timeout_error(f"SSE 连接/首帧超时: {exc}") from exc
    except httpx.HTTPError as exc:
        new_base = await reanchor_kernel_base(f"SSE 建连失败: {type(exc).__name__}")
        if new_base is None:
            raise KernelConnectionError(f"SSE 连接失败: {exc}") from exc
        client = _get_shared_client(SSE_TIMEOUT, KERNEL_SSE_LIMITS)  # 新锚新 client
        request = client.build_request("GET", "/event")
        try:
            response = await client.send(request, stream=True)
        except httpx.PoolTimeout as exc_retry:
            raise _sse_pool_timeout_error(exc_retry, after_reanchor=True) from exc_retry
        except httpx.TimeoutException as exc_retry:
            raise _sse_connect_timeout_error(f"SSE 重锚后连接/首帧超时: {exc_retry}") from exc_retry
        except httpx.HTTPError as exc_retry:
            raise KernelConnectionError(f"SSE 连接失败（重锚 {new_base} 后仍败）: {exc_retry}") from exc_retry
    # T-11 修复（2026-08-27 时序故障注入测试族）：非 2xx 不得构造 handle——此前
    # 核 /event 404/500 照样返回 EventStreamHandle，桥接因此回 Cherry 200 假就绪
    # （对照 _request_json L282-284 有 >=400 检查）。失败关闭：读干错误体、归还
    # 连接、抛 KernelConnectionError（桥接映射 502；subscribe_events 侧经
    # _consume_event_stream 转为断连重试）。
    if response.status_code >= 400:
        body = (await response.aread()).decode("utf-8", "replace")[:500]
        await response.aclose()
        raise KernelConnectionError(f"核 /event 返回错误状态: HTTP {response.status_code} {body}")
    mark_kernel_channel_up()  # F21 Wave3 F1：SSE 建连成功 -> 通道 up
    return EventStreamHandle(response=response)


async def subscribe_events() -> AsyncIterator[Event]:
    """订阅核事件流（SSE）。

    对应 HTTP 路径：GET /event（源码锚点：groups/event.ts，experimental HttpApi）。
    断连（网络错误或流 EOF）后自动指数退避重连，最多 MAX_RECONNECT_ATTEMPTS
    次；重连后自动恢复事件订阅。连接/首帧/帧间超时直接抛 KernelTimeoutError。

    Yields:
        单个 opencode 事件 dict（旧形状：含 type / data 字段；新事件
        {id, type, properties} 已归一为 data=properties；server.heartbeat 已过滤）。

    Raises:
        KernelConnectionError: SSE 连接建立或断连重连失败。
        KernelTimeoutError: 连接或首帧超时。
    """
    retries = 0
    while True:
        try:
            async for event in _consume_event_stream():
                retries = 0  # 收到事件 = 连接健康，重置重试计数
                yield event
        except _StreamTerminated as exc:
            retries += 1
            if retries > MAX_RECONNECT_ATTEMPTS:
                raise KernelConnectionError(
                    f"SSE 订阅断连，重试 {MAX_RECONNECT_ATTEMPTS} 次后仍失败: {exc}"
                ) from exc
            delay = RECONNECT_BASE_DELAY * (2 ** (retries - 1))
            logger.info("[INFO] SSE 断连，%.2f 秒后第 %d/%d 次重连: %s", delay, retries, MAX_RECONNECT_ATTEMPTS, exc)
            await asyncio.sleep(delay)
        except KernelTimeoutError:
            raise  # 超时不重连，直接上抛（契约：KernelTimeoutError = 连接或首帧超时）
        except (GeneratorExit, asyncio.CancelledError):
            raise  # 消费者主动停止，退出不重连


async def _consume_event_stream() -> AsyncIterator[Event]:
    """建立一条 SSE 连接并逐帧产出事件；终止时抛 _StreamTerminated（EOF/网络错误）。"""
    try:
        handle = await connect_event_stream()
    except KernelTimeoutError:
        raise  # 超时不重连（契约不变）
    except KernelConnectionError as exc:
        raise _StreamTerminated(str(exc)) from exc  # 连接失败 -> 触发指数退避重连
    try:
        async for event in handle.aiter():
            yield event
    except httpx.TimeoutException as exc:
        raise KernelTimeoutError(f"SSE 帧读取超时: {exc}") from exc
    except httpx.HTTPError as exc:
        raise _StreamTerminated(f"SSE 流中断: {exc}") from exc
    finally:
        await handle.aclose()
    # 流自然结束（EOF）= 服务端断开，视同断连触发重连
    raise _StreamTerminated("SSE 流正常结束（EOF）")


async def _iter_sse_events(response: httpx.Response) -> AsyncIterator[Event]:
    """轻量 SSE 帧解析器：按空行分帧，聚合 data: 行，解析 JSON 事件。

    兼容 `\n\n` 与 `\r\n\r\n` 帧分隔；忽略注释行（:）与 event/id/retry 行；
    非 JSON 帧记日志并跳过（不 yield、不中断流）。每帧经 _normalize_event
    归一化后产出（properties → data；server.heartbeat 过滤不 yield）。
    """
    data_lines: list[str] = []
    # D10（2026-09-24）：per-stream called 去重集合——每条核订阅（= 每个 /api/event
    # 客户端，桥接多客户端扇出）独立去重；不用模块级全局（先到的流会抢发 called、
    # 后到的流被吞，订阅者间行为不确定，活测实证见 evidence/T75/d10_fix/）。
    stream_called_seen: set[str] = set()
    async for line in response.aiter_lines():
        if line == "":
            if data_lines:
                event = _decode_event("\n".join(data_lines))
                normalized = _normalize_event(event) if event is not None else None
                if normalized is not None:
                    for mapped in _map_v1_event(normalized, stream_called_seen):
                        yield mapped
                data_lines = []
        elif line.startswith("data:"):
            data_lines.append(line[len("data:"):].lstrip())
        # 其余行（注释/event:/id:/retry:）忽略
    if data_lines:
        event = _decode_event("\n".join(data_lines))
        normalized = _normalize_event(event) if event is not None else None
        if normalized is not None:
            for mapped in _map_v1_event(normalized, stream_called_seen):
                yield mapped


def _normalize_event(event: dict) -> Optional[Event]:
    """事件归一：新事件 `{id, type, properties}` -> 旧形状 `{**event, data: properties}`。

    返回 None 表示应跳过（server.heartbeat 是传输保活，不应伪装为业务活动）。
    server.connected / server.instance.disposed 保留透传；连接只由真实终态、EOF、
    连接错误或显式取消结束。

    已含 data 且无 properties 的事件（旧形状 / 测试直接 feed 的事件）原样放行，
    不得破坏。
    """
    if not isinstance(event, dict):
        return None
    if event.get("type") == "server.heartbeat":
        return None
    if "properties" in event:
        normalized: Event = {**event, "data": event.get("properties", {})}
        del normalized["properties"]
        return normalized
    return event


# ---- V1 事件 -> 旧事件模型语义映射（2026-08-15 补） ------------------------------
# 新 API `/session/...` experimental HttpApi 发出 V1 事件模型（session.updated /
# message.updated / message.part.updated / message.part.delta / session.status /
# session.idle / permission.asked / question.asked），与 Cherry TS 消费的旧事件模型
# （session.next.text.delta / session.next.step.ended / permission.v2.asked /
# question.v2.asked）在类型命名与载荷结构上均不同。此前迁移只做 properties→data
# 浅归一，未做类型语义映射，导致 TS 收不到回合终态（session.next.step.ended）与
# 控制事件（permission.v2.asked），前端卡死。本映射在 U0 内完成 V1→旧事件翻译，
# 桥接对外形状不变（TS 零改动）。
#
# 关键难点：message.part.delta 只带 partID（无 part.type），须靠此前
# message.part.updated 建立的 partID→part.type 状态关联，区分 text/reasoning delta。

# partID -> part.type（V1 message.part.delta 关联用；有界：part 生命周期内记录，
# 量级为每会话数十条，长期运行累积可接受，暂不主动清理）
_part_type_by_id: dict[str, str] = {}

# D10（2026-09-24）：已发非空 input called 的 callID 集合——核 bash 执行期间对同
# callID 发多个 running part.updated（output 增量），cherry dedup 按事件 id（各异），
# 不去重将产多条重复开始帧；success/failed 收口时 discard 释放（同 _part_type_by_id
# 模块级生命周期）。
_called_with_input: set[str] = set()


def _mk_mapped_event(etype: str, data: dict, src: Event) -> Event:
    """构造旧事件模型事件 {id, type, data}（id 沿用源事件 id，仅事件内容语义映射）。"""
    return {"id": src.get("id"), "type": etype, "data": data}


def _map_permission_asked(event: Event, data: dict) -> list[Event]:
    """V1 permission.asked -> 旧 permission.v2.asked。

    V1 字段 permission/patterns/always/tool -> 旧字段 action/resources/save/source。
    Cherry TS 的 A3 判定只消费 action/resources，其余透传以保形状完整。
    """
    tool = data.get("tool")
    source = None
    if isinstance(tool, dict):
        source = {
            "type": "tool",
            "messageID": tool.get("messageID"),
            "callID": tool.get("callID"),
        }
    out: dict[str, Any] = {
        "id": data.get("id"),
        "sessionID": data.get("sessionID"),
        "action": data.get("permission"),
        "resources": data.get("patterns") if isinstance(data.get("patterns"), list) else [],
        "save": data.get("always") if isinstance(data.get("always"), list) else [],
    }
    if isinstance(data.get("metadata"), dict):
        out["metadata"] = data["metadata"]
    if source is not None:
        out["source"] = source
    return [_mk_mapped_event("permission.v2.asked", out, event)]


def _map_question_asked(event: Event, data: dict) -> list[Event]:
    """V1 question.asked -> 旧 question.v2.asked（仅类型名不同，载荷透传）。"""
    out: dict[str, Any] = {
        "id": data.get("id"),
        "sessionID": data.get("sessionID"),
        "questions": data.get("questions") if isinstance(data.get("questions"), list) else [],
    }
    if isinstance(data.get("tool"), dict):
        out["tool"] = data["tool"]
    return [_mk_mapped_event("question.v2.asked", out, event)]


def _map_text_part(event: Event, part: dict, session_id: Any, part_id: Any) -> list[Event]:
    """V1 text part -> session.next.text.started/ended（有无 time.end 区分）。

    T9-B.3（add-only）：补 messageID 透传（B-1 压扁点——核 part 载荷 schema
    required 在场，原「查得但未写入」；既有字段一律不动）。
    """
    time = part.get("time")
    text = part.get("text")
    message_id = part.get("messageID")
    if isinstance(time, dict) and "end" in time:
        return [
            _mk_mapped_event(
                "session.next.text.ended",
                {"sessionID": session_id, "textID": part_id, "text": text or "", "messageID": message_id},
                event,
            )
        ]
    return [
        _mk_mapped_event(
            "session.next.text.started",
            {"sessionID": session_id, "textID": part_id, "messageID": message_id},
            event,
        )
    ]


def _map_reasoning_part(event: Event, part: dict, session_id: Any, part_id: Any) -> list[Event]:
    """V1 reasoning part -> session.next.reasoning.started/ended（有无 time.end 区分）。

    T9-B.3（add-only）：补 messageID 透传（B-1 压扁点；既有字段一律不动）。
    """
    time = part.get("time")
    text = part.get("text")
    message_id = part.get("messageID")
    if isinstance(time, dict) and "end" in time:
        return [
            _mk_mapped_event(
                "session.next.reasoning.ended",
                {"sessionID": session_id, "reasoningID": part_id, "text": text or "", "messageID": message_id},
                event,
            )
        ]
    return [
        _mk_mapped_event(
            "session.next.reasoning.started",
            {"sessionID": session_id, "reasoningID": part_id, "messageID": message_id},
            event,
        )
    ]


def _map_tool_part(event: Event, part: dict, session_id: Any, called_seen: Optional[set] = None) -> list[Event]:
    """V1 tool part（state 状态机）-> session.next.tool.called/success/failed。

    state.status=pending -> tool.called；completed -> tool.success；error -> tool.failed；
    running -> tool.called（D10 修复，2026-09-24；同 callID 只发首次非空 input，
    后续 running 更新不重发——防面板重复开始帧）。

    called_seen：D10 去重集合。None = 用模块级默认（单测/直调面）；SSE 流式
    路径必须传 per-stream 实例（每条核订阅一个）——桥接是多客户端扇出（每个
    /api/event 客户端独立连核），全局集合会让先到的流抢发 called、后到的流
    被吞（订阅者间行为不确定，2026-09-24 活测实证）。
    """
    seen: set = called_seen if called_seen is not None else _called_with_input
    state = part.get("state")
    if not isinstance(state, dict):
        return []
    status = state.get("status")
    call_id = part.get("callID")
    # T9-B.3（add-only）：base 补 partID（核 part.id，与 callID 并存——B-12 双源
    # 消解原料：实时侧 part.id 与历史侧 callID 同帧在场，归一化由 L1 单点裁决）
    # 与 messageID（B-1 压扁点；既有字段一律不动）。
    base: dict[str, Any] = {
        "sessionID": session_id,
        "callID": call_id,
        "partID": part.get("id"),
        "messageID": part.get("messageID"),
    }
    if status == "pending":
        base["tool"] = part.get("tool")
        base["input"] = state.get("input") if isinstance(state.get("input"), dict) else {}
        return [_mk_mapped_event("session.next.tool.called", base, event)]
    if status == "running":
        # D10 修复（2026-09-24）：running 态转发 called——复刻 opencode TUI 消费模式
        # （tui/routes/session/index.tsx Shell 组件 running 态渲染 state.input.command）。
        # 核 pending 态 input 设计性为空（参数流式生成期，TUI 仅显示 "Writing
        # command..." 占位），真实入参首个在场时刻 = running 态 part（核 SSE 实测
        # db6c_verdict3_native.json 行10-12）；桥接原先忽略 running → 唯一携带真实
        # 入参的事件被丢弃 → 面板开始帧（$ cmd 回显）全灭。cherry 侧 called 分支
        # 空命令静默丢弃，pending 空 called 无害。去重：核在 bash 执行期间会对同
        # callID 发多个 running part.updated（output 增量），cherry dedup 按事件 id
        # （各异）→ 不去重将产多条重复开始帧——故同 callID 仅发首次非空 input。
        input_val = state.get("input") if isinstance(state.get("input"), dict) else {}
        if not input_val:
            return []
        if call_id:
            if call_id in seen:
                return []
            seen.add(call_id)
        base["tool"] = part.get("tool")
        base["input"] = input_val
        return [_mk_mapped_event("session.next.tool.called", base, event)]
    if status == "completed":
        # D-B6-C 修复（2026-09-24）：补 tool+input——cherry 侧 TraceAggregator 依赖
        # data.tool 解析 kind、data.input.command/filePath 产帧；缺失=聚合器入口丢弃
        # （面板 bash/edit/write terminal+trace 帧全灭）。载荷 add-only。
        if call_id:
            seen.discard(call_id)  # D10：收口释放 called 去重记忆
        base["tool"] = part.get("tool")
        base["input"] = state.get("input") if isinstance(state.get("input"), dict) else {}
        base["result"] = state.get("output")
        return [_mk_mapped_event("session.next.tool.success", base, event)]
    if status == "error":
        if call_id:
            seen.discard(call_id)  # D10：收口释放 called 去重记忆
        base["tool"] = part.get("tool")
        base["input"] = state.get("input") if isinstance(state.get("input"), dict) else {}
        base["error"] = state.get("error")
        return [_mk_mapped_event("session.next.tool.failed", base, event)]
    return []


def _map_part_updated(event: Event, data: dict, called_seen: Optional[set] = None) -> list[Event]:
    """V1 message.part.updated -> 旧 text/reasoning/tool/step 事件。"""
    part = data.get("part")
    if not isinstance(part, dict):
        return []
    part_type = part.get("type")
    part_id = part.get("id")
    session_id = data.get("sessionID")

    # 记录 partID->part.type，供后续 message.part.delta 关联
    if part_id and part_type:
        _part_type_by_id[part_id] = part_type

    if part_type == "text":
        return _map_text_part(event, part, session_id, part_id)
    if part_type == "reasoning":
        return _map_reasoning_part(event, part, session_id, part_id)
    if part_type == "tool":
        return _map_tool_part(event, part, session_id, called_seen)
    if part_type == "step-finish":
        return [
            _mk_mapped_event(
                "session.next.step.ended",
                {
                    "sessionID": session_id,
                    "finish": part.get("reason"),
                    "tokens": part.get("tokens"),
                    "cost": part.get("cost"),
                    # T9-B.3（add-only）：补 partID + messageID（B-1 压扁点）
                    "partID": part_id,
                    "messageID": part.get("messageID"),
                },
                event,
            )
        ]
    if part_type == "step-start":
        return [
            _mk_mapped_event(
                "session.next.step.started",
                {
                    "sessionID": session_id,
                    "snapshot": part.get("snapshot"),
                    # T9-B.3（add-only）：补 partID + messageID（B-1 压扁点）
                    "partID": part_id,
                    "messageID": part.get("messageID"),
                },
                event,
            )
        ]
    return []


def _map_part_delta(event: Event, data: dict) -> list[Event]:
    """V1 message.part.delta -> session.next.text/reasoning.delta（partID 关联 part.type）。"""
    part_id = data.get("partID")
    field = data.get("field")
    delta = data.get("delta")
    session_id = data.get("sessionID")
    part_type = _part_type_by_id.get(part_id)
    # T9-B.3（add-only）：补 messageID + partID 透传（B-2 压扁点——V1 delta 载荷
    # 两者皆 schema required 在场，openapi.json:35456；既有字段一律不动）。
    message_id = data.get("messageID")
    if field == "text" and part_type == "text":
        return [
            _mk_mapped_event(
                "session.next.text.delta",
                {"sessionID": session_id, "delta": delta, "messageID": message_id, "partID": part_id},
                event,
            )
        ]
    if field == "text" and part_type == "reasoning":
        return [
            _mk_mapped_event(
                "session.next.reasoning.delta",
                {"sessionID": session_id, "delta": delta, "messageID": message_id, "partID": part_id},
                event,
            )
        ]
    return []


def _map_v1_event(event: Event, called_seen: Optional[set] = None) -> list[Event]:
    """把归一化后的 V1 事件映射为旧事件模型事件列表（0/1/多个）。

    输入为 _normalize_event 产物（{id, type, data}，data = 原 properties）。仅对
    明确的 V1 事件类型（permission.asked/question.asked/session.idle/session.status/
    message.part.updated/message.part.delta）做语义映射；其余事件（旧 session.next.* /
    subagent-* / *.v2.asked / server.* 等）原样透传，TS 侧按其 TYPE_MAPPERS /
    CONTROL_EVENT_TYPES 自行消费或忽略。

    called_seen：D10 per-stream called 去重集合（SSE 流路径传入；默认 None 用
    模块级，供单测/直调面）。
    """
    etype = event.get("type")
    data = event.get("data") if isinstance(event.get("data"), dict) else {}

    if etype == "permission.asked":
        return _map_permission_asked(event, data)
    if etype == "question.asked":
        return _map_question_asked(event, data)
    if etype == "session.idle":
        # deprecated 的 session.idle 是回合终态信号；映射为旧 session.status(idle)
        # 命中 TS isTurnComplete 兼容回退分支。
        return [
            _mk_mapped_event(
                "session.status",
                {"sessionID": data.get("sessionID"), "status": "idle"},
                event,
            )
        ]
    if etype == "session.status":
        status = data.get("status")
        status_type = status.get("type") if isinstance(status, dict) else status
        return [
            _mk_mapped_event(
                "session.status",
                {"sessionID": data.get("sessionID"), "status": status_type},
                event,
            )
        ]
    if etype == "message.part.updated":
        return _map_part_updated(event, data, called_seen)
    if etype == "message.part.delta":
        return _map_part_delta(event, data)
    return [event]


def _decode_event(payload: str) -> Optional[Event]:
    """解析单帧 JSON 为事件 dict；非 JSON 时记录警告并返回 None（跳过该帧）。"""
    try:
        data = json.loads(payload)
    except ValueError:
        logger.warning("[WARN] SSE 帧非 JSON，已跳过: %s", payload[:200])
        return None
    if isinstance(data, dict):
        return data
    logger.warning("[WARN] SSE 帧非 JSON 对象，已跳过: %s", payload[:200])
    return None

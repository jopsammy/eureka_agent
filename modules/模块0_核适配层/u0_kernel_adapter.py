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
    # 注（2026-12-08）：prokaryon 后端 question reply/reject 改投 session-scoped
    # POST /session/:sid/question/:rid/{reply,reject}——registry 在 shard 子进程内，需 router 按 session 转发。
    POST /session/:sessionID/abort                 -> session.abort（{success, affectedSessionIds, ...}；f39 W1-B2）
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
import copy
import json
import logging
import os
import sys
import time
import urllib.request
from dataclasses import dataclass
from typing import Any, AsyncIterator, Callable, Literal, Optional, TypedDict
from urllib.parse import urlsplit

import httpx

from .exceptions import (
    KernelConnectionError,
    KernelTimeoutError,
    PermissionReplyError,
    QuestionReplyError,
    SubagentSpawnError,
)
from . import u0_capacity_params as _capacity  # W10-2 桥容量参数单点定义（env 前缀统一）
try:  # 包导入（`python -m 模块0_核适配层.x`）
    from . import guardian_config as _gc
except ImportError:  # 直接脚本 / 测试把模块目录加入 sys.path
    import guardian_config as _gc

logger = logging.getLogger("u0.kernel")

# 模块17 公开契约消费（anyaforger_api.pyi 1.0.0；经 anyaforger_public 公开入口，不 import 私有实现）。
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
except Exception as _anya_import_exc:  # pragma: no cover - 安全退化（缺模块17不阻断模块0导入）
    AnyAForgerProvider = Any  # type: ignore[misc,assignment]
    _m17_build_envelope = None
    _m17_canonical_axes = None
    create_provider = None
    _m17_map_transport_health = None
    _ANYA_PUBLIC_IMPORT_ERROR = f"{type(_anya_import_exc).__name__}: {_anya_import_exc}"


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
    # 2026-12-10（P1 投影鲁棒性地基，add-only）：核 per-aggregate 消息 seq（history
    # 版本源原料）。仅当核来源携带 int seq 时透传；缺失不伪造（legacy 无此字段）。
    seq: int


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
    metadata: dict[str, Any]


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


# ---- D15（f36 W8）：核地址消费方单源解析（lease 唯一权威 + canonical 单次探测） ----
# 依据：.trae/specs/f36-kernel-independence/ledger/D15_canonical_lease_ports.md §2.4 / §2.7。
# 消费方**永不扫描、永不自行计算端口**：lease（健康校验）→ canonical 4096 仅一次 → absent。
# runtime_ports.json 仅作 lease 的只读投影，不得反向成为寻址依据。
_MODULE_DIR = os.path.dirname(os.path.abspath(__file__))
CANONICAL_KERNEL_PORT: int = 4096
_USER_DATA_DIR = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
DEFAULT_KERNEL_LEASE_PATH: str = (
    os.path.join(os.path.abspath(os.path.expanduser(_USER_DATA_DIR)),
                 "kernel", "kernel_instance.json")
    if _USER_DATA_DIR else os.path.join(_MODULE_DIR, "data", "logs", "kernel_instance.json")
)
KERNEL_LEASE_KIND: str = "kernel_lease"

# ---- F701 / R13.5 P2（2026-11-13）：显式 kernel backend（opencode | prokaryon） ------
# 依据：test_reports/f34/r13_5/decision.md §3（R14 最小接线清单 3/4/8）——
# 「显式 kernel backend/base URL 配置 + flag 读回；lease 解析不得被 hard canonical 4096 压住」。
#
# 语义：
# - backend=opencode（缺省）：**逐字保持**既有 D15 行为（lease 健康 → 显式 env 活口 →
#   canonical 4096 单次探测 → absent）。
# - backend=prokaryon：`EUREKA_KERNEL_BASE_URL` **必填**；**禁止** lease / canonical 4096
#   回落（即使 lease 存在且 4096 健康）；base 不健康（GET /api/health 非 2xx）⇒
#   backend_state="down"，一切核调用 fail-closed（抛 KernelConnectionError），
#   **绝不静默改用 4096**。
KERNEL_BACKENDS: tuple[str, ...] = ("opencode", "prokaryon")
DEFAULT_KERNEL_BACKEND: str = "opencode"

# 健康缓存窗口（healthz / readback 高频读取不得每次同步探测）。
# 标定：本值只决定「观测面多久刷新一次」，不参与通过/失败判据；缺省 5s（本地探测 ~ms 级，
# 留足冗余避免 healthz 轮询放大探测压力）。env 可覆盖。
_BACKEND_HEALTH_TTL_S: float = _env_float("EUREKA_KERNEL_BACKEND_HEALTH_TTL_S", "5.0")
# 2026-11-20：核 /api/health 实测 ≈2.03s，1.5s 必超时 → 5.0s（见 .trae/documents/20261120_模块0_核健康检查延迟与桥探针失配.md）
_BACKEND_HEALTH_PROBE_TIMEOUT_S: float = _env_float("EUREKA_KERNEL_BACKEND_PROBE_TIMEOUT_S", "5.0")

# A_main_kernel（独立于 F34 `A_main`）确认窗口：abort 之后的**有界**空闲确认上限。
# 标定：缺省 5000ms 为保守上限（仅上界，不参与判绿）；env 可覆盖；非 sleep 撞概率——
# 以既有 busy 谓词（GET /session/status）轮询 + 单调时钟 deadline 早停。
A_MAIN_KERNEL_CONFIRM_TIMEOUT_S: float = _env_float("U0_A_MAIN_KERNEL_CONFIRM_TIMEOUT_S", "5.0")
A_MAIN_KERNEL_POLL_INTERVAL_S: float = _env_float("U0_A_MAIN_KERNEL_POLL_INTERVAL_S", "0.05")

# strict backend 健康缓存：baseUrl -> {"ok": bool, "checkedAtMs": int}
_BACKEND_HEALTH: dict = {}
# F37 W1-C6：backend 身份探测缓存（add-only 观测面）：baseUrl -> {identified, endpoint,
# probe_error, checkedAtMs}。TTL 与健康缓存同源，避免 healthz 轮询放大探测。
_BACKEND_IDENTITY: dict = {}
# R6（wave-3，2026-12-10）：核激活/版本握手缓存（add-only 观测面）：
# baseUrl -> {contract_version, build, checkedAtMs}。仅在**既有有界探测**（已读 body）
# 中顺带填充，绝不新增同步网络探测（N1/R-2）。
_BACKEND_HANDSHAKE: dict = {}
# opencode 初始解析来源（"lease" / "canonical" / "absent"）；重锚不改写（读回主看初锚）
_KERNEL_BASE_SOURCE: str = "absent"


def kernel_backend() -> str:
    """解析 `EUREKA_KERNEL_BACKEND`（缺省 `opencode`；未知值按缺省处理，不静默切 strict）。"""
    raw = (os.environ.get("EUREKA_KERNEL_BACKEND") or "").strip().lower()
    return raw if raw in KERNEL_BACKENDS else DEFAULT_KERNEL_BACKEND


def _is_strict_backend() -> bool:
    """strict backend = prokaryon（唯一 base 源 = 显式 env；无 lease/canonical 回落）。"""
    return kernel_backend() == "prokaryon"


def _strict_base_url() -> str:
    """strict backend 的唯一核地址源（显式 `EUREKA_KERNEL_BASE_URL`；空串 = 未配置）。"""
    explicit = (os.environ.get("EUREKA_KERNEL_BASE_URL") or "").strip()
    return explicit.rstrip("/")


def default_kernel_model_config() -> Optional[str]:
    """`EUREKA_KERNEL_DEFAULT_MODEL` 原始配置值（未配置/空白 → None；不校验格式）。"""
    raw = (os.environ.get("EUREKA_KERNEL_DEFAULT_MODEL") or "").strip()
    return raw or None


def _default_kernel_model() -> Optional[dict]:
    """解析 `EUREKA_KERNEL_DEFAULT_MODEL`（格式 `provider:model_id`）为 prokaryon model 载荷。

    F701 R13.5 P2（2026-11-13）：prokaryon 原生要求 `model={provider, model_id}`
    （session/execution.py create_session），而 cherry `createKernelSession` 未传 model
    （dev-51 实测 400 "model 缺失（必填）"）。本默认仅用于 prokaryon 缺失/空 model 时注入。
    未配置/格式非法（无冒号、任一为空）→ None（**不伪造默认**，保留 400 透传）。
    """
    raw = default_kernel_model_config()
    if not raw or ":" not in raw:
        return None
    provider, _, model_id = raw.partition(":")
    provider, model_id = provider.strip(), model_id.strip()
    if not provider or not model_id:
        return None
    return {"provider": provider, "model_id": model_id}


def _parse_str_model(raw: str) -> Optional[dict]:
    """把 `provider/model`（ConfigV1 风格）或 `provider:model_id` 解析为 prokaryon model 载荷。

    f45 P3（spawn 修复）：prokaryon `POST /session` 要求 `model={provider, model_id}`，
    而治理 spawn 传入的 str model 旧实现被映射成 `{"id": model}` ⇒ 400。
    无分隔符 / 任一段为空 → None（不伪造 provider，由调用方决定是否回落默认）。
    """
    text = (raw or "").strip()
    if not text:
        return None
    sep = ":" if ":" in text else ("/" if "/" in text else "")
    if not sep:
        return None
    provider, _, model_id = text.partition(sep)
    provider, model_id = provider.strip(), model_id.strip()
    if not provider or not model_id:
        return None
    return {"provider": provider, "model_id": model_id}


def _port_from_base_url(base: str) -> Optional[int]:
    try:
        port = int(str(base).rstrip("/").rsplit(":", 1)[-1])
    except (TypeError, ValueError):
        return None
    return port if port > 0 else None


def _active_base_url() -> str:
    """当前生效核 base：strict = 显式 env（动态）；opencode = 启动锚/重锚后的全局值。"""
    if _is_strict_backend():
        return _strict_base_url()
    return KERNEL_BASE_URL


def _health_cached(base: str) -> Optional[bool]:
    """读健康缓存（TTL 内有效）；None = 未探测/已过期。"""
    entry = _BACKEND_HEALTH.get(base) if base else None
    if not isinstance(entry, dict):
        return None
    age_ms = int(_time_mod.time() * 1000) - int(entry.get("checkedAtMs") or 0)
    if age_ms < 0 or age_ms > _BACKEND_HEALTH_TTL_S * 1000:
        return None
    return bool(entry.get("ok"))


def _set_backend_health(base: str, ok: bool) -> None:
    if not base:
        return
    _BACKEND_HEALTH[base] = {"ok": bool(ok), "checkedAtMs": int(_time_mod.time() * 1000)}


def _set_backend_handshake(base: str, body: Any) -> None:
    """缓存核 healthz 报告的激活握手（add-only；仅在已读 body 的既有探测中调用）。"""
    if not base or not isinstance(body, dict):
        return
    contract_version = body.get("contract_version")
    build = body.get("build")
    contracts = body.get("contracts")
    if contract_version is None and not isinstance(build, dict):
        return
    _BACKEND_HANDSHAKE[base] = {
        "contract_version": contract_version if isinstance(contract_version, str) else None,
        "contracts": dict(contracts) if isinstance(contracts, dict) else None,
        "build": dict(build) if isinstance(build, dict) else None,
        "checkedAtMs": int(_time_mod.time() * 1000),
    }


def kernel_handshake_cached(base: Optional[str] = None) -> Optional[dict]:
    """读核激活握手缓存（纯缓存、绝不联网）；缺失/过期 ⇒ None（诚实，不伪造）。"""
    resolved = (base or _active_base_url() or "").rstrip("/")
    entry = _BACKEND_HANDSHAKE.get(resolved) if resolved else None
    if not isinstance(entry, dict):
        return None
    age_ms = int(_time_mod.time() * 1000) - int(entry.get("checkedAtMs") or 0)
    if age_ms < 0 or age_ms > _BACKEND_HEALTH_TTL_S * 1000:
        return None
    return {
        "contract_version": entry.get("contract_version"),
        "contracts": entry.get("contracts"),
        "build": entry.get("build"),
        "checkedAtMs": entry.get("checkedAtMs"),
    }


def _sync_base_health_ok(base: str, timeout_s: Optional[float] = None) -> bool:
    """同步探测 `<base>/api/health` 2xx（strict backend 健康判据，P1 在 prokaryon 侧补该端点）。"""
    base = (base or "").rstrip("/")
    if not base:
        return False
    try:
        with urllib.request.urlopen(
                f"{base}/api/health",
                timeout=_BACKEND_HEALTH_PROBE_TIMEOUT_S if timeout_s is None else timeout_s) as resp:
            ok = 200 <= getattr(resp, "status", 0) < 300
            if ok:
                # R6：顺带从已读响应体缓存核激活握手（不新增请求）。
                try:
                    raw = resp.read()
                    _set_backend_handshake(base, json.loads(raw.decode("utf-8", "replace")) if raw else None)
                except Exception:  # noqa: BLE001 —— 握手观测失败不影响健康判定
                    pass
            return ok
    except Exception:  # noqa: BLE001 —— 探测失败 = 非活核（不伪造）
        return False


def _explicit_backend_env() -> bool:
    """`EUREKA_KERNEL_BACKEND` 是否**显式设置**（非空即算；值合法性由 `kernel_backend()` 判定）。"""
    return bool((os.environ.get("EUREKA_KERNEL_BACKEND") or "").strip())


def _identity_is_prokaryon(body: Any) -> bool:
    """判断健康响应体是否带 prokaryon 身份标识（`role` / `instance` / `service` 任一）。

    F37 W1-C6：仅做**观测**——大小写不敏感子串判定；非 dict / 字段缺失 ⇒ False。
    字段非字符串（如 `instance` 为对象）时按其 JSON 文本判定，不做结构假设。
    """
    if not isinstance(body, dict):
        return False
    for key in ("role", "instance", "service"):
        value = body.get(key)
        if value is None:
            continue
        if isinstance(value, str):
            text = value
        else:
            try:
                text = json.dumps(value, ensure_ascii=False)
            except (TypeError, ValueError):
                text = str(value)
        if "prokaryon" in text.lower():
            return True
    return False


def _identity_cached(base: str) -> Optional[dict]:
    """读身份探测缓存（TTL 内有效）；None = 未探测/已过期。"""
    entry = _BACKEND_IDENTITY.get(base) if base else None
    if not isinstance(entry, dict):
        return None
    age_ms = int(_time_mod.time() * 1000) - int(entry.get("checkedAtMs") or 0)
    if age_ms < 0 or age_ms > _BACKEND_HEALTH_TTL_S * 1000:
        return None
    return entry


def _probe_backend_identity(base: str, *, refresh: bool = False) -> dict:
    """有界身份探测：`GET <base>/healthz` → `/api/health`（同步、复用现成探活超时）。

    Returns:
        {"identified": bool, "endpoint": str|None, "probe_error": str|None}
        有界：最多 2 次请求、每次 `_BACKEND_HEALTH_PROBE_TIMEOUT_S`；异常一律不外抛。
    `probe_error` 仅在**未收到任何 2xx 响应**时设置（探测成功但非 prokaryon ⇒ None）。
    """
    base = (base or "").rstrip("/")
    if not base:
        return {"identified": False, "endpoint": None, "probe_error": None}
    if not refresh:
        cached = _identity_cached(base)
        if cached is not None:
            return cached
    identified = False
    endpoint: Optional[str] = None
    saw_response = False
    last_error: Optional[str] = None
    for suffix in ("/healthz", "/api/health"):
        try:
            with urllib.request.urlopen(
                    f"{base}{suffix}", timeout=_BACKEND_HEALTH_PROBE_TIMEOUT_S) as resp:
                status = getattr(resp, "status", 0)
                if not (200 <= status < 300):
                    last_error = f"{suffix} HTTP {status}"
                    continue
                raw = resp.read()
            saw_response = True
            body = json.loads(raw.decode("utf-8", "replace")) if raw else None
            _set_backend_handshake(base, body)  # R6：顺带缓存激活握手（已读 body，不新增请求）
        except Exception as exc:  # noqa: BLE001 —— 探测失败 = 不伪造（有界、不外抛）
            last_error = f"{suffix} {type(exc).__name__}: {exc}"
            continue
        if _identity_is_prokaryon(body):
            identified = True
            endpoint = suffix
            break
    result = {
        "identified": identified,
        "endpoint": endpoint,
        "probe_error": None if (saw_response or identified) else (last_error or "probe_failed"),
    }
    if result["probe_error"]:
        result["probe_error"] = str(result["probe_error"])[:200]
    _BACKEND_IDENTITY[base] = dict(result, checkedAtMs=int(_time_mod.time() * 1000))
    return result


def kernel_backend_info(refresh: bool = False, cached_only: bool = False) -> dict:
    """显式 backend 读回（add-only 观测面；bridge `/healthz` 以 `kernel_backend` 块暴露）。

    Returns:
        {backend, base_url, source, health, strict, state}
        - backend: "opencode" | "prokaryon"
        - base_url: 当前生效核 base（strict 缺配置时为空串）
        - source: "explicit"（strict 显式配置）/ "lease" / "canonical" / "absent"
          / "canonical_probe"（F37 W1-C6：env 未显式设置，探测发现 prokaryon 身份）
        - health: True/False（已知）/ None（尚未观测到 up/down）
        - strict: prokaryon = True（**仅由 EUREKA_KERNEL_BACKEND 决定**；探测不改 strict）
        - state: "up" | "down" | "unknown"（= 任务要求的 backend_state）
        - probe_error: 仅在身份探测失败/超时时出现（有界、不刷屏）
        refresh=True 时同步重探 health（只读；缺省走 TTL 缓存，避免 healthz 轮询放大探测）。

    R-2（2026-12-05，B1 healthz 绝不联网）：`cached_only=True` = **纯缓存读、绝不起网络**——
    不调 `_probe_backend_identity`（含其 `refresh=False` 且缓存过期时的同步探测）、
    不调 `_sync_health_ok` / `_sync_base_health_ok`（即使 `refresh=True` 也忽略）。
    - 身份：仅读 `_identity_cached(base)`（缓存有效且识别为 prokaryon 才标 canonical_probe）；
      缓存缺失/过期 ⇒ 保持 `kernel_backend()` 判定（默认 opencode）。
    - 健康：仅读 `_health_cached(base)`；缺失/过期 ⇒ `health=None`、`state="unknown"`
      （**不再**回退读 `KERNEL_CHANNEL_STATE`——避免把「通道被动观测」与「本次是否联网」混淆；
      通道活性仍由 healthz 顶层 `kernelChannel` 字段独立暴露）。
    `cached_only=False`（缺省）= 逐字旧行为。**刷新策略见下方「缓存过期刷新」注释。**

    缓存过期刷新（选择 b：接受 unknown 直到下一次非 healthz 路径刷新；不建后台定时器）：
    - 生产默认 prokaryon：`_BACKEND_HEALTH` 由每次 strict 核读 `_request_json` →
      `_ensure_strict_ready` 在 TTL（`_BACKEND_HEALTH_TTL_S`=5s）过期时经
      `_async_base_health_ok` 刷新 ⇒ `cached_only` 的 health 随真实流量更新，非永久 unknown。
    - opencode（`EUREKA_KERNEL_BACKEND` 未显式设置）：本函数无生产非 healthz 调用方；
      healthz 走 `cached_only` ⇒ 若从未被身份/健康路径写缓存则为 `unknown`（诚实），
      通道活性由 healthz 顶层 `kernelChannel`（真实请求维护）表达，不失明。
    选 (b) 而非 (a) 的理由：不引入新后台线程/定时器生命周期（避免无界/难收尾的观测装置，
    合 §4.16）；探测仍由真实请求路径有界驱动。

    F37 W1-C6（add-only）：`EUREKA_KERNEL_BACKEND` 未设置时，探测当前 base 的
    `/healthz`（缺省）/ `/api/health`，响应体 `role` / `instance` / `service` 任一
    含 `prokaryon`（大小写不敏感）⇒ `backend="prokaryon"`、`strict=False`、
    `source="canonical_probe"`。探测失败/超时/非 prokaryon ⇒ 保持既有语义；
    失败时附 `probe_error`。**不得**因探测置 strict 或改变 fail-closed 分支。
    """
    backend = kernel_backend()
    probe_error: Optional[str] = None
    if backend == "prokaryon":
        base = _strict_base_url()
        source = "explicit" if base else "absent"
        health: Optional[bool] = _health_cached(base) if base else False
        if refresh and not cached_only:
            if base:
                health = _sync_base_health_ok(base)
                _set_backend_health(base, bool(health))
                if health:
                    mark_kernel_channel_up()
                else:
                    _channel_state("down", base)
            else:
                # strict 无 base 配置 = 确证不可用（与 _ensure_strict_ready 一致）；
                # 不得残留旧 up。cached_only 读路径绝不写 channel（不伪造 checkedAtMs）。
                health = False
                _channel_state("down")
    else:
        base = KERNEL_BASE_URL
        source = _KERNEL_BASE_SOURCE
        if cached_only:
            # 纯缓存：健康仅取 _BACKEND_HEALTH（不读通道状态、不联网）；缺失 ⇒ None/unknown。
            health = _health_cached(base)
        else:
            status = str(KERNEL_CHANNEL_STATE.get("status") or "unknown")
            health = True if status == "up" else (False if status == "down" else None)
            if refresh and base:
                port = _port_from_base_url(base)
                health = _sync_health_ok(port) if port else False
        # F37 W1-C6：env 未显式设置时才做身份探测（载荷探测不改 strict）
        if not _explicit_backend_env() and base:
            if cached_only:
                # 纯缓存：只读身份缓存，绝不触发网络探测（R-2）。
                cached_identity = _identity_cached(base)
                if cached_identity and cached_identity.get("identified"):
                    backend = "prokaryon"
                    source = "canonical_probe"
            else:
                probe = _probe_backend_identity(base, refresh=refresh)
                if probe.get("identified"):
                    backend = "prokaryon"
                    source = "canonical_probe"
                elif probe.get("probe_error"):
                    probe_error = probe.get("probe_error")
    state = "up" if health is True else ("down" if health is False else "unknown")
    info = {
        "backend": backend,
        "base_url": base,
        "source": source,
        "health": health,
        "strict": backend == "prokaryon" and source != "canonical_probe",
        "state": state,
        # F701 R13.5 P2：prokaryon 缺失/空 model 时注入的默认模型配置（原样；未配置 = None）
        "default_model": default_kernel_model_config(),
    }
    if probe_error:
        info["probe_error"] = probe_error
    return info



def kernel_lease_path() -> str:
    """lease 路径：env `EUREKA_KERNEL_LEASE_PATH` 优先，否则 W2 默认落点。"""
    env_path = os.environ.get("EUREKA_KERNEL_LEASE_PATH")
    return env_path if env_path else DEFAULT_KERNEL_LEASE_PATH


LEASE_TTL_KIND: str = "kernel_lease_ttl"


def kernel_lease_ttl_path() -> str:
    """旁路 TTL 心跳路径：与 lease 同源推导（`<lease>.ttl.json`）。"""
    env_path = os.environ.get("EUREKA_KERNEL_LEASE_PATH")
    lease_path = env_path if env_path else DEFAULT_KERNEL_LEASE_PATH
    return _gc.lease_ttl_path(lease_path)


def _now_ms() -> int:
    """当前 epoch 毫秒（测试可 monkeypatch）。"""
    import time
    return int(time.time() * 1000)


def _lease_ttl_invalid(lease: Optional[dict]) -> bool:
    """旁路 TTL 是否判定 lease 失效（缺席/不可读 → 不失效，向后兼容旧行为）。"""
    if not lease:
        return False
    try:
        with open(kernel_lease_ttl_path(), "r", encoding="utf-8") as fh:
            ttl = json.load(fh)
    except (OSError, ValueError):
        return False
    if not isinstance(ttl, dict) or ttl.get("kind") != LEASE_TTL_KIND:
        return False
    if ttl.get("leaseId") != lease.get("leaseId"):
        return True
    renewed = ttl.get("renewedAtMs")
    ttl_ms = ttl.get("ttlMs")
    if isinstance(renewed, bool) or not isinstance(renewed, int):
        return True
    if isinstance(ttl_ms, bool) or not isinstance(ttl_ms, int) or ttl_ms <= 0:
        return True
    now_ms = _now_ms()
    if now_ms < renewed:  # 时钟回拨 clamp：不误杀
        return False
    return (now_ms - renewed) > ttl_ms


def read_kernel_lease() -> Optional[dict]:
    """读 lease；缺席 / 损坏 / 非 `kind:"kernel_lease"` → None（不伪造）。"""
    try:
        with open(kernel_lease_path(), "r", encoding="utf-8") as fh:
            obj = json.load(fh)
    except (OSError, ValueError):
        return None
    if not isinstance(obj, dict) or obj.get("kind") != KERNEL_LEASE_KIND:
        return None
    return obj


def _pid_alive(pid: Any) -> bool:
    try:
        pid = int(pid)
    except (TypeError, ValueError):
        return False
    if pid <= 0:
        return False
    try:
        import psutil
        return bool(psutil.pid_exists(pid))
    except Exception:  # noqa: BLE001 —— 不可判定 = 不采用（fail-closed）
        return False


def lease_kernel_port() -> Optional[int]:
    """lease 声明的 actualPort（state=ready ∧ pid 活）；健康探测由调用方按需执行。"""
    lease = read_kernel_lease()
    if not lease or lease.get("state") != "ready":
        return None
    pid = lease.get("pid", lease.get("kernelPid"))
    port = lease.get("actualPort")
    if not isinstance(port, int) or isinstance(port, bool) or port <= 0:
        return None
    if not _pid_alive(pid):
        return None
    if _lease_ttl_invalid(lease):
        return None
    return port


def _sync_health_ok(port: int, timeout_s: float = 1.5) -> bool:
    """同步健康探测：GET /api/health 2xx（短超时；仅用于启动解析）。"""
    try:
        with urllib.request.urlopen(
                f"http://127.0.0.1:{int(port)}/api/health", timeout=timeout_s) as resp:
            return 200 <= getattr(resp, "status", 0) < 300
    except Exception:  # noqa: BLE001 —— 探测失败 = 非活核（不伪造）
        return False


def resolve_shared_kernel_endpoint() -> tuple[Optional[int], str]:
    """D15 单源解析：lease 健康 → 显式 env（编排覆盖，活）→ canonical 单次 → absent。

    返回 `(port, source)`；`source ∈ {"lease", "canonical", "explicit", "absent"}`。
    **不扫描区间、不读 runtime_ports**。

    F701 R13.5 P2：`EUREKA_KERNEL_BACKEND=prokaryon` 时走 **strict 分支**——只认显式
    `EUREKA_KERNEL_BASE_URL`（健康才可用），**禁止 lease / canonical 4096 回落**；
    缺配置或不健康 → `(None, "absent")`（调用方由此 fail-closed）。
    """
    if _is_strict_backend():
        base = _strict_base_url()
        if not base:
            _channel_state("down")
            return None, "absent"
        ok = _sync_base_health_ok(base)
        _set_backend_health(base, ok)
        if not ok:
            _channel_state("down", base)
            return None, "absent"
        mark_kernel_channel_up()
        port = _port_from_base_url(base)
        return (port, "explicit") if port else (None, "absent")
    lease_port = lease_kernel_port()
    if lease_port is not None and _sync_health_ok(lease_port):
        return lease_port, "lease"
    explicit = os.environ.get("EUREKA_KERNEL_BASE_URL")
    if explicit:
        try:
            explicit_port = int(explicit.rstrip("/").rsplit(":", 1)[-1])
        except (ValueError, AttributeError):
            explicit_port = None
        if explicit_port and _sync_health_ok(explicit_port):
            return explicit_port, "canonical"
    if _sync_health_ok(CANONICAL_KERNEL_PORT):
        return CANONICAL_KERNEL_PORT, "canonical"
    return None, "absent"


def _is_self_iteration() -> bool:
    return os.environ.get("EUREKA_SELF_ITERATION") == "1"


def _resolve_initial_kernel_base() -> str:
    """启动锚：strict 只认显式 base（无回落）；SI 独占 base+offset；shared 走 lease → canonical。

    F701 R13.5 P2：strict（prokaryon）未配置 `EUREKA_KERNEL_BASE_URL` 时返回空串
    （= 未配置，fail-closed；**绝不**回落 canonical 4096）。
    """
    global _KERNEL_BASE_SOURCE
    if _is_strict_backend():
        base = _strict_base_url()
        _KERNEL_BASE_SOURCE = "explicit" if base else "absent"
        return base
    if _is_self_iteration():
        _KERNEL_BASE_SOURCE = "canonical"
        explicit = os.environ.get("EUREKA_KERNEL_BASE_URL")
        if explicit:
            return explicit.rstrip("/")
        try:
            offset = int(os.environ.get("EUREKA_SPECTRUM_OFFSET") or "20000")
        except (TypeError, ValueError):
            offset = 20000
        if offset <= 0:
            offset = 20000
        return f"http://127.0.0.1:{CANONICAL_KERNEL_PORT + offset}"
    port, source = resolve_shared_kernel_endpoint()
    _KERNEL_BASE_SOURCE = source
    if port is not None:
        return f"http://127.0.0.1:{port}"
    # absent：保留 canonical 地址（通道状态会呈现 down；不伪造活口、不扫描）。
    return f"http://127.0.0.1:{CANONICAL_KERNEL_PORT}"


KERNEL_BASE_URL: str = _resolve_initial_kernel_base()
KERNEL_CONNECT_TIMEOUT: float = _env_float("U0_CONNECT_TIMEOUT", "10")
KERNEL_READ_TIMEOUT: float = _env_float("U0_READ_TIMEOUT", "300")
KERNEL_WRITE_TIMEOUT: float = _env_float("U0_WRITE_TIMEOUT", "30")
SSE_CONNECT_TIMEOUT: float = _env_float("U0_SSE_CONNECT_TIMEOUT", "30")
MAX_RECONNECT_ATTEMPTS: int = _env_int("U0_MAX_RECONNECT_ATTEMPTS", "3")
RECONNECT_BASE_DELAY: float = _env_float("U0_RECONNECT_BASE_DELAY", "1.0")

# dev-58（2026-11-18，变更档 20261118_模块0_提示词503重试与镜像分页上限.md）：
# prokaryon 并发窗口下 write channel /internal/lease/acquire 端口瞬时耗尽会返回 503
# EUREKA_NOT_READY（body 常含 WinError 10048 / transient_exhausted）。这是可自愈瞬态，
# 不是确定性拒绝；send_prompt 仅对该签名做有界重试（最多 3 次，退避 0.2/0.5/1.0s）。
# 其他 4xx/5xx、超时、无 503 签名的网络错误一律不重试（fail-closed 语义不变）。
SEND_PROMPT_TRANSIENT_RETRY_DELAYS: tuple[float, ...] = (0.2, 0.5, 1.0)
SEND_PROMPT_TRANSIENT_ERROR_MARKERS: tuple[str, ...] = (
    "EUREKA_NOT_READY", "WinError 10048", "transient_exhausted")

REQUEST_TIMEOUT = httpx.Timeout(
    connect=KERNEL_CONNECT_TIMEOUT,
    read=KERNEL_READ_TIMEOUT,
    write=KERNEL_WRITE_TIMEOUT,
    pool=KERNEL_CONNECT_TIMEOUT,
)
# strict backend 健康探测的短超时（模块级单例：保证共享 client 缓存键稳定，避免每次新建
# client 的 ~1.85s 构造开销）。
BACKEND_HEALTH_PROBE_TIMEOUT = httpx.Timeout(
    connect=_BACKEND_HEALTH_PROBE_TIMEOUT_S,
    read=_BACKEND_HEALTH_PROBE_TIMEOUT_S,
    write=_BACKEND_HEALTH_PROBE_TIMEOUT_S,
    pool=_BACKEND_HEALTH_PROBE_TIMEOUT_S,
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

# ---- D15/F21 Wave3 F1（2026-10-07；D15 2026-10-20）：核口漂移重锚（桥自愈，杜绝死口） ----
# 背景：KERNEL_BASE_URL 为启动锚；核迁口（guardian 回退 4096->4097 实证）后桥对死口永久重连，
# SSE 就绪屏障持续 500（u0_http_bridge._sse_flow），healthz 无从反映。
# 重锚 = 核通道**连接失败**时解析活核口（**lease 单源** → canonical 4096 单次）并重写全局锚；
# shared 不再枚举候选口族（D15：扫描只存在于 guardian，消费方无扫描分支）。

REANCHOR_THROTTLE_S: float = _env_float("U0_REANCHOR_THROTTLE_S", "5.0")
REANCHOR_PROBE_TIMEOUT_S: float = _env_float("U0_REANCHOR_PROBE_TIMEOUT_S", "0.5")
# F21 Wave3 F1 补正（2026-10-07）：扫描总预算——防 hang 口拖长重锚（fail-closed 快速
# 返回语义保留；best-effort 自愈不做无限承诺）。单测/生产窗口标定见 reanchor 文档。
REANCHOR_SCAN_BUDGET_S: float = _env_float("U0_REANCHOR_SCAN_BUDGET_S", "3.0")

import threading  # noqa: E402 —— 重锚互斥（handler 多线程并发失败防双扫）
import time as _time_mod  # noqa: E402

_reanchor_lock = threading.Lock()
_reanchor_last_attempt = 0.0

# ---- 模块17 provider 装配（适配入口显式 create_provider / 可注入） -------------------
_ANYA_PROVIDER_LOCK = threading.RLock()
_ANYA_PROVIDER: Optional[AnyAForgerProvider] = None
_ANYA_PROVIDER_SOURCE = "uninitialized"


def init_anyforger_provider(
    provider: Optional[AnyAForgerProvider] = None,
    *,
    config: Optional[dict] = None,
) -> Optional[AnyAForgerProvider]:
    """构造/注入模块17 provider（适配入口显式 create_provider）。"""
    global _ANYA_PROVIDER, _ANYA_PROVIDER_SOURCE
    with _ANYA_PROVIDER_LOCK:
        if provider is not None:
            _ANYA_PROVIDER = provider
            _ANYA_PROVIDER_SOURCE = "injected"
            return _ANYA_PROVIDER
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
        except Exception as exc:  # noqa: BLE001 —— 装配失败安全退化，不阻断模块0导入
            _ANYA_PROVIDER = None
            _ANYA_PROVIDER_SOURCE = f"create_provider_failed:{type(exc).__name__}"
        return _ANYA_PROVIDER


def get_anyforger_provider() -> Optional[AnyAForgerProvider]:
    """取模块17 provider（惰性构造；不可用时返回 None，由调用方安全退化）。"""
    provider = _ANYA_PROVIDER
    if provider is not None:
        return provider
    return init_anyforger_provider()


def anyforger_provider_status() -> dict:
    return {
        "provider_ready": _ANYA_PROVIDER is not None,
        "source": _ANYA_PROVIDER_SOURCE,
        "import_error": _ANYA_PUBLIC_IMPORT_ERROR,
    }


# 导入即装配一次（模块0 启动/适配入口；测试可经 init_anyforger_provider 注入）。
init_anyforger_provider()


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
        "baseUrl": base_url if base_url is not None else _active_base_url(),
        "checkedAtMs": int(_time_mod.time() * 1000),
        "reanchorCount": KERNEL_CHANNEL_STATE.get("reanchorCount", 0),
    }


KERNEL_CHANNEL_UP_THROTTLE_MS: int = 1000


def mark_kernel_channel_up() -> None:
    """核请求成功 -> 通道 up；已 up 时按轻节流刷新 checkedAtMs（读侧无锁快照：整体换 dict）。

    2026-12-15：旧实现仅在状态非 up 时写，导致成功流量期间 checkedAtMs 永不刷新
    （healthz 出现陈旧 up）。现改为：非 up 立即换代；同 up 且距上次刷新超过
    KERNEL_CHANNEL_UP_THROTTLE_MS（1s）也换代（热路径每秒最多换一次 dict）。
    """
    now_ms = int(_time_mod.time() * 1000)
    if KERNEL_CHANNEL_STATE.get("status") == "up":
        prev_ms = int(KERNEL_CHANNEL_STATE.get("checkedAtMs") or 0)
        age_ms = now_ms - prev_ms
        if 0 <= age_ms < KERNEL_CHANNEL_UP_THROTTLE_MS:
            return
    _channel_state("up")


def mark_strict_kernel_channel_unknown(*, base: Optional[str] = None) -> None:
    """strict 核调用**超时**出口同步通道观测真值：降级 `unknown`（P3 slow≠dead）。

    2026-12-15 V5 复核回修（R-HB-1）：单次请求超时 ≠ 核已死。旧实现把超时写
    `down` 且不改后端健康缓存，导致同一 `/healthz` 载荷出现
    `kernelChannel=down` 而 `kernel_backend.health=true/state=up` 自相矛盾。
    现改为：仅 `_channel_state("unknown")`，**不置 down、不改 backend ok 缓存**
    （不改变 fail-closed 门/重试/异常映射）；仅 strict backend 生效。
    """
    if not _is_strict_backend():
        return
    resolved = base if base is not None else _strict_base_url()
    _channel_state("unknown", resolved or None)


def mark_strict_kernel_channel_down(*, timeout: bool = False, base: Optional[str] = None) -> None:
    """strict 核调用**确证**失败出口同步通道观测真值（只改观测通道，不改异常映射/重试）。

    - 连接失败 / 健康探测失败 / 不可达（timeout=False）：同步
      `_set_backend_health(base, False)` + `_channel_state("down")`（与既有 strict
      失败/重锚语义一致）；
    - 超时（timeout=True，兼容参数）：不再置 down，委托
      `mark_strict_kernel_channel_unknown(base=base)`（unknown、不改健康缓存）；
    - 无 base / 非法 base 等确证不可用出口仍按既有约定写 down（与本函数 timeout=False 一致）；
    - 仅 strict backend 生效；非 strict 路径逐字不变。
    """
    if timeout:
        mark_strict_kernel_channel_unknown(base=base)
        return
    if not _is_strict_backend():
        return
    resolved = base if base is not None else _strict_base_url()
    if resolved:
        _set_backend_health(resolved, False)
    _channel_state("down", resolved or None)


# ---- A_main_kernel（F701 / R13.5 P2；独立于 F34 `A_main`，不混写） -------------------
# 语义：interrupt 请求 → 核确认会话空闲（idle）的客户端观测耗时。确认来源两类：
# - "abort_response"：核 abort 响应带 `confirmedAt`（f39 W1-B2）⇒ 无需额外请求；
# - "status_poll"：strict backend 下以既有 busy 谓词（GET /session/status）有界轮询。
# 只写本快照；**不写** F34 `A_main`（不同指标、不同落点）。
_KERNEL_TIMING_LOCK = threading.Lock()
_KERNEL_TIMING_STATE: dict = {
    "last": None,
    "count": 0,              # 已确认样本数（A_main_kernel 可计算 p50 的样本量）
    "sum_ms": 0.0,           # 已确认样本耗时总和（count>0 时可算均值）
    "confirmed_count": 0,
    "unconfirmed_count": 0,
}


def _parse_iso_epoch_ms(value: Any) -> Optional[int]:
    """ISO-8601（含 Z）→ epoch 毫秒；非法/缺失 → None（不伪造）。"""
    if not isinstance(value, str) or not value.strip():
        return None
    try:
        from datetime import datetime

        text = value.strip()
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        return int(datetime.fromisoformat(text).timestamp() * 1000)
    except (TypeError, ValueError):
        return None


def _record_kernel_timing(record: dict) -> None:
    """写入 A_main_kernel 快照（整体替换 last；count/sum 只累计已确认样本）。"""
    with _KERNEL_TIMING_LOCK:
        _KERNEL_TIMING_STATE["last"] = dict(record)
        if record.get("confirmed"):
            _KERNEL_TIMING_STATE["count"] = int(_KERNEL_TIMING_STATE.get("count") or 0) + 1
            _KERNEL_TIMING_STATE["confirmed_count"] = (
                int(_KERNEL_TIMING_STATE.get("confirmed_count") or 0) + 1)
            ms = record.get("a_main_kernel_ms")
            if isinstance(ms, (int, float)) and not isinstance(ms, bool):
                _KERNEL_TIMING_STATE["sum_ms"] = (
                    float(_KERNEL_TIMING_STATE.get("sum_ms") or 0.0) + float(ms))
        else:
            _KERNEL_TIMING_STATE["unconfirmed_count"] = (
                int(_KERNEL_TIMING_STATE.get("unconfirmed_count") or 0) + 1)


def kernel_timing_snapshot() -> dict:
    """A_main_kernel 观测快照（last / count / sum_ms；p50 等派生量由消费方按样本计算）。

    字段（snake_case，对齐 R13.5 `metrics_schema.json` 的 t_* 命名；缺失 = null 不写 0）：
    metric / last / count / sum_ms / confirmed_count / unconfirmed_count / timeout_ms。
    `last` 含 session_id / backend / t_interrupt_request / t_interrupt_ack /
    t_idle_confirmed / a_main_kernel_ms / confirmed / confirm_source / confirm_error。
    **不与 F34 `A_main` 共用任何字段或落点**（F34 A_main 仍由 F34 器械产出）。
    """
    with _KERNEL_TIMING_LOCK:
        last = _KERNEL_TIMING_STATE.get("last")
        return {
            "metric": "A_main_kernel",
            "last": dict(last) if isinstance(last, dict) else None,
            "count": int(_KERNEL_TIMING_STATE.get("count") or 0),
            "sum_ms": float(_KERNEL_TIMING_STATE.get("sum_ms") or 0.0),
            "confirmed_count": int(_KERNEL_TIMING_STATE.get("confirmed_count") or 0),
            "unconfirmed_count": int(_KERNEL_TIMING_STATE.get("unconfirmed_count") or 0),
            "timeout_ms": int(A_MAIN_KERNEL_CONFIRM_TIMEOUT_S * 1000),
        }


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
    """重锚候选的运行时真相源（D15）。

    - shared：**lease 单源**（`kernel_instance.json`；不读 runtime_ports 旧值、不扫描）；
    - self-iteration：仍读自身 runtime_ports 投影（SI 核 base+offset 独占，不经 guard/lease）。
    **self-iteration 过滤**（F21 fixf 实弹暴露）：SI 实例**不读** dev-default 共享文件。
    """
    if os.environ.get("EUREKA_SELF_ITERATION") == "1":
        env_file = os.environ.get("EUREKA_RUNTIME_PORTS_FILE")
        obj = _read_json_file(env_file) if env_file else None
        if obj:
            port = (obj.get("ports") or {}).get("kernel")
            if isinstance(port, int) and not isinstance(port, bool) and port > 0:
                return port
        return None
    return lease_kernel_port()


def candidate_kernel_ports(include_canonical: bool = True) -> list[int]:
    """活核口候选（有序去重）。

    - strict（prokaryon，F701 R13.5 P2）：**只含显式 base 口**——无 lease、无 canonical 4096。
    - shared（D15）：lease 口（若有）+ **canonical 4096 仅一次**；**不枚举 4096..区间**
      （回退只存在于 kernel guardian；消费方无扫描分支）。
    - self-iteration（不变）：自身核口 + 谱独占族 base+offset。
    """
    if _is_strict_backend():
        port = _port_from_base_url(_strict_base_url())
        return [port] if port else []

    seen: list[int] = []

    def _add(p: Optional[int]) -> None:
        if isinstance(p, int) and not isinstance(p, bool) and p > 0 and p not in seen:
            seen.append(p)

    _add(_runtime_kernel_port())
    if os.environ.get("EUREKA_SELF_ITERATION") == "1":
        base, limit = _spectrum_kernel_scan()
        for p in range(base, base + limit):
            _add(p)
    elif include_canonical:
        _add(CANONICAL_KERNEL_PORT)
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
    （0.5s，localhost 活核实测 <50ms）+ 探测总预算 REANCHOR_SCAN_BUDGET_S（3s，防
    hang 口拖长）⇒ 最坏 ~5s，主路径（lease/canonical 首位命中）~2s 内；失败风暴由节流
    5s 兜底，fail-closed 快速返回语义保留（重锚是 best-effort 自愈，不做无限承诺）。
    """
    global KERNEL_BASE_URL, _reanchor_last_attempt
    if _is_strict_backend():
        # F701 R13.5 P2：strict backend 不重锚（无 lease/canonical 回落；唯一 base = 显式 env）。
        # 连接失败 = 该 base 当前不可用 ⇒ 记 down（TTL 后重新探测），节流防失败风暴刷日志
        # （2026-12-15：down 记账先于节流 return——节流只控日志/重锚动作，不得掩盖通道真值）。
        base = _strict_base_url()
        if base:
            _set_backend_health(base, False)
        _channel_state("down", base or None)
        with _reanchor_lock:
            now = _time_mod.monotonic()
            if now - _reanchor_last_attempt < REANCHOR_THROTTLE_S:
                return None
            _reanchor_last_attempt = now
        logger.warning("[WARN] kernel backend=prokaryon 不重锚（禁止 lease/canonical 4096 回落）：%s", reason)
        return None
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
        for port in candidate_kernel_ports():
            if port == current_port:
                continue  # 当前锚（刚失败）跳过；活口在别处
            if _time_mod.monotonic() > deadline:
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
    logger.warning("[WARN] 核口重锚失败：lease/canonical 候选均无活核（原因：%s；保持锚 %s，状态 down）",
                   reason, KERNEL_BASE_URL)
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
    base = _active_base_url()
    key = (id(loop), base, id(KERNEL_TRANSPORT), id(timeout), id(limits))
    client = _client_cache.get(key)
    if client is None:
        client = _new_client(timeout, limits)
        _client_cache[key] = client
    return client


async def _async_base_health_ok(base: str) -> bool:
    """异步探测 `<base>/api/health` 2xx（strict backend 前置门；短超时 + 共享 client 复用）。"""
    base = (base or "").rstrip("/")
    if not base:
        return False
    try:
        response = await _get_shared_client(BACKEND_HEALTH_PROBE_TIMEOUT).get(f"{base}/api/health")
        return 200 <= response.status_code < 300
    except Exception:  # noqa: BLE001 —— 探测失败 = 非活核（不伪造；不打断调用方异常语义）
        return False


async def _ensure_strict_ready() -> str:
    """strict backend 前置门：缺 base / base 不健康 ⇒ `KernelConnectionError`（fail-closed）。

    返回可用 base（与 `EUREKA_KERNEL_BASE_URL` 同源）。**只认显式 base**——
    绝不回落 lease / canonical 4096。健康值走 TTL 缓存（避免每请求探测）。
    """
    base = _strict_base_url()
    if not base:
        _channel_state("down")
        raise KernelConnectionError(
            "kernel backend=prokaryon 需要显式 EUREKA_KERNEL_BASE_URL"
            "（fail-closed；禁止回落 lease/canonical 4096）")
    parts = urlsplit(base)
    if parts.scheme not in ("http", "https") or not parts.netloc:
        _channel_state("down", base)
        raise KernelConnectionError(
            f"kernel backend=prokaryon 的 EUREKA_KERNEL_BASE_URL 非法（{base!r}）："
            "须为 http(s)://host:port（fail-closed；禁止回落 lease/canonical 4096）")
    cached = _health_cached(base)
    if cached is True:
        mark_kernel_channel_up()
        return base
    if cached is False:
        _channel_state("down", base)
        raise KernelConnectionError(
            f"kernel backend=prokaryon 显式 base 不健康（{base}/api/health 非 2xx；"
            "backend_state=down，fail-closed；禁止回落 lease/canonical 4096）")
    ok = await _async_base_health_ok(base)
    _set_backend_health(base, ok)
    if not ok:
        _channel_state("down", base)
        raise KernelConnectionError(
            f"kernel backend=prokaryon 显式 base 不健康（GET {base}/api/health 非 2xx；"
            "backend_state=down，fail-closed；禁止回落 lease/canonical 4096）")
    mark_kernel_channel_up()
    return base


def _raise_capability_missing(exc_cls: type[Exception], capability: str) -> None:
    """strict backend 下核侧缺失能力的 fail-closed 出口（不发起网络调用）。

    P1 契约：prokaryon 的 **permission** reply 仍返回 501 fail-closed（未实现）；
    question reply/reject 自 W3（2026-12-07）起已由核原生 question 运行时实现，不再走此出口。
    U0 侧在同语义下**在发起网络之前**拒绝，异常带 `error_code="EUREKA_CAPABILITY_MISSING"`
    （bridge `_error_payload` 映射为 `error.code`；`error_status` 映射 501）。
    既有异常类不支持构造期 code 参数 ⇒ 以属性承载（与本模块 `SSE_POOL_TIMEOUT` 同法），
    并在 message 明示错误码。
    """
    err = exc_cls(
        f"kernel backend=prokaryon 无 {capability} 能力（EUREKA_CAPABILITY_MISSING）；"
        "fail-closed：未发起网络调用，不静默降级/不回落 opencode 核")
    err.error_code = "EUREKA_CAPABILITY_MISSING"  # type: ignore[attr-defined]
    raise err


# ---- R-4-b（2026-11-26，laneF）：多 profile 预热 + 有界就绪等待 ---------------------
# 根因（laneE 分解，DECOMPOSITION.md）：`prewarm()` 只预热 default（REQUEST_TIMEOUT）profile；
# 而 `/session/{id}/state` 的 terminal 分支经 `_tx_replay_raw_events` 用**独立**
# `_TERMINAL_REPLAY_TIMEOUT` profile 冷构造（Windows 下 httpx.AsyncClient 每次构造
# ~0.4s），故冷首调在请求路径上额外付一次构造成本（laneC 实测 cold ≈1.9s，构造占 ≈98%）。
# 修：prewarm() 在同一 loop 上额外预热 replay（/state 热路；SSE 流式 profile 可选），把构造
# 成本挪到启动（离请求路径）；就绪闸门经 `wait_prewarm_ready()` 有界等待预热完成
# （`EUREKA_PREWARM_WAIT_MS`，默认 1800ms〔≤2000 上限〕），超时仍返回 ready 但置 `prewarm_incomplete`
# （可观测、不阻塞启动）。回退开关：`EUREKA_PREWARM_WAIT_MS=0`（关闭等待）/
# `EUREKA_PREWARM_DISABLE=1`（关闭多 profile 预热，退回仅 default 预热前的无操作语义）。
_PREWARM_LOCK = threading.Lock()
_PREWARM_DONE = threading.Event()
_PREWARM_STATE: dict = {
    "status": "idle",        # idle | warming | complete | incomplete | disabled
    "complete": False,
    "incomplete": False,
    "started_at_ms": 0,
    "finished_at_ms": 0,
    "elapsed_ms": 0.0,
    "profiles": {},          # profile -> 构造耗时 ms
    "errors": [],
}


def prewarm_wait_ms() -> int:
    """就绪闸门有界等待上限（ms）。缺省 `EUREKA_PREWARM_WAIT_MS`=1800（≤2000 上限）；0 = 不等待。"""
    return max(0, _env_int("EUREKA_PREWARM_WAIT_MS", "1800"))


def _prewarm_disabled() -> bool:
    raw = (os.environ.get("EUREKA_PREWARM_DISABLE") or "").strip().lower()
    return raw in ("1", "true", "yes", "on")


def _prewarm_sse_enabled() -> bool:
    """可选预热 SSE 流式 profile（默认关；`EUREKA_PREWARM_SSE=1` 开）。

    默认关的理由：`/session/{id}/state` 冷路径只用 default + terminal_replay 两个 profile；
    SSE 流式 profile 属另一热路径，且多构造一个 profile 会把启动预热推近有界等待上限
    （`EUREKA_PREWARM_WAIT_MS`）。默认不预热可保证就绪闸门在 2s 内可靠等到 complete。
    """
    raw = (os.environ.get("EUREKA_PREWARM_SSE") or "").strip().lower()
    return raw in ("1", "true", "yes", "on")


def _prewarm_now_ms() -> int:
    return int(_time_mod.time() * 1000)


async def prewarm() -> None:
    """预热共享 HTTP client（性能辅助，非契约功能）。

    Windows 下 httpx.AsyncClient 构造约 1.85s，首个请求承担冷启动。桥接启动时
    调用本函数提前构造并缓存，让用户首次请求无冷启动延迟。

    R-4-b：同时预热 **default + terminal-replay** 两个 profile（不同 timeout/limits ⇒ 不同
    缓存键 ⇒ 不同 client），消除 `/state` terminal 分支的请求路径冷构造；SSE 流式 profile
    可选预热（`EUREKA_PREWARM_SSE=1`，默认关，见 `_prewarm_sse_enabled`）。

    strict backend：未配置/不健康时**不构造** client（实际调用由 `_ensure_strict_ready`
    fail-closed；预热不得成为绕过健康门的通道）；此时置 `incomplete`（可观测）而非静默。

    幂等：已完成或正在预热时直接返回（不重复构造）。状态经 `prewarm_state()` /
    `prewarm_healthz_block()` 观测，就绪闸门经 `wait_prewarm_ready()` 有界等待。
    """
    if _prewarm_disabled():
        with _PREWARM_LOCK:
            _PREWARM_STATE.update(status="disabled", complete=True, incomplete=False,
                                  elapsed_ms=0.0, profiles={}, errors=[])
        _PREWARM_DONE.set()
        return

    with _PREWARM_LOCK:
        if _PREWARM_STATE["status"] in ("warming", "complete"):
            return
        _PREWARM_STATE.update(status="warming", complete=False, incomplete=False,
                              started_at_ms=_prewarm_now_ms(), finished_at_ms=0,
                              elapsed_ms=0.0, profiles={}, errors=[])
        _PREWARM_DONE.clear()

    started = _time_mod.perf_counter()
    profiles: dict = {}
    errors: list = []
    ok = True
    strict_ready = True
    try:
        if _is_strict_backend():
            try:
                # 健康探测亦复用共享 client（BACKEND_HEALTH_PROBE_TIMEOUT profile）。
                await _ensure_strict_ready()
            except KernelConnectionError as exc:
                strict_ready = False
                ok = False
                errors.append(f"strict_not_ready:{type(exc).__name__}:{str(exc)[:160]}")
        if strict_ready:
            # 顺序构造（同一 loop）；单 profile 失败不阻断其余，但整体记 incomplete。
            # 必需 profile = /state 冷路径所用（default + terminal_replay）；
            # SSE 流式 profile 默认不预热（见 `_prewarm_sse_enabled`）。
            warm_specs = [
                ("default", REQUEST_TIMEOUT, KERNEL_HTTP_LIMITS),
                ("terminal_replay", _TERMINAL_REPLAY_TIMEOUT, KERNEL_HTTP_LIMITS),
            ]
            if _prewarm_sse_enabled():
                warm_specs.append(("sse", SSE_TIMEOUT, KERNEL_SSE_LIMITS))
            for name, timeout, limits in warm_specs:
                tick = _time_mod.perf_counter()
                try:
                    _get_shared_client(timeout, limits)
                except Exception as exc:  # noqa: BLE001 —— 单 profile 失败不阻断其余
                    ok = False
                    errors.append(f"{name}:{type(exc).__name__}:{str(exc)[:160]}")
                profiles[name] = round((_time_mod.perf_counter() - tick) * 1000.0, 3)
    finally:
        with _PREWARM_LOCK:
            _PREWARM_STATE.update(
                status="complete" if ok else "incomplete",
                complete=ok,
                incomplete=not ok,
                finished_at_ms=_prewarm_now_ms(),
                elapsed_ms=round((_time_mod.perf_counter() - started) * 1000.0, 3),
                profiles=profiles,
                errors=errors,
            )
        _PREWARM_DONE.set()


def prewarm_state() -> dict:
    """预热状态快照（含 `prewarm_incomplete` 读回；只读）。"""
    with _PREWARM_LOCK:
        snapshot = dict(_PREWARM_STATE)
    snapshot["profiles"] = dict(snapshot.get("profiles") or {})
    snapshot["errors"] = list(snapshot.get("errors") or [])
    # warming 时输出实时 elapsed（progress 可观测；完成态沿用 finally 落定值）。
    if snapshot.get("status") == "warming" and snapshot.get("started_at_ms"):
        snapshot["elapsed_ms"] = float(_prewarm_now_ms() - snapshot["started_at_ms"])
    snapshot["prewarm_incomplete"] = not bool(snapshot.get("complete"))
    return snapshot


PREWARM_STALE_AFTER_MS: int = max(
    0, _env_int("EUREKA_PREWARM_STALE_AFTER_MS", "30000")
)


def prewarm_healthz_block() -> dict:
    """`/healthz` 可观测块（add-only；异常不抛出，恒可读）。

    `prewarm_incomplete=true` 表示预热未完成（startup 未跑 / 超时 / strict 未就绪 /
    某 profile 构造失败）。桥就绪闸门可直接读取本块；调用方可选在就绪路径调用
    `wait_prewarm_ready()` 做有界等待。

    2026-12-16（add-only）：输出快照时间/年龄/stale 标记，避免启动窗口的
    `incomplete/strict_not_ready` 快照在核早于桥就绪后长期被误读为持续故障。
    """
    now_ms = _prewarm_now_ms()
    try:
        st = prewarm_state()
    except Exception as exc:  # noqa: BLE001 —— 观测面异常绝不使 healthz 变 5xx
        return {"status": "error", "complete": False, "incomplete": True,
                "prewarm_incomplete": True,
                "captured_at_ms": now_ms, "started_at_ms": 0,
                "finished_at_ms": 0, "age_ms": None,
                "stale_after_ms": PREWARM_STALE_AFTER_MS, "stale": False,
                "error": f"{type(exc).__name__}: {exc}"[:200]}

    def _safe_ms(value: Any) -> int:
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return 0
        try:
            return max(0, int(value))
        except (TypeError, ValueError, OverflowError):
            return 0

    status = st.get("status", "idle")
    started_at_ms = _safe_ms(st.get("started_at_ms", 0))
    finished_at_ms = _safe_ms(st.get("finished_at_ms", 0))
    if finished_at_ms > 0:
        age_ms: Optional[int] = max(0, now_ms - finished_at_ms)
    elif started_at_ms > 0:
        age_ms = max(0, now_ms - started_at_ms)
    else:
        age_ms = None
    stale = bool(
        status == "incomplete"
        and age_ms is not None
        and age_ms > PREWARM_STALE_AFTER_MS
    )
    return {
        "status": status,
        "complete": bool(st.get("complete")),
        "incomplete": bool(st.get("incomplete")),
        "prewarm_incomplete": bool(st.get("prewarm_incomplete")),
        "elapsed_ms": st.get("elapsed_ms", 0.0),
        "profiles": st.get("profiles", {}),
        "errors": st.get("errors", []),
        "captured_at_ms": now_ms,
        "started_at_ms": started_at_ms,
        "finished_at_ms": finished_at_ms,
        "age_ms": age_ms,
        "stale_after_ms": PREWARM_STALE_AFTER_MS,
        "stale": stale,
    }


def wait_prewarm_ready(timeout_ms: Optional[int] = None) -> dict:
    """就绪闸门：**有界**等待预热完成（同步；供桥 sync healthz handler 消费）。

    Args:
        timeout_ms: 等待上限；缺省 `prewarm_wait_ms()`（`EUREKA_PREWARM_WAIT_MS`=1800）。
            0 = 不等待（回退开关）。

    Returns:
        dict：`ready` 恒为 True（超时也返回、不阻塞启动）；`complete`=预热已完成；
        `prewarm_incomplete`=未完成（超时/失败/未启动）；附 `waited_ms` / `state` /
        `elapsed_ms` / `profiles` / `errors`。
    """
    if timeout_ms is None:
        timeout_ms = prewarm_wait_ms()
    timeout_s = max(0, int(timeout_ms)) / 1000.0
    t = _time_mod.perf_counter()
    if timeout_s > 0:
        done = _PREWARM_DONE.wait(timeout_s)
    else:
        done = _PREWARM_DONE.is_set()
    waited_ms = round((_time_mod.perf_counter() - t) * 1000.0, 3)
    st = prewarm_state()
    complete = bool(done and st.get("complete"))
    return {
        "ready": True,
        "complete": complete,
        "prewarm_incomplete": not complete,
        "waited_ms": waited_ms,
        "state": st.get("status"),
        "elapsed_ms": st.get("elapsed_ms", 0.0),
        "profiles": st.get("profiles", {}),
        "errors": st.get("errors", []),
    }


async def await_prewarm_ready(timeout_ms: Optional[int] = None) -> dict:
    """`wait_prewarm_ready` 的异步版（不阻塞事件循环：轮询完成事件）。"""
    if timeout_ms is None:
        timeout_ms = prewarm_wait_ms()
    deadline = _time_mod.perf_counter() + max(0, int(timeout_ms)) / 1000.0
    t = _time_mod.perf_counter()
    while not _PREWARM_DONE.is_set() and _time_mod.perf_counter() < deadline:
        await asyncio.sleep(0.005)
    waited_ms = round((_time_mod.perf_counter() - t) * 1000.0, 3)
    st = prewarm_state()
    complete = bool(_PREWARM_DONE.is_set() and st.get("complete"))
    return {
        "ready": True,
        "complete": complete,
        "prewarm_incomplete": not complete,
        "waited_ms": waited_ms,
        "state": st.get("status"),
        "elapsed_ms": st.get("elapsed_ms", 0.0),
        "profiles": st.get("profiles", {}),
        "errors": st.get("errors", []),
    }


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


async def reload_config_light(directory: Optional[str] = None) -> Optional[dict]:
    """轻 reload：重读核配置（直通核 `POST /config/reload`），同会话下一轮生效。

    f29 WP6 / FC6a：核侧既有 reload 语义 = 重读配置文件 + 失效 provider/agent 缓存
    （`opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/config.ts:34-41`；
    `opencode/packages/opencode/src/config/config.ts:641-645`），**不处置实例**，
    故不中断会话（in-flight 回合继续使用重载后的配置）。

    语义边界（gap audit 结论，详见 `test_reports/f29/w1/wp6_gap_audit.md`）：
    - 覆盖：opencode 配置文件（全局 + 项目）、provider 列表、agent 定义；
    - 不覆盖：skill 发现/加载缓存（`skill/index.ts` 的 InstanceState 无 invalidate 入口；
      需要 skill 面重建时用 `reload_config_heavy()`）。

    成功后会清空默认 model 缓存（reload 后 `config.model` 可能已变，缓存不失效会读到旧默认模型）。

    Args:
        directory: 可选工程目录；缺省 = 核进程默认目录实例（行为不变）。

    Returns:
        核返回的 ConfigV1.Info dict（无 body 时为 None）。
    Raises:
        KernelTimeoutError: 核请求超时。
        KernelConnectionError: 核不可达 / 返回非 2xx / 响应非 JSON。
    """
    global _DEFAULT_MODEL_CACHE
    params = {"directory": directory} if directory else None
    body = await _request_json("POST", "/config/reload", params=params)
    _DEFAULT_MODEL_CACHE = None
    return body


async def reload_config(directory: Optional[str] = None) -> Optional[dict]:
    """向后兼容别名：等价 `reload_config_light()`。

    f29 WP6 两档拆分（2026-11-02）后保留原名，既有调用方零改动。
    `directory` 可选：仅显式传入时附加 `?directory=`（默认行为不变）。
    """
    return await reload_config_light(directory=directory)


async def reload_config_heavy(directory: Optional[str] = None) -> dict:
    """重 reload：轻 reload + 核实例处置，使新会话重建 skill 上下文。

    f29 WP6 / FC6b：核的 skill 发现与加载状态由**按目录的 `InstanceState` 缓存**持有
    （`opencode/packages/opencode/src/skill/index.ts:259-287`），`POST /config/reload`
    不会失效它们；核既有 `POST /instance/dispose`（`groups/instance.ts:62-71` /
    `handlers/instance.ts:24-27` / `lifecycle.ts:23-54`）会处置该目录实例
    （`InstanceStore.dispose` → 清 per-instance state），下次请求/新会话重建实例并
    重新发现 skills。故 U0 只做组合，**不改 `opencode/` 源码**。

    执行顺序：先 `reload_config_light()`（配置重载失败则不处置，避免「配置坏 + 实例已丢」
    的复合故障），成功后再 `POST /instance/dispose`。

    代价边界：实例处置可能中断该目录 in-flight 回合（会话数据在 DB，不删除）→
    应仅在**会话空闲窗口**调用；常规热加载用 `reload_config_light()`。

    目录一致性：`directory` 缺省 = 核进程默认目录实例（默认行为不变）；显式传入时
    reload 与 dispose 使用**同一目录**，避免处置错实例（f29 WP6 通道 B 用临时目录隔离）。

    Returns:
        {"reloaded": 轻 reload 返回的 ConfigV1.Info|None, "disposed": True}。
    Raises:
        KernelTimeoutError: 任一核请求超时。
        KernelConnectionError: 核不可达 / 任一请求返回非 2xx / 响应非 JSON。
    """
    reloaded = await reload_config_light(directory=directory)
    params = {"directory": directory} if directory else None
    await _request_json("POST", "/instance/dispose", params=params)
    return {"reloaded": reloaded, "disposed": True}


async def list_skills(directory: Optional[str] = None) -> Optional[list]:
    """列出核当前实例可见 skill（直通核 `GET /skill`）。

    f29 WP6：重 reload 后调用本函数，可观测「实例是否已重建、skill 上下文是否为新内容」。
    该端点返回 Skill.Info 数组（无 body 时为 None）；只读，不触发 reload/处置。
    """
    return await _request_json("GET", "/skill", params={"directory": directory} if directory else None)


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
        base_url=_active_base_url(),
        timeout=timeout,
        trust_env=False,
        transport=KERNEL_TRANSPORT,
        limits=limits,
    )


def _error_code_from_response(response: Any) -> Optional[str]:
    """从非 2xx 响应体提取机器可读错误码（顶层 `code` / `error_code`；值逐字）。

    F37 W1-C6：仅接受非空字符串；非 JSON / 非 dict / 字段缺失 ⇒ None（既有行为不变）。
    """
    try:
        payload = response.json()
    except Exception:  # noqa: BLE001 —— 非 JSON body = 无可提取 code
        return None
    if not isinstance(payload, dict):
        return None
    for key in ("code", "error_code"):
        value = payload.get(key)
        if isinstance(value, str) and value.strip():
            return value
    return None


def _bridge_transport_report_enabled() -> bool:
    owner = str(os.environ.get("EUREKA_BRIDGE_OWNER_PID") or "").strip()
    return bool(owner) and owner == str(os.getpid())


def _report_bridge_transport_sample(
    *,
    ok: bool,
    rtt_ms: Optional[float] = None,
    error: Optional[str] = None,
) -> None:
    if not _bridge_transport_report_enabled():
        return
    try:
        try:
            from . import comm_health as _comm_health  # type: ignore
        except ImportError:  # pragma: no cover - 非包导入兜底
            import comm_health as _comm_health  # type: ignore
        if ok:
            _comm_health.report_rtt("bridge_to_kernel", rtt_ms, ok=True)
        elif rtt_ms is None:
            _comm_health.report_unobservable(
                "bridge_to_kernel", error or "kernel_request_unobservable"
            )
        else:
            _comm_health.report_rtt("bridge_to_kernel", rtt_ms, ok=False)
    except Exception:  # noqa: BLE001 —— 观测上报失败不得改变请求语义
        pass


async def _request_json(
    method: str,
    path: str,
    json_payload: Optional[dict] = None,
    *,
    params: Optional[dict] = None,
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
    if _is_strict_backend():
        # F701 R13.5 P2：strict 前置门——缺 base / base 不健康 ⇒ 网络之前 fail-closed。
        await _ensure_strict_ready()
    started_at = time.monotonic()
    try:
        response = await _get_shared_client().request(method, path, json=json_payload, params=params)
    except httpx.TimeoutException as exc:
        mark_strict_kernel_channel_unknown()
        _report_bridge_transport_sample(
            ok=False, rtt_ms=None, error="kernel_request_timeout"
        )
        raise KernelTimeoutError(f"核 HTTP 请求超时 {method} {path}: {exc}") from exc
    except httpx.HTTPError as exc:
        # F21 Wave3 F1（2026-10-07）：连接失败（非超时）-> 先重锚活核口（节流内不扫）
        # 再重试一次原请求（调用方透明自愈）；重锚不可得/重试仍败 -> 原失败关闭语义。
        new_base = await reanchor_kernel_base(f"核请求连接失败 {method} {path}: {type(exc).__name__}")
        if new_base is None:
            _report_bridge_transport_sample(
                ok=False, rtt_ms=None, error="kernel_request_unreachable"
            )
            raise network_error_factory(f"核不可达 {method} {path}: {exc}") from exc
        try:
            response = await _get_shared_client().request(method, path, json=json_payload, params=params)
        except httpx.HTTPError as exc_retry:
            _report_bridge_transport_sample(
                ok=False, rtt_ms=None, error="kernel_request_retry_failed"
            )
            raise network_error_factory(f"核不可达（重锚 {new_base} 后重试仍败） {method} {path}: {exc_retry}") from exc_retry

    rtt_ms = max(0.0, (time.monotonic() - started_at) * 1000.0)
    # 传输层健康：收到任一完整 HTTP 响应（含业务 4xx/5xx）即证明桥↔核往返成功，
    # 不把应用层状态码计为传输失败（避免 success_rate 污染误判 slow/reconnecting）。
    _report_bridge_transport_sample(ok=True, rtt_ms=rtt_ms)
    if response.status_code == 404 and not_found_ok:
        return None
    if response.status_code >= 400:
        body = response.text[:500]
        err = http_error_factory(f"核返回错误状态 {method} {path}: HTTP {response.status_code} {body}")
        # F37 W1-C6：非 2xx 的机器可读拒绝反馈（add-only；不改异常类/不改既有 message 主体）。
        # `http_status` 恒附；`error_code` 仅在响应体 JSON 含顶层 `code`/`error_code` 时附。
        try:
            err.http_status = response.status_code  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 —— 属性挂载失败不得改变既有抛出语义
            pass
        error_code = _error_code_from_response(response)
        if error_code:
            err.error_code = error_code  # type: ignore[attr-defined]
            message = str(err)
            if error_code not in message:
                try:
                    err.args = (f"{message} [code={error_code}]",)
                except Exception:  # noqa: BLE001
                    pass
        # ND1（add-only）：非 2xx 响应体可解析为 JSON dict 时挂 `response_json`，
        # 供上层透传 partial/purged/failed_session_id/removed_events 等拒绝细节；
        # 不改异常类、不改 message 主体、挂载失败不影响既有抛出语义。
        try:
            parsed_body = response.json()
        except Exception:  # noqa: BLE001
            parsed_body = None
        if isinstance(parsed_body, dict):
            try:
                err.response_json = parsed_body  # type: ignore[attr-defined]
            except Exception:  # noqa: BLE001
                pass
        raise err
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
    location: Optional[dict] = None,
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
    # F701 R13.5 P2：prokaryon 缺失/空 model 时注入显式默认（opencode 逐字不变——
    # 非 strict 不注入；显式提供的 model 永不被覆盖）。
    model_payload = model
    if _is_strict_backend() and not (isinstance(model, dict) and model):
        injected = _default_kernel_model()
        if injected is not None:
            model_payload = injected
    if isinstance(model_payload, dict):
        payload["model"] = model_payload
    # W6-A：location 透传（add-only）——仅当 directory 为非空 str 时注入，缺省逐字旧行为。
    if isinstance(location, dict):
        directory = location.get("directory")
        if isinstance(directory, str) and directory:
            payload["location"] = location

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


async def send_prompt(
    session_id: str,
    prompt: str,
    agent: Optional[str] = None,
    location: Optional[dict] = None,
    model: Any = None,
    variant: Optional[str] = None,
) -> Session:
    """向会话下发 prompt。

    对应 HTTP 路径：POST /session/:sessionID/prompt_async（experimental HttpApi
    promptAsync；payload = PromptPayload {messageID?, model?, agent?, noReply?,
    tools?, format?, system?, variant?, parts:[{type:"text", text}]}；
    成功 204 NoContent）。

    f45 P3（add-only）：prokaryon（strict）下 ``model`` / ``variant`` 给出时改用核
    **原生** ``POST /session/:id/prompt``——prokaryon 的 ``prompt_async`` 兼容别名
    （`_opencode_prompt_payload`）只投影 parts/agent/attachments/location，
    会丢弃 model/variant；原生路由把 body 原样交给 ``execution.prompt``。
    opencode 路径的 ``prompt_async`` 原生支持 model/variant，保持原路径。
    两者都不给时逐字保留 prompt_async 旧行为。``model`` 可为 str 或
    ``{provider, model_id}`` / opencode ``{id, providerID, variant}``，由核统一归一。

    瞬态 503（prokaryon write channel 端口瞬时耗尽，body 含 `EUREKA_NOT_READY` /
    `WinError 10048` / `transient_exhausted`）做有界重试（最多 3 次，退避
    `SEND_PROMPT_TRANSIENT_RETRY_DELAYS`）；重试不重新建会话；其他错误不重试。

    Raises:
        ValueError: 参数缺失/非法。
        KernelConnectionError: 核不可达或核返回非 2xx（瞬态 503 重试耗尽后同样上抛）。
        KernelTimeoutError: 请求超时（不重试）。
    """
    if not session_id:
        raise ValueError("session_id 不能为空")
    if not isinstance(prompt, str) or not prompt:
        raise ValueError("prompt 不能为空字符串")

    payload: dict[str, Any] = {"parts": [{"type": "text", "text": prompt}]}
    if agent:
        payload["agent"] = agent
    # W6-A2：location 透传（add-only）——仅当 directory 为非空 str 时注入，缺省逐字旧行为。
    if isinstance(location, dict):
        directory = location.get("directory")
        if isinstance(directory, str) and directory:
            payload["location"] = location
    # f45 P3：model/variant 透传（原生 /prompt 路由消费；核统一归一/校验）。
    if model is not None:
        payload["model"] = model
    if variant is not None:
        payload["variant"] = variant
    # F21 R9-2β F5（2026-10-07）：debug-point H2:prompt-async-post 区段摘除（历史假设轮
    # 遗留插桩——每次 send_prompt 同步 POST 127.0.0.1:7777，无监听者纯损耗；先例 =
    # test_u0_identity_passthrough S-3 对 create_session 的同类摘除）。
    _native = _is_strict_backend() and (model is not None or variant is not None)
    attempt_path = (f"/session/{session_id}/prompt" if _native
                    else f"/session/{session_id}/prompt_async")
    for delay in SEND_PROMPT_TRANSIENT_RETRY_DELAYS:
        try:
            await _request_json("POST", attempt_path, json_payload=payload)
            break
        except KernelConnectionError as exc:
            if not _is_transient_send_prompt_503(exc):
                raise
            logger.debug(
                "[DBG] send_prompt 瞬态 503，%.1fs 后重试（上限 %d 次） session=%s",
                delay, len(SEND_PROMPT_TRANSIENT_RETRY_DELAYS), session_id)
            await asyncio.sleep(delay)
    else:
        # 重试次数用尽：最后一次投递仍失败则按原异常上抛（不吞错、不无限重试）。
        await _request_json("POST", attempt_path, json_payload=payload)
    # 204 无 body -> result 保持 Session 形状（id = 目标会话）
    return {"id": session_id}


def _is_transient_send_prompt_503(exc: BaseException) -> bool:
    """send_prompt 专用瞬态判定：仅 503 + prokaryon 端口耗尽签名。"""
    if not isinstance(exc, KernelConnectionError):
        return False
    text = str(exc)
    return (
        "HTTP 503" in text
        and any(marker in text for marker in SEND_PROMPT_TRANSIENT_ERROR_MARKERS)
    )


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

    if _is_strict_backend():
        # F701 R13.5 P2：prokaryon 无 permission.reply 实现 → 网络之前 fail-closed。
        _raise_capability_missing(
            PermissionReplyError, "permission reply（POST /permission/:requestID/reply）")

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
    legacy opencode 按 requestID 全局寻址（URL 无 sessionID）；prokaryon（2026-12-08 起）
    走 session-scoped 端点，使 router 按 session 转发到持有 pending registry 的 shard 子进程。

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
    legacy opencode 按 requestID 全局寻址（URL 无 sessionID）；prokaryon（2026-12-08 起）
    走 session-scoped 端点，使 router 按 session 转发到持有 pending registry 的 shard 子进程。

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

    # W3（2026-12-07）：prokaryon 已实现原生 question reply（核侧 POST /question/:rid/reply）。
    # strict backend 不再网络前 fail-closed，统一投递到当前启用核（legacy opencode 路径语义不变）。
    # 2026-12-08 跨进程回传修复：prokaryon 的 question registry 在 shard 子进程内，
    # 必须走 session-scoped 端点让 router 按 session 转发到属主 shard（非 session 端点会命中
    # router 主进程的空 registry → question_not_found）。legacy opencode 仍走 /question/:rid/reply。
    payload = {"answers": [[label for label in row] for row in answers]}
    if _is_strict_backend():
        path = f"/session/{session_id}/question/{request_id}/reply"
    else:
        path = f"/question/{request_id}/reply"
    await _request_json(
        "POST",
        path,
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
    legacy opencode 按 requestID 全局寻址（URL 无 sessionID）；prokaryon（2026-12-08 起）
    走 session-scoped 端点，使 router 按 session 转发到持有 pending registry 的 shard 子进程。

    Raises:
        ValueError: 参数缺失。
        QuestionReplyError: 拒绝投递失败（网络错误或核返回非 2xx）。
        KernelTimeoutError: 请求超时。
    """
    if not session_id or not request_id:
        raise ValueError("session_id / request_id 均不能为空")

    # W3（2026-12-07）：prokaryon 已实现原生 question reject（核侧 POST /question/:rid/reject）。
    # strict backend 不再网络前 fail-closed，统一投递到当前启用核（legacy 路径语义不变）。
    # 2026-12-08 跨进程回传修复：prokaryon 走 session-scoped（registry 在 shard 子进程）。
    if _is_strict_backend():
        path = f"/session/{session_id}/question/{request_id}/reject"
    else:
        path = f"/question/{request_id}/reject"
    await _request_json(
        "POST",
        path,
        network_error_factory=QuestionReplyError,
        http_error_factory=QuestionReplyError,
    )


async def interrupt_session(session_id: str, terminal: Optional[dict] = None) -> Optional[dict]:
    """中断会话执行（用户取消路径）。

    对应 HTTP 路径：POST /session/:sessionID/abort（experimental HttpApi abort；
    空闲会话中断为 no-op）。f39 W1-B2（V2 核授权）后核响应为
    `{success, affectedSessionIds, targetSessionId?, confirmedAt?}`；本函数**返回响应体**，
    不再吞掉取消集合（K_target）。

    M13 R2-7（2026-10-24，变更档 20261024_模块0_M13终止透传.md）：核 abort 端点接受
    **可选 body** `{"terminal": CancelReason.Terminal, ...}`。提供 `terminal` ⇒ 带
    JSON body 发送（终止记录投影随 cancelReason 抵达父 LLM）；未提供 ⇒ 原无 body 调用
    （legacy 逐字兼容）。此处只透传 terminal，不构造 source/owner/sessionId 等核侧归属字段。

    Returns:
        核响应 JSON dict（至少含 `affectedSessionIds`）。旧核若仅返回 Boolean/空 body，
        归一为 `{success, affectedSessionIds: []}`，保证调用方始终拿到对象。

    Raises:
        ValueError: session_id 为空。
        KernelConnectionError: 核不可达或核返回非 2xx。
        KernelTimeoutError: 请求超时。
    """
    if not session_id:
        raise ValueError("session_id 不能为空")

    payload = {"terminal": terminal} if terminal is not None else None
    t_request_ms = int(_time_mod.time() * 1000)
    t_request_perf = _time_mod.perf_counter()
    result = await _request_json("POST", f"/session/{session_id}/abort", json_payload=payload)
    if isinstance(result, dict):
        normalized = result
    else:
        normalized = {"success": bool(result) if result is not None else True, "affectedSessionIds": []}

    # F701 R13.5 P2：A_main_kernel（独立于 F34 `A_main`）。确认来源：
    # ① abort 响应 `confirmedAt`（f39 W1-B2）⇒ 直接采信，不额外请求（opencode 路径逐字不变）；
    # ② strict backend 无 confirmedAt ⇒ 既有 busy 谓词有界轮询（无 sleep 撞概率）。
    t_idle_confirmed_ms = _parse_iso_epoch_ms(normalized.get("confirmedAt"))
    confirm_source: Optional[str] = "abort_response" if t_idle_confirmed_ms is not None else None
    confirm_error: Optional[str] = None
    a_main_kernel_ms: Optional[float] = None
    if confirm_source == "abort_response":
        a_main_kernel_ms = max(0.0, (_time_mod.perf_counter() - t_request_perf) * 1000.0)
    elif _is_strict_backend():
        deadline = _time_mod.monotonic() + A_MAIN_KERNEL_CONFIRM_TIMEOUT_S
        while True:
            try:
                busy = await _fetch_session_busy_full_table(session_id)
            except Exception as exc:  # noqa: BLE001 —— 确认失败不改变 abort 已投递语义
                confirm_error = f"{type(exc).__name__}: {exc}"[:200]
                break
            if not busy:
                confirm_source = "status_poll"
                t_idle_confirmed_ms = int(_time_mod.time() * 1000)
                a_main_kernel_ms = max(0.0, (_time_mod.perf_counter() - t_request_perf) * 1000.0)
                break
            remaining = deadline - _time_mod.monotonic()
            if remaining <= 0:
                confirm_error = "confirm_timeout"
                break
            await asyncio.sleep(min(max(0.0, A_MAIN_KERNEL_POLL_INTERVAL_S), remaining))

    _record_kernel_timing({
        "session_id": session_id,
        "backend": kernel_backend(),
        "t_interrupt_request": t_request_ms,
        "t_interrupt_ack": int(_time_mod.time() * 1000),
        "t_idle_confirmed": t_idle_confirmed_ms,
        "a_main_kernel_ms": a_main_kernel_ms,
        "confirmed": a_main_kernel_ms is not None,
        "confirm_source": confirm_source,
        "confirm_error": confirm_error,
        "timeout_ms": int(A_MAIN_KERNEL_CONFIRM_TIMEOUT_S * 1000),
    })
    return normalized


# ---- 消息投影归一（新 API Array({info, parts}) -> 旧投影 [{id, type, content, time, model}]） ----


def _project_message(item: Any) -> Optional[dict]:
    """把新 API 消息条目 `{info: Session.Message, parts: [...]}` 归一为旧投影条目。

    投影规则（对齐旧 V2 投影与 TS fetchKernelSessionMessages 消费形态）：
    - id ← info.id；type ← info.type；time ← info.time（含 created，单位毫秒）；
      finish ← info.finish（B1.2 add-only，仅 str；缺失不伪造）；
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
    # B1.2（2026-10-29，add-only）：透传 assistant 的 `info.finish`（"tool-calls"/"stop"/
    # "unknown"...）。桥侧 D2 轮询必须用它区分「每步完成」与「回合完成」；不投影时真实
    # 核路径 `finish` 恒为 None，B1 的 finish 分支失效（测试镜像实现陷阱）。
    # 仅 str 才写入；缺失/None/其他类型一律不伪造，保持既有字段与顺序不变。
    finish = info.get("finish")
    if isinstance(finish, str):
        proj["finish"] = finish

    # 2026-12-10（P1 投影鲁棒性地基，add-only）：透传核消息 seq（history 版本源原料）。
    # 仅 int（非 bool）才写入；`:class:`_normalize_prokaryon_message`` 已从核消息灌入。
    seq_val = info.get("seq")
    if isinstance(seq_val, int) and not isinstance(seq_val, bool):
        proj["seq"] = seq_val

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
    # token 用量透传（add-only）：历史 assistant 消息的 usage 经
    # `_normalize_prokaryon_message` 写入 info.tokens，此处原样投影。无则不写。
    tokens = info.get("tokens")
    if isinstance(tokens, dict):
        proj["tokens"] = tokens
    return proj


def _message_created_ms(message: dict) -> float:
    """取投影消息 time.created（毫秒）作为排序 key；缺失视为最旧。"""
    time = message.get("time")
    if isinstance(time, dict):
        created = time.get("created")
        if isinstance(created, (int, float)):
            return float(created)
    return -1.0


# ---- F701 / R13.5 P2 收口（2026-11-13）：prokaryon 历史消息对象 → opencode 数组 ------
# 缺口：prokaryon `GET /session/:id/message` 返回对象
# `{session_id, messages, next_cursor}`（readmodel/query.py list_messages），而 U0 既有
# 解析期望 opencode 数组 `Array({info:..., parts:[...]})`；对象被当非法 → 回退
# `/api/session/:id/message`（prokaryon 无该面）→ 404 抛错。
# 投影只做**真实字段搬运**：缺字段不补（不写 0 / 不造默认），未知 part 类型丢弃。
# `opencode` backend 不进入本投影（既有数组解析逐字不变）。


def _tool_arguments_to_input(arguments: Any) -> Optional[dict]:
    """readmodel `tool_call` part 的 `arguments` → dict。

    - `str`：按 JSON 解析；失败保留原文（`{"raw": ...}`），不吞掉（与桥
      `_DurableToolMapper._parse_input` 同口径）；
    - `dict`：原样返回（V1 复核 B6：历史投影 dict 形态亦须进 `state.input`）；
    - `list`：包一层 `{"raw": [...]}`（与 mapper 对齐）；
    - 其它（None / 标量）：返回 `None`（不注入，保持 r13_5 精确形状）。
    """
    if isinstance(arguments, str):
        try:
            parsed = json.loads(arguments)
        except (ValueError, TypeError):
            return {"raw": arguments}
        return parsed if isinstance(parsed, dict) else {"raw": arguments}
    if isinstance(arguments, dict):
        return arguments
    if isinstance(arguments, list):
        return {"raw": arguments}
    return None


def _normalize_prokaryon_message(item: Any) -> Optional[dict]:
    """prokaryon 单条消息 → opencode `{info, parts}` 形状（供 `_project_message` 复用）。

    映射（来源 readmodel/query.py `list_messages` / `list_parts`）：
    - `message_id` → `info.id`；`role` → `info.role`（`_project_message` 由此得 type）；
    - `created_at_ms`（int）→ `info.time.created`；缺失不写；
    - `parts[]`（`{part_id,type,seq,data}`）→ opencode parts：
      `text`/`reasoning`（data.text / data.time）、`tool_call`（data.name/tool_call_id）、
      `tool_result`（按 tool_call_id 归并为对应 tool 的 state：仅 `ok` 为 bool 时映射
      `completed`/`error`，并透传 data.content 为 state.output）、`step-start`/`step-finish`
      （data/part 的 reason）。未知类型丢弃（不伪造）。
    """
    if not isinstance(item, dict):
        return None

    message_id = item.get("message_id")
    info: dict[str, Any] = {}
    if isinstance(message_id, str) and message_id:
        info["id"] = message_id
    role = item.get("role")
    if isinstance(role, str) and role:
        info["role"] = role
    created = item.get("created_at_ms")
    if isinstance(created, int) and not isinstance(created, bool):
        info["time"] = {"created": created}
    # 2026-12-10（P1 投影鲁棒性地基，add-only）：透传核 per-aggregate 消息 seq，
    # 供 `_project_message` 写入 `proj["seq"]`（history 版本源 / projectionSeq 原料）。
    # 仅 int（非 bool）才写入；缺失/其它类型不伪造（legacy 路径无此字段）。
    raw_seq = item.get("seq")
    if isinstance(raw_seq, int) and not isinstance(raw_seq, bool):
        info["seq"] = raw_seq

    # 新核 assistant 消息的 token 用量在消息级 `data.usage`（execution.py
    # `_append_assistant`）；映射为 opencode tokens 形写入 `info.tokens`（供
    # `_project_message` 透传）。仅当 usage 有效且至少含 prompt_tokens/
    # completion_tokens 时写入，不伪造（无 usage → 不写 tokens）。
    data_obj = item.get("data")
    # A1（2026-12-08）：native `data.model` 映射（镜像桥「单页 compat」
    # u0_http_bridge.py:5051-5062）——分页/快照/子会话路径此前丢 modelId，
    # `_project_message`（:2080-2082）仅在 info.model 为 dict 时产出 proj.model。
    # 仅搬运、不伪造：str(非空) -> {"id": model}；dict -> 原样；缺失/空串/其它 -> 不写。
    native_model = data_obj.get("model") if isinstance(data_obj, dict) else None
    if isinstance(native_model, str):
        if native_model:
            info["model"] = {"id": native_model}
    elif isinstance(native_model, dict):
        info["model"] = native_model
    usage = data_obj.get("usage") if isinstance(data_obj, dict) else None
    if isinstance(usage, dict) and (
            "prompt_tokens" in usage or "completion_tokens" in usage):
        tokens: dict[str, Any] = {}
        if "prompt_tokens" in usage:
            tokens["input"] = usage.get("prompt_tokens")
        if "completion_tokens" in usage:
            tokens["output"] = usage.get("completion_tokens")
        if "reasoning_tokens" in usage:
            tokens["reasoning"] = usage.get("reasoning_tokens")
        cache = usage.get("cache")
        if isinstance(cache, dict):
            tokens["cache"] = cache
        info["tokens"] = tokens

    raw_parts = item.get("parts")
    raw_parts = raw_parts if isinstance(raw_parts, list) else []

    def _payload(part: dict) -> dict:
        payload = part.get("data")
        if isinstance(payload, dict):
            return payload
        # part.text 的 data 可能直接是字符串（projector `_decode_part` 解码失败时的原样）
        if isinstance(payload, str):
            return {"text": payload}
        return {}

    # tool_result 先归并（同 tool_call_id 的调用与结果合成一个 tool part，避免重复 id）
    tool_results: dict[str, dict] = {}
    for part in raw_parts:
        if isinstance(part, dict) and part.get("type") == "tool_result":
            payload = _payload(part)
            call_id = payload.get("tool_call_id")
            if isinstance(call_id, str) and call_id:
                tool_results[call_id] = payload

    parts: list[dict] = []
    for part in raw_parts:
        if not isinstance(part, dict):
            continue
        p_type = part.get("type")
        part_id = part.get("part_id")
        payload = _payload(part)

        def _ids() -> dict:
            out: dict[str, Any] = {"id": part_id}
            if isinstance(message_id, str) and message_id:
                out["messageID"] = message_id
            return out

        if p_type in ("text", "reasoning"):
            proj: dict[str, Any] = {"type": p_type, "text": payload.get("text")}
            proj.update(_ids())
            if p_type == "reasoning":
                proj["time"] = payload.get("time")  # 透传（缺失 = None，不伪造）
            parts.append(proj)
        elif p_type in ("tool_call", "tool"):
            call_id = payload.get("tool_call_id")
            if not (isinstance(call_id, str) and call_id):
                call_id = part_id
            state = payload.get("state")
            result = tool_results.get(call_id) if isinstance(call_id, str) else None
            if result is not None:
                merged: dict[str, Any] = {}
                ok = result.get("ok")
                if isinstance(ok, bool):
                    merged["status"] = "completed" if ok else "error"
                if "content" in result:
                    merged["output"] = result.get("content")
                state = merged or None
            # W2-A：补 state.input——readmodel `tool_call` part 的 `arguments`（JSON 字符串）。
            # 无 state（历史里无 result）时按事实合成：历史里出现即视为已完成，除非有
            # 显式状态字段（`data.status`）。既有 text/reasoning 分支不受影响。
            arguments_input = _tool_arguments_to_input(payload.get("arguments"))
            if isinstance(state, dict):
                state = dict(state)
            else:
                explicit_status = payload.get("status")
                has_explicit_status = isinstance(explicit_status, str) and bool(explicit_status)
                status = explicit_status if has_explicit_status else "completed"
                # 2026-12-10：核在 dispatch 前先落 tool.call，`question` 等待人类期间
                # 没有 tool.result。历史回填不得把「无结果」的 question 判为已完成，
                # 否则切回/刷新后卡进入完成态、失去选项与提交钮（不可答）。仅 question
                # 特判为 pending；其他工具维持「无结果≈已完成」既有历史语义。
                # 变更档：20261210_模块0_question历史回填待答态修复.md
                if (not has_explicit_status
                        and payload.get("name") == "question"
                        and isinstance(arguments_input, dict)
                        and arguments_input.get("questions")):
                    status = "pending"
                state = {"status": status}
            # 源码形态 args 判定必须在 state 重绑后仍可读（payload 未变）。
            _raw_args = payload.get("arguments")
            inject_input = arguments_input is not None and "input" not in state
            # r13_5 冻结形状：含 tool_result 合并、且 `arguments` 为已解析 dict 的
            # tool part 维持 {"status","output"} 精确形状（其 fixture 即此形态）。
            # dict 形态支持（B6）在无 result 合并时注入，兼顾契约红线与缺陷修复。
            if inject_input and result is not None and isinstance(_raw_args, dict):
                inject_input = False
            if inject_input:
                state["input"] = arguments_input
            entry: dict[str, Any] = {
                "type": "tool",
                "tool": payload.get("name"),
                "callID": call_id,
                "id": part_id,
                "state": state,
                "metadata": payload.get("metadata"),
            }
            if isinstance(message_id, str) and message_id:
                entry["messageID"] = message_id
            parts.append(entry)
        elif p_type in ("step-start", "step-finish"):
            reason = payload.get("reason", part.get("reason"))
            proj = {"type": p_type, "reason": reason}
            proj.update(_ids())
            parts.append(proj)
        # 其他类型：丢弃（不伪造 opencode part 形状）
    # F1（2026-12-08）：A1 事件模型下 user 消息只写 rm_message.content、parts 为空
    # （readmodel/test_readmodel.py:793 断言 A1 user parts==[]）。消费侧在「无任何
    # text part」时用消息级 content 合成一条 text part，避免历史用户消息召回成空泡。
    # user → 头部；assistant → 末尾；已有 text part 的行为完全不变；空/纯空白不伪造。
    if not any(isinstance(p, dict) and p.get("type") == "text" for p in parts):
        role_obj = info.get("role")
        content_obj = item.get("content")
        synth_text: Optional[str] = None
        if isinstance(content_obj, str) and content_obj.strip():
            synth_text = content_obj
        # 2026-12-10 修复（#2）：parts 形消息 content 为空——正文仅落消息级 data.parts
        # （readmodel 对 user 恒 0 条 rm_part，message.user 事件 text 字段为 None）。
        # 回退拼接 data.parts 的 text，避免历史用户消息召回成空泡。
        if synth_text is None and isinstance(data_obj, dict):
            msg_parts = data_obj.get("parts")
            if isinstance(msg_parts, list):
                chunks = [
                    str(p.get("text"))
                    for p in msg_parts
                    if isinstance(p, dict)
                    and (p.get("type") in (None, "", "text"))
                    and isinstance(p.get("text"), str) and p.get("text").strip()
                ]
                if chunks:
                    synth_text = "".join(chunks)
        if role_obj in ("user", "assistant") and synth_text:
            synth: dict[str, Any] = {"type": "text", "text": synth_text}
            if isinstance(message_id, str) and message_id:
                synth["messageID"] = message_id
            if role_obj == "user":
                parts.insert(0, synth)
            else:
                parts.append(synth)
    return {"info": info, "parts": parts}


def _project_prokaryon_messages(body: Any) -> list[KernelMessage]:
    """prokaryon `{messages:[...]}` → 旧投影列表（最新在前；空/非法 → []）。"""
    raw = body.get("messages") if isinstance(body, dict) else None
    if not isinstance(raw, list):
        return []
    projected: list[dict] = []
    for item in raw:
        normalized = _normalize_prokaryon_message(item)
        if normalized is None:
            continue
        proj = _project_message(normalized)
        if proj is not None:
            projected.append(proj)
    projected.sort(key=_message_created_ms, reverse=True)
    return projected


# F2（2026-12-08）：strict 后端历史分页上限。内核单页 limit 最大 200
# （readmodel/query.py `_MAX_LIMIT=200`），25 页 × 200 = 5000 条封顶；防无界翻页
# 与失控脚本（AGENTS §4.16）。
_HISTORY_PAGE_LIMIT = 200
_HISTORY_MAX_PAGES = 25


def _coerce_history_cursor(value: Any) -> Optional[int]:
    """分页 cursor 归一：接受 int（非 bool）或十进制数字 str（可带负号，strip 后判断）。

    核 router shard/raw-replay 路径返回 str（execution.py:4001 / router.py:1855），
    readmodel 返回 int（query.py:242）；HTTP 边界后续统一为 str，故适配器两者都接受，
    统一转 int。非法/空/布尔/非十进制数字 → None（视为无下一页）。
    """
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return None
        try:
            return int(text, 10)
        except ValueError:
            return None
    return None


async def _fetch_prokaryon_messages_paged(session_id: str) -> list[KernelMessage]:
    """strict（prokaryon）分页读取全部历史消息（F2，2026-12-08）。

    内核 `GET /session/:id/message` 默认 limit=50（session/http_api.py:993；
    readmodel/query.py `list_messages` 按 seq ASC 取前 limit），长会话会漏掉最近
    轮次。此处按 `after_seq`/`limit=` 逐页读取，按 `next_cursor`（= 本页末条 seq）
    续页，合并后统一交 `_project_prokaryon_messages`（按 created desc 排序）。

    有界与止损：最多 `_HISTORY_MAX_PAGES` 页 / 共 5000 条；游标接受 int 或数字 str
    （`_coerce_history_cursor` 归一），非法/空/布尔/非数字、不回退前进（stall）或
    重复即停。非法 body（非 dict / 缺 messages）→ 已合并部分照常投影（空则 []），
    保持旧投影「空/非法结构 → []」语义。
    """
    after_seq = -1
    merged: list = []
    seen_cursors: set[int] = set()
    max_messages = _HISTORY_MAX_PAGES * _HISTORY_PAGE_LIMIT
    for _ in range(_HISTORY_MAX_PAGES):
        body = await _request_json(
            "GET", f"/session/{session_id}/message",
            params={"after_seq": after_seq, "limit": _HISTORY_PAGE_LIMIT},
        )
        raw = body.get("messages") if isinstance(body, dict) else None
        if not isinstance(raw, list):
            break
        merged.extend(raw)
        if len(merged) >= max_messages:
            break
        next_cursor = _coerce_history_cursor(body.get("next_cursor"))
        if next_cursor is None or next_cursor <= after_seq or next_cursor in seen_cursors:
            break
        seen_cursors.add(next_cursor)
        after_seq = next_cursor
    return _project_prokaryon_messages({"messages": merged})


async def fetch_session_messages(session_id: str) -> list[KernelMessage]:
    """读取会话历史消息（opencode 是消息唯一真相源，Cherry 不存副本）。

    对应 HTTP 路径：GET /session/:sessionID/message（experimental HttpApi
    session.messages；返回直接数组 Array({info: Session.Message, parts: [...]})，
    无 {data} 包裹）。按「消息投影归一」转换为旧投影列表 [{id, type, content,
    time, model}]；顺序保持旧投影一致「最新在前（倒序）」——TS
    fetchKernelSessionMessages 假设倒序后 reverse 转正序，按 time.created 降序输出。
    核返回空/非法结构时返回空列表。

    strict（prokaryon）分支按 after_seq/limit 分页读取全部历史（见
    `_fetch_prokaryon_messages_paged`）；legacy（非 strict）路径逐字不变。

    Raises:
        ValueError: session_id 为空。
        KernelConnectionError: 核不可达或核返回非 2xx。
        KernelTimeoutError: 请求超时。
    """
    if not session_id:
        raise ValueError("session_id 不能为空")

    if _is_strict_backend():
        # strict（prokaryon）：分页读取全部历史——内核默认 limit=50 会截断长会话最近
        # 轮次；异常/404/网络语义不变（仍上抛，不回退无该面的旧 API）。
        return await _fetch_prokaryon_messages_paged(session_id)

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


async def _fetch_session_busy_full_table(session_id: str) -> bool:
    """旧全表 busy 读（`GET /session/status`，逐字保留）。

    用途：opencode legacy 后端 / `EUREKA_BUSY_DIRECTED=0` 回退，以及
    `interrupt_session` 的 A_main_kernel 有界确认轮询（该路径的 `status_poll`
    计时语义被 `test_u0_kernel_backend_r13_5` 钉定，保持全表轮询）。
    """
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


async def fetch_session_busy(session_id: str) -> bool:
    """查询单会话是否仍在处理（busy）。

    **C1 / G13（F702）——busy 定向读**：默认（prokaryon strict 后端）从全表
    `GET /session/status`（O(N) 聚合，N=103 时 ≈4842B / 103 条记录）改为**按会话
    定向** `GET /session/{id}/state`（单会话 canonical 帧 ≈392B / query_count=1）。
    语义不变：busy ⇔ `state == "busy"`（等价旧 `type != "idle"`；terminal / idle
    均非 busy）。会话不存在（404）→ False（核重启后旧会话静默消失识别信号保留）。

    边界（INV-B-1）：A2 的 canonical `/state` 仍是核权威；本函数仅派生 busy 谓词，
    **不用于终止 / lease 裁决**（readmodel 派生值亦不在此使用）。

    回退：非 prokaryon（opencode legacy）后端，或 `EUREKA_BUSY_DIRECTED=0`
    → 旧全表 `GET /session/status` 路径（`_fetch_session_busy_full_table`）逐字保留。

    Raises:
        ValueError: session_id 为空。
        KernelConnectionError: 核不可达或核返回非 2xx（404 按语义返回 False）。
        KernelTimeoutError: 请求超时。
        KernelShapeError: 响应形状漂移（fail-closed）。
    """
    if not session_id:
        raise ValueError("session_id 不能为空")
    directed = _is_strict_backend() and (
        (os.environ.get("EUREKA_BUSY_DIRECTED") or "").strip().lower()
        not in ("0", "false", "off", "no")
    )
    if directed:
        frame = await _request_json(
            "GET", f"/session/{session_id}/state", not_found_ok=True)
        if frame is None:
            # 404：会话不在核状态表 = 核重启后旧会话消失 → 非 busy（识别信号保留）。
            return False
        if not isinstance(frame, dict):
            # 形状漂移 fail-closed（不得当作「不繁忙」）
            raise KernelShapeError(
                f"GET /session/{{id}}/state 响应体形状漂移（应 object）: {type(frame).__name__}")
        state = frame.get("state")
        if isinstance(state, str):
            return state == "busy"
        # 兼容旧核/测试若把 status 对象表返回到该路径：仅当**确含 session_id 键**才按旧表语义解析。
        if session_id in frame:
            info = frame[session_id]
            if not isinstance(info, dict):
                raise KernelShapeError(
                    f"GET /session/{{id}}/state 缺 state 且条目形状漂移（session={session_id}）: "
                    f"{type(info).__name__}")
            return info.get("type") != "idle"
        # 缺 state 且非旧表形态 → 形状漂移 fail-closed（不得静默当「不繁忙」/ idle）。
        raise KernelShapeError(
            f"GET /session/{{id}}/state 缺 state 且非旧表形态（形状漂移）: keys={sorted(frame)[:5]}")
    return await _fetch_session_busy_full_table(session_id)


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
        if _is_strict_backend():
            # f45 P3：prokaryon CreateInput 要求 `{provider, model_id}`；旧实现把 str
            # 映射成 `{"id": model}`（opencode Model.Ref 形状）⇒ prokaryon 400。
            coerced = _parse_str_model(model)
            if coerced is None:
                # 无 provider 前缀：借默认 provider，保留用户给的 model_id；无默认则
                # 不伪造（保留核 400 透传）。
                injected = _default_kernel_model()
                if injected is not None:
                    coerced = {"provider": injected["provider"],
                               "model_id": model.strip()}
            if coerced is not None:
                payload["model"] = coerced
        else:
            # opencode 路径逐字不变（`{id, providerID}` 形状）。
            payload["model"] = {"id": model}
    elif isinstance(model, dict) and model:
        payload["model"] = model
    elif _is_strict_backend():
        # F701（2026-11-17）：prokaryon 的 POST /session 要求 model 必填；治理 spawn
        # （Geass/Homura/GN-004 等）不带 model ⇒ 缺省/空/非法类型时注入
        # `EUREKA_KERNEL_DEFAULT_MODEL` 解析值（{provider, model_id}）。
        # 无配置/格式非法 → 不注入（保留核 400 透传，不伪造）；opencode 逐字不变。
        injected = _default_kernel_model()
        if injected is not None:
            payload["model"] = injected
            logger.debug(
                "[DBG] spawn_subagent 注入缺省 model：backend=%s model_injected=true model=%s",
                kernel_backend(),
                {k: injected.get(k) for k in ("provider", "model_id")})
    parent_id = config.get("parentID")
    if isinstance(parent_id, str) and parent_id:
        # prokaryon 的 parentID 契约（`modules/模块i_EurekaProkaryon/session/ids.py:9`）：
        # `SESSION_RE = ^ses_[a-z0-9]{20,32}$`。`ses_` 前缀不等于合法——旧 opencode 式 id
        # （含大写，如 `ses_e18fd0690ffeS4ELh6us3M0Qsk`）实测 400 `parentID 格式非法`。
        _prok_id_ok = (
            parent_id.startswith("ses_")
            and 20 <= len(parent_id) - 4 <= 32
            and all(("a" <= c <= "z") or ("0" <= c <= "9") for c in parent_id[4:])
        )
        if _is_strict_backend() and not _prok_id_ok:
            # F701（2026-11-17）：治理 spawn 传入的 **Cherry session id**（`session_...`）或
            # 旧式 opencode id 均非 prokaryon 合法 kernel id ⇒ 不发送该字段
            # （否则 400 `parentID 格式非法`）。
            # residual：prokaryon 侧该治理子会话暂为根（内核树少一层）；Cherry 左栏归属
            # 仍由 governance_consumer 的本地 `registerChildSession`（Cherry parent）承担，
            # 不受影响。opencode 路径逐字不变（任何非空 str 原样发送）。
            _prefix = (parent_id.split("_", 1)[0] + "_") if "_" in parent_id else "<no-underscore>"
            # FIX（2026-11-18，20261118_模块0_治理child父锚随核session持久化.md）：
            # 父 Cherry 锚随核 session 持久化——不伪造 kernel parentID，改由
            # metadata.parentCherryId 承载；核 session.created.info.metadata 投影后，
            # 镜像登记可在 SSE 丢弃时经读面（reconcile/heal/fetch）自愈父锚。
            _metadata = config.get("metadata")
            merged_metadata = dict(_metadata) if isinstance(_metadata, dict) else {}
            merged_metadata["parentCherryId"] = parent_id
            payload["metadata"] = merged_metadata
            logger.debug(
                "[DBG] spawn_subagent 省略 parentID：backend=%s parent_omitted=true parent_prefix=%s "
                "parentCherryId_persisted=true",
                kernel_backend(), _prefix)
        else:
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
    # F701-a：SSE 流活性时间戳（任意行，含 `: hb` 注释/event/id 行）。用于桥侧
    # 区分「流活着但回合暂无领域帧」与「流真死」——后者才允许判 kernel_frame_stall 重连。
    last_stream_activity_monotonic: float = 0.0

    def _touch_stream_activity(self, _line: str) -> None:
        self.last_stream_activity_monotonic = time.monotonic()

    async def aiter(self) -> AsyncIterator[Event]:
        """迭代核事件（轻量 SSE 帧解析，与 subscribe_events 同构）。"""
        async for event in _iter_sse_events(
                self.response, on_line=self._touch_stream_activity):
            yield event

    async def aiter_raw(self) -> AsyncIterator[Event]:
        """迭代核**原生** durable 行（R15 W1-E6；不归一/不映射）。

        `/api/event`（prokaryon store-tail）产出
        `{event_id, aggregate_id, seq, type, data, durable, appended_at_ms}`；
        调用方（桥）据此构造 canonical terminal 帧，不经过 compat v1 语义映射。
        """
        async for event in _iter_sse_raw(
                self.response, on_line=self._touch_stream_activity):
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
    if _is_strict_backend():
        # F701 R13.5 P2：strict 前置门（缺 base / base 不健康 ⇒ 网络之前 fail-closed）。
        await _ensure_strict_ready()
    client = _get_shared_client(SSE_TIMEOUT, KERNEL_SSE_LIMITS)
    request = client.build_request("GET", "/event")

    try:
        response = await client.send(request, stream=True)
    except httpx.PoolTimeout as exc:
        # W8 ③：池等待超时独立分支（须早于 TimeoutException——PoolTimeout 是其子类）
        raise _sse_pool_timeout_error(exc) from exc
    except httpx.TimeoutException as exc:
        mark_strict_kernel_channel_unknown()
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
            mark_strict_kernel_channel_unknown()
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


async def connect_native_event_stream(
    *,
    session_id: Optional[str] = None,
    after_seq: Optional[int] = None,
    last_event_id: Optional[str] = None,
    tail: bool = False,
) -> EventStreamHandle:
    """建立核**原生** durable 事件流（`GET /api/event`；R15 W1-E6）。

    源码锚点：`模块i_EurekaProkaryon/session/http_api.py:598-686`（store-tail SSE）。
    帧为原生 durable 行 `{event_id, aggregate_id, seq, type, data, durable,
    appended_at_ms}`——保留 envelope 的 `seq/appended_at_ms`，供桥侧构造 canonical
    terminal 帧；**不参与** compat v1 语义映射（调用方用 `aiter_raw`）。

    语义：与 `connect_event_stream` 同错误映射（非 2xx fail-closed）；不含就绪屏障
    （桥侧就绪性仍由 compat `/event` 承载，原生通道是增量面）。

    R15 W1-E10 + E9：cursor 透传（**不得猜语义**）——
      - **单会话**（`session_id` 非空）：核真实支持 `after_seq`（严格大于）与
        `Last-Event-ID`（锚点必须存在），见 `http_api.py:650-663/757`；
      - **全局**（`session_id` 为空，`/api/event` 原生流）：E9 起支持
        `Last-Event-ID`（`resolve_event_cursor` 锚点；不存在 -> 400，不静默 0 回放）
        与 `after_seq`（**新** aggregate 的 floor；各会话 seq 独立，不适用单一
        seq 的 +1 连续断言），响应头 `X-Eureka-Sse-Cursor-Mode` 标注
        `full/tail/last-event-id/after-seq`，见 `http_api.py:640-728`。
      - 旧核（无 E9）会忽略全局 cursor -> 调用方必须以桥侧 cursor 过滤兜底。
    """
    if session_id is not None and not isinstance(session_id, str):
        raise ValueError("session_id 必须是字符串")
    if after_seq is not None:
        if isinstance(after_seq, bool) or not isinstance(after_seq, int) or after_seq < -1:
            raise ValueError("after_seq 必须是 >= -1 的整数")
    if last_event_id is not None and not isinstance(last_event_id, str):
        raise ValueError("last_event_id 必须是字符串")
    if _is_strict_backend():
        await _ensure_strict_ready()
    client = _get_shared_client(SSE_TIMEOUT, KERNEL_SSE_LIMITS)
    params: dict = {}
    if session_id:
        params["session_id"] = session_id
    if after_seq is not None:
        params["after_seq"] = str(int(after_seq))
    if tail:
        # additive：显式 tail（仅全局流；内核 http_api 对已有会话取 head 快照起读，
        # 不回放历史；新 aggregate 仍从 seq 0 送达）。
        params["tail"] = "1"
    headers = {"Last-Event-ID": last_event_id} if last_event_id else None
    request = client.build_request(
        "GET", "/api/event", params=params or None, headers=headers)
    try:
        response = await client.send(request, stream=True)
    except httpx.PoolTimeout as exc:
        raise _sse_pool_timeout_error(exc) from exc
    except httpx.TimeoutException as exc:
        mark_strict_kernel_channel_unknown()
        raise _sse_connect_timeout_error(f"原生 SSE 连接/首帧超时: {exc}") from exc
    except httpx.HTTPError as exc:
        mark_strict_kernel_channel_down()
        raise KernelConnectionError(f"原生 SSE 连接失败: {exc}") from exc
    if response.status_code >= 400:
        body = (await response.aread()).decode("utf-8", "replace")[:500]
        await response.aclose()
        raise KernelConnectionError(
            f"核 /api/event 返回错误状态: HTTP {response.status_code} {body}")
    mark_kernel_channel_up()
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


async def _iter_sse_raw(
    response: httpx.Response, *, on_line: "Optional[Callable[[str], None]]" = None
) -> AsyncIterator[Event]:
    """原始 SSE 帧解析（R15 W1-E6）：按行分帧、聚合 data 行、JSON 解码后原样产出。

    与 `_iter_sse_events` 共用解析逻辑，但**不做** `_normalize_event` / `_map_v1_event`
    归一。`on_line` 每读一行回调一次（含注释/event/id 行），供上层判定流活性
    （`: hb` 心跳即流活着，但不产出事件）。
    """
    data_lines: list[str] = []
    async for line in response.aiter_lines():
        if on_line is not None:
            try:
                on_line(line)
            except Exception:  # noqa: BLE001 —— 活性回调失败不影响事件解析
                pass
        if line == "":
            if data_lines:
                event = _decode_event("\n".join(data_lines))
                if event is not None:
                    yield event
                data_lines = []
        elif line.startswith("data:"):
            data_lines.append(line[len("data:"):].lstrip())
        # 其余行（注释/event:/id:/retry:）忽略
    if data_lines:
        event = _decode_event("\n".join(data_lines))
        if event is not None:
            yield event


async def _iter_sse_events(
    response: httpx.Response, *, on_line: "Optional[Callable[[str], None]]" = None
) -> AsyncIterator[Event]:
    """轻量 SSE 帧解析器：按空行分帧，聚合 data: 行，解析 JSON 事件。

    兼容 `\n\n` 与 `\r\n\r\n` 帧分隔；忽略注释行（:）与 event/id/retry 行；
    非 JSON 帧记日志并跳过（不 yield、不中断流）。每帧经 _normalize_event
    归一化后产出（properties → data；server.heartbeat 过滤不 yield）。
    """
    # D10（2026-09-24）：per-stream called 去重集合——每条核订阅（= 每个 /api/event
    # 客户端，桥接多客户端扇出）独立去重；不用模块级全局（先到的流会抢发 called、
    # 后到的流被吞，订阅者间行为不确定，活测实证见 evidence/T75/d10_fix/）。
    stream_called_seen: set[str] = set()
    async for event in _iter_sse_raw(response, on_line=on_line):
        normalized = _normalize_event(event)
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


def _map_assistant_message(event: Event, data: dict) -> list[Event]:
    """新核 durable `message.assistant` -> `session.next.step.ended`（token/时间/身份帧）。

    data 形状（execution.py `_append_assistant`）：
      {message_id, role:"assistant", created_at_ms, text, model,
       usage:{prompt_tokens, completion_tokens, total_tokens, reasoning_tokens?, cache?},
       latency_ms, http_status, tool_calls:[...], tool_intent, ttft_ms, stream, chunks, ...}
    冻结契约（变更档 20261129_模块0_新核GUI显示链路修复）：
      tokens.input = usage.prompt_tokens；tokens.output = usage.completion_tokens；
      tokens.reasoning = usage.reasoning_tokens（有则写，无则省略，不写 0 除非确为 0）；
      cache 有则透传；finish = "tool-calls"（tool_calls 非空）否则 "stop"；
      time.completed = created_at_ms；messageID = message_id（回退 messageID）；
      cost 无 cost 字段则省略；sessionID = data.sessionID。
    message.user 不在此映射（保持原样透传）。
    """
    usage = data.get("usage") if isinstance(data.get("usage"), dict) else {}
    tokens: dict[str, Any] = {}
    if "prompt_tokens" in usage:
        tokens["input"] = usage.get("prompt_tokens")
    if "completion_tokens" in usage:
        tokens["output"] = usage.get("completion_tokens")
    if "reasoning_tokens" in usage:
        tokens["reasoning"] = usage.get("reasoning_tokens")
    cache = usage.get("cache")
    if isinstance(cache, dict):
        tokens["cache"] = cache

    tool_calls = data.get("tool_calls")
    finish = "tool-calls" if isinstance(tool_calls, list) and tool_calls else "stop"

    payload: dict[str, Any] = {
        "sessionID": data.get("sessionID"),
        "finish": finish,
        "tokens": tokens,
        "time": {"completed": data.get("created_at_ms")},
    }
    cost = data.get("cost")
    if cost is not None:
        payload["cost"] = cost
    message_id = data.get("message_id")
    if not (isinstance(message_id, str) and message_id):
        message_id = data.get("messageID")
    payload["messageID"] = message_id
    return [_mk_mapped_event("session.next.step.ended", payload, event)]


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


# ---- TX-MAP（F701-a W10，2026-11-16）：terminal -> 单一 compat idle + additive terminal --
# 背景：核 compat 层把 `session.terminal` 映射为 `session.idle`（载荷在 properties/data）；
# 原 `_map_v1_event` 的 `session.idle` 分支只产 {sessionID,status}，terminal 字段全丢；
# `session.terminal` 无分支，走默认透传。BP-3 桥侧期望 compat `session.idle` + additive
# `terminal`（字段形状对齐 u0_http_bridge._bp3_compat_terminal / _bp3_compat_idle_frame）。
# 约定（与 BP-3 一致）：单一 compat 输出——不得同时发原始 `session.terminal` 与 compat
# idle；缺 V2 必需字段 fail-closed（不伪造 confirmed）；post-terminal 不投影。
# R15（2026-11-18）：终止作用域改为 run 级——键 = `(session_id, run_id)`，run_id =
# `"rs<run_start_seq>"`（桥侧 BP-4 起点经 provider 注入）。run 身份不可判定（无起点 /
# 事件无 seq / 属于上一 run）时**不按 session 封口**，只按 `terminal_event_id` 去重。
_TERMINAL_COMPAT_MAX_SESSIONS = 10000
# R15：terminal 作用域键 = `(session_id, run_id)`；run_id = `"rs<run_start_seq>"`
# （桥侧 BP-4 起点，经 `_set_run_scope_provider` 注入）或 None（不可判定）。
_terminal_compat_terminated: dict[tuple, str] = {}
# run 身份不可判定时只按 terminal_event_id 去重（有界），不得按 session 封口。
_terminal_compat_terminal_ids: dict[str, None] = {}
_run_scope_provider: Optional[Callable[[str], Optional[int]]] = None

# `session.idle` 载荷出现任一键即视为 terminal 载荷（V2 增强 idle / compat 终止事件）。
# 旧 opencode `session.idle` 只带 sessionID/status，不命中。
_TERMINAL_PAYLOAD_MARKERS = (
    "terminal",
    "terminal_seq",
    "terminal_id",
    "terminal_event_id",
    "terminal_reason",
    "terminal_confirmed",
    "transaction_id",
    "idempotency_key",
    "scope_kind",
    "scope_digest",
    "cascade_policy",
    "confirmed_at",
    "accepted_at",
    "fencing_token",
)

# R15 W1-E6：terminal 标记但 envelope 不完整 -> 显式诊断（禁止静默降级为普通 idle）。
# 类型字符串与桥侧 `_BP3_PROJECTION_UNAVAILABLE_TYPE` 同值；单向依赖（适配层不 import 桥）。
TERMINAL_PROJECTION_UNAVAILABLE_TYPE = "bridge.terminal_projection_unavailable"
_TERMINAL_DIAG_MAX_IDS = 10000
# 诊断按 terminal 事件 id 有界去重：compat 全局流重连会回放历史 terminal，
# 同一事件不重复刷屏（仅观测面，不承载状态）。
_terminal_diag_seen: dict[str, None] = {}


def _set_run_scope_provider(fn: Optional[Callable[[str], Optional[int]]]) -> None:
    """注入 run 起点读取面（桥侧 `_bp4_run_start_seq_get`；单向依赖，适配层不回读桥）。"""
    global _run_scope_provider
    _run_scope_provider = fn if callable(fn) else None


def _terminal_compat_run_id(session_id: str, event: Event,
                            data: dict) -> Optional[str]:
    """事件所属 run 标识（`"rs<run_start_seq>"`）；不可判定 -> None（契约 A/D）。

    判定 = 「事件 seq 严格大于 provider 返回的当前 run 起点」；无 provider /
    起点为 None / 事件无合法 seq / seq <= 起点 一律 None（不得据此封口 session）。
    """
    if not session_id or _run_scope_provider is None:
        return None
    try:
        run_start = _run_scope_provider(session_id)
    except Exception:  # noqa: BLE001 —— provider 故障 = 不可判定（不猜）
        return None
    if not _tx_is_int(run_start):
        return None
    seq = _terminal_compat_seq(event, data)
    if seq is None or seq <= int(run_start):
        return None
    return f"rs{int(run_start)}"


def _terminal_compat_reset() -> None:
    """清空有界终止登记（测试 / 诊断面；不影响既有映射）。"""
    _terminal_compat_terminated.clear()
    _terminal_compat_terminal_ids.clear()
    _terminal_diag_seen.clear()


def _terminal_diag_once(key: Optional[str]) -> bool:
    """诊断帧有界去重：返回 True = 首次（应发），False = 已发过（跳过）。"""
    if not key:
        return True
    if key in _terminal_diag_seen:
        return False
    _terminal_diag_seen[key] = None
    while len(_terminal_diag_seen) > _TERMINAL_DIAG_MAX_IDS:
        _terminal_diag_seen.pop(next(iter(_terminal_diag_seen)), None)
    return True


def _terminal_compat_failure_reason(event: Event, data: dict) -> str:
    """compat terminal 载荷不可投影的显式原因（fail-closed；不猜、不补）。"""
    if not _terminal_compat_session_id(event, data):
        return "缺 session 标识"
    if _terminal_compat_seq(event, data) is None:
        return "缺 seq/terminal_seq"
    if not _terminal_compat_event_id(event, data):
        return "缺 event_id/terminal_event_id"
    raw = _terminal_compat_raw(event, data)
    if raw is None:
        return "confirmed_at 不可得（accepted_at 不得充当 confirmed）"
    try:
        _tx_terminal_view_from_event(_terminal_compat_session_id(event, data) or "", raw)
    except Exception as exc:  # noqa: BLE001 —— TX 投影失败一律 fail-closed
        return f"TX 投影不可用: {type(exc).__name__}: {exc}"
    return "terminal 投影不可用（未分类）"


def _terminal_unavailable_frame(event: Event, data: dict, reason: str) -> Event:
    """显式 fail-closed 诊断帧（**不含** status / terminal additive，不可清 busy）。

    R15 W1-E6：替代旧 `_map_v1_event` 的静默降级 `{sessionID,status:"idle"}`。
    """
    session_id = _terminal_compat_session_id(event, data)
    event_id = _terminal_compat_event_id(event, data)
    seq = _terminal_compat_seq(event, data)
    frame_id = event_id or (f"seq:{seq}" if seq is not None else None)
    return {
        "id": frame_id,
        "type": TERMINAL_PROJECTION_UNAVAILABLE_TYPE,
        "sessionID": session_id,
        "source_type": "session.terminal",
        "source_event_id": event_id,
        "seq": seq,
        "reason": reason,
        "fail_closed": True,
        "confirmed": False,
        "diagnostic": True,
        "data": {
            "sessionID": session_id,
            "source_type": "session.terminal",
            "reason": reason,
            "fail_closed": True,
            "confirmed": False,
            "diagnostic": True,
        },
    }


def _terminal_compat_terminal_seen(event_id: Optional[str]) -> bool:
    return bool(event_id) and event_id in _terminal_compat_terminal_ids


def _terminal_compat_terminal_add(event_id: Optional[str]) -> None:
    if not event_id or event_id in _terminal_compat_terminal_ids:
        return
    _terminal_compat_terminal_ids[event_id] = None
    while len(_terminal_compat_terminal_ids) > _TERMINAL_COMPAT_MAX_SESSIONS:
        _terminal_compat_terminal_ids.pop(
            next(iter(_terminal_compat_terminal_ids)), None)


def _terminal_compat_mark(session_id: str, run_id: Optional[str],
                          event_id: Optional[str]) -> None:
    """登记已投影 terminal 的 `(session, run)`（有界 FIFO，防无界增长）。"""
    _terminal_compat_terminal_add(event_id)
    key = (session_id, run_id)
    if key in _terminal_compat_terminated:
        # run 不可判定下的新终止事件：刷新基线（不重复占用有界容量）。
        _terminal_compat_terminated[key] = event_id or ""
        return
    _terminal_compat_terminated[key] = event_id or ""
    while len(_terminal_compat_terminated) > _TERMINAL_COMPAT_MAX_SESSIONS:
        _terminal_compat_terminated.pop(
            next(iter(_terminal_compat_terminated)), None)


def _terminal_compat_is_payload(data: dict) -> bool:
    return any(data.get(key) is not None for key in _TERMINAL_PAYLOAD_MARKERS)


def _terminal_compat_session_id(event: Event, data: dict) -> Optional[str]:
    for source in (data, event):
        for key in ("sessionID", "session_id", "aggregate_id"):
            value = source.get(key)
            if isinstance(value, str) and value:
                return value
    additive = data.get("terminal")
    if isinstance(additive, dict):
        value = additive.get("session_id")
        if isinstance(value, str) and value:
            return value
    return None


def _terminal_compat_event_id(event: Event, data: dict) -> Optional[str]:
    for source in (event, data):
        for key in ("event_id", "id", "terminal_event_id"):
            value = source.get(key)
            if isinstance(value, str) and value:
                return value
    return None


def _terminal_compat_seq(event: Event, data: dict) -> Optional[int]:
    for source in (event, data):
        for key in ("seq", "terminal_seq"):
            value = source.get(key)
            if _tx_is_int(value) and value >= 0:
                return int(value)
    return None


def _terminal_compat_iso_to_ms(value: Any) -> Optional[int]:
    """RFC3339 UTC -> epoch ms（仅用于 compat 附加字段；不可解析返回 None，不猜）。"""
    if not isinstance(value, str) or not value:
        return None
    text = value.strip()
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    try:
        parsed = _datetime_cls.fromisoformat(text)
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return int(parsed.timestamp() * 1000)


def _terminal_compat_raw(event: Event, data: dict) -> Optional[dict]:
    """归一化事件 -> V2 `session.terminal` envelope（供 TX 单一投影复用）。

    `confirmed_at`：显式优先；缺失时由 envelope `appended_at_ms` 派生；两者皆无 ->
    None（fail-closed；`accepted_at` 永不充当 confirmed）。
    """
    session_id = _terminal_compat_session_id(event, data)
    event_id = _terminal_compat_event_id(event, data)
    seq = _terminal_compat_seq(event, data)
    if not session_id or not event_id or seq is None:
        return None
    raw_data = dict(data)
    explicit = raw_data.get("confirmed_at")
    if not (isinstance(explicit, str) and explicit):
        appended = event.get("appended_at_ms")
        if not _tx_is_int(appended):
            appended = raw_data.get("appended_at_ms")
        derived = _tx_iso_from_ms(appended)
        if not derived:
            return None
        raw_data["confirmed_at"] = derived
    fencing = event.get("fencing_token")
    if not _tx_is_int(fencing):
        fencing = raw_data.get("fencing_token")
    raw = {
        "schema_version": event.get("schema_version", raw_data.get("schema_version", 1)),
        "event_id": event_id,
        "aggregate_id": session_id,
        "seq": seq,
        "type": "session.terminal",
        "durable": True,
        "fencing_token": fencing,
        "data": raw_data,
    }
    appended = event.get("appended_at_ms")
    if not _tx_is_int(appended):
        appended = raw_data.get("appended_at_ms")
    if _tx_is_int(appended):
        raw["appended_at_ms"] = appended
    return raw


def _terminal_compat_frame(event: Event, data: dict, terminal: dict) -> dict:
    """compat `session.idle` + additive `terminal`（形状对齐 BP-3 `_bp3_compat_idle_frame`）。"""
    session_id = _terminal_compat_session_id(event, data) or terminal.get("session_id")
    event_id = terminal.get("terminal_event_id") or _terminal_compat_event_id(event, data)
    seq = terminal.get("seq")
    if not _tx_is_int(seq):
        seq = _terminal_compat_seq(event, data)
    confirmed_at = terminal.get("confirmed_at")
    if not (isinstance(confirmed_at, str) and confirmed_at):
        confirmed_at = data.get("confirmed_at")
    return {
        "id": event_id,
        "event_id": event_id,
        "type": "session.idle",
        "source_type": "session.terminal",
        "sessionID": session_id,
        "aggregate_id": session_id,
        "seq": seq,
        "durable": True,
        "terminal_reason": terminal.get("reason"),
        "terminal_event_id": event_id,
        "confirmed_at": confirmed_at,
        "data": {
            "sessionID": session_id,
            "status": "idle",
            "seq": seq,
            "terminal_reason": terminal.get("reason"),
            "terminal_event_id": event_id,
            "confirmed_at": confirmed_at,
            "terminal_confirmed": terminal.get("confirmed") is True,
            "terminal": terminal,
        },
        "terminal": terminal,
    }


def _map_terminal_compat(event: Event, data: dict) -> Optional[list[Event]]:
    """terminal 载荷 -> 单一 compat idle；不可投影 -> None（调用方回退既有行为）。"""
    session_id = _terminal_compat_session_id(event, data)
    if not session_id:
        return None
    # run 身份不可判定时也要 exactly-once：同一 terminal_event_id 不重复投影（契约 B/D）。
    terminal_event_id = _terminal_compat_event_id(event, data)
    if _terminal_compat_terminal_seen(terminal_event_id):
        logger.debug("[DBG] 重复 terminal 不重复投影 session=%s event=%s",
                     session_id, terminal_event_id)
        return []
    additive = data.get("terminal")
    if isinstance(additive, dict):
        # 既有 additive terminal 逐字保留（不重投影、不二次解释）
        terminal = dict(additive)
        confirmed_at_source = "event.terminal.confirmed_at"
    else:
        raw = _terminal_compat_raw(event, data)
        if raw is None:
            return None
        try:
            view = _tx_terminal_view_from_event(session_id, raw)
        except Exception as exc:  # noqa: BLE001 —— TX 投影失败一律 fail-closed
            logger.debug("[DBG] terminal compat 投影失败（fail-closed）: %s", exc)
            return None
        explicit = data.get("confirmed_at")
        confirmed_at_source = (
            "event.confirmed_at" if isinstance(explicit, str) and explicit
            else "envelope.appended_at_ms")
        terminal = dict(view)
        terminal.update({
            "event_id": raw["event_id"],
            "terminal_seq": raw["seq"],
            "terminal_reason": view.get("reason"),
            "confirmed_at": raw["data"]["confirmed_at"],
            "confirmed_at_source": confirmed_at_source,
            "accepted_at_ms": _terminal_compat_iso_to_ms(view.get("accepted_at")),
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
    frame = _terminal_compat_frame(event, data, terminal)
    frame["data"]["confirmed_at_source"] = confirmed_at_source
    if terminal.get("confirmed") is True and terminal.get("status") == "confirmed":
        _terminal_compat_mark(
            session_id,
            _terminal_compat_run_id(session_id, event, data),
            frame.get("event_id"))
    return [frame]


def _map_v1_event(event: Event, called_seen: Optional[set] = None) -> list[Event]:
    """把归一化后的 V1 事件映射为旧事件模型事件列表（0/1/多个）。

    输入为 _normalize_event 产物（{id, type, data}，data = 原 properties）。仅对
    明确的 V1 事件类型（permission.asked/question.asked/session.idle/session.status/
    session.terminal/message.part.updated/message.part.delta）做语义映射；其余事件（旧
    session.next.* / subagent-* / *.v2.asked / server.* 等）原样透传，TS 侧按其
    TYPE_MAPPERS / CONTROL_EVENT_TYPES 自行消费或忽略。

    TX-MAP（F701-a W10）：`session.terminal` 与带 terminal 载荷的 `session.idle`
    映射为**单一** compat `session.idle` + additive `terminal`（不双发、不伪造
    confirmed）；post-terminal 事件不投影。

    R15 W1-E6：terminal-bearing `session.idle` 投影失败时**不得**静默降级为
    普通 `{sessionID,status:"idle"}`——改为显式 `bridge.terminal_projection_unavailable`
    诊断（fail-closed，有界去重）。原始 `session.terminal` 失败仍原样透传（由桥/回放校验）。

    called_seen：D10 per-stream called 去重集合（SSE 流路径传入；默认 None 用
    模块级，供单测/直调面）。
    """
    etype = event.get("type")
    data = event.get("data") if isinstance(event.get("data"), dict) else {}

    session_id = _terminal_compat_session_id(event, data)
    run_id = _terminal_compat_run_id(session_id, event, data) if session_id else None
    if session_id and run_id is not None \
            and (session_id, run_id) in _terminal_compat_terminated:
        # 同 run 已投影终止：后续事件不再产 compat 帧（不双收口）。
        logger.debug("[DBG] post-terminal 事件不投影 session=%s run=%s type=%s",
                     session_id, run_id, etype)
        return []

    if etype == "session.terminal":
        mapped = _map_terminal_compat(event, data)
        return mapped if mapped is not None else [event]
    if etype == "permission.asked":
        return _map_permission_asked(event, data)
    if etype == "question.asked":
        return _map_question_asked(event, data)
    if etype == "session.idle":
        if _terminal_compat_is_payload(data):
            mapped = _map_terminal_compat(event, data)
            if mapped is not None:
                return mapped
            # R15 W1-E6：禁止静默降级。旧行为会回退 `{sessionID,status:"idle"}`
            # （可清 busy 且丢失 terminal 身份/runId）——改为显式 fail-closed 诊断；
            # 同一 terminal 事件有界去重（compat 全局流重连会回放历史）。
            event_id = _terminal_compat_event_id(event, data)
            seq = _terminal_compat_seq(event, data)
            diag_key = event_id or (f"{session_id}:{seq}" if session_id else None)
            if not _terminal_diag_once(diag_key):
                return []
            return [_terminal_unavailable_frame(
                event, data, _terminal_compat_failure_reason(event, data))]
        # deprecated 的 session.idle 是回合终态信号；映射为旧 session.status(idle)
        # 命中 TS isTurnComplete 兼容回退分支。
        # FIX-3（2026-12-11）：`/event` compat 把 `session.terminal` 映射为 `session.idle`，
        # 其 reason/error_code 仍在 data（不含 _TERMINAL_PAYLOAD_MARKERS 的 V2 字段，故会
        # 落进本分支）。旧实现只产 {sessionID,status} 把失败原因丢掉 → 下游子会话状态机
        # 把失败当成功。此处 **add-only** 透传 reason / error_code / error_details，
        # 让 terminal failed 可显式呈现（不新增状态枚举、不改既有字段形状）。
        legacy_payload: dict[str, Any] = {
            "sessionID": data.get("sessionID"),
            "status": "idle",
        }
        for _key in ("reason", "error_code", "error_details"):
            if data.get(_key) is not None:
                legacy_payload[_key] = data.get(_key)
        return [_mk_mapped_event("session.status", legacy_payload, event)]
    if etype == "session.status":
        status = data.get("status")
        status_type = status.get("type") if isinstance(status, dict) else status
        payload: dict[str, Any] = {
            "sessionID": data.get("sessionID"),
            "status": status_type,
        }
        # F701-a G1=A（2026-11-27，人类裁决：不改 TERMINAL_REASONS 契约）：
        # 租约过期回收的 durable 事实是 idle + reason=lease_expired（E12，无
        # session.terminal）。reason 是区分「正常 idle」与「租约过期收口」的唯一
        # 线索，须 **add-only 透传**（不改 status 语义、不新增终态枚举），否则下游
        # 桥/渲染层只能把两者压平为同形 idle。
        reason = data.get("reason")
        if isinstance(reason, str) and reason:
            payload["reason"] = reason
        return [_mk_mapped_event("session.status", payload, event)]
    if etype == "message.part.updated":
        return _map_part_updated(event, data, called_seen)
    if etype == "message.part.delta":
        return _map_part_delta(event, data)
    # 新核 durable `message.assistant` -> session.next.step.ended（tokens/time/messageID）。
    # message.user 不加分支，保持原样透传。
    if etype == "message.assistant":
        return _map_assistant_message(event, data)
    return [event]


_NATIVE_ROW_EVENT_TYPE_MAP = {
    "session.created": "session.created",
    "message.user": "message.user",
    "part.text": "part.text",
    "tool.call": "tool.call",
    "tool.result": "tool.result",
    "session.terminal": "session.idle",
}


def map_native_event_row(raw: Event, called_seen: Optional[set] = None) -> list[Event]:
    """原生 durable 行 -> 桥下游既有事件形状（镜像 compat `/event` 管线）。

    桥全局 `/api/event` 改走原生 durable tail/live 后，下游仍消费既有形状：
    `_opencode_event_payload(raw)` -> `_normalize_event` -> `_map_v1_event`。
    本函数复用同一映射链（含 session.terminal -> session.idle 与 TX-MAP），保证
    桥内 BP-3 / durable mappers / 治理观察 / Cherry 看到的事件载荷与旧 compat
    透传逐字段一致；不承载第二真相、不改写 raw。
    """
    if not isinstance(raw, dict):
        return []
    if "properties" in raw and "data" not in raw:
        # 兼容面：已是 opencode 形状 {id,type,properties} 的帧（测试双/混合上游）
        # 直接走同一 normalize + map_v1 管线，输出与 legacy compat 逐字段一致。
        normalized = _normalize_event(raw)
        if normalized is None:
            return []
        return list(_map_v1_event(normalized, called_seen))
    event_type = raw.get("type") if isinstance(raw.get("type"), str) else ""
    data = raw.get("data") if isinstance(raw.get("data"), dict) else {}
    properties = dict(data)
    aggregate_id = raw.get("aggregate_id")
    if isinstance(aggregate_id, str) and aggregate_id and "sessionID" not in properties:
        properties["sessionID"] = aggregate_id
    payload: Event = {
        "id": raw.get("event_id"),
        "type": _NATIVE_ROW_EVENT_TYPE_MAP.get(event_type, event_type),
        "properties": properties,
    }
    if isinstance(aggregate_id, str) and aggregate_id:
        # add-only 顶层归属（旧 mock/桥内 helper 兼容；Cherry fieldOf 仍 data 优先）。
        payload["sessionID"] = aggregate_id
    if raw.get("appended_at_ms") is not None:
        payload["appended_at_ms"] = raw.get("appended_at_ms")
    if raw.get("seq") is not None:
        payload["seq"] = raw.get("seq")
    # terminal 投影需要原始 envelope 字段（fencing_token/schema_version 等）；
    # compat `_opencode_event_payload` 丢顶层字段，但原生 durable 行带齐，原样保留。
    for _key in ("fencing_token", "schema_version", "durable",
                 "causation_id", "correlation_id"):
        if raw.get(_key) is not None:
            payload[_key] = raw.get(_key)
    normalized = _normalize_event(payload)
    if normalized is None:
        return []
    return list(_map_v1_event(normalized, called_seen))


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

# ---------------------------------------------------------------------------
# F701-a TX-3 终止事务适配（pyi 2.1.0；仅追加，不改既有符号）
#
# 端点映射（以 pyi 2.1.0 + public/schema/terminal + 模块i 只读实现为准）：
#   request_termination   -> POST /session/{session_id}/interrupt
#                            （模块i session/http_api.py:366-371 / router.py:358-378；
#                             202=accepted / 200=noop；**受理 ≠ 终止**）
#   fetch_session_state   -> GET  /session/{session_id}/state
#                            （模块i session/http_api.py:388-391；原生 SessionStateView
#                             或 compat frame -> 适配投影；不可读 -> TX_UNAVAILABLE）
#   fetch_terminal        -> fetch_session_state().terminal（无独立读取面；none -> None）
#   replay_session_events -> GET  /api/event?session_id=&after_seq=
#                            （模块i session/http_api.py:556-638 SSE backlog，有界读取）
#
# 歧义与残余（详见 test_reports/f701a/tx/tx3_20261116/REPORT.md）：
#   * 模块i 当前无原生 V2 `/state` 视图，也无终止事件 JSON 读取面；compat frame +
#     V2 增强 `session.terminal` 事件（经 SSE backlog）是本适配层的最小显式路径。
#   * compat 终止事件若缺 V2 必需字段（transaction_id / 四时间 / scope / cascade 等）
#     => TX_UNAVAILABLE（fail-closed，不伪造、不把 accepted 当 confirmed）。
# ---------------------------------------------------------------------------
import hashlib as _hashlib  # noqa: E402  （仅在追加段使用，避免改动既有 import 区）
import re as _re  # noqa: E402
from datetime import datetime as _datetime_cls, timezone as _timezone  # noqa: E402

# 运行时注解占位（类型正本 = public/interface_stub/U0_kernel_adapter.pyi 2.1.0）。
# 本模块无 `from __future__ import annotations`，故函数签名需要可求值的名字；
# 这里只提供 dict 级别的运行时别名，不重复定义字段（避免与 pyi 双源漂移）。
TerminationScope = dict
TerminationCascade = dict
TerminationRequest = dict
TerminalRef = dict
TerminationResult = dict
SessionStateView = dict
SessionTerminalEvent = dict
ScopeTarget = dict
ScopeSummary = dict
CascadeSummary = dict
TerminalView = dict

_TERMINAL_SCHEMA_VERSION = "1.0.0"
_TERMINAL_STATES = ("idle", "running", "stopping", "terminal", "unavailable")
_TERMINAL_RETRYABLE_CODES = frozenset(
    {"TX_FENCED", "TX_LEASE_EXPIRED", "TX_COMMIT_FAILED", "TX_UNAVAILABLE",
     "model_http_429", "model_generation_interrupted"}
)
_TERMINAL_CODE_ALIASES = {
    "EUREKA_BAD_REQUEST": "TX_INVALID_SCOPE",
    "EUREKA_BAD_CONFIG": "TX_UNAVAILABLE",
    "EUREKA_SESSION_NOT_FOUND": "TX_NOT_FOUND",
    "EUREKA_SESSION_CONFLICT": "TX_INVALID_TRANSITION",
    "EUREKA_SESSION_TERMINAL": "TX_CONFLICT_TERMINAL_CONFIRMED",
    "EUREKA_PROMPT_CONFLICT": "TX_INVALID_TRANSITION",
    "EUREKA_LEASE_HELD": "TX_FENCED",
    "EUREKA_FENCING_STALE": "TX_FENCED",
    "EUREKA_EVENT_ID_CONFLICT": "TX_UNAVAILABLE",
    "EUREKA_SEQ_GAP": "TX_REPLAY_GAP",
    "EUREKA_SHARD_DOWN": "TX_UNAVAILABLE",
    "EUREKA_NOT_READY": "TX_UNAVAILABLE",
    "EUREKA_POOL_NOT_READY": "TX_UNAVAILABLE",
}
_TERMINAL_REQUEST_REQUIRED = (
    "schema_version",
    "request_id",
    "session_id",
    "scope",
    "cascade",
    "reason",
    "requested_at",
    "requester",
)
_TERMINAL_SCOPE_KINDS = ("node", "subtree", "set")
_TERMINAL_CASCADE_KEYS = ("policy", "ordering", "on_missing", "on_late_child")
_TERMINAL_STATE_VIEW_KEYS = (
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
_TERMINAL_VIEW_KEYS = (
    "schema_version",
    "session_id",
    "status",
    "transaction_id",
    "terminal_id",
    "terminal_event_id",
    "reason",
    "cause",
    "error_code",
    "forced",
    "accepted_at",
    "terminal_at",
    "confirmed_at",
    "seq",
    "fencing_token",
    "scope",
    "cascade",
    "integrity",
    "confirmed",
    "source",
    "stale",
    "observed_at",
)
# C3-FIX（2026-11-26）：`run_start_seq` 为**可选**白名单键——public 读模型 1.1.0
# （`terminal_view` / `session_state_view`）已含该 optional 字段。必须与必填键集分开：
# 若并入上面的 key 元组，旧载荷缺该键会被 missing 检查拒（非预期 503）。
_TERMINAL_STATE_VIEW_OPTIONAL_KEYS = (
    "run_start_seq",
    "lifecycle",
    "liveness",
    "suspend_kind",
    "terminal_resumable",
    "run_id",
    "resumable",
    "axes",
)
_TERMINAL_VIEW_OPTIONAL_KEYS = ("run_start_seq",)
_TERMINAL_EVENT_KEYS = (
    "schema_version",
    "event_id",
    "aggregate_id",
    "seq",
    "type",
    "terminal_id",
    "transaction_id",
    "idempotency_key",
    "reason",
    "cause",
    "error_code",
    "forced",
    "scope_kind",
    "scope_digest",
    "cascade_policy",
    "cascade_ordering",
    "accepted_at",
    "terminal_at",
    "committed_at",
    "confirmed_at",
    "fencing_token",
    "lease_id",
    "executor_shard_id",
    "causation_id",
    "correlation_id",
    "durable",
    "payload",
)
_TERMINAL_TS_RE = _re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(\.\d{1,3})?Z$")
_TERMINAL_SEMVER_RE = _re.compile(r"^\d+\.\d+\.\d+$")
_TERMINAL_DIGEST_RE = _re.compile(r"^sha256:[0-9a-f]{8,64}$")
#: 终态 error_code 合法命名空间（与 public s0601 1.2.0 同源）：
#: `TX_*` 为桥侧错误码；`model_*`（如 model_credential_missing）为核侧模型终态独立命名空间。
#: 1.2.0（2026-12-10，additive）：terminal_event 1.1.0 / terminal_view 1.2.0 / session_state_view 1.2.0。
#: 1.3.0（2026-12-15，additive）：session_state_view 1.3.0 增补 6 个 optional 状态轴键
#: （lifecycle/liveness/suspend_kind/terminal_resumable/run_id/resumable），值域校验与契约同源。
#: 1.4.0（2026-12-15，additive）：增 optional `axes` canonical 状态轴（跨轴不变量/未知键拒绝）。
_TERMINAL_ERROR_CODE_RE = _re.compile(r"^(TX_[A-Z_]+|model_[a-z0-9_]+)$")
_TERMINAL_LIFECYCLE_VALUES = frozenset(
    {"starting", "running", "completed", "failed", "interrupted"}
)
_TERMINAL_LIVENESS_VALUES = frozenset({"active", "suspended", "stalled"})
_TERMINAL_SUSPEND_KIND_VALUES = frozenset({"task", "question", "io", "phase"})
# 加固 B04（2026-12-15）：`\Z` / fullmatch 语义，拒绝尾随换行（Python `$` 会放行 `rs3\n`）。
_TERMINAL_RUN_ID_RE = _re.compile(r"rs[0-9]+\Z")
# session_state_view 1.4.0 `axes` canonical 状态轴（与 module17 state_envelope 1.0.0 同源）。
_TERMINAL_AXES_REQUIRED_KEYS = (
    "lifecycle",
    "liveness",
    "suspend_kind",
    "transport",
    "terminal_resumable",
    "observer",
    "coverage",
    "progress",
    "isolation",
    "generation",
    "last_action",
    "reason_code",
    "terminal",
)
_TERMINAL_AXES_OPTIONAL_KEYS = ("transport_health",)
_TERMINAL_TRANSPORT_VALUES = frozenset(
    {"normal", "reconnecting", "abnormal", "disconnected_confirmed"}
)
_TERMINAL_ISOLATION_VALUES = frozenset({"attached", "isolated", "superseded"})
_TERMINAL_OBSERVER_HEALTH_VALUES = frozenset(
    {"healthy", "degraded", "stalled", "unknown"}
)
_TERMINAL_COVERAGE_VALUES = frozenset({"complete", "partial", "unavailable"})
_TERMINAL_LAST_ACTION_VALUES = frozenset({"reclaim", "terminal", "run", "idle"})

#: 仅影响 SSE 有界读取（stall / 截断语义，非产品契约）。
_TERMINAL_REPLAY_IDLE_S = 0.5
_TERMINAL_REPLAY_MAX_EVENTS = 5000
_TERMINAL_REPLAY_TIMEOUT = httpx.Timeout(5.0, connect=5.0)


class TerminationError(Exception):
    """终止接口结构化错误（fail-closed；字段对齐 pyi 2.1.0）。

    - code：`TX_*`（目录 = public/schema/terminal/terminal_error_codes.json）
    - retryable：仅网络/竞态类为 True；语义失败一律 False
    - terminal_ref：既有终止的只读引用（不得用于覆盖写）
    """

    def __init__(
        self,
        code: str,
        message: str,
        *,
        retryable: Optional[bool] = None,
        transaction_id: Optional[str] = None,
        terminal_ref: Optional[dict] = None,
        state: Optional[str] = None,
        conflict_scope: Optional[str] = None,
    ) -> None:
        self.code = str(code)
        self.message = str(message)
        self.retryable = (
            bool(retryable) if retryable is not None else self.code in _TERMINAL_RETRYABLE_CODES
        )
        self.transaction_id = transaction_id
        self.terminal_ref = terminal_ref
        self.state = state
        self.conflict_scope = conflict_scope
        super().__init__(f"{self.code}: {self.message}")

    def as_dict(self) -> dict:
        return {
            "code": self.code,
            "message": self.message,
            "retryable": self.retryable,
            "transaction_id": self.transaction_id,
            "terminal_ref": self.terminal_ref,
            "state": self.state,
            "conflict_scope": self.conflict_scope,
        }


def _tx_now_iso() -> str:
    now = _datetime_cls.now(_timezone.utc)
    return now.strftime("%Y-%m-%dT%H:%M:%S.") + f"{now.microsecond // 1000:03d}Z"


def _tx_iso_from_ms(value: Any) -> Optional[str]:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        return None
    return _datetime_cls.fromtimestamp(value / 1000.0, _timezone.utc).strftime(
        "%Y-%m-%dT%H:%M:%S."
    ) + f"{(value % 1000):03d}Z"


def _tx_is_ts(value: Any) -> bool:
    return isinstance(value, str) and bool(_TERMINAL_TS_RE.match(value))


def _tx_is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _tx_normalize_ref(value: Any) -> Optional[dict]:
    if not isinstance(value, dict):
        return None
    tid = value.get("terminal_id")
    eid = value.get("terminal_event_id")
    sid = value.get("session_id")
    if all(isinstance(x, str) and x for x in (tid, eid, sid)):
        return {"terminal_id": tid, "terminal_event_id": eid, "session_id": sid}
    return None


def _tx_error_from_response(status: int, body: Any) -> TerminationError:
    """把核 HTTP 状态/错误体映射为 `TX_*`（与 terminal_error_codes 目录一致）。"""
    payload = body if isinstance(body, dict) else {}
    raw_code = payload.get("code")
    if isinstance(raw_code, str) and raw_code in _TERMINAL_CODE_ALIASES:
        code = _TERMINAL_CODE_ALIASES[raw_code]
    elif isinstance(raw_code, str) and (
        raw_code.startswith("TX_") or raw_code.startswith("model_")
    ):
        code = raw_code
    elif status == 404:
        code = "TX_NOT_FOUND"
    elif status == 400:
        code = "TX_INVALID_SCOPE"
    elif status == 403:
        code = "TX_PERMISSION_DENIED"
    elif status == 409:
        code = "TX_INVALID_TRANSITION"
    elif status == 415:
        code = "TX_SCHEMA_UNSUPPORTED"
    else:
        code = "TX_UNAVAILABLE"

    raw_message = payload.get("message")
    if isinstance(raw_message, str) and raw_message:
        message = raw_message
    else:
        message = f"kernel HTTP {status}"
        if body is not None and not isinstance(body, dict):
            message = f"{message}: {str(body)[:200]}"

    transaction_id = payload.get("transaction_id")
    if not isinstance(transaction_id, str) or not transaction_id:
        transaction_id = None
    state = payload.get("state")
    if state not in ("accepted", "terminal_pending", "confirmed", "aborted", "failed"):
        state = None
    conflict_scope = payload.get("conflict_scope")
    if conflict_scope not in ("scope", "tree_version", "state_seq", "fencing", "scope_snapshot"):
        conflict_scope = None
    return TerminationError(
        code,
        message,
        transaction_id=transaction_id,
        terminal_ref=_tx_normalize_ref(payload.get("terminal_ref")),
        state=state,
        conflict_scope=conflict_scope,
    )


async def _tx_http_json(
    method: str,
    path: str,
    *,
    json_payload: Optional[dict] = None,
    params: Optional[dict] = None,
    timeout: Optional[httpx.Timeout] = None,
) -> tuple[int, Any]:
    """核 HTTP JSON 请求（返回 status + 解析体；>=400 不抛，供终止错误码映射）。

    Raises:
        KernelTimeoutError: 请求超时（不重试）。
        KernelConnectionError: 核不可达。
    """
    if _is_strict_backend():
        await _ensure_strict_ready()
    client = _get_shared_client(timeout or REQUEST_TIMEOUT)
    try:
        response = await client.request(method, path, json=json_payload, params=params)
    except httpx.TimeoutException as exc:
        mark_strict_kernel_channel_unknown()
        raise KernelTimeoutError(f"核 HTTP 请求超时 {method} {path}: {exc}") from exc
    except httpx.HTTPError as exc:
        mark_strict_kernel_channel_down()
        raise KernelConnectionError(f"核不可达 {method} {path}: {exc}") from exc
    if response.status_code < 400:
        mark_kernel_channel_up()
    body: Any = None
    if response.content:
        try:
            body = response.json()
        except ValueError:
            body = response.text[:1000]
    return response.status_code, body


def _tx_validate_request(request: Any) -> dict:
    """校验 TerminationRequest（fail-closed；非法 -> TX_INVALID_SCOPE）。"""

    def _bad(message: str) -> TerminationError:
        return TerminationError("TX_INVALID_SCOPE", message)

    if not isinstance(request, dict):
        raise _bad("request 必须是 JSON object")
    allowed = set(_TERMINAL_REQUEST_REQUIRED) | {
        "expected_fencing_token",
        "expected_state_seq",
        "deadline_ms",
        "client_meta",
    }
    unknown = set(request) - allowed
    if unknown:
        raise _bad(f"未知字段: {sorted(unknown)}")
    missing = [key for key in _TERMINAL_REQUEST_REQUIRED if key not in request]
    if missing:
        raise _bad(f"缺少必填字段: {missing}")
    # schema_version 的 type/值/未知 MAJOR 由 `_tx_require_schema_version` 统一拒绝（TX_SCHEMA_UNSUPPORTED）。
    for key in ("request_id", "session_id", "requested_at"):
        value = request.get(key)
        if not isinstance(value, str) or not value:
            raise _bad(f"{key} 必须是非空字符串")
    if len(request["request_id"]) < 8:
        raise _bad("request_id 长度必须 >= 8")
    if not _tx_is_ts(request["requested_at"]):
        raise _bad("requested_at 必须是 RFC3339 UTC")
    if request.get("reason") not in ("user_cancel", "system"):
        raise _bad("reason 必须是 user_cancel/system")

    requester = request.get("requester")
    if not isinstance(requester, dict):
        raise _bad("requester 必须是 object")
    if set(requester) != {"kind", "actor_id"}:
        raise _bad("requester 必须且仅带 kind/actor_id")
    if requester.get("kind") not in ("user", "system", "governance", "subagent"):
        raise _bad("requester.kind 非法")
    if not isinstance(requester.get("actor_id"), str) or not requester["actor_id"]:
        raise _bad("requester.actor_id 必须是非空字符串")

    scope = request.get("scope")
    if not isinstance(scope, dict):
        raise _bad("scope 必须是 object")
    kind = scope.get("kind")
    if kind not in _TERMINAL_SCOPE_KINDS:
        raise _bad("scope.kind 非法")
    if kind == "node":
        if set(scope) != {"kind"}:
            raise _bad("scope.kind=node 不得携带 root_id/ids")
    elif kind == "subtree":
        if set(scope) != {"kind", "root_id"}:
            raise _bad("scope.kind=subtree 必须且仅带 root_id")
        if not isinstance(scope.get("root_id"), str) or not scope["root_id"]:
            raise _bad("scope.root_id 必须是非空字符串")
    else:
        if set(scope) != {"kind", "ids"}:
            raise _bad("scope.kind=set 必须且仅带 ids")
        ids = scope.get("ids")
        if not isinstance(ids, list) or not ids or len(ids) > 256:
            raise _bad("scope.ids 必须是 1..256 个 id")
        if any(not isinstance(item, str) or not item for item in ids):
            raise _bad("scope.ids 元素必须是非空字符串")
        if len(set(ids)) != len(ids):
            raise _bad("scope.ids 不得重复")

    cascade = request.get("cascade")
    if not isinstance(cascade, dict):
        raise _bad("cascade 必须是 object")
    if set(cascade) != set(_TERMINAL_CASCADE_KEYS):
        raise _bad("cascade 四字段必须齐备且不得多余")
    if cascade.get("policy") not in ("none", "all_in_scope"):
        raise _bad("cascade.policy 非法")
    if cascade.get("ordering") not in ("independent", "children_first"):
        raise _bad("cascade.ordering 非法")
    if cascade.get("on_missing") != "fail_closed":
        raise _bad("cascade.on_missing 仅允许 fail_closed（D2）")
    if cascade.get("on_late_child") not in (
        "report_only",
        "inherit_and_block_parent_confirm",
    ):
        raise _bad("cascade.on_late_child 非法")

    if kind == "node" and cascade["policy"] != "none":
        raise _bad("node + all_in_scope 非法")
    if kind == "set" and cascade["on_late_child"] != "report_only":
        raise _bad("set + inherit_and_block_parent_confirm 非法")
    if (
        kind == "subtree"
        and cascade["policy"] == "all_in_scope"
        and cascade["ordering"] != "children_first"
    ):
        raise _bad("subtree + all_in_scope 必须 children_first")
    if (
        kind == "subtree"
        and cascade["on_late_child"] == "report_only"
        and cascade["policy"] != "none"
    ):
        raise _bad("subtree + report_only 仅允许 policy=none")

    deadline = request.get("deadline_ms")
    if deadline is not None:
        if not _tx_is_int(deadline) or deadline < 1 or deadline > 600000:
            raise _bad("deadline_ms 必须在 1..600000")
    for key, minimum in (("expected_fencing_token", 1), ("expected_state_seq", 0)):
        value = request.get(key)
        if value is not None and (not _tx_is_int(value) or value < minimum):
            raise _bad(f"{key} 必须 >= {minimum}")
    client_meta = request.get("client_meta")
    if client_meta is not None and not isinstance(client_meta, dict):
        raise _bad("client_meta 必须是 object/null")

    normalized = dict(request)
    for key in (
        "expected_fencing_token",
        "expected_state_seq",
        "deadline_ms",
        "client_meta",
    ):
        normalized.setdefault(key, None)
    return normalized


def _tx_replay_stop_enabled() -> bool:
    """R-4 回退开关：读到目标 terminal 帧即早停（默认开；`0/false` = 逐字旧固定窗口）。"""
    raw = (os.environ.get("EUREKA_TX_REPLAY_STOP_ON_TERMINAL") or "").strip().lower()
    if raw in ("0", "false", "no", "off"):
        return False
    return True


async def _tx_replay_raw_events(
    session_id: str,
    after_seq: int,
    *,
    stop_on_type: str | None = None,
    client: "httpx.AsyncClient | None" = None,
    idle_s: float | None = None,
) -> tuple[list[dict], bool, bool]:
    """有界读取 SSE backlog（`/api/event?session_id=&after_seq=`）。

    Args:
        stop_on_type: 可选。追加到该 type 的首个事件后立即结束读取（R-4：terminal 已
            durable 时短路，去掉空等 `_TERMINAL_REPLAY_IDLE_S` 固定窗口）。全量 replay
            （`replay_session_events`）不传本参数，语义逐字不变。

    Returns:
        (events, drained, truncated)
        - events: 解析成功的事件 dict（按到达顺序）
        - drained: True = 已观测到帧且无更多新帧（读数结束）；False = 超时且无任何帧（不可判定）
        - truncated: True = 超过 `_TERMINAL_REPLAY_MAX_EVENTS`（显式截断，调用方必须报错）

    Raises:
        TerminationError: 404 -> TX_NOT_FOUND；其它 >=400 -> 映射错误。
        KernelTimeoutError / KernelConnectionError: 网络/超时。
    """
    if _is_strict_backend():
        await _ensure_strict_ready()
    if client is None:
        client = _get_shared_client(_TERMINAL_REPLAY_TIMEOUT)
    idle_timeout = (_TERMINAL_REPLAY_IDLE_S if idle_s is None
                    else max(0.01, float(idle_s)))
    params = {"session_id": session_id, "after_seq": str(int(after_seq))}
    events: list[dict] = []
    saw_frame = False
    saw_data_line = False
    saw_heartbeat = False
    ended_cleanly = False
    truncated = False
    try:
        async with client.stream(
            "GET", "/api/event", params=params, timeout=_TERMINAL_REPLAY_TIMEOUT
        ) as response:
            if response.status_code >= 400:
                raw = await response.aread()
                try:
                    body: Any = json.loads(raw.decode("utf-8"))
                except (ValueError, UnicodeDecodeError):
                    body = raw.decode("utf-8", "replace")[:1000]
                raise _tx_error_from_response(response.status_code, body)
            lines = response.aiter_lines().__aiter__()
            idle_deadline = time.monotonic() + idle_timeout
            while True:
                remaining = idle_deadline - time.monotonic()
                if remaining <= 0:
                    break
                try:
                    line = await asyncio.wait_for(
                        lines.__anext__(), timeout=remaining
                    )
                except asyncio.TimeoutError:
                    break
                except StopAsyncIteration:
                    ended_cleanly = True
                    break
                if not line:
                    continue
                saw_frame = True
                if line.startswith(":"):
                    # 心跳注释不刷新 business idle（否则高频心跳会让 replay 永挂）。
                    saw_heartbeat = True
                    continue
                if not line.startswith("data:"):
                    continue
                payload = line[5:].strip()
                if not payload:
                    continue
                saw_data_line = True
                try:
                    data = json.loads(payload)
                except ValueError:
                    continue
                if isinstance(data, dict):
                    events.append(data)
                    idle_deadline = time.monotonic() + idle_timeout
                    if stop_on_type is not None and data.get("type") == stop_on_type:
                        # R-4：目标帧已到（durable 事实），无需继续空等 idle 窗口。
                        break
                    if len(events) > _TERMINAL_REPLAY_MAX_EVENTS:
                        truncated = True
                        break
    except httpx.TimeoutException as exc:
        mark_strict_kernel_channel_unknown()
        raise KernelTimeoutError(f"核 SSE 重放超时 session={session_id}: {exc}") from exc
    except httpx.HTTPError as exc:
        mark_strict_kernel_channel_down()
        raise KernelConnectionError(f"核 SSE 重放失败 session={session_id}: {exc}") from exc
    drained = (
        saw_data_line
        or saw_heartbeat
        or (ended_cleanly and not saw_frame)
    )
    mark_kernel_channel_up()
    return events, drained, truncated


def _tx_event_field(raw: dict, key: str) -> Any:
    data = raw.get("data")
    if isinstance(data, dict) and key in data:
        return data[key]
    return raw.get(key)


def _normalize_failed_error_code(
    container: dict,
    *,
    session_id: Any,
    source: str,
    failed_key: str = "reason",
) -> bool:
    """failed 终态缺合法 `TX_*` error_code 时合成公开码 `TX_UNAVAILABLE`（保真 failed）。

    - 仅当 `container[failed_key] == "failed"` 且 `error_code` 为 null/空/非法时合成；
    - `completed` / `interrupted`，或 failed 已带合法 `TX_*` -> 原值不动（返回 False）；
    - 合成不伪造失败原因（`cause` 原样保留），仅补「无法判定具体失败码」的公开层语义；
    - 记录遥测（session_id / 原始 error_code / cause / source）。返回是否发生合成。

    `TX_UNAVAILABLE` 属合法公开码（`_TERMINAL_ERROR_CODE_RE` 与 retryable 集合内），
    合成本身不触 public 契约变更。共享于 durable 事件路径与 `/state` 视图校验路径，
    避免两处漂移。
    """
    if not isinstance(container, dict) or container.get(failed_key) != "failed":
        return False
    code = container.get("error_code")
    if isinstance(code, str) and _TERMINAL_ERROR_CODE_RE.match(code):
        return False
    original = code
    container["error_code"] = "TX_UNAVAILABLE"
    logger.warning(
        "[TX-容错] failed 终态缺合法 error_code，合成 TX_UNAVAILABLE: "
        "session_id=%s source=%s original_error_code=%r cause=%r",
        session_id,
        source,
        original,
        container.get("cause"),
    )
    return True


def _tx_terminal_event_from_raw(session_id: str, raw: dict) -> dict:
    """把核原始 `session.terminal` 事件映射为 V2 `SessionTerminalEvent`（缺字段 = TX_UNAVAILABLE）。"""

    def _fail(message: str) -> TerminationError:
        return TerminationError("TX_UNAVAILABLE", message)

    if not isinstance(raw, dict):
        raise _fail("terminal event 非 object")
    if raw.get("type") != "session.terminal":
        raise _fail(f"非 session.terminal: {raw.get('type')!r}")
    aggregate_id = raw.get("aggregate_id")
    if aggregate_id != session_id:
        raise _fail(f"aggregate_id 不匹配: {aggregate_id!r} != {session_id!r}")
    if raw.get("durable") is not True:
        raise _fail("terminal event 必须 durable=true")

    event_id = raw.get("event_id")
    seq = raw.get("seq")
    if not isinstance(event_id, str) or len(event_id) < 8:
        raise _fail("event_id 非法（minLength 8）")
    if not _tx_is_int(seq) or seq < 0:
        raise _fail("seq 非法")
    raw_version = raw.get("schema_version")
    if raw_version not in (None, 1, "1", "1.0.0"):
        raise TerminationError(
            "TX_SCHEMA_UNSUPPORTED", f"terminal event schema_version 不支持: {raw_version!r}"
        )

    data = raw.get("data")
    data = data if isinstance(data, dict) else {}
    merged = dict(data)
    for key in (
        "transaction_id",
        "terminal_id",
        "idempotency_key",
        "reason",
        "cause",
        "error_code",
        "forced",
        "scope_kind",
        "scope_digest",
        "cascade_policy",
        "cascade_ordering",
        "accepted_at",
        "terminal_at",
        "committed_at",
        "confirmed_at",
        "lease_id",
        "executor_shard_id",
        "causation_id",
        "correlation_id",
        "payload",
    ):
        if merged.get(key) is None and key in raw:
            merged[key] = raw.get(key)
    merged.setdefault("causation_id", None)
    merged.setdefault("correlation_id", None)

    required = (
        "transaction_id",
        "terminal_id",
        "idempotency_key",
        "reason",
        "cause",
        "forced",
        "scope_kind",
        "scope_digest",
        "cascade_policy",
        "cascade_ordering",
        "accepted_at",
        "terminal_at",
        "committed_at",
        "confirmed_at",
        "lease_id",
    )
    missing = [key for key in required if merged.get(key) is None]
    if missing:
        raise _fail(f"terminal event 缺少 V2 必需字段: {missing}")

    for key in ("causation_id", "correlation_id"):
        value = merged.get(key)
        if value == "":
            raise _fail(f"{key} 空串非法（E-9：键必须存在、值可 null）")
        if value is not None and not isinstance(value, str):
            raise _fail(f"{key} 必须是 string/null")
    for key in ("transaction_id", "terminal_id", "idempotency_key", "cause", "lease_id"):
        if not isinstance(merged.get(key), str) or not merged[key]:
            raise _fail(f"{key} 必须是非空字符串")
    for key in ("transaction_id", "terminal_id", "idempotency_key"):
        if len(merged[key]) < 8:
            raise _fail(f"{key} 长度必须 >= 8")
    for key in ("accepted_at", "terminal_at", "committed_at", "confirmed_at"):
        if not _tx_is_ts(merged.get(key)):
            raise _fail(f"{key} 必须是 RFC3339 UTC")
    if merged["reason"] not in ("completed", "interrupted", "failed"):
        raise _fail("reason 非法")
    if merged["scope_kind"] not in _TERMINAL_SCOPE_KINDS:
        raise _fail("scope_kind 非法")
    if merged["cascade_policy"] not in ("none", "all_in_scope"):
        raise _fail("cascade_policy 非法")
    if merged["cascade_ordering"] not in ("independent", "children_first"):
        raise _fail("cascade_ordering 非法")
    if not isinstance(merged["forced"], bool):
        raise _fail("forced 必须是 bool")
    if not isinstance(merged["scope_digest"], str) or not _TERMINAL_DIGEST_RE.match(
        merged["scope_digest"]
    ):
        raise _fail("scope_digest 非法")

    error_code = merged.get("error_code")
    if merged["reason"] == "failed":
        _normalize_failed_error_code(
            merged, session_id=session_id, source="terminal_event", failed_key="reason"
        )
        error_code = merged.get("error_code")
        if not isinstance(error_code, str) or not _TERMINAL_ERROR_CODE_RE.match(error_code):
            raise _fail("reason=failed 时 error_code 必填且形如 TX_*/model_*")
    elif error_code is not None:
        raise _fail("reason!=failed 时 error_code 必须为 null")

    times = [
        merged["accepted_at"],
        merged["terminal_at"],
        merged["committed_at"],
        merged["confirmed_at"],
    ]
    if times != sorted(times):
        raise _fail("四时间顺序违反 accepted_at<=terminal_at<=committed_at<=confirmed_at")

    fencing_token = raw.get("fencing_token")
    if not _tx_is_int(fencing_token) or fencing_token < 1:
        fencing_token = merged.get("fencing_token")
    if not _tx_is_int(fencing_token) or fencing_token < 1:
        raise _fail("fencing_token 非法")

    payload = merged.get("payload")
    executor_shard_id = merged.get("executor_shard_id")
    if executor_shard_id is not None and not isinstance(executor_shard_id, str):
        raise _fail("executor_shard_id 必须是 string/null")

    event = {
        "schema_version": _TERMINAL_SCHEMA_VERSION,
        "event_id": event_id,
        "aggregate_id": session_id,
        "seq": int(seq),
        "type": "session.terminal",
        "terminal_id": merged["terminal_id"],
        "transaction_id": merged["transaction_id"],
        "idempotency_key": merged["idempotency_key"],
        "reason": merged["reason"],
        "cause": merged["cause"],
        "error_code": error_code,
        "forced": bool(merged["forced"]),
        "scope_kind": merged["scope_kind"],
        "scope_digest": merged["scope_digest"],
        "cascade_policy": merged["cascade_policy"],
        "cascade_ordering": merged["cascade_ordering"],
        "accepted_at": merged["accepted_at"],
        "terminal_at": merged["terminal_at"],
        "committed_at": merged["committed_at"],
        "confirmed_at": merged["confirmed_at"],
        "fencing_token": int(fencing_token),
        "lease_id": merged["lease_id"],
        "executor_shard_id": executor_shard_id,
        "causation_id": merged.get("causation_id"),
        "correlation_id": merged.get("correlation_id"),
        "durable": True,
        "payload": payload,
    }
    missing_out = [key for key in _TERMINAL_EVENT_KEYS if key not in event]
    if missing_out:
        raise _fail(f"终端事件投影缺键: {missing_out}")
    return event


def _tx_scope_summary(session_id: str, event: dict, raw: dict) -> dict:
    data = raw.get("data")
    data = data if isinstance(data, dict) else {}
    scope = data.get("scope")
    if isinstance(scope, dict):
        return scope
    resolved = data.get("resolved_targets")
    if isinstance(resolved, list) and resolved:
        ordered: list[str] = []
        for item in resolved:
            if isinstance(item, str) and item and item not in ordered:
                ordered.append(item)
        targets = [{"id": item, "status": "confirmed"} for item in ordered]
    elif event["scope_kind"] == "node":
        targets = [{"id": session_id, "status": "confirmed"}]
    else:
        raise TerminationError(
            "TX_UNAVAILABLE",
            f"terminal event scope={event['scope_kind']} 缺少 resolved_targets/scope 目标集",
        )
    return {
        "kind": event["scope_kind"],
        "digest": event["scope_digest"],
        "targets_total": len(targets),
        "confirmed": len(targets),
        "failed": 0,
        "missing": 0,
        "targets": targets,
    }


def _tx_terminal_view_from_event(session_id: str, raw: dict) -> dict:
    """V2 终止事件 -> TerminalView（仅用于 compat `/state=terminal` 适配）。"""
    event = _tx_terminal_event_from_raw(session_id, raw)
    data = raw.get("data")
    data = data if isinstance(data, dict) else {}
    scope = _tx_scope_summary(session_id, event, raw)
    complete = data.get("cascade_complete", True)
    view = {
        "schema_version": _TERMINAL_SCHEMA_VERSION,
        "session_id": session_id,
        "status": "confirmed",
        "transaction_id": event["transaction_id"],
        "terminal_id": event["terminal_id"],
        "terminal_event_id": event["event_id"],
        "reason": event["reason"],
        "cause": event["cause"],
        "error_code": event["error_code"],
        "forced": event["forced"],
        "accepted_at": event["accepted_at"],
        "terminal_at": event["terminal_at"],
        "confirmed_at": event["confirmed_at"],
        "seq": event["seq"],
        "fencing_token": event["fencing_token"],
        "scope": scope,
        "cascade": {
            "policy": event["cascade_policy"],
            "ordering": event["cascade_ordering"],
            "complete": bool(complete),
        },
        "integrity": "verified",
        "confirmed": True,
        "source": "kernel",
        "stale": False,
        "observed_at": _tx_now_iso(),
    }
    # C3-FIX：terminalled 视图若事件携 `run_start_seq` 则搬运（缺失不新增键）。
    if "run_start_seq" in data:
        view["run_start_seq"] = data.get("run_start_seq")
    errors = _tx_validate_terminal_view(view)
    if errors:
        raise TerminationError("TX_UNAVAILABLE", f"terminal view 不合法: {errors[:3]}")
    return view


def _canonical_json_bytes(value: Any) -> bytes:
    return json.dumps(
        value, ensure_ascii=False, sort_keys=True, separators=(",", ":")
    ).encode("utf-8")


def _tx_empty_terminal_view(session_id: str) -> dict:
    digest = "sha256:" + _hashlib.sha256(_canonical_json_bytes([session_id])).hexdigest()
    return {
        "schema_version": _TERMINAL_SCHEMA_VERSION,
        "session_id": session_id,
        "status": "none",
        "transaction_id": None,
        "terminal_id": None,
        "terminal_event_id": None,
        "reason": None,
        "cause": None,
        "error_code": None,
        "forced": None,
        "accepted_at": None,
        "terminal_at": None,
        "confirmed_at": None,
        "seq": None,
        "fencing_token": None,
        "scope": {
            "kind": "node",
            "digest": digest,
            "targets_total": 1,
            "confirmed": 0,
            "failed": 0,
            "missing": 0,
            "targets": [{"id": session_id, "status": "pending"}],
        },
        "cascade": {"policy": "none", "ordering": "independent", "complete": False},
        "integrity": "unverified",
        "confirmed": False,
        "source": "kernel",
        "stale": False,
        "observed_at": _tx_now_iso(),
    }


def _tx_validate_terminal_view(view: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(view, dict):
        return ["terminal view 非 object"]
    _normalize_failed_error_code(
        view,
        session_id=view.get("session_id"),
        source="state_view",
        failed_key="status",
    )
    unknown = set(view) - set(_TERMINAL_VIEW_KEYS) - set(_TERMINAL_VIEW_OPTIONAL_KEYS)
    if unknown:
        return [f"未知键: {sorted(unknown)}"]
    missing = [key for key in _TERMINAL_VIEW_KEYS if key not in view]
    if missing:
        return [f"缺键: {missing}"]
    if "run_start_seq" in view:
        rss = view.get("run_start_seq")
        if rss is not None and (not _tx_is_int(rss) or rss < 0):
            errors.append("run_start_seq 必须 int>=0/null")
    if not _tx_supported_schema_version(view.get("schema_version")):
        errors.append(f"schema_version 不支持: {view.get('schema_version')!r}")
    status = view.get("status")
    if status not in ("none", "pending", "confirmed", "failed", "aborted"):
        errors.append(f"status 非法: {status!r}")
    if not isinstance(view.get("confirmed"), bool):
        errors.append("confirmed 必须是 bool")
    scope = view.get("scope")
    cascade = view.get("cascade")
    if not isinstance(scope, dict):
        errors.append("scope 非 object")
    else:
        scope_unknown = set(scope) - {
            "kind",
            "digest",
            "targets_total",
            "confirmed",
            "failed",
            "missing",
            "targets",
        }
        if scope_unknown:
            errors.append(f"scope 未知键: {sorted(scope_unknown)}")
        if scope.get("kind") not in _TERMINAL_SCOPE_KINDS:
            errors.append("scope.kind 非法")
        digest = scope.get("digest")
        if not isinstance(digest, str) or not _TERMINAL_DIGEST_RE.match(digest):
            errors.append("scope.digest 非法")
        for key in (
            "kind",
            "digest",
            "targets_total",
            "confirmed",
            "failed",
            "missing",
            "targets",
        ):
            if key not in scope:
                errors.append(f"scope 缺键: {key}")
        targets = scope.get("targets")
        if not isinstance(targets, list) or not targets:
            errors.append("scope.targets 必须非空数组")
        else:
            ids = [t.get("id") for t in targets if isinstance(t, dict)]
            if any(set(t) - {"id", "status"} for t in targets if isinstance(t, dict)):
                errors.append("scope.targets 存在未知键")
            if len(ids) != len(targets):
                errors.append("scope.targets 元素非法")
            if any(not isinstance(item, str) or not item for item in ids):
                errors.append("scope.targets.id 必须非空字符串")
            if len(set(ids)) != len(ids):
                errors.append("scope.targets id 重复")
            statuses = [t.get("status") for t in targets if isinstance(t, dict)]
            if any(s not in ("confirmed", "failed", "missing", "pending") for s in statuses):
                errors.append("scope.targets.status 非法")
            if len(targets) != scope.get("targets_total"):
                errors.append("targets len != targets_total")
            derived = (
                statuses.count("confirmed"),
                statuses.count("failed"),
                statuses.count("missing"),
            )
            actual = (scope.get("confirmed"), scope.get("failed"), scope.get("missing"))
            if derived != actual:
                errors.append(f"counters {actual} != derived {derived}")
            if scope.get("kind") == "node" and scope.get("targets_total") != 1:
                errors.append("node scope 必须单目标")
    if not isinstance(cascade, dict):
        errors.append("cascade 非 object")
    else:
        cascade_unknown = set(cascade) - {"policy", "ordering", "complete"}
        if cascade_unknown:
            errors.append(f"cascade 未知键: {sorted(cascade_unknown)}")
        for key in ("policy", "ordering", "complete"):
            if key not in cascade:
                errors.append(f"cascade 缺键: {key}")
        if cascade.get("policy") not in ("none", "all_in_scope"):
            errors.append("cascade.policy 非法")
        if cascade.get("ordering") not in ("independent", "children_first"):
            errors.append("cascade.ordering 非法")
        if not isinstance(cascade.get("complete"), bool):
            errors.append("cascade.complete 必须是 bool")
    if view.get("integrity") not in ("verified", "unverified", "corrupt"):
        errors.append("integrity 非法")
    if view.get("reason") not in ("completed", "interrupted", "failed", None):
        errors.append("reason 非法")
    error_code = view.get("error_code")
    if error_code is not None and (
        not isinstance(error_code, str) or not _TERMINAL_ERROR_CODE_RE.match(error_code)
    ):
        errors.append("error_code 必须为 null 或 TX_*/model_*")
    forced = view.get("forced")
    if forced is not None and not isinstance(forced, bool):
        errors.append("forced 必须为 bool/null")
    seq = view.get("seq")
    if seq is not None and (not _tx_is_int(seq) or seq < 0):
        errors.append("seq 必须为 null 或 int>=0")
    token = view.get("fencing_token")
    if token is not None and (not _tx_is_int(token) or token < 1):
        errors.append("fencing_token 必须为 null 或 int>=1")
    for key in ("transaction_id", "terminal_id", "terminal_event_id"):
        value = view.get(key)
        if value is not None and (not isinstance(value, str) or not value):
            errors.append(f"{key} 必须为 null 或非空字符串")
    if not isinstance(view.get("source"), str) or view.get("source") not in (
        "kernel",
        "bridge_compat",
    ):
        errors.append("source 非法")
    if not isinstance(view.get("stale"), bool):
        errors.append("stale 必须是 bool")
    if not _tx_is_ts(view.get("observed_at")):
        errors.append("observed_at 非法")

    if status == "confirmed":
        for key in (
            "transaction_id",
            "terminal_id",
            "terminal_event_id",
            "reason",
            "accepted_at",
            "terminal_at",
            "confirmed_at",
            "seq",
            "fencing_token",
        ):
            if view.get(key) is None:
                errors.append(f"confirmed 视图 {key} 不得为 null")
        if not isinstance(view.get("forced"), bool):
            errors.append("confirmed 视图 forced 必须是 bool")
        if view.get("integrity") != "verified":
            errors.append("confirmed 视图 integrity 必须 verified")
        if view.get("confirmed") is not True:
            errors.append("status=confirmed 时 confirmed 必须 true")
    else:
        if view.get("confirmed") is not False:
            errors.append("非 confirmed 时 confirmed 必须 false")
        if view.get("confirmed_at") is not None:
            errors.append("非 confirmed 时 confirmed_at 必须 null")
    if status == "none":
        for key in (
            "transaction_id",
            "terminal_id",
            "terminal_event_id",
            "reason",
            "forced",
            "accepted_at",
            "terminal_at",
            "seq",
            "fencing_token",
        ):
            if view.get(key) is not None:
                errors.append(f"status=none 时 {key} 必须 null")
        if view.get("integrity") == "verified":
            errors.append("status=none 时 integrity 不得 verified")
    if status == "pending":
        for key in ("terminal_id", "terminal_event_id", "seq"):
            if view.get(key) is not None:
                errors.append(f"status=pending 时 {key} 必须 null")
        if view.get("integrity") == "verified":
            errors.append("status=pending 时 integrity 不得 verified")
    if status == "failed":
        if not isinstance(view.get("error_code"), str) or not view["error_code"]:
            errors.append("status=failed 必须带 error_code")
        for key in ("terminal_id", "terminal_event_id", "seq"):
            if view.get(key) is not None:
                errors.append(f"status=failed 时 {key} 必须 null")
    if status == "aborted":
        for key in ("terminal_id", "terminal_event_id", "seq"):
            if view.get(key) is not None:
                errors.append(f"status=aborted 时 {key} 必须 null")

    times = [view.get("accepted_at"), view.get("terminal_at"), view.get("confirmed_at")]
    if all(_tx_is_ts(item) for item in times) and times != sorted(times):
        errors.append("view 时间顺序违反 accepted_at<=terminal_at<=confirmed_at")

    if isinstance(scope, dict) and isinstance(cascade, dict):
        statuses = [
            t.get("status") for t in scope.get("targets") or [] if isinstance(t, dict)
        ]
        if view.get("reason") == "completed":
            if statuses and any(s != "confirmed" for s in statuses):
                errors.append("reason=completed 要求 targets 全 confirmed")
            if cascade.get("complete") is not True:
                errors.append("reason=completed 要求 cascade.complete=true")
        if cascade.get("complete") is True and "pending" in statuses:
            errors.append("cascade.complete=true 不得留 pending 目标")
        if view.get("confirmed") is True and "pending" in statuses:
            errors.append("confirmed 视图不得留 pending 目标")
        if (
            view.get("confirmed") is True
            and cascade.get("policy") == "all_in_scope"
            and (scope.get("failed") or scope.get("missing"))
        ):
            errors.append("confirmed all_in_scope 不得有 failed/missing")
    if view.get("source") == "bridge_compat":
        if view.get("confirmed") is True or view.get("integrity") == "verified":
            errors.append("bridge_compat 不得声称 confirmed/verified")
    return errors


def _tx_validate_axes_payload(axes: Any) -> list[str]:
    """校验 session_state_view 1.4.0 optional `axes`（值域 + 跨轴不变量 + 未知键拒绝）。"""
    errors: list[str] = []
    if not isinstance(axes, dict):
        return ["axes 必须 object"]
    allowed = set(_TERMINAL_AXES_REQUIRED_KEYS) | set(_TERMINAL_AXES_OPTIONAL_KEYS)
    unknown = set(axes) - allowed
    if unknown:
        errors.append(f"axes 未知键: {sorted(unknown)}")
    missing = [key for key in _TERMINAL_AXES_REQUIRED_KEYS if key not in axes]
    if missing:
        errors.append(f"axes 缺键: {missing}")
        return errors

    lifecycle = axes.get("lifecycle")
    if not isinstance(lifecycle, str) or lifecycle not in _TERMINAL_LIFECYCLE_VALUES:
        errors.append(f"axes.lifecycle 非法: {lifecycle!r}")
    liveness = axes.get("liveness")
    if liveness is not None and (
        not isinstance(liveness, str) or liveness not in _TERMINAL_LIVENESS_VALUES
    ):
        errors.append(f"axes.liveness 非法: {liveness!r}")
    suspend_kind = axes.get("suspend_kind")
    if suspend_kind is not None and (
        not isinstance(suspend_kind, str)
        or suspend_kind not in _TERMINAL_SUSPEND_KIND_VALUES
    ):
        errors.append(f"axes.suspend_kind 非法: {suspend_kind!r}")
    transport = axes.get("transport")
    if not isinstance(transport, str) or transport not in _TERMINAL_TRANSPORT_VALUES:
        errors.append(f"axes.transport 非法: {transport!r}")
    terminal_resumable = axes.get("terminal_resumable")
    if terminal_resumable is not None and not isinstance(terminal_resumable, bool):
        errors.append("axes.terminal_resumable 必须 bool/null")

    # 跨轴不变量（仅 axes 对象施加；顶层 1.3.0 旧 optional 轴键保持单轴兼容）。
    if lifecycle == "running":
        if not isinstance(liveness, str) or liveness not in _TERMINAL_LIVENESS_VALUES:
            errors.append("axes: lifecycle=running 要求 liveness ∈ {active,suspended,stalled}")
    elif liveness is not None:
        errors.append("axes: 非 running lifecycle 必须 liveness=null")
    if liveness == "suspended":
        if not isinstance(suspend_kind, str) or suspend_kind not in _TERMINAL_SUSPEND_KIND_VALUES:
            errors.append("axes: liveness=suspended 要求 suspend_kind 非空合法")
    elif suspend_kind is not None:
        errors.append("axes: 非 suspended liveness 必须 suspend_kind=null")
    if lifecycle != "interrupted" and terminal_resumable is not None:
        errors.append("axes: 仅 lifecycle=interrupted 才允许 terminal_resumable 非 null")

    observer = axes.get("observer")
    if not isinstance(observer, dict):
        errors.append("axes.observer 必须 object")
    else:
        obs_unknown = set(observer) - {"health", "fault_domain", "source"}
        if obs_unknown:
            errors.append(f"axes.observer 未知键: {sorted(obs_unknown)}")
        for key in ("health", "fault_domain", "source"):
            if key not in observer:
                errors.append(f"axes.observer 缺键: {key}")
        if observer.get("health") not in _TERMINAL_OBSERVER_HEALTH_VALUES:
            errors.append(f"axes.observer.health 非法: {observer.get('health')!r}")
        for key in ("fault_domain", "source"):
            value = observer.get(key)
            if not isinstance(value, str) or not value:
                errors.append(f"axes.observer.{key} 必须非空 string")

    coverage = axes.get("coverage")
    if not isinstance(coverage, dict):
        errors.append("axes.coverage 必须 object")
    else:
        cov_unknown = set(coverage) - {"status", "observed", "expected", "reason"}
        if cov_unknown:
            errors.append(f"axes.coverage 未知键: {sorted(cov_unknown)}")
        for key in ("status", "observed", "expected", "reason"):
            if key not in coverage:
                errors.append(f"axes.coverage 缺键: {key}")
        if coverage.get("status") not in _TERMINAL_COVERAGE_VALUES:
            errors.append(f"axes.coverage.status 非法: {coverage.get('status')!r}")
        observed = coverage.get("observed")
        if not isinstance(observed, list) or any(not isinstance(x, str) for x in observed):
            errors.append("axes.coverage.observed 必须 string[]")
        expected = coverage.get("expected")
        if expected is not None and (
            not isinstance(expected, list)
            or any(not isinstance(x, str) for x in expected)
        ):
            errors.append("axes.coverage.expected 必须 string[]/null")
        reason = coverage.get("reason")
        if reason is not None and not isinstance(reason, str):
            errors.append("axes.coverage.reason 必须 string/null")

    progress = axes.get("progress")
    if not isinstance(progress, dict):
        errors.append("axes.progress 必须 object")
    else:
        prog_unknown = set(progress) - {"epoch", "age_ms", "observed_at_ms"}
        if prog_unknown:
            errors.append(f"axes.progress 未知键: {sorted(prog_unknown)}")
        for key in ("epoch", "age_ms", "observed_at_ms"):
            if key not in progress:
                errors.append(f"axes.progress 缺键: {key}")
        if not _tx_is_int(progress.get("epoch")) or progress.get("epoch") < 0:
            errors.append("axes.progress.epoch 必须 int>=0")
        for key in ("age_ms", "observed_at_ms"):
            value = progress.get(key)
            if value is not None and (not _tx_is_int(value) or value < 0):
                errors.append(f"axes.progress.{key} 必须 int>=0/null")

    isolation = axes.get("isolation")
    if not isinstance(isolation, str) or isolation not in _TERMINAL_ISOLATION_VALUES:
        errors.append(f"axes.isolation 非法: {isolation!r}")
    generation = axes.get("generation")
    if not _tx_is_int(generation) or generation < 1:
        errors.append("axes.generation 必须 int>=1")

    last_action = axes.get("last_action")
    if not isinstance(last_action, dict):
        errors.append("axes.last_action 必须 object")
    else:
        la_unknown = set(last_action) - {"action", "actor", "reason", "generation"}
        if la_unknown:
            errors.append(f"axes.last_action 未知键: {sorted(la_unknown)}")
        for key in ("action", "actor", "reason", "generation"):
            if key not in last_action:
                errors.append(f"axes.last_action 缺键: {key}")
        action = last_action.get("action")
        if action is not None and (
            not isinstance(action, str) or action not in _TERMINAL_LAST_ACTION_VALUES
        ):
            errors.append(f"axes.last_action.action 非法: {action!r}")
        for key in ("actor", "reason"):
            value = last_action.get(key)
            if value is not None and not isinstance(value, str):
                errors.append(f"axes.last_action.{key} 必须 string/null")
        if not _tx_is_int(last_action.get("generation")) or last_action.get("generation") < 1:
            errors.append("axes.last_action.generation 必须 int>=1")

    reason_code = axes.get("reason_code")
    if reason_code is not None and not isinstance(reason_code, str):
        errors.append("axes.reason_code 必须 string/null")
    terminal = axes.get("terminal")
    if terminal is not None:
        if isinstance(terminal, dict):
            errors.extend(
                f"axes.terminal: {item}" for item in _tx_validate_terminal_view(terminal)
            )
        else:
            errors.append("axes.terminal 必须 object/null")

    if "transport_health" in axes:
        transport_health = axes.get("transport_health")
        if not isinstance(transport_health, dict):
            errors.append("axes.transport_health 必须 object")
        else:
            th_unknown = set(transport_health) - {"channel_id", "state", "reason", "channels"}
            if th_unknown:
                errors.append(f"axes.transport_health 未知键: {sorted(th_unknown)}")
            for key in ("channel_id", "state", "reason", "channels"):
                if key not in transport_health:
                    errors.append(f"axes.transport_health 缺键: {key}")
            cid = transport_health.get("channel_id")
            if not isinstance(cid, str) or not cid:
                errors.append("axes.transport_health.channel_id 必须非空 string")
            if transport_health.get("state") not in _TERMINAL_TRANSPORT_VALUES:
                errors.append(f"axes.transport_health.state 非法: {transport_health.get('state')!r}")
            th_reason = transport_health.get("reason")
            if th_reason is not None and not isinstance(th_reason, str):
                errors.append("axes.transport_health.reason 必须 string/null")
            channels = transport_health.get("channels")
            if not isinstance(channels, dict):
                errors.append("axes.transport_health.channels 必须 object")
            else:
                for cid_key, state in channels.items():
                    if not isinstance(cid_key, str) or state not in _TERMINAL_TRANSPORT_VALUES:
                        errors.append(
                            f"axes.transport_health.channels[{cid_key!r}] 非法: {state!r}"
                        )
    return errors


def validate_state_axes_payload(axes: Any) -> list[str]:
    """公开给同包桥消费的 axes 校验入口（等价 `_tx_validate_axes_payload`）。"""
    return _tx_validate_axes_payload(axes)


def _tx_validate_axes_with_module17(session_id: Any, axes: Any) -> list[str]:
    """经模块17公开 provider 做 canonical envelope/axes 映射与校验（装配点消费）。"""
    provider = get_anyforger_provider()
    if provider is None:
        return []
    try:
        frame: dict = {"session_id": session_id}
        if isinstance(axes, dict):
            frame["axes"] = axes
            if "generation" in axes:
                frame["generation"] = axes.get("generation")
            if "transport" in axes:
                frame["transport"] = axes.get("transport")
            if "transport_health" in axes:
                frame["transport_health"] = axes.get("transport_health")
        envelope = provider.build_envelope(frame)
        provider.axes_payload(envelope)
    except Exception as exc:  # noqa: BLE001 —— 任何 canonical 校验失败转错误列表
        return [f"axes 模块17 canonical 校验失败: {type(exc).__name__}: {exc}"]
    return []


def _tx_validate_state_view(view: dict) -> list[str]:
    errors: list[str] = []
    if not isinstance(view, dict):
        return ["state view 非 object"]
    unknown = set(view) - set(_TERMINAL_STATE_VIEW_KEYS) - set(_TERMINAL_STATE_VIEW_OPTIONAL_KEYS)
    if unknown:
        return [f"未知键: {sorted(unknown)}"]
    missing = [key for key in _TERMINAL_STATE_VIEW_KEYS if key not in view]
    if missing:
        return [f"缺键: {missing}"]
    # 加固 B03（2026-12-15）：与 public schema 1.4.0 对齐的核心字段类型约束。
    session_id_value = view.get("session_id")
    if not isinstance(session_id_value, str) or not session_id_value:
        errors.append("session_id 必须是非空 string")
    if not isinstance(view.get("lease_valid"), bool):
        errors.append("lease_valid 必须是 bool")
    if "run_start_seq" in view:
        rss = view.get("run_start_seq")
        if rss is not None and (not _tx_is_int(rss) or rss < 0):
            errors.append("run_start_seq 必须 int>=0/null")
    for key, allowed in (
        ("lifecycle", _TERMINAL_LIFECYCLE_VALUES),
        ("liveness", _TERMINAL_LIVENESS_VALUES),
        ("suspend_kind", _TERMINAL_SUSPEND_KIND_VALUES),
    ):
        if key in view:
            value = view.get(key)
            if value is not None and (not isinstance(value, str) or value not in allowed):
                errors.append(f"{key} 必须是 {sorted(allowed)} 之一/null")
    if "terminal_resumable" in view:
        value = view.get("terminal_resumable")
        if value is not None and not isinstance(value, bool):
            errors.append("terminal_resumable 必须是 bool/null")
    if "run_id" in view:
        value = view.get("run_id")
        if value is not None and (
            not isinstance(value, str) or not _TERMINAL_RUN_ID_RE.fullmatch(value)
        ):
            errors.append("run_id 必须匹配 ^rs[0-9]+$/null")
    if "resumable" in view:
        value = view.get("resumable")
        if value is not None and not isinstance(value, bool):
            errors.append("resumable 必须是 bool/null")
    if "axes" in view:
        axes = view.get("axes")
        errors.extend(_tx_validate_axes_payload(axes))
        if isinstance(axes, dict) and isinstance(session_id_value, str) and session_id_value:
            errors.extend(_tx_validate_axes_with_module17(session_id_value, axes))
    if not _tx_supported_schema_version(view.get("schema_version")):
        errors.append(f"schema_version 不支持: {view.get('schema_version')!r}")
    state = view.get("state")
    if state not in _TERMINAL_STATES:
        errors.append(f"state 非法: {state!r}")
    if not isinstance(view.get("active"), bool):
        errors.append("active 必须是 bool")
    if not isinstance(view.get("terminal_confirmed"), bool):
        errors.append("terminal_confirmed 必须是 bool")
    if not _tx_is_int(view.get("state_seq")) or view["state_seq"] < 0:
        errors.append("state_seq 非法")
    if not _tx_is_int(view.get("last_event_seq")) or view["last_event_seq"] < 0:
        errors.append("last_event_seq 非法")
    if not _tx_is_int(view.get("fencing_token")) or view["fencing_token"] < 1:
        errors.append("fencing_token 非法")
    last_event_id = view.get("last_event_id")
    if last_event_id is not None and not isinstance(last_event_id, str):
        errors.append("last_event_id 必须 string/null")
    unavailable_reason = view.get("unavailable_reason")
    if unavailable_reason is not None and not isinstance(unavailable_reason, str):
        errors.append("unavailable_reason 必须 string/null")
    for key in ("accepted_at", "confirmed_at"):
        value = view.get(key)
        if value is not None and not _tx_is_ts(value):
            errors.append(f"{key} 必须为 null 或 RFC3339 UTC")
    executor = view.get("active_executor")
    if executor is not None:
        if not isinstance(executor, dict):
            errors.append("active_executor 必须 object/null")
        else:
            executor_unknown = set(executor) - {
                "shard_id",
                "pid",
                "lease_id",
                "fencing_token",
                "lease_expires_at",
            }
            if executor_unknown:
                errors.append(f"active_executor 未知键: {sorted(executor_unknown)}")
            for key in ("shard_id", "pid", "lease_id", "fencing_token", "lease_expires_at"):
                if key not in executor:
                    errors.append(f"active_executor 缺键: {key}")
            if not isinstance(executor.get("shard_id"), str) or not executor.get("shard_id"):
                errors.append("active_executor.shard_id 非法")
            if not _tx_is_int(executor.get("pid")) or executor["pid"] < 1:
                errors.append("active_executor.pid 非法")
            if not isinstance(executor.get("lease_id"), str) or not executor.get("lease_id"):
                errors.append("active_executor.lease_id 非法")
            if not _tx_is_int(executor.get("fencing_token")) or executor["fencing_token"] < 1:
                errors.append("active_executor.fencing_token 非法")
            if not _tx_is_ts(executor.get("lease_expires_at")):
                errors.append("active_executor.lease_expires_at 非法")
    if view.get("source") not in ("kernel", "bridge_compat"):
        errors.append("source 非法")
    if not isinstance(view.get("stale"), bool):
        errors.append("stale 必须是 bool")
    if not _tx_is_ts(view.get("observed_at")):
        errors.append("observed_at 非法")
    terminal = view.get("terminal")
    errors.extend(
        _tx_validate_terminal_view(terminal)
        if isinstance(terminal, dict)
        else ["terminal 非 object"]
    )
    if isinstance(terminal, dict):
        if terminal.get("confirmed") != view.get("terminal_confirmed"):
            errors.append("terminal.confirmed != terminal_confirmed")
    if state == "terminal":
        if view.get("active") is not False:
            errors.append("state=terminal 要求 active=false")
        if view.get("terminal_confirmed") is not True:
            errors.append("state=terminal 要求 terminal_confirmed=true")
        if isinstance(terminal, dict):
            if terminal.get("status") != "confirmed":
                errors.append("state=terminal 要求 terminal.status=confirmed")
            if terminal.get("integrity") != "verified":
                errors.append("state=terminal 要求 terminal.integrity=verified")
            if terminal.get("confirmed") is not True:
                errors.append("state=terminal 要求 terminal.confirmed=true")
    elif state in ("idle", "running", "stopping"):
        if view.get("terminal_confirmed") is not False:
            errors.append(f"state={state} 要求 terminal_confirmed=false")
        if isinstance(terminal, dict):
            if terminal.get("confirmed") is not False:
                errors.append(f"state={state} 要求 terminal.confirmed=false")
            if terminal.get("status") == "confirmed":
                errors.append(f"state={state} 要求 terminal.status!=confirmed")
        if state == "idle" and view.get("active") is not False:
            errors.append("state=idle 要求 active=false")
        if state == "running" and view.get("active") is not True:
            errors.append("state=running 要求 active=true")
    elif state == "unavailable":
        reason = view.get("unavailable_reason")
        if not isinstance(reason, str) or not reason:
            errors.append("state=unavailable 必须给 unavailable_reason")
        if view.get("terminal_confirmed") is not False:
            errors.append("state=unavailable 要求 terminal_confirmed=false")
    if view.get("source") == "bridge_compat" and view.get("terminal_confirmed") is not False:
        errors.append("bridge_compat 不得声称 terminal_confirmed")
    accepted = view.get("accepted_at")
    confirmed = view.get("confirmed_at")
    if accepted is not None and confirmed is not None:
        if not (_tx_is_ts(accepted) and _tx_is_ts(confirmed)):
            errors.append("accepted_at/confirmed_at 格式非法")
        elif accepted > confirmed:
            errors.append("accepted_at > confirmed_at")
    return errors


async def _tx_find_terminal_event(session_id: str, seq: Any) -> dict:
    after = seq - 1 if _tx_is_int(seq) and seq >= 0 else -1
    events, drained, truncated = await _tx_replay_raw_events(
        session_id,
        after,
        stop_on_type="session.terminal" if _tx_replay_stop_enabled() else None,
    )
    if truncated:
        raise TerminationError("TX_UNAVAILABLE", "terminal event 读取被显式截断")
    for raw in reversed(events):
        if isinstance(raw, dict) and raw.get("type") == "session.terminal":
            return raw
    if not drained:
        raise TerminationError("TX_UNAVAILABLE", "terminal event 读取超时（无法判定）")
    raise TerminationError("TX_UNAVAILABLE", "state=terminal 但读不到 terminal event")


async def _tx_state_from_compat(session_id: str, body: dict) -> dict:
    kernel_state = body.get("state")
    if kernel_state == "idle":
        state, active = "idle", False
    elif kernel_state == "busy":
        state, active = "running", True
    elif kernel_state == "terminal":
        state, active = "terminal", False
    else:
        raise TerminationError(
            "TX_UNAVAILABLE",
            f"compat /state 状态不可判定: {kernel_state!r}",
        )
    # 加固 B01（2026-12-15）：compat 分支与 native 分支同语义校验会话身份。
    body_session_id = body.get("session_id")
    if not isinstance(body_session_id, str) or not body_session_id:
        raise TerminationError("TX_UNAVAILABLE", "compat /state session_id 缺失或非法")
    if body_session_id != session_id:
        raise TerminationError("TX_UNAVAILABLE", "compat /state session_id 与请求不一致")
    # 加固 B02（2026-12-15）：version / fencing_token 严格解析，拒绝静默强转与裸异常。
    raw_version = body.get("version", 0)
    if not _tx_is_int(raw_version) or raw_version < 0:
        raise TerminationError(
            "TX_UNAVAILABLE", f"compat /state version 非法: {raw_version!r}"
        )
    raw_fencing_token = body.get("fencing_token", 1)
    if not _tx_is_int(raw_fencing_token) or raw_fencing_token < 1:
        raise TerminationError(
            "TX_UNAVAILABLE", f"compat /state fencing_token 非法: {raw_fencing_token!r}"
        )
    seq = body.get("seq")
    view = {
        "schema_version": _TERMINAL_SCHEMA_VERSION,
        "session_id": session_id,
        "state_seq": raw_version,
        "state": state,
        "active": active,
        "active_executor": None,
        "last_event_seq": int(seq) if _tx_is_int(seq) and seq >= 0 else 0,
        "last_event_id": None,
        "terminal": _tx_empty_terminal_view(session_id),
        "terminal_confirmed": False,
        "accepted_at": None,
        "confirmed_at": None,
        "fencing_token": raw_fencing_token,
        "lease_valid": state == "running",
        "unavailable_reason": None,
        "source": "kernel",
        "stale": False,
        "observed_at": _tx_now_iso(),
    }
    if state == "terminal":
        raw = await _tx_find_terminal_event(session_id, seq)
        terminal = _tx_terminal_view_from_event(session_id, raw)
        view["terminal"] = terminal
        view["terminal_confirmed"] = True
        view["accepted_at"] = terminal.get("accepted_at")
        view["confirmed_at"] = terminal.get("confirmed_at")
    # C3-FIX：compat 帧（真实核 `SessionMeta.frame()`）顶层携带 `run_start_seq`；
    # 原实现手工重建 view 时丢弃，导致桥无法采信核值。输入有则该字段透出（不新增缺失键）。
    if "run_start_seq" in body:
        view["run_start_seq"] = body.get("run_start_seq")
    # W1a：四轴 / add-only 字段（lifecycle/liveness/suspend_kind/terminal_resumable/
    # run_id/resumable）仅按输入透传，缺失不新增键。
    for key in (
        "lifecycle",
        "liveness",
        "suspend_kind",
        "terminal_resumable",
        "run_id",
        "resumable",
    ):
        if key in body:
            view[key] = body.get(key)
    # session_state_view 1.4.0：compat 帧携带 canonical `axes` 时原样深拷贝透传，
    # 缺失不伪造（旧帧行为保持）；校验走 `_tx_validate_state_view`（含模块17 canonical）。
    if "axes" in body:
        view["axes"] = copy.deepcopy(body.get("axes"))
    errors = _tx_validate_state_view(view)
    if errors:
        raise TerminationError("TX_UNAVAILABLE", f"compat /state 投影不合法: {errors[:3]}")
    return view


_TERMINAL_SUPPORTED_MAJOR = 1


def _tx_supported_schema_version(value: Any) -> bool:
    if not isinstance(value, str) or not _TERMINAL_SEMVER_RE.match(value):
        return False
    return int(value.split(".", 1)[0]) == _TERMINAL_SUPPORTED_MAJOR


def _tx_require_schema_version(value: Any, where: str) -> None:
    if not _tx_supported_schema_version(value):
        raise TerminationError(
            "TX_SCHEMA_UNSUPPORTED", f"{where} schema_version 不支持: {value!r}"
        )


def _tx_durable_transaction_id(payload: dict) -> Optional[str]:
    """durable `terminal_txn` 证据：非空 transaction_id 且未被显式标 durable=false。"""
    tid = payload.get("transaction_id")
    if not isinstance(tid, str) or len(tid) < 8:
        return None
    if payload.get("durable") is False:
        return None
    return tid


async def _tx_raise_terminal_conflict(session_id: str, message: str) -> None:
    """已 confirmed -> TX_CONFLICT_TERMINAL_CONFIRMED（带 ref）；否则 TX_UNAVAILABLE。"""
    try:
        state = await fetch_session_state(session_id)
    except TerminationError as exc:
        raise TerminationError(
            "TX_UNAVAILABLE",
            f"{message}；/state 不可读: {exc.code}: {exc.message}",
        ) from exc
    terminal = state.get("terminal") if isinstance(state, dict) else None
    if isinstance(terminal, dict) and terminal.get("status") == "confirmed":
        ref = {
            "terminal_id": terminal.get("terminal_id"),
            "terminal_event_id": terminal.get("terminal_event_id"),
            "session_id": session_id,
        }
        if all(isinstance(v, str) and v for v in ref.values()):
            raise TerminationError(
                "TX_CONFLICT_TERMINAL_CONFIRMED",
                message,
                terminal_ref=ref,
                transaction_id=terminal.get("transaction_id"),
                state="confirmed",
            )
    raise TerminationError("TX_UNAVAILABLE", f"{message}；/state 未给出 confirmed 终止视图")


async def request_termination(request: TerminationRequest) -> TerminationResult:
    """请求终止（durable 受理；**受理 ≠ 终止**）。

    路由：模块i `POST /session/{id}/terminate`（durable V2 受理，写 `terminal_txn`）。

    能力边界（fail-closed，不静默窄化/不伪造）：
    - `scope.kind=node|subtree|set` 均透传给 durable 路由（由核侧 `resolve_scope` 解析）；
      核侧非法 scope 经 `TX_INVALID_SCOPE` 透传（本地不预先窄化为 node）。
    - `expected_fencing_token` / `expected_state_seq` 完整透传给 durable 路由消费：
      不匹配分别返回 `TX_FENCED` / `TX_CONFLICT_SCOPE`（本地不预先拒绝，不假装消费）。
      `deadline_ms` 由 durable 路由消费并写入 `deadline_at`。
    - durable 路由缺失（旧核）-> `TX_UNAVAILABLE`（不把"未知路径 404"误报成 `TX_NOT_FOUND`）。
    - 仅当核返回可核验的 durable `terminal_txn` 证据（非空 `transaction_id`，且非
      `durable=false`）才返回 `TX_ACCEPTED` / `TX_IDEMPOTENT_REPLAY`。
    - 响应若含 `resolved_targets`：只做形状/自洽校验（非空字符串数组、无重复、与
      `targets_total` 一致），不一致 -> `TX_UNAVAILABLE`；缺失不据此拒绝（兼容旧核），
      记 `targets_present=false`（不伪造目标集）。
    - 幂等回放（SOFT-R3-1）：按核返回的**真实** state 分派——`accepted` /
      `terminal_pending` -> `TX_IDEMPOTENT_REPLAY`（state 如实，不误拒 pending）；
      `failed` / `aborted` -> `TX_UNAVAILABLE`（message 带 cause，不得声称 accepted）；
      `confirmed` -> `TX_CONFLICT_TERMINAL_CONFIRMED`（不得重写）。
    - idle/noop 无事务 -> `TX_UNAVAILABLE`；已 confirmed -> `TX_CONFLICT_TERMINAL_CONFIRMED`。
    """
    normalized = _tx_validate_request(request)
    _tx_require_schema_version(normalized.get("schema_version"), "TerminationRequest")
    session_id = normalized["session_id"]

    status, body = await _tx_http_json(
        "POST",
        f"/session/{session_id}/terminate",
        json_payload=normalized,
    )

    if status == 404:
        # 区分两种 404：session 不存在 vs durable 路由不存在（旧核）。
        probe_status, _ = await _tx_http_json("GET", f"/session/{session_id}/state")
        if probe_status == 404:
            raise TerminationError("TX_NOT_FOUND", f"session 不存在: {session_id}")
        raise TerminationError(
            "TX_UNAVAILABLE",
            "durable V2 终止路由不可用（POST /session/{id}/terminate → 404）；"
            "拒绝把未知路径当成已受理/未找到",
        )
    if status >= 400:
        error = _tx_error_from_response(status, body)
        if error.code == "TX_CONFLICT_TERMINAL_CONFIRMED":
            await _tx_raise_terminal_conflict(
                session_id, "session 已有 confirmed terminal；不得重写/覆盖"
            )
        raise error

    payload = body if isinstance(body, dict) else {}
    state_at_accept = payload.get("state_at_accept")
    state_field = payload.get("state")
    code = payload.get("code")
    replayed = code == "TX_IDEMPOTENT_REPLAY" or bool(payload.get("replayed"))

    if not replayed:
        if (
            state_at_accept == "terminal"
            or state_field in ("terminal", "confirmed")
            or payload.get("confirmed") is True
        ):
            await _tx_raise_terminal_conflict(
                session_id, "session 已处终态；请求未被受理为新的终止事务"
            )

        if payload.get("noop") is True or state_at_accept in ("idle",):
            raise TerminationError(
                "TX_UNAVAILABLE",
                "核返回 idle/noop：未创建 durable terminal_txn，不得声称 accepted",
            )

    transaction_id = _tx_durable_transaction_id(payload)
    if transaction_id is None:
        raise TerminationError(
            "TX_UNAVAILABLE",
            "核未返回可核验的 durable terminal_txn 证据（transaction_id）；"
            "拒绝伪造 accepted/transaction_id",
        )

    if code not in ("TX_ACCEPTED", "TX_IDEMPOTENT_REPLAY"):
        raise TerminationError(
            "TX_UNAVAILABLE",
            f"durable 路由返回未知成功码 {code!r}（拒绝猜测语义）",
        )
    if replayed:
        # SOFT-R3-1：回放按真实事务状态分派；不得硬编码 accepted（恢复后可能是 failed）。
        cause = payload.get("cause")
        if state_field in ("accepted", "terminal_pending"):
            pass
        elif state_field in ("failed", "aborted"):
            raise TerminationError(
                "TX_UNAVAILABLE",
                f"回放事务状态 {state_field}（cause={cause or 'unknown'}）；不得声称 accepted",
                transaction_id=transaction_id,
                state=state_field,
            )
        elif state_field in ("terminal", "confirmed"):
            raise TerminationError(
                "TX_CONFLICT_TERMINAL_CONFIRMED",
                "回放事务已 confirmed；不得重写/覆盖",
                transaction_id=transaction_id,
                state="confirmed",
            )
        else:
            raise TerminationError(
                "TX_UNAVAILABLE",
                f"回放事务 state={state_field!r} 不可判定（缺失不得默认 accepted）",
                transaction_id=transaction_id,
            )
    elif state_field != "accepted":
        raise TerminationError(
            "TX_UNAVAILABLE",
            f"受理响应缺少/非法 state={state_field!r}（必须显式 accepted；缺失不得默认）",
        )
    if payload.get("durable") is False:
        raise TerminationError("TX_UNAVAILABLE", "核显式声明 durable=false，不得视为 durable 受理")

    # resolved_targets：只做形状/自洽校验；缺失不据此拒绝（兼容旧核），但不伪造目标集。
    targets_present = "resolved_targets" in payload
    resolved_targets: list[str] = []
    if targets_present:
        raw_targets = payload.get("resolved_targets")
        if (
            not isinstance(raw_targets, list)
            or not raw_targets
            or any(not isinstance(item, str) or not item for item in raw_targets)
        ):
            raise TerminationError(
                "TX_UNAVAILABLE",
                "durable 路由返回的 resolved_targets 形状非法（期望非空字符串数组）",
            )
        if len(set(raw_targets)) != len(raw_targets):
            raise TerminationError(
                "TX_UNAVAILABLE", "durable 路由返回的 resolved_targets 含重复项（不自洽）"
            )
        reported_total = payload.get("targets_total")
        if reported_total is not None and reported_total != len(raw_targets):
            raise TerminationError(
                "TX_UNAVAILABLE",
                f"resolved_targets 与 targets_total 不自洽（{len(raw_targets)} vs {reported_total!r}）",
            )
        resolved_targets = list(raw_targets)

    replayed = code == "TX_IDEMPOTENT_REPLAY" or bool(payload.get("replayed"))
    result: dict[str, Any] = {
        "code": "TX_IDEMPOTENT_REPLAY" if replayed else "TX_ACCEPTED",
        "message": (
            "idempotent replay of existing termination transaction"
            if replayed
            else "termination accepted (durable); not terminal"
        ),
        "retryable": False,
        "transaction_id": transaction_id,
        "terminal_ref": None,
        "state": state_field if replayed else "accepted",
        "targets_present": targets_present,
    }
    if replayed and payload.get("cause") is not None:
        result["cause"] = payload.get("cause")
    if targets_present:
        result["resolved_targets"] = resolved_targets
        result["targets_total"] = len(resolved_targets)
    return result


async def fetch_session_state(session_id: str) -> SessionStateView:
    """读取 `/state` 投影（含 terminal 视图与 `terminal_confirmed`）。

    - 原生 V2 `SessionStateView` -> 归一 + 契约不变量校验（违反 -> TX_UNAVAILABLE）
    - compat frame（idle/busy/terminal）-> 适配投影；terminal 细节仅由可读的
      V2 `session.terminal` 事件补全（缺字段 -> TX_UNAVAILABLE，不猜测）
    - 不可读/形状漂移 -> TX_UNAVAILABLE（不得猜 idle/terminal）
    """
    if not session_id:
        raise ValueError("session_id 不能为空")
    status, body = await _tx_http_json("GET", f"/session/{session_id}/state")
    if status == 404:
        raise TerminationError("TX_NOT_FOUND", f"session 不存在: {session_id}")
    if status >= 400:
        raise _tx_error_from_response(status, body)
    if not isinstance(body, dict):
        raise TerminationError("TX_UNAVAILABLE", "GET /state 响应非 object")

    native_markers = (
        "terminal",
        "terminal_confirmed",
        "state_seq",
        "active_executor",
        "lease_valid",
        "unavailable_reason",
    )
    if any(marker in body for marker in native_markers):
        _tx_require_schema_version(body.get("schema_version"), "/state")
        terminal_inner = body.get("terminal")
        if isinstance(terminal_inner, dict):
            _tx_require_schema_version(
                terminal_inner.get("schema_version"), "/state.terminal"
            )
        view = dict(body)
        errors = _tx_validate_state_view(view)
        if errors:
            raise TerminationError("TX_UNAVAILABLE", f"/state 契约不变量违反: {errors[:3]}")
        if view.get("session_id") != session_id:
            raise TerminationError("TX_UNAVAILABLE", "/state.session_id 与请求不一致")
        return view

    return await _tx_state_from_compat(session_id, body)


async def adopt_session(session_id: str) -> dict:
    """F701-a Fork-C=A：按需复活核运行时会话（从 durable 账本重建，不重写历史）。

    - 幂等：核 `adopt_session` 对已在 runtime 的会话直接返回当前帧；
    - 账本无会话 -> TX_NOT_FOUND（404，不凭空创建）；
    - 其余 >=400 -> 映射 typed 错误；响应非 object -> TX_UNAVAILABLE（不吞异常）。
    """
    if not session_id:
        raise ValueError("session_id 不能为空")
    status, body = await _tx_http_json(
        "POST", "/session/adopt", json_payload={"session_id": session_id}
    )
    if status == 404:
        raise TerminationError("TX_NOT_FOUND", f"adopt: 核账本无该会话: {session_id}")
    if status >= 400:
        raise _tx_error_from_response(status, body)
    if not isinstance(body, dict):
        raise TerminationError("TX_UNAVAILABLE", "adopt 响应非 object")
    return body


async def fetch_terminal(session_id: str) -> Optional[TerminalView]:
    """读取终止视图（无终止 -> None；未确认 -> pending 视图；不可判定 -> TX_UNAVAILABLE）。

    H3：不 fail-open：
    - `state=unavailable` -> `TX_UNAVAILABLE`
    - `state=stopping` 但无 pending 终止证据 -> `TX_UNAVAILABLE`
    - 仅 `terminal.status=none`（且 state=idle/running）才返回 None
    """
    if not session_id:
        raise ValueError("session_id 不能为空")
    state = await fetch_session_state(session_id)
    state_value = state.get("state")
    terminal = state.get("terminal")
    if state_value == "unavailable":
        raise TerminationError(
            "TX_UNAVAILABLE",
            f"session 终止状态不可判定: {state.get('unavailable_reason') or 'unavailable'}",
        )
    if not isinstance(terminal, dict):
        raise TerminationError("TX_UNAVAILABLE", "/state.terminal 缺失")
    status = terminal.get("status")
    if state_value == "stopping":
        if status != "pending":
            raise TerminationError(
                "TX_UNAVAILABLE",
                f"state=stopping 但 terminal.status={status!r}（无 pending 证据）",
            )
        return terminal
    if state_value == "terminal":
        if status != "confirmed" or terminal.get("confirmed") is not True:
            raise TerminationError("TX_UNAVAILABLE", "state=terminal 但终止视图未 confirmed")
        return terminal
    if state_value in ("idle", "running"):
        if status == "none":
            return None
        # pending/failed/aborted 视图仍如实返回（未确认终止，不是 None）。
        return terminal
    raise TerminationError("TX_UNAVAILABLE", f"未知 state: {state_value!r}")


async def replay_session_events(
    session_id: str,
    after_seq: Optional[int] = None,
) -> list[SessionTerminalEvent]:
    """按 `after_seq` **排他**重放 `session.terminal`（返回 seq > after_seq）。

    - `after_seq=None` 等价于从流首重放（内部 cursor=-1，包含 seq=0）。
    - 空洞 -> `TX_REPLAY_GAP`（不跳洞）；显式截断 -> `TX_UNAVAILABLE`；
      首帧前超时/无法判定 -> `KernelTimeoutError` / `TX_UNAVAILABLE`。
    """
    if not session_id:
        raise ValueError("session_id 不能为空")
    if after_seq is None:
        after = -1
    else:
        if not _tx_is_int(after_seq):
            raise ValueError("after_seq 必须是整数")
        after = max(-1, int(after_seq))
    events, drained, truncated = await _tx_replay_raw_events(session_id, after)
    if truncated:
        raise TerminationError(
            "TX_UNAVAILABLE",
            f"replay 超过显式上限 {_TERMINAL_REPLAY_MAX_EVENTS}（拒绝静默截断）",
        )
    if not events and not drained:
        raise TerminationError("TX_UNAVAILABLE", "replay 无任何帧且未确认结束（不可判定）")

    expected = after + 1
    for raw in events:
        seq = raw.get("seq") if isinstance(raw, dict) else None
        if not _tx_is_int(seq):
            raise TerminationError("TX_UNAVAILABLE", "replay 帧缺少合法 seq")
        if seq < expected:
            continue
        if seq > expected:
            raise TerminationError(
                "TX_REPLAY_GAP",
                f"replay 存在空洞：期望 seq={expected}，实际 {seq}",
            )
        expected = seq + 1

    terminal_events: list[dict] = []
    for raw in events:
        if isinstance(raw, dict) and raw.get("type") == "session.terminal":
            event = _tx_terminal_event_from_raw(session_id, raw)
            if event["seq"] > after:
                terminal_events.append(event)
    terminal_events.sort(key=lambda item: item["seq"])
    return terminal_events

# -*- coding: utf-8 -*-
"""F34-E eureka 侧无响应看护（外部代码守护 + 主进程动作降级直连最小闭环）。

定位
----
复用 F34-D `HangGuard` 的判据 / 树 / deepest eligible / 终止确认 / 父通知验证，
本模块只新增 eureka 侧的三件事：

1. **作用域**：只监控 `agent == "eureka"` 的根会话及其整棵子树
   （后代不按 agent 过滤；父不在 scoped 的 eureka 会话视作根）。
2. **父级信号（结构化终止投影，零 user message）**：父 task part 未观测到
   `cancelReason`（`deliveredToParent=False`）时，**不再向父/根注入裸 user prompt**
   （V10.3 H2=E），只落 `parent_notification_skipped` 结构化投影事件
   （`via=structured_terminal_projection`、`userMessagesAdded=0`）；有 record 时携带
   守卫归因的 terminal 投影（`guard / failed / arbitrated`），无 record 时如实
   `recordAbsent=true` / `parentState=unknown`，**不伪造 record、不发 prompt**。
3. **根起搏（内注续跑兜底）**：根终止确认后经桥向根投递
   「执行停滞已恢复，请基于现有上下文继续未完成的工作；不要重复已完成的副作用」。
   上限 = `max_root_attempts`（默认 42）；成功 / 失败 / 耗尽均落事件。
   这是 **内注续跑兜底**，不声称完美重投、不声称前缀缓存命中。

C-2-B（2026-10-21 人类裁决；2026-11-03 收窄）
---------------------------------------------
**终止动作**优先走 Cherry 主进程既有动作链（`terminateClusterNode`），经主进程
loopback action server + sidecar 通道调用；sidecar 缺失 / 超时 / 非 2xx / 主进程未确认时
降级原有「直接核」路径，并落 `main_action_attempt` / `main_action_ok` /
`main_action_reconciled` / `main_action_fallback` 事件（不伪造成功）。
主进程成功时 `terminatedBy = "cherry_main_action"`。§5.5 越权闸门保留在主进程既有函数内。
**上级留言动作已删除**（`sendClusterParentMessage` 不再由守卫调用）：V10.3 H2=E 禁止
child→parent 裸 user prompt，父级只接收结构化 terminal 投影。

统一模型（人类 2026-10-21 裁 C-5，见
`.trae/documents/20261021_模块0_W1β裁决回执与C5统一模型.md` §二）
----------------------------------------------------------------
判卡死 → 终止 → 父级收到 task 结果（= 自动起搏）→ 父仍无响应则下一窗口
逐层上判；终止原语与 f27 同构（本模块复用 F34-D 的核 `terminate` 停止链）。

隔离 / 安全
-----------
- 不启动真实核 / dev / 桥；不在导入期触网。
- 桥口只读 `modules/模块0_核适配层/data/logs/bridge_instance.json` 的
  `bridgePort`；缺失 / 无效只 WARN，**不猜 8770**；HTTP 带 timeout。
- 主进程 action sidecar 只读 `baseUrl` / `token`（仅接受 loopback HTTP）；缺失 /
  非 loopback / 无 token 只 WARN 并降级，**不猜端口、不回退其他地址**；HTTP 带 timeout。
- 事件 / heartbeat / pidfile / log 默认落 `runtime/f34/f34e/`，
  与 F34-D 的 `runtime/f34/f34d/` 互不覆盖。
- 有界：继承 F34-D 的队列 / 注册表 / 单 tick 上限；起搏重试有次数上限与
  deadline；单实例 pidfile；不按进程名杀进程。
"""

from __future__ import annotations

import argparse
import json
import os
import socket
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any, Callable, Dict, List, Mapping, Optional, Sequence, Set, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import f34_hang_guard as base  # noqa: E402
import f34_session_mapping as session_mapping  # noqa: E402
try:  # 阈值单源 = 模块17（经 guardian_config 映射）
    import guardian_config as _gc  # noqa: E402
except Exception:  # noqa: BLE001
    _gc = None

_F34_OBSERVE_LOG_INTERVAL_MS_DEFAULT = (
    int(_gc.F34_THRESHOLDS["observe_log_interval_ms"]) if _gc else 60_000
)
_F34_ESCALATE_INTERVAL_MS_DEFAULT = (
    int(_gc.F34_THRESHOLDS["escalate_interval_ms"]) if _gc else 300_000
)
_GUARDIAN_PACING_ATTEMPTS_DEFAULT = (
    int(_gc.GUARDIAN_PACING["retry_attempts"]) if _gc else 7
)
_GUARDIAN_PACING_INTERVAL_DEFAULT = (
    float(_gc.GUARDIAN_PACING["retry_interval_s"]) if _gc else 1.0
)

WORKSPACE_ROOT = base.WORKSPACE_ROOT
_USER_DATA_PATH = base._USER_DATA_PATH

DEFAULT_EVIDENCE_DIR = (
    os.path.join(_USER_DATA_PATH, "f34") if _USER_DATA_PATH
    else os.path.join(WORKSPACE_ROOT, "runtime", "f34", "f34e")
)
DEFAULT_EVENTS_PATH = os.environ.get("EUREKA_F34_GUARD_EVENTS_PATH") or os.path.join(
    DEFAULT_EVIDENCE_DIR, "events.jsonl")
DEFAULT_HEARTBEAT_PATH = os.environ.get("EUREKA_F34_GUARD_HEARTBEAT_PATH") or os.path.join(
    DEFAULT_EVIDENCE_DIR, "heartbeat.json")
DEFAULT_PIDFILE_PATH = os.environ.get("EUREKA_F34_GUARD_PIDFILE_PATH") or os.path.join(
    DEFAULT_EVIDENCE_DIR, "eureka_guard.pid")
DEFAULT_LOG_PATH = os.environ.get("EUREKA_F34_GUARD_LOG_PATH") or os.path.join(
    DEFAULT_EVIDENCE_DIR, "eureka_guard.log")

DEFAULT_BRIDGE_SIDECAR_PATH = (
    os.environ.get("EUREKA_BRIDGE_SIDECAR_PATH")
    or (os.path.join(_USER_DATA_PATH, "bridge", "bridge_instance.json")
        if _USER_DATA_PATH else os.path.join(
            base.MODULE_DIR, "data", "logs", "bridge_instance.json"))
)
DEFAULT_MAIN_ACTION_SIDECAR_PATH = (
    os.environ.get("EUREKA_F34_MAIN_ACTION_SIDECAR_PATH")
    or os.environ.get("EUREKA_F34_ACTION_PATH")
    or (os.path.join(_USER_DATA_PATH, "bridge", "f34e_main_action.json")
        if _USER_DATA_PATH else os.path.join(
            base.MODULE_DIR, "data", "logs", "f34e_main_action.json"))
)

E_KIND = "f34e_hang_guard"
PIDFILE_KIND = "f34e_eureka_guard_pidfile"
HEARTBEAT_KIND = "f34e_eureka_guard_heartbeat"

CONTINUATION_TEXT = (
    "执行停滞已恢复，请基于现有上下文继续未完成的工作；不要重复已完成的副作用。"
)

# 模块17 §四第 4 级 / G-1 A：TransportHealth 里唯一等于「独立死亡证据」的值。
# comm 四态 dead → disconnected_confirmed；slow/unknown 永不判死（§二 A1）。
TRANSPORT_DEATH_STATE = "disconnected_confirmed"
TRANSPORT_OBSERVE_KIND = "transport_observe"
TRANSPORT_ESCALATE_KIND = "transport_escalation"
TRANSPORT_GATE_KIND = "transport_gate"
TRANSPORT_WIRE_FAILED_KIND = "transport_wire_failed"
TRANSPORT_HEALTH_NORMAL = "normal"
# 默认路径（无 confirmed 独立死亡证据）的抑制态：显式标记等待人类裁决/人工处理，
# 不得静默。
TRANSPORT_HUMAN_WAIT_STATE = "awaiting_human_arbitration"

# 2026-11-03（GN-004 产品红 ①）：父级 prompt fallback 已删除。
# V10.3 H2=E：父级信号 = 结构化 terminal 投影，禁止 child→parent 裸 user prompt。
FALLBACK_RETIRED_CONDITION = "M2/M3_landed_and_parent_prompt_fallback_removed"
PARENT_SIGNAL_MODE = "structured_terminal_projection"

# 2026-11-03（GN-004 产品红 ②）：守卫驱动的 terminal 归因闭集投影。
# `opencode/packages/schema/src/cancel-reason.ts:66-71`：guard → failed + (timeout|arbitrated)。
GUARD_TERMINAL_ACTOR = "guard"
GUARD_TERMINAL_STATE = "failed"
GUARD_TERMINAL_CAUSES = ("timeout", "arbitrated")
GUARD_TERMINAL_DEFAULT_CAUSE = "arbitrated"

# 2026-11-03（T3-4 真实 record 归因）：守卫驱动标记。
# 主进程 `/terminate` 依据 `driver` 分支构造 TerminalRecord：
#   guard ⇒ actor=guard / state=failed / cause=arbitrated（与核闭集一致）。
# 守卫自身只驱动 guard 终止；human 终止不经守卫（UI 直接走主进程）。
GUARD_DRIVER = "guard"

# M13 §2.3.2 V-M2/V-M9 投影子集：必填 7 字段 + 可选 3 字段。
TERMINAL_PROJECTION_REQUIRED = (
    "frameId",
    "targetSessionId",
    "parentSessionId",
    "actor",
    "state",
    "cause",
    "confirmedAt",
)
TERMINAL_PROJECTION_OPTIONAL = ("note", "tags", "reasonCode")


# ---------------------------------------------------------------------------
# 配置
# ---------------------------------------------------------------------------


@dataclass
class EurekaConfig(base.Config):
    """F34-E 配置：F34-D 全字段 + 桥 / eureka 作用域 / 起搏参数。"""

    events_path: str = DEFAULT_EVENTS_PATH
    heartbeat_path: str = DEFAULT_HEARTBEAT_PATH
    pidfile_path: str = DEFAULT_PIDFILE_PATH
    log_path: str = DEFAULT_LOG_PATH

    # eureka 会话可位于任意项目目录：默认不做 directory/project 过滤；
    # 显式配置时仍走基类 `_in_scope` 语义。
    scope_directory: Optional[str] = None
    scope_project_id: Optional[str] = None

    eureka_agent: str = "eureka"
    bridge_sidecar_path: str = DEFAULT_BRIDGE_SIDECAR_PATH
    bridge_prompt_timeout_s: float = 3.0
    bridge_host_override: Optional[str] = None

    # C-2-B（2026-10-21）：终止 / 上级留言优先走 Cherry 主进程既有动作链；
    # sidecar 缺失 / 超时 / 非 2xx 时降级原有直连核 / 桥路径。
    main_action_enabled: bool = True
    main_action_sidecar_path: str = DEFAULT_MAIN_ACTION_SIDECAR_PATH
    main_action_timeout_s: float = 2.0

    parent_fallback_enabled: bool = True
    repacing_enabled: bool = True
    repacing_agent: Optional[str] = "eureka"
    repacing_retry_ms: int = 5_000

    # 模块17 §五/§六/§八#5 / G-1 A（2026-12-12 人类裁决）+ 2026-12-15 G2 统一退役：
    # **旧 transport/rootStrict terminate 路径已退役**——无独立死亡证据永不 terminate。
    # 以下两个旧开关字段仅保留可读（兼容旧配置/状态回读），不再启用任何终止路径：
    #   - transport_terminate_retired：无论 True/False，仅独立死亡证据才允许 terminate；
    #   - transport_root_strict_connected_terminate：无论 True/False，rootStrict 到期只
    #     升级/等待人类（显式拒绝 terminate）。
    transport_terminate_retired: bool = True
    # 独立死亡证据的观察通道（comm_health canonical 通道；仅 disconnected_confirmed 判死）。
    transport_death_channel: str = "f34_to_kernel"
    transport_root_strict_connected_terminate: bool = False
    # observe 抑制降频 + 显式升级（EC-6/L2）节奏与廉价探活超时（阈值单源=模块17）。
    transport_observe_log_interval_ms: int = _F34_OBSERVE_LOG_INTERVAL_MS_DEFAULT
    transport_escalate_interval_ms: int = _F34_ESCALATE_INTERVAL_MS_DEFAULT
    transport_probe_timeout_s: float = 1.0

    # 2026-11-03（模块0-20261103-04）：核 ses_* → Cherry 会话 id 只读映射。
    # 仅当显式配置映射源（agents_db_paths / auto_discover）时启用；未配置保持
    # 既有行为（核 id 直传主行动），保证既有单测与历史路径向后兼容。
    session_mapping_enabled: bool = True
    agents_db_paths: Sequence[str] = field(default_factory=tuple)
    agents_db_auto_discover: bool = False
    session_mapping_miss_ttl_s: float = 5.0


# ---------------------------------------------------------------------------
# 桥 prompt 客户端（只读 sidecar 端口；缺失不猜）
# ---------------------------------------------------------------------------


class BridgePromptError(base.HangGuardError):
    """桥 prompt 投递不可用（sidecar / 传输 / HTTP 失败）。"""


class BridgePromptClient:
    """最小 U0 桥 prompt 客户端：`POST /api/session/<sid>/prompt`。

    只读 `bridge_instance.json.bridgePort`；缺失 / 无效返回 None（WARN），
    **绝不回退到 8770 或任何猜测端口**。
    """

    def __init__(
        self,
        sidecar_path: str = DEFAULT_BRIDGE_SIDECAR_PATH,
        *,
        timeout_s: float = 3.0,
        host_override: Optional[str] = None,
        warn: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.sidecar_path = sidecar_path
        self.timeout_s = max(0.2, float(timeout_s))
        self.host_override = host_override or None
        self._warn = warn or (lambda message: None)
        self._warned: Set[str] = set()
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def _warn_once(self, key: str, message: str) -> None:
        if key in self._warned:
            return
        self._warned.add(key)
        self._warn("[WARN] " + message)

    def resolve_base_url(self) -> Optional[str]:
        record = base.read_json(self.sidecar_path)
        if not record:
            self._warn_once(
                "sidecar-missing",
                "bridge sidecar missing/unreadable (%s); bridge prompt disabled "
                "(no port guessing, canonical 8770 is NOT assumed)" % self.sidecar_path,
            )
            return None
        port = base._int_or_none(record.get("bridgePort"))
        if port is None or not (1 <= int(port) <= 65_535):
            self._warn_once(
                "sidecar-port-invalid",
                "bridge sidecar has no valid bridgePort (%r); bridge prompt disabled "
                "(no port guessing)" % (record.get("bridgePort"),),
            )
            return None
        host = self.host_override or record.get("bridgeHost") or "127.0.0.1"
        host = str(host)
        if host in {"0.0.0.0", "::", "[::]"}:
            host = "127.0.0.1"
        return "http://%s:%d" % (host, int(port))

    def _post(
        self,
        url: str,
        payload: Mapping[str, Any],
        *,
        headers: Optional[Mapping[str, str]] = None,
    ) -> Tuple[int, str]:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request_headers = {
            "Accept": "application/json",
            "Content-Type": "application/json",
        }
        if headers:
            request_headers.update(headers)
        request = urllib.request.Request(
            url,
            data=data,
            headers=request_headers,
            method="POST",
        )
        try:
            with self._opener.open(request, timeout=self.timeout_s) as response:
                body = response.read()
                return int(getattr(response, "status", 200)), body.decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            try:
                detail = exc.read().decode("utf-8", "replace")
            except Exception:
                detail = ""
            return int(exc.code), detail
        except (urllib.error.URLError, socket.timeout, TimeoutError, OSError) as exc:
            raise BridgePromptError("bridge prompt transport error: %s" % exc) from exc

    def send_prompt(
        self, session_id: str, text: str, *, agent: Optional[str] = None
    ) -> Dict[str, Any]:
        if not isinstance(session_id, str) or not session_id:
            return {
                "delivered": False,
                "state": "invalid_session",
                "detail": "empty session id",
                "via": "bridge_prompt",
            }
        base_url = self.resolve_base_url()
        if not base_url:
            return {
                "delivered": False,
                "state": "bridge_unavailable",
                "detail": "bridge sidecar missing or bridgePort invalid (no guessing)",
                "via": "bridge_prompt",
            }
        url = "%s/api/session/%s/prompt" % (
            base_url,
            urllib.parse.quote(session_id, safe=""),
        )
        payload: Dict[str, Any] = {"prompt": {"text": text}}
        if agent:
            payload["agent"] = agent
        try:
            status, body = self._post(url, payload)
        except BridgePromptError as exc:
            return {
                "delivered": False,
                "state": "transport_error",
                "detail": str(exc),
                "via": "bridge_prompt",
                "bridgeBaseUrl": base_url,
            }
        snippet = (body or "")[:400]
        if 200 <= status < 300:
            return {
                "delivered": True,
                "state": "accepted",
                "httpStatus": status,
                "responseSnippet": snippet,
                "via": "bridge_prompt",
                "bridgeBaseUrl": base_url,
            }
        return {
            "delivered": False,
            "state": "http_error",
            "httpStatus": status,
            "detail": snippet or ("HTTP %d" % status),
            "via": "bridge_prompt",
            "bridgeBaseUrl": base_url,
        }

    # -- f35（2026-11-09）：root_pacing 信号发布（加法式；失败不影响起搏主流程） --

    def _resolve_mode_token(self) -> Optional[str]:
        """从桥 sidecar 的 `modeControlTokenPath` 只读机器令牌（缺失返回 None）。

        令牌文件路径已在 sidecar 中，沿用 F3-A 既有惯例；不新增全局鉴权语义、
        不在 sidecar 写明文令牌。读取失败 / 空文件一律视为不可用（不猜）。
        """
        record = base.read_json(self.sidecar_path)
        if not record:
            return None
        token_path = record.get("modeControlTokenPath")
        if not isinstance(token_path, str) or not token_path:
            return None
        try:
            with open(token_path, "r", encoding="utf-8") as handle:
                token = handle.read().strip()
        except OSError:
            return None
        return token or None

    def publish_signal(self, signal: Mapping[str, Any]) -> Dict[str, Any]:
        """向桥 `POST /api/u6/signal` 发布一条受限 U6 信号（root_pacing 白名单）。

        失败（sidecar 缺失 / 无令牌 / 传输错误 / 非 2xx）只返回结构化 outcome，
        **绝不向上抛断**根起搏主流程；调用方据此只登记计数与日志。
        """
        if not isinstance(signal, Mapping):
            return {
                "delivered": False,
                "state": "invalid_signal",
                "detail": "signal must be a mapping",
                "via": "bridge_u6_signal",
            }
        session_id = signal.get("session_id")
        if not isinstance(session_id, str) or not session_id:
            return {
                "delivered": False,
                "state": "invalid_signal",
                "detail": "empty session id",
                "via": "bridge_u6_signal",
            }
        base_url = self.resolve_base_url()
        if not base_url:
            return {
                "delivered": False,
                "state": "bridge_unavailable",
                "detail": "bridge sidecar missing or bridgePort invalid (no guessing)",
                "via": "bridge_u6_signal",
            }
        token = self._resolve_mode_token()
        if not token:
            return {
                "delivered": False,
                "state": "token_unavailable",
                "detail": "bridge modeControlTokenPath missing/unreadable (no guessing)",
                "via": "bridge_u6_signal",
                "bridgeBaseUrl": base_url,
            }
        url = "%s/api/u6/signal" % base_url
        try:
            status, body = self._post(
                url, dict(signal), headers={"X-Eureka-Mode-Token": token}
            )
        except BridgePromptError as exc:
            return {
                "delivered": False,
                "state": "transport_error",
                "detail": str(exc),
                "via": "bridge_u6_signal",
                "bridgeBaseUrl": base_url,
            }
        snippet = (body or "")[:400]
        if 200 <= status < 300:
            return {
                "delivered": True,
                "state": "accepted",
                "httpStatus": status,
                "responseSnippet": snippet,
                "via": "bridge_u6_signal",
                "bridgeBaseUrl": base_url,
            }
        return {
            "delivered": False,
            "state": "http_error",
            "httpStatus": status,
            "detail": snippet or ("HTTP %d" % status),
            "via": "bridge_u6_signal",
            "bridgeBaseUrl": base_url,
        }


# ---------------------------------------------------------------------------
# 主进程动作客户端（C-2-B：优先 Cherry 主进程既有动作链）
# ---------------------------------------------------------------------------


class MainActionError(base.HangGuardError):
    """主进程 action server 调用不可用（sidecar / 传输 / 超时）。"""

    def __init__(self, message: str, *, cause: str = "transport_error") -> None:
        super().__init__(message)
        self.cause = cause


def _is_loopback_base_url(value: Any) -> bool:
    if not isinstance(value, str) or not value:
        return False
    parsed = urllib.parse.urlparse(value)
    if parsed.scheme != "http":
        return False
    host = (parsed.hostname or "").strip().lower()
    return host in {"127.0.0.1", "localhost", "::1"}


class MainActionClient:
    """Cherry 主进程 action server 的最小客户端。

    只读 sidecar（`f34e_main_action.json`）的 `baseUrl` / `token`；sidecar 缺失、
    非 loopback、token 缺失均视为不可用，**不猜端口、不回退其他地址**。
    """

    def __init__(
        self,
        sidecar_path: str = DEFAULT_MAIN_ACTION_SIDECAR_PATH,
        *,
        timeout_s: float = 2.0,
        warn: Optional[Callable[[str], None]] = None,
    ) -> None:
        self.sidecar_path = sidecar_path
        self.timeout_s = max(0.2, float(timeout_s))
        self._warn = warn or (lambda message: None)
        self._warned: Set[str] = set()
        self._last_resolve_cause = "sidecar_missing"
        self._opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def _warn_once(self, key: str, message: str) -> None:
        if key in self._warned:
            return
        self._warned.add(key)
        self._warn("[WARN] " + message)

    def resolve(self) -> Optional[Dict[str, Any]]:
        self._last_resolve_cause = "sidecar_missing"
        record = base.read_json(self.sidecar_path)
        if not record:
            self._warn_once(
                "sidecar-missing",
                "main action sidecar missing/unreadable (%s); using kernel fallback"
                % self.sidecar_path,
            )
            return None
        base_url = record.get("baseUrl")
        token = record.get("token")
        if not _is_loopback_base_url(base_url):
            self._last_resolve_cause = "sidecar_invalid"
            self._warn_once(
                "sidecar-base-url-invalid",
                "main action sidecar baseUrl is not loopback HTTP (%r); disabled"
                % (base_url,),
            )
            return None
        if not isinstance(token, str) or not token:
            self._last_resolve_cause = "sidecar_invalid"
            self._warn_once(
                "sidecar-token-invalid",
                "main action sidecar has no token; disabled",
            )
            return None
        return {
            "baseUrl": str(base_url).rstrip("/"),
            "token": token,
            "pid": record.get("pid"),
            "startedAt": record.get("startedAt"),
        }

    def _post(
        self, base_url: str, path: str, payload: Mapping[str, Any], token: str
    ) -> Tuple[int, str]:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            base_url + path,
            data=data,
            headers={
                "Accept": "application/json",
                "Content-Type": "application/json",
                "Authorization": "Bearer " + token,
            },
            method="POST",
        )
        try:
            with self._opener.open(request, timeout=self.timeout_s) as response:
                body = response.read()
                return int(getattr(response, "status", 200)), body.decode("utf-8", "replace")
        except urllib.error.HTTPError as exc:
            try:
                detail = exc.read().decode("utf-8", "replace")
            except Exception:
                detail = ""
            return int(exc.code), detail
        except (socket.timeout, TimeoutError) as exc:
            raise MainActionError(
                "main action transport timeout: %s" % exc, cause="timeout"
            ) from exc
        except urllib.error.URLError as exc:
            cause = (
                "timeout"
                if isinstance(exc.reason, (socket.timeout, TimeoutError))
                else "transport_error"
            )
            raise MainActionError(
                "main action transport error: %s" % exc, cause=cause
            ) from exc
        except OSError as exc:
            raise MainActionError(
                "main action transport error: %s" % exc, cause="transport_error"
            ) from exc

    def _call(self, path: str, payload: Mapping[str, Any]) -> Dict[str, Any]:
        resolved = self.resolve()
        if not resolved:
            return {
                "ok": False,
                "cause": self._last_resolve_cause,
                "state": "main_action_unavailable",
                "detail": "main action sidecar missing/invalid (no port guessing)",
                "via": "cherry_main_action",
            }
        try:
            status, text = self._post(
                resolved["baseUrl"], path, payload, resolved["token"]
            )
        except MainActionError as exc:
            return {
                "ok": False,
                "cause": exc.cause,
                "state": exc.cause,
                "detail": str(exc),
                "via": "cherry_main_action",
                "baseUrl": resolved["baseUrl"],
            }
        parsed: Any = None
        if text:
            try:
                parsed = json.loads(text)
            except ValueError:
                parsed = None
        snippet = (text or "")[:400]
        if not (200 <= status < 300):
            error = parsed.get("error") if isinstance(parsed, Mapping) else None
            error_code = error.get("code") if isinstance(error, Mapping) else None
            return {
                "ok": False,
                "cause": "http_error",
                "state": "http_error",
                "httpStatus": status,
                "errorCode": error_code,
                "detail": snippet or ("HTTP %d" % status),
                "via": "cherry_main_action",
                "baseUrl": resolved["baseUrl"],
            }
        if not isinstance(parsed, Mapping) or parsed.get("ok") is not True:
            return {
                "ok": False,
                "cause": "rejected",
                "state": "rejected",
                "httpStatus": status,
                "detail": snippet or "main action response envelope is not ok",
                "via": "cherry_main_action",
                "baseUrl": resolved["baseUrl"],
            }
        return {
            "ok": True,
            "state": "accepted",
            "httpStatus": status,
            "result": parsed.get("result"),
            "via": "cherry_main_action",
            "baseUrl": resolved["baseUrl"],
        }

    def terminate(
        self,
        session_id: str,
        actor_session_id: str,
        *,
        scope: str = "subtree",
        idempotency_key: Optional[str] = None,
    ) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            "sessionId": session_id,
            "scope": scope,
            "actorSessionId": actor_session_id,
            # T3-4：显式声明驱动源，主进程据此构造 guard 归因 record。
            "driver": GUARD_DRIVER,
        }
        # M13 1.1.0 既有可选键：超时重取同一 key ⇒ 主进程幂等缓存返回同一结果/record。
        if idempotency_key:
            payload["idempotencyKey"] = idempotency_key
        return self._call("/terminate", payload)

    # 2026-11-03（V10.3 H2=E）：`send_parent_message` 已删除——守卫不再拥有
    # child→parent 裸 user prompt 的调用路径。

    def publish_arbitration(self, payload: Mapping[str, Any]) -> Dict[str, Any]:
        """B6��2026-10-22������״̬�¼��͵� Cherry ����������Ⱦ���ǵ㡣"""
        return self._call("/arbitration", dict(payload))


# ---------------------------------------------------------------------------
# 起搏重连（2026-12-12 人类裁决）：核调用瞬态失败有界退避重试 + 重连
# ---------------------------------------------------------------------------
# 语义（承重）：慢 / 瞬态失败 ≠ 死。对守卫的 `terminate` / `status` 核 HTTP 调用，在瞬态
# 失败（传输超时 / 连接错误 / slow）时做**有界**退避重试——总尝试 7 次、每次间隔 1s
# （固定，非指数），每次用**新 client 重连**；7 次仍失败才向调用方抛出（→ 守卫按
# degraded/unknown 处理，不伪造成功、不无界重试、不假死）。
# 窗口标定：05:25 事故中业务 HTTP 被大响应占持为秒级到数十秒；1s 间隔 × 6 ≈ 6s 重试窗，
# 叠加单次请求超时（request_timeout_s 默认 2s）≈ 单调用约 20s 窗口，足以跨过常见瞬态抖动；
# 7 次上限防无界（人指令 2026-12-12：退避重试 7 次 × 1 秒）。env 可覆盖。
PACING_RETRY_ATTEMPTS_ENV = "EUREKA_PACING_RETRY_ATTEMPTS"
PACING_RETRY_INTERVAL_ENV = "EUREKA_PACING_RETRY_INTERVAL_S"
DEFAULT_PACING_RETRY_ATTEMPTS = _GUARDIAN_PACING_ATTEMPTS_DEFAULT
DEFAULT_PACING_RETRY_INTERVAL_S = _GUARDIAN_PACING_INTERVAL_DEFAULT


def _pacing_attempts() -> int:
    try:
        value = int(str(os.environ.get(PACING_RETRY_ATTEMPTS_ENV, "")).strip())
    except (TypeError, ValueError):
        return DEFAULT_PACING_RETRY_ATTEMPTS
    return value if value >= 1 else 1


def _pacing_interval_s() -> float:
    try:
        value = float(str(os.environ.get(PACING_RETRY_INTERVAL_ENV, "")).strip())
    except (TypeError, ValueError):
        return DEFAULT_PACING_RETRY_INTERVAL_S
    return value if value >= 0 else DEFAULT_PACING_RETRY_INTERVAL_S


def _paced_retryable(exc: BaseException) -> bool:
    """瞬态失败分类：传输超时 / 连接错误 / slow（invalid JSON）可重试。

    明确 **不重试** HTTP 状态响应（`KernelHTTPError` 4xx/5xx）：核已明确应答，保持既有
    「快速降级到 main_action / 核直连回退」语义，避免把语义错误误当网络抖动重放。
    """
    if isinstance(exc, (base.KernelUnavailable, base.SourceUnavailable)):
        return True
    return isinstance(exc, (TimeoutError, OSError))


class _PacedKernelClientProxy:
    """把守卫的 `terminate` / `status` 包成有界重试 + 重连；其余属性透传当前真实 client。"""

    def __init__(self, guard: "EurekaHangGuard") -> None:
        self._guard = guard

    def terminate(self, *args: Any, **kwargs: Any) -> Any:
        return self._guard._paced_kernel_call("terminate", *args, **kwargs)

    def status(self, *args: Any, **kwargs: Any) -> Any:
        return self._guard._paced_kernel_call("status", *args, **kwargs)

    def __getattr__(self, name: str) -> Any:
        real = self._guard._paced_real_client
        if real is None:
            raise AttributeError(name)
        return getattr(real, name)


# ---------------------------------------------------------------------------
# 传输观测接线（GAP-05；comm_health 冻结 API：wire_samplers / collect_once）
# ---------------------------------------------------------------------------


def _is_connection_refused_error(exc: BaseException) -> bool:
    """区分「明确拒绝」与其他传输失败（超时 / reset / URLError）。"""
    seen: Set[int] = set()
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
        cur = getattr(cur, "__cause__", None) or getattr(cur, "__context__", None)
    return False


def _transport_peer_alive_evidence(guard: "EurekaHangGuard") -> Optional[bool]:
    """独立对端存活证据：lease 记录的核 pid 是否存活；无 pid 证据返回 None。"""
    endpoint = getattr(guard, "_endpoint", None)
    lease = getattr(endpoint, "lease", None) if endpoint is not None else None
    if not isinstance(lease, Mapping):
        return None
    pid = lease.get("pid", lease.get("kernelPid"))
    pid_value = base._int_or_none(pid)
    if pid_value is None or pid_value <= 0:
        return None
    return bool(base.pid_alive(pid_value))


def make_kernel_transport_sampler(guard: "EurekaHangGuard") -> Callable[[], Any]:
    """构造 `f34_to_kernel` 旁路采样器：优先 /healthz，404/405 回退 busy_only status。

    纪律：只有明确连接拒绝 + 连续达阈值 + lease pid 独立确认不存在才会经
    comm_health 映射为 disconnected_confirmed；超时/其他错误 → unobservable。
    """
    try:
        try:
            from . import comm_health as _ch  # type: ignore
        except ImportError:  # pragma: no cover - 非包导入兜底
            import comm_health as _ch  # type: ignore

        def _sampler() -> Any:
            timeout_s = max(
                0.2, float(getattr(guard.config, "transport_probe_timeout_s", 1.0))
            )
            client = getattr(guard, "_paced_real_client", None)
            if client is None:
                client = getattr(guard, "_client", None)
            if client is None:
                return _ch.SampleResult(
                    ok=False, rtt_ms=None, error="kernel_client_unavailable"
                )

            started = time.monotonic()
            try:
                value = client.request(
                    "GET", "/healthz", timeout=timeout_s, retries=0
                )
                rtt_ms = (time.monotonic() - started) * 1000.0
                if isinstance(value, dict):
                    return _ch.SampleResult(ok=True, rtt_ms=rtt_ms)
                fallback_error = "healthz_non_object"
            except base.KernelHTTPError as exc:
                rtt_ms = (time.monotonic() - started) * 1000.0
                if exc.status not in (404, 405):
                    return _ch.SampleResult(
                        ok=False,
                        rtt_ms=rtt_ms,
                        error="healthz_http_%d" % int(exc.status),
                    )
                fallback_error = "healthz_http_%d" % int(exc.status)
            except base.KernelUnavailable as exc:
                rtt_ms = (time.monotonic() - started) * 1000.0
                if _is_connection_refused_error(exc):
                    return _ch.SampleResult(
                        ok=False,
                        refusal=True,
                        rtt_ms=rtt_ms,
                        peer_alive=_transport_peer_alive_evidence(guard),
                        error=str(exc),
                    )
                return _ch.SampleResult(ok=False, rtt_ms=None, error=str(exc))
            except Exception as exc:  # noqa: BLE001 —— 观测异常绝不升级为动作
                return _ch.SampleResult(
                    ok=False,
                    rtt_ms=None,
                    error="healthz_probe_error:%s" % type(exc).__name__,
                )

            started2 = time.monotonic()
            try:
                value = client.request(
                    "GET",
                    "/session/status",
                    query={"busy_only": "1"},
                    timeout=timeout_s,
                    retries=0,
                )
                rtt_ms2 = (time.monotonic() - started2) * 1000.0
                if isinstance(value, dict):
                    return _ch.SampleResult(ok=True, rtt_ms=rtt_ms2)
                return _ch.SampleResult(
                    ok=False,
                    rtt_ms=rtt_ms2,
                    error="%s;status_non_object" % fallback_error,
                )
            except base.KernelHTTPError as exc:
                rtt_ms2 = (time.monotonic() - started2) * 1000.0
                return _ch.SampleResult(
                    ok=False,
                    rtt_ms=rtt_ms2,
                    error="status_http_%d" % int(exc.status),
                )
            except base.KernelUnavailable as exc:
                rtt_ms2 = (time.monotonic() - started2) * 1000.0
                if _is_connection_refused_error(exc):
                    return _ch.SampleResult(
                        ok=False,
                        refusal=True,
                        rtt_ms=rtt_ms2,
                        peer_alive=_transport_peer_alive_evidence(guard),
                        error=str(exc),
                    )
                return _ch.SampleResult(ok=False, rtt_ms=None, error=str(exc))
            except Exception as exc:  # noqa: BLE001
                return _ch.SampleResult(
                    ok=False,
                    rtt_ms=None,
                    error="status_probe_error:%s" % type(exc).__name__,
                )

        return _sampler
    except Exception as exc:  # noqa: BLE001 —— 接线失败由调用方显式降级
        raise RuntimeError("comm_health unavailable: %s" % exc) from exc


# ---------------------------------------------------------------------------
# 看护器
# ---------------------------------------------------------------------------


class EurekaHangGuard(base.HangGuard):
    """F34-E：只监控 eureka 根及其子树；父级结构化 terminal 投影 + 根内注续跑。"""

    def __init__(
        self,
        config: EurekaConfig,
        *,
        bridge_client: Optional[BridgePromptClient] = None,
        main_action_client: Optional[MainActionClient] = None,
        session_mapper: Optional[session_mapping.SessionMapper] = None,
        death_evidence_provider: Optional[Callable[[], Optional[str]]] = None,
        **kwargs: Any,
    ) -> None:
        super().__init__(config, **kwargs)
        self.config: EurekaConfig = config
        self.bridge = bridge_client or BridgePromptClient(
            config.bridge_sidecar_path,
            timeout_s=config.bridge_prompt_timeout_s,
            host_override=config.bridge_host_override,
            warn=self.log,
        )
        self.main_action = main_action_client or MainActionClient(
            config.main_action_sidecar_path,
            timeout_s=config.main_action_timeout_s,
            warn=self.log,
        )
        # 独立死亡证据提供者（测试 / 外部独立证据桥）。None = 走 comm_health 观察。
        # 语义：返回非空字符串 = 确认死（§四第 4 级）；返回 None = 无独立死亡证据。
        self._death_evidence_provider = death_evidence_provider
        self._last_transport_suppressed: Optional[Dict[str, Any]] = None
        self._transport_wired: bool = False
        self._transport_warned: bool = False
        self._transport_wire_error: Optional[str] = None
        self._transport_observe: Dict[str, Dict[str, Any]] = {}
        self._last_transport_escalation: Optional[Dict[str, Any]] = None
        self._paced_real_client: Optional[Any] = None
        self.session_mapper = session_mapper or self._build_session_mapper(config)
        self._last_mapping_failure: Dict[str, Dict[str, Any]] = {}
        self.eureka_root_ids: Set[str] = set()
        self._root_repacing_attempts: Counter = Counter()
        self._pending_repacing: Dict[str, Dict[str, Any]] = {}
        self._last_cancel_reason: Dict[str, Dict[str, Any]] = {}
        self._main_action_sessions: Set[str] = set()
        self._main_action_pending: Dict[str, Any] = {}
        self._published_arbitration: Set[Tuple[str, int, str]] = set()

    # -- 跨 tick 状态持久化扩展（重启不丢根起搏重试计数） -------------------

    def _state_guard_kind(self) -> str:
        return "f34e"

    def _state_payload_extra(self) -> Dict[str, Any]:
        return {
            "rootRepacingAttempts": dict(self._root_repacing_attempts),
            "pendingRepacing": dict(self._pending_repacing),
            "lastCancelReason": dict(self._last_cancel_reason),
            "transportWired": bool(self._transport_wired),
            "transportHealth": self._transport_health_snapshot(),
        }

    def _restore_state_extra(self, extra: Mapping[str, Any]) -> None:
        attempts = extra.get("rootRepacingAttempts")
        if isinstance(attempts, Mapping):
            for sid, value in attempts.items():
                count = base._int_or_none(value)
                if isinstance(sid, str) and count is not None and count > 0:
                    self._root_repacing_attempts[sid] = count
        pending = extra.get("pendingRepacing")
        if isinstance(pending, Mapping):
            for sid, value in pending.items():
                if isinstance(sid, str) and isinstance(value, Mapping):
                    self._pending_repacing[sid] = dict(value)
        last_cancel = extra.get("lastCancelReason")
        if isinstance(last_cancel, Mapping):
            for sid, value in last_cancel.items():
                if isinstance(sid, str) and isinstance(value, Mapping):
                    self._last_cancel_reason[sid] = dict(value)

    # -- 起搏重连（2026-12-12 人类裁决） -----------------------------------

    def _paced_reconnect(self) -> bool:
        """用当前 endpoint 重建一个全新真实 client（重连）；失败保留旧引用返回 False。"""
        endpoint = self._endpoint
        if endpoint is None:
            return False
        try:
            real = self.client_factory(endpoint.base_url)
        except Exception:  # noqa: BLE001 —— 重连失败继续下一轮
            return False
        if hasattr(real, "event_path"):
            real.event_path = self.config.event_path
        self._paced_real_client = real
        return True

    def _paced_kernel_call(self, method_name: str, *args: Any, **kwargs: Any) -> Any:
        """对核调用做 7×1s 有界退避重试 + 每次重连；7 次仍失败才抛出。"""
        attempts = _pacing_attempts()
        interval = _pacing_interval_s()
        last_exc: Optional[BaseException] = None
        for attempt in range(1, attempts + 1):
            real = self._paced_real_client
            if real is None:
                self._paced_reconnect()
                real = self._paced_real_client
            if real is None:
                last_exc = base.KernelUnavailable(
                    "paced kernel %s: no client (attempt %d/%d)"
                    % (method_name, attempt, attempts)
                )
            else:
                try:
                    return getattr(real, method_name)(*args, **kwargs)
                except Exception as exc:  # noqa: BLE001 —— 分类后决定是否重试
                    if not _paced_retryable(exc):
                        raise
                    last_exc = exc
                    # 丢弃旧 client：下一轮重连（新连接 / 新 client）。
                    self._paced_real_client = None
            if attempt < attempts:
                self.clock.sleep(interval)
        self.stats["kernel_paced_retry_exhausted"] += 1
        assert last_exc is not None
        raise last_exc

    def _resolve_endpoint(self) -> Optional[base.Endpoint]:
        """在基类解析后安装「起搏重连」代理（`terminate` / `status` 走有界重试）。"""
        endpoint = super()._resolve_endpoint()
        real = self._client
        if endpoint is None or real is None:
            self._paced_real_client = None
            return endpoint
        if isinstance(real, _PacedKernelClientProxy):
            return endpoint
        self._paced_real_client = real
        self._client = _PacedKernelClientProxy(self)
        return endpoint

    # -- eureka 作用域 -----------------------------------------------------

    def _select_eureka_tree(
        self, sessions: Sequence[Mapping[str, Any]]
    ) -> List[Mapping[str, Any]]:
        """先按 `_in_scope` 过滤，再取 eureka 根 + 全部后代。"""
        scoped: List[Tuple[str, Mapping[str, Any]]] = []
        for info in sessions:
            if not isinstance(info, Mapping) or not self._in_scope(info):
                continue
            session_id = info.get("id")
            if isinstance(session_id, str) and session_id:
                scoped.append((session_id, info))
        by_id = {session_id: info for session_id, info in scoped}
        children: Dict[str, List[str]] = {}
        roots: List[str] = []
        for session_id, info in scoped:
            parent = info.get("parentID")
            if isinstance(parent, str) and parent in by_id:
                children.setdefault(parent, []).append(session_id)
            elif info.get("agent") == self.config.eureka_agent:
                roots.append(session_id)
        keep: Set[str] = set()
        stack = list(roots)
        while stack:
            current = stack.pop()
            if current in keep:
                continue
            keep.add(current)
            stack.extend(children.get(current, []))
        self.eureka_root_ids = set(roots)
        return [info for session_id, info in scoped if session_id in keep]

    def ingest_inventory(
        self,
        sessions: Sequence[Mapping[str, Any]],
        at_ms: int,
        *,
        allow_missing_root: bool = False,
    ) -> None:
        super().ingest_inventory(
            self._select_eureka_tree(sessions),
            at_ms,
            allow_missing_root=allow_missing_root,
        )

    def _scope_inventory(
        self, sessions: Sequence[Mapping[str, Any]]
    ) -> List[Mapping[str, Any]]:
        """Budget is measured on the eureka product scope, not the raw inventory."""
        return self._select_eureka_tree(sessions)

    def _on_kernel_changed(
        self, previous: Optional[base.Endpoint], endpoint: base.Endpoint
    ) -> None:
        super()._on_kernel_changed(previous, endpoint)
        self.eureka_root_ids.clear()
        self._root_repacing_attempts.clear()
        self._pending_repacing.clear()
        self._last_cancel_reason.clear()
        self._main_action_sessions.clear()
        self._main_action_pending.clear()
        self._published_arbitration.clear()
        self._last_mapping_failure.clear()
        if self.session_mapper is not None:
            self.session_mapper.clear_cache()

    # -- 事件 / 根策略声明 -------------------------------------------------

    def _root_repacing_support(self) -> str:
        return (
            "bridge_prompt_inner_note_continuation"
            if self.config.repacing_enabled
            else "disabled_by_config"
        )

    def emit(self, payload: Dict[str, Any]) -> None:
        envelope = dict(payload)
        envelope.setdefault("guard", "f34e")
        envelope.setdefault("kind", E_KIND)
        kind = envelope.get("kind")
        if kind == "root_arbitration":
            # F34-D 的既有事件会写 repacing=unsupported_in_f34d；E 侧改写为实际能力，
            # 并保留 note 说明这是内注续跑兜底而非完美重投。
            envelope["repacing"] = self._root_repacing_support()
            envelope["repacingBy"] = "f34e"
            envelope["note"] = (
                "F34-E root auto-repacing via bridge prompt "
                "(inner-note continuation fallback; not perfect replay / no prefix-cache claim)"
            )
        if kind == "arbitration" and envelope.get("status") == "terminated":
            session_id = envelope.get("sessionId")
            if isinstance(session_id, str) and session_id:
                cancel = envelope.get("cancelReason")
                if isinstance(cancel, Mapping):
                    cancel_terminal = cancel.get("terminal")
                    if (
                        isinstance(cancel_terminal, Mapping)
                        and cancel_terminal.get("frameId")
                    ):
                        guard_terminal = self._guard_terminal_projection(
                            None, cancel_terminal
                        )
                        if guard_terminal is not None and dict(
                            guard_terminal
                        ) != dict(cancel_terminal):
                            # GN-004 ②：核侧若给出 human 归因 terminal，事件面改投守卫
                            # 归因投影；核 record 本体不动（不伪造）。
                            cancel = dict(cancel)
                            cancel["terminal"] = guard_terminal
                            cancel["terminalAttribution"] = {
                                "source": "guard_projection",
                                "guard": {
                                    "actor": guard_terminal["actor"],
                                    "state": guard_terminal["state"],
                                    "cause": guard_terminal["cause"],
                                },
                                "record": self._terminal_attribution(
                                    cancel_terminal
                                ),
                                "mismatch": True,
                            }
                            envelope["cancelReason"] = cancel
                    self._last_cancel_reason[session_id] = dict(cancel)
                result = envelope.get("result")
                # GN-004 ②：cancelReason 携带的**守卫归因** terminal 投影 add-only
                # 投到 result 观察面（T2-4 可求值）；无 terminal 时不添键（不伪造）。
                if isinstance(result, dict) and isinstance(cancel, Mapping):
                    cancel_terminal = cancel.get("terminal")
                    if (
                        isinstance(cancel_terminal, Mapping)
                        and cancel_terminal.get("frameId")
                    ):
                        result.setdefault("terminal", dict(cancel_terminal))
                    attr = cancel.get("terminalAttribution")
                    if isinstance(attr, Mapping):
                        result.setdefault("terminalAttribution", dict(attr))
                if session_id in self._main_action_sessions:
                    if isinstance(result, dict):
                        result["terminatedBy"] = "cherry_main_action"
                        result["terminationPath"] = "main_action"
                        pending = self._main_action_pending.get(session_id)
                        if pending is not None:
                            result["mainActionResult"] = pending
        if kind == "arbitration" and envelope.get("status") == "terminated":
            session_id = envelope.get("sessionId")
            result = envelope.get("result")
            if isinstance(session_id, str) and session_id and isinstance(result, dict):
                mapping_fields = self._mapping_failure_fields(session_id)
                if mapping_fields:
                    result.update(mapping_fields)
                    result.setdefault("honestPath", "mapping_missing")
                    if "record" not in result:
                        result.setdefault("recordAbsent", True)
                        result.setdefault("parentState", "unknown")
        super().emit(envelope)
        if kind == "arbitration":
            self._publish_arbitration_event(envelope)

    def _publish_arbitration_event(self, envelope: Mapping[str, Any]) -> None:
        """B6��2026-10-22����ת��״̬�¼��͵���������Ⱦ���ǵ㡣

        �� loopback action sidecar ���ɹ���ֻ�� WARN / stats������Ӱ���ٲá�
        """
        if not self.config.main_action_enabled:
            return
        status = envelope.get("status")
        if status not in {"suspected", "arbitrating", "terminated"}:
            return
        session_id = envelope.get("sessionId")
        root_id = envelope.get("rootSessionId")
        revision = envelope.get("revision")
        at_ms = envelope.get("atMs")
        if (
            not isinstance(session_id, str)
            or not session_id
            or not isinstance(root_id, str)
            or not root_id
            or not isinstance(revision, int)
            or isinstance(revision, bool)
            or not isinstance(at_ms, (int, float))
            or isinstance(at_ms, bool)
        ):
            return
        key = (session_id, int(revision), str(status))
        if key in self._published_arbitration:
            return
        self._published_arbitration.add(key)
        result = self.main_action.publish_arbitration(dict(envelope))
        if result.get("ok"):
            self.stats["arbitration_publish_ok"] = (
                int(self.stats.get("arbitration_publish_ok", 0)) + 1
            )
            return
        self.stats["arbitration_publish_failed"] = (
            int(self.stats.get("arbitration_publish_failed", 0)) + 1
        )
        self.log(
            "arbitration publish failed: session=%s status=%s cause=%s state=%s"
            % (
                session_id,
                status,
                result.get("cause"),
                result.get("state"),
            )
        )

    # -- 主进程动作事件 ----------------------------------------------------

    def _build_session_mapper(
        self, config: EurekaConfig
    ) -> Optional[session_mapping.SessionMapper]:
        """仅在显式配置/显式启用自动发现时构造映射器（未配置 = 既有行为）。"""
        if not config.session_mapping_enabled:
            return None
        configured = list(config.agents_db_paths or ())
        if not configured and not config.agents_db_auto_discover:
            return None
        paths = list(configured)
        if config.agents_db_auto_discover:
            paths.extend(
                session_mapping.discover_agents_db_paths(base.WORKSPACE_ROOT)
            )
        return session_mapping.SessionMapper(
            paths,
            miss_ttl_s=config.session_mapping_miss_ttl_s,
            warn=self.log,
        )

    def _resolve_main_action_targets(
        self, entry: base.SessionEntry
    ) -> Tuple[
        Optional[str],
        Optional[str],
        Optional[session_mapping.KernelSessionMapping],
        Optional[session_mapping.MappingResolution],
    ]:
        """核 `ses_*` → (Cherry 目标会话 id, Cherry actor 会话 id, mapping, resolution)。

        未配置映射器时保持既有行为（核 id 直传）；配置后失败返回 (None, None, ...)，
        由调用方走「无 record 的诚实路径」并登记 `mapping_missing`。
        """
        if self.session_mapper is None:
            return (
                entry.session_id,
                self._main_action_actor(entry),
                None,
                None,
            )
        resolution = self.session_mapper.resolve(entry.session_id)
        mapping = resolution.mapping
        if not resolution.ok or mapping is None:
            self._register_mapping_failure(entry.session_id, resolution)
            return None, None, None, resolution
        self._last_mapping_failure.pop(entry.session_id, None)
        actor = mapping.cherry_parent_session_id or mapping.cherry_session_id
        return mapping.cherry_session_id, actor, mapping, resolution

    def _register_mapping_failure(
        self,
        session_id: str,
        resolution: session_mapping.MappingResolution,
    ) -> None:
        self.stats["mapping_missing"] += 1
        self._last_mapping_failure[session_id] = {
            "session": session_id,
            "reason": resolution.reason,
            "source": resolution.source_path,
            "candidates": int(resolution.candidates_checked),
            "detail": resolution.detail,
            "atMs": self.now(),
        }
        self.log(
            "session mapping missing: session=%s reason=%s candidates=%d detail=%s"
            % (
                session_id,
                resolution.reason,
                int(resolution.candidates_checked),
                resolution.detail,
            )
        )

    def _mapping_failure_fields(self, session_id: str) -> Dict[str, Any]:
        failure = getattr(self, "_last_mapping_failure", {}).get(session_id)
        if not failure:
            return {}
        return {
            "mappingMissing": True,
            "mappingReason": failure.get("reason"),
            "mappingSource": failure.get("source"),
            "mappingCandidates": failure.get("candidates"),
        }

    def _main_action_actor(self, entry: base.SessionEntry) -> str:
        """C-2-B：child 传 parentSessionId；无 parent 时 root 自身。"""
        return entry.parent_id or entry.session_id

    def _emit_main_action(
        self, phase: str, action: str, entry: base.SessionEntry, **extra: Any
    ) -> None:
        payload: Dict[str, Any] = {
            "kind": "main_action_" + phase,
            "eventId": "f34e_" + uuid.uuid4().hex,
            "sessionId": entry.session_id,
            "parentSessionId": entry.parent_id,
            "action": action,
            "via": "cherry_main_action",
            "actorSessionId": self._main_action_actor(entry),
            "atMs": self.now(),
        }
        payload.update(extra)
        self.emit(payload)

    def _main_action_fallback_fields(self, attempt: Mapping[str, Any]) -> Dict[str, Any]:
        return {
            "cause": attempt.get("cause"),
            "state": attempt.get("state"),
            "httpStatus": attempt.get("httpStatus"),
            "errorCode": attempt.get("errorCode"),
            "detail": attempt.get("detail"),
        }

    # -- 父级信号：结构化 terminal 投影（V10.3 H2=E） ----------------------

    def _terminal_projection(
        self, record: Any
    ) -> Optional[Dict[str, Any]]:
        """M13 V-M2/V-M9 子集投影；无 record（或非 Mapping）返回 None，不伪造。"""
        if not isinstance(record, Mapping):
            return None
        if not record.get("frameId"):
            return None
        terminal: Dict[str, Any] = {}
        for key in TERMINAL_PROJECTION_REQUIRED + TERMINAL_PROJECTION_OPTIONAL:
            if key in record:
                terminal[key] = record[key]
        return terminal

    def _terminal_attribution(
        self, terminal: Optional[Mapping[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        if not isinstance(terminal, Mapping) or not terminal:
            return None
        return {
            "frameId": terminal.get("frameId"),
            "actor": terminal.get("actor"),
            "state": terminal.get("state"),
            "cause": terminal.get("cause"),
        }

    def _guard_terminal_projection(
        self,
        entry: Optional[base.SessionEntry],
        terminal: Optional[Mapping[str, Any]],
        *,
        cause: Optional[str] = None,
    ) -> Optional[Dict[str, Any]]:
        """GN-004 ②：把核 record 的 7 字段投影改写为**守卫归因**的 terminal 投影。

        - 锚点（`frameId / targetSessionId / parentSessionId / confirmedAt`）沿用核 record；
        - `actor/state/cause` 强制 `guard / failed / (timeout|arbitrated)`；
        - **不改写、不伪造核 record 本身**；核归因以 `terminalAttribution.record` 并列保留。
        - 无 record 锚点（无 frameId）⇒ 返回 None（不生成假 terminal）。
        """
        if not isinstance(terminal, Mapping) or not terminal:
            return None
        frame_id = terminal.get("frameId")
        if not isinstance(frame_id, str) or not frame_id:
            return None
        cause_value = (
            cause if cause in GUARD_TERMINAL_CAUSES else GUARD_TERMINAL_DEFAULT_CAUSE
        )
        confirmed_at = terminal.get("confirmedAt")
        if not isinstance(confirmed_at, str) or not confirmed_at:
            confirmed_at = base.iso_from_ms(self.now()) or ""
        session_id = (
            entry.session_id
            if entry is not None
            else str(terminal.get("targetSessionId") or "")
        )
        # f34 C-f34-3：根记录 parentSessionId=null 是一等根语义，**不得**转成空串。
        # 子代理路径仍为非空 parent；None 仅在真实根（或未登记父）出现。
        raw_parent = terminal.get("parentSessionId")
        if raw_parent is None:
            raw_parent = entry.parent_id if entry is not None else None
        parent_out = raw_parent if raw_parent is None else str(raw_parent)
        return {
            "frameId": frame_id,
            "targetSessionId": str(
                terminal.get("targetSessionId") or session_id
            ),
            "parentSessionId": parent_out,
            "actor": GUARD_TERMINAL_ACTOR,
            "state": GUARD_TERMINAL_STATE,
            "cause": cause_value,
            "confirmedAt": confirmed_at,
        }

    def _construct_cancel_reason(
        self,
        entry: base.SessionEntry,
        decision: base.Decision,
        terminal: Optional[Mapping[str, Any]] = None,
        *,
        terminal_cause: Optional[str] = None,
    ) -> Dict[str, Any]:
        reason: Dict[str, Any] = {
            "reason": "hung",
            "sessionId": entry.session_id,
            "silenceMs": int(decision.silence_ms),
            "owner": {
                "projectId": entry.project_id or "",
                "agent": entry.agent,
                "treeRootId": self._root_id(entry.session_id),
            },
            "source": "arbiter",
        }
        # GN-004 ②：有 record 锚点时携带**守卫归因**的 terminal 投影；
        # 无 record 时不加 terminal 键（不伪造已终止）。
        guard_terminal = self._guard_terminal_projection(
            entry, terminal, cause=terminal_cause
        )
        if guard_terminal is not None:
            reason["terminal"] = guard_terminal
            record_attr = self._terminal_attribution(terminal)
            if record_attr is not None:
                mismatch = (
                    record_attr.get("actor") != GUARD_TERMINAL_ACTOR
                    or record_attr.get("state") != GUARD_TERMINAL_STATE
                    or record_attr.get("cause") != guard_terminal.get("cause")
                )
                reason["terminalAttribution"] = {
                    "source": "guard_projection",
                    "guard": {
                        "actor": guard_terminal["actor"],
                        "state": guard_terminal["state"],
                        "cause": guard_terminal["cause"],
                    },
                    "record": record_attr,
                    "mismatch": mismatch,
                }
        return reason

    def _capture_root_kernel_session_terminal(
        self,
        entry: base.SessionEntry,
        decision: base.Decision,
        terminal: Mapping[str, Any],
    ) -> Optional[Dict[str, Any]]:
        """f34 C-f34-3：root 四路同帧第③路 = 根会话自身 kernel session-level terminal。

        核 `/session/:id/terminate` 返回 session-level `cancelReason`（reason=hung /
        source=arbiter），但**原生不带 `terminal` 字段**（核当前只把 terminal 挂在工具
        part 上；根 strict 无 in-flight tool part，故无宿主 part）。因此这里**分开记录**：

        - `cancelReason`：核原生 session-level 锚（不篡改、不冒充核原生 terminal）；
        - `terminal`：与 record 同帧的守卫投影，显式标注
          `terminalOrigin=guard_projection_attached`；
        - `nativeTerminalPresent`：核原生 terminal 是否存在（诚实布尔，根为 false）；
        - `parentTaskPart="N/A"`：root 无父 task part（定义性，不伪造）。

        失败时返回 None（诚实降级），不阻断主终止链。
        """
        client = self._client
        if client is None or not entry.session_id:
            return None
        try:
            receipt = client.terminate(entry.session_id, decision.silence_ms)
        except Exception as exc:  # noqa: BLE001 - 诚实降级：不伪造核锚
            self.log("root kernel session-level terminal unavailable: %s" % exc)
            return None
        cancel_reason = receipt.get("cancelReason") if isinstance(receipt, Mapping) else None
        if not isinstance(cancel_reason, Mapping):
            return None
        native_terminal = cancel_reason.get("terminal")
        return {
            "source": "kernel_session_terminate",
            "cancelReason": dict(cancel_reason),
            "terminal": dict(terminal),
            "terminalOrigin": "guard_projection_attached",
            "nativeTerminalPresent": isinstance(native_terminal, Mapping),
            "parentTaskPart": "N/A",
        }

    def _emit_parent_projection_event(
        self,
        entry: base.SessionEntry,
        decision: base.Decision,
        result: Mapping[str, Any],
        *,
        reason: str,
    ) -> Dict[str, Any]:
        """V10.3 H2=E：父级信号只走结构化 terminal 投影，**零 user message**。"""
        record = result.get("record")
        kernel_terminal = self._terminal_projection(record)
        result_terminal = result.get("terminal")
        if isinstance(result_terminal, Mapping) and result_terminal.get("frameId"):
            terminal: Optional[Dict[str, Any]] = dict(result_terminal)
        else:
            terminal = self._guard_terminal_projection(entry, kernel_terminal)
        record_absent = terminal is None
        if record_absent:
            self.stats["parent_projection_record_absent"] += 1
        else:
            self.stats["parent_projection_emitted"] += 1
        parent_state = "unknown"
        if isinstance(record, Mapping) and record.get("state"):
            parent_state = str(record.get("state"))
        elif terminal is not None:
            parent_state = str(terminal.get("state") or "unknown")
        event: Dict[str, Any] = {
            "kind": "parent_notification_skipped",
            "eventId": "f34e_" + uuid.uuid4().hex,
            "sessionId": entry.session_id,
            "parentSessionId": entry.parent_id,
            "action": "notify_parent",
            "via": PARENT_SIGNAL_MODE,
            "attempted": False,
            "delivered": False,
            "reason": reason,
            "recordAbsent": record_absent,
            "parentState": parent_state,
            "userMessagesAdded": 0,
            "parentInterrupted": False,
            "parentProjection": {
                "mode": PARENT_SIGNAL_MODE,
                "userMessagesAdded": 0,
                "parentInterrupted": False,
            },
            "fallbackRetiredCondition": FALLBACK_RETIRED_CONDITION,
            "fallbackRetained": False,
            "legacyParentMessagePath": False,
            "silenceMs": int(decision.silence_ms),
            "atMs": self.now(),
        }
        if terminal is not None:
            event["terminal"] = dict(terminal)
        mapping_fields = self._mapping_failure_fields(entry.session_id)
        if mapping_fields:
            event.update(mapping_fields)
            event["honestPath"] = "mapping_missing"
        record_attr = self._terminal_attribution(kernel_terminal)
        if record_attr is not None:
            event["terminalAttribution"] = {
                "source": "guard_projection",
                "guard": {
                    "actor": (terminal or {}).get("actor"),
                    "state": (terminal or {}).get("state"),
                    "cause": (terminal or {}).get("cause"),
                },
                "record": record_attr,
                "mismatch": (
                    record_attr.get("actor") != (terminal or {}).get("actor")
                    or record_attr.get("state") != (terminal or {}).get("state")
                    or record_attr.get("cause") != (terminal or {}).get("cause")
                ),
            }
        self.emit(event)
        return event

    # -- 根起搏（内注续跑兜底） --------------------------------------------

    def _root_repacing_event(self, root_id: str, **extra: Any) -> Dict[str, Any]:
        kind = str(extra.pop("kind", "root_repacing"))
        payload: Dict[str, Any] = {
            "kind": kind,
            "rootSessionId": root_id,
            "mode": "inner_note_continuation",
            "perfectReplay": False,
            "prefixCacheClaim": False,
            "maxAttempts": int(self.config.max_root_attempts),
            "attempts": int(self._root_repacing_attempts.get(root_id, 0)),
        }
        # R2-4（M13 CORE-C1 T4 / H4=A 窄例外）：仅 root 自身 continuation 标
        # syntheticContinuation=true，继承原点（originSource=synthetic_inherited），
        # 且 newTurn=false。f34 侧只落事件标记，不写渲染层 VM、不伪造 originInputId。
        if kind in ("root_repacing_attempt", "root_repacing_result"):
            payload["syntheticContinuation"] = True
            payload["newTurn"] = False
            payload["originSource"] = "synthetic_inherited"
        payload.update(extra)
        return payload

    def _publish_root_pacing_signal(
        self, root_id: str, attempt: int, at_ms: int
    ) -> Dict[str, Any]:
        """f35：根起搏成功后向渲染层发布 root_pacing 通知信号（无 content，不弹 toast）。

        发布失败只登记计数 / WARN，**不影响起搏主流程**（起搏已 delivered）。
        """
        signal: Dict[str, Any] = {
            "signal_id": "root-pacing:%s:%d:%d" % (root_id, attempt, at_ms),
            "signal_type": "notification",
            "level": "L2",
            "session_id": root_id,
            "parent_session_id": None,
            "payload": {
                "kind": "root_pacing",
                "attempt": int(attempt),
                "root_session_id": root_id,
            },
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        try:
            outcome = self.bridge.publish_signal(signal)
        except Exception as exc:  # noqa: BLE001 —— 信号故障绝不打断起搏主流程
            self.stats["root_pacing_signal_failed"] += 1
            self.log(
                "[WARN] root_pacing 信号发布异常（忽略，不影响起搏）：%s: %s"
                % (type(exc).__name__, exc)
            )
            return {"delivered": False, "state": "exception", "detail": str(exc)}
        if outcome.get("delivered"):
            self.stats["root_pacing_signal_published"] += 1
        else:
            self.stats["root_pacing_signal_failed"] += 1
            self.log(
                "[WARN] root_pacing 信号未投递（忽略，不影响起搏）：state=%s detail=%s"
                % (outcome.get("state"), outcome.get("detail"))
            )
        return outcome

    def _schedule_root_repacing(
        self, entry: base.SessionEntry, decision: base.Decision, at_ms: int
    ) -> None:
        if not self.config.repacing_enabled:
            self.emit(
                self._root_repacing_event(
                    entry.session_id,
                    kind="root_repacing_skipped",
                    reason="repacing_disabled_by_config",
                    action="none",
                )
            )
            return
        root_id = entry.session_id
        if self._root_repacing_attempts.get(root_id, 0) >= self.config.max_root_attempts:
            self.emit(
                self._root_repacing_event(
                    root_id,
                    kind="root_repacing_exhausted",
                    reason="attempt_budget_exhausted",
                    action="escalate_human",
                )
            )
            self._pending_repacing.pop(root_id, None)
            return
        self._attempt_root_repacing(
            root_id,
            at_ms,
            cause="root_terminated",
            silence_ms=int(decision.silence_ms),
        )

    def _attempt_root_repacing(
        self, root_id: str, at_ms: int, *, cause: str, silence_ms: int = 0
    ) -> bool:
        attempts = int(self._root_repacing_attempts.get(root_id, 0))
        if attempts >= self.config.max_root_attempts:
            self.emit(
                self._root_repacing_event(
                    root_id,
                    kind="root_repacing_exhausted",
                    reason="attempt_budget_exhausted",
                    action="escalate_human",
                    cause=cause,
                    atMs=at_ms,
                )
            )
            self._pending_repacing.pop(root_id, None)
            self.stats["root_repacing_exhausted"] += 1
            return False
        attempts += 1
        self._root_repacing_attempts[root_id] = attempts
        self.stats["root_repacing_attempts"] += 1
        self.emit(
            self._root_repacing_event(
                root_id,
                kind="root_repacing_attempt",
                reason=cause,
                action="send_prompt",
                attempt=attempts,
                atMs=at_ms,
                silenceMs=silence_ms,
                promptText=CONTINUATION_TEXT,
            )
        )
        outcome = self.bridge.send_prompt(
            root_id, CONTINUATION_TEXT, agent=self.config.repacing_agent
        )
        delivered = bool(outcome.get("delivered"))
        self.emit(
            self._root_repacing_event(
                root_id,
                kind="root_repacing_result",
                reason=cause,
                action="continue" if delivered else "retry",
                attempt=attempts,
                delivered=delivered,
                state=outcome.get("state"),
                detail=outcome.get("detail"),
                httpStatus=outcome.get("httpStatus"),
                bridgeBaseUrl=outcome.get("bridgeBaseUrl"),
                atMs=self.now(),
            )
        )
        if delivered:
            self.stats["root_repacing_delivered"] += 1
            self._pending_repacing.pop(root_id, None)
            # f35（2026-11-09）：起搏成功 → 发布 root_pacing 信号（失败只登记，不影响主流程）。
            self._publish_root_pacing_signal(root_id, attempts, at_ms)
            return True
        self.stats["root_repacing_failed"] += 1
        self._pending_repacing[root_id] = {
            "nextRetryMs": self.now() + max(0, int(self.config.repacing_retry_ms)),
            "lastState": outcome.get("state"),
            "lastDetail": outcome.get("detail"),
        }
        return False

    def _drain_repacing_retries(self, at_ms: int) -> None:
        if self._stop_requested or not self.config.repacing_enabled:
            return
        for root_id in list(self._pending_repacing):
            pending = self._pending_repacing.get(root_id)
            if not pending:
                continue
            if root_id not in self.registry:
                self._pending_repacing.pop(root_id, None)
                self.emit(
                    self._root_repacing_event(
                        root_id,
                        kind="root_repacing_abandoned",
                        reason="root_not_in_scope",
                        action="none",
                    )
                )
                continue
            if at_ms < int(pending.get("nextRetryMs") or 0):
                continue
            self._attempt_root_repacing(
                root_id, at_ms, cause="retry_after_failed_repacing"
            )

    # -- 终止后动作（复用基类原语） ----------------------------------------

    def _post_terminate(
        self,
        entry: base.SessionEntry,
        decision: base.Decision,
        at_ms: int,
        result: Mapping[str, Any],
    ) -> None:
        if not result.get("confirmed"):
            return
        if self._is_root(entry):
            # H4=A：仅 root 自身 continuation 例外（允许 root user message）。
            self._schedule_root_repacing(entry, decision, at_ms)
            return
        if not entry.parent_id or result.get("deliveredToParent"):
            return
        if not self.config.parent_fallback_enabled:
            self._emit_parent_projection_event(
                entry, decision, result, reason="parent_projection_disabled"
            )
            return
        # V10.3 H2=E：父级信号 = 结构化 terminal 投影，**绝不发父/根裸 user prompt**。
        terminal = self._terminal_projection(result.get("record"))
        result_terminal = result.get("terminal")
        if terminal is None and not (
            isinstance(result_terminal, Mapping) and result_terminal.get("frameId")
        ):
            self._emit_parent_projection_event(
                entry, decision, result, reason="terminal_record_absent"
            )
            return
        self._emit_parent_projection_event(
            entry, decision, result, reason="terminal_record_present"
        )

    def _super_terminate_with_receipt(
        self,
        entry: base.SessionEntry,
        decision: base.Decision,
        at_ms: int,
        receipt: Mapping[str, Any],
    ) -> Dict[str, Any]:
        """复用基类 terminate_session 的全部仲裁 / 确认 / 事件语义。

        主进程 action server 已执行既有停止链；这里只把基类的核 `terminate` 调用替换为
        主进程回执，确认仍走基类 `_confirm_idle`（独立核状态腿）。
        """
        client = self._client
        if client is None:
            return super().terminate_session(entry, decision, at_ms)
        original = client.terminate
        client.terminate = lambda session_id, silence_ms: receipt  # type: ignore[method-assign]
        try:
            return super().terminate_session(entry, decision, at_ms)
        finally:
            client.terminate = original  # type: ignore[method-assign]

    # -- 传输观测接线（GAP-05） --------------------------------------------

    def _warn_transport_unwire_once(self) -> None:
        if self._transport_warned:
            return
        self._transport_warned = True
        channel = str(getattr(self.config, "transport_death_channel", "f34_to_kernel"))
        self.log(
            "[WARN] f34e transport observation NOT wired (channel=%s): %s; "
            "transportHealth will stay empty and transport-gated termination "
            "remains suppressed with explicit escalation (transportWired=false)"
            % (channel, self._transport_wire_error or "unknown")
        )
        self.emit(
            {
                "kind": TRANSPORT_WIRE_FAILED_KIND,
                "eventId": "f34e_" + uuid.uuid4().hex,
                "transportChannel": channel,
                "transportWired": False,
                "error": self._transport_wire_error or "unknown",
                "note": "explicit non-silent degradation; observe+escalation only",
                "atMs": self.now(),
            }
        )

    def wire_kernel_transport(
        self, sampler: Optional[Callable[[], Any]] = None
    ) -> bool:
        """把 `f34_to_kernel` 真实旁路采样器接到 comm_health（冻结 API）。"""
        channel = str(getattr(self.config, "transport_death_channel", "f34_to_kernel"))
        try:
            try:
                from . import comm_health as _comm_health  # type: ignore
            except ImportError:  # pragma: no cover - 非包导入兜底
                import comm_health as _comm_health  # type: ignore
            fn = sampler or make_kernel_transport_sampler(self)
            _comm_health.wire_samplers({channel: fn})
            self._transport_wired = True
            self._transport_wire_error = None
            self.log(
                "[INFO] f34e transport observation wired channel=%s (probe=/healthz "
                "fallback=session/status?busy_only=1)" % channel
            )
            return True
        except Exception as exc:  # noqa: BLE001 —— 接线失败显式降级，不静默
            self._transport_wired = False
            self._transport_wire_error = "%s: %s" % (type(exc).__name__, exc)
            self._warn_transport_unwire_once()
            return False

    def _collect_transport_once(self, at_ms: Optional[int] = None) -> None:
        if not self._transport_wired:
            return
        try:
            try:
                from . import comm_health as _comm_health  # type: ignore
            except ImportError:  # pragma: no cover
                import comm_health as _comm_health  # type: ignore
            _comm_health.collect_once(now_ms=at_ms)
        except Exception as exc:  # noqa: BLE001 —— 观测异常不崩 tick
            self.stats["transport_collect_errors"] += 1
            if self.stats["transport_collect_errors"] <= 1:
                self.log("[WARN] transport collect_once failed: %s" % exc)

    def refresh_sources(self, at_ms: int) -> None:
        """在既有 refresh 之后做一次廉价传输旁路采样（每 tick，已接线时）。"""
        result = super().refresh_sources(at_ms)
        self._collect_transport_once(at_ms)
        return result

    # -- 观察者不杀（模块17 §五 控制权 / §六 重启纪律 / §八#5 / G-1 A） -------

    def _transport_health_snapshot(
        self, now_ms: Optional[int] = None
    ) -> Dict[str, str]:
        """只读 comm_health `transport_health_view()`（纯缓存读，不触发探测）。

        异常 / 不可导入 → 空 dict（保守：不可观测 ≠ 死，绝不据此判死）。
        本方法**只观察**，不写 comm_health、不联网。
        """
        try:
            try:
                from . import comm_health as _comm_health  # type: ignore
            except ImportError:  # pragma: no cover - 非包导入兜底（HERE 已在 sys.path）
                import comm_health as _comm_health  # type: ignore
            view = _comm_health.transport_health_view(
                now_ms=self.now() if now_ms is None else int(now_ms)
            )
            return {str(k): str(v) for k, v in dict(view).items()}
        except Exception:  # noqa: BLE001 —— 观察面异常绝不升级为动作
            return {}

    def _transport_state_label(self, view: Mapping[str, str]) -> str:
        channel = str(getattr(self.config, "transport_death_channel", "f34_to_kernel"))
        if not self._transport_wired:
            return "unwired"
        value = view.get(channel)
        if value is None:
            return "unobservable"
        if value == TRANSPORT_HEALTH_NORMAL:
            return "connected"
        if value == TRANSPORT_DEATH_STATE:
            return "disconnected_confirmed"
        if value in ("reconnecting", "abnormal"):
            return "disconnected_suspected"
        return "unobservable"

    def _can_terminate_on_root_strict(
        self, entry: base.SessionEntry, decision: base.Decision
    ) -> bool:
        """已退役：rootStrict connected 终止路径不再可达（保留方法名供旧测试/文档查询）。

        旧 opt-in 字段 `transport_root_strict_connected_terminate` 仍可读，但不再启用
        terminate：connected 只是链路健康，不是独立死亡证据；rootStrict 到期只升级/
        等待人类裁决。
        """
        return False

    def _independent_death_evidence(self) -> Optional[str]:
        """返回独立死亡证据 reason（§四第 4 级），否则 ``None``。

        G-1 A 承重：**只有独立死亡证据**允许清理 / terminate；传输波动（hang/stale/slow）
        一律不判死。判死入口：
          1. 显式注入的 ``death_evidence_provider``（测试 / 外部独立证据桥）——
             返回非空即确认死；返回 None 即无证据（不回退 comm_health，保持确定性）。
          2. ``comm_health.transport_health_view()`` 中本通道 == ``disconnected_confirmed``
             （comm 四态 dead 的确定性映射；slow→reconnecting / unknown→abnormal 永不判死）。
        """
        provider = self._death_evidence_provider
        if provider is not None:
            try:
                reason = provider()
            except Exception:  # noqa: BLE001 —— 证据提供异常 = 无证据（保守）
                reason = None
            return str(reason) if reason else None
        view = self._transport_health_snapshot()
        channel = str(getattr(self.config, "transport_death_channel", "f34_to_kernel"))
        if view.get(channel) == TRANSPORT_DEATH_STATE:
            return "comm_health:%s=%s" % (channel, TRANSPORT_DEATH_STATE)
        return None

    def _observe_transport_fluctuation(
        self,
        entry: base.SessionEntry,
        decision: base.Decision,
        at_ms: int,
    ) -> Dict[str, Any]:
        """传输波动 → 标 abnormal / 升级 / 等待（观察）；**零 terminate、零终态**。

        GAP-05：日志与 observe 事件降频（默认 60s 一次 + 累计计数），并显式升级
        （EC-6/L2 结构化信号首次立即 + 每 5min），消除“永不终止且无升级”。
        """
        transport = self._transport_health_snapshot()
        channel = str(getattr(self.config, "transport_death_channel", "f34_to_kernel"))
        wired = bool(self._transport_wired)
        tstate = self._transport_state_label(transport)
        # G2 统一退役：connected + rootStrict 到期一律只升级/等待人类（原因区分：旧
        # rootStrict 终止路径已退役）；其余仍按传输波动抑制。
        root_strict_connected_blocked = (
            tstate == "connected"
            and self._is_root(entry)
            and bool((decision.details or {}).get("rootStrictMet"))
        )
        suppress_reason = (
            "root_strict_connected_terminate_retired"
            if root_strict_connected_blocked
            else "transport_fluctuation_not_death"
        )
        self.stats["transport_terminate_suppressed"] += 1
        now_ms = self.now()

        key = entry.session_id
        state = self._transport_observe.get(key)
        if state is None:
            if len(self._transport_observe) >= 256:
                self._transport_observe.pop(next(iter(self._transport_observe)), None)
            state = {
                "sessionId": key,
                "rootSessionId": self._root_id(key),
                "firstAtMs": now_ms,
                "lastLogAtMs": None,
                "lastEscalateAtMs": None,
                "count": 0,
                "emittedCount": 0,
            }
            self._transport_observe[key] = state
        state["count"] += 1
        count = int(state["count"])

        log_interval = max(
            0, int(getattr(self.config, "transport_observe_log_interval_ms", 60_000))
        )
        escalate_interval = max(
            0, int(getattr(self.config, "transport_escalate_interval_ms", 300_000))
        )

        last_log = state.get("lastLogAtMs")
        log_due = last_log is None or (now_ms - int(last_log)) >= log_interval
        if log_due:
            since_last = count - int(state.get("emittedCount") or 0)
            state["lastLogAtMs"] = now_ms
            state["emittedCount"] = count
            event: Dict[str, Any] = {
                "kind": TRANSPORT_OBSERVE_KIND,
                "eventId": "f34e_" + uuid.uuid4().hex,
                "sessionId": entry.session_id,
                "rootSessionId": state["rootSessionId"],
                "isRoot": self._is_root(entry),
                "action": "observe_escalate",
                "state": "abnormal",
                "reason": suppress_reason,
                "awaitingHumanDecision": True,
                "humanDecisionState": TRANSPORT_HUMAN_WAIT_STATE,
                "humanAction": "manual_handling",
                "deadDecisionReason": decision.reason,
                "silenceMs": int(decision.silence_ms),
                "treeSilenceMs": int(decision.tree_silence_ms),
                "transportChannel": channel,
                "transportWired": wired,
                "transportHealth": transport,
                "transportState": tstate,
                "suppressedCount": count,
                "suppressedSinceLast": since_last,
                "logIntervalMs": log_interval,
                "escalateIntervalMs": escalate_interval,
                "deadEvidence": None,
                "terminateInvoked": False,
                "terminalWritten": False,
                "note": (
                    "G-1 A: transport-triggered terminate retired; no confirmed death "
                    "evidence → terminate suppressed, escalate and await human "
                    "arbitration/manual handling (never kill live work on transport evidence)"
                ),
                "atMs": now_ms,
            }
            self.emit(event)
            self.log(
                "[OBSERVE] transport fluctuation on %s (%s); terminate suppressed "
                "(awaiting human arbitration/manual handling, no kill) count=%d "
                "transportWired=%s transportState=%s reason=%s"
                % (
                    entry.session_id,
                    decision.reason,
                    count,
                    str(wired).lower(),
                    tstate,
                    suppress_reason,
                )
            )

        last_escalate = state.get("lastEscalateAtMs")
        escalate_due = last_escalate is None or (
            (now_ms - int(last_escalate)) >= escalate_interval
        )
        if escalate_due:
            state["lastEscalateAtMs"] = now_ms
            self.stats["transport_escalations"] += 1
            message = (
                "f34e 收到终止候选但被抑制：会话 %s（rootStrict=%s）"
                "transportWired=%s, transportState=%s, reason=%s；未终止（无 confirmed "
                "独立死亡证据不杀活会话），等待人类裁决/人工处理，已累计抑制 %d 次"
                % (
                    entry.session_id,
                    str(bool((decision.details or {}).get("rootStrictMet"))).lower(),
                    str(wired).lower(),
                    tstate,
                    suppress_reason,
                    count,
                )
            )
            esc_event: Dict[str, Any] = {
                "kind": TRANSPORT_ESCALATE_KIND,
                "eventId": "f34e_" + uuid.uuid4().hex,
                "protocol": "EC-6",
                "level": "L2",
                "signalType": "transport_suppressed",
                "sessionId": entry.session_id,
                "rootSessionId": state["rootSessionId"],
                "isRoot": self._is_root(entry),
                "action": "escalate_human",
                "reason": suppress_reason,
                "awaitingHumanDecision": True,
                "humanDecisionState": TRANSPORT_HUMAN_WAIT_STATE,
                "humanAction": "manual_handling",
                "transportChannel": channel,
                "transportWired": wired,
                "transportHealth": transport,
                "transportState": tstate,
                "suppressedCount": count,
                "deadDecisionReason": decision.reason,
                "silenceMs": int(decision.silence_ms),
                "treeSilenceMs": int(decision.tree_silence_ms),
                "escalateIntervalMs": escalate_interval,
                "message": message,
                "terminateInvoked": False,
                "terminalWritten": False,
                "atMs": now_ms,
            }
            self.emit(esc_event)
            self._last_transport_escalation = dict(esc_event)
            self.log(
                "[ESCALATE][EC-6/L2] %s" % message
            )

        self._last_transport_suppressed = {
            "sessionId": entry.session_id,
            "rootSessionId": state["rootSessionId"],
            "isRoot": self._is_root(entry),
            "silenceMs": int(decision.silence_ms),
            "reason": decision.reason,
            "suppressReason": suppress_reason,
            "awaitingHumanDecision": True,
            "humanDecisionState": TRANSPORT_HUMAN_WAIT_STATE,
            "transportChannel": channel,
            "transportWired": wired,
            "transportHealth": transport,
            "transportState": tstate,
            "suppressedCount": count,
            "atMs": at_ms,
        }
        return {
            "attempted": False,
            "confirmed": False,
            "state": "observed_transport",
            "reason": suppress_reason,
            "awaitingHumanDecision": True,
            "humanDecisionState": TRANSPORT_HUMAN_WAIT_STATE,
            "humanAction": "manual_handling",
            "terminalWritten": False,
            "terminateInvoked": False,
            "transportWired": wired,
            "transportHealth": transport,
            "transportState": tstate,
            "deadEvidence": None,
            "silenceMs": int(decision.silence_ms),
            "transport_terminate_retired": True,
            "root_strict_connected_terminate": "refused_retired",
        }

    def terminate_session(
        self,
        entry: base.SessionEntry,
        decision: base.Decision,
        at_ms: int,
    ) -> Dict[str, Any]:
        # 模块17 G-1 A（2026-12-12 人类裁决）+ 2026-12-15 G2 统一退役：
        # **独立死亡证据是唯一清理前提**；无独立死亡证据永不 terminate。
        # 传输波动（hang/stale/slow）、rootStrict 到期、旧 opt-in 开关（True/False）
        # 一律 → 标 abnormal / 显式升级（EC-6/L2）/ 等待人类裁决（零 terminate、零终态）。
        death_reason = self._independent_death_evidence()
        if not death_reason:
            return self._observe_transport_fluctuation(entry, decision, at_ms)
        mapping_target: Optional[str] = None
        mapping_actor: Optional[str] = None
        mapping: Optional[session_mapping.KernelSessionMapping] = None
        mapping_gate = self.config.main_action_enabled and self._client is not None
        if mapping_gate:
            mapping_target, mapping_actor, mapping, resolution = (
                self._resolve_main_action_targets(entry)
            )
            if mapping_target is None:
                self._emit_main_action(
                    "mapping_missing",
                    "terminate",
                    entry,
                    mappingReason=resolution.reason if resolution else None,
                    mappingSource=resolution.source_path if resolution else None,
                    mappingCandidates=(
                        resolution.candidates_checked if resolution else 0
                    ),
                    mappingDetail=resolution.detail if resolution else None,
                )
        if mapping_gate and mapping_target is not None and mapping_actor is not None:
            # 2026-11-03（GN-004 ③）：稳定幂等键 —— 首次与 timeout 重取共用。
            idempotency_key = "f34e:%s:%s" % (entry.session_id, uuid.uuid4().hex)
            self._emit_main_action(
                "attempt",
                "terminate",
                entry,
                scope="subtree",
                idempotencyKey=idempotency_key,
                actorSessionId=mapping_actor,
                mappedSessionId=mapping_target,
                mappingSource=mapping.source if mapping else None,
            )
            attempt = self.main_action.terminate(
                mapping_target,
                mapping_actor,
                scope="subtree",
                idempotency_key=idempotency_key,
            )
            raw_result = attempt.get("result")
            main_result = dict(raw_result) if isinstance(raw_result, Mapping) else {}
            reconciled = False
            if (not attempt.get("ok")) and attempt.get("cause") == "timeout":
                # 主进程可能已执行成功但响应丢失：用同一 idempotencyKey 重取
                # `terminateClusterNode` 的幂等缓存；成功即判成功，不回落核直连。
                retry = self.main_action.terminate(
                    mapping_target,
                    mapping_actor,
                    scope="subtree",
                    idempotency_key=idempotency_key,
                )
                retry_raw = retry.get("result")
                retry_result = (
                    dict(retry_raw) if isinstance(retry_raw, Mapping) else {}
                )
                if retry.get("ok") and retry_result.get("ok") is True:
                    reconciled = True
                    self._emit_main_action(
                        "reconciled",
                        "terminate",
                        entry,
                        cause="timeout",
                        httpStatus=retry.get("httpStatus"),
                        idempotencyKey=idempotency_key,
                        result=retry_result,
                    )
                    attempt = retry
                    main_result = retry_result
            if attempt.get("ok") and main_result.get("ok") is True:
                # GN-004 ②：主进程 record 存在时，cancelReason 携带**守卫归因**
                # terminal 投影；无 record 时不加 terminal（不伪造）。
                terminal = self._terminal_projection(main_result.get("record"))
                receipt = {
                    "sessionId": entry.session_id,
                    "mode": "subtree",
                    "accepted": True,
                    "requestedAt": base.now_ms(),
                    "cancelReason": self._construct_cancel_reason(
                        entry, decision, terminal=terminal
                    ),
                    "via": "cherry_main_action",
                    "mainActionResult": main_result,
                }
                self._main_action_sessions.add(entry.session_id)
                self._main_action_pending[entry.session_id] = main_result
                try:
                    result = self._super_terminate_with_receipt(
                        entry, decision, at_ms, receipt
                    )
                finally:
                    self._main_action_sessions.discard(entry.session_id)
                    self._main_action_pending.pop(entry.session_id, None)
                if result.get("confirmed"):
                    # R2-1（M13）：核 record 原样 add-only 透传（不改写、不伪造）；
                    # 守卫归因走独立 terminal 投影。
                    record = main_result.get("record")
                    record_field: Dict[str, Any] = {}
                    if isinstance(record, Mapping):
                        record_field = {"record": dict(record)}
                        result["record"] = dict(record)
                        if terminal is None:
                            terminal = self._terminal_projection(record)
                    guard_terminal = self._guard_terminal_projection(entry, terminal)
                    if guard_terminal is not None:
                        record_field["terminal"] = dict(guard_terminal)
                        result["terminal"] = dict(guard_terminal)
                        attr = self._terminal_attribution(terminal)
                        if attr is not None:
                            result["terminalAttribution"] = {
                                "source": "guard_projection",
                                "guard": {
                                    "actor": guard_terminal["actor"],
                                    "state": guard_terminal["state"],
                                    "cause": guard_terminal["cause"],
                                },
                                "record": attr,
                                "mismatch": (
                                    attr.get("actor") != guard_terminal["actor"]
                                    or attr.get("state") != guard_terminal["state"]
                                    or attr.get("cause") != guard_terminal["cause"]
                                ),
                            }
                    self._emit_main_action(
                        "ok",
                        "terminate",
                        entry,
                        httpStatus=attempt.get("httpStatus"),
                        idempotencyKey=idempotency_key,
                        reconciled=reconciled,
                        result=main_result,
                        **record_field,
                    )
                    result["terminatedBy"] = "cherry_main_action"
                    result["terminationPath"] = (
                        "main_action_timeout_reconciled"
                        if reconciled
                        else "main_action"
                    )
                    result["mainActionReconciled"] = reconciled
                    result["mainActionResult"] = main_result
                    # f34 C-f34-3：根四路同帧第③路——根会话自身 kernel session-level terminal。
                    # 仅 root；子代理不走（其第③/④路由父 task part 承载，保持原语义）。
                    if self._is_root(entry):
                        root_terminal = result.get("terminal")
                        if not isinstance(root_terminal, Mapping):
                            root_terminal = terminal
                        if isinstance(root_terminal, Mapping) and root_terminal.get("frameId"):
                            kernel_session_terminal = (
                                self._capture_root_kernel_session_terminal(
                                    entry, decision, root_terminal
                                )
                            )
                            if kernel_session_terminal is not None:
                                result["kernelSessionTerminal"] = kernel_session_terminal
                                self.emit(
                                    {
                                        "kind": "root_kernel_session_terminal",
                                        "eventId": "f34e_" + uuid.uuid4().hex,
                                        "sessionId": entry.session_id,
                                        "rootSessionId": entry.session_id,
                                        "frameId": root_terminal.get("frameId"),
                                        **kernel_session_terminal,
                                        "guard": "f34e",
                                        "schemaVersion": "1.0.0",
                                        "tsMs": self.now(),
                                        "pid": os.getpid(),
                                    }
                                )
                    self._post_terminate(entry, decision, at_ms, result)
                    return result
                self._emit_main_action(
                    "fallback",
                    "terminate",
                    entry,
                    cause="main_action_unconfirmed",
                    state=result.get("state"),
                    httpStatus=attempt.get("httpStatus"),
                    detail=result.get("confirmDetail"),
                )
            elif attempt.get("ok"):
                self._emit_main_action(
                    "fallback",
                    "terminate",
                    entry,
                    cause="main_action_not_confirmed",
                    state=main_result.get("state"),
                    httpStatus=attempt.get("httpStatus"),
                    detail=main_result.get("reason"),
                    result=main_result,
                )
            else:
                self._emit_main_action(
                    "fallback",
                    "terminate",
                    entry,
                    **self._main_action_fallback_fields(attempt),
                )
        result = super().terminate_session(entry, decision, at_ms)
        if result.get("confirmed"):
            result.setdefault("terminatedBy", "f34d_hang_guard")
            result["terminationPath"] = "kernel_direct"
        mapping_fields = self._mapping_failure_fields(entry.session_id)
        if mapping_fields:
            result.update(mapping_fields)
            result["honestPath"] = "mapping_missing"
            if "record" not in result:
                result["recordAbsent"] = True
                result["parentState"] = "unknown"
        self._post_terminate(entry, decision, at_ms, result)
        return result

    # -- tick：终止/上判后按窗口重试失败的根起搏 ---------------------------

    def tick(self, at_ms: Optional[int] = None) -> base.Decision:
        self._last_transport_suppressed = None
        decision = super().tick(at_ms)
        if not self._stop_requested:
            self._drain_repacing_retries(self.now())
        if self._last_transport_suppressed is not None:
            # 传输波动 / rootStrict 终止退役：对外决策与心跳统一显示为 abnormal（观察），
            # 不显示 terminate；显式标记等待人类裁决/人工处理。
            observed_at = self.now() if at_ms is None else int(at_ms)
            suppressed = dict(self._last_transport_suppressed)
            suppress_reason = str(
                suppressed.get("suppressReason") or "transport_fluctuation_not_death"
            )
            decision_reason = "%s: %s" % (
                suppress_reason,
                suppressed.get("reason"),
            )
            self._write_heartbeat(
                observed_at,
                "abnormal",
                {
                    "decision": {
                        "kind": "abnormal_transport_observe",
                        "target": suppressed.get("sessionId"),
                        "reason": decision_reason,
                        "awaitingHumanDecision": True,
                        "humanDecisionState": TRANSPORT_HUMAN_WAIT_STATE,
                    },
                    "awaitingHumanDecision": True,
                    "humanDecisionState": TRANSPORT_HUMAN_WAIT_STATE,
                    "transportSuppressed": suppressed,
                },
            )
            decision = base.Decision(
                kind="abnormal_transport_observe",
                target=suppressed.get("sessionId"),
                reason=decision_reason,
                silence_ms=int(suppressed.get("silenceMs") or 0),
                tree_silence_ms=int(decision.tree_silence_ms),
                candidates=decision.candidates,
                alerts=decision.alerts,
                details={
                    **dict(decision.details or {}),
                    "awaitingHumanDecision": True,
                    "humanDecisionState": TRANSPORT_HUMAN_WAIT_STATE,
                },
            )
        self._persist_state()
        return decision

    # -- heartbeat / pidfile（独立 kind 与路径） ---------------------------

    def _write_heartbeat(
        self,
        at_ms: int,
        state: str,
        extra: Optional[Mapping[str, Any]] = None,
    ) -> None:
        self._seq += 1
        payload: Dict[str, Any] = {
            "schemaVersion": base.SCHEMA_VERSION,
            "kind": HEARTBEAT_KIND,
            "guard": "f34e",
            "pid": os.getpid(),
            "asOfMs": at_ms,
            "asOf": base._iso_now(at_ms),
            "seq": self._seq,
            "state": state,
            "tickMs": self.config.tick_ms,
            "staleFactor": self.config.stale_factor,
            "windowMs": self.config.window_ms,
            "graceMs": self.config.grace_ms,
            "kernelBaseUrl": self._endpoint.base_url if self._endpoint else None,
            "kernelSource": self._endpoint.source if self._endpoint else None,
            "leaseId": self._endpoint.lease_id if self._endpoint else None,
            "sessions": len(self.registry),
            "eurekaRootIds": sorted(self.eureka_root_ids),
            "eurekaAgent": self.config.eureka_agent,
            "rootRepacingSupport": self._root_repacing_support(),
            "rootRepacingAttempts": dict(self._root_repacing_attempts),
            "rootRepacingPending": sorted(self._pending_repacing),
            "bridgeSidecarPath": self.config.bridge_sidecar_path,
            "mainActionEnabled": self.config.main_action_enabled,
            "mainActionSidecarPath": self.config.main_action_sidecar_path,
            "sessionMappingEnabled": self.session_mapper is not None,
            "agentsDbPaths": (
                list(self.session_mapper.paths) if self.session_mapper else []
            ),
            "stream": self.stream_state.snapshot(),
            "stats": dict(self.stats),
            "lastTickMs": self._last_tick_ms,
            "inventory": self._inventory_snapshot(),
        }
        transport_view = self._transport_health_snapshot(now_ms=at_ms)
        payload.update(
            {
                "transportWired": bool(self._transport_wired),
                "transportHealth": transport_view,
                "transportState": self._transport_state_label(transport_view),
                "transportEscalation": self._last_transport_escalation,
                "terminatePolicy": {
                    "transport_terminate_retired": True,
                    "root_strict_connected_terminate": "refused_retired",
                    "legacy_switch_readable": {
                        "transport_terminate_retired": bool(getattr(
                            self.config, "transport_terminate_retired", True)),
                        "transport_root_strict_connected_terminate": bool(getattr(
                            self.config, "transport_root_strict_connected_terminate", False)),
                    },
                },
            }
        )
        if extra:
            payload.update(dict(extra))
        self._persist_heartbeat(payload)

    def _acquire_pidfile(self) -> bool:
        existing = base.read_json(self.config.pidfile_path)
        if existing and self._pidfile_owner_is_live_guard(existing):
            return False
        base.atomic_write_json(
            self.config.pidfile_path,
            {
                "schemaVersion": base.SCHEMA_VERSION,
                "kind": PIDFILE_KIND,
                "guard": "f34e",
                "pid": os.getpid(),
                "startedAtMs": self.now(),
                "startedAt": base._iso_now(self.now()),
                "eventsPath": self.config.events_path,
                "heartbeatPath": self.config.heartbeat_path,
                "bridgeSidecarPath": self.config.bridge_sidecar_path,
            },
        )
        self._restore_state()
        return True


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def _build_parser() -> argparse.ArgumentParser:
    parser = base._build_parser()
    parser.description = (
        "F34-E eureka hang guard: monitor eureka roots and their subtrees; "
        "structured parent terminal projection (no parent prompt) + root inner-note continuation."
    )
    parser.set_defaults(
        events=DEFAULT_EVENTS_PATH,
        heartbeat=DEFAULT_HEARTBEAT_PATH,
        pidfile=DEFAULT_PIDFILE_PATH,
        log=DEFAULT_LOG_PATH,
        scope_directory=None,
    )
    parser.add_argument("--bridge-sidecar", default=DEFAULT_BRIDGE_SIDECAR_PATH)
    parser.add_argument("--bridge-timeout", type=float, default=3.0)
    parser.add_argument("--bridge-host", default=None)
    parser.add_argument(
        "--main-action-sidecar", default=DEFAULT_MAIN_ACTION_SIDECAR_PATH
    )
    parser.add_argument("--main-action-timeout", type=float, default=2.0)
    parser.add_argument("--no-main-action", action="store_true")
    parser.add_argument(
        "--agents-db",
        action="append",
        default=None,
        help=(
            "Cherry agents.db path (repeatable; also accepts runtime/instances/<tag> "
            "or userData directory). Kernel ses_* -> Cherry session id read-only mapping."
        ),
    )
    parser.add_argument(
        "--agents-db-auto",
        action="store_true",
        help=(
            "bounded discovery of runtime/instances/*/userData/Data/agents.db "
            "+ EUREKA_AGENTS_DB; a kernel id must match uniquely, no guessing "
            "(enabled by default; use --no-agents-db-auto to disable)"
        ),
    )
    parser.add_argument(
        "--no-agents-db-auto",
        action="store_true",
        help="disable default bounded agents.db discovery (requires --agents-db)",
    )
    parser.add_argument("--no-session-mapping", action="store_true")
    parser.add_argument("--eureka-agent", default="eureka")
    parser.add_argument("--repacing-retry-ms", type=int, default=5_000)
    parser.add_argument("--no-repacing", action="store_true")
    parser.add_argument("--no-parent-fallback", action="store_true")
    return parser


def _split_agents_db_values(values: Optional[Sequence[str]]) -> Tuple[str, ...]:
    out: List[str] = []
    for raw in values or ():
        if not isinstance(raw, str):
            continue
        for chunk in raw.split(","):
            text = chunk.strip()
            if text:
                out.append(text)
    return tuple(out)


def config_from_args(args: argparse.Namespace) -> EurekaConfig:
    base_config = base.config_from_args(args)
    values = dict(base_config.__dict__)
    values.update(
        {
            "bridge_sidecar_path": args.bridge_sidecar,
            "bridge_prompt_timeout_s": args.bridge_timeout,
            "bridge_host_override": args.bridge_host,
            "main_action_sidecar_path": args.main_action_sidecar,
            "main_action_timeout_s": args.main_action_timeout,
            "main_action_enabled": not args.no_main_action,
            "eureka_agent": args.eureka_agent,
            "repacing_retry_ms": args.repacing_retry_ms,
            "repacing_enabled": not args.no_repacing,
            "parent_fallback_enabled": not args.no_parent_fallback,
            "session_mapping_enabled": not args.no_session_mapping,
            "agents_db_paths": _split_agents_db_values(args.agents_db),
            "agents_db_auto_discover": bool(args.agents_db_auto)
            or (not args.no_agents_db_auto),
        }
    )
    return EurekaConfig(**values)


def main(argv: Optional[Sequence[str]] = None) -> int:
    args = _build_parser().parse_args(argv)
    config = config_from_args(args)

    if args.check_freshness:
        result = base.check_freshness(
            config.heartbeat_path,
            tick_ms=config.tick_ms,
            stale_factor=config.stale_factor,
        )
        if args.json:
            print(json.dumps(result, ensure_ascii=False, indent=2))
        else:
            print("%s: %s" % (result["state"], result["reason"]))
        return 0 if result["state"] == "fresh" else 2

    guard = EurekaHangGuard(config)
    # GAP-05：standalone（--hold-run / --run-foreground / detached / --once）
    # 均汇入本入口；启动时实际接线 f34_to_kernel 传输观测（失败显式 false + WARN）。
    guard.wire_kernel_transport()
    if args.once:
        guard._started_at_ms = guard.now()
        if not guard._acquire_pidfile():
            print(
                "another f34e eureka guard is already running (pidfile=%s)"
                % config.pidfile_path
            )
            return 3
        endpoint = guard._resolve_endpoint()
        if endpoint and config.stream_mode:
            guard._start_stream()
        if config.stream_mode and args.warmup_ms > 0:
            guard.clock.sleep(args.warmup_ms / 1000.0)
        try:
            guard.tick()
        finally:
            guard._stop_stream()
            guard._write_heartbeat(guard.now(), "stopped", {"stopReason": "once"})
            guard._release_pidfile()
        return 0
    return guard.run()


if __name__ == "__main__":
    sys.exit(main())

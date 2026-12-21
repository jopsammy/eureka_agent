"""exec 主平面（router）：gateway + 真进程分片之上的路由 / 聚合 / 故障恢复。

拓扑：
    gateway（event/，单写者 + lease 权威）
        ↑ HTTP 写通道
    shard_worker 子进程 × N（持有分配到的 session，运行 turn）
        ↑ HTTP（127.0.0.1:随机端口）
    exec router（本文件，主进程；对客户端暴露 session/http_api）

纪律：
- 本平面**不写账本**：session 事实由 shard 经 gateway 追加；终态由生命周期写入器路径
  （`port.request_terminal`）请求落账。
- 分片死亡 → 受影响 session **fail-closed**（409 `EUREKA_SHARD_DOWN`），不静默假就绪；
  随后按账本恢复：终态 `failed` 恰好一次 + 重新放置 + `seq` 无空洞。
- 只 kill / 清理**本实例记录**的分片 PID（由 `aep/pool.py` 管理）。
"""

from __future__ import annotations

import concurrent.futures
import http.client
import json
import os
import re
import sys
import tempfile
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Mapping
from urllib.parse import quote

from errors import ERROR_CODES, ExecutionError
from http_keepalive import HttpKeepAlivePool
from ids import SESSION_RE, new_message_id, new_session_id

# TX-4A：durable V2 终止受理（控制面记录）。导入面兼容三种启动方式：
# 1) `python modules/模块i_EurekaProkaryon/session/server.py`（repo 根在 sys.path -> modules.* 命名空间包）
# 2) `python session/server.py`（模块目录在 sys.path -> event.*）
# 3) pytest（模块目录 / aep 目录在 sys.path）
try:  # pragma: no cover - 导入面随启动方式变化
    from modules.模块i_EurekaProkaryon.event.terminal_txn import (
        TerminalTxnControlStore,
        TxnError,
        validate_request_fields,
    )
    from modules.模块i_EurekaProkaryon.event.terminal_txn_exec import TerminalTxnExecutor
except ImportError:  # pragma: no cover
    try:
        from 模块i_EurekaProkaryon.event.terminal_txn import (  # type: ignore[no-redef]
            TerminalTxnControlStore,
            TxnError,
            validate_request_fields,
        )
        from 模块i_EurekaProkaryon.event.terminal_txn_exec import (  # type: ignore[no-redef]
            TerminalTxnExecutor,
        )
    except ImportError:
        from event.terminal_txn import (  # type: ignore[no-redef]
            TerminalTxnControlStore,
            TxnError,
            validate_request_fields,
        )
        from event.terminal_txn_exec import TerminalTxnExecutor  # type: ignore[no-redef]

_IDLE, _BUSY, _TERMINAL = "idle", "busy", "terminal"
_TERMINAL_EVENT = "session.terminal"
_CLOSED_CODES = set(ERROR_CODES)
# G2=B：shard 租约只读计数聚合（router ``/healthz`` additive；跨进程只读）。
_LEASE_AGG_KEYS = (
    "renew_failures_total",
    "heartbeat_lock_timeouts_total",
    "lease_lost_total",
)
_LEASE_AGG_SHARD_KEYS = {
    "renew_failures_total": "lease_renew_failures_total",
    "heartbeat_lock_timeouts_total": "lease_heartbeat_lock_timeouts_total",
    "lease_lost_total": "lease_lost_total",
}
_SEMVER_RE = re.compile(r"^(\d+)\.\d+\.\d+$")
# TX-4 接线：router 侧会话树固定标识（scope 解析的 tree 归属）。
_ROUTER_TREE_ID = "eureka-router"
# F2：strict 发现的分页上界（有界翻页；超界仍非空 → TX_UNAVAILABLE，不静默截断）。
_DISCOVERY_PAGE_LIMIT = 200
_DISCOVERY_MAX_PAGES = 50
# K1（1101 会话假死）：`/session/status` 快速路径的 busy 扫描有界翻页上界
# （每分片 `GET /session?state=busy`；busy 数量远小于全量历史，仅作防失控上界）。
_BUSY_SCAN_MAX_PAGES = 10
# K1：`/session/status` 快照分页上界（读模型单页 ≤200 的契约不变）。
_STATUS_PAGE_LIMIT = 200
_STATUS_MAX_PAGES = 20
# W6-A：带 workspace_root 过滤时 readmodel 全量枚举（先取全候选再过滤/分页）。
_SESSION_LIST_FULL_PAGE_LIMIT = 200
_SESSION_LIST_FULL_MAX_PAGES = 2000
# K1：status 快照 catch_up 的最短间隔（≤500ms 的短 TTL；高频轮询风暴下不再每请求全扫账本）。
_STATUS_CATCHUP_MIN_INTERVAL_S = 0.5
_TXN_STATUS_BY_CODE = {
    "TX_INVALID_SCOPE": 400,
    "TX_INVALID_TRANSITION": 409,
    "TX_IDEMPOTENCY_MISMATCH": 409,
    "TX_CONFLICT_TERMINAL_CONFIRMED": 409,
    "TX_CONFLICT_SCOPE": 409,
    "TX_FENCED": 409,
    "TX_PERMISSION_DENIED": 403,
    "TX_NOT_FOUND": 404,
    "TX_UNAVAILABLE": 503,
}


def _default_terminal_txn_db() -> str:
    """控制面 durable DB 路径（`EUREKA_TERMINAL_TXN_DB` 可覆盖；派生次序见下）。"""
    explicit = (os.environ.get("EUREKA_TERMINAL_TXN_DB") or "").strip()
    if explicit:
        return explicit
    truth_db = (os.environ.get("EUREKA_TRUTH_DB") or "").strip()
    if truth_db:
        return os.path.join(os.path.dirname(os.path.abspath(truth_db)), "terminal_txn.db")
    user_data = (os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return os.path.join(os.path.abspath(os.path.expanduser(user_data)),
                            "kernel", "terminal_txn.db")
    return os.path.join(tempfile.gettempdir(), "eureka_terminal_txn.db")


def _router_env_int(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, str(default)) or default)
    except (TypeError, ValueError):
        return int(default)


def _router_env_float(name: str, default: float) -> float:
    try:
        return float(os.environ.get(name, str(default)) or default)
    except (TypeError, ValueError):
        return float(default)


def _router_env_bool(name: str, default: bool) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return str(raw).strip().lower() not in ("0", "false", "off", "no", "")


# summarize 的路由超时（shard 侧为同步模型调用，可能 10s+；默认 8s 会误判
# EUREKA_SHARD_DOWN）。默认 180s；``EUREKA_SUMMARIZE_TIMEOUT_S`` 可覆盖，
# 下限 30s（数值低于 30 抬高到 30），非法/空回退 180。**仅 summarize 使用**，
# 不改其它能力默认 8s。
def _summarize_timeout_s() -> float:
    raw = os.environ.get("EUREKA_SUMMARIZE_TIMEOUT_S")
    text = "" if raw is None else str(raw).strip()
    try:
        value = float(text) if text else 180.0
    except (TypeError, ValueError):
        value = 180.0
    if value < 30.0:
        value = 30.0
    return value


def _project_binding(events: list[dict]) -> dict:
    """从 durable 账本重建 agent/model/variant 绑定（f45 P6；重放不信任 body）。"""
    out: dict = {}
    for row in sorted(events, key=lambda item: int(item.get("seq", -1))):
        etype = row.get("type")
        data = row.get("data") if isinstance(row.get("data"), dict) else {}
        if etype == "session.agent.bound":
            agent = data.get("agent")
            if isinstance(agent, str) and agent:
                out["agent"] = agent
        elif etype == "session.model.selected":
            provider = data.get("provider")
            model_id = data.get("model_id")
            if isinstance(provider, str) and provider and \
                    isinstance(model_id, str) and model_id:
                out["model"] = {"provider": provider, "model_id": model_id}
            if "variant" in data:
                value = data.get("variant")
                out["variant"] = value if isinstance(value, str) and value else None
    return out


_SUSPECT_SHARD_MESSAGE = "分片健康待确认（suspect：不写终态 / 不 mark_dead）"
# G10/G17：这些事件仅表示会话元数据/绑定，不构成「已开 run」的证据。
_NO_RUN_EVENT_TYPES = frozenset({
    "session.created", "session.agent.bound", "session.model.selected",
})


def _port_fetch_events_paged(port: Any, session_id: str, *, after_seq: int = -1,
                             max_events: int = 5000, page_limit: int = 200) -> list[dict]:
    """分页拉取（每页 ≤200，避免 limit>200 单请求大包）；页上限由 max_events 界定。"""
    page_limit = max(1, min(200, int(page_limit)))
    rows: list[dict] = []
    after = int(after_seq)
    pages = max(1, (int(max_events) + page_limit - 1) // page_limit)
    for _ in range(pages):
        page = port.fetch_events(session_id=session_id, after_seq=after, limit=page_limit)
        if not page:
            break
        rows.extend(page)
        try:
            max_seq = max(int(r.get("seq", -1)) for r in page)
        except Exception:  # noqa: BLE001
            break
        if len(page) < page_limit or max_seq <= after:
            break
        after = max_seq
    return rows[: int(max_events)]


def _port_latest_events_by_type(port: Any, session_id: str, types) -> list[dict]:
    """取每 type 最新一条（按 seq 升序）。优先 EventPort 高效实现；旧测试双回退分页 200。"""
    wanted_types = tuple(dict.fromkeys(str(t) for t in (types or ()) if isinstance(t, str) and t))
    if not wanted_types:
        return []
    fn = getattr(port, "latest_events_by_type", None)
    if callable(fn):
        try:
            rows = fn(session_id=session_id, types=wanted_types)
        except TypeError:
            rows = fn(session_id, wanted_types)
        return [dict(r) for r in (rows or []) if isinstance(r, dict)]
    wanted = set(wanted_types)
    best: dict[str, dict] = {}
    after = -1
    for _ in range(25):
        try:
            page = port.fetch_events(session_id=session_id, after_seq=after, limit=200)
        except Exception:
            break
        if not page:
            break
        max_seq = after
        for row in page:
            if not isinstance(row, dict):
                continue
            if row.get("aggregate_id") and row.get("aggregate_id") != session_id:
                continue
            try:
                seq_val = int(row.get("seq", -1))
            except (TypeError, ValueError):
                continue
            max_seq = max(max_seq, seq_val)
            etype = row.get("type")
            if etype in wanted:
                cur = best.get(etype)
                if cur is None or seq_val > int(cur.get("seq", -1)):
                    best[etype] = row
        if max_seq <= after or len(page) < 200:
            break
        after = max_seq
    return sorted(best.values(), key=lambda r: int(r.get("seq", -1)))


def _port_latest_event(port: Any, session_id: str) -> dict | None:
    """当前聚合最新事件（seq 最大）；优先 O(1)/head；旧测试双分页 200 回退。"""
    fn = getattr(port, "latest_event", None)
    if callable(fn):
        try:
            row = fn(session_id=session_id)
        except TypeError:
            row = fn(session_id)
        return dict(row) if isinstance(row, dict) else None
    latest: dict | None = None
    after = -1
    for _ in range(25):
        try:
            page = port.fetch_events(session_id=session_id, after_seq=after, limit=200)
        except Exception:
            break
        if not page:
            break
        max_seq = after
        for row in page:
            if not isinstance(row, dict):
                continue
            if row.get("aggregate_id") and row.get("aggregate_id") != session_id:
                continue
            try:
                seq_val = int(row.get("seq", -1))
            except (TypeError, ValueError):
                continue
            max_seq = max(max_seq, seq_val)
            if latest is None or seq_val > int(latest.get("seq", -1)):
                latest = row
        if max_seq <= after or len(page) < 200:
            break
        after = max_seq
    return dict(latest) if latest is not None else None


def _port_get_event(port: Any, event_id: str) -> tuple[bool, dict | None]:
    """按 event_id O(1) 反查：(supported, row|None)。旧测试双无能力 → (False, None)。"""
    fn = getattr(port, "get_event", None)
    if not callable(fn):
        return False, None
    try:
        row = fn(event_id=event_id)
    except NotImplementedError:
        return False, None
    except TypeError:
        try:
            row = fn(event_id)
        except NotImplementedError:
            return False, None
    return True, dict(row) if isinstance(row, dict) else None


def _release_port_lease(port: Any, *, session_id: str, executor_id: str,
                        shard_id: str | None, fencing_token: int) -> None:
    """释放 lease（兼容不接受 shard_id 的旧测试双；失败静默）。"""
    try:
        try:
            port.release(session_id=session_id, executor_id=executor_id,
                         shard_id=shard_id, fencing_token=int(fencing_token))
        except TypeError:
            port.release(session_id=session_id, executor_id=executor_id,
                         fencing_token=int(fencing_token))
    except Exception:  # noqa: BLE001
        pass


def _probe_pool_health(pool: Any, shard_id: str, timeout_s: float = 2.0) -> str:
    """三态探活：优先 pool.probe_shard（去抖）；旧测试池回退 shard_serviceable。"""
    if pool is None or not shard_id:
        return "dead"
    fn = getattr(pool, "probe_shard", None)
    if callable(fn):
        try:
            return str(fn(shard_id, timeout_s=max(2.0, float(timeout_s))))
        except TypeError:
            try:
                return str(fn(shard_id))
            except Exception:  # noqa: BLE001
                return "suspect"
        except Exception:  # noqa: BLE001
            return "suspect"
    try:
        serviceable = bool(pool.shard_serviceable(shard_id, timeout_s=timeout_s))
    except Exception:  # noqa: BLE001
        serviceable = False
    return "healthy" if serviceable else "dead"


def _canonical_axes_for_frame(frame: dict) -> dict | None:
    """K1a：复用 execution 的模块17 公开契约适配（避免第二套 axes 派生逻辑）。"""
    try:
        from execution import build_canonical_axes  # noqa: PLC0415
        return build_canonical_axes(frame)
    except Exception:  # noqa: BLE001 - 不可派生不反噬读面
        return None


def _default_workspace_root(config) -> str:
    """有效工程仓默认根（单一实现见 execution，与 prompt_assembly._repo_root 同源）。"""
    from execution import _default_workspace_root as _impl  # noqa: PLC0415
    return _impl(config)


def _effective_workspace_root(metadata, repo_root, default_root: str) -> str:
    from execution import _effective_workspace_root as _impl  # noqa: PLC0415
    return _impl(metadata, repo_root, default_root)


def _normalize_workspace_key(raw) -> str:
    from execution import _normalize_workspace_key as _impl  # noqa: PLC0415
    return _impl(raw)


def _workspace_root_from_created_data(created_data: dict | None) -> str:
    """从出生事实还原会话 repo_root（data.workspace_root → info.metadata → data.metadata）。"""
    if not isinstance(created_data, dict):
        return ""
    root = created_data.get("workspace_root")
    if isinstance(root, str) and root.strip():
        return root
    info = created_data.get("info")
    metadata = info.get("metadata") if isinstance(info, dict) else None
    if isinstance(metadata, dict):
        value = metadata.get("workspace_root")
        if isinstance(value, str) and value.strip():
            return value
    metadata = created_data.get("metadata")
    if isinstance(metadata, dict):
        value = metadata.get("workspace_root")
        if isinstance(value, str) and value.strip():
            return value
    return ""


def _effective_workspace_from_created_data(created_data, default_root: str) -> str:
    """从 durable ``session.created`` 恢复有效 workspace_root（metadata 优先 → repo_root）。"""
    metadata = None
    repo_root = ""
    if isinstance(created_data, dict):
        info = created_data.get("info")
        candidates = []
        if isinstance(info, dict) and isinstance(info.get("metadata"), dict):
            candidates.append(info.get("metadata"))
        if isinstance(created_data.get("metadata"), dict):
            candidates.append(created_data.get("metadata"))
        for candidate in candidates:
            value = candidate.get("workspace_root")
            if isinstance(value, str) and value.strip():
                metadata = candidate
                break
        if metadata is None and candidates:
            metadata = candidates[0]
        root = created_data.get("workspace_root")
        if isinstance(root, str) and root.strip():
            repo_root = root
    return _effective_workspace_root(metadata, repo_root, default_root)


def _workspace_root_from_create_body(body: dict | None) -> str:
    """create 请求体中的会话 repo_root（location.directory 优先，其次 metadata.workspace_root）。"""
    if not isinstance(body, dict):
        return ""
    location = body.get("location")
    if isinstance(location, dict):
        loc_dir = location.get("directory")
        if isinstance(loc_dir, str) and loc_dir.strip():
            return loc_dir
    metadata = body.get("metadata")
    if isinstance(metadata, dict):
        value = metadata.get("workspace_root")
        if isinstance(value, str) and value.strip():
            return value
    return ""


@dataclass
class SessionMeta:
    session_id: str
    agent: str
    model: dict
    created_at_ms: int
    shard_id: str
    state: str = _IDLE
    version: int = 0
    seq: int = -1
    fencing_token: int = 1
    active_message_id: str | None = None
    terminal_reason: str | None = None
    # Phase0 K3（add-only）：最近一次 session.status.reason（lease 回收对账面；随 shard 帧同步）。
    last_status_reason: str | None = None
    terminal_event_id: str | None = None
    # 2026-12-04（add-only）：终态 error_code（failed 时非空；app 错误映射用）。
    terminal_error_code: str | None = None
    updated_at_ms: int = 0
    executor_pid: int | None = None
    recovered_from: str | None = None
    # P11（add-only）：委派子会话锚（来自 shard 帧 / create 请求体）。
    title: str = ""
    parent_id: str = ""
    # FIX（2026-11-18）：读面 metadata 投影（parentCherryId 等；来自 shard 帧 / create 请求体）。
    metadata: dict = field(default_factory=dict)
    # W6-A 列表行（add-only）：会话级 repo_root 原始值（来自发现行 / 出生事实）与默认根。
    repo_root: str = ""
    workspace_root_default: str = ""
    # f45 P6（add-only）：会话绑定 variant（与 agent/model 一并随 shard 帧同步）。
    variant: str | None = None
    # TX-4A（add-only）：durable 终止受理记录（`/state` 投影用；不是终止事实）。
    terminal_txn_id: str | None = None
    terminal_accepted_at: str | None = None
    # R15 W1-E7（add-only）：run 身份（shard 帧同步；run 1 = 0，run k = 上一 terminal seq）。
    run_start_seq: int = 0
    # G14：可续中断读面（interrupted 的 resumable 语义；非 interrupted 为 None）。
    lifecycle: str | None = None
    terminal_resumable: bool | None = None
    # K1a（add-only）：canonical 四轴余下两轴 + 读面同形（值从 shard / durable view 同步，
    # 未同步到事实时保持 None，不臆造）。
    liveness: str | None = None
    suspend_kind: str | None = None
    # G11/G16：recover 审计/并发协调（不进入 frame 外部契约）。
    recover_writer_active: bool = False
    recover_pending_adopt: bool = False
    recover_error: str | None = None

    def _frame_lifecycle(self) -> str | None:
        if isinstance(self.lifecycle, str) and self.lifecycle:
            return self.lifecycle
        if self.state == _TERMINAL and isinstance(self.terminal_reason, str) \
                and self.terminal_reason:
            return self.terminal_reason
        return None

    def _frame_terminal_resumable(self) -> bool | None:
        if self._frame_lifecycle() == "interrupted" and \
                self.terminal_resumable is not None:
            return bool(self.terminal_resumable)
        return None

    def _frame_run_id(self) -> str:
        """frame `run_id` = "rs<run_start_seq>"（事件 seq 域 run 起点身份）。

        跨层单源：readmodel/事件层 `run_id` 是整数 run 计数（0/1/2...），
        `rm_session.run_start_seq` 才是与 `rs<seq>` 同源的事件 seq 边界；
        整数 run 计数不得射入本字段。
        """
        return f"rs{int(self.run_start_seq)}"

    def frame(self) -> dict:
        frame = {
            "session_id": self.session_id,
            "state": self.state,
            "version": int(self.version),
            "seq": int(self.seq),
            "fencing_token": int(self.fencing_token),
            "executor_shard_id": self.shard_id or None,
            "executor_pid": self.executor_pid,
            "active_message_id": self.active_message_id,
            "terminal_reason": self.terminal_reason,
            "last_status_reason": self.last_status_reason,
            "terminal_event_id": self.terminal_event_id,
            "terminal_error_code": self.terminal_error_code,
            "terminal_transaction_id": self.terminal_txn_id,
            "terminal_accepted_at": self.terminal_accepted_at,
            "updated_at_ms": int(self.updated_at_ms),
            "title": self.title or None,
            "parentID": self.parent_id or None,
            "metadata": dict(self.metadata) if self.metadata else None,
            # f45 P6（add-only）：绑定读面（agent/model/variant）。
            "agent": self.agent,
            "model": dict(self.model) if isinstance(self.model, dict) else self.model,
            "variant": self.variant,
            # R15 W1-E7（add-only）：run 起点 seq（runId = "rs<run_start_seq>"）。
            "run_start_seq": int(self.run_start_seq),
            "run_id": self._frame_run_id(),
            # G14（add-only）：可续中断读面（与 execution.frame 同源口径）。
            "lifecycle": self._frame_lifecycle(),
            # K1a：与 execution/durable 同形补 liveness/suspend_kind（未同步事实时 None）。
            "liveness": self.liveness,
            "suspend_kind": self.suspend_kind,
            "resumable": (bool(self._frame_terminal_resumable())
                          if self._frame_lifecycle() == "interrupted" else False),
            "terminal_resumable": self._frame_terminal_resumable(),
        }
        # K1a：canonical axes（可派生时；不伪造）。
        axes = _canonical_axes_for_frame(frame)
        if axes is not None:
            frame["axes"] = axes
        return frame

    def creation_frame(self) -> dict:
        return {
            "session_id": self.session_id,
            "created_at_ms": int(self.created_at_ms),
            "state": self.state,
            "version": int(self.version),
            "seq": int(self.seq),
            "fencing_token": int(self.fencing_token),
            "executor_shard_id": self.shard_id or None,
            "executor_pid": self.executor_pid,
            "title": self.title or None,
            "parentID": self.parent_id or None,
            "metadata": dict(self.metadata) if self.metadata else None,
            "agent": self.agent,
            "model": dict(self.model) if isinstance(self.model, dict) else self.model,
            "variant": self.variant,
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
            "executor_shard_id": self.shard_id or None,
            "terminal_reason": self.terminal_reason,
            "title": self.title or None,
            "parentID": self.parent_id or None,
            # W6-A 列表行（add-only）：有效工程仓根（metadata.workspace_root → repo_root →
            # 核默认根）；仅用于仓匹配/展示，不参与分页。
            "workspace_root": _effective_workspace_root(
                self.metadata, self.repo_root,
                self.workspace_root_default or _default_workspace_root(None)),
            "metadata": dict(self.metadata) if self.metadata else None,
            # Phase0 K3（add-only）：列表读面同步 last_status_reason（reconcile 对账面）。
            "last_status_reason": self.last_status_reason,
            # K1a：列表读面与 frame 同源四轴 + run_id（活体 /session/status 不依赖 readmodel）。
            "lifecycle": self._frame_lifecycle(),
            "liveness": self.liveness,
            "suspend_kind": self.suspend_kind,
            "terminal_resumable": self._frame_terminal_resumable(),
            "resumable": (bool(self._frame_terminal_resumable())
                          if self._frame_lifecycle() == "interrupted" else False),
            "run_start_seq": int(self.run_start_seq),
            "run_id": self._frame_run_id(),
        }
        axes = _canonical_axes_for_frame(row)
        if axes is not None:
            row["axes"] = axes
        return row


class RouterService:
    def __init__(self, *, pool: Any, port: Any, config: Any, controller: Any = None) -> None:
        self.pool = pool
        self.port = port
        self.config = config
        self.controller = controller
        self._meta: dict[str, SessionMeta] = {}
        self._lock = threading.RLock()
        self._adopt_lock = threading.Lock()  # 写路径 miss→adopt 单飞（防并发重复 adopt/重复 durable 写）
        self._started_mono = time.monotonic()
        self._counters = {"rejected_total": 0, "sse_dropped_total": 0, "interrupts_total": 0}
        # router → shard 的短请求复用连接（防高频轮询打满临时端口池）。
        self._http_pool = HttpKeepAlivePool(timeout=8.0)
        # G2=B：shard 租约计数聚合（只读、后台有界刷新；``/healthz`` 只读缓存）。
        # 参数：TTL 默认 2s；单 shard 超时 ≤500ms；并发与 shard 数有上限。
        self._lease_agg_ttl_s = max(
            0.05, _router_env_float("EUREKA_ROUTER_LEASE_HEALTH_TTL_MS", 2000.0) / 1000.0)
        self._lease_agg_timeout_s = min(
            0.5, max(0.01,
                     _router_env_float("EUREKA_ROUTER_LEASE_HEALTH_TIMEOUT_MS", 500.0) / 1000.0))
        self._lease_agg_concurrency = max(
            1, _router_env_int("EUREKA_ROUTER_LEASE_HEALTH_CONCURRENCY", 8))
        self._lease_agg_max_shards = max(
            1, _router_env_int("EUREKA_ROUTER_LEASE_HEALTH_MAX_SHARDS", 32))
        self._lease_agg_lock = threading.Lock()
        self._lease_agg_thread: threading.Thread | None = None
        self._lease_agg_stop = threading.Event()
        self._lease_agg_snapshot: dict | None = None
        self._lease_agg_last_ok_mono: float | None = None
        self._lease_agg_last_ok_ms: int | None = None
        # P11（add-only）：shard 内自建会话（task child）发现——节流参数与时钟。
        # 0.5s 下限：SSE 空闲轮询 50ms/次时最多 2 次 shard GET/s；child 可见延迟 ≤0.5s。
        try:
            self._discovery_interval_s = max(
                0.0, float(os.environ.get("EUREKA_ROUTER_DISCOVERY_INTERVAL_S", "0.5")))
        except (TypeError, ValueError):
            self._discovery_interval_s = 0.5
        self._last_discovery_mono = 0.0
        self._discovery_errors = 0
        # TX-4A：durable V2 终止受理控制面存储（惰性打开；失败 → terminate 显式 UNAVAILABLE）。
        self._terminal_txn: TerminalTxnControlStore | None = None
        self._terminal_txn_path = _default_terminal_txn_db()
        # 冷面旁路服务（session.server 启动后注入；purge 时连带冷面 physical purge）。
        self._cold_plane = None
        # TX4-EXEC：accepted txn 的实际执行器（惰性；daemon 单 worker）。
        self._txn_executor: TerminalTxnExecutor | None = None
        # HARD-3：首次使用前恢复上一进程/崩溃残留（单次；失败则下次重试）。
        self._terminal_recovery_done = False
        # TX-4 接线：scope 解析用会话树（tree_id 固定；tree_version 单调，仅拓扑指纹变化递增）。
        self._tree_version = 0
        self._tree_fingerprint: tuple = ()
        # A1（F702 G01）：控制面活动唤醒——prompt/interrupt/... 直接叫醒 SSE 空闲等待。
        self._activity_cond = threading.Condition()
        self._activity_epoch = 0
        self._activity_mono = 0.0
        self._activity_listener = None
        # A5 / G04（F702）：全局订阅去扇出。跨聚合读此前**逐连接**各自对全部会话
        # `port.fetch_events`（上游拉取速率 ∝ SSE 连接数 S，扇出 O(S)）。改为
        # 「单一定时刷新（单飞 + TTL）汇总到有界共享缓冲 + 下游按会话独立游标分流」：
        # 上游拉取速率 ∝ 会话数 M/TTL，**不随 S 增长**（O(1)）。单会话路径
        # `fetch_events(session_id=...)` 完全不变。
        # 回退/反事实：`EUREKA_ROUTER_GLOBAL_COALESCE=0` 恢复旧逐连接拉取（逐字节）。
        self._global_coalesce = _router_env_bool("EUREKA_ROUTER_GLOBAL_COALESCE", True)
        self._global_ttl_s = max(0.0, _router_env_float(
            "EUREKA_ROUTER_GLOBAL_COALESCE_TTL_MS", 50.0) / 1000.0)
        self._global_max_per_session = max(64, _router_env_int(
            "EUREKA_ROUTER_GLOBAL_BUFFER_MAX", 2048))
        self._global_active_interval_s = max(0.01, _router_env_float(
            "EUREKA_ROUTER_GLOBAL_REFRESH_MS", 50.0) / 1000.0)
        self._global_idle_interval_s = max(self._global_active_interval_s, _router_env_float(
            "EUREKA_ROUTER_GLOBAL_IDLE_MS", 500.0) / 1000.0)
        self._global_active_window_s = max(0.0, _router_env_float(
            "EUREKA_ROUTER_GLOBAL_ACTIVE_WINDOW_MS", 3000.0) / 1000.0)
        self._global_idle_exit_s = max(self._global_idle_interval_s, _router_env_float(
            "EUREKA_ROUTER_GLOBAL_IDLE_EXIT_MS", 5000.0) / 1000.0)
        self._global_refresh_lock = threading.Lock()
        self._global_state_lock = threading.Lock()
        self._global_cursor: dict[str, int] = {}
        self._global_floor: dict[str, int] = {}
        self._global_buffer: dict[str, list] = {}
        self._global_last_refresh = 0.0
        self._global_upstream_fetches = 0
        self._global_refresh_rounds = 0
        self._global_last_activity = 0.0
        self._global_poll_interval = self._global_idle_interval_s
        self._global_poll_lock = threading.Lock()
        self._global_poll_thread: threading.Thread | None = None
        self._global_poll_stop = threading.Event()
        self._global_wake = threading.Event()
        # C2 / G14（F702）：readmodel 读面接入（派生 / 只读 / **非权威**）。
        # 只接管「取历史」读路径（`_replay_messages`）；`state()` 仍以核/shard 为权威
        # （INV-B-1：核真相权威，读模型只投影）。缺省启用，`EUREKA_ROUTER_READMODEL=0`
        # 关闭；db 路径不可解析 / 初始化失败 → 静默降级为旧原始重放（不改 A1/A5 语义）。
        self._readmodel_enabled = _router_env_bool("EUREKA_ROUTER_READMODEL", True)
        self._readmodel_min_interval_s = max(0.0, _router_env_float(
            "EUREKA_ROUTER_READMODEL_CATCHUP_MS", 50.0) / 1000.0)
        self._readmodel_lock = threading.RLock()
        self._readmodel_query_lock = threading.RLock()
        self._readmodel = None  # tuple[ReadModelProjector, ReadModelQuery] | None
        self._readmodel_failed = False
        self._readmodel_last_catchup = 0.0
        self._readmodel_catchup_rounds = 0
        self._readmodel_applied_total = 0
        self._readmodel_skipped_total = 0
        self._readmodel_last_ms = 0.0
        self._readmodel_last_error: str | None = None
        self._readmodel_catchup_failed = False
        self._readmodel_last_catchup_error: str | None = None
        # D3（L-FixP）：账本前进信号门（MAX(rowid)）——账本无新增则跳过全量 catch_up。
        # 独立只读连接（**不**与 status_snapshot 的 `_status_sig_conn` 共用），仅在
        # `_readmodel_lock` 内使用；db 路径变化（轮转/切库）强制失效。
        self._rm_last_sig: int | None = None
        self._rm_last_sig_db: str | None = None
        self._rm_sig_conn = None
        self._rm_sig_db: str | None = None
        # K1（1101 会话假死）：`/session/status` 快照 —— 单飞 + 账本前进信号门控，
        # 避免每页重复 `catch_up()`（后者对**全部历史事件**全扫，O(event)）。只读。
        self._status_snapshot_lock = threading.Lock()
        self._status_caught_once = False
        self._status_last_sig: int | None = None
        self._status_last_catchup_mono = 0.0
        self._status_sig_conn = None
        self._status_sig_db: str | None = None
        # 2026-12-15 W1/W7：读面观测与 durable meta 缓存失效（rm seq 前进 / TTL）。
        self._read_meta_aux: dict[str, dict] = {}
        self._read_meta_ttl_s = max(
            0.0, _router_env_float("EUREKA_DURABLE_META_TTL_MS", 2000.0) / 1000.0)
        # G2/G3：合成 meta 缓存 single-flight + 有界容量（LRU 淘汰 durable 合成项）。
        self._read_meta_cache_max = max(1, _router_env_int(
            "EUREKA_DURABLE_META_CACHE_MAX", 64))
        self._read_meta_inflight: dict[str, threading.Event] = {}
        # Leaf K：存在性探针 single-flight（并发未知/durable-only 读不重复拉账本）。
        self._session_exists_inflight: dict[str, dict] = {}
        # G11：recover 后置 adopt 阶段 per-router 串行（避免竞态重复 adopt）。
        self._recover_adopt_lock = threading.Lock()
        self._metrics_lock = threading.Lock()
        self._metrics: dict[str, int] = {
            "read_rows_touched_total": 0,
            "read_over_budget_total": 0,
            "recover_total": 0,
            "recover_failed_total": 0,
            "stale_busy_healed_total": 0,
            "stale_busy_heal_rounds_total": 0,
        }
        # W2：陈旧 busy 自愈周期节拍（启动一次 + 有界周期；env 可关）。
        self._stale_heal_lock = threading.Lock()
        self._stale_heal_thread: threading.Thread | None = None
        self._stale_heal_stop = threading.Event()
        self._stale_heal_interval_s = max(
            1.0, _router_env_float("EUREKA_STALE_BUSY_HEAL_INTERVAL_S", 10.0))
        self._stale_heal_disabled = not _router_env_bool("EUREKA_STALE_BUSY_HEAL", True)
        # W6：全局订阅活跃会话集合（仅活跃订阅者刷新，避免每拍全表 S 扫描）。
        self._global_subscribed: dict[str, float] = {}
        self._global_subscribed_lock = threading.Lock()
        self._global_fetch_limit = max(1, min(
            int(self._global_max_per_session),
            _router_env_int("EUREKA_ROUTER_GLOBAL_FETCH_LIMIT", 200)))
        # G18：把 router meta 引用探针登记到 pool（缩容保护引用目标；无能力池静默跳过）。
        _probe_setter = getattr(pool, "set_shard_reference_probe", None)
        if callable(_probe_setter):
            try:
                _probe_setter(self._shard_referenced_by_router)
            except Exception:  # noqa: BLE001
                pass

    def _shard_referenced_by_router(self, shard_id: str) -> int:
        """G18：统计仍引用该分片的活跃 router meta 数（durable 合成/已终态不计）。"""
        count = 0
        with self._lock:
            for meta in self._meta.values():
                if meta.shard_id == shard_id and \
                        meta.recovered_from != "durable" and \
                        meta.state != _TERMINAL:
                    count += 1
        return count

    # ------------------------------------------------------------- activity wake
    def set_activity_listener(self, callback) -> None:
        self._activity_listener = callback

    def notify_event_activity(self) -> None:
        with self._activity_cond:
            self._activity_epoch += 1
            self._activity_mono = time.monotonic()
            self._activity_cond.notify_all()
            listener = self._activity_listener
        if listener is not None:
            try:
                listener()
            except Exception:  # noqa: BLE001 - 唤醒只做增强，不反噬请求路径
                pass

    def wait_for_event_activity(self, timeout: float) -> bool:
        timeout = max(0.0, float(timeout))
        with self._activity_cond:
            epoch = self._activity_epoch
            return bool(self._activity_cond.wait_for(
                lambda: self._activity_epoch != epoch, timeout=timeout))

    def event_activity_recent(self, window_s: float) -> bool:
        with self._activity_cond:
            last = self._activity_mono
        return last > 0.0 and (time.monotonic() - last) <= max(0.0, float(window_s))

    # ---------------------------------------------------------------- helpers
    def _metric_inc(self, name: str, delta: int = 1) -> None:
        lock = getattr(self, "_metrics_lock", None)
        if lock is None:
            return
        with lock:
            metrics = getattr(self, "_metrics", None)
            if isinstance(metrics, dict):
                metrics[name] = int(metrics.get(name, 0)) + int(delta)

    def _prune_read_meta_cache_locked(self) -> None:
        """G3：`_read_meta_aux` / durable 合成 `_meta` 有界（保留最近 max 项）。"""
        max_n = max(1, int(getattr(self, "_read_meta_cache_max", 64) or 64))
        while len(self._read_meta_aux) > max_n:
            victim = None
            oldest = None
            for sid, aux in self._read_meta_aux.items():
                meta = self._meta.get(sid)
                if meta is not None and meta.recovered_from == "durable":
                    ts = float(aux.get("fetched_mono", 0.0)) \
                        if isinstance(aux, dict) else 0.0
                    if victim is None or ts < oldest:
                        victim = sid
                        oldest = ts
            if victim is not None:
                self._meta.pop(victim, None)
                self._read_meta_aux.pop(victim, None)
                continue
            # 清理没有对应 meta 的孤儿 aux
            orphans = [sid for sid in self._read_meta_aux if sid not in self._meta]
            if not orphans:
                break
            self._read_meta_aux.pop(orphans[0], None)

    def _note_read_rows(self, rows: int) -> None:
        self._metric_inc("read_rows_touched_total", max(0, int(rows)))

    def _pool_health(self, shard_id: str) -> str:
        """读 pool 健康三态（纯读取内存；无该能力时按 dead_shards 兼容旧测试池）。"""
        pool = getattr(self, "pool", None)
        if pool is None:
            return "healthy"
        fn = getattr(pool, "health_state", None)
        if callable(fn):
            try:
                return str(fn(shard_id))
            except Exception:  # noqa: BLE001
                pass
        try:
            if shard_id in set(pool.dead_shards()):
                return "dead"
        except Exception:  # noqa: BLE001
            pass
        try:
            alive = getattr(pool, "alive_shards", None)
            if callable(alive):
                ids = set(alive())
                if ids and shard_id not in ids:
                    return "dead"
        except Exception:  # noqa: BLE001
            pass
        return "healthy"

    def _pool_mark_dead_confirmed(self, shard_id: str) -> None:
        """仅在确认 dead 时 mark_dead（已在 dead 态则不重复计入 mark_dead_total）。"""
        pool = getattr(self, "pool", None)
        if pool is None:
            return
        try:
            if self._pool_health(shard_id) == "dead":
                fn = getattr(pool, "health_state", None)
                if callable(fn):
                    return
            pool.mark_dead(shard_id)
        except Exception:  # noqa: BLE001
            pass

    def _pool_mark_adopted(self, shard_id: str) -> None:
        pool = getattr(self, "pool", None)
        fn = getattr(pool, "mark_adopted", None) if pool is not None else None
        if callable(fn):
            try:
                fn(shard_id)
            except Exception:  # noqa: BLE001
                pass

    def exists(self, session_id: str) -> bool:
        with self._lock:
            ok = session_id in self._meta
        if ok:
            return True
        # P11：shard 内自建 child 不在 _meta，先发现再判存在（不伪造存在性）。
        self.discover_shard_sessions()
        with self._lock:
            return session_id in self._meta

    def note_rejection(self) -> None:
        self._counters["rejected_total"] += 1

    def note_sse_drop(self) -> None:
        self._counters["sse_dropped_total"] += 1

    @property
    def ready(self) -> bool:
        return bool(self.pool.alive_shards())

    def _meta_of(self, session_id: str) -> SessionMeta:
        with self._lock:
            meta = self._meta.get(session_id)
        if meta is not None and meta.recovered_from == "durable":
            # durable 合成 meta 只读态：先发现看是否已 live；仍只读 → 视为不在运行时。
            self.discover_shard_sessions()
            with self._lock:
                meta = self._meta.get(session_id)
            if meta is not None and meta.recovered_from == "durable":
                raise ExecutionError("EUREKA_SESSION_NOT_FOUND",
                                     "session 不在运行时（durable 只读态）", session_id)
        if meta is None:
            # P11：shard 内自建 child（task 工具）只在该 shard 的内存表里，
            # router 侧按需发现后再投影——存在性仍由 shard 事实决定（不臆造条目）。
            self.discover_shard_sessions()
            with self._lock:
                meta = self._meta.get(session_id)
        if meta is None:
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
        return meta

    def _meta_of_or_adopt(self, session_id: str) -> SessionMeta:
        """写路径取 meta：内存命中直接返回；miss 时按账本复活（核重启后续用旧会话）。

        语义：
        - **命中路径逐字等同** ``_meta_of``（已复活 / 从未丢失的会话不进 :attr:`_adopt_lock`、不 adopt）；
        - **miss 分支**复用读路径的 :meth:`adopt_session`：账本无 ``session.created`` →
          ``EUREKA_SESSION_NOT_FOUND``（404，拒绝凭空创建）；有 → 重建 meta +
          ``POST /session/adopt``；transient 失败（如 ``EUREKA_SHARD_DOWN``）**如实上浮**，不吞成 200/404。
        - **单飞**：``_adopt_lock`` 串行化 miss→adopt；持锁后**二次检查**，等待期间若已被其它请求
          复活则直接返回，避免重复 adopt / 重复 durable 写。
        """
        try:
            return self._meta_of(session_id)
        except ExecutionError as exc:
            if getattr(exc, "code", None) != "EUREKA_SESSION_NOT_FOUND":
                raise
        with self._adopt_lock:
            # 二次检查：等待期间可能已被其它请求复活（避免重复 adopt / 重复 durable 写）
            try:
                return self._meta_of(session_id)
            except ExecutionError as exc:
                if getattr(exc, "code", None) != "EUREKA_SESSION_NOT_FOUND":
                    raise
            # 复用既有读路径复活：账本无 session.created → 404 拒绝凭空创建；
            # 有 → 重建 meta + POST /session/adopt；transient 失败如实上浮。
            self.adopt_session({"session_id": session_id})
            return self._meta_of(session_id)

    def discover_shard_sessions(self, *, force: bool = False, strict: bool = False) -> int:
        """把 shard 进程内自建的会话（task child）纳入 router 元表（P11，add-only）。

        机制：只读拉各存活 shard 的 ``GET /session``（有界 200 行），对 router 未知的
        session_id 建 meta 并 ``pool.bind_session``；shard 归属取自**报告该会话的 shard**
        （不用 ``place()`` 重算——放置受容量影响，重算可能与实际不符）。

        纪律：默认（读路径增强）发现失败不反噬调用方（降级为"未发现"），计数留存；
        节流 ``EUREKA_ROUTER_DISCOVERY_INTERVAL_S``（默认 0.5s）避免 SSE 空闲轮询打满。

        **scope 解析专用 strict/force**（TX-4 S1）：`force=True` 绕过节流；`strict=True`
        把「分片不可达 / 发现请求失败 / 载荷非法」升级为 `TX_UNAVAILABLE`——
        不得用**不完整树**继续解析 subtree/set（防静默窄化）。`pool is None`（只读测试装置）
        视为无可发现对象，返回 0。
        **F2 分页**：按 `next_cursor` 有界翻页（≤`_DISCOVERY_MAX_PAGES` 页）；strict 下超界仍非空
        → `TX_UNAVAILABLE`（不静默截断）。
        """
        now = time.monotonic()
        with self._lock:
            if not force and not strict and now - self._last_discovery_mono < self._discovery_interval_s:
                return 0
            self._last_discovery_mono = now
        if self.pool is None:
            return 0
        try:
            shard_ids = list(self.pool.alive_shards())
        except Exception as exc:  # noqa: BLE001 - 读路径默认不反噬；strict 必须显式失败
            self._discovery_errors += 1
            if strict:
                raise TxnError(
                    "TX_UNAVAILABLE",
                    f"session discovery 不可用: {type(exc).__name__}: {exc}",
                ) from exc
            return 0
        discovered = 0
        # 非 strict 保持轻路径（单页）；strict 才按 cursor 有界翻页。
        max_pages = _DISCOVERY_MAX_PAGES if strict else 1
        for shard_id in shard_ids:
            cursor: str | None = None
            pages = 0
            while True:
                pages += 1
                path = f"/session?limit={_DISCOVERY_PAGE_LIMIT}"
                if cursor:
                    path += f"&cursor={quote(str(cursor), safe='')}"
                try:
                    status, payload = self._http(shard_id, "GET", path, timeout=3.0)
                except Exception as exc:  # noqa: BLE001 - 单分片不可读；strict 必须显式失败
                    self._discovery_errors += 1
                    if strict:
                        raise TxnError(
                            "TX_UNAVAILABLE",
                            f"分片 {shard_id} 会话发现失败: {type(exc).__name__}: {exc}",
                        ) from exc
                    break
                if status >= 400 or not isinstance(payload, dict):
                    self._discovery_errors += 1
                    if strict:
                        raise TxnError(
                            "TX_UNAVAILABLE",
                            f"分片 {shard_id} 会话发现返回 status={status}（不得用不完整树解析）",
                        )
                    break
                rows = payload.get("sessions")
                if not isinstance(rows, list):
                    self._discovery_errors += 1
                    if strict:
                        raise TxnError(
                            "TX_UNAVAILABLE",
                            f"分片 {shard_id} 会话发现载荷非法（sessions 非数组）",
                        )
                    break
                for row in rows:
                    if not isinstance(row, dict):
                        continue
                    session_id = row.get("session_id")
                    if not isinstance(session_id, str) or not session_id:
                        continue
                    with self._lock:
                        existing = self._meta.get(session_id)
                        if existing is not None and existing.recovered_from != "durable":
                            continue
                        # 保留 shard 行携带的 model/variant（此前写死 model={} 使 fork/
                        # child 被 discovery 纳入时读面丢模型）——dict 才取，非法回退 {}。
                        raw_model = row.get("model")
                        if isinstance(raw_model, dict):
                            model = {
                                "provider": str(raw_model.get("provider") or ""),
                                "model_id": str(raw_model.get("model_id") or ""),
                            }
                        else:
                            model = {}
                        raw_variant = row.get("variant")
                        variant = raw_variant if isinstance(raw_variant, str) and raw_variant else None
                        meta = SessionMeta(
                            session_id=session_id,
                            agent=str(row.get("agent") or ""),
                            model=model,
                            created_at_ms=int(row.get("created_at_ms") or 0),
                            shard_id=shard_id,
                            state=str(row.get("state") or _IDLE),
                            version=int(row.get("version") or 0),
                            seq=int(row.get("seq") or -1),
                            terminal_reason=row.get("terminal_reason"),
                            last_status_reason=row.get("last_status_reason"),
                            updated_at_ms=int(row.get("updated_at_ms") or 0),
                            title=str(row.get("title") or ""),
                            parent_id=str(row.get("parentID") or ""),
                            metadata=dict(row.get("metadata")) if isinstance(row.get("metadata"), dict) else {},
                            repo_root=(row.get("workspace_root")
                                       if isinstance(row.get("workspace_root"), str) else ""),
                            workspace_root_default=_default_workspace_root(
                                getattr(self, "config", None)),
                            variant=variant,
                            run_start_seq=int(row.get("run_start_seq") or 0),
                        )
                        self._meta[session_id] = meta
                        try:
                            self._read_meta_aux.pop(session_id, None)
                        except Exception:  # noqa: BLE001 - 旧 __new__ 测试对象无该字段
                            pass
                        discovered += 1
                    if self.pool is not None:
                        try:
                            self.pool.bind_session(session_id, shard_id, meta.state)
                        except Exception:  # noqa: BLE001 - 槽位账本尽力同步
                            pass
                next_cursor = payload.get("next_cursor")
                if not next_cursor:
                    break
                if pages >= max_pages:
                    if strict:
                        self._discovery_errors += 1
                        raise TxnError(
                            "TX_UNAVAILABLE",
                            f"分片 {shard_id} 会话发现超过 {_DISCOVERY_MAX_PAGES} 页仍有 "
                            "next_cursor（不得用不完整树解析）",
                        )
                    break
                cursor = str(next_cursor)
        return discovered

    def reconcile_startup_orphans(self, *, timeout_s: float = 5.0) -> dict:
        """模块17 R-1：启动孤儿对账**扇出**（主进程 → 各存活 shard）。

        对每个存活 shard ``POST /session/reconcile-orphans``（shard 侧 ``ExecutionService``
        执行幂等对账：``running-without-terminal → session.terminal(interrupted/可续)``）。

        纪律（§五 observer / §四 慢≠死）：
        - **每 shard 有界超时**（默认 5s）；单 shard 失败**隔离**（记 error，不抛）；
        - **绝不 ``mark_dead``**：直接走 ``_http_pool``，传输失败不判死（不重蹈「观测=故障通道」）；
        - **幂等**：重复调用/并发调用安全（shard 侧 run 级「终态恰一次」）。
        """
        summaries: dict[str, dict] = {}
        try:
            shard_ids = list(self.pool.alive_shards())
        except Exception:  # noqa: BLE001 - 池不可读 → 空扇出（不阻断启动）
            shard_ids = []
        for shard_id in shard_ids:
            try:
                port = int(self.pool.shard_port(shard_id))
            except Exception:  # noqa: BLE001
                summaries[shard_id] = {"ok": False, "error": "no_port"}
                continue
            if port <= 0:
                summaries[shard_id] = {"ok": False, "error": "no_port"}
                continue
            try:
                status, raw = self._http_pool.request(
                    "127.0.0.1", port, "POST", "/session/reconcile-orphans",
                    body=b"{}", timeout=timeout_s)
                try:
                    payload = json.loads((raw or b"").decode("utf-8") or "{}")
                except Exception:  # noqa: BLE001
                    payload = {}
                summaries[shard_id] = {
                    "ok": 200 <= int(status) < 300,
                    "status": int(status),
                    "summary": payload.get("summary") if isinstance(payload, dict) else None,
                }
            except Exception as exc:  # noqa: BLE001 - 单 shard 失败隔离，绝不 mark_dead / 抛
                summaries[shard_id] = {
                    "ok": False, "error": f"{type(exc).__name__}: {exc}"}
        # W2：启动跑一次陈旧 busy 自愈（只收口不续跑）+ 起周期节拍（仅在完整初始化对象上）。
        if hasattr(self, "_stale_heal_stop"):
            try:
                self.heal_stale_busy_sessions()
            except Exception:  # noqa: BLE001 - 自愈不得阻断启动对账
                pass
            try:
                self.ensure_stale_busy_healer()
            except Exception:  # noqa: BLE001
                pass
        return {"shards": summaries, "shard_count": len(shard_ids)}

    # ------------------------------------------------ W2 stale busy self-heal
    def _heal_one_stale_busy(self, session_id: str, now_ms: int) -> dict:
        """陈旧 busy 收口：写 interrupted(resumable=True) 但**不入 resume 队列/不续跑**。"""
        try:
            lease = self.port.get_lease(session_id)
        except Exception as exc:  # noqa: BLE001
            return {"session_id": session_id, "healed": False,
                    "error": f"get_lease:{type(exc).__name__}:{exc}"}
        if lease is not None and getattr(lease, "state", None) in ("active", "draining") \
                and int(getattr(lease, "expires_at_ms", 0) or 0) > now_ms:
            return {"session_id": session_id, "healed": False, "skipped": "live_lease"}
        try:
            head = _port_latest_event(self.port, session_id)
            self._note_read_rows(1 if head else 0)
        except Exception as exc:  # noqa: BLE001
            return {"session_id": session_id, "healed": False,
                    "error": f"latest_event:{type(exc).__name__}:{exc}"}
        if not isinstance(head, dict):
            return {"session_id": session_id, "healed": False, "skipped": "no_events"}
        if head.get("type") == _TERMINAL_EVENT:
            return {"session_id": session_id, "healed": False, "skipped": "already_terminal"}
        # G17：写终态前校验存在 run 事实（仅 created/binding 不得写 interrupted）。
        run_opener_seq = 0
        try:
            rows = _port_latest_events_by_type(
                self.port, session_id, ("message.user", "session.status"))
            has_user = any(r.get("type") == "message.user" for r in rows)
            busy_status = any(
                r.get("type") == "session.status"
                and isinstance(r.get("data"), dict)
                and r.get("data", {}).get("status") == "busy"
                for r in rows)
            head_type = head.get("type")
            if head_type in _NO_RUN_EVENT_TYPES and not has_user and not busy_status:
                return {"session_id": session_id, "healed": False, "skipped": "no_run"}
        except Exception as exc:  # noqa: BLE001 - 分类失败 fail-closed（不写不可逆终态）
            return {"session_id": session_id, "healed": False,
                    "error": f"latest_by_type:{type(exc).__name__}:{exc}"}
        # run_opener_seq 应取最新 message.user（不是 session.status seq）
        try:
            user_rows = [r for r in rows if r.get("type") == "message.user"]
            if user_rows:
                run_opener_seq = int(user_rows[-1].get("seq") or 0)
        except Exception:  # noqa: BLE001
            run_opener_seq = 0
        shard_hint = getattr(lease, "shard_id", None) if lease is not None else None
        if not isinstance(shard_hint, str) or not shard_hint:
            try:
                fn = getattr(self.pool, "shard_of", None) if self.pool is not None else None
                placed = fn(session_id) if callable(fn) else None
            except Exception:  # noqa: BLE001
                placed = None
            shard_hint = placed if isinstance(placed, str) and placed else "router"
        takeover = None
        try:
            takeover = self.port.acquire(
                session_id=session_id, executor_id="router-stale-busy-heal",
                shard_id=shard_hint, ttl_ms=15000)
        except Exception as exc:  # noqa: BLE001
            code = getattr(exc, "code", None)
            if code in ("EUREKA_LEASE_HELD", "EUREKA_FENCING_STALE"):
                return {"session_id": session_id, "healed": False, "skipped": "lease_held"}
            return {"session_id": session_id, "healed": False,
                    "error": f"acquire:{type(exc).__name__}:{exc}"}
        healed = False
        try:
            result = self.port.request_terminal(
                session_id=session_id, fencing_token=int(takeover.fencing_token),
                reason="interrupted", resumable=True, run_opener_seq=run_opener_seq)
            healed = True
            with self._lock:
                meta = self._meta.get(session_id)
                if meta is not None:
                    meta.state = _TERMINAL
                    meta.terminal_reason = "interrupted"
                    meta.terminal_event_id = result.event_id
                    meta.terminal_error_code = None
                    meta.seq = int(result.seq)
                    meta.updated_at_ms = int(result.appended_at_ms)
                    meta.active_message_id = None
            if self.pool is not None:
                try:
                    self.pool.mark_state(session_id, _TERMINAL)
                except Exception:  # noqa: BLE001
                    pass
        except Exception as exc:  # noqa: BLE001
            code = getattr(exc, "code", None)
            if code == "EUREKA_SESSION_TERMINAL":
                return {"session_id": session_id, "healed": False, "skipped": "already_terminal"}
            return {"session_id": session_id, "healed": False,
                    "error": f"terminal:{type(exc).__name__}:{exc}"}
        finally:
            _release_port_lease(
                self.port, session_id=session_id,
                executor_id=takeover.executor_id, shard_id=takeover.shard_id,
                fencing_token=takeover.fencing_token)
        if healed:
            # 只收口（事实=重启打断/残留 busy），**不入 resume 队列**（分叉2=A）。
            self._metric_inc("stale_busy_healed_total")
            return {"session_id": session_id, "healed": True,
                    "reason": "interrupted", "resumable": True}
        return {"session_id": session_id, "healed": False, "skipped": "not_healed"}

    def heal_stale_busy_sessions(self, *, max_sessions: int | None = None,
                                 now_ms: int | None = None) -> dict:
        """W2：陈旧 busy 自愈（rm busy 行且无 lease/无驻留 → 收口 interrupted 不续跑）。

        启动跑一次 + 周期节拍（有界 batch）；幂等（run 级恰一次，二次命中 already_terminal）；
        扫描不完整（有分片不可达）时不得把缺失分片上的 busy 误判为陈旧 → 本轮跳过。
        """
        if getattr(self, "_stale_heal_disabled", False):
            return {"disabled": True, "scanned": 0, "healed": 0, "skipped": 0, "errors": 0}
        limit = max(1, int(max_sessions if max_sessions is not None else _router_env_int(
            "EUREKA_STALE_BUSY_HEAL_BATCH", 50)))
        summary: dict = {"scanned": 0, "healed": 0, "skipped": 0, "errors": 0,
                         "candidates": 0, "details": []}
        self._metric_inc("stale_busy_heal_rounds_total")
        try:
            rows = self.status_snapshot()
        except Exception as exc:  # noqa: BLE001
            summary["error"] = f"status_snapshot:{type(exc).__name__}:{exc}"
            return summary
        busy_candidates = [str(row.get("session_id")) for row in rows
                           if isinstance(row, dict) and row.get("state") == _BUSY
                           and isinstance(row.get("session_id"), str)
                           and row.get("session_id")]
        summary["candidates"] = len(busy_candidates)
        if not busy_candidates:
            return summary
        try:
            live_busy, complete = self.active_session_ids(deadline_s=3.0)
        except Exception as exc:  # noqa: BLE001
            summary["reason"] = f"active_scan_error:{type(exc).__name__}"
            return summary
        if not complete:
            summary["reason"] = "active_scan_incomplete"
            summary["skipped"] = len(busy_candidates)
            return summary
        if now_ms is None:
            try:
                now_ms = int(self.port.now_ms())
            except Exception:  # noqa: BLE001
                now_ms = int(time.time() * 1000)
        now_ms = int(now_ms)
        for sid in busy_candidates:
            if summary["scanned"] >= limit:
                break
            summary["scanned"] += 1
            if sid in live_busy:
                summary["skipped"] += 1
                continue
            with self._lock:
                meta = self._meta.get(sid)
            if meta is not None and meta.state == _BUSY and meta.recovered_from != "durable":
                # 内存权威 busy（且非 durable 只读合成）→ 仍在飞，不判陈旧。
                summary["skipped"] += 1
                continue
            detail = self._heal_one_stale_busy(sid, now_ms)
            summary["details"].append(detail)
            if detail.get("healed"):
                summary["healed"] += 1
            elif detail.get("error"):
                summary["errors"] += 1
            else:
                summary["skipped"] += 1
        return summary

    def ensure_stale_busy_healer(self) -> None:
        if getattr(self, "_stale_heal_disabled", False):
            return
        stop = getattr(self, "_stale_heal_stop", None)
        lock = getattr(self, "_stale_heal_lock", None)
        if stop is None or lock is None:
            return
        with lock:
            thread = getattr(self, "_stale_heal_thread", None)
            if thread is not None and thread.is_alive():
                return
            stop.clear()
            thread = threading.Thread(target=self._stale_busy_heal_loop,
                                      name="router-stale-busy-heal", daemon=True)
            self._stale_heal_thread = thread
        thread.start()

    def _stale_busy_heal_loop(self) -> None:
        interval = float(getattr(self, "_stale_heal_interval_s", 10.0))
        stop = self._stale_heal_stop
        try:
            while not stop.wait(max(1.0, interval)):
                try:
                    self.heal_stale_busy_sessions()
                except Exception:  # noqa: BLE001 - 周期自愈失败下一拍重试
                    pass
        finally:
            with self._stale_heal_lock:
                if getattr(self, "_stale_heal_thread", None) is threading.current_thread():
                    self._stale_heal_thread = None

    def _http(self, shard_id: str, method: str, path: str, body: Any = None,
              timeout: float = 8.0) -> tuple[int, dict]:
        port = int(self.pool.shard_port(shard_id))
        if port <= 0:
            health = _probe_pool_health(self.pool, shard_id, timeout_s=2.0)
            if health == "dead":
                self._pool_mark_dead_confirmed(shard_id)
                raise ExecutionError("EUREKA_SHARD_DOWN", f"分片 {shard_id} 无端口/不可达",
                                     details={"shard_id": shard_id, "reason": "no_port"})
            raise ExecutionError("EUREKA_NOT_READY",
                                 f"分片 {shard_id} 健康待确认（suspect，不判死/不写终态）",
                                 details={"shard_id": shard_id, "reason": "shard_suspect"})
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        try:
            status, raw = self._http_pool.request(
                "127.0.0.1", port, method, path, body=data, timeout=timeout)
            try:
                payload = json.loads(raw.decode("utf-8") or "{}")
            except Exception:  # noqa: BLE001
                payload = {}
            return int(status), payload if isinstance(payload, dict) else {}
        except Exception as exc:  # noqa: BLE001 - 连接层失败：三态探活去抖判死
            # 单次传输失败/超时不得判死：只有进程确死 或 连续 N>=3 次探活失败跨 >=6s
            # （pool.probe_shard 去抖）才 dead；suspect 只回可重试错误、不写终态/不 mark_dead。
            health = _probe_pool_health(self.pool, shard_id, timeout_s=2.0)
            if health == "dead":
                self._pool_mark_dead_confirmed(shard_id)
                raise ExecutionError("EUREKA_SHARD_DOWN",
                                     f"分片 {shard_id} 不可达（确认死亡）",
                                     details={"shard_id": shard_id, "reason": str(exc),
                                              "health": health}) from exc
            if health == "suspect":
                raise ExecutionError("EUREKA_NOT_READY",
                                     _SUSPECT_SHARD_MESSAGE,
                                     details={"shard_id": shard_id, "reason": "shard_suspect",
                                              "error": str(exc)}) from exc
            raise ExecutionError("EUREKA_SHARD_DOWN",
                                 f"分片 {shard_id} 请求瞬态失败（健康复核通过）",
                                 details={"shard_id": shard_id, "reason": str(exc),
                                          "health": health}) from exc

    def _fail(self, status: int, payload: dict, session_id: str | None = None) -> None:
        code = payload.get("code")
        if isinstance(code, str) and code in _CLOSED_CODES:
            raise ExecutionError(code, str(payload.get("message") or code), session_id,
                                 payload.get("details"), status=status)
        raise ExecutionError("EUREKA_BAD_REQUEST", f"分片返回 {status}: {payload}", session_id)

    def _sync(self, meta: SessionMeta, frame: dict) -> None:
        if not isinstance(frame, dict):
            return
        if frame.get("state") in (_IDLE, _BUSY, _TERMINAL):
            meta.state = frame["state"]
        for key, attr in (("version", "version"), ("seq", "seq"), ("fencing_token", "fencing_token")):
            if isinstance(frame.get(key), int):
                setattr(meta, attr, int(frame[key]))
        # G14 / K1a：同步四轴（shard execution.frame 携带）。
        lifecycle = frame.get("lifecycle")
        if isinstance(lifecycle, str) and lifecycle:
            meta.lifecycle = lifecycle
        if "liveness" in frame:
            lv = frame.get("liveness")
            meta.liveness = lv if lv in ("active", "suspended", "stalled") else None
        if "suspend_kind" in frame:
            sk = frame.get("suspend_kind")
            meta.suspend_kind = sk if sk in ("task", "question", "io", "phase") else None
        if "terminal_resumable" in frame:
            raw = frame.get("terminal_resumable")
            if isinstance(raw, bool):
                meta.terminal_resumable = raw
            elif isinstance(raw, int) and raw in (0, 1):
                meta.terminal_resumable = bool(raw)
            elif raw is None:
                meta.terminal_resumable = None
        elif frame.get("resumable") is True and (
                meta.terminal_reason == "interrupted"
                or frame.get("terminal_reason") == "interrupted"
                or lifecycle == "interrupted"):
            # 旧 shard 帧无 terminal_resumable 键：resumable=True 可确证；False 不可区分
            # legacy 未回填 vs 显式 stop → 保持 None（不臆测 false）。
            meta.terminal_resumable = True
        for key in ("active_message_id", "terminal_reason", "terminal_event_id",
                    "terminal_error_code", "executor_pid", "last_status_reason"):
            if key in frame:
                setattr(meta, key, frame[key])
        # R15 W1-E7：run 身份随 shard 帧同步（新 run 起点/run_id）。
        if isinstance(frame.get("run_start_seq"), int):
            meta.run_start_seq = int(frame["run_start_seq"])
        if isinstance(frame.get("updated_at_ms"), int):
            meta.updated_at_ms = int(frame["updated_at_ms"])
        if isinstance(frame.get("title"), str) and frame["title"]:
            meta.title = frame["title"]
        if isinstance(frame.get("parentID"), str) and frame["parentID"]:
            meta.parent_id = frame["parentID"]
        # FIX（2026-11-18）：metadata 随 shard 帧同步（parentCherryId 读面）。
        if isinstance(frame.get("metadata"), dict):
            meta.metadata = dict(frame["metadata"])
        # f45 P6（add-only）：agent/model/variant 随 shard 帧同步（绑定读面一致）。
        if isinstance(frame.get("agent"), str) and frame["agent"]:
            meta.agent = frame["agent"]
        if isinstance(frame.get("model"), dict):
            model = frame["model"]
            meta.model = {
                "provider": str(model.get("provider") or ""),
                "model_id": str(model.get("model_id") or ""),
            }
        if "variant" in frame:
            value = frame.get("variant")
            meta.variant = value if isinstance(value, str) and value else None
        if frame.get("executor_shard_id"):
            meta.shard_id = str(frame["executor_shard_id"])
        # 槽位账本与 shard 状态同源：terminal 必须回传池，否则 active 永不归零。
        if self.pool is not None:
            try:
                self.pool.mark_state(meta.session_id, meta.state)
            except Exception:  # noqa: BLE001 - 遥测不得反噬请求路径
                pass

    # ----------------------------------------------------------------- create
    def create_session(self, body: Any) -> tuple[int, dict]:
        self.notify_event_activity()
        if not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object")
        agent = body.get("agent")
        model = body.get("model")
        if not isinstance(agent, str) or not agent.strip():
            raise ExecutionError("EUREKA_BAD_REQUEST", "agent 缺失或类型错", details={"field": "agent"})
        if not isinstance(model, dict) or not isinstance(model.get("provider"), str) or \
                not isinstance(model.get("model_id"), str):
            raise ExecutionError("EUREKA_BAD_REQUEST", "model 缺失或类型错", details={"field": "model"})
        raw_sid = body.get("session_id")
        if raw_sid is None:
            session_id = new_session_id()
        elif isinstance(raw_sid, str) and SESSION_RE.match(raw_sid):
            session_id = raw_sid
        else:
            raise ExecutionError("EUREKA_BAD_REQUEST", "session_id 格式非法",
                                 details={"field": "session_id"})

        with self._lock:
            existing = self._meta.get(session_id)
        if existing is not None:
            same = existing.agent == agent and \
                existing.model.get("provider") == model.get("provider") and \
                existing.model.get("model_id") == model.get("model_id")
            if not same:
                raise ExecutionError("EUREKA_SESSION_CONFLICT", "同 session_id 的 agent/model 不一致",
                                     session_id)
            return 200, existing.creation_frame()

        shard_id = self.pool.place(session_id)
        request = dict(body)
        request["session_id"] = session_id
        status, payload = self._http(shard_id, "POST", "/session", request)
        if status >= 400:
            self._fail(status, payload, session_id)
        meta = SessionMeta(
            session_id=session_id,
            agent=agent,
            model={"provider": model["provider"], "model_id": model["model_id"]},
            created_at_ms=int(payload.get("created_at_ms", int(time.time() * 1000))),
            shard_id=shard_id,
            title=str(body.get("title") or "")[:200],
            parent_id=str(body.get("parentID") or body.get("parent_id") or ""),
            metadata=dict(body.get("metadata")) if isinstance(body.get("metadata"), dict) else {},
            repo_root=_workspace_root_from_create_body(body),
            workspace_root_default=_default_workspace_root(
                getattr(self, "config", None)),
            variant=(model.get("variant") if isinstance(model.get("variant"), str)
                     else body.get("variant") if isinstance(body.get("variant"), str) else None),
        )
        self._sync(meta, payload)
        meta.shard_id = shard_id
        with self._lock:
            self._meta[session_id] = meta
        self.pool.bind_session(session_id, shard_id, meta.state)
        return 201, meta.creation_frame()

    # ----------------------------------------------------------------- prompt
    def fork_session(self, session_id: str, body: Any) -> tuple[int, dict]:
        """把分叉请求转发到父会话属主分片，并登记子会话 meta（add-only）。

        子会话落父会话所在分片（``meta.shard_id``）；分片不可达按既有 ``_recover`` 处理。
        分片侧语义（历史复制 / 边界 / 标题 / 白名单）由 ``ExecutionService.fork_session``
        承载，router 只做路由与元表/槽位同步。
        """
        self.notify_event_activity()
        if not isinstance(body, dict):
            body = {}
        meta = self._meta_of_or_adopt(session_id)
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError(
                "EUREKA_SHARD_DOWN",
                "分片不可达：fork 失败关闭",
                session_id,
                {"failed_shard_id": meta.recovered_from or meta.shard_id,
                 "terminal_reason": meta.terminal_reason},
            )
        forwarded = dict(body)
        raw_child = forwarded.get("session_id")
        if isinstance(raw_child, str) and SESSION_RE.match(raw_child):
            child_id = raw_child
        else:
            child_id = new_session_id()
        forwarded["session_id"] = child_id
        # fork 复制可能 1000+ 事件（约 5–8s），显式放宽超时，避免连接层重试携带同一
        # child id（会与首请求竞争；幂等已兜住，但仍不应无谓重试）。
        status, payload = self._http(
            meta.shard_id, "POST", f"/session/{session_id}/fork", forwarded, timeout=120.0)
        if status >= 400:
            self._fail(status, payload, session_id)

        frame = payload if isinstance(payload, dict) else {}
        raw_model = frame.get("model")
        if isinstance(raw_model, dict) and isinstance(raw_model.get("provider"), str) \
                and isinstance(raw_model.get("model_id"), str):
            model = {"provider": raw_model["provider"], "model_id": raw_model["model_id"]}
        else:
            model = dict(meta.model) if isinstance(meta.model, dict) else {}
        child_meta = SessionMeta(
            session_id=child_id,
            agent=str(frame.get("agent") or meta.agent),
            model=model,
            created_at_ms=int(frame.get("created_at_ms", int(time.time() * 1000))),
            shard_id=meta.shard_id,
            title=str(frame.get("title") or ""),
            parent_id=str(frame.get("parentID") or ""),
            metadata=dict(frame.get("metadata")) if isinstance(frame.get("metadata"), dict) else {},
            repo_root=(getattr(meta, "repo_root", "") or ""),
            workspace_root_default=_default_workspace_root(
                getattr(self, "config", None)),
            variant=(frame.get("variant") if isinstance(frame.get("variant"), str)
                     else None),
        )
        self._sync(child_meta, frame)
        child_meta.shard_id = meta.shard_id
        with self._lock:
            self._meta[child_id] = child_meta
        if self.pool is not None:
            self.pool.bind_session(child_id, meta.shard_id, child_meta.state)
        return 201, payload

    def prompt(self, session_id: str, body: Any) -> tuple[int, dict]:
        self.notify_event_activity()
        meta = self._meta_of_or_adopt(session_id)
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError(
                "EUREKA_SHARD_DOWN",
                "分片不可达：session 已 fail-closed（终态 failed 已按账本落账）",
                session_id,
                {"failed_shard_id": meta.recovered_from or meta.shard_id,
                 "terminal_reason": meta.terminal_reason, "recovered": True},
            )
        # R15 W1-E7 / U-1：run 级复活——终止后新 prompt = 新 run，由 shard 侧重新开跑。
        # （旧 run 的 session.terminal 只读不动；迟到写入由 token 轮换 + 账本门拒绝。）
        status, payload = self._http(meta.shard_id, "POST", f"/session/{session_id}/prompt", body)
        if status >= 400:
            self._fail(status, payload, session_id)
        self._refresh_state(meta)
        return status, payload

    # --------------------------------------------------------------- rewind
    def rewind(self, session_id: str, body: Any) -> tuple[int, dict]:
        """把受控回滚（撤回 user 消息及其后全部）转发到属主 shard（人类裁决 2026-12-09）。

        shard 侧承载单事务截断 + 内存重建 + busy/目标校验；router 只做路由与读模型失效。
        错误信封（``{"error":{code,message}}``）由 shard 原样透传——不压扁成扁平 code。
        """
        self.notify_event_activity()
        meta = self._meta_of_or_adopt(session_id)
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError(
                "EUREKA_SHARD_DOWN", "分片不可达：rewind 失败关闭", session_id,
                {"failed_shard_id": meta.recovered_from or meta.shard_id,
                 "terminal_reason": meta.terminal_reason})
        status, payload = self._http(
            meta.shard_id, "POST", f"/session/{session_id}/rewind", body)
        if status < 400:
            # 撤回已改事件/读模型：失效 router 侧读模型缓存，令下一次读取重算。
            self._invalidate_readmodel_after_rewind()
            self._refresh_state(meta)
        return status, payload

    # -------------------------------------------------------------- purge
    def set_cold_plane(self, cold_plane) -> None:
        """注入/摘除冷面旁路服务（``session.server`` 生命周期接线；``None`` = 未启动/已停止）。"""
        with self._lock:
            self._cold_plane = cold_plane

    @staticmethod
    def _purge_known_targets(root: str, metas: dict) -> tuple[list[str], dict[str, int]]:
        """按 ``self._meta`` 的 ``parent_id`` BFS 收集根 + 全部已知子孙（含层级深度）。"""
        children: dict[str, list[str]] = {}
        for sid, meta in metas.items():
            parent = str(getattr(meta, "parent_id", "") or "")
            if parent:
                children.setdefault(parent, []).append(sid)
        targets: list[str] = []
        depth: dict[str, int] = {root: 0}
        seen: set[str] = set()
        queue: list[str] = [root]
        while queue:
            current = queue.pop(0)
            if current in seen:
                continue
            seen.add(current)
            targets.append(current)
            for child in sorted(children.get(current, [])):
                if child not in seen:
                    depth[child] = depth.get(current, 0) + 1
                    queue.append(child)
        return targets, depth

    @staticmethod
    def _purge_partial(
        status: int, code: str, message: str, root: str,
        purged: set[str], failed_session_id: str, removed_events: int,
    ) -> tuple[int, dict]:
        """级联中途失败的 partial 载荷（不静默丢弃已删集合；不删根，可重试）。"""
        return (int(status) if int(status) >= 400 else 503), {
            "ok": False,
            "partial": True,
            "session_id": root,
            "purged": sorted(purged),
            "failed_session_id": failed_session_id,
            "removed_events": int(removed_events),
            "error": {
                "code": str(code),
                "message": str(message),
                "session_id": str(failed_session_id),
            },
        }

    def purge_session(self, session_id: str) -> tuple[int, dict]:
        """整会话**物理硬删**（人类裁决 2026-12-14）：级联 + 跨 shard + 冷面/控制面清理。

        - 目标 = 根 + ``self._meta`` ``parent_id`` BFS 收集的**全部已知子孙**；
        - ``terminal_txn`` 预检：根 + 全部已知子孙任一 open → 409（**不删任何**）；
        - 跨 shard：先删**其他 shard 的最上层子孙**（其 shard 内部再级联），全部成功后再删
          根属主 shard；任一失败 → 返回 ``partial`` + 已删集合，**不删根**（可重试）；
        - 成功后：``purged`` 全部 id 逐个清理 ``terminal_txn``（residual）+ 冷面 purge
          （residual：``cold_not_started`` / 异常）+ 从 ``_meta`` 移除 + 失效读模型。
        """
        self.notify_event_activity()
        try:
            meta = self._meta_of_or_adopt(session_id)
        except ExecutionError as exc:
            if getattr(exc, "code", None) == "EUREKA_SESSION_NOT_FOUND":
                return 200, {"ok": True, "session_id": session_id, "already_absent": True}
            raise
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError(
                "EUREKA_SHARD_DOWN", "分片不可达：purge 失败关闭", session_id,
                {"failed_shard_id": meta.recovered_from or meta.shard_id,
                 "terminal_reason": meta.terminal_reason})

        with self._lock:
            metas = dict(self._meta)
        metas[session_id] = meta
        targets, depth = self._purge_known_targets(session_id, metas)
        target_set = set(targets)

        # terminal_txn in-flight（根 + 全部已知子孙）→ 409 保守拒绝，不删任何。
        try:
            open_txns = self._txn_store().list_open(limit=10000)
        except Exception:  # noqa: BLE001 - 控制面不可用不阻断（shard 侧仍判 busy）
            open_txns = []
        blocking = sorted({
            str(row.get("session_id")) for row in open_txns
            if str(row.get("session_id")) in target_set
        })
        if blocking:
            return 409, {"error": {
                "code": "EUREKA_PURGE_INFLIGHT",
                "message": "会话（根或子）存在进行中的终止事务，禁止删除",
                "session_id": session_id,
                "blocking_sessions": blocking,
            }}

        root_shard = str(meta.shard_id)

        def _shard_of(sid: str) -> str:
            target_meta = metas.get(sid)
            return str(getattr(target_meta, "shard_id", root_shard) or root_shard)

        other_by_shard: dict[str, list[str]] = {}
        for sid in targets:
            if sid == session_id:
                continue
            shard = _shard_of(sid)
            if shard != root_shard:
                other_by_shard.setdefault(shard, []).append(sid)

        purged: set[str] = set()
        removed_total = 0
        attachments_order: list[str] = []
        attachments_seen: set[str] = set()

        def _merge_attachments(rows) -> None:
            for item in rows or []:
                if isinstance(item, str) and item and item not in attachments_seen:
                    attachments_seen.add(item)
                    attachments_order.append(item)

        def _delete(shard_id: str, sid: str):
            status, payload = self._http(shard_id, "DELETE", f"/session/{sid}")
            if status >= 400:
                return status, payload, None, []
            got: list[str] = []
            atts: list[str] = []
            if isinstance(payload, dict):
                got = [str(x) for x in (payload.get("purged") or [])]
                raw_atts = payload.get("attachments")
                if isinstance(raw_atts, list):
                    atts = [x for x in raw_atts if isinstance(x, str) and x]
            return status, payload, got, atts

        # 阶段一：其他 shard 的「最上层子孙」（子先于父；shard 内再级联），全部成功才继续。
        for shard_id in sorted(other_by_shard):
            shard_nodes = other_by_shard[shard_id]
            min_depth = min(depth.get(sid, 0) for sid in shard_nodes)
            topmost = sorted(sid for sid in shard_nodes if depth.get(sid, 0) == min_depth)
            for sid in topmost:
                try:
                    status, payload, got, atts = _delete(shard_id, sid)
                except Exception as exc:  # noqa: BLE001 - 显式 partial，不静默
                    return self._purge_partial(
                        503, "EUREKA_NOT_READY",
                        f"跨 shard purge 失败 {sid}: {type(exc).__name__}: {exc}",
                        session_id, purged, sid, removed_total)
                if got is None:
                    code = "EUREKA_PURGE_FAILED"
                    if isinstance(payload, dict):
                        code = str((payload.get("error") or {}).get("code") or code)
                    return self._purge_partial(
                        status, code, f"子会话 purge 失败: {sid}",
                        session_id, purged, sid, removed_total)
                purged.update(got)
                purged.add(sid)
                _merge_attachments(atts)
                if isinstance(payload, dict):
                    removed_total += int(payload.get("removed_events") or 0)

        # 阶段二：根属主 shard（root 级联其 shard 内子孙）。
        try:
            status, payload, got, atts = _delete(root_shard, session_id)
        except Exception as exc:  # noqa: BLE001
            return self._purge_partial(
                503, "EUREKA_NOT_READY",
                f"根 shard purge 失败: {type(exc).__name__}: {exc}",
                session_id, purged, session_id, removed_total)
        if got is None:
            code = "EUREKA_PURGE_FAILED"
            if isinstance(payload, dict):
                code = str((payload.get("error") or {}).get("code") or code)
            return self._purge_partial(
                status, code, "根会话 purge 失败", session_id, purged, session_id, removed_total)
        purged.update(got)
        purged.add(session_id)
        _merge_attachments(atts)
        if isinstance(payload, dict):
            removed_total += int(payload.get("removed_events") or 0)

        # 成功副作用：全部 id（purged ∪ 已知目标）清控制面 + 冷面 + meta。
        all_ids = sorted(purged | target_set)
        txn_residual: list[dict] = []
        try:
            txn_store = self._txn_store()
            txn_error = None
        except Exception as exc:  # noqa: BLE001
            txn_store = None
            txn_error = f"{type(exc).__name__}: {exc}"
        for sid in all_ids:
            if txn_store is None:
                txn_residual.append({"session_id": sid, "error": txn_error})
                continue
            try:
                txn_store.purge_session(sid)
            except Exception as exc:  # noqa: BLE001 - 残差不阻断
                txn_residual.append({"session_id": sid,
                                     "error": f"{type(exc).__name__}: {exc}"})
        cold_residual: list[dict] = []
        cold_plane = self._cold_plane
        for sid in all_ids:
            if cold_plane is None:
                cold_residual.append({"session_id": sid, "error": "cold_not_started"})
                continue
            try:
                cold_plane.purge_session(sid)
            except Exception as exc:  # noqa: BLE001 - 冷面失败不改变热删结论
                cold_residual.append({"session_id": sid,
                                      "error": f"{type(exc).__name__}: {exc}"})
        with self._lock:
            for sid in all_ids:
                self._meta.pop(sid, None)
        self._invalidate_readmodel_after_rewind()

        merged: dict = dict(payload) if isinstance(payload, dict) else {}
        merged["ok"] = True
        merged["session_id"] = session_id
        merged["purged"] = all_ids
        merged["removed_events"] = removed_total
        merged["attachments"] = list(attachments_order)
        if txn_residual:
            merged["txn_residual"] = txn_residual
        merged["cold_residual"] = cold_residual
        return 200, merged

    # ------------------------------------------------------------ summarize
    def summarize(self, session_id: str, body: Any) -> tuple[int, dict]:
        """把会话压缩（生成摘要 + 持久化压缩边界）转发到属主 shard。

        与 ``rewind`` 同模式：router 只做路由与状态刷新，语义由 shard 承载
        （busy 409 / 模型失败 503 / 无历史 no-op 200 / 成功 200 ``true``）。
        路由超时（默认 180s，``EUREKA_SUMMARIZE_TIMEOUT_S``）：若分片仍可服务，
        抛 503 ``EUREKA_NOT_READY``（``reason=summarize_timeout``，分片可能已成功）；
        仅分片真死才保留 409 ``EUREKA_SHARD_DOWN``。
        """
        self.notify_event_activity()
        meta = self._meta_of_or_adopt(session_id)
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError(
                "EUREKA_SHARD_DOWN", "分片不可达：summarize 失败关闭", session_id,
                {"failed_shard_id": meta.recovered_from or meta.shard_id,
                 "terminal_reason": meta.terminal_reason})
        try:
            status, payload = self._http(
                meta.shard_id, "POST", f"/session/{session_id}/summarize", body,
                timeout=_summarize_timeout_s())
        except ExecutionError as exc:
            if getattr(exc, "code", None) == "EUREKA_SHARD_DOWN":
                # 分片可能只是仍在做同步模型调用（本次 > 路由超时），并非真死：
                # 再探活，活 → 503「仍在处理」语义，不谎报 EUREKA_SHARD_DOWN。
                try:
                    still_alive = bool(self.pool.shard_serviceable(
                        meta.shard_id, timeout_s=2.0))
                except Exception:  # noqa: BLE001 - 探活异常按不可服务处理
                    still_alive = False
                if still_alive:
                    raise ExecutionError(
                        "EUREKA_NOT_READY",
                        "压缩超时（分片仍在处理，可能已成功，请稍后刷新）",
                        session_id,
                        {"reason": "summarize_timeout", "retryable": True},
                        status=503,
                    ) from exc
            raise
        if status >= 400:
            self._fail(status, payload, session_id)
        self._refresh_state(meta)
        # 成功体固定为 JSON ``true``（shard 返回 bool，``_http`` 会把非 dict 归为空 dict；
        # 此处按能力契约保留 true，与 legacy/桥 ``{"data": true}`` 口径一致）。
        return status, True

    # ------------------------------------------------ compaction（异步 operation）
    def start_compaction(self, session_id: str, body: Any) -> tuple[int, dict]:
        """异步启动压缩（转发到属主 shard 的 ``POST /summarize``；立即返回 202/payload）。

        与 ``summarize`` 的区别：``summarize`` 是旧同步兼容入口（成功体压成 ``true``）；
        本方法保留 shard 的完整 202 operation / 200 noop / 409 busy 载荷。
        """
        self.notify_event_activity()
        meta = self._meta_of_or_adopt(session_id)
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError(
                "EUREKA_SHARD_DOWN", "分片不可达：summarize 失败关闭", session_id,
                {"failed_shard_id": meta.recovered_from or meta.shard_id,
                 "terminal_reason": meta.terminal_reason})
        status, payload = self._http(
            meta.shard_id, "POST", f"/session/{session_id}/summarize", body,
            timeout=_summarize_timeout_s())
        if status >= 400:
            self._fail(status, payload, session_id)
        self._refresh_state(meta)
        return status, payload

    def compaction_state(self, session_id: str) -> dict:
        """读取压缩 operation 状态（转发 shard ``GET /session/{id}/compaction``）。

        分片不可达 → 显式 503/409（``EUREKA_SHARD_DOWN``），**不得**伪造 idle / 空 operation。
        """
        self.notify_event_activity()
        meta = self._meta_of_or_adopt(session_id)
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError(
                "EUREKA_SHARD_DOWN", "分片不可达：压缩状态不可判定", session_id,
                {"failed_shard_id": meta.recovered_from or meta.shard_id,
                 "terminal_reason": meta.terminal_reason})
        status, payload = self._http(
            meta.shard_id, "GET", f"/session/{session_id}/compaction", timeout=5.0)
        if status >= 400:
            self._fail(status, payload, session_id)
        return payload if isinstance(payload, dict) else {}

    def cancel_compaction(self, session_id: str, body: Any) -> tuple[int, dict]:
        """取消压缩 operation（转发 shard ``POST /session/{id}/compaction/cancel``）。"""
        self.notify_event_activity()
        meta = self._meta_of_or_adopt(session_id)
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError(
                "EUREKA_SHARD_DOWN", "分片不可达：压缩取消失败关闭", session_id,
                {"failed_shard_id": meta.recovered_from or meta.shard_id,
                 "terminal_reason": meta.terminal_reason})
        status, payload = self._http(
            meta.shard_id, "POST", f"/session/{session_id}/compaction/cancel", body)
        if status >= 400:
            self._fail(status, payload, session_id)
        self._refresh_state(meta)
        return status, payload

    def _invalidate_readmodel_after_rewind(self) -> None:
        """撤回后失效读模型派生缓存（事件表被直接截断，rowid 信号不再单调必然前进）。"""
        with self._readmodel_lock:
            rm = self._readmodel
            if rm is not None:
                projector = rm[0]
                try:
                    projector._last_ledger_rowid = None  # noqa: SLF001 - 受控失效（读模型派生面）
                except Exception:  # noqa: BLE001
                    pass
            self._rm_last_sig = None
            self._rm_last_sig_db = None
        with self._status_snapshot_lock:
            self._status_last_sig = None
            self._status_caught_once = False

    # ------------------------------------------------------------ bind_agent
    def bind_agent(self, session_id: str, agent: str, model: Any = None,
                   variant: Any = None) -> tuple[int, dict]:
        """转发会话 agent 绑定到持有分片（f45 P6；P2 路由调用）。

        分片侧执行权威校验 / busy 409 / durable 绑定事件；router 只做路由与元数据同步。
        """
        self.notify_event_activity()
        meta = self._meta_of_or_adopt(session_id)
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError("EUREKA_SHARD_DOWN", "分片不可达：bind_agent 失败关闭",
                                 session_id,
                                 {"failed_shard_id": meta.recovered_from or meta.shard_id,
                                  "terminal_reason": meta.terminal_reason})
        body: dict = {"agent": agent}
        if model is not None:
            body["model"] = model
        if variant is not None:
            body["variant"] = variant
        status, payload = self._http(
            meta.shard_id, "POST", f"/api/session/{session_id}/agent", body)
        if status >= 400:
            # 分片 agent 错误信封 = {error:{code,message,field?,details?}}；保留原始
            # HTTP 状态（404 会话 / 409 busy / 400 未知 agent），不压扁成 400。
            error = payload.get("error") if isinstance(payload, dict) else None
            code = error.get("code") if isinstance(error, dict) else (
                payload.get("code") if isinstance(payload, dict) else None)
            message = error.get("message") if isinstance(error, dict) else (
                payload.get("message") if isinstance(payload, dict) else None)
            details = error.get("details") if isinstance(error, dict) else None
            if isinstance(code, str) and code in _CLOSED_CODES:
                raise ExecutionError(code, str(message or code), session_id,
                                     details if isinstance(details, dict) else None,
                                     status=status)
            raise ExecutionError("EUREKA_BAD_REQUEST",
                                 str(message or f"分片返回 {status}: {payload}"),
                                 session_id,
                                 details if isinstance(details, dict) else None,
                                 status=status)
        # 分片返回帧（或 _refresh_state）同步 agent/model/variant。
        if isinstance(payload, dict) and any(
                key in payload for key in ("agent", "model", "variant")):
            self._sync(meta, payload)
        else:
            self._refresh_state(meta)
        return status, payload

    # -------------------------------------------------------------- interrupt
    def interrupt(self, session_id: str, body: Any) -> tuple[int, dict]:
        # F702 面-E F2（add-only）：kernel-recv 逐跳观测——进程内区间时长 + epoch 戳，
        # 仅在 stderr 打一行结构化观测，不改返回/控制流。
        _t0 = time.perf_counter()
        _recv_epoch = time.time() * 1000.0
        self.notify_event_activity()
        meta = self._meta_of_or_adopt(session_id)
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError("EUREKA_SHARD_DOWN", "分片不可达：interrupt 失败关闭", session_id,
                                 {"failed_shard_id": meta.recovered_from or meta.shard_id,
                                  "terminal_reason": meta.terminal_reason})
        status, payload = self._http(meta.shard_id, "POST", f"/session/{session_id}/interrupt", body)
        if status >= 400:
            self._fail(status, payload, session_id)
        if status < 400:
            # exec 前端的 interrupt 受理计数（200 noop / 202 accepted 均为受理成功）。
            with self._lock:
                self._counters["interrupts_total"] += 1
        if status == 202:
            for key, attr in (("accepted_at_ms", "updated_at_ms"),
                              ("fencing_token", "fencing_token")):
                if isinstance(payload.get(key), int):
                    setattr(meta, attr, int(payload[key]))
        self._refresh_state(meta)
        try:
            print(
                "[eureka-timing] hop=kernel-recv sid=%s recv_epoch_ms=%.3f "
                "own_ms=%.3f status=%d" % (
                    session_id, _recv_epoch, (time.perf_counter() - _t0) * 1000.0, status),
                file=sys.stderr,
            )
        except Exception:  # noqa: BLE001 —— 观测面异常不影响中断
            pass
        return status, payload

    # ------------------------------------------------------------ question回传
    def route_question_action(self, session_id: str, action: str, request_id: str,
                              answers: Any = None) -> tuple[int, dict]:
        """把 question reply/reject 转发到**属主 shard**（2026-12-08）。

        `question_runtime._PENDING` 是**进程内** module-level dict：``ask()`` 在运行该
        session turn 的 shard 子进程登记，router 主进程直接调用只会读到空 registry
        （恒 ``question_not_found``）。故 reply/reject 必须回到持有所属 session 的 shard。

        只做路由 + 元数据/故障恢复语义，业务校验与 typed error 由 shard 侧 handler 执行
        （与 prompt / interrupt / bind_agent 一致）。错误码沿用闭集（``_fail``）。
        """
        self.notify_event_activity()
        meta = self._meta_of(session_id)
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError(
                "EUREKA_SHARD_DOWN",
                "分片不可达：question 回传失败关闭",
                session_id,
                {"failed_shard_id": meta.recovered_from or meta.shard_id,
                 "terminal_reason": meta.terminal_reason},
            )
        verb = "reply" if action == "reply" else "reject"
        body = {"answers": answers} if verb == "reply" else None
        status, payload = self._http(
            meta.shard_id, "POST",
            f"/session/{session_id}/question/{request_id}/{verb}", body)
        if status >= 400:
            self._fail(status, payload, session_id)
        return status, payload

    # ------------------------------------------------------------- terminate
    def _txn_store(self) -> TerminalTxnControlStore:
        with self._lock:
            if self._terminal_txn is None:
                self._terminal_txn = TerminalTxnControlStore(
                    self._terminal_txn_path, terminal_probe=self._probe_terminal
                )
            return self._terminal_txn

    def _executor(self) -> TerminalTxnExecutor:
        """执行器（惰性单例；注入 router 的实际 interrupt/state/probe/tree/discover）。"""
        with self._lock:
            if self._txn_executor is None:
                self._txn_executor = TerminalTxnExecutor(
                    self._txn_store(),
                    interrupt=self.interrupt,
                    state=self.state,
                    probe_terminal=self._probe_terminal,
                    tree_snapshot=self._tree_snapshot,
                    discover=self.discover_shard_sessions,
                    drain_deadline_ms=int(getattr(self.config, "drain_deadline_ms", 30000)
                                          or 30000),
                )
            return self._txn_executor

    def _terminal_exec_capable(self) -> bool:
        """执行面能力：需要能把 session 路由到 shard 端口的真实/生产形池。"""
        return self.pool is not None and hasattr(self.pool, "shard_port")

    def _is_production_config(self) -> bool:
        """生产形 ExecConfig 识别（测试 SimpleNamespace 不满足 → 明确测试装置例外）。"""
        return all(
            hasattr(self.config, name)
            for name in ("aep_control", "lease_ttl_ms", "drain_deadline_ms")
        )

    def _ensure_terminal_recovery(self) -> None:
        """HARD-3：首个新终止请求前扫描 open 事务并 fail-closed 收口（不静默悬挂）。"""
        with self._lock:
            if self._terminal_recovery_done:
                return
            self._terminal_recovery_done = True
        try:
            self._executor().recover_open()
        except Exception as exc:  # noqa: BLE001 - 恢复失败：下次请求重试；不得静默吞成成功
            with self._lock:
                self._terminal_recovery_done = False
            try:
                print(
                    f"[exec] terminal txn recovery 失败: {type(exc).__name__}: {exc}",
                    file=sys.stderr,
                    flush=True,
                )
            except Exception:  # noqa: BLE001
                pass

    def _start_terminal_executor(self, transaction_id: str) -> None:
        """受理后起 daemon 单 worker（重复执行由 store.claim 拒绝）。

        执行需要**生产形 shard 池**（能把 session 路由到 shard 端口）；只读/受理面
        测试装置（`pool is None` 或无 `shard_port` 的假池）不启动，避免把假环境当执行面。
        产品路径若不可执行，`terminate` 在受理前显式 `TX_UNAVAILABLE`（SOFT-3）。
        """
        if not self._terminal_exec_capable():
            return
        thread = threading.Thread(
            target=self._run_terminal_executor,
            args=(transaction_id,),
            name=f"terminal-exec-{transaction_id}",
            daemon=True,
        )
        thread.start()

    def _run_terminal_executor(self, transaction_id: str) -> None:
        try:
            self._executor().run_once(transaction_id)
        except Exception as exc:  # noqa: BLE001 - daemon 不得把异常抛回请求线程
            try:
                print(
                    f"[exec] terminal txn executor 失败 txn={transaction_id}: "
                    f"{type(exc).__name__}: {exc}",
                    file=sys.stderr,
                    flush=True,
                )
            except Exception:  # noqa: BLE001
                pass

    @staticmethod
    def _actor_subtree(actor_id: str, tree: Mapping[str, Any]) -> set[str]:
        nodes = tree.get("nodes") or {}
        children: dict[str, list[str]] = {}
        for sid, meta in nodes.items():
            parent = meta.get("parent") if isinstance(meta, Mapping) else meta
            if parent:
                children.setdefault(str(parent), []).append(str(sid))
        scope = {str(actor_id)}
        stack = [str(actor_id)]
        while stack:
            current = stack.pop()
            for child in children.get(current, []):
                if child not in scope:
                    scope.add(child)
                    stack.append(child)
        return scope

    def _actor_scope(self, requester: Any, tree: Mapping[str, Any]) -> set[str] | None:
        """requester → actor_scope（fail-closed）。

        * 缺省（legacy 调用）→ None（全树；存量兼容，登记为残余）。
        * `user` / `system` → None（全树）。
        * `governance` / `subagent` → 仅 actor 自身子树；actor 不在树内 → 空集
          （目标必越权 → TX_PERMISSION_DENIED，不得部分执行）。
        * 缺失 / 其它 / 非法 → `TX_INVALID_SCOPE`（requester 为契约必填；SOFT-1）。
        """
        if requester is None:
            raise TxnError(
                "TX_INVALID_SCOPE",
                "requester 缺失（契约必填；不得按 legacy 全树放行）",
            )
        if not isinstance(requester, Mapping):
            raise TxnError("TX_INVALID_SCOPE", "requester must be an object")
        kind = requester.get("kind")
        actor_id = requester.get("actor_id")
        if not isinstance(actor_id, str) or not actor_id:
            raise TxnError("TX_INVALID_SCOPE", "requester.actor_id must be a non-empty string")
        if kind in ("user", "system"):
            return None
        nodes = tree.get("nodes") or {}
        if kind in ("governance", "subagent") and str(actor_id) in nodes:
            return self._actor_subtree(str(actor_id), tree)
        return set()


    def _tree_snapshot(self) -> dict:
        """会话树快照（scope 解析用）。

        `tree_id` 固定；`tree_version` 为 router 内**单调计数**——仅当拓扑指纹
        （`session_id -> parent_id` 集合）变化时递增，不读 wall-clock（可复算/幂等稳定）。
        """
        with self._lock:
            fingerprint = tuple(sorted((sid, meta.parent_id or "") for sid, meta in self._meta.items()))
            if fingerprint != self._tree_fingerprint:
                self._tree_fingerprint = fingerprint
                self._tree_version += 1
            version = self._tree_version
            nodes = {
                sid: {
                    "parent": (meta.parent_id or None),
                    "parent_id": (meta.parent_id or None),
                    "tree_id": _ROUTER_TREE_ID,
                    "state": meta.state,
                }
                for sid, meta in self._meta.items()
            }
        return {"tree_id": _ROUTER_TREE_ID, "version": version, "nodes": nodes}

    def _probe_terminal(self, session_id: str) -> dict | None:
        """只读探测**当前 run 是否已关闭**（最后一条事件 = session.terminal）。

        run 级语义（R15 W1-E7）：历史 terminal 不再让 session 永久「已终止」；
        只有关闭态才返回该 terminal（TX4 受理冲突判定用）。
        读取失败 **不得** 当成"无终止"（fail-closed）：上抛 `TX_UNAVAILABLE`。
        """
        try:
            # W6：按 head/投影 O(1) 判当前 run 是否已关闭（不扫全史）。
            last = _port_latest_event(self.port, session_id)
            self._note_read_rows(1 if last else 0)
        except Exception as exc:  # noqa: BLE001 - 读面失败不可降级为"无终止"
            raise TxnError(
                "TX_UNAVAILABLE", f"terminal probe 读取失败: {type(exc).__name__}: {exc}"
            ) from exc
        if not isinstance(last, dict):
            return None
        if last.get("aggregate_id") and last.get("aggregate_id") != session_id:
            return None
        return last if last.get("type") == _TERMINAL_EVENT else None

    @staticmethod
    def _txn_error_payload(exc: TxnError, *, session_id: str) -> tuple[int, dict]:
        status = _TXN_STATUS_BY_CODE.get(exc.code, 409)
        details = exc.details or {}
        payload = {
            "code": exc.code,
            "message": exc.message,
            "session_id": session_id,
            "retryable": exc.code in ("TX_FENCED", "TX_LEASE_EXPIRED", "TX_COMMIT_FAILED", "TX_UNAVAILABLE"),
            "transaction_id": details.get("transaction_id"),
            "terminal_ref": details.get("terminal_ref"),
            "state": details.get("state"),
            "conflict_scope": details.get("conflict_scope"),
            "details": details or None,
        }
        return status, payload

    def terminate(self, session_id: str, body: Any) -> tuple[int, dict]:
        """durable V2 终止受理（`POST /session/{id}/terminate`）。

        * **受理 ≠ 终止**：只写 durable 控制记录（`terminal_txn.state=accepted`）。
        * 幂等：同 `(session_id, request_id)` + 同载荷 → `TX_IDEMPOTENT_REPLAY`（200）；
          回放读既有落库 targets，不因树变化重新解析。
        * scope：`node|subtree|set` 由 `resolve_scope` 解析并落 durable 快照；
          `TX_NOT_FOUND` / `TX_PERMISSION_DENIED` / `TX_INVALID_SCOPE` 显式透传（不静默窄化）。
        * 能力边界：`expected_fencing_token` ↔ `meta.fencing_token`（不匹配 `TX_FENCED`）；
          `expected_state_seq` ↔ `meta.seq`（不匹配 `TX_CONFLICT_SCOPE`）；纳入 payload hash。
          `deadline_ms` 支持（写入 `deadline_at` / `deadline_ms`）。
        * `requester` → `actor_scope`：user/system=全树；governance/subagent=自身子树
          （越权 → `TX_PERMISSION_DENIED`，不部分执行）。
        * 受理后（非回放）起 daemon 单 worker 实际执行；执行结果（confirmed/failed +
          `cascade_report`）落同一事务，**受理响应本身仍是 accepted（不等于终止）**。
        """
        self.notify_event_activity()
        if not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object", session_id)

        schema_version = body.get("schema_version")
        match = _SEMVER_RE.match(schema_version) if isinstance(schema_version, str) else None
        if match is None or int(match.group(1)) != 1:
            return 415, {
                "code": "TX_SCHEMA_UNSUPPORTED",
                "message": f"TerminationRequest.schema_version 不支持: {schema_version!r}",
                "session_id": session_id,
                "retryable": False,
                "transaction_id": None,
                "terminal_ref": None,
                "state": None,
                "conflict_scope": None,
            }

        body_session = body.get("session_id")
        if isinstance(body_session, str) and body_session and body_session != session_id:
            return 400, {
                "code": "TX_INVALID_SCOPE",
                "message": "body.session_id 与路径 session_id 不一致（拒绝静默改写目标）",
                "session_id": session_id,
                "retryable": False,
                "transaction_id": None,
                "terminal_ref": None,
                "state": None,
                "conflict_scope": None,
            }

        try:
            validate_request_fields(
                session_id,
                body.get("request_id"),
                body.get("scope"),
                body.get("cascade"),
                body.get("deadline_ms"),
            )
        except TxnError as exc:
            return self._txn_error_payload(exc, session_id=session_id)

        scope = body["scope"]
        reason = body.get("reason")
        if reason not in ("user_cancel", "system"):
            return 400, {
                "code": "TX_INVALID_SCOPE",
                "message": "reason 必须是 user_cancel/system",
                "session_id": session_id,
                "retryable": False,
                "transaction_id": None,
                "terminal_ref": None,
                "state": None,
                "conflict_scope": None,
            }

        # F1：幂等回放**先于**发现。已受理事务（同 session_id + request_id）直接回放，
        # 不因树/分片变化重新发现或重新解析；非法请求已在上面校验完毕，不先付发现成本。
        try:
            store = self._txn_store()
            self._ensure_terminal_recovery()
            existing = store.find_existing(session_id, body["request_id"])
        except TxnError as exc:
            return self._txn_error_payload(exc, session_id=session_id)
        except Exception as exc:  # noqa: BLE001 - 控制面 DB 不可用 → fail-closed
            return 503, {
                "code": "TX_UNAVAILABLE",
                "message": f"durable terminal_txn 不可用: {type(exc).__name__}: {exc}",
                "session_id": session_id,
                "retryable": True,
                "transaction_id": None,
                "terminal_ref": None,
                "state": None,
                "conflict_scope": None,
            }

        meta: SessionMeta | None = None
        tree = None
        actor_scope: set[str] | None = None
        if existing is None:
            # SOFT-3：产品路径无执行能力 → 拒绝受理（不得 accepted 悬挂）。
            if self._is_production_config() and not self._terminal_exec_capable():
                return 503, {
                    "code": "TX_UNAVAILABLE",
                    "message": "终止执行面不可用（无 shard_port 执行池）；拒绝受理悬挂",
                    "session_id": session_id,
                    "retryable": True,
                    "transaction_id": None,
                    "terminal_ref": None,
                    "state": None,
                    "conflict_scope": None,
                }
            # S1：新 subtree/set 解析必须基于**新鲜且完整**的树——强制发现（绕过节流），
            # 发现失败/分片不可达 → TX_UNAVAILABLE，不得用不完整树继续解析（静默窄化近邻）。
            if scope.get("kind") in ("subtree", "set"):
                try:
                    self.discover_shard_sessions(force=True, strict=True)
                except TxnError as exc:
                    return self._txn_error_payload(exc, session_id=session_id)
            meta = self._meta_of(session_id)
            if meta.state == _TERMINAL:
                terminal = self._probe_terminal(session_id)
                data = (terminal or {}).get("data") or {}
                return 409, {
                    "code": "TX_CONFLICT_TERMINAL_CONFIRMED",
                    "message": "session 已处终态；不得新建终止事务",
                    "session_id": session_id,
                    "retryable": False,
                    "transaction_id": None,
                    "terminal_ref": {
                        "terminal_id": data.get("terminal_id"),
                        "terminal_event_id": (terminal or {}).get("event_id") or meta.terminal_event_id,
                        "session_id": session_id,
                    },
                    "state": "confirmed",
                    "conflict_scope": None,
                }
            tree = self._tree_snapshot()
            # 期望版本（乐观并发）：仅新事务比对；回放不因树/序列推进而误拒。
            try:
                expected_fencing = body.get("expected_fencing_token")
                expected_seq = body.get("expected_state_seq")
                if expected_fencing is not None or expected_seq is not None:
                    if self.pool is not None:
                        self._refresh_state(meta)  # best-effort：拿较新的 fence/seq
                if expected_fencing is not None and int(meta.fencing_token) != int(expected_fencing):
                    raise TxnError(
                        "TX_FENCED",
                        "expected_fencing_token 不匹配（旧 fence，拒绝受理）",
                        {
                            "expected_fencing_token": int(expected_fencing),
                            "actual_fencing_token": int(meta.fencing_token),
                            "conflict_scope": "fencing",
                        },
                    )
                if expected_seq is not None and int(meta.seq) != int(expected_seq):
                    raise TxnError(
                        "TX_CONFLICT_SCOPE",
                        "expected_state_seq 不匹配（拒绝在漂移状态上受理）",
                        {
                            "expected_state_seq": int(expected_seq),
                            "actual_state_seq": int(meta.seq),
                            "conflict_scope": "state_seq",
                        },
                    )
                actor_scope = self._actor_scope(body.get("requester"), tree)
            except TxnError as exc:
                return self._txn_error_payload(exc, session_id=session_id)

        try:
            view = store.request(
                session_id=session_id,
                request_id=body["request_id"],
                scope=scope,
                cascade=body["cascade"],
                reason=reason,
                deadline_ms=body.get("deadline_ms"),
                tree=tree,
                actor_scope=actor_scope,
                expected_fencing_token=body.get("expected_fencing_token"),
                expected_state_seq=body.get("expected_state_seq"),
            )
        except TxnError as exc:
            return self._txn_error_payload(exc, session_id=session_id)
        except Exception as exc:  # noqa: BLE001 - 控制面 DB 不可用 → fail-closed
            return 503, {
                "code": "TX_UNAVAILABLE",
                "message": f"durable terminal_txn 不可用: {type(exc).__name__}: {exc}",
                "session_id": session_id,
                "retryable": True,
                "transaction_id": None,
                "terminal_ref": None,
                "state": None,
                "conflict_scope": None,
            }

        if meta is not None:
            with self._lock:
                meta.terminal_txn_id = str(view["transaction_id"])
            meta.terminal_accepted_at = view.get("accepted_at")
        replayed = bool(view.get("replayed"))
        if not replayed:
            # TX4-EXEC：受理后异步推进执行（受理响应不等待终止；claim 保证单 worker）。
            self._start_terminal_executor(str(view["transaction_id"]))
        resolved_targets = view.get("resolved_targets")
        targets_total = view.get("targets_total")
        if targets_total is None and isinstance(resolved_targets, list):
            targets_total = len(resolved_targets)
        # SOFT-R3-1：回放必须暴露**真实**事务状态（恢复后可能是 failed/execution_lost），
        # 不得硬编码 accepted 掩盖失败；`cause` additive 供客户端区分原因。
        response_state = (view.get("state") or "accepted") if replayed else "accepted"
        return (200 if replayed else 202), {
            "code": "TX_IDEMPOTENT_REPLAY" if replayed else "TX_ACCEPTED",
            "message": (
                "idempotent replay of existing termination transaction"
                if replayed
                else "termination accepted (durable); not terminal"
            ),
            "session_id": session_id,
            "retryable": False,
            "transaction_id": view["transaction_id"],
            "terminal_ref": None,
            "state": response_state,
            "cause": view.get("cause") if replayed else None,
            "accepted_at": view.get("accepted_at"),
            "deadline_at": view.get("deadline_at"),
            "durable": True,
            "replayed": replayed,
            "resolved_targets": resolved_targets,
            "targets_total": targets_total,
            "scope_digest": view.get("scope_digest"),
            "tree_version": view.get("tree_version"),
        }

    # ------------------------------------------------------------------ state
    def _resolve_meta_shard(self, meta: SessionMeta) -> None:
        """W4：`_http` 前解析真实 shard（pool.shard_of / 存在性校验），避免 port=0 409 死循环。"""
        pool = getattr(self, "pool", None)
        if pool is None:
            return
        fn = getattr(pool, "shard_of", None)
        if not callable(fn):
            return
        try:
            real = fn(meta.session_id)
        except Exception:  # noqa: BLE001
            real = None
        if isinstance(real, str) and real:
            meta.shard_id = real

    def state(self, session_id: str) -> dict:
        # BP-1（F702 S2）：内存 meta 缺失（核重启 / shard 淘汰）→ durable 只读 frame。
        # 读路径**不** `_recover`（不写终态）；`EUREKA_ROUTER_READMODEL=0` 保持旧内存路径。
        if self._readmodel_enabled:
            meta = self._meta_for_read(session_id)
            if meta is None:
                if not self._session_exists_cheap(session_id):
                    raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
                return self._durable_state_frame(session_id)
            if meta.recovered_from == "durable":
                return self._durable_state_frame(session_id, meta=meta)
        else:
            meta = self._meta_of(session_id)
        self._resolve_meta_shard(meta)
        health = self._pool_health(meta.shard_id)
        if health == "dead" or self._shard_dead(meta):
            self._recover(meta)
            if meta.state == _TERMINAL:
                return meta.frame()
            if self._pool_health(meta.shard_id) == "suspect":
                raise ExecutionError("EUREKA_NOT_READY", _SUSPECT_SHARD_MESSAGE, session_id,
                                     {"shard_id": meta.shard_id, "reason": "shard_suspect"})
            raise ExecutionError("EUREKA_SHARD_DOWN", "分片不可达，状态不可判定", session_id,
                                 {"failed_shard_id": meta.shard_id})
        if health == "suspect":
            raise ExecutionError("EUREKA_NOT_READY", _SUSPECT_SHARD_MESSAGE, session_id,
                                 {"shard_id": meta.shard_id, "reason": "shard_suspect"})
        try:
            status, payload = self._http(meta.shard_id, "GET", f"/session/{session_id}/state",
                                         timeout=5.0)
        except ExecutionError as exc:
            if exc.code == "EUREKA_NOT_READY":
                raise
            if self._shard_dead(meta) or self._pool_health(meta.shard_id) == "dead":
                self._recover(meta)
                if meta.state == _TERMINAL:
                    return meta.frame()
            raise
        if status >= 400:
            self._fail(status, payload, session_id)
        self._sync(meta, payload)
        meta.shard_id = self.pool.shard_of(session_id) or meta.shard_id
        return meta.frame()

    def active_session_ids(self, *, deadline_s: float = 3.0) -> tuple[set[str], bool]:
        """当前 busy 会话 id 集合 + **完整性**信号（K1，O(busy)）；`/session/status` 快速路径用。

        返回 `(busy_ids, complete)`：`complete=False` 表示**至少一个存活分片扫描失败/超时/
        截断**（或存活分片列表不可得），即 busy 集合**不完整**——调用方必须 fail-closed
        （`/session/status` 返回 5xx），**不得**把缺失分片上的 busy 静默报成 idle。

        权威来源 = 各存活 shard 的内存执行态（`GET /session?state=busy`）：shard 的
        `sess.state` 在 prompt 开始时同步置 busy，直接反映 active_message / in-flight
        bash，**规避 readmodel 列表行滞后**。并集 router 内存 `_meta.state==busy`
        （本进程 prompt 经 `_sync` 已置 busy；shard 不可达时取最后已知 busy）。

        读面纪律：只读、不改状态、不写账本；整体 `deadline_s` 有界 + 每分片
        `_BUSY_SCAN_MAX_PAGES` 有界翻页，绝不 O(全部历史)。
        """
        busy: set[str] = set()
        with self._lock:
            for sid, meta in self._meta.items():
                # G3/D：durable 只读合成 meta 不是活执行者，不并入 live busy。
                if meta.state == _BUSY and meta.recovered_from != "durable":
                    busy.add(sid)
        complete = True
        deadline = time.monotonic() + max(0.0, deadline_s)
        if self.pool is None:
            # 无 pool = 无分片可查（只读测试装置）；内存 meta 即全部已知来源。
            return busy, True
        try:
            shards = list(self.pool.alive_shards())
        except Exception:  # noqa: BLE001 - 存活分片列表不可得 → 不完整（不得当完整）
            return busy, False
        for shard_id in shards:
            if time.monotonic() >= deadline:
                complete = False  # 有存活分片未扫描
                break
            shard_ok = True
            cursor: str | None = None
            pages = 0
            while True:
                pages += 1
                # Leaf K：busy 扫描是读面路径，显式跳过分片首屏 reclaim sweep（避免逐 busy
                # lease HTTP 放大）；默认 GET /session 行为不变。
                path = f"/session?state={_BUSY}&limit={_DISCOVERY_PAGE_LIMIT}&reclaim=0"
                if cursor:
                    path += f"&cursor={quote(str(cursor), safe='')}"
                try:
                    status, payload = self._http(shard_id, "GET", path, timeout=2.0)
                except Exception:  # noqa: BLE001 - 单分片不可读 → 标记不完整（不静默用部分集合）
                    shard_ok = False
                    break
                if status >= 400 or not isinstance(payload, dict):
                    shard_ok = False
                    break
                rows = payload.get("sessions")
                if isinstance(rows, list):
                    for row in rows:
                        if not isinstance(row, dict):
                            continue
                        sid = row.get("session_id")
                        if isinstance(sid, str) and sid:
                            busy.add(sid)
                next_cursor = payload.get("next_cursor")
                if not next_cursor:
                    break
                if pages >= _BUSY_SCAN_MAX_PAGES:
                    shard_ok = False  # 仍有更多页 → 截断（不完整）
                    break
                if time.monotonic() >= deadline:
                    shard_ok = False  # 翻页中途超时
                    break
                cursor = str(next_cursor)
            if not shard_ok:
                complete = False
        return busy, complete

    def _status_ledger_signature(self) -> int | None:
        """廉价账本前进信号：truth 库 `event` 表最大 rowid（只读）；不可用 → None。

        `ReadModelProjector.catch_up()` 对**全部历史事件**全扫（O(event)，1101 会话副本上
        约 0.6s/次），而 `/session/status` 原每页都触发一次 → 1101 会话 6 页 = ~4.8s。
        本信号用于「账本无新增 → 跳过 catch_up」的门控；读取失败一律返回 None（调用方
        退回正常 catch_up，不静默漏投影）。

        只读连接经 readmodel 的 `open_readonly`（mode=ro + query_only），**不**在执行面
        直接 `sqlite3.connect`（执行面启动守卫 §一.6 禁止 fork 写句柄）。
        """
        db_path = self._readmodel_db_path()
        if not db_path:
            return None
        try:
            conn = self._status_sig_conn
            if conn is None or self._status_sig_db != db_path:
                conn = self._open_readmodel_readonly(db_path)
                self._status_sig_conn = conn
                self._status_sig_db = db_path
            row = conn.execute("SELECT COALESCE(MAX(rowid),0) FROM event").fetchone()
            return int(row[0]) if row is not None else None
        except Exception:  # noqa: BLE001 - 信号不可用 → 正常 catch_up
            return None

    def _readmodel_ledger_sig(self) -> int | None:
        """账本前进信号（MAX(rowid)，O(1) 量级）；供 _readmodel_catch_up 门控。

        调用方必须持有 ``self._readmodel_lock``（该连接单线程使用，不与
        ``_status_sig_conn`` 共用）。读取失败 / 路径不可解析 → None（退回正常 catch_up）。
        append-only（生产对 event 仅 INSERT）使 MAX(rowid) 单调；db 路径变化由调用方
        以 ``_rm_last_sig_db`` 强制失效。
        """
        db_path = self._readmodel_db_path()
        if not db_path:
            return None
        try:
            if self._rm_sig_conn is None or self._rm_sig_db != db_path:
                self._rm_sig_conn = self._open_readmodel_readonly(db_path)
                self._rm_sig_db = db_path
            row = self._rm_sig_conn.execute(
                "SELECT COALESCE(MAX(rowid),0) FROM event").fetchone()
            return int(row[0]) if row is not None else None
        except Exception:  # noqa: BLE001 - 信号不可用 → 正常 catch_up
            return None

    @staticmethod
    def _open_readmodel_readonly(db_path: str):
        """经 readmodel 的只读打开器（mode=ro + query_only）取底层连接；三命名空间导入。"""
        try:
            from modules.模块i_EurekaProkaryon.readmodel.readonly import open_readonly
        except ImportError:
            try:
                from 模块i_EurekaProkaryon.readmodel.readonly import open_readonly  # type: ignore
            except ImportError:
                from readmodel.readonly import open_readonly  # type: ignore
        return open_readonly(db_path, busy_timeout_ms=2000)


    def status_snapshot(self) -> list[dict]:
        """`/session/status` 精简快照 `[{session_id, state}, ...]`（K1，读面专用）。

        与 `list_sessions` 的差异：**整个快照只 catch_up 一次**（并由账本 rowid 信号门控，
        账本无新增则跳过），不再逐页重复全量 `catch_up`；单页 `rm_session` 查询本身仅毫秒级。
        读模型不可用 → 退化为内存 `_meta` 枚举（与旧读模型关闭路径一致）。
        只读、不写账本、不改状态；busy 权威判定不在此（调用方用 `active_session_ids()` 另行取）。
        """
        rows: dict[str, dict] = {}
        rm = None
        with self._status_snapshot_lock:
            sig = self._status_ledger_signature()
            rm = self._ensure_readmodel()
            now = time.monotonic()
            within_ttl = (now - self._status_last_catchup_mono) < _STATUS_CATCHUP_MIN_INTERVAL_S
            skip = (rm is not None and self._status_caught_once
                    and (within_ttl or (sig is not None and self._status_last_sig == sig)))
            if not skip:
                caught = self._readmodel_catch_up()
                if caught is not None:
                    rm = caught
                if sig is not None:
                    self._status_last_sig = sig
                self._status_caught_once = True
                self._status_last_catchup_mono = now
        if rm is not None:
            _projector, query = rm
            cursor: str | None = None
            pages = 0
            while pages < _STATUS_MAX_PAGES:
                pages += 1
                with self._readmodel_query_lock:
                    try:
                        view = query.list_sessions(limit=_STATUS_PAGE_LIMIT, cursor=cursor)
                    except Exception:  # noqa: BLE001 - 派生读面降级
                        view = None
                if not isinstance(view, dict):
                    break
                chunk = view.get("sessions")
                if isinstance(chunk, list):
                    for row in chunk:
                        if not isinstance(row, dict):
                            continue
                        sid = row.get("session_id")
                        if isinstance(sid, str) and sid:
                            rows[sid] = {"session_id": sid, "state": row.get("state")}
                cursor = view.get("next_cursor")
                if not cursor:
                    break
        with self._lock:
            for sid, meta in self._meta.items():
                if sid not in rows:
                    rows[sid] = {"session_id": sid, "state": meta.state}
        return list(rows.values())

    def _refresh_state(self, meta: SessionMeta) -> None:
        try:
            status, payload = self._http(meta.shard_id, "GET",
                                         f"/session/{meta.session_id}/state", timeout=5.0)
        except ExecutionError:
            return
        if status < 400:
            self._sync(meta, payload)

    # -------------------------------------------------------- readmodel read path
    def _readmodel_db_path(self) -> str | None:
        """解析真相库路径（readmodel 与账本同库）。不可解析 → None（降级旧路径）。"""
        for name in ("EUREKA_READMODEL_DB", "EUREKA_TRUTH_DB"):
            raw = (os.environ.get(name) or "").strip()
            if raw and os.path.exists(raw):
                return raw
        candidate = getattr(self.port, "db_path", None)
        if isinstance(candidate, str) and candidate and os.path.exists(candidate):
            return candidate
        return None

    def _ensure_readmodel(self):
        """惰性构造 (projector, query)；失败/关闭 → None（fail-open 旧路径）。"""
        if not self._readmodel_enabled or self._readmodel_failed:
            return None
        with self._readmodel_lock:
            if self._readmodel is not None:
                return self._readmodel
            db_path = self._readmodel_db_path()
            if not db_path:
                return None
            try:
                # 与 event.* 相同的三命名空间导入面（随启动方式变化）。
                try:
                    from modules.模块i_EurekaProkaryon.readmodel.projector import (
                        ReadModelProjector,
                    )
                    from modules.模块i_EurekaProkaryon.readmodel.query import ReadModelQuery
                except ImportError:
                    try:
                        from 模块i_EurekaProkaryon.readmodel.projector import (  # type: ignore
                            ReadModelProjector,
                        )
                        from 模块i_EurekaProkaryon.readmodel.query import (  # type: ignore
                            ReadModelQuery,
                        )
                    except ImportError:
                        from readmodel.projector import ReadModelProjector  # type: ignore
                        from readmodel.query import ReadModelQuery  # type: ignore
                projector = ReadModelProjector(db_path)
                query = ReadModelQuery(db_path)
            except Exception as exc:  # noqa: BLE001 - 派生读面不得反噬请求路径
                self._readmodel_last_error = f"init:{type(exc).__name__}:{exc}"
                self._readmodel_failed = True
                return None
            self._readmodel = (projector, query)
            return self._readmodel

    def _readmodel_catch_up(self):
        """把账本新事件补进 rm_*（节流单飞）；返回 (projector, query) 或 None。

        读模型是**派生**面：catch_up 失败只记录并降级（不抛给请求路径）。
        """
        rm = self._ensure_readmodel()
        if rm is None:
            return None
        projector, _query = rm
        now = time.monotonic()
        with self._readmodel_lock:
            # D3（L-FixP）：账本前进信号门——账本 MAX(rowid) 未变且 db 路径未变时跳过
            # 全量 catch_up（list/state/message 不再每次越过节流就全扫）。
            # sig 取 catch_up **之前**的值：catch_up 期间新到的事件不会被误判为已投影
            # （下次 MAX 前进会再 catch_up，最坏多扫一次，语义安全）。
            db_path = self._readmodel_db_path()
            sig = self._readmodel_ledger_sig()
            if (sig is not None and self._rm_last_sig is not None
                    and self._rm_last_sig == sig and self._rm_last_sig_db == db_path):
                return rm
            if (now - self._readmodel_last_catchup) < self._readmodel_min_interval_s:
                return rm
            self._readmodel_last_catchup = now
            started = time.perf_counter()
            try:
                result = projector.catch_up()
            except Exception as exc:  # noqa: BLE001 - 派生读面降级
                self._readmodel_last_error = f"catch_up:{type(exc).__name__}:{exc}"
                self._readmodel_catchup_failed = True
                self._readmodel_last_catchup_error = self._readmodel_last_error
                self._readmodel_last_ms = (time.perf_counter() - started) * 1000.0
                return rm
            self._readmodel_catchup_failed = False
            self._readmodel_last_catchup_error = None
            self._readmodel_last_ms = (time.perf_counter() - started) * 1000.0
            if sig is not None:
                self._rm_last_sig = sig
                self._rm_last_sig_db = db_path
            self._readmodel_catchup_rounds += 1
            self._readmodel_applied_total += int(result.get("applied", 0))
            self._readmodel_skipped_total += int(result.get("skipped_out_of_order", 0))
        return rm

    def readmodel_state(self, session_id: str) -> dict | None:
        """热读单会话状态（派生视图；**非权威**，不用于终止/lease 裁决）。"""
        rm = self._readmodel_catch_up()
        if rm is None:
            return None
        _projector, query = rm
        with self._readmodel_query_lock:
            try:
                return query.get_state(session_id)
            except Exception as exc:  # noqa: BLE001
                self._readmodel_last_error = f"query_state:{type(exc).__name__}:{exc}"
                return None

    def _readmodel_messages(self, session_id: str, after_seq: int, limit: int) -> dict | None:
        """取历史（派生视图）：catch_up 后经 rm_message/rm_part 只读查询。"""
        rm = self._readmodel_catch_up()
        if rm is None:
            return None
        _projector, query = rm
        with self._readmodel_query_lock:
            try:
                return query.list_messages(session_id, after_seq=after_seq, limit=limit)
            except Exception as exc:  # noqa: BLE001
                self._readmodel_last_error = f"query_messages:{type(exc).__name__}:{exc}"
                return None

    def readmodel_stats(self) -> dict:
        return {
            "enabled": bool(self._readmodel_enabled),
            "available": self._readmodel is not None,
            "db_path": self._readmodel_db_path(),
            "catchup_rounds": int(self._readmodel_catchup_rounds),
            "applied_total": int(self._readmodel_applied_total),
            "skipped_total": int(self._readmodel_skipped_total),
            "last_catchup_ms": round(self._readmodel_last_ms, 3),
            "last_error": self._readmodel_last_error,
        }

    # ------------------------------------------------- durable read fallback
    # BP-1（F702 S2 root-fix）：核重启 / shard 淘汰后内存 `_meta` 丢失，plain 读路径回落
    # 持久面（账本 `session.created` + 已物化 rm_*）。**只读**：不改写路径 `_meta_of` 语义，
    # 不写终态（不调 `_recover` / `request_terminal`）。
    def _durable_has_session_evidence(self) -> bool | None:
        """账本是否存在 `session.created` 行（只读健康信号）；不可判定返回 ``None``。"""
        db_path = self._readmodel_db_path()
        if not db_path:
            return None
        conn = None
        try:
            conn = self._open_readmodel_readonly(db_path)
            row = conn.execute(
                "SELECT 1 FROM event WHERE type = ? LIMIT 1",
                ("session.created",),
            ).fetchone()
            return row is not None
        except Exception:  # noqa: BLE001 - 探测失败 → 不可判定（fail-closed 方向）
            return None
        finally:
            if conn is not None:
                try:
                    conn.close()
                except Exception:  # noqa: BLE001 - 关闭失败忽略
                    pass

    def _durable_created_event(self, session_id: str) -> dict | None:
        """账本首事件是否为 `session.created`（账本为权威；异常按「不存在」返回 None）。"""
        try:
            rows = self.port.fetch_events(session_id=session_id, after_seq=-1, limit=1)
        except Exception:  # noqa: BLE001 - 读面异常不得反噬（按不存在处理）
            return None
        if not rows or not isinstance(rows[0], dict):
            return None
        first = rows[0]
        return first if first.get("type") == "session.created" else None

    def _durable_created(self, session_id: str) -> bool:
        return self._durable_created_event(session_id) is not None

    def _durable_binding(self, session_id: str) -> dict:
        """durable 绑定投影（类型索引 O(1) 取每 type 最新，不扫事件流；异常按无绑定）。"""
        try:
            events = _port_latest_events_by_type(
                self.port, session_id, ("session.agent.bound", "session.model.selected"))
            self._note_read_rows(len(events))
        except Exception:  # noqa: BLE001
            return {}
        return _project_binding(events)

    @staticmethod
    def _durable_created_model(data: dict) -> dict | None:
        """从 ``session.created`` 出生事实取模型（``{provider, model_id}``）；无 → None。

        binding（``session.model.selected``）缺失时的读面 fallback。接受两种形状：
        ``data.info.model = {id|modelID|model_id, providerID|provider}`` 与
        ``data.model_provider`` / ``data.model_id``（fork 会话无绑定事件时依赖此源）。
        **不伪造**：两源皆空 → None，读面保持 null。
        """
        if not isinstance(data, dict):
            return None
        info = data.get("info") if isinstance(data.get("info"), dict) else {}
        info_model = info.get("model") if isinstance(info.get("model"), dict) else {}
        provider = info_model.get("providerID") or info_model.get("provider") \
            or data.get("model_provider")
        model_id = info_model.get("id") or info_model.get("modelID") \
            or info_model.get("model_id") or data.get("model_id")
        if isinstance(provider, str) and provider and \
                isinstance(model_id, str) and model_id:
            return {"provider": provider, "model_id": model_id}
        return None

    def _resolved_frame_model(self, binding: dict, data: dict) -> dict | None:
        """durable frame 模型：binding 优先，缺失回退 ``session.created`` 出生事实。"""
        binding_model = binding.get("model")
        if isinstance(binding_model, dict) and binding_model.get("provider") \
                and binding_model.get("model_id"):
            return dict(binding_model)
        fallback = self._durable_created_model(data)
        if fallback is not None:
            return fallback
        # 保留旧行为：binding 即便非完整 dict 也原样返回（不臆造）。
        return dict(binding_model) if isinstance(binding_model, dict) else None

    @staticmethod
    def _apply_view_to_meta(meta: SessionMeta, view: dict) -> None:
        if not isinstance(view, dict):
            return
        state = view.get("state")
        if isinstance(state, str) and state in (_IDLE, _BUSY, _TERMINAL):
            meta.state = state
        if isinstance(view.get("version"), int) and not isinstance(view.get("version"), bool):
            meta.version = int(view["version"])
        if isinstance(view.get("seq"), int) and not isinstance(view.get("seq"), bool):
            meta.seq = int(view["seq"])
        for key in ("terminal_reason", "last_status_reason", "terminal_event_id",
                    "terminal_error_code"):
            if key in view:
                setattr(meta, key, view.get(key))
        if isinstance(view.get("updated_at_ms"), int) and not isinstance(
                view.get("updated_at_ms"), bool):
            meta.updated_at_ms = int(view["updated_at_ms"])
        lifecycle = view.get("lifecycle")
        if isinstance(lifecycle, str) and lifecycle:
            meta.lifecycle = lifecycle
        if "liveness" in view:
            lv = view.get("liveness")
            meta.liveness = lv if lv in ("active", "suspended", "stalled") else None
        if "suspend_kind" in view:
            sk = view.get("suspend_kind")
            meta.suspend_kind = sk if sk in ("task", "question", "io", "phase") else None
        if ("run_start_seq" in view
                and isinstance(view.get("run_start_seq"), int)
                and not isinstance(view.get("run_start_seq"), bool)):
            meta.run_start_seq = int(view["run_start_seq"])
        if "terminal_resumable" in view:
            raw = view.get("terminal_resumable")
            if isinstance(raw, bool):
                meta.terminal_resumable = raw
            elif isinstance(raw, int) and raw in (0, 1):
                meta.terminal_resumable = bool(raw)
            elif raw is None:
                meta.terminal_resumable = None

    @staticmethod
    def _read_meta_same_seq(view_seq: int | None, cached_seq) -> bool:
        """G1：缓存新鲜度比较——cached_seq 缺失时不得把新出现的 rm seq 判 same。"""
        if cached_seq is None:
            return view_seq is None
        if view_seq is None:
            return True  # rm 暂不可用：TTL 内回落已缓存（R-A02 安全回落）
        try:
            return int(view_seq) == int(cached_seq)
        except (TypeError, ValueError):
            return False

    @staticmethod
    def _is_kernel_session_id(session_id: object) -> bool:
        """核会话 id 形态（``ses_`` 前缀）；cherry 行 id（``session_...``）不是核 id。"""
        return isinstance(session_id, str) and session_id.startswith("ses_")

    def _session_exists_cheap_compute(self, session_id: str) -> bool:
        """存在性探针计算体（调用方已做 per-session single-flight）。"""
        try:
            if self._durable_created_event(session_id) is not None:
                return True
        except Exception:  # noqa: BLE001 - 账本不可读 → 保守交由旧路径
            return True
        rm = self._ensure_readmodel()
        if rm is None:
            return False
        _projector, query = rm
        with self._readmodel_query_lock:
            try:
                return query.get_state(session_id) is not None
            except Exception:  # noqa: BLE001 - 只读面异常 → 保守交由旧路径
                return True

    def _session_exists_cheap(self, session_id: str) -> bool:
        """无 catch_up 的 O(1) 存在性探针（只读 rm_session 或账本出生事实）。

        对非核 id / 不存在 id 快速返回 False，避免把 404 洪水送进 readmodel catch_up；
        读面异常时保守返回 True（交由旧路径判定，不误杀 durable-only 会话语义）。
        并发同 id 走 single-flight：只一个 owner 查账本，其余等待同一结果。
        """
        if not self._is_kernel_session_id(session_id):
            return False
        inflight = getattr(self, "_session_exists_inflight", None)
        owner = True
        flight: dict | None = None
        if inflight is not None and self._lock is not None:
            with self._lock:
                flight = inflight.get(session_id)
                if flight is None:
                    flight = {"event": threading.Event(), "result": None}
                    inflight[session_id] = flight
                    owner = True
                else:
                    owner = False
        if not owner and flight is not None:
            flight["event"].wait(timeout=2.0)
            result = flight.get("result")
            return bool(result) if result is not None else True
        try:
            result = self._session_exists_cheap_compute(session_id)
            if flight is not None:
                flight["result"] = result
            return result
        finally:
            if flight is not None:
                if inflight is not None:
                    with self._lock:
                        if inflight.get(session_id) is flight:
                            inflight.pop(session_id, None)
                flight["event"].set()

    def _meta_for_read(self, session_id: str) -> SessionMeta | None:
        """读路径用 meta：内存（含 shard 发现）优先；缺失时按 durable 事实合成**只读** meta。

        合成 meta `shard_id=""` / `recovered_from="durable"`（无 shard 归属，调用方须走
        durable frame / replay，不得 `_recover`）；无 durable 事实 → None。
        2026-12-15 W1/G1/G2/G3：合成结果缓存回 ``self._meta``（失效 = rm seq 前进 / TTL）；
        per-session single-flight + 有界容量；重复读不再重复拉 binding/created。
        Leaf K：内存 miss 的非核 id / 无任何持久事实 id 快速返回 None（不触达
        discover/readmodel_state/catch_up）；404 洪水不再压到投影写锁队列。
        """
        inflight_map = getattr(self, "_read_meta_inflight", None)
        view: dict = {}
        view_seq: int | None = None
        for attempt in range(2):
            now = time.monotonic()
            with self._lock:
                meta = self._meta.get(session_id)
                aux = self._read_meta_aux.get(session_id)
            if meta is not None and meta.recovered_from != "durable":
                return meta
            if not self._is_kernel_session_id(session_id):
                return None
            self.discover_shard_sessions()
            with self._lock:
                meta = self._meta.get(session_id)
                aux = self._read_meta_aux.get(session_id)
            if meta is not None and meta.recovered_from != "durable":
                return meta
            cached_durable = (
                meta is not None
                and meta.recovered_from == "durable"
                and isinstance(aux, dict)
            )
            if not cached_durable and not self._session_exists_cheap(session_id):
                return None
            view = self.readmodel_state(session_id) or {}
            view_seq_raw = view.get("seq")
            view_seq = (int(view_seq_raw) if isinstance(view_seq_raw, int)
                        and not isinstance(view_seq_raw, bool) else None)
            if meta is not None and meta.recovered_from == "durable" \
                    and isinstance(aux, dict):
                try:
                    fetched_mono = float(aux.get("fetched_mono", 0.0))
                    cached_seq = aux.get("view_seq")
                    fresh = (now - fetched_mono) < self._read_meta_ttl_s
                    if fresh and self._read_meta_same_seq(view_seq, cached_seq):
                        self._apply_view_to_meta(meta, view)
                        return meta
                except (TypeError, ValueError):
                    pass
            # G2：per-session single-flight（等 owner 填充后重试缓存读）。
            owner = False
            waiter = None
            with self._lock:
                meta = self._meta.get(session_id)
                aux = self._read_meta_aux.get(session_id)
                if meta is not None and meta.recovered_from != "durable":
                    return meta
                if meta is not None and meta.recovered_from == "durable" \
                        and isinstance(aux, dict):
                    try:
                        fetched_mono = float(aux.get("fetched_mono", 0.0))
                        cached_seq = aux.get("view_seq")
                        fresh = (time.monotonic() - fetched_mono) < self._read_meta_ttl_s
                        if fresh and self._read_meta_same_seq(view_seq, cached_seq):
                            self._apply_view_to_meta(meta, view)
                            return meta
                    except (TypeError, ValueError):
                        pass
                if inflight_map is not None and self._lock is not None:
                    ev = inflight_map.get(session_id)
                    if ev is None:
                        ev = threading.Event()
                        inflight_map[session_id] = ev
                        owner = True
                    else:
                        waiter = ev
                else:
                    owner = True
            if waiter is not None:
                waiter.wait(timeout=2.0)
                if attempt == 0:
                    continue
                with self._lock:
                    meta = self._meta.get(session_id)
                if meta is not None and meta.recovered_from == "durable":
                    self._apply_view_to_meta(meta, view)
                return meta
            try:
                created = self._durable_created_event(session_id)
                if created is None:
                    with self._lock:
                        meta = self._meta.get(session_id)
                    if meta is not None and meta.recovered_from == "durable":
                        return meta
                    return None
                data = created.get("data") if isinstance(created.get("data"), dict) else {}
                info = data.get("info") if isinstance(data.get("info"), dict) else {}
                info_model = info.get("model") if isinstance(info.get("model"), dict) else {}
                binding = self._durable_binding(session_id)
                model = {
                    "provider": str(info_model.get("providerID")
                                    or data.get("model_provider") or ""),
                    "model_id": str(info_model.get("id") or data.get("model_id") or ""),
                }
                model.update(binding.get("model") or {})
                lifecycle = view.get("lifecycle")
                tr_raw = view.get("terminal_resumable")
                tr = (tr_raw if isinstance(tr_raw, bool)
                      else (bool(tr_raw) if isinstance(tr_raw, int) and tr_raw in (0, 1)
                            else None))
                lv_raw = view.get("liveness")
                lv = lv_raw if lv_raw in ("active", "suspended", "stalled") else None
                sk_raw = view.get("suspend_kind")
                sk = sk_raw if sk_raw in ("task", "question", "io", "phase") else None
                view_run_start = view.get("run_start_seq")
                run_start_seq = (int(view_run_start)
                                 if isinstance(view_run_start, int)
                                 and not isinstance(view_run_start, bool)
                                 else int(data.get("run_start_seq") or 0))
                synthesized = SessionMeta(
                    session_id=session_id,
                    agent=str(binding.get("agent") or data.get("agent") or ""),
                    model=model,
                    variant=binding.get("variant"),
                    created_at_ms=int(data.get("created_at_ms")
                                      or created.get("appended_at_ms") or 0),
                    shard_id="",
                    state=str(view.get("state") or _IDLE),
                    version=int(view.get("version") or 0),
                    seq=view_seq if view_seq is not None else -1,
                    terminal_reason=view.get("terminal_reason"),
                    last_status_reason=view.get("last_status_reason"),
                    terminal_event_id=view.get("terminal_event_id"),
                    terminal_error_code=view.get("terminal_error_code"),
                    updated_at_ms=int(view.get("updated_at_ms") or 0),
                    recovered_from="durable",
                    title=str(data.get("title") or ""),
                    parent_id=str(data.get("parentID") or ""),
                    metadata=dict(data.get("metadata"))
                    if isinstance(data.get("metadata"), dict) else {},
                    repo_root=_workspace_root_from_created_data(data),
                    workspace_root_default=_default_workspace_root(
                        getattr(self, "config", None)),
                    run_start_seq=run_start_seq,
                    lifecycle=lifecycle if isinstance(lifecycle, str) else None,
                    liveness=lv,
                    suspend_kind=sk,
                    terminal_resumable=tr,
                )
                with self._lock:
                    self._meta[session_id] = synthesized
                    self._read_meta_aux[session_id] = {
                        "created": created,
                        "binding": binding,
                        "fetched_mono": now,
                        "view_seq": view_seq,
                    }
                    pruner = getattr(self, "_prune_read_meta_cache_locked", None)
                    if callable(pruner):
                        pruner()
                return synthesized
            finally:
                if owner and inflight_map is not None and self._lock is not None:
                    with self._lock:
                        ev = inflight_map.pop(session_id, None)
                    if ev is not None:
                        ev.set()
        with self._lock:
            meta = self._meta.get(session_id)
        if meta is not None and meta.recovered_from == "durable":
            self._apply_view_to_meta(meta, view)
        return meta

    def _durable_state_frame(self, session_id: str, *,
                             meta: SessionMeta | None = None) -> dict:
        """durable 只读状态 frame（与 `SessionMeta.frame()` 同形）。

        优先 rm_*（`readmodel_state`）；readmodel 不可用 → 按账本 head/类型索引构造最小
        frame（不扫全史）；无 durable 事实 → `EUREKA_SESSION_NOT_FOUND`（保持 404）。
        **不写终态**。W1：复用 `_meta_for_read` 缓存，去掉重复 `_durable_binding` 取数。
        """
        with self._lock:
            cached_meta = meta if meta is not None else self._meta.get(session_id)
            aux = self._read_meta_aux.get(session_id)
        view = self.readmodel_state(session_id)
        created = aux.get("created") if isinstance(aux, dict) else None
        if not isinstance(created, dict):
            created = self._durable_created_event(session_id)
        if view is None and created is None:
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
        data = created.get("data") if isinstance(created, dict) and isinstance(
            created.get("data"), dict) else {}
        if cached_meta is not None and cached_meta.recovered_from == "durable":
            binding_agent = cached_meta.agent or data.get("agent") or None
            frame_model = (dict(cached_meta.model)
                           if isinstance(cached_meta.model, dict) and cached_meta.model
                           else self._resolved_frame_model({}, data))
            binding_variant = cached_meta.variant
            title = cached_meta.title or data.get("title") or None
            parent_id = cached_meta.parent_id or data.get("parentID") or None
            metadata = (dict(cached_meta.metadata) if cached_meta.metadata
                        else (dict(data.get("metadata"))
                              if isinstance(data.get("metadata"), dict) else None))
        else:
            binding = (aux.get("binding") if isinstance(aux, dict)
                       and isinstance(aux.get("binding"), dict) else None)
            if binding is None:
                binding = self._durable_binding(session_id) if created is not None else {}
            binding_agent = binding.get("agent") or data.get("agent") or None
            # 模型：binding（session.model.selected）优先；缺失回退 session.created 出生事实
            # （fork 会话无绑定事件时读面不丢模型——压缩 400 的根因修复点）。
            frame_model = self._resolved_frame_model(binding, data)
            binding_variant = binding.get("variant")
            title = data.get("title") or None
            parent_id = data.get("parentID") or None
            metadata = (dict(data.get("metadata"))
                        if isinstance(data.get("metadata"), dict) else None)
        if view is not None:
            tr_raw = view.get("terminal_resumable")
            if isinstance(tr_raw, bool):
                tr_val = tr_raw
            elif isinstance(tr_raw, int) and tr_raw in (0, 1):
                tr_val = bool(tr_raw)
            else:
                tr_val = None
            v_lifecycle = view.get("lifecycle")
            if not (isinstance(v_lifecycle, str) and v_lifecycle):
                v_lifecycle = (view.get("terminal_reason")
                               if str(view.get("state") or "") == _TERMINAL else None)
            lv_raw = view.get("liveness")
            lv_val = lv_raw if lv_raw in ("active", "suspended", "stalled") else None
            sk_raw = view.get("suspend_kind")
            sk_val = sk_raw if sk_raw in ("task", "question", "io", "phase") else None
            view_run_start = view.get("run_start_seq")
            if isinstance(view_run_start, int) and not isinstance(view_run_start, bool):
                run_start_seq = int(view_run_start)
            elif cached_meta is not None:
                run_start_seq = int(getattr(cached_meta, "run_start_seq", 0) or 0)
            else:
                run_start_seq = 0
            frame = {
                "session_id": session_id,
                "state": str(view.get("state") or _IDLE),
                "version": int(view.get("version") or 0),
                "seq": int(view["seq"]) if isinstance(view.get("seq"), int) else -1,
                # rm_* 未投影字段（lease / 执行面）——显式 null，不臆造
                "fencing_token": 1,
                "executor_shard_id": None,
                "executor_pid": None,
                "active_message_id": None,
                "terminal_reason": view.get("terminal_reason"),
                "last_status_reason": view.get("last_status_reason"),
                "terminal_event_id": view.get("terminal_event_id"),
                "terminal_error_code": view.get("terminal_error_code"),
                "terminal_transaction_id": None,
                "terminal_accepted_at": None,
                "updated_at_ms": int(view.get("updated_at_ms") or 0),
                # G15：透传 rm 四轴（lifecycle/liveness/suspend_kind/terminal_resumable）
                "lifecycle": v_lifecycle,
                "liveness": lv_val,
                "suspend_kind": sk_val,
                "terminal_resumable": tr_val,
                # 读面委派锚（rm_session 无列）从出生事实补齐（账本权威）。
                "title": title,
                "parentID": parent_id,
                "metadata": metadata,
                "agent": binding_agent,
                "model": frame_model,
                "variant": binding_variant,
                "run_start_seq": run_start_seq,
                # K1a：与活体 SessionMeta.frame 同形（resumable 别名 + run_id 派生 + axes）。
                "resumable": (bool(tr_val) if v_lifecycle == "interrupted" else False),
                "run_id": f"rs{int(run_start_seq)}",
            }
            axes = _canonical_axes_for_frame(frame)
            if axes is not None:
                frame["axes"] = axes
            return frame
        # 无 rm_*：用 head + 类型索引（不扫全史）重组最小 frame。
        try:
            head = _port_latest_event(self.port, session_id)
            latest_rows = _port_latest_events_by_type(
                self.port, session_id,
                ("session.state_changed", "session.status", _TERMINAL_EVENT))
            self._note_read_rows(len(latest_rows) + (1 if head else 0))
        except Exception:  # noqa: BLE001 - 账本不可读：显式不可判定，不伪造状态
            raise ExecutionError("EUREKA_SHARD_DOWN", "账本不可读，状态不可判定",
                                 session_id) from None
        state = _IDLE
        version = 0
        latest_seq = int(created.get("seq") or 0) if isinstance(created, dict) else -1
        updated_at_ms = (int(created.get("appended_at_ms") or data.get("created_at_ms") or 0)
                         if isinstance(created, dict) else 0)
        terminal_reason = None
        terminal_event_id = None
        terminal_error_code = None
        terminal_resumable = None
        last_status_reason = None
        liveness = None
        suspend_kind = None
        if head is not None:
            latest_seq = max(latest_seq, int(head.get("seq", -1)))
            updated_at_ms = max(updated_at_ms, int(head.get("appended_at_ms") or 0))
        for row in latest_rows:
            row_data = row.get("data") if isinstance(row.get("data"), dict) else {}
            if row.get("type") == "session.state_changed":
                candidate = row_data.get("state")
                if candidate in (_IDLE, _BUSY, _TERMINAL):
                    state = candidate
                supplied = row_data.get("version")
                version = int(supplied) if isinstance(supplied, int) else version + 1
            elif row.get("type") == "session.status":
                reason = row_data.get("reason")
                if isinstance(reason, str) and reason:
                    last_status_reason = reason
                status_val = row_data.get("status")
                if status_val in ("busy", "running"):
                    state = _BUSY
                elif status_val == "idle":
                    state = _IDLE
                lv_raw = row_data.get("liveness")
                if lv_raw in ("active", "suspended", "stalled"):
                    liveness = lv_raw
                sk_raw = row_data.get("suspend_kind")
                if sk_raw in ("task", "question", "io", "phase"):
                    suspend_kind = sk_raw
            elif row.get("type") == _TERMINAL_EVENT:
                state = _TERMINAL
                terminal_reason = row_data.get("reason")
                terminal_event_id = row.get("event_id")
                terminal_error_code = row_data.get("error_code")
                raw_res = row_data.get("resumable")
                terminal_resumable = (bool(raw_res) if isinstance(raw_res, bool)
                                      else None)
                liveness = None
                suspend_kind = None
        lifecycle = (terminal_reason if state == _TERMINAL
                     else ("running" if state == _BUSY else "starting"))
        liveness_val = liveness if lifecycle == "running" else None
        suspend_kind_val = (suspend_kind
                            if (lifecycle == "running" and liveness_val == "suspended")
                            else None)
        terminal_resumable_val = (terminal_resumable
                                  if terminal_reason == "interrupted" else None)
        frame = {
            "session_id": session_id,
            "state": state,
            "version": int(version),
            "seq": int(latest_seq),
            "fencing_token": 1,
            "executor_shard_id": None,
            "executor_pid": None,
            "active_message_id": None,
            "terminal_reason": terminal_reason,
            "last_status_reason": last_status_reason,
            "terminal_event_id": terminal_event_id,
            "terminal_error_code": terminal_error_code,
            "terminal_transaction_id": None,
            "terminal_accepted_at": None,
            "updated_at_ms": int(updated_at_ms),
            "lifecycle": lifecycle,
            "liveness": liveness_val,
            "suspend_kind": suspend_kind_val,
            "terminal_resumable": terminal_resumable_val,
            "resumable": (bool(terminal_resumable_val)
                          if lifecycle == "interrupted" else False),
            "title": title,
            "parentID": parent_id,
            "metadata": metadata,
            "agent": binding_agent,
            "model": frame_model,
            "variant": binding_variant,
            "run_start_seq": 0,
            "run_id": "rs0",
        }
        axes = _canonical_axes_for_frame(frame)
        if axes is not None:
            frame["axes"] = axes
        return frame

    # --------------------------------------------------------------- messages
    def messages(self, session_id: str, after_seq: int, limit: int) -> dict:
        if limit < 1 or limit > 200:
            raise ExecutionError("EUREKA_BAD_REQUEST", "limit 必须在 1..200", details={"field": "limit"})
        # BP-1（F702 S2）：内存 meta 缺失时不再直接 404——durable 会话走既有重放
        # （readmodel 优先 / 原始重放兜底）；无 durable 事实（账本无 `session.created`）仍 404。
        # H2（2026-12-08）：readmodel 启用时，live meta（shard 持有）也优先由 readmodel
        # 提供历史读面——shard 仅投影 text parts，tool/reasoning 缺失导致重启后不一致；
        # readmodel 投影为空 → 回退既有 shard 转发（保实时新消息可见）。
        normalize = False
        if self._readmodel_enabled:
            normalize = True
            meta = self._meta_for_read(session_id)
            if meta is None:
                if not self._durable_created(session_id):
                    raise ExecutionError("EUREKA_SESSION_NOT_FOUND", "session 不存在", session_id)
                return self._normalize_messages_view(
                    self._replay_messages(session_id, after_seq, limit))
            if meta.recovered_from == "durable":
                return self._normalize_messages_view(
                    self._replay_messages(session_id, after_seq, limit))
            rm_view = self._readmodel_messages(session_id, after_seq, limit)
            if rm_view is not None and rm_view.get("messages"):
                return self._normalize_messages_view(rm_view)
        else:
            meta = self._meta_of(session_id)
        if not self._shard_dead(meta):
            status, payload = self._http(meta.shard_id, "GET",
                                         f"/session/{session_id}/message?after_seq={int(after_seq)}"
                                         f"&limit={int(limit)}", timeout=5.0)
            if status < 400:
                return self._normalize_messages_view(payload) if normalize else payload
            if status != 404:
                self._fail(status, payload, session_id)
        replay = self._replay_messages(session_id, after_seq, limit)
        return self._normalize_messages_view(replay) if normalize else replay

    @staticmethod
    def _normalize_messages_view(view: dict) -> dict:
        """HTTP 展示投影归一化（只改返回视图，不改 readmodel / 存储）。

        - ``next_cursor``：int（非 bool）→ str；str/None 原样；其余非法 → None。
        - user/assistant 消息 ``parts`` 无 text part 且 ``content`` 非空 str → 头部补 text part。
        - 若 ``content`` 空/None：从 ``message.data.parts``（list[dict]）中取
          ``type=="text"`` 的 ``text``（或 ``data.text``）拼成正文再补 text part；
          只认 text，不把 tool 内容当正文（2026-12-16 live 复核：生产 message.user
          事件 ``text=None``、正文在 ``data.parts``，fork child 首条 user 读面空白）。

        旧表述引文（2026-12-08 原契约）：「- user 消息 ``parts`` 无 text part 且 ``content``
        非空 str → 头部补 text part。幂等：已有 text part / 非 user / 空 content 一律不动
        （不伪造）。」
        改理由（2026-12-16 live 复核）：durable-only fork 只复制 message.assistant 等终态
        事件，readmodel rm_part 无 text/reasoning part，而 rm_message.content 有正文；仅给
        user 补 text part 会让 TUI/parts 读面丢失全部 assistant 正文（4 条共 5,725 字符）。
        仍只改返回视图；已有 text part / 其它角色 / 无正文一律不动（不伪造）。
        """
        if not isinstance(view, dict):
            return view
        out = dict(view)
        cursor = out.get("next_cursor")
        if isinstance(cursor, bool):
            out["next_cursor"] = None
        elif isinstance(cursor, int):
            out["next_cursor"] = str(int(cursor))
        elif isinstance(cursor, str) or cursor is None:
            out["next_cursor"] = cursor
        else:
            out["next_cursor"] = None
        messages = out.get("messages")
        if isinstance(messages, list):
            out["messages"] = [
                RouterService._normalize_message(msg) for msg in messages
            ]
        return out

    @staticmethod
    def _normalize_message(message: dict) -> dict:
        if not isinstance(message, dict) or message.get("role") not in ("user", "assistant"):
            return message
        parts = message.get("parts")
        parts = list(parts) if isinstance(parts, list) else []
        if any(isinstance(part, dict) and part.get("type") == "text" for part in parts):
            return message
        content = message.get("content")
        text = content if isinstance(content, str) and content.strip() else ""
        if not text:
            # 2026-12-16：content 空/None 时回退 message.data.parts（生产 message.user
            # 仅在 data.parts 携带正文；只认 type=="text"，杜绝 tool 内容混入）。
            data = message.get("data")
            data_parts = data.get("parts") if isinstance(data, dict) else None
            if isinstance(data_parts, list):
                chunks: list[str] = []
                for part in data_parts:
                    if not isinstance(part, dict) or part.get("type") != "text":
                        continue
                    ptext = part.get("text")
                    if not isinstance(ptext, str):
                        pdata = part.get("data")
                        ptext = pdata.get("text") if isinstance(pdata, dict) else None
                    if isinstance(ptext, str) and ptext:
                        chunks.append(ptext)
                text = "".join(chunks)
        if not isinstance(text, str) or not text.strip():
            return message
        filled = dict(message)
        filled["parts"] = [
            {"part_id": f"prt_content_{message.get('seq')}", "type": "text",
             "data": {"text": text}}
        ] + parts
        return filled

    def _replay_messages(self, session_id: str, after_seq: int, limit: int) -> dict:
        # C2 / G14：取历史优先走 readmodel（catch_up + rm_* 只读查询，热读 ≤1ms 量级）；
        # 不可用 / 异常 / 关闭 → 原样回退旧原始重放（fail-open，不改既有语义）。
        rm_view = self._readmodel_messages(session_id, after_seq, limit)
        if rm_view is not None:
            return rm_view
        events = _port_fetch_events_paged(self.port, session_id, after_seq=-1, max_events=5000)
        self._note_read_rows(len(events))
        if len(events) >= 5000:
            self._metric_inc("read_over_budget_total")
        self._note_terminal_events(events)
        nodes: list[dict] = []
        assistant: dict | None = None
        for row in events:
            data = row.get("data") or {}
            if row.get("type") == "message.user":
                assistant = None
                nodes.append({
                    "message_id": data.get("message_id") or "",
                    "role": "user",
                    "seq": int(row["seq"]),
                    "created_at_ms": int(row["appended_at_ms"]),
                    "parts": [{"part_id": f"prt_{row['seq']:08d}", "type": "text",
                               "data": {"text": data.get("text")}}],
                })
            elif row.get("type") == "part.text.delta":
                if assistant is None:
                    assistant = {"message_id": f"msg_assist_{row['seq']:08d}",
                                 "role": "assistant", "seq": int(row["seq"]),
                                 "created_at_ms": int(row["appended_at_ms"]), "parts": []}
                    nodes.append(assistant)
                assistant["parts"].append({"part_id": f"prt_{row['seq']:08d}", "type": "text",
                                           "data": {"text": data.get("text"),
                                                    "step": data.get("step")}})
        nodes = [node for node in nodes if int(node["seq"]) > int(after_seq)]
        nodes.sort(key=lambda node: int(node["seq"]))
        page = nodes[:limit]
        next_cursor = str(int(page[-1]["seq"])) if len(nodes) > limit and page else None
        return {"session_id": session_id, "messages": page, "next_cursor": next_cursor}

    # ------------------------------------------------------------------- list
    # ----------------------------------------------------------------- adopt
    def adopt_session(self, body: Any) -> tuple[int, dict]:
        """F701-a Fork-C=A：读路径按需复活（核重启后 root 读取）。

        - 幂等：会话已在 shard runtime → 返回当前帧（不重复写）；
        - durable 检查：账本无 `session.created` → EUREKA_SESSION_NOT_FOUND（404，不凭空造）；
        - 复活：重建 meta → 向目标 shard `POST /session/adopt`（从账本重建，不重写历史）；
        - 只由读路径触发；失败显式 404/503，不伪装 200 空。
        """
        self.notify_event_activity()
        if not isinstance(body, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "请求体必须是 JSON object")
        session_id = body.get("session_id")
        if not isinstance(session_id, str) or not SESSION_RE.match(session_id):
            raise ExecutionError("EUREKA_BAD_REQUEST", "session_id 格式非法",
                                 details={"field": "session_id"})
        with self._lock:
            meta = self._meta.get(session_id)
        if meta is not None and not self._shard_dead(meta):
            try:
                status, payload = self._http(meta.shard_id, "GET",
                                             f"/session/{session_id}", timeout=5.0)
                if status < 400:
                    self._sync(meta, payload)
                    return 200, meta.frame()
            except ExecutionError:
                pass
        # durable 存在性检查（只信出生事实 session.created；O(1) limit=1，不扫全史）
        created = self._durable_created_event(session_id)
        if created is None:
            raise ExecutionError("EUREKA_SESSION_NOT_FOUND",
                                 "adopt: 账本中不存在该会话（拒绝凭空创建）", session_id)
        created_data = created.get("data") or {}
        if meta is not None and not self._shard_dead(meta):
            target = meta.shard_id
        else:
            target = self.pool.place(session_id)
        # f45 P6：绑定以 durable 事件为准（类型索引 O(1)，不信任 body）。
        if meta is not None:
            self._resolve_meta_shard(meta)
        binding = self._durable_binding(session_id)
        if meta is None:
            info = created_data.get("info") if isinstance(created_data.get("info"), dict) else {}
            info_model = info.get("model") if isinstance(info.get("model"), dict) else {}
            base_model = {
                "provider": str(info_model.get("providerID")
                                or created_data.get("model_provider") or "unknown"),
                "model_id": str(info_model.get("id")
                                or created_data.get("model_id") or "unknown"),
            }
            base_model.update(binding.get("model") or {})
            meta = SessionMeta(
                session_id=session_id,
                agent=str(binding.get("agent")
                          or created_data.get("agent") or "eureka"),
                model=base_model,
                created_at_ms=int(created.get("appended_at_ms", int(time.time() * 1000))),
                shard_id=target,
                title=str(created_data.get("title") or ""),
                parent_id=str(created_data.get("parentID") or ""),
                metadata=dict(created_data.get("metadata"))
                if isinstance(created_data.get("metadata"), dict) else {},
                repo_root=_workspace_root_from_created_data(created_data),
                workspace_root_default=_default_workspace_root(
                    getattr(self, "config", None)),
                variant=binding.get("variant"),
            )
            with self._lock:
                self._meta[session_id] = meta
        else:
            if binding.get("agent"):
                meta.agent = binding["agent"]
            if binding.get("model"):
                meta.model = dict(binding["model"])
            if "variant" in binding:
                meta.variant = binding.get("variant")
        payload = self._adopt(meta, target, mark_adopted=True)
        if meta.recovered_from == "durable":
            meta.recovered_from = None
        with self._lock:
            self._read_meta_aux.pop(session_id, None)
        return 200, payload

    def _meta_list_row(self, meta: SessionMeta) -> dict:
        """列表行（有效 workspace_root 以本 router 配置默认根为兜底）。"""
        row = meta.list_row()
        row["workspace_root"] = _effective_workspace_root(
            getattr(meta, "metadata", None), getattr(meta, "repo_root", ""),
            getattr(meta, "workspace_root_default", "")
            or _default_workspace_root(getattr(self, "config", None)))
        return row

    def _router_default_workspace_root(self) -> str:
        return _default_workspace_root(getattr(self, "config", None))

    def _durable_only_workspace_root(self, session_id: str, default_root: str) -> str:
        """readmodel/durable-only 会话的有效 workspace_root（durable created → 默认根）。"""
        created = self._durable_created_event(session_id)
        data = created.get("data") if isinstance(created, dict) else None
        return _effective_workspace_from_created_data(data, default_root)

    def _resolve_durable_row_workspace(self, row: dict, session_id: str,
                                       default_root: str) -> str:
        existing = row.get("workspace_root")
        if isinstance(existing, str) and existing.strip():
            return existing
        return self._durable_only_workspace_root(session_id, default_root)

    def _readmodel_enumerate_all_sessions(self) -> list[dict] | None:
        """readmodel 全量枚举（翻完所有页）；不可用/异常/形状漂移/超页 → ``None``。"""
        rm = self._readmodel_catch_up()
        if rm is None:
            return None
        _projector, query = rm
        rows: list[dict] = []
        seen: set = set()
        cur: str | None = None
        with self._readmodel_query_lock:
            for _page in range(_SESSION_LIST_FULL_MAX_PAGES):
                try:
                    view = query.list_sessions(
                        state=None, limit=_SESSION_LIST_FULL_PAGE_LIMIT,
                        cursor=cur, start=None)
                except Exception as exc:  # noqa: BLE001 - 派生读面不得反噬请求路径
                    self._readmodel_last_error = (
                        f"query_list_all:{type(exc).__name__}:{exc}")
                    return None
                if not isinstance(view, dict) or not isinstance(view.get("sessions"), list):
                    self._readmodel_last_error = "query_list_all:shape"
                    return None
                page_rows = view.get("sessions") or []
                if not page_rows:
                    return rows
                for row in page_rows:
                    if not isinstance(row, dict):
                        continue
                    sid = row.get("session_id")
                    if isinstance(sid, str) and sid:
                        if sid in seen:
                            continue
                        seen.add(sid)
                    rows.append(row)
                next_cursor = view.get("next_cursor")
                if not isinstance(next_cursor, str) or not next_cursor:
                    return rows
                if next_cursor == cur:
                    return rows
                cur = next_cursor
        self._readmodel_last_error = (
            f"query_list_all:max_pages:{_SESSION_LIST_FULL_MAX_PAGES}")
        return None

    def _all_session_rows_for_workspace_filter(self) -> list[dict]:
        """过滤候选全集：readmodel/durable 全量枚举 ∪ 内存 ``_meta``；各自带有效 workspace。

        readmodel 不可用/异常 → 回落内存 ``_meta`` 行（既有语义，不静默空表冒充）。
        """
        default_root = self._router_default_workspace_root()
        with self._lock:
            meta_items = list(self._meta.items())
        meta_map = {sid: self._meta_list_row(meta) for sid, meta in meta_items}
        rm_rows = self._readmodel_enumerate_all_sessions()
        if rm_rows is None:
            return list(meta_map.values())
        rows: list[dict] = []
        seen: set = set()
        for row in rm_rows:
            sid = row.get("session_id")
            if not isinstance(sid, str) or not sid:
                continue
            seen.add(sid)
            core = meta_map.get(sid)
            if core is not None:
                merged = dict(row)
                for key in ("title", "parentID", "metadata", "run_start_seq", "run_id",
                            "executor_shard_id", "workspace_root"):
                    merged[key] = core.get(key)
                rows.append(merged)
            else:
                merged = dict(row)
                merged["workspace_root"] = self._resolve_durable_row_workspace(
                    row, sid, default_root)
                rows.append(merged)
        for sid, core in meta_map.items():
            if sid not in seen:
                rows.append(core)
        return rows

    def list_sessions(self, cursor: str | None, limit: int, state_filter: str | None,
                      workspace_root: str | None = None) -> dict:
        if limit < 1 or limit > 200:
            raise ExecutionError("EUREKA_BAD_REQUEST", "limit 必须在 1..200", details={"field": "limit"})
        if state_filter is not None and state_filter not in (_IDLE, _BUSY, _TERMINAL):
            raise ExecutionError("EUREKA_BAD_REQUEST", "state 过滤值非法", details={"field": "state"})
        # W6-A（add-only）：带 workspace_root 过滤必须先过滤后分页（绕开 readmodel 分页）。
        if workspace_root is not None:
            return self._list_sessions_filtered(cursor, limit, state_filter, workspace_root)
        # P11：先发现 shard 内自建 child，再出列表（否则 /session/status 永远只有父会话）。
        self.discover_shard_sessions()
        # BP-1（F702 S2）：durable 会话枚举优先（`start=0` = 全量 durable + 内存行字段补齐）；
        # readmodel 关闭 / 不可用 → None → 回落下方旧内存路径（逐字保留）。
        view = self._readmodel_list_sessions(cursor, limit, state_filter, 0)
        if view is not None:
            return view
        with self._lock:
            rows = [self._meta_list_row(meta) for meta in self._meta.values()]
        if state_filter is not None:
            rows = [row for row in rows if row["state"] == state_filter]
        rows.sort(key=lambda row: (-int(row["created_at_ms"]), row["session_id"]))
        if cursor:
            try:
                cts_raw, csid = cursor.split(":", 1)
                cts = int(cts_raw)
            except Exception as exc:
                raise ExecutionError("EUREKA_BAD_REQUEST", "cursor 非法",
                                     details={"field": "cursor"}) from exc
            rows = [row for row in rows
                    if int(row["created_at_ms"]) < cts or
                    (int(row["created_at_ms"]) == cts and row["session_id"] > csid)]
        page = rows[:limit]
        next_cursor = f"{int(page[-1]['created_at_ms'])}:{page[-1]['session_id']}" \
            if len(rows) > limit and page else None
        return {"sessions": page, "next_cursor": next_cursor}

    # ---------------------------------------------- R-3-wiring: list(start=)
    def list_sessions_start(self, cursor: str | None, limit: int, state_filter: str | None,
                            start_ms: int, workspace_root: str | None = None) -> dict:
        """R-3-wiring：``GET /session?start=`` 增量列表（``updated_at_ms`` **含**下界）。

        仅当请求**显式带** ``start`` 时进入本路径；不带 ``start`` 仍走历史
        :meth:`list_sessions`（逐字不变）。语义与 EAS 已发的 ``time_updated`` 增量参数一致。

        源开关 ``EUREKA_SESSION_LIST_SOURCE``（默认 ``readmodel``）：
          * ``readmodel``（默认）：先经派生读模型（catch_up + ``rm_session`` 只读）收窄，
            行以只读模型为准、并用内存行补齐 title/parentID/metadata/run_start_seq；
            读模型不可用 / 异常 → **fail-closed 回落内存定向收窄**（仍带 ``start``，
            绝不放宽为全集）。
          * ``core``：直接走内存定向收窄（旧后端 + 新 ``start`` 过滤；回退开关）。
        两臂都保持 ``created_at_ms DESC, session_id ASC`` 排序与 ``limit ≤ 200`` 不变。
        """
        if limit < 1 or limit > 200:
            raise ExecutionError("EUREKA_BAD_REQUEST", "limit 必须在 1..200",
                                 details={"field": "limit"})
        if state_filter is not None and state_filter not in (_IDLE, _BUSY, _TERMINAL):
            raise ExecutionError("EUREKA_BAD_REQUEST", "state 过滤值非法", details={"field": "state"})
        if isinstance(start_ms, bool) or not isinstance(start_ms, int) or start_ms < 0:
            raise ExecutionError("EUREKA_BAD_REQUEST", "start 必须为非负整数（epoch-ms）",
                                 details={"field": "start"})
        # W6-A（add-only）：带 workspace_root 过滤必须先过滤后分页（绕开 readmodel 分页）。
        if workspace_root is not None:
            return self._list_sessions_filtered(cursor, limit, state_filter, workspace_root,
                                               start_ms=start_ms)
        source = (os.environ.get("EUREKA_SESSION_LIST_SOURCE") or "readmodel").strip().lower()
        if source != "core":
            view = self._readmodel_list_sessions(cursor, limit, state_filter, start_ms)
            if view is not None:
                return view
            # fail-closed：读模型不可用/异常 → 内存定向收窄（绝不舍弃 start 放宽为全集）。
        return self._list_sessions_core_start(cursor, limit, state_filter, start_ms)

    def _list_sessions_core_start(self, cursor: str | None, limit: int,
                                  state_filter: str | None, start_ms: int) -> dict:
        """内存定向收窄（旧后端 + ``updated_at_ms >= start``；排序/游标契约不变）。"""
        self.discover_shard_sessions()
        with self._lock:
            rows = [self._meta_list_row(meta) for meta in self._meta.values()]
        if state_filter is not None:
            rows = [row for row in rows if row["state"] == state_filter]
        rows = [row for row in rows if int(row["updated_at_ms"]) >= int(start_ms)]
        rows.sort(key=lambda row: (-int(row["created_at_ms"]), row["session_id"]))
        if cursor:
            try:
                cts_raw, csid = cursor.split(":", 1)
                cts = int(cts_raw)
            except Exception as exc:
                raise ExecutionError("EUREKA_BAD_REQUEST", "cursor 非法",
                                     details={"field": "cursor"}) from exc
            rows = [row for row in rows
                    if int(row["created_at_ms"]) < cts or
                    (int(row["created_at_ms"]) == cts and row["session_id"] > csid)]
        page = rows[:limit]
        next_cursor = f"{int(page[-1]['created_at_ms'])}:{page[-1]['session_id']}" \
            if len(rows) > limit and page else None
        return {"sessions": page, "next_cursor": next_cursor}

    def _list_sessions_filtered(self, cursor: str | None, limit: int,
                                state_filter: str | None, workspace_root: str,
                                start_ms: int | None = None) -> dict:
        """workspace_root 过滤列表（**先取全候选→过滤→分页**；排序/游标契约不变）。

        候选 = readmodel/durable 全量枚举（翻完所有页）+ 内存 ``_meta`` 中不在
        readmodel 的会话；各自带有效 workspace_root（metadata → repo_root → 默认根）。
        再按归一化 workspace 过滤、state/start 过滤、排序、cursor 与 ``limit ≤ 200``。
        """
        self.discover_shard_sessions()
        target = _normalize_workspace_key(workspace_root)
        rows = self._all_session_rows_for_workspace_filter()
        if not target:
            rows = []
        else:
            rows = [row for row in rows
                    if _normalize_workspace_key(row.get("workspace_root")) == target]
        if state_filter is not None:
            rows = [row for row in rows if row["state"] == state_filter]
        if start_ms is not None:
            rows = [row for row in rows if int(row["updated_at_ms"]) >= int(start_ms)]
        rows.sort(key=lambda row: (-int(row["created_at_ms"]), row["session_id"]))
        if cursor:
            try:
                cts_raw, csid = cursor.split(":", 1)
                cts = int(cts_raw)
            except Exception as exc:
                raise ExecutionError("EUREKA_BAD_REQUEST", "cursor 非法",
                                     details={"field": "cursor"}) from exc
            rows = [row for row in rows
                    if int(row["created_at_ms"]) < cts or
                    (int(row["created_at_ms"]) == cts and row["session_id"] > csid)]
        page = rows[:limit]
        next_cursor = f"{int(page[-1]['created_at_ms'])}:{page[-1]['session_id']}" \
            if len(rows) > limit and page else None
        return {"sessions": page, "next_cursor": next_cursor}

    def _readmodel_list_sessions(self, cursor: str | None, limit: int,
                                 state_filter: str | None, start_ms: int) -> dict | None:
        """派生读模型定向列表；不可用/异常/形状漂移 → ``None``（调用方 fail-closed 回落）。"""
        rm = self._readmodel_catch_up()
        if rm is None:
            return None
        _projector, query = rm
        with self._readmodel_query_lock:
            try:
                view = query.list_sessions(
                    state=state_filter, limit=limit, cursor=cursor, start=start_ms)
            except Exception as exc:  # noqa: BLE001 - 派生读面不得反噬请求路径
                self._readmodel_last_error = f"query_list:{type(exc).__name__}:{exc}"
                return None
        if not isinstance(view, dict) or not isinstance(view.get("sessions"), list):
            self._readmodel_last_error = "query_list:shape"
            return None
        # 形状补齐：以读取模型收窄结果为准，叠加内存行读面字段（title/parentID/metadata/run_start_seq）。
        with self._lock:
            meta_map = {sid: self._meta_list_row(meta) for sid, meta in self._meta.items()}
        enriched: list[dict] = []
        for row in view.get("sessions") or []:
            if not isinstance(row, dict):
                enriched.append(row)
                continue
            sid = row.get("session_id")
            core = meta_map.get(sid)
            if core is not None:
                merged = dict(row)
                for key in ("title", "parentID", "metadata", "run_start_seq", "run_id",
                            "executor_shard_id", "workspace_root"):
                    merged[key] = core.get(key)
                enriched.append(merged)
            else:
                merged = dict(row)
                if isinstance(sid, str) and sid:
                    merged["workspace_root"] = self._resolve_durable_row_workspace(
                        row, sid, self._router_default_workspace_root())
                enriched.append(merged)
        return {"sessions": enriched, "next_cursor": view.get("next_cursor")}

    # ------------------------------------------------------------------- misc
    def leases(self) -> list:
        if self.controller is not None:
            return self.controller.leases()
        return self.port.list_leases()

    def fetch_events(self, *, session_id: str | None = None, after_seq: int = -1,
                     after_event_id: str | None = None, limit: int = 200) -> list[dict]:
        if session_id is not None:
            rows = self.port.fetch_events(session_id=session_id, after_seq=after_seq,
                                          after_event_id=after_event_id, limit=limit)
            self._note_terminal_events(rows)
            return rows
        if after_event_id is not None:
            raise ExecutionError("EUREKA_BAD_REQUEST", "跨聚合 SSE 不支持 Last-Event-ID")
        # P11：跨聚合必须看到 shard 内自建 child 的事件流。
        self.discover_shard_sessions()
        with self._lock:
            session_ids = sorted(self._meta)
        merged: list[dict] = []
        for sid in session_ids:
            merged.extend(self.port.fetch_events(session_id=sid, after_seq=after_seq,
                                                 limit=limit))
        merged.sort(key=lambda row: (int(row["appended_at_ms"]), row["aggregate_id"], int(row["seq"])))
        self._note_terminal_events(merged)
        return merged[: int(limit)]

    def event_tail_cursors_snapshot(self) -> dict:
        """全局 SSE 正式 tail 游标快照（每已知会话当前 head seq；无事件 = -1）。

        只读已聚合 O(1) head 缓存（``_port_latest_event`` → gateway /internal/event/head），
        不扫历史。返回 map 仅含当前可发现会话；连接后新建的 aggregate 不在 map 中，
        由调用方 floor=-1 从 seq 0 起送达。

        2026-12-17：冷启动 shard 内存 ``/session`` 只列驻留会话，仅靠 ``_meta`` 会在重启后
        返回空快照 → 调用方 default_after=-1 → 历史会话全量重放事故。此处合并 durable
        readmodel 全量枚举；readmodel 不可用且内存无会话时 fail-closed（EUREKA_NOT_READY），
        拒绝静默全量回放（tail 显式请求无法推导 → fail-closed，见 http_api 语义声明）。
        """
        self.discover_shard_sessions(force=True)
        with self._lock:
            meta_ids = sorted(self._meta)
        known = set(meta_ids)
        durable_ids: list[str] = []
        rm_rows = None
        try:
            rm_rows = self._readmodel_enumerate_all_sessions()
        except Exception:  # noqa: BLE001 - 枚举异常按不可用处理（下方 fail-closed 判定）
            rm_rows = None
        if isinstance(rm_rows, list):
            for row in rm_rows:
                if not isinstance(row, dict):
                    continue
                sid = row.get("session_id")
                if isinstance(sid, str) and sid and sid not in known:
                    known.add(sid)
                    durable_ids.append(sid)
        if rm_rows is None and not meta_ids:
            raise ExecutionError(
                "EUREKA_NOT_READY",
                "tail 游标快照不可推导（readmodel 不可用且内存无会话，拒绝静默全量回放）",
            )
        # readmodel 初始化成功但首次 catch_up 失败（rounds=0 且空页）同样不可判定 → fail-closed；
        # 合法零会话系统（catch_up 成功 rounds>=1）不受影响。
        if isinstance(rm_rows, list) and not rm_rows and not meta_ids:
            if bool(getattr(self, "_readmodel_catchup_failed", False)):
                raise ExecutionError(
                    "EUREKA_NOT_READY",
                    "tail 游标快照不可判定：readmodel catch_up 失败且内存无会话，拒绝静默全量回放。",
                )
            if int(getattr(self, "_readmodel_catchup_rounds", 0)) == 0:
                raise ExecutionError(
                    "EUREKA_NOT_READY",
                    "tail 游标快照不可判定：readmodel 尚未成功 catch_up 且内存无会话，拒绝静默全量回放。",
                )
            durable_evidence = self._durable_has_session_evidence()
            if durable_evidence is not False:
                # True = 空投影但账本有会话；None = 无法确认账本真为零会话 → 按 fail-closed 方向拒绝。
                raise ExecutionError(
                    "EUREKA_NOT_READY",
                    "tail 游标快照不可判定：readmodel 空投影但 durable 账本有会话（或无法确认零会话），"
                    "拒绝静默全量回放。",
                )
        session_ids = sorted(known)
        out: dict = {}
        for sid in session_ids:
            seq = -1
            try:
                head = _port_latest_event(self.port, sid)
            except Exception:  # noqa: BLE001 —— 头部不可读不得退化为回放 0 回放。
                raise ExecutionError(
                    "EUREKA_NOT_READY",
                    f"tail 游标快照失败（head 不可读，拒绝静默全量回放）: {sid}",
                    details={"session_id": sid},
                )
            if isinstance(head, dict):
                value = head.get("seq")
                if isinstance(value, int) and not isinstance(value, bool):
                    seq = int(value)
            out[sid] = seq
        return out

    def event_latest_seq(self, session_id: str) -> int:
        """单会话当前 head seq（无事件 = -1；O(1) head 读面，无历史扫描）。"""
        if not isinstance(session_id, str) or not session_id:
            return -1
        try:
            head = _port_latest_event(self.port, session_id)
        except Exception:  # noqa: BLE001 —— 头部不可读不得退化为回放
            raise ExecutionError(
                "EUREKA_NOT_READY",
                f"session tail 游标快照失败（head 不可读）: {session_id}",
                details={"session_id": session_id},
            )
        if isinstance(head, dict):
            value = head.get("seq")
            if isinstance(value, int) and not isinstance(value, bool):
                return int(value)
        return -1

    def event_cursor_row(self, event_id: str) -> Optional[dict]:
        """Last-Event-ID 锚点行（含 aggregate_id/seq/appended_at_ms）；不可得返回 None。"""
        if not isinstance(event_id, str) or not event_id:
            return None
        try:
            supported, row = _port_get_event(self.port, event_id)
        except Exception:  # noqa: BLE001 —— 锚点解析不可用 → 调用方走既有兜底
            return None
        if not supported or not isinstance(row, dict):
            return None
        if not isinstance(row.get("aggregate_id"), str) or not row.get("aggregate_id"):
            return None
        if not isinstance(row.get("seq"), int) or isinstance(row.get("seq"), bool):
            return None
        return dict(row)

    def event_cursors_at_or_before(self, anchor: dict) -> Optional[dict]:
        """锚点事件全局时刻之前（含）各会话最新 seq 的游标快照（Last-Event-ID 重连）。

        语义：跨聚合流按 `(appended_at_ms, aggregate_id, seq)` 全局有序。客户端最后
        处理了锚点事件 `anchor`，则所有会话在锚点时刻及之前的行都已处理；重连应从
        各会话「锚点时刻之前最后一条」之后接续 —— 不丢断窗（含非锚点会话），也不
        回放历史；锚点时刻之后新建/有新行的会话（含新 aggregate）自然从 seq 0 送达。
        每会话通过 `fetch_events(after_seq=mid, limit=1)` 二分（O(log N)）定位，不扫描历史。
        """
        if not isinstance(anchor, dict):
            return None
        raw_ms = anchor.get("appended_at_ms")
        if not isinstance(raw_ms, int) or isinstance(raw_ms, bool):
            return None
        raw_seq = anchor.get("seq")
        if not isinstance(raw_seq, int) or isinstance(raw_seq, bool):
            return None
        anchor_sid = anchor.get("aggregate_id")
        if not isinstance(anchor_sid, str) or not anchor_sid:
            return None
        anchor_key = (int(raw_ms), anchor_sid, int(raw_seq))

        def _key(row: dict, sid: str) -> tuple:
            try:
                ms = int(row.get("appended_at_ms"))
            except (TypeError, ValueError):
                ms = -1
            try:
                seq = int(row.get("seq", -1))
            except (TypeError, ValueError):
                seq = -1
            agg = row.get("aggregate_id")
            return (ms, str(agg if isinstance(agg, str) and agg else sid), seq)

        self.discover_shard_sessions(force=True)
        with self._lock:
            session_ids = sorted(self._meta)
        out: dict = {}
        for sid in session_ids:
            try:
                head = _port_latest_event(self.port, sid)
            except Exception:  # noqa: BLE001 —— 快照失败由调用方回落既有兜底
                return None
            if not isinstance(head, dict):
                out[sid] = -1
                continue
            hseq_raw = head.get("seq")
            if not isinstance(hseq_raw, int) or isinstance(hseq_raw, bool) or hseq_raw < 0:
                out[sid] = -1
                continue
            hseq = int(hseq_raw)
            if _key(head, sid) <= anchor_key:
                out[sid] = hseq
                continue
            try:
                first_rows = self.port.fetch_events(session_id=sid, after_seq=-1, limit=1)
            except Exception:  # noqa: BLE001
                return None
            if not first_rows or not isinstance(first_rows[0], dict):
                out[sid] = -1
                continue
            first_row = first_rows[0]
            fseq_raw = first_row.get("seq")
            if not isinstance(fseq_raw, int) or isinstance(fseq_raw, bool):
                out[sid] = -1
                continue
            fseq = int(fseq_raw)
            if _key(first_row, sid) > anchor_key:
                out[sid] = -1
                continue
            lo, hi = fseq, hseq
            ans = fseq
            while lo <= hi:
                mid = (lo + hi) // 2
                try:
                    rows = self.port.fetch_events(session_id=sid, after_seq=mid - 1,
                                                  limit=1)
                except Exception:  # noqa: BLE001
                    return None
                if not rows or not isinstance(rows[0], dict):
                    hi = mid - 1
                    continue
                row = rows[0]
                seq_raw = row.get("seq")
                if not isinstance(seq_raw, int) or isinstance(seq_raw, bool):
                    hi = mid - 1
                    continue
                seq_val = int(seq_raw)
                if seq_val > hseq:
                    break
                if _key(row, sid) <= anchor_key:
                    ans = seq_val
                    lo = seq_val + 1
                else:
                    hi = seq_val - 1
            out[sid] = ans
        return out

    def fetch_events_multi(self, cursors: dict, limit: int = 200,
                           *, default_after: int = -1) -> list[dict]:
        """跨聚合取事件（A5/G04 去扇出）：共享单一定时刷新 + 下游按会话独立游标分流。

        语义与 P11 / R15 W1-E9 **完全一致**：``cursors`` = ``{session_id: after_seq}``，
        各会话独立游标、``default_after`` server 端 floor、按
        ``(appended_at_ms, aggregate_id, seq)`` 排序、只推进**确实投递**的游标
        （截断掉的行不得被跳过）。差别仅在**上游拉取方式**：不再每条连接各自对全部
        会话 `port.fetch_events`（旧：速率 ∝ 连接数 S），而由**单一定时刷新器**
        （RouterService 内唯一后台线程，独立于连接生灭）汇总到有界共享缓冲，供所有
        连接按自身游标分流——上游拉取速率 ∝ 会话数 M / 刷新节拍，**不随 S 增长**（O(1)）。

        ``EUREKA_ROUTER_GLOBAL_COALESCE=0`` 恢复旧逐连接拉取（回退 / 反事实对照）。
        """
        if not isinstance(cursors, dict):
            raise ExecutionError("EUREKA_BAD_REQUEST", "cursors 必须是 object")
        if not self._global_coalesce:
            return self._fetch_events_multi_direct(cursors, limit, default_after=default_after)
        return self._fetch_events_multi_coalesced(cursors, limit, default_after=default_after)

    def _fetch_events_multi_direct(self, cursors: dict, limit: int = 200,
                                   *, default_after: int = -1) -> list[dict]:
        """旧实现（逐连接对全部会话上游拉取；回退/反事实用，语义逐字节保留）。"""
        floor = int(default_after)
        self.discover_shard_sessions()
        with self._lock:
            session_ids = sorted(self._meta)
        remaining = max(1, int(limit))
        fetched: list[dict] = []
        for sid in session_ids:
            try:
                after = int(cursors.get(sid, floor))
            except (TypeError, ValueError):
                after = floor
            rows = self.port.fetch_events(session_id=sid, after_seq=after, limit=remaining)
            if rows:
                fetched.extend(rows)
        fetched.sort(key=lambda row: (int(row["appended_at_ms"]), row["aggregate_id"],
                                      int(row["seq"])))
        out = fetched[:remaining]
        # 游标只推进到**确实投递出去**的行（截断掉的行不得被跳过，否则静默丢帧）。
        advanced: dict[str, int] = {}
        for row in out:
            aggregate_id = str(row.get("aggregate_id") or "")
            if not aggregate_id:
                continue
            advanced[aggregate_id] = max(advanced.get(aggregate_id, -1), int(row["seq"]))
        cursors.update(advanced)
        self._note_terminal_events(out)
        return out

    def _fetch_events_multi_coalesced(self, cursors: dict, limit: int = 200,
                                      *, default_after: int = -1) -> list[dict]:
        floor = int(default_after)
        self.discover_shard_sessions()
        with self._lock:
            session_ids = sorted(self._meta)
        # 全量 session_ids 纳入活跃订阅：显式游标快照/after_seq 场景下 cursors 可能
        # 已包含全部既有会话，但连接后新建的 aggregate 不在 cursors 中——必须仍由
        # 共享刷新器拉取（否则新会话事件永不送达）。刷新器节拍与消费端一致（同线程
        # 调用），不增加额外上游扇出宽度。
        self._note_global_subscribers(session_ids)
        # 显式游标/高游标每次调用都对账到共享刷新下限（不只在冷启动）：
        # 共享刷新器可能已被 legacy/replay 路径预热（warm），仅冷启动 seed 会让
        # 新 tail=1 连接排在历史扫描之后（GAP-W）。seed 必须在 touch/后台刷新前生效。
        self._seed_global_cursors_from_clients(cursors)
        self._global_touch()
        refresh_ids = self._active_global_subscribers(session_ids)
        # 冷启动：首次跨聚合读时同步做一轮刷新（单飞），避免首个批次空等刷新节拍。
        if refresh_ids and self._global_refresh_rounds == 0:
            with self._global_refresh_lock:
                if self._global_refresh_rounds == 0:
                    self._seed_global_cursors_from_clients(cursors)
                    try:
                        # 已持 _global_refresh_lock：必须走无锁体，禁止二次 acquire
                        # 非重入锁（否则同线程自死锁，F702 A5 live 缺陷）。
                        self._refresh_global_round_locked(refresh_ids)
                    except Exception:  # noqa: BLE001 - 读面瞬态由调用方重试（与旧语义一致）
                        pass
        remaining = max(1, int(limit))
        with self._global_state_lock:
            snapshot = {sid: list(self._global_buffer.get(sid, ())) for sid in session_ids}
            floors = dict(self._global_floor)
        fetched: list[dict] = []
        backfill: list[tuple[str, int]] = []
        for sid in session_ids:
            try:
                after = int(cursors.get(sid, floor))
            except (TypeError, ValueError):
                after = floor
            buf = snapshot.get(sid, ())
            if buf:
                fetched.extend(r for r in buf if int(r.get("seq", -1)) > after)
            bfloor = floors.get(sid)
            # 连接游标落后于共享缓冲下界（历史被有界回收 / 显式重放）→ 单次回填；
            # 即使共享缓冲当前为空（rows 已被裁掉）也必须触发，否则会丢失断窗行。
            if bfloor is not None and after + 1 < bfloor:
                backfill.append((sid, after))
        for sid, after in backfill:
            self._global_upstream_fetches += 1
            fetched.extend(self.port.fetch_events(session_id=sid, after_seq=after, limit=remaining))
        # 去重（共享缓冲与回填可能重叠）+ 排序 + 截断。
        dedup: dict[tuple, dict] = {}
        for row in fetched:
            dedup[(str(row.get("aggregate_id") or ""), int(row.get("seq", -1)))] = row
        merged = sorted(dedup.values(), key=lambda row: (int(row["appended_at_ms"]),
                        row["aggregate_id"], int(row["seq"])))
        out = merged[:remaining]
        advanced: dict[str, int] = {}
        for row in out:
            aggregate_id = str(row.get("aggregate_id") or "")
            if not aggregate_id:
                continue
            advanced[aggregate_id] = max(advanced.get(aggregate_id, -1), int(row["seq"]))
        cursors.update(advanced)
        self._note_terminal_events(out)
        return out

    # ---- A5：单一后台刷新器（上游 O(1)）+ 有界共享缓冲 --------------------------
    def _note_global_subscribers(self, keys) -> None:
        now = time.monotonic()
        lock = getattr(self, "_global_subscribed_lock", None)
        if lock is None:
            return
        with lock:
            subscribed = getattr(self, "_global_subscribed", None)
            if not isinstance(subscribed, dict):
                return
            for key in keys or ():
                if isinstance(key, str) and key:
                    subscribed[key] = now
            # 有界清理：只保留活跃窗口内订阅者。
            window = float(getattr(self, "_global_active_window_s", 3.0))
            stale = [sid for sid, ts in subscribed.items() if now - float(ts) > window]
            for sid in stale:
                subscribed.pop(sid, None)

    def _active_global_subscribers(self, session_ids: list[str]) -> list[str]:
        now = time.monotonic()
        window = float(getattr(self, "_global_active_window_s", 3.0))
        lock = getattr(self, "_global_subscribed_lock", None)
        if lock is None:
            return list(session_ids)
        with lock:
            subscribed = getattr(self, "_global_subscribed", None)
            if not isinstance(subscribed, dict) or not subscribed:
                return list(session_ids)
            active = {sid for sid, ts in subscribed.items() if now - float(ts) <= window}
        known = set(session_ids)
        picked = sorted(active & known)
        return picked

    def _global_touch(self) -> None:
        """标记有活跃全局读（保活刷新器）。仅从空闲长眠唤醒一次，避免被读者轮询带成自旋。"""
        if not self._global_coalesce:
            return
        self._global_last_activity = time.monotonic()
        thread = self._global_poll_thread
        if thread is None or not thread.is_alive():
            self._ensure_global_poller()
        # 仅在刷新器处于「空闲长眠」时唤醒（过渡到活跃）；活跃节拍运行时不逐读唤醒，
        # 否则刷新频率会被读者轮询频率（∝S）带高，重新引入 O(S)。
        if self._global_poll_interval > self._global_active_interval_s + 1e-9:
            self._global_wake.set()

    def _ensure_global_poller(self) -> None:
        with self._global_poll_lock:
            thread = self._global_poll_thread
            if thread is not None and thread.is_alive():
                return
            self._global_poll_stop.clear()
            self._global_wake.clear()
            thread = threading.Thread(target=self._global_poll_loop,
                                      name="router-global-poller", daemon=True)
            self._global_poll_thread = thread
            thread.start()

    def _global_poll_loop(self) -> None:
        """唯一上游刷新驱动：节拍内汇总所有会话新行到共享缓冲；空闲超时自停。"""
        try:
            while not self._global_poll_stop.is_set():
                now = time.monotonic()
                if now - self._global_last_activity > self._global_idle_exit_s:
                    break  # 无活跃读者一段时间 → 自停（下次 _global_touch 惰性重启）
                active = (now - self._global_last_activity) <= self._global_active_window_s
                try:
                    self.discover_shard_sessions()
                except Exception:  # noqa: BLE001 - 刷新器降级不得反噬读路径
                    pass
                with self._lock:
                    session_ids = sorted(self._meta)
                # W6：仅刷新活跃订阅者（无订阅者会话时不逐会话扫全表）。
                session_ids = self._active_global_subscribers(session_ids)
                try:
                    self._refresh_global_round(session_ids)
                except Exception:  # noqa: BLE001 - 单轮失败下一拍重试
                    pass
                interval = self._global_active_interval_s if active else self._global_idle_interval_s
                self._global_poll_interval = interval
                self._global_wake.wait(interval)
                self._global_wake.clear()
        finally:
            with self._global_poll_lock:
                if self._global_poll_thread is threading.current_thread():
                    self._global_poll_thread = None

    def _refresh_global_round(self, session_ids: list[str]) -> None:
        """单飞入口：自持 ``_global_refresh_lock`` 后执行一轮刷新。

        供**不持锁**的调用者使用（后台唯一刷新线程）。已持锁的冷启动路径须改调
        :meth:`_refresh_global_round_locked`——``_global_refresh_lock`` 是非重入
        ``threading.Lock``，同线程二次 acquire 会自死锁（F702 A5 live 缺陷）。"""
        with self._global_refresh_lock:
            self._refresh_global_round_locked(session_ids)

    def _refresh_global_round_locked(self, session_ids: list[str]) -> None:
        """执行一轮刷新；**调用方必须已持有** ``_global_refresh_lock``（内部不再取锁）。"""
        fetch_limit = max(1, int(getattr(self, "_global_fetch_limit", 200)))
        for sid in session_ids:
            after = self._global_cursor.get(sid, -1)
            rows = self.port.fetch_events(session_id=sid, after_seq=after,
                                          limit=max(1, min(int(self._global_max_per_session),
                                                           fetch_limit)))
            self._global_upstream_fetches += 1
            if rows:
                with self._global_state_lock:
                    self._append_global(sid, rows)
        self._global_last_refresh = time.monotonic()
        self._global_refresh_rounds += 1

    def _seed_global_cursors_from_clients(self, cursors: dict) -> None:
        """共享刷新下限对账：显式游标（>=0）不得被共享缓冲后台回扫历史。

        每次 cross-aggregate fetch 都调用（warm coalescer 也生效）；同时登记 floor
        （= cursor+1）并裁掉共享缓冲里低于 floor 的旧行；其他低游标读者由既有
        backfill（after+1 < floor）从上游补读历史，语义仍「历史只由显式请求交付」。
        """
        if not isinstance(cursors, dict):
            return
        with self._global_state_lock:
            for sid, cur in cursors.items():
                if not isinstance(sid, str) or not sid:
                    continue
                if isinstance(cur, bool) or not isinstance(cur, int) or cur < 0:
                    continue
                if cur > self._global_cursor.get(sid, -1):
                    self._global_cursor[sid] = cur
                floor = cur + 1
                if floor > self._global_floor.get(sid, -1):
                    self._global_floor[sid] = floor
                    buf = self._global_buffer.get(sid)
                    if buf:
                        kept = []
                        for row in buf:
                            try:
                                if int(row.get("seq", -1)) >= floor:
                                    kept.append(row)
                            except (TypeError, ValueError):
                                continue
                        if kept:
                            self._global_buffer[sid] = kept
                        else:
                            self._global_buffer.pop(sid, None)

    def _append_global(self, sid: str, rows: list[dict]) -> None:
        floor_min = self._global_floor.get(sid)
        buf = self._global_buffer.setdefault(sid, [])
        seen: dict[int, dict] = {}
        for row in buf:
            try:
                seq = int(row["seq"])
            except (KeyError, TypeError, ValueError):
                continue
            if floor_min is not None and seq < floor_min:
                continue
            seen[seq] = row
        for row in rows:
            try:
                seq = int(row["seq"])
            except (KeyError, TypeError, ValueError):
                continue
            # 已被显式游标/floor 越过（落于被裁历史区间）的陈旧批次不得回灌共享缓冲。
            if floor_min is not None and seq < floor_min:
                continue
            seen[seq] = row
        items = [seen[k] for k in sorted(seen)]
        if len(items) > self._global_max_per_session:
            items = items[-self._global_max_per_session:]
        if items:
            self._global_buffer[sid] = items
            self._global_floor[sid] = int(items[0]["seq"])
            self._global_cursor[sid] = max(
                int(items[-1]["seq"]),
                int(self._global_cursor.get(sid, -1)),
            )
        else:
            self._global_buffer.pop(sid, None)

    def global_subscription_stats(self) -> dict:
        with self._global_state_lock:
            return {
                "coalesce": bool(self._global_coalesce),
                "active_interval_ms": round(self._global_active_interval_s * 1000.0, 1),
                "idle_interval_ms": round(self._global_idle_interval_s * 1000.0, 1),
                "buffer_sessions": len(self._global_buffer),
                "upstream_fetches": int(self._global_upstream_fetches),
                "refresh_rounds": int(self._global_refresh_rounds),
                "max_per_session": int(self._global_max_per_session),
                "poller_alive": bool(self._global_poll_thread is not None
                                     and self._global_poll_thread.is_alive()),
            }

    def resolve_event_cursor(self, event_id: str) -> tuple[str, int]:
        """跨聚合 ``Last-Event-ID`` 锚点解析（R15 W1-E9）。

        逐会话扫锚点：命中返回 ``(aggregate_id, seq)``；全部未命中 → 400
        （与单会话 ``EventPort.fetch_events(after_event_id=...)`` 同口径，禁止
        静默从 0 重放）。只消费既有读接口，不新增接口契约；扫描上限与既有
        Last-Event-ID 口径一致（每会话前 5000 行）。
        """
        if not isinstance(event_id, str) or not event_id:
            raise ExecutionError("EUREKA_BAD_REQUEST", "Last-Event-ID 非法",
                                 details={"event_id": event_id})
        self.discover_shard_sessions()
        with self._lock:
            session_ids = sorted(self._meta)
        # W6：按 event_id 主键 O(1) 反查（不再逐会话扫 limit=5000）。
        supported, row = _port_get_event(self.port, event_id)
        if supported:
            if isinstance(row, dict):
                aggregate_id = row.get("aggregate_id")
                if isinstance(aggregate_id, str) and aggregate_id:
                    if aggregate_id in set(session_ids):
                        return aggregate_id, int(row["seq"])
                    # G6：durable-only（未 discover/adopt）会话按账本出生事实校验放行
                    # （O(1) limit=1，不扫历史）。
                    try:
                        if self._durable_created_event(aggregate_id) is not None:
                            return aggregate_id, int(row["seq"])
                    except Exception:  # noqa: BLE001
                        pass
            raise ExecutionError("EUREKA_BAD_REQUEST",
                                 "Last-Event-ID 不存在于任何可发现聚合",
                                 details={"event_id": event_id})
        # 旧测试双无 get_event：分页 200 兜底（不扫 5000 单请求）。
        for sid in session_ids:
            after = -1
            for _ in range(25):
                rows = self.port.fetch_events(session_id=sid, after_seq=after, limit=200)
                if not rows:
                    break
                for row in rows:
                    if row.get("event_id") == event_id:
                        return sid, int(row["seq"])
                max_seq = max(int(r.get("seq", -1)) for r in rows)
                if max_seq <= after or len(rows) < 200:
                    break
                after = max_seq
        raise ExecutionError("EUREKA_BAD_REQUEST",
                             "Last-Event-ID 不存在于任何可发现聚合",
                             details={"event_id": event_id})

    def _note_terminal_events(self, rows: list[dict]) -> None:
        """SSE/回放路径观测到 **当前 run 的** ``session.terminal`` 才归还槽位。

        R15 W1-E7（run 级）：历史 terminal 不再让 session 永久封口——
        只有「该 terminal 之后账本再无事件」（= 关闭态）才把 meta 置 terminal。
        """
        if not rows:
            return
        by_session: dict[str, list[dict]] = {}
        for row in rows:
            session_id = row.get("aggregate_id")
            if session_id:
                by_session.setdefault(str(session_id), []).append(row)
        for session_id, items in by_session.items():
            terminals = [row for row in items if row.get("type") == _TERMINAL_EVENT]
            if not terminals:
                continue
            term = max(terminals, key=lambda row: int(row.get("seq", -1)))
            term_seq = int(term.get("seq", -1))
            batch_latest = max(int(row.get("seq", -1)) for row in items)
            if term_seq < batch_latest:
                continue  # 同批后面还有事件（新 run 已打开）
            try:
                if self.port.fetch_events(session_id=session_id, after_seq=term_seq, limit=1):
                    continue  # 账本中 terminal 之后仍有事件 ⇒ 当前 run 未关闭
            except Exception:  # noqa: BLE001 - 读面不可用：宁可不封口（不静默误封）
                continue
            sealed = False
            with self._lock:
                meta = self._meta.get(session_id)
                if meta is not None and meta.state != _TERMINAL and term_seq >= int(meta.seq):
                    meta.state = _TERMINAL
                    meta.terminal_reason = (term.get("data") or {}).get("reason")
                    meta.terminal_event_id = term.get("event_id")
                    meta.terminal_error_code = (term.get("data") or {}).get("error_code")
                    meta.seq = term_seq
                    meta.active_message_id = None
                    sealed = True
            if sealed and self.pool is not None:
                try:
                    self.pool.mark_state(session_id, _TERMINAL)
                except Exception:  # noqa: BLE001 - 遥测不得反噬读路径
                    pass
            if sealed:
                # 终态被某个读线程观测到 → 叫醒其它 SSE 空闲等待（缩短空闲回收下的终态可见延迟）。
                self.notify_event_activity()

    # --------------------------------------------- G2=B lease counter aggregate
    def _ensure_lease_agg_thread(self) -> None:
        with self._lease_agg_lock:
            thread = self._lease_agg_thread
            if thread is not None and thread.is_alive():
                return
            self._lease_agg_stop.clear()
            thread = threading.Thread(target=self._lease_agg_loop,
                                      name="router-lease-health", daemon=True)
            self._lease_agg_thread = thread
            thread.start()

    def _lease_agg_loop(self) -> None:
        try:
            while not self._lease_agg_stop.is_set():
                try:
                    snapshot = self._collect_lease_agg()
                    with self._lease_agg_lock:
                        self._lease_agg_snapshot = snapshot
                except Exception:  # noqa: BLE001 - 遥测降级不得反噬主路径
                    pass
                self._lease_agg_stop.wait(self._lease_agg_ttl_s)
        finally:
            with self._lease_agg_lock:
                if self._lease_agg_thread is threading.current_thread():
                    self._lease_agg_thread = None

    def _collect_lease_agg(self) -> dict:
        """一轮只读聚合：并发探测各 shard ``/healthz``，只读、无副作用。"""
        try:
            handles = list(self.pool.shards)
        except Exception:  # noqa: BLE001 - 池不可读 → 无 shard（不假 0）
            handles = []
        total = len(handles)
        truncated = total > self._lease_agg_max_shards
        rows = self._probe_lease_shards(handles[:self._lease_agg_max_shards])
        ok_rows = [row for row in rows if row.get("status") == "ok"]
        ok_count = len(ok_rows)
        sums: dict[str, int | None] = {}
        for key in _LEASE_AGG_KEYS:
            values = [row.get(key) for row in ok_rows]
            if ok_count > 0 and all(isinstance(value, int) and not isinstance(value, bool)
                                    for value in values):
                sums[key] = sum(int(value) for value in values)
            else:
                sums[key] = None
        if ok_count == 0:
            status = "unavailable"
        elif ok_count < total or any(sums[key] is None for key in _LEASE_AGG_KEYS):
            status = "partial"
        else:
            status = "ok"
        now_ms = int(time.time() * 1000)
        with self._lease_agg_lock:
            if ok_count > 0:
                self._lease_agg_last_ok_mono = time.monotonic()
                self._lease_agg_last_ok_ms = now_ms
            updated_at_ms = self._lease_agg_last_ok_ms
        return {
            "aggregated": bool(ok_count > 0),
            "status": status,
            "shards": {"ok": int(ok_count), "total": int(total),
                       "truncated": bool(truncated)},
            "renew_failures_total": sums["renew_failures_total"],
            "heartbeat_lock_timeouts_total": sums["heartbeat_lock_timeouts_total"],
            "lease_lost_total": sums["lease_lost_total"],
            "stale": False,
            "updated_at_ms": updated_at_ms,
            "per_shard": rows,
        }

    def _probe_lease_shards(self, handles: list) -> list[dict]:
        if not handles:
            return []

        def _error_row(shard_id: str, error: str) -> dict:
            row = {"shard_id": shard_id, "status": "unavailable", "error": error}
            for key in _LEASE_AGG_KEYS:
                row[key] = None
            return row

        def _probe(handle) -> dict:
            shard_id = str(getattr(handle, "shard_id", "") or "")
            dead = bool(getattr(handle, "dead", False))
            try:
                port = int(getattr(handle, "port", 0) or 0)
            except (TypeError, ValueError):
                port = 0
            if dead or port <= 0:
                return _error_row(shard_id, "dead" if dead else "no_port")
            conn = None
            try:
                conn = http.client.HTTPConnection(
                    "127.0.0.1", port, timeout=self._lease_agg_timeout_s)
                conn.request("GET", "/healthz", headers={"Connection": "close"})
                response = conn.getresponse()
                raw = response.read()
                if not (200 <= int(response.status) < 300):
                    return _error_row(shard_id, f"http_{int(response.status)}")
                payload = json.loads(raw.decode("utf-8") or "{}")
                counters = payload.get("counters") if isinstance(payload, dict) else None
                if not isinstance(counters, dict):
                    return _error_row(shard_id, "no_counters")
                row = {"shard_id": shard_id, "status": "ok", "error": None}
                for key, shard_key in _LEASE_AGG_SHARD_KEYS.items():
                    value = counters.get(shard_key)
                    row[key] = (int(value)
                                if isinstance(value, int) and not isinstance(value, bool)
                                else None)
                return row
            except Exception as exc:  # noqa: BLE001 - 单 shard 不可达 = 该 shard 不可用
                name = type(exc).__name__
                if isinstance(exc, TimeoutError) or "timed out" in str(exc).lower():
                    name = "timeout"
                return _error_row(shard_id, name)
            finally:
                if conn is not None:
                    try:
                        conn.close()
                    except Exception:  # noqa: BLE001
                        pass

        workers = min(self._lease_agg_concurrency, len(handles))
        if workers <= 1:
            return [_probe(handle) for handle in handles]
        with concurrent.futures.ThreadPoolExecutor(
                max_workers=workers, thread_name_prefix="lease-agg") as executor:
            futures = [executor.submit(_probe, handle) for handle in handles]
            return [future.result() for future in futures]

    def _lease_agg_view(self) -> dict:
        """``/healthz`` 只读视图：仅读缓存，绝不在请求路径上抓取 shard。"""
        try:
            self._ensure_lease_agg_thread()
        except Exception:  # noqa: BLE001 - 遥测不得让 healthz 失败
            pass
        with self._lease_agg_lock:
            snapshot = self._lease_agg_snapshot
            last_ok_mono = self._lease_agg_last_ok_mono
        if snapshot is None:
            try:
                # G7：不取 pool 长锁（优先非阻塞快照；旧测试池回退 shards 属性）。
                _snap_nb = getattr(self.pool, "snapshot_nonblocking", None)
                if callable(_snap_nb):
                    total = len(list(_snap_nb().get("shards") or []))
                else:
                    total = len(list(self.pool.shards))
            except Exception:  # noqa: BLE001
                total = 0
            view = {
                "aggregated": False,
                "status": "unknown",
                "shards": {"ok": 0, "total": int(total), "truncated": False},
                "stale": True,
                "updated_at_ms": None,
                "per_shard": [],
            }
            for key in _LEASE_AGG_KEYS:
                view[key] = None
            return view
        view = dict(snapshot)
        view["per_shard"] = list(snapshot.get("per_shard") or [])
        if last_ok_mono is None:
            view["stale"] = True
        else:
            view["stale"] = (time.monotonic() - last_ok_mono) > (2.0 * self._lease_agg_ttl_s)
        return view

    # ----------------------------------------------------------------- healthz
    def healthz(self) -> dict:
        # G7：健康面不阻塞等待 pool 长锁（优先无锁/缓存快照；旧测试池回退 snapshot）。
        _snap_nonblocking = getattr(self.pool, "snapshot_nonblocking", None)
        if callable(_snap_nonblocking):
            try:
                pool_block = _snap_nonblocking()
            except Exception:  # noqa: BLE001 - 健康面不得因池遥测异常崩溃
                pool_block = {"shards": []}
        else:
            pool_block = self.pool.snapshot()
        try:
            gateway = self.port.counters()
        except Exception:  # noqa: BLE001
            gateway = {}
        # G7：ready 也从非阻塞快照读取（不调用 pool.alive_shards 取锁）。
        if callable(_snap_nonblocking):
            try:
                ready = bool(int(pool_block.get("n_current", 0) or 0))
                if "n_current" not in pool_block:
                    ready = bool(self.pool.alive_shards())
            except Exception:  # noqa: BLE001
                ready = False
        else:
            ready = bool(self.pool.alive_shards())
        if self.controller is not None:
            migrations = int(getattr(self.controller, "migrations_total", 0) or 0)
        else:
            migrations = int(getattr(self.pool, "migrations_total", 0) or 0)
        lag = gateway.get("event_append_lag_ms")
        lag_ms = int(lag) if isinstance(lag, int) and not isinstance(lag, bool) else None
        with self._metrics_lock:
            metrics_snapshot = dict(self._metrics)
        counters = {
            "events_appended_total": int(gateway.get("events_appended_total", 0)),
            "queue_depth": int(gateway.get("queue_depth", 0)),
            "queue_depth_max": int(gateway.get("queue_depth_max", 0)),
            "rejected_total": int(gateway.get("rejected_total", 0)),
            "terminal_total": int(gateway.get("terminal_total", 0)),
            "scale_events_total": int(
                getattr(self.pool, "_scale_events_seen", None)
                if hasattr(self.pool, "_scale_events_seen")
                else (getattr(self.pool, "scale_events_total", 0) or 0) or 0),
            "events_appended_since_start": int(gateway.get("events_appended_since_start", 0) or 0),
            "interrupts_total": int(self._counters.get("interrupts_total", 0)),
            "lease_acquired_total": int(gateway.get("lease_acquired_total", 0) or 0),
            "lease_conflicts_total": int(gateway.get("lease_conflicts_total", 0) or 0),
            "migrations_total": migrations,
            "event_append_lag_ms": lag_ms,
            # W7（add-only）：读面/判死/恢复/自愈观测。
            "read_rows_touched_total": int(metrics_snapshot.get("read_rows_touched_total", 0)),
            "read_over_budget_total": int(metrics_snapshot.get("read_over_budget_total", 0)),
            "recover_total": int(metrics_snapshot.get("recover_total", 0)),
            "recover_failed_total": int(metrics_snapshot.get("recover_failed_total", 0)),
            "mark_dead_total": int(getattr(self.pool, "mark_dead_total", 0) or 0),
            "stale_busy_healed_total": int(metrics_snapshot.get("stale_busy_healed_total", 0)),
            "stale_busy_heal_rounds_total": int(
                metrics_snapshot.get("stale_busy_heal_rounds_total", 0)),
        }
        health_snapshot = {}
        try:
            fn = getattr(self.pool, "health_snapshot_nonblocking", None) \
                or getattr(self.pool, "health_snapshot", None)
            if callable(fn):
                health_snapshot = dict(fn())
        except Exception:  # noqa: BLE001
            health_snapshot = {}
        return {
            "ok": True,
            "role": "executor",
            "instance_id": self.config.instance_id,
            "pid": os.getpid(),
            "uptime_ms": int((time.monotonic() - self._started_mono) * 1000),
            "ready": ready,
            "now_ms": int(time.time() * 1000),
            "pool": pool_block,
            "counters": counters,
            # W7（add-only）：分片三态健康 + 端口读统计。
            "shards_health": health_snapshot,
            "port_read_stats": self._port_read_stats(),
            # G2=B：跨进程租约只读计数聚合（additive；失败显式 unavailable/partial）。
            "lease": self._lease_agg_view(),
            "instance": {
                "offset": self.config.instance_offset,
                "http_port": int(self.config.port),
                "pid": os.getpid(),
            },
        }

    def _port_read_stats(self) -> dict:
        try:
            fn = getattr(self.port, "read_stats", None)
            if callable(fn):
                value = fn()
                return dict(value) if isinstance(value, dict) else {}
        except Exception:  # noqa: BLE001
            pass
        return {}

    # ---------------------------------------------------------------- control
    def scale(self, n_target: int, reason: str = "manual") -> dict:
        result = self.pool.scale(n_target, reason)
        self.pool.refresh()
        return result

    def drain(self, session_id: str, target_shard_id: str | None = None) -> dict:
        meta = self._meta_of(session_id)
        if meta.state == _TERMINAL:
            return {"session_id": session_id, "from_shard_id": meta.shard_id,
                    "state": "terminal", "terminal_reason": meta.terminal_reason}
        if self._shard_dead(meta):
            self._recover(meta)
            raise ExecutionError("EUREKA_SHARD_DOWN", "分片不可达，无法 drain", session_id,
                                 {"failed_shard_id": meta.recovered_from or meta.shard_id})

        if meta.state == _BUSY:
            status, payload = self._http(meta.shard_id, "POST",
                                         f"/session/{session_id}/interrupt", {})
            if status >= 400:
                self._fail(status, payload, session_id)
            self._refresh_state(meta)
            return {"session_id": session_id, "from_shard_id": meta.shard_id,
                    "state": "draining", "terminal_reason": meta.terminal_reason,
                    "handoff": False}

        candidates = [sid for sid in self.pool.eligible_shards()
                      if sid != meta.shard_id and not self._shard_dead(meta)]
        to_shard = target_shard_id or (candidates[0] if candidates else None)
        if not to_shard:
            raise ExecutionError("EUREKA_SHARD_DOWN", "无可用目标分片", session_id)
        if meta.shard_id == to_shard:
            return {"session_id": session_id, "from_shard_id": meta.shard_id,
                    "to_shard_id": to_shard, "state": "draining", "idempotent": True}

        self._refresh_state(meta)
        result = self.controller.handoff(session_id, meta.shard_id, to_shard,
                                         seq_watermark=meta.seq)
        meta.shard_id = to_shard
        meta.fencing_token = int(result["fencing_token"])
        meta.recovered_from = None
        self._adopt(meta, to_shard)
        return {"session_id": session_id, "from_shard_id": result["from_shard_id"],
                "to_shard_id": to_shard, "state": "draining",
                "fencing_token": int(result["fencing_token"]),
                "next_expected_seq": int(result["next_expected_seq"])}

    # --------------------------------------------------------------- recovery
    def _shard_dead(self, meta: SessionMeta) -> bool:
        self.pool.refresh()
        if not meta.shard_id:
            return True
        # W4：不在 pool handles 的 shard_id 视为 dead/可恢复（悬空引用不再 409 死循环）。
        try:
            shards = getattr(self.pool, "shards", None)
            if shards is not None:
                ids = set()
                for handle in shards:
                    sid = getattr(handle, "shard_id", handle)
                    if isinstance(sid, str) and sid:
                        ids.add(sid)
                if ids and meta.shard_id not in ids:
                    return True
        except Exception:  # noqa: BLE001
            pass
        try:
            if meta.shard_id in set(self.pool.dead_shards()):
                return True
        except Exception:  # noqa: BLE001
            pass
        fn = getattr(self.pool, "health_state", None)
        if callable(fn):
            try:
                if str(fn(meta.shard_id)) == "dead":
                    return True
            except Exception:  # noqa: BLE001
                pass
        return False

    def _adopt(self, meta: SessionMeta, shard_id: str, *,
               auto_resume_interrupted: bool = False,
               mark_adopted: bool = False) -> dict:
        body: dict = {"session_id": meta.session_id, "agent": meta.agent,
                      "model": meta.model}
        if auto_resume_interrupted:
            body["auto_resume_interrupted"] = True
        status, payload = self._http(shard_id, "POST", "/session/adopt", body)
        if status >= 400:
            self._fail(status, payload, meta.session_id)
        self._sync(meta, payload)
        meta.shard_id = shard_id
        self.pool.bind_session(meta.session_id, shard_id, meta.state)
        if mark_adopted:
            self._pool_mark_adopted(shard_id)
        return payload

    @staticmethod
    def _closed_terminal(events: list[dict]) -> dict | None:
        """关闭态判定（R15 W1-E7）：最新事件是 ``session.terminal`` 才返回它。"""
        if not events:
            return None
        last = max(events, key=lambda row: int(row.get("seq", -1)))
        return last if last.get("type") == _TERMINAL_EVENT else None

    def _recover(self, meta: SessionMeta) -> None:
        """分片死亡恢复（W5 = 分叉1 A + 红队 G9–G16 加固）。

        - 真 dead 才回收；healthy 复活不写；suspect 不写终态/不判死。
        - open_without_terminal → `interrupted(resumable=True)`；仅 created/binding
          无 run 事实不写终态（G10）。
        - closed completed/failed 不重写终态、不重复 adopt（G9）。
        - 并发 `_recover`：不释放他方 lease；终态竞争（FENCING_STALE/SESSION_TERMINAL）
          复查 head 已终态则复用；adopt 阶段串行防重复（G11）。
        - 终态写失败不静默吞并 adopt：记录 meta.recover_error 并显式 503（G16）。
        """
        health = _probe_pool_health(self.pool, meta.shard_id, timeout_s=2.0)
        if health == "healthy":
            # 误判/自愈：复活（探活成功已清 dead），保持会话与在飞 run 不动。
            meta.recovered_from = None
            return
        if health == "suspect":
            # 仍不确定：不写终态、不 mark_dead（调用方返回可重试错误）。
            return

        failed_shard = meta.recovered_from or meta.shard_id
        meta.recovered_from = failed_shard
        terminal: dict | None = None
        wrote_interrupted = False
        run_opener_seq = 0
        recover_error: str | None = None
        try:
            head = _port_latest_event(self.port, meta.session_id)
            if isinstance(head, dict) and head.get("type") == _TERMINAL_EVENT:
                terminal = head
            opened = False
            task_wait = False
            if terminal is None and isinstance(head, dict):
                # G10：仅 created/binding 不构成 opened；其余（part/tool/status 等）保守视为在飞。
                if head.get("type") not in _NO_RUN_EVENT_TYPES:
                    opened = True
                try:
                    rows = _port_latest_events_by_type(
                        self.port, meta.session_id,
                        ("message.user", "session.status", _TERMINAL_EVENT))
                    for row in rows:
                        rtype = row.get("type")
                        if rtype == "message.user":
                            opened = True
                            run_opener_seq = int(row.get("seq") or 0)
                        elif rtype == "session.status":
                            data = row.get("data") if isinstance(row.get("data"), dict) else {}
                            if data.get("status") == "busy":
                                opened = True
                            # G13：task_wait 以最新 session.status 的工具集为准（不限 head 类型）
                            if "task" in (data.get("tools") or []):
                                task_wait = True
                        elif rtype == _TERMINAL_EVENT and \
                                int(row.get("seq", -1)) >= int(head.get("seq", -1)):
                            terminal = row
                except Exception:  # noqa: BLE001 - 轻量分类失败回退 head 判定
                    pass
            if terminal is None and opened and not task_wait:
                lease = None
                try:
                    lease = self.port.get_lease(meta.session_id)
                except Exception:  # noqa: BLE001
                    lease = None
                try:
                    now_ms = (int(self.port.now_ms())
                              if hasattr(self.port, "now_ms") else int(time.time() * 1000))
                except Exception:  # noqa: BLE001
                    now_ms = int(time.time() * 1000)
                takeover = None
                token: int | None = None
                if lease is not None and getattr(lease, "state", None) in ("active", "draining") \
                        and int(getattr(lease, "expires_at_ms", 0) or 0) > now_ms:
                    token = int(lease.fencing_token)
                if token is None:
                    shard_hint = failed_shard
                    try:
                        placed = self.pool.shard_of(meta.session_id) if self.pool is not None else None
                        if isinstance(placed, str) and placed:
                            shard_hint = placed
                    except Exception:  # noqa: BLE001
                        pass
                    try:
                        takeover = self.port.acquire(
                            session_id=meta.session_id, executor_id="router-recover",
                            shard_id=shard_hint or "router", ttl_ms=15000)
                        token = int(takeover.fencing_token)
                    except Exception as exc:  # noqa: BLE001
                        if getattr(exc, "code", None) != "EUREKA_LEASE_HELD":
                            raise
                        token = None
                if token is not None:
                    try:
                        result = self.port.request_terminal(
                            session_id=meta.session_id, fencing_token=token,
                            reason="interrupted", resumable=True,
                            failed_shard_id=failed_shard,
                            run_opener_seq=run_opener_seq)
                        wrote_interrupted = True
                        # G11：先标 writer active（早于释放 lease/唤醒并发方），仅 writer 负责 adopt。
                        meta.recover_writer_active = True
                        terminal = {
                            "event_id": result.event_id, "seq": result.seq,
                            "appended_at_ms": result.appended_at_ms,
                            "data": {"reason": "interrupted", "resumable": True,
                                     "failed_shard_id": failed_shard},
                        }
                    except ExecutionError as exc:
                        # G11：终态已由并发方写入（SESSION_TERMINAL / FENCING_STALE）→ 复查 head。
                        if exc.code not in ("EUREKA_SESSION_TERMINAL",
                                            "EUREKA_FENCING_STALE"):
                            raise
                        head2 = _port_latest_event(self.port, meta.session_id)
                        if isinstance(head2, dict) and head2.get("type") == _TERMINAL_EVENT:
                            terminal = head2
                        else:
                            raise
                    except Exception as exc:  # noqa: BLE001 - G16：显式记录并上浮（不静默）
                        recover_error = f"terminal:{type(exc).__name__}: {exc}"
                    finally:
                        if takeover is not None:
                            _release_port_lease(
                                self.port, session_id=meta.session_id,
                                executor_id=takeover.executor_id,
                                shard_id=takeover.shard_id,
                                fencing_token=takeover.fencing_token)
        except ExecutionError:
            raise
        except Exception as exc:  # noqa: BLE001 - G16：不静默吞写失败
            recover_error = f"recover:{type(exc).__name__}: {exc}"

        if recover_error is not None and terminal is None:
            meta.recover_error = recover_error
            metric_inc = getattr(self, "_metric_inc", None)
            if callable(metric_inc):
                metric_inc("recover_failed_total")
            raise ExecutionError(
                "EUREKA_NOT_READY", f"recover 终态写入失败: {recover_error}",
                meta.session_id, {"reason": "recover_terminal_write_failed",
                                  "error": recover_error})

        # 归还旧 active lease：本轮写了终态，或无可写终态但仍需迁移（仅 created 等）。
        # G11：并发终态竞争落败方（terminal 已存在且非本轮写入）不释放他方 lease。
        if wrote_interrupted or terminal is None:
            try:
                lease = self.port.get_lease(meta.session_id)
            except Exception:  # noqa: BLE001
                lease = None
            if lease is not None and getattr(lease, "state", None) == "active":
                _release_port_lease(
                    self.port, session_id=meta.session_id,
                    executor_id=lease.executor_id, shard_id=lease.shard_id,
                    fencing_token=lease.fencing_token)
        if terminal is not None:
            data = terminal.get("data") if isinstance(terminal.get("data"), dict) else {}
            meta.state = _TERMINAL
            meta.terminal_reason = data.get("reason", "interrupted")
            meta.terminal_event_id = terminal.get("event_id")
            meta.terminal_error_code = data.get("error_code")
            raw_res = data.get("resumable")
            meta.terminal_resumable = (bool(raw_res) if isinstance(raw_res, bool)
                                       else None)
            meta.lifecycle = meta.terminal_reason
            meta.seq = int(terminal.get("seq", meta.seq))
            meta.updated_at_ms = int(terminal.get("appended_at_ms", meta.updated_at_ms))
            meta.active_message_id = None
            if self.pool is not None:
                try:
                    self.pool.mark_state(meta.session_id, _TERMINAL)
                except Exception:  # noqa: BLE001
                    pass
        metric_inc = getattr(self, "_metric_inc", None)
        if callable(metric_inc):
            metric_inc("recover_total")
        try:
            live = self.pool.alive_shards() if self.pool is not None else []
        except Exception:  # noqa: BLE001
            live = []
        if live:
            data_reason = (terminal.get("data") or {}).get("reason") \
                if isinstance(terminal, dict) and isinstance(terminal.get("data"), dict) \
                else None
            is_closed_hard = bool(terminal is not None and
                                  data_reason in ("completed", "failed"))
            writer_active = bool(getattr(meta, "recover_writer_active", False))
            pending = bool(getattr(meta, "recover_pending_adopt", False))
            should_adopt = False
            auto_resume = False
            if terminal is None:
                should_adopt = True
            elif wrote_interrupted:
                should_adopt = True
                auto_resume = True
            elif pending:
                should_adopt = True
                auto_resume = True
            elif is_closed_hard or writer_active:
                should_adopt = False  # G9/G11：closed 不 adopt；并发 writer 自行 adopt
            elif meta.recovered_from == failed_shard and meta.shard_id == failed_shard:
                should_adopt = True
            if should_adopt:
                adopt_lock = getattr(self, "_recover_adopt_lock", None)

                def _do_adopt() -> None:
                    # 双检：并发 writer 已完成迁移/清 recovered_from → 不重复 adopt。
                    if terminal is not None and not wrote_interrupted and not pending:
                        if meta.recovered_from is None or meta.shard_id != failed_shard:
                            meta.recover_writer_active = False
                            return
                    try:
                        target = self.pool.place(meta.session_id)
                        self._adopt(meta, target,
                                    auto_resume_interrupted=auto_resume,
                                    mark_adopted=True)
                    except Exception as exc:  # noqa: BLE001 - adopt 失败留可审计 pending（G16）
                        meta.recover_pending_adopt = True
                        meta.recovered_from = failed_shard
                        meta.recover_error = f"adopt:{type(exc).__name__}: {exc}"
                    else:
                        meta.recover_pending_adopt = False
                        meta.recover_error = None
                        meta.recovered_from = None
                    finally:
                        meta.recover_writer_active = False

                if adopt_lock is not None:
                    with adopt_lock:
                        _do_adopt()
                else:
                    _do_adopt()

    # ---------------------------------------------------------------- teardown
    def shutdown(self) -> None:
        # W2：停止陈旧 busy 周期自愈线程。
        try:
            stop = getattr(self, "_stale_heal_stop", None)
            if stop is not None:
                stop.set()
            with self._stale_heal_lock:
                thread = self._stale_heal_thread
            if thread is not None and thread is not threading.current_thread():
                thread.join(timeout=2.0)
        except Exception:  # noqa: BLE001
            pass
        # G2=B：停止租约计数聚合刷新器（先于 pool / 连接关闭）。
        try:
            self._lease_agg_stop.set()
            with self._lease_agg_lock:
                thread = self._lease_agg_thread
            if thread is not None and thread is not threading.current_thread():
                thread.join(timeout=3.0)
        except Exception:  # noqa: BLE001
            pass
        # A5：停止全局刷新器（先于 port/http_pool 关闭，避免其访问已关闭上游）。
        try:
            self._global_poll_stop.set()
            self._global_wake.set()
            with self._global_poll_lock:
                thread = self._global_poll_thread
            if thread is not None and thread is not threading.current_thread():
                thread.join(timeout=2.0)
        except Exception:  # noqa: BLE001
            pass
        # C2：关闭 readmodel（先于 pool / port 关闭）。
        _rm = self._readmodel
        if _rm is not None:
            _projector, _query = _rm
            for _obj in (_query, _projector):
                try:
                    _obj.close()
                except Exception:  # noqa: BLE001
                    pass
            self._readmodel = None
        # K1：关闭 status 快照的账本签名只读连接。
        _sig_conn = self._status_sig_conn
        if _sig_conn is not None:
            try:
                _sig_conn.close()
            except Exception:  # noqa: BLE001
                pass
            self._status_sig_conn = None
        # D3：关闭 readmodel catch_up 的账本签名只读连接。
        _rm_sig_conn = self._rm_sig_conn
        if _rm_sig_conn is not None:
            try:
                _rm_sig_conn.close()
            except Exception:  # noqa: BLE001
                pass
            self._rm_sig_conn = None
        try:
            store = self._terminal_txn
            if store is not None:
                try:
                    store.close()
                except Exception:  # noqa: BLE001
                    pass
        finally:
            try:
                pool = getattr(self, "pool", None)
                shutdown_fn = getattr(pool, "shutdown", None) if pool is not None else None
                if callable(shutdown_fn):
                    shutdown_fn()
            finally:
                try:
                    http_pool = getattr(self, "_http_pool", None)
                    close_fn = getattr(http_pool, "close", None) if http_pool is not None else None
                    if callable(close_fn):
                        close_fn()
                except Exception:  # noqa: BLE001
                    pass
                try:
                    port = getattr(self, "port", None)
                    close_fn = getattr(port, "close", None) if port is not None else None
                    if callable(close_fn):
                        close_fn()
                except Exception:  # noqa: BLE001
                    pass

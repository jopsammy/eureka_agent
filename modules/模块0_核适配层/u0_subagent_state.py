# -*- coding: utf-8 -*-
"""U0 桥侧子会话唯一状态机（SubagentState Machine）——f14 SB2 / E54。

变更文档：.trae/documents/20261001_模块0_子会话状态单一权威.md
依据：plans/01 §3.1（唯一状态机）/§3.2（派生投影）/§3.3（状态权威三层）/§3.4（残留卫生）/§2.5（信封最小化）；
      spec §四 I7~I12 + M1/M2/M3；§五 IV4。
契约唯一真相源：public/schema/subagent/subagent_state.schema.json（SB0① 冻结，**只读消费**）。

定位（本模块是「执行态权威 → 唯一状态机」在桥侧的**唯一落点**）：
- 状态全集 = 基态 {requested,spawning,running,blocked,settling} + 终态 {succeeded,failed,cancelled,unknown}；
- 转移合法性与契约 `transitions` **严格一致**；非法转移 **fail-loud**（SubagentStateError）；
- 派生投影 isRunning/isTerminal/isBlocked 必须由本状态机派生（新增第 8 类判定源即违规）；
- unknown = 未判定（既非收口亦非不可达），显式呈现且触发对账；为唯一可逆终态；
- 状态权威三层（plans/01 §3.3）：① 内核事件（map_kernel_event）= 执行态权威；
  ② Madoka 事务（map_madoka_status）= 治理态权威；③ 注册表 = 投影与聚合（含超时/断流兜底）。

信封最小化（M1/M3，plans/01 §2.5）：状态**不内联进事件信封**；消费端由 state 派生投影
（O(1) 查表、运行期零 I/O）。IV6 状态主权：注册表只读投影，不提供「子会话直写主状态」的口子。
"""

import json
import os
import threading
import time
from collections import OrderedDict
from typing import Any, Callable, Dict, List, Optional, Set

__all__ = [
    "SubagentStateError",
    "SUBAGENT_STATES",
    "BASE_STATES",
    "TERMINAL_STATES",
    "FAILURE_KINDS",
    "EVIDENCE_KINDS",
    "TRANSITIONS",
    "DERIVED_PROJECTIONS",
    "STATE_VERSION",
    "DEFAULT_STALE_MAX_AGE_MS",
    "DEFAULT_SUBAGENT_TERMINAL_MAX",
    "DEFAULT_SUBAGENT_TERMINAL_TTL_S",
    "is_legal_transition",
    "assert_legal_transition",
    "is_terminal_state",
    "is_base_state",
    "derive_projections",
    "state_from_block_status",
    "state_from_topic_loading",
    "state_from_message_status",
    "state_from_child_lifecycle",
    "child_lifecycle_of_state",
    "map_kernel_event",
    "map_madoka_status",
    "coerce_legacy_state",
    "shortest_transition_path",
    "is_stale",
    "reconcile_state",
    "SubagentStateRegistry",
    # ---- 生产接线（f14 SB2b / E54 补强）：内核事件 → 状态机 ingest/投影 ----
    "now_ms",
    "production_registry",
    "feed_kernel_event",
    "project_session",
    "running_sessions",
    "settle_session",
    "reconcile_terminal",
    "reconcile_stale",
    "forget_session",
    # ---- U5p 终态淘汰 / 周期清理（Wave 5） ----
    "evict_terminal",
    "periodic_maintenance",
]

STATE_VERSION = 1
DEFAULT_STALE_MAX_AGE_MS = 30 * 60 * 1000

# U5p（Wave 5）终态淘汰默认值——冻结策略见 test_reports/longrun_soak/GOVERNANCE_POLICY.md §3
DEFAULT_SUBAGENT_TERMINAL_MAX = 2000
DEFAULT_SUBAGENT_TERMINAL_TTL_S = 86400


def _env_flag(name: str, default: bool = True) -> bool:
    raw = os.environ.get(name)
    if raw is None:
        return default
    return str(raw).strip().lower() not in ("0", "false", "off", "no", "")


def _env_int(name: str, default: int) -> int:
    raw = os.environ.get(name)
    if raw is None or str(raw).strip() == "":
        return default
    try:
        return int(str(raw).strip())
    except (TypeError, ValueError):
        return default


def _env_eviction_enabled() -> bool:
    return _env_flag("EUREKA_SUBAGENT_EVICTION", True)


def _env_terminal_max() -> int:
    return _env_int("EUREKA_SUBAGENT_TERMINAL_MAX", DEFAULT_SUBAGENT_TERMINAL_MAX)


def _env_terminal_ttl_ms() -> int:
    return int(_env_int("EUREKA_SUBAGENT_TERMINAL_TTL_S", DEFAULT_SUBAGENT_TERMINAL_TTL_S)) * 1000

SUBAGENT_STATES: List[str] = [
    "requested",
    "spawning",
    "running",
    "blocked",
    "settling",
    "succeeded",
    "failed",
    "cancelled",
    "unknown",
]
BASE_STATES: List[str] = ["requested", "spawning", "running", "blocked", "settling"]
TERMINAL_STATES: List[str] = ["succeeded", "failed", "cancelled", "unknown"]
FAILURE_KINDS: List[str] = ["error", "human_aborted", "timeout"]
EVIDENCE_KINDS: List[str] = ["action_receipt", "cancel_reason"]

# 权威转移表（契约 transitions.default 镜像；漂移由离线用例守护，I12）
TRANSITIONS: List[Dict[str, Any]] = [
    {"from": ["requested"], "to": ["spawning"]},
    {"from": ["spawning"], "to": ["running"]},
    {"from": ["spawning"], "to": ["failed"], "failureKind": ["error"]},
    {"from": ["running"], "to": ["blocked"]},
    {"from": ["blocked"], "to": ["running"]},
    {"from": ["running", "blocked"], "to": ["settling"]},
    {"from": ["settling"], "to": ["succeeded", "failed", "cancelled", "unknown"]},
    {"from": ["running"], "to": ["failed"], "failureKind": ["error", "timeout", "human_aborted"]},
    {"from": ["running"], "to": ["cancelled"]},
    {"from": ["requested", "spawning", "running", "blocked", "settling"], "to": ["unknown"]},
    {"from": ["unknown"], "to": ["succeeded", "failed", "cancelled"]},
    {
        "from": ["succeeded", "failed", "cancelled"],
        "to": ["failed"],
        "failureKind": ["human_aborted", "timeout", "error"],
        "evidence": ["action_receipt", "cancel_reason"],
    },
]

DERIVED_PROJECTIONS: Dict[str, Dict[str, Any]] = {
    "isRunning": {"expr": "state in {spawning, running, settling}", "states": ["spawning", "running", "settling"]},
    "isTerminal": {"expr": "state in {succeeded, failed, cancelled, unknown}", "states": list(TERMINAL_STATES)},
    "isBlocked": {"expr": "state == blocked", "states": ["blocked"]},
}

_STATE_SET: Set[str] = set(SUBAGENT_STATES)


class SubagentStateError(ValueError):
    """非法状态值 / 非法转移 —— fail-loud（禁止静默兜底）。"""


def is_base_state(state: Any) -> bool:
    return isinstance(state, str) and state in BASE_STATES


def is_terminal_state(state: Any) -> bool:
    return isinstance(state, str) and state in TERMINAL_STATES


def is_legal_transition(frm: Any, to: Any, failure_kind: Optional[str] = None,
                        evidence_kind: Optional[str] = None) -> bool:
    """转移合法性求值（含封闭枚举校验；非法状态值即 False）。"""
    if not isinstance(frm, str) or not isinstance(to, str):
        return False
    if frm not in _STATE_SET or to not in _STATE_SET:
        return False
    if frm == to:
        return True
    for t in TRANSITIONS:
        if frm not in t["from"]:
            continue
        if to not in t["to"]:
            continue
        evidence = t.get("evidence")
        if evidence and (not evidence_kind or evidence_kind not in evidence):
            continue
        if to != "failed":
            return True
        fk = t.get("failureKind")
        if not fk:
            return True
        if failure_kind is None:
            return True
        if failure_kind in fk:
            return True
    return False


def assert_legal_transition(frm: Any, to: Any, failure_kind: Optional[str] = None,
                            evidence_kind: Optional[str] = None) -> None:
    """非法转移 fail-loud。"""
    if not isinstance(frm, str) or frm not in _STATE_SET:
        raise SubagentStateError("非法状态值 from=%r（不在封闭枚举内）" % (frm,))
    if not isinstance(to, str) or to not in _STATE_SET:
        raise SubagentStateError("非法状态值 to=%r（不在封闭枚举内）" % (to,))
    if not is_legal_transition(frm, to, failure_kind, evidence_kind):
        suffix = "(%s%s)" % (failure_kind or "", ("[%s]" % evidence_kind) if evidence_kind else "")
        raise SubagentStateError(
            "非法状态转移 %s → %s%s（违背 subagent_state.schema.json 转移表）" % (frm, to, suffix)
        )


def derive_projections(state: str) -> Dict[str, bool]:
    """派生投影（唯一口径：一切「是否运行中 / 是否收口」判定由此得出）。"""
    if not isinstance(state, str) or state not in _STATE_SET:
        raise SubagentStateError("derive_projections: 非法状态值 %r" % (state,))
    return {
        "isRunning": state in ("spawning", "running", "settling"),
        "isTerminal": state in TERMINAL_STATES,
        "isBlocked": state == "blocked",
    }


# ---------------------------------------------------------------------------
# 原始信号单点映射器（7 源收敛的映射真源）
# ---------------------------------------------------------------------------

def state_from_block_status(status: Any) -> str:
    return {
        "pending": "requested",
        "processing": "spawning",
        "streaming": "spawning",
        "writing": "running",
        "paused": "blocked",
        "success": "succeeded",
        "done": "succeeded",
        "error": "failed",
        "failed": "failed",
    }.get(status if isinstance(status, str) else "", "unknown")


def state_from_topic_loading(loading: bool) -> str:
    return "running" if loading else "succeeded"


def state_from_message_status(status: Any) -> str:
    return {
        "pending": "requested",
        "processing": "running",
        "streaming": "running",
        "success": "succeeded",
        "error": "failed",
    }.get(status if isinstance(status, str) else "", "unknown")


def state_from_child_lifecycle(lifecycle: Any) -> str:
    return {
        "idle": "requested",
        "opening": "spawning",
        "running": "running",
        "stopping": "settling",
        "succeeded": "succeeded",
        "failed": "failed",
        "unknown": "unknown",
    }.get(lifecycle if isinstance(lifecycle, str) else "", "unknown")


def child_lifecycle_of_state(state: str) -> str:
    return {
        "requested": "idle",
        "spawning": "opening",
        "running": "running",
        "blocked": "running",
        "settling": "stopping",
        "succeeded": "succeeded",
        "failed": "failed",
        "cancelled": "failed",
        "unknown": "unknown",
    }.get(state, "unknown")


def _kernel_event_reason(event: Dict[str, Any], data: Dict[str, Any]) -> Optional[str]:
    """从内核事件提取终态原因（容错多种载荷形状，不臆造）。

    来源优先级：顶层 ``reason`` → ``data.reason`` → ``data.terminal_reason`` →
    ``data.terminal.reason``。缺失 / 非字符串 → None（legacy idle 语义）。
    """
    for candidate in (event.get("reason"), data.get("reason"), data.get("terminal_reason")):
        if isinstance(candidate, str) and candidate:
            return candidate
    terminal = data.get("terminal")
    if isinstance(terminal, dict):
        candidate = terminal.get("reason")
        if isinstance(candidate, str) and candidate:
            return candidate
    return None


def map_kernel_event(event: Any) -> Optional[Dict[str, Any]]:
    """内核事件 → 转移（执行态权威，plans/01 §3.3 第 1 层）。

    FIX-3（2026-12-11）：终态必须按 ``reason`` 区分——``failed`` / ``interrupted``
    → ``failed``（failureKind=error），``completed`` → ``succeeded``。旧实现对
    ``session.idle`` 无条件 ``succeeded``，且缺 ``session.terminal`` 分支，导致
    provider 失败 / 中断的子会话在集群树与合成 finish 上被显示为「完成」。
    无 reason 的 legacy idle 仍按 succeeded（向后兼容）。
    """
    if not isinstance(event, dict) or not isinstance(event.get("type"), str):
        return None
    etype = event["type"]
    data = event.get("data") if isinstance(event.get("data"), dict) else {}
    status = event.get("status")
    if status is None:
        status = data.get("status")
    if isinstance(status, dict):
        status = status.get("type")
    if etype == "session.status":
        if status in ("busy", "running"):
            return {"to": "running"}
        if status == "idle":
            reason = _kernel_event_reason(event, data)
            if reason in ("failed", "interrupted"):
                return {"to": "failed", "failureKind": "error"}
            if reason == "completed":
                return {"to": "succeeded"}
            return {"to": "settling"}
        return None
    if etype == "session.terminal":
        reason = _kernel_event_reason(event, data)
        if reason in ("failed", "interrupted"):
            return {"to": "failed", "failureKind": "error"}
        if reason == "completed":
            return {"to": "succeeded"}
        return None
    if etype == "step.ended":
        return {"to": "settling"}
    if etype == "session.idle":
        reason = _kernel_event_reason(event, data)
        if reason in ("failed", "interrupted"):
            return {"to": "failed", "failureKind": "error"}
        return {"to": "succeeded"}
    if etype == "step.failed":
        return {"to": "failed", "failureKind": "error"}
    return None


def map_madoka_status(status: Any) -> Optional[Dict[str, Any]]:
    """Madoka 事务 → 转移（治理态权威，plans/01 §3.3 第 2 层）。"""
    return {
        "running": {"to": "running"},
        "awaiting_human": {"to": "blocked"},
        "execution_succeeded": {"to": "succeeded"},
        "execution_failed": {"to": "failed", "failureKind": "error"},
    }.get(status if isinstance(status, str) else None)  # type: ignore[arg-type]


def coerce_legacy_state(raw: Any) -> str:
    if not isinstance(raw, str) or not raw:
        return "unknown"
    if raw in _STATE_SET:
        return raw
    return state_from_block_status(raw)


# ---------------------------------------------------------------------------
# 残留卫生（plans/01 §3.4）
# ---------------------------------------------------------------------------

def is_stale(record: Dict[str, Any], now: int, max_age_ms: int = DEFAULT_STALE_MAX_AGE_MS) -> bool:
    return (now - int(record.get("asOf", 0))) > max_age_ms


def reconcile_state(record: Dict[str, Any], now: int, max_age_ms: int = DEFAULT_STALE_MAX_AGE_MS) -> str:
    if is_terminal_state(record.get("state")):
        return record["state"]
    return "unknown" if is_stale(record, now, max_age_ms) else record["state"]


# ---------------------------------------------------------------------------
# 契约驱动的最短合法路径（禁止跳步）
# ---------------------------------------------------------------------------

def shortest_transition_path(frm: str, to: str, failure_kind: Optional[str] = None) -> Optional[List[str]]:
    """返回 frm 之后到达 to 的最短合法路径；failure_kind 感知（末段边须接纳该 failureKind）。"""
    if frm not in _STATE_SET or to not in _STATE_SET:
        return None
    if frm == to:
        return []
    queue: List[List[str]] = [[frm]]
    visited: Set[str] = {frm}
    while queue:
        path = queue.pop(0)
        cur = path[-1]
        for t in TRANSITIONS:
            if cur not in t["from"]:
                continue
            for nxt in t["to"]:
                if nxt == to:
                    if to == "failed" and not is_legal_transition(cur, "failed", failure_kind):
                        continue
                    return path[1:] + [nxt]
                if nxt not in visited:
                    visited.add(nxt)
                    queue.append(path + [nxt])
    return None


# ---------------------------------------------------------------------------
# 状态注册表（状态权威 + 订阅 + 残留卫生）
# ---------------------------------------------------------------------------

class SubagentStateRegistry:
    """状态注册表（状态权威 + 订阅 + 残留卫生 + U5p 终态淘汰）。

    U5p（Wave 5）：终态记录按 LRU + 时间/数量双上限保留；**非终态永不淘汰**；
    淘汰后 `get()` 返回 `unknown`/`archived` tombstone，**绝不复活为 requested**。
    线程安全：SSE ingest 线程与桥周期看护线程并发读写，故读写/淘汰以 RLock 原子化。
    """

    def __init__(self, now: Optional[Callable[[], int]] = None,
                 max_age_ms: int = DEFAULT_STALE_MAX_AGE_MS,
                 terminal_max: Optional[int] = None,
                 terminal_ttl_ms: Optional[int] = None,
                 eviction_enabled: Optional[bool] = None) -> None:
        self._records: Dict[str, Dict[str, Any]] = {}
        self._listeners: List[Callable[[Dict[str, Any]], None]] = []
        self._now = now or (lambda: 0)
        self._max_age_ms = max_age_ms
        # U5p 终态淘汰配置（缺省读 env；显式入参优先，供测试/调用方覆盖）
        self.eviction_enabled = _env_eviction_enabled() if eviction_enabled is None else bool(eviction_enabled)
        self.terminal_max = _env_terminal_max() if terminal_max is None else int(terminal_max)
        self.terminal_ttl_ms = _env_terminal_ttl_ms() if terminal_ttl_ms is None else int(terminal_ttl_ms)
        # 终态 LRU 序（sid -> None，OrderedDict 保持插入/访问序）与有界归档墓碑
        self._terminal_order: "OrderedDict[str, None]" = OrderedDict()
        self._archived: "OrderedDict[str, Dict[str, Any]]" = OrderedDict()
        self._lock = threading.RLock()

    def get(self, session_id: str) -> Dict[str, Any]:
        with self._lock:
            rec = self._records.get(session_id)
            if rec is not None:
                if is_terminal_state(rec.get("state")) and session_id in self._terminal_order:
                    self._terminal_order.move_to_end(session_id)  # LRU：访问刷新近期性
                return rec
            tomb = self._archived.get(session_id)
            if tomb is not None:
                self._archived.move_to_end(session_id)
                return dict(tomb)  # 副本，防外部改写墓碑
            return {"sessionId": session_id, "state": "requested", "stateVersion": STATE_VERSION,
                    "asOf": self._now()}

    def project(self, session_id: str) -> Dict[str, Any]:
        with self._lock:
            rec = self.get(session_id)
            proj = derive_projections(rec["state"])
            proj.update(
                {
                    "state": rec["state"],
                    "failureKind": rec.get("failureKind"),
                    "stale": is_stale(rec, self._now(), self._max_age_ms),
                    "archived": bool(rec.get("archived")),
                }
            )
            if rec.get("priorState") is not None:
                proj["priorState"] = rec.get("priorState")
            return proj

    def apply(self, session_id: str, to: str, failure_kind: Optional[str] = None,
              at: Optional[int] = None, evidence: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        with self._lock:
            cur = self.get(session_id)
            if cur["state"] == to and cur.get("failureKind") == failure_kind:
                return cur
            evidence_kind = evidence.get("kind") if isinstance(evidence, dict) else None
            assert_legal_transition(cur["state"], to, failure_kind, evidence_kind)
            timestamp = at if at is not None else self._now()
            nxt = {
                "sessionId": session_id,
                "state": to,
                "failureKind": failure_kind if to == "failed" else None,
                "stateVersion": STATE_VERSION,
                "asOf": timestamp,
            }
            if isinstance(evidence, dict):
                audit_entry = dict(evidence)
                audit_entry["priorState"] = cur["state"]
                audit_entry["at"] = timestamp
                nxt["lastEvidence"] = audit_entry
                nxt["audit"] = (list(cur.get("audit") or []) + [audit_entry])[-16:]
            self._records[session_id] = nxt
            if is_terminal_state(to):
                # 终态：记录进入 LRU 序 + 记录终态时刻（TTL 基准），并按数量上限淘汰
                nxt["terminalAt"] = timestamp
                self._terminal_order[session_id] = None
                self._terminal_order.move_to_end(session_id)
                self._evict_count_locked(timestamp)
            for listener in self._listeners:
                try:
                    listener(nxt)
                except Exception:  # noqa: BLE001 —— 订阅者隔离
                    pass
            return nxt

    def drive_to(self, session_id: str, to: str, failure_kind: Optional[str] = None,
                 at: Optional[int] = None, evidence: Optional[Dict[str, Any]] = None,
                 allow_terminal_noop: bool = False) -> Dict[str, Any]:
        with self._lock:
            cur = self.get(session_id)
            if cur["state"] == to:
                return cur
            if is_terminal_state(cur["state"]):
                if cur["state"] == "unknown" and to in ("succeeded", "failed", "cancelled"):
                    pass
                elif to == "failed" and evidence:
                    return self.apply(session_id, "failed", failure_kind, at, evidence)
                elif to == "failed" and cur["state"] != "failed" and not allow_terminal_noop:
                    raise SubagentStateError(
                        "终态重置缺少证据：%s → failed（须 action_receipt / cancel_reason）" % cur["state"]
                    )
                else:
                    return cur
            path = shortest_transition_path(cur["state"], to, failure_kind)
            if not path:
                raise SubagentStateError("drive_to: 从 %s 无可达 %s 的合法路径" % (cur["state"], to))
            last = cur
            for idx, step_state in enumerate(path):
                is_last = idx == len(path) - 1
                last = self.apply(session_id, step_state, failure_kind if is_last else None, at,
                                   evidence if is_last else None)
            return last

    def spawn(self, session_id: str, at: Optional[int] = None) -> Dict[str, Any]:
        return self.drive_to(session_id, "spawning", at=at)

    def settle_from_evidence(self, session_id: str, to: str,
                             failure_kind: Optional[str] = None, at: Optional[int] = None,
                             evidence: Optional[Dict[str, Any]] = None,
                             allow_terminal_noop: bool = False) -> Dict[str, Any]:
        return self.drive_to(session_id, to, failure_kind, at, evidence, allow_terminal_noop)

    def reconcile_terminal(self, session_id: str, failure_kind: str,
                           evidence: Dict[str, Any], at: Optional[int] = None) -> Dict[str, Any]:
        """终态重置入口：仅 main action receipt / late cancel_reason 证据。"""
        with self._lock:
            cur = self.get(session_id)
            if cur["state"] == "failed" and cur.get("failureKind") == failure_kind:
                return cur
            if is_terminal_state(cur["state"]):
                return self.apply(session_id, "failed", failure_kind, at, evidence)
            return self.drive_to(session_id, "failed", failure_kind, at, evidence)

    def ingest_kernel_event(self, session_id: str, event: Any, at: Optional[int] = None) -> None:
        mapped = map_kernel_event(event)
        if not mapped:
            return
        self.drive_to(session_id, mapped["to"], mapped.get("failureKind"), at)

    def ingest_madoka_status(self, session_id: str, status: Any, at: Optional[int] = None) -> None:
        mapped = map_madoka_status(status)
        if not mapped:
            return
        self.drive_to(session_id, mapped["to"], mapped.get("failureKind"), at)

    def ingest_block_status(self, session_id: str, block_status: Any, at: Optional[int] = None) -> None:
        to = state_from_block_status(block_status)
        if to == "unknown":
            return
        self.drive_to(session_id, to, at=at)

    def ingest_topic_loading(self, topic_id: str, loading: bool, at: Optional[int] = None) -> None:
        self.drive_to(topic_id, state_from_topic_loading(loading), at=at)

    def is_running(self, session_id: str) -> bool:
        return derive_projections(self.get(session_id)["state"])["isRunning"]

    def running_ids(self) -> List[str]:
        with self._lock:
            return [sid for sid, rec in self._records.items() if derive_projections(rec["state"])["isRunning"]]

    def reconcile(self, at: Optional[int] = None) -> List[str]:
        with self._lock:
            now = at if at is not None else self._now()
            swept: List[str] = []
            for sid in list(self._records.keys()):
                rec = self.get(sid)
                if not is_terminal_state(rec["state"]) and is_stale(rec, now, self._max_age_ms):
                    self.apply(sid, "unknown", None, now)
                    swept.append(sid)
            return swept

    # ---- U5p：终态淘汰（LRU + 时间/数量双上限） --------------------------------

    def _evict_count_locked(self, now: int) -> int:
        """数量上限淘汰（调用方须持锁）：超出 terminal_max 时淘汰最早进入终态者。"""
        if not self.eviction_enabled or self.terminal_max <= 0:
            return 0
        removed = 0
        while len(self._terminal_order) > self.terminal_max:
            old_sid, _ = self._terminal_order.popitem(last=False)
            old_rec = self._records.pop(old_sid, None)
            if old_rec is not None:
                self._archive_locked(old_sid, old_rec, now, "count", already_removed=True)
                removed += 1
        return removed

    def _archive_locked(self, session_id: str, rec: Dict[str, Any], now: int, reason: str,
                        already_removed: bool = False) -> None:
        """把终态记录转入有界归档 tombstone（调用方须持锁）。"""
        if not already_removed:
            self._records.pop(session_id, None)
            self._terminal_order.pop(session_id, None)
        tomb = {
            "sessionId": session_id,
            "state": "unknown",          # 契约内终态；不新增 public schema 枚举
            "stateVersion": STATE_VERSION,
            "asOf": now,
            "archived": True,
            "archivedAt": now,
            "priorState": rec.get("state"),
            "reason": "evicted_" + reason,
        }
        self._archived[session_id] = tomb
        self._archived.move_to_end(session_id)
        # 墓碑本身同受数量上限约束（防 long-run 无界增长）；保留窗内仍不复活
        if self.terminal_max > 0:
            while len(self._archived) > self.terminal_max:
                self._archived.popitem(last=False)

    def evict_terminal(self, at: Optional[int] = None) -> int:
        """终态淘汰入口：TTL 超时 + 数量上限；非终态不动；返回淘汰条数。"""
        with self._lock:
            if not self.eviction_enabled:
                return 0
            now = at if at is not None else self._now()
            removed = 0
            if self.terminal_ttl_ms > 0:
                for sid in list(self._records.keys()):
                    rec = self._records.get(sid)
                    if rec is None or not is_terminal_state(rec.get("state")):
                        continue
                    terminal_at = int(rec.get("terminalAt", rec.get("asOf", 0)))
                    if now - terminal_at > self.terminal_ttl_ms:
                        self._archive_locked(sid, rec, now, "ttl")
                        removed += 1
            removed += self._evict_count_locked(now)
            return removed

    def terminal_count(self) -> int:
        with self._lock:
            return len(self._terminal_order)

    def is_archived(self, session_id: str) -> bool:
        with self._lock:
            return session_id in self._archived

    def remove(self, session_id: str) -> None:
        with self._lock:
            self._records.pop(session_id, None)
            self._terminal_order.pop(session_id, None)
            self._archived.pop(session_id, None)

    def subscribe(self, listener: Callable[[Dict[str, Any]], None]) -> Callable[[], None]:
        self._listeners.append(listener)

        def _off() -> None:
            try:
                self._listeners.remove(listener)
            except ValueError:
                pass

        return _off

    def size(self) -> int:
        with self._lock:
            return len(self._records)

    def clear(self) -> None:
        with self._lock:
            self._records.clear()
            self._terminal_order.clear()
            self._archived.clear()


def _contract_path() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.dirname(os.path.dirname(here))
    return os.path.join(root, "public", "schema", "subagent", "subagent_state.schema.json")


def load_contract() -> Dict[str, Any]:
    """启动期一次加载契约（供离线漂移守护/校验；不在运行期热路径调用）。"""
    with open(_contract_path(), encoding="utf-8") as f:
        return json.load(f)


# ---------------------------------------------------------------------------
# 生产接线（f14 SB2b / E54 补强）：内核事件 → 状态机 ingest/投影
# ---------------------------------------------------------------------------
# 定位：SB2 交付了唯一状态机，但桥侧生产路径**只存在模块、无生产 import**（GN-004 O-1）。
# 本段为**进程级生产单例注册表**与薄封装——桥 SSE 转发 loop 每帧 ingest 内核事件（写面），
# 一切「是否运行中/是否收口」判定读其派生投影（读面），消除「只写不读 / 模块未接线」。
# 复杂度纪律（M1/M3）：静态表 + 字典查表，同步 O(1)、运行期零 I/O（真实时钟仅读系统时间）。


def now_ms() -> int:
    """毫秒时间源（残留卫生 asOf/reconcile 依赖真实时钟）。"""
    return int(time.time() * 1000)


# 进程级单例（桥侧唯一状态权威）——真实时钟
_PRODUCTION_REGISTRY = SubagentStateRegistry(now=now_ms)


def production_registry() -> SubagentStateRegistry:
    """桥侧生产唯一状态权威（内核事件 ingest + 投影读取的唯一入口）。"""
    return _PRODUCTION_REGISTRY


def feed_kernel_event(session_id: str, event: Any, at: Optional[int] = None) -> None:
    """内核事件 → 状态机（执行态权威 **写面**）。

    非法跳变（SubagentStateError）在桥接边界 **fail-soft**：不阻断 SSE loop，
    状态权威保持上一合法值（drive_to 在无可达路径时于写入前抛出，无部分写）。
    """
    if not session_id:
        return
    try:
        _PRODUCTION_REGISTRY.ingest_kernel_event(session_id, event, at)
    except SubagentStateError:
        return


def project_session(session_id: str) -> Dict[str, Any]:
    """读取某会话的状态机投影（**读面**；「是否运行中/是否收口」唯一口径）。"""
    return _PRODUCTION_REGISTRY.project(session_id)


def running_sessions() -> List[str]:
    """当前运行中会话 id 列表（**读面**）。"""
    return _PRODUCTION_REGISTRY.running_ids()


def settle_session(session_id: str, to: str, failure_kind: Optional[str] = None,
                   at: Optional[int] = None, evidence: Optional[Dict[str, Any]] = None,
                   allow_terminal_noop: bool = False) -> Dict[str, Any]:
    """凭证据对账收口（**写面**；终态不可逆，unknown 除外；终态重置须证据）。"""
    return _PRODUCTION_REGISTRY.settle_from_evidence(
        session_id, to, failure_kind, at, evidence, allow_terminal_noop
    )


def reconcile_terminal(session_id: str, failure_kind: str, evidence: Dict[str, Any],
                       at: Optional[int] = None) -> Dict[str, Any]:
    """终态重置生产入口（action_receipt / cancel_reason 证据门）。"""
    return _PRODUCTION_REGISTRY.reconcile_terminal(session_id, failure_kind, evidence, at)


def reconcile_stale(at: Optional[int] = None) -> List[str]:
    """残留卫生对账（**写面**）：陈旧非终态 → 显式 unknown；返回被清理 id。"""
    return _PRODUCTION_REGISTRY.reconcile(at)


def forget_session(session_id: str) -> None:
    """会话删除显式清理（**写面**）。"""
    _PRODUCTION_REGISTRY.remove(session_id)


def evict_terminal(at: Optional[int] = None) -> int:
    """终态淘汰生产入口（U5p）：LRU + 时间/数量双上限；非终态不动；返回淘汰条数。"""
    return _PRODUCTION_REGISTRY.evict_terminal(at)


def periodic_maintenance(at: Optional[int] = None) -> Dict[str, int]:
    """桥既有周期看护入口（U5p）：残留对账（陈旧非终态→unknown）+ 终态淘汰。

    由 `u0_http_bridge._bridge_periodic_tick` 在**既有**周期看护线程内调用，
    **不新增定时器/线程**；异常由桥侧 `_bridge_subagent_maintenance` 有界捕获。
    """
    swept = reconcile_stale(at)
    evicted = evict_terminal(at)
    return {"swept": len(swept), "evicted": evicted}

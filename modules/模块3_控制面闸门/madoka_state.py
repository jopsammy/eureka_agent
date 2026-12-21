# -*- coding: utf-8 -*-
"""f26 W4-M1 WP1 · Madoka 抽象层的单一状态源（外层启闭）。

定位
----
`madoka_state` 是 madoka 层「开 / 关」的唯一进程内状态源（spec §〇.1/§〇.3）：

- **开（eureka）** = madoka 层生效：档位、治理派发、自压缩、委派、U6、IDE、黑盒、
  多开、eureka 提示词等 eureka 特有面可用。
- **关（chatbox）** = madoka 不发生 = 纯 chatbox：一切 eureka 特有面不可达 / 不生效；
  内层档位**不生效且不报错**（tier 值可保留，但 `effective_tier()` 返回 None）。

不变量
------
- **单一状态源**：各子部分只读本模块，不各自造开关。
- **上下文保持**：`set_enabled()` 只切 madoka 层生效与否，不清会话 / 不改 session_id；
  `context_preserved()` 供启闭前后会话连续性断言。
- **幂等**：重复设置同一状态不产生新 revision、不写审计。
- **chat 态档位不报错**：`set_tier()` 在关闭态仍接受并保留值，`effective_tier()` 返回 None。
- **档位不关审查庭**：本模块不触碰 `review_court_active`（I1/I12）。

边界
----
- 只承载状态与门控判定；**不**直接改 cherry / 核 / 桥的代码，也不写 `public/`。
- 持久化落点 = `<模块3>/data/logs/madoka_state.json`（`EUREKA_MADOKA_STATE_PATH` 可覆盖）；
  审计 append-only 落点 = 同目录 `madoka_state_events.jsonl`
  （`EUREKA_MADOKA_AUDIT_PATH` 可覆盖）。两者均在本模块数据域，不进 `public/`。
- 本模块默认 `enabled=True`（保持既有测试与未接线场景的现状行为）；UI/桥显式写入后以
  写入值为准。
"""

from __future__ import annotations

import json
import os
import threading
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, FrozenSet, List, Optional

__all__ = [
    "MADOKA_OFF",
    "MADOKA_ON",
    "MadokaStateError",
    "MadokaState",
    "MADOKA_CAPABILITY_IDS",
    "ALWAYS_AVAILABLE_CAPABILITIES",
    "is_enabled",
    "get_state",
    "set_enabled",
    "set_tier",
    "effective_tier",
    "is_capability_available",
    "context_preserved",
    "snapshot",
    "capability_snapshot",
    "reset_for_test",
    "STATE_PATH_ENV",
    "AUDIT_PATH_ENV",
]

MADOKA_ON = "eureka"
MADOKA_OFF = "chatbox"

PHASE_CHATBOX = "chatbox"
PHASE_EUREKA = "eureka"
PHASES: FrozenSet[str] = frozenset({PHASE_CHATBOX, PHASE_EUREKA})

STATE_PATH_ENV = "EUREKA_MADOKA_STATE_PATH"
AUDIT_PATH_ENV = "EUREKA_MADOKA_AUDIT_PATH"

_MODULE_DIR = Path(__file__).resolve().parent
_DEFAULT_STATE_PATH = _MODULE_DIR / "data" / "logs" / "madoka_state.json"
_DEFAULT_AUDIT_PATH = _MODULE_DIR / "data" / "logs" / "madoka_state_events.jsonl"

#: eureka 相对 chatbox 的差异全集（与 WP7 `madoka_manifest.json` v1.0.0 的 43 项 id 对齐）。
#: 本模块只做「是否可达」的布尔门控，不复制各门控点的实现。
MADOKA_CAPABILITY_IDS: FrozenSet[str] = frozenset(
    {
        "madoka-switch",
        "eureka-toggle",
        "madoka-core",
        "use-madoka-mode",
        "agents-route",
        "route-guard",
        "sidebar-mount",
        "tab-mount",
        "u6-global-gate",
        "governance-render-family",
        "ide-panel-dock",
        "hsg-entry",
        "eureka-agent-routing",
        "eureka-agent-service",
        "kernel-agent-config",
        "kernel-ensureready",
        "geass-registration",
        "homura-registration",
        "gn004-registration",
        "madoka-permission-compile",
        "a3-boundary",
        "u0-bridge-spawn",
        "bridge-checkpoint-prompt",
        "u6-signal-gateway",
        "ide-capability",
        "blackbox-capability",
        "multi-instance",
        "delegation-forest",
        "eureka-system-prompt",
        "homura-prompt",
        "gn004-prompt",
        "geass-prompt",
        "self-compaction-discipline",
        "command-mode-discipline",
        "cwd-anchor",
        "empty-model-exemption",
        "topic-position-left",
        "u6-signal-part",
        "kernel-mirror-session",
        "bridge-watchdog",
        "bringup-montage",
        "dev-only-entry",
        "self-iteration-instance",
    }
)

#: 启闭本体与挂点：关闭态仍须可达（否则无法再打开 madoka）。
ALWAYS_AVAILABLE_CAPABILITIES: FrozenSet[str] = frozenset(
    {
        "madoka-switch",
        "eureka-toggle",
        "madoka-core",
        "use-madoka-mode",
        "sidebar-mount",
        "tab-mount",
        "route-guard",
    }
)


class MadokaStateError(Exception):
    """madoka 状态非法（未知 phase / 未知能力 id 的严格查询）。"""


@dataclass(frozen=True)
class MadokaState:
    enabled: bool
    phase: str
    tier: Optional[str]
    session_id: Optional[str]
    revision: int
    updated_at: str
    actor: str

    @property
    def mode(self) -> str:
        return MADOKA_ON if self.enabled else MADOKA_OFF


_lock = threading.Lock()
_state: Optional[MadokaState] = None


def _now() -> str:
    return datetime.now().astimezone().isoformat()


def _resolve_state_path() -> Path:
    override = os.environ.get(STATE_PATH_ENV)
    if override:
        return Path(override)
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return Path(user_data).expanduser() / "madoka_state.json"
    return _DEFAULT_STATE_PATH


def _resolve_audit_path() -> Path:
    override = os.environ.get(AUDIT_PATH_ENV)
    if override:
        return Path(override)
    state_override = os.environ.get(STATE_PATH_ENV)
    if state_override:
        return Path(state_override).expanduser().parent / "madoka_state_events.jsonl"
    user_data = str(os.environ.get("EUREKA_USER_DATA_DIR") or "").strip()
    if user_data:
        return Path(user_data).expanduser() / "madoka_state_events.jsonl"
    return _DEFAULT_AUDIT_PATH


def _default_state() -> MadokaState:
    return MadokaState(
        enabled=True,
        phase=PHASE_EUREKA,
        tier=None,
        session_id=None,
        revision=0,
        updated_at=_now(),
        actor="default",
    )


def _load_persisted() -> Optional[MadokaState]:
    path = _resolve_state_path()
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None
    try:
        data = json.loads(raw)
    except ValueError:
        return None
    if not isinstance(data, dict):
        return None
    enabled = data.get("enabled")
    phase = data.get("phase")
    if not isinstance(enabled, bool) or phase not in PHASES:
        return None
    tier = data.get("tier")
    session_id = data.get("session_id")
    revision = data.get("revision")
    return MadokaState(
        enabled=enabled,
        phase=phase,
        tier=tier if isinstance(tier, str) else None,
        session_id=session_id if isinstance(session_id, str) else None,
        revision=revision if isinstance(revision, int) else 0,
        updated_at=str(data.get("updated_at") or _now()),
        actor=str(data.get("actor") or "persisted"),
    )


def _get_locked() -> MadokaState:
    global _state
    if _state is None:
        _state = _load_persisted() or _default_state()
    return _state


def _persist(state: MadokaState) -> None:
    path = _resolve_state_path()
    payload: Dict[str, Any] = {
        "enabled": state.enabled,
        "phase": state.phase,
        "tier": state.tier,
        "session_id": state.session_id,
        "revision": state.revision,
        "updated_at": state.updated_at,
        "actor": state.actor,
    }
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.name}.tmp.{os.getpid()}")
        tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8", newline="")
        os.replace(tmp, path)
    except OSError:
        # 状态仍以进程内为准；持久化失败不得把开关操作变成异常（只影响重启回放）。
        return


def _append_audit(record: Dict[str, Any]) -> None:
    path = _resolve_audit_path()
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        line = json.dumps(record, ensure_ascii=False, separators=(",", ":"))
        with open(path, "a", encoding="utf-8", newline="\n") as handle:
            handle.write(line + "\n")
            handle.flush()
            os.fsync(handle.fileno())
    except OSError:
        return


def get_state() -> MadokaState:
    with _lock:
        return _get_locked()


def is_enabled() -> bool:
    return get_state().enabled


def set_enabled(
    enabled: bool,
    actor: str = "ui",
    session_id: Optional[str] = None,
) -> MadokaState:
    """切换 madoka 层开/关（幂等；保持同一会话上下文）。

    Args:
        enabled: True = eureka（madoka 生效）；False = chatbox（madoka 不发生）。
        actor: 操作者标签（"ui" / "bridge" / "test" 等），仅入审计。
        session_id: 当前会话 id；仅用于连续性记录，**不重置会话**。

    Returns:
        新的（或幂等时的原）MadokaState。

    Raises:
        MadokaStateError: enabled 非布尔。
    """
    if not isinstance(enabled, bool):
        raise MadokaStateError("enabled 必须是布尔值")
    global _state
    with _lock:
        current = _get_locked()
        next_session = session_id if session_id is not None else current.session_id
        if current.enabled == enabled and current.session_id == next_session:
            # 幂等：同一状态重复设置不产生新 revision、不写审计。
            return current
        new_state = MadokaState(
            enabled=enabled,
            phase=PHASE_EUREKA if enabled else PHASE_CHATBOX,
            tier=current.tier,
            session_id=next_session,
            revision=current.revision + 1,
            updated_at=_now(),
            actor=actor,
        )
        _state = new_state
        _persist(new_state)
        _append_audit(
            {
                "ts": new_state.updated_at,
                "event": "madoka_switch",
                "from": current.mode,
                "to": new_state.mode,
                "actor": actor,
                "revision": new_state.revision,
            }
        )
        return new_state


def set_tier(tier: Optional[str], actor: str = "ui") -> MadokaState:
    """记录档位（chat 态仍接受但 `effective_tier()` 返回 None，不报错）。"""
    if tier is not None and (not isinstance(tier, str) or not tier):
        raise MadokaStateError("tier 必须是非空字符串或 None")
    global _state
    with _lock:
        current = _get_locked()
        if current.tier == tier:
            return current
        new_state = MadokaState(
            enabled=current.enabled,
            phase=current.phase,
            tier=tier,
            session_id=current.session_id,
            revision=current.revision + 1,
            updated_at=_now(),
            actor=actor,
        )
        _state = new_state
        _persist(new_state)
        _append_audit(
            {
                "ts": new_state.updated_at,
                "event": "madoka_tier",
                "from": current.tier,
                "to": tier,
                "actor": actor,
                "madoka": new_state.mode,
                "revision": new_state.revision,
            }
        )
        return new_state


def effective_tier() -> Optional[str]:
    """当前生效档位：madoka 关闭（chat）时恒 None（档位不生效且不报错）。"""
    state = get_state()
    return state.tier if state.enabled else None


def is_capability_available(capability_id: str) -> bool:
    """该 eureka 特有面当前是否可达（chat 态不可达；启闭本体恒可达）。

    - 未知 id → False（fail-closed，不把未知面当可用）。
    """
    if not isinstance(capability_id, str) or not capability_id:
        return False
    if capability_id not in MADOKA_CAPABILITY_IDS:
        return False
    if capability_id in ALWAYS_AVAILABLE_CAPABILITIES:
        return True
    return get_state().enabled


def context_preserved(before_session_id: Optional[str], after_session_id: Optional[str]) -> bool:
    """启闭前后会话上下文连续性判定（I6：切换保持同一会话）。

    两者都为 None 或逐字相等 → True；任一侧非空且不相等 → False。
    """
    return before_session_id == after_session_id


def snapshot() -> Dict[str, Any]:
    """可观测快照（桥 GET / 审计 / 测试消费）。"""
    state = get_state()
    return {
        "enabled": state.enabled,
        "mode": state.mode,
        "phase": state.phase,
        "tier": state.tier,
        "effective_tier": effective_tier(),
        "session_id": state.session_id,
        "revision": state.revision,
        "updated_at": state.updated_at,
        "actor": state.actor,
    }


def capability_snapshot() -> Dict[str, Any]:
    """能力门控快照：可达 / 不可达计数 + 逐项布尔（WP7 后端面可观测）。

    诚实边界：逐项布尔是**状态源投影**，不是「该门控点已实现」的证明。只有实际
    消费 `is_capability_available()` 的门控层（当前 = U0 治理通路 / 自压缩 /
    auto_continue / 审查庭）才真正受控；清单中其余 open 项仍以各自实现点为准，
    不得据此快照宣称已不可达。
    """
    state = get_state()
    items = {
        capability_id: is_capability_available(capability_id)
        for capability_id in sorted(MADOKA_CAPABILITY_IDS)
    }
    available = sum(1 for value in items.values() if value)
    return {
        "mode": state.mode,
        "enabled": state.enabled,
        "total": len(items),
        "available": available,
        "unavailable": len(items) - available,
        "always_available": sorted(ALWAYS_AVAILABLE_CAPABILITIES),
        "items": items,
    }


def reset_for_test() -> None:
    """清空进程内状态与持久化（仅测试使用）。"""
    global _state
    with _lock:
        _state = None
        try:
            _resolve_state_path().unlink()
        except OSError:
            pass


def _event_count() -> int:
    """测试辅助：审计行数（不存在 = 0）。"""
    try:
        return len(_resolve_audit_path().read_text(encoding="utf-8").splitlines())
    except (OSError, UnicodeDecodeError):
        return 0


def _events() -> List[Dict[str, Any]]:
    """测试辅助：读取审计事件（解析失败的行忽略）。"""
    try:
        lines = _resolve_audit_path().read_text(encoding="utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return []
    events: List[Dict[str, Any]] = []
    for line in lines:
        if not line.strip():
            continue
        try:
            item = json.loads(line)
        except ValueError:
            continue
        if isinstance(item, dict):
            events.append(item)
    return events

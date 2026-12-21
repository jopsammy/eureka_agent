"""AEP 自适应扩缩器（adaptive autoscaler）。

设计约束：
- **不产生假 shard**：扩容必须走 `Pool.spawn_shard()`（经 `Pool.scale()`），
  缩容必须先把分片上的 session 迁走（drain → migrate），再 `stop_shard()`；
- **不破坏 lease/fencing**：本模块只做池级放置/迁移，不直接写事件面；
  迁移复用 `RouterService.drain()`（release → acquire，token 严格 +1）；
- **manual / fixed 不介入**：模式非 adaptive 时只观测、不动作；
- **冷却 + 滞后**：高水位扩、低水位缩，冷却窗内不动作；
- **事件口径复用**：每次真实扩缩写一条 scale event（`/aep/scale-events`）。

时间来源可注入（`clock`），便于单测复算冷却；后台循环只有 `Event.wait(interval)`，
没有无界 sleep / 无界轮询。
"""

from __future__ import annotations

import math
import threading
import time
from dataclasses import dataclass, field
from typing import Any, Callable

from errors import ExecutionError

from pool import read_avail_mb, read_rss_bytes

MODES = ("adaptive", "manual", "fixed")
MAX_SHARDS_HARD_LIMIT = 64
_UNSET = object()


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _as_int(value: Any, default: int) -> int:
    if _is_int(value):
        return int(value)
    try:
        return int(str(value).strip())
    except Exception:  # noqa: BLE001
        return default


def _as_float(value: Any, default: float) -> float:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    try:
        return float(str(value).strip())
    except Exception:  # noqa: BLE001
        return default


def clamp(value: int, low: int, high: int) -> int:
    return max(int(low), min(int(high), int(value)))


@dataclass
class AutoscaleConfig:
    """设置页 / autoscaler 的配置面（与 PoolConfig 可互转）。"""

    mode: str = "adaptive"
    min_shards: int = 1
    max_shards: int = 8
    target_sessions_per_shard: int = 16
    high_watermark: float = 0.75
    low_watermark: float = 0.25
    cooldown_ms: int = 5000
    avail_floor_mb: int = 6144
    mem_watermark_mb: int = 8192

    @classmethod
    def from_pool_config(cls, config: Any) -> "AutoscaleConfig":
        return cls(
            mode=str(getattr(config, "mode", "adaptive")),
            min_shards=int(getattr(config, "min_shards", 1)),
            max_shards=int(getattr(config, "max_shards", 8)),
            target_sessions_per_shard=int(
                getattr(config, "target_sessions_per_shard", 16)),
            high_watermark=float(getattr(config, "high_watermark",
                                         getattr(config, "watermark_pct", 0.75))),
            low_watermark=float(getattr(config, "low_watermark", 0.25)),
            cooldown_ms=int(getattr(config, "scale_cooldown_ms", 5000)),
            avail_floor_mb=int(getattr(config, "avail_floor_mb", 6144)),
            mem_watermark_mb=int(getattr(config, "mem_watermark_mb", 8192)),
        )

    @classmethod
    def from_dict(cls, data: dict | None,
                  base: "AutoscaleConfig | None" = None) -> "AutoscaleConfig":
        base = base or cls()
        raw = dict(data or {})
        return cls(
            mode=str(raw.get("mode", base.mode)).strip().lower(),
            min_shards=_as_int(raw.get("min_shards"), base.min_shards),
            max_shards=_as_int(raw.get("max_shards"), base.max_shards),
            target_sessions_per_shard=_as_int(
                raw.get("target_sessions_per_shard", raw.get("sessions_per_process")),
                base.target_sessions_per_shard),
            high_watermark=_as_float(raw.get("high_watermark"), base.high_watermark),
            low_watermark=_as_float(raw.get("low_watermark"), base.low_watermark),
            cooldown_ms=_as_int(raw.get("cooldown_ms", raw.get("scale_cooldown_ms")),
                                base.cooldown_ms),
            avail_floor_mb=_as_int(raw.get("avail_floor_mb"), base.avail_floor_mb),
            mem_watermark_mb=_as_int(raw.get("mem_watermark_mb"), base.mem_watermark_mb),
        )

    def validate(self) -> "AutoscaleConfig":
        if self.mode not in MODES:
            raise ExecutionError("EUREKA_BAD_CONFIG",
                                 f"mode 必须是 {MODES} 之一，实际 {self.mode!r}")
        if self.min_shards < 1:
            raise ExecutionError("EUREKA_BAD_CONFIG", "min_shards 必须 >= 1")
        if self.max_shards < self.min_shards:
            raise ExecutionError("EUREKA_BAD_CONFIG", "max_shards 必须 >= min_shards")
        if self.max_shards > MAX_SHARDS_HARD_LIMIT:
            raise ExecutionError("EUREKA_BAD_CONFIG",
                                 f"max_shards 不得超过 {MAX_SHARDS_HARD_LIMIT}")
        if self.target_sessions_per_shard < 1:
            raise ExecutionError("EUREKA_BAD_CONFIG",
                                 "target_sessions_per_shard 必须 >= 1")
        if not (0.0 < float(self.high_watermark) <= 1.0):
            raise ExecutionError("EUREKA_BAD_CONFIG", "high_watermark 必须在 (0, 1]")
        if not (0.0 <= float(self.low_watermark) < 1.0):
            raise ExecutionError("EUREKA_BAD_CONFIG", "low_watermark 必须在 [0, 1)")
        if float(self.high_watermark) <= float(self.low_watermark):
            raise ExecutionError("EUREKA_BAD_CONFIG",
                                 "high_watermark 必须 > low_watermark")
        if self.cooldown_ms < 0:
            raise ExecutionError("EUREKA_BAD_CONFIG", "cooldown_ms 必须 >= 0")
        return self

    def to_dict(self) -> dict:
        return {
            "mode": self.mode,
            "min_shards": int(self.min_shards),
            "max_shards": int(self.max_shards),
            "target_sessions_per_shard": int(self.target_sessions_per_shard),
            "high_watermark": float(self.high_watermark),
            "low_watermark": float(self.low_watermark),
            "cooldown_ms": int(self.cooldown_ms),
            "avail_floor_mb": int(self.avail_floor_mb),
            "mem_watermark_mb": int(self.mem_watermark_mb),
        }


@dataclass
class ScaleDecision:
    action: str
    reason: str
    desired: int
    current: int
    occupancy: float | None = None
    cooldown_hit: bool = False
    cooldown_remaining_ms: int = 0
    applied: bool = False
    result: dict | None = None

    def to_dict(self) -> dict:
        return {
            "action": self.action,
            "reason": self.reason,
            "desired": int(self.desired),
            "current": int(self.current),
            "occupancy": None if self.occupancy is None else round(self.occupancy, 4),
            "cooldown_hit": bool(self.cooldown_hit),
            "cooldown_remaining_ms": int(self.cooldown_remaining_ms),
            "applied": bool(self.applied),
            "result": self.result,
        }


def _current_n(pool: Any) -> int:
    return len(pool.alive_shards())


def _active_sessions(pool: Any) -> int:
    total = getattr(pool, "total_active_sessions", None)
    if callable(total):
        return int(total())
    return sum(int(pool.active_sessions(sid)) for sid in pool.alive_shards())


# 缩容 busy-defer：victim 分片上的在飞 turn（state=="busy"）不得被 drain→interrupt。
# 背景：`router.drain()` 对 busy session 的语义是「立即 /interrupt」（不迁移/不等待），
# 若缩容直接对 victim 上的 busy session 调 migrator，会把在飞 turn 打断成
# `session.terminal cause=user_interrupt`。默认 adaptive 冷启动多分片下尤其易触发。
# 对策：本 tick 检测到 victim 含 busy session 即推迟缩容（不调 migrator、不 interrupt），
# 下一 tick 空闲后再缩；非 busy 缩容路径保持不变。
_BUSY_STATE = "busy"


@dataclass(frozen=True)
class _BusyProbe:
    """victim 分片的在飞探测结果（fail-closed）。

    - ``busy``：确实处于 ``busy`` 的 session id；
    - ``unknown``：元数据不可读（``sessions_on``/``session_state`` 缺失或抛错）——**不得**当作
      “无 busy”；调用方应 defer 本 tick 缩容（``shrink_deferred:busy_unknown``）；
    - ``error``：不可读原因（诊断用）。
    """

    busy: tuple[str, ...] = ()
    unknown: bool = False
    error: str | None = None


def _busy_sessions_on(pool: Any, shard_id: str) -> _BusyProbe:
    """返回某分片上处于 ``busy``（在飞 turn）的 session id 的结构化探测。

    **fail-closed**：``session_state`` 不可调用、``sessions_on`` 抛错、或任一 session 的
    ``state_of`` 抛错，均返回 ``unknown=True``（不得 `continue` 静默漏掉 busy / 不得返回空列表冒充
    “无 busy”）。调用方据此 defer 缩容，宁可少缩一 tick，也不打断在飞 turn。
    """
    state_of = getattr(pool, "session_state", None)
    if not callable(state_of):
        return _BusyProbe(unknown=True, error="session_state_unavailable")
    try:
        sessions = list(pool.sessions_on(shard_id))
    except Exception as exc:  # noqa: BLE001 - 元数据不可读 → 不可判定（不得当无 busy）
        return _BusyProbe(unknown=True, error=f"sessions_on:{type(exc).__name__}: {exc}")
    busy: list[str] = []
    for sid in sessions:
        try:
            state = state_of(sid)
        except Exception as exc:  # noqa: BLE001 - 单 session 读失败 → 不可判定（不得漏 busy）
            return _BusyProbe(unknown=True,
                              error=f"session_state[{sid}]:{type(exc).__name__}: {exc}")
        if state == _BUSY_STATE:
            busy.append(sid)
    return _BusyProbe(busy=tuple(busy))


def _is_recently_adopted(pool: Any, shard_id: str) -> bool:
    probe = getattr(pool, "is_recently_adopted", None)
    if not callable(probe):
        return False
    try:
        return bool(probe(shard_id))
    except Exception:  # noqa: BLE001 - 保护查询失败按未受保护处理
        return False


def _shard_referenced(pool: Any, shard_id: str) -> bool:
    """G18：外部（router meta）引用探针；无能力/异常 → False（不误挡缩容）。"""
    probe = getattr(pool, "shard_reference_count", None)
    if not callable(probe):
        return False
    try:
        return int(probe(shard_id)) > 0
    except Exception:  # noqa: BLE001
        return False


def _referenced_without_pool_sessions(pool: Any, shard_id: str) -> bool:
    """G18：被 router meta 引用且池内无会话记录（无法通过 migrator 同步引用）→ 不得驱逐。"""
    if not _shard_referenced(pool, shard_id):
        return False
    try:
        sessions = list(pool.sessions_on(shard_id))
    except Exception:  # noqa: BLE001 - 元数据不可读：交给 busy_unknown fail-closed
        return False
    return not sessions


def _rollback_shrink_moves(
    pool: Any, migrator: Callable[[str, str], Any] | None,
    moved: list[tuple[str, str, bool]],
) -> tuple[list[dict], list[dict], int]:
    """G19：迁移中途失败时回滚已移动会话；返回 (rolled_back, rollback_failed, net_moved)。"""
    rolled: list[dict] = []
    failed: list[dict] = []
    for session_id, victim, is_terminal in reversed(list(moved)):
        try:
            if is_terminal:
                pool.migrate_session(session_id, victim)
            elif callable(migrator):
                migrator(session_id, victim)
            else:
                failed.append({"session_id": session_id, "target": victim,
                               "error": "no_migrator_for_rollback"})
                continue
            rolled.append({"session_id": session_id, "target": victim})
        except Exception as exc:  # noqa: BLE001 - 回滚失败显式暴露，不静默
            failed.append({"session_id": session_id, "target": victim,
                           "error": f"{type(exc).__name__}: {exc}"})
    return rolled, failed, len(moved) - len(rolled)


def shrink_to(pool: Any, target: int, *, migrator: Callable[[str, str], Any] | None,
              reason: str = "autoscale:shrink") -> dict:
    """安全缩容：drain → migrate → stop。

    - **busy-defer（A busy-defer）**：若任一 victim 分片上有在飞 turn（`state=="busy"`），
      本 tick **推迟缩容**（不调 migrator / 不 interrupt），返回
      ``reason="shrink_deferred:busy_session"``；空闲后的 tick 再缩。**绝不打断在飞 turn**。
    - **busy-unknown（fail-closed）**：victim 的在飞状态**不可判定**（`sessions_on`/`session_state`
      缺失或抛错）时，本 tick **推迟缩容**，返回 ``reason="shrink_deferred:busy_unknown"``，
      **不 migrate / 不 stop / 不 interrupt**（宁可少缩一 tick，不得把在飞 turn 误判为“无 busy”）。
    - 先迁移 victim 分片上的 session 到保留分片；任一迁移失败即 **中止本次缩容**，
      不 stop 任何有 session 的分片（宁可少缩，不丢 session）；
    - 迁移完成后才 `remove_shard()`（内部 `stop_shard()`）并复用 scale event 口径；
    - 全程不触碰 fencing/lease 令牌，迁移由 `migrator`（router.drain）负责。
    """
    current = _current_n(pool)
    target = clamp(int(target), int(pool.config.min_shards), int(pool.config.max_shards))
    if target >= current:
        return {
            "n_previous": int(current), "n_target": int(target),
            "n_current": int(current), "suppressed": True,
            "reason": "shrink_noop", "migration_count": 0,
        }

    alive = list(pool.alive_shards())
    draining = [sid for sid in alive if bool(getattr(pool, "is_draining", lambda _s: False)(sid))]
    keep = [sid for sid in alive if sid not in draining][:target]
    if len(keep) < target:
        keep = alive[:target]
    victims = [sid for sid in alive if sid not in set(keep)]
    if len(victims) < current - target:
        return {
            "n_previous": int(current), "n_target": int(target),
            "n_current": int(current), "suppressed": True,
            "reason": "shrink_blocked:no_candidates", "migration_count": 0,
        }

    # recent-adopt 保护：刚被 adopt/bind 到新会话的分片不得成为 victim。
    # 自然 victim 命中受保护分片时，尝试与未受保护的 keep 分片交换；
    # 无法交换（keep 全受保护/数量不足）→ 本 tick defer（不迁移/不 stop）。
    protected_victims = [sid for sid in victims if _is_recently_adopted(pool, sid)]
    if protected_victims:
        unprotected_keep = [sid for sid in keep if not _is_recently_adopted(pool, sid)]
        for protected in list(protected_victims):
            if not unprotected_keep:
                return {
                    "n_previous": int(current), "n_target": int(target),
                    "n_current": int(current), "suppressed": True,
                    "reason": "shrink_deferred:recent_adopt", "migration_count": 0,
                    "deferred_victims": list(protected_victims),
                }
            swap_out = unprotected_keep.pop(0)
            victims.remove(protected)
            victims.append(swap_out)
            keep.remove(swap_out)
            keep.append(protected)
            protected_victims.remove(protected)
        if protected_victims:
            return {
                "n_previous": int(current), "n_target": int(target),
                "n_current": int(current), "suppressed": True,
                "reason": "shrink_deferred:recent_adopt", "migration_count": 0,
                "deferred_victims": list(protected_victims),
            }

    # G18：被外部（router meta）引用的分片不得成为 victim；与未受引用/未受 adopt 保护的
    # keep 交换；无法交换 → 本 tick defer（不驱逐引用目标）。
    referenced_victims = [sid for sid in victims
                          if _referenced_without_pool_sessions(pool, sid)]
    if referenced_victims:
        swap_keep = [sid for sid in keep
                     if not _referenced_without_pool_sessions(pool, sid)
                     and not _is_recently_adopted(pool, sid)]
        for ref in list(referenced_victims):
            if not swap_keep:
                return {
                    "n_previous": int(current), "n_target": int(target),
                    "n_current": int(current), "suppressed": True,
                    "reason": "shrink_deferred:referenced", "migration_count": 0,
                    "deferred_victims": list(referenced_victims),
                }
            swap_out = swap_keep.pop(0)
            victims.remove(ref)
            victims.append(swap_out)
            keep.remove(swap_out)
            keep.append(ref)
            referenced_victims.remove(ref)
        if referenced_victims:
            return {
                "n_previous": int(current), "n_target": int(target),
                "n_current": int(current), "suppressed": True,
                "reason": "shrink_deferred:referenced", "migration_count": 0,
                "deferred_victims": list(referenced_victims),
            }

    # busy-defer：victim 上有在飞 turn 时，本 tick 不缩、不调 migrator（不 interrupt）。
    # 宁可少缩一 tick，也不把用户回合打断成 user_interrupt；下一 tick 空闲再缩。
    busy_victims: list[str] = []
    busy_sessions: list[str] = []
    unknown_victims: list[str] = []
    unknown_errors: list[str] = []
    for victim in victims:
        probe = _busy_sessions_on(pool, victim)
        if probe.unknown:
            # fail-closed：在飞状态不可判定 ⇒ 本 tick 不得缩（不 migrate / 不 stop / 不 interrupt）。
            unknown_victims.append(victim)
            if probe.error:
                unknown_errors.append(f"{victim}:{probe.error}")
            continue
        if probe.busy:
            busy_victims.append(victim)
            busy_sessions.extend(probe.busy)
    if unknown_victims:
        return {
            "n_previous": int(current), "n_target": int(target),
            "n_current": int(current), "suppressed": True,
            "reason": "shrink_deferred:busy_unknown", "migration_count": 0,
            "deferred_victims": unknown_victims,
            "errors": unknown_errors,
        }
    if busy_victims:
        return {
            "n_previous": int(current), "n_target": int(target),
            "n_current": int(current), "suppressed": True,
            "reason": "shrink_deferred:busy_session", "migration_count": 0,
            "deferred_victims": busy_victims,
            "busy_sessions": busy_sessions,
        }

    migrated = 0
    moved: list[tuple[str, str, bool]] = []  # (session_id, victim_shard, is_terminal)
    state_of = getattr(pool, "session_state", None)
    for victim in victims:
        try:
            victim_sessions = list(pool.sessions_on(victim))
        except Exception as exc:  # noqa: BLE001 - 读取失败不得吞成“无 session”
            return {
                "n_previous": int(current), "n_target": int(target),
                "n_current": int(current), "suppressed": True,
                "reason": "shrink_deferred:busy_unknown", "migration_count": migrated,
                "deferred_victims": [victim],
                "errors": [f"{victim}:sessions_on:{type(exc).__name__}: {exc}"],
            }
        for session_id in victim_sessions:
            state = None
            if callable(state_of):
                try:
                    state = state_of(session_id)
                except Exception as exc:  # noqa: BLE001 - 状态不可判定 ⇒ defer，不得盲迁
                    return {
                        "n_previous": int(current), "n_target": int(target),
                        "n_current": int(current), "suppressed": True,
                        "reason": "shrink_deferred:busy_unknown", "migration_count": migrated,
                        "deferred_victims": [victim],
                        "errors": [f"{victim}:session_state[{session_id}]:"
                                   f"{type(exc).__name__}: {exc}"],
                    }
            target_shard = next((sid for sid in keep if sid != victim), None)
            if target_shard is None:
                return {
                    "n_previous": int(current), "n_target": int(target),
                    "n_current": int(current), "suppressed": True,
                    "reason": "shrink_blocked:no_target", "migration_count": migrated,
                }
            if state == "terminal":
                pool.migrate_session(session_id, target_shard)
                moved.append((session_id, victim, True))
                migrated += 1  # G21：terminal 迁移也计入 migration_count
                continue
            if migrator is None:
                rolled, rollback_failed, net_moved = _rollback_shrink_moves(
                    pool, migrator, moved)
                return {
                    "n_previous": int(current), "n_target": int(target),
                    "n_current": int(current), "suppressed": True,
                    "reason": "shrink_blocked:no_migrator", "migration_count": net_moved,
                    "rolled_back": rolled, "rollback_failed": rollback_failed,
                    "partial": bool(rollback_failed),
                }
            try:
                migrator(session_id, target_shard)
            except Exception as exc:  # noqa: BLE001 - 显式转为 blocked，回滚已迁移（G19）
                rolled, rollback_failed, net_moved = _rollback_shrink_moves(
                    pool, migrator, moved)
                return {
                    "n_previous": int(current), "n_target": int(target),
                    "n_current": int(current), "suppressed": True,
                    "reason": "shrink_blocked:migration_failed",
                    "migration_count": net_moved,
                    "error": f"{type(exc).__name__}: {exc}",
                    "rolled_back": rolled, "rollback_failed": rollback_failed,
                    "partial": bool(rollback_failed),
                }
            moved.append((session_id, victim, False))
            migrated += 1
        try:
            remaining_sessions = pool.sessions_on(victim)
        except Exception as exc:  # noqa: BLE001 - 复查失败不得吞成“无 session”而 stop
            return {
                "n_previous": int(current), "n_target": int(target),
                "n_current": int(current), "suppressed": True,
                "reason": "shrink_deferred:busy_unknown", "migration_count": migrated,
                "deferred_victims": [victim],
                "errors": [f"{victim}:sessions_on_after:{type(exc).__name__}: {exc}"],
            }
        if remaining_sessions:
            return {
                "n_previous": int(current), "n_target": int(target),
                "n_current": int(current), "suppressed": True,
                "reason": "shrink_blocked:sessions_remain", "migration_count": migrated,
            }

    removed = 0
    for victim in victims:
        # remove 前再次确认无会话（含 terminal）残留，存在则 suppressed 不 stop。
        try:
            remaining = pool.sessions_on(victim)
        except Exception as exc:  # noqa: BLE001 - 读取失败不得吞成“无 session”
            return {
                "n_previous": int(current), "n_target": int(target),
                "n_current": int(_current_n(pool)), "suppressed": True,
                "reason": "shrink_deferred:busy_unknown", "migration_count": migrated,
                "deferred_victims": [victim],
                "errors": [f"{victim}:sessions_on_pre_remove:{type(exc).__name__}: {exc}"],
            }
        if remaining:
            return {
                "n_previous": int(current), "n_target": int(target),
                "n_current": int(_current_n(pool)), "suppressed": True,
                "reason": "shrink_blocked:sessions_remain", "migration_count": migrated,
                "removed": int(removed),
            }
        if pool.active_sessions(victim) > 0:
            return {
                "n_previous": int(current), "n_target": int(target),
                "n_current": int(_current_n(pool)), "suppressed": True,
                "reason": "shrink_blocked:sessions_remain", "migration_count": migrated,
                "removed": int(removed),
            }
        if pool.remove_shard(victim):
            removed += 1
        else:
            break
    new_current = _current_n(pool)
    if new_current != current:
        pool.commit_scale(current, new_current, reason, migration_count=migrated)
    if removed == 0 and new_current == current:
        return {
            "n_previous": int(current),
            "n_target": int(target),
            "n_current": int(new_current),
            "suppressed": True,
            "reason": "shrink_blocked:remove_failed",
            "migration_count": int(migrated),
            "removed": int(removed),
        }
    return {
        "n_previous": int(current),
        "n_target": int(target),
        "n_current": int(new_current),
        "suppressed": False,
        "reason": reason,
        "migration_count": int(migrated),
        "removed": int(removed),
    }


class Autoscaler:
    """自适应扩缩决策器（默认 adaptive；manual/fixed 只观测）。"""

    def __init__(self, pool: Any, config: AutoscaleConfig | None = None, *,
                 migrator: Callable[[str, str], Any] | None = None,
                 clock: Callable[[], int] | None = None,
                 avail_probe: Callable[[], int | None] | None = None,
                 rss_probe: Callable[[int], int] | None = None,
                 apply: bool = True) -> None:
        self.pool = pool
        self.config = (config or AutoscaleConfig.from_pool_config(pool.config)).validate()
        self.migrator = migrator
        self._clock = clock or (lambda: int(time.time() * 1000))
        self._avail_probe = avail_probe or read_avail_mb
        self._rss_probe = rss_probe or read_rss_bytes
        self._apply = bool(apply)
        self._lock = threading.RLock()
        self._last_action_ms = 0
        self._desired = _current_n(pool)
        self._last_action: dict = {
            "action": "none", "reason": "init", "ts_ms": int(self._clock()),
            "from_n": int(self._desired), "to_n": int(self._desired),
            "migration_count": 0,
        }
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._interval_s = 1.0
        # busy-defer 观测：累计推迟缩容次数（victim 含在飞 turn）。
        self._defer_total = 0
        # 健康面非阻塞状态发布缓存（#ABBA 修复）：status()/status_snapshot() 持锁刷新；
        # 自锁不可得时 status_snapshot() 直接读取本缓存（不等待、不触碰 pool）。
        self._status_cache: dict = {
            "mode": self.config.mode,
            "desired": int(self._desired),
            "current": int(self._desired),
            "last_action": dict(self._last_action),
            "cooldown_remaining_ms": 0,
            "high_watermark": float(self.config.high_watermark),
            "low_watermark": float(self.config.low_watermark),
            "target_sessions_per_shard": int(self.config.target_sessions_per_shard),
            "defer_total": 0,
            "stale": False,
        }

    # ---------------------------------------------------------------- config
    def apply_config(self, config: AutoscaleConfig) -> None:
        with self._lock:
            self.config = config.validate()

    def cooldown_remaining_ms(self, now_ms: int | None = None) -> int:
        now = int(self._clock() if now_ms is None else now_ms)
        elapsed = now - int(self._last_action_ms)
        return max(0, int(self.config.cooldown_ms) - elapsed)

    # -------------------------------------------------------------- decision
    def evaluate(self, *, active_sessions: int | None = None,
                 avail_mb: Any = _UNSET, total_rss_mb: Any = _UNSET,
                 current: int | None = None, now_ms: int | None = None) -> ScaleDecision:
        with self._lock:
            cfg = self.config
            now = int(self._clock() if now_ms is None else now_ms)
            n_current = int(_current_n(self.pool) if current is None else current)
            active = int(_active_sessions(self.pool) if active_sessions is None
                         else active_sessions)
            capacity = max(1, n_current) * max(1, cfg.target_sessions_per_shard)
            occupancy = (float(active) / float(capacity)) if capacity else 0.0

            if cfg.mode != "adaptive":
                return ScaleDecision(action="hold", reason=cfg.mode,
                                     desired=n_current, current=n_current,
                                     occupancy=occupancy,
                                     cooldown_remaining_ms=self.cooldown_remaining_ms(now))

            ideal = clamp(int(math.ceil(active / max(1, cfg.target_sessions_per_shard))),
                          cfg.min_shards, cfg.max_shards) if active > 0 else cfg.min_shards
            action = "hold"
            reason = "steady"
            desired = n_current
            resource_guard = False

            avail = self._avail_probe() if avail_mb is _UNSET else avail_mb
            rss = total_rss_mb if total_rss_mb is not _UNSET else None
            if avail is not None and int(avail) < int(cfg.avail_floor_mb):
                desired, reason, resource_guard = cfg.min_shards, "resource_guard:avail", True
                action = "scale_down" if desired < n_current else "hold"
            elif rss is not None and float(rss) > float(cfg.mem_watermark_mb):
                desired, reason, resource_guard = cfg.min_shards, "resource_guard:rss", True
                action = "scale_down" if desired < n_current else "hold"
            elif occupancy >= float(cfg.high_watermark) and n_current < cfg.max_shards:
                desired = clamp(max(ideal, n_current + 1), cfg.min_shards, cfg.max_shards)
                action, reason = "scale_up", "high_watermark"
            elif ideal > n_current:
                desired = ideal
                action, reason = "scale_up", "sessions"
            elif ideal < n_current:
                if occupancy <= float(cfg.low_watermark):
                    desired = max(cfg.min_shards, min(ideal, n_current - 1))
                    action = "scale_down"
                    reason = "idle_shrink" if active == 0 else "low_watermark"
                else:
                    reason = "above_low_watermark"
            elif active == 0 and n_current > cfg.min_shards:
                if occupancy <= float(cfg.low_watermark):
                    desired = max(cfg.min_shards, n_current - 1)
                    action, reason = "scale_down", "idle_shrink"
                else:
                    reason = "above_low_watermark"
            else:
                reason = "below_high_watermark" if n_current >= cfg.max_shards else "steady"

            remaining = self.cooldown_remaining_ms(now)
            cooldown_hit = False
            if action in ("scale_up", "scale_down") and not resource_guard \
                    and remaining > 0:
                cooldown_hit = True
                action = "hold"
                reason = f"cooldown:{reason}"
                desired = n_current
            self._desired = int(desired)
            return ScaleDecision(action=action, reason=reason, desired=int(desired),
                                 current=n_current, occupancy=occupancy,
                                 cooldown_hit=cooldown_hit,
                                 cooldown_remaining_ms=remaining)

    def run_once(self, *, active_sessions: int | None = None,
                 avail_mb: Any = _UNSET, total_rss_mb: Any = _UNSET,
                 now_ms: int | None = None) -> ScaleDecision:
        with self._lock:
            decision = self.evaluate(active_sessions=active_sessions,
                                     avail_mb=avail_mb, total_rss_mb=total_rss_mb,
                                     now_ms=now_ms)
            if not self._apply or decision.action not in ("scale_up", "scale_down"):
                return decision
            now = int(self._clock() if now_ms is None else now_ms)
            if decision.action == "scale_up":
                result = self.pool.scale(int(decision.desired),
                                         f"autoscale:{decision.reason}")
                applied = (not result.get("suppressed")
                           and int(result.get("n_current", 0)) != int(result.get("n_previous", 0)))
                actual = int(result.get("n_current", decision.current))
                action = "scale_up" if applied else "hold"
            else:
                result = shrink_to(self.pool, int(decision.desired),
                                   migrator=self.migrator,
                                   reason=f"autoscale:{decision.reason}")
                if str(result.get("reason", "")).startswith("shrink_deferred"):
                    self._defer_total += 1
                applied = not result.get("suppressed") and \
                    int(result.get("n_current", decision.current)) != int(decision.current)
                actual = int(result.get("n_current", decision.current))
                action = "scale_down" if applied else "hold"
            decision.applied = bool(applied)
            decision.result = result
            decision.action = action
            decision.current = int(actual)
            decision.desired = int(actual if applied else decision.desired)
            if applied:
                self._last_action_ms = now
                self._last_action = {
                    "action": action,
                    "reason": decision.reason,
                    "ts_ms": now,
                    "from_n": int(result.get("n_previous", decision.current)),
                    "to_n": int(actual),
                    "migration_count": int(result.get("migration_count", 0) or 0),
                }
                self._desired = int(actual)
            return decision

    # ---------------------------------------------------------------- status
    def _status_dict_locked(self, current: int) -> dict:
        """调用方须持有 ``self._lock``；构造状态字典（current 由调用方提供）。"""
        return {
            "mode": self.config.mode,
            "desired": int(self._desired),
            "current": int(current),
            "last_action": dict(self._last_action),
            "cooldown_remaining_ms": int(self.cooldown_remaining_ms()),
            "high_watermark": float(self.config.high_watermark),
            "low_watermark": float(self.config.low_watermark),
            "target_sessions_per_shard": int(self.config.target_sessions_per_shard),
            "defer_total": int(self._defer_total),
            "stale": False,
        }

    def status(self, current: int | None = None) -> dict:
        """同步状态（锁序：autoscaler._lock -> pool._lock；禁止在持 pool 锁时调用）。"""
        with self._lock:
            if current is None:
                current = int(_current_n(self.pool))
            out = self._status_dict_locked(int(current))
            self._status_cache = dict(out)
            return out

    def status_snapshot(self, current: int | None = None) -> dict:
        """G7/#ABBA：不阻塞、不触碰 pool 的状态快照（供 ``/healthz`` 廉价观测）。

        - 自锁可立即取得：用调用方传入的 pool 快照 ``current`` 构造新鲜状态并刷新发布缓存
          （``stale=False``）；``current`` 缺省时用发布缓存 / ``_desired``（绝不调用 pool
          方法、不取 pool 锁）；
        - 自锁被 evaluate/run_once 长操作占用：不等待，返回最近发布的状态缓存并刷新
          ``current``（降级，显式 ``stale=True``），字段结构保持完整。
        """
        acquired = False
        try:
            acquired = self._lock.acquire(blocking=False)
        except Exception:  # noqa: BLE001
            acquired = False
        if acquired:
            try:
                if current is not None:
                    c = int(current)
                else:
                    cache = getattr(self, "_status_cache", None)
                    if isinstance(cache, dict) and isinstance(cache.get("current"), int):
                        c = int(cache["current"])
                    else:
                        c = int(self._desired)
                out = self._status_dict_locked(c)
                self._status_cache = dict(out)
                return out
            finally:
                try:
                    self._lock.release()
                except Exception:  # noqa: BLE001
                    pass
        cache = getattr(self, "_status_cache", None)
        if isinstance(cache, dict):
            out = dict(cache)
            out["last_action"] = dict(cache.get("last_action") or {})
            if current is not None:
                out["current"] = int(current)
            out["stale"] = True
            return out
        return {
            "mode": self.config.mode,
            "desired": int(self._desired),
            "current": int(current) if current is not None else int(self._desired),
            "last_action": dict(self._last_action),
            "cooldown_remaining_ms": 0,
            "high_watermark": float(self.config.high_watermark),
            "low_watermark": float(self.config.low_watermark),
            "target_sessions_per_shard": int(self.config.target_sessions_per_shard),
            "defer_total": int(self._defer_total),
            "stale": True,
        }

    # ------------------------------------------------------------ background
    def start(self, interval_s: float = 1.0) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._interval_s = max(0.05, float(interval_s))
            self._stop.clear()
            thread = threading.Thread(target=self._loop, name="aep-autoscaler", daemon=True)
            self._thread = thread
            thread.start()

    def stop(self) -> None:
        self._stop.set()
        thread = self._thread
        if thread is not None:
            thread.join(timeout=5)
        self._thread = None

    def _loop(self) -> None:
        while not self._stop.wait(self._interval_s):
            try:
                self.run_once()
            except Exception:
                # 控制器故障不得拖垮执行面；下一次 tick 重试。
                continue

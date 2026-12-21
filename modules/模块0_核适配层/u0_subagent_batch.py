# -*- coding: utf-8 -*-
"""U0 桥侧子会话并列与并发治理（f14 SB4 / E56）——batch 模型 · 并发预算 · 聚合层。

变更文档：.trae/documents/20261001_模块0_子会话并列与并发治理.md
依据：spec §三 E56 / §四 I7·I8·I9·M1/M2/M3 / §6.5 SB4 / §九 白名单 / §十 Skill；
      plans/01 §5.1（并列语义 DelegationBatch）/§5.2（消灭单指针族）/§5.3（并发治理·现状无执行点）
      /§5.4（集群级聚合·接口预留）/§10.2（E56 判据）；
      契约（**只读消费，不重建**）= public/config_template/subagent_limits.schema.json（SB0① 冻结）。

定位（本模块是 E56「并列 + 并发 + 聚合」在桥侧的**唯一落点**）：
- **并列语义（§5.1）**：`DelegationBatch = {batchId, parentId, children: sessionId[]（有序）}`
  ——把「单指针承载 N 路」升级为一等 batch。
- **并发治理（§5.3，现状无执行点）**：并发上限**下沉为配置契约**，由 `ConcurrencyBudget`
  做**真实运行期执行点**——单批 / 全局超限 **fail-loud**（禁止静默截断/裁剪/兜底）。
- **幂等集按父域 namespace 隔离（§5.3）**：`NamespacedIdempotencySet` ——每命名空间有界，
  溢出**按命名空间 FIFO 淘汰**，**绝不整体 clear**（消除无界增长与「溢出整体 clear」造成的重放）。
- **集群级聚合（§5.4）**：`aggregate_states` ——按 batch / depth / role 的状态计数
  （沿用 blackbox `totalCount/activeCount/omittedCount` 雏形）；预留 `orchestrator` 抽象位
  （大规模调度器归 **F15**，本模块**只定义契约与不变量，不实现本体**）。

信封/性能纪律（M1/M3）：本模块**不改任何事件信封**；配置契约**启动期一次加载**，
运行期仅字典/集合读写（O(1) 摊销），**零新增 I/O，热路径零 jsonschema**（对齐 spec §四 I12）。
"""

from dataclasses import dataclass
import json
import os
from typing import Any, Dict, Iterable, List, Optional, Sequence, Tuple

try:  # E54 唯一状态机（active 判据单一真相源；非必需，缺失时回退常量集）
    from . import u0_subagent_state as _state
except ImportError:  # 直跑/非包加载兜底
    try:
        import u0_subagent_state as _state  # type: ignore
    except ImportError:  # noqa: BLE001
        _state = None  # type: ignore

__all__ = [
    "BatchError",
    "ConcurrencyLimitError",
    "DelegationBatch",
    "create_batch",
    "ConcurrencyBudget",
    "NamespacedIdempotencySet",
    "aggregate_states",
    "admit_batch",
    "orchestrator_slot",
    "DEFAULT_LIMITS",
]

# §3 状态机「运行中」投影（与 plans/01 §3.2 一致；_state 可用时以其为准——单一真相源）
_ACTIVE_STATES_FALLBACK = frozenset({"spawning", "running", "settling"})

_LIMITS_REL = os.path.join("public", "config_template", "subagent_limits.schema.json")


class BatchError(ValueError):
    """batch 模型 / 幂等集 / 契约违例 —— fail-loud（禁止静默兜底）。"""


class ConcurrencyLimitError(BatchError):
    """并发预算超限 —— fail-loud（§5.3；禁止静默截断/裁剪/兜底）。"""


# ---------------------------------------------------------------------------
# 配置契约加载（subagent_limits；启动期一次加载 → 运行期 O(1) 查表、零 I/O、零 jsonschema）
# ---------------------------------------------------------------------------


def _root_dir() -> str:
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(here))


def _load_limits(path: Optional[str] = None) -> Dict[str, Any]:
    p = path or os.path.join(_root_dir(), _LIMITS_REL)
    try:
        with open(p, encoding="utf-8") as f:
            doc = json.load(f)
    except Exception as e:  # noqa: BLE001 —— 启动期 fail-loud：契约缺失/畸形不得静默
        raise BatchError("子会话上限契约不可读/不可解析：%s -> %s" % (p, e))
    defaults = (doc.get("properties", {}).get("defaults", {}) or {}).get("properties", {}) or {}
    out: Dict[str, Any] = {}
    for key in ("maxDepth", "maxGovernanceDepth", "maxParallelPerBatch", "maxParallelGlobal"):
        top = doc.get(key)
        if isinstance(top, dict) and "default" in top:
            out[key] = top["default"]
        else:
            d = defaults.get(key, {})
            out[key] = d.get("default", d.get("const", 0))
    timeouts: Dict[str, Any] = {}
    tprops = (doc.get("properties", {}).get("timeouts", {}) or {}).get("properties", {}) or {}
    for key, spec in tprops.items():
        if isinstance(spec, dict) and "default" in spec:
            timeouts[key] = spec["default"]
    out["timeouts"] = timeouts
    return out


def _norm_limit(value: Any, name: str) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or value < 0:
        raise BatchError("limits.%s 非法（须为非负整数）：%r" % (name, value))
    return value


# ---------------------------------------------------------------------------
# 并列语义（§5.1）
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class DelegationBatch:
    """一批并列委派（同父、有序 children）。不可变值对象（构造经 create_batch 校验）。"""

    batch_id: str
    parent_id: str
    children: Tuple[str, ...]

    def index_of(self, child_id: str) -> int:
        try:
            return self.children.index(child_id)
        except ValueError:
            raise BatchError("child %r 不在 batch %r 内" % (child_id, self.batch_id))

    def contains(self, child_id: str) -> bool:
        return child_id in self.children

    @property
    def size(self) -> int:
        return len(self.children)


def _require_nonempty_str(value: Any, where: str) -> str:
    if not isinstance(value, str) or not value:
        raise BatchError("%s 必须为非空字符串（实际=%r）" % (where, value))
    return value


def create_batch(batch_id: str, parent_id: str, children: Sequence[str]) -> DelegationBatch:
    """构造 DelegationBatch：有序 children；重复/空值 **fail-loud**（不得静默去重）。"""
    bid = _require_nonempty_str(batch_id, "batchId")
    pid = _require_nonempty_str(parent_id, "parentId")
    if not isinstance(children, (list, tuple)):
        raise BatchError("children 必须为序列（实际=%r）" % (children,))
    seen: set = set()
    ordered: List[str] = []
    for c in children:
        cid = _require_nonempty_str(c, "children 元素")
        if cid in seen:
            raise BatchError("batch %r 的 children 含重复 childSessionId=%r" % (bid, cid))
        seen.add(cid)
        ordered.append(cid)
    return DelegationBatch(batch_id=bid, parent_id=pid, children=tuple(ordered))


# ---------------------------------------------------------------------------
# 并发预算执行点（§5.3）
# ---------------------------------------------------------------------------


class ConcurrencyBudget:
    """并发预算**运行期执行点**（单批 / 全局上限；超限 fail-loud）。

    - 上限来源 = 配置契约（`subagent_limits`，缺省用 `DEFAULT_LIMITS`）；上限 = 0 ⇒ 不设该维上限。
    - 幂等：重复 `reserve` 同一 child 不重复计数（GIL 原子粒度字典读写，与桥多 loop 既有面一致）。
    - 复杂度：`reserve`/`release` O(1) 摊销，**无 I/O、无 jsonschema**（M3）。
    """

    def __init__(self, limits: Optional[Dict[str, Any]] = None) -> None:
        src = limits if limits is not None else DEFAULT_LIMITS
        if not isinstance(src, dict):
            raise BatchError("limits 必须为对象（实际=%r）" % (src,))
        self.max_parallel_per_batch = _norm_limit(src.get("maxParallelPerBatch", 0), "maxParallelPerBatch")
        self.max_parallel_global = _norm_limit(src.get("maxParallelGlobal", 0), "maxParallelGlobal")
        # child_id -> (parent_id, batch_id|None)
        self._active: Dict[str, Tuple[str, Optional[str]]] = {}
        # batch_id -> 活跃计数（减 O(1) 查询）
        self._batch_active: Dict[str, int] = {}

    def reserve(self, child_id: str, *, parent_id: str, batch_id: Optional[str] = None) -> bool:
        """准入一个子会话；超限 **fail-loud**（且**不产生副作用**）。返回是否新准入。"""
        cid = _require_nonempty_str(child_id, "childSessionId")
        _require_nonempty_str(parent_id, "parentId")
        if batch_id is not None:
            _require_nonempty_str(batch_id, "batchId")
        if cid in self._active:
            return False  # 幂等短路（同 child 不重复计数）
        if self.max_parallel_global and len(self._active) >= self.max_parallel_global:
            raise ConcurrencyLimitError(
                "全局并发超上限：active=%d >= maxParallelGlobal=%d（fail-loud）"
                % (len(self._active), self.max_parallel_global))
        if batch_id is not None and self.max_parallel_per_batch:
            cur = self._batch_active.get(batch_id, 0)
            if cur >= self.max_parallel_per_batch:
                raise ConcurrencyLimitError(
                    "单批并发超上限：batch=%s active=%d >= maxParallelPerBatch=%d（fail-loud）"
                    % (batch_id, cur, self.max_parallel_per_batch))
        self._active[cid] = (parent_id, batch_id)
        if batch_id is not None:
            self._batch_active[batch_id] = self._batch_active.get(batch_id, 0) + 1
        return True

    def release(self, child_id: str) -> bool:
        """释放一个子会话槽位；幂等（未准入返回 False）。"""
        rec = self._active.pop(child_id, None)
        if rec is None:
            return False
        batch_id = rec[1]
        if batch_id is not None:
            cur = self._batch_active.get(batch_id, 0)
            if cur <= 1:
                self._batch_active.pop(batch_id, None)
            else:
                self._batch_active[batch_id] = cur - 1
        return True

    def global_active_count(self) -> int:
        return len(self._active)

    def batch_active_count(self, batch_id: str) -> int:
        return self._batch_active.get(batch_id, 0)

    def has_capacity_for(self, batch_id: Optional[str] = None) -> bool:
        """预算求值（O(1)，不产生副作用）：供呈现层 / 编排器只读咨询。"""
        if self.max_parallel_global and len(self._active) >= self.max_parallel_global:
            return False
        if batch_id is not None and self.max_parallel_per_batch:
            return self._batch_active.get(batch_id, 0) < self.max_parallel_per_batch
        return True


# ---------------------------------------------------------------------------
# 幂等集：按父域 namespace 隔离 + 有界（§5.3）
# ---------------------------------------------------------------------------


class NamespacedIdempotencySet:
    """进程级幂等集（父域 namespace 隔离 + 有界 + 无整体 clear）。

    现状病理（plans/01 §5.3）：模块级单例幂等集**无父域隔离**且**无上限**——长程运行无界增长，
    且既有「溢出即整体 clear」实现会造成**重放**（清空后旧帧被当新帧再处理）。

    本实现：
    - `add(namespace, key)`：同 namespace 同 key 幂等（返回 False）；
    - 每命名空间**有界**：达 `max_per_namespace` 走**该命名空间 FIFO** 淘汰（`evicted_count` 计数）；
      **绝不触碰其他命名空间**（防重放扩散）；
    - 命名空间数达 `max_namespaces` 而需新命名空间 ⇒ **fail-loud**（须显式 `evict_namespace`，
      禁止静默无界增长）。
    """

    def __init__(self, max_per_namespace: int = 1024, max_namespaces: int = 256) -> None:
        self._max_per_namespace = _norm_limit(max_per_namespace, "max_per_namespace")
        self._max_namespaces = _norm_limit(max_namespaces, "max_namespaces")
        if self._max_per_namespace == 0:
            raise BatchError("max_per_namespace 必须 > 0（0 会造成无界增长）")
        # namespace -> dict[key] = None（保持插入序，供 FIFO 淘汰）
        self._sets: Dict[str, Dict[str, None]] = {}
        self._evicted = 0

    def add(self, namespace: str, key: str) -> bool:
        ns = _require_nonempty_str(namespace, "namespace")
        k = _require_nonempty_str(key, "key")
        bucket = self._sets.get(ns)
        if bucket is None:
            if self._max_namespaces and len(self._sets) >= self._max_namespaces:
                raise BatchError(
                    "命名空间数超上限：%d >= max_namespaces=%d（须显式 evict_namespace，fail-loud）"
                    % (len(self._sets), self._max_namespaces))
            bucket = {}
            self._sets[ns] = bucket
        if k in bucket:
            return False  # 幂等
        if self._max_per_namespace and len(bucket) >= self._max_per_namespace:
            # 该命名空间 FIFO 淘汰最旧（**只动本命名空间**——防重放扩散）
            oldest = next(iter(bucket))
            del bucket[oldest]
            self._evicted += 1
        bucket[k] = None
        return True

    def contains(self, namespace: str, key: str) -> bool:
        bucket = self._sets.get(namespace)
        return bool(bucket) and key in bucket

    def namespace_size(self, namespace: str) -> int:
        return len(self._sets.get(namespace, {}))

    def namespaces(self) -> List[str]:
        return list(self._sets.keys())

    def evict_namespace(self, namespace: str) -> bool:
        """显式按命名空间淘汰（唯一清除通道；**无全局 clear API**）。"""
        return self._sets.pop(namespace, None) is not None

    def evicted_count(self) -> int:
        return self._evicted


# ---------------------------------------------------------------------------
# 集群级聚合（§5.4）
# ---------------------------------------------------------------------------


def _is_active(state: Any) -> bool:
    if _state is not None:
        try:
            return bool(_state.derive_projections(state)["isRunning"])  # type: ignore[attr-defined]
        except Exception:  # noqa: BLE001 —— 回退常量集（不影响聚合）
            pass
    return state in _ACTIVE_STATES_FALLBACK


def aggregate_states(states: Iterable[Dict[str, Any]], *, window_limit: Optional[int] = None) -> Dict[str, Any]:
    """按 batch / depth / role 的状态计数聚合（§5.4）。

    - `totalCount` = 参与聚合的全量；`activeCount` = state ∈ 运行中投影；
    - `omittedCount` = 超出 `window_limit` 窗口的条目数（**显式**，非静默丢弃）；
    - `byBatch` / `byDepth` / `byRole` = 各自 total/active 计数；`truncated` = 是否被窗口截断。
    """
    items = list(states)
    by_batch: Dict[Any, Dict[str, int]] = {}
    by_depth: Dict[Any, Dict[str, int]] = {}
    by_role: Dict[Any, Dict[str, int]] = {}
    active = 0
    for s in items:
        if not isinstance(s, dict):
            raise BatchError("state 条目必须为对象（实际=%r）" % (s,))
        is_act = _is_active(s.get("state"))
        if is_act:
            active += 1
        for table, key in ((by_batch, s.get("batch")), (by_depth, s.get("depth")), (by_role, s.get("role", "unknown"))):
            row = table.get(key)
            if row is None:
                row = {"total": 0, "active": 0}
                table[key] = row
            row["total"] += 1
            if is_act:
                row["active"] += 1
    total = len(items)
    if window_limit is not None:
        window_limit = _norm_limit(window_limit, "window_limit")
        truncated = total > window_limit
        omitted = max(0, total - window_limit)
    else:
        truncated = False
        omitted = 0
    return {
        "totalCount": total,
        "activeCount": active,
        "omittedCount": omitted,
        "truncated": truncated,
        "byBatch": by_batch,
        "byDepth": by_depth,
        "byRole": by_role,
    }


def admit_batch(batch: DelegationBatch, budget: "ConcurrencyBudget") -> List[str]:
    """**batch 准入执行点**（§5.3）——按有序 children 逐个 `reserve`；超限 **fail-loud**。

    这是并发上限在「桥侧编排器」的**真实执行点**：单批超 `maxParallelPerBatch`（或全局超
    `maxParallelGlobal`）即抛 `ConcurrencyLimitError`（禁止静默截断/裁剪/兜底），已准入的槽位
    由调用方按失败语义释放。返回已准入的 children（有序）。
    """
    if not isinstance(batch, DelegationBatch):
        raise BatchError("admit_batch: batch 必须为 DelegationBatch")
    admitted: List[str] = []
    for child in batch.children:
        budget.reserve(child, parent_id=batch.parent_id, batch_id=batch.batch_id)
        admitted.append(child)
    return admitted


def orchestrator_slot() -> Dict[str, Any]:
    """集群级编排器（大规模调度器）**仅契约位**——本体归 F15（plans/01 §5.4）。"""
    return {"scheduled": False, "owner": "F15", "contractSlot": True}


# ---------------------------------------------------------------------------
# 模块级默认（启动期一次加载 → 运行期 O(1)、零新增 I/O）
# ---------------------------------------------------------------------------

DEFAULT_LIMITS: Dict[str, Any] = _load_limits()

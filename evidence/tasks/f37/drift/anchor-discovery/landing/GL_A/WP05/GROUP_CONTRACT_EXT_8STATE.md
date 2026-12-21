# GL-A · WP-05 扩展 · 8 态 / 40 合法 / 16 非法迁移（冻结契约）

- 日期：2026-11-15
- 人类裁决：**WP-05 补 8 态/40 迁移（C-AD-8/9/12）**；1e4，不跑 1e6；>30s 持锁。
- 性质：组级扩展契约；不宣称 WP-05 闭合，闭合归 L4 独立核验 + GN-004 + 人类。
- 只读上游：`spec.md §13.3.1-13.3.4 / §13.4 D1-D8`、`lifecycle-plan.md §2.1-2.3`、`topology.md §10.3`、`checklist.md C-AD-8/9/12`、GN-004 WP-05 必改 1。
- 写面：`cui/core/freshness.py` + `runtime.py` 单点接线；`landing/GL_A/WP05/**`；相关变更档。禁写 `cui/adapters/sqlite/storage.py`、`cui/root/tree.py|nodes.py|cbor.py`、`public/**`、HTM1、`.trae/rules/**`、根 `AGENTS.md`、`current-note.md`、`.trae/specs/**`。

> **强制召回块 · 逐字保留并向下传递**
> 本节点在执行前必须显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（别名 lelouch / Zero）：先过门（多来源/多文件/多模块、多个独立部分、自建产物结论、需要独立核对），按角色读 `references/`；中层不得亲自包揽全部业务攻坚，必须最大化有效委派；结论必须外置独立核对。**后续每一级委派都必须逐字携带本召回块并继续向下传递；未携带的委派无效；所有节点未召回 = 未执行。**

## 1. 冻结状态与迁移表

`STATES = (INITIALIZING, FRESH, STALE, DEGRADED, UNKNOWN, REBUILDING, QUARANTINED, DRAINING)`；8×7=56 有序对，40 合法 + 16 非法。`LEGAL_TRANSITIONS` 逐条：

| from | 合法目标 |
|---|---|
| INITIALIZING | FRESH, DEGRADED, STALE, UNKNOWN, QUARANTINED, DRAINING |
| FRESH | STALE, DEGRADED, UNKNOWN, REBUILDING, QUARANTINED, DRAINING |
| STALE | REBUILDING, UNKNOWN, QUARANTINED, DRAINING |
| DEGRADED | FRESH, STALE, REBUILDING, UNKNOWN, QUARANTINED, DRAINING |
| UNKNOWN | INITIALIZING, REBUILDING, DEGRADED, QUARANTINED, DRAINING |
| REBUILDING | FRESH, DEGRADED, STALE, QUARANTINED, UNKNOWN, DRAINING |
| QUARANTINED | REBUILDING, INITIALIZING, DRAINING |
| DRAINING | INITIALIZING, REBUILDING, DEGRADED, UNKNOWN |

`ILLEGAL_TRANSITIONS` 为 56 对减上表，必须逐条显式列出（16 条）：INITIALIZING→REBUILDING；FRESH→INITIALIZING；STALE→INITIALIZING/FRESH/DEGRADED；DEGRADED→INITIALIZING；UNKNOWN→FRESH/STALE；REBUILDING→INITIALIZING；QUARANTINED→FRESH/STALE/DEGRADED/UNKNOWN；DRAINING→FRESH/STALE/QUARANTINED。

## 2. 冻结 API（`cui/core/freshness.py`）

```python
STATES = (...)
INITIALIZING = "INITIALIZING"; REBUILDING = "REBUILDING"
QUARANTINED = "QUARANTINED"; DRAINING = "DRAINING"
LEGAL_TRANSITIONS: dict[str, tuple[str, ...]]
ILLEGAL_TRANSITIONS: frozenset[tuple[str, str]]
ALL_TRANSITIONS: tuple[tuple[str, str], ...]   # 56

def transition_table() -> list[dict]           # 56 行 {from,to,allowed}
def classify(snapshot: Mapping[str, Any]) -> str

class FreshnessTracker:
    def transition(self, target: str, evidence: Mapping[str, Any] | None = None) -> str
    def classify(self, snapshot: Mapping[str, Any] | None = None) -> str
    def legal_targets(self) -> tuple[str, ...]
    def illegal_targets(self) -> tuple[str, ...]
    @property
    def blocked_transitions(self) -> list[dict]
    def on_homura_stop(self, missed: int = 0, coverage: Any = None) -> str
    def on_homura_resume(self) -> str
    def on_integrity(self, result: Any) -> str
    def on_index(self, payload: Any = None) -> str
    def on_quarantine(self, evidence: Any = None) -> str
    def on_draining(self, evidence: Any = None) -> str
    def on_repair(self, evidence: Any = None) -> str
```

`signal(kind, payload)` 新增：`homura_stop` / `homura_resume` / `integrity` / `index` / `quarantine` / `draining` / `repair` / `lifecycle`（`lifecycle` payload `{target,evidence}` 直接 `transition`）。旧 signal 名称不变。

## 3. 冻结语义

1. **唯一写入口**：所有状态写入必须经 `transition(current,target,evidence)` 查表；`classify` 只算候选、不赋值。表外目标（非 8 态）与 16 非法目标：**保持当前态 + 记 `blocked_transitions` 审计**，不得写状态。
2. **同态**：`target==current` 为 no-op（不记迁移、不写 `state_since`）。
3. **合法迁移**：更新 `state/state_since/state_reason/evidence_ref`，追加 `transitions`（保留近期 1024 条）。
4. **候选优先级**（`classify`/`_compute_state`）：`corrupt → QUARANTINED`；`drain → DRAINING`；`closed/无源/未 armed → UNKNOWN`；`cold_init → INITIALIZING`；`rebaseline → REBUILDING`；`overflow/lag/stop/rebaseline_required → STALE`；`homura_down/watcher-only/read_only/blind_spot → DEGRADED`；`shards 不全/未对账 → DEGRADED`；全部满足 → FRESH；否则 DEGRADED。
5. **恢复必须走迁移**：`STALE→FRESH`、`STALE→DEGRADED`、`QUARANTINED→*` 非白名单方向一律 blocked；恢复路径为 `STALE/QUARANTINED → REBUILDING → FRESH`（或表中允许的其它路径）。不得用 `on_reconcile` 直接洗白。
6. **`on_rebaseline`**：置 `op_in_progress=rebaseline`、`rebaseline_required=True`，清 overflow/stop；候选 `REBUILDING`。`on_reconcile` 全片覆盖且 lag0 时清 `op_in_progress/rebaseline_required`，候选 FRESH（从 REBUILDING 合法）。
7. **`on_homura_stop`**：置 `homura_down=True`；候选 `DEGRADED`（C-AD-8；候选发现计数由调用方/探针提供 >0，状态不得 FRESH）。`on_homura_resume` 清除；仅在源/分片/对账仍满足时经 `DEGRADED→FRESH` 合法恢复。
8. **`on_integrity`**：`corrupt` → QUARANTINED；`torn_tail` → DEGRADED；`ok` 清 integrity。隔离态不得直接 `→FRESH/DEGRADED/STALE/UNKNOWN`；须 `on_repair` → REBUILDING。
9. **`on_index`**：`{op_in_progress: cold_init|rebaseline|drain|none, index_present, shard_complete_ratio}`；cold_init → INITIALIZING；complete → 清 op；partial 记录 `shards_incomplete`。
10. **`on_close`**：closed/unarmed/source none；候选 UNKNOWN；从 QUARANTINED/DRAINING? 表中 QUARANTINED→UNKNOWN 非法（blocked），DRAINING→UNKNOWN 合法。
11. **snapshot 增**：`state_reason`、`evidence_ref`、`homura_down`、`op_in_progress`、`index_present`、`integrity`、`legal_targets`、`illegal_targets`、`blocked_transitions`、`blocked_count`、`transition_table_version`。
12. **兼容**：四值常量与旧 signal 名保留；旧四值矩阵中 `lag→FRESH`、`stop→FRESH` 的旧路径改为需 REBUILDING 的显式恢复（本次扩展的语义变更，旧证据不作为新判据）。

## 4. 验收与证据

| 判据 | 门槛 |
|---|---|
| C-AD-9 | 56 对全表驱动；40 合法全过、16 非法全 blocked 且状态不变；表外目标 blocked；`transition_56.json` |
| C-AD-8 | Homura 停摆注入：候选发现 >0，状态 DEGRADED，非 FRESH；resume 可恢复 |
| C-AD-12 | D1–D8 每类至少一条检测→状态→恢复/隔离路径（WP-05 状态层；实际恢复归 WP-08） |
| C-AD-4/11 | 旧四值/overflow/stop/watcher-only 不回归（新语义下恢复路径显式） |
| 1e4 | 捕获 10000/10000、ratio 1.0 |
| 回归 | f38 103 passed + 37 subtests |
| 红先证 | 每条非法迁移必拒；合法反事实；器械自检 |
| 时间墙 | case ≤120s、whole ≤300s、stall 30s、RSS<1GB、avail≥6144MB；>30s 持 heavy_case_lock |

## 5. 叶与拓扑

- Leaf-1（general）：产品 `freshness.py` + runtime 单点（如需）；只写允许面；产出 `impl/wp05/LEAF1_EXT_REPORT.md`。
- Leaf-2（general）：F40 探针 + `transition_56.json` + C-AD-8/9/12 + 1e4/f38 + 红先证/器械自检；只写 `impl/wp05/**`。
- Leaf-3（general，独立）：独立复跑 + 56 对复算 + 代码审查 + 数字复算；只写 `impl/wp05/verify/**`。
- 串行 Leaf-1→Leaf-2→Leaf-3；1e4 性能 case 串行；不跑 1e6/dev/live。

## 6. 残差

- 真实 CUI 运行期 source/shards 声明仍属调用方；本层只提供状态机与信号。
- D1–D8 的真实隔离/重建/恢复实现归 WP-08；本层只验状态层闭环与显式 blocked。
- 旧 L4 四值证据保留为历史；新语义下 STALE→FRESH 不再直接放行。

# B-HOM-01 闭合接线（closure gate 接入 runtime checkpoint 实际路径）

- 日期：2026-11-16
- 性质：接线结果 + 通道 A/独立核验；**不判产品 PASS/FAIL、不宣称闭合**。
- **BLK-9 关闭（重跑证据层面，2026-11-16）**：当前代码单一全绿 f38 批次 **103/37**（重跑 + 独立各一次，`test_a_rto` PASS）；RTO p50 456.8–463.7ms（薄余量，D-T4）保留。见 `BLK9_FINAL_GREEN.md`。
- 变更档：`.trae/documents/20261116_模块14_B-HOM-01闭合接线.md`
- 证据：`impl/wp08/p0/wire/**`（实现/冒烟）、`impl/wp08/p0/verify2/**`（独立）

## 1. 接线结构（宿主词元隔离）

- **core（宿主无关）** `cui/core/runtime.py`：
  - `set_closure_policy(policy)` / `closure_gate()`：无 policy → `ALLOWED/no_policy`；有则调用并规范化/透传（缺键/抛错 fail-closed）。
  - `checkpoint()` **首行** 调用 `closure_gate()`；不允许 → `CuiError("CUI-E-403", ..., details=dict(gate))`（`_require_ready` 之前）。
  - `cui/core/{runtime,checkpoint,coverage}.py` 对 `geass|homura|gn004|gn-004` **0 命中**（f38 不变式恢复）。
- **host** `cui/compat.py`（词元只在此层）：
  - `TrackARuntime._closure_policy()`：pending→`REJECTED`；provider 抛错→`REJECTED/pending_unavailable`（fail-closed）；`freshness.snapshot().get("homura_down")`→`PENDING_ARBITRATION`；否则 `ALLOWED`。
  - `__init__` 注册 `runtime.set_closure_policy(self._closure_policy)`；`set_closure_pending_provider`；`closure_preflight` 无参时委托。
- **调用点**：`TrackARuntime.checkpoint()` → `CuiRuntime.checkpoint()` → `closure_gate()` → host policy。

## 2. 动态观测（1e4；实现 / 独立）

| 场景 | gate | checkpoint |
|---|---|---|
| Homura down（`on_homura_stop(4)`） | `PENDING_ARBITRATION / homura_not_fresh / closure_relevant=True` | `CUI-E-403`，`details.state=PENDING_ARBITRATION` |
| pending（`closure_relevant=None`） | `REJECTED / pending_candidates / pending_count=1` | `CUI-E-403`，`details.state=REJECTED` |
| provider 抛错 | `REJECTED / pending_unavailable`（fail-closed） | `CUI-E-403` |
| fresh + 无 pending | `ALLOWED / ok` | 成功出版 `seq=1`（恢复后 `seq=2`） |
| raw runtime 无 policy | `ALLOWED / no_policy`（core 通用） | 成功 |

- `.anchors` 前后 `{exists:False,count:0}`（零写）；pending `deepcopy` 前后逐字相等。
- 调用点证据：静态（`checkpoint()` 首行 `closure_gate()` 在 `_require_ready`/`write_session` 之前）+ 动态 spy（allow/deny 计数、deny 透传 details）。

## 3. f38 / 回归 / F40

- **f38**：四文件定向 **103 passed / 37 subtests**（rc=0）；`test_cui_anti_disaster.py` 隔离 **5 passed / 7 subtests**。`test_a_rto` RTO 为已知**负载敏感 D-T4**（本轮隔离未 flake；不改 tests、不放宽）。
- storage/lock：rc=0。
- **F40**：实现 7 PASS/1 FAIL（上轮 f38 词元红，已由重构消除）；独立 4 批 **PASS=11**，`FAIL/BLOCKED/UNDECIDABLE/STALL/TIMEOUT=0`，`orphans=[]`。
- **红先证**：三反事实（blocked 不抛 / state 错 / pending 允许）均抛 `AssertionError`；扫描器自检（大写串命中、干净串 0）非恒真。

## 4. 残差

| ID | 项 | 说明 |
|---|---|---|
| BHOM-RTO | `test_a_rto` RTO 负载敏感（D-T4） | 隔离稳定；未改 tests |
| BHOM-1E6 | 未跑 1e6/dev/live | 1e4 |
| BHOM-PREFLIGHT | `closure_preflight` 仅无参时委托 host policy | 有参调用仍本地判定（向后兼容） |

## 5. 叶 task_id（逐字）

| 叶 | subagent_type | actual_agent_id | 状态 |
|---|---|---|---|
| 接线（Leaf-W） | general | `ses_e1c7c8a08fferRq0I5DAufa1rv` | 已完成（含 f38 词元重构；同 task 续接） |
| 独立核验（Leaf-V2） | general | `ses_e1c621cbcffe5AQ0zgPPuRi2UL` | 已完成（F40 PASS=11） |

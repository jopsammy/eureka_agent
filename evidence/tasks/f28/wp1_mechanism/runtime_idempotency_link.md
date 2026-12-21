# 运行时幂等证据链接（WP1 机制侧 → C6 跨层 live）

- **建立者**：f28 C2 叶（2026-11-04）
- **当前状态**：**已接 C6（2026-11-04，C6 叶回填）**
- **回填依据**：`test_reports/f28/wp5_idempotency/README.md`、`live_28770.json`、`pytest_green.txt`、`pytest_red_first.txt`；生产复跑 `test_reports/f28/w1/prod_8770_20261104/`（`c3_compact.json` / `c6_fork_same_key.json`）。
- **机制侧就绪**：`modules/模块3_控制面闸门/capability_semantics.py` + `test_capability_semantics.py`
  - 判据：同输入两次 → 同 `idempotency_key`；创意型不同 requestID → 不同键；缺 target/requestID → 稳定 `ValueError`。
  - 证据：`test_reports/f28/wp1_mechanism/pytest_green.txt` / `pytest_red_first.txt`。

## 一、语义 ↔ C6 实现核对（逐能力）

> C6 实现：`u0_capability_ledger.REPLAYABLE_CAPABILITIES = {fork, branch, compact}`；tombstone / 回放前存活校验；`u0_http_bridge` compact 内容边界键 + `dedupe=True`。

| 能力 | 机制层分类 | C6 实际实现 | live 证据 | 结论 |
|---|---|---|---|---|
| `revert` | `convergent` | **不纳入账本回放**（`revert` ∉ `REPLAYABLE_CAPABILITIES`）；同 target 由核语义收敛；桥不做状态类回放 | **私有桥 28770 → 共享核 4096**：同 target 两次 `revert.messageID` 逐字一致；`unrevert` 后 `revert=null`（`live_28770.json.steps.revert`） | **一致（PASS）** |
| `compact` | `replay`（内容边界） | `compact` ∈ `REPLAYABLE_CAPABILITIES`；内容边界键 = `content-<非 compaction 消息数>-<sha1(非 compaction 消息 id 序列)[:16]>`（排除 v1/v2 compaction 消息与 summary 助手）；`_forward_capability(..., targets=边界, dedupe=True)` | **28770（当前码）**：同边界两次 `[200,200]`、均 `data=True`；核 compaction 计数 `0 → 1 → 1`（仅 1 条）；边界指纹前后一致。**8770 生产复跑**：`POST /summarize` 无 body → `200 {"data": true}`，compaction `0 → 1`（`c3_compact.json`；注：8770 仍旧码，键为 `:session`，不验本批边界键） | **一致（28770 PASS；8770 仅验 C3）** |
| `fork` | `creative` | `fork` ∈ `REPLAYABLE_CAPABILITIES`；创造型键携带 requestID；回放前存活校验 + 删除后 tombstone；失效即重执行 | **28770（当前码）**：同 key ×2 → 同一 child `ses_e5aafc5b…`；核直删 child 后同 key → 新 child `ses_e5aafc57…`（liveness）；桥删除后同 key → 新 child `ses_e5aafc54…`（tombstone）；账本 effective active = 最后 child。**8770 生产复跑**：同 key ×2 → 同一 child `ses_e5a8e2e7…`，账本 fork 行 `0 → 1`，红先证（断言两 child 不同）触发 `AssertionError`（`c6_fork_same_key.json`） | **一致（PASS）** |
| `branch` | `creative` | 同 `fork`（桥端点复用 fork；独立能力 id；∈ `REPLAYABLE_CAPABILITIES`） | 机制/单测覆盖；live 以 fork 等价路径取证 | **一致（机制 + fork 等价 live）** |
| `regenerate` | `creative` | **不纳入账本回放**（`regenerate` ∉ `REPLAYABLE_CAPABILITIES`；走 prompt 通道） | 不在 C6 live 范围 | **一致（creative 不要求回放）** |

**一致性机判**：`replay` 类 == `REPLAYABLE_CAPABILITIES − CREATIVE_CAPABILITIES` == `{compact}`；
`creative` 类 == `CREATIVE_CAPABILITIES` == `{fork, branch, regenerate}`；`revert` 分类 `convergent` 且 ∉ 回放集合。
测试：`test_replay_matches_c6_ledger` / `test_revert_is_not_replayed_but_convergent` / `test_creative_matches_capability_keys`。

## 二、四值结论

| 面 | 四值 | 依据 |
|---|---|---|
| 机制侧语义 / 幂等判据 | **PASS** | 26 passed / 2 skipped；红先证 2 `AssertionError` |
| C6 跨层 live（私有桥 28770，当前码） | **PASS** | `live_28770.json`：verdict=PASS，19.6s，器械自检 4 项成立，清理 PASS |
| 生产复跑（8770 → 4096） | **BLOCKED(resource)**（compact 200 / fork 同键为附带观测） | `prod_8770_20261104/run_summary.json`：正式 BLOCKED(resource)；附带观测不计 PASS |
| **C2（机制 + 运行时 live）** | **未闭合（机制侧达成；运行时 live 由 C6 新码承接，8770 部署面未生效）** | 上述三面合并（按 GN-004 S2 统一口径） |

> **口径边界**：8770 进程启动早于本批 C6 新修（14:23:42 < 14:35/14:41），故 8770 不验证 tombstone / compact 内容边界键；该部署面残余归 **C6 部署面**，不改变 C2「机制语义 + 当前码运行时 live」判据。f28 整体闭合仍待组级 / GN-004 / 人类裁定。

## 回填记录（append-only）

| 日期 | 叶 | 证据路径 | 覆盖能力 | 结论 | 备注 |
|---|---|---|---|---|---|
| 2026-11-04 | C6 | `test_reports/f28/wp5_idempotency/`（README / `live_28770.json` / `pytest_green.txt` / `pytest_red_first.txt`） | revert / compact / fork（+ branch/regenerate 机制核对） | **PASS**（28770 当前码） | tombstone + 存活校验 + compact 内容边界键；C6 整体未闭合（部署面 8770 仍旧码） |
| 2026-11-04 | PROD | `test_reports/f28/w1/prod_8770_20261104/`（`c3_compact.json` / `c6_fork_same_key.json` / `run_summary.json`） | compact / fork | **PASS（C3 / C6 fork）** | 8770 未重启；只验既有行为（fork 同键去重 + compact 200） |

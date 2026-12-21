# C-AD-19 验证结果（顺序两实例 + 锁关闭反事实）

> **O-R3 修正注（后加）**：RED_OLD 的前置 = **A、B 均先 open（同一 base）后写**；GREEN 的「顺序」= **A close 后 B open**；`ShardedIndex` 构造即取写锁 ⇒ **第二实例（含"读者"）也会 busy**。**GREEN 承重 = RED↔CONTROL（仅 reload 开关）21 vs 41**；锁开顺序 open 时 B 已载入 A tail，故 GREEN 单独不证明 reload。证据指针改为实际 `results_*.json` + `evidence_f40/run_all_final/**`（无 `two_instance_40_41.json`）。详见 `C_AD_19_REGISTRATION.md`。

- 日期：2026-11-15
- 裁决：人类「C-AD-19 = 顺序两实例 + 锁关闭反事实；空库 40 / seed 41；关锁旧覆盖 21 RED；开锁 reload 40/41；第二写者 busy；不承诺真实多写者」。
- 性质：**测试/证据**（不改产品）；注册文本见 `C_AD_19_REGISTRATION.md`（主线程并入 `.trae/specs`）。
- 变更档：`.trae/documents/20261115_模块14_CAD19_验证与注册.md`
- 证据：`impl/wp07/cad19/**`（测试叶 + 独立核验）。
- 口径：`ShardedIndex(shards=1)`（canonical）；真值 = raw sqlite `mmr_state.leaf_count` 求和；1e4 用 `shards=8`。

## 1. 矩阵（测试叶 / 独立核验）

| case | leaf_count（raw） | rows（raw/API） | 结论 |
|---|---|---|---|
| **GREEN_EMPTY**（lock on + reload on；A20→close→B20→close） | **40 / 40** | 40 / 40 | 并集=40 |
| **GREEN_SEED**（seed 1） | **41 / 41** | 41 / 41 | 并集=41 |
| **RED_OLD**（lock off + reload off；A/B 先 open）seed 1 | **21 / 21** | 41 / 41 | **旧覆盖（叶丢 20）** |
| **CONTROL_RELOAD**（lock off + reload on） | **41 / 41** | 41 / 41 | reload 单独可救 |
| **BUSY**（lock on；A open；B open） | — | — | index **`IDX-E-BUSY`**；storage **`CUI-E-206`** |
| **SCALE_1E4**（shards=8；A5000→close→B5000→close） | 空 **10000** / seed **10001** | 同 | 1e4 并集正确 |

> 测试叶与独立核验**逐一相同**；独立另记 RED/CONTROL 的 `api_rows=41`（叶丢而行在）。

## 2. root / 行真值

- GREEN_EMPTY root `sha256:2cc93339…f02900` = 独立单实例同序 replay（A20+B20）**逐字相等**。
- GREEN_SEED root `sha256:8c0e97d2…b9253c` = replay（seed+A20+B20）**逐字相等**。
- 行三层一致：raw（`deleted=0`）== `rows()` == 期望。
- RED_OLD：叶 21 与行 41 分歧 = 旧覆盖的直接证据。

## 3. 红先证 / 器械自检

- **红先证**：每判据先证能红（如 GREEN_EMPTY 断言 `==39/==41`、RED `rows==21`、SCALE `==9999` 均抛错）；**最强对照** = 同构造仅 reload 开关不同 → **21 vs 41**（非恒真）。
- **器械自检**：GREEN 时 `_writer_lock` 非 Noop 且 `.writer.lock` 存在；RED 时 A/B 均先 open 成功且 Noop 生效；raw sqlite 逐片读取成功；样本/计数非零；row 经 `ROW_FIELDS`+`anchor_record` schema。
- **F40**：`PASS 6 / FAIL 0 / BLOCKED 0 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0`，exit 0，4.23s，`orphans=[]`。

## 4. 独立核验

- 六 case 独立数字与测试叶逐一相同；root 逐字相等；RED 非恒真（21 vs 41）。
- 代码事实：`_WriterFileLock`（index:125 / storage:143）、`_reload_mmr`（index:1275；`_flush_shard`:1544 / `delete`:1606）；**产品哈希+mtime 前后一致（未改）**。
- D-T：①storage 反事实在 durable 下会被 `BEGIN IMMEDIATE` 打成 DB 级 `CUI-E-206`，需 `legacy` 隔离（D-T3，已隔离）；②测试叶 `evidence_f40` 固定目录复用覆盖（流程残差，不影响数字；独立用独立 run 目录）；③独立首次 CODEFACTS 自身范围解析误命中 `MemoryIndex.delete`（器械假红，已修正）。

## 5. 残差 / 不承诺

| ID | 项 | 说明 |
|---|---|---|
| C-AD-19-NO-MW | **不承诺真实并发多写者** | 本判据仅覆盖「单写者（开锁）+ 顺序两实例 reload」与「旧覆盖反事实」；真实并发 / 多写者 root/MMR 安全不在此判据 |
| R4 | `router.db` ↔ `shard_n.db` 跨片 2PC 非原子 | 未覆盖，仍残差 |
| CAD19-LEGACY | storage 反事实需 `legacy` 隔离 | durable `BEGIN IMMEDIATE` 会在 DB 级拒绝第二写者（与锁无关） |
| CAD19-EVID | 测试叶证据目录复用 | 独立已用独立 run 目录；保留 |
| SCALE | 未跑 1e6/production | 本轮 1e4 |

## 6. 叶 task_id

| 叶 | subagent_type | actual_agent_id（逐字） | 状态 |
|---|---|---|---|
| 测试叶（Leaf-T） | general | `ses_e1d824984ffefLzAYhh6wK6cgI` | 已完成（F40 6/6） |
| 独立核验（Leaf-V） | general | `ses_e1d7ce633ffeLEaLJmVz2fBqCC` | 已完成（数字一致） |

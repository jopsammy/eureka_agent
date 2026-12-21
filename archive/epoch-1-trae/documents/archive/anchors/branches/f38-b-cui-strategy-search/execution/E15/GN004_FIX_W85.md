# E15 · GN004_FIX_W85 — GN-004 观察三项就地修复（H1 / H2 / 口径）

> **角色**：W85 中层（按 GN-004 W84 观察就地修）。**性质 / claim 上限**：`model-conditional`；真实代码 + 受控自检 / 回归。**不宣称**产品可用 / 已闭合。
> 三值口径：**已确认 / 未闭合 / 当前不可判定**（逐项标注，不压扁）。
>
> **召回（逐字遵守）**：`G0-zero-mask-meta-discipline-ritual`（已显式调用，中层 ref）＋ `M4-ringofamphoreus`（本支线授权写模块0/14；涉共享核/桥只读、不重启）＋ `cross-branch-coordination`（TSL：共享面只读）。
>
> **上游**：`E15/GN004_OBSERVATION_W84.md`（独立观察）、`E15/B4_ROLLOUT_W81.md`、`E15/CA_RT_B4_W82.md`、`E15/MDLT_PERF_B4_W83.md`、`E15/GAP_CLOSURE_W84.md`。
>
> **唯一入口纪律**：本文的 pytest / L1/L2 / 红队直跑为**回归与自检**，**不是**正式 adapter 取证；正式通道 A/B 证据仍以 W82/W83 的 adapter 证据为准（`rc ≠ 结论`）。
>
> **H3**：W81–W84 文档已由主线程迁入 `execution/E15/`、根 `E15/` 已删——**本 W85 仅登记，不重复迁移**。

---

## §0 交接摘要（三段）

- **(1) 工程过程**：读 GN-004 观察 + 四份 W81–W84 锚 + `process_learner.py` / `learner_process.py` / `producer.py` → 新增 `snapshot_guard.py` → 改 `process_learner`（STALE_MAX + 校验隔离 + lag 采样）/ `learner_process`（容错加载 + 写 hash）/ `producer`（`f1_stale_q` 升级 + 降级 S0 + 隔离登记）→ 新增 `tests/test_f38b_w85_gn004_fix.py`（8 测试 / 7 对红先证，含两条强制 RED）→ 回归（pytest 30 / L1 10 / L2 3 / 红队 26）。
- **(2) 交接状态**：`未闭合`（机器可验部分全绿；**人类闭环 / 产品侧最终验收未做**；正式 adapter 复取证未在 W85 重跑，见 §6）。
- **(3) 最终结果**：H1 / H2 修复 + lag 运行时采样 + 口径修正；红先证 **8/8 OK（7 对，含强制 RED 2 条）**、pytest 相关 **30 passed**、通道 A L1 **10/10** / L2 **3/3**、红队 dev **26/26（含 E2B/E3B）**。证据 `test_reports/f38/f38b_w85_gn004fix/20261201T195444Z/`。

---

## §1 H1（实质）：陈旧 q 无升级 → 就地修

### 1.1 现象（承 GN-004 §2-H1）
学习进程超过 `max_restarts` 后 `_dead=True`，但 `published` 仍为 1 ⇒ `is_ready()` 在 `published=1` 时永真（原 `process_learner.py:261-268`）、`_f1_learner_available()` 永过（`producer.py:970-985`）⇒ 决策侧**永久使用冻结的陈旧 q**，只有 health 标 `dead=true`，无升级 / 告警 / 降级时限。

### 1.2 修法
- **陈旧度上界 `STALE_MAX`（墙钟）**：`ProcessLearner` 新增 `stale_max_s`（构造参数）+ `EUREKA_B4_STALE_MAX_S` 环境覆盖；取值依据 = `max(DEFAULT_STALE_MAX_S=60s, heartbeat_timeout_s × (max_restarts + 2))`——足以吸收完整的崩溃/重启检测预算，又能在约一分钟内暴露永久死亡。
- **陈旧判定**：`is_stale()` = 已发布 ∧ 子进程非存活 ∧ `now - last_hb_at >= stale_max_s`；`last_hb_at` 只在子进程**存活时**观察到心跳推进才刷新（保守：宁可早失败，不延长陈旧 q 服务）。
- **降级 / 升级（不得静默）**：
  - `is_ready()` → 陈旧即 `False`（决策侧走既有 fail-closed S0 闸门）；
  - `_ensure_readable()` → 陈旧即抛 `LearnerUnavailable`（读路径纵深防御，直接调用 `p()` 也拿不到冻结 q）；
  - `producer._f1_learner_available()` → 陈旧时**一次性**发 `f1_stale_q` 升级信号（含 `staleness_s / stale_max_s / health`）并强制 S0。
- 保持「短暂崩溃 → 回退最近已发布快照」的既有语义（未超界仍可服务），只有**超界**才升级。

### 1.3 证明（超界后不再用陈旧 q）
- `test_pair1_stale_q_not_served`（确定性时钟）：`now=5 < 10` → `is_stale=False / is_ready=True`（短暂回退可用）；`now=10.5 > 10` → `is_stale=True / is_ready=False`，且 `read_q()` 抛 `LearnerUnavailable`。**RED（强制）**：`_StaleButReady`（陈旧但仍 ready/可读）→ 检查器抛 `AssertionError`。
- `test_pair2_producer_stale_gate_and_signal`：陈旧 learner → 闸门 `False` + history 含且仅含一次 `f1_stale_q`；非陈旧 ready learner 仍 `True`。**RED**：忽略陈旧的 `_BuggyGateProducer` → 检查器抛 `AssertionError`。

---

## §2 H2（鲁棒）：坏快照无校验/隔离 → 就地修

### 2.1 现象（承 GN-004 §2-H2）
`_initial_snapshot` 无版本/schema/内容校验（原 `process_learner.py:116-128`）；合法 JSON 但结构错配的检查点被直接交给子进程，`policy.load` 在 `try` 之外（原 `learner_process.py:92-93`）⇒ 子进程加载即崩 → 重启循环（≤3 次，每次重读坏文件，不隔离）→ 最终 S0。结果安全但浪费 spawn、下次启动重复。

### 2.2 修法
- 新增 `cui/f1/concurrency/b4/snapshot_guard.py`：
  - `validate_snapshot()`：**版本**（`f1-policy-v2/` + 期望版本精确匹配）+ **schema**（`bucket_spec` + `estimator` 必需键/类型 + `bucket_counts` 映射）+ **内容哈希**（`_content_hash` = `sha256:` over canonical body）；
  - `write_checkpoint()`：原子写 + 内嵌内容哈希；`load_checkpoint()`：读 + 校验（坏即抛 `InvalidSnapshot`）；`quarantine_checkpoint()`：改名 `<path>.bad`（占位则加序号）。
- `process_learner._initial_snapshot()`：加载前校验；坏 → **隔离 `.bad`（原路径消失 ⇒ 不重试加载）** 并**回 S0 基线快照**（`self._snapshot`，即冷启动 S0 学习态），同时置 `checkpoint_quarantined` / `bad_path` / `reason`。
- `learner_process.run_learner()`：`policy.load` 移入 `try`，失败则冷启动全新 `F1PolicyV2()` + 计错（**纵深防御**，杜绝崩溃重启循环根本路径）。
- `producer._f1_learner_available()`：一次性发 `f1_b4_snapshot_quarantined`（含 reason/bad_path/fallback）——隔离**可观测、非静默**。

### 2.3 证明（坏快照被接受必抛 + 隔离不重试）
- `test_pair3_bad_version_rejected` / `test_pair4_bad_schema_rejected` / `test_pair5_content_hash_tamper_rejected`：坏版本 / 缺 estimator / 坏 bucket_counts / 篡改 body / 缺 hash → 均 `InvalidSnapshot`。**RED（强制）**：接受一切的 validator → 检查器抛 `AssertionError`。
- `test_pair6_roundtrip_and_quarantine`：合法检查点 `write→load` 往返成立；写坏后 `_initial_snapshot()` 将其改名为 `.bad`、原路径消失、第二次加载不再重读（回基线）。**RED**：不隔离的 loader → 检查器抛 `AssertionError`。
- `test_pair7_learner_survives_bad_checkpoint_no_loop`：预置坏检查点后真实 spawn → 被隔离、冷启动、`published=True`、`spawn_count==1`（**无重启循环**）。

---

## §3 lag：运行时采样断言（不只常量）

- `ProcessLearner.sample_publish_lag()`：真实时钟下测量「提交观测 → 快照版本推进」的耗时，换算为 `lag_cycles = elapsed / wake_interval`；超时抛 `TimeoutError`（不返空值/不冒充 PASS）。
- `test_pair8_runtime_lag_within_bound`：真实 B4 学习进程 `wake_interval=0.02`，实测 `lag_cycles ≤ MAX_LAG_WAKE_CYCLES + 2`（断言实际滞后，而非仅断言常量 `== 1`）。**RED**：人工 `lag_cycles=99` → 检查器抛 `AssertionError`。
- 诚实边界：容差 `+2` 覆盖调度/唤醒抖动；真实核步稀疏，该采样是压力上界而非真实节奏。

---

## §4 口径修正（逐条落文档）

1. **性能 p99 逐轮分布**（`MDLT_PERF_B4_W83.md` §0/§2/§3.1/§4.1/§4.4/§5）：显式写 `逐轮 [0.8433,1.3508,1.0000,1.0814,1.2158]；2/5 轮 >1.2×、最高 1.3508；中位 1.08、合并 1.11`——「≤1.2×」**仅中位/合并成立、非每轮成立**；不再只报中位 1.08×。
2. **红先证口径**（`GAP_CLOSURE_W84.md` §0/§3/§5）：把「11 红先证」改为「**11 个测试**；真正的 red-first 对 = **1 对**（`redfirst.json`）」。
3. **lag 运行时断言**（`CA_RT_B4_W82.md` §5-1）：补 `sample_publish_lag` 运行时采样 + `STALE_MAX`/`f1_stale_q` 指向本文件。

---

## §5 回归结果（本机直跑，非正式 adapter）

| 套件 | 结果 |
|---|---|
| `tests/test_f38b_w85_gn004_fix.py`（新增，8 测试 / 7 对红先证） | **8/8 OK**（含强制 RED：超界仍用 q、坏快照被接受） |
| pytest 相关 `w85 + w81 + w84` | **30 passed**（11.1s） |
| 通道 A L1（`w82_run_case --layer L1`） | **10 PASS / 0 / 0 / 0** |
| 通道 A L2（`w82_run_case --layer L2`） | **3 PASS / 0 / 0 / 0** |
| 红队 dev `rtv2_run_all`（24+2，含 **E2B/E3B**） | **26 PASS / 0 FAIL / 0 BLOCKED / 0 UNDECIDABLE**（8.6s） |

**语义不变量**：短暂崩溃回退最近快照（w81 Pair5a）、无快照 fail-closed S0（Pair5b）、torn 快照拒绝（Pair3）、S0 byte-for-byte（w84 回归）均保持；B4 学习进程 spawn / 重启 / 关闭未改。

---

## §6 三值状态 / 残余（不压扁、不宣称闭合）

- **已确认（model-conditional）**：H1 陈旧上界 + `f1_stale_q` + S0 降级（超界不再服务）；H2 版本/schema/哈希校验 + `.bad` 隔离 + 冷启动（无重启循环）；lag 运行时采样；三条口径修正落文档；回归 30 passed / L1 10 / L2 3 / 红队 26。
- **未闭合**：人类闭环 / 产品侧最终验收；`STALE_MAX` 默认值（60s）与滞后容差（+2 周期）为工程取值，真实长稳运行下的最优阈值未做长周期标定。
- **当前不可判定**：正式 adapter 复取证（本 W85 只做直跑回归；W82/W83 adapter 证据仍为正式源）；全 electron / Cherry 链路；跨多会话密度。
- **诚实边界**：① H2「回 S0」= 回 **S0 基线冷启动快照**（不是让决策侧 fail-closed 停机）；坏文件被隔离后学习者以冷 q 正常发布，故坏检查点不造成长期停机，也不误用坏数据。② 隔离事件在 producer history 可观测，非静默。③ 未重启/未 kill 共享核·桥；未杀非自身 PID；未起 electron/offset 实例。

---

## §7 文件清单 / task_id 台账

**新增**：
- `modules/模块14_崔判官系统/cui/f1/concurrency/b4/snapshot_guard.py`
- `modules/模块14_崔判官系统/tests/test_f38b_w85_gn004_fix.py`
- 本文件 + 证据 `test_reports/f38/f38b_w85_gn004fix/20261201T195444Z/`
- `.trae/documents/20261202_模块14_W85GN004修复.md`

**修改**：
- `cui/f1/concurrency/b4/process_learner.py`（STALE_MAX / is_stale / 校验+隔离 / sample_publish_lag / health）
- `cui/f1/concurrency/b4/learner_process.py`（容错加载 / 写 content hash）
- `cui/f1/concurrency/b4/__init__.py`（导出）
- `cui/producer.py`（`f1_stale_q` + 隔离登记 + 降级 S0）
- `E15/MDLT_PERF_B4_W83.md`、`E15/CA_RT_B4_W82.md`、`E15/GAP_CLOSURE_W84.md`（口径修正）

**未触碰**：`public/**`、`.eureka/**`、共享核/桥（只读）、任何他路实例。

| 角色 | subagent_type | actual_agent_id（逐字） | 交付物 | 状态 |
|---|---|---|---|---|
| 本会话（W85 中层） | —（内联执行，未起 subagent；H1/H2/lag 共享 `process_learner.py` + `producer.py` 单一写面，拆分会写冲突） | **当前不可判定**——本会话为被拉起方，未见自身 `task` 工具返回的 `ses_…`；由拉起方（主线程）捕获回填 | 本文件 + H1/H2/lag 代码 + 测试 + 证据 + 口径修正 | 不宣称闭合 |
| 下级 subagent | — | 未拉起（共享写面 + 资源门；被测 B4 学习进程属被测装置，非委派） | — | N/A |

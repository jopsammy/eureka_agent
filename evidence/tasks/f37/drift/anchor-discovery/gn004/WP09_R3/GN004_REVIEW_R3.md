# GN-004 独立审查（R3）· WP-09（pack depth O(1) 修复后重审）

> 角色：GN-004 独立审查（无知之幕）。只读产品/契约；只写 `test_reports/f37/drift/anchor-discovery/gn004/WP09_R3/**`。
> 日期：2026-11-16。
> 审查对象判定（AGENTS §6.1 O1 口径）：**审查对象 = WP-09 R3 的交付/证据/产品实现，不含 eureka spec 规划产物本身**；`.trae/specs/f37-anchor-discovery/{tasks.md,note.md,checklist.md}` 仅作基线读取 ⇒ **不加载** `G3-gn004-eurekaspec-review`。

## 【强制召回块 · 逐字保留并向下传递】
> 本节点在执行前必须显式加载/召回 `G0-zero-mask-meta-discipline-ritual`（别名 lelouch / Zero）：先过门（多来源/多文件/多模块、多个独立部分、自建产物结论、需要独立核对），按角色读 `references/`；中层不得亲自包揽全部业务攻坚，必须最大化有效委派；结论必须外置独立核对。**后续每一级委派都必须逐字携带本召回块并继续向下传递；未携带的委派无效；所有节点未召回 = 未执行。**

> 召回执行：本节点已加载 `G0-zero-mask-meta-discipline-ritual`（lelouch/Zero），过门命中「多来源 + 自建产物结论须外置核对」；本节点为**独立审查叶**（外置核验方本身），不向下派发业务攻坚，结论由本节点对原始实体复核承担。

---

## 1. 审查对象

- 阶段：f37-anchor-discovery · W3 · **WP-09 R3**（`_pack_chain_depth` O(chain) → O(1) 修复后的重审；GL-C 实现/测量/核验，GL-A 收口）。
- 判据：1e4 baseline + Δ100（100 change ingest + 1 checkpoint）× 6 轮 **median ≤ 50ms**（人类 2026-11-15 裁决：median 为门，max/p95 仅记录不作门）。
- 本轮对象：
  - 产品（只读）：`modules/模块14_崔判官系统/cui/root/tree.py`（O(1) memo）；`nodes.py`、`cbor.py`（只读对照）。
  - 证据：`impl/wp08/pack_depth/{fix,measure,verify}/**`；`landing/GL_A/WP09/**`（ledger / CLOSEOUT_FINAL / RESULTS_FINAL 等）。
  - 变更档：`.trae/documents/20261115_模块14_WP09_pack_chain_depth_O1.md`（新）+ `20261113_模块14_WP09_Delta100优化.md`（旧）。
  - 基线锚点：`.trae/specs/f37-anchor-discovery/{tasks.md,note.md,checklist.md}`。
  - 前序：`gn004/WP09/GN004_REVIEW.md`（R1）、`gn004/WP09_R2/GN004_REVIEW_R2.md`（R2，SB-B 来源）。

## 2. 读取实体（独立读取，非执行者摘要）

**文档/脚本（原文读；脚本注明范围）**
- `landing/GL_C/WP08/WP09_PACK_DEPTH_O1.md`（57 行）
- `impl/wp08/pack_depth/fix/LEAF_F_REPORT.md`（78 行）；`LEAF_F_SMOKE.py`（730 行：用例清单与关键断言抽查——`chain_growth` / `restart_and_compaction` / `encoding_stability` / `cross_cache_read` / `v3_fallback` / `o1_instrumentation` / `1e4_smoke` / `regression_tree` / `regression_f38`，9 case）
- `impl/wp08/pack_depth/measure/LEAF_M_REPORT.md`（143 行）；`measure_pack_depth.py`（全文）
- `impl/wp08/pack_depth/verify/VERIFY_WP09.md`（132 行）；`independent_pack_depth.py`（876 行，全文）
- `landing/GL_A/WP09/{CLOSEOUT_FINAL_20261115.md(81), RESULTS_FINAL_20261115.md(50), ledger.json(299)}`
- `.trae/documents/20261115_模块14_WP09_pack_chain_depth_O1.md`（54 行）
- `.trae/specs/f37-anchor-discovery/tasks.md`（238 行，全文）；`checklist.md`（**无 WP-09 行**：`WP-09/WP09` 命中 0；`Δ100` 仅命中 L217 G-5/WP-03；`50ms` 仅命中 L45 C-AD-14）；`note.md`（R3 相关段 L327–329）
- `gn004/WP09_R2/GN004_REVIEW_R2.md`（182 行，全文）

**运行信号（逐条读原文 JSON/log，并独立复算中位）**
- `measure/evidence_f40/{PACK_DEFAULT,V3_CONTROL,CACHE_OFF_RED}/01_measure_pack_depth.py/{stdout.log,summary.json,result.json,time_wall.json,preflight.json,orphans.json}`（F40 九件套）
- `verify/evidence/{median_PACK_DEFAULT_17956.json, o1_PACK_DEFAULT_30256.json, correctness_PACK_DEFAULT_30148.json, correctness_PACK_DEFAULT_12184.json(stale)}`
- `verify/evidence_f40/{wp09_median_default_r3, wp09_v3_control_r1, wp09_cache_off_red_r2, wp09_correctness_r3}/**`（九件套 + raw）
- `verify/independent_result.json`（全文读取，含 code_facts / o1 / median / v3 / cache_off / correctness / dt / residuals）
- 代码行：`tree.py:{126–180, 223–228, 295–317, 445–461, 466–499, 501–560, 594–610, 612–666, 693–725, 1925–1978}`；`nodes.py`/`cbor.py` grep + mtime/size

**文件时间线（取证）**
- 产品 `tree.py`：mtime **2026-11-16 09:48:28**，133 748 B；`nodes.py` 2026-11-15 22:11:50；`cbor.py` 2026-11-14 05:17:16（未改）。
- 证据：measure 2026-11-16 **01:56Z（≈09:56 本地）**；verify median 02:14Z；correctness 02:15Z；均**晚于** tree.py mtime ⇒ 证据对应当前文件（非 R2 时的 08:34 版本）。
- `git status`：模块14 全树未跟踪、`git ls-files` 0 行（与 ledger OB-6 一致）——无机械 diff baseline。

## 3. 核心证据（每项标注条件编号）

### 3.1 O(1) 机制：代码事实与编码面隔离（HC-1 / EC-3）
- `_pack_depth_cache_enabled()`：`CUI_TREE_PACK_DEPTH_CACHE` 缺省/空 = on；`{"0","legacy","false","off","no"}` = 旧 O(chain)，且关闭态**不读不写** memo（`tree.py:159–180`）。
- `self._pack_depths: OrderedDict[str,int]` per-instance，LRU cap 8192（`tree.py:316`；`_remember_pack_depth` move_to_end + popitem(last=False)，`501–510`）。
- 填充点：`_write_pack`（prev_depth+1，`486–499`）、`_rebuild_pack`（prev-less → 1，`594–610`）、`_load_pack`（递归后 depth(prev)+1，`693–725`）。
- `_pack_chain_depth`：memo 命中 O(1)；未命中冷走一次并回填整链（`512–555`）；checkpoint 闸门 `_pack_chain_depth(old_head)+1 > _pack_max_chain()`（`1954`）。
- **编码面零改动**：`_encode_pack_bytes` 只写 `prev` + 节点 oid→bytes（`466–484`），无 depth 字段；`nodes.py` 的 `_K_DEPTH` 是 HAMT 节点 depth（与 pack 链深度无关）；`cbor.py` 未改。⇒ 缓存只活在内存查询路径，不进入 pack 字节 / root hash。
- 复核点（非阻断）：冷走仅 `except CuiError`（`546–547`），其它异常（如 CAS/解码异常面）会外抛；与旧逻辑同构、非本轮新引入，但 R3 correctness 未覆盖 missing/corrupt pack 冷走（见 O-10）。

### 3.2 判据复核：当前代码 1e4 pack 5/5 ≤50（HC-1 / EC-3）
以原始 JSON 逐样本复算 median（本审独立复算，非引用报告）：

| # | 来源 | 6 样本（ms，按轮序） | 重算 median | 报告值 | >50 样本 | 余量 |
|---|---|---|---:|---:|---:|---:|
| 1 | verify `evidence/median_PACK_DEFAULT_17956.json` | 73.9995 / 43.5384 / 36.0544 / 38.8895 / 39.0093 / 36.9197 | **38.9494** | 38.9494 ✅ | 1/6（r0 暖机） | 11.05 |
| 2 | verify `wp09_median_default_r3` rep0 | 83.8014 / 39.6302 / 49.9596 / 40.6903 / 37.6717 / 46.5944 | **43.6424**（报告 43.6423） | 43.6423 ✅ | 1/6（r0 暖机） | 6.36 |
| 3 | 同上 rep1 | 80.5382 / 42.5817 / 47.3086 / 42.5323 / 44.428 / 40.4005 | **43.5048** | 43.5048 ✅ | 1/6（r0 暖机） | 6.50 |
| 4 | 同上 rep2 | 73.2459 / 55.7163 / 40.2864 / 42.4241 / 40.3973 / 38.7155 | **41.4107** | 41.4107 ✅ | 2/6（r0 + 55.72） | 8.59 |
| 5 | measure `evidence_f40/PACK_DEFAULT/.../stdout.log`（通道 A / 冻结 benchmark） | 54.0525 / 44.3760 / 44.9847 / 45.1484 / **623.6655** / 60.9331 | **49.6005** | 49.6005 ✅ | 3/6（r0、r4 尖峰、r5） | **0.40** |

- **5/5 全部 median ≤50**（最差 49.6005）；F40 通道 A `PASS`、`machinery_ok=true`、`checks.f_median_le_50ms=true`；独立 harness `all_machinery_ok=true`。
- **O(1) 计数（器械活性已证）**：cache on 每 checkpoint `depth_calls=2`、`get_in_depth=0`、`cbor_in_depth=0`；200 次探针 0 次回源（0.000438s）。cache off 同实例 200 次 → **1000 次 cbor / 1000 次 get**（6.322382s）。⇒ 0 是真 0（counter 非恒零，D-T1 成立）。
- **正确性**：4/4 `all_ok=true`（on/off/CAS oracle 逐值相等、restart、proof、compaction 3→1、v3 fallback、`encoding_sequence_equal` 逐项相同）。见 `correctness_PACK_DEFAULT_30148.json` + `wp09_correctness_r3/raw/{22720,2568,4716}.json`。
- **红先证**：cache off median **75.2507 / 73.4947**（独立）｜**87.5037**（通道 A），均 >50，逐轮 `cbor_in_depth=1..6` 随链深增长；V3 `CUI_TREE_NODE_PACK=0` median **56.925**（独立）｜**71.0707**（通道 A），`depth_calls=0`（不经过本缓存）。
- **F40 六值**：独立 6 跑 `PASS=6 / 其余 0`（另有 1 次参数门 `BLOCKED(approval_required)`，**未 spawn**，属过程记录）；通道 A 3 跑 `PASS=1`（PACK_DEFAULT）+ `FAIL=2`（V3/CACHE_OFF 为 probe RED 退出码 1，非适配器故障；`wall_violation=false`、`orphans=[]`）。

### 3.3 SB-B 判定：**已消解**（EC-3 / HC-1）
- R2 的 SB-B 事实基础：`target_met_1e4=true / PASS_USER_MEDIAN_LE_50` 声明 vs **交付态代码实测 73.94 / 76.19（6/6 >50）** ⇒ 判据级矛盾。
- R3 事实：在同一判据、同一 1e4/Δ100/6 轮口径下，**当前代码 5/5 median ≤50**（4 次独立 38.95–43.64 + 1 次冻结 benchmark 49.60），原始 JSON 可复算。
- ⇒ **"测试输出与 PASS 声明矛盾"不再成立，SB-B 消解**。SB-A（方向漂移）未触发（pack on / median 门 / retention 归 WP-08 均与裁决一致，文档一致"不宣称闭合"）；SB-C（批量模板化）未触发。
- 边界：SB-B 消解**不等于**任务闭合——见 §4/§6（台账/checklist/ledger 缺口 + 人类 [V]）。

### 3.4 R2 必改项逐项核实（HC-3 / EC-3 / P4）
| R2 项 | 本轮实际 | 判定 |
|---|---|---|
| 1 重测（冻结交付态代码） | 当前 tree.py（09:48）上 5/5 median ≤50；证据齐 | **已做** |
| 2 性能修复（消 O(chain) 热路径） | LRU depth memo；O(1) 计数 0 回源；cache-off 红先证 | **已做** |
| 3 OB-4 `tasks.md §3.2` 台账回填 | **未做**：`tasks.md:204` 仍 `待回填（启动后）` / `未开始`，同文件 `:64` 已写"O(1) 修复完成…GN-004 R3 待审" | **未闭合** |
| 4 披露修正（`samples_over_50_run_A` 3/6） | **未做**：`ledger:51` 仍 `2/6 (59.91, 52.81)` | **未闭合** |
| 5 残差同步（retention 已交付 / E-226 已修） | **未做**：`ledger.residuals`、`RESULTS_FINAL:38–40` 仍写"retention/compaction 后续""sqlite GC blob hash pre-existing" | **未闭合** |
| 6 `checklist.md` 补 WP-09 行 | **未做**：checklist 无 WP-09 行（`WP-09/WP09` 0 命中；`Δ100` 仅 G-5/WP-03；`50ms` 仅 C-AD-14） | **未闭合（P4 结构缺口）** |
| 7 变更档同步 | 新档 `20261115_…O1.md` status=已完成；**旧档 `20261113_…Delta100优化.md` status 仍 `修复中`** | **部分/未收敛** |
| 8 SB-B 送人类 | 未见 question 回执/裁决记录 | **当前不可判定** |

### 3.5 工程合理性 / 证据完整性发现（P3 / EC-2 / SC-2）
1. **"compaction 537ms" 归因未被器械证明**：冻结 probe 的 `rounds_detail` 不记录 `rebuild_calls` / `chain_depth`（`measure/.../stdout.log` 可证），而默认 `_DEFAULT_PACK_MAX_CHAIN=8`、baseline 仅 1 个 prev-less pack（`tree.py:1668`；独立 o1 `baseline write_pack_calls=1`）⇒ 6 轮内**不应**触发 compaction（独立 o1 在 round7 才 compaction=801ms）。537ms 更可能是 **fsync/IO 尖峰或继承的 `CUI_TREE_PACK_MAX_CHAIN<8` 下的 compaction**。报告把它写成"属 compaction O(n)"属**未证因果**。
2. **measure 子进程 env 未记录/未归一**：F40 适配器 `env = dict(os.environ)` 透传（`test_entry_adapter.py:535`），wrapper 只 pop `NODE_PACK`/`PACK_DEPTH_CACHE`，**不 pop `CUI_TREE_PACK_MAX_CHAIN` / `CUI_TREE_PACK_COMPACT`**；`cmd.json.env_whitelist` 只记 `TEST_WALL_PROGRESS_FILE`。⇒ 通道 A 的 49.60 可能运行在**与独立 harness（显式 pop→默认 8）不同**的 retention 条件下；"5/5" 混合了两种潜在条件（均为 ≤50，但可比性/归因不可复现）。
3. **50ms 门对 compaction 盲**：默认 max_chain=8 时，每 8 个 checkpoint 有 1 轮 O(n) compaction（o1 实测 801ms；LEAF_F 1e4 冒烟 585ms）。median-of-6 不覆盖该轮。retention 已裁归 WP-08 ⇒ 非 WP-09 阻断，但人类 [V] 应知悉"50ms 门不覆盖 compaction 轮"（16× 级尖峰）。
4. **V3 对照与 ledger 旧值不一致**：ledger `delta100_f_v3_fallback_ms=46.59 / PASS_FALLBACK_FUNCTIONAL`；R3 V3 = 56.925（独立）/71.0707（通道 A）>50。V3 不经本缓存（`depth_calls=0`），差异更可能来自代码状态/机器负载；需归因后再引用 46.59。
5. **回归仅二手**：f38 103/37 与 crash 1000/1000 在 R3 **未独立重跑**（`VERIFY_WP09.md §7` 明确"未重跑"、`independent_result.regression.rerun_by_this_leaf=false`）；correctness 4/4 覆盖 root/verify/proof/restart/compaction/v3/encoding，但不等价于 f38/crash。
6. **heavy lock 一致性**：measure 3 跑经 `heavy_case_lock.py`（owner GL-C-WP09-MEASURE）；verify 6 跑未见锁包装（cmd 直接 adapter）。若确认无并发重活可接受，但 W3 恢复纪律要求 WP-09 1e4 重活串行，建议统一或登记。

### 3.6 三值状态（逐检查点）
| 检查点 | 三值 | 依据 |
|---|---|---|
| O(1) memo 机制（LRU/填充点/开关） | **已闭合** | 代码事实 + `o1` 计数（on 0 / off 1000） |
| 深度正确性（on/off/oracle/restart/compaction/v3） | **已闭合** | correctness 4/4 `all_ok=true` |
| root/编码/hash 不变 | **已闭合** | `encoding_sequence_equal=true`（4/4）+ `_encode_pack_bytes` 无 depth |
| 当前代码 1e4 pack median ≤50 | **已闭合** | 5/5（38.95/41.41/43.50/43.64/49.60）；原始 JSON 复算 |
| cache-off 红先证 | **已闭合** | 73.49–87.50 >50；`cbor_in_depth` 随链深增长 |
| V3（pack off）≤50 / scope | **未闭合** | 56.9–71.1 >50；是否纳入 50ms 预算未裁 |
| compaction 延迟 / 门覆盖 | **未闭合（归 WP-08）** | o1 801ms；measure 537ms 归因未证；median 门不覆盖 |
| f38 / crash 回归（R3 独立） | **当前不可判定** | 未重跑（仅引修复叶/历史轮） |
| `tasks.md §3.2` WP-09 台账 | **未闭合** | `:204` 未开始/待回填 |
| `checklist.md` WP-09 闭合信号行 | **未闭合（P4）** | 无 WP-09 行（`WP-09` 0 命中；`Δ100`/`50ms` 仅命中他 WP） |
| ledger 数字 provenance / 披露修正 | **未闭合** | 仍 2/6；final 数字指 pre-O(1) 代码 |
| 人类 [V] | **未闭合** | 未给 |
| `can_close_wp09` | **false（正确）** | ledger:12 |

### 3.7 假闭合判定
- **任务级假闭合：否**。全部收口文档明确"不是已闭合"、`can_close_wp09=false`；R3 文档把 V3/cache-off/compaction/1e5 均如实列为红或残差，未把 `BLOCKED`/`RED` 写成 PASS。
- **判据级矛盾（R2 SB-B）：已消解**（§3.3）。
- **证据面结构缺口：是**（checklist 无 WP-09 行、台账未回填、ledger 披露/残差未同步）⇒ 属"未闭合项"，不属"假闭合"。

## 4. 结论等级

**警示放行（CAUTION-PASS）**。
- **无 HARD 红线**（未确认假闭合；未绕过预定义判据；判据在 `tasks.md` WP-09 行/§2.3 与冻结 benchmark（`common.DELTA_DEADLINE_MS=50`、`ROUNDS=6`）有定义并被实测；`spec.md` 未单列该性能判据，属锚点分布问题，非绕过）。
- **SOFT_BLOCK：SB-B 已消解**；SB-A / SB-C 未触发。
- **对"产品判据"**：当前代码 1e4 pack median **5/5 ≤50**（最差 49.60），O(1) 机制与编码不变性成立 ⇒ **判据通过**（余量与稳定性见 O-1）。
- **对"WP-09 闭合 / 交人类 [V]"**：**不得宣称闭合**；`can_close_wp09` **保持 false**。闭合前置 = O-6（台账/checklist/ledger/旧档）+ O-2（V3 scope）+ 人类 [V]；O-4（compaction 门覆盖）应随 [V] 一并知悉。

## 5. 未独立验证项（不得伪装已证伪）
1. **人类裁决原话**（median 为门 / pack on / retention 归 WP-08 / 不跑 1e6）：仅 `note.md`/`tasks.md`/`ledger` 记录，无 question 回执可核。
2. **f38 103/37、crash 1000/1000、redteam 14/45、canonical parity**：R3 未重跑，采信修复叶/历史轮记录。
3. **537ms 归因**与**measure 运行 env**（是否继承 `CUI_TREE_PACK_MAX_CHAIN`）：probe 未记录、env 未全量落盘 ⇒ 不可判定。
4. **1e5 Δ 61.28ms**：历史数字，R3 未复跑（按裁决为非目标）。
5. **R2 SB-B 是否已送达人类并获裁**：未见回执。
6. **"仅改 memo、未动其它代码"**：模块14 无 git baseline，无法 diff；以行号吻合、行为等价、编码序列相等间接支持。
7. **本审未新增 F40 跑**：判据复核基于原始证据 JSON 独立复算 + 代码只读事实（不重跑 1e4，避免与其它支线重活并发）。

## 6. 后续动作

1. **〔可登记〕** 产品判据：当前代码 1e4 pack median 5/5 ≤50，最差 49.60（余量 0.40ms）；**不得写成"稳定/有余量"**。
2. **〔闭合前置·必改〕**：
   - `tasks.md §3.2` 回填 WP-09 行（逐字 `actual_agent_id`：L1/L2/L3/L4 V3/L4 PACK/L4 PACK FINAL/GL-A + R3 叶 Leaf-F/Leaf-M/Leaf-V2 由**各自拉起方**捕获的 `task_id`；状态改"未闭合（待人类 [V]）/ 已交付证据"）。
   - `ledger.json`：`samples_over_50_run_A` 改 **3/6 (59.9064, 52.8073, 50.3669)**；`residuals` 同步"retention 已交付（默认 max_chain=8）/ E-226 已修"；`numbers_provenance` 增指 R3 证据（`impl/wp08/pack_depth/**`）或标注 code-state。
   - `checklist.md` 增 WP-09 行（判据 = 1e4 Δ100 6 轮中位 ≤50；独立证据 = `verify/**` + R3 原始 JSON；复算命令）。
   - 旧档 `20261113_…Delta100优化.md` status 收敛（以 20261115 O1 档为准，旧档标注 superseded）。
3. **〔人类裁决·选择题〕** V3（pack off 56.9–71.1 >50）是否纳入 50ms 预算？选项：(A) 不纳入，v3 仅功能回退（当前默认 pack on）；(B) 纳入并要求 WP-08/后续修；(C) 重标定 v3 门槛。
4. **〔人类知悉〕** compaction 轮（每 8 checkpoint 约 0.5–1.7s）不在 median 门内；retention 归 WP-08，但影响 WP-09 目标的"最坏轮"语义。
5. **〔器械〕** 冻结 probe 增 `rebuild_calls`/`chain_depth` 或 wrapper 记录/归一 `CUI_TREE_PACK_MAX_CHAIN`/`CUI_TREE_PACK_COMPACT`；F40 汇总区分 `RED_MEASURED`（probe 判据红）与 `FAIL`（器械失败）。
6. **〔建议〕** f38/crash 由独立叶重跑一次（或人类显式接受二手证据）。
7. **〔送达〕** 本 R3 结论（CAUTION-PASS + SB-B 消解 + can_close=false）须由主线程经 `question`/notify 送达人类，供 [V]。

## 7. 写面自证 / task_id
- 本节点**只写**：`test_reports/f37/drift/anchor-discovery/gn004/WP09_R3/{GN004_REVIEW_R3.md, MEASUREMENTS_R3.json}`。
- 未写：`cui/**`（只读）、`public/**`、`tests/**`、`.trae/specs/**`、`.trae/documents/**`、`landing/**`、`current-note.md`、`.eureka/**`、`.anchors/**`、cherry。
- **本节点 `task_id`**：由**拉起方**从 `task` 工具返回结果逐字捕获（本节点不自报 ID、不自填 `subagent_type`；按 `rules-7-a §二/§四`，subagent 自述身份为无效来源）。

---

### 证据一跳
- R3 代码事实：`modules/模块14_崔判官系统/cui/root/tree.py:{126–180,316,466–499,501–560,594–610,693–725,1954}`
- 通道 A：`impl/wp08/pack_depth/measure/evidence_f40/PACK_DEFAULT/**`（median 49.6005 / F40 PASS）
- 独立：`impl/wp08/pack_depth/verify/evidence_f40/wp09_median_default_r3/**`（43.6423/43.5048/41.4107）+ `verify/evidence/median_PACK_DEFAULT_17956.json`（38.9494）
- 正确性 / O(1)：`verify/evidence/{o1_PACK_DEFAULT_30256.json, correctness_PACK_DEFAULT_30148.json}` + `wp09_correctness_r3/raw/**`
- 红先证：`measure/evidence_f40/{V3_CONTROL,CACHE_OFF_RED}/**`；`verify/evidence_f40/{wp09_v3_control_r1,wp09_cache_off_red_r2}/raw/**`
- 台账缺口：`.trae/specs/f37-anchor-discovery/tasks.md:64` vs `:204`；`checklist.md`（无 WP-09 行）；`landing/GL_A/WP09/ledger.json:51,256–261`

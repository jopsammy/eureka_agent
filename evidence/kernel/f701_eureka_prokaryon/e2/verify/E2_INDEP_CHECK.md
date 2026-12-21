# E2 独立盲核（E2-INDEP）

> **角色**：E2-INDEP（独立盲核，叶，只读）。**未采信作者结论、未运行 `E2_prereg_selfcheck.py`、未开 live/联网/拉实例**。
> **核对对象**：`e2/prereg/E2_prereg.json`、`e2/E2_BENCHMARK_DESIGN.md`、`e2/prereg/E2_prereg.md`、`.eureka/.anchors/specs/F701_eureka-prokaryon/spec.md`、`test_reports/_harness/README.md`、`run_e1/verdict.json`、`run_e1/threshold_manifest.json`。
> **判据来源**：`spec.md §4.1`（15 字段）与 `§4.2`（manifest/时序门）、`test_reports/_harness/README.md §2`（审批门）、`run_e1/verdict.json`（事实回链）。

---

## ① 逐项检查表

### C1 · `spec §4.1` 15 字段全部存在且非空（逐字段列名）

| # | 字段 | 结论 | 证据（file:line） | 一句话理由 |
|---|---|---|---|---|
| 1 | `exp_id` / `round` | PASS | `E2_prereg.json:6-7` | `E2` / `2`，非空。 |
| 2 | `hypothesis` | PASS | `E2_prereg.json:8` | 可证伪单句（方向+指标+模型）。 |
| 3 | `baseline` | PASS | `E2_prereg.json:9-50` | pristine 二进制/隔离/运行参数/provenance 齐全。 |
| 4 | `treatment` | PASS | `E2_prereg.json:69-101` | 两变体 `fixed`/`adaptive` + 架构/契约齐全。 |
| 5 | `load` | PASS | `E2_prereg.json:102-196` | N_sweep/W_ms/注入脚本/窗口/独占齐全。 |
| 6 | `metrics` | PASS | `E2_prereg.json:214-275` | 9 指标 + 按 workload 分表齐。 |
| 7 | `thresholds` | PASS | `E2_prereg.json:276` | 字面 `"UNMEASURED"`，非空。 |
| 8 | `samples` | PASS | `E2_prereg.json:337-375` | n_min/reps/统计口径齐。 |
| 9 | `time_wall` | PASS | `E2_prereg.json:376-405` | 120/300/30/30 + overrun 齐。 |
| 10 | `evidence` | PASS | `E2_prereg.json:406-445` | 根目录 + 九件 + 六值 + 适配器齐。 |
| 11 | `red_first` | PASS | `E2_prereg.json:446-623` | 16 键逐条 RED/GREEN 齐。 |
| 12 | `go_no_go` | PASS | `E2_prereg.json:668-704` | 判定式 + G1–G5 + unlock 齐。 |
| 13 | `stop_conditions` | PASS | `E2_prereg.json:705-730` | stall/resource/redline/no_progress/aep/overrun 齐。 |
| 14 | `independence` | PASS | `E2_prereg.json:731-753` | implementers/analysis/gm/verdict owner 分离声明齐。 |
| 15 | `non_goals` | PASS | `E2_prereg.json:754-762` | 7 条，非空。 |

**C1 结论：PASS（15/15）。** 注：`baseline.binary_sha256`（:16）与 `treatment.build_fingerprint`（:70）为 `null` 但均带 `TO_BE_MEASURED_AT_PREFLIGHT` 状态与记录规则，属预注册阶段合法未知，非"空字段"。

### C2–C14

| # | 检查项 | 结论 | 证据（file:line / JSON 指针） | 一句话理由 |
|---|---|---|---|---|
| C2 | `thresholds` 字面 `UNMEASURED` 且无数字；`*threshold*` 键下无数字 | PASS | `E2_prereg.json:276`；`threshold_source_plan:277-336`；`E2_BENCHMARK_DESIGN.md:165` | `thresholds="UNMEASURED"`；派生规则全为字符串（`one/two/three_sigma/half/floor`），`*threshold*` 下无任何数值型值。 |
| C3 | baseline = pristine opencode 1.19.0 预编译二进制；sha256 须早于 baseline.start；dev 树 `excluded_from_ab=true` | PASS | `E2_prereg.json:11-19`（`npm-global-prebuilt-binary`、`must_be_recorded_before:"baseline.start"`）；`:41-49`（`excluded_from_ab:true`）；`E2_BENCHMARK_DESIGN.md:214-219` | 三项条款逐条命中；dirty dev 树仅 provenance。 |
| C4 | `N_sweep`/`N_declared` 一致；N=20 解锁门；N=50/100 墙+审批与 README §2 一致 | PASS | `E2_prereg.json:133-140`（`[1,10,20,50,100]`/`100`）；`:141-150`；`:382-405`；`README.md:58-62`；`E2_BENCHMARK_DESIGN.md:236-244` | `N_declared=max`；480s/900s 均 >300s 且要求 `--human-approved --approval-ref`，与 README >300s 规则一致。 |
| C5 | completion 口径统一：每会话至多一次；incomplete 出分子入分母/错误率；两臂同规则 | PASS | `E2_prereg.json:153-172`（`per_session_cap:1`、`incomplete_excluded_from_numerator`、`incomplete_reported_in_denominator`、`incomplete_reported_in_error_rate`、`observed_rule_must_match_across_arms:true`）；`E2_BENCHMARK_DESIGN.md:82-102` | 四项声明齐；臂间只允许 `reached_terminal` 观测实现不同并被显式披露。 |
| C6 | M4 等分母（两臂 `total_sessions` 相同 + `seed_per_shard` 相同）；不得只报 ratio | PASS | `E2_prereg.json:197-213`（`total_sessions_equal:true`、`seed_per_shard:2`、`report_affected_count_not_only_ratio:true`、`BLOCKED(seed_mismatch)`）；`E2_BENCHMARK_DESIGN.md:188-193` | 等分母与 affected 计数报告均已声明（分母具体值见必须修正 M1）。 |
| C7 | 两 workload（W1 fake / W2 real `deepseek-flash`）；禁拼接、分表；M3/M4 仅 W1，W2 标 `[UNMEASURED]` | PASS | `E2_prereg.json:103-131`、`:185`（`merge_across_workloads_allowed:false`）、`:225-274`（`unmeasured_declared`）；`E2_BENCHMARK_DESIGN.md:62-80,146-159` | W1 fake / W2 real 明确；W2 的 M3/M4 显式 `[UNMEASURED]`，无合成倍数。 |
| C8 | H1–H4 四要素齐（方向+门槛规则+falsifier+边界）；falsifier 可一次观测杀死 | PASS | `E2_BENCHMARK_DESIGN.md:167-172`（H1）、`174-179`（H2）、`181-186`（H3）、`188-193`（H4）、`195-202`（一览） | 每 H 均含方向/门槛规则/falsifier/边界；falsifier 为单项可观测不等式或布尔。 |
| C9 | 统计：≥3 rep/臂/N（N=100 允许 2 并披露）；bootstrap 10k+固定 seed；效应量；配对检验；Holm = 4 指标×workload | PASS | `E2_prereg.json:342-344`（`reps_per_arm_per_N_min:3`、`reps_N100:2`、`reps_disclosure_required:true`）、`:349-354`（10000/seed 20261111）、`:355-362`、`:364-373`（`holm`/`4_metrics_x_workload`/8→6） | 四项统计要求逐条命中。 |
| C10 | 时序门含 G1 = prereg.mtime < baseline.start；完整链；verdict 须校验 G1 | PASS | `E2_prereg.json:671-678`（G1–G5、`g1_required_in_verdict:true`）；`E2_BENCHMARK_DESIGN.md:274-289` | G1 在门表中且要求 verdict `gates.G1.pass=true`；链 baseline→manifest→fixed→manifest_secondary→adaptive 完整（id 命名见必须修正 M5）。 |
| C11 | `red_first` 恰好 16 键（9 指标 + `M1_additional` + `AEP-1..5` + `honesty`），每键 RED 期望 `AssertionError` | PASS | `E2_prereg.json:447,458,469,480,491,502,513,524,535,546,557,568,579,590,601,612` | 连数 16 键；9 指标 + `M1_additional` + `AEP-1..5` + `honesty` 组合精确；16 处 `red_expect` 均为 `"AssertionError"`。 |
| C12 | 事实可回链：设计文档 E1 关键数字与 `run_e1/verdict.json` 一致 | PASS | 设计 `E2_BENCHMARK_DESIGN.md:36-42` ↔ `verdict.json:211,217`（M1 388.0/18.0）、`:250,259,273`（M2 1.4/[31.4,30.2]→30.8/22×）、`:314-316,321-323`（M3 2.730/0.558/0.058；门 8.077/1.19/1.0）、`:355`（M4 0.5）、`:633-634`（161/161） | 抽查全部命中，无两处冲突值。 |
| C13 | 禁止项：越界宣称不得作结论；无跨 workload 合成倍数 | PASS | `E2_BENCHMARK_DESIGN.md:20-26,344-357`；`E2_prereg.json:754-762`（末条"不宣称可替代旧核 / FULL 就绪 / 世界级"）、`:185,274` | 三项越界宣称均列为"不可宣称项"而非结论；跨 workload 合成被明令禁止。 |
| C14 | 诚实性：`[UNMEASURED]` 未被写成已测；未宣称本轮跑过 live | PASS | `E2_BENCHMARK_DESIGN.md:3,9,146`；`E2_prereg.json:16-17,70-71,270-273` | 全文声明"本轮只设计与预注册，不开跑"；无任何 E2 live/实例/API 声称；W2 的 M3/M4 保持 `[UNMEASURED]`。 |

**C1–C14 结论：14/14 PASS；C1 内部字段矩阵 15/15 PASS。**

---

## ② 必须修正清单（非阻断；按严重度）

1. **（中）M4 分母 `N_m4` 未定义** — `E2_prereg.json:204` `m4.total_sessions_rule` 引用 `N_m4`，但全文无 `N_m4` 字段（grep 仅此一处）。等分母只能靠 `total_sessions_equal` 断言，无法从预注册机械推出分母值。建议补 `N_m4`（两臂同值）或给出 `total_sessions = f(N_m4, seed_per_shard)` 的显式公式。
2. **（中）baseline 指纹字段与 `spec §4.2` 断言不咬合** — `E2_prereg.json:9-20` 用 `pristine_binary.binary_sha256` 取代 `commit_or_tree_fingerprint`；而 `spec.md §4.2:153` 断言 `manifest.source_fingerprint == prereg.baseline.commit_or_tree_fingerprint`。该断言在新 baseline schema 下无对应字段。建议加显式 alias/映射字段，或登记为对 spec 的受控偏离（s 流程），否则 verdict 侧指纹核对会落空。
3. **（中）`incomplete` 定义跨文档不一致** — `E2_prereg.json:168` 定义为"`rounds_used > completion_rounds` 仍未达完成态"，而 `E2_BENCHMARK_DESIGN.md:93` 定义为 `incomplete := N − completed − aborted − failed`。同一会话若"已 aborted 且 rounds>24"会被两处分别归类，导致错误率分子口径歧义。建议统一为互斥四分类（completed / aborted / failed / incomplete）。
4. **（低）阈值派生规则的符号常量未定义数值** — `E2_prereg.json:291-295` 用 `one/two/three_sigma/half/floor/floor_min/mb_floor/z` 等词形常量，未在任何位置给出其数值或权威引用；设计侧 (`E2_BENCHMARK_DESIGN.md:170,177,184`) 才出现 0.05/0.10/1.0。建议在 prereg 增加"常量来源"附录或逐条标注"见 E1 manifest R1–R4"，使派生规则自足可复算（同时保持 `thresholds` 无数字）。
5. **（低）时序门 id 命名不一致** — `E2_BENCHMARK_DESIGN.md:282-283` 用 `manifest_secondary`，而 `E2_prereg.json:675`（G4）与 `spec.md §4.2:191` 用 `manifest_secondary_aep`。建议统一为 `manifest_secondary_aep`，避免机判门名对不上。
6. **（低）自检反事实变异数不一致** — `E2_BENCHMARK_DESIGN.md:371` 写"至少 16 个变异"，`E2_prereg.md:102` 写"施加 20 个反事实变异"。建议二选一并统一（仅文档口径，不影响判据）。

> 说明：以上 6 项均不影响 C1–C14 的判据满足性，但建议在设计定稿/GN-004 前修正，尤其第 1–3 项影响机判可复算性。

---

## ③ 核对边界声明

- 未运行 `E2_prereg_selfcheck.py`，未采信其输出（盲核要求）；未开 live、未联网、未拉实例。
- 仅读上述 7 份文件；未修改 prereg / 设计文档 / 任何既有证据。
- `run_e1/threshold_manifest.json` 仅用于核对设计与 verdict 的数值一致性；未作判定来源。

INDEP=PASS | checks=14/14

---

## 复核（第二轮）

> 仅核对首轮 6 条「必须修正」是否真修好 + 是否引入回归。**未运行 `E2_prereg_selfcheck.py`**（仅以 AST 读取脚本的 `MUTATIONS` 长度，未执行）；未采信作者自述，仅看文件内容。

### 6 条逐条结论

| # | 复核项 | 结论 | 证据（文件:行） | 说明 |
|---|---|---|---|---|
| 1 | `m4.N_m4` 定义 + rule 引用 + 机械推导 | **FIXED** | `E2_prereg.json:206`（`"N_m4": 4`，int>0）、`:209`（rule 同时含 `N_m4` 与 `seed_per_shard`） | 两臂 `total_sessions = N_m4 = 4`，等分母可机械推出。残余（低）：括注「2 shard × 2 seed」隐含 M4 处理池=2 分片，m4 段未显式钉死分片数。 |
| 2 | baseline 指纹别名 + status/note + `spec §4.2` 断言不落空 | **FIXED** | `E2_prereg.json:11-13`（key + `ALIAS_OF_...` + `fingerprint_alias_note`）、`E2_BENCHMARK_DESIGN.md:236`（受控偏离显式登记） | 字段已存在且将取 `binary_sha256` 同值；`source_fingerprint == commit_or_tree_fingerprint` 可满足，偏离已登记。 |
| 3 | completion 四类互斥 + `incomplete` 一致 | **FIXED** | `E2_prereg.json:171-172`（`incomplete_rule` + `partition_rule` 含 `N == completed + aborted + failed + incomplete`、四类互斥）、`E2_BENCHMARK_DESIGN.md:93-94,101` | 双归类已消除；设计残余式 `incomplete := N−completed−aborted−failed` 与 partition 一致。残余（低）：`aborted`/`failed` 的判定来源未在 prereg 显式定义。 |
| 4 | 派生常量权威引用 | **FIXED** | `E2_prereg.json:284`（`derivation_constants_ref`）+ `E2_BENCHMARK_DESIGN.md:206-219`（8 项常量表） | 引用与常量表齐备。残余（低）：`derivation_rules` 正文仍用泛称 `floor/floor_min/two/three_sigma`，未改用常量名，`floor` 同时对应 `floor_m1`/`floor_m2`，映射有歧义。 |
| 5 | 门名统一 `manifest_secondary_aep` | **FIXED** | `E2_BENCHMARK_DESIGN.md:300-301`（G4/G5）、`E2_prereg.json:681-682` | 设计侧已无裸 `manifest_secondary`。 |
| 6 | 反事实变异数口径统一 | **PARTIAL** | 设计 `E2_BENCHMARK_DESIGN.md:389`（至少 22）；`E2_prereg.md:102`（22）；脚本 AST `MUTATIONS_len=26`（脚本头 `:24` 亦写 26） | 设计「≥22」与 26 相容，但 `E2_prereg.md:102` 的「22」与脚本实况 26 不一致；应统一为 26（或写「以脚本为准」）。 |

### 回归检查

- 首轮关键锚点复读无回归：`thresholds="UNMEASURED"`（`E2_prereg.json:281`）；`red_first` 仍 16 键、16 处 `red_expect=AssertionError`（JSON 独立解析核验）；`N_sweep`/`N_declared` 未变（`:136-143`）；新增 `commit_or_tree_fingerprint` 未破坏 baseline 结构；E1 数字与 `run_e1/verdict.json` 仍一致（`E2_BENCHMARK_DESIGN.md:36-42`）。
- 独立解析核验（非运行 selfcheck）：`numeric_threshold_hits=[]`；`N_m4=4(int)`；`partition_rule` / `commit_or_tree_fingerprint_status` / `derivation_constants_ref` 均存在。
- 未发现功能性回归。唯一残留 = 第 6 条文档数字与脚本不符（PARTIAL）。

REINDEP=FAIL | fixes=5 FIXED + 1 PARTIAL | regression=none

---

## 复核（第三轮）

> 仅核三项；**未执行 `E2_prereg_selfcheck.py`**（脚本计数用 AST 静态读取）、未采信自述，只看文件内容。

| # | 项 | 结论 | 证据（文件:行 / 静态读取） | 说明 |
|---|---|---|---|---|
| 1 | 变异数四口径一致 | **FIXED** | 设计 `E2_BENCHMARK_DESIGN.md:389` = **26**；`E2_prereg.md:102` = **26**；脚本头 docstring `E2_prereg_selfcheck.py:24` = **26**；AST 读取 `MUTATIONS` 长度 = **26** | 四处一致（26），无残留不一致。 |
| 2 | `m4.shards_m4` 定义 + `total_sessions_rule` 机械可推 | **FIXED** | `E2_prereg.json:206`（`N_m4: 4`）、新增 `shards_m4: 2`、`:207`（`seed_per_shard: 2`）、`total_sessions_rule`：`N_m4(=4) / shards_m4(=2) / seed_per_shard(=2) → 2×2=4`（JSON 静态读取） | 2×2=4 与 `N_m4` 相等，两臂同值可机械推出；原「2 shard」隐含假设已改为显式字段。 |
| 3 | `derivation_rules` 改用具名常量、与设计 §4.2 一一对应 | **FIXED** | `E2_prereg.json` `threshold_source_plan.primary.derivation_rules`：`p95_weight` / `floor_m1` / `floor_m2` / `queue_mult` / `queue_floor_min` / `sigma_mult` / `mb_floor`；设计 `E2_BENCHMARK_DESIGN.md:206-219` 表同 8 项（含 `z`，用于 `sample_floor_rule`） | 7 个具名常量在 prereg 规则与设计表双向命中；`one`/`zero` 为数学恒等值、非映射常量，无歧义。 |

### 回归抽查

- `C29_threshold_plan_no_concrete_value`：`=digit` 命中 False、`%` 命中 False（静态正则核验）。
- `numeric_threshold_hits=[]`；`red_first` 仍 16 键。
- 未发现回归（本轮改动为纯收敛）。

REINDEP=PASS | fixes=3/3 FIXED | regression=none

---

## 复核（第四轮）

> 仅核本轮新增外部实测值与冲突。**未执行 `E2_prereg_selfcheck.py`**（脚本计数用 AST 静态读取）；指纹与自洽项均由独立读文件比对，未采信自述。

| # | 项 | 结论 | 证据（文件:行 / 独立比对） | 说明 |
|---|---|---|---|---|
| 1 | 预注册 sha256 == `clean_baseline/fingerprint.json#/binary/sha256` | **PASS** | `E2_prereg.json` `baseline.pristine_binary.binary_sha256` 与 `fingerprint.json` `binary.sha256` 独立比对：`True`（两者均 `bb731f31…f7ab1a`）；`status=MEASURED`；`binary_sha256_source=clean_baseline/fingerprint.json#/binary/sha256` | 完全一致，来源字段与实文件对应。 |
| 2 | `fingerprint.json` 自洽 | **PASS** | `fingerprint.json`：`version=1.19.0`、`binary.under_dev_tree=false`、`binary.all_hardlinks_outside_dev_tree=true`、`dev_tree.role=provenance_only`、`verify.status=PASS`、`verify.asserts` 三项全 true（`a_binary_not_under_dev_tree` / `b_version_is_1_19_0` / `c_isolated_root_auth_json_copies_zero`） | 六项逐条命中，断言集合恰为 3 且全 true。 |
| 3 | 明确标注由并行支线实测、本支线只读引用 | **PASS** | `E2_prereg.json` `baseline.fingerprint_alias_note`（「该值由并行支线 E2-CLEAN-BASELINE 实测…本预注册只读引用，不主张为本角色实测」）+ `pristine_binary.measured_by`；设计 `E2_BENCHMARK_DESIGN.md:232`、`:238` | 归属清晰，未冒称 E2-DESIGN 实测。 |
| 4 | 并行支线写面是否矛盾；是否仍声称「本轮无 live」 | **FAIL** | 写面本身**不矛盾**：`CLEAN_BASELINE.md:3-5`（写面 `arms/**` + `e2/clean_baseline/**`）与设计 `:238`（E2-DESIGN 写 design + `prereg/**` + `verify/**`）文件级互不相交。**但陈旧声明冲突**：设计 `:3` 仍称「本轮只设计与预注册，不开跑：无实例、无 API、无 live」，`:7` 仍称「无并行分支 / 无共享写面」，`:9` 仍称「本文件不产生任何 E2 实测值」；而 `:232`/`:238` 已载入「指纹（已实测）」「并行支线…F40 适配器实跑 1 次 fake 验证」，`CLEAN_BASELINE.md:105-122` 记录实际 spawn 实例 + 1 次 prompt。 | 按「仍声称本轮无 live → 不诚实 FAIL」判定。写面不矛盾，但头部声明与正文/他侧证据直接冲突，须改口径。 |
| 5 | 变异数四口径均为 27 | **PASS** | 设计 `E2_BENCHMARK_DESIGN.md:391`（27，另 `:431`/`:434` 亦 27）；`E2_prereg.md:102`（27）；脚本头 `E2_prereg_selfcheck.py:24`（27）；AST 读取 `MUTATIONS` 长度 = 27 | 四处一致。 |

### 冲突小结与最小修正

- 冲突点仅限文档头部陈旧声明：`:3`「无 live」、`:7`「无并行分支 / 无共享写面」、`:9`「不产生任何 E2 实测值」。
- 最小修正：改为「E2-DESIGN 本角色不开跑；并行支线 E2-CLEAN-BASELINE 已实跑 1 次 fake 验证（真实 API 0，F40 适配器，见 §5.1）；本文件只读引用其指纹，不自行产生实测值」。
- 未发现 sha/自洽/归属/计数方面的其它冲突。

REINDEP=FAIL | items=4 PASS + 1 FAIL（#4 头部 live/并行声明与 §5.1、CLEAN_BASELINE.md 冲突）

---

## 复核（第五轮）

> 仅核头部口径与 §12 台账。**未运行 `E2_prereg_selfcheck.py`**，只看文件。

| # | 项 | 结论 | 证据（文件:行） | 说明 |
|---|---|---|---|---|
| 1 | 头部不再声称「本轮无任何 live / 无并行分支 / 无共享写面 / 不产生任何 E2 实测值」；已明确本角色未开跑 + 并行支线 fake 实跑 1 次、真实 API 0、只读引用 | **PASS** | 设计 `:3`（「**本角色**本轮只设计与预注册，不开跑：未 spawn 任何实例、未发任何 API、未产生任何判定性实测值」）；`:4`（并行支线 E2-CLEAN-BASELINE，「1 次 fake-provider 验证…真实 API 0 次」「本文件只读引用…不主张为本角色实测」「文件级互不相交」）；`:8`（「**本角色**无并行分支…」+ 共享写面例外已登记）；`:10`（「不产生任何判定性 E2 实测值；唯一引用的实测值是并行支线的 baseline 指纹」） | 三段（角色/规划三问/证据标注）均已限定到「本角色」并显式登记并行支线；无越界宣称。 |
| 2 | §12 台账登记该并行支线，`task_id` 未编造（未看到即写「当前不可判定」） | **PASS** | 设计 `:426`：`E2-CLEAN-BASELINE` 行，actual agent id = **「当前不可判定（本角色未看到其 `task_id`；不编造）」**，状态「已完成（对方自述，证据在 `e2/clean_baseline/**`）」，第二落点 `e2/clean_baseline/{CLEAN_BASELINE.md,fingerprint.json}` | 登记在册；未见编造 ID，符合「未看到→当前不可判定」。 |

### 非阻断观察（不影响上述两项）

- 设计 `:419` §12 wall 行仍写「读来源 ≈ 只读（无 live）」——属 E2-DESIGN 本角色自述、且 §12.1 已登记并行支线，建议必要时加「（本角色；并行支线已 fake 实跑）」以免误读。
- 设计 `:434`/`:437` 复核轮次记为「首轮 + 复核 2 轮」并只列到第三轮，与 `:425` 的「4 轮」表述略有出入（仅台账文字，不影响结论）。

REINDEP=PASS | items=2/2 PASS | blocking=none

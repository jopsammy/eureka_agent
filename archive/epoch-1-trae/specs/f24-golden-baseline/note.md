# f24-golden-baseline · 黄金基线套装 · 交接 note（note.md）

> **状态**：**规划中（T1 → T1-R2 → T1-R3 → T1-R4 均阻断 → v5 修正 → T1-R5 = 警示放行）**｜2026-11-07｜**不宣称闭合**；进入 GB1 待人类裁决；actual id 除 T1-R5 外待回填/缺失；未跑任何测试、未起 dev。
> **锚位**：任务四锚同族同目录的交接锚点（**note 不是第五锚**）。四锚 = `spec.md` / `topology.md` / `tasks.md` / `checklist.md`。
> **纪律**：认知层分区（阅读记录 / 诊断草稿 / 审查记录 / 终态处理）不混杂；关键判断可回链诊断条目。

> **修订记录 v1（2026-11-06）**：初版规划交接。
> **修订记录 v2（2026-11-06，GN-004 T1 阻断修正）**：记录 T1 阻断与逐项处置；补 f39 W7 live SUMMARY 全文读取；28/136 → 五段链；复用前置门；MIS=4；新增 R10–R18 与 U-14..U-18；读取记录区分**全文 / 关键段 / grep**。
> **修订记录 v3（2026-11-06，GN-004 T1-R2 阻断修正）**：**HARD-1** 28 权威分解 = 15 execution_covered + 13 partial（6 点在 15 内）；**HARD-2** prep/inject 改调度门（prep 无静态依赖、不计 MIS；MIS=4 非唯一反链）；**HARD-3** 残余表补前置门/消除尝试证据；GB-B1 补 136 id 表 + 映射规则；6 点不无准则剔除；136↔65 双向断言。P1：G2 GB3、current-note 主线程例外、time_wall 全字段、AGENTS §4.13 原文读取、CP 命名、五态/三值映射、f39 PASS 补 T9 record/S3-S5 kernel、GB-M1 brief、残余六值。
> **修订记录 v4（2026-11-07，GN-004 T1-R3 阻断修正）**：**HARD-4**——全锚纳入 **F40 唯一测试入口适配器**（GB-I13 / GB-I8 六值 / 证据 10 件 / 审批门 / 入口改写）；**P1**——13 案/轮 partial 改 **B-05/E2 M3 腿**（G2 UI 另计）、R16 统一「未执行（不计 verdict）」、R12/R13 改风险登记（T13 PASS 另列）、time_wall 全字段、ledger 状态校正、读取记录补 v3/v4 + AGENTS F40 原文、65 路径 14 孤立路径处置、RT-S5「16 案覆盖 13 类」。

> **修订记录 v5（2026-11-07，GN-004 T1-R4 阻断修正 HARD-5）**：统一闸门最小证据集 = **run 级 `summary.json` + case 级 9 件 = 10 件 + selfcheck/red_first/defects**；summary 位置校正；`time_wall.json` 按适配器实际 schema（`approval.*`）；删 `--offset` 改 `--script-arg --offset --script-arg <N>`；纳入 1536 重载例外；台账校正（T1-R3/T1-R4=阻断）；孤立路径 14→18；P1-i/j/k。
> **修订记录 v6（2026-11-07，人类裁决回灌 · 意图/拓扑修订）**：定位改为「前 S5 基线的尾部重建」；覆盖全部 S5 + F40；cadence 连续滚动 + 多窗口并行；D/A/B/C 执行口径；活测回灌 append-only；Wave 1 actual id 回填。**仅追加；不宣称闭合；不启动 GB2。**

---

## 一、三段交接

### (1) 工程过程

1. 接人类 2026-11-06 指令：黄金基线支线全面升级（A 全量 + B 全量剧本 + RT 红队），随后以黄金基线对 S5 整体做 A+B+RT 直至人类活测前夕。
2. 精读上游（详见 §五 四锚已读记录）：
   - f24-dual-channel-suite 四锚 + note（条件闭合；A 66/66、B 设计 136/136、执行 28/136、108 缺口、R-00/R-00b、残余 B-07b/G2 UI/P5 R3/R5/R9）；
   - f24-beta-final-freeze 五件（预留未启动；本支线改为「为其提供前置黄金基线」，触发条件不变）；
   - f39 testalign/regression SUMMARY（3 红转绿；基线红 4 files/6 tests；typecheck 2 腿基线）；
   - **f39 W7 live SUMMARY 全文**（T10/T11 FAIL、T9 frame UNDECIDABLE、S3/S5 root record 未投递、S4 未执行、F39-LIVE-1/2/3、f28 C8 i18n PASS / menubar UI 未执行）；
   - f38 04/20（通道 A/B + 红队 H0–H3/NEW/RT-U；剧本齐备≠产品通过）；
   - current-note 七字段 + f24 ledgers（final_check / close_gap_ledger §十三 / f24 selfcheck_audit）。
3. 产出 v1 四锚 + note。
4. **GN-004 T1 = 阻断**（P0-1..P0-5 + P1/P2）；修正并落 `ledger/gn004_t1_fix.md`；产出 v2。
5. **GN-004 T1-R2 = 阻断**（HARD-1 28 分解 / HARD-2 prep-MIS / HARD-3 残余证据+6 点+136↔65）；读 `ledger/gn004_t1_r2.md` 全文与 `selfcheck_audit.md` 关键段。
6. 产出 v3 四锚 + note + `ledger/gn004_t1_r2_fix.md`。
7. **GN-004 T1-R3 = 阻断（HARD-4 F40 未纳入；HARD-1/2/3 已修净；SOFT=0；P1 8 项）**；读 `ledger/gn004_t1_r3.md` 全文与 `AGENTS.md §4.13 F40` 原文。
8. 产出 v4 四锚 + note + `ledger/gn004_t1_r3_fix.md`。
9. **GN-004 T1-R4 = 阻断（HARD-5：F40 证据契约/CLI/资源例外/闸门证据集与权威器械不符；HARD-1/2/3 维持已修净；SOFT=0；P1 8 项中 5 已修、3 未修净 + 3 新发现）**；读 `ledger/gn004_t1_r4.md` 全文、适配器 `README.md` 与源码（argparse/time_wall/summary）、`AGENTS.md §4.13 F40` 原文。
10. 产出 v5 四锚 + note + `ledger/gn004_t1_r4_fix.md`。

### (2) 交接状态

- **规划中（T1-R3 阻断 → v4 修正 → T1-R4 阻断 → v5 修正 → T1-R5 = 警示放行）**。四锚 + note + 八份 ledger 已落盘于 `.trae/specs/f24-golden-baseline/`。
- **未执行**：未启 dev、未跑测试、未起产品实例；**GN-004 T1-R5 = 警示放行（见 §六）**；人类未批准进入执行。
- **当前不得进入 GB1**：须先过 CP-GB-0（T1-R5 = 警示放行已满足审查面；**待人类进入执行裁决**）。
- **v1「MIS=5」→ v2/v3/v4/v5「MIS=4」**；「28 条已执行」→ 五段链；**28 = 15 execution_covered + 13 partial**；**执行判定 = F40 六值**。

### (3) 最终结果

- 无（规划产物）。已产出：任务四锚 + note + 三份 ledger；定义五路 / 三通道 / 五批次 / 136 点五段链 / 18 项残余 / 冻结字段 / F40 适配器闸门。
- 未产生：任何测试结果、任何冻结快照、任何工作包闭合。

---

## 二、七字段（对齐 current-note 口径）

| # | 字段 | 内容 |
|---|---|---|
| 1 | **做到哪里** | **规划中（T1-R3 阻断 → v4 修正 → T1-R4 阻断 → v5 修正 → T1-R5 = 警示放行）**；四锚 + note + 八份 ledger 落盘；未起 dev、未跑测试、未起产品实例。 |
| 2 | **为什么** | f24 条件闭合允许「108 条三值登记」；人类要求升级为「执行面全量 + 红队纳入 + 冻结」；T1/T1-R2/T1-R3 分别指出 28/136/复用/f39/放水/MIS、28 分解/prep-MIS/残余证据、F40 未纳入（HARD-4）；T1-R4 进一步指出 **HARD-5**：F40 证据契约/CLI/资源例外/闸门证据集与权威器械不符（四件套弱口径、summary 位置、time_wall 字段、`--offset`、1536 例外、台账、孤立路径、P1-i/j）。 |
| 3 | **已闭合** | 无（规划产物本身不构成闭合；T1/T1-R2/T1-R3/T1-R4 均 = 阻断；T1-R5 = 警示放行，非闭合）。 |
| 4 | **未闭合 / 残余** | 见 §四 U-01..U-19；残余 18 项见 checklist §六（R1–R18，含前置门/消除尝试证据）。 |
| 5 | **当前不可判定** | **GN-004 T1-R5 = 警示放行（HARD=0 / P0=0 / P1=3 / P2=3 / SOFT_BLOCK=0；见 §2026-11-07 现状段 §5）**；GN-004 T3 未执行；f38 8 案待回审；f39 T9 frame/S3-S5 record/S4 与 f28 menubar UI 待判；R-GB 未冻结；F40 适配器未实际执行于本支线（仅存在性/源码已核）。 |
| 6 | **下一步 / 接续入口** | ① 按 T1-R5 结论修净（若阻断）或记录（若通过/警示放行）；② 过 CP-GB-0；③ 人类批准进入执行；④ 按 tasks.md GB1 起静态四路（M1/A1/B1/RT1，经适配器）。 |
| 7 | **失败回退点** | 回退 f24 条件闭合基线（映射表 + R-00/R-00b + 探针索引）；各 WP 回退点见 topology §十。 |

| 附加字段 | 内容 |
|---|---|
| **四锚读取** | 见 §五（已区分全文 / 关键段 / grep；本支线四锚为本批同批产出 + v2 自校）。 |
| **G2** | 主线程在 GB3 收口同步 current-note；未过 G2 不得全局闭合。 |

---

## 三、诊断草稿（判断与理由）

| # | 诊断 | 理由 |
|---|---|---|
| D-01 | **本支线是 f24 后继，不是原地改写** | f24 冻结值与证据必须可回溯；改写会破坏对照物。故 f24 两目录只读，新目录承载增量。 |
| D-02 | **F24-β 由本支线提供前置黄金基线，不取代其触发** | 避免双基线，同时保留其预留登记；F24-β 触发条件不变（S5 全闭合 + 分发前 + 主线程激活）。 |
| D-03 | **108 缺口不能再以「三值登记」放行** | 「已登记」≠「已执行」；C-GB-2 要求五段链 + 逐条不可消除证明。 |
| D-04 | **红队必须升为一等通道（RT）** | f24 双通道不含红队；人类要求合并 f38 45 案 + f13 B6/B7 + S5 新面。 |
| D-05 | **红队判据必须是「预期拒绝 / 预期收敛」** | 「攻击失败」不可判、可被假绿；必须机判拒绝/收敛。 |
| D-06 | **live 面必须单窗口 + 组 lead** | A2/B2/RT2 共享同一 dev 窗口；直派叶并行会互扰。组级语义层正类成立。 |
| D-07 | **静态面四路并行，MIS=4（依赖 DAG；非唯一反链）** | v1「5」把 F 误计宽度；按 DAG 最大反链 = 4（`{M1,A1,B1,RT1}` 与 `{M2,A2,B2,RT2}` 等值）；**prep/inject 是调度门、不计 MIS 顶点**。 |
| D-08 | **f39 W7 / f28 C8 live 只消费 PASS 项，不重跑** | PASS 项可作输入；FAIL/UNDECIDABLE 逐条入残余（R10–R17），不得计 PASS。 |
| D-09 | **P5 R3/R5/R9 不改产品码，转红队攻击面 + owner** | 本支线写面只到证据域；产品缺陷就地委派 owner。 |
| D-10 | **typecheck 基线红不强行改绿** | Fva* 为显式预期红、R0* 为红基线资产；强行改绿破坏证据语义；须复现 + 错误码/行号 + 失效条件。 |
| D-11 | **残余接受必须逐条六值 + owner + 失效条件 + V-GB-2 逐条** | 防止整组打包放行（f24 SB-A′ 教训）。 |
| D-12 | **冻结必须同时有数字链 + 环境指纹 + 零劣化归因** | 只有数字无环境 → 不可复算；只有环境无数字 → 不可判劣化。 |
| D-13 | **28/136 是口径失真，不是 28 条已执行** | 源文：**28 = 15 `execution_covered`（≥1 executed 路径；其中 6 个仍有未执行子路径）+ 13 `execution_covered_partial`**；65 路径仅 7 有证据；「13 案/轮（12 pass + 1 partial = **B-05/E2 M3 腿**）」与「13 partial id」是两回事；**G2 UI 环另计待核**。 |
| D-14 | **复用必须先过 env + 契约前置门** | 环境/契约「未变」不可仅凭自述；f39 契约已 2.0.0、undo schema 已落，证明变化真实存在。 |
| D-15 | **时间墙是 P0** | §4.13 v46：无 `time_wall` 的委派无效；无墙/未获批超墙 = 第一等工程事故；测试缺陷不得转写产品红/绿。 |
| D-16 | **GB-WALL 是判据闸门，不是并行宽度** | 每案 = **run 级 `summary.json` + case 级 9 件 = 10 件 + `selfcheck/red_first/defects`**，不改变 MIS；缺一不得 PASS；只校 4 件即 PASS = 绕过 F40。 |
| D-17 | **136↔65 映射是审计侧构造，须复核** | `selfcheck_audit.md` 明确 B-00 无 id 级映射、映射为审计侧构造；GB-B1 必须以 136 id 表 + 映射规则产出 `mapping_source`/`mapping_verified`，未复核不得称 136/136。 |
| D-18 | **残余接受须带证据结构** | 每条 BLOCKED/UNDECIDABLE 须有前置门证据 + ≥1 次消除尝试及失败证据 + owner；否则 V-GB-2 无据可裁。 |
| D-19 | **F40 是强制入口，不是可选包装** | A/B/RT 正式执行/复跑/取证必须经 `test_entry_adapter.py`；直跑只可作 `--script`/非测试静态证据；六值 `STALL/TIMEOUT` 不得写成空/False/空数组；无墙或绕过 = P0/纪律级违规。 |

---

## 四、未闭合项清单（显式 · 非沉默）

| # | 未闭合项 | 性质 | 处置入口 |
|---|---|---|---|
| U-01 | **GN-004 T1-R5 已执行 = 警示放行**（T1/T1-R2/T1-R3/T1-R4 均阻断；HARD=0 / SOFT_BLOCK=0） | 流程闸门 | CP-GB-0；`ledger/{gn004_t1_fix,gn004_t1_r2,gn004_t1_r2_fix,gn004_t1_r3,gn004_t1_r3_fix,gn004_t1_r4,gn004_t1_r4_fix,gn004_t1_r5}.md` |
| U-02 | 人类尚未批准进入执行 | 闸门 | 主线程呈报 |
| U-03 | 108 个 B 覆盖点未执行 | 核心缺口 | GB-B2（R1） |
| U-04 | B-07b 未完成 | 核心缺口 | 并入 GB-B2（R2） |
| U-05 | G2 UI 环未判 | 观察/器械 | GB-B2 重跑（R3） |
| U-06 | P5 R3/R5/R9 未修 | 产品缺陷 | GB-RT2 + owner（R4–R6） |
| U-07 | typecheck node/web 基线红 | 预存在 | GB-A1 复现 + owner（R7/R8） |
| U-08 | R0*/Fva* 6 tests 基线红 | known-red | GB-A1 白名单（R9） |
| U-09 | f38 8 UNDECIDABLE 未回审 | 输入未定 | GB-RT2 按 GB 六值回审 |
| U-10 | f39 W7 PASS 项未接入 | 输入未接 | GB-B2 消费（不重跑） |
| U-11 | **f39 W7 FAIL/UNDECIDABLE 未处置**（T10/T11/T9/S3/S5/S4 + F39-LIVE-1/2/3） | 产品红/不可判定 | R10–R16；GB-B2/RT2 |
| U-12 | **f28 C8 menubar UI 未执行**（i18n 数据面 PASS） | 观测未发生 | R17；GB-B2 |
| U-13 | 所有 actual id 未回填 | 台账 | 启动后逐级回填 |
| U-14 | R-GB 冻结未做 | 收口 | GB-F1/F2 + V-GB-1 |
| U-15 | 人类活测入口未裁决 | 闸门 | V-GB-3 |
| U-16 | **复用前置门未执行**（env + 契约） | 方法闸门 | GB-B2 / `reuse_gate.py` |
| U-17 | **GB-WALL 10 件证据未落地**（run 级 summary + case 级 9 件 + selfcheck/red_first/defects） | P0 闸门 | GB-WALL |
| U-18 | **G2 current-note 同步未执行** | 全局闭合 | 主线程 GB-0（G2） |
| U-19 | **F40 适配器未在本支线执行/未产 10 件证据**（run 级 summary + case 级 9 件；仅存在性、README 与源码已核） | 强制入口 | GB-WALL / 适配器自测与 trial（自测 15/15、trial 4/4 为适配器自述，须复核） |

> 无沉默搁置；每条有处置入口与 owner/WP。

---

## 五、四锚已读记录（路径 + 时间 + 粒度）

> **口径**：记录本轮实际读取的原文与粒度（**全文 / 关键段 / grep**）。时间 = 2026-11-06 22:44 ~ 2026-11-07 02:06（+08:00）。
> **本支线四锚**：v1 为本批产出 + 自校；v2/v3/v4 为同批修订 + 自校。

### 5.1 本支线七件（自校）

- `D:\eureka_agent\.trae\specs\f24-golden-baseline\spec.md` —— 全文（v1→v4）
- `D:\eureka_agent\.trae\specs\f24-golden-baseline\topology.md` —— 全文（v1→v4）
- `D:\eureka_agent\.trae\specs\f24-golden-baseline\tasks.md` —— 全文（v1→v4）
- `D:\eureka_agent\.trae\specs\f24-golden-baseline\checklist.md` —— 全文（v1→v4）
- `D:\eureka_agent\.trae\specs\f24-golden-baseline\ledger\gn004_t1_fix.md` —— 全文（v2 产出）
- `D:\eureka_agent\.trae\specs\f24-golden-baseline\ledger\gn004_t1_r2_fix.md` —— 全文（v3 产出）
- `D:\eureka_agent\.trae\specs\f24-golden-baseline\ledger\gn004_t1_r3_fix.md` —— 全文（v4 产出）

### 5.2 上游四锚

| 路径 | 粒度 | 时间 |
|---|---|---|
| f24-dual-channel-suite `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md` | 全文 | 22:44 |
| f24-beta-final-freeze `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md` | 全文 | 22:45 |
| f39-unified-termination `spec.md` | **关键段**（W7/T1–T13，grep 定位） | 22:46 / 23:20 |
| f39-unified-termination `tasks.md` / `checklist.md` | **grep 关键行** | 22:46 |
| s5-finalization f24 行 / W1 / 测试装置 | **grep/引用** | 22:47 |

### 5.3 证据与台账

| 路径 | 粒度 | 时间 |
|---|---|---|
| `test_reports/f39/testalign_20261105/SUMMARY.md` | 全文 | 22:45 |
| `test_reports/f39/regression_20261105/SUMMARY.md` | 全文 | 22:45 |
| **`test_reports/f39/w7/live_20261105/SUMMARY.md`** | **全文** | **23:18** |
| `test_reports/f24/runbook.md` | 全文 | 22:46 |
| `test_reports/f24/channelB/selfcheck_audit.md` | **关键段**（28=15+13、13 案/轮、65 路径、6 点） | 23:15 |
| `.trae/specs/f24-dual-channel-suite/ledger/final_check.md` | 全文 | 22:46 |
| `.trae/specs/f24-dual-channel-suite/ledger/close_gap_ledger.md` | **关键段 §十三/§13.5** | 22:47 |
| `.trae/specs/f24-dual-channel-suite/ledger/semantic_map.md` | **grep 结构/§八/§九** | 22:47 |
| `current-note.md` 七字段 + 增量 | 全文（首屏 + 增量） | 22:44 |
| f38 `04_测试与红队.md` / `20_测试与红队升级.md` | 全文 | 22:46 |
| f34 `spec.md` | **grep 红队/闭合判据关键段** | 22:48 |
| f37 `checklist.md` | **grep C-HSG 状态** | 22:48 |
| f28 `checklist.md` | **grep C8/CP 状态** | 22:48 |
| URSL `checklist.md` | **grep P0/P1/P2b 状态** | 22:48 |
| f13 `spec.md` | **grep B6/B7** | 22:48 |
| `D:\eureka_agent\AGENTS.md §4.13 v46` | **原文（406–460 行）已读** | 23:40 |
| **`AGENTS.md §4.13 F40`** | **原文已读** | **2026-11-07 02:00 / v5 复核** |
| `.trae/specs/f24-golden-baseline/ledger/gn004_t1_r2.md` | 全文 | 2026-11-07 01:55 |
| `.trae/specs/f24-golden-baseline/ledger/gn004_t1_r3.md` | 全文 | 2026-11-07 02:02 |
| `.trae/specs/f24-golden-baseline/ledger/gn004_t1_r4.md` | 全文 | 2026-11-07（T1-R4 后） |
| `test_reports/_harness/README.md` / `test_entry_adapter.py` | **README 全文 + 源码定向**（argparse/time_wall/summary/证据写盘；未执行） | 2026-11-07 v5 |

> **缺失声明**：无。若上游在 T1-R2 前变化，按 topology §十二 重开条件处理。

---

## 六、审查记录（只追加）

- **GN-004 T1**：**阻断**（P0-1..P0-5 + P1/P2）；task_id **缺失（原因：主线程未提供）**。
- **GN-004 T1-R2**：**阻断**（HARD-1 28 分解 / HARD-2 prep-MIS / HARD-3 残余证据+6 点+136↔65；SOFT 0；观察 12）；记录 = `ledger/gn004_t1_r2.md`。
- **GN-004 T1-R3**：**阻断**（**HARD-4 F40 唯一入口未纳入**；HARD-1/2/3 已修净；SOFT 0；P1 8 项）；记录 = `ledger/gn004_t1_r3.md`。
- **本批修正/记录**：T1 → `ledger/gn004_t1_fix.md`；T1-R2 → `ledger/gn004_t1_r2_fix.md`；T1-R3 → `ledger/gn004_t1_r3_fix.md`；T1-R4 → `ledger/gn004_t1_r4_fix.md`；T1-R5 → `ledger/gn004_t1_r5.md`（警示放行）。
- **GN-004 T1-R4**：**阻断**（**HARD-5**：F40 证据契约/CLI/资源例外/闸门证据集与权威器械不符；HARD-1/2/3 维持已修净；SOFT 0；P1 8 项中 5 已修、3 未修净 + 3 新发现）；记录 = `ledger/gn004_t1_r4.md`。
- **GN-004 T1-R5**：**警示放行（CAUTION-PASS）**——**HARD=0 / P0=0 / P1=3 / P2=3 / SOFT_BLOCK=0**；HARD-5 八项全部已修净，HARD-1/2/3 维持已修净；记录 = `ledger/gn004_t1_r5.md`；**actual task_id = `ses_e4d3cc3bfffeqR0A0ebDfc7pTa`**（从 task 工具结果逐字抄录）。P1 三项（六值枚举、台账指针、note 旧态）已作机械修正。
- **GN-004 T3**：未执行（待 GB3 收口）。

---

## 七、终态处理

- 当前：**规划中（T1-R5 = 警示放行；待人类进入执行裁决）**。本 note 不删除；进入执行期后滚动追加。
- 若本支线被人类终止：在下方追加终止原因、已落产物、回退点；不得静默删除。


---

## 2026-11-07 现状对齐（v5；T1-R4 = 阻断 → v5 修正 → T1-R5）

> 本节为当前断面，优先于上方历史；不进入 GB1，不宣称闭合。

### 1. 做到哪里

- 四锚已到 **v5**：全锚统一 F40 证据契约（run 级 `summary.json` + case 级 9 件 = 10 件 + `selfcheck/red_first/defects`）、`time_wall` 实际 schema、`--script-arg` offset、1536 重载例外；GB-I13 / GB-I8 六值 / C-GB-7 / CP-GB-WALL / GB-RUN/WALL/LIVE / tasks A/B/RT brief / checklist §八。
- **GN-004 T1-R4 = 阻断**（HARD-5；HARD-1/2/3 复核已修净；SOFT_BLOCK=0）。审查记录：`ledger/gn004_t1_r4.md`；修正记录：`ledger/gn004_t1_r4_fix.md`。
- **GN-004 T1-R5 = 警示放行（CAUTION-PASS；HARD=0 / SOFT_BLOCK=0 / P1=3 / P2=3）**；task_id = `ses_e4d3cc3bfffeqR0A0ebDfc7pTa`；结论见 §5。
- **GB1 未开启**；无 GB 执行证据；全部 actual id 待回填。

### 2. HARD-5（T1-R4 新发现，必须修净）

1. **闸门最小证据集自相矛盾**：多数处已写 10+3 适配器证据，但 `topology.md` GE17 曾写「每案四件套缺一不得 PASS」（**v5 已删**），另有 `topology`/`note`/`tasks`/`checklist` 弱口径（**v5 已统一**）；仅校 4 件即可 PASS = 绕过 F40。
2. **summary 位置错**：计划写「每 case 含 `summary.json`」；适配器实际 `summary.json` 是 **run 级**，每 case 是 `result.json`。
3. **`time_wall.json` 字段错**：计划写 `overrun`/`approved_exception`，适配器实际是 `approval.approved_overrun` / `approval.human_approved`；`resource/cleanup/evidence` 不在该文件。
4. **`--offset` 非适配器参数**：`spec`/`topology`/`tasks`/`checklist` 仍写 `--offset`，适配器无此参数 → exit 2 不 spawn；应改 `--script-arg --offset --script-arg <N>`。
5. **1536 重载例外未纳入**：全锚 `1536|rss-limit|重载` 0 命中；而 L0-e typecheck / L1 renderer-browser 正被点名。需写「仅 renderer-browser / web typecheck，经人类审批 `--rss-limit-mb 1536 --approval-ref`，avail≥6144，记实际 RSS，不得再高，不得把 BLOCKED 改写 PASS」。
6. **台账/闸门状态仍写 T1-R3 通过**：`checklist` 多闸门仍写 T1-R3=通过；`tasks` T1-R3=未开始；需改 T1-R4=阻断、补 `r3_fix`/`r4` 记录（**v5 已改**）。
7. **孤立路径 14→18**：补 `B04-F12`、`B04-F13`、`B05-E08`、`B05-E10`；标「审计侧构造、待复核」。
8. **P1-i/j**：`topology` GB-F1 依赖补 M2（**v5 已补**）；`checklist §二` 裸 `run_l*` +「四件套」改适配器入口（**v5 已改**）。

### 3. 已修净（T1-R4 复核）

- HARD-1 28=15+13；HARD-2 prep/inject 调度门、MIS=4；HARD-3 残余证据列/V-GB-2/GB-B1 136↔65/audit_points 双向。
- P1-a 13 案/轮 partial = B-05/E2 M3；P1-b R16；P1-c R12/R13；P1-h RT-S5 16 案覆盖 13 类。

### 4. HARD-5 修正落点（v5）

- 闸门证据集：`topology` GE17/112/201/319/134/286/304、`tasks` GB2/CP-GB-WALL/§3.4、`checklist` CP-GB-WALL/§二/§7.4、`note` D-16/U-17。
- summary 位置：`spec:51/74/98/164/283`、`checklist:25/133/217`、`tasks:145-171`、`topology:136`。
- `time_wall` schema：`spec:§5.4`、`checklist §7.2`、`tasks §3.4`、`topology:136`、`checklist:133`。
- `--offset`：`spec:164`、`topology:135`、`tasks:101`、`checklist:263`。
- 1536 例外：`spec GB-I6/§5.4`、`topology §6.2`、`tasks §六`、`checklist §7.2/§九`。
- 台账：`tasks §1.4/§七`、`checklist CP-GB-0/§九`；孤立路径 18 条；P1-i/j/k。

### 5. T1-R5 结论

- **结论**：**警示放行（CAUTION-PASS）**。**HARD=0 / P0=0 / P1=3 / P2=3 / SOFT_BLOCK=0**；HARD-5 八项全部已修净；HARD-1/2/3 维持已修净；SB-A/B/C 均未触发。
- **actual task_id**：**`ses_e4d3cc3bfffeqR0A0ebDfc7pTa`**（从 `task` 工具结果逐字抄录）。
- 记录：`ledger/gn004_t1_r5.md`。P1-1（六值枚举缺 STALL/TIMEOUT）、P1-2（台账指针/原始记录）、P1-3（note 旧态/重复行）已在本轮后作机械修正；P2 项（行号锚脆化、每案 10 件表述、仪器路径漂移）保留为观察项/治理面登记。
- **不宣称 GB1 开始、不宣称闭合**；CP-GB-0 仍需人类进入执行裁决。

### 6. 未闭合 / 下一步

- T1-R5 结论 = 警示放行（无 `[SOFT_BLOCK]`）→ **按纪律接受并记录**；P1 三项已机械修正；进入 GB1 仍需人类显式裁决（CP-GB-0）。
- GB-RUN/GB-WALL 入口必须用 `test_reports/_harness/test_entry_adapter.py`；每案 run 级 summary + case 级 9 件；六值；审批门；**只校 4 件不得 PASS**。
- 残余 18 项（f39 W7、f28 menubar、P5 R3/R5/R9、typecheck、R0*/Fva* 等）仍待执行。


---

## 2026-11-07 06:xx 人类进入执行授权

- 人类指令（逐字语义）：检查进度，继续推进 S5，逐项攻坚；除法定的设计意图分叉外无需额外请示；一路做到只剩人类活测为止。
- 本指令作为 **CP-GB-0 的「人类进入执行」门**：T1-R5 警示放行 + HARD=0/SOFT_BLOCK=0，允许进入 GB1 静态四路（M1/A1/B1/RT1）。
- 不替代后续 V-GB-1/2/3；GB1 不宣称闭合，仅启动执行。


---

## 2026-11-07 06:xx GB1 静态四路结果

> 人类 2026-11-07 指令已作为 CP-GB-0 进入执行授权；本节只记录 GB1 静态产物，不宣称 GB1 闭合。

| 路 | actual task_id | 结果 | 证据 / brief |
|---|---|---|---|
| GB-M1 | `ses_e4d338ed0ffe0dG12Hr9N7IRNx` | 37 增量（f39 8 / URSL 8 / f28 4 / f34 5 / f37 6 / f38 6）；f24 SHA-256 `5D26E63D...C4B0A`；静态审计 PASS；待实现 8 / 仅规划 2 | `ledger/semantic_map.delta.md` + `ledger/m1_brief.md` + `test_reports/f24gb/m1/**` |
| GB-A1 | `ses_e4d337c52ffeY2V2fUgJKkZv7U` | 34 片/腿：PASS 16 / FAIL 4 / BLOCKED 14；`L0-a/L2-c-1` D-T5、`L1-a-1` D-T5、`L0-d` D-T4；14 BLOCKED 为 1024MB 资源门（1536 例外仅人类批的两个重载面，本轮未全用） | `test_reports/f24gb/channelA/static/**` + `ledger/a1_brief.md` |
| GB-B1 | `ses_e4d336c08ffe8qx9O2MTOmanzc` | 65 路径（7 待重跑 + 58 未执行）/ 136 点（executed 15 + partial 13 + unexecuted 108；历史基线，不本轮 PASS）/ 18 孤立豁免；`mapping_verified=false`；静态审计 PASS | `test_reports/f24gb/channelB/registry/**` + `ledger/b1_brief.md` |
| GB-RT1 | `ses_e4d335eccffeEpJxvHsx3tR9Cl` | RT-F38 53（45 历史 PASS + 8 UNDECIDABLE）/ RT-F13 29 / RT-S5 16；去重 98；8 不可机判；`round_verdict=NOT_RUN`；静态审计 PASS | `test_reports/f24gb/redteam/registry/**` + `ledger/rt1_brief.md` |

### 关键残余 / 事故

- **A1 越界写**：首跑误用未打补丁的 f24 `run_l0.py`，覆盖 `test_reports/f24/channelA/L0/{L0-a,L0-b}.txt`（mtime 2026-11-07 05:39；summary/numbers/results/redproof 未动）。已改用 `test_reports/f24gb/channelA/static/` 的 patched runner；f24 只读基线完整性受损，须在 GB-F/对账时按 D-T2/D-T3 登记，不能把该两文件当未污染基线。
- **A1 14 BLOCKED**：默认 1024MB 资源门；1536 例外仅 cherry renderer-browser / web typecheck（人类批准）；其余（main/aiCore/m8/m9/m10/L2-c-2/d-1/R0*/Fva*）不得自行升 1536。需逐案重跑或登记残余。
- **B1**：`mapping_verified=false`；18 孤立豁免待 R-05/GN-004；108 点 / 58 路径未执行；复用前置门未执行。
- **RT1**：只做静态合并；98 案均 `NOT_RUN`（历史 PASS 仅 baseline）；8 案不可机判。

### 下一步

1. 逐案重跑 A1 的 14 BLOCKED（默认 1024；仅两个重载面可用已批 1536），或按残余登记。
2. GB-LIVE prep + inject 调度门；B2/RT2 按 65/136/98 注册表执行，A2 在 A1 静态残余可接受后执行。
3. M2 待 RT1/RT2；F1/F2 待三通道；V-GB-1/2/3 与 G2 未执行。


### GB-A1 残余重试（2026-11-07 06:xx）

- actual task_id：ses_e4d246086ffeNqjFWCunmDurxb。
- 14 原 BLOCKED 逐案经 F40 重跑：**PASS 9 / FAIL 4 / BLOCKED 1**；未写 24/**、未改 
umbers_a1.json。
- PASS：L0-c-m10 / L0-d-m9-asserts / L0-d-cherry-mock / L1-b-1 / L1-c-1 / L1-d-1 / L1-f-2 / L2-c-2 / L2-d-1。
- FAIL：L0-e-node（R7 TS18046@140,26）、L0-e-web（R8 TS2305@17）、L1-e-1（f27ClusterActions 6 tests，疑似 D-T5，非 R9 白名单）、R0/Fva-6tests（R9 known-red 6 failed/32）。
- BLOCKED：L1-g（129 PASS + 4 known-red；残余 2 文件 R4Integration.r4 / R5VisualFidelity.r5 单文件仍 >1536）。
- 仪器缺陷已纠正：f13_run_suite exit 0 假 PASS（inner exit + vitest 计数重判）；BOM 漏跑首文件（--file 逐文件）；L1-g 全量重跑。
- 证据：	est_reports/f24gb/channelA/static/retry/**、ledger/a1_retry_brief.md。
- **A1 仍未闭合**：已知基线红 + D-T5 + L1-g 资源残余；GB2 需人类残余接受/范围裁决。

---

## 2026-11-07 意图/拓扑修订（v6）

### 1. 做到哪里

- 四锚 + note 追加 v6 修订：**定位**（前 S5 基线的尾部重建）、**覆盖**（全部 S5 + F40）、**cadence**（连续滚动）、**拓扑**（多 offset 多窗口）、**D/A/B/C** 执行口径、**活测回灌**；Wave 1 actual id 回填。
- **未跑测试、未起 dev、未启动 GB2、不宣称闭合。**

### 2. 修订判断（诊断草稿）

| # | 诊断 | 理由 |
|---|---|---|
| D-20 | **定位必须是「前 S5 基线的尾部重建」** | S5 启动时并不存在这条基线；f24 只是继承原料。不承认这点会把 28/136 误当全量覆盖。沿用「继承来源 + 已验证/未验证」两列，禁止把 28/136 写成 136/136。 |
| D-21 | **覆盖 = 全部 S5 + F40（22/22）** | 人类裁决明确全部纳入；F40 是基线组件（唯一入口 / 墙 / 六值 / 10+3 证据 / 审批门），不是外部工具、不产 oracle、不计入产品 PASS。f25/f26 在飞项每波回查。 |
| D-22 | **cadence 连续化** | 人类否决保守节奏；批次边界不再是触发条件；改动即跑受影响子集，每波完整分片，**V-GB-1 才冻结**；只留硬闸门。 |
| D-23 | **live 多窗口并行** | 单窗口串行被否决；按 offset 隔离（45/46/47…），共享核 4096 / 桥 8770 只读，同文件写面仍令牌；静态 4–6 叶并行、live 分片并行、资源动态宽度。 |
| D-24 | **D 类 2G 门槛** | 先优化；只有物理硬阻断 + 文档证据 + GN-004 同意后才 2G；未获同意前 1536 上限；`BLOCKED(resource)` 不得改写成 PASS。 |
| D-25 | **A/B/C 口径** | A 预授权就地修（含 F40 纳入）；B 逐条二分（intentional 保留 / stale 修）；C 先 triage 再定（target 空闲修测试 / target 运行修产品）。 |
| D-26 | **活测回灌 append-only** | 新增问题只进 delta/residual，不改 f24 冻结表；优先补 A/B/RT 用例。 |

### 3. Wave 1 台账（摘要）

| 叶 | actual task_id | 状态 / 结果简记 |
|---|---|---|
| A 类修复叶 | `ses_e4cb82411ffeUCgVQZOmGT39mv` | 已完成（R7/R8/L0-a/L2-c-1/L1-a-1 经 F40 PASS；f24 `L0-a/L0-b` 误覆盖按 D-T2/D-T3 登记；A1 未闭合） |
| B 类分类叶 | `ses_e4cb818f4ffeMwpch0VZvKzu9Q` | 已完成（4 stale 修绿 / 2 intentional known-red 保留；R9 残余未闭合） |
| C 类 triage 叶 | `ses_e4cb80c51ffezky365h7MB2NbJ` | 已完成（6 例 D-T5；0 产品缺陷；最小修测试；A1 未闭合） |
| D 类资源优化叶 | `ses_e4cb7fdc7ffeLlAEDdGoU6tZ5L` | 已完成（L1-g R4/R5 经优化 PASS；typecheck web 冷构建 `BLOCKED`；未申请 2G） |
| 覆盖/意图叶 | `ses_e4cb7f04effe0o2pBEBZv5hy3B` | 已完成（矩阵 22/22 纳入；F40 纳入；f25/f26 在飞项登记；不宣称闭合） |
| 多窗口基建叶 | **缺失（原因：主线程未提供）** | 未回填 / 未核验 |

> 详细台账 = `tasks.md §八.2`；跨表映射 = `ledger/intent_alignment.md`。

### 4. 未闭合 / 下一步

- **不启动 GB2**；A1 未闭合；B1 `mapping_verified=false`；RT1 全案 `NOT_RUN`；f25/f26 在飞项待每波回查；多窗口基建叶 id 缺失；`coverage_matrix.md` 的「继承来源 + 已验证/未验证」两列待 Coverage owner 追加（本批写面不含该文件）。
- 接续入口：`tasks.md §八`（cadence/口径）→ 各 Wave 产物 → 残余处置；冻结仍只在 V-GB-1。

### 5. 审查 / 裁决记录

- 人类 2026-11-07 裁决：**全部 S5 + F40 纳入**；**否决保守 cadence**（要求连续基线 + 多窗口并行 + 进度最大化）；**D 类先优化，物理硬阻断 + GN-004 同意后才 2G**；**A 预授权 / B 逐条二分 / C 先 triage**。
- 本次为**规划文档修订**，不触发 GN-004 T3（非闭合声明）；不宣称任何产品 PASS。

### 6. 四锚已读记录（本批）

- 全文读取：本支线 `spec.md` / `topology.md` / `tasks.md` / `checklist.md` / `note.md`；`ledger/coverage_matrix.md` / `f40_inclusion.md` / `coverage_brief.md`；裁决文档 `20261107_模块0_f24A1残余与GB2闸门裁决.md` 追加段；`s5-finalization/spec.md`。
- 时间：2026-11-07（本批 v6）；粒度：全文 / 追加段全文。


---

## 2026-11-07 09:xx Wave 2 结果

- **GN-004 D 资源审查 = 警示放行**：当前不批准永久 2G；建议先固定暖增量 + 分段类型检查 + 一次性诊断；2G 需人类 + GN-004 + 四锚更新。A1 typecheck web 冷构建仍 BLOCKED。
- **A1 final = 32 PASS / 2 intentional FAIL / 0 shard BLOCKED**；2 个 intentional-red 为 Fva2B3 的 2 用例（s0601 缺失 unknown→running 边）；A1 未闭合。
- **M1 补充 = 50 条**（新增 43 + 在飞 7），覆盖 14 域 + F40 8 条；f25/f26 在飞项待回查。
- **多窗口**：46 环境级 BLOCKED；47/48 ready；47 已清理，48 由 RT2 结束后清理。
- **RT2 = 98/98 有记录**：PASS 47 / UNDECIDABLE 22 / BLOCKED 29；RT-F38 45 案真实复跑 PASS；RT-F13 剩余 20 因资源门 BLOCKED。
- **B2 = partial**：1 PASS；19 BLOCKED 解除；路径 34 BLOCKED/30 待执行，点 54 BLOCKED/80 待执行；主要阻断面 = 旧 f13 探针硬编码、长窗 >120s、资源窗、缺失探针。
- **资源**：dev-47 已按 launcher 28444 精确清理；avail 回升；dev-45/共享核/桥/人类 Cherry 未触碰。
- **下一步**：B2 offset 包装补 7/9 条 + 长窗 shard；RT-F13 待资源窗；分支缺口静态修复（f37/f34/f40/f36 等）；不宣称 B2/RT2/A1/GB1 闭合。


---

## 2026-11-08 F24-SHARD 静态构建叶

### 1. 做到哪里

- 四锚已读（原文）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（2026-11-08 本批全文）；同读 `ledger/b2_brief.md §九~§十四`、`b2_run_20261108_brief.md`、`w6g1i_repair_brief.md`、`w6g1j_live_brief.md`、`chains/{long_shards,missing_probes,path_status,shared_surface_plan}.json`、`run_shard_offset.py` / `run_f13_offset.py` / `run_case_offset.py`（w6_g1c）/ `g23_batch.py` / `f13_b7_case62.py` / `f13_t9ob28_*.py`、`test_reports/_harness/README.md`。
- 产出：长窗 16 条逐条处置（11 可执行 / 5 not_shardable）；3 新探针（E12/E13/E15，内建 RED/GREEN + selfcheck）；override v2 fail-closed；8 类静态自检 **8/8 PASS**。
- **未启 dev、未跑 live、未产生 case 六值、未宣称任何 PASS。**

### 2. 为什么

- B2 残余里「结构上可解但缺器械」的项不应再以「未执行」静默挂起：本轮把可执行分片/探针/override 先建好，下一轮 live 可直接跑。
- 不改原 oracle：staged 只重放 identity / 压缩观测窗（只会更多 UNDECIDABLE，不会假 PASS）；bounded 只改锁提示；chain 只重定向 counterfactual 输出；decompose 逐子案保留各自 oracle。
- 不可 shard 的 5 条按结构原因登记，不硬造 shard：
  - D11 oracle 在 aggregate（≥3 轮）；F08 需自管桥 8775 + SI；E05 oracle 断言 baseline 5173/9333（D-T5）；E07 是分析脚本（长窗在上游采集）；E10 每 tag 自起 dev + 40min arm。

### 3. 未闭合 / 残余

- live 全部未执行：16 条分片 + 3 新探针 + 4 条 override 均待下一轮；`static_verify` 仅静态 PASS。
- 不可 shard 5 条保持 BLOCKED；F16 regress = channel A；F15 `pathLeaves=0` 仍为 fixture 前置；F13/E11 需 SI 私面；E03 case61 需显式 `--sid` 且存在实例 DB。
- 设计分叉候选（未修）：D11 aggregate oracle、E05 stale baseline-port oracle。

### 4. 接续入口

- `ledger/f24_shard_static_brief.md`（16 条表 + 3 探针规格 + override + §五 live 批次）；
- `test_reports/f24gb/channelB/live/run_long_shard_offset.py`（`--list` / `--verify-static` / `--case-id ... --phase ... --execute`）；
- `test_reports/f24gb/channelB/live/case_override_v2.py`（`--self-test` / `--check`）；
- `test_reports/f24gb/f24_shard_static/static_verify.py`（8 类静态自检）。

### 5. 四锚读取

- 四锚已读: spec.md / topology.md / tasks.md / checklist.md（路径 `D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-08 全文）；note.md 同读。

### 6. 三段交接

- **(1) 工程过程**：读四锚 + briefs + chains + runners/probes + F40 README → 推导 16 长窗集合 → 实现 11 可执行 shard + 5 not_shardable → 3 新探针 → override v2 → 8 类静态自检 8/8。
- **(2) 交接状态**：**静态构建完成、live 未开始**；B2/GB1/136 未闭合；无 case 六值。
- **(3) 最终结果**：可执行分片 11 + 新探针 3 + override 4 + 静态 8/8；下一轮按 brief §五批次执行。**不宣称 PASS / V-GB-2 / 基线可信。**

---

## 2026-11-08 F24-SHARDLIVE 执行叶（live 实跑）

### 1. 做到哪里

- 四锚已读（原文）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（2026-11-08 全文）；同读 `ledger/f24_shard_static_brief.md`、`ledger/b2_run_20261108_brief.md`、`test_reports/f24gb/f24_shard_static/**`（static_verify.json 8/8）、`test_reports/_harness/README.md`。
- offset 47 领用 → dev-47（launcher 38448）→ preflight **PASS 14/14** → 经 F40 真实跑 **11 shard + 3 探针** → 精确清理 → 派生 65/136。
- 结果：**PASS 1（F12）/ FAIL 1（D10，D-T4 caveat）/ BLOCKED 1（F13）/ UNDECIDABLE 9（F01–F06 + E12/E13/E15）/ plan 2（F07/F16）**。

### 2. 为什么（诊断）

- **D-T2 ×6 已修**：`instance_dir` KeyError、StringIO reconfigure、pw_lib 9333 未绑 offset、E12/E13 path off-by-one、D10 set 序列化、D10 `{ev}` 占位；均不改 oracle，失败尝试留证。
- **fixture 障碍（未修，超写面）**：dev-47 活动会话「未绑定模型」（E12/E13 发送被阻）+ `onboarding-completed` key 恒 null（UI 实可用，D-T5 stale）→ 6 个 agent-turn 案 UNDECIDABLE，非产品红。
- **D10 FAIL**：真 oracle（LIVE1/LIVE3 false），但 80s 有界窗内 agent 仍在 reasoning，登记 D-T4，是否产品红交 lead；D10 另缺红先证（D-T1）。
- **计数**：基线用 b2_run 权威派生（非陈旧 path_status）；覆盖 PASS 73→71，严格 53→51，变化来自 D10 FAIL + 10 条 BLOCKED→UNDECIDABLE。

### 3. 未闭合 / 残余

- **B2 / GB1 / 136 均未闭合**；`mapping_verified=false`。
- 残余：实例模型绑定 / onboarding fixture（X1/X2）、D10 复核（X3）、F07 子案与 F16 d4b_live 未跑（X5）、F13 SI（X6）、observation case-id 碰撞（X4）。
- 证据：`test_reports/f24gb/w6_shardlive/**`；brief = `ledger/f24_shardlive_brief.md`。

### 4. 三段交接

- **(1) 过程**：读锚 → preflight → selfcheck 3/3 → F12 PASS → E06 UND → F02 修 3 D-T2 → F01/F03/F04/F05 fixture UND → D10 修 2 D-T2 得 FAIL → E12/E13/E15 UND → F07/F13/F16 manifest → 派生计数（校验 true）→ 清理。
- **(2) 状态**：真实六值齐；路径 32/1/16/14/2；点覆盖 71 / 严格 51。**未闭合。**
- **(3) 结果**：消除 F12；D10 FAIL（有 caveat）；无伪造 PASS；共享面 owner 不变。

### 5. 四锚读取

- 四锚已读: spec.md / topology.md / tasks.md / checklist.md（路径 `D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-08 全文）；note.md 同读。

### 6. 审查 / 裁决

- 本叶不改产品/oracle/公共契约/共享面；D-T3/D-T5 fixture 与 D-T1/D-T4 事项按纪律登记，交 GB-B / GB-LIVE lead 裁决。

---

## 2026-11-08 F24-D10 复核叶（live 裁定 + onboarding 静态设计）

### 1. 做到哪里

- 四锚已读（原文）：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（2026-11-08 全文）；同读 `ledger/{f24_shardlive_brief,f24_shard_static_brief,b2_run_20261108_brief}.md`、`w6_shardlive/**`、`test_reports/_harness/README.md`、原始 oracle `f13_t9n_e28_live.py`。
- offset 47 领用 → launch 4140 → preflight **14/14** → 经 F40 跑 **redfirst + recheck**（poll 105s）→ 主进程日志+DB 定位 → 精确清理/释放 → 写 brief + 锚点。
- **结论：B03-D10 = FAIL（产品红，确认）**；红先证闭合；onboarding 修法设计已给（静态未执行）；65/136 派生不变且未闭合。

### 2. 为什么（诊断）

- **D-T2 误读纠正**：旧探针 `lastText` 取 `blocks[0]`（thinking），把已完成误判为“仍 reasoning”；本轮 blocks=`[thinking, main_text]`、`main_text="第一步已完成"`、`t_decide=15.8s`。
- **产品红铁证**：主进程 app log 同刻 `[probe] DROPPED(settled)`（turn-listener, subagent-start, child=`ses_e46dc9c11ffe…`）+ relay `SKIPPED(active-turn)` + `Eureka stream finished`。E28 补发（`asyncio.create_task`）晚于 turn settle ⇒ registerChildSession 未执行 ⇒ 孩子 mirror 行 `parent=null/source=user`、无 governance-child 行 ⇒ DOM `暂无委派`。
- **为什么不是 UNDECIDABLE**：agent 已完成（15.8s），观测窗在完成后再保留 ~98s 仍 false；“补发 vs settle 竞态”本身是产品功能缺陷（2/2 复现），按任务判据记 FAIL。
- **onboarding**：X1 实例 agent `model=''`（D10 显式 model 故不受影响）；X2 `pw_e2lib.prepare` 硬门 `onboarding-completed=='true'`（dev 直起不置位，D-T5 stale）。修法见 `ledger/f24_d10_review_brief.md §九`；共享/产品改动=分叉候选。

### 3. 未闭合 / 残余

- **B2 / GB1 / 136 / 基线可信 均未闭合**；`mapping_verified=false`。
- X3 = D10 产品红（owner 模块0 U0 + cherry `handleSubagentStart` settle 门；本支线不改产品码）。
- X1/X2 fixture 未修（超写面/需授权）；X4 case-id 碰撞未修。
- 证据：`test_reports/f24gb/w6_d10_review/**`；brief = `ledger/f24_d10_review_brief.md`。

### 4. 三段交接

- **(1) 过程**：读锚 → 红先证 pair_ok → 领用/launch/preflight → F40 redfirst+recheck（105s）→ 时间线+t_decide/t_kernel/t_record/t_ui → 主进程日志+DB 根因 → 清理/释放 → brief。
- **(2) 状态**：D10 FAIL（产品红确认）；计数派生不变且未闭合；onboarding 设计就绪（未执行）。
- **(3) 结果**：真 oracle 证据齐（10 件+3 件）；共享面零扰动；无伪造 PASS。

### 5. 四锚读取

- 四锚已读: spec.md / topology.md / tasks.md / checklist.md（路径 `D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-08 全文）；note.md 同读。

### 6. 审查 / 裁决

- 本叶不改产品/oracle/公共契约/共享面；D-T1（已闭合）/D-T2（纠正）/D-T3/D-T5（fixture）/D-T4（竞态 caveat）登记，交 GB-B / GB-LIVE lead。

---

## 2026-11-16 GB1 静态批（组级 lead · 排除人类活测签收的并行静态任务）

### 1. 做到哪里

- **四锚已读（原文全文）**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md` + `note.md`（路径 `D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-16）。同读：`ledger/{b2_brief,b2_run_20261108_brief,f24_shard_static_brief,f24_d10_review_brief}.md`、`test_reports/_harness/README.md`、`test_reports/f24gb/**` 现状（m1/m2/channelA/static、channelB/registry、redteam/registry、w6_g1k、w6_shardlive、w6_d10_review、static_rescan_20261110）。
- 产出（`test_reports/f24gb/gb1_static_20261116/`）：`GROUP_CONTRACT.md`、`GROUP_LEDGER.md`、`gb1_status.json`、`mapping/`（GB-M1）、`channelA_static/`（GB-A1）、`b1_chain/`（GB-B1）、`rt1_schema/`（GB-RT1）、`run_wall/`（GB-RUN 初版 + GB-WALL 模板）、`live_prep.md`、`static_verify.py`、`red_first.json`、`redcheck_results.json`。
- **GB2 live 未启动**；未启 dev、未 CDP、未碰共享核 4096 / 桥 8770 / 人类 Cherry 23333；未改产品码 / f24 冻结值 / public 契约 / rules / current-note。

### 2. 结果（三值：全部未闭合）

| WP | 结果 | 关键计数 / 证据 |
|---|---|---|
| GB-M1 | 未闭合（静态复核 + §14 增量完成） | 87 既有（37 S5 + 43 M1S + 7 在飞）+ 4 新增（S5-GB-D10-01/02、B2-01/02）= 91；f24 SHA `5D26E63D…C4B0A` 匹配；append prefix_equal=true；无未标注开放项；`mapping_verified=false` |
| GB-A1 | 未闭合（入口 + schema 完成） | 34 分片（L0 9 / L1 17 / L2 8）；`--list/--plan` PASS；仅 `L0-b` smoke PASS（1.556s，10+3 件齐）；33 片未执行（写面 guard）；BLOCKED 首跑原样保留 |
| GB-B1 | 未闭合（骨架完成） | 136（B 87 + A+B 49）；65（63 复用 + 2 新增；9/14/11/16/15）；18 孤立；点基线 15 executed + 13 partial + 108 unexecuted；路径→点 47 + 18 = 65（未映射 0）；roundtrip bad=0；`mapping_source=f24-audit-constructed`、`mapping_verified=false` |
| GB-RT1 | 未闭合（schema 完成） | 98/98 schema 通过；RT-F38 53 / RT-F13 29 / RT-S5 16；REJECT 55 / CONVERGE 43；不可机判 8；`round_verdict=NOT_RUN` 全量 |
| GB-RUN | 未闭合（初版模板） | 适配器入口 + 审批门（≤120 / 120–300 / >300 / >5min）+ 三通道入口 + 护栏 |
| GB-WALL | 未闭合（模板 + 自证） | 10 件 + 3 件清单；`time_wall` 实际 schema；模板校验器在 L0-b 上 11 checks PASS |
| GB-LIVE prep | 未闭合（未执行） | offset 45/46/47/48 候选（本批未领用）；14 前置门清单；依赖/inject 调度门 |
| 组级 static_verify | 77 checks 全绿；红先证 4 变异各自命中对应断言（pair_ok=true） | `static_verify.result.json` / `static_verify.log` |

### 3. 为什么

- 本批只补**静态结构**（骨架 / 入口 / schema / 模板 / prep），不追 live；因此所有 WP 只能写「未闭合」，`mapping_verified` 保持 `false`（R-05/GN-004 未复核）。
- 骨架诚实：136 点的 `this_round` 全部 `unexecuted/not_run`；A1 只跑 1 个 smoke 证入口可执行，其余 33 片因会外写别的 WP 写面而默认 `BLOCKED(write_surface_guard)`。
- 不伪造：BLOCKED 首跑（缺审批）原样保留；RT1 全 98 案 `NOT_RUN`；GB-LIVE 明写「未执行」。

### 4. 未闭合 / 阻塞（显式）

| # | 项 | 六值/状态 | owner | 最小下一步 |
|---|---|---|---|---|
| G-1 | GB-A1 33/34 分片未执行 | 未执行（不计 verdict） | GB-A lead | 重定向 OUTDIR 或取外写授权后 `--execute` |
| G-2 | `mapping_verified=false` | 未验证 | GB-B + R-05/GN-004 | 独立复核 136↔65 + 18 孤立 |
| G-3 | 18 孤立路径 pending | 未验证 | GB-B + R-05/GN-004 | extension_mapping 或 exemption 复核 |
| G-4 | B2 路径 32/1/16/14/—2；点覆盖 71 / 严格 51 | 未闭合 | GB-B lead | GB2 未启动（不追） |
| G-5 | B03-D10 = FAIL（产品红） | FAIL | 模块0 U0 + cherry `EurekaAgentService` | 产品修复；本支线不改码 |
| G-6 | RT 98 案 `NOT_RUN` | 未执行 | GB-RT lead | GB-RT2（GB2 未启动） |
| G-7 | GB-LIVE 未执行 | 未执行 | GB-LIVE lead | 取 GB2 授权后按 prep 执行 |
| G-8 | f24 `L0-a/L0-b.txt` 历史误覆盖（D-T2/D-T3） | 登记 | GB-A lead | 不作未污染基线；本批核验 mtime 仍 2026-11-07 |

### 5. task_id 链

- GB-M1 叶：`ses_e1bd2715affeipn3A2LQoKAx3Y`
- GB-A1 叶：`ses_e1bc91cdaffeCY1sN0Lktn6I63`
- GB-B1 + GB-RT1 叶：`ses_e1bbf3b38ffeaf3T450BdUF0mx`
- 三叶均无嵌套委派；task_id 由本组 lead 从 `task` 工具结果逐字抄录。

### 6. 接续入口

- 组账：`test_reports/f24gb/gb1_static_20261116/GROUP_LEDGER.md`；状态：`gb1_status.json`；总校验：`static_verify.py`。
- 复算：`python test_reports/f24gb/gb1_static_20261116/static_verify.py`（77 checks，期望 exit 0）。
- 下一步：① GB2 授权后按 `live_prep.md` 领用 offset + preflight 14/14；② P-1/P-2 阻断处置；③ R-05/GN-004 复核 mapping_verified。

### 7. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-RT / CP-GB-WALL / CP-GB-final / B2 / 136 / 基线可信闭合。
- **GB2 live 仍不启动**；本批只完成静态结构补全。

---

## 十三、2026-11-16 D10 settle 竞态修复复跑（append-only）

> **角色**：D10 子代理归属竞态修复单元 lead（人类裁决：就地修）；**写面**：模块0 E28/ownership + cherry settle/child 登记 + 证据域 + `.trae/specs/f24-golden-baseline/**`（append）。**不宣称** B2 / GB1 / 136↔65 / 基线可信闭合。

### 1. 做到哪了

- 修复件在现码中已存在（F05-D10 组合：U0 `bus_publish_sync_fn` 同步补发 + cherry `reconcileSubagentStart` settled 兜底），本轮在现码上完成**通道 A 复跑 + live 2/2 + 两处器械修复**。
- 变更档：`.trae/documents/20261116_模块0_D10子代理归属settle竞态修复.md`（s302，已完成）。

### 2. 结果

| 项 | verdict | 证据 |
|---|---|---|
| 通道 A（F40） | **PASS 2/2**（pytest 32 passed，含新增恰一次用例 / vitest 49 passed） | `test_reports/f24/d10_settle_20261116/channelA_v2/**` |
| 红先证 | pair_ok=true（oracle sha16 `7c94417801e92dbf`） | `.../redfirst/d10_redfirst.json` |
| D10 runA（delivered） | **PASS** LIVE1/2/3=T | `.../mdlt_runA/recheck_result.json` |
| D10 runB（settled-drop） | **PASS** LIVE1/2/3=T；`DROPPED(settled)` → mirror row healed + idempotent hit | `.../mdlt_runB/recheck_result.json` + `runB_settled_path_excerpt.log` |
| 生产侧同步补发 | **live 生效**（活跃桥日志 `subagent publish(sync)`；桥由 f701a ops 19:46 重启，本单元未启停） | 活跃桥日志 |
| 恰一次 | 每轮 E28 补发 1 条、child 行 1 条 | runA/runB result |

- run1 = STALL（器械 D-T2：单次 poll eval 阻塞 >30s）、run1b = FAIL（器械 D-T5：探针读冻结旧桥日志导致 LIVE2 假红）。两者均判**器械无效**（产品侧 LIVE1/LIVE3 已 true），不计入 2/2；器械修后 runA/runB 通过。
- 墙/资源：case 最大 114.522s≤120s；whole ≤116s≤300s；stall 30s；`orphans=[]`；avail_min 6230.4MB；无 P0。清理：自起 launcher 精确 `/T /F`（29960/32872/28608/33180）；5220/9380/23380 FREE；共享 4096(15880)/8770(25864) owner 前后不变；人类 Cherry 23333 未触碰。

### 3. 残余

1. `t_decide` 仍 null（委派出现后 renderer store 瞬间 `msgN=0`；PASS 由 GREEN 判定，不影响 verdict，器械观察项）。
2. UI 标签 `Homura · Homura`（块 + 子会话行同名；DB 1 行，非双行）。
3. 新实例镜像共享核累积会话，renderer 启动后需等待 2–4 分钟再 preflight（首次曾 cdp timeout）。
4. `semantic_map.delta.md` S5-GB-D10-02 `待实现` 归 GB-B2/f27；本轮已补齐其 live 验收证据（桥新码已加载 + settled-drop 覆盖）。
5. **并发写面（非本单元写入）**：`EurekaAgentService.ts` 于 21:49:39 被其他支线改写（439081→446473 bytes，晚于 runB 21:43:31）；本单元未写/未覆盖，settle/reconcile 区段核验仍完整，vitest D10 套件 21:49:44 在改后文件 PASS；live 取自改前字节，严格最终字节复证待该支线收敛。

### 4. 接续入口

- `test_reports/f24/d10_settle_20261116/SUMMARY.json`（总账）；`adapter_redfirst|run1|run1b|runA|runB|channelA/**`（F40 10+3 件）。
- 器械变更：`test_reports/f24gb/channelB/live/d10_recheck_offset.py`（poll eval 8s；桥日志 mtime 解析 + `--bridge-log`；oracle 块未动）。

---

## 2026-11-16 D1/D3 裁决执行（GB1 组级 lead · 续接）

### 1. 做到哪里

- 四锚已读（本会话 2026-11-16 全文；本批续接，四锚未变，仅 note/tasks 由本组 append）。人类裁决：**D1=B（缓存重定向后跑 33 片）**、**D3=A（f24gb-local fixture_prepare，零产品/零共享改）**，并授权测试/启动。**GB2 全量 live 未启动。**
- D1 叶（`ses_e1b816dc3ffeDSUtybFOexLFbE`）：改造 `run_static_shards.py` 为缓存重定向放行，经 F40 跑 33 片；结果 **PASS 21 / FAIL 7 / BLOCKED 5 / UNDECIDABLE 0 / STALL 0 / TIMEOUT 0**；`L1-g` 未 spawn（需 >300s 人类授权）。
- D3 叶（`ses_e1b57f8e5ffeyKKhO677IG9fUP`）：新增 `test_reports/f24gb/channelB/live/fixture_prepare.py`；红先证 **pair_ok=true**（RED 旧 `pw_e2lib.prepare` null-key → ok=false + 反事实 AssertionError；GREEN 新 wrapper 同态 → ok=true/textarea_hits=1/onboarding_flag 记录不阻断）；负例全拒。**live UNEXECUTED**（src 并发编辑门 3 失败，未 launch/未 preflight/未领 offset）。
- 组级：`static_verify.py` **96 checks 全绿**；D1/D3 红先证 4 变异各自命中对应断言（GREEN 96/96，`red_first_d1d3.json`）。

### 2. 结果（三值：未闭合）

| 项 | 结果 |
|---|---|
| D1 33 片 | P21 / F7 / B5；单案 max 95.351s ≤120s；整批累计 817.83s；32 次 adapter run；10+3 结构校验 32/32（L1-g policy BLOCKED 仅 preflight） |
| D1 FAIL 归因 | **D-T5 并发源码漂移**：u0 路由 42!=38 / healthz `anchorD2` / `_SubmitHandler._reject_if_madoka_off` 缺失 / sessionStreamIpc.r17d5 2 failed；非本批写产品码 |
| D1 源码零写入 | `modules/模块14` 零写入；`cherry-studio-v1.9/src` before≠after（3279→3281；8 mod + 2 add）→ **FAIL(source_write_detected)**，归因并行支线在途编辑；D1 对 src 只读；21:53 复算 24s 无新增 |
| D3 | `fixture_prepare.py` 完成；red/green pair_ok；negatives_ok；live 未执行（门 3） |

### 3. 为什么

- D1=B：人类授权把 pytest/vitest/typecheck 的缓存重定向到 `test_reports/f24gb/**`，并把 `run_l1_gb/run_l2_gb` 的固定输出目录授权为测试证据写面，从而解除“一律 BLOCKED”；仍禁止写产品源码。
- D3=A：`pw_e2lib.prepare` 的 onboarding 硬门是 stale fixture（D-T5），但改共享脚本会越界；故在 f24gb 内新增 wrapper，只记录 onboarding_flag、不作硬门。
- 诚实边界：D1 的 7 FAIL 与 src 漂移是**并行批在途编辑**造成的，不能写成基线绿；D3 live 因同源并发编辑主动不执行，留 GB2。

### 4. 未闭合 / 阻塞

| # | 项 | 六值/状态 | owner | 最小下一步 |
|---|---|---|---|---|
| G-9 | 7 FAIL（u0/healthz/_reject_if_madoka_off/sessionStreamIpc） | FAIL（D-T5） | GB-A lead + 并发批协调 | 静默树（src 无写入 ≥60s）复跑受影响片 |
| G-10 | 源码零写入取证 FAIL(source_write_detected) | FAIL(attributed) | 主线程/并发支线协调 | 无并行写窗口重跑 before/after |
| G-11 | 5 BLOCKED（4×RSS + L1-g >300s） | BLOCKED | GB-A lead | 低负载窗或 1536 审批 / 人类 >300s 授权 |
| G-12 | D3 live（offset 45 E12/E13）未执行 | 未执行（不计 verdict） | GB-LIVE lead | src 静默 + GB2 授权后按 fixture 执行 |
| G-13 | `mapping_verified=false` / 18 孤立 | 未验证 | GB-B + R-05/GN-004 | 维持前批 |

### 5. 接续入口

- D1：`channelA_static/{execution_status.json,summary.json,time_wall_batch.json,D1B_REPORT.md,source_no_write.json}`；复算 `python test_reports/f24gb/gb1_static_20261116/static_verify.py`。
- D3：`test_reports/f24gb/channelB/live/fixture_prepare.py`；`d3_fixture/{red_first.json,live_gate.json,fixture_report.md}`；复算 `python test_reports/f24gb/channelB/live/fixture_prepare.py --red-first --out test_reports/f24gb/gb1_static_20261116/d3_fixture`。
- 组账：`GROUP_LEDGER.md §七`；状态：`gb1_status.json`（`d1_d3` 段）。

### 6. task_id 链

- D1 叶：`ses_e1b816dc3ffeDSUtybFOexLFbE`
- D3 叶：`ses_e1b57f8e5ffeyKKhO677IG9fUP`
- 均无嵌套；由本组 lead 从 `task` 工具结果逐字抄录。

### 7. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-RT / CP-GB-final / B2 / 136 / 基线可信闭合。
- **GB2 全量 live 未启动**；D1 的 7 FAIL 与 src 漂移按 D-T5 登记，须静默树复跑；D3 live 留 GB2。

---

## 2026-11-16 静默窗复证（GB1 组级 lead · 续接）

### 1. 做到哪里

- 四锚已读（本会话 2026-11-16 全文；本批续接，四锚未变）。本批只做「静默窗复证」：复跑 7 个 FAIL 片 + 重做源码零写入 + 可选 L1-g 拆分；**不启动 GB2、不跑 D3 live**。
- 唯一子叶（`ses_e1b47c78bffeT2CsFce8HfA1dv`）：静默门 → 7 片经 F40 复跑 → 逐片源码快检 → after 全量哈希 → L1-g 3 等分探测。
- 组级：`static_verify.py` **105 checks 全绿**；静默窗红先证 4 变异各自命中（GREEN 105/105，`red_first_quiet.json`）。

### 2. 结果

| 项 | 结果 |
|---|---|
| 7 片复跑 | **全部 FAIL**（P21/F7/B5 维持）；wall 10.50–36.75s（≤120s）；证据 `evidence/<id>_quiet*`，原证据未覆盖 |
| 归因 | **全部 D-T5**（源码/契约先行变更，测试未跟）：u0 `_ROUTES` 42 / `payload['anchorD2']`；`_BridgeHandler._reject_if_madoka_off` 源码在而测试 stub 缺；`public/schema/CHANGELOG` 2026-11-16 MAJOR 删 `审查_结论`/`gn004_review_conclusion`；`madoka_orchestrator` 对 GN-004 `raise ValueError`；`sessionStreamIpc` mock 缺 `onTerminalRecordProduced`。**无产品红证据** |
| 源码零写入 | **PASS(no_source_write)**：cherry src 3283 files 与 modules/模块14 648 files before==after（总 `fcd86f77…`），changed=0；静默门 cherry 979s / modules14 4016s；8/8 片后快检未 abort；上轮 FAIL 记录保留于 `source_no_write_d1b.json` |
| L1-g 拆分 | 3 个 sub-shard（1:45 / 46:90 / 91:135，est 600s/片）→ **3/3 BLOCKED(needs_human_approval_gt300)，未 spawn**；最小可行 = 7×20 files ≈267s/片 + 1536MB 例外（`L1G_SPLIT.md`） |
| 资源 | avail_min **7747.9MB**；child RSS 峰值 **1044.3MB**（仅 L2-d-1 attempt1 → BLOCKED）；adapter ≤29.4MB；orphans=[] |
| 共享面 | 4096 / 8770 只读未变；人类 Cherry 23333 未运行/未触；未启 dev |

### 3. 为什么

- 静默窗复跑是区分「并行漂移」与「真实基线红」的唯一手段：src 静默 979s、8/8 快检无新写，7 片仍 FAIL → 说明失败来自**源码/契约先行变更而测试未跟**（D-T5），不是并行批时序噪声，也不是本批探针写入。
- L1-g 不得以 3 等分硬跑：est 600s > 300s 墙；按 300s 反推最小 7×20 片，且 renderer-browser RSS 仍需 1536MB 例外；本批不申请豁免，留人类/GB2 决策。

### 4. 未闭合 / 阻塞

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| Q-1 | 7 FAIL（D-T5） | FAIL | GB-A lead + 对应 test owner | 更新 stale 测试/契约（属测试变更，须重新红先证），而非改产品 |
| Q-2 | L1-b-1 / L1-c-1 / L1-e-1 / R0-Fva | BLOCKED(rss) | GB-A lead | 低负载窗；不得升 RSS 超例外 |
| Q-3 | L1-g | BLOCKED(>300s) | GB-A lead / 人类 | 7×20 分片 + 1536 例外审批（两条件） |
| Q-4 | D3 live | 未执行 | GB-LIVE lead | GB2 授权后执行 |
| Q-5 | mapping_verified / 18 孤立 | 未验证 | GB-B + R-05/GN-004 | 维持 |

### 5. 接续入口

- 7 片证据：`channelA_static/evidence/<id>_quiet*`；`execution_status.json.quiet_rerun`；`summary.json`。
- 源码证明：`source_no_write.json.quiet_window` + `quiescent_gate.json` + `quiet_window_checks.jsonl`。
- L1-g：`L1G_SPLIT.md` + `execution_status.json.l1g_split`。
- 复算：`python test_reports/f24gb/gb1_static_20261116/static_verify.py`（105 checks）。

### 6. task_id 链

- 静默窗复证叶：`ses_e1b47c78bffeT2CsFce8HfA1dv`（无嵌套；由组 lead 逐字抄录）。

### 7. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。
- 源码零写入已转为 **PASS(no_source_write)**；7 FAIL 仍以 D-T5 登记，须由对应 test owner 更新 stale 测试后复跑；L1-g 拆分与 RSS 例外均未获批，保持 BLOCKED。

---

## 十四、2026-11-16 22:16-22:42 D10 最终字节复证（append-only）

> **角色**：D10 修复单元 lead（续批）。**写面**：`test_reports/f24/**` + `.trae/specs/f24-golden-baseline/**`（append）。**本批只验不改产品源码**。**不宣称** B2 / GB1 / 136↔65 / 基线可信闭合。

### 1. 最终字节

- `EurekaAgentService.ts` sha256 = `ce867b06a1b6a611c669a5b1e9a8de86a0992a4c511456f1c80ea4cc7529f8cc`，bytes=447518，mtime `22:05:09`；22:16:57 / 22:20 / 22:40:26 三次取哈希一致（最终字节静默窗成立）。
- settle 分支（1741–1758 `settled` → `reconcileSubagentStart`）、`reconcileSubagentStart`（3425–3442）、`broadcastSessionsListChanged`（3435）**均在**；child 登记路径 `SessionService.registerChildSession`（sha256 `5df6e481…`，mtime 18:32）**完整**。
- 片段与清单：`test_reports/f24/d10_settle_20261116/final_bytes/{FINAL_BYTES.json,settle_branch_excerpt.txt,reconcileSubagentStart_excerpt.txt,registerChildSession_excerpt.txt}`。

### 2. 单测（最终字节上）

- U0 pytest：**32 passed**；cherry vitest（d10SettledReconcile / delegationBackfill / timing）：**3 files / 49 tests passed**；红先证 pair_ok=true（oracle sha16 未变）。

### 3. D10 live（最终字节，offset 47）

| run | verdict | 路径 | 关键读数 |
|---|---|---|---|
| runA | **PASS** | delivered | LIVE1/2/3=T；t_record/t_ui=11.93 |
| runB | **PASS** | delivered | LIVE1/2/3=T；t_record=9.19 |
| runC | BLOCKED(resource) | — | avail_min=6140.3MB<6144 地板；非产品红，不计 |
| runD | **PASS** | delivered | LIVE1/2/3=T；t_record=8.64 |
| runE | **PASS** | **settled-drop 覆盖** | `DROPPED(settled)`(child `ses_e1b34523…`) → mirror row healed(child `session_1794839916001` / parent `session_1794839912330`) → `idempotent hit`；t_record=9.02 |

- 结论：**最终字节上 live 4/4 有效轮 PASS，其中 runE 覆盖 settled-drop**（满足“2/2 PASS 含 settled-drop 覆盖轮”）；E28 补发每轮 1 条、child 行 1 条。
- 证据：`test_reports/f24/d10_settle_20261116/final_bytes/SUMMARY_final_bytes.json` + `adapter_{channelA,redfirst,runA,runB,runC,runD,runE}/**` + `runE_settled_path_excerpt.log`。

### 4. 墙 / 资源 / 清理

- case 最大 115.135s≤120s；whole ≤240s 配置；stall 30s；有效轮 `orphans=[]`；adapter RSS ≤27.6MB、child RSS ≤542MB；有效轮 avail_min ≥8032MB。
- 自起 launcher 精确 `/T /F`（33212/29136/5972/10740/10872）；5220/9380/23380 全 FREE；共享 4096(15880)/8770(25864) owner 前后不变；人类 Cherry 23333 未触碰；共享面未重启。

### 5. 残余

1. runC 为资源门 BLOCKED（系统 avail 瞬时 6140.3MB），非产品红；已用 runD/runE 续证。
2. `t_decide` 仍 null（renderer store 在委派后瞬时 `msgN=0`）；PASS 由 oracle GREEN 判定，不受影响。
3. UI 标签 `Homura · Homura`（块 + 子会话行同名；DB 恰 1 行）。
4. 共享 cherry 源码可能继续被并行支线改动；本批哈希静默窗内稳定，若再变需按本批流程复证。

---

## 2026-11-18 L1-g 7 片（1536 例外 · GB1 组级 lead · 续接）

### 1. 做到哪里

- 四锚已读（本会话 2026-11-16 全文；本批续接，四锚未变）。人类裁决「应跑尽跑」：只跑 `L1-g` renderer-browser 7 片（20 文件/片）+ **1536MB 重载例外**；不启动 GB2 全量、不跑 D3 live、不跑 4 个 RSS BLOCKED。
- 唯一子叶（`ses_e1303af31ffeh3TOFPidkFHO2C`）：改 `run_static_shards.py` 为 `L1-g-p1..p7`（父 `L1-g` 保留）→ 逐片经 F40（`--rss-limit-mb 1536 --approved-overrun --approval-ref f24-L1G-20261116`）→ 逐片证据 10+3 → 源码轻量核对。
- 组级：`static_verify.py` **116 checks 全绿**；L1-g 红先证 5 变异各自命中（GREEN 116/116，`red_first_l1g.json`）。

### 2. 结果

| shard | files | 六值 | wall_s | RSS MB |
|---|---:|---|---:|---:|
| p1 | 20 | FAIL | 240.635 | 1405.5 |
| p2 | 20 | BLOCKED | 154.927 | 1592.4 |
| p3 | 20 | BLOCKED | 12.545 | 1566.5 |
| p4 | 20 | BLOCKED | 24.565 | 1667.3 |
| p5 | 20 | BLOCKED | 20.883 | 1586.2 |
| p6 | 20 | PASS | 187.959 | 1244.1 |
| p7 | 15 | FAIL | 117.375 | 1081.6 |

- L1-g 计数：**P1/F2/B4/U0/S0/T0**；无 >300s、无 TIMEOUT/STALL；4 片越 1536 → BLOCKED，未升上限。
- 覆盖 **70/135 文件**，剩 **65** 未执行（p2/p3/p4/p5 因 RSS 中止）。
- 主 33 片计数不变：**P21/F7/B5**；父 `L1-g` 仍 BLOCKED；合并视图 39 单元 = **P22/F9/B8**。
- FAIL 归因：p1 `AgentChat.test.tsx` 场景4 `interruptGovernanceChild=0`（preload cluster actions unavailable；候选 D-T2/D-T3 或 D-T5，不判产品红）；p7 `Fva2B3` 已知 intentional red + `R3GovernanceGroup` 字段形状 7≠6（D-T5 候选）。

### 3. 为什么

- 1536 例外能跑通 p1/p6/p7 三片（其中 p6 PASS），但 p2–p5 在运行期仍达 1566–1667MB → 1536 不足；**不得改写为 PASS，也不得升高上限**（2048 需人类呈裁）。
- 20 文件/片的墙实测 12.5–240.6s，均 <300s；说明拆分粒度可行，剩余瓶颈是 RSS 而非时间。

### 4. 未闭合 / 阻塞

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| L-1 | p2/p3/p4/p5（1536 仍越线，65 文件未执行） | BLOCKED(rss_1536_insufficient) | GB-A lead / 人类 | 2048 审批（主线程呈裁）或进一步降文件数 |
| L-2 | p1 FAIL（场景4 委派中断） | FAIL（候选 D-T2/D-T3/D-T5） | GB-A lead + test owner | 器械/夹具复核后再判 |
| L-3 | p7 FAIL（Fva2B3 known-red + R3 字段形状） | FAIL（D-T5 候选） | GB-A lead + f34/f27 test owner | 更新 stale 断言或 V-GB-2 |
| L-4 | 4 个 RSS BLOCKED（L1-b-1/c-1/e-1/R0-Fva） | BLOCKED | GB-A lead | 2048 呈裁；本批不跑 |
| L-5 | vitest 截图产物写入 cherry `src/**/__screenshots__`（1 added + 1 modified） | changed=3(attribution) | GB-A lead | screenshot 输出重定向/排除；modules14 零变化 |
| L-6 | 7 FAIL（D-T5，前批）+ D3 live | 未闭合 | 各自 owner | 维持 |

### 5. 接续入口

- 证据：`channelA_static/evidence/L1-g-p1..p7_l1g/**`；`execution_status.json.l1g_split`；`summary.json.l1g_split`；`L1G_SPLIT.md`；`D1B_REPORT.md`。
- 源码核对：`channelA_static/l1g_source_check.json`。
- 复算：`python test_reports/f24gb/gb1_static_20261116/static_verify.py`（116 checks）。

### 6. task_id 链

- L1-g 执行叶：`ses_e1303af31ffeh3TOFPidkFHO2C`（无嵌套；由组 lead 逐字抄录）。

### 7. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。
- 1536 例外下 7 片中 3 片真实执行（1 PASS / 2 FAIL）、4 片因 RSS 越线 BLOCKED；剩余 65 文件与 2048 例外均需人类裁决。

---

## 2026-11-18 L1-g p2–p5 · 2048 永久例外（GB1 组级 lead · 续接）

### 1. 做到哪里

- 四锚已读（本会话 2026-11-16 全文；本批续接，四锚未变）。人类**永久批准 2048MB**（renderer-browser 重载）；本批只跑 `L1-g-p2/p3/p4/p5`（不启动 GB2 全量）。
- 唯一子叶（`ses_e12d1b26affe9W005LCpvV5Fcd`）：`--rss-limit-mb 2048 --approval-ref f24-L1G-2048-PERMANENT-20261116` 逐片经 F40；另对 p1/p7 做归因复核（不修）。
- 组级：`static_verify.py` **118 checks 全绿**；2048 批红先证 5 变异各自命中（GREEN 118/118，`red_first_2048.json`）。

### 2. 结果

| shard | attempt | files | 六值 | wall_s | RSS MB |
|---|---|---|---:|---|---:|---:|
| p2 | 2048 | 19/20 | FAIL | 296.573 | 1804.8 |
| p3 | 2048 | 18/20 | FAIL | 297.158 | 1913.0 |
| p4 | 2048 | 20/20 | **PASS** | 251.152 | 1993.7 |
| p5 | 2048 | 20/20 | **PASS** | 232.896 | 1674.2 |

- **无超 2048、无 >300s、无 TIMEOUT/STALL**；p2/p3 为 inner runner 295s shim 超时（exit=4），记 FAIL 并标注，不写成 PASS/TIMEOUT。
- L1-g 最新：**P3 / F4 / B0**（p4/p5 转 PASS）；1536 旧计数 **P1/F2/B4** 保留；2048 attempt **P2/F2/B0**。
- 文件覆盖 **135/135**（p2 19、p3 18 被 shim 截断）。
- **合并视图 = 39 单元：P24 / F11 / B4**（父 L1-g 展开为 7 子片；叶子报 40/B5 属重复计数，已纠正）。

### 3. 为什么

- 2048 足以覆盖 p4/p5（RSS 1993.7/1674.2）并跑满 20/20；p2/p3 的瓶颈从 RSS 变为**时间**（295s shim），不是内存。
- p2/p3 的 4 个新红（ClusterTreeStateIntegration / Trigger r9intent / Trigger / UsageReuse r9e2e）仅登记，未判产品红；需 test owner 复核（可能同类 D-T5）。

### 4. p1 / p7 归因（不修）

- **p1 = D-T5 主候选（+D-T2）**：产品已切 `terminateNode`（`AgentChat.tsx:966-984`、`useClusterTreeActions.ts:190-198/213-219`），真实 preload 有 `clusterTerminateNode`（`preload/index.ts:879`）；测试仍断言旧 `interruptGovernanceChild` 且 mock 缺该面。
- **p7-Fva2B3 = 已知 intentional red**（`known_diffs_final.md:12-15`，owner 模块4/模块0）。
- **p7-R3 = D-T5**：module12 权威测试已含 `entry`（`R3GovernanceGroup.r3.test.ts:199`，证据 PASS）；cherry 镜像 stale（`cherry...:196-205`）。
- 证据：`P1_P7_ATTRIBUTION.md`。

### 5. 未闭合 / 阻塞

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| M-1 | p2/p3（19/20、18/20；各 1/3 红；295s shim） | FAIL | GB-A lead + test owner | 复核新红（D-T5 候选）；必要时按文件再拆 |
| M-2 | p1（D-T5+D-T2） | FAIL | GB-A lead + test owner | 更新测试 mock/断言到 `terminateNode` |
| M-3 | p7（Fva2B3 known-red + R3 stale） | FAIL | f34/f27/module12 | 更新 cherry 镜像断言或 V-GB-2 |
| M-4 | 4 个 RSS BLOCKED（L1-b-1/c-1/e-1/R0-Fva） | BLOCKED | GB-A lead | 2048 已批但本批未跑；下一批可尝试 |
| M-5 | 源码核对 changed=9（截图/他线） | attribution | GB-A lead | 截图输出重定向 |
| M-6 | 7 静默窗 FAIL（D-T5）+ D3 live | 未闭合 | 各自 owner | 维持 |

### 6. 接续入口

- 证据：`channelA_static/evidence/L1-g-p2..p5_l1g2048/**`；`execution_status.json.l1g_split`（`counts` / `counts_1536` / `attempt_2048` / `sub_shards_latest`）；`summary.json.l1g_split`；`l1g_run_summary_2048.json`；`P1_P7_ATTRIBUTION.md`；`l1g_source_check_2048.json`。
- 复算：`python test_reports/f24gb/gb1_static_20261116/static_verify.py`（118 checks）。

### 7. task_id 链

- L1-g 2048 叶：`ses_e12d1b26affe9W005LCpvV5Fcd`（无嵌套；由组 lead 逐字抄录）。

### 8. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。
- L1-g 7 片在 2048 下已无 RSS 阻塞；剩余为 p1/p2/p3/p7 的 FAIL（D-T5 候选 / known-red）与 4 个其他 RSS BLOCKED（本批未跑）。

---

## 十五、2026-11-18 GB2 Wave1（GB2 lead · append-only）

### 1. 做到哪里

- 四锚已读（原文全文：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`，`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-18 14:40–14:50）+ note 同读；组级契约 `test_reports/f24gb/gb2_20261116/wave1/GROUP_CONTRACT.md`。
- 人类裁决：GB2 开；允许 1–2 个 dev 实例并行 live；速度/进度第一；CPU/内存 <80% 前尽可能推进；不重启共享核/桥、不碰人类 Cherry。
- 两叶并行：L-A2B2（offset 45，A2 L3–L5 + B2 抽样）、L-RT2（offset 46，RT2 前批）。共享面只读 attach，owner 前后不变；两实例端口已释放。

### 2. 结果

| 叶 | actual task_id | 结果 |
|---|---|---|
| L-A2B2 | `ses_e12995556ffe07jtUNflFNtgWD` | A2：PASS 1 / FAIL 1(caveated) / BLOCKED 5；B2 抽样 6 点（2 器械 PASS / 3 UND / 1 FAIL(caveated)） |
| L-RT2 | `ses_e12990815ffeI4vGdMVOblStYB` | 22 案：PASS 1 / UND 19 / BLOCKED 1 / FAIL 0；RT-F38 replay 套件 PASS（registry 53 案 45P+8U 历史基线） |

- A2：L3-a PASS；L3-b/c、L5-b `BLOCKED(resource_rss_high)`（child 1001.7–1094.6MB >1024）；L4-g1..g3 `BLOCKED(D-T5)`（prokaryon `/session` dict）；L5-a `FAIL(caveated)`（kernel kill/restart PASS、bridge 投影重建 FAIL、断言形态待归因）；L5-c `BLOCKED(si_not_provisioned)`。
- B2 抽样 6 点（目标 10–20，缺口根因 = 实例 agent `model=''`）：session-core / todo-g2 `UNDECIDABLE(D-T3)`；d10-delegate `FAIL(caveated)`（t_decide 95.4s，LIVE1/2/3=false，**与 11-16 最终字节 4/4 PASS 冲突**，复跑前不判产品红）；e12/e13 器械 PASS（live 未跑）；e15 设计 UND。
- RT2：RT-S5-16 PASS（forged_green 拒绝）；19 案 UNDECIDABLE 根因 = prokaryon 查询面（record/undo/HSG/idempotency/cluster-tree）双源 404 ABSENT、安全夹具/双 offset 窗口不可得；RT-S5-15 BLOCKED(D-T5)；RT-S5-14 UND(D-T4)。

### 3. 为什么（诊断）

- **前置门解析器 stale（D-T5）**：`preflight_offset.py` / `live_ports.resolve` 期望 legacy 4096，实际 prokaryon 23336 → 原始 preflight 12/14 或更差；两叶各自建 runtime-derived shim（**判据不变**），red-first pair_ok 后 14/14。共享脚本未改。
- **共享 madoka 态竞态（D-T4/D-T3）**：他路分支把共享 `madoka_state` 翻到 chatbox（14:55/15:03 事件）→ 503 `madoka_inactive`；A2 用 `EUREKA_MADOKA_STATE_PATH` 隔离 eureka fixture 后消除。
- **A2 L3 资源**：fixture 隔离后可进治理+subagent，但 child RSS 1.0–1.1GB >1024 → 按门 BLOCKED；1536/2048 现仅限 renderer-browser / web typecheck，未自行升。
- **RT2 大面积 UND 的性质**：不是产品红，也不构成防御成立；是**观测面缺失**（oracle 查询面不备）。

### 4. 未闭合 / 阻塞

| # | 项 | 六值 | owner | 最小下一步 |
|---|---|---|---|---|
| W1-1 | A2 L3-b/c、L5-b | BLOCKED(resource) | GB-A lead / 人类 | 资源门类别裁定或再拆 |
| W1-2 | A2 L4 g1–g3 | BLOCKED(D-T5) | GB-A lead | 探针兼容 prokaryon dict（重红先证） |
| W1-3 | A2 L5-a | FAIL(caveated) | GB-A + L5 owner | 干净态复跑 + 断言归因 |
| W1-4 | A2 L5-c | BLOCKED(si) | GB-LIVE lead | 配给 24096/28770 |
| W1-5 | B2 抽样仅 6 点 | 未执行 | GB-B lead | 修实例 model 绑定后补至 10–20 |
| W1-6 | D10 冲突（FAIL vs 11-16 PASS） | FAIL(caveated) | f39/f27 + GB-B | 绑模型 + 干净窗口复跑 |
| W1-7 | RT2 19 UND | UNDECIDABLE | 模块0/2/3/5 + GB-RT | 补/适配查询面与安全夹具 |
| W1-8 | RT-S5-15 | BLOCKED(D-T5) | GB-RT | oracle 适配 prokaryon 镜像 |
| W1-9 | 前置门 stale | D-T5 器械 | GB-LIVE | 升级 `preflight_offset.py`（重红先证） |
| W1-10 | **事故 I-1** | 流程事故 | GB-B | `channelB/live/evidence/b2-session-core/{probe_result.json,progress_local.txt}` 被 15:20 覆盖（11-07 round-1 丢失）；append-only 违规，不得当未污染基线 |

### 5. 独立核验（主线程）

- 45 个 case 目录 9/9 件齐（incomplete=0）；`summary.json` 37 份；a2 309 files / rt2 457 files；`orphans=[]`。
- 端口：5218/5219/9378/9379/23378/23379 FREE；核 23336=9712 / 桥 8770=28480 / 人类 Cherry 23333=19856 前后一致。

### 6. 三段交接

- **(1) 过程**：四锚读取 → 组级契约 → 两叶并行（45/46）→ 前置门（shim 后 14/14）→ A2 逐片 / B2 抽样 / RT2 22 案 → 逐案 10+3 → 精确清理 → 收口。
- **(2) 状态**：**未闭合**；A2 1 PASS；B2 6 点抽样；RT2 1 PASS/19 UND/1 BLOCKED。
- **(3) 结果**：见 `test_reports/f24gb/gb2_20261116/wave1/WAVE1_SUMMARY.md`；不宣称任何支线级闭合。

---

## 2026-11-18 GB2 Wave1 · L-RT2 叶（offset 46，append-only）

### 1. 做到哪里

- 四锚已读（原文全文，`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-18 14:45–14:50）：spec.md / topology.md / tasks.md / checklist.md + note.md；同读 `wave1/GROUP_CONTRACT.md`、`live_prep.md`、`_harness/README.md`、`ledger/{rt1_brief,rt2_brief}.md`、`redteam/live/SUMMARY.md`、`registry/cases.json`。
- offset 46 启动成功（无 fallback；5219 IPv4 bind 现可用）。两处环境级陈旧件（D-T3/D-T5）：own bridge sidecar（4096→23336，备份保留；共享桥未重启）、preflight legacy-kernel 期望（叶内 shim，判据不变，红先证 pair_ok）。原始 preflight 12/14，shim 14/14 PASS。
- 7 run / 22 case（21 live + F38 replay 53 registry 案），经 F40，10+3 件齐；单案 max 22.0s；无 STALL/TIMEOUT。

### 2. 结果（六值）

- 个体 21 live：PASS 1（RT-S5-16）/ UNDECIDABLE 20；另 RT-S5-15 登记 BLOCKED（D-T5 三源前提失效，不执行以免假红）。
- RT-F38 replay：PASS 45 / UNDECIDABLE 8（registry 不可机判）；suite 真实 RED/GREEN，registry 交叉核对 missing=[]。
- 合计 74：PASS 46 / FAIL 0 / BLOCKED 1 / UNDECIDABLE 27。
- 关键读数：S5-14 真实 UI eureka→chatbox 成功、chatbox→eureka 15s 未恢复（2 窗口复现；D-T4，不判产品红）；实际 kernel 23336 上 record/URSL/HSG/idempotency 全 404（补证）。

### 3. 未闭合 / 阻塞

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| RT2-1 | RT-S5-15 | BLOCKED(D-T5) | GB-RT lead | oracle 适配 prokaryon 镜像/实例归属 |
| RT2-2 | RT-S5-14 restore | UNDECIDABLE(D-T4) | 模块3/f26 | 区分产品/时序 |
| RT2-3 | S5 13 案查询面/夹具 | UNDECIDABLE | 模块0/2/3/5 + f13/f39 | 查询面/安全夹具/≥2 owned offset |
| RT2-4 | F13 6 案 | UNDECIDABLE | f13/f39/f27/f34 | 重型 live 器械 |
| RT2-5 | F38 8 案 | UNDECIDABLE | f38 CUI | git/550k/重启/CDP 注入窗口 |

### 4. 清理 / 声明

- 自有树 `taskkill /PID 32756 /T /F`；5219/9379/23379 FREE；共享 8770(28480)/23336(9712)/23333(19856) 前后不变；未触 dev-45/47/58。
- **不宣称** RT2 / C-GB-3 / GB1 / B2 / 136 / 基线闭合；未把 BLOCKED/UNDECIDABLE 写成 PASS。证据 = `test_reports/f24gb/gb2_20261116/wave1/rt2/**`。


---

## 2026-11-18 RSS-4 @2048 + p2/p3 补齐（GB1 组级 lead · 续接）

### 1. 做到哪里

- 四锚已读（本会话 2026-11-16 全文；本批续接，四锚未变）。本批：① 4 个 RSS BLOCKED 片 @2048；② p2/p3 被 295s shim 截断的文件补跑。**不启动 GB2**。
- 唯一子叶（`ses_e129ce409ffeQQNmKq0RaLUuQz`）：逐片经 F40（`--rss-limit-mb 2048 --approval-ref f24-L1G-2048-PERMANENT-20261116`），新证据 tag `rss2048`；补齐用 `--slice i:i` 单文件。
- 组级：`static_verify.py` **131 checks 全绿**；红先证 6 变异各自命中（GREEN 131/131，`red_first_rss4.json`）；叶自检 `rss4_verify.json` 52/52。

### 2. 结果

| shard | 六值 | wall_s | RSS MB | 备注 |
|---|---|---|---:|---:|---|
| L1-b-1 | **BLOCKED** | 7.034 | 2080.3 (+30.9) | `rss_2048_insufficient` |
| L1-c-1 | **FAIL** | 296.565 | 1831.953 | inner 295s shim 超时（exit=4），非 RSS |
| L1-e-1 | **BLOCKED** | 9.134 | 2030.2 (+30.9) | `rss_2048_insufficient` |
| R0/Fva-6tests | **FAIL** | 6.343 | 878.309 | known-red（Fva2B3 ×2；其余 3 文件 30 tests 绿） |

- p2/p3 缺失：`L1-g-40`、`L1-g-59`、`L1-g-60`；单跑 **PASS/PASS/PASS**；`files_completed` p2/p3 = **20/20**；slice verdict 仍 FAIL（p2 `L1-g-39`；p3 41/43/47）。
- **覆盖 135/135 达成**。
- 计数：主 33 = **P21/F9/B3**；L1-g 7 = **P3/F4/B0**；合并 39 = **P24/F13/B2**。
- `entries` 已校齐（4 个 RSS 片顶层 verdict 更新到最新；旧 attempt 存 `attempt_initial`）。

### 3. 为什么

- 2048 仍不足 L1-b-1/L1-e-1（child 2080/2030 + adapter ~31）；按纪律 `BLOCKED`，不升上限、不改写 PASS。
- L1-c-1 的瓶颈是时间（295s shim）而非内存；与 p2/p3 同类，记为 inner timeout。
- R0/Fva 是已知 intentional red（`known_diffs_final.md`），只登记 known-red，不判产品红。

### 4. 未闭合 / 阻塞

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| N-1 | L1-b-1 / L1-e-1（2048 仍越线） | BLOCKED | 人类/GB-A lead | 需 >2048 或进一步拆分文件 |
| N-2 | L1-c-1（inner 295s shim） | FAIL(inner_timeout) | GB-A lead | 拆更小片或放宽 inner shim（需人工确认口径） |
| N-3 | p1/p2/p3/p7 FAIL（D-T5/known-red） | FAIL | test owner | 更新 stale 断言/镜像 |
| N-4 | R0 inner.log 被重写、未备份 | D-T2 | GB-A lead | 修 shard 输出路径（去硬编码） |
| N-5 | 截图产物写 src | attribution | GB-A lead | screenshot 输出重定向 |
| N-6 | 7 静默窗 FAIL + D3 live | 未闭合 | 各自 owner | 维持 |

### 5. 接续入口

- 证据：`channelA_static/evidence/{L1-b-1,L1-c-1,L1-e-1,R0_Fva-6tests}_rss2048/**`；`evidence/L1-g-p2x_l1g2048/**`、`p3x`、`p3y`；`execution_status.json`（entries + l1g_split.completion）；`summary.json`；`rss4_verify.json`；`l1g_source_check_rss4.json`。
- 复算：`python test_reports/f24gb/gb1_static_20261116/static_verify.py`（131 checks）。

### 6. task_id 链

- RSS-4 + 补齐叶：`ses_e129ce409ffeQQNmKq0RaLUuQz`（无嵌套；由组 lead 逐字抄录）。

### 7. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。
- 135/135 文件覆盖已达成（部分为红/known-red）；L1-b-1/L1-e-1 仍受 2048 限制，需人类裁决是否再升或拆分。

---

## 2026-11-18 GB2 Wave1 · L-A2B2（offset 45）· A2 + B2 抽样

### 1. 做到哪里

- **四锚已读**：`spec.md` / `topology.md` / `tasks.md` / `checklist.md`（`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-18 14:45–14:50 全文）+ `note.md`；同读 `gb1_static_20261116/live_prep.md`、`wave1/GROUP_CONTRACT.md`、`_harness/README.md`、`ledger/{b2_brief,f24_shardlive_brief,f24_d10_review_brief}.md`、`live_window/README.md`。
- offset 45 拉起（本地只读侧车修正 dev-45 遗留 4096 侧车）→ 前置门 **14/14 PASS**（WinMemoryCleaner 后 avail 10326MB）。
- A2：L3-a/b/c、L4-g1/g2/g3、L5-a/b 经 F40（`--approved-overrun --approval-ref f24gb-w1-20261118`）；L5-c 登记 SI 缺口。
- B2：6 点冒烟（session-core、todo-g2、d10-delegate、e12/e13/e15 器械自检）。
- 收尾：`taskkill /PID 27516|30112 /T /F`（自起 launcher 树）；三口 FREE；共享 23336(9712)/8770(28480)/23333(19856) 不变；offset 45 释放。

### 2. 结果（六值；详情 `test_reports/f24gb/gb2_20261116/wave1/a2/A2_REPORT.md`）

- **PASS**：L3-a（1 passed，wall 21.6s）；E12/E13 器械自检。
- **BLOCKED(resource_rss_high)**：L3-b（child 1001.7/1013.6MB）、L3-c（1094.6MB @87s）、L5-b（1006.5MB @82s）。
- **BLOCKED(D-T5)**：L4-g1/g2/g3（`locate_session` 假设 `/session` 为 list，prokaryon 返回 dict）。
- **BLOCKED(si_not_provisioned)**：L5-c。
- **FAIL**：L5-a（bridge 投影重建；断言形态与基线不同 → caveated，不判新产品红）；B2S-d10-delegate（t_decide 95.4s，LIVE1/2/3 false；无绑定 model 环境，caveated）。
- **UNDECIDABLE**：B2S-session-core / todo-g2（D-T3：`Eureka session has no bound model`，核侧 nonce 缺）；B2S-e15（设计恒 UNDECIDABLE）。

### 3. 为什么（诊断）

- **dev-45 无法直起**的根因是侧车 stale（`kernelBaseUrl=http://127.0.0.1:4096`，mtime 2026-11-09）而 live 桥指向 23336；start_dev F701 guard fail-loud 正确。修法 = 本地只读侧车（不写共享）。
- **`live_ports.resolve` 方言缺陷**：kernel 期望 4096，遇到 23336 即整体回退，导致「端口/核 API」假红——这是 D-T5，不是产品缺陷。
- **madoka_state 共享态竞态**：事件显示 14:55:59 eureka→chatbox、14:56:42→eureka、15:03:50→chatbox（actor=ui，他支线/他人 UI）。集成测试桥因此 503 `madoka_inactive`。以 `EUREKA_MADOKA_STATE_PATH` 隔离 fixture（属测试 fixture 隔离，非放宽 oracle）。
- **私有核类测试的真实瓶颈是内存**：隔离后 L3-b/L3-c 都跑到治理 + subagent 环，child 树过 1GB——资源门类别未覆盖此类（1536/2048 例外仅 renderer-browser/web typecheck），故 `BLOCKED` 是诚实登记。
- **B2 覆盖面受限的根因是 X1**：实例 eureka agent/session 无绑定 model；两次消除（DB 绑 `provider/model` 字符串 → UI 报 `Not a valid Agents array` 并已回滚；重启无效）留证 `a2_evidence/fixture/model_bind_dev45.json`。D10 探针走显式 model 才能跑（故它能到 8 环）。

### 4. 未闭合 / 下一步

| # | 项 | 六值 | owner | 最小下一步 |
|---|---|---|---|---|
| A-1 | L3-b/L3-c/L5-b RSS >1GB | BLOCKED(resource) | GB-A lead / 人类 | 资源门类别裁定或进一步拆分 |
| A-2 | L4 探针 prokaryon 契约 | BLOCKED(D-T5) | GB-A lead | `locate_session` 兼容 dict（须重红先证） |
| A-3 | L5-a 断言形态 | FAIL(caveated) | GB-A lead + f24 L5 owner | 干净 madoka 态复跑 |
| A-4 | L5-c SI | BLOCKED(si_not_provisioned) | GB-LIVE lead | 配给 24096/28770 |
| A-5 | B2 X1 | UNDECIDABLE(D-T3) | GB-B lead | agent.model 正确结构或显式 model 会话复用 |
| A-6 | D10 | FAIL(caveated) | f39/f27 + GB-B lead | 绑模型复跑 + 对照 11-16 最终字节 |

### 5. 四锚读取（本批）

- 四锚已读: spec.md / topology.md / tasks.md / checklist.md（`D:\eureka_agent\.trae\specs\f24-golden-baseline\`，2026-11-18 14:45–14:50 全文）；note.md 同读。缺项：无。

### 6. 三段交接

- **(1) 过程**：读锚 → dev-45 侧车修正拉起 → preflight（含 mem 清理 14/14）→ L3-a PASS → L3-b/c（503→fixture 隔离→RSS BLOCKED）→ L4×3（D-T5）→ L5-a（FAIL caveated）/L5-b（RSS）/L5-c（SI 缺）→ B2 6 点 → 清理/释放 → 落账。
- **(2) 状态**：**未闭合**；A2 仅 L3-a 一个 PASS；B2 无 agent-turn 有效 PASS。
- **(3) 结果**：A2 六值齐（无伪造）；B2 六值齐（6 点）；器械修正 5 项留痕；共享面零扰动；**不宣称 B2/GB1/136/基线可信闭合**。

### 7. task_id 链

- 本叶 actual_agent_id：**缺失（原因：叶自身不可见，由 GB2 lead 从 task 工具结果捕获回填）**；未再委派子代理。

---

## 十五、2026-11-18 GB2 Wave2 · 叶 L-B（prokaryon 查询面只读探测）（append-only）

> **角色**：叶 L-B。**写面**：`test_reports/f24gb/gb2_20261116/wave2/query/**`（新建）+ 本文件 / `tasks.md`（append）。**只读**触达 23336 / 8770；未改产品码 / `public/` / `.eureka/` / rules / `current-note`；未起实例、未 spawn、未杀共享面。

### 1. 做到哪了

- 5 族实测完成（每族 5–10 条候选，共 40 次单发请求）：**record / HSG / cluster-tree 可用；undo / idempotency 仍 PRODUCT_GAP**。
- 器械红先证 `pair_ok=true`（kernel+bridge 已知存在 200 / 已知不存在 404 双侧区分）；无可下结论的族被误判。
- 产出：`probe_inventory.json`、`probe_raw/**`（107 文件，含 r1/r2/r3 三轮）、`adapter.py`、`repro.py`、`selfcheck.json`、`run_meta.json`、`PRODUCT_GAP.md`、`QUERY_REPORT.md`。

### 2. 为什么（关键判断）

- Wave1「双源 404」的根因是**只粗探且没读路由表**：prokaryon 的治理/HSG 面不在 23336，而在**桥 8770**（`u0_http_bridge._ROUTES`）。读表后 record 面一次命 7 条。
- undo 的 404 是**两层**问题：① renderer 调 `/api/session/:sid/undo|recovery`，但 URSL 内核（`模块3/undo_semantics/bridge.py:40-49`）**未注册进桥**；② 桥的 `revert/unrevert` 转发到 prokaryon，后者**无该路由**（桥 502 / 内核 404 `未知路径`）。
- idempotency 只有 `/api/capability/semantics` 的**策略文本**，没有去重键台账；`/api/idempotency`、`/api/capability/ledger` 均 404（已知「路由未暴露」签名 → `ABSENT(确证)`）。
- cluster-tree 可**派生**（`GET /session` 行含 `parentID`，实测 123 会话 / 58 根 / 65 边）；专用 `/children` 在 prokaryon 404、桥按 f28 决策不聚合。**f34_hang_guard 终止前树复核依赖 `/children`** → 若该 guard 锚定 prokaryon 则恒 fail-closed（**需 f34 owner 确认，当前 UNDECIDABLE，不判红**）。

### 3. 未闭合项

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| LB-1 | undo 路由未注册（URSL 内核存在） | PRODUCT_GAP | f28/URSL owner + 人类 | 闸门包 Q-1 裁决是否接线 |
| LB-2 | prokaryon 无 revert/unrevert | PRODUCT_GAP | prokaryon owner | 契约级决定（不由本叶自决） |
| LB-3 | HSG anchor/fold 面缺 | PRODUCT_GAP | f37 owner | 重定 RT-S5-07 判据或补面 |
| LB-4 | idempotency 去重键存储无可查面 | PRODUCT_GAP | f28 owner | RT-S5-08 维持 UND 或补只读投影 |
| LB-5 | `/children` 消费方是否锚定 prokaryon | UNDECIDABLE | f34/f39 | owner 确认；代偿 = 列表归约 |

### 4. 接续入口

- 清单：`query/probe_inventory.json`（族 → 候选 → 状态码 → 证据文件）。
- 复算：`python test_reports/f24gb/gb2_20261116/wave2/query/probe_query_faces.py`（重建全部原始证据；`L_B_RUN_TAG` 可加后缀）。
- 只读查询：`python .../query/adapter.py --family {record|HSG|cluster-tree|undo|idempotency|all} --session-id <sid>`。
- 结论与影响面：`query/QUERY_REPORT.md` §4（RT2 20 UND 逐案：S5-01 可解锁；S5-02/05/06 部分；S5-03/04/07/08 仍阻；其余 12 UND + S5-15 BLOCKED 与本轮无关）。

### 5. 四锚读取（本批，如实）

- **四锚未读全文**：本叶为只读探测叶，输入 = `wave2/GROUP_CONTRACT.md` + Wave1 证据 + 源码路由表，判据自含；**不声称「四锚已读」**（供 lead 复核时按需补读）。

### 6. 三段交接

- **(1) 过程**：GROUP_CONTRACT/elimination/preflight 阅读 → 源码路由表定位（prokaryon `http_api.py` + 桥 `_ROUTES`/`_BP2_NATIVE_ROUTES`）→ 红先证 → 5 族 40 次探测 → 无副作用复读 → adapter/repro → 三份报告。
- **(2) 状态**：**未闭合**（查询面清单完成；产品缺口待裁决）。
- **(3) 结果**：record/HSG/cluster-tree 可用且有复算命令；undo/idempotency 逐条 PRODUCT_GAP 带状态码；无伪造、无写操作（会话数 123→123）。

### 7. task_id 链

- 本叶 actual_agent_id：**缺失（叶自身不可见；由 GB2 lead 从其 `task` 工具结果回填）**；未再委派子代理。
- 状态声明：**不宣称** RT2 / GB1 / B2 / A2 / 136 / 基线可信闭合。


---

## GB2 Wave2 · L-A 解锁叶（fixture / preflight）· 2026-11-18

### 1. 做到哪了

- **U-1 DONE**：dev-45/46/47 `agents.model='deepseek:deepseek-flash'`（**仅 model 单列**）；备份 `wave2/unlock/agents.db.before_model_bind_dev{45,46,47}`，`bind_audit.json` all_ok=true（备份=pre-bind 态、updated_at/created_at 未变、仅 model 列变）。
- **U-2 DONE**：`wave2/unlock/preflight_runtime.py`（14 项逐项不变 + 新增第 15 项 `instance_agent_model`，逐键 runtime 派生 + LISTEN owner 对账）。
  - pre_bind：**BLOCKED(instance_agent_model_unbound)**（14/14 其余 PASS）；
  - post_bind：**15/15 PASS**（offset 45，elapsed 7.5s）。
  - 红先证 `preflight_red_first.json`：RED 3 条反事实全部 raised、GREEN 3 条 passed、6 个反例全 rejected → `pair_ok=true`。
- **live nonce pair**：`nonce_pair_dev45.json`。RED（未绑定）= **RED_NOT_CONFIRMED**（nonce 命中 1）；GREEN（已绑定）= **GREEN_CONFIRMED**（命中 1 + assistant 回声）。`pair.ok=false`（负对照不成立），**如实不改为绿**。

### 2. 为什么（关键判断）

- **Wave1「fixture 阻塞 turn」归因错误**：`live_common.kernel_sessions()` 只接受裸 JSON 数组，prokaryon 核 `GET /session` 返回 `{"sessions":[...]}` → 静默 `[]` → nonce 扫描恒 0。Wave1 的「核侧找不到 nonce」是 **D-T2 器械缺陷**，不是 fixture 阻塞。已改为方言感知读取并在不可读时返回 UNDECIDABLE。
- **U-1 的真实价值是模型身份，不是 turn 可行性**：未绑定实例照样跑出真实 turn（内核默认模型执行）。绑定买到的是强制模型 ID（`deepseek:deepseek-flash`）、item 15 前置门、渲染层会话模型继承。
- **会话复用 409**：会话一旦 `terminal`，UI 仍把后续发送指向它 → `HTTP 409 EUREKA_SESSION_TERMINAL`，用户消息只进本地视图。探针必须先用真实指针点击 `添加会话`（须落在 `<button>` 上并派发 mouse 事件；`element.click()` 无效），必要时 F5 reload 后重点。
- **渲染层 zod 对 `updated_at` 敏感**：第一轮误改 `updated_at` 为非 ISO 串 → `Failed to list agents. Error: Not a valid Agents array.`（agents 页 textarea 消失）。修复轮只写 model 并从备份恢复 `updated_at`；**fixture 写 DB 只改目标列**。

### 3. 未闭合项

| # | 项 | 性质 | owner | 最小下一步 |
|---|---|---|---|---|
| LA-1 | Wave1 UND 归因需按 D-T2 更正 | 结论更正 | GB2 lead / L-C | 采用本叶 finding 重述 fixture 根因 |
| LA-2 | terminal 会话吞掉后续 prompt（409） | 已知陷阱 | L-C | 复用 `nonce_pair.open_fresh_session` 逻辑 |
| LA-3 | 核会话方言 `{"sessions":...}` vs 裸数组（镜像 `payload shape invalid`） | PRODUCT_GAP 候选 | L-B / 产品侧 | 查询面登记（不伪造、不新增端点） |
| LA-4 | 内存余量贴线（6.1~6.9GB 波动）导致 3 次 `BLOCKED(resource_avail_low)` | 环境风险 | L-C | 起实例前 `/StandbyList`+`/WorkingSet`；仍 `<6144` 则单实例 |

### 4. 接续入口

- 报告：`wave2/unlock/UNLOCK_REPORT.md`（15 项逐项、红先证读数、DB 变更、残余、L-C 消费契约）。
- 前置门：`python test_reports/_harness/test_entry_adapter.py --script test_reports/f24gb/gb2_20261116/wave2/unlock/preflight_runtime.py --script-arg --offset --script-arg <N> --script-arg --stage --script-arg post_bind --case-id w2-la-preflight-<N>-postbind`。
- live pair 复算：`wave2/unlock/UNLOCK_REPORT.md §4.2`（两段命令）。
- **dev-45 已释放**（无监听、`pids_still_alive=[]`、共享面 owner 不变），交 L-C 重新 boot。

### 5. 四锚读取（如实）

- **四锚未读全文**：本叶输入 = `wave2/GROUP_CONTRACT.md` + Wave1 runner 证据 + 实例/核实际读数，判据自含；**不声称「四锚已读」**，供 lead 复核时按需补读。

### 6. 三段交接

- **(1) 过程**：环境核实（实例全停、共享面 pid）→ 写 `bind_model/preflight_runtime/nonce_pair/launch/stop` → boot dev-45（未绑定）→ preflight pre_bind → live RED（首次假 0 被器械自检拦下）→ 修器械 → RED_NOT_CONFIRMED → stop → 三实例绑定 → 再 boot → preflight post_bind 15/15 → GREEN → 红先证 pair → 三实例审计 → stop dev-45。
- **(2) 状态**：**已闭合（解锁单元）**；`RED_NOT_CONFIRMED` 与 `pair.ok=false` 为如实结果，不视为绿。
- **(3) 结果**：三实例 model 绑定 + 15 项前置门 + 红先证 + 三条器械/前提/会话陷阱结论；证据全部落 `wave2/unlock/**` 与 `adapter_runs/**`。

### 7. task_id 与状态声明

- 本叶 actual_agent_id：**叶不可见，由 GB2 lead 从其 `task` 工具结果回填**；未再委派子代理。
- 状态声明：**不宣称** GB2 / B2 / RT2 / A2 / GB1 / 136 / 基线可信闭合。

---

## 2026-11-18 D-T5 测试对齐 + L1-b/e 拆片（GB1 组级 lead · 续接）

### 1. 做到哪里

- 四锚已读（本会话 2026-11-16 全文；本批续接，四锚未变）。本批：① 修 L1-g p1/p2/p3/p7 的 D-T5 stale 测试（只改测试，无产品红）；② L1-b-1/L1-e-1 拆 ≤10 文件小片并跑。**不启动 GB2**。
- 叶 A（`ses_e125bc31affeWbW5d7ZECtPV1T`）：6 个测试文件对齐；RED/GREEN pair_ok 6/6。
- 叶 B（`ses_e12377b62ffeu0n8V7hW2WPkb2`）：module8 5 组、cherry-main 22 组，逐组经 F40 @2048。
- 组级：`static_verify.py` **141 checks 全绿**；红先证 6 变异各自命中（`red_first_split.json`）。

### 2. 定性 / 改动（仅测试）

| 项 | 定性 | 改动 |
|---|---|---|
| p1 | **D-T5+D-T2**：产品已 `terminateNode→clusterTerminateNode`；测试仍断言旧 `interruptGovernanceChild` | `AgentChat.test.tsx` mock/断言改四参 `clusterTerminateNode` |
| p2/p3 | **D-T3+D-T5**：O9 panel open 持久化 sessionStorage；测试未复位 | 4 文件 beforeEach 调 `resetClusterPanelOpen()` |
| p7 R3 | **D-T5**：cherry 镜像缺 `entry`；module12 权威有 `entry:'nested'` | cherry 测试补 `entry:'nested'` |
| p7 Fva2B3 | **known-red** | 未动 |

- 无产品红；未删断言/未放宽/未 skip。变更档 `.trae/documents/20261116_模块0_f24L1g_DT5测试对齐.md`。
- 组 lead 独立 spot：`L1-g-12` PASS 11.618s、`L1-g-129` PASS 4.757s。

### 3. 结果

- **L1-g 7 片**：p1 **PASS**（postfix 201.039s）；p2/p3 **FAIL(inner_runner_timeout 295s，但文件级 20/20 全绿)**；p4/p5/p6 PASS；p7 **FAIL**（Fva2B3 known-red，R3 已修）→ **P4/F3/B0**；文件覆盖 **135/135**。
- **主 33 片**：**P22/F10/B1**（唯一 BLOCKED = 父 L1-g）。
- **L1-b-1**：拆 5 组，**PASS**（50/50 文件，339 tests；wall 24.7–52.5s；RSS 739.6MB）。
- **L1-e-1**：拆 22 组，**FAIL**（212/212 文件；p6 `DataMigrationService` 10008 vs 10009、p14 mock 缺 `onTerminalRecordProduced`，均 D-T5；其余 20 组 PASS；wall ≤128.8s；RSS 1043.0MB）。
- **合并 39 单元**：**P26/F13/B0**。

### 4. 为什么

- D-T5 修复只对齐当前契约（产品/权威测试已先行变更），不改变产品行为；p2/p3 的运行期失败来自测试间 sessionStorage 泄漏（D-T3），复位夹具后消除。
- L1-b/e 拆片后 RSS 峰值 1043MB，证明 2048 BLOCKED 的根因是**单进程全量**而非测试本身；module8 全 PASS，cherry-main 仅剩 2 组 stale（本批未获授权修）。
- p2/p3 切片仍受 295s shim 时间墙限制（非测试失败）；文件级已 20/20 全绿，故不写成 PASS、也不判产品红。

### 5. 未闭合 / 阻塞

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| S-1 | L1-e-1 p6 `DataMigrationService` 期望 10008 vs 10009 | FAIL(D-T5) | GB-A lead + test owner | 下一批对齐测试（授权后） |
| S-2 | L1-e-1 p14 mock 缺 `onTerminalRecordProduced` | FAIL(D-T5) | GB-A lead + test owner | 补 mock 导出面 |
| S-3 | L1-g p2/p3 slice inner_runner_timeout（文件全绿） | FAIL(inner_timeout) | GB-A lead | 按时间再拆片或调 shim 口径（需授权） |
| S-4 | L1-g p7 Fva2B3 known-red | FAIL(known-red) | 模块4/模块0（s0601） | V-GB-2 / 修复 |
| S-5 | 父 L1-g 整片 est 1800s | BLOCKED | GB-A lead | 已由 7 子片覆盖，不再整片跑 |
| S-6 | 截图产物仍写 cherry src | attribution | GB-A lead | screenshot 输出重定向 |
| S-7 | D3 live / mapping_verified / 18 孤立 | 未闭合 | 各自 owner | 维持 |

### 6. 接续入口

- 测试修复：`channelA_static/dts5_fix/{red_first.json,evidence/**}`；变更档 `.trae/documents/20261116_模块0_f24L1g_DT5测试对齐.md`。
- 拆片：`channelA_static/{split_plan.json,split_summary.json,evidence/L1-b-1-p*_split,evidence/L1-e-1-p*_split}`；`execution_status.l1be_split`。
- L1-g：`evidence/L1-g-p1_postfix/**`；`execution_status.l1g_split`。
- 复算：`python test_reports/f24gb/gb1_static_20261116/static_verify.py`（141 checks）。

### 7. task_id 链

- D-T5 叶：`ses_e125bc31affeWbW5d7ZECtPV1T`
- 拆片叶：`ses_e12377b62ffeu0n8V7hW2WPkb2`
- 均无嵌套；由组 lead 从 `task` 工具结果逐字抄录。

### 8. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。
- 测试已对齐 6 文件（无产品红）；L1-b-1 拆片 PASS；L1-e-1 仅余 2 组 D-T5；L1-g p2/p3 为时间墙、文件级全绿。


---

## GB2 Wave2 · L-C live 执行（2026-11-18 追加，append-only）

### 做到哪了
- **器械 D-T2 已修并红先证**：prokaryon 方言（`{sessions:[]}` / `{messages:[]}`）在 `wave2/live/dialect.py` 归一化；红先证 C1–C7 `pair_ok=true`；同一端点 **legacy=0 / patched=50**。附 4 项加固：fresh-composer（409）、镜像 settle 读回、kernel 端口按存活性解析、5s 心跳。
- **B2 抽样 7 案**：PASS×4（session-core / delegate / cluster-tree / reload-reconcile）、UNDECIDABLE×3（todo-g2 / d10-delegate / multiturn）、产品红 0。覆盖 10 个 registry 点（case26/28 部分覆盖）。
- **RT2 22 案逐案复核**：20 UND + 1 BLOCKED + 1 PASS；口径差确认（委派「19 UND」少 1，`ledger.json` 的 22 PASS 是 adapter status）。S5-01 解锁到 **2/3 子句**（a: 200 条事件对 2.0.0 schema 零违规；b: status/closure 词表不相交；c 无夹具未执行）。
- **A2 4 片 @2048**：L3-b / L3-c / L5-b / L5-a = FAIL（shard 级），逐案归因 **主因 D-T5 陈旧 oracle**（GN-004 2.0.0 不再要 awaiting_human），次因 D-T3（私有核启动超时）；产品红 0；L5-c 维持 `UNDECIDABLE(si_not_provisioned)`。

### 为什么（关键判断）
- Wave1 的 B2/RT2 大面积 UND **不是** fixture 阻塞，而是读层只吃裸数组（L-A 已指，本叶实证并修复）。
- A2 的红**不是**产品回归：真实响应是 `decision=allow, rationale="GN-004 观察入口：无授权语义，无需人类裁决"`，而断言仍在等 `awaiting_human`。
- d10 的「回合结束」不等于「已尝试委派」：本轮 assistant 空回复，但核内确有 Homura 子会话并写了锚点 ⇒ 改判 UNDECIDABLE。

### 未闭合项
- A2 suites 的 5 处 `awaiting_human` 断言待改（R-1）；multiturn 多轮链未建立（R-2）；d10 判定层待修（R-3）；eureka 工具集无 `todowrite`（R-4）。
- undo / idempotency / HSG anchor 端点缺席（PRODUCT_GAP，R-6）；`/session/:id/children` 404（R-7）。
- offset 46/47 **不能同时重开**（api 与 api+1 相邻 23379/23380，R-8）。

### 接续入口
- 证据根：`test_reports/f24gb/gb2_20261116/wave2/live/`（`LIVE_REPORT.md` / `ledger.json` / `defects.json` / `cleanup.json` / `orphans.json` / `resources_samples.jsonl` / `adapter_runs/**` / `evidence/**`）。
- 器械：`wave2/live/{dialect.py,probe_common.py,run_probe.py,red_first_dialect.py,rt2_readjudicate.py,sampler.py,a2/run_l{3,5}_w2.py}`。
- 复算：见 `LIVE_REPORT.md §7`。

### 状态声明
- **未宣称** B2 / RT2 / A2 / GB1 / 136 / 基线可信闭合。六值原样，`BLOCKED`/`UNDECIDABLE` 未写成 PASS。

---

## GB2 Wave2 · Lead 收口（2026-11-18，append-only）

### 做到哪了
- 四锚已读（本波续接；Wave1/L-C 段已含读取记录）；委派 3 叶：L-A `ses_e125909bdffe307dThXz88c9bM`、L-B `ses_e1258ad7dffezi2OclkpUeRiQ`、L-C `ses_e121dbe23ffejFsXz4Lrd8RopS`。
- 组契约/组账/收口：`test_reports/f24gb/gb2_20261116/wave2/{GROUP_CONTRACT,GROUP_LEDGER,WAVE2_SUMMARY}.md`。
- 主线程只读核验：15/15 前置门、bind_audit AUDIT_OK ×3、100 条资源采样重算、端口/共享面 owner、Wave1 证据 mtime 未被覆写。

### 关键判断（更正）
- **Wave1「实例 agent 未绑定模型 → 大面积 UND」前提被证伪**；真根因 = D-T2（prokaryon `{sessions:[]}`/`{messages:[]}` 方言 → 旧读层静默 0；同一端点 legacy=0 / patched=50）。
- A2 的 FAIL **不是产品红**：GN-004 2.0.0 真实响应 `decision=allow`（无授权语义），而断言仍等 `awaiting_human`（D-T5，5 处）。
- RT2 的 20 UND 主要由真实 PRODUCT_GAP（undo/idempotency/HSG anchor）与夹具窗口构成。

### 结果（六值原样）
- B2：7 案 / 10 点 → **4 PASS / 3 UNDECIDABLE / 0 产品红**。
- RT2：22 案 → **1 PASS / 0 FAIL / 1 BLOCKED / 20 UNDECIDABLE**（口径由 19 校订为 20）。
- A2：L3-b/L3-c/L5-b/L5-a = **4 FAIL（D-T5 主因，产品红 0）**；L5-c = `UNDECIDABLE(si_not_provisioned)`。
- 资源：avail_min 5342MB（2/100 <6144，boot 瞬态）；CPU>80 5/100（max 91）；内存>80 1/100（max 81）；共享面 owner 全程不变；孤儿 0。

### 未闭合 / 下一步
- A2 改判据（最高杠杆）；下一波选**间隔 ≥2** 的 offset（相邻 api+1 冲撞）；B2 补点至 18–20；RT2 的 PRODUCT_GAP 待人类裁决。
- **不宣称** B2 / RT2 / A2 / GB1 / 136 / 基线可信闭合。

### task_id 链
- L-A `ses_e125909bdffe307dThXz88c9bM` / L-B `ses_e1258ad7dffezi2OclkpUeRiQ` / L-C `ses_e121dbe23ffejFsXz4Lrd8RopS`（均无嵌套；主线程从 task 结果逐字抄录）。

---

## 2026-11-18 测试面收尾：A2 D-T5 + 迁移/mock + p2/p3 拆片（GB1 组级 lead · 续接）

### 1. 做到哪里

- 四锚已读（本会话 2026-11-16 全文；本批续接，四锚未变）。人类要求：推进、做干净；只改测试/器械，不改产品。
- 叶 A（`ses_e11a7a0f4ffeQouF2Jyilf3eTL`，续接一次）：A2 4 条 GN-004 断言对齐 → 3 条 PASS；第 4 条暴露产品红，已出闸门包并保留 RED；p6/p14 对齐 PASS。
- 叶 B（`ses_e11837ee5ffeHroay7vnncz6pF`）：p2/p3 各拆 2×10 文件 → 4/4 PASS，p2/p3 slice 翻 PASS。
- 组级：`static_verify.py` **151 checks 全绿**；红先证 6 变异各自命中（`red_first_final.json`）。

### 2. A2 4 条（GN-004 2.0.0：`status=decision_approved` + `decision.value="allow"`）

| # | 位置 | 结果 |
|---|---|---|
| 1 | `test_fault_injection.py` 重启前 | **PASS** |
| 2 | `test_fault_injection.py` 冷重建后 | **PASS**（version 3==3） |
| 3 | `test_gn004_chain.py` | **PASS** 43.16s |
| 4 | `test_timing_injection.py` I-06 | **PASS** 25.86s |
| + | `test_gn004_chain.py` 结论 sink（新发现） | **PASS**（钉 2.0.0 原始文本 + 0 回传） |

- 红先证 7/7 pair_ok（`dts5_a2/red_first.json`）。
- **contract 绕行已撤回**（`WITHDRAWN_contract_bypass.md`）；未以改测试掩盖。

### 3. 产品红（闸门包 G-21，未修）

- **现象**：GN-004 spawn 失败（离线父会话/核不可达）时，事务**滞留 `decision_approved`**，未收口 `execution_failed`。
- **根因**：`u0_governance_consumer.py:1362-1375` 直接 `report_execution(False)`；`submission_store.py:38` 的 `execution_failed` 只允许 `dispatching/executing/recovery_required` → 抛错 → `except: pass` 吞掉。
- **对照**：`_settle_spawn_rejected()`（`:167-173`）对同窗口先 `dispatch_started` 哨兵再 report。
- **证据**：`dts5_a2/evidence_fault_gn004/**`（before/after PASS；final 期望 `execution_failed`，实测 `decision_approved` RED）。
- **闸门包**：`dts5_a2/PRODUCT_RED_GATE.md`（方案 A 复用哨兵 / 方案 B 扩迁移表；owner 模块0+模块3）。
- **未改产品、未改测试掩盖**。

### 4. p6 / p14（PASS）

- p6 `DataMigrationService.test.ts`：期望 `10001..10009`、标题 8 条；**PASS** 5.24s / 8 tests。
- p14：`sessionStreamIpc.arbitration.test.ts` + `f27ClusterActions.test.ts` 补 `onTerminalRecordProduced` mock；**PASS** 4.21s / 20 tests。

### 5. p2/p3 时间墙拆片（4/4 PASS）

- p2a 21:30 PASS 121.7s / 1140.3MB；p2b 31:40 PASS 131.9s / 1867.0MB
- p3a 41:50 PASS 151.9s / 1864.6MB；p3b 51:60 PASS 113.6s / 1319.2MB
- 聚合 p2/p3 = PASS；无 >300s、无 >2048。

### 6. 计数

- **L1-g 7 片：P6 / F1 / B0**（p7 = Fva2B3 known-red）；覆盖 **135/135**。
- **主 33：P22 / F10 / B1**（唯一 BLOCKED = 父 L1-g）。
- **合并 39：P28 / F11 / B0**。

### 7. 未闭合 / 阻塞

| # | 项 | 值 | owner | 最小下一步 |
|---|---|---|---|---|
| T-1 | **G-21 产品红**（GN-004 spawn 失败滞留） | **已修（A + C1：GN-004/Homura/Geass）** | 模块0 | 证据 `test_reports/f24gb/g21_20261119/**`；残留 R1/R3 |
| T-2 | p7 Fva2B3 known-red | FAIL(known-red) | 模块4/模块0 | s0601 / V-GB-2 |
| T-3 | 父 L1-g 整片 est 1800s | BLOCKED | GB-A lead | 7 子片已覆盖，不再整片跑 |
| T-4 | 截图产物写 cherry src | attribution | GB-A lead | screenshot 输出重定向 |
| T-5 | mapping_verified / 18 孤立 / D3 live | 未闭合 | 各自 owner | 维持 |

### 8. 接续入口

- A2：`dts5_a2/{PRODUCT_RED_GATE.md,red_first.json,evidence_*/**}`；变更档 `.trae/documents/20261118_模块0_f24_A2_DT5与迁移mock对齐.md`。
- p2/p3：`channelA_static/{l1g_shim_split.json,evidence/L1-g-p2a..p3b_shimsplit/**}`；`execution_status.l1g_split.shim_split`。
- 复算：`python test_reports/f24gb/gb1_static_20261116/static_verify.py`（151 checks）。

### 9. task_id 链

- A2 D-T5 叶：`ses_e11a7a0f4ffeQouF2Jyilf3eTL`（续接同一 task）
- p2/p3 拆片叶：`ses_e11837ee5ffeHroay7vnncz6pF`
- 均无嵌套；由组 lead 逐字抄录。

### 10. 状态声明

- **不宣称** GB1 / CP-GB-A / CP-GB-B / CP-GB-final / B2 / 136 / 基线可信闭合。
- 测试面：A2 3 条对齐 + p6/p14 + p2/p3 全 PASS；**G-21 已修（A + C1）**（未掩盖，详见下节）。

### 11. G-21 修复登记（append-only，2026-11-19）

| 项 | 内容 |
|---|---|
| 修复 | `_spawn_gn004()` / `_spawn_homura()` / `_spawn_geass()` 异常分支统一走 `_settle_spawn_rejected()` 哨兵；`decision_approved → dispatching → execution_failed`；删除 `report_execution(False)` + `except: pass` |
| 未改 | `submission_store._TRANSITIONS`、成功路径、预算拒绝前缀、幂等语义 |
| 验证 | `test_u0.py` 98/0；预算 9/0；Submission 6/0；GN-004 7/0；Consumer 32/0；RED 3/2→GREEN 3/0（GN-004）、RED 4/3→GREEN 4/0（C1） |
| 残留 | R1 失败路径新增孤立 `subagent-finish`（无 start，UI/集群树未验）；R3 收口自身失败仍仅 WARN |
| 证据 | `test_reports/f24gb/g21_20261119/**`；变更档 `.trae/documents/20261119_模块0_G21_GN004spawn失败收口.md` |
| task_id | G-21 lead `ses_e0e2721beffe8VA3ZFex48M0TL`；独立核验叶 `ses_e0d9dde36ffeEZsCbq319kwcPp` |

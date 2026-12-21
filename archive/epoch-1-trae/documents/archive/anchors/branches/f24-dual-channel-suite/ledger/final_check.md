# f24 · R-05 终检（收口批）

> **日期**：2026-10-21（+08:00）｜**执行者**：f24 B4 语义层 group lead｜**性质**：**终检报告**，不是闭合声明。
> **输入**：M-05 映射表（153）× A-07 补口 × A-08 全量（L0–L5）× B-06/B-07a × R-00 基线 × R-04 请求。
> **结论（先看）**：**f24 条件闭合（2026-10-21 人类终裁；残余挂账）**——C-f24-2/C-f24-3 条件闭合（T-2）；C-f24-7 已批准（R-04 已写 AGENTS，引用）；C-f24-8 T3 五审警示放行 + SB-A′ 知悉；**F24-β 预留**（分发前再冻结）；残余 = B-07b / G2 UI / P5 R3/R5/R9。

## 一、表 ↔ 双通道双向覆盖

| 方向 | 口径 | 结果 | 证据 |
|---|---|---|---|
| 表 → 来源 | 153 条均有可定位来源 | **153/153** | `semantic_map §七`（V-f24-3 冻结） |
| 来源 → 表 | 19 CS→21 / 61 台账→61 / 71 动作→71 | **0 漏** | 同上 |
| 表 → 通道 A | A + A+B = 66 条 | **66/66**（原 A-07 63/66；补口 addendum） | `b4/closure/a07_gap_closure.md` |
| 表 → 通道 B（设计面） | 行为类 136 条 → 路径 | **136/136**（B-06） | `channelB/selfcheck_audit.md §4` |
| 表 → 通道 B（执行面） | 136 条有真实执行证据 | **28/136**（B-06；B-07a 13 案重跑未扩集合） | `channelB/selfcheck_audit.md §4.6` |
| 套件 → 表 | A/B 用例可回指映射表 | A 侧 66/66；B 侧 136/136 设计面；执行面 28/136 | A-07 + B-06 + 本批 |

**A 侧补口**（不改 A-07 原文，addendum 生效）：
- OB-22/OB-24 → **L0-e typecheck** web/node（rc=0；15.38 / 2.67s）。
- OB-15 → **日志帧噪声计数**（基线 29023 行 / 4 帧 / ratio 0.000138；RED 2/2）。
- 原 A-07 三态 `✅49/⛔42/➖97/➠1`；F-02 按 case63 归 ✅ 后 f24 口径 `✅50/⛔42/➖97`（合计 189，➠0）。**f13 原表不改**。

## 二、零劣化判定（对照 R-00 / T18.1 / A-02）

| 面 | 本批实测 | 对照 | 判定 |
|---|---|---|---|
| L1-g renderer-browser | 81 文件：80 pass / 1 fail（FV-2 2 tests）；530 pass / 2 fail；5 组 499.1s（组最大 116.3s） | A-02 80绿/1红 FV-2；532 tests | **零劣化**（FV-2 为 P2 活账，非新增） |
| m9 全量（拆分） | 32 文件 / 35 命令 / **0 red**；**原始 213P+0F+6S**；规范化口径待 B-07b 对账，**不宣称同 205 用例** | A-02 203P+2S（仅作参照；不对账） | **零新增产品红**（口径待对账；gating 隔离 2 次全绿） |
| 通道 A L0–L2 | L0 177P；L1 安全片 4611P/2 flake；L2 312P | R-00/T18.1 | **零劣化**（2 flake 单案复跑绿） |
| L3 | L3-a 1P / L3-b 1P / L3-c 拆 3 片 3P | A-04 2绿1红（W6 后） | **改善** |
| L4 | g1/g2/g3 PASS（g2 UI 待核） | A-05 green | **零劣化** |
| L5（共享） | L5-a 1F/1P；L5-b 1F/5P；L5-c 不可判定 | A-06 同族 | 环境红已归因，非产品红 |
| L5（SI 替代） | L5-a 2P；L5-b 6P；L5-c 自管核杀→复起、自管桥杀→PID 变+health 200（2.0s） | CG-C3 SI 绿 | **SI 绿，替代共享面不可判定** |
| B-07a 13 案 | 12 pass/green（G2 UI 环待核） + 1 undecidable（E2） | B-06 13 案 | **零新增红** |

**结论**：本批未发现**未归因的新产品红**。已知例外 = FV-2（P2 活账）/ reanchor 共享面环境红 / E2 undecidable / G2 UI 待核。

## 三、复用就绪（C-f24-5）

| 项 | 状态 | 落点 |
|---|---|---|
| 探针资产索引 | 在案（R-02） | `ledger/reuse_index.md` |
| 全局 runbook | 在案；新增 L0-e/L1-g 分组/m9 拆片/L5 SI 口径 | `channelA/runbook.md §十一` + 本批 closure |
| 基线/数字链 | R-00 + 本批 closure JSON | `test_reports/f24/b4/closure/**` |
| 协调边界 | R-03 在案 | `ledger/coordination_boundary.md` |
| 既有证据保护 | 未改 channelA/B 原文；只追加 runbook/known_diffs | git 状态/文件指纹 |

## 四、闭合判据对照（C-f24-1..8）

| 判据 | 状态 | 说明 |
|---|---|---|
| C-f24-1 映射表 | **已闭合（表侧四要素/覆盖；红锚计数与 40 条人工核对口径见 semantic_map §7.6 ②③）** | 153/153；V-f24-3 冻结；**基线=区域锚；条目级期望未冻结** |
| C-f24-2 通道 A | **条件闭合** | A 覆盖 66/66；L0–L5 绿（L5 SI 替代）；FV-2 = P2 活账例外 |
| C-f24-3 通道 B | **条件闭合（T-2 口径）** | 设计面 136/136；**执行面 28/136 无红（15 完整 + 13 部分）；E2 当前不可判定；未执行面 108 条三值登记（102 unexecuted + 5 undecidable_restricted + 1 uncovered_new_path）**；B-07b 独立 |
| C-f24-4 基线/零劣化 | **条件通过** | 无未归因新产品红；已知例外逐条登记 |
| C-f24-5 复用就绪 | **条件通过** | 索引/runbook/边界在案；V-f24-2 已批准冻结；G3/G6 仍阻塞 + 消费核对见 `ledger/c5_consumer_check.md` |
| C-f24-6 双通道纪律 | **条件通过（已执行案范围；全案待 B-07b；E2 自检 partial 随 E2 undecidable）** | 各组红先证 both ok；自检成立；无 UI 点选代替 |
| C-f24-7 AGENTS 请求 | **已批准（2026-10-21）** | R-04 七条已由主线程写入 AGENTS；本支线只引用，不再改 AGENTS |
| C-f24-8 GN-004 T2/T3 | **T2 已完成；T3 = 五审警示放行；SB-A′ 知悉；task_id 当前不可判定** | 本文件不代 T3 复审 |

## 五、终检结论

- **R-05 = 条件通过**：表侧完整、A 侧补口 66/66、双通道设计面完整、零未归因新产品红、复用条件通过（C-f24-5）。
- **f24 总体 = 条件闭合（2026-10-21 人类终裁；残余挂账）**：CP-f24-0/1/3/final 已闭合（条件闭合）；C-f24-7 已批准（R-04 已写 AGENTS，引用）；C-f24-8 T3 五审警示放行 + SB-A′ 知悉。残余 = **B-07b / G2 UI / P5 R3/R5/R9**。
- **CP-f24-0**：**已闭合（V-f24-4 批准冻结，2026-10-21；B0 事实：M-00/R-00/R-02 已完成，2026-10-17）**。
- **CP-f24-1**：**已闭合（V-f24-2 批准；T-2 三项关闭；GN-004 T2 警示放行）**。
- **CP-f24-final**：**已闭合（条件闭合；T3 五审警示放行 + SB-A′ 知悉 + 残余挂账）**。
- **F24-β 预留**：`.trae/specs/f24-beta-final-freeze/`（未启动）——S5 全部支线闭合后、分发前再做最后一次基线复跑/再冻结；未启动前不宣称分发基线最终冻结。
- **不得**以「A 侧 66/66 + L5 SI 绿」宣称**无残余挂账的完全闭合**；B-07b / G2 UI / P5 R3/R5/R9 与 F24-β 未完成前，不得宣称分发基线最终冻结。

## 六、证据索引
> 以下路径均相对工程根；前缀统一为 `test_reports/f24/`（表中为简洁省略）。


- `b4/closure/l1g/l1g_summary.json`（81 文件 / 5 组 / 499.1s）
- `b4/closure/m9/m9_split_summary.json`（35 命令 / 0 red / gating 2 次绿）
- `b4/live_si/{si_l5_ab.json,si_l5_c.json,si_l5_c_bridge.json}`（SI L5）（首跑 all_ok=false：b-down GREEN-FAIL / b-counterfactual-healthy RED-FAIL，已由 si_l5_c_bridge.json（PID 变 + health 200，2.0s）取代；判据修订=端口 down 太粗，守护自愈 <1s；shared-untouched 仅对 4096 有效，本窗 8770 缺席=不可判定）
- `b4/closure/{l0e/l0e_results.json,ob15/ob15_result.json}`（A-07 补口）
- `b4/closure/{a07_gap_closure.md,e2_g2_conclusion.md}`
- `b4/live/live_summary.md`（Live 窗 A-08/B-07a）
- `channelA/runbook.md §十一`、`channelA/known_diffs.md §十`
- `ledger/c5_consumer_check.md`（C-f24-5 消费核对）

## 七、T-2 口径复核（2026-10-21 收口）

> 人类 2026-10-20 T-2 已裁：**C-f24-3 改为「执行面 28/136 无红（15 完整 + 13 部分）；E2 当前不可判定；未执行面 108 条三值登记（102 unexecuted + 5 undecidable_restricted + 1 uncovered_new_path）」**；B-07b 不阻塞 R-05。据此本终检对 C-f24-3 的“未闭合”作口径更正（原文保留）：

- **C-f24-3 = 条件闭合（T-2 口径；不含 CP-f24-1 三项未决 + V-f24-2）**：B-07a 13 案中 12 pass/green（G2 UI 环待核） + E2 undecidable + 0 red；**执行面 28/136 无红（15 完整 + 13 部分）；E2 当前不可判定；未执行面 108 条三值登记（102 unexecuted + 5 undecidable_restricted + 1 uncovered_new_path）**；B-07b 覆盖扩张为独立批次。
- **C-f24-2 = 条件闭合**：A 覆盖 66/66；L5 按人类裁以 SI 私面替代；FV-2 为 2026-10-13 人类批准“保持红=活账”的 P2 例外。
- **C-f24-4 = 条件通过**：无未归因新产品红；已知例外（FV-2 / reanchor 环境红 / E2 / G2 UI 待核）逐条登记。
- **C-f24-5 = 条件通过**（V-f24-2 已批准冻结；G3/G6 仍阻塞 + `ledger/c5_consumer_check.md`）；**C-f24-6 = 条件通过（已执行案范围；全案待 B-07b；E2 自检 partial 随 E2 undecidable；SB-A′ 已人类知悉 2026-10-21）**；**C-f24-7 = 已批准（R-04 已写 AGENTS，引用）**；**C-f24-8 = T3 五审警示放行；SB-A′ 知悉；task_id 当前不可判定**。
- **f24 总体 = 条件闭合（2026-10-21 人类终裁）**：CP-f24-1 三项、V-f24-1、V-f24-2、V-f24-4、f28-G3 均已批准；R-04 已写 AGENTS（v39）；**T3 = 五审警示放行 + SB-A′ 知悉；E5/E6/E7 后续文档修正已落，未再独立复审**（人类终裁接受条件闭合）。残余 = B-07b / G2 UI / P5 R3/R5/R9；F24-β 预留（分发前再冻结）。不再以 108 条未执行面作为闭合硬前置（T-2 已裁）。
- **O5 current-note**：**current-note 已同步收口批**（字段1 含 L5 授权）；**本文件未改 current-note**，仅引用。
- **SB-2 授权引用**：2026-10-20 人类裁「L5 采用 SI 私面复跑作替代覆盖」——见 W1 文档 `20261020_模块0_W1拓扑复核与并行调优.md §9.1` 与 `current-note.md` 字段1；本文件与 `spec.md §三`、`checklist.md` 同步。
- **SB-A′ 定义（单一登记）**：**C-f24-6 以「全案」定义被写成「通过」的过报；已降为条件通过（已执行案范围；全案待 B-07b；E2 自检 partial 随 E2 undecidable），人类知悉（2026-10-21）。** 其他位置引用本定义，不再重复展开。

*文件：`.trae/specs/f24-dual-channel-suite/ledger/final_check.md`｜R-05｜状态：f24 条件闭合（残余挂账）；F24-β 预留未启动*

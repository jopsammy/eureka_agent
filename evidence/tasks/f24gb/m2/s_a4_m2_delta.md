# S-A4 · GB-M2 delta 对账 · M2 定稿草稿（s_a4_m2_delta.md）

> **角色**：S-A4（GB-M2 delta 对账叶）。**只做静态对账**：不跑 live、不起 dev、不注入、不改产品码、不写 `current-note.md`。
> **状态**：**M2 定稿草稿（未闭合）**｜2026-11-07｜**不宣称 M2 / GB1 / 黄金基线 / 任何支线 / 任何产品 PASS 闭合**。
> **写面（已守）**：`test_reports/f24gb/m2/**` + `ledger/s_a4_brief.md` + `ledger/semantic_map.delta.md`（仅 append §十三）。**未写** `current-note.md` / `public/**` / 产品码 / rules / 根 `AGENTS.md` / f24 旧目录 / 四锚。
> **口径**：执行判定六值（PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT）；交接三值（已闭合 / 未闭合 / 当前不可判定）；`SKIP`/`—` 仅计划态，不计 verdict。**未执行写 `—`，不写绿**；`BLOCKED`/`UNDECIDABLE` 不写成 PASS。
> **唯一入口**：本叶静态复算经 `test_reports/_harness/test_entry_adapter.py`（F40）；未直跑测试作闭合证据。

---

## 〇、四锚已读与规划三问

- **四锚已读（原文，2026-11-07）**：`.trae/specs/f24-golden-baseline/{spec,topology,tasks,checklist}.md`（逐份读原文）。
- **同读**：`ledger/{m1_brief,m1_supplement_brief,coverage_matrix,coverage_brief,a1_final_brief,b2_brief,rt2_brief,s_a2_brief,s_a3_brief,f40_inclusion}.md`；`test_reports/f24gb/channelB/live/ledger/l1_b2_triage_brief.md`；`test_reports/f24gb/m1/{counts.json,supplement/counts.json}`；`test_reports/f24gb/channelB/registry/mapping_recheck_20261107.json`；`ledger/semantic_map.delta.md`；`.trae/specs/s5-finalization/ledger/branch_gap_audit.md`；`AGENTS.md §4.13 v46 + F40`。
- **规划三问结论**：Q1=否｜Q2=否｜Q3=否｜定档=L0（单闭合静态对账 + 只追加证据；不改不可逆面；方案由委派 brief 固定）。

---

## 一、M1 基线清单与计数（口径锚定）

| 层 | 段落 | 条数 | 说明 |
|---|---|---:|---|
| 基线 37 | `semantic_map.delta.md §一~§六` | 37 | f39 8 / URSL 8 / f28 4 / f34 5 / f37 6 / f38 6 |
| 补充主表 43 | `§九` | 43 | f23 4 / f24 3 / f24-β 1 / f25 6 / f26 5 / f27 3 / f29 3 / f30 2 / f31 2 / f32 2 / f33 1 / f35 1 / f36 2 / f40 8 |
| 在飞回查 7 | `§十` | 7 | F26-MAD-01/02、F26-CMD-01、F25-PLAN-01..04 |
| **M1 合计** | — | **87** | 37 + 43 + 7 |
| **「M1 50 条」** | `§九 + §十` | **50** | 补充主表 43 + 在飞回查 7（本任务口径） |

- **f24 主表（只读）**：`.trae/specs/f24-dual-channel-suite/ledger/semantic_map.md`，SHA-256 `5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A`（未变；变化即 `BLOCKED`）。
- **互斥边界**：`M1S-` 前缀只属补充主表；`S5-` 前缀只属基线 37；在飞回查用 `F25-/F26-`。本轮新增对账记录用 `M2-RECON-`，不进 37/43。
- **覆盖域**：M1 覆盖 **20 域**（基 6 + 补 14）；coverage_matrix 的 22 行另含 `f24-golden-baseline` 与 `f37-b7-reconcile-overhaul`（无独立 M1 语义条目）。

---

## 二、逐域对账（M1 vs 最新 A/B/RT/F40 证据）

> 列口径：**新增** = 本轮应 append 的新条目/候选映射；**删除** = 一律 0（append-only）；**变更** = 证据面/状态面变化（状态值翻转须单列并待裁）；**未覆盖** = M1 条目本轮无 fresh evidence 或未启动（显式，不沉默）。
> 六值证据来源：A1 = `channelA/static/final/**`；B1 = `channelB/registry/**`；B2 = `channelB/live/**`（以 §十一/L-1b 最新）；RT2 = `redteam/live/**`（以 §十 第三窗口最新）；F40 = `f40_test_adapter/**` + `f40_inclusion.md`。

### 2.1 基线 6 域（37 条）

| 域 | M1 条数 | 最新证据 | 新增 | 删除 | 变更 | 未覆盖 |
|---|---:|---|---:|---:|---|---|
| **f39** 统一终止/run/turn | 8 | A1：T10/T11/T13(B/root)/LIVE-1/2/3 经 F40；RT2：RT-S5-01/02 `UNDECIDABLE`（f39 record/查询 API 不在线） | 0 | 0 | 证据面 4（S5-F39-05..08 run/turn 投影链复证 `已实现`）；状态值不变 | 4 待实现（S5-F39-01..04，W1 未开工）+ 2 攻击面 `UNDECIDABLE` |
| **URSL** 撤销/恢复 | 8 | RT2：RT-S5-03/04 `UNDECIDABLE`（URSL undo/recovery 查询面 ABSENT）；无真机 live | 0 | 0 | 证据面 2（S5-URSL-01/02）；状态值不变 | 2 待实现（S5-URSL-05/08）+ 2 攻击面 `UNDECIDABLE` |
| **f28** 能力幂等 | 4 | RT2：RT-S5-08 `UNDECIDABLE`（IDEM-CAP-01 查询面 ABSENT）；B2：B02-V10 e27 live `PASS`（注：该案判据含 D-T4 模型文本抖动 caveat） | 0 | 0 | 证据面 2（S5-F28-01/02）；状态值不变 | 1 待实现（S5-F28-03，8770 部署面仍旧码）+ 1 攻击面 `UNDECIDABLE` |
| **f34** 卡死守卫 | 5 | RT2：RT-S5-06 `UNDECIDABLE`（活动伪造/root-auto 真实路径未备）；无新 live | 0 | 0 | 证据面 2（S5-F34-01/02）；状态值不变 | root-auto 真实路径 `UNDECIDABLE`（S5-F34-05 未闭） |
| **f37** HSG | 6 | RT2：RT-S5-07 `UNDECIDABLE`（anchor/fold 查询面 ABSENT）；无新 live | 0 | 0 | 证据面 2（S5-F37-01/03）；状态值不变 | 1 待实现（S5-F37-05）+ 1 攻击面 `UNDECIDABLE` |
| **f38** 红队语义 | 6 | RT2：**RT-F38 45 案本轮 suite 复跑 `PASS`**（`rt_f38_replay_20261107`，REST/GREEN 两跑，registry 53==replay 53）+ 8 案 `UNDECIDABLE`；external oracle 仍未接线 | 0 | 0 | **证据面 2（S5-F38-03/04）**；**提议状态翻转 1**：S5-F38-03 `仅规划` → `待实现/已实现`（待 GN-004/人类裁，本叶不自行翻转） | S5-F38-04（RT-NEW-01..05）live 未执行；8 案不可机判 |

### 2.2 补充主表 14 域（43 条）

| 域 | M1 条数 | 最新证据 | 新增 | 删除 | 变更 | 未覆盖 |
|---|---:|---|---:|---:|---|---|
| **f23** AC 迁移 | 4 | 无本轮新证据（引用既有闭合 `closure_20261017` / E6/E6b） | 0 | 0 | 0 | 0（已闭合，引用既有） |
| **f24** 双通道基线 | 3 | A1 final：34 片/腿 = **32P / 2F / 0B / 0U / 0S / 0T**（2F 均 intentional）；typecheck web 冷构建 `BLOCKED`、暖 `PASS`；B1 recheck：`mapping_verified=false`、136↔65 diff 全 0、18 孤立 15 映射漏/3 真实孤立；B2 L-1b：path **9P/2F/5U/15T/23B/11—**、point **26P/5F/16U/78B/11—**；RT2 第三窗口：**47P/0F/0B/51U**（98/98 有记录） | **18 候选映射（15 扩展 + 3 真实孤立，待 R-05/GN-004）** | 0 | 证据面 3（M1S-F24-01..03）；状态值不变（基线整体仍条件闭合） | A2 live（L3–L5）**未执行**；B2 23B/15T/5U/2F 残余；RT2 51U；B1 `mapping_verified=false` |
| **f24-β** 预留冻结 | 1 | 未启动（触发三项未满足） | 0 | 0 | 0 | 1（全部未启动） |
| **f25** 规划体系 | 6（+4 在飞） | 无本轮新 live；C4/H3 未闭；V4 待人类 | 0 | 0 | 0 | 6 主表 + 4 在飞（未闭合/待回查） |
| **f26** 模式启闭 | 5（+3 在飞） | 无本轮新 live；疯狂/指挥行为级 live 未闭 | 0 | 0 | 0 | 5 主表 + 3 在飞（live 未闭） |
| **f27** 集群树 | 3 | 生产实现未改；R1–R5 未启动 | 0 | 0 | 0 | 3（全部未闭） |
| **f29** 运行时配置 | 3 | 无本轮新证据；WP7/8/9 未开始 | 0 | 0 | 0 | 3（未闭） |
| **f30** 品牌表现 | 2 | 无本轮新证据（引用已闭合 H1 终裁） | 0 | 0 | 0 | 0（已闭合，引用既有） |
| **f31** 架构审计 | 2 | 无本轮新证据（引用审计闭合） | 0 | 0 | 0 | 0（审计闭合，引用既有） |
| **f32** 规则整改 | 2 | 无本轮新证据（引用已闭合） | 0 | 0 | 0 | 0（已闭合，引用既有） |
| **f33** 技能清收 | 1 | 无本轮新证据（引用已闭合） | 0 | 0 | 0 | 0（已闭合，引用既有） |
| **f35** 音效 | 1 | 未启动 | 0 | 0 | 0 | 1（全部未启动） |
| **f36** 核独立 | 2 | 无本轮新证据；W6/W7 未完成 | 0 | 0 | 0 | 2（未闭） |
| **f40** 测试入口 | 8 | 全通道（A1/B1/B2/RT2/M1）均经适配器；self-test 15/15、trial 4 case、GN-004 R1/R1b/R2 CAUTION-PASS 在案 | 0 | 0 | 证据面 8（M1S-F40-01..08 使用面扩大）；状态值不变 | 全局闭合待人类签收；既有脚本迁移未做；`wall/**` 汇总未产 |

### 2.3 逐域归组小结（20 域）

| 组 | 域数 | 域 |
|---|---:|---|
| 变更（证据面更新） | 8 | f24、f38、f39、URSL、f28、f34、f37、f40 |
| 无新增（引用既有闭合） | 5 | f23、f30、f31、f32、f33 |
| 未覆盖（未启动/本轮无 fresh evidence） | 7 | f24-β、f25、f26、f27、f29、f35、f36 |

---

## 三、22/22 覆盖矩阵与 13「部分纳入」最新状态

> 矩阵总览（引用 `ledger/coverage_matrix.md`，不重判）：**22 行 / 纳入 22 / 未纳入 0**；已闭合 4（f23/f30/f32/f33）；条件闭合/审计闭合 2（f24/f31）；未闭合（含未实现）12；预留/未启动 2（f24-β/f35）；规划中·执行中 1（f24-golden-baseline）；冻结前身 1（f37-b7）。
> **「部分纳入」= 13**（本体纳入、A/B/RT 证据不完整）：执行面未满 10 + 行为级 live 未闭 3。**f40 独立成行，不在这 13 内**（另有 8 条单列，见 §四）。

| # | 支线 | 矩阵状态 | 最新证据（本轮） | 最新余缺 | 仍部分纳入 | owner |
|---:|---|---|---|---|---|---|
| 1 | f24-dual-channel-suite | 条件闭合 | f24-golden A1 final 32P/2F；B2 最新六值；RT2 47P/51U；B1 recheck | 108 缺口承接、65 路径、RT 由基线补；仍未全量 | 是 | f24 / GB leads |
| 2 | f24-golden-baseline | 规划中·执行中 | A1 final；B1 recheck；B2 L-1b；RT2 第三窗口；M2 草稿（本叶） | A1 未闭合；A2 未执行；B2/RT2 未闭合；M2/F1/F2/V-GB/G2 未做 | 是 | GB leads / 主线程 |
| 3 | f28-capability-fusion | 未闭合 | RT-S5-08 `UNDECIDABLE`；B02-V10 PASS（caveat） | 8770 部署面仍旧码；C1/C2/C4/C6/C8 未闭 | 是 | f28 |
| 4 | f29-runtime-config | 未闭合 | 无本轮新证据 | WP7/8/9 未开始；CP2/3/4 未闭 | 是 | f29 |
| 5 | f34-subagent-hang-guard | 未闭合 | RT-S5-06 `UNDECIDABLE` | CP-f34-2 未闭；root-auto 真实路径 `UNDECIDABLE` | 是 | f34 |
| 6 | f36-kernel-independence | 未闭合 | 无本轮新证据 | W6/W7 未完成；C-f36-1 待人类 | 是 | f36 |
| 7 | f37-homura-s-gun | 未最终闭合 | RT-S5-07 `UNDECIDABLE` | H-14f 未启动；legacy 86 封存/.anchors 归档未做 | 是 | f37 |
| 8 | f38-cui-panguan-system | 未闭合 | RT-F38 45 案复跑 PASS + 8 `UNDECIDABLE` | external oracle 未接线；Track A/B 未实现；V1 待裁 | 是 | f38 |
| 9 | f39-unified-termination | 未实现/未闭合 | T10/T11/T13(B/root)/LIVE-1/2/3 经 F40；RT-S5-01/02 `UNDECIDABLE` | W1 未开始；最终闭合 + G2 未做 | 是 | f39 |
| 10 | ursl-undo-semantics | 未闭合 | RT-S5-03/04 `UNDECIDABLE` | P2b/P3/P4/P5 未全开工；U1–U12 未闭 | 是 | URSL |
| 11 | f25-eureka-planning-system | 未闭合 | 无本轮新 live；在飞 4 项待回查 | C4/H3/V4 未闭；I1/I2 缺口 | 是 | f25 |
| 12 | f26-mode-switch-system | 未闭合 | 无本轮新 live；在飞 3 项待回查 | 疯狂/指挥行为级 live 未闭；V3 签发待确认 | 是 | f26 |
| 13 | f27-agent-cluster-tree | 未闭合 | 无本轮新证据 | 生产未改；R1–R5 未启动；CP1–CP4 不可判定 | 是 | W1-β / f27 |

> **未纳入 = 0**；**非支线空目录 3**（f23-rules-reconciliation / f25-prompt-methodology-unify / f26-s-cluster-generalization）不计入 22 行，也不属未纳入（见 `coverage_matrix.md §四`）。

---

## 四、F40 独立 8 条对账（M1S-F40-01..08）

| ID | 要点 | M1 状态 | 本轮使用证据 | 状态值 | 未覆盖 |
|---|---|---|---|---|---|
| M1S-F40-01 | 唯一入口 | 已实现 | A1/B1/B2/RT2/M1 均经 `test_entry_adapter.py` | 已实现（不变） | 既有脚本迁移未做 |
| M1S-F40-02 | 三层墙 + stall + 六值 | 已实现 | 各 adapter `time_wall.json` / `result.json` | 已实现（不变） | Windows-only / detached 孙进程残余 |
| M1S-F40-03 | 证据契约 10 件 | 已实现 | 各 run：summary + case 9 件 | 已实现（不变） | `wall/**` 汇总/校验脚本未产 |
| M1S-F40-04 | 审批门 | 已实现 | A1（120/300 overrun）、RT2（300 overrun）证据 | 已实现（不变） | >5min 人类跑前授权另属规则层 |
| M1S-F40-05 | 1536 重载例外 | 已实现 | A1 typecheck web 暖 1536 例外（`USER-20261107-RSS-1536`） | 已实现（不变） | 冷构建仍 `BLOCKED`；例外不得泛化 |
| M1S-F40-06 | self-test 15/15 | 已实现 | `f40_test_adapter/self_test/20261106T172321Z_28704` | 已实现（不变） | 无（自测通过） |
| M1S-F40-07 | trial 4 case + GN-004 | 已实现 | `trial/**` + `gn004/{R1,R1b,R2}` CAUTION-PASS | 已实现（不变） | F40 全局闭合待人类签收 |
| M1S-F40-08 | 违规坑 | 已实现 | A1/B2/RT2 均无绕过；无 P0 | 已实现（不变） | 规则已固化；执行面靠适配器 + 审查 |

> **F40 定位不变**：基线内置组件、唯一入口与墙执行者，**不是 oracle**；F40 自身不计入 A/B/RT 产品 PASS。**F40 全局闭合仍未做**。

---

## 五、M2 定稿草稿（差异表 / owner / 证据 / 待 V-GB-2）

### 5.1 M2 delta 差异表（append-only）

| 类别 | 计数 | 明细 | 处置 |
|---|---:|---|---|
| **新增候选映射** | **18** | 15「映射漏」候选（B01-G09、B02-V10..V14、B03-D08/D09/D11、B04-F03/F15/F16、B05-E08/E10/E14）；3「真实孤立」（B04-F01、B04-F12、B04-F13） | **pending R-05/GN-004**；不删除、不自动扩展、不自我豁免 |
| **新增对账记录** | **1** | `M2-RECON-01`（本对账：M1 87 条 vs 最新证据；计数与未覆盖） | append 至 `semantic_map.delta.md §十三` |
| **删除** | **0** | append-only；不覆写 f24 冻结值与 M1 既有条目 | — |
| **变更（证据面）** | **8 域 / 25 条** | f24 3、f38 2、f39 4、URSL 2、f28 2、f34 2、f37 2、f40 8 | 只追加证据/未覆盖说明；**状态值翻转 0** |
| **提议状态翻转（待裁）** | **1** | `S5-F38-03`（`仅规划` → 建议 `待实现/已实现`；依据 RT-F38 45 案本轮复跑 PASS） | **本叶不自行翻转**；交 GN-004 / 人类裁 |
| **未覆盖** | **7 域 / 28 条** | f24-β 1、f25 10、f26 8、f27 3、f29 3、f35 1、f36 2（未启动/本轮无 fresh evidence） | 显式登记；不写成已覆盖/绿 |
| **无新增（引用既有闭合）** | **5 域 / 11 条** | f23 4、f30 2、f31 2、f32 2、f33 1 | 只读引用；不重判闭合 |

> **owner / 证据映射**：新增候选映射 → owner = GB-B lead + R-05/GN-004，证据 = `mapping_recheck_20261107.json` + `ledger/s_a2_brief.md`；对账记录 → owner = GB-M lead，证据 = 本文件 + `m2/evidence/**`；变更证据 → 各 WP owner（A1=GB-A lead，B1=GB-B lead，B2=GB-B lead，RT2=GB-RT lead，F40=f40/主线程）。

### 5.2 待 V-GB-2 条目（逐条，不得整组打包）

> 依据 spec §2.1 / §六、checklist §六、`s_a3_brief.md`（A1 卷宗）、`l1_b2_triage_brief.md`、`rt2_brief.md §十`、`s_a2_brief.md`。每条须：六值 + 前置门证据 + ≥1 次消除尝试及失败证据 + owner + 失效条件。

| # | 条目 | 六值 | 阻塞 GB2 live? | 证据 | owner | 推荐（非裁决） |
|---|---|---|---|---|---|---|
| VGB2-A1-01 | intentional-red 2（Fva2B3 `FV-2a`/`FV-2b`；缺 `unknown→running` 契约边） | FAIL（known/intentional） | 否 | `a1_final_brief.md §(2)`；`final/vgb2_dossier_20261107.md` | 模块4/模块0（s0601） | 接受 known-red + 启动 s0601 |
| VGB2-A1-02 | typecheck web 冷构建 `BLOCKED`（暖 `PASS`） | BLOCKED（冷）/ PASS（暖） | 否 | `final/known_diffs_final.md`；1536 例外 ref | module12/f27 | 暖 cache 主路径 + 冷残余接受（不申 2G） |
| VGB2-A1-03 | L1-g 135 全覆盖口径（129 复用 + 2 重跑 + 4 R9） | PASS 134 / FAIL 1 | 否 | `numbers_a1_final.json` | f27/f34 test | 接受全覆盖口径 |
| VGB2-A1-04 | 复用门时间戳 ≤6h（约 14:16 过期） | PASS（生成时） | 否 | `final/reuse_gate.json` + `gate_selftest.json` | GB-A lead | 下一波/V-GB-1 前重跑门判 |
| VGB2-A1-05 | D-T2 adapter exit / STALL 口径（L1-a-3/5/6/7/8） | 测试装置残余 | 否 | `final/**` | GB-A lead | 接受（非产品红） |
| VGB2-A1-06 | D-T3/D-T4 卫生（f24 txt 污染；pyguards flake） | 卫生残余 | 否 | `final/**` | GB-A lead | 接受并登记 |
| VGB2-B2-01 | B02-V02 FAIL（D-T3：target 非契约域，治理正确拒收） | FAIL（非产品） | 否 | `l1_b2_triage_brief.md §3.2` | GB-B lead | 按 D-T3 接受；不判产品红 |
| VGB2-B2-02 | B02-V03 FAIL（D-T5：stale `SUB_ID`） | FAIL（非产品） | 否 | `l1_b2_triage_brief.md §3.3` | GB-B lead | 按 D-T5 接受；不判产品红 |
| VGB2-B2-03 | 15 TIMEOUT（D-T4 结构性长窗） | TIMEOUT | 否 | `l1_b2_triage_brief.md §四/§七` | GB-B lead | 专用 shard 或该轮 >120s 审批 |
| VGB2-B2-04 | 5 UNDECIDABLE（B04-F15/B01-G07/B03-D03/B03-D07/B04-F14） | UNDECIDABLE | 否 | `l1_b2_triage_brief.md §六` | GB-B lead | 补 oracle 或逐条接受 |
| VGB2-B2-05 | 23 BLOCKED（长窗 12 + 共享面 2 + 缺失探针 3 + B05-E11 + 残余） | BLOCKED | 否（可分片） | `l1_b2_triage_brief.md §九` | GB-B / GB-RT lead | 逐条消除或接受 |
| VGB2-B2-06 | B01-G02 多轮 / B01-G08 三方对账 | —（未执行） | 否 | `b2_brief.md §九` | GB-B lead | 下一批补执行 |
| VGB2-B2-07 | A2 live（L3–L5）未执行 | —（未执行） | **是（A2 自身）** | `a1_final_brief.md §5` | GB-A lead | GB2 必须执行 |
| VGB2-RT-01 | 51 UNDECIDABLE（RT-S5 14 + RT-F13 29 + RT-F38 8） | UNDECIDABLE | 否（逐条） | `rt2_brief.md §十` | GB-RT lead + 各 owner | 逐条接受或补 harness |
| VGB2-B1-01 | `mapping_verified=false`（转录已验证、构造未复核） | 未验证 | 否（B1 自身） | `s_a2_brief.md §4.3`（缺 5 类证据） | GB-B lead + R-05/GN-004 | 补齐 5 类证据后翻转 |
| VGB2-B1-02 | 18 孤立路径裁决（15 扩展 + 3 真实孤立） | pending | 否 | `mapping_recheck_20261107.json` | GB-B + R-05/GN-004 | 逐条扩展或豁免（owner+失效条件） |
| VGB2-F40-01 | F40 全局闭合 / 既有脚本迁移 / wall 汇总 | 未闭合 | 否 | `f40_inclusion.md §3.2` | f40 / 主线程 | 人类签收 + 另批迁移 |
| VGB2-GLOBAL-01 | A1/A2/B2/RT2 + M2/F1/F2/V-GB-1/2/3/G2 | 未闭合 | — | 本文件 §二/§三 | GB leads / 主线程 | 逐条处置后进 GB3 |

> **阻塞口径**：上述条目均**不阻塞**本叶（M2 静态对账）；但 **VGB2-B2-07（A2 live）** 与 **VGB2-GLOBAL-01** 阻塞 GB3 收口；任何 `FAIL/BLOCKED/UNDECIDABLE` 均不得写成 PASS。

---

## 六、计数汇总（报告口径）

- **M1 计数**：基线 37 + 补充 43 + 在飞 7 = **87**；「M1 50」= 43 + 7 = **50**。
- **M2 delta 计数**：新增 **19**（18 候选映射 + 1 对账记录）；删除 **0**；变更（证据面）**8 域 / 25 条**；提议状态翻转 **1**（待裁）；未覆盖 **7 域 / 28 条**；无新增（引用既有闭合）**5 域 / 11 条**。
- **22/22 矩阵**：纳入 22 / 未纳入 0；部分纳入 **13**；F40 独立 **8**。
- **最新六值（引用，不合并口径）**：
  - A1 final：34 片/腿 = 32 PASS / 2 FAIL（intentional）/ 0 BLOCKED / 0 UNDECIDABLE / 0 STALL / 0 TIMEOUT；typecheck web 冷 `BLOCKED`（附加残余）。
  - B2 最新：path 65 = 9P / 2F / 5U / 15T / 23B / 11—；point 136 = 26P / 5F / 16U / 78B / 11—。
  - RT2 最新：98/98 有记录 = 47 PASS / 0 FAIL / 0 BLOCKED / 51 UNDECIDABLE / 0 STALL / 0 TIMEOUT。
  - B1：136↔65 diff 全 0；65 = 47 引用 + 18 孤立；`mapping_verified=false`。

---

## 七、复算命令

```powershell
# f24 主表哈希（必须等于 5D26E63D…C4B0A；变化即 BLOCKED）
Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256

# M2 静态对账（正式证据经 F40 唯一入口）
python test_reports/_harness/test_entry_adapter.py `
  --script test_reports/f24gb/m2/audit_m2_delta.py `
  --case-id s-a4-m2-static `
  --case-timeout-s 120 --whole-timeout-s 120 `
  --evidence-dir test_reports/f24gb/m2/evidence/s_a4_m2_static

# M1 既有口径复核（只读）
python test_reports/f24gb/m1/audit_delta.py
python test_reports/f24gb/m1/supplement/audit.py

# B1 映射复核（只读）
python test_reports/f24gb/channelB/registry/audit_mapping_recheck.py
```

---

## 八、三段交接

- **(1) 工程过程**：读四锚原文 + M1 双层（37/43/7）+ B1 recheck + A1 final + B2（L-1b 最新）+ RT2（第三窗口最新）+ F40 纳入 + coverage/branch gap → 逐域对账（基 6 + 补 14）→ 22/22 与 13 部分纳入最新状态 → F40 8 条 → M2 差异表/owner/证据/V-GB-2 → 静态审计（F40）。
- **(2) 交接状态**：**M2 定稿草稿完成、未闭合**。新增 19 / 删除 0 / 变更 8 域 25 条 / 提议翻转 1 / 未覆盖 7 域 28 条；**不宣称 M2 / GB1 / 基线 / 任何支线 / 产品 PASS 闭合**；**不启动 GB2/GB3**。
- **(3) 最终结果**：本文件 + `ledger/s_a4_brief.md` + `semantic_map.delta.md §十三`（append-only）+ `m2/evidence/s_a4_m2_static/**`（F40 证据：run 级 summary + case 级 9 件）。待人类/GB-M lead 复核后决定 M2 定稿与 V-GB-2 逐条裁决。

---

## 九、声明（不宣称）

- **不宣称**：M2 闭合、GB1 闭合、C-GB-5 支线级闭合、黄金基线闭合、任何支线闭合、任何产品 PASS、A1/A2/B2/RT2 任一通道闭合、F40 全局闭合。
- **不替人类裁决**：V-GB-2 逐条、V-GB-1 冻结、V-GB-3 活测入口；本文件只给差异、证据、owner 与推荐。
- **不越权**：未改 `current-note.md` / `public/**` / 产品码 / rules / 根 `AGENTS.md`；f24 冻结值与 M1 既有条目未覆写。
- **测试缺陷不转写**：D-T1~D-T5 残余按原归因保留（D-T2/D-T3/D-T4/D-T5），不写成产品红/绿。

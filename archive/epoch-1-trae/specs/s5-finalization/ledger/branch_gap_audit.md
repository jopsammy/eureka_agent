# S5 支线缺口审计（branch_gap_audit.md）

> **timestamp**：2026-11-07 08:19:38
> **性质**：**只读审计 + 静态汇总**。本文件**不宣称任何支线闭合、不跑测试、不替代四锚/各支线 checklist/current-note**；所有「已闭合/条件闭合/未闭合」均为**引用**各支线既有裁决或 `current-note.md` 2026-11-07 七字段，不由本文件重新判定。
> **目标**：在黄金基线（f24-golden-baseline）之外，列清 S5 距离**人类活测**还差什么，按支线/依赖/阻塞分类，供主线程调度。
> **写面**：`.trae/specs/s5-finalization/ledger/branch_gap_audit.md` + `test_reports/f24gb/coverage/branch_gap/**`。**未改**支线四锚 / `current-note.md` / `public/` / 产品码 / 规则。
> **状态词表**：交接三值（已闭合 / 未闭合 / 当前不可判定）+ 特殊态（条件闭合 / 审计闭合 / 预留未启动 / 冻结前身 / 未实现）。执行判定六值（PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT）只在有适配器证据处引用；**未执行写 `—`，不写绿**。
> **未闭合项计数口径**：表中「未闭组数」= 本审计归纳的**未闭合项组**粗计数（按独立阻塞面归并），**非权威数目**；权威以各支线 `checklist.md` 为准。

---

## 〇、输入与口径

| 输入 | 用途 |
|---|---|
| `s5-finalization/{spec,topology,tasks,checklist}.md` | C1–C12 / V1–V6 / 波次 / 台账 / CP0–CP6b |
| `f24-golden-baseline/ledger/coverage_matrix.md` | 22 行支线静态覆盖矩阵 + f25/f26 在飞项 |
| `current-note.md` 2026-11-07 七字段（首屏） | 现行唯一权威现状 |
| 各支线 `spec.md` / `note.md` 首屏 + `checklist.md` 关键状态 | 逐支线缺口 |
| `test_reports/f24gb/GB1_STATIC_SUMMARY.md` / `coverage/*` | 黄金基线 GB1 静态结论 |

**基线事实（引用，不改写）**：f24-golden-baseline 的使命 = 「前 S5 基线的尾部重建」，**覆盖全部 S5 + F40**（22/22 纳入）；其 GB1 静态四路已产出，但 **A1 未闭合 / B2 与 RT2 未启动 / M2、F1、F2、V-GB-1/2/3、G2 未做**。**未执行前不得宣称分发基线最终冻结**。

---

## 一、总览计数（静态，本审计归纳）

| 项 | 值 |
|---|---:|
| 审计支线行数 | 22（f23~f40 + f24-β + f24-golden-baseline + f37 前身 + URSL；与 coverage_matrix 对齐） |
| 已闭合（引用） | 4：f23 / f30 / f32 / f33 |
| 条件闭合 / 审计闭合（引用） | 2：f24-dual-channel（条件） / f31（审计） |
| 未闭合 / 未实现 | 12：f25 f26 f27 f28 f29 f34 f36 f37 f38 f39 f40 URSL |
| 预留未启动 | 2：f24-β / f35 |
| 规划中·执行中 | 1：f24-golden-baseline |
| 冻结前身 | 1：f37-b7-reconcile-overhaul |
| **未闭合项组（粗计）** | **≈61**（见逐支线表；非权威） |
| 可并行（无新依赖/无新人类裁决） | f24-golden-baseline GB2 准备、f37 H-14f 准备、f40 收口材料、f34 CP-f34-2 补证、f36 W7 文书 |
| 必须等依赖 | f29 WP7/8/9、f27 R1~R5、f39 W1、f38 Track A/B、f36 W6 |
| 只等人类裁决 | V-GB-1/2/3、f38 V1、f25 V4、f26 V3 签发 + Q1–Q15、f37 签收、f34 N6/N7/N13、f24-β 触发范围 |

---

## 二、逐支线缺口表

> 列含义：**未闭组数** = 粗计数；**可并行** = 当前是否可在不等待其它支线/新裁决的情况推进（资源门另计）。

| # | 支线 | 当前状态 | 已闭合证据（引用） | 未闭合项（组） | 未闭组数 | 依赖（谁阻塞它） | 可并行 | 需人类 [V] / GN-004 | 下一动作 | owner |
|---:|---|---|---|---|---:|---|---|---|---|---|
| 1 | **f23-ac-paradigm-migration** | **已闭合**（2026-10-17；E6/E6b 2026-10-18） | `ledger/closure_20261017.md`、`ledger/E6_s0s1_conversion.md`；`.eureka/` 全形态 | 无阻塞残项（两项遗留已移交后续波次） | 0 | — | 是（只读消费） | 已过 T1/T3 | 维持只读；其 rules/skills 作为上游基线 | f23 |
| 2 | **f24-dual-channel-suite** | **条件闭合**（2026-10-21；T3 六审警示放行 + SB-A′） | `test_reports/f24/**`；T3 六审；`selfcheck_audit.md` | B-07b；G2 PinnedTodoPanel UI 环；P5 R3/R5/R9；执行面 28/136（108 缺口由基线承接） | 3 | f23（已闭合） | 是（残余处置） | GN-004 已过；残余处置需人类知悉 | 残余转 f24-golden-baseline / f24-β 统一处置 | f24 |
| 3 | **f24-beta-final-freeze** | **预留·未启动** | `f24-beta-final-freeze/{spec,note,tasks,checklist,topology}.md`（占位） | 触发条件未满足：S5 全支线闭合 + 分发前 + 主线程显式激活；范围 D9/D11 未裁 | 1 | **全部 S5 支线**（尤其 f24-golden-baseline） | 否（收口门） | 人类 [V] + GN-004 T3 | 等待触发；先做前置黄金基线 | 主线程 / F24-β |
| 4 | **f24-golden-baseline** | **规划中·GB1 执行中**（T1-R5 警示放行；GB1 未闭合） | `test_reports/f24gb/{m1,channelA,channelB,redteam}/**`；`ledger/{m1,b1,rt1,a1,a1_retry}_brief.md`；`GB1_STATIC_SUMMARY.md` | ① A1 未闭合（R7/R8/R9 known-red、L1-e-1 D-T5、L1-g 2 文件资源 BLOCKED）；② B1 `mapping_verified=false` + 18 孤立 + 108 点/58 路径未执行；③ RT1 98 案 NOT_RUN；④ B2/RT2 未启动；⑤ M2/F1/F2/V-GB-1/2/3/G2 未做 | 5 | V-GB-2（A1 残余裁决）、资源门（14 BLOCKED）、共享窗口（GB2 live） | 部分（静态/文档可并行；live 需单窗口） | **V-GB-1 / V-GB-2（逐条）/ V-GB-3** + GN-004 T3 + G2 | ① 逐案重跑 A1 14 BLOCKED 或登记残余；② 人类裁 V-GB-2 后启 B2/RT2；③ GB-LIVE prep → 三通道 → F1/F2 | GB leads / 主线程 |
| 5 | **f25-eureka-planning-system** | **未闭合** | A 批 P1/P2/P3/T1/H1/FC12 闭合；H2 单点闭合；K6 runtime；`test_reports/f25/**` | ① C4 实际拉起；② 通道 B（H3 `当前不可判定`）；③ I1/I2 live 缺口；④ V4 语义冻结；⑤ C1 装配正文合并 + W2/W3 未闭 | 5 | f23（已闭合）；V4（人类） | 部分（离线 WP 可并行） | **V4**（人类）；GN-004 T1 已过 | 主线程呈 V4；获 dev 窗口后跑 H3 通道 B；MIS-1 收口合并 | f25 / GL-S5-PLAN |
| 6 | **f26-mode-switch-system** | **未闭合**（三档 + 启闭） | WP1/2/4/5/6/7 通道 A 绿；C2 治理子句/C3/C9 绿；疯狂档 Geass 免裁机制（GREEN e22 16P+1S / u0 62P / madoka 22P）；疯狂档提示词 + G0（20P/7skip） | ① 真实 dev prompt 注入 / 疯狂档行为级（无 question、不暂停）live 未闭；② 疯狂档 Geass 预授权 live 未闭；③ **V3 人类签发待确认**（契约已由 Geass 落 1.1.0）；④ Q1–Q15 待裁；⑤ C2 chat provider 401；六组合通道 B | 5 | V3 签发；dev/共享桥窗口 | 部分（无 dev 的机器面可并行） | **V3**（人类）+ Q1–Q15；GN-004 两轮警示放行 | 主线程确认 V3 终态；协同窗口跑疯狂档/指挥档 live；收 Q1–Q15 | f26 / GL-S5-MODE |
| 7 | **f27-agent-cluster-tree** | **未闭合**（W1-β 承接） | contract 1.0.0 落定；IS2 三叶交付；27/27 绿 + web typecheck 0；F3/F4 节点动作接线；WP-F 基准在案 | ① 生产实现未改 / W1-β 未闭合；② R1~R5 未启动；③ CP1–CP4 `当前不可判定`、CP5/CP6 未闭；④ 契约投影/CHANGELOG/节点动作收尾；⑤ B7 桥稳定门未过 | 5 | **B7 桥稳定**；f34 协同窗口；f24 基线 | 部分（非 live 的收口材料可并行） | CP-V（GN-004 + 人类 [V]）；GN-004 T1 已过 | 等 B7 稳定 → R9 V1→V4；补投影锁定/CHANGELOG；再送 CP-V | W1-β / f27 |
| 8 | **f28-capability-fusion** | **未闭合**（无一条判据整条闭合） | C3 机器面（生产桥全量路由 + 12 能力 200/403）；C4-a~d；C5 三面；C6 fork 子项；C8 本支线通道 B | ① C1/C2/C4/C6 残余/C8 未闭；② C7 public 半项 `当前不可判定`；③ Q1–Q7 待裁；④ 8770 部署面仍旧码；⑤ 收口预审 = 闸门包 | 5 | f26（madoka 令牌；已过）；人类 Q1–Q7 | 部分（非 live 可并行） | Q1–Q7（人类）；GN-004 T3 待 | 主线程裁 Q1–Q7；按裁决补 P0 口径/P1 实现；再收口预审 | f28 / GL-S5-MODE |
| 9 | **f29-runtime-config** | **未闭合** | WP2/WP4/WP5/FC2/FC4/FC5/V2b 已闭；WP2 三案 38/38；CP2 GN-004 CAUTION-PASS | ① WP7/WP8/WP9 未开始；② CP2/CP3/CP4 未闭；③ f29 CP6 未启动 | 3 | f25 骨架（WP7/8/9）；V2 触核授权；f23（已闭合） | 部分（非核段可并行） | V2（已在批#1 批准，按支线留痕）；GN-004 CP2/CP4 已过 | 等 f25 骨架 → WP7/8/9；办 CP4 B-2 人类收口 | f29 / GL-S5-PLAN |
| 10 | **f30-brand-presentation** | **已闭合**（2026-10-21 H1 终裁） | `test_reports/f30/**`（A 26/26 + B J1–J6）；`modules/模块11_品牌资产/` | 残余（法律文本 / ⑪转 f26 / V1–V3）不阻断 C6 | 0 | — | 是（只读） | V5 已由 H1 覆盖 | 维持只读 | f30 |
| 11 | **f31-architecture-audit** | **审计闭合**（2026-10-21 人类终裁） | `.trae/documents/f31/**`；`test_reports/f31/**`；P1-C1 216 分析 | 执行期清理 / D3 agent 行·UI 门 / **P1 67 项执行** / F4 正式替换（可选） | 0（审计面） | f23（已闭合） | 是（残余另账） | C12 承载；T3 已过 | P1 67 项在 CP6 前关闭或人类显式接受 | f31 |
| 12 | **f32-guidance-reconciliation** | **已闭合**（2026-10-18） | `f32/ledger/closure.md`；`test_reports/f32/**` | 观察项/残余（不阻断） | 0 | — | 是 | 已过 T3 | 维持只读 | f32 |
| 13 | **f33-cherry-skill-harvest** | **已闭合**（2026-10-21） | `test_reports/f33/**` | G6 孤儿 / D1 / D2 / D7 残余登记 | 0 | — | 是 | GN-004 警示放行 | 维持只读 | f33 |
| 14 | **f34-subagent-hang-guard** | **未闭合** | C-f34-3 已闭合（授权口径：授权 + 通道 A/B 证据 T1/T8 子集；R2-4 授权）；T3-1/3-2/3-4；B2 已部署实机 T1/T8 | ① **CP-f34-2 未闭合**（T1/T8 移出同窗，未在本批总管）；② root-auto 真实路径 `当前不可判定`（fake 注入）；③ T3-5 / N6/N7/N13 待裁；④ 双通道全绿未达 | 4 | root-auto 真实样本；人类 N6/N7/N13 | 部分（补证可并行） | T3-5 / N6/N7/N13（人类）；GN-004 警示放行 | 造真实 root-auto 样本；裁 N6/N7/N13；补 CP-f34-2 证据 | f34 |
| 15 | **f35-ux-soundscape** | **未启动**（B0 设计完成） | `test_reports/f35/b0/{package,event_inventory,design,test_plan}.md` | ① D1–D5 待裁；② C1 清单未经人类确认；③ 观测面/资产/持久化未实现；④ 双通道未执行 | 4 | 人类 D1–D5 | 否（需先裁） | D1–D5（人类） | 呈裁 D1–D5 → B1 确认 → B2 实现 | f35 |
| 16 | **f36-kernel-independence** | **未闭合**（W6 集成 / W7 收口未完成） | `test_reports/f36/b0/**`；`f36/ledger/**`；D15 已确认 | ① W6 集成；② W7 收口；③ C-f36-1 人类批准待；④ 共享核/桥重启须协同 | 3 | 共享核/桥协同窗口 | 部分（W7 文书可并行） | C-f36-1（人类）；GN-004 T3 | 先做 W7 文书；等协同窗口做 W6 | f36 |
| 17 | **f37-homura-s-gun** | **未最终闭合** | W1–W4 闭合（CAUTION-PASS）；W5 机器闭环 + T3 接受；W6/H-13 P0 dev 验证通过；H-13d v2；CH-HSG-2 6 契约 + CH-HSG-1 1.1.0 已落 public | ① H-14f 未启动（H-14b/c/d/e 已落）；② legacy 86 物理封存 / U1 tombstone 未执行；③ `.anchors` 未归档；④ C-HSG-6/C-HSG-12 未闭；⑤ 人类签收 | 5 | H-14f；人类签收 | 部分（H-14f 材料可并行） | **人类签收**；GN-004 T3 已接受 | 落 H-14f 审查包；封存 legacy 86；送人类签收 | GL-S5-F37 / f37 |
| 18 | **f37-b7-reconcile-overhaul** | **冻结前身** | 历史基线 | B7 未闭合；R9 L2-LIVE 暂停；不再新增 W1–W7 | 1 | — | 否（历史） | — | 仅作对照；不推进 | — |
| 19 | **f38-cui-panguan-system** | **未闭合** | 规划 00/01/02/03/05/06/04/scenarios/07；T1/R2/R3 CAUTION-PASS（HARD=0）；R1 红队 HARD=0 | ① **V1 spec 冻结待人类**；② Track A/B 未实现；③ 550k 未授权；④ external oracle 未接线 → 48/48 UNDECIDABLE | 4 | V1（人类）；550k 授权 | 否（实现需 V1） | **V1**（人类）；GN-004 R4 待 | 呈 V1；批准后 Track A/B 实现 + oracle 接线 | f38 |
| 20 | **f39-unified-termination** | **未实现 / 未闭合** | W0 契约草案 + 验证证据；T1 v14 警示放行 + W0 审查 P0=0；T10/T11/T13(B/root)/LIVE-1/2/3 曾 PASS；**T10 main runId parity 4 样本 exact PASS** | ① W1 实现未开始；② T11 专用 turn1→turn2 重跑 + 探针 exit/oracle 修复；③ heavy：R4Integration / typecheck web 1536 资源 BLOCKED；④ 最终闭合 + G2 | 4 | V1/V2 冻结/授权；资源（1536 例外已批但仍触门） | 部分（T11 探针修复可并行） | V1/V2（人类）；GN-004 T1 已过 | 修 T11 探针与 exit code；推进 W1 实现；资源项按批 1536 复跑或登记 | f39 |
| 21 | **f40-test-entry-adapter** | **未闭合**（C1–C12 成立；R1/R1b/R2 CAUTION-PASS） | `test_reports/_harness/test_entry_adapter.py`；self-test 15/15（9.567s）；trial 4 case PASS；`f40_test_adapter/gn004/**`；AGENTS §4.13/§4.10/§4.16 已上提 | ① 人类签收 / 全局闭合；② 既有脚本迁移 / CI 强制拦截；③ 非 Windows 移植；④ 残余 O4/O6（R2 接受） | 3 | 人类签收；后续批次 | 部分（收口材料可并行） | **人类签收**；GN-004 R2 已过 | 备签收材料；排期脚本迁移；登记残余 | f40 |
| 22 | **ursl-undo-semantics** | **未闭合**（P0 规划面完成候选） | 五档在盘；GN-004 T1 R17 警示放行；P2a/P2c/P3.2 执行态；编译器 GREEN 98P/12S + RED 12F | ① U1 候选→闭合；② U2–U12 未闭合；③ P1–P5 未开工；④ V-URSL-1 待呈递；真机 undo/recovery live 未做 | 4 | 人类 V-URSL-1；F28/F38 依赖 | 部分（P0/P1 非 live 可并行） | **V-URSL-1**（人类）；GN-004 T1 已过 | 呈 V-URSL-1；按 P1–P5 波次开工 | URSL |

---

## 三、单列专项

### 3.1 f25 / f26 疯狂·指挥模式「在飞项」（每波回查，不改变支线状态）

| ID | 支线 | 在飞项 | 状态 | 证据 | 回查触发/判据 | owner |
|---|---|---|---|---|---|---|
| **F26-MAD-01** | f26 | 疯狂档 Geass 免裁决机制 | **代码已修 / live 未闭合** | 变更档 `20261107_模块0_疯狂档Geass预授权机制.md`；GREEN e22 16P+1S / u0 62P / madoka 22P；RED e22 1F | 真实 dev：contract 自动批准 + 派发 Geass；U1 `source=规则引擎` + `【疯狂档预授权】`；常规/指挥不变；档位不可读 fail-closed | f26 |
| **F26-MAD-02** | f26 | 疯狂档提示词 + G0 角色纪律 | **机器面 GREEN / live 未闭合** | `test_reports/f26/prompt_segments_20261107/**`；变更档 `20261107_模块0_f26疯狂档提示词与G0锚定.md` | 真实 dev prompt 注入：疯狂档无 question、不暂停；指挥档关键设计分叉请示；G0 显式调用可核 | f26 |
| **F26-CMD-01** | f26 | 指挥档行为纪律（WP9 / f26-C9） | **契约/设备面有证据；行为级 live 未闭** | `test_reports/f26/wp9_command/**`、`wp1_contract/**` | 指挥档 preset 字段可机械核；真实回合「中间不请示、关键节点汇报」 | f26 |
| **F25-PLAN-01** | f25 | H3 真实回合 MDLT（通道 B） | **当前不可判定** | `f25/note.md` §九/§十二；H3 + 通道 A | 注入→行为→事件→UI→持久化逐环机判 | f25 |
| **F25-PLAN-02** | f25 | C4 规划体系实际拉起 | 未闭合 | `test_reports/f25/**`；note §十~十四 | 真实 UI/提示词拉起规划态 → 四锚 → T1 | f25 |
| **F25-PLAN-03** | f25 | K6 runtime 自动命名 / 会话命名 | runtime 已闭；dev/renderer 端 **当前不可判定** | `f25/note.md` §十三/§十八 | dev/renderer 端自动命名生效；核/DB/UI 三方一致 | f25 |
| **F25-PLAN-04** | f25 | V4 语义冻结 | **未决（待人类 [V]）** | `f25/spec.md` §二.2；`s5-finalization/spec.md` V4 | 人类显式批准；四锚与 `.eureka` 约定冻结留痕 | f25 / 主线程 |

### 3.2 f27 W1-β

- **状态**：未闭合；生产实现未改；contract 1.0.0 已落定；IS2 三叶交付；27/27 + web typecheck 0；F3/F4 节点动作接线；WP-F 基准在案。
- **未闭**：R1~R5 未启动；CP1–CP4 `当前不可判定`；CP5/CP6 未闭；B7 桥稳定门未过；契约投影锁定/CHANGELOG/节点动作收尾。
- **阻塞**：B7 桥稳定；f34 协同窗口；f24 基线。
- **人类/GN-004**：CP-V（GN-004 + 人类 [V]）；T1 已过。

### 3.3 f34 CP-f34-2

- **状态**：**未闭合**（checklist 第十六节：C-f34-3 已闭合〔授权口径〕，**CP-f34-2 未闭合**）。
- **原因**：T1/T8 移出本批同窗、未在本批总管；双通道全绿（C-f34-3 整支）在授权口径下仅 T1/T8 子集；root-auto 真实路径仍 `当前不可判定`（fake provider 注入）。
- **下一动作**：造真实 root-auto 样本（非 fake）；补 T1/T8 受管证据；人类裁 T3-5 / N6 / N7 / N13。
- **注意**：不得把「C-f34-3 授权口径闭合」写成「CP-f34-2 闭合」或「f34 支线总闭合」。

### 3.4 f37 W5 / H-13

- **W5**：机器闭环 + T3 接受（警示放行，r3 P0=0/P1=0/P2=7）；H-10/H-11/H-12。
- **H-13**：P0 产品 dev 验证通过；**H-13d v2 = 已闭合（样张口径）**（archive 86 / 87·88·173·87·88；边界 session 命中 PASS），**仅剩人类签收**。
- **未闭合**：H-14f 未启动（H-14b/c/d/e 已落）；legacy 86 物理封存/U1 tombstone 未执行；`.anchors` 未归档；C-HSG-6/C-HSG-12 未闭；F37 最终闭合未成立。
- **W3 软门**：**F37-SYS 软门 = W3 第一项**（f24-β 与 S5 T3 之前）；红/不可判 ⇒ C7/C8 显式登记「anchor 运行正确性当前不可判定」残余，不压 V6。

### 3.5 f38 V1 / 实现

- **V1**：spec 冻结待人类（V1.1 详细裁决点、V2–V4 未裁）。
- **实现**：Track A/B **未实现**；550k 未授权；external oracle 未接线 → 48/48 `UNDECIDABLE`。
- **已闭/已证**：规划产物齐；T1/R2/R3 CAUTION-PASS（HARD=0）；R1 红队 HARD=0；A-5 确定性核 45 PASS / 0 FAIL / 8 UNDECIDABLE。
- **阻塞**：V1 人类裁决；550k 授权。

### 3.6 f39 T11 / heavy

- **T11**：本次 `T11_turn1_origin_nodes=false` = **D-T3 fixture**（current scene 仅 root、archive history=11）；**前次 T11 PASS 仍为历史有效证据**；不得据此判产品 FAIL。需**专用 turn1→turn2 重跑 + 探针 exit/oracle 修复**。
- **heavy**：renderer-browser 3/4 PASS（ClusterTreeTrigger / ClusterTreeReuse / terminalFacts）；**R4Integration BLOCKED(resource ≈1529MB/1536)**；**typecheck web BLOCKED(resource ≈1631MB/1536，4 次)**；1536 例外已获人类批准，**不得再高**，未过门不得写 PASS。
- **T10**：main runId parity 已 4 样本 exact PASS（值 `run:session_1793978118441_d9mfzv4eu:1794000867528:2`，mismatches=[]）。
- **未闭**：W1 实现；最终闭合 + G2。

### 3.7 f40 正式闭合

- **已成立**：C1–C12；R1/R1b/R2 警示放行（无 HARD/SOFT_BLOCK）；self-test 15/15；trial 4 case PASS；AGENTS §4.13/§4.10/§4.16 已上提。
- **未闭**：人类签收 / 全局闭合裁决；既有脚本迁移 + CI 强制拦截；非 Windows 移植；残余 O4（自然退出后代清理）/ O6（资源读数未知 fail-open，R2 接受）。
- **注意**：F40 是「唯一测试入口 + 墙执行者」，**不是 oracle**；它不替代 A/B/RT 的判据。

### 3.8 f24-β 触发条件

- **触发三项同时满足**：① S5 **全部支线闭合**；② **分发前**窗口；③ **主线程显式激活**。
- **范围未定**：D9/D11 未裁；未裁前按「含 f33–f37 的 S5 相关支线」**从严理解**，不得静默缩窄。
- **前置**：F37-SYS 软门 → f24-β → S5 GN-004 T3 → V6。
- **顺序约束**：`CH-HSG-2` 若晚于 f24-β 落地，则 f24-β 冻结自动失效并须复跑；或 CH-HSG-2 先于 f24-β。二者不得静默并存。
- **闭合**：人类 [V] + GN-004 T3 + 冻结快照（C2b）。

---

## 四、人类活测前必须满足的硬清单（机器面；V6/T3/CP6/G2 已移出 → §四.1）

> 来源：`s5-finalization/spec.md`（C1–C12/V1–V6）+ `checklist.md`（C1–C12 证据映射 / CP6）+ `f24-golden-baseline/spec.md`（V-GB-1/2/3）+ `rules-5 §1.4`（G2）。**任一未满足 = 不得进入人类活测。**
> **2026-11-07 裁决对齐（S5_REPLAN_v2 / `topology.md §十七`）**：**V6/T3/CP6/G2 已从「人类活测前硬清单」移出，改列「人类活测后总冻结门」（见 §四.1）**；下表对应行保留原文并标注「已移出」；本清单其余判据不变。

| # | 硬条件 | 当前状态（引用） | 缺口/待办 | 证据落点 |
|---|---|---|---|---|
| C1 | 9 支（f23~f31）各达各自闭合判据 | f23/f30/f32/f33 已闭；f31 审计闭；f24 条件闭；f25/f26/f27/f28/f29 未闭 | 5 支未闭 | 各支线 checklist |
| C2 | 全局双通道（f24）全支线落地后可复跑全绿 | f24 条件闭合；执行面 28/136 | 108 缺口由基线补；全量复跑未做 | `test_reports/f24/**` |
| C2b | F24-β 分发前再冻结（零劣化） | 预留未启动 | 触发三项未满足；**范围已裁 = A（从严，含 f33–f37，只锁范围不触发；2026-11-07）**；原文保真 = 范围 D9/D11 未裁 | `test_reports/f24/beta/` |
| C3 | AC 全谱融汇迁移无未归因分歧 | f23 已闭合 | 无阻塞 | f23 ledger |
| C4 | 规划体系可实际拉起并产出四锚 | f25 未闭（C4 未闭） | 真实拉起 + 通道 B | `test_reports/f25/**` |
| C5 | 三档 × 启闭六组合不改代码切换；狂奔下 GN-004 在岗 | f26 未闭（live 未闭；Q1–Q15；V3 签发待确认） | 六组合通道 B + 疯狂/指挥 live | `test_reports/f26/**` |
| C6 | 产品身份 Eureka Agent；品牌/更新/logo/ui 一致 | f30 已闭合 | 残余（法律文本等）不阻断 | `test_reports/f30/**` |
| C7 | 各支线活测清单 + 根目录活测总索引（含 F37 行）+ 人类坐签 | 未闭合 | 9 份清单 + 总索引 + 坐签；F37-SYS 残余登记 | 文档 + 坐签 |
| C8 | GN-004 T3 通过/警示放行（无 SOFT_BLOCK）+ 人类批准 | 未做（T3 待） | 交付前 T3 + F37/f27 写面对照表 | 审查记录 |
| C9 | 集群树（f27）整树可视化/点进/终止+留言/跟手 | f27 未闭 | W1-β R1~R5 + CP-V | `test_reports/f27/**` |
| C10 | 能力融汇（f28）机制/桥/渲染贯通 | f28 未闭 | C1/C2/C4/C6 残余/C8；Q1–Q7 | `test_reports/f28/**` |
| C11 | 运行时配置（f29）init/迁移/热加载/命名生效 | f29 未闭 | WP7/8/9；CP2/3/4/6 | `test_reports/f29/**` |
| C12 | 架构审计与清理（f31）闭合 | 审计闭合 | P1 67 项执行在 CP6 前关闭或人类显式接受 | `test_reports/f31/**` |
| V1 | S5 分支分解与拓扑基线批准 | **已满足**（2026-10-14 人类 V1 批准） | 后续拓扑变更需重批 | spec §十 |
| V2 | 核定向改核授权（按支线一次性） | **批#1 已批准**（两 scope） | 按支线留痕；超范围再请示 | `AGENTS.md §4.2` |
| V3 | U7 契约（`governance_mode_preset`）冻结 | **待确认**：契约已由 Geass 落 1.1.0（四文件 + presets 1.0.0），但 spec 交接仍记「V3 未签发」 | 主线程确认人类签发终态；未签发则 f26 W1-MODE 门未过 | `test_reports/f26/wp0_contract/**` |
| V4 | 产品侧规划体系语义冻结 + `.eureka` 六目录约定 | **未决**（待人类） | 呈 V4；f25 定稿前 | `f25/spec.md` §二.2 |
| V5 | 品牌身份定稿 | **已满足**（f30 H1 终裁 2026-10-21） | — | f30 证据 |
| ~~V6~~ | ~~S5 收尾总门批准（发布版验收）~~ | **已移出 → §四.1（活测后总冻结门）**；原文保真 = 未做（交付前） | 原：末尾总签 / CP6 | CP6 |
| ~~GN-004 T3~~ | ~~交付前独立审查 = 通过/警示放行（无 SOFT_BLOCK）~~ | **已移出 → §四.1（活测后总冻结门）**；原文保真 = 未做 | 原：W3：F37-SYS 软门 → f24-β → T3 → V6 | 审查记录 |
| V-GB-1 | 基线可信度定义（R-GB 可作为基线冻结） | **未裁决**（GB3 收口后 / GB4 前） | GN-004 T3 + 人类批准；后续变更须走此门 | `test_reports/f24gb/freeze/` |
| V-GB-2 | 残余裁决（A/B/RT 每一项 FAIL/BLOCKED/UNDECIDABLE 逐条处置） | **未裁决**（GB3 末） | 逐条「接受/修复/暂停」+ 前置验证证据 + 消除尝试失败证据 + owner；默认不关闭 | `test_reports/f24gb/**` |
| V-GB-3 | 分发前接受（通过闸门放行） | **未裁决**（GB4 末） | 人类批准；未批准不得收口 | `test_reports/f24gb/freeze/` |
| ~~G2~~ | ~~主线程全局锚点同步（current-note 七字段）~~ | **已移出 → §四.1（活测后总冻结门）**；原文保真 = 未做（GB3 closeout） | 原：子代理只读；未同步即全局未闭合 | `current-note.md` |

**结论（本节起；2026-11-07 裁决对齐）**：人类活测前（机器面）须满足 **C1/C2/C4/C5/C7/C8/C9/C10/C11 + C2b + V3/V4 + V-GB-1/2/3**；**V6/T3/CP6/G2 已移出 → §四.1「人类活测后总冻结门」**。C3/C6/C12 已满足，V1/V2/V5 已满足。
**〔原文保真·已 supersede〕** 原结论：「人类活测前，C1/C2/C4/C5/C7/C8/C9/C10/C11 + C2b + V3/V4/V6 + GN-004 T3 + V-GB-1/2/3 + G2 均未满足；C3/C6/C12 已满足，V1/V2/V5 已满足。」

### 四.1 人类活测后总冻结门（2026-11-07 裁决对齐；V6/T3/CP6/G2 移入）

> **来源**：`topology.md §十七`（17.1）+ `S5_REPLAN_v2.md §八` + `DECISION_ALIGNMENT.md §九.1/§九.3`。**这些门归「人类活测后总冻结门」组，不再属人类活测前硬清单**；其中 **T3 的机器门在 W8 执行、其总冻结签发随 V6 段**（详见 §17.1 终门顺序）。

| # | 门 | 新位置 / 语义 | 备注 |
|---|---|---|---|
| V6 | S5 收尾总门（黄金基线总冻结） | **人类活测后总冻结**：F37-SYS → f24-β → T3 → 人类活测 → 新问题回归 →（若改动则 f24-β 增量再冻结）→ **V6** → G2 | 判据 = 人类活测无问题 + 新问题回归闭合后整体一次性冻结；不得用当前已知残余冒充「活测后新问题」 |
| GN-004 T3 | 交付前独立审查（通过/警示放行，无 SOFT_BLOCK） | 机器收口门（W8）执行；其**总冻结签发随 V6 段** | 四锚全文 + documents + note 不限读 |
| CP6 | 末尾总签 | **末尾总签并入 V6 活测后总冻结段**；CP6 机器面前置（C1–C12 + C2b + C8 + CP6b）仍在人类活测前完成 | 避免 CP6 与 V6 双语义 |
| G2 | 全局锚点同步 | **V6 后**：主线程提交 → Homura 更新 → 主线程验收 | 主线程不代写 `current-note`；未过 G2 不得宣称全局闭合 |

**不宣称**：本清单不宣称任何门已通过、不宣称任何闭合；接受 ≠ 闭合；暂缓 ≠ 拒绝；条件通过 ≠ 终态。

---

## 五、3 条并行车道建议

### 车道 A｜可立即并行（无新依赖、无新人类裁决；资源门另计）

1. **f24-golden-baseline GB2/RT2 准备**：在 V-GB-2 未裁前，先做 GB-LIVE prep + 注入调度门 + 65/136/98 注册表静态复核 + A1 14 BLOCKED 逐案重跑（默认 1024；仅两个重载面用已批 1536）。**不得自行升 1536，不得改写 known-red。**
2. **f37 H-14f 准备**：H-14c/d/e 已落，先备 H-14f 审查包 + legacy 86 封存方案 + `.anchors` 归档方案（文档/静态，不压 V6）。
3. **f34 CP-f34-2 补证**：造真实 root-auto 样本（非 fake）+ 补 T1/T8 受管证据（live 需协同窗口时按窗口执行）。
4. **f40 收口材料**：签收包整理 + 既有脚本迁移清单 + 非 Windows 移植评估（不跑测试）。
5. **f36 W7 文书**：W7 收口文书 + 共享核/桥协同窗口申请材料（不重启共享面）。

### 车道 B｜必须等依赖（依赖满足才可推进）

1. **f29 WP7/8/9**：等 **f25 骨架** + V2 触核留痕。
2. **f27 R1~R5**：等 **B7 桥稳定** + f34 协同窗口。
3. **f36 W6**：等**共享核/桥协同窗口**。
4. **f39 W1 实现**：等 **V1/V2 冻结/授权**；heavy 项按 1536 例外复跑或登记残余。
5. **f38 Track A/B**：等 **V1 人类裁决** + 550k 授权。
6. **f24-β**：等**全部支线闭合** + 分发前 + 主线程显式激活（收口门，不在并行车道内启动）。

### 车道 C｜只等人类裁决（机器面已就绪，不动手等裁决）

1. **V-GB-1 / V-GB-2（逐条）/ V-GB-3**：基线可信度、残余处置、分发前接受。
2. **f38 V1**：spec 冻结。
3. **f25 V4**：规划体系语义冻结 + `.eureka` 六目录约定。
4. **f26 V3 签发终态 + Q1–Q15**：确认 V3 是否已签发；裁 Q1–Q15。
5. **f37 人类签收**（H-13d v2 仅剩签收）+ H-14f 终验。
6. **f34 T3-5 / N6 / N7 / N13**。
7. **f24-β 触发范围 D9/D11**。
8. **f35 D1–D5**（不在 C1–C12，但影响 B1 启动）。
9. **URSL V-URSL-1**。
10. **f40 人类签收 / 全局闭合**。

---

## 六、最关键的 5 个全局阻塞（供主线程优先处理）

| # | 阻塞 | 影响面 | 为什么关键 | 解除动作 |
|---:|---|---|---|---|
| 1 | **V-GB-2（A1 残余逐条裁决）** | f24-golden-baseline → f24-β → 人类活测 | A1 未闭合（R7/R8/R9 known-red、L1-e-1 D-T5、L1-g 2 文件资源）+ 14 BLOCKED；不裁则 GB2 无法启动、基线不可信 | 人类逐条「接受/修复/暂停」+ 前置验证/消除失败证据 + owner |
| 2 | **V3 签发终态 + f26 live** | C5 / 签收① / 模式体验 | 契约已落但 spec 记「未签发」；疯狂/指挥行为级 live 未闭；六组合通道 B 未做 | 主线程确认 V3 终态；协同窗口跑疯狂/指挥 live + 六组合 |
| 3 | **f25 C4 + V4** | C4 / 签收② / f29 骨架 | 规划体系「实际拉起」未证；V4 未冻结阻塞 f25 定稿与 f29 WP7/8/9 | 呈 V4；dev 窗口跑 C4/通道 B |
| 4 | **f24-β 触发条件（全部支线闭合 + 分发前 + 范围 D9/D11）** | C2b / 分发基线 / V6 | 未执行前不得宣称分发基线冻结；范围未裁不得静默缩窄 | 先收 C1；裁 D9/D11；主线程显式激活 |
| 5 | **GN-004 T3 + G2 + 人类总签** | C8 / CP6 / V6 | 交付前独立审查与全局锚点同步是全局闭合前置；未过不得宣称闭合 | W3：F37-SYS 软门 → f24-β → T3 → V6；主线程同步 current-note |

> **次级全局阻塞**：f27 B7 桥稳定门（C9）、f38 V1（C 外但 S5 相关）、f39 heavy 资源门（1536 例外仍触门）。**f32/f33/f23/f30/f31 已不构成全局阻塞。**

---

## 七、当前不可判定登记（不得写成红/绿）

| 项 | 原因 | 归属 | 处置 |
|---|---|---|---|
| f39 T11 本次 fixture | D-T3（current scene 仅 root / archive history=11） | f39 | 专用 turn1→turn2 重跑；前次 PASS 保留 |
| f39 R4Integration / typecheck web | D-T4/资源（1529/1631MB vs 1536） | f39 | 按批 1536 复跑或登记 BLOCKED |
| f24 A1 L1-g 残余 2 文件 | 资源 BLOCKED | f24-golden-baseline | 逐案重跑或登记 |
| f24 136 B 点执行面 | 108 未执行 / 58 路径 | f24-golden-baseline | GB2/RT2 |
| f34 root-auto 真实路径 | fake provider 注入 | f34 | 真实样本 |
| f38 48/48 | external oracle 未接线 | f38 | V1 后接线 |
| f40 `.eureka/skills/**` mtime 归因（O8） | 具体写者未知 | f40 | R2 判非 F40；保留残余 |

---

## 八、复算与只读断言

```powershell
# 本审计不执行测试；以下仅静态核对
# 权威现状（只读）
Get-Content -LiteralPath "current-note.md" -TotalCount 20
# 覆盖矩阵行数（22）
(Select-String -LiteralPath ".trae/specs/f24-golden-baseline/ledger/coverage_matrix.md" -Pattern '^\| \d+ \|').Count
# f24 主表哈希（不得变）
Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256
```

> **声明**：本文件为**静态审计**，未运行任何测试、未启 dev、未碰共享核/桥、未写产品码/契约/规则/current-note。所有状态均为引用；**不宣称任何支线闭合**。若与各支线四锚或 `current-note.md` 冲突，以后者为准。

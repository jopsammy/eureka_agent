# f24-golden-baseline · S5 黄金基线覆盖矩阵（coverage_matrix.md）

> **锚位**：GB-M1 邻接覆盖矩阵（人类 2026-11-07 裁决：全部 S5 支线 + F40 全部纳入）。
> **性质**：**静态登记**。本文件**不宣称基线闭合、不宣称任何产品 PASS**；不重写 f24 冻结表（`f24-dual-channel-suite/ledger/semantic_map.md` 只读引用，SHA-256 `5D26E63D794705D4FF2EA6A96BD0CB385AFBE473F02BDF4F926D829CACDC4B0A`）。
> **状态口径**：交接三值（已闭合 / 未闭合 / 当前不可判定）+ 特殊态（条件闭合 / 审计闭合 / 预留未启动 / 规划中·执行中 / 冻结前身 / 未实现）。执行判定一律六值（PASS / FAIL / BLOCKED / UNDECIDABLE / STALL / TIMEOUT）；未执行写 `—`，不写绿。
> **来源（只读）**：f24 四锚 + `semantic_map.md`；`f24-golden-baseline` 四锚 + ledger；`s5-finalization/spec.md`；f23~f40 + URSL + f24-β 各 `spec.md` / `note.md` 首屏；`current-note.md` 2026-11-07 七字段。
> **证据域**：`test_reports/f24gb/**`（本支线）；各支线 `test_reports/f2N/**` 只读引用，不覆写。
> **F40 独立行**：见矩阵第 21 行；F40 纳入基线的具体条目另见 `ledger/f40_inclusion.md`。

---

## 一、总览计数（静态）

| 项 | 值 |
|---|---:|
| 矩阵行数 | **22**（含 f24 三形态、f37 前身、URSL、F40 独立行） |
| 「纳入」行 | **22 / 22**（全部纳入基线范围） |
| 已闭合 | 4（f23 / f30 / f32 / f33） |
| 条件闭合 / 审计闭合 | 2（f24 / f31） |
| 未闭合（含未实现） | 12（f25 f26 f27 f28 f29 f34 f36 f37 f38 f39 f40 URSL） |
| 预留 / 未启动 | 2（f24-β / f35） |
| 规划中·执行中 | 1（f24-golden-baseline） |
| 冻结前身 | 1（f37-b7-reconcile-overhaul） |

> **「部分纳入」定义**：支线本体已纳入基线范围，但其 A/B/RT 证据不完整（缺口列显式登记）。**「未纳入」支线 = 0**；空目录/同名非支线见 §四。

---

## 二、逐支线矩阵

> 列含义：**f24 主表等价条目** = f24 153 条目（语义 21 / 坑 61 / 动作 71）与 136 行为类中的**可引用等价面**（非独占归属）；**M1 增量条目** = `semantic_map.delta.md` 37 条中的归属数；**A/B/RT** = 覆盖现状（静态或已有证据，非本轮 verdict）。

| # | 支线 | 状态 | f24 主表等价条目 | M1 增量条目 | A/B/RT 覆盖 | 已有证据 | 缺口 | 是否纳入 | owner |
|---:|---|---|---|---:|---|---|---|---|---|
| 1 | **f23-ac-paradigm-migration** | 已闭合（2026-10-17 人类批准；E6/E6b 双批闭合 2026-10-18） | 0（边界外 EX-2：AC 规则移植/行为学） | 0 | A 局部（f23 自测）；B 局部；RT-S5-09（治理闸门）部分 | f23 `ledger/closure_20261017.md`、`ledger/E6_s0s1_conversion.md`；`.eureka/` 全形态 | **f24 表未收录 AC 行为学（EX-2）**；f24 覆盖边界不含规则语义 | 纳入 | f23 |
| 2 | **f24-dual-channel-suite** | **条件闭合**（2026-10-21；T3 六审警示放行 + SB-A′） | **153（语义21/坑61/动作71）+ 136 行为类（B87+A+B49）** | 0（上游主表） | A 全量 L0–L5 设计；B 136 设计 / 28 执行；RT 无（黄金基线补） | `.trae/specs/f24-dual-channel-suite/**`；`test_reports/f24/**`；`selfcheck_audit.md` | **执行面 28/136（15+13）、108 缺口、65 路径仅 7 有证据、RT 未纳入、B-07b/G2 UI/P5 R3/R5/R9** | 纳入 | f24 |
| 3 | **f24-beta-final-freeze** | **预留 / 未启动** | 引用 153/136（不新增） | 0 | A/B 计划全量复跑；RT 无 | `f24-beta-final-freeze/spec.md`（仅规划） | **未启动**；触发 = S5 全支线闭合 + 分发前 + 主线程显式激活 | 纳入（收口门） | 主线程 / F24-β |
| 4 | **f24-golden-baseline** | **规划中 · GB1 执行中**（T1-R5 警示放行；GB1 未闭合） | 只读引用 153/136 + 18 残余；不覆写 | **37**（f39 8 / URSL 8 / f28 4 / f34 5 / f37 6 / f38 6） | A：A1 静态 16P/4F/14B → 重试 9P/4F/1B；A2 未启。B：B1 静态 65/136/18；B2 未启。RT：RT1 98 案静态；RT2 未启 | `test_reports/f24gb/{m1,channelA,channelB,redteam}/**`；`ledger/{m1,b1,rt1,a1,a1_retry}_brief.md` | **A1 未闭合**（R7/R8/R9 known-red、L1-e-1 D-T5、L1-g 资源）；**B1 mapping_verified=false + 18 孤立待复核 + 108 点/58 路径未执行**；**RT1 98 案 NOT_RUN**；M2/F1/F2/V-GB-1/2/3/G2 未做 | 纳入 | GB leads |
| 5 | **f25-eureka-planning-system** | 未闭合（W1 A/B/离线批已落；FC7 / V4 未闭） | 0（规划体系边界外；EX-5 会话命名仅相关，非等价） | 0 | A WP 批；B H2/H3/K6 MDLT（H3 通道 B 当前不可判定）；RT 局部（规划态伪造未立） | `f25/note.md` §八~十四；`test_reports/f25/**` | **C4 实际拉起、通道 B、I1/I2、V4 语义冻结、W2/W3 未闭**；疯狂/指挥规划交互未成条目 | 纳入 | f25 |
| 6 | **f26-mode-switch-system** | 未闭合（三档 + 启闭；C3/C9/C2-chat 有证据；live 未闭） | 0（**EX-6 明示边界外**） | 0 | A WP1–WP10；B C3/C9/C2-chat MDLT v2；RT-S5-14（模式伪造） | `f26/note.md` §二十~二十六；`test_reports/f26/**` | **真实 dev prompt 注入 / 疯狂档行为级（无 question、不暂停）live 未闭**；疯狂档 Geass 预授权 live 未闭 | 纳入 | f26 |
| 7 | **f27-agent-cluster-tree** | 未闭合（W1-β 承接；CP1~CP4 当前不可判定、CP5/CP6 未闭） | 部分：CS-12/CS-13/CS-19-a/b/c + case25–35/57/64（委派/嵌套/召回） | 0 | A 27/27 + browser；B MDLT R0–R5 未完成；RT-S5-05/06 | `test_reports/f27/{redesign,final_tech,wp-f}/**`；`f27/note.md` | **生产实现未改、W1-β 未闭合、R1~R5 未启动**；CP1–CP4 当前不可判定 | 纳入 | W1-β / f27 |
| 8 | **f28-capability-fusion** | 未闭合（无一条判据整条已闭合；收口预审 = 闸门包） | 部分：CS-01/CS-02/CS-03（会话/工具/待办链） | **4**（S5-F28-01..04） | A 机制 26P/2S；B C8 live（i18n 数据面 PASS，menubar UI 未执行）；RT-S5-08 | `test_reports/f28/{wp1_mechanism,wp5_idempotency,closeout_package.md}` | **C1/C2/C4/C6/C8 未闭、C7 半项当前不可判定、Q1–Q7 待裁**；8770 部署面仍旧码 | 纳入 | f28 |
| 9 | **f29-runtime-config** | 未闭合（WP2/WP4/WP5/FC2/FC4/FC5/V2b 已闭；CP2/3/4 未闭） | 0（**EX-5 会话命名**；配置加载面无条目） | 0 | A WP1–WP8；B 24 格 + reload；RT 局部（配置篡改未立） | `test_reports/f29/**`；`f29/note.md` | **WP7/WP8/WP9 未开始；CP2/CP3/CP4 未闭；f29 CP6 未启动** | 纳入 | f29 |
| 10 | **f30-brand-presentation** | **已闭合**（2026-10-21 H1 终裁） | 部分：i18n/渲染面 `D-*`/`OB-*`（如 OB-31/OB-32 渲染面） | 0 | A 26/26；B J1–J6 red-green-ok；RT-S5-12（i18n/typecheck 篡改） | `test_reports/f30/**`；`modules/模块11_品牌资产/` | 残余：⑨ 法律文本 / ⑪ 转 f26 W2 / V1–V3 未启动 | 纳入 | f30 |
| 11 | **f31-architecture-audit** | **审计闭合**（2026-10-21 人类终裁；C12 审计面） | 0 | 0 | A 审计静态；B 部分 live；RT-S5-10（写面） | `.trae/documents/f31/**`；`test_reports/f31/**` | 执行期清理 / D3 agent 行·UI 门 / P1 67 项执行 / F4 正式替换（可选） | 纳入 | f31 |
| 12 | **f32-guidance-reconciliation** | **已闭合**（2026-10-18 人类批准） | 0（EX-2 规则移植边界外） | 0 | A lint/sync/probe；B 局部；RT 局部 | `f32/ledger/closure.md`；`test_reports/f32/**` | 观察项/残余（不阻断） | 纳入 | f32 |
| 13 | **f33-cherry-skill-harvest** | **已闭合**（2026-10-21 H1 批准） | 0 | 0 | A skill 转化自检；B 局部；RT — | `test_reports/f33/**` | G6 产品面孤儿 / D1 / D2 / D7 残余登记 | 纳入 | f33 |
| 14 | **f34-subagent-hang-guard** | 未闭合（C-f34-3 双通道未全绿；root-auto 当前不可判定） | 部分：OB-16 / OB-18（子会话/呈现） | **5**（S5-F34-01..05） | A 单测；B root-auto live；RT root-auto 受控样本 + RT-S5-06 | `test_reports/f34/{f34e,w1}/**`；`f34/checklist.md` | **C-f34-3 未达成；root auto 真实路径当前不可判定；T2/T3 V10.3 未通过** | 纳入 | f34 |
| 15 | **f35-ux-soundscape** | **已立项 / 未启动** | 0 | 0 | 未启动 A/B/RT | `f35/spec.md`（草） | **B0 普查 → 人类确认 → 实现 → 听感验收全未开始** | 纳入（未启动） | f35 |
| 16 | **f36-kernel-independence** | 未闭合（W6 集成 / W7 收口未完成） | 部分：OB-13（双栈 owner）/ OB-26（桥守护） | 0 | A 设计；B 真机部分；RT-S5-11（多开） | `test_reports/f36/b0/**`；`f36/ledger/**` | **W6/W7 未完成；C-f36-1 人类批准待；共享核/桥重启仍须协同** | 纳入 | f36 |
| 17 | **f37-homura-s-gun** | 未最终闭合（W1–W5 + T3 接受；H-14b–f 未启动） | 部分：CS-09（Homura 锚点）+ case22/61 | **6**（S5-F37-01..06） | A `anchor_validate`；B W5/live；RT-S5-07（HSG 伪造） | `test_reports/f37/**`；`f37/ledger/**` | **H-14b/c/d/e/f 未启动；legacy 86 物理封存/U1 tombstone 未执行；`.anchors` 未归档；F37 未最终闭合** | 纳入 | f37 |
| 18 | **f37-b7-reconcile-overhaul** | **冻结前身**（2026-10-30；历史基线） | 部分：B7 对账/锚点账本历史 | 0 | A/B 历史；RT — | `.trae/specs/f37-b7-reconcile-overhaul/**` | **B7 未闭合；R9 L2-LIVE 暂停；不再新增 W1–W7** | 纳入（历史对照） | f37 predecessor |
| 19 | **f38-cui-panguan-system** | 未闭合（T1/R2/R3 CAUTION-PASS；V1 待人类） | 0（红队为后续追加面） | **6**（S5-F38-01..06） | A 04 案；B 20 升级；RT 45 + 8 回审 | `modules/模块14_崔判官系统/evidence/cui/verify/redteam.json`；`.trae/specs/f38.../04,20` | **Track A/B 未实现；V1 spec 冻结待裁；550k 未授权；external oracle 未接线 → 48/48 UNDECIDABLE** | 纳入 | f38 |
| 20 | **f39-unified-termination** | **未实现 / 未闭合**（W0 交付；T1 警示放行；V1/V2 不可冻结） | 0（run/turn 终止面 f24 前无） | **8**（S5-F39-01..08） | A T10/T11/T13 经适配器；B LIVE-1/2/3；RT-S5-01/02 | `test_reports/f39/{w0,w7,testalign_20261105,regression_20261105}/**` | **W1 未开始；T11 本次 fixture UNDECIDABLE；R4Integration/typecheck web 资源 BLOCKED；最终闭合 + G2 未做** | 纳入 | f39 |
| 21 | **f40-test-entry-adapter** | 未闭合（C1–C12 成立；R1/R1b/R2 CAUTION-PASS；全局未闭） | 0（新增基线组件，不属 f24 语义面） | 0 | **A：self-test 15/15（S1–S12，9.567s）；trial T1/T2/T3 = 4 case PASS**；B：不跑 MDLT（入口承载）；RT：只验证可承载，不产 oracle | `test_reports/_harness/{test_entry_adapter.py,README.md}`；`test_reports/f40_test_adapter/{self_test,trial,gn004,group_lead_acceptance}/**` | **全局闭合未做；主线程 AGENTS 强化（已落）后的人类签收；既有脚本未迁移；Windows-only 残余** | **纳入（独立行）** | f40 |
| 22 | **ursl-undo-semantics** | 未闭合（P0 规划面；P2a/P2c/P3.2 执行态；U1–U12 未闭） | 0 | **8**（S5-URSL-01..08） | A 编译器 GREEN 98P/12S + RED 12F；B 部分；RT-S5-03/04 | `test_reports/ursl/p2a_compiler_20261104/**`；`ursl/note.md` | **P2b/P3/P4/P5 未全开工；U1–U12 未闭合；真机 undo/recovery live 未做** | 纳入 | URSL |

---

## 三、f25 / f26 疯狂·指挥模式在飞项（每波回查）

> 人类裁决：f25/f26 的疯狂/指挥模式**在飞项必须记录并每波回查**。以下条目**不改变支线状态**，只登记「在飞」。

| ID | 支线 | 在飞项 | 当前状态 | 已有证据 | 回查触发 | 回查判据 | owner |
|---|---|---|---|---|---|---|---|
| **F26-MAD-01** | f26 | 疯狂档 Geass 免裁决机制（`MADNESS_MODE_NAME` + contract+skip 归一化 + `actor=madness_preauthorized`） | **代码已修 / live 未闭合**（GN-004 复审警示放行，无 SOFT_BLOCK） | `test_reports/f26/**`；变更档 `20261107_模块0_疯狂档Geass预授权机制.md`；GREEN `e22 16P+1S`/`u0 62P`/`madoka 22P`；RED `e22 1F` | 每次接续 f26 / 每次基线波次 / 共享 dev 窗口可用 | 真实 dev 上疯狂档 contract 提交**自动批准并派发 Geass**；U1 `source=规则引擎` + rationale 前缀；常规/指挥档不变；档位不可读 fail-closed | f26 |
| **F26-MAD-02** | f26 | 疯狂档提示词 + G0 角色纪律（狂奔=指挥档关人类干涉版；G0 四位置锚定） | **机器面 GREEN / live 未闭合**（GN-004 两轮警示放行，HARD=0） | `test_reports/f26/prompt_segments_20261107/{segments_r5,sink_r4,segments_red_r4,sink_red_r4}`；变更档 `20261107_模块0_f26疯狂档提示词与G0锚定.md` | 每次 f26 接续 / 提示词或 G0 变更 / 下一基线波 | 真实 dev prompt 注入：疯狂档**无 question、不暂停**；指挥档**关键设计分叉请示**；G0 显式调用可在 transcript 复核 | f26 |
| **F26-CMD-01** | f26 | 指挥档行为纪律（WP9 / f26-C9：自主执行 + 关键节点复核 + 中间不请示 + 关键节点汇报 + 决策点集中） | **契约/设备面有证据；行为级 live 未闭** | `test_reports/f26/wp9_command/**`、`wp1_contract/**`；`f26/note.md` §二十三/§二十四 | 每波回查 / f25 规划体系联调 / 共享窗口 | 指挥档 preset 字段 + `auto_continue` / `review_court_active` 可机械核；真实回合体现「中间不请示、关键节点汇报」 | f26 |
| **F25-PLAN-01** | f25 | H3 真实回合 MDLT（通道 B） | **当前不可判定**（真实模型回合本轮禁） | `f25/note.md` §九 / §十二；H3 实现 + 通道 A 已落 | 每次 f25 接续 / 真实 dev 窗口 | 通道 B：真实回合端到端（注入→行为→事件→UI→持久化）逐环机判；墙钟合规（DUT 负载不计观测墙） | f25 |
| **F25-PLAN-02** | f25 | C4 规划体系实际拉起（eureka 内可拉起并产出四锚） | 未闭合 | `test_reports/f25/**`；`f25/note.md` §十~十四 | 每波回查 / V4 裁决后 | 真实 UI/提示词拉起规划态 → 产出四锚 → T1 审查；非静态文档替代 | f25 |
| **F25-PLAN-03** | f25 | K6 runtime 自动命名 / 会话命名（EX-5 边界外转入） | runtime 已闭合；dev/renderer 端**当前不可判定** | `f25/note.md` §十三/§十八；`test_reports/f25/**` | 每波回查 / f29 运行时配置联调 | dev/renderer 端真实自动命名生效；核/DB/UI 三方一致 | f25 |
| **F25-PLAN-04** | f25 | V4 产品侧规划体系语义冻结（kongming-spec-forge / T1 仪器 + `.eureka` 六目录约定） | **未决（待人类 [V]）** | `f25/spec.md` §二.2 V4；`s5-finalization/spec.md` V4 | 每次呈裁 / f25 定稿前 | 人类显式批准；四锚与 `.eureka` 约定冻结留痕 | f25 / 主线程 |

> **回查纪律**：每波（GB1/GB2/GB3/GB4 或任何基线波次）开场与收口各查一次；**只记录状态变化，不据此改写 f24 冻结表**；无变化写「无变化」并注明日期。

---

## 四、空目录 / 同名非支线登记（避免静默遗漏）

| 路径 | 现状 | 处置 |
|---|---|---|
| `.trae/specs/f23-rules-reconciliation/` | 空目录（无 spec） | 非活跃支线；f23 活跃线 = `f23-ac-paradigm-migration` |
| `.trae/specs/f25-prompt-methodology-unify/` | 空目录（无 spec） | 非活跃支线；方法论统一由 f23 E6 + f25 承接 |
| `.trae/specs/f26-s-cluster-generalization/` | 空目录（无 spec） | 非活跃支线；集群泛化由 `rules-7` + f25 K8 承接 |

> 上述三项**不计入 22 行**，也**不属于「未纳入支线」**——它们是空目录/历史占位，不是可执行支线。

---

## 五、复算与只读断言

```powershell
# f24 主表哈希（只读；变化即 BLOCKED）
Get-FileHash -LiteralPath ".trae/specs/f24-dual-channel-suite/ledger/semantic_map.md" -Algorithm SHA256

# 本矩阵行数 / 纳入数（静态）
(Select-String -LiteralPath ".trae/specs/f24-golden-baseline/ledger/coverage_matrix.md" -Pattern '^\| \d+ \|').Count

# 静态审计（正式证据经 F40 适配器；见 coverage_brief §四）
python -X utf8 test_reports/f24gb/coverage/audit_coverage.py
```

> **不宣称**：本矩阵不构成任何支线的闭合证据；「已闭合/条件闭合/审计闭合」均为引用各支线既有裁决，**不由本文件重新判定**。

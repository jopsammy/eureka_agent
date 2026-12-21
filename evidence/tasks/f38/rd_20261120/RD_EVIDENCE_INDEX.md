# RD_EVIDENCE_INDEX — Rd 产物 / 证据索引（R0–R6 骨架）

> **阶段**：R0（定义冻结）｜**owner**：Rd R0 冻结叶（leaf）｜**维护**：group lead（R1 起逐步回填）
> **性质**：R0 建骨架。列 R0–R6 产物路径、owner、状态占位（**不预填结论**）。**只登记，不执行。**
> **根目录**：`test_reports/f38/rd_20261120/`

---

## 召回记录（本节点三项纪律逐项点名）

- **我是谁**：Rd R0 冻结叶（leaf），建证据索引骨架。
- **当前节点**：R0——写 `RD_EVIDENCE_INDEX.md`，登记 R0–R6 产物/owner/状态占位。
- **① 翁法罗斯之环（M4-ringofamphoreus）**：执行叶；产物 = 本文件；证据落点 = 本文件；不创建代表、不裁定。
- **② 石心十人（TSL = cross-branch-coordination）**：写自身目录叶；I-7 各锚其锚（只写本目录）；无涉争面。
- **③ lelouch（G0-zero-mask-meta-discipline-ritual）**：叶角色；本叶闭合 = 索引骨架；不自我闭合、不预填 PASS/FAIL。

---

## 一、状态占位值（本骨架专用枚举）

| 值 | 含义 |
|---|---|
| `FROZEN-R0` | R0 定义已冻结（本 PREREG 组） |
| `PENDING` | 未开始 / 待对应门授权 |
| `IN-PROGRESS` | 执行中（由 owner 回填） |
| `DONE` | 产物已产出（**不等于产品结论**，结论仍按四值 PASS/FAIL/UNDECIDABLE/BLOCKED 记于产物内） |

> 纪律：**不把「产物 DONE」读作「gate PASS」**；不把 BLOCKED/UNDECIDABLE 写成红/绿（`RD_FULL_PLAN §S10`）。

---

## 二、R0（定义冻结）产物 —— 本轮已产出

| 产物 | 路径 | owner | 状态 | 说明 |
|---|---|---|---|---|
| R0 预注册（主） | `RD_PREREG.md` | R0 冻结叶（→ group lead 整合） | `FROZEN-R0` | R0-DECISION、consent、阈值、样本、隐私、止损 |
| trace schema 冻结 | `RD_TRACE_SCHEMA.md` | R0 冻结叶 | `FROZEN-R0` | `schema_version=rd-trace-1.0.0`；consent_ref/source 分离；post_exec≠pre-action |
| R0 决策登记 | `RD_DECISIONS.md` | R0 冻结叶 | `FROZEN-R0` | 七项三态：批准/默认/仍待 |
| consent 记录 | `consent/consent_record.json` | R0 冻结叶 | `FROZEN-R0` | 脱敏；无密钥 |
| 共享冻结 schema（上游） | `leaves/_SHARED_SCHEMA.md` | group lead | `FROZEN-R0` | 分区/字段/表格冻结件（既有） |
| 主 MD（上游） | `RD_FULL_PLAN.md` | group lead | `FROZEN-R0`（执行态加 R0 授权指针） | 规划主交付（既有） |
| 设计稿（上游） | `RD_DESIGN.md` + `RD_DESIGN_{M4,lelouch-a,schneizel-b}.md` | 代表/group lead | `FROZEN-R0` | 共识稿与两代表（既有） |
| 叶供料（上游） | `leaves/L1_trace.md`…`leaves/L5_classify_action.md` | L1–L5 | `FROZEN-R0` | 各分区供料（既有） |

---

## 三、R1–R6 产物 —— 骨架（待回填）

| 阶段 | 产物 | 路径 | owner（角色） | 状态 | 对应门 |
|---|---|---|---|---|---|
| **R1** 接线/影子 | `RD_WIRING.md` | `RD_WIRING.md` | A0 叶 ∥ B0 叶 | `PENDING` | G1（consent + trace + G1 四特征加严） |
| R1 · trace 数据 | run-scoped | `run/trace/run-<UTC ts>-<runid>/` | B0 叶 | `PENDING` | G1 |
| R1 · 影子日志 | run-scoped | `run/shadow/run-<UTC ts>-<runid>/` | A0 叶 | `PENDING` | G1 |
| **R2a** 固定点回滚 | `RD_ROLLBACK.md`（G2a 段） | `RD_ROLLBACK.md` | 回滚叶 | `PENDING` | G2a（第一 falsifier） |
| R2a · truth table | run-scoped | `run/g2a/run-<UTC ts>-<runid>/` | 回滚叶 | `PENDING` | G2a |
| **R2b** 稀疏影子快照 | `RD_ROLLBACK.md`（G2b 段） | `RD_ROLLBACK.md` | 回滚叶 | `PENDING` | G2b |
| R2b · shadow store | run-scoped | `run/g2b/run-<UTC ts>-<runid>/` | 回滚叶 | `PENDING` | G2b |
| **R3** 理论检验 | `RD_THEORY.md` | `RD_THEORY.md` | 理论叶 | `PENDING` | G3 |
| **R4** 策略刺探 | `RD_POLICY.md` | `RD_POLICY.md` | 策略叶 | `PENDING` | G4 |
| R4 · 配对 replay | run-scoped | `run/replay/run-<UTC ts>-<runid>/` | 策略叶 | `PENDING` | G4 |
| **R5** 可用性分类 | `RD_CLASSIFY.md` | `RD_CLASSIFY.md` | 分类叶 / L5 lead | `PENDING` | G5（阈值全冻结 + 硬门齐 + `n_main` 预注册） |
| **R6** 行动包 | `RD_ACTION.md` | `RD_ACTION.md` | 行动叶 / L5 lead | `PENDING` | G6 |
| 公共证据收纳 | run-scoped | `run/evidence/run-<UTC ts>-<runid>/` | 各叶（group lead 归并） | `PENDING` | — |

> **run-scoped 唯一目录**：上表 `run/<area>/` 为**根**；每次执行在其下建**唯一子目录**（禁固定文件名/跨 run 覆盖；`L1 §3.g`）。
> **门与产物关系**：产物 `DONE` 只代表文件产出；gate 判定按四值（`PASS/FAIL/UNDECIDABLE/BLOCKED`）记于产物正文，并由 group lead/人类裁决，不由本索引预判。

---

## 四、GN-004 独立观察记录（按需，非闭合前提）

| 轮次 | task_id | 相位 | 备注 |
|---|---|---|---|
| 规划三轮 | `ses_df91c2fb7ffe63PsUMfEPV8o3r` | 咨询 | 主 MD §S11 已记（既有） |
| GN004_AUDIT（R0–R6 收口审计） | `ses_df8acef1dffei27bGkM4jlcBHU` | 咨询 | `run/gn004_audit/REPORT.md`；HARD=0，2 高偏差 + 5 软阻断（本修订依据） |
| R0 冻结审查（待发起） | `PENDING` | 咨询 | 本 R0 文件集整合后，由 group lead 按需发起 |

> GN-004 为独立观察者（咨询相位），**不授权、不闭合、不发放「通过」**；记录只作溯源。

---

## 五、口径与纪律

1. **不预填结论**：本索引不写 PASS/FAIL；仅 `FROZEN-R0`/`PENDING`/`IN-PROGRESS`/`DONE` 占位。
2. **证据缺不得 PASS**：任一 gate 产物缺、或 `n_main` 未预注册 → 对应分类只能 `U`（`RD_PREREG §四.3`）。
3. **claim 不跳级**：`model-conditional` 只叫「候选可用」；`causal` 因 S3=off 留空（`RD_DECISIONS §二 决策5`）。
4. **唯一入口**：一切正式执行/取证经 `test_reports/_harness/test_entry_adapter.py`（F40）；直跑探针不构成证据。

---

## 六、证据索引（本域）

| 内容 | 路径 |
|---|---|
| 全局 Run 目录 | `test_reports/f38/rd_20261120/run/{trace,shadow,g2a,g2b,replay,evidence}/` |
| consent | `test_reports/f38/rd_20261120/consent/consent_record.json` |
| 设计产物清单 | `test_reports/f38/rd_20261120/RD_DESIGN.md §八`（交付物） |
| 阶段→门→产物 | `test_reports/f38/rd_20261120/RD_FULL_PLAN.md §S2.2` |
| GN-004 记录 | `test_reports/f38/rd_20261120/RD_FULL_PLAN.md §S11` |

---

## 七、R1/B0 执行登记（2026-11-23，append-only）

| 产物 | 路径 | owner | 状态 | 说明 |
|---|---|---|---|---|
| `RD_WIRING.md` | `RD_WIRING.md` | R1/B0 叶 | `DONE`（结论 `BLOCKED`） | B0 schema/consent/采集面/pilot/A0/G1 表 |
| B0 采集器 | `run/trace/trace_collector.py` | R1/B0 叶 | `DONE` | 外部进程；schema `rd-trace-1.0.0`；脱敏；consent 前置 |
| A0 影子 | `run/trace/a0_shadow.py` | R1/B0 叶 | `DONE` | 只读 producer；`would_checkpoint`/预算档/密度；不发布真 checkpoint |
| G1 计算器 | `run/trace/g1_metrics.py` | R1/B0 叶 | `DONE` | 五指标三值；live n=0 → 全 `NOT_ALIGNABLE` |
| run-scoped trace | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/trace.jsonl` | B0 叶 | `DONE`（0 行） | 无有效 live 事件；不伪造 |
| run-scoped A0 | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/a0_shadow.jsonl` | A0 叶 | `DONE`（0 行） | 空 trace → `UNDECIDABLE` |
| G1 指标 | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/g1_metrics.json` | R1/B0 叶 | `DONE` | `g1_overall=BLOCKED` |
| 运行清单 | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/run_manifest.json` | R1/B0 叶 | `DONE` | PID/命令/时长/资源/失败分类 |
| F40 证据 | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/f40/**` | R1/B0 叶 | `DONE` | selftest PASS；preflight/g1/pilot 的 BLOCKED/UNDECIDABLE |
| G1 门 | — | group lead/人类 | **`BLOCKED`** | 0 有效 live trace；`n_main=PENDING-PILOT` |

> 本登记只说明产物已产出（`DONE`），**不等于 gate PASS**。R1/G1 结论 = `BLOCKED`；不得把 `NOT_ALIGNABLE` 读作 PASS。失败分类与残差见 `RD_WIRING.md §五/§十`。

### 七-B、R1/B0 更新（2026-11-23T06:49Z，append-only；覆盖上方早期 BLOCKED 结论）

| 产物 | 路径 | 状态 | 最终说明 |
|---|---|---|---|
| `RD_WIRING.md` | `RD_WIRING.md` | `DONE` | 已更新为最终 12 sessions / 29 windows / 224 events；G1 表为 live 结果 |
| run-scoped trace | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/trace.jsonl` | `DONE`（224 行） | 12 sessions / 29 windows；live-optin；consent_ref 齐备 |
| run-scoped A0 | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/a0_shadow.jsonl` | `DONE`（195 行） | 195 tool events；72 次 write 全 `denied_write`；`would_checkpoint=0`；density 0；tier 0.00 |
| G1 指标 | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/g1_metrics.json` | `DONE` | `tools_per_turn=ALIGNED`；其余 4 项 `NOT_ALIGNABLE`；总体 `NOT_ALIGNABLE` |
| 运行清单 | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/run_manifest.json` | `DONE` | `status=PASS_WITH_G1_NOT_ALIGNABLE`；轮次/资源/墙/失败历史齐备 |
| F40 证据 | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/f40/**` | `DONE` | selftest PASS；round1–4 / reuse A/B PASS；A0 live PASS；G1 UNDECIDABLE（NOT_ALIGNABLE） |
| 叶状态 | — | **`PARTIAL`** | 采集 12 sessions / 29 windows 达标；成功 write 0/12（治理拒绝）→ G1 `checkpoint_bytes` 不可对齐 |
| G1 门 | — | **`NOT_ALIGNABLE`** | 核心 `checkpoint_bytes` 失败（write 全被治理拒绝）；claim 仍 `model-conditional`；`n_main=PENDING-PILOT` |

> 最终 pilot 达到 `12 sessions / 29 windows`；G1 不是 PASS：`tools_per_turn` 对齐，`checkpoint_bytes` 因治理拒绝写而不可对齐。早期 `BLOCKED` 结论仅保留为历史，不再代表最终状态。

### 七-C、R1/B0 补跑（2026-11-23T07:06Z，append-only；定向成功写/checkpoint）

| 产物 | 路径 | 状态 | 最终说明 |
|---|---|---|---|
| 补跑 run | `run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/` | `DONE` | 新 run-scoped，不覆盖旧 run |
| 补跑 trace | `run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/trace.jsonl` | `DONE`（59 行） | 6 sessions / 12 windows / 47 tool events；live-optin；consent_ref 齐备 |
| 补跑 A0 | `run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/a0_shadow.jsonl` | `DONE`（47 行） | `would_checkpoint=18`；密度 1.5/window；extra 6；tier 0.50 |
| 补跑 G1 | `run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/g1_metrics.json` | `DONE` | 五指标全 `NOT_ALIGNABLE`；`checkpoint_bytes` 已非 0（中位 28 B）但 probe-scale |
| 补跑 manifest | `run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/run_manifest.json` | `DONE` | `status=PASS_WRITE_PROOF_G1_NOT_ALIGNABLE` |
| 写路径 | `sandbox/undo_turn_e2e/rd_trace/` | `ALLOWED` | DUT 成功写入；未改 `_WRITE_PREFIXES`/产品权限 |
| 成功写/checkpoint | rounds1–2 聚合 | **18 / 12** | 每 session 3 成功 write + 2 windows + 2 checkpoint |
| 文件系统核验 | 各轮 `pilot_report.json` | **round1 6/6、round2 6/6** | exists=true、size>0；trace 同步 `reversible=true`+`bytes>0`+`emitted=true` |
| 排除轮 | `targeted_round3` | `EXCLUDED_PARTIAL` | 2/3 session replay 为空；文件名复用覆盖 |
| 阻塞轮 | `targeted_round4` | `BLOCKED` | 核 23342 down；未创建 session |
| 叶状态 | — | **`PASS_WRITE_PROOF` / G1 `NOT_ALIGNABLE`** | 成功写证明达成；G1 仍不升级 claim |

> 与上轮差异：`successful_writes 0 → 18`、`checkpoint_emitted 0 → 12`、`checkpoint_bytes 0 → 28 B`；`tools_per_turn` 从上轮 `ALIGNED` 变为 `NOT_ALIGNABLE`（targeted prompt 仅 3–4 tools/window）。G1 仍 `NOT_ALIGNABLE`，不得写成 PASS。实际栈：bridge 8781 pid 50564、kernel 23342（rounds1–3 up，收尾 down）；23333 人类 Cherry 未触碰。

### 七-D、R4 策略刺探（2026-11-23，append-only）

| 产物 | 路径 | owner | 状态 | 说明 |
|---|---|---|---|---|
| `RD_POLICY.md` | `RD_POLICY.md` | R4 策略叶 | `DONE`（结论 `model-conditional`） | 6 arms 表 / 预算阶梯 / 分层候选 Pareto 点 / 配对 replay 设计 / 候选前沿 |
| 策略输入 | `run/replay/r4_policy_inputs.json` | R4 策略叶 | `DONE` | 两轮 R1 实测 + G2a/G2b mechanism + Rc 对照 + 派生量；`claim_level=model-conditional` |
| 预算阶梯 | `run/replay/r4_budget_ladder.csv` | R4 策略叶 | `DONE` | 额外点/窗口、每 k tool event、bytes 三轴同 trace 折算 + R0 占位 |
| 候选点 | `run/replay/r4_candidate_points.csv` | R4 策略叶 | `DONE` | 分三层：实测（密度/成本，覆盖未测）/ model-conditional 对照 / 不可计算 |
| 配对 replay 设计 | `run/replay/r4_paired_replay_plan.json` | R4 策略叶 | `DONE`（仅设计，未执行） | 同 trace × 灾难点 × seed；S0/S1/S2/S3；`配对 replay ≠ causal` |
| 策略输入计算脚本 | `run/replay/build_policy_inputs.py` | R4 策略叶 | `DONE` | 确定性数据变换（非通道 A/B 证据）；deadline 30s；0.006s 完成 |
| R4 候选前沿 | — | group lead / 人类 | **`model-conditional`（候选，非实测）** | 可执行集 = {S0} ∪ {S2@0.25/0.5/1.0 待接线} ∪ {S3 待授权}；非单一 d、非单一 arm |
| G4 门 | — | group lead / 人类 | **`PASS(model-conditional)`** | 候选前沿可算；coverage 轴仅对照、per-step arms 未接 ⇒ 非实测前沿 |

> 只在文件产出层面记 `DONE`，**不等于 G4 产品通过**。R4 不回答：真实 production coverage / 产品默认 d / 最优密度 / causal（见 `RD_POLICY.md §9`）。Rc 的 d=1/2/5/10 仅作 `model-conditional` 对照，非产品默认。G1 总 `NOT_ALIGNABLE` 不变，claim 未升级。本叶自算结论（候选点/派生量）**未经独立复算**，已在 `RD_POLICY.md §11-1` 列为请求项。

---

## 八、R0–R6 收口索引（append-only；R5/R6 收口 lead 回填，2026-11-23）

> 本节点召回：① 翁法罗斯之环（M4，R5/R6 收口 lead=中层，只整合不闭合）；② 石心十人 TSL（I-1 锚点先行 / I-5 未决单列 / I-7 各锚其锚）；③ lelouch G0（中层：冻结组级口径、不自闭合）。本节点未向下委派。三项均点名。

### 8.0 task_id 口径（诚实登记，禁臆造）

| 对象 | task_id | 说明 |
|---|---|---|
| 规划叶 L1–L5 | `ses_df92239baffeZwkyLxSvOV6K4x`（L1）/ `ses_df922240effev9BM2ZUuLSWWPx`（L2）/ `ses_df9220f69ffelqsK25dhe0Ku0B`（L3）/ `ses_df921fac4ffes63C7x7esuRHct`（L4）/ `ses_df921e5b0ffe3220SSyewLjeU3`（L5） | 来自 `RD_FULL_PLAN.md §S13`（规划期台账，逐字） |
| R0 定义冻结 | `ses_df9094e91ffeG4n4ZClhB50qKu` | 主线程从 task 工具结果逐字捕获 |
| R1 接线/影子 | `ses_df90477c4ffexUmzcWnFIv5Ptt` | 同上 |
| R2 回滚 | `ses_df9045440ffes0fYQtGWoSGZFa` | 同上 |
| R2 独立审计 | `ses_df8cfc810ffeQ1ee56cGVazQ55` | 同上 |
| R3 理论 | `ses_df90434c9ffe6T4V6LTeR7HyUL` | 同上 |
| R3 回填 | `ses_df8b1ded9ffeGVv7OGLXDDlrgr` | 同上 |
| R4 策略 | `ses_df8c190abffelNtjQbndV2IlzK` | 同上 |
| R5/R6 收口 | `ses_df8b89792ffeGGlvy6tOCxupta` | 同上 |
| G1 修正 | `ses_df8960f93ffefkUIfnTufNsLr4` | 同上（`run/G1_CORRECTION.md`） |
| GN-004 规划三轮审查 | `ses_df91c2fb7ffe63PsUMfEPV8o3r` | `RD_FULL_PLAN.md §S11`（三轮同一会话续接） |
| GN004_AUDIT（R0–R6 收口审计） | `ses_df8acef1dffei27bGkM4jlcBHU` | 本修订依据 `run/gn004_audit/REPORT.md` |

> 以上 `task_id` 由主线程从 task 工具返回结果逐字捕获；与已有重复者保留一条。规划叶 L1–L5 见 `RD_FULL_PLAN §S13`。此表取代本文件早先「执行叶 R1/R2/… 当前不可判定（产物未登记）」的诚实缺失登记。

### 8.1 R1（接线/影子）最终状态

| 产物 | 路径 | 状态 | 证据 |
|---|---|---|---|
| trace run1 | `run/trace/run-20261123T060839Z-rdb0-bd4cf2/trace.jsonl` | `DONE`（224 行；12 sessions/29 windows） | `RD_WIRING.md §五` |
| trace run2（定向补跑） | `run/trace/run-20261123T065654Z-rdb0-targeted-89b34a/trace.jsonl` | `DONE`（59 行；6 sessions/12 windows；18 成功写/12 checkpoint） | `RD_WIRING.md §十三`；`run_manifest.json` |
| G1（两轮） | 两 run 的 `g1_metrics_corrected.json`（`g1_metrics.json` 为历史） | `DONE`；**总 `NOT_ALIGNABLE`** | run1 `tools_per_turn` ALIGNED（D=0.0937/p=0.9412，以 T1 成立为前提）但 checkpoint/write=0；run2 五指标全 NOT_ALIGNABLE（tools D=0.7144、checkpoint D=1.0、write D=0.8946，28B probe-scale） |
| A0 影子（两轮） | 两 run 的 `a0_shadow.jsonl`/`a0_summary.json` | `DONE`；`real_checkpoint_emitted=false` | run1 would_checkpoint=0/195；run2 =18/47、extra 0.5/窗口、tier 0.50 |
| G1 门 | — | **`NOT_ALIGNABLE`（不开放 production-conditional）** | claim 仍 `model-conditional`；`n_main=PENDING-PILOT` |

### 8.2 R2（回滚真实性 + 独立审计）

| 产物 | 路径 | 状态 | 证据 |
|---|---|---|---|
| `RD_ROLLBACK.md` | `RD_ROLLBACK.md` | `DONE`（G2a/G2b 均 PASS，mechanism artifact-only） | G2a 300 行 `fp=0/300`、CP 上界 0.009936；G2b 300 行 `fp=0/300`、硬门违规 0 |
| 原始行/汇总/manifest | `run/g2a/**`、`run/g2b/**` | `DONE` | `g2a_overall.json`/`g2b_overall.json`/`MANIFEST.json` |
| 独立审计 | `run/g2a/audit/AUDIT_REPORT.md`；`audit_summary.json` | `DONE`；**与 R2 一致** | 复算 300/300；**G2a 抽查 6/6 sha16 逐字一致；G2b 复算 PASS（300/300、`counted_yes=60`），独立逐行注入抽查未执行 ⇒ 抽查层 UNDECIDABLE**（不等于 G2b 总体不可判定）；红先证 non_constant |
| G2a/G2b 门 | — | **`PASS`（mechanism, artifact-only）** | 红旗：event_loss checkpoint 读 complete（rollback 诚实 partial；**该探针输出未落盘，实测当前不可复核**）；逐类 ε_fp 0.0582>0.01；crash 进程内模拟；session-leg not_wired |

### 8.3 R3（理论检验）

| 产物 | 路径 | 状态 | 证据 |
|---|---|---|---|
| `RD_THEORY.md` | `RD_THEORY.md` | `DONE`（§9 已回填 R1/R2） | 保留 1（T6）/修正 4（T2,T3,T4,T7）/删除 2（T5,T8）/当前不可判定 1（T1）；8 条计数不变（1/4/2/1） |
| 回填状态 | `RD_THEORY.md §9` | **已回填（取代 §1/§4 快照）** | §1/§4 的 `PENDING-R1/R2` 为初始 code-only 时点快照；§9 已回填 R1/R2（T1 仍不可判定、T6 仍保留、其余判定不变），现状以 §9 为准（见 `RD_CLASSIFY.md §6-1`） |
| G3 门 | — | 8 条各有 code/trace 锚 + falsifier；T1/T6 悬空 | `RD_THEORY.md §3/§6/§9` |

### 8.4 R4（策略刺探）

| 产物 | 路径 | 状态 | 证据 |
|---|---|---|---|
| `RD_POLICY.md` | `RD_POLICY.md` | `DONE`（`model-conditional`） | 6 arms / 预算阶梯 / 三层候选点 / 配对 replay 设计 / 候选前沿 |
| 机器可读 | `run/replay/r4_policy_inputs.json`；`r4_budget_ladder.csv`；`r4_candidate_points.csv`；`r4_paired_replay_plan.json` | `DONE` | 确定性数据变换；无 live coverage；S0 wired、S1–S5 not_wired、S3 off |
| G4 门 | — | **`PASS(model-conditional)`** | 候选前沿可算，非实测；不选产品默认 d |

### 8.5 R5（可用性分类）

| 产物 | 路径 | 状态 | 证据 |
|---|---|---|---|
| `RD_CLASSIFY.md` | `RD_CLASSIFY.md` | `DONE`（分类供料，未闭合） | A 不成立；B/C 条件性；D1/D2 已定、D3 未触发；**既成 `U`（U-BLOCKED + U-UNDECIDABLE）**；causal 不可得 |
| 逐类 witness/threshold/package | `RD_CLASSIFY.md §2/§3` | `DONE` | 阈值全 R0 占位；逐项不足已标（coverage 无 live 值、E_max 未定、逐类 ε_fp 人类待定、成本门不可裁定 → 归 U-UNDECIDABLE） |
| G5 门 | — | **No-Go（`U`）** | **U-BLOCKED = `n_main` 未预注册 + 七阈值占位**；**U-UNDECIDABLE = 逐类 `ε_fp` 人类待定 + 成本门不可裁定**（后两者不作 U-BLOCKED 依据） |

### 8.6 R6（行动包）

| 产物 | 路径 | 状态 | 证据 |
|---|---|---|---|
| `RD_ACTION.md` | `RD_ACTION.md` | `DONE`（人类决策输入；未自动执行） | **唯一决定 = `U` / `PKG-U`**：生产规模定向 trace 判 G1 可对齐性；判否即封顶 `model-conditional` 并停 |
| 行动包字段 | `RD_ACTION.md §2` | `DONE` | task/owner/dependency/write_surface/acceptance/cost/risk/fallback/evidence_refs/rd_in/rd_after 齐备 |
| G6 门 | — | 待人类裁决 | 未选 A/B/C/D 的理由已在 `RD_ACTION.md §3` 单列（不构成并列决定） |

### 8.7 R5/R6 整合报告

| 产物 | 路径 | 状态 | 说明 |
|---|---|---|---|
| `RD_REPORT.md` | `RD_REPORT.md` | `DONE`（人类可读主报告） | 一页结论 + 六步图景 + 三值清单 + 残余；末句可复述 |

### 8.8 冲突 / 未闭合（不自行调和，交主线程 / GN-004）

1. **R3 状态（已收束）**：`RD_THEORY §1/§4` 的 `PENDING-R1/R2` 为初始 code-only 时点快照；`RD_THEORY §9` 已回填 R1/R2，8 条判定计数不变（1/4/2/1）（详见 `RD_CLASSIFY.md §6-1`）。
2. **G1 基准效力张力**：离线基准为 Rc O-sim（model-conditional 声明模型），非真实生产分布；对齐≠生产对齐，升格定义需人类复核。
3. **event_loss checkpoint 盲区**（机制级 C 类候选）；4. **逐类 ε_fp 0.0582>0.01**；5. **成本门 bytes/window vs bytes/turn + T1 未定**；6. **session-leg not_wired**；7. **R1 无单轮全对齐**；8. **R2 模拟边界**（进程内 crash / artifact-only fail-closed / total_loss 诚实失败 / G2b A0 为 harness 建模）。
9. **历史层口径**：本文件 §七（0 行→BLOCKED）、§七-B（224 行）、§七-C（59 行）为时序追加；**以最新层 + 本节为准**，早期层保留为历史，不删。
10. **run2 provenance（DEV-6）**：run2 `run_manifest.json` 无 `code` 段；`pilot_driver.py` 在 run2 结束后被修改 ⇒ **run2 由哪一版脚本产生、复现性当前不可判定**（详见 `RD_WIRING.md §13.6`）。
11. **G2b 抽查层状态（DEV-8）**：独立审计对 G2a 做 6/6 sha16 抽查；**G2b 复算 PASS（300/300、`counted_yes=60`），独立逐行注入抽查未执行 ⇒ 抽查层 UNDECIDABLE**（不等于 G2b 总体不可判定）。
12. **event_loss 探针输出未落盘（SOFT-6）**：checkpoint 读 `complete` 的实测由 `probe_checkpoint_coverage.py` 仅 print，未写结果文件 → 机制有代码支撑，**实测当前不可复核**。

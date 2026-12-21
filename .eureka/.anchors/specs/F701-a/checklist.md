# F701-a · 证据面（checklist.md）

> **锚位**：四锚点之「证据面」（定形 = `spec.md` / 结构 = `topology.md` / 执行 = `tasks.md` / 证据 = 本文件）。
> **定位**：F701-a 的**判据 → 独立证据映射 / 逐点闭合信号 / 检查点（三值）/ 重开条件 / 对照物清单 / 双通道要点**。读者 = 验证者、接续者、独立审查方。
> **纪律**：判据无独立证据 = 未定义；勾选至多表示动作完成，闭合须证据。
> **R14 尾巴**：F701-a 语义闭合不等于全局闭合；FC6 + `TAIL-R14` 未过，不得宣称全局闭合。

## 一、闭合判据 → 工作包 → 独立证据映射（双向覆盖）

| 判据 | 承载工作包 | 独立证据（可复算） | 复算命令 / 方式 |
|---|---|---|---|
| FC0 | P0（主线程/PL） | 主四锚 + 四子锚文件存在；交叉引用表；GN-004 结论；[V] 记录；Homura 指纹 | 静态文件断言 + 交叉引用扫描 + GN-004 记录 |
| FC1 | MB | N 扫描数据；Profiler trace；桥探针；SLO 基线；红先证 | `test_reports/f701a/mb/**` 复算脚本 |
| FC2 | TX | 终止事务 schema/状态机；exactly-once；无 post-terminal；confirmedAt；scope/cascade；replay；fencing | 两跑测试 + live 注入 + 核/DB 对账 |
| FC3 | BP | 兼容契约测试；原生 `/state`/terminal/replay/after_seq/active set；字段不丢；无双真相对账 | 契约测试 + 旧/新核 A/B + 对账表 |
| FC4 | IS | 场景对象模型；对象级脏传播；状态-only 不重建全 VM；最小终态；N SLO；无回归 | renderer 测试 + Profiler + live 注入 + N 扫描 |
| FC5 | INT | terminal event 核→桥→UI 贯通；兼容不破；无第二真相；四子支线对账 | 集成测试 + 对账表 + 旧消费者回归 |
| FC6 | TAIL | F34 R14 四锚版本 + A/B/C/D 归属表 + 结果归档；F701-a 二次验收记录；主线程提醒记录；跨支线协同记录 | `test_reports/f34/r14/**` + 二次验收表 + 协同记录 |

**双向覆盖核对**：

- **判据 → 工作包**：FC0→P0；FC1→MB；FC2→TX；FC3→BP；FC4→IS；FC5→INT；FC6→TAIL。无漏。
- **工作包 → 判据**：P0→FC0；MB→FC1；TX→FC2；BP→FC3；IS→FC4；INT→FC5；TAIL→FC6。无余。
- **跨点判据**：FC0/FC5/FC6 为程序级横切；分别在 P0/INT/TAIL 收口。

## 二、逐工作包闭合信号（三值）

| 工作包 | 闭合信号（必须可机判或可复算） | 三值 | 证据路径 |
|---|---|---|---|
| **P0** | 四锚 + 四子锚齐；交叉引用完整；GN-004 无 HARD；人类 `[V]`；Homura 固定 | `未闭合` | `.eureka/specs/F701-a/**` |
| **MB** | N 扫描/Profiler/桥探针/SLO 基线齐；红先证成立；明确“不是 gate” | `未闭合` | `test_reports/f701a/mb/**` |
| **TX** | 终止事务全判据通过；live 注入 + 核/DB 对账 | `未闭合` | `test_reports/f701a/tx/**` |
| **BP** | 兼容 + 原生投影全判据；字段不丢；无双真相 | `未闭合` | `test_reports/f701a/bp/**` |
| **IS** | 增量对象/脏传播/最小终态/N SLO/无回归 | `未闭合` | `test_reports/f701a/is/**` |
| **INT** | 核→桥→UI 贯通；兼容不破；无第二真相 | `未闭合` | `test_reports/f701a/integration/**` |
| **TAIL** | R14 结果 + 二次验收；主线程提醒留痕 | `未闭合` | `test_reports/f34/r14/**` |

> 任一点证据缺失或器械自检不成立 → 该点判 `当前不可判定`，不得降级为「默认完成」。
> 同一检查点连续 2 次仍不可判定 → 必须升级请示。

## 三、检查点（三值）

| 检查点 | 判据 | 状态 |
|---|---|---|
| **CP0** 规划产物齐备 + GN-004 通过 | 主四锚 + 四子锚 + 点级矩阵 + 冲突图 + MIS + 台账 + 双通道；**T5 警示放行（HARD 0）** | `已闭合` |
| **CP0b** 人类 `[V]` + Homura 固定 | 人类 `[V]` 已批准（2026-11-15）；待 `.eureka/.anchors/specs/F701-a/` 固定指纹 | `未闭合（[V] 已过；待 Homura）` |
| **CP1** 基线与契约 | MB 基线可消费或 `当前不可判定`（非阻断）+ TX 契约冻结 + IS-P0 场景模型（设计/测试桩，不含产品码）+ **TX/BP/IS 实现写面白名单已登记（含 s0601 变更范围内的 public 路径；public 写入仅经 s0601 + 人类 [V]）**；CP1 同时登记 `U0_kernel_adapter.pyi` 由 TX-1 一次冻结签名、BP-2 仅消费（或合并 s0601） | `未闭合` |
| **CP2** 投影与增量首版 | V4 已过（N/SLO 阈值冻结）+ BP 兼容/原生 + IS-P1 增量落地 | `未闭合` |
| **CP3** 合流 | FC5 全过；旧消费者回归 | `未闭合` |
| **CP4** F701-a 内部闭合 | FC0–FC5 全过；四子支线闭合；**FC1 双层语义：启动非 gate，闭合输入 = 基线可用或人类显式接受 `当前不可判定`** | `未闭合` |
| **CP5** R14 二次验收 | FC6 全过；`TAIL-R14` 留痕；R14 版本/A-B-C-D 归属表在案 | `未闭合` |
| **CP5b** 最终验收包（VERIFY/REPORT） | 最终验收矩阵（§十）逐项有证据与复算；`evidence_manifest.json` 通过自校验；`F701-a_FINAL_REPORT.md｜html` 生成；`decision_register.md` + 未证明项登记齐；人类 Q1–Q10 均有机判可回溯答案。**不得先于 CP5 判 PASS**；R14 未跑时只允许产出 `DRAFT` 报告并全程标「R14 未证」 | `未闭合` |
| **CP6** 全局闭合判定（人类签收） | CP5b 通过 + 人类 `[V]` 签收 + 未证明项由人类逐项裁决（接受/阻塞）+ G2 closeout 完成；任一未决 → 不得写「全局闭合」 | `未闭合` |


## 四、R14 尾巴（显式）

| 项 | 要求 |
|---|---|
| **TAIL-R14** | F701-a 四子支线语义闭合后，主线程必须收到一句明确提醒：**下一步是 F34 R14** |
| 二次验收 | F701-a 内部验收 + F34 R14 结果共同构成 F701-a 最终验收 |
| 未跑 | `TAIL-R14` 未跑 → F701-a 全局状态 = `当前不可判定`，不得写“已闭合” |
| 冲突 | R14 结果与 F701-a 预期冲突 → 呈人类裁决，不得静默改判据 |

## 五、重开条件

| 触发 | 动作 |
|---|---|
| 三重语义被人类修改 | 重开 spec/topology/tasks/checklist |
| TX 契约无法兼容/原生同时满足 | 重评 BP/IS 接口；V3 呈裁 |
| MB N 扫描推翻大 N 假设 | 重评 IS 底座与优先级 |
| R14 冲突 | F701-a 全局 `当前不可判定`，呈人类 |
| 共享核/桥/资源门不可用 | 跨支线协同；不得单方重启 |

## 六、对照物清单（独立审查必备输入）

- [ ] `spec.md`（定形面）
- [ ] `topology.md`（结构面）
- [ ] `tasks.md`（执行面）
- [ ] `checklist.md`（证据面，本文件）
- [ ] 四个子支线 `spec/checklist/tasks`（`subs/F701-a-MB|TX|BP|IS/`）
- [ ] 点级矩阵 / 冲突图 / 最大独立集
- [ ] 调度设计 / 接口表 / 逐点 brief
- [ ] 逐次委派台账
- [ ] 双通道测试计划
- [ ] 假设清单（已验证 vs 推断）
- [ ] 回退点清单
- [ ] `note.md`（三段交接）

> 缺任一 → 审查不可进行，判 `当前不可判定`（组织不可评定）。

## 七、双通道测试要点

- 通道 A + 通道 B 全绿才进人类活测；缺通道 B = 计划不完整。
- 器械自检：报红/绿前提交“观测动作确实发生”证据；不成立 → `当前不可判定`。
- 红先证两跑制：RED = 反事实断言期望 `AssertionError`；GREEN = 正向断言通过。
- 行为系统必须走提示词注入范式，不得以 UI 点选代替。
- **F40 证据契约**：所有正式执行/复跑/取证必须经 `test_reports/_harness/test_entry_adapter.py`；每 case 至少 `result.json` / `time_wall.json` / `preflight.json` / `cmd.json` / `stdout.log` / `stderr.log` / `progress.txt` / `resources.json` / `orphans.json`；缺一不得 PASS。
- 薄测量不是 gate；但 SLO/回归是闭合证据。

## 八、交付前校验清单

- [ ] FC0–FC6 全部有独立证据
- [ ] 四子支线闭合信号与主 FC 对账一致
- [ ] `note.md` 终态处理已标注
- [ ] 变更档已填最终结果
- [ ] 三段交接完整
- [ ] 未闭合项显式标记
- [ ] `topology.md` 已更新
- [ ] `[V]` 节点记录在案
- [ ] **TAIL-R14** 已提醒主线程并留痕
- [ ] 若无全局现状变化，G2=N/A + 理由；否则主线程 closeout 已更新 `current-note.md`
- [ ] **§十 最终验收矩阵**逐行有证据/复算/不可判定标注（CP5b）
- [ ] **§十一 报告包** 7 件 artifact 齐；Q1–Q10 均有可回溯答案；不能说什么已自检
- [ ] **§十二 manifest** 自校验 `mismatch=0`；每条 PASS 有非生产者证据 + 复算命令
- [ ] **§十三 自证协议** producer≠verifier 表已核；八条反自证循环无违反；GN-004 已独立读全文
- [ ] **§十四 跨支线** 接口 diff=0；意图差异全登记；红旗已处置；未归因差异=0
- [ ] **§十五 未证明项** 已登记且报告 0 章给出数量；无「沉默未闭合」
- [ ] **§11.7 10 分钟复算** 三条命令实测通过


## 九、证据落点

| 判据 / 工作包 | 主落点 | 第二落点 |
|---|---|---|
| FC0 | `.eureka/specs/F701-a/**` | `note.md` |
| FC1 | `test_reports/f701a/mb/**` | `subs/F701-a-MB/tasks.md` + `subs/F701-a-MB/checklist.md` |
| FC2 | `test_reports/f701a/tx/**` | `subs/F701-a-TX/tasks.md` + `subs/F701-a-TX/checklist.md` |
| FC3 | `test_reports/f701a/bp/**` | `subs/F701-a-BP/tasks.md` + `subs/F701-a-BP/checklist.md` |
| FC4 | `test_reports/f701a/is/**` | `subs/F701-a-IS/tasks.md` + `subs/F701-a-IS/checklist.md` |
| FC5 | `test_reports/f701a/integration/**` | `note.md` |
| FC6 | `test_reports/f34/r14/**` | `note.md` |

> **第二落点统一口径**：子支线 FC1–FC4 = `subs/<sub>/tasks.md`（台账）+ `subs/<sub>/checklist.md`（证据索引）；`note.md` 仅 PL/主线程汇总，子支线不直接写。

## 十、最终验收矩阵（VERIFY：F701-a 完成时逐项证明什么）

> 每条 = 一个**可证伪命题**。`PASS` 仅当「证据形态齐 + 复算通过 + 器械自检成立 + 非生产者核验」四项同时成立；`BLOCKED` / `UNDECIDABLE` 不得写 `PASS`，也不得写成产品红/绿。
> 本矩阵是 FC 的**验收视图**，不新增 FC、不改 FC 定义；VC 未过只阻止 CP5b/CP6。

| # | 验收域 | 必须证明的命题（可证伪） | 证据形态 | 复算方式 | 不可判定条件 | FC | manifest key |
|---|---|---|---|---|---|---|---|
| **VC-TX-C** | TX 契约 | 「终止事务 schema/状态机已冻结，且公共契约经 s0601 + V2 落盘；不存在未登记的字段/状态变更」 | `tx/contract/schema.json`、`state_machine.md`（状态×转移×错误）、`s0601_record.json`、V2 裁决记录、`U0_kernel_adapter.pyi` 签名哈希 | `verify_contract.py` 静态断言 + schema 校验 + stub 哈希比对 | 无 s0601 / 无 V2 / stub 与 schema 不一致 | FC2 | `TX.CONTRACT` |
| **VC-TX-B** | TX 行为 | 「同一 session durable terminal 恰好一次；终止后无 post-terminal；`confirmed_at` 可外部读取且 ≥ `accepted_at`；scope/cascade 不越界不漏停；replay 可重建同一终止事实；fencing 冲突显式失败」 | 两跑计数 + 核 DB/事件对账 + `/state` 读回 + scope 矩阵 + replay 重建 diff + 冲突日志 | `tx_verify.py --run-a --run-b`；SQL 计数；逐样本比较 | 只有一跑 / 器械自检不过 / DB 不可读 | FC2 | `TX.BEHAVIOR` |
| **VC-BP-C** | BP 兼容 | 「旧消费者路径（列明清单）100% 通过；映射表无静默丢字段（缺失必须 `null`+reason）」 | `bp/compat/matrix.json`（路径×结果）、`mapping/table.json`、字段覆盖 diff | 兼容回归脚本 + 映射表字段断言 | 路径清单不全 / 存在静默丢字段 | FC3 | `BP.COMPAT` |
| **VC-BP-N** | BP 原生 | 「`/state` 按 §3.4.1 全字段（含 `terminal`/`terminal_confirmed`）；terminal 不再压成 idle；SSE replay 按 Last-Event-ID 无缺口；message `after_seq` 增量正确；active set 非全量」 | `bp/state/*.json`、`bp/terminal/*`、`bp/sse/replay.json`、`bp/message/after_seq.json`、`bp/active_set/*` | 契约测试 + 断流重连 + 增量拉取比对 | 任一项无响应且无独立确证 | FC3 | `BP.NATIVE` |
| **VC-BP-T** | BP 无双真相 | 「核 DB/事件、桥 `/state`+SSE、UI store/DOM 三处对同一 terminal 的 `event_id`/`seq`/`confirmed_at` 完全一致；桥侧无第二写入面」 | 三方对账表 + 桥侧写面审计（代码检索：写核表/写第二库/自建终态表） | `truth_audit.py` 三方 diff；写面 grep 白名单校验 | 任一层无事件 / 写面审计无法完成 | FC3 | `BP.TRUTH` |
| **VC-IS-I** | IS 增量 | 「state-only 更新只影响目标对象：实际 dirty 集 = 期望集；全 VM rebuild 次数 = 0；不存在以 memo 开关冒充增量」 | `is/diff/dirty_log.json`、`is/diff/rebuild_count.json`、legacy 对照（红先证） | 差分断言 + 强制 legacy 路径对照 + render 计数 | 观测锚点 0 / legacy 对照无法构造 | FC4 | `IS.INCREMENTAL` |
| **VC-IS-N** | IS N/SLO | 「N∈{10,20,50,100,160,200} 的 p50/p95 与 V4 阈值有明确比较结论；未达标时给出降级路径（分层/窗口/底座）」 | `is/n_slo/*.json` + `mb/slo/**` 同 env 基线 + V4 阈值记录 | `compute_slo.py` 重算 + 阈值断言 | **V4 阈值未冻结 → 只报基线，`judgement=pending`** | FC4 | `IS.SLO` |
| **VC-MB** | MB 基线 | 「基线可复算：同 env 同命令重跑，p50/p95 在记录容差内；三类红先证成立；环境指纹完整」 | `mb/**` 基线交付包 + `env_manifest.json` + `redfirst.json` | 独立复算 `analyze_*` 脚本（不复用 MB 汇总）；sha256 | 样本 <7 / env 漂移 / 红先证缺 | FC1 | `MB.BASELINE` |
| **VC-INT** | INT 合流 | 「terminal event 从核→桥→UI 贯通：同一 `terminal_event_id` 三层可见；兼容路径不破；无第二真相」 | 端到端 trace + 三方对账 + 旧消费者回归 | `integration_verify.py` 逐环机判（事件流行→桥→DOM） | 任一层缺事件 / 任一层时序倒置 | FC5 | `INT.E2E` |
| **VC-R14** | R14 二次验收 | 「R14-A（status 端点）/ R14-B（mirror 失效、abort confirmedAt）/ R14-C（label layout）/ R14-D（G5/G8）各有结果（PASS/FAIL/UNDECIDABLE），且与 F701-a 语义不冲突」 | `test_reports/f34/r14/**` + A/B/C/D 归属表 + 二次验收记录 | R14 原脚本复算 + 冲突比对表 | 未跑 / 版本未锚定 / 冲突未裁决 | FC6 | `TAIL.R14` |

**矩阵纪律**：

1. 每条 VC 至少一个证据由**非生产者**产生或复算（见 §十三 producer≠verifier）；否则该行最高只能 `UNDECIDABLE`。
2. 报告与清单中的数值**只能**来自 manifest key；手写/四舍五入后冒充原始值 → 该行判 `FAIL(evidence_integrity)`。
3. `VC-IS-N` 在 V4 未过时**不得**因「基线看起来够快」写 `PASS`。
4. `VC-R14` 未跑 → CP5b 只能 `DRAFT`，CP6 不得启动。

## 十一、人类汇报包（CP5b 交付物契约）

### 11.1 必产 artifact

| artifact | 路径 | 生产者 | 消费者 | 必须包含 | 未生成时状态 |
|---|---|---|---|---|---|
| 最终报告（机器可读主报告） | `test_reports/f701a/final/F701-a_FINAL_REPORT.md` | REPORT（主线程 + PL） | 人类 / GN-004 / 后续支线 | §11.2 全部章节；只引用 manifest key | `未生成` |
| 最终报告（人类可读） | `test_reports/f701a/final/F701-a_FINAL_REPORT.html` | REPORT | 人类 | 同源数据；图表可由 CSV/JSON 复算；不新增数字 | `未生成` |
| 证据清单 | `test_reports/f701a/final/evidence_manifest.json` | VERIFY + 各子支线提供切片 | 人类 / GN-004 / 复算脚本 | §十二 字段契约；每条 claim 有 sha256 + 复算命令 | `未生成` |
| 裁决登记 | `test_reports/f701a/final/decision_register.md` | 主线程 | 人类 / 后续接续 | V1–V5 记录、口径分歧、升级与裁决、口径变更 | `未生成` |
| 验收矩阵结果 | `test_reports/f701a/final/verification_matrix.json` | VERIFY | 报告 / 人类 | §十 逐行状态 + 证据 refs + 复算结果 | `未生成` |
| 未证明项登记 | `test_reports/f701a/final/unresolved_register.md` | VERIFY | 人类 / 报告 | §十五 字段；每项「需要什么才能证明 / 裁决人」 | `未生成` |
| 复算包 | `test_reports/f701a/final/reproduce/` | REPORT | 人类 | 10 分钟复算命令 + 期望输出 + 容差 | `未生成` |

**与 `spec.md §十七` / `note.md §十` 的关系（防双真相）**：

- **章节骨架以 `spec.md §17.1` R1–R6 为准**；`§11.2` 只给「每章必须展开什么」，不另立第二套章号。
- **意图问题以 `spec.md §17.4` Q1–Q10 为准**；`§11.4` 只给每个问题的**机判依据**，不另立第二套问题。
- **三值以 `spec.md §17.3` 为准**（已证明 / 未证明 / 当前不可判定）；机器六值到三值的映射见 `§11.3`，报告正文只写三值，manifest 保留六值。
- **落点分层**：`test_reports/f701a/integration/**`（`RPT-INT`）= INT 产出的原始报告与对账证据（**证据层**）；`test_reports/f701a/final/**` = 最终汇报包（**人读层**，只引用 manifest key，不重算数字）。两层不是双真相；若人类要求单一落点，`final/**` 为唯一人类入口，`integration/**` 保留为证据层。
- **节点定位**：按 `spec.md §19` S-1，`VERIFY/REPORT` 是 **INT 的产出约束（RPT）**，**不新增第八程序点**；若人类要求独立节点，须 `[V]`。

### 11.2 报告章节（R1–R6 为骨架；下列为各章必须展开项）

| spec 章 | 必须展开 | 内容 |
|---|---|---|
| **R1 结论** | 一页结论 | 三值总状态 + 每个 VC 一行状态 + **「未证明项 n 条」** + 残余列表 |
| **R2 三重语义状态** | TX / BP / IS / MB 四行 | 每行三值 + 至少一个独立证据落点；写明是否漂移 |
| **R3 主张-证据-残余** | `§11.3` 表 | 每条主张一行；证据 key + 复算 + 残余/边界 |
| **R4 意图对齐自证** | `§11.4` Q1–Q10 | 逐条回答，不得空答；答不上 = 该章不通过 |
| **R5 人类需裁决项** | 选择题 | 问题 + 2–4 选项 + 每项影响 + 推荐项；V5/契约遗留/降级/R14 诉求 |
| **R6 R14 尾巴** | FC6 / `TAIL-R14` | 状态 + 下一步；未跑 → 全局 `当前不可判定` |
| 展开章（建议，不替代 R1–R6） | E1–E7 | E1 验收矩阵总表（§十）；E2 TX；E3 BP；E4 IS；E5 INT（核→桥→UI 同一 terminal id）；E6 跨支线一致性（§十四）；E7 未证明项 + 复算指南（§十五、`reproduce/`） |


### 11.3 主张—证据—残余表（报告核心表；列与 `spec.md §17.2` 对齐）

| claim_id | 主张（单句、可证伪） | 证据落点（manifest key） | 复算方式 | 状态（三值） | 残余 / 限定 |
|---|---|---|---|---|---|

规则：
- 一行**只允许一个断言**；复合主张必须拆行；`claim_id` 与 manifest 一一对应。
- `状态` 报告正文**只写三值**（`已证明` / `未证明` / `当前不可判定`），机器六值留在 manifest：
  - `PASS` → `已证明`（须同时满足：独立证据 + 可复算 + 器械自检 + 红先证）
  - `FAIL` → `未证明`（附反例）
  - `BLOCKED` / `UNDECIDABLE` / `STALL` / `TIMEOUT` → `当前不可判定`
  - `N/A` → 不列行（在未证明项登记说明为何不适用）
- `残余/限定` 在有任何限定（样本量、环境、未覆盖路径、阈值未冻结）时**必填**；空白视为「无限定」并须在未证明项章说明理由。
- 数字必须由 manifest 生成；报告脚本不得把数字硬编码进 md/html。

### 11.4 必须回答的人类问题（以 `spec.md §17.4` Q1–Q10 为准；下表给机判依据）

| # | 问题（spec 原文口径） | 机判依据 / 证据 key | 答不上时 |
|---|---|---|---|
| **Q1** | 改变了什么**产品行为**？给前后对照（终止/桥/UI） | `TX.BEHAVIOR` + `BP.NATIVE` + `IS.INCREMENTAL` 的 before/after 样本 | 该章 `未证明` |
| **Q2** | 三重语义是否**都到位**？缺一会被哪条证据发现？ | 四个子 FC 的 PASS + 缺失检测用例（反例必红） | 不得写「都到位」 |
| **Q3** | 是否有**桥/UI 自定义终止语义**？如何证明没有？ | 写面审计 + `BP.TRUTH` 三方对账 + 代码检索（桥/UI 无 terminal 写入口） | `当前不可判定` |
| **Q4** | 是否引入**第二真相**？对账表是否零反例？ | `BP.TRUTH` / `INT.E2E` 对账表反例数 = 0 | `当前不可判定` |
| **Q5** | **兼容**是否真的不破？旧消费者证据是什么？ | `BP.COMPAT` 路径矩阵 + 旧路径回归 | `未证明` |
| **Q6** | UI 增量是否**对象级**而非 memo 开关？脏传播能否复算？ | `IS.INCREMENTAL`（dirty 集/rebuild 计数/legacy 对照） | `未证明` |
| **Q7** | MB 是否仍只是**输入**而非 gate？ | MB 启动/闭合双层语义 + 未阻断记录 | 说明偏差 |
| **Q8** | 是否误入**非目标**（AEP 并行/WebGL/label 主因/R14 塞入/测量扩权）？ | 变更范围审计 + 交付物清单对照 J1/J9/J10 | `未证明` |
| **Q9** | 每个 `FC-*` 是否**可复算**？复算命令是什么？ | manifest 每条 `recompute.cmd` + `§11.7` 抽检 | 该 FC 不得 PASS |
| **Q10** | 报告中哪些是**推断**而非证明？推断是否被误写成结论？ | 主张表 `残余/限定` 列 + 推断标签（`[推断]` 不得进 PASS 行） | 报告不完整 |

> 补充（本清单的验收要求，不替代 Q1–Q10）：Q4 的「零反例」与 Q9 的「可复算」是 CP5b 的硬门；Q10 的推断误写按 `FAIL(evidence_integrity)` 处理。


### 11.5 必须标「未证明 / 当前不可判定」的项（不得包装成绿）

- 任何 `UNDECIDABLE` / `BLOCKED` / `TIMEOUT` / `STALL` 行。
- **SLO 阈值未由 V4 冻结**时的所有「是否达标」结论（只能报基线）。
- **R14 未跑**时的二次验收与全局闭合。
- 未观测到的旧消费者路径、未覆盖的 replay 分支、未验证的 fencing 竞态。
- 器械自检不成立（锚点 0 / 注入不可达 / `timeOrigin` 未变）的任何「产品红/绿」。
- 未做三方对账时的「无双真相」结论。
- 仅单跑、未两跑的 exactly-once 结论。

### 11.6 不能说什么（红线话术）

- 不得说「F701-a 已全局闭合 / 全部通过 / 无风险 / 零残余」——除非 CP6 人类签收且未证明项清零。
- 不得说「性能已达标」——V4 未冻结阈值时。
- 不得说「R14 已验证 / F34 已收口」——R14 未跑时。
- 不得说「无双真相」——未出三方对账表时。
- 不得说「可替代旧核 / 已生产就绪」——超出本支线证据域。
- 不得把 `BLOCKED` / `UNDECIDABLE` 写成「暂不可用」「基本可用」等模糊绿。
- 不得把子支线闭合表述为 F701-a 闭合（J12）。
- 不得引用不存在或未入 manifest 的证据。

### 11.7 人类 10 分钟独立复算路径

```powershell
# 1) manifest 自校验（sha256 + 状态一致性 + 每条 PASS 是否有复算命令）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/final/verify_manifest.py --case-id f701a_manifest --evidence-dir test_reports/f701a/final/runs/<utc>_manifest --case-timeout-s 120 --whole-timeout-s 120
# 2) 验收矩阵复算（逐行重算状态）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/final/verification/recompute_all.py --case-id f701a_matrix --evidence-dir test_reports/f701a/final/runs/<utc>_matrix --case-timeout-s 120 --whole-timeout-s 300
# 3) 抽两条关键主张（TX exactly-once + IS N SLO）
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/tx/tx_verify.py --case-id f701a_tx_spot --evidence-dir test_reports/f701a/final/runs/<utc>_tx --case-timeout-s 120 --whole-timeout-s 300
python test_reports\_harness\test_entry_adapter.py --script test_reports/f701a/is/n_slo/compute_slo.py --case-id f701a_is_spot --evidence-dir test_reports/f701a/final/runs/<utc>_is --case-timeout-s 120 --whole-timeout-s 300
```

期望：1) `mismatch=0`；2) 矩阵状态与报告一致；3) 两条抽检与 manifest 数值一致（容差在 `reproduce/` 内声明）。任一不一致 → 报告判 `FAIL(evidence_integrity)`。

> 上述脚本路径为**执行期落地目标**（`verify_manifest.py` / `recompute_all.py` / `reproduce/` 由 `VERIFY-1`、`REPORT-1/4` 产出）；未落地前，人类复算路径 = 手动执行 manifest 中各条 `recompute.cmd`，不得以「脚本还没写」为由跳过复算。


## 十二、证据 manifest 契约（`evidence_manifest.json`）

```json
{
  "manifest_version": "1.0.0",
  "generated_at": "<utc>",
  "f701a_version": "<spec 版本>",
  "env": {
    "git_rev": "...", "build_hash": "...",
    "kernel": {"base_url": "...", "version": "..."},
    "bridge": {"port": 0, "version": "..."},
    "dev_offset": 0, "provider": "deepseek-flash", "model": "deepseek-flash"
  },
  "claims": [{
    "claim_id": "VC-TX-B.1",
    "statement": "同一 session durable terminal 恰好一次",
    "status": "PASS",
    "fc": "FC2", "vc": "VC-TX-B",
    "evidence": [{
      "key": "TX.EXACTLY_ONCE.RUN_A",
      "path": "test_reports/f701a/tx/exactly_once/run_a/result.json",
      "sha256": "...",
      "kind": "adapter_case | raw_db | trace | probe | report",
      "produced_by": {"leaf": "TX-2", "task_id": "ses_..."},
      "recompute": {"cmd": "python ...", "cwd": "D:\\eureka_agent", "expected": "count==1"}
    }],
    "residual": ["n=1 次长任务样本；未覆盖并发终止"]
  }],
  "coverage": {"fc_covered": ["FC0","FC1","FC2","FC3","FC4","FC5","FC6"], "uncovered": []},
  "unresolved_refs": ["U-01", "U-02"],
  "redfirst_refs": ["..."],
  "gn004_refs": ["ses_..."]
}
```

**字段纪律**：

- `sha256` 必填；文件不存在/哈希不符 → manifest 自校验失败。
- `path` 一律相对仓根；禁止绝对路径、禁止 `..`。
- `status=PASS` 的 claim **必须**至少 1 条 evidence 带 `recompute.cmd`，且该 evidence 的 `produced_by.task_id` ≠ 报告作者（避免自证）。
- `residual` 非空时，报告该 claim **不得**出现「无条件成立」表述。
- `coverage.uncovered` 非空 → CP5b 不得 PASS。
- manifest 由脚本生成；手改 JSON 视为证据完整性缺陷（`FAIL(evidence_integrity)`）。

## 十三、自证协议（如何证明「已完成」而不自证循环）

### 13.1 五类证明（与 `spec.md §十八` PR-1..PR-5 同构；本表给落地门）

| spec id | 证明 | 要回答 | 承载 artifact | 硬门 | 失败时 |
|---|---|---|---|---|---|
| **PR-1** | contract proof | 契约是否冻结且可机判？ | schema + 状态机 + s0601 + V2 | 契约测试全过；stub 哈希一致 | `UNDECIDABLE` |
| **PR-2** | behavior proof | 行为是否在真实运行路径成立？ | 通道 A 用例 + 通道 B 提示词注入逐环机判 | 双通道全绿；行为系统禁止 UI 点选代替 | `UNDECIDABLE` / `FAIL` |
| **PR-3** | evidence proof | 证据是否可复算、可追溯？ | F40 九件套 + 红先证 + 器械自检 + manifest | 九件套齐；sha256 对；RED/GREEN 双成立 | `UNDECIDABLE` |
| **PR-4** | integration proof | 跨层是否同源一致？ | INT 三方对账 + 接口 diff | 同一 `terminal_event_id`；diff=0 | `UNDECIDABLE` |
| **PR-5** | human acceptance | 人类是否知情并裁决？ | `decision_register.md` + Q1–Q10 答案 + `[V]` | 未证明项逐项裁决；G2 closeout | 不得宣称闭合 |


### 13.2 producer ≠ verifier（反自证循环的核心）

| FC | 生产者 | 独立核验者 | 独立方式（必须复用原始层，不得复用生产者汇总） |
|---|---|---|---|
| FC0 | 主线程 / PL | GN-004 | 独立读四锚原文 + 交叉引用扫描 |
| FC1 | MB 叶 | 独立复算叶 / PL | 从 `samples[]` 重算 p50/p95；不复用 `n_scan_summary` |
| FC2 | TX 叶 | 独立验证叶 + GN-004 | 从核 SQLite / 事件原始表复算计数 |
| FC3 | BP 叶 | 独立叶 | 从 `/state` 原始响应与 SSE 原始帧复算 |
| FC4 | IS 叶 | 独立叶 | 从 trace 原始事件与 DOM 计数复算 |
| FC5 | INT | 主线程 + 人类 | 三方对账脚本（核/桥/UI 各自原始面） |
| FC6 | F34 / 主线程 | 人类 | R14 原始结果与版本锚定比对 |

### 13.3 反自证循环规则（1–5 = `spec.md §十八` 五条硬规则；6–8 为本清单增补）

> 1–5 与 spec 同义复述，便于执行核对，不新增判据；6–8 是 F40/器械/证据追加纪律。

1. **判据先红后绿**：任何新增/修改判据必须先证明「能红」，再用于判绿；判据变更须重新红先证。
2. **判据与实现分离**：复算脚本**不得 import 被测实现**；只读原始证据（JSON/SQLite/日志）。
3. **结论与数字分离**：报告只引用 manifest key；数字由脚本从证据生成。
4. **单支线不给自己发合格证**：子支线可自测，但 FC 级 PASS 必须有非生产者证据。
5. **GN-004 独立读全文**：不得只提供摘要；执行者不得自扮 GN-004。
6. **器械自检先行**：锚点 0 / 注入不可达 / `timeOrigin` 未变 → 结论只能 `当前不可判定`。
7. **超时三值**：`命中 / 确认空（独立源）/ 超时=不可判定`；禁止把超时写成 `false`/`0`/`[]`。
8. **证据只追加**：不得覆盖旧证据以「修正」结论；重跑生成新 `run_id`，旧证据保留并在报告说明差异。

### 13.4 GN-004 接入（最终报告前）

- 输入：四锚全文 + `F701-a_FINAL_REPORT.md` + `evidence_manifest.json` + `unresolved_register.md` + `decision_register.md` + 各子支线 checklist。
- 要求：独立读取，不得接受「只看某几段」；HARD 项 → 修正后完整复审（不得只审改动点）。
- 结论写入 `decision_register.md`；`SOFT_BLOCK` 必须由人类裁决，执行者不得自判放行。
- GN-004 结论 ≠ 人类 `[V]`；两者都必须有。

### 13.5 F40 证据契约与最小引用

- 所有正式执行经 `test_entry_adapter.py`；六值状态；九件套；退出码语义按适配器 README §3.5。
- 报告引用**最小证据**：一个 claim 引用 1–3 个 key，`key → path → sha256 → cmd` 一跳可达；不得整目录「打包引用」代替具体证据。
- 图表必须标注数据源 key；图与表冲突时以 manifest key 指向的原始文件为准。

## 十四、反「各子支线各自最优」（跨子支线一致性）

### 14.1 接口一致性三表 diff（必须为 0）

| 字段 | TX `TerminalEvent`/`TerminalView` | BP 投影 | IS 消费 | nullable | reason |
|---|---|---|---|---|---|
| `state` | 五值 `idle/running/stopping/terminal/unavailable` | 同五值（兼容视图可归一化到 busy） | 同五值 | 否 | 原生必须同枚举 |
| `terminal` | `TerminalView` | 同结构（最小子集） | 同结构 | 否（无终止时 status=none） | 唯一生产者 TX |
| `terminal_confirmed` | `terminal.confirmed` | 同值 | 同值 | 否 | 桥不得自推 |
| `terminal_event_id` | 必填（`event_id` alias） | 必填 | 必填 | 否 | — |
| `seq` | 必填 | 必填 | 必填 | 否 | — |
| `confirmed_at` | 必填 | 必填 | 可选 | 是（旧消费者） | 兼容视图可为 `null` |
| `reason` | 必填 | 必填 | 可选 | 是 | 同上 |
| `scope` | 必填 | 必填 | 可选 | 是 | UI 只用最小终态 |

规则：字段名/类型/必填性任一不一致且未登记 `reason` → INT 判 `FAIL(interface_drift)`；三表由 INT 生成，不由子支线各自声明。

### 14.2 意图对齐问题清单（登记制，参照 GN_SEM `registered_deviations`）

| id | 差异 | owner | 是否计失败 | 是否阻塞 CP5b | 处置 |
|---|---|---|---|---|---|
| `D-1` | 兼容视图与原生视图字段集不同（兼容缺 `fencing_token`） | BP | 否 | 否 | 兼容视图显式 `null`+reason；原生必须齐 |
| `D-2` | IS 只消费最小终态，不消费 `scope` | IS | 否 | 否 | 接口表标 nullable |
| `D-3` | MB 阈值 `pending` 与 IS 验收口径并存 | MB/IS | 否 | 是（V4 前） | V4 前只报基线 |

规则：**沉默不算对齐**；未登记的差异一律按「不一致」处理。

### 14.3 局部最优红旗（出现即须处置并留痕）

1. 子支线 SLO 达标，但 INT 端到端不达标。
2. 桥自建缓存/补偿来掩盖核缺失字段（第二真相前兆）。
3. UI 绕过原生事件回退到旧 facts（语义回退）。
4. 两套映射表 / 两份 schema / 两个「真相」读模型。
5. 指标改善但语义退化（如终止变乐观、idle 被当 completed）。
6. 单支线自造字段名，未入 §14.1 接口表。
7. 报告只引用本支线证据，不引用跨支线对账。

处置：红旗 → 记录 owner + 证据 + 处置结论；未处置红旗 ≥1 → CP5b 不得 PASS。

### 14.4 未归因差异

- 每条差异必须归因到：`contract` / `behavior` / `measurement` / `environment` / `semantics`；归不进去 → `UNDECIDABLE`。
- **禁止**「综合优化」「整体调优」式归因。
- 未归因差异 > 0 → CP5b 不得 PASS；由 INT 汇总成 `unattributed.json` 并在报告 §9 列明。

### 14.5 冲突升级

子支线 → PL → 主线程 → 人类 `[V]`。禁止子支线私了、静默改判据、或以「本支线已达标」压过跨线冲突。升级与裁决写入 `decision_register.md`。

## 十五、未证明项登记（UNPROVEN register，`unresolved_register.md`）

| 字段 | 含义 |
|---|---|
| `id` | `U-NN` |
| `项` | 未证明/不可判定的具体命题 |
| `类型` | `未观测` / `判据未冻结` / `器械不足` / `环境缺失` / `依赖未到` / `范围外` |
| `影响的主张` | 关联 VC / claim_id |
| `需要什么才能证明` | 具体实验/裁决/数据（不得写「后续再看」） |
| `裁决人` | 人类 / V4 / F34 / 后续支线 |
| `当前状态` | `未开始` / `进行中` / `已接受（人类）` / `阻塞` |

**预登记（执行期更新，不得删除）**：

| id | 项 | 类型 | 影响 | 需要什么 | 裁决人 |
|---|---|---|---|---|---|
| `U-01` | SLO 阈值未冻结 | 判据未冻结 | VC-IS-N | V4 人类裁决阈值 | 人类 |
| `U-02` | R14 未跑 | 依赖未到 | VC-R14 / CP6 | F34 R14 执行 | 人类 / F34 |
| `U-03` | 桥 replay 分支覆盖不全 | 未观测 | VC-BP-N | 断流重连多分支样本 | BP |
| `U-04` | cherry 受控写面外路径未覆盖 | 范围外 | VC-INT | 需人类授权扩面 | 人类 |
| `U-05` | 大 N 底座（WebGL/Canvas）未决策 | 判据未冻结 | VC-IS-N | N 扫描 + V4 | 人类 |
| `U-06` | 旧消费者全路径未穷举 | 未观测 | VC-BP-C | 路径清单评审 | BP / PL |

> 未证明项**不是失败**，但**必须显式**；报告 0 章必须给数量，CP6 必须逐项人类裁决。

## 十六、变更区（append-only）

> v1（2026-11-15）：F701-a 初版证据面；FC0–FC6、CP0–CP5、R14 尾巴、双通道与证据落点。
> v1.1（2026-11-15）：补强最终验收矩阵（§十，VC-* 十项）、人类汇报包（§十一，artifact/章节/主张表/Q1–Q10/不能说什么/10 分钟复算）、manifest 契约（§十二）、自证协议（§十三，producer≠verifier + 八条反自证循环）、反局部最优（§十四）、未证明项登记（§十五）；CP 表新增 `CP5b` / `CP6`（不改既有 CP 编号与语义）；§八 交付前校验与 §十 交接同步追加入口。
> v1.3（2026-11-15）：五路增强整合；§九 第二落点统一 sub tasks+checklist；§14.1 补 `state`/`terminal`/`terminal_confirmed`；CP0 重新打开待 T3；final/** 唯一人读入口。

## 十七、交接（三段，强制）

- **(1) 工程过程**：已建主 FC 映射、CP0–CP4、CP5b/CP6、R14 尾巴、对照物、双通道与证据落点；已补最终验收矩阵、人类汇报包、manifest 契约、自证协议、反局部最优与未证明项登记；GN-004 T1/T2 已复审。
- **(2) 交接状态**：F701-a T5 警示放行（HARD 0）；CP0 `已闭合`；人类 `[V]` 已过；待 Homura 固定（CP0b）· 三值 = `未闭合（[V] 已过；待 Homura）`；CP5b/CP6 未开始；W1 未启动。
- **(3) 最终结果**：证据面骨架成立（v1.1）；未闭合项 = `[V]`/Homura、W1 叶级 brief、子支线证据、契约裁决、最终报告包、R14 尾巴。

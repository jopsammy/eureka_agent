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

---

## 十八、W1 执行证据索引（append-only，2026-11-15）

> 只登记「证据在哪 + 三值」，不重复判据正文；`PASS` 一律带限定。**本节不构成闭合声明**。

### 18.1 共享栈（基础设施，非测试证据）

| 项 | 证据 | 三值 |
|---|---|---|
| 恢复（ops） | `test_reports/f701a/ops/restore_20261115/**`（三源一致；23333 27940 未动） | `PASS（限定）`：未过 F40、缺 `orphans.json`、无 sha 基线 |
| 独立核验 | `test_reports/f701a/ops/verify_20261115/**`（`verify_result.json` / `verify_summary.md`） | `PASS（限定）`：20:05–20:06 快照；不覆盖后续漂移 |

### 18.2 TX（FC2 方向）

| 项 | 证据 | 三值 |
|---|---|---|
| V2 落账 | `test_reports/f701a/tx/contract/V2_LANDING_CHECK.json`、`v2_landing_check.py` | 25/25 PASS（草案） |
| 契约套件两跑 | `tx/contract/**` + `TX1-V2-CONFORMANCE-04` | RED 14/14 / GREEN 21/21 |
| review/C 判读 | `tx/review/C/REREAD.md` | 已判读（非恒真 30/30） |
| E-1 回归锁 | `tx/tx2/evidence/E1-REGRESSION-LOCK/**`（A-1..A-4；**A-2 真缺陷已修** `store.py:788-808`） | PASS（方案 A；opencode 零改动） |
| TX-2 | `tx/tx2/evidence/TX2-TWO-RUN-04/**`、`test_terminal_txn.py` | `已证明（限定）`（2.1/2.2/2.3） |
| 2.3 DB 中途 | `tx/tx2/evidence/TX23B-RUN-07/-08/**`（`store.py:486/:503` 前 `os._exit`） | `已证明（限定）`：未覆盖 COMMIT 后/fsync/掉电/跨进程 |
| fencing 冲突 | `tx/tx2/evidence/TX23-RUN-07/-08/**`、`tx/review/E/VERDICT.md` | split_brain=0、旧 token 显式失败、terminal_count=1 |
| TX-4 纯函数 | `tx/tx4/evidence/TX4-SCOPE-03/-04/**`、`tx/review/G/VERDICT.md` | 纯函数已证明；级联执行未落地 → `未闭合` |
| 迁移 | `tx/tx2/terminal_txn_migration_plan.md` | 方案 B 未落地（待裁） |
| 回归基线 | 全量 `模块i_EurekaProkaryon` **337 passed**（本轮） | 未降 |

### 18.3 BP（FC3 方向）

| 项 | 证据 | 三值 |
|---|---|---|
| 映射表 v1.0.0 + PATCH | `bp/mapping/mapping_table.{json,md}`、`PATCH_20261115.md` | 表级；I-1..I-8/K4 已处置 |
| GOLDEN-R3 / REDFIRST-R3 | `bp/mapping/evidence/BP1-GOLDEN-R3/**`、`bp/redfirst/evidence/BP1-REDFIRST-R3/**` | PASS（20/20、13/13） |
| 独立复核 轮 1 | `bp/verify/run_20261115/**` + `field_diff.json` | `FAIL（形状层）`（3 处可空性 + K4 + 器械假红） |
| 独立复核 轮 2 | `bp/verify/r2/BP1_R2_REPORT.md` | `PASS（形状层，限定）`；`non_tautological=true` |
| 断言清单 | `bp/mapping/assertions.md` | 103 consumer 行 / 0 UNCLASSIFIED / 14 null+reason |
| 词表 D-4 | `subs/F701-a-BP/checklist.md §9.5.5` | `additive` 已登记 |
| BP-2 harness | `bp/bp2_harness/**`（native/parity/sse R2/audit） | PASS（给定样本）；**不证明运行期** |
| AD-3 静态审计 | `bp/bp2_harness/audit_second_truth.py` | hard=0 / soft 75 全白名单（仅两文件范围） |
| GATES | `bp/bp2_harness/GATES.md` | G-A/B/C/E 未过；G-D 部分 |

### 18.4 MB（FC1 方向）

| 项 | 证据 | 三值 |
|---|---|---|
| live N 扫描 | `mb/n_scan/live/**`（6 档 × 7 样本；`env_id 594cc592`） | 数据齐；`未闭合` |
| probe 计数 | `mb/n_scan/live/*_probe.json`（`env_id 36e34907`；OFF/ON） | 数据齐；OFF 臂非零（I-B） |
| 独立复算 | `mb/verify/independent_verify_live.json`（57/57）、`independent_verify_probe.json`（114/114） | mismatch=0 |
| Profiler | `mb/profiler/live/profiler_live_noop.json` | 仅 noop；terminal/state_only `UNDECIDABLE` |
| 桥探针 | `mb/bridge_probe/live/bridge_probe.json` | 4 unavailable + 1 need_confirm |
| SLO | `mb/slo/live/**` | 6/6 undecidable；`met=0` |
| 器械修复/事故 | `mb/dev/INCIDENT_20261115_db_crosswrite.md` | 已修 + 跨实例写 RED 实际红；dev-52 已还原 |
| 资源门 A-6 | `mb/dev/A6_resource_gate_scope.md` | 已留痕；门自检 RED/GREEN |

### 18.5 IS（FC4 方向）

| 项 | 证据 | 三值 |
|---|---|---|
| 对象模型/键 | `is/model/{object_model.md,keys_spec.md,criteria.md}` | 已落（V4 冻结 12 键） |
| V4 | `is/v4/{v4_record.md,v4_freeze.json}` | 已冻结（阈值/预算/路径） |
| domain 实现 | `src/domain/isObjectModel.ts`、`isDelta.ts` | 已落 |
| view 实现 | `ClusterTreeCanvas/Iso/LabelLayer/Panel/r13PanelMemo/structureState` | 已落；开关默认 OFF |
| R1–R10 | `is/model/runs/20261115_is_p1_view_r4/view_probe/r1r10_good.json` | R1/R4/R5/R6/R7/R9 实测；R2/R3/R10 N/A(view)；R8 `已证明（测试窗口）` |
| OFF 等价 | `isTerminalFirst/isRegression` 快照对比 | ON/OFF 深相等；默认未改 |
| GN-004（view） | `is/gn004/gn004_is_p1_view_review.md` | HARD 0 / SOFT 8 |
| GN-004（R8/IS-6） | 同上轮记录 | HARD 0 / SOFT 3 |
| IS-6 | 轮 1 `undecidable(device_rejected...)`；轮 2 `BLOCKED(instance_frozen_high_cpu)` | **0 样本**；不得判 met |

### 18.6 未证明项（CP5b `unresolved_register` 预备）

| id | 项 | 类型 | 影响 |
|---|---|---|---|
| `U-01` | SLO 阈值口径（FPS 刷新耦合 / N 截断） | 判据未冻结 | VC-IS-N |
| `U-02` | R14 未跑 | 依赖未到 | VC-R14 / CP6 |
| `U-03` | 桥 replay 分支（SSE need_confirm） | 未观测 | VC-BP-N |
| `U-06` | 旧消费者全路径未穷举 | 未观测 | VC-BP-C |
| `U-07` | dev 实例冻结根因未定 | 环境缺失 | MB/IS live 全部 |
| `U-08` | 契约未冻结（V2 awaiting_human） | 依赖未到 | TX-1.2 / BP-2 |
| `U-09` | `causation_id`/`correlation_id` required 张力（E-9） | 判据未冻结 | VC-TX-C |
| `U-10` | COMMIT 后/fsync/掉电/跨进程崩溃未覆盖 | 未观测 | VC-TX-B |
| `U-11` | state-only 注入面 / confirmed terminal 源缺失 | 器械不足 | VC-IS-I / VC-IS-N |
| `U-12` | V4 N 口径未裁（产品封顶 65；N≥100 结构不可达） | 判据未冻结 | VC-IS-N |
| `U-13` | V4 FPS 口径未裁（实测 108–119Hz vs 60Hz 假设） | 判据未冻结 | VC-IS-N |
| `U-14` | 共享索引写放大（33.2MB/85,788 行；H6 推断未证） | 未观测 | P0 / 稳定性 |
| `U-15` | mirror 重复映射查重缺陷（fixture 清库后 `skipped=0`；非长期 DB 污染） | 未观测 | BP/稳定性 |
| `U-16` | §15.2 三处事实错误（已由 §16.0 更正；原文保留） | 更正登记 | — |
| `U-17` | P0 CPU 95.3% 无采样/profile（进程已清理，禁复测） | 器械不足 | P0 / U-07 |

### 18.7 E4 / E-9 证据（2026-11-15 深夜）

| 项 | 证据 | 三值 |
|---|---|---|
| E4 两臂（OFF/ON） | `p0/e4_20261115/{off,on}/f40*/**`、`REPORT.md` | 均 `NOT_FROZEN`；H2 `EXCLUDED_FOR_THIS_HARNESS`（限定） |
| E4 器械自检/红先证 | `p0/e4_20261115/selftest/machinery_selftest.json`（13/13） | PASS；单 HTTP 超时/CPU 缺失/仅日志停/稀疏确认 均判非冻结 |
| E4 探针独立复核 | `ses_e20d14b0affe4bDF6if7oU9zzy`（5 HARD → 修 → CAN_GO_LIVE） | 可采信（探针层） |
| E4 三源/清理 | `runtime_ports_dev-57.json`、listeners、registry | 三源一致；共享 owner 不变；自有 PID 全灭 |
| E-9 修正包 | `tx/contract/V2_CORRECTION_PACKAGE.md`、`V2_SUBMIT_PAYLOAD_DRAFT_02.json`（draft/未提交） | `就绪（待裁/待提交）` |
| E-9 两跑 | `tx/contract/tests/tx1_contract_redgreen.py` + 证据 | RED 17/17、GREEN 22/22；33 invalid 全拒 |
| E-9 未破坏矩阵 | `v2_landing_check.py`（25/0/PASS） | D1/D3/D5/D6/D7/C-1 未放宽 |
| E4 覆盖限定 | `note §17.1/§17.5` | ON 臂 IS 负载未行使（`ticks=0`、`anchor_hits=0`）、两臂非 like-for-like → H2 排除度受限（`U-18`） |

### 18.8 E4b 证据（2026-11-15 深夜）

| 项 | 证据 | 三值 |
|---|---|---|
| E4b 两臂 | `p0/e4b_20261115/{off_attempt11_single_node,on_attempt1_case_timeout_no_json}/**`、`REPORT.md` | OFF `UNDECIDABLE(confirmation_window_insufficient)`；ON `NOT_FROZEN` |
| panel 真实打开 | `off_attempt11_single_node/dev/panel_inject.json` + `panel_screenshot.png`（`[data-cluster-tree-panel]` 命中 1） | 已证实（panel 维度） |
| state-only 注入 | 1,250 键枚举，`nscan/status_tick/...` 全 undefined；`ticks=0/0` | `UNDECIDABLE(no_state_only_injection_surface)` |
| like-for-like | `REPORT.md §4`（seed 20/20、树型 d4f3、panel-open、2×60s） | 近似（mirror 8,428 vs 8,358） |
| H2 | `note §18.4` | `H2_NOT_SUPPORTED（限定）`；**不采信为闭合证据** |
| H8 新线索 | `REPORT.md 附录A`（8/16 boot evaluate 停摆：a4/a6/a8/a9/a12/r1/r3/r4） | `[推断（强）]`；机制 `当前不可判定` |
| 流程偏差 | `note §18.6`（P-1..P-5） | 流程/D-T 偏差；结果只作线索 |
| 器械自检 | `selftest/f40e` 17/17；复核 `ses_e20b6769affeQjQrFpD2P45Rc3` | PASS（探针层） |
| 三源/清理 | `runtime_ports_dev-57.json`；registry 领用/释放；listeners | match=True；共享 owner 不变；无残留 |

### 18.9 N 口径裁决与实现证据（2026-11-15）

| 项 | 证据 | 三值 |
|---|---|---|
| 裁决落账 | `is/v4/v4_record.md §8/§9`；`is/v4/v4_freeze.json r2`；`subs/F701-a-IS/{tasks,checklist}.md §十六` | 已落账（N 档 10/20/50/100/160；200 `out_of_scope`；160 baseline） |
| V4 重写 | `v4_freeze.json`（帧时间 SLO、`r1_frozen_at` 保留、`fps_*_legacy{deprecated}`）；`v4_freeze_r1_backup.json`、`v4_freeze_r2_pre_cleanup.json` | r2 生效；旧证据保留 |
| 生成器 | `is/v4/make_v4_freeze.py`（r2 逻辑、`--check`）；幂等 sha `f029345275d8105d…` | PASS；drift 可判（人为改 n_levels → CHECK_FAIL） |
| N 修正实现 | `useChildSessions.ts`：`DEFAULT_SUBTREE_COLLECT_LIMIT=256`、`resolveSubtreeCollectLimit()`、`@deprecated MAX_SUBTREE_NODES`、`withQueryTimeout`（覆盖单次 `list()`）、`truncatedReason`、`nextParents`、`resumeCap=max(1,max+1)`、`queryTimeouts` | 静态实现；64 不再是产品语义 |
| 测试/红先证 | `R3TruncationOrphan.r3.test.ts`（旧 `toBe(64)` 移除；65 行→显式 limit=64；新增 B/C/续采/守恒/真实父子树） | RED **6/6** 实际红（M1 64 / M2 静默 / M3 200-100 / M4 悬挂 / M5 timer leak / M6 丢 c1）；Node PASS×3 |
| N=160 可达 | 独立构造 10 层/160 节点：`childSessions=160 / omitted=0 / truncated=false`；续采 160 唯一 | 已证明（受控 fixture，非 live） |
| N=200 | 测试注释 + `out_of_scope` | 未测（如实） |
| 浏览器全量 | `n_fix/runs/*/adapter_browser` | `BLOCKED(resource_rss_high)`；未重试未降墙（`U-23`） |
| 越界检查 | 仅 cherry 2 文件（hook + test）；其余零改动 | 复核确认（public/.anchors 因 bash deny 未直接 stat，记录为观测受限） |
| 外置复核 | 轮 1 `ses_e203d92a7ffeO6UHKOWFPARJ72` → 轮 2（resume）→ 轮 3（resume） | 轮 3 = **全部关闭** |

### 18.10 E3′ / V2-02 / N 浏览器证据（2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| V2 `-02` | governance `f701a-v2-terminal-20261115-02`（`awaiting_human`、`content_hash 75469517…`、`updated_at 2026-11-16T00:04:39+08:00`） | 已提交、待裁；public 零写入 |
| V2 `-01` | governance 记录（`awaiting_human`、`8692cd97…`） | 未动 |
| E3′ | `p0/e3p_20261115/{REPORT.md,result.json,analysis.md,dev/**,f40/**,selftest/**}` | `UNDECIDABLE(no_profiler)`；boot=1、无重试；整轮 70.717s |
| E3′ 器械自检 | `p0/e3p_20261115/selftest/**`（9/9） | PASS（无 profile→不判 LOCALIZED；单超时不判同窗；合成 busy70%→LOCALIZED） |
| E3′ profile/trace | `p0/e3p_20261115/profile|trace`（空） | 未取到（器械就绪缺陷 `U-26`） |
| N 浏览器 | `is/n_fix/browser_20261115/runs/adapter_browser/**` | `BLOCKED(resource_rss_high)`（1673.59MB > 1536；未重试未降墙） |
| N 静态事实 | `is/n_fix/browser_20261115/report.md`（5/5，附 file:line） | PASS（160 可达 / 200 out_of_scope / 256 非上限 / deprecated / 旧断言移除） |
| N 红先证 | `browser_20261115/runs/redgreen/**`（3/3） | PASS（默认界=64 红 / 200 入判据红 / 截断静默红） |
| `U-23` | 同上 | **仍 BLOCKED** |

### 18.11 E3″ / N 分片证据（2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| E3″ live | `p0/e3pp_20261116/{REPORT.md,result.json,instrument_order.json,dev/**,f40/**,selftest/**}` | `BLOCKED(instrument_stall)`；boot=1、retries=0；whole 57.416s |
| E3″ 器械前移 | `instrument_order.json`（`t_prof=1794760006.677` < `ready_done=06.781` < panel） | 已证明（前移生效） |
| E3″ profile/trace | `p0/e3pp_20261116/profile|trace`（空） | 未取到（stall 前 kill） |
| E3″ 自检 | `selftest/**`（14/14，含 profiler 顺序合格性） | PASS |
| E3″ 侧信号 | DUT CPU 28/31 >100%（mean 163.55%、peak 449.5%） | **非定位证据**（无 profile） |
| N 分片 | `is/n_fix/browser_shards_20261116/runs/**` + `enumeration.md` | 10/10 `BLOCKED(resource_rss_high)`；覆盖 0/10 |
| N 分片峰值 | 最小 1537.484MB（仅超 1536 约 1.484MB）；最大 1680.188MB | 资源门先拦，未进入用例 |
| N 分片自检 | `selfcheck/sc_resource_red`（limit=1→BLOCKED）、`sc_green_fail`（exit 7→FAIL） | 器械有区分力；未误记 PASS |
| `U-23` | `note §21.2` | **仍 BLOCKED** |
| `U-28` | panel 等待缺心跳（D-T2/D-T4） | 新器械缺陷；E3‴ 需新授权 |

### 18.12 E3‴（未运行）/ N-1600 / V2 预检证据（2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| E3‴ 前置门 | 4096 无 LISTEN；lease `state=degraded` / `kernelPid=22032`(DEAD) / `generation=2`；8770 pid 13364 在听；23333 27940 未动 | `BLOCKED(shared_face_down)`；**未 boot** |
| N-1600 分片 | `is/n_fix/browser_1600_20261116/{report.md,coverage_summary.json,runs/**}` | 10/10 `BLOCKED`；峰值合计 1605.488–1779.871MB；覆盖 0/10 |
| N-1600 门 | 10 片 `rss_limit_mb=1600.0`；`--approval-ref human-20261116-f701a-n-browser` | 未用 2048；未降墙 |
| N-1600 自检 | `selfcheck/selfcheck_summary.json`（limit=1→BLOCKED；1024→PASS；exit7→FAIL） | 门有区分力；未误记 PASS |
| `U-23` | `note §22.2` | **仍 BLOCKED**（1600 不足，最小超 5.488MB） |
| V2 预检哈希 | `tx/v2_landing_precheck_20261116/sha256_manifest.json`（67/67 一致） | PASS（草案层） |
| V2 public 现状 | `REPORT.md §二`（`public/schema/terminal` 不存在；pyi 2.0.0；CHANGELOG 无条目） | 零写入 |
| V2 G-5 | `REPORT.md §五`（validate_contract 路径冲突、S0601 陈旧、缺族 CHANGELOG、pyi §一 best_effort） | **未过**（`U-30`） |
| V2 G-2 | 治理查询可达、未提交 Geass | 只读 PASS |
| `U-29` | 共享核异常（外部 07:54 重启后 degraded/DOWN） | 待恢复（人类/主线程） |

### 18.13 共享恢复 / V2 G-5 / N-1800 证据（2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| 共享恢复 | `p0`→`ops/recover_20261116/{01_status..11_final_state,SUMMARY.md}` | `BLOCKED(shared_recovery_failed)`；未重启；起 dev=0 |
| 共享恢复关键矛盾 | 08:31:08 独立 HTTP200 vs 08:31:14 guard `health_timeout`（`10_after_ready_flap.txt`） | `U-31`（guard 判定缺陷） |
| 共享事后快照 | 4096 pid 32320 LISTEN + health 200；lease 仍 degraded/22032（`asOf 08:05`） | 三源不一致 → E3‴ 仍 `BLOCKED` |
| 共享再更新（08:5x） | 4096 **无 LISTEN**（32320 已被 guard 杀）；lease 仍 degraded/22032 | E3‴ 以 `BLOCKED(shared_face_down)` 为准 |

### 18.14 U-31 / 恢复 / E3‴ / N-runner / V2-ready 证据（2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| U-31 根因 | `test_reports/f701a/...`（guard 修复叶证据） + `.trae/documents/20261116_模块0_U31_guard健康判定修复.md` | 已证实（2s 单探/15s 窗口/采样稀疏/无最终确认/静默） |
| U-31 修复 | `kernel_guardian.py`（窗口 30s/单探 1s/间隔 0.75s/最终确认 2×3s/no-proxy）；`HEALTH_PROBE_POLICY_VERSION="u31-probe/2"` | 已修复；51 passed |
| U-31 红先证 | R1 独立 200 被杀（旧）→ 不杀（新）；R2 15s 红/30s 绿；R3 proxy 红/no-proxy 绿；R4 跳过体检判无效 | 4/4 实际红 |
| 共享恢复 | `ops/recover_20261116_r2/**`（stop→start→三源） | **PASS**：guard 30380 / kernel 26108 / lease ready |
| 共享三源 | lease ready actualPort 4096 kernelPid 26108 guardPid 30380；LISTEN owner 26108；`/api/health` 200；血缘 26108→30380 | 一致 |
| E3‴ | `p0/e3ppp_20261116/{REPORT.md,result.json,instrument_order.json,profile/**,dev/**,f40/**,selftest/**}` | `BLOCKED(panel_not_opened)`；profile-only `NO_OVERLAP` |
| E3‴ profile | `profile/renderer_main.cpuprofile` 6,398,931B；busy 0.2747；long-task ratio **0.1403** | 取到；未达 0.60 阈值 |
| E3‴ trace | `trace/ABSENT.md`（tracingComplete 10s 超时） | 未取到（`U-34`） |
| E3‴ 就绪 | `madoka_present=0/trigger=0/shell=0`；panel 段 3×5s TimeoutError | 假就绪（`U-33`） |
| E3‴ 自检 | `selftest/**` 15/15（含 panel heartbeat 红/绿） | PASS |
| N runner | `is/n_fix/runner_20261116/report.md` | `BLOCKED(runner_capacity)`；Rolldown off-heap |
| N runner 1 片 | native 2099.9MB；heap cap 1860.6；noDiscovery 741.9（语义破坏）；root+project 1583.2（export 缺失） | 1 片未过；未扩 10 片 |
| V2 就绪包 | `tx/geass_ready_20261116/{GEASS_READY.md,PUBLIC_SNAPSHOT.md,CONSISTENCY_RECHECK.md,FIX_REPORT_20261116.md,selfcheck_*}` | 就绪（待人类/Geass）；mismatch=0 |

### 18.15 E3⁗ / N-runner-offheap 证据（2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| E3⁗ | `p0/e3pppp_20261116/{REPORT.md,result.json,result_annotated.json,ui_mount.json,panel_dom_before_after.json,instrument_order.json,profile/**,trace/trace_absent.json,selftest/**,f40/**}` | `BLOCKED(panel_not_opened)`；boot=1/retry=0 |
| E3⁗ UI mount | `ui_mount.json`（n13:+7.49s `1/1/2`，hash `#/agents`） | 谓词生效（`U-33` 已修） |
| E3⁗ panel | `panel_dom_before_after.json`（721→721；panel_root 0→0）；`click.dispatched=false` | 未打开；**不得报定位** |
| E3⁗ profile | `profile/renderer_main.cpuprofile` 9,830,060B；busy 0.2764；ratio **0.1079** | 取到；仅 `NO_OVERLAP`（次） |
| E3⁗ trace | `trace/trace_absent.json`（20.01s 丢失） | 未取到（`U-34` 仍在） |
| E3⁗ 自检 | `selftest/**` 24/24（UI mount 真假、1+1 假就绪、panel 未开不定位、trace 10s/20s） | PASS |
| E3⁗ 器械缺陷 | `note §25.1`（`U-35`：stop 计数范围/rect 单发/错误未落盘） | 待修 |
| N runner 根因 | `is/n_fix/runner_r2_20261116/report.md`（cache sha1/configHash rm/commit vs kill/include 成本） | 已坐实（自我强化冷循环） |
| N runner 暖缓存 | `runs/prewarm_r3/**`：build case `BLOCKED`，total **2443.864MB** | 需 build-only 上限授权 |
| N runner s10 | `runs/s10_native/**`：total **1818.309MB>1800**；无 `vitest.json` | `BLOCKED(runner_capacity)`；未扩 10 片 |
| N runner 副作用 | `cache_before/after.json`（deps 目录变化、+2 `deps_temp`） | 已登记（构建缓存，非源码） |

### 18.16 E3⁵ 对照 / N prewarm 证据（2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| E3⁵ control | `p0/e3quint_control_20261116/{result.json,ui_mount.json,panel_dom_before_after.json,click.json,evaluate_samples.json,selftest/**}` | **`panel_controls=profiler`**；panel DOM 694→886；evaluate <15ms |
| E3⁵ control 自检 | `selftest/selftest.json` 14/14 | PASS（未挂载/1+1/panel 未开/3 连超时/rect 重试/合成） |
| E3⁵ instrument | `p0/e3quint_instrument_20261116/{profile/renderer_main.cpuprofile,instrument_order.json,analysis.md,selftest/**}` | `PROFILE_NO_OVERLAP`；panel 段覆盖；ratio 0.0031 |
| E3⁵ instrument 自检 | `selftest.json` 34/34 | PASS（共享 stop 计数、rect ≤3 重试、instrument 顺序门、trace 降级） |
| E3⁵ trace | `trace_absent.json` + annotation（`tracingComplete` 1.74s 到达但 dataCollected 未收集） | 未取到（D-T2，已降级 profile 段） |
| N prewarm | `is/n_fix/runner_r3_20261116/{report.md,cache/**,runs/**}` | build total 2537.8MB（4096 门）；configHash 稳定 |
| N s10 / 10 片 | 同上 `runs/` | **10/10 PASS；88/88；峰值 696.1–919.8MB**；`U-23` 已闭合 |
| N 器械 | 红先证 13/13；门限实测 build 4096 / cases 1800 | 未用 2048；未 Node 替代 |
| V2 状态 | 治理只读（`-02 awaiting_human`，`content_hash 75469517…`） | public 零写入 |

### 18.17 崩溃检讨 / E4b 安全补丁 / 恢复证据（2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| 崩溃检讨 | `ops/crash_20261116/CRASH_REVIEW.md` | **不可归因 / 当前不可判定**；事实级 D1–D7 已列 |
| 安全补丁 | `p0/e4b_safe_20261116/{runner/**,selftest/**,PATCH_DIFF.md,RESULT.md}` | 就绪；原 `e4b_repro*.py` sha 未变 |
| 补丁复核链 | `verify_20261116/**`（部分采信）→ `verify_20261116_r2/**`（非全关）→ `verify_20261116_r3/**`（**R2-1/R2-2 关闭；可采信（静态层）**） | 三轮均只读 + F40 静态 |
| 补丁自测 | `run_selftest.py` **12/12**；内嵌 `--phase selftest` **16/16**；`orphans=[]` | PASS（静态层） |
| 补丁红先证 | 旧 `len(samples)` 42s 不 stall（红）/ 状态签名 30.0s STALL（绿）；看护失效 → case-1 FAIL（红） | 非恒真 |
| 恢复（r3） | `ops/recover_20261116_r3/**` | **PASS**：4096=15880 / guard=19112 / lease ready / 三源一致 |
| 恢复副作用 | 23333 无 LISTEN；**8770 DOWN（未启动）**；起 dev=0 | 记录（`U-37`） |
| V2 | 本轮轮询治理**不可达**；最后已知 `-02 awaiting_human` | `BLOCKED(governance_unreachable)`；public 零写入 |
| 新残余 | `U-36`（E4b live 冻结）/`U-37`（桥 DOWN）/`U-38`（崩溃不可归因） | 待裁/待授权 |
| V2 G-5 | `tx/V2_LANDING_PACKAGE/{MANIFEST.json,S0601_CHECKLIST.md,LANDING_STEPS.md,VALIDATION_COMMANDS.md}`；`G5_RECHECK.json` | **PASS**（25/0；RED 17/17 / GREEN 22/22） |
| V2 validate_contract 路径 | flat/subdir/env/explicit 四例；缺文件 rc=1 | PASS（R-4 关闭） |
| V2 族 CHANGELOG | `V2_LANDING_PACKAGE/terminal/CHANGELOG.md` | 草案已补 |
| V2 pyi | `append/PYI_APPENDIX.md`（§五 D2 覆盖 §一） | 冲突关闭 |
| V2 payload | `-02` 可用（不出 `-03`）；`content_hash 75469517…` 未变 | 待人类/Geass |
| N-1800 分片 | `is/n_fix/browser_1800_20261116/{report.md,coverage_summary.json,runs/**}` | 10/10 `BLOCKED`；覆盖 0/10 |
| N-1800 峰值 | total 1820.125–2431.422MB；`rss_limit_mb=1800.0`（未用 2048） | `U-23` 仍 BLOCKED；`U-32`（1800/2048 可能均不足） |
| N-1800 自检 | limit=1→BLOCKED；1024→PASS；exit7→FAIL | 有区分力；未误记 PASS |

> 未证明项**不是失败**，但必须显式；CP6 须逐项人类裁决。

### 18.18 M2 桥闭环 / E4b 单次尝试 / V2 轮询证据（2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| 桥有界检查 | 8770 `/healthz` 200（`kernelChannel=up`、`kernel_base.health=true`、`b7.state=running` pid 26224、`persistentInconsistencies=0`）；4096 `/api/health` 200；8770 `/api/session/status` 200（`data=[]`） | **PASS**（bridge_up/kernel_ok/channel_up/status_ok） |
| 端口/残留 | 4096=15880、8770=25864 LISTEN；23333/5173/5230/9390/23390 FREE；无 dev57/electron/e4b 进程；仅 guard 19112 | **PASS**（旧叶无残留） |
| E4b 单次尝试 | `p0/e4b_safe_20261116/live_20261116/{summary.json,adapter.log,adapter_stdout.log,adapter_stderr.log,e4b_safe_live_20261116/{stdout.log,stderr.log,progress.txt}}` | **FAIL（器械 D-T2）**：run `20261116T063248Z_24224`，wall 0.528s，exit 1，**0 boot** |
| E4b 器械自检 | 5230/9390/23390 尝试前后均 FREE；`start_dev` 未 spawn（stderr 仅 traceback、无 boot 日志）；共享 4096/8770 前后 owner 不变；adapter 子进程退出 | **观测动作发生 + 无副作用**（失败归因成立） |
| E4b 根因 | `e4b_safe_runner.py:241-243` `read_json` 不宽容缺文件；`:677` 读 `dev_lock.json` 崩；`:2023` 读 `sentinel_dev.json` 崩；`:2185` 读 `cleanup.json` 崩（未落 cleanup） | **器械缺陷确证**（非产品红/绿） |
| E4b 纪律 | 未重试；未改 runner；未起 dev；未重启共享面；未跑 R14 | **合规** |
| V2 | `governance_query` = `awaiting_human`（version 2，content_hash `7546951777ca0a18d5c2992a5ced869f1673bdff34917a3897a563330e406c26`，updated_at `2026-11-16T00:04:39+08:00`，ok=true） | **awaiting_human**（治理可达） |
| public / R14 | 本轮零 public 写入；未调 Geass；R14 未跑 | **零写入 / 未跑** |
| 新残余 | `U-39`（runner 缺文件不容错）；`U-36` 仍开（live 无有效观测）；`U-37` 关闭（桥 up）；`U-38` 不变 | 显式登记，不降级 |

> 未证明项**不是失败**，但必须显式；CP6 须逐项人类裁决。

### 18.19 U-39 修复 / 独立复核 / E4b live r2 证据（2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| U-39 变更档 | `.trae/documents/20261116_模块0_U39_runner缺文件容错修复.md`（status=`已完成`；结果段已补） | 已完成 |
| U-39 pre-fix 快照 | `selftest/legacy/e4b_safe_runner_pre_u39.py`；sha256 `542c74ec…0ea8`；两案 self `sha_pinned=true` | 可复算 |
| U-39 修复点 | `read_json` 仅宽容缺文件/JSON 解析；`read_first_json_dict` 永不为 None；`_boot_evidence`/cleanup boot/`read_state`/panel/`rp` None-safe；`ensure_cleanup_json` 缺失/损坏必写 FAIL；`finally` 安全网 | 静态闭合 |
| U-39 selftest | `rev_u39_2/f40_selftest/**`（F40 PASS，wall 14.966s，`orphans=[]`）；`selftest/latest_summary.json` **14/14 PASS**；两新案 RED=`AssertionError`/observed=`CRASH`、GREEN=pass、self=true | PASS（静态层） |
| U-39 独立复核 | `ses_e1cebe3e5ffeqM3GOicjznYMJa`（两轮）：首轮 BLOCK（HARD-1/2/3+SOFT-1）→ 修复 → `PASS_WITH_RESIDUALS`；未改文件、未跑 live | 复核通过（有残余） |
| E4b r2 F40 | `live_20261116_r2/{summary.json,adapter.log,...}`：run `20261116T064858Z_12216`，case `FAIL` exit 3，wall 0.538s；`counts FAIL:1`，**STALL=0** | FAIL（器械/夹具） |
| E4b r2 runner | `run/e4b/{preflight.json,run_result.json,off/dev/seed.json,cleanup.json}`：preflight **PASS**；seed **UNDECIDABLE**；cleanup **PASS**/`cleanup_ok=true`；**0 boot** | UNDECIDABLE(seed) |
| E4b r2 seed 根因 | `seed.json` traceback `seed_sessions.py:311 do_backup` → `OperationalError: attempt to write a readonly database`；`instances/dev-57/.../agents.db-journal` 33,344B @11:29:24（崩溃残留 hot journal） | **夹具 D-T3 确证** |
| E4b r2 器械自检 | preflight 端口 FREE；seed 前后无 dev spawn；5230/9390/23390 前后 FREE；共享 4096(15880)/8770(25864) owner 不变；无 e4b/electron 进程；`cleanup.json` 落盘 | 观测动作发生 + 无残留 |
| E4b r2 副作用 | `mode=rw PRAGMA quick_check` 诊断回滚并删除 `agents.db-journal`（db mtime 14:49:53）；**未重跑** | 如实登记 |
| E4b 纪律 | 失败不重试；未启动新桥/核；只清理自起进程（本轮无）；未跑 R14 | 合规 |
| V2 | `governance_query` = `awaiting_human`（version 2，content_hash `75469517…`，ok=true） | awaiting_human |
| public / R14 | 本轮零 public 写入；未调 Geass；R14 未跑 | 零写入 / 未跑 |
| 新残余 | `U-40`（preflight 缺 DB 可写性/热日志检查）；`U-41`（`cleanup.boot_count` 在未 boot 时默认报 1，器械 D-T2，不得作 boot 证据）；`U-36` 仍开（live 无有效观测）；`U-39` 关闭；`U-37` 关闭；`U-38` 不变 | 显式登记 |

> 未证明项**不是失败**，但必须显式；CP6 须逐项人类裁决。

### 18.20 U-40/U-41 修复 / dry-run / E4b live r3 证据（2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| U-40/U-41 变更档 | `.trae/documents/20261116_模块0_U40种子库就绪门与U41_boot_count.md`（status=`已完成`） | 已完成 |
| U-40 门实现 | `hardening.seed_db_ready`：缺 DB `seed_db_absent`；hot `-journal`/`-wal` `seed_db_not_ready`；无热日志→`quick_check=ok` + `BEGIN IMMEDIATE/ROLLBACK` 写探针；preflight 在 `instance_db_exists` 后接入 | 静态闭合 |
| U-41 实现 | `hardening.resolve_boot_count`：无效/缺失→0；cleanup 写 `boot_count` + `boot_count_source` | 静态闭合 |
| 红先证 | `rev_u40u41_1/f40_selftest`：`u40_seed_db_ready` RED=legacy 无门放行 hot journal；GREEN=clean PASS / hot `hot_journal` / missing `seed_db_absent` / locked `database is locked`；`u41_boot_count` RED=legacy 默认 1；GREEN `{}`→0、None→0、2→2、`"3"`→3、True→0、-1→0 | 可反证 |
| 静态 selftest | F40 PASS（wall 16.043s，`orphans=[]`）；`latest_summary.json` **16/16 PASS**；两新案 red/green/self 全 true | PASS（静态层） |
| dry-run | `dryrun_20261116/**`：F40 run `20261116T065541Z_17836` **PASS 3/3**（wall 1.659s）；preflight `seed_db.ok=true`/`quick_check=ok`/`write_probe=begin_immediate_rollback_ok`；seed `PASS` 20 行/d4f3；cleanup `boot_count=0`/`default_0_no_boot_record` | PASS |
| live r3 | `live_20261116_r3/{summary.json,resources.json,adapter.log}`：run `20261116T065606Z_9888`；F40 **BLOCKED** exit 1 wall 5.861s；`child_rss_mb_max=1132.473 > rss_limit_mb=1024`；`blocked_reason=resource_rss_high`；未到 panel/observation | BLOCKED（装置门） |
| live r3 器械自检 | 5230/9390/23390 前后 FREE；无 node/electron/python e4b 进程；共享 4096(15880)/8770(25864) owner 不变；`sentinel_dev.json` 由 watchdog 写入；`cleanup.json` 由收尾 PASS 写入 | 观测动作发生 + 无残留 |
| live r3 收尾 | `live_20261116_r3_cleanup/**`：F40 run `20261116T065701Z_27728` PASS（1.593s）；`cleanup_ok=true`、`boot_count=1`/`repro_state`、`residual_alive=[]`；手动移除 dead-owner `dev_lock.json`（28244 dead，offset 57） | PASS（收尾） |
| STALL | 无 30s 无进展；F40 在 5.2s 资源门主动终止 | 否 |
| 重试 | **未重试** live（按人类“失败不重试”） | 合规 |
| V2 | `governance_query` = `awaiting_human`（version 2，content_hash `75469517…`，ok=true） | awaiting_human |
| public / R14 | 本轮零 public 写入；未调 Geass；未写 current-note；R14 未跑 | 零写入 / 未跑 |
| 新残余 | `U-40/U-41` 关闭；`U-42`（F40 1024 RSS 与重载 dev 树冲突；需人类批准 1536 重载例外）；`U-36` 仍开；`U-37` 关闭；`U-38` 不变 | 显式登记 |

> 未证明项**不是失败**，但必须显式；CP6 须逐项人类裁决。

### 18.21 E4b live r4（1536 专属授权）证据（2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| r4a 前置阻断 | `live_20261116_r4/**` + `repro_state_stale_r3.json`：`preflight/seed PASS`；`boot` rc=3；stdout `ARTIFACT_STATUS BLOCKED(boot_already_attempted)`；`run_result.steps` 仅 preflight/seed/boot/cleanup；0 dev | BLOCKED（前置状态 U-43） |
| r4a 处置 | 保留 r3 状态（`boot_attempted=true`/`boot_count=1`）；复位 `boot_attempted=false`/`boot_count=0`（仅本轮已授权 run 的首次 boot）；未 boot | 前置修复（非重试） |
| r4b F40 | `live_20261116_r4b/summary.json`：run `20261116T072005Z_28300`；case `BLOCKED` reason=`resource_rss_high`；exit 1；wall 6.043s；`rss_limit_mb=1536`；`approval_ref=human-20261116-f701a-e4b-1536` | BLOCKED（装置门） |
| r4b 真实 RSS | `live_20261116_r4b/e4b_safe_live_20261116_r4b/resources.json`：`child_rss_mb_max=1724.332`、`adapter_rss_mb_max=27.078`、`avail_mb_min=15222.4`；波形 13.7→291.0→1084.1→1458.3→**1724.3** | 已记录 |
| r4b 过程 | progress：preflight/seed PASS → `boot_wait` 4.0s（vite/cdp/api false）→ F40 资源门终止；**未到 panel/observation**；无 `result.json` | 未观测 |
| panel / HTTP / 静默 | panel 未开；pre-HTTP 未进入；`REQUIRED_LOG_SILENCE_S=120s` 无观测 | 当前不可判定（不得写红/绿） |
| 器械自检 | 5230/9390/23390 前后 FREE；无 node/electron/python e4b 进程；共享 4096(15880)/8770(25864) owner 不变；`sentinel_dev.json` 由 watchdog 写入 | 观测动作发生 + 无残留 |
| r4b 收尾 | `live_20261116_r4b_cleanup/**`：run `20261116T072057Z_9932` PASS（1.049s）；`cleanup_ok=true`；`boot_count=1`/`repro_state`；`residual_alive=[]`；移除 dead-owner `dev_lock.json`（27084 dead / offset 57） | PASS（收尾） |
| STALL | 无 30s 无进展；资源门在 5.74s 主动终止 | 否 |
| 重试 | **未重试** live（r4a 前置状态 → r4b 首次 boot；r4b BLOCKED 后停止） | 合规 |
| V2 | `governance_query` = `awaiting_human`（version 2，content_hash `75469517…`，ok=true）；主线程声明已批准但治理侧未落 | awaiting_human |
| public / R14 | 本轮零 public 写入；未调 Geass；未写 current-note；R14 未跑 | 零写入 / 未跑 |
| 新残余 | `U-42` 更新（真实峰值 1724.332 > 1536；需专项授权或 F40 dev-tree 采样口径修正）；`U-43` 新（cleanup 不复位 aborted run 的 `boot_attempted`）；`U-36` 仍开；`U-40/U-41` 关闭；`U-37` 关闭；`U-38` 不变 | 显式登记 |

> 未证明项**不是失败**，但必须显式；CP6 须逐项人类裁决。

### 18.22 U-43 修复 / U-42 选项包证据（2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| U-43 变更档 | `.trae/documents/20261116_模块0_U43_cleanup复位boot_attempted.md`（status=`已完成`） | 已完成 |
| U-43 实现 | `hardening.should_reset_boot_attempt(state, alive_map, ports_still_listening)`：`boot_attempted=true` ∧ 无存活 pid ∧ 无端口监听 → True；`phase_cleanup` 复位 `boot_attempted=false`/`boot_count=0` 并写 `boot_attempt_reset`/`boot_count_before_reset`/`reset_after_aborted_run` | 静态闭合 |
| U-43 红先证 | `rev_u43_2/f40_selftest`：`u43_boot_attempt_reset` RED=legacy cleanup 保持 true→AssertionError；GREEN=无存活复位 false/0、有存活 pid/监听端口保持守卫；self=true | 可反证 |
| U-43 静态 selftest | F40 PASS（wall 14.046s，`orphans=[]`）；`latest_summary.json` **17/17 PASS** | PASS（静态层） |
| U-43 端到端复位 | `rev_u43_1/cleanup_reset`：F40 run `20261116T072605Z_21960` PASS（0.543s）；`cleanup.json` `boot_attempt_reset=true`、`boot_count_before_reset=1`、`boot_count=0`、`reset_after_aborted_run`、`residual_alive=[]`；`repro_state.json` 已复位 false/0 | PASS |
| U-42 选项包 | `.trae/documents/20261116_模块0_U42_F40_RSS与dev树选项包.md`；证据：r3 `1132.473@1024`、r4b `1724.332@1536`（波形 13.7→549.9→1084.1→1458.3→1724.3 @5.74s）、adapter 27.078、avail_min 15222.4、runner dev_tree ≤2048 | 报告已出（未实施） |
| U-42 路线 | ① 人类专项更高上限（候选 2048；需覆盖 AGENTS §4.13「不得再高」；仅本批、失败不重试；panel 峰值未知）；② F40 不计 runner 自管 dev 树（保留 `dev_tree_rss_mb`/`dev_pids`，防 D7 盲区；默认 full_tree，E4b opt-in；需变更档+红先证+独立复核+AGENTS 条款） | 待人类选择 |
| 本批边界 | **不跑 E4b、不提上限、不实施 ②、不改 AGENTS、不写 public、未 spawn dev** | 合规 |
| V2 | `governance_query` = `awaiting_human`（version 2，content_hash `75469517…`，ok=true） | awaiting_human |
| public / R14 | 零 public 写入；未调 Geass；未写 current-note；R14 未跑 | 零写入 / 未跑 |
| 新残余 | `U-43` 关闭；`U-42` 仍开（选项包已出）；`U-36` 仍开；`U-39/U-40/U-41` 关闭；`U-37` 关闭；`U-38` 不变 | 显式登记 |

> 未证明项**不是失败**，但必须显式；CP6 须逐项人类裁决。

### 18.23 E4b live r5（2048 专项授权）+ V2 只读观察证据（2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| r5 F40 | `live_20261116_r5/summary.json`：run `20261116T073414Z_14584`；case `BLOCKED` reason=`resource_rss_high`；exit 1；wall 12.837s；`rss_limit_mb=2048`；`approval_ref=human-20261116-f701a-e4b-2048` | BLOCKED（装置门） |
| r5 真实 RSS | `live_20261116_r5/e4b_safe_live_20261116_r5/resources.json`：`child_rss_mb_max=2224.137`、`adapter_rss_mb_max=27.18`、`avail_mb_min=12666.5`；波形 9.6→1017.3→1808.0→1885.3→1939.1→**2224.1** | 已记录 |
| r5 过程 | progress：preflight/seed PASS → `boot_wait`（vite true @8.1s、cdp true @12.1s、api false）→ 12.5s 资源门终止；**未到 panel/observation**；无 `result.json` | 未观测 |
| panel / HTTP / 静默 | panel 未开；pre-HTTP 未进入；120s 静默窗口未进入 | 当前不可判定（不得写红/绿） |
| 器械自检 | 5230/9390/23390 前后 FREE；无 node/electron/python e4b 进程；共享 4096(15880)/8770(25864) owner 不变；`sentinel_dev.json` 由 watchdog 写入 | 观测动作发生 + 无残留 |
| r5 收尾 | `live_20261116_r5_cleanup/**`：run `20261116T073515Z_15236` PASS（3.184s）；`boot_attempt_reset=true`、`boot_count=0`/`before_reset=1`/`reset_after_aborted_run`、`residual_alive=[]`；移除 dead-owner `dev_lock.json`（15936 dead / offset 57） | PASS（收尾） |
| STALL | 无 30s 无进展；资源门在 12.49s 主动终止 | 否 |
| 重试 / 上限 | **未重试**；按人类指令**不再申请更高上限** | 合规 |
| V2 治理 | `governance_query` = `awaiting_human`（version 2，content_hash `75469517…`，ok=true） | awaiting_human |
| V2 落盘观察 | `public/schema/terminal/` **不存在**；`glob public/schema/**/terminal*` 0 命中；`public/interface_stub/U0_kernel_adapter.pyi` 存在 @2.0.0，未检出 `fetch_terminal`/terminal V2 新增 | 未落盘 |
| V2 哈希 | 文件 SHA256 **当前不可判定**（public 路径受工具保护，未绕过）；提交侧 content_hash `7546951777ca0a18d5c2992a5ced869f1673bdff34917a3897a563330e406c26` | 未计算 |
| public / R14 | 零 public 写入；未调 Geass；未写 current-note；R14 未跑 | 零写入 / 未跑 |
| 新残余 | `U-42` 更新（峰值 2224.137 > 2048；不再提上限；长期解 = F40 dev-tree 采样口径）；`U-36` 仍开；`U-43` 关闭；`U-39/U-40/U-41` 关闭；`U-37` 关闭；`U-38` 不变 | 显式登记 |

> 未证明项**不是失败**，但必须显式；CP6 须逐项人类裁决。

### 18.24 W8 组级语义层证据（V2 复核 / TX-3 / BP-2，2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| V2 10 文件 | `public/schema/terminal/` 恰 10；sha256/size 与 `V2_LANDING_PACKAGE/MANIFEST.json` 全 MATCH；`verify_package.py --landed` 12/12（执行前后） | PASS |
| V2 pyi | `U0_kernel_adapter.pyi` @2.1.0；四函数 + terminal 类型；E-9 `Required[Optional[str]]`；`on_missing` 仅 `fail_closed`；既有符号零删除 | PASS |
| V2 CHANGELOG | 根 2026-11-16 条目在案；族条目齐全；**族头部仍写“草案/未落盘 + public 零写入”** | SOFT（public 文档矛盾，未改） |
| V2 器械 | `v2_landing_check.py:60` 断言 `public/schema/terminal` 不存在 → 落盘后 G-5 复跑 24/25 FAIL；`VALIDATION_COMMANDS §6/§7` 应标“仅落盘前有效” | SOFT（器械） |
| public pycache | `public/schema/terminal/__pycache__/validate_contract.cpython-313.pyc` 存在（测试导入产生）；本批未删/未改 | 事实（需授权清理） |
| TX-3 实现 | `modules/模块0_核适配层/u0_kernel_adapter.py` 仅追加四函数 + `_tx_*`；`test_u0_terminal_adapter.py`；H1/H2/H3 修复 | 完成（未闭合） |
| TX-3 F40 | `20261116T085740Z_32664`：PASS 2/2；RED 28/28 + GREEN 31/31；`test_u0.py` 77 OK；`orphans=[]` | PASS（静态层） |
| TX-3 复核 | `ses_e1c8bf096ffe6Gxk3JeYMY3pIa` = PASS_WITH_RESIDUALS；H1/H2/H3 关闭；S1-S8 基本成立 | 复核通过（有残余） |
| TX-3 残余 | 模块i 缺 V2 字段 → compat/replay fail-closed；无原生 `/terminal`；真实 `request_termination` 仍 `TX_UNAVAILABLE`；幂等非 durable；无 live | 未闭合 |
| BP-2 实现 | `u0_http_bridge.py` 仅追加 `_BP2_NATIVE_ROUTES` + helper；`_ROUTES` 42 净零；`test_u0_bridge_terminal_routes.py` | 完成（未闭合） |
| BP-2 F40 | `20261116T102714Z_30508`：PASS 2/2；31 tests（21 GREEN + 10 RED）；`test_u0_http_bridge.py` 79 OK；`orphans=[]`；avail ≥8079.5MB | PASS（静态层） |
| BP-2 复核 | `ses_e1c2e195fffeJQAmodckbnPy4o` = PASS_WITH_RESIDUALS；H1/S1/S2/S5 关闭 | 复核通过（有残余） |
| BP-2 残余 | S1 legacy 第二源测试未真覆盖；S5 非逐条 RED；S3/S4 `UNDECIDABLE` 交 INT/通道 B；无 live；预存在 `test_u0_blackbox` 38/42 漂移（与 BP-2 无关） | 未闭合 |
| 写面 | TX-3：adapter 追加 + 新测试；BP-2：bridge 追加 + 新测试；`u0_http_bridge.py`/adapter/standalone/public/模块i 交叉零改动（mtime + sha 证据）；`_ROUTES` 净零 | 合规 |
| 组级 task_id | V2 `ses_e1caf9c3cffeDNZgJt2hxJNoTt` / TX-3 `ses_e1caf85e5ffe0O6B50YAX117i5` / TX-3-R `ses_e1c8bf096ffe6Gxk3JeYMY3pIa` / BP-2 `ses_e1c5bb5f0ffeoQH6uHVnyJfhXP` / BP-2-R `ses_e1c2e195fffeJQAmodckbnPy4o` | 已登记 |
| 边界 | M2 未写 public/current-note；未跑 live/未跑 R14；TX/BP/F701-a 均未闭合 | 合规 |

### 18.25 W9 证据（V2 残留 / TX-4A / BP-3，2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| V2 CHANGELOG | `public/schema/terminal/CHANGELOG.md` 头部「1.0.0，已落盘」；old sha `6bd73287…f757f`（3232B）→ new `3909a296…fc635`（4516B）；原条目逐字保留 | 完成（doc-only） |
| V2 pycache | `public/schema/terminal/__pycache__/validate_contract.cpython-313.pyc` 已删（16545B/`c59c787c…`）；无重现；目录恰 10 文件 | 完成 |
| V2 landed 校验 | `verify_package.py --landed` = 11/12（CHANGELOG 行预期 doc-only 偏差；其余 9 契约 + pyi 2.1.0 + 根 CHANGELOG 通过）；`validate_contract.py` 合法/空串拒/schema-dir/meta 7/7 PASS | 11/12（有解释） |
| V2 留痕 | `test_reports/f701a/tx/v2_residual_20261116/**`；`V2_LANDING_PACKAGE/POST_LANDING_CORRECTION.json`（old/new sha、pycache、回滚、11/12 解释；未改 MANIFEST 历史） | 可复算 |
| G-5 后置口径 | `v2_landing_check.py` 落盘后 `public untouched` 行 `skipped=true`/`post_landing_skip=true`/`mode=post_landing_skip`；`VALIDATION_COMMANDS §6/§7` 标注仅落盘前；F40 `20261116T112529Z_13280` PASS（25 checks/0 failed/1 skipped） | 已标（doc/test） |
| TX-4A 实现 | 模块i `terminal_txn.py:809/825/884`、`router.py:475`、`http_api.py:22/375`；adapter `request_termination:3659`；`202 TX_ACCEPTED` + txn + `state=accepted` + `terminal_ref=null`；同键 200 回放；confirmed 409 | 完成（未闭合） |
| TX-4A F40 | `20261116T110011Z_12068` PASS 4/4（RED 2/2 + GREEN 4/4；adapter 30/30+33/33；U0 77）；模块i 回归 `20261116T105812Z_28844` 345 passed；`orphans=[]` | PASS（静态层） |
| TX-4A 复核 | `ses_e1bfabcd5fferFg8BZbEvMK0qg` = PASS_WITH_RESIDUALS（HARD 0；SOFT 4）；TX-4 scope/cascade = 部分 | 复核通过（有残余） |
| BP-3 实现 | `u0_http_bridge.py` `_bp3_compat_terminal`/`_bp3_compat_idle_frame`/`_bp3_native_terminal_problem`/`_bp3_state_terminal_problem`/`_Bp3TerminalTracker`；`_ROUTES` 42 / `_BP2_NATIVE_ROUTES` 2 净零 | 完成（未闭合） |
| BP-3 F40 | `20261116T105821Z_17496` PASS 3/3（17=11G+6R；BP2 31；bridge 79）；post-TX-4A adapter 复跑 `20261116T112233Z_25260` PASS 3/3（adapter `af351b5a…`；bridge `15ea17b3…`）；`orphans=[]`；avail ≥7409.5MB | PASS（静态层） |
| BP-3 复核 | `ses_e1bfaa842ffe1U1DKpvo5Mumx8` = PASS_WITH_RESIDUALS（HARD 0；SOFT 7）；**FC-BP-3 3e 未满足**（adapter `_map_v1_event` 未映射 `session.terminal`） | 复核通过（有残余） |
| 写面 | TX-4A：模块i + adapter；BP-3：bridge + 测试；文件不相交；各自独立复核；BP-3 以最终 adapter 复跑 | 合规 |
| 残余 | V2 doc-only 11/12；TX-4 scope/cascade 部分 + SOFT；BP-3 FC 3e adapter 映射待 TX 串行；S3/S4 UNDECIDABLE；无 live | 显式登记 |
| 边界 | M2 未写 public/current-note；未跑 live/R14；TX/BP/F701-a 均未闭合 | 合规 |

### 18.26 W10 证据（adapter 映射 / BP-3 3e / TX-5·6·7 / BP-7·8，2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| TX-MAP 映射 | `u0_kernel_adapter.py` `session.terminal`→compat idle + `source_type=session.terminal` + `data.terminal`/顶层 terminal；不双发；confirmed 显式/派生；缺 V2 fail-closed；adapter `6157904b…`/188615B/19:41:09 | 完成（未闭合） |
| TX-MAP F40 | `20261116T114354Z_22428` PASS 5/5（13 tests；U0 77；TX-3 30/30+33/33；BP-2 31；bridge 79）；修复前红 `20261116T113917Z_18412` | PASS |
| TX-MAP 复核 | `ses_e1bc94027ffewDVRCV8rVeYf02` = PASS_WITH_RESIDUALS（HARD 0；标签夸大/跨项 gate） | 复核通过 |
| BP-3 3e | `u0_http_bridge.py` 识别 compat idle+原始 terminal、不双发；FC-BP-3 3e PASS；F40 `20261116T115320Z_33648` PASS 3/3（24=16G+8R；BP2 31；bridge 79）；bridge `b132b175…` | PASS |
| BP-3 3e 复核 | `ses_e1bc93272ffeSRvmTk59q1J93z` = PASS_WITH_RESIDUALS（HARD 0） | 复核通过 |
| TX-5/6/7 | `session/http_api.py:461/606` + `test_tx5_replay.py`/`test_tx6_fencing.py`/`test_tx7_consumer_contract.py`；F40 `20261116T123158Z_32780` PASS 5/5；模块i 348；跨批 `20261116T123317Z_28140` PASS 3/3 | 完成（未闭合） |
| TX-567 复核 | `ses_e1ba4dba7ffeDi1pfg7UdPnhOp` = PASS_WITH_RESIDUALS（HARD 0；TX-6 自检计数/FC-TX-7.2/TX-5 首窗/LEI/无代码级 watchdog） | 复核通过 |
| BP-7/8 | `_bp8_*` + `_Bp3TerminalTracker` 冲突分支；F40 `20261116T121525Z_24176` PASS 4/4（24=14G+10R；BP2 31；BP3 24；bridge 79）；bridge `5a30ce85…`/355911B/20:09:05 | 完成（未闭合） |
| BP-78 复核 | `ses_e1ba4c83affe4yarSPz6pwHr8a` = PASS_WITH_RESIDUALS（HARD 0；BP-8 越锚定写面/8c/8d/7b/7d；S3/S4 UNDECIDABLE） | 复核通过 |
| 跨批 | adapter `6157904b…`；bridge 3e `b132b175…` → BP-78 `5a30ce85…`；BP-78 回归在最终 bridge 覆盖 BP3 24 tests（3e 未破） | 已记录 |
| 写面 | TX：adapter/模块i/测试；BP：bridge/测试；文件不相交；无 public/dev/live/共享面重启 | 合规 |
| 残余 | TX-MAP 真实模块i 缺 V2 字段→旧行为；TX-6 自检计数；FC-TX-7.2 IS 证据；TX-5 首窗/LEI；BP-8 写面待 PL；8c/8d/7b/7d；S3/S4 UNDECIDABLE；无 live | 显式登记 |
| 边界 | M2 未写 public/current-note；未跑 live/R14；TX/BP/F701-a 均未闭合 | 合规 |

> 未证明项**不是失败**，但必须显式；CP6 须逐项人类裁决。

### 18.27 W11 证据（BP-8 写面 / TX 证据 / INT 矩阵 / 收口输入，2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| BP-8 写面裁定 | FC-BP-8 8d 强制 `BRIDGE_COMPAT_NATIVE_CONFLICT`/current_undecidable；BP-78 改 bridge `b132b175…`→`5a30ce85…`（仅 `_bp8_*`+tracker conflict；`_ROUTES` 冻结表不动）；draft BP tasks 已更新；fixed `.anchors` 待 Homura/PL；回滚锚 `b132b175…` | **追认** |
| BP-8 证据 | BP-78 复核 `ses_e1ba4c83affe4yarSPz6pwHr8a` PASS_WITH_RESIDUALS（HARD 0）；F40 `20261116T121525Z_24176` PASS 4/4（24=14G+10R；BP2 31；BP3 24；bridge 79）；消融证明 conflict helper 承重 | 证据成立 |
| TX-6 计数 | `test_tx6_fencing.py:230/553`：`split_threads_observed=16`（8 old + 8 new；old_failed=8/new_success=8/thread_errors=0/recovered=16）；RED 旧 8 → AssertionError；GREEN 16 | 已校准 |
| FC-TX-7.2 | `tx567_evidence_20261116/FC-TX-7.2_UNDECIDABLE.json`：IS 渲染层不在 TX 写面、无 live/通道 B；adapter/module-i 契约不冒充 IS；TX-7.1/7.3 已证明 | **UNDECIDABLE** |
| TX-5 边界 | gap 仅首窗（中途空洞未标）；LEI 扫描 5000 上限；SSE 为 StubService/http_api 层；`_assert_replay_window` 状态投影副作用未证明 | 已登记 |
| 代码级 watchdog | TX5/TX6/TX7/U0 四脚本 `HARD_DEADLINE_S=110.0` + `threading.Timer` + `os._exit`；`code_wall.armed=true` | 已加 |
| TX-567-EVIDENCE F40 | `20261116T130439Z_18680` PASS 5/5（67.087s；TX5 8/9、TX6 8/6、TX7 7/5、U0 7/5；回归 348） | PASS（测试层） |
| INT 矩阵 | `test_reports/f701a/integration/int_w11_20261116/{INT_MATRIX.md,int_matrix.json,INT_CLOSEOUT_INPUTS.md}`：25 行 **14 PASS / 3 BLOCKED / 8 UNDECIDABLE**；adapter `6157904b…`、bridge `5a30ce85…` | 静态矩阵 |
| S3 | `observed_at_ms` 为桥响应时刻、`stale` 恒 false、无缓存年龄；coalescer TTL 未独立采样 | **UNDECIDABLE**（通道 B） |
| S4 | 真实核 terminal 在 `/session/status` 的 `type` 未观测；`type != idle` 被 `/active` 忠实投影；terminal 可能残留 active | **UNDECIDABLE**（通道 B） |
| INT 静态缺口 | ① `TerminalView` 无产品消费者（`applyTerminalView` 仅测试；cherry `terminalFacts` 属 f39）；② `/api/session/{id}/state` 无产品调用点；③ `/api/session/active` 无产品调用点（旧门控仍走 `/status`） | **BLOCKED** |
| 收口判定 | F701-a **不可进入已闭合收口**，只能收口输入准备；FC0–FC5 未全过、INT FC5 未满足、R14 未跑、E4b/P0 未排；CP4/CP5/CP6 未达 | 未闭合 |
| 边界 | M2 未写 public/current-note；未跑 live/R14；E4b/MB/IS live 冻结；TX/BP/INT/F701-a 均未闭合 | 合规 |

### 18.28 W12 证据（INT demand-first / BP-8 固定锚点 / V2 收口输入，2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| INT TerminalView | `applyTerminalView` 非测试调用 0 / 测试 8；未从 barrel 导出；`ClusterTreeCanvas.terminalFacts` 生产链未传 prop；cherry `ClusterTreeTrigger` 未传 | **UNCLOSED(demand_first_no_consumer)** |
| INT `/state` | 生产端仅桥 `u0_http_bridge.py:4042/5023`；cherry/模块1..15 非测试 0；`wire/u0_client.py:189` 为 wire harness | **UNCLOSED** |
| INT `/active` | 生产端仅桥 `:4043/5061`；产品调用 0；旧门控仍走 `/status` | **UNCLOSED** |
| f39 terminalFacts | `cancelled|failed`/`endedAt`，缺 status/confirmed/integrity/source/terminal_id；不等价 V2 TerminalView | 不得冒充 |
| INT W12 矩阵 | `test_reports/f701a/integration/int_w12_20261116/{int_matrix_w12.json,INT_W12_DEMAND_FIRST.md,INT_W12_CLOSEOUT_INPUTS.md}`；新增 0 PASS；S3/S4 保持 UNDECIDABLE | INT 不可收口 |
| BP-8 固定锚点 | Homura `ses_e1b84523bffeipeJQgUBKHuNap`：fixed BP tasks:143 = W11 裁定；sha `47af…`→`e1d6…`；FIXED gen2；17/17 一致；证据 `review/bp8_anchor_sync_20261116/**` | 已同步 |
| BP-8 回滚 | `review/bp8_anchor_sync_20261116/before/**`（tasks `47af…` / FIXED gen1 `4a46…`）；bridge 回滚锚 `b132b175…` | 可回滚 |
| V2 收口输入 | 人类接受 `--landed` 11/12 doc-only + G-5 后置 skip；回滚 `CHANGELOG.md` 至 `6bd73287…`（3232B）/ `POST_LANDING_CORRECTION.json`；M2 未写 public | 1 行待人类裁定 |
| 残余分类 | TX-4/TX-6/BP-8 8c/8d/7b/7d 静态可补；TX-5 部分/通道 B；TX-7.2/S3/S4/E4b/P0/R14 需人类/通道 B；INT 三链 demand-first BLOCKED | 显式登记 |
| 收口判定 | F701-a 不可进入已闭合收口，只能收口输入准备；FC0–FC5 未全过、INT FC5 未满足、R14 未跑、E4b/P0 未排；CP4/CP5/CP6 未达 | 未闭合 |
| 边界 | M2 未写 public/current-note；未跑 live/R14；E4b/MB/IS live 冻结；TX/BP/INT/F701-a 均未闭合 | 合规 |

### 18.29 W13 证据（V2 12/12 / INT host 三链 / S3·S4 解释，2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| V2 landed 12/12 | `test_reports/f701a/tx/v2_fix_12of12_20261116/landed_verify_after_manifest_update.json`：`{"mode":"landed","total":12,"failed":0,"verdict":"PASS"}`；F40 case PASS | **12/12** |
| V2 package 14/14 | `v2_package_14of14` F40 PASS；`total=14,failed=0` | **14/14** |
| V2 G-5 post skip | `v2_g5_post_landing_skip` PASS；`post_landing_skip=true`/`mode=post_landing_skip`；不得以 25/25 判绿 | 已标 |
| V2 contract | `v2_contract_redgreen_r2` PASS（RED 17/17 + GREEN 22/22） | PASS |
| V2 MANIFEST | `V2_LANDING_PACKAGE/MANIFEST.json` CHANGELOG sha `3909a296…`/4516、previous `6bd73287…`/3232；`POST_LANDING_CORRECTION.json` `manifest_update/current`；public 未改 | 已修 |
| INT-EXPORT | `src/domain/index.ts`/`src/index.ts` 导出 `applyTerminalView` + 四类型 + `applyTerminalViewToFact`；helper `terminalViewFact.ts:95`；目标 11/11 + domain 262 + tsc PASS | 完成（未闭合） |
| INT-HOST `/state` | `EurekaAgentService.ts:4467` + parser `:4362` + typed error `:4326`；5s timeout；非 2xx/畸形 fail-closed | 已接 |
| INT-HOST `/active` | `EurekaAgentService.ts:4479` + parser `:4399`；`{session_ids,observed_at_ms,source}` 校验 | 已接 |
| INT-HOST TerminalView | `useClusterTerminalFacts.ts:4` import + `:208-289` 轮询/接受门 + `:263` 调用 + `:388-395` V2 覆盖 f39 | 已接 |
| INT-HOST IPC/preload | `sessionStreamIpc.ts:75-76/667/679/440`；`preload/index.ts:833/842` | 已接 |
| INT-HOST 测试 | 红 `host/red_impl_missing_v2` 15/15 failed；绿 `host/green_main` 15/15 PASS；hook 14/14；tsgo node/web PASS；`ClusterTreeTrigger.test.tsx` BLOCKED(resource 1680MB>1536) | 红先证/绿成立 |
| INT-HOST 残余 | id 空间错配（核 `ses_*` vs cherry childSessionId）→ 同 id 覆盖 UNDECIDABLE；`/active` terminal 消失时序通道 B；completed 不产 fact；未跑 live；GN-004 `execution_failed` | 未闭合 |
| S3/S4 解释 | `int_w12_20261116/INT_W12_CLOSEOUT_INPUTS.md §四·补`：通道 B 定义、S3/S4 不可静态补、前置；维持 UNDECIDABLE | 已解释 |
| 收口判定 | F701-a 不可进入已闭合收口，只能收口输入准备；V2 12/12 已修但 INT id 映射未闭环；R14/E4b/P0 未达 | 未闭合 |
| 边界 | M2 未写 public/current-note；未跑 live/R14；E4b/MB/IS live 冻结；TX/BP/INT/F701-a 均未闭合 | 合规 |

### 18.30 W14 证据（INT id 映射 / completed / TX·BP 静态残余 / INT 矩阵，2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| INT id 映射源 | `EurekaAgentService.ts:3328 resolveParentRelay`（`sessions ∪ childRelays ∪ kernelToCherry`）；`getRelay:3185` 只查父表不采用；子会话登记 `:3340-3353`；生产调用 `:2019/:3567/:8619` | 静态已接 |
| INT `/state` 附加 | `EurekaAgentService.ts:4483 cherry_session_id = resolveParentRelay(...)?.cherryId ?? null`；`KernelSessionStateView:4345-4350`；IPC `:673`/preload `:833` 透传 | 静态已接 |
| INT hook key | `useClusterTerminalFacts.ts:98 pickV2FactKey`（只认非空 cherry id）；`:299-303` 未映射不合并；`:313` cherry key；诊断 `:107-125` | 静态已接 |
| INT SOFT-1 修复 | `useClusterTerminalFacts.ts:139 mergeV2Facts`；`:333` 函数式合并；duplicate/离开 active/无 terminal 保留旧 fact；updates 空返回 prev；root reset 保持 | 已修（测试层） |
| INT 测试 | 红 main 4 failed/2 passed；绿 `20261116T140522Z_20984` 6/6；hook key 红 4/4→绿 4/4；W13 回归 `140641Z_21208` 15/15；W14 回归 `143108Z_16804` 6/6；hook r7 `143054Z_28548` 14/14；tsgo PASS；G7 PASS（E1 jsdom D-T2） | 红先证/绿成立 |
| INT F40 资源墙 | hook key F40 `BLOCKED(resource_rss_high)` child 1798.191MB >1536；不盖 F40 PASS；二级墙 100s 绿 | BLOCKED（装置） |
| INT 独立复核 | `ses_e1b4753f3ffeDuznuSjwna0C32`：**PASS_WITH_RESIDUALS**；SOFT-1 关闭；SOFT-R1（符号缺失型红，非旧行为消融）；INFO：v2Facts 无上限、reducer 依赖 callsite、tsgo 无持久日志、审批 ref 未落 | 复核通过（有残余） |
| completed fact | `terminalViewFact.ts:110-127` completed/null → `fact_withheld:reason:completed`/null；snapshot 不推进；G7 `terminalViewFact.test.ts:217-228` | fail-closed（owner 未定） |
| TX-4 静态 | `terminal_txn.py:1169/1068/1107/1256/1289/1298/1318`；RED 10/10 + GREEN 7/7、器械 4/4；路由 `router.py:528-541` 400 `TX_INVALID_SCOPE`，`transaction_id=None`，不调 store | 纯函数 PASS / 路由 UNCLOSED(static_wiring) |
| TX-6 commit | `test_tx6_fencing.py:415-462` 旧 token → `TX_FENCED`/terminal 0；16 并发 split-brain=false/terminal 1；F40 `20261116T141341Z_29108` PASS 3/3；模块i 350 | PASS（静态） |
| TX 残余 | 路由/级联执行未接线；越界并发 commit 偶发 typed error（`RESIDUAL_UNCLOSED(concurrent_commit_race_out_of_contract)`）；split-brain 不变量仍成立 | 未闭合（非门禁） |
| BP-8 8c | `u0_http_bridge.py:3009/3015/3019/3036/3065` cached_at_ms 写入时刻；TTL 只读；时钟回退 invalid；有界审计；tests `:886/933/952` | PASS（静态） |
| BP-8 8d | `:3783/3796/3876/3892/3923/3986/4021` `first_raw/current_raw + winner/winner_source/winner_side/resolution + current_undecidable`；tests `:1042/1079/1099/1110` | PASS（静态） |
| BP-8 7b/7d | 7b ended 全文/legacy 五键；7d native 无 `model` 源；spec/adapter 口径差异登记 | PARTIAL_UNDECIDABLE |
| BP F40 / 写面 | `20261116T141004Z_34644` PASS 4/4（35=21G+14R/31/24/79）；bridge `5a30ce85…`→`ddea35e4…`（362086B）；adapter `6157904b…` 未改；`_ROUTES` 42 / `_BP2_NATIVE_ROUTES` 2 | PASS（测试层） |
| INT 矩阵 W14 | `test_reports/f701a/integration/int_w14_20261116/int_matrix_w14.json`：TerminalView//state//active = PASS_STATIC_HOST_WIRING；completed=UNCLOSED(owner)；S3/S4=UNDECIDABLE；TX4=UNCLOSED；TX6=PASS_STATIC_COMMIT；BP8 8c/8d=PASS_STATIC；7b/7d=PARTIAL_UNDECIDABLE | INT 不可收口 |
| 收口判定 | F701-a 不可进入已闭合收口，只能收口输入准备；INT id 映射静态已接但 live/未映射/run 维度未闭环；R14/E4b/P0 未达 | 未闭合 |
| 边界 | M2 未写 public/current-note；未跑 live/R14；E4b/MB/IS live 冻结；TX/BP/INT/F701-a 均未闭合 | 合规 |

### 18.31 W15 证据（TX-4 受理面 / INT run gate / completed owner / TX·BP 残余，2026-11-16）

| 项 | 证据 | 三值 |
|---|---|---|
| TX-4 变更档 | `.trae/documents/20261116_模块i_TX4_scope_cascade接线.md`（status=`已完成`；S1/S2/S3/F1/F2/F4 记录） | 已完成 |
| TX-4 router | `session/router.py:222` 有界翻页（≤50 页）；`:640 find_existing` 先回放后发现；`:662` 新 subtree/set 强制 strict；`:687` store.request(tree)；`:711` 回放不刷 meta txn（N4） | WIRED(受理面) |
| TX-4 store | `event/terminal_txn.py:919 find_existing`；`:967 BEGIN IMMEDIATE`；`:975` mismatch；`:987` 仅新事务 resolve；`:1012` 落 `resolved_targets_json/scope_digest/tree_version`；旧 node 行兼容 | WIRED(受理面) |
| TX-4 adapter | `u0_kernel_adapter.py:3900` 去 node-only；`:3989 state` 必须显式 `accepted`；`:3999-4022 resolved_targets` 校验；durable 四校验未放松 | WIRED(受理面) |
| TX-4 红/绿 | wire 红 `20261116T153235Z_14864` FAIL 13/15 → 绿 `20261116T153848Z_33116` PASS 15/15；adapter `20261116T153850Z_23256` RED 30/30 + GREEN 33/33；module i `20261116T153849Z_30380` 351 passed；u0 `20261116T153851Z_28608` 77+14；terminal `20261116T153853Z_26872` 14；orphans=[] | PASS（测试层） |
| TX-4 shas | router `1ec6cdbc…` / terminal_txn `4eb8f8c6…` / adapter `3515f59f…`；public 未改 | 可复算 |
| TX-4 复核 | `ses_e1b1ac481ffeVoGKopE1jipdua`：**PASS_WITH_RESIDUALS**；S1/S2/S3/F1/F2/F4 关闭；N1 发现总预算下批；N2–N9 INFO | 复核通过（有残余） |
| TX-4 残余 | 实际子会话终止执行（`session.terminal`/子 state）未接；`children_first` 运行时/父确认屏障、迟到子继承、`expected_*`、`actor_scope`、`tree_version` 进程内、N1 均未接线 | 未闭合（非受理面） |
| INT run gate 设计 | `int_w15_20261116/INT_V2_RUN_GATE_DESIGN.md`：D1 fact 无 run（`useClusterTerminalFacts.ts:87-88`）/ D2 裸合并绕过 f39（`:453-456`）；推荐两阶段门 + 极性 A + 同轮复确认；五态/P1–P12 | DESIGN_ONLY |
| INT run gate 未定 | V2 `run_id`/`run_started_at` 缺失（s0601）、fencing_token 非 run 键、seq 跨 run、tolMs 标定、S4、重叠 run 时间门 | UNDECIDABLE |
| completed owner | `INT_COMPLETED_OWNER_DECISION.md`：A 映射完成（扩值域/文案/6 消费面/双源风险）；B 继续 withheld（默认，零风险）；决策链 INT→产品→UI→人类 [V] | UNCLOSED(owner) |
| TX-6 残余 | A old-token failed state PASS_STATIC（failed/lease_lost/TX_FENCED/finished_at/terminal 0/recover 0/回放保持；F40 `20261116T144630Z_34912` 1/1）；B 越界并发 commit PARTIAL（串行 0/16、8 线程 1/16 `TX_INVALID_TRANSITION`、split-brain 0）；需产品互斥 | A PASS_STATIC / B PARTIAL |
| BP 7b | spec §3.3.1 ended 不带全文 vs adapter `:2155-2156` 带 text；Cherry `mapTextEnd` 不读 event.text；消费兼容、契约不一致；A 契约修正/B adapter 改/C bridge 剥离 | PARTIAL_UNDECIDABLE |
| BP 7d | native `model` 有源（`readmodel/query.py:212,223`、`projector.py:1119`、`test_readmodel.py:796`）；bridge `_bp2_compat_messages_with_seq:3300-3341` 未补 model；最小 patch `:3332` 后 `raw["data"]["model"]`；需授权+红先证 | STATIC_CLOSABLE_NOT_APPLIED |
| INT 矩阵 W15 | `test_reports/f701a/integration/int_w15_20261116/int_matrix_w15.json`：TX4=WIRED(受理面)；run gate=DESIGN_ONLY；completed=UNCLOSED(owner, 默认 B)；TX6 A PASS/B PARTIAL；BP7b PARTIAL/7d 未 application；S3/S4 UNDECIDABLE | INT 不可收口 |
| 收口判定 | F701-a 不可进入已闭合收口，只能收口输入准备；TX-4 仅受理面；INT live/run 字段/owner 未闭环；R14/E4b/P0 未达 | 未闭合 |
| 边界 | M2 未写 public/current-note；未跑 live/R14；E4b/MB/IS live 冻结；TX/BP/INT/F701-a 均未闭合 | 合规 |

### 18.32 W16 证据（TX-4 实际终止执行 / BP-8 7d / INT 输入，2026-11-17）

| 项 | 证据 | 三值 |
|---|---|---|
| TX-4 变更档 | `.trae/documents/20261116_模块i_TX4_actual_termination.md`（status=`已完成`；R1/R2/R3） | 已完成 |
| TX-4 执行器 | `event/terminal_txn_exec.py`：claim/recover/run_once/order/report；daemon 单 worker；`recover_open` accepted/terminal_pending → failed(execution_lost) | WIRED(execution_slice_1) |
| TX-4 实际终止 | node/subtree/set `/interrupt` + terminal 验证；children_first depth desc；父失败 `failed(cascade_child_failed)`；迟到 inherit/block；expected/actor；terminal 唯一 executor 写 | 已接（static/离线） |
| TX-4 契约校验 | `execution.py:71` override 仅 `interrupted|failed`；`:74 _assert_terminal_contract`；`completed` 400；failed 须目录合法码；非 failed 不得带码 | 已收紧 |
| TX-4 回放 | `router.py:899` 回放真实 state + cause；adapter failed/aborted→`TX_UNAVAILABLE`、confirmed→conflict、terminal_pending 不误拒 | 已修 |
| TX-4 红/绿 | RED `155609Z_10028` 0/11、`160621Z_14272` 2 failed、`162328Z_13000` completed 202、`162319Z_8056` 11/16、`163829Z_27156/24340`；GREEN `160744Z_9984` 11/11、`162524Z_34628` 16/16、`163853Z_29248` 17/17、adapter `164050Z_17372` 31/31+34/34 | 红先证/绿成立 |
| TX-4 回归 | module i `163900Z_23488` **355 passed**；u0 `163901Z_24632` 77+14；orphans=[]；无 live | PASS（测试层） |
| TX-4 复核 | `ses_e1adfbae9ffedcLf5i1adMLB3F`：**PASS_WITH_RESIDUALS**；HARD-1/2(external)/3 + SOFT-1/2/3 + R3-1 关闭 | 复核通过（有残余） |
| TX-4 残余 | HARD-2 内部 `model_*`/`TOOL_ROUND_LIMIT` 命名空间可写 schema 非法终端（s0601/owner）；HARD-1 无 shard IPC 鉴权；HARD-3/R3-2 单所有者 control DB；父 terminal 后迟到子仅报告；N1；无 live/通道 B | 未闭合 |
| TX-4 shas | router `367bad5f…`、execution `7b1f9f5b…`、terminal_txn `e914f45e…`、terminal_txn_exec `cccc95aa…`、adapter `f55a2784…`；public 未改 | 可复算 |
| BP-8 7d | `u0_http_bridge.py:3333-3344` 只读 `raw["data"]["model"]`；str→`{"id":model}`、dict 原样、缺失/空/非 str|dict 不写；红 `155453Z_14556` FAIL → 绿 `155508Z_18872` PASS（25/18）；合并 `155641Z_5840` 5/5；bridge `5EDF4381…` 362888B；routes 42/2 | PASS_OFFLINE |
| BP-8 7d 复核 | `ses_e1adfb02affet3WvpahLxqgWU0`：**PASS_WITH_RESIDUALS**；离线可整合；真实核/Cherry `model.id` 端到端 = INT/通道 B | 复核通过（有残余） |
| INT 人类批准 | `int_w16_20261116/{INT_W16_HUMAN_APPROVAL_INPUT.md,INT_W16_APPROVAL_MATRIX.json}`：6 项 awaiting_human；I-1 1C `run_start_seq`（不批 1D）；I-2 D2 覆盖点；I-3 B；I-4 A′；I-5 UNDECIDABLE | AWAITING_HUMAN |
| INT 无 s0601 子集 | P3/P5/P6/P8/P12 可无契约闭合；P1/P10/P11 与迟到旧 fact 需契约字段；fencing_token 非 run 键 | 显式边界 |
| INT 矩阵 W16 | `test_reports/f701a/integration/int_w16_20261116/int_matrix_w16.json`：TX4 WIRED(execution_slice_1)；BP7D PASS_OFFLINE；INT AWAITING_HUMAN；completed 默认 B；S3/S4 UNDECIDABLE | INT 不可收口 |
| 收口判定 | F701-a 不可进入已闭合收口，只能收口输入准备；TX-4 execution slice 1 已接但 HARD-2/IPC/单所有者/late/live 未闭环；INT 待批准；R14/E4b/P0 未达 | 未闭合 |
| 边界 | M2 未写 public/current-note；未跑 live/R14；E4b/MB/IS live 冻结；TX/BP/INT/F701-a 均未闭合 | 合规 |

### 18.33 W17 证据（s0601 1C / INT A′ / BP-RUNSEQ / I-3 B，2026-11-17）

| 项 | 证据 | 三值 |
|---|---|---|
| s0601 授权/包 | 人类 W17 I-1=1C；包 `test_reports/f701a/s0601_w17_run_start_seq/**`；Geass `ses_e195a38d5ffe0aWOb15EtIcPxI` | 已批准 |
| s0601 契约 | `terminal_view`/`session_state_view` 1.1.0；optional `run_start_seq` integer|null min 0；`$ref` 1.1.0；required/additionalProperties 未变；sha `c5814e07…`/`6d8fec74…` | LANDED |
| s0601 红/绿 | pre RED（additionalProperties 拒）/ post GREEN 10/10；boundary 18/18；旧样例 11/11 + 反例 52/52；两份 CHANGELOG append | PASS（契约） |
| s0601 复核 | `ses_e1945568dffeap7YZlUh8z3Z3X` = **PASS_WITH_RESIDUALS**；`__pycache__/validate_contract.cpython-313.pyc` 越界；族 header 1.0.0 滞后 | 复核通过（有残余） |
| INT 门实现 | 模块12 `runGate.ts` `decideV2FactRunGate`；`terminalViewFact.ts` seq/run_start_seq；cherry `useClusterTerminalFacts.ts` 门控 + `readRunStartSeq`（key 存在即以其为准，显式 null→unknown）；completed B | IMPLEMENTED_STATIC |
| INT 红先证 | domain P3 `234927Z_23908`；host P3 `235353Z_5724`；RG-NULL/P5/P8/P12 `234934Z_13576`；RG-COMPLETED-B `234940Z_6160`；host P5/P8/P12 `235402Z_21256`；H17-RUNSEQ-NULL `235411Z_33824`；soft5 env 入 cmd.json | 红成立 |
| INT 绿/回归 | domain `20261117T000606Z_23080` 17/17；host `000614Z_34172` 13/13；module12 11/11、v2key 11/11、f39 31/31；tsc/tsgo PASS | PASS（测试层） |
| INT 复核 | `ses_e19456418ffeOgUS4m0HBScAmf` = **PASS_WITH_RESIDUALS**；SOFT-1/2/3/4/5 关闭 | 复核通过（有残余） |
| INT 残余 | 生产端仅桥侧；A′ 重叠 run/迟到旧 fact；`mergeV2Facts` 迟到旧 fact 覆盖；shared 不订阅 f39；V2 runId 门休眠；`v2Facts` 无上限；无 live | 未闭合 |
| BP-RUNSEQ 实现 | `u0_http_bridge.py:4065` 有界 map；`:4561-4568` prompt 前捕获；`:5270-5283` `/state`+terminal additive；null=unknown | BRIDGE_ONLY |
| BP-RUNSEQ 测试 | RED 缺字段/helper；GREEN `20261116T234420Z_19168` 1/1；回归 3/3+3/3；bridge `26b22bff…`；routes 42/2 | PASS（测试层） |
| BP-RUNSEQ 复核 | `ses_e1935b9c7ffeieMxCDdZ1s0Xsg` = **PASS_WITH_RESIDUALS**；SOFT-1 = W18 人类已接受（prompt 失败保留旧起点，无新 run）；SOFT-2 文档方向已更正 | 复核通过（有残余） |
| BP-RUNSEQ 残余 | 无历史/桥重启 null；直连模块i `/state` 未填充；compat `last_event_seq` 缺 seq 填 0；capture→send 窗口；并发 prompt 非原子；无 live | 未闭合 |
| I-3 B | completed 仍 `fact_withheld`；锁定用例/注释；未改 UI | 已锁定 |
| 变更档 | `.trae/documents/20261117_模块12_INT_run_gate_A_prime.md` / `20261117_模块0_F701a_W17_s0601_run_start_seq.md` / `20261117_模块0_F701a_W17_run_start_seq桥侧填充.md` | 已完成 |
| INT 矩阵 W17 | `test_reports/f701a/integration/int_w17_20261116/int_matrix_w17.json`：s0601 LANDED；INT IMPLEMENTED_STATIC；BP-RUNSEQ BRIDGE_ONLY；completed B；INT/F701-a 不闭合 | INT 不可收口 |
| 收口判定 | F701-a 不可进入已闭合收口；s0601 1.1.0 已落盘但 `__pycache__`/header 待人类；INT 门静态 + 桥填充，生产 P3/live 未闭环；R14/E4b/P0 未达 | 未闭合 |
| 边界 | M2 未直接写 public/current-note；public 仅 Geass s0601；未跑 live/R14；E4b/MB/IS live 冻结；TX/BP/INT/F701-a 均未闭合 | 合规 |

### 18.34 W18 证据（SOFT-1 接受 / public 收尾复核 / F701-a 残余台账，2026-11-17）

| 项 | 证据 | 三值 |
|---|---|---|
| SOFT-1 | 人类 W18 接受 prompt 失败保留上一 run 起点（无新 run）；已同步矩阵/note/checklist/BP README/变更档 | 已接受 |
| public pycache | `public/schema/terminal/__pycache__` 不存在；`interface_stub/__pycache__` 保留（历史件）；Geass 自述 PASS 但实际未执行；并发写者 08:20:05 | 状态已验证 / 来源未归因 |
| public header | 族 CHANGELOG `:1` = `1.1.0，已落盘（2026-11-17）`；sha `15EEB5A4…`/6669B；单点回退可恢复 `65D9DB43…`/6653B | 状态已验证 / 来源未归因 |
| validate / landed | `validate_contract.py` 5/5 expected；`verify_package.py --landed` FAIL 3/12：2 schema + CHANGELOG；其余 9 match；未改 MANIFEST | 预期 drift（3） |
| cleanup review | `ses_e19189000ffe6FQbxi8x2bVdp0` = **PASS_WITH_RESIDUALS**；pre_state 采集于改后（pre==post）；无治理事务；C6 open | 复核通过（有残余） |
| residual ledger | `closeout/w18_residual_ledger/{F701A_RESIDUAL_LEDGER.md,json}`：50 项；静态 8/通道 B 11/人类 14/残余 14/不可判定 3；阻断 24 | 只读台账 |
| closeout 判定 | **仍不可进入 closeout 输入**；最大阻断 R14 未跑；次 E4b/U-42/P0/IS/S3S4/INT live | 未闭合 |
| 台账 | Geass cleanup `ses_e1920fea0ffetovD4sXoMbo02H`；ledger `ses_e1920e976ffemu96Yj1ZzlZM94`；review `ses_e19189000ffe6FQbxi8x2bVdp0` | 已登记 |
| 边界 | M2 未写 public/current-note；未跑 live/R14；E4b/MB/IS live 冻结；F701-a 不可闭合 | 合规 |

### 18.35 W19 证据（V2 MANIFEST 1.1.0 / V2 收口 / F701-a 残余，2026-11-17）

| 项 | 证据 | 三值 |
|---|---|---|
| MANIFEST 1.1.0 | `V2_LANDING_PACKAGE/MANIFEST.json`：terminal `c5814e07…`/17721、state `6d8fec74…`/9254、CHANGELOG `15EEB5A4…`/6669；`previous_*` + `history_1_0_0/terminal/**`；`POST_LANDING_CORRECTION` 1.1.0 supersede | 已修正（测试产物） |
| MANIFEST 复核 | `ses_e19078eeeffegeGWdaqgFhN8rl` = **PASS_WITH_RESIDUALS**；三条目/public 一致；CHANGELOG `previous_*` 修正为 `3909a296…`/4516；original `6bd73287…`/3232 仅记录不保留；W19 直跑非 F40 已重算补强 | 复核通过（有残余） |
| landed | `w19_manifest_1_1_0/landed.json`：`{mode:landed,total:12,failed:0,verdict:PASS}` | 12/12 PASS |
| package | `package.json`：14/14 PASS | PASS |
| G5 / contract | `g5_recheck.json` 25/25 PASS；`contract_post_landing_skip.json` PASS/post_landing_skip=true；`contract_redgreen.json` RED 17/17 + GREEN 22/22 | PASS |
| public | W19 未写 public；public 1.1.0 现状不变；`interface_stub/__pycache__` 9 pyc 保留 | 未改 / 保留 |
| W18 provenance | 人类确认 08:20:05 写者 = 隔壁线程/本人；C6 closed_w19；不再称 Geass 执行 | 已确认 |
| F701-a 残余 | ledger 更新 V2-02/V2-04/V2-05 + W19；50 项、24 阻断；仍 **STILL_NOT_ELIGIBLE**；最大 R14 | 仍不可 closeout 输入 |
| 收口判定 | F701-a 不可闭合；V2 12/12 不等于 F701-a 闭合；R14/E4b/P0/IS/S3S4/INT live 未达 | 未闭合 |
| 边界 | M2 未写 public/current-note；未跑 live/R14；E4b/MB/IS live 冻结 | 合规 |

### 18.36 W20 证据（R14 报告设计 / R14 运行 / IS 静态，2026-11-17）

| 项 | 证据 | 三值 |
|---|---|---|
| R14 报告设计 | `test_reports/f34/r14/report_design/R14_REPORT_SPEC.md`：M1–M7 + S1–S8；口径/R14-A/B/C/D 增量/13 反模式 | 设计完成 |
| R14 运行契约 | `test_reports/f34/r14/R14_RUN_SPEC.md`：基线 R13.5c；offset 60；21 样本；A/B/C/D 四值 | 已冻结 |
| R14 运行 | F40 smoke `BLOCKED(resource_avail_low 6067.3<6144)`；0/21；A/B BLOCKED、C/D UNDECIDABLE；`R14_REPORT.html`/`REPORT.md` 已出；未重试 | BLOCKED |
| R14 环境/清理 | offset 60（5233/9393/23393）；dev-60 READY；共享 8770→23336 只读；未触 8688/34464/23333/28548；offset 60 RELEASED；cleanup PASS | 合规 |
| IS 静态 | `closeout/w20_is_static/IS_STATIC_MATRIX.{md,json}`：51 项；28 已闭合/14 可闭合/4 通道B/3 人类/0 UNDECIDABLE/2 BLOCKED；IS-1/3/4 已闭合、IS-2/5/7 可闭合、IS-6 BLOCKED | 静态评估完成 |
| W20 复核 | `ses_e18c51393ffeZgpo7AQ0a405t9` = **PASS_WITH_RESIDUALS**；SOFT-1 ledger（已修）、SOFT-2 CDP（已补）、SOFT-5 写面待确认 | 复核通过（有残余） |
| IS 阻断 | IS-02 被取代/移除；IS-01 拆为静态已闭合 + P0/live blocked；IS-6 零样本、IS-5 producer、IS-7 未全覆仍阻断 | 不能整体移除 |
| closeout | R14 BLOCKED + E4b/P0 + IS-6/5/7；ledger W20 重映射 52 项/25 阻断；**仍 STILL_NOT_ELIGIBLE**；F701-a 不可闭合 | 未闭合 |
| 台账 | R14 design `ses_e18f6b05effe8tjmrRqBx4WFMO`；R14 run `ses_e18e16724ffevKQw8hhQXKZJiY`；IS static `ses_e18f6a2e9ffeRSpT0VlhZEffqm` | 已登记 |
| 边界 | M2 未写 public/current-note；未跑通道 B；R14 未成功；E4b/MB/IS live 冻结 | 合规 |
| 治理写面 | W20 `.eureka/specs/F701-a/**` 追加按任务指令；若按 §4.1.1 具名写者 f25，需 owner 确认/例外登记 | 待确认 |

### 18.37 W21 证据（R14 重跑 / C·D / HTML，2026-11-17）

| 项 | 证据 | 三值 |
|---|---|---|
| 前置门 | avail 10427≥8192；offset 60 ports FREE；CDP /json/version 200；store/api ready；kernel session list 200；运行 min 7556>6144 | PASS |
| 样本 | 21 attempted / **20 observed**；case13 TIMEOUT(sample_wall_55s, inject_ok=null)；仅 single n=20 | 观察值 |
| spec 合规 | **no_retry_violated=true**：最早 batch3 BLOCKED，valid_before=4（case 级 6）；20 标 `OBSERVED_WITH_RETRIES`；campaign spec verdict `UNDECIDABLE(spec_violation_no_retry)` | 不合规 |
| observed 四值 | D_total p50 1439.8 FAIL；A 6.0ms UNDECIDABLE；B post_idle p95 1686.3 FAIL；C D_commit 105.2 FAIL（layout_hash 无基线）；D UNDECIDABLE（G5 20/20；G8 词表未冻结；commit_seq 不可采；longtask OBSERVED p50 423/p95 580.5） | 不达标 |
| C/D | C layout_hash within-R14 share 1.0、无基线臂；D G5 双端点三时点 20/20 PASS；G8 finish 词表未冻结；commit_seq_len 不可采 | C FAIL / D UNDECIDABLE |
| 产物 | `f34/r14/w21/R14_REPORT_W21.html` + `REPORT.md` + summary/verdicts/per_sample/baseline/environment/preflight/injection_gate/redfirst/incidents/charts | 已出 |
| 清理 | offset 60 RELEASED；11 自起 PID（不按名）；三口 FREE；共享 8770/23336 被外部重启（30180→6740→29648→4660 / 29576→13040→27004→24320），非本叶操作 | 合规（有外部变动） |
| 复核 | `ses_e187030a1ffeCR4RwiS1ngcFyO` = **PASS_WITH_RESIDUALS**；S-1/S-2/S-3 已修；S-4..S-7 残余 | 复核通过（有残余） |
| closeout | R14 spec 不成立/不达标；IS-6/5/7；E4b/P0；仍 **STILL_NOT_ELIGIBLE**；F701-a 不可闭合 | 未闭合 |
| 边界 | 未跑 channel B；未写 public/current-note；未改产品默认；E4b/P0 冻结 | 合规 |

> 未证明项**不是失败**，但必须显式；CP6 须逐项人类裁决。

> 未证明项**不是失败**，但必须显式；CP6 须逐项人类裁决。

> 未证明项**不是失败**，但必须显式；CP6 须逐项人类裁决。

> 未证明项**不是失败**，但必须显式；CP6 须逐项人类裁决。

> 未证明项**不是失败**，但必须显式；CP6 须逐项人类裁决。



---
task: r16_5-termination-causal-gate
type: spec（定形面：判据/边界/红线/闭合标准）
authority: "D:/eureka_agent/.trae/documents/20261119_模块0_R16_5终止因果门与基线校准指导.md"
round: R16.5
created: "2026-11-19"
---

# R16.5 · 终止因果门与基线校准 · spec

> 本 spec 是 R16.5 的任务级定形面；语义权威 = 指导书原文（§0 冻结结论优先）。冲突时以指导书 §0 为准，不重开已冻结事实。

## 1. 一句话

R16.5 不是 R17、不是 R16、不是产品修复。只做三件事：**重建 post-R15 可信基线（Q1）、用三臂同栈配对实验关掉 95ms 因果门（Q2）、产出 R17 go/no-go（Q3）**。

## 2. 冻结前提（不得重开，来自指导书 §0）

| # | 事实 | 含义 |
|---|---|---|
| F1 | R13.5 的 36ms 是 prokaryon 新核 + R13.5 时代整栈组合；旧核臂更慢 | 不得把跨栈绝对 ms 相减 |
| F2 | R14/R14.5 的 1.2s 是桥/main 消费契约回归，不是核慢 | 核不是嫌疑主体 |
| F3 | R16 n=0；R15.5g clean n=7 / storm n=5，clean 剔除 c08 后 p50=391.75 仍 >352.1 | n=7 不作基线 |
| U1 | 95.2ms 中仅 ~45.6ms 有最强同实例 A/B 证据；~50–65ms 未归因；95ms 不得称因果加法 | 因果必须三臂 paired |
| U2 | 131.2 vs 36.0 跨栈/跨 build/跨 workload，非同栈 paired | 只作方向参考 |
| U3 | D_DOM 是集群树终态属性的 MO 代理，不是停止键/spinner 首反馈 | 必须新增 t_first_feedback_visible / D_DOM_paint |

## 3. 三问（交付物映射）

- Q1 基线 → `R16_5_BASELINE.csv/.md`（clean/storm 分池、n≥21、逐样本、离群保留双报）
- Q2 归因 → `R16_5_CAUSAL.md`（逐样本终态链 + 三臂配对差值 + 归因，或 UNDECIDABLE 及理由）
- Q3 闸门 → `R16_5_GATE.json`（R17_GO / R17_NO_GO / UNDECIDABLE + attribution/gate/reason/human_decisions_required）

## 4. 口径（硬）

1. **p50 不可加**；`D_total = A_main + B_render` 只作**逐样本恒等式**器械自检（容差 ≤2ms 或文档化）。
2. **同栈 paired**：同实例、同 build、同 owner、同输入、交错顺序；`order_index` 记录。
3. **clean/storm 分池**：clean = sessions 0（F02R9B instrument OFF）；storm = sessions 199（R15.5g 标准）；不合并、不静默改 ~20。
4. **三度量同采**：`D_DOM_MO` / `D_DOM_paint` / `t_first_feedback_visible`（无法区分停止键/spinner/消息区时，记录实际观测面，不得笼统一个数）。
5. 离群保留（c08 保留并双报含/不含敏感性）；不 retry 同号；invalid 不计入分母；报告 attempted/valid。
6. 模型固定 `deepseek-flash`；provider/model 不换；viewport/label 集/输入脚本固定；owner 全程不变。

## 5. 实验臂（可执行边界）

| 臂 | 内容 | 本工程可执行性 | 判什么 |
|---|---|---|---|
| C0 | 当前 R15.5g A+B+C，零改动 | 可执行（必做） | 基线/双峰/A_main 离群 |
| C1 | 终态语义 A/B：canonical run-scoped terminal + 停止确认 fresh read；test-only 默认 OFF | **主进程 `EurekaAgentService.ts`/`ChildSessionCoordinator.ts` 禁写** → 若无需改主进程的既有 test-only 钩子不存在 ⇒ `UNDECIDABLE`（不得越界） | A_main/post_idle 残差 |
| C2 | 渲染边界隔离：root 不订阅终态、per-node selector、重复通知合并；test-only 默认 OFF | 仅 `modules/模块12` + `cherry-write-surface.md` 已授权区段可加 default-OFF 开关；需未授权产品代码 ⇒ 降级 trace/static + `UNDECIDABLE` | 终态扇出对 D_DOM 贡献 |
| C3 | 测量层（不是臂）：所有臂同采三度量 + commit seq/longtask/runId/terminalId/layout_hash/label_count | 只读插桩，默认 OFF | 测量构造贡献 |
| C4 | replay：R13.5 terminal/idle 事件序列 replay 进当前栈（不换核/桥/renderer） | 只读 replay harness，n=9 | 事件词汇 vs renderer |
| C5 | 完整旧栈快照 | **不做**（人类裁决 G4：C5 可省） | 仅叙事 |

## 6. 因果门（六条全满足才算「已支持因果」）

1. 同栈 paired（同实例/build/owner/输入/交错顺序）
2. 目标段下降（C1: A_main/post_idle；C2: D_DOM；C4: D_DOM）
3. 不变量不变：terminal fact 数量、runId、layout_hash、label_count、节点身份、exactly-once、审计事件
4. 红先证：反事实断言 `AssertionError`；正向断言通过
5. 无测量点后移：`t_ui→paint` 不得劣化 >15ms
6. 样本充分：n≥21/臂；无 retry；invalid 不计；离群保留并双报

判读决策树照指导书 §3.2。任何语义不变量失败 → `FAIL(semantic)`，性能数字不算。

## 7. 红线（违反即失败）

- 不做 R17；不改产品默认值；不改 nplus（保持 ON 冻结）；不重跑 R16；不宣称 R16 数据。
- 不写 `public/`、主进程、桥、核、`current-note.md`；不重启共享核/桥（**启动 ≠ 重启代码**）。
- 不把「单换旧核」当 A/B；不把跨栈绝对 ms 相减；不把 p50 相加；不删 c08/离群；不 retry 同号；不混 clean/storm。
- 不把 R16.5 写成产品闭合；不把 `BLOCKED`/`UNDECIDABLE` 写成 PASS。
- 时间墙：单案 ≤120s / 单批 ≤300s / stall ≤30s / 资源门（avail ≥6144MB、本进程 RSS <1GB）/ finally 精确清理；F40 唯一入口；无窗旗标；禁止按名杀。
- 任何越界写 → 停手返回闸门包（证据 + 选项 + 待决问题 + 产物路径）。

## 8. 人类裁决记录（G1–G5，2026-11-19）

| # | 裁决项 | 结论 |
|---|---|---|
| G1 | R16.5 只做基线 + 因果门，不做 300ms 产品承诺 | **只做基线 + 因果门**；300ms 归 R17 |
| G2 | C1/C2 test-only 开关授权 | **授权 test-only default-OFF，逐文件登记、单行回滚**；不碰 public/主进程/桥/核；C2 若需未授权产品代码 ⇒ 降级 trace + `UNDECIDABLE` |
| G3 | storm n=21 资源 BLOCKED 时是否接受 2×9 sentinel | **接受**，但 GATE 必须标 `UNDECIDABLE`，不得当最终门 |
| G4 | 是否跑 C4/C5 | **C4 跑（n=9）；C5 不做** |
| G5 | nplus 默认值 | **保持 ON + 冻结** |

## 9. 闭合标准

- C0 clean n≥21 且 storm n≥21（或缺额如实标）；C1/C2 有结论或 `UNDECIDABLE` 及依据；C4 n=9 或 `UNDECIDABLE`。
- 基线 CSV/MD、因果 MD、GATE JSON、REPORT.md/.html、arms 九件套、`_harness/**`、实施记录齐备。
- 每个新指标红先证；器械自检成立；不变量逐项核对；cleanup PASS；共享面未触。
- 未写禁写面；产品默认值未变。

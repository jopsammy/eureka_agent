---
task: r16_5-termination-causal-gate
type: checklist（证据面：闭合判据→独立证据映射/双通道/硬闸门/盲审/停手条件）
created: "2026-11-19"
---

# R16.5 · checklist

## 一、硬闸门（任一不满足 → 不得声明对应结论）

| # | 判据 | 证据映射 | 状态 |
|---|---|---|---|
| G-1 | 四锚五件原文存在且与指导书一致 | `.trae/specs/r16_5-termination-causal-gate/{spec,topology,tasks,checklist,note}.md` | 待验 |
| G-2 | 共享核/桥启动后 owner 与登记一致（23336/8770；4096 未被本工程占用） | owner 记录 JSON（pid + port + 采样前后） | 待验 |
| G-3 | offset 从 registry 领用，避开 67 与 f17 1–10 | `OFFSET_REGISTRY.md` append 行 | 待验 |
| G-4 | 资源门：spawn 前 avail ≥6144MB；本进程 RSS <1GB | preflight.json / resources.json | 待验 |
| G-5 | F40 唯一入口；九件套齐全（result/time_wall/preflight/cmd/stdout/stderr/progress/resources/orphans） | `test_reports/r16_5/arms/**` | 待验 |
| G-6 | 每案 ≤120s；每批 ≤300s；stall ≤30s；finally 精确清理；无窗；禁按名杀 | time_wall.json / orphans.json / cleanup.json | 待验 |
| G-7 | 红先证：新指标 RED=`AssertionError` 且 GREEN 通过 | `_harness/redfirst.json` | 待验 |
| G-8 | 器械自检：MO/attrs 命中 >0；commit seq 非 null；terminal ingress >0；PID/端口 owner 与预期一致（双栈去重） | instrument.json + 自检矩阵 | 待验 |
| G-9 | 三度量同采：`D_DOM_MO` / `D_DOM_paint` / `t_first_feedback_visible`（缺失 = null+null_reason，禁 fail-open） | 逐样本 CSV | 待验 |
| G-10 | `D_total = A_main + B_render` 逐样本恒等式（容差 ≤2ms 或文档化） | BASELINE.csv 逐行 | 待验 |
| G-11 | clean/storm 分池、不合并；clean sessions 0 / storm 199 | provision.json | 待验 |
| G-12 | 不 retry 同号；invalid 不计入分母；报告 attempted/valid | 各池 summary | 待验 |
| G-13 | c08 保留；含/不含双报 | BASELINE.md 敏感性段 | 待验 |
| G-14 | 不变量：terminal fact 数量、runId、layout_hash、label_count、节点身份、exactly-once、审计事件 | invariants 表 | 待验 |
| G-15 | 无测量点后移：`t_ui→paint` 劣化 ≤15ms（或标「测量点后移」） | arms 差值表 | 待验 |
| G-16 | 采样期 owner 全程不变；漂移 = BLOCKED | preflight/cleanup owner 对 | 待验 |
| G-17 | 禁写面未被触碰（public/主进程/桥/核/current-note）；产品默认值未变 | 写面清单 + diff/sha256 | 待验 |
| G-18 | GATE 含 attribution/gate/reason/human_decisions_required；schema 合规 | `R16_5_GATE.json` | 待验 |

## 二、双通道

- 通道 A（机械化）：各臂 preflight/owner/端口/资源/恒等式/不变量/红先证/自检矩阵。
- 通道 B（MDLT）：提示词注入驱动真实终止行为链（点击停止 → agent 行为 → 终态帧 → store → commit → DOM → paint），逐环机判；禁止仅 UI 点选代替行为链。

## 三、停手条件（立即停 → 保留 partial → 上报）

1. 共享核/桥需重启或 owner 漂移。
2. 资源门不满足（avail <6144MB 或本进程 RSS >1GB）。
3. 语义不变量失败（terminal fact 丢 / 节点重复 / unknown→stopped / layout 不等价）。
4. 器械缺陷 D-T1/T2 无法在案内修复。
5. 单轮 >5min 未获批（P0）。
6. C1/C2 需要未授权产品代码（`public/`、主进程、桥、核）。
7. 任何越界写冲动。

## 四、四值

`PASS / FAIL / BLOCKED / UNDECIDABLE`。器械自检不成立 → 只能 `UNDECIDABLE`。`BLOCKED`/`UNDECIDABLE` 不得写成产品红/绿。

## 五、验收清单（指导书 §11 逐项）

- [ ] C0 clean n≥21、storm n≥21；C1/C2 clean n≥21；C4/C5 若跑 n≥9
- [ ] 同栈 paired、交错顺序、无 retry、clean/storm 不混
- [ ] `D_total = A_main + B_render` 逐样本恒等式成立（容差文档化）
- [ ] c08 保留；含/不含敏感性双报
- [ ] `D_DOM_MO` / `D_DOM_paint` / `t_first_feedback_visible` 三度量同采
- [ ] 每 `runId/terminalId` 的 notify/root commit/subtree commit 计数
- [ ] 每个新指标红先证；器械自检成立
- [ ] 不变量：terminal fact、runId、layout_hash、label_count、节点身份、exactly-once
- [ ] GATE 有 attribution/gate/reason/human_decisions_required
- [ ] F40 九件套齐全；cleanup PASS；共享面未触
- [ ] 未写 current-note.md / public/ / 主进程 / 桥 / 核；产品默认值未变


---

## 六、本轮回填（2026-11-19，中层裁决；N6 独立观察前）

| # | 状态 | 依据 / 偏差 |
|---|---|---|
| G-1 | PASS | 五件齐备 |
| G-2 | PASS | 23336=9568 / 8770=19076；4096、23333 FREE（`r16_5/shared/owners.json` + 采样前后机判） |
| G-3 | PASS | offset 68 已 append（避开 67 与 f17 1–10） |
| G-4 | PASS | clean avail 10115MB / storm 9761MB；self RSS 47.1/48.1MB；逐案 BLOCKED(resource_avail_low) 4 例已如实计 invalid |
| G-5 | PASS | clean/storm 逐案 F40 九件套嵌套落盘；C4 9 案九件套 |
| G-6 | PASS | 单案 ≤120s、批 ≤300s；两次 cleanup PASS；无按名杀 |
| G-7 | PARTIAL | redfirst all_ok（原 5R/5G + C3 9；C4 5R/6G），但 **notify / root-subtree commit / layout_hash / label_count 计数无红先证**（GN-004 SOFT_BLOCK#1） |
| G-8 | PARTIAL | MO/attrs 命中>0、terminal ingress>0、owner 一致；**`commit_seq=null`（D-T2）** 以 commit mark 见证替代，已登记偏差（H-5） |
| G-9 | PASS | 三度量同采；缺失均 `null+reason`（C4 的 `t_first_feedback_visible=no_click_in_replay`） |
| G-10 | PASS | 两池逐样本 `abs_err` 最大 0.0ms（容差 2ms） |
| G-11 | PASS | clean sessions=0 / instrument=0；storm 199 / instrument=1；未合并 |
| G-12 | PASS | 无同号 retry；attempted/valid = 35/21、33/22；invalid 不计分母 |
| G-13 | PASS | c08 保留；含/不含 197.1 / 194.9 |
| G-14 | PARTIAL | layout_hash/label_count/node_count/terminal fact/exactly-once 一致；**runId/terminalId/节点身份 = null+reason**（无插桩） |
| G-15 | UNDECIDABLE | C1/C2 未运行 → 无 `t_ui→paint` 对照；不得据此判「无后移」 |
| G-16 | PASS | 共享 owner 采样前后不变 |
| G-17 | PASS | 未写 public/主进程/桥/核/current-note；产品默认值未变 |
| G-18 | PASS | GATE 含 attribution/gate/reason/human_decisions_required（H-1…H-7） |

**四值汇总**：Q1 = PASS（基线已测；预注册判据带 = `UNDECIDABLE_AMBIGUOUS_BAND`/`PARTIAL_STORM`，非判据 PASS；带 H-7 跨轮对账未决）；Q2 = `UNDECIDABLE`（C4 排除事件词汇）；Q3 = `UNDECIDABLE`（因果门未开未关）。

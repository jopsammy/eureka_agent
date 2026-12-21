# GAP_K3 — CUI-panguan / 音效(f35) / blackbox(f9) 关键决策缺口审计

> 审计叶 K3（只读）｜断面 2026-12-08｜对照 `test_reports/promo_research/q3_decisions/decisions_final.json`（tier=关键，41 条）
> 产物：`decisions_k3.json`（25 条关键决策 + 5 条重要实验附注）

## 一、一句话结论

41 条关键决策里，本域（CUI / f35 / f9）**只有 4 条整条命中 + 2 条子项**；CUI 最要害的三类——**目标函数改写（ℱ₁(q) 信号概率、d 移出输入、放弃价值判断）**、**价值意图重申（VISION 2026-11-27）**、**H1/H2/H3 验收口径**，以及 **W45–W61 的关键实验结论**、**f35 立项+ V4 冻结**、**f9 五不变量+契约冻结** 基本全漏。人类在根目录手写笔记里写下的，正是这批。

## 二、计数

| 项 | 数 |
|---|---|
| 本域关键决策（K3 判定） | 25 |
| — CUI 架构/目标/口径类 | 12 |
| — CUI 关键实验（W45/W48/W53/W55/W58/W59/W61） | 7 |
| — f35 音景 | 3 |
| — f9 blackbox | 3 |
| 与 41 整条重叠（in_41=true） | 4（CUI 命名/核心、CUI V1 root、HSG/CUI 守护、f9 立项） |
| 与 41 部分重叠（in_41=partial） | 2（CUI 11-02 追加7裁决、f9 五不变量） |
| 41 漏收 / 降级（gap=true）新增关键 | 21 |
| 重要实验附注（非关键） | 5 |

## 三、最硬 5 条（41 全漏，且改变目标/边界）

1. **K3-CUI-05（2026-12-01，ℱ₁(q) 信号概率第一代定义）**：`d` 不再是产品输入；目标从「灾」收窄为「灾风险行为信号」代理（7 类可机械断言信号）；**放弃价值判断**（价值分档/加权仅备查）；五时点+回合起点固定点不可减。→ 这是 CUI 的**目标函数改写**，最硬。证据 `.trae/specs/f38-b-cui-strategy-search/VISION.md §10 L118`、`cui-panguan手写笔记.md §0/§E1-E6`。

2. **K3-CUI-04（2026-11-27，价值意图重申 VISION 权威）**：给定人类可耐受损失 d，用 q 驱动逐核步概率打点逼近稠密；迭代引擎可回滚到阶段 1；最蠢基线（每回合1点）不是交付物。→ 以「目的」压过计划，纠正 PLAN 把 q-驱动当后置。证据 `VISION.md L1-L8`。

3. **K3-CUI-07（2026-11-24，H2/H3 验收口径）**：D1 阈值 R0 占位（见结果后不得改）；D2 B_max 单位 bytes/window；**D3「九成」分阶段——对外 G6/G7 必须 H 人因验证通过**；H3 S3 随机化开 + propensity 必录。→ 定死 claim 硬边界 + 改实验设计。证据 `f38-b/note.md §十 L243`。

4. **K3-CUI-06（2026-11-24，H1 批准推荐包 H + 授权全执行面）**：G1 阶段1 门闭合，从规划态转入执行态（feature flag 默认 off、producer 五时点接线另行请示）。→ CUI 真正工程启动门。证据 `f38-b/note.md §九 L223`。

5. **K3-EXP-W58（2026-11-28，高 CV 结块世界 q 值反转）**：散点世界封顶 ~1.5pp（W55），但结块世界（CV7.04,d=3）机会 +43.6pp / 兑现 +37.4pp。→ 把 q 的价值从「几乎无用」反转为「条件性大收益」，直接决定是否保留 q 路线。证据 `cui-panguan手写笔记.md §4 L48`、`execution/E10/FLIP_MAP_W58B2.md`。

## 四、CUI 实验 vs 决策的区分（按任务纪律）

- **记为「关键」（改变方向/结论）**：W45（度量从存在性→丢失量 L，换掉全盘评估基准）、W48（等预算对照把 +13.4pp 打回 +2.0pp，归因放置结构）、W53（n=19 效应是抽样膨胀，真值 ~1.5pp、需≥63会话）、W55（独立复算抓 oracle 缓存污染真 bug + 低 CV 封顶）、W58（结块世界反转 +43.6pp）、W59（H_tight 收紧 1.683pp + 纠正「κ/ρ 随 d 单调」前提错误、单调轴应为结块度）、W61（claim 天花板 model-conditional + 六名字不许混 + 不外推边界）。
- **记为「重要实验」附注（未改方向/目标，仅结论或已被绕过）**：W51（风险-价值解耦，兑现瓶颈在估计器）、W58B4 价值分档（目标已改信号概率→不采用）、W7-C 假闭合被独立复核推翻（S0=1.0 无支撑）、undo D5=B1+B2 验证方法。
- **纪律边界**：CUI 的「关键实验」很多是**结论性**（数字变了），严格说不是人类「决策事件」。本审计把「改变方向/结论」的按要求列入关键，同时在 JSON 中标注来源为手记/experiment 报告，避免与「人类裁决」混类。

## 五、f35 音景 / f9 blackbox 缺口

- **f35**：立项（2026-10-18 逐字指令）→ D1–D5 裁决（2026-11-08：pytheory 原创合成/默认100%全开可调/一次做17项/屏蔽OS+chatbox两音）→ V4 22 音冻结 + 全部接线（2026-11-09）。41 全漏（W2-202611a-21 仅 tier 重要）。
- **f9 blackbox**：立项+Q1-Q9（2026-09-15）已命中 41；但**五不变量 I1–I5（真相 vs 演出架构边界）**与**P0 契约冻结（public/schema/blackbox 四契约）**未单列——前者是「黑盒必须真」的可断言落地，后者是模块10 契约前提。

## 六、存疑 / 低置信

- W45–W61 的**精确运行日**未逐份独立核；本审计用 wave 落盘日（execution 文件 mtime 2026-11-27/28）与手记 era 近似，结论原文置信高、精确日期置信 mid-high。
- `K3-CUI-08`（Rc 回合轴）与 `K3-CUI-09`（f38-b 运行面收口）在 314 全量中分别以 `Q3-202611b-15` / `DEC-202612-034`（tier 重要）存在，非「完全无记录」，而是**被 41 关键线降级漏收**。
- f9 Q1–Q9 的个别子裁（add-only/纯只读/5段常驻）并入 K3-BB-01 单体事件，不重复计数，避免虚增。

## 七、证据与路径

- 手记：`cui-panguan手写笔记.md`（§0 总账、§1 度量、§2 结构线、§3 q判决、§4 高CV、§5 成本可学性、§6 价值轴、§7 产品硬事实、§8 不外推、§E1-E6 讨论 Agent 收口）
- CUI 目标：`.trae/specs/f38-b-cui-strategy-search/VISION.md`、`spec.md`、`note.md §九/§十/§十七`
- CUI 实验：`execution/E5 PLAN_AUDIT_W45.md`、`E6 EQUAL_BUDGET_W48.md`、`E7 SCALE_W53.md / DECOUPLE_W51.md`、`E8 SPARSITY_LIMIT_W55.md`、`E10 FLIP_MAP_W58B2.md / H_TIGHT_W59.md / CONTINUOUS_DENSITY_W59.md / DECISION_SHEET_W58.md`、`E11 GROUP_CONTRACT_W61.md / E15 CLOSEOUT_W100.md`
- CUI 回合轴：`.trae/specs/f38-rc-turn-axis/spec.md`；CUI 立项：`.trae/documents/20261102_模块0_崔判官系统裁决与北极星方向.md`
- f35：`.trae/specs/f35-ux-soundscape/spec.md`
- f9：`.trae/specs/f9-blackbox/spec.md`（§一核心红线 L35、§四 I1-I5 L68-72）

> 本审计只读，写面=`test_reports/promo_research/key_audit/k3/`；不宣称闭合。

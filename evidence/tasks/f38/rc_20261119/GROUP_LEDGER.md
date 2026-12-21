# Rc 回合轴证据轮 · GROUP LEDGER（f38 / 2026-11-19）

> **组级 lead**：f38 Rc group lead（middle，本会话）。
> **口径**：计划面（本表）+ 执行面（append-only）；**运行期事实 = 各叶证据目录 + F40 九件套**，冲突时以事实面为准。
> **不越级闭合**：本表不表示 f38 闭合，也不替代主线程/人类验收。

---

## 一、组级状态（三值）

| 序号 | 项 | owner | 产物 | 状态（三值） |
|---|---|---|---|---|
| P0 | 四锚 + RC_PREREG 冻结 + AMENDMENT-01 | GL | `RC_PREREG.md` + `RC_PREREG.freeze.json` + `RC_PREREG_AMENDMENT-01.md` | **已闭合（G0 PASS）** |
| T1 | O-rig 真实 CUI 回合轴 rig + p_turn/p_cap 测量 | O-rig 叶 | `offline/rig/**` + `rig_measurements.json` | **已闭合**（F40 6/6 PASS；baseline 180/180；c_f=1.0 定向条件；240 次真实注入） |
| T2 | H 人因协议 / NOT_RUN | H 叶 | `RC_HUMAN.md` + `human/**` | **已闭合（NOT_RUN/未验证）**；无伪造数据 |
| T3 | O-sim 大规模离线仿真 + 共同失效 | O-sim 叶 | `RC_OFFLINE.md/json` | **已闭合**（F40 3/3 PASS；1000/臂/档） |
| T3b | O-sim 敏感性 S1/S2 | O-sim 叶（续接） | `RC_SENSITIVITY.md/json` | **已闭合**（F40 2/2 + merge PASS） |
| T4 | E 真实 CUI 端到端 10 场景 | E 叶 | `RC_E2E.md/json` | **已闭合（场景级）**（F40 10/10 PASS；10/10 场景通过） |
| T5 | A 特征对齐 | A 叶 | `RC_ALIGN.md` | **已闭合**（G1 = model-conditional；F40 PASS） |
| T6 | GL 整合 / G0–G5 / 报告 / 交接 / 四锚 / 变更档 | GL | `RC_REPORT.md` / `RC_HANDOFF.md` / 四锚 / 变更档 | **已闭合（组级交付）**；全局不闭合 |

**资源**：avail 初检 13376MB；各叶最低 avail ≥9.4GB；RSS 峰值 ≤119MB（merge）/≤50MB（仿真）/≤43MB（E）；门 ≥6144MB / <1024MB 全满足。不触碰 4096/8770/23333/23336。

---

## 二、子代理台账（`task_id` 逐字回填）

| 阶段 | `subagent_type` | description | actual agent id（逐字） | 来源 | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| T1 | `general` | O-rig 真实 CUI 回合轴 rig | **`ses_e0cc33e00ffe4zOQ1PQosmlBpz`** | `task` 工具 `task_id` | `offline/rig/` | 已完成（F40 6/6 PASS） |
| T2 | `general` | H 人因协议 / NOT_RUN | **`ses_e0cc309bbffeyRG2syBJtqlDDV`** | `task` 工具 `task_id` | `human/` | 已完成（NOT_RUN/未验证） |
| T3 | `general` | O-sim 离线仿真 | **`ses_e0cabaf20ffeB4zA8IQjlLjzV9`** | `task` 工具 `task_id` | `offline/sim/` | 已完成（F40 3/3 + merge PASS） |
| T3b | `general`（续接 T3） | O-sim 敏感性 S1/S2 | **`ses_e0cabaf20ffeB4zA8IQjlLjzV9`**（同一子会话续接） | `task` 工具 `task_id` | `offline/sim/RC_SENSITIVITY*` | 已完成（F40 2/2 + merge PASS） |
| T4 | `general` | E 端到端 | **`ses_e0cab49f9ffed05MIRY7Uk4bC1`** | `task` 工具 `task_id` | `e2e/` | 已完成（F40 10/10 PASS） |
| T5 | `general` | A 特征对齐 | **`ses_e0c88e503ffe08VNhIErszllX0`** | `task` 工具 `task_id` | `align/` | 已完成（G1 = model-conditional） |
| T6 | 主线程/中层（非 subagent） | GL 整合 | 本会话 | — | 本文件 + 报告 | 已闭合（组级） |

> 未看到 `task_id` → 写 `当前不可判定`；**禁止**用 `subagent_type`/标签冒充。

---

## 三、变更日志（影响 gate）

| # | 时间 | 变更 | 影响 |
|---|---|---|---|
| D-1 | 2026-11-19 17:54 | 冻结回合/边界/五时点/d=1/2/5/10/30/A0A1A2/特征/样本/止损 | G0 PASS |
| D-2 | 2026-11-19 18:05 | `AMENDMENT-01`（数据前）：d≥1 只用回合级点；灾变权重归一化；q 可观测模型 AUC=0.72；五时点全发生 | G0/G1 口径 |
| D-3 | 2026-11-19 18:14 | O-rig 完成：baseline 180/180；4 fault 定向 `c_f=1.0`（n=30）；F40 6/6 PASS | G2 |
| D-4 | 2026-11-19 18:39 | O-sim 完成：d=10 A0 0.9558 [0.9392,0.9653]；F40 3/3 PASS | G3/G4（model-conditional） |
| D-5 | 2026-11-19 18:52 | E 完成：10/10 场景通过（场景级）；RCE-10 预期失败；F40 10/10 PASS | G2/E |
| D-6 | 2026-11-19 18:57 | A 完成：G1 = model-conditional（tools/checkpoint FAIL；ESS 40.8） | G1 未闭合；离线不可外推 |
| D-7 | 2026-11-19 19:05 | O-sim 敏感性：A1 d=1 稳健（S1 0.9352/S2 0.9516）；A2 d=1 S1 0.8953；d=10 稳健 | G3/G4 稳健性 |
| D-8 | 2026-11-19 19:20 | GL 整合：独立复算 `C_d=A×B` max delta 0；写报告/交接/四锚/变更档 | T6 组级闭合 |

---

## 四、残差登记

| # | 残差 | 状态 | 说明 |
|---|---|---|---|
| R-1 | `p_true` 不可观测 | 保留 | 离线为前向生成模型，非真实 p_true |
| R-2 | 人因 | 未验证 | 无真实人类 → NOT_RUN/未验证；协议已交付 |
| R-3 | undo A | 域外 | 主线程另一叶；不等待、不争端口 |
| R-4 | G1 特征对齐 | **未闭合** | tools/checkpoint 分布失败；turn/write/bash NOT_ALIGNABLE；重加权 ESS 40.8；离线 `C_d` 只能 model-conditional |
| R-5 | A2 d=1 稳健性 | **不稳健** | S1 下点估计 0.8953<0.90；q 不是主杠杆 |
| R-6 | E 生产性 | 限制 | E 是真实 CUI 的合成 real replay（L1 replay），不是生产会话捕获；n=1/场景 |
| R-7 | 共同失效口径 | 已报告 | 主模型按 K 个连续 checkpoint；S2 按 K 个连续回合槽，A1 d=2 优势收窄但排序不变 |
| R-8 | 真实 provider | 未使用 | 本轮无模型行为 claim；不适用 |
| R-9 | 人因/人类接受 | 未验证 | 不得写“用户接受丢 10 回合” |

---

## 五、交付物索引（canonical → mirror）

| 交付物 | canonical（叶） | 顶层 mirror |
|---|---|---|
| PREREG | `RC_PREREG.md` | （顶层即 canonical） |
| 冻结证据 | `RC_PREREG.freeze.json` | （顶层） |
| 数据前澄清 | `RC_PREREG_AMENDMENT-01.md` | （顶层） |
| 离线 MD/JSON | `offline/sim/RC_OFFLINE.md` / `.json` | `RC_OFFLINE.md` / `RC_OFFLINE.json` |
| 端到端 MD/JSON | `e2e/RC_E2E.md` / `.json` | `RC_E2E.md` / `RC_E2E.json` |
| 对齐 | `RC_ALIGN.md`（顶层）+ `align/RC_ALIGN.json` | （顶层即 canonical） |
| 人因 | `human/RC_HUMAN.md` / `.json` | `RC_HUMAN.md` / `RC_HUMAN.json` |
| 敏感性 | `offline/sim/RC_SENSITIVITY.md` / `.json` | — |
| 报告 | `RC_REPORT.md` | （顶层） |
| 交接 | `RC_HANDOFF.md` | （顶层） |
| 组账 | `GROUP_LEDGER.md` | （顶层） |

> mirror 为交付便利复制；机器真相以 canonical 为准；冲突时以 canonical + F40 证据为准。

---

## 六、结论（组级）

- G0 PASS｜G1 未闭合（model-conditional）｜G2 PASS｜G3 model-conditional pass｜G4 已报告｜G5 未验证。
- d=10：A0 0.9558 [0.9392,0.9653]、A1 0.9613、A2 0.9601（model-conditional）。
- d=1：A0 0.8376、A1 0.9507（S1/S2 稳健）、A2 0.9041（CI 下界 0.8809；S1 0.8953）。
- E 10/10 场景通过（场景级）；H NOT_RUN；G1 不可外推。
- **不越级闭合**：最终验收与人类摘要归主线程/人类。

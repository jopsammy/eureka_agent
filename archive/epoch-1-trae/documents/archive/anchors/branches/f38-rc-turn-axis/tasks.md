# f38-rc-turn-axis · tasks（执行面）

> 三值状态：`已闭合` / `未闭合` / `当前不可判定`。
> 台账：`test_reports/f38/rc_20261119/GROUP_LEDGER.md`（task_id 逐字回填）。

---

## 一、批次与 [P] 组

| 批次 | [P]组 | Task | owner | 产物 | 依赖 | 状态 |
|---|---|---|---|---|---|---|
| B0 | — | T0 四锚 + G0 冻结 | GL | 四锚 + `RC_PREREG.md` + `RC_PREREG.freeze.json` | — | 已闭合（G0 PASS） |
| B1 | P1 | T1 真实 CUI 30 回合 replay rig + 故障注入测量 | O-rig 叶 | `offline/rig/**` + `rig_measurements.json` | T0 | 已闭合（F40 6/6 PASS；c_f=1.0 定向条件；baseline 180/180） |
| B1 | P1 | T2 人因协议（真实人类不可达则 NOT_RUN） | H 叶 | `RC_HUMAN.md` + `human/**` | T0 | 已闭合（NOT_RUN/未验证；无伪造数据） |
| B2 | P2 | T3 大规模离线仿真 + 共同失效 | O-sim 叶 | `RC_OFFLINE.md/json` + 离线特征 | T1 | 已闭合（F40 3/3 PASS；1000/臂/档） |
| B2 | P2 | T3b 敏感性诊断（S1 中点保守化 / S2 回合槽共同失效） | O-sim 叶（续接） | `RC_SENSITIVITY.md/json` | T3 | 已闭合（F40 2/2 + merge PASS） |
| B2 | P2 | T4 真实 CUI 7–10 灾变场景端到端（d=1/2/10） | E 叶 | `RC_E2E.md/json` | T1 | 已闭合（场景级；F40 10/10 PASS） |
| B3 | — | T5 特征对齐 | A 叶 | `RC_ALIGN.md` | T3 + T4 | 已闭合（G1 = model-conditional） |
| B4 | — | T6 整合 G0–G5 + 报告/交接/台账 + 四锚更新 + 变更档 | GL | `RC_REPORT.md` / `RC_HANDOFF.md` / `GROUP_LEDGER.md` / 变更档 | T2–T5 | 已闭合（组级交付；全局不闭合） |

---

## 二、子代理台账（`actual_agent_id` 由拉起方逐字回填）

| 阶段 | `subagent_type` | description | `actual_agent_id` | source | 第二落点 | 状态 |
|---|---|---|---|---|---|---|
| T1 | `general` | O-rig 真实 CUI 回合轴 rig | **`ses_e0cc33e00ffe4zOQ1PQosmlBpz`** | task 工具 `task_id` | `offline/rig/` | 已完成（F40 6/6 PASS） |
| T2 | `general` | H 人因协议/NOT_RUN | **`ses_e0cc309bbffeyRG2syBJtqlDDV`** | task 工具 `task_id` | `human/` | 已完成（NOT_RUN/未验证） |
| T3 | `general` | O-sim 离线仿真 | **`ses_e0cabaf20ffeB4zA8IQjlLjzV9`** | task 工具 `task_id` | `offline/sim/` | 已完成（F40 3/3 PASS） |
| T3b | `general`（续接 T3） | O-sim 敏感性 | **`ses_e0cabaf20ffeB4zA8IQjlLjzV9`**（同一子会话续接） | task 工具 `task_id` | `offline/sim/RC_SENSITIVITY*` | 已完成（F40 2/2 + merge PASS） |
| T4 | `general` | E 端到端 | **`ses_e0cab49f9ffed05MIRY7Uk4bC1`** | task 工具 `task_id` | `e2e/` | 已完成（F40 10/10 PASS） |
| T5 | `general` | A 特征对齐 | **`ses_e0c88e503ffe08VNhIErszllX0`** | task 工具 `task_id` | `align/` | 已完成（G1 = model-conditional） |
| GL | `general` | Rc group lead | **`ses_e0ccbbdfbffeXtGQsXwR1eK5TE`** | task 工具 `task_id` | `GROUP_LEDGER.md` / `RC_REPORT.md` | 已完成（组级交付） |
| T6a | `general` | Rc 独立审计 | **`ses_e091ee54bffe3t4B6evC3i2CDT`** | task 工具 `task_id` | `audit/` | 已完成（15/15 复算；附红旗） |

> 只以 `task` 工具返回的 `task_id` 为准；未看到 → `当前不可判定`；禁止用 `subagent_type` 代替。

---

## 三、回退点

- T1 失败 → 不能进入 T3/T4；GL 评估是否降级为「纯声明式仿真 + 明确 model-conditional」并在 note 登记。
- T4 不可达（CUI/资源/环境）→ `BLOCKED/NOT_RUN`，不得伪造数据；A 用 T1 真实侧特征作代理并显式标注。
- T5 不齐 → 离线标 `model-conditional`，G1 = 未闭合。
- 任一叶超墙/失败 → 回本批起点，重派或收缩；不静默吞掉。

---

## 四、三段交接（GL 收口时更新）

- (1) 工程过程：G0 冻结 → O-rig 真实 CUI 捕获测量 → O-sim 离线仿真 + 敏感性 → E 真实 CUI 10 场景 → A 特征对齐 → H 协议/NOT_RUN → GL 整合。全部正式执行经 F40。
- (2) 交接状态：**任务级已闭合（T6 组级交付）**；**全局不闭合**；G0 PASS、G1 未闭合（model-conditional）、G2 PASS、G3 model-conditional pass、G4 已报告、G5 未验证。不越级宣称全局闭合。
- (3) 最终结果：`RC_REPORT.md` / `RC_HANDOFF.md` / `GROUP_LEDGER.md` / 四锚 / 变更档已落；关键数字见 `RC_REPORT.md` §二；残差见 §四。d=10 A0/A1/A2 = 0.9558/0.9613/0.9601（model-conditional）；d=1 A1=0.9507 稳健、A2=0.9041 区间未确证；E 10/10 场景通过；H NOT_RUN；G1 不可外推。

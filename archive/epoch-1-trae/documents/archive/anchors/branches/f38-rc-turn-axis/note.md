# f38-rc-turn-axis · note（交接锚点，非第五锚）

## 阅读记录

- 2026-11-19：已读《Rc 回合轴证据指导》全文（§〇–§十，246 行）。
- 2026-11-19：已读《Rb+ 追加轮报告》全文（旧 action-step 结论降为附录；q/H2 只作组件证据）。
- 2026-11-19：已读 `f38-cui-panguan-system/{00_思想锚点,05_双轨工程,06_工程规格}` 关键段（回合/checkpoint/五时点/CUI Track A）。
- 2026-11-19：已读 `f38-undo-turn-projection/note.md` **仅用于隔离**；undo A 不在本任务 scope。
- 2026-11-19：已读 F40 `test_reports/_harness/README.md`；唯一入口与墙/证据/退出码语义。
- 2026-11-19：已读 Rb+ `RB+_PREREG.md` / `GROUP_LEDGER.md` / `R/rig/README.md`（格式与真实 CUI rig 复用依据）。
- **四锚已读：spec.md / topology.md / tasks.md / checklist.md（本任务，2026-11-19）**。

## 诊断草稿

- 本任务为证据轮，不改算法；旧 Rb+ C5/C6/C8 不作本轮主门。
- 设计采用「真实 CUI rig 测 p_turn/p_cap + 大规模仿真给 C_d 曲线 + 真实 CUI E 测 p_rb + 特征对齐」三条腿，避免纯假设仿真。
- 2026-11-19 数据前澄清：d≥1 只用回合级 checkpoint（五时点不计入 C_d）；灾变权重归一化；q 可观测模型 AUC=0.72；→ `AMENDMENT-01`。
- 结果：G0 PASS；G1 model-conditional（tools/checkpoint 分布失败，ESS 40.8）；G2 PASS；G3 model-conditional pass；G4 曲线已报；G5 NOT_RUN。
- 风险：G1 未闭合 → 离线 C_d 不可外推；E 是合成 real replay，不是生产轨迹；A2 d=1 对中点捕获率假设敏感（S1 0.8953）。

## 审查记录

- GL 独立复算：15 格 `C_d=A_d×B_d`，`max|A×B−C|=0`；E 10/10；A 的 tools KS/中位数比与 JSON 一致。
- 未做 GN-004 独立审查（非闭合前提；可按需）。

## 终态处理

- 证据轮产物已落；残差见 `RC_REPORT.md` §四；下一轮见 `RC_HANDOFF.md`。**不越级闭合。**

---

## 三段交接

### (1) 工程过程

- 2026-11-19：GL 建四锚 → 冻结 `RC_PREREG` → `AMENDMENT-01` → O-rig（`ses_e0cc33e00ffe4zOQ1PQosmlBpz`）→ H（`ses_e0cc309bbffeyRG2syBJtqlDDV`）→ O-sim（`ses_e0cabaf20ffeB4zA8IQjlLjzV9`，含敏感性续接）→ E（`ses_e0cab49f9ffed05MIRY7Uk4bC1`）→ A（`ses_e0c88e503ffe08VNhIErszllX0`）→ GL 整合。
- 全部正式执行经 F40；证据九件套齐；未触碰共享面。

### (2) 交接状态

- **任务级未闭合**（T6 整合进行中至报告落盘）；G0 PASS、G1 未闭合（model-conditional）、G2 PASS、G3 model-conditional pass、G4 已报告、G5 未验证。**不越级宣称全局闭合。**

### (3) 最终结果

- `RC_REPORT.md` / `RC_HANDOFF.md` / `GROUP_LEDGER.md` / 四锚 / 变更档已落。
- d=10：A0 0.9558 [0.9392,0.9653]、A1 0.9613、A2 0.9601（model-conditional）。
- d=1：A0 0.8376、A1 0.9507（S1/S2 稳健）、A2 0.9041（CI 下界 0.8809；S1 0.8953）。
- E：10/10 场景通过（场景级；RCE-10 预期失败）；H：NOT_RUN；G1 不可外推。

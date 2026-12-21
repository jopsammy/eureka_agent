# P1-6 ACCEPT-RISK：raw plan 的路径语义身份不校验（2026-11-05）

## 风险陈述

- **plan 必须来自受信 P2a 编译器**；`transport` / DTO / F38 入口只校验**结构**（`legs == R ∪ D(R)`、两腿不相交、字段形状），**不校验路径/对象的语义身份**。
- 因此，一个 **raw plan** 若显式把 session 对象名放进 `artifact` 腿且同时放进 `reversible`，可通过结构校验（`_plan_legs_violation` 返回 `None`）。这属于**未受信输入**，产品路径不使用。
- **不新增编译器签名/身份机制**（避免过度建设；人类未要求）。

## 当前行为证据

- `python test_reports/ursl/gn004_fix_20261105/accepted_risk_probe.py`
  - 结构门：raw plan `legs.artifact=["session:msg_1"]` + `reversible=["session:msg_1"]` → `violation=None`（通过）。
  - 反检查：`reversible=["session:msg_1"]` 但两腿都为空 → `missing=["session:msg_1"]`（仍被拒，证明门有区分力）。
- 结果保存：`accepted_risk_probe_output.txt`（命令 + 输出）。

## 边界

- 本风险**不改变** T2-R6 的 `_plan_legs_violation` 实现，也不新增第二套编译器/签名。
- 生产路径只执行 P2a `compile_intent` / `compile_recovery` 的产物；raw plan 仅测试/调试使用。
- 若未来需要校验路径语义身份，应作为独立架构议题（契约/编译器能力）呈裁，不在本批夹带。

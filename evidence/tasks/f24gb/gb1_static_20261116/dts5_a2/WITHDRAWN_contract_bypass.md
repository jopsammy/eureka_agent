# 已撤回：contract 绕行（A2 fault_injection）

- 时间：2026-11-18
- 撤回对象：把 `tests/integration/test_fault_injection.py` 的上交型从 `GN-004`
  改为 `contract`，以保留 `awaiting_human → deny → rejected` 路径的做法。
- 撤回原因：该做法绕开了「GN-004 2.0.0 无授权语义」这一核心变更，属**掩盖/规避**，
  不符合人类指令。
- 现状：`submission_type` 已恢复 `GN-004`；`before/after` 断言按 2.0.0 语义
  （`decision_approved` + `decision.value=='allow'` + version 不变）；
  新增失败收口断言（`execution_failed`）——当前 **RED**（产品红）。
- 旧证据：`evidence_fault/**`（contract 版 PASS）**不再作为 A2 对齐证据**；
  仅保留作历史留痕。
- 现行证据：`evidence_fault_gn004/**`；闸门包 `PRODUCT_RED_GATE.md`；
  变更档 `.trae/documents/20261118_模块0_f24_A2_DT5与迁移mock对齐.md`。

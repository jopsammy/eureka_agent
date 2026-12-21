# 闸门包 · f34 C-f34-3 Cherry 主行动 / TerminalRecord

| 项 | 内容 |
|---|---|
| **叶** | f34 C-f34-3（Cherry main-action / TerminalRecord 样本） |
| **产出** | `test_reports/f34/w1/cherry_mainaction_20261104/canonical/**`；四锚 append；变更档 |
| **样本 B（guard 作用域根）** | **成立**：`terminatedBy=cherry_main_action`、`record=guard/failed/arbitrated`、`mismatch=false`、四路同帧 `trm_d0a95a5f-b4bf-4b22-b655-3c0d2bffdf4e`；起搏 + `F34-CM-RECOVERED`；零裸 prompt；guard 窗口父/根 user delta=0 |
| **样本 A（eureka root）** | root strict + 起搏 + 恢复成立；主行动 **403（§5.5 无祖先）** → kernel-direct；**无 TerminalRecord**（R-M13-21）⇒ **结构阻断** |
| **C-f34-3** | **未闭合** |
| **CP-f34-2 / CP-f34-final** | **未闭合** |
| **红先证 / 自检** | 23 组两跑全成立；selfcheck 18/18 true |
| **资源/清理** | dev-40 精确清理；共享核 25096 / 桥 23416 / 人类 Cherry 26436 不变；config SHA 还原；credential 删除；二次复跑 `BLOCKED(resource)` 原样留存 |

## 待决问题（请上级裁决）

1. **C-f34-3 的「root-auto」语义**：是否接受「guard 作用域根（Cherry task child）」作为 main-action TerminalRecord 的承载样本？
   - **A（接受）**：C-f34-3 可收窄为「guard 作用域根 + main-action record + eureka root 结构边界登记」，支线可继续向 final 推进。
   - **B（不接受）**：C-f34-3 保持未闭合，并把「eureka root 无 parent/无祖先 ⇒ 无 record」登记为产品边界；若需闭环，另开产品语义裁决（改 `EurekaAgentService` / §5.5）或下调判据。
2. **是否要求 T1/T8 在当前版本重跑**（本批未跑，维持历史证据）。
3. **产品语义是否变更**：如要求 eureka root 也产出 TerminalRecord，需要人类裁决修改 `EurekaAgentService.ts:5782-5784`（无 parent 也生成 record）或 §5.5（允许根自终止）；本叶未改产品代码。

## 证据入口

- `SUMMARY.md`（本目录）
- `canonical/terminalAttribution_records.json`（四路 + 核 part + 根 403）
- `canonical/analysis_cm.json` / `red_first_cm.json`
- `canonical/result.json`（两案全字段）
- 变更档：`.trae/documents/20261104_模块0_f34Cherry主行动TerminalRecord样本.md`

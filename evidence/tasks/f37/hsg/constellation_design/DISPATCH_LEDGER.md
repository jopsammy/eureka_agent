# f37 / hsg / constellation_design · 调度台账

> 记录 Homura's Gun 权威支线（lelouch/Zero）从 V1 → V2a → V3 的设计/实现/验证调度。
> task_id 来自 task 工具返回；子代理不自报身份。

| 节点 | subagent_type | task_id | 交付物 | 状态 |
|---|---|---|---|---|
| 历史人类意图考古 | general | `ses_e135546d5ffeGMYuEYdL1j4Tk9` | `01_cluster_tree_intent_map.md` | 已完成 |
| 星座 UI 审计 | general | `ses_e13553378ffebbGFr1Mp7s8FB2` | `02_constellation_audit.md` | 已完成 |
| 设计/工艺固化 | general | `ses_e13406fdaffeazSrspY6llz4uP` | 工艺锚点 11 + V1 计划 | 已完成 |
| V1 实现 | general | `ses_e1330e232ffe30Q1zcSYu7U6xY` | V1 UI + probe/REPORT | 已完成 |
| V1 独立验证 | general | `ses_e13171fa2ffekaaHfAK6z63WRp` | `03_independent_verification.md` | PASS |
| V2 设计 | general | `ses_e12057102ffedpbWME1fzfSU61` | `05_v2_design.md` + `06_v2_implementation_plan.md` | 已完成 |
| V2a 实现 | general | `ses_e11d37fa5ffeLNobh3Xa9cNfrq` | V2a UI/serve/HsgEntry/HsgButton/Cherry host | 已完成 |
| V2a 独立验证 | general | `ses_e11ac9001ffeiHXGlPKpgaGhnz` | `08_independent_verification.md` | PASS（P1 后） |
| V3 UI 设计 | general | `ses_e11513039ffeWKMc1J7cY5QluI` | `09_v3_ui_design.md` + `10_v3_ui_implementation_plan.md` | 已完成 |
| Homura/机械头重设计 | general | `ses_e11510ce6ffe9BYxnMZpqczBSC` | `11_homura_header_redesign.md` | 已完成（设计） |
| V3 实现 | general | `ses_e11358002ffeBp4ixgSeeEGtY6` | V3 三环 UI + HsgButton + probe/REPORT | 已完成（含预览 P1 修复） |
| V3 独立验证 | general | `ses_e110f4ec9ffexq4R1Q1mxBGo6h` | `12_independent_verification.md` | PASS（含预览连续性复验） |

## 关键决策登记

- V2a 被人类明确不批准；V3 回到 V1 三环，不再使用长条 trajectory。
- V3 单过滤：`all/current/open/unknown/closed`；`现状=open∪unknown`；非匹配灰显但不消失。
- V3 去校验：UI chrome 无证据/校验/oracle/audit/sha256/root；卷宗只保留必要信息 + 机械头后连续 18 行预览。
- V3 按钮：HsgButton 透明 icon + 待看数；阅读卷宗走 IDE；standalone disabled + 说明，不以复制冒充。
- V3 4 视图：全局/状态锚点/工艺锚点/其他锚点；无时间。
- Homura/机械头重设计结论：VSCI 内部保留，人类投影改 IRPSG；vNext 只加可选 `relations[]`；当前 anchor↔anchor 真实关系为 0，不伪造连线；全量改名/重钉 44 篇不默认做。
- V2b/Homura 契约未闭合；V3 完成 ≠ V2b ≠ 产品化闭合。

# BP-2 计划 · 索引（**不写产品码**）

> **状态**：**计划就绪；实现未开始**。门：V2=`awaiting_human`（public 零写入 ⇒ 契约未冻结）+ CP1 未二次登记 + `EUREKA_BRIDGE_SEMANTICS` 不存在 ⇒ `BLOCKED(gate)`。
> **本目录不含任何产品文件**；只含"将来怎么改、怎么测、怎么红、怎么退"。
> **决定 V3 摘要**：children 直连核；AEP 不暴露；`/healthz` 只读；`fencing_token` 可 `null+reason`；permission/question 501；新路由 `state/active/event/message?after_seq`；SSE = TX 顶层 + 桥帧头；默认 compat / native opt-in。

| 文件 | 内容 |
|---|---|
| `patch_plan.md` | 逐文件 + 逐区段的补丁计划（含行号、改动类型、令牌） |
| `test_plan.md` | 契约测试 / 断流重连 / after_seq / active set / 无双真相 / 兼容回归 |
| `redfirst_plan.md` | 每条判据的 RED/GREEN 两跑设计 + 反事实注入点 |
| `rollback.md` | 分组件回退与止损 |

## 开工前置（缺一即 `BLOCKED`）

| # | 门 | 现状 |
|---|---|---|
| G-A | `public/schema/terminal/**` 落盘（s0601 + Geass） | ❌ 未落盘 |
| G-B | `U0_kernel_adapter.pyi` 2.1.0 落盘 | ❌ 未落盘 |
| G-C | CP1 逐文件写面二次登记（本目录提案为输入） | ❌ 未登记 |
| G-D | `EUREKA_BRIDGE_SEMANTICS` 单点落点确认 | ❌ 不存在（B-7） |
| G-E | TX 实现可读 `confirmed_at`（TX-2/3） | ❌ 未实现 |
| G-F | 共享核/桥可用且**不重启** | ✅ 已由 ops 恢复（BP 只读使用；本批不实测） |

## 边界

- 不写 `public/**`、`.eureka/.anchors/**`、`current-note.md`、主锚、cherry、核源码。
- 不改 `_mk_mapped_event`（兼容面唯一信封瓶颈）；不改 `_handle_session_status`、`/healthz`、permission/question handler。
- 不建 children/list 代理、不建 `/aep/*`、不建第二表/第二库。

---
session_id: governance-submit-call-stall
status: OPEN
created_at: 2026-08-20
symptom: governance_submit 调用卡死，未明确卡在工具、桥接、请示渲染还是 wait 事务终态
---

# governance_submit 调用卡死：运行时调试记录（已闭合归档）

> **归档注记（2026-09-04 根目录 md 归档）**：本文件自工程根目录移入。本文件为现象侧记录，自身未形成根因结论；同期同现象（Case 6 治理链停滞，2026-08-20 同日）已由 debug-homura-fourth-call-stall.md 定位根因——anchor 上交 target 物理路径被 `_safe_ref()+".json"` 双重编码 → 写错/读错目标 → 约 5 分钟表面卡住并触发重复上交——并修复（`_validate_anchor_target` 入口校验强制逻辑 checkpoint_ref，106 tests 全绿）。S3a 8 Case 通过后至 S4.5 T1-T15 活测期治理链零复发。frontmatter `status: OPEN` 为原始记录时点，问题域已消化。归档保真，原文如下。

## 1. 现象

governance_submit 调用卡死。当前未修改业务逻辑，先用现有日志和事务账本定位请求停留层。

## 2. 可证伪假设

- H1：请求未到达 8770 桥接，卡在 custom tool fetch/工具注册/OpenCode 调用层。
- H2：请求到达桥接，但 submit_governance 在入口校验、持久化或发布治理 question 时阻塞。
- H3：submit 已完成，但 governance_question 未被 Cherry 收到或渲染，模型等待人类裁决。
- H4：wait=true 被错误用于等待人类裁决或执行终态，导致工具调用长时间不返回。
- H5：历史失败事务/重复 submission 残留造成幂等或事务状态等待。

## 3. 调试约束

- 证据收集阶段不修改业务逻辑。
- 若需要代码变更，首个 diff 只能是运行时插桩。
- 调试记录和插桩在用户确认前保留。

## 4. 当前交接状态

- 状态：进行中，待读取本次卡死对应的时间窗口、submission_id、session_id 和最后事件。
- 下一入口：读取 submission_events.jsonl、U1 events.jsonl、u0 bridge/cherry/opencode 日志，按时间线判断请求是否完成 submit、是否发布 question、是否进入 wait。

## 5. 最终结果

- 尚未形成根因结论。
- 尚未修改业务逻辑。

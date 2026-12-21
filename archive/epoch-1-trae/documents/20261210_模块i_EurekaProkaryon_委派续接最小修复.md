---
timestamp: "2026-12-12 00:10:00"
issue_id: "模块i-20261212-02"
status: "已完成"
related_files:
  - "d:/eureka_agent/modules/模块i_EurekaProkaryon/session/builtin_tools.py"
affected_modules: ["模块i_EurekaProkaryon"]
---

性质：**现状契约说明 / 0 字节空档补全**，非本日代码变更档（2026-12-10 原文件为 0 字节）；本日修复的真实变更档见 `20261212_模块i_委派续接与子会话可观测全面修复.md`。

# 委派续接最小修复（现状契约说明）

> 说明：本档原为 0 字节空档，本次按「委派续接与子会话可观测全面修复」批次补全，作为 task 委派续接的**现状契约说明**。本档不新增代码变更，仅记录既有契约；主变更见 `20261212_模块i_委派续接与子会话可观测全面修复.md`。**不涉及 `public/` 契约改动。**

## 一、当前契约（task 委派续接现状）

1. **`task_id` 续接**：`task` 工具接受可选 `task_id`（= 上次 task 返回的 `child_session_id`）。传则**复用同一 child**（保留前序 messages / tool outputs），不传则新建 child；`task_id` 优先，`subagent_type` **仅新建时生效**（续接不改 child 实际 agent/model）。
2. **终态续接 = 开新 run**：对已 `terminal` 的 child 使用 `task_id` 续接，**旧 terminal 记录只读不动**，新 prompt 在同一 child 上**开新 run**（新 terminal seq 严格前进；同一 child 累积多条 user message）。
3. **typed error 面**（续接路径）：仅
   - `task_resume_not_found`（`task_id` 不可用 / 读面失败，不静默新建）；
   - `task_resume_forbidden`（跨父续接，拒绝，不静默新建）；
   - `task_resume_failed`（`prompt` 续接失败）；
   以及参数面 `task_bad_arguments`（空 / 非字符串 `task_id`）。
4. **异步臂**：默认异步（`EUREKA_TASK_ASYNC_DEFAULT` 未关时）续接立即返回 `running`（content 带 `task_id`）并登记在途 child；同步臂阻塞等终态。

## 二、与本次主变更的关系

- 本文档记录的是**既有**续接契约（`test_task_resume.py` 覆盖）。
- 本次 `20261212` 主变更在此契约上补齐四层：P1 瞬态自动续推覆盖内核可用性码、P2 失败面进度遥测 + `resumable`/`resume_hint`、P3 只读工具 `task_status`、P4 task 文案明示「终态可续接 / 开新 run / 优先续接」。
- **边界**：两档均**不删改 `public/` 契约**。

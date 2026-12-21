---
session_id: provider-fetch-failed
status: CLOSED
timestamp: "2026-08-20"
closed_at: "2026-08-21"
---

# Debug Provider Fetch Failed（已闭合归档）

> **归档注记（2026-09-04 根目录 md 归档）**：本文件自工程根目录移入。自身 frontmatter 已记 CLOSED——根因=U0 bridge（8770）未运行致 Cherry `fetch failed`；修复=重启 bridge 后 Case 8 全链执行成功。归档保真，原文如下。

## 症状
Cherry 前端出现 `AI_ProviderSpecificError: fetch failed`，错误发生在 `AiSdkToChunkAdapter` 流处理阶段；同时用户报告无法连接到服务器。

## 可证伪假设
1. Electron 主进程/API Server 未启动，导致 Cherry 请求无法建立。
2. OpenCode 真实核 4096 未启动或已退出，导致 U0/Cherry 上游请求失败。
3. U0 bridge 未监听 8770，导致 EurekaAgentService 的桥接请求失败。
4. 请求已到达上游，但模型响应流在传输中断开，导致前端在 chunk 转换阶段报告 `fetch failed`。

## 证据计划
- 检查端口 5173、23334、4096、8770 的监听状态。
- 检查 dev 启动日志、Cherry 主进程日志、bridge/核日志。
- 对健康端点执行轻量请求，不发起内容生成请求。
- 在确认根因前不修改业务逻辑。

## 工程过程
- 已建立调试会话，未修改业务逻辑。
- 检查端口、Cherry 主进程日志、OpenCode 健康端点和 U0 bridge 治理端点。
- 确认 Cherry 失败请求的底层错误为 `ECONNREFUSED 127.0.0.1:8770`。
- 按既有启动方式启动 U0 bridge：`python -m 模块0_核适配层.u0_http_bridge`。
- 启动后验证 8770、4096、23334 监听状态及 `/api/governance/cross-section` 返回 200。

## 交接状态
- 状态：已闭合。
- 当前检查点：运行时服务已恢复；Case 8 在恢复后的 Cherry/真实核链路中成功执行（2026-08-21 14:16-14:17），锚点已对齐为 8 Case 全部通过；本调试会话关闭。
- 未闭合项：无（本调试会话范围）。GN-004 交付前审查为阶段级下一步，不属于本调试会话。

## 证据
- Cherry 日志记录：`Eureka invocation failed`，底层原因 `connect ECONNREFUSED 127.0.0.1:8770`。
- 重启前端口：23334/4096 可用，8770 未监听。
- 修复后端口：23334、4096、8770 均监听。
- 修复后治理健康端点：`GET /api/governance/cross-section` 返回 HTTP 200，内容为 `{"data":{"checkpoints":[]}}`。
- 修复后 Case 8 成功执行（submission `case8-anchor-test-20260821-01` execution_succeeded），详见 [20260821_模块3_S3aCase8通过_锚点对齐.md](file:///d:/eureka_agent/.trae/documents/20260821_模块3_S3aCase8通过_锚点对齐.md)。

## 假设判定
- H1 Electron/API Server 未启动：否定。23334 返回 HTTP 200。
- H2 OpenCode 核未启动：否定。4096 `/api/health` 返回 HTTP 200。
- H3 U0 bridge 未监听：确认。8770 原先无监听，Cherry 日志出现 ECONNREFUSED；已启动恢复。
- H4 模型流中途断开：否定。请求在到达模型流之前已因 8770 连接拒绝失败。

## 最终结果
- 根因：U0 bridge 进程未运行，导致 Cherry Eureka 请求在 `127.0.0.1:8770` 被拒绝，前端包装为 `AI_ProviderSpecificError: fetch failed`。
- 修复：启动 U0 bridge（`python -m 模块0_核适配层.u0_http_bridge`），8770 恢复；后续 Case 8 全链执行成功，用户已裁决 8 Case 通过。
- 清理说明：无调试插桩需要移除（本次未修改任何业务代码，仅恢复运行时进程）。bridge 为常驻运行时组件，保持运行。
- 调试会话标识：`provider-fetch-failed`（已闭合）。


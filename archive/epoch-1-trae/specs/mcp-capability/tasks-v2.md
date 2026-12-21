# MCP 全面增强（v2）· tasks

> 状态值：已闭合 / 未闭合 / 当前不可判定。与 `spec-v2.md` 同读。

## 1. 批次

| 批次 | 任务 | [P] | 状态 | 产出 |
|---|---|---|---|---|
| V2-B0 | 现场勘察 + spec-v2 + 变更档 | — | 已闭合 | `spec-v2.md` + 2 份变更档 |
| V2-B1 | K1 内容/序列化/artifact/通知/诊断/`mcp_status` | [P1] | 已闭合 | 核侧 + 测试 + 真实探针 |
| V2-B1 | F1 设置页自检/artifact 预览 | [P1] | 已闭合 | 主进程/渲染 + 测试 |
| V2-B1 | D 意图边界提示 | [P1] | 已闭合 | prompt_assembly + 测试 |
| V2-B2 | K2 resources/prompts + allowedAgents | [P2] | 已闭合 | 核侧 + API + 桥 + 测试 |
| V2-B2 | F2 设置页 resources/prompts + allowedAgents | [P2] | 已闭合 | UI + IPC + 测试 |
| V2-B3 | V3 API/UI 活测 | [P3] | 已闭合 | `test_reports/mcp/v2/ui/20261210_offset350_v2/**` |
| V2-B3 | V4 真实 deepseek-flash E2E | [P3] | 已闭合（R2；原 SB-B 已修正） | `test_reports/mcp/v2/real_provider/20261210_offset350_real_r2/**` |
| V2-B4 | GN-004 v2 独立观察 | — | 已补证（SB-B；R2 raw PASS；未重跑 GN-004） | `mcp-capability-v2-20261210` + `real_provider/20261210_offset350_real_r2` |
| V2-B5 | Wave C（OAuth/对外 server/多工作区/打包） | — | 未闭合（待人类裁决） | `current-note` / spec-v2 §1 Wave C |

## 2. 台账

| 阶段 | subagent_type | actual agent id | 第二落点 | 状态 |
|---|---|---|---|---|
| V2-K1 | general | `ses_da1b8b7b4ffey5XOPSxa85vhFE` | 本 tasks + 变更档 | 已完成 |
| V2-F1 | general | `ses_da1b888aaffeieQsl6ZuZ5TNtq` | 本 tasks + 变更档 | 已完成 |
| V2-D | general | `ses_da1b86ba1ffevL6FRU2GiNRFQ3` | 本 tasks + 证据 | 已完成 |
| V2-K2 | general | `ses_da1a0d632ffeZrSpc2VhgXl4ve` | 本 tasks + 变更档 | 已完成 |
| V2-F2 | general | `ses_da1a0af26ffevP3RT1GmoZuVmF` | 本 tasks + 变更档 | 已完成 |
| V2-V3/V4 | general | `ses_da3ccd040ffefB65X6b8FLhruN`（续接） | `test_reports/mcp/v2/**` | 已完成（PASS） |

## 3. 证据摘要

- 核 pytest：`99 passed`（v2 A+B）；桥 `59 passed`；前端 main `31` / renderer `51`。
- 真实 `server-everything`：AnyUrl/image/resource/structured/annotations 全 assertion=True；8 resources / 4 templates / 4 prompts。
- 真实 deepseek-flash：`mcp_status` ok（connected/16 tools/20 mcp_tools）+ `mcp__everything__echo` ok（marker）+ assistant DONE。
- UI：自检 `16/20/36`；resources/prompts read/get；allowedAgents 落盘；console MCP 错误 0。

## 4. 残余/偏离（显式）

- K1 为保持回归绿，同步更新 `test_task_bash.py` 工具面 exact-tuple 与 `test_mcp_dispatch.py` structuredContent 口径（同模块最小必要连带，已登记）。
- `contracts/architecture_contract@1.md` 15 工具与 `mcp_status` 16 存在文档漂移，待契约流程。
- K2 meta-tools 对「声明 capability 但无 handler」的服务器会暴露，调用期 typed 失败；未做调用期探活。
- V4 过程 PowerShell `ConvertFrom-Json` 错误曾回显 provider 配置（含 key）到终端一次，未写证据/未落盘；建议轮换 key。
- Wave C 未做：remote OAuth、eureka 对外 MCP server、多工作区、打包 `mcp` SDK。

## 5. GN-004 v2（2026-12-10）

- 结论：**SOFT_BLOCK（SB-B）**——旧 `real_provider/20261210_offset350_real/result.json` 保留 `verdict=FAIL`，而派生 `e2e_result.json` 声称 PASS；DONE 子判据 raw 缺失。功能主体（mcp_status + echo 3/3）证据扎实，非 HARD。
- 处置：V4 R2 重跑（`20261210_offset350_real_r2`），`limit=200`、raw messages poll01..08 落盘、assistant-only DONE、单一 verdict=PASS；`gzip-file-as-resource` 直连探针 PASS（artifact/无 base64）。旧目录加 `README_SB-B_historical.md` 标注器械假阴性。
- 其余观察：spec-v2 证据路径已修正；spec §2.6 fail-closed 已回写；module0 变更档 checkbox 已勾；`.eureka/mcp_artifacts` 为产品运行时数据目录（非 dev 写面，建议纳入运行时数据治理）；contracts 15 vs 16 工具漂移待 s0601；B4 真实通知/进度与 B8 真实受限 agent 过滤为残余。

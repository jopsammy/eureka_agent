# MCP 客户端能力 · tasks

> 执行面：批次 / [P] 组 / 三值状态 / 台账 / 顺序 / 回退点。
> 状态值：已闭合 / 未闭合 / 当前不可判定（不得降级为二值）。

## 1. 批次与 [P] 组

| 批次 | 任务 | [P] | 依赖 | 状态 | 产出 |
|---|---|---|---|---|---|
| B0 | 四锚 + 变更档 + AS 授权行 | — | — | 已闭合（主线程） | `spec/topology/tasks/checklist/note` + 2 份变更档 + `cherry-write-surface.md` AS |
| B1 | K 内核 MCP（K1–K5） | [P1] | B0 | 已闭合（核侧单测） | 核内 MCP + API + 桥 + 35 测试 PASS |
| B1 | F 前端管理面（F1–F5） | [P1] | B0、spec §4.3/4.4 | 已闭合（前端单测） | 设置页 MCP 区块 + IPC + 29 测试 PASS |
| B2 | V 集成与 MDLT | [P2] | B1 K/F 完成 | 已闭合（通道 A+B） | `test_reports/mcp/integration/**` + UI 证据 |
| B2 | V2 UI 活测（隔离实例） | [P2] | B2 V | 已闭合 | `test_reports/mcp/ui/20261210_offset350_ui_r2/**` |
| B3 | 缺陷回修（K/F 续接） | — | B2 | 已闭合 | UI 状态轮询修复 + 受限 agent MCP 可见性修复 |
| B4 | GN-004 独立观察 + 主线程收口 | — | B2/B3 | 已闭合（GN-004 CAUTION-PASS） | GN-004 反馈 + current-note + 四锚终态 |

## 2. 任务明细

### B0（主线程）
- [x] 缺口勘察（证据见 spec §1）
- [x] 人类裁决三项（内核原生 / 完整闭环 / 启用即全允许 + 显式页面）
- [x] 四锚创建
- [x] 变更档 `20261210_模块i_MCP客户端能力.md`
- [x] 变更档 `20261210_模块0_MCP桥接与设置页.md`
- [x] `cherry-write-surface.md` 追加 AS 行（逐文件列名）

### B1-K（叶 K）
- K1 `session/mcp_config.py`：schema 校验/读写/原子替换/路径解析；`contracts/mcp_config.schema.json`
- K1 `session/mcp_client.py`：stdio + remote（Streamable HTTP/SSE）客户端；`list_tools` / `call_tool`；超时；关闭回收
- K1 `session/mcp_hub.py`：进程内 hub（独立线程 + asyncio loop）、状态聚合、工具清单缓存、config apply/reload/test
- K2 `session/server.py`：主进程启动 hub、注入 `EUREKA_MCP_HUB_URL`、退出回收；`EUREKA_MCP_DISABLE=1` 关闭
- K2 `session/execution.py`：`_turn_system_and_tools` 追加 MCP 工具 spec（hub 不可用 → 无 MCP，不阻断）
- K2 `session/builtin_tools.py`：`dispatch_tool` 识别 `mcp__` 前缀并路由 hub；结果映射/错误码
- K3 `session/http_api.py`：`/api/mcp` GET/PUT、`/api/mcp/reload`、`/api/mcp/test`（not_ready 闸门前）
- K4 `modules/模块0_核适配层/u0_http_bridge.py`：`_MCP_ROUTES` + dispatch 尾部 + 代理 handler
- K5 测试：`session/test_mcp_config.py`、`test_mcp_client.py`（fake stdio/HTTP server）、`test_mcp_dispatch.py`、`test_mcp_api.py`、桥测试追加
- 证据：pytest 命令 + 结果；进程回收清单；无可见窗证据

### B1-F（叶 F）
- F1 `cherry-studio-v1.9/src/main/services/EurekaMcpService.ts`（新）：桥客户端（`resolveBridgeBaseUrl` + `eurekaLocalFetch`）、IPC 字面量通道、类型、`registerIpcHandlers`
- F1 `src/main/ipc.ts`：import + 注册行
- F2 `src/preload/index.ts`：`eurekaMcp` 命名空间（get/put/reload/test）+ type import
- F3 `R/pages/settings/EurekaConfigSettings.tsx`：MCP 服务器 SettingGroup（列表/开关/添加/编辑/删除/测试/保存/重载/状态/工具数）
- F4 i18n 三语：`settings.eureka.mcp.*` 追加 key
- F5 测试：`src/main/services/__tests__/EurekaMcpService.test.ts`（新）；`R/pages/settings/__tests__/eurekaMcpSettings.test.ts`（新，纯逻辑）
- 证据：typecheck + 测试命令/结果；UI 机判锚清单

### B2-V（叶 V）
- 建 MDLT recipe/manifest（真实核 + 桥 + fake stdio MCP server + agent prompt 调用）
- 跑 P0–P3，落 run-scoped 证据
- UI 活测：设置页打开、添加/启用/测试/保存/重载、工具显示
- 结论四值归并；缺陷清单（回派 K/F）

### B4（主线程 + GN-004）
- `governance_submit(submission_type='GN-004')` 独立观察
- 更新 `current-note.md` 七字段（主线程）
- 四锚终态 + 变更档结果章节

## 3. Subagent 执行台账

| 阶段标签 | [P]组 | subagent_type | 预期产物 | actual agent id | 第二落点 | 组级包 / owner | 失败回退点 | 状态 |
|---|---|---|---|---|---|---|---|---|
| B1-K | P1 | general | 核内 MCP + API + 桥 + 测试 | `ses_da3f9e648ffekDjbc41QrwVolO` | 本 `tasks.md` + 变更档 | — | R1/R2 | 已完成（35+35 测试 PASS） |
| B1-F | P1 | general | 设置页 MCP + IPC + 测试 | `ses_da3f993e6ffeuW1NwWnLMZRd3h` | 本 `tasks.md` + 变更档 | — | R3 | 已完成（29 测试 PASS） |
| B2-V | P2 | general | MDLT 证据 + 缺陷清单 | `ses_da3e19315ffeuM6Ci2NbVadDlu` | `test_reports/mcp/integration/**` | — | R4 | 已完成（核心 E2E PASS；UI BLOCKED 转 V2） |
| B2-V2 | P2 | general | UI 活测（隔离实例 CDP） | `ses_da3ccd040ffefB65X6b8FLhruN` | `test_reports/mcp/ui/**` | — | R4 | 已完成（r2 PASS） |
| B3-K | — | general | 受限 agent MCP 可见性修复 | `ses_da3f9e648ffekDjbc41QrwVolO`（续接） | 本 `tasks.md` + 变更档 | — | R1 | 已完成（38 passed） |
| B3-F | — | general | UI 有界轮询修复 | `ses_da3f993e6ffeuW1NwWnLMZRd3h`（续接） | 本 `tasks.md` + 变更档 | — | R3 | 已完成（28+10 passed） |
| B4-G | — | GN-004 | 独立观察反馈 | `ses_izae4ou6xnfozqt7pa4dyvyl`（治理事务 `mcp-capability-20261210`；治理会话 `ses_da40cfbb1ffedk7fNoxG5Ybu8W`） | 本 `tasks.md` | — | 不闭合 | 已完成（CAUTION-PASS） |

## 4. 顺序与回退

- 顺序：B0 → (B1-K ∥ B1-F) → B2-V → B3（如需）→ B4。
- 回退：见 `topology.md §5`（R0–R4）。任何 BLOCKED/UNDECIDABLE 显式登记，不冒充 PASS。
- 跨叶冲突：K/F 文件不重叠；若发现重叠或契约漂移，停手回主线程裁决。

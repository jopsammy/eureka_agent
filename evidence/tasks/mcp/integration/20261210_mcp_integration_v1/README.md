# MCP 客户端能力 · 集成与 MDLT 活测（叶 V）· 2026-12-10

- 任务：`mcp-capability` / B2-V（spec §6 A7/A8/A9，checklist C6/C7）
- 角色：叶 V（集成与 MDLT 活测叶；只读产品代码 + 写 `test_reports/mcp/integration/**`，不改产品代码）
- 边界遵守：未改产品代码 / `public/**` / `.eureka/**` / cherry / `.trae/**`；未启动/重启/杀共享核或桥；测试进程均自起、offset/随机端口、按自身 PID 精确回收。
- 四锚已读：`spec.md / topology.md / tasks.md / checklist.md`（`.trae/specs/mcp-capability/`，首个实质动作前逐份读原文）。

## 结论（四值，不压扁）

| 项 | 值 | 依据 |
|---|---|---|
| 通道 A · 核 pytest | **PASS** | 35 passed（outputs/pytest_kernel_mcp.txt） |
| 通道 A · 桥 pytest | **PASS** | 35 passed（outputs/pytest_bridge_mcp.txt） |
| 通道 A · 前端 main | **PASS** | 10 passed（outputs/frontend_main.txt） |
| 通道 A · 前端 renderer | **PASS** | 19 passed（outputs/frontend_renderer.txt） |
| 通道 B · 核心 E2E（真实核+hub+真实 stdio MCP+真实 agent 调用+事件流） | **PASS** | result.json / outputs/sse_raw.txt |
| 桥 `/api/mcp` 经真实桥可达 | **PASS** | outputs/bridge_result.json |
| 进程卫生（无残留 / 无可见窗） | **PASS** | result.json shutdown；windows=0 |
| UI 活测（设置页点选） | **BLOCKED(ui_live_not_started)** | preload/main 改动需 dev 重启；未起新实例 |

不宣称产品闭合；闭合由主线程 / 人类裁。

## 通道 B 实际观察（核心）

真实进程栈：`session/server.py`（自动启动 MCP hub）→ 真实 `fake_stdio_server.py`（stdio MCP）→ 确定性 fake OpenAI provider（`fake_provider_mcp.py`，替身仅模型面；MCP 全链为真实进程）。

1. 模型工具面确实注入了 `mcp__*`：首个 provider 请求携带 19 个工具，其中 4 个 MCP 工具
   `mcp__fakemcp__add / __echo / __fail / __slow`，`echo` 的 spec 带
   `[MCP:fakemcp] Echo the given text back.` 与 `{"text": string, required}` schema
   （provider_requests.jsonl 第 0 条）。
2. agent 真实调用：事件流 `seq=4 type=tool.call name="mcp__fakemcp__echo"`
   `arguments={"text": "... MCP_E2E_MARKER_42"}`（durable=true）。
3. 结果回填模型：`seq=5 type=tool.result name="mcp__fakemcp__echo" ok=true`
   `content="Please call the MCP echo tool now: echo this marker MCP_E2E_MARKER_42"`
   （causation_id = 该 tool.call 事件）。
4. 模型第二轮（role=tool）返回 `MCP-ECHO-DONE`，会话收口（final_text_seen=true）。
5. 失败映射副证据：另一跑中 fake provider 选中 `add` 且参数不匹配，服务端返回 isError，
   事件 `ok=false`、`error_code=mcp_tool_error`、content 为 pydantic 校验错误
   （outputs/attempt_toolerror_mapping.json）——错误路径映射正确。

## 桥（`/api/mcp`）可达（真实桥 handler，受限隔离）

`drive_bridge.py` 以 `EUREKA_KERNEL_BACKEND=prokaryon` + `EUREKA_KERNEL_BASE_URL=<测试核>` 导入**真实** `_BridgeHandler`，在临时回环端口起服务（不带 standalone launcher 的治理接线 / guard / sidecar / token，不触碰共享桥）：

- `GET /api/mcp` 经桥 == 直连核（`get_match=true`，server `fakemcp` connected，tools echo/add/slow/fail）。
- `POST /api/mcp/reload` 200；`POST /api/mcp/test` 200 `ok=true`（tools 含 echo）；`PUT /api/mcp` 200（同配置幂等回写）。

## 进程卫生

- 内核 38072、MCP 子进程 37732（运行时存活）、shard 子进程若干；退出后全部 `alive=false`，`all_reaped=true`。
- 可见窗：内核 0 / MCP 子进程 0（`EnumWindows`+`IsWindowVisible` 按 PID 统计）。
- 关闭：先尝试 `CTRL_BREAK_EVENT`；因测试内核以 `CREATE_NO_WINDOW` 无控制台启动，SIGBREAK 未投递（`graceful_exit_observed=false`），改用**自身 PID 树**精确终止（`fallback_precise_pid_tree_kill=true`），验证无残留。
- 未被杀/未受影响：共享核、共享桥、他人实例（未触碰）。

## UI（只读静态 + 通道 A 逻辑测试）

预加载/主进程改动需 dev 重启方生效，旧实例通常不算；本轮未起新实例 → **BLOCKED(ui_live_not_started)**。只读静态核验齐全：

- `src/main/services/EurekaMcpService.ts` 存在；`ipc.ts` 第 65 行 import、第 1131 行 `registerIpcHandlers()`。
- `preload/index.ts` `eurekaMcp: { get/put/reload/test }`（字面量通道，未动 `IpcChannel`）。
- `EurekaConfigSettings.tsx` 第 1661 行挂载 `<EurekaMcpSettings />`；`data-eureka-mcp-*` 机判锚 37 处 / 36 个唯一锚。
- i18n 三语 `settings.eureka.mcp.*` 各 8 条 key（zh-cn / en-us / zh-tw）。
- 前端逻辑测试 main 10 / renderer 19 全 PASS（通道 A 重跑）。

人类可复现步骤（如需 UI 活测）：按 §4.15 领 offset（避开 1–10 保留段），`EUREKA_SPECTRUM_OFFSET=<N>` 起 dev，等 `/healthz` 与窗口就绪，CDP 连 `9333+N`，打开设置 → eureka 设置页 → 找到 `data-eureka-mcp-root` 区块，添加 `fakemcp`（local，command=python fake_stdio_server.py）、启用、测试连接、保存/重载；操作后 `data-eureka-mcp-status` / 行 `data-state` 应为 connected。退出按自身 PID 树精确回收。

## 缺陷清单

无产品缺陷。两点观察（非红，供主线程/文档裁量）：

1. **快照工具名 vs 注入工具名口径**：`GET /api/mcp` 的 `servers[].status.tools[].name` 返回**原始名**（`echo`）；模型面注入名是**命名空间名**（`mcp__fakemcp__echo`）。与 spec §4.3 / §4.2 分别自洽，但消费者（尤其 UI）若把快照 tools 当“可调用名”会不一致。建议在契约/文档显式说明二者映射（`mcp__<server>__<tool>`）。非行为缺陷。
2. **prompt 返回 202（异步受理）**：E2E 经事件流回放确认收口；记录以便消费方知悉 prompt 的异步语义（非缺陷）。

## 残余风险

- UI 活测未做（BLOCKED），渲染/交互仅纯逻辑 + 静态锚；真实点选未证。
- 使用确定性 fake provider（模型面替身）；未用真实 `deepseek-flash` 驱动，故“真实模型的工具选择行为”未覆盖；MCP 执行链本身为真实进程。
- remote（Streamable HTTP/SSE）MCP 仅通道 A（fake HTTP）覆盖，未纳入本次 live E2E。
- 优雅关停 `hub.stop()` 经 SIGBREAK 回收路径未在本 harness 直接触发（无控制台）；以自身 PID 树终止证明“无残留”，但“优雅回收机制”本身属 UNDECIDABLE。

## 需要主线程裁决

1. A8/C7 是否接受“确定性 fake provider + 真实核/桥/MCP”作为端到端闭合（否则需真实 `deepseek-flash` 复跑）。
2. UI 活测是否允许以 `BLOCKED(ui_live_not_started)` 收，后续并入 F44-O/独立 UI 轮次。
3. 快照工具名 vs 注入名口径是否补文档澄清（非契约变更）。

## 证据文件

- `result.json`（核心 E2E 全量）、`manifest.json`、`commands.txt`
- `outputs/sse_raw.txt`（tool.call/tool.result 原始帧）、`provider_requests.jsonl`（模型看到的工具面 + 回填）
- `outputs/bridge_result.json`（桥 GET/reload/test/PUT）
- `outputs/pytest_kernel_mcp.txt` / `pytest_bridge_mcp.txt` / `frontend_main.txt` / `frontend_renderer.txt`
- `outputs/attempt_toolerror_mapping.json`（isError→mcp_tool_error 副证据）
- 脚本：`drive_e2e.py` / `drive_bridge.py` / `fake_provider_mcp.py` / `run_frontend_tests.py`

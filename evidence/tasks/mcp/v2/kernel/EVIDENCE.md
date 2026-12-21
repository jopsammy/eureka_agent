# MCP v2 · Wave A 内核侧测试证据（K1 叶）

- 日期：2026-12-10
- 范围：`mcp_client.py` / `mcp_hub.py` / `builtin_tools.py` / `http_api.py` / `u0_http_bridge.py` + fake v2 server + 测试。
- 环境：Windows；`EUREKA_TEST_WHOLE_WALL_S=400`（conftest 代码级时间墙）；不启动真实核/实例。

## 1. pytest 结果

| 套件 | 结果 |
|---|---|
| `test_mcp_api` + `test_mcp_client` + `test_mcp_config` + `test_mcp_dispatch` + `test_mcp_restricted` + `test_mcp_v2` + `test_mcp_v2_hub` | **64 passed** |
| `模块0_核适配层/test_mcp_bridge_routes.py` | **10 passed** |
| `test_context_usage_contract` + `test_f45_p3_bridge_agent`（冻结路由表） | **43 passed** |
| `test_task_bash` + `test_agent_api` + `test_governance_file_tools` + `test_builtin_tools_agent` | **93 passed** |

覆盖判据（spec-v2 §3）：
- B1 AnyUrl/resource_link/image 可 JSON 序列化，hub `/call` 不抛 TypeError。
- B2 图片/audio/blob 落 artifact；模型 content 不含 base64；artifact GET 可读（hub + 核 + 桥）。
- B3 structuredContent/annotations 保留；text 截断有标记。
- B4 `tools/list_changed` 缓存失效并重拉；progress/logging 入有界日志；长调用 progress 续期不误超时。
- B5 `/api/mcp/diagnostics` 200；`mcp_status` 可调用且返回状态。

## 2. 真实 server-everything 探针

- 脚本：`probe_server_everything.py`；证据：`probe_server_everything.json`。
- 子进程：短命 `node server-everything`（stdio），`open_client` 上下文退出回收；artifact 落临时目录（不写真实 `.eureka`）。
- 结果（16 工具）：`assertions` 全部 True —— AnyUrl 两工具不抛、image→1 artifact 且 content 无 base64、structuredContent 存在、annotations 存在。

## 3. 残余（不宣称全局闭合）

- Wave B（resources/prompts meta-tools + allowedAgents）：未做，已留扩展点（`runtime.capabilities` / `_rebuild_tool_index` 注入位 / 资源列表变更通知位）。
- 意图边界提示（`prompt_assembly`）：由 D 叶承担。
- `contracts/architecture_contract@1.md` 15 工具口径与新增 `mcp_status`（16）文档漂移：contracts/ 不在本叶写面，未改，登记残余。

---

# MCP v2 · Wave B 内核侧测试证据（K2 叶）

- 日期：2026-12-10
- 范围：`mcp_client.py`（resources/prompts）/ `mcp_hub.py`（meta-tools + allowedAgents + 新内部端点）/ `mcp_config.py`（allowedAgents 校验）/ `builtin_tools.py`（dispatch 带 agent）/ `execution.py`（`/tools?agent=` + per-agent 缓存）/ `http_api.py`（4 新 API 路由）/ `u0_http_bridge.py`（add-only 4 路由）+ fake v2 server 能力开关 + 测试。

## 4. pytest 结果（Wave B）

| 套件 | 结果 |
|---|---|
| `test_mcp_config/client/api/dispatch/restricted/v2/v2_hub`（K1）+ `test_mcp_v2b` + `test_mcp_v2b_hub`（新增，含 allowedAgents 配置校验） | **99 passed** |
| `模块0_核适配层/test_mcp_bridge_routes.py`（新增 6 案：4 路由 + dispatch + 409 透传） | **16 passed** |
| `test_context_usage_contract` + `test_f45_p3_bridge_agent`（冻结路由表） | **43 passed** |

覆盖判据（spec-v2 §3 / tasks）：
- B7 resources/prompts 四 meta 工具按 capability 出现；capability 缺失（fake_v2 `FAKE_V2_NO_*`）不出现；命名冲突 `__2`/`__3`；meta 调用归一化（text 内联 / blob 落 artifact）。
- B8 `allowedAgents`：`[]` 全允许；显式 `["eureka"]` 时 eureka 可见/可调、general 与匿名不可见（`/tools?agent=`）且调用被拒（`mcp_not_allowed_for_agent`）；工具缓存按 agent 隔离。
- 内部端点：`GET /servers/<id>/resources`（resources/templates/capabilities）、`POST /resources/read`、`GET /prompts`、`POST /prompts/get`；未连接 404、capability 缺失 409；核 `/api/mcp/servers/<id>/...` 与桥 add-only 代理；hub 不可用 503。

## 5. 真实 server-everything 探针（Wave B）

- 脚本：`probe_server_everything_v2b.py`；证据：`probe_server_everything_v2b.json`。
- 子进程：短命 `node server-everything`（stdio），`open_client` 上下文退出回收；artifact 落临时目录。
- 结果：8 resources / 4 templates / 4 prompts；`list_resources` JSON 安全；`read_resource` 首个文本资源 2020 字符；`get_prompt(simple-prompt)` 归一为 `[user] ...`。`assertions` 全部 True。

## 6. Wave B 残余

- UI 资源/提示浏览（spec-v2 Wave B §10）：不在本叶写面，登记残余。
- 生产 FastMCP 服务器若「声明 capability 但无资源 handler」会暴露必然失败的 meta-tools（capability 语义由服务端负责；本叶按 initialize 声明暴露，未做调用期探活）。
- 意图边界提示（`prompt_assembly`）：由 D 叶承担，未改。

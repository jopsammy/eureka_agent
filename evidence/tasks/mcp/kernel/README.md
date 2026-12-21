# MCP 内核能力 · 证据（K5）

> 叶 K：Eureka Prokaryon 内核原生 MCP 客户端 + U0 桥接通。
> 人类 2026-12-10 裁决：内核原生 / 客户端完整闭环 / 启用即全允许。
> 环境：见 `env.txt`（Python 3.13.5 / mcp SDK 1.29.0 / win32）。

## 1. 交付文件

新增：
- `modules/模块i_EurekaProkaryon/session/mcp_config.py`
- `modules/模块i_EurekaProkaryon/session/mcp_client.py`
- `modules/模块i_EurekaProkaryon/session/mcp_hub.py`
- `modules/模块i_EurekaProkaryon/contracts/mcp_config.schema.json`
- `modules/模块i_EurekaProkaryon/session/mcp_test_servers/fake_stdio_server.py`
- `modules/模块i_EurekaProkaryon/session/mcp_test_servers/fake_streamable_http_server.py`
- `modules/模块i_EurekaProkaryon/session/test_mcp_config.py`
- `modules/模块i_EurekaProkaryon/session/test_mcp_client.py`
- `modules/模块i_EurekaProkaryon/session/test_mcp_dispatch.py`
- `modules/模块i_EurekaProkaryon/session/test_mcp_api.py`
- `modules/模块0_核适配层/test_mcp_bridge_routes.py`

改动（限定区段）：
- `session/server.py`：main 内 hub 启停 + `EUREKA_MCP_HUB_URL` 注入 + `EUREKA_MCP_DISABLE`。
- `session/execution.py`：`_turn_system_and_tools` 追加 MCP spec（hub 不可用不阻断）。
- `session/builtin_tools.py`：`dispatch_tool` 前置 `mcp__` 分支 + `_run_mcp_tool` helper。
- `session/http_api.py`：`/api/mcp*` 路由（not_ready 闸门之前）+ hub 转发 handler。
- `modules/模块0_核适配层/u0_http_bridge.py`：`_MCP_ROUTES` + dispatch 尾部 + 代理 handler（add-only）。

## 2. 测试命令与结果

单文件：

| 文件 | 命令 | 结果 |
|---|---|---|
| 配置 | `python -m pytest modules/模块i_EurekaProkaryon/session/test_mcp_config.py -q` | 13 passed（`pytest_config.txt`） |
| 客户端 | `... test_mcp_client.py -q` | 7 passed, 2 warnings（`pytest_client.txt`；warning = SDK 对 `streamablehttp_client` 的自弃用提示，非失败） |
| 注入/dispatch | `... test_mcp_dispatch.py -q` | 10 passed（`pytest_dispatch.txt`） |
| 内核 API | `... test_mcp_api.py -q` | 5 passed（`pytest_api.txt`） |
| 受限重建 | `... test_mcp_restricted.py -q` | 3 passed（受限 agent 保留 MCP；无 MCP 与旧行为一致） |
| 桥 | `python -m pytest "modules/模块0_核适配层/test_mcp_bridge_routes.py" -q` | 7 passed（`pytest_bridge.txt`） |

合并：`python -m pytest .../test_mcp_config.py .../test_mcp_client.py .../test_mcp_dispatch.py .../test_mcp_api.py .../test_mcp_restricted.py -q`
→ **38 passed, 2 warnings in 17.90s**（`pytest_mcp_all_restricted.txt`）。
受限重建收口定向跑：`test_mcp_dispatch.py + test_mcp_restricted.py + test_execution.py`
→ **34 passed in 7.60s**（`pytest_restricted_fix.txt`）。

回归（A10，不改变既有工具面语义）：
- `test_web_tools.py / test_search_tools.py / test_local_chat_sidecar.py / test_question_specialization.py / test_governance_file_tools.py / test_tool_specs_discoverability.py / test_a1_model.py / test_execution.py`
  → **227 passed in 25.18s**（`pytest_regression.txt`）。
- 桥回归 `test_f45_p3_bridge_agent.py` → **28 passed in 0.57s**（`pytest_bridge_regression.txt`）。

## 3. 验收映射（核侧部分）

| 判据 | 覆盖测试 | 结论 |
|---|---|---|
| A1 配置读写（缺省/合法/非法/原子写/路径覆盖） | `test_mcp_config.py` | PASS |
| A2 stdio initialize/list/call/超时/进程回收 | `test_mcp_client.py`（真实 FastMCP server + PID file） | PASS |
| A3 remote Streamable HTTP（JSON 与 SSE 响应） | `test_mcp_client.py[test_remote_streamable_http]` | PASS |
| A4 工具注入（enabled 出现；disabled/故障不出现） | `test_mcp_dispatch.py` | PASS |
| A5 调用路由（成功/工具错误/超时/未知） | `test_mcp_dispatch.py`（含 `__fail` isError→`mcp_tool_error`）+ `test_mcp_client.py`（超时） | PASS |
| A6 内核 API + 桥（GET/PUT/reload/test） | `test_mcp_api.py` + `test_mcp_bridge_routes.py` | PASS |
| A9 进程卫生（无残留 / 无可见窗） | `pid_reaping_probe.txt` + `residual_processes.txt`；SDK 设置 `CREATE_NO_WINDOW` + Job Object（见 §5） | PASS（核侧证据） |
| A10 既有工具不回归 | `pytest_regression.txt` / `pytest_bridge_regression.txt` | PASS |

## 4. 进程回收证据

`pid_reaping_probe.txt`：

```
child_pid 8096
alive_while_connected True
alive_after_close False
```

全部测试跑完后复查（`residual_processes.txt`）：无残留 fake MCP python 进程。

## 5. 关键实现事实

- stdio 走官方 `mcp.client.stdio.stdio_client`；SDK（win32 utilities）对子进程设置
  `CREATE_NO_WINDOW` 并加入 Job Object —— 无可见窗 + 进程树精确回收，未按名 kill。
- remote：先 `streamablehttp_client`，失败回退 `sse_client`；`headers` 透传。
- loopback URL 的 httpx 客户端 `trust_env=False`（本机 Windows 系统代理 `127.0.0.1:7890`
  会把回环请求转出 502）；真实远端保留 `trust_env` 以沿用既有代理配置。
- `tools/list` 处理 `nextCursor` 分页；`tools/call` 超时取 `server.timeout`；每 server 一把
  asyncio 锁串行调用。
- 工具名：`mcp__<server>__<tool>`，非 `[A-Za-z0-9_-]` 替换 `_`；>64 追加 8 位 sha1；hub 保留
  sanitized→原始映射，dispatch 经 hub 还原原始名。
- hub：独立线程 + asyncio loop；内部 `ThreadingHTTPServer` 绑 `127.0.0.1:0`；
  `EUREKA_MCP_DISABLE=1/true/yes/on` → 不启动（`disable_probe.txt`：`disabled -> None`）。
- 启动顺序：main 在 `build_runtime`（pool spawn）之前启动 hub 并写 `os.environ`，
  pool `_worker_environment` 复制 `os.environ`，shard 自动获得 hub URL。

## 6. 残余风险 / 未闭合

- **MCP dispatch 绕过运行时 allowed-tool 子集**：`dispatch_tool` 对 `mcp__` 前缀在
  `_effective_allowed_tool_names` 之前拦截；启用即全允许语义下一致，但对“显式受限
  allowed_tools 的自定义 agent”，MCP 工具仍可调用（需主线程裁决是否收紧）。
- **受限工具 agent 的 MCP spec（已收口）**：`_run_turn_model_inner` 在 allowed 过滤后
  调用 `_append_mcp_tool_specs(tools)`，受限 agent 现可见并可调用 MCP 工具；无 MCP 时
  工具面与旧行为逐字一致（`test_mcp_restricted.py`）。边界：allowed 过滤后为空且无 MCP
  仍为 `None`（沿用既有 None 语义，未强行造空列表）。
- remote 使用 SDK 1.29 的 `streamablehttp_client`（已标 deprecated 的包装，功能正常）；
  未来 SDK 移除该符号时需迁到 `streamable_http_client(http_client=...)`。
- 配置写入 `<repo_root>/.eureka/config/mcp.json`（`.eureka/**` 受控区，人类 2026-12-10 授权）。
- hub 内部 HTTP 仅绑 loopback、无鉴权 —— 与核既有 localhost 管理面同一信任边界。
- A7（前端）/ A8（端到端 MDLT）属叶 F / 叶 V，不在本叶范围；本叶未宣称这两项。

BLOCKED / UNDECIDABLE：**无**（核侧）。

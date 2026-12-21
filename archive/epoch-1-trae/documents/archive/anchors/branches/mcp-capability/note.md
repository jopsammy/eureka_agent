# MCP 客户端能力 · note

> 交接锚点（不是第五锚）。记录过程 / 状态 / 结果与关键裁决，供跨断面续接。

## 1. 工程过程

1. 2026-12-10：主线程完成缺口勘察（Prokaryon 核静态工具面 / 桥无 MCP / Cherry UI 有 MCP 服务但 eureka 运行时未消费；唯一 MCP 痕迹是 Exa/Parallel 搜索 HTTP 端点）。
2. 人类裁决三项：内核原生 / 客户端完整闭环 / 启用即全允许 + 设置页显式管理。
3. 创建四锚（spec/topology/tasks/checklist）+ 本 note；待写两份变更档与 AS 授权行。

## 2. 交接状态

- 当前批次：B4 收口（GN-004 已 CAUTION-PASS）。
- 状态：program-level 已闭合（通道 A/B + UI 活测 PASS；人类活测/签收未发生）。
- 下一动作：人类在 GUI 设置 → Eureka → MCP 服务器页实测；可选真实 deepseek-flash 复跑/remote 类型/打包 SDK 入库另案。
- 关键观察（GN-004）：受限 `allowed_tools` agent 仍可调用 MCP（与「启用即全允许」裁决一致，属治理边界扩张，需人类知悉）；文档元数据已回填；真实 provider/优雅关机/打包为已披露残余。

## 3. 关键决策与理由

- **内核原生**：eureka 的能力归核内；TUI/无 UI 也可用；治理边界不跨进程。代价：与 Cherry `MCPService` 不共用，需自实现客户端。
- **项目级配置 `.eureka/config/mcp.json`**：与现有 eureka 设置页的写面一致；内核为唯一写者（GUI 经桥），避免多写者竞态。
- **启用即全允许**：遵从人类裁决，不引入逐工具审批；服务器级 enabled 是唯一开关。安全性由项目文件权限 + 启用显式化 + 事件留痕承担。
- **不动 Cherry `/settings/mcp`**：那是 Cherry 基底自己的 MCP 管理（Redux + MCPService），eureka 运行时不消费；新页面放在 eureka 设置页内，避免双源。
- **首版不做 OAuth/resources/prompts/server 暴露**：先闭合工具调用主路径，其余登记为后续。

## 4. 未闭合项 / 风险

- 官方 `mcp` Python SDK 需在 kernel Python 环境可用；打包（F44-E）时依赖入库是后续项。SDK 缺失时显式 `mcp_sdk_missing`，不静默。
- remote OAuth、MCP resources/prompts、对外 MCP server 暴露：首版不做。
- 多工作区/多项目 MCP 配置隔离：首版为内核实例级 `repo_root` 配置；per-session workspace 隔离为后续。
- Cherry 写面需 AS 行先落；未落前 F 叶不得开工。
- 工具名冲突/超长需 sanitize + 去重；映射由 hub 保存。

## 5. 接续入口

- 技术契约：`spec.md §4`。
- 调度：`topology.md §3/§4`。
- 台账：`tasks.md §3`。
- 验收：`checklist.md §1/§5`。
- 变更档：`.trae/documents/20261210_模块i_MCP客户端能力.md`、`.trae/documents/20261210_模块0_MCP桥接与设置页.md`。

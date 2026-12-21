## 2026-10-20 — f27 IPC 契约 · `subagent_cluster_actions` 1.0.0（新增）

> 依据：f27 集群树 F3/F4（终止 + 可选上级留言）；人类 2026-10-20 批准 f27 IPC 1.0.0；执行 = Geass contract `f27-cluster-ipc-v1.0.0-20261020b`（`execution_succeeded`）；变更档 = `.trae/documents/20261021_模块0_f27技术收尾节点动作与基准.md`。

| 文件 | 版本 | 变更内容 | 变更原因 | 影响范围 |
|------|------|---------|---------|---------|
| `subagent_cluster_actions.schema.json` | **1.0.0（新增）** | 集群树节点动作载荷：终止请求 `{sessionId, scope: node|subtree, actorSessionId}`、终止响应 `{ok, state, reason?, scope}`；上级留言请求 `{parentSessionId, text, actorSessionId}`、响应 `{delivered, reason?: empty|unresolved|bridge-error}`。 | f27 WP-D 需要唯一冻结载荷；此前终止/留言只在实现内约定，渲染层与主进程易漂移。 | **新增契约面**：f27 渲染层 hook / 主进程 `terminateClusterNode` / `sendClusterParentMessage`；F34-E 复用终止原语。无既有依赖方破坏。 |

### 兼容性

- 新增契约面，无既有字段删除/类型变更；`actorSessionId` 为 §5.5 越权闸门必需字段。
- 文件：`public/schema/subagent/subagent_cluster_actions.schema.json`，9152B，md5 `15da14ee1051096696ad2306fc7579b5`。

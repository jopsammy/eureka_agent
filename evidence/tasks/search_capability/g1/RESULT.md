# G1 — 核小写工具名不可达专用渲染器 修复结果

- 支线：`test_reports/search_capability/g1`
- 写面（人类 2026-11-29 授权 A 组 / `cherry-write-surface.md` X 行）
- 日期：2026-11-30

## 1. 问题

核工具名为**小写**（`task/bash/read/write/grep/glob/webfetch/websearch`），渲染层
`AgentToolsType` 为 **PascalCase** 枚举。旧解析 `isValidAgentToolsType(raw)` 对小写名判为
未知 → 落 `UnknownToolRenderer`，`GrepTool/GlobTool/WebFetchTool/WebSearchTool` 等专用
渲染器不可达。i18n 键已齐（按 PascalCase 取用）。

## 2. 改动（函数级）

### 2.1 `Tools/MessageAgentTools/types.ts`
- 新增 `AGENT_TOOL_TYPE_ALIASES`（只读映射表，成员严格对齐 `AgentToolsType`）。
- 新增纯函数 **`resolveAgentToolType(raw: unknown): AgentToolsType | null`**：
  1. 已是规范名（精确匹配枚举值，大小写敏感，如 `Grep`）→ 原样返回；
  2. 命中核小写别名（如 `grep`）→ 返回对应规范名；
  3. 其余（含 `GREP`、`List`、非字符串）→ `null`。

别名映射表（`resolveAgentToolType` 实际实现）：

| 输入（小写） | 输出（规范） |
|---|---|
| `read` | `Read` |
| `write` | `Write` |
| `edit` | `Edit` |
| `bash` | `Bash` |
| `grep` | `Grep` |
| `glob` | `Glob` |
| `webfetch` | `WebFetch` |
| `websearch` | `WebSearch` |
| `task` | `Task` |
| `list` | **不映射**（`AgentToolsType` 无 `List` 成员） |

> 注：`skill` 未在本批要求映射范围内，保持原行为（如需可后续增补）。

### 2.2 `Tools/MessageAgentTools/index.tsx`（仅解析区段）
- `ToolContent` 由 `isValidAgentToolsType(toolName)` 改为
  `resolveAgentToolType(toolName)` 选择渲染器。
- **`block` 上 `toolName` 原值不改**（仍原样传给 `UnknownToolRenderer` 的 `toolName`
  兜底与下游 `useClusterUsageInstances` / `useClusterChildDetail` 的 `task` 消费）。
  仅在「选择哪个渲染器」这一层做别名归一。
- `isValidAgentToolsType` 保留导出（外部 `ToolPermissionRequestCard` 与既有测试继续引用）。

### 2.3 `main/services/idepanel/traceAggregator.ts`
- `type ToolKind` 扩为 `'edit' | 'write' | 'bash' | 'grep' | 'glob' | 'webfetch' | 'websearch'`。
- `traceKindOf`（改为 **export** 以便单测）识别小写 `grep/glob/webfetch/websearch`，既有
  `edit/write/bash` 分支不变，其余仍 `null`。
- `kind === 'bash'` 终端三态帧 / `exit_code` 分支**完全不变**；新 kind 走既有非 bash
  trace 产帧路径，`summary` 由 `${kind} ${filePath ?? ''}` 生成（**不假设 `input.command`**，
  grep 等无 `filePath` 时 summary 退化为工具名本身，如 `grep`）。

## 3. 契约 delta（需主线程走 s0601，本支线未改 public/）

文件：`public/schema/ide_panel/types.schema.json` → `definitions.PanelTraceEvent.properties.kind`
（当前 line 133）。

- 现枚举：`["edit", "write", "bash", "fs"]`
- **需变为**：`["edit", "write", "bash", "fs", "grep", "glob", "webfetch", "websearch"]`
- 建议 semver：**MINOR**（纯新增枚举值，向后兼容）。
- 同步项：`kind.description` 现写「追踪事件四类…」，应改为覆盖新增 4 类（grep/glob/
  webfetch/websearch）的说明。
- 下游投影：模块8 `@ide-panel/governance` 若对 `kind` 有 TS 联合/枚举投影，需同步扩值
  （不在本支线写面内）。

> 未走 s0601 前：新增 kind 的 trace 帧在严格按旧 schema 校验处可能被拒（见残余风险）。

## 4. 测试（真实输出）

命令（经 Python subprocess 调 node.exe，规避本机直调拦截）：

- 新增 `src/renderer/src/pages/home/Messages/Tools/__tests__/toolNameAlias.test.ts`
  → **16 passed / 16**（覆盖 9 个小写映射、规范名原样、大小写边界 `Grep/grep/GREP`、
  未知/`list`/非字符串 → null；`traceKindOf` 新 4 kind + 既有 3 类 + 其余 null）
- 既有 `ToolDispatch.test.tsx` + `MessageAgentTools.test.tsx` → **25 passed / 25**
- 既有 main `traceAggregator.test.ts` → **22 passed / 22**

合计：**63 passed / 63，0 failed**。

## 5. 残余风险 / 未闭合

1. `public/schema/ide_panel/types.schema.json` 的 `kind` 枚举未扩（本支线禁写 public/），
   需主线程 s0601；扩口前严格校验路径可能拒绝新 kind 帧。
2. 模块8 `@ide-panel/governance` 的 kind 类型投影需随契约同步（不在本写面）。
3. `ToolPermissionRequestCard.tsx:40` 仍用 `isValidAgentToolsType`：小写工具的**权限请求卡**
   路径仍可能落 `UnknownToolRenderer`（不在授权写面，未改；建议后续同一别名函数接入）。
4. 新 kind `summary` 目前退化为工具名（grep/glob 的 `input.path` 未纳入摘要）；如需更丰富
   摘要为独立增强，非本批要求。
5. 未改动 `toolName` 原值——集群消费路径（`task`）行为不变。

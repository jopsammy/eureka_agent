# F20-E3 静态对账 —— 内核 blanket-deny 注入链路原始摘引

> 配套 `e3_static_recon.md`；纯只读摘引，2026-10-05。

## S1 注入点 1（task 工具内）

`opencode/packages/opencode/src/tool/task.ts:139-154`：

```ts
const childPermission = deriveSubagentSessionPermission({
  parentSessionPermission: parent.permission ?? [],
  subagent: next,
})
const childToolDenies = [
  // D8 裁决（OB-16 反向放开，2026-09-24）：todowrite 不再注入子会话 deny——
  ...(next.permission.some((rule) => rule.permission === id)   // :146，id="task"（:24）
    ? []
    : [{ permission: id, pattern: "*" as const, action: "deny" as const }]),   // :148
  ...(cfg.experimental?.primary_tools?.map(...) ?? []),
]
```

`:161-170`：注入项写入子会话 `permission`（与 childPermission 去重合并）。

深度门 `:106-117`：

```ts
let depth = 0
while (current.parentID) { depth++; current = yield* sessions.get(current.parentID) }
if (depth >= (cfg.subagent_depth ?? 1)) {
  return yield* Effect.fail(new Error(`Subagent depth limit reached (${cfg.subagent_depth ?? 1}). ...`))
}
```

运行期 ask 前置 `:119-129`：`if (!ctx.extra?.bypassAgentCheck) { yield* ctx.ask({ permission: id, patterns: [params.subagent_type], always: ["*"], ... }) }`。

## S2 注入点 2（derive 函数）

`opencode/packages/opencode/src/agent/subagent-permissions.ts:17-27`（全文）：

```ts
export function deriveSubagentSessionPermission(input: {
  parentSessionPermission: PermissionV1.Ruleset
  subagent: Agent.Info
}): PermissionV1.Ruleset {
  const canTask = input.subagent.permission.some((rule) => rule.permission === "task")   // :21
  return [
    ...input.parentSessionPermission.filter(
      (rule) => rule.permission === "external_directory" || rule.action === "deny",
    ),
    ...(canTask ? [] : [{ permission: "task" as const, pattern: "*" as const, action: "deny" as const }]),   // :26
  ]
}
```

注：`canTask` 判定为**精确 permission 名匹配**（`rule.permission === "task"`），内建 defaults 的 `"*": "allow"` 兜底**不算** task 规则 ⇒ 无显式 task 规则的 role 一律被注入。

## S3 摘除点（工具面不可见，非运行期拒绝）

`opencode/packages/opencode/src/permission/index.ts:204-214`：

```ts
export function disabled(tools: string[], ruleset: PermissionV1.Ruleset): Set<string> {
  const edits = ["edit", "write", "apply_patch"]
  const reads = ["list_mcp_resources", "list_mcp_resource_templates", "read_mcp_resource"]
  return new Set(
    tools.filter((tool) => {
      const permission = edits.includes(tool) ? "edit" : reads.includes(tool) ? "read" : tool
      const rule = ruleset.findLast((rule) => Wildcard.match(permission, rule.permission))
      return rule?.pattern === "*" && rule.action === "deny"
    }),
  )
}
```

`opencode/packages/opencode/src/session/llm/request.ts:208-214`：

```ts
function resolveTools(input: Pick<PrepareInput, "tools" | "agent" | "permission" | "user">) {
  const disabled = Permission.disabled(
    Object.keys(input.tools),
    Permission.merge(input.agent.permission, input.permission ?? []),   // agent ruleset 在前、session permission 在后（findLast 末条胜）
  )
  return Record.filter(input.tools, (_, k) => input.user.tools?.[k] !== false && !disabled.has(k))
}
```

## S4 宿主写死（OpenCodeKernelManager，仅缺省兜底语义）

`cherry-studio-v1.9/src/main/services/OpenCodeKernelManager.ts`：

- `:302` `permission: existingAgents.Homura?.permission ?? { ... :309 task: 'deny', ... }`
- `:320` `permission: existingAgents['GN-004']?.permission ?? { ... :332 task: 'deny', ... }`
- `:363` `permission: existingAgents.Geass?.permission ?? { ... :373 task: 'deny', ... }`

**关键语义**：`??` 兜底——opencode.json 已有该 agent 的 `permission` 键时，写死值（含 `task:'deny'`）**不生效**，配置原样保留（`:210` `const existingAgents = config.agent ?? {}`，`:216-217` `config.agent = { ...existingAgents, ... }`）。

## S5 宿主配置现状（`C:/Users/jopsa/.config/opencode/opencode.json`，2026-10-05 读数）

- `:3` `"subagent_depth": 999`
- `:31-33` eureka：`"task": { "*": "allow" }`
- `:146` GN-004：`"task": "allow"`
- Homura（`:196-231`）/ Geass（`:155-190`）permission 块**无 task 键**
- 顶层无全局 `"permission"` 键（`:1-234` 全文）

## S6 内核内建 agent 注册表（`opencode/packages/opencode/src/agent/agent.ts`）

- defaults `:119-136`：`Permission.fromConfig({ "*": "allow", doom_loop: "ask", external_directory: {...}, question: "deny", plan_enter: "deny", plan_exit: "deny", read: {...} })`
- build `:141-155`（primary）：defaults + question/plan_enter allow；**无 task 规则**
- plan `:156-181`（primary）：含 `task: { general: "deny" }`（`:165-167`）——**有显式 task 规则（pattern=general，非 "*"）**
- general `:182-195`（subagent）：defaults + todowrite deny；**无 task 规则**
- explore `:196-218`（subagent）：`"*": "deny"` + grep/glob/list/bash/webfetch/websearch/read allow（`:200-210`）；**无 task 规则**
- compaction `:219-233` / title `:234-249` / summary `:250-264`（hidden primary）：`"*": "deny"`
- 宿主覆盖机制 `:267-294`：`cfg.agent` 条目与内建/新建 merge，`:293` `item.permission = Permission.merge(item.permission, Permission.fromConfig(value.permission ?? {}))`——宿主规则**追加在后**，`disabled()`/evaluate 的 `findLast` 末条命中者胜 ⇒ **宿主可覆盖内建**（含 general/explore）。

## S7 治理族拉起路径（不经 task 工具 ⇒ 不经注入）

- `modules/模块5_独立评测调度/test_s3b_e2e.py:284`：`spawned == [{"id": "GN-004", "parentID": "sess_main"}]`；`:304-305`：`spawned == [{"id": "GN-004"}]`，键集合恰为 `{"id"}`；`:524`/`:531`：Geass/Homura 同构 `{"id": "Geass"|"Homura"}`。
- `modules/模块0_核适配层/test_u0.py:415-445`：`u0.spawn_subagent(config)` → `POST /session`（`:294` `captured["url"].endswith("/session")`），载荷仅 id/parentID，**无 permission 字段**。
- 内核 `opencode/packages/opencode/src/server/routes/instance/httpapi/handlers/session.ts:155-176`：`create` → `shareSvc.create(payload)`；`permission` 仅当调用方显式传入才写入（`:172`）。U0 不传 ⇒ 治理会话 session permission 为空 ⇒ 工具面 = agent 注册表 ruleset（defaults + 配置）单源决定。

## S8 schema 定义

`opencode/packages/core/src/v1/config/config.ts:84-86`：`subagent_depth: Schema.optional(NonNegativeInt)`，annotate「Defaults to 1」——**仅为 schema 与默认值**，实际值由 opencode.json 供给（当前 999）。

## S9 f14 SB0 证据复核（漂移确认）

- `.trae/documents/f14-session-abstraction/evidence/SB0/02_环境自检.md`（2026-10-01 复核）：读数 `subagent_depth: 1000000`（原文「第 3 行，原文读数」）。
- 当前（2026-10-05）opencode.json `:3` = `999` ⇒ **2026-10-01 后被改动**（改动者/时间未追，仓外机器配置不受版本控制）。
- 同档 `03_内核能力核实.md` 结论「三族治理 agent（GN-004 显式 / Homura·Geass blanket）在核内均不能委派 subagent」与当前配置（GN-004 `task:"allow"`）**不一致** ⇒ 配置自 f14 SB0 后已漂移。

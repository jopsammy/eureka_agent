# W6-A 支线C — cherry 主进程 workdir 会话仓优先（EurekaAgentService.ts）

- 执行时间：2026-12-02
- 执行者：W6-A 支线C（cherry 主进程 workdir）
- 改动文件（唯一）：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`
- 未改：public/、.trae/rules/、AGENTS.md、current-note.md、核/U0、W6-B 的新服务/IPC/preload、f29 四锚

## 1. 改动（before / after）

### 1.1 第 1366 行 `const workdir`

before:
```ts
const workdir = EUREKA_PROJECT_ROOT
```
after:
```ts
const workdir = ((session as any)?.accessible_paths?.[0]) || EUREKA_PROJECT_ROOT
```

同时更新该处过时注释（原“强制锚定工程根 / 此前取 accessible_paths[0]”），改为反映「会话仓优先、回退 EUREKA_PROJECT_ROOT」。

### 1.2 第 1416 行 `runBeforeFirstPrompt` root

before:
```ts
await runBeforeFirstPrompt({ sessionId: session.id, root: EUREKA_PROJECT_ROOT })
```
after:
```ts
await runBeforeFirstPrompt({ sessionId: session.id, root: workdir })
```

### 1.3 附带（注释一致性，无行为变更）

`createKernelSession` 的 doc 注释（原第 1707 行附近，陈述 workdir 来源）同步改为「调用方传入（会话 accessible_paths[0]，为空回退 EUREKA_PROJECT_ROOT）；有值映射为 location.directory，新建与复用分支均无条件带 location」。**未改 createKernelSession 逻辑**。

## 2. 类型前提确认（accessible_paths 存在）

- `session` 形参类型 = `GetAgentSessionResponse`
- `GetAgentSessionResponseSchema = AgentSessionEntitySchema.extend({...})`（renderer/src/types/agent.ts:396）
- `AgentSessionEntitySchema = AgentBaseSchema.extend({...})`（agent.ts:220）
- `AgentBaseSchema` 含 `accessible_paths: z.array(z.string())`（agent.ts:148）
- ⇒ `session` 类型确含 `accessible_paths`；按任务指定使用 `(session as any)` 形式作防御，不新增写死。

## 3. 静态一致性校验

grep 结果（全文 EUREKA_PROJECT_ROOT / runBeforeFirstPrompt / const workdir）：
- 1366 `const workdir = ((session as any)?.accessible_paths?.[0]) || EUREKA_PROJECT_ROOT` ✅
- 1416 `await runBeforeFirstPrompt({ sessionId: session.id, root: workdir })` ✅（同一 `workdir` 变量）
- 同一 `invoke` 路径内再无其它 `EUREKA_PROJECT_ROOT` 写死；余下命中均为非 invoke 路径：
  - 267/268：模块级常量定义 `EUREKA_PROJECT_ROOT` / `GOVERNANCE_LEDGER_FILE`（应保留在工程根，属治理账本定位）
  - 3991：`forkChildSessionRun` 独立函数（`input.workdir ?? EUREKA_PROJECT_ROOT`，不在 invoke 路径，未在本次范围）
- createKernelSession：`if (workdir) payload.location = { directory: workdir.replace(/\\/g,'/') }`（无条件带 location，1726 行附近），复用分支同样生效 → 核会话 cwd 与基线同理。

## 4. 最小校验（实跑）

1) 语法/转译检查（TS `transpileModule`，单文件，经 Python subprocess 调 node）：
   - 结果：`SYNTAX_OK no error-level transpile diagnostics`，RC=0
2) 定向单测（真实 import 改动模块，覆盖 invoke 顺序与 runBeforeFirstPrompt 调用路径）：
   - 命令：`node node_modules/vitest/vitest.mjs run --project main src/main/services/agents/services/__tests__/EurekaAgentService.saveAllOrder.test.ts`
   - 结果：RC=0，Test Files 1 passed (1)，Tests 2 passed (2)，Duration 2.53s
   - 该测试的 session 桩为 `{ id, agent_id }`（无 accessible_paths）→ 命中回退分支 `|| EUREKA_PROJECT_ROOT`，证明回退路径不破坏既有顺序/行为。
   - 输出证据：`test_reports/f29/w6/w6a/cherry/vitest_saveAllOrder.out.txt`

### 完整 typecheck：BLOCKED（未硬跑）
- 项目 `typecheck` = `pnpm --filter ... build && concurrently tsgo --noEmit -p tsconfig.node.json ... -p tsconfig.web.json ... ai-core typecheck`（跨多包、web+node 双工程），属重型多包编译，预期远超 5min，且本机 node 直调受安全层约束。
- 按任务指示不硬跑；由 W6-D 双通道兜底。**未伪造通过**。

## 5. 残余 / 回退点

- 残余：
  - 仅静态语法级 + 单文件单测，无全量 typecheck（见 §4 BLOCKED）。
  - `forkChildSessionRun`（3991）仍以 `EUREKA_PROJECT_ROOT` 为缺省 workdir——不在本支线 invoke 范围，未改；若后续需会话仓优先，属另一支线/范围。
- 回退（两行改回）：
  - 1366 → `const workdir = EUREKA_PROJECT_ROOT`
  - 1416 → `await runBeforeFirstPrompt({ sessionId: session.id, root: EUREKA_PROJECT_ROOT })`
  - （注释可一并还原，非必需）

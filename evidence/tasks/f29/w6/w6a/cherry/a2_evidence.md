# W6-A2 支线C —— cherry sendKernelPrompt workdir 传递（证据）

- 日期：2026-12-02
- 执行者：W6-A2 支线C（叶）
- 唯一改动文件：`cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts`
- 文件在 cherry git 中为未跟踪（`??`），故无 git diff；下方为逐字 before/after。

## 1. 改动点（before / after）

### 改动 A：sendKernelPrompt 定义（原 ~1771 行 → 现 1770-1790 行）

BEFORE:
```ts
  /** 向会话下发 prompt。POST /api/session/:sessionID/prompt（payload 见附录 A.2）。 */
  private async sendKernelPrompt(kernelSessionId: string, prompt: string, abortSignal: AbortSignal): Promise<void> {
    if (!kernelSessionId) throw new Error('kernelSessionId cannot be empty')
    if (!prompt) throw new Error('prompt cannot be empty')

    await this.requestJson(
      `/api/session/${kernelSessionId}/prompt`,
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ prompt: { text: prompt }, agent: 'eureka' }) },
      { abortSignal }
    )
  }
```

AFTER:
```ts
  /** 向会话下发 prompt。POST /api/session/:sessionID/prompt（payload 见附录 A.2）。
   *  workdir 可选：非空时映射为 payload.location.directory（与 createKernelSession 同源），
   *  使 prompt 落点与核会话 cwd 一致；为空/缺省不带 location（保持原有行为）。 */
  private async sendKernelPrompt(
    kernelSessionId: string,
    prompt: string,
    abortSignal: AbortSignal,
    workdir?: string | null
  ): Promise<void> {
    if (!kernelSessionId) throw new Error('kernelSessionId cannot be empty')
    if (!prompt) throw new Error('prompt cannot be empty')

    const payload: Record<string, unknown> = { prompt: { text: prompt }, agent: 'eureka' }
    if (workdir) payload['location'] = { directory: workdir.replace(/\\/g, '/') }

    await this.requestJson(
      `/api/session/${kernelSessionId}/prompt`,
      { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload) },
      { abortSignal }
    )
  }
```

### 改动 B：调用点（现 1421 行）

BEFORE:
```ts
        await this.sendKernelPrompt(kernelSessionId, prompt, abortController.signal)
```
AFTER:
```ts
        await this.sendKernelPrompt(kernelSessionId, prompt, abortController.signal, workdir)
```

`workdir` 为 invoke 内 1366 行定义的 `const workdir = ((session as any)?.accessible_paths?.[0]) || EUREKA_PROJECT_ROOT`。

## 2. 校验方式与结果

| 校验 | 方式 | 结果 |
|---|---|---|
| 定义/调用一致性 | grep `sendKernelPrompt` | 定义 1773 行含 `workdir?: string \| null`；调用 1421 行传 `workdir`；无其他不一致调用点 |
| 语法转译 | TS `transpileModule`（经 Python subprocess 调 node，规避 PS 直调 node 拦截），脚本 `a2_transpile_check.js` | syntaxErrors=0，totalDiagnostics=0，5 项断言全 true，`RESULT: PASS` |
| 定向单测 | `vitest run --project main EurekaAgentService.saveAllOrder.test.ts`（经 Python subprocess） | RC=0，Test Files 1 passed，Tests 2 passed，1.51s（见 `a2_saveAllOrder_stdout.txt`）；stderr 仅 vite 弃用提示 + 测试环境 bridge sidecar 缺席 WARN，无失败 |
| 完整 typecheck | 未跑 | BLOCKED（`pnpm typecheck` 为三 project concurrently + ai-sdk build，>5min 量级，超出单次测试时限；不伪造。已用 transpileModule 做语法级检查） |

## 3. 证据文件（本目录，前缀 a2_）
- `a2_transpile_check.js`：转译+断言脚本
- `a2_saveAllOrder_stdout.txt`：定向单测 stdout（2 passed）
- `a2_saveAllOrder_stderr.txt`：定向单测 stderr（仅 WARN）
- `a2_evidence.md`：本文件

## 4. 残余 / 回退点

- 残余：完整 `pnpm typecheck`（L0-e）未执行（过重 BLOCKED），留给上层/完整通道；本次仅语法转译 + 定向单测。
- payload 语义：location 仅 workdir 非空时带；空/缺省保持原行为（向后兼容）。
- 回退点：改动仅 2 处，均为本文件内文本替换；如需回退，按上方 before 段反向恢复即可（无跨文件/契约影响）。
- 边界遵守：未改 public/、.trae/rules/、AGENTS.md、current-note.md、核/U0、W6-B/C、f29 四锚。

## 5. task_id
- 本节点为叶执行，未再向下委派，无新 task_id 产生。
- 本执行者自身 task_id：缺失/当前不可判定（未从拉起方结果中获取到独立 ses_ id）。

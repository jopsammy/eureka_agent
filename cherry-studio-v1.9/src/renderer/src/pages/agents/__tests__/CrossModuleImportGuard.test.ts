/**
 * 跨模块导出调用必须已导入的静态守卫（f13 T7.5 · 永久回归资产）
 *
 * 红锚：`AgentChat.tsx` 曾调用 `persistDelegationBlockFields(...)` 但**未导入**该符号
 * （f8 收口批把自愈落库改为字段级写入时单点遗漏）——运行时 `ReferenceError`，
 * 但被 `.catch(warn)` 吞掉（静默）；vitest 既有用例未触达该分支 ⇒ **假绿盲区**。
 * 唯一可见信号 = `typecheck:web` 的 `TS2304: Cannot find name 'persistDelegationBlockFields'`。
 *
 * 归属缺陷：`ledger/20` **D-B75-A**；变更档
 * `.trae/documents/20260925_模块8_委派自愈落库函数未导入.md`（先红后绿闭环）。
 *
 * 守卫形态（静态源码断言）：`services/delegationAbort.ts` 的每个导出，若在
 * `AgentChat.tsx` 中**被调用**，则必须出现在该文件的 import 标识符集合中。
 * 反事实（RED）：删掉任一处对应 import → 本用例失败（AssertionError）。
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

const AGENT_CHAT = join(process.cwd(), 'src/renderer/src/pages/agents/AgentChat.tsx')
const DELEGATION_ABORT = join(process.cwd(), 'src/renderer/src/services/delegationAbort.ts')

const agentChatSrc = readFileSync(AGENT_CHAT, 'utf8')
const delegationAbortSrc = readFileSync(DELEGATION_ABORT, 'utf8')

/** delegationAbort 的具名导出标识符。 */
const exportedNames = [...delegationAbortSrc.matchAll(/export\s+(?:async\s+)?(?:function|const)\s+(\w+)/g)].map(
  (m) => m[1]
)

/** AgentChat 的具名 import 标识符集合（含 `as` 别名取原名）。 */
const importedNames = new Set(
  [...agentChatSrc.matchAll(/import\s+(?:type\s+)?\{([^}]+)\}/g)].flatMap((m) =>
    m[1]
      .split(',')
      .map((s) => s.trim())
      .filter(Boolean)
      .map((s) => s.split(/\s+as\s+/)[0].trim())
  )
)

describe('f13 守卫：跨模块导出调用必须已导入（D-B75-A）', () => {
  it('delegationAbort 的导出在 AgentChat 被调用时均已导入', () => {
    expect(exportedNames.length).toBeGreaterThan(0)
    const calledButNotImported = exportedNames.filter(
      (name) => new RegExp(`\\b${name}\\s*\\(`).test(agentChatSrc) && !importedNames.has(name)
    )
    expect(calledButNotImported).toEqual([])
  })
})

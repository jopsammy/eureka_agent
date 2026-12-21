import type { Message, MessageBlock } from '@renderer/types/newMessage'

/**
 * R13 D 案4（2026-10-11）：渲染层「回合合并」——把同一回合的 assistant 消息碎片
 * 合并为单一显示消息，恢复「一回合一条 assistant」不变量。
 *
 * 根因（变更档 .trae/documents/20261011_模块8_R13D_子会话工具正文分组.md）：
 * 一个子代理回合 = 1 条 user 记录 + N 条 assistant step 消息（核侧真实形态）；live 流
 * 换代（视图退/再进、R12 补产流自收口重建）+ 挂载期核快照 REPLACE 交错时，同一回合
 * 可在 store 裂成 2+ 条 assistant 消息（逐实例 rekey 各绑一条 `round_<首见 record>`），
 * 渲染层逐消息分组 ⇒ UI 呈现「工具一批 + 正文一批」= 人类所见『两次会话』。
 * 核历史构造器（EurekaAgentService.kernelMessagesToPersisted）恒把两 user 之间的
 * 连续 assistant 消息合并为一条（其头注自述理由同此）；本函数在渲染层恢复同一语义。
 *
 * F21 R15 Lane F（2026-10-11，变更档 20261011_模块8_R15F_渲染层两链修复.md）：
 * 合并 run 内 blocks **按块 createdAt 归并**（m5 §二根因：碎片块时间上属回合中段，
 * 修前按「片段到达序追加拼接」被挂到回合结论之后——孤儿块 16:29:18-25 早于 round
 * 尾块 16:29:35/37 却渲染在其后）。归并键 = 「块 createdAt（经 blockTimeLookup 查得）
 * → 缺失回退承载消息 createdAt → 同键保片段内原序」稳定排序；无时间源时退化为
 * 原拼接序（向后兼容）。
 *
 * 语义（与核构造器同构）：
 * - 合并锚点 = 片段序列首条（id/createdAt/model/assistantId…；核回合锚 = 
 *   `round_<首条 record>` 同口径）；askId 取首个非空（下游分组键稳定）；
 * - blocks 按块时间归并、按 id 去重（同块全局仅一宿主语义的渲染侧对齐）；
 * - status 取末片段（回合最新相位：运行中碎片保 processing，动画诚实）；
 * - 跨 user 不合并（两回合各自完整）；非 assistant 消息原引用透传；
 * - 无碎片时返回输入数组引用；同组成同引用时命中缓存（保 R6-St2 的 memo 链）；
 *   F21 R15 起：块实体表（时间源）变化但块序逻辑等值 ⇒ 输出引用复用（防高频块更新
 *   击穿下游 memo 链）。
 */

/** 块时间查找表（块 id → 块实体；仅消费 `createdAt`）。 */
export type BlockTimeLookup = Record<string, Pick<MessageBlock, 'createdAt'> | undefined> | undefined

const parseTimeMs = (value: string | undefined): number | undefined => {
  if (!value) return undefined
  const t = Date.parse(value)
  return Number.isFinite(t) ? t : undefined
}

interface BlockEntry {
  bid: string
  /** 片段序（承载消息在 run 中的位次） */
  i: number
  /** 片段内原序 */
  j: number
  /** 归并键：块 createdAt（查得）→ 回退承载消息 createdAt（解析失败取 0） */
  t: number
}

function mergeRun(run: Message[], blockTimeLookup: BlockTimeLookup): Message {
  const first = run[0]
  const last = run[run.length - 1]
  const seen = new Set<string>()
  const entries: BlockEntry[] = []
  for (let i = 0; i < run.length; i++) {
    const m = run[i]
    const msgT = parseTimeMs(m.createdAt) ?? 0
    const blks = m.blocks ?? []
    for (let j = 0; j < blks.length; j++) {
      const bid = blks[j]
      if (seen.has(bid)) continue
      seen.add(bid)
      entries.push({ bid, i, j, t: parseTimeMs(blockTimeLookup?.[bid]?.createdAt) ?? msgT })
    }
  }
  entries.sort((a, b) => a.t - b.t || a.i - b.i || a.j - b.j)
  const blocks = entries.map((e) => e.bid)
  let askId = (first as { askId?: string }).askId
  if (!askId) {
    for (const m of run) {
      const a = (m as { askId?: string }).askId
      if (a) {
        askId = a
        break
      }
    }
  }
  return {
    ...first,
    id: first.id,
    createdAt: first.createdAt,
    status: last.status,
    blocks,
    ...(askId !== undefined ? { askId } : {})
  } as Message
}

function build(messages: Message[], blockTimeLookup: BlockTimeLookup): Message[] {
  const out: Message[] = []
  let run: Message[] = []
  // SR3（INV-5，2026-12-10）：回合身份优先级 = 核 turnId（历史回合，run opener user 的
  // message_id）> askId（live 回合，用户消息 id）。turnId 存在即以其断回合；无 turnId 时以
  // askId 作**次级**拆分（两者都有且不同 ⇒ 跨回合不折叠）。两者皆缺则回退相邻合并（无法
  // 区分回合的 legacy 碎片；此时跨回合必带身份，故结构上不可能跨回合折叠）。
  // **相邻 assistant 不再是唯一判据**：身份在场即显式断回合。
  let runTurnId: string | undefined
  let runAskId: string | undefined
  const turnIdOf = (m: Message): string | undefined => {
    const t = (m as { turnId?: string }).turnId
    return t !== undefined && t !== null && t !== '' ? t : undefined
  }
  const askIdOf = (m: Message): string | undefined => {
    const a = (m as { askId?: string }).askId
    return a !== undefined && a !== null && a !== '' ? a : undefined
  }
  const flush = () => {
    if (run.length === 0) return
    out.push(run.length === 1 ? run[0] : mergeRun(run, blockTimeLookup))
    run = []
    runTurnId = undefined
    runAskId = undefined
  }
  const startRun = (m: Message, tid: string | undefined, aid: string | undefined) => {
    run = [m]
    runTurnId = tid
    runAskId = aid
  }
  for (const m of messages) {
    if (m.role === 'assistant') {
      const tid = turnIdOf(m)
      const aid = askIdOf(m)
      if (run.length === 0) {
        startRun(m, tid, aid)
        continue
      }
      // turnId 存在即以其断回合：同 turnId 合并，跨 turnId 不合并（即使 user 分隔符被冲掉）。
      if (tid !== undefined) {
        if (runTurnId === tid) {
          run.push(m)
        } else {
          flush()
          startRun(m, tid, aid)
        }
        continue
      }
      // 当前 run 有 turnId 而本片段无 ⇒ 不同（legacy）回合，拆分。
      if (runTurnId !== undefined) {
        flush()
        startRun(m, undefined, aid)
        continue
      }
      // 均无 turnId：askId 作次级拆分（两者都有且值不同 ⇒ 跨回合不折叠）。
      if (aid !== undefined && runAskId !== undefined && aid !== runAskId) {
        flush()
        startRun(m, undefined, aid)
        continue
      }
      // 回退相邻合并（legacy 同回合碎片）；run 无 askId 时采纳本片段 askId（保 mergeRun 取首非空）。
      run.push(m)
      if (runAskId === undefined && aid !== undefined) runAskId = aid
      continue
    }
    flush()
    out.push(m)
  }
  flush()
  // 无碎片：保输入数组引用（下游 memo 链零扰动）
  if (out.length === messages.length && out.every((m, i) => m === messages[i])) {
    return messages
  }
  return out
}

/** 逻辑等值（id/role/status/createdAt/askId/blocks 逐项）——F21 R15：时间源刷新但组成不变时复用输出引用。 */
const logicallySame = (a: Message, b: Message): boolean => {
  if (a === b) return true
  if (a.id !== b.id || a.role !== b.role || a.status !== b.status || a.createdAt !== b.createdAt) return false
  if ((a as { askId?: string }).askId !== (b as { askId?: string }).askId) return false
  if ((a as { turnId?: string }).turnId !== (b as { turnId?: string }).turnId) return false
  const ab = a.blocks ?? []
  const bb = b.blocks ?? []
  if (ab.length !== bb.length) return false
  for (let i = 0; i < ab.length; i++) if (ab[i] !== bb[i]) return false
  return true
}

const listSame = (a: Message[], b: Message[]): boolean => {
  if (a.length !== b.length) return false
  for (let i = 0; i < a.length; i++) if (!logicallySame(a[i], b[i])) return false
  return true
}

let cachedInput: Message[] | null = null
let cachedLookup: BlockTimeLookup = undefined
let cachedOutput: Message[] | null = null

/**
 * 合并入口。纯函数；带「组成不变 ⇒ 输出引用复用」缓存（输入逐元素引用相同且块时间源
 * 同引用 ⇒ 直接返回上次输出；块时间源换引用但逻辑等值 ⇒ 亦复用）。
 */
export function coalesceTurnFragments(messages: Message[], blockTimeLookup?: BlockTimeLookup): Message[] {
  if (cachedInput && cachedOutput && messages.length === cachedInput.length && cachedLookup === blockTimeLookup) {
    let same = true
    for (let i = 0; i < messages.length; i++) {
      if (messages[i] !== cachedInput[i]) {
        same = false
        break
      }
    }
    if (same) return cachedOutput
  }
  const out = build(messages, blockTimeLookup)
  if (cachedOutput && out !== messages && listSame(cachedOutput, out)) {
    cachedInput = messages
    cachedLookup = blockTimeLookup
    return cachedOutput
  }
  cachedInput = messages
  cachedLookup = blockTimeLookup
  cachedOutput = out
  return out
}

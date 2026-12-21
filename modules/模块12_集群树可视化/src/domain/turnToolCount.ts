/**
 * 集群树顶栏「工具 N」回合聚合（2026-12-09，人类授权方案 A：渲染层聚合）。
 *
 * 纯 domain：零 cherry/@renderer/@main 依赖。输入为宿主注入的子会话消息 + 块，
 * 输出「本回合起点之后」的 TOOL 块计数 / 跨子会话合并结果。
 *
 * 语义（不可静默篡改）：
 * - `countTurnToolBlocks(messages, blocks, fromMs)`：只统计 `type === TOOL` 且
 *   真实时间 `>= fromMs` 的块。`fromMs` 非法/缺失 ⇒ `null`（**不可判定，不伪造 0**）。
 *   时间源口径与 `useClusterChildDetail.parseChildSessionDetail` 一致：
 *   **块 `createdAt` 优先**；缺失/非法时回退**承载消息 `createdAt`**；两者都非法 ⇒
 *   该块跳过（不计入、不算 0）。
 * - `combineTurnToolCount(rootCount, childCounts)`：`rootCount === null` ⇒
 *   `{ total: null, complete: false }`（保留「无回合则顶栏整项省略」语义）；
 *   否则 `total = root + Σ(已知子计数)`，`complete` 标识是否所有子计数都已给出。
 *   **子计数为 null（不可判定/加载失败）不得当 0 静默吞**——从求和排除但 `complete=false`，
 *   故 `total` 恒为「已知部分的真实下界」，不伪造。
 *
 * `MessageBlockType.TOOL === 'tool'`（cherry `@renderer/types/newMessage`）；本纯层不 import
 * cherry，仅以字面量比对，保持 domain 纯净。
 */

/** 承载 TOOL 块的消息最小形（结构兼容 cherry `Message`；只读）。 */
export interface TurnToolMessageLike {
  id?: unknown
  createdAt?: unknown
  blocks?: readonly unknown[]
}

/** TOOL 块最小形（结构兼容 cherry `MessageBlock`；只读）。 */
export interface TurnToolBlockLike {
  id?: unknown
  type?: unknown
  createdAt?: unknown
}

/** 合并结果：`total` 为真实下界（null = 无回合/不可判定）；`complete` 标识是否全部子计数已给出。 */
export interface TurnToolCountMerge {
  total: number | null
  complete: boolean
}

/** cherry `MessageBlockType.TOOL` 的字面量（保持 domain 纯，不引 cherry 枚举）。 */
const TOOL_BLOCK_TYPE = 'tool'

const toMs = (value: unknown): number | null => {
  if (typeof value !== 'string' || value.trim() === '') return null
  const parsed = Date.parse(value)
  return Number.isFinite(parsed) ? parsed : null
}

const blockKeyOf = (block: TurnToolBlockLike): string | null =>
  typeof block.id === 'string' && block.id !== '' ? block.id : null

/**
 * 统计 `fromMs`（本回合起点，epoch ms）之后创建的 TOOL 块数。
 *
 * - `fromMs` 非法（`null` / `undefined` / `NaN` / `Infinity`）⇒ `null`（不可判定，不伪造 0）。
 * - 每个 TOOL 块时间 = 块 `createdAt`（有效则用），否则回退承载消息 `createdAt`；
 *   两者都非法 ⇒ 跳过（不算入，也不当 0 之外的任何值）。
 * - 计数基于真实时间裁剪：复用子代理（上一回合创建、本回合再调用）天然只计 `>= fromMs` 部分。
 */
export const countTurnToolBlocks = (
  messages: readonly TurnToolMessageLike[],
  blocks: readonly TurnToolBlockLike[],
  fromMs: number | null | undefined
): number | null => {
  if (typeof fromMs !== 'number' || !Number.isFinite(fromMs)) return null

  const blocksById = new Map<string, TurnToolBlockLike>()
  for (const block of blocks ?? []) {
    if (!block) continue
    const key = blockKeyOf(block)
    if (key !== null) blocksById.set(key, block)
  }

  let count = 0
  for (const message of messages ?? []) {
    if (!message) continue
    const messageMs = toMs(message.createdAt)
    for (const blockId of message.blocks ?? []) {
      if (typeof blockId !== 'string') continue
      const block = blocksById.get(blockId)
      if (!block || block.type !== TOOL_BLOCK_TYPE) continue
      // 块 createdAt 优先；缺失/非法回退承载消息 createdAt；都非法 ⇒ 跳过。
      const blockMs = toMs(block.createdAt)
      const timeMs = blockMs !== null ? blockMs : messageMs
      if (timeMs === null) continue
      if (timeMs >= fromMs) count += 1
    }
  }
  return count
}

const finiteOrNull = (value: number | null | undefined): number | null =>
  typeof value === 'number' && Number.isFinite(value) ? value : null

/**
 * 合并根计数 + 各子会话本回合工具计数。
 *
 * - `rootCount === null` ⇒ 无回合可判定 ⇒ `{ total: null, complete: false }`（顶栏整项省略）。
 * - 否则累加已知子计数：`total = root + Σ(已知)`；任一子计数为 null ⇒ `complete=false`
 *   （**不把 null 当 0 静默吞**，total 仍为真实下界）。
 */
export const combineTurnToolCount = (
  rootCount: number | null | undefined,
  childCounts: readonly (number | null | undefined)[]
): TurnToolCountMerge => {
  const root = finiteOrNull(rootCount)
  if (root === null) return { total: null, complete: false }

  let total = root
  let complete = true
  for (const raw of childCounts ?? []) {
    const child = finiteOrNull(raw)
    if (child === null) {
      complete = false
      continue
    }
    total += child
  }
  return { total, complete }
}

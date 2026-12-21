/**
 * IDE 面板上下文（S4.5 T13 · C1 面板，设计书 v2 E6.2 帧协议 + 场③ ③-1 联动骨架；
 * T14 Batch 3：TerminalStreamEvent 迁 shared 投影——权威 public/schema/ide_panel 1.0.0）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C1工作台面板落地.md §2.3 +
 * 20260902_模块0_T14Batch3渲染层落地.md。
 *
 * 职责：
 * - TerminalStreamEvent：E6.2 终端流帧三态协议（chunk 缺省=开始 / 带 chunk=
 *   增量 / 带 exit_code=结束）——T14 起以 @shared 投影为唯一类型源（本地声明
 *   退役，字段逐一一致由契约测试锁）；
 * - Ec7PanelContext：EC-7 请示关联的面板呈现上下文（引用文件 baseline/current +
 *   命令帧序列 + 工作区 root）——场③ ③-1「三区域联动加载本次相关内容」。
 */

import type { IdePanelTerminalStreamEvent } from './types'

/** E6.2 终端流帧（shared 投影 re-export——T14 Batch 3 起唯一类型源）。 */
export type TerminalStreamEvent = IdePanelTerminalStreamEvent

/** EC-7 请示关联文件（diff 面板输入：baseline vs current）。 */
export interface Ec7AffectedFile {
  path: string
  baseline: string
  current: string
}

/** EC-7 请示面板上下文（注入通道载荷）。 */
export interface Ec7PanelContext {
  questionId: string
  summary: string
  /** 资源树 roots（多 root：会话工作区 + 可添加外部 root 的骨架位）。 */
  workspaceRoots: string[]
  /** 受影响文件（文件树徽标位 + diff 面板数据源；数据可先接 mock/时间线）。 */
  affectedFiles: Ec7AffectedFile[]
  /** 终端帧序列（按 E6.2 协议回放）。 */
  terminalFrames: TerminalStreamEvent[]
}

type Listener = (ctx: Ec7PanelContext | null) => void

/**
 * EC-7 上下文注入通道（T13 mock 数据源）。
 * 测试注入 mock 上下文 / 未来 T14 由 U6 question evidence 驱动 publish——
 * 面板只消费 subscribe，不感知来源（可替换数据源不漂移契约）。
 */
class IdePanelContextBus {
  private listeners = new Set<Listener>()
  private current: Ec7PanelContext | null = null

  subscribe(listener: Listener): () => void {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  publishEc7Context(ctx: Ec7PanelContext | null): void {
    this.current = ctx
    for (const listener of this.listeners) listener(ctx)
  }

  /** 当前上下文快照（面板首挂载取值用）。 */
  snapshot(): Ec7PanelContext | null {
    return this.current
  }
}

export const idePanelContextBus = new IdePanelContextBus()

/**
 * TerminalStreamEvent 帧序列 → 命令块折叠（终端面板渲染模型）：
 * 同 session_id + command 的帧聚合为一块——开始帧建块（命令回显）、增量帧追加
 * 输出、结束帧收口（退出码）。event_id 重复帧幂等跳过（E6.2 面板端 seen-set
 * 去重语义在序列入口，本函数对已去重序列折叠）。
 *
 * ⚠️ F21 B1（2026-10-06）**旧语义退役登记**：生产路径不再消费本聚合——终端渲染
 * 改为 idePanelStore 分桶 (session_id, invocation_id) 调用级实例（同会话重跑同
 * 命令可区分；见变更档 20261006_模块8_多终端标签页与invocation契约.md）。保留
 * 导出仅为兼容面（cherry renderer IdePanel.test.tsx 既有 skip 系用例 import）；
 * 新代码不得引入。
 */
export interface TerminalCommandBlock {
  command: string
  agent: string
  output: string
  stream: 'stdout' | 'stderr'
  exitCode: number | null
  finished: boolean
}

/** @deprecated F21 B1 起生产退役——改用 idePanelStore terminalBuckets（调用级实例桶）；保留仅为兼容面。 */
export function foldTerminalFrames(frames: TerminalStreamEvent[]): TerminalCommandBlock[] {
  const blocks: TerminalCommandBlock[] = []
  const index = new Map<string, TerminalCommandBlock>()
  for (const frame of frames) {
    const key = `${frame.session_id}::${frame.command}`
    let block = index.get(key)
    if (!block) {
      block = { command: frame.command, agent: frame.agent, output: '', stream: frame.stream, exitCode: null, finished: false }
      index.set(key, block)
      blocks.push(block)
    }
    if (typeof frame.chunk === 'string' && frame.chunk.length > 0) {
      block.output += frame.chunk
    }
    if (typeof frame.exit_code === 'number') {
      block.exitCode = frame.exit_code
      block.finished = true
    }
  }
  return blocks
}

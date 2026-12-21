/**
 * f13 B2/T2 D-B2-1：CS-02 工具族消费链测试（先红后绿，2026-09-23）。
 *
 * 覆盖缺口（evidence/B1/02 矩阵 G-02-L1/L2）：八核心工具族
 * （Read/Write/Edit/Bash/Glob/Grep/WebFetch/Task）→ 渲染消费链零通道 A 资产。
 *
 * 钉死三件事：
 * 1. 分发映射（toolRenderers）：工具名 → 渲染组件对象等值（模块级结构判据）；
 * 2. TodoWrite 消费语义：消息流不渲染（null，钉在 PinnedTodoPanel——与 CS-03 闭环）；
 * 3. 未知工具 fallback：UnknownToolRenderer 收到原 toolName（非静默吞掉）；
 * 4. input/output 透传：renderTool 原样传参（等值判据，mock 渲染器断言 props）。
 *
 * 红侧证据：evidence/B2/08_D-B2-1_工具族消费链_红侧.txt（反事实：Read→WriteTool 映射 / TodoWrite 渲染非空）
 * 绿侧证据：evidence/B2/09_D-B2-1_工具族消费链_绿侧.txt
 */
import { render } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import type { NormalToolResponse } from '@renderer/types'
import { AgentToolsType, classifySearchReceipt, normalizeSearchOutput } from '../types'
import { isValidAgentToolsType, MessageAgentTools, renderTool, toolRenderers } from '../index'
// 渲染器组件本体（用于映射等值断言；透传用例中部分被 mock）
import { ReadTool } from '../ReadTool'
import { WriteTool } from '../WriteTool'
import { EditTool } from '../EditTool'
import { BashTool } from '../BashTool'
import { GlobTool } from '../GlobTool'
import { GrepTool } from '../GrepTool'
import { WebFetchTool } from '../WebFetchTool'
import { TaskTool } from '../TaskTool'

vi.mock('@renderer/store', async () => {
  const { useSyncExternalStore } = await import('react')
  const state = { toolPermissions: { requests: {} } }
  const listeners = new Set<() => void>()
  return {
    useAppDispatch: () => () => {},
    useAppSelector: (selector: (s: never) => unknown) => selector(useSyncExternalStore(() => () => {}, () => state) as never),
    useAppStore: () => ({ getState: () => state, subscribe: (l: () => void) => { listeners.add(l); return () => listeners.delete(l) } }),
    persistor: {},
    handleSaveData: vi.fn(),
    default: {}
  }
})

const toolResponse = (name: string, args?: Record<string, unknown>): NormalToolResponse =>
  ({
    tool: { name },
    arguments: args ?? {},
    response: { type: 'text', text: 'done' },
    status: 'success',
    toolCallId: 'tc_f13'
  }) as unknown as NormalToolResponse

describe('toolRenderers 分发映射 — CS-02 八核心族（G-02-L1 结构判据）', () => {
  it('八核心工具族全部有专用渲染器且映射等值', () => {
    expect(toolRenderers[AgentToolsType.Read]).toBe(ReadTool)
    expect(toolRenderers[AgentToolsType.Write]).toBe(WriteTool)
    expect(toolRenderers[AgentToolsType.Edit]).toBe(EditTool)
    expect(toolRenderers[AgentToolsType.Bash]).toBe(BashTool)
    expect(toolRenderers[AgentToolsType.Glob]).toBe(GlobTool)
    expect(toolRenderers[AgentToolsType.Grep]).toBe(GrepTool)
    expect(toolRenderers[AgentToolsType.WebFetch]).toBe(WebFetchTool)
    expect(toolRenderers[AgentToolsType.Task]).toBe(TaskTool)
  })

  it('isValidAgentToolsType：已知族 true / 未知 false', () => {
    expect(isValidAgentToolsType('Read')).toBe(true)
    expect(isValidAgentToolsType('not_a_tool')).toBe(false)
    expect(isValidAgentToolsType(undefined)).toBe(false)
  })
})

describe('MessageAgentTools 消费语义 — TodoWrite 与未知工具（G-02-L2）', () => {
  it('TodoWrite → 消息流不渲染（null，钉在 PinnedTodoPanel）', () => {
    const { container } = render(<MessageAgentTools toolResponse={toolResponse('TodoWrite', { todos: [] })} />)
    expect(container.innerHTML).toBe('')
  })

  it('未知工具 → UnknownToolRenderer 呈现原工具名（非静默）', () => {
    const { container } = render(<MessageAgentTools toolResponse={toolResponse('f13_nonexistent_tool')} />)
    expect(container.textContent).toContain('f13_nonexistent_tool')
  })
})

describe('renderTool 透传 — input/output 原样到达渲染器（G-02-L1 等值判据）', () => {
  it('Read 渲染器收到未改写的 input/output', () => {
    const calls: Array<{ input?: unknown; output?: unknown }> = []
    const probe = (props: { input?: unknown; output?: unknown }) => {
      calls.push(props)
      return { key: 'probe', label: 'probe', children: null }
    }
    const original = toolRenderers[AgentToolsType.Read]
    ;(toolRenderers as Record<string, unknown>)[AgentToolsType.Read] = probe
    try {
      const input = { filePath: 'd:/eureka_agent/README.md' }
      const output = { type: 'text', text: 'file head' }
      renderTool(AgentToolsType.Read, input, output)
      expect(calls.length).toBe(1)
      expect(calls[0].input).toEqual(input)
      expect(calls[0].output).toEqual(output)
    } finally {
      ;(toolRenderers as Record<string, unknown>)[AgentToolsType.Read] = original
    }
  })
})

/**
 * WPD/WFTS 搜索回执：产品侧消费契约（add-only）。
 * 纯逻辑（不挂 React 树），锁定"识别 / 语义分类 / 零回归透传"三件事：
 * - 非回执输出一律 receipt=null（Glob/Grep 既有渲染零回归）；
 * - 空列表 ≠ 不存在：INCOMPLETE / absent_not_proven 不得判定为"没有找到"；
 * - ABSENT 只有完整覆盖 + claim 明确才判 absent_complete。
 */
describe('搜索回执 WPD/WFTS 归一与语义分类（纯逻辑）', () => {
  it('FOUND + 完整覆盖 → found；displayText 含内嵌部分结果', () => {
    const receipt = {
      state: 'FOUND',
      claim: 'match_found',
      coverage: { path_complete: true, content_complete: true, scanned: 12, candidates: 2 },
      next_action: 'trust',
      results: ['a.ts:1: foo', 'b.ts:9: bar']
    }
    const normalized = normalizeSearchOutput(receipt)
    expect(normalized.receipt).not.toBeNull()
    expect(normalized.displayText).toContain('a.ts:1')
    expect(classifySearchReceipt(normalized.receipt!)).toBe('found')
  })

  it('FOUND + 覆盖显式不完整 → found_partial（仍 ok=true，非"没有找到"）', () => {
    const normalized = normalizeSearchOutput({
      state: 'FOUND',
      claim: 'match_found',
      coverage: { path_complete: false, content_complete: true },
      matches: ['x:1']
    })
    expect(classifySearchReceipt(normalized.receipt!)).toBe('found_partial')
  })

  it('ABSENT + claim 完整且覆盖完整 → absent_complete（可显示"已完整搜索、无匹配"）', () => {
    const normalized = normalizeSearchOutput({
      state: 'ABSENT',
      claim: 'no_match_in_complete_universe',
      coverage: { path_complete: true, content_complete: true }
    })
    expect(classifySearchReceipt(normalized.receipt!)).toBe('absent_complete')
  })

  it('ABSENT 但覆盖未证 / claim 未证 → absent_not_proven（不得渲染成没有找到）', () => {
    const a = normalizeSearchOutput({
      state: 'ABSENT',
      claim: 'no_match_not_proven',
      coverage: { path_complete: true, content_complete: false }
    })
    const b = normalizeSearchOutput({
      state: 'ABSENT',
      claim: 'no_match_in_complete_universe',
      coverage: { path_complete: true }
    })
    expect(classifySearchReceipt(a.receipt!)).toBe('absent_not_proven')
    expect(classifySearchReceipt(b.receipt!)).toBe('absent_not_proven')
  })

  it('INCOMPLETE → incomplete（未完成 / 可继续 / 可缩小）', () => {
    const normalized = normalizeSearchOutput({
      state: 'INCOMPLETE',
      error_code: 'search_incomplete',
      coverage: { scanned: 5, content_complete: false },
      next_action: 'continue'
    })
    expect(classifySearchReceipt(normalized.receipt!)).toBe('incomplete')
  })

  it('非回执（grep v2 普通对象 / 字符串 / bash dict）→ receipt=null 零回归', () => {
    expect(
      normalizeSearchOutput({ matches: ['a'], count: 1, truncated: false, next_cursor: null, scanned_files: 5 }).receipt
    ).toBeNull()
    expect(normalizeSearchOutput('plain-output').receipt).toBeNull()
    expect(normalizeSearchOutput({ exit: 0, output: 'HELLO_STDOUT' }).receipt).toBeNull()
  })

  it('state 非枚举 / 仅 state 无信号字段 → 不误判为回执', () => {
    expect(normalizeSearchOutput({ state: 'running' }).receipt).toBeNull()
    expect(normalizeSearchOutput({ state: 'FOUND' }).receipt).toBeNull()
  })

  it('JSON 字符串形态回执 → 解析识别', () => {
    const normalized = normalizeSearchOutput(
      JSON.stringify({ state: 'FOUND', claim: 'match_found', results: ['p:1'] })
    )
    expect(normalized.receipt).not.toBeNull()
    expect(normalized.receipt!.state).toBe('FOUND')
    expect(normalized.displayText).toContain('p:1')
  })
})

describe('搜索回执 badge/banner 渲染 — 真 DOM 锚点（不吞 payload）', () => {
  const receiptResponse = (response: Record<string, unknown>): NormalToolResponse =>
    ({
      tool: { name: 'grep' },
      arguments: { pattern: 'foo' },
      response,
      status: 'success',
      toolCallId: 'tc_receipt'
    }) as unknown as NormalToolResponse

  it('INCOMPLETE：label badge 锚点出现 + Grep 渲染器收到 displayText（部分结果不吞）', () => {
    const calls: Array<{ output?: unknown }> = []
    const probe = (props: { input?: unknown; output?: unknown }) => {
      calls.push(props)
      return { key: 'grep-probe', label: 'grep', children: null }
    }
    const original = toolRenderers[AgentToolsType.Grep]
    ;(toolRenderers as Record<string, unknown>)[AgentToolsType.Grep] = probe
    try {
      const { container } = render(
        <MessageAgentTools
          toolResponse={receiptResponse({
            state: 'INCOMPLETE',
            error_code: 'search_incomplete',
            coverage: { scanned: 5, content_complete: false },
            next_action: 'continue',
            matches: ['a.ts:1: foo']
          })}
        />
      )
      const badge = container.querySelector('[data-search-receipt="1"]')
      expect(badge).not.toBeNull()
      expect(badge!.getAttribute('data-search-receipt-state')).toBe('INCOMPLETE')
      expect(badge!.getAttribute('data-search-receipt-verdict')).toBe('incomplete')
      // 部分结果经 displayText 传给原 Grep 渲染器（未吞 payload）
      expect(calls.length).toBe(1)
      expect(String(calls[0].output)).toContain('a.ts:1')
    } finally {
      ;(toolRenderers as Record<string, unknown>)[AgentToolsType.Grep] = original
    }
  })

  it('ABSENT 未证：badge verdict=absent_not_proven（不得渲染成完整无匹配）', () => {
    const { container } = render(
      <MessageAgentTools
        toolResponse={receiptResponse({
          state: 'ABSENT',
          claim: 'no_match_not_proven',
          coverage: { path_complete: true, content_complete: false },
          next_action: 'narrow'
        })}
      />
    )
    const badge = container.querySelector('[data-search-receipt="1"]')
    expect(badge).not.toBeNull()
    expect(badge!.getAttribute('data-search-receipt-verdict')).toBe('absent_not_proven')
  })
})

/**
 * WPD/WFTS 搜索回执 —— 传输（失败帧→response）+ 渲染消费契约（2026-12-08）。
 *
 * 人类授权（2026-12-08，D2=B）：ok=false 仅当 state=INCOMPLETE 且无正 witness；
 * app 传输必须保留 data.result（coverage/next_action/resume/partial results），
 * UI 不得吞 payload。
 *
 * 覆盖：
 *  A. renderer 修复 `ToolCallChunkHandler.handleToolError`（授权文件 #5）：
 *     ① search_incomplete 失败帧（带 output=result）→ response=result（且 status 仍 error）；
 *     ② 普通失败帧（无 output）→ response=error（行为与改前一致）；
 *     ③ 无 result 的失败帧不崩；
 *     ④ 非回执 output（如 {detail}）→ 仍用 error（非搜索零回归）。
 *  B. UI `MessageAgentTools`（index.tsx 授权区段）：
 *     ok=false INCOMPLETE（status='error' + response=receipt）→ badge 出现（不吞），
 *     展开后详情 banner 暴露 coverage/next_action/resume；
 *     FOUND partial / ABSENT complete / 旧 v2 形状各自正确。
 *
 * 纯逻辑 + 轻渲染；jsdom renderer project 可跑（§4.8 U-3=A 例外）。
 */
import { fireEvent, render, waitFor } from '@testing-library/react'
import React from 'react'
import { describe, expect, it, vi } from 'vitest'

import { ToolCallChunkHandler } from '@renderer/aiCore/chunk/handleToolCallChunk'
import type { NormalToolResponse } from '@renderer/types'
import { ChunkType } from '@renderer/types/chunk'

import { MessageAgentTools } from '../index'
import { classifySearchReceipt, isScanIncomplete, normalizeSearchOutput } from '../types'

vi.mock('@renderer/store', async () => {
  const { useSyncExternalStore } = await import('react')
  const state = { toolPermissions: { requests: {} } }
  const listeners = new Set<() => void>()
  return {
    useAppDispatch: () => () => {},
    useAppSelector: (selector: (s: never) => unknown) =>
      selector(useSyncExternalStore(() => () => {}, () => state) as never),
    useAppStore: () => ({
      getState: () => state,
      subscribe: (l: () => void) => {
        listeners.add(l)
        return () => listeners.delete(l)
      }
    }),
    persistor: {},
    handleSaveData: vi.fn(),
    default: {}
  }
})

// §4.8：切断 handleToolCallChunk → KnowledgeService → store/assistants ↔ AssistantService
// 的 TDZ 环（AGENTS §4.8 已知环；blockStateGuard 同款 recipe）。
vi.mock('@logger', () => {
  const noop = () => {}
  const ctx = { warn: noop, error: noop, info: noop, debug: noop, silly: noop, verbose: noop }
  return { loggerService: { ...ctx, withContext: () => ctx } }
})
vi.mock('@renderer/services/KnowledgeService', () => ({ processKnowledgeReferences: vi.fn() }))

type AnyChunk = Record<string, any>

function seedActive(callId: string, name = 'grep') {
  ToolCallChunkHandler.addActiveToolCall(callId, {
    toolCallId: callId,
    toolName: name,
    args: { pattern: 'foo' },
    tool: { name } as any
  })
}

function driveError(chunk: AnyChunk): AnyChunk[] {
  const chunks: AnyChunk[] = []
  const handler = new ToolCallChunkHandler((c) => chunks.push(c as AnyChunk), [])
  handler.handleToolError(chunk as any)
  return chunks
}

const INCOMPLETE_RECEIPT = {
  state: 'INCOMPLETE',
  claim: 'no_match_not_proven',
  next_action: 'continue',
  resume: 'eyJ2IjoxfQ==',
  matches: [],
  coverage: { path_complete: false, content_complete: false, scanned: 5, candidates: 5 }
}

describe('A. ToolCallChunkHandler.handleToolError — 失败帧搜索回执保留（不吞 payload）', () => {
  it('① search_incomplete 失败帧带 output=result → response=result，status 仍 error', () => {
    seedActive('tc_search_1')
    const input = { pattern: 'foo' }
    const chunks = driveError({
      type: 'tool-error',
      toolCallId: 'tc_search_1',
      error: { name: 'KernelStepError', message: 'search_incomplete' },
      output: INCOMPLETE_RECEIPT,
      input
    })
    expect(chunks.length).toBe(1)
    expect(chunks[0].type).toBe(ChunkType.MCP_TOOL_COMPLETE)
    const resp = chunks[0].responses[0]
    expect(resp.status).toBe('error')
    expect(resp.response).toEqual(INCOMPLETE_RECEIPT)
    expect(resp.arguments).toEqual(input)
  })

  it('② 普通失败帧（无 output）→ response=error（行为与改前一致）', () => {
    seedActive('tc_ord_1')
    const err = { name: 'E', message: 'boom' }
    const chunks = driveError({ type: 'tool-error', toolCallId: 'tc_ord_1', error: err })
    expect(chunks.length).toBe(1)
    expect(chunks[0].responses[0].status).toBe('error')
    expect(chunks[0].responses[0].response).toBe(err)
  })

  it('③ 无 result 的失败帧不崩（error 兜底）', () => {
    seedActive('tc_nonres_1')
    const err = { name: 'E', message: 'x' }
    const chunks = driveError({ type: 'tool-error', toolCallId: 'tc_nonres_1', error: err })
    expect(chunks.length).toBe(1)
    expect(chunks[0].responses[0].response).toBe(err)
  })

  it('④ 非回执 output（如 {detail}）→ 仍用 error（非搜索零回归）', () => {
    seedActive('tc_ord_2')
    const err = { name: 'E', message: 'denied' }
    const chunks = driveError({ type: 'tool-error', toolCallId: 'tc_ord_2', error: err, output: { detail: 'denied' } })
    expect(chunks[0].responses[0].response).toBe(err)
  })
})

function toolResponse(response: unknown, status: string): NormalToolResponse {
  return {
    tool: { name: 'grep' },
    arguments: { pattern: 'foo' },
    response,
    status,
    toolCallId: 'tc_ui'
  } as unknown as NormalToolResponse
}

function mount(response: unknown, status: string) {
  return render(React.createElement(MessageAgentTools, { toolResponse: toolResponse(response, status) }))
}

describe('B. MessageAgentTools 回执 UI — ok=false INCOMPLETE 不吞 payload', () => {
  it('status=error + INCOMPLETE receipt → badge 出现（状态未吞）+ 展开后 coverage/next_action/resume 可见', async () => {
    const { container } = mount(INCOMPLETE_RECEIPT, 'error')
    const badge = container.querySelector('[data-search-receipt="1"]')
    expect(badge).not.toBeNull()
    expect(badge!.getAttribute('data-search-receipt-state')).toBe('INCOMPLETE')
    expect(badge!.getAttribute('data-search-receipt-verdict')).toBe('incomplete')

    const header = container.querySelector('.ant-collapse-header')
    expect(header).not.toBeNull()
    fireEvent.click(header as Element)
    await waitFor(() => {
      expect(container.querySelector('[data-search-receipt-detail="1"]')).not.toBeNull()
    })
    expect(container.querySelector('[data-search-receipt-next-action="continue"]')).not.toBeNull()
    expect(container.querySelector('[data-search-receipt-resume="1"]')).not.toBeNull()
    expect(container.querySelector('[data-search-receipt-scanned="5"]')).not.toBeNull()
    expect(container.querySelector('[data-search-receipt-partial="1"]')).not.toBeNull()
  })

  it('FOUND 部分覆盖 → badge verdict=found_partial', () => {
    const { container } = mount(
      {
        state: 'FOUND',
        claim: 'match_found',
        next_action: 'continue',
        coverage: { path_complete: false, content_complete: false },
        matches: [{ path: 'a.ts', line: 1, text: 'foo' }]
      },
      'done'
    )
    const badge = container.querySelector('[data-search-receipt="1"]')
    expect(badge).not.toBeNull()
    expect(badge!.getAttribute('data-search-receipt-verdict')).toBe('found_partial')
  })

  it('ABSENT 完整覆盖 → badge verdict=absent_complete', () => {
    const { container } = mount(
      {
        state: 'ABSENT',
        claim: 'no_match_in_complete_universe',
        next_action: 'trust',
        coverage: { path_complete: true, content_complete: true, scanned: 42 },
        matches: []
      },
      'done'
    )
    const badge = container.querySelector('[data-search-receipt="1"]')
    expect(badge).not.toBeNull()
    expect(badge!.getAttribute('data-search-receipt-verdict')).toBe('absent_complete')
  })

  it('旧 v2 形状（无 state/coverage）→ 无回执 badge，原样透传', () => {
    const { container } = mount(
      { matches: [{ path: 'b.ts', line: 2, text: 'bar' }], count: 1, truncated: false, next_cursor: null, scanned_files: 7, engine: 'walk' },
      'done'
    )
    expect(container.querySelector('[data-search-receipt="1"]')).toBeNull()
  })
})

/**
 * C. A 线 add-only（2026-12-08）：`content.scan_incomplete` / `content.message`。
 * normalize 保留字段；classify 对 scan_incomplete/INCOMPLETE 不判“完整/可信”；
 * UI banner 暴露 scan-incomplete 警示 + message（不破坏 coverage/next_action）。
 */
describe('C. scan_incomplete / message（A 线 add-only）', () => {
  it('normalize 保留 scan_incomplete/message 字段', () => {
    const n = normalizeSearchOutput({
      state: 'INCOMPLETE',
      claim: 'no_match_not_proven',
      scan_incomplete: true,
      message: 'budget exceeded',
      coverage: { path_complete: false, content_complete: false }
    })
    expect(n.receipt).not.toBeNull()
    expect(n.receipt!.scan_incomplete).toBe(true)
    expect(n.receipt!.message).toBe('budget exceeded')
    expect(isScanIncomplete(n.receipt!)).toBe(true)
  })

  it('INCOMPLETE + scan_incomplete → verdict incomplete', () => {
    expect(classifySearchReceipt({ state: 'INCOMPLETE', scan_incomplete: true })).toBe('incomplete')
  })

  it('FOUND + scan_incomplete → found_partial（非完整/可信）', () => {
    expect(
      classifySearchReceipt({ state: 'FOUND', claim: 'match_found', scan_incomplete: true } as never)
    ).toBe('found_partial')
  })

  it('ABSENT + scan_incomplete=false + 完整覆盖 → absent_complete', () => {
    expect(
      classifySearchReceipt({
        state: 'ABSENT',
        claim: 'no_match_in_complete_universe',
        scan_incomplete: false,
        coverage: { path_complete: true, content_complete: true }
      })
    ).toBe('absent_complete')
  })

  it('ABSENT + scan_incomplete=true → absent_not_proven（不得显示完整无匹配）', () => {
    expect(
      classifySearchReceipt({
        state: 'ABSENT',
        claim: 'no_match_in_complete_universe',
        scan_incomplete: true,
        coverage: { path_complete: true, content_complete: true }
      })
    ).toBe('absent_not_proven')
  })

  it('UI: INCOMPLETE+scan_incomplete+message → banner 暴露 scan/message 锚点 + 文本', async () => {
    const receipt = {
      state: 'INCOMPLETE',
      claim: 'no_match_not_proven',
      scan_incomplete: true,
      message: 'SCAN_BUDGET_MSG',
      coverage: { path_complete: false, content_complete: false, scanned: 5 },
      matches: []
    }
    const { container } = mount(receipt, 'error')
    expect(container.querySelector('[data-search-receipt="1"]')!.getAttribute('data-search-receipt-verdict')).toBe(
      'incomplete'
    )
    const header = container.querySelector('.ant-collapse-header')
    fireEvent.click(header as Element)
    await waitFor(() => expect(container.querySelector('[data-search-receipt-detail="1"]')).not.toBeNull())
    expect(container.querySelector('[data-search-receipt-scan-incomplete="1"]')).not.toBeNull()
    expect(container.querySelector('[data-search-receipt-message="1"]')).not.toBeNull()
    expect(container.textContent).toContain('SCAN_BUDGET_MSG')
  })

  it('UI: FOUND+scan_incomplete+message → badge found_partial + banner 暴露 scan/message', async () => {
    const receipt = {
      state: 'FOUND',
      claim: 'match_found',
      scan_incomplete: true,
      message: 'PARTIAL_MSG',
      coverage: { path_complete: false, content_complete: false },
      matches: [{ path: 'a.ts', line: 1, text: 'foo' }]
    }
    const { container } = mount(receipt, 'done')
    expect(container.querySelector('[data-search-receipt="1"]')!.getAttribute('data-search-receipt-verdict')).toBe(
      'found_partial'
    )
    const header = container.querySelector('.ant-collapse-header')
    fireEvent.click(header as Element)
    await waitFor(() => expect(container.querySelector('[data-search-receipt-detail="1"]')).not.toBeNull())
    expect(container.querySelector('[data-search-receipt-scan-incomplete="1"]')).not.toBeNull()
    expect(container.textContent).toContain('PARTIAL_MSG')
  })

  it('旧 v2 无 scan_incomplete/message → 仍不误判回执（透传）', () => {
    expect(normalizeSearchOutput({ matches: ['a'], count: 1, engine: 'walk' }).receipt).toBeNull()
  })
})

/**
 * 问题6「工具调用块渲染失败」修复回归测试（2026-12-01）。
 *
 * 根因：核 tool.result 的 content 为结构化 dict（bash → {exit,output}、skill →
 * {name,directory,output}），渲染层按字符串处理时 `output.slice`/`.split` 抛
 * TypeError → ErrorBoundary 显示「此内容块渲染失败」。
 *
 * 红先证（修复前应红）：
 * - truncateOutput({a:1}) → TypeError: output.slice is not a function；
 * - countLines({a:1}) → TypeError: output.split is not a function；
 * - renderTool(TodoWrite,…) → TypeError（toolRenderers[TodoWrite] undefined）。
 * 修复后三者均不抛，且能显示文本内容。
 *
 * 本文件为纯逻辑（不挂载 React 树），按 AGENTS §4.8 U-3=A 例外走 jsdom renderer project。
 */
import { render } from '@testing-library/react'
import type { CollapseProps } from 'antd'
import { describe, expect, it, vi } from 'vitest'

import type { NormalToolResponse } from '@renderer/types'
import { countLines, truncateOutput } from '../../shared/truncateOutput'
import { MessageAgentTools, renderTool, toolRenderers } from '../index'
import { AgentToolsType, resolveAgentToolType } from '../types'

// MessageAgentTools 读 store（selectPendingPermission）；沿用 ToolDispatch 同款最小 mock。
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

describe('问题6 主修：truncateOutput 对非 string（结构化 dict）不再崩溃', () => {
  it('任意对象输入不抛且返回合法 TruncateResult 契约', () => {
    // 反事实锚：旧实现下这一行会抛 TypeError: output.slice is not a function
    const result = truncateOutput({ a: 1 })
    expect(result).toEqual({ data: expect.any(String), isTruncated: false, originalLength: expect.any(Number) })
    expect(typeof result.data).toBe('string')
  })

  it('bash 结构化输出 {exit,output} → 显示 stdout 内容', () => {
    const result = truncateOutput({ exit: 0, truncated: false, output: 'HELLO_STDOUT_LINE' })
    expect(result.data).toContain('HELLO_STDOUT_LINE')
    expect(result.isTruncated).toBe(false)
  })

  it('skill 结构化输出 {name,directory,output} → 显示内容', () => {
    const result = truncateOutput({ name: 'mdlt-machinery', directory: 'D:/x', output: 'SKILL_BODY_TOKEN' })
    expect(result.data).toContain('SKILL_BODY_TOKEN')
  })

  it('无文本字段对象 → JSON.stringify 兜底不抛', () => {
    const result = truncateOutput({ child_session_id: 'ses_x', arm: 'general', status: 'completed' })
    expect(result.data).toContain('ses_x')
  })

  it('string 输入契约零回归', () => {
    const result = truncateOutput('plain-output')
    expect(result).toEqual({ data: 'plain-output', isTruncated: false, originalLength: 12 })
  })

  it('countLines 对 dict 不抛', () => {
    expect(() => countLines({ a: 1 })).not.toThrow()
    expect(countLines({ output: 'a\nb\n' })).toBe(2)
  })
})

describe('问题6 纵深：renderTool 对缺失渲染器兜底不崩', () => {
  it('TodoWrite 无专用渲染器（结构性事实）', () => {
    expect(toolRenderers[AgentToolsType.TodoWrite]).toBeUndefined()
  })

  it('renderTool(TodoWrite) 改前抛 TypeError → 改后返回 fallback（组件渲染内调用）', () => {
    let returned: NonNullable<CollapseProps['items']>[number] | undefined
    const Probe = () => {
      // UnknownToolRenderer 内会调 useContext/useTranslation → 必须在组件渲染内执行
      returned = renderTool(AgentToolsType.TodoWrite, { todos: [] }, {})
      return <span data-testid="probe-ok">ok</span>
    }
    const { getByTestId } = render(<Probe />)
    expect(getByTestId('probe-ok')).toBeTruthy()
    expect(returned).toBeTruthy()
    expect(returned!.key).toBe('unknown-tool')
  })

  it('resolveAgentToolType("todowrite") 归一为 TodoWrite（小写核名）', () => {
    expect(resolveAgentToolType('todowrite')).toBe(AgentToolsType.TodoWrite)
  })

  it('MessageAgentTools 收到小写 todowrite → 消息流不渲染（null，不落 renderTool 崩溃）', () => {
    const toolResponse = {
      tool: { name: 'todowrite' },
      arguments: { todos: [] },
      response: undefined,
      status: 'done',
      toolCallId: 'tc_fix6'
    } as unknown as NormalToolResponse
    const { container } = render(<MessageAgentTools toolResponse={toolResponse} />)
    expect(container.innerHTML).toBe('')
  })
})

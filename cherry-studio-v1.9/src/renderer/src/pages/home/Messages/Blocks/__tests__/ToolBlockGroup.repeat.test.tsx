import type { MessageBlock, ToolMessageBlock } from '@renderer/types/newMessage'
import { MessageBlockStatus, MessageBlockType } from '@renderer/types/newMessage'
import { render, screen } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import ToolHeader from '../../Tools/ToolHeader'
import { getPureRepeatToolName, groupRepeatToolRuns } from '../ToolBlockGroup'

vi.mock('react-i18next', async (importOriginal) => {
  const actual = (await importOriginal()) as Record<string, unknown>
  const labels: Record<string, string> = {
    'message.tools.labels.bash': '执行命令',
    'message.tools.labels.readFile': '读取文件',
    'message.tools.labels.write': '写入文件',
    'message.tools.labels.list': '列出文件'
  }
  return {
    ...actual,
    useTranslation: () => ({ t: (key: string) => labels[key] ?? key })
  }
})

const base = { messageId: 'm1', createdAt: '2026-12-02T00:00:00.000Z' }

function tool(id: string, name: string, completed = true): ToolMessageBlock {
  return {
    ...base,
    id,
    type: MessageBlockType.TOOL,
    toolId: `t-${id}`,
    toolName: name,
    status: completed ? MessageBlockStatus.SUCCESS : MessageBlockStatus.STREAMING
  } as ToolMessageBlock
}

function thinking(id: string): MessageBlock {
  return {
    ...base,
    id,
    type: MessageBlockType.THINKING,
    content: 'reasoning',
    thinking_millsec: 5,
    status: MessageBlockStatus.SUCCESS
  } as unknown as MessageBlock
}

function subagent(id: string): MessageBlock {
  return {
    ...base,
    id,
    type: MessageBlockType.SUBAGENT,
    subagent: { name: 'Homura', kind: 'governance' },
    ref: 'S2:1',
    task: 'write anchor',
    status: MessageBlockStatus.DONE
  } as unknown as MessageBlock
}

describe('groupRepeatToolRuns', () => {
  it('连续 3 个同名 completed 合并为 1 个 repeat，count=3', () => {
    const groups = groupRepeatToolRuns([tool('1', 'Read'), tool('2', 'Read'), tool('3', 'Read')])
    expect(groups).toHaveLength(1)
    expect(groups[0].kind).toBe('repeat')
    if (groups[0].kind === 'repeat') {
      expect(groups[0].toolName).toBe('Read')
      expect(groups[0].blocks).toHaveLength(3)
    }
  })

  it('同名中间夹 thinking → 断开为两段，thinking 不并入 run', () => {
    const groups = groupRepeatToolRuns([
      tool('1', 'Read'),
      tool('2', 'Read'),
      thinking('t1'),
      tool('3', 'Read'),
      tool('4', 'Read')
    ])
    expect(groups.map((g) => g.kind)).toEqual(['repeat', 'single', 'repeat'])
    const middle = groups[1]
    expect(middle.kind).toBe('single')
    if (middle.kind === 'single') expect(middle.block.type).toBe(MessageBlockType.THINKING)
    if (groups[0].kind === 'repeat') expect(groups[0].blocks).toHaveLength(2)
    if (groups[2].kind === 'repeat') expect(groups[2].blocks).toHaveLength(2)
  })

  it('两个不同工具名相邻 → 两个段', () => {
    const groups = groupRepeatToolRuns([tool('1', 'Read'), tool('2', 'Write')])
    expect(groups).toHaveLength(2)
    expect(groups.every((g) => g.kind === 'single')).toBe(true)
  })

  it('含未完成块 → 不合并（保持 single）', () => {
    const groups = groupRepeatToolRuns([tool('1', 'Read', true), tool('2', 'Read', false), tool('3', 'Read', true)])
    expect(groups).toHaveLength(3)
    expect(groups.every((g) => g.kind === 'single')).toBe(true)
  })

  it('委派/非 TOOL 块不进入 repeat', () => {
    const groups = groupRepeatToolRuns([subagent('s1'), tool('1', 'Read'), tool('2', 'Read')])
    expect(groups).toHaveLength(2)
    expect(groups[0].kind).toBe('single')
    if (groups[0].kind === 'single') expect(groups[0].block.type).toBe(MessageBlockType.SUBAGENT)
    expect(groups[1].kind).toBe('repeat')
  })

  it('工具名回退 metadata.rawMcpToolResponse.tool.name', () => {
    const a = { ...tool('1', ''), toolName: undefined, metadata: { rawMcpToolResponse: { tool: { name: 'Bash' } } } }
    const b = { ...tool('2', ''), toolName: undefined, metadata: { rawMcpToolResponse: { tool: { name: 'Bash' } } } }
    const groups = groupRepeatToolRuns([a as ToolMessageBlock, b as ToolMessageBlock])
    expect(groups).toHaveLength(1)
    expect(groups[0].kind).toBe('repeat')
    if (groups[0].kind === 'repeat') expect(groups[0].toolName).toBe('Bash')
  })
})

describe('getPureRepeatToolName（折叠头「工具名 ×N」）', () => {
  it('组内全部同名 TOOL 且 >=2 → 返回工具名', () => {
    expect(getPureRepeatToolName([tool('1', 'Bash'), tool('2', 'Bash'), tool('3', 'Bash')])).toBe('Bash')
  })

  it('组内混入 thinking → null（保留既有聚合头）', () => {
    expect(getPureRepeatToolName([tool('1', 'Bash'), thinking('t1'), tool('2', 'Bash')])).toBeNull()
  })

  it('不同工具名 → null', () => {
    expect(getPureRepeatToolName([tool('1', 'Bash'), tool('2', 'Read')])).toBeNull()
  })

  it('单个工具 → null（不折叠）', () => {
    expect(getPureRepeatToolName([tool('1', 'Bash')])).toBeNull()
  })
})

describe('ToolHeader 小写核工具名归一（折叠头显示工具标签）', () => {
  it('bash/read/write/list → 中文工具标签（不显示原始小写名）', () => {
    const { rerender } = render(<ToolHeader toolName="bash" showStatus={false} />)
    expect(screen.getByText('执行命令')).toBeInTheDocument()
    expect(screen.queryByText('bash')).toBeNull()

    rerender(<ToolHeader toolName="read" showStatus={false} />)
    expect(screen.getByText('读取文件')).toBeInTheDocument()
    expect(screen.queryByText('read')).toBeNull()

    rerender(<ToolHeader toolName="write" showStatus={false} />)
    expect(screen.getByText('写入文件')).toBeInTheDocument()
    expect(screen.queryByText('write')).toBeNull()

    rerender(<ToolHeader toolName="list" showStatus={false} />)
    expect(screen.getByText('列出文件')).toBeInTheDocument()
    expect(screen.queryByText('list')).toBeNull()
  })

  it('纯同名组折叠头：工具标签 + ×N（与 GroupHeaderContent 同款 ToolHeader 组合）', () => {
    render(<ToolHeader toolName="bash" variant="collapse-label" showStatus={false} stats="×3" />)
    expect(screen.getByText('执行命令')).toBeInTheDocument()
    expect(screen.getByText('×3')).toBeInTheDocument()
  })
})

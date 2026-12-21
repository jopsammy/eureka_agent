import { fireEvent, render } from '@testing-library/react'
import { describe, expect, it, vi } from 'vitest'

import { buildClusterTree } from '@renderer/services/subagent/clusterTree'

import { NodeDetailCard } from '../NodeDetailCard'

const vm = buildClusterTree({
  rootId: 'root',
  nodes: [{ id: 'child-r7', parentId: 'root', displayName: 'worker' }],
  stateOf: (id) => (id === 'root' ? 'running' : 'cancelled')
})
const node = vm.nodes['child-r7']

const openReport = () => {
  fireEvent.click(document.querySelector('[data-review-open="detail"]') as HTMLElement)
  return document.querySelector('[data-review-section="report"]') as HTMLElement
}

describe('R7 汇报来源标签', () => {
  it('真实 block decision + 终止信息 ⇒ 汇报内容为真实 decision，来源=block', () => {
    render(
      <NodeDetailCard
        node={node}
        vm={vm}
        onClose={vi.fn()}
        detail={{
          task: '执行任务',
          decision: '上级实际收到的真实汇报',
          decisionSource: 'block',
          termination: { reason: '方向调整', reasonCode: 'direction_drift' }
        }}
      />
    )
    const report = openReport()
    expect(report.textContent).toContain('上级实际收到的真实汇报')
    expect(report.getAttribute('data-detail-source')).toBe('block')
    expect(report.textContent).not.toContain('终止摘要（无真实子会话汇报）')
    expect(() => expect(report.getAttribute('data-detail-source')).toBe('termination')).toThrow()
  })

  it('无真实汇报 ⇒ 来源=termination，且不冒充子→父投递', () => {
    render(
      <NodeDetailCard
        node={node}
        vm={vm}
        onClose={vi.fn()}
        detail={{
          task: '执行任务',
          termination: { reason: '方向调整', reasonCode: 'direction_drift' }
        }}
      />
    )
    const report = openReport()
    expect(report.getAttribute('data-detail-source')).toBe('termination')
    expect(report.textContent).toContain('终止摘要（无真实子会话汇报）')
    expect(report.textContent).toContain('无最终汇报')
    expect(() => expect(report.getAttribute('data-detail-source')).toBe('block')).toThrow()
  })
})


// ===== f27 R8 E3：三态（real / termination / none）+ 诚实空态 =====
const vmDone = buildClusterTree({
  rootId: 'root',
  nodes: [{ id: 'child-r8e3', parentId: 'root', displayName: 'worker' }],
  stateOf: (id) => (id === 'root' ? 'running' : 'succeeded')
})
const nodeDone = vmDone.nodes['child-r8e3']
const GENERIC = '核态对账：task 类子会话已收口（协调器观测）'

const openReportDone = () => {
  fireEvent.click(document.querySelector('[data-review-open="detail"]') as HTMLElement)
  return document.querySelector('[data-review-section="report"]') as HTMLElement
}

const childDetail = (overrides: Record<string, unknown> = {}) =>
  ({
    status: 'ready',
    task: '子会话任务',
    report: null,
    tools: 0,
    elapsedMs: null,
    startedAt: null,
    endedAt: null,
    source: 'message',
    error: null,
    lastTool: null,
    ...overrides
  }) as never

describe('R8 E3 汇报来源（real / termination / none）', () => {
  it('真实子会话汇报 > 块通用对账文案 ⇒ message 胜出，且不显示对账文案', () => {
    render(
      <NodeDetailCard
        node={nodeDone}
        vm={vmDone}
        onClose={vi.fn()}
        childDetail={childDetail({ report: 'general' })}
        detail={{ task: '并行测试A', decision: GENERIC, decisionSource: 'block' }}
      />
    )
    const report = openReportDone()
    expect(report.textContent).toContain('general')
    expect(report.textContent).not.toContain('核态对账')
    expect(report.getAttribute('data-detail-source')).toBe('message')
    expect(report.querySelector('[data-review-empty="true"]')).toBeNull()

    // 红先证：若块通用文案压过子会话消息，本断言必抛
    expect(() => expect(report.textContent).toContain('核态对账')).toThrow()
  })

  it('无子会话消息 + 块真实 decision ⇒ block 来源', () => {
    render(
      <NodeDetailCard
        node={nodeDone}
        vm={vmDone}
        onClose={vi.fn()}
        detail={{ task: '任务', decision: '真实子→父投递', decisionSource: 'block' }}
      />
    )
    const report = openReportDone()
    expect(report.textContent).toContain('真实子→父投递')
    expect(report.getAttribute('data-detail-source')).toBe('block')
    expect(() => expect(report.getAttribute('data-detail-source')).toBe('message')).toThrow()
  })

  it('块通用对账且无其他来源 ⇒ 诚实空态「无汇报」（不是数据未接入）', () => {
    render(
      <NodeDetailCard
        node={nodeDone}
        vm={vmDone}
        onClose={vi.fn()}
        detail={{ task: '任务', decision: GENERIC, decisionSource: 'block' }}
      />
    )
    const report = openReportDone()
    expect(report.textContent).toContain('无汇报')
    expect(report.textContent).not.toContain('数据未接入')
    expect(report.textContent).not.toContain('核态对账')
    expect(() => expect(report.textContent).toContain('核态对账')).toThrow()
  })

  it('读取中 ⇒ 正在读取子会话…（不是数据未接入）', () => {
    render(
      <NodeDetailCard
        node={nodeDone}
        vm={vmDone}
        onClose={vi.fn()}
        childDetail={childDetail({ status: 'loading', report: null })}
        detail={{ task: '任务' }}
      />
    )
    const report = openReportDone()
    expect(report.textContent).toContain('正在读取子会话…')
    expect(report.textContent).not.toContain('数据未接入')
    expect(() => expect(report.textContent).toContain('数据未接入')).toThrow()
  })

  it('读取失败且无来源 ⇒ 数据未接入 + 失败原因可见', () => {
    render(
      <NodeDetailCard
        node={nodeDone}
        vm={vmDone}
        onClose={vi.fn()}
        childDetail={childDetail({ status: 'error', report: null, error: '读取失败：ipc boom' })}
        detail={{ task: '任务' }}
      />
    )
    const report = openReportDone()
    expect(report.textContent).toContain('数据未接入')
    expect(report.textContent).toContain('ipc boom')
    expect(() => expect(report.textContent).not.toContain('数据未接入')).toThrow()
  })

  it('仅终止事实（无真实汇报）⇒ termination + 明确标注', () => {
    render(
      <NodeDetailCard
        node={nodeDone}
        vm={vmDone}
        onClose={vi.fn()}
        detail={{ task: '任务', termination: { reason: '计划有变', reasonCode: 'human_note' } }}
      />
    )
    const report = openReportDone()
    expect(report.getAttribute('data-detail-source')).toBe('termination')
    expect(report.textContent).toContain('终止摘要（无真实子会话汇报）')
    expect(report.textContent).toContain('无最终汇报')
    expect(() => expect(report.getAttribute('data-detail-source')).toBe('block')).toThrow()
  })

  it('R8 P：report=termination 不得把任务区也标成终止摘要（来源分区独立）', () => {
    render(
      <NodeDetailCard
        node={nodeDone}
        vm={vmDone}
        onClose={vi.fn()}
        childDetail={childDetail({ status: 'loading', task: null, report: null })}
        detail={{ task: null, termination: { reason: '计划有变', reasonCode: 'human_note' } }}
      />
    )
    const report = openReportDone()
    expect(report.getAttribute('data-detail-source')).toBe('termination')
    const task = document.querySelector('[data-review-section="task"]') as HTMLElement
    expect(task, '自检：任务区锚点命中 > 0').not.toBeNull()
    expect(task.getAttribute('data-detail-source'), '任务区无来源，不得继承 report 的 termination').toBeNull()
    expect(task.textContent).not.toContain('终止摘要（无真实子会话汇报）')
    expect(task.textContent).toContain('正在读取子会话…')
    // 红先证：若任务区继承 report source，本断言必抛
    expect(() => expect(task.getAttribute('data-detail-source')).toBe('termination')).toThrow()
  })

  it('R8 P：真实子会话汇报 + 终止事实 ⇒ message 优先，不被终止摘要覆盖', () => {
    render(
      <NodeDetailCard
        node={nodeDone}
        vm={vmDone}
        onClose={vi.fn()}
        childDetail={childDetail({ report: '终止前完成的真实汇报' })}
        detail={{ termination: { reason: '计划有变', reasonCode: 'human_note' } }}
      />
    )
    const report = openReportDone()
    expect(report.getAttribute('data-detail-source')).toBe('message')
    expect(report.textContent).toContain('终止前完成的真实汇报')
    expect(report.textContent).not.toContain('终止摘要（无真实子会话汇报）')
    expect(() => expect(report.getAttribute('data-detail-source')).toBe('termination')).toThrow()
  })

  it('R8 P：无 fact 的终止回执保留原文（不被泛化「无理由」摘要覆盖，O-2）', () => {
    render(
      <NodeDetailCard
        node={node}
        vm={vm}
        onClose={vi.fn()}
        childDetail={childDetail({ status: 'ready', task: '任务', report: null })}
        detail={{ decision: '人类终止（已取消）', decisionSource: 'termination' }}
      />
    )
    const report = openReport()
    expect(report.getAttribute('data-detail-source')).toBe('termination')
    expect(report.textContent).toContain('人类终止（已取消）')
    expect(report.textContent).not.toContain('人类终止（无理由）')
    expect(() => expect(report.textContent).toContain('人类终止（无理由）')).toThrow()
  })
})

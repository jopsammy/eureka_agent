import { describe, expect, it } from 'vitest'

import {
  isAuthorityStatusText,
  isCoordinatorReconciliationText,
  isRealBlockDecision,
  isTerminationSummaryText,
  resolveReportSource
} from '../view/reportSourceModel'

const GENERIC = '核态对账：task 类子会话已收口（协调器观测）'

describe('R8 E3/P 汇报来源三态', () => {
  it('子会话真实汇报 > 块真实 decision', () => {
    const result = resolveReportSource({
      childReport: '子代理真实汇报：名字=general',
      blockDecision: '块里也有一份汇报正文',
      decisionSource: 'block'
    })
    expect(result.source).toBe('message')
    expect(result.text).toContain('名字=general')
    expect(() => expect(result.source).toBe('block')).toThrow()
  })

  it('无子会话消息 ⇒ 块真实 decision 作为 real/block', () => {
    const result = resolveReportSource({ blockDecision: '子→父真实投递正文', decisionSource: 'block' })
    expect(result.source).toBe('block')
    expect(result.text).toBe('子→父真实投递正文')
  })

  it('协调器通用对账不得冒充真实汇报', () => {
    expect(isCoordinatorReconciliationText(GENERIC)).toBe(true)
    const result = resolveReportSource({ blockDecision: GENERIC, decisionSource: 'block' })
    expect(result.kind).toBe('none')
    expect(result.placeholder).toBe('无汇报')
  })

  it('真实生产终止回执（CJK 前缀）⇒ termination', () => {
    for (const text of [
      '人类终止（已取消）',
      '人类终止 · 方向不对',
      '人类终止（无理由）',
      '停止确证：子会话已被人类中止',
      '执行失败 · 方向不对',
      '执行失败'
    ]) {
      expect(isTerminationSummaryText(text)).toBe(true)
      expect(isRealBlockDecision(text, 'block')).toBe(false)
      const result = resolveReportSource({ blockDecision: text, decisionSource: 'block' })
      expect(result.kind).toBe('termination')
      expect(result.source).toBe('termination')
      expect(() => expect(result.source).toBe('block')).toThrow()
    }
  })

  it('run 重激活 / 权威状态戳 ⇒ none，不是真实汇报', () => {
    for (const text of [
      'run 重激活：同一子会话再次委派，运行中',
      '权威状态戳：历史重放仍在运行，已恢复运行中',
      '状态对账：陈旧/还原未收口，已显式结算为未判定'
    ]) {
      expect(isAuthorityStatusText(text)).toBe(true)
      expect(isRealBlockDecision(text, 'block')).toBe(false)
      const result = resolveReportSource({ blockDecision: text, decisionSource: 'block' })
      expect(result.kind).toBe('none')
      expect(result.placeholder).toBe('无汇报')
    }
  })

  it('真实正文引用状态术语（非前缀）/ 含「仍在运行」不被误杀', () => {
    const quoted = '本轮结论：通过。附注：我在报告里引用了状态对账的实现细节。'
    expect(isAuthorityStatusText(quoted)).toBe(false)
    expect(isRealBlockDecision(quoted, 'block')).toBe(true)
    expect(resolveReportSource({ blockDecision: quoted, decisionSource: 'block' }).source).toBe('block')

    const running = '任务已完成；服务仍在运行，日志正常。'
    expect(isAuthorityStatusText(running)).toBe(false)
    expect(resolveReportSource({ blockDecision: running, decisionSource: 'block' }).source).toBe('block')
  })

  it('终止事实 + 无真实汇报 ⇒ termination；真实消息仍优先', () => {
    const termination = { reason: '方向调整', reasonCode: 'human_note' as const }
    expect(resolveReportSource({ termination }).source).toBe('termination')
    const real = resolveReportSource({ childReport: '终止前完成的真实汇报', termination })
    expect(real.source).toBe('message')
    expect(real.text).toBe('终止前完成的真实汇报')
  })

  it('读取中 / 读取失败 / 真无汇报 文案区分', () => {
    expect(resolveReportSource({ childDetailStatus: 'loading' }).placeholder).toBe('正在读取子会话…')
    const error = resolveReportSource({ childDetailStatus: 'error', childDetailError: '读取失败：ipc boom' })
    expect(error.placeholder).toContain('数据未接入')
    expect(error.placeholder).toContain('ipc boom')
    expect(resolveReportSource({ childDetailStatus: 'ready' }).placeholder).toBe('无汇报')
  })
})

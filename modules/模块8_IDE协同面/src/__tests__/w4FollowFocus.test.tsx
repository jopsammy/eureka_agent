/**
 * F21 R10 W4（M3-B 更新）—— follow 语义：UI 面退役、数据面保留（通道 A）。
 *
 * 变更档：.trae/documents/20261008_模块8_会话改动diff修复与FollowSelect.md（模块8-20261008-01）+
 * .trae/documents/20261008_模块8_时间线下线与diff认知重造.md（模块8-20261008-05，M3-B）。
 *
 * M3-B 口径（人类阉掉时间线）：FollowSelect（显式跟随=时间线过滤）与 IdeTraceTimeline
 * 一并下线——原组件级过滤用例随组件删除退役（UI 缺席断言在 e2DefaultFace 承载：
 * `ide-panel-follow-select` 恒缺席）。本文件收敛为**数据面保留判据**：
 * - resolveFollowTarget 默认链不落 filesystem 伪会话（W4 修复点，仍为 store 行为）；
 * - setFollowSelection/followSessionId 保留（「数据面最小动」——flushBatch 仍计算）。
 *
 * 本文件不产生 M3-B 红（数据面未改）；其红先证出处 = W4 批次（组件过滤缺位/伪会话
 * 选中），证据 test_reports/f21/r10/w4_diff/。M3-B 仅做范围缩减更新（改后存续判据）。
 */
import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import { idePanelStore, resetIdePanelStoreForTest, resolveFollowTarget } from '../idePanelStore'

beforeAll(async () => {
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
})

beforeEach(() => {
  vi.useFakeTimers()
  resetIdePanelStoreForTest()
})

afterEach(() => {
  vi.useRealTimers()
})

afterAll(() => {
  /* no-op */
})

describe('W4 follow 数据面（M3-B：UI 退役后存续判据）', () => {
  it('默认跟随链不落在 filesystem 伪会话（无 main 时优先真实 agent 会话）', () => {
    const fsSession = { session_id: 'd:/eureka_agent', agent: 'filesystem', started_at: '2026-10-08T00:00:00Z' }
    const realSession = { session_id: 'ses-real', agent: 'eureka', started_at: '2026-10-08T00:01:00Z' }
    const target = resolveFollowTarget(null, [fsSession, realSession])
    expect(target?.session_id).toBe('ses-real')
  })

  it('显式选定命中即用（选定优先于默认链）', () => {
    const fsSession = { session_id: 'd:/eureka_agent', agent: 'filesystem', started_at: '2026-10-08T00:00:00Z' }
    const realSession = { session_id: 'ses-real', agent: 'eureka', started_at: '2026-10-08T00:01:00Z' }
    expect(resolveFollowTarget('d:/eureka_agent', [fsSession, realSession])?.session_id).toBe('d:/eureka_agent')
  })

  it('setFollowSelection/followSessionId 数据面保留（会话登记后选定可解析）', () => {
    idePanelStore.addTraceEvent({
      kind: 'edit',
      agent: 'main',
      session_id: 'ses-A',
      summary: 'a',
      ts: '2026-10-08T00:00:00Z',
      event_id: 'e-a'
    })
    idePanelStore.addTraceEvent({
      kind: 'edit',
      agent: 'eureka',
      session_id: 'ses-B',
      summary: 'b',
      ts: '2026-10-08T00:00:01Z',
      event_id: 'e-b'
    })
    vi.advanceTimersByTime(300)
    expect(idePanelStore.getState().followSessionId).toBe('ses-A')
    idePanelStore.setFollowSelection('ses-B')
    expect(idePanelStore.getState().selectedSessionId).toBe('ses-B')
    expect(idePanelStore.getState().followSessionId).toBe('ses-B')
  })
})

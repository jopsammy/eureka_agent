/**
 * T15 治理渲染视觉区隔——模块8 侧断言（S4.5 spec §三 T15 / 场③ 案③-3）。
 *
 * 变更文档：.trae/documents/20260903_模块8_治理渲染视觉区隔.md。
 *
 * 判据（机械化，非肉眼观感）：
 * - 语义标记：IdeStatusBar 根元素携带 gov-block class + data-gov-block="ide-status-bar"
 *   （GOV_BLOCK_TYPES 枚举值；属性名唯一源 = governance.ts GOV_BLOCK_ATTR）；
 * - 样式断言：渲染后 CSSOM 中存在取自 GOV_VISUAL 唯一源的治理色值规则
 *   （琥珀金 accent/tint/描边）——区隔色域真实挂载到组件样式；
 * - 真实数据密度：多 root 锁牌（F21-R5 判据变更：单灯牌 + title 全量汇总；
 *   R9-3 起灯牌由 IdeGateBadge 承载——与状态条并排渲染保密度语义）+
 *   超长锁因/超长 awaiting 原因 + 治理状态并存时，标记与条目不回退
 *   （灯牌恰 1、计数如实、标记仍在位）。
 *
 * 工作区 zone 负向断言（data-workspace-zone 在场且不携治理标记）由 cherry
 * renderer-browser 真渲染测试承接（IdePanel 依赖 Monaco/xterm，jsdom 不渲染）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, beforeEach, describe, expect, it } from 'vitest'

import { initIdePanelHost, resetIdePanelHostForTest, type U6SignalBuckets } from '../deps'
import { GOV_BLOCK_ATTR, GOV_BLOCK_CLASS, GOV_BLOCK_TYPES, GOV_VISUAL } from '../governance'
import { idePanelStore, resetIdePanelStoreForTest } from '../idePanelStore'
import { IdeGateBadge } from '../IdeGateBadge'
import { IdeStatusBar } from '../IdeStatusBar'

;(globalThis as Record<string, unknown>).IS_REACT_ACT_ENVIRONMENT = true

/** 测试用可突变 u6Signal 三桶（useU6SignalBuckets 每次渲染读取）。 */
let buckets: U6SignalBuckets = { bySignalId: {}, governanceStatus: [], awaitingHuman: [] }

beforeAll(async () => {
  if (!i18n.isInitialized) {
    await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
  }
  initIdePanelHost({
    useSession: () => ({ session: null }),
    useTheme: () => ({ theme: 'dark' }),
    useU6SignalBuckets: () => buckets,
    // 测试侧最小折叠实现（enter 保留 / clear 移除，按 submission_id 去重）——
    // 生产单一折叠源在 cherry U6SignalPresenter，本测试不重复验证折叠语义
    foldAwaitingEntries: (awaitingHuman, bySignalId) => {
      const folded = new Map<string, { submissionId: string; sessionId: string; reason: string }>()
      for (const id of awaitingHuman) {
        const payload = bySignalId[id]?.payload as
          | { state?: unknown; submission_id?: unknown; reason?: unknown }
          | undefined
        if (!payload || typeof payload.submission_id !== 'string') continue
        if (payload.state === 'clear') folded.delete(payload.submission_id)
        else
          folded.set(payload.submission_id, {
            submissionId: payload.submission_id,
            sessionId: bySignalId[id]?.session_id ?? '',
            reason: typeof payload.reason === 'string' ? payload.reason : ''
          })
      }
      return [...folded.values()]
    },
    logger: { warn: () => {} }
  })
})

beforeEach(() => {
  resetIdePanelStoreForTest()
  buckets = { bySignalId: {}, governanceStatus: [], awaitingHuman: [] }
})

afterAll(() => {
  resetIdePanelHostForTest()
})

/** CSSOM 全文采集（styled-components insertRule 落点——jsdom 下 textContent 为空，须走 cssRules）。 */
function collectCssText(): string {
  const chunks: string[] = []
  for (const style of Array.from(document.querySelectorAll('style'))) {
    chunks.push(style.textContent ?? '')
    const sheet = style.sheet
    if (!sheet) continue
    try {
      for (const rule of Array.from(sheet.cssRules)) chunks.push(rule.cssText)
    } catch {
      /* jsdom 个别规则不可读时跳过——采集为尽力而为 */
    }
  }
  return chunks.join('\n')
}

let container: HTMLDivElement
let root: Root | null = null

async function renderStatusBar() {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  // R9-3：灯牌（IdeGateBadge）自状态条迁出（落位面板头部）——密度场并排渲染
  // 两者以保持「灯牌 + 治理条目同屏」的原始密度语义。
  await act(async () => {
    root!.render(
      <>
        <IdeGateBadge />
        <IdeStatusBar />
      </>
    )
  })
  return container
}

/** 治理状态信号 seed（R9-3 起状态条按需在场——无治理内容时整行不渲染）。 */
function seedGovernanceStatus(): void {
  buckets = {
    bySignalId: { 'sig-g': { session_id: 'ses-gov', payload: { status: 'running', detail: 'govVisual' } } },
    governanceStatus: ['sig-g'],
    awaitingHuman: []
  }
}

async function unmount() {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
}

describe('T15 治理视觉语言——模块8 IdeStatusBar', () => {
  it('语义标记：状态条根元素携带 gov-block class + data-gov-block="ide-status-bar"', async () => {
    seedGovernanceStatus()
    const el = await renderStatusBar()
    const bar = el.querySelector('[data-testid="ide-panel-status-bar"]')!
    expect(bar.classList.contains(GOV_BLOCK_CLASS)).toBe(true)
    expect(bar.classList.contains(`${GOV_BLOCK_CLASS}--ide-status-bar`)).toBe(true)
    expect(bar.getAttribute(GOV_BLOCK_ATTR)).toBe('ide-status-bar')
    expect(GOV_BLOCK_TYPES).toContain('ide-status-bar')
    await unmount()
  })

  it('样式断言：CSSOM 存在取自 GOV_VISUAL 唯一源的治理色值规则（accent/tint/描边）', async () => {
    seedGovernanceStatus()
    await renderStatusBar()
    const css = collectCssText()
    expect(css).toContain(GOV_VISUAL.accent) // 左侧 accent 条
    expect(css).toContain(GOV_VISUAL.bg) // 琥珀金 tint 底
    expect(css).toContain(GOV_VISUAL.border) // 治理描边
    await unmount()
  })

  it('真实数据密度：多 root 锁牌 + 超长锁因/超长 awaiting 原因并存时标记与条目不回退', async () => {
    const longCause = '治理锁因超长文本'.repeat(30)
    const longReason = '等待人类裁决的超长原因描述'.repeat(30)
    idePanelStore.addRoot('D:/ws/root-a')
    idePanelStore.addRoot('D:/ws/root-b')
    idePanelStore.addRoot('D:/ws/root-c')
    for (const rootPath of ['D:/ws/root-a', 'D:/ws/root-b', 'D:/ws/root-c']) {
      idePanelStore.setGate(rootPath, {
        locked: true,
        reason: { kind: 'sessions', sessions: [{ session_id: 'ses-x', agent: 'GN-004', status: longCause }] }
      })
    }
    buckets = {
      bySignalId: {
        'sig-g': { session_id: 'ses-x', payload: { status: 'awaiting_human', detail: longCause } },
        'sig-a1': { session_id: 'ses-x', payload: { state: 'enter', submission_id: 'sub_1', reason: longReason } },
        'sig-a2': { session_id: 'ses-y', payload: { state: 'enter', submission_id: 'sub_2', reason: longReason } }
      },
      governanceStatus: ['sig-g'],
      awaitingHuman: ['sig-a1', 'sig-a2']
    }

    const el = await renderStatusBar()

    // 治理标记在位（密度下不回退）
    const bar = el.querySelector(`[${GOV_BLOCK_ATTR}="ide-status-bar"]`)!
    expect(bar.classList.contains(GOV_BLOCK_CLASS)).toBe(true)
    // F21-R5 判据变更（2026-10-06 人类裁决）：原「每 root 一条锁条 ×3」被推翻——
    // 锁定状态收敛为恰 1 个灯牌（per-root 多条 = 人类观察到的「二重渲染」）；
    // 多 root 不串台语义由灯牌 title 全量汇总 + data-root 承载（信息不丢）。
    // 详见变更档 20261006_模块8_锁定状态条精简修复.md 第二章（连带论证）。
    const gates = el.querySelectorAll('[data-testid="ide-panel-gate"]')
    expect(gates).toHaveLength(1)
    expect(gates[0].getAttribute('data-locked')).toBe('true')
    expect(gates[0].getAttribute('data-cause')).toContain('GN-004:')
    expect(gates[0].getAttribute('title')).toContain('D:/ws/root-b') // 多 root 全量汇总在 title
    // 治理状态 + awaiting 计数如实在场
    expect(el.querySelector('[data-testid="ide-panel-governance-status"]')).not.toBeNull()
    const awaiting = el.querySelector('[data-testid="ide-panel-awaiting-human"]')!
    expect(awaiting.getAttribute('data-count')).toBe('2')
    // 区隔样式规则在密度场景仍挂载
    expect(collectCssText()).toContain(GOV_VISUAL.bg)
    await unmount()
  })

  it('视觉语言常量契约：枚举唯一、色值为琥珀金系（工作区中性背景的反命题）', () => {
    expect(new Set(GOV_BLOCK_TYPES).size).toBe(GOV_BLOCK_TYPES.length)
    expect(GOV_VISUAL.accent).toBe('#d4a017')
    expect(GOV_VISUAL.bg).toMatch(/rgba\(212, 160, 23/)
    expect(GOV_VISUAL.border).toMatch(/rgba\(212, 160, 23/)
    // 工作区标记属性名与治理标记属性名不同域（负向断言面可区分）
    expect(GOV_BLOCK_ATTR).not.toBe('data-workspace-zone')
  })
})

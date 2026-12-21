/**
 * F21 R11 #9（G-B1，2026-10-10 人类裁决默认口径）：终端标签收纳——单行横滚
 * （TabRow nowrap + overflow-x:auto，最小改动；tab flex-shrink:0）。
 *
 * 变更档：.trae/documents/20261010_模块8_R11裁决中心收纳与路径可点.md（#9 节）。
 *
 * 判据形态：jsdom 无真布局（scrollWidth/clientWidth 恒 0 不可用）——按
 * GovernanceVisualLanguage.test.tsx collectCssText 先例断言 styled-components
 * 注入的 CSSOM 规则；红锚 = 修前 TabRow 规则为 flex-wrap:wrap 且无 overflow-x
 * （多 tab 换行撑高标签区）、TabItem 无 flex-shrink:0（tab 被压缩变形）。
 * 结构自检：多 tab 同挂单一 TabRow 容器（换卡/关闭语义不受影响）。
 */
import i18n from 'i18next'
import { act } from 'react'
import { createRoot, type Root } from 'react-dom/client'
import { initReactI18next } from 'react-i18next'
import { afterAll, beforeAll, describe, expect, it } from 'vitest'

import { IdeTerminalTabs } from '../IdeTerminalTabs'
import type { IdeTerminalBucket } from '../idePanelStore'

/** CSSOM 全文采集（styled-components 注入落点；jsdom 下走 style.sheet.cssRules）。 */
function collectCssText(): string {
  const chunks: string[] = []
  for (const style of Array.from(document.querySelectorAll('style'))) {
    chunks.push(style.textContent ?? '')
    const sheet = style.sheet
    if (!sheet) continue
    try {
      for (const rule of Array.from(sheet.cssRules)) chunks.push(rule.cssText)
    } catch {
      /* 尽力而为 */
    }
  }
  return chunks.join('\n')
}

const bucket = (key: string, seq: number, command = 'echo hello-world-payload'): IdeTerminalBucket => ({
  key,
  base_key: key,
  session_id: 'ses-r11',
  agent: 'main',
  invocation_id: `inv-${seq}`,
  command,
  seq,
  frames: [],
  finished: false,
  exitCode: null
})

let container: HTMLDivElement | null = null
let root: Root | null = null

async function mountTabs(buckets: IdeTerminalBucket[]): Promise<HTMLElement> {
  container = document.createElement('div')
  document.body.appendChild(container)
  root = createRoot(container)
  await act(async () => {
    root!.render(
      <IdeTerminalTabs
        buckets={buckets}
        activeKey={buckets[0]?.key ?? null}
        terminalMaximized={false}
        scope={null}
        onSelect={() => undefined}
        onClose={() => undefined}
        onMaximize={() => undefined}
        onRestore={() => undefined}
      />
    )
  })
  return container
}

afterAll(async () => {
  if (root) {
    await act(async () => root!.unmount())
    root = null
  }
  container?.remove()
})

describe('R11 #9 终端标签单行横滚（TabRow nowrap + overflow-x:auto）', () => {
  beforeAll(async () => {
    if (!i18n.isInitialized) {
      await i18n.use(initReactI18next).init({ lng: 'zh-CN', fallbackLng: 'zh-CN', resources: {} })
    }
  })

  it('TabRow 规则 = flex-wrap:nowrap + overflow-x:auto（修前红：wrap + 无横滚）', async () => {
    await mountTabs([bucket('ses-r11::c1', 1)])

    // 器械自检：tab DOM 锚点命中（观测动作发生）
    expect(document.querySelector('[data-testid="ide-panel-terminal-tab"]')).not.toBeNull()

    // TabRow 独有特征 = padding-left:11px（规则定位锚，防撞其它 flex 规则）
    const rules = collectCssText().split('}')
    const tabRowRule = rules.find((r) => r.includes('padding-left:11px'))
    expect(tabRowRule, 'TabRow 规则命中（padding-left 特征）').toBeDefined()
    // 修前红锚：flex-wrap:wrap（多 tab 换行撑高）→ nowrap 断言红
    expect(tabRowRule).toContain('flex-wrap:nowrap')
    // 修前红锚：无 overflow-x 声明（溢出直接换行）→ auto 断言红
    expect(tabRowRule).toContain('overflow-x:auto')
  })

  it('TabItem 规则 = flex-shrink:0（单行内 tab 不被压缩变形；修前红：无此声明）', async () => {
    await mountTabs([bucket('ses-r11::c1', 1)])

    // TabItem 独有特征 = padding:0 2px 0 4px
    const rules = collectCssText().split('}')
    const tabItemRule = rules.find((r) => r.includes('padding:0 2px 0 4px'))
    expect(tabItemRule, 'TabItem 规则命中（padding 特征）').toBeDefined()
    expect(tabItemRule).toContain('flex-shrink:0')
  })

  it('结构自检：12 tab 同挂单一 TabRow（单行容器语义；组折叠/选择/关闭语义不变）', async () => {
    const buckets = Array.from({ length: 12 }, (_, i) => bucket(`ses-r11::c${i + 1}`, i + 1))
    const el = await mountTabs(buckets)

    const tabs = el.querySelectorAll('[data-testid="ide-panel-terminal-tab"]')
    expect(tabs).toHaveLength(12)
    // 全部 tab 直接挂同一 TabRow 容器（单容器承载——nowrap 语义的结构前提）
    const rows = new Set(Array.from(tabs).map((t) => t.parentElement))
    expect(rows.size).toBe(1)
    // 组折叠既有语义不动：组头计数在场
    expect(el.querySelector('[data-testid="ide-panel-terminal-group-header"]')).not.toBeNull()
    const group = el.querySelector('[data-testid="ide-panel-terminal-group"]')
    expect(group?.getAttribute('data-count')).toBe('12')
  })
})

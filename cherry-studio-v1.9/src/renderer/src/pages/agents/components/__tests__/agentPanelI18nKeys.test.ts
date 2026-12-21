/**
 * wave-2A R4（2026-12-10）：agent 面板 i18n 缺键红先证 + 回归。
 *
 * 病灶：module8 `IdeFileTree.tsx` / cherry `Sessions.tsx` 消费的 6 个键未落 locale 资源，
 *   `i18n/index.ts` 的 `saveMissing:true` + `missingKeyHandler` 触发 `logger.error("Missing key: ...")`
 *   刷屏（~3.7 千）。修法：三语（en-US / zh-CN / zh-TW）补齐键（其余语言经 fallbackLng=en-US 解析）。
 *
 * 红先证：修复前缺键 → RED；修复后三语齐备且非空 → GREEN。
 */
import enUs from '@renderer/i18n/locales/en-us.json'
import zhCn from '@renderer/i18n/locales/zh-cn.json'
import zhTw from '@renderer/i18n/locales/zh-tw.json'
import { describe, expect, it } from 'vitest'

type Json = Record<string, unknown>

const LOCALES: Record<string, Json> = {
  'en-us': enUs as unknown as Json,
  'zh-cn': zhCn as unknown as Json,
  'zh-tw': zhTw as unknown as Json
}

const REQUIRED_KEYS = [
  'agent.idePanel.addRootPlaceholder',
  'agent.idePanel.addRootBrowse',
  'agent.idePanel.treeLoadFailed',
  'agent.idePanel.treeRetry',
  'agent.session.delegated.expandChildren',
  'agent.session.delegated.collapseChildren'
]

function resolvePath(data: Json, dotted: string): unknown {
  let cur: unknown = data
  for (const seg of dotted.split('.')) {
    if (!cur || typeof cur !== 'object') return undefined
    cur = (cur as Json)[seg]
  }
  return cur
}

describe('wave-2A R4 · agent 面板 i18n 键三语齐备', () => {
  it('6 个键在三语资源中存在且为非空字符串', () => {
    for (const [locale, data] of Object.entries(LOCALES)) {
      for (const key of REQUIRED_KEYS) {
        const value = resolvePath(data, key)
        expect(typeof value, `${locale} 缺少键 ${key}（修复前缺失 → 红）`).toBe('string')
        expect((value as string).trim().length, `${locale} 的 ${key} 为空字符串`).toBeGreaterThan(0)
      }
    }
  })
})

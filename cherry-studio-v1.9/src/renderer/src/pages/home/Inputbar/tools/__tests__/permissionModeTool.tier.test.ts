/**
 * f26 WP5 · 三档拨动前端静态断言（jsdom project，不渲染 React）。
 *
 * 覆盖（对齐 topology §三 WP5 判据 / spec I7）：
 * - `permissionModeTool.tsx` 已置换为三档拨动，**无旧 `permissionModeCards` 下拉残留**
 *   （不含 `permissionModeCards` / `quickPanelController` / 四模式图标分支）
 * - 复用 WP4 `<EurekaToggle>` 三态形态（import 存在，`value` 传 tier、`onTransition` 接线）
 * - 过渡/回滚由 `useToggleTransition`（mode='three'）+ `onCommit → requestApplyTier` 承载
 * - 显示当前档（tier label）与 i18n key 引用（`eureka.mode.tier.*` / `eureka.mode.title` / `eureka.mode.tooltip`）
 * - 三语 key 集一致（zh-cn / en-us / zh-tw 各 5 key，逐字同集）
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import { describe, expect, it } from 'vitest'

const root = process.cwd()
const read = (p: string): string => readFileSync(join(root, p), 'utf-8')

const TOOL = 'src/renderer/src/pages/home/Inputbar/tools/permissionModeTool.tsx'
const LOCALES = ['zh-cn', 'en-us', 'zh-tw']
const localePath = (loc: string): string => `src/renderer/src/i18n/locales/${loc}.json`

const REQUIRED_KEYS = [
  'eureka.mode.tier.sage',
  'eureka.mode.tier.command',
  'eureka.mode.tier.council',
  'eureka.mode.tier.madness',
  'eureka.mode.title',
  'eureka.mode.tooltip'
]

function flatten(obj: unknown, prefix = '', acc: string[] = []): string[] {
  if (obj === null || typeof obj !== 'object') {
    acc.push(prefix)
    return acc
  }
  for (const [k, v] of Object.entries(obj as Record<string, unknown>)) {
    flatten(v, prefix ? `${prefix}.${k}` : k, acc)
  }
  return acc
}

describe('f26 WP5 · permissionModeTool 三档置换（静态）', () => {
  it('复用 WP4 EurekaToggle（不得新建第二套开关）', () => {
    const src = read(TOOL)
    // 红先证：反事实断言 import 为 MadokaSwitch → 失败（red_first.txt §6）
    expect(src).toContain("from '@renderer/components/Eureka/EurekaToggle'")
    expect(src).toContain('<EurekaToggle')
    expect(src).toContain('value={tier}')
    expect(src).toContain('onTransition={handleTransition}')
  })

  it('过渡与失败回滚复用 useToggleTransition（mode=three + onCommit → 桥应用 + requestApplyTier）', () => {
    const src = read(TOOL)
    expect(src).toContain("from '@renderer/hooks/useToggleTransition'")
    expect(src).toMatch(/mode:\s*'three'/)
    // 既存漂移校正（2026-12-01）：F3-A 引入空值兜底 `bridgeBaseURL ?? ''`，旧断言未跟上。
    expect(src).toContain("applyTierViaBridge(bridgeBaseURL ?? '', tierNext)")
    expect(src).toMatch(/onCommit:\s*async\s*\(next\)/)
    expect(src).toContain('await requestApplyTier(tierNext)')
    expect(src).toContain('useToggleTransition({')
  })

  it('旧四模式下拉残留清零（permissionModeCards / QuickPanel / 四模式图标）', () => {
    const src = read(TOOL)
    // 红先证：反事实断言「仍含 permissionModeCards」→ 失败（red_first.txt §5）
    expect(src).not.toContain('permissionModeCards')
    expect(src).not.toContain('quickPanelController')
    expect(src).not.toContain('getPermissionModeIcon')
    expect(src).not.toContain('bypassPermissions')
    expect(src).not.toContain('acceptEdits')
  })

  it('显示当前档：tierLabel 经 tooltip/aria 呈现 + 四档 i18n key 引用（2026-12-01 纯图标化）', () => {
    const src = read(TOOL)
    expect(src).toContain('TIER_LABEL_KEY')
    expect(src).toContain('eureka.mode.title')
    expect(src).toContain('eureka.mode.tooltip')
    // 纯图标化（问题 3 遮挡修复）：档位名仍计算并用于 tooltip/aria-label，但不再作可见文字压邻
    expect(src).toContain('tierLabel')
    expect(src).not.toContain('className="tier-label"')
    // 2026-12-08 第四档：TIER_FALLBACK 含 council（Record<TierValue,string> 类型缺键会红）
    expect(src).toContain('council')
  })
})

describe('1.0.0-k · 跨窗口档位同步接线（静态）', () => {
  it('档位工具订阅跨窗口事件：远端变更仅 sync + 轻提示，本窗口发起跳过；不重复 request', () => {
    const src = read(TOOL)
    expect(src).toContain('subscribeEurekaTierChanged')
    expect(src).toContain('interpretEurekaTierChangedEvent')
    expect(src).toContain("t('eureka.modeSync.changed'")
    expect(src).toContain('if (!change || !change.remote) return')
    expect(src).toContain('saveEurekaTier(change.tier)')
    expect(src).toContain('sync(change.tier)')
    expect(src).toContain('window.toast?.info?.(message)')
    // 远端事件不得重新触发 applyTierViaBridge/requestApplyTier（防回环）
    const remoteBlock = src.slice(
      src.indexOf('const unsubscribe = subscribeEurekaTierChanged'),
      src.indexOf('const tier = (typeof value')
    )
    expect(remoteBlock).not.toContain('applyTierViaBridge')
    expect(remoteBlock).not.toContain('requestApplyTier')
  })

  it('三语 eureka.modeSync.changed key 齐备', () => {
    for (const loc of LOCALES) {
      const json = JSON.parse(read(localePath(loc))) as Record<string, unknown>
      const eureka = (json.eureka ?? {}) as Record<string, unknown>
      const modeSync = (eureka.modeSync ?? {}) as Record<string, unknown>
      expect(typeof modeSync.changed, `${loc} eureka.modeSync.changed`).toBe('string')
      expect(String(modeSync.changed)).toContain('{{tier}}')
    }
  })
})

describe('f26 WP5 · 三语 i18n key 集一致', () => {
  it('每语各追加 6 个 eureka.mode.* key（无缺无多）', () => {
    for (const loc of LOCALES) {
      const json = JSON.parse(read(localePath(loc))) as Record<string, unknown>
      const modeKeys = flatten(json.eureka ? (json.eureka as Record<string, unknown>).mode : {}, 'eureka.mode')
      // 红先证：反事实断言 7 key → 失败（red_first.txt §7）
      expect(modeKeys.sort()).toEqual([...REQUIRED_KEYS].sort())
    }
  })

  it('三语 key 集逐字一致', () => {
    const sets = LOCALES.map((loc) => {
      const json = JSON.parse(read(localePath(loc))) as Record<string, unknown>
      return flatten(json.eureka ? (json.eureka as Record<string, unknown>).mode : {}, 'eureka.mode').sort()
    })
    expect(sets[1]).toEqual(sets[0])
    expect(sets[2]).toEqual(sets[0])
  })

  it('显示名与旧四模式权限语义解耦（eureka.mode 下不出现权限模式键）', () => {
    for (const loc of LOCALES) {
      const json = JSON.parse(read(localePath(loc))) as Record<string, unknown>
      const serialized = JSON.stringify((json.eureka as Record<string, unknown>).mode)
      for (const forbidden of ['permissionMode', 'bypassPermissions', '常规档', '指挥档', '狂奔档']) {
        expect(serialized).not.toContain(forbidden)
      }
    }
  })
})

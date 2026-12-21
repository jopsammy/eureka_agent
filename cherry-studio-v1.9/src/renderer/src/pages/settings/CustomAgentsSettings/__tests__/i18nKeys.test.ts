/**
 * f45 P10 · i18n key 一致性测试（防裸 key / 漏翻）。
 *
 * 读 3 个 locale JSON，断言 `settings.eureka.agents` 子树：
 * - 三语 key 集合完全一致；
 * - 每个叶子值为非空字符串；
 * - 组件依赖的代表性 key 齐备。
 */
import enUs from '@renderer/i18n/locales/en-us.json'
import zhCn from '@renderer/i18n/locales/zh-cn.json'
import zhTw from '@renderer/i18n/locales/zh-tw.json'
import { describe, expect, it } from 'vitest'

type Json = Record<string, unknown>

const LOCALE_DATA: Record<string, Json> = {
  'zh-cn': zhCn as unknown as Json,
  'en-us': enUs as unknown as Json,
  'zh-tw': zhTw as unknown as Json
}
const LOCALES = Object.keys(LOCALE_DATA)

const getAgents = (data: Json): Json | undefined => {
  const settings = data.settings as Json | undefined
  const eureka = settings?.eureka as Json | undefined
  return eureka?.agents as Json | undefined
}

const leafPaths = (value: unknown, prefix = ''): string[] => {
  if (value && typeof value === 'object' && !Array.isArray(value)) {
    const out: string[] = []
    for (const [key, child] of Object.entries(value as Json)) {
      out.push(...leafPaths(child, prefix ? `${prefix}.${key}` : key))
    }
    return out
  }
  return [prefix]
}

const leafValues = (value: unknown): unknown[] => {
  if (value && typeof value === 'object' && !Array.isArray(value)) {
    return Object.values(value as Json).flatMap((child) => leafValues(child))
  }
  return [value]
}

describe('settings.eureka.agents i18n', () => {
  it('三语 key 集合一致且每个叶子值为非空字符串', () => {
    const agents = LOCALES.map((name) => {
      const subtree = getAgents(LOCALE_DATA[name])
      expect(subtree, `${name} 缺少 settings.eureka.agents`).toBeTypeOf('object')
      return { name, subtree: subtree as Json }
    })

    const keySets = agents.map(({ name, subtree }) => ({ name, keys: leafPaths(subtree).sort() }))
    const [base, ...rest] = keySets
    expect(base.keys.length).toBeGreaterThan(0)
    for (const other of rest) {
      expect(other.keys, `${other.name} 与 ${base.name} key 集合不一致`).toEqual(base.keys)
    }

    for (const { name, subtree } of agents) {
      for (const value of leafValues(subtree)) {
        expect(typeof value, `${name} 存在非字符串叶子`).toBe('string')
        expect((value as string).trim().length, `${name} 存在空字符串`).toBeGreaterThan(0)
      }
    }
  })

  it('组件依赖的代表性 key 齐备', () => {
    for (const name of LOCALES) {
      const subtree = getAgents(LOCALE_DATA[name]) as Json
      const paths = new Set(leafPaths(subtree))
      for (const required of [
        'title',
        'description',
        'empty',
        'loading',
        'error',
        'idRequired',
        'scanErrorsTitle',
        'modes.primary',
        'modes.subagent',
        'modes.all',
        'sections.identity',
        'fields.id',
        'fields.model',
        'fields.variantDefault',
        'hints.modeAllNote',
        'hints.variantNotSelected',
        'hints.variantUnavailable',
        'actions.new',
        'actions.save',
        'actions.delete',
        'deleteConfirm.title',
        'deleteConfirm.confirm'
      ]) {
        expect(paths.has(required), `${name} 缺少 settings.eureka.agents.${required}`).toBe(true)
      }
    }
  })
})

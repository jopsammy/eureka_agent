import useTopicRaw from '@renderer/hooks/useTopic.ts?raw'
import enUsRaw from '@renderer/i18n/locales/en-us.json?raw'
import zhCnRaw from '@renderer/i18n/locales/zh-cn.json?raw'
import zhTwRaw from '@renderer/i18n/locales/zh-tw.json?raw'
import { describe, expect, it } from 'vitest'

import topicsRaw from '../Topics.tsx?raw'

const LOCALES: Record<string, string> = {
  'zh-cn': zhCnRaw,
  'en-us': enUsRaw,
  'zh-tw': zhTwRaw
}

describe('f28 WP4 会话栏回滚/分叉态呈现（纯呈现层）', () => {
  it('Topics.tsx 存在 data-eureka-topic-state 呈现锚，并映射 revert/fork', () => {
    expect(topicsRaw).toContain('data-eureka-topic-state')
    expect(topicsRaw).toContain("'revert'")
    expect(topicsRaw).toContain("'fork'")
  })

  it('Topics.tsx 接受可选 getSessionState 呈现接口（默认 null，不接数据链）', () => {
    expect(topicsRaw).toContain('getSessionState?:')
    expect(topicsRaw).toContain('getSessionState?.(topic)')
  })

  it('Topics.tsx 引用 chat.topics.eureka 两个 i18n key', () => {
    expect(topicsRaw).toContain('chat.topics.eureka.revertState')
    expect(topicsRaw).toContain('chat.topics.eureka.forkState')
  })

  it('三语 topics.eureka key 集一致且值非空', () => {
    for (const [lang, raw] of Object.entries(LOCALES)) {
      const parsed = JSON.parse(raw)
      const eureka = parsed?.chat?.topics?.eureka
      expect(eureka, `${lang} 缺少 chat.topics.eureka`).toBeTruthy()
      expect(Object.keys(eureka).sort(), `${lang} topics.eureka key 集`).toEqual(['forkState', 'revertState'])
      expect(typeof eureka.revertState, `${lang} revertState 类型`).toBe('string')
      expect(typeof eureka.forkState, `${lang} forkState 类型`).toBe('string')
      expect(eureka.revertState.trim().length, `${lang} revertState 非空`).toBeGreaterThan(0)
      expect(eureka.forkState.trim().length, `${lang} forkState 非空`).toBeGreaterThan(0)
    }
  })

  it('useTopic.ts 未被 f28 写入命名/状态逻辑（命名链归 f29）', () => {
    expect(useTopicRaw).not.toMatch(/eureka/i)
    expect(useTopicRaw).not.toContain('getSessionState')
    expect(useTopicRaw).not.toContain('revertState')
    expect(useTopicRaw).not.toContain('forkState')
    expect(useTopicRaw).not.toContain('data-eureka-topic-state')
  })

  it('Topics.tsx 对 useTopic 的既有导入面未扩张', () => {
    expect(topicsRaw).toContain(
      "import { finishTopicRenaming, startTopicRenaming, TopicManager } from '@renderer/hooks/useTopic'"
    )
    const useTopicImports = topicsRaw.match(/from '@renderer\/hooks\/useTopic'/g) ?? []
    expect(useTopicImports).toHaveLength(1)
  })
})

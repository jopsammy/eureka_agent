import { describe, expect, it } from 'vitest'

import migrate from '../migrate'
import { initialState } from '../settings'

describe('store migrations', () => {
  describe('migration 207: StepFun Anthropic-compatible host backfill', () => {
    it('backfills anthropicApiHost for existing StepFun providers', async () => {
      const state = {
        llm: {
          providers: [
            {
              id: 'stepfun',
              apiHost: 'https://api.stepfun.com'
            }
          ]
        },
        _persist: { version: 206, rehydrated: false }
      }

      const migrated: any = await migrate(state as any, 207)

      expect(migrated.llm.providers[0].anthropicApiHost).toBe('https://api.stepfun.com')
    })

    it('preserves existing StepFun anthropicApiHost customizations', async () => {
      const state = {
        llm: {
          providers: [
            {
              id: 'stepfun',
              apiHost: 'https://api.stepfun.com',
              anthropicApiHost: 'https://custom.example.com'
            }
          ]
        },
        _persist: { version: 206, rehydrated: false }
      }

      const migrated: any = await migrate(state as any, 207)

      expect(migrated.llm.providers[0].anthropicApiHost).toBe('https://custom.example.com')
    })
  })

  // E35（f13 T9-P1）：eureka 约定 = 会话栏/委派栏在最左 → topicPosition 恒 'left'。
  // 既有 right profile 由 '24' 迁移置为 'right'，仅改默认值无法纠正 → 新增迁移 '209' 收口。
  // 红先证（I8）：迁移未实现时 migrate(state,209) 无 key 命中 → topicPosition 仍 'right' → 断言失败。
  describe('migration 209: eureka 约定 topicPosition 恒 left（E35）', () => {
    it('既有 right profile（_persist.version=208）加载后 topicPosition=left', async () => {
      const state = {
        settings: { topicPosition: 'right' },
        _persist: { version: 208, rehydrated: false }
      }

      const migrated: any = await migrate(state as any, 209)

      expect(migrated.settings.topicPosition).toBe('left')
    })

    it('新 profile（无持久化态）走默认值 = left', () => {
      expect(initialState.topicPosition).toBe('left')
    })

    it('幂等：已是 left 时不产生反作用（迁移只写 left）', async () => {
      const state = {
        settings: { topicPosition: 'left' },
        _persist: { version: 208, rehydrated: false }
      }

      const migrated: any = await migrate(state as any, 209)

      expect(migrated.settings.topicPosition).toBe('left')
    })
  })

  // f30 B6 D5b（2026-10-18）：'210'——存量清理「智能体」侧边栏图标/tab + backfill madokaEnabled=false
  // 红先证：迁移未实现时，本组用例对 209 状态先红（agents 残留 / madokaEnabled undefined）。
  describe('migration 210: B6 图标清理 + Madoka 开关 backfill（f30 D5b）', () => {
    it('sidebarIcons 去 agents（visible/disabled 均清，其余保序）', async () => {
      const state = {
        settings: {
          sidebarIcons: {
            visible: ['assistants', 'agents', 'store', 'paintings'],
            disabled: ['notes', 'agents']
          }
        },
        _persist: { version: 209, rehydrated: false }
      }

      const migrated: any = await migrate(state as any, 210)

      expect(migrated.settings.sidebarIcons.visible).toEqual(['assistants', 'store', 'paintings'])
      expect(migrated.settings.sidebarIcons.disabled).toEqual(['notes'])
    })

    it('旧 profile 无 madokaEnabled → backfill=false', async () => {
      const state = {
        settings: { sidebarIcons: { visible: [], disabled: [] } },
        _persist: { version: 209, rehydrated: false }
      }

      const migrated: any = await migrate(state as any, 210)

      expect(migrated.settings.madokaEnabled).toBe(false)
    })

    it('已有 madokaEnabled=true 不被覆盖（幂等）', async () => {
      const state = {
        settings: { sidebarIcons: { visible: [], disabled: [] }, madokaEnabled: true },
        _persist: { version: 209, rehydrated: false }
      }

      const migrated: any = await migrate(state as any, 210)

      expect(migrated.settings.madokaEnabled).toBe(true)
    })

    it('残缺 state（无 settings/sidebarIcons）不抛异常、原样回退', async () => {
      const state = { _persist: { version: 209, rehydrated: false } }

      const migrated: any = await migrate(state as any, 210)

      expect(migrated).toBeTruthy()
      expect(migrated.settings).toBeUndefined()
    })
  })
})

/**
 * S2-GUI 补测叶 · GUI-021/022/023 EurekaMigrationDialog（renderer-browser 真 Chromium）。
 *
 * 断言钉消费方语义（selection-only，不触碰源）：
 * - GUI-021 六对标物多选：默认全选 6 项；取消一项 → 该项 unchecked + 汇总计数下降；
 *   组件只记录选择，不做任何迁移/读写（无 window.api 调用）。
 * - GUI-022 Confirm selection：产出结构化 MigrationSelection（schema 1.0.0 / mode=pending /
 *   source_policy=readonly / sources 双源 / pairs 选中集）；全不选时 Confirm 禁用且不回调。
 * - GUI-023 Cancel：onCancel 被调用、onConfirm 不被调用。
 *
 * 本文件断言可见译文 → 用独立 zh-CN 实例（只含被断言的 key），不污染其他测试文件。
 * 红先证：关键判据后附反事实断言。
 */
import { cleanup, fireEvent, render } from '@testing-library/react'
import i18n from 'i18next'
import type { ReactElement } from 'react'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { afterEach, beforeAll, describe, expect, it, vi } from 'vitest'

import EurekaMigrationDialog, { MIGRATION_PAIR_KEYS } from '../EurekaMigrationDialog'

const i18nInstance = i18n.createInstance()

beforeAll(async () => {
  await i18nInstance.use(initReactI18next).init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: {
      'zh-CN': {
        translation: {
          settings: {
            eureka: {
              migration: {
                title: 'Eureka 迁移',
                readonlyHint: '源目录只读：{{sources}} 不会被修改。此步骤只记录选择，不执行迁移。',
                sourcesJoin: '和',
                rootLabel: '工程根：{{root}}',
                groupLabel: '迁移目标',
                summary: '已选择 {{selected}} / {{total}} 项',
                cancel: '取消',
                confirm: '确认选择'
              },
              probe: {
                pairRules: '规则',
                pairSkills: '技能',
                pairAgents: '智能体',
                pairSpecs: '规格',
                pairConfig: '配置',
                pairDocuments: '文档'
              }
            }
          }
        }
      }
    },
    interpolation: { escapeValue: false }
  })
})

afterEach(() => cleanup())

const renderDialog = (ui: ReactElement) => render(<I18nextProvider i18n={i18nInstance}>{ui}</I18nextProvider>)

describe('GUI-021 六对标物多选（selection-only）', () => {
  it('默认全选 6 项；取消 rules 后该项 unchecked 且汇总变 5/6', () => {
    const { container } = renderDialog(<EurekaMigrationDialog onConfirm={vi.fn()} />)

    const boxes = Array.from(container.querySelectorAll('[data-migration-pair]')) as HTMLInputElement[]
    expect(boxes.length).toBe(MIGRATION_PAIR_KEYS.length)
    expect(boxes.every((b) => b.checked)).toBe(true)

    const summary = container.querySelector('[data-migration-selection-summary]') as HTMLElement
    expect(summary.textContent).toContain('已选择 6 / 6 项')

    const rules = container.querySelector('[data-migration-pair="rules"]') as HTMLInputElement
    fireEvent.click(rules)
    expect(rules.checked).toBe(false)
    expect(summary.textContent).toContain('已选择 5 / 6 项')

    // 红先证：反事实（取消后汇总仍 6/6）必须抛错
    expect(() => expect(summary.textContent).toContain('已选择 6 / 6 项')).toThrow()
  })

  it('不与任何文件系统/网络通道交互（只记录选择）', () => {
    const get = vi.fn()
    const write = vi.fn()
    vi.stubGlobal('api', { file: { get, write } })
    renderDialog(<EurekaMigrationDialog onConfirm={vi.fn()} />)
    expect(get).not.toHaveBeenCalled()
    expect(write).not.toHaveBeenCalled()
    // 红先证：反事实（发生读写）必须抛错
    expect(() => expect(get).toHaveBeenCalled()).toThrow()
  })
})

describe('GUI-022 Confirm selection 产出结构化选择', () => {
  it('全选 Confirm → schema 1.0.0 / mode=pending / source_policy=readonly / 双源 / 6 pairs', () => {
    const onConfirm = vi.fn()
    const { container } = renderDialog(<EurekaMigrationDialog onConfirm={onConfirm} root="D:\\proj" />)

    fireEvent.click(container.querySelector('[data-migration-confirm]') as HTMLElement)

    expect(onConfirm).toHaveBeenCalledTimes(1)
    const selection = onConfirm.mock.calls[0][0]
    expect(selection.schema_version).toBe('1.0.0')
    expect(selection.mode).toBe('pending')
    expect(selection.source_policy).toBe('readonly')
    expect(selection.sources).toEqual(['trae', 'opencode'])
    expect(selection.pairs).toEqual([...MIGRATION_PAIR_KEYS])

    // 红先证：反事实（mode 非 pending）必须抛错
    expect(() => expect(selection.mode).toBe('committed')).toThrow()
  })

  it('全部取消 → Confirm 禁用且点击不回调', () => {
    const onConfirm = vi.fn()
    const { container } = renderDialog(<EurekaMigrationDialog onConfirm={onConfirm} />)

    for (const key of MIGRATION_PAIR_KEYS) {
      fireEvent.click(container.querySelector(`[data-migration-pair="${key}"]`) as HTMLElement)
    }
    const confirm = container.querySelector('[data-migration-confirm]') as HTMLButtonElement
    expect(confirm.disabled).toBe(true)
    fireEvent.click(confirm)
    expect(onConfirm).not.toHaveBeenCalled()

    // 红先证：反事实（空选却回调）必须抛错
    expect(() => expect(onConfirm).toHaveBeenCalled()).toThrow()
  })
})

describe('GUI-023 Cancel 关闭不写', () => {
  it('Cancel → onCancel 调用、onConfirm 不调用', () => {
    const onConfirm = vi.fn()
    const onCancel = vi.fn()
    const { container } = renderDialog(<EurekaMigrationDialog onConfirm={onConfirm} onCancel={onCancel} />)

    fireEvent.click(container.querySelector('[data-migration-cancel]') as HTMLElement)
    expect(onCancel).toHaveBeenCalledTimes(1)
    expect(onConfirm).not.toHaveBeenCalled()

    // 红先证：反事实（Cancel 触发 Confirm）必须抛错
    expect(() => expect(onConfirm).toHaveBeenCalled()).toThrow()
  })
})

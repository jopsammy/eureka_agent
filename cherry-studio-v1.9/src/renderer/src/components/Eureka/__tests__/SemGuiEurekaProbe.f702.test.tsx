/**
 * S2-GUI 补测叶 · GUI-009/010/011 EurekaProbeButton（renderer-browser 真 Chromium）。
 *
 * 断言钉消费方语义（不读实现内部，只看机判锚）：
 * - GUI-009 触发探测：单击 `[data-eureka-probe-trigger]` → 真实 useEurekaProbe 调用
 *   `window.api.file.get` 探测工程根/`.eureka`/六对标物 → `[data-eureka-probe-result]` 出现，
 *   `data-exists` 与 `[data-eureka-pair-*]` 反映真实存在性；根不可读时 fail-closed 为 `degraded=permission`
 *   且不给初始化确认面（不得据不可判定结果触发 init）。
 * - GUI-010 批准初始化：`.eureka` 明确缺失 → 批准 → 真实 `initEurekaSkeleton` 对 8 个骨架目录
 *   调用 `window.api.file.mkdir` + `write`，`[data-eureka-probe-initialized]` = 创建目录数。
 * - GUI-011 拒绝初始化：`.eureka` 明确缺失 → 拒绝 → `[data-eureka-probe-declined]` 出现且零落盘。
 *
 * 本文件断言可见译文 → 用独立 zh-CN 实例（只含被断言的 key），不污染其他测试文件。
 * 红先证：每个用例正断言后附反事实断言（期望相反值必须抛错），证明判据非恒真、有区分力。
 */
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import type { ReactElement } from 'react'
import { I18nextProvider, initReactI18next } from 'react-i18next'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import EurekaProbeButton from '../EurekaProbeButton'

const norm = (p: string): string => p.replace(/\\/g, '/').toLowerCase()
const ROOT = 'D:\\proj'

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
              probe: {
                triggerLabel: 'Eureka',
                probing: '探测中…',
                exists: '已检测到 .eureka',
                missing: '未检测到 .eureka',
                degraded: '探测不可判定（{{reason}}），请稍后重试',
                degradedTimeout: '超时',
                degradedPermission: '无权限',
                pairYes: '有',
                pairNo: '无',
                pairRules: '规则',
                pairSkills: '技能',
                pairAgents: '智能体',
                pairSpecs: '规格',
                pairConfig: '配置',
                pairDocuments: '文档',
                confirm: '是否初始化 .eureka 骨架？',
                approve: '初始化',
                decline: '取消',
                declined: '已取消，未写入',
                initialized: '已初始化 {{count}} 个目录',
                initRefused: '当前探测结果不足以初始化，请重试。',
                failed: '探测失败，请重试。',
                initFailed: '初始化失败，请重试。'
              }
            }
          }
        }
      }
    },
    interpolation: { escapeValue: false }
  })
})

let present: Set<string>
let fileGet: ReturnType<typeof vi.fn>
let fileMkdir: ReturnType<typeof vi.fn>
let fileWrite: ReturnType<typeof vi.fn>

beforeEach(() => {
  present = new Set()
  fileGet = vi.fn(async (p: string) => (present.has(norm(p)) ? { path: p } : null))
  fileMkdir = vi.fn(async (p: string) => {
    present.add(norm(p))
  })
  fileWrite = vi.fn(async (p: string) => {
    present.add(norm(p))
  })
  vi.stubGlobal('api', { file: { get: fileGet, mkdir: fileMkdir, write: fileWrite } })
})

afterEach(() => {
  cleanup()
})

const renderProbe = (ui: ReactElement) => render(<I18nextProvider i18n={i18nInstance}>{ui}</I18nextProvider>)

const add = (p: string): void => {
  present.add(norm(p))
}

describe('GUI-009 EurekaProbeButton 触发探测（fast probe + 六对标物）', () => {
  it('单击 trigger → file.get 被调用，result 出现且 exists/pairs 反映真实存在性', async () => {
    add('D:/proj')
    add('D:/proj/.eureka')
    add('D:/proj/.eureka/rules')
    add('D:/proj/.eureka/config')

    const { container } = renderProbe(<EurekaProbeButton root={ROOT} />)
    fireEvent.click(container.querySelector('[data-eureka-probe-trigger]') as HTMLElement)

    await waitFor(() => expect(container.querySelector('[data-eureka-probe-result]')).not.toBeNull())

    const result = container.querySelector('[data-eureka-probe-result]') as HTMLElement
    expect(result.getAttribute('data-exists')).toBe('true')
    expect(fileGet).toHaveBeenCalled()

    const rules = container.querySelector('[data-eureka-pair-rules]') as HTMLElement
    const skills = container.querySelector('[data-eureka-pair-skills]') as HTMLElement
    expect(rules.getAttribute('data-eureka-pair-rules')).toBe('true')
    expect(skills.getAttribute('data-eureka-pair-skills')).toBe('false')

    // pairs 行改为中文标签 + 是/否
    expect(rules.textContent).toContain('规则')
    expect(rules.textContent).toContain('有')
    expect(skills.textContent).toContain('技能')
    expect(skills.textContent).toContain('无')

    // 红先证：反事实（exists 应为 false）必须抛错
    expect(() => expect(result.getAttribute('data-exists')).toBe('false')).toThrow()
    // 红先证：反事实（rules 应为 false）必须抛错
    expect(() => expect(rules.getAttribute('data-eureka-pair-rules')).toBe('false')).toThrow()
    // 红先证：反事实（rules 值应为「无」）必须抛错
    expect(() => expect(rules.textContent).toContain('无')).toThrow()
  })

  it('根不可读 → fail-closed degraded=permission，且不出现初始化确认面', async () => {
    fileGet.mockRejectedValueOnce(new Error('EACCES'))

    const { container } = renderProbe(<EurekaProbeButton root={ROOT} />)
    fireEvent.click(container.querySelector('[data-eureka-probe-trigger]') as HTMLElement)

    await waitFor(() => expect(container.querySelector('[data-eureka-probe-result]')).not.toBeNull())
    const result = container.querySelector('[data-eureka-probe-result]') as HTMLElement
    expect(result.getAttribute('data-degraded')).toBe('permission')
    expect(result.getAttribute('data-exists')).toBe('false')
    // fail-closed：不可判定不得给出 init 确认面
    expect(container.querySelector('[data-eureka-probe-confirm]')).toBeNull()

    // 红先证：反事实（degraded 应为空）必须抛错
    expect(() => expect(result.getAttribute('data-degraded')).toBe('')).toThrow()
  })
})

describe('GUI-010 EurekaProbeButton 批准初始化 .eureka 骨架', () => {
  it('.eureka 缺失 → 批准 → 8 个骨架目录落地（mkdir+write 各 8 次）', async () => {
    add('D:/proj')

    const { container } = renderProbe(<EurekaProbeButton root={ROOT} />)
    fireEvent.click(container.querySelector('[data-eureka-probe-trigger]') as HTMLElement)

    await waitFor(() => expect(container.querySelector('[data-eureka-probe-confirm]')).not.toBeNull())
    fireEvent.click(container.querySelector('[data-eureka-probe-approve]') as HTMLElement)

    await waitFor(() => expect(container.querySelector('[data-eureka-probe-initialized]')).not.toBeNull())
    const init = container.querySelector('[data-eureka-probe-initialized]') as HTMLElement
    expect(init.getAttribute('data-eureka-probe-initialized')).toBe('8')
    expect(fileMkdir).toHaveBeenCalledTimes(8)
    expect(fileWrite).toHaveBeenCalledTimes(8)

    // 红先证：反事实（只有 7 个目录）必须抛错
    expect(() => expect(init.getAttribute('data-eureka-probe-initialized')).toBe('7')).toThrow()
  })
})

describe('GUI-011 EurekaProbeButton 拒绝初始化', () => {
  it('.eureka 缺失 → 拒绝 → 标注「已取消，未写入」，零 mkdir/write', async () => {
    add('D:/proj')

    const { container } = renderProbe(<EurekaProbeButton root={ROOT} />)
    fireEvent.click(container.querySelector('[data-eureka-probe-trigger]') as HTMLElement)

    await waitFor(() => expect(container.querySelector('[data-eureka-probe-confirm]')).not.toBeNull())
    fireEvent.click(container.querySelector('[data-eureka-probe-decline]') as HTMLElement)

    await waitFor(() => expect(container.querySelector('[data-eureka-probe-declined]')).not.toBeNull())
    const declined = container.querySelector('[data-eureka-probe-declined]') as HTMLElement
    expect(declined.textContent).toContain('已取消')
    expect(declined.textContent).toContain('未写入')
    expect(fileMkdir).not.toHaveBeenCalled()
    expect(fileWrite).not.toHaveBeenCalled()

    // 红先证：反事实（拒绝后仍落盘）必须抛错
    expect(() => expect(fileMkdir).toHaveBeenCalled()).toThrow()
  })
})

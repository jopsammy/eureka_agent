/**
 * F21 R8-3 —— 顶栏实例徽标（InstanceBadge，渲染层）测试（通道 A · browser mode 真实 Chromium）。
 *
 * 变更文档：.trae/documents/20261007_模块8_顶栏实例徽标.md（模块8-20261007-R8R3）+
 * 20261007_模块8_顶栏徽标精简.md（R9-1）。
 * 人类裁决（2026-10-07 R9-1）：「顶栏徽标字太多……常规的就是一个点就行了。多开的时候有克制
 * 表达这是多开的实例就行……如果有（blackbox 能识别实例——R9-1a 已落地），则连编号都不需要。」
 * —— 常规=纯色点无文字；多开=点+「多开」；自迭代=琥珀点+「自迭代」；端口谱等长信息下线。
 *
 * 红先证形态：
 * - R8-3 RED（首实现前）：GREEN 用例经动态 import 加载组件 → 模块缺席必败（badge/red_ui.txt）；
 * - R9-1 RED（精简前，本批）：新形态断言对 R8-3 旧组件跑红——旧形态带 label/tag 文字与长
 *   tooltip，textContent === '' / toBe('多开') / toBe('dev-100') 必败（r9/badge/red_ui.txt）；
 * - 判别格（区分力，永久在档）：改前顶栏 stub（无徽标）→ 徽标选择器零命中（E4/E5 同款范式）；
 *   旧文案缺席判别用旧形态独有片段（「· dev-default」连写形）作反事实——防「新文案是旧子串」
 *   陷阱（如「多开」⊂「多开 · dev-100」：不得以 not.toContain('多开') 判旧文案缺席）。
 *
 * mock 纪律（AGENTS.md §4.8）：零 vi.mock 组件链——被测组件自包含（antd Tooltip 真渲染 +
 * i18next 真 t）；仅 stub window.api（eurekaInstance.getInfo；browser 模式无 preload）。
 * TDZ 纪律：组件零 store 引用（不引 @renderer/store）——本套件同免责。
 *
 * i18n 口径：组件走直接 `t(key, 默认文案)` 形（与 AgentNavbar 同款；key 未入 locale 资源，
 * i18n:sync 另账）。browser 测试无应用入口的 i18n.init ⇒ 本套件 beforeAll 初始化默认实例
 * （空资源 zh-CN）——钉「key 缺席 → 默认文案兜底」这一现网等价路径（U6 套件 init 先例）。
 *
 * 器械自检（观测动作发生性断言）：
 * - 在场类用例：waitFor 徽标锚点命中 > 0 后才做形态断言；
 * - 缺席类用例：先证观测动作确实发生（getInfo 已调用 / api 面缺席注入事实）后才判零渲染。
 */
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import i18n from 'i18next'
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

const apiMock = vi.hoisted(() => ({ eurekaInstance: { getInfo: vi.fn() } }))

beforeAll(async () => {
  // 默认 i18next 实例未初始化时 t() 返回 undefined（label 会空）——初始化 + 空资源，
  // 使 key 缺席路径与现网一致：t(key, 默认文案) → 默认文案（i18n:sync 另账）。
  await i18n.init({
    lng: 'zh-CN',
    fallbackLng: 'zh-CN',
    resources: { 'zh-CN': { translation: {} } },
    interpolation: { escapeValue: false }
  })
})

// 逐用例重钉（缺席类用例会临时换掉 api 面，healing 靠 beforeEach 重钉）
beforeEach(() => {
  vi.stubGlobal('api', apiMock)
  apiMock.eurekaInstance.getInfo.mockReset().mockResolvedValue(REGULAR_INFO)
})

afterEach(() => {
  cleanup()
})

/** 常规基线（dev-default，offset 0）。 */
const REGULAR_INFO = {
  instanceTag: 'dev-default',
  mode: 'dev' as const,
  spectrumOffset: 0,
  pid: 1234,
  ports: { vite: 5173, kernel: 4096, bridge: 8770 }
}
/** 多开实例（dev-100，offset 100；核口共享 base 4096）。 */
const MULTI_INFO = {
  instanceTag: 'dev-100',
  mode: 'dev' as const,
  spectrumOffset: 100,
  pid: 5678,
  ports: { vite: 5273, kernel: 4096, bridge: 8770 }
}
/** 自迭代实例（self-iteration-20000，offset 20000）。 */
const SI_INFO = {
  instanceTag: 'self-iteration-20000',
  mode: 'self-iteration' as const,
  spectrumOffset: 20000,
  pid: 9999,
  ports: { vite: 25173, kernel: 24096, bridge: 28770 }
}

const loadBadge = (): Promise<{ default: React.ComponentType<{ dev?: boolean }> }> => import('../InstanceBadge')

/** 渲染 + 器械自检（waitFor 徽标锚点命中）后返回。 */
const renderBadge = async (info: unknown) => {
  apiMock.eurekaInstance.getInfo.mockResolvedValue(info)
  const { default: InstanceBadge } = await loadBadge()
  const utils = render(<InstanceBadge />)
  const badge = await waitFor(() => {
    const el = utils.container.querySelector('[data-eureka="instance-badge"]') as HTMLElement
    expect(el, '徽标应挂载（getInfo 就绪后）').not.toBeNull()
    return el
  })
  return { ...utils, badge }
}

const dotColorOf = (badge: HTMLElement): string => {
  const dot = badge.querySelector('[data-eureka="instance-badge-dot"]') as HTMLElement
  expect(dot, '圆点锚点应命中').not.toBeNull()
  return getComputedStyle(dot).backgroundColor
}

/** 改前顶栏右区 stub（无徽标）——判别格的「缺席」变体。 */
const PreChangeNavbarRightStub = () => (
  <div data-eureka="navbar-right-stub">
    <span>update</span>
    <span>spawn</span>
    <span>search</span>
  </div>
)

describe('F21-R8-3 顶栏实例徽标（browser mode）', () => {
  it('判别格：改前顶栏 stub（无徽标）→ 徽标选择器零命中（「徽标在场」判据区分力）', () => {
    render(<PreChangeNavbarRightStub />)
    // 器械自检：stub 自身锚点在场（否则零命中无意义）
    expect(document.querySelectorAll('[data-eureka="navbar-right-stub"]').length).toBeGreaterThan(0)
    expect(document.querySelector('[data-eureka="instance-badge"]')).toBeNull()
  })

  it('GREEN 常规（R9-1）：dev-default / offset=0 → tone=regular 纯色点零文字；tag 经 data 属性承载', async () => {
    const { badge } = await renderBadge(REGULAR_INFO)
    expect(badge.dataset.eurekaTone).toBe('regular')
    expect(badge.dataset.eurekaMode).toBe('dev')
    // 新形态：纯色点——无 label/tag/分隔符任何文字（textContent 恰为空）
    expect(badge.textContent).toBe('')
    expect(badge.querySelector('[data-eureka="instance-badge-label"]')).toBeNull()
    expect(badge.querySelector('[data-eureka="instance-badge-tag"]')).toBeNull()
    // 旧文案反事实（旧形态独有片段：「· dev-default」连写形 /「常规」label——新形态均缺席）
    expect(badge.textContent).not.toContain('· dev-default')
    expect(badge.textContent).not.toContain('常规')
    // 机器可读 tag（探针面：零文字形态下 tag 由根属性承载，替代旧 tag 文本锚）
    expect(badge.dataset.eurekaTag).toBe('dev-default')
    // 低饱和无强调（常规灰 #8a8f98；克制形态）
    expect(dotColorOf(badge)).toBe('rgb(138, 143, 152)')
  })

  it('GREEN 多开（R9-1）：dev-100 / offset=100 → 点+「多开」二字，不带编号/无 tag（textContent 恰为「多开」）', async () => {
    const { badge } = await renderBadge(MULTI_INFO)
    expect(badge.dataset.eurekaTone).toBe('multi')
    expect(badge.dataset.eurekaMode).toBe('dev')
    expect(badge.querySelector('[data-eureka="instance-badge-label"]')?.textContent).toBe('多开')
    // 克制表达：textContent 恰为「多开」——无编号（dev-100/100）、无 tag、无分隔符
    expect(badge.textContent).toBe('多开')
    // 旧文案反事实（旧形态独有连写形「· dev-100」；「多开」本身是新文案，不作缺席判据）
    expect(badge.textContent).not.toContain('· dev-100')
    expect(badge.textContent).not.toContain('dev-100')
    expect(badge.querySelector('[data-eureka="instance-badge-tag"]')).toBeNull()
    expect(badge.dataset.eurekaTag).toBe('dev-100')
  })

  it('GREEN 自迭代（R9-1）：琥珀点+「自迭代」二字（textContent 恰为「自迭代」）；琥珀与常规灰对比判别，非恒真', async () => {
    // 对照基线：先取常规形态点色
    const { badge: regularBadge, unmount } = await renderBadge(REGULAR_INFO)
    const regularColor = dotColorOf(regularBadge)
    unmount()
    // 受测：自迭代形态
    const { badge } = await renderBadge(SI_INFO)
    expect(badge.dataset.eurekaTone).toBe('self-iteration')
    expect(badge.dataset.eurekaMode).toBe('self-iteration')
    expect(badge.querySelector('[data-eureka="instance-badge-label"]')?.textContent).toBe('自迭代')
    expect(badge.textContent).toBe('自迭代')
    // 旧文案反事实（旧形态独有片段：tag/offset 均缺席）
    expect(badge.textContent).not.toContain('self-iteration-20000')
    expect(badge.textContent).not.toContain('20000')
    expect(badge.dataset.eurekaTag).toBe('self-iteration-20000')
    const siColor = dotColorOf(badge)
    // 琥珀 #b45309（克制但可辨；非大面积高饱和）
    expect(siColor).toBe('rgb(180, 83, 9)')
    // 区分力：强调色 ≠ 常规灰（防「两形态同色」恒真）
    expect(siColor).not.toBe(regularColor)
  })

  it('GREEN tooltip（R9-1 极简）：hover → 仅实例 tag 一词；端口谱/pid/offset 长信息全部缺席（blackbox 承载）', async () => {
    const { badge } = await renderBadge(MULTI_INFO)
    fireEvent.mouseEnter(badge)
    const tip = await waitFor(
      () => {
        const el = document.querySelector('[data-eureka="instance-badge-tooltip"]') as HTMLElement
        expect(el, 'tooltip 应挂载（portal 到 body）').not.toBeNull()
        return el
      },
      { timeout: 3000 }
    )
    // 极简：恰为 tag 一词（旧 tooltip 独有片段全部缺席）
    expect(tip.textContent).toBe('dev-100')
    expect(tip.textContent).not.toContain('vite')
    expect(tip.textContent).not.toContain('pid')
    expect(tip.textContent).not.toContain('offset')
    expect(tip.textContent).not.toContain('5273') // vite 端口
    expect(tip.textContent).not.toContain('5678') // pid
    expect(tip.textContent).not.toContain('4096') // kernel（多开共享核）
    expect(tip.textContent).not.toContain('8770') // bridge
    // tag 锚迁移至 tooltip 内（hover 态可提取；常态由根属性 data-eureka-tag 承载）
    expect(tip.querySelector('[data-eureka="instance-badge-tag"]')?.textContent).toBe('dev-100')
  })

  it('GREEN 失败关闭：getInfo reject / 返回空 / 形状不合 → 静默零渲染（不炸 UI、不补假数据）', async () => {
    const { default: InstanceBadge } = await loadBadge()
    // a) reject（IPC 失败）
    apiMock.eurekaInstance.getInfo.mockRejectedValue(new Error('ipc down'))
    const r1 = render(<InstanceBadge />)
    await waitFor(() => expect(apiMock.eurekaInstance.getInfo).toHaveBeenCalled()) // 器械自检：观测动作已发生
    expect(r1.container.innerHTML).toBe('')
    r1.unmount()
    // b) resolve 空（IPC 无应答）
    apiMock.eurekaInstance.getInfo.mockReset().mockResolvedValue(undefined)
    const r2 = render(<InstanceBadge />)
    await waitFor(() => expect(apiMock.eurekaInstance.getInfo).toHaveBeenCalled())
    expect(r2.container.innerHTML).toBe('')
    r2.unmount()
    // c) 形状不合（缺 mode/offset —— 不采信）
    apiMock.eurekaInstance.getInfo.mockReset().mockResolvedValue({ instanceTag: 'dev-x' })
    const r3 = render(<InstanceBadge />)
    await waitFor(() => expect(apiMock.eurekaInstance.getInfo).toHaveBeenCalled())
    expect(r3.container.innerHTML).toBe('')
  })

  it('GREEN（A3 诚实缺席）：window.api.eurekaInstance 面缺席 → 零渲染零异常', async () => {
    vi.stubGlobal('api', {}) // 注入事实：eurekaInstance 面缺席（旧 preload / 非 Electron 环境）
    const { default: InstanceBadge } = await loadBadge()
    const { container } = render(<InstanceBadge />)
    expect(container.innerHTML).toBe('')
    // 有界 settle 窗（30ms）后复查：无延期渲染泄漏
    await new Promise((r) => setTimeout(r, 30))
    expect(container.innerHTML).toBe('')
    expect(document.querySelector('[data-eureka="instance-badge"]')).toBeNull()
  })

  it('GREEN（dev-only 门控）：dev=false（打包形态门控值）→ 零渲染且 getInfo 零调用（门控先于观测）', async () => {
    const { default: InstanceBadge } = await loadBadge()
    const { container } = render(<InstanceBadge dev={false} />)
    await new Promise((r) => setTimeout(r, 30))
    expect(container.innerHTML).toBe('')
    expect(apiMock.eurekaInstance.getInfo).not.toHaveBeenCalled()
  })
})

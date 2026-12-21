/**
 * F21 E5 —— 自迭代藏式入口（Blackbox 面板暗红按钮，渲染层）测试（通道 A · browser mode 真实 Chromium）。
 *
 * 变更文档：.trae/documents/20261005_模块0_E5自迭代藏式入口.md（模块0-20261005-F21E5）。
 * 口径：CP2 终裁 K7 六点（人类四轮定稿）——藏点/hover 梗/二次确认警告梗/spawn/显式态逐点断言。
 * R9-4（2026-10-07 人类四轮活测第④项，原话逐字）：红钮文案极简——hover=「不要点这个按钮」；
 * 弹窗=「都说了不要点」+ 双按钮「饶他一命」「我就要按下去」；副行/警告长文/实例回显（getInfo
 * 显式态与 latch hint 文案）全部移除；交互逻辑（latch/二次确认→点火→awaitReady→toast）不变。
 * 变更档：.trae/documents/20261007_模块8_红钮文案极简.md
 *
 * 红先证形态：
 * - 实现前 RED 跑：GREEN 用例经动态 import 加载组件 → 模块缺席必败（证据 impl/red_ui.txt）；
 * - 判别格（区分力，永久在档）：无藏钮面板 stub 变体 → 选择器零命中（E4/E1 同款范式）。
 *
 * mock 纪律（AGENTS.md §4.8）：零 vi.mock 组件链——被测组件自包含（antd Modal/Tooltip/Button 真渲染）；
 * 仅 stub window.api（eurekaInstance）与 window.toast（vi.stubGlobal；browser 模式无 preload）。
 * 面板锚点 = stub div[data-blackbox="panel"]（模块10 面板根锚点实读，BlackboxPanel.tsx:289；
 * 已知几何 left100/top50/w400/h300 ⇒ rect.right=500 / rect.bottom=350）。
 *
 * 器械自检：断言前锚点命中数 > 0（判别格自身的「零命中」是受控期望，非器械缺陷）。
 */
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const apiMock = vi.hoisted(() => ({
  eurekaInstance: {
    getInfo: vi.fn(),
    previewSpawn: vi.fn(),
    spawnInstance: vi.fn(),
    // R8-2a（2026-10-07）：就绪判定通道（三段式 toast 消费面）
    awaitReady: vi.fn()
  }
}))
const toastMock = vi.hoisted(() => ({ success: vi.fn(), error: vi.fn(), info: vi.fn(), warning: vi.fn() }))

vi.stubGlobal('api', apiMock)
vi.stubGlobal('toast', toastMock)

/**
 * R8-2b（2026-10-07 收尾批 F1）：点火携带配置 seed——组件经 window.store（store/index.ts 启动即挂的
 * 全局）取点击时点快照（与 SpawnInstanceButton R4-B 同款路径）；browser 模式无 store，注入 holder
 * 供「store 不可用」分支用例逐案改写。
 */
const storeHolder = vi.hoisted(() => ({ current: null as unknown }))
vi.stubGlobal('store', { getState: () => storeHolder.current })

/** seed 断言用的 store 最小态（providers 白名单关键字段）。 */
const STORE_LLM = { providers: [{ id: 'stub-provider', name: 'Stub' }], defaultModel: null }

const INFO = {
  instanceTag: 'dev-default',
  mode: 'dev' as const,
  spectrumOffset: 0,
  pid: 1234,
  ports: { vite: 5173, kernel: 4096, bridge: 8770 }
}
const SI_RESULT = {
  mode: 'self-iteration' as const,
  offset: 20000,
  instanceTag: 'self-iteration-20000',
  ports: { vite: 25173, cdp: 29333, api: 43333, kernel: 24096, bridge: 28770, bridgeShared: false },
  logFile: 'D:/eureka_agent/test_reports/start_dev_self-iteration-20000.log',
  pythonCmd: 'python',
  pid: 9999
}

const loadTrigger = (): Promise<{
  default: React.ComponentType<{
    panelOpen: boolean
    full: boolean
    panelPos: { x: number; y: number } | null
    dev?: boolean
    prod?: boolean
  }>
}> => import('../SelfIterationTrigger')

/** 面板锚点 stub（模块10 BlackboxPanel 根锚点同款 data-blackbox="panel"；已知几何供定位断言）。 */
const PanelStub = () => (
  <div data-blackbox="panel" style={{ position: 'fixed', left: 100, top: 50, width: 400, height: 300 }} />
)

/** 改前面板形态 stub（无藏钮）——判别格的「缺席」变体。 */
const PreChangePanelStub = () => (
  <div data-blackbox="panel" style={{ position: 'fixed', left: 100, top: 50, width: 400, height: 300 }}>
    <span>timeline</span>
  </div>
)

beforeEach(async () => {
  apiMock.eurekaInstance.getInfo.mockReset().mockResolvedValue(INFO)
  apiMock.eurekaInstance.previewSpawn.mockReset()
  apiMock.eurekaInstance.spawnInstance.mockReset().mockResolvedValue({ success: true, data: SI_RESULT })
  apiMock.eurekaInstance.awaitReady.mockReset().mockResolvedValue({
    success: true,
    data: {
      status: 'ready',
      instanceTag: 'self-iteration-20000',
      readyPorts: { vite: 25173, api: 43333 },
      error: null,
      logFile: SI_RESULT.logFile,
      waitedMs: 100
    }
  })
  toastMock.success.mockClear()
  toastMock.error.mockClear()
  toastMock.info.mockClear()
  toastMock.warning.mockClear()
  // R8-2b：store 逐案复位（「store 不可用」用例改写后不串染）
  storeHolder.current = { llm: STORE_LLM }
  // R8-2a：跨组件 latch 为模块级状态——逐用例复位（best-effort：RED 期模块缺席不炸套件）
  try {
    const { spawnLatch } = await import('../eurekaSpawnLatch')
    spawnLatch.end()
  } catch {
    /* RED 期（模块未实现）忽略 */
  }
})

afterEach(() => {
  cleanup()
})

describe('F21-E5 自迭代藏式按钮（browser mode）', () => {
  it('判别格：改前面板 stub 变体 → 藏钮选择器零命中（「按钮在场」判据区分力）', () => {
    render(<PreChangePanelStub />)
    // 器械自检：面板锚点在场（否则零命中无意义）
    expect(document.querySelectorAll('[data-blackbox="panel"]').length).toBeGreaterThan(0)
    expect(document.querySelector('[data-eureka="self-iteration-hidden-button"]')).toBeNull()
  })

  it('GREEN：panelOpen=true → 藏钮渲染于面板 rect 右下角（left/top 由锚点测量推导）', async () => {
    const { default: SelfIterationTrigger } = await loadTrigger()
    const { container } = render(
      <>
        <PanelStub />
        <SelfIterationTrigger panelOpen full={false} panelPos={null} />
      </>
    )
    const btn = await waitFor(() => {
      const el = container.querySelector('[data-eureka="self-iteration-hidden-button"]') as HTMLElement
      expect(el, '藏钮应挂载').not.toBeNull()
      return el
    })
    // 几何契约：锚点 rect.right=500 / bottom=350；钮 14px、内缩 8px ⇒ left=478 / top=328
    expect(btn.style.left).toBe('478px')
    expect(btn.style.top).toBe('328px')
  })

  it('R9-4 GREEN：hover → tooltip 仅一句「不要点这个按钮」（副行/实例回显/⛔ 均不呈现）', async () => {
    const { default: SelfIterationTrigger } = await loadTrigger()
    const { container } = render(
      <>
        <PanelStub />
        <SelfIterationTrigger panelOpen full={false} panelPos={null} />
      </>
    )
    const btn = await waitFor(() => {
      const el = container.querySelector('[data-eureka="self-iteration-hidden-button"]') as HTMLElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.mouseEnter(btn)
    await waitFor(() => {
      const tip = document.querySelector('[data-eureka="self-iteration-tooltip"]')
      expect(tip, 'tooltip 应挂载（portal 到 body）').not.toBeNull()
    })
    const tipText = document.querySelector('[data-eureka="self-iteration-tooltip"]')?.textContent ?? ''
    // R9-4 人类原话逐字：悬浮文案就是一句「不要点这个按钮」
    expect(tipText).toContain('不要点这个按钮')
    // 旧文案缺席判别（RED 驱动）：旧主行「千万不要」/副行「点了会拉起」/实例回显不得在场
    expect(tipText).not.toContain('千万不要')
    expect(tipText).not.toContain('点了会拉起')
    expect(tipText).not.toContain('当前实例')
    expect(tipText).not.toContain('dev-default')
  })

  it('R9-4 GREEN：点击 → 弹层 = 「都说了不要点」+ 双按钮「饶他一命」「我就要按下去」（长文/实例回显不呈现）', async () => {
    const { default: SelfIterationTrigger } = await loadTrigger()
    const { container } = render(
      <>
        <PanelStub />
        <SelfIterationTrigger panelOpen full={false} panelPos={null} />
      </>
    )
    const btn = await waitFor(() => {
      const el = container.querySelector('[data-eureka="self-iteration-hidden-button"]') as HTMLElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.click(btn)
    await waitFor(() => {
      expect(document.querySelector('[data-eureka="self-iteration-confirm"]')).not.toBeNull()
    })
    const layerText = document.querySelector('[data-eureka="self-iteration-confirm"]')?.textContent ?? ''
    // R9-4 人类原话逐字：弹窗就是「都说了不要点」（无句号）+ 两只按钮
    expect(layerText).toContain('都说了不要点')
    expect(layerText).not.toContain('都说了不要点。')
    // 旧文案缺席判别（RED 驱动）：警告长文/实例回显/旧按钮文案不得在场
    expect(layerText).not.toContain('将拉起深隔离自迭代工作台')
    expect(layerText).not.toContain('当前实例')
    expect(layerText).not.toContain('dev-default')
    expect(layerText).not.toContain('饶它一命')
    expect(layerText).not.toContain('我意已决')
    const spare = document.querySelector('[data-eureka="self-iteration-spare"]')
    const ignite = document.querySelector('[data-eureka="self-iteration-ignite"]')
    expect(spare, '取消钮应在场').not.toBeNull()
    expect(ignite, '危险钮应在场').not.toBeNull()
    expect(spare?.textContent).toContain('饶他一命')
    expect(ignite?.textContent).toContain('我就要按下去')
  })

  it('GREEN（K7④/R9-4）：饶他一命 → 弹层关闭 + spawn 零调用', async () => {
    const { default: SelfIterationTrigger } = await loadTrigger()
    const { container } = render(
      <>
        <PanelStub />
        <SelfIterationTrigger panelOpen full={false} panelPos={null} />
      </>
    )
    const btn = await waitFor(() => {
      const el = container.querySelector('[data-eureka="self-iteration-hidden-button"]') as HTMLElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.click(btn)
    const spare = await waitFor(() => {
      const el = document.querySelector('[data-eureka="self-iteration-spare"]') as HTMLElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.click(spare)
    await waitFor(() => {
      expect(document.querySelector('[data-eureka="self-iteration-confirm"]')).toBeNull()
    })
    expect(apiMock.eurekaInstance.spawnInstance).not.toHaveBeenCalled()
  })

  it('GREEN（K7⑤ + R8-2b 契约更新）：点火 → spawnInstance("self-iteration", seed) 一次（seed 白名单）→ 启动中 info → awaitReady 就绪 → success；弹层关闭', async () => {
    const { default: SelfIterationTrigger } = await loadTrigger()
    const { container } = render(
      <>
        <PanelStub />
        <SelfIterationTrigger panelOpen full={false} panelPos={null} />
      </>
    )
    const btn = await waitFor(() => {
      const el = container.querySelector('[data-eureka="self-iteration-hidden-button"]') as HTMLElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.click(btn)
    const ignite = await waitFor(() => {
      const el = document.querySelector('[data-eureka="self-iteration-ignite"]') as HTMLElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.click(ignite)
    await waitFor(() => {
      expect(apiMock.eurekaInstance.spawnInstance).toHaveBeenCalledTimes(1)
      // R8-2b（红先证判据）：请求②无 seed（旧实现）→ 本断言必败；修复后绿
      expect(apiMock.eurekaInstance.spawnInstance).toHaveBeenCalledWith(
        'self-iteration',
        expect.objectContaining({ schemaVersion: 1, onboardingCompleted: true })
      )
    })
    // seed 内容 = store 白名单快照（providers 结构原样携带——点火实例跳过 onboarding 直达主界面的前置）
    const seedArg = apiMock.eurekaInstance.spawnInstance.mock.calls[0][1] as
      | { llm?: { providers?: unknown[] } }
      | undefined
    expect(seedArg?.llm?.providers).toEqual(STORE_LLM.providers)
    // R8-2a：三段式——先「启动中」info（不得在未就绪时报已拉起），awaitReady 就绪后 success
    await waitFor(() => {
      expect(apiMock.eurekaInstance.awaitReady).toHaveBeenCalledWith('self-iteration-20000')
    })
    await waitFor(() => {
      expect(toastMock.info).toHaveBeenCalled()
      expect(toastMock.success).toHaveBeenCalledTimes(1)
      const arg = toastMock.success.mock.calls[0][0] as { title?: string }
      expect(arg.title).toContain('已就绪')
      expect(arg.title).toContain('self-iteration-20000')
    })
    await waitFor(() => {
      expect(document.querySelector('[data-eureka="self-iteration-confirm"]')).toBeNull()
    })
  })

  it('R8-2b（store 不可用 fail-visible）：零 spawn + error toast 含原因；弹层保留（不静默退回无 seed 点火）', async () => {
    storeHolder.current = undefined
    const { default: SelfIterationTrigger } = await loadTrigger()
    const { container } = render(
      <>
        <PanelStub />
        <SelfIterationTrigger panelOpen full={false} panelPos={null} />
      </>
    )
    const btn = await waitFor(() => {
      const el = container.querySelector('[data-eureka="self-iteration-hidden-button"]') as HTMLElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.click(btn)
    const ignite = await waitFor(() => {
      const el = document.querySelector('[data-eureka="self-iteration-ignite"]') as HTMLElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.click(ignite)
    await waitFor(() => {
      expect(toastMock.error).toHaveBeenCalledTimes(1)
    })
    expect(toastMock.error.mock.calls[0][0]).toContain('store')
    expect(apiMock.eurekaInstance.spawnInstance).not.toHaveBeenCalled()
    expect(document.querySelector('[data-eureka="self-iteration-confirm"]'), '失败后弹层保留').not.toBeNull()
  })

  it('GREEN（失败不静默）：spawn 信封失败 → error toast 含原因；弹层保留（可重试）', async () => {
    apiMock.eurekaInstance.spawnInstance.mockResolvedValue({
      success: false,
      error: 'EUREKA_SPAWN_NO_FREE_OFFSET：自迭代 20 槽位全占'
    })
    const { default: SelfIterationTrigger } = await loadTrigger()
    const { container } = render(
      <>
        <PanelStub />
        <SelfIterationTrigger panelOpen full={false} panelPos={null} />
      </>
    )
    const btn = await waitFor(() => {
      const el = container.querySelector('[data-eureka="self-iteration-hidden-button"]') as HTMLElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.click(btn)
    const ignite = await waitFor(() => {
      const el = document.querySelector('[data-eureka="self-iteration-ignite"]') as HTMLElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.click(ignite)
    await waitFor(() => {
      expect(toastMock.error).toHaveBeenCalledTimes(1)
      expect(toastMock.error.mock.calls[0][0]).toContain('EUREKA_SPAWN_NO_FREE_OFFSET')
    })
    expect(document.querySelector('[data-eureka="self-iteration-confirm"]'), '失败后弹层保留').not.toBeNull()
  })

  it('GREEN（门控）：panelOpen=false / dev=false / 面板锚点缺席 → 藏钮零渲染（诚实缺席不炸）', async () => {
    const { default: SelfIterationTrigger } = await loadTrigger()
    // panelOpen=false
    const { container: c1 } = render(<SelfIterationTrigger panelOpen={false} full={false} panelPos={null} />)
    expect(c1.innerHTML).toBe('')
    expect(document.querySelector('[data-eureka="self-iteration-hidden-button"]')).toBeNull()
    cleanup()
    // dev=false（打包形态门控值，同一分支；容器内 PanelStub 兄弟仍在——断言按钮缺席而非容器空）
    const { container: c2 } = render(
      <>
        <PanelStub />
        <SelfIterationTrigger panelOpen full={false} panelPos={null} dev={false} />
      </>
    )
    expect(c2.querySelector('[data-eureka="self-iteration-hidden-button"]')).toBeNull()
    expect(document.querySelector('[data-eureka="self-iteration-hidden-button"]')).toBeNull()
    cleanup()
    // 面板锚点缺席（模块10 未挂载）：锚点测量 effect 跑而锚点无果 → 钮零渲染
    //（R9-4：getInfo 显式态已随文案极简移除——原「effect 已跑 getInfo 被调」证明载体同批删除）
    const { container: c3 } = render(<SelfIterationTrigger panelOpen full={false} panelPos={null} />)
    await waitFor(() => {
      expect(c3.querySelector('[data-eureka="self-iteration-hidden-button"]')).toBeNull()
    })
  })

  // 2026-12-15 多开修复组：prebuilt/生产构建（DEV=false / PROD=true）下按钮可见性门控（red-before-green）
  // 旧实现仅认 dev（缺省 import.meta.env.DEV，生产构建 = false）⇒ prod=true 仍零渲染 → 本格先证 RED。
  it('GREEN（prod 门控）：dev=false prod=true + 面板锚点在场 → 按钮渲染 → 点击开确认 → 点火调用 spawn/awaitReady/toast.success', async () => {
    const { default: SelfIterationTrigger } = await loadTrigger()
    const { container } = render(
      <>
        <PanelStub />
        <SelfIterationTrigger panelOpen full={false} panelPos={null} dev={false} prod={true} />
      </>
    )
    // 器械自检：面板锚点在场
    expect(document.querySelectorAll('[data-blackbox="panel"]').length).toBeGreaterThan(0)
    const btn = await waitFor(() => {
      const el = container.querySelector('[data-eureka="self-iteration-hidden-button"]') as HTMLElement
      expect(el, 'prod 形态下藏钮应挂载').not.toBeNull()
      return el
    })
    fireEvent.click(btn)
    const ignite = await waitFor(() => {
      const el = document.querySelector('[data-eureka="self-iteration-ignite"]') as HTMLElement
      expect(el, '确认弹层应出现').not.toBeNull()
      return el
    })
    expect(document.querySelector('[data-eureka="self-iteration-confirm"]')).not.toBeNull()
    fireEvent.click(ignite)
    await waitFor(() => {
      expect(apiMock.eurekaInstance.spawnInstance).toHaveBeenCalledTimes(1)
      expect(apiMock.eurekaInstance.spawnInstance).toHaveBeenCalledWith(
        'self-iteration',
        expect.objectContaining({ schemaVersion: 1 })
      )
    })
    await waitFor(() => {
      expect(apiMock.eurekaInstance.awaitReady).toHaveBeenCalledWith('self-iteration-20000')
    })
    await waitFor(() => {
      expect(toastMock.success).toHaveBeenCalledTimes(1)
    })
  })

  it('GREEN（prod 反事实）：dev=false prod=false / dev=false(prod 缺省) / prod=true panelOpen=false → 藏钮零渲染', async () => {
    const { default: SelfIterationTrigger } = await loadTrigger()
    // dev=false prod=false
    const { container: c1 } = render(
      <>
        <PanelStub />
        <SelfIterationTrigger panelOpen full={false} panelPos={null} dev={false} prod={false} />
      </>
    )
    expect(c1.querySelector('[data-eureka="self-iteration-hidden-button"]')).toBeNull()
    cleanup()
    // dev=false（prod 缺省；测试环境 PROD=false）——既有打包形态门控保持
    const { container: c2 } = render(
      <>
        <PanelStub />
        <SelfIterationTrigger panelOpen full={false} panelPos={null} dev={false} />
      </>
    )
    expect(c2.querySelector('[data-eureka="self-iteration-hidden-button"]')).toBeNull()
    cleanup()
    // prod=true 但 panelOpen=false → 零渲染
    const { container: c3 } = render(
      <>
        <PanelStub />
        <SelfIterationTrigger panelOpen={false} full={false} panelPos={null} dev={false} prod={true} />
      </>
    )
    expect(c3.querySelector('[data-eureka="self-iteration-hidden-button"]')).toBeNull()
    expect(document.querySelector('[data-eureka="self-iteration-hidden-button"]')).toBeNull()
  })

  // R3（2026-10-06，人类活测返工）：梗 tooltip 被面板遮挡修复的视觉级回归钉
  // （变更档 20261006_模块8_自迭代按钮遮挡修复.md；RED 实证 = antd 默认 z1070 < 面板 z1200，
  //  elementFromPoint(tooltip 中心) 顶层命中面板内容——DOM 在场≠视觉可见的假绿补钉）。
  // 面板 stub 带 zIndex 1200 镜像 BlackboxPanel.tsx:232 真实层级 ⇒ 本用例自带 mini z-fight。
  it('R3 GREEN：hover → tooltip computed z > 面板 1200 且 elementFromPoint(tooltip 中心) 命中 tooltip 自身（视觉级）', async () => {
    const { default: SelfIterationTrigger } = await loadTrigger()
    // 窄视口适配（browser iframe 实测 414×896，见 r3 ta_green_post_fix2.txt 诊断）：
    // 几何须整体落在视口内，否则 rc-trigger 将 popup 排到界外、点位断言失真。
    // right=20+200=220 / bottom=120+150=270 ⇒ 钮 (198,248)，tooltip 顶弹于视口内。
    const PanelStubZ = () => (
      <div
        data-blackbox="panel"
        style={{ position: 'fixed', left: 20, top: 120, width: 200, height: 150, zIndex: 1200 }}
      />
    )
    const { container } = render(
      <>
        <PanelStubZ />
        <SelfIterationTrigger panelOpen full={false} panelPos={null} />
      </>
    )
    // 器械自检：面板锚点 + 藏钮在场（观测对象存在，断言才有意义）
    expect(document.querySelectorAll('[data-blackbox="panel"]').length).toBeGreaterThan(0)
    const btn = await waitFor(() => {
      const el = container.querySelector('[data-eureka="self-iteration-hidden-button"]') as HTMLElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.mouseEnter(btn)
    // 等对齐落定：rc-trigger 对齐前 popup 在界外占位（实测 (-4140,-8960)=-10×viewport），
    // 须等矩形进入视口后才可做点位断言。
    const tipRoot = await waitFor(() => {
      const t = document.querySelector('[data-eureka="self-iteration-tooltip"]') as HTMLElement
      expect(t, 'tooltip 应挂载（portal 到 body）').not.toBeNull()
      const root = t.closest('.ant-tooltip') as HTMLElement
      expect(root).not.toBeNull()
      const r = root.getBoundingClientRect()
      expect(r.width).toBeGreaterThan(0)
      expect(r.x).toBeGreaterThanOrEqual(0)
      expect(r.y).toBeGreaterThanOrEqual(0)
      expect(r.x + r.width).toBeLessThanOrEqual(window.innerWidth)
      expect(r.y + r.height).toBeLessThanOrEqual(window.innerHeight)
      return root
    })
    // 判据①（z 序契约）：tooltip z 必须压过 面板1200/藏钮1201（修前 1070 → RED）
    const z = Number.parseInt(getComputedStyle(tipRoot).zIndex, 10)
    expect(z).toBeGreaterThan(1201)
    // 判据②（视觉级）：tooltip 中心顶层命中 ∈ tooltip（修前面板 1200 压 1070 → 命中 PanelStubZ → RED）
    const r = tipRoot.getBoundingClientRect()
    expect(r.width).toBeGreaterThan(0)
    const px = r.x + r.width / 2
    const py = r.y + r.height / 2
    const stackAtPoint = document.elementsFromPoint(px, py)
    const hit = document.elementFromPoint(px, py)
    expect(
      hit,
      `tooltip 中心应命中 tooltip 自身（浮于面板之上）——诊断: viewport=${window.innerWidth}x${window.innerHeight}` +
        ` point=(${Math.round(px)},${Math.round(py)}) tipRect=(${Math.round(r.x)},${Math.round(r.y)},${Math.round(r.width)},${Math.round(r.height)})` +
        ` stack=[${stackAtPoint
          .slice(0, 4)
          .map(
            (e) =>
              `${e.tagName}${typeof e.className === 'string' && e.className ? '.' + e.className.split(/\s+/)[0] : ''}`
          )
          .join(' > ')}]`
    ).not.toBeNull()
    expect(tipRoot === hit || tipRoot.contains(hit)).toBe(true)
  })

  // R8-2a（2026-10-07，人类活测「红按钮没有正确呈现自迭代隔离实例」返工）：
  // 跨组件 latch——他组件 spawn 进行中时点火钮 disabled（不开第二流程；R9-4 起 hint 文案
  // 随极简移除，disabled 守卫保留）；消融反向：latch 释放后恢复可点（证明不是整钮坏）。
  it('R8-2a：跨组件 latch——外部 spawn 进行中 → 点火钮 disabled（R9-4：无 hint 文案）；释放后恢复', async () => {
    const { spawnLatch } = await import('../eurekaSpawnLatch')
    const { default: SelfIterationTrigger } = await loadTrigger()
    const { container } = render(
      <>
        <PanelStub />
        <SelfIterationTrigger panelOpen full={false} panelPos={null} />
      </>
    )
    const btn = await waitFor(() => {
      const el = container.querySelector('[data-eureka="self-iteration-hidden-button"]') as HTMLElement
      expect(el).not.toBeNull()
      return el
    })
    // 打开确认弹层（latch 前）
    fireEvent.click(btn)
    await waitFor(() => {
      expect(document.querySelector('[data-eureka="self-iteration-confirm"]')).not.toBeNull()
    })
    // 模拟他组件（多开按钮）spawn 进行中
    spawnLatch.begin('dev-100')
    await waitFor(() => {
      const ignite = document.querySelector('[data-eureka="self-iteration-ignite"]') as HTMLButtonElement
      expect(ignite, '点火钮应在场').not.toBeNull()
      expect(ignite.disabled, 'latch 期点火钮应 disabled（跨组件守卫）').toBe(true)
    })
    expect(
      document.querySelector('[data-eureka="self-iteration-latch-hint"]'),
      'R9-4 后 latch hint 文案不应呈现（极简；disabled 守卫保留）'
    ).toBeNull()
    // 消融反向：释放 → 点火钮恢复可点
    spawnLatch.end()
    await waitFor(() => {
      const ignite = document.querySelector('[data-eureka="self-iteration-ignite"]') as HTMLButtonElement
      expect(ignite.disabled).toBe(false)
    })
    expect(document.querySelector('[data-eureka="self-iteration-latch-hint"]')).toBeNull()
  })
})

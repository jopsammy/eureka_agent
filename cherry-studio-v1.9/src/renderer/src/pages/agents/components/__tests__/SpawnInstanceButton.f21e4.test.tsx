/**
 * F21 E4 —— 多开产品内入口按钮（渲染层）测试（通道 A · browser mode 真实 Chromium）。
 *
 * 变更文档：.trae/documents/20261005_模块0_E4多开产品内入口.md（模块0-20261005-F21E4）。
 *
 * 红先证形态：
 * - 实现前 RED 跑：GREEN 用例经动态 import 加载组件 → 模块缺席必败（证据 impl/red_ui.txt）；
 * - 判别格（区分力，永久在档）：无按钮 stub 变体（改前顶栏右区形态）→ 按钮选择器零命中，
 *   证明「按钮在场」判据非恒真（E1 薄封装 MarkdownPreview.f21e1 同款范式）。
 *
 * mock 纪律（AGENTS.md §4.8）：零 vi.mock 组件链——被测组件自包含（antd Popover/Button +
 * NavbarIcon + lucide 真渲染）；仅 stub window.api（eurekaInstance 三方法）与 window.toast
 * （vi.stubGlobal；browser 模式无 preload，window.api 天然缺席）。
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
    // R8-1b（2026-10-07）：就绪判定通道（三段式 toast 消费面）
    awaitReady: vi.fn()
  }
}))
const toastMock = vi.hoisted(() => ({ success: vi.fn(), error: vi.fn(), info: vi.fn(), warning: vi.fn() }))

vi.stubGlobal('api', apiMock)
vi.stubGlobal('toast', toastMock)
// R4-B 连带（2026-10-06）：确认时默认勾选携带配置 seed——组件经 window.store（store/index.ts
// 启动即挂的全局）取点击时点快照；browser 模式无 store，注入最小态（seed 内容断言归 R4B 套件）。
vi.stubGlobal('store', {
  getState: () => ({ llm: { providers: [{ id: 'stub-provider' }] } })
})

const INFO = {
  instanceTag: 'dev-default',
  mode: 'dev' as const,
  spectrumOffset: 0,
  pid: 1234,
  ports: { vite: 5173, kernel: 4096, bridge: 8770 }
}
const PREVIEW = {
  mode: 'regular' as const,
  offset: 100,
  instanceTag: 'dev-100',
  ports: { vite: 5273, cdp: 9433, api: 23433, kernel: 4096, bridge: 8770, bridgeShared: true as const },
  logFile: 'D:/eureka_agent/test_reports/start_dev_dev-100.log',
  pythonCmd: 'python',
  // R8-1c：当前运行实例数（资源护栏提示面）
  runningInstances: 2
}

const READY_RESULT = {
  status: 'ready',
  instanceTag: 'dev-100',
  readyPorts: { vite: 5273, api: 23433 },
  error: null,
  logFile: 'D:/eureka_agent/test_reports/start_dev_dev-100.log',
  waitedMs: 100
}

const loadButton = (): Promise<{ default: React.ComponentType<{ dev?: boolean; prod?: boolean }> }> =>
  import('../SpawnInstanceButton')

/** 面板锚点 stub（SelfIterationTrigger 跨组件 latch 用例用；同 f21e5 几何）。 */
const PanelStub = () => (
  <div data-blackbox="panel" style={{ position: 'fixed', left: 100, top: 50, width: 400, height: 300 }} />
)

/** 改前顶栏右区 stub（无多开按钮）——判别格的「缺席」变体。 */
const PreChangeNavbarRightStub = () => (
  <div data-eureka="navbar-right-stub">
    <span>update</span>
    <span>search</span>
  </div>
)

beforeEach(async () => {
  apiMock.eurekaInstance.getInfo.mockReset().mockResolvedValue(INFO)
  apiMock.eurekaInstance.previewSpawn.mockReset().mockResolvedValue({ success: true, data: PREVIEW })
  apiMock.eurekaInstance.spawnInstance.mockReset().mockResolvedValue({
    success: true,
    data: { ...PREVIEW, pid: 5678 }
  })
  apiMock.eurekaInstance.awaitReady.mockReset().mockResolvedValue({ success: true, data: READY_RESULT })
  toastMock.success.mockClear()
  toastMock.error.mockClear()
  toastMock.info.mockClear()
  toastMock.warning.mockClear()
  // R8-1a：跨组件 latch 为模块级状态——逐用例复位（best-effort：RED 期模块缺席不炸套件）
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

describe('F21-E4 多开按钮（browser mode）', () => {
  it('判别格：改前 stub 变体 → 按钮选择器零命中（「按钮在场」判据区分力）', () => {
    const { container } = render(<PreChangeNavbarRightStub />)
    // 器械自检：stub 自身锚点在场（否则零命中无意义）
    expect(container.querySelectorAll('[data-eureka="navbar-right-stub"]').length).toBeGreaterThan(0)
    expect(document.querySelector('[data-eureka="spawn-instance-button"]')).toBeNull()
  })

  it('GREEN：dev 形态渲染按钮；点击 → 二次确认弹层（当前实例 tag + 将占用端口谱预览）', async () => {
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton />)
    const btn = container.querySelector('[data-eureka="spawn-instance-button"]') as HTMLElement
    // 器械自检：按钮锚点在场
    expect(btn).not.toBeNull()

    fireEvent.click(btn)
    await waitFor(() => {
      const layer = document.querySelector('[data-eureka="spawn-confirm"]')
      expect(layer, '确认弹层应挂载（portal 到 body）').not.toBeNull()
    })
    // 显式态：当前实例 tag
    expect(document.querySelector('[data-eureka="spawn-current-tag"]')?.textContent).toContain('dev-default')
    // 预览：将拉起 tag + 四口端口谱
    const preview = document.querySelector('[data-eureka="spawn-preview"]')?.textContent ?? ''
    expect(preview).toContain('dev-100')
    expect(preview).toContain(String(PREVIEW.ports.vite))
    expect(preview).toContain(String(PREVIEW.ports.api))
    expect(preview).toContain(String(PREVIEW.ports.kernel))
    expect(preview, '桥共享提示（不随 offset 偏移）').toMatch(/8770|共享/)
  })

  it('GREEN（R8 契约更新）：确认 → spawnInstance → 启动中 info → awaitReady 就绪 → success（已就绪 tag）；弹层关闭', async () => {
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton />)
    fireEvent.click(container.querySelector('[data-eureka="spawn-instance-button"]')!)
    const ok = await waitFor(() => {
      const el = document.querySelector('[data-eureka="spawn-confirm-ok"]') as HTMLButtonElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.click(ok)
    await waitFor(() => {
      // R4-B 连带更新（2026-10-06）：spawn IPC 契约向后兼容扩展 +可选 seed（默认勾 ⇒ seed 在场）
      expect(apiMock.eurekaInstance.spawnInstance).toHaveBeenCalledWith(
        'regular',
        expect.objectContaining({ schemaVersion: 1 })
      )
    })
    // R8-1b：三段式——先「启动中」info（不得在未就绪时报已拉起），awaitReady 就绪后 success
    await waitFor(() => {
      expect(apiMock.eurekaInstance.awaitReady).toHaveBeenCalledWith('dev-100')
    })
    await waitFor(() => {
      expect(toastMock.info).toHaveBeenCalled()
      expect(toastMock.success).toHaveBeenCalledTimes(1)
      const arg = toastMock.success.mock.calls[0][0] as { title?: string }
      expect(arg.title).toContain('已就绪')
      expect(arg.title).toContain('dev-100')
    })
    await waitFor(() => {
      expect(document.querySelector('[data-eureka="spawn-confirm"]')).toBeNull()
    })
  })

  it('GREEN（失败不静默）：spawn 信封失败 → error toast 含原因；弹层保留（可重试/查看）', async () => {
    apiMock.eurekaInstance.spawnInstance.mockResolvedValue({
      success: false,
      error: 'EUREKA_SPAWN_NO_FREE_OFFSET：候选四口全占'
    })
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton />)
    fireEvent.click(container.querySelector('[data-eureka="spawn-instance-button"]')!)
    const ok = await waitFor(() => {
      const el = document.querySelector('[data-eureka="spawn-confirm-ok"]') as HTMLButtonElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.click(ok)
    await waitFor(() => {
      expect(toastMock.error).toHaveBeenCalledTimes(1)
      expect(toastMock.error.mock.calls[0][0]).toContain('EUREKA_SPAWN_NO_FREE_OFFSET')
    })
    expect(document.querySelector('[data-eureka="spawn-confirm"]'), '失败后弹层保留').not.toBeNull()
  })

  it('GREEN（预览失败显式）：previewSpawn 失败 → 弹层呈错误态，确认钮禁用（不盲发 spawn）', async () => {
    apiMock.eurekaInstance.previewSpawn.mockResolvedValue({
      success: false,
      error: 'netstat 不可用'
    })
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton />)
    fireEvent.click(container.querySelector('[data-eureka="spawn-instance-button"]')!)
    await waitFor(() => {
      expect(document.querySelector('[data-eureka="spawn-preview-error"]')).not.toBeNull()
    })
    const ok = document.querySelector('[data-eureka="spawn-confirm-ok"]') as HTMLButtonElement
    expect(ok.disabled).toBe(true)
    expect(apiMock.eurekaInstance.spawnInstance).not.toHaveBeenCalled()
  })

  it('GREEN（E4 zIndex 同族修复）：Popover 弹层 zIndex=1250（z 序链 1000<panel 1200<钮 1201<popover 1250<modal 1300）', async () => {
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton />)
    fireEvent.click(container.querySelector('[data-eureka="spawn-instance-button"]')!)
    const layer = await waitFor(() => {
      const el = document.querySelector('.ant-popover') as HTMLElement
      expect(el, 'Popover 弹层应挂载（portal 到 body）').not.toBeNull()
      return el
    })
    // 器械自检：弹层锚点已命中（waitFor 保证非 null）；z 序断言——
    // R3 同族缺陷形态：antd 缺省 z=1070 < blackbox 面板 1200 ⇒ 弹层被面板整体压住
    //（SelfIterationTrigger tooltip 同病已修，见 20261006_模块8_自迭代按钮遮挡修复.md）。
    const z = Number(layer.style.zIndex || getComputedStyle(layer).zIndex)
    expect(z).toBe(1250)
  })

  it('GREEN（dev-only 门控）：dev=false（打包形态门控值）→ 组件零渲染', async () => {
    // import.meta.env 在 browser 模式为逐模块快照（跨模块运行时改写不可达；vi.stubEnv 无 process 器械性炸）
    // ⇒ 门控以 prop seam 测试（生产缺省 = import.meta.env.DEV，打包构建下为 false，同分支）
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton dev={false} />)
    expect(container.innerHTML).toBe('')
    expect(document.querySelector('[data-eureka="spawn-instance-button"]')).toBeNull()
  })

  it('GREEN（打包态预览）：preview.packaged → 浅隔离说明（api/共享核/共享桥/日志），dev 文案不回归', async () => {
    const packagedPreview = {
      ...PREVIEW,
      packaged: true,
      ports: { ...PREVIEW.ports, kernel: 23336, bridge: 8770, api: 23433 },
      logFile: 'C:/EurekaCache/instances/dev-100/instance_launch.log'
    }
    apiMock.eurekaInstance.previewSpawn.mockResolvedValue({ success: true, data: packagedPreview })
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton dev={false} prod={true} />)
    fireEvent.click(container.querySelector('[data-eureka="spawn-instance-button"]')!)
    await waitFor(() => {
      expect(document.querySelector('[data-eureka="spawn-preview"]')).not.toBeNull()
    })
    const preview = document.querySelector('[data-eureka="spawn-preview"]')?.textContent ?? ''
    expect(preview).toContain('dev-100')
    expect(preview).toContain('浅隔离')
    expect(preview).toContain('api 23433')
    expect(preview).toContain('共享核 23336')
    expect(preview).toContain('共享桥 8770')
    expect(preview).toContain(packagedPreview.logFile)
    expect(preview).not.toContain('vite ')
  })

  it('GREEN（prod 门控）：dev=false prod=true → 渲染按钮；点击打开确认弹层（与 LaunchTuiButton 同语义）', async () => {
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton dev={false} prod={true} />)
    const btn = container.querySelector('[data-eureka="spawn-instance-button"]') as HTMLElement
    // 器械自检：按钮锚点在场（旧实现忽略 prod ⇒ dev=false 走 !dev 返回 null，此处必败）
    expect(btn, 'prod=true 应渲染多开按钮').not.toBeNull()
    fireEvent.click(btn)
    await waitFor(() => {
      expect(document.querySelector('[data-eureka="spawn-confirm"]'), '确认弹层应挂载（portal 到 body）').not.toBeNull()
    })
    expect(document.querySelector('[data-eureka="spawn-current-tag"]')?.textContent).toContain('dev-default')
  })

  it('判别格（消融反事实）：dev=false prod=false → 零渲染（区分「仅 dev」与「dev||prod」）', async () => {
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton dev={false} prod={false} />)
    expect(container.innerHTML).toBe('')
    expect(document.querySelector('[data-eureka="spawn-instance-button"]')).toBeNull()
  })

  it('GREEN（dev 保留）：dev=true prod=false → 仍渲染按钮（dev seam 不回归）', async () => {
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton dev={true} prod={false} />)
    expect(container.querySelector('[data-eureka="spawn-instance-button"]')).not.toBeNull()
  })
})

// ---- R8（2026-10-07）：体验层修复批新增用例 ---------------------------------------------------

describe('F21-R8 多开体验层（browser mode）', () => {
  it('R8-1b（不撒谎）：awaitReady=timeout → error toast 含日志路径；success 零调用', async () => {
    apiMock.eurekaInstance.awaitReady.mockResolvedValue({
      success: true,
      data: { status: 'timeout', instanceTag: 'dev-100', readyPorts: null, error: '等待就绪超时（180s）', waitedMs: 180_000 }
    })
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton />)
    fireEvent.click(container.querySelector('[data-eureka="spawn-instance-button"]')!)
    const ok = await waitFor(() => {
      const el = document.querySelector('[data-eureka="spawn-confirm-ok"]') as HTMLButtonElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.click(ok)
    await waitFor(() => {
      expect(toastMock.error).toHaveBeenCalledTimes(1)
    })
    const arg = toastMock.error.mock.calls[0][0] as { title?: string; description?: string }
    expect(arg.title).toContain('启动失败')
    expect(arg.description).toContain('start_dev_dev-100.log')
    expect(toastMock.success).not.toHaveBeenCalled()
  })

  it('R8-1c：preview.runningInstances 渲染 + ≥3 克制警告（不阻断）', async () => {
    apiMock.eurekaInstance.previewSpawn.mockResolvedValue({ success: true, data: { ...PREVIEW, runningInstances: 3 } })
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton />)
    fireEvent.click(container.querySelector('[data-eureka="spawn-instance-button"]')!)
    await waitFor(() => {
      expect(document.querySelector('[data-eureka="spawn-instance-count"]')).not.toBeNull()
    })
    expect(document.querySelector('[data-eureka="spawn-instance-count"]')!.textContent).toContain('3')
    expect(document.querySelector('[data-eureka="spawn-resource-warning"]')).not.toBeNull()
    // 不阻断：确认钮仍可用
    const ok = document.querySelector('[data-eureka="spawn-confirm-ok"]') as HTMLButtonElement
    expect(ok.disabled).toBe(false)
  })

  it('R8-1a：跨组件 latch——spawn 进行中（awaitReady 挂起）→ 自迭代藏钮被拒；就绪后恢复（消融反向）', async () => {
    let resolveReady: ((v: unknown) => void) | null = null
    apiMock.eurekaInstance.awaitReady.mockImplementation(
      () =>
        new Promise((r) => {
          resolveReady = r
        })
    )
    const { default: SpawnInstanceButton } = await loadButton()
    const { default: SelfIterationTrigger } = await import('../SelfIterationTrigger')
    const { container } = render(
      <>
        <PanelStub />
        <SpawnInstanceButton />
        <SelfIterationTrigger panelOpen full={false} panelPos={null} />
      </>
    )
    // 主线程 spawn dev-100
    fireEvent.click(container.querySelector('[data-eureka="spawn-instance-button"]')!)
    const ok = await waitFor(() => {
      const el = document.querySelector('[data-eureka="spawn-confirm-ok"]') as HTMLButtonElement
      expect(el).not.toBeNull()
      return el
    })
    fireEvent.click(ok)
    await waitFor(() => {
      expect(apiMock.eurekaInstance.awaitReady).toHaveBeenCalled()
    })
    // 藏钮在场（器械自检）
    const hidden = await waitFor(() => {
      const el = container.querySelector('[data-eureka="self-iteration-hidden-button"]') as HTMLElement
      expect(el, '自迭代藏钮应挂载').not.toBeNull()
      return el
    })
    // latch 激活期：点击被拒 → info 提示 + 确认弹层不出现
    const infoBefore = toastMock.info.mock.calls.length
    fireEvent.click(hidden)
    await waitFor(() => {
      expect(toastMock.info.mock.calls.length).toBeGreaterThan(infoBefore)
    })
    expect(document.querySelector('[data-eureka="self-iteration-confirm"]')).toBeNull()
    // 消融反向：awaitReady 就绪 → latch 释放 → 藏钮恢复（点击开确认弹层）
    resolveReady!({
      success: true,
      data: { status: 'ready', instanceTag: 'dev-100', readyPorts: { vite: 5273, api: 23433 }, error: null, waitedMs: 100 }
    })
    await waitFor(() => {
      expect(toastMock.success).toHaveBeenCalled()
    })
    fireEvent.click(hidden)
    await waitFor(() => {
      expect(document.querySelector('[data-eureka="self-iteration-confirm"]')).not.toBeNull()
    })
  })
})

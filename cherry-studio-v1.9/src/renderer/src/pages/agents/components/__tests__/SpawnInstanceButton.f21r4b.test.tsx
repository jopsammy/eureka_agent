/**
 * F21 R4-B —— 多开确认弹层「携带配置」勾选框（渲染层组件）测试（通道 A · browser mode 真实 Chromium）。
 *
 * 变更文档：.trae/documents/20261006_模块0_多开配置seed迁移.md（模块0-20261006-F21R4B）。
 *
 * 红先证形态：
 * - 实现前 RED 跑：勾选框锚点缺席必败（证据 test_reports/f21/r4/impl/red_ui.txt）；
 * - 判别力（永久在档）：勾/不勾两态 payload 对照——同一按钮同一流程，仅勾选态差异
 *   ⇒ seed 有无（区分力证明，非恒真判据）。
 *
 * mock 纪律（AGENTS.md §4.8）：零 vi.mock 组件链；仅 stub window.api / window.toast /
 * window.store（vi.stubGlobal——组件经 store/index.ts 启动即挂的全局取点击时点快照，
 * 静态引 @renderer/store 会触发 assistants↔AssistantService TDZ 已知环）。
 * 器械自检：断言前锚点命中数 > 0（勾选框/确认钮在场）。
 */
import { cleanup, fireEvent, render, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const apiMock = vi.hoisted(() => ({
  eurekaInstance: {
    getInfo: vi.fn(),
    previewSpawn: vi.fn(),
    spawnInstance: vi.fn()
  }
}))
const toastMock = vi.hoisted(() => ({ success: vi.fn(), error: vi.fn() }))

vi.stubGlobal('api', apiMock)
vi.stubGlobal('toast', toastMock)
// R4-B：组件经 window.store（启动即挂的全局，store/index.ts）取**点击时点**快照——
// 测试注入最小态（providers 形状断言用；内容断言归 ConfigSeedService jsdom 套件）。
// 无需 vi.hoisted：stub 注册于模块求值期，组件在 click 时才读取。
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
  ports: { vite: 5273, cdp: 9433, api: 23433, kernel: 4196, bridge: 8770, bridgeShared: true as const },
  logFile: 'D:/eureka_agent/test_reports/start_dev_dev-100.log',
  pythonCmd: 'python'
}

const loadButton = (): Promise<{ default: React.ComponentType<{ dev?: boolean }> }> =>
  import('../SpawnInstanceButton')

/** 打开弹层并等到确认钮可用（两态共用前置）。 */
const openPanel = async (container: HTMLElement) => {
  fireEvent.click(container.querySelector('[data-eureka="spawn-instance-button"]')!)
  return waitFor(() => {
    const ok = document.querySelector('[data-eureka="spawn-confirm-ok"]') as HTMLButtonElement
    expect(ok, '确认钮应挂载').not.toBeNull()
    expect(ok.disabled).toBe(false)
    return ok
  })
}

beforeEach(() => {
  apiMock.eurekaInstance.getInfo.mockReset().mockResolvedValue(INFO)
  apiMock.eurekaInstance.previewSpawn.mockReset().mockResolvedValue({ success: true, data: PREVIEW })
  apiMock.eurekaInstance.spawnInstance.mockReset().mockResolvedValue({
    success: true,
    data: { ...PREVIEW, pid: 5678 }
  })
  toastMock.success.mockClear()
  toastMock.error.mockClear()
})

afterEach(() => {
  cleanup()
})

describe('F21-R4B 多开弹层「携带配置」勾选框（browser mode）', () => {
  it('GREEN：弹层含勾选框且默认勾选（人类裁决：默认勾）', async () => {
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton />)
    fireEvent.click(container.querySelector('[data-eureka="spawn-instance-button"]')!)
    const box = await waitFor(() => {
      const el = document.querySelector('[data-eureka="spawn-carry-seed"] input[type="checkbox"]') as HTMLInputElement
      expect(el, '勾选框锚点应挂载').not.toBeNull()
      return el
    })
    expect(box.checked, '默认勾选（摩擦最小）').toBe(true)
  })

  it('GREEN（默认勾）：确认 → spawnInstance("regular", seed)——seed 形状 = {schemaVersion:1, llm:{providers 数组}, onboardingCompleted:true}', async () => {
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton />)
    const ok = await openPanel(container)
    fireEvent.click(ok)
    await waitFor(() => {
      expect(apiMock.eurekaInstance.spawnInstance).toHaveBeenCalledTimes(1)
    })
    const args = apiMock.eurekaInstance.spawnInstance.mock.calls[0]
    expect(args[0]).toBe('regular')
    expect(args[1]).toMatchObject({
      schemaVersion: 1,
      onboardingCompleted: true,
      llm: expect.objectContaining({ providers: expect.any(Array) })
    })
    expect((args[1] as { llm: { providers: unknown[] } }).llm.providers.length).toBeGreaterThan(0)
  })

  it('GREEN（不勾）：取消勾选 → 确认 → spawnInstance("regular", undefined)——不播种=旧行为（两态判别力）', async () => {
    const { default: SpawnInstanceButton } = await loadButton()
    const { container } = render(<SpawnInstanceButton />)
    const ok = await openPanel(container)
    const box = document.querySelector('[data-eureka="spawn-carry-seed"] input[type="checkbox"]') as HTMLInputElement
    // 器械自检：勾选框在场且当前为勾（否则点击无效果）
    expect(box).not.toBeNull()
    expect(box.checked).toBe(true)
    fireEvent.click(box)
    expect(
      (document.querySelector('[data-eureka="spawn-carry-seed"] input[type="checkbox"]') as HTMLInputElement).checked
    ).toBe(false)
    fireEvent.click(ok)
    await waitFor(() => {
      expect(apiMock.eurekaInstance.spawnInstance).toHaveBeenCalledTimes(1)
    })
    expect(apiMock.eurekaInstance.spawnInstance).toHaveBeenCalledWith('regular', undefined)
  })
})

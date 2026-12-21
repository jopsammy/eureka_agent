/**
 * f13-infra-sweep T9-A.3 —— C3 monacoLoader 静默失败 / C6 worker 失败面 对抗测试。
 *
 * 红先证（I8）：本测试先对现码跑出 RED（证据 evidence/T9A/a3_red_monacoLoader.txt），
 * 修复后转 GREEN（a3_green_monacoLoader.txt）。
 *
 * 注入设计（手法库 #5 可控 mock 变体 + #4 可控时钟）：
 * - 探头：loader 单例状态机（status/error/workerDegraded/attempts）+ 返回 Promise 身份；
 * - 触发：vi.doMock 逐测试显式注册——fail 形态使动态 import('monaco-editor/...') reject。
 *   纪律备注：vitest 对「mock 工厂成功结果」跨 vi.resetModules() 缓存（本任务实证——
 *   先用顶层 vi.mock + 布尔开关时，一次成功导入后开关失效、后续注入不再 reject），
 *   故失败/成功形态必须以 doMock + resetModules 逐测试重注册，不可用开关复用；
 * - workerCtorThrows 开关仍用顶层 mock（构造期读开关，不受缓存影响）——模拟
 *   blob: worker 被 CSP 拦截；
 * - 窗口化断言：失败冷却窗 = MONACO_RETRY_COOLDOWN_MS（窗内不重复 import 防抖；
 *   越过窗口必须重新加载）。窗口常量标定依据见 monacoLoader.ts 常量注释。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const flags = vi.hoisted(() => ({ workerCtorThrows: false }))

const MONACO_SPEC = 'monaco-editor/editor/editor.api.js'

function mockMonacoFailure(message = '[TEST_INJECT] monaco chunk load failed'): void {
  vi.doMock(MONACO_SPEC, () => {
    throw new Error(message)
  })
}

/** import-fetch 类失败注入（Chromium 'Failed to fetch dynamically imported module' 同型）。 */
function mockMonacoFetchFailure(): void {
  mockMonacoFailure(
    '[TEST_INJECT] TypeError: Failed to fetch dynamically imported module: http://localhost/@fs/x/monaco-editor_editor_editor__api__js.js?v=deadbeef'
  )
}

function mockMonacoSuccess(): void {
  vi.doMock(MONACO_SPEC, () => ({
    editor: {
      create: () => ({}),
      createModel: () => ({ dispose() {} }),
      setTheme: () => {}
    },
    KeyMod: { CtrlCmd: 0 },
    KeyCode: { KeyS: 0 },
    Range: class {}
  }))
}

vi.mock('../monacoEditorWorker?worker&inline', () => ({
  default: class FakeWorker {
    constructor() {
      if (flags.workerCtorThrows) throw new Error('[TEST_INJECT] blob worker blocked')
    }
  }
}))

interface LoaderStateView {
  status: string
  error: string | null
  workerDegraded: boolean
  attempts: number
}

type LoaderModule = typeof import('../monacoLoader') & {
  getMonacoLoadState?: () => LoaderStateView
  subscribeMonacoLoadState?: (listener: (state: LoaderStateView) => void) => () => void
  retryMonacoLoad?: () => Promise<unknown>
  MONACO_RETRY_COOLDOWN_MS?: number
  /** T9-A.8 梯度自愈新增导出（改前缺省 = RED）。 */
  MONACO_L1_RETRY_DELAYS_MS?: readonly number[]
  recoverMonacoByReload?: () => void
  __setMonacoReloadHookForTest?: (fn: (() => void) | null) => void
}

async function freshLoader(): Promise<LoaderModule> {
  vi.resetModules()
  return (await import('../monacoLoader')) as LoaderModule
}

/** vitest 对「mock 工厂抛错」会包一层自身提示，原始注入错误沿 cause 链传递——逐层拼平匹配。 */
function errorText(e: unknown): string {
  let text = ''
  let cur: unknown = e
  while (cur) {
    text += ' ' + String(cur instanceof Error ? cur.message : cur)
    cur = (cur as { cause?: unknown })?.cause
  }
  return text
}

/** 捕获 rejection（不断言 message 形状——vitest 包装层不在断言范围内，注入指纹走 errorText）。 */
async function captureRejection(p: Promise<unknown>): Promise<unknown> {
  return p.then(
    () => null,
    (e) => e
  )
}

beforeEach(() => {
  flags.workerCtorThrows = false
  delete (self as { MonacoEnvironment?: unknown }).MonacoEnvironment
  // T9-A.8：梯度自愈的防循环标记落 sessionStorage——逐用例清场防跨用例串扰
  window.sessionStorage.clear()
})

afterEach(() => {
  vi.useRealTimers()
})

describe('C3 monacoLoader 静默失败面', () => {
  it('导出错误面状态访问器与重试入口（可诊断化前提）', async () => {
    const loader = await freshLoader()
    expect(typeof loader.getMonacoLoadState, 'loader 必须导出 getMonacoLoadState（现码缺失 = 失败零 UI 可观测）').toBe('function')
    expect(typeof loader.subscribeMonacoLoadState, 'loader 必须导出 subscribeMonacoLoadState').toBe('function')
    expect(typeof loader.retryMonacoLoad, 'loader 必须导出 retryMonacoLoad（重试入口）').toBe('function')
  })

  it('注入 import 失败后：状态机发布 error + 语义化错误（不得静默）', async () => {
    mockMonacoFailure()
    const loader = await freshLoader()
    expect(typeof loader.getMonacoLoadState, 'loader 缺少状态面导出（C3 实证：静默）').toBe('function')
    const seen: string[] = []
    loader.subscribeMonacoLoadState!((s) => seen.push(s.status))
    const err = await captureRejection(loader.loadMonaco())
    expect(err, '注入失败必须 reject').toBeTruthy()
    expect(errorText(err)).toContain('[TEST_INJECT]')
    const state = loader.getMonacoLoadState!()
    expect(state.status).toBe('error')
    expect(state.error).toContain('[TEST_INJECT]')
    expect(seen).toContain('loading')
    expect(seen).toContain('error')
  })

  it('rejected 不永驻：冷却窗内防抖返回同一 rejected Promise，越过窗口重试可成功（自愈）', async () => {
    mockMonacoFailure()
    const loader = await freshLoader()
    const p1 = loader.loadMonaco()
    const err1 = await captureRejection(p1)
    expect(errorText(err1)).toContain('[TEST_INJECT]')

    // 冷却窗内：防抖——不重新发起 import，返回同一 rejected Promise
    const p2 = loader.loadMonaco()
    const err2 = await captureRejection(p2)
    expect(errorText(err2)).toContain('[TEST_INJECT]')
    expect(p2).toBe(p1)

    // 越过冷却窗（可控时钟推进并保持 fake 时钟直至调用完成——useRealTimers 会
    // 把 Date.now 拉回真实时间，使冷却判定失效）：必须重置缓存并重新加载
    const cooldown = loader.MONACO_RETRY_COOLDOWN_MS ?? 2000
    vi.useFakeTimers()
    vi.setSystemTime(Date.now() + cooldown + 1000)
    mockMonacoSuccess()
    const p3 = loader.loadMonaco()
    expect(p3, '越过冷却窗后必须返回新 Promise 重新加载（现码 rejected 永驻 = 永不自愈）').not.toBe(p1)
    await expect(p3).resolves.toBeTruthy()
    expect(loader.getMonacoLoadState!().status).toBe('ready')
  })

  it('retryMonacoLoad 旁路冷却窗（显式重试入口）', async () => {
    mockMonacoFailure()
    const loader = await freshLoader()
    expect(typeof loader.retryMonacoLoad, '缺少 retryMonacoLoad 导出').toBe('function')
    const err = await captureRejection(loader.loadMonaco())
    expect(errorText(err)).toContain('[TEST_INJECT]')
    mockMonacoSuccess()
    await expect(loader.retryMonacoLoad!()).resolves.toBeTruthy()
    expect(loader.getMonacoLoadState!().status).toBe('ready')
    expect(loader.getMonacoLoadState!().error).toBeNull()
  })
})

describe('C6 worker 失败面', () => {
  it('worker 构造失败 → 降级标记 workerDegraded + 加载不失败（无 worker 模式，禁止静默）', async () => {
    flags.workerCtorThrows = true
    mockMonacoSuccess()
    const loader = await freshLoader()
    expect(typeof loader.getMonacoLoadState, 'loader 缺少状态面导出（C6 降级不可观测）').toBe('function')
    const monaco = await loader.loadMonaco()
    expect(monaco).toBeTruthy()
    const env = (self as { MonacoEnvironment?: { getWorker: () => unknown } }).MonacoEnvironment
    expect(env).toBeTruthy()
    expect(() => env!.getWorker()).toThrow('[TEST_INJECT]')
    const state = loader.getMonacoLoadState!()
    expect(state.status).toBe('ready')
    expect(state.workerDegraded, 'worker 构造失败必须落到状态面（workerDegraded=true）').toBe(true)
  })
})

/**
 * T9-A.8 梯度自愈（人类裁决 2026-09-26：自愈必须自动，手工重试只是最后一级；
 * 梯度/智能/条件级设计）。
 *
 * 注入设计（手法库 #5 服务接缝契约 mock + #4 可控时钟）：
 * - 探头：loader 状态机 attempts/error、reload hook 计数器、sessionStorage 防循环
 *   标记生命周期、console 锚行（[IDE_PANEL_MONACO_RECOVERY] L1/L2/L3）；
 * - 触发：vi.doMock 逐测试注册两类失败（import-fetch 类 = Chromium
 *   'Failed to fetch dynamically imported module' 同型；非 fetch 类 = 瞬态初始化异常
 *   同型），可控时钟推进退避窗；
 * - 窗口常量标定：L1 退避序列 = loader 导出 MONACO_L1_RETRY_DELAYS_MS（标定依据
 *   见 monacoLoader.ts 常量注释：dev chunk 百毫秒级底噪 ×10/×30 安全系数）；
 *   断言按导出值推进时钟，不拍脑袋硬编码。
 * - reload hook：__setMonacoReloadHookForTest 注入计数桩（jsdom 无真实导航，
 *   梯度动作以 hook 调用次数 + 标记生命周期为确定性观测面）。
 */
describe('T9-A.8 monaco 加载失败梯度自愈（L1 同文档退避 → L2 整页 reload → L3 诊断错误面）', () => {
  function installReloadProbe(loader: LoaderModule): { count: () => number } {
    let n = 0
    expect(
      typeof loader.__setMonacoReloadHookForTest,
      'loader 必须导出 __setMonacoReloadHookForTest（梯度自愈 L2 的可测试注入点；缺省 = 无梯度）'
    ).toBe('function')
    loader.__setMonacoReloadHookForTest!(() => {
      n += 1
    })
    return { count: () => n }
  }

  function recoveryFlags(): string[] {
    const keys: string[] = []
    for (let i = 0; i < window.sessionStorage.length; i++) {
      const k = window.sessionStorage.key(i)
      if (k && k.startsWith('ide-panel-monaco-recovery:')) keys.push(k)
    }
    return keys
  }

  it('import-fetch 类失败：跳过 L1 直接 L2 自动 reload 恰好一次（平台约束：同文档重试无效）', async () => {
    mockMonacoFetchFailure()
    const loader = await freshLoader()
    const reload = installReloadProbe(loader)
    const warn = vi.spyOn(console, 'warn').mockImplementation(() => {})

    const err = await captureRejection(loader.loadMonaco())
    expect(errorText(err)).toContain('[TEST_INJECT]')
    // L2 立即触发（不等退避窗）：reload 恰好一次 + 防循环标记在场
    expect(reload.count(), 'import-fetch 类失败必须自动整页 reload 一次（L2）').toBe(1)
    expect(recoveryFlags().length, 'L2 必须落 sessionStorage 防循环标记').toBe(1)
    expect(warn.mock.calls.flat().join(' ')).toContain('[IDE_PANEL_MONACO_RECOVERY] L2')

    // 无 L1 浪费窗口：推进全部退避窗后不得有第二次真实加载尝试
    const delays = loader.MONACO_L1_RETRY_DELAYS_MS ?? [1000, 3000]
    vi.useFakeTimers()
    vi.advanceTimersByTime(delays.reduce((a, b) => a + b, 0) + 10000)
    await Promise.resolve()
    expect(loader.getMonacoLoadState!().attempts, 'import-fetch 类不得做同文档 L1 重试').toBe(1)
    expect(reload.count()).toBe(1)
    warn.mockRestore()
  })

  it('非 fetch 类失败：L1 按退避序列自动重试（条件级），耗尽后升级 L2 reload 一次', async () => {
    mockMonacoFailure('[TEST_INJECT] transient init boom')
    const loader = await freshLoader()
    const reload = installReloadProbe(loader)
    const delays = loader.MONACO_L1_RETRY_DELAYS_MS
    expect(delays, 'loader 必须导出 L1 退避序列（带标定依据注释）').toBeTruthy()

    vi.useFakeTimers()
    const err = await captureRejection(loader.loadMonaco())
    expect(errorText(err)).toContain('[TEST_INJECT]')
    // 首次失败不立即 reload（L1 窗口留给瞬态自愈）
    expect(reload.count(), '非 fetch 类失败不得直接跳 L2').toBe(0)
    expect(loader.getMonacoLoadState!().attempts).toBe(1)

    // 推进第一个退避窗 → L1 自动重试第 1 次
    await vi.advanceTimersByTimeAsync(delays![0] + 50)
    expect(loader.getMonacoLoadState!().attempts, 'L1 退避窗到点必须自动重试').toBe(2)
    expect(reload.count()).toBe(0)

    // 推进第二个退避窗 → L1 自动重试第 2 次（序列耗尽）
    await vi.advanceTimersByTimeAsync(delays![1] + 50)
    expect(loader.getMonacoLoadState!().attempts).toBe(3)

    // L1 耗尽 → 升级 L2：自动整页 reload 恰好一次 + 标记在场
    await vi.advanceTimersByTimeAsync(50)
    expect(reload.count(), 'L1 耗尽后必须自动升级 L2 reload 一次').toBe(1)
    expect(recoveryFlags().length).toBe(1)
  })

  it('L3 防循环：标记已在且再次失败 → 不再 reload，错误文案升级为完整诊断', async () => {
    // 第一轮：失败 → L2 置标记 + reload 一次（模拟真实 reload 前的一瞬）
    mockMonacoFetchFailure()
    const loader1 = await freshLoader()
    const reload1 = installReloadProbe(loader1)
    await captureRejection(loader1.loadMonaco())
    expect(reload1.count()).toBe(1)
    expect(recoveryFlags().length).toBe(1)

    // 模拟 reload 后同签名再次失败：模块态重置（新文档）而 sessionStorage 标记保留
    const loader2 = await freshLoader()
    const reload2 = installReloadProbe(loader2)
    const err = await captureRejection(loader2.loadMonaco())
    expect(errorText(err)).toContain('[TEST_INJECT]')
    expect(reload2.count(), '防循环：同签名已 reload 过，不得第二次自动 reload').toBe(0)
    const state = loader2.getMonacoLoadState!()
    expect(state.status).toBe('error')
    // L3 诊断文案：失败类别 + 已自动尝试的梯度 + 建议动作
    expect(state.error, 'L3 错误面必须含梯度诊断（已自动尝试刷新/建议动作）').toMatch(/自动|刷新|reload/i)
  })

  it('reload 后加载成功 → 清防循环标记 + console 锚行留痕「已自动恢复」（不静默）', async () => {
    mockMonacoFetchFailure()
    const loader1 = await freshLoader()
    installReloadProbe(loader1)
    await captureRejection(loader1.loadMonaco())
    expect(recoveryFlags().length).toBe(1)

    mockMonacoSuccess()
    const loader2 = await freshLoader()
    const info = vi.spyOn(console, 'info').mockImplementation(() => {})
    await expect(loader2.loadMonaco()).resolves.toBeTruthy()
    expect(recoveryFlags(), '加载成功必须清除全部自愈标记（下一轮失败重获自愈机会）').toEqual([])
    expect(
      info.mock.calls.flat().join(' '),
      '恢复必须留 console 锚行（禁止静默恢复）'
    ).toContain('[IDE_PANEL_MONACO_RECOVERY]')
    info.mockRestore()
  })

  it('手工重试入口 = reload 级：recoverMonacoByReload 清标记 + 整页 reload（允许再试一轮）', async () => {
    mockMonacoFetchFailure()
    const loader = await freshLoader()
    const reload = installReloadProbe(loader)
    expect(typeof loader.recoverMonacoByReload, 'loader 必须导出 recoverMonacoByReload（L3 手工 reload 级入口）').toBe(
      'function'
    )
    await captureRejection(loader.loadMonaco())
    expect(recoveryFlags().length).toBe(1)
    const before = reload.count()
    loader.recoverMonacoByReload!()
    expect(reload.count(), '手工重试必须升级为整页 reload').toBe(before + 1)
    expect(recoveryFlags(), '手工 reload 必须清标记（允许下一轮自动自愈）').toEqual([])
  })
})

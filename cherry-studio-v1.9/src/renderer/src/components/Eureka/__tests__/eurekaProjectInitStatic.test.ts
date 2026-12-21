/**
 * W6-C（f29 追加波）· 渲染层接线/组件锚点静态断言（通道 A）。
 *
 * 只读源码文本（不渲染组件，避免 jsdom React 19 双实例）；钉死：
 * - MadokaSwitch 接线：hook + 强制按钮 + 对话框 + 演出；force 按钮在 rail/tab 共用位置；
 *   chatbox 模式不弹（dialog/performance 受 enabled 守卫）。
 * - 对话框机判锚 + 标题 + 六对标物 + 三按钮 + 不再提醒。
 * - 演出机判锚 + 相位 + reduced-motion 降级 + portal。
 * - 强制按钮机判锚 + tooltip + force 语义（由父注入）。
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import { describe, expect, it } from 'vitest'

const root = process.cwd()
const read = (p: string): string => readFileSync(join(root, p), 'utf-8')

const SWITCH = 'src/renderer/src/components/Eureka/MadokaSwitch.tsx'
const DIALOG = 'src/renderer/src/components/Eureka/EurekaProjectInitDialog.tsx'
const PERFORMANCE = 'src/renderer/src/components/Eureka/EurekaProjectInitPerformance.tsx'
const FORCE = 'src/renderer/src/components/Eureka/EurekaForceInitButton.tsx'
const PRELOAD = 'src/preload/index.ts'

describe('W6-C · MadokaSwitch 接线', () => {
  const src = read(SWITCH)

  it('引入并调用 useEurekaProjectInit（enabled 门控）', () => {
    expect(src).toContain("from '@renderer/hooks/agents/useEurekaProjectInit'")
    expect(src).toContain('useEurekaProjectInit({ enabled })')
  })

  it('引入并渲染 强制按钮 / 对话框 / 演出', () => {
    expect(src).toContain("from './EurekaForceInitButton'")
    expect(src).toContain("from './EurekaProjectInitDialog'")
    expect(src).toContain("from './EurekaProjectInitPerformance'")
    expect(src).toContain('<EurekaForceInitButton')
    expect(src).toContain('<EurekaProjectInitDialog')
    expect(src).toContain('<EurekaProjectInitPerformance')
  })

  it('force 按钮在 Wrap 内（rail/tab 两变体同一位置）且仅在 eureka 启用时渲染', () => {
    const wrapStart = src.indexOf('<Wrap')
    const wrapEnd = src.indexOf('</Wrap>')
    const forceIndex = src.indexOf('<EurekaForceInitButton')
    expect(wrapStart).toBeGreaterThanOrEqual(0)
    expect(wrapEnd).toBeGreaterThan(forceIndex)
    expect(forceIndex).toBeGreaterThan(wrapStart)
    // force 按钮由 enabled 守卫（表达为 enabled ? (...) : null）
    expect(src).toMatch(/enabled \?[\s\S]*<EurekaForceInitButton[\s\S]*: null/)
  })

  it('对话框/演出仅在 eureka 启用时挂载（chatbox 不弹）', () => {
    const dialogIdx = src.indexOf('<EurekaProjectInitDialog')
    const enabledGuardIdx = src.lastIndexOf('{enabled ? (', dialogIdx)
    expect(enabledGuardIdx).toBeGreaterThanOrEqual(0)
    expect(src).toContain("state === 'initializing'")
    expect(src).toContain('projectInit.forceInit()')
    expect(src).toContain('projectInit.approveInit()')
    expect(src).toContain('projectInit.declineInit(options)')
  })

  it('既有开关/标题纯函数锚点未破坏', () => {
    expect(src).toContain('data-madoka-switch')
    expect(src).toContain('<EurekaToggle')
    expect(src).toContain('resolveSwitchTitleKey(phase, enabled)')
  })

  it('演出接线真实进度（已揭示 steps / 耗时 / 跳过 / error）', () => {
    expect(src).toContain('steps={projectInit.initSteps}')
    expect(src).toContain('initResult={projectInit.initResult}')
    expect(src).toContain('elapsedMs={projectInit.initElapsedMs}')
    expect(src).toContain('skipped={projectInit.initSkipped}')
    expect(src).toContain('error={projectInit.error}')
    expect(src).toContain('onSkip={() => projectInit.skipReveal()}')
  })
})

describe('W6-C · EurekaProjectInitDialog', () => {
  const src = read(DIALOG)

  it('机判锚齐全', () => {
    for (const anchor of [
      'data-eureka-init-dialog',
      'data-eureka-init-approve',
      'data-eureka-init-decline',
      'data-eureka-init-remember',
      'data-eureka-init-root',
      'data-eureka-init-close'
    ]) {
      expect(src).toContain(anchor)
    }
  })

  it('标题/说明/六对标物/三按钮/不再提醒存在', () => {
    expect(src).toContain('初始化 EurekaAgent 系统？')
    expect(src).toContain('不会覆盖既有文件')
    expect(src).toContain('EUREKA_PROJECT_PAIR_KEYS')
    expect(src).toContain('data-eureka-init-pair={key}')
    expect(src).toContain('仅使用 Agent（否）')
    expect(src).toContain('初始化')
    expect(src).toContain('不再提醒')
    // 默认不勾：useState(false)
    expect(src).toMatch(/useState\(false\)/)
  })

  it('portal 到 body + 选择回调（不直接调 IPC）', () => {
    expect(src).toContain("from 'react-dom'")
    expect(src).toContain('createPortal')
    expect(src).toContain('document.body')
    expect(src).toContain('onDecline({ remember })')
    expect(src).not.toContain('window.api.eurekaProject')
  })
})

describe('W6-C · EurekaProjectInitPerformance（2026-12-14 真实进度演出重写）', () => {
  const src = read(PERFORMANCE)

  it('机判锚 + 相位 + 真实步骤行/摘要/跳过锚存在', () => {
    expect(src).toContain('data-eureka-init-performance')
    expect(src).toContain('data-eureka-init-phase={phase}')
    expect(src).toContain('data-eureka-init-root')
    expect(src).toContain('data-eureka-init-pair={item.step}')
    expect(src).toContain('data-eureka-init-step-status={item.outcome}')
    expect(src).toContain('data-eureka-init-step-ms={item.durationMs}')
    expect(src).toContain('data-eureka-init-summary')
    expect(src).toContain('data-eureka-init-skip')
    for (const phase of ['scanning', 'lighting', 'assembling', 'done', 'error']) {
      expect(src).toContain(phase)
    }
    expect(src).toContain('初始化工程仓')
    expect(src).toContain('跳过演出')
    expect(src).toContain('初始化完成')
    expect(src).toContain('初始化失败')
  })

  it('白屏修复：不使用 styled-components keyframes 对象做未标记字符串插值', () => {
    expect(src).not.toMatch(/import\s*\{[^}]*\bkeyframes\b[^}]*\}\s*from\s*'styled-components'/)
    expect(src).not.toMatch(/animation:\s*\$\{/)
    expect(src).not.toContain('${pairPop}')
    expect(src).not.toContain('${badgeRise}')
    expect(src).not.toContain('${shake}')
    // 静态字面动画名 + scoped @keyframes
    expect(src).toContain('@keyframes eureka-init-row-in')
    expect(src).toContain('animation: eureka-init-row-in 200ms')
  })

  it('reduced-motion 降级分支存在', () => {
    expect(src).toContain('usePrefersReducedMotion')
    expect(src).toContain('$reduced')
    expect(src).toContain('prefers-reduced-motion')
  })

  it('纯 CSS（不引入新动画依赖）+ portal', () => {
    expect(src).not.toContain('framer-motion')
    expect(src).toContain('createPortal')
    expect(src).toContain('document.body')
  })

  it('不预铺 pending 行（只渲染传入 steps）', () => {
    expect(src).not.toContain('EUREKA_PROJECT_PAIR_KEYS.map')
    expect(src).toContain('steps ?? []')
  })
})

describe('W6-C · EurekaForceInitButton', () => {
  const src = read(FORCE)

  it('机判锚 + tooltip + 点击调用注入的 force', () => {
    expect(src).toContain('data-eureka-force-init')
    expect(src).toContain('强制初始化工程仓')
    expect(src).toContain('onForceInit')
    expect(src).toContain('onClick={() => onForceInit()}')
  })

  it('使用既有图标库 lucide，不新增依赖', () => {
    expect(src).toContain("from 'lucide-react'")
    expect(src).not.toContain('framer-motion')
  })
})

describe('preload · eurekaProject 面', () => {
  const src = read(PRELOAD)

  it('init options 收窄为 { force?: boolean }（避免 onProgress 函数跨 contextBridge）', () => {
    expect(src).not.toContain('EurekaProjectInitOptions')
    expect(src).toMatch(/init:\s*\(root:\s*string,\s*options\?:\s*\{\s*force\?:\s*boolean\s*\}\)/)
    expect(src).toContain('onInitProgress')
    expect(src).toContain('eureka-project:init-progress')
  })
})

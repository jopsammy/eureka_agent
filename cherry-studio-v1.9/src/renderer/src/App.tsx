import '@renderer/databases'

import { loggerService } from '@logger'
import store, { persistor, useAppSelector } from '@renderer/store'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { Provider } from 'react-redux'
import { PersistGate } from 'redux-persist/integration/react'

import TopViewContainer from './components/TopView'
import AntdProvider from './context/AntdProvider'
import { CodeStyleProvider } from './context/CodeStyleProvider'
import { NotificationProvider } from './context/NotificationProvider'
import StyleSheetManager from './context/StyleSheetManager'
import { ThemeProvider } from './context/ThemeProvider'
// f44 F44-A3：本地降级模型持续横幅（chatbox + eureka 全局可见）
import ModelFallbackBanner from './components/Eureka/ModelFallbackBanner'
// f43 A+：chatbox 右下角预热呼吸灯（与 MadokaSwitch 共享单轮询）
import PrewarmIndicator from './components/Eureka/PrewarmIndicator'
// DK-2 步骤5：u6 awaiting 订阅 App 全局层常驻（publish 帧零页面触点可达）
import { U6AwaitingGlobalMount } from './pages/agents/components/u6/U6AwaitingGlobalMount'
import Router from './Router'

const logger = loggerService.withContext('App.tsx')

// <first-screen-gate>
// f43 P0b 诚实首屏可交互判定（纯函数，供真实探针与红先证共用）。
// §4.2 口径（strict）：2 帧 rAF（已绘制）+ 当前路由聊天壳 + 输入 enabled
//   + 最近静默窗内无 >=50ms longtask + 输入稳定 >=500ms。
// 不再依赖「Agent 页模块重链完成」；非 strict 保留旧壳/导航栏语义（full 默认行为不变）。
export const FIRST_SCREEN_MIN_FRAMES = 2
export const FIRST_SCREEN_MAX_WAIT_MS = 15000
export const FIRST_SCREEN_HOME_GRACE_MS = 3000
export const FIRST_SCREEN_LONG_TASK_MS = 50
export const FIRST_SCREEN_INPUT_SETTLE_MS = 500
export const FIRST_SCREEN_HARD_CAP_MS = 60000

export interface FirstScreenSnapshot {
  frameCount: number
  hasAgentShell: boolean
  hasAgentNavbar: boolean
  hasHomeShell: boolean
  hasInput: boolean
  recentLongTaskMs: number
  inputVisibleMs: number
  elapsedMs: number
  strict: boolean
}

export function evaluateFirstScreenInteractive(s: FirstScreenSnapshot): { ready: boolean; reason: string } {
  const anyShell = s.hasAgentShell || s.hasHomeShell
  if (s.frameCount < FIRST_SCREEN_MIN_FRAMES) {
    if (s.elapsedMs > FIRST_SCREEN_MAX_WAIT_MS) {
      return { ready: false, reason: anyShell ? 'longtask-blocking' : 'max-wait-exceeded' }
    }
    return { ready: false, reason: 'no-paint-yet' }
  }
  if (!s.strict) {
    // legacy（full 默认）：壳/导航栏真实挂载 + 首页 grace
    const agentShell = s.hasAgentShell && s.hasAgentNavbar
    const homeShell = s.hasHomeShell && s.elapsedMs >= FIRST_SCREEN_HOME_GRACE_MS
    if (!agentShell && !homeShell) {
      if (s.elapsedMs > FIRST_SCREEN_MAX_WAIT_MS) return { ready: false, reason: 'max-wait-exceeded' }
      return { ready: false, reason: s.hasAgentShell ? 'navbar-not-mounted' : 'shell-not-mounted' }
    }
    return { ready: true, reason: agentShell ? 'agent-shell-interactive' : 'home-shell-interactive' }
  }
  // strict（§4.2 真实首屏信号）
  if (!anyShell) {
    return { ready: false, reason: s.elapsedMs > FIRST_SCREEN_MAX_WAIT_MS ? 'max-wait-exceeded' : 'shell-not-mounted' }
  }
  if (!s.hasInput) {
    return { ready: false, reason: 'input-not-enabled' }
  }
  if (s.recentLongTaskMs >= FIRST_SCREEN_LONG_TASK_MS) {
    return { ready: false, reason: 'longtask-blocking' }
  }
  if (s.inputVisibleMs < FIRST_SCREEN_INPUT_SETTLE_MS) {
    return { ready: false, reason: 'input-settling' }
  }
  return { ready: true, reason: 'first-screen-interactive' }
}
// </first-screen-gate>

// f43 P0b（2026-12-03）：首屏探针常驻 App（与路由无关）。strict 目标（chatbox）按 §4.2：
// 2 帧 rAF + 当前路由聊天壳 + 输入 enabled + 最近静默窗内无 longtask；命中发 module-top。
// 判定同步发布到 window.__EUREKA_FIRST_SCREEN__，供 start_dev 经 CDP 旁路观测（绕开被阻塞的
// 主进程日志管线）。超上限仍不可交互发 renderer-interactive-blocked（不含 module-top，不假绿）。
function installFirstScreenProbe(): void {
  if (typeof window === 'undefined' || !(window as { electron?: unknown }).electron) return
  const env =
    (window as unknown as { electron?: { process?: { env?: Record<string, string> } } }).electron?.process?.env || {}
  const strict = env.EUREKA_TARGET === 'chatbox' || env.EUREKA_FIRST_SCREEN_STRICT === '1'
  const scheduledAt = performance.now()
  let frameCount = 0
  let emitted = false
  let inputSeenAt = 0
  const longTasks: { at: number; dur: number }[] = []
  try {
    new PerformanceObserver((list) => {
      for (const e of list.getEntries()) longTasks.push({ at: e.startTime, dur: e.duration })
    }).observe({ entryTypes: ['longtask'] })
  } catch {
    // longtask observer 不支持：recentLongTaskMs 恒 0（不阻断，best-effort）
  }
  const recentLongTaskMs = (now: number): number => {
    let max = 0
    for (const lt of longTasks) {
      if (now - (lt.at + lt.dur) <= FIRST_SCREEN_INPUT_SETTLE_MS) max = Math.max(max, lt.dur)
    }
    return max
  }
  const hasEnabledInput = (): boolean => {
    for (const root of [document.querySelector('#home-page'), document.querySelector('#agent-page')]) {
      if (!root) continue
      const els = root.querySelectorAll<HTMLElement>('textarea, [contenteditable="true"]')
      for (const el of Array.from(els)) {
        if (el.offsetParent === null) continue
        if (el instanceof HTMLTextAreaElement) {
          if (!el.disabled && !el.readOnly) return true
        } else {
          return true
        }
      }
    }
    return false
  }
  const emit = (tag: string, extra: Record<string, unknown>) => {
    if (emitted) return
    emitted = true
    loggerService
      .withContext('bb-probe')
      .error(`[bb-probe] ${tag} ${JSON.stringify({ marker: 'first-screen-interactive', ...extra })}`)
  }
  const snapshot = (now: number): FirstScreenSnapshot => ({
    frameCount,
    hasAgentShell: !!document.querySelector('#agent-page'),
    hasAgentNavbar: !!document.querySelector('.agent-navbar'),
    hasHomeShell: !!document.querySelector('#home-page'),
    hasInput: hasEnabledInput(),
    recentLongTaskMs: recentLongTaskMs(now),
    inputVisibleMs: inputSeenAt ? now - inputSeenAt : 0,
    elapsedMs: now - scheduledAt,
    strict
  })
  const publish = (verdict: { ready: boolean; reason: string }, snap: FirstScreenSnapshot) => {
    ;(window as unknown as Record<string, unknown>).__EUREKA_FIRST_SCREEN__ = {
      ready: verdict.ready,
      reason: verdict.reason,
      at: performance.now(),
      ...snap
    }
  }
  const step = () => {
    if (emitted) return
    const now = performance.now()
    const snap = snapshot(now)
    if (snap.hasInput && !inputSeenAt) inputSeenAt = now
    const verdict = evaluateFirstScreenInteractive(snap)
    publish(verdict, snap)
    if (verdict.ready) {
      emit('module-top', { stage: 'first-screen-interactive', reason: verdict.reason, ...snap })
      return
    }
    const hasShell = snap.hasAgentShell || snap.hasHomeShell
    // 死壳（无任何聊天壳）15s 快速失败；壳已在但输入/静默窗未满足时继续等到硬上限（不假绿）。
    if (!hasShell && snap.elapsedMs > FIRST_SCREEN_MAX_WAIT_MS) {
      emit('renderer-interactive-blocked', { stage: 'blocked', reason: verdict.reason, ...snap })
      return
    }
    if (snap.elapsedMs > FIRST_SCREEN_HARD_CAP_MS) {
      emit('renderer-interactive-blocked', { stage: 'blocked', reason: verdict.reason, ...snap })
      return
    }
    if (hasShell) {
      requestAnimationFrame(() => {
        frameCount += 1
        step()
      })
    } else {
      setTimeout(step, 30)
    }
  }
  step()
}

installFirstScreenProbe()

/**
 * f30 B6 D5b（U6 门控）：chatbox 态（Madoka OFF）不挂 u6 awaiting 全局订阅——「Madoka 不发生」。
 * data-u6-global-mount 为通道 B 机判锚（组件本体渲染 null，无 DOM 痕迹）。
 */
const U6Gate = () => {
  const madokaEnabled = useAppSelector((state) => state.settings.madokaEnabled)
  return (
    <>
      <span data-u6-global-mount={madokaEnabled ? 'on' : 'off'} style={{ display: 'none' }} />
      {madokaEnabled ? <U6AwaitingGlobalMount /> : null}
    </>
  )
}

// 创建 React Query 客户端
const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 5 * 60 * 1000, // 5 minutes
      refetchOnWindowFocus: false
    }
  }
})

// f44 F44-A3（2026-12-04）：top 布局下药丸改由 TabsBar 行内居中承载（见 TabContainer）；
// 仅非 top 布局保留浮动版，避免 top 模式重复渲染。必须置于 Provider 内才能用 useAppSelector。
const FloatingModelFallbackBanner = () => {
  const navbarPosition = useAppSelector((state) => state.settings.navbarPosition)
  if (navbarPosition === 'top') return null
  return <ModelFallbackBanner placement="floating" />
}

function App(): React.ReactElement {
  logger.info('App initialized')

  return (
    <Provider store={store}>
      <QueryClientProvider client={queryClient}>
        <StyleSheetManager>
          <ThemeProvider>
            <AntdProvider>
              <NotificationProvider>
                <CodeStyleProvider>
                  <PersistGate loading={null} persistor={persistor}>
                    <U6Gate />
                    <FloatingModelFallbackBanner />
                    <PrewarmIndicator />
                    <TopViewContainer>
                      <Router />
                    </TopViewContainer>
                  </PersistGate>
                </CodeStyleProvider>
              </NotificationProvider>
            </AntdProvider>
          </ThemeProvider>
        </StyleSheetManager>
      </QueryClientProvider>
    </Provider>
  )
}

export default App

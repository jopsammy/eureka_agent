/**
 * useBlackboxBringupWatch —— G-A（2026-10-18 人类批准；blackbox_survey.md §四）。
 *
 * 「blackbox 演出完毕」观测契约（零模块10 改动、零 @eureka/blackbox import）：
 * - 观测锚 `[data-blackbox="bringup"]`（BlackboxBringup.tsx:459-464）——出现=演出开始；移除=演出完毕。
 * - 观察窗（grace，默认 4000ms）：导航后未见演出 → 兜底 resolve（本会话已演过/HMR 守卫/角未挂等）。
 * - 硬顶（默认 20000ms）：安全收口（演出正常 ≈2.8s，不或长期占屏）。
 * - 一次性 deadline，无周期定时器；resolve 即 disarm。
 *
 * 「每次 engage 重放演出」= 升级项 G-B（需 f9 授权），不在 D5b（留 f26 W2 登记）。
 */
export const BRINGUP_SELECTOR = '[data-blackbox="bringup"]'
export const BRINGUP_WATCH_GRACE_MS = 4000
export const BRINGUP_WATCH_HARD_CAP_MS = 20000

export type BringupWatchResult = 'show-done' | 'fallback'

export function watchBringupDone(opts?: {
  graceMs?: number
  hardCapMs?: number
  doc?: Document
}): Promise<BringupWatchResult> {
  const doc = opts?.doc ?? (typeof document !== 'undefined' ? document : null)
  if (!doc) return Promise.resolve('fallback')
  const graceMs = opts?.graceMs ?? BRINGUP_WATCH_GRACE_MS
  const hardCapMs = opts?.hardCapMs ?? BRINGUP_WATCH_HARD_CAP_MS

  return new Promise((resolve) => {
    let settled = false
    let seen = false
    let graceTimer: ReturnType<typeof setTimeout> | null = null
    let capTimer: ReturnType<typeof setTimeout> | null = null

    const finish = (result: BringupWatchResult): void => {
      if (settled) return
      settled = true
      observer.disconnect()
      if (graceTimer) clearTimeout(graceTimer)
      if (capTimer) clearTimeout(capTimer)
      resolve(result)
    }

    const check = (): void => {
      const present = doc.querySelector(BRINGUP_SELECTOR) !== null
      if (!seen && present) {
        seen = true
        if (graceTimer) {
          clearTimeout(graceTimer)
          graceTimer = null
        }
      } else if (seen && !present) {
        finish('show-done')
      }
    }

    const observer = new MutationObserver(() => check())
    observer.observe(doc.documentElement, { childList: true, subtree: true })
    check()
    graceTimer = setTimeout(() => {
      if (!seen) finish('fallback')
    }, graceMs)
    capTimer = setTimeout(() => finish('fallback'), hardCapMs)
  })
}

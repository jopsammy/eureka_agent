/**
 * engineSelfCheck.ts——引擎自检回路（v3 §2.8 接口四件之一 I1 的 start 语义载体；
 * 增强B N-10 行为侧判据：「subscribe 生效后端」以真实事件回环证实，而非配置自述）。
 *
 * 语义：在临时目录上以生产同形配置挂订阅 → 写哨兵文件 → 等首个事件回环，
 * scanMs = 订阅到事件到达的实测耗时；超拒绝窗（ENGINE_SELF_CHECK_SCAN_REJECT_MS，
 * 依据 = RC-3 端点拒绝 2.05s 实测形态留 1s 安全边）或订阅抛错 → ok=false。
 * fail-visible 纪律：本函数永不抛出——一切失败收敛进 EngineSelfCheckResult，
 * 由 hostRuntime 经 engine-self-check 协议消息上报（G-2 协议面已就位）。
 */
import { mkdtempSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { ENGINE_SELF_CHECK_SCAN_REJECT_MS } from '../../shared/clocks'
import type { EngineSelfCheckResult } from './engineAdapter'

/**
 * 引擎侧自检探针：以生产同形配置在 dir 上挂订阅，首个事件到达时调 onFirstEvent；
 * 返回 unsubscribe。实现必须走各自引擎的真实订阅路径（含 `\\?\` 前缀/ignorePaths
 * 等同形配置）——自检测的是生产路径，不是旁路。
 */
export type SubscribeForSelfCheck = (
  dir: string,
  onFirstEvent: () => void
) => Promise<() => Promise<void>>

export async function runEngineSelfCheck(
  backend: EngineSelfCheckResult['backend'],
  subscribeForCheck: SubscribeForSelfCheck,
  now: () => number = () => Date.now(),
  rejectMs: number = ENGINE_SELF_CHECK_SCAN_REJECT_MS
): Promise<EngineSelfCheckResult> {
  const t0 = now()
  const elapsed = (): number => Math.max(0, Math.round(now() - t0))
  let dir: string | null = null
  let unsubscribe: (() => Promise<void>) | undefined
  try {
    dir = mkdtempSync(join(tmpdir(), 'watcher-selfcheck-'))
    const liveDir = dir
    let markArrived!: () => void
    const eventArrived = new Promise<void>((resolve) => {
      markArrived = resolve
    })
    const TIMEOUT = Symbol('self-check-timeout')
    let timer: ReturnType<typeof setTimeout> | undefined
    const timedOut = new Promise<typeof TIMEOUT>((resolve) => {
      timer = setTimeout(() => resolve(TIMEOUT), rejectMs)
    })
    try {
      // 第一段竞速：订阅本身也受拒绝窗约束（挂起型后端 = 不可用）
      const sub = await Promise.race([subscribeForCheck(liveDir, () => markArrived()), timedOut])
      if (sub === TIMEOUT) {
        return { backend, ok: false, scanMs: elapsed(), detail: `自检 subscribe 未在 ${rejectMs}ms 拒绝窗内生效——判后端不可用` }
      }
      unsubscribe = sub
      // 订阅生效后写哨兵（事件回环起点；哨兵名不命中任何 ignore 规则）
      writeFileSync(join(liveDir, '.selfcheck-sentinel'), 'x')
      const second = await Promise.race([eventArrived.then(() => 'arrived' as const), timedOut])
      if (second === TIMEOUT) {
        return { backend, ok: false, scanMs: elapsed(), detail: `自检事件未在 ${rejectMs}ms 拒绝窗内回环（scanMs=${elapsed()}）——判后端不可用` }
      }
      return { backend, ok: true, scanMs: elapsed() }
    } finally {
      if (timer !== undefined) clearTimeout(timer)
    }
  } catch (e) {
    return {
      backend,
      ok: false,
      scanMs: elapsed(),
      detail: `自检异常：${e instanceof Error ? e.message : String(e)}`
    }
  } finally {
    if (unsubscribe !== undefined) {
      try {
        await unsubscribe()
      } catch {
        // 自检清理失败不遮蔽主结论
      }
    }
    if (dir !== null) {
      try {
        rmSync(dir, { recursive: true, force: true })
      } catch {
        // 临时目录残留无碍（os.tmpdir 由 OS 兜底清理）
      }
    }
  }
}

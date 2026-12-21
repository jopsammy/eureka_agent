/**
 * R8（F02 R8）：终态帧是否用 `flushSync` 同步提交。
 *
 * **默认 OFF**——R7 live 未测到 P1-b 的净收益，且 flushSync 是「主动阻塞渲染主线程」
 * 的最高代码嫌疑（F02_DEEP_DIVE_7 §四 / ROUND7_BRIEF §四 H1）。R8 按「只保留有收益项」
 * 把它降为 **opt-in**，保留旧路径以便授权窗口内做 feature-off A/B。
 *
 * opt-in：`EUREKA_TERMINAL_FLUSH_SYNC='on'` 或 `globalThis.__eureka_terminal_flush_sync===true`。
 * 显式 `false` 优先于 env。每帧求值（非模块级）⇒ 同一 page 内可即时 A/B、无需 reload。
 *
 * 本模块刻意保持零依赖（可被 renderer jsdom 项目快速单测；不被 Dexie/React 图污染）。
 */
export function isTerminalFlushSyncEnabled(): boolean {
  const g = globalThis as unknown as Record<string, unknown>
  if (g.__eureka_terminal_flush_sync === true) return true
  if (g.__eureka_terminal_flush_sync === false) return false
  try {
    const proc = (globalThis as { process?: { env?: Record<string, string | undefined> } }).process
    if (proc?.env?.EUREKA_TERMINAL_FLUSH_SYNC === 'on') return true
  } catch {
    // renderer 无 node process ⇒ 默认 OFF
  }
  return false
}

/**
 * F02-R9：`useClusterTerminalFacts` 里「终止事实到达即 flushSync(setFacts)」的 A/B 门控。
 *
 * **默认 OFF（R9 A/B 定案）**：R9 同实例/同剧本配对 A/B（n=6+6，interleaved）显示
 * flushSync ON 的 store→commit 均值为 155.5ms vs OFF 131.0ms（+24.5ms），D_total_click
 * 均值 752.5 vs 695.3（+57.2ms）——**没有收益且更慢**，故默认 OFF，保留 opt-in 开关。
 * A/B 时置 `globalThis.__eureka_terminal_facts_flush_sync=true` 或
 * `EUREKA_TERMINAL_FACTS_FLUSH_SYNC='on'` 恢复旧行为；每事件求值（无需 reload）。
 */
export function isTerminalFactsFlushSyncEnabled(): boolean {
  const g = globalThis as unknown as Record<string, unknown>
  if (g.__eureka_terminal_facts_flush_sync === true) return true
  if (g.__eureka_terminal_facts_flush_sync === false) return false
  try {
    const proc = (g as { process?: { env?: Record<string, string | undefined> } }).process
    if (proc?.env?.EUREKA_TERMINAL_FACTS_FLUSH_SYNC === 'on') return true
  } catch {
    // renderer 无 node process ⇒ 保持默认 OFF（R9 A/B 定案）
  }
  return false
}

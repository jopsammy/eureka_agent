/**
 * F02-R10：渲染层优化开关（同一实例内交错 A/B 用）。
 *
 * 纪律：
 * - 只读全局 flag；缺省 = 生产默认（ON）。
 * - 不缓存：每次调用现读 `globalThis`，探针可在不 reload 的情况下切换 A/B 臂。
 * - 关闭任一开关 ⇒ 必须逐字回退到 R10 前的旧行为（不做部分开关）。
 */

const readFlag = (key: string, fallback: boolean): boolean => {
  try {
    const value = (globalThis as unknown as Record<string, unknown>)[key]
    return typeof value === 'boolean' ? value : fallback
  } catch {
    return fallback
  }
}

/** 共享 facts store 单订阅（R10-P1）。A/B 证伪（useSyncExternalStore 双订阅触发两次同步提交，
 *  D_total +121ms / B_render +125ms）⇒ 生产默认 **OFF**（旧 per-hook 路径；React 批处理单提交）。 */
export function isSharedFactsStoreEnabled(): boolean {
  return readFlag('__eureka_facts_store_shared', false)
}

/** 跳过已确认终态节点的子树重探（R10-P2）。14 对交错 A/B：D_total −10.6ms / t=−0.80（不显著）
 *  ⇒ 生产默认 **OFF**（回滚；机制保留为 opt-in 实验）。 */
export function isSkipTerminalSubtreeProbeEnabled(): boolean {
  return readFlag('__eureka_subtree_skip_terminal', false)
}

/** 集群树结构/状态分段（稳定节点对象复用；R10-P3）。7 对交错 A/B：D_total −0.2ms / t≈0
 *  ⇒ 生产默认 **OFF**（回滚；机制保留为 opt-in 实验）。 */
export function isStableTreeNodesEnabled(): boolean {
  return readFlag('__eureka_tree_stable_nodes', false)
}

/** R11-P5：入口对 Redux store 的订阅窄化（assistantText 证据改成布尔快照）。
 *  旧路径每次 `messages` / `messageBlocks` slice 变化都重渲染入口；面板打开时入口重渲染会级联
 *  重渲染整棵面板（终端提交窗口内被流式块更新反复打断）。窄化后仅当「本回合 assistant 文本证据」
 *  翻转时才重渲染。R17-NOTIFY A/B（2026-11-20，offset-77 2 例）：对 `notify_gap` 无显著影响
 *  （900.9 / 903.3ms，与未启用同量级）⇒ 生产缺省保持 **OFF**（不改生产默认）。 */
export function isEntryNarrowSubscriptionEnabled(): boolean {
  return readFlag('__eureka_entry_narrow', false)
}

/** R12：集群树 Cube 子树 memo（未变化节点跳过 re-render/commit）。
 *  缺省 **OFF**（同实例交错 A/B 验证前不改生产默认）。 */
export function isR12CubeMemoEnabled(): boolean {
  return readFlag('__eureka_r12_cube_memo', false)
}

/**
 * F02-R10 WP3：模块12 本模块优化开关。
 *
 * 纪律：
 * - 与 cherry 侧 `services/subagent/f02OptimizationSwitches.ts` 读**同一个** global flag
 *   （`__eureka_tree_stable_nodes`），缺省 = 生产默认（**OFF**：R10 A/B 无显著收益 ⇒ 回滚）。
 * - **不反向 import cherry**（依赖方向 cherry → module12 单向）；本文件零 import。
 * - 不缓存：每次调用现读 `globalThis`，探针可在不 reload 的情况下切换 A/B 臂。
 */

/** 集群树结构/状态分段（稳定节点对象复用；R10-P3）。OFF ⇒ 旧每次新建对象。 */
export function isStableTreeNodesEnabled(): boolean {
  try {
    const value = (globalThis as unknown as Record<string, unknown>).__eureka_tree_stable_nodes
    return typeof value === 'boolean' ? value : false
  } catch {
    return false
  }
}

/** R12：Cube 子树 memo（`__eureka_r12_cube_memo`）。缺省 OFF = 旧非 memo 实现。 */
export function isR12CubeMemoEnabled(): boolean {
  try {
    const value = (globalThis as unknown as Record<string, unknown>).__eureka_r12_cube_memo
    return typeof value === 'boolean' ? value : false
  } catch {
    return false
  }
}

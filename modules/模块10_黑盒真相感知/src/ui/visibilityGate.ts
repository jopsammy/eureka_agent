/**
 * tier③ 面板可见性闸门——租约制 OR 协调器（f9 T6；spec §八 T5-3 协调结论）。
 *
 * 问题：两处写同一闸门——T5 演出活跃期 `panelVisibility(true)`（演出面展示 DEV，
 * 需 tier③ 采样；收束/卸载时写 false）与 T6 面板开/关上报（§九 层级③：
 * 展开 500ms / 收起停采）。若两处各自直写 IPC，交叠时序下「演出收束写 false」
 * 会误停「面板仍开着」的 tier③ 采样。
 *
 * 解法（语义不冲突论证，变更文档 §1.3-1）：两处写者的意图同义——「面板级数据
 * 可见面活跃」。故闸门真值 = 各租约的 **OR**；IPC 仅在 OR 翻转时发出（幂等去重），
 * 任意交叠时序都收敛到 OR 值，无优先级/时序冲突。主进程侧 handlePanelVisibility
 * 对重复 true/false 本即幂等（runtime.ts），本层再把重复调用消掉。
 *
 * 失败重试：上报 IPC 失败（reject）时本地记账回滚到翻转前，下一次租约操作
 * 自然重试；不存在静默丢失（fail-visible：黑盒自身异常只影响 tier③ 采样，
 * 不进关键路径）。
 */
export interface VisibilityGate {
  /** 持租约（幂等；OR 由 false→true 时发出一次真实上报）。 */
  acquire(lease: string): Promise<{ applied: boolean }>
  /** 释租约（幂等；OR 由 true→false 时发出一次真实上报）。 */
  release(lease: string): Promise<{ applied: boolean }>
  /** 当前记账的闸门真值（= 租约集非空）。 */
  readonly open: boolean
  /** 当前租约集（观测/测试用）。 */
  readonly leases: readonly string[]
}

export function createVisibilityGate(report: (open: boolean) => Promise<unknown>): VisibilityGate {
  const leases = new Set<string>()
  /** 已成功上报的闸门值（IPC 仅在其与 leases.size>0 不一致时发出）。 */
  let applied = false
  /** 串行化上报链：并发 acquire/release 按到达序逐条结算，永不并发打 IPC。 */
  let chain: Promise<unknown> = Promise.resolve()

  const flush = (): Promise<{ applied: boolean }> => {
    const want = leases.size > 0
    if (want === applied) return Promise.resolve({ applied })
    applied = want // 先记账；失败则回滚，下一次操作重试
    chain = chain.then(
      () => report(want),
      () => report(want) // 前序失败不阻断本轮（各自独立结算）
    )
    return chain.then(
      () => ({ applied }),
      () => {
        applied = !want // 上报失败 → 记账回滚（下次租约操作自然重试）
        return { applied }
      }
    )
  }

  return {
    acquire(lease: string): Promise<{ applied: boolean }> {
      const before = leases.size
      leases.add(lease)
      if (leases.size === before) return Promise.resolve({ applied }) // 幂等：重复持租不上报
      return flush()
    },
    release(lease: string): Promise<{ applied: boolean }> {
      if (!leases.delete(lease)) return Promise.resolve({ applied }) // 幂等：未持有不上报
      return flush()
    },
    get open() {
      return applied
    },
    get leases() {
      return [...leases]
    }
  }
}

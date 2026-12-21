/**
 * 组件级会话流订阅配平控制器（2026-12-10 D1 验证回修，修订版）。
 *
 * 背景：主进程 `sessionStreamIpc` 的订阅已升级为引用计数（A 修复）——要求**每次成功的 subscribe
 * 都有配对的 unsubscribe**。渲染侧 `AgentSessionMessages` 的 `reattach`（协调器静默超窗时触发）
 * 每次都会再 `subscribe`，而卸载只退订一次；旧单句柄下重订阅是幂等 no-op，新 refcount 下则每次
 * +1、卸载仅 -1 ⇒ 计数单调增长、bus listener 泄漏，并使该会话永久视为「有订阅者」，抑制
 * `no-subscriber → markDirty`（安全网 dirty 通道被关）。
 *
 * 本模块把「计数 + 退订」封装为**可注入的控制器**（组件 effect 直接使用）：
 * - `subscribeMount()` / `subscribeReattach()`：调用注入的 subscribe，**成功后**计数 +1（抛错不计数，返回 false）；
 * - `release()`：**只 drain 一次**（取出并清零计数），再按次数逐次调用注入的 unsubscribe（幂等：二次调用恒 0 次）；
 * - `releaseIfCancelled(isCancelled)`：await 期间若已取消，则 `release()` 一次（补偿，不重复 drain）；
 * - `pending()`：只读当前计数（测试/诊断）。
 *
 * 纯逻辑、无 I/O、无 React —— jsdom `renderer` project 可红先证；组件侧注入真实 `window.api`。
 */
export interface SessionSubscriptionControllerDeps {
  /** 发起一次订阅（成功 resolve 才计为有效订阅）。 */
  subscribe: () => Promise<unknown>
  /** 退订一次（与一次成功订阅配对；controller 按计数逐次调用）。 */
  unsubscribe: () => void
}

export interface SessionSubscriptionController {
  /** mount 首次订阅：成功计数 +1，抛错不计数（返回 false）。 */
  subscribeMount(): Promise<boolean>
  /** reattach 重订阅：成功计数 +1，抛错不计数（返回 false）。 */
  subscribeReattach(): Promise<boolean>
  /** 只 drain 一次并逐次退订；返回本次退订次数。二次调用恒 0（幂等）。 */
  release(): number
  /** 已取消则补偿 `release()` 一次；未取消返回 0（不消费计数）。 */
  releaseIfCancelled(isCancelled: () => boolean): number
  /** 当前待退订计数（只读）。 */
  pending(): number
}

export function createSessionSubscriptionController(
  deps: SessionSubscriptionControllerDeps
): SessionSubscriptionController {
  let count = 0

  const subscribeOnce = async (): Promise<boolean> => {
    try {
      await deps.subscribe()
      count += 1
      return true
    } catch {
      // 订阅失败非致命：不计数（无需退订配对）。
      return false
    }
  }

  const release = (): number => {
    const pendingCount = count
    count = 0
    for (let i = 0; i < pendingCount; i++) {
      try {
        deps.unsubscribe()
      } catch {
        // 退订失败 fail-soft：不得中断后续退订（每一条都尝试）。
      }
    }
    return pendingCount
  }

  return {
    subscribeMount: subscribeOnce,
    subscribeReattach: subscribeOnce,
    release,
    releaseIfCancelled(isCancelled: () => boolean): number {
      return isCancelled() ? release() : 0
    },
    pending: () => count
  }
}

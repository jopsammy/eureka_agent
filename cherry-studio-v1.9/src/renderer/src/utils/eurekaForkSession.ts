/**
 * 2026-12-10：fork 成功事件契约（renderer 轻量 wiring，无外部依赖）。
 *
 * fork 走 U0 桥端点，不经 createSession 的 SWR 乐观插入，也不保证触发
 * `onSessionsListChanged`。故 fork 成功后由派发方发出本事件，左侧会话列表
 * 监听后主动 `reload()`，消除「fork 成功但列表不出现新 session」的现场症状。
 *
 * 独立成模块（不依赖 useMessageOperations 的 redux/thunk 链），使 Sessions 侧
 * 只引入轻量 wiring，不改变其既有测试 mock 面（AGENTS §4.8 mock 导出面完整性）。
 */
export const EUREKA_FORK_SESSION_CREATED_EVENT = 'eureka:fork-session-created'

export interface EurekaForkSessionCreatedDetail {
  childId: string
  sessionId: string
}

/** 订阅 fork 成功事件；返回清理函数。非浏览器环境（无 window）退化为 no-op。 */
export function subscribeEurekaForkSessionCreated(handler: () => void): () => void {
  if (typeof window === 'undefined' || typeof window.addEventListener !== 'function') {
    return () => {}
  }
  const listener = () => handler()
  window.addEventListener(EUREKA_FORK_SESSION_CREATED_EVENT, listener)
  return () => window.removeEventListener(EUREKA_FORK_SESSION_CREATED_EVENT, listener)
}

/** 派发 fork 成功事件；非浏览器环境返回 false（不抛）。 */
export function dispatchEurekaForkSessionCreated(detail: EurekaForkSessionCreatedDetail): boolean {
  if (typeof window === 'undefined' || typeof window.dispatchEvent !== 'function') {
    return false
  }
  window.dispatchEvent(new CustomEvent<EurekaForkSessionCreatedDetail>(EUREKA_FORK_SESSION_CREATED_EVENT, { detail }))
  return true
}

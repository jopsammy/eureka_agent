/**
 * 核会话 id 提示缓存（外部 store，2026-12-10 压缩中状态跨会话感知修复）。
 *
 * 背景：首回合在飞窗（映射持久化于回合收尾）里，agents store 与消息面都没有 `agentSessionId`，
 * 需要一条「cherry 会话 ↔ 核会话」的绑定提示，供 D3 守卫 / eureka 能力 / 压缩状态解析核 id
 * （`ses_*`）。本缓存 = 该绑定的单一来源，键为 cherry 会话 id，值为核会话 id。
 *
 * 为什么是外部 store（本文件存在的核心理由）：原实现只在组件 mount 探针里 `Map.set`，
 * 不触发 React 更新；`useEurekaSessionId` 只 `useMemo(...,[topicId])` ⇒ 首渲染 hint 未就绪
 * 返回 `''`，hint 后置到达也不重算 ⇒ 压缩状态永远解析不到会话（banner 不显示 / 切换串态）。
 * 本模块把「写入」升级为「写入 + 版本自增 + 通知订阅者」，配合 `useSyncExternalStore`
 * 让 hint 到达时消费者立即重算。
 *
 * 兼容性（关键约束）：
 * - 存储仍落在 `globalThis.__eurekaKernelIdHints`（既有测试直接读写该键——如
 *   AgentSessionInputbar.d4canAbort / messageThunk.f20base），读路径与直接写入共享同一 Map。
 * - 版本号 / 订阅集合为模块级（ESM 单例）：messageThunk 与 AgentSessionMessages 均 import 本
 *   模块 → 同进程同实例 → 写入与订阅互通。组件侧因此**无需** import messageThunk 具名导出
 *   （既有 mock 面约束，见 messageThunk 头注与 §4.8 行为差异 1）。
 *
 * 语义：幂等覆写（同值不 notify，防无谓重渲）；终态 / 卸载不清（绑定跨回合稳定）。
 */
const KERNEL_ID_HINT_GLOBAL_KEY = '__eurekaKernelIdHints'

type KernelIdHintMap = Map<string, string>

const getHintMap = (): KernelIdHintMap => {
  const g = globalThis as { [k: string]: unknown }
  if (!(g[KERNEL_ID_HINT_GLOBAL_KEY] instanceof Map)) {
    g[KERNEL_ID_HINT_GLOBAL_KEY] = new Map<string, string>()
  }
  return g[KERNEL_ID_HINT_GLOBAL_KEY] as KernelIdHintMap
}

const listeners = new Set<() => void>()
let version = 0

const emit = (): void => {
  version += 1
  for (const listener of listeners) listener()
}

/** 写入提示（mount 探针供能面；幂等覆写——值未变不触发通知）。 */
export const rememberKernelIdHint = (sessionId: string, kernelSessionId: string): void => {
  if (!sessionId || !kernelSessionId) return
  const map = getHintMap()
  if (map.get(sessionId) === kernelSessionId) return
  map.set(sessionId, kernelSessionId)
  emit()
}

/** 读取提示（守卫解析链末位 fallback；无 ⇒ undefined）。 */
export const resolveKernelIdHint = (sessionId: string): string | undefined => getHintMap().get(sessionId)

/** 订阅提示变更（React 重渲染触发面；供 useSyncExternalStore）。 */
export const subscribeKernelIdHints = (listener: () => void): (() => void) => {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/** 版本号快照（useSyncExternalStore 用；仅变更时递增）。 */
export const getKernelIdHintsVersion = (): number => version

/** 测试隔离：清空提示缓存并通知订阅者。 */
export const __clearKernelIdHintsForTest = (): void => {
  getHintMap().clear()
  emit()
}

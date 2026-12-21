/**
 * fork 可用性纯逻辑（2026-12-11 叶 G）。
 *
 * 独立轻量模块：供组件 / 纯逻辑测试直接使用，**不拖入** `useMessageOperations` 的
 * store / thunk / bridge 重链。目的：renderer-browser 既有 `vi.mock` 面（AGENTS §4.8，
 * 原生 ESM 链接期校验命名导出存在性）不会因新增 helper 而被强制扩名。
 *
 * 仅承载纯函数；桥调用（callEurekaCapability / request id / idempotency key）仍在
 * `@renderer/hooks/useMessageOperations`。
 */

type JSONRecord = Record<string, unknown>

function asRecord(value: unknown): JSONRecord | null {
  return value !== null && typeof value === 'object' && !Array.isArray(value) ? (value as JSONRecord) : null
}

function firstNonEmptyString(...values: unknown[]): string | null {
  for (const value of values) {
    if (typeof value === 'string' && value.length > 0) return value
  }
  return null
}

/**
 * 从桥 fork 响应中解析子会话 id。兼容两种形状（`callEurekaCapability` 的 `data` 为整包 JSON）：
 * - 嵌套：`{ data: { id | session_id } }`
 * - 扁平：`{ id | session_id }`
 * 优先级：嵌套 id → 嵌套 session_id → 扁平 id → 扁平 session_id；皆空则返回 null。
 */
export function extractForkChildId(data: unknown): string | null {
  const outer = asRecord(data)
  if (!outer) return null
  const inner = asRecord(outer.data)
  return firstNonEmptyString(inner?.id, inner?.session_id, outer.id, outer.session_id)
}

/**
 * 从桥/内核错误响应中稳健提取人类可读 message（fork 失败 toast 透传）。
 * 兼容 `{error:{message}}` / `{message}` / `{error:"str"}` / 嵌套 `{data:{error:{message}}}` /
 * `{data:{error:"str"}}` / `{data:{message}}`；空/非法/非对象 → null（调用方回退通用文案）。
 */
export function extractBridgeErrorMessage(data: unknown): string | null {
  const record = asRecord(data)
  if (!record) return null
  const dataRecord = asRecord(record.data)
  const errorRecord = asRecord(record.error)
  const dataErrorRecord = asRecord(dataRecord?.error)
  return firstNonEmptyString(
    errorRecord?.message,
    typeof record.error === 'string' ? record.error : null,
    errorRecord?.error,
    dataErrorRecord?.message,
    typeof dataRecord?.error === 'string' ? dataRecord.error : null,
    dataRecord?.message,
    record.message,
    record.reason
  )
}

export interface ForkTargetDisabledArgs {
  /** 归一后的内核消息 id（已剥离 `round_`）；`msg*` / `cmp_*` 属已同步。 */
  kernelId?: string | null
  /** 目标是否为 topic 中首个可复制历史消息（无更早 user/assistant）。 */
  isFirstMessage?: boolean
}

/**
 * fork 目标是否应禁用（GUI 契约 3/4）：
 * - 首条消息（无更早可复制历史）→ 禁用（内核 exclusive boundary 会 400）；
 * - 未同步（非 `msg*` / 非 `cmp_*`，仍为本地 uuid）→ 禁用（不得把本地 uuid 发给内核）。
 */
export function isForkTargetDisabled({ kernelId, isFirstMessage }: ForkTargetDisabledArgs): boolean {
  if (isFirstMessage === true) return true
  const id = String(kernelId ?? '')
  return !(id.startsWith('msg') || id.startsWith('cmp_'))
}

/** 「再次分叉」nonce 生成器（显式新建；与默认确定性 request id 区分）。 */
export function newForkNonce(): string {
  const cryptoApi = globalThis.crypto
  if (cryptoApi && typeof cryptoApi.randomUUID === 'function') {
    return cryptoApi.randomUUID()
  }
  return `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`
}

export interface ForkFeedback {
  ok: boolean
  childId: string | null
  errorMessage: string | null
}

/** fork 结果 → 反馈（成功解析 childId 用于提示/选中；失败提取透传 message）。 */
export function resolveForkFeedback(result: { ok: boolean; data?: unknown }): ForkFeedback {
  if (result.ok) return { ok: true, childId: extractForkChildId(result.data), errorMessage: null }
  return { ok: false, childId: null, errorMessage: extractBridgeErrorMessage(result.data) }
}

/** fork 运行过程 toast 固定单飞 key（loading → success/error 同 key 替换）。 */
export const FORK_TOAST_KEY = 'eureka-fork-status'

export interface ForkToastConfig {
  key?: string
  title?: string
  description?: string
  timeout?: number
}

export interface ForkToastLike {
  info?: (arg: ForkToastConfig | string) => unknown
  success?: (arg: ForkToastConfig | string) => unknown
  error?: (arg: ForkToastConfig | string) => unknown
}

export interface ForkToastLabels {
  loadingTitle: string
  loadingHint: string
  failedTitle: string
  succeeded: (childId: string) => string
}

/**
 * 带运行可见性的 fork 编排（纯逻辑，toast 由调用方注入 window.toast）：
 * 1) 立即 `info`（timeout: 0 持久 loading，title + hint）；
 * 2) 请求结束（成功/失败）用**同一个 key** 替换为 success/error（不残留 loading）；
 * 3) try/catch 兜底异常也收口为同 key error。
 * 不改变 fork 语义——仅包裹执行与反馈。
 */
export async function runForkWithToast<T extends { ok: boolean; data?: unknown }>(
  run: () => Promise<T>,
  toast: ForkToastLike | undefined,
  labels: ForkToastLabels,
  key: string = FORK_TOAST_KEY
): Promise<T | undefined> {
  toast?.info?.({ key, title: labels.loadingTitle, description: labels.loadingHint, timeout: 0 })
  try {
    const result = await run()
    const { ok, childId, errorMessage } = resolveForkFeedback(result)
    if (!ok) {
      toast?.error?.({ key, title: errorMessage ?? labels.failedTitle })
      return result
    }
    toast?.success?.({ key, title: labels.succeeded(childId ?? '—') })
    return result
  } catch (error) {
    const message = error instanceof Error ? error.message : String(error)
    toast?.error?.({ key, title: labels.failedTitle, description: message })
    return undefined
  }
}

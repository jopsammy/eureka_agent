/**
 * governancePromptCore（2026-12-14 · WP-D）— 三族治理提示词深度设置纯逻辑核心。
 *
 * 不挂载 React（可走 jsdom `renderer` project 纯逻辑测试）；React UI 见 `GovernancePromptSettings.tsx`。
 * 契约：只操作「当前活动会话工程仓」的 `.eureka/agents/<Family>/prompt.md` 副本；
 * 经 preload `window.api.eurekaGovernancePrompt`（read/write/reset）与主进程服务通信，缺失时失败关闭。
 */
import { resolveEffectiveWorkspaceRoot } from '@renderer/hooks/agents/agentWorkspace'

export const GOVERNANCE_PROMPT_FAMILIES = ['Geass', 'Homura', 'GN-004'] as const
export type GovernancePromptFamily = (typeof GOVERNANCE_PROMPT_FAMILIES)[number]
export type GovernancePromptResetTarget = GovernancePromptFamily | 'all'

export interface GovernancePromptEntryView {
  family: GovernancePromptFamily
  path: string
  exists: boolean
  content: string
  defaultPath: string
  defaultExists: boolean
  defaultContent: string
  differs: boolean
  hash: string
  defaultHash: string
}

export interface GovernancePromptSnapshotView {
  root: string
  families: GovernancePromptEntryView[]
}

export interface GovernancePromptDefaultView {
  family: GovernancePromptFamily
  path: string
  content: string
  hash: string
}

export interface GovernancePromptWriteResultView {
  root: string
  entry: GovernancePromptEntryView
}

export interface GovernancePromptResetResultView {
  root: string
  resetFamilies: GovernancePromptFamily[]
  families: GovernancePromptEntryView[]
}

export interface GovernancePromptIpc {
  resolveDefault?(family: GovernancePromptFamily): Promise<GovernancePromptDefaultView>
  read(root: string): Promise<GovernancePromptSnapshotView>
  write(root: string, family: GovernancePromptFamily, content: string): Promise<GovernancePromptWriteResultView | GovernancePromptEntryView>
  reset(root: string, target: GovernancePromptResetTarget): Promise<GovernancePromptResetResultView>
}

export type GovernancePromptOutcome<T> =
  | { status: 'ok'; value: T }
  | { status: 'error'; error: string }

const toErrorMessage = (cause: unknown, fallback: string): string =>
  cause instanceof Error && cause.message ? cause.message : fallback

/**
 * 解析当前活动会话工程仓根：仅取活动会话 `accessible_paths[0]`，不回落 agent 默认根；
 * 无活动会话/无工程仓时返回 null（UI 显示未选工程仓并禁用编辑）。
 */
export function resolveGovernancePromptRoot(
  session: { accessible_paths?: string[] | null } | null | undefined
): string | null {
  return resolveEffectiveWorkspaceRoot(session ?? null, null) ?? null
}

/** 取 preload 暴露的治理提示词 IPC 面；缺失/不完整 → null（失败关闭）。 */
export function getGovernancePromptIpc(): GovernancePromptIpc | null {
  if (typeof window === 'undefined') return null
  const api = (window as unknown as { api?: { eurekaGovernancePrompt?: GovernancePromptIpc } }).api
  const ns = api?.eurekaGovernancePrompt
  if (
    !ns ||
    typeof ns.read !== 'function' ||
    typeof ns.write !== 'function' ||
    typeof ns.reset !== 'function'
  ) {
    return null
  }
  return ns
}

export async function runGovernancePromptRead(
  ipc: GovernancePromptIpc,
  root: string
): Promise<GovernancePromptOutcome<GovernancePromptSnapshotView>> {
  try {
    const value = await ipc.read(root)
    if (!value || typeof value.root !== 'string' || !Array.isArray(value.families)) {
      return { status: 'error', error: 'governance prompt read returned invalid snapshot' }
    }
    return { status: 'ok', value }
  } catch (cause) {
    return { status: 'error', error: toErrorMessage(cause, 'governance prompt read failed') }
  }
}

const isEntryView = (value: unknown): value is GovernancePromptEntryView => {
  if (!value || typeof value !== 'object') return false
  const entry = value as Partial<GovernancePromptEntryView>
  return typeof entry.family === 'string' && typeof entry.path === 'string' && typeof entry.content === 'string'
}

export async function runGovernancePromptWrite(
  ipc: GovernancePromptIpc,
  root: string,
  family: GovernancePromptFamily,
  content: string
): Promise<GovernancePromptOutcome<GovernancePromptEntryView | GovernancePromptWriteResultView>> {
  try {
    const result = await ipc.write(root, family, content)
    if (!result || typeof result !== 'object') {
      return { status: 'error', error: 'governance prompt write returned invalid result' }
    }
    if (isEntryView(result)) return { status: 'ok', value: result }
    const wrapped = result as Partial<GovernancePromptWriteResultView>
    if (isEntryView(wrapped.entry)) return { status: 'ok', value: wrapped.entry }
    return { status: 'error', error: 'governance prompt write returned invalid result' }
  } catch (cause) {
    return { status: 'error', error: toErrorMessage(cause, 'governance prompt write failed') }
  }
}

export async function runGovernancePromptReset(
  ipc: GovernancePromptIpc,
  root: string,
  target: GovernancePromptResetTarget
): Promise<GovernancePromptOutcome<GovernancePromptResetResultView>> {
  try {
    const value = await ipc.reset(root, target)
    if (!value || typeof value.root !== 'string' || !Array.isArray(value.families)) {
      return { status: 'error', error: 'governance prompt reset returned invalid result' }
    }
    return { status: 'ok', value }
  } catch (cause) {
    return { status: 'error', error: toErrorMessage(cause, 'governance prompt reset failed') }
  }
}

/** 从快照中取指定家族的条目；不存在返回 null。 */
export function pickGovernancePromptEntry(
  snapshot: GovernancePromptSnapshotView | null | undefined,
  family: GovernancePromptFamily
): GovernancePromptEntryView | null {
  if (!snapshot || !Array.isArray(snapshot.families)) return null
  return snapshot.families.find((entry) => entry.family === family) ?? null
}

/** 一致性提示（纯函数）：与默认一致 / 已自定义（与默认不一致）/ 副本缺失。 */
export function describeGovernancePromptConsistency(
  entry: GovernancePromptEntryView | null | undefined
): { differs: boolean; label: string } {
  if (!entry) return { differs: false, label: '未加载' }
  if (!entry.exists) return { differs: true, label: '当前工程仓副本不存在（未初始化）' }
  if (entry.differs) return { differs: true, label: '已自定义（与默认不一致）' }
  return { differs: false, label: '与默认一致' }
}

/** 短哈希展示（前 8 位）。 */
export function shortGovernancePromptHash(hash: string | null | undefined): string {
  if (typeof hash !== 'string' || hash.length === 0) return '—'
  return hash.slice(0, 8)
}

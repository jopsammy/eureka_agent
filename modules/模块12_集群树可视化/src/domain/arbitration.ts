/**
 * Module 12 domain: minimal arbitration overlay type (ported; no cherry imports).
 *
 * Shape-only (add-only; does not carry cluster-tree `state` semantics). Structurally
 * compatible with cherry `services/subagent/arbitrationState.ts` so
 * `BuildClusterTreeInput.arbitrationOf` can pass values across the layer.
 */

export type ArbitrationStatus = 'suspected' | 'arbitrating' | 'terminated'

/** Enum order is frozen (mirrors the frozen bundle declaration order). */
export const ARBITRATION_STATUSES: ArbitrationStatus[] = ['suspected', 'arbitrating', 'terminated']

/** UI label table (verbatim frozen values; view badge text depends on it). */
export const ARBITRATION_STATUS_LABELS: Record<ArbitrationStatus, string> = {
  suspected: '疑似卡死',
  arbitrating: '仲裁中',
  terminated: '已终止'
}

export interface ArbitrationOverlay {
  status: ArbitrationStatus
  silenceMs?: number
  lastActivityAt?: string
  termination?: unknown
  updatedAtMs: number
}

/**
 * Module 12 domain: minimal identity/role resolution (ported; no cherry imports).
 *
 * Behaviour matches the read-path subset of cherry `services/subagent/subagentSpec.ts`:
 * - `normalizeAgentKey`;
 * - `safeResolve`: explicit axes > governance_type > legacy kind > source axis > unknown
 *   (never hard-fails, never impersonates);
 * - `isGovernanceRole`: data-driven (`allowedOrigins` contains `governance`; unknown is
 *   always non-governance).
 *
 * Pure: no I/O, no time/random sources; same input -> same output.
 */

export interface RoleEntry {
  visualMark: string
  defaultAuthority: string
  allowedOrigins: string[]
}

export interface LegalCombination {
  origin: string
  role: string
  authority: string
  description?: string
}

export interface SpecModelData {
  roles: Record<string, RoleEntry>
  legal: LegalCombination[]
  authorities: string[]
  origins: string[]
}

export const ROLES: Record<string, RoleEntry> = {
  worker: {
    visualMark: 'mark:worker',
    defaultAuthority: 'none',
    allowedOrigins: ['subagent', 'internal', 'channel']
  },
  governor: {
    visualMark: 'mark:governor',
    defaultAuthority: 'advisory',
    allowedOrigins: ['governance']
  },
  reviewer: {
    visualMark: 'mark:reviewer',
    defaultAuthority: 'advisory',
    allowedOrigins: ['governance']
  },
  authorizer: {
    visualMark: 'mark:authorizer',
    defaultAuthority: 'contract-writer',
    allowedOrigins: ['governance']
  },
  recorder: {
    visualMark: 'mark:recorder',
    defaultAuthority: 'read',
    allowedOrigins: ['governance', 'subagent']
  },
  explorer: {
    visualMark: 'mark:explorer',
    defaultAuthority: 'none',
    allowedOrigins: ['subagent', 'internal']
  },
  unknown: {
    visualMark: 'mark:neutral',
    defaultAuthority: 'unknown',
    allowedOrigins: ['user', 'subagent', 'governance', 'channel', 'internal', 'unknown']
  }
}

export const LEGAL_COMBINATIONS: LegalCombination[] = [
  { origin: 'governance', role: 'reviewer', authority: 'advisory' },
  { origin: 'governance', role: 'reviewer', authority: 'adjudicative' },
  { origin: 'governance', role: 'governor', authority: 'advisory' },
  { origin: 'governance', role: 'authorizer', authority: 'contract-writer' },
  { origin: 'subagent', role: 'worker', authority: 'none' }
]

export const AUTHORITIES: string[] = ['none', 'read', 'advisory', 'adjudicative', 'contract-writer', 'unknown']
export const ORIGINS: string[] = ['user', 'subagent', 'governance', 'channel', 'internal', 'unknown']

export const LEGACY_KIND_TO_AXES: Record<string, { origin: string; role: string; authority: string }> = {
  task: { origin: 'subagent', role: 'worker', authority: 'none' },
  governance: { origin: 'governance', role: 'governor', authority: 'advisory' },
  authority: { origin: 'governance', role: 'authorizer', authority: 'contract-writer' },
  independent: { origin: 'governance', role: 'reviewer', authority: 'adjudicative' },
  unknown: { origin: 'unknown', role: 'unknown', authority: 'unknown' }
}

const GOV_TYPE_TO_AXES: Record<string, { origin: string; role: string; authority: string }> = {
  homura: { origin: 'governance', role: 'governor', authority: 'advisory' },
  gn004: { origin: 'governance', role: 'reviewer', authority: 'advisory' },
  geass: { origin: 'governance', role: 'authorizer', authority: 'contract-writer' }
}

const DEFAULT_MODEL_DATA: SpecModelData = {
  roles: ROLES,
  legal: LEGAL_COMBINATIONS,
  authorities: AUTHORITIES,
  origins: ORIGINS
}

export type ModelOverrides = Partial<SpecModelData>

const mergeModel = (o?: ModelOverrides): SpecModelData => ({
  roles: o?.roles ?? DEFAULT_MODEL_DATA.roles,
  legal: o?.legal ?? DEFAULT_MODEL_DATA.legal,
  authorities: o?.authorities ?? DEFAULT_MODEL_DATA.authorities,
  origins: o?.origins ?? DEFAULT_MODEL_DATA.origins
})

export class SubagentSpecError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'SubagentSpecError'
  }
}

/** Key normalisation (reused by governance family normalisation). */
export const normalizeAgentKey = (v: unknown): string =>
  typeof v === 'string' ? v.trim().toLowerCase().replace(/[^a-z0-9]/g, '') : ''

export const isKnownRole = (role: unknown, model?: ModelOverrides): boolean =>
  typeof role === 'string' && Object.prototype.hasOwnProperty.call(mergeModel(model).roles, role)

export const isKnownOrigin = (origin: unknown, model?: ModelOverrides): boolean =>
  typeof origin === 'string' && mergeModel(model).origins.includes(origin)

export const isKnownAuthority = (authority: unknown, model?: ModelOverrides): boolean =>
  typeof authority === 'string' && mergeModel(model).authorities.includes(authority)

export const isLegalCombination = (
  origin: unknown,
  role: unknown,
  authority: unknown,
  legal?: LegalCombination[]
): boolean => {
  if (role === 'unknown' || authority === 'unknown' || origin === 'unknown') return true
  const combos = legal ?? DEFAULT_MODEL_DATA.legal
  return combos.some((c) => c.origin === origin && c.role === role && c.authority === authority)
}

/** Presentation: role x authority -> { displayName, visualMark }. */
export const deriveMeta = (
  role: string,
  authority: string,
  roles?: Record<string, RoleEntry>
): { displayName: string; visualMark: string } => {
  const table = roles ?? DEFAULT_MODEL_DATA.roles
  const entry = table[role]
  if (!entry) throw new SubagentSpecError(`deriveMeta: unregistered role=${role}`)
  if (role === 'unknown') {
    return { displayName: '\u672a\u77e5\u5b50\u4f1a\u8bdd', visualMark: entry.visualMark }
  }
  const knownAuth = (authority ?? '') !== ''
  return {
    displayName: knownAuth && authority !== entry.defaultAuthority ? `${role}\u00b7${authority}` : role,
    visualMark: entry.visualMark
  }
}

/** Governance family check (data-driven: allowedOrigins contains governance; unknown excluded). */
export const isGovernanceRole = (role: string, roles?: Record<string, RoleEntry>): boolean => {
  if (role === 'unknown') return false
  const entry = (roles ?? DEFAULT_MODEL_DATA.roles)[role]
  return !!entry && Array.isArray(entry.allowedOrigins) && entry.allowedOrigins.includes('governance')
}

const VISUAL_COLORS: Record<string, string> = {
  'mark:governor': '#d4a017',
  'mark:authorizer': '#5b8def',
  'mark:reviewer': '#9b7ee8',
  'mark:worker': '#3aa675',
  'mark:explorer': '#3aa675',
  'mark:recorder': 'var(--color-text-3)',
  'mark:neutral': 'var(--color-text-3)'
}

const NEUTRAL_COLOR = 'var(--color-text-3)'

/** Presentation: role -> registry visualMark token (unknown / illegal = mark:neutral). */
export const visualMarkOf = (role: string, roles?: Record<string, RoleEntry>): string =>
  (roles ?? DEFAULT_MODEL_DATA.roles)[role]?.visualMark ?? 'mark:neutral'

/** Presentation: role -> accent colour (non-governance / unknown stay neutral). */
export const colorForRole = (role: string, roles?: Record<string, RoleEntry>): string =>
  VISUAL_COLORS[visualMarkOf(role, roles)] ?? NEUTRAL_COLOR

export interface SubagentSpec {
  id: string
  parentId: string | null
  depth: number
  origin: string
  role: string
  authority: string
  meta: { displayName: string; visualMark: string }
}

export interface SafeSpec extends SubagentSpec {
  readOnly: boolean
  degraded: boolean
}

export interface IdentityInput {
  id?: string
  name?: string
  parentId?: unknown
  parent_session_id?: unknown
  governance_type?: unknown
  governanceType?: unknown
  source?: unknown
  kind?: unknown
  role?: unknown
  authority?: unknown
  origin?: unknown
}

const axesFromRecord = (data: Record<string, unknown>): { origin: unknown; role: unknown; authority: unknown } => {
  // 2026-11-16：族判定按身份，不按派发路径。显式 governance_type 最优先——
  // task 拉起的 GN-004 同时带 source=delegation/role=worker 时，不得被 role/source 覆盖。
  const gov = normalizeAgentKey(data.governance_type ?? data.governanceType)
  if (gov && GOV_TYPE_TO_AXES[gov]) return { ...GOV_TYPE_TO_AXES[gov] }
  if (data.role || data.authority) {
    return { origin: data.origin ?? 'unknown', role: data.role ?? 'unknown', authority: data.authority ?? 'unknown' }
  }
  const kind = data.kind
  if (typeof kind === 'string' && LEGACY_KIND_TO_AXES[kind]) return { ...LEGACY_KIND_TO_AXES[kind] }
  const source = typeof data.source === 'string' ? data.source : ''
  if (source === 'delegation') return { ...LEGACY_KIND_TO_AXES.task }
  if (source === 'governance') return { ...LEGACY_KIND_TO_AXES.governance }
  return { origin: 'unknown', role: 'unknown', authority: 'unknown' }
}

export const safeResolve = (record: unknown, model?: ModelOverrides): SafeSpec => {
  const m = mergeModel(model)
  let degraded = false
  const data: Record<string, unknown> = record && typeof record === 'object' && !Array.isArray(record)
    ? (record as Record<string, unknown>)
    : {}
  if (data !== record) degraded = true

  let axes = { origin: 'unknown', role: 'unknown', authority: 'unknown' } as {
    origin: unknown
    role: unknown
    authority: unknown
  }
  try {
    axes = axesFromRecord(data)
  } catch {
    degraded = true
  }
  if (!(isKnownOrigin(axes.origin, m) && isKnownRole(axes.role, m) && isKnownAuthority(axes.authority, m))) {
    axes = { origin: 'unknown', role: 'unknown', authority: 'unknown' }
    degraded = true
  }
  if (!isLegalCombination(axes.origin, axes.role, axes.authority, m.legal)) {
    axes = { origin: 'unknown', role: 'unknown', authority: 'unknown' }
    degraded = true
  }

  let id = typeof data.id === 'string' ? (data.id as string) : ''
  if (!id) degraded = true

  const parentRaw = data.parentId ?? data.parent_session_id
  let parentId: string | null
  if (parentRaw === null || parentRaw === undefined) {
    parentId = null
  } else if (typeof parentRaw === 'string' && parentRaw.trim() !== '') {
    parentId = parentRaw
  } else {
    parentId = null
    degraded = true
  }

  if (axes.role === 'unknown' || axes.authority === 'unknown' || axes.origin === 'unknown') degraded = true

  const meta = deriveMeta(axes.role as string, axes.authority as string, m.roles)
  const name = data.name
  if (typeof name === 'string' && name) meta.displayName = name

  return {
    id,
    parentId,
    depth: typeof data.depth === 'number' ? (data.depth as number) : parentId === null ? 0 : 1,
    origin: axes.origin as string,
    role: axes.role as string,
    authority: axes.authority as string,
    meta,
    readOnly: degraded,
    degraded
  }
}

export const resolveIdentity = (input: IdentityInput, model?: ModelOverrides): SafeSpec =>
  safeResolve(input as Record<string, unknown>, model)

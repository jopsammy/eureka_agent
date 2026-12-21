/**
 * 渲染侧子会话四轴语义模型（SubagentSpec）——f14 SB1 / E53。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话四轴语义模型.md
 * 依据：plans/01 §1/§2/§2.3/§2.4/§2.5/§9/§11；spec §四 I10/I11/I12 + M1/M2/M3；§五 IV2。
 * 契约唯一真相源：public/config_template/subagent_role_registry.schema.json（SB0① 冻结，**只读消费**）。
 *
 * 设计：
 * - 四个正交维度：origin / role / authority / depth；三轴**封闭枚举**（取值必须来自注册表）；
 * - 非法值 **fail-loud**（写路径抛 SubagentSpecError）；未知/畸形 **读路径降级**（safeResolve → 中性 unknown + readOnly）；
 * - **unknown 是一等值且语义真空**：中性视觉、无治理权限、显式「未知」标记，禁止冒充已知类别；
 * - 四层访问口：呈现（deriveMeta）/ 门控（isLegalCombination）/ 审计（auditRecord）/ 聚合（aggregateKey）；
 * - **元规则**：新增 role = 纯数据（内嵌注册表 + 契约硬清单同步）；**判定代码 diff 为空**。
 *
 * 信封最小化（M1/M3）：四轴/meta **不内联进事件信封**；本模块为静态小表（模块加载期一次求值），
 * 运行期仅 O(1) 查表、零 I/O。`toLegacyWire` 只投影不可派生字段（name/kind）。
 *
 * ⚠️ 内嵌表 = 契约 defaults 段的镜像；漂移由用例 `subagentSpec.test.ts` 离线守护（I12：禁进运行期热路径）。
 */

export class SubagentSpecError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'SubagentSpecError'
  }
}

export interface RoleEntry {
  visualMark: string
  defaultAuthority: string
  allowedOrigins: string[]
  description: string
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

/** 内嵌注册表（镜像契约 defaults.roles；漂移由离线用例守护）。 */
export const ROLES: Record<string, RoleEntry> = {
  worker: {
    visualMark: 'mark:worker',
    defaultAuthority: 'none',
    allowedOrigins: ['subagent', 'internal', 'channel'],
    description:
      'worker：执行族子会话，仅执行派发任务，无任何裁决权（defaultAuthority=none）。允许的派发来源为 subagent / internal / channel；不得作为治理审查或契约写入节点。'
  },
  governor: {
    visualMark: 'mark:governor',
    defaultAuthority: 'advisory',
    allowedOrigins: ['governance'],
    description: 'governor：治理族子会话（如 Homura 写锚点），具备 advisory 建议权；仅允许 governance origin 派发。'
  },
  reviewer: {
    visualMark: 'mark:reviewer',
    defaultAuthority: 'advisory',
    allowedOrigins: ['governance'],
    description:
      'reviewer：治理审查族子会话（如 GN-004），默认 advisory；经合法组合可升为 adjudicative 强审查。仅允许 governance origin 派发，禁止 user origin 充当治理审查节点。'
  },
  authorizer: {
    visualMark: 'mark:authorizer',
    defaultAuthority: 'contract-writer',
    allowedOrigins: ['governance'],
    description: 'authorizer：契约写入族子会话（如 Geass），具备 contract-writer 契约写入权；仅允许 governance origin 派发。'
  },
  recorder: {
    visualMark: 'mark:recorder',
    defaultAuthority: 'read',
    allowedOrigins: ['governance', 'subagent'],
    description: 'recorder：记录族子会话，具备 read 读取权，用于锚点/日志落盘；允许 governance / subagent origin 派发。'
  },
  explorer: {
    visualMark: 'mark:explorer',
    defaultAuthority: 'none',
    allowedOrigins: ['subagent', 'internal'],
    description: 'explorer：探索族子会话，无裁决权（defaultAuthority=none），用于侦察/信息收集；允许 subagent / internal origin 派发。'
  },
  unknown: {
    visualMark: 'mark:neutral',
    defaultAuthority: 'unknown',
    allowedOrigins: ['user', 'subagent', 'governance', 'channel', 'internal', 'unknown'],
    description:
      'unknown：语义真空——不享治理视觉与权限（visualMark 为中性/未知标记，defaultAuthority=unknown）；覆盖全部来源仅表示「可被接收登记」，不代表其获得任何角色权限；禁止将 unknown 默认冒充为已知类别。'
  }
}

/** 合法组合矩阵（镜像契约 defaults.legalCombinations）。 */
export const LEGAL_COMBINATIONS: LegalCombination[] = [
  { origin: 'governance', role: 'reviewer', authority: 'advisory', description: '弱治理审查（advisory 建议权）。' },
  { origin: 'governance', role: 'reviewer', authority: 'adjudicative', description: 'GN-004 式强治理审查（adjudicative 裁决权）。' },
  { origin: 'governance', role: 'governor', authority: 'advisory', description: 'Homura 写锚点（advisory）。' },
  { origin: 'governance', role: 'authorizer', authority: 'contract-writer', description: 'Geass 写契约（contract-writer）。' },
  { origin: 'subagent', role: 'worker', authority: 'none', description: '子会话派发执行 worker（无裁决权）。' }
]

export const AUTHORITIES: string[] = ['none', 'read', 'advisory', 'adjudicative', 'contract-writer', 'unknown']
export const ORIGINS: string[] = ['user', 'subagent', 'governance', 'channel', 'internal', 'unknown']

// ---- 遗留迁移表（plans/01 §9 的唯一落点；判定改查此表，name 仅作 displayName） ----
export const LEGACY_KIND_TO_AXES: Record<string, { origin: string; role: string; authority: string }> = {
  task: { origin: 'subagent', role: 'worker', authority: 'none' },
  governance: { origin: 'governance', role: 'governor', authority: 'advisory' },
  authority: { origin: 'governance', role: 'authorizer', authority: 'contract-writer' },
  independent: { origin: 'governance', role: 'reviewer', authority: 'adjudicative' },
  unknown: { origin: 'unknown', role: 'unknown', authority: 'unknown' }
}

export const SOURCE_TO_ORIGIN: Record<string, string> = {
  user: 'user',
  delegation: 'subagent',
  governance: 'governance',
  channel: 'channel',
  'test-bridge': 'internal'
}

const GOV_TYPE_TO_AXES: Record<string, { origin: string; role: string; authority: string }> = {
  homura: { origin: 'governance', role: 'governor', authority: 'advisory' },
  gn004: { origin: 'governance', role: 'reviewer', authority: 'advisory' },
  geass: { origin: 'governance', role: 'authorizer', authority: 'contract-writer' }
}

const ROLE_TO_KIND: Record<string, string> = {
  governor: 'governance',
  reviewer: 'independent',
  authorizer: 'authority',
  worker: 'task',
  explorer: 'task',
  recorder: 'review',
  unknown: 'unknown'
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

// ---- 视觉标记 → 颜色（呈现层唯一取色口；禁止渲染层就地硬编码 role 视觉） ----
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

/** 键归一（R3-2 治理族归一复用；仅可见性加性导出，行为零变化）。 */
export const normalizeAgentKey = (v: unknown): string =>
  typeof v === 'string' ? v.trim().toLowerCase().replace(/[^a-z0-9]/g, '') : ''

// ============ 轴封闭性 ============

export const isKnownRole = (role: unknown, model?: ModelOverrides): boolean =>
  typeof role === 'string' && Object.prototype.hasOwnProperty.call(mergeModel(model).roles, role)

export const isKnownOrigin = (origin: unknown, model?: ModelOverrides): boolean =>
  typeof origin === 'string' && mergeModel(model).origins.includes(origin)

export const isKnownAuthority = (authority: unknown, model?: ModelOverrides): boolean =>
  typeof authority === 'string' && mergeModel(model).authorities.includes(authority)

/** 门控层：合法组合矩阵求值（放行/拒绝）。unknown 为语义真空，属可接收登记的降级态。 */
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

// ============ 四层访问口 ============

/** 呈现层：role×authority 查表派生 { displayName, visualMark }。 */
export const deriveMeta = (
  role: string,
  authority: string,
  roles?: Record<string, RoleEntry>
): { displayName: string; visualMark: string } => {
  const table = roles ?? DEFAULT_MODEL_DATA.roles
  const entry = table[role]
  if (!entry) throw new SubagentSpecError(`deriveMeta: 未登记 role=${role}`)
  if (role === 'unknown') return { displayName: '未知子会话', visualMark: entry.visualMark }
  const knownAuth = (authority ?? '') !== '' 
  return {
    displayName: knownAuth && authority !== entry.defaultAuthority ? `${role}·${authority}` : role,
    visualMark: entry.visualMark
  }
}

/** 呈现层：role → 视觉标记 token。 */
export const visualMarkOf = (role: string, roles?: Record<string, RoleEntry>): string =>
  (roles ?? DEFAULT_MODEL_DATA.roles)[role]?.visualMark ?? 'mark:neutral'

/** 呈现层：role → 颜色（非法/未知一律中性，不得冒充治理琥珀）。 */
export const colorForRole = (role: string, roles?: Record<string, RoleEntry>): string =>
  VISUAL_COLORS[visualMarkOf(role, roles)] ?? NEUTRAL_COLOR

/** 治理族判定（数据驱动：allowedOrigins 含 governance；unknown 恒为非治理）。 */
export const isGovernanceRole = (role: string, roles?: Record<string, RoleEntry>): boolean => {
  if (role === 'unknown') return false
  const entry = (roles ?? DEFAULT_MODEL_DATA.roles)[role]
  return !!entry && Array.isArray(entry.allowedOrigins) && entry.allowedOrigins.includes('governance')
}

/** 门控层：authority → 默认请示路由（仅定默认，不构成禁止；路由引擎归 E58）。 */
export const authorityRoute = (authority: string): string => {
  if (authority === 'adjudicative' || authority === 'contract-writer') return 'escalate_root'
  if (authority === 'advisory') return 'escalate_one'
  return 'local'
}

export const isReadOnlyAuthority = (authority: string): boolean =>
  authority === 'unknown' || authority === 'none' || authority === 'read'

/** 审计层：审计投影（四轴 + depth 全部来自注册表派生，无 name 判类）。 */
export const auditRecord = (spec: SubagentSpec): Record<string, unknown> => ({
  sessionId: spec.id,
  origin: spec.origin,
  role: spec.role,
  authority: spec.authority,
  depth: spec.depth
})

/** 聚合层：按 role 聚合的桶键。 */
export const aggregateKey = (spec: Pick<SubagentSpec, 'role'>): string => spec.role || 'unknown'

// ============ 写路径（fail-loud） ============

export interface SubagentSpec {
  id: string
  parentId: string | null
  depth: number
  origin: string
  role: string
  authority: string
  meta: { displayName: string; visualMark: string }
}

export interface BuildSpecInput {
  id: string
  parentId: string | null
  origin: string
  role: string
  authority: string
  depth?: number
}

export const buildSpec = (input: BuildSpecInput, model?: ModelOverrides): SubagentSpec => {
  const m = mergeModel(model)
  if (typeof input.id !== 'string' || !input.id) throw new SubagentSpecError('buildSpec: id 必须为非空字符串')
  if (input.parentId !== null && typeof input.parentId !== 'string')
    throw new SubagentSpecError('buildSpec: parentId 必须为字符串或 null')
  if (!isKnownOrigin(input.origin, m)) throw new SubagentSpecError(`buildSpec: 非法 origin=${input.origin}`)
  if (!isKnownRole(input.role, m)) throw new SubagentSpecError(`buildSpec: 非法 role=${input.role}`)
  if (!isKnownAuthority(input.authority, m)) throw new SubagentSpecError(`buildSpec: 非法 authority=${input.authority}`)
  if (!isLegalCombination(input.origin, input.role, input.authority, m.legal))
    throw new SubagentSpecError(
      `buildSpec: 未登记/越权组合 (${input.origin}, ${input.role}, ${input.authority})`
    )
  const depth =
    typeof input.depth === 'number' && input.depth >= 0 ? input.depth : input.parentId === null ? 0 : 1
  return {
    id: input.id,
    parentId: input.parentId,
    depth,
    origin: input.origin,
    role: input.role,
    authority: input.authority,
    meta: deriveMeta(input.role, input.authority, m.roles)
  }
}

// ============ 读路径（降级：unknown 显式标记；绝不硬失败、绝不冒充） ============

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
  /** f14 SB6 / E46：登记来源轴（sessions 表 source）——task 委派 = worker；治理族 = 治理原语。 */
  source?: unknown
  kind?: unknown
  role?: unknown
  authority?: unknown
  origin?: unknown
}

const axesFromRecord = (data: Record<string, unknown>): { origin: unknown; role: unknown; authority: unknown } => {
  if (data.role || data.authority) {
    return { origin: data.origin ?? 'unknown', role: data.role ?? 'unknown', authority: data.authority ?? 'unknown' }
  }
  const gov = normalizeAgentKey(data.governance_type ?? data.governanceType)
  if (gov && GOV_TYPE_TO_AXES[gov]) return { ...GOV_TYPE_TO_AXES[gov] }
  const kind = data.kind
  if (typeof kind === 'string' && LEGACY_KIND_TO_AXES[kind]) return { ...LEGACY_KIND_TO_AXES[kind] }
  // f14 SB6 / E46：source 轴 → role（数据驱动映射表，非 name/kind 字面量判类）。
  // sessions 表子行携带 source（主进程 listChildSessions：task 子行 = delegation / 治理子行 = governance）。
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
    degraded = true // 畸形 parentId：显式降级（不得静默挂根）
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

/** 读路径身份解析（容错，永不抛）：显式四轴 > governance_type > legacy kind > unknown。name 仅 displayName。 */
export const resolveIdentity = (input: IdentityInput, model?: ModelOverrides): SafeSpec =>
  safeResolve(input as Record<string, unknown>, model)

// ============ IV2 归属唯一 ============

export const ownershipOk = (spec: unknown, model?: ModelOverrides): [boolean, string[]] => {
  const m = mergeModel(model)
  const reasons: string[] = []
  if (!spec || typeof spec !== 'object') return [false, ['spec 非对象']]
  const s = spec as Record<string, unknown>
  if (typeof s.id !== 'string' || !s.id) reasons.push('id 为空')
  if (!('parentId' in s)) reasons.push('parentId 键缺失')
  const axes: Array<[string, string[]]> = [
    ['origin', m.origins],
    ['role', Object.keys(m.roles)],
    ['authority', m.authorities]
  ]
  for (const [axis, known] of axes) {
    const v = s[axis]
    if (typeof v !== 'string' || !v) reasons.push(`${axis} 为空`)
    else if (!known.includes(v)) reasons.push(`${axis} 非法:${v}`)
    else if (v === 'unknown') reasons.push(`${axis} 未归属(unknown)`)
  }
  return [reasons.length === 0, reasons]
}

// ============ 遗留迁移 ============

export const resolveLegacyKind = (kind: unknown): { origin: string; role: string; authority: string } => {
  if (typeof kind !== 'string' || !LEGACY_KIND_TO_AXES[kind])
    throw new SubagentSpecError(`未登记的遗留 kind=${String(kind)}（fail-loud，禁止静默兜底）`)
  return { ...LEGACY_KIND_TO_AXES[kind] }
}

export const legacyKindFor = (origin: unknown, role: unknown, authority: unknown): string => {
  for (const [kind, ax] of Object.entries(LEGACY_KIND_TO_AXES)) {
    if (ax.origin === origin && ax.role === role && ax.authority === authority) return kind
  }
  return ROLE_TO_KIND[typeof role === 'string' ? role : ''] ?? 'unknown'
}

export const resolveOrigin = (source: unknown): string => {
  if (typeof source === 'string' && source in SOURCE_TO_ORIGIN) return SOURCE_TO_ORIGIN[source]
  if (typeof source === 'string' && ORIGINS.includes(source)) return source
  throw new SubagentSpecError(`未登记的来源 source=${String(source)}（fail-loud）`)
}

// ============ 信封最小化：legacy 投影 ============

export const toLegacyWire = (spec: Pick<SubagentSpec, 'origin' | 'role' | 'authority' | 'meta'>, name?: string): {
  name: string
  kind: string
} => ({
  name: name ?? spec.meta?.displayName ?? '',
  kind: legacyKindFor(spec.origin, spec.role, spec.authority)
})

// ============ 委派视图投影（呈现层：身份查表，缺省中性 unknown） ============

export interface DelegatedView {
  childSessionId: string
  ref: string
  name: string
  kind: string
  status: string
  /** F20 批 4 P2'（2026-10-06）：中止细分透传（f8 中止副标同源字段）——子视图
   * 终态徽章区分「已中止（human_aborted）」与「执行失败（error）」。 */
  failureReason?: 'error' | 'human_aborted'
}

export const toDelegatedView = (block: {
  childSessionId?: string | null
  ref: string
  subagent?: { name?: string; kind?: string } | null
  status: string
  failureReason?: 'error' | 'human_aborted'
}): DelegatedView => {
  const identity = safeResolve({ name: block.subagent?.name, kind: block.subagent?.kind })
  return {
    childSessionId: block.childSessionId ?? '',
    ref: block.ref,
    name: identity.meta.displayName || '未知子会话',
    kind: legacyKindFor(identity.origin, identity.role, identity.authority),
    status: block.status,
    failureReason: block.failureReason
  }
}

/** 呈现层：legacy kind → 颜色（经注册表查表；非法 = 中性，不得冒充治理琥珀）。 */
export const getSubagentKindColor = (kind: string | undefined): string => {
  if (!kind) return NEUTRAL_COLOR
  try {
    return colorForRole(resolveLegacyKind(kind).role)
  } catch {
    return NEUTRAL_COLOR
  }
}

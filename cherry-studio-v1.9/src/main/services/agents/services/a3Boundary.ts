// A3 资源边界声明层（TS 版，与 modules/模块3_控制面闸门/a3_declaration.py 同构）。
//
// 定位：S1 过渡态——治理层（Python U1/U3/A3）与 Cherry 表现层桥接（TS）尚无
// runtime 进程通道，本文件在桥接侧以配置驱动声明层实现 A3 判定（glob 匹配 +
// deny > ask > allow），声明数组与 Python DEFAULT_DECLARATIONS 同构且可扩展
// （新增条目不改匹配代码）。
//
// 契约来源：public/config_template/resource_boundary_declaration.schema.json
// 匹配语义：`*` 单层不跨 `/`，`**` 跨多层（与核 permission 三元组 wildcard 一致）。

export type BoundaryEffect = 'allow' | 'ask' | 'deny'

/** 单条资源边界声明：{agent, action, resource, effect} 四元组。 */
export interface BoundaryDeclaration {
  agent: string
  action: string
  resource: string
  effect: BoundaryEffect
}

/** 内置默认声明（与 Python a3_declaration.DEFAULT_DECLARATIONS 27 条逐条同序同构）。 */
export const DEFAULT_DECLARATIONS: BoundaryDeclaration[] = [
  // ---- 写权独占：public 契约归 Geass（其余 deny）----
  { agent: 'Geass', action: 'write', resource: 'public/**', effect: 'allow' },
  { agent: '*', action: 'write', resource: 'public/**', effect: 'deny' },
  // ---- 写权独占：.anchors 状态归 Homura（其余 deny）----
  { agent: 'Homura', action: 'write', resource: '.anchors/**', effect: 'allow' },
  { agent: '*', action: 'write', resource: '.anchors/**', effect: 'deny' },
  // ---- GN-004 能力面：读 / run 全域 allow ----
  { agent: 'GN-004', action: 'read', resource: '*', effect: 'allow' },
  { agent: 'GN-004', action: 'run', resource: '*', effect: 'allow' },
  // ---- GN-004 写面平齐：sandbox allow，sandbox/public 与 public 同构受治 deny ----
  { agent: 'GN-004', action: 'write', resource: 'sandbox/**', effect: 'allow' },
  { agent: 'GN-004', action: 'write', resource: 'sandbox/public/**', effect: 'deny' },
  // ---- run 词法级拦截：受保护路径 token 命中即 deny ----
  { agent: '*', action: 'run', resource: 'public/**', effect: 'deny' },
  { agent: '*', action: 'run', resource: '.anchors/**', effect: 'deny' },
  { agent: '*', action: 'run', resource: 'sandbox/public/**', effect: 'deny' },
  // ---- run 属主例外（组内 deny 优先：属主越域红线仍被拦）----
  { agent: 'Geass', action: 'run', resource: '*', effect: 'allow' },
  { agent: 'Geass', action: 'run', resource: '.anchors/**', effect: 'deny' },
  { agent: 'Homura', action: 'run', resource: '*', effect: 'allow' },
  { agent: 'Homura', action: 'run', resource: 'public/**', effect: 'deny' },
  { agent: 'Homura', action: 'run', resource: 'sandbox/public/**', effect: 'deny' },
  // ---- GN-004 run 红线（压过同组 run * allow）----
  { agent: 'GN-004', action: 'run', resource: 'public/**', effect: 'deny' },
  { agent: 'GN-004', action: 'run', resource: '.anchors/**', effect: 'deny' },
  { agent: 'GN-004', action: 'run', resource: 'sandbox/public/**', effect: 'deny' },
  // ---- sandbox/public 写权独占 Geass（与 public 同构受治）----
  { agent: 'Geass', action: 'write', resource: 'sandbox/public/**', effect: 'allow' },
  { agent: '*', action: 'write', resource: 'sandbox/public/**', effect: 'deny' },
  // ---- delete 红线（属主例外与写权独占同构）----
  { agent: '*', action: 'delete', resource: 'public/**', effect: 'deny' },
  { agent: '*', action: 'delete', resource: '.anchors/**', effect: 'deny' },
  { agent: '*', action: 'delete', resource: 'sandbox/public/**', effect: 'deny' },
  { agent: 'Geass', action: 'delete', resource: 'public/**', effect: 'allow' },
  { agent: 'Geass', action: 'delete', resource: 'sandbox/public/**', effect: 'allow' },
  { agent: 'Homura', action: 'delete', resource: '.anchors/**', effect: 'allow' }
]

// 核工具动作名 → 声明层动作词表（read/write/delete/run）的别名映射（2026-08-14
// 缺口修复）：opencode 核 permission 的 action 是工具名（bash/edit），声明层用
// 语义动作（run/write）——不归一化则 bash 绕过 write/edit 拦截（Case 4 红线）。
// 与 Python u3_control_plane_gate._ACTION_ALIASES 同构。edit→write、bash→run
// 由归一化覆盖 legacy 核工具名，canonical 27 条无需额外 edit 条目。
const ACTION_ALIASES: Record<string, string> = {
  bash: 'run',
  edit: 'write', // 对齐 Python _ACTION_ALIASES：Write 新建=write / 已有文件=edit（S1 实测）→ 统一 write
  create: 'write',
  mkdir: 'write',
  rename: 'write',
  chmod: 'write',
  move: 'write',
  cp: 'write',
  mv: 'write',
  delete: 'delete'
}

/** 核工具动作名归一化到声明词表；未映射的（read/glob/grep/webfetch 等）原样返回。 */
export function normalizeAction(action: string): string {
  return ACTION_ALIASES[action] ?? action
}

/** 剥离当前工程根前缀（env `EUREKA_PROJECT_ROOT`，大小写不敏感；不写死盘符）。 */
function stripProjectRootPrefix(value: string): string {
  const root = (process.env.EUREKA_PROJECT_ROOT ?? '').trim()
  if (!root) return value
  const normalizedRoot = root.replace(/\\/g, '/').replace(/\/+$/, '')
  if (!normalizedRoot) return value
  if (value.toLowerCase().startsWith(`${normalizedRoot.toLowerCase()}/`)) {
    return value.slice(normalizedRoot.length + 1)
  }
  return value
}

/**
 * 资源路径归一化：反斜杠→正斜杠、剥离当前工程根前缀与 ./。
 * 修复 S3a 绝对路径绕过缺口（2026-08-14 会话实证）：核 permission 的 resource
 * 可为绝对路径，不剥离则声明层 `public/**` 不命中 → 透传 allow → 真实契约被
 * 直接改写。与 Python u3._normalize_resource 同构。
 */
export function normalizeResource(resource: string): string {
  let res = String(resource ?? '').replace(/\\/g, '/')
  res = stripProjectRootPrefix(res)
  if (res.startsWith('./')) res = res.slice(2)
  return res
}

// 与 U3 求值层一致的声明效果优先级（deny > ask > allow）
const EFFECT_PRIORITY: Record<BoundaryEffect, number> = { deny: 3, ask: 2, allow: 1 }

/** 将 glob 模式（* 单层 / ** 多层 / ? 单字符）编译为正则。 */
function compileGlob(pattern: string): RegExp {
  let re = ''
  for (let i = 0; i < pattern.length; i++) {
    const ch = pattern[i]
    if (ch === '*') {
      if (pattern[i + 1] === '*') {
        re += '(?:.*)' // ** 跨多层
        i++
        continue
      }
      re += '[^/]*' // * 单层
    } else if (ch === '?') {
      re += '[^/]'
    } else {
      re += ch.replace(/[.*+?^${}()|[\]\\]/g, '\\$&')
    }
  }
  return new RegExp(`^${re}$`)
}

/**
 * 词法级切分 bash 命令文本为候选路径 token（S3a Task 2.4 bash run 拦截）。
 *
 * 按空白/引号/反引号/管道/逻辑连接符/重定向符切分并去包裹引号，只做词法
 * 切分、不做语义理解——命令文本含受保护路径 token 时由声明层资源 glob 命中
 * 即触发（六稿：A3 只做路径匹配，不做语义比对）。
 */
export function splitRunCommandTokens(command: string): string[] {
  const tokens = command.match(/[^\s"'`;&|()<>]+/g) ?? []
  const result: string[] = []
  for (const token of tokens) {
    const stripped = token.replace(/^['"`]+|['"`]+$/g, '')
    if (stripped.length > 0) result.push(stripped)
  }
  return result
}

interface Matcher {
  actionRe: RegExp
  resourceRe: RegExp
  effect: BoundaryEffect
}

/** 单 agent 组声明集：agent 匹配 + 组内 action/resource glob 匹配，返回最高优先级 effect。 */
class AgentRuleset {
  private readonly agentRe: RegExp
  private readonly matchers: Matcher[]

  constructor(agentPattern: string, declarations: BoundaryDeclaration[]) {
    this.agentRe = compileGlob(agentPattern)
    this.matchers = declarations.map((d) => ({
      actionRe: compileGlob(d.action),
      resourceRe: compileGlob(d.resource),
      effect: d.effect
    }))
  }

  matches(agent: string): boolean {
    return this.agentRe.test(agent)
  }

  /** 组内 action/resource 匹配，返回命中的最高优先级 effect；未命中返回 undefined。
   *
   * run 动作（bash 命令文本）走词法级拦截：命令文本切分为候选路径 token，
   * 任一 token 命中声明的资源模式即命中（S3a Task 2.4 / spec §五-6）；其余
   * 动作保持整段 resource 串 glob 匹配。
   */
  matchGroup(action: string, resource: string): BoundaryEffect | undefined {
    // 归一化（单一真相源 normalizeResource/normalizeAction）：绝对路径剥离项目根
    // 前缀、bash→run——修复绝对路径绕过 + bash 拦截失效（与 Python 同构）。
    const normalizedAction = normalizeAction(action)
    const normalizedResource = normalizeResource(resource)
    const candidates =
      normalizedAction === 'run' ? splitRunCommandTokens(normalizedResource).map(normalizeResource) : [normalizedResource]
    let best: BoundaryEffect | undefined
    let bestPriority = 0
    for (const m of this.matchers) {
      if (!m.actionRe.test(normalizedAction)) continue
      for (const candidate of candidates) {
        if (m.resourceRe.test(candidate)) {
          const priority = EFFECT_PRIORITY[m.effect]
          if (priority > bestPriority) {
            best = m.effect
            bestPriority = priority
          }
        }
      }
    }
    return best
  }
}

/** A3 资源边界复合规则：具体 agent 组优先，* 兜底组次之（与 Python A3BoundaryRuleset 同构）。 */
class BoundaryRuleset {
  constructor(
    private readonly specific: AgentRuleset[],
    private readonly fallback: AgentRuleset | undefined
  ) {}

  decide(agent: string, action: string, resource: string): BoundaryEffect | undefined {
    // 具体 agent 组：任一命中即返回组内最高 effect（具体 agent 优先于 * 兜底）
    let best: BoundaryEffect | undefined
    let bestPriority = 0
    for (const ruleset of this.specific) {
      if (!ruleset.matches(agent)) continue
      const outcome = ruleset.matchGroup(action, resource)
      if (outcome !== undefined) {
        const priority = EFFECT_PRIORITY[outcome]
        if (priority > bestPriority) {
          best = outcome
          bestPriority = priority
        }
      }
    }
    if (best !== undefined) return best
    // 具体组均未命中 → 回落 * 兜底组
    if (this.fallback !== undefined && this.fallback.matches(agent)) {
      return this.fallback.matchGroup(action, resource)
    }
    return undefined // 无声明命中 → 由调用方走透传档
  }
}

/** 编译声明数组为 A3 复合规则（同 agent 值合并一组，agent="*" 单独成兜底组）。 */
export function compileDeclarations(declarations: BoundaryDeclaration[]): BoundaryRuleset {
  const groups = new Map<string, BoundaryDeclaration[]>()
  for (const decl of declarations) {
    const list = groups.get(decl.agent)
    if (list) list.push(decl)
    else groups.set(decl.agent, [decl])
  }
  const specific: AgentRuleset[] = []
  let fallback: AgentRuleset | undefined
  for (const [agent, decls] of groups) {
    const ruleset = new AgentRuleset(agent, decls)
    if (agent === '*') fallback = ruleset
    else specific.push(ruleset)
  }
  return new BoundaryRuleset(specific, fallback)
}

const defaultRuleset = compileDeclarations(DEFAULT_DECLARATIONS)

/**
 * A3 资源边界裁决：对动作上下文做声明层判定。
 *
 * @param agent   执行 agent 名（用户 agent 回落 * 兜底组）
 * @param action  核 permission action（如 write / read / delete / run）
 * @param resource 资源路径（POSIX 风格，调用方负责反斜杠归一化）
 * @returns 命中的最高优先级 effect（deny / ask / allow）；无声明命中返回 undefined
 *          （由调用方走透传档 allow）。
 */
export function evaluateBoundary(agent: string, action: string, resource: string): BoundaryEffect | undefined {
  return defaultRuleset.decide(agent, action, resource)
}

// ---- A5 拒绝理由分类登记表（S3a Task 4，与 Python rejection_classifier.py 同构） ----
//
// 拒绝不是单一事件——不同拒绝源给 agent 的反馈不同（六稿 §5.2 补注分类骨架）。
// 本登记表为数据驱动扩展点：新增拒绝源只需 registerRejectionSource 追加一条，
// 不改 evaluate/匹配代码（spec §五-4）；反馈组装为模板驱动（buildDenyFeedback），
// 绝不允许 "unknown errors" 类无语义反馈（红线 4）。Homura/Geass 独占裁决为
// 显式源（F-4 归属 + BlockedError 载体）：由 deny 路径调用方明确识别独占裁决时
// 显式指定 sourceKey；自动归类（classifyDeniedContext）回落外部约束 A3
// （spec Case 3：subagent 直写 public 的反馈语义 = 外部约束 A3 带理由继续判断）。

export interface RejectionSourceEntry {
  /** 拒绝源唯一分类键 */
  sourceKey: string
  /** 拒绝类别（mechanical/os_permission/external_a3/governance） */
  category: string
  /** 内核载体（ToolFailure / CorrectedError.feedback / DeclinedError / BlockedError） */
  kernelCarrier: string
  /** 拒绝源人类可读标签（含独占裁决归属，落 U1 rationale） */
  sourceLabel: string
  /** 反馈模板（{reason}/{resources} 占位符；必含治理语义） */
  feedbackTemplate: string
  /** 自动归类谓词（命中即归入该源）；缺省为显式调用专用源 */
  match?: (agent: string, action: string, resource: string) => boolean
  /** 兜底源标记：仅无具体源命中时使用（如 A3 外部约束） */
  fallback?: boolean
}

export const REJECTION_SOURCE_REGISTRY: RejectionSourceEntry[] = [
  {
    sourceKey: 'mechanical:tool_internal',
    category: 'mechanical',
    kernelCarrier: 'ToolFailure',
    sourceLabel: '机械约束（工具内部失败：输入不合法/stale content/schema 错误）',
    feedbackTemplate: '工具执行失败（机械约束：输入不合法/stale content/schema 错误）：{reason}',
    match: () => false, // 工具层内核承载（S1 不动），U3 求值路径不命中
    fallback: false
  },
  {
    sourceKey: 'os:filesystem_permission',
    category: 'os_permission',
    kernelCarrier: 'ToolFailure',
    sourceLabel: 'OS 权限（宿主文件系统/进程权限拒绝）',
    feedbackTemplate: '操作执行失败（OS 权限不足：宿主文件系统/进程权限拒绝）：{reason}',
    match: () => false, // 宿主层承载，U3 求值路径不命中
    fallback: false
  },
  {
    sourceKey: 'a3:resource_boundary',
    category: 'external_a3',
    kernelCarrier: 'CorrectedError.feedback',
    sourceLabel: '外部约束（A3 资源边界声明 deny，硬拒绝）',
    feedbackTemplate:
      '该操作被治理边界拒绝（你不能直接写受保护资源）：{resources}；请通过治理上交（governance_submit）机制发起契约变更/锚点写入，经人类裁决后由治理代理执行',
    match: () => true, // 兜底源：其余外部约束统一归此源（Case 3 反馈语义 = 带理由继续判断）
    fallback: true
  },
  {
    sourceKey: 'governance:ec7_human',
    category: 'governance',
    kernelCarrier: 'CorrectedError.feedback',
    sourceLabel: 'EC-7 人类裁决',
    feedbackTemplate: '该操作被治理性拒绝（EC-7 人类裁决）：{reason}；已停止等待，不再继续尝试',
    fallback: false // 显式调用源（人类裁决 deny），不经上下文自动归类
  },
  {
    sourceKey: 'governance:homura_exclusive',
    category: 'governance',
    kernelCarrier: 'BlockedError',
    sourceLabel: 'Homura 独占裁决（状态锚点写入权唯一归属 Homura）',
    feedbackTemplate:
      '该操作被治理性拒绝（Homura 独占裁决：状态锚点写入权唯一归属 Homura，非 Homura 不可写 .anchors）：{reason}；已停止等待，不再继续尝试',
    fallback: false // F-4 归属：由 deny 路径调用方显式指定（BlockedError 载体）
  },
  {
    sourceKey: 'governance:geass_exclusive',
    category: 'governance',
    kernelCarrier: 'BlockedError',
    sourceLabel: 'Geass 独占裁决（public 契约写入权唯一归属 Geass）',
    feedbackTemplate:
      '该操作被治理性拒绝（Geass 独占裁决：public 契约写入权唯一归属 Geass，非 Geass 不可写 public/）：{reason}；已停止等待，不再继续尝试',
    fallback: false // F-4 归属：由 deny 路径调用方显式指定（BlockedError 载体）
  }
]

const REJECTION_CATEGORY_LABELS: Record<string, string> = {
  mechanical: '机械约束',
  os_permission: 'OS 权限',
  external_a3: '外部约束',
  governance: '治理性拒绝'
}

/** 注册新的拒绝源分类（数据驱动扩展点：新增拒绝源仅追加一条，不改匹配代码）。
 *  类别必须已定义、模板必须携带治理语义（红线 4）、sourceKey 不得重复。 */
export function registerRejectionSource(entry: RejectionSourceEntry): void {
  if (!entry?.sourceKey || !entry.category || !entry.sourceLabel || !entry.feedbackTemplate) {
    throw new Error(`拒绝源登记缺少必填字段：${JSON.stringify(entry)}`)
  }
  if (!REJECTION_CATEGORY_LABELS[entry.category]) {
    throw new Error(`拒绝源 ${entry.sourceKey} 的类别 ${entry.category} 未定义`)
  }
  if (REJECTION_SOURCE_REGISTRY.some((s) => s.sourceKey === entry.sourceKey)) {
    throw new Error(`拒绝源分类重复登记被拒绝：${entry.sourceKey}`)
  }
  const lowered = entry.feedbackTemplate.toLowerCase()
  if (lowered.includes('unknown errors') || lowered.includes('unknown error')) {
    throw new Error(`拒绝源 ${entry.sourceKey} 的反馈模板含无语义文本（红线 4：禁止 unknown errors 类反馈）`)
  }
  REJECTION_SOURCE_REGISTRY.push(entry)
}

/** 查询拒绝源分类信息（未登记返回 undefined）。 */
export function findRejectionSource(sourceKey: string): RejectionSourceEntry | undefined {
  return REJECTION_SOURCE_REGISTRY.find((s) => s.sourceKey === sourceKey)
}

/** 自动归类被拒上下文 → sourceKey（两阶段：具体源优先，兜底源 A3 次之）。 */
export function classifyDeniedContext(agent: string, action: string, resource: string): string {
  for (const s of REJECTION_SOURCE_REGISTRY) {
    if (s.fallback || !s.match) continue
    if (s.match(agent, action, resource)) return s.sourceKey
  }
  for (const s of REJECTION_SOURCE_REGISTRY) {
    if (!s.fallback || !s.match) continue
    if (s.match(agent, action, resource)) return s.sourceKey
  }
  return 'a3:resource_boundary'
}

/** 按拒绝源分类组装反馈文本（模板驱动，无逐源 if；绝不含 "unknown errors"）。 */
export function buildDenyFeedback(sourceKey: string, reason: string, resources: string[]): string {
  const source = findRejectionSource(sourceKey)
  if (!source) {
    throw new Error(`拒绝源未登记分类：${sourceKey}（请先 registerRejectionSource 登记）`)
  }
  let text = source.feedbackTemplate.replace('{resources}', resources.join(', '))
  if (resources.length === 0) text = text.replace('：{resources}', '')
  if (reason) {
    text = text.replace('{reason}', reason)
  } else {
    text = text.replace('：{reason}', '').replace('{reason}', '')
  }
  return text
}

/** 生成 U1 rationale 分类标注文本（含独占裁决归属）。 */
export function describeRejectionClassification(sourceKey: string): string {
  const source = findRejectionSource(sourceKey)
  if (!source) {
    throw new Error(`拒绝源未登记分类：${sourceKey}`)
  }
  const categoryLabel = REJECTION_CATEGORY_LABELS[source.category] ?? source.category
  return `拒绝分类=${categoryLabel}；拒绝源=${source.sourceLabel}`
}

/**
 * 渲染侧子会话森林（SubagentForest）——f14 SB3 / E55 层级递归。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话层级递归.md
 * 依据：plans/01 §4.1（I3.1~I3.4）/§4.2（契约升级）/§5.5（可见性控制力）/§5.6（信封自动注入）；
 *       spec §五 IV3；冻结契约 public/schema/subagent/subagent_tree.schema.json（只读消费）。
 *
 * 定位（呈现数据源递归的落点）：现状委派数据源只一层 ⇒ 「运行树」第 2 层断链。本模块以
 * `{id, parentId}` 建森林，派生 depth/rootId/ancestors，并提供 `buildLayeredDelegation`
 * 把一层块列表升级为**按 depth 分层的子树**，供运行树逐层枚举。
 *
 * 复杂度纪律（M1/M3）：纯内存表 + 字典查表，运行期零 I/O、零新身份判定。
 */

export class SubagentTreeError extends Error {
  constructor(message: string) {
    super(message)
    this.name = 'SubagentTreeError'
  }
}

export interface TreeNodeInput {
  id: string
  parentId: string | null
  batchId?: string | null
  declaredDepth?: number
}

export interface TreeNode {
  id: string
  parentId: string | null
  depth: number
  rootId: string
  ancestors: string[]
  children: string[]
  batchId: string | null
}

export interface Visibility {
  downward: true
  upward: false
  sibling: false
}

export interface ForestDoc {
  nodes: TreeNode[]
  rootIds: string[]
  visibility: Visibility
}

export type InvariantId = 'I3.1' | 'I3.2' | 'I3.3' | 'I3.4'

export interface TreeIssue {
  invariant: InvariantId
  nodeId: string
  detail: string
}

export interface AuditEntry {
  actor: string
  target: string
  action: 'control' | 'observe'
  allowed: boolean
}

export interface Envelope {
  id: string
  parentId: string | null
  depth: number
  rootId: string
  ancestors: string[]
}

export interface SessionRingNode extends Envelope {
  kind: 'main' | 'child'
}

export interface LayeredDelegation {
  rootId: string
  byDepth: TreeNode[][]
  totalCount: number
}

/** 契约常量（冻结）：下向可见、上向不可见、旁系不可见。 */
export const FOREST_VISIBILITY: Visibility = { downward: true, upward: false, sibling: false }

/** soak L-BM（2026-12-05）：审计日志保留上限。旧实现只 push、仅 clear() 释放，
 * 长寿命实例在两次 clear 之间随鉴权/观测断言调用单调增长；此处保留最近 N 条。
 * 保持模块私有（不导出）以不改变 domain barrel 导出面（dist parity）。 */
const AUDIT_MAX = 1000

interface InternalNode {
  id: string
  parentId: string | null
  children: string[]
  batchId: string | null
  declaredDepth: number | null
}

const assertId = (id: unknown, where: string): string => {
  if (typeof id !== 'string' || id.length === 0) {
    throw new SubagentTreeError(`${where}: id 必须为非空字符串（实际=${String(id)}）`)
  }
  return id
}

export class SubagentForest {
  private readonly nodes = new Map<string, InternalNode>()
  private readonly audit: AuditEntry[] = []

  register(input: TreeNodeInput): TreeNode {
    const id = assertId(input?.id, 'register')
    const parentId = input.parentId ?? null
    if (parentId !== null && typeof parentId !== 'string') {
      throw new SubagentTreeError(`register(${id}): parentId 必须为字符串或 null`)
    }
    const declaredDepth = input.declaredDepth
    if (typeof declaredDepth === 'number' && declaredDepth < 0) {
      throw new SubagentTreeError(`register(${id}): declaredDepth 必须 >= 0`)
    }
    if (parentId === id) {
      throw new SubagentTreeError(`register(${id}): 自环（parentId == id）违背 I3.1 无环`)
    }
    if (parentId !== null && this.chainContains(parentId, id)) {
      throw new SubagentTreeError(`register(${id}): parentId=${parentId} 的祖先链含本节点，违背 I3.1 无环`)
    }
    if (parentId !== null && typeof declaredDepth === 'number') {
      const parent = this.nodes.get(parentId)
      if (parent) {
        const expected = this.depthOf(parentId) + 1
        if (declaredDepth !== expected) {
          throw new SubagentTreeError(
            `register(${id}): declaredDepth=${declaredDepth} != 父深度+1=${expected}，违背 I3.2 深度一致`
          )
        }
      }
    }

    const prev = this.nodes.get(id)
    if (prev && prev.parentId !== parentId) {
      const oldParent = prev.parentId !== null ? this.nodes.get(prev.parentId) : undefined
      if (oldParent) oldParent.children = oldParent.children.filter((c) => c !== id)
    }
    const node: InternalNode = {
      id,
      parentId,
      children: prev && prev.parentId === parentId ? prev.children : [],
      batchId: input.batchId ?? prev?.batchId ?? null,
      declaredDepth: typeof declaredDepth === 'number' ? declaredDepth : (prev?.declaredDepth ?? null)
    }
    this.nodes.set(id, node)
    if (parentId !== null) {
      const parent = this.nodes.get(parentId)
      if (parent && !parent.children.includes(id)) parent.children.push(id)
    }
    return this.describe(id)
  }

  unregister(id: string): void {
    const node = this.nodes.get(id)
    if (!node) return
    if (node.parentId !== null) {
      const parent = this.nodes.get(node.parentId)
      if (parent) parent.children = parent.children.filter((c) => c !== id)
    }
    for (const childId of [...node.children]) this.unregister(childId)
    this.nodes.delete(id)
  }

  has(id: string): boolean {
    return this.nodes.has(id)
  }

  size(): number {
    return this.nodes.size
  }

  clear(): void {
    this.nodes.clear()
    this.audit.length = 0
  }

  depthOf(id: string): number {
    const node = this.nodes.get(id)
    if (!node) return 0
    let depth = 0
    let cur: InternalNode | undefined = node
    const guard = new Set<string>()
    while (cur && cur.parentId !== null) {
      if (guard.has(cur.id)) break
      guard.add(cur.id)
      const parent: InternalNode | undefined = this.nodes.get(cur.parentId)
      if (!parent) break
      depth += 1
      cur = parent
    }
    return depth
  }

  rootOf(id: string): string {
    const node = this.nodes.get(id)
    if (!node) return id
    let cur: InternalNode = node
    const guard = new Set<string>()
    while (cur.parentId !== null) {
      if (guard.has(cur.id)) break
      guard.add(cur.id)
      const parent: InternalNode | undefined = this.nodes.get(cur.parentId)
      if (!parent) return cur.id
      cur = parent
    }
    return cur.id
  }

  ancestorsOf(id: string): string[] {
    const chain: string[] = []
    const node = this.nodes.get(id)
    if (!node) return chain
    let cur: InternalNode = node
    const guard = new Set<string>()
    while (cur.parentId !== null) {
      if (guard.has(cur.id)) break
      guard.add(cur.id)
      const parent: InternalNode | undefined = this.nodes.get(cur.parentId)
      if (!parent) break
      chain.push(parent.id)
      cur = parent
    }
    return chain.reverse()
  }

  childrenOf(id: string): string[] {
    return [...(this.nodes.get(id)?.children ?? [])]
  }

  subtreeOf(id: string): string[] {
    const out: string[] = []
    const walk = (nid: string): void => {
      for (const childId of this.childrenOf(nid)) {
        out.push(childId)
        walk(childId)
      }
    }
    if (this.nodes.has(id)) walk(id)
    return out
  }

  enumerateRoots(): string[] {
    const roots: string[] = []
    for (const node of this.nodes.values()) {
      if (node.parentId === null) roots.push(node.id)
    }
    return roots
  }

  orphans(): string[] {
    const out: string[] = []
    for (const node of this.nodes.values()) {
      if (node.parentId !== null && !this.nodes.has(node.parentId)) out.push(node.id)
    }
    return out
  }

  validate(): TreeIssue[] {
    const issues: TreeIssue[] = []
    for (const node of this.nodes.values()) {
      if (node.parentId !== null && !this.nodes.has(node.parentId)) {
        issues.push({ invariant: 'I3.4', nodeId: node.id, detail: `父节点 ${node.parentId} 不存在（孤儿）` })
      }
      const guard = new Set<string>([node.id])
      let cur: InternalNode | undefined = node
      let cycle = false
      while (cur && cur.parentId !== null) {
        const parent: InternalNode | undefined = this.nodes.get(cur.parentId)
        if (!parent) break
        if (guard.has(parent.id)) {
          cycle = true
          break
        }
        guard.add(parent.id)
        cur = parent
      }
      if (cycle) issues.push({ invariant: 'I3.1', nodeId: node.id, detail: 'parentId 链成环' })
      if (node.declaredDepth !== null && node.parentId !== null) {
        const parent: InternalNode | undefined = this.nodes.get(node.parentId)
        if (parent && node.declaredDepth !== this.depthOf(node.parentId) + 1) {
          issues.push({
            invariant: 'I3.2',
            nodeId: node.id,
            detail: `declaredDepth=${node.declaredDepth} != 父深度+1=${this.depthOf(node.parentId) + 1}`
          })
        }
      }
    }
    return issues
  }

  assertValid(): void {
    const issues = this.validate()
    if (issues.length > 0) {
      const summary = issues.map((i) => `${i.invariant}@${i.nodeId}: ${i.detail}`).join('; ')
      throw new SubagentTreeError(`森林不变量违反（IV3）：${summary}`)
    }
  }

  isAncestorOf(actor: string, target: string): boolean {
    if (!actor || !target || actor === target) return false
    let cur = this.nodes.get(target)
    const guard = new Set<string>()
    while (cur && cur.parentId !== null) {
      if (guard.has(cur.id)) return false
      guard.add(cur.id)
      if (cur.parentId === actor) return true
      cur = this.nodes.get(cur.parentId)
    }
    return false
  }

  canControl(actor: string, target: string): boolean {
    return this.isAncestorOf(actor, target)
  }

  canObserve(actor: string, target: string): boolean {
    return this.isAncestorOf(actor, target)
  }

  assertCanControl(actor: string, target: string): void {
    const allowed = this.canControl(actor, target)
    this.recordAudit({ actor, target, action: 'control', allowed })
    if (!allowed) {
      throw new SubagentTreeError(`越权控制被拒：actor=${actor} 非 target=${target} 的祖先（§5.5 fail-loud）`)
    }
  }

  assertCanObserve(actor: string, target: string): void {
    const allowed = this.canObserve(actor, target)
    this.recordAudit({ actor, target, action: 'observe', allowed })
    if (!allowed) {
      throw new SubagentTreeError(`越权查阅被拒：actor=${actor} 非 target=${target} 的祖先（§5.5 fail-loud）`)
    }
  }

  private recordAudit(entry: AuditEntry): void {
    this.audit.push(entry)
    const overflow = this.audit.length - AUDIT_MAX
    if (overflow > 0) {
      this.audit.splice(0, overflow)
    }
  }

  auditLog(): AuditEntry[] {
    return this.audit.map((e) => ({ ...e }))
  }

  injectEnvelope(id: string): Envelope {
    const node = this.nodes.get(id)
    if (!node) throw new SubagentTreeError(`injectEnvelope: 未登记节点 ${id}`)
    return {
      id,
      parentId: node.parentId,
      depth: this.depthOf(id),
      rootId: this.rootOf(id),
      ancestors: this.ancestorsOf(id)
    }
  }

  toSessionRingNode(id: string): SessionRingNode {
    const env = this.injectEnvelope(id)
    return { ...env, kind: env.depth === 0 ? 'main' : 'child' }
  }

  /** §4.2：委派数据源由「直接子会话」升级为**按 depth 分层的子树**。 */
  toDelegationLayered(rootId: string): LayeredDelegation {
    if (!this.nodes.has(rootId)) return { rootId, byDepth: [], totalCount: 0 }
    const members = [rootId, ...this.subtreeOf(rootId)]
    const byDepth: TreeNode[][] = []
    for (const mid of members) {
      const node = this.describe(mid)
      while (byDepth.length <= node.depth) byDepth.push([])
      byDepth[node.depth].push(node)
    }
    return { rootId, byDepth, totalCount: members.length }
  }

  toDoc(): ForestDoc {
    const nodes: TreeNode[] = []
    for (const id of this.nodes.keys()) nodes.push(this.describe(id))
    return { nodes, rootIds: this.enumerateRoots(), visibility: FOREST_VISIBILITY }
  }

  toTreeNode(id: string): TreeNode {
    return this.describe(id)
  }

  private describe(id: string): TreeNode {
    const node = this.nodes.get(id)
    if (!node) throw new SubagentTreeError(`describe: 未登记节点 ${id}`)
    return {
      id,
      parentId: node.parentId,
      depth: this.depthOf(id),
      rootId: this.rootOf(id),
      ancestors: this.ancestorsOf(id),
      children: this.childrenOf(id),
      batchId: node.batchId
    }
  }

  private chainContains(startId: string, needle: string): boolean {
    let cur = this.nodes.get(startId)
    const guard = new Set<string>()
    while (cur) {
      if (cur.id === needle) return true
      if (cur.parentId !== null && cur.parentId === needle) return true
      if (guard.has(cur.id)) return false
      guard.add(cur.id)
      cur = cur.parentId !== null ? this.nodes.get(cur.parentId) : undefined
    }
    return false
  }
}

export const buildForestDoc = (inputs: TreeNodeInput[]): ForestDoc => {
  const f = new SubagentForest()
  for (const n of inputs) f.register(n)
  return f.toDoc()
}

export const deriveEnvelope = (input: TreeNodeInput, doc: ForestDoc): Envelope => {
  const byId = new Map(doc.nodes.map((n) => [n.id, n]))
  const node = byId.get(input.id)
  if (!node) throw new SubagentTreeError(`deriveEnvelope: 文档不含节点 ${input.id}`)
  return {
    id: node.id,
    parentId: node.parentId,
    depth: node.depth,
    rootId: node.rootId,
    ancestors: [...node.ancestors]
  }
}

/** 委派块最小形状（不依赖组件类型；呈现数据源递归的输入）。 */
export interface DelegationEdge {
  childSessionId: string | null | undefined
  parentSessionId: string | null | undefined
}

/**
 * 呈现数据源递归（§4.3 第 4 层断层）：由一层块列表构建**按 depth 分层**的运行子树。
 *
 * - 归属由 `parentSessionId` 直接决定（缺省 = 该列表的孤立根）；depth/rootId/ancestors 派生；
 * - I3.4：`parentSessionId` 指向不在集合内的节点 ⇒ 记入 `orphans`（显式，不静默挂根）。
 */
export const buildLayeredDelegation = (
  edges: DelegationEdge[],
  rootId?: string
): { forest: SubagentForest; doc: ForestDoc; layered: LayeredDelegation; orphans: string[] } => {
  const forest = new SubagentForest()
  // 主会话（运行树根）本身不在子会话块集合内 ⇒ 显式登记为根，避免父（主会话）被误判孤儿。
  if (rootId) forest.register({ id: rootId, parentId: null })
  const seen = new Set<string>()
  for (const e of edges) {
    const id = e.childSessionId
    if (!id || seen.has(id)) continue
    seen.add(id)
    const parentId = e.parentSessionId && e.parentSessionId.trim() !== '' ? e.parentSessionId : null
    // 父可能后到：allow 登记（orphan 由 orphans() 显式报告）
    if (!forest.has(id)) forest.register({ id, parentId })
  }
  const doc = forest.toDoc()
  const resolvedRoot = rootId ?? doc.rootIds[0] ?? ''
  const layered = resolvedRoot ? forest.toDelegationLayered(resolvedRoot) : { rootId: '', byDepth: [], totalCount: 0 }
  return { forest, doc, layered, orphans: forest.orphans() }
}

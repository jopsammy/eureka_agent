/**
 * 主进程子会话森林权威（SubagentForest）——f14 SB3 / E55 层级递归。
 *
 * 变更文档：.trae/documents/20261001_模块0_子会话层级递归.md
 * 依据：plans/01 §4.1（森林不变量 I3.1~I3.4）/§4.2（契约升级）/§5.5（层级可见性与控制力）
 *       /§5.6（信封自动注入）/§2.5（信封复杂度预算）；spec §五 IV3、§四 I8/I9/M1/M2/M3。
 * 冻结契约：public/schema/subagent/subagent_tree.schema.json（SB0① 冻结，**只读消费，本模块不写入**）。
 *
 * 定位（本模块是「会话森林」在两处断层的唯一落点）：
 * - **登记**：以 `{id, parentId}` 登记，归属**由 parentId 直接决定**（不依赖「父是否有 relay」）；
 *   `depth / rootId / ancestors / children` 一律**派生**，不得独立写入。
 * - **事件**：`injectEnvelope(id)` 由宿主按 parentId 链**自动计算** `depth/rootId/ancestors`
 *   （§5.6：子会话不自填层级，信封不携带可派生字段）。
 * - **门控**：§5.5 `canControl := canObserve := isAncestorOf`（严格祖先，不含自身）；越权 **fail-loud + 审计**。
 * - **求值**：I3.1 无环 / I3.2 深度一致 / I3.3 可枚举 / I3.4 无孤儿（父缺失 ⇒ 标记 orphan + fail-loud，
 *   **不得静默挂根**）。
 *
 * 复杂度纪律（M1/M2/M3）：纯内存表 + 字典查表，登记 O(depth)、查询 O(1)/O(depth)、运行期零 I/O；
 * 身份判定不新增（层级是**数字**非枚举，天然避免「新增一类就打补丁」）。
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
  /** 显式声明深度（用于 I3.2 深度一致求值）；缺省 = 完全由 parentId 链派生。 */
  declaredDepth?: number
}

export interface RegisterOptions {
  /** 显式声明深度（用于 I3.2 深度一致求值）；缺省 = 完全由 parentId 链派生。 */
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
  /** 派生便捷字段（向后兼容）：depth==0 ⇒ 'main'，否则 'child'。 */
  kind: 'main' | 'child'
}

export interface LayeredDelegation {
  rootId: string
  /** byDepth[i] = 深度为 i 的全部节点（含根在 [0]）。 */
  byDepth: TreeNode[][]
  totalCount: number
}

/** 契约常量（冻结）：下向可见、上向不可见、旁系不可见。 */
export const FOREST_VISIBILITY: Visibility = { downward: true, upward: false, sibling: false }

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

/**
 * 子会话森林（内存权威）。
 *
 * 双轨纪律（plans/01 §九）：**写路径 fail-loud**（成环 / 深度不一致即抛）；
 * **读路径容忍愈合**（父后到 ⇒ orphan 自动解除）。
 */
export class SubagentForest {
  private readonly nodes = new Map<string, InternalNode>()
  private readonly audit: AuditEntry[] = []

  // ---- 登记（写路径） ----

  /** 登记节点；归属由 parentId 直接决定。成环（I3.1）/ 深度不一致（I3.2）即 fail-loud。 */
  register(input: TreeNodeInput, opts?: RegisterOptions): TreeNode {
    const id = assertId(input?.id, 'register')
    const parentId = input.parentId ?? null
    if (parentId !== null && typeof parentId !== 'string') {
      throw new SubagentTreeError(`register(${id}): parentId 必须为字符串或 null`)
    }
    const declaredDepth = typeof input.declaredDepth === 'number' ? input.declaredDepth : opts?.declaredDepth
    if (typeof declaredDepth === 'number' && declaredDepth < 0) {
      throw new SubagentTreeError(`register(${id}): declaredDepth 必须 >= 0`)
    }
    // I3.1 自环
    if (parentId === id) {
      throw new SubagentTreeError(`register(${id}): 自环（parentId == id）违背 I3.1 无环`)
    }
    // I3.1 链上成环：新父的祖先链若含本节点 ⇒ 成环
    if (parentId !== null && this.chainContains(parentId, id)) {
      throw new SubagentTreeError(`register(${id}): parentId=${parentId} 的祖先链含本节点，违背 I3.1 无环`)
    }
    // I3.2 深度一致：显式声明深度必须 == 父深度 + 1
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
    // 子树整体摘除（防悬挂 children 引用）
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

  // ---- 派生查询（读路径） ----

  depthOf(id: string): number {
    const node = this.nodes.get(id)
    if (!node) return 0
    let depth = 0
    let cur: InternalNode | undefined = node
    const guard = new Set<string>()
    while (cur && cur.parentId !== null) {
      if (guard.has(cur.id)) break // 环保护（validate 另行报告）
      guard.add(cur.id)
      const parent: InternalNode | undefined = this.nodes.get(cur.parentId)
      if (!parent) break // orphan：深度不可判定，按 0 起算（不静默挂根）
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
      if (!parent) return cur.id // orphan：原子上溯（不挂到别的根）
      cur = parent
    }
    return cur.id
  }

  /** 有序祖先链（自根起、至直接父止，不含自身）；根 = []。 */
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

  /** 后代（不含自身），深度优先前序。 */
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

  /** I3.4：parentId 非空但父缺失的节点（孤儿）。 */
  orphans(): string[] {
    const out: string[] = []
    for (const node of this.nodes.values()) {
      if (node.parentId !== null && !this.nodes.has(node.parentId)) out.push(node.id)
    }
    return out
  }

  // ---- 不变量求值 ----

  /** 返回全部违反项（不得静默），供 GN-004 / 边界 fail-loud 使用。 */
  validate(): TreeIssue[] {
    const issues: TreeIssue[] = []
    for (const node of this.nodes.values()) {
      // I3.4 无孤儿
      if (node.parentId !== null && !this.nodes.has(node.parentId)) {
        issues.push({ invariant: 'I3.4', nodeId: node.id, detail: `父节点 ${node.parentId} 不存在（孤儿）` })
      }
      // I3.1 无环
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
      // I3.2 深度一致（仅对显式声明深度可判）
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

  /** 有任一违反项即 fail-loud（边界调用）。 */
  assertValid(): void {
    const issues = this.validate()
    if (issues.length > 0) {
      const summary = issues.map((i) => `${i.invariant}@${i.nodeId}: ${i.detail}`).join('; ')
      throw new SubagentTreeError(`森林不变量违反（IV3）：${summary}`)
    }
  }

  // ---- §5.5 可见性与控制力 ----

  /** 严格祖先（不含自身）。 */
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

  /** 控制请求：求值 + 审计；越权 **fail-loud 拒绝**。 */
  assertCanControl(actor: string, target: string): void {
    const allowed = this.canControl(actor, target)
    this.audit.push({ actor, target, action: 'control', allowed })
    if (!allowed) {
      throw new SubagentTreeError(`越权控制被拒：actor=${actor} 非 target=${target} 的祖先（§5.5 fail-loud）`)
    }
  }

  /** 查阅请求：求值 + 审计；越权 **fail-loud 拒绝**。 */
  assertCanObserve(actor: string, target: string): void {
    const allowed = this.canObserve(actor, target)
    this.audit.push({ actor, target, action: 'observe', allowed })
    if (!allowed) {
      throw new SubagentTreeError(`越权查阅被拒：actor=${actor} 非 target=${target} 的祖先（§5.5 fail-loud）`)
    }
  }

  auditLog(): AuditEntry[] {
    return this.audit.map((e) => ({ ...e }))
  }

  // ---- §5.6 信封自动注入（宿主算，agent 零填写） ----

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

  // ---- §4.2 契约升级 ----

  /** sessionRing 节点：depth + rootId + ancestors；kind 为 depth==0 ? main : child 派生便捷字段。 */
  toSessionRingNode(id: string): SessionRingNode {
    const env = this.injectEnvelope(id)
    return { ...env, kind: env.depth === 0 ? 'main' : 'child' }
  }

  /** delegation 升级：由「直接子会话」升级为**按 depth 分层的子树**。 */
  toDelegationLayered(rootId: string): LayeredDelegation {
    if (!this.nodes.has(rootId)) {
      return { rootId, byDepth: [], totalCount: 0 }
    }
    const members = [rootId, ...this.subtreeOf(rootId)]
    const byDepth: TreeNode[][] = []
    for (const mid of members) {
      const node = this.describe(mid)
      while (byDepth.length <= node.depth) byDepth.push([])
      byDepth[node.depth].push(node)
    }
    return { rootId, byDepth, totalCount: members.length }
  }

  // ---- 契约形状（冻结 schema 只读消费） ----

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

  /** parentId 的祖先链（含 parentId 自身）是否含 needle。 */
  private chainContains(startId: string, needle: string): boolean {
    let cur = this.nodes.get(startId)
    const guard = new Set<string>()
    while (cur) {
      if (cur.id === needle) return true
      // 直接父指向 needle（即便该父尚未登记）亦视为链上成环
      if (cur.parentId !== null && cur.parentId === needle) return true
      if (guard.has(cur.id)) return false
      guard.add(cur.id)
      cur = cur.parentId !== null ? this.nodes.get(cur.parentId) : undefined
    }
    return false
  }
}

/** 别名（消费侧统一入口语义）。 */
export const InMemorySubagentForest = SubagentForest

/** 纯函数：由全量边一次构建森林文档（批次登记；父可后到，automatic 愈合）。 */
export const buildForestDoc = (inputs: TreeNodeInput[]): ForestDoc => {
  const f = new SubagentForest()
  for (const n of inputs) f.register(n)
  return f.toDoc()
}

/** 纯函数：由文档派生信封（宿主侧自动注入；不依赖森林实例）。 */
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

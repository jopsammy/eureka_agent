/**
 * f27 R9-3（P-2）：跨回合 usage 实例 / 复用边纯函数（renderer C1）。
 *
 * 语义（CP-V SUP-R9-06 + 规划 §2.2）：
 * - **创建 origin 恒不变**：origin 实例的 `usageOriginInputId` = 首次出现回合的 origin，
 *   后续复用只新增 usage 实例，**不改写** origin（H3=D）。
 * - **一 origin + 每后续回合一 usage 实例**：
 *   `instanceId = reuse:<usageOriginInputId>:<childSessionId>`；
 *   origin 实例的 `instanceId` = 真实 `childSessionId`（旧回合保留原节点）。
 * - **R15 W2-E1（C-1/C-2/C-9）**：以上实例是**历史/可见回合元数据**，**不生成节点**；
 *   节点 id 恒 = `childSessionId`。origin 实例是**节点身份行**——其 `visibleInTurns` 升级为
 *   该 child 全部使用回合的**并集**（跨回合同一节点）；reuse 实例仍逐回合（历史行）。
 * - **id 空间分离**：真实 `childSessionId` 只进 `childSessionId`；
 *   `instanceId` 只活在 renderer C1 视图（跨回合实例 id 交集 = 0）。
 * - 归档按 `instanceId` 分组；本函数**不产生** `turnKey` 存储。
 * - 去重：同 `(usageOriginInputId, childSessionId, turnId)` 只产一条；
 *   同回合多次使用合并为一个实例（`usageCount` 计数、区间取 min/max）。
 * - 工时 = **usage 区间**（起点 → usage 终点，缺省用该回合终点兜底）；
 *   起点/终点任一未知 ⇒ `null`（**不得用旧 `created_at` 硬算、不得伪 0**）。
 * - 稳定排序：回合时间 → `childSessionId` → `instanceId`（纯函数、不改输入）。
 *
 * 第一版 usage 来源（由宿主注入）：当前 topic 的 task tool block `arguments.task_id`
 * （object 与 JSON 字符串两种形态由宿主归一化后传入）；只覆盖直接子。
 * 本文件不 import domain / cherry（domain → view 单向依赖；宿主接线归 P-4）。
 */

/** 复用实例 id：`usageOriginInputId` + `childSessionId`。 */
export type UsageInstanceId = `reuse:${string}:${string}`

/** 回合时间轴输入（`startedAtMs` / `endedAtMs` 缺失 ⇒ null，不估算）。 */
export interface UsageTurnInput {
    id: string
    originInputId: string
    startedAtMs?: number | null
    endedAtMs?: number | null
}

/** 一次 task 使用（第一版 = task block `arguments.task_id` 的归一化形态）。 */
export interface UsageTaskUsageInput {
    childSessionId: string
    /** 使用所在回合的 origin（缺省时回退到 `turnId` 对应回合的 origin）。 */
    parentOriginInputId?: string | null
    turnId: string
    /** 本次使用起点（task 调用时间；缺失 ⇒ 工时不可判定）。 */
    atMs?: number | null
    /** 本次使用终点（缺失且回合未结束 ⇒ 工时 null）。 */
    endedAtMs?: number | null
}

/** 创建 origin 证据（宿主可提供；缺省回退到「最早观测回合」）。 */
export interface UsageChildInput {
    childSessionId: string
    /**
     * 核会话 id（`ses_*`）。task tool block 的真实 `task_id` 常是核 id；宿主提供后，
     * usage 行按此映射回 `childSessionId`（cherry id），**不引入第二 id 空间节点**。
     */
    kernelSessionId?: string | null
    /** 创建回合 id（优先于 `createdAtMs`）。 */
    originTurnId?: string | null
    /** 创建时刻（用于落回合；不用于工时）。 */
    createdAtMs?: number | null
}

/**
 * 创建 origin 不可解析时的回退策略（R9 G2-U add-only，2026-10-27）：
 * - `'earliest-observed'`（默认，旧行为）：回退到「最早观测 usage 回合」；
 * - `'unassigned'`：**不**回退——origin 必须来自 `originTurnId` 或 `createdAtMs`
 *   解析出的**已加载回合**，否则返回 null（宿主据此显式登记 unassigned，
 *   绝不把当前/最早观测回合冒充创建 origin）。
 */
export type UsageOriginFallback = 'earliest-observed' | 'unassigned'

export interface UsagePlanInput {
    turns?: readonly UsageTurnInput[] | null
    /** 只规划某个 child（宿主按节点装配）；缺省 = 全部。 */
    childSessionId?: string | null
    usages?: readonly UsageTaskUsageInput[] | null
    children?: readonly UsageChildInput[] | null
    /** 创建 origin 回退策略；缺省 = `'earliest-observed'`（保持旧行为）。 */
    originFallback?: UsageOriginFallback | null
}

export interface UsageInstance {
    /** origin 实例 = 真实 `childSessionId`；复用实例 = `reuse:<usageOrigin>:<child>`。 */
    instanceId: string
    /** CP-V 定稿别名：node id（= childSessionId），供 P-1/P-4 单一解析器消费。 */
    sessionId: string
    childSessionId: string
    /** 本实例所属回合 origin（origin 实例 = 创建 origin；复用实例 = 本次使用 origin）。 */
    usageOriginInputId: string
    /** CP-V 定稿别名：usageOriginInputId。 */
    originInputId: string
    /** 本实例承载证据的回合 id（已按回合时间排序、去重）。 */
    turnIds: string[]
    firstSeenAt: number | null
    lastSeenAt: number | null
    /** usage 区间；不可判定 ⇒ null（不得伪 0）。 */
    workTimeMs?: number | null
    /**
     * 可见回合 id（**历史/可见回合元数据**，不生成节点）：
     * - origin **身份行**（`instanceId === childSessionId`）= 该 child 全部使用回合的**并集**
     *   （R15 W2-E1：同一 child 跨回合仍一个节点，并集由身份行承载）；
     * - reuse 历史行 = 本行承载的回合（逐回合）。
     * 顺序稳定：回合起点 → turnId（缺失起点排末尾）。
     */
    visibleInTurns: string[]
    /** 同回合多次使用的合并次数（origin 实例 = 创建回合内使用次数）。 */
    usageCount: number
}

export interface UsageEdge {
    fromTurnId: string
    toTurnId: string
    childSessionId: string
    instanceId: string
}

export interface UsageInstancePlan {
    instances: UsageInstance[]
    edges: UsageEdge[]
}

const nonEmptyId = (value: unknown): value is string => typeof value === 'string' && value.trim() !== ''

const finiteMs = (value: unknown): number | null =>
    typeof value === 'number' && Number.isFinite(value) ? value : null

const compareIds = (a: string, b: string): number => (a < b ? -1 : a > b ? 1 : 0)

/** 复用工实例 id 构造（与 `UsageInstanceId` 冻结形态一致）。 */
export const makeReuseInstanceId = (usageOriginInputId: string, childSessionId: string): UsageInstanceId =>
    `reuse:${usageOriginInputId}:${childSessionId}`

interface NormalTurn {
    id: string
    originInputId: string
    startMs: number | null
    endMs: number | null
}

interface UsageRow {
    startMs: number | null
    endMs: number | null
}

interface UsageGroup {
    childSessionId: string
    turnId: string
    usageOriginInputId: string
    turnStartMs: number | null
    rows: UsageRow[]
    index: number
}

/** 同一复用实例 id 的跨 group 合并结果（同 origin 的多个 turn id 合并 `turnIds`）。 */
interface MergedReuse {
    usageOriginInputId: string
    rows: UsageRow[]
    turnIds: string[]
}

const workTimeOf = (rows: readonly UsageRow[]): number | null => {
    if (rows.length === 0) return null
    let start = Number.POSITIVE_INFINITY
    let end = Number.NEGATIVE_INFINITY
    for (const row of rows) {
        // 起点或终点任一未知 ⇒ 区间不成立（保守；不得以回合信息伪造单次工时）。
        if (row.startMs === null || row.endMs === null) return null
        if (row.endMs < row.startMs) return null
        start = Math.min(start, row.startMs)
        end = Math.max(end, row.endMs)
    }
    if (!Number.isFinite(start) || !Number.isFinite(end)) return null
    return end - start
}

/** R15 W2-E1：节点身份行的跨回合可见集（稳定排序：回合起点 → turnId；缺失起点排末尾）。 */
const orderedVisibleTurns = (
    turnById: ReadonlyMap<string, NormalTurn>,
    turnIds: Iterable<string>
): string[] => {
    const unique = [...new Set(turnIds)]
    return unique.sort((a, b) => {
        const sa = turnById.get(a)?.startMs ?? null
        const sb = turnById.get(b)?.startMs ?? null
        if (sa === null && sb === null) return compareIds(a, b)
        if (sa === null) return 1
        if (sb === null) return -1
        if (sa !== sb) return sa - sb
        return compareIds(a, b)
    })
}

const seenBoundsOf = (rows: readonly UsageRow[]): { firstSeenAt: number | null; lastSeenAt: number | null } => {
    let first: number | null = null
    let last: number | null = null
    for (const row of rows) {
        if (row.startMs === null) continue
        first = first === null ? row.startMs : Math.min(first, row.startMs)
        const boundary = row.endMs !== null && row.endMs >= row.startMs ? row.endMs : row.startMs
        last = last === null ? boundary : Math.max(last, boundary)
    }
    // 无任何有效起点 ⇒ 该实例无观测时间（不拿回合终点冒充观测）。
    return first === null ? { firstSeenAt: null, lastSeenAt: null } : { firstSeenAt: first, lastSeenAt: last }
}

const compareGroupsForOrigin = (a: UsageGroup, b: UsageGroup): number => {
    if (a.turnStartMs === null && b.turnStartMs !== null) return 1
    if (a.turnStartMs !== null && b.turnStartMs === null) return -1
    if (a.turnStartMs !== null && b.turnStartMs !== null && a.turnStartMs !== b.turnStartMs) {
        return a.turnStartMs - b.turnStartMs
    }
    const aStart = seenBoundsOf(a.rows).firstSeenAt
    const bStart = seenBoundsOf(b.rows).firstSeenAt
    if (aStart === null && bStart !== null) return 1
    if (aStart !== null && bStart === null) return -1
    if (aStart !== null && bStart !== null && aStart !== bStart) return aStart - bStart
    return a.index - b.index
}

/**
 * 规划跨回合 usage 实例 / 复用边。
 *
 * 纯函数：零 I/O、同输入同输出、不改输入；不做持久化（无 `turnKey`）。
 */
export const planUsageInstances = (input: UsagePlanInput): UsageInstancePlan => {
    const childFilter = nonEmptyId(input.childSessionId) ? input.childSessionId : null
    const originFallback: UsageOriginFallback =
        input.originFallback === 'unassigned' ? 'unassigned' : 'earliest-observed'

    const turns: NormalTurn[] = []
    const turnById = new Map<string, NormalTurn>()
    const turnInputs = Array.isArray(input.turns) ? input.turns : []
    for (let index = 0; index < turnInputs.length; index += 1) {
        const raw = turnInputs[index]
        if (!raw || !nonEmptyId(raw.id) || !nonEmptyId(raw.originInputId)) continue
        if (turnById.has(raw.id)) continue
        const turn: NormalTurn = {
            id: raw.id,
            originInputId: raw.originInputId,
            startMs: finiteMs(raw.startedAtMs),
            endMs: finiteMs(raw.endedAtMs)
        }
        turns.push(turn)
        turnById.set(turn.id, turn)
    }

    const groupsByChild = new Map<string, UsageGroup[]>()
    const groupByKey = new Map<string, UsageGroup>()

    const childInputById = new Map<string, UsageChildInput>()
    const kernelToCherry = new Map<string, string>()
    for (const raw of Array.isArray(input.children) ? input.children : []) {
        if (!raw || !nonEmptyId(raw.childSessionId) || childInputById.has(raw.childSessionId)) continue
        childInputById.set(raw.childSessionId, raw)
        const kernelSessionId = nonEmptyId(raw.kernelSessionId) ? raw.kernelSessionId : null
        if (kernelSessionId !== null && !kernelToCherry.has(kernelSessionId)) {
            kernelToCherry.set(kernelSessionId, raw.childSessionId)
        }
    }
    // task tool block 的真实 child id 可能是核 id（`ses_*`）；节点/实例身份恒为 cherry id。
    const resolveChildSessionId = (rawChildSessionId: string): string =>
        kernelToCherry.get(rawChildSessionId) ?? rawChildSessionId

    const usageInputs = Array.isArray(input.usages) ? input.usages : []
    for (let index = 0; index < usageInputs.length; index += 1) {
        const raw = usageInputs[index]
        if (!raw || !nonEmptyId(raw.childSessionId) || !nonEmptyId(raw.turnId)) continue
        const childSessionId = resolveChildSessionId(raw.childSessionId)
        if (childFilter !== null && childSessionId !== childFilter) continue
        const turn = turnById.get(raw.turnId) ?? null
        const usageOriginInputId = turn?.originInputId ?? (nonEmptyId(raw.parentOriginInputId) ? raw.parentOriginInputId : null)
        // 回合 origin 不可判定 ⇒ 不伪造归属（不产实例、不产边）。
        if (usageOriginInputId === null) continue

        const key = `${raw.turnId}\u0000${childSessionId}`
        let group = groupByKey.get(key)
        if (!group) {
            group = {
                childSessionId,
                turnId: raw.turnId,
                usageOriginInputId,
                turnStartMs: turn?.startMs ?? null,
                rows: [],
                index
            }
            groupByKey.set(key, group)
            const list = groupsByChild.get(childSessionId)
            if (list) list.push(group)
            else groupsByChild.set(childSessionId, [group])
        }
        group.rows.push({
            startMs: finiteMs(raw.atMs),
            endMs: finiteMs(raw.endedAtMs) ?? finiteMs(turn?.endMs)
        })
    }

    const turnStarts = turns
        .filter((turn) => turn.startMs !== null)
        .sort((a, b) => (a.startMs as number) - (b.startMs as number))

    const originTurnIdOf = (childSessionId: string, groups: readonly UsageGroup[]): string | null => {
        const declared = childInputById.get(childSessionId)
        const declaredTurnId = declared && nonEmptyId(declared.originTurnId) ? declared.originTurnId : null
        const createdMs = finiteMs(declared?.createdAtMs)
        if (originFallback === 'unassigned') {
            // 显式 unassigned 口径：只认「已加载回合」的创建证据，缺证据 ⇒ null（不猜）。
            if (declaredTurnId !== null && turnById.has(declaredTurnId)) return declaredTurnId
            if (createdMs !== null) {
                let matched: string | null = null
                for (const turn of turnStarts) {
                    if ((turn.startMs as number) <= createdMs) matched = turn.id
                }
                if (matched !== null) return matched
            }
            return null
        }
        if (declaredTurnId !== null) return declaredTurnId
        if (createdMs !== null) {
            let matched: string | null = null
            for (const turn of turnStarts) {
                if ((turn.startMs as number) <= createdMs) matched = turn.id
            }
            if (matched !== null) return matched
        }
        const earliest = [...groups].sort(compareGroupsForOrigin)[0]
        return earliest ? earliest.turnId : null
    }

    const instances: UsageInstance[] = []
    const edges: UsageEdge[] = []
    const edgeSeen = new Set<string>()

    const childIds = new Set<string>()
    for (const childSessionId of groupsByChild.keys()) childIds.add(childSessionId)
    for (const childSessionId of childInputById.keys()) if (childFilter === null || childSessionId === childFilter) childIds.add(childSessionId)

    for (const childSessionId of childIds) {
        const groups = groupsByChild.get(childSessionId) ?? []
        const originTurnId = originTurnIdOf(childSessionId, groups)
        const originGroup = originTurnId === null ? null : (groups.find((group) => group.turnId === originTurnId) ?? null)
        const originTurn = originTurnId === null ? null : (turnById.get(originTurnId) ?? null)
        const usageOriginInputId = originTurn?.originInputId ?? originGroup?.usageOriginInputId ?? null
        // 创建 origin 可判定 = turnId 与 origin 双向可解析；不可判定 ⇒ **不产 origin 实例、不产边**
        // （不得把复用回合冒充 origin），但**复用实例仍按本次使用回合生成**（GN-004 r7 P1-2 解耦；
        // CP-V S6 只要求 reuse 前缀 = 本次使用回合 origin，未要求创建 origin 已知）。
        const originKnown = originTurnId !== null && usageOriginInputId !== null

        if (originKnown) {
            const declared = childInputById.get(childSessionId)
            const bounds = originGroup
                ? seenBoundsOf(originGroup.rows)
                : { firstSeenAt: null, lastSeenAt: null }
            const createdAtMs = finiteMs(declared?.createdAtMs)
            const fallbackStart = bounds.firstSeenAt ?? createdAtMs ?? null
            // R15 W2-E1（C-9）：节点身份行的可见回合 = 该 child **全部使用回合的并集**
            // （origin 回合 + 各 reuse 历史行的回合；一个 child 一个节点，跨回合并集由身份行承载）。
            const nodeVisibleInTurns = orderedVisibleTurns(turnById, [
                originTurnId,
                ...groups.map((group) => group.turnId)
            ])
            const originInstance: UsageInstance = {
                instanceId: childSessionId,
                sessionId: childSessionId,
                childSessionId,
                usageOriginInputId,
                originInputId: usageOriginInputId,
                turnIds: [originTurnId],
                firstSeenAt: fallbackStart,
                lastSeenAt: bounds.lastSeenAt ?? fallbackStart,
                workTimeMs: originGroup ? workTimeOf(originGroup.rows) : null,
                visibleInTurns: nodeVisibleInTurns,
                usageCount: originGroup ? originGroup.rows.length : 0
            }
            instances.push({
                ...originInstance,
                turnIds: [...originInstance.turnIds],
                visibleInTurns: [...originInstance.visibleInTurns]
            })
        }

        const reuseByInstanceId = new Map<string, MergedReuse>()
        for (const group of groups) {
            if (originKnown && group.turnId === originTurnId) continue
            const instanceId = makeReuseInstanceId(group.usageOriginInputId, childSessionId)
            const merged = reuseByInstanceId.get(instanceId)
            if (merged) {
                merged.rows.push(...group.rows)
                if (!merged.turnIds.includes(group.turnId)) merged.turnIds.push(group.turnId)
            } else {
                reuseByInstanceId.set(instanceId, {
                    usageOriginInputId: group.usageOriginInputId,
                    rows: [...group.rows],
                    turnIds: [group.turnId]
                })
            }

            // 边只在创建 origin 已知时成立（fromTurnId 不可伪造）。
            if (!originKnown || originTurnId === null) continue
            const edgeKey = `${originTurnId}\u0000${group.turnId}\u0000${childSessionId}\u0000${instanceId}`
            if (!edgeSeen.has(edgeKey)) {
                edgeSeen.add(edgeKey)
                edges.push({ fromTurnId: originTurnId, toTurnId: group.turnId, childSessionId, instanceId })
            }
        }

        for (const [instanceId, merged] of reuseByInstanceId) {
            const turnIds = [...merged.turnIds].sort((a, b) => {
                const sa = turnById.get(a)?.startMs ?? null
                const sb = turnById.get(b)?.startMs ?? null
                if (sa === null && sb === null) return compareIds(a, b)
                if (sa === null) return 1
                if (sb === null) return -1
                if (sa !== sb) return sa - sb
                return compareIds(a, b)
            })
            const mergedBounds = seenBoundsOf(merged.rows)
            instances.push({
                instanceId,
                sessionId: childSessionId,
                childSessionId,
                usageOriginInputId: merged.usageOriginInputId,
                originInputId: merged.usageOriginInputId,
                turnIds,
                firstSeenAt: mergedBounds.firstSeenAt,
                lastSeenAt: mergedBounds.lastSeenAt,
                workTimeMs: workTimeOf(merged.rows),
                visibleInTurns: [...turnIds],
                usageCount: merged.rows.length
            })
        }
    }

    const turnStartOf = (turnId: string): number | null => turnById.get(turnId)?.startMs ?? null
    const order = new Map<UsageInstance, number>()
    instances.forEach((instance, index) => order.set(instance, index))
    instances.sort((a, b) => {
        const sa = turnStartOf(a.turnIds[0] ?? a.visibleInTurns[0] ?? '')
        const sb = turnStartOf(b.turnIds[0] ?? b.visibleInTurns[0] ?? '')
        if (sa === null && sb !== null) return 1
        if (sa !== null && sb === null) return -1
        if (sa !== null && sb !== null && sa !== sb) return sa - sb
        const byChild = compareIds(a.childSessionId, b.childSessionId)
        if (byChild !== 0) return byChild
        const byInstance = compareIds(a.instanceId, b.instanceId)
        if (byInstance !== 0) return byInstance
        return (order.get(a) ?? 0) - (order.get(b) ?? 0)
    })

    edges.sort((a, b) => {
        const fa = turnStartOf(a.fromTurnId)
        const fb = turnStartOf(b.fromTurnId)
        if (fa === null && fb !== null) return 1
        if (fa !== null && fb === null) return -1
        if (fa !== null && fb !== null && fa !== fb) return fa - fb
        const ta = turnStartOf(a.toTurnId)
        const tb = turnStartOf(b.toTurnId)
        if (ta === null && tb !== null) return 1
        if (ta !== null && tb === null) return -1
        if (ta !== null && tb !== null && ta !== tb) return ta - tb
        const byChild = compareIds(a.childSessionId, b.childSessionId)
        if (byChild !== 0) return byChild
        return compareIds(a.instanceId, b.instanceId)
    })

    return { instances, edges }
}

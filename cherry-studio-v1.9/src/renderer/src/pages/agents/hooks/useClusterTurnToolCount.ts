/**
 * 集群树顶栏「工具 N」回合聚合 hook（2026-12-09，人类授权方案 A：渲染层聚合）。
 *
 * 语义（不可静默篡改）：
 * - 本回合**全部**工具调用 = 根（`rootCount`，由调用方按 rootTurn 传入，已按 user 消息裁剪）
 *   + 当前回合全部子代理（含孙辈）本回合工具块数。
 * - 子会话以**本回合起点 `fromMs`** 为裁剪线：只统计 `TOOL 块 createdAt >= fromMs` 的块
 *   （复用子代理 = 上一回合创建、本回合再调用 ⇒ 天然只计本回合部分）。
 * - 纯计数 / 合并逻辑复用模块12 domain `countTurnToolBlocks` / `combineTurnToolCount`。
 *
 * 成本与诚实：
 * - 仅 `enabled` 且 `fromMs` 有效时读取子会话（面板打开才挂载 ⇒ 成本有界）。
 * - 启用但 `fromMs` 非法 ⇒ **不读子会话**，仅展示根计数下界（`complete=false`，不伪造子计数）。
 * - 终态子代理只读一次并缓存；运行中子代理按 `throttleMs`（默认 2s）起、无变化指数退避
 *   （上限 `maxBackoffMs` 默认 30s，结果变化即重置）有界重读（2026-12-18 GetHistory 自激修复）。
 * - 失败 fail-soft：单 child 读取失败**不伪造 0**（保留上次真实值或记 null），可下次重试；
 *   返回 `complete=false` 如实标识「仍有子计数未给出」。
 * - 无无界循环：仅在存在 running 子代理时挂计时器，卸载/无 running 即清理。
 */
import type { Message, MessageBlock } from '@renderer/types/newMessage'
import { buildAgentSessionTopicId } from '@renderer/utils/agentSession'
import {
  combineTurnToolCount,
  countTurnToolBlocks,
  type TurnToolCountMerge
} from '../../../../../../../modules/模块12_集群树可视化/src/domain/turnToolCount'
import { useEffect, useMemo, useRef, useState } from 'react'

export type ClusterTurnToolLoader = (
  topicId: string
) => Promise<{ messages: Message[]; blocks: MessageBlock[] }>

export interface ClusterTurnToolChild {
  /** 真实 child 会话 id（`childSessionId`；非空）。 */
  id: string
  /** 是否仍在运行（决定是否节流重读；终态只读一次并缓存）。 */
  running: boolean
}

export interface UseClusterTurnToolCountOptions {
  /** 是否启用（面板打开 = true）。 */
  enabled: boolean
  /** 根会话本回合工具数（`rootTurn.toolCount`；null = 无回合，整项省略）。 */
  rootCount: number | null
  /** 当前回合子节点集合（含孙辈；仅取非空 id）。 */
  children: readonly ClusterTurnToolChild[]
  /** 本回合起点（`Date.parse(rootTurn.startedAt)`；非法 ⇒ null）。 */
  fromMs: number | null
  /** 子会话读取注入（测试/离线）；缺省 = 动态 import `dbService.fetchMessages(topicId, false)`（轮询语义，经 gate）。 */
  load?: ClusterTurnToolLoader
  /** running 子代理重读基础节流（ms）；默认 2000。变化时回到该值，无变化指数退避。 */
  throttleMs?: number
  /** 无变化指数退避上限（ms）；默认 30000（2026-12-18 GetHistory 自激修复）。 */
  maxBackoffMs?: number
  /** 可注入时钟（测试）；默认 `Date.now`。 */
  now?: () => number
}

export interface ClusterTurnToolCountResult {
  /** 已知聚合总数（真实下界；null = 无回合/不可判定 ⇒ 顶栏整项省略）。 */
  total: number | null
  /** 是否所有子计数都已给出（false = 仍有子加载中/失败，total 为下界）。 */
  complete: boolean
}

const defaultLoad: ClusterTurnToolLoader = async (topicId) => {
  // 动态导入：避免 `DbService ⇄ store` 模块环在导入期 TDZ（与 useClusterChildDetail 同法）。
  const { dbService } = await import('@renderer/services/db/DbService')
  // 轮询语义（forceReload=false）：经会话级 gate 单飞/冷却/退避，避免每 2s 打全量 GetHistory。
  return dbService.fetchMessages(topicId, false)
}

interface CacheEntry {
  /** 缓存对应的回合起点键（`String(fromMs)`）；变化即失效。 */
  fromKey: string
  /** 该子会话本回合工具块数；null = 不可判定（加载中/失败且无历史真实值）。 */
  value: number | null
}

export const useClusterTurnToolCount = (
  opts: UseClusterTurnToolCountOptions
): ClusterTurnToolCountResult => {
  const { enabled, rootCount, children, fromMs, load, throttleMs = 2000, maxBackoffMs = 30000, now } = opts

  const [version, setVersion] = useState(0)
  const cacheRef = useRef<Map<string, CacheEntry>>(new Map())
  const inFlightRef = useRef<Set<string>>(new Set())
  const lastLoadAtRef = useRef<Map<string, number>>(new Map())
  // 每 child 当前退避间隔（无变化翻倍至 maxBackoffMs；结果变化重置为 throttleMs）。
  const intervalRef = useRef<Map<string, number>>(new Map())

  const fromKey = useMemo(
    () => (typeof fromMs === 'number' && Number.isFinite(fromMs) ? String(fromMs) : '__invalid__'),
    [fromMs]
  )
  // canAggregate = 是否**可裁剪/聚合子代理**（需启用 + 有效 fromMs）。
  // 「是否可显示根计数」是另一件事（见下方 merged）：根计数有效即可展示，无需 fromMs。
  const canAggregate = enabled && fromKey !== '__invalid__'
  // 集合内容键（id + running）；用于精确触发重算/重读，避免仅数组身份变化引发空转。
  const childKey = useMemo(
    () => children.map((child) => `${child.id}:${child.running ? 1 : 0}`).join('\u0000'),
    [children]
  )
  const childIds = useMemo(
    () => children.map((child) => child.id).filter((id) => typeof id === 'string' && id !== ''),
    [children]
  )

  // 集合 / 起点变化：按 id + fromKey 重新核对缓存（新增/移除/换回合同步淘汰）。
  useEffect(() => {
    const live = new Set(childIds)
    for (const [id, entry] of cacheRef.current) {
      if (!live.has(id) || entry.fromKey !== fromKey) {
        cacheRef.current.delete(id)
        lastLoadAtRef.current.delete(id)
        intervalRef.current.delete(id)
      }
    }
  }, [childIds, fromKey])

  // running 判据内容化（childKey 覆盖 id+running）⇒ 计时器 deps 不含 `children` 数组引用，
  // 避免父层频繁重渲染反复重建计时器把 2s 节流「饿死」（O-7）。
  const hasRunning = useMemo(
    () => children.some((child) => typeof child.id === 'string' && child.id !== '' && child.running),
    // eslint-disable-next-line react-hooks/exhaustive-deps -- 内容化：childKey 覆盖 id+running
    [childKey]
  )
  // running 子代理有界重读：无 running / 无法聚合则不挂计时器；卸载清理。deps 不含 children 引用。
  useEffect(() => {
    if (!canAggregate || !hasRunning) return undefined
    const timer = setInterval(() => setVersion((value) => value + 1), Math.max(25, throttleMs))
    return () => clearInterval(timer)
  }, [canAggregate, hasRunning, throttleMs])

  // 加载：缓存缺失（首载）/ running 且超过节流窗口 ⇒ 读；终态只读一次并缓存。
  useEffect(() => {
    if (!canAggregate) return
    const loader = load ?? defaultLoad
    const nowMs = now ? now() : Date.now()
    const pending: string[] = []
    for (const child of children) {
      const id = child.id
      if (typeof id !== 'string' || id === '') continue
      if (inFlightRef.current.has(id)) continue
      const cached = cacheRef.current.get(id)
      if (!cached) {
        pending.push(id)
        continue
      }
      if (child.running) {
        const last = lastLoadAtRef.current.get(id) ?? 0
        const interval = intervalRef.current.get(id) ?? throttleMs
        if (nowMs - last >= interval) pending.push(id)
      }
    }
    if (pending.length === 0) return
    for (const id of pending) {
      inFlightRef.current.add(id)
      lastLoadAtRef.current.set(id, nowMs)
      let promise: Promise<{ messages: Message[]; blocks: MessageBlock[] }>
      try {
        promise = Promise.resolve(loader(buildAgentSessionTopicId(id)))
      } catch (thrown) {
        promise = Promise.reject(thrown)
      }
      promise
        .then((result) => {
          const value = countTurnToolBlocks(result?.messages ?? [], result?.blocks ?? [], fromMs)
          const prev = cacheRef.current.get(id)
          const changed = !prev || prev.fromKey !== fromKey || prev.value !== value
          cacheRef.current.set(id, { fromKey, value })
          if (changed) {
            intervalRef.current.set(id, throttleMs)
          } else {
            const current = intervalRef.current.get(id) ?? throttleMs
            intervalRef.current.set(
              id,
              Math.min(Math.max(throttleMs, maxBackoffMs), Math.max(throttleMs, current * 2))
            )
          }
        })
        .catch(() => {
          // fail-soft：保留上次真实值；无历史值则记 null（不可判定，不当 0）。可下次重试（失败也退避）。
          const prev = cacheRef.current.get(id)
          cacheRef.current.set(id, { fromKey, value: prev ? prev.value : null })
          const current = intervalRef.current.get(id) ?? throttleMs
          intervalRef.current.set(
            id,
            Math.min(Math.max(throttleMs, maxBackoffMs), Math.max(throttleMs, current * 2))
          )
        })
        .finally(() => {
          inFlightRef.current.delete(id)
          setVersion((value) => value + 1)
        })
    }
    // version = 重算触发；inFlight/cache/节流守卫保证幂等、无重复读。
    // eslint-disable-next-line react-hooks/exhaustive-deps -- children/fromMs 由 childKey/fromKey 内容化
  }, [canAggregate, fromKey, childKey, load, throttleMs, maxBackoffMs, now, version])

  const merged: TurnToolCountMerge = useMemo(() => {
    // enabled=false ⇒ 完全不展示（顶栏整项省略）。
    if (!enabled) return { total: null, complete: false }
    // 启用但 fromMs 非法 ⇒ 无法裁剪/聚合子代理；仍展示根计数（root-only 真实下界），complete=false。
    // 修复 SW-2：旧实现此处返回 null，会把「根计数有效但回合起点缺失」误省略，相对旧行为回退。
    if (!canAggregate) {
      const root = typeof rootCount === 'number' && Number.isFinite(rootCount) ? rootCount : null
      return { total: root, complete: false }
    }
    const counts: (number | null)[] = []
    for (const id of childIds) {
      const entry = cacheRef.current.get(id)
      counts.push(entry && entry.fromKey === fromKey ? entry.value : null)
    }
    return combineTurnToolCount(rootCount, counts)
    // version：缓存写入后重算；enabled/canAggregate/childIds/fromKey/rootCount 变化重算。
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [enabled, canAggregate, childIds, fromKey, rootCount, version])

  return useMemo(() => ({ total: merged.total, complete: merged.complete }), [merged.total, merged.complete])
}

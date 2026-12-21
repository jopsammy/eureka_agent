import {
  deriveProjections,
  isActiveBlockStatus,
  mapMadokaStatus,
  projectSubagentState,
  readCanonicalResumable,
  subagentStateRegistry,
  subscribeSubagentState
} from '@renderer/services/subagent/subagentState'
import {
  currentRunIdOf,
  currentRunStartOf,
  isRestoredReplayBlock,
  isTerminalFactActiveForRun,
  latestTerminalFactOf,
  noteRunStartEvidence,
  subscribeTerminalFacts
} from '@renderer/services/subagent/terminalFacts'
import { useEffect, useMemo, useRef, useState } from 'react'

import type { DelegatedSessionItem } from './useDelegatedSessions'

/**
 * F20 批3 D-4（2026-10-12，变更档 20261012_模块8_F20子会话委派态修复批.md）：
 * 委派区权威反查冷却——与 AgentChat 卫生反查周期同值（SELF_HEAL_LOOKUP_COOLDOWN_MS
 * = 15s：反查链路最坏单次时延 10s〔治理 HTTP 5s + task 分流核 busy 反查 5s〕×1.5
 * 安全系数；复用同一标定，见 AgentChat.tsx 常量注）。模块级 Map = 跨挂载点单例节流
 * （与委派区 reload 节拍对齐：reload 换新 entries 引用 ⇒ effect 重跑 ⇒ 冷却恰已过）。
 */
export const DELEGATED_AUTHORITY_LOOKUP_COOLDOWN_MS = 15_000

/** 冷却记账（键 = childSessionId；模块级——跨组件挂载/重挂载共享，防重复查询）。 */
const authorityAttemptAt = new Map<string, number>()

const parseTimeMs = (value?: string | null): number | null => {
  if (!value) return null
  const ms = Date.parse(value)
  return Number.isFinite(ms) ? ms : null
}

/**
 * R8 叶 R（2026-10-26）：entry 的 run 起点证据 = max(block.createdAt, 已持久化 run 起点)。
 * 与 useSubagentRunning 同口径（GROUP_CONTRACT §1 来源 1）；DB-only 行退回已持久化证据。
 */
const runStartOf = (entry: DelegatedSessionItem): number | null => {
  const childId = entry.childSessionId
  if (!childId) return null
  // restored/replay 块的 createdAt 是重放建块时刻，不作新 run 证据。
  const createdAt = isRestoredReplayBlock(entry.block) ? null : parseTimeMs(entry.block?.createdAt)
  const known = currentRunStartOf(childId)
  if (createdAt === null) return known
  if (known === null) return createdAt
  return Math.max(createdAt, known)
}

/**
 * R15.5g C（2026-11-19）：委派区「运行集合」签名——订阅回填的选择器。
 * 只有该签名变化时才 `setVersion`，从而避免无关会话的状态/事实通知触发页面级重渲染
 * （R15.5f 归因：D_DOM 主体为订阅 fan-out 触发的 app 全局 render）。
 */
const runningSignatureOf = (entries: readonly DelegatedSessionItem[]): string => {
  const keys: string[] = []
  for (const entry of entries) {
    if (entry.childSessionId) {
      const rawFact = latestTerminalFactOf(entry.childSessionId)
      if (
        rawFact &&
        isTerminalFactActiveForRun(rawFact, runStartOf(entry), currentRunIdOf(entry.childSessionId))
      ) {
        continue
      }
      if (projectSubagentState(entry.childSessionId).isRunning) keys.push(entry.key)
    } else if (isActiveBlockStatus(entry.block?.status)) {
      keys.push(entry.key)
    }
  }
  keys.sort()
  return keys.join('\u0001')
}

/**
 * F21 R14 E（案6①，2026-10-11）：左栏委派区「运行中」集合（判定唯一源 = 状态机投影）。
 *
 * - 读面：`projectSubagentState(childSessionId).isRunning`（注册表**投影**；无记录 ⇒ 默认
 *   `requested` ⇒ isRunning=false —— fail-closed 不误报，reload 后短窗漏报由 AgentChat
 *   ingest 兜底，窗口有界）；`subscribeSubagentState` 订阅变更触发重算。
 * - 无 childSessionId（未归属 block-only 条目）回退块状态纯函数口径 `isActiveBlockStatus`
 *   （与消息流/状态条同源；不新建第二判定源）。
 * - 返回键 = `entry.key`（childSessionId 优先、`ref:<ref>` 显式回退——与 merge 去重键一致）。
 *
 * F20 批3 D-4 写面扩展：**DB-only 行（无块）的权威反查 ingest**——修前该族行无任何
 * registry 写面 ⇒ 恒 requested ⇒ fail-closed 漏报（孙辈 spawn 窗内委派区非运行观感，
 * 主档 §六 H4）。现对**非终态记录行**（含无记录默认 requested；终态行跳过——churn 有界；
 * F20 批4 B5 例外：unknown 记录**放行反查**——修前被判终态跳过 ⇒ 行/卡双失修，权威
 * running 经重开原语入 registry 投影 running）经 `getGovernanceChildStatus(childId, actor)`
 * 反查并 `ingestMadokaStatus`：
 * 孙辈 spawn 窗内即显示运行；子会话收口 ⇒ 反查落终态 ⇒ 呼吸点撤。触发面 = entries 变更
 * （委派区 reload 诸路径：activeSession 变化 / SUBAGENT_MANIFESTED / focus /
 * DELEGATION_SUBTREE_REFRESH〔D-4b，与卫生反查 15s 节拍对齐〕）；`window.api` 缺席
 * （测试桩）fail-soft 跳过；逐行 15s 冷却节流。
 */
export const useRunningDelegatedSessions = (
  entries: DelegatedSessionItem[],
  actorSessionId?: string | null
): ReadonlySet<string> => {
  const [version, setVersion] = useState(0)
  const entriesRef = useRef(entries)
  entriesRef.current = entries
  const signatureRef = useRef<string>('')

  // R15.5g C：订阅选择器化——只有当前 entries 的「运行集合签名」变化才回填 version；
  // 无关会话的状态/终止事实通知不再触发委派区（页面级）重渲染。
  useEffect(() => {
    signatureRef.current = runningSignatureOf(entriesRef.current)
    const bumpIfRunningChanged = () => {
      const next = runningSignatureOf(entriesRef.current)
      if (next === signatureRef.current) return
      signatureRef.current = next
      setVersion((v) => v + 1)
    }
    // 读面：订阅唯一状态机（状态变更 → 投影重算；无轮询）
    const offState = subscribeSubagentState(bumpIfRunningChanged)
    // R7：终止事实恢复/写入也触发重算，避免 reload 后左栏/琥珀条复活。
    const offFacts = subscribeTerminalFacts(bumpIfRunningChanged)
    return () => {
      offState()
      offFacts()
    }
  }, [])

  // 写面（R8 叶 R）：同 child 新 run 证据（块 createdAt 晚于 fact）⇒ 旧 fact 作废（历史保留）
  // + registry 经既有合法原语（reopen = remove + 合法 re-ingest）回 running。
  // 修前本 hook 只读 `terminalFactOf`（仅已持久化 run 起点），忽略 entry.block.createdAt ⇒
  // 中/左栏新 run 仍被旧 fact 压制（红先证见 useSubagentRunning.r7.test.tsx R8-R.1）。
  useEffect(() => {
    for (const entry of entries) {
      const childId = entry.childSessionId
      if (!childId) continue
      if (entry.block && isRestoredReplayBlock(entry.block)) continue
      const rawFact = latestTerminalFactOf(childId)
      if (!rawFact) continue
      const runStartedAt = runStartOf(entry)
      if (runStartedAt === null) continue
      if (isTerminalFactActiveForRun(rawFact, runStartedAt, currentRunIdOf(childId))) continue
      // RG-13（2026-12-15）：旧 fact 已 superseded 后不得因 version 变更把 registry 终态再 reopen
      // 回 running（新 run 自己的终态必须保留；仅正向新 run 证据可再触发）。
      if (rawFact.supersededAt) continue
      noteRunStartEvidence(childId, runStartedAt, 'delegated-block-createdAt')
      const record = subagentStateRegistry.get(childId)
      if (!subagentStateRegistry.has(childId) || deriveProjections(record.state).isTerminal) {
        subagentStateRegistry.reopenMadokaStatus(childId, 'running')
      }
    }
  }, [entries, version])

  // 写面（F20 批3 D-4）：非终态行权威反查 → ingest（fail-soft；冷却节流）
  useEffect(() => {
    const bridge = (window as unknown as {
      api?: { agentSessionStream?: { getGovernanceChildStatus?: (id: string, actor?: string) => Promise<unknown> } }
    }).api?.agentSessionStream?.getGovernanceChildStatus
    if (typeof bridge !== 'function') return
    const now = Date.now()
    for (const entry of entries) {
      const childId = entry.childSessionId
      if (!childId) continue
      const record = subagentStateRegistry.get(childId)
      // F20 批4 R-1/B5（2026-10-13，主档 §三 P0-B5 + §六 FV-4 证伪）：unknown 记录不再
      // 判终态跳过——**放行反查**（修前 isTerminal(unknown) ⇒ continue ⇒ 该行被永久跳过
      // 反查，行/卡双失修）；真终态 succeeded/failed/cancelled 照旧跳过（churn 有界）。
      if (deriveProjections(record.state).isTerminal && record.state !== 'unknown') continue
      const wasUnknown = record.state === 'unknown'
      const prev = authorityAttemptAt.get(childId)
      if (prev && now - prev < DELEGATED_AUTHORITY_LOOKUP_COOLDOWN_MS) continue
      authorityAttemptAt.set(childId, now)
      void Promise.resolve(bridge(childId, actorSessionId ?? undefined))
        .then((raw) => {
          const result = raw as {
            ok?: boolean
            status?: string
            resumable?: boolean | null
            terminal_resumable?: boolean | null
            axes?: { terminal_resumable?: boolean | null } | null
          } | null
          if (!result || !result.ok || !result.status) return
          // U1a：canonical interrupted 三态透传（axes 优先；true→blocked 等待/可重开，false→cancelled，
          // null→不可判定 no-op；legacy 缺字段保留旧单参同表语义）。
          const resumable = readCanonicalResumable(result)
          // C1（2026-12-17）：interrupted(resumable=null) 非运行——不得继续停留在 running 集合。
          if (result.status === 'interrupted' && resumable === null) {
            const rec = subagentStateRegistry.get(childId)
            if (deriveProjections(rec.state).isRunning) {
              try {
                subagentStateRegistry.driveTo(childId, 'blocked')
              } catch {
                /* terminal/legal-edge rejected: keep existing non-running state */
              }
            }
            return
          }
          const mapped = resumable !== undefined ? mapMadokaStatus(result.status, resumable) : mapMadokaStatus(result.status)
          // F20 批4 R-1/B5：unknown 记录 × 权威 running ⇒ **重开原语**（registry
          // reopenMadokaStatus = remove+re-ingest）——B3 契约无 unknown→running 边
          //（s0601 待授权；FV-2 = 活账红），直接 ingestMadokaStatus 对 unknown = no-op。
          // U1a：unknown × interrupted(resumable=true) → blocked 等待同理经重开原语。
          if (wasUnknown && (mapped?.to === 'running' || mapped?.to === 'blocked')) {
            subagentStateRegistry.reopenMadokaStatus(childId, result.status, undefined, resumable)
            return
          }
          // 终态照旧 ingest（unknown→终态边在场）；词表外/不可判定映射 null 即 no-op。
          if (resumable !== undefined) {
            subagentStateRegistry.ingestMadokaStatus(childId, result.status, undefined, resumable)
          } else {
            subagentStateRegistry.ingestMadokaStatus(childId, result.status)
          }
        })
        .catch(() => undefined)
    }
  }, [entries, actorSessionId])

  return useMemo(() => {
    const running = new Set<string>()
    for (const entry of entries) {
      if (entry.childSessionId) {
        // R8 叶 R：只有对该 run 仍有效的 fact 才压制；旧 run 的 fact 不压制新 run。
        const rawFact = latestTerminalFactOf(entry.childSessionId)
        if (
        rawFact &&
        isTerminalFactActiveForRun(rawFact, runStartOf(entry), currentRunIdOf(entry.childSessionId))
      ) {
        continue
      }
        if (projectSubagentState(entry.childSessionId).isRunning) {
          running.add(entry.key)
        }
      } else if (isActiveBlockStatus(entry.block?.status)) {
        running.add(entry.key)
      }
    }
    return running
    // version 为订阅回填触发器（状态机变更后重算）；entries 为数据源
  }, [entries, version])
}

export default useRunningDelegatedSessions

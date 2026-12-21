/**
 * C3（2026-12-09）运行相位轻量 store。
 *
 * 背景（变更档 .trae/documents/20261209_模块i_工具调用生成进度与运行态一致性.md §二 C3）：
 * 模型流式生成 tool_calls 参数期间无 text/tool 帧 ⇒ UI 只剩三点占位、无真实可见进展，
 * 终态后还可能残留「正在输入」。内核经既有 `session.status(phase=tool_call)` 上报相位；
 * 主进程转成 `{type:'eureka-agent-phase'}` chunk 后，渲染层把相位写入本轻量 store，
 * 供两条生产路径复用——
 *   - chatbox：`AiSdkToChunkAdapter` 写（key = kernel 会话 id）→ `PlaceholderBlock` 读；
 *   - agents：`messageThunk.setupChannelStream.pushChunk` 写（key = topicId）→
 *     `AgentSessionMessages` 读。
 *
 * 纪律：本 store 只承载「当前运行相位」这一瞬时态（不承载进度/消息内容）；任何
 * text/reasoning/tool/terminal 帧到达即由消费方 clear——三点动画不得再作唯一信号。
 */
import { useSyncExternalStore } from 'react'

export interface AgentRuntimePhaseState {
  /** 内核相位字面（如 'tool_call'）。 */
  phase: string
  /** 正在生成调用的工具名（去重、≤3；可能为空）。 */
  tools: string[]
  /** 相位起始时间（epoch ms），用于「已 Ns」计时。 */
  atMs: number
}

const phaseByKey = new Map<string, AgentRuntimePhaseState>()
const listeners = new Set<() => void>()

function emit(): void {
  for (const listener of [...listeners]) {
    try {
      listener()
    } catch {
      /* 订阅者异常隔离，绝不阻断其它订阅者 */
    }
  }
}

/** 写入（或更新）某 key 的运行相位。空 key 视为无效，忽略。 */
export function setAgentRuntimePhase(key: string | null | undefined, state: AgentRuntimePhaseState): void {
  if (!key) return
  phaseByKey.set(key, state)
  emit()
}

/** 清除某 key 的运行相位（text/reasoning/tool/terminal 帧到达即调用）。 */
export function clearAgentRuntimePhase(key: string | null | undefined): void {
  if (!key) return
  if (phaseByKey.delete(key)) emit()
}

/** 只读取值（ref 稳定：无更新时返回同一对象引用，符合 useSyncExternalStore 快照约束）。 */
export function getAgentRuntimePhase(key: string | null | undefined): AgentRuntimePhaseState | undefined {
  if (!key) return undefined
  return phaseByKey.get(key)
}

/** 订阅（供 useSyncExternalStore 使用）。 */
export function subscribeAgentRuntimePhase(listener: () => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/** React hook：按 key 订阅运行相位；key 为空 ⇒ 恒 undefined。 */
export function useAgentRuntimePhase(key: string | null | undefined): AgentRuntimePhaseState | undefined {
  return useSyncExternalStore(
    subscribeAgentRuntimePhase,
    () => getAgentRuntimePhase(key),
    () => getAgentRuntimePhase(key)
  )
}

/** 测试专用：清空 store（隔离用例）。 */
export function __resetAgentRuntimePhaseForTests(): void {
  phaseByKey.clear()
  listeners.clear()
}

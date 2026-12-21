// Agent-agnostic streaming interface
// This interface should be implemented by all agent services

import type { EventEmitter } from 'node:events'

import type { GetAgentSessionResponse } from '@types'
import type { TextStreamPart } from 'ai'

// Generic agent stream event that works with any agent type
export interface AgentStreamEvent {
  type: 'chunk' | 'error' | 'complete' | 'cancelled'
  chunk?: TextStreamPart<any> // Standard AI SDK chunk for UI consumption
  error?: Error
}

// Agent stream interface that all agents should implement
export interface AgentStream extends EventEmitter {
  emit(event: 'data', data: AgentStreamEvent): boolean
  on(event: 'data', listener: (data: AgentStreamEvent) => void): this
  once(event: 'data', listener: (data: AgentStreamEvent) => void): this
  /** SDK session_id captured from the init message, used for resume. */
  sdkSessionId?: string
}

/**
 * Agent thinking/effort options passed through to the runtime.
 *
 * Inlined agent thinking options — no external SDK dependency. Keep in sync
 * with the renderer-side `AgentEffortSchema` / `AgentThinkingConfigSchema` in
 * `renderer/src/types/agent.ts` (SessionMessageService passes those zod-validated
 * values straight into `AgentThinkingOptions`).
 */
export interface AgentThinkingOptions {
  effort?: 'low' | 'medium' | 'high' | 'xhigh' | 'max'
  thinking?:
    | { type: 'enabled'; budgetTokens?: number }
    | { type: 'disabled' }
    | { type: 'adaptive'; display?: 'omitted' | 'summarized' }
  /**
   * f45 B7e：本回合所选自定义 agent id（未选缺省 = eureka）。
   * 与 thinking 选项同批透传至 EurekaAgentService（建核会话 / 重绑 / 下发 prompt 使用）。
   */
  agent?: string
}

// Base agent service interface
export interface AgentServiceInterface {
  invoke(
    prompt: string,
    session: GetAgentSessionResponse,
    abortController: AbortController,
    lastAgentSessionId?: string,
    thinkingOptions?: AgentThinkingOptions,
    images?: Array<{ data: string; media_type: string }>
  ): Promise<AgentStream>
}

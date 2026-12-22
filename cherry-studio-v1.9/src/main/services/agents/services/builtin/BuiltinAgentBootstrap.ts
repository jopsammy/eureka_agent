/**
 * BuiltinAgentBootstrap
 *
 * Encapsulates all startup initialization logic for built-in agents
 * (CherryClaw, Cherry Assistant, etc.). Keeps business details out of
 * the main entry point (`src/main/index.ts`).
 */
import { loggerService } from '@logger'

import type { BuiltinAgentInitResult } from '../AgentService'
import { agentService } from '../AgentService'
import { schedulerService } from '../SchedulerService'
import { sessionService } from '../SessionService'
import { CHERRY_ASSISTANT_AGENT_ID, CHERRY_CLAW_AGENT_ID } from './BuiltinAgentIds'
import { provisionBuiltinAgent } from './BuiltinAgentProvisioner'

const logger = loggerService.withContext('BuiltinAgentBootstrap')
const RETRY_DELAYS_MS = [5000, 15000, 30000]
const retryAttempts = new Map<string, number>()
const retryTimers = new Map<string, NodeJS.Timeout>()

/**
 * Initialize all built-in agents. Safe to call multiple times (idempotent).
 *
 * Agent inits run in parallel since they operate on different rows and don't conflict.
 *
 * F21 Wave3 F3（2026-10-07）：加 initEurekaAgent——全新 userData 实例首启幂等建
 * eureka agent 行（否则 registerKernelMirrorSession 兜底 fail-closed，回合必败；
 * 变更档 20261007_模块0_核口漂移与实例agent缺失修复.md）。
 */
export async function bootstrapBuiltinAgents(): Promise<void> {
  await Promise.all([initCherryClaw(), initCherryAssistant(), initEurekaAgentRow()])
}

function clearRetry(agentId: string): void {
  const timer = retryTimers.get(agentId)
  if (timer) {
    clearTimeout(timer)
    retryTimers.delete(agentId)
  }
  retryAttempts.delete(agentId)
}

function scheduleRetry(agentId: string, label: string, initFn: () => Promise<void>): void {
  if (retryTimers.has(agentId)) {
    return
  }

  const attempt = retryAttempts.get(agentId) ?? 0
  const delay = RETRY_DELAYS_MS[attempt]
  if (delay === undefined) {
    logger.info(`Built-in ${label} bootstrap retries exhausted`, { agentId, attempts: attempt })
    return
  }

  retryAttempts.set(agentId, attempt + 1)
  logger.info(`Scheduling built-in ${label} bootstrap retry`, {
    agentId,
    attempt: attempt + 1,
    delayMs: delay
  })

  const timer = setTimeout(() => {
    retryTimers.delete(agentId)
    void initFn()
  }, delay)
  retryTimers.set(agentId, timer)
}

async function ensureDefaultSession(agentId: string, label: string): Promise<void> {
  const { total } = await sessionService.listSessions(agentId, { limit: 1 })
  if (total === 0) {
    await sessionService.createSession(agentId, {})
    logger.info(`Default session created for ${label} agent`)
  }
}

async function handleInitResult(
  agentId: string,
  label: string,
  result: BuiltinAgentInitResult,
  initFn: () => Promise<void>,
  onReady?: (resolvedAgentId: string) => Promise<void>,
  options?: { createDefaultSession?: boolean }
): Promise<void> {
  if (result.agentId) {
    clearRetry(agentId)
    // 2026-12-22：eureka 不自动建默认会话（避免全新 userData/实例首启写入幽灵 `eureka` 行）。
    if (options?.createDefaultSession !== false) {
      await ensureDefaultSession(result.agentId, label)
    }
    if (onReady) {
      await onReady(result.agentId)
    }
    return
  }

  if (result.skippedReason === 'deleted') {
    clearRetry(agentId)
    return
  }

  scheduleRetry(agentId, label, initFn)
}

// ── CherryClaw ──────────────────────────────────────────────────────

async function initCherryClaw(): Promise<void> {
  try {
    const result = await agentService.initDefaultCherryClawAgent()
    await handleInitResult(CHERRY_CLAW_AGENT_ID, 'CherryClaw', result, initCherryClaw, async (agentId) => {
      await schedulerService.ensureHeartbeatTask(agentId, 30)
    })
  } catch (error) {
    // T-16c 修复（2026-08-27）：catch 路径此前只 log 不重试——Promise.all 双路
    // 启动编排中败方异常被静默吞掉（scheduleRetry 只在 result 无 agentId 时触发）。
    // 异常路径同样走 scheduleRetry，与无 agentId 路径对齐自愈。
    logger.warn('Failed to init CherryClaw agent:', error as Error)
    scheduleRetry(CHERRY_CLAW_AGENT_ID, 'CherryClaw', initCherryClaw)
  }
}

// ── Cherry Assistant ────────────────────────────────────────────────

export { CHERRY_ASSISTANT_AGENT_ID }

async function initCherryAssistant(): Promise<void> {
  try {
    const result = await agentService.initBuiltinAgent({
      id: CHERRY_ASSISTANT_AGENT_ID,
      builtinRole: 'assistant',
      provisionWorkspace: provisionBuiltinAgent
    })
    await handleInitResult(CHERRY_ASSISTANT_AGENT_ID, 'Cherry Assistant', result, initCherryAssistant)
  } catch (error) {
    // T-16c 修复（2026-08-27）：同 initCherryClaw，catch 路径同样调度重试。
    logger.warn('Failed to init Cherry Assistant agent:', error as Error)
    scheduleRetry(CHERRY_ASSISTANT_AGENT_ID, 'Cherry Assistant', initCherryAssistant)
  }
}

// ── Eureka（F21 Wave3 F3，2026-10-07）────────────────────────────────

async function initEurekaAgentRow(): Promise<void> {
  try {
    const result = await agentService.initEurekaAgent()
    // retry key 用类型字面量（eureka 行为动态 id，无固定内建 id）
    await handleInitResult('eureka', 'eureka', result, initEurekaAgentRow, undefined, {
      createDefaultSession: false
    })
  } catch (error) {
    // 与 initCherryClaw/initCherryAssistant 对齐：catch 路径同样调度重试（T-16c 同构）。
    logger.warn('Failed to init eureka agent:', error as Error)
    scheduleRetry('eureka', 'eureka', initEurekaAgentRow)
  }
}

/**
 * 挂载期核快照「取数模式」纯决策（2026-12-10，变更档 20261210_模块8_回合重放与重复渲染修复.md §五）。
 *
 * 背景：`AgentSessionMessages.syncFromKernel` 需在「脏 / 无缓存 / 未同步 / 丢帧疑云」时
 * 以核快照回填（REPLACE）。但进程重启后首挂载 `hasSynced=false`，若此刻回合已发起
 * （`turnInProgress=true`），核快照尚不含本回合 ⇒ REPLACE 会冲掉乐观回合，随后
 * `coalesceTurnFragments` 把旧回合 assistant 折叠进新回合 ⇒ 「旧内容闪入新对话」。
 *
 * 决策三值（三选一不变量 (a)：重放后唯一正确投影）：
 * - `replace`：核快照 REPLACE（既有 `loadAgentSessionMessagesThunk`）；空 store 冷启动 /
 *   无回合进行中时使用——**保留 F20 RT D2 的 mount busy replay 能力**（重启后恢复 running
 *   回合仍需核快照）。
 * - `merge`：add-only 对账合并（既有 `runStallMerge`，绝不 REPLACE、保留乐观回合、仍取核
 *   快照）；仅用于「未同步 + 回合进行中」危险窗。
 * - `local`：本地缓存（`loadTopicMessagesThunk`，不发核快照）；已同步后的回合进行中沿用
 *   既有延迟语义。
 *
 * 纯函数、无 I/O、无 React（jsdom `renderer` project 红先证）。
 */

export type KernelSnapshotMode = 'replace' | 'merge' | 'local'

export interface KernelSnapshotDecisionInput {
  /** 主进程 relay 是否置脏。 */
  dirty: boolean
  /** 本 topic 是否已有缓存键（`sessionMessageCount >= 0`）。 */
  hasCache: boolean
  /** 本断面是否已成功同步过核快照（`didInitialSyncRef || isInitialSynced`）。 */
  hasSynced: boolean
  /** 丢帧疑云（上一断面离开时有活动流）。 */
  frameGapSuspect: boolean
  /** 回合进行中（`isAgentTurnInProgress`）。 */
  turnInProgress: boolean
}

/**
 * 挂载期核快照取数模式决策。
 *
 * 语义（三选一不变量 (a)：重放后唯一正确投影）：
 * - 无取数需求 ⇒ `local`；
 * - 有需求 ∧ 回合进行中 ∧ **已同步**（`hasSynced`）⇒ `local`（既有延迟，零变化）；
 * - 有需求 ∧ 回合进行中 ∧ **未同步**（冷启动首挂载危险窗）⇒ `merge`（add-only 对账合并、
 *   保留乐观回合，不 REPLACE 冲掉尚不在核快照内的本回合）；
 * - 有需求 ∧ 非回合进行中 ⇒ `replace`（空 store 冷启动 / 回合收口后从核快照恢复，D2 保留）。
 */
export function decideKernelSnapshotMode(input: KernelSnapshotDecisionInput): KernelSnapshotMode {
  const need = input.dirty || !input.hasCache || !input.hasSynced || input.frameGapSuspect
  if (!need) return 'local'
  if (input.turnInProgress) return input.hasSynced ? 'local' : 'merge'
  return 'replace'
}

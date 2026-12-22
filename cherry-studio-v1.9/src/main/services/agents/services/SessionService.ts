import * as fs from 'node:fs'
import * as path from 'node:path'

import { loggerService } from '@logger'
import { parsePluginMetadata } from '@main/utils/markdownParser'
import type { SlashCommand, UpdateSessionResponse } from '@types'
import {
  AgentBaseSchema,
  type AgentEntity,
  type AgentSessionEntity,
  type CreateSessionRequest,
  type GetAgentSessionResponse,
  type ListOptions,
  type UpdateSessionRequest
} from '@types'
import { and, asc, count, desc, eq, inArray, isNotNull, isNull, ne, or, type SQL, sql } from 'drizzle-orm'

import { isEurekaProbeSessionId } from '../../eurekaEngageProbe'
import { BaseService } from '../BaseService'
import {
  agentsTable,
  channelsTable,
  type InsertSessionRow,
  sessionMessagesTable,
  type SessionRow,
  sessionsTable,
  taskRunLogsTable
} from '../database/schema'
import type { AgentModelField } from '../errors'
import { workspaceKeyFromPaths, workspaceKeyOf } from './workspaceKey'
import {
  type RootSessionRow,
  findLiveRootSessionByKernelId,
  findRootSessionByKernelIdIncludingDeleted,
  getRootSessionById,
  getRootSessionByIdIncludingDeleted,
  kernelMirrorCherryId,
  listAllLiveRootSessions,
  listKnownRootSessionIds,
  listRootSessions,
  renameRootSession,
  reorderRootSessions,
  tombstoneRootSession,
  tombstoneRootSessions,
  upsertRootSession,
  upsertRootSessions
} from './workspaceSessionDirectory'

const logger = loggerService.withContext('SessionService')

/**
 * P0-2（2026-09-01 幂等化，冻结方案 .trae/documents/20260831_模块0_四端幂等性设计勘察与增强方案.md §二）：
 * SQLite 唯一约束冲突判定。
 *
 * 2026-12-10（20261210_模块0_子代理登记竞态与停住修复）：生产驱动 = drizzle-orm + @libsql/client。
 * drizzle 将驱动错误统一包装为 `DrizzleQueryError`——顶层 message = `Failed query: <sql>\nparams: ...`、
 * **顶层无 code**，真正的 `LibsqlError`（code/rawCode + message 含 `UNIQUE constraint failed`）挂在
 * `.cause` 上（drizzle-orm/sqlite-core/session.js:43 → new DrizzleQueryError(queryString, params, e)）。
 * 原实现只查顶层 code/message（better-sqlite3 形态），对 cause 链形态漏判 ⇒ 唯一冲突兜底
 * （catch → 重查既有行）永不触发、错误原样上抛（线上 `kernel mirror birth registration failed`）。
 *
 * 改为沿 cause 链（带环保护）逐级识别，任一命中即真：
 * - `code === 'SQLITE_CONSTRAINT_UNIQUE'`（better-sqlite3）
 * - `extendedCode === 'SQLITE_CONSTRAINT_UNIQUE'`（部分驱动）
 * - `rawCode === 2067`（SQLite 扩展码 SQLITE_CONSTRAINT_UNIQUE）
 * - 任一层 message 命中 `/UNIQUE constraint failed/i`（@libsql LibsqlError 实际形态）
 * 保守：裸 `code === 'SQLITE_CONSTRAINT'` 不单独判真（避免把 NOT NULL/FK/CHECK 误判为唯一竞态而触发错误重查）。
 */
function isUniqueConstraintError(error: unknown): boolean {
  const seen = new Set<unknown>()
  let current: unknown = error
  while (current !== null && typeof current === 'object' && !seen.has(current)) {
    seen.add(current)
    const node = current as {
      code?: unknown
      rawCode?: unknown
      extendedCode?: unknown
      message?: unknown
      cause?: unknown
    }
    if (node.code === 'SQLITE_CONSTRAINT_UNIQUE') return true
    if (node.extendedCode === 'SQLITE_CONSTRAINT_UNIQUE') return true
    if (node.rawCode === 2067) return true
    if (typeof node.message === 'string' && /UNIQUE constraint failed/i.test(node.message)) return true
    current = node.cause
  }
  return false
}

// ---- 根 kernel-mirror 语义收窄（2026-11-28 人类裁决）----
//
// E19 原意 = 排除 governance/delegation 子镜像噪音，**不是**排除真实根镜像会话。
// 真正在核里有数据的根会话（如历史 11-25 会话）落库形态为
// `configuration.mirror=true / kind='kernel-mirror'(或缺省) / 无父锚 / source='user' /
// workspace_key=NULL`——属用户面可见根行，必须放行；而治理/委派子镜像
// （kind='governance-child'/'delegation-child' 或带 parentKernelId/parentCherryId）
// 继续排除。JS 判定与 SQL 谓词为同一语义的双实现（测试双侧钉定）。

/**
 * 根 kernel-mirror 行判定：
 * - `configuration.mirror === true`
 * - 且 `kind` 缺省（undefined/null）或 `=== 'kernel-mirror'`
 * - 且无 `parentKernelId` 且无 `parentCherryId`
 * 安全解析 string/object；解析异常返回 false（保守：按非根镜像处理，不额外放行）。
 */
function isRootKernelMirrorConfiguration(configuration: unknown): boolean {
  let parsed: unknown = configuration
  if (typeof parsed === 'string') {
    try {
      parsed = JSON.parse(parsed)
    } catch {
      return false
    }
  }
  if (parsed === null || typeof parsed !== 'object') return false
  const config = parsed as {
    mirror?: unknown
    kind?: unknown
    parentKernelId?: unknown
    parentCherryId?: unknown
  }
  if (config.mirror !== true) return false
  const kind = config.kind
  if (!(kind === undefined || kind === null || kind === 'kernel-mirror')) return false
  const present = (value: unknown): boolean =>
    value !== undefined && value !== null && !(typeof value === 'string' && value.trim() === '')
  return !present(config.parentKernelId) && !present(config.parentCherryId)
}

/**
 * 镜像行标记判定（string/object 安全解析）：`configuration.mirror === true`。
 * 用于 bind/persist 收敛时识别「可并入的镜像 holder」。
 */
function isMirrorConfiguration(configuration: unknown): boolean {
  let parsed: unknown = configuration
  if (typeof parsed === 'string') {
    try {
      parsed = JSON.parse(parsed)
    } catch {
      return false
    }
  }
  return parsed !== null && typeof parsed === 'object' && (parsed as { mirror?: unknown }).mirror === true
}

function parseSessionConfiguration(configuration: unknown): Record<string, unknown> | null {
  let parsed: unknown = configuration
  if (typeof parsed === 'string') {
    try {
      parsed = JSON.parse(parsed)
    } catch {
      return null
    }
  }
  if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) return null
  return parsed as Record<string, unknown>
}

/** 2026-12-22：占位会话名判定（仅这些名字允许被自愈/安全覆盖）。 */
function isPlaceholderSessionName(name: unknown): boolean {
  const trimmed = typeof name === 'string' ? name.trim() : ''
  return trimmed === '' || trimmed === '未命名' || trimmed === 'eureka'
}

function isPlaceholderNameForKernel(name: unknown, kernelId?: string): boolean {
  if (isPlaceholderSessionName(name)) return true
  const trimmed = typeof name === 'string' ? name.trim() : ''
  return !!kernelId && trimmed === kernelId.trim()
}

/** 2026-12-22：本地非根会话行判定（child / 非 user 来源 / 带父锚配置）——不得当 root keeper 收敛。 */
function isNonRootLocalSessionRow(row: {
  parent_session_id?: string | null
  source?: string | null
  configuration?: unknown
}): boolean {
  const parent = typeof row.parent_session_id === 'string' ? row.parent_session_id.trim() : ''
  if (parent !== '') return true
  const source = typeof row.source === 'string' ? row.source.trim() : ''
  if (source !== '' && source !== 'user') return true
  const config = parseSessionConfiguration(row.configuration)
  if (!config) return false
  const kind = typeof config.kind === 'string' ? config.kind : ''
  if (kind === 'governance-child' || kind === 'delegation-child' || kind === 'task-child') return true
  const present = (value: unknown): boolean =>
    value !== undefined && value !== null && !(typeof value === 'string' && value.trim() === '')
  return present(config.parentKernelId) || present(config.parentCherryId)
}

const STRUCTURAL_CONFIG_KEYS = new Set(['mirror', 'kind', 'parentKernelId', 'parentCherryId'])

/** 2026-12-22：合并 configuration 时仅补齐缺失的非结构性键（不回灌 mirror/kind/父锚身份）。 */
function mergeConfigurationFields(keeperRaw: unknown, oldRaw: unknown): string | null {
  const keeper = parseSessionConfiguration(keeperRaw)
  const old = parseSessionConfiguration(oldRaw)
  if (!keeper && !old) {
    if (typeof keeperRaw === 'string' && keeperRaw.trim() !== '') return keeperRaw
    if (typeof oldRaw === 'string' && oldRaw.trim() !== '') return oldRaw
    return null
  }
  const merged: Record<string, unknown> = { ...(keeper ?? {}) }
  if (old) {
    for (const [key, value] of Object.entries(old)) {
      if (STRUCTURAL_CONFIG_KEYS.has(key)) continue
      if (!(key in merged)) merged[key] = value
    }
  }
  return Object.keys(merged).length > 0 ? JSON.stringify(merged) : null
}

function isEmptyFieldValue(value: unknown): boolean {
  return value === undefined || value === null || (typeof value === 'string' && value.trim() === '')
}

/** 2026-12-22 root 根治：fork 标题判定（核 `_fork_title` 形态：`fork #N` / `父标题 (fork #N)`）。 */
function isForkSessionTitle(title: unknown): boolean {
  const trimmed = typeof title === 'string' ? title.trim() : ''
  if (trimmed === '') return false
  return /^fork #\d+$/i.test(trimmed) || /\(fork #\d+\)$/i.test(trimmed)
}

function isForkMirrorSignal(input: {
  sessionKind?: string | null
  forkParentSessionId?: string | null
  title?: string | null
}): boolean {
  const kind = typeof input.sessionKind === 'string' ? input.sessionKind.trim().toLowerCase() : ''
  const forkParent =
    typeof input.forkParentSessionId === 'string' ? input.forkParentSessionId.trim() : ''
  return kind === 'fork' || forkParent !== '' || isForkSessionTitle(input.title)
}

/** 2026-12-22 P2-1：mirror configuration 内的 fork 信号（sessionKind / forkParentSessionId 持久化）。 */
function isForkConfigurationSignal(configuration: unknown): boolean {
  const config = parseSessionConfiguration(configuration)
  if (!config) return false
  const kindRaw = config.sessionKind ?? config.session_kind
  const kind = typeof kindRaw === 'string' ? kindRaw.trim().toLowerCase() : ''
  if (kind === 'fork') return true
  const forkParentRaw = config.forkParentSessionId ?? config.fork_parent_session_id
  return typeof forkParentRaw === 'string' && forkParentRaw.trim() !== ''
}

/** P2-3：克隆到真实 UI keeper id 时剥离 mirror 结构性配置（不把旧镜像身份带到真实行）。 */
function stripMirrorStructureFromConfiguration(raw: unknown): string | null {
  const config = parseSessionConfiguration(raw)
  if (!config) {
    return typeof raw === 'string' && raw.trim() !== '' ? raw : null
  }
  const structural = config.mirror === true || config.kind === 'kernel-mirror' || config.kind === 'directory-shadow'
  if (!structural) {
    return typeof raw === 'string' ? raw : JSON.stringify(config)
  }
  const next = { ...config }
  delete next.mirror
  if (next.kind === 'kernel-mirror' || next.kind === 'directory-shadow') delete next.kind
  return Object.keys(next).length > 0 ? JSON.stringify(next) : null
}

/** 本地 root kernel-mirror ghost 判定（mirror 配置 + 根 + 占位名；fork 配置/标题均不属 ghost）。 */
function isGhostRootMirrorLocalRow(row: {
  parent_session_id?: string | null
  source?: string | null
  configuration?: unknown
  name?: string | null
}): boolean {
  if (!isMirrorConfiguration(row.configuration)) return false
  if (isNonRootLocalSessionRow(row)) return false
  if (isForkConfigurationSignal(row.configuration)) return false
  return isPlaceholderSessionName(row.name)
}

/** 目录 ghost root mirror 行判定（deterministic mirror id + agent_id 非空 + 占位名；TUI agent_id 空不算）。 */
function isGhostDirectoryMirrorRow(row: {
  id: string
  agent_id?: string | null
  name?: string | null
  agent_session_id?: string | null
}): boolean {
  const kernelId =
    typeof row.agent_session_id === 'string' ? row.agent_session_id.trim() : ''
  if (!kernelId) return false
  if (!isPlaceholderSessionName(row.name)) return false
  if (row.id !== kernelMirrorCherryId(kernelId)) return false
  const agentId = typeof row.agent_id === 'string' ? row.agent_id.trim() : ''
  return agentId !== ''
}

/**
 * SQL 谓词（NULL 安全）：根 kernel-mirror 行。
 * `json_extract` 对缺省键返回 SQL NULL —— `IS NULL` 分支覆盖 kind/父锚缺省形态。
 */
function rootKernelMirrorSql(): SQL {
  return sql`(
    json_extract(${sessionsTable.configuration}, '$.mirror') = 1
    AND (json_extract(${sessionsTable.configuration}, '$.kind') IS NULL OR json_extract(${sessionsTable.configuration}, '$.kind') = 'kernel-mirror')
    AND (json_extract(${sessionsTable.configuration}, '$.parentKernelId') IS NULL OR json_extract(${sessionsTable.configuration}, '$.parentKernelId') = '')
    AND (json_extract(${sessionsTable.configuration}, '$.parentCherryId') IS NULL OR json_extract(${sessionsTable.configuration}, '$.parentCherryId') = '')
  )`
}

/**
 * 2026-12-22 P2-1：root mirror 的 fork 配置 SQL 保护（sessionKind='fork' 或 forkParentSessionId 非空）。
 * fork 无标题时先落占位 `未命名`，不得被 ghost 谓词隐藏/误删。
 */
function forkMirrorConfigSql(): SQL {
  return sql`(
    LOWER(COALESCE(json_extract(${sessionsTable.configuration}, '$.sessionKind'), '')) = 'fork'
    OR COALESCE(json_extract(${sessionsTable.configuration}, '$.forkParentSessionId'), '') <> ''
  )`
}

/** root kernel-mirror ghost SQL 谓词（mirror 根 + 占位名 + 非 fork 配置）。 */
function ghostRootMirrorSql(): SQL {
  return sql`(
    ${rootKernelMirrorSql()}
    AND COALESCE(TRIM(${sessionsTable.name}), '') IN ('', 'eureka', '未命名')
    AND NOT ${forkMirrorConfigSql()}
  )`
}

/**
 * SQL 谓词（NULL 安全）：保留「非镜像行」+「非 ghost 根 kernel-mirror 行」，排除治理/委派子镜像
 * 与「root mirror + 占位名（空/eureka/未命名）」ghost（2026-12-22 root 根治：本地逃生门亦不可见；
 * P2-1 fork 配置保护不属 ghost）。
 * `json_extract(...) IS NOT 1` 对 NULL（无 mirror 键）判真 → 真用户行保留。
 */
function keepUserOrRootMirrorSql(): SQL {
  return sql`(
    json_extract(${sessionsTable.configuration}, '$.mirror') IS NOT 1
    OR (
      ${rootKernelMirrorSql()}
      AND NOT ${ghostRootMirrorSql()}
    )
  )`
}

/** 2026-12-22 root 根治：无条件排除 root mirror + 占位名 ghost（含 includeAllSources 逃生门；fork 配置除外）。 */
function excludeGhostRootMirrorSql(): SQL {
  return sql`NOT ${ghostRootMirrorSql()}`
}

function parseAccessiblePathsList(raw: unknown): string[] {
  if (Array.isArray(raw)) return raw.filter((item): item is string => typeof item === 'string')
  if (typeof raw === 'string' && raw !== '') {
    try {
      const parsed = JSON.parse(raw) as unknown
      if (Array.isArray(parsed)) return parsed.filter((item): item is string => typeof item === 'string')
    } catch {
      return []
    }
  }
  return []
}

/**
 * 行有效工程仓键：显式 workspace_key 优先；NULL/缺失时由 accessible_paths[0] 同源派生。
 * 毒化/空路径 → null（不归属任何显式工程仓）。
 */
function effectiveWorkspaceKeyOfRow(row: {
  workspace_key?: string | null
  accessible_paths?: unknown
}): string | null {
  const explicit = typeof row.workspace_key === 'string' ? row.workspace_key.trim() : ''
  if (explicit !== '') return explicit
  return workspaceKeyFromPaths(parseAccessiblePathsList(row.accessible_paths))
}

// ---- D1（2026-09-25 核镜像+来源过滤，变更档 20260925_模块0_D1登记链核镜像与来源过滤落地.md）----

/** D1 冻结契约：会话来源标记取值域（与并行渲染层 β 侧 zod schema 一致）。 */
export type SessionSource = 'user' | 'delegation' | 'governance' | 'channel' | 'test-bridge'

/** 治理三族名归一（大小写/连字符无关；与 registerChildSession 三族标准名同构）。 */
const GOVERNANCE_AGENT_FAMILY = new Set(['gn004', 'homura', 'geass'])

export function normalizeGovernanceAgentName(agent: string): 'GN-004' | 'Homura' | 'Geass' | null {
  const key = agent.toLowerCase().replace(/-/g, '')
  if (key === 'gn004') return 'GN-004'
  if (key === 'geass') return 'Geass'
  if (key === 'homura') return 'Homura'
  return null
}

/**
 * R5 F1b（2026-10-24）：`listChildSessions` 的 legacy `governance_type` 回落。
 *
 * 仅当会话名本身就是治理族标签（Geass / Homura / GN-004）才回落；task 子行的
 * name 是任务描述（「执行 sleep 300」），**不得**被当成治理类型（否则渲染层
 * `governanceFamilyOf` 会把全部委派子节点判为治理并剔出主树）。
 */
const legacyGovernanceTypeFromName = (name: string | null | undefined): string | null => {
  if (typeof name !== 'string' || name.trim() === '') return null
  return normalizeGovernanceAgentName(name)
}

/**
 * D1 子件②：来源分类纯函数。优先级（冻结）：
 *   cherry 侧显式标记（createSession 调用方传入 / registerChildSession governanceType）
 *   > 核 parentID + agent 推断（parentID 非空且 agent ∈ 治理三族名归一 → governance；
 *     parentID 非空否则 → delegation）
 *   > 渠道绑定 → channel
 *   > 缺省 'user'（data_0004 教训：必须有缺省兜底防 zod 单行毒化）。
 * 'test-bridge' 仅作可显式传入的标记值，不作自动判定的兜底。
 *
 * E19 修复①语义钉定（T9-J.3，2026-09-29）：`'user'` 回落 = **出生登记缺省值**，
 * 不是用户面断言——核镜像行出生（parentID 空、无 sourceHint、无 channelBound）
 * 恒回落 'user'（J.1 实证：左栏谓词命中行 53% 为镜像行）。「UI 默认只显用户面」
 * 由查询侧谓词兑现（listSessions 排除 mirror=1 行），本函数行为不变（兜底语义保留）。
 */
export function classifySessionSource(input: {
  explicitSource?: SessionSource | null
  parentID?: string | null
  agent?: string | null
  channelBound?: boolean
  /** 保留字段：标题规律归因（test-bridge）是显式标记的决策输入，本函数不做自动判定。 */
  title?: string | null
}): SessionSource {
  if (input.explicitSource) return input.explicitSource
  const parentID = (input.parentID ?? '').trim()
  if (parentID) {
    if (GOVERNANCE_AGENT_FAMILY.has((input.agent ?? '').toLowerCase().replace(/-/g, ''))) return 'governance'
    return 'delegation'
  }
  if (input.channelBound) return 'channel'
  return 'user'
}

/**
 * E5 子会话登记参数（T9-C.3，2026-09-27 变更档 20260927_模块0_普通子会话通路融合落地.md）：
 * 治理路径（opts 缺省 / kind='governance'）行为恒等现状——name 三族标准名、
 * source 'governance'、configuration {kind:'governance-child', governanceType}
 * （表驱动钉定，SessionService.test.ts G-10）。task 路径（kind='task'）：
 * name = 任务摘要截断、source 'delegation'、configuration 三要素
 * {kind:'task-child', taskSummary, parentRef, dispatchedAt}。
 */
export interface RegisterChildSessionOptions {
  kind?: 'governance' | 'task'
  /** task 路径任务摘要（核 title = description + ' (@agent subagent)'） */
  taskSummary?: string
  /** task 路径登记时间戳（E5 溯源要素） */
  dispatchedAt?: string
}

/** E5：任务摘要展示宽度（name 列截断上限；核 title 完整值存 configuration.taskSummary） */
const TASK_SUMMARY_NAME_MAX_LENGTH = 40

/** E5：task 路径 name = 摘要去签名后缀截断（'X (@eureka subagent)' → 'X'）。 */
function taskSummaryDisplayName(taskSummary: string): string {
  const stripped = taskSummary.replace(/\s*\(@\S+ subagent\)\s*$/, '').trim()
  const base = stripped || taskSummary
  return base.length > TASK_SUMMARY_NAME_MAX_LENGTH ? base.slice(0, TASK_SUMMARY_NAME_MAX_LENGTH) : base
}

/**
 * F-04 G3（2026-11-09）：治理子会话命名与普通 subagent 同构——以任务摘要为主体，
 * 追加治理族「最小特殊标识」（`任务（GN-004）`）。仅治理族标签（GN-004/Geass/Homura）
 * 具备该后缀；未知 governanceType 不加后缀（不伪造治理身份，E45）。
 * 总长沿用 `TASK_SUMMARY_NAME_MAX_LENGTH`（40），截断发生在任务主体而非族标签。
 */
function governanceDisplayName(family: string | null, taskSummary: string | undefined, fallback: string): string {
  const base = (taskSummary ?? '').trim()
  if (!base) return family ?? fallback
  const stripped = base.replace(/\s*\(@\S+ subagent\)\s*$/, '').trim() || base
  if (!family) return taskSummaryDisplayName(stripped)
  const suffix = `（${family}）`
  const room = Math.max(1, TASK_SUMMARY_NAME_MAX_LENGTH - suffix.length)
  const head = stripped.length > room ? stripped.slice(0, room) : stripped
  return `${head}${suffix}`
}


/** D1 子件③：核镜像登记输入（字段全部来自核 session 投影/事件载荷，均可缺省——登记器内部兜底）。 */
export interface KernelMirrorRegistration {
  kernelSessionId: string
  parentKernelSessionId?: string
  /**
   * FIX（2026-11-18）：Cherry 侧父会话 id（`session_...`）。核 `metadata.parentCherryId`
   * 持久化后的读面字段；优先于 `parentKernelSessionId` 解析父行（SSE 丢弃自愈）。
   */
  parentCherrySessionId?: string
  agent?: string
  title?: string
  sourceHint?: SessionSource
  channelBound?: boolean
  /** 2026-12-18 全量统一：内核 workspace_root（新会话归属依据；优先于最近活动会话仓/agent 默认）。 */
  workspaceRoot?: string
  /** 2026-12-22 root 根治：核 session_kind（fork / branch / compact / spawn；仅 fork 允许 root mirror 出生）。 */
  sessionKind?: string
  /** 2026-12-22 root 根治：核 fork 父会话 id（fork 是根分支，parentID 为空，仅作 lineage 信号）。 */
  forkParentSessionId?: string
}

export class SessionService extends BaseService {
  private static instance: SessionService | null = null
  private readonly modelFields: AgentModelField[] = ['model', 'plan_model', 'small_model']

  static getInstance(): SessionService {
    if (!SessionService.instance) {
      SessionService.instance = new SessionService()
    }
    return SessionService.instance
  }

  // ---- 2026-11-16 会话目录架构：根用户会话目录（workspace 级 SQLite）----

  /** 每进程每 workspace 只做一次有界 backfill（本地 DB → 目录）。 */
  private readonly directoryBackfilledWorkspaces = new Set<string>()

  /** 2026-12-12：每进程每 workspace 只做一次目录重复自愈（backfill 后触发）。 */
  private readonly directoryRepairedWorkspaces = new Set<string>()

  /** 2026-12-22：repair 失败有界重试计数（本地收敛失败时允许后续有限重试）。 */
  private readonly directoryRepairRetryCounts = new Map<string, number>()

  /** 2026-12-17：每进程每 workspace 只做一次目录错仓行自愈（backfill 后触发）。 */
  private readonly directoryWrongWorkspaceHealedWorkspaces = new Set<string>()

  /** 2026-12-22 root 根治：每进程每 workspace 只做一次 ghost mirror 目录行清理。 */
  private readonly directoryGhostMirrorHealedWorkspaces = new Set<string>()

  /**
   * 会话行 → 目录行。仅根 user 非 mirror 准入；source NULL 按 user 兜底
   * （与 listSessions 既有 `source IS NULL` 兼容语义一致）。非准入返回 null。
   */
  private rootRowFromSession(input: {
    id: string
    agent_id: string
    agent_type: string
    name?: string | null
    model?: string | null
    source?: string | null
    parent_session_id?: string | null
    accessible_paths?: string | string[] | null
    workspace_key?: string | null
    agent_session_id?: string | null
    configuration?: unknown
    created_at: string
    updated_at: string
  }): RootSessionRow | null {
    if ((input.parent_session_id ?? null) !== null) return null
    const source = input.source ?? 'user'
    if (source !== 'user') return null

    let configuration: unknown = input.configuration
    if (typeof configuration === 'string') {
      try {
        configuration = JSON.parse(configuration)
      } catch {
        configuration = null
      }
    }
    if (
      configuration !== null &&
      typeof configuration === 'object' &&
      (configuration as { mirror?: unknown }).mirror === true &&
      // 2026-11-28 语义收窄：根 kernel-mirror 行（真实根会话镜像）放行入目录；
      // 仅非根镜像（治理/委派子镜像）拒绝。
      !isRootKernelMirrorConfiguration(configuration)
    ) {
      return null
    }

    let paths: string[] = []
    if (Array.isArray(input.accessible_paths)) {
      paths = input.accessible_paths.filter((item): item is string => typeof item === 'string')
    } else if (typeof input.accessible_paths === 'string' && input.accessible_paths !== '') {
      try {
        const parsed = JSON.parse(input.accessible_paths) as unknown
        if (Array.isArray(parsed)) paths = parsed.filter((item): item is string => typeof item === 'string')
      } catch {
        paths = []
      }
    }

    return {
      id: input.id,
      agent_id: input.agent_id,
      agent_type: input.agent_type,
      name: input.name ?? '',
      model: input.model ?? '',
      source: 'user',
      parent_session_id: null,
      accessible_paths: paths,
      workspace_key: input.workspace_key ?? null,
      agent_session_id:
        typeof input.agent_session_id === 'string' && input.agent_session_id.trim() !== ''
          ? input.agent_session_id
          : null,
      content_state:
        typeof input.agent_session_id === 'string' && input.agent_session_id.trim() !== ''
          ? 'available'
          : 'archived',
      configuration: input.configuration ?? null,
      created_at: input.created_at,
      updated_at: input.updated_at
    }
  }

  /**
   * 2026-12-18 跨实例一致性：写目录前若目录 live 行已有非空 name，则保留目录显示名
   * （防止本实例旧本地 name 在普通 patch / 映射同步时回滚另一实例刚做的改名）。
   * 目录无行 / name 空 / 读取失败 → 保留本地 rootRow。
   */
  private async preserveDirectoryDisplayName(
    rootRow: RootSessionRow,
    workspaceKey: string,
    id: string
  ): Promise<RootSessionRow> {
    try {
      const directoryRow = await getRootSessionById(workspaceKey, id)
      const directoryName = typeof directoryRow?.name === 'string' ? directoryRow.name.trim() : ''
      if (directoryName !== '') {
        return { ...rootRow, name: directoryRow.name }
      }
    } catch {
      // 目录读取失败 → 保持 rootRow 本地 name（投影非真相源）
    }
    return rootRow
  }

  /**
   * 2026-12-18 搬仓误归档修复：空 kernel id 的本地活会话（新建、尚无映射）由
   * rootRowFromSession 默认产出 archived；若既有目录行（含已 tombstone 的旧仓行）明确为
   * available，则把 available 保留到待 upsert 的目录行。历史 archived 行 / 无既有行保持原状。
   */
  private async preserveAvailableContentState(
    rootRow: RootSessionRow,
    workspaceKeys: Array<string | null | undefined>,
    id: string
  ): Promise<RootSessionRow> {
    if (rootRow.content_state === 'available') return rootRow
    const seen = new Set<string>()
    for (const raw of workspaceKeys) {
      const key = typeof raw === 'string' ? raw.trim() : ''
      if (!key || seen.has(key)) continue
      seen.add(key)
      try {
        const existing = await getRootSessionByIdIncludingDeleted(key, id)
        if (existing?.content_state === 'available') {
          return { ...rootRow, content_state: 'available' }
        }
      } catch {
        // 目录读取失败 → 保持 rootRow 默认状态（投影非真相源）
      }
    }
    return rootRow
  }

  /**
   * 远端目录行（本地无行）→ 合成摘要。
   * agent_session_id 透传（供点击 getSession 物化 shadow）；无 kernel id 时
   * content_state='archived'，UI 可显式标记不可打开（不在 list 热路径物化）。
   */
  private synthesizeDirectorySession(row: RootSessionRow): GetAgentSessionResponse {
    const kernelId = typeof row.agent_session_id === 'string' && row.agent_session_id.trim() !== ''
      ? row.agent_session_id
      : null
    return {
      id: row.id,
      agent_id: row.agent_id,
      agent_type: row.agent_type,
      name: row.name,
      description: undefined,
      accessible_paths: Array.isArray(row.accessible_paths) ? row.accessible_paths : [],
      instructions: undefined,
      model: row.model ?? '',
      plan_model: undefined,
      small_model: undefined,
      mcps: [],
      allowed_tools: undefined,
      slash_commands: [],
      source: row.source ?? 'user',
      workspace_key: row.workspace_key ?? undefined,
      agent_session_id: kernelId,
      content_state: row.content_state ?? (kernelId ? 'available' : 'archived'),
      tools: [],
      created_at: row.created_at,
      updated_at: row.updated_at
    } as unknown as GetAgentSessionResponse
  }

  /** 本地行工具面装配（与 listSessions 既有阶段同构）。 */
  private async attachSessionTools(
    sessions: GetAgentSessionResponse[],
    context: { agentId?: string; stage: string }
  ): Promise<void> {
    await Promise.all(
      sessions.map(async (session) => {
        try {
          const { tools, legacyIdMap } = await this.listMcpTools(session.agent_type, session.mcps)
          session.tools = tools
          session.allowed_tools = this.normalizeAllowedTools(session.allowed_tools, session.tools, legacyIdMap)
        } catch (error) {
          logger.error(`listSessions: ${context.stage} tools stage failed`, {
            agentId: context.agentId,
            sessionId: session.id,
            agentType: session.agent_type,
            mcpsType: typeof session.mcps,
            allowedToolsType: typeof session.allowed_tools,
            message: error instanceof Error ? error.message : String(error),
            stack: error instanceof Error ? error.stack : undefined
          })
          throw error
        }
      })
    )
  }

  /**
   * 有界 backfill：首次 list 时把本地 DB 中本仓根 user 非 mirror 行 upsert 进目录。
   * 每进程每 workspace 只尝试一次；失败只 warn（本地 DB 仍是真相源）。
   */
  private async backfillWorkspaceDirectoryOnce(workspaceKey: string): Promise<void> {
    if (this.directoryBackfilledWorkspaces.has(workspaceKey)) return
    this.directoryBackfilledWorkspaces.add(workspaceKey)
    try {
      // 2026-12-18 跨实例一致性：先取目录已知 id（含墓碑）；已存在行一律跳过——
      // 不覆盖另一实例刚改的 name/sort_order，不复活已 tombstone 行。
      const knownIds = await listKnownRootSessionIds(workspaceKey)
      if (knownIds === null) {
        // 目录不可用/读取失败：不得当作空集覆盖；移除 once 标记允许后续重试。
        this.directoryBackfilledWorkspaces.delete(workspaceKey)
        logger.warn('workspace session directory known-id preload unavailable; backfill deferred', {
          workspaceKey
        })
      } else {
        const database = await this.getDatabase()
        const pageSize = 500
        const maxBatches = 40
        for (let batchIndex = 0; batchIndex < maxBatches; batchIndex++) {
          const rows = await database
            .select()
            .from(sessionsTable)
            .where(
              and(
                isNull(sessionsTable.parent_session_id),
                or(eq(sessionsTable.source, 'user'), isNull(sessionsTable.source)),
                // 2026-11-28：非根镜像排除（保留非镜像 + 根 kernel-mirror）
                keepUserOrRootMirrorSql(),
                // 归属谓词：本仓行 OR（NULL workspace 的根 kernel-mirror 行）。
                // 2026-12-17 人类裁决（左侧会话栏按当前工程仓严格过滤）：NULL 行仅作
                // 「尚未回填」兼容候选，必须在 TS 侧按 accessible_paths 派生归属校验
                // === 当前 workspaceKey 后才 upsert；不得把属于别的仓的 NULL 旧行灌进本仓目录。
                or(
                  eq(sessionsTable.workspace_key, workspaceKey),
                  and(isNull(sessionsTable.workspace_key), rootKernelMirrorSql())
                )
              )
            )
            .orderBy(desc(sessionsTable.created_at))
            .limit(pageSize)
            .offset(batchIndex * pageSize)

          const rootRows = rows
            .filter((row) => effectiveWorkspaceKeyOfRow(row as unknown as { workspace_key?: string | null; accessible_paths?: unknown }) === workspaceKey)
            .map((row) => this.rootRowFromSession(row as unknown as Parameters<SessionService['rootRowFromSession']>[0]))
            .filter((row): row is RootSessionRow => row !== null)
          const missingRows = rootRows.filter((row) => !knownIds.has(row.id))
          if (missingRows.length > 0) {
            const upserted = await upsertRootSessions(workspaceKey, missingRows)
            if (!upserted) {
              // 2026-12-17 N2：投影写入返回 false（目录不可用/批量写失败）→ 移除 once 标记允许后续重试。
              this.directoryBackfilledWorkspaces.delete(workspaceKey)
              break
            }
            for (const row of missingRows) knownIds.add(row.id)
          }
          if (rows.length < pageSize) break
        }
      }
    } catch (error) {
      // 2026-12-17 #7：失败时移除标记，允许本进程后续列表调用重试（瞬时锁/权限/DB 抖动自愈）。
      this.directoryBackfilledWorkspaces.delete(workspaceKey)
      logger.warn('workspace session directory backfill failed (degraded; local DB is truth)', {
        workspaceKey,
        error: error instanceof Error ? error.message : String(error)
      })
    }
    // 2026-12-22：repair/heal 顺序统一移到 listSessionsFromWorkspaceDirectory（heal 先于 repair，
    // 防错仓目录行被选为 keeper 后又被 tombstone 导致本地会话消失）。
  }

  /**
   * 2026-12-22：本地会话行 id 收敛到共享目录 keeper id（幂等、事务内先重指后删除）。
   * - 本地已有 keeper 行 → 合并：重指全部引用后删除旧行，补写 kernel id / 目录显示字段；
   * - 本地无 keeper 行 → 克隆旧行为 keeper（先以 agent_session_id=null 避开唯一索引），
   *   重指引用并删除旧行，再回写原 kernel id。
   * 覆盖引用面：sessions.parent_session_id / session_messages.session_id /
   * task_run_logs.session_id / channels.session_id / configuration.parentCherryId。
   */
  private async convergeLocalSessionIdToKeeper(
    oldId: string,
    keeperId: string,
    kernelId: string,
    keeperMeta?: Pick<RootSessionRow, 'name' | 'accessible_paths' | 'workspace_key'>
  ): Promise<boolean> {
    if (!oldId || !keeperId || oldId === keeperId) return false
    const database = await this.getDatabase()
    const now = new Date().toISOString()
    let changed = false
    await database.transaction(async (tx) => {
      const oldRows = await tx.select().from(sessionsTable).where(eq(sessionsTable.id, oldId)).limit(1)
      const oldRow = oldRows[0]
      if (!oldRow) return
      const oldKernel = typeof oldRow.agent_session_id === 'string' ? oldRow.agent_session_id.trim() : ''
      if (oldKernel !== '' && oldKernel !== kernelId) {
        logger.warn('convergeLocalSessionIdToKeeper refused: old row kernel mismatch', {
          oldId,
          oldKernel,
          kernelId,
          keeperId
        })
        return
      }
      // 2026-12-22 P1-2：child / 非 user 来源 / 带父锚本地行不得被当作 root keeper 收敛。
      if (isNonRootLocalSessionRow(oldRow)) {
        logger.warn('convergeLocalSessionIdToKeeper refused: old row is child/non-root', {
          oldId,
          keeperId,
          kernelId
        })
        return
      }
      const keeperRows = await tx.select().from(sessionsTable).where(eq(sessionsTable.id, keeperId)).limit(1)
      const keeperRow = keeperRows[0]
      if (keeperRow) {
        const keeperKernel =
          typeof keeperRow.agent_session_id === 'string' ? keeperRow.agent_session_id.trim() : ''
        if (keeperKernel !== '' && keeperKernel !== kernelId) {
          logger.warn('convergeLocalSessionIdToKeeper refused: keeper kernel mismatch', {
            oldId,
            keeperId,
            keeperKernel,
            kernelId
          })
          return
        }
      }
      const metaName = typeof keeperMeta?.name === 'string' ? keeperMeta.name.trim() : ''
      const metaPaths = Array.isArray(keeperMeta?.accessible_paths)
        ? keeperMeta.accessible_paths.filter((item): item is string => typeof item === 'string')
        : []
      const metaWsRaw = typeof keeperMeta?.workspace_key === 'string' ? keeperMeta.workspace_key.trim() : ''
      const metaWorkspaceKey = metaWsRaw !== '' ? workspaceKeyOf(metaWsRaw) : null
      const oldPaths = parseAccessiblePathsList(oldRow.accessible_paths)
      const oldWsRaw = typeof oldRow.workspace_key === 'string' ? oldRow.workspace_key.trim() : ''
      const oldWsKey = oldWsRaw !== '' ? workspaceKeyOf(oldWsRaw) : null
      const metaRealName = metaName !== '' && !isPlaceholderNameForKernel(metaName, kernelId)

      const repointRefs = async (fromId: string, toId: string): Promise<void> => {
        // 排除 keeper 自身：避免 keeper 原 parent 指向 old 时被改成自指。
        await tx
          .update(sessionsTable)
          .set({ parent_session_id: toId, updated_at: now })
          .where(and(eq(sessionsTable.parent_session_id, fromId), ne(sessionsTable.id, toId)))
        await tx
          .update(sessionMessagesTable)
          .set({ session_id: toId })
          .where(eq(sessionMessagesTable.session_id, fromId))
        await tx
          .update(taskRunLogsTable)
          .set({ session_id: toId })
          .where(eq(taskRunLogsTable.session_id, fromId))
        await tx
          .update(channelsTable)
          .set({ sessionId: toId })
          .where(eq(channelsTable.sessionId, fromId))
        const anchored = await tx
          .select({
            id: sessionsTable.id,
            parent_session_id: sessionsTable.parent_session_id,
            configuration: sessionsTable.configuration
          })
          .from(sessionsTable)
          .where(sql`json_extract(${sessionsTable.configuration}, '$.parentCherryId') = ${fromId}`)
        for (const row of anchored) {
          if (row.id === toId) continue // keeper 自身在 merge update 中清理旧父锚
          const config = parseSessionConfiguration(row.configuration)
          if (!config || config.parentCherryId !== fromId) continue
          await tx
            .update(sessionsTable)
            .set({
              configuration: JSON.stringify({ ...config, parentCherryId: toId }),
              ...(row.parent_session_id == null ? { parent_session_id: toId } : {}),
              updated_at: now
            })
            .where(eq(sessionsTable.id, row.id))
        }
      }

      const keeperIsRealUiNeutral = keeperId !== kernelMirrorCherryId(kernelId) && metaName === '未命名'
      if (keeperRow) {
        const keeperName = typeof keeperRow.name === 'string' ? keeperRow.name.trim() : ''
        const oldName = typeof oldRow.name === 'string' ? oldRow.name.trim() : ''
        const chosenName = metaRealName
          ? metaName
          : !isPlaceholderNameForKernel(keeperName, kernelId)
            ? keeperName
            : keeperIsRealUiNeutral
              ? '未命名'
              : !isPlaceholderNameForKernel(oldName, kernelId)
                ? oldName
                : '未命名'
        const keeperPaths = parseAccessiblePathsList(keeperRow.accessible_paths)
        // 2026-12-22 P3：protect local extra IDE roots——metaPaths 仅在本地 paths 为空时补齐，
        // 本地已有 paths 保留并合并去重（目录空泛/meta 只含首 root 不得丢掉额外 root）。
        const mergedLocalPaths: string[] = []
        for (const item of [...keeperPaths, ...oldPaths]) {
          if (typeof item === 'string' && item.trim() !== '' && !mergedLocalPaths.includes(item)) {
            mergedLocalPaths.push(item)
          }
        }
        const nextPaths = mergedLocalPaths.length > 0 ? mergedLocalPaths : metaPaths
        const keeperWsRaw =
          typeof keeperRow.workspace_key === 'string' ? keeperRow.workspace_key.trim() : ''
        const nextWsKey =
          workspaceKeyFromPaths(nextPaths) ??
          (keeperWsRaw !== '' ? workspaceKeyOf(keeperWsRaw) : null) ??
          metaWorkspaceKey ??
          oldWsKey
        const keeperKernel =
          typeof keeperRow.agent_session_id === 'string' ? keeperRow.agent_session_id.trim() : ''

        const update: Record<string, unknown> = { updated_at: now, name: chosenName }
        if (keeperKernel === '' && kernelId) update.agent_session_id = kernelId
        if (nextPaths.length > 0) update.accessible_paths = JSON.stringify(nextPaths)
        if (nextWsKey) update.workspace_key = nextWsKey
        const keeperRecord = keeperRow as unknown as Record<string, unknown>
        const oldRecord = oldRow as unknown as Record<string, unknown>
        for (const field of [
          'description',
          'model',
          'plan_model',
          'small_model',
          'instructions',
          'mcps',
          'allowed_tools',
          'slash_commands'
        ]) {
          if (isEmptyFieldValue(keeperRecord[field]) && !isEmptyFieldValue(oldRecord[field])) {
            update[field] = oldRecord[field]
          }
        }
        const mergedConfiguration = mergeConfigurationFields(keeperRow.configuration, oldRow.configuration)
        if (mergedConfiguration !== null) update.configuration = mergedConfiguration
        if (typeof update.configuration === 'string') {
          const parsedConfig = parseSessionConfiguration(update.configuration)
          if (parsedConfig && parsedConfig.parentCherryId === oldId) {
            delete parsedConfig.parentCherryId
            update.configuration = Object.keys(parsedConfig).length > 0 ? JSON.stringify(parsedConfig) : null
          }
        }
        if ((keeperRow.sort_order ?? 0) === 0 && (oldRow.sort_order ?? 0) !== 0) {
          update.sort_order = oldRow.sort_order
        }
        if (isEmptyFieldValue(keeperRow.created_at) && !isEmptyFieldValue(oldRow.created_at)) {
          update.created_at = oldRow.created_at
        }
        if (isEmptyFieldValue(keeperRow.source) && !isEmptyFieldValue(oldRow.source)) {
          update.source = oldRow.source
        }
        if (keeperRow.parent_session_id === oldId) update.parent_session_id = null

        await repointRefs(oldId, keeperId)
        await tx.delete(sessionsTable).where(eq(sessionsTable.id, oldId))
        await tx.update(sessionsTable).set(update as Partial<SessionRow>).where(eq(sessionsTable.id, keeperId))
        changed = true
        return
      }

      const oldName = typeof oldRow.name === 'string' ? oldRow.name.trim() : ''
      const cloneName = metaRealName
        ? metaName
        : keeperIsRealUiNeutral
          ? '未命名'
          : !isPlaceholderNameForKernel(oldName, kernelId)
            ? oldName
            : '未命名'
      const clonePaths = oldPaths.length > 0 ? oldPaths : metaPaths
      const clone: Record<string, unknown> = {
        ...(oldRow as unknown as Record<string, unknown>),
        id: keeperId,
        name: cloneName,
        agent_session_id: null,
        updated_at: now
      }
      // 2026-12-22 第四轮 P1-A/P1-B：收敛到真实 UI keeper id（非 deterministic mirror id）时
      // 剥离旧 mirror 结构性配置，避免收敛后的真实行仍被 ghost 谓词隐藏/误判。
      if (keeperId !== kernelMirrorCherryId(kernelId)) {
        clone.configuration = stripMirrorStructureFromConfiguration(oldRow.configuration)
      }
      if (clonePaths.length > 0) clone.accessible_paths = JSON.stringify(clonePaths)
      const cloneWsKey = workspaceKeyFromPaths(clonePaths) ?? metaWorkspaceKey ?? oldWsKey
      if (cloneWsKey) clone.workspace_key = cloneWsKey
      await tx.insert(sessionsTable).values(clone as typeof sessionsTable.$inferInsert)
      await repointRefs(oldId, keeperId)
      await tx.delete(sessionsTable).where(eq(sessionsTable.id, oldId))
      const nextKernel = oldKernel || kernelId
      if (nextKernel) {
        await tx
          .update(sessionsTable)
          .set({ agent_session_id: nextKernel, updated_at: now })
          .where(eq(sessionsTable.id, keeperId))
      }
      changed = true
    })
    return changed
  }

  /** 2026-12-22：同 kernel live 重复组 keeper 确定性选择（跨实例一致，不依赖本地 owner）。 */
  private chooseDuplicateKeeperId(kernelId: string, group: RootSessionRow[]): string {
    const mirrorId = kernelMirrorCherryId(kernelId)
    const realUiRows = group.filter((row) => row.id !== mirrorId)
    const pool = realUiRows.length > 0 ? realUiRows : group
    const sorted = [...pool].sort((a, b) => {
      const ca = a.created_at ?? ''
      const cb = b.created_at ?? ''
      if (ca !== cb) return ca < cb ? -1 : 1
      return a.id < b.id ? -1 : a.id > b.id ? 1 : 0
    })
    return sorted[0]?.id ?? group[0].id
  }

  /** 2026-12-22 P2-2：repair 失败有界重试（最多 3 次；失败后移除 once 标记允许后续列表重试）。 */
  private scheduleDirectoryRepairRetry(workspaceKey: string, reason: string): void {
    const maxAttempts = 3
    const attempt = (this.directoryRepairRetryCounts.get(workspaceKey) ?? 0) + 1
    this.directoryRepairRetryCounts.set(workspaceKey, attempt)
    const retryable = attempt <= maxAttempts
    if (retryable) this.directoryRepairedWorkspaces.delete(workspaceKey)
    logger.warn('workspace directory duplicate repair retry scheduled', {
      workspaceKey,
      attempt,
      maxAttempts,
      retryable,
      reason
    })
  }

  /**
   * 2026-12-22 会话二重投影修复：目录重复幂等收敛（每进程每 workspace 一次）。
   *
   * 语义（活行 deleted=0，同 `agent_session_id` 即同一核会话）：
   * 1) 先过滤/忽略错仓目录行（heal 先于 repair 兜底，防错仓行被选 keeper 后又被 tombstone）。
   * 2) 本地同 kernel 仅有 child/非 user/带父锚行时：目录 root 行为泄漏行 → tombstone 目录行，
   *    绝不把 child 收敛成 root keeper（P1-2）。
   * 3) 重复组跨实例确定性选 keeper：优先 id != kernelMirrorCherryId(kernelId) 的真实 UI 行，
   *    否则按 created_at / id 字典序最早；tombstone 组内其余目录行（含远端行）。
   * 4) 本地 root 同 kernel 行 id != keeper → 事务内收敛到 keeper id（保留本地数据与引用）；
   *    失败时记录 failedLocalOldIds、不 tombstone 对应 loser、按 P2-2 有界重试。
   */
  private async repairWorkspaceDirectoryDuplicatesOnce(workspaceKey: string): Promise<void> {
    if (this.directoryRepairedWorkspaces.has(workspaceKey)) return
    this.directoryRepairedWorkspaces.add(workspaceKey)
    try {
      const allRows = await listAllLiveRootSessions(workspaceKey)
      if (allRows.length === 0) {
        // 2026-12-17 N2：目录暂不可用返回 [] 与真为空不可区分 → 移除 once 标记允许后续重试。
        this.directoryRepairedWorkspaces.delete(workspaceKey)
        return
      }
      // 2026-12-22 P2-1：repair 自身也剔除错仓行（不依赖 heal 顺序，防错仓 keeper 污染）。
      const rows = allRows.filter((row) => {
        const derived = workspaceKeyFromPaths(row.accessible_paths)
        return derived === null || derived === workspaceKey
      })
      if (rows.length === 0) return

      const database = await this.getDatabase()
      const localRows = await database.select().from(sessionsTable).where(sql`1 = 1`)
      const localIds = new Set<string>()
      const idIsMirror = new Map<string, boolean>()
      const localNonRootById = new Map<string, boolean>()
      const localKernelById = new Map<string, string>()
      const localIdsByKernel = new Map<string, string[]>()
      for (const row of localRows) {
        localIds.add(row.id)
        idIsMirror.set(row.id, isMirrorConfiguration(row.configuration))
        localNonRootById.set(row.id, isNonRootLocalSessionRow(row))
        const ks = typeof row.agent_session_id === 'string' ? row.agent_session_id.trim() : ''
        localKernelById.set(row.id, ks)
        if (!ks) continue
        const list = localIdsByKernel.get(ks) ?? []
        list.push(row.id)
        localIdsByKernel.set(ks, list)
      }

      const byKernel = new Map<string, RootSessionRow[]>()
      for (const row of rows) {
        const ks = typeof row.agent_session_id === 'string' ? row.agent_session_id.trim() : ''
        if (!ks) continue
        const group = byKernel.get(ks) ?? []
        group.push(row)
        byKernel.set(ks, group)
      }

      const tombstones = new Set<string>()
      const keeperByKernel = new Map<string, RootSessionRow>()
      const extraLocalOldIdsByKernel = new Map<string, Set<string>>()
      let dupGroups = 0
      let convergedGroups = 0
      let leakedChildRows = 0
      for (const [ks, group] of byKernel) {
        const localForKernel = localIdsByKernel.get(ks) ?? []
        const hasLocalChild = localForKernel.some((id) => localNonRootById.get(id) === true)
        const hasLocalRoot = localForKernel.some((id) => localNonRootById.get(id) !== true)
        if (hasLocalChild && !hasLocalRoot) {
          // 目录 root 行（source=user,parent=null）与本地 child/delegation 同 kernel：
          // 泄漏 root 行；tombstone 目录行，保留本地 child，不把 child 提升为 root keeper。
          leakedChildRows += group.length
          for (const row of group) tombstones.add(row.id)
          logger.warn('workspace directory root row leaks local child kernel; tombstoning directory rows', {
            workspaceKey,
            kernelId: ks,
            directoryIds: group.map((row) => row.id),
            localChildIds: localForKernel
          })
          continue
        }
        const keeperId = group.length >= 2 ? this.chooseDuplicateKeeperId(ks, group) : group[0].id
        const keeperRow = group.find((row) => row.id === keeperId) ?? group[0]
        keeperByKernel.set(ks, keeperRow)
        if (group.length < 2) continue
        dupGroups++
        convergedGroups++
        const extra = extraLocalOldIdsByKernel.get(ks) ?? new Set<string>()
        for (const row of group) {
          if (row.id === keeperId) continue
          tombstones.add(row.id)
          if (localIds.has(row.id) && localNonRootById.get(row.id) !== true) {
            const lk = localKernelById.get(row.id) ?? ''
            // 本地行自身有 kernel id 时走 localIdsByKernel；此处补无 kernel id 的本地镜像 loser
            if (lk === '' || (idIsMirror.get(row.id) === true && lk === ks)) extra.add(row.id)
          }
        }
        extraLocalOldIdsByKernel.set(ks, extra)
      }

      let localConverged = 0
      const failedLocalOldIds = new Set<string>()
      for (const [ks, keeperRow] of keeperByKernel) {
        const candidates = new Set<string>(localIdsByKernel.get(ks) ?? [])
        for (const id of extraLocalOldIdsByKernel.get(ks) ?? []) candidates.add(id)
        for (const oldId of candidates) {
          if (oldId === keeperRow.id) continue
          if (localNonRootById.get(oldId) === true) continue // child 永不收敛成 root keeper
          const lk = localKernelById.get(oldId) ?? ''
          if (lk !== '' && lk !== ks) continue
          try {
            const moved = await this.convergeLocalSessionIdToKeeper(oldId, keeperRow.id, ks, keeperRow)
            if (moved) localConverged++
          } catch (error) {
            failedLocalOldIds.add(oldId)
            logger.warn('workspace directory duplicate repair: local id convergence failed (non-fatal)', {
              workspaceKey,
              kernelId: ks,
              oldId,
              keeperId: keeperRow.id,
              error: error instanceof Error ? error.message : String(error)
            })
          }
        }
      }

      const tombstoneIds = [...tombstones].filter((id) => !failedLocalOldIds.has(id))
      let tombstoned = 0
      let tombstoneFailed = false
      if (tombstoneIds.length > 0) {
        const ok = await tombstoneRootSessions(workspaceKey, tombstoneIds)
        tombstoned = ok ? tombstoneIds.length : 0
        if (!ok) tombstoneFailed = true
      }
      if (failedLocalOldIds.size > 0) {
        logger.warn('workspace directory duplicate repair: retaining loser rows for retry', {
          workspaceKey,
          failedLocalIds: [...failedLocalOldIds]
        })
      }
      // 2026-12-22 P3：只有整体成功才清零重试计数；tombstone 失败不得被 else 重置。
      if (failedLocalOldIds.size > 0 || tombstoneFailed) {
        this.scheduleDirectoryRepairRetry(
          workspaceKey,
          failedLocalOldIds.size > 0 ? 'local-convergence-failed' : 'tombstone-failed'
        )
      } else {
        this.directoryRepairRetryCounts.delete(workspaceKey)
      }
      logger.info('workspace directory duplicate repair', {
        workspaceKey,
        scanned: rows.length,
        dupGroups,
        convergedGroups,
        tombstoned,
        localConverged,
        leakedChildRows
      })
    } catch (error) {
      // 2026-12-17 #7：失败移除标记允许后续重试（P2-2 有界 3 次）。
      this.scheduleDirectoryRepairRetry(workspaceKey, 'exception')
      logger.warn('workspace directory duplicate repair failed (non-fatal)', {
        workspaceKey,
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }

  /**
   * 2026-12-22 目录错仓行自愈（每进程每 workspace 一次，幂等、bounded、失败只 warn）：
   * 1) 目录行自身自证：`accessible_paths[0]` 派生 key 非空且 ≠ 当前 workspaceKey → tombstone
   *    （不依赖本地行，跨实例/远端行同样处理）；
   * 2) 目录行 paths 为空/无效时谨慎兜底：仅当本地存在对应行且其 `accessible_paths` 派生 key
   *    非空 ≠ 当前 workspaceKey → tombstone；
   * 无任何依据（空 paths 且无本地行）保守保留。
   */
  private async healWrongWorkspaceDirectoryRowsOnce(workspaceKey: string): Promise<void> {
    if (this.directoryWrongWorkspaceHealedWorkspaces.has(workspaceKey)) return
    this.directoryWrongWorkspaceHealedWorkspaces.add(workspaceKey)
    try {
      const rows = await listAllLiveRootSessions(workspaceKey)
      if (rows.length === 0) {
        // 2026-12-17 N2：目录暂不可用返回 [] 与真为空不可区分 → 移除 once 标记允许后续重试。
        this.directoryWrongWorkspaceHealedWorkspaces.delete(workspaceKey)
        return
      }

      const stale = new Set<string>()
      const unresolvedIds: string[] = []
      const legacyEurekaIds: string[] = []
      for (const row of rows) {
        // 2026-12-22 收尾：legacy 默认幽灵清理——无 kernel 映射（空/空白）且 name='eureka'
        // 的目录 root 行 = 旧 ensureDefaultSession 幽灵，无法打开 → tombstone 目录行即可
        // （本地不删；backfill knownIds 含墓碑不复活）。有 kernel 的真实用户 eureka 不动。
        const name = typeof row.name === 'string' ? row.name.trim() : ''
        const kernel = typeof row.agent_session_id === 'string' ? row.agent_session_id.trim() : ''
        if (name === 'eureka' && kernel === '') {
          legacyEurekaIds.push(row.id)
          continue
        }
        const derived = workspaceKeyFromPaths(row.accessible_paths)
        if (derived !== null) {
          if (derived !== workspaceKey) stale.add(row.id)
          continue
        }
        unresolvedIds.push(row.id)
      }

      if (legacyEurekaIds.length > 0) {
        // 2026-12-22 P2-2：仅当本地无同 id 非 mirror 行或本地无 messages 才 tombstone；
        // 本地非 mirror 且有 messages = 真实用户会话，保留（不因名字误删）；旧 archived 空会话仍清理。
        const database = await this.getDatabase()
        const localById = new Map<string, SessionRow>()
        const hasLocalMessages = new Set<string>()
        const batchSize = 500
        for (let index = 0; index < legacyEurekaIds.length; index += batchSize) {
          const ids = legacyEurekaIds.slice(index, index + batchSize)
          const localRows = await database.select().from(sessionsTable).where(inArray(sessionsTable.id, ids))
          for (const local of localRows) localById.set(local.id, local)
          const messageRows = await database
            .select({ session_id: sessionMessagesTable.session_id })
            .from(sessionMessagesTable)
            .where(inArray(sessionMessagesTable.session_id, ids))
          for (const messageRow of messageRows) {
            const sid = typeof messageRow.session_id === 'string' ? messageRow.session_id : ''
            if (sid !== '') hasLocalMessages.add(sid)
          }
        }
        for (const id of legacyEurekaIds) {
          const local = localById.get(id)
          const localNonMirror = !!local && !isMirrorConfiguration(local.configuration)
          if (localNonMirror && hasLocalMessages.has(id)) continue
          stale.add(id)
        }
      }

      if (unresolvedIds.length > 0) {
        const database = await this.getDatabase()
        const localById = new Map<string, string | null>()
        const batchSize = 500
        for (let index = 0; index < unresolvedIds.length; index += batchSize) {
          const ids = unresolvedIds.slice(index, index + batchSize)
          const localRows = await database
            .select({
              id: sessionsTable.id,
              accessible_paths: sessionsTable.accessible_paths
            })
            .from(sessionsTable)
            .where(inArray(sessionsTable.id, ids))
          for (const local of localRows) {
            localById.set(local.id, local.accessible_paths ?? null)
          }
        }
        for (const id of unresolvedIds) {
          if (!localById.has(id)) continue
          const derivedFromLocal = workspaceKeyFromPaths(parseAccessiblePathsList(localById.get(id)))
          if (derivedFromLocal !== null && derivedFromLocal !== workspaceKey) stale.add(id)
        }
      }

      if (stale.size === 0) return
      const staleIds = [...stale]
      const ok = await tombstoneRootSessions(workspaceKey, staleIds)
      if (!ok) this.directoryWrongWorkspaceHealedWorkspaces.delete(workspaceKey)
      logger.info('workspace directory wrong-workspace/legacy-ghost rows healed', {
        workspaceKey,
        scanned: rows.length,
        tombstoned: ok ? staleIds.length : 0
      })
    } catch (error) {
      // 2026-12-17 #7：失败移除标记允许后续重试。
      this.directoryWrongWorkspaceHealedWorkspaces.delete(workspaceKey)
      logger.warn('workspace directory wrong-workspace heal failed (non-fatal)', {
        workspaceKey,
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }

  /**
   * 2026-12-22 root 根治（第四轮回修）：ghost root mirror 清理（heal 阶段）。
   *
   * ghost 目录行判定（root user + 有 kernel id + 占位名 + 非 fork）：
   *  a) 本地**同 id** 存在 root mirror（非 fork）且该 mirror 名仍占位 → ghost；
   *     （禁止用 localMirrorAtKernel 跨 id 作为证据——否则真实 UI `未命名` 随机 id 行会被误删）
   *  b) deterministic mirror id && agent_id 非空 && 本地无同 kernel 非 mirror 合法根行；
   *     （TUI/桥 agent_id 空 deterministic 行保留）
   *  c) name='eureka' && agent_id 非空 && 本地无同 id/同 kernel 非 mirror 合法根行
   *     （P2-4 远端随机 id 无本地映射的旧 eureka ghost）。
   * 本地 mirror 有真实非占位 title 而目录仍是占位名 → 不 tombstone，把真实 title 同步到目录（P2-3）。
   * fork 配置/标题保护不删（P2-1）。ghost 目录行 → tombstone（不是改名）；本地 ghost 行不删 DB。
   */
  private async healGhostMirrorSessionsOnce(workspaceKey: string): Promise<void> {
    if (this.directoryGhostMirrorHealedWorkspaces.has(workspaceKey)) return
    this.directoryGhostMirrorHealedWorkspaces.add(workspaceKey)
    try {
      const directoryRows = (await listAllLiveRootSessions(workspaceKey)).filter((row) => {
        const derived = workspaceKeyFromPaths(row.accessible_paths)
        return derived === null || derived === workspaceKey
      })
      if (directoryRows.length === 0) {
        this.directoryGhostMirrorHealedWorkspaces.delete(workspaceKey)
        return
      }
      const database = await this.getDatabase()
      const localRows = await database.select().from(sessionsTable).where(sql`1 = 1`)
      const localAllById = new Map<string, SessionRow>()
      const localMirrorRootById = new Map<string, SessionRow>()
      const localMirrorRootByKernel = new Map<string, SessionRow[]>()
      const localNonMirrorRootById = new Set<string>()
      const localNonMirrorRootByKernel = new Set<string>()
      const localForkRootById = new Set<string>()
      const localForkRootByKernel = new Set<string>()
      for (const row of localRows) {
        localAllById.set(row.id, row)
        if (isNonRootLocalSessionRow(row)) continue
        const ks = typeof row.agent_session_id === 'string' ? row.agent_session_id.trim() : ''
        const forkSignal =
          isForkSessionTitle(row.name) ||
          isForkConfigurationSignal(row.configuration)
        if (forkSignal) {
          localForkRootById.add(row.id)
          if (ks) localForkRootByKernel.add(ks)
          continue
        }
        if (isMirrorConfiguration(row.configuration)) {
          localMirrorRootById.set(row.id, row)
          if (ks) {
            const list = localMirrorRootByKernel.get(ks) ?? []
            list.push(row)
            localMirrorRootByKernel.set(ks, list)
          }
        } else {
          localNonMirrorRootById.add(row.id)
          if (ks) localNonMirrorRootByKernel.add(ks)
        }
      }

      const ghostIds = new Set<string>()
      let tuiRenamed = 0
      let mirrorTitleSynced = 0
      for (const row of directoryRows) {
        const ks = typeof row.agent_session_id === 'string' ? row.agent_session_id.trim() : ''
        if (!ks) continue // legacy no-kernel 行由 healWrongWorkspaceDirectoryRowsOnce 处理
        if (!isPlaceholderSessionName(row.name)) continue // fork 标题/真实标题保留
        const trimmedName = typeof row.name === 'string' ? row.name.trim() : ''
        const agentId = typeof row.agent_id === 'string' ? row.agent_id.trim() : ''
        const deterministicId = row.id === kernelMirrorCherryId(ks)
        const localAtId = localAllById.get(row.id)
        const localMirrorAtId = localMirrorRootById.get(row.id)
        const localMirrorsAtKernel = localMirrorRootByKernel.get(ks) ?? []
        // P2-1：fork 配置/标题的本机 mirror 保护目录行（无标题 fork 先落 未命名 不删）
        if (
          localForkRootById.has(row.id) ||
          (localForkRootByKernel.has(ks) && trimmedName === '未命名')
        ) {
          continue
        }
        // P3：随机 id + 未命名 + agent_id 非空 + 无同 id 本地 mirror = 真实 UI 中性占位证据：
        // 不得被跨 id 本地 mirror 真实 title 改名覆盖，也不得按 ghost tombstone。
        const realUiNeutralDirectoryRow =
          trimmedName === '未命名' && !deterministicId && !localMirrorAtId && agentId !== ''
        // P2-3：本地 mirror 有真实 title（非占位）而目录仍是占位名 → 同步 title，不 tombstone
        const realTitleAtId =
          localMirrorAtId && !isPlaceholderNameForKernel(localMirrorAtId.name, ks)
            ? typeof localMirrorAtId.name === 'string'
              ? localMirrorAtId.name.trim()
              : ''
            : ''
        const realTitleAtKernel = realUiNeutralDirectoryRow
          ? ''
          : realTitleAtId !== ''
            ? realTitleAtId
            : (() => {
                const hit = localMirrorsAtKernel.find(
                  (mirror) => !isPlaceholderNameForKernel(mirror.name, ks)
                )
                return hit && typeof hit.name === 'string' ? hit.name.trim() : ''
              })()
        if (realTitleAtKernel !== '') {
          if (trimmedName !== realTitleAtKernel) {
            const ok = await renameRootSession(workspaceKey, row.id, realTitleAtKernel)
            if (ok) mirrorTitleSynced++
          }
          continue
        }
        if (realUiNeutralDirectoryRow) continue
        const localNonMirrorAtId =
          localNonMirrorRootById.has(row.id) ||
          (!!localAtId && !isMirrorConfiguration(localAtId.configuration))
        const localNonMirrorSameKernel = localNonMirrorRootByKernel.has(ks)
        // P1-A：只认同 id local mirror；禁止 localMirrorAtKernel 跨 id 证据
        const localMirrorEvidence = !!localMirrorAtId
        const deterministicCherryMirror =
          deterministicId && agentId !== '' && !localNonMirrorSameKernel && !localNonMirrorAtId
        // P2-A：远端随机 id eureka 仅在有同 kernel 本地 mirror 映射（ghost 证据）时清；
        // 无本地 mirror 映射的远端 eureka 行保守保留（不 tombstone / 不拒 materialize）。
        const localMirrorSameKernelEvidence = localMirrorsAtKernel.length > 0
        const remoteEurekaGhost =
          trimmedName === 'eureka' &&
          agentId !== '' &&
          !localNonMirrorAtId &&
          !localNonMirrorSameKernel &&
          localMirrorSameKernelEvidence
        if (localMirrorEvidence || deterministicCherryMirror || remoteEurekaGhost) {
          ghostIds.add(row.id)
          continue
        }
        // TUI/桥合法行（deterministic id + agent_id 为空）保留；仅把 eureka 占位改善为未命名
        if (deterministicId && agentId === '' && trimmedName === 'eureka') {
          const ok = await renameRootSession(workspaceKey, row.id, '未命名')
          if (ok) tuiRenamed++
        }
      }

      let tombstoned = 0
      if (ghostIds.size > 0) {
        const ok = await tombstoneRootSessions(workspaceKey, [...ghostIds])
        if (ok) tombstoned = ghostIds.size
        else this.directoryGhostMirrorHealedWorkspaces.delete(workspaceKey)
      }
      logger.info('workspace directory ghost mirror root rows healed', {
        workspaceKey,
        scanned: directoryRows.length,
        ghostDetected: ghostIds.size,
        tombstoned,
        tuiRenamed,
        mirrorTitleSynced
      })
    } catch (error) {
      this.directoryGhostMirrorHealedWorkspaces.delete(workspaceKey)
      logger.warn('workspace directory ghost mirror heal failed (non-fatal)', {
        workspaceKey,
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }

  /** 2026-12-22：本地镜像改名后同步目录（仅目录名仍为占位时；保留目录真实自定义名）。 */
  private async syncMirrorDisplayNameToDirectory(sessionId: string, targetName: string): Promise<void> {
    try {
      const database = await this.getDatabase()
      const rows = await database.select().from(sessionsTable).where(eq(sessionsTable.id, sessionId)).limit(1)
      const row = rows[0]
      if (!row) return
      if (!this.rootRowFromSession(row)) return
      const wsKey =
        (typeof row.workspace_key === 'string' && row.workspace_key.trim() !== ''
          ? workspaceKeyOf(row.workspace_key)
          : null) ?? workspaceKeyFromPaths(parseAccessiblePathsList(row.accessible_paths))
      if (!wsKey) return
      const directoryRow = await getRootSessionById(wsKey, sessionId)
      if (!directoryRow) return
      if (!isPlaceholderSessionName(directoryRow.name)) return
      if (directoryRow.name === targetName) return
      await renameRootSession(wsKey, sessionId, targetName)
    } catch (error) {
      logger.warn('syncMirrorDisplayNameToDirectory failed (non-fatal)', {
        sessionId,
        targetName,
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }

  /**
   * 默认 workspace 列表：只查目录一页 → 本页 id 本地 hydration / 远端摘要。
   * 目录不可用或查询失败 → 返回 null（调用方安全回退本地分页，不得 500）。
   */
  private async listSessionsFromWorkspaceDirectory(
    agentId: string | undefined,
    workspaceKey: string,
    options: ListOptions & { includeAllSources?: boolean; workspaceKey?: string }
  ): Promise<{ sessions: AgentSessionEntity[]; total: number } | null> {
    try {
      await this.backfillWorkspaceDirectoryOnce(workspaceKey)
      // 2026-12-22：固定顺序 heal（错仓/legacy 幽灵）→ ghost mirror 清理 → repair（重复收敛）→ 分页。
      await this.healWrongWorkspaceDirectoryRowsOnce(workspaceKey)
      await this.healGhostMirrorSessionsOnce(workspaceKey)
      await this.repairWorkspaceDirectoryDuplicatesOnce(workspaceKey)
      // 人类验收（2026-11-16 追加）：默认 workspace 视图 = **workspace 级根会话列表**。
      // 目录查询不按 agentId 过滤（total = 该 workspace 全部根数）；agentId 只用于
      // 本地页内 hydration / tools 上下文，不作为目录 WHERE。
      // 2026-12-22 P2-4：防御性过滤改为「发现污染行 → 先 tombstone → 重查同一页」循环，
      // 避免过滤后短页 / total 被当前页扣减错算；最多 3 次（tombstone 失败才残留过滤）。
      const listed = await listRootSessions(workspaceKey, {
        limit: options.limit,
        offset: options.offset
      })
      let localById = new Map<string, GetAgentSessionResponse>()
      let database: Awaited<ReturnType<SessionService['getDatabase']>> | null = null
      const healPathsIds = new Set<string>()
      const healWorkspaceIds = new Set<string>()
      let visibleRows: RootSessionRow[] = []
      let total = listed.total
      for (let attempt = 0; attempt < 3; attempt++) {
        const current =
          attempt === 0
            ? listed
            : await listRootSessions(workspaceKey, { limit: options.limit, offset: options.offset })
        const rows0 = current.rows
        // 2026-12-22 第四轮：错仓行先行；目录 ghost mirror / 远端 eureka ghost 在下方带本地证据判定。
        const wrongDirIds = rows0
          .filter((row) => {
            const derived = workspaceKeyFromPaths(row.accessible_paths)
            return derived !== null && derived !== workspaceKey
          })
          .map((row) => row.id)
        let rows = rows0
        if (wrongDirIds.length > 0) {
          const ok = await tombstoneRootSessions(workspaceKey, wrongDirIds)
          if (ok && attempt < 2) continue
          rows = rows0.filter((row) => !wrongDirIds.includes(row.id))
        }
        const ids = rows.map((row) => row.id)
        const nextLocalById = new Map<string, GetAgentSessionResponse>()
        if (ids.length > 0) {
          database = await this.getDatabase()
          const localRows = await database.select().from(sessionsTable).where(inArray(sessionsTable.id, ids))
          for (const row of localRows) {
            nextLocalById.set(row.id, this.deserializeJsonFields(row) as GetAgentSessionResponse)
          }
        }
        const nextHealPaths = new Set<string>()
        const nextHealWorkspace = new Set<string>()
        const nextVisible: RootSessionRow[] = []
        const hideIds: string[] = []
        const eurekaCandidateKernels = new Set<string>()
        for (const row of rows) {
          if (nextLocalById.has(row.id)) continue
          const rowName = typeof row.name === 'string' ? row.name.trim() : ''
          const rowAgentId = typeof row.agent_id === 'string' ? row.agent_id.trim() : ''
          const rowKernel = typeof row.agent_session_id === 'string' ? row.agent_session_id.trim() : ''
          if (rowName === 'eureka' && rowAgentId !== '' && rowKernel !== '') {
            eurekaCandidateKernels.add(rowKernel)
          }
        }
        const localMirrorKernelEvidence = new Set<string>()
        if (eurekaCandidateKernels.size > 0) {
          database = database ?? (await this.getDatabase())
          const evidenceRows = await database
            .select()
            .from(sessionsTable)
            .where(inArray(sessionsTable.agent_session_id, [...eurekaCandidateKernels]))
          for (const evidence of evidenceRows) {
            if (isNonRootLocalSessionRow(evidence)) continue
            if (!isMirrorConfiguration(evidence.configuration)) continue
            const evidenceKernel =
              typeof evidence.agent_session_id === 'string' ? evidence.agent_session_id.trim() : ''
            if (evidenceKernel !== '') localMirrorKernelEvidence.add(evidenceKernel)
          }
        }
        for (const row of rows) {
          const local = nextLocalById.get(row.id)
          const rowName = typeof row.name === 'string' ? row.name.trim() : ''
          const rowAgentId = typeof row.agent_id === 'string' ? row.agent_id.trim() : ''
          const rowKernel =
            typeof row.agent_session_id === 'string' ? row.agent_session_id.trim() : ''
          const localEntity = local as unknown as
            | {
                accessible_paths?: unknown
                workspace_key?: unknown
                parent_session_id?: string | null
                source?: string | null
                configuration?: unknown
                name?: string | null
              }
            | undefined
          const localForkAtId =
            !!localEntity &&
            (isForkConfigurationSignal(localEntity.configuration) || isForkSessionTitle(localEntity.name))
          // 2026-12-22 root 根治（P2-1 保护）：目录 ghost mirror 行（deterministic + agent_id 非空
          // + 占位名）除本地同 id 为 fork 配置/标题外 → tombstone 后重查同页。
          if (isGhostDirectoryMirrorRow(row) && !localForkAtId) {
            hideIds.push(row.id)
            nextLocalById.delete(row.id)
            continue
          }
          if (!localEntity) {
            // P2-A：远端随机 id eureka 仅在有同 kernel 本地 mirror 证据（ghost 证据）时防御隐藏；
            // 无证据的远端 eureka 行保守保留（heal 同步不 tombstone）。
            if (
              isPlaceholderSessionName(row.name) &&
              rowName === 'eureka' &&
              rowAgentId !== '' &&
              rowKernel !== '' &&
              localMirrorKernelEvidence.has(rowKernel)
            ) {
              hideIds.push(row.id)
              continue
            }
            nextVisible.push(row)
            continue
          }
          const localPaths = parseAccessiblePathsList(localEntity.accessible_paths)
          const localDerived = workspaceKeyFromPaths(localPaths)
          const dirDerived = workspaceKeyFromPaths(row.accessible_paths)
          const dirAuthoritativePaths = dirDerived === workspaceKey && row.accessible_paths.length > 0
          const localGhostMirror =
            isPlaceholderSessionName(row.name) &&
            isGhostRootMirrorLocalRow({
              parent_session_id: localEntity.parent_session_id,
              source: localEntity.source,
              configuration: localEntity.configuration,
              name: localEntity.name
            }) &&
            // P1-A：真实 UI `未命名` 随机 id 行不被本地同 kernel mirror 连坐隐藏；仅 eureka 占位
            // 或 deterministic ghost 目录行隐藏。
            (rowName === 'eureka' || isGhostDirectoryMirrorRow(row))
          if (
            localGhostMirror ||
            (localDerived !== null && localDerived !== workspaceKey && !dirAuthoritativePaths)
          ) {
            // 本地行归属别的仓且目录行无法确认当前仓 / 本地 ghost mirror → tombstone 后重查同页
            hideIds.push(row.id)
            nextLocalById.delete(row.id)
            continue
          }
          if (dirAuthoritativePaths && localDerived !== workspaceKey) {
            localEntity.accessible_paths = row.accessible_paths
            localEntity.workspace_key = workspaceKey
            nextHealPaths.add(row.id)
          } else if (localDerived === workspaceKey) {
            const localExplicitWs =
              typeof localEntity.workspace_key === 'string' ? localEntity.workspace_key.trim() : ''
            if (localExplicitWs !== workspaceKey) {
              localEntity.workspace_key = workspaceKey
              nextHealWorkspace.add(row.id)
            }
          }
          nextVisible.push(row)
        }
        if (hideIds.length > 0) {
          const ok = await tombstoneRootSessions(workspaceKey, hideIds)
          if (ok && attempt < 2) continue
          // tombstone 失败/末次尝试：保留防御过滤，仅本页扣减（残余风险已登记）
          total = Math.max(0, current.total - wrongDirIds.length - hideIds.length)
        } else {
          total = Math.max(0, current.total - wrongDirIds.length)
        }
        localById = nextLocalById
        healPathsIds.clear()
        for (const id of nextHealPaths) healPathsIds.add(id)
        healWorkspaceIds.clear()
        for (const id of nextHealWorkspace) healWorkspaceIds.add(id)
        visibleRows = nextVisible
        break
      }
      if (database && (healPathsIds.size > 0 || healWorkspaceIds.size > 0)) {
        for (const row of visibleRows) {
          if (!healPathsIds.has(row.id) && !healWorkspaceIds.has(row.id)) continue
          try {
            const patch: { workspace_key: string; accessible_paths?: string } = {
              workspace_key: workspaceKey
            }
            if (healPathsIds.has(row.id)) {
              patch.accessible_paths = JSON.stringify(row.accessible_paths)
            }
            await database.update(sessionsTable).set(patch).where(eq(sessionsTable.id, row.id))
          } catch (error) {
            logger.warn('listSessions: local workspace projection heal failed (non-fatal)', {
              agentId,
              sessionId: row.id,
              workspaceKey,
              error: error instanceof Error ? error.message : String(error)
            })
          }
        }
      }

      const sessions = visibleRows.map((row) => {
        const local = localById.get(row.id)
        if (!local) return this.synthesizeDirectorySession(row)

        // shadow 行（点击后物化）本地 agent_id = 请求 agent；列表仍呈现目录里
        // 的原始归属（originAgentId），避免「打开后归属被伪造」。
        const configuration = (local as unknown as { configuration?: { kind?: string; originAgentId?: string } })
          .configuration
        if (
          configuration &&
          configuration.kind === 'directory-shadow' &&
          typeof configuration.originAgentId === 'string' &&
          configuration.originAgentId !== ''
        ) {
          ;(local as unknown as { agent_id: string }).agent_id = configuration.originAgentId
        }

        // 2026-12-18 全量统一：目录行 name 为显示权威（跨实例改名一致）；
        // 仅覆盖返回对象/内存，不改本地 DB。
        const directoryName = typeof row.name === 'string' ? row.name.trim() : ''
        if (directoryName !== '') {
          ;(local as unknown as { name: string }).name = row.name
        }

        // 2026-11-16 修复：本地有行 ≠ 可打开。只有「本地或目录任一有 kernel id」
        // 才是 available；历史 archived 根即便本地有行也保持 archived（不显示伪徽标）。
        const localAgentSessionId = (local as unknown as { agent_session_id?: unknown }).agent_session_id
        const localKernel = typeof localAgentSessionId === 'string' ? localAgentSessionId.trim() : ''
        const directoryKernel = typeof row.agent_session_id === 'string' ? row.agent_session_id.trim() : ''
        const effectiveKernel = localKernel !== '' ? localKernel : directoryKernel
        if (localKernel === '' && directoryKernel !== '') {
          // 本地缺 kernel id 而目录有 → 页内补上（点击 getSession 会落库修复）。
          ;(local as unknown as { agent_session_id: string | null }).agent_session_id = directoryKernel
        }
        if (effectiveKernel === '') {
          ;(local as unknown as { agent_session_id: string | null }).agent_session_id = null
        }
        ;(local as unknown as { content_state: string }).content_state =
          effectiveKernel !== '' ? 'available' : (row.content_state ?? 'archived')
        return local
      })
      const localSessions = sessions.filter((session) => localById.has(session.id))
      await this.attachSessionTools(localSessions, { agentId, stage: 'directory hydration' })
      logger.debug('listSessions: directory page loaded', {
        agentId,
        workspaceKey,
        rows: visibleRows.length,
        hydrated: localSessions.length,
        total
      })
      return { sessions, total }
    } catch (error) {
      logger.warn('listSessions: workspace directory unavailable; falling back to local DB paging', {
        agentId,
        workspaceKey,
        error: error instanceof Error ? error.message : String(error)
      })
      return null
    }
  }

  /**
   * Override BaseService.listSlashCommands to merge builtin and plugin commands
   */
  async listSlashCommands(agentType: string, agentId?: string): Promise<SlashCommand[]> {
    const commands: SlashCommand[] = []

    // No builtin slash commands: all agent types ('code-agent' / 'eureka') are
    // driven by the opencode core, which owns its own command surface.

    // Add local command plugins from .agent/commands/
    if (agentId) {
      try {
        const database = await this.getDatabase()
        const result = await database.select().from(agentsTable).where(eq(agentsTable.id, agentId)).limit(1)
        const agent = result[0] ? this.deserializeJsonFields(result[0]) : null
        const workdir = (agent as AgentEntity | null)?.accessible_paths?.[0]

        if (workdir) {
          const commandsDir = path.join(workdir, '.agent', 'commands')
          try {
            const entries = await fs.promises.readdir(commandsDir, { withFileTypes: true })
            const ALLOWED_EXTENSIONS = ['.md', '.txt']
            let localCount = 0

            for (const entry of entries) {
              if (!entry.isFile()) continue
              const ext = path.extname(entry.name).toLowerCase()
              if (!ALLOWED_EXTENSIONS.includes(ext)) continue

              try {
                const filePath = path.join(commandsDir, entry.name)
                const metadata = await parsePluginMetadata(
                  filePath,
                  path.join('commands', entry.name),
                  'commands',
                  'command'
                )
                const commandName = entry.name.replace(/\.md$/i, '')
                commands.push({
                  command: `/${commandName}`,
                  description: metadata.description
                })
                localCount++
              } catch {
                // Skip files that fail to parse
              }
            }

            logger.info('Listed slash commands', {
              agentType,
              agentId,
              builtinCount: 0,
              localCount,
              totalCount: commands.length
            })
          } catch {
            // .agent/commands/ doesn't exist, that's fine
          }
        }
      } catch (error) {
        logger.warn('Failed to list local command plugins', {
          agentId,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }

    return commands
  }

  /** 解析 DB 中 JSON/数组形态的 accessible_paths（异常/空 → []）。 */
  private parseAccessiblePathsValue(raw: unknown): string[] {
    if (Array.isArray(raw)) {
      return raw.filter((item): item is string => typeof item === 'string' && item.trim() !== '')
    }
    if (typeof raw === 'string' && raw.trim() !== '') {
      try {
        const parsed = JSON.parse(raw) as unknown
        if (Array.isArray(parsed)) {
          return parsed.filter((item): item is string => typeof item === 'string' && item.trim() !== '')
        }
      } catch {
        return []
      }
    }
    return []
  }

  /**
   * WP-A（2026-12-14）：所属/上次活动会话的工程仓根（会话级工程仓真相源）。
   * 取该 agent 最近活动的根用户会话（parent NULL + user 来源/根镜像）。
   * 返回语义：`null` = 无活动会话行（调用方回退既有 agent 默认）；
   * `[]` = 活动会话显式空根（未选工程仓——调用方必须保留空，不得回退默认）。
   * 异常吞掉降级为 null（不阻断主流程）。
   */
  private async resolveFallbackSessionAccessiblePaths(agentId: string): Promise<string[] | null> {
    if (!agentId) return null
    try {
      const database = await this.getDatabase()
      const rows = await database
        .select({ accessible_paths: sessionsTable.accessible_paths })
        .from(sessionsTable)
        .where(
          and(
            eq(sessionsTable.agent_id, agentId),
            isNull(sessionsTable.parent_session_id),
            or(eq(sessionsTable.source, 'user'), isNull(sessionsTable.source)),
            keepUserOrRootMirrorSql()
          )
        )
        .orderBy(desc(sessionsTable.updated_at), asc(sessionsTable.sort_order))
        .limit(1)
      const row = rows?.[0] as { accessible_paths?: unknown } | undefined
      if (!row) return null
      return this.parseAccessiblePathsValue(row.accessible_paths)
    } catch {
      return null
    }
  }

  async createSession(
    agentId: string,
    req: Partial<CreateSessionRequest> = {},
    sourceHint?: SessionSource
  ): Promise<GetAgentSessionResponse | null> {
    // Validate agent exists - we'll need to import AgentService for this check
    // For now, we'll skip this validation to avoid circular dependencies
    // The database foreign key constraint will handle this

    const database = await this.getDatabase()
    const agents = await database
      .select()
      .from(agentsTable)
      .where(and(eq(agentsTable.id, agentId), isNull(agentsTable.deleted_at)))
      .limit(1)
    if (!agents[0]) {
      throw new Error('Agent not found')
    }
    const agent = this.deserializeJsonFields(agents[0]) as AgentEntity

    const id = `session_${Date.now()}_${Math.random().toString(36).substring(2, 11)}`
    const now = new Date().toISOString()

    // inherit configuration from agent by default, can be overridden by sessionData
    const sessionData: Partial<CreateSessionRequest> = {
      ...agent,
      ...req
    }
    // 2026-12-22：缺省会话名不得继承 agent.name（eureka agent → 幽灵 `eureka` 会话）；
    // 未显式提供可用名时统一落中性占位 `未命名`。
    const requestedSessionName = typeof req.name === 'string' ? req.name.trim() : ''
    if (requestedSessionName === '') {
      sessionData.name = '未命名'
    }

    // WP-A（2026-12-14）：新会话未显式指定工程仓时，优先继承当前/上次活动会话的工程仓，
    // 无则回退既有 agent 默认（避免把 D:\eureka_agent 继承回来覆盖当前会话根）。
    if (req.accessible_paths === undefined) {
      const inheritedPaths = await this.resolveFallbackSessionAccessiblePaths(agentId)
      if (inheritedPaths !== null) {
        sessionData.accessible_paths = inheritedPaths
      }
    }

    await this.validateAgentModels(agent.type, {
      model: sessionData.model,
      plan_model: sessionData.plan_model,
      small_model: sessionData.small_model
    })

    if (sessionData.accessible_paths !== undefined) {
      sessionData.accessible_paths = this.ensurePathsExist(sessionData.accessible_paths)
    }

    // E62（F14d/SB8/L4）：工程仓分组键 = 归一化 accessible_paths[0]（ensurePathsExist
    // 后计算，与 workspaceKeyOf 同源）；空数组/缺失 = null（默认仓）。
    const workspaceKey = workspaceKeyFromPaths(sessionData.accessible_paths)

    const serializedData = this.serializeJsonFields(sessionData)

    const insertData: InsertSessionRow = {
      id,
      agent_id: agentId,
      agent_type: agent.type,
      name: serializedData.name || null,
      description: serializedData.description || null,
      accessible_paths: serializedData.accessible_paths || null,
      instructions: serializedData.instructions || null,
      // model is NOT NULL in the sessions table. Agents like 'eureka' are driven by
      // the opencode kernel and may have an empty model string; keep '' (never null)
      // so the insert satisfies the constraint, mirroring AgentService.createAgent.
      model: serializedData.model || '',
      plan_model: serializedData.plan_model || null,
      small_model: serializedData.small_model || null,
      mcps: serializedData.mcps || null,
      allowed_tools: serializedData.allowed_tools || null,
      // D1 子件④：来源标记——调用方显式传入（UI → 'user'；ChannelMessageHandler
      // 渠道 → 'channel'）；缺省 'user'（与 schema default 对齐，双保险防 NULL）。
      source: sourceHint ?? 'user',
      workspace_key: workspaceKey,
      configuration: serializedData.configuration || null,
      sort_order: 0,
      created_at: now,
      updated_at: now
    }

    const db = await this.getDatabase()
    // Shift all existing sessions' sort_order up by 1 and insert new session at position 0 atomically
    await db.transaction(async (tx) => {
      await tx
        .update(sessionsTable)
        .set({ sort_order: sql`${sessionsTable.sort_order} + 1` })
        .where(eq(sessionsTable.agent_id, agentId))
      await tx.insert(sessionsTable).values(insertData)
    })

    const result = await db.select().from(sessionsTable).where(eq(sessionsTable.id, id)).limit(1)

    if (!result[0]) {
      throw new Error('Failed to create session')
    }

    // 2026-11-16 会话目录架构：显式仓（workspace_key 非空）→ 目录 upsert
    // （仅根 user 非 mirror；默认仓 NULL 无目录，实例私有语义）。
    if (workspaceKey) {
      const rootRow = this.rootRowFromSession(result[0])
      if (rootRow) {
        // 新建本地会话 = 活会话：即使 kernel 尚未落地也标 available（可打开空会话）。
        // 历史 archived 根由迁移显式标 archived，不会被本路径「洗白」。
        rootRow.content_state = 'available'
        await upsertRootSession(workspaceKey, rootRow)
      }
    }

    // 2026-11-16 内容面修复：新建会话可能尚无 kernel id（目录行 archived），
    // 不走严格 getSession（会按 archived 返回 null），直接返回刚插入的本地行。
    return this.enrichSessionResponse(result[0], agentId)
  }

  /**
   * 2026-12-22 第四轮 P1-B：本地 ghost root mirror 对应的目录行是否合法（决定放行或 404）。
   * 合法 = 真实非占位名（改名/fork 标题）| TUI deterministic + agent_id 空 | 真实 UI 中性
   * `未命名`（随机/非 deterministic id + agent_id 非空）。其余占位（eureka / deterministic
   * agent_id 非空）一律按 ghost 拒绝（不依赖 deterministic 判断）。
   */
  private isLegitDirectoryRowForGhostLocal(row: RootSessionRow, localKernel: string): boolean {
    const name = typeof row.name === 'string' ? row.name.trim() : ''
    const rowKernel =
      typeof row.agent_session_id === 'string' && row.agent_session_id.trim() !== ''
        ? row.agent_session_id.trim()
        : localKernel
    if (name !== '' && !isPlaceholderNameForKernel(name, rowKernel)) return true
    const agentId = typeof row.agent_id === 'string' ? row.agent_id.trim() : ''
    const deterministic = row.id === kernelMirrorCherryId(rowKernel)
    if (deterministic && agentId === '') return true
    if (name === '未命名' && !deterministic && agentId !== '') return true
    return false
  }

  async getSession(
    agentId: string,
    id: string,
    options?: { workspaceKey?: string | null }
  ): Promise<GetAgentSessionResponse | null> {
    const database = await this.getDatabase()
    // 1) 本地按 id 命中（不带 agent 过滤：workspace 级列表包含其他/旧 agent 根）。
    const local = await database.select().from(sessionsTable).where(eq(sessionsTable.id, id)).limit(1)
    if (local[0]) {
      const localRow = local[0]
      const localKernel =
        typeof localRow.agent_session_id === 'string' ? localRow.agent_session_id.trim() : ''
      if (localKernel !== '') {
        // 2026-12-22 第四轮 P1-B：本地 ghost root mirror（mirror 配置 + root + 占位名且非 fork）
        // 绝不直接返回。查目录 live 行（同 id；同 id 缺失/墓碑 → null；同 kernel/candidates 仅作
        // 补充）；目录行是合法非占位名 / TUI 合法行 / 真实 UI 中性 未命名 → 同步本地显示名后返回；
        // 目录行缺失或本身占位 ghost（不依赖 deterministic 判断）→ return null。
        if (
          isGhostRootMirrorLocalRow({
            parent_session_id: localRow.parent_session_id,
            source: localRow.source,
            configuration: localRow.configuration,
            name: localRow.name
          })
        ) {
          try {
            const candidates = await this.resolveDirectoryWorkspaceCandidates(agentId, {
              explicitWorkspaceKey: options?.workspaceKey,
              localRow: {
                workspace_key: localRow.workspace_key ?? null,
                accessible_paths: localRow.accessible_paths ?? null
              }
            })
            let hit = await this.findDirectoryRootRow(candidates, id)
            if (!hit) {
              // 同 id 目录行已 tombstone → 永不返回旧本地 ghost
              let sameIdTombstoned = false
              for (const workspaceKey of candidates) {
                try {
                  const row = await getRootSessionByIdIncludingDeleted(workspaceKey, id)
                  if (row?.deleted === true) {
                    sameIdTombstoned = true
                    break
                  }
                } catch {
                  // 目录读取失败按未命中处理
                }
              }
              if (sameIdTombstoned) {
                logger.info('getSession: ghost root mirror hidden (directory row tombstoned)', {
                  agentId,
                  id,
                  kernelSessionId: localKernel
                })
                return null
              }
              // 同 id 目录行缺失：尝试同 kernel 目录 live 行（候选仓顺序）
              for (const workspaceKey of candidates) {
                try {
                  const row = await findLiveRootSessionByKernelId(workspaceKey, localKernel)
                  if (row) {
                    hit = { workspaceKey, row }
                    break
                  }
                } catch {
                  // 目录读取失败继续候选
                }
              }
            }
            if (!hit) {
              logger.info('getSession: ghost root mirror hidden (no directory row)', {
                agentId,
                id,
                kernelSessionId: localKernel
              })
              return null
            }
            if (!this.isLegitDirectoryRowForGhostLocal(hit.row, localKernel)) {
              logger.info('getSession: ghost root mirror hidden (directory placeholder ghost)', {
                agentId,
                id,
                kernelSessionId: localKernel,
                directoryId: hit.row.id,
                directoryName: hit.row.name
              })
              return null
            }
            const directoryName = typeof hit.row.name === 'string' ? hit.row.name : ''
            if (directoryName !== '' && directoryName !== (localRow.name ?? '')) {
              await database
                .update(sessionsTable)
                .set({ name: directoryName, updated_at: new Date().toISOString() })
                .where(eq(sessionsTable.id, id))
              localRow.name = directoryName
            }
          } catch {
            return null
          }
        }
        return this.enrichSessionResponse(localRow, agentId)
      }

      // 本地无 kernel id：必须核对目录——历史 archived 根即便本地有行也不得返回
      // （否则 UI 会进入历史加载失败路径）。目录有 kernel id 则落库修复后返回。
      try {
        const candidates = await this.resolveDirectoryWorkspaceCandidates(agentId, {
          explicitWorkspaceKey: options?.workspaceKey,
          localRow: {
            workspace_key: localRow.workspace_key ?? null,
            accessible_paths: localRow.accessible_paths ?? null
          }
        })
        const hit = await this.findDirectoryRootRow(candidates, id)
        const directoryRow = hit?.row ?? null
        const workspaceKey = hit?.workspaceKey ?? null
        const directoryKernel =
          typeof directoryRow?.agent_session_id === 'string' ? directoryRow.agent_session_id.trim() : ''
        if (directoryKernel !== '') {
          const patch: { agent_session_id: string; updated_at: string; workspace_key?: string; accessible_paths?: string } = {
            agent_session_id: directoryKernel,
            updated_at: new Date().toISOString()
          }
          if (workspaceKey) patch.workspace_key = workspaceKey
          if (directoryRow && directoryRow.accessible_paths.length > 0) {
            patch.accessible_paths = JSON.stringify(directoryRow.accessible_paths)
          }
          await database.update(sessionsTable).set(patch).where(eq(sessionsTable.id, id))
          const refreshed = await database.select().from(sessionsTable).where(eq(sessionsTable.id, id)).limit(1)
          return this.enrichSessionResponse(refreshed[0] ?? localRow, agentId)
        }
        if (directoryRow && directoryRow.content_state !== 'available') {
          // 目录行显式 archived（或无可用标记）且无 kernel id → 不可打开。
          // 2026-12-22 兼容边界：仅显式 workspaceKey 或 agent 默认仓探测到的 archived 判不可打开；
          // 本地行自身 workspace 派生的非默认仓候选命中 archived 时保留旧语义（允许搬仓等更新）。
          const explicitKey =
            typeof options?.workspaceKey === 'string' && options.workspaceKey.trim() !== ''
              ? workspaceKeyOf(options.workspaceKey)
              : null
          let agentDefaultKey: string | null = null
          try {
            agentDefaultKey = await this.resolveAgentWorkspaceKey(agentId)
          } catch {
            agentDefaultKey = null
          }
          const authorizedProbe =
            workspaceKey !== null && (workspaceKey === explicitKey || workspaceKey === agentDefaultKey)
          if (authorizedProbe) {
            logger.info('getSession: local row archived (no kernel id in local or directory)', {
              agentId,
              id,
              workspaceKey,
              contentState: directoryRow.content_state ?? null
            })
            return null
          }
        }
        // 目录行缺失（新建/尚未同步）或目录标记 available（活会话、kernel 尚未落地）
        // → 保留本地行（不因目录缺 kernel 而 404）。
        return this.enrichSessionResponse(localRow, agentId)
      } catch (error) {
        logger.warn('getSession: kernel probe failed; returning local row', {
          agentId,
          id,
          error: error instanceof Error ? error.message : String(error)
        })
        return this.enrichSessionResponse(localRow, agentId)
      }
    }

    // 2) 目录回退：仅在点击 getSession 时物化；list 热路径不物化。
    try {
      const candidates = await this.resolveDirectoryWorkspaceCandidates(agentId, {
        explicitWorkspaceKey: options?.workspaceKey
      })
      const hit = await this.findDirectoryRootRow(candidates, id)
      if (!hit) return null
      const { workspaceKey, row: directoryRow } = hit

      const kernelId =
        typeof directoryRow.agent_session_id === 'string' ? directoryRow.agent_session_id.trim() : ''
      if (!kernelId) {
        // archived：历史 DB 已丢失，无 kernel 映射；显式返回 null（上层 404），
        // 但 list 行已带 content_state='archived' / agent_session_id=null。
        logger.info('getSession: directory root archived (no kernel id)', { agentId, id, workspaceKey })
        return null
      }

      const shadowId = await this.materializeDirectoryShadow(agentId, directoryRow, kernelId)
      if (!shadowId) return null
      const shadow = await database.select().from(sessionsTable).where(eq(sessionsTable.id, shadowId)).limit(1)
      if (!shadow[0]) return null
      return this.enrichSessionResponse(shadow[0], agentId)
    } catch (error) {
      // 内容回退失败不得升级为 500；返回 null 由上层 404（list 行仍可见）。
      logger.warn('getSession: directory fallback failed (returning null, not 500)', {
        agentId,
        id,
        error: error instanceof Error ? error.message : String(error)
      })
      return null
    }
  }

  /**
   * 2026-12-22：getSession 目录定位候选仓键（确定性顺序、去重）：
   * 显式 workspaceKey → 本地行自身 accessible_paths 派生/workspace_key → agent 默认仓 →
   * 本地 sessions 表 distinct workspace_key（支持非默认仓/跨实例/TUI-only 行）。
   */
  private async resolveDirectoryWorkspaceCandidates(
    agentId: string,
    options: {
      explicitWorkspaceKey?: string | null
      localRow?: { workspace_key?: string | null; accessible_paths?: unknown }
    } = {}
  ): Promise<string[]> {
    const candidates: string[] = []
    const push = (raw: string | null | undefined): void => {
      if (typeof raw !== 'string') return
      const trimmed = raw.trim()
      if (trimmed === '') return
      const normalized = workspaceKeyOf(trimmed)
      if (normalized !== '' && !candidates.includes(normalized)) candidates.push(normalized)
    }
    push(options.explicitWorkspaceKey ?? null)
    if (options.localRow) {
      push(workspaceKeyFromPaths(parseAccessiblePathsList(options.localRow.accessible_paths)))
      push(options.localRow.workspace_key ?? null)
    }
    try {
      push(await this.resolveAgentWorkspaceKey(agentId))
    } catch {
      // 默认仓解析失败不阻断其它候选
    }
    try {
      const database = await this.getDatabase()
      const rows = await database
        .select({ workspace_key: sessionsTable.workspace_key })
        .from(sessionsTable)
        .where(and(isNotNull(sessionsTable.workspace_key), ne(sessionsTable.workspace_key, '')))
      for (const row of rows) push(row.workspace_key)
    } catch {
      // 本地候选读取失败不阻断
    }
    return candidates
  }

  private async findDirectoryRootRow(
    candidates: string[],
    id: string
  ): Promise<{ workspaceKey: string; row: RootSessionRow } | null> {
    for (const workspaceKey of candidates) {
      try {
        const row = await getRootSessionById(workspaceKey, id)
        if (row) return { workspaceKey, row }
      } catch (error) {
        logger.warn('getSession: directory candidate read failed (continue)', {
          workspaceKey,
          id,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
    return null
  }

  /** 会话行 → 对外响应（工具/slash 命令装配；getSession 与目录回退共用）。 */
  private async enrichSessionResponse(row: SessionRow, agentId: string): Promise<GetAgentSessionResponse> {
    const session = this.deserializeJsonFields(row) as GetAgentSessionResponse
    const { tools, legacyIdMap } = await this.listMcpTools(session.agent_type, session.mcps)
    session.tools = tools
    session.allowed_tools = this.normalizeAllowedTools(session.allowed_tools, session.tools, legacyIdMap)

    // If slash_commands is not in database yet (e.g., first invoke before init message),
    // fall back to builtin + local commands. Otherwise, use the merged commands from database.
    if (!session.slash_commands || session.slash_commands.length === 0) {
      session.slash_commands = await this.listSlashCommands(session.agent_type, agentId)
    }
    return session
  }

  /** 请求 agent 的工程仓键（目录回退定位用：agent.accessible_paths[0]）。 */
  private async resolveAgentWorkspaceKey(agentId: string): Promise<string | null> {
    const database = await this.getDatabase()
    const rows = await database
      .select({ accessible_paths: agentsTable.accessible_paths })
      .from(agentsTable)
      .where(and(eq(agentsTable.id, agentId), isNull(agentsTable.deleted_at)))
      .limit(1)
    if (!rows[0]) return null
    const raw = rows[0].accessible_paths as unknown
    let paths: string[] = []
    if (Array.isArray(raw)) {
      paths = raw.filter((item): item is string => typeof item === 'string')
    } else if (typeof raw === 'string' && raw !== '') {
      try {
        const parsed = JSON.parse(raw) as unknown
        if (Array.isArray(parsed)) paths = parsed.filter((item): item is string => typeof item === 'string')
      } catch {
        paths = []
      }
    }
    return workspaceKeyFromPaths(paths)
  }

  /**
   * 目录根 → 本地 shadow 行（幂等）：
   * - id 用目录 id；agent_id 用本次请求 agentId；agent_session_id 用目录 kernel id；
   * - configuration 标记 kind='directory-shadow' + originAgentId（可追溯原归属）；
   * - 不复制消息、不伪造内容——消息仍由 kernel 会话按 agent_session_id 读取。
   */
  private async materializeDirectoryShadow(
    agentId: string,
    row: RootSessionRow,
    kernelId: string
  ): Promise<string | null> {
    const database = await this.getDatabase()
    const trimmedName = typeof row.name === 'string' ? row.name.trim() : ''
    const dirAgentId = typeof row.agent_id === 'string' ? row.agent_id.trim() : ''
    const deterministic = row.id === kernelMirrorCherryId(kernelId)
    // 2026-12-22 第四轮 P1-B：目录行检查（ghost mirror / 随机 id 旧 eureka ghost / fork 保护）。
    let localRowsForEvidence: SessionRow[] = []
    if (isPlaceholderSessionName(row.name) || isGhostDirectoryMirrorRow(row)) {
      const byIdEvidence = await database
        .select()
        .from(sessionsTable)
        .where(eq(sessionsTable.id, row.id))
        .limit(1)
      const byKernelEvidence = await database
        .select()
        .from(sessionsTable)
        .where(eq(sessionsTable.agent_session_id, kernelId))
      localRowsForEvidence = [...byIdEvidence]
      for (const candidate of byKernelEvidence) {
        if (!localRowsForEvidence.some((item) => item.id === candidate.id)) {
          localRowsForEvidence.push(candidate)
        }
      }
    }
    const localForkEvidence = localRowsForEvidence.some(
      (candidate) =>
        isForkConfigurationSignal(candidate.configuration) || isForkSessionTitle(candidate.name)
    )
    if (!localForkEvidence && isPlaceholderSessionName(row.name)) {
      const tuiLegit = deterministic && dirAgentId === ''
      const realUiNeutral = trimmedName === '未命名' && !deterministic && dirAgentId !== ''
      if (!tuiLegit && !realUiNeutral) {
        const localNonMirrorAtId = localRowsForEvidence.some(
          (candidate) =>
            candidate.id === row.id && !isMirrorConfiguration(candidate.configuration)
        )
        const localNonMirrorSameKernel = localRowsForEvidence.some(
          (candidate) =>
            !isMirrorConfiguration(candidate.configuration) &&
            !isNonRootLocalSessionRow(candidate) &&
            typeof candidate.agent_session_id === 'string' &&
            candidate.agent_session_id.trim() === kernelId
        )
        const localMirrorEvidence = localRowsForEvidence.some(
          (candidate) =>
            isMirrorConfiguration(candidate.configuration) && !isNonRootLocalSessionRow(candidate)
        )
        const deterministicGhost =
          deterministic && dirAgentId !== '' && !localNonMirrorAtId && !localNonMirrorSameKernel
        // P2-A：远端随机 id eureka 仅在有本地 mirror 映射（ghost 证据）时拒；
        // 无本地 ghost / 同 id ghost 的合法远端 eureka 保守放行。
        const remoteEurekaGhost =
          !deterministic &&
          trimmedName === 'eureka' &&
          !localNonMirrorAtId &&
          !localNonMirrorSameKernel &&
          localMirrorEvidence
        const otherPlaceholderGhost =
          !deterministic &&
          trimmedName !== 'eureka' &&
          !localNonMirrorAtId &&
          !localNonMirrorSameKernel
        if (deterministicGhost || remoteEurekaGhost || otherPlaceholderGhost) {
          logger.warn('directory shadow: refusing to materialize placeholder directory ghost row', {
            directoryId: row.id,
            kernelId,
            name: row.name,
            agentId: dirAgentId
          })
          return null
        }
      }
    }
    const byId = await database
      .select({ id: sessionsTable.id })
      .from(sessionsTable)
      .where(eq(sessionsTable.id, row.id))
      .limit(1)
    if (byId[0]) return byId[0].id

    const byKernel = await database
      .select()
      .from(sessionsTable)
      .where(eq(sessionsTable.agent_session_id, kernelId))
      .limit(1)
    if (byKernel[0]) {
      const existingLocalRow = byKernel[0]
      const existingLocalId = existingLocalRow.id
      if (existingLocalId !== row.id) {
        // 2026-12-22 P1-2：本地 holder 是 child/非 root 行而目录行是 root → 拒绝把 child
        // 收敛成 root 身份（该目录行属泄漏行，由 repair/heal tombstone；此处返回 null 不误改 child）。
        if (isNonRootLocalSessionRow(existingLocalRow)) {
          logger.warn('directory shadow: local holder is child/non-root; refusing root convergence', {
            directoryId: row.id,
            kernelId,
            localId: existingLocalId
          })
          return null
        }
        // 2026-12-22：身份分裂修复——目录请求 id 与本地 holder id 不同时，把本地行收敛到
        // 目录 id（重指引用 + 保留数据 + 同步目录显示字段），避免「点 A 返回 B」触发
        // API 侧 Session ID mismatch / 404。收敛失败才回退既有 holder id（保持可读性）。
        logger.info('directory shadow: kernel id owned by different local id; converging to directory id', {
          directoryId: row.id,
          kernelId,
          localId: existingLocalId
        })
        try {
          const converged = await this.convergeLocalSessionIdToKeeper(existingLocalId, row.id, kernelId, row)
          if (converged) {
            const moved = await database
              .select({ id: sessionsTable.id })
              .from(sessionsTable)
              .where(eq(sessionsTable.id, row.id))
              .limit(1)
            if (moved[0]) return moved[0].id
          }
        } catch (error) {
          logger.warn('directory shadow: local id convergence failed (fallback to existing local id)', {
            directoryId: row.id,
            kernelId,
            localId: existingLocalId,
            error: error instanceof Error ? error.message : String(error)
          })
        }
        const fallback = await database
          .select({ id: sessionsTable.id })
          .from(sessionsTable)
          .where(eq(sessionsTable.agent_session_id, kernelId))
          .limit(1)
        return fallback[0]?.id ?? existingLocalId
      }
      // 同 id 命中：直接复用，内容可读。
      logger.info('directory shadow: kernel id already localized; reusing local row', {
        directoryId: row.id,
        kernelId,
        localId: existingLocalId
      })
      return existingLocalId
    }

    const now = new Date().toISOString()
    try {
      await database.insert(sessionsTable).values({
        id: row.id,
        agent_type: row.agent_type || 'eureka',
        agent_id: agentId,
        name: row.name || row.id,
        model: row.model || '',
        agent_session_id: kernelId,
        parent_session_id: null,
        accessible_paths: JSON.stringify(Array.isArray(row.accessible_paths) ? row.accessible_paths : []),
        source: 'user',
        workspace_key: row.workspace_key ?? null,
        configuration: JSON.stringify({ kind: 'directory-shadow', originAgentId: row.agent_id }),
        sort_order: 0,
        created_at: row.created_at || now,
        updated_at: row.updated_at || now
      })
    } catch (error) {
      // 并发/唯一冲突兜底：落到下方重查；非唯一错误 warn 返回 null（不 500）。
      if (!isUniqueConstraintError(error)) {
        logger.warn('directory shadow materialization failed', {
          directoryId: row.id,
          kernelId,
          error: error instanceof Error ? error.message : String(error)
        })
        return null
      }
    }

    const after = await database
      .select({ id: sessionsTable.id })
      .from(sessionsTable)
      .where(eq(sessionsTable.id, row.id))
      .limit(1)
    if (after[0]) return after[0].id
    const raced = await database
      .select({ id: sessionsTable.id })
      .from(sessionsTable)
      .where(eq(sessionsTable.agent_session_id, kernelId))
      .limit(1)
    return raced[0]?.id ?? null
  }

  /**
   * 把本地根 user 会话的最新状态投影到目录（kernel 映射落地后调用；投影失败只 warn）。
   * 供 persistAgentSessionId 等非 create/update 路径补齐 agent_session_id 可见性。
   */
  async syncRootSessionToDirectory(sessionId: string): Promise<void> {
    try {
      const database = await this.getDatabase()
      const rows = await database.select().from(sessionsTable).where(eq(sessionsTable.id, sessionId)).limit(1)
      const row = rows[0]
      if (!row || !row.workspace_key) return
      const baseRow = this.rootRowFromSession(row)
      if (baseRow) {
        // 2026-12-18 跨实例一致性：非显式改名同步保留目录已存在显示名。
        const displayRow = await this.preserveDirectoryDisplayName(baseRow, row.workspace_key, row.id)
        const rootRow = await this.preserveAvailableContentState(displayRow, [row.workspace_key], row.id)
        await upsertRootSession(row.workspace_key, rootRow)
      }
    } catch (error) {
      logger.warn('syncRootSessionToDirectory failed (projection tolerated)', {
        sessionId,
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }

  /**
   * 2026-12-12 会话二重投影修复：把 UI 会话行绑定到核会话 id，并收敛「同一核会话的
   * 重复投影」。这是 `SessionMessageService.persistAgentSessionId` 与首回合立即绑定的
   * **单一实现**（幂等）。
   *
   * 语义：
   * - `sessionId` 行不存在 → warn 返回 false（不写不删；persist 兜底）。
   * - holder（同 ks 的本地行）≠ 本行：
   *   - holder 为镜像行 → 并入本行：重指 parent/messages/task_run_logs/channels → 删除 holder
   *     → 其目录行 tombstone（捕获 holder workspace_key）；
   *   - holder 非镜像 → fail-closed（error，不写不删，避免歧义双写）。
   * - 更新本行 ks + `COALESCE(source,'user')`；孤儿父锚自愈；同步目录。
   * - **防御性目录收敛**：本行 workspace 内 `id != sessionId 且 agent_session_id = ks` 的目录活行
   *   批量 tombstone（覆盖「本地镜像行已删但目录残留」的存量/竞态）。
   */
  async bindKernelSessionMapping(sessionId: string, kernelSessionId: string): Promise<boolean> {
    const kernelId = typeof kernelSessionId === 'string' ? kernelSessionId.trim() : ''
    if (!sessionId || !kernelId) return false
    try {
      const database = await this.getDatabase()
      const now = new Date().toISOString()

      const selfRows = await database.select().from(sessionsTable).where(eq(sessionsTable.id, sessionId)).limit(1)
      const selfRow = selfRows[0]
      if (!selfRow) {
        logger.warn('bindKernelSessionMapping: session row missing (skip; persist fallback)', {
          sessionId,
          kernelSessionId: kernelId
        })
        return false
      }

      const holder = await database
        .select({
          id: sessionsTable.id,
          configuration: sessionsTable.configuration,
          workspace_key: sessionsTable.workspace_key
        })
        .from(sessionsTable)
        .where(eq(sessionsTable.agent_session_id, kernelId))
        .limit(1)

      let holderWorkspaceKey: string | null = null
      if (holder[0] && holder[0].id !== sessionId) {
        const holderRow = holder[0] as {
          id: string
          configuration: string | null
          workspace_key: string | null
        }
        if (!isMirrorConfiguration(holderRow.configuration)) {
          logger.error('bindKernelSessionMapping: agent_session_id held by non-mirror row, mapping write refused', {
            sessionId,
            kernelSessionId: kernelId,
            holderId: holderRow.id
          })
          return false
        }
        const mirrorId = holderRow.id
        holderWorkspaceKey = holderRow.workspace_key ?? null
        // 先重指全部外部引用，再删除镜像行（data_0005 同款顺序）。
        await database
          .update(sessionsTable)
          .set({ parent_session_id: sessionId, updated_at: now })
          .where(eq(sessionsTable.parent_session_id, mirrorId))
        await database
          .update(sessionMessagesTable)
          .set({ session_id: sessionId })
          .where(eq(sessionMessagesTable.session_id, mirrorId))
        await database
          .update(taskRunLogsTable)
          .set({ session_id: sessionId })
          .where(eq(taskRunLogsTable.session_id, mirrorId))
        await database
          .update(channelsTable)
          .set({ sessionId: sessionId })
          .where(eq(channelsTable.sessionId, mirrorId))
        await database.delete(sessionsTable).where(eq(sessionsTable.id, mirrorId))
        logger.info('bindKernelSessionMapping: mirror row merged into UI row', {
          sessionId,
          kernelSessionId: kernelId,
          mirrorId
        })
        if (holderWorkspaceKey) {
          await tombstoneRootSession(holderWorkspaceKey, mirrorId)
        }
      }

      await database
        .update(sessionsTable)
        .set({
          agent_session_id: kernelId,
          source: sql`COALESCE(${sessionsTable.source}, 'user')`,
          updated_at: now
        })
        .where(eq(sessionsTable.id, sessionId))

      // 孤儿父锚自愈（首回合 task/治理子会话镜像登记可能先于父映射落地）。
      await database
        .update(sessionsTable)
        .set({ parent_session_id: sessionId, updated_at: now })
        .where(
          and(
            isNull(sessionsTable.parent_session_id),
            sql`json_extract(${sessionsTable.configuration}, '$.parentKernelId') = ${kernelId}`
          )
        )

      await this.syncRootSessionToDirectory(sessionId)

      // 防御性目录收敛：同一 workspace 内同一核 id 的其它目录活行 → tombstone。
      const workspaces = new Set<string>()
      if (typeof selfRow.workspace_key === 'string' && selfRow.workspace_key) workspaces.add(selfRow.workspace_key)
      if (holderWorkspaceKey) workspaces.add(holderWorkspaceKey)
      for (const workspaceKey of workspaces) {
        try {
          const live = await listAllLiveRootSessions(workspaceKey)
          const stale = live
            .filter((row) => row.id !== sessionId && typeof row.agent_session_id === 'string')
            .filter((row) => (row.agent_session_id as string).trim() === kernelId)
            .map((row) => row.id)
          if (stale.length > 0) {
            await tombstoneRootSessions(workspaceKey, stale)
            logger.info('bindKernelSessionMapping: tombstoned stale directory rows for kernel id', {
              workspaceKey,
              kernelSessionId: kernelId,
              keepId: sessionId,
              tombstoned: stale.length
            })
          }
        } catch (error) {
          logger.warn('bindKernelSessionMapping: directory convergence failed (non-fatal)', {
            workspaceKey,
            kernelSessionId: kernelId,
            error: error instanceof Error ? error.message : String(error)
          })
        }
      }

      return true
    } catch (error) {
      // 交给调用方（首回合绑定安全包装 / persist try-catch）决定是否阻断；本方法不吞错。
      logger.error('bindKernelSessionMapping failed', {
        sessionId,
        kernelSessionId: kernelId,
        error: error instanceof Error ? error.message : String(error)
      })
      throw error
    }
  }

  async listSessions(
    agentId?: string,
    options: ListOptions & { includeAllSources?: boolean; workspaceKey?: string } = {}
  ): Promise<{ sessions: AgentSessionEntity[]; total: number }> {
    // 2026-11-16 会话目录架构：默认 workspace 视图 = 目录单源分页；
    // 目录不可用 → 安全回退本地分页（不得 500）。
    if (options.workspaceKey && !options.includeAllSources) {
      const directoryResult = await this.listSessionsFromWorkspaceDirectory(agentId, options.workspaceKey, options)
      if (directoryResult) return directoryResult
    }
    return this.listSessionsFromLocalDb(agentId, options)
  }

  /**
   * 本地 DB 分页（逃生门：无 workspaceKey / includeAllSources=true / 目录降级）。
   * 不做目录合并、不做远端全量展开。
   */
  private async listSessionsFromLocalDb(
    agentId: string | undefined,
    options: ListOptions & { includeAllSources?: boolean; workspaceKey?: string }
  ): Promise<{ sessions: AgentSessionEntity[]; total: number }> {
    // Build where conditions
    const whereConditions: SQL[] = []
    // F-E（2026-08-29）：治理子会话（parent_session_id 非空）不进会话主列表——
    // 其展示归属委派区/子会话视图。混入主列表造成「一大堆子会话、点开空白」噪音
    //（④-b 活测实证；GetHistory 对重启后无内核映射的子会话静默返回空历史）。
    whereConditions.push(isNull(sessionsTable.parent_session_id))
    // 2026-12-22 root 根治：ghost root mirror（root mirror + 占位名）永不出现在默认列表
    // （includeAllSources 逃生门同样排除；fork 标题/非占位名不受影响）。
    whereConditions.push(excludeGhostRootMirrorSql())
    // D1 子件④（2026-09-25）：来源默认过滤——主列表仅用户面会话（桥接直建/测试/
    // 渠道会话防污染）。委派区/blackbox 环/门控为全谱消费面，不经本方法。
    // `source IS NULL` 兼容兜底：data_0004 教训——单行脏数据不得从列表消失；
    // includeAllSources（API 层 query 参数透传）= 「显示全部」。
    if (!options.includeAllSources) {
      whereConditions.push(or(eq(sessionsTable.source, 'user'), isNull(sessionsTable.source))!)
      // E19 修复①（T9-J.3，2026-09-29）：排除 kernel-mirror 镜像行——镜像行出生登记
      // 缺省回落 'user'（classifySessionSource 兜底语义，非用户面断言）。NULL 安全：
      // `is not 1`（SQLite IS NOT 视 NULL 为可比值）——configuration 为 NULL / 无 mirror
      // 键的真用户行保留。
      // 2026-11-28 语义收窄（人类裁决）：E19 原意仅排除 governance/delegation 子镜像噪音，
      // **不排除真实根 kernel-mirror 会话**（含核数据的历史会话，如 11-25）。故谓词改为
      // 「保留非镜像 + 根 kernel-mirror；排除非根镜像（kind 非 kernel-mirror 或带父锚）」。
      // includeAllSources 全谱逃生门不受影响。
      whereConditions.push(keepUserOrRootMirrorSql())
    }
    if (agentId) {
      whereConditions.push(eq(sessionsTable.agent_id, agentId))
    }
    // E62（F14d/SB8/L4）严格工程仓过滤（2026-12-17 人类裁决）：
    // 显式非空 workspaceKey 只命中 `workspace_key = key`（走 idx_sessions_workspace）——
    // 不得再 OR workspace_key IS NULL，避免存量 NULL 旧行（属别的仓）泄漏到当前仓视图。
    // 该谓词仅在本地逃生门/降级路径生效；正常 workspace 列表走目录单源。
    if (options.workspaceKey) {
      whereConditions.push(eq(sessionsTable.workspace_key, options.workspaceKey))
    }
    const whereClause =
      whereConditions.length > 1
        ? and(...whereConditions)
        : whereConditions.length === 1
          ? whereConditions[0]
          : undefined

    // Get total count
    const database = await this.getDatabase()
    const totalResult = await database.select({ count: count() }).from(sessionsTable).where(whereClause)
    const total = totalResult[0].count

    // Build list query with pagination - sort by sort_order ASC, created_at DESC for tie-breaking
    const baseQuery = database
      .select()
      .from(sessionsTable)
      .where(whereClause)
      .orderBy(asc(sessionsTable.sort_order), desc(sessionsTable.created_at))

    const result =
      options.limit !== undefined
        ? options.offset !== undefined
          ? await baseQuery.limit(options.limit).offset(options.offset)
          : await baseQuery.limit(options.limit)
        : await baseQuery

    const sessions = result.map((row) => this.deserializeJsonFields(row)) as GetAgentSessionResponse[]
    logger.debug('listSessions: rows deserialized', { agentId, rows: result.length, sessions: sessions.length })

    await this.attachSessionTools(sessions, { agentId, stage: 'local db' })
    logger.debug('listSessions: tools stage ok', { agentId, sessions: sessions.length })

    return { sessions, total }
  }

  /**
   * S4.5 T14（E17.4 门控状态源）：全量会话登记读取——**含治理子会话**。
   *
   * listSessions 的 F-E 过滤（parent_session_id 非空不进主列表）面向会话列表
   * UI 噪音治理；E17 锁谓词必须覆盖一切 agent 形态（设计书 E17.1 要点①——
   * 主线程/普通 subagent/GN-004/Homura/Geass 不分发起方），故门控专用查询
   * 不做该过滤。accessible_paths 由 deserializeJsonFields 反序列化为数组。
   */
  async listGateSessions(): Promise<
    Array<{
      id: string
      name: string
      agent_session_id: string | null
      parent_session_id: string | null
      accessible_paths: string[]
      updated_at: string
      source: string | null
    }>
  > {
    const database = await this.getDatabase()
    const result = await database
      .select({
        id: sessionsTable.id,
        name: sessionsTable.name,
        agent_session_id: sessionsTable.agent_session_id,
        parent_session_id: sessionsTable.parent_session_id,
        accessible_paths: sessionsTable.accessible_paths,
        updated_at: sessionsTable.updated_at,
        // D1 子件④：门控观测面带 source（全谱消费面，不加来源过滤）
        source: sessionsTable.source,
        // 2026-12-22 第四轮 P3：全谱接口过滤本地 ghost root mirror（不把隐藏 ghost 当会话消费）。
        configuration: sessionsTable.configuration
      })
      .from(sessionsTable)
    const visibleRows = result.filter(
      (row) =>
        !isGhostRootMirrorLocalRow({
          parent_session_id: row.parent_session_id,
          source: row.source,
          configuration: row.configuration,
          name: row.name
        })
    )
    return visibleRows.map((row) => {
      const deserialized = this.deserializeJsonFields(row) as {
        accessible_paths?: string[] | null
      }
      return {
        id: row.id,
        name: row.name,
        agent_session_id: row.agent_session_id ?? null,
        parent_session_id: row.parent_session_id ?? null,
        accessible_paths: Array.isArray(deserialized.accessible_paths) ? deserialized.accessible_paths : [],
        updated_at: row.updated_at,
        source: row.source ?? null
      }
    })
  }

  /**
   * F5（2026-09-05）：委派区数据源——按 parent_session_id 列当前主会话委派出的
   * 全部治理子会话。区别于 listGateSessions（全量、含父子）与 listSessions（过滤
   * 子会话）：本方法只返回指定父会话的直接子会话，权威数据源 = sessions 表。
   */
  async listChildSessions(parentSessionId: string): Promise<
    Array<{
      id: string
      name: string
      agent_session_id: string | null
      parent_session_id: string | null
      source: string | null
      governance_type: string | null
      /** R3-1（H3=D 归档排序辅助）：会话创建时刻；渲染层 origin 分组不依赖该值。 */
      created_at: string
      /** R5-17（工时）：会话最后更新时刻（非运行态子代理结束时间源；缺源不估算）。 */
      updated_at: string | null
    }>
  > {
    const database = await this.getDatabase()
    const result = await database
      .select()
      .from(sessionsTable)
      .where(eq(sessionsTable.parent_session_id, parentSessionId))
      .orderBy(asc(sessionsTable.created_at))

    return result.map((row) => {
      const deserialized = this.deserializeJsonFields(row) as {
        configuration?: { kind?: string; governanceType?: string } | null
      }
      return {
        id: row.id,
        name: row.name,
        agent_session_id: row.agent_session_id ?? null,
        parent_session_id: row.parent_session_id ?? null,
        // D1 子件④：委派区观测面带 source（全谱消费面，不加来源过滤）
        source: row.source ?? null,
        // R5 F1b（2026-10-24）：`governance_type` 只承载治理类型。
        // 历史实现无配置时回落 `row.name`——但 **task 子行的 name 是任务描述**
        //（如「执行 sleep 300」），渲染层把任意非空 type 判为治理 ⇒ 全部子节点被剔出主树。
        // 保持 legacy 兼容：仅当 name 本身是治理族标签（Geass/Homura/GN-004）才回落。
        governance_type:
          deserialized.configuration?.governanceType ?? legacyGovernanceTypeFromName(row.name) ?? null,
        // R3-1：归档回合排序辅助（created_at 只作排序，不参与 origin 分组）
        created_at: row.created_at,
        // R5-17：工时（子代理结束时间源；缺列/缺值 → null，不估算）
        updated_at: row.updated_at ?? null
      }
    })
  }

  async updateSession(
    agentId: string,
    id: string,
    updates: UpdateSessionRequest
  ): Promise<UpdateSessionResponse | null> {
    // Check if session exists
    const existing = await this.getSession(agentId, id)
    if (!existing) {
      return null
    }

    // Validate agent exists if changing main_agent_id
    // We'll skip this validation for now to avoid circular dependencies

    const now = new Date().toISOString()

    if (updates.accessible_paths !== undefined) {
      // WP-A（2026-12-14 人类裁决）：允许删除最后一个 root——显式空数组原样保留（[]），
      // 不走 resolveAccessiblePaths 的默认 Data/Agents 兜底，进入「未选工程仓」态。
      if (updates.accessible_paths.length === 0) {
        updates.accessible_paths = []
      } else {
        updates.accessible_paths = this.resolveAccessiblePaths(updates.accessible_paths, existing.agent_id)
      }
    }

    // E62（F14d/SB8/L4）搬仓检测：accessible_paths 变化 → workspace_key 重算。
    // existing 经 deserializeJsonFields（accessible_paths 已数组化，null→undefined）。
    const oldWorkspaceKey = workspaceKeyFromPaths(existing.accessible_paths)
    const newWorkspaceKey =
      updates.accessible_paths !== undefined ? workspaceKeyFromPaths(updates.accessible_paths) : oldWorkspaceKey
    const workspaceMoved = oldWorkspaceKey !== newWorkspaceKey

    const modelUpdates: Partial<Record<AgentModelField, string | undefined>> = {}
    for (const field of this.modelFields) {
      if (Object.prototype.hasOwnProperty.call(updates, field)) {
        modelUpdates[field] = updates[field as keyof UpdateSessionRequest] as string | undefined
      }
    }

    if (Object.keys(modelUpdates).length > 0) {
      await this.validateAgentModels(existing.agent_type, modelUpdates)
    }

    const serializedUpdates = this.serializeJsonFields(updates)

    const updateData: Partial<SessionRow> = {
      updated_at: now
    }
    const replaceableFields = Object.keys(AgentBaseSchema.shape) as (keyof SessionRow)[]

    for (const field of replaceableFields) {
      if (Object.prototype.hasOwnProperty.call(serializedUpdates, field)) {
        const value = serializedUpdates[field as keyof typeof serializedUpdates]
        ;(updateData as Record<string, unknown>)[field] = value ?? null
      }
    }

    // E62：workspace_key 随搬仓更新（DB 列与 accessible_paths 同步演进）
    if (workspaceMoved) {
      updateData.workspace_key = newWorkspaceKey
    }

    const database = await this.getDatabase()
    await database.update(sessionsTable).set(updateData).where(eq(sessionsTable.id, id))

    // 2026-11-16 会话目录架构：搬仓闭环——旧仓 tombstone + 新仓 upsert；
    // 纯改名/字段更新也 upsert 刷新（跨实例远端摘要跟随最新）。
    if (workspaceMoved && oldWorkspaceKey) {
      await tombstoneRootSession(oldWorkspaceKey, id)
    }

    const result = await this.getSession(agentId, id)
    if (result && newWorkspaceKey) {
      const baseRow = this.rootRowFromSession(result)
      if (baseRow) {
        // 2026-12-18 跨实例一致性：仅非显式改名路径保留目录已存在显示名；
        // 显式 updates.name 仍以更新值写目录。
        const displayRow =
          updates.name === undefined
            ? await this.preserveDirectoryDisplayName(baseRow, newWorkspaceKey, id)
            : baseRow
        const rootRow = await this.preserveAvailableContentState(
          displayRow,
          [newWorkspaceKey, oldWorkspaceKey],
          id
        )
        await upsertRootSession(newWorkspaceKey, rootRow)
      }
    }

    return result
  }

  /**
   * 获取 cherry session → opencode 内核会话的映射（指针）。
   * 供历史拉取（GetHistory 从 opencode 读）使用。
   */
  async getKernelSessionMapping(sessionId: string): Promise<{ agentId: string; agentSessionId: string } | null> {
    const database = await this.getDatabase()
    const result = await database
      .select({ agent_id: sessionsTable.agent_id, agent_session_id: sessionsTable.agent_session_id })
      .from(sessionsTable)
      .where(eq(sessionsTable.id, sessionId))
      .limit(1)

    if (!result[0]) {
      return null
    }

    return {
      agentId: result[0].agent_id,
      agentSessionId: result[0].agent_session_id ?? ''
    }
  }

  /**
   * 反向映射：kernel（opencode ses_…）会话 id → Cherry 会话 id。
   * Stage0（2026-11-28 裁决中心按会话隔离修复）：u6 awaiting 主路径只持有
   * `signal.session_id`（kernel id），需反查 Cherry 会话戳 `channel_session_id`
   * 才能按会话归属；查不到（陈旧/未登记）返回 null，由调用方回落「未归属」桶。
   */
  async getCherrySessionIdByKernelId(kernelSessionId: string): Promise<string | null> {
    const kernel = typeof kernelSessionId === 'string' ? kernelSessionId.trim() : ''
    if (!kernel) return null
    const database = await this.getDatabase()
    const rows = await database
      .select({ id: sessionsTable.id })
      .from(sessionsTable)
      .where(eq(sessionsTable.agent_session_id, kernel))
      .limit(1)
    return rows[0]?.id ?? null
  }

  /**
   * E23（2026-09-29）：本地消息存在性——「行存在但映射指针空」时的两态分离判据。
   * session_messages 由 persistExchange 逐回合写入（渲染层 AgentMessageDataSource 与
   * headless 渠道共用通道）：有行 = 该会话曾发生过对话 = 曾建立过核会话（此刻映射
   * 指针为空即映射丢失）；无行 = 新会话（核会话尚未诞生）。
   * 存在性探测（limit 1），不拉消息体。
   */
  async hasLocalSessionMessages(sessionId: string): Promise<boolean> {
    const database = await this.getDatabase()
    const rows = await database
      .select({ id: sessionMessagesTable.id })
      .from(sessionMessagesTable)
      .where(eq(sessionMessagesTable.session_id, sessionId))
      .limit(1)
    return rows.length > 0
  }

  /**
   * 登记治理子会话（2026-08-25 方案C「走同一管道」）：治理 child 由 Python 桥接
   * 直接 spawn（绕过 createSession），主进程在消费 subagent-start 事件时补登记，
   * 使 child 进入 sessions 表、获得 Cherry session id 与 parent_session_id 锚点，
   * 从而能走「同一消息管道」（历史从 opencode 拉 + 实时走 SessionStreamBus）。
   * 不做 agents 外键校验：治理 agent（gn004/homura/geass）不在 agents 表，
   * agent_id 复用父会话（eureka），治理类型记入 configuration。
    */
  async registerChildSession(
    parentSessionId: string,
    childKernelSessionId: string,
    governanceType: string,
    opts?: RegisterChildSessionOptions
  ): Promise<string | null> {
    if (!parentSessionId || !childKernelSessionId) return null

    const database = await this.getDatabase()

    // P0-2（2026-09-01 幂等化）：insert 前按 agent_session_id 查重，命中则返回
    // 既有 cherryId（与 SubmissionStore 内容指纹闸同构）——防同一核会话（SSE 事件
    // 重放 / subagent-start 重复消费 / 桥接重试）登记出两行两个身份，下游以
    // cherryId 为 key 的协调器/桥接事务库因此分叉。
    const existing = await database
      .select({ id: sessionsTable.id, parent_session_id: sessionsTable.parent_session_id })
      .from(sessionsTable)
      .where(eq(sessionsTable.agent_session_id, childKernelSessionId))
      .limit(1)
    if (existing[0]?.id) {
      // D1 子件③竞态愈合：核 session.created 镜像登记可能先于 subagent-start 消费
      // 完成（首回合父映射未持久化时镜像行 parent 锚点缺省 NULL）。幂等命中此类
      // 缺锚镜像行时补锚 + 来源正名。E5（T9-C.3）：source 按 kind 分流——治理
      // 路径权威来源 = governance（现状恒等）；task 路径 = delegation（修前恒
      // 'governance' 会把 task 行正名成治理——隐性错一并修）。
      if (existing[0].parent_session_id === null) {
        const taskKind = opts?.kind === 'task'
        const family = normalizeGovernanceAgentName(governanceType)
        // F-04 G3：治理族与普通 subagent 同构（任务摘要 + 最小治理标识）；
        // 无任务摘要时回落族名（保持既有行为）。
        const healedName = taskKind
          ? taskSummaryDisplayName(opts.taskSummary ?? governanceType)
          : governanceDisplayName(family, opts?.taskSummary, governanceType)
        await database
          .update(sessionsTable)
          .set({
            parent_session_id: parentSessionId,
            source: taskKind ? 'delegation' : 'governance',
            name: healedName,
            updated_at: new Date().toISOString()
          })
          .where(eq(sessionsTable.id, existing[0].id))
        // 2026-11-16：子会话愈合不再回写 workspace 索引（子会话不进主列表）。
        logger.info('Governance child mirror row healed (parent anchor + source)', {
          childSessionId: existing[0].id,
          parentSessionId,
          childKernelSessionId
        })
      }
      logger.info('Governance child session already registered, returning existing id (idempotent hit)', {
        childSessionId: existing[0].id,
        childKernelSessionId
      })
      return existing[0].id
    }

    const parent = await database
      .select({
        agent_id: sessionsTable.agent_id,
        agent_type: sessionsTable.agent_type,
        accessible_paths: sessionsTable.accessible_paths,
        workspace_key: sessionsTable.workspace_key
      })
      .from(sessionsTable)
      .where(eq(sessionsTable.id, parentSessionId))
      .limit(1)

    if (!parent[0]) {
      logger.warn('registerChildSession: parent session not found', { parentSessionId })
      return null
    }

    const id = `session_${Date.now()}_${Math.random().toString(36).substring(2, 11)}`
    const now = new Date().toISOString()
    // 三族标准名（2026-08-27）：新写入一律标准形；历史小写 governanceType 读时归一比对
    // （历史形态为无连字符 'gn004'，与标准形 'GN-004' 归一到同族）。
    // E5（T9-C.3）：task 路径（kind='task'）name = 任务摘要截断、source='delegation'、
    // configuration 三要素（taskSummary/parentRef/dispatchedAt）；治理路径恒等现状。
    const taskKind = opts?.kind === 'task'
    // f14 SB6 / E45：未识别的 governanceType（含显式 'unknown' = 载荷缺失的语义真空）
    // **不得**静默冒充 'Homura'——用原值呈现（不伪造治理身份）。三族标准名映射保持不变。
    const family = normalizeGovernanceAgentName(governanceType)
    // F-04 G3：治理子会话 name = 任务摘要 + 最小治理标识（与普通 subagent 同构）；
    // 无 taskSummary 时回落族名/原值（向后兼容）。
    const name = taskKind
      ? taskSummaryDisplayName(opts.taskSummary ?? governanceType)
      : governanceDisplayName(family, opts?.taskSummary, governanceType)

    try {
      await database.insert(sessionsTable).values({
        id,
        agent_type: parent[0].agent_type,
        agent_id: parent[0].agent_id,
        name,
        model: '',
        agent_session_id: childKernelSessionId,
        parent_session_id: parentSessionId,
        // 2026-08-26 实锤修复：accessible_paths 必须继承父会话（缺省 NULL → 反序列化为
        // undefined → 渲染端 AgentSessionEntitySchema 必填校验失败 → 一条治理子会话
        // 行毒化整个 listSessions 响应，左侧会话列表报「获取会话失败」）
        accessible_paths: parent[0].accessible_paths ?? '[]',
        // 2026-12-17：子会话插入同步落 workspace_key（继承父行归属），消除新增 NULL 写路径。
        workspace_key: effectiveWorkspaceKeyOfRow(parent[0]),
        // D1 子件④：治理子会话来源标记（登记路径权威，不经 classify 推断）；
        // E5：task 子会话 delegation（与 classifySessionSource 推断口径一致）
        source: taskKind ? 'delegation' : 'governance',
        configuration: taskKind
          ? JSON.stringify({
              kind: 'task-child',
              taskSummary: opts.taskSummary ?? governanceType,
              // 2026-11-16：task 入口也可能是治理族（如 task 拉起的 GN-004）。
              // 身份在生产侧带族：仅当 governanceType 可归一到三族时写入，普通 task 不写，
              // 避免把普通委派误标成 unknown 治理族。
              ...(family ? { governanceType: family } : {}),
              parentRef: parentSessionId,
              dispatchedAt: opts.dispatchedAt ?? now
            })
          : JSON.stringify({ kind: 'governance-child', governanceType }),
        sort_order: 0,
        created_at: now,
        updated_at: now
      })
    } catch (error) {
      // P0-2 并发竞态兜底（前瞻兼容）：agent_session_id 的 UNIQUE 约束由 data_0005
      // 迁移落库（后续 T4），本阶段 DB 尚无该约束、此路径不触发；落库后并发双插
      // 由这里兜底——catch 唯一冲突 → 重查返回既有 cherryId。非唯一冲突错误原样
      // 上抛（不吞错、不 fail-open）；重查仍无行同样上抛原错误。
      if (!isUniqueConstraintError(error)) throw error
      const raced = await database
        .select({ id: sessionsTable.id })
        .from(sessionsTable)
        .where(eq(sessionsTable.agent_session_id, childKernelSessionId))
        .limit(1)
      const racedId = raced[0]?.id
      if (racedId) {
        logger.warn('registerChildSession: unique race detected, returning existing child session', {
          childSessionId: racedId,
          parentSessionId,
          childKernelSessionId,
          governanceType
        })
        return racedId
      }
      throw error
    }

    // 2026-11-16 故障修复：治理/task 子会话不写 workspace 索引——它们不进入
    // listSessions 主列表（parent_session_id 非空被过滤），写入只会造成索引膨胀。

    logger.info('Governance child session registered', {
      childSessionId: id,
      parentSessionId,
      childKernelSessionId,
      governanceType
    })

    return id
  }

  /**
   * D1 子件③（2026-09-25）：核镜像登记器——「新会话出生」驱动登记的第④个写入入口。
   *
   * 驱动源：核事件流 `session.created`（`session.updated` 幂等兜底）+ 冷启动差集
   * 回填（EurekaAgentService 接线）。幂等键 = `agent_session_id`（P0-2 查重 +
   * data_0005 UNIQUE 部分索引兜底，与 registerChildSession 同款竞态仲裁）。
   *
   * 覆盖 F6-γ（task 子会话零登记）/ D-3b（K2C 懒登记口径否决）/ D-B6-G（冷启动
   * 锁盲）/ OB-9（桥接直投会话不可达）的共同根因：登记仅依赖 cherry 侧触点。
   *
   * 语义约定：
   * - 出生登记不得失败于「父锚点未解析」——父核会话未登记时 parent_session_id
   *   落 NULL，核 parentID 留存 configuration.parentKernelId 待愈合（愈合路径：
   *   父登记时自愈 / persistAgentSessionId 映射落地时自愈 / registerChildSession
   *   幂等命中时自愈）。
   * - 归属 agent：父行继承 → agents 表首个 eureka agent 兜底 → 无则 fail-closed
   *   返回 null（不产生 FK 违规行）。
   * - 镜像行 configuration 恒带 `mirror: true` 标记（persistAgentSessionId 双写
   *   竞态仲裁的识别依据）。
   */
  /**
   * 2026-12-22 P2-5：skip early-return 路径的父锚自愈——
   * 兼容旧确定性 mirror id（历史 canonical id）与 configuration.parentCherryId，
   * 将本地子行重指到实际复用的目录 root id（不产生 local mirror 行）。
   */
  private async healChildParentAnchorsToRootId(rootCherryId: string, kernelSessionId: string): Promise<void> {
    const database = await this.getDatabase()
    const now = new Date().toISOString()
    const oldMirrorId = kernelMirrorCherryId(kernelSessionId)
    if (oldMirrorId !== rootCherryId) {
      await database
        .update(sessionsTable)
        .set({ parent_session_id: rootCherryId, updated_at: now })
        .where(and(eq(sessionsTable.parent_session_id, oldMirrorId), ne(sessionsTable.id, rootCherryId)))
    }
    await database
      .update(sessionsTable)
      .set({ parent_session_id: rootCherryId, updated_at: now })
      .where(
        and(
          isNull(sessionsTable.parent_session_id),
          or(isNull(sessionsTable.agent_session_id), ne(sessionsTable.agent_session_id, kernelSessionId)),
          sql`json_extract(${sessionsTable.configuration}, '$.parentKernelId') = ${kernelSessionId}`,
          sql`(${sessionsTable.agent_session_id} IS NULL OR json_extract(${sessionsTable.configuration}, '$.parentKernelId') <> ${sessionsTable.agent_session_id})`
        )
      )
    const cherryAnchors = new Set<string>([oldMirrorId, kernelSessionId, rootCherryId])
    for (const anchorId of cherryAnchors) {
      const rows = await database
        .select({
          id: sessionsTable.id,
          parent_session_id: sessionsTable.parent_session_id,
          configuration: sessionsTable.configuration
        })
        .from(sessionsTable)
        .where(sql`json_extract(${sessionsTable.configuration}, '$.parentCherryId') = ${anchorId}`)
      for (const row of rows) {
        if (row.id === rootCherryId) continue
        const config = parseSessionConfiguration(row.configuration)
        if (!config || config.parentCherryId !== anchorId) continue
        const nextConfiguration = { ...config, parentCherryId: rootCherryId }
        const nextParent =
          row.parent_session_id == null ||
          row.parent_session_id === oldMirrorId ||
          row.parent_session_id === anchorId
            ? rootCherryId
            : row.parent_session_id
        await database
          .update(sessionsTable)
          .set({
            configuration: JSON.stringify(nextConfiguration),
            parent_session_id: nextParent,
            updated_at: now
          })
          .where(eq(sessionsTable.id, row.id))
      }
    }
  }

  async registerKernelMirrorSession(
    info: KernelMirrorRegistration
  ): Promise<{ cherryId: string; created: boolean } | null> {
    const kernelSessionId = info.kernelSessionId
    if (!kernelSessionId) return null
    const explicitWorkspaceRoot = typeof info.workspaceRoot === 'string' ? info.workspaceRoot.trim() : ''
    // 2026-12-15：engage 探针会话属内部握手链路，不得登记为用户可见本地 mirror 行。
    if (isEurekaProbeSessionId(kernelSessionId)) {
      logger.info('registerKernelMirrorSession: eureka engage probe session skipped (internal)', {
        kernelSessionId
      })
      return null
    }

    const database = await this.getDatabase()

    // P0-2 查重（写放大防护：session.updated 兜底路径已登记即短路返回，零写入）
    const existing = await database
      .select({
        id: sessionsTable.id,
        name: sessionsTable.name,
        parent_session_id: sessionsTable.parent_session_id,
        source: sessionsTable.source,
        configuration: sessionsTable.configuration
      })
      .from(sessionsTable)
      .where(eq(sessionsTable.agent_session_id, kernelSessionId))
      .limit(1)
    /**
     * FIX（2026-11-18）：父锚解析——优先 Cherry 父 id（sessions.id），回退 kernel 父 id
     * （sessions.agent_session_id）。返回 Cherry 行 id 或 null（父行暂缺 = 待自愈）。
     */
    const resolveParentCherryId = async (cherryId?: string, kernelId?: string): Promise<string | null> => {
      if (cherryId) {
        const cherryRows = await database
          .select({ id: sessionsTable.id, agent_id: sessionsTable.agent_id })
          .from(sessionsTable)
          .where(eq(sessionsTable.id, cherryId))
          .limit(1)
        if (cherryRows[0]?.id) return cherryRows[0].id
      }
      if (kernelId) {
        const kernelRows = await database
          .select({ id: sessionsTable.id, agent_id: sessionsTable.agent_id })
          .from(sessionsTable)
          .where(eq(sessionsTable.agent_session_id, kernelId))
          .limit(1)
        if (kernelRows[0]?.id) return kernelRows[0].id
      }
      return null
    }
    if (existing[0]?.id) {
      const existingRow = existing[0] as {
        id: string
        name: string | null
        parent_session_id: string | null
        source: string | null
        configuration: string | null
      }
      let isMirror = false
      let existingConfiguration: Record<string, unknown> = {}
      try {
        existingConfiguration = JSON.parse(existingRow.configuration ?? '{}') as Record<string, unknown>
        isMirror = existingConfiguration.mirror === true
      } catch {
        isMirror = false
        existingConfiguration = {}
      }
      // FIX（2026-11-18，20261118_模块0_治理child父锚随核session持久化.md）：
      // 幂等命中缺锚镜像行补锚——优先按 **Cherry 父 id**（issues parentCherrySessionId，
      // 核 metadata.parentCherryId 读面），回退 parentKernelSessionId；父行暂缺时保留
      // configuration.parentCherryId 供后续自愈（不伪造 kernel parent）。
      const anchorKernelId = info.parentKernelSessionId
      const anchorCherryId = info.parentCherrySessionId
      if ((anchorCherryId || anchorKernelId) && existingRow.parent_session_id === null) {
        if (isMirror) {
          const healParentId = await resolveParentCherryId(anchorCherryId, anchorKernelId)
          if (healParentId) {
            const healedSource = classifySessionSource({
              parentID: anchorCherryId ?? anchorKernelId,
              agent: info.agent
            })
            const nextConfiguration = anchorCherryId
              ? { ...existingConfiguration, parentCherryId: anchorCherryId }
              : existingConfiguration
            await database
              .update(sessionsTable)
              .set({
                parent_session_id: healParentId,
                source: healedSource,
                ...(anchorCherryId ? { configuration: JSON.stringify(nextConfiguration) } : {}),
                updated_at: new Date().toISOString()
              })
              .where(eq(sessionsTable.id, existingRow.id))
            logger.info('Kernel mirror row healed on idempotent hit (parent anchor + source)', {
              cherryId: existingRow.id,
              parentCherryId: healParentId,
              healedSource,
              kernelSessionId
            })
          } else if (anchorCherryId) {
            const nextConfiguration = { ...existingConfiguration, parentCherryId: anchorCherryId }
            await database
              .update(sessionsTable)
              .set({ configuration: JSON.stringify(nextConfiguration), updated_at: new Date().toISOString() })
              .where(eq(sessionsTable.id, existingRow.id))
            logger.info('Kernel mirror row retained parentCherryId for later self-heal', {
              cherryId: existingRow.id,
              parentCherryId: anchorCherryId,
              kernelSessionId
            })
          }
        }
      }
      // 2026-12-22 root 根治（第四轮 P2-1）：本地幂等命中若为 root mirror ghost（占位名）不得用
      // title 补名或复活；但 incoming 明确携带 fork 信号时允许把旧占位 mirror 升级为 fork
      // （持久化 sessionKind/forkParentSessionId + 补名同步目录），不永久残留 `未命名`。
      const existingIsGhostRootMirror = isGhostRootMirrorLocalRow({
        parent_session_id: existingRow.parent_session_id,
        source: existingRow.source,
        configuration: existingRow.configuration,
        name: existingRow.name
      })
      const incomingTitle = typeof info.title === 'string' ? info.title.trim() : ''
      const currentName = typeof existingRow.name === 'string' ? existingRow.name.trim() : ''
      const incomingForkSignal = isForkMirrorSignal({
        sessionKind: info.sessionKind,
        forkParentSessionId: info.forkParentSessionId,
        title: incomingTitle
      })
      if (existingIsGhostRootMirror && !incomingForkSignal) {
        logger.debug('registerKernelMirrorSession: local root mirror ghost idempotent hit kept hidden', {
          cherryId: existingRow.id,
          kernelSessionId
        })
        return { cherryId: existing[0].id, created: false }
      }
      const mergedExistingConfiguration: Record<string, unknown> = { ...existingConfiguration }
      let configurationChanged = false
      if (incomingForkSignal) {
        if (info.sessionKind && mergedExistingConfiguration.sessionKind !== info.sessionKind) {
          mergedExistingConfiguration.sessionKind = info.sessionKind
          configurationChanged = true
        }
        if (
          info.forkParentSessionId &&
          mergedExistingConfiguration.forkParentSessionId !== info.forkParentSessionId
        ) {
          mergedExistingConfiguration.forkParentSessionId = info.forkParentSessionId
          configurationChanged = true
        }
      }
      const placeholderNames = new Set(['', '未命名', 'eureka', kernelSessionId, info.agent ?? ''])
      if (isMirror && placeholderNames.has(currentName)) {
        const targetName = incomingTitle !== '' ? incomingTitle : '未命名'
        const nextUpdate: Record<string, unknown> = {}
        if (currentName !== targetName) nextUpdate.name = targetName
        if (configurationChanged) nextUpdate.configuration = JSON.stringify(mergedExistingConfiguration)
        if (Object.keys(nextUpdate).length > 0) {
          nextUpdate.updated_at = new Date().toISOString()
          await database
            .update(sessionsTable)
            .set(nextUpdate as Partial<SessionRow>)
            .where(eq(sessionsTable.id, existingRow.id))
        }
        await this.syncMirrorDisplayNameToDirectory(existingRow.id, targetName)
        if (currentName !== targetName) {
          logger.info('Kernel mirror row name filled/healed on idempotent hit', {
            cherryId: existingRow.id,
            kernelSessionId,
            targetName
          })
        }
      } else if (configurationChanged) {
        await database
          .update(sessionsTable)
          .set({
            configuration: JSON.stringify(mergedExistingConfiguration),
            updated_at: new Date().toISOString()
          })
          .where(eq(sessionsTable.id, existingRow.id))
      }
      return { cherryId: existing[0].id, created: false }
    }

    // 父锚点解析（FIX 2026-11-18）：优先 Cherry 父 id（sessions.id）→ 回退核 parentID。
    // 解析到的父行继承归属 agent / agent_type / 工作区。
    const parentSelect = {
      id: sessionsTable.id,
      agent_id: sessionsTable.agent_id,
      agent_type: sessionsTable.agent_type,
      accessible_paths: sessionsTable.accessible_paths
    }
    let parent: { id: string; agent_id: string; agent_type: string; accessible_paths: string | null } | null = null
    if (info.parentCherrySessionId) {
      const cherryParentRows = await database
        .select(parentSelect)
        .from(sessionsTable)
        .where(eq(sessionsTable.id, info.parentCherrySessionId))
        .limit(1)
      parent = cherryParentRows[0] ?? null
    }
    if (!parent && info.parentKernelSessionId) {
      const parentRows = await database
        .select(parentSelect)
        .from(sessionsTable)
        .where(eq(sessionsTable.agent_session_id, info.parentKernelSessionId))
        .limit(1)
      parent = parentRows[0] ?? null
    }

    // 归属 agent：父继承 → eureka agent 兜底 → fail-closed
    let agentId = parent?.agent_id
    let agentType = parent?.agent_type
    let accessiblePaths = parent?.accessible_paths ?? '[]'
    // 2026-12-18 全量统一：内核 workspace_root 权威——优先于父行继承 / 最近活动会话仓 / agent 默认根。
    if (explicitWorkspaceRoot) {
      accessiblePaths = JSON.stringify([explicitWorkspaceRoot])
    }
    if (!agentId) {
      const fallback = await database
        .select({ id: agentsTable.id, type: agentsTable.type, accessible_paths: agentsTable.accessible_paths })
        .from(agentsTable)
        .where(and(eq(agentsTable.type, 'eureka'), isNull(agentsTable.deleted_at)))
        .limit(1)
      if (!fallback[0]) {
        logger.warn('registerKernelMirrorSession: no eureka agent available, skipped (fail-closed)', {
          kernelSessionId
        })
        return null
      }
      agentId = fallback[0].id
      agentType = fallback[0].type
      const agentDefaultPaths = fallback[0].accessible_paths ?? '[]'
      // WP-A（2026-12-14）：无父行时优先所属/最近活动会话的工程仓根，而非 agent 默认根
      //（否则新仓会话的核镜像会被 D:\eureka_agent 继承回来覆盖当前会话根）。
      if (!explicitWorkspaceRoot) {
        const ownerPaths = await this.resolveFallbackSessionAccessiblePaths(agentId)
        accessiblePaths = ownerPaths !== null ? JSON.stringify(ownerPaths) : agentDefaultPaths
      }
    }

    const source = classifySessionSource({
      explicitSource: info.sourceHint,
      parentID: info.parentCherrySessionId ?? info.parentKernelSessionId,
      agent: info.agent,
      channelBound: info.channelBound,
      title: info.title
    })
    const govName = source === 'governance' ? normalizeGovernanceAgentName(info.agent ?? '') : null
    const incomingTitle = typeof info.title === 'string' ? info.title.trim() : ''
    // 2026-12-22：无 title 回退中性占位名（不得回退 info.agent='eureka' → 幽灵 eureka 会话）。
    const name = govName ?? (incomingTitle !== '' ? incomingTitle : '未命名')

    // 镜像行 configuration：治理行保持 kind='governance-child' 兼容既有读取面
    // （listChildSessions governance_type / data_0006 回填规则）；parentKernelId
    // 留存供父锚点自愈；mirror:true 为双写竞态仲裁识别标记。
    const configuration: Record<string, unknown> = {
      kind: source === 'governance' ? 'governance-child' : source === 'delegation' ? 'delegation-child' : 'kernel-mirror',
      mirror: true
    }
    if (source === 'governance') configuration.governanceType = info.agent ?? govName
    if (info.parentKernelSessionId) configuration.parentKernelId = info.parentKernelSessionId
    // FIX（2026-11-18）：留存 Cherry 父锚（父行暂缺时供后续自愈；SSE 丢弃场景主锚）。
    if (info.parentCherrySessionId) configuration.parentCherryId = info.parentCherrySessionId
    // 2026-12-22 第四轮 P2-1：fork 信号持久化（ghost 判定识别 fork 不删；无标题 fork 补名可同步）。
    if (typeof info.sessionKind === 'string' && info.sessionKind.trim() !== '') {
      configuration.sessionKind = info.sessionKind.trim()
    }
    if (typeof info.forkParentSessionId === 'string' && info.forkParentSessionId.trim() !== '') {
      configuration.forkParentSessionId = info.forkParentSessionId.trim()
    }

    const now = new Date().toISOString()
    // 2026-12-10：出生镜像行建目录（左侧 useSessions 以 workspace 目录为真相源；
    // 只插 sessions 行而不 upsert 目录 → fork 子会话已入库但左侧不出现）。
    // accessiblePaths 是 DB 里的 JSON 字符串（如 '["D:\\\\eureka_agent"]'），
    // 必须解析为数组后再派生 workspaceKey，否则 workspaceKeyFromPaths 返回 null。
    let accessiblePathList: string[] = []
    try {
      const parsed = JSON.parse(accessiblePaths)
      if (Array.isArray(parsed)) {
        accessiblePathList = parsed.filter((item): item is string => typeof item === 'string')
      }
    } catch {
      accessiblePathList = []
    }
    const workspaceKey = workspaceKeyFromPaths(accessiblePathList)

    // 2026-12-18 全量统一：跨实例 canonical identity——共享目录已有同 kernel live 根行时
    // 复用其 Cherry id（避免重复目录行）；否则使用确定性镜像 id（替换随机 id）。
    let id = kernelMirrorCherryId(kernelSessionId)
    let liveDirectoryRow: RootSessionRow | null = null
    if (workspaceKey) {
      liveDirectoryRow = await findLiveRootSessionByKernelId(workspaceKey, kernelSessionId)
      if (liveDirectoryRow?.id) id = liveDirectoryRow.id
    }

    const isRootUserCandidate =
      source === 'user' &&
      parent === null &&
      !info.parentKernelSessionId &&
      !info.parentCherrySessionId
    // 2026-12-22：本地无同 kernel 行、但共享工作区目录已有同 kernel live root 行 →
    // 不插本地 mirror 行、不重写目录，直接复用目录行（跨实例 canonical identity；
    // 仅在 root user 出生路径生效，避免干扰治理/委派子镜像的父锚点自愈）。
    if (workspaceKey && isRootUserCandidate && liveDirectoryRow?.id) {
      const directoryId = liveDirectoryRow.id
      if (isGhostDirectoryMirrorRow(liveDirectoryRow)) {
        logger.info('registerKernelMirrorSession: live directory row is ghost mirror placeholder; skipped', {
          cherryId: directoryId,
          kernelSessionId,
          workspaceKey
        })
        return { cherryId: directoryId, created: false }
      }
      try {
        // P2-5：保持本地先到子行 parent 锚点（含旧确定性 mirror id / parentCherryId 重指）。
        await this.healChildParentAnchorsToRootId(directoryId, kernelSessionId)
      } catch (error) {
        logger.warn('registerKernelMirrorSession: child parent anchor heal failed (non-fatal)', {
          directoryId,
          kernelSessionId,
          error: error instanceof Error ? error.message : String(error)
        })
      }
      logger.info('registerKernelMirrorSession: reused existing live directory root row (local mirror skipped)', {
        cherryId: directoryId,
        kernelSessionId,
        workspaceKey,
        source
      })
      return { cherryId: directoryId, created: false }
    }

    if (isRootUserCandidate) {
      const forkSignal = isForkMirrorSignal({
        sessionKind: info.sessionKind,
        forkParentSessionId: info.forkParentSessionId,
        title: incomingTitle
      })
      if (workspaceKey) {
        try {
          const includingDeleted = await findRootSessionByKernelIdIncludingDeleted(workspaceKey, kernelSessionId)
          if (includingDeleted?.deleted) {
            logger.info('registerKernelMirrorSession: root kernel session previously tombstoned; never resurrect', {
              kernelSessionId,
              workspaceKey,
              tombstoneId: includingDeleted.row.id,
              forkSignal
            })
            return { cherryId: includingDeleted.row.id, created: false }
          }
          if (includingDeleted && !includingDeleted.deleted) {
            // race: live row appeared after findLiveRootSessionByKernelId；只复用不插本地 mirror
            logger.info('registerKernelMirrorSession: live root row observed on including-deleted recheck; reused', {
              kernelSessionId,
              workspaceKey,
              directoryId: includingDeleted.row.id
            })
            return { cherryId: includingDeleted.row.id, created: false }
          }
        } catch {
          // 目录查询失败按无 tombstone 处理，继续显式 fork/跳过决策
        }
      }
      if (!forkSignal) {
        // 2026-12-22 root 根治：非显式 fork 的 root kernel session（reconcile/gap heal 旧
        // untitled kernel、raw/test/内部会话）一律不造本地 mirror / 不写目录 / 不 sync。
        logger.debug('registerKernelMirrorSession: non-fork root kernel session skipped (no ghost mirror)', {
          kernelSessionId,
          workspaceKey,
          title: incomingTitle
        })
        return { cherryId: id, created: false }
      }
    }

    // 二次守卫：异步准备期间探针 id 可能刚被登记（create 响应先于事件完成登记）——仍不落库。
    if (isEurekaProbeSessionId(kernelSessionId)) {
      logger.info('registerKernelMirrorSession: eureka engage probe session skipped before insert', {
        kernelSessionId
      })
      return null
    }

    try {
      await database.insert(sessionsTable).values({
        id,
        agent_type: agentType ?? 'eureka',
        agent_id: agentId,
        name,
        model: '',
        agent_session_id: kernelSessionId,
        parent_session_id: parent?.id ?? null,
        accessible_paths: accessiblePaths,
        // 2026-12-10：出生镜像行必须落 workspace_key（左侧 useSessions 以 workspaceKey
        // 过滤；null 行会被排除，导致 fork 子会话已入库但列表不显示）。与 UI createSession
        // 同源派生（workspaceKeyFromPaths）。父行存在时继承其 accessible_paths。
        workspace_key: workspaceKey,
        source,
        configuration: JSON.stringify(configuration),
        sort_order: 0,
        created_at: now,
        updated_at: now
      })
      // 三次守卫（提交后）：极窄窗口内 marker 在 insert 在途时被登记——立即回删刚插入行。
      if (isEurekaProbeSessionId(kernelSessionId)) {
        try {
          await database.delete(sessionsTable).where(eq(sessionsTable.id, id))
        } catch (error) {
          logger.warn('registerKernelMirrorSession: probe post-insert cleanup failed', {
            kernelSessionId,
            cherryId: id,
            cleanup_failed: true,
            error: error instanceof Error ? error.message : String(error)
          })
        }
        logger.info('registerKernelMirrorSession: eureka engage probe session removed after insert', {
          kernelSessionId,
          cherryId: id
        })
        return null
      }
      if (workspaceKey) {
        try {
          // 2026-12-10 修复（#1）：出生镜像行仅根会话入 root 目录；治理/委派子会话（带父锚或非 user 来源）
          // 绝不进根侧栏——修前只判 workspaceKey，父锚未解析的子会话（source 兜底 'user'、parent=null）
          // 被误当根写入，且父锚后续自愈只改 agents.db 不回撤目录 → root_sessions 累积污染。
          //
          // 2026-12-16 修正（现场：fork child 是 root kernel-mirror 却缺失目录 → 左侧 useSessions 不显示）：
          // 旧 WP-A 说法「核镜像出生行不直接写根目录（真实 UI 行由 createSession / bind 后
          // syncRootSessionToDirectory 投影；避免镜像兜底根污染当前会话仓视图）」已被推翻——
          // fork 子会话本身就是 root kernel-mirror（parent=null、source=user、无父锚），必须进目录。
          // 判定与 rootKernelMirrorSql 对齐：非 mirror 真实根 **或** root kernel-mirror
          //（mirror===true 且 kind 缺省/'kernel-mirror' 且无 parentKernelId/parentCherryId）；
          // 仍保留 source==='user' && parent===null，明确排除治理/委派子镜像（parentKernelId/
          // parentCherryId 非空，或 kind 为 governance-child/delegation-child）。
          const mirror = configuration.mirror === true
          const kind = configuration.kind
          const isRootKernelMirror =
            mirror &&
            (kind === undefined || kind === '' || kind === 'kernel-mirror') &&
            !configuration.parentKernelId &&
            !configuration.parentCherryId
          const nonMirrorRealRoot = !mirror
          const isRootBirth =
            source === 'user' &&
            parent === null &&
            !configuration.parentKernelId &&
            !configuration.parentCherryId &&
            (nonMirrorRealRoot || isRootKernelMirror)
          if (isRootBirth) {
            const inserted = await database
              .select()
              .from(sessionsTable)
              .where(eq(sessionsTable.id, id))
              .limit(1)
            const rootRow = inserted[0] ? this.rootRowFromSession(inserted[0]) : null
            if (rootRow) {
              // 2026-12-18：复用共享目录 live 行 id 时保留目录已改名的新 name（不被本地镜像 title 覆盖）。
              const namedRow = await this.preserveDirectoryDisplayName(rootRow, workspaceKey, id)
              await upsertRootSession(workspaceKey, namedRow)
            }
          }
        } catch (error) {
          // 目录 upsert 失败不反噬登记本体；下次 backfill/启动可自愈。
          logger.warn('registerKernelMirrorSession: workspace directory upsert failed (non-fatal)', {
            cherryId: id,
            kernelSessionId,
            error: error instanceof Error ? error.message : String(error)
          })
        }
      }
    } catch (error) {
      // P0-2 并发竞态兜底（data_0005 UNIQUE 已在库）：并发双插撞唯一冲突 →
      // 重查返回既有 cherryId。非唯一冲突错误原样上抛（不吞错、不 fail-open）。
      if (!isUniqueConstraintError(error)) throw error
      const raced = await database
        .select({ id: sessionsTable.id })
        .from(sessionsTable)
        .where(eq(sessionsTable.agent_session_id, kernelSessionId))
        .limit(1)
      const racedId = raced[0]?.id
      if (racedId) {
        logger.warn('registerKernelMirrorSession: unique race detected, returning existing session', {
          cherryId: racedId,
          kernelSessionId
        })
        return { cherryId: racedId, created: false }
      }
      throw error
    }

    // 孤儿锚点自愈（反向）：本行若是某些先到镜像子行留存的 parentKernelId 本体
    // （冷启动差集回填乱序 / 事件乱序），登记落地即愈合其 parent 锚点。
    // E19 修复②-2（T9-J.3，防御性——J.1 DB 双通道反查自指 = 0，无存量实例）：
    // WHERE 双排除封死自指——① ne(id, 本行)：核若发 parentID==自身 id 的
    // session.created，本行 configuration.parentKernelId==自身核 id 会命中旧谓词，
    // 把刚插入的本行写成自己的父；② 行级核自指排除（parentKernelId <> 行自身
    // agent_session_id）双保险。合法孤儿（parentKernelId 指向别行）不受影响。
    // FIX（2026-11-18）：孤儿锚点自愈同时覆盖 Cherry 父锚（configuration.parentCherryId）。
    // - parentKernelId 分支保留双保险自指排除；
    // - parentCherryId 分支按 Cherry 行 id 命中（父行本体），ne(id) 已排除自指。
    await database
      .update(sessionsTable)
      .set({ parent_session_id: id, updated_at: now })
      .where(
        and(
          isNull(sessionsTable.parent_session_id),
          ne(sessionsTable.id, id),
          or(
            and(
              sql`json_extract(${sessionsTable.configuration}, '$.parentKernelId') = ${kernelSessionId}`,
              sql`json_extract(${sessionsTable.configuration}, '$.parentKernelId') <> ${sessionsTable.agent_session_id}`
            ),
            sql`json_extract(${sessionsTable.configuration}, '$.parentCherryId') = ${id}`
          )
        )
      )

    // 2026-11-16 故障修复：核镜像行**不再写入** workspace 索引。
    // 索引的消费者是 listSessions 的跨实例用户会话合并；镜像/治理/委派子会话
    // 不进入主列表，写索引只会造成 10^5 行级膨胀（实测 95MB / 247k 行），
    // 远端合并展开时触发 `Maximum call stack size exceeded`（左侧列表 500）。
    // 索引写入权威保留在 createSession / updateSession（用户面会话）路径。

    logger.info('Kernel mirror session registered', {
      cherryId: id,
      kernelSessionId,
      source,
      parentCherryId: parent?.id ?? null
    })

    return { cherryId: id, created: true }
  }

  /**
   * 物理硬删目标解析（kernel-first 编排用）：
   * - 本地 sessions 行存在 → localExists=true + agent_session_id（可空=archived）；
   * - 本地行缺失（幂等复删）→ 回查目录墓碑行（含 deleted），取其保留的 agent_session_id；
   * - 都无 → localExists=false + null（上游按已删幂等处理或 404）。
   */
  async resolveSessionDeleteTarget(
    agentId: string,
    id: string
  ): Promise<{ localExists: boolean; agentSessionId: string | null; workspaceKey: string | null }> {
    const database = await this.getDatabase()
    const local = await database
      .select({
        id: sessionsTable.id,
        agent_session_id: sessionsTable.agent_session_id,
        workspace_key: sessionsTable.workspace_key
      })
      .from(sessionsTable)
      .where(and(eq(sessionsTable.id, id), eq(sessionsTable.agent_id, agentId)))
      .limit(1)
    if (local[0]) {
      const raw = local[0].agent_session_id
      const agentSessionId = typeof raw === 'string' && raw.trim() !== '' ? raw.trim() : null
      return { localExists: true, agentSessionId, workspaceKey: local[0].workspace_key ?? null }
    }

    let workspaceKey: string | null = null
    try {
      workspaceKey = await this.resolveAgentWorkspaceKey(agentId)
    } catch {
      workspaceKey = null
    }
    if (workspaceKey) {
      const row = await getRootSessionByIdIncludingDeleted(workspaceKey, id)
      if (row) {
        const raw = row.agent_session_id
        const agentSessionId = typeof raw === 'string' && raw.trim() !== '' ? raw.trim() : null
        return { localExists: false, agentSessionId, workspaceKey }
      }
    }
    return { localExists: false, agentSessionId: null, workspaceKey }
  }

  async deleteSession(agentId: string, id: string): Promise<boolean> {
    const { deleted } = await this.deleteSessionWithDetails(agentId, id)
    return deleted
  }

  /**
   * 2026-12-15：清理已标记 engage 探针会话可能抢跑登记的本地 mirror 行。
   * 安全边界：仅接受已标记探针 kernel id，且仅删除 configuration.mirror===true 的行；
   * 未标记 id / 非 mirror 行一律拒绝（不触碰真实用户会话）。
   */
  async cleanupProbeKernelMirrorSession(kernelSessionId: string): Promise<{ deleted: boolean }> {
    if (!kernelSessionId || !isEurekaProbeSessionId(kernelSessionId)) return { deleted: false }
    const database = await this.getDatabase()
    const rows = await database
      .select({
        id: sessionsTable.id,
        agent_id: sessionsTable.agent_id,
        configuration: sessionsTable.configuration
      })
      .from(sessionsTable)
      .where(eq(sessionsTable.agent_session_id, kernelSessionId))
      .limit(1)
    const row = rows[0]
    if (!row) return { deleted: false }
    if (!isMirrorConfiguration(row.configuration)) {
      logger.warn('cleanupProbeKernelMirrorSession refused non-mirror row', {
        kernelSessionId,
        cherryId: row.id
      })
      return { deleted: false }
    }
    const result = await this.deleteSessionWithDetails(row.agent_id, row.id)
    logger.info('Probe kernel mirror session cleaned', {
      kernelSessionId,
      cherryId: row.id,
      deleted: result.deleted
    })
    return { deleted: result.deleted }
  }

  /**
   * 物理硬删 + 返回级联明细（D4b）：`localIds` = 根 + 全部子孙 Cherry 会话 id，
   * `kernelIds` = 这些行登记的核会话 id（供备份清理按多 id 命中整份删除）。
   */
  async deleteSessionWithDetails(
    agentId: string,
    id: string
  ): Promise<{ deleted: boolean; localIds: string[]; kernelIds: string[] }> {
    const database = await this.getDatabase()

    // 根行门控（归属校验）：不属于该 agent ⇒ 不触碰任何数据（含子链）。
    const rootRows = await database
      .select({
        id: sessionsTable.id,
        agent_id: sessionsTable.agent_id,
        agent_type: sessionsTable.agent_type,
        workspace_key: sessionsTable.workspace_key,
        agent_session_id: sessionsTable.agent_session_id
      })
      .from(sessionsTable)
      .where(and(eq(sessionsTable.id, id), eq(sessionsTable.agent_id, agentId)))
      .limit(1)
    if (!rootRows[0]) {
      return { deleted: false, localIds: [], kernelIds: [] }
    }
    const root = rootRows[0]

    // 按 sessions.parent_session_id 递归收集子孙（同一事务内按 id 集合删），
    // 同时收集每行登记的核会话 id（供备份清理按多 id 命中）。
    const ids = new Set<string>([id])
    const kernelById = new Map<string, string>()
    const rawRootKernel = root.agent_session_id
    if (typeof rawRootKernel === 'string' && rawRootKernel.trim() !== '') {
      kernelById.set(id, rawRootKernel.trim())
    }
    let frontier: string[] = [id]
    const MAX_CASCADE_DEPTH = 100
    for (let depth = 0; depth < MAX_CASCADE_DEPTH && frontier.length > 0; depth++) {
      const childRows = await database
        .select({ id: sessionsTable.id, agent_session_id: sessionsTable.agent_session_id })
        .from(sessionsTable)
        .where(inArray(sessionsTable.parent_session_id, frontier))
      const list = Array.isArray(childRows) ? childRows : []
      const next: string[] = []
      for (const row of list) {
        const childId = row?.id
        if (typeof childId !== 'string' || childId === '' || ids.has(childId)) continue
        ids.add(childId)
        const rawChildKernel = row.agent_session_id
        if (typeof rawChildKernel === 'string' && rawChildKernel.trim() !== '') {
          kernelById.set(childId, rawChildKernel.trim())
        }
        next.push(childId)
      }
      frontier = next
    }
    const idList = [...ids]
    const kernelIds = idList
      .map((sid) => kernelById.get(sid))
      .filter((value): value is string => typeof value === 'string')

    const deleted = await database.transaction(async (tx) => {
      await tx
        .update(channelsTable)
        .set({ sessionId: null })
        .where(inArray(channelsTable.sessionId, idList))
      await tx
        .update(taskRunLogsTable)
        .set({ session_id: null })
        .where(inArray(taskRunLogsTable.session_id, idList))
      await tx.delete(sessionMessagesTable).where(inArray(sessionMessagesTable.session_id, idList))

      const result = await tx.delete(sessionsTable).where(inArray(sessionsTable.id, idList))

      if (result.rowsAffected > 0) {
        logger.info('Session deleted', { agentId, id, cascade: idList.length - 1 })
      }

      return result.rowsAffected > 0
    })

    // 目录墓碑：deleted=1 + name 擦除 + 保留 agent_session_id（幂等可复删）。
    if (deleted && root.workspace_key) {
      const agentSessionId = kernelById.get(id) ?? null
      await tombstoneRootSession(root.workspace_key, root.id, { eraseName: true, agentSessionId })
    }

    return {
      deleted,
      localIds: deleted ? idList : [],
      kernelIds: deleted ? kernelIds : []
    }
  }

  /**
   * 2026-12-17 二次修复：reorder 目标目录 workspace 解析。
   * 1) 显式 workspaceKey 非空 → workspaceKeyOf 归一；
   * 2) 否则按 orderedIds 顺序查本地 sessions 行，用 effectiveWorkspaceKeyOfRow（显式
   *    workspace_key 优先，NULL 时由 accessible_paths[0] 派生）取首个非空值（混合多仓时
   *    确定性取 orderedIds 顺序中首个非空）；
   * 3) 仍无 → 回退既有 resolveAgentWorkspaceKey(agentId)（agent 默认根）。
   */
  private async resolveReorderWorkspaceKey(
    agentId: string,
    orderedIds: string[],
    explicitWorkspaceKey?: string
  ): Promise<string | null> {
    const explicit =
      typeof explicitWorkspaceKey === 'string' && explicitWorkspaceKey.trim() !== ''
        ? workspaceKeyOf(explicitWorkspaceKey)
        : null
    const localKeys: string[] = []
    if (orderedIds.length > 0) {
      try {
        const database = await this.getDatabase()
        const rows = await database
          .select({
            id: sessionsTable.id,
            workspace_key: sessionsTable.workspace_key,
            accessible_paths: sessionsTable.accessible_paths
          })
          .from(sessionsTable)
          .where(inArray(sessionsTable.id, orderedIds))
        const rowById = new Map(
          rows.map((row) => [
            row.id,
            row as unknown as { id: string; workspace_key?: string | null; accessible_paths?: unknown }
          ])
        )
        for (const id of orderedIds) {
          const row = rowById.get(id)
          if (!row) continue
          const key = effectiveWorkspaceKeyOfRow(row)
          if (!key) continue
          const normalized = workspaceKeyOf(key)
          if (normalized && !localKeys.includes(normalized)) localKeys.push(normalized)
        }
      } catch (error) {
        logger.warn('Sessions reorder workspace derivation failed; falling back to agent default', {
          agentId,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
    if (explicit) {
      // 2026-12-17 复核次要校验：显式 workspaceKey 与本地 orderedIds 有效归属不一致时
      // warn 并回退派生解析（混合多仓只要包含显式仓仍信任显式；本地无有效归属时信任显式）。
      if (localKeys.length > 0 && !localKeys.includes(explicit)) {
        logger.warn('Sessions reorder explicit workspaceKey mismatches local session ownership; falling back to derived workspace', {
          agentId,
          explicitWorkspaceKey: explicit,
          derivedWorkspaceKey: localKeys[0]
        })
        return localKeys[0]
      }
      return explicit
    }
    if (localKeys.length > 0) return localKeys[0]
    return await this.resolveAgentWorkspaceKey(agentId)
  }

  async reorderSessions(agentId: string, orderedIds: string[], workspaceKey?: string): Promise<void> {
    const database = await this.getDatabase()
    await database.transaction(async (tx) => {
      for (let i = 0; i < orderedIds.length; i++) {
        await tx
          .update(sessionsTable)
          .set({ sort_order: i })
          .where(and(eq(sessionsTable.id, orderedIds[i]), eq(sessionsTable.agent_id, agentId)))
      }
    })

    // 2026-12-10 修复：会话列表默认源 = workspace 目录（listRootSessions），
    // 仅写本地 sessions.sort_order 不会被列表读取 → 活动重拉会闪回旧顺序。
    // 2026-12-17 二次修复：工程仓已改为会话级，目录目标必须对齐当前侧栏展示仓
    //（显式 workspaceKey → 本地会话 workspace_key/accessible_paths 派生 → agent 默认根），
    // 不再固定写 agent.accessible_paths[0] 的默认仓目录。
    try {
      const targetWorkspaceKey = await this.resolveReorderWorkspaceKey(agentId, orderedIds, workspaceKey)
      if (targetWorkspaceKey) {
        const persisted = await reorderRootSessions(targetWorkspaceKey, orderedIds)
        if (!persisted) {
          logger.warn('Sessions reorder not persisted to workspace directory (degraded)', {
            agentId,
            workspaceKey: targetWorkspaceKey,
            count: orderedIds.length
          })
        }
      }
    } catch (error) {
      logger.warn('Sessions reorder directory sync failed (degraded)', {
        agentId,
        error: error instanceof Error ? error.message : String(error)
      })
    }

    logger.info('Sessions reordered', { agentId, count: orderedIds.length })
  }

  async sessionExists(agentId: string, id: string): Promise<boolean> {
    const database = await this.getDatabase()
    const result = await database
      .select({ id: sessionsTable.id })
      .from(sessionsTable)
      .where(and(eq(sessionsTable.id, id), eq(sessionsTable.agent_id, agentId)))
      .limit(1)

    return result.length > 0
  }
}

export const sessionService = SessionService.getInstance()

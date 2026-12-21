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
import { and, asc, count, desc, eq, inArray, isNull, ne, or, type SQL, sql } from 'drizzle-orm'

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
  getRootSessionById,
  getRootSessionByIdIncludingDeleted,
  kernelMirrorCherryId,
  listAllLiveRootSessions,
  listKnownRootSessionIds,
  listRootSessions,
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
 * SQL 谓词（NULL 安全）：保留「非镜像行」+「根 kernel-mirror 行」，排除治理/委派子镜像。
 * `json_extract(...) IS NOT 1` 对 NULL（无 mirror 键）判真 → 真用户行保留。
 */
function keepUserOrRootMirrorSql(): SQL {
  return sql`(
    json_extract(${sessionsTable.configuration}, '$.mirror') IS NOT 1
    OR ${rootKernelMirrorSql()}
  )`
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

  /** 2026-12-17：每进程每 workspace 只做一次目录错仓行自愈（backfill 后触发）。 */
  private readonly directoryWrongWorkspaceHealedWorkspaces = new Set<string>()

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
    // 2026-12-12 会话二重投影修复：backfill（已有写路径）后就地做一次幂等重复收敛，
    // 清掉「本地镜像行已合并/删除但目录侧镜像行残留」的存量污染。失败只 warn。
    await this.repairWorkspaceDirectoryDuplicatesOnce(workspaceKey)
  }

  /**
   * 2026-12-12 会话二重投影修复：目录重复/陈旧指针幂等自愈（每进程每 workspace 一次）。
   *
   * 判定（活行，deleted=0）：
   * 1) 同 `agent_session_id` 重复组：**仅在组内存在「本地非镜像所有者」时收敛**——
   *    `owner = ksOwner.get(ks)`，要求 `owner && !owner.isMirror && ids.has(owner.id)`；
   *    否则**整组不动**（无 owner / owner 是本地镜像 / owner 不在组内 → 跳过）。
   *    keeper = 该本地非镜像行；loser **只 tombstone 本地镜像行**
   *    （`localIds.has(id)` 且该行 mirror=true），远端 loser 交给 orphan 规则，不在此步处理。
   * 2) orphan 目录行（id 不在本地）且其 ks 归属本地**非镜像**行（id 不同）→ tombstone（陈旧指针）；
   *    无本地 owner / owner 是镜像 / ks 为空 → 不处理（保守）。
   *
   * **跨实例安全（§4.15）**：workspace 目录是全机并行的共享面；无「本地非镜像所有者」时，
   * 重复组的其它行可能是另一实例的真实 UI 行——本实例绝不收敛，避免多实例互相 tombstone 拉锯。
   *
   * 保护 fork / 历史 kernel-only 根镜像（本地有镜像行、无 UI 行）：无本地非镜像 owner → 不收敛；
   * 其目录行也不会被 orphan 规则命中（owner 是镜像 → 不删）。
   */
  private async repairWorkspaceDirectoryDuplicatesOnce(workspaceKey: string): Promise<void> {
    if (this.directoryRepairedWorkspaces.has(workspaceKey)) return
    this.directoryRepairedWorkspaces.add(workspaceKey)
    try {
      const rows = await listAllLiveRootSessions(workspaceKey)
      if (rows.length === 0) {
        // 2026-12-17 N2：目录暂不可用返回 [] 与真为空不可区分 → 移除 once 标记允许后续重试。
        this.directoryRepairedWorkspaces.delete(workspaceKey)
        return
      }

      const database = await this.getDatabase()
      const localRows = await database
        .select({
          id: sessionsTable.id,
          agent_session_id: sessionsTable.agent_session_id,
          configuration: sessionsTable.configuration
        })
        .from(sessionsTable)
        .where(sql`1 = 1`)
      const localIds = new Set<string>()
      const idIsMirror = new Map<string, boolean>()
      const ksOwner = new Map<string, { id: string; isMirror: boolean }>()
      for (const row of localRows) {
        localIds.add(row.id)
        const isMirror = isMirrorConfiguration(row.configuration)
        idIsMirror.set(row.id, isMirror)
        const ks = typeof row.agent_session_id === 'string' ? row.agent_session_id.trim() : ''
        if (!ks) continue
        const current = ksOwner.get(ks)
        // prefer 非镜像（镜像行可并入 UI 行，归属应以 UI 行为准）。
        if (!current || (current.isMirror && !isMirror)) ksOwner.set(ks, { id: row.id, isMirror })
      }

      const tombstones = new Set<string>()
      // 1) 同 ks 重复组：仅在「本地非镜像所有者」存在且在本组内时收敛
      const byKernel = new Map<string, RootSessionRow[]>()
      for (const row of rows) {
        const ks = typeof row.agent_session_id === 'string' ? row.agent_session_id.trim() : ''
        if (!ks) continue
        const group = byKernel.get(ks) ?? []
        group.push(row)
        byKernel.set(ks, group)
      }
      let dupGroups = 0
      let convergedGroups = 0
      for (const [ks, group] of byKernel) {
        if (group.length < 2) continue
        dupGroups++
        const ids = new Set(group.map((row) => row.id))
        const owner = ksOwner.get(ks)
        // 跨实例安全：无本地非镜像所有者（含 owner 是镜像 / 不在组内）→ 整组不动
        if (!owner || owner.isMirror || !ids.has(owner.id)) continue
        convergedGroups++
        const keeper = owner.id
        for (const row of group) {
          if (row.id === keeper) continue
          // loser 仅处理本地镜像行；远端 loser 交给 orphan 规则（避免误删他实例 UI 行）
          if (localIds.has(row.id) && idIsMirror.get(row.id) === true) tombstones.add(row.id)
        }
      }

      // 2) orphan 陈旧指针（ks 归属本地非镜像行，但目录 id 不是该行）
      let keptRemote = 0
      for (const row of rows) {
        if (localIds.has(row.id)) continue
        const ks = typeof row.agent_session_id === 'string' ? row.agent_session_id.trim() : ''
        if (!ks) continue
        const owner = ksOwner.get(ks)
        if (!owner) {
          keptRemote++
          continue
        }
        if (!owner.isMirror && owner.id !== row.id) tombstones.add(row.id)
      }

      let tombstoned = 0
      if (tombstones.size > 0) {
        const ok = await tombstoneRootSessions(workspaceKey, [...tombstones])
        tombstoned = ok ? tombstones.size : 0
        if (!ok) this.directoryRepairedWorkspaces.delete(workspaceKey)
      }
      logger.info('workspace directory duplicate repair', {
        workspaceKey,
        scanned: rows.length,
        dupGroups,
        convergedGroups,
        tombstoned,
        keptRemote
      })
    } catch (error) {
      // 2026-12-17 #7：失败移除标记允许后续重试。
      this.directoryRepairedWorkspaces.delete(workspaceKey)
      logger.warn('workspace directory duplicate repair failed (non-fatal)', {
        workspaceKey,
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }

  /**
   * 2026-12-17 目录错仓行自愈（每进程每 workspace 一次，幂等、bounded、失败只 warn）：
   * 扫描目录 live 行，对「本地 agents.db 有对应行且其有效 workspace_key（显式非空，或由
   * accessible_paths 派生）≠ 当前 workspaceKey」的目录行 tombstone；无本地行（远端/其它
   * 实例行）不误删；本地行有效 key 为 null（未归属）保守不删。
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

      const database = await this.getDatabase()
      const localById = new Map<string, { workspace_key: string | null; accessible_paths: string | null }>()
      const batchSize = 500
      for (let index = 0; index < rows.length; index += batchSize) {
        const ids = rows.slice(index, index + batchSize).map((row) => row.id)
        if (ids.length === 0) continue
        const localRows = await database
          .select({
            id: sessionsTable.id,
            workspace_key: sessionsTable.workspace_key,
            accessible_paths: sessionsTable.accessible_paths
          })
          .from(sessionsTable)
          .where(inArray(sessionsTable.id, ids))
        for (const local of localRows) {
          localById.set(local.id, {
            workspace_key: local.workspace_key ?? null,
            accessible_paths: local.accessible_paths ?? null
          })
        }
      }

      const stale: string[] = []
      for (const row of rows) {
        const local = localById.get(row.id)
        if (!local) continue // 远端/其它实例行：无本地依据，不误删
        const effectiveKey = effectiveWorkspaceKeyOfRow(local)
        if (effectiveKey !== null && effectiveKey !== workspaceKey) stale.push(row.id)
      }

      if (stale.length === 0) return
      const ok = await tombstoneRootSessions(workspaceKey, stale)
      if (!ok) this.directoryWrongWorkspaceHealedWorkspaces.delete(workspaceKey)
      logger.info('workspace directory wrong-workspace rows healed', {
        workspaceKey,
        scanned: rows.length,
        tombstoned: ok ? stale.length : 0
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
      // 2026-12-17：清掉存量错仓目录行（本地有据可查且有效归属 ≠ 当前仓）后再分页。
      await this.healWrongWorkspaceDirectoryRowsOnce(workspaceKey)
      // 人类验收（2026-11-16 追加）：默认 workspace 视图 = **workspace 级根会话列表**。
      // 目录查询不按 agentId 过滤（total = 该 workspace 全部根数）；agentId 只用于
      // 本地页内 hydration / tools 上下文，不作为目录 WHERE。
      const { rows, total } = await listRootSessions(workspaceKey, {
        limit: options.limit,
        offset: options.offset
      })

      const ids = rows.map((row) => row.id)
      const localById = new Map<string, GetAgentSessionResponse>()
      if (ids.length > 0) {
        const database = await this.getDatabase()
        const localRows = await database.select().from(sessionsTable).where(inArray(sessionsTable.id, ids))
        for (const row of localRows) {
          localById.set(row.id, this.deserializeJsonFields(row) as GetAgentSessionResponse)
        }
      }

      const sessions = rows.map((row) => {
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
        rows: rows.length,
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

  async getSession(agentId: string, id: string): Promise<GetAgentSessionResponse | null> {
    const database = await this.getDatabase()
    // 1) 本地按 id 命中（不带 agent 过滤：workspace 级列表包含其他/旧 agent 根）。
    const local = await database.select().from(sessionsTable).where(eq(sessionsTable.id, id)).limit(1)
    if (local[0]) {
      const localRow = local[0]
      const localKernel =
        typeof localRow.agent_session_id === 'string' ? localRow.agent_session_id.trim() : ''
      if (localKernel !== '') {
        return this.enrichSessionResponse(localRow, agentId)
      }

      // 本地无 kernel id：必须核对目录——历史 archived 根即便本地有行也不得返回
      // （否则 UI 会进入历史加载失败路径）。目录有 kernel id 则落库修复后返回。
      try {
        const workspaceKey = await this.resolveAgentWorkspaceKey(agentId)
        const directoryRow = workspaceKey ? await getRootSessionById(workspaceKey, id) : null
        const directoryKernel =
          typeof directoryRow?.agent_session_id === 'string' ? directoryRow.agent_session_id.trim() : ''
        if (directoryKernel !== '') {
          await database
            .update(sessionsTable)
            .set({ agent_session_id: directoryKernel, updated_at: new Date().toISOString() })
            .where(eq(sessionsTable.id, id))
          const refreshed = await database.select().from(sessionsTable).where(eq(sessionsTable.id, id)).limit(1)
          return this.enrichSessionResponse(refreshed[0] ?? localRow, agentId)
        }
        if (directoryRow && directoryRow.content_state !== 'available') {
          // 目录行显式 archived（或无可用标记）且无 kernel id → 不可打开。
          logger.info('getSession: local row archived (no kernel id in local or directory)', {
            agentId,
            id,
            workspaceKey,
            contentState: directoryRow.content_state ?? null
          })
          return null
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
      const workspaceKey = await this.resolveAgentWorkspaceKey(agentId)
      if (!workspaceKey) return null
      const directoryRow = await getRootSessionById(workspaceKey, id)
      if (!directoryRow) return null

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
    const byId = await database
      .select({ id: sessionsTable.id })
      .from(sessionsTable)
      .where(eq(sessionsTable.id, row.id))
      .limit(1)
    if (byId[0]) return byId[0].id

    const byKernel = await database
      .select({ id: sessionsTable.id })
      .from(sessionsTable)
      .where(eq(sessionsTable.agent_session_id, kernelId))
      .limit(1)
    if (byKernel[0]) {
      // 该 kernel 映射已由其他本地行持有（如镜像行/另一 cherry id）：直接复用，内容可读。
      logger.info('directory shadow: kernel id already localized; reusing local row', {
        directoryId: row.id,
        kernelId,
        localId: byKernel[0].id
      })
      return byKernel[0].id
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
        source: sessionsTable.source
      })
      .from(sessionsTable)
    return result.map((row) => {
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
        parent_session_id: string | null
        source: string | null
        configuration: string | null
      }
      // FIX（2026-11-18，20261118_模块0_治理child父锚随核session持久化.md）：
      // 幂等命中缺锚镜像行补锚——优先按 **Cherry 父 id**（issues parentCherrySessionId，
      // 核 metadata.parentCherryId 读面），回退 parentKernelSessionId；父行暂缺时保留
      // configuration.parentCherryId 供后续自愈（不伪造 kernel parent）。
      const anchorKernelId = info.parentKernelSessionId
      const anchorCherryId = info.parentCherrySessionId
      if ((anchorCherryId || anchorKernelId) && existingRow.parent_session_id === null) {
        let isMirror = false
        let existingConfiguration: Record<string, unknown> = {}
        try {
          existingConfiguration = JSON.parse(existingRow.configuration ?? '{}') as Record<string, unknown>
          isMirror = existingConfiguration.mirror === true
        } catch {
          isMirror = false
          existingConfiguration = {}
        }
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
    const name = govName ?? info.title ?? info.agent ?? kernelSessionId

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
    if (workspaceKey) {
      const liveDirectoryRow = await findLiveRootSessionByKernelId(workspaceKey, kernelSessionId)
      if (liveDirectoryRow?.id) id = liveDirectoryRow.id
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

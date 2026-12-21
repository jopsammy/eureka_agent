import { loggerService } from '@logger'
import { getProjectRoot } from '@main/apiServer/portSpectrum'
import { modelsService } from '@main/apiServer/services/models'
import type {
  AgentEntity,
  CreateAgentRequest,
  CreateAgentResponse,
  GetAgentResponse,
  ListOptions,
  UpdateAgentRequest,
  UpdateAgentResponse
} from '@types'
import { AgentBaseSchema } from '@types'
import { and, asc, count, desc, eq, isNull, min, sql } from 'drizzle-orm'

import { BaseService, SUPPORTED_AGENT_TYPES as REGISTERED_AGENT_TYPES } from '../BaseService'
import {
  type AgentRow,
  agentSkillsTable,
  agentsTable,
  channelsTable,
  channelTaskSubscriptionsTable,
  type InsertAgentRow,
  scheduledTasksTable,
  sessionMessagesTable,
  sessionsTable,
  taskRunLogsTable
} from '../database/schema'
import type { AgentModelField } from '../errors'
import { CHERRY_CLAW_AGENT_ID, isBuiltinAgentId } from './builtin/BuiltinAgentIds'
import { seedWorkspaceTemplates } from './cherryclaw/seedWorkspace'

const logger = loggerService.withContext('AgentService')

// U1（2026-11-21，变更档 20261121_模块0_dev实例seed与历史加载.md §2.2）：eureka 行
// 空绑定的后台回填——有界重试阶梯（模块级单一 timer + active 标志防重入）。
const EUREKA_BACKFILL_DELAYS_MS = [3000, 6000, 12000, 24000]
let eurekaBackfillTimer: NodeJS.Timeout | null = null
let eurekaBackfillActive = false

type AgentDatabase = Awaited<ReturnType<BaseService['getDatabase']>>
type AgentTransaction = Parameters<Parameters<AgentDatabase['transaction']>[0]>[0]

export type BuiltinAgentInitResult =
  | { agentId: string; skippedReason?: undefined }
  | { agentId: null; skippedReason: 'deleted' | 'no_model' | 'error' }

export class AgentService extends BaseService {
  static readonly DEFAULT_AGENT_ID = CHERRY_CLAW_AGENT_ID

  /**
   * Agent types that can be created through the public agent API.
   * 'eureka' is registered here and routes to EurekaAgentService at stream time
   * (see SessionMessageService.SERVICE_REGISTRY). createAgent persists `req.type`
   * as-is, so new types only need to be added to the shared allow-list.
   */
  static readonly SUPPORTED_AGENT_TYPES: readonly string[] = REGISTERED_AGENT_TYPES

  private static instance: AgentService | null = null
  private readonly modelFields: AgentModelField[] = ['model', 'plan_model', 'small_model']

  static getInstance(): AgentService {
    if (!AgentService.instance) {
      AgentService.instance = new AgentService()
    }
    return AgentService.instance
  }

  // Agent Methods
  async createAgent(req: CreateAgentRequest): Promise<CreateAgentResponse> {
    const id = `agent_${Date.now()}_${Math.random().toString(36).substring(2, 11)}`
    const now = new Date().toISOString()

    req.accessible_paths = this.resolveAccessiblePaths(req.accessible_paths, id)

    await this.validateAgentModels(req.type, {
      model: req.model,
      plan_model: req.plan_model,
      small_model: req.small_model
    })

    const serializedReq = this.serializeJsonFields(req)

    const insertData: InsertAgentRow = {
      id,
      type: req.type,
      name: req.name || 'New Agent',
      description: req.description,
      instructions: req.instructions || 'You are a helpful assistant.',
      model: req.model,
      plan_model: req.plan_model,
      small_model: req.small_model,
      configuration: serializedReq.configuration,
      accessible_paths: serializedReq.accessible_paths,
      sort_order: 0,
      created_at: now,
      updated_at: now
    }

    const database = await this.getDatabase()
    const minSortResult = await database
      .select({ min: min(agentsTable.sort_order) })
      .from(agentsTable)
      .where(isNull(agentsTable.deleted_at))
    const newSortOrder = (minSortResult[0]?.min ?? 0) - 1
    insertData.sort_order = newSortOrder
    await database.insert(agentsTable).values(insertData)
    const result = await database.select().from(agentsTable).where(eq(agentsTable.id, id)).limit(1)
    if (!result[0]) {
      throw new Error('Failed to create agent')
    }

    const agent = this.deserializeJsonFields(result[0]) as AgentEntity

    // Seed workspace templates for soul mode agents
    if ((req.configuration as Record<string, unknown> | undefined)?.soul_enabled === true) {
      const workspace = agent.accessible_paths?.[0]
      if (workspace) {
        await seedWorkspaceTemplates(workspace)
      }
    }

    return agent
  }

  private async findAgentRow(id: string, options: { includeDeleted?: boolean } = {}): Promise<AgentRow | undefined> {
    const database = await this.getDatabase()
    const whereClause = options.includeDeleted
      ? eq(agentsTable.id, id)
      : and(eq(agentsTable.id, id), isNull(agentsTable.deleted_at))

    const result = await database.select().from(agentsTable).where(whereClause).limit(1)

    return result[0]
  }

  async getAgent(id: string): Promise<GetAgentResponse | null> {
    const row = await this.findAgentRow(id)
    if (!row) {
      return null
    }

    const agent = this.deserializeJsonFields(row) as GetAgentResponse
    const { tools, legacyIdMap } = await this.listMcpTools(agent.type, agent.mcps)
    agent.tools = tools
    agent.allowed_tools = this.normalizeAllowedTools(agent.allowed_tools, agent.tools, legacyIdMap)

    return agent
  }

  async listAgents(options: ListOptions = {}): Promise<{ agents: AgentEntity[]; total: number }> {
    // Build query with pagination
    const database = await this.getDatabase()
    const visibleAgents = isNull(agentsTable.deleted_at)
    const totalResult = await database.select({ count: count() }).from(agentsTable).where(visibleAgents)

    const sortBy = options.sortBy || 'sort_order'
    const orderBy = options.orderBy || (sortBy === 'sort_order' ? 'asc' : 'desc')

    const sortField = agentsTable[sortBy]
    const orderFn = orderBy === 'asc' ? asc : desc

    // Use created_at DESC as secondary sort for tie-breaking (e.g., after migration when all sort_order = 0)
    const baseQuery =
      sortBy === 'sort_order'
        ? database
            .select()
            .from(agentsTable)
            .where(visibleAgents)
            .orderBy(orderFn(sortField), desc(agentsTable.created_at))
        : database.select().from(agentsTable).where(visibleAgents).orderBy(orderFn(sortField))

    const result =
      options.limit !== undefined
        ? options.offset !== undefined
          ? await baseQuery.limit(options.limit).offset(options.offset)
          : await baseQuery.limit(options.limit)
        : await baseQuery

    const agents = result.map((row) => this.deserializeJsonFields(row)) as GetAgentResponse[]

    await Promise.all(
      agents.map(async (agent) => {
        const { tools, legacyIdMap } = await this.listMcpTools(agent.type, agent.mcps)
        agent.tools = tools
        agent.allowed_tools = this.normalizeAllowedTools(agent.allowed_tools, agent.tools, legacyIdMap)
      })
    )

    return { agents, total: totalResult[0].count }
  }

  /**
   * Initialize a built-in agent from its bundled agent.json template.
   * Called once at app startup. Safe to call multiple times — skips if the agent already exists.
   * Returns the agent ID if created or already present, or null if no compatible model is available yet.
   *
   * @param opts.id - Fixed agent ID
   * @param opts.builtinRole - Role key used by BuiltinAgentProvisioner (e.g. 'assistant')
   * @param opts.provisionWorkspace - Callback to provision the workspace and return agent config
   */
  async initBuiltinAgent(opts: {
    id: string
    builtinRole: string
    provisionWorkspace: (
      workspacePath: string,
      builtinRole: string
    ) => Promise<
      | { name?: string; description?: string; instructions?: string; configuration?: Record<string, unknown> }
      | undefined
    >
  }): Promise<BuiltinAgentInitResult> {
    const { id, builtinRole, provisionWorkspace } = opts
    try {
      const database = await this.getDatabase()
      const existing = await this.findAgentRow(id, { includeDeleted: true })

      if (existing?.deleted_at) {
        logger.info(`Built-in ${builtinRole} agent was deleted by user — skipping recreation`, { id })
        return { agentId: null, skippedReason: 'deleted' }
      }

      if (existing) {
        // Sync localized description/instructions on every startup (language may have changed)
        const resolvedPaths = this.resolveAccessiblePaths([], id)
        const workspace = resolvedPaths[0]
        const agentConfig = workspace ? await provisionWorkspace(workspace, builtinRole) : undefined
        if (agentConfig && (agentConfig.description || agentConfig.instructions)) {
          const updateData: UpdateAgentRequest = {}
          if (agentConfig.description) updateData.description = agentConfig.description
          if (agentConfig.instructions) updateData.instructions = agentConfig.instructions
          await this.updateAgent(id, updateData)
        }
        return { agentId: id }
      }

      const modelsRes = await modelsService.getModels({ providerType: 'anthropic', limit: 1 })
      const firstModel = modelsRes.data?.[0]
      if (!firstModel) {
        logger.info(`No Anthropic-compatible models available yet — skipping ${builtinRole} creation`)
        return { agentId: null, skippedReason: 'no_model' }
      }

      // Resolve workspace path first so provisioner can copy template files
      const resolvedPaths = this.resolveAccessiblePaths([], id)
      const workspace = resolvedPaths[0]

      // Provision workspace and read agent.json config
      const agentConfig = workspace ? await provisionWorkspace(workspace, builtinRole) : undefined

      const now = new Date().toISOString()
      const configuration: CreateAgentRequest['configuration'] = {
        permission_mode: 'default',
        max_turns: 100,
        env_vars: {},
        ...agentConfig?.configuration
      }

      const req: CreateAgentRequest = {
        type: 'code-agent',
        name: agentConfig?.name || builtinRole,
        description: agentConfig?.description || `Built-in ${builtinRole} agent`,
        instructions: agentConfig?.instructions || 'You are a helpful assistant.',
        model: firstModel.id,
        accessible_paths: resolvedPaths,
        configuration
      }

      await this.validateAgentModels(req.type, { model: req.model })
      const serialized = this.serializeJsonFields(req)

      const insertData: InsertAgentRow = {
        id,
        type: req.type,
        name: req.name || builtinRole,
        description: req.description,
        instructions: req.instructions || 'You are a helpful assistant.',
        model: req.model,
        configuration: serialized.configuration,
        accessible_paths: serialized.accessible_paths,
        sort_order: 0,
        created_at: now,
        updated_at: now
      }

      const minSortResult = await database
        .select({ min: min(agentsTable.sort_order) })
        .from(agentsTable)
        .where(isNull(agentsTable.deleted_at))
      const newSortOrder = (minSortResult[0]?.min ?? 0) - 1
      insertData.sort_order = newSortOrder
      await database.insert(agentsTable).values(insertData)

      logger.info(`Created built-in ${builtinRole} agent`, { id })
      return { agentId: id }
    } catch (error) {
      logger.error(`Failed to init built-in ${builtinRole} agent`, error as Error)
      return { agentId: null, skippedReason: 'no_model' }
    }
  }

  /**
   * Initialize the built-in CherryClaw agent with a fixed ID.
   * Called once at app startup. Safe to call multiple times — skips if the agent already exists.
   * Returns the agent ID if created or already present, or null if no compatible model is available yet.
   */
  async initDefaultCherryClawAgent(): Promise<BuiltinAgentInitResult> {
    const id = AgentService.DEFAULT_AGENT_ID
    try {
      const database = await this.getDatabase()
      const existing = await this.findAgentRow(id, { includeDeleted: true })

      if (existing?.deleted_at) {
        logger.info('Default CherryClaw agent was deleted by user — skipping recreation', { id })
        return { agentId: null, skippedReason: 'deleted' }
      }

      if (existing) {
        return { agentId: id }
      }

      const modelsRes = await modelsService.getModels({ providerType: 'anthropic', limit: 1 })
      const firstModel = modelsRes.data?.[0]
      if (!firstModel) {
        logger.info('No Anthropic-compatible models available yet — skipping default CherryClaw creation')
        return { agentId: null, skippedReason: 'no_model' }
      }

      const now = new Date().toISOString()
      const configuration: CreateAgentRequest['configuration'] = {
        avatar: '🦞',
        permission_mode: 'bypassPermissions',
        max_turns: 100,
        soul_enabled: true,
        scheduler_enabled: true,
        scheduler_type: 'interval',
        heartbeat_enabled: true,
        heartbeat_interval: 30,
        env_vars: {}
      }

      const req: CreateAgentRequest = {
        type: 'code-agent',
        name: 'Cherry Claw',
        description: 'Default autonomous CherryClaw agent',
        model: firstModel.id,
        accessible_paths: [],
        configuration
      }

      const resolvedPaths = this.resolveAccessiblePaths(req.accessible_paths, id)
      await this.validateAgentModels(req.type, { model: req.model })

      const serialized = this.serializeJsonFields({ ...req, accessible_paths: resolvedPaths })

      const insertData: InsertAgentRow = {
        id,
        type: req.type,
        name: req.name || 'CherryClaw',
        description: req.description,
        instructions: 'You are a helpful assistant.',
        model: req.model,
        configuration: serialized.configuration,
        accessible_paths: serialized.accessible_paths,
        sort_order: 0,
        created_at: now,
        updated_at: now
      }

      const minSortResult = await database
        .select({ min: min(agentsTable.sort_order) })
        .from(agentsTable)
        .where(isNull(agentsTable.deleted_at))
      const newSortOrder = (minSortResult[0]?.min ?? 0) - 1
      insertData.sort_order = newSortOrder
      await database.insert(agentsTable).values(insertData)

      // Seed workspace templates for soul mode
      const workspace = resolvedPaths?.[0]
      if (workspace) {
        await seedWorkspaceTemplates(workspace)
      }

      logger.info('Created default CherryClaw agent', { id })
      return { agentId: id }
    } catch (error) {
      logger.error('Failed to init default CherryClaw agent', error as Error)
      return { agentId: null, skippedReason: 'no_model' }
    }
  }

  /**
   * F21 Wave3 F3（2026-10-07，变更档 20261007_模块0_核口漂移与实例agent缺失修复.md）：
   * 首启幂等建 **eureka agent 行**。
   *
   * 背景：agents 表唯一插入链 = createAgent + 首启内建链（原只建 CherryClaw/Cherry
   * Assistant，均 code-agent）；baseline 的 eureka 行为 2026-08-11 历史遗留，不在任何
   * 自动建行路径 ⇒ 全新 userData 实例（自迭代 UI 点火 / 多开）agents 表无 type='eureka'
   * 行 → registerKernelMirrorSession 兜底 fail-closed（SessionService.ts:960-975）→
   * 回合 90s 看门狗必败（wave3 phase2 实证）。自迭代实例经 UI 点火拉起（不走 start_dev
   * 编排）⇒ 修复必须落产品首启链，编排层 seed 覆盖不了该路径。
   *
   * 语义：幂等（存在未删 eureka 行即返回）；行字段对齐 baseline 现行行（sqlite 实查
   * 口径）；eureka 类型 model 校验跳过（BaseService.validateAgentModels —— model 为可选
   * 绑定标签）⇒ 建行不依赖 provider 就绪。工作目录 = EUREKA_PROJECT_ROOT（start_dev
   * 注入，baseline/多开/自迭代 spawn 链均携带）→ 回退 portSpectrum.getProjectRoot()。
   */
  async initEurekaAgent(): Promise<BuiltinAgentInitResult> {
    try {
      const database = await this.getDatabase()
      const existing = await database
        .select({ id: agentsTable.id, model: agentsTable.model })
        .from(agentsTable)
        .where(and(eq(agentsTable.type, 'eureka'), isNull(agentsTable.deleted_at)))
        .limit(1)
      if (existing[0]) {
        // U1（2026-11-21）：既有行同样可能为空绑定（建行早于渲染层 seed 导入）——
        // 仅当 model === '' 时挂后台有界回填；非空一律不动（不覆盖用户/历史绑定）。
        this.scheduleEurekaModelBackfill(existing[0].id, existing[0].model)
        return { agentId: existing[0].id }
      }
      const projectRoot = process.env.EUREKA_PROJECT_ROOT || getProjectRoot()
      // F21 R10 W9（2026-10-08）：确定性默认模型——有可用模型时绑定首个（会话建行
      // 非空 + UI 不再显示「未绑定模型」+ invoke 侧 provider 同步可用）；无可用模型
      // 或查询失败 → 保持空绑定（F3 设计路径：核默认，R9-S5 已保证核 config 默认
      // 模型确定性；不阻断建行）。变更档：20261008_模块0_全新实例agent模型与发送400修复.md。
      const model = await this.resolveEurekaDefaultModel()
      const agent = await this.createAgent({
        type: 'eureka',
        name: 'eureka',
        description: `Eureka Agent (Eukaryon-governed) - 工作目录 ${projectRoot}`,
        // 2026-12-01（清理 legacy eureka 默认提示词）：原 Eukaryon 人设 instructions 改为中性显示名
        // （仅 Cherry 侧产品显示，不进核 model；核人设由内核规则承载）。
        instructions: 'Eureka Agent',
        // 核侧模型由核 config 决定；空绑定 -> syncKernelProvider 走「kernel will fall
        // back to its default」路径（EurekaAgentService.ts:1031-1036）。
        model,
        accessible_paths: [projectRoot],
        configuration: { permission_mode: 'default', max_turns: 100, env_vars: {} }
      })
      logger.info('Created built-in eureka agent', { id: agent.id, projectRoot, model })
      // U1（2026-11-21）：首次启动同样存在「建行早于 seed 导入」竞态（实测 ~7s）——
      // 空绑定行挂后台有界回填，不阻塞 bootstrap。
      this.scheduleEurekaModelBackfill(agent.id, model)
      return { agentId: agent.id }
    } catch (error) {
      logger.error('Failed to init eureka agent', error as Error)
      return { agentId: null, skippedReason: 'error' }
    }
  }

  /**
   * F21 R10 W9：全新 eureka 行的确定性默认模型——`modelsService` 首个可用模型
   * （任意 provider 类型；eureka 由核驱动，绑定仅作 Cherry 侧标签与会话建行非空）。
   * 无可用模型 / 查询异常 → `''`（降级不阻断建行；失败显式 warn）。
   */
  private async resolveEurekaDefaultModel(): Promise<string> {
    try {
      const modelsRes = await modelsService.getModels({ limit: 1 })
      const first = modelsRes?.data?.[0]
      const id = first && typeof first.id === 'string' ? first.id.trim() : ''
      return id || ''
    } catch (error) {
      logger.warn('Failed to resolve default model for eureka agent; keeping unbound', {
        error: error instanceof Error ? error.message : String(error)
      })
      return ''
    }
  }

  /**
   * U1（2026-11-21，变更档 20261121_模块0_dev实例seed与历史加载.md §2.2）：
   * eureka 行 `model=''` 时的后台有界回填。
   *
   * 背景：首启建行发生在 window ready 期（早于渲染层 seed 导入 ~7s），
   * `resolveEurekaDefaultModel()` 依赖渲染层 store ⇒ 只能拿到 ''；既有行分支
   * 幂等直接返回、不回填 ⇒ UI 长期显示「未绑定模型」（AgentChat.tsx:929-940）。
   *
   * 语义：仅回填 `''`（建行降级值）；非空（含桩行的 undefined/null）一律不碰，
   * 不覆盖用户/历史绑定；不阻塞 initEurekaAgent / bootstrap；单链防重入。
   */
  private scheduleEurekaModelBackfill(agentId: string, currentModel: string | null | undefined): void {
    if (currentModel !== '') return
    if (eurekaBackfillActive || eurekaBackfillTimer) return
    eurekaBackfillActive = true
    this.armEurekaModelBackfill(agentId, 0)
  }

  private armEurekaModelBackfill(agentId: string, attempt: number): void {
    const delay = EUREKA_BACKFILL_DELAYS_MS[attempt]
    if (delay === undefined) {
      eurekaBackfillActive = false
      eurekaBackfillTimer = null
      return
    }
    const timer = setTimeout(() => {
      eurekaBackfillTimer = null
      void this.tryBackfillEurekaModel(agentId, attempt)
    }, delay)
    timer.unref?.()
    eurekaBackfillTimer = timer
  }

  /**
   * 单次回填尝试：拿到非空默认模型 → 条件 UPDATE（仅当该行仍为空绑定）。
   * 0 行 = 他人已回填 / 用户已选 → 静默放弃；异常 / 仍无模型 → 静默进入下一档。
   */
  private async tryBackfillEurekaModel(agentId: string, attempt: number): Promise<void> {
    try {
      const model = await this.resolveEurekaDefaultModel()
      if (model !== '') {
        const database = await this.getDatabase()
        const updated = await database
          .update(agentsTable)
          .set({ model, updated_at: new Date().toISOString() })
          .where(and(eq(agentsTable.id, agentId), eq(agentsTable.model, '')))
          .returning({ id: agentsTable.id })
        if (updated.length > 0) {
          logger.info('Backfilled built-in eureka agent model', {
            agentId,
            model,
            source: 'modelsService.getModels'
          })
        }
        eurekaBackfillActive = false
        return
      }
    } catch (error) {
      // 后台链不得抛 unhandled rejection；静默（debug 级，不刷屏）。
      logger.debug('Eureka model backfill attempt failed', {
        agentId,
        attempt,
        error: error instanceof Error ? error.message : String(error)
      })
    }
    if (attempt + 1 >= EUREKA_BACKFILL_DELAYS_MS.length) {
      eurekaBackfillActive = false
      return
    }
    this.armEurekaModelBackfill(agentId, attempt + 1)
  }

  async updateAgent(
    id: string,
    updates: UpdateAgentRequest,
    options: { replace?: boolean } = {}
  ): Promise<UpdateAgentResponse | null> {
    // Check if agent exists
    const existing = await this.getAgent(id)
    if (!existing) {
      return null
    }

    const now = new Date().toISOString()

    if (updates.accessible_paths !== undefined) {
      if (updates.accessible_paths.length === 0) {
        throw new Error('accessible_paths must not be empty')
      }
      updates.accessible_paths = this.resolveAccessiblePaths(updates.accessible_paths, id)
    }

    const modelUpdates: Partial<Record<AgentModelField, string | undefined>> = {}
    for (const field of this.modelFields) {
      if (Object.prototype.hasOwnProperty.call(updates, field)) {
        modelUpdates[field] = updates[field as keyof UpdateAgentRequest] as string | undefined
      }
    }

    if (Object.keys(modelUpdates).length > 0) {
      await this.validateAgentModels(existing.type, modelUpdates)
    }

    const serializedUpdates = this.serializeJsonFields(updates)

    const updateData: Partial<AgentRow> = {
      updated_at: now
    }
    const replaceableFields = Object.keys(AgentBaseSchema.shape) as (keyof AgentRow)[]
    const shouldReplace = options.replace ?? false

    for (const field of replaceableFields) {
      if (shouldReplace || Object.prototype.hasOwnProperty.call(serializedUpdates, field)) {
        if (Object.prototype.hasOwnProperty.call(serializedUpdates, field)) {
          const value = serializedUpdates[field as keyof typeof serializedUpdates]
          ;(updateData as Record<string, unknown>)[field] = value ?? null
        } else if (shouldReplace) {
          ;(updateData as Record<string, unknown>)[field] = null
        }
      }
    }

    const database = await this.getDatabase()

    // Read the raw agent row before updating — getAgent() normalizes allowed_tools
    // (legacy ID → canonical ID), but sessions store the original format. We need
    // the raw DB values so string comparison against sessions is accurate.
    const rawRows = await database
      .select()
      .from(agentsTable)
      .where(and(eq(agentsTable.id, id), isNull(agentsTable.deleted_at)))
      .limit(1)
    const rawOldAgent = rawRows[0]

    await database.update(agentsTable).set(updateData).where(eq(agentsTable.id, id))

    // Sync changed fields to all sessions that still match the agent's old values.
    // Sessions where the user has customized a field are left untouched.
    if (rawOldAgent) {
      await this.syncSettingsToSessions(database, id, rawOldAgent, serializedUpdates)
    }

    return await this.getAgent(id)
  }

  /**
   * Sync agent settings to all sessions that haven't been individually customized.
   *
   * For each changed field, we compare the session's current value against the agent's
   * OLD value (before update). If they match, the session inherited the default and
   * should receive the new value. If they differ, the user customized that field on
   * the session, so we skip it.
   */
  private async syncSettingsToSessions(
    database: Awaited<ReturnType<typeof this.getDatabase>>,
    agentId: string,
    rawOldAgent: Record<string, unknown>,
    serializedUpdates: Record<string, unknown>
  ): Promise<void> {
    const syncFields = ['model', 'plan_model', 'small_model', 'allowed_tools', 'configuration', 'mcps', 'instructions']

    // rawOldAgent is already in DB-serialized form (JSON strings), so we can
    // compare directly against session rows without normalization mismatch.
    // Only sync fields that are present in the update AND actually changed.
    const changedFields = syncFields.filter((field) => {
      if (!Object.prototype.hasOwnProperty.call(serializedUpdates, field)) return false
      return (serializedUpdates[field] ?? null) !== (rawOldAgent[field] ?? null)
    })
    if (changedFields.length === 0) return

    try {
      const sessions = await database.select().from(sessionsTable).where(eq(sessionsTable.agent_id, agentId))

      if (sessions.length === 0) return

      const now = new Date().toISOString()

      await database.transaction(async (tx) => {
        for (const session of sessions) {
          const sessionUpdateData: Partial<Record<string, unknown>> = {}

          for (const field of changedFields) {
            const oldAgentValue = rawOldAgent[field] ?? null
            const sessionValue = (session as Record<string, unknown>)[field] ?? null

            // Only sync if session still has the agent's old value (not user-customized)
            if (oldAgentValue === sessionValue) {
              sessionUpdateData[field] = serializedUpdates[field] ?? null
            }
          }

          if (Object.keys(sessionUpdateData).length > 0) {
            sessionUpdateData.updated_at = now
            await tx.update(sessionsTable).set(sessionUpdateData).where(eq(sessionsTable.id, session.id))
          }
        }
      })

      logger.info('Synced agent settings to sessions', {
        agentId,
        changedFields,
        sessionCount: sessions.length
      })
    } catch (error) {
      logger.warn('Failed to sync agent settings to sessions', {
        agentId,
        error: error instanceof Error ? error.message : String(error)
      })
    }
  }

  async reorderAgents(orderedIds: string[]): Promise<void> {
    const database = await this.getDatabase()
    await database.transaction(async (tx) => {
      for (let i = 0; i < orderedIds.length; i++) {
        await tx.update(agentsTable).set({ sort_order: i }).where(eq(agentsTable.id, orderedIds[i]))
      }
    })
    logger.info('Agents reordered', { count: orderedIds.length })
  }

  private async deleteAgentRelations(tx: AgentTransaction, id: string): Promise<void> {
    // Agent DB migrations did not always create FK constraints, so clean child rows explicitly.
    await tx.delete(agentSkillsTable).where(eq(agentSkillsTable.agent_id, id))
    await tx
      .delete(channelTaskSubscriptionsTable)
      .where(
        sql`${channelTaskSubscriptionsTable.taskId} IN (SELECT ${scheduledTasksTable.id} FROM ${scheduledTasksTable} WHERE ${scheduledTasksTable.agent_id} = ${id})`
      )
    await tx
      .delete(taskRunLogsTable)
      .where(
        sql`${taskRunLogsTable.task_id} IN (SELECT ${scheduledTasksTable.id} FROM ${scheduledTasksTable} WHERE ${scheduledTasksTable.agent_id} = ${id})`
      )
    await tx.delete(scheduledTasksTable).where(eq(scheduledTasksTable.agent_id, id))
    await tx
      .delete(sessionMessagesTable)
      .where(
        sql`${sessionMessagesTable.session_id} IN (SELECT ${sessionsTable.id} FROM ${sessionsTable} WHERE ${sessionsTable.agent_id} = ${id})`
      )
    await tx
      .update(channelsTable)
      .set({ sessionId: null })
      .where(
        sql`${channelsTable.sessionId} IN (SELECT ${sessionsTable.id} FROM ${sessionsTable} WHERE ${sessionsTable.agent_id} = ${id})`
      )
    await tx.delete(sessionsTable).where(eq(sessionsTable.agent_id, id))
    await tx.update(channelsTable).set({ agentId: null }).where(eq(channelsTable.agentId, id))
  }

  async deleteAgent(id: string): Promise<boolean> {
    const database = await this.getDatabase()
    const agent = await this.findAgentRow(id)

    if (!agent) {
      return false
    }

    if (isBuiltinAgentId(id)) {
      const now = new Date().toISOString()

      await database.transaction(async (tx) => {
        await this.deleteAgentRelations(tx, id)
        await tx.update(agentsTable).set({ deleted_at: now, updated_at: now }).where(eq(agentsTable.id, id))
      })

      logger.info('Agent deleted', { id, soft: true })
      return true
    }

    const result = await database.transaction(async (tx) => {
      await this.deleteAgentRelations(tx, id)

      return await tx.delete(agentsTable).where(eq(agentsTable.id, id))
    })

    const deleted = result.rowsAffected > 0
    if (deleted) {
      logger.info('Agent deleted', { id, soft: false })
    }

    return deleted
  }

  async agentExists(id: string): Promise<boolean> {
    const result = await this.findAgentRow(id)

    return !!result
  }
}

export const agentService = AgentService.getInstance()

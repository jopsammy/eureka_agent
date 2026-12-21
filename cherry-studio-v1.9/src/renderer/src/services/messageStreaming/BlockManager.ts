import { loggerService } from '@logger'
import type { AppDispatch, RootState } from '@renderer/store'
import { removeOneBlock, updateOneBlock, upsertOneBlock } from '@renderer/store/messageBlock'
import { newMessagesActions } from '@renderer/store/newMessage'
import type { MessageBlock } from '@renderer/types/newMessage'
import { MessageBlockType } from '@renderer/types/newMessage'
import { isUpcProjectionEnabled } from '@renderer/utils/featureFlags'
// T9-B.4 UPC：L1 单点键派生 + role 过滤谓词（变更档 20260927_模块0_UPC双路接入与rekey.md §二-②③）
import { deriveBlockId, deriveTurnMessageId, ProjectionContractError, shouldOpenAssistantBlock } from '@shared/projection'

// 循环依赖回避（2026-09-27 回归实证：BlockManager → AgentMessageDataSource →
// @renderer/store → … → messageThunk → BlockManager 静态环导致
// blockStateGuard.nullBlockId.test.ts 收集期 "AgentMessageDataSource is not a
// constructor"）：kernel_message_map 写为 async fire-and-forget，经动态 import 断环。
const writeKernelMessageMap = async (row: {
  cherryMessageId: string
  kernelMessageId: string
  roundMessageId: string
  topicId: string
  updatedAt: string
}): Promise<void> => {
  const { upsertKernelMessageMap } = await import('@renderer/services/db/AgentMessageDataSource')
  await upsertKernelMessageMap(row)
}

const logger = loggerService.withContext('BlockManager')

interface ActiveBlockInfo {
  id: string
  type: MessageBlockType
}

interface BlockManagerDependencies {
  dispatch: AppDispatch
  getState: () => RootState
  saveUpdatedBlockToDB: (
    blockId: string | null,
    messageId: string,
    topicId: string,
    getState: () => RootState
  ) => Promise<void>
  saveUpdatesToDB: (
    messageId: string,
    topicId: string,
    messageUpdates: Partial<any>,
    blocksToUpdate: MessageBlock[]
  ) => Promise<void>
  assistantMsgId: string
  topicId: string
  // 节流器管理从外部传入
  throttledBlockUpdate: (id: string, blockUpdate: any) => void
  cancelThrottledBlockUpdate: (id: string) => void
}

/** T9-B.4 UPC：part 身份 FIFO 元素（仅 assistant 域入队，user 回声/role 未知不入队）。 */
interface PartIdentity {
  kind: 'text' | 'reasoning' | 'tool'
  partId: string
  messageID: string
  callID?: string
}

export class BlockManager {
  private deps: BlockManagerDependencies

  // 简化后的状态管理
  private _activeBlockInfo: ActiveBlockInfo | null = null
  private _lastBlockType: MessageBlockType | null = null // 保留用于错误处理

  // ---- T9-B.4 UPC 实时接入状态 ---------------------------------------------------
  /** messageID → role（raw message.updated 观测；实帧实证恒先于其 part 帧到达）。 */
  private _roleRegistry = new Map<string, string>()
  /** assistant 域 part 身份 FIFO（仅头 kind 精确匹配才消费，错序/缺身份不消费）。 */
  private _identityFifo: PartIdentity[] = []
  /** placeholder rekey 别名表：caller 闭包持有的旧块 id → 新确定性键。 */
  private _blockIdAliases = new Map<string, string>()
  /** T9-I.2 E18 R2：消息级 rekey 别名表（caller 闭包持有的旧消息 id → rekey 后真实键）。 */
  private _messageIdAliases = new Map<string, string>()
  /** rekey-on-bind：pending 的核 recordId（每实例至多绑定一次）。 */
  private _pendingRekeyRecordId: string | null = null
  private _rekeyCompleted = false
  /** T9-I.2 E18 R1：user 域 rekey-on-echo 单次绑定标记（与 _rekeyCompleted 对称）。 */
  private _userRekeyCompleted = false
  /** T9-I.2 E18 R3-1：map 写失败重试队列（内存；流尾 flush 重试一次，仍失败 warn 保留）。 */
  private _pendingMapRetries: Array<{
    cherryMessageId: string
    kernelMessageId: string
    roundMessageId: string
    topicId: string
    updatedAt: string
  }> = []

  constructor(dependencies: BlockManagerDependencies) {
    this.deps = dependencies
  }

  // Getters
  get activeBlockInfo() {
    return this._activeBlockInfo
  }

  get lastBlockType() {
    return this._lastBlockType
  }

  get hasInitialPlaceholder() {
    return this._activeBlockInfo?.type === MessageBlockType.UNKNOWN
  }

  get initialPlaceholderBlockId() {
    return this.hasInitialPlaceholder ? this._activeBlockInfo?.id || null : null
  }

  // Setters
  set lastBlockType(value: MessageBlockType | null) {
    this._lastBlockType = value
  }

  set activeBlockInfo(value: ActiveBlockInfo | null) {
    this._activeBlockInfo = value
  }

  // ---- T9-B.4 UPC：chunk 身份观测（装配点 = messageThunk setupChannelStream.pushChunk） ----

  /**
   * 观测 chunk 身份字段：raw message.updated 喂 roleRegistry + 调度 rekey；
   * text-start/reasoning-start/tool-call 在 role=assistant 时喂 part 身份 FIFO。
   * 返回 'drop' 时调用方丢弃该 chunk（user 回声不开 assistant 块——forensics §4.2 /
   * test_design §〇-8）；role 未知 / 身份缺失 / flag off → 'pass'（fail-open 恒等现状）。
   */
  observeChunk(chunk: any): 'pass' | 'drop' {
    if (!isUpcProjectionEnabled()) return 'pass'
    const type = chunk?.type

    if (type === 'raw' && chunk.rawValue?.type === 'message.updated') {
      const rv = chunk.rawValue
      if (typeof rv.recordId === 'string' && typeof rv.role === 'string') {
        this._roleRegistry.set(rv.recordId, rv.role)
        if (rv.role === 'assistant') this.scheduleMessageRekey(rv.recordId)
        // T9-I.2 E18 R1：user 域对称 rekey-on-echo——核 user record 回声时将本地
        // uuid user 消息归一到核 record.id（判据③键空间收敛；i1_recon §四 R1）。
        else if (rv.role === 'user') this.executeUserEchoRekey(rv.recordId)
      }
      return 'pass'
    }

    if (type === 'text-start' || type === 'reasoning-start') {
      const partId = chunk.id
      const messageID = chunk.messageID
      if (typeof partId !== 'string' || typeof messageID !== 'string') return 'pass'
      const role = this._roleRegistry.get(messageID)
      if (role === undefined) return 'pass' // role 未知 → fail-open 不派生不过滤
      if (!this.shouldOpenForRole(role, messageID)) return 'drop' // user 回声不开 assistant 块
      this._identityFifo.push({ kind: type === 'text-start' ? 'text' : 'reasoning', partId, messageID })
      return 'pass'
    }

    if (type === 'tool-call') {
      const partId = chunk.partID
      const messageID = chunk.messageID
      if (typeof partId !== 'string' || typeof messageID !== 'string') return 'pass'
      const role = this._roleRegistry.get(messageID)
      if (role === undefined) return 'pass'
      if (!this.shouldOpenForRole(role, messageID)) return 'drop'
      this._identityFifo.push({
        kind: 'tool',
        partId,
        messageID,
        callID: typeof chunk.toolCallId === 'string' ? chunk.toolCallId : undefined
      })
      return 'pass'
    }

    if (type === 'text-delta' || type === 'reasoning-delta' || type === 'tool-result') {
      // 与 start 帧同过滤口径：user 回声的增量/结果同样不进 assistant 块
      // （start 已 drop 而 delta 放行会经守卫路径重建块，破坏过滤语义）
      const messageID = chunk.messageID
      if (typeof messageID !== 'string') return 'pass'
      const role = this._roleRegistry.get(messageID)
      if (role !== undefined && !this.shouldOpenForRole(role, messageID)) return 'drop'
      return 'pass'
    }

    return 'pass'
  }

  /** L1 role 谓词的 fail-open 包装：UNKNOWN_ROLE 契约拒绝 → 不放行不过滤（恒等现状）。 */
  private shouldOpenForRole(role: string, messageID: string): boolean {
    try {
      return shouldOpenAssistantBlock(role)
    } catch (error) {
      if (error instanceof ProjectionContractError) {
        logger.warn('UPC role predicate rejected, fail-open pass', { code: error.code, messageID, role })
        return true
      }
      throw error
    }
  }

  // ---- T9-B.4 UPC：rekey-on-bind -------------------------------------------------

  /** raw message.updated(assistant) 触发；每实例至多绑定一次（user 显式不触发——防 user 回声误绑）。 */
  private scheduleMessageRekey(recordId: string): void {
    if (this._rekeyCompleted || this._pendingRekeyRecordId) return
    this._pendingRekeyRecordId = recordId
  }

  /** 流尾兜底：complete() 时 flush 未执行的 pending rekey + map 写失败重试队列（R3-1）。 */
  flushPendingRekey(): void {
    this.executePendingRekey()
    this.flushPendingMapRetries()
  }

  /**
   * T9-I.2 E18 R3-1：kernel_message_map 写统一出口——fire-and-forget 收窄为
   * 「失败入队 + 流尾 flush 重试一次，仍失败 warn 保留」（i1_recon §四 R3-1；
   * 不引入复杂队列）。已知残留窗口：rekey 恰在 complete() 内执行（空块流）且
   * map 写瞬时失败时，入队晚于本实例最后一次 flush——设计接受（通道B活测观测）。
   */
  private enqueueMapWrite(row: {
    cherryMessageId: string
    kernelMessageId: string
    roundMessageId: string
    topicId: string
    updatedAt: string
  }): void {
    void writeKernelMessageMap(row).catch((error) => {
      logger.warn('kernel_message_map write failed, queued for stream-tail retry', {
        cherryMessageId: row.cherryMessageId,
        error: error instanceof Error ? error.message : String(error)
      })
      this._pendingMapRetries.push(row)
    })
  }

  /** R3-1：流尾重试一次队列内全部 map 写；仍失败 warn 保留（至多重试一次）。 */
  private flushPendingMapRetries(): void {
    if (this._pendingMapRetries.length === 0) return
    const retries = this._pendingMapRetries
    this._pendingMapRetries = []
    for (const row of retries) {
      void writeKernelMessageMap(row).catch((error) => {
        logger.warn('kernel_message_map retry failed (reconcile bridge degraded, local state intact)', {
          cherryMessageId: row.cherryMessageId,
          error: error instanceof Error ? error.message : String(error)
        })
      })
    }
  }

  /**
   * T9-I.2 E18 R1：user 域 rekey-on-echo 执行器——核 user record 回声 → 本地
   * uuid user 消息 rekey 到核 record.id（恒等式，与历史构造器 kernelMessagesToPersisted
   * 的 user id = r.id 一致，EurekaAgentService.ts:2245；i1_recon §四 R1）。
   * 防误绑：recordId ^msg 前缀校验（与 assistant rekey 同判据）+ 单次绑定
   * （_userRekeyCompleted）；本地无 uuid 形态 user 消息时不置位（后续帧可再试，
   * 兼容 user 消息晚于回声帧的装配时序）。map 落行使对账桥覆盖 user 域
   * （roundMessageId = record.id 恒等式），读侧 fetchMessages 零改动。
   */
  private executeUserEchoRekey(recordId: string): void {
    if (this._userRekeyCompleted) return
    if (!recordId.startsWith('msg')) {
      logger.warn('UPC user echo rekey rejected: recordId prefix mismatch, keep live id', { recordId })
      return
    }
    const state = this.deps.getState()
    const ids = state.messages?.messageIdsByTopic?.[this.deps.topicId] ?? []
    let targetOldId: string | null = null
    for (let i = ids.length - 1; i >= 0; i--) {
      const id = ids[i]
      if (id === recordId || id.startsWith('msg')) continue
      if (state.messages.entities[id]?.role === 'user') {
        targetOldId = id
        break
      }
    }
    if (targetOldId === null) return // 本地无 uuid 形态 user 消息（历史回放/未预置）→ 不置位可再试

    this._userRekeyCompleted = true
    this.deps.dispatch(
      newMessagesActions.rekeyMessage({ topicId: this.deps.topicId, oldId: targetOldId, newId: recordId })
    )
    const rekeyed = this.deps.getState().messages.entities[recordId]
    for (const blockId of rekeyed?.blocks ?? []) {
      this.deps.dispatch(updateOneBlock({ id: blockId, changes: { messageId: recordId } }))
    }
    this._messageIdAliases.set(targetOldId, recordId)
    this.enqueueMapWrite({
      cherryMessageId: targetOldId,
      kernelMessageId: recordId,
      roundMessageId: recordId,
      topicId: this.deps.topicId,
      updatedAt: new Date().toISOString()
    })
  }

  /**
   * rekey 执行器（在 smartBlockUpdate/handleBlockTransition 入口同步调用——与 delta
   * 处理天然串行，JS 单线程无交错）：store 部分同步完成（rekeyMessage + 全部块
   * messageId 改写 + deps.assistantMsgId 同步改写）；kernel_message_map 写为 async
   * fire-and-forget（仅影响对账桥读侧，由 A-3b 窗口化断言钉死）。
   */
  private executePendingRekey(): void {
    if (this._pendingRekeyRecordId === null) return
    const recordId = this._pendingRekeyRecordId
    this._pendingRekeyRecordId = null
    this._rekeyCompleted = true
    const oldId = this.deps.assistantMsgId
    let newId: string
    try {
      newId = deriveTurnMessageId(recordId)
    } catch (error) {
      if (error instanceof ProjectionContractError) {
        logger.warn('UPC rekey derivation rejected, keep live id', { code: error.code, recordId })
        return
      }
      throw error
    }
    if (newId === oldId) return

    this.deps.dispatch(newMessagesActions.rekeyMessage({ topicId: this.deps.topicId, oldId, newId }))
    const rekeyed = this.deps.getState().messages.entities[newId]
    for (const blockId of rekeyed?.blocks ?? []) {
      this.deps.dispatch(updateOneBlock({ id: blockId, changes: { messageId: newId } }))
    }
    this.deps.assistantMsgId = newId
    // T9-I.2 E18 R2：消息级别名落账——caller 闭包持有的旧消息 id 经
    // resolveMessageId 解析不失效（与块级 _blockIdAliases 同一机制）。
    this._messageIdAliases.set(oldId, newId)
    // T9-I.2 E18 R3-1：map 写走统一出口（失败入队 + 流尾重试一次）。
    this.enqueueMapWrite({
      cherryMessageId: oldId,
      kernelMessageId: recordId,
      roundMessageId: newId,
      topicId: this.deps.topicId,
      updatedAt: new Date().toISOString()
    })
  }

  // ---- T9-B.4 UPC：FIFO 消费与 placeholder rekey ---------------------------------

  /**
   * FIFO 头 kind 精确匹配才消费并 L1 派生块键；错序/缺身份/契约拒绝 → null（fail-open，
   * 调用方走 legacy uuid，行为恒等现状）。
   */
  private consumeFifoIdentity(blockType: MessageBlockType): string | null {
    if (!isUpcProjectionEnabled()) return null
    const kind =
      blockType === MessageBlockType.MAIN_TEXT
        ? 'text'
        : blockType === MessageBlockType.THINKING
          ? 'reasoning'
          : blockType === MessageBlockType.TOOL
            ? 'tool'
            : null
    if (!kind) return null
    const head = this._identityFifo[0]
    if (!head || head.kind !== kind) return null
    this._identityFifo.shift() // 消费先行：身份畸形时不错位给后续同 kind 块
    try {
      return deriveBlockId(
        kind === 'tool'
          ? { id: head.partId, messageID: head.messageID, type: 'tool', callID: head.callID ?? '' }
          : { id: head.partId, messageID: head.messageID, type: kind }
      )
    } catch (error) {
      if (error instanceof ProjectionContractError) {
        // wave-2A（2026-12-10）：身份缺失的**设计内** uuid 回退，非失败 → 降到 debug 去噪。
        logger.debug('UPC live block key derivation rejected, fallback to uuid', { code: error.code, kind })
        return null
      }
      throw error
    }
  }

  /** T9-B.5 E6：别名解析（caller 闭包持有的建块前 id → 派生/rekey 后真实键）。 */
  resolveBlockId(blockId: string): string {
    return this._blockIdAliases.get(blockId) ?? blockId
  }

  /**
   * T9-I.2 E18 R2：消息 id 别名解析（与 resolveBlockId 对称）——rekey 后 caller
   * 闭包持有的旧消息 id 经本方法解析到真实键；无别名时恒等返回（fail-open）。
   * callbacks 侧所有以解构捕获的 assistantMsgId 直查 entities / dispatch 的位点
   * 须经本方法解析（baseCallbacks.ts；i1_recon §四 R2）。
   */
  resolveMessageId(messageId: string): string {
    return this._messageIdAliases.get(messageId) ?? messageId
  }

  /**
   * T9-B.5 E6「新 part id 开新块」判定面：窥视 part 身份 FIFO 头（不消费——消费仍由
   * consumeFifoIdentity 在建块时执行），头为 text 身份 → L1 派生其块键返回；
   * flag off / 头缺席 / 头 kind 不符 / 契约拒绝 → null（fail-open，调用方保持旧单块语义）。
   * 可行性前提：pushChunk 同步观测、回调经 ReadableStream 保序处理，FIFO 消费与回调
   * 同序 ⇒ text-start 回调执行时 FIFO 头恰为该 text-start 的身份（B.4 A-3b 窗口结构论证）。
   */
  peekIncomingTextBlockId(): string | null {
    if (!isUpcProjectionEnabled()) return null
    const head = this._identityFifo[0]
    if (!head || head.kind !== 'text') return null
    try {
      return deriveBlockId({ id: head.partId, messageID: head.messageID, type: 'text' })
    } catch (error) {
      if (error instanceof ProjectionContractError) {
        logger.warn('UPC peek text block id rejected, fail-open legacy single-block', { code: error.code })
        return null
      }
      throw error
    }
  }

  /**
   * placeholder（UNKNOWN 占位块）首块转换时的 rekey：store 手术 = message.blocks 元素
   * 保位替换 + removeOneBlock(old) + upsertOneBlock(new) + id 别名表（caller 闭包持有的
   * 旧 id 经别名解析不失效）。返回新 id；身份缺席/手术条件不满足 → 返回 null。
   */
  private rekeyPlaceholder(oldId: string, newId: string, changes: Partial<MessageBlock>, blockType: MessageBlockType): string | null {
    const oldBlock = this.deps.getState().messageBlocks.entities[oldId]
    if (!oldBlock) {
      logger.warn('UPC placeholder rekey skipped: old block not in store', { oldId, newId })
      return null
    }
    const newBlock = {
      ...oldBlock,
      ...changes,
      id: newId,
      messageId: this.deps.assistantMsgId,
      type: blockType
    } as MessageBlock
    this.deps.dispatch(removeOneBlock(oldId))
    this.deps.dispatch(upsertOneBlock(newBlock))
    const message = this.deps.getState().messages.entities[this.deps.assistantMsgId]
    if (message?.blocks) {
      this.deps.dispatch(
        newMessagesActions.updateMessage({
          topicId: this.deps.topicId,
          messageId: this.deps.assistantMsgId,
          updates: { blocks: message.blocks.map((b) => (b === oldId ? newId : b)) }
        })
      )
    }
    this._blockIdAliases.set(oldId, newId)
    return newId
  }

  /**
   * 智能更新策略：根据块类型连续性自动判断使用节流还是立即更新
   *
   * @param preferredId F19 R4b（2026-10-06，变更档 20261006_模块0_F19R4嵌套呈现三缺口.md
   *   §5.6-5）：调用方显式身份键（委派块 = `blk_subagent_<childSessionId>`）。UNKNOWN
   *   占位首块转换时与 FIFO 身份（text/tool）**同权参与 placeholder rekey**——SUBAGENT
   *   块无 text/tool 身份 FIFO，缺此参数则占位转换块以占位 uuid 落库 ⇒ reload 后重开视图
   *   的 restore 补产帧 `put` 非同键、不能 upsert 吸收 ⇒ 同 child 同 topic 重复行。
   */
  smartBlockUpdate(
    blockId: string,
    changes: Partial<MessageBlock>,
    blockType: MessageBlockType,
    isComplete: boolean = false,
    preferredId?: string
  ) {
    // 状态机守卫（底座 choke point）：本方法唯一的持久化出口，绝不接受 falsy blockId。
    // 缺陷链（变更文档 20260914_模块8_块状态机null守卫.md §1.3）：调用方以非空断言
    // （如 textCallbacks.ts:82 `mainTextBlockId!`）透传 null ⇒ 原样落进
    // saveUpdatedBlockToDB / throttledBlockUpdate ⇒ DbService.updateSingleBlock(null)
    // ⇒ Dexie `update(null,…)` 抛 "Cannot convert undefined or null to object"。
    if (!blockId) {
      logger.error(
        `[BlockStateGuard] null_block_id_write rejected: smartBlockUpdate received a falsy blockId ` +
          `(blockType=${blockType}, isComplete=${isComplete}). Nothing was dispatched or persisted; ` +
          `the caller must establish a block before updating.`
      )
      return
    }

    // T9-B.4 UPC：pending rekey 在入口同步执行（chunk 处理链内 = 与 delta 天然串行）
    this.executePendingRekey()

    // T9-B.4 UPC：placeholder rekey 别名解析（caller 闭包持有的旧 id → 新键）
    let resolvedId = this._blockIdAliases.get(blockId) ?? blockId

    // T9-B.4 UPC：placeholder 首块转换（UNKNOWN → 实类型）且身份在场 → placeholder rekey
    if (
      this._activeBlockInfo?.type === MessageBlockType.UNKNOWN &&
      this._activeBlockInfo.id === resolvedId &&
      blockType !== MessageBlockType.UNKNOWN
    ) {
      // F19 R4b：FIFO 身份派生优先；无身份（SUBAGENT）时取调用方显式身份键（preferredId）。
      const derivedId =
        this.consumeFifoIdentity(blockType) ?? (preferredId && preferredId !== resolvedId ? preferredId : null)
      if (derivedId) {
        const rekeyed = this.rekeyPlaceholder(resolvedId, derivedId, changes, blockType)
        if (rekeyed) resolvedId = rekeyed
      }
    }

    const isBlockTypeChanged = this._lastBlockType !== null && this._lastBlockType !== blockType
    if (isBlockTypeChanged || isComplete) {
      // 如果块类型改变，则取消上一个块的节流更新
      if (isBlockTypeChanged && this._activeBlockInfo) {
        this.deps.cancelThrottledBlockUpdate(this._activeBlockInfo.id)
      }
      // 如果当前块完成，则取消当前块的节流更新
      if (isComplete) {
        this.deps.cancelThrottledBlockUpdate(resolvedId)
        this._activeBlockInfo = null // 块完成时清空activeBlockInfo
      } else {
        this._activeBlockInfo = { id: resolvedId, type: blockType } // 更新活跃块信息
      }
      this.deps.dispatch(updateOneBlock({ id: resolvedId, changes }))
      void this.deps.saveUpdatedBlockToDB(resolvedId, this.deps.assistantMsgId, this.deps.topicId, this.deps.getState)
      this._lastBlockType = blockType
    } else {
      this._activeBlockInfo = { id: resolvedId, type: blockType } // 更新活跃块信息
      this.deps.throttledBlockUpdate(resolvedId, changes)
    }
  }

  /**
   * 处理块转换
   */
  async handleBlockTransition(newBlock: MessageBlock, newBlockType: MessageBlockType) {
    logger.debug('handleBlockTransition', { newBlock, newBlockType })
    // T9-B.4 UPC：pending rekey 在入口同步执行（与 smartBlockUpdate 同纪律）
    this.executePendingRekey()
    // T9-B.4 UPC：身份在场 → L1 派生重写块键 + messageId 对齐当前（rekey 后）归属
    const derivedId = this.consumeFifoIdentity(newBlockType)
    if (derivedId) {
      // T9-B.5 连带修复 B5-I1（红族②，a4_block_order_red.md）：派生重写后登记别名——
      // caller 闭包持有的建块前 id（textCallbacks.mainTextBlockId 等）经
      // resolveBlockId/smartBlockUpdate 别名解析不失效；与 placeholder rekey
      // 同一机制向非 placeholder 建块路径延伸。
      if (derivedId !== newBlock.id) this._blockIdAliases.set(newBlock.id, derivedId)
      newBlock = { ...newBlock, id: derivedId, messageId: this.deps.assistantMsgId }
    }
    this._lastBlockType = newBlockType
    this._activeBlockInfo = { id: newBlock.id, type: newBlockType } // 设置新的活跃块信息

    this.deps.dispatch(
      newMessagesActions.updateMessage({
        topicId: this.deps.topicId,
        messageId: this.deps.assistantMsgId,
        updates: { blockInstruction: { id: newBlock.id } }
      })
    )
    this.deps.dispatch(upsertOneBlock(newBlock))
    this.deps.dispatch(
      newMessagesActions.upsertBlockReference({
        messageId: this.deps.assistantMsgId,
        blockId: newBlock.id,
        status: newBlock.status,
        blockType: newBlock.type
      })
    )

    const currentState = this.deps.getState()
    const updatedMessage = currentState.messages.entities[this.deps.assistantMsgId]
    if (updatedMessage) {
      await this.deps.saveUpdatesToDB(this.deps.assistantMsgId, this.deps.topicId, { blocks: updatedMessage.blocks }, [
        newBlock
      ])
    } else {
      logger.error(
        `[handleBlockTransition] Failed to get updated message ${this.deps.assistantMsgId} from state for DB save.`
      )
    }
  }
}

/**
 * T9-B.4 UPC 身份观测点 helper（装配于 messageThunk setupChannelStream.pushChunk
 * 入流点——adapter 丢弃身份且不在白名单，观测须在 chunk 入流前完成）。
 * 返回 'drop' 时调用方不得把 chunk 入流（user 回声过滤）。
 */
export function observeChunkIdentity(chunk: unknown, blockManager: BlockManager): 'pass' | 'drop' {
  return blockManager.observeChunk(chunk)
}

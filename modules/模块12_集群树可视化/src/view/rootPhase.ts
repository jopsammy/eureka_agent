/**
 * R9 T1 · P-1（2026-10-27）：根会话呈现相位（view 内部纯函数，非 VM 字段）。
 *
 * 设计口径（CP-V §3.2）：**只有 3 值** `idle | preparing | working`——`delegating`
 * 已由 O-1 删除；委派证据由子节点 / intent ghost 承载，根语义只有「准备 / 执行 / 空闲」。
 *
 * 纪律：
 * - 纯函数：零计时器、零 I/O、同输入同输出、不改输入；
 * - **不**写 `node.state` / 不序列化进 `public/` / 不参与 `stateFromBlockStatus` 往返；
 * - reload 后 `turnStartAtMs` 不可恢复（null）⇒ 无回合上下文 ⇒ 不判生成（idle）；
 *   （原文保真，r8 口径已被 2026-11-03 人类裁决「收窄判据 + 修假 working」推翻：
 *   「reload 后 `turnStartAtMs` 不可恢复（null）⇒ 落 `working`，不得闪 `preparing`。」）
 */

export type RootPhase = 'idle' | 'preparing' | 'working'

/**
 * r5（2026-11-03）：进度证据 kinds（CP-V §3.2 / `CP_V_DESIGN.md:120`）。
 * 设计口径：**任一**进度证据出现 ⇒ `working`。字段缺省 = 「未知 / 不参与」。
 */
export interface ProgressEvidence {
  /** 本回合 assistant 文本已产出（宿主 side 证据；模块12 无法自证）。 */
  assistantText?: boolean
  /** 本回合真实节点已进入 VM。 */
  realNode?: boolean
  /** 已揭示的 pending intent（ghost）。 */
  pendingIntent?: boolean
  /** 本回合工具块已出现（assistant 产出的工具调用）。 */
  toolBlock?: boolean
}

/** 证据种类顺序（DOM 锚 `data-r9-root-phase-evidence` 与测试共用，防漂移）。 */
export const PROGRESS_EVIDENCE_ORDER = [
  'assistantText',
  'realNode',
  'pendingIntent',
  'toolBlock'
] as const

/** 列出为 true 的证据种类（稳定顺序）。 */
export const progressEvidenceKinds = (evidence?: ProgressEvidence): string[] => {
  if (!evidence) return []
  return PROGRESS_EVIDENCE_ORDER.filter((kind) => evidence[kind] === true)
}

/** 是否存在任一进度证据。 */
export const hasProgressEvidence = (evidence?: ProgressEvidence): boolean =>
  progressEvidenceKinds(evidence).length > 0

export interface RootPhaseInput {
  /** 根会话是否在生成（宿主 turn 状态）。 */
  generating: boolean
  /** 当前回合起点（ms）；reload 后不可恢复 = null。 */
  turnStartAtMs: number | null
  /** 当前 origin 是否已有任何真实进度证据（assistant 块 / 真实节点等）。 */
  hasProgress: boolean
  /** 是否存在**已揭示**的 pending intent ghost。 */
  hasPendingIntent: boolean
  /** 宿主判定为历史重放 / reload（直接落 working，不闪 preparing）。 */
  restored?: boolean
  /**
   * f39 T13：子树活动（cherry `subtreeActivity` 聚合结果；renderer 只消费）。
   * `true` ⇒ 即使根回合已结束（`generating=false`），仍按 `working` 呈现（父等待后代，
   * 不是 `idle`；节点态 `nodeActivity=waiting_children` 由节点投影承载）。
   * 缺省 `undefined` ⇒ 保持旧行为（既有调用点零变化）。
   */
  subtreeActive?: boolean
}

/**
 * 事件驱动相位派生（禁计时器）：
 * 1. `!generating` ⇒ idle（最高优先级）；
 * 2. restored / 任一进度证据 / pending intent ⇒ working；
 * 3. 有 `turnStartAtMs` ⇒ preparing；
 * 4. 否则 ⇒ working（reload 回退，不闪 preparing）。
 */
export const deriveRootPhase = (input: RootPhaseInput): RootPhase => {
  // f39 T13：子树仍活跃（父等待后代）不是 idle；根回合结束后根相位仍应呈现 working。
  // 旧口径保持不变：`generating=false` 且 `subtreeActive` 缺省/false ⇒ idle。
  if (!input.generating && input.subtreeActive !== true) return 'idle'
  if (input.restored === true || input.hasProgress || input.hasPendingIntent) return 'working'
  // 子树活动（父等待后代）只有「工作中」一种呈现：不闪 preparing（不是新回合起手）。
  if (input.subtreeActive === true) return 'working'
  if (input.turnStartAtMs !== null) return 'preparing'
  return 'working'
}

/**
 * r8（2026-11-03，相位接线）：相位生成态输入（trigger 唯一供给）。
 *
 * - running child / pending intent 本身即活跃证据（不依赖 turnStart）；
 * - `rootTurnActive === true` ⇒ 生成中——**但须有回合上下文**（r9-fix，见下）；
 * - 其余（不活跃且无 child/pending）⇒ 不生成（idle），避免回合结束后钉住 working。
 *
 * 原文保真（r8 口径，已由 2026-11-03 人类裁决「收窄判据 + 修假 working」推翻）：
 * 「`rootTurnActive === true` ⇒ **生成中**（reload 后 `turnStartAtMs` 不可恢复 = null，
 *   仍必须落 `working`，不得落 idle；设计 `CP_V_DESIGN.md:129`）。」
 */
export interface RootPhaseGeneratingInput {
  turnStartAtMs: number | null
  rootTurnActive: boolean
  runningChildren: number
  pendingIntents: number
  /**
   * f39 T13：子树活动（cherry `subtreeActivity.active`）；`true` ⇒ 生成中（父等待后代），
   * 即使宿主回合标志为 false。缺省/undefined ⇒ 既有行为不变。
   */
  subtreeActive?: boolean
}

export const deriveGeneratingForPhase = (input: RootPhaseGeneratingInput): boolean => {
  const running = Number.isFinite(input.runningChildren) ? Math.max(0, input.runningChildren) : 0
  const pending = Number.isFinite(input.pendingIntents) ? Math.max(0, input.pendingIntents) : 0
  if (running > 0 || pending > 0) return true
  // f39 T13：子树活动（renderer 只消费 cherry 聚合结果，不自造 BFS）⇒ 父等待后代 = 生成中。
  if (input.subtreeActive === true) return true
  // r9-fix（2026-11-03 人类裁：收窄 reload 判据 + 修假 working）：
  // `rootTurnActive` 的唯一源是 `messages.loadingByTopic`，而该标志同时被**历史快照拉取**
  // 置位（`messageThunk.loadAgentSessionMessagesThunk` 起始 setTopicLoading(true)，与回合无关）。
  // reload 后 store 为空、无回合上下文（turnStartAtMs=null）时，历史拉取窗的 loading
  // **不是**「回合在飞」——据此判生成即产生 ~1s 假 working（r8 live 实证：working 11 帧 /
  // 983.6ms，窗口起点晚于核回合结束 +5401.4ms）。
  // 口径：rootTurnActive 仅在「本会话已有非续接 user 回合边界」（turnStartAtMs !== null）
  // 时才算回合在飞；核 busy 场景由 GetHistory 把尾 assistant 置 processing + 回合边界在场，
  // 仍判 working。running child / pending intent 为独立活跃证据（上方已返回）。
  //
  // 原文保真（r8 口径，已被本次裁决推翻）：「r8：reload（turnStartAtMs=null）+ 根回合
  // 活跃 ⇒ working（不得落 idle）。」
  if (input.rootTurnActive !== true) return false
  return input.turnStartAtMs !== null
}

/**
 * r5：带显式证据的相位派生（既有 `deriveRootPhase` 纯 add-only 扩展）。
 *
 * - `assistantText` / `realNode` / `toolBlock` 视为 `hasProgress`；
 * - `pendingIntent` 视为 `hasPendingIntent`；
 * - 其余判定（`!generating → idle` / reload 回退）完全沿用 `deriveRootPhase`。
 */
export const deriveRootPhaseFromEvidence = (
  input: RootPhaseInput,
  evidence?: ProgressEvidence
): RootPhase =>
  deriveRootPhase({
    ...input,
    hasProgress:
      input.hasProgress === true ||
      evidence?.assistantText === true ||
      evidence?.realNode === true ||
      evidence?.toolBlock === true,
    hasPendingIntent: input.hasPendingIntent === true || evidence?.pendingIntent === true
  })

/**
 * r5：消费点细化（只向上提升 `preparing → working`）。
 *
 * - 仅当宿主相位为 `preparing` 且存在任一进度证据时提升；
 * - `idle` / `working` 原样返回（**不得**把 idle 提升为 working；反事实见 r5 测试）。
 */
export const refineRootPhase = (phase: RootPhase, evidence?: ProgressEvidence): RootPhase =>
  phase === 'preparing' && hasProgressEvidence(evidence) ? 'working' : phase

/** 相位文案（根标签 / 入口 chip 同源）。 */
export const rootPhaseLabel = (phase: RootPhase): '准备中' | '运行中' | '集群树' => {
  switch (phase) {
    case 'preparing':
      return '准备中'
    case 'working':
      return '运行中'
    case 'idle':
    default:
      return '集群树'
  }
}

/**
 * @deprecated 2026-11-02 r4：③-01 已改为**根立方体** preparing 呼吸
 * （`data-r9-root-breathing`，见 `CubeNode.tsx`）；入口 chip 呼吸**唯一**由
 * `clusterActivity` 决定，**不得再接线本函数**。
 *
 * 保留仅为历史导出兼容（r3b 交付态原文行为不变），当前**无消费者**。
 * 回滚理由与设计正本引文见 `.trae/documents/20261102_模块12_CPV根立方体呼吸修正.md §六`。
 *
 * 原文保真（r3 语义）：
 * - 「沿用 F5 唯一活动源 `active`（`clusterActivity` 结果），**不改**其对 running
 *   子会话的判定；仅在根相位 `preparing` 期间叠加呼吸（设计：preparing = 主反馈）。」
 * - `idle` / `working` 的既有呼吸语义保持不变（是否呼吸仍只由 `active` 决定）。
 */
export const deriveEntryBreathing = (active: boolean, phase?: RootPhase): boolean =>
  active === true || phase === 'preparing'


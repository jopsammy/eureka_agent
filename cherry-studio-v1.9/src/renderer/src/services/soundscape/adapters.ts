/**
 * f35 event adapters (W4-P4 路 D3/D5).
 *
 * Adapters are read-only observers: they subscribe to existing Redux slices
 * and DOM anchors. No product trigger file is modified, so the cherry write
 * surface stays limited to the f35 token list.
 *
 * root_pacing (P-12) is now wired (f35 2026-11-09): F34-E publishes a
 * `notification` U6 signal with `payload.kind === 'root_pacing'` after a
 * successful root repacing; the bridge forwards it as `u6_signal.v2.published`
 * and it lands in the renderer `u6Signal.notifications` bucket. This adapter
 * reads that bucket (kind-gated, no toast because the signal carries no
 * `content`). The bridge route is additive; no existing U6 semantics change.
 */
import { isBulkWritePhase, onSoundscapeAction } from './actionBus'
import type { SoundBridge } from './bridge'
import { BurstAggregator } from './policy'
import type { SoundEventId } from './types'

const IDE_REF_DRAG_MIME = 'application/x-ide-ref'
const ERROR_SUPPRESS_MS = 1_500
const DENY_WINDOW_MS = 2_000
const BURST_WINDOW_MS = 500

type AnyRecord = Record<string, any>

export interface StoreLike {
  getState: () => AnyRecord
  subscribe: (listener: () => void) => () => void
}

interface AdapterOptions {
  now?: () => number
  doc?: Document
  win?: Window
}

interface Snapshot {
  madokaEnabled: boolean
  phase: string
  questionIds: string[]
  awaitingIds: string[]
  notificationIds: string[]
  decisions: Record<string, boolean>
  permissionStatus: Record<string, string>
  topicIds: Record<string, string[]>
  loading: Record<string, boolean>
  messages: Record<string, { role?: string; id?: string }>
  blocks: Record<string, { status?: string; type?: string; messageId?: string }>
}

function takeSnapshot(state: AnyRecord): Snapshot {
  const entities = state?.messages?.entities ?? {}
  const messages: Snapshot['messages'] = {}
  for (const [id, message] of Object.entries(entities as AnyRecord)) {
    const rec = message as AnyRecord
    messages[id] = { role: rec.role, id: rec.id }
  }
  const blocks: Snapshot['blocks'] = {}
  for (const [id, block] of Object.entries((state?.messageBlocks?.entities ?? {}) as AnyRecord)) {
    const rec = block as AnyRecord
    blocks[id] = { status: rec.status, type: rec.type, messageId: rec.messageId }
  }
  const decisions: Snapshot['decisions'] = {}
  for (const [qid, entry] of Object.entries((state?.u6Adjudication?.byQuestionId ?? {}) as AnyRecord)) {
    decisions[qid] = Boolean((entry as AnyRecord)?.decision)
  }
  const permissionStatus: Snapshot['permissionStatus'] = {}
  for (const [rid, entry] of Object.entries((state?.toolPermissions?.requests ?? {}) as AnyRecord)) {
    permissionStatus[rid] = String((entry as AnyRecord)?.status ?? '')
  }
  const topicIds: Snapshot['topicIds'] = {}
  for (const [topic, ids] of Object.entries((state?.messages?.messageIdsByTopic ?? {}) as AnyRecord)) {
    topicIds[topic] = Array.isArray(ids) ? ids.map(String) : []
  }
  const loading: Snapshot['loading'] = {}
  for (const [topic, value] of Object.entries((state?.messages?.loadingByTopic ?? {}) as AnyRecord)) {
    loading[topic] = value === true
  }
  return {
    madokaEnabled: state?.settings?.madokaEnabled === true,
    phase: String(state?.runtime?.madoka?.phase ?? 'idle'),
    questionIds: Array.isArray(state?.u6Signal?.questionCards) ? state.u6Signal.questionCards.map(String) : [],
    awaitingIds: Array.isArray(state?.u6Signal?.awaitingHuman) ? state.u6Signal.awaitingHuman.map(String) : [],
    notificationIds: Array.isArray(state?.u6Signal?.notifications) ? state.u6Signal.notifications.map(String) : [],
    decisions,
    permissionStatus,
    topicIds,
    loading,
    messages,
    blocks
  }
}

const isTerminalSubagent = (status: string | undefined): boolean =>
  status === 'done' || status === 'failed' || status === 'cancelled'

export function installSoundscapeAdapters(store: StoreLike, bridge: SoundBridge, options?: AdapterOptions): () => void {
  const now = options?.now ?? (() => Date.now())
  const doc = options?.doc ?? (typeof document !== 'undefined' ? document : undefined)
  const win = options?.win ?? (typeof window !== 'undefined' ? window : undefined)
  const installedAt = now()
  const isFreshSignal = (signalId: string, state: AnyRecord): boolean => {
    const signal = state?.u6Signal?.bySignalId?.[signalId]
    const createdAt = typeof signal?.created_at === 'string' ? Date.parse(signal.created_at) : NaN
    if (!Number.isFinite(createdAt)) return true
    // Replayed signals on reload carry their original created_at; they are not
    // new arrivals and must not chime again.
    return createdAt >= installedAt - 2_000
  }

  let prev = takeSnapshot(store.getState())
  let prevSoundscape = store.getState()?.settings?.soundscape
  const inflightTopics = new Set<string>()
  let recentErrorAt = Number.NEGATIVE_INFINITY
  let recentAbortAt = Number.NEGATIVE_INFINITY
  let recentDenyAt = Number.NEGATIVE_INFINITY
  const subagentBurst = new BurstAggregator(BURST_WINDOW_MS, { now })

  bridge.setContext({
    madokaEnabled: prev.madokaEnabled,
    phase: prev.phase,
    focused: typeof doc?.hasFocus === 'function' ? doc.hasFocus() : true
  })
  bridge.syncFromStore(store.getState())

  const emit = (id: SoundEventId, dedupeKey?: string): void => {
    bridge.setContext({
      madokaEnabled: bridgeContext().madokaEnabled,
      phase: bridgeContext().phase,
      focused: typeof doc?.hasFocus === 'function' ? doc.hasFocus() : true
    })
    void bridge.play(id, { dedupeKey })
  }
  const bridgeContext = (): { madokaEnabled: boolean; phase: string } => {
    const state = store.getState()
    return {
      madokaEnabled: state?.settings?.madokaEnabled === true,
      phase: String(state?.runtime?.madoka?.phase ?? 'idle')
    }
  }

  // O-03 uses the exact addMessage action (history loads use messagesReceived,
  // so they can never produce a false "send" chime).
  const unsubscribeAction = onSoundscapeAction((action) => {
    if (action?.type !== 'newMessages/addMessage') return
    const message = action.payload?.message
    const topicId = action.payload?.topicId
    if (message?.role !== 'user' || typeof topicId !== 'string') return
    inflightTopics.add(topicId)
    emit('message_send', `send:${message.id}`)
  })

  const onStoreChange = (): void => {
    const state = store.getState()
    const next = takeSnapshot(state)
    bridge.setContext({
      madokaEnabled: next.madokaEnabled,
      phase: next.phase,
      focused: typeof doc?.hasFocus === 'function' ? doc.hasFocus() : true
    })

    if (state?.settings?.soundscape !== prevSoundscape) {
      prevSoundscape = state?.settings?.soundscape
      bridge.syncFromStore(state)
    }

    // History hydration (bulk message/block replace) is not a live event:
    // never chime for terminal/error blocks that merely appear from storage.
    if (isBulkWritePhase()) {
      prev = next
      return
    }

    if (next.phase !== prev.phase) {
      if (next.phase === 'engaging') emit('madoka_engage', 'madoka:engage')
      else if (next.phase === 'leaving') emit('madoka_disengage', 'madoka:disengage')
    }

    const prevQuestions = new Set(prev.questionIds)
    for (const signalId of next.questionIds) {
      if (prevQuestions.has(signalId)) continue
      if (!isFreshSignal(signalId, state)) continue
      // U6 question_card payload.source splits the two semantics:
      // permission_ask = 提问/请示（需回应）; governance_submission (or absent)
      // = 提呈裁决。Same signal_id => same dedupe key, so it can never double.
      const source = state?.u6Signal?.bySignalId?.[signalId]?.payload?.source
      if (source === 'permission_ask') {
        emit('question_asked', `question:${signalId}`)
      } else {
        emit('decision_required', `question:${signalId}`)
      }
    }

    const prevAwaiting = new Set(prev.awaitingIds)
    for (const signalId of next.awaitingIds) {
      if (prevAwaiting.has(signalId)) continue
      if (signalId.startsWith('awaiting-recovered:')) continue
      if (!isFreshSignal(signalId, state)) continue
      emit('awaiting_elsewhere', `awaiting:${signalId}`)
    }

    // f35: root repacing notifications (kind-gated; other notifications are
    // ignored here — U6SignalPresenter owns their toast presentation).
    const prevNotifications = new Set(prev.notificationIds)
    for (const signalId of next.notificationIds) {
      if (prevNotifications.has(signalId)) continue
      if (!isFreshSignal(signalId, state)) continue
      const payload = state?.u6Signal?.bySignalId?.[signalId]?.payload
      if (payload?.kind !== 'root_pacing') continue
      emit('root_pacing', `root-pacing:${signalId}`)
    }

    for (const [qid, decided] of Object.entries(next.decisions)) {
      if (decided && !prev.decisions[qid]) emit('decision_submitted', `decision:${qid}`)
    }

    for (const [rid, status] of Object.entries(next.permissionStatus)) {
      const before = prev.permissionStatus[rid]
      if (status === before) continue
      if (status === 'submitting-allow') {
        emit('tool_permission_granted', `permission:${rid}`)
      } else if (status === 'submitting-deny') {
        recentDenyAt = now()
        emit('tool_permission_denied', `permission:${rid}`)
      }
    }

    // Turn completion only for topics with an observed user send, and not
    // immediately after an error/abort (abort must not chime "complete").
    for (const [topic, isLoading] of Object.entries(next.loading)) {
      if (prev.loading[topic] === true && isLoading === false && inflightTopics.has(topic)) {
        inflightTopics.delete(topic)
        const recentTrouble = now() - Math.max(recentErrorAt, recentAbortAt) < ERROR_SUPPRESS_MS
        if (!recentTrouble) {
          const ids = next.topicIds[topic] ?? []
          emit('turn_complete', `turn:${topic}:${ids[ids.length - 1] ?? 'unknown'}`)
        }
      }
    }

    for (const [blockId, block] of Object.entries(next.blocks)) {
      const before = prev.blocks[blockId]
      if (before && before.status === block.status) continue
      if (block.status === 'paused') {
        recentAbortAt = now()
        continue
      }
      if (block.type === 'tool' && block.status === 'error') {
        const chatbox = !next.madokaEnabled && next.phase === 'idle'
        if (chatbox) {
          // D5: chatbox tool errors fold into the single "寮傚父" semantic (P-04 asset).
          emit('turn_failed', `chatbox-tool:${blockId}`)
        } else {
          const rejected = now() - recentDenyAt < DENY_WINDOW_MS
          emit(rejected ? 'tool_rejected' : 'tool_failed', `tool:${blockId}`)
        }
        recentErrorAt = now()
        continue
      }
      if (block.type === 'error' && block.status === 'error') {
        recentErrorAt = now()
        emit('turn_failed', `stream:${block.messageId ?? 'unknown'}:${blockId}`)
        continue
      }
      if (block.type === 'subagent' && isTerminalSubagent(block.status) && before && !isTerminalSubagent(before.status)) {
        const token = subagentBurst.push('subagent-batch')
        if (token.flush) emit('subagent_terminal', token.dedupeKey)
      }
    }

    prev = next
  }

  const unsubscribe = store.subscribe(onStoreChange)

  const disposers: Array<() => void> = []

  if (win) {
    const hasIdeMime = (event: DragEvent): boolean =>
      Array.from(event.dataTransfer?.types ?? []).includes(IDE_REF_DRAG_MIME)
    const onDragStart = (event: DragEvent): void => {
      if (hasIdeMime(event)) emit('ide_drag_start')
    }
    const onDrop = (event: DragEvent): void => {
      if (hasIdeMime(event)) emit('ide_ref_dropped')
    }
    win.addEventListener('dragstart', onDragStart)
    win.addEventListener('drop', onDrop)
    disposers.push(() => {
      win.removeEventListener('dragstart', onDragStart)
      win.removeEventListener('drop', onDrop)
    })
  }

  if (doc) {
    const onClick = (event: Event): void => {
      const target = event.target as Element | null
      if (!target || typeof target.closest !== 'function') return
      if (target.closest('[data-testid="ide-panel-toggle"],[data-testid="ide-panel-width-stage"]')) {
        emit('ide_panel_toggle')
      }
    }
    doc.addEventListener('click', onClick, true)
    disposers.push(() => doc.removeEventListener('click', onClick, true))

    let recoveryPresent = Boolean(doc.querySelector('[data-recovery-bar]'))
    let bringupSeen = Boolean(doc.querySelector('[data-blackbox="bringup"]'))
    const observer = new MutationObserver(() => {
      const recoveryNow = Boolean(doc.querySelector('[data-recovery-bar]'))
      if (recoveryNow && !recoveryPresent) emit('connection_lost', 'conn:lost')
      if (!recoveryNow && recoveryPresent) emit('connection_restored', 'conn:restored')
      recoveryPresent = recoveryNow

      const bringupNow = Boolean(doc.querySelector('[data-blackbox="bringup"]'))
      if (!bringupSeen && bringupNow) bringupSeen = true
      else if (bringupSeen && !bringupNow) {
        bringupSeen = false
        emit('bringup_done', 'bringup:startup')
      }
    })
    observer.observe(doc.documentElement, { childList: true, subtree: true })
    disposers.push(() => observer.disconnect())
  }

  // toast.success is the single O-09 success outlet. Window may be populated
  // shortly after store creation, so retry is bounded (20 脳 250ms) and never
  // becomes a long-running poll.
  let restoreToast: (() => void) | null = null
  let toastAttempts = 0
  let toastTimer: ReturnType<typeof setTimeout> | null = null
  const wrapToast = (): void => {
    const toast = (win as any)?.toast
    if (toast && typeof toast.success === 'function') {
      const original = toast.success
      toast.success = (...args: any[]) => {
        emit('action_success')
        return original.apply(toast, args)
      }
      restoreToast = () => {
        toast.success = original
      }
      return
    }
    if (toastAttempts++ >= 20) return
    toastTimer = setTimeout(wrapToast, 250)
  }
  wrapToast()
  disposers.push(() => {
    if (toastTimer) clearTimeout(toastTimer)
    restoreToast?.()
  })

  return () => {
    unsubscribe()
    unsubscribeAction()
    for (const dispose of disposers) {
      try {
        dispose()
      } catch {
        // ignore
      }
    }
    subagentBurst.reset()
  }
}


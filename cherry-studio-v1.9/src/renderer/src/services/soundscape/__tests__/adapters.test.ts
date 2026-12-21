import { describe, expect, it } from 'vitest'

import { observeSoundscapeAction } from '../actionBus'
import { installSoundscapeAdapters } from '../adapters'
import { SoundBridge } from '../bridge'
import { createDefaultSoundscapeSettings } from '../settings'

class FakeParam {
  value = 1
  setValueAtTime(value: number): void {
    this.value = value
  }
  linearRampToValueAtTime(value: number): void {
    this.value = value
  }
}
class FakeGain {
  gain = new FakeParam()
  connect(): void {}
}
class FakeSource {
  buffer: any
  connect(): void {}
  start(): void {}
  stop(): void {}
  addEventListener(): void {}
}
class FakeContext {
  state = 'running'
  currentTime = 0
  destination = {}
  createBufferSource(): FakeSource {
    return new FakeSource()
  }
  createGain(): FakeGain {
    return new FakeGain()
  }
  async decodeAudioData(): Promise<object> {
    return {}
  }
  async resume(): Promise<void> {}
}

const makeState = () => ({
  settings: { madokaEnabled: true, soundscape: createDefaultSoundscapeSettings() },
  runtime: { madoka: { phase: 'idle' } },
  messages: { entities: {}, messageIdsByTopic: {}, loadingByTopic: {} },
  messageBlocks: { entities: {} },
  u6Signal: {
    questionCards: [] as string[],
    awaitingHuman: [] as string[],
    notifications: [] as string[],
    bySignalId: {} as Record<string, any>
  },
  u6Adjudication: { byQuestionId: {} },
  toolPermissions: { requests: {} }
})

describe('f35 adapters (read-only observers)', () => {
  it('emits on Madoka phase transitions and new question cards', async () => {
    const state = makeState()
    const listeners: Array<() => void> = []
    const store = {
      getState: () => state,
      subscribe: (fn: () => void) => {
        listeners.push(fn)
        return () => {}
      }
    }
    let clock = 1_000
    const bridge = new SoundBridge({
      now: () => clock,
      createContext: () => new FakeContext(),
      fetchArrayBuffer: async () => new ArrayBuffer(8),
      contextProvider: () => ({ madokaEnabled: true, phase: 'idle', focused: true })
    })
    const dispose = installSoundscapeAdapters(store, bridge, { now: () => clock, doc: document, win: window })
    try {
      state.runtime.madoka.phase = 'engaging'
      listeners.forEach((fn) => fn())
      await Promise.resolve()
      await Promise.resolve()
      expect(bridge.getLog().some((e) => e.id === 'madoka_engage' && e.decision === 'played')).toBe(true)

      clock += 1_000
      state.u6Signal.questionCards = ['sig_1']
      listeners.forEach((fn) => fn())
      await Promise.resolve()
      await Promise.resolve()
      expect(bridge.getLog().some((e) => e.id === 'decision_required')).toBe(true)
    } finally {
      dispose()
    }
  })

  it('maps permission_ask question cards to question_asked only (idempotent)', async () => {
    const state = makeState()
    const listeners: Array<() => void> = []
    const store = {
      getState: () => state,
      subscribe: (fn: () => void) => {
        listeners.push(fn)
        return () => {}
      }
    }
    let clock = 20_000
    const bridge = new SoundBridge({
      now: () => clock,
      createContext: () => new FakeContext(),
      fetchArrayBuffer: async () => new ArrayBuffer(8),
      contextProvider: () => ({ madokaEnabled: true, phase: 'idle', focused: true })
    })
    const dispose = installSoundscapeAdapters(store, bridge, { now: () => clock, doc: document, win: window })
    try {
      state.u6Signal.bySignalId.sig_perm = { payload: { source: 'permission_ask' } }
      state.u6Signal.questionCards = ['sig_perm']
      listeners.forEach((fn) => fn())
      await Promise.resolve()
      await Promise.resolve()
      expect(bridge.getLog().filter((e) => e.id === 'question_asked' && e.decision === 'played')).toHaveLength(1)
      expect(bridge.getLog().some((e) => e.id === 'decision_required')).toBe(false)

      // Same signal_id observed again: prev question set / fresh gate => no double chime.
      listeners.forEach((fn) => fn())
      await Promise.resolve()
      await Promise.resolve()
      expect(bridge.getLog().filter((e) => e.id === 'question_asked')).toHaveLength(1)
    } finally {
      dispose()
    }
  })

  it('maps governance_submission (and absent source) question cards to decision_required', async () => {
    const state = makeState()
    const listeners: Array<() => void> = []
    const store = {
      getState: () => state,
      subscribe: (fn: () => void) => {
        listeners.push(fn)
        return () => {}
      }
    }
    let clock = 30_000
    const bridge = new SoundBridge({
      now: () => clock,
      createContext: () => new FakeContext(),
      fetchArrayBuffer: async () => new ArrayBuffer(8),
      contextProvider: () => ({ madokaEnabled: true, phase: 'idle', focused: true })
    })
    const dispose = installSoundscapeAdapters(store, bridge, { now: () => clock, doc: document, win: window })
    try {
      state.u6Signal.bySignalId.sig_gov = { payload: { source: 'governance_submission' } }
      state.u6Signal.questionCards = ['sig_gov']
      listeners.forEach((fn) => fn())
      await Promise.resolve()
      await Promise.resolve()
      expect(bridge.getLog().some((e) => e.id === 'decision_required' && e.dedupeKey === 'question:sig_gov')).toBe(true)
      expect(bridge.getLog().some((e) => e.id === 'question_asked')).toBe(false)

      // Absent payload.source = governance/decision default.
      clock += 2_000
      state.u6Signal.questionCards = ['sig_gov', 'sig_nosrc']
      listeners.forEach((fn) => fn())
      await Promise.resolve()
      await Promise.resolve()
      expect(bridge.getLog().some((e) => e.id === 'decision_required' && e.dedupeKey === 'question:sig_nosrc')).toBe(true)
      expect(bridge.getLog().some((e) => e.id === 'question_asked')).toBe(false)
    } finally {
      dispose()
    }
  })

  it('emits root_pacing once for a root_pacing notification only (kind-gated, idempotent)', async () => {
    const state = makeState()
    const listeners: Array<() => void> = []
    const store = {
      getState: () => state,
      subscribe: (fn: () => void) => {
        listeners.push(fn)
        return () => {}
      }
    }
    let clock = 40_000
    const bridge = new SoundBridge({
      now: () => clock,
      createContext: () => new FakeContext(),
      fetchArrayBuffer: async () => new ArrayBuffer(8),
      contextProvider: () => ({ madokaEnabled: true, phase: 'idle', focused: true })
    })
    const dispose = installSoundscapeAdapters(store, bridge, { now: () => clock, doc: document, win: window })
    try {
      // A notification that is NOT root_pacing must never chime here.
      state.u6Signal.bySignalId.sig_other = {
        created_at: new Date(clock).toISOString(),
        payload: { kind: 'other_notification' }
      }
      state.u6Signal.notifications = ['sig_other']
      listeners.forEach((fn) => fn())
      await Promise.resolve()
      await Promise.resolve()
      expect(bridge.getLog().some((e) => e.id === 'root_pacing')).toBe(false)

      // A root_pacing notification chimes exactly once.
      clock += 1_000
      state.u6Signal.bySignalId.sig_rp = {
        created_at: new Date(clock).toISOString(),
        payload: { kind: 'root_pacing', attempt: 1, root_session_id: 'ses_root' }
      }
      state.u6Signal.notifications = ['sig_other', 'sig_rp']
      listeners.forEach((fn) => fn())
      await Promise.resolve()
      await Promise.resolve()
      const played = bridge.getLog().filter((e) => e.id === 'root_pacing' && e.decision === 'played')
      expect(played).toHaveLength(1)
      expect(played[0].dedupeKey).toBe('root-pacing:sig_rp')

      // Same signal observed again: no double chime.
      listeners.forEach((fn) => fn())
      await Promise.resolve()
      await Promise.resolve()
      expect(bridge.getLog().filter((e) => e.id === 'root_pacing')).toHaveLength(1)
    } finally {
      dispose()
    }
  })

  it('ignores replayed root_pacing notifications (created_at older than install)', async () => {
    const state = makeState()
    const listeners: Array<() => void> = []
    const store = {
      getState: () => state,
      subscribe: (fn: () => void) => {
        listeners.push(fn)
        return () => {}
      }
    }
    let clock = 60_000
    const bridge = new SoundBridge({
      now: () => clock,
      createContext: () => new FakeContext(),
      fetchArrayBuffer: async () => new ArrayBuffer(8),
      contextProvider: () => ({ madokaEnabled: true, phase: 'idle', focused: true })
    })
    const dispose = installSoundscapeAdapters(store, bridge, { now: () => clock, doc: document, win: window })
    try {
      // Replayed after reload: createdAt predates install window => not fresh.
      state.u6Signal.bySignalId.sig_old = {
        created_at: new Date(clock - 30_000).toISOString(),
        payload: { kind: 'root_pacing', attempt: 1 }
      }
      state.u6Signal.notifications = ['sig_old']
      listeners.forEach((fn) => fn())
      await Promise.resolve()
      await Promise.resolve()
      expect(bridge.getLog().some((e) => e.id === 'root_pacing')).toBe(false)
    } finally {
      dispose()
    }
  })

  it('maps new user messages to send and loading end to turn_complete', async () => {
    const state = makeState()
    const listeners: Array<() => void> = []
    const store = {
      getState: () => state,
      subscribe: (fn: () => void) => {
        listeners.push(fn)
        return () => {}
      }
    }
    let clock = 10_000
    const bridge = new SoundBridge({
      now: () => clock,
      createContext: () => new FakeContext(),
      fetchArrayBuffer: async () => new ArrayBuffer(8),
      contextProvider: () => ({ madokaEnabled: true, phase: 'idle', focused: true })
    })
    const dispose = installSoundscapeAdapters(store, bridge, { now: () => clock, doc: document, win: window })
    try {
      state.messages.loadingByTopic = { t1: true }
      listeners.forEach((fn) => fn())

      state.messages.entities = { m1: { id: 'm1', role: 'user' } }
      state.messages.messageIdsByTopic = { t1: ['m1'] }
      observeSoundscapeAction({
        type: 'newMessages/addMessage',
        payload: { topicId: 't1', message: { id: 'm1', role: 'user' } }
      })
      await Promise.resolve()
      await Promise.resolve()
      expect(bridge.getLog().some((e) => e.id === 'message_send')).toBe(true)

      clock += 1_000
      state.messages.loadingByTopic = { t1: false }
      listeners.forEach((fn) => fn())
      await Promise.resolve()
      await Promise.resolve()
      expect(bridge.getLog().some((e) => e.id === 'turn_complete')).toBe(true)
    } finally {
      dispose()
    }
  })
})


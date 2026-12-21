/**
 * f35 soundscape types (W4-P4).
 *
 * Single vocabulary for the 22 playable sound IDs and the settings contract.
 * Runtime is Web Audio only; pytheory is a build-time asset generator.
 */

export const SOUND_EVENT_IDS = [
  'madoka_engage',
  'madoka_disengage',
  'message_send',
  'ide_ref_dropped',
  'ide_drag_start',
  'ide_panel_toggle',
  'decision_submitted',
  'tool_permission_granted',
  'tool_permission_denied',
  'action_success',
  'turn_complete',
  'decision_required',
  'question_asked',
  'tool_rejected',
  'tool_failed',
  'turn_failed',
  'connection_lost',
  'connection_restored',
  'subagent_terminal',
  'bringup_done',
  'awaiting_elsewhere',
  'root_pacing'
] as const

export type SoundEventId = (typeof SOUND_EVENT_IDS)[number]

export const INVENTORY_IDS = [
  'O-01',
  'O-02',
  'O-03',
  'O-04',
  'O-05',
  'O-06',
  'O-07',
  'O-08',
  'O-09',
  'P-01',
  'P-02',
  'P-02Q',
  'P-03',
  'P-04',
  'P-05',
  'P-06',
  'P-07',
  'P-08',
  'P-12'
] as const

export type InventoryId = (typeof INVENTORY_IDS)[number]

export type SoundClass = 'operation' | 'notification' | 'error'

export type SoundPriority = 'P0' | 'P1' | 'P2' | 'P3'

export type SoundscapeFocusPolicy = 'always' | 'unfocused-only-for-notification'

export type ChatboxSoundSemantic = 'turn_complete' | 'error'

export interface SoundLevel {
  enabled: boolean
  gain: number
}

export interface SoundscapeSettings {
  version: 2
  enabled: boolean
  masterVolume: number
  classes: Record<SoundClass, SoundLevel>
  events: Record<SoundEventId, SoundLevel>
  focusPolicy: SoundscapeFocusPolicy
  chatbox: {
    enabled: boolean
    masterVolume: number
    events: Record<ChatboxSoundSemantic, SoundLevel>
  }
}

export type SoundDecision =
  | 'played'
  | 'suppressed:cooldown'
  | 'suppressed:muted'
  | 'suppressed:layer'
  | 'suppressed:focus'
  | 'error'

export interface SoundLogEntry {
  id: SoundEventId
  inventoryId: InventoryId
  dedupeKey?: string
  at: number
  decision: SoundDecision
  preview?: boolean
}

export interface SoundGateSnapshot {
  enabled: boolean
  masterVolume: number
  classGain: number
  eventGain: number
  contextState: string
  focusPolicy: SoundscapeFocusPolicy
  madokaEnabled: boolean
  phase: string
}

export interface SoundscapeContext {
  madokaEnabled: boolean
  phase: string
  focused: boolean
}

export interface SoundMeta {
  id: SoundEventId
  inventoryId: InventoryId
  semantic: string
  className: SoundClass
  priority: SoundPriority
  asset: string
  /** Text used by the settings panel (Chinese literal; no i18n token consumed). */
  label: string
  /** When set, this sound is one of the two chatbox basic-feedback sounds. */
  chatbox?: ChatboxSoundSemantic
}

/**
 * f35 action observation bus.
 *
 * A tiny Redux middleware forwards dispatched actions here. It lets the
 * soundscape adapters observe exact actions (e.g. user message insertion)
 * without editing the product trigger files and without the false positives
 * of state-diff history loads.
 */
import type { Middleware } from '@reduxjs/toolkit'

export interface ObservedAction {
  type?: string
  payload?: any
}

type Listener = (action: ObservedAction) => void

const listeners = new Set<Listener>()

const BULK_WRITE_TYPES = new Set(['messageBlocks/upsertManyBlocks', 'newMessages/messagesReceived'])
let bulkDepth = 0

/** True while a bulk history replace/load is being reduced. */
export function isBulkWritePhase(): boolean {
  return bulkDepth > 0
}

export function onSoundscapeAction(listener: Listener): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function observeSoundscapeAction(action: ObservedAction): void {
  for (const listener of listeners) {
    try {
      listener(action)
    } catch {
      // observer failure must never affect dispatch
    }
  }
}

// Redux middleware is `storeAPI => next => action`; the factory must return that
// three-layer shape (a 2-layer fn makes the first dispatch throw `next is not a function`).
export const soundscapeActionMiddleware = (): Middleware => () => (next) => (action) => {
  const typed = action as ObservedAction
  const isBulk = typeof typed?.type === 'string' && BULK_WRITE_TYPES.has(typed.type)
  if (isBulk) bulkDepth += 1
  try {
    return next(action)
  } finally {
    if (isBulk) bulkDepth -= 1
    if (typed && typeof typed.type === 'string') observeSoundscapeAction(typed)
  }
}

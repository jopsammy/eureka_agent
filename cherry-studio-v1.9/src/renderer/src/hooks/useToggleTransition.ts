/**
 * useToggleTransition —— 通用拨动过渡控制器（f26 WP4；三档 + 两态共用）。
 *
 * 定位：`EurekaToggle` 的**同一条拨动机制**的状态位扩展——两态（chatbox|eureka）与
 * 多档（sage|command|council|madness = 贤者|指挥|指挥·议会|疯狂，对应 U7 契约键
 * 常规档|指挥档|指挥·议会档|狂奔档）共用本控制器与同一组件，**不存在第二套开关**。
 *
 * 分层（便于 jsdom 纯逻辑测试）：
 * - 纯函数层：`TIER_ORDER` / `nextTier` / `tierIndex` / `isLocked` / `deriveTierVisual` / `rollbackTarget`
 * - hook 层：`useToggleTransition`（useState/useRef/useCallback + setTimeout，卸载清理）
 *
 * 与 `components/Eureka/madokaCore.ts` 的关系：**单向依赖的延续，不反向侵入**。
 * madokaCore 仅覆盖两态（deriveVisual/decideToggle），三态判定在本文件内实现；
 * madokaCore **保持只读**（本文件不 import 它，也不复制其业务判定）。
 *
 * 语义约定：
 * - 过渡中态锁定（`isLocked`）→ `select` no-op，防双击/防竞态。
 * - `onCommit` 抛错（或返回 rejected Promise）→ 回到前档 + 进入 `error` 相位。
 */
import { useCallback, useEffect, useRef, useState } from 'react'

/** 拨动形态：两态 = 启闭；三态 = 三档。 */
export type ToggleMode = 'two' | 'three'

/** 四档取值（固定顺序：贤者 | 指挥 | 指挥·议会 | 疯狂）。 */
export type TierValue = 'sage' | 'command' | 'council' | 'madness'

/** 统一状态位：三档 + 两态启闭共用同一 `value` 位。 */
export type Tier = TierValue | 'chatbox' | 'eureka'

/** 相位规格（相位集合 + 各相位锁定时长；可注入以复用两态/三态）。 */
export interface TransitionSpec {
  phases: readonly string[]
  lockMs: Partial<Record<string, number>>
}

/** 四档固定顺序：贤者 | 指挥 | 指挥·议会 | 疯狂（U7 契约键 常规档 | 指挥档 | 指挥·议会档 | 狂奔档）。 */
export const TIER_ORDER: readonly TierValue[] = ['sage', 'command', 'council', 'madness']

/** 两态过渡相位（与 madokaCore.MADOKA_TRANSITION_PHASES 同集合；此处独立定义避免反向依赖）。 */
export const TWO_STATE_PHASES: readonly string[] = [
  'engaging',
  'arriving',
  'leaving',
  'searching',
  'to-chatbox',
  'error'
]

/** 三态过渡相位（只有「切换中」与「失败」两种瞬态）。 */
export const THREE_STATE_PHASES: readonly string[] = ['switching', 'error']

/** 两态/三态相位并集（`isLocked` 缺省锁定集合）。 */
export const LOCK_PHASES: readonly string[] = [
  'engaging',
  'arriving',
  'leaving',
  'searching',
  'to-chatbox',
  'switching',
  'error'
]

/** 缺省锁定窗口（未在 spec.lockMs 中显式给出时）。 */
export const DEFAULT_LOCK_MS = 600
/** 缺省失败回弹窗口（error → idle）。 */
export const DEFAULT_ERROR_MS = 900

/** 两态缺省相位规格（时序参照 useMadokaMode 的 S0~S3 / R1~R3 基准）。 */
export const TWO_STATE_SPEC: TransitionSpec = {
  phases: TWO_STATE_PHASES,
  lockMs: {
    engaging: 900,
    arriving: 1050,
    leaving: 520,
    searching: 2540,
    'to-chatbox': 700,
    error: 1300
  }
}

/** 三态缺省相位规格。 */
export const THREE_STATE_SPEC: TransitionSpec = {
  phases: THREE_STATE_PHASES,
  lockMs: { switching: 420, error: 900 }
}

/** 档位下标（0=贤者 / 1=指挥 / 2=指挥·议会 / 3=疯狂）。非法档位直接抛错（防静默漂移）。 */
export function tierIndex(t: TierValue): number {
  const i = TIER_ORDER.indexOf(t)
  if (i < 0) throw new Error(`[useToggleTransition] 非法档位: ${String(t)}`)
  return i
}

/**
 * 环形推进一档。
 * direction=1 → 贤者→指挥→疯狂→贤者；direction=-1 → 贤者→疯狂→指挥→贤者。
 */
export function nextTier(current: TierValue, direction: 1 | -1): TierValue {
  const len = TIER_ORDER.length
  const i = (tierIndex(current) + direction + len) % len
  return TIER_ORDER[i]
}

/** 相位是否处于过渡锁定中（缺省 = 两态/三态全部过渡相位；`idle` 不锁定）。 */
export function isLocked(phase: string, phases: readonly string[] = LOCK_PHASES): boolean {
  return phases.includes(phase)
}

/**
 * 由（状态位, 相位）推导视觉形态。
 * 静息（idle）→ 状态位本身（sage|command|madness|chatbox|eureka）；过渡 → 相位名。
 * 与 madokaCore.deriveVisual 同构（后者两态专用、本函数不替代它）。
 */
export function deriveTierVisual(value: Tier, phase: string): string {
  if (phase === 'idle') return value
  return phase
}

/**
 * 回滚目标：取有序档位中 index 位置（环形归一）的档位。
 * 调用方传入「未提交前的档位下标」——提交失败即回该档。
 * 空序列抛错（无前档可回）。
 */
export function rollbackTarget(states: readonly TierValue[], index: number): TierValue {
  const len = states.length
  if (len === 0) throw new Error('[useToggleTransition] rollbackTarget: states 不能为空')
  return states[((index % len) + len) % len]
}

/** 把任意状态位归一到三档序列内的档位（非档位值时落到序列首档）。 */
function normalizeTier(value: Tier, states: readonly TierValue[]): TierValue {
  return (states as readonly Tier[]).includes(value) ? (value as TierValue) : states[0]
}

export interface UseToggleTransitionOptions {
  /** 拨动形态 */
  mode: ToggleMode
  /** 初始状态位（两态缺省 chatbox / 三态缺省首档） */
  initialValue?: Tier
  /** 三档序列（缺省 TIER_ORDER；可注入以支持自定义档位序） */
  states?: readonly TierValue[]
  /** 相位规格（缺省按 mode 取 TWO_STATE_SPEC / THREE_STATE_SPEC） */
  spec?: TransitionSpec
  /** 提交回调（持久化/落位）；抛错 → 回滚前档 + error 相位 */
  onCommit?: (next: Tier, prev: Tier) => void | Promise<void>
  /** 过渡结束回调（回到 idle 时） */
  onSettled?: (value: Tier) => void
}

export interface UseToggleTransitionResult {
  /** 当前状态位 */
  value: Tier
  /** 当前相位（idle 为静息） */
  phase: string
  /** 是否处于过渡锁定中（= isLocked(phase)） */
  locked: boolean
  /** 前进/后退一档（两态忽略 direction，直接翻转）；返回本次落定的状态位 */
  select: (direction?: 1 | -1) => Tier
  /** 手动回滚到上一次提交前的档位 */
  rollback: () => Tier
  /**
   * 外部同步状态位（不触发过渡/提交）。用于启动时从桥回读真实档位后校正 UI。
   * 过渡锁定中忽略（避免与在飞切换打架）。
   */
  sync: (next: Tier) => void
}

/**
 * 通用拨动过渡 hook（两态/三态共用同一条机制）。
 * 注意：相位锁定时长由 `spec.lockMs` 决定，定时器在卸载时统一清理。
 */
export function useToggleTransition(opts: UseToggleTransitionOptions): UseToggleTransitionResult {
  const { mode, initialValue, onCommit, onSettled } = opts
  const states = opts.states && opts.states.length > 0 ? opts.states : TIER_ORDER
  const spec = opts.spec ?? (mode === 'three' ? THREE_STATE_SPEC : TWO_STATE_SPEC)
  const phases = spec.phases

  const [value, setValue] = useState<Tier>(
    () => initialValue ?? (mode === 'three' ? states[0] : 'chatbox')
  )
  const [phase, setPhase] = useState<string>('idle')

  // 现读现用（防闭包过期；select 可能从事件回调进入）
  const valueRef = useRef(value)
  valueRef.current = value
  const phaseRef = useRef(phase)
  phaseRef.current = phase
  /** 上一次提交前的档位（手动 rollback 目标） */
  const prevRef = useRef<Tier | null>(null)

  const timersRef = useRef<Array<ReturnType<typeof setTimeout>>>([])
  const clearTimers = useCallback((): void => {
    for (const t of timersRef.current) clearTimeout(t)
    timersRef.current = []
  }, [])
  useEffect(() => () => clearTimers(), [clearTimers])

  const later = useCallback((ms: number, fn: () => void): void => {
    timersRef.current.push(setTimeout(fn, ms))
  }, [])

  /** 进入瞬态相位并在锁定窗口后回落 idle（同一时刻只有一个过渡）。 */
  const enterPhase = useCallback(
    (next: string, ms: number): void => {
      clearTimers()
      setPhase(next)
      later(ms, () => {
        setPhase('idle')
        onSettled?.(valueRef.current)
      })
    },
    [clearTimers, later, onSettled]
  )

  /** 失败回滚：回到 prev 档 + error 相位；返回回滚后的状态位。 */
  const rollbackTo = useCallback(
    (prev: Tier): Tier => {
      const idx = states.indexOf(prev as TierValue)
      const target = idx >= 0 ? rollbackTarget(states, idx) : (mode === 'two' ? prev : states[0])
      setValue(target)
      enterPhase('error', spec.lockMs.error ?? DEFAULT_ERROR_MS)
      return target
    },
    [enterPhase, mode, spec, states]
  )

  const select = useCallback(
    (direction: 1 | -1 = 1): Tier => {
      if (phases.length === 0) return valueRef.current
      if (isLocked(phaseRef.current, phases)) return valueRef.current

      const prev = valueRef.current
      const target: Tier =
        mode === 'three'
          ? nextTier(normalizeTier(prev, states), direction)
          : prev === 'eureka'
            ? 'chatbox'
            : 'eureka'

      prevRef.current = prev
      setValue(target)
      enterPhase(phases[0], spec.lockMs[phases[0]] ?? DEFAULT_LOCK_MS)

      try {
        const result = onCommit?.(target, prev)
        if (result && typeof (result as Promise<void>).catch === 'function') {
          void (result as Promise<void>).catch(() => rollbackTo(prev))
        }
      } catch {
        return rollbackTo(prev)
      }
      return target
    },
    [enterPhase, mode, onCommit, phases, rollbackTo, spec, states]
  )

  const rollback = useCallback((): Tier => {
    const prev = prevRef.current
    if (prev === null) return valueRef.current
    return rollbackTo(prev)
  }, [rollbackTo])

  const sync = useCallback(
    (next: Tier): void => {
      if (isLocked(phaseRef.current, phases)) return
      setValue(next)
    },
    [phases]
  )

  return { value, phase, locked: isLocked(phase, phases), select, rollback, sync }
}

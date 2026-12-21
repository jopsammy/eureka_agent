/**
 * 黑盒常驻角（f9 T5）——生命链 + 启动演出的组合件与订阅装配点。
 *
 * 职责边界：
 * - 订阅装配：pulse/chain 两条常驻订阅（§九：面板开合不释放）；事件驱动馈入两模型；
 * - 就绪时刻按需 getSnapshot 拉取（实测耗时闩锁 + DEV 第 6 项解析；帧到达才拉，
 *   非周期；needsSnapshot() 节制频率）；
 * - 节拍层级③闸门：演出面展示 DEV（N7 = 层级③）→ 演出活跃期 panelVisibility(true)，
 *   收束/卸载时 panelVisibility(false)——设计诠释留痕见变更文档 §1.3-5；
 * - 反假死②：visibilitychange 事件驱动 ChainModel.setHidden（真值照常，压动效）；
 * - 收束语义（2026-09-20 修订，变更文档 §2.1）：跳过 → 立即收束（不再开面板）；
 *   alive/settled → 经一次性 deadline（时长 = T_min 人因参数复用，不新造常量）
 *   停留后收束为常驻链；FAILED/超时不明项随 settled 统一收束（不瞬塌、不无限期占屏）；
 * - 零周期定时器：本文件零定时器直调；一切计时经 DeadlineScheduler 注入。
 */
import { useEffect, useMemo, useRef, useState } from 'react'

import type { BlackboxSnapshot, ChainFrame, PulseFrame } from '../collector/types'
import { THRESHOLDS } from '../shared/probesRegistry'
import type { ChainMember } from '../shared/types'
import { BringupModel } from './bringupModel'
import type { DeadlineScheduler } from './chainModel'
import { ChainModel } from './chainModel'
import type { ChainTooltipData } from './BlackboxChain'
import { BlackboxChain } from './BlackboxChain'
import { BlackboxBringup, BRINGUP_TOTAL_SEC } from './BlackboxBringup'

/** 帧源完整面（cherry 侧 = preload window.api.blackbox 的投影）。 */
export interface BlackboxFrameSource {
  onPulse(cb: (frame: PulseFrame) => void): () => void
  onChain(cb: (frame: ChainFrame) => void): () => void
  getSnapshot(): Promise<{ snapshot: BlackboxSnapshot }>
  panelVisibility(open: boolean): Promise<{ applied: boolean }>
}

export interface BlackboxCornerProps {
  readonly source: BlackboxFrameSource
  /** 一次性 deadline 调度面（生产 = setTimeout/clearTimeout 包装，cherry 侧注入）。 */
  readonly scheduler: DeadlineScheduler
  readonly nowMs: () => number
  /** 点击链 → 打开面板（T6 接线点；跳过自 2026-09-20 起不再开面板；未接线则不产生假动作）。 */
  readonly onOpenPanel?: () => void
  /**
   * T6 add-only 出口：把内部常驻 ChainModel 交给宿主（面板区 1 末行 PULSE AGE
   * 读数的 I5 同源输入——面板与链共用同一份渲染层本地计时，不各起一套时钟）。
   * 仅赋值 ref，不改变本组件任何既有行为。
   */
  readonly chainModelOut?: { current: ChainModel | null }
}

// ---------------------------------------------------------------------------
// 渲染会话单次守卫（2026-09-20 debug-blackbox-bringup-flash 实证修复）：
// 模块10 dist 任何变动（agent 会话并行 rebuild，甚至字节级重写）→ vite HMR 热替换
// 本组件 → 演出原样重弹（=「一闪而过弹出大量东西」的实测根因，与用户输入无关）。
// sessionStorage 键随 app 重启（新渲染会话）自然清零——冷启动演出不受影响；
// HMR / 手动刷新 / optimizer 全量 reload 不再重演。读取失败 = 诚实退化（无守卫）。
// ---------------------------------------------------------------------------
const BRINGUP_DONE_KEY = 'eureka.blackbox.bringup.done.v1'

function bringupAlreadyDone(): boolean {
  try {
    return sessionStorage.getItem(BRINGUP_DONE_KEY) === '1'
  } catch {
    return false
  }
}

function markBringupDone(): void {
  try {
    sessionStorage.setItem(BRINGUP_DONE_KEY, '1')
  } catch {
    // 不可存即无守卫——守卫是降噪不是真相，缺失不构成错误
  }
}

export function BlackboxCorner(props: BlackboxCornerProps) {
  const { source, scheduler, nowMs } = props
  const chain = useMemo(() => new ChainModel({ nowMs, scheduler }), [nowMs, scheduler])
  const bringup = useMemo(() => new BringupModel({ nowMs }), [nowMs])
  const [bringupActive, setBringupActive] = useState(() => !bringupAlreadyDone())
  const bringupActiveRef = useRef(true)
  const pullingRef = useRef(false)
  const collapseArmedRef = useRef(false)
  const disarmCollapseRef = useRef<(() => void) | null>(null)
  /** 演出挂载时刻（批 3.3）：收束延迟需知「已过时间」，按演出总时长动态停留 */
  const bringupStartAtRef = useRef<number | null>(null)

  bringupActiveRef.current = bringupActive
  // T6：常驻 ChainModel 出口（add-only；面板区 1 末行 PULSE AGE 的同源读数）
  useEffect(() => {
    if (props.chainModelOut) props.chainModelOut.current = chain
    return () => {
      if (props.chainModelOut) props.chainModelOut.current = null
    }
  }, [props.chainModelOut, chain])

  // 订阅装配 + 可见性事件 + 收束逻辑（挂载一次；卸载全拆）
  useEffect(() => {
    const pullSnapshot = () => {
      if (pullingRef.current) return
      pullingRef.current = true
      source
        .getSnapshot()
        .then((r) => bringup.ingestProcessBus(r.snapshot.processBus))
        .catch(() => {
          // 快照不可得 → 各项保持「尚未探测/不明」（A3：不补假数据）
        })
        .finally(() => {
          pullingRef.current = false
        })
    }
    const offPulse = source.onPulse((f) => {
      chain.ingestPulse(f)
      bringup.ingestPulse(f)
    })
    const offChain = source.onChain((f) => {
      chain.ingestChain(f)
      bringup.ingestChain(f)
      // 帧到达才按需拉快照（就绪闩锁 / DEV 解析；非周期）
      if (bringupActiveRef.current && bringup.needsSnapshot()) pullSnapshot()
    })
    const onVis = () => chain.setHidden(typeof document !== 'undefined' && document.visibilityState !== 'visible')
    onVis()
    if (typeof document !== 'undefined') document.addEventListener('visibilitychange', onVis)
    // 收束监听（2026-09-20 修订，变更文档 §2.1）：skip 即刻收束；
    // alive/settled 统一经一次性 deadline 停留后收束（FAILED 不再瞬塌——
    // 「105ms 一闪而过」登记缺陷就此闭合；UNKNOWN 超时项经 settled 收束，不再无限期占屏）。
    // 停留时长（2026-09-21 批 3.3）：`max(T_min, 演出总时长 − 已过时间)`——
    // 演出含「低保的演出补偿」（人类指令），固定 T_min 会把它截断（暖启动实测仅 2.4s 就卸载，
    // 而演出需 3.6s）；取 max 保证：演出短则按 T_min 停留，演出长则等它播完，且**永不为负**。
    // 任一收束路径都标记「本渲染会话已演过」（HMR 重挂不再重弹，见文件头守卫注释）
    const offOutcome = bringup.subscribe(() => {
      const o = bringup.outcome()
      if (o.skipped) {
        markBringupDone()
        setBringupActive(false)
      } else if ((o.alive || o.settled) && !collapseArmedRef.current) {
        collapseArmedRef.current = true
        const startedAt = bringupStartAtRef.current
        const elapsedMs = startedAt === null ? 0 : nowMs() - startedAt
        const lingerMs = Math.max(THRESHOLDS.T_MIN_MS, BRINGUP_TOTAL_SEC * 1000 - elapsedMs)
        disarmCollapseRef.current = scheduler.arm(lingerMs, () => {
          markBringupDone()
          setBringupActive(false)
        })
      }
    })
    bringupStartAtRef.current = nowMs()
    bringup.start()
    return () => {
      offPulse()
      offChain()
      offOutcome()
      if (typeof document !== 'undefined') document.removeEventListener('visibilitychange', onVis)
      disarmCollapseRef.current?.()
      chain.dispose()
    }
  }, [source, scheduler, chain, bringup])

  // 节拍层级③闸门：演出活跃期 = 面板级数据可见（DEV 探针需 tier③ 采样）；
  // 每次 true 上报配对的 cleanup 负责归零（含卸载路径——否则 tier③ 在消费者
  // 消失后空转，违 §九 预算）
  useEffect(() => {
    const report = (open: boolean) =>
      void source.panelVisibility(open).catch(() => {
        // 上报失败只影响 tier③ 采样（DEV 项保持诚实 UNKNOWN），不影响链面
      })
    report(bringupActive)
    if (!bringupActive) return undefined
    return () => report(false) // 幂等，主进程侧重复 false 无副作用
  }, [source, bringupActive])

  const loadTooltip = (): Promise<ChainTooltipData> =>
    source.getSnapshot().then(({ snapshot }) => {
      const latencies: Partial<Record<ChainMember, number | null>> = {}
      let rendererCount: number | null = null
      for (const row of snapshot.processBus) {
        if (row.member === 'DEV') continue
        latencies[row.member] = row.latencyMs
        if (row.member === 'RND') {
          // #17 裁决：多渲染实例时 tooltip 标注实例数
          const rc = row.detail?.rendererCount
          rendererCount = typeof rc === 'number' ? rc : null
        }
      }
      return { latencies, rendererCount }
    })

  return (
    <span style={{ position: 'relative', display: 'inline-flex', alignItems: 'center' }}>
      {bringupActive && (
        <BlackboxBringup
          model={bringup}
          onSkip={() => {
            // 2026-09-20 人类指令修订：跳过 = 仅收束演出，不再自动打开面板
            // （原「跳过 = 面板直接打开」为融合稿 §5.4 旧语义，见变更文档 §2.4）
            bringup.skip()
          }}
        />
      )}
      <BlackboxChain model={chain} onOpenPanel={props.onOpenPanel} loadTooltip={loadTooltip} />
    </span>
  )
}

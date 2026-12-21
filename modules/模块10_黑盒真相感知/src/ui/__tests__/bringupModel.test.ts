/**
 * 启动演出模型测试（f9 T5）——融合稿 §五 的可执行断言。
 *
 * 对应 tasks.md T5 判据⑥：演出六项空间序 = 链序（+DEV 第 6 位）；耗时全为实测
 * （latencyMs 闩锁自真实快照行 / APP·RND 恒 '—' / 无值即 '—'，绝不编造）。
 *
 * 规格锚点：
 * - §5.1：T_end = max(max T_ready(i), T_min)；T_min 只延后结束，绝不提前宣告完成。
 * - §5.3：空间序固定（APP→KRL→BRG→RND→WCH→DEV），时间序不预设。
 * - §5.4：超时 >3000ms → 该项转「不明」且演出不宣告 ALIVE；确证 FAILED → 收束不宣告；
 *   DEV ABSENT（生产）不占链位不阻塞；人类点击跳过 → 立即收束。
 */
import { describe, expect, it } from 'vitest'

import { BRINGUP_ORDER, phaseOf } from '../../shared/spatialOrder'
import { THRESHOLDS } from '../../shared/probesRegistry'
import type { ChainFrame, ProcessBusRow } from '../../collector/types'
import type { ChainMember } from '../../shared/types'
import { BringupModel } from '../bringupModel'
import {
  BRINGUP_TOTAL_SEC,
  ITEM_BEAT_SEC,
  LAMP_VEIL_KEYFRAMES,
  LAMP_VEIL_TOTAL_SEC,
  NOISE_ENVELOPE,
  NOISE_SHAKE,
  noiseTargetOpacity,
  revealedCountAt,
  shakeAmplitudeAt,
  shakeOffsetAt
} from '../BlackboxBringup'

const T0 = 5_000_000

function makeModel(startAt = T0) {
  let now = startAt
  let changes = 0
  const model = new BringupModel({ nowMs: () => now, onChange: () => changes++ })
  model.start()
  return {
    model,
    changes: () => changes,
    advance: (ms: number) => {
      now += ms
      model.ingestPulse({ kind: 'pulse', seq: 0, sentAtMs: now })
    },
    now: () => now
  }
}

function chainFrame(states: Partial<Record<ChainMember, 'ACTIVE' | 'IDLE' | 'UNKNOWN' | 'FAILED'>>, at: number): ChainFrame {
  // 只携带显式给出的成员——未馈入的成员保持「未观测」（PENDING），
  // 与真实电平帧语义对齐前先验证模型对局部观测的处理
  return {
    kind: 'chain',
    nodes: (Object.entries(states) as Array<[ChainMember, 'ACTIVE' | 'IDLE' | 'UNKNOWN' | 'FAILED']>).map(([member, state]) => ({
      member,
      state,
      warmthUntilMs: null,
      asOfMs: at
    })),
    chainLine: { state: 'broken', pulseAgeMs: null },
    sentAtMs: at
  }
}

function busRow(member: string, state: ProcessBusRow['state'], latencyMs: number | null, at: number): ProcessBusRow {
  return { member: member as ProcessBusRow['member'], state, latencyMs, asOfMs: at }
}

const ALL_CHAIN_READY = { APP: 'ACTIVE', KRL: 'ACTIVE', BRG: 'ACTIVE', RND: 'ACTIVE', WCH: 'ACTIVE' } as const

describe('BringupModel —— 启动演出（T5 判据⑥）', () => {
  it('空间序固定 = 链序去 WCH + DEV 第 5 位（2026-09-20 指令：演出不含 watcher）；阶段名 = 契约静态 phase', () => {
    const { model } = makeModel()
    const items = model.items()
    expect(items.map((i) => i.member)).toEqual([...BRINGUP_ORDER])
    expect(items).toHaveLength(5)
    expect(items[4].member).toBe('DEV')
    expect(items.some((i) => i.member === 'WCH')).toBe(false)
    for (const i of items) expect(i.phase).toBe(phaseOf(i.member))
  })

  it('初始全「尚未探测」（面②独有非态）；>3000ms 无回复 → 转「不明」（§5.4 超时分支）', () => {
    const { model, advance } = makeModel()
    for (const i of model.items()) {
      expect(i.status).toBe('PENDING')
      expect(i.label).toBe('尚未探测')
    }
    advance(3001)
    for (const i of model.items()) {
      expect(i.status).toBe('UNKNOWN')
      expect(i.label).toBe('不明')
    }
  })

  it('点亮时刻由真实帧驱动、时间序不预设：乱序帧逐项独立点亮并记 readyAtMs', () => {
    const { model, advance, now } = makeModel()
    advance(340) // KRL 先回
    model.ingestChain(chainFrame({ KRL: 'ACTIVE' }, now()))
    advance(280) // BRG 次之
    model.ingestChain(chainFrame({ KRL: 'ACTIVE', BRG: 'ACTIVE' }, now()))
    const items = model.items()
    const krl = items.find((i) => i.member === 'KRL')!
    const brg = items.find((i) => i.member === 'BRG')!
    const app = items.find((i) => i.member === 'APP')!
    expect(krl.status).toBe('ACTIVE')
    expect(krl.readyAtMs).toBe(T0 + 340)
    expect(brg.readyAtMs).toBe(T0 + 620)
    expect(app.status).toBe('PENDING') // 未就绪项不受其它项影响（停在原地≠冻结整链）
    expect(model.outcome().alive).toBe(false)
  })

  it('T_min 闸门：全项就绪早于 T_min → 不提前宣告；到 T_end 才 ALIVE（§5.1）', () => {
    const { model, advance, now } = makeModel()
    advance(600)
    model.ingestChain(chainFrame({ ...ALL_CHAIN_READY }, now()))
    model.ingestProcessBus([busRow('DEV', 'ABSENT', null, now())]) // 生产形态：DEV 不适用
    expect(model.outcome().alive).toBe(false) // 600ms < T_min 1200ms
    advance(600) // → 1200ms
    const o = model.outcome()
    expect(o.alive).toBe(true)
    // 耗时全为实测：总耗时 = T_end − start = 实测值而非动画时长
    expect(o.tEndMs).toBe(T0 + THRESHOLDS.T_MIN_MS)
  })

  it('慢情形：末项 2000ms 就绪 → T_end = max(真实就绪, T_min) = 2000ms', () => {
    const { model, advance, now } = makeModel()
    advance(300)
    model.ingestChain(chainFrame({ APP: 'ACTIVE', BRG: 'ACTIVE', RND: 'ACTIVE', WCH: 'ACTIVE' }, now()))
    model.ingestProcessBus([busRow('DEV', 'ACTIVE', 421, now())])
    advance(1700) // → 2000ms，KRL 就绪（慢项改由真实成员承担——WCH 已不入演出）
    model.ingestChain(chainFrame({ ...ALL_CHAIN_READY }, now()))
    const o = model.outcome()
    expect(o.alive).toBe(true)
    expect(o.tEndMs).toBe(T0 + 2000)
  })

  it('确证 FAILED → 演出收束且不宣告 ALIVE（§5.4；该节点常驻赤色由链承担）', () => {
    const { model, advance, now } = makeModel()
    advance(500)
    model.ingestChain(chainFrame({ ...ALL_CHAIN_READY, BRG: 'FAILED' }, now()))
    model.ingestProcessBus([busRow('DEV', 'ABSENT', null, now())])
    advance(2000)
    const o = model.outcome()
    expect(o.failed).toBe(true)
    expect(o.alive).toBe(false)
  })

  it('WCH 不入演出（2026-09-20 指令）：WCH 帧无论何态都被忽略，4 链成员 + DEV 就绪即 ALIVE', () => {
    const { model, advance, now } = makeModel()
    advance(400)
    // WCH 惰性：链帧永远只报 UNKNOWN（改前此态阻塞 ALIVE——卡死根因）
    model.ingestChain(chainFrame({ APP: 'ACTIVE', KRL: 'ACTIVE', BRG: 'ACTIVE', RND: 'ACTIVE', WCH: 'UNKNOWN' }, now()))
    model.ingestProcessBus([busRow('DEV', 'ABSENT', null, now()), busRow('WCH', 'UNKNOWN', null, now())])
    advance(2000) // → 2400ms 过 T_min
    const o = model.outcome()
    expect(o.alive).toBe(true) // WCH 在场不再有否决权（它不在演出成员集内）
    expect(o.settled).toBe(true)
    expect(model.items().some((i) => i.member === 'WCH')).toBe(false)
  })

  // -------------------------------------------------------------------------
  // settled 收束权（2026-09-20 人类指令：演出不得无限期占屏；
  // 变更文档 20260920_模块10_启动演出与面板交互修复.md §2.1）
  // -------------------------------------------------------------------------

  it('settled 根因回归：WCH 惰性（链帧只报 UNKNOWN）→ 演出不再被其阻塞，T_min 即收束', () => {
    const { model, advance, now } = makeModel()
    advance(400)
    model.ingestChain(chainFrame({ APP: 'ACTIVE', KRL: 'ACTIVE', BRG: 'ACTIVE', RND: 'ACTIVE', WCH: 'UNKNOWN' }, now()))
    model.ingestProcessBus([busRow('DEV', 'ABSENT', null, now())])
    advance(600) // → 1000ms < T_min：未到收束权
    expect(model.outcome().settled).toBe(false)
    advance(200) // → 1200ms = T_min
    const o = model.outcome()
    expect(o.settled).toBe(true)
    expect(o.alive).toBe(true)
    expect(o.tSettleMs).toBe(T0 + THRESHOLDS.T_MIN_MS)
  })

  it('settled ≥ T_min：全项即时已定也不早收（1200ms 闸门与 alive 同源）', () => {
    const { model, advance, now } = makeModel()
    advance(100)
    model.ingestChain(chainFrame({ ...ALL_CHAIN_READY }, now()))
    model.ingestProcessBus([busRow('DEV', 'ABSENT', null, now())])
    expect(model.outcome().settled).toBe(false)
    advance(1100) // → 1200ms
    const o = model.outcome()
    expect(o.settled).toBe(true)
    expect(o.alive).toBe(true)
    expect(o.tSettleMs).toBe(T0 + THRESHOLDS.T_MIN_MS)
  })

  it('FAILED 不再瞬塌：红行在场时 settled 仍等全部已定（105ms 一闪缺陷回归锚）', () => {
    const { model, advance, now } = makeModel()
    advance(500)
    model.ingestChain(chainFrame({ ...ALL_CHAIN_READY, BRG: 'FAILED', WCH: 'ACTIVE' }, now()))
    model.ingestProcessBus([busRow('DEV', 'ABSENT', null, now())])
    expect(model.outcome().failed).toBe(true)
    expect(model.outcome().settled).toBe(false) // 500ms < T_min，未到收束权
    advance(2000) // → 2500ms 仍未到（max(T_min, 全部已定) = 1200 已过——已定发生在 500ms）
    const o = model.outcome()
    expect(o.settled).toBe(true)
    expect(o.failed).toBe(true)
    expect(o.alive).toBe(false)
  })

  it('skip 后 settled 不再翻转为真（收束权让位于人类显式收束）', () => {
    const { model, advance } = makeModel()
    advance(100)
    model.skip()
    advance(5000)
    expect(model.outcome().skipped).toBe(true)
    expect(model.outcome().settled).toBe(false)
  })

  it('耗时闩锁：就绪时刻快照行 latencyMs 闩锁一次；APP/RND 恒 —；无值即 —（判据⑥）', () => {
    const { model, advance, now } = makeModel()
    advance(620)
    model.ingestChain(chainFrame({ ...ALL_CHAIN_READY }, now()))
    model.ingestProcessBus([
      busRow('APP', 'ACTIVE', 0, now()),
      busRow('KRL', 'ACTIVE', 312, now()),
      busRow('BRG', 'ACTIVE', 58, now()),
      busRow('RND', 'ACTIVE', 0, now()),
      busRow('WCH', 'ACTIVE', 0, now()),
      busRow('DEV', 'ABSENT', null, now())
    ])
    const items = model.items()
    const cost = Object.fromEntries(items.map((i) => [i.member, i.costLabel]))
    expect(cost.KRL).toBe('312ms')
    expect(cost.BRG).toBe('58ms')
    expect(cost.APP).toBe('—') // §5.3：瞬时事实，不编造耗时
    expect(cost.RND).toBe('—')
    expect(cost.WCH).toBeUndefined() // 2026-09-20：WCH 不入演出，快照行被忽略
    expect(cost.DEV).toBe('—')
    // 闩锁后不被后续帧覆盖
    model.ingestProcessBus([busRow('BRG', 'ACTIVE', 999, now() + 1)])
    expect(model.items().find((i) => i.member === 'BRG')!.costLabel).toBe('58ms')
  })

  it('skip：人类点击跳过 → 立即收束（缩短动画，不隐藏真相）；此后输入不再改变结局', () => {
    const { model, advance } = makeModel()
    advance(100)
    model.skip()
    expect(model.outcome().skipped).toBe(true)
    expect(model.outcome().alive).toBe(false)
    advance(5000)
    model.ingestChain(chainFrame({ ...ALL_CHAIN_READY }, T0 + 5100))
    expect(model.outcome().alive).toBe(false) // 已收束，不回摆
  })

  it('每项等待秒数为真实计时（等待中 Xs = now − start，帧到达才刷新）', () => {
    const { model, advance } = makeModel()
    advance(3200)
    const krl = model.items().find((i) => i.member === 'KRL')!
    expect(krl.waitSec).toBeCloseTo(3.2, 1)
  })
})

// ---------------------------------------------------------------------------
// 上电演出：灯包络 + 干扰包络（2026-09-21 人类裁决重构）
// 变更档 = .trae/documents/20260921_模块10_重构开灯与干扰.md
// 断言目标 = 结构性契约：起点全黑 / 打火后不归零 / 末段收敛 / 干扰衰减不落在黑幕之下
// ---------------------------------------------------------------------------

describe('LAMP_VEIL_KEYFRAMES —— 「原本全黑 → 开灯」的结构性契约', () => {
  it('起点 = 全黑（1.0），末点 = 已亮起（0）', () => {
    expect(LAMP_VEIL_KEYFRAMES[0].v).toBe(1)
    expect(LAMP_VEIL_KEYFRAMES[LAMP_VEIL_KEYFRAMES.length - 1].v).toBe(0)
  })

  it('首次打火后不再回到全黑（热惯性）：除首帧外所有 v < 1', () => {
    for (const k of LAMP_VEIL_KEYFRAMES.slice(1)) expect(k.v).toBeLessThan(1)
  })

  it('暗中有闪：至少 3 处局部回升', () => {
    const rises = LAMP_VEIL_KEYFRAMES.filter((k, i) => i > 0 && k.v > LAMP_VEIL_KEYFRAMES[i - 1].v).length
    expect(rises).toBeGreaterThanOrEqual(3)
  })

  it('总时长落在 0.6–1.2s（老灯预热区间；更长会被读成卡死）', () => {
    expect(LAMP_VEIL_TOTAL_SEC).toBeGreaterThan(0.6)
    expect(LAMP_VEIL_TOTAL_SEC).toBeLessThan(1.2)
  })

  it('每段带缓动而非线性（linear 是机械频闪，红证据 R-4）', () => {
    for (const k of LAMP_VEIL_KEYFRAMES.slice(1)) expect(k.ease).toBeTruthy()
    expect(LAMP_VEIL_KEYFRAMES.some((k) => k.ease === 'none')).toBe(false)
  })
})

describe('NOISE_ENVELOPE —— 每项低保的结构契约（批 3.3 人类指令）', () => {
  it('每项低保 ITEM_BEAT_SEC 落在 0.25–0.5s（批 3.5 人类指令「3s压2s」修订：0.28 居中，防过快/过慢退化）', () => {
    expect(ITEM_BEAT_SEC).toBeGreaterThanOrEqual(0.25)
    expect(ITEM_BEAT_SEC).toBeLessThanOrEqual(0.5)
  })

  it('平滑跟随系数在开区间 (0,1)：0 = 永不跟随，1 = 瞬跳（无平滑）', () => {
    expect(NOISE_ENVELOPE.follow).toBeGreaterThan(0)
    expect(NOISE_ENVELOPE.follow).toBeLessThan(1)
  })

  it('旧「保持满幅 + 到点突降」与「整体低保轴」的字段已全部删除', () => {
    for (const k of ['stepSec', 'stepEase', 'minVisibleSec', 'settleSec', 'settleEase', 'startSec', 'fadeSec', 'beatSec']) {
      expect(k in NOISE_ENVELOPE).toBe(false)
    }
  })

  it('峰值 = 1.0（灯亮瞬间 1 条已展开 ⇒ 实强 = 1.0 × 4/5 = 0.8，与批 3.2 实测一致）', () => {
    expect(NOISE_ENVELOPE.peak).toBe(1)
  })

  it('收尾呼吸足够轻：幅度 ≤0.08，全程（往返）<0.5s，sine 缓动', () => {
    expect(NOISE_ENVELOPE.breathOpacity).toBeLessThanOrEqual(0.08)
    expect(NOISE_ENVELOPE.breathSec * 2).toBeLessThanOrEqual(0.5)
    expect(NOISE_ENVELOPE.breathEase).toContain('sine')
  })
})

describe('revealedCountAt —— 逐项低保节拍器（批 3.3 核心语义）', () => {
  it('不能快于低保：真实瞬间全定（9 项）时，游标仍随节拍逐条推进', () => {
    expect(revealedCountAt(9, 0)).toBe(1) // 灯亮前第 1 条已展开
    expect(revealedCountAt(9, LAMP_VEIL_TOTAL_SEC)).toBe(1)
    expect(revealedCountAt(9, LAMP_VEIL_TOTAL_SEC + ITEM_BEAT_SEC * 0.5)).toBe(1)
    expect(revealedCountAt(9, LAMP_VEIL_TOTAL_SEC + ITEM_BEAT_SEC)).toBe(2)
    expect(revealedCountAt(9, LAMP_VEIL_TOTAL_SEC + ITEM_BEAT_SEC * 3)).toBe(4)
  })

  it('不能慢于真实：真实更慢时游标 = 真实已定数（回归真实时间线）', () => {
    // 节拍允许 4 条，但真实只定了 2 条 → 取 2
    expect(revealedCountAt(2, LAMP_VEIL_TOTAL_SEC + ITEM_BEAT_SEC * 3)).toBe(2)
    // 真实一条未定 → 游标为 0（不得预告未定项）
    expect(revealedCountAt(0, LAMP_VEIL_TOTAL_SEC + ITEM_BEAT_SEC * 5)).toBe(0)
  })

  it('单调不减：游标只向前（时间推进或真实推进都不会回退）', () => {
    let prev = 0
    for (let s = 0; s <= 4; s += 0.1) {
      const v = revealedCountAt(9, s)
      expect(v).toBeGreaterThanOrEqual(prev)
      prev = v
    }
  })

  it('每条都拿到低保：任意两条相邻项的出现间隔 ≥ ITEM_BEAT_SEC', () => {
    const appearAt = (n: number) => LAMP_VEIL_TOTAL_SEC + (n - 1) * ITEM_BEAT_SEC
    for (let n = 2; n <= 5; n++) {
      expect(appearAt(n) - appearAt(n - 1)).toBeCloseTo(ITEM_BEAT_SEC, 10)
    }
  })
})

describe('noiseTargetOpacity —— 强度跟随已展开条数（批 3.3）', () => {
  it('未展开越多强度越高；灯亮瞬间（1 条已展开）为 peak × 4/5', () => {
    expect(noiseTargetOpacity(0, 5)).toBe(NOISE_ENVELOPE.peak)
    expect(noiseTargetOpacity(1, 5)).toBeCloseTo(NOISE_ENVELOPE.peak * 0.8, 10)
    expect(noiseTargetOpacity(3, 5)).toBeCloseTo(NOISE_ENVELOPE.peak * 0.4, 10)
  })

  it('全部展开后强度归零（演出收束 → 稳定）', () => {
    expect(noiseTargetOpacity(5, 5)).toBe(0)
    expect(noiseTargetOpacity(6, 5)).toBe(0) // 越界不回弹
  })

  it('单调不增：每展开一条，目标值不回升', () => {
    for (let r = 1; r <= 5; r++) {
      expect(noiseTargetOpacity(r, 5)).toBeLessThan(noiseTargetOpacity(r - 1, 5))
    }
  })

  it('空项集不发散', () => {
    expect(noiseTargetOpacity(0, 0)).toBe(0)
    expect(noiseTargetOpacity(3, 0)).toBe(0)
  })
})

describe('BRINGUP_TOTAL_SEC —— 演出总时长（宿主收束停留的依据）', () => {
  it('覆盖灯 + 每项低保 × (项数−1) + 呼吸往返（否则演出会被收束截断）', () => {
    const need =
      LAMP_VEIL_TOTAL_SEC + ITEM_BEAT_SEC * (BRINGUP_ORDER.length - 1) + NOISE_ENVELOPE.breathSec * 2
    expect(BRINGUP_TOTAL_SEC).toBeGreaterThanOrEqual(need)
  })

  it('不无限期占屏：落在 2.5–3.5s（批 3.5 人类指令「3s压2s」修订；主体 1.98s + 呼吸/余韵）', () => {
    expect(BRINGUP_TOTAL_SEC).toBeGreaterThan(2.5)
    expect(BRINGUP_TOTAL_SEC).toBeLessThan(3.5)
  })
})

describe('shakeAmplitudeAt —— 老式电视「晃一小段 → 锁相」包络（批 3.2）', () => {
  it('灯亮前不位移（被黑幕压着，晃了也看不见）', () => {
    expect(shakeAmplitudeAt(0)).toBe(0)
    expect(shakeAmplitudeAt(-1)).toBe(0)
    expect(shakeOffsetAt(0)).toEqual({ dx: 0, dy: 0 })
    expect(shakeOffsetAt(LAMP_VEIL_TOTAL_SEC - 0.1)).toEqual({ dx: 0, dy: 0 })
  })

  it('满幅保持段：刚亮起最不稳', () => {
    expect(shakeAmplitudeAt(0.05)).toBe(1)
    expect(shakeAmplitudeAt(NOISE_SHAKE.holdSec - 0.01)).toBe(1)
  })

  it('单调不增（从满幅段起算）：锁相只向前，不回升', () => {
    // 起点取满幅保持段——`sec<=0 → 0` 是「灯未亮不晃」的边界，不属衰减段的单调性
    let prev = shakeAmplitudeAt(NOISE_SHAKE.holdSec - 0.01)
    expect(prev).toBe(1)
    for (let s = NOISE_SHAKE.holdSec; s <= NOISE_SHAKE.holdSec + NOISE_SHAKE.decaySec + 0.2; s += 0.05) {
      const v = shakeAmplitudeAt(s)
      expect(v).toBeLessThanOrEqual(prev)
      prev = v
    }
  })

  it('锁相后落到微抖平台（不归零——避免干扰时长被拖长时出现「静止雪花」）', () => {
    const lockAt = NOISE_SHAKE.holdSec + NOISE_SHAKE.decaySec
    expect(shakeAmplitudeAt(lockAt)).toBeCloseTo(NOISE_SHAKE.residualAmp, 10)
    expect(shakeAmplitudeAt(lockAt + 3)).toBeCloseTo(NOISE_SHAKE.residualAmp, 10)
  })

  it('微抖幅度足够小（锁相要像锁定）且非零（画面不得完全静止）', () => {
    expect(NOISE_SHAKE.residualAmp).toBeGreaterThan(0)
    expect(NOISE_SHAKE.residualAmp).toBeLessThan(0.35)
  })

  it('衰减段严格落在开区间 (0,1)——是渐锁不是瞬断', () => {
    const mid = NOISE_SHAKE.holdSec + NOISE_SHAKE.decaySec * 0.5
    const v = shakeAmplitudeAt(mid)
    expect(v).toBeGreaterThan(0)
    expect(v).toBeLessThan(1)
  })

  it('锁相完成不晚于「全部展开」时刻（否则后半段晃在干扰消失后白做）', () => {
    const lockAbs = LAMP_VEIL_TOTAL_SEC + NOISE_SHAKE.holdSec + NOISE_SHAKE.decaySec
    // 全部展开 = 灯 + 每项低保 × (项数 − 1)（批 3.3：干扰归零随最后一条展开）
    const allRevealedAbs = LAMP_VEIL_TOTAL_SEC + ITEM_BEAT_SEC * (BRINGUP_ORDER.length - 1)
    expect(lockAbs).toBeLessThanOrEqual(allRevealedAbs)
  })

  it('晃动形态契约：垂直为主（dyMax > dxMax）、周期可辨（0.3–1.0s，更短像闪更长不像晃）', () => {
    expect(NOISE_SHAKE.dyMax).toBeGreaterThan(NOISE_SHAKE.dxMax)
    expect(NOISE_SHAKE.waveSec).toBeGreaterThanOrEqual(0.3)
    expect(NOISE_SHAKE.waveSec).toBeLessThanOrEqual(1.0)
  })
})

describe('shakeOffsetAt —— 位移装配契约（回应 GN-004 OBS-11a）', () => {
  it('灯亮前与锁相后均为 (0,0)：不晃就不位移', () => {
    expect(shakeOffsetAt(0)).toEqual({ dx: 0, dy: 0 })
    expect(shakeOffsetAt(LAMP_VEIL_TOTAL_SEC - 0.1)).toEqual({ dx: 0, dy: 0 })
  })

  it('锁相后位移退到微抖（≤2 行）：是「锁定」不是「继续晃」', () => {
    const lockedFrom = LAMP_VEIL_TOTAL_SEC + NOISE_SHAKE.holdSec + NOISE_SHAKE.decaySec
    for (let s = lockedFrom; s <= lockedFrom + NOISE_SHAKE.waveSec; s += 0.01) {
      expect(Math.abs(shakeOffsetAt(s).dy)).toBeLessThanOrEqual(2)
    }
  })

  it('位移上限契约：扫描整段，|dy| ≤ dyMax 且 |dx| ≤ dxMax', () => {
    for (let s = 0; s <= 3; s += 0.02) {
      const { dx, dy } = shakeOffsetAt(s)
      expect(Math.abs(dy)).toBeLessThanOrEqual(NOISE_SHAKE.dyMax)
      expect(Math.abs(dx)).toBeLessThanOrEqual(NOISE_SHAKE.dxMax)
    }
  })

  it('幅度用满：满幅段内扫描，dy 触达 ±dyMax（否则位移被白调小）', () => {
    const start = LAMP_VEIL_TOTAL_SEC + 0.02
    const ys: number[] = []
    for (let k = 0; k <= 200; k++) ys.push(shakeOffsetAt(start + (k / 200) * NOISE_SHAKE.holdSec).dy)
    expect(Math.max(...ys)).toBe(NOISE_SHAKE.dyMax)
    expect(Math.min(...ys)).toBe(-NOISE_SHAKE.dyMax)
  })

  it('结构自洽：满幅保持段 ≥ 一个来回周期（否则极值触达不到）', () => {
    expect(NOISE_SHAKE.holdSec).toBeGreaterThanOrEqual(NOISE_SHAKE.waveSec)
  })

  it('垂直是主轴：位移能量集中在垂直轴（|dy| 均值 > 2×|dx| 均值）', () => {
    let sumY = 0
    let sumX = 0
    let n = 0
    for (let s = LAMP_VEIL_TOTAL_SEC; s <= LAMP_VEIL_TOTAL_SEC + NOISE_SHAKE.holdSec; s += 0.005) {
      const { dx, dy } = shakeOffsetAt(s)
      sumY += Math.abs(dy)
      sumX += Math.abs(dx)
      n++
    }
    expect(sumY / n).toBeGreaterThan((sumX / n) * 2)
  })

  it('晃幅随时间衰减：满幅段最大位移 > 锁相前半段（锁相可见）', () => {
    const scan = (from: number, span: number) => {
      let m = 0
      for (let k = 0; k < 30; k++) m = Math.max(m, Math.abs(shakeOffsetAt(from + (k / 30) * span).dy))
      return m
    }
    const full = scan(LAMP_VEIL_TOTAL_SEC, NOISE_SHAKE.holdSec)
    const late = scan(LAMP_VEIL_TOTAL_SEC + NOISE_SHAKE.holdSec + NOISE_SHAKE.decaySec * 0.6, NOISE_SHAKE.decaySec * 0.4)
    expect(full).toBeGreaterThan(late)
  })
})

describe('noiseAllSettled 已下线（批 3.3）：收尾权由 revealedCountAt 的逐项游标承担', () => {
  it('不再需要「全定」这一离散信号——强度随已展开条数逐档下降', () => {
    expect(revealedCountAt(0, 0)).toBe(0)
    expect(revealedCountAt(5, LAMP_VEIL_TOTAL_SEC + ITEM_BEAT_SEC * 9)).toBe(5)
  })
})

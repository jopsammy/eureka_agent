/**
 * 启动演出组件（f9 T5）——React 薄壳；全部时序/状态判定在 bringupModel.ts。
 *
 * 形态权威 = 融合稿 §五 + §一 动效清单第 1 项（链线生长，一次性）；
 * 2026-09-20 人类指令修订（变更文档 20260920_模块10_启动演出与面板交互修复.md §2.4）：
 * - 呈位 = 屏幕居中固定卡片（原「链位置临时展开面」）；
 * - 渐进展开 = 只渲染「已定」行（首次观测或超时转不明即出现，CLI 式走到哪列到哪；
 *   空间序保持，未定行不预铺）；行到达即显现，无假动效（A2）；
 * - 收束行如实三分：EUREKA ALIVE / N 项不在（赤）/ M 项不明（暗）——绝不提前宣告。
 * - 每帧 = [显示名 MEMBER_DISPLAY · 探针动作短语 PROBE_ACTION_PHRASE] + [面② 态] +
 *   [实测耗时]（措辞层 P3，§2.5：契约 phase 英文名留在契约与导出包，不占卡片宽度）；
 *   APP/RND 耗时恒 '—'；
 * - 面② 词表（face2Label）：在位/不明/不在/不适用——不与面①③混写（I4）。
 *
 * 上电演出（2026-09-21 人类裁决重构，变更档 20260921_模块10_重构开灯与干扰.md §2.1）：
 * 舞台 = **卡片本身**（黑箱开灯），三层自下而上：
 *   ① 卡片底 COLOR_BG + 内容层（真实行/收束行/按钮）
 *   ② 干扰层 = canvas 逐帧重绘的雪花（GSAP ticker ~14fps 节流），铺满卡片
 *   ③ 黑幕层 = 纯黑覆盖，不透明度由 GSAP 时间轴驱动 —— **这就是「灯」**：1 全黑 → 0 亮起
 * 层序即语义：黑幕在最上 ⇒ 灯未亮则内容与干扰都看不见；灯亮起瞬间干扰正处峰值，
 * 随后**跟随自查进度**逐档变薄（批 3.1 人类裁决：noiseTargetOpacity = peak × 未定项比例，
 * 进程感来自真实自查状态而非固定时长淡出），全定后收尾 + 一次吸暗呼吸。
 *
 * 为什么不是 filter:brightness（旧实现，红证据 R-4）：brightness 是乘法，卡片底
 * #0A0A0A 乘任何系数仍是近黑；黑幕是覆盖层插值，与底色无关，必然可见。
 * 为什么干扰不用 feTurbulence 贴片（红证据 R-1）：实测该路线产物 meanLuma 1.1~17、
 * 亮像素 0%，无论透明度/混合模式都不可能显形；canvas 直写像素亮度可控且可实测。
 */
import { useEffect, useReducer, useRef, useState } from 'react'
import type { CSSProperties } from 'react'
import { gsap } from 'gsap'

import {
  CHAIN_TOTAL_WIDTH_PX,
  COLOR_BG,
  COLOR_BORDER,
  COLOR_FAILED,
  COLOR_PRESENT,
  COLOR_UNKNOWN,
  FONT_STACK
} from '../shared/chainGeometry'
import { BRINGUP_LABEL, MEMBER_DISPLAY, PROBE_ACTION_PHRASE } from '../shared/lexicon'
import { BRINGUP_ORDER, chainSegmentOf } from '../shared/spatialOrder'
import type { BringupItemView, BringupModel } from './bringupModel'

export interface BlackboxBringupProps {
  readonly model: BringupModel
  /** 人类点击跳过（§5.4：演出立即结束——缩短动画，不隐藏真相）。 */
  readonly onSkip: () => void
}

/** 面② 行首符号颜色（点形与链节点同形——实心方块族；不适用与在位同款，#4 裁决） */
function statusMark(item: BringupItemView): { ch: string; color: string } {
  switch (item.status) {
    case 'UNKNOWN':
      return { ch: '◌', color: COLOR_UNKNOWN }
    case 'FAILED':
      return { ch: '●', color: COLOR_FAILED }
    case 'ABSENT':
      return { ch: '●', color: COLOR_PRESENT }
    default:
      return { ch: '●', color: COLOR_PRESENT }
  }
}

// ---------------------------------------------------------------------------
// 上电演出参数（2026-09-21 重构）——纯数据，ui 单测直接断言结构性
// ---------------------------------------------------------------------------

/**
 * 黑幕（灯）包络：`v` = 黑幕不透明度（1 = 全黑），`d` = 该段时长（秒）。
 * 物理依据（白炽灯热惯性）：通电后灯丝不会瞬间全灭——**首次打火之后不再回到 1.0**，
 * 只在中途短暂回暗；末段单调收敛到 0（稳定亮起）。旧实现的 6 次归零 + linear 定时
 * 是机械频闪（红证据 R-4「闪的那一下不像」）。
 */
export const LAMP_VEIL_KEYFRAMES: ReadonlyArray<{ v: number; d: number; ease?: string }> = [
  { v: 1.0, d: 0.02 }, // 原本全黑
  { v: 0.62, d: 0.07, ease: 'power2.out' }, // 第一次打火
  { v: 0.97, d: 0.05, ease: 'power2.in' }, // 熄（不回满）
  { v: 0.38, d: 0.09, ease: 'power2.out' }, // 第二次打火
  { v: 0.9, d: 0.06, ease: 'power2.in' },
  { v: 0.16, d: 0.1, ease: 'power2.out' }, // 快要亮起来
  { v: 0.72, d: 0.07, ease: 'power1.in' }, // 灯丝不稳
  { v: 0.05, d: 0.12, ease: 'power1.out' },
  { v: 0.55, d: 0.08, ease: 'power1.in' }, // 最后一次回暗
  { v: 0, d: 0.2, ease: 'power3.out' } // 稳定亮起
]

/** 灯包络总时长（秒）——干扰衰减必须晚于此刻，否则衰减段发生在黑幕之下（白做） */
export const LAMP_VEIL_TOTAL_SEC = LAMP_VEIL_KEYFRAMES.reduce((s, k) => s + k.d, 0)

/**
 * 干扰包络（批 3.3 人类指令：**每一条启动项都有低保**）：
 * 人类原话「过短就应该有低保的"演出补偿"」+ 澄清「**每一条演出（也就是表现上是每一条启动项）
 * 都应该有低保**。而不是只是整个演出有低保」+「超过时间就回归真实时间线」。
 *
 * 实现方式 = **逐项节拍器**（不是整体时间包络，见 revealedCountAt）：
 * 展开游标每推进一条，强度就随「未展开比例」降一档——「逐步展开」的进程感由此而来；
 * 而游标推进被两个方向同时锁住（不快于低保、不慢于真实）。
 */
export const NOISE_ENVELOPE = {
  /** 干扰层不透明度上限。灯亮瞬间已展开 1 条 ⇒ 实际强度 = 1.0 × 4/5 = 0.8（与批 3.2 实测一致） */
  peak: 1.0,
  /** 每帧趋近系数（指数平滑）：把逐项阶梯抹成连续变化，并给出收尾软着陆 */
  follow: 0.12,
  breathOpacity: 0.05,
  breathSec: 0.22,
  breathEase: 'sine.inOut'
} as const

/**
 * 每项低保（秒）：**每一条启动项**在演出中至少占据此刻度才推进下一条。
 *  这是人类「低保」的最小兑现单位——与项数相乘即演出主体时长。
 *  批 3.5 人类指令（3s→2s）：0.55 → 0.28——观感主体末项（第 5 条链成员）
 *  = 灯 0.86 + 4×0.28 = 1.98s ≤ 2s；灯包络与晃动锁相不动（墨迹在逐行段不在开灯段）。 */
export const ITEM_BEAT_SEC = 0.28

/** 演出总时长（秒）——宿主据此决定收束延迟，保证演出播完（「低保补偿」落地的必要条件）。
 *  = 灯 0.86 + 每项低保 × (项数 − 1) + 呼吸往返 + 末项定格余量 */
export const BRINGUP_TOTAL_SEC =
  LAMP_VEIL_TOTAL_SEC + ITEM_BEAT_SEC * (BRINGUP_ORDER.length - 1) + NOISE_ENVELOPE.breathSec * 2 + 0.4

/**
 * 演出展开游标（纯函数）：**已展开的启动项条数**。两个方向同时锁住：
 * - **不能快于低保**：真实瞬间全定（暖启动）时，游标仍每 `ITEM_BEAT_SEC` 只推进一条
 *   ⇒ 每一条启动项都拿到它的低保展示时长（人类要的「演出补偿」）；
 * - **不能慢于真实**：真实慢（冷启动/超时）时游标 = 真实已定数 ⇒ 回归真实时间线（不缩短）。
 * 灯亮起时第 1 条即已展开（灯亮前黑幕压着，展开无意义）。
 */
export function revealedCountAt(settledCount: number, elapsedSec: number): number {
  const beat = 1 + Math.floor(Math.max(0, elapsedSec - LAMP_VEIL_TOTAL_SEC) / ITEM_BEAT_SEC)
  return Math.min(settledCount, beat)
}

/**
 * 晃动包络（批 3.2 人类反馈②「没有老式电视开机要晃一小段的自然感」）：
 * 真实 CRT 开机 = **同步失锁的连续运动**——画面整体上下滚/抖，幅度随时间衰减到「锁定」。
 * 批 3.1 的逐帧独立重随机在观感上等价于「数码坏点闪烁」而非「模拟信号雪花」，
 * 缺的是运动本身（不是密度）。故：位移按正弦驱动（垂直为主 = 垂直同步失锁），
 * 幅度走「满幅保持 → 平方衰减到 0」的锁相包络。
 */
export const NOISE_SHAKE = {
  /** 满幅保持（刚亮起最不稳）。**必须 ≥ waveSec**：否则满幅期内晃不完一个完整来回，
   *  位移极值触达不到（结构自洽约束，单测钉死） */
  holdSec: 0.45,
  /** 锁相衰减时长（`(1−k)²` 衰减到 `residualAmp`，非归零）——与干扰归零时刻对齐：
   *  锁定 = 灯总时长 0.86 + 0.45 + 0.5 ≈ 1.81s ≤ 干扰归零（minVisible 1.65 + settle 0.3 = 1.95s） */
  decaySec: 0.5,
  /** 垂直位移上限（canvas 行；141 行 = 282 CSS px，6 行 = 12 CSS px） */
  dyMax: 6,
  /** 水平位移上限（canvas 列；2 列 = 4 CSS px）——辅轴，老式失锁以垂直为主 */
  dxMax: 2,
  /** 来回周期（秒）：0.4s（2.5Hz）≈ 14fps 下 5.7 帧；晃动总时长 0.95s ⇒ 约 2.4 个来回，
   *  是「晃几下」而非「闪一下」 */
  waveSec: 0.4,
  /**
   * 锁相后的微抖平台（不归零）。**实测依据（批 3.2 探针命中冷启动超时分支）**：
   * 自查若走到 3s 超时才全定，干扰会满幅持续 ~2.3s——若晃动此刻已归零，
   * 中间会出现 1.2s「完全静止的满幅雪花」（正是人类抱怨的观感）。
   * 故锁相 = 大晃衰减到微抖（老式 CRT 锁定后高压仍不稳），画面始终「活着」。
   */
  residualAmp: 0.3
} as const

/**
 * 晃动幅度包络（纯函数，可入库断言）：`sec` = 灯亮起后的秒数（灯亮前 = 0，不晃）。
 * 锁相语义：满幅 → 保持 → `(1−k)²` 衰减到**微抖平台**（`residualAmp`，不归零；
 * 见 NOISE_SHAKE.residualAmp 的实测依据）。衰减曲线前段慢后段快 = 快速脱锁、缓慢锁定。
 */
export function shakeAmplitudeAt(sec: number): number {
  if (sec <= 0) return 0
  if (sec < NOISE_SHAKE.holdSec) return 1
  const k = (sec - NOISE_SHAKE.holdSec) / NOISE_SHAKE.decaySec
  const e = k >= 1 ? 0 : (1 - k) * (1 - k)
  return NOISE_SHAKE.residualAmp + (1 - NOISE_SHAKE.residualAmp) * e
}

/**
 * 晃动位移（纯函数；与 paint 实际装配**同源**——GN-004 OBS-11a 教训：
 * 「常量 → 装配位置」若无入库断言，改错使用点套件仍全绿）。
 * `sec` = 挂载后的秒数。相位按 `waveSec` 走正弦（垂直 dy）/余弦（水平 dx），幅度乘锁相包络。
 * 灯亮前与锁相后均为 (0,0)——位移幅度上限由常量契约保证，不依赖渲染路径。
 */
export function shakeOffsetAt(sec: number): { readonly dx: number; readonly dy: number } {
  const amp = shakeAmplitudeAt(sec - LAMP_VEIL_TOTAL_SEC)
  if (amp <= 0) return { dx: 0, dy: 0 }
  const phase = ((sec % NOISE_SHAKE.waveSec) / NOISE_SHAKE.waveSec) * Math.PI * 2
  return {
    dx: Math.round(Math.cos(phase) * amp * NOISE_SHAKE.dxMax),
    dy: Math.round(Math.sin(phase) * amp * NOISE_SHAKE.dyMax)
  }
}

/** 干扰层画布分辨率（卡片 420×282 的半分辨率 = 均匀 2× 像素拉伸 + pixelated：
 *  雪花颗粒尺寸一致、且重绘代价低；非均匀拉伸会把雪花拉成长条方块） */
const NOISE_CANVAS_W = 210
const NOISE_CANVAS_H = 141
/** 重绘节流（ms）——约 14fps：低频顿挫才是「老式干扰」，60fps 反而像现代噪点 */
const NOISE_FRAME_MIN_MS = 70
/** 雪花剂量（批 3.2 反馈①「太夸张」下调：黑底撒白点 → 密集灰颗粒）。
 *  亮像素（雪花点）比例与亮度区间（58–136，峰值不再刺眼）；其余为底噪 */
const NOISE_DOT_RATIO = 0.08
const NOISE_DOT_MIN = 58
const NOISE_DOT_SPAN = 78
const NOISE_GRAIN_MAX = 30
/** 帧间余晖：前帧**平移后**亮度按此比例衰减，与新帧取 max。
 *  两个作用合而为一：① 荧光粉余辉（软化逐帧硬替换）② 使整体位移可读（无余晖则位移不可见） */
const NOISE_AFTERGLOW = 0.62
/** 灰蓝调着色系数（r/g/b）——冷色雪花，b 恒为 1 */
const NOISE_TINT_R = 0.78
const NOISE_TINT_G = 0.88
/** 行撕裂参数（正式形态；批 3.1 的 A/B 双变体于批 3.5 人类指令「去除 a 模式」后
 *  收敛为唯一路径——撕裂恒在，条数/位移上限随晃动幅度衰减
 *  （锁相后退到微抖残留 1 条 ±2px；`residualAmp` 非零，故非「归零」） */
const NOISE_TEAR_MAX = 3
const NOISE_TEAR_SPAN_PX = 6

/** 暗期黑箱尺寸（6 行 + 收束行 + 头 + 按钮实测满高 282px）：灯未亮时黑箱不"长大" */
const CARD_MIN_HEIGHT_PX = 282

/** 验收/调试接口：时间轴挂在组件根元素上（无全局变量），可 `__tl.seek(t).pause()` 定格采样 */
interface BringupRootEl extends HTMLDivElement {
  __tl?: gsap.core.Timeline
}

/**
 * 干扰目标不透明度（批 3.3：跟随**已展开条数**，纯函数可入库断言）：
 * `peak × 未展开比例`——干扰与「演出呈现出来的进度」同步（而非真实已定数），
 * 于是每展开一条就降一档，「逐步展开逐步自查」的进程感由此恢复。
 */
export function noiseTargetOpacity(revealed: number, total: number): number {
  if (total <= 0) return 0
  const remain = Math.max(0, total - revealed)
  return NOISE_ENVELOPE.peak * (remain / total)
}

export function BlackboxBringup(props: BlackboxBringupProps) {
  const [, force] = useReducer((c: number) => c + 1, 0)
  // 链线生长（§一 动效 #1，≤200ms，一次性）：挂载后置 grown=true 触发 CSS transition
  const [grown, setGrown] = useState(false)
  /**
   * 演出展开游标（批 3.3）：**已展开的启动项条数**——「每一条启动项都有低保」的兑现载体。
   * 由 gsap ticker 推进（见 tick），**不经周期定时器**（守判据⑤口径）；
   * 行渲染只取前 `revealed` 条 ⇒ 逐行显现；干扰强度也随它逐档下降。
   */
  const [revealed, setRevealed] = useState(0)
  /**
   * 演出计时零点（**必须与动画同源**）：批 3.2 实测教训——原实现用
   * `useState(() => Date.now())` 在 **render 阶段**取值，而动画在 **effect 阶段**启动，
   * 两者实测相差 ~0.33s（React 首次渲染到 commit 的间隔）⇒ 收尾提前 0.33s 触发，
   * 晃动锁相（0.86+0.95=1.81s）被干扰消失（实测 1.47s）截断。
   * 现统一取 effect 里的 `gsap.ticker.time`，与 paint / 时间轴同源。
   */
  const originRef = useRef(0)

  const rootRef = useRef<BringupRootEl | null>(null)
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const veilRef = useRef<HTMLDivElement | null>(null)
  const noiseRef = useRef<HTMLDivElement | null>(null)
  /** 逐项节拍器的输入（批 3.3）：渲染期同步、ticker 每帧读（不触发重渲） */
  const settledRef = useRef(0)
  const totalRef = useRef(0)
  const reduceRef = useRef(false)

  useEffect(() => props.model.subscribe(force), [props.model])
  useEffect(() => setGrown(true), [])

  // 上电演出时间轴（挂载一次；卸载 revert + 摘除 ticker）
  useEffect(() => {
    const root = rootRef.current
    const veil = veilRef.current
    const noise = noiseRef.current
    const canvas = canvasRef.current
    if (!root || !veil || !noise || !canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    const origin = gsap.ticker.time
    originRef.current = origin
    const img = ctx.createImageData(NOISE_CANVAS_W, NOISE_CANVAS_H)
    // 帧间亮度双缓冲（ping-pong）：本帧读上一帧、写本帧——**必须读写分离**，
    // 否则「按 (dx,dy) 平移采样」会读到本帧刚写入的行（连锁污染），位移失效。
    const N = NOISE_CANVAS_W * NOISE_CANVAS_H
    const bufs = [new Float32Array(N), new Float32Array(N)]
    let frame = 0
    let lastPaint = Number.NEGATIVE_INFINITY
    const paint = (): void => {
      const now = gsap.ticker.time
      if (now * 1000 - lastPaint < NOISE_FRAME_MIN_MS) return
      lastPaint = now * 1000
      // 晃动（批 3.2）：灯亮起才开始（此前被黑幕压着，晃了也看不见），幅度走锁相包络；
      // 相位按真实时间取（节流抖动不影响波形）。位移 = shakeOffsetAt（纯函数，单测覆盖）
      const elapsed = now - origin
      const amp = shakeAmplitudeAt(elapsed - LAMP_VEIL_TOTAL_SEC)
      const { dx, dy } = shakeOffsetAt(elapsed)
      const src = bufs[frame & 1]
      const dst = bufs[(frame + 1) & 1]
      frame++
      const d = img.data
      for (let y = 0; y < NOISE_CANVAS_H; y++) {
        const sy = y - dy
        const srcRow = sy >= 0 && sy < NOISE_CANVAS_H ? sy * NOISE_CANVAS_W : -1
        for (let x = 0; x < NOISE_CANVAS_W; x++) {
          const sx = x - dx
          const glow =
            srcRow >= 0 && sx >= 0 && sx < NOISE_CANVAS_W ? src[srcRow + sx] * NOISE_AFTERGLOW : 0
          const fresh =
            Math.random() < NOISE_DOT_RATIO
              ? NOISE_DOT_MIN + Math.random() * NOISE_DOT_SPAN
              : Math.random() * NOISE_GRAIN_MAX
          const v = fresh > glow ? fresh : glow
          const p = y * NOISE_CANVAS_W + x
          dst[p] = v
          const i = p * 4
          d[i] = v * NOISE_TINT_R
          d[i + 1] = v * NOISE_TINT_G
          d[i + 2] = v
          d[i + 3] = 255
        }
      }
      ctx.putImageData(img, 0, 0)
      // 观测钩子：把本帧实际算出的位移写到 dataset（验收探针据此验证「晃一小段 → 锁相」
      // 的装配正确性；React 不管理 canvas 的 dataset，不会被重渲覆盖）
      canvas.dataset.shake = `${dx},${dy}`
      // 行撕裂（批 3.5 起唯一形态，原 B 变体）：随晃动幅度衰减
      // （锁相后退到微抖残留 1 条，不再固定强度闪到最后一刻）
      if (amp > 0.02) {
        const tears = Math.max(1, Math.round(NOISE_TEAR_MAX * amp))
        for (let k = 0; k < tears; k++) {
          const y = Math.floor(Math.random() * (NOISE_CANVAS_H - 3))
          const h = 1 + Math.floor(Math.random() * (1 + 2 * amp))
          const off = Math.round((Math.random() - 0.5) * 2 * NOISE_TEAR_SPAN_PX * amp)
          if (off !== 0) ctx.drawImage(canvas, 0, y, NOISE_CANVAS_W, h, off, y, NOISE_CANVAS_W, h)
        }
      }
    }
    paint()

    // 逐项节拍器 + 强度融合（批 3.3）：**每一条启动项都有低保**——
    // 游标每 ITEM_BEAT_SEC 才推进一条（真实瞬间全定也不加速），真实更慢时则跟随真实。
    // 为什么不用 gsap tween 链：游标是**连续时间函数**，tween 只能表达离散端点；
    // 而「逐项阶梯」需要被抹平——指数趋近一箭双雕（既融合又软着陆）。
    let cur: number = NOISE_ENVELOPE.peak
    let breathFired = false
    let lastRevealed = -1
    const tick = (): void => {
      const elapsed = gsap.ticker.time - origin
      const rev = revealedCountAt(settledRef.current, elapsed)
      if (rev !== lastRevealed) {
        lastRevealed = rev
        setRevealed(rev) // 推进「逐行显现」（ticker 驱动，非周期定时器）
      }
      const target = noiseTargetOpacity(rev, totalRef.current)
      cur += (target - cur) * NOISE_ENVELOPE.follow
      if (cur < 0.001) cur = 0
      noise.style.opacity = String(cur)
      // 呼吸（批 3.1 裁决②，触发点由本状态机承担）：强度首次趋近 0 时触发一次
      if (!breathFired && cur <= 0.02) {
        breathFired = true
        gsap.to(veil, {
          opacity: NOISE_ENVELOPE.breathOpacity,
          duration: NOISE_ENVELOPE.breathSec,
          ease: NOISE_ENVELOPE.breathEase,
          yoyo: true,
          repeat: 1
        })
      }
    }

    const mm = gsap.matchMedia()
    // 两条互补条件：保证任一环境下 handler 必被调用（只写 reduce 单条件时，
    // 正常环境（no-preference）不匹配 → 时间轴根本不会创建）
    mm.add({ ok: '(prefers-reduced-motion: no-preference)', reduce: '(prefers-reduced-motion: reduce)' }, (c) => {
      const reduce = !!c.conditions?.reduce
      reduceRef.current = reduce
      const tl = gsap.timeline({ paused: reduce })
      if (reduce) {
        // 减动效：直接落到终态（内容可见、无干扰），不留中间帧
        gsap.set(veil, { opacity: 0 })
        gsap.set(noise, { opacity: 0 })
      } else {
        tl.set(veil, { opacity: LAMP_VEIL_KEYFRAMES[0].v }, 0)
        let at = 0
        for (const k of LAMP_VEIL_KEYFRAMES) {
          tl.to(veil, { opacity: k.v, duration: k.d, ease: k.ease ?? 'none' }, at)
          at += k.d
        }
        // 干扰只定初值：强度随后全部由「双轴融合 tick」接管（批 3.3），
        // 时间轴上不再有任何干扰衰减 tween
        tl.set(noise, { opacity: NOISE_ENVELOPE.peak }, 0)
        gsap.ticker.add(paint)
        gsap.ticker.add(tick)
      }
      root.__tl = tl
      return () => {
        delete root.__tl
        gsap.ticker.remove(paint)
        gsap.ticker.remove(tick)
      }
    })

    return () => {
      mm.revert()
      gsap.ticker.remove(paint)
      gsap.ticker.remove(tick)
    }
  }, [])

  const items = props.model.items()
  const outcome = props.model.outcome()
  // 逐项节拍器的输入（批 3.3）：渲染期同步 ref，tick 每帧读
  const settledCount = items.filter((i) => i.status !== 'PENDING').length
  settledRef.current = settledCount
  totalRef.current = items.length
  // 渐进展开（2026-09-20；批 3.3 加低保节拍）：已定项按空间序**取前 `revealed` 条**——
  // 真实瞬间全定时也不会一次全铺，而是每项一个低保节拍逐行显现
  const visibleItems = items
    .map((item, i) => ({ item, i }))
    .filter(({ item }) => item.status !== 'PENDING')
    .slice(0, revealed)

  const wrap: CSSProperties = {
    position: 'fixed',
    left: '50%',
    top: '50%',
    transform: 'translate(-50%, -50%)',
    background: COLOR_BG,
    border: `1px solid ${COLOR_BORDER}`,
    padding: 14,
    minWidth: 420,
    minHeight: CARD_MIN_HEIGHT_PX,
    zIndex: 1300,
    fontFamily: FONT_STACK,
    fontSize: 11,
    color: COLOR_PRESENT,
    textAlign: 'left',
    WebkitAppRegion: 'no-drag'
  } as CSSProperties

  // 成员名 = 词本显示名（MEMBER_DISPLAY，措辞层 P3）；动作段 = 探针动作短语
  // （PROBE_ACTION_PHRASE，词本九条全覆盖探针，缺一转红）；词本未命中示探针码原码（fail-visible）
  const probeActionOf = (m: BringupItemView['member']): string => {
    const probeId = m === 'DEV' ? 'N7' : chainSegmentOf(m).probeId
    return PROBE_ACTION_PHRASE[probeId] ?? probeId
  }

  // 收束行（如实三分，绝不提前宣告 ALIVE；计数基于全量六项而非可见行）
  const failedCount = items.filter((i) => i.status === 'FAILED').length
  const unknownCount = items.filter((i) => i.status === 'UNKNOWN').length
  const outcomeLine = outcome.alive
    ? '▕ EUREKA ALIVE'
    : failedCount > 0
      ? `▕ ${failedCount} 项不在 · 常驻链持续示赤`
      : unknownCount > 0
        ? `▕ ${unknownCount} 项不明（问不到，未确证不在）· 常驻链示暗`
        : '▕ 等待全部就绪…'

  return (
    <div
      ref={rootRef}
      data-blackbox="bringup"
      data-revealed={revealed}
      data-pending={items.length - settledCount}
      style={wrap}>
      {/* ② 干扰层：canvas 雪花铺满卡片（位于卡片底之上、内容层之下）——被黑幕压住，
          故「灯亮起」的那一刻才是干扰被看见的时刻 */}
      <div
        ref={noiseRef}
        style={{
          position: 'absolute',
          inset: 0,
          zIndex: 1,
          opacity: NOISE_ENVELOPE.peak,
          pointerEvents: 'none',
          mixBlendMode: 'screen'
        }}>
        <canvas
          ref={canvasRef}
          width={NOISE_CANVAS_W}
          height={NOISE_CANVAS_H}
          style={{ display: 'block', width: '100%', height: '100%', imageRendering: 'pixelated' }}
        />
      </div>
      {/* 内容层（真实行/收束行/按钮）——位于干扰之上、黑幕之下 */}
      <div style={{ position: 'relative', zIndex: 2 }}>
        <div style={{ color: 'rgba(200,194,165,.55)', letterSpacing: '.14em', marginBottom: 10 }}>
          {BRINGUP_LABEL.title}
        </div>
        {/* 链线生长（一次性，≤200ms） */}
        <div
          style={{
            height: 1,
            width: grown ? CHAIN_TOTAL_WIDTH_PX : 0,
            background: COLOR_PRESENT,
            transition: 'width .2s linear',
            marginBottom: 12
          }}
        />
        {visibleItems.map(({ item }) => {
          const mark = statusMark(item)
          const res = `${mark.ch} ${item.label}　${item.costLabel}`
          return (
            <div
              key={item.member}
              style={{
                display: 'grid',
                gridTemplateColumns: '1fr auto',
                gap: 8,
                alignItems: 'center',
                borderTop: '1px solid rgba(200,194,165,.07)',
                padding: '5px 0'
              }}>
              <div style={{ color: 'rgba(200,194,165,.55)' }}>
                {`░ ${MEMBER_DISPLAY[item.member]} · ${probeActionOf(item.member)}`}
              </div>
              <div style={{ color: mark.color }}>{res}</div>
            </div>
          )
        })}
        {/* 收束行：全就绪且到 T_end → EUREKA ALIVE；否则如实等待或如实收束（§5.1 绝不提前宣告） */}
        <div
          style={{
            display: 'grid',
            gridTemplateColumns: '1fr auto',
            borderTop: '1px solid rgba(200,194,165,.14)',
            padding: '5px 0',
            color: outcome.alive ? COLOR_PRESENT : 'rgba(200,194,165,.55)'
          }}>
          <div>{outcomeLine}</div>
          <div />
        </div>
        <div style={{ marginTop: 12 }}>
          <button
            onClick={props.onSkip}
            style={{
              background: 'none',
              border: `1px solid ${COLOR_BORDER}`,
              color: COLOR_PRESENT,
              fontFamily: FONT_STACK,
              fontSize: 11,
              padding: '4px 12px',
              cursor: 'pointer',
              letterSpacing: '.08em',
              borderRadius: 0
            }}>
            {`[ ${BRINGUP_LABEL.skip} ]`}
          </button>
        </div>
      </div>
      {/* ③ 黑幕（灯）：最上层纯黑覆盖；不透明度 1 = 原本全黑，0 = 灯已亮起。
          指针事件穿透（pointerEvents:none）——暗期「跳过」按钮虽不可见但仍可点，
          不制造"演出期无法中止"的死角 */}
      <div
        ref={veilRef}
        style={{
          position: 'absolute',
          inset: 0,
          zIndex: 3,
          background: '#000',
          opacity: LAMP_VEIL_KEYFRAMES[0].v,
          pointerEvents: 'none'
        }}
      />
    </div>
  )
}

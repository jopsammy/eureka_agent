// storm.6a1.test.ts——G-6a Task 6a-1 风暴族①②（先红后绿双臂同族对照，红绿同一注入器
// = 仪器不变原则，增强A §A3.3）。
//
// ① 10k 写入风暴（full=10_000 写 / default=1_380 写，同构缩比）：
//   注入器按轮定速（每轮补足 MIN_ROUND_MS=1200ms——标定：合并窗 ∈(292,840)ms，
//   本族两次实测 + G-1a，见 stressUtils.MIN_ROUND_MS 注释）——同文件重复写间距
//   与机器速度无关，结构性避开引擎合并窗与 100ms 防抖窗，红绿差异全部来自
//   guard 内容指纹语义（确定性、零时序依赖）：
//   - 阶段A 摸盘风暴：touchFiles × rounds 次**同内容重写**（mtime 变/hash 不变，
//     构建工具 touch/格式化 no-op 的真实形态）；
//   - 阶段B 真变风暴：changeFiles × rounds 次**变内容重写**（每轮新内容）。
//   红臂（无防护形态）= 裸 ParcelEngineAdapter 直发计数（无 debouncer/guard）：
//     反例 = 引擎对同内容重写照发事件（≈1.1×写入，G-1a C3 实测 11039/10000），
//     uniq 口径 5.5× ≫ 绿档常数 2——无 guard 时 IPC/面板重建洪泛。
//   绿臂 = 全链 engine → Debouncer(100ms 生产窗) → FileViewGuard → FrameEmitter：
//     阶段A 被 guard hash 终判全部吸收（0 帧）；阶段B 真变化恰好 (rounds-1)×changeFiles
//     帧全透传（首轮建基线 = 未 seed 设计语义）——收帧收敛且不假闭合。
//     M5 三件套：消化<10s / 期间 M3 p99<50ms / 收帧比≤2（对写入口径）。
// ② 1k rename 风暴：
//   红臂 = 裸引擎实测 rename 非原子（delete+create 成对，rawEvents ≥1.5×renames），
//     证伪「rename=1 事件」天真假设——≤2 常数的存在依据（增强A §A2.1 M5 注：
//     给 rename 成对事件留一倍余量）。
//   绿臂 = 全链下收帧比 ≤2×renames 且 = 1×renames 精确（每 rename 恰好 unlink 帧；
//     add 侧未 seed → guard 建基线不出帧 = 设计语义）。
//
// 消化终点 = waitQuiet 结构性静默判定（计数 300ms=3× 防抖窗无增长），非固定 sleep。
//
// 跑法：默认短周期；正式全量（测量 JSON 落 test_reports/f7_stress_20260912/storm/）：
//   $env:F7_STRESS='full'; python launcher.py pnpm vitest run src/host/__tests__/stress/storm.6a1.test.ts
import { mkdirSync, rmSync, writeFileSync } from 'node:fs'
import { rename as renameAsync, writeFile as writeFileAsync } from 'node:fs/promises'
import { join } from 'node:path'

import { afterAll, describe, expect, it } from 'vitest'

import { DEBOUNCE_MS } from '../../../shared/clocks'
import type { FsEventFrame } from '../../../shared/protocol'
import type { EngineFault } from '../../engine/engineAdapter'
import { ParcelEngineAdapter } from '../../engine/parcelEngineAdapter'
import { FrameEmitter } from '../../pipeline/frameEmitter'
import { HostPipeline } from '../../pipeline/hostPipeline'
import {
  DIGEST_LIMIT_MS,
  FRAME_RATIO_GREEN,
  LOOP_P99_GREEN_MS,
  MIN_ROUND_MS,
  RecordsPort,
  SCALE,
  STRESS_CONFIG,
  STRESS_FULL,
  TREES_ROOT,
  evidenceLog,
  startLoopHistogram,
  totalWrites,
  waitFor,
  waitQuiet,
  writeEvidence
} from './stressUtils'

const STORM_ROOT = join(TREES_ROOT, 'storm')
/** 阶段A 同内容重写的固定内容（每轮写入相同字节 → hash 不变）。 */
const TOUCH_CONTENT = 'touch-storm-invariant-content'

function round2(n: number): number {
  return Math.round(n * 100) / 100
}

interface WriteStormMetrics {
  arm: string
  writes: number
  uniqTouched: number
  frames: number
  batches: number
  faults: string[]
  errors: number
  injectMs: number
  digestMs: number
  loop: { p50: number; p95: number; p99: number; max: number }
  ratioWrites: number
  ratioUniq: number
}

/** 建树（引擎挂载前建齐，安装期零事件）。 */
function buildWriteTree(
  dir: string,
  touch: number,
  change: number
): { touchPaths: string[]; changePaths: string[] } {
  mkdirSync(dir, { recursive: true })
  const touchPaths: string[] = []
  const changePaths: string[] = []
  for (let i = 0; i < touch; i++) {
    const p = join(dir, `touch_${i}.txt`)
    writeFileSync(p, 'init')
    touchPaths.push(p)
  }
  for (let i = 0; i < change; i++) {
    const p = join(dir, `change_${i}.txt`)
    writeFileSync(p, 'init')
    changePaths.push(p)
  }
  return { touchPaths, changePaths }
}

/**
 * 风暴注入器（红绿两臂逐字共用）：阶段A 同内容重写 rounds 轮 → 阶段B 变内容
 * rounds 轮。顺序 await 单 writer（G-1a 探针同构）+ 按轮定速（每轮补足
 * MIN_ROUND_MS——同文件重复写间距的决定性下界，非 sleep 撞概率：输出断言
 * 全部基于计数，定速只是输入整形）。
 */
async function injectWriteStorm(
  touchPaths: readonly string[],
  changePaths: readonly string[],
  rounds: number
): Promise<{ injectMs: number; lastWriteAt: number }> {
  const t0 = performance.now()
  for (let r = 0; r < rounds; r++) {
    const rt = performance.now()
    for (const p of touchPaths) await writeFileAsync(p, TOUCH_CONTENT)
    const elapsed = performance.now() - rt
    if (r < rounds - 1 && elapsed < MIN_ROUND_MS) {
      await new Promise((res) => setTimeout(res, MIN_ROUND_MS - elapsed))
    }
  }
  let lastWriteAt = performance.now()
  for (let r = 0; r < rounds; r++) {
    const rt = performance.now()
    for (const p of changePaths) await writeFileAsync(p, `changed-content-round-${r}`)
    lastWriteAt = performance.now() // 末次写入时刻（消化期测量起点；末轮不定速）
    const elapsed = performance.now() - rt
    if (r < rounds - 1 && elapsed < MIN_ROUND_MS) {
      await new Promise((res) => setTimeout(res, MIN_ROUND_MS - elapsed))
    }
  }
  return { injectMs: performance.now() - t0, lastWriteAt }
}

describe('6a-1① 10k 写入风暴（先红后绿）', () => {
  /** 红臂原始事件数（绿臂对照收敛比的同跑基准）。 */
  let redRawEvents = 0

  afterAll(() => {
    rmSync(join(STORM_ROOT, 'write_red'), { recursive: true, force: true })
    rmSync(join(STORM_ROOT, 'write_green'), { recursive: true, force: true })
  })

  it('红臂：裸引擎直发——同内容重写照发事件（收帧无收敛反例）', async () => {
    const dir = join(STORM_ROOT, 'write_red')
    const { touchPaths, changePaths } = buildWriteTree(dir, SCALE.touchFiles, SCALE.changeFiles)
    const writes = totalWrites(SCALE)
    const uniqTouched = SCALE.touchFiles + SCALE.changeFiles

    const faults: EngineFault[] = []
    const eng = new ParcelEngineAdapter({ onFault: (f) => faults.push(f) })
    let rawEvents = 0
    let lastEventAt = 0
    eng.onFrames((frames: FsEventFrame[]) => {
      rawEvents += frames.length
      lastEventAt = performance.now()
    })
    const check = await eng.start(STRESS_CONFIG)
    expect(check.ok).toBe(true)
    eng.watchRoots([dir])
    await eng.settled()

    const loop = startLoopHistogram()
    const { injectMs, lastWriteAt } = await injectWriteStorm(touchPaths, changePaths, SCALE.rounds)
    await waitQuiet(() => rawEvents, 300, 120_000, '红臂风暴消化')
    const snap = loop.snapshot()
    loop.h.disable()
    await eng.close()

    redRawEvents = rawEvents
    const result: WriteStormMetrics = {
      arm: 'red-bare-engine',
      writes,
      uniqTouched,
      frames: rawEvents,
      batches: rawEvents, // 无防护形态 = 每事件一帧直发 postMessage（虚拟批计数）
      faults: faults.map((f) => f.kind),
      errors: 0,
      injectMs: round2(injectMs),
      digestMs: round2(lastEventAt - lastWriteAt),
      loop: snap,
      ratioWrites: round2(rawEvents / writes),
      ratioUniq: round2(rawEvents / uniqTouched)
    }
    evidenceLog('write-storm-red', result)

    // 红锚前置条件：本规模无溢出（G-1a C3 10k 实测零溢出，11039 事件全量投递）
    expect(faults).toEqual([])
    // 反例①：收帧无收敛——引擎对同内容重写照发事件（≥0.8×写入；
    //   G-1a C3 同机实测 1.10×=11039/10000，阈值留 1.375× 下界余量）
    expect(rawEvents).toBeGreaterThanOrEqual(writes * 0.8)
    // 反例②：uniq 口径收帧比 > 绿档常数 2（真变化数口径 M5 字面判据下
    //   无防护形态 = 5.5×uniq 的 IPC/重建洪泛）
    expect(rawEvents / uniqTouched).toBeGreaterThan(FRAME_RATIO_GREEN)
  }, STRESS_FULL ? 300_000 : 120_000)

  it('绿臂：全链——摸盘风暴零帧 + 真变风暴全透传 + M5 三件套达标', async () => {
    const dir = join(STORM_ROOT, 'write_green')
    const { touchPaths, changePaths } = buildWriteTree(dir, SCALE.touchFiles, SCALE.changeFiles)
    const writes = totalWrites(SCALE)
    const uniqTouched = SCALE.touchFiles + SCALE.changeFiles
    // 结构精确期望：阶段B 首轮 guard 建基线（未 seed 设计语义：面板未打开的文件
    // 首轮事件以磁盘现值建基线不出帧），后续 rounds-1 轮真变化每轮每文件恰好 1 帧
    // （按轮定速间距 ≥1200ms ≫ 100ms 防抖窗 → 无窗口合并；内容每轮必变 → guard 必 reloaded）。
    const expectedFrames = (SCALE.rounds - 1) * SCALE.changeFiles

    const faults: EngineFault[] = []
    const errors: string[] = []
    const port = new RecordsPort()
    const pipeline = new HostPipeline({
      emitter: new FrameEmitter(port),
      debounceMs: DEBOUNCE_MS, // 生产窗 100ms（clocks.ts 单点，不缩短——压测即生产口径）
      onError: (e, stage) => errors.push(`${stage}:${String(e)}`)
    })
    pipeline.noteRoots([dir])
    const eng = new ParcelEngineAdapter({ onFault: (f) => faults.push(f) })
    eng.onFrames((frames) => pipeline.onEngineFrames(frames))
    const check = await eng.start(STRESS_CONFIG)
    expect(check.ok).toBe(true)
    eng.watchRoots([dir])
    await eng.settled()

    const loop = startLoopHistogram()
    const { injectMs, lastWriteAt } = await injectWriteStorm(touchPaths, changePaths, SCALE.rounds)
    // 消化终点 = 计数达标轮询（确定性：processEvents 为异步尾延，waitQuiet 静默窗
    // 可能在管线排空前误判——FULL 首跑 rename 臂 553/1000 实证该测量缺陷）。
    // 丢帧则超时 FAIL = fail-visible，不产生静默绿。
    await waitFor(() => port.frames().length >= expectedFrames, 60_000, '绿臂风暴消化（帧数达标）')
    const snap = loop.snapshot()
    loop.h.disable()
    const digestMs = port.lastBatchAt - lastWriteAt
    await eng.close()
    pipeline.dispose()

    const frames = port.frames()
    const result: WriteStormMetrics = {
      arm: 'green-full-pipeline',
      writes,
      uniqTouched,
      frames: frames.length,
      batches: port.batches(),
      faults: faults.map((f) => f.kind),
      errors: errors.length,
      injectMs: round2(injectMs),
      digestMs: round2(digestMs),
      loop: snap,
      ratioWrites: round2(frames.length / writes),
      ratioUniq: round2(frames.length / uniqTouched)
    }
    evidenceLog('write-storm-green', result)
    writeEvidence('storm', 'write_storm_red_green.json', {
      scale: SCALE,
      full: STRESS_FULL,
      expectedFrames,
      redRawEvents,
      green: result,
      calibration: {
        DIGEST_LIMIT_MS: 'M5 绿档<10s（增强A §A2.1：防抖窗×批次数经验上界）',
        LOOP_P99_GREEN_MS: 'M3 绿档<50ms（48ms@60Hz 三帧手感预算；G-1a C3 风暴实测 31.26ms）',
        frameRatio: 'M5 ≤2（对写入口径，B-1 级3处置回填 baseline_table.md L77）'
      }
    })

    expect(faults).toEqual([])
    // 核心绿断言①：阶段A 摸盘风暴被 guard hash 终判全吸收 + 阶段B 真变化恰好
    // (rounds-1)×changeFiles 帧——收敛与透传同一断言钉死（少 = 丢帧假闭合，多 = 未收敛）
    expect(frames.length).toBe(expectedFrames)
    // 核心绿断言②：相对红臂收敛 ≤20%（full 期望 ~800/11000 ≈ 0.07；
    //   default ~200/1500 ≈ 0.13；0.2 阈值对两档均留 ≥1.5× 余量）
    expect(frames.length).toBeLessThanOrEqual(redRawEvents * 0.2)
    // M5③ 收帧比 ≤2（对写入口径）——0.08 量级，字面绿档宽余成立
    expect(frames.length / writes).toBeLessThanOrEqual(FRAME_RATIO_GREEN)
    // M5① 消化时间：末次写入 → 末批 frame-batch < 10s
    expect(digestMs).toBeLessThan(DIGEST_LIMIT_MS)
    // M5② 期间 M3：loop delay p99 < 50ms（含 guard 10k 次 stat+hash 负载）
    expect(snap.p99).toBeLessThan(LOOP_P99_GREEN_MS)
    // 契约面：全部帧为 change 且 content/hash 同现（guard reloaded 语义）
    for (const f of frames) {
      expect(f.kind).toBe('change')
      expect(typeof f.content).toBe('string')
      expect(typeof f.hash).toBe('string')
    }
  }, STRESS_FULL ? 300_000 : 120_000)
})

describe('6a-1② 1k rename 风暴（成对事件，收帧比≤2 合理性实测）', () => {
  afterAll(() => {
    rmSync(join(STORM_ROOT, 'rename_red'), { recursive: true, force: true })
    rmSync(join(STORM_ROOT, 'rename_green'), { recursive: true, force: true })
  })

  /** 建树（引擎挂载前建齐）。 */
  function buildRenameTree(dir: string, n: number): string[] {
    mkdirSync(dir, { recursive: true })
    const oldPaths: string[] = []
    for (let i = 0; i < n; i++) {
      const p = join(dir, `ra_${i}.txt`)
      writeFileSync(p, `r${i}`)
      oldPaths.push(p)
    }
    return oldPaths
  }

  it('红臂：裸引擎实测 rename 非原子——delete+create 成对（≥1.5×renames）', async () => {
    const dir = join(STORM_ROOT, 'rename_red')
    const oldPaths = buildRenameTree(dir, SCALE.renames)
    const faults: EngineFault[] = []
    const eng = new ParcelEngineAdapter({ onFault: (f) => faults.push(f) })
    let rawEvents = 0
    const kinds = { add: 0, change: 0, unlink: 0 }
    eng.onFrames((frames: FsEventFrame[]) => {
      rawEvents += frames.length
      for (const f of frames) kinds[f.kind]++
    })
    expect((await eng.start(STRESS_CONFIG)).ok).toBe(true)
    eng.watchRoots([dir])
    await eng.settled()

    const loop = startLoopHistogram()
    const t0 = performance.now()
    for (let i = 0; i < oldPaths.length; i++) {
      await renameAsync(oldPaths[i], join(dir, `rb_${i}.txt`))
    }
    const injectMs = performance.now() - t0
    await waitQuiet(() => rawEvents, 300, 60_000, 'rename 红臂消化')
    const snap = loop.snapshot()
    loop.h.disable()
    await eng.close()

    const result = {
      arm: 'red-bare-engine-rename',
      renames: SCALE.renames,
      rawEvents,
      kinds,
      injectMs: round2(injectMs),
      loop: snap,
      ratioRenames: round2(rawEvents / SCALE.renames)
    }
    evidenceLog('rename-storm-red', result)

    expect(faults).toEqual([])
    // 反例：rename 非单事件——成对 delete+create（「1 事件/rename」天真假设证伪；
    // 阈值 1.5× = 成对语义 2× 的 75% 下界，吸收 OS 投递形态抖动）
    expect(rawEvents).toBeGreaterThanOrEqual(SCALE.renames * 1.5)
  }, 120_000)

  it('绿臂：全链收帧 = 1×renames 精确（每 rename 恰好 unlink 帧；≤2 常数成立）', async () => {
    const dir = join(STORM_ROOT, 'rename_green')
    const oldPaths = buildRenameTree(dir, SCALE.renames)
    const faults: EngineFault[] = []
    const errors: string[] = []
    const port = new RecordsPort()
    const pipeline = new HostPipeline({
      emitter: new FrameEmitter(port),
      debounceMs: DEBOUNCE_MS,
      onError: (e, stage) => errors.push(`${stage}:${String(e)}`)
    })
    pipeline.noteRoots([dir])
    const eng = new ParcelEngineAdapter({ onFault: (f) => faults.push(f) })
    eng.onFrames((frames) => pipeline.onEngineFrames(frames))
    expect((await eng.start(STRESS_CONFIG)).ok).toBe(true)
    eng.watchRoots([dir])
    await eng.settled()

    const loop = startLoopHistogram()
    const t0 = performance.now()
    for (let i = 0; i < oldPaths.length; i++) {
      await renameAsync(oldPaths[i], join(dir, `rb_${i}.txt`))
    }
    const injectMs = performance.now() - t0
    const lastRenameAt = performance.now()
    // 消化终点 = 计数达标轮询（确定性；每 rename 恰好 1 unlink 帧 → 达标即排空，
    // 丢帧则超时 FAIL）。前置条件 faults==0 ⇒ 引擎侧零丢失（RDC 丢帧必伴随
    // overflow 信号），管线全透传 ⇒ 终值恰为 renames。
    await waitFor(() => port.frames().length >= SCALE.renames, 60_000, 'rename 绿臂消化（帧数达标）')
    const digestMs = port.lastBatchAt - lastRenameAt
    const snap = loop.snapshot()
    loop.h.disable()
    await eng.close()
    pipeline.dispose()

    const frames = port.frames()
    const unlinkPaths = new Set(frames.filter((f) => f.kind === 'unlink').map((f) => String(f.path)))
    const result = {
      arm: 'green-full-pipeline-rename',
      renames: SCALE.renames,
      frames: frames.length,
      unlinkFrames: unlinkPaths.size,
      batches: port.batches(),
      errors: errors.length,
      injectMs: round2(injectMs),
      digestMs: round2(digestMs),
      loop: snap,
      ratioRenames: round2(frames.length / SCALE.renames)
    }
    evidenceLog('rename-storm-green', result)
    writeEvidence('storm', 'rename_storm_red_green.json', { scale: SCALE, full: STRESS_FULL, green: result })

    expect(faults).toEqual([])
    // M5 收帧比 ≤2（rename 成对余量口径，增强A §A2.1 M5 注）
    expect(frames.length).toBeLessThanOrEqual(FRAME_RATIO_GREEN * SCALE.renames)
    // 失败可见下界 + 精确性：每 rename 恰好 1 unlink 帧且集合 = 全部旧路径
    // （旧路径消失必须可见，不得静默丢帧；add 侧未 seed 不出帧 = 设计语义）
    expect(frames.length).toBe(SCALE.renames)
    expect(unlinkPaths.size).toBe(SCALE.renames)
    // 期间 M3 不劣化（rename 风暴同为风暴负载）
    expect(snap.p99).toBeLessThan(LOOP_P99_GREEN_MS)
  }, 120_000)
})

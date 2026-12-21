// pathological.6a2.test.ts——G-6a Task 6a-2 病态树族（逐形态零崩溃零失控 + V1 追加）。
//
// 形态清单（tasks.md L79）：
//   P1 深嵌套 >50 层 / P2 CJK 长路径 / P3 万级平铺单目录（创建风暴=失控探针 +
//      哨兵自愈验证）/ P4 符号链接环（junction，平台不支持则登记）/
//   V1 长路径事件可达性：≥260 UTF-16 字符路径在 \\?\ 前缀下事件必达（绿臂），
//      红臂 = 子进程 fixture 双臂（A: glob ignore 长路径崩溃=#250 形态本族重跑；
//      B: root 无前缀订阅的事件可达性实测——G-3a 三臂未测形态）；
//   R1 真实树（d:\eureka_agent，34,936 文件）忽略目录风暴实测（no-glob 原始事件
//      吞吐/loop 影响，「超标则启用混合过滤」判据核验证据；FULL 限定）。
//
// 零崩溃判定 = 测试进程存活至断言点（napi 崩溃=进程死亡，vitest 直接报红，
// 不存在静默路径）；零失控 = 事件计数有界断言（各形态逐条标注上界依据）。
//
// 跑法：默认短周期（P3 平铺 1200 文件；R1 真实树跳过）；正式全量：
//   $env:F7_STRESS='full'; python launcher.py pnpm vitest run src/host/__tests__/stress/pathological.6a2.test.ts
import { spawn } from 'node:child_process'
import { mkdirSync, rmSync, symlinkSync, writeFileSync } from 'node:fs'
import { writeFile as writeFileAsync } from 'node:fs/promises'
import { join } from 'node:path'

import * as parcelWatcher from '@parcel/watcher'
import { afterAll, describe, expect, it } from 'vitest'

import { toExtendedPathPrefixed } from '../../../shared/pathNorm'
import type { FsEventFrame } from '../../../shared/protocol'
import type { EngineFault } from '../../engine/engineAdapter'
import { ParcelEngineAdapter } from '../../engine/parcelEngineAdapter'
import {
  FRAME_WAIT_MS,
  REPO_ROOT,
  SCALE,
  STRESS_CONFIG,
  STRESS_DIR,
  STRESS_FULL,
  TREES_ROOT,
  evidenceLog,
  sleep,
  startLoopHistogram,
  waitFor,
  waitQuiet,
  writeEvidence
} from './stressUtils'

const PATHO_ROOT = join(TREES_ROOT, 'pathological')

function round2(n: number): number {
  return Math.round(n * 100) / 100
}

/** 挂载引擎 + 收集帧/故障的通用骨架。 */
async function mountEngine(dir: string): Promise<{
  eng: ParcelEngineAdapter
  frames: FsEventFrame[]
  faults: EngineFault[]
  mountMs: number
}> {
  const faults: EngineFault[] = []
  const eng = new ParcelEngineAdapter({ onFault: (f) => faults.push(f) })
  const frames: FsEventFrame[] = []
  eng.onFrames((f) => frames.push(...f))
  const check = await eng.start(STRESS_CONFIG)
  expect(check.ok).toBe(true)
  const t0 = performance.now()
  eng.watchRoots([dir])
  await eng.settled()
  return { eng, frames, faults, mountMs: performance.now() - t0 }
}

/** 帧到达等待（FRAME_WAIT_MS 标定见 stressUtils；失败 = 窗口化 FAIL）。 */
async function awaitFrame(frames: FsEventFrame[], pathSuffix: string): Promise<FsEventFrame> {
  const t0 = Date.now()
  while (Date.now() - t0 < FRAME_WAIT_MS) {
    const hit = frames.find((f) => f.path.endsWith(pathSuffix))
    if (hit) return hit
    await sleep(50)
  }
  throw new Error(`帧未在 ${FRAME_WAIT_MS}ms 内到达：*${pathSuffix}（已收 ${frames.length} 帧）`)
}

// ---------------------------------------------------------------------------
// P1 深嵌套 >50 层
// ---------------------------------------------------------------------------
describe('6a-2 P1 深嵌套 >50 层', () => {
  const DEPTH = 60 // 任务要求 >50；取 60（1.2× 余量）。段名单字符 'd' 重复——
  // 60 层 × 2 字符 = 120 + 基座 ~80 ≈ 200 字符 < 260（隔离变量：本形态只验深度，
  // 长度面由 V1 形态承担）
  const dir = join(PATHO_ROOT, 'deep')

  afterAll(() => rmSync(dir, { recursive: true, force: true }))

  it('60 层嵌套树：深层写入帧必达 + 零故障 + 事件有界', async () => {
    let cur = dir
    for (let i = 0; i < DEPTH; i++) {
      cur = join(cur, 'd')
    }
    mkdirSync(cur, { recursive: true })
    const target = join(cur, 'deep_目标文件.txt')

    const { eng, frames, faults, mountMs } = await mountEngine(dir)
    writeFileSync(target, 'v1')
    const frame = await awaitFrame(frames, '/deep_目标文件.txt')
    // 零失控：单文件写入的事件数有界（≤20 = 单文件 add+目录链余量；C0 放大形态 20.6× 为红锚对照）
    await waitQuiet(() => frames.length, 300, 15_000, 'P1 事件退潮')
    expect(faults).toEqual([])
    expect(frame.kind).toBe('add')
    expect(frame.path).not.toContain('\\\\?\\')
    expect(frames.length).toBeLessThanOrEqual(20)
    evidenceLog('p1-deep-nest', { depth: DEPTH, mountMs: round2(mountMs), frames: frames.length, kinds: frames.map((f) => f.kind) })
    writeEvidence('pathological', 'p1_deep_nest.json', { depth: DEPTH, mountMs: round2(mountMs), frames: frames.length })
    await eng.close()
  }, 60_000)
})

// ---------------------------------------------------------------------------
// P2 CJK 长路径
// ---------------------------------------------------------------------------
describe('6a-2 P2 CJK 长路径', () => {
  const dir = join(PATHO_ROOT, 'cjk')

  afterAll(() => rmSync(dir, { recursive: true, force: true }))

  it('CJK 嵌套路径：帧必达 + 路径归一无前缀 + 零故障', async () => {
    const target_dir = join(dir, '监视宿主_中文目录_甲', '深嵌套_子目录_乙', '工作区_丙')
    mkdirSync(target_dir, { recursive: true })
    const target = join(target_dir, '监视文件_甲.txt')

    const { eng, frames, faults } = await mountEngine(dir)
    writeFileSync(target, 'v1-cjk')
    const frame = await awaitFrame(frames, '/监视文件_甲.txt')
    await waitQuiet(() => frames.length, 300, 15_000, 'P2 事件退潮')
    expect(faults).toEqual([])
    expect(frame.path).toContain('监视宿主_中文目录_甲/深嵌套_子目录_乙/工作区_丙')
    expect(frame.path).not.toContain('\\\\?\\')
    expect(frame.path).toBe(frame.path.toLowerCase()) // 归一口径（CJK 不受大小写影响，形态自检）
    evidenceLog('p2-cjk', { frames: frames.length, pathLen: frame.path.length })
    writeEvidence('pathological', 'p2_cjk.json', { frames: frames.length, pathLen: frame.path.length })
    await eng.close()
  }, 60_000)
})

// ---------------------------------------------------------------------------
// P3 万级平铺单目录（创建风暴 = 失控探针 + 哨兵自愈）
// ---------------------------------------------------------------------------
describe('6a-2 P3 平铺单目录创建风暴', () => {
  const dir = join(PATHO_ROOT, 'flat')

  afterAll(() => rmSync(dir, { recursive: true, force: true }))

  it(`${STRESS_FULL ? '10000' : '1200'} 文件平铺创建风暴：溢出自愈 + 哨兵帧全达 + 放大有界`, async () => {
    mkdirSync(dir, { recursive: true })
    const N = SCALE.flatFiles
    // 先挂载后创建——创建过程本身就是事件风暴（病态形态的核心注入）
    const { eng, frames, faults, mountMs } = await mountEngine(dir)
    const loop = startLoopHistogram()
    const t0 = performance.now()
    for (let i = 0; i < N; i++) {
      await writeFileAsync(join(dir, `flat_${i}.txt`), `f${i}`)
    }
    const createMs = performance.now() - t0
    await waitQuiet(() => frames.length, 500, 120_000, 'P3 创建风暴退潮')
    await eng.settled() // N-1 溢出重订阅落停（若发生）
    const eventsAfterCreate = frames.length

    // 哨兵自愈验证：风暴（+可能的溢出重订阅）后新写入必须全达
    const SENTINELS = 50
    for (let i = 0; i < SENTINELS; i++) {
      await writeFileAsync(join(dir, `sentinel_${i}.txt`), `s${i}`)
    }
    const sentinelFrames = () => frames.filter((f) => f.path.includes('/sentinel_'))
    await waitFor(
      () => new Set(sentinelFrames().map((f) => f.path)).size >= SENTINELS,
      30_000,
      'P3 哨兵帧到达'
    )
    const snap = loop.snapshot()
    loop.h.disable()
    const sentinelPaths = new Set(sentinelFrames().map((f) => f.path))

    const result = {
      shape: 'flat-create-storm',
      files: N,
      mountMs: round2(mountMs),
      createMs: round2(createMs),
      events: eventsAfterCreate,
      overflowFaults: faults.filter((f) => f.kind === 'engine-overflow').length,
      sentinelsArrived: sentinelPaths.size,
      loop: snap
    }
    evidenceLog('p3-flat-storm', result)
    writeEvidence('pathological', 'p3_flat_storm.json', { scale: SCALE, full: STRESS_FULL, ...result })

    // 失败关闭/自愈语义：故障只允许 engine-overflow（N-1 已接管重订阅），不允许
    // callback-exception（S-B7 边界失守）
    for (const f of faults) expect(f.kind).toBe('engine-overflow')
    // 零失控：事件放大有界（≤3×创建数；C0 目录重读放大 20.6× 为红锚对照——
    //   parcel 无目录重读，3× 覆盖 create+目录项通知余量）
    expect(eventsAfterCreate).toBeLessThanOrEqual(N * 3)
    // 自愈（三选一(a)）：哨兵 50 个不同路径全覆盖——溢出丢帧后重订阅必须恢复
    // 投递能力；总数有界 ≤2×50（实测单文件创建可产 add+change 两帧，P1 同观测）
    expect(sentinelPaths.size).toBe(SENTINELS)
    expect(sentinelFrames().length).toBeLessThanOrEqual(SENTINELS * 2)
    await eng.close()
  }, STRESS_FULL ? 300_000 : 120_000)
})

// ---------------------------------------------------------------------------
// P4 符号链接环（junction；平台不支持则登记）
// ---------------------------------------------------------------------------
describe('6a-2 P4 符号链接环', () => {
  const dir = join(PATHO_ROOT, 'symlink')
  // 支持性判定在模块作用域（vitest runIf/skipIf 条件在收集期求值，beforeAll 太晚）。
  // 构建动作确定性：junction 免管理员（Windows）；失败即登记「当前不可判定」。
  const real = join(dir, 'real_target')
  mkdirSync(real, { recursive: true })
  let junctionSupported = false
  let junctionError = ''
  try {
    symlinkSync(real, join(real, 'loop'), 'junction')
    junctionSupported = true
  } catch (e) {
    junctionError = String(e)
  }

  afterAll(() => rmSync(dir, { recursive: true, force: true }))

  // 平台不支持 → 显式登记测试（有断言、有证据落盘，非沉默跳过）
  it.runIf(!junctionSupported)('登记：平台不支持 junction——符号链接环形态「当前不可判定」', () => {
    evidenceLog('p4-symlink-unsupported', { junctionSupported, junctionError })
    writeEvidence('pathological', 'p4_symlink_UNSUPPORTED.json', {
      status: '当前不可判定（平台不支持符号链接环构建）',
      junctionError
    })
    expect(junctionError).toBeTruthy()
  })

  it.runIf(junctionSupported)('junction 环（L/loop → L）：帧必达 + 事件有界 + 零崩溃', async () => {
    const { eng, frames, faults } = await mountEngine(dir)
    // 经真实路径写入 3 文件
    for (let i = 0; i < 3; i++) writeFileSync(join(real, `sym_${i}.txt`), `s${i}`)
    await awaitFrame(frames, '/sym_0.txt')
    await waitQuiet(() => frames.length, 500, 15_000, 'P4 事件退潮')
    const loopDup = frames.filter((f) => f.path.includes('/loop/')).length
    evidenceLog('p4-symlink-loop', { frames: frames.length, loopPathFrames: loopDup, faults: faults.map((f) => f.kind) })
    writeEvidence('pathological', 'p4_symlink.json', { frames: frames.length, loopPathFrames: loopDup })

    // 零失控：3 文件写入的事件总数有界（≤100 = 含环路径复制余量；无界增长 = 失控判红）
    expect(frames.length).toBeLessThanOrEqual(100)
    // 真实路径帧必达（失败可见）
    expect(frames.filter((f) => f.path.includes('/real_target/sym_')).length).toBeGreaterThanOrEqual(3)
    await eng.close()
  }, 60_000)
})

// ---------------------------------------------------------------------------
// V1 ≥260 UTF-16 长路径事件可达性（红臂子进程双臂 + 绿臂全链）
// ---------------------------------------------------------------------------
describe('6a-2 V1 长路径事件可达性（≥260 UTF-16）', () => {
  const base = join(PATHO_ROOT, 'longpath')
  // 段名 14 字符 × 14 段 + 基座 ~62 字符 → root ≈ 272 UTF-16（≥260 ✓）
  const SEGMENT = 'seg_' + '深'.repeat(10)
  const SEGMENTS = 14
  const FILE_NAME = '见证文件_witness.txt'

  function longPaths(): { root: string; file: string } {
    let root = base
    for (let i = 0; i < SEGMENTS; i++) root = join(root, `${SEGMENT}${i}`)
    return { root, file: join(root, FILE_NAME) }
  }

  afterAll(() => rmSync(base, { recursive: true, force: true }))

  /** 子进程 fixture 运行器（红臂与 vitest fork 再隔一层进程——崩溃形态隔离）。 */
  function runFixture(
    name: string,
    args: string[],
    timeoutMs = 30_000
  ): Promise<{ code: number | null; stdout: string; timedOut: boolean }> {
    return new Promise((resolveP) => {
      const child = spawn(process.execPath, [join(STRESS_DIR, 'fixtures', name), ...args], {
        windowsHide: true
      })
      let stdout = ''
      let timedOut = false
      child.stdout.on('data', (d) => (stdout += String(d)))
      child.stderr.on('data', (d) => (stdout += String(d)))
      const killer = setTimeout(() => {
        timedOut = true
        child.kill()
      }, timeoutMs)
      child.on('close', (code) => {
        clearTimeout(killer)
        resolveP({ code, stdout, timedOut })
      })
    })
  }

  it('红臂A+B：glob 长路径崩溃（#250 重跑）或无前缀丢帧，至少一臂红成立', async () => {
    const { root, file } = longPaths()
    // 建树走前缀形态（隔离变量：红只来自引擎订阅形态，不来自 fs 可达性）
    mkdirSync(toExtendedPathPrefixed(root), { recursive: true })
    expect(root.length).toBeGreaterThanOrEqual(260) // 病态前提自证（否则红臂无意义）

    // 臂A = #250 生产形态忠实复刻：订阅 **短基座**（plain）+ glob ignore，
    //   写深层 ≥260 文件 → 事件长路径撞上 C++ std::regex（G-3a red-glob-control
    //   同构，0.78s 崩溃 exitCode 3221226505）。
    //   【本族首跑实证】直接订阅 ≥260 root（plain）在 subscribe 即 "Invalid handle"
    //   失败（红B 命中点）——事件流不到 regex，故臂A 必须以短 root 注入。
    const armA = await runFixture('longpathGlobRed.cjs', [base, file])
    const armB = await runFixture('longpathNoPrefixRed.cjs', [root, file])

    const CRASH_CODES = [3221226505, 3221225477] // 0xC0000409(G-3a 实证) / 0xC0000005
    const redA = armA.code !== null && CRASH_CODES.includes(armA.code)
    const resultB = /RESULT (\{.*\})/.exec(armB.stdout)
    const parsedB = resultB ? (JSON.parse(resultB[1]) as { subError: string | null; events: number }) : null
    const redB = parsedB !== null && (parsedB.subError !== null || parsedB.events === 0)

    const evidence = {
      rootLen: root.length,
      fileLen: file.length,
      armA: { code: armA.code, timedOut: armA.timedOut, stdoutTail: armA.stdout.trim().split(/\r?\n/).slice(-3) },
      armB: { code: armB.code, parsed: parsedB, stdoutTail: armB.stdout.trim().split(/\r?\n/).slice(-3) },
      redA,
      redB
    }
    evidenceLog('v1-longpath-red', evidence)
    writeEvidence('pathological', 'v1_longpath_red.json', evidence)

    // 先红判据：两臂至少一臂红成立（A = #250 崩溃形态本族重跑；B = 无前缀丢帧/订阅失败）。
    // 若两臂均未红 = 红未复现，测试失败强制人工裁决（不得静默转绿）。
    expect(redA || redB).toBe(true)
  }, 120_000)

  it('绿臂：\\?\\ 前缀（adapter 生产形态）下 ≥260 路径事件必达', async () => {
    const { root, file } = longPaths()
    mkdirSync(toExtendedPathPrefixed(root), { recursive: true })
    expect(root.length).toBeGreaterThanOrEqual(260)

    const { eng, frames, faults } = await mountEngine(root)
    // 红臂 fixture 已写过 witness 文件（臂A/B 注入）——先删除再写，kind 精确断言 add
    rmSync(toExtendedPathPrefixed(file), { force: true })
    writeFileSync(toExtendedPathPrefixed(file), 'v1-green-witness')
    // 等 add 帧（rm 的 unlink 帧先到——按 kind 精确匹配，不错配）
    await waitFor(
      () => frames.some((f) => f.path.endsWith(`/${FILE_NAME}`) && f.kind === 'add'),
      FRAME_WAIT_MS,
      'V1 绿臂长路径 add 帧到达'
    )
    const frame = frames.find((f) => f.path.endsWith(`/${FILE_NAME}`) && f.kind === 'add')!
    await waitQuiet(() => frames.length, 300, 15_000, 'V1 绿臂事件退潮')
    expect(faults).toEqual([])
    // 事件必达 + 出引擎无前缀 + 归一（V1② 出引擎无前缀断言面）
    expect(frame.path).not.toContain('\\\\?\\')
    expect(frame.path.length).toBeGreaterThanOrEqual(260)
    expect(frame.kind).toBe('add')
    evidenceLog('v1-longpath-green', { framePathLen: frame.path.length, frames: frames.length })
    writeEvidence('pathological', 'v1_longpath_green.json', { framePathLen: frame.path.length, frames: frames.length })
    await eng.close()
  }, 60_000)
})

// ---------------------------------------------------------------------------
// R1 真实树忽略目录风暴实测（FULL 限定；d:\eureka_agent 34,936 文件）
// ---------------------------------------------------------------------------
const describeReal = describe.skipIf(!STRESS_FULL)

describeReal('6a-2 R1 真实树构建期忽略目录风暴实测（no-glob 吞吐/loop）', () => {
  const churnRoot = join(TREES_ROOT, 'real_churn')
  const CHURN_WRITES = 1000

  afterAll(() => rmSync(churnRoot, { recursive: true, force: true }))

  it('真实树挂载 + 嵌套 node_modules 风暴：JS matcher 零穿透 + 原始吞吐/loop 落盘', async () => {
    // 双臂：raw（@parcel/watcher 裸订阅零 ignore = no-glob 原始事件吞吐测量仪）
    //      + adapter（生产形态：root 层 ignorePaths + JS 早退 matcher）
    let rawTotal = 0
    let rawChurn = 0
    const rawT0 = performance.now()
    const rawSub = await parcelWatcher.subscribe(toExtendedPathPrefixed(REPO_ROOT), (_err, evts) => {
      rawTotal += evts.length
      for (const e of evts) {
        if (String(e.path).toLowerCase().includes('/trees/real_churn/'.replace(/\//g, '\\'))) rawChurn++
        else if (String(e.path).toLowerCase().includes('real_churn')) rawChurn++
      }
    })
    const rawMountMs = performance.now() - rawT0

    const { eng, frames, faults, mountMs } = await mountEngine(REPO_ROOT)

    // 构建期风暴注入：嵌套 node_modules（JS matcher 域——引擎级 ignorePaths 只覆盖
    // root 层固定目录，嵌套形态下沉 matcher）下创建 1000 文件
    const churnDir = join(churnRoot, 'node_modules', 'fakepkg')
    mkdirSync(churnDir, { recursive: true })
    const loop = startLoopHistogram()
    const t0 = performance.now()
    for (let i = 0; i < CHURN_WRITES; i++) {
      await writeFileAsync(join(churnDir, `mod_${i}.js`), `module.exports=${i}`)
    }
    const churnMs = performance.now() - t0
    await waitQuiet(() => rawTotal, 1000, 120_000, 'R1 真实树事件退潮')
    await waitQuiet(() => frames.length, 500, 30_000, 'R1 适配器帧退潮')
    const snap = loop.snapshot()
    loop.h.disable()

    const churnScoped = frames.filter((f) => f.path.includes('/real_churn/'))
    const result = {
      shape: 'real-tree-ignore-storm',
      root: REPO_ROOT,
      rawMountMs: round2(rawMountMs),
      adapterMountMs: round2(mountMs),
      churnWrites: CHURN_WRITES,
      churnMs: round2(churnMs),
      rawTotal,
      rawChurn,
      adapterFramesTotal: frames.length,
      adapterChurnFrames: churnScoped.length,
      faults: faults.map((f) => f.kind),
      loop: snap,
      // 混合过滤判据核验量：风暴期 JS matcher 原始吞吐（事件/s）
      jsMatcherThroughputPerSec: Math.round(rawChurn / (churnMs / 1000))
    }
    evidenceLog('r1-real-tree-storm', result)
    writeEvidence('pathological', 'r1_real_tree_ignore_storm.json', result)

    // 绿断言①：挂载不劣化（M1 绿档 <50ms；G-1a C3 real 实测 15.9ms，3.1× 余量）
    expect(mountMs).toBeLessThan(50)
    // 绿断言②：JS matcher 对嵌套忽略目录零穿透（混合过滤现状判据的实测核验）
    expect(churnScoped).toEqual([])
    expect(faults).toEqual([])
    // 测量仪自检：原始事件确实到达 JS 层（否则「零穿透」无意义——防假闭合）
    expect(rawChurn).toBeGreaterThanOrEqual(CHURN_WRITES * 0.5)
    await eng.close()
    await rawSub.unsubscribe()
  }, 300_000)
})

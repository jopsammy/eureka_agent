// concurrency.6a4.test.ts——G-6a Task 6a-4 并发干扰族（先红后绿双臂同族对照，
// popper-sword-coding：红锚 = 无防护形态反例实测，绿 = 模块9 全链防护形态断言）。
//
// ① 风暴期间面板开闭 50 次（抽屉手感机械化代理 = watchRoots IPC 往返延迟分布，
//    p95<50ms 断言，G1 承接）：
//    - 绿臂测量口径：开 = watch-roots(panelRoot)+ack 往返；闭 = unwatch-roots+ack
//      往返；50 循环 = 100 次往返采样（tasks.md 原文「面板开闭 50 次」）。延迟 =
//      child.send 前 → 匹配 ackTo 到达（message handler 内 performance.now 打点，
//      非轮询粒度——轮询只承担 noticed 职责）。
//    - p95<50ms 标定出处（G1，设计档溯源，非拍脑袋）：方案α L170 / 方案δ L173
//      「subscribe = 一次内核调用（亚 ms 级），50ms 含百倍余量与 IPC 往返」；
//      方案γ L203「投递+ack 往返 = MessagePort 微秒~毫秒级；50ms 含数量级余量」；
//      增强A §A3.4 G1 行（20260906_模块0_F7支线增强A_基线与性能框架.md L155）。
//    - 绿臂 = 缺省探针（createHostRuntimeFromEnv 生产全链：Debouncer 100ms 合帧 +
//      FileViewGuard hash 终判 + FrameEmitter 2MB 分片，hostRuntime.ts L469-477）。
// ② 风暴期间门控求值（M7 在噪声下不劣化，与 rc3_gate_20260911 四格表互证）：
//    - 求值器 = RC-3 修复后语义的规范对照实现（与 gatingBridgeDead.test.ts 同构
//      复制，逐条引 cherry gateState.ts 行号：终态备忘 L363 / Promise.all 并发
//      L411 / 1s race 截断 L306+L48 / fail-closed L293-294；跨仓互证用，非产品
//      镜像 mock）；桥 = 真 node:http server（真 TCP 往返，5ms/条 = G-3b 桥活格
//      同参数；52 条 = 四格表 52 终态/非终态同规模）。
//    - 绿臂 = γ 进程隔离形态（引擎在子进程；主进程 = 测试进程仅收合批帧——
//      生产 utilityProcessHost 在主进程收帧解码的同构形态）。
//
// 【红臂设计变更论证（tasks 派发建议的证伪与替代，2026-09-12 首跑实证）】
//    派发建议红臂 =「parcel 裸引擎直发帧洪泛挤占 IPC 信道」。首跑实测证伪：
//    parcel 引擎回调本身按 tick 合批（150 文件/轮的风暴全场仅 11 批 frame-batch，
//    concurrency_default_run1/run2 原文），直通形态根本形不成信道洪泛；Node IPC
//    往返底噪亚 ms 级（静默 p95=0.69-0.72ms vs 风暴 p95=0.61-0.77ms，劣化比
//    0.85-1.12 = 无劣化）。该结果与 G-1a L77 回填一致（parcel 事件数 1.10× 但
//    按回调批投递）。故红锚改取 **F7 生产红本尊 = chokidar as-is 同进程形态**
//    （α 方案形态；RC-1：扫描+逐目录句柄+每事件目录重读压垮主进程 loop——
//    G-1a C0 合成树风暴 loop p99=199.49ms 实测在案，baseline_table.md M-e 行）：
//    - 红①：chokidar C0（生产逐字参数：字符串 glob 死参数 ignore + ignoreInitial +
//      awaitWriteFinish:false，idePanelIpc.ts L132-136 前 G-4 形态 / probe.js
//      L94-98 复制件）监视噪声树 + 风暴期间「面板开闭」= chokidar.watch(panelDir)
//      →'ready' 回环延迟分布（α 同进程形态的 watchRoots 等价物——无防护形态本身
//      没有 IPC 层，两侧测同一构造「面板开闭手感」，仪器层差异显式登记不掩盖）。
//    - 红②：chokidar C0 风暴与门控求值同一 loop → M7 噪声传染（v3 §七「no-glob
//      形态下噪声也不传染主进程」的反面实证 = F7 生产事故机制）。
//    死参数实证内建：噪声树含 node_modules 段文件并注入写入，C0 字符串 glob 为
//    死参数（α-D1/γ-E3/δ-E-δ2 三方案独立实证）→ node_modules 事件全量进 JS
//    （计数断言 >0），=C0 负载来源的一部分。
//
// 形态映射登记（显式，不掩盖）：信道 = Node child_process IPC pipe 代替 Electron
// MessagePort（hostProbe.ts 头注既有登记）——FIFO 语义同构。ack 在
// engine.watchRoots 发起订阅后即回（不等 settled），G1 口径 = IPC 全程往返，
// 订阅挂载耗时 = M1 口径另测（G-1a 已闭合），两者不混淆。
//
// 风暴与测量窗重叠 = 结构性制造（非 sleep 撞概率）：协作停止注入器——测量窗
// 结束后测试侧才置 stop，注入器持续写入直到 stop 且 ≥MIN_STORM_ROUNDS 轮；
// 断言 state.firstWriteAt < 窗起点 且 state.lastWriteAt > 窗终点（逐窗可复算）。
//
// 跑法：默认短周期；正式全量（延迟分布 JSON 落 test_reports/f7_stress_20260912/concurrency/）：
//   $env:F7_STRESS='full'; python launcher.py pnpm vitest run src/host/__tests__/stress/concurrency.6a4.test.ts
import { createServer, type Server } from 'node:http'
import type { AddressInfo } from 'node:net'
import { spawn, type ChildProcess } from 'node:child_process'
import { mkdirSync, rmSync, writeFileSync } from 'node:fs'
import { writeFile as writeFileAsync } from 'node:fs/promises'
import { createRequire } from 'node:module'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { afterAll, afterEach, describe, expect, it } from 'vitest'

import { PROTOCOL_VERSION } from '../../../shared/protocol'
import {
  MIN_ROUND_MS,
  REPO_ROOT,
  STRESS_FULL,
  TREES_ROOT,
  evidenceLog,
  sleep,
  startLoopHistogram,
  waitFor,
  waitQuiet,
  writeEvidence
} from './stressUtils'

const HERE = dirname(fileURLToPath(import.meta.url))
const MODULE_ROOT = join(HERE, '..', '..', '..', '..')
const PROBE_PATH = join(HERE, 'probes', 'hostProbe.ts')
const FAMILY_ROOT = join(TREES_ROOT, 'concurrency')

// ---------------------------------------------------------------------------
// 标定常量（逐条依据；测量回填值见各注释算式）
// ---------------------------------------------------------------------------

/** 探针装配/订阅活性等待上限 8000ms = 进程族既有标定（faultInjectionProcess 同口径）。 */
const READY_TIMEOUT_MS = 8000

/**
 * 单次往返/开闭失败关闭窗 5000ms = 100× G1 绿档 50ms——超时即悬挂 FAIL
 * （窗口化断言的失败关闭分支：N 窗内未达终态且未显式失败 = FAIL，此处 N 给足
 * 两个数量级余量，任何超过 5s 的往返都不是「慢」而是「挂」）。
 */
const ACK_TIMEOUT_MS = 5000

/** 绿臂面板开闭循环数 50 = tasks.md 6a-4 ① 原文「面板开闭 50 次」（100 次往返采样）。 */
const PANEL_CYCLES = 50

/**
 * 静默基线采样数：绿臂 20 循环（40 次往返，p95 = 第 38 秩，尾部有分辨力）；
 * 红臂 10 循环（chokidar 开含真实扫描 ~10-100ms/次，10 循环够用且不拖慢）。
 */
const QUIET_CYCLES = 20
const RED_QUIET_CYCLES = 10

/**
 * 红臂风暴期开闭循环数 20：红锚是反例实证（p95 = 第 19 秩），不与绿臂 50 对齐——
 * 劣化形态下单次开 ~100-500ms，50 循环 = 10-25s 拖慢套件；20 循环已够钉死
 * 「p95 破 G1 预算」的方向性结论。
 */
const RED_STORM_CYCLES = 20

/**
 * 门控求值每相位采样数 15：桥活档单次 ~15-40ms（G-3b 桥活格 first=14ms 同量级），
 * 15 次 ≈ 0.5s 窗；p95 = 第 15 秩（≈max），样本量与四格表口径一致（同规模 52 条）。
 */
const GATE_EVALS = 15

/**
 * 门控求值暖机次数 3（丢弃不计入分布）：首跑实测冷 HTTP 连接把静默 p95 抬到
 * 93-96ms（52 并发首连 TCP 建连），风暴相位反而吃 keep-alive 红利（p95=22ms）
 * ——混杂因子；暖机 3 次建立连接池后两臂基线才是同口径（run2 原文对照）。
 */
const GATE_WARMUP = 3

/** G1 绿档：watchRoots IPC 往返 p95 < 50ms（出处见文件头注：方案α L170/δ L173/γ L203/增强A L155）。 */
const WATCH_P95_GREEN_MS = 50

/**
 * 红臂劣化因子下界 2：无防护形态风暴期 p95 ≥ 静默期 p95 ×2 即判劣化红锚成立。
 * 依据 = fail-visible 下界取实测劣化比的 1/3 以下（G-1a C0 风暴 loop p99=199.49ms
 * vs 绿档 50ms = 4×；本族首跑回填见 REPORT.md）——劣化消失（如未来引擎/依赖
 * 实现变化）则红臂先红报警，不产生静默绿。
 */
const RED_DEGRADE = 2

/**
 * 绿臂②不劣化判据（比率臂）3：风暴期 p95 ≤ 静默期 p95 ×3。
 * 依据 = γ 形态主进程仅收合批帧，理论增量 ≈ 0（引擎负载在子进程）；比率阈值 3
 * 吸收主侧 frame-batch 解码 + 调度抖动（首跑实测比率 ~0.5-1.5，×2 余量取整）。
 */
const GATE_GREEN_RATIO = 3

/**
 * 绿臂②不劣化判据（绝对臂）150ms：风暴期 p95 绝对上限。
 * 依据 = 桥活求值底噪（52 并发 5ms/条尾延迟 ~15-40ms，G-3b 桥活格 first=14ms）
 * + M3 绿档 loop 噪声 50ms（增强A §A2.1 M3；G-1a C3 风暴实测 p99=31.26ms）
 * → (40+50) × 1.67 余量 = 150ms。远低于 M7 桥死格 1500ms 红界。
 */
const GATE_GREEN_ABS_MS = 150

/**
 * 终态备忘命中子臂 p95 上限 50ms = M7 桥活绿档（增强A §A2.1 M7「桥活≤50ms」；
 * 备忘命中零网络查询 ≈ 0ms，50ms 全为调度余量）。
 */
const GATE_MEMO_P95_MS = 50

/**
 * 绿臂噪声树文件数（协作停止注入器每轮全量重写一遍）：default 150 / full 400。
 * 依据 = parcel 引擎回调按 tick 合批（首跑实测 150/轮 → 整场 11 批），噪声树
 * 规模只决定单批帧数不决定批数；150/400 与风暴族 SCALE 缩比同构。
 */
const NOISE_FILES = STRESS_FULL ? 400 : 150

/**
 * 红臂 chokidar 噪声树形态：①平铺巨目录 flat/（α-D5 每事件全目录重读放大的
 * 极形态，病态树族 P3 万级平铺同款树形——固定 3000 文件，不随 F7_STRESS
 * 放大，过饱和标定见下）+ ②dirs × filesPerDir 多目录 + ③node_modules
 * 死参数噪声目录。
 * 标定算式（两次实测回填）：①60×25+nm200 无 flat 形态风暴 loop p99 仅
 * 27.6-29.5ms（run3）——面板开 p95=14.91ms 破不了 G1 预算；②flat=10000
 * full 放大形态（run3 full）——chokidar as-is 初始扫描 13.4k 文件 + 每事件
 * 10k 条目重读 → 整场 >300s 超时、单窗口仅处理 293 事件 = **过饱和负收益**
 * （红锚在 flat=3000 已达 38×/252× 饱和，放大只加运行时不加信息量，
 * popper 判据落位纪律：最低可机械化层钉一次，达天花板后加量是负收益）。
 * 故红臂规模**不随 F7_STRESS 放大**，固定 default 档：flat=3000 使每个事件
 * 触发 3000 条目全目录重读，580 写/轮 ≈ 3 轮 ~2900 事件，面板开 p95
 * =384.02ms（38× 劣化）——结构性负载，非调参撞概率。
 */
const CHOKIDAR_FLAT_FILES = 3000
/** 每轮注入 flat 子集 200 文件：200 事件 × 全目录重读 = 单轮负载主体。 */
const CHOKIDAR_FLAT_INJECT = 200
const CHOKIDAR_DIRS = 60
const CHOKIDAR_FILES_PER_DIR = 25
const CHOKIDAR_NM_FILES = 200

/**
 * 注入器最少轮数 3：协作停止前的负载充分性下界（即使测量窗极短，风暴也至少
 * 持续 3 轮写入）。
 */
const MIN_STORM_ROUNDS = 3

/**
 * 红臂固定轮数 3：负载有界化标定——3 轮 × 580 写/轮 ≈ 1740-2900 事件
 * （run4 实测 2900 事件：面板开 p95=382.52ms、整场 <60s），足够钉死
 * 「p95 破 G1 预算」的方向性结论且时长有界；算式与失控实证见 injectFixedRounds 注释。
 */
const RED_STORM_ROUNDS = 3

// ---------------------------------------------------------------------------
// 公用测量面
// ---------------------------------------------------------------------------

function round2(n: number): number {
  return Math.round(n * 100) / 100
}

interface Dist {
  n: number
  p50: number
  p95: number
  p99: number
  max: number
  mean: number
}

/** 最近秩分位数（p95 of 100 = 第 95 秩）。 */
function dist(samples: readonly number[]): Dist {
  const s = [...samples].sort((a, b) => a - b)
  const pick = (q: number): number => s[Math.max(0, Math.min(s.length - 1, Math.ceil(q * s.length) - 1))]
  const mean = s.reduce((a, b) => a + b, 0) / Math.max(1, s.length)
  return { n: s.length, p50: round2(pick(0.5)), p95: round2(pick(0.95)), p99: round2(pick(0.99)), max: round2(s[s.length - 1] ?? 0), mean: round2(mean) }
}

// ---------------------------------------------------------------------------
// 真进程探针线束（hostProbe：parcel 引擎；绿臂 = 缺省生产全链形态）
// ---------------------------------------------------------------------------

interface ProbeHandle {
  child: ChildProcess
  /** ackTo → 接收时刻（performance.now，handler 内打点）。 */
  acks: Map<string, number>
  selfChecked: boolean
  frameBatches: number
  faults: string[]
  exited: boolean
}

function resolveViteNodeCli(): string {
  const req = createRequire(import.meta.url)
  const vitestPkg = req.resolve('vitest/package.json')
  return join(dirname(vitestPkg), '..', 'vite-node', 'dist', 'cli.mjs')
}

function spawnHostProbe(extraEnv: Record<string, string>): ProbeHandle {
  const child = spawn(process.execPath, [resolveViteNodeCli(), PROBE_PATH], {
    cwd: MODULE_ROOT,
    stdio: ['ignore', 'pipe', 'pipe', 'ipc'],
    env: { ...process.env, WATCHER_HOST_ENGINE: 'parcel', ...extraEnv }
  })
  const h: ProbeHandle = { child, acks: new Map(), selfChecked: false, frameBatches: 0, faults: [], exited: false }
  child.on('message', (m) => {
    const msg = m as { type?: string; payload?: { ackTo?: string; kind?: string } }
    if (msg.type === 'ack' && msg.payload?.ackTo) h.acks.set(msg.payload.ackTo, performance.now())
    else if (msg.type === 'frame-batch') h.frameBatches++
    else if (msg.type === 'engine-self-check') h.selfChecked = true
    else if (msg.type === 'fault-report') h.faults.push(String(msg.payload?.kind))
  })
  child.on('exit', () => {
    h.exited = true
  })
  // stdout/stderr 仅排空防管道撑爆（归因证据 = 主侧计数面，见红锚三件套）
  child.stdout?.resume()
  child.stderr?.resume()
  return h
}

/** 单次 IPC 往返（watch-roots/unwatch-roots）：send 前 → 匹配 ackTo 到达。 */
async function roundTrip(
  h: ProbeHandle,
  type: 'watch-roots' | 'unwatch-roots',
  roots: string[],
  id: string
): Promise<number> {
  const t0 = performance.now()
  h.child.send({ version: PROTOCOL_VERSION, type, id, payload: { roots } })
  await waitFor(() => h.acks.has(id), ACK_TIMEOUT_MS, `ack:${id}`)
  return (h.acks.get(id) as number) - t0
}

interface CycleResult {
  lat: number[]
  startedAt: number
  endedAt: number
}

/** 绿臂面板开闭 cycles 次（开闭各 1 往返/次），返回逐次延迟与窗口端点。 */
async function runPanelCycles(h: ProbeHandle, panelRoot: string, cycles: number, tag: string): Promise<CycleResult> {
  const lat: number[] = []
  const startedAt = performance.now()
  for (let i = 0; i < cycles; i++) {
    lat.push(await roundTrip(h, 'watch-roots', [panelRoot], `${tag}-o${i}`))
    lat.push(await roundTrip(h, 'unwatch-roots', [panelRoot], `${tag}-c${i}`))
  }
  return { lat, startedAt, endedAt: performance.now() }
}

/**
 * 订阅活性确定性判定（禁固定 sleep）：哨兵文件逐轮重写（每轮新内容），
 * 直到 frame-batch 计数增长。绿形态首写建基线（未 seed 设计语义）、次写必
 * 出帧——有界 5 轮，订阅未生效则 fail-visible 抛错。
 */
async function awaitSubscriptionLive(h: ProbeHandle, dir: string, tag: string): Promise<void> {
  const sentinel = join(dir, `sentinel-${tag}.txt`)
  for (let attempt = 0; attempt < 5; attempt++) {
    const base = h.frameBatches
    await writeFileAsync(sentinel, `sentinel-v${attempt}`)
    try {
      await waitFor(() => h.frameBatches > base, 2000, `哨兵帧(${tag}#${attempt})`)
      return
    } catch {
      /* 订阅未就绪/基线建立中，下一轮重写必出新帧 */
    }
  }
  throw new Error(`订阅活性哨兵 5 轮未达（${tag}）= 订阅未生效（fail-visible）`)
}

// ---------------------------------------------------------------------------
// chokidar C0 红臂线束（F7 生产红本尊，α 同进程形态）
// ---------------------------------------------------------------------------

/** 生产逐字参数来源：idePanelIpc.ts L132-136（G-4 前形态）/ probe.js L94-98 复制件。 */
const TREE_IGNORED_DIRS = ['node_modules', '.git', 'dist', 'build', 'out', 'coverage', '.next']

interface ChokidarWatcherLike {
  on(event: string, cb: (...args: never[]) => void): ChokidarWatcherLike
  close(): Promise<void>
}

/**
 * chokidar@4.0.3 零安装引用（P-A4：createRequire 解析 cherry node_modules；
 * probe.js L92-93 同款）。C0 = 生产逐字：字符串 glob ignored（死参数红锚）+
 * ignoreInitial + awaitWriteFinish:false。
 */
function watchChokidarC0(
  root: string,
  opts: { ignoreInitial: boolean },
  onEvent?: (path: string, kind: string) => void
): { watcher: ChokidarWatcherLike; ready: Promise<void> } {
  const rq = createRequire(join(REPO_ROOT, 'cherry-studio-v1.9', 'package.json'))
  const chokidar = rq('chokidar') as {
    watch: (p: string, o: Record<string, unknown>) => ChokidarWatcherLike
  }
  const watcher = chokidar.watch(root, {
    ignored: TREE_IGNORED_DIRS.map((name) => `**/${name}/**`), // C0 死参数逐字
    ignoreInitial: opts.ignoreInitial,
    awaitWriteFinish: false
  })
  if (onEvent) {
    watcher.on('all', ((...args: unknown[]) => onEvent(String(args[1]), String(args[0]))) as never)
  }
  const ready = new Promise<void>((res) => watcher.on('ready', (() => res()) as never))
  return { watcher, ready }
}

/**
 * 红臂噪声树：dirs × filesPerDir 平铺 + node_modules/pkg-a 死参数噪声目录
 * （C0 字符串 glob 不生效 → nm 事件全量进 JS = F7 生产负载形态的一部分）。
 * 返回注入目标文件清单（平铺文件抽样每目录前 10 个 + 全部 nm 文件——注入面
 * 覆盖全部目录，使每轮风暴触发 ~dirs 次目录重读）。
 */
function buildChokidarNoiseTree(dir: string): { injectFiles: string[]; nmDir: string } {
  const injectFiles: string[] = []
  // ① 平铺巨目录（每事件全目录重读放大极形态；注入前 CHOKIDAR_FLAT_INJECT 个）
  const flatDir = join(dir, 'flat')
  mkdirSync(flatDir, { recursive: true })
  for (let i = 0; i < CHOKIDAR_FLAT_FILES; i++) {
    const p = join(flatDir, `flat_${i}.js`)
    writeFileSync(p, `// flat init ${i}`)
    if (i < CHOKIDAR_FLAT_INJECT) injectFiles.push(p)
  }
  // ② 多目录（每目录抽样 3 个注入——覆盖全部目录触发分布式重读）
  for (let d = 0; d < CHOKIDAR_DIRS; d++) {
    const sub = join(dir, `pkg_${d}`)
    mkdirSync(sub, { recursive: true })
    for (let f = 0; f < CHOKIDAR_FILES_PER_DIR; f++) {
      const p = join(sub, `f_${f}.js`)
      writeFileSync(p, `// init ${d}/${f}`)
      if (f < 3) injectFiles.push(p)
    }
  }
  // ③ node_modules 死参数噪声目录（全量注入 = 死参数负载实证）
  const nmDir = join(dir, 'node_modules', 'pkg-a')
  mkdirSync(nmDir, { recursive: true })
  for (let i = 0; i < CHOKIDAR_NM_FILES; i++) {
    const p = join(nmDir, `nm_${i}.js`)
    writeFileSync(p, `// nm init ${i}`)
    injectFiles.push(p)
  }
  return { injectFiles, nmDir }
}

/** 红臂面板目录（开 = chokidar.watch(panelDir)→'ready' 回环；闭 = close()）。 */
function buildPanelDir(dir: string): void {
  mkdirSync(dir, { recursive: true })
  for (let i = 0; i < 5; i++) writeFileSync(join(dir, `panel_${i}.txt`), `panel ${i}`)
}

/**
 * 红臂开闭循环：开延迟 = watch() 调用 → 'ready' 事件（含初始扫描与 loop 排队）；
 * 闭 = close()（其耗时并入下一轮开延迟的 loop 环境，不单独计——开闭手感的
 * 可观测面是「开」的等待）。ready 等待超 ACK_TIMEOUT_MS = 悬挂 FAIL（失败关闭）。
 */
async function runChokidarPanelCycles(panelDir: string, cycles: number): Promise<CycleResult> {
  const lat: number[] = []
  const startedAt = performance.now()
  for (let i = 0; i < cycles; i++) {
    const t0 = performance.now()
    const { watcher, ready } = watchChokidarC0(panelDir, { ignoreInitial: false })
    await Promise.race([
      ready,
      sleep(ACK_TIMEOUT_MS).then(() => {
        throw new Error(`面板开 ready 悬挂（>${ACK_TIMEOUT_MS}ms）= 失败关闭分支 FAIL`)
      })
    ])
    lat.push(performance.now() - t0)
    await watcher.close()
  }
  return { lat, startedAt, endedAt: performance.now() }
}

// ---------------------------------------------------------------------------
// 协作停止风暴注入器（测量窗结束后才停 = 风暴贯穿窗口的结构性保证）
// ---------------------------------------------------------------------------

interface StormState {
  firstWriteAt: number
  lastWriteAt: number
  rounds: number
  stop: boolean
  /** 注入器已退出（重叠精确判据：窗口结束时 done=false = 风暴贯穿窗口）。 */
  done: boolean
}

/**
 * 绿臂协作停止注入器（parcel 形态：管线处理 ≫ 注入速率，无积压正反馈；
 * 测量窗结束后测试侧才置 stop = 风暴贯穿窗口的结构性保证）。
 * @param paced true = 每轮补足 MIN_ROUND_MS（同文件重复写间距下界，避开引擎
 *   合并窗——stressUtils.MIN_ROUND_MS 标定）。
 */
async function injectNoiseStorm(files: readonly string[], state: StormState, paced: boolean): Promise<void> {
  let r = 0
  while (!state.stop || r < MIN_STORM_ROUNDS) {
    const rt = performance.now()
    for (let i = 0; i < files.length; i++) {
      // 每写必变内容：guard hash 终判必 reloaded（基线后真变化全透传）。
      await writeFileAsync(files[i], `noise-r${r}-i${i}`)
      const now = performance.now()
      if (state.firstWriteAt === 0) state.firstWriteAt = now
      state.lastWriteAt = now
    }
    r++
    state.rounds = r
    const elapsed = performance.now() - rt
    if (paced && !state.stop && elapsed < MIN_ROUND_MS) await sleep(MIN_ROUND_MS - elapsed)
  }
  state.done = true
}

/**
 * 红臂固定轮数注入器（chokidar 形态负载有界化——标定算式：协作停止形态下
 * chokidar 处理速率（平铺巨目录全量重读 ~30 事件/s）≪ 注入速率（~580/s），
 * 窗口越长注入越多 = 积压正反馈失控（run5 红① 180s 超时实证）；固定
 * RED_STORM_ROUNDS=3 轮 ≈ 1740-2900 事件（run4 实测 2900 事件下面板开
 * p95=382.52ms 且整场 <60s）——负载由轮数钉死，与窗口时长解耦，无正反馈。
 * 负载存续形态 = chokidar 内部事件队列：注入器退出后队列继续排空 ~数十秒，
 * 「风暴贯穿窗口」由 events 计数在窗口内/窗口后持续增长实证（非 done 判据）。
 */
async function injectFixedRounds(files: readonly string[], state: StormState, rounds: number): Promise<void> {
  for (let r = 0; r < rounds; r++) {
    for (let i = 0; i < files.length; i++) {
      await writeFileAsync(files[i], `noise-r${r}-i${i}`)
      const now = performance.now()
      if (state.firstWriteAt === 0) state.firstWriteAt = now
      state.lastWriteAt = now
    }
    state.rounds = r + 1
  }
  state.done = true
}

function buildNoiseTree(dir: string, n: number): string[] {
  mkdirSync(dir, { recursive: true })
  const files: string[] = []
  for (let i = 0; i < n; i++) {
    const p = join(dir, `noise_${i}.txt`)
    writeFileSync(p, 'init')
    files.push(p)
  }
  return files
}

// ---------------------------------------------------------------------------
// 门控求值线束（与 gatingBridgeDead.test.ts 同构复制，出处逐行注释；
// 桥 = 真 node:http server，非函数 mock）
// ---------------------------------------------------------------------------

const CHILD_COUNT = 52
const TERMINAL_STATUS = 'execution_succeeded'
/** GATE_QUERY_TIMEOUT_MS=1000（cherry gateState.ts L48；1s < 2.05s 本机连接拒绝实测）。 */
const GATE_QUERY_TIMEOUT_MS = 1000

interface GateBridge {
  port: number
  requestCount: () => number
  close: () => Promise<void>
}

/** 桥活形态（5ms/条 = G-3b 桥活格同参数）；answer 可变（非终态/终态子臂切换）。 */
async function startLiveBridge(answerRef: { a: string }, liveDelayMs = 5): Promise<GateBridge> {
  let count = 0
  const server: Server = createServer((req, res) => {
    count++
    setTimeout(() => {
      res.writeHead(200, { 'content-type': 'application/json' })
      res.end(JSON.stringify({ ok: true, status: answerRef.a }))
    }, liveDelayMs)
  })
  await new Promise<void>((res) => server.listen(0, '127.0.0.1', res))
  const port = (server.address() as AddressInfo).port
  return {
    port,
    requestCount: () => count,
    close: () =>
      new Promise<void>((res) => {
        server.closeAllConnections()
        server.close(() => res())
      })
  }
}

/** 真 HTTP 查询（queryChildStatus 的真网络形态；失败 = {ok:false}）。 */
function httpQueryChildStatus(port: number, kernelId: string): Promise<{ ok: boolean; status?: string }> {
  return new Promise((resolve) => {
    const req = (
      globalThis as unknown as { fetch: typeof fetch }
    ).fetch(`http://127.0.0.1:${port}/status?id=${encodeURIComponent(kernelId)}`, {
      signal: AbortSignal.timeout(30_000) // 兜底防泄漏；悬挂由门控侧 race 截断
    })
    req
      .then(async (r) => resolve((await r.json()) as { ok: boolean; status?: string }))
      .catch(() => resolve({ ok: false }))
  })
}

interface GateRow {
  id: string
  name: string
  agent_session_id: string | null
  parent_session_id: string | null
  accessible_paths: string[]
}
type GateSnapshot =
  | { available: true; sessions: Array<{ session_id: string; agent: string; status: string; root: string }> }
  | { available: false; cause?: string }

/** 单条查询 1s race 截断（cherry gateState.ts L306 queryChildWithTimeout + L48 常量）。 */
async function queryChildWithTimeout(
  query: (id: string) => Promise<{ ok: boolean; status?: string }>,
  kernelId: string
): Promise<{ outcome: 'ok'; status: string } | { outcome: 'timeout' } | { outcome: 'error' }> {
  return Promise.race([
    query(kernelId).then(
      (r): { outcome: 'ok'; status: string } | { outcome: 'error' } =>
        r.ok && r.status ? { outcome: 'ok', status: r.status } : { outcome: 'error' }
    ),
    new Promise<{ outcome: 'timeout' }>((res) => setTimeout(() => res({ outcome: 'timeout' }), GATE_QUERY_TIMEOUT_MS))
  ])
}

/** 修复后源（cherry L355-440 语义对照）：终态备忘 + Promise.all 并发 + 1s 截断 + fail-closed。 */
function createRepairedGateSource(
  rows: GateRow[],
  query: (id: string) => Promise<{ ok: boolean; status?: string }>
): () => Promise<GateSnapshot> {
  const terminalMemo = new Map<string, string>() // cherry L363
  return async () => {
    const sessions: NonNullable<Extract<GateSnapshot, { available: true }>['sessions']> = []
    const pending: Array<Promise<void>> = []
    for (const row of rows) {
      const kernelId = row.agent_session_id ?? ''
      if (!row.parent_session_id || !kernelId) continue
      if (terminalMemo.get(kernelId) === row.id) continue // cherry L387-390
      pending.push(
        queryChildWithTimeout(query, kernelId).then((outcome) => {
          if (outcome.outcome !== 'ok') throw new Error(`child-unreachable:${outcome.outcome}`)
          if (outcome.status === TERMINAL_STATUS) {
            terminalMemo.set(kernelId, row.id) // cherry L430
            return
          }
          for (const root of row.accessible_paths) {
            sessions.push({ session_id: row.id, agent: row.name, status: outcome.status, root })
          }
        })
      )
    }
    try {
      await Promise.all(pending) // cherry L411
    } catch (e) {
      return { available: false, cause: String(e) } // fail-closed（cherry L293-294 同向）
    }
    return { available: true, sessions }
  }
}

function buildRows(count: number): GateRow[] {
  return Array.from({ length: count }, (_, i) => ({
    id: `cherry-child-${i}`,
    name: 'GN-004',
    agent_session_id: `kernel-child-${i}`,
    parent_session_id: 'cherry-main-0',
    accessible_paths: ['D:/work/project-a']
  }))
}

/**
 * 顺序求值 n 次，返回逐次延迟（求值间无间隔 = 连续面板刷新形态）。
 * @param allowFailClosed 红臂风暴相位 = true：噪声传染下 1s race 截断被击穿 →
 *   fail-closed 本身是 M7 劣化的最强红证据（run3-full 实证：单事件重读块 >1s
 *   时 5ms 桥应答也等不到处理），计入 failClosed 不判 FAIL；绿臂/静默相位
 *   = false：桥活档必须可得证（fail-closed 即 FAIL）。
 */
async function runGateEvals(
  source: () => Promise<GateSnapshot>,
  n: number,
  allowFailClosed = false
): Promise<{ lat: number[]; failClosed: number; failCauses: string[]; startedAt: number; endedAt: number }> {
  const lat: number[] = []
  let failClosed = 0
  const failCauses: string[] = []
  const startedAt = performance.now()
  for (let i = 0; i < n; i++) {
    const t0 = performance.now()
    const snap = await source()
    lat.push(performance.now() - t0)
    if (snap.available) continue
    failClosed++
    failCauses.push(String((snap as { cause?: string }).cause))
    // 绿臂/静默相位：fail-closed 即 FAIL（携带 cause 供基建缺陷归因——
    // 本地 HTTP 桥瞬态与产品缺陷必须可区分，Guardrail ⑤）
    if (!allowFailClosed) expect(snap.available, `fail-closed cause=${failCauses[failCauses.length - 1]}`).toBe(true)
  }
  return { lat, failClosed, failCauses, startedAt, endedAt: performance.now() }
}

// ---------------------------------------------------------------------------
// ① 风暴期间面板开闭（红 = chokidar C0 同进程 / 绿 = 全链 IPC）
// ---------------------------------------------------------------------------

describe('6a-4① 风暴期间面板开闭（watchRoots 往返延迟分布，G1 承接）', () => {
  const probes: ProbeHandle[] = []
  const chokidarWatchers: ChokidarWatcherLike[] = []

  afterEach(async () => {
    for (const h of probes) {
      try {
        if (!h.exited) h.child.kill('SIGKILL')
      } catch {
        /* 已死 */
      }
    }
    probes.length = 0
    for (const w of chokidarWatchers) await w.close().catch(() => undefined)
    chokidarWatchers.length = 0
  })

  afterAll(() => {
    rmSync(join(FAMILY_ROOT, 'watch_red_ck'), { recursive: true, force: true })
    rmSync(join(FAMILY_ROOT, 'watch_red_ck_panel'), { recursive: true, force: true })
    rmSync(join(FAMILY_ROOT, 'watch_green_noise'), { recursive: true, force: true })
    rmSync(join(FAMILY_ROOT, 'watch_green_panel'), { recursive: true, force: true })
  })

  it('红臂：chokidar as-is 同进程形态（F7 生产红本尊）——风暴期面板开 ready 延迟破 G1 预算', async () => {
    const noiseDir = join(FAMILY_ROOT, 'watch_red_ck')
    const panelDir = join(FAMILY_ROOT, 'watch_red_ck_panel')
    const { injectFiles } = buildChokidarNoiseTree(noiseDir)
    buildPanelDir(panelDir)

    // C0 生产逐字装配 + 事件计数（死参数实证：node_modules 段事件单独计数）
    let events = 0
    let nmEvents = 0
    const noise = watchChokidarC0(noiseDir, { ignoreInitial: true }, (p) => {
      events++
      if (p.includes('node_modules')) nmEvents++
    })
    chokidarWatchers.push(noise.watcher)
    await noise.ready

    // 静默基线（同臂同测量代码——劣化归因隔离 harness/机器底噪）
    const quiet = await runChokidarPanelCycles(panelDir, RED_QUIET_CYCLES)

    // 风暴贯穿周期窗（固定轮数注入器 = 负载有界；负载以 chokidar 事件队列形态
    // 存续——窗口后队列继续排空 = 贯穿全程的结构性实证）
    const state: StormState = { firstWriteAt: 0, lastWriteAt: 0, rounds: 0, stop: false, done: false }
    const stormP = injectFixedRounds(injectFiles, state, RED_STORM_ROUNDS)
    await waitFor(() => state.firstWriteAt > 0, READY_TIMEOUT_MS, '风暴首写')
    const loop = startLoopHistogram()
    const eventsBefore = events
    const nmBefore = nmEvents
    const storm = await runChokidarPanelCycles(panelDir, RED_STORM_CYCLES)
    const eventsAtWindowEnd = events
    // 队列存续实证：窗口结束后 300ms（=3× 防抖窗同口径）事件处理仍在增长
    // = 窗口闭幕时风暴负载仍在役（非「窗口尾声实际在测静默 loop」的假红）。
    await sleep(300)
    const queueActiveAtWindowEnd = events > eventsAtWindowEnd
    const snap = loop.snapshot()
    loop.h.disable()
    await stormP

    const q = dist(quiet.lat)
    const s = dist(storm.lat)
    const result = {
      arm: 'red-chokidar-as-is-inprocess',
      scale: { dirs: CHOKIDAR_DIRS, filesPerDir: CHOKIDAR_FILES_PER_DIR, nmFiles: CHOKIDAR_NM_FILES, flatFiles: CHOKIDAR_FLAT_FILES, stormCycles: RED_STORM_CYCLES },
      stormRounds: state.rounds,
      quiet: q,
      storm: s,
      degradeRatio: round2(s.p95 / Math.max(q.p95, 0.01)),
      eventsDuringStorm: events - eventsBefore,
      nmEventsDuringStorm: nmEvents - nmBefore, // 死参数实证：>0 = 字符串 glob 不生效
      loopDuringStorm: snap, // 归因段证据：对照 G-1a C0 风暴 loop p99=199.49ms
      windowOverlap: { stormFirstWriteLtWindowStart: state.firstWriteAt < storm.startedAt, queueActiveAtWindowEnd }
    }
    evidenceLog('concurrency-watch-red', result)
    writeEvidence('concurrency', 'watch_roots_red.json', result)

    // 红锚前置条件：风暴真实到达 JS 层 + 死参数实证 + 结构性重叠（可复算）
    expect(events - eventsBefore).toBeGreaterThan(0)
    expect(nmEvents - nmBefore).toBeGreaterThan(0)
    expect(state.firstWriteAt).toBeLessThan(storm.startedAt)
    expect(queueActiveAtWindowEnd).toBe(true)
    // 反例①（绝对）：风暴期面板开 ready p95 破 G1 预算 50ms（抽屉手感劣化）
    expect(s.p95).toBeGreaterThan(WATCH_P95_GREEN_MS)
    // 反例②（相对）：同臂对照劣化 ≥2×（标定见 RED_DEGRADE 注释）
    expect(s.p95).toBeGreaterThan(q.p95 * RED_DEGRADE)
  }, 300_000)

  it('绿臂：全链（Debouncer 合帧 + Guard + Emitter 分片）——风暴期间 50 开闭 p95<50ms（G1）', async () => {
    const noiseDir = join(FAMILY_ROOT, 'watch_green_noise')
    const panelDir = join(FAMILY_ROOT, 'watch_green_panel')
    const noiseFiles = buildNoiseTree(noiseDir, NOISE_FILES)
    mkdirSync(panelDir, { recursive: true })

    const h = spawnHostProbe({}) // 缺省 = createHostRuntimeFromEnv 生产全链
    probes.push(h)
    await waitFor(() => h.selfChecked, READY_TIMEOUT_MS, 'engine-self-check')
    await roundTrip(h, 'watch-roots', [noiseDir], 'green-watch-noise')
    await awaitSubscriptionLive(h, noiseDir, 'green')

    const quiet = await runPanelCycles(h, panelDir, QUIET_CYCLES, 'gq')
    const fbQuiet = h.frameBatches

    const state: StormState = { firstWriteAt: 0, lastWriteAt: 0, rounds: 0, stop: false, done: false }
    const stormP = injectNoiseStorm(noiseFiles, state, true)
    await waitFor(() => state.firstWriteAt > 0, READY_TIMEOUT_MS, '风暴首写')
    const storm = await runPanelCycles(h, panelDir, PANEL_CYCLES, 'gs')
    // 重叠精确判据：窗口闭幕时注入器未退出（done=false）= 风暴贯穿窗口
    // （替代 lastWriteAt>endedAt——stop 落在轮间 paced sleep 时后者假失败，run5 实证）
    const stormActiveAtWindowEnd = !state.done
    state.stop = true
    await stormP
    // 管线排空（debouncer 100ms trailing + guard 异步——计数静默 300ms=3× 防抖窗
    // 无增长 = 结构性排空判定，storm.6a1 waitQuiet 同口径）
    await waitQuiet(() => h.frameBatches, 300, 30_000, '绿臂①管线排空')
    const fbStorm = h.frameBatches - fbQuiet

    const q = dist(quiet.lat)
    const s = dist(storm.lat)
    const result = {
      arm: 'green-full-pipeline',
      scale: { noiseFiles: NOISE_FILES, panelCycles: PANEL_CYCLES, quietCycles: QUIET_CYCLES },
      stormRounds: state.rounds,
      quiet: q,
      storm: s,
      fbStorm,
      faults: h.faults,
      windowOverlap: { stormFirstWriteLtWindowStart: state.firstWriteAt < storm.startedAt, stormActiveAtWindowEnd },
      calibration: {
        WATCH_P95_GREEN_MS: 'G1：方案α L170/方案δ L173（subscribe=1 次内核调用亚 ms 级，50ms=百倍余量+IPC 往返）；方案γ L203；增强A §A3.4 G1 行 L155'
      }
    }
    evidenceLog('concurrency-watch-green', result)
    writeEvidence('concurrency', 'watch_roots_green.json', result)

    // 绿锚前置条件：风暴期间管线真实工作（真变化帧透传 >0 = guard/debouncer 在岗）
    expect(fbStorm).toBeGreaterThan(0)
    expect(h.faults).toEqual([])
    expect(h.exited).toBe(false)
    expect(state.firstWriteAt).toBeLessThan(storm.startedAt)
    expect(stormActiveAtWindowEnd).toBe(true)
    // G1 核心断言：风暴期间 50 次开闭（100 次往返）p95 < 50ms
    expect(s.p95).toBeLessThan(WATCH_P95_GREEN_MS)
  }, STRESS_FULL ? 300_000 : 180_000)
})

// ---------------------------------------------------------------------------
// ② 风暴期间门控求值（M7 噪声不劣化）
// ---------------------------------------------------------------------------

describe('6a-4② 风暴期间门控求值（M7 不劣化，与 rc3 四格表互证）', () => {
  const bridges: GateBridge[] = []
  const probes: ProbeHandle[] = []
  const chokidarWatchers: ChokidarWatcherLike[] = []

  afterEach(async () => {
    for (const b of bridges) await b.close().catch(() => undefined)
    bridges.length = 0
    for (const h of probes) {
      try {
        if (!h.exited) h.child.kill('SIGKILL')
      } catch {
        /* 已死 */
      }
    }
    probes.length = 0
    for (const w of chokidarWatchers) await w.close().catch(() => undefined)
    chokidarWatchers.length = 0
  })

  afterAll(() => {
    rmSync(join(FAMILY_ROOT, 'gate_red_ck'), { recursive: true, force: true })
    rmSync(join(FAMILY_ROOT, 'gate_green_noise'), { recursive: true, force: true })
  })

  it('红臂：chokidar as-is 同进程形态——风暴噪声传染门控求值 loop（M7 劣化实证）', async () => {
    const noiseDir = join(FAMILY_ROOT, 'gate_red_ck')
    const { injectFiles } = buildChokidarNoiseTree(noiseDir)
    const answer = { a: 'running' }
    const bridge = await startLiveBridge(answer)
    bridges.push(bridge)
    const source = createRepairedGateSource(buildRows(CHILD_COUNT), (id) => httpQueryChildStatus(bridge.port, id))

    let events = 0
    const noise = watchChokidarC0(noiseDir, { ignoreInitial: true }, () => events++)
    chokidarWatchers.push(noise.watcher)
    await noise.ready

    // 暖机（GATE_WARMUP 注释：冷连接混杂因子排除）+ 静默基线
    await runGateEvals(source, GATE_WARMUP)
    const quiet = await runGateEvals(source, GATE_EVALS)

    // 风暴期求值（同 loop：chokidar 目录重读/diff 与求值 Promise 链交错；
    // 固定轮数注入器 = 负载有界，队列形态存续贯穿窗口）
    const state: StormState = { firstWriteAt: 0, lastWriteAt: 0, rounds: 0, stop: false, done: false }
    const stormP = injectFixedRounds(injectFiles, state, RED_STORM_ROUNDS)
    await waitFor(() => state.firstWriteAt > 0, READY_TIMEOUT_MS, '风暴首写')
    const loop = startLoopHistogram()
    const eventsBefore = events
    const storm = await runGateEvals(source, GATE_EVALS, true) // fail-closed 计入红证据
    const eventsAtWindowEnd = events
    await sleep(300) // 队列存续实证（同红①口径）
    const queueActiveAtWindowEnd = events > eventsAtWindowEnd
    const snap = loop.snapshot()
    loop.h.disable()
    await stormP

    const q = dist(quiet.lat)
    const s = dist(storm.lat)
    const result = {
      arm: 'red-chokidar-as-is-gate',
      scale: { dirs: CHOKIDAR_DIRS, filesPerDir: CHOKIDAR_FILES_PER_DIR, nmFiles: CHOKIDAR_NM_FILES, flatFiles: CHOKIDAR_FLAT_FILES, gateEvals: GATE_EVALS, children: CHILD_COUNT },
      stormRounds: state.rounds,
      quiet: q,
      storm: s,
      degradeRatio: round2(s.p95 / Math.max(q.p95, 0.01)),
      failClosedDuringStorm: storm.failClosed, // >0 = 1s race 截断被噪声击穿（M7 红档实证）
      failCausesDuringStorm: storm.failCauses,
      eventsDuringStorm: events - eventsBefore,
      loopDuringStorm: snap,
      windowOverlap: { stormFirstWriteLtWindowStart: state.firstWriteAt < storm.startedAt, queueActiveAtWindowEnd }
    }
    evidenceLog('concurrency-gate-red', result)
    writeEvidence('concurrency', 'gate_eval_red.json', result)

    expect(events - eventsBefore).toBeGreaterThan(0)
    expect(state.firstWriteAt).toBeLessThan(storm.startedAt)
    expect(queueActiveAtWindowEnd).toBe(true)
    // 反例：同进程噪声传染下 M7 显著劣化（p95 劣化 ≥2× 或 1s 截断被击穿出
    // fail-closed——v3 §七「噪声不传染主进程」的反面实证，双形态任一即红）
    expect(s.p95 > q.p95 * RED_DEGRADE || storm.failClosed > 0).toBe(true)
  }, 300_000)

  it('绿臂：γ 进程隔离形态——风暴期间 M7 不劣化（比率+绝对双判据）+ 终态备忘命中零查询不劣化', async () => {
    const noiseDir = join(FAMILY_ROOT, 'gate_green_noise')
    const noiseFiles = buildNoiseTree(noiseDir, NOISE_FILES)
    const answer = { a: 'running' }
    const bridge = await startLiveBridge(answer)
    bridges.push(bridge)

    // 相位A（静默）：暖机 → 52 非终态真查询 → 52 终态备忘命中（与四格表桥活格互证）
    const sourceA = createRepairedGateSource(buildRows(CHILD_COUNT), (id) => httpQueryChildStatus(bridge.port, id))
    await runGateEvals(sourceA, GATE_WARMUP)
    const quietNT = await runGateEvals(sourceA, GATE_EVALS)
    answer.a = TERMINAL_STATUS
    await runGateEvals(sourceA, 1) // 备忘填充（52 条真查询）
    const reqsAfterPrime = bridge.requestCount()
    const quietMemo = await runGateEvals(sourceA, GATE_EVALS)
    expect(bridge.requestCount()).toBe(reqsAfterPrime) // 静默备忘命中零新增查询（对标四格表 second=0ms）

    // 相位B（风暴）：γ 形态——引擎在子进程，主进程（=测试进程）仅收合批帧
    const h = spawnHostProbe({}) // 缺省生产全链
    probes.push(h)
    await waitFor(() => h.selfChecked, READY_TIMEOUT_MS, 'engine-self-check')
    await roundTrip(h, 'watch-roots', [noiseDir], 'gate-green-watch')
    await awaitSubscriptionLive(h, noiseDir, 'gate-green')
    const fbBefore = h.frameBatches

    const state: StormState = { firstWriteAt: 0, lastWriteAt: 0, rounds: 0, stop: false, done: false }
    const stormP = injectNoiseStorm(noiseFiles, state, true)
    await waitFor(() => state.firstWriteAt > 0, READY_TIMEOUT_MS, '风暴首写')

    answer.a = 'running'
    const sourceB = createRepairedGateSource(buildRows(CHILD_COUNT), (id) => httpQueryChildStatus(bridge.port, id))
    const stormNT = await runGateEvals(sourceB, GATE_EVALS)
    answer.a = TERMINAL_STATUS
    await runGateEvals(sourceB, 1) // 风暴期备忘填充
    const reqsAfterStormPrime = bridge.requestCount()
    const stormMemo = await runGateEvals(sourceB, GATE_EVALS)
    const memoReqsDelta = bridge.requestCount() - reqsAfterStormPrime

    // 重叠精确判据（同绿①：done=false = 风暴贯穿至窗口闭幕）
    const stormActiveAtWindowEnd = !state.done
    state.stop = true
    await stormP
    // 管线排空（同绿臂① waitQuiet 口径）后采样帧计数
    await waitQuiet(() => h.frameBatches, 300, 30_000, '绿臂②管线排空')
    const fbStorm = h.frameBatches - fbBefore

    const qNT = dist(quietNT.lat)
    const sNT = dist(stormNT.lat)
    const qMemo = dist(quietMemo.lat)
    const sMemo = dist(stormMemo.lat)
    const result = {
      arm: 'green-utility-process-isolation',
      scale: { noiseFiles: NOISE_FILES, gateEvals: GATE_EVALS, children: CHILD_COUNT },
      stormRounds: state.rounds,
      nonTerminal: { quiet: qNT, storm: sNT, ratio: round2(sNT.p95 / Math.max(qNT.p95, 0.01)) },
      memoHit: { quiet: qMemo, storm: sMemo, stormMemoReqsDelta: memoReqsDelta },
      fbStorm,
      faults: h.faults,
      windowOverlap: { stormFirstWriteLtWindowStart: state.firstWriteAt < stormNT.startedAt, stormActiveAtWindowEnd },
      calibration: {
        GATE_GREEN_RATIO: 'γ 形态主进程仅收合批帧，增量≈0；3 = 实测比率 ×2 余量（首跑回填）',
        GATE_GREEN_ABS_MS: '(桥活底噪 40ms + M3 绿档 50ms) × 1.67 = 150ms（增强A §A2.1 M3 + G-3b 桥活格 first=14ms）',
        GATE_MEMO_P95_MS: 'M7 桥活绿档 ≤50ms（增强A §A2.1 M7；备忘命中零网络查询）'
      },
      rc3互证: { 桥活格_first_ms: 14, 桥活格_second_ms: 0, 本臂静默非终态_p50: qNT.p50, 本臂静默备忘_p95: qMemo.p95 }
    }
    evidenceLog('concurrency-gate-green', result)
    writeEvidence('concurrency', 'gate_eval_green.json', result)

    expect(fbStorm).toBeGreaterThan(0) // 风暴期管线真实工作（合批帧到达主进程）
    expect(h.faults).toEqual([])
    expect(h.exited).toBe(false)
    expect(state.firstWriteAt).toBeLessThan(stormNT.startedAt)
    expect(stormActiveAtWindowEnd).toBe(true)
    // M7 不劣化量化判据（非终态臂）：比率 + 绝对双界
    expect(sNT.p95).toBeLessThanOrEqual(Math.max(qNT.p95 * GATE_GREEN_RATIO, GATE_GREEN_ABS_MS))
    // 终态备忘命中臂：风暴期零新增桥请求（备忘语义不被噪声破坏）+ p95 ≤ M7 桥活绿档
    expect(memoReqsDelta).toBe(0)
    expect(sMemo.p95).toBeLessThanOrEqual(GATE_MEMO_P95_MS)
  }, STRESS_FULL ? 300_000 : 180_000)
})

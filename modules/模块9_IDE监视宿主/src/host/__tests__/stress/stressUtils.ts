// stressUtils.ts——G-6a 压测电池公用工具（6a-1 风暴族 / 6a-2 病态树族共用）。
//
// 标定常量全部带依据注释（popper-sword-coding 标定纪律：无依据常量 = 不合规）：
// - FRAME_WAIT_MS / DIGEST_LIMIT_MS / LOOP_P99_GREEN_MS / FRAME_RATIO_GREEN
//   均直接引用增强A §A2.1 M1-M7 三档阈值（.trae/documents/20260906_模块0_F7支线
//   增强A_基线与性能框架.md），并经 G-1a B-1 探针实测回填
//   （test_reports/f7_baseline_20260911/baseline_table.md）。
import { mkdirSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { monitorEventLoopDelay, type IntervalHistogram } from 'node:perf_hooks'
import { fileURLToPath } from 'node:url'

// ---------------------------------------------------------------------------
// 路径锚点（绝对路径解析纪律：rules-0 §三 file_pathing）
// stress/ → __tests__ → host → src → 模块9 → modules → 仓库根（上 6 级）
// ---------------------------------------------------------------------------
const HERE = fileURLToPath(new URL('.', import.meta.url))
/** 本目录（stress/）绝对路径——fixture 子进程定位用（ESM 下无 __dirname）。 */
export const STRESS_DIR = HERE
export const REPO_ROOT = resolve(HERE, '..', '..', '..', '..', '..', '..')
export const STRESS_REPORT_ROOT = join(REPO_ROOT, 'evidence', 'tasks', 'f7_stress_20260912')
export const TREES_ROOT = join(STRESS_REPORT_ROOT, 'trees')

/** 引擎配置（与 engineBehavior.test.ts 同形；仅 start 自检消费）。 */
export const STRESS_CONFIG = {
  backend: 'parcel-windows' as const,
  ignoreMode: 'js-early-exit' as const,
  ignoreGlobs: [],
  debounceMs: 100,
  revalidateIntervalMs: 5000,
  revalidateMaxPaths: 100,
  heartbeatIntervalMs: 2000
}

// ---------------------------------------------------------------------------
// 标定常量（逐条依据）
// ---------------------------------------------------------------------------

/**
 * 帧到达等待上限 8000ms。
 * 依据 = G-1a C3 real 帧延迟实测 p99=171.62ms / max=172.71ms（baseline_table.md M-d
 * 行），8000ms ≈ 46× p99；与既有 engineBehavior.test.ts waitForFrame 同口径。
 */
export const FRAME_WAIT_MS = 8000

/**
 * 风暴消化时间绿档上限 10_000ms。
 * 依据 = 增强A §A2.1 M5 绿档「消化<10s」（防抖窗 100ms × 批次数的经验上界）。
 */
export const DIGEST_LIMIT_MS = 10_000

/**
 * 风暴期间 event-loop delay p99 绿档上限 50ms。
 * 依据 = 增强A §A2.1 M3 绿档「<50ms」（输入到响应 3 帧=48ms@60Hz 手感预算取整上浮）；
 * G-1a C3 风暴实测 p99=31.26ms（baseline_table.md M-e 行）留有 1.6× 余量。
 */
export const LOOP_P99_GREEN_MS = 50

/**
 * 收帧比绿档常数 ≤2（对写入次数口径）。
 * 依据 = 增强A §A2.1 M5「收帧比≤真变化数×2」+ G-1a 级 3 处置回填：「B6 收帧比断言
 * 常数维持 ≤2（本即「对写入次数」口径，C3 1.10 绿档成立）」（baseline_table.md L77）。
 */
export const FRAME_RATIO_GREEN = 2

/**
 * 静默期判定窗 1500ms（负断言用）。
 * 依据 = engineBehavior.test.ts expectNoFrame 既有口径（大于双后端事件回环常态：
 * C3 帧延迟 max 172.71ms 的 8.7× 余量）。
 */
export const QUIET_WINDOW_MS = 1500

// ---------------------------------------------------------------------------
// 规模开关：F7_STRESS=full 跑正式 10k/1k/万级平铺/真实树；缺省短周期（常规套件不拖慢）
// 正式跑法（主线程收口复跑同口径）：
//   $env:F7_STRESS='full'; python launcher.py pnpm vitest run src/host/__tests__/stress/<file>
// ---------------------------------------------------------------------------
export const STRESS_FULL = process.env.F7_STRESS === 'full'

export interface StressScale {
  /** 10k 写入风暴阶段A：同内容重写（mtime 变/hash 不变）文件数。 */
  touchFiles: number
  /** 10k 写入风暴阶段B：真变内容（每轮新内容）文件数。 */
  changeFiles: number
  /** 写入轮数（每文件每轮 1 写；注入器按轮定速——每轮补足 MIN_ROUND_MS，
   *  使同文件重复写间距与机器速度无关，结构性避开引擎合并窗）。 */
  rounds: number
  /** rename 风暴：成对 rename 次数。 */
  renames: number
  /** 平铺单目录文件数（full = 万级）。 */
  flatFiles: number
}

export const SCALE: StressScale = STRESS_FULL
  ? { touchFiles: 1800, changeFiles: 200, rounds: 5, renames: 1000, flatFiles: 10000 }
  : { touchFiles: 360, changeFiles: 100, rounds: 3, renames: 200, flatFiles: 1200 }

/**
 * 注入器最小轮时长 1200ms（同文件重复写间距下界）。
 * 标定依据（本族实测三点）：间距 292ms → 事件被引擎合并至 0.48×（1115/2300，
 * storm_default_run2.log）；间距 840ms → 零合并 1.10×（G-1a C3 11039/10000，
 * baseline_table.md M-e 行）；故合并窗 ∈ (292, 840)。取 1200ms = 840×1.43 余量。
 * 红臂「rawEvents ≥ 0.8×写入」断言同时充当合并窗 <1200ms 的在线核验
 * （若未来引擎版本合并窗拉大，红臂先红 = fail-visible，不产生静默绿）。
 */
export const MIN_ROUND_MS = 1200

/** full 总写入 = (1800+200)×5 = 10_000；default = (360+100)×3 = 1_380。 */
export function totalWrites(s: StressScale): number {
  return (s.touchFiles + s.changeFiles) * s.rounds
}

// ---------------------------------------------------------------------------
// 等待原语（结构性等待：轮询条件成立，禁固定 sleep 撞概率；上限兜底 fail-visible）
// ---------------------------------------------------------------------------

export const sleep = (ms: number): Promise<void> => new Promise((r) => setTimeout(r, ms))

/** 条件成立等待（50ms 轮询步长；超时抛错 = 窗口化断言的失败关闭分支）。 */
export async function waitFor(cond: () => boolean, timeoutMs: number, what: string): Promise<void> {
  const t0 = Date.now()
  while (!cond()) {
    if (Date.now() - t0 > timeoutMs) throw new Error(`waitFor 超时（${timeoutMs}ms）：${what}`)
    await sleep(50)
  }
}

/**
 * 事件静默期等待：计数器在 quietMs 内无增长即返回（用于风暴消化终点判定与
 * 安装期事件退潮——结构性判定，非拍脑袋定时器）。quietMs 缺省 300ms =
 * 3× 防抖生产窗（DEBOUNCE_MS=100，clocks.ts），保证最后一个防抖窗完成 trailing flush。
 */
export async function waitQuiet(
  counter: () => number,
  quietMs = 300,
  timeoutMs = 30_000,
  what = '事件流静默'
): Promise<void> {
  const t0 = Date.now()
  let last = counter()
  let lastChange = Date.now()
  while (true) {
    if (Date.now() - lastChange >= quietMs) return
    if (Date.now() - t0 > timeoutMs) throw new Error(`waitQuiet 超时（${timeoutMs}ms）：${what}`)
    await sleep(50)
    const c = counter()
    if (c !== last) {
      last = c
      lastChange = Date.now()
    }
  }
}

// ---------------------------------------------------------------------------
// 观测面
// ---------------------------------------------------------------------------

/** frame-batch 收集 port（hostPipeline.test.ts RecordsPort 同形：emitter encode 真校验）。 */
export class RecordsPort {
  readonly sent: Array<{ type: string; payload: unknown }> = []
  /** 最近一批 frame-batch 的 postMessage 时刻（performance.now），消化时间测量端点。 */
  lastBatchAt = 0
  postMessage(message: unknown): void {
    const m = message as { type: string; payload: unknown }
    this.sent.push(m)
    if (m.type === 'frame-batch') this.lastBatchAt = performance.now()
  }
  batches(): number {
    return this.sent.filter((m) => m.type === 'frame-batch').length
  }
  frames(): Array<Record<string, unknown>> {
    const out: Array<Record<string, unknown>> = []
    for (const m of this.sent) {
      if (m.type !== 'frame-batch') continue
      out.push(...(m.payload as { frames: Array<Record<string, unknown>> }).frames)
    }
    return out
  }
}

/** loop delay 直方图手柄（测量窗 = 注入起 → 消化止；ms 口径输出）。 */
export interface LoopHistogram {
  readonly h: IntervalHistogram
  snapshot(): { p50: number; p95: number; p99: number; max: number }
}

export function startLoopHistogram(): LoopHistogram {
  const h = monitorEventLoopDelay({ resolution: 20 })
  h.enable()
  return {
    h,
    snapshot() {
      const ms = (ns: number) => Math.round((ns / 1e6) * 100) / 100
      return { p50: ms(h.percentile(50)), p95: ms(h.percentile(95)), p99: ms(h.percentile(99)), max: ms(h.max) }
    }
  }
}

// ---------------------------------------------------------------------------
// 证据落盘（仅 full 跑写测量 JSON——default 短周期跑不覆盖正式证据；tee 日志另由
// 执行命令 Tee-Object 承载）
// ---------------------------------------------------------------------------

export function writeEvidence(
  family: 'storm' | 'pathological' | 'soak' | 'concurrency',
  name: string,
  data: unknown
): void {
  if (!STRESS_FULL) return
  const dir = join(STRESS_REPORT_ROOT, family)
  mkdirSync(dir, { recursive: true })
  writeFileSync(join(dir, name), JSON.stringify(data, null, 2) + '\n', 'utf8')
}

/** 控制台证据行（tee 落盘载体）：单行 JSON，前缀便于 grep。 */
export function evidenceLog(tag: string, data: unknown): void {
  console.log(`[STRESS-EVIDENCE] ${tag} ${JSON.stringify(data)}`)
}

export { tmpdir }

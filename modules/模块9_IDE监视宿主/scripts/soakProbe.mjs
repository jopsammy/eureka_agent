// soakProbe.mjs——G-6a Task 6a-1③ 30min 持续 churn 浸泡探针（standalone Node 脚本，
// 不经 vitest；主线程后台跑 30min 正式测量，本脚本自带 60s 短周期自检能力）。
//
// 测量（增强A §A2.1 指标框架）：
//   M2 稳态归因 CPU（进程自测 cpuUsage 增量——进程边界即归因边界）
//   M6 RSS 漂移（memoryUsage 采样序列）
//   句柄计数（process._getActiveHandles() JS 可观测代理——60s 自检实证：该代理对
//     napi TSFN 句柄与定时器均不可见（恒 0），字段保留仅为格式占位；OS 级句柄
//     泄漏判定维持 G-1a 登记口径「无 handle.exe → 设计级预期，当前不可判定」，
//     本探针不冒充实测）
//   M3 loop delay 直方图（每采样窗 monitorEventLoopDelay 快照）
//   事件计数（raw / JS-matcher 过滤后，no-glob 吞吐观测）
//
// 生产同构口径声明：subscribe 配置逐字段对齐 parcelEngineAdapter.ts——
//   backend 'windows' 钉死 + root 入引擎 \\?\ 前缀 + root 层 7 目录 ignorePaths
//   绝对路径下发（同形前缀）+ 嵌套/文件模式由 JS 段集 matcher 早退（同步源 =
//   src/shared/ignoreRules.ts IGNORE_DIR_NAMES/IGNORE_FILE_SUFFIXES，此处为探针
//   侧最小复制——探针不测 matcher 正确性（那是单测域），只测其稳态成本）。
//   溢出自愈复制 N-1 最小形态（buffer overflow → resubscribe），防 30min 内
//   订阅死亡后漂移测量失真。
//
// 用法（模块9 目录下；node 须经 python launcher 绕行——P-A2 安全层）：
//   python launcher.py node scripts/soakProbe.mjs --duration 1800 --out <abs jsonl> [--root <dir>] [--churnMs 50] [--sampleMs 5000] [--hot 20]
// 输出：JSONL，每行 {type:'sample',...}；末行 {type:'summary',...}（漂移汇总）。
import { mkdirSync, writeFileSync } from 'node:fs'
import { rename, unlink, writeFile } from 'node:fs/promises'
import { dirname, join, resolve } from 'node:path'
import { monitorEventLoopDelay } from 'node:perf_hooks'
import { fileURLToPath } from 'node:url'

import * as parcelWatcher from '@parcel/watcher'

// ---------------------------------------------------------------------------
// 参数解析
// ---------------------------------------------------------------------------
const HERE = dirname(fileURLToPath(import.meta.url))
const REPO_ROOT = resolve(HERE, '..', '..', '..')

function parseArgs(argv) {
  const args = {
    duration: 1800,
    out: null,
    root: join(REPO_ROOT, 'evidence', 'tasks', 'f7_stress_20260912', 'trees', 'soak'),
    churnMs: 50,
    sampleMs: 5000,
    hot: 20
  }
  for (let i = 0; i < argv.length; i += 2) {
    const k = argv[i].replace(/^--/, '')
    const v = argv[i + 1]
    if (!(k in args)) throw new Error(`unknown arg --${k}`)
    args[k] = k === 'out' || k === 'root' ? v : Number(v)
  }
  if (!args.out) throw new Error('--out <abs jsonl path> 必填')
  if (!(args.duration > 0) || !(args.churnMs > 0) || !(args.sampleMs > 0)) {
    throw new Error('duration/churnMs/sampleMs 必须为正数')
  }
  return args
}

// ---------------------------------------------------------------------------
// 生产同构订阅配置（逐字段对齐 parcelEngineAdapter.ts；同步源注释见文件头）
// ---------------------------------------------------------------------------
const IGNORE_DIR_NAMES = new Set(['node_modules', '.git', 'dist', 'build', 'out', 'coverage', '.next'])
const IGNORE_FILE_SUFFIXES = ['.asar']

function toPrefixed(p) {
  return '\\\\?\\' + p.replace(/\//g, '\\')
}
function normalize(p) {
  return String(p).replace(/^\\\\?\\/, '').replace(/\\/g, '/').toLowerCase()
}
function shouldIgnoreEarlyExit(normalizedPath) {
  const segments = normalizedPath.split('/')
  for (const seg of segments) if (IGNORE_DIR_NAMES.has(seg)) return true
  const last = segments[segments.length - 1]
  for (const s of IGNORE_FILE_SUFFIXES) if (last.endsWith(s)) return true
  return false
}

// ---------------------------------------------------------------------------
// 主流程
// ---------------------------------------------------------------------------
async function main() {
  const args = parseArgs(process.argv.slice(2))
  const churnDir = join(args.root, 'churn')
  mkdirSync(churnDir, { recursive: true })
  mkdirSync(dirname(args.out), { recursive: true })

  // 状态（采样窗内累计）
  let eventsRaw = 0
  let eventsPass = 0
  let overflowCount = 0
  let resubscribeCount = 0
  let sub = null
  let closed = false

  const prefixedRoot = toPrefixed(args.root)
  const engineIgnore = [...IGNORE_DIR_NAMES].map((n) => `${prefixedRoot}\\${n}`)

  async function subscribe() {
    sub = await parcelWatcher.subscribe(
      prefixedRoot,
      (err, evts) => {
        try {
          if (err) {
            // N-1 最小复刻：buffer overflow → 订阅已被引擎拆除 → 立即 resubscribe
            if (/buffer overflow/i.test(String(err && err.message ? err.message : err))) {
              overflowCount++
              void resubscribe()
            }
            return
          }
          eventsRaw += evts.length
          for (const e of evts) if (!shouldIgnoreEarlyExit(normalize(e.path))) eventsPass++
        } catch {
          // S-B7 边界纪律同构：napi 回调内绝不上抛
        }
      },
      { backend: 'windows', ignore: engineIgnore }
    )
  }

  let resubscribing = null
  async function resubscribe() {
    if (resubscribing) return resubscribing // 单飞
    resubscribing = (async () => {
      if (closed) return
      resubscribeCount++
      try {
        await sub?.unsubscribe()
      } catch {}
      if (!closed) await subscribe()
    })().finally(() => (resubscribing = null))
    return resubscribing
  }

  await subscribe()

  // churn 注入器：hot 文件轮转写（每 churnMs 一次）+ 每 100 tick 一次 rename 对
  // + 每 200 tick 一次 delete/create 循环——覆盖写/rename/删建三类事件形态。
  const hotPaths = []
  for (let i = 0; i < args.hot; i++) {
    const p = join(churnDir, `hot_${i}.txt`)
    writeFileSync(p, 'init')
    hotPaths.push(p)
  }
  let tick = 0
  let churnErrors = 0
  const churnTimer = setInterval(() => {
    const i = tick % args.hot
    const phase = tick % 200
    tick++
    void (async () => {
      try {
        if (phase < 100) {
          await writeFile(hotPaths[i], `content-${tick}`)
        } else if (phase < 102) {
          const a = join(churnDir, `ren_a_${i}.txt`)
          const b = join(churnDir, `ren_b_${i}.txt`)
          await writeFile(a, `r${tick}`)
          await rename(a, b)
        } else if (phase === 150) {
          const p = join(churnDir, `del_${i}.txt`)
          await writeFile(p, `d${tick}`)
          await unlink(p)
        }
      } catch {
        churnErrors++ // churn 自身 IO 竞态（rename 目标已存在等）不计入引擎测量
      }
    })()
  }, args.churnMs)

  // 采样器
  const out = []
  const t0 = Date.now()
  const cpu0 = process.cpuUsage()
  let wall0 = t0
  let cpuPrev = cpu0
  const rssStart = process.memoryUsage().rss
  const handlesStart = process._getActiveHandles().length
  let hist = monitorEventLoopDelay({ resolution: 20 })
  hist.enable()

  function sample() {
    const now = Date.now()
    const cpu = process.cpuUsage()
    const wallDeltaMs = now - wall0
    const cpuDeltaUs = cpu.user + cpu.system - (cpuPrev.user + cpuPrev.system)
    cpuPrev = cpu
    wall0 = now
    hist.disable()
    const mem = process.memoryUsage()
    out.push(
      JSON.stringify({
        type: 'sample',
        t: new Date(now).toISOString(),
        elapsedS: Math.round((now - t0) / 1000),
        cpuPct: Math.round(((cpuDeltaUs / 1000 / wallDeltaMs) * 100) * 100) / 100, // 单核占比 %
        rssMB: Math.round((mem.rss / 1048576) * 10) / 10,
        heapMB: Math.round((mem.heapUsed / 1048576) * 10) / 10,
        handles: process._getActiveHandles().length, // JS 代理口径（见文件头）
        loopP50ms: Math.round(hist.percentile(50) / 1e4) / 100,
        loopP99ms: Math.round(hist.percentile(99) / 1e4) / 100,
        loopMaxMs: Math.round(hist.max / 1e4) / 100,
        eventsRaw,
        eventsPass,
        overflowCount,
        resubscribeCount,
        churnErrors
      })
    )
    eventsRaw = 0
    eventsPass = 0
    hist = monitorEventLoopDelay({ resolution: 20 })
    hist.enable()
    writeFileSync(args.out, out.join('\n') + '\n', 'utf8') // 每窗重写全量（小数据量，防中途丢采样）
  }

  const sampleTimer = setInterval(sample, args.sampleMs)

  // 到期收尾
  await new Promise((r) => setTimeout(r, args.duration * 1000))
  closed = true
  clearInterval(churnTimer)
  clearInterval(sampleTimer)
  hist.disable()

  const mem = process.memoryUsage()
  const summary = {
    type: 'summary',
    durationS: args.duration,
    root: args.root,
    rssStartMB: Math.round((rssStart / 1048576) * 10) / 10,
    rssEndMB: Math.round((mem.rss / 1048576) * 10) / 10,
    rssDriftMB: Math.round(((mem.rss - rssStart) / 1048576) * 10) / 10,
    handlesStart,
    handlesEnd: process._getActiveHandles().length,
    overflowCount,
    resubscribeCount,
    churnErrors,
    samples: out.length
  }
  out.push(JSON.stringify(summary))
  writeFileSync(args.out, out.join('\n') + '\n', 'utf8')
  try {
    await sub?.unsubscribe()
  } catch {}
  console.log('SOAK_DONE ' + JSON.stringify(summary))
  process.exit(0)
}

main().catch((e) => {
  console.error('SOAK_FATAL ' + String(e && e.stack ? e.stack : e))
  process.exit(1)
})

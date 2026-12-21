// b6ProbeMain.cjs——G-6b Task 6b「同一探针重跑」的 B6 主进程侧探针（Electron 上下文）。
//
// 定位（增强A §A3.2 B6 行 / §A3.3 探针即红绿对照组）：
//   B-1（probe.js）红锚 = 生产形态 watcher 与测量同进程；B6 绿 = F7 生产形态
//   （Electron Browser 主进程 + utilityProcess.fork 子进程承载 watcher，主进程仅收
//   薄帧）。**测量点 = 主进程**——这正是 G0「机械轨道抽屉」的量化对象：
//   M2 主进程归因 CPU / M3 主进程 event-loop delay / M6 主进程 RSS。
//
// 与 B-1 的仪器可比性（逐条登记，不掩盖差异）：
//   - 测量项 M-a~M-e 的结构、分位数口径（type-7 由 verifier 重算）、风暴注入面
//     （128 worker / s_{i%uniq} / noise 目录）与 probe.js 逐字同构；
//   - 差异 1：注入器在**独立进程**（b6StormWriter），B-1 在主进程内 → B-1 含注入
//     负载（偏严）、B6 纯消费口径（偏宽）；两侧同以 M3 绿档 50ms 判定。
//   - 差异 2：M1 挂载以**引擎自检 scanMs**（增强A §A2.1 M1 明定「生产=B2 引擎自检
//     回路 scanMs」）为主口径 + watchAckMs/subActiveMs 为辅（watch-roots 为 N-11
//     异步订阅、ack 即回，主进程无精确 settled 观测口，如实登记）。
//   - 差异 3：B-1 口径 = 单进程自测；B6 追加 getAppMetrics 双进程归因
//     （Browser vs Utility）= γ §2.3 选型的原生观测面。
//
// 用法（必须经 Python subprocess 拉起 electron.exe，P-A2 安全层）：
//   electron.exe scripts/electron/b6ProbeMain.cjs --tree=real|synth --out=<abs jsonl>
//     [--steady=300] [--total=10000] [--uniq=2000] [--noise=200] [--label=<tag>]
// 输出：JSONL（每行一采样/一事件，语义与 B-1 data/*.jsonl 对齐）+ 末行 run_end。
'use strict'
const fs = require('node:fs')
const path = require('node:path')
const os = require('node:os')
const http = require('node:http')
const { app, utilityProcess } = require('electron')
const { performance, monitorEventLoopDelay } = require('node:perf_hooks')

// ---------------------------------------------------------------------------
// 路径与参数
// ---------------------------------------------------------------------------
const HERE = __dirname
const MODULE9 = path.resolve(HERE, '..', '..')
const REPO_ROOT = path.resolve(MODULE9, '..', '..')
const HOST_ENTRY = path.join(MODULE9, 'dist', 'host', 'watcherHost.cjs')
const WRITER_ENTRY = path.join(HERE, 'b6StormWriter.cjs')
const { decode, PROTOCOL_VERSION } = require(path.join(MODULE9, 'dist', 'index.cjs'))

function arg(name, def) {
  const a = process.argv.find((x) => x.startsWith(`--${name}=`))
  return a ? a.slice(name.length + 3) : def
}
const TREE = arg('tree', null) // real | synth
const OUT = arg('out', null)
const LABEL = arg('label', 'b6')
const STEADY_SEC = Number(arg('steady', '300'))
const TOTAL = Number(arg('total', '10000'))
const UNIQ = Number(arg('uniq', '2000'))
const NOISE = Number(arg('noise', '200'))
const GENTLE_COUNT = Number(arg('gentle', '100'))
/** M7 深挖开关（缺省关；开启则在同一运行的挂载后即刻再跑一次门控臂，用于 early/late 对照）。 */
const GATE_EARLY = arg('gateEarly', '0') === '1'
if (!TREE || !OUT) {
  console.error('usage: --tree=real|synth --out=<abs jsonl>')
  app.exit(2)
}

const REAL_ROOT = 'd:\\eureka_agent'
const PROBE_SANDBOX = path.join(REPO_ROOT, 'sandbox', 'f7_baseline_probe')
const SYNTH_ROOT = path.join(PROBE_SANDBOX, 'synth_tree')
const ROOT = TREE === 'real' ? REAL_ROOT : SYNTH_ROOT
const GENTLE_DIR = TREE === 'real' ? path.join(PROBE_SANDBOX, 'workdir_real') : path.join(SYNTH_ROOT, 'gentle_area')
const STORM_DIR = path.join(SYNTH_ROOT, 'storm_area')
const NOISE_DIR = path.join(SYNTH_ROOT, 'node_modules', 'pkg-a')

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))
const norm = (p) => path.resolve(p).replace(/\\/g, '/').toLowerCase()

// ---------------------------------------------------------------------------
// JSONL 落盘（B-1 同构：稳态窗口缓冲后一次性落盘，防自注入污染测量）
// ---------------------------------------------------------------------------
fs.mkdirSync(path.dirname(OUT), { recursive: true })
const fd = fs.openSync(OUT, 'a')
let deferWrite = false
let buffer = []
function emit(obj) {
  obj.ts = new Date().toISOString()
  obj.tree = TREE
  const line = JSON.stringify(obj)
  if (deferWrite) buffer.push(line)
  else fs.writeSync(fd, line + '\n')
}
function flush() {
  while (buffer.length) fs.writeSync(fd, buffer.shift() + '\n')
}

// ---------------------------------------------------------------------------
// 全局测量状态
// ---------------------------------------------------------------------------
const hLoop = monitorEventLoopDelay({ resolution: 20 })
hLoop.enable()
let frameCounter = 0
let batchCounter = 0
let decodeFail = 0
let stormActive = false
let stormFrames = 0
let stormNoiseFrames = 0
/** 风暴期「出过帧的去重路径」——R1「无文件静默丢失」的直接判据面（= 与 uniqFiles 比对）。 */
let stormPaths = new Set()
let lastFramePerf = 0
let gentlePending = null // Map<normPath, tWritePerf>
const noisePrefix = norm(NOISE_DIR) + '/'
const faults = []

function histoSnapshot() {
  const ms = (ns) => +(ns / 1e6).toFixed(2)
  return { p50ms: ms(hLoop.percentile(50)), p95ms: ms(hLoop.percentile(95)), p99ms: ms(hLoop.percentile(99)), maxMs: ms(hLoop.max) }
}

/** getAppMetrics 归因采样：主进程（Browser）vs 子进程（Utility）。 */
function metricsSample() {
  const list = app.getAppMetrics()
  const main = list.find((m) => m.type === 'Browser') || null
  const utils = list.filter((m) => m.type === 'Utility')
  const pick = (m) =>
    m
      ? {
          pid: m.pid,
          cpuPct: +(m.cpu ? m.cpu.percentCPUUsage : 0).toFixed(3),
          rssMB: +(((m.memory ? m.memory.workingSetSize : 0) || 0) / 1024).toFixed(1)
        }
      : null
  return { main: pick(main), utilities: utils.map(pick) }
}

// ---------------------------------------------------------------------------
// host 子进程线束（F7 生产形态：utilityProcess.fork dist 真身）
// ---------------------------------------------------------------------------
let msgSeq = 0
function nextId() {
  return `${LABEL}-${msgSeq++}`
}

function forkHost() {
  const child = utilityProcess.fork(HOST_ENTRY, [], { stdio: 'pipe' })
  const rec = { child, pid: -1, byType: (t) => rec.messages.filter((m) => m.type === t), messages: [], stderr: '', exited: null }
  child.on('spawn', () => {
    rec.pid = child.pid
    emit({ type: 'host_spawn', pid: child.pid, hostEntry: HOST_ENTRY })
  })
  child.on('message', (m) => {
    try {
      decode(m)
    } catch {
      decodeFail++
    }
    rec.messages.push(m)
    if (m.type === 'engine-self-check') {
      emit({
        type: 'engine_self_check',
        backend: m.payload.backend,
        ok: m.payload.ok,
        scanMs: m.payload.scanMs,
        detail: m.payload.detail
      })
    } else if (m.type === 'frame-batch') {
      batchCounter++
      for (const f of m.payload.frames || []) {
        frameCounter++
        if (stormActive) {
          stormFrames++
          lastFramePerf = performance.now()
          const np = norm(f.path)
          if (np.startsWith(noisePrefix)) stormNoiseFrames++
          else stormPaths.add(np)
        }
        if (gentlePending && gentlePending.has(norm(f.path))) {
          const t0 = gentlePending.get(norm(f.path))
          gentlePending.delete(norm(f.path))
          emit({ type: 'frame', kind: f.kind, path: norm(f.path), latencyMs: +(performance.now() - t0).toFixed(3) })
        }
      }
    } else if (m.type === 'fault-report') {
      faults.push(String(m.payload && m.payload.kind))
    } else if (m.type === 'seq-gap') {
      faults.push(`seq-gap:${m.payload && m.payload.cause}`)
    }
  })
  if (child.stdout) child.stdout.on('data', (d) => emit({ type: 'child_out', line: String(d).trim() }))
  if (child.stderr)
    child.stderr.on('data', (d) => {
      rec.stderr += String(d)
      emit({ type: 'child_err', line: String(d).trim().slice(0, 400) })
    })
  child.on('exit', (code, signal) => {
    rec.exited = { code, signal }
    emit({ type: 'host_exit', code, signal })
  })
  return rec
}

function send(rec, type, payload) {
  const id = nextId()
  rec.child.postMessage({ version: PROTOCOL_VERSION, type, id, payload })
  return id
}
async function waitFor(cond, timeoutMs, what) {
  const t0 = Date.now()
  while (!cond()) {
    if (Date.now() - t0 > timeoutMs) throw new Error(`waitFor 超时（${timeoutMs}ms）：${what}`)
    await sleep(25)
  }
  return Date.now() - t0
}

/**
 * 安装期退潮（结构性等待，非调参）：挂载后引擎仍有初始扫尾事件与防抖 flush 在途，
 * 直接进温和帧测量会把「挂载余波」记进 M4。判据 = 帧计数在 1500ms 内无增长
 * （>3× 防抖窗，同 stressUtils.waitQuiet 口径）+ 一个防抖窗的余量。
 */
async function settleAfterMount() {
  const t0 = Date.now()
  let last = frameCounter
  let lastChange = Date.now()
  for (;;) {
    if (Date.now() - lastChange >= 1500) break
    if (Date.now() - t0 > 30000) break
    await sleep(100)
    if (frameCounter !== last) {
      last = frameCounter
      lastChange = Date.now()
    }
  }
  await sleep(300) // 一个防抖窗余量（DEBOUNCE_MS=100，clocks.ts）
  emit({ type: 'settle', waitedMs: Date.now() - t0, framesAtSettle: frameCounter })
}

// ---------------------------------------------------------------------------
// M-a 挂载（M1）
// ---------------------------------------------------------------------------
async function measureMount(rec) {
  hLoop.reset()
  const t0 = performance.now()
  const wId = send(rec, 'watch-roots', { roots: [ROOT] })
  await waitFor(() => rec.byType('ack').some((m) => m.payload.ackTo === wId), 5000, 'watch-roots ack')
  const watchAckMs = +(performance.now() - t0).toFixed(1)
  const want = norm(ROOT)
  const subActiveMs = await waitFor(
    () => rec.byType('heartbeat').some((m) => (m.payload.watchedRoots || []).map(norm).includes(want)),
    15000,
    '心跳 watchedRoots 含目标 root'
  )
  const scan = rec.byType('engine-self-check')[0]
  emit({
    type: 'mount',
    mountMs: scan ? scan.payload.scanMs : null, // 主口径 = 引擎自检 scanMs（增强A §A2.1 M1 生产口径）
    semantics: '引擎自检 scanMs（backend subscribe+事件回环）；watch-roots 为 N-11 异步订阅，ack 即回',
    watchAckMs,
    subActiveMs,
    backend: scan ? scan.payload.backend : null,
    selfCheckOk: scan ? scan.payload.ok : null
  })
  emit({ type: 'scan_loop', ...histoSnapshot() })
}

// ---------------------------------------------------------------------------
// M-c 稳态（M2/M6，零注入）
// ---------------------------------------------------------------------------
async function measureSteady(seconds) {
  deferWrite = true
  const samples = Math.max(1, Math.floor(seconds / 5))
  const startFrames = frameCounter
  let prevCpu = process.cpuUsage()
  let prevT = performance.now()
  for (let i = 0; i < samples; i++) {
    await sleep(5000)
    const cpu = process.cpuUsage()
    const t = performance.now()
    const cpuMs = (cpu.user - prevCpu.user + cpu.system - prevCpu.system) / 1000
    const el = t - prevT
    const m = metricsSample()
    emit({
      type: 'steady_sample',
      seq: i,
      cpuPercent: +((cpuMs / el) * 100).toFixed(3), // 主进程自测（cross-check）
      metricsMainCpuPct: m.main ? m.main.cpuPct : null, // getAppMetrics 主进程归因
      metricsUtilCpuPct: m.utilities.reduce((a, b) => a + (b.cpuPct || 0), 0),
      rssMB: +(process.memoryUsage().rss / 1048576).toFixed(1),
      metricsMainRssMB: m.main ? m.main.rssMB : null,
      metricsUtilRssMB: m.utilities.reduce((a, b) => a + (b.rssMB || 0), 0),
      framesSoFar: frameCounter - startFrames
    })
    prevCpu = cpu
    prevT = t
  }
  const m = metricsSample()
  emit({
    type: 'steady_summary',
    windowSec: seconds,
    totalFrames: frameCounter - startFrames,
    rssMainMB: m.main ? m.main.rssMB : null,
    rssUtilMB: m.utilities.reduce((a, b) => a + (b.rssMB || 0), 0)
  })
  deferWrite = false
  flush()
}

// ---------------------------------------------------------------------------
// M-d 温和帧延迟（M4）
// ---------------------------------------------------------------------------
/**
 * M4 帧到达延迟：**逐文件节奏化**（写一个 → 等该文件帧到达 → 下一个）。
 *
 * 为什么不突发写：若把 100 个写入挤在同一防抖窗内，帧会成批到达，逐位延迟 =
 * 「突发时长 + 末次 flush 延迟 − 该位写入时刻」——测的是突发时长而非单次变更延迟
 * （首跑实测：0.3s 突发下延迟 108→531ms 单调递减，纯突发伪影）。节奏化后每个
 * 采样 = 单次磁盘变更 → 主进程收帧，与增强A §A2.1 M4 定义（磁盘变更→收帧）一致。
 */
async function measureGentle(rec) {
  fs.mkdirSync(GENTLE_DIR, { recursive: true })
  const paths = []
  for (let i = 0; i < GENTLE_COUNT; i++) {
    const p = path.join(GENTLE_DIR, `g_${i}.txt`)
    fs.writeFileSync(p, `init ${i}`)
    paths.push(p)
  }
  // seed 指纹基线（E2.1 电平触发：未 seed 首事件仅建基线不出帧）
  const seedIds = paths.map((p) => send(rec, 'seed-fingerprint', { path: p }))
  await waitFor(
    () => seedIds.every((id) => rec.byType('ack').some((m) => m.payload.ackTo === id)),
    15000,
    'gentle seed-fingerprint acks'
  )
  gentlePending = new Map()
  const tStart = performance.now()
  let unmatched = 0
  for (let i = 0; i < GENTLE_COUNT; i++) {
    const key = norm(paths[i])
    const t0 = performance.now()
    await fs.promises.writeFile(paths[i], `payload ${i} ${Date.now()}`)
    gentlePending.set(key, t0)
    const deadline = Date.now() + 3000 // 单次等待上限（帧延迟绿档 300ms 的 10×，悬挂即未匹配）
    while (gentlePending.has(key) && Date.now() < deadline) await sleep(10)
    if (gentlePending.has(key)) {
      gentlePending.delete(key)
      unmatched++
    }
  }
  const writesMs = +(performance.now() - tStart).toFixed(1)
  gentlePending = null
  emit({ type: 'frame_summary', writes: GENTLE_COUNT, writesMs, matched: GENTLE_COUNT - unmatched, unmatched })
}

// ---------------------------------------------------------------------------
// M-e 10k 风暴（M5，synth 树）
// ---------------------------------------------------------------------------
async function measureStorm(rec, writer) {
  stormActive = true
  stormFrames = 0
  stormNoiseFrames = 0
  stormPaths = new Set()
  lastFramePerf = 0
  hLoop.reset()
  emit({ type: 'storm_phase', phase: 'inject_start', total: TOTAL, uniq: UNIQ, noiseWrites: NOISE })
  let injectMs = null
  const injected = new Promise((resolve) => {
    const onMsg = (m) => {
      if (m.type === 'injected') {
        injectMs = m.injectMs
        writer.child.off('message', onMsg)
        resolve()
      } else if (m.type === 'inject-error') {
        emit({ type: 'storm_phase', phase: 'inject_error', error: m.error })
        writer.child.off('message', onMsg)
        resolve()
      }
    }
    writer.child.on('message', onMsg)
  })
  // 风暴期 getAppMetrics 归因采样（M2 的关键形态：主进程增量≈0 / 子进程承载）
  const mTimer = setInterval(() => {
    const m = metricsSample()
    emit({
      type: 'storm_metrics',
      mainCpuPct: m.main ? m.main.cpuPct : null,
      utilCpuPct: +m.utilities.reduce((a, b) => a + (b.cpuPct || 0), 0).toFixed(3),
      mainRssMB: m.main ? m.main.rssMB : null,
      utilRssMB: m.utilities.reduce((a, b) => a + (b.rssMB || 0), 0)
    })
  }, 1000)
  writer.child.postMessage({ type: 'inject', dir: STORM_DIR, uniq: UNIQ, total: TOTAL, noiseDir: NOISE_DIR, noiseWrites: NOISE })
  await injected
  const injectEnd = performance.now()
  emit({ type: 'storm_phase', phase: 'inject_end', injectMs })
  const deadline = Date.now() + 180000
  for (;;) {
    await sleep(250)
    // 消化终点 = 帧流静默 2.5s（无帧时以注入终点为参照，避免空转到 180s 上限）
    const ref = lastFramePerf > 0 ? lastFramePerf : injectEnd
    if (performance.now() - ref > 2500) break
    if (Date.now() > deadline) break
  }
  clearInterval(mTimer)
  stormActive = false
  const rounds = Math.max(1, Math.round(TOTAL / UNIQ))
  const digestMs = lastFramePerf > 0 ? +(lastFramePerf - injectEnd).toFixed(1) : 0
  emit({
    type: 'storm_summary',
    writeCount: TOTAL,
    uniqFiles: UNIQ,
    roundsPerFile: rounds,
    injectMs,
    digestMs,
    framesJs: stormFrames,
    noiseFramesJs: stormNoiseFrames,
    // R1「无文件静默丢失」直接判据：出过帧的去重路径数 vs 注入 uniq 文件数
    distinctPathsWithFrames: stormPaths.size,
    // 首轮建基线 = 未 seed 设计语义（storm.6a1 同口径：(rounds-1)×uniq 真变化）
    expectedFrames: (rounds - 1) * UNIQ,
    digestIncomplete: !(lastFramePerf > 0),
    loopDuring: histoSnapshot()
  })
}

// ---------------------------------------------------------------------------
// M7 门控求值（cherry gateState 修复后语义的规范对照实现，与 concurrency.6a4 /
// gatingBridgeDead 同构；出处逐行见注释。桥 = 真 node:http server，非函数 mock）
// ---------------------------------------------------------------------------
const CHILD_COUNT = 52
const TERMINAL_STATUS = 'execution_succeeded'
const GATE_QUERY_TIMEOUT_MS = 1000 // cherry gateState.ts L48（1s < 2.05s 本机连接拒绝实测）

function buildRows(count) {
  return Array.from({ length: count }, (_, i) => ({
    id: `cherry-child-${i}`,
    agent_session_id: `kernel-child-${i}`,
    parent_session_id: 'cherry-main-0',
    accessible_paths: ['D:/work/project-a']
  }))
}
function httpQuery(port, kernelId) {
  return fetch(`http://127.0.0.1:${port}/status?id=${encodeURIComponent(kernelId)}`, {
    signal: AbortSignal.timeout(30000)
  })
    .then(async (r) => ({ ok: true, status: (await r.json()).status }))
    .catch(() => ({ ok: false }))
}
function queryChildWithTimeout(port, kernelId) {
  return Promise.race([
    httpQuery(port, kernelId).then((r) => (r.ok && r.status ? { outcome: 'ok', status: r.status } : { outcome: 'error' })),
    new Promise((res) => setTimeout(() => res({ outcome: 'timeout' }), GATE_QUERY_TIMEOUT_MS))
  ])
}
function createRepairedGateSource(rows, port, answerRef) {
  const terminalMemo = new Map() // cherry L363
  return async () => {
    const sessions = []
    const pending = []
    for (const row of rows) {
      const kid = row.agent_session_id
      if (!row.parent_session_id || !kid) continue
      if (terminalMemo.get(kid) === row.id) continue // cherry L387-390
      pending.push(
        queryChildWithTimeout(port, kid).then((o) => {
          if (o.outcome !== 'ok') throw new Error(`child-unreachable:${o.outcome}`)
          if (o.status === TERMINAL_STATUS) {
            terminalMemo.set(kid, row.id) // cherry L430
            return
          }
          for (const root of row.accessible_paths) sessions.push({ session_id: row.id, root, status: o.status })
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
function distOf(arr) {
  const s = [...arr].sort((a, b) => a - b)
  const pick = (q) => s[Math.max(0, Math.min(s.length - 1, Math.ceil(q * s.length) - 1))]
  const r2 = (n) => Math.round(n * 100) / 100
  return { n: s.length, p50: r2(pick(0.5)), p95: r2(pick(0.95)), p99: r2(pick(0.99)), max: r2(s[s.length - 1] ?? 0) }
}
async function runGateEvals(source, n, allowFailClosed = false) {
  const lat = []
  let failClosed = 0
  for (let i = 0; i < n; i++) {
    const t0 = performance.now()
    const snap = await source()
    lat.push(performance.now() - t0)
    if (!snap.available) failClosed++
  }
  return { lat, failClosed }
}
function startServer(delayMs, hanging) {
  return new Promise((resolve) => {
    let count = 0
    const server = http.createServer((req, res) => {
      count++
      if (hanging) return // 接受连接但永不响应（桥悬挂形态）
      setTimeout(() => {
        res.writeHead(200, { 'content-type': 'application/json' })
        res.end(JSON.stringify({ ok: true, status: 'running' }))
      }, delayMs)
    })
    server.listen(0, '127.0.0.1', () => resolve({ server, port: server.address().port, count: () => count }))
  })
}

/**
 * M7 门控臂。phase 非空时给 subcase 加前缀（用于「同一次运行内 early vs late」
 * 的上下文对照——人类裁决「先深挖为什么慢」所需；缺省不带前缀，官方证据格式不变）。
 * 返回四子臂的分布摘要（供 gate_compare 落盘）。
 */
async function measureGate(phase = '') {
  const sc = (n) => (phase ? `${phase}:${n}` : n)
  const rows = buildRows(CHILD_COUNT)
  const out = {}
  // ① 桥活（5ms/条 = G-3b 桥活格同参数）
  const live = await startServer(5, false)
  const answerRef = {}
  const srcLive = createRepairedGateSource(rows, live.port, answerRef)
  await runGateEvals(srcLive, 3) // 暖机（排除冷连接混杂因子）
  const quiet = await runGateEvals(srcLive, 15)
  out['bridge-live'] = { ...distOf(quiet.lat), failClosed: quiet.failClosed, requests: live.count() }
  emit({ type: 'gate', subcase: sc('bridge-live'), rows: CHILD_COUNT, ...out['bridge-live'] })

  // ② 桥悬挂（接受连接不响应 → 1s race 截断 → fail-closed ≤1.5s）
  const hang = await startServer(0, true)
  const srcHang = createRepairedGateSource(rows, hang.port, {})
  const hung = await runGateEvals(srcHang, 15, true)
  out['bridge-hanging'] = { ...distOf(hung.lat), failClosed: hung.failClosed }
  emit({ type: 'gate', subcase: sc('bridge-hanging'), rows: CHILD_COUNT, ...out['bridge-hanging'] })

  // ③ 终态备忘命中（prime 后零新增查询）
  const live2 = await startServer(5, false)
  let served = 'running'
  const server2 = live2.server
  server2.removeAllListeners('request')
  server2.on('request', (req, res) => {
    setTimeout(() => {
      res.writeHead(200, { 'content-type': 'application/json' })
      res.end(JSON.stringify({ ok: true, status: served }))
    }, 5)
  })
  const srcMemo = createRepairedGateSource(rows, live2.port, {})
  await runGateEvals(srcMemo, 3)
  served = TERMINAL_STATUS
  await runGateEvals(srcMemo, 1) // 备忘填充（52 真查询）
  const before = live2.count()
  const memo = await runGateEvals(srcMemo, 15)
  out['terminal-memo'] = { ...distOf(memo.lat), memoReqsDelta: live2.count() - before, failClosed: memo.failClosed }
  emit({ type: 'gate', subcase: sc('terminal-memo'), rows: CHILD_COUNT, ...out['terminal-memo'] })

  // ④ 桥死（连接拒绝形态 → 快速失败）
  const deadPort = 1 // 1 号端口必无监听（连接拒绝）
  const srcDead = createRepairedGateSource(rows, deadPort, {})
  const dead = await runGateEvals(srcDead, 15, true)
  out['bridge-dead'] = { ...distOf(dead.lat), failClosed: dead.failClosed }
  emit({ type: 'gate', subcase: sc('bridge-dead'), rows: CHILD_COUNT, ...out['bridge-dead'] })

  live.server.close()
  hang.server.close()
  live2.server.close()
  return out
}

// ---------------------------------------------------------------------------
// 主流程
// ---------------------------------------------------------------------------
async function run() {
  emit({
    type: 'env',
    probe: 'b6ProbeMain',
    label: LABEL,
    node: process.versions.node,
    electron: process.versions.electron,
    chrome: process.versions.chrome,
    platform: process.platform,
    arch: process.arch,
    cpus: os.cpus().length,
    cpuModel: os.cpus()[0] ? os.cpus()[0].model : 'n/a',
    totalmemMB: +(os.totalmem() / 1048576).toFixed(0),
    root: ROOT,
    steadySec: STEADY_SEC,
    protocolVersion: PROTOCOL_VERSION,
    note: 'B6 主进程侧探针；注入器独立进程；F7 生产形态（utilityProcess.fork dist 真身）'
  })

  const rec = forkHost()
  // config 心跳 500ms（M1 subActive 观测分辨率；probeMain 同款）
  await waitFor(() => rec.byType('engine-self-check').length > 0, 20000, 'engine-self-check')
  const cfgId = send(rec, 'config', { heartbeatIntervalMs: 500 })
  await waitFor(() => rec.byType('ack').some((m) => m.payload.ackTo === cfgId), 5000, 'config ack')

  await measureMount(rec)
  await settleAfterMount() // 安装期退潮（M2/M4/M5 的测量前置：先落定，再测量）

  // M7 深挖用（人类裁决「先深挖为什么慢」）：缺省关闭，官方 B6 证据格式不变。
  // 开启后在同一进程/同一运行的「挂载后即刻」也跑一次同一门控臂，
  // 与运行尾部的同一臂对照 → 判定 50-77ms 是否来自「运行上下文/进程状态」而非代码。
  const gateEarly = GATE_EARLY ? await measureGate('early') : null

  if (TREE === 'real') {
    await measureSteady(STEADY_SEC)
    await measureGentle(rec)
  } else {
    await measureGentle(rec)
    const writer = { child: utilityProcess.fork(WRITER_ENTRY, [], { stdio: 'pipe' }) }
    writer.child.on('spawn', () => emit({ type: 'writer_spawn', pid: writer.child.pid }))
    await waitFor(() => writer.child.pid > 0, 5000, 'storm writer spawn')
    await measureStorm(rec, writer)
    writer.child.postMessage({ type: 'shutdown' })
  }

  const gateLate = await measureGate()
  if (gateEarly) emit({ type: 'gate_compare', early: gateEarly, late: gateLate })

  emit({
    type: 'run_end',
    totalFrames: frameCounter,
    totalBatches: batchCounter,
    decodeFail,
    faults,
    hostExited: rec.exited,
    mainCpu: metricsSample()
  })
  const sd = send(rec, 'shutdown', { graceMs: 2000 })
  try {
    await waitFor(() => rec.byType('ack').some((m) => m.payload.ackTo === sd), 5000, 'shutdown ack')
    await waitFor(() => rec.exited !== null, 5000, 'host exit')
  } catch {
    rec.child.kill()
  }
  flush()
  fs.closeSync(fd)
  console.log(`[B6] DONE ${TREE} frames=${frameCounter} batches=${batchCounter} decodeFail=${decodeFail} faults=${JSON.stringify(faults)}`)
  app.exit(0)
}

process.on('uncaughtException', (e) => {
  try {
    emit({ type: 'run_abort', error: String(e && e.stack ? e.stack : e) })
    flush()
    fs.closeSync(fd)
  } catch {}
  app.exit(4)
})
process.on('unhandledRejection', (e) => {
  try {
    emit({ type: 'run_abort', error: String(e && e.stack ? e.stack : e) })
    flush()
    fs.closeSync(fd)
  } catch {}
  app.exit(5)
})

app.whenReady().then(() => {
  setTimeout(() => {
    emit({ type: 'run_abort', error: 'GLOBAL_TIMEOUT' })
    flush()
    app.exit(2)
  }, 900000)
  run().catch((e) => {
    emit({ type: 'run_abort', error: String(e && e.stack ? e.stack : e) })
    flush()
    fs.closeSync(fd)
    console.error('[B6] FATAL', e)
    app.exit(1)
  })
})

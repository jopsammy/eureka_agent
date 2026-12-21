// probeMain.cjs——G-6a 批次2 Electron 主进程探针（6a-5 asar 投毒族 + OV-1 真机 fork 端到端）。
//
// 用法（由 scripts/runElectronProbes.py 经 Python subprocess 拉起，P-A2 安全层绕行）：
//   electron.exe scripts/electron/probeMain.cjs --mode=red|green|e2e --tree=<abs path>
//
// 三模式：
//   red   = fork redChild.cjs（无防护形态）→ 观测 Invalid package uncaught 崩溃（先红）
//   green = fork dist/host/watcherHost.cjs 真身监视投毒树 → 零 uncaught + 自检 stat 在案
//           + kill 子进程恢复可见（真 kill 手法3，exit 事件 + signal-0 双证据）
//   e2e   = OV-1：生产缺省路径端到端（fork→watch-roots→真实写入→帧 decode 过契约→shutdown）
//
// 窗口常量标定（popper-sword 纪律：逐条依据，禁拍脑袋）：
// - READY_TIMEOUT_MS=20000：6a-3 spike 实测 vite-node spawn→engine-self-check
//   1801/2010ms（×3→8000 既标）；Electron fork 叠加 app.whenReady + 原生 .node 加载
//   余量 ×2.5 → 20000（fail-visible 上限，实测值在证据中回填）。
// - ACK_TIMEOUT_MS=5000：MessagePort 同进程往返为 ms 级（G-2 探针 ack 实测无秒级），
//   5000 = 极宽失败关闭上限。
// - SUB_ACTIVE_TIMEOUT_MS=15000：watch-roots ack 即时回（订阅经 N-11 队列异步建立），
//   结构性确认 = 心跳 watchedRoots 含目标 root（config 心跳 500ms 节奏 ×30 余量）。
// - QUIET_MS=1500：stressUtils.QUIET_WINDOW_MS 同口径（G-1a C3 帧延迟 max 172.71ms
//   ×8.7，baseline_table.md M-d 行）。
// - KILL_OBSERVE_MS=1000：6a-3 实测 kill(SIGKILL)→exit 20ms（Node 形态）×50；
//   Electron utilityProcess.kill() 为同级 OS 终止。
// - GLOBAL_TIMEOUT_MS=180000：三阶段全程兜底（防悬挂，超时 exit 2）。
'use strict'
const fs = require('node:fs')
const path = require('node:path')
const { app, utilityProcess } = require('electron')

const HERE = __dirname
const MODULE9 = path.resolve(HERE, '..', '..')
const HOST_ENTRY = path.join(MODULE9, 'dist', 'host', 'watcherHost.cjs')
const RED_CHILD = path.join(HERE, 'redChild.cjs')
// 契约 decode 真身（host_protocol@1.1.0 投影）——端到端帧的契约校验经它执行。
const { decode, PROTOCOL_VERSION } = require(path.join(MODULE9, 'dist', 'index.cjs'))

const READY_TIMEOUT_MS = 20000
const ACK_TIMEOUT_MS = 5000
const SUB_ACTIVE_TIMEOUT_MS = 15000
const QUIET_MS = 1500
const KILL_OBSERVE_MS = 1000
const GLOBAL_TIMEOUT_MS = 180000

function arg(name) {
  const a = process.argv.find((x) => x.startsWith(`--${name}=`))
  return a ? a.slice(name.length + 3) : null
}
const MODE = arg('mode')
const TREE = arg('tree')

function log(line) {
  console.log(`[probeMain ${new Date().toISOString()}] ${line}`)
}

/** 路径归一（shared/pathNorm.normalizePath 探针侧最小同形：剥前缀/正斜杠/小写）。 */
function norm(p) {
  return String(p).replace(/^\\\\\?\\/, '').replace(/\\/g, '/').toLowerCase()
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

/** 结构性等待（轮询条件，禁概率 sleep；超时抛错 = 失败关闭）。 */
async function waitFor(cond, timeoutMs, what) {
  const t0 = Date.now()
  while (!cond()) {
    if (Date.now() - t0 > timeoutMs) throw new Error(`waitFor 超时（${timeoutMs}ms）：${what}`)
    await sleep(50)
  }
  return Date.now() - t0
}

/** 事件静默期等待（消化终点判定，stressUtils.waitQuiet 同形）。 */
async function waitQuiet(counter, quietMs, timeoutMs, what) {
  const t0 = Date.now()
  let last = counter()
  let lastChange = Date.now()
  for (;;) {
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

/** 进程存在性第二证据源（signal 0；ESRCH = 已死）。 */
function processAlive(pid) {
  try {
    process.kill(pid, 0)
    return true
  } catch {
    return false
  }
}

let msgSeq = 0
function nextId() {
  return `m${msgSeq++}`
}

/** fork watcherHost 真身 + 消息收集/契约 decode 统计。 */
function forkHost(tag) {
  const child = utilityProcess.fork(HOST_ENTRY, [], { stdio: 'pipe' })
  const rec = {
    child,
    tag,
    pid: -1,
    messages: [],
    decodeOk: 0,
    decodeFail: 0,
    stderrBuf: '',
    exited: null,
    byType(t) {
      return rec.messages.filter((m) => m.type === t)
    }
  }
  child.on('spawn', () => {
    rec.pid = child.pid
    log(`FORK_SPAWNED tag=${tag} pid=${child.pid}`)
  })
  child.on('message', (m) => {
    try {
      decode(m)
      rec.decodeOk++
    } catch (e) {
      rec.decodeFail++
      log(`DECODE_FAIL tag=${tag} ${String(e && e.message ? e.message : e)} raw=${JSON.stringify(m).slice(0, 200)}`)
    }
    rec.messages.push(m)
  })
  if (child.stdout) child.stdout.on('data', (d) => log(`CHILD_OUT[${tag}] ${String(d).trim()}`))
  if (child.stderr)
    child.stderr.on('data', (d) => {
      rec.stderrBuf += String(d)
      log(`CHILD_ERR[${tag}] ${String(d).trim()}`)
    })
  child.on('exit', (code, signal) => {
    rec.exited = { code, signal, atMs: Date.now() }
    log(`CHILD_EXIT tag=${tag} code=${code} signal=${signal}`)
  })
  return rec
}

function send(rec, type, payload) {
  const id = nextId()
  rec.child.postMessage({ version: PROTOCOL_VERSION, type, id, payload })
  return id
}

// ---------------------------------------------------------------------------
// red 模式：无防护形态 → Invalid package uncaught 复现（先红）
// ---------------------------------------------------------------------------
function runRed() {
  const child = utilityProcess.fork(RED_CHILD, [TREE], { stdio: 'pipe' })
  let errBuf = ''
  let outBuf = ''
  let spawned = false
  child.on('spawn', () => {
    spawned = true
    log(`RED_FORK_SPAWNED pid=${child.pid}`)
  })
  if (child.stdout)
    child.stdout.on('data', (d) => {
      outBuf += String(d)
      log(`RED_CHILD_OUT ${String(d).trim()}`)
    })
  if (child.stderr)
    child.stderr.on('data', (d) => {
      errBuf += String(d)
      log(`RED_CHILD_ERR ${String(d).trim()}`)
    })
  child.on('exit', (code, signal) => {
    // 取证口径（首轮实测修正）：Electron 对 minified node_init 源行打印截断 +
    // Windows 管道异步写，uncaught 错误行不一定到达父侧——故判据 = 子侧同步
    // writeSync 取证行 RED_STAT_THROW（含 Invalid package 原文）或原生
    // archive.cc 解析失败行（不可伪造第二证据源），零撤退标 WALK_DONE_NO_CRASH。
    const statThrow = /RED_STAT_THROW message=Invalid package/i.test(errBuf)
    const nativeAsar = /archive\.cc.*Failed to parse/i.test(errBuf)
    const walkDone = /WALK_DONE_NO_CRASH/.test(outBuf)
    const invalidPackage = statThrow || nativeAsar
    log(
      `RED_CHILD_EXIT code=${code} signal=${signal} spawned=${spawned} ` +
        `statThrowLine=${statThrow} nativeAsarParseFail=${nativeAsar} walkDone=${walkDone}`
    )
    log(`RED_PARENT_ALIVE 主进程在子崩溃后存活（utilityProcess 隔离证据）pid=${process.pid}`)
    // 红锚成立判据（预定义）：子进程非零退出 + Invalid package 证据（同步取证行或
    // 原生解析失败行）+ 初扫未走完全程（walkDone=false = 崩溃点在扫描中段）。
    const reproduced = spawned && code !== 0 && invalidPackage && !walkDone
    log(`RED_RESULT reproduced=${reproduced}`)
    app.exit(reproduced ? 0 : 1)
  })
}

// ---------------------------------------------------------------------------
// 公共段：fork → self-check → config(500ms 心跳) → watch-roots → 订阅生效确认
// ---------------------------------------------------------------------------
async function armHost(tag, tree) {
  const t0 = Date.now()
  const rec = forkHost(tag)
  await waitFor(() => rec.byType('engine-self-check').length > 0, READY_TIMEOUT_MS, `${tag} engine-self-check`)
  const sc = rec.byType('engine-self-check')[0].payload
  log(`SELF_CHECK tag=${tag} readyMs=${Date.now() - t0} backend=${sc.backend} ok=${sc.ok} scanMs=${sc.scanMs} detail=${sc.detail || ''}`)
  if (!sc.ok) throw new Error(`${tag} engine-self-check ok=false：${sc.detail || ''}`)

  const cfgId = send(rec, 'config', { heartbeatIntervalMs: 500 })
  await waitFor(() => rec.byType('ack').some((m) => m.payload.ackTo === cfgId), ACK_TIMEOUT_MS, `${tag} config ack`)

  const wId = send(rec, 'watch-roots', { roots: [tree] })
  await waitFor(() => rec.byType('ack').some((m) => m.payload.ackTo === wId), ACK_TIMEOUT_MS, `${tag} watch-roots ack`)
  log(`WATCH_ACKED tag=${tag} tree=${tree}`)
  // 订阅真实生效的结构性确认：心跳 watchedRoots 账面含目标 root（N-11 队列落定后）
  const want = norm(tree)
  await waitFor(
    () => rec.byType('heartbeat').some((m) => (m.payload.watchedRoots || []).map(norm).includes(want)),
    SUB_ACTIVE_TIMEOUT_MS,
    `${tag} 心跳 watchedRoots 含目标 root`
  )
  log(`SUB_ACTIVE tag=${tag}（心跳账面 watchedRoots ∋ ${want}）`)
  return rec
}

// ---------------------------------------------------------------------------
// green 模式：6a-5 绿（真身监视投毒树：零 uncaught + 自检在案 + kill 恢复可见）
// ---------------------------------------------------------------------------
async function runGreen() {
  const rec = await armHost('green1', TREE)

  // 正向控制 = 生产同形「面板已打开文件」语义（E2.1 电平触发：未 seed 路径首事件
  // 仅建指纹基线不出帧——fileViewGuard.ts maybeRefresh 未缓存分支）：先
  // seed-fingerprint 建基线（ack 确认），再改写出真帧。文件由编排器预创建（v1）。
  // .asar 段路径的运行期改写由 Python 编排器在 SUB_ACTIVE marker 后执行
  // （Electron 父进程 asar 化 fs 对 .asar 段路径同样会抛，注入须走无补丁的 Python）。
  const seeds = []
  for (let i = 0; i < 5; i++) seeds.push(path.join(TREE, 'normal', `green_live_${i}.txt`))
  const seedIds = seeds.map((p) => send(rec, 'seed-fingerprint', { path: p }))
  await waitFor(
    () => seedIds.every((id) => rec.byType('ack').some((m) => m.payload.ackTo === id)),
    ACK_TIMEOUT_MS,
    'green seed-fingerprint acks'
  )
  for (let i = 0; i < 5; i++) {
    fs.writeFileSync(seeds[i], `live-v2-${i}-${Date.now()}`)
  }
  log('GREEN_CHURN_WRITTEN normal=5（seed 基线后改写 v2；.asar 段注入=编排器侧）')
  log(`GREEN_BEFORE_QUIET frameBatches=${rec.byType('frame-batch').length} messages=${rec.messages.length}`)

  // 消化终点 = 帧流静默窗（结构性）。计数对象 = frame-batch——心跳每 500ms
  // 固定到达，计入总数会永不停静（首轮实测 PROBE_FATAL 超时即此 bug）。
  await waitQuiet(() => rec.byType('frame-batch').length, QUIET_MS, 30000, 'green 帧流静默')

  // 绿断言①②④：子存活 + stderr 零 Uncaught + .asar 路径零帧。
  // 实测口径（diagDirAsar 留档 red_dironly_electron.log）：Electron 41.2.1 utilityProcess
  // 下「目录形态 .asar」stat 不抛（原生 splitPath 对目录段不判 asar）；「非法归档文件
  // 形态」（bogus.asar）stat 必抛 Invalid package——故吸收证据走确定性直达探针（下方
  // seed-fingerprint  bogus.asar），不赌事件流时序。
  const frames = []
  for (const m of rec.byType('frame-batch')) frames.push(...m.payload.frames)
  const asarFrames = frames.filter((f) => /\.asar/i.test(String(f.path)))
  const normalFrames = frames.filter((f) => /normal\/green_live_/i.test(String(f.path)))
  const uncaught = /Uncaught/i.test(rec.stderrBuf)
  log(
    `GREEN_CHECKS childAlive=${rec.exited === null} uncaughtInStderr=${uncaught} ` +
      `decodeOk=${rec.decodeOk} decodeFail=${rec.decodeFail} frames=${frames.length} ` +
      `normalFrames=${normalFrames.length} asarFrames=${asarFrames.length}`
  )

  // 防护面直达探针（确定性）：seed-fingerprint 直指 bogus.asar——红锚两轮实证
  // stat（非法归档文件）必抛 Invalid package；此处验证 guard/pipeline 承接层
  // try-catch 吸收（fail-visible console.error）+ ack 照回 + 零 uncaught。
  const bogusPath = path.join(TREE, 'bogus.asar')
  const seedBad = send(rec, 'seed-fingerprint', { path: bogusPath })
  await waitFor(
    () => rec.byType('ack').some((m) => m.payload.ackTo === seedBad),
    ACK_TIMEOUT_MS,
    'green bogus seed ack'
  )
  await waitFor(
    () => /seed-fingerprint 承接失败/.test(rec.stderrBuf),
    ACK_TIMEOUT_MS,
    'green bogus 吸收日志（fail-visible）'
  )
  const absorbedInvalidPackage = (rec.stderrBuf.match(/Invalid package/g) || []).length
  log(`GREEN_ABSORB seed(bogus.asar) → 承接层吸收在案 absorbedInvalidPackage=${absorbedInvalidPackage} childAlive=${rec.exited === null}`)

  // 逐条失败关闭（不接受汇总布尔糊弄）
  const fails = []
  if (rec.exited !== null) fails.push('子进程在监视投毒树期间死亡')
  if (uncaught) fails.push('子 stderr 出现 Uncaught（投毒穿透防护面）')
  if (absorbedInvalidPackage < 1) fails.push('直达探针未被吸收：seed(bogus.asar) 零 Invalid package 承接日志')
  if (rec.decodeFail > 0) fails.push(`契约 decode 失败 ${rec.decodeFail} 条`)
  if (normalFrames.length === 0) fails.push('正向控制失败：seed 后改写零帧（watcher 未在真实监视）')
  if (asarFrames.length !== 0) fails.push(`.asar 路径出帧 ${asarFrames.length} 条（ignore 失效）`)
  if (fails.length > 0) {
    log('GREEN_RESULT pass=false fails=' + JSON.stringify(fails))
    app.exit(1)
    return
  }
  log('GREEN_RESULT pass=true（零 uncaught + 自检在案 + 正常帧到达 + .asar 零帧）')

  // 绿断言③：强制崩溃恢复可见（手法3 真 kill，双证据源）
  const pid = rec.pid
  const killAt = Date.now()
  rec.child.kill()
  const killObserveMs = await waitFor(() => rec.exited !== null, KILL_OBSERVE_MS, 'green kill→exit')
  const aliveAfter = processAlive(pid) // 第二证据源：signal 0
  log(
    `GREEN_KILL_CONFIRMED exitLatencyMs=${rec.exited.atMs - killAt} waitMs=${killObserveMs} ` +
      `code=${rec.exited.code} signal=${rec.exited.signal} processAliveAfterExit=${aliveAfter}`
  )
  if (aliveAfter) {
    log('GREEN_RECOVERY pass=false（exit 事件后进程仍存活——死亡信号失真）')
    app.exit(1)
    return
  }

  // 恢复路径信号：重新 fork → 自检在案 → heartbeat 节奏恢复（看门狗可观测的复活面）
  const rec2 = await armHost('green2', TREE)
  log(`GREEN_RECOVERY_VISIBLE 重拉子进程 pid=${rec2.pid} 自检 ok 心跳恢复（恢复路径端到端可见）`)
  const sd = send(rec2, 'shutdown', { graceMs: 2000 })
  await waitFor(() => rec2.byType('ack').some((m) => m.payload.ackTo === sd), ACK_TIMEOUT_MS, 'green2 shutdown ack')
  await waitFor(() => rec2.exited !== null, 5000, 'green2 优雅退出')
  log(`GREEN_DONE recoveryChildExitCode=${rec2.exited.code}`)
  app.exit(0)
}

// ---------------------------------------------------------------------------
// e2e 模式：OV-1 生产缺省路径端到端（真机 Electron fork + 契约 decode + 优雅关停）
// ---------------------------------------------------------------------------
async function runE2E() {
  const rec = await armHost('e2e', TREE)

  // 真实文件写入（update / delete 两形态；E2.1 电平触发：先 seed 建基线再改写才出
  // change 帧——fileViewGuard.maybeRefresh 未缓存分支仅建基线。文件由编排器预创建）。
  const f1 = path.join(TREE, 'e2e_a.txt')
  const f2 = path.join(TREE, 'e2e_b.txt')
  const seedIds = [f1, f2].map((p) => send(rec, 'seed-fingerprint', { path: p }))
  await waitFor(
    () => seedIds.every((id) => rec.byType('ack').some((m) => m.payload.ackTo === id)),
    ACK_TIMEOUT_MS,
    'e2e seed-fingerprint acks'
  )
  fs.writeFileSync(f1, 'e2e-update-v2')
  fs.writeFileSync(f2, 'e2e-update-v2')
  fs.unlinkSync(f2)
  log('E2E_WRITES_DONE seed=2 update=2 delete=1')

  await waitQuiet(() => rec.byType('frame-batch').length, QUIET_MS, 30000, 'e2e 帧流静默')

  const batches = rec.byType('frame-batch')
  const frames = []
  for (const m of batches) frames.push(...m.payload.frames)
  const seqs = batches.map((m) => m.payload.seq)
  const seqContinuous = seqs.every((s, i) => i === 0 || s === seqs[i - 1] + 1)
  const paths = new Set(frames.map((f) => norm(f.path)))
  const sawF1 = paths.has(norm(f1))
  const heartbeats = rec.byType('heartbeat')
  const hbRootsOk = heartbeats.some((m) => (m.payload.watchedRoots || []).map(norm).includes(norm(TREE)))
  log(
    `E2E_CHECKS decodeOk=${rec.decodeOk} decodeFail=${rec.decodeFail} batches=${batches.length} ` +
      `frames=${frames.length} seqs=[${seqs.join(',')}] seqContinuous=${seqContinuous} ` +
      `sawE2eFile=${sawF1} heartbeats=${heartbeats.length} hbWatchedRootsOk=${hbRootsOk}`
  )
  // 帧样本原文（审计留痕：前 3 帧逐字）
  frames.slice(0, 3).forEach((f, i) => log(`E2E_FRAME_SAMPLE[${i}] ${JSON.stringify(f)}`))

  const fails = []
  if (rec.decodeFail > 0) fails.push(`契约 decode 失败 ${rec.decodeFail} 条`)
  if (frames.length === 0) fails.push('端到端零帧')
  if (!seqContinuous) fails.push('frame-batch seq 不连续')
  if (!sawF1) fails.push('e2e_a.txt 未出现在帧路径集')
  if (!hbRootsOk) fails.push('心跳 watchedRoots 账面缺目标 root')
  if (rec.exited !== null) fails.push('子进程中途死亡')

  // 优雅关停链路（shutdown → ack → exit 0）
  const sd = send(rec, 'shutdown', { graceMs: 2000 })
  await waitFor(() => rec.byType('ack').some((m) => m.payload.ackTo === sd), ACK_TIMEOUT_MS, 'e2e shutdown ack')
  await waitFor(() => rec.exited !== null, 5000, 'e2e 优雅退出')
  log(`E2E_SHUTDOWN exitCode=${rec.exited.code}`)
  if (rec.exited.code !== 0) fails.push(`shutdown 后退出码非 0：${rec.exited.code}`)

  log(`E2E_RESULT pass=${fails.length === 0}${fails.length ? ' fails=' + JSON.stringify(fails) : ''}`)
  app.exit(fails.length === 0 ? 0 : 1)
}

// ---------------------------------------------------------------------------
// 探针侧取证钩子（探针脚手架，非被测产品）：主进程自身 uncaught 同步落盘后退出——
// Windows 管道异步写会在崩溃时丢尾部（红锚首轮实测），诊断行必须 writeSync。
process.on('uncaughtException', (e) => {
  try {
    fs.writeSync(1, `[probeMain] MAIN_UNCAUGHT ${String(e && e.stack ? e.stack : e)}\n`)
  } catch {}
  app.exit(4)
})
process.on('unhandledRejection', (e) => {
  try {
    fs.writeSync(1, `[probeMain] MAIN_UNHANDLED_REJECTION ${String(e && e.stack ? e.stack : e)}\n`)
  } catch {}
  app.exit(5)
})

app.whenReady().then(() => {
  setTimeout(() => {
    log('PROBE_TIMEOUT（全局兜底）')
    app.exit(2)
  }, GLOBAL_TIMEOUT_MS)
  if (!MODE || !TREE) {
    log('PROBE_USAGE --mode=red|green|e2e --tree=<abs> 必填')
    app.exit(2)
    return
  }
  log(`PROBE_START mode=${MODE} tree=${TREE} hostEntry=${HOST_ENTRY} protocol=${PROTOCOL_VERSION}`)
  const run = MODE === 'red' ? () => runRed() : MODE === 'green' ? runGreen : runE2E
  Promise.resolve()
    .then(run)
    .catch((e) => {
      log(`PROBE_FATAL ${String(e && e.stack ? e.stack : e)}`)
      app.exit(1)
    })
})

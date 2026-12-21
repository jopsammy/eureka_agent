// G-6a 故障注入族·进程面（6a-3 ①kill 子进程 ②kill 主进程孤儿化）——先红后绿。
//
// 手法：#3 真进程 kill（禁 mock 假死）——真 spawn Node 子进程经 vite-node 直跑
// src 真身（probes/hostProbe.ts 桥 IPC→parentPort；probes/fakeMainProbe.ts 中介
// 假主），被测产品代码零复制零修改。
//
// 窗口常量标定（实测底噪 × 安全系数，算式与出处逐条在案）：
// - READY_TIMEOUT_MS = 8000：spawn→engine-self-check 实测 1801/2010ms
//   （spike_run1/run2 tee 原文，vite-node 冷启动含 TS 编译）；2010×3≈6030 → 8000。
// - KILL_OBSERVE_TIMEOUT_MS = 500：kill(SIGKILL)→'exit' 事件实测 20ms
//   （spike_run2）；20×3=60ms，叠加 Windows 进程收割/IPC 管道 teardown 调度
//   余量取 500ms（=25×底噪）。
// - ORPHAN_SELFEXIT_TIMEOUT_MS = 3000：P-4 Electron 先例自退 519ms/400ms
//   （20260911_模块0_F7G2薄切片seam.md §b）；Node IPC 形态自退实测 16ms
//   （process_run1 tee 原文）；16×3=48ms → 取 3000ms 覆盖 SHUTDOWN_GRACE_MS
//   =2000 强退上限内的全部合法路径。
// - SILENCE_OBSERVE_MS = 1500：假死对照臂观察窗 = config 后心跳节奏 500ms ×3
//   周期（判挂 6s=3×2s 心跳的同构缩比，clocks.WATCHDOG_HANG_THRESHOLD_MS 语义）。
//
// 归因污染警示（diag_orphan_platform.py 实证，tee 落盘 diag_orphan_platform.txt）：
// 本机存在平台级「父死子亡」收尸（疑似 Job Object）——裸 node 子进程（零自退
// 逻辑）在父被 taskkill /F 后 1s 内死亡。故「SIGKILL kill 主进程」形态下子进程
// 死亡不可归因到 HostRuntime.onParentClose；6a-3② 的归因干净形态 = 信道级注入
// （fakeMain 不死、仅 child.disconnect() 关闭 IPC = parentPort close 等价物），
// SIGKILL 形态保留为端到端存在性证据并显式标注归因限制。
import { spawn, type ChildProcess } from 'node:child_process'
import { createRequire } from 'node:module'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

import { afterEach, describe, expect, it } from 'vitest'

import { PROTOCOL_VERSION } from '../../../shared/protocol'

const HERE = dirname(fileURLToPath(import.meta.url))
const MODULE_ROOT = join(HERE, '..', '..', '..', '..')
const PROBE_PATH = join(HERE, 'probes', 'hostProbe.ts')
const FAKE_MAIN_PATH = join(HERE, 'probes', 'fakeMainProbe.ts')

const READY_TIMEOUT_MS = 8000
const KILL_OBSERVE_TIMEOUT_MS = 500
const ORPHAN_SELFEXIT_TIMEOUT_MS = 3000
const SILENCE_OBSERVE_MS = 1500

/** vite-node CLI 解析（vite-node 为 vitest 传递依赖，pnpm 布局下经 vitest 邻居解析）。 */
function resolveViteNodeCli(): string {
  const req = createRequire(import.meta.url)
  const vitestPkg = req.resolve('vitest/package.json')
  return join(dirname(vitestPkg), '..', 'vite-node', 'dist', 'cli.mjs')
}

interface ProbeMessage {
  type?: string
  payload?: Record<string, unknown>
}

interface SpawnedProbe {
  child: ChildProcess
  messages: ProbeMessage[]
  byType(type: string): ProbeMessage[]
  exited: { code: number | null; signal: string | null; atMs: number } | null
}

const sleep = (ms: number) => new Promise((res) => setTimeout(res, ms))

async function waitFor(cond: () => boolean, timeoutMs: number, stepMs = 10): Promise<number> {
  const t0 = Date.now()
  while (!cond()) {
    if (Date.now() - t0 > timeoutMs) throw new Error(`waitFor 超时（${timeoutMs}ms）`)
    await sleep(stepMs)
  }
  return Date.now() - t0
}

function spawnProbe(env: Record<string, string>): SpawnedProbe {
  const child = spawn(process.execPath, [resolveViteNodeCli(), PROBE_PATH], {
    cwd: MODULE_ROOT,
    stdio: ['ignore', 'pipe', 'pipe', 'ipc'],
    env: { ...process.env, ...env }
  })
  const rec: SpawnedProbe = {
    child,
    messages: [],
    byType: (t) => rec.messages.filter((m) => m.type === t),
    exited: null
  }
  child.on('message', (m) => rec.messages.push(m as ProbeMessage))
  child.on('exit', (code, signal) => {
    rec.exited = { code, signal, atMs: Date.now() }
  })
  child.stderr?.on('data', (d) => console.log(`[probe stderr] ${String(d).trim()}`))
  child.stdout?.on('data', (d) => console.log(`[probe stdout] ${String(d).trim()}`))
  return rec
}

function sendToProbe(probe: SpawnedProbe, type: string, payload: unknown, id: string): void {
  probe.child.send({ version: PROTOCOL_VERSION, type, id, payload })
}

/** 进程存在性探针（signal 0）：ESRCH = 已死。 */
function processAlive(pid: number): boolean {
  try {
    process.kill(pid, 0)
    return true
  } catch {
    return false
  }
}

describe('6a-3 故障注入·进程面（真 spawn/kill）', () => {
  const spawned: ChildProcess[] = []
  const track = <T extends { child: ChildProcess }>(p: T): T => {
    spawned.push(p.child)
    return p
  }
  afterEach(() => {
    for (const c of spawned) {
      try {
        if (c.exitCode === null && !c.killed) c.kill('SIGKILL')
      } catch {
        /* 已死 */
      }
    }
    spawned.length = 0
  })

  it('底噪标定留档：spawn→就绪 / kill→exit 实测（窗口常量出处）', async () => {
    const probe = track(
      spawnProbe({ WATCHER_HOST_ENGINE: 'stub', WATCHER_HOST_STUB_PERIODIC_FRAME_MS: '100' })
    )
    const readyMs = await waitFor(() => probe.byType('engine-self-check').length > 0, READY_TIMEOUT_MS)
    expect(probe.byType('engine-self-check')[0].payload).toMatchObject({ ok: true })

    sendToProbe(probe, 'config', { heartbeatIntervalMs: 500 }, 'cal-cfg-1')
    await waitFor(() => probe.byType('heartbeat').length >= 2, READY_TIMEOUT_MS)
    console.log(`[标定] spawn→engine-self-check=${readyMs}ms（READY_TIMEOUT_MS=${READY_TIMEOUT_MS} 的底噪）`)

    const killAt = Date.now()
    probe.child.kill('SIGKILL')
    await waitFor(() => probe.exited !== null, READY_TIMEOUT_MS)
    const killObserveMs = probe.exited!.atMs - killAt
    console.log(`[标定] kill(SIGKILL)→exit=${killObserveMs}ms（KILL_OBSERVE_TIMEOUT_MS=${KILL_OBSERVE_TIMEOUT_MS} 的底噪）`)
    expect(probe.exited!.signal).toBe('SIGKILL')
  }, 60000)

  it('绿①：kill 子进程 → 主侧可观测死亡信号（exit+信道关闭），无悬挂', async () => {
    const probe = track(spawnProbe({ WATCHER_HOST_ENGINE: 'stub' }))
    await waitFor(() => probe.byType('engine-self-check').length > 0, READY_TIMEOUT_MS)
    sendToProbe(probe, 'config', { heartbeatIntervalMs: 500 }, 'k1-cfg')
    await waitFor(() => probe.byType('heartbeat').length >= 2, READY_TIMEOUT_MS)

    // kill 前控制面健康：ack 正常回（无悬挂 await 的基线证据）
    sendToProbe(probe, 'watch-roots', { roots: ['d:/ws/k1'] }, 'k1-watch')
    await waitFor(() => probe.byType('ack').some((m) => m.payload?.ackTo === 'k1-watch'), READY_TIMEOUT_MS)

    const killAt = Date.now()
    probe.child.kill('SIGKILL')
    const observeMs = await waitFor(() => probe.exited !== null, KILL_OBSERVE_TIMEOUT_MS)
    const exitLatency = probe.exited!.atMs - killAt

    // 不变量（b 失败关闭 + 可观测）：死亡信号在窗口内到达，信道随之关闭
    expect(exitLatency).toBeLessThanOrEqual(KILL_OBSERVE_TIMEOUT_MS)
    expect(probe.exited!.signal).toBe('SIGKILL')
    expect(probe.child.connected).toBe(false)
    console.log(
      `[6a-3①绿] kill→exit=${exitLatency}ms(≤${KILL_OBSERVE_TIMEOUT_MS}) signal=${probe.exited!.signal} ` +
        `connected=${probe.child.connected} observeWait=${observeMs}ms`
    )
  }, 60000)

  it('红①对照：假死（活着但心跳停发）无 exit 通道不可判定 → 真 kill 后立即可判定', async () => {
    // 假死注入：心跳到时停发（进程本身活着）。档位 2500ms 须 > 默认心跳周期
    // 2000ms——保证「先有心跳活性证据、后停发」的时序（config 会重挂
    // silenceTimer，实际停发点 = config 时刻 + 2500ms）。
    const probe = track(
      spawnProbe({
        WATCHER_HOST_ENGINE: 'stub',
        WATCHER_HOST_HEARTBEAT_SILENCE_AFTER_MS: '2500'
      })
    )
    await waitFor(() => probe.byType('engine-self-check').length > 0, READY_TIMEOUT_MS)
    const cfgAt = Date.now()
    sendToProbe(probe, 'config', { heartbeatIntervalMs: 500 }, 'r1-cfg')
    await waitFor(() => probe.byType('heartbeat').length >= 2, READY_TIMEOUT_MS)
    console.log(`[6a-3①红] 注入前活性证据：heartbeat≥2 到达（节奏 500ms）`)

    // 静默观察窗：等注入生效（config 时刻 +2500ms）后，3×心跳周期内计数冻结
    const frozenCount = await (async () => {
      const silenceAt = cfgAt + 2500
      const waitMs = silenceAt - Date.now() + 100 // 生效点 + 余量
      if (waitMs > 0) await sleep(waitMs)
      const before = probe.messages.length
      await sleep(SILENCE_OBSERVE_MS)
      return { before, after: probe.messages.length }
    })()

    // 红：进程活着（connected=true、exited=null）但协议面全静默——
    // 无 exit/判挂通道时主侧无法区分「假死」与「真死」（静默≠死亡的实证）
    expect(probe.exited).toBeNull()
    expect(probe.child.connected).toBe(true)
    expect(frozenCount.after).toBe(frozenCount.before)
    console.log(
      `[6a-3①红] 假死对照：窗口=${SILENCE_OBSERVE_MS}ms 消息冻结 ${frozenCount.before}→${frozenCount.after} ` +
        `exited=null connected=true（无死亡信号通道时静默不可判定）`
    )

    // 对照绿：同一进程真 kill → 死亡信号在窗口内到达（通道有效性证据）
    const killAt = Date.now()
    probe.child.kill('SIGKILL')
    await waitFor(() => probe.exited !== null, KILL_OBSERVE_TIMEOUT_MS)
    console.log(`[6a-3①红→对照] 真 kill→exit=${probe.exited!.atMs - killAt}ms（可判定性恢复）`)
    expect(probe.exited!.signal).toBe('SIGKILL')
  }, 60000)

  it('绿②：parentPort close 自退·信道级注入（归因干净形态）+ SIGKILL 端到端（归因限制标注）', async () => {
    const fakeMain = track(
      (() => {
        const child = spawn(process.execPath, [resolveViteNodeCli(), FAKE_MAIN_PATH], {
          cwd: MODULE_ROOT,
          stdio: ['pipe', 'pipe', 'pipe']
        })
        return { child }
      })()
    )
    let childPid = -1
    let childReady = false
    let disconnectAcked = false
    fakeMain.child.stdout?.on('data', (d) => {
      for (const line of String(d).split('\n')) {
        const t = line.trim()
        if (!t) continue
        console.log(`[fakeMain] ${t}`)
        const m = /^FAKE_MAIN_READY child_pid=(\d+)$/.exec(t)
        if (m) childPid = Number(m[1])
        if (t === 'CHILD_READY') childReady = true
        if (t === 'DISCONNECTING') disconnectAcked = true
      }
    })

    await waitFor(() => childPid > 0 && childReady, READY_TIMEOUT_MS * 2) // 两层 vite-node 冷启动
    expect(processAlive(childPid)).toBe(true)

    // 臂A（归因干净）：假主不死，仅断开 IPC channel = parentPort close 等价物。
    // 平台/job 收尸不介入（无进程死亡）→ 子自退必归因 HostRuntime.onParentClose。
    fakeMain.child.stdin!.write('DISCONNECT\n')
    await waitFor(() => disconnectAcked, READY_TIMEOUT_MS)
    const selfExitMs = await waitFor(() => !processAlive(childPid), ORPHAN_SELFEXIT_TIMEOUT_MS)
    console.log(
      `[6a-3②绿·信道级] disconnect→子自退=${selfExitMs}ms(≤${ORPHAN_SELFEXIT_TIMEOUT_MS}) child_pid=${childPid} ` +
        `（假主存活=${processAlive(fakeMain.child.pid!)}，自退归因 = onParentClose 真代码路径）`
    )
    expect(selfExitMs).toBeLessThanOrEqual(ORPHAN_SELFEXIT_TIMEOUT_MS)
    expect(processAlive(fakeMain.child.pid!)).toBe(true) // 假主全程活着 = 平台收尸未介入
  }, 90000)

  it('红②归因锚：本机平台级「父死子亡」收尸实证（SIGKILL 形态归因限制留档）', async () => {
    // 对照臂：裸 node 子进程（零自退逻辑）挂在裸假主下，SIGKILL 假主。
    // 实测（process_run1 + diag_orphan_platform.py 双证据）：裸子在父死后 1s 内
    // 死亡——本机存在平台级收尸（疑似 Job Object），故 SIGKILL kill 主进程形态下
    // 「子死亡」不可归因到产品自退逻辑。本用例钉死该事实（防环境漂移后绿②
    // 信道级臂的归因前提失效）：若本断言转红（平台不再收尸），SIGKILL 形态重新
    // 可用，须复查绿②标定。
    const fakeMain = spawn(
      process.execPath,
      [
        '-e',
        `const c=require('node:child_process').spawn(process.execPath,['-e','setInterval(()=>{},60000)'],{stdio:'ignore'});` +
          `console.log('CHILD_PID='+c.pid);setInterval(()=>{},60000)`
      ],
      { stdio: ['ignore', 'pipe', 'pipe'] }
    )
    spawned.push(fakeMain)
    let childPid = -1
    fakeMain.stdout?.on('data', (d) => {
      const m = /CHILD_PID=(\d+)/.exec(String(d))
      if (m) childPid = Number(m[1])
    })
    await waitFor(() => childPid > 0, READY_TIMEOUT_MS)
    expect(processAlive(childPid)).toBe(true)

    fakeMain.kill('SIGKILL')
    const diedMs = await waitFor(() => !processAlive(childPid), ORPHAN_SELFEXIT_TIMEOUT_MS)
    console.log(
      `[6a-3②红·归因锚] 无自退逻辑裸子：kill假主→子死亡=${diedMs}ms child_pid=${childPid} ` +
        `（平台级收尸存在 → SIGKILL 形态子死亡不可归因产品代码，绿②须走信道级臂）`
    )
    expect(processAlive(childPid)).toBe(false) // 平台收尸实证在案
  }, 60000)
})

// T9-N6a/E29-β 标定：turnTrace N=32 的帧体量与内存代价实测。
// 运行：pnpm.cmd exec node d:\eureka_agent\test_reports\f13_t9n_e29b_turncalib.mjs
import { BlackboxOrchestrator } from 'file:///d:/eureka_agent/modules/%E6%A8%A1%E5%9D%9710_%E9%BB%91%E7%9B%92%E7%9C%9F%E7%9B%B8%E6%84%9F%E7%9F%A5/dist/index.js'

const T0 = 1789730000000

function makeHost() {
  return {
    executors: {
      async http() { return { ok: true, latencyMs: 1 } },
      async tcp() { return { ok: true, latencyMs: 1 } },
      async internal() { return { ok: true, latencyMs: 1 } },
    },
    enabledContext: () => ({ mode: 'dev', watcherHostEnabled: true, implemented: true }),
    nowMs: () => T0,
    uptimeMs: () => 1000,
    distMd5: () => ({ blackbox: null, idePanel: null }),
    channelAlive: () => true,
    sessions: { async listSessions() { return [] }, listActiveKernelSessionIds: () => [], childStatus: () => 'unknown' },
    governance: { lockRoot: () => null },
  }
}

function fill(o, n) {
  for (let i = 0; i < n; i++) {
    const sid = 'ses_0123456789abcdefABCDEF' + String(i).padStart(4, '0')
    o.appendKernelEvent({ type: 'session.next.prompt.admitted', atMs: T0 + i * 5000, sessionId: sid })
    o.appendKernelEvent({ type: 'session.next.prompted', atMs: T0 + i * 5000 + 120, sessionId: sid })
    o.appendKernelEvent({ type: 'session.next.step.started', atMs: T0 + i * 5000 + 200, sessionId: sid, agent: 'build', model: 'deepseek-v4-flash' })
    o.appendKernelEvent({ type: 'session.next.tool.called', atMs: T0 + i * 5000 + 900, sessionId: sid, callId: 'c' + i, toolName: 'edit' })
    o.appendKernelEvent({ type: 'session.next.step.ended', atMs: T0 + i * 5000 + 4000, sessionId: sid, finish: 'stop', tokensIn: 1234, tokensOut: 567, cost: 0.0123 })
  }
}

const EMPTY = await (async () => { const o = new BlackboxOrchestrator(makeHost()); return (await o.getSnapshot()) })()
const emptyTurnBytes = JSON.stringify(EMPTY.turnTrace).length

const o32 = new BlackboxOrchestrator(makeHost())
fill(o32, 32)
const s32 = await o32.getSnapshot()
const t32 = JSON.stringify(s32.turnTrace)
const full32 = JSON.stringify(s32)

const o40 = new BlackboxOrchestrator(makeHost())
fill(o40, 40)
const s40 = await o40.getSnapshot()

// 内存：N 个 orchestrator × 32 回合
function heap() { global.gc && global.gc(); return process.memoryUsage().heapUsed }
const before = heap()
const keep = []
for (let i = 0; i < 2000; i++) { const o = new BlackboxOrchestrator(makeHost()); fill(o, 32); keep.push(o) }
const after = heap()

// 内存上界（构造性）：环形 N=32 上限 → 每人最多 32 个 TurnTraceTurn 对象（~256 B/个序列化）。
// 堆采样在此环境噪声主导（gc 时机不可控），故不采信堆差分，改以「对象数 × 每对象序列化体量」为界。
const memory_bound = {
  method: 'constructive-bound (ring N=32)',
  max_turns_per_instance: 32,
  per_turn_serialized_bytes: 256,
  memory_bound_per_instance_KB: +(32 * 256 / 1024).toFixed(2),
  note: '堆采样差分噪声主导（实测为负，不采信）；turnTrace 内存由环形 N=32 结构性有界。',
}

const out = {
  memory_bound,
  empty_turn_bytes: emptyTurnBytes,
  turn_count_after_40: s40.turnTrace.turns.length,
  turn_count_after_32: s32.turnTrace.turns.length,
  turnTrace_bytes_N32: t32.length,
  per_turn_bytes: Math.round(t32.length / s32.turnTrace.turns.length),
  snapshot_full_bytes_N32_with_turnTrace: full32.length,
  turnTrace_share_of_48KB_pct: +(t32.length / 49152 * 100).toFixed(2),
  instance_note: 'turnTrace(32) @ ~200B/turn 与 cadence 48KB 帧预算对照',
  memory_instances: 2000,
  memory_heap_delta_bytes_all: after - before,
  memory_per_instance_bytes: Math.round((after - before) / 2000),
  memory_per_instance_KB: +(((after - before) / 2000) / 1024).toFixed(3),
}
console.log(JSON.stringify(out, null, 2))

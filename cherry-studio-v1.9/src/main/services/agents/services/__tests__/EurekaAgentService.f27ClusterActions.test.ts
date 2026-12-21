/**
 * f27 WP-D（B1/IS1）：集群树动作段——终止（node / subtree 域）+ 上级留言投递（C3 契约落地）。
 *
 * 变更档：.trae/documents/20261017_模块0_f27WP-D终止与上级留言.md
 * 依据：f27 spec §三 I5/I6、§四 F3/F4；topology §6.1 C3 冻结；checklist §二 WP-D 行。
 * 契约（2026-10-17 主线程冻结）：终止载荷 `{sessionId, scope}` + actor（§5.5 闸门入场字段，
 * 偏差登记见变更档）；留言载荷 `{parentSessionId, text, actorSessionId}`。
 *
 * 判据（checklist §二 WP-D）：
 * - 当空留言终止，应成功（{delivered:false,reason:'empty'} 不发 POST + terminateNode ok）；
 * - 当有留言终止，父会话应收到一条（桥 POST URL = parentSessionId 解析出的核会话，可复算）；
 * - 当 actor 越权，应 fail-loud（FORBIDDEN / MISSING_ACTOR 实抛，且不触达停止/投递动作）。
 *
 * 机测纪律（§4.13）：
 * - 器械自检：每组判绿前先断言"观测动作确实发生"（停止链被调 / POST 发生 / 处理器命中）；
 * - 红先证两跑：RED = 反事实断言（故意断错期望，期望 AssertionError）+ GREEN 正向断言；
 *   实现前全红（run1_red）→ 实现后全绿（run2_green）；RED 子集可单独跑（run3）。
 *
 * mock 面复用 EurekaAgentService.actorGate.test.ts 既有 harness（最小三 mock，不镜像实现）。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  registerChildSession: vi.fn(),
  getKernelSessionMapping: vi.fn(),
  getSession: vi.fn(),
  ensureReady: vi.fn()
}))

/** O-10：beforeEach 会改（`EUREKA_STOP_BUSY_COALESCE_MS=0`），afterEach 必须还原。 */
const ORIGINAL_STOP_BUSY_COALESCE = process.env.EUREKA_STOP_BUSY_COALESCE_MS

vi.mock('@main/apiServer/utils', () => ({ getAvailableProviders: vi.fn(() => []) }))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: hoisted.ensureReady },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    registerChildSession: hoisted.registerChildSession,
    getKernelSessionMapping: hoisted.getKernelSessionMapping,
    getSession: hoisted.getSession,
    registerKernelMirrorSession: vi.fn()
  }
}))

type Mod = typeof import('../EurekaAgentService')

async function loadModule(): Promise<Mod> {
  vi.resetModules()
  const mod = await import('../EurekaAgentService')
  const { resetBeforeFirstPromptHandlers } = await import('../../../idepanel/sessionBaseline')
  resetBeforeFirstPromptHandlers()
  return mod
}

/** 深度链 main(0) → d1(1) → d2(2)，旁系 s1(1，父 main)（真实 cherry id 形态）。 */
function buildForest(mod: Mod): void {
  mod.sessionRelay.register('kern_main', 'main', 'eureka')
  mod.sessionRelay.registerChildRelay('kern_d1', 'd1', 'eureka', 'main')
  mod.sessionRelay.registerChildRelay('kern_d2', 'd2', 'eureka', 'd1')
  mod.sessionRelay.registerChildRelay('kern_s1', 's1', 'eureka', 'main')
}

/** 行 id → 核 id 映射（同森林）；未登记返回 undefined（保持 resolveGovernanceChildId 原语义）。 */
const KERNEL_OF: Record<string, string> = { main: 'kern_main', d1: 'kern_d1', d2: 'kern_d2', s1: 'kern_s1' }
function mapIds(): void {
  hoisted.getKernelSessionMapping.mockImplementation(async (rowId: string) => {
    const kernel = KERNEL_OF[rowId]
    return kernel ? { agentId: 'eureka', agentSessionId: kernel } : undefined
  })
}

const PROMPT_URL_RE = /\/api\/session\/([^/]+)\/prompt$/

/** 停止确证替身（类型载体：跨用例持有，避免就地推断丢失。转录自 actorGate 先例的 mock 形态）。 */
function createStopSpy(mod: Mod) {
  return vi.spyOn(mod.childSessionCoordinator, 'stop').mockResolvedValue({
    childSessionId: '',
    state: 'failed',
    reason: 'human_aborted'
  } as never)
}

describe('f27 WP-D：集群树终止 + 上级留言（C3 主进程动作段）', () => {
  let mod: Mod
  let fetchMock: ReturnType<typeof vi.fn>
  let stopSpy: ReturnType<typeof createStopSpy>

  beforeEach(async () => {
    // R8-E2：让停止链 busy 快照逐次新鲜（默认 120ms TTL 会把 pre-stop 快照复用给级联轮，
    // 掩盖「target 停止后后代已 idle」的真实时序）。
    process.env.EUREKA_STOP_BUSY_COALESCE_MS = '0'
    hoisted.getKernelSessionMapping.mockReset().mockResolvedValue(undefined)
    hoisted.getSession.mockReset().mockResolvedValue(undefined)
    mod = await loadModule()
    buildForest(mod)
    // 下游（协调器）器械替身：只测动作段接线与闸门求值，隔离真实 I/O。
    stopSpy = createStopSpy(mod)
    // 桥接替身：prompt 成功 200 {data:{ok:true}}；session/status 形状非法（级联腿按不可达保守全停，
    // 与生产 fail-closed 同型；registry 腿照常停止）。
    fetchMock = vi.fn(async (url: string | URL) => {
      const u = String(url)
      if (u.includes('/api/session/status')) {
        return new Response(JSON.stringify({ data: { ok: false, message: 'mock-no-status' } }), { status: 200 })
      }
      if (PROMPT_URL_RE.test(u)) {
        return new Response(JSON.stringify({ data: { ok: true, id: 'mock' } }), { status: 200 })
      }
      return new Response(JSON.stringify({ data: { ok: false } }), { status: 200 })
    })
    vi.spyOn(globalThis, 'fetch').mockImplementation(fetchMock as never)
  })

  afterEach(() => {
    // O-10：还原环境变量，避免外溢到同进程其他测试文件（vitest 同 worker 共享 process.env）。
    if (ORIGINAL_STOP_BUSY_COALESCE === undefined) delete process.env.EUREKA_STOP_BUSY_COALESCE_MS
    else process.env.EUREKA_STOP_BUSY_COALESCE_MS = ORIGINAL_STOP_BUSY_COALESCE
    vi.restoreAllMocks()
  })

  // ---- 终止：node 域（F3 黄金路径）----

  it('F3-α（node 域）：人类终止 = cancelled + 合规 record（15 字段 / evidence 异源 / affected=[]）', async () => {
    mapIds()
    const r = await mod.terminateClusterNode('d2', 'node', 'main', { note: '方向不对了', reasonCode: 'direction_drift' })
    // 器械自检（观测动作发生性）：停止确证动作确实发生，且目标为 d2 的核 id
    expect(stopSpy, '自检：协调器停止确证被调用（观测动作发生）').toHaveBeenCalledTimes(1)
    expect(stopSpy.mock.calls[0][0]).toBe('kern_d2')
    expect(r).toMatchObject({ ok: true, state: 'cancelled', scope: 'node' })
    // 旧期望（逐字引文见 wp-1/REPORT.md）：{ ok: true, state: 'failed', reason: 'human_aborted', scope: 'node' }
    expect(r.reason, 'R-M13-06：结果不得携带 human_aborted').toBeUndefined()

    const record = r.record as unknown as Record<string, unknown>
    expect(record, 'V-M4：ClusterTerminateResult.record 必填').toBeDefined()
    expect(Object.keys(record).length, 'M13：record 恰好 15 字段').toBe(15)
    expect(record).toMatchObject({
      targetSessionId: 'd2',
      parentSessionId: 'd1',
      scope: 'node',
      affected: [],
      actor: 'human',
      state: 'cancelled',
      cause: 'human_terminated',
      note: '方向不对了',
      tags: [],
      reasonCode: 'direction_drift'
    })
    const evidence = record.evidence as Array<{ kind: string; source: string }>
    expect(evidence.length, 'R-M13-10：evidence ≥2').toBeGreaterThanOrEqual(2)
    expect(new Set(evidence.map((e) => e.source)).size, 'R-M13-10：至少 2 个不同 source').toBeGreaterThanOrEqual(2)
  })

  // ---- 终止：subtree 域（节点自身 + 后代级联）----

  it('F3-β（subtree 域）：affected=目标自身运行 run + 停止前后代（A1；含 target）+ record.parentSessionId', async () => {
    mapIds()
    const r = await mod.terminateClusterNode('d1', 'subtree', 'main')
    const stoppedKernelIds = stopSpy.mock.calls.map((c: unknown[]) => c[0])
    // 器械自检：停止动作发生（≥2 = 自身 + 子）
    expect(stoppedKernelIds.length, '自检：停止动作发生（自身+后代）').toBeGreaterThanOrEqual(2)
    expect(stoppedKernelIds).toContain('kern_d1') // 自身
    expect(stoppedKernelIds).toContain('kern_d2') // 后代（级联）
    expect(r).toMatchObject({ ok: true, state: 'cancelled', scope: 'subtree' })
    const record = r.record as unknown as Record<string, unknown>
    // f39 A1（activity-scoped）：target 自身有运行 run ⇒ 进 affected（首位）+ 后代；不得回退 A2。
    expect(record.affected, 'f39 A1：subtree affected = target（自身有 run）+ 已登记后代').toEqual(['d1', 'd2'])
    expect(record.parentSessionId, 'record.parentSessionId = sessionRelay.parentOf(target)').toBe('main')
    expect(record.scope).toBe('subtree')
  })

  it('F3-δ 幂等：同 idempotencyKey 重放返回同一 record（frameId 同值）且停止链只跑一次', async () => {
    mapIds()
    const options = { idempotencyKey: 'term:d1:req-idem-1' }
    const first = await mod.terminateClusterNode('d1', 'subtree', 'main', options)
    const stopsAfterFirst = stopSpy.mock.calls.length
    const second = await mod.terminateClusterNode('d1', 'subtree', 'main', options)

    expect(second.record?.frameId, 'R-M13-18：同 key 返回同一 record').toBe(first.record?.frameId)
    expect(second.record?.idempotencyKey).toBe('term:d1:req-idem-1')
    expect(stopSpy.mock.calls.length, 'R-M13-18：重放不再触发停止链').toBe(stopsAfterFirst)
    expect(stopSpy.mock.calls.length, '自检：首次确实执行了停止链').toBeGreaterThanOrEqual(2)
  })

  it('F3-ε 无 parentSessionId：不生成 record（R-M13-21，只回 result）', async () => {
    mapIds()
    vi.spyOn(mod.sessionRelay, 'parentOf').mockReturnValue(null)
    const r = await mod.terminateClusterNode('d2', 'node', 'main')
    expect(r.state, '人类终止仍为 cancelled').toBe('cancelled')
    expect(r.record, 'R-M13-21：无 parent ⇒ 无 record（不伪造）').toBeUndefined()
    expect(stopSpy, '自检：停止链仍执行').toHaveBeenCalled()
  })

  it('F3-γ 非法 scope ⇒ 显式拒绝（契约外入参不静默降级）', async () => {
    await expect(
      mod.terminateClusterNode('d2', 'branch' as never, 'main')
    ).rejects.toThrow(/非法 scope/)
    expect(stopSpy, '自检：非法入参在停链前被拒（无停止动作）').not.toHaveBeenCalled()
  })

  // ---- 终止：options 防守（fail-loud；不得静默产出不合 public schema 的 record）----

  it('F3-ζ note 超 120 ⇒ fail-loud 拒绝且停止链零调用', async () => {
    mapIds()
    await expect(
      mod.terminateClusterNode('d2', 'node', 'main', { note: 'x'.repeat(121) })
    ).rejects.toThrow(/note/)
    expect(stopSpy, '自检：校验在停链前（无停止动作）').not.toHaveBeenCalled()
  })

  it('F3-η 非法 reasonCode ⇒ fail-loud 拒绝（值域 4 字面量）', async () => {
    mapIds()
    await expect(
      mod.terminateClusterNode('d2', 'node', 'main', { reasonCode: 'drift' as never })
    ).rejects.toThrow(/reasonCode/)
    expect(stopSpy, '自检：校验在停链前').not.toHaveBeenCalled()
  })

  it('F3-θ tags 含空串 ⇒ fail-loud 拒绝', async () => {
    mapIds()
    await expect(
      mod.terminateClusterNode('d2', 'node', 'main', { tags: ['ok', ''] })
    ).rejects.toThrow(/tags/)
    expect(stopSpy, '自检：校验在停链前').not.toHaveBeenCalled()
  })

  it('F3-ι tags 含重复项 ⇒ fail-loud 拒绝（不做静默去重）', async () => {
    mapIds()
    await expect(
      mod.terminateClusterNode('d2', 'node', 'main', { tags: ['a', 'a'] })
    ).rejects.toThrow(/tags/)
    expect(stopSpy, '自检：校验在停链前').not.toHaveBeenCalled()
  })

  it('F3-κ idempotencyKey 空白串 ⇒ fail-loud 拒绝', async () => {
    mapIds()
    await expect(
      mod.terminateClusterNode('d2', 'node', 'main', { idempotencyKey: '   ' })
    ).rejects.toThrow(/idempotencyKey/)
    expect(stopSpy, '自检：校验在停链前').not.toHaveBeenCalled()
  })

  it('F3-λ 边界：note=120 / tags 唯一非空 / 合法 reasonCode ⇒ 接受并保持 15 字段键齐备', async () => {
    mapIds()
    const note = 'x'.repeat(120)
    const r = await mod.terminateClusterNode('d2', 'node', 'main', {
      note,
      tags: ['drift', 'human_stop'],
      reasonCode: 'direction_drift'
    })
    expect(stopSpy, '自检：合法入参照常停止').toHaveBeenCalledTimes(1)
    const record = r.record as unknown as Record<string, unknown>
    expect(record.note, 'note 120 边界可接受').toBe(note)
    expect(record.tags).toEqual(['drift', 'human_stop'])
    expect(record.reasonCode).toBe('direction_drift')
    expect(Object.keys(record).length).toBe(15)
  })

  // ---- 终止：§5.5 越权 / 缺 actor fail-loud ----

  it('越权 α：旁系 s1 终止 d2 ⇒ FORBIDDEN 实抛（不触达停止动作）', async () => {
    mapIds()
    await expect(mod.terminateClusterNode('d2', 'node', 's1')).rejects.toMatchObject({
      name: 'SubagentControlError',
      code: 'FORBIDDEN'
    })
    expect(stopSpy, '自检：越权在停链前被拒（无停止动作）').not.toHaveBeenCalled()
  })

  it('越权 β：后代反向 d2 终止 d1 ⇒ FORBIDDEN（严格祖先，下向单向）', async () => {
    mapIds()
    await expect(mod.terminateClusterNode('d1', 'node', 'd2')).rejects.toMatchObject({ code: 'FORBIDDEN' })
  })

  it('越权 γ：缺 actor（已登记目标）⇒ MISSING_ACTOR fail-loud（不得 fail-open）', async () => {
    mapIds()
    await expect(mod.terminateClusterNode('d2', 'node', undefined)).rejects.toMatchObject({
      code: 'MISSING_ACTOR'
    })
    expect(stopSpy, '自检：缺 actor 在停链前被拒（无停止动作）').not.toHaveBeenCalled()
  })

  // ---- 留言：有留言（F4 黄金路径——投递只到父会话目标）----

  it('F4-α（有留言）：POST 只发往 parentSessionId 解析出的核会话（URL 可复算）', async () => {
    mapIds()
    const r = await mod.sendClusterParentMessage('d1', '上级你好：下游节点已终止，供参考', 'main')
    // 器械自检：POST 确实发生且恰一次
    expect(fetchMock, '自检：留言 POST 发生（观测动作发生）').toHaveBeenCalledTimes(1)
    const [url, init] = fetchMock.mock.calls[0] as [string, RequestInit]
    expect(String(url)).toContain('/api/session/kern_d1/prompt')
    // I6：不投被终止节点自身 / 不投其他旁系——目标解析唯一
    expect(String(url)).not.toContain('kern_d2')
    expect(JSON.parse(String(init?.body))).toEqual({
      prompt: { text: '上级你好：下游节点已终止，供参考' }
    })
    expect(r).toEqual({ delivered: true })
  })

  it('F4-β（父会话=演员自身）：终止主会话直接子时上级=主会话，自身注入放行', async () => {
    mapIds()
    const r = await mod.sendClusterParentMessage('main', 'note', 'main')
    expect(fetchMock).toHaveBeenCalledTimes(1)
    const [url] = fetchMock.mock.calls[0] as [string]
    expect(String(url)).toContain('/api/session/kern_main/prompt')
    expect(r).toEqual({ delivered: true })
  })

  // ---- 留言：空留言（F4 二态之「空留言照常终止」，I6）----

  it('F4-γ（空留言）：{delivered:false,reason:empty} 且零 POST（空留言=无投递，终止不依赖留言）', async () => {
    mapIds()
    const r = await mod.sendClusterParentMessage('d1', '   ', 'main')
    expect(r).toEqual({ delivered: false, reason: 'empty' })
    expect(fetchMock, '自检：空留言零 POST（观测为「无投递动作」成立）').not.toHaveBeenCalled()
  })

  // ---- 留言：§5.5 越权 / 缺 actor fail-loud ----

  it('越权 δ：旁系 s1 向 d2 留言 ⇒ FORBIDDEN 实抛（不触达投递）', async () => {
    mapIds()
    await expect(mod.sendClusterParentMessage('d2', '越权留言', 's1')).rejects.toMatchObject({
      code: 'FORBIDDEN'
    })
    expect(fetchMock, '自检：越权在投递前被拒（无 POST）').not.toHaveBeenCalled()
  })

  it('越权 ε：留言缺 actor ⇒ MISSING_ACTOR fail-loud', async () => {
    mapIds()
    await expect(mod.sendClusterParentMessage('d1', 'note', '')).rejects.toMatchObject({
      code: 'MISSING_ACTOR'
    })
    expect(fetchMock).not.toHaveBeenCalled()
  })

  // ---- 故障注入 ----

  it('故障注入①：parentSessionId 不可解析且非核 id 形态 ⇒ {delivered:false,reason:unresolved}（fail-close 不误打）', async () => {
    hoisted.getKernelSessionMapping.mockResolvedValue(undefined)
    const r = await mod.sendClusterParentMessage('ghost-parent', 'note', 'main')
    expect(r).toEqual({ delivered: false, reason: 'unresolved' })
    expect(fetchMock, '自检：未解析不投递（无 POST）').not.toHaveBeenCalled()
  })

  it('故障注入②：桥不可达（fetch 传输失败）⇒ {delivered:false,reason:bridge-error}（不伪造成功）', async () => {
    mapIds()
    fetchMock.mockRejectedValueOnce(new Error('fetch failed'))
    const r = await mod.sendClusterParentMessage('d1', 'note', 'main')
    expect(r).toEqual({ delivered: false, reason: 'bridge-error' })
  })

  it('故障注入③：桥 500 ⇒ {delivered:false,reason:bridge-error}', async () => {
    mapIds()
    fetchMock.mockImplementationOnce(async () => new Response('oops', { status: 500 }))
    const r = await mod.sendClusterParentMessage('d1', 'note', 'main')
    expect(r).toEqual({ delivered: false, reason: 'bridge-error' })
  })

  // ---- 红先证（反事实断言：故意断错期望，期望 AssertionError；证明判据有区分力、非恒真）----

  it('RED-① 反事实（终止越权）：故意断言「越权可停」⇒ 必抛（拒绝判据非恒真）', async () => {
    mapIds()
    let caught: { name?: string; code?: string } | null = null
    try {
      await mod.terminateClusterNode('d2', 'node', 's1')
    } catch (error) {
      caught = error as { name?: string; code?: string }
    }
    // 正向：拒绝形态必须为 §5.5 闸门拒绝（FORBIDDEN）——而非「函数缺失」类 TypeError
    expect(caught?.code).toBe('FORBIDDEN')
    // 红先证：故意断言「未被拒（caught 为空）」——必然抛 AssertionError（判据具备区分力）
    expect(() => expect(caught).toBeNull()).toThrow()
  })

  it('RED-② 反事实（投递目标）：故意断言「投到被终止节点自身核 id」⇒ 必抛（I6 判据非恒真）', async () => {
    mapIds()
    await mod.sendClusterParentMessage('d1', 'note', 'main')
    const [url] = fetchMock.mock.calls[0] as [string]
    expect(String(url)).toContain('/api/session/kern_d1/prompt') // 正向：投到父会话 d1
    // 红先证：故意断言「投到 d2（被终止节点）」——必然抛
    expect(() => expect(String(url)).toContain('/api/session/kern_d2/')).toThrow()
  })

  it('RED-③ 反事实（空留言）：故意断言「空留言也投递」⇒ 必抛（空留言零投递判据非恒真）', async () => {
    mapIds()
    const r = await mod.sendClusterParentMessage('main', '', 'main')
    expect(r).toEqual({ delivered: false, reason: 'empty' }) // 正向
    // 红先证：故意断言「已投递」——必然抛
    expect(() => expect((r as { delivered: boolean }).delivered).toBe(true)).toThrow()
  })

  // ==========================================================================
  // P1 回修（GN-004 R2R3 §4 P1-1 / P1-2 / P1-4）
  //
  // 独有森林（唯一核 id）/ 独有 cherry id：避开模块级 emit 幂等 Set（同子同终态一帧）
  // 与既有 beforeEach 森林（main/d1/d2/s1）的冲突。
  // ==========================================================================

  interface UniqueForest {
    root: string
    a: string
    b: string
    c: string
    kernel: Record<string, string>
  }

  /** root → a → (b, c)；返回 cherry id 与逐 id 核映射（决策用）。 */
  function buildUniqueForest(prefix: string): UniqueForest {
    const root = `${prefix}root`
    const a = `${prefix}a`
    const b = `${prefix}b`
    const c = `${prefix}c`
    const kernel: Record<string, string> = {
      [root]: `kern_${root}`,
      [a]: `kern_${a}`,
      [b]: `kern_${b}`,
      [c]: `kern_${c}`
    }
    mod.sessionRelay.register(kernel[root], root, 'eureka')
    mod.sessionRelay.registerChildRelay(kernel[a], a, 'eureka', root)
    mod.sessionRelay.registerChildRelay(kernel[b], b, 'eureka', a)
    mod.sessionRelay.registerChildRelay(kernel[c], c, 'eureka', a)
    return { root, a, b, c, kernel }
  }

  /** 把映射表接到 sessionService 替身上（未列出的 id 返回 undefined ⇒ 不解析）。 */
  function mapForest(kernel: Record<string, string>): void {
    hoisted.getKernelSessionMapping.mockImplementation(async (rowId: string) => {
      const mapped = kernel[rowId]
      return mapped ? { agentId: 'eureka', agentSessionId: mapped } : undefined
    })
  }

  // ---- P1-1：H1=A 落到主进程协调器终态（M10 观察面）----------------------

  it('P1-1 H1=A：人类终止后 getGovernanceChildLifecycle = cancelled + human_terminated（边界兜底）', async () => {
    const f = buildUniqueForest('p1h1_')
    mapForest(f.kernel)
    const r = await mod.terminateClusterNode(f.a, 'node', f.root)
    // 器械自检：停止确证动作确实发生
    expect(stopSpy, '自检：协调器停止确证被调用（观测动作发生）').toHaveBeenCalled()
    expect(r.state).toBe('cancelled')

    // 停止替身返回 failed(human_aborted) ⇒ 生产兜底把 M10 收口为 cancelled/human_terminated
    const lifecycle = await mod.getGovernanceChildLifecycle(f.a, f.root)
    expect(lifecycle).toMatchObject({ state: 'cancelled', cause: 'human_terminated' })
    expect((lifecycle as { reason?: string }).reason, 'R-M13-06：不得残留 human_aborted').toBeUndefined()
    // 旧期望（逐字引文见 wp-p1/REPORT.md）：{ state: 'failed', reason: 'human_aborted' }
    expect(() => expect(lifecycle.state).toBe('failed')).toThrow()

    expect(mod.isGovernanceStopConfirmedState('cancelled'), 'IPCC 确认态含 cancelled').toBe(true)
  })

  // ---- P1-2：M9 投影生产路径（terminate → stopGovernanceChild/stopSessionCascade → emit）----

  it('P1-2 M9 投影：subtree 级联三帧同 frameId、target 各自、投影恰 7 键（cancelled/human）', async () => {
    const f = buildUniqueForest('p1m9_')
    mapForest(f.kernel)
    const { sessionStreamBus } = await import('../channels/SessionStreamBus')
    const publishSpy = vi.spyOn(sessionStreamBus, 'publish')

    const r = await mod.terminateClusterNode(f.a, 'subtree', f.root)
    expect(r.record, '自检：终止事务生成 record').toBeTruthy()
    const frameId = (r.record as unknown as { frameId: string }).frameId

    const frames = publishSpy.mock.calls
      .map((call) => (call[1] as { chunk?: { rawValue?: Record<string, unknown> } })?.chunk?.rawValue)
      .filter((rawValue): rawValue is Record<string, unknown> => rawValue?.type === 'subagent-terminal')
    const byTarget = new Map<string, Record<string, unknown>>()
    for (const frame of frames) {
      const projection = frame.terminalProjection as Record<string, unknown> | undefined
      if (projection?.targetSessionId) byTarget.set(String(projection.targetSessionId), frame)
    }

    // 器械自检：三节点各一帧（观测动作发生 + 覆盖完整）
    expect(frames.length, '自检：a/b/c 各一帧').toBe(3)
    expect([...byTarget.keys()].sort()).toEqual([f.a, f.b, f.c].sort())

    for (const [target, expectedParent] of [
      [f.a, f.root],
      [f.b, f.a],
      [f.c, f.a]
    ] as const) {
      const frame = byTarget.get(target) as Record<string, unknown>
      const projection = frame.terminalProjection as Record<string, unknown>
      // 7 键冻结子集（无 note/tags/evidence）
      expect(Object.keys(projection).sort()).toEqual([
        'actor',
        'cause',
        'confirmedAt',
        'frameId',
        'parentSessionId',
        'state',
        'targetSessionId'
      ])
      // 同事务同 frameId；target 各自；parent 按森林
      expect(projection.frameId, 'A10：投影与 record 同 frameId').toBe(frameId)
      expect(projection.targetSessionId).toBe(target)
      expect(projection.parentSessionId).toBe(expectedParent)
      // H1=A：人类终止投影为 cancelled + human，且不带 human_aborted
      expect(projection.state).toBe('cancelled')
      expect(projection.actor).toBe('human')
      expect(projection.cause).toBe('human_terminated')
      expect(frame.terminal).toBe('cancelled')
      expect(frame.reason).toBeUndefined()
    }

    // 红先证（判据非恒真）：
    // ① 故意断言三帧共用同一 targetSessionId（旧「frameId 别名」误读）——必须抛；
    const targets = [...byTarget.values()].map(
      (frame) => (frame.terminalProjection as { targetSessionId: string }).targetSessionId
    )
    expect(() => expect(new Set(targets).size).toBe(1)).toThrow()
    // ② 故意断言投影含 note（8 键，违反 M9 7 字段子集）——必须抛；
    const sampleProjection = (byTarget.get(f.a) as Record<string, unknown>).terminalProjection as Record<
      string,
      unknown
    >
    expect(() => expect(Object.keys(sampleProjection)).toContain('note')).toThrow()
    // ③ 故意断言子帧仍带 reason=human_aborted（R-M13-06）——必须抛。
    expect(() => expect(frames.some((frame) => frame.reason === 'human_aborted')).toBe(true)).toThrow()
  })

  // ---- P1-4：affected = 实际受影响后代（busy/确证过滤；node=[]）----

  it('P1-4 affected：scope=node ⇒ []（不调用后代映射）', async () => {
    const f = buildUniqueForest('p1nd_')
    mapForest(f.kernel)
    const r = await mod.terminateClusterNode(f.a, 'node', f.root)
    const affected = (r.record as unknown as { affected: string[] }).affected
    expect(affected).toEqual([])
    // 红先证：故意断言 node 域计入后代——必须抛
    expect(() => expect(affected).toContain(f.b)).toThrow()
  })

  it('P1-4 affected：subtree 仅 busy 后代计入（d3 idle 不计）', async () => {
    const f = buildUniqueForest('p1ord_')
    mapForest(f.kernel)
    fetchMock.mockImplementation(async (url: string | URL) => {
      const u = String(url)
      if (u.includes('/api/session/status')) {
        // f39 A1 条件化：target 有运行 run 才进 affected；受理快照须把 target 标 busy。
        return new Response(JSON.stringify({ data: [f.kernel[f.a], f.kernel[f.b]] }), { status: 200 })
      }
      return new Response(JSON.stringify({ data: { ok: false } }), { status: 200 })
    })
    const r = await mod.terminateClusterNode(f.a, 'subtree', f.root)
    const affected = (r.record as unknown as { affected: string[] }).affected
    // f39 A1：target（自身有 run）首位 + 仅实际被停（busy）后代。
    expect(affected, 'f39 A1：target + 只保留实际被停（busy）后代').toEqual([f.a, f.b])
    // 红先证：故意断言空闲后代被计入——必须抛（判据有区分力）
    expect(() => expect(affected).toContain(f.c)).toThrow()
    // 红先证：A2（排除 target）已删除——反事实必抛。
    expect(() => expect(affected).toEqual([f.b])).toThrow()
  })

  it('P1-4 affected：subtree 无后代 ⇒ [target]（A1：target 自身运行 run 计入）', async () => {
    const parent = 'p1leafp_'
    const onlyChild = 'p1leafa_'
    mod.sessionRelay.register(`kern_${parent}`, parent, 'eureka')
    mod.sessionRelay.registerChildRelay(`kern_${onlyChild}`, onlyChild, 'eureka', parent)
    // 后代有核映射但属「叶子」——本用例终止叶子自身（subtree 无后代）
    mapForest({ [parent]: `kern_${parent}`, [onlyChild]: `kern_${onlyChild}` })
    const r = await mod.terminateClusterNode(onlyChild, 'subtree', parent)
    const record = r.record as unknown as { affected: string[] }
    expect(record, '有 parent ⇒ record 生成').toBeDefined()
    // f39 A1：target 自身有运行 run ⇒ 进 affected（不再是 A2 的空数组）。
    expect(record.affected).toEqual([onlyChild])
    expect(() => expect(record.affected).toEqual([])).toThrow()
  })

  it('P1-4 affected：无核映射的已登记后代排除（不伪造 kernel-only）', async () => {
    const f = buildUniqueForest('p1ko_')
    // ghost 为已登记 cherry 后代但无核映射
    mod.sessionRelay.registerChildRelay('kern_p1ko_ghost', 'p1ko_ghost', 'eureka', f.a)
    mapForest(f.kernel)
    const r = await mod.terminateClusterNode(f.a, 'subtree', f.root)
    const affected = (r.record as unknown as { affected: string[] }).affected
    // f39 A1：target + 有核映射的后代；无映射 ghost 不伪造。
    expect(affected).toEqual([f.a, f.b, f.c])
    expect(affected).not.toContain('p1ko_ghost')
  })

  it('P1-4 affected：旁系不越界（sibling 不计入 affected）', async () => {
    const f = buildUniqueForest('p1sib_')
    const sibling = 'p1sib_s'
    mod.sessionRelay.registerChildRelay(`kern_${sibling}`, sibling, 'eureka', f.root)
    mapForest({ ...f.kernel, [sibling]: `kern_${sibling}` })
    const r = await mod.terminateClusterNode(f.a, 'subtree', f.root)
    // f39 A1：target 自身运行 run 首位；旁系 sibling 不越界。
    expect((r.record as unknown as { affected: string[] }).affected).toEqual([f.a, f.b, f.c])
    expect((r.record as unknown as { affected: string[] }).affected).not.toContain(sibling)
  })

  // ---- R8-E2：target 停止后后代被核原生级联打停（busy→idle）仍应计入 affected ----

  it('R8-E2 affected：pre-stop busy 的后代在 target 停止后转 idle，仍各停一次并计入 affected（actor=合法祖先）', async () => {
    const f = buildUniqueForest('r8e2_')
    mapForest(f.kernel)
    // 关键时序：target 停止前，后代 busy；target 停止后（核原生子树级联），后代已 idle。
    let targetStopped = false
    stopSpy.mockImplementation(async (sid: string) => {
      if (sid === f.kernel[f.a]) targetStopped = true
      return { childSessionId: '', state: 'failed', reason: 'human_aborted' } as never
    })
    let statusCalls = 0
    fetchMock.mockImplementation(async (url: string | URL) => {
      const u = String(url)
      if (u.includes('/api/session/status')) {
        statusCalls += 1
        // f39 A1 条件化：pre-stop 快照须含 target（自身有运行 run）。
        const ids = targetStopped ? [] : [f.kernel[f.a], f.kernel[f.b], f.kernel[f.c]]
        return new Response(JSON.stringify({ data: ids }), { status: 200 })
      }
      return new Response(JSON.stringify({ data: { ok: false } }), { status: 200 })
    })

    const r = await mod.terminateClusterNode(f.a, 'subtree', f.root)

    // 器械自检：busy 快照与停止动作都确实发生
    expect(statusCalls, '自检：至少一次核 busy 快照').toBeGreaterThanOrEqual(2)
    const stopped = stopSpy.mock.calls.map((c: unknown[]) => ({ kernel: c[0], actor: c[1] }))
    expect(stopped.map((s) => s.kernel), '自检：target 与两个后代都被停止').toEqual(
      expect.arrayContaining([f.kernel[f.a], f.kernel[f.b], f.kernel[f.c]])
    )
    // actor 语义：子代停止 actor 必须是合法祖先（此处 = 原始发起人 root；target 已停后仍稳定）
    const childAudit = mod.sessionRelay.auditLog().filter(
      (entry) =>
        entry.action === 'control' &&
        entry.allowed &&
        (entry.target === f.b || entry.target === f.c)
    )
    expect(childAudit.length, '自检：子代停止越权求值确实发生（审计有记录）').toBeGreaterThanOrEqual(2)
    for (const entry of childAudit) {
      expect(entry.actor, '子代停止 actor = 严格祖先（原始发起人）').toBe(f.root)
    }
    const affected = (r.record as unknown as { affected: string[] }).affected
    // f39 A1：target 自身运行 run 首位 + 已随 target 一并停止的后代。
    expect(affected, 'f39 A1：target + 已随 target 一并停止的后代').toEqual([f.a, f.b, f.c])
    // 红先证：故意断言后代替身为空（旧实现形态）——必抛（判据非常真）
    expect(() => expect(affected).toEqual([])).toThrow()
  })

  // ==========================================================================
  // R8-E2b（叶 S 续接）：两腿全停完整面
  //   - busyTruth 不可达时 kernel-only 腿不得整体跳过；
  //   - preBusy 不可达时 subtree 语义应保守全停；
  //   - target 停止后映射不可解析时 kernel 腿仍工作（停止前冻结核 id）；
  //   - registry / kernel 两腿按核 id 去重；
  //   - 中途单子失败不阻断其他子，affected 只含确证项。
  // ==========================================================================

  const KERNEL_LIST_HIT = (u: string): boolean => u.includes('/api/session?')
  const okResponse = (body: unknown = { data: { ok: true } }): Response =>
    new Response(JSON.stringify(body), { status: 200 })
  const kernelListResponse = (rows: Array<Record<string, unknown>>): Response =>
    okResponse({ data: rows, cursor: { next: null } })

  it('R8-E2b① busyTruth 不可达：kernel-only 后代仍被枚举并中断（两腿全停）', async () => {
    const f = buildUniqueForest('r8e2b1_')
    mapForest(f.kernel)
    const kernelOnly = `kern_${f.a}_ko`
    let statusCalls = 0
    const interruptUrls: string[] = []
    fetchMock.mockImplementation(async (url: string | URL) => {
      const u = String(url)
      if (u.includes('/api/session/status')) {
        statusCalls += 1
        // 前两次 = pre-stop 快照 + 级联 busy 快照：形状非法 ⇒ busyTruth unavailable。
        if (statusCalls <= 2) return okResponse({ data: { ok: false } })
        // 之后 = kernel 腿 idle 确证轮询：核侧已 idle。
        return okResponse({ data: [] })
      }
      if (u.includes('/interrupt')) {
        interruptUrls.push(u)
        return okResponse()
      }
      if (KERNEL_LIST_HIT(u)) {
        return kernelListResponse([
          { id: f.kernel[f.root] },
          { id: f.kernel[f.a], parentID: f.kernel[f.root] },
          { id: f.kernel[f.b], parentID: f.kernel[f.a] },
          { id: f.kernel[f.c], parentID: f.kernel[f.a] },
          { id: kernelOnly, parentID: f.kernel[f.a] }
        ])
      }
      return okResponse({ data: { ok: false } })
    })

    const r = await mod.terminateClusterNode(f.a, 'subtree', f.root)

    // 器械自检：busy 观测动作确实发生（pre + cascade + 确证）
    expect(statusCalls, '自检：busy 观测发生（>=3）').toBeGreaterThanOrEqual(3)
    const stoppedKernels = stopSpy.mock.calls.map((c: unknown[]) => c[0])
    expect(stoppedKernels, '自检：registry 腿 target/后代均被停').toEqual(
      expect.arrayContaining([f.kernel[f.a], f.kernel[f.b], f.kernel[f.c]])
    )
    expect(
      interruptUrls.some((u) => u.includes(encodeURIComponent(kernelOnly))),
      'kernel-only 后代必须被中断（busyTruth 不可达不得跳过 kernel 腿）'
    ).toBe(true)
    const affected = (r.record as unknown as { affected: string[] }).affected
    // f39 A1：target + 有 cherry 映射的运行后代；kernel-only 无 cherry 映射 ⇒ 不伪造。
    expect(affected, 'f39 A1：target + 可映射后代（kernel-only 不伪造）').toEqual([f.a, f.b, f.c])
    // 红先证：故意断言「kernel-only 腿零中断」（旧实现形态）——必抛
    expect(() => expect(interruptUrls.length).toBe(0)).toThrow()
  })

  it('R8-E2b② preBusy 不可达：target 停止后后代已 idle 仍全停（保守停止面）', async () => {
    const f = buildUniqueForest('r8e2b2_')
    mapForest(f.kernel)
    let statusCalls = 0
    let targetStopped = false
    stopSpy.mockImplementation(async (sid: string) => {
      if (sid === f.kernel[f.a]) targetStopped = true
      return { childSessionId: '', state: 'failed', reason: 'human_aborted' } as never
    })
    fetchMock.mockImplementation(async (url: string | URL) => {
      const u = String(url)
      if (u.includes('/api/session/status')) {
        statusCalls += 1
        // 第 1 次 = pre-stop 快照：不可达（preBusy=null）。
        if (statusCalls === 1) return okResponse({ data: { ok: false } })
        // 之后 = 级联 busy：target 停止触发了核原生子树级联 ⇒ 后代已 idle。
        return okResponse({ data: targetStopped ? [] : [f.kernel[f.b], f.kernel[f.c]] })
      }
      return okResponse({ data: { ok: false } })
    })

    const r = await mod.terminateClusterNode(f.a, 'subtree', f.root)

    expect(statusCalls, '自检：pre-stop 与级联 busy 两次观测都发生').toBeGreaterThanOrEqual(2)
    const stoppedKernels = stopSpy.mock.calls.map((c: unknown[]) => c[0])
    expect(stoppedKernels, 'preBusy 不可达 ⇒ 保守全停（不因当前 idle 漏停）').toEqual(
      expect.arrayContaining([f.kernel[f.a], f.kernel[f.b], f.kernel[f.c]])
    )
    const affected = (r.record as unknown as { affected: string[] }).affected
    // f39 A1：target 首位 + 已停后代完整进入 affected。
    expect(affected, 'f39 A1：target + 已停后代必须完整进入 affected').toEqual([f.a, f.b, f.c])
    // 红先证：故意断言「preBusy 不可达 ⇒ affected 为空」（旧实现形态）——必抛
    expect(() => expect(affected).toEqual([])).toThrow()
  })

  it('R8-E2b③ target 停止后映射丢失：kernel-only 腿仍工作（停止前冻结 target 核 id）', async () => {
    const f = buildUniqueForest('r8e2b3_')
    const kernelOnly = `kern_${f.a}_ko`
    let targetStopped = false
    let kernelOnlyInterrupted = false
    const interruptUrls: string[] = []
    hoisted.getKernelSessionMapping.mockImplementation(async (rowId: string) => {
      // target 停止后其映射不可解析（模拟终态后映射失效）；其余映射稳定。
      if (rowId === f.a && targetStopped) return undefined
      const kernel = f.kernel[rowId]
      return kernel ? { agentId: 'eureka', agentSessionId: kernel } : undefined
    })
    stopSpy.mockImplementation(async (sid: string) => {
      if (sid === f.kernel[f.a]) targetStopped = true
      return { childSessionId: '', state: 'failed', reason: 'human_aborted' } as never
    })
    fetchMock.mockImplementation(async (url: string | URL) => {
      const u = String(url)
      if (u.includes('/api/session/status')) {
        return okResponse({
          // f39 A1 条件化：target 有运行 run 才进 affected；受理快照须把 target 标 busy。
          data: kernelOnlyInterrupted ? [] : [f.kernel[f.a], f.kernel[f.b], f.kernel[f.c], kernelOnly]
        })
      }
      if (u.includes('/interrupt')) {
        interruptUrls.push(u)
        if (u.includes(encodeURIComponent(kernelOnly))) kernelOnlyInterrupted = true
        return okResponse()
      }
      if (KERNEL_LIST_HIT(u)) {
        return kernelListResponse([
          { id: f.kernel[f.root] },
          { id: f.kernel[f.a], parentID: f.kernel[f.root] },
          { id: f.kernel[f.b], parentID: f.kernel[f.a] },
          { id: f.kernel[f.c], parentID: f.kernel[f.a] },
          { id: kernelOnly, parentID: f.kernel[f.a] }
        ])
      }
      return okResponse({ data: { ok: false } })
    })

    const r = await mod.terminateClusterNode(f.a, 'subtree', f.root)

    const stoppedKernels = stopSpy.mock.calls.map((c: unknown[]) => c[0])
    expect(stoppedKernels, '自检：registry 腿后代仍被停（映射仅 target 失效）').toEqual(
      expect.arrayContaining([f.kernel[f.b], f.kernel[f.c]])
    )
    expect(targetStopped, '自检：target 先停确实发生').toBe(true)
    expect(
      interruptUrls.some((u) => u.includes(encodeURIComponent(kernelOnly))),
      'kernel 腿不得依赖 target 停止后的映射重解析'
    ).toBe(true)
    const affected = (r.record as unknown as { affected: string[] }).affected
    // f39 A1：target 首位 + 两腿确证后代。
    expect(affected).toEqual([f.a, f.b, f.c])
    // 红先证：故意断言「kernel 腿零中断」（旧实现形态）——必抛
    expect(() => expect(interruptUrls.length).toBe(0)).toThrow()
  })

  it('R8-E2b④ 两腿去重：kernel 树含 registry 子时不得二次停止', async () => {
    const f = buildUniqueForest('r8e2b4_')
    mapForest(f.kernel)
    const kernelOnly = `kern_${f.a}_ko`
    const interruptUrls: string[] = []
    let kernelOnlyInterrupted = false
    fetchMock.mockImplementation(async (url: string | URL) => {
      const u = String(url)
      if (u.includes('/api/session/status')) {
        return okResponse({
          data: kernelOnlyInterrupted ? [] : [f.kernel[f.b], f.kernel[f.c], kernelOnly]
        })
      }
      if (u.includes('/interrupt')) {
        interruptUrls.push(u)
        if (u.includes(encodeURIComponent(kernelOnly))) kernelOnlyInterrupted = true
        return okResponse()
      }
      if (KERNEL_LIST_HIT(u)) {
        return kernelListResponse([
          { id: f.kernel[f.root] },
          { id: f.kernel[f.a], parentID: f.kernel[f.root] },
          { id: f.kernel[f.b], parentID: f.kernel[f.a] },
          { id: f.kernel[f.c], parentID: f.kernel[f.a] },
          { id: kernelOnly, parentID: f.kernel[f.a] }
        ])
      }
      return okResponse({ data: { ok: false } })
    })

    await mod.terminateClusterNode(f.a, 'subtree', f.root)

    const countKernel = (k: string): number => stopSpy.mock.calls.filter((c) => c[0] === k).length
    // 器械自检：停止动作发生且两腿都命中
    expect(countKernel(f.kernel[f.b]), 'registry 腿停 b 恰一次').toBe(1)
    expect(countKernel(f.kernel[f.c]), 'registry 腿停 c 恰一次').toBe(1)
    expect(
      interruptUrls.some((u) => u.includes(encodeURIComponent(kernelOnly))),
      '自检：kernel-only 腿确实执行'
    ).toBe(true)
    // registry 子不得再被 kernel 腿直停
    expect(interruptUrls.some((u) => u.includes(encodeURIComponent(f.kernel[f.b])))).toBe(false)
    expect(interruptUrls.some((u) => u.includes(encodeURIComponent(f.kernel[f.c])))).toBe(false)
    // 红先证：故意断言「kernel 腿重复停 registry 子」——必抛
    expect(() =>
      expect(interruptUrls.some((u) => u.includes(encodeURIComponent(f.kernel[f.b])))).toBe(true)
    ).toThrow()
  })

  it('R8-E2b⑤ 中途失败：单个后代停止抛错不阻断其他后代，affected 只含确证项', async () => {
    const f = buildUniqueForest('r8e2b5_')
    mapForest(f.kernel)
    stopSpy.mockImplementation(async (sid: string) => {
      if (sid === f.kernel[f.b]) throw new Error('boom')
      return { childSessionId: '', state: 'failed', reason: 'human_aborted' } as never
    })
    fetchMock.mockImplementation(async (url: string | URL) => {
      const u = String(url)
      if (u.includes('/api/session/status')) {
        // f39 A1 条件化：target 有运行 run 才进 affected；受理快照须把 target 标 busy。
        return okResponse({ data: [f.kernel[f.a], f.kernel[f.b], f.kernel[f.c]] })
      }
      return okResponse({ data: { ok: false } })
    })

    const r = await mod.terminateClusterNode(f.a, 'subtree', f.root)

    const stoppedKernels = stopSpy.mock.calls.map((c: unknown[]) => c[0])
    // 器械自检：失败子与非失败子都被尝试
    expect(stoppedKernels).toEqual(expect.arrayContaining([f.kernel[f.b], f.kernel[f.c]]))
    const affected = (r.record as unknown as { affected: string[] }).affected
    // f39 A1：target 首位 + 失败子（error）排除、其他确证子保留。
    expect(affected, 'f39 A1：target + 失败子排除、其他确证子保留').toEqual([f.a, f.c])
    // 红先证：故意断言「失败子仍计入 affected」——必抛
    expect(() => expect(affected).toContain(f.b)).toThrow()
  })

  it('R8-E2b⑥ preBusy 不可达且后代已完成：succeeded 不进入 affected（不把已完成误标 cancelled）', async () => {
    const f = buildUniqueForest('r8e2b6_')
    mapForest(f.kernel)
    let statusCalls = 0
    stopSpy.mockImplementation(async (sid: string) => {
      // b 在终止前已自然完成（协调器终态 succeeded）；c 被本次终止停下。
      if (sid === f.kernel[f.b]) return { childSessionId: '', state: 'succeeded' } as never
      return { childSessionId: '', state: 'failed', reason: 'human_aborted' } as never
    })
    fetchMock.mockImplementation(async (url: string | URL) => {
      const u = String(url)
      if (u.includes('/api/session/status')) {
        statusCalls += 1
        // 第 1 次 pre-stop 快照不可达 ⇒ 保守停止面；之后当前 busy 为空。
        if (statusCalls === 1) return okResponse({ data: { ok: false } })
        return okResponse({ data: [] })
      }
      return okResponse({ data: { ok: false } })
    })

    const r = await mod.terminateClusterNode(f.a, 'subtree', f.root)

    const stoppedKernels = stopSpy.mock.calls.map((c: unknown[]) => c[0])
    expect(stoppedKernels, '自检：保守停止面确实尝试了 b/c').toEqual(
      expect.arrayContaining([f.kernel[f.b], f.kernel[f.c]])
    )
    const affected = (r.record as unknown as { affected: string[] }).affected
    // f39 A1：target 首位 + succeeded 后代不进入人类终止 affected。
    expect(affected, 'f39 A1：target + 已完成（succeeded）后代不得记入').toEqual([f.a, f.c])
    // 红先证：故意断言「已完成后代也进 affected」（会把 UI 误标 cancelled）——必抛
    expect(() => expect(affected).toContain(f.b)).toThrow()
  })

  it('R8-E2b⑦ 子代映射在 target 停止后失效：冻结核 id 兜底直停并计入 affected', async () => {
    const f = buildUniqueForest('r8e2b7_')
    let targetStopped = false
    const interruptUrls: string[] = []
    hoisted.getKernelSessionMapping.mockImplementation(async (rowId: string) => {
      // b 的映射在 target 停止后不可解析（模拟终态窗口）；其余稳定。
      if (rowId === f.b && targetStopped) return undefined
      const kernel = f.kernel[rowId]
      return kernel ? { agentId: 'eureka', agentSessionId: kernel } : undefined
    })
    stopSpy.mockImplementation(async (sid: string) => {
      if (sid === f.kernel[f.a]) targetStopped = true
      return { childSessionId: '', state: 'failed', reason: 'human_aborted' } as never
    })
    fetchMock.mockImplementation(async (url: string | URL) => {
      const u = String(url)
      if (u.includes('/api/session/status')) {
        // pre-stop：target + b/c 在跑（A1 条件化：target 有 run 才进 affected）；
        // target 停止后：核侧已 idle（用于兜底直停的 idle 确证）。
        return okResponse({ data: targetStopped ? [] : [f.kernel[f.a], f.kernel[f.b], f.kernel[f.c]] })
      }
      if (u.includes('/interrupt')) {
        interruptUrls.push(u)
        return okResponse()
      }
      return okResponse({ data: { ok: false } })
    })

    const r = await mod.terminateClusterNode(f.a, 'subtree', f.root)

    expect(targetStopped, '自检：target 先停确实发生').toBe(true)
    expect(
      interruptUrls.some((u) => u.includes(encodeURIComponent(f.kernel[f.b]))),
      '子代映射失效时必须以冻结核 id 兜底直停（不得两腿皆不覆盖）'
    ).toBe(true)
    const affected = (r.record as unknown as { affected: string[] }).affected
    // f39 A1：target 首位 + 兜底直停/核 idle 确证后代。
    expect(affected, 'f39 A1：target + 兜底直停后代仍计入 affected').toEqual([f.a, f.b, f.c])
    // 红先证：故意断言「映射失效子被排除（旧形态）」——必抛
    expect(() => expect(affected).toEqual([f.a, f.c])).toThrow()
  })

  it('R8-E2b⑧ registry 同核多 cherry 行：只停一次且 affected 只保留一项（去重）', async () => {
    const f = buildUniqueForest('r8e2b8_')
    const sharedKernel = `kern_${f.a}_shared`
    const sharedA = 'r8e2b8_x'
    const sharedB = 'r8e2b8_y'
    mod.sessionRelay.registerChildRelay(sharedKernel, sharedA, 'eureka', f.a)
    mod.sessionRelay.registerChildRelay(sharedKernel, sharedB, 'eureka', f.a)
    mapForest({ ...f.kernel, [sharedA]: sharedKernel, [sharedB]: sharedKernel })
    fetchMock.mockImplementation(async (url: string | URL) => {
      const u = String(url)
      if (u.includes('/api/session/status')) {
        // f39 A1 条件化：target 有运行 run 才进 affected；受理快照须把 target 标 busy。
        return okResponse({ data: [f.kernel[f.a], sharedKernel] })
      }
      return okResponse({ data: { ok: false } })
    })

    const r = await mod.terminateClusterNode(f.a, 'subtree', f.root)

    const sharedStops = stopSpy.mock.calls.filter((c) => c[0] === sharedKernel).length
    expect(sharedStops, '自检：同核 registry 行只停一次').toBe(1)
    const affected = (r.record as unknown as { affected: string[] }).affected
    // f39 A1：target 首位；同核两 cherry 行按 (sessionId,runId) 去重后只保留一项。
    expect(affected[0], 'f39 A1：target 首位').toBe(f.a)
    const sharedEntries = affected.filter((id) => id === sharedA || id === sharedB)
    expect(sharedEntries, '同核多 cherry 行只保留一项').toHaveLength(1)
    // 红先证：故意断言「同核两行都进 affected」——必抛
    expect(() => expect(affected.filter((id) => id === sharedA || id === sharedB)).toHaveLength(2)).toThrow()
  })

  it('R8-E2b⑨ 同 target 并发级联：复用进行中 report（第二路不得返回空 outcomes）', async () => {
    const f = buildUniqueForest('r8e2b9_')
    mapForest(f.kernel)
    let release!: () => void
    const gate = new Promise<void>((resolve) => {
      release = resolve
    })
    stopSpy.mockImplementation(async () => {
      await gate
      return { childSessionId: '', state: 'failed', reason: 'human_aborted' } as never
    })
    fetchMock.mockImplementation(async (url: string | URL) => {
      const u = String(url)
      if (u.includes('/api/session/status')) {
        return okResponse({ data: [f.kernel[f.b], f.kernel[f.c]] })
      }
      return okResponse({ data: { ok: false } })
    })

    const first = mod.stopSessionCascade(f.a)
    // 让第一路确实进入在途（观测动作发生）
    await new Promise((resolve) => setTimeout(resolve, 10))
    const second = mod.stopSessionCascade(f.a)
    release()
    const [r1, r2] = await Promise.all([first, second])

    expect(r1.outcomes.length, '自检：第一路确实产生 outcomes').toBeGreaterThan(0)
    expect(r2.outcomes, '在途复用：第二路必须拿到同一真实 outcomes（旧实现返回空）').toEqual(r1.outcomes)
    expect(r2.children).toEqual(r1.children)
    // 复用而非重跑：两子各停一次（总 2 次），不是 4 次
    expect(stopSpy, '自检：同参复用不重复停链').toHaveBeenCalledTimes(2)
    // 红先证：故意断言「第二路返回空 outcomes」（旧实现形态）——必抛
    expect(() => expect(r2.outcomes).toEqual([])).toThrow()
  })

  it('R8-E2b⑩ 强 scope 不得复用弱级联空 report：await 后补跑强遍（O-11）', async () => {
    const f = buildUniqueForest('r8e2b10_')
    mapForest(f.kernel)
    let releaseStatus!: () => void
    const statusGate = new Promise<void>((resolve) => {
      releaseStatus = resolve
    })
    let statusCalls = 0
    fetchMock.mockImplementation(async (url: string | URL) => {
      const u = String(url)
      if (u.includes('/api/session/status')) {
        statusCalls += 1
        // 第 1 次 = 弱级联（abort 路）的快照：阻塞在途，释放后返回空（模拟 target 已停）。
        if (statusCalls === 1) {
          await statusGate
          return okResponse({ data: [] })
        }
        return okResponse({ data: [] })
      }
      return okResponse({ data: { ok: false } })
    })

    // 弱级联（无 terminal/无 scope，模拟 abort IPC）先进入在途且快照为空。
    const weak = mod.stopSessionCascade(f.a)
    await new Promise((resolve) => setTimeout(resolve, 10))
    // 强级联（subtree 终止）带着停止前冻结面到达。
    const strong = mod.stopSessionCascade(f.a, undefined, {
      frozenDescendants: [
        { cherryId: f.b, kernelSessionId: f.kernel[f.b] },
        { cherryId: f.c, kernelSessionId: f.kernel[f.c] }
      ],
      preBusyKernelIds: new Set([f.kernel[f.b], f.kernel[f.c]]),
      actorSessionId: f.root,
      targetKernelSessionId: f.kernel[f.a]
    })
    releaseStatus()
    const [weakReport, strongReport] = await Promise.all([weak, strong])

    expect(weakReport.outcomes, '自检：弱级联确实为空（复用它必然漏停）').toEqual([])
    expect(strongReport.children, '强 scope 必须补跑自己的停止面').toEqual(
      expect.arrayContaining([f.kernel[f.b], f.kernel[f.c]])
    )
    expect(strongReport.outcomes.length, '强 scope report 必须含确证 outcomes').toBeGreaterThanOrEqual(2)
    // 红先证：故意断言「强 scope 复用弱空 report」——必抛
    expect(() => expect(strongReport.outcomes).toEqual([])).toThrow()
  })
})

// F21 R18 lane J2：subagent-finish 映射补键（childKernelSessionId 条件透传）——先红后绿资产。
//
// 变更文档：.trae/documents/20261012_模块8_R18委派卡丢帧链修复.md §2.2。
// 发端：D4 §二-B——桥侧 finish 帧 `childSessionId`（凡携带者）= **核会话 id**（spawn 句柄；
//   report_submission_execution :1779 / 任务合成器 :179），主进程 mapSubagentFinish 此前
//   对该键**整键丢弃** ⇒ 渲染层配对单腿依赖 ref（乱序即丢帧）。
// 口径：透传为 `childKernelSessionId`（与 F20 C2 subagent-terminal 帧命名惯例同构：
//   childSessionId=cherry 寻址 / childKernelSessionId=核 id 审计），**条件透传**（缺键零增量）。
//
// 红先证（I8）：M1/M3 = 修前 rawValue.childKernelSessionId undefined（断言在场 → FAIL）；
//   M2 = 零增量守卫（缺键不得产出该字段——修前修后同绿）。
import { describe, expect, it, vi } from 'vitest'

vi.mock('@main/apiServer/utils', () => ({
  getAvailableProviders: vi.fn(() => [])
}))

vi.mock('@main/services/OpenCodeKernelManager', () => ({
  openCodeKernelManager: { ensureReady: vi.fn() },
  buildKernelProviderConfig: vi.fn(() => ({ key: 'mock-provider', config: { models: {} } }))
}))

vi.mock('../SessionService', () => ({
  sessionService: {
    getKernelSessionMapping: vi.fn()
  }
}))

type KernelEvent = Record<string, any>

async function loadMapper(): Promise<(event: KernelEvent) => KernelEvent | null> {
  const mod = await import('../EurekaAgentService')
  return mod.mapToTextStreamPart as unknown as (event: KernelEvent) => KernelEvent | null
}

describe('R18 J2-2：subagent-finish 核 id 条件透传', () => {
  it('M1 红→绿：桥侧 finish（childSessionId=核 id）⇒ rawValue.childKernelSessionId 在场，其余字段不变', async () => {
    const map = await loadMapper()
    const chunk = map({
      type: 'subagent-finish',
      ref: 'S2:步1',
      childSessionId: 'ses_kernel_j2_1',
      parentSessionId: 'ses_parent_1',
      anchorPath: '.anchors/S2_步1.json',
      status: '已闭合',
      decision: 'ok'
    })
    expect(chunk).not.toBeNull()
    expect(chunk!.type).toBe('raw')
    const raw = (chunk as any).rawValue
    expect(raw.type).toBe('subagent-finish')
    // 红锚（修复前）：childKernelSessionId undefined（键被整键丢弃）
    expect(raw.childKernelSessionId).toBe('ses_kernel_j2_1')
    // add-only 自证：既有字段逐字段不变
    expect(raw.ref).toBe('S2:步1')
    expect(raw.anchorPath).toBe('.anchors/S2_步1.json')
    expect(raw.status).toBe('已闭合')
    expect(raw.decision).toBe('ok')
    // 键空间纪律：核 id 不得混入 cherry 主键字段
    expect(raw.childSessionId).toBeUndefined()
  })

  it('M2 零增量守卫：缺 childSessionId 的 finish ⇒ rawValue 不含 childKernelSessionId 键（既有断言兼容）', async () => {
    const map = await loadMapper()
    const chunk = map({ type: 'subagent-finish', sessionID: 'ses-fb', ref: 'S2:步2', status: '已闭合' })
    expect(chunk).not.toBeNull()
    const raw = (chunk as any).rawValue
    expect('childKernelSessionId' in raw).toBe(false)
    expect(raw.ref).toBe('S2:步2')
    expect(raw.status).toBe('已闭合')
  })

  it('M3 双层回退：v2 envelope（data.*）形态的 finish ⇒ 同样透传核 id', async () => {
    const map = await loadMapper()
    const chunk = map({
      type: 'subagent-finish',
      data: { childSessionId: 'ses_kernel_env', ref: 'task_x' }
    })
    expect(chunk).not.toBeNull()
    const raw = (chunk as any).rawValue
    expect(raw.childKernelSessionId).toBe('ses_kernel_env')
    expect(raw.ref).toBe('task_x')
  })

  it('M4 A/C 1.1.0：correction/cause/parentSessionId 必须透传（晚到 cause 不得被 mapper 丢弃）', async () => {
    const map = await loadMapper()
    const chunk = map({
      type: 'subagent-finish',
      ref: 'task_child_late',
      childSessionId: 'ses_child_late',
      parentSessionId: 'ses_parent_late',
      status: 'failed',
      correction: true,
      cause: { reason: 'interrupted', source: 'arbiter', sessionId: 'ses_parent_late' }
    })
    expect(chunk).not.toBeNull()
    const raw = (chunk as any).rawValue
    expect(raw.correction).toBe(true)
    expect(raw.cause).toEqual({ reason: 'interrupted', source: 'arbiter', sessionId: 'ses_parent_late' })
    expect(raw.parentSessionId).toBe('ses_parent_late')
  })
})

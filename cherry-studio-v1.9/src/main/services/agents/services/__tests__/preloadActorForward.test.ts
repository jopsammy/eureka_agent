// f14 SB4b / O1 修复：preload 封装 actor 透传（真实 preload 模块入口；红先证 I8）
//
// 变更文档：.trae/documents/20261001_模块0_越权闸门actor端到端接线.md
// 依据：GN-004 ledger/F14a_46 O1（preload/index.ts:684-696 只传 { sessionId }，丢弃 actor）。
//
// 器械：真实 import `src/preload/index.ts`，以 contextBridge mock 捕获暴露的 `api` 对象
//   （无需导出 api——暴露面即真实消费面）。断言 invoke 载荷含 actorSessionId（向后兼容：缺省不传）。
//
// 红主断言（修前红）：三封装忽略 actorSessionId 入参 ⇒ invoke 载荷无 actorSessionId。

import { beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  invoke: vi.fn(),
  on: vi.fn(),
  off: vi.fn(),
  send: vi.fn(),
  exposed: {} as Record<string, unknown>,
  expose: vi.fn((key: string, value: unknown) => {
    hoisted.exposed[key] = value
  })
}))

vi.mock('electron', () => ({
  __esModule: true,
  ipcRenderer: { invoke: hoisted.invoke, on: hoisted.on, off: hoisted.off, send: hoisted.send },
  contextBridge: { exposeInMainWorld: hoisted.expose },
  shell: {},
  webUtils: {}
}))

// `@electron-toolkit/preload` 被 externalize：其内部 `import ... from 'electron'` 走原生 import
// 会绕过 vi.mock 拦截 → 真 electron（CJS）被静态链接 ⇒ Named export 报错。桩掉即切断。
vi.mock('@electron-toolkit/preload', () => ({ electronAPI: {} }))

import { IpcChannel } from '@shared/IpcChannel'

type PreloadApi = {
  agentSessionStream: {
    getGovernanceChildStatus: (sessionId: string, actorSessionId?: string) => Promise<unknown>
    interruptGovernanceChild: (sessionId: string, actorSessionId?: string) => Promise<unknown>
    getGovernanceChildLifecycle: (sessionId: string, actorSessionId?: string) => Promise<unknown>
    // f27 WP-D（2026-10-17）：集群树动作面（通道字面 = 就地常量，跨文件与主进程同字符串钉死）
    clusterTerminateNode: (sessionId: string, scope: 'node' | 'subtree', actorSessionId?: string) => Promise<unknown>
    clusterSendParentMessage: (parentSessionId: string, text: string, actorSessionId?: string) => Promise<unknown>
    // B6（f27 追加批）：subagent.arbitration 主进程 → 渲染层订阅（返回退订函数）
    onArbitration: (callback: (payload: Record<string, unknown>) => void) => () => void
  }
}

async function loadApi(): Promise<PreloadApi> {
  ;(process as unknown as { contextIsolated: boolean }).contextIsolated = true
  vi.resetModules()
  hoisted.exposed = {}
  await import('../../../../../preload/index')
  return hoisted.exposed.api as PreloadApi
}

describe('preload actor 透传（§5.5 产品链路入口）', () => {
  let api: PreloadApi

  beforeEach(async () => {
    hoisted.invoke.mockReset().mockResolvedValue({ ok: true })
    api = await loadApi()
  })

  it('getGovernanceChildStatus 透传 { sessionId, actorSessionId }', async () => {
    await api.agentSessionStream.getGovernanceChildStatus('child-1', 'root-sess')
    expect(hoisted.invoke).toHaveBeenCalledWith(IpcChannel.AgentSessionStream_GetGovernanceChildStatus, {
      sessionId: 'child-1',
      actorSessionId: 'root-sess'
    })
  })

  it('interruptGovernanceChild 透传 { sessionId, actorSessionId }', async () => {
    await api.agentSessionStream.interruptGovernanceChild('child-1', 'root-sess')
    expect(hoisted.invoke).toHaveBeenCalledWith(IpcChannel.AgentSessionStream_InterruptGovernanceChild, {
      sessionId: 'child-1',
      actorSessionId: 'root-sess'
    })
  })

  it('getGovernanceChildLifecycle 透传 { sessionId, actorSessionId }', async () => {
    await api.agentSessionStream.getGovernanceChildLifecycle('child-1', 'root-sess')
    expect(hoisted.invoke).toHaveBeenCalledWith(IpcChannel.AgentSessionStream_GetGovernanceChildLifecycle, {
      sessionId: 'child-1',
      actorSessionId: 'root-sess'
    })
  })

  it('向后兼容：缺省 actor 时载荷为 { sessionId }（形状不变）', async () => {
    await api.agentSessionStream.getGovernanceChildStatus('child-1')
    expect(hoisted.invoke).toHaveBeenCalledWith(IpcChannel.AgentSessionStream_GetGovernanceChildStatus, {
      sessionId: 'child-1'
    })
  })
})

// ---- f27 WP-D（2026-10-17，变更档 20261017_模块0_f27WP-D终止与上级留言.md）---------------
// 集群树动作面新方法透传：通道字面（就地常量——跨文件与主进程 sessionStreamIpc.ts 同字符串，
// 本组即该「双就地」风险的钉死测试）+ 载荷形状（C3 冻结 `{sessionId, scope}`(+actor) /
// `{parentSessionId, text, actorSessionId}`）。
describe('f27 WP-D preload：clusterTerminateNode / clusterSendParentMessage 透传', () => {
  let api: PreloadApi

  beforeEach(async () => {
    hoisted.invoke.mockReset().mockResolvedValue({ ok: true })
    api = await loadApi()
  })

  it('clusterTerminateNode ⇒ 通道字面 + {sessionId, scope, actorSessionId}', async () => {
    await api.agentSessionStream.clusterTerminateNode('d2', 'subtree', 'main')
    expect(hoisted.invoke).toHaveBeenCalledWith('agent-session-stream:cluster-terminate', {
      sessionId: 'd2',
      scope: 'subtree',
      actorSessionId: 'main'
    })
  })

  it('clusterSendParentMessage ⇒ 通道字面 + {parentSessionId, text, actorSessionId}', async () => {
    await api.agentSessionStream.clusterSendParentMessage('d1', 'note', 'main')
    expect(hoisted.invoke).toHaveBeenCalledWith('agent-session-stream:cluster-send-parent-message', {
      parentSessionId: 'd1',
      text: 'note',
      actorSessionId: 'main'
    })
  })
})

// ---- B6（f27 追加批）：subagent.arbitration 主进程 → 渲染层订阅通道 ----------------
describe('B6 preload：onArbitration 订阅 / 透传 / 退订', () => {
  let api: PreloadApi

  beforeEach(async () => {
    hoisted.on.mockReset()
    hoisted.off.mockReset()
    api = await loadApi()
  })

  it('onArbitration → 订阅 AgentSessionStream_Arbitration 并透传载荷', () => {
    const callback = vi.fn()
    const unsubscribe = api.agentSessionStream.onArbitration(callback)

    expect(hoisted.on).toHaveBeenCalledWith(IpcChannel.AgentSessionStream_Arbitration, expect.any(Function))
    const listener = hoisted.on.mock.calls[0][1] as (event: unknown, payload: Record<string, unknown>) => void
    const payload = { sessionId: 'cherry_child', status: 'arbitrating', revision: 2, atMs: 2000 }
    listener({}, payload)
    expect(callback).toHaveBeenCalledWith(payload)

    unsubscribe()
    expect(hoisted.off).toHaveBeenCalledWith(IpcChannel.AgentSessionStream_Arbitration, listener)
  })
})

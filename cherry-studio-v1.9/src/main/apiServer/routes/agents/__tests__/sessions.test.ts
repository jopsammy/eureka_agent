// S4.5 T10.5 P4-1（2026-09-02）：deleteSession → relay 注销接线挂点测试。
// 变更文档：.trae/documents/20260902_模块0_P4进程内存态恢复语义.md §2.1。
// 冻结条款：20260831_模块0_四端幂等性设计勘察与增强方案.md §二 P4（H1 幽灵父）。
// 红锚（修复前）：deleteSession 链路不通知 relay——unregisterByCherryId 0 次调用。
// 绿（修复后）：DB 删除成功后注销 relay 条目；删除失败/会话不存在路径不注销。
// 2026-12-14（W 修复）：D2 附件接线 / D3 远端备份 deps / D4b 级联 id / D9 并发幂等。
import type { Response } from 'express'
import { beforeEach, describe, expect, it, vi } from 'vitest'

const hoisted = vi.hoisted(() => ({
  unregisterByCherryId: vi.fn(() => true),
  deleteSession: vi.fn(),
  deleteSessionWithDetails: vi.fn(),
  getSession: vi.fn(),
  listSessions: vi.fn(),
  createSession: vi.fn(),
  resolveSessionDeleteTarget: vi.fn(),
  reorderSessions: vi.fn(),
  purgeBackups: vi.fn().mockResolvedValue({ deleted: 0, failed: [] }),
  filesDeleteFilesBestEffort: vi.fn().mockResolvedValue({ deleted: [], residual: [] }),
  resolveBridgeBaseUrl: vi.fn(() => 'http://127.0.0.1:8770'),
  eurekaLocalFetch: vi.fn(),
  loggerWarn: vi.fn(),
  // F21 R17 D5：建行成功 → 列表变更广播（列表刷新联动）
  broadcastSessionsListChanged: vi.fn()
}))

vi.mock('@main/services/agents', () => ({
  sessionService: {
    deleteSession: hoisted.deleteSession,
    deleteSessionWithDetails: hoisted.deleteSessionWithDetails,
    getSession: hoisted.getSession,
    listSessions: hoisted.listSessions,
    createSession: hoisted.createSession,
    resolveSessionDeleteTarget: hoisted.resolveSessionDeleteTarget,
    reorderSessions: hoisted.reorderSessions
  },
  AgentModelValidationError: class AgentModelValidationError extends Error {}
}))

vi.mock('@main/apiServer/portSpectrum', () => ({
  resolveBridgeBaseUrl: hoisted.resolveBridgeBaseUrl
}))

vi.mock('@main/services/eurekaLocalFetch', () => ({
  eurekaLocalFetch: hoisted.eurekaLocalFetch
}))

vi.mock('@main/services/agents/services/EurekaAgentService', () => ({
  sessionRelay: {
    unregisterByCherryId: hoisted.unregisterByCherryId
  }
}))

// F21 R17 D5（2026-10-11）：handlers/sessions 新增列表变更广播导入面（轻量替身，
// 避免拉入 WindowService/electron 链——channel 文件旁路替身先例 = ChannelMessageHandler.test）。
vi.mock('@main/services/agents/services/channels/sessionStreamIpc', () => ({
  broadcastSessionsListChanged: hoisted.broadcastSessionsListChanged
}))

vi.mock('@logger', () => ({
  loggerService: {
    withContext: vi.fn(() => ({
      debug: vi.fn(),
      info: vi.fn(),
      warn: hoisted.loggerWarn,
      error: vi.fn()
    }))
  }
}))

import {
  __setBackupPurgeForTest,
  __setFilesServiceForTest,
  createSession,
  deleteSession,
  reorderSessions
} from '../handlers/sessions'

function makeRes() {
  const json = vi.fn()
  const send = vi.fn()
  const status = vi.fn(() => ({ json, send }))
  return { res: { status, json, send } as unknown as Response, json, status, send }
}

const DETAILS_SINGLE = { deleted: true, localIds: ['session-1'], kernelIds: [] }

beforeEach(() => {
  vi.clearAllMocks()
  __setBackupPurgeForTest(hoisted.purgeBackups)
  __setFilesServiceForTest(() => ({ deleteFilesBestEffort: hoisted.filesDeleteFilesBestEffort }))
})

describe('P4-1 deleteSession → relay 注销接线', () => {
  it('删除成功后注销 relay 条目（unregisterByCherryId 以 sessionId 调用）', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue({
      localExists: true,
      agentSessionId: null,
      workspaceKey: null
    })
    hoisted.deleteSessionWithDetails.mockResolvedValue(DETAILS_SINGLE)
    hoisted.listSessions.mockResolvedValue({ total: 1 })
    const { res, status, send } = makeRes()

    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'session-1' } } as never, res)

    expect(status).not.toHaveBeenCalledWith(404)
    expect(status).toHaveBeenCalledWith(204)
    expect(send).toHaveBeenCalled()
    // 红锚（修复前红）：deleteSession 链路无 relay 通知——0 次调用
    expect(hoisted.unregisterByCherryId).toHaveBeenCalledTimes(1)
    expect(hoisted.unregisterByCherryId).toHaveBeenCalledWith('session-1')
  })

  it('会话不存在（本地无行且无核 id → 404）不注销', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue({
      localExists: false,
      agentSessionId: null,
      workspaceKey: null
    })
    const { res } = makeRes()
    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'missing' } } as never, res)
    expect(hoisted.unregisterByCherryId).not.toHaveBeenCalled()
  })
})

describe('W 叶 kernel-first 会话硬删', () => {
  it('桥 200 already_absent:true → 继续本地删（ND5）', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue({
      localExists: true,
      agentSessionId: 'ses_k',
      workspaceKey: null
    })
    hoisted.eurekaLocalFetch.mockResolvedValue({
      ok: true,
      status: 200,
      text: async () => JSON.stringify({ data: { already_absent: true, attachments: [], purged: [] } })
    })
    hoisted.deleteSessionWithDetails.mockResolvedValue({ ...DETAILS_SINGLE, kernelIds: ['ses_k'] })
    hoisted.listSessions.mockResolvedValue({ total: 1 })
    const { res, status } = makeRes()

    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'session-1' } } as never, res)

    expect(hoisted.eurekaLocalFetch).toHaveBeenCalledWith(
      'http://127.0.0.1:8770/api/session/ses_k',
      expect.objectContaining({ method: 'DELETE' })
    )
    expect(hoisted.deleteSessionWithDetails).toHaveBeenCalledWith('agent-1', 'session-1')
    expect(status).toHaveBeenCalledWith(204)
  })

  it('桥 404 无 body → 阻断、deleteSessionWithDetails 未调用（ND5）', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue({
      localExists: true,
      agentSessionId: 'ses_k',
      workspaceKey: null
    })
    hoisted.eurekaLocalFetch.mockResolvedValue({ ok: false, status: 404, text: async () => '' })
    const { res, status } = makeRes()

    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'session-1' } } as never, res)

    expect(hoisted.deleteSessionWithDetails).not.toHaveBeenCalled()
    expect(hoisted.unregisterByCherryId).not.toHaveBeenCalled()
    expect(hoisted.purgeBackups).not.toHaveBeenCalled()
    // 404（无 already_absent）= 路由/上游异常，handler 归为 502 阻断。
    expect(status).toHaveBeenCalledWith(502)
  })

  it('桥 404 body already_absent:true → 视为成功，继续本地删（ND5）', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue({
      localExists: true,
      agentSessionId: 'ses_k',
      workspaceKey: null
    })
    hoisted.eurekaLocalFetch.mockResolvedValue({
      ok: false,
      status: 404,
      text: async () => JSON.stringify({ already_absent: true })
    })
    hoisted.deleteSessionWithDetails.mockResolvedValue({ ...DETAILS_SINGLE, kernelIds: ['ses_k'] })
    hoisted.listSessions.mockResolvedValue({ total: 1 })
    const { res, status } = makeRes()

    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'session-1' } } as never, res)

    expect(hoisted.deleteSessionWithDetails).toHaveBeenCalledWith('agent-1', 'session-1')
    expect(status).toHaveBeenCalledWith(204)
  })

  it('核 409 含 partial → 阻断不动本地且 log partial 细节（ND1）', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue({
      localExists: true,
      agentSessionId: 'ses_k',
      workspaceKey: null
    })
    hoisted.eurekaLocalFetch.mockResolvedValue({
      ok: false,
      status: 409,
      text: async () =>
        JSON.stringify({
          ok: false,
          partial: true,
          purged: ['ses_child'],
          failed_session_id: 'ses_child',
          removed_events: 7,
          error: {
            code: 'EUREKA_PURGE_PARTIAL',
            message: 'partial purge',
            details: { partial: true, purged: ['ses_child'], failed_session_id: 'ses_child', removed_events: 7 }
          }
        })
    })
    const { res, status } = makeRes()

    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'session-1' } } as never, res)

    expect(hoisted.eurekaLocalFetch).toHaveBeenCalledTimes(1)
    expect(hoisted.deleteSessionWithDetails).not.toHaveBeenCalled()
    expect(hoisted.unregisterByCherryId).not.toHaveBeenCalled()
    expect(hoisted.purgeBackups).not.toHaveBeenCalled()
    expect(status).toHaveBeenCalledWith(409)
    const blocked = hoisted.loggerWarn.mock.calls.find(
      (call) => call[0] === 'Session delete blocked by kernel'
    )
    expect(blocked?.[1]).toMatchObject({
      partial: true,
      purged: ['ses_child'],
      failed_session_id: 'ses_child',
      removed_events: 7
    })
  })

  it('归档会话（核 id 缺失）→ 跳核、删本地、登记残差', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue({
      localExists: true,
      agentSessionId: null,
      workspaceKey: null
    })
    hoisted.deleteSessionWithDetails.mockResolvedValue(DETAILS_SINGLE)
    hoisted.listSessions.mockResolvedValue({ total: 1 })
    const { res, status } = makeRes()

    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'session-archived' } } as never, res)

    expect(hoisted.eurekaLocalFetch).not.toHaveBeenCalled()
    expect(hoisted.deleteSessionWithDetails).toHaveBeenCalledWith('agent-1', 'session-archived')
    expect(status).toHaveBeenCalledWith(204)
  })
})

describe('D2 附件接线（核响应 attachments → EurekaFilesService best-effort）', () => {
  it('200 body 含 attachments → deleteFilesBestEffort 被调（不阻断）', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue({
      localExists: true,
      agentSessionId: 'ses_k',
      workspaceKey: null
    })
    hoisted.eurekaLocalFetch.mockResolvedValue({
      ok: true,
      status: 200,
      text: async () => JSON.stringify({ data: { purged: ['ses_k'], attachments: ['file_1', 'file_2'] } })
    })
    hoisted.deleteSessionWithDetails.mockResolvedValue({ ...DETAILS_SINGLE, kernelIds: ['ses_k'] })
    hoisted.listSessions.mockResolvedValue({ total: 1 })
    const { res, status } = makeRes()

    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'session-1' } } as never, res)

    expect(hoisted.filesDeleteFilesBestEffort).toHaveBeenCalledWith(['file_1', 'file_2'])
    expect(status).toHaveBeenCalledWith(204)
  })

  it('204 无 body → 不调附件删除', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue({
      localExists: true,
      agentSessionId: 'ses_k',
      workspaceKey: null
    })
    hoisted.eurekaLocalFetch.mockResolvedValue({ ok: true, status: 204 })
    hoisted.deleteSessionWithDetails.mockResolvedValue({ ...DETAILS_SINGLE, kernelIds: ['ses_k'] })
    hoisted.listSessions.mockResolvedValue({ total: 1 })
    const { res, status } = makeRes()

    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'session-1' } } as never, res)

    expect(hoisted.filesDeleteFilesBestEffort).not.toHaveBeenCalled()
    expect(status).toHaveBeenCalledWith(204)
  })

  it('200 空体 → 空数组、不调附件删除', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue({
      localExists: true,
      agentSessionId: 'ses_k',
      workspaceKey: null
    })
    hoisted.eurekaLocalFetch.mockResolvedValue({ ok: true, status: 200, text: async () => '' })
    hoisted.deleteSessionWithDetails.mockResolvedValue({ ...DETAILS_SINGLE, kernelIds: ['ses_k'] })
    hoisted.listSessions.mockResolvedValue({ total: 1 })
    const { res, status } = makeRes()

    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'session-1' } } as never, res)

    expect(hoisted.filesDeleteFilesBestEffort).not.toHaveBeenCalled()
    expect(status).toHaveBeenCalledWith(204)
  })

  it('附件删除失败 → 仍返回 204（residual 不阻断）', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue({
      localExists: true,
      agentSessionId: 'ses_k',
      workspaceKey: null
    })
    hoisted.eurekaLocalFetch.mockResolvedValue({
      ok: true,
      status: 200,
      text: async () => JSON.stringify({ data: { attachments: ['file_x'] } })
    })
    hoisted.filesDeleteFilesBestEffort.mockRejectedValue(new Error('files upstream down'))
    hoisted.deleteSessionWithDetails.mockResolvedValue({ ...DETAILS_SINGLE, kernelIds: ['ses_k'] })
    hoisted.listSessions.mockResolvedValue({ total: 1 })
    const { res, status } = makeRes()

    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'session-1' } } as never, res)

    expect(hoisted.filesDeleteFilesBestEffort).toHaveBeenCalledWith(['file_x'])
    expect(status).toHaveBeenCalledWith(204)
  })
})

describe('D3 远端/自选备份 deps（请求体 backup → purgeBackupsForSession deps）', () => {
  const baseTarget = { localExists: true, agentSessionId: 'ses_k', workspaceKey: null }

  it('body.backup 含 webdav/s3/自选目录 → deps 正确构造', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue(baseTarget)
    hoisted.eurekaLocalFetch.mockResolvedValue({ ok: true, status: 204 })
    hoisted.deleteSessionWithDetails.mockResolvedValue({ ...DETAILS_SINGLE, kernelIds: ['ses_k'] })
    hoisted.listSessions.mockResolvedValue({ total: 1 })
    const { res } = makeRes()

    const body = {
      backup: {
        localBackupDir: 'D:/custom-backup',
        webdav: { webdavHost: 'https://dav.example', webdavUser: 'u', webdavPass: 'p', webdavPath: '/x' },
        s3: {
          endpoint: 'https://s3.example',
          region: 'r',
          bucket: 'b',
          accessKeyId: 'a',
          secretAccessKey: 's',
          skipBackupFile: false,
          autoSync: false,
          syncInterval: 0,
          maxBackups: 0
        }
      }
    }

    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'session-1' }, body } as never, res)

    const deps = hoisted.purgeBackups.mock.calls[0][2]
    expect(deps.localBackupDirs).toContain('D:/custom-backup')
    expect(deps.webdavConfigs).toEqual([expect.objectContaining({ webdavHost: 'https://dav.example' })])
    expect(deps.s3Configs).toEqual([expect.objectContaining({ endpoint: 'https://s3.example', bucket: 'b' })])
  })

  it('无 body → 只默认本地目录（webdav/s3 缺省）', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue(baseTarget)
    hoisted.eurekaLocalFetch.mockResolvedValue({ ok: true, status: 204 })
    hoisted.deleteSessionWithDetails.mockResolvedValue({ ...DETAILS_SINGLE, kernelIds: ['ses_k'] })
    hoisted.listSessions.mockResolvedValue({ total: 1 })
    const { res } = makeRes()

    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'session-1' } } as never, res)

    const deps = hoisted.purgeBackups.mock.calls[0][2]
    expect(Array.isArray(deps.localBackupDirs)).toBe(true)
    expect(deps.localBackupDirs.length).toBe(1)
    expect(deps.webdavConfigs).toBeUndefined()
    expect(deps.s3Configs).toBeUndefined()
  })
})

describe('D4b 备份级联 id + D9 并发删除幂等', () => {
  it('父+子多 id → purgeBackups 收到 sessionIds/agentSessionIds 数组', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue({
      localExists: true,
      agentSessionId: 'ses_root',
      workspaceKey: null
    })
    hoisted.eurekaLocalFetch.mockResolvedValue({ ok: true, status: 204 })
    hoisted.deleteSessionWithDetails.mockResolvedValue({
      deleted: true,
      localIds: ['session-root', 'session-child'],
      kernelIds: ['ses_root', 'ses_child']
    })
    hoisted.listSessions.mockResolvedValue({ total: 1 })
    const { res } = makeRes()

    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'session-root' } } as never, res)

    expect(hoisted.purgeBackups).toHaveBeenCalledWith(
      'session-root',
      'ses_root',
      expect.objectContaining({
        sessionIds: ['session-root', 'session-child'],
        agentSessionIds: ['ses_root', 'ses_child']
      })
    )
  })

  it('本地行已被并发删除（details.deleted=false）→ 204 幂等成功（不 404）', async () => {
    hoisted.resolveSessionDeleteTarget.mockResolvedValue({
      localExists: true,
      agentSessionId: null,
      workspaceKey: null
    })
    hoisted.deleteSessionWithDetails.mockResolvedValue({ deleted: false, localIds: [], kernelIds: [] })
    hoisted.listSessions.mockResolvedValue({ total: 1 })
    const { res, status } = makeRes()

    await deleteSession({ params: { agentId: 'agent-1', sessionId: 'session-1' } } as never, res)

    expect(status).not.toHaveBeenCalledWith(404)
    expect(status).toHaveBeenCalledWith(204)
    expect(hoisted.unregisterByCherryId).toHaveBeenCalledWith('session-1')
  })
})

// F21 R17 D5（2026-10-11）：GUI 建行 → 列表变更广播（列表事件驱动刷新，缺口①-1b 主进侧接线）。
describe('F21 R17 D5：建行成功 → 列表变更广播', () => {
  it('创建成功（201）⇒ broadcastSessionsListChanged(agentId)（定向刷新）', async () => {
    hoisted.createSession.mockResolvedValue({ id: 'session-d5', agent_id: 'agent-1' })
    const { res, status } = makeRes()

    await createSession({ params: { agentId: 'agent-1' }, body: {} } as never, res)

    expect(status).toHaveBeenCalledWith(201)
    expect(
      hoisted.broadcastSessionsListChanged,
      '建行成功必须广播列表变更（修前：创建无事件面 ⇒ 列表不刷新）'
    ).toHaveBeenCalledWith('agent-1')
  })

  it('创建失败 ⇒ 不广播（失败关闭，不误报可刷新）', async () => {
    hoisted.createSession.mockRejectedValue(new Error('boom'))
    const { res, status } = makeRes()

    await createSession({ params: { agentId: 'agent-1' }, body: {} } as never, res)

    expect(status).toHaveBeenCalledWith(500)
    expect(hoisted.broadcastSessionsListChanged).not.toHaveBeenCalled()
  })
})

// 2026-12-17 二次修复：reorder handler 可选 workspace_key 透传（缺省/非法值忽略，兼容旧客户端）。
describe('2026-12-17 二次修复：reorderSessions workspace_key 可选透传', () => {
  it('body 带非空 workspace_key ⇒ 透传给 sessionService.reorderSessions', async () => {
    hoisted.reorderSessions.mockResolvedValue(undefined)
    const { res, json } = makeRes()

    await reorderSessions(
      { params: { agentId: 'agent-1' }, body: { ordered_ids: ['s1', 's2'], workspace_key: 'D:/RepoA' } } as never,
      res
    )

    expect(hoisted.reorderSessions).toHaveBeenCalledWith('agent-1', ['s1', 's2'], 'D:/RepoA')
    expect(json).toHaveBeenCalledWith({ success: true })
  })

  it('缺省 workspace_key ⇒ 第三参 undefined（服务端按本地会话派生，向后兼容）', async () => {
    hoisted.reorderSessions.mockResolvedValue(undefined)
    const { res } = makeRes()

    await reorderSessions({ params: { agentId: 'agent-1' }, body: { ordered_ids: ['s1'] } } as never, res)

    expect(hoisted.reorderSessions).toHaveBeenCalledWith('agent-1', ['s1'], undefined)
  })

  it('workspace_key 非字符串/空串 ⇒ 忽略为 undefined', async () => {
    hoisted.reorderSessions.mockResolvedValue(undefined)
    const { res } = makeRes()

    await reorderSessions(
      { params: { agentId: 'agent-1' }, body: { ordered_ids: ['s1'], workspace_key: '   ' } } as never,
      res
    )
    await reorderSessions(
      { params: { agentId: 'agent-1' }, body: { ordered_ids: ['s1'], workspace_key: 123 } } as never,
      res
    )

    expect(hoisted.reorderSessions).toHaveBeenNthCalledWith(1, 'agent-1', ['s1'], undefined)
    expect(hoisted.reorderSessions).toHaveBeenNthCalledWith(2, 'agent-1', ['s1'], undefined)
  })

  it('ordered_ids 非法 ⇒ 400 且不调用 service', async () => {
    const { res, status } = makeRes()

    await reorderSessions(
      { params: { agentId: 'agent-1' }, body: { ordered_ids: [], workspace_key: 'D:/RepoA' } } as never,
      res
    )

    expect(status).toHaveBeenCalledWith(400)
    expect(hoisted.reorderSessions).not.toHaveBeenCalled()
  })
})

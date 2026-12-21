/**
 * EurekaFilesService best-effort 删除单测（B2）。
 *
 * 覆盖 checklist §四 / C10：失败 residual 不阻断、永不抛出；
 * 批量删除收集成功与 residual；坏入参（空 id）也走 residual。
 */
import { describe, expect, it, vi } from 'vitest'

import { EurekaFilesService, type EurekaFilesServiceDeps } from '../EurekaFilesService'

type FetchLike = typeof fetch

function makeService(fetchImpl: FetchLike): EurekaFilesService {
  const deps: EurekaFilesServiceDeps = {
    resolveBaseUrl: () => 'http://bridge.local',
    fetchImpl
  }
  return new EurekaFilesService(deps)
}

function response(status: number, body: unknown): Response {
  const text = JSON.stringify(body)
  return {
    ok: status >= 200 && status < 300,
    status,
    text: async () => text
  } as unknown as Response
}

describe('EurekaFilesService.deleteFileBestEffort', () => {
  it('成功删除 → ok=true、无 residual', async () => {
    const fetchImpl = vi.fn(async () => response(200, { id: 'f1', deleted: true })) as unknown as FetchLike
    const service = makeService(fetchImpl)

    const outcome = await service.deleteFileBestEffort('f1')

    expect(outcome).toEqual({ fileId: 'f1', ok: true })
  })

  it('上游 500 → ok=false、带 residual（不抛出）', async () => {
    const fetchImpl = vi.fn(async () =>
      response(500, { error: { code: 'files_upstream_error', message: 'boom' } })
    ) as unknown as FetchLike
    const service = makeService(fetchImpl)

    const outcome = await service.deleteFileBestEffort('f2')

    expect(outcome.ok).toBe(false)
    expect(outcome.fileId).toBe('f2')
    expect(outcome.residual).toMatchObject({ code: 'files_upstream_error', message: 'boom' })
  })

  it('网络抛错 → ok=false、residual=files_upstream_unreachable（不抛出）', async () => {
    const fetchImpl = vi.fn(async () => {
      throw new Error('network down')
    }) as unknown as FetchLike
    const service = makeService(fetchImpl)

    const outcome = await service.deleteFileBestEffort('f3')

    expect(outcome.ok).toBe(false)
    expect(outcome.residual?.code).toBe('files_upstream_unreachable')
    expect(outcome.residual?.message).toContain('network down')
  })

  it('空 id → residual（bad_request），不发请求', async () => {
    const fetchImpl = vi.fn() as unknown as FetchLike
    const service = makeService(fetchImpl)

    const outcome = await service.deleteFileBestEffort('')

    expect(outcome.ok).toBe(false)
    expect(outcome.residual?.code).toBe('files_bad_request')
    expect(fetchImpl).not.toHaveBeenCalled()
  })
})

describe('EurekaFilesService.deleteFilesBestEffort', () => {
  it('混合成功/失败 → 分别收敛到 deleted 与 residual，且不中断', async () => {
    const outcomes: Record<string, Response> = {
      '/api/files/ok-1': response(200, { id: 'ok-1', deleted: true }),
      '/api/files/bad-1': response(500, { error: { code: 'files_upstream_error', message: 'x' } }),
      '/api/files/ok-2': response(200, { id: 'ok-2', deleted: true })
    }
    const fetchImpl = vi.fn(async (url: string) => {
      const path = url.replace('http://bridge.local', '')
      return outcomes[path] ?? response(404, { error: { code: 'files_not_found', message: 'nf' } })
    }) as unknown as FetchLike
    const service = makeService(fetchImpl)

    const result = await service.deleteFilesBestEffort(['ok-1', 'bad-1', 'ok-2'])

    expect(result.deleted).toEqual(['ok-1', 'ok-2'])
    expect(result.residual).toHaveLength(1)
    expect(result.residual[0].fileId).toBe('bad-1')
    expect(result.residual[0].error.code).toBe('files_upstream_error')
  })

  it('空数组 → 空结果', async () => {
    const fetchImpl = vi.fn() as unknown as FetchLike
    const service = makeService(fetchImpl)

    const result = await service.deleteFilesBestEffort([])

    expect(result).toEqual({ deleted: [], residual: [] })
    expect(fetchImpl).not.toHaveBeenCalled()
  })
})

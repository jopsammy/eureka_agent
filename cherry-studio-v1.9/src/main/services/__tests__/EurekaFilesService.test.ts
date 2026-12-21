/**
 * EurekaFilesService 单测（本地 fake bridge server）。
 *
 * 目的：在不连真实桥/上游的前提下钉死客户端契约——
 * - multipart 字段顺序 `purpose` 先于 `file`、带 Content-Length、不带 Authorization；
 * - 上传前本地校验（缺文件 / 超限不发请求）；
 * - 上游 503 → files_provider_unavailable；超时 → files_timeout；
 * - list/delete 查询参数与路径正确、返回值透传。
 *
 * 说明：`tests/main.setup.ts` 全局 mock 了 node:fs（readFileSync/statSync/existsSync = vi.fn()），
 * 故此处用 `vi.importActual` 取真实 fs，并通过依赖注入传入服务。
 * 注意：默认 fetch = 全局 fetch，真实打到本地 http.createServer，验证线上字节。
 */
import http from 'node:http'

import { afterAll, afterEach, beforeAll, describe, expect, it, vi } from 'vitest'

import { EurekaFilesService, type EurekaFilesServiceDeps } from '../EurekaFilesService'

type RealFs = typeof import('node:fs')
type RealOs = typeof import('node:os')
type RealPath = typeof import('node:path')

let fsActual: RealFs
let osActual: RealOs
let pathActual: RealPath

interface CapturedRequest {
  method: string
  url: string
  headers: http.IncomingHttpHeaders
  body: Buffer
}

interface TestServer {
  url: string
  requests: CapturedRequest[]
  close: () => Promise<void>
}

const openServers: TestServer[] = []
const tempDirs: string[] = []

function sendJson(res: http.ServerResponse, status: number, payload: unknown): void {
  const body = Buffer.from(JSON.stringify(payload))
  res.writeHead(status, { 'Content-Type': 'application/json' })
  res.end(body)
}

async function startServer(
  handler?: (req: http.IncomingMessage, body: Buffer, res: http.ServerResponse) => void
): Promise<TestServer> {
  const requests: CapturedRequest[] = []
  const server = http.createServer((req, res) => {
    const chunks: Buffer[] = []
    req.on('data', (c) => chunks.push(Buffer.from(c)))
    req.on('end', () => {
      const body = Buffer.concat(chunks)
      requests.push({ method: req.method ?? '', url: req.url ?? '', headers: req.headers, body })
      if (handler) {
        handler(req, body, res)
      } else {
        sendJson(res, 200, { object: 'ok' })
      }
    })
  })
  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve))
  const address = server.address()
  const port = typeof address === 'object' && address ? address.port : 0
  const testServer: TestServer = {
    url: `http://127.0.0.1:${port}`,
    requests,
    close: () =>
      new Promise<void>((resolve) => {
        server.closeAllConnections?.()
        server.close(() => resolve())
      })
  }
  openServers.push(testServer)
  return testServer
}

function makeTempFile(name: string, content: string): string {
  const dir = fsActual.mkdtempSync(pathActual.join(osActual.tmpdir(), 'eureka-files-'))
  tempDirs.push(dir)
  const filePath = pathActual.join(dir, name)
  fsActual.writeFileSync(filePath, content, 'utf-8')
  return filePath
}

function makeService(baseUrl: string, overrides: EurekaFilesServiceDeps = {}): EurekaFilesService {
  return new EurekaFilesService({
    resolveBaseUrl: () => baseUrl,
    exists: (p) => fsActual.existsSync(p),
    statFile: (p) => fsActual.statSync(p),
    readFile: (p) => fsActual.readFileSync(p),
    ...overrides
  })
}

beforeAll(async () => {
  fsActual = await vi.importActual<RealFs>('node:fs')
  osActual = await vi.importActual<RealOs>('node:os')
  pathActual = await vi.importActual<RealPath>('node:path')
})

afterEach(async () => {
  while (openServers.length) {
    const s = openServers.pop()
    if (s) await s.close()
  }
  while (tempDirs.length) {
    const dir = tempDirs.pop()
    if (dir) {
      try {
        fsActual.rmSync(dir, { recursive: true, force: true })
      } catch {
        /* best effort */
      }
    }
  }
})

afterAll(() => {
  vi.restoreAllMocks()
})

describe('EurekaFilesService.uploadFile', () => {
  it('multipart: purpose 先于 file、带 Content-Length、无 Authorization、响应对照透传', async () => {
    const filePath = makeTempFile('sample.txt', 'hello-g3a')
    const server = await startServer((_req, _body, res) =>
      sendJson(res, 200, {
        id: 'file-abc',
        object: 'file',
        bytes: 9,
        created_at: 1699999999,
        filename: 'sample.txt',
        purpose: 'user_data'
      })
    )
    const service = makeService(server.url)

    const result = await service.uploadFile({ filePath, purpose: 'user_data' })

    expect(result.ok).toBe(true)
    expect(result.status).toBe(200)
    expect(result.file).toMatchObject({
      id: 'file-abc',
      filename: 'sample.txt',
      bytes: 9,
      purpose: 'user_data',
      created_at: 1699999999
    })

    expect(server.requests).toHaveLength(1)
    const captured = server.requests[0]
    expect(captured.method).toBe('POST')
    expect(captured.url).toBe('/api/files')
    expect(captured.headers.authorization).toBeUndefined()
    expect(String(captured.headers['content-type'])).toMatch(/^multipart\/form-data; boundary=/)
    expect(Number(captured.headers['content-length'])).toBe(captured.body.length)

    const raw = captured.body.toString('utf-8')
    const purposeIdx = raw.indexOf('name="purpose"')
    const fileIdx = raw.indexOf('name="file"')
    expect(purposeIdx).toBeGreaterThanOrEqual(0)
    expect(fileIdx).toBeGreaterThan(purposeIdx)
    expect(raw).toContain('user_data')
    expect(raw).toContain('hello-g3a')
  })

  it('缺文件 → 本地 files_file_not_found 且不发请求', async () => {
    const server = await startServer()
    const service = makeService(server.url, { exists: () => false })

    const result = await service.uploadFile({ filePath: 'C:/definitely/not/here.txt' })

    expect(result.ok).toBe(false)
    expect(result.error?.code).toBe('files_file_not_found')
    expect(server.requests).toHaveLength(0)
  })

  it('本地超限 → 413 files_file_too_large 且不发请求、不读文件', async () => {
    const server = await startServer()
    const readFile = vi.fn(() => Buffer.from('should-not-be-read'))
    const service = makeService(server.url, {
      exists: () => true,
      statFile: () => ({ isFile: () => true, size: 40 * 1024 * 1024 }),
      readFile
    })

    const result = await service.uploadFile({ filePath: '/tmp/huge.txt' })

    expect(result.ok).toBe(false)
    expect(result.status).toBe(413)
    expect(result.error?.code).toBe('files_file_too_large')
    expect(readFile).not.toHaveBeenCalled()
    expect(server.requests).toHaveLength(0)
  })

  it('上游 503 → files_provider_unavailable（含 body code 与裸 503 两种）', async () => {
    const filePath = makeTempFile('sample.txt', 'x')
    const withCode = await startServer((_req, _body, res) =>
      sendJson(res, 503, { error: { code: 'files_provider_unavailable', message: '缺少 key' } })
    )
    const r1 = await makeService(withCode.url).uploadFile({ filePath })
    expect(r1.ok).toBe(false)
    expect(r1.status).toBe(503)
    expect(r1.error?.code).toBe('files_provider_unavailable')
    expect(r1.error?.message).toBe('缺少 key')

    const bare = await startServer((_req, _body, res) => sendJson(res, 503, {}))
    const r2 = await makeService(bare.url).uploadFile({ filePath })
    expect(r2.ok).toBe(false)
    expect(r2.error?.code).toBe('files_provider_unavailable')
  })

  it('超时 → files_timeout（AbortController 短超时注入）', async () => {
    const filePath = makeTempFile('slow.txt', 'slow')
    const server = await startServer(() => {
      /* 故意不响应，等客户端 abort */
    })
    const service = makeService(server.url, { uploadTimeoutMs: 120 })

    const result = await service.uploadFile({ filePath })

    expect(result.ok).toBe(false)
    expect(result.status).toBe(504)
    expect(result.error?.code).toBe('files_timeout')
  })
})

describe('EurekaFilesService.listFiles / deleteFile', () => {
  it('list 透传 after/limit/order/purpose 查询参数并返回 data', async () => {
    const server = await startServer((_req, _body, res) =>
      sendJson(res, 200, { object: 'list', data: [{ id: 'file-x' }], has_more: false })
    )
    const service = makeService(server.url)

    const result = await service.listFiles({ after: 'file-0', limit: 20, order: 'desc', purpose: 'user_data' })

    expect(result.ok).toBe(true)
    expect(result.data).toMatchObject({ object: 'list', has_more: false })
    expect(server.requests).toHaveLength(1)
    const parsed = new URL(server.requests[0].url, 'http://x')
    expect(parsed.pathname).toBe('/api/files')
    expect(parsed.searchParams.get('after')).toBe('file-0')
    expect(parsed.searchParams.get('limit')).toBe('20')
    expect(parsed.searchParams.get('order')).toBe('desc')
    expect(parsed.searchParams.get('purpose')).toBe('user_data')
  })

  it('delete 走 DELETE /api/files/:id 并透传结果', async () => {
    const server = await startServer((_req, _body, res) =>
      sendJson(res, 200, { id: 'file-abc', object: 'file', deleted: true })
    )
    const service = makeService(server.url)

    const result = await service.deleteFile('file-abc')

    expect(result.ok).toBe(true)
    expect(result.data).toMatchObject({ id: 'file-abc', deleted: true })
    expect(server.requests).toHaveLength(1)
    expect(server.requests[0].method).toBe('DELETE')
    expect(new URL(server.requests[0].url, 'http://x').pathname).toBe('/api/files/file-abc')
  })
})

describe('EurekaFilesService.isAvailable', () => {
  it('healthz 200 → true；不可达 → false', async () => {
    const okServer = await startServer((_req, _body, res) => {
      res.writeHead(200, { 'Content-Type': 'text/plain' })
      res.end('ok')
    })
    expect(await makeService(okServer.url).isAvailable()).toBe(true)

    const downService = makeService('http://127.0.0.1:1', { probeTimeoutMs: 200 })
    expect(await downService.isAvailable()).toBe(false)
  })
})

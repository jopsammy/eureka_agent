/**
 * ide-panel:read-file-binary（PDF 浏览二进制通道）主进程单测。
 *
 * 组级契约（冻结）：通道 = 字面量 'ide-panel:read-file-binary'（不复用 IpcChannel）；
 * 请求 { path }（非空）；响应 { dataBase64, mime, stat:{mtimeMs,size}, hash }；
 * 错误码复用 IDE_PANEL_ERRORS（INVALID_PAYLOAD / FILE_TOO_LARGE / NOT_FOUND / IO_ERROR）；
 * 上限 READ_FILE_BINARY_MAX_BYTES = 64MB；hash = MD5(原始 Buffer) hex（与 md5OfContent 同口径）。
 *
 * 器械（与 idePanelIpc.test.ts 同源）：
 * - electron 由 tests/main.setup.ts 全局 mock（ipcMain.handle = vi.fn），经 mock.calls 捕获 handler；
 * - WindowService / chokidar 同 idePanelIpc.test.ts 别名 mock；
 * - node:fs/promises 局部 mock：默认委托真实实现（真文件系统不变），仅把 stat/readFile 包成
 *   vi.fn 以便断言「FILE_TOO_LARGE 时不调用 readFile」并注入超大 size（不落 64MB 真文件）。
 */
import { createHash } from 'node:crypto'
import * as fsPromises from 'node:fs/promises'
import { join } from 'node:path'
import type { IpcMain, IpcMainInvokeEvent } from 'electron'
import { ipcMain } from 'electron'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@main/services/WindowService', () => ({
  windowService: { getMainWindow: vi.fn(() => null) }
}))

vi.mock('chokidar', () => {
  const instance = { on: vi.fn(() => instance), close: vi.fn(() => Promise.resolve()) }
  return { default: { watch: vi.fn(() => instance) } }
})

// node:fs/promises 局部 mock：默认委托真实实现，stat/readFile 包 vi.fn（可断言/可注入）。
vi.mock('node:fs/promises', async (importOriginal) => {
  const actual = await importOriginal<typeof import('node:fs/promises')>()
  return { ...actual, stat: vi.fn(actual.stat), readFile: vi.fn(actual.readFile) }
})

import { IDE_PANEL_ERRORS, READ_FILE_BINARY_MAX_BYTES, idePanelService, registerIdePanelIpc } from '../idePanelIpc'
import { resetGateStateSource, setGateStateSource } from '../gateState'

type Handler = (event: IpcMainInvokeEvent | null, payload: unknown) => unknown

const BINARY_CHANNEL = 'ide-panel:read-file-binary'

function getHandler(channel: string): Handler {
  const calls = vi.mocked((ipcMain as IpcMain).handle).mock.calls
  const found = [...calls].reverse().find(([ch]) => ch === channel)
  if (!found) throw new Error(`handler 未注册: ${channel}`)
  return found[1] as Handler
}

const fakeEvent = null as unknown as IpcMainInvokeEvent
const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

function md5Buffer(buf: Buffer): string {
  return createHash('md5').update(buf).digest('hex')
}

describe('ide-panel:read-file-binary（PDF 浏览二进制通道）', () => {
  let dir: string

  beforeEach(async () => {
    vi.mocked((ipcMain as IpcMain).handle).mockClear()
    vi.mocked(fsPromises.stat).mockClear()
    vi.mocked(fsPromises.readFile).mockClear()
    idePanelService.unwatchAll()
    setGateStateSource(() => Promise.resolve({ available: true, sessions: [] }))
    registerIdePanelIpc()
    dir = await fsPromises.mkdtemp(join(tmpRoot, 'ide-panel-bin-'))
  })

  afterEach(async () => {
    idePanelService.unwatchAll()
    resetGateStateSource()
    await fsPromises.rm(dir, { recursive: true, force: true })
  })

  it('① 正常 pdf → dataBase64 与原始字节一致 + mime=application/pdf + hash=md5(bytes) + stat 透传', async () => {
    const bytes = Buffer.from([0x25, 0x50, 0x44, 0x46, 0x2d, 0x31, 0x2e, 0x37, 0x0a, 0x00, 0xff])
    const file = join(dir, 'doc.pdf')
    await fsPromises.writeFile(file, bytes)

    const result = (await getHandler(BINARY_CHANNEL)(fakeEvent, { path: file })) as {
      dataBase64: string
      mime: string
      stat: { mtimeMs: number; size: number }
      hash: string
    }
    expect(result.dataBase64).toBe(bytes.toString('base64'))
    // 真实临时文件往返：base64 解码后字节必须与原文件字节逐字节相等（二进制保真，非文本有损）。
    expect(Buffer.from(result.dataBase64, 'base64').equals(bytes)).toBe(true)
    expect(result.mime).toBe('application/pdf')
    expect(result.hash).toBe(md5Buffer(bytes))
    expect(result.stat.size).toBe(bytes.length)
    expect(result.stat.mtimeMs).toBeGreaterThan(0)
  })

  it('② 非 pdf 扩展（.BIN，大写）→ application/octet-stream', async () => {
    const file = join(dir, 'payload.BIN')
    await fsPromises.writeFile(file, Buffer.from([1, 2, 3, 4]))

    const result = (await getHandler(BINARY_CHANNEL)(fakeEvent, { path: file })) as { mime: string }
    expect(result.mime).toBe('application/octet-stream')
  })

  it('③ size > 64MB → FILE_TOO_LARGE 且不调用 readFile', async () => {
    vi.mocked(fsPromises.stat).mockResolvedValueOnce({
      size: READ_FILE_BINARY_MAX_BYTES + 1,
      mtimeMs: Date.now()
    } as unknown as Awaited<ReturnType<typeof fsPromises.stat>>)

    await expect(
      getHandler(BINARY_CHANNEL)(fakeEvent, { path: join(dir, 'huge.pdf') })
    ).rejects.toThrow(IDE_PANEL_ERRORS.FILE_TOO_LARGE)
    expect(fsPromises.readFile).not.toHaveBeenCalled()
  })

  it('④ 文件不存在（ENOENT）→ NOT_FOUND', async () => {
    await expect(
      getHandler(BINARY_CHANNEL)(fakeEvent, { path: join(dir, 'ghost.pdf') })
    ).rejects.toThrow(IDE_PANEL_ERRORS.NOT_FOUND)
  })

  it('⑤ 非法载荷（空对象 / 空 path / null / 非字符串 path）→ INVALID_PAYLOAD', async () => {
    for (const bad of [{}, { path: '' }, null, { path: 123 }]) {
      await expect(getHandler(BINARY_CHANNEL)(fakeEvent, bad)).rejects.toThrow(
        IDE_PANEL_ERRORS.INVALID_PAYLOAD
      )
    }
    // 载荷校验先于 stat：非法载荷不触碰文件系统
    expect(fsPromises.stat).not.toHaveBeenCalled()
  })

  it('⑥ 其它读错误（非 ENOENT）→ IO_ERROR', async () => {
    const ioErr = Object.assign(new Error('boom'), { code: 'EACCES' })
    vi.mocked(fsPromises.stat).mockRejectedValueOnce(ioErr)

    await expect(
      getHandler(BINARY_CHANNEL)(fakeEvent, { path: join(dir, 'denied.pdf') })
    ).rejects.toThrow(IDE_PANEL_ERRORS.IO_ERROR)
  })
})

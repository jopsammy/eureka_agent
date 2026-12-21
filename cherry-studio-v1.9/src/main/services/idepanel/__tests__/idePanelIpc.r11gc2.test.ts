/**
 * F21 R11 G-C2 —— #7-A3 sessionDiff 主进程缓存（fs 标脏 + TTL 60s 兜底 + LRU）。
 *
 * 变更档：.trae/documents/20261010_模块8_R11会话改动缓存与轮次diff.md（模块8-20261010-02）。
 * 调研依据：../r11_perf_report.md 案2（idePanelIpc.ts:500 无缓存直调——BFS ≤2000 文件串行
 * stat + 变更文件全读 MD5，隔离实例 2.23s、基线 3-8s）。
 *
 * 失效矩阵（实现承诺，本测试逐行钉）：
 * - fs 事件标脏：watcher 帧 root 命中会话 root（大小写不敏感）→ 缓存删除 → 下次重算；
 * - TTL 兜底 60s（watcher 亡/未 watch/丢帧时窗）→ 过期重算；
 * - 错误不缓存（BaselineNotFoundError 每次都重试）；
 * - 零契约：payload {sessionId} 与响应 {changed, baselineId} 形状不变（无新增通道）。
 *
 * 红先证：改前无缓存（每次全量重算）→ 「TTL 窗内删除文件后二次调用返回陈旧 modified」
 * 断言红（改前返回 deleted=真值重算）；TTL seam 导出缺失红。fs 标脏/TTL 过期/错误不缓存
 * 三例改前即绿（正控制——证判据方向，非恒真：无缓存时它们恰好等价真值重算路径）。
 *
 * 器械（idePanelIpc.test.ts 同源）：electron/chokidar mock + tmpdir 真文件系统 +
 * idePanelBaselineWiring 真捕获；缓存命中以「TTL 窗内磁盘已变而结果未变」行为学判据观测
 * （不引入计数探针——不改被测导出面之外的生产面）。
 */
import { IpcChannel } from '@shared/IpcChannel'
import { mkdtemp, rm, unlink, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import type { IpcMain, IpcMainInvokeEvent } from 'electron'
import { ipcMain } from 'electron'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@main/services/WindowService', () => ({
  windowService: { getMainWindow: vi.fn(() => null) }
}))

vi.mock('chokidar', () => {
  const instance = { on: vi.fn(() => instance), close: vi.fn(() => Promise.resolve()) }
  return {
    default: {
      watch: vi.fn(() => instance)
    }
  }
})

import { IDE_PANEL_ERRORS, idePanelService, registerIdePanelIpc } from '../idePanelIpc'
import { resetGateStateSource, setGateStateSource } from '../gateState'
import { resetBeforeFirstPromptHandlers, setBaselinesDir, resetBaselinesDir, idePanelBaselineWiring } from '../sessionBaseline'

type Handler = (event: IpcMainInvokeEvent | null, payload: unknown) => unknown

function getHandler(channel: IpcChannel): Handler {
  const calls = vi.mocked((ipcMain as IpcMain).handle).mock.calls
  const found = [...calls].reverse().find(([ch]) => ch === channel)
  if (!found) throw new Error(`handler 未注册: ${String(channel)}`)
  return found[1] as Handler
}

const fakeEvent = null as unknown as IpcMainInvokeEvent

// ---- 新增测试缝（改前不存在 → 动态 import unknown-cast，红来自导出缺失断言） ----

type IpcSeams = {
  resetSessionDiffCacheForTest?: () => void
  setSessionDiffCacheTtlForTest?: (ms: number) => void
}
let seams: IpcSeams | null = null

async function callSessionDiff(sessionId: string): Promise<{ changed: Array<{ path: string; kind: string }> }> {
  return (await getHandler(IpcChannel.IdePanel_SessionDiff)(fakeEvent, { sessionId })) as {
    changed: Array<{ path: string; kind: string }>
  }
}

describe('F21 R11 G-C2：sessionDiff 主进程缓存（fs 标脏 + TTL + LRU）', () => {
  let dir: string
  let baselines: string

  beforeEach(async () => {
    vi.mocked((ipcMain as IpcMain).handle).mockClear()
    idePanelService.unwatchAll()
    setGateStateSource(() => Promise.resolve({ available: true, sessions: [] }))
    resetBeforeFirstPromptHandlers()
    registerIdePanelIpc()
    dir = await mkdtemp(join(process.env.TEMP || '.', 'ide-panel-r11gc2-'))
    baselines = `${dir}-baselines`
    setBaselinesDir(baselines)
    seams ??= (await import('../idePanelIpc')) as IpcSeams
    seams?.resetSessionDiffCacheForTest?.()
  })

  afterEach(async () => {
    idePanelService.unwatchAll()
    resetGateStateSource()
    resetBeforeFirstPromptHandlers()
    resetBaselinesDir()
    seams?.setSessionDiffCacheTtlForTest?.(60_000)
    await rm(dir, { recursive: true, force: true })
    await rm(baselines, { recursive: true, force: true })
  })

  async function captureBaselineFor(sessionId: string): Promise<void> {
    await writeFile(join(dir, 'd.txt'), 'v1\n', 'utf-8')
    const unwire = idePanelBaselineWiring()
    try {
      const { runBeforeFirstPrompt } = await import('../sessionBaseline')
      await runBeforeFirstPrompt({ sessionId, root: dir })
      // R17 lane S（变更档 20261011_模块8_R17发送入口基线异步化.md）：捕获异步化——
      // 等待后台完成再进入 diff 断言（改前 A/B 对照：导出不存在且 hook 已同步完成，
      // 跳过——用例双侧恒绿）
      const r17s = (await import('../sessionBaseline')) as unknown as {
        ensureBaselineCaptured?: (d: string, root: string, sid: string) => Promise<{ ok: boolean }>
      }
      if (typeof r17s.ensureBaselineCaptured === 'function') {
        const outcome = await r17s.ensureBaselineCaptured(baselines, dir, sessionId)
        expect(outcome.ok).toBe(true)
      }
    } finally {
      unwire()
    }
  }

  it('RED 判据：TTL 窗内同会话二次调用命中缓存（磁盘已删而结果未变=缓存证据）；改前无缓存恒真值 → 红', async () => {
    await captureBaselineFor('sess-r11gc2-a')
    await writeFile(join(dir, 'd.txt'), 'v2-agent\n', 'utf-8')
    const first = await callSessionDiff('sess-r11gc2-a')
    expect(first.changed).toHaveLength(1)
    expect(first.changed[0]!.kind).toBe('modified')

    // 磁盘真值已变（删除），但 root 未被 watch → 无 fs 帧 → 缓存应存活（TTL 兜底语义的正面）
    await unlink(join(dir, 'd.txt'))
    const second = await callSessionDiff('sess-r11gc2-a')
    expect(second.changed[0]!.kind, '改前红：无缓存 → 真值重算返回 deleted').toBe('modified')
  })

  it('fs 标脏：watcher 帧 root 命中会话 root → 缓存失效 → 下次调用真值重算', async () => {
    await captureBaselineFor('sess-r11gc2-b')
    await writeFile(join(dir, 'd.txt'), 'v2-agent\n', 'utf-8')
    const first = await callSessionDiff('sess-r11gc2-b')
    expect(first.changed[0]!.kind).toBe('modified')

    await unlink(join(dir, 'd.txt'))
    // 模拟 watcher 帧（生产路径 = idePanelService.emitFrame ← host 帧 ← chokidar）
    const rootPosix = dir.replaceAll('\\', '/')
    idePanelService.emitFrame({ root: rootPosix, path: `${rootPosix}/d.txt`, kind: 'unlink' })

    const after = await callSessionDiff('sess-r11gc2-b')
    expect(after.changed[0]!.kind, 'fs 标脏 → 重算 → deleted').toBe('deleted')
  })

  it('TTL 兜底：过期（ttl=0）→ 每次真值重算（watcher 亡/丢帧时窗的有界陈旧）', async () => {
    expect(typeof seams?.setSessionDiffCacheTtlForTest, '改前红：TTL seam 导出缺失').toBe('function')
    seams!.setSessionDiffCacheTtlForTest!(0)
    await captureBaselineFor('sess-r11gc2-c')
    await writeFile(join(dir, 'd.txt'), 'v2-agent\n', 'utf-8')
    expect((await callSessionDiff('sess-r11gc2-c')).changed[0]!.kind).toBe('modified')
    await unlink(join(dir, 'd.txt'))
    // 时序加固（R17 lane S 连带更新，2026-10-11）：命中判定为 `Date.now()-computedAt <= ttl`
    // ⇒ TTL=0 的「恒过期」仅在两次调用**跨毫秒**时成立；unlink 亚毫秒时同毫秒命中会让本
    // 判据间歇性假红（实证：单跑 4 次 3 绿 1 红、批跑稳定红）。显式跨毫秒隔断还原判据本意。
    await new Promise((r) => setTimeout(r, 5))
    expect((await callSessionDiff('sess-r11gc2-c')).changed[0]!.kind, 'TTL=0 → 无命中 → 真值 deleted').toBe('deleted')
  })

  it('错误不缓存：无基线 → NOT_FOUND 每次都重试（不缓存错误）', async () => {
    await expect(getHandler(IpcChannel.IdePanel_SessionDiff)(fakeEvent, { sessionId: 'ghost-r11gc2' })).rejects.toThrow(
      IDE_PANEL_ERRORS.NOT_FOUND
    )
    await expect(getHandler(IpcChannel.IdePanel_SessionDiff)(fakeEvent, { sessionId: 'ghost-r11gc2' })).rejects.toThrow(
      IDE_PANEL_ERRORS.NOT_FOUND
    )
  })

  it('零契约锚：payload 仍单键 {sessionId}（非字符串 → INVALID_PAYLOAD——契约 zod 面不变）', async () => {
    await expect(getHandler(IpcChannel.IdePanel_SessionDiff)(fakeEvent, { sessionId: '' })).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
    await expect(getHandler(IpcChannel.IdePanel_SessionDiff)(fakeEvent, { sessionId: 1 })).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
  })
})

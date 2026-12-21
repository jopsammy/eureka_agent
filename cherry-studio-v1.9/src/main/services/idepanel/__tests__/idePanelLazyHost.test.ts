// G-7a：IdePanelService 惰性 host 首访问回归（2026-09-13）
//
// 防的是哪类漂移：`idePanelService` 单例在模块求值期不得 fork utilityProcess
// （生产 UtilityProcessHost 构造即 fork，Electron 禁止 app ready 前创建 → 主进程 load 崩溃）；
// 同时防「host 惰性化」改造引入的 null 解引用——首个 host 访问必须经 ensureHost() 建 host。
//
// 覆盖纪律：本文件独立成档且**不做任何前置 host 访问**，`idePanelService` 的首个 host 访问
// 即本用例的 watchRoot —— 若 watchRoot 绕过 ensureHost() 直接解引用可空 host，本用例必红
// （不被同文件其他用例的 host 预建所掩盖）。
// 说明：`unwatchRoot` 分支的**首访问**守卫不能放本文件（同文件内 test#1 已预建 host，
// 会掩盖该分支）——独立成档于 `idePanelLazyHostUnwatch.test.ts`（GN-004 复审 R1）。
// 先红基线（GN-004 复现）：隔离跑既有 idePanelIpc.test.ts 的 reveal 用例即复现
// `TypeError: Cannot read properties of null (reading 'watchRoots')`。
//
// 环境注（同 idePanelIpc.test.ts）：WindowService 走别名 mock 断 electron 命名导出链；
// chokidar 经 mock 拦截（main.setup 的 node:fs 全局 mock 污染 chokidar 内部 fs）；
// node:os 被全局 mock 无 tmpdir → 用 process.env.TEMP。
import { mkdir, mkdtemp, rm } from 'node:fs/promises'
import { join } from 'node:path'
import { afterAll, describe, expect, it, vi } from 'vitest'

vi.mock('@main/services/WindowService', () => ({
  windowService: { getMainWindow: vi.fn(() => null) }
}))

vi.mock('chokidar', () => ({
  default: {
    watch: vi.fn(() => {
      const instance = { on: vi.fn(() => instance), close: vi.fn(() => Promise.resolve()) }
      return instance
    })
  }
}))

import { idePanelService } from '../idePanelIpc'

const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

describe('G-7a 惰性 host 首访问', () => {
  let root = ''

  afterAll(async () => {
    await idePanelService.unwatchAll()
    if (root) await rm(root, { recursive: true, force: true })
  })

  it('首个 host 访问 = watchRoot → 惰性建 host 并成功返回 watching（防 null 解引用）', async () => {
    root = await mkdtemp(join(tmpRoot, 'idepanel-lazy-'))
    await mkdir(root, { recursive: true })
    await idePanelService.watchRoot(root)
    expect(idePanelService.listWatchedRoots()).toContain(root)
  })
})

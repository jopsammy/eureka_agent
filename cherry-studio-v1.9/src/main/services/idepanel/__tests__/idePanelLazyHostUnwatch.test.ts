// G-7a：IdePanelService 惰性 host 首访问守卫（**unwatchRoot 分支**，独立成档）
//
// 为什么独立成档（GN-004 复审 R1）：同文件内若先跑 watchRoot 首访问用例，host 已被建成非空，
// 后续 unwatchRoot 用例拿到非空 host —— 即使 unwatchRoot 绕过 ensureHost() 也**仍绿**（掩盖）。
// 故本分支须独立成档，保证 `idePanelService` 的首个 host 访问即本用例的 unwatchRoot。
//
// 环境注同 `idePanelLazyHost.test.ts`：WindowService 别名 mock 断 electron 命名导出链；
// chokidar 经 mock 拦截；node:os 被全局 mock 无 tmpdir → 用 process.env.TEMP。
import { join } from 'node:path'
import { describe, expect, it, vi } from 'vitest'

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

describe('G-7a 惰性 host 首访问（unwatchRoot 分支）', () => {
  it('首个 host 访问 = unwatchRoot（未监听项幂等）→ 经 ensureHost() 建 host 后不抛错', async () => {
    await expect(
      idePanelService.unwatchRoot(join(tmpRoot, 'never-watched-root'))
    ).resolves.toBeUndefined()
  })
})

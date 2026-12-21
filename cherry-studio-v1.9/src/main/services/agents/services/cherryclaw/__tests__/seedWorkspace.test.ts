import { beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@logger', () => ({
  loggerService: {
    withContext: () => ({ info: vi.fn(), error: vi.fn(), warn: vi.fn(), debug: vi.fn() })
  }
}))

vi.mock('node:fs/promises', () => ({
  mkdir: vi.fn(),
  stat: vi.fn(),
  writeFile: vi.fn()
}))

import { mkdir, stat, writeFile } from 'node:fs/promises'

import { seedWorkspaceTemplates } from '../seedWorkspace'

const mockedMkdir = vi.mocked(mkdir)
const mockedStat = vi.mocked(stat)
const mockedWriteFile = vi.mocked(writeFile)

// Windows 实证（2026-08-26）：全局 setup 的 node:path mock 在 rolldown-vite 下拦截
// 不可靠，被测代码拿到真实 win32 path（反斜杠）。断言一律规范化后比较，
// 只钉行为（建了哪些目录/写了哪些文件），不钉分隔符。
const norm = (p: unknown) => String(p).replace(/\\/g, '/')
const calledPaths = (m: ReturnType<typeof vi.mocked<typeof writeFile>>) => m.mock.calls.map((c) => norm(c[0]))

describe('seedWorkspaceTemplates', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockedMkdir.mockResolvedValue(undefined)
    mockedWriteFile.mockResolvedValue(undefined)
  })

  it('creates directories and seeds templates when files do not exist', async () => {
    mockedStat.mockRejectedValue(Object.assign(new Error('ENOENT'), { code: 'ENOENT' }))

    await seedWorkspaceTemplates('/workspace')

    expect(calledPaths(mockedMkdir as any)).toEqual(expect.arrayContaining(['/workspace', '/workspace/memory']))
    expect(mockedMkdir).toHaveBeenCalledWith(expect.anything(), { recursive: true })

    expect(mockedWriteFile).toHaveBeenCalledTimes(2)
    const writeCalls = calledPaths(mockedWriteFile)
    expect(writeCalls).toContain('/workspace/SOUL.md')
    expect(writeCalls).toContain('/workspace/USER.md')

    // Verify template content
    const soulCall = mockedWriteFile.mock.calls.find((c) => norm(c[0]) === '/workspace/SOUL.md')
    expect(soulCall![1]).toContain('# Soul')
    expect(soulCall![1]).toContain('## Personality')

    const userCall = mockedWriteFile.mock.calls.find((c) => norm(c[0]) === '/workspace/USER.md')
    expect(userCall![1]).toContain('# User Profile')
    expect(userCall![1]).toContain('## Name')
  })

  it('skips writing files that already exist (idempotent)', async () => {
    mockedStat.mockResolvedValue({ mtimeMs: 1000 } as any)

    await seedWorkspaceTemplates('/workspace')

    expect(mockedWriteFile).not.toHaveBeenCalled()
  })

  it('writes only missing files', async () => {
    mockedStat.mockImplementation(async (filePath) => {
      const p = typeof filePath === 'string' ? filePath : filePath.toString()
      if (p.includes('SOUL.md')) {
        return { mtimeMs: 1000 } as any
      }
      throw Object.assign(new Error('ENOENT'), { code: 'ENOENT' })
    })

    await seedWorkspaceTemplates('/workspace')

    expect(mockedWriteFile).toHaveBeenCalledTimes(1)
    expect(norm(mockedWriteFile.mock.calls[0][0])).toBe('/workspace/USER.md')
  })
})

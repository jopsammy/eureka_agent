/**
 * ide-panel:file-copy 复制纯逻辑 + fs 执行主进程单测（2026-12-05 模块8 IDE 文件复制粘贴）。
 *
 * 组级契约（冻结）：字面量通道 'ide-panel:file-copy'；请求 { sources(1..100), destDir }；
 * 响应 { copied: [{source,dest}] }；门控 locked → GATE_LOCKED 零写入；目标范围
 * watched∪tracked（皆空 warn 允许）；重名自动改名；目录禁止复制进自身/后代。
 *
 * 器械：真实临时目录（fs/promises 直引——tests/main.setup.ts 仅 mock `node:fs`，
 * 不 mock `node:fs/promises`，故真实 fs 可用；与 readFileBinary.test.ts 同源做法）。
 * 文件名 fileCopy.test.ts 命中 vitest main project include。
 */
import { lstat, mkdir, mkdtemp, readFile, readdir, rm, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  buildConflictName,
  copyEntries,
  FILE_COPY_ERRORS,
  FILE_COPY_MAX_SOURCES,
  FileCopyError,
  resolveConflictFreeDest
} from '../fileCopy'

// tests/main.setup.ts 的 node:os 全局 mock 未提供 tmpdir——用环境变量（Windows TEMP）。
const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

type CopyOpts = Parameters<typeof copyEntries>[0]

function opts(overrides: Partial<CopyOpts>): CopyOpts {
  return {
    sources: [],
    destDir: '',
    watchedRoots: [],
    trackedRoots: [],
    evaluateGate: async () => ({ locked: false }),
    ...overrides
  }
}

async function expectCode(run: () => Promise<unknown>, code: string): Promise<void> {
  let caught: unknown
  try {
    await run()
  } catch (error) {
    caught = error
  }
  expect(caught).toBeInstanceOf(FileCopyError)
  expect((caught as FileCopyError).code).toBe(code)
}

describe('ide-panel:file-copy 主进程复制逻辑', () => {
  let root: string
  let dst: string

  beforeEach(async () => {
    root = await mkdtemp(join(tmpRoot, 'ide-panel-copy-'))
    dst = join(root, 'dst')
    await mkdir(dst)
  })

  afterEach(async () => {
    await rm(root, { recursive: true, force: true })
  })

  it('① 文件复制 → copied 形状精确 {source,dest} + 内容一致', async () => {
    const source = join(root, 'a.txt')
    await writeFile(source, 'hello')

    const copied = await copyEntries(opts({ sources: [source], destDir: dst, watchedRoots: [root] }))

    expect(copied).toEqual([{ source, dest: `${dst}/a.txt` }])
    expect(await readFile(`${dst}/a.txt`, 'utf-8')).toBe('hello')
  })

  it('② 目录递归复制（含嵌套文件内容保真）', async () => {
    const srcDir = join(root, 'pkg')
    await mkdir(srcDir)
    await writeFile(join(srcDir, 'inner.txt'), 'deep')

    const copied = await copyEntries(opts({ sources: [srcDir], destDir: dst, watchedRoots: [root] }))

    expect(copied[0].dest).toBe(`${dst}/pkg`)
    expect(await readFile(`${dst}/pkg/inner.txt`, 'utf-8')).toBe('deep')
  })

  it('③ 重名文件 → - 副本 / - 副本 (2)，保留扩展名', async () => {
    const source = join(root, 'a.txt')
    await writeFile(source, 'v1')

    const r1 = await copyEntries(opts({ sources: [source], destDir: dst, watchedRoots: [root] }))
    const r2 = await copyEntries(opts({ sources: [source], destDir: dst, watchedRoots: [root] }))
    const r3 = await copyEntries(opts({ sources: [source], destDir: dst, watchedRoots: [root] }))

    expect(r1[0].dest).toBe(`${dst}/a.txt`)
    expect(r2[0].dest).toBe(`${dst}/a - 副本.txt`)
    expect(r3[0].dest).toBe(`${dst}/a - 副本 (2).txt`)
    expect((await readdir(dst)).sort()).toEqual(['a - 副本 (2).txt', 'a - 副本.txt', 'a.txt'])
  })

  it('④ 重名目录 → 目录整体加 - 副本', async () => {
    const srcDir = join(root, 'pkg')
    await mkdir(srcDir)
    await writeFile(join(srcDir, 'x.txt'), 'x')

    await copyEntries(opts({ sources: [srcDir], destDir: dst, watchedRoots: [root] }))
    const r2 = await copyEntries(opts({ sources: [srcDir], destDir: dst, watchedRoots: [root] }))

    expect(r2[0].dest).toBe(`${dst}/pkg - 副本`)
    expect(await readFile(`${dst}/pkg - 副本/x.txt`, 'utf-8')).toBe('x')
  })

  it('⑤ destDir 不存在 → NOT_FOUND', async () => {
    const source = join(root, 'a.txt')
    await writeFile(source, 'x')

    await expectCode(
      () => copyEntries(opts({ sources: [source], destDir: join(root, 'ghost'), watchedRoots: [root] })),
      FILE_COPY_ERRORS.NOT_FOUND
    )
  })

  it('⑥ destDir 是文件（非目录）→ NOT_FOUND', async () => {
    const source = join(root, 'a.txt')
    await writeFile(source, 'x')
    const notDir = join(root, 'notdir.txt')
    await writeFile(notDir, 'file')

    await expectCode(
      () => copyEntries(opts({ sources: [source], destDir: notDir, watchedRoots: [root] })),
      FILE_COPY_ERRORS.NOT_FOUND
    )
  })

  it('⑦ source 不存在 → NOT_FOUND', async () => {
    await expectCode(
      () => copyEntries(opts({ sources: [join(root, 'ghost.txt')], destDir: dst, watchedRoots: [root] })),
      FILE_COPY_ERRORS.NOT_FOUND
    )
  })

  it('⑧ 目录复制进自身/后代 → INVALID_PAYLOAD', async () => {
    const srcDir = join(root, 'pkg')
    await mkdir(srcDir)
    await writeFile(join(srcDir, 'x.txt'), 'x')

    // 自身
    await expectCode(
      () => copyEntries(opts({ sources: [srcDir], destDir: srcDir, watchedRoots: [root] })),
      FILE_COPY_ERRORS.INVALID_PAYLOAD
    )
    // 后代
    const descDest = join(srcDir, 'nested')
    await mkdir(descDest)
    await expectCode(
      () => copyEntries(opts({ sources: [srcDir], destDir: descDest, watchedRoots: [root] })),
      FILE_COPY_ERRORS.INVALID_PAYLOAD
    )
  })

  it('⑨ 门控锁定 → GATE_LOCKED 且零写入', async () => {
    const source = join(root, 'a.txt')
    await writeFile(source, 'x')

    await expectCode(
      () =>
        copyEntries(
          opts({
            sources: [source],
            destDir: dst,
            watchedRoots: [root],
            evaluateGate: async () => ({ locked: true })
          })
        ),
      FILE_COPY_ERRORS.GATE_LOCKED
    )
    expect(await readdir(dst)).toEqual([])
  })

  it('⑩ destDir 不在 watched/tracked root 内 → INVALID_PAYLOAD', async () => {
    const source = join(root, 'a.txt')
    await writeFile(source, 'x')

    await expectCode(
      () =>
        copyEntries(
          opts({ sources: [source], destDir: dst, watchedRoots: [join(root, 'other')], trackedRoots: [] })
        ),
      FILE_COPY_ERRORS.INVALID_PAYLOAD
    )
  })

  it('⑪ watched/tracked 皆空（watcher 降级）→ warn 且允许本地复制', async () => {
    const source = join(root, 'a.txt')
    await writeFile(source, 'x')
    const warn = vi.fn()

    const copied = await copyEntries(
      opts({ sources: [source], destDir: dst, watchedRoots: [], trackedRoots: [], warn })
    )

    expect(warn).toHaveBeenCalledTimes(1)
    expect(copied[0].dest).toBe(`${dst}/a.txt`)
    expect(await readFile(`${dst}/a.txt`, 'utf-8')).toBe('x')
  })

  it('⑫ sources 空数组 → INVALID_PAYLOAD', async () => {
    await expectCode(
      () => copyEntries(opts({ sources: [], destDir: dst, watchedRoots: [root] })),
      FILE_COPY_ERRORS.INVALID_PAYLOAD
    )
  })

  it('⑬ sources 超上限（101）→ INVALID_PAYLOAD', async () => {
    const sources = Array.from({ length: FILE_COPY_MAX_SOURCES + 1 }, (_v, i) => join(root, `f${i}.txt`))
    await expectCode(
      () => copyEntries(opts({ sources, destDir: dst, watchedRoots: [root] })),
      FILE_COPY_ERRORS.INVALID_PAYLOAD
    )
  })

  // ---- 文件名守卫（2026-12-05 叶 M2 加固）：basename 退化为 '.' / '..' / '' → 非法载荷 ----
  // 直接字符串拼接（不经 path.join——join 会把 `dir/.` 归一化为 `dir`，绕过守卫语义）。
  it('⑭ source 以 `/.` 结尾（basename="."）→ INVALID_PAYLOAD', async () => {
    const dotted = `${root}/.`
    expect((await lstat(dotted)).isDirectory()).toBe(true) // 前提：路径可达且为目录
    await expectCode(
      () => copyEntries(opts({ sources: [dotted], destDir: dst, watchedRoots: [root] })),
      FILE_COPY_ERRORS.INVALID_PAYLOAD
    )
  })

  it('⑮ source 以 `/..` 结尾（basename=".."）→ INVALID_PAYLOAD', async () => {
    const dotted = `${root}/..`
    expect((await lstat(dotted)).isDirectory()).toBe(true) // 前提：路径可达且为目录（指向 root 父目录）
    await expectCode(
      () => copyEntries(opts({ sources: [dotted], destDir: dst, watchedRoots: [root] })),
      FILE_COPY_ERRORS.INVALID_PAYLOAD
    )
  })

  it('⑯ source 为空 basename（盘根）→ INVALID_PAYLOAD', async () => {
    // 空 basename 仅盘根形态可得：取临时目录的盘根（如 `C:/`）。同盘下盘根恒为 destDir
    // 祖先，会被「禁止目录复制进自身/后代」先行拦截——但两者同为 INVALID_PAYLOAD 语义。
    // 该盘根不可用（lstat 失败）时以 ⑭/⑮ 两例为准，本例如实跳过。
    const driveRoot = root.slice(0, 3)
    try {
      await lstat(driveRoot)
    } catch {
      return // 盘根不可用 → 跳过（⑭/⑮ 已覆盖守卫）
    }
    await expectCode(
      () => copyEntries(opts({ sources: [driveRoot], destDir: dst, watchedRoots: [root] })),
      FILE_COPY_ERRORS.INVALID_PAYLOAD
    )
  })
})

describe('buildConflictName / resolveConflictFreeDest 纯逻辑', () => {
  it('文件保留扩展名 + 目录整体后缀 + index 递增', () => {
    expect(buildConflictName('a.txt', false, 0)).toBe('a.txt')
    expect(buildConflictName('a.txt', false, 1)).toBe('a - 副本.txt')
    expect(buildConflictName('a.txt', false, 2)).toBe('a - 副本 (2).txt')
    expect(buildConflictName('archive.tar.gz', false, 1)).toBe('archive.tar - 副本.gz')
    expect(buildConflictName('noext', false, 1)).toBe('noext - 副本')
    expect(buildConflictName('pkg', true, 1)).toBe('pkg - 副本')
    expect(buildConflictName('pkg', true, 3)).toBe('pkg - 副本 (3)')
  })

  it('resolveConflictFreeDest 从 0 探测到首个空闲名', async () => {
    const taken = new Set(['/ws/dst/a.txt', '/ws/dst/a - 副本.txt'])
    const exists = async (p: string) => taken.has(p)

    expect(await resolveConflictFreeDest('/ws/dst', 'a.txt', false, exists)).toBe('/ws/dst/a - 副本 (2).txt')
    expect(await resolveConflictFreeDest('/ws/dst', 'b.txt', false, exists)).toBe('/ws/dst/b.txt')
  })
})

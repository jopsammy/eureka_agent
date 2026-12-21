/**
 * F21 R11 G-C1——搜索 rg 足迹限制测试（先红后绿；popper-sword-coding）。
 *
 * 变更档：.trae/documents/20261010_模块8_R11搜索限线程与防抖加固.md。
 * 调研依据：test_reports/f21/r11/r11_perf_report.md 案1（M1 机器级夺核）。
 *
 * 红锚（改前实读 ripgrepSearch.ts / treeList.ts 2026-10-10）：
 * - filename（:172-177）与 content（:300-310）两处 spawn argv 均未传 --threads
 *   → rg 缺省占满全部逻辑核（m3_c 实证：rg 双进程 0.83→5.2s 满速窗口，整机饥饿）；
 * - content 通路未传 --max-filesize → 大文件全读（内容成本无文件级上限）；
 * - 无内容通路最小字符门槛 → 单字符（打字中途高频形态）即触发全树内容扫描
 *   （稀疏 pattern 全扫 76.7s~120s+，撞穿 5s 预算）；
 * - TREE_IGNORED_DIRS（treeList.ts:17）缺 __pycache__ 等 Python 生成物目录
 *   （root 树 317,996 文件的面量大头；先例 = mcpServers/filesystem grep.ts 已忽略）。
 *
 * 注入设计：复用 cancelBudget 的 node:child_process mock 基建（FakeChild argv 记账）；
 * deps.rgPath = process.execPath（过 rgPathExists 门槛，假 spawn 不执行真实二进制）。
 * 器械自检：spawn mock 调用计数 > 0（观测动作发生性；不成立则只可判「当前不可判定」）。
 */
import { mkdir, mkdtemp, rm, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { searchWorkspace } from '../ripgrepSearch'
import { listTree } from '../treeList'

const h = vi.hoisted(() => ({ spawned: [] as unknown[] }))

vi.mock('node:child_process', async () => {
  const { EventEmitter } = await import('node:events')
  class FakeChild extends EventEmitter {
    spawnfile: string
    args: string[]
    killCalls = 0
    stdout = new EventEmitter()
    stderr = new EventEmitter()
    constructor(spawnfile: string, args: string[]) {
      super()
      this.spawnfile = spawnfile
      this.args = args
    }
    kill(): boolean {
      this.killCalls += 1
      queueMicrotask(() => this.emit('close', 1))
      return true
    }
  }
  return {
    spawn: vi.fn((spawnfile: string, args: string[]) => {
      const child = new FakeChild(spawnfile, args)
      h.spawned.push(child)
      return child
    })
  }
})

interface FakeChild {
  spawnfile: string
  args: string[]
  killCalls: number
  stdout: { emit: (event: string, ...args: unknown[]) => boolean }
  stderr: { emit: (event: string, ...args: unknown[]) => boolean }
  emit: (event: string, ...args: unknown[]) => boolean
}

const ROOT = 'C:/ws/r11'
const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

const spawned = (): FakeChild[] => h.spawned as unknown as FakeChild[]
const filenameChild = (): FakeChild | undefined => spawned().find((c) => c.args.includes('--files'))
const contentChild = (): FakeChild | undefined => spawned().find((c) => c.args.includes('-e'))

async function flushAsync(turns = 8): Promise<void> {
  for (let i = 0; i < turns; i += 1) {
    await new Promise<void>((resolve) => setTimeout(resolve, 0))
  }
}

async function settleAll(): Promise<void> {
  for (let i = 0; i < 3; i += 1) {
    for (const c of [...spawned()]) c.emit('close', 0)
    await flushAsync(2)
  }
}

afterEach(async () => {
  await settleAll()
  h.spawned.length = 0
})

describe('F21 R11 G-C1：rg 足迹限制（threads / max-filesize / 最小字符门槛 / 忽略集）', () => {
  it('器械自检：child_process.spawn 已被 mock 拦截（观测动作发生性前置）', async () => {
    const p = searchWorkspace(ROOT, 'alpha', {}, { rgPath: process.execPath })
    await flushAsync()
    expect(spawned().length, 'spawn 未被拦截——本文件结论只可判当前不可判定').toBeGreaterThan(0)
    await settleAll()
    await p
  })

  it('P1 argv：两通路均带 --threads=2；content 另带 --max-filesize=2M 且 filename 枚举不带（改前红）', async () => {
    const p = searchWorkspace(ROOT, 'alpha', {}, { rgPath: process.execPath })
    await flushAsync()
    const fn = filenameChild()
    const content = contentChild()
    expect(fn, 'filename 通路 child 在场').toBeTruthy()
    expect(content, 'content 通路 child 在场').toBeTruthy()
    // 改前红：两处 argv 均未传 --threads（rg 缺省满核——m3_c 实测满速窗口 0.83→5.2s）
    expect(fn!.args, '改前红：filename 通路须含 --threads=2').toContain('--threads=2')
    expect(content!.args, '改前红：content 通路须含 --threads=2').toContain('--threads=2')
    // 确定性枚举序（bisect 实证补口：并行 walk 完成序下真实仓 root README.md 可跌出
    // 前 200 filename 命中窗——R6「搜文件名须命中目标本身」契约受非确定序威胁）
    expect(fn!.args, 'filename 通路须含 --sort=path（确定性枚举序）').toContain('--sort=path')
    // 内容通路文件级成本上限（对齐 Node 降级档 2MB 纪律）
    expect(content!.args, '改前红：content 通路须含 --max-filesize=2M').toContain('--max-filesize=2M')
    // 勿伤 filename 枚举：--files 不读内容，不受 max-filesize 限制（任务边界）
    expect(
      fn!.args.some((a) => a.startsWith('--max-filesize')),
      'filename 枚举通路不得带 --max-filesize（枚举不读内容）'
    ).toBe(false)
    await settleAll()
    await p
  })

  it('P2 内容通路门槛：单字符仅走 filename 通路、内容 rg 不起（改前红：内容 rg 照起）', async () => {
    const p = searchWorkspace(ROOT, 'x', {}, { rgPath: process.execPath })
    await flushAsync()
    expect(filenameChild(), 'filename 通路在场（1 字符仍可找文件）').toBeTruthy()
    expect(
      spawned().some((c) => c.args.includes('-e')),
      '改前红：单字符不得起内容 rg（打字中途高频形态 × 全树内容扫描 = 最坏成本）'
    ).toBe(false)
    filenameChild()!.stdout.emit('data', Buffer.from(`${ROOT}/x-file.md\n`))
    filenameChild()!.emit('close', 0)
    const r = await p
    expect(r.hits.length, 'filename 命中正常应答').toBeGreaterThanOrEqual(1)
    expect(r.hits[0]!.path).toContain('x-file.md')
  })

  it('双通路回归：≥2 字符照常双通路并发（门槛不伤正常搜索）', async () => {
    const p = searchWorkspace(ROOT, 'zz', {}, { rgPath: process.execPath })
    await flushAsync()
    expect(filenameChild(), 'filename 通路在场').toBeTruthy()
    expect(contentChild(), 'content 通路在场（≥2 字符不受门槛影响）').toBeTruthy()
    await settleAll()
    await p
  })

  it('P5 忽略集 argv：content 通路负向 glob 含 __pycache__/.venv（改前红：忽略集仅 7 项）', async () => {
    const p = searchWorkspace(ROOT, 'alpha', {}, { rgPath: process.execPath })
    await flushAsync()
    const content = contentChild()
    expect(content, 'content 通路在场').toBeTruthy()
    expect(content!.args, '改前红：__pycache__ 生成物须进负向 glob').toContain('!**/__pycache__/**')
    expect(content!.args, '.venv 同列').toContain('!**/.venv/**')
    await settleAll()
    await p
  })

  it('P5 忽略集 treeList：__pycache__/.venv 生成物目录不进树枚举（改前红：在列）', async () => {
    const root = await mkdtemp(join(tmpRoot, 'r11gc1-tree-'))
    try {
      await mkdir(join(root, '__pycache__'), { recursive: true })
      await writeFile(join(root, '__pycache__', 'a.pyc'), 'x', 'utf-8')
      await mkdir(join(root, '.venv', 'lib'), { recursive: true })
      await writeFile(join(root, '.venv', 'lib', 'v.py'), 'v', 'utf-8')
      await writeFile(join(root, 'keep.ts'), 'k', 'utf-8')
      const tree = await listTree(root, 2)
      const paths = JSON.stringify(tree)
      expect(paths, '改前红：__pycache__ 生成物进入树枚举').not.toContain('__pycache__')
      expect(paths, '改前红：.venv 生成物进入树枚举').not.toContain('.venv')
      expect(paths, '正常文件保留').toContain('keep.ts')
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })
})

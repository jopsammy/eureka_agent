/**
 * F21 M3-A——搜索取消机制与预算测试（先红后绿；popper-sword-coding）。
 *
 * 变更档：.trae/documents/20261008_模块8_搜索性能取消与预算.md（模块8-20261008-01）。
 *
 * 红锚（改前实读 ripgrepSearch.ts 2026-10-08）：
 * - L342-362 两通路串行：filename await 完成（L344）后才 spawn content（L357）；
 * - 无 per-root in-flight 取消：同 root 新搜索不 kill 旧 rg 子进程（渲染层 seqRef
 *   只丢弃结果，L72 IdeSearchBar.tsx）；
 * - 无整体超时（deadline kill + truncated）；filename 枚举行数无预算；
 * - Node 降级遍历（L291-315）无文件数/时间预算。
 * 测量依据：test_reports/f21/r10/m3_a_search/measurement_rg.json——真实 root
 * d:/eureka_agent 树 317,996 文件；稀疏命中单笔内容全扫 76.7s~120s+ 未收敛；
 * 现状串行估计 1.45~1.69s，并发估计 ≈1.11s。
 *
 * 注入设计：vi.mock('node:child_process') 假 child（EventEmitter 形态：kill 记账 +
 * queueMicrotask close 仿真）；deps.rgPath = process.execPath（真实存在文件——过
 * rgPathExists 门槛；假 spawn 不执行真实二进制）。器械自检：spawn mock 调用计数 > 0
 * （观测动作发生性；不成立则本文件结论只可判「当前不可判定」）。
 */
import { spawn } from 'node:child_process'
import { mkdtemp, rm, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { searchWorkspace } from '../ripgrepSearch'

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

const ROOT = 'C:/ws/m3'

const spawned = (): FakeChild[] => h.spawned as unknown as FakeChild[]
const filenameChild = (): FakeChild | undefined => spawned().find((c) => c.args.includes('--files'))
const contentChild = (): FakeChild | undefined => spawned().find((c) => c.args.includes('-e'))

/** NDJSON match 事件行（rg --json 契约形态）。 */
function matchLine(path: string, line: number, text: string): string {
  return `${JSON.stringify({ type: 'match', data: { path: { text: path }, line_number: line, lines: { text: `${text}\n` } } })}\n`
}

async function flushAsync(turns = 8): Promise<void> {
  for (let i = 0; i < turns; i += 1) {
    await new Promise<void>((resolve) => setTimeout(resolve, 0))
  }
}

afterEach(async () => {
  // 清收尾：闭合遗留假 child（防悬挂 promise 影响后续用例）
  for (let i = 0; i < 3; i += 1) {
    for (const c of [...spawned()]) c.emit('close', 0)
    await flushAsync(2)
  }
  h.spawned.length = 0
})

describe('F21 M3-A：搜索取消机制与预算（fake child 注入）', () => {
  it('器械自检：child_process.spawn 已被 mock 拦截（观测动作发生性前置）', async () => {
    const p = searchWorkspace(ROOT, 'probe', {}, { rgPath: process.execPath })
    await flushAsync()
    expect(vi.mocked(spawn).mock.calls.length, 'spawn 未被拦截——本文件结论只可判当前不可判定').toBeGreaterThan(0)
    expect(spawned().length).toBeGreaterThan(0)
    for (let i = 0; i < 3; i += 1) {
      for (const c of [...spawned()]) c.emit('close', 0)
      await flushAsync(2)
    }
    await p
  })

  it('两通路并发启动（改前红：content 须等 filename 闭合才 spawn）', async () => {
    const p = searchWorkspace(ROOT, 'alpha', {}, { rgPath: process.execPath })
    await flushAsync()
    expect(filenameChild(), 'filename 通路 child 在场').toBeTruthy()
    expect(contentChild(), '改前红：content 通路须与 filename 并发启动（child 缺席=串行）').toBeTruthy()
    filenameChild()!.stdout.emit('data', Buffer.from(''))
    filenameChild()!.emit('close', 0)
    contentChild()!.stdout.emit('data', Buffer.from(''))
    contentChild()!.emit('close', 0)
    const r = await p
    expect(Array.isArray(r.hits)).toBe(true)
  })

  it('同 root 新搜索取消（kill）旧搜索全部子进程（改前红：无取消）', async () => {
    const p1 = searchWorkspace(ROOT, 'alpha', {}, { rgPath: process.execPath })
    await flushAsync()
    const first = [...spawned()]
    expect(first.length, '旧搜索子进程在场').toBeGreaterThan(0)

    const p2 = searchWorkspace(ROOT, 'alphabet', {}, { rgPath: process.execPath })
    await flushAsync()
    expect(
      first.every((c) => c.killCalls > 0),
      '改前红：同 root 新搜索须 kill 旧搜索全部子进程（无 per-root 取消 + 统一 token）'
    ).toBe(true)

    const r1 = await p1
    expect(r1.superseded, '改前红：被取代搜索须以 superseded 收敛（结果不参与渲染）').toBe(true)
    expect(r1.hits).toEqual([])

    const rest = spawned().filter((c) => !first.includes(c))
    for (const c of rest) c.emit('close', 0)
    await flushAsync(2)
    const r2 = await p2
    expect(r2.superseded).toBeFalsy()
    expect(Array.isArray(r2.hits)).toBe(true)
  })

  it('整体超时兜底：deadline 到点 kill + truncated（改前红：无超时预算）', async () => {
    const p = searchWorkspace(
      ROOT,
      'alpha',
      { maxHits: 10 },
      { rgPath: process.execPath, limits: { overallTimeoutMs: 60 } }
    )
    await flushAsync()
    const children = [...spawned()]
    expect(children.length).toBeGreaterThan(0)
    await new Promise((resolve) => setTimeout(resolve, 180))
    expect(
      children.every((c) => c.killCalls > 0),
      '改前红：无整体超时（deadline 到点未 kill 子进程）'
    ).toBe(true)
    const r = await p
    expect(r.truncated, '改前红：超时须 truncated 标注（不静默慢）').toBe(true)
  })

  it('filename 枚举行数预算：超限 kill + truncated（改前红：无行数预算）', async () => {
    const p = searchWorkspace(ROOT, 'zz', {}, { rgPath: process.execPath, limits: { filenameMaxLines: 100 } })
    await flushAsync()
    const fn = filenameChild()
    expect(fn, 'filename child 在场').toBeTruthy()
    const lines = `${Array.from({ length: 150 }, (_, i) => `${ROOT}/f-${i}.txt`).join('\n')}\n`
    fn!.stdout.emit('data', Buffer.from(lines))
    expect(fn!.killCalls, '改前红：150 行超 100 行预算未触发 kill').toBeGreaterThan(0)
    const content = contentChild()
    if (content) content.emit('close', 0)
    const r = await p
    expect(r.truncated).toBe(true)
  })

  it('Node 降级遍历预算：文件数超限 truncated（改前红：降级无预算）', async () => {
    const root = await mkdtemp(join(process.env.TEMP || '.', 'm3-node-budget-'))
    try {
      for (let i = 0; i < 30; i += 1) {
        await writeFile(join(root, `f${i}.txt`), 'needle\n', 'utf-8')
      }
      const r = await searchWorkspace(
        root,
        'needle',
        { maxHits: 100 },
        { rgPath: 'D:/definitely-missing/rg.exe', limits: { nodeWalkMaxFiles: 5 } }
      )
      expect(r.engine).toBe('node')
      expect(r.truncated, '改前红：30 文件全读（降级遍历无文件数预算）→ truncated=false').toBe(true)
      expect(r.hits.length).toBeLessThanOrEqual(5)
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })

  it('merge 保序与去重：filename 置首 + (path,line) 去重（新旧语义不变量）', async () => {
    // F21 R11 G-C1 适配：原 pattern 'a' 为单字符——内容通路最小 2 字符门槛
    // （SEARCH_CONTENT_MIN_CHARS）生效后单字符不起内容 rg，本用例需内容 child
    // 在场验合并语义，故改用 ≥2 字符同构 pattern（断言语义不变）。
    const p = searchWorkspace('C:/ws', 'ab', { maxHits: 10 }, { rgPath: process.execPath })
    await flushAsync()
    const fn = filenameChild()
    expect(fn, 'filename child 在场').toBeTruthy()
    fn!.stdout.emit('data', Buffer.from('C:/ws/ab.md\nC:/ws/bb.md\n'))
    fn!.emit('close', 0)
    await flushAsync(2)
    const content = contentChild()
    expect(content, 'content child 在场（并发或串行收敛后）').toBeTruthy()
    content!.stdout.emit(
      'data',
      Buffer.from(matchLine('C:/ws/ab.md', 1, 'ab self') + matchLine('C:/ws/bb.md', 3, 'ab here'))
    )
    content!.emit('close', 0)
    const r = await p
    expect(r.hits[0]).toEqual({ path: 'C:/ws/ab.md', line: 1, text: '' })
    expect(r.hits).toHaveLength(2)
    expect(r.hits[1]).toEqual({ path: 'C:/ws/bb.md', line: 3, text: 'ab here' })
  })
})

/**
 * E2 磁盘指纹闸门测试（S4.5 T13 · C1 面板，设计书 v2 E2）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C1工作台面板落地.md §2.2/§3.1。
 *
 * 契约（E2.1 电平触发 + 磁盘指纹闸门）：
 * - stat（mtime+size）快比对 → 疑变才读全文算 MD5 → 指纹变化才 reloaded:true；
 * - 同一 fs-event 重放 3 次 → 模型重建恰好 1 次（E2.3 验收①）；
 * - touch（mtime 变但内容不变）→ 零重建（E2.3 验收③）；
 * - size 不变内容变（同长度覆写）→ mtime 疑变 + hash 终判捕获（E2.4 翻车点①）。
 *
 * 实现侧约束：统一 node:fs/promises（tests/main.setup.ts 全局 mock 了 node:fs
 * 而未 mock node:fs/promises，真文件路径可用）；node:crypto MD5 未被 mock。
 */
import { mkdtemp, readFile, rm, stat, utimes, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

import iconv from 'iconv-lite'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { md5OfContent } from '../fileFingerprint'
import { FileViewGuard } from '../fileViewGuard'

// tests/main.setup.ts 的 node:os 全局 mock 未提供 tmpdir——importActual 取真实实现
const { tmpdir } = await vi.importActual<typeof import('node:os')>('node:os')

describe('FileViewGuard（E2 磁盘指纹闸门）', () => {
  let dir: string
  let guard: FileViewGuard
  let filePath: string

  beforeEach(async () => {
    dir = await mkdtemp(join(tmpdir(), 'ide-panel-guard-'))
    guard = new FileViewGuard()
    filePath = join(dir, 'watched.txt')
    await writeFile(filePath, 'v1-baseline\n', 'utf-8')
  })

  afterEach(async () => {
    await rm(dir, { recursive: true, force: true })
  })

  it('首载 seed 建立指纹基线，不触发重建', async () => {
    const seeded = await guard.seedFingerprint(filePath)
    expect(seeded.hash).toBeTruthy()
    expect(guard.getReloadCount(filePath)).toBe(0)
  })

  it('E2.3-① 真实变更后同一事件重放 3 次 → 模型重建恰好 1 次', async () => {
    await guard.seedFingerprint(filePath)
    await writeFile(filePath, 'v2-changed-content\n', 'utf-8')

    // 同一 fs-event 人为重放 3 次（④-5 对抗用例的机械化等价）
    const results = [await guard.maybeRefresh(filePath), await guard.maybeRefresh(filePath), await guard.maybeRefresh(filePath)]

    expect(results.filter((r) => r.reloaded)).toHaveLength(1)
    expect(guard.getReloadCount(filePath)).toBe(1)
    // 首次刷新返回新内容与磁盘一致
    const first = results.find((r) => r.reloaded)
    expect(first?.content).toBe('v2-changed-content\n')
    expect(first?.hash).toBeTruthy()
  })

  it('E2.3-③ touch（mtime 变内容不变）→ 零重建', async () => {
    await guard.seedFingerprint(filePath)
    const before = await stat(filePath)
    const future = new Date(before.mtimeMs + 5000)
    await utimes(filePath, future, future)

    const r = await guard.maybeRefresh(filePath)
    expect(r.reloaded).toBe(false)
    expect(guard.getReloadCount(filePath)).toBe(0)
  })

  it('E2.4-① 同长度覆写（size 不变内容变）→ hash 终判捕获并重建 1 次', async () => {
    await guard.seedFingerprint(filePath)
    await writeFile(filePath, 'v1-baselineX\n', 'utf-8') // 同长度、内容变
    // 强制 mtime 推进（GN-004 M-1 同构加固）：seed 与 write 同毫秒时 stat 双键不疑变即短路
    const s1 = await stat(filePath)
    const f1 = new Date(s1.mtimeMs + 1000)
    await utimes(filePath, f1, f1)

    const r = await guard.maybeRefresh(filePath)
    expect(r.reloaded).toBe(true)
    expect(r.content).toBe('v1-baselineX\n')
    expect(guard.getReloadCount(filePath)).toBe(1)
  })

  it('连续两次真实变更（事件间隔到达）→ 各重建 1 次（电平收敛，丢事件自愈语义基础）', async () => {
    await guard.seedFingerprint(filePath)
    await writeFile(filePath, 'v2-a\n', 'utf-8')
    expect((await guard.maybeRefresh(filePath)).reloaded).toBe(true)
    await writeFile(filePath, 'v3-b\n', 'utf-8')
    // 强制 mtime 推进（GN-004 M-1 修复）：两次写同长度且同毫秒窗口时 stat 双键不疑变即短路，
    // utimes 显式模拟「事件间隔到达」——不依赖 OS 时钟毫秒推进，消除时序脆弱
    const s2 = await stat(filePath)
    const f2 = new Date(s2.mtimeMs + 1000)
    await utimes(filePath, f2, f2)
    expect((await guard.maybeRefresh(filePath)).reloaded).toBe(true)
    expect(guard.getReloadCount(filePath)).toBe(2)
  })

  it('未 seed 的路径 maybeRefresh → 以当前磁盘为准建立指纹且不重建', async () => {
    const r = await guard.maybeRefresh(filePath)
    expect(r.reloaded).toBe(false)
    const content = await readFile(filePath, 'utf-8')
    expect(r.hash).toBeTruthy()
    expect(content).toBe('v1-baseline\n')
    expect(guard.getReloadCount(filePath)).toBe(0)
  })
})

describe('O-2 stat-only（E2.4-②：>2MB 文件不做全文 MD5——GN-004 O-2 承载）', () => {
  let dir: string
  let guard: FileViewGuard
  const BIG = 2 * 1024 * 1024

  beforeEach(async () => {
    dir = await mkdtemp(join(tmpdir(), 'ide-panel-guard-big-'))
    guard = new FileViewGuard()
  })

  afterEach(async () => {
    await rm(dir, { recursive: true, force: true })
  })

  it('>2MB 文件 stat 变化 → reloaded:true 且 content 缺省（零全文读）', async () => {
    const big = join(dir, 'big.log')
    await writeFile(big, 'x'.repeat(BIG + 100), 'utf-8')
    const seeded = await guard.seedFingerprint(big)
    expect(seeded.size).toBeGreaterThan(BIG)

    // 内容变更（size 变化 → stat 疑变）
    await writeFile(big, 'y'.repeat(BIG + 200), 'utf-8')
    const r = await guard.maybeRefresh(big)
    expect(r.reloaded).toBe(true)
    // stat-only 语义：不读全文——content 必须缺省（渲染层显式「内容可能已变」提示的契约面）
    expect(r.content).toBeUndefined()
    expect(r.hash).toBe('')
    expect(guard.getReloadCount(big)).toBe(1)
  })

  it('>2MB 文件 stat 不变（重放/touch-同键）→ reloaded:false 零成本吸收', async () => {
    const big = join(dir, 'big2.log')
    await writeFile(big, 'z'.repeat(BIG + 100), 'utf-8')
    await guard.seedFingerprint(big)
    const r1 = await guard.maybeRefresh(big)
    const r2 = await guard.maybeRefresh(big)
    expect(r1.reloaded).toBe(false)
    expect(r2.reloaded).toBe(false)
    expect(guard.getReloadCount(big)).toBe(0)
  })

  it('≤2MB 文件走全文指纹路径不受影响（同 guard 双档并存）', async () => {
    const small = join(dir, 'small.txt')
    await writeFile(small, 'v1\n', 'utf-8')
    await guard.seedFingerprint(small)
    await writeFile(small, 'v2-longer-content\n', 'utf-8')
    const r = await guard.maybeRefresh(small)
    expect(r.reloaded).toBe(true)
    expect(r.content).toBe('v2-longer-content\n')
    expect(r.hash).toMatch(/^[0-9a-f]{32}$/)
  })
})

// 2026-12-05：GBK 文件指纹一致性（变更档 20261205_模块0_IDE面板文件编码鲁棒性.md）。
// 红先证：旧实现 utf-8 读 GBK 得替换串 → hash ≠ md5OfContent(正确文本)。
describe('FileViewGuard GBK 编码指纹（探测解码后 MD5）', () => {
  let dir: string
  let guard: FileViewGuard

  function gbkBody(): string {
    const lines: string[] = ['@echo off', 'REM 座签活测一键启动']
    for (let i = 0; i < 40; i++) lines.push(`set V${i}=D:\\\\x\\\\y${i}`)
    return `${lines.join('\r\n')}\r\n`
  }

  beforeEach(async () => {
    dir = await mkdtemp(join(tmpdir(), 'ide-panel-guard-gbk-'))
    guard = new FileViewGuard()
  })

  afterEach(async () => {
    await rm(dir, { recursive: true, force: true })
  })

  it('seed GBK 文件 → hash = md5OfContent(正确解码文本)', async () => {
    const body = gbkBody()
    const file = join(dir, 'launcher.bat')
    await writeFile(file, iconv.encode(body, 'GB18030'))
    const seeded = await guard.seedFingerprint(file)
    expect(seeded.hash).toBe(md5OfContent(body))
  })

  it('GBK 内容未变（touch）→ 不重建且 hash 稳定；内容变 → 重建出正确文本', async () => {
    const body = gbkBody()
    const file = join(dir, 'launcher.bat')
    await writeFile(file, iconv.encode(body, 'GB18030'))
    await guard.seedFingerprint(file)

    // 同内容重写 + 强制 mtime 推进 → touch 语义：不重建
    await writeFile(file, iconv.encode(body, 'GB18030'))
    const s1 = await stat(file)
    const f1 = new Date(s1.mtimeMs + 1000)
    await utimes(file, f1, f1)
    const same = await guard.maybeRefresh(file)
    expect(same.reloaded).toBe(false)
    expect(same.hash).toBe(md5OfContent(body))

    // 内容变（GBK）→ 重建 + content 为正确中文
    const changed = `${body}echo 完成\r\n`
    await writeFile(file, iconv.encode(changed, 'GB18030'))
    const s2 = await stat(file)
    const f2 = new Date(s2.mtimeMs + 1000)
    await utimes(file, f2, f2)
    const r = await guard.maybeRefresh(file)
    expect(r.reloaded).toBe(true)
    expect(r.content).toBe(changed)
    expect(r.content?.includes('\uFFFD')).toBe(false)
  })
})

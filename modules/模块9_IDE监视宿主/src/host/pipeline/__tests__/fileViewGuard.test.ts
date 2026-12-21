// fileViewGuard 行为测试（搬迁语义保持 + expectWrite 增量；真实临时文件，非 mock fs）。
import { mkdtempSync, rmSync, utimesSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

import { afterEach, beforeEach, describe, expect, it } from 'vitest'

import type { ProbeRecord } from '../../../shared/perfProbe'
import { createFullProbe } from '../../../shared/perfProbe'
import { FileViewGuard, STAT_ONLY_MAX_BYTES } from '../fileViewGuard'

describe('FileViewGuard（E2 磁盘指纹闸门 + expectWrite 预期写吸收）', () => {
  let dir: string
  let file: string

  beforeEach(() => {
    dir = mkdtempSync(join(tmpdir(), 'g3a-guard-'))
    file = join(dir, 'view.md')
    writeFileSync(file, 'v1')
  })

  afterEach(() => {
    rmSync(dir, { recursive: true, force: true })
  })

  it('首载建基线不重建；无变化事件零成本吸收', async () => {
    const g = new FileViewGuard()
    await g.seedFingerprint(file)
    const r = await g.maybeRefresh(file)
    expect(r.reloaded).toBe(false)
    expect(r.hash).not.toBe('')
    expect(g.getReloadCount(file)).toBe(0)
  })

  it('未 seed 路径以当前磁盘建基线（不重建）', async () => {
    const g = new FileViewGuard()
    const r = await g.maybeRefresh(file)
    expect(r.reloaded).toBe(false)
  })

  it('内容变化 → reloaded:true 携新内容与 hash；同一事件重放 3 次 → 重建恰好 1 次（E2.3）', async () => {
    const g = new FileViewGuard()
    await g.seedFingerprint(file)
    await new Promise((r) => setTimeout(r, 20)) // 确保 mtime 分辨率可辨
    writeFileSync(file, 'v2-changed')
    const r1 = await g.maybeRefresh(file)
    expect(r1.reloaded).toBe(true)
    expect(r1.content).toBe('v2-changed')
    const r2 = await g.maybeRefresh(file)
    const r3 = await g.maybeRefresh(file)
    expect(r2.reloaded).toBe(false)
    expect(r3.reloaded).toBe(false)
    expect(g.getReloadCount(file)).toBe(1)
  })

  it('touch 形态（mtime 变内容不变）→ 零重建 + stat 基线更新', async () => {
    const g = new FileViewGuard()
    await g.seedFingerprint(file)
    const future = new Date(Date.now() + 5000)
    utimesSync(file, future, future)
    const r = await g.maybeRefresh(file)
    expect(r.reloaded).toBe(false)
    expect(g.getReloadCount(file)).toBe(0)
  })

  it('O-2 stat-only 档：>2MB 文件 stat 变化即重建（content 缺省、hash 空串）', async () => {
    const big = join(dir, 'big.bin')
    writeFileSync(big, 'x'.repeat(STAT_ONLY_MAX_BYTES + 1024))
    const g = new FileViewGuard()
    const seed = await g.seedFingerprint(big)
    expect(seed.hash).toBe('')
    await new Promise((r) => setTimeout(r, 20))
    writeFileSync(big, 'y'.repeat(STAT_ONLY_MAX_BYTES + 2048))
    const r = await g.maybeRefresh(big)
    expect(r.reloaded).toBe(true)
    expect(r.hash).toBe('')
    expect(r.content).toBeUndefined()
  })

  it('expectWrite：窗口内首事件吸收（不重建）且基线已按磁盘现值重建；后续外部变更正常重建', async () => {
    const g = new FileViewGuard()
    await g.seedFingerprint(file)
    g.expectWrite(file)
    await new Promise((r) => setTimeout(r, 20))
    writeFileSync(file, 'panel-self-write') // 面板自身写盘
    const absorbed = await g.maybeRefresh(file)
    expect(absorbed.reloaded).toBe(false) // 吸收：不回环重建
    expect(g.getReloadCount(file)).toBe(0)
    // 基线已重建——重放不再触发
    const replay = await g.maybeRefresh(file)
    expect(replay.reloaded).toBe(false)
    // 窗口外（登记已消费）外部真实变更 → 正常重建
    await new Promise((r) => setTimeout(r, 20))
    writeFileSync(file, 'external-change')
    const external = await g.maybeRefresh(file)
    expect(external.reloaded).toBe(true)
    expect(external.content).toBe('external-change')
    expect(g.getReloadCount(file)).toBe(1)
  })

  it('expectWrite 窗口过期 → 按普通事件求值（不误吸收）', async () => {
    let now = 1_000_000
    const g = new FileViewGuard({ now: () => now })
    await g.seedFingerprint(file)
    g.expectWrite(file, 100) // 窗口 100ms
    now += 5000 // 窗口已过
    await new Promise((r) => setTimeout(r, 20))
    writeFileSync(file, 'late-external')
    const r = await g.maybeRefresh(file)
    expect(r.reloaded).toBe(true)
  })

  it('forget 清指纹与预期写登记；unlink 后重 add 重建基线', async () => {
    const g = new FileViewGuard()
    await g.seedFingerprint(file)
    g.expectWrite(file)
    g.forget(file)
    const r = await g.maybeRefresh(file) // 未 seed → 建基线不重建
    expect(r.reloaded).toBe(false)
    expect(g.getReloadCount(file)).toBe(0)
  })

  it('t2_guard 打点：FullProbe 下返回处逐次打点（边界回调纪律）', async () => {
    const recs: ProbeRecord[] = []
    const g = new FileViewGuard({ probe: createFullProbe((r) => recs.push(r)) })
    await g.seedFingerprint(file)
    await g.maybeRefresh(file)
    await g.maybeRefresh(file)
    expect(recs.filter((r) => r.point === 't2_guard')).toHaveLength(2)
  })
})

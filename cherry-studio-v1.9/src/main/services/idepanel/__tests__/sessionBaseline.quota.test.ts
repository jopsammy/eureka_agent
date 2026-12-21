/**
 * 会话基线滚动回收（有界配额）· 通道 A 红先证。
 *
 * 变更档：.trae/documents/20261123_模块8_基线滚动回收.md（模块8-20261123-01）。
 *
 * 人类裁决：diff 快照界 = 个位数 G 以内；回收必须是**代码级自动回收**（有界）。
 *
 * 本文件钉住：
 * - a 核心红先证：30×50MB=1.5GB 假 `.snap` → 回收至 ≤1GiB，保留最新会话、淘汰最旧；
 * - b 永不淘汰当前会话：受保护会话即使最旧也保留；
 * - c 只回收内容目录、保留 `.json` 清单（sessionDiff 语义/返回值不变）；
 * - d env 覆盖配额；
 * - e 轻量门：缓存命中且未超阈值时不再遍历（O(1) 早退）。
 *
 * 红先证：改前代码无 `enforceBaselineQuota` / `baselineContentBytes` 导出 → a 断言红
 * （动态导入，避免 collect 期炸）。实现后 GREEN。
 */
import { mkdir, mkdtemp, open, rm, stat, utimes, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { afterEach, describe, expect, it } from 'vitest'

const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'
const MIB = 1024 * 1024
const GIB = 1024 * MIB

interface EvictionRecord {
  sessionId: string
  freedBytes: number
  remainingBytes: number
}
interface QuotaResult {
  enforced: boolean
  beforeBytes: number
  afterBytes: number
  evicted: EvictionRecord[]
  skipped: string[]
}
interface QuotaModule {
  enforceBaselineQuota?: (baselinesDir: string, protectSessionId?: string) => Promise<QuotaResult>
  maybeEnforceBaselineQuota?: (baselinesDir: string, protectSessionId?: string) => Promise<QuotaResult | null>
  baselineContentBytes?: (baselinesDir: string) => Promise<number>
  baselineQuotaBytes?: () => number
  resetBaselineQuotaCacheForTest?: () => void
}

async function quota(): Promise<QuotaModule> {
  return (await import('../sessionBaseline')) as unknown as QuotaModule
}

async function exists(p: string): Promise<boolean> {
  try {
    await stat(p)
    return true
  } catch {
    return false
  }
}

/** 造一个 ~bytes 字节的假会话快照目录（稀疏/填充；目录 mtime = mtimeSec）。 */
async function createSnap(dir: string, sessionId: string, bytes: number, mtimeSec: number): Promise<void> {
  const snap = join(dir, `${sessionId}.snap`)
  await mkdir(snap, { recursive: true })
  const fh = await open(join(snap, 'payload.bin'), 'w')
  try {
    await fh.truncate(bytes)
  } finally {
    await fh.close()
  }
  await utimes(snap, mtimeSec, mtimeSec)
}

const envSnapshot = new Map<string, string | undefined>()
function setEnv(key: string, value: string): void {
  if (!envSnapshot.has(key)) envSnapshot.set(key, process.env[key])
  process.env[key] = value
}
function restoreEnv(): void {
  for (const [key, value] of envSnapshot) {
    if (value === undefined) delete process.env[key]
    else process.env[key] = value
  }
  envSnapshot.clear()
}

afterEach(async () => {
  restoreEnv()
  const mod = await quota()
  mod.resetBaselineQuotaCacheForTest?.()
})

describe('会话基线滚动回收（有界配额）', () => {
  it(
    'a 红先证：30×50MB=1.5GB → 回收至 ≤1GiB，保留最新会话、淘汰最旧',
    async () => {
      const mod = await quota()
      expect(typeof mod.enforceBaselineQuota, '改前红：enforceBaselineQuota 不存在').toBe('function')
      expect(typeof mod.baselineContentBytes, '改前红：baselineContentBytes 不存在').toBe('function')
      const dir = await mkdtemp(join(tmpRoot, 'sb-quota-a-'))
      try {
        const baseSec = Math.floor(Date.now() / 1000) - 30 * 3600
        for (let i = 0; i < 30; i += 1) {
          await createSnap(dir, `sess-q-${String(i).padStart(2, '0')}`, 50 * MIB, baseSec + i * 3600)
        }
        const before = await mod.baselineContentBytes!(dir)
        expect(before, '30×50MB 总量').toBeGreaterThan(1.4e9)

        const newest = 'sess-q-29'
        const res = await mod.enforceBaselineQuota!(dir, newest)
        const after = await mod.baselineContentBytes!(dir)

        expect(after, '回收后 ≤ 默认 1GiB').toBeLessThanOrEqual(GIB)
        expect(after).toBeLessThan(before)
        expect(await exists(join(dir, `${newest}.snap`)), '最新会话保留').toBe(true)
        expect(await exists(join(dir, 'sess-q-00.snap')), '最旧会话被淘汰').toBe(false)
        expect(res.evicted.length).toBeGreaterThan(0)
        expect(res.evicted[0].sessionId).toBe('sess-q-00')
        // 结构化日志字段：sessionId / freedBytes / remainingBytes
        expect(res.evicted[0].freedBytes).toBeGreaterThan(0)
        expect(res.evicted[0].remainingBytes).toBeLessThan(before)
      } finally {
        await rm(dir, { recursive: true, force: true })
      }
    },
    120_000
  )

  it('b 永不淘汰当前会话：受保护会话即使最旧也保留', async () => {
    const mod = await quota()
    expect(typeof mod.enforceBaselineQuota, '改前红').toBe('function')
    setEnv('EUREKA_IDE_BASELINE_MAX_BYTES', String(100 * MIB))
    const dir = await mkdtemp(join(tmpRoot, 'sb-quota-b-'))
    try {
      const baseSec = Math.floor(Date.now() / 1000) - 10 * 3600
      for (let i = 0; i < 5; i += 1) {
        await createSnap(dir, `sess-p-${i}`, 50 * MIB, baseSec + i * 3600)
      }
      const protectedOldest = 'sess-p-0'
      await mod.enforceBaselineQuota!(dir, protectedOldest)
      const after = await mod.baselineContentBytes!(dir)
      expect(after).toBeLessThanOrEqual(150 * MIB) // 受保护者 + 最新一篇
      expect(await exists(join(dir, `${protectedOldest}.snap`)), '受保护会话未被删').toBe(true)
      expect(await exists(join(dir, 'sess-p-4.snap')), '最新会话保留').toBe(true)
      expect(await exists(join(dir, 'sess-p-1.snap')), '中间的旧会话被淘汰').toBe(false)
    } finally {
      await rm(dir, { recursive: true, force: true })
    }
  })

  it('c 只回收内容目录、保留 .json 清单（diff 语义不变）', async () => {
    const mod = await quota()
    expect(typeof mod.enforceBaselineQuota, '改前红').toBe('function')
    setEnv('EUREKA_IDE_BASELINE_MAX_BYTES', String(100 * MIB))
    const dir = await mkdtemp(join(tmpRoot, 'sb-quota-c-'))
    try {
      const baseSec = Math.floor(Date.now() / 1000) - 10 * 3600
      for (let i = 0; i < 3; i += 1) {
        await createSnap(dir, `sess-m-${i}`, 50 * MIB, baseSec + i * 3600)
        await writeFile(join(dir, `sess-m-${i}.json`), JSON.stringify({ sessionId: `sess-m-${i}`, files: [] }), 'utf-8')
      }
      await mod.enforceBaselineQuota!(dir, 'sess-m-2')
      expect(await exists(join(dir, 'sess-m-0.snap')), '最旧内容目录被回收').toBe(false)
      expect(await exists(join(dir, 'sess-m-0.json')), '清单保留（diff 仍可用）').toBe(true)
      const after = await mod.baselineContentBytes!(dir)
      expect(after).toBeLessThanOrEqual(100 * MIB)
    } finally {
      await rm(dir, { recursive: true, force: true })
    }
  })

  it('d env 覆盖：EUREKA_IDE_BASELINE_MAX_BYTES', async () => {
    const mod = await quota()
    expect(typeof mod.baselineQuotaBytes, '改前红').toBe('function')
    const saved = process.env.EUREKA_IDE_BASELINE_MAX_BYTES
    try {
      delete process.env.EUREKA_IDE_BASELINE_MAX_BYTES
      expect(mod.baselineQuotaBytes!()).toBe(GIB)
      process.env.EUREKA_IDE_BASELINE_MAX_BYTES = String(256 * MIB)
      expect(mod.baselineQuotaBytes!()).toBe(256 * MIB)
    } finally {
      if (saved === undefined) delete process.env.EUREKA_IDE_BASELINE_MAX_BYTES
      else process.env.EUREKA_IDE_BASELINE_MAX_BYTES = saved
    }
  })

  it('e 轻量门：未超阈值时首次计量后缓存命中直接早退（不再遍历）', async () => {
    const mod = await quota()
    expect(typeof mod.maybeEnforceBaselineQuota, '改前红').toBe('function')
    const dir = await mkdtemp(join(tmpRoot, 'sb-quota-e-'))
    try {
      await createSnap(dir, 'sess-e-0', 1 * MIB, Math.floor(Date.now() / 1000))
      const first = await mod.maybeEnforceBaselineQuota!(dir, 'sess-e-0')
      expect(first?.enforced).toBe(false)
      const second = await mod.maybeEnforceBaselineQuota!(dir, 'sess-e-0')
      expect(second, '缓存命中：未超阈值不再计量/回收').toBeNull()
    } finally {
      await rm(dir, { recursive: true, force: true })
    }
  })

  it('f 触发点：sessionDiff 前预检回收（保护当前会话，diff 返回不变）', async () => {
    const mod = await quota()
    expect(typeof mod.enforceBaselineQuota, '改前红').toBe('function')
    const { captureBaseline, sessionDiff } = (await import('../sessionBaseline')) as unknown as {
      captureBaseline: (d: string, root: string, sid: string) => Promise<{ baselineId: string; fileCount: number }>
      sessionDiff: (d: string, sid: string) => Promise<{ changed: unknown[]; baselineId: string }>
    }
    setEnv('EUREKA_IDE_BASELINE_MAX_BYTES', String(60 * MIB))
    const root = await mkdtemp(join(tmpRoot, 'sb-quota-f-root-'))
    const dir = await mkdtemp(join(tmpRoot, 'sb-quota-f-base-'))
    try {
      await writeFile(join(root, 'keep.txt'), 'same\n', 'utf-8')
      const sid = 'sess-real'
      const cap = await captureBaseline(dir, root, sid)
      mod.resetBaselineQuotaCacheForTest?.()
      // 3 个更旧的 50MB 假会话，把内容推过 60MiB 阈值
      const oldSec = Math.floor(Date.now() / 1000) - 10 * 3600
      for (let i = 0; i < 3; i += 1) {
        await createSnap(dir, `sess-fake-${i}`, 50 * MIB, oldSec + i * 3600)
      }
      const before = await mod.baselineContentBytes!(dir)
      expect(before).toBeGreaterThan(60 * MIB)

      const res = await sessionDiff(dir, sid)
      // diff 返回形状不变（baselineId 回指 + changed 数组）
      expect(res.baselineId).toBe(cap.baselineId)
      expect(Array.isArray(res.changed)).toBe(true)
      // 预检已回收至阈值，且当前会话内容目录未被删
      const after = await mod.baselineContentBytes!(dir)
      expect(after).toBeLessThanOrEqual(60 * MIB)
      expect(await exists(join(dir, `${sid}.snap`)), '当前会话 snap 保留').toBe(true)
      expect(await exists(join(dir, 'sess-fake-0.snap')), '更旧假会话被回收').toBe(false)
      expect(await exists(join(dir, `${sid}.json`)), '当前会话清单保留').toBe(true)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(dir, { recursive: true, force: true })
    }
  })
})

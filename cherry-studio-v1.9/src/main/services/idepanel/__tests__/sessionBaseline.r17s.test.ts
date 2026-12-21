/**
 * F21 R17 lane S：发送入口修复——`captureBaseline` 异步化（解除首次发送阻塞）· 通道 A 红先证。
 *
 * 变更档：.trae/documents/20261011_模块8_R17发送入口基线异步化.md（模块8-20261011-04）。
 * 发端：D3 lane 定位（test_reports/f21/r17/d3/REPORT.md）——首发送 5.094s（92.7%）=
 * captureBaseline 被 sendKernelPrompt 前同步 await；修复 = fire-and-forget + 单飞 +
 * 有限状态（pending/ready/failed）+ 轮快照就绪门 + 失败负缓存。
 *
 * 覆盖（本文件钉主进程侧）：
 * - a 异步不阻塞：wiring handler 不等待捕获完成（hook 1 tick 内返回、捕获仍 pending、
 *   终态 ready / fileCount 正确）——改前红：捕获完成前 hook 不返回；
 * - b 单飞：并发 ensure 共享同一 promise / outcome；
 * - c 幂等 ready 复用：ready 后 ensure 零 IO 复用（capturedAt 不变，不重捕获）；
 * - d 失败负缓存 + 过窗重试（env 窗）+ 不伪造（无清单 → sessionDiff 仍 BaselineNotFoundError）；
 * - e 轮快照就绪门：基线未就绪（轮1 在途）→ 轮快照跳过（probe 保留）；基线 ready 后
 *   轮2 恢复（rotate 语义完好）；
 * - f 插桩 env 门控：默认关零 debug 行；EUREKA_PERF_TRACE=1 时四段计时单行。
 *
 * 红先证：RED-1 = 本文件对改前代码跑（新导出缺失红 + 行为红）；
 * RED-2 = 逆向 wiring 同步版实跑（a/e 行为断言红）；RED-3 = 逆向插桩门控（f1 红）。
 * 证据 test_reports/f21/r17/s/。
 */
import { mkdir, mkdtemp, readFile, rm, stat, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { afterEach, describe, expect, it, vi } from 'vitest'

import { loggerService } from '@logger'

import {
  BaselineNotFoundError,
  captureBaseline,
  captureRoundSnapshot,
  idePanelBaselineWiring,
  readBaseline,
  resetBeforeFirstPromptHandlers,
  roundSnapshotRoot,
  runBeforeFirstPrompt,
  sessionDiff
} from '../sessionBaseline'

const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

/** R17S 新导出（改前不存在——可选访问，红来自断言而非 collect 炸）。 */
type CaptureOutcome = { ok: true; baselineId: string; fileCount: number } | { ok: false; error: string }
interface R17SModule {
  ensureBaselineCaptured?: (baselinesDir: string, root: string, sessionId: string) => Promise<CaptureOutcome>
  getBaselineCaptureState?: (baselinesDir: string, sessionId: string) => 'none' | 'pending' | 'ready' | 'failed'
  resetBaselineCaptureRecords?: () => void
}

async function r17s(): Promise<R17SModule> {
  return (await import('../sessionBaseline')) as unknown as R17SModule
}

/** 镜像路径（与实现同构：toPosix + 去 ':'；见 sessionBaseline.ts mirrorEntryPath）。 */
function mirrorEntry(absPath: string): string {
  return absPath.replaceAll('\\', '/').replaceAll(':', '')
}

async function fileExists(p: string): Promise<boolean> {
  try {
    await stat(p)
    return true
  } catch {
    return false
  }
}

async function writeManyFiles(dir: string, count: number): Promise<void> {
  await mkdir(dir, { recursive: true })
  for (let i = 0; i < count; i += 1) {
    await writeFile(join(dir, `f${i}.txt`), `payload-${i}\n`, 'utf-8')
  }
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
  vi.restoreAllMocks()
  restoreEnv()
  resetBeforeFirstPromptHandlers()
  const mod = await r17s()
  mod.resetBaselineCaptureRecords?.()
})

describe('R17S 异步基线捕获调度（ensureBaselineCaptured / getBaselineCaptureState）', () => {
  it('a 异步不阻塞：hook 1 tick 内返回、捕获仍 pending；终态 ready 且 fileCount 正确', async () => {
    const mod = await r17s()
    expect(typeof mod.ensureBaselineCaptured, '改前红：ensureBaselineCaptured 不存在').toBe('function')
    expect(typeof mod.getBaselineCaptureState, '改前红：getBaselineCaptureState 不存在').toBe('function')
    const root = await mkdtemp(join(tmpRoot, 'r17s-a-root-'))
    const baselines = await mkdtemp(join(tmpRoot, 'r17s-a-base-'))
    const sid = 'sess-r17s-a'
    const unwire = idePanelBaselineWiring(baselines)
    let hookDone: Promise<void> | null = null
    try {
      // 大目录（400 文件）确保捕获无法在 1 tick 内完成——窗口判据
      await writeManyFiles(root, 400)

      hookDone = runBeforeFirstPrompt({ sessionId: sid, root })
      let hookResolved = false
      void hookDone.then(() => {
        hookResolved = true
      })
      await new Promise((r) => setImmediate(r))

      // 核心判据：发送前置 hook 不等待捕获完成（改前：捕获完成前 hook 不返回）
      expect(hookResolved, 'hook 未等待捕获（fire-and-forget）').toBe(true)
      expect(mod.getBaselineCaptureState!(baselines, sid), '捕获在途').toBe('pending')

      // 终态：捕获后台完成（单飞：第二次调用复用同一在途 promise）
      const outcome = await mod.ensureBaselineCaptured!(baselines, root, sid)
      expect(outcome.ok).toBe(true)
      if (outcome.ok) expect(outcome.fileCount, '全量捕获完成（400 文件）').toBe(400)
      expect(mod.getBaselineCaptureState!(baselines, sid)).toBe('ready')
      const manifest = await readBaseline(baselines, sid)
      expect(manifest.files.length).toBe(400)
    } finally {
      unwire()
      // 等 hook 链完成（改后：已即时返回；RED-2 逆向同步版：等待后台全量捕获落定——
      // 防「断言红后被清理竞态 ENOTEMPTY 遮盖」）
      if (hookDone) await hookDone.catch(() => undefined)
      await rm(root, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 })
      await rm(baselines, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 })
    }
  }, 30_000)

  it('b 单飞：并发 ensure 共享同一 promise 与 outcome', async () => {
    const mod = await r17s()
    expect(typeof mod.ensureBaselineCaptured, '改前红：ensureBaselineCaptured 不存在').toBe('function')
    const root = await mkdtemp(join(tmpRoot, 'r17s-b-root-'))
    const baselines = await mkdtemp(join(tmpRoot, 'r17s-b-base-'))
    try {
      await writeFile(join(root, 'x.txt'), 'v1\n', 'utf-8')
      const p1 = mod.ensureBaselineCaptured!(baselines, root, 'sess-r17s-b')
      const p2 = mod.ensureBaselineCaptured!(baselines, root, 'sess-r17s-b')
      expect(p2, '并发调用共享同一在途 promise（单飞）').toBe(p1)
      const o1 = await p1
      const o2 = await p2
      expect(o2, '同一 outcome').toBe(o1)
      expect(o1.ok).toBe(true)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  }, 15_000)

  it('c 幂等 ready 复用：ready 后 ensure 不重捕获（capturedAt 不变）', async () => {
    const mod = await r17s()
    expect(typeof mod.ensureBaselineCaptured, '改前红：ensureBaselineCaptured 不存在').toBe('function')
    const root = await mkdtemp(join(tmpRoot, 'r17s-c-root-'))
    const baselines = await mkdtemp(join(tmpRoot, 'r17s-c-base-'))
    const sid = 'sess-r17s-c'
    try {
      await writeFile(join(root, 'x.txt'), 'v1\n', 'utf-8')
      const o1 = await mod.ensureBaselineCaptured!(baselines, root, sid)
      expect(o1.ok).toBe(true)
      const m1 = await readBaseline(baselines, sid)

      // ready 后磁盘变化（模拟会话内改动）——ensure 复用既有基线，不重捕获
      await writeFile(join(root, 'x.txt'), 'v2-changed\n', 'utf-8')
      const o2 = await mod.ensureBaselineCaptured!(baselines, root, sid)
      expect(o2.ok).toBe(true)
      if (o1.ok && o2.ok) expect(o2.baselineId).toBe(o1.baselineId)
      const m2 = await readBaseline(baselines, sid)
      expect(m2.capturedAt, '幂等：不覆盖既有基线').toBe(m1.capturedAt)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  }, 15_000)

  it('d 失败负缓存 + 过窗重试（env 窗）+ 无清单不伪造（sessionDiff 仍 BaselineNotFoundError）', async () => {
    const mod = await r17s()
    expect(typeof mod.ensureBaselineCaptured, '改前红：ensureBaselineCaptured 不存在').toBe('function')
    setEnv('EUREKA_BASELINE_CAPTURE_RETRY_MS', '80')
    const base = await mkdtemp(join(tmpRoot, 'r17s-d-'))
    const root = await mkdtemp(join(tmpRoot, 'r17s-d-root-'))
    try {
      await writeFile(join(root, 'x.txt'), 'v1\n', 'utf-8')
      // 失败注入：baselinesDir 指向「文件下的子路径」——mkdir 必 ENOTDIR 抛错
      const blocker = join(base, 'blocker-file')
      await writeFile(blocker, 'x\n', 'utf-8')
      const badDir = join(blocker, 'nested')

      const o1 = await mod.ensureBaselineCaptured!(badDir, root, 'sess-r17s-d')
      expect(o1.ok, '捕获失败（不 reject，返回 failed outcome）').toBe(false)

      // 负缓存窗内：同一 outcome 复用（未重试）
      const o2 = await mod.ensureBaselineCaptured!(badDir, root, 'sess-r17s-d')
      expect(o2, '负缓存窗内不重试（同一 outcome）').toBe(o1)

      // 过窗：重试发生（新 outcome 对象）
      await new Promise((r) => setTimeout(r, 150))
      const o3 = await mod.ensureBaselineCaptured!(badDir, root, 'sess-r17s-d')
      expect(o3, '过窗后重试（新一次尝试）').not.toBe(o1)
      expect(o3.ok).toBe(false)

      // 不伪造：无清单会话的 diff 语义不变（仍走既有 NOT_FOUND 降级面）
      const cleanDir = await mkdtemp(join(tmpRoot, 'r17s-d-clean-'))
      try {
        await expect(sessionDiff(cleanDir, 'ghost-no-manifest')).rejects.toBeInstanceOf(BaselineNotFoundError)
      } finally {
        await rm(cleanDir, { recursive: true, force: true })
      }
    } finally {
      await rm(base, { recursive: true, force: true })
      await rm(root, { recursive: true, force: true })
    }
  }, 20_000)

  it('e 轮快照就绪门：基线在途时轮快照跳过（probe 保留）；ready 后轮2 恢复（rotate 完好）', async () => {
    const mod = await r17s()
    const root = await mkdtemp(join(tmpRoot, 'r17s-e-root-'))
    const baselines = await mkdtemp(join(tmpRoot, 'r17s-e-base-'))
    const sid = 'sess-r17s-e'
    const unwire = idePanelBaselineWiring(baselines)
    try {
      await writeFile(join(root, 'f.txt'), 'v1\n', 'utf-8')
      const roundRoot = roundSnapshotRoot(baselines, sid)
      // 预置「上一轮轮快照」探针——若轮1 执行了轮快照，rotate 会删除它
      await mkdir(roundRoot, { recursive: true })
      const probe = join(roundRoot, 'probe-keep.txt')
      await writeFile(probe, 'keep\n', 'utf-8')

      // 轮1：基线在途（本 tick 内不可能 ready）→ 轮快照跳过
      await runBeforeFirstPrompt({ sessionId: sid, root })
      expect(await fileExists(probe), '轮1（基线未就绪）轮快照跳过——probe 未被 rotate 删除').toBe(true)

      // 等基线上盘（模拟捕获后台完成）
      const outcome = await mod.ensureBaselineCaptured!(baselines, root, sid)
      expect(outcome.ok).toBe(true)
      expect(mod.getBaselineCaptureState!(baselines, sid)).toBe('ready')

      // 轮1 内改动 → 轮2：就绪 → 轮快照执行（rotate 删 probe + 捕获轮起点内容）
      await writeFile(join(root, 'f.txt'), 'v2-round1\n', 'utf-8')
      await runBeforeFirstPrompt({ sessionId: sid, root })
      expect(await fileExists(probe), '就绪后轮快照恢复（rotate 清除上一轮陈旧）').toBe(false)
      const roundEntry = join(roundRoot, mirrorEntry(join(root, 'f.txt')))
      expect(await readFile(roundEntry, 'utf-8'), '轮2 起点内容 = 轮1 净变化基准').toBe('v2-round1\n')
    } finally {
      unwire()
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  }, 20_000)

  it('f 插桩 env 门控：默认关零 debug 行；EUREKA_PERF_TRACE=1 时四段计时单行', async () => {
    const spy = vi.spyOn(loggerService, 'debug')
    const root = await mkdtemp(join(tmpRoot, 'r17s-f-root-'))
    const baselines = await mkdtemp(join(tmpRoot, 'r17s-f-base-'))
    const perfCalls = (): unknown[][] => spy.mock.calls.filter((c) => String(c[0]).includes('perf trace'))
    try {
      await writeFile(join(root, 'x.txt'), 'v1\n', 'utf-8')

      // 默认关（env 未设）：捕获 + 轮快照全程零 perf debug 行（不扰生产）
      if (!envSnapshot.has('EUREKA_PERF_TRACE')) envSnapshot.set('EUREKA_PERF_TRACE', process.env.EUREKA_PERF_TRACE)
      delete process.env.EUREKA_PERF_TRACE
      await captureBaseline(baselines, root, 'sess-r17s-f-off')
      await captureRoundSnapshot(baselines, 'sess-r17s-f-off')
      expect(perfCalls().length, '默认关：零 perf 行').toBe(0)

      // 开启：捕获一行 + 轮快照一行，载荷含四段计时数字字段
      process.env.EUREKA_PERF_TRACE = '1'
      await writeFile(join(root, 'y.txt'), 'v2\n', 'utf-8')
      await captureBaseline(baselines, root, 'sess-r17s-f-on')
      await captureRoundSnapshot(baselines, 'sess-r17s-f-on')
      const calls = perfCalls()
      expect(calls.length, '开启：baseline + round 各一行').toBeGreaterThanOrEqual(2)
      const baselinePayload = calls.find((c) => String(c[0]).includes('baseline'))?.[1] as Record<
        string,
        unknown
      >
      expect(baselinePayload).toBeTruthy()
      for (const field of ['totalMs', 'fingerprintMs', 'snapWriteMs', 'sortMs', 'manifestWriteMs', 'fileCount']) {
        expect(typeof baselinePayload[field], `插桩字段 ${field} 为数字`).toBe('number')
      }
      const roundPayload = calls.find((c) => String(c[0]).includes('round'))?.[1] as Record<string, unknown>
      expect(roundPayload).toBeTruthy()
      for (const field of ['totalMs', 'dirtyCount', 'capturedCount', 'capturedBytes']) {
        expect(typeof roundPayload[field], `轮快照插桩字段 ${field} 为数字`).toBe('number')
      }
    } finally {
      spy.mockRestore()
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  }, 20_000)
})

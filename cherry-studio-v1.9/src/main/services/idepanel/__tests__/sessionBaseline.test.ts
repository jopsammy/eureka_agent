/**
 * E18 会话基准测试（S4.5 T14 · Batch 2，设计书 v2 E18 + 勘误 R-04）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C2人机协同交互面落地.md §3.3（先红后绿）。
 *
 * 覆盖（E18 验收①②③）：
 * - 基线快照完整性（captureBaseline 落 {path, mtime, size, hash} 清单 + 幂等）；
 * - 基线竞态（验收①）：runBeforeFirstPrompt 顺序前置——先落清单再发首指令
 *   （handler 依序 await，顺序断言）；
 * - sessionDiff 与磁盘真值一致（验收②：modified/added/deleted 三值）；
 * - >2MB 文件 stat-only（E18 翻车点「清单膨胀」实施权衡：hash 缺省 + stat 双键比对）；
 * - 基线不存在 → BaselineNotFoundError（handler 层转 NOT_FOUND）。
 */
import { mkdir, mkdtemp, readFile, rm, stat, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

import {
  BASELINE_HASH_MAX_BYTES,
  BASELINE_MAX_FILES,
  BaselineNotFoundError,
  baselineSnapshotRoot,
  captureBaseline,
  readBaseline,
  registerBeforeFirstPrompt,
  resetBeforeFirstPromptHandlers,
  runBeforeFirstPrompt,
  sessionDiff
} from '../sessionBaseline'

const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

describe('E18 基线快照（captureBaseline）', () => {
  // T9-M（OB-24）：测试名内嵌未转义 '/' 引号曾把 it() 首参切成「字符串/字符串」除法
  // 表达式（TS2362/TS2363/TS2769，运行时首参坍缩为 NaN）——转义还原本意文本。
  it('落全量清单：{path, mtimeMs, size, hash}，path 为 root 下绝对 \'/\' 分隔路径', async () => {
    const root = await mkdtemp(join(tmpRoot, 'e18-cap-'))
    const baselines = await mkdtemp(join(tmpRoot, 'e18-base-'))
    try {
      await writeFile(join(root, 'a.txt'), 'alpha\n', 'utf-8')
      await mkdir(join(root, 'sub'), { recursive: true })
      await writeFile(join(root, 'sub', 'b.md'), 'beta\n', 'utf-8')
      // ignore 规则与树枚举一致（node_modules 不进清单）
      await mkdir(join(root, 'node_modules', 'pkg'), { recursive: true })
      await writeFile(join(root, 'node_modules', 'pkg', 'x.js'), 'x', 'utf-8')

      const { baselineId, fileCount } = await captureBaseline(baselines, root, 'sess-e18-1')
      expect(fileCount).toBe(2)
      // W4：baselineId 语义升级为「快照根回指」（内容级 diff 素材读取入口）
      expect(baselineId).toBe(baselineSnapshotRoot(baselines, 'sess-e18-1'))

      const manifest = await readBaseline(baselines, 'sess-e18-1')
      const paths = manifest.files.map((f) => f.path).sort()
      expect(paths).toEqual([`${root.replaceAll('\\', '/')}/a.txt`, `${root.replaceAll('\\', '/')}/sub/b.md`])
      const a = manifest.files.find((f) => f.path.endsWith('a.txt'))!
      expect(a.size).toBe('alpha\n'.length)
      expect(a.mtimeMs).toBeGreaterThan(0)
      expect(a.hash).toMatch(/^[0-9a-f]{32}$/)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('幂等：同 sessionId 二次捕获不覆盖（返回既有基线，mtime 不变）', async () => {
    const root = await mkdtemp(join(tmpRoot, 'e18-idem-'))
    const baselines = await mkdtemp(join(tmpRoot, 'e18-base-'))
    try {
      await writeFile(join(root, 'a.txt'), 'v1', 'utf-8')
      await captureBaseline(baselines, root, 'sess-idem')
      const first = await readBaseline(baselines, 'sess-idem')

      // 会话中文件被改动后再次触发（同会话第二轮 invoke）
      await writeFile(join(root, 'a.txt'), 'v2-changed', 'utf-8')
      await captureBaseline(baselines, root, 'sess-idem')
      const second = await readBaseline(baselines, 'sess-idem')

      expect(second.capturedAt).toBe(first.capturedAt)
      const a = second.files.find((f) => f.path.endsWith('a.txt'))!
      expect(a.hash).toBe(first.files.find((f) => f.path.endsWith('a.txt'))!.hash)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('>2MB 文件 stat-only：hash 缺省、mtime/size 记录（清单膨胀权衡）', async () => {
    const root = await mkdtemp(join(tmpRoot, 'e18-big-'))
    const baselines = await mkdtemp(join(tmpRoot, 'e18-base-'))
    try {
      await writeFile(join(root, 'big.bin'), 'x'.repeat(BASELINE_HASH_MAX_BYTES + 1), 'utf-8')
      await writeFile(join(root, 'small.txt'), 's', 'utf-8')
      const { fileCount } = await captureBaseline(baselines, root, 'sess-big')
      expect(fileCount).toBe(2)
      const manifest = await readBaseline(baselines, 'sess-big')
      const big = manifest.files.find((f) => f.path.endsWith('big.bin'))!
      expect(big.hash).toBeUndefined()
      expect(big.size).toBeGreaterThan(BASELINE_HASH_MAX_BYTES)
      const small = manifest.files.find((f) => f.path.endsWith('small.txt'))!
      expect(small.hash).toMatch(/^[0-9a-f]{32}$/)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })
})

describe('E18 sessionDiff（比对结果与磁盘真值一致）', () => {
  it('modified/added/deleted 三值与磁盘真值一致', async () => {
    const root = await mkdtemp(join(tmpRoot, 'e18-diff-'))
    const baselines = await mkdtemp(join(tmpRoot, 'e18-base-'))
    try {
      await writeFile(join(root, 'keep.txt'), 'same\n', 'utf-8')
      await writeFile(join(root, 'mod.txt'), 'before\n', 'utf-8')
      await writeFile(join(root, 'del.txt'), 'gone\n', 'utf-8')
      await captureBaseline(baselines, root, 'sess-diff')

      // 会话改动：修改 + 删除 + 新增
      await writeFile(join(root, 'mod.txt'), 'after-agent-edit\n', 'utf-8')
      await rm(join(root, 'del.txt'), { force: true })
      await writeFile(join(root, 'new.ts'), 'export {}\n', 'utf-8')

      const { changed, baselineId } = await sessionDiff(baselines, 'sess-diff')
      // W4：baselineId = 快照根回指（manifest 回指键语义升级）
      expect(baselineId).toBe(baselineSnapshotRoot(baselines, 'sess-diff'))
      const byPath = new Map(changed.map((c) => [c.path, c.kind]))
      expect(byPath.get(`${root.replaceAll('\\', '/')}/mod.txt`)).toBe('modified')
      expect(byPath.get(`${root.replaceAll('\\', '/')}/del.txt`)).toBe('deleted')
      expect(byPath.get(`${root.replaceAll('\\', '/')}/new.ts`)).toBe('added')
      expect(byPath.has(`${root.replaceAll('\\', '/')}/keep.txt`)).toBe(false)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('touch 形态（mtime 变内容不变）→ 不计入 modified（指纹终判，同 E2 语义）', async () => {
    const root = await mkdtemp(join(tmpRoot, 'e18-touch-'))
    const baselines = await mkdtemp(join(tmpRoot, 'e18-base-'))
    try {
      const file = join(root, 't.txt')
      await writeFile(file, 'stable\n', 'utf-8')
      await captureBaseline(baselines, root, 'sess-touch')
      // touch：同内容新 mtime
      const before = await stat(file)
      await new Promise((r) => setTimeout(r, 20))
      await writeFile(file, 'stable\n', 'utf-8')
      const after = await stat(file)
      if (after.mtimeMs !== before.mtimeMs) {
        const { changed } = await sessionDiff(baselines, 'sess-touch')
        expect(changed).toEqual([])
      }
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('>2MB stat-only 文件：stat 变化即 modified（无 hash 时的比对退化路径）', async () => {
    const root = await mkdtemp(join(tmpRoot, 'e18-bigdiff-'))
    const baselines = await mkdtemp(join(tmpRoot, 'e18-base-'))
    try {
      const file = join(root, 'big.bin')
      await writeFile(file, 'x'.repeat(BASELINE_HASH_MAX_BYTES + 16), 'utf-8')
      await captureBaseline(baselines, root, 'sess-bigdiff')
      await writeFile(file, 'y'.repeat(BASELINE_HASH_MAX_BYTES + 16), 'utf-8')
      const { changed } = await sessionDiff(baselines, 'sess-bigdiff')
      expect(changed.map((c) => c.kind)).toEqual(['modified'])
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('基线不存在 → BaselineNotFoundError（handler 层转 IDE_PANEL_NOT_FOUND）', async () => {
    const baselines = await mkdtemp(join(tmpRoot, 'e18-base-'))
    try {
      await expect(sessionDiff(baselines, 'ghost-session')).rejects.toBeInstanceOf(BaselineNotFoundError)
    } finally {
      await rm(baselines, { recursive: true, force: true })
    }
  })
})

describe('E18 验收①：会话启动时点原子性（先落清单再发首指令）', () => {
  it('runBeforeFirstPrompt 依序 await 全部 handler（顺序断言），失败降级不阻断', async () => {
    resetBeforeFirstPromptHandlers()
    const order: string[] = []
    const unregisterA = registerBeforeFirstPrompt(async () => {
      order.push('a-start')
      await new Promise((r) => setTimeout(r, 5))
      order.push('a-end')
    })
    registerBeforeFirstPrompt(async () => {
      order.push('b-start')
    })

    await runBeforeFirstPrompt({ sessionId: 's1', root: 'D:/w' })
    expect(order).toEqual(['a-start', 'a-end', 'b-start'])

    // 失败降级：handler 抛错 → warn 不阻断后续 handler（治理「降级不阻断对话」先例）
    resetBeforeFirstPromptHandlers()
    const order2: string[] = []
    registerBeforeFirstPrompt(async () => {
      throw new Error('baseline capture failed')
    })
    registerBeforeFirstPrompt(async () => {
      order2.push('second-ran')
    })
    await expect(runBeforeFirstPrompt({ sessionId: 's2', root: 'D:/w' })).resolves.toBeUndefined()
    expect(order2).toEqual(['second-ran'])

    unregisterA()
    resetBeforeFirstPromptHandlers()
  })

  it('captureBaseline 经 beforeFirstPrompt 接线后：捕获即时启动（异步）——等待后台完成后基线在盘（端到端时序）', async () => {
    resetBeforeFirstPromptHandlers()
    const root = await mkdtemp(join(tmpRoot, 'e18-order-'))
    const baselines = await mkdtemp(join(tmpRoot, 'e18-base-'))
    try {
      await writeFile(join(root, 'a.txt'), 'a', 'utf-8')
      // 模拟生产接线（EurekaAgentService 底部 wiring 同款；baselinesDir 缺省=生产 userData 路径，测试注入 tmp）
      const sessionBaseline = await import('../sessionBaseline')
      const { idePanelBaselineWiring, setBaselinesDir } = sessionBaseline
      setBaselinesDir(baselines)
      const unwregister = idePanelBaselineWiring()

      // 「首指令」前调用 hooks —— R17 lane S（变更档 20261011_模块8_R17发送入口基线异步化.md）：
      // 基线捕获 fire-and-forget（hook 不再等待全量捕获，旧「先落清单再发首指令」句为旧语义）；
      // 端到端语义更新为「捕获即时启动 → 后台完成后基线在盘」——此等待经 ensureBaselineCaptured。
      await runBeforeFirstPrompt({ sessionId: 'sess-order', root })
      const r17s = sessionBaseline as unknown as {
        ensureBaselineCaptured?: (dir: string, root: string, sid: string) => Promise<{ ok: boolean }>
        resetBaselineCaptureRecords?: () => void
      }
      if (typeof r17s.ensureBaselineCaptured === 'function') {
        // 改后（异步）：等待后台捕获完成（改前 A/B 对照：该导出不存在，hook 已同步完成）
        const outcome = await r17s.ensureBaselineCaptured(baselines, root, 'sess-order')
        expect(outcome.ok).toBe(true)
      }
      const raw = await readFile(join(baselines, 'sess-order.json'), 'utf-8')
      expect(JSON.parse(raw).sessionId).toBe('sess-order')

      unwregister()
      r17s.resetBaselineCaptureRecords?.()
    } finally {
      resetBeforeFirstPromptHandlers()
      const { resetBaselinesDir } = await import('../sessionBaseline')
      resetBaselinesDir()
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })
})

// ===== F21 R10 W4（2026-10-08）：枚举覆盖面 / 内容快照 / 回指键 ======================
// 变更档：.trae/documents/20261008_模块8_会话改动diff修复与FollowSelect.md
// 红先证：以下用例对改前实现（DFS + 无跳过集 + 无快照 + baselineId=sessionId）跑 RED，
// 实施后转 GREEN。import 面只用既有导出，改前 collect 不炸，红全部来自行为断言。

async function writeManyFiles(dir: string, count: number): Promise<void> {
  await mkdir(dir, { recursive: true })
  for (let i = 0; i < count; i += 1) {
    await writeFile(join(dir, `f${i}.txt`), 'x', 'utf-8')
  }
}

/** 快照镜像路径（与实现同构：toPosix + 去 ':'，见 sessionBaseline.ts W4 注释）。 */
function mirrorEntry(absPath: string): string {
  return absPath.replaceAll('\\', '/').replaceAll(':', '')
}

describe('W4 枚举覆盖面：BFS + 实例噪声跳过集', () => {
  it('浅层目标文件不被深层大树淹没（DFS 顺序下 2000 上限先被 aa 子树吃光，bb 目标缺席）', async () => {
    const root = await mkdtemp(join(tmpRoot, 'w4-bfs-'))
    const baselines = await mkdtemp(join(tmpRoot, 'w4-bfs-base-'))
    try {
      // aa 子树：深度 7 的服务端大树（2050 文件 > 2000 上限）
      await writeManyFiles(join(root, 'aa', 'l1', 'l2', 'l3', 'l4', 'l5', 'l6'), 2050)
      // bb：浅层（深度 1）真实改动目标
      await mkdir(join(root, 'bb'), { recursive: true })
      await writeFile(join(root, 'bb', 'target.md'), 'target\n', 'utf-8')

      const { fileCount } = await captureBaseline(baselines, root, 'w4-bfs')
      expect(fileCount).toBeLessThanOrEqual(BASELINE_MAX_FILES)
      const manifest = await readBaseline(baselines, 'w4-bfs')
      expect(manifest.files.some((f) => f.path.endsWith('/bb/target.md'))).toBe(true)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  }, 30_000)

  it('实例噪声目录跳过：.eureka-self-iteration 不入清单，浅层目标仍在', async () => {
    const root = await mkdtemp(join(tmpRoot, 'w4-skip-'))
    const baselines = await mkdtemp(join(tmpRoot, 'w4-skip-base-'))
    try {
      await writeManyFiles(join(root, '.eureka-self-iteration', 'self-iteration-20000', 'userData', 'Code Cache'), 2050)
      await mkdir(join(root, 'sandbox'), { recursive: true })
      await writeFile(join(root, 'sandbox', 'target.md'), 't\n', 'utf-8')

      await captureBaseline(baselines, root, 'w4-skip')
      const manifest = await readBaseline(baselines, 'w4-skip')
      expect(manifest.files.some((f) => f.path.includes('.eureka-self-iteration'))).toBe(false)
      expect(manifest.files.some((f) => f.path.endsWith('/sandbox/target.md'))).toBe(true)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  }, 30_000)
})

describe('W4 内容快照与 baselineId 回指（内容级 diff 素材）', () => {
  it('≤256KB 文本写内容副本；二进制（NUL）与超限不写；baselineId = 快照根回指', async () => {
    const root = await mkdtemp(join(tmpRoot, 'w4-snap-'))
    const baselines = await mkdtemp(join(tmpRoot, 'w4-snap-base-'))
    try {
      await writeFile(join(root, 'a.md'), 'alpha-line\n', 'utf-8')
      await writeFile(join(root, 'bin.dat'), 'a\u0000b', 'utf-8')
      await writeFile(join(root, 'big.txt'), 'x'.repeat(256 * 1024 + 16), 'utf-8')

      const { baselineId } = await captureBaseline(baselines, root, 'w4-snap')
      const snapRoot = join(baselines, 'w4-snap.snap')
      expect(mirrorEntry(baselineId)).toBe(mirrorEntry(snapRoot))

      const snapA = join(snapRoot, mirrorEntry(join(root, 'a.md')))
      expect(await readFile(snapA, 'utf-8')).toBe('alpha-line\n')
      await expect(readFile(join(snapRoot, mirrorEntry(join(root, 'bin.dat'))), 'utf-8')).rejects.toBeTruthy()
      await expect(readFile(join(snapRoot, mirrorEntry(join(root, 'big.txt'))), 'utf-8')).rejects.toBeTruthy()
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('stat-first 不丢语义：等大小内容变更 → modified（touch 同内容不误报见既有用例）', async () => {
    const root = await mkdtemp(join(tmpRoot, 'w4-stat-'))
    const baselines = await mkdtemp(join(tmpRoot, 'w4-stat-base-'))
    try {
      const file = join(root, 'same.txt')
      await writeFile(file, 'AAAA', 'utf-8')
      await captureBaseline(baselines, root, 'w4-stat')
      await writeFile(file, 'BBBB', 'utf-8')
      const { changed } = await sessionDiff(baselines, 'w4-stat')
      expect(changed.map((c) => c.kind)).toEqual(['modified'])
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })
})

// ===== F21 R10 M4-S（2026-10-09）：diffable 预判（缺快照/存量基线/预算/stat 异常）=========
// 变更档：.trae/documents/20261009_模块8_缺快照预判与清单降噪.md（模块8-20261009-01）。
// 契约：ipc.schema SessionDiffChangedEntry 增可选 diffable（M4 批 MINOR〔F21:M4:contract-minor-01〕，
// 落盘归 Geass；本测试只钉行为面——字段语义与逐条真值，契约侧正负例待落盘后补）。
// 红先证：以下用例对改前实现（响应无 diffable 字段）跑 RED，实施后转 GREEN。
// 口径（变更档 §2.5 登记）：added 恒 true（diff 素材 = '' ↔ 当前，不依赖快照根）；
// 存量基线条款仅作用于 modified/deleted；stat 预算仅 modified/deleted 消耗。

interface DiffableEntry {
  path: string
  kind: string
  diffable?: boolean
}

function diffableMap(changed: unknown): Map<string, DiffableEntry> {
  return new Map((changed as DiffableEntry[]).map((c) => [c.path, c]))
}

/** 改写既有基线清单的 baselineId（构造存量基线/非法路径形态；快照实体不动）。 */
async function rewriteBaselineId(baselines: string, sessionId: string, baselineId: string): Promise<void> {
  const p = join(baselines, `${sessionId}.json`)
  const manifest = JSON.parse(await readFile(p, 'utf-8')) as { baselineId: string }
  manifest.baselineId = baselineId
  await writeFile(p, JSON.stringify(manifest, null, 2), 'utf-8')
}

describe('M4-S diffable 预判（能否渲染内容级 diff）', () => {
  it('added 恒 true；modified/deleted = 快照在 true / 快照缺（超限·二进制）false', async () => {
    const root = await mkdtemp(join(tmpRoot, 'm4s-diffable-'))
    const baselines = await mkdtemp(join(tmpRoot, 'm4s-diffable-base-'))
    try {
      await writeFile(join(root, 'mod_ok.txt'), 'v1\n', 'utf-8')
      await writeFile(join(root, 'mod_big.txt'), 'x'.repeat(256 * 1024 + 16), 'utf-8')
      await writeFile(join(root, 'mod_bin.dat'), 'a\u0000b', 'utf-8')
      await writeFile(join(root, 'del_ok.txt'), 'gone-later\n', 'utf-8')
      await writeFile(join(root, 'del_big.txt'), 'y'.repeat(256 * 1024 + 16), 'utf-8')
      await captureBaseline(baselines, root, 'm4s-diffable')

      await writeFile(join(root, 'mod_ok.txt'), 'v2-agent\n', 'utf-8')
      await writeFile(join(root, 'mod_big.txt'), 'z'.repeat(256 * 1024 + 16), 'utf-8')
      await writeFile(join(root, 'mod_bin.dat'), 'c\u0000d', 'utf-8')
      await rm(join(root, 'del_ok.txt'), { force: true })
      await rm(join(root, 'del_big.txt'), { force: true })
      await writeFile(join(root, 'new.ts'), 'export {}\n', 'utf-8')

      const { changed } = await sessionDiff(baselines, 'm4s-diffable')
      const map = diffableMap(changed)
      const rp = root.replaceAll('\\', '/')
      expect(map.get(`${rp}/new.ts`), 'added 恒 true（不依赖快照）').toMatchObject({ kind: 'added', diffable: true })
      expect(map.get(`${rp}/mod_ok.txt`), 'modified 快照在 → true').toMatchObject({ kind: 'modified', diffable: true })
      expect(map.get(`${rp}/mod_big.txt`), 'modified 快照缺（超 256KB 未捕获）→ false').toMatchObject({
        kind: 'modified',
        diffable: false
      })
      expect(map.get(`${rp}/mod_bin.dat`), 'modified 快照缺（二进制 NUL）→ false').toMatchObject({
        kind: 'modified',
        diffable: false
      })
      expect(map.get(`${rp}/del_ok.txt`), 'deleted 快照在 → true').toMatchObject({ kind: 'deleted', diffable: true })
      expect(map.get(`${rp}/del_big.txt`), 'deleted 快照缺 → false').toMatchObject({ kind: 'deleted', diffable: false })
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('存量基线形态（baselineId 无路径分隔符）：modified/deleted 全 false；added 仍 true（口径 §2.5）', async () => {
    const root = await mkdtemp(join(tmpRoot, 'm4s-legacy-'))
    const baselines = await mkdtemp(join(tmpRoot, 'm4s-legacy-base-'))
    try {
      await writeFile(join(root, 'legacy_mod.txt'), 'v1\n', 'utf-8')
      await writeFile(join(root, 'legacy_del.txt'), 'gone\n', 'utf-8')
      await captureBaseline(baselines, root, 'm4s-legacy')
      await writeFile(join(root, 'legacy_mod.txt'), 'v2\n', 'utf-8')
      await rm(join(root, 'legacy_del.txt'), { force: true })
      await writeFile(join(root, 'legacy_new.ts'), 'x\n', 'utf-8')

      await rewriteBaselineId(baselines, 'm4s-legacy', 'session_legacy_fixture')
      const { changed, baselineId } = await sessionDiff(baselines, 'm4s-legacy')
      expect(baselineId).toBe('session_legacy_fixture')
      const map = diffableMap(changed)
      const rp = root.replaceAll('\\', '/')
      expect(map.get(`${rp}/legacy_mod.txt`)?.diffable, '存量基线 modified → false').toBe(false)
      expect(map.get(`${rp}/legacy_del.txt`)?.diffable, '存量基线 deleted → false').toBe(false)
      expect(map.get(`${rp}/legacy_new.ts`)?.diffable, 'added 不依赖快照根（口径 §2.5）').toBe(true)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('stat 异常（非 ENOENT：非法路径形态）按 false 且不抛', async () => {
    const root = await mkdtemp(join(tmpRoot, 'm4s-stat-exc-'))
    const baselines = await mkdtemp(join(tmpRoot, 'm4s-stat-exc-base-'))
    try {
      await writeFile(join(root, 'exc.txt'), 'v1\n', 'utf-8')
      await captureBaseline(baselines, root, 'm4s-exc')
      await writeFile(join(root, 'exc.txt'), 'v2\n', 'utf-8')
      // NUL 字节路径：fs.stat 抛 ERR_INVALID_ARG_VALUE（探针实证 probe_stat_nul.py）——必被兜住
      await rewriteBaselineId(baselines, 'm4s-exc', 'D:/m4s\u0000base.snap')

      const { changed } = await sessionDiff(baselines, 'm4s-exc')
      const entry = diffableMap(changed).get(`${root.replaceAll('\\', '/')}/exc.txt`)
      expect(entry?.kind).toBe('modified')
      expect(entry?.diffable, 'stat 异常按 false（不抛不伪造）').toBe(false)
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  })

  it('预算：budget+1 条 modified 仅前 budget 条被 stat 核验（DIFFABLE_STAT_BUDGET 防病态）', async () => {
    const budgetModule = (await import('../sessionBaseline')) as unknown as { DIFFABLE_STAT_BUDGET?: number }
    const budget = budgetModule.DIFFABLE_STAT_BUDGET
    expect(typeof budget, '改前红：DIFFABLE_STAT_BUDGET 不存在').toBe('number')
    const count = (budget ?? 200) + 1
    const root = await mkdtemp(join(tmpRoot, 'm4s-budget-'))
    const baselines = await mkdtemp(join(tmpRoot, 'm4s-budget-base-'))
    try {
      const bulk = join(root, 'bulk')
      await mkdir(bulk, { recursive: true })
      for (let i = 0; i < count; i += 1) {
        await writeFile(join(bulk, `f${String(i).padStart(3, '0')}.txt`), 'v1', 'utf-8')
      }
      await captureBaseline(baselines, root, 'm4s-budget')
      for (let i = 0; i < count; i += 1) {
        await writeFile(join(bulk, `f${String(i).padStart(3, '0')}.txt`), 'v2-agent', 'utf-8')
      }

      const { changed } = await sessionDiff(baselines, 'm4s-budget')
      const map = diffableMap(changed)
      const rp = root.replaceAll('\\', '/')
      expect(map.size, `全部 ${count} 条仍在清单（预算只影响 diffable，不裁剪清单）`).toBe(count)
      const trues = [...map.values()].filter((e) => e.diffable === true)
      expect(trues.length, '仅预算内前 budget 条被 stat 核验为 true').toBe(budget)
      expect(map.get(`${rp}/bulk/f000.txt`)?.diffable, '排序首条在预算内').toBe(true)
      const firstFalse = changed.find((e) => (e as { diffable?: boolean }).diffable === false)
      expect(firstFalse, '预算耗尽后不 stat → 存在 false 条目（保守）').toBeTruthy()
    } finally {
      await rm(root, { recursive: true, force: true })
      await rm(baselines, { recursive: true, force: true })
    }
  }, 90_000)
})

/**
 * F21 R4-B —— 多开配置 JSON seed 单向播种（主进程侧）单元测试（通道 A · main project）。
 *
 * 变更文档：.trae/documents/20261006_模块0_多开配置seed迁移.md（模块0-20261006-F21R4B）。
 * 人类裁决：方案 B（seed 单向播种）+ 弹层勾选默认勾；范围 = llm 白名单 7 字段 + onboarding 标志；
 * backup 凭据绝不迁（渲染层白名单结构性排除，主进程侧只做最小结构校验）。
 *
 * 纪律（popper-sword-coding）：
 * - mock spawn 不真拉进程（DI spawnChild/netstat/projectRoot/pythonCmd/seedOps/userDataDir 六注入点）；
 * - 落盘时序断言：seed 写入先于 spawnFn 调用（order 序列实证，非纸面预期）；
 * - 红先证：实现前本套件 RED 跑 = 新导出面缺席必败（证据 ../../../../test_reports/f21/r4/impl/red_main.txt）；
 *   实现后反事实判据另跑临时文件必红（red_counterfactual.txt）。
 * - 器械自检：类行为用例先断言 spawnChild/ops 确被调（0 调时不得报行为缺陷）。
 *
 * electron/ipcMain 由 tests/main.setup.ts 全局 mock；@logger 由 vitest alias 钉替身（AGENTS §4.9）。
 */
import path from 'node:path'

import { ipcMain } from 'electron'
import { describe, expect, it, vi } from 'vitest'

import { PORT_SPECTRUM } from '../../apiServer/portSpectrum'
import {
  EUREKA_CONFIG_SEED_FILENAME,
  EurekaInstanceLauncher,
  type EurekaSpawnOptions,
  instanceSeedPath,
  isValidSeedPayload,
  parseSeedPayload
} from '../EurekaInstanceLauncher'

// ---- 端口谱基址（唯一真相源 = port_spectrum.json，测试期望随谱推导，不硬编码） ----
const SI_BASE = PORT_SPECTRUM.self_iteration.offset

const TEST_ROOT = 'D:/eureka_agent'

/**
 * 期望路径一律经 path.join 构造（与实现同源解析——外部化 node:path 不经 vi.mock 拦截，
 * Windows 真身为反斜杠 join；e4 套件 logFile 断言同款规避，禁硬编码分隔符字面量）。
 */
const j = (...parts: string[]) => path.join(...parts)
const seedAt = (base: string) => j(base, 'userData', EUREKA_CONFIG_SEED_FILENAME)
const REGULAR_100_DIR = j(TEST_ROOT, 'runtime', 'instances', 'dev-100')
const SI_DIR = j(TEST_ROOT, '.eureka-self-iteration', `self-iteration-${SI_BASE}`)

// ---- 消费侧独立构造的合法 seed（不从实现导入类型拼装——防镜像 mock） ----
const VALID_SEED = {
  schemaVersion: 1,
  llm: {
    providers: [{ id: 'openrouter', name: 'OpenRouter', apiKey: 'sk-parent-key', apiHost: 'https://x', models: [], enabled: true }],
    defaultModel: { id: 'm1', name: 'M1', provider: 'openrouter' },
    quickModel: { id: 'm2', name: 'M2', provider: 'openrouter' },
    translateModel: { id: 'm3', name: 'M3', provider: 'openrouter' },
    topicNamingModel: { id: 'm4', name: 'M4', provider: 'openrouter' },
    quickAssistantId: '',
    settings: {}
  },
  onboardingCompleted: true
}

/** mem 版 SeedFileOps：记录动作顺序（落盘时序断言的探头）+ 文件表。 */
const memOps = (initial: Record<string, string> = {}) => {
  const files = new Map<string, string>(Object.entries(initial))
  const order: string[] = []
  const ops = {
    read: (p: string) => (files.has(p) ? files.get(p)! : null),
    remove: (p: string) => {
      order.push(`rm:${p}`)
      return files.delete(p)
    },
    writeSeed: (p: string, c: string) => {
      order.push(`write:${p}`)
      files.set(p, c)
    }
  }
  return { files, order, ops }
}

const fakeChild = (pid: number) =>
  ({ pid, unref: vi.fn(), on: vi.fn(), kill: vi.fn() }) as unknown as import('node:child_process').ChildProcess

const spawnRecorder = () => {
  const calls: { python: string; args: string[]; opts: EurekaSpawnOptions }[] = []
  const spawnChild = vi.fn((python: string, args: string[], opts: EurekaSpawnOptions) => {
    calls.push({ python, args, opts })
    return fakeChild(4242)
  })
  return { calls, spawnChild }
}

const NETSTAT_EMPTY = '  TCP    0.0.0.0:9           0.0.0.0:0    LISTENING       1\r\n'

const makeLauncher = (
  over: Partial<ConstructorParameters<typeof EurekaInstanceLauncher>[0]> = {}
) =>
  new EurekaInstanceLauncher({
    netstat: () => NETSTAT_EMPTY,
    projectRoot: () => TEST_ROOT,
    pythonCmd: () => 'python',
    ...over
  })

// ---- 纯函数：seed 落点推导（同构 start_dev.py:290-304 数据根约定） --------------------------

describe('F21-R4B 纯函数：instanceSeedPath（新实例数据根约定路径）', () => {
  it('regular → <root>/test_reports/instances/dev-<N>/userData/<seed 文件>', () => {
    const p = instanceSeedPath('regular', 100, TEST_ROOT)
    expect(p).toBe(seedAt(REGULAR_100_DIR))
    expect(EUREKA_CONFIG_SEED_FILENAME).toBe('eureka_config_seed.json')
  })

  it('self-iteration → <root>/.eureka-self-iteration/self-iteration-<N>/userData/<seed 文件>（随谱基座推导）', () => {
    const p = instanceSeedPath('self-iteration', SI_BASE, TEST_ROOT)
    expect(p).toBe(seedAt(SI_DIR))
  })

  it('两模式落点互异且均不落工程根顶层（防 test_reports 打包扫描 / 串染基线）', () => {
    const a = instanceSeedPath('regular', 100, TEST_ROOT)
    const b = instanceSeedPath('self-iteration', SI_BASE, TEST_ROOT)
    expect(a).not.toBe(b)
    expect(a.startsWith(j(TEST_ROOT, 'runtime', 'instances'))).toBe(true)
    expect(b.startsWith(j(TEST_ROOT, '.eureka-self-iteration'))).toBe(true)
  })
})

// ---- 纯函数：最小结构校验 / 解析（fail-safe：损坏 → null，不炸） ----------------------------

describe('F21-R4B 纯函数：isValidSeedPayload / parseSeedPayload', () => {
  it('合法 seed（schemaVersion=1 + llm.providers 数组）→ 通过', () => {
    expect(isValidSeedPayload(VALID_SEED)).toBe(true)
    expect(parseSeedPayload(JSON.stringify(VALID_SEED))).toEqual(VALID_SEED)
  })

  it('版本不符（schemaVersion=2）/ llm 缺席 / providers 非数组 / null → 拒绝', () => {
    expect(isValidSeedPayload({ ...VALID_SEED, schemaVersion: 2 })).toBe(false)
    expect(isValidSeedPayload({ schemaVersion: 1, onboardingCompleted: true })).toBe(false)
    expect(isValidSeedPayload({ schemaVersion: 1, llm: { providers: 'nope' } })).toBe(false)
    expect(isValidSeedPayload(null)).toBe(false)
    expect(isValidSeedPayload('string')).toBe(false)
  })

  it('parseSeedPayload：损坏 JSON → null（不抛）；空串 → null', () => {
    expect(parseSeedPayload('{oops')).toBeNull()
    expect(parseSeedPayload('')).toBeNull()
  })
})

// ---- 类行为：spawnInstance 落盘（seed 在 → 写于 spawn 前；seed 缺/无效 → 零写） -------------

describe('F21-R4B 类行为：spawnInstance seed 落盘（DI ops，不真拉进程）', () => {
  it('seed 在场：写于 dev-100 userData 约定路径，内容=seed JSON，且先于 spawnFn 调用；result.seedFile 回显', () => {
    const rec = spawnRecorder()
    const mem = memOps()
    const launcher = makeLauncher({ spawnChild: rec.spawnChild, seedOps: mem.ops })
    const result = launcher.spawnInstance({ mode: 'regular', seed: VALID_SEED })

    // 器械自检：spawn 与 write 确已发生（0 调时下方时序断言无意义）
    expect(rec.spawnChild).toHaveBeenCalledTimes(1)
    const seedPath = seedAt(REGULAR_100_DIR)
    const writeIdx = mem.order.indexOf(`write:${seedPath}`)
    expect(writeIdx, `seed 应写于约定路径（实际动作：${mem.order.join(' | ')}）`).toBeGreaterThanOrEqual(0)
    // 时序：本用例唯一先置动作 = 写盘（spawn 在其后——order 中无其他先置项）
    expect(writeIdx).toBe(0)
    expect(mem.files.get(seedPath)).toBe(JSON.stringify(VALID_SEED))
    expect(JSON.parse(mem.files.get(seedPath)!).llm.providers[0].apiKey).toBe('sk-parent-key')
    expect(result.seedFile).toBe(seedPath)
    expect(result.pid).toBe(4242)
  })

  it('seed 缺席（undefined）：零写盘（不创建 seed 文件）；result.seedFile=null（不播种=旧行为）', () => {
    const rec = spawnRecorder()
    const mem = memOps()
    const launcher = makeLauncher({ spawnChild: rec.spawnChild, seedOps: mem.ops })
    const result = launcher.spawnInstance({ mode: 'regular' })
    expect(rec.spawnChild).toHaveBeenCalledTimes(1)
    expect(mem.order).toEqual([])
    expect(mem.files.size).toBe(0)
    expect(result.seedFile).toBeNull()
  })

  it('seed 无效（schemaVersion=2）：拒绝写盘但不阻断 spawn（主功能 fail-open 到现状，显式 seedFile=null）', () => {
    const rec = spawnRecorder()
    const mem = memOps()
    const launcher = makeLauncher({ spawnChild: rec.spawnChild, seedOps: mem.ops })
    const result = launcher.spawnInstance({ mode: 'regular', seed: { ...VALID_SEED, schemaVersion: 2 } as never })
    expect(rec.spawnChild).toHaveBeenCalledTimes(1)
    expect(mem.order).toEqual([])
    expect(result.seedFile).toBeNull()
  })

  it('写盘抛异常：spawn 仍成功（不静默——seedFile=null 显式回退全新引导）', () => {
    const rec = spawnRecorder()
    const bad = memOps()
    const launcher = makeLauncher({
      spawnChild: rec.spawnChild,
      seedOps: { ...bad.ops, writeSeed: () => { throw new Error('disk full') } }
    })
    const result = launcher.spawnInstance({ mode: 'regular', seed: VALID_SEED })
    expect(rec.spawnChild).toHaveBeenCalledTimes(1)
    expect(result.pid).toBe(4242)
    expect(result.seedFile).toBeNull()
  })

  it('self-iteration 分支带 seed：写于 .eureka-self-iteration 谱落点', () => {
    const rec = spawnRecorder()
    const mem = memOps()
    const launcher = makeLauncher({ spawnChild: rec.spawnChild, seedOps: mem.ops })
    const result = launcher.spawnInstance({ mode: 'self-iteration', seed: VALID_SEED })
    const seedPath = seedAt(SI_DIR)
    expect(mem.files.has(seedPath)).toBe(true)
    expect(result.seedFile).toBe(seedPath)
  })
})

// ---- 类行为：readConfigSeedOnce（一次性：读后即删；损坏=忽略并删，fail-safe） ----------------

describe('F21-R4B 类行为：readConfigSeedOnce（单向一次性导入面）', () => {
  const UD = j('D:/eureka_agent/runtime/instances/dev-100', 'userData')
  const seedFile = j(UD, EUREKA_CONFIG_SEED_FILENAME)

  it('合法 seed 文件 → {status:imported, seed}；文件即删（二次读=absent）', () => {
    const mem = memOps({ [seedFile]: JSON.stringify(VALID_SEED) })
    const launcher = makeLauncher({ seedOps: mem.ops, userDataDir: () => UD })
    const r1 = launcher.readConfigSeedOnce()
    expect(r1.status).toBe('imported')
    expect(r1.seed).toEqual(VALID_SEED)
    expect(mem.files.has(seedFile)).toBe(false)
    const r2 = launcher.readConfigSeedOnce()
    expect(r2.status).toBe('absent')
    expect(r2.seed).toBeNull()
  })

  it('缺文件 → {status:absent, seed:null}，不抛（全新引导现状）', () => {
    const mem = memOps()
    const launcher = makeLauncher({ seedOps: mem.ops, userDataDir: () => UD })
    const r = launcher.readConfigSeedOnce()
    expect(r.status).toBe('absent')
    expect(r.seed).toBeNull()
  })

  it('损坏 JSON → {status:discarded, seed:null}；文件即删（fail-safe 全新引导）', () => {
    const mem = memOps({ [seedFile]: '{corrupt' })
    const launcher = makeLauncher({ seedOps: mem.ops, userDataDir: () => UD })
    const r = launcher.readConfigSeedOnce()
    expect(r.status).toBe('discarded')
    expect(r.seed).toBeNull()
    expect(mem.files.has(seedFile)).toBe(false)
  })

  it('版本不符（schemaVersion=99）→ discarded + 即删', () => {
    const mem = memOps({ [seedFile]: JSON.stringify({ ...VALID_SEED, schemaVersion: 99 }) })
    const launcher = makeLauncher({ seedOps: mem.ops, userDataDir: () => UD })
    const r = launcher.readConfigSeedOnce()
    expect(r.status).toBe('discarded')
    expect(mem.files.has(seedFile)).toBe(false)
  })
})

// ---- IPC：ReadSeed 通道注册 + 信封行为 ------------------------------------------------------

describe('F21-R4B IPC：EurekaInstance_ReadSeed 通道', () => {
  beforeEach(() => {
    vi.mocked(ipcMain.handle).mockClear()
  })

  const handlersOf = () => {
    const map = new Map<string, (...a: unknown[]) => unknown>()
    for (const [ch, h] of vi.mocked(ipcMain.handle).mock.calls as unknown as [string, (...a: unknown[]) => unknown][]) {
      map.set(ch, h)
    }
    return map
  }

  it('注册 eureka-instance:read-seed（四通道，各一次）', () => {
    makeLauncher().registerIpcHandlers()
    const map = handlersOf()
    // 器械自检：注册面存在
    expect(map.size).toBeGreaterThanOrEqual(4)
    for (const ch of [
      'eureka-instance:get-info',
      'eureka-instance:preview-spawn',
      'eureka-instance:spawn',
      'eureka-instance:read-seed'
    ]) {
      expect(map.get(ch), `通道 ${ch} 应已注册`).toBeTypeOf('function')
    }
  })

  it('read-seed：无 seed 文件 → 成功信封 {success:true,data:{status:absent,seed:null}}（不炸不静默失败）', () => {
    const mem = memOps()
    makeLauncher({ seedOps: mem.ops, userDataDir: () => '/mock/userData' }).registerIpcHandlers()
    const h = handlersOf().get('eureka-instance:read-seed')!
    const res = h(undefined, undefined) as { success: boolean; data?: { status: string; seed: unknown } }
    expect(res.success).toBe(true)
    expect(res.data!.status).toBe('absent')
    expect(res.data!.seed).toBeNull()
  })
})

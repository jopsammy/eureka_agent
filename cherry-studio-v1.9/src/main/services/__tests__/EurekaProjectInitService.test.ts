/**
 * EurekaProjectInitService 单测（f29 追加波 W6-B）
 *
 * 说明：`tests/main.setup.ts` 全局 mock 了 `node:fs` / `node:path` / `node:os`，
 * 故测试用 `vi.importActual` 取真实模块，并通过依赖注入传入服务（沿用 EurekaFilesService 先例）。
 * 覆盖：probe（有/无/distinguish degraded）、init 首次复制、只新增不覆盖、force 刷新与保留、
 * 非法 root 零落盘、决策记忆（规范化/损坏容错/原子写）、IPC 六通道注册、RED 先证。
 */
import { afterAll, afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  EUREKA_PAIR_KEYS,
  EUREKA_PROJECT_CHANNELS,
  EurekaProjectInitService,
  type EurekaProjectDecision,
  type EurekaProjectInitDeps,
  type EurekaProjectInitProgressEvent
} from '../EurekaProjectInitService'

type RealFs = typeof import('node:fs')
type RealPath = typeof import('node:path')
type RealOs = typeof import('node:os')

let realFs: RealFs
let realPath: RealPath
let realOs: RealOs
let baseDir = ''
const temps: string[] = []

const SIX = ['rules', 'skills', 'agents', 'specs', 'config', 'documents'] as const

beforeAll(async () => {
  realFs = (await vi.importActual('node:fs')) as RealFs
  realPath = (await vi.importActual('node:path')) as RealPath
  realOs = (await vi.importActual('node:os')) as RealOs
  baseDir = realFs.mkdtempSync(realPath.join(realOs.tmpdir(), 'eureka-w6b-base-'))
})

afterAll(() => {
  try {
    realFs.rmSync(baseDir, { recursive: true, force: true })
  } catch {
    /* ignore */
  }
})

afterEach(() => {
  for (const dir of temps.splice(0)) {
    try {
      realFs.rmSync(dir, { recursive: true, force: true })
    } catch {
      /* ignore */
    }
  }
})

beforeEach(() => {
  // 隔离模板根解析：每例先用 dev 回落；env 覆盖用例在用例体内显式设置
  delete process.env.EUREKA_TEMPLATE_ROOT
})

function makeTemp(prefix = 'case'): string {
  const dir = realFs.mkdtempSync(realPath.join(baseDir, `${prefix}-`))
  temps.push(dir)
  return dir
}

function write(filePath: string, content: string): void {
  realFs.mkdirSync(realPath.dirname(filePath), { recursive: true })
  realFs.writeFileSync(filePath, content, 'utf8')
}

function read(filePath: string): string {
  return realFs.readFileSync(filePath, 'utf8')
}

function listFilesRecursive(root: string): string[] {
  const out: string[] = []
  if (!realFs.existsSync(root)) return out
  for (const entry of realFs.readdirSync(root, { withFileTypes: true })) {
    const full = realPath.join(root, entry.name)
    if (entry.isDirectory()) out.push(...listFilesRecursive(full))
    else if (entry.isFile()) out.push(full)
  }
  return out
}

function makeService(opts: {
  templateRoot: string
  userDataDir: string
  fs?: RealFs
  now?: () => number
  isPackaged?: () => boolean
  resourcesPath?: () => string
  getDocumentsDir?: () => string
  probeTimeoutMs?: number
}): EurekaProjectInitService {
  const deps: EurekaProjectInitDeps = {
    fs: opts.fs ?? realFs,
    path: realPath,
    getProjectRoot: () => opts.templateRoot,
    getUserDataDir: () => opts.userDataDir,
    now: opts.now ?? (() => Date.now()),
    isPackaged: opts.isPackaged ?? (() => false),
    resourcesPath: opts.resourcesPath ?? (() => ''),
    ...(opts.getDocumentsDir ? { getDocumentsDir: opts.getDocumentsDir } : {}),
    probeTimeoutMs: opts.probeTimeoutMs
  }
  return new EurekaProjectInitService(deps)
}

function seedEurekaDir(eureka: string): void {
  write(realPath.join(eureka, 'rules', 'rules-0.md'), 'RULE0-CONTENT')
  write(realPath.join(eureka, 'rules', 'rules-7-a.md'), 'RULE7A-CONTENT')
  write(realPath.join(eureka, 'rules', 'settings.json'), '{"should":"not-copy"}')
  write(realPath.join(eureka, 'rules', 'settings.example.json'), '{"example":true}')
  write(realPath.join(eureka, 'skills', 's1', 'SKILL.md'), 'SKILL1')
  write(realPath.join(eureka, 'skills', 's2', 'SKILL.md'), 'SKILL2')
  // 治理三族：真实文件名 prompt.md
  write(realPath.join(eureka, 'agents', 'Geass', 'prompt.md'), 'GEASS-PROMPT')
  write(realPath.join(eureka, 'agents', 'Homura', 'prompt.md'), 'HOMURA-PROMPT')
  write(realPath.join(eureka, 'agents', 'GN-004', 'prompt.md'), 'GN004-PROMPT')
  // 议会代表：扁平 .md
  write(realPath.join(eureka, 'agents', 'lelouch-a.md'), 'LELOUCH-A')
  write(realPath.join(eureka, 'agents', 'schneizel-b.md'), 'SCHNEIZEL-B')
}

function seedTemplate(templateRoot: string): void {
  seedEurekaDir(realPath.join(templateRoot, '.eureka'))
}

function expectAgentsCopied(agentsDir: string): void {
  expect(read(realPath.join(agentsDir, 'Geass', 'prompt.md'))).toBe('GEASS-PROMPT')
  expect(read(realPath.join(agentsDir, 'Homura', 'prompt.md'))).toBe('HOMURA-PROMPT')
  expect(read(realPath.join(agentsDir, 'GN-004', 'prompt.md'))).toBe('GN004-PROMPT')
  expect(read(realPath.join(agentsDir, 'lelouch-a.md'))).toBe('LELOUCH-A')
  expect(read(realPath.join(agentsDir, 'schneizel-b.md'))).toBe('SCHNEIZEL-B')
}

function permissionDeniedFs(fs: RealFs): RealFs {
  const stat = async () => {
    const err = new Error('EACCES: permission denied') as Error & { code?: string }
    err.code = 'EACCES'
    throw err
  }
  const fake = Object.create(fs) as RealFs
  ;(fake as unknown as { promises: unknown }).promises = { ...fs.promises, stat }
  return fake
}

/** 仅对指定路径片段抛 EACCES；其余 stat 走真实实现 */
function pathPermissionDeniedFs(fs: RealFs, denyPathPart: string): RealFs {
  const realStat = fs.promises.stat
  const stat = async (target: unknown, ...rest: unknown[]) => {
    if (String(target).replace(/\\/g, '/').includes(denyPathPart.replace(/\\/g, '/'))) {
      const err = new Error('EACCES: permission denied') as Error & { code?: string }
      err.code = 'EACCES'
      throw err
    }
    return (realStat as unknown as (...args: unknown[]) => Promise<unknown>)(target, ...rest)
  }
  const fake = Object.create(fs) as RealFs
  ;(fake as unknown as { promises: unknown }).promises = { ...fs.promises, stat }
  return fake
}

/** stat 永不 resolve：用于 timeout 分支回归（由 probe 的 probeTimeoutMs 收口） */
function hangingStatFs(fs: RealFs): RealFs {
  const stat = () => new Promise<never>(() => undefined)
  const fake = Object.create(fs) as RealFs
  ;(fake as unknown as { promises: unknown }).promises = { ...fs.promises, stat }
  return fake
}

describe('probe', () => {
  it('无 .eureka -> exists=false，六对标物与 legacy 全 false，无 degraded', async () => {
    const root = makeTemp('probe-empty')
    const svc = makeService({ templateRoot: makeTemp('tpl'), userDataDir: makeTemp('ud') })

    const result = await svc.probe(root)

    expect(result.root).toBe(root)
    expect(result.exists).toBe(false)
    expect(result.initialized).toBe(false)
    expect(result.pairs).toEqual({
      rules: false,
      skills: false,
      agents: false,
      specs: false,
      config: false,
      documents: false
    })
    expect(result.legacy).toEqual({ trae: false, opencode: false })
    expect(result.degraded).toBeUndefined()
    expect(result.elapsedMs).toBeGreaterThanOrEqual(0)
  })

  it('.eureka + 六对标物 + .trae -> 对应 true，.opencode=false', async () => {
    const root = makeTemp('probe-full')
    for (const key of SIX) realFs.mkdirSync(realPath.join(root, '.eureka', key), { recursive: true })
    realFs.mkdirSync(realPath.join(root, '.trae'), { recursive: true })
    const svc = makeService({ templateRoot: makeTemp('tpl'), userDataDir: makeTemp('ud') })

    const result = await svc.probe(root)

    expect(result.exists).toBe(true)
    expect(result.initialized).toBe(true)
    expect(result.pairs).toEqual({ rules: true, skills: true, agents: true, specs: true, config: true, documents: true })
    expect(result.legacy).toEqual({ trae: true, opencode: false })
    expect(result.degraded).toBeUndefined()
  })

  it('根不可读 -> degraded=permission（fail-closed）', async () => {
    const root = makeTemp('probe-denied')
    const svc = makeService({
      templateRoot: makeTemp('tpl'),
      userDataDir: makeTemp('ud'),
      fs: permissionDeniedFs(realFs)
    })

    const result = await svc.probe(root)

    expect(result.exists).toBe(false)
    expect(result.initialized).toBe(false)
    expect(result.degraded).toBe('permission')
  })

  it('.eureka 空壳（仅有 sessions.index.db）-> exists=true / pairs 全 false / initialized=false / 无 degraded', async () => {
    const root = makeTemp('probe-shell')
    write(realPath.join(root, '.eureka', 'sessions.index.db'), 'SQLite format 3\0')
    const svc = makeService({ templateRoot: makeTemp('tpl'), userDataDir: makeTemp('ud') })

    const result = await svc.probe(root)

    expect(result.exists).toBe(true)
    expect(result.initialized).toBe(false)
    expect(result.pairs).toEqual({
      rules: false,
      skills: false,
      agents: false,
      specs: false,
      config: false,
      documents: false
    })
    expect(result.degraded).toBeUndefined()
  })

  it('六对标物某项 stat 权限错 -> degraded=permission 且 initialized=false', async () => {
    const root = makeTemp('probe-pair-denied')
    for (const key of SIX) realFs.mkdirSync(realPath.join(root, '.eureka', key), { recursive: true })
    const svc = makeService({
      templateRoot: makeTemp('tpl'),
      userDataDir: makeTemp('ud'),
      fs: pathPermissionDeniedFs(realFs, `${realPath.join(root, '.eureka', 'rules')}`)
    })

    const result = await svc.probe(root)

    expect(result.exists).toBe(true)
    expect(result.pairs.rules).toBe(false)
    expect(result.degraded).toBe('permission')
    expect(result.initialized).toBe(false)
  })

  it('legacy stat 权限错 -> degraded=permission 且 initialized=false（六对虽全 true 也 fail-closed）', async () => {
    const root = makeTemp('probe-legacy-denied')
    for (const key of SIX) realFs.mkdirSync(realPath.join(root, '.eureka', key), { recursive: true })
    const svc = makeService({
      templateRoot: makeTemp('tpl'),
      userDataDir: makeTemp('ud'),
      fs: pathPermissionDeniedFs(realFs, `${realPath.join(root, '.trae')}`)
    })

    const result = await svc.probe(root)

    expect(result.pairs).toEqual({ rules: true, skills: true, agents: true, specs: true, config: true, documents: true })
    expect(result.degraded).toBe('permission')
    expect(result.initialized).toBe(false)
  })

  it('stat 永不 resolve -> timeout 分支返回 degraded=timeout 且 initialized=false', async () => {
    const root = makeTemp('probe-timeout')
    const svc = makeService({
      templateRoot: makeTemp('tpl'),
      userDataDir: makeTemp('ud'),
      fs: hangingStatFs(realFs),
      probeTimeoutMs: 2
    })

    const result = await svc.probe(root)

    expect(result.exists).toBe(false)
    expect(result.degraded).toBe('timeout')
    expect(result.initialized).toBe(false)
    expect(result.elapsedMs).toBeGreaterThanOrEqual(0)
  })
})

describe('init 首次复制', () => {
  it('六对标物齐；rules/skills/agents 复制一致；settings.json 不复制、settings.example.json 复制', async () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })

    const result = await svc.init(root)

    expect(result.ok).toBe(true)
    expect(result.degraded).toBeUndefined()
    for (const key of SIX) {
      expect(realFs.statSync(realPath.join(root, '.eureka', key)).isDirectory()).toBe(true)
    }

    // 模板文件复制
    expect(read(realPath.join(root, '.eureka', 'rules', 'rules-0.md'))).toBe('RULE0-CONTENT')
    expect(read(realPath.join(root, '.eureka', 'skills', 's1', 'SKILL.md'))).toBe('SKILL1')

    // 治理三族 prompt + 议会代表（lelouch-a / schneizel-b）逐文件存在且内容一致
    const agentsOut = realPath.join(root, '.eureka', 'agents')
    expect(read(realPath.join(agentsOut, 'Geass', 'prompt.md'))).toBe('GEASS-PROMPT')
    expect(read(realPath.join(agentsOut, 'Homura', 'prompt.md'))).toBe('HOMURA-PROMPT')
    expect(read(realPath.join(agentsOut, 'GN-004', 'prompt.md'))).toBe('GN004-PROMPT')
    expect(read(realPath.join(agentsOut, 'lelouch-a.md'))).toBe('LELOUCH-A')
    expect(read(realPath.join(agentsOut, 'schneizel-b.md'))).toBe('SCHNEIZEL-B')

    // settings.json 禁止复制；settings.example.json 允许
    expect(realFs.existsSync(realPath.join(root, '.eureka', 'rules', 'settings.json'))).toBe(false)
    expect(realFs.existsSync(realPath.join(root, '.eureka', 'rules', 'settings.example.json'))).toBe(true)

    // 文件数：目标 = 模板 - settings.json
    expect(listFilesRecursive(realPath.join(root, '.eureka', 'rules')).length).toBe(
      listFilesRecursive(realPath.join(templateRoot, '.eureka', 'rules')).length - 1
    )
    expect(listFilesRecursive(realPath.join(root, '.eureka', 'skills')).length).toBe(2)
    expect(listFilesRecursive(agentsOut).length).toBe(5)

    // 占位
    expect(realFs.existsSync(realPath.join(root, '.eureka', 'config', '.gitkeep'))).toBe(true)
    expect(realFs.existsSync(realPath.join(root, '.eureka', 'specs', '.gitkeep'))).toBe(true)
    expect(realFs.existsSync(realPath.join(root, '.eureka', 'documents', '.gitkeep'))).toBe(true)

    // init 成功后 probe 判为已初始化
    const probed = await svc.probe(root)
    expect(probed.exists).toBe(true)
    expect(probed.initialized).toBe(true)
    expect(probed.degraded).toBeUndefined()
  })
})

describe('init 只新增不覆盖', () => {
  it('目标已有用户文件：init 不覆盖，记入 skipped；用户额外文件保留', async () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })

    const existing = realPath.join(root, '.eureka', 'rules', 'rules-0.md')
    const extra = realPath.join(root, '.eureka', 'rules', 'user-extra.md')
    write(existing, 'USER-CONTENT')
    write(extra, 'EXTRA')

    const result = await svc.init(root)

    expect(result.ok).toBe(true)
    expect(read(existing)).toBe('USER-CONTENT')
    expect(result.skipped).toContain(existing)
    expect(result.refreshed.length).toBe(0)
    expect(read(extra)).toBe('EXTRA')
  })
})

describe('init force', () => {
  it('force 覆盖刷新模板内 rules/skills/agents；用户额外文件与 config/documents 既有内容不变', async () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })

    const templateFile = realPath.join(root, '.eureka', 'rules', 'rules-0.md')
    const extraFile = realPath.join(root, '.eureka', 'rules', 'user-extra.md')
    const cfgFile = realPath.join(root, '.eureka', 'config', 'settings.json')
    const docFile = realPath.join(root, '.eureka', 'documents', 'notes.md')
    const mineSkill = realPath.join(root, '.eureka', 'skills', 'mine', 'SKILL.md')
    const geassPrompt = realPath.join(root, '.eureka', 'agents', 'Geass', 'prompt.md')
    const lelouchFile = realPath.join(root, '.eureka', 'agents', 'lelouch-a.md')
    const userAgentExtra = realPath.join(root, '.eureka', 'agents', 'user-agent.md')

    write(templateFile, 'OLD-TEMPLATE')
    write(extraFile, 'EXTRA')
    write(cfgFile, 'USER-CFG')
    write(docFile, 'USER-DOC')
    write(mineSkill, 'MINE')
    write(geassPrompt, 'OLD-GEASS')
    write(lelouchFile, 'OLD-LELOUCH')
    write(userAgentExtra, 'USER-AGENT')

    const result = await svc.init(root, { force: true })

    expect(result.ok).toBe(true)
    expect(read(templateFile)).toBe('RULE0-CONTENT')
    expect(result.refreshed).toContain(templateFile)
    expect(read(extraFile)).toBe('EXTRA')
    expect(read(cfgFile)).toBe('USER-CFG')
    expect(read(docFile)).toBe('USER-DOC')
    expect(read(mineSkill)).toBe('MINE')
    // force 覆盖刷新三族 prompt 与议会代表，但不删用户额外 agent 文件
    expect(read(geassPrompt)).toBe('GEASS-PROMPT')
    expect(read(lelouchFile)).toBe('LELOUCH-A')
    expect(result.refreshed).toContain(geassPrompt)
    expect(result.refreshed).toContain(lelouchFile)
    expect(read(userAgentExtra)).toBe('USER-AGENT')
    // force 下 settings.json 仍不复制
    expect(realFs.existsSync(realPath.join(root, '.eureka', 'rules', 'settings.json'))).toBe(false)
  })
})

describe('三族治理提示词最新性（WP-D 裁决：每次初始化都写最新默认）', () => {
  const FAMILIES = ['Geass', 'Homura', 'GN-004'] as const
  const expectedDefault = (templateRoot: string, family: string): string =>
    read(realPath.join(templateRoot, '.eureka', 'agents', family, 'prompt.md'))
  const targetPrompt = (root: string, family: string): string =>
    realPath.join(root, '.eureka', 'agents', family, 'prompt.md')

  it('新仓初始化后三族 prompt 与模板默认逐字一致，且模板源未被改写', async () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })

    const beforeSource: Record<string, string> = {}
    for (const family of FAMILIES) beforeSource[family] = expectedDefault(templateRoot, family)

    const result = await svc.init(root)
    expect(result.ok).toBe(true)
    for (const family of FAMILIES) {
      expect(read(targetPrompt(root, family))).toBe(beforeSource[family])
      expect(read(realPath.join(templateRoot, '.eureka', 'agents', family, 'prompt.md'))).toBe(
        beforeSource[family]
      )
      expect(result.created).toContain(targetPrompt(root, family))
    }
  })

  it('真实 eureka_agent 默认源：新仓初始化后三族 prompt 与最新默认逐字一致', async () => {
    const repoRoot = realPath.resolve(process.cwd(), '..')
    const repoEurekaAgents = realPath.join(repoRoot, '.eureka', 'agents')
    for (const family of FAMILIES) {
      expect(realFs.existsSync(realPath.join(repoEurekaAgents, family, 'prompt.md'))).toBe(true)
    }
    const root = makeTemp('target-real-default')
    const svc = makeService({ templateRoot: repoRoot, userDataDir: makeTemp('ud') })

    const first = await svc.init(root)
    expect(first.ok).toBe(true)

    for (const family of FAMILIES) {
      const latestDefault = read(realPath.join(repoEurekaAgents, family, 'prompt.md'))
      const copy = read(targetPrompt(root, family))
      expect(copy).toBe(latestDefault)

      // 用户编辑 + 旧默认模拟
      write(targetPrompt(root, family), `OLD-EDITED-${family}`)
      expect(copy).not.toBe(`OLD-EDITED-${family}`)
    }

    // 普通原地重新初始化 → 恢复为最新默认
    const second = await svc.init(root)
    expect(second.ok).toBe(true)
    for (const family of FAMILIES) {
      expect(read(targetPrompt(root, family))).toBe(
        read(realPath.join(repoEurekaAgents, family, 'prompt.md'))
      )
    }
  })

  it('用户编辑三族后普通 init（非 force）恢复默认最新；旧版本内容无残留；其它模板仍不覆盖', async () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })

    await svc.init(root)

    // 模拟用户编辑 + 旧默认残留；同时篡改 rules（非三族 prompt，应保持不覆盖）
    for (const family of FAMILIES) write(targetPrompt(root, family), `USER-EDIT-${family}`)
    const rulesFile = realPath.join(root, '.eureka', 'rules', 'rules-0.md')
    write(rulesFile, 'USER-RULES')

    // 默认源升级到「最新」
    for (const family of FAMILIES) {
      write(realPath.join(templateRoot, '.eureka', 'agents', family, 'prompt.md'), `NEW-LATEST-${family}`)
    }

    const result = await svc.init(root)
    expect(result.ok).toBe(true)
    for (const family of FAMILIES) {
      expect(read(targetPrompt(root, family))).toBe(`NEW-LATEST-${family}`)
      expect(result.refreshed).toContain(targetPrompt(root, family))
      expect(read(targetPrompt(root, family))).not.toContain('USER-EDIT')
      expect(read(targetPrompt(root, family))).not.toContain('OLD')
    }
    expect(read(rulesFile)).toBe('USER-RULES')
    const agentsStep = result.steps.find((step) => step.step === 'agents')!
    expect(agentsStep.outcome).toBe('present')
    expect(agentsStep.files).toEqual({ created: 0, refreshed: 3, skipped: 2, failed: 0 })
  })

  it('用户编辑三族后 force init 同样恢复为最新默认；用户额外 agent 文件保留', async () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })

    await svc.init(root)
    for (const family of FAMILIES) write(targetPrompt(root, family), `USER-EDIT-FORCE-${family}`)
    const extra = realPath.join(root, '.eureka', 'agents', 'user-agent.md')
    write(extra, 'USER-EXTRA')

    for (const family of FAMILIES) {
      write(realPath.join(templateRoot, '.eureka', 'agents', family, 'prompt.md'), `FORCE-LATEST-${family}`)
    }

    const result = await svc.init(root, { force: true })
    expect(result.ok).toBe(true)
    for (const family of FAMILIES) {
      expect(read(targetPrompt(root, family))).toBe(`FORCE-LATEST-${family}`)
      expect(result.refreshed).toContain(targetPrompt(root, family))
    }
    expect(read(extra)).toBe('USER-EXTRA')
  })

  it('模板缺少三族 prompt 时不伪造成新文件（不写空内容），且 fail-closed：ok=false + 记录明确 path/reason', async () => {
    const templateRoot = makeTemp('tpl')
    seedEurekaDir(realPath.join(templateRoot, '.eureka'))
    for (const family of FAMILIES) {
      realFs.rmSync(realPath.join(templateRoot, '.eureka', 'agents', family, 'prompt.md'))
    }
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })

    const result = await svc.init(root)
    expect(result.ok).toBe(false)
    for (const family of FAMILIES) {
      expect(realFs.existsSync(targetPrompt(root, family))).toBe(false)
      const expectedPath = realPath.join(templateRoot, '.eureka', 'agents', family, 'prompt.md')
      expect(result.failed).toContainEqual({
        path: expectedPath,
        reason: 'governance prompt template missing'
      })
    }
    const agentsStep = result.steps.find((step) => step.step === 'agents')!
    expect(agentsStep.outcome).toBe('failed')
    expect(agentsStep.reason).toBe('governance prompt template missing')
  })

  it('部分缺失（缺一个 family）也 fail-closed；其余族仍按规则复制/刷新且不删目标已有文件', async () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })

    await svc.init(root)
    const missingPath = realPath.join(templateRoot, '.eureka', 'agents', 'Homura', 'prompt.md')
    realFs.rmSync(missingPath)
    write(targetPrompt(root, 'Homura'), 'EXISTING-HOMURA-ON-TARGET')
    write(targetPrompt(root, 'Geass'), 'USER-GEASS')
    write(realPath.join(templateRoot, '.eureka', 'agents', 'Geass', 'prompt.md'), 'LATEST-GEASS')

    const result = await svc.init(root, { force: true })
    expect(result.ok).toBe(false)
    expect(result.failed).toContainEqual({
      path: missingPath,
      reason: 'governance prompt template missing'
    })
    // 缺模板的族不伪造空内容，也不删除目标已有文件
    expect(read(targetPrompt(root, 'Homura'))).toBe('EXISTING-HOMURA-ON-TARGET')
    // 其余族仍按明确覆盖规则刷新
    expect(read(targetPrompt(root, 'Geass'))).toBe('LATEST-GEASS')
    expect(read(targetPrompt(root, 'GN-004'))).toBe('GN004-PROMPT')
    const agentsStep = result.steps.find((step) => step.step === 'agents')!
    expect(agentsStep.outcome).toBe('failed')
    expect(agentsStep.reason).toBe('governance prompt template missing')
  })

  it('模板根缺失时 fail-closed：ok=false 且 failed 记录模板根路径/原因', async () => {
    const templateRoot = makeTemp('tpl-empty')
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })
    const expectedTemplateRoot = realPath.join(templateRoot, '.eureka')

    const result = await svc.init(root)
    expect(result.ok).toBe(false)
    expect(result.failed).toContainEqual({
      path: expectedTemplateRoot,
      reason: 'eureka template root missing'
    })
    for (const family of FAMILIES) {
      expect(result.failed).toContainEqual({
        path: realPath.join(expectedTemplateRoot, 'agents', family, 'prompt.md'),
        reason: 'governance prompt template missing'
      })
    }
    expect(result.steps.find((step) => step.step === 'agents')?.outcome).toBe('failed')
  })

  it('模板卫生：不复制 __pycache__ 目录及 *.pyc/*.pyo（计入 skipped，不计 failed，产物中不存在）', async () => {
    const templateRoot = makeTemp('tpl-hygiene')
    seedTemplate(templateRoot)
    const pycacheDir = realPath.join(templateRoot, '.eureka', 'skills', 's1', '__pycache__')
    write(realPath.join(pycacheDir, 'pure.cpython-313.pyc'), 'PYC-BYTES')
    write(realPath.join(templateRoot, '.eureka', 'skills', 's1', 'legacy.pyo'), 'PYO-BYTES')
    write(realPath.join(templateRoot, '.eureka', 'skills', 's2', 'keep.py'), 'KEEP-PY')
    const root = makeTemp('target-hygiene')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })

    const result = await svc.init(root)
    expect(result.ok).toBe(true)
    const skillsOut = realPath.join(root, '.eureka', 'skills')
    expect(listFilesRecursive(skillsOut).length).toBe(3) // SKILL1 + SKILL2 + keep.py
    expect(realFs.existsSync(realPath.join(skillsOut, 's1', '__pycache__'))).toBe(false)
    expect(
      listFilesRecursive(skillsOut).some((file) => file.endsWith('.pyc') || file.endsWith('.pyo'))
    ).toBe(false)
    expect(read(realPath.join(skillsOut, 's2', 'keep.py'))).toBe('KEEP-PY')
    expect(result.failed).toEqual([])
    expect(result.skipped).toContain(realPath.join(skillsOut, 's1', '__pycache__'))
    expect(result.skipped).toContain(realPath.join(skillsOut, 's1', 'legacy.pyo'))
    const skillsStep = result.steps.find((step) => step.step === 'skills')!
    expect(skillsStep.outcome).toBe('created')
    expect(skillsStep.files).toEqual({ created: 3, refreshed: 0, skipped: 2, failed: 0 })
  })
})

describe('模板根解析（packaged / env 覆盖）', () => {
  it('EUREKA_TEMPLATE_ROOT 覆盖时从该目录（.eureka 形态）复制', async () => {
    const envRoot = makeTemp('env-tpl')
    seedTemplate(envRoot) // 生成 <envRoot>/.eureka
    const emptyDevRoot = makeTemp('dev-empty') // 无 .eureka；env 未生效则不会复制任何模板
    const root = makeTemp('target')
    const svc = makeService({ templateRoot: emptyDevRoot, userDataDir: makeTemp('ud') })

    process.env.EUREKA_TEMPLATE_ROOT = realPath.join(envRoot, '.eureka')
    const result = await svc.init(root)

    expect(result.ok).toBe(true)
    expect(read(realPath.join(root, '.eureka', 'rules', 'rules-0.md'))).toBe('RULE0-CONTENT')
    expectAgentsCopied(realPath.join(root, '.eureka', 'agents'))
  })

  it('packaged 且 <resourcesPath>/runtime/templates/eureka 存在时从打包模板复制', async () => {
    const resources = makeTemp('res')
    seedEurekaDir(realPath.join(resources, 'runtime', 'templates', 'eureka'))
    const emptyDevRoot = makeTemp('dev-empty')
    const root = makeTemp('target')
    const svc = makeService({
      templateRoot: emptyDevRoot,
      userDataDir: makeTemp('ud'),
      isPackaged: () => true,
      resourcesPath: () => resources
    })

    const result = await svc.init(root)

    expect(result.ok).toBe(true)
    expectAgentsCopied(realPath.join(root, '.eureka', 'agents'))
  })

  it('packaged 但打包模板缺失时回落 dev <getProjectRoot()>/.eureka', async () => {
    const resourcesEmpty = makeTemp('res-empty') // 无 runtime/templates/eureka
    const devRoot = makeTemp('dev-tpl')
    seedTemplate(devRoot)
    const root = makeTemp('target')
    const svc = makeService({
      templateRoot: devRoot,
      userDataDir: makeTemp('ud'),
      isPackaged: () => true,
      resourcesPath: () => resourcesEmpty
    })

    const result = await svc.init(root)

    expect(result.ok).toBe(true)
    expectAgentsCopied(realPath.join(root, '.eureka', 'agents'))
  })
})

describe('packaged 默认工程根（Documents/EurekaProjects）', () => {
  it('defaultRoot：env 优先；否则 <documents>/EurekaProjects', () => {
    const docs = makeTemp('docs')
    const orig = process.env.EUREKA_PROJECT_ROOT
    try {
      delete process.env.EUREKA_PROJECT_ROOT
      const svc = makeService({
        templateRoot: makeTemp('tpl'),
        userDataDir: makeTemp('ud'),
        isPackaged: () => true,
        getDocumentsDir: () => docs
      })
      expect(svc.defaultRoot()).toBe(realPath.join(docs, 'EurekaProjects'))
      process.env.EUREKA_PROJECT_ROOT = 'E:\\custom-root'
      expect(svc.defaultRoot()).toBe('E:\\custom-root')
    } finally {
      if (orig === undefined) delete process.env.EUREKA_PROJECT_ROOT
      else process.env.EUREKA_PROJECT_ROOT = orig
    }
  })

  it('init：默认工程根尚不存在时创建并完成初始化（不报 unsafe-root）', async () => {
    const docs = makeTemp('docs')
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const orig = process.env.EUREKA_PROJECT_ROOT
    try {
      delete process.env.EUREKA_PROJECT_ROOT
      const svc = makeService({
        templateRoot,
        userDataDir: makeTemp('ud'),
        isPackaged: () => true,
        resourcesPath: () => makeTemp('res-empty'),
        getDocumentsDir: () => docs
      })
      const defaultRoot = svc.defaultRoot()
      expect(defaultRoot).toBe(realPath.join(docs, 'EurekaProjects'))
      expect(realFs.existsSync(defaultRoot)).toBe(false)
      const result = await svc.init(defaultRoot)
      expect(result.ok).toBe(true)
      expect(result.degraded).toBeUndefined()
      expect(realFs.existsSync(defaultRoot)).toBe(true)
      expectAgentsCopied(realPath.join(defaultRoot, '.eureka', 'agents'))
    } finally {
      if (orig === undefined) delete process.env.EUREKA_PROJECT_ROOT
      else process.env.EUREKA_PROJECT_ROOT = orig
    }
  })
})

describe('RED 先证（判据非恒真）', () => {
  it('默认 init 的「不覆盖」判据可被反例击穿：直接复制会改变内容，init 不会', async () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })

    const templateFile = realPath.join(templateRoot, '.eureka', 'rules', 'rules-0.md')
    const targetFile = realPath.join(root, '.eureka', 'rules', 'rules-0.md')
    write(targetFile, 'USER-CONTENT')
    const before = read(targetFile)

    // RED：模拟「覆盖」这种错误行为——内容会被改写，证明断言不是恒真
    realFs.copyFileSync(templateFile, targetFile)
    expect(read(targetFile)).not.toBe(before)

    // 恢复后跑真实 init，GREEN：默认不覆盖
    realFs.writeFileSync(targetFile, before, 'utf8')
    const result = await svc.init(root)
    expect(read(targetFile)).toBe(before)
    expect(result.refreshed.length).toBe(0)
  })
})

describe('非法 root -> 零落盘', () => {
  it('相对路径 / 含 .. / 不存在目录 一律 unsafe-root 且不创建任何东西', async () => {
    const root = makeTemp('target')
    const svc = makeService({ templateRoot: makeTemp('tpl'), userDataDir: makeTemp('ud') })

    const rel = await svc.init('relative/not/absolute')
    expect(rel.ok).toBe(false)
    expect(rel.degraded).toBe('unsafe-root')
    expect(rel.created).toEqual([])
    expect(rel.steps).toEqual([])
    expect(rel.elapsedMs).toBe(0)

    const dotdot = await svc.init(realPath.join(root, 'a', '..', 'b'))
    expect(dotdot.ok).toBe(false)
    expect(dotdot.degraded).toBe('unsafe-root')

    const missing = await svc.init(realPath.join(root, 'does-not-exist'))
    expect(missing.ok).toBe(false)
    expect(missing.degraded).toBe('unsafe-root')

    expect(realFs.existsSync(realPath.join(root, '.eureka'))).toBe(false)
  })
})

describe('真实进度事件（steps / elapsedMs / onProgress）', () => {
  const makeClock = (stepMs: number): (() => number) => {
    let tick = 0
    return () => {
      const value = tick
      tick += stepMs
      return value
    }
  }

  function pathCopyDeniedFs(fs: RealFs, denyPathPart: string): RealFs {
    const realCopy = fs.copyFileSync
    const fake = Object.create(fs) as RealFs
    ;(fake as unknown as { copyFileSync: typeof fs.copyFileSync }).copyFileSync = ((...args: unknown[]) => {
      const dest = String(args[1] ?? '').replace(/\\/g, '/')
      if (dest.includes(denyPathPart.replace(/\\/g, '/'))) {
        const err = new Error('EACCES: permission denied') as Error & { code?: string }
        err.code = 'EACCES'
        throw err
      }
      return (realCopy as unknown as (...a: unknown[]) => unknown)(...args)
    }) as typeof fs.copyFileSync
    return fake
  }

  it('首次 init：steps 长度 6、按 EUREKA_PAIR_KEYS 空间序、全 created、模板计数真实、elapsedMs 有值', async () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud'), now: makeClock(4) })

    const result = await svc.init(root)

    expect(result.ok).toBe(true)
    expect(result.steps.length).toBe(6)
    expect(result.steps.map((step) => step.step)).toEqual([...EUREKA_PAIR_KEYS])
    expect(result.steps.every((step) => step.outcome === 'created')).toBe(true)
    expect(result.steps.every((step) => step.durationMs >= 0 && step.elapsedMs >= 0)).toBe(true)

    const rules = result.steps.find((step) => step.step === 'rules')!
    expect(rules.files).toEqual({ created: 3, refreshed: 0, skipped: 1, failed: 0 })
    const skills = result.steps.find((step) => step.step === 'skills')!
    expect(skills.files).toEqual({ created: 2, refreshed: 0, skipped: 0, failed: 0 })
    const agents = result.steps.find((step) => step.step === 'agents')!
    expect(agents.files).toEqual({ created: 5, refreshed: 0, skipped: 0, failed: 0 })
    expect(result.steps.find((step) => step.step === 'specs')?.files).toBeUndefined()

    const elapsed = result.steps.map((step) => step.elapsedMs)
    for (let i = 1; i < elapsed.length; i += 1) {
      expect(elapsed[i]).toBeGreaterThanOrEqual(elapsed[i - 1])
    }
    expect(result.elapsedMs).toBeGreaterThanOrEqual(elapsed[elapsed.length - 1])
    expect(result.elapsedMs).toBeGreaterThan(0)
  })

  it('二次 init（非 force）：六步 outcome 全 present，非提示词模板 skipped，三族 prompt 每次 refreshed', async () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })

    const first = await svc.init(root)
    expect(first.ok).toBe(true)
    const second = await svc.init(root)

    expect(second.ok).toBe(true)
    expect(second.steps.map((step) => step.step)).toEqual([...EUREKA_PAIR_KEYS])
    expect(second.steps.every((step) => step.outcome === 'present')).toBe(true)
    const rules = second.steps.find((step) => step.step === 'rules')!
    expect(rules.files).toEqual({ created: 0, refreshed: 0, skipped: 4, failed: 0 })
    expect(rules.reason).toBeUndefined()
    const skills = second.steps.find((step) => step.step === 'skills')!
    expect(skills.files).toEqual({ created: 0, refreshed: 0, skipped: 2, failed: 0 })
    const agents = second.steps.find((step) => step.step === 'agents')!
    expect(agents.files).toEqual({ created: 0, refreshed: 3, skipped: 2, failed: 0 })
    expect(agents.reason).toBeUndefined()
    for (const family of ['Geass', 'Homura', 'GN-004']) {
      expect(second.refreshed).toContain(
        realPath.join(root, '.eureka', 'agents', family, 'prompt.md')
      )
    }
  })

  it('模板复制失败：该步 outcome=failed + reason，result.ok=false', async () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({
      templateRoot,
      userDataDir: makeTemp('ud'),
      fs: pathCopyDeniedFs(realFs, '/.eureka/rules/rules-0.md')
    })

    const result = await svc.init(root)

    expect(result.ok).toBe(false)
    const rules = result.steps.find((step) => step.step === 'rules')!
    expect(rules.outcome).toBe('failed')
    expect(rules.reason).toContain('EACCES')
    expect(rules.files?.failed).toBeGreaterThanOrEqual(1)
    expect(result.steps.find((step) => step.step === 'specs')?.outcome).toBe('created')
  })

  it('onProgress：依次 6 个 step + 1 个 done，顺序/elapsedMs 单调不减/step 数据真实', async () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud'), now: makeClock(5) })
    const events: EurekaProjectInitProgressEvent[] = []

    const result = await svc.init(root, { onProgress: (event) => events.push(event) })

    const stepEvents = events.filter((event) => event.kind === 'step')
    const doneEvents = events.filter((event) => event.kind === 'done')
    expect(stepEvents.length).toBe(6)
    expect(doneEvents.length).toBe(1)
    expect(stepEvents.map((event) => event.step?.step)).toEqual([...EUREKA_PAIR_KEYS])
    for (const event of events) {
      expect(event.root).toBe(root)
      expect(event.elapsedMs).toBeGreaterThanOrEqual(0)
    }
    for (let i = 1; i < events.length; i += 1) {
      expect(events[i].elapsedMs).toBeGreaterThanOrEqual(events[i - 1].elapsedMs)
    }
    expect(stepEvents[0].step).toEqual(result.steps[0])
    expect(doneEvents[0].elapsedMs).toBe(result.elapsedMs)
  })

  it('onProgress 抛异常不影响 init 结果', async () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })

    const result = await svc.init(root, {
      onProgress: () => {
        throw new Error('progress listener exploded')
      }
    })

    expect(result.ok).toBe(true)
    expect(result.steps.length).toBe(6)
  })
})

describe('决策记忆', () => {
  let userDataDir: string
  let svc: EurekaProjectInitService
  let root: string

  beforeEach(() => {
    userDataDir = makeTemp('ud')
    svc = makeService({ templateRoot: makeTemp('tpl'), userDataDir })
    root = makeTemp('target')
  })

  it('set/get/clear 基本回路 + 原子写无残留临时文件', () => {
    expect(svc.getDecision(root)).toBeNull()
    svc.setDecision(root, 'initialized')
    expect(svc.getDecision(root)).toBe('initialized')
    svc.setDecision(root, 'agent-only')
    expect(svc.getDecision(root)).toBe('agent-only')
    svc.clearDecision(root)
    expect(svc.getDecision(root)).toBeNull()

    const leftovers = realFs
      .readdirSync(userDataDir)
      .filter((name) => name.includes('.tmp-'))
    expect(leftovers).toEqual([])
  })

  it('root 规范化：斜杠/盘符大小写不同视为同一条目', () => {
    svc.setDecision(root, 'initialized')
    const forward = root.replace(/\\/g, '/')
    expect(svc.getDecision(forward)).toBe('initialized')
    const lowerDrive = forward.replace(/^([A-Za-z]):/, (_m, d: string) => `${d.toLowerCase()}:`)
    expect(svc.getDecision(lowerDrive)).toBe('initialized')
  })

  it('损坏文件容错：非法 JSON -> 空表不崩，写回后可读', () => {
    const file = realPath.join(userDataDir, 'eureka-project-init-decisions.json')
    realFs.writeFileSync(file, '{ this is not json', 'utf8')

    expect(svc.getDecision(root)).toBeNull()
    svc.setDecision(root, 'initialized' as EurekaProjectDecision)
    expect(svc.getDecision(root)).toBe('initialized')
    expect(() => JSON.parse(read(file))).not.toThrow()
  })
})

describe('IPC 注册', () => {
  it('注册六个 handler 通道 + initProgress 为推送通道；probe handler 返回 success 信封', async () => {
    const { ipcMain } = await import('electron')
    const { registerEurekaProjectInitIpc } = await import('../eurekaProjectInitIpc')
    const handle = ipcMain.handle as unknown as {
      mock: { calls: Array<[string, (...args: unknown[]) => unknown]> }
      mockClear: () => void
    }
    handle.mockClear()

    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })

    registerEurekaProjectInitIpc(svc)

    const registered = handle.mock.calls.map((call) => call[0])
    for (const channel of [
      EUREKA_PROJECT_CHANNELS.probe,
      EUREKA_PROJECT_CHANNELS.init,
      EUREKA_PROJECT_CHANNELS.getDecision,
      EUREKA_PROJECT_CHANNELS.setDecision,
      EUREKA_PROJECT_CHANNELS.clearDecision,
      EUREKA_PROJECT_CHANNELS.defaultRoot
    ]) {
      expect(registered).toContain(channel)
    }
    expect(EUREKA_PROJECT_CHANNELS.initProgress).toBe('eureka-project:init-progress')
    expect(registered).not.toContain(EUREKA_PROJECT_CHANNELS.initProgress)

    const probeCall = handle.mock.calls.find((call) => call[0] === EUREKA_PROJECT_CHANNELS.probe)
    expect(probeCall).toBeDefined()
    const envelope = (await probeCall![1]({}, root)) as { success: boolean; data?: unknown }
    expect(envelope.success).toBe(true)
  })

  it('init handler 注入 onProgress 经 sender.send 推送进度（忽略渲染层脏 onProgress；destroyed 不发送）', async () => {
    const { ipcMain } = await import('electron')
    const { registerEurekaProjectInitIpc } = await import('../eurekaProjectInitIpc')
    const handle = ipcMain.handle as unknown as {
      mock: { calls: Array<[string, (...args: unknown[]) => unknown]> }
      mockClear: () => void
    }
    handle.mockClear()

    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('target')
    const svc = makeService({ templateRoot, userDataDir: makeTemp('ud') })
    registerEurekaProjectInitIpc(svc)

    const initCall = handle.mock.calls.find((call) => call[0] === EUREKA_PROJECT_CHANNELS.init)
    expect(initCall).toBeDefined()

    const send = vi.fn()
    const event = { sender: { isDestroyed: () => false, send } }
    const rendererOnProgress = vi.fn()
    const envelope = (await initCall![1](event, root, {
      force: true,
      onProgress: rendererOnProgress
    })) as { success: boolean; data?: { ok: boolean; steps: unknown[] } }
    expect(envelope.success).toBe(true)
    expect(envelope.data?.ok).toBe(true)
    expect(rendererOnProgress).not.toHaveBeenCalled()

    const progressCalls = send.mock.calls.filter(
      (call) => call[0] === EUREKA_PROJECT_CHANNELS.initProgress
    )
    expect(progressCalls.length).toBe(7)
    expect(progressCalls.filter((call) => call[1]?.kind === 'step').length).toBe(6)
    expect(progressCalls.filter((call) => call[1]?.kind === 'done').length).toBe(1)

    const root2 = makeTemp('target2')
    const destroyedSend = vi.fn()
    const destroyedEvent = { sender: { isDestroyed: () => true, send: destroyedSend } }
    const envelope2 = (await initCall![1](destroyedEvent, root2, {})) as { success: boolean }
    expect(envelope2.success).toBe(true)
    expect(destroyedSend).not.toHaveBeenCalled()
  })
})

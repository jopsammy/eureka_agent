/**
 * EurekaGovernancePromptService 单测（2026-12-14 · WP-D）
 *
 * 说明：`tests/main.setup.ts` 全局 mock 了 node 内置模块，故测试用 `vi.importActual` 取真实
 * fs/path/os，并通过依赖注入传入服务（沿用 EurekaProjectInitService 先例）。
 * 覆盖：resolveDefault / read（三族 + differs/hash）/ write（UTF-8、白名单、root 校验、路径不越界、
 * 不改默认源与他仓）/ reset（单族/全部）/ IPC 四通道注册与错误信封。
 */
import { afterEach, beforeAll, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  EUREKA_GOVERNANCE_PROMPT_CHANNELS,
  EurekaGovernancePromptError,
  EurekaGovernancePromptService,
  type EurekaGovernancePromptDeps
} from '../EurekaGovernancePromptService'

type RealFs = typeof import('node:fs')
type RealPath = typeof import('node:path')
type RealOs = typeof import('node:os')

let realFs: RealFs
let realPath: RealPath
let realOs: RealOs
let baseDir = ''
const temps: string[] = []
const FAMILIES = ['Geass', 'Homura', 'GN-004'] as const

beforeAll(async () => {
  realFs = (await vi.importActual('node:fs')) as RealFs
  realPath = (await vi.importActual('node:path')) as RealPath
  realOs = (await vi.importActual('node:os')) as RealOs
  baseDir = realFs.mkdtempSync(realPath.join(realOs.tmpdir(), 'eureka-wpd-base-'))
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

function seedTemplate(templateRoot: string): void {
  for (const family of FAMILIES) {
    write(realPath.join(templateRoot, '.eureka', 'agents', family, 'prompt.md'), `DEFAULT-${family}`)
  }
}

function seedRepo(root: string): void {
  for (const family of FAMILIES) {
    write(realPath.join(root, '.eureka', 'agents', family, 'prompt.md'), `REPO-${family}`)
  }
}

function makeService(opts: {
  templateRoot: string
  env?: () => Record<string, string | undefined>
  isPackaged?: () => boolean
  resourcesPath?: () => string
}): EurekaGovernancePromptService {
  const deps: EurekaGovernancePromptDeps = {
    fs: realFs,
    path: realPath,
    getProjectRoot: () => opts.templateRoot,
    isPackaged: opts.isPackaged ?? (() => false),
    resourcesPath: opts.resourcesPath ?? (() => ''),
    env: opts.env ?? (() => ({}))
  }
  return new EurekaGovernancePromptService(deps)
}

function repoPrompt(root: string, family: string): string {
  return realPath.join(root, '.eureka', 'agents', family, 'prompt.md')
}

describe('resolveDefault', () => {
  it('读取三族默认模板源及 hash；非法 family 拒绝', () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const svc = makeService({ templateRoot })

    for (const family of FAMILIES) {
      const def = svc.resolveDefault(family)
      expect(def.family).toBe(family)
      expect(def.content).toBe(`DEFAULT-${family}`)
      expect(def.path).toBe(realPath.join(templateRoot, '.eureka', 'agents', family, 'prompt.md'))
      expect(def.hash).toMatch(/^[0-9a-f]{64}$/)
    }

    for (const bad of ['', 'geass', '../Geass', 'Geass/../Homura', 'Unknown', 123, null]) {
      expect(() => svc.resolveDefault(bad)).toThrow(EurekaGovernancePromptError)
    }
  })

  it('EUREKA_TEMPLATE_ROOT 覆盖默认源解析（与初始化模板解析同口径）', () => {
    const envTemplate = makeTemp('env-tpl')
    seedTemplate(envTemplate)
    const devRoot = makeTemp('dev-empty')
    const svc = makeService({
      templateRoot: devRoot,
      env: () => ({ EUREKA_TEMPLATE_ROOT: realPath.join(envTemplate, '.eureka') })
    })

    expect(svc.resolveDefault('Geass').content).toBe('DEFAULT-Geass')
    expect(svc.resolveDefault('Geass').path).toBe(
      realPath.join(envTemplate, '.eureka', 'agents', 'Geass', 'prompt.md')
    )
  })

  it('默认源缺失时 resolveDefault 抛错（不返回空内容）', () => {
    const templateRoot = makeTemp('tpl-missing')
    const svc = makeService({ templateRoot })
    expect(() => svc.resolveDefault('Homura')).toThrow(EurekaGovernancePromptError)
  })
})

describe('read', () => {
  it('返回三族内容、path、defaultContent、differs、hash；编辑后 differs=true；缺失副本 differs=true', () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('repo')
    seedRepo(root)
    write(repoPrompt(root, 'Homura'), 'custom homura 中文')
    realFs.rmSync(repoPrompt(root, 'GN-004'))
    const svc = makeService({ templateRoot })

    const snap = svc.read(root)
    expect(snap.root).toBe(realPath.resolve(root))
    expect(snap.families.map((entry) => entry.family)).toEqual([...FAMILIES])

    const geass = snap.families.find((entry) => entry.family === 'Geass')!
    expect(geass.path).toBe(repoPrompt(root, 'Geass'))
    expect(geass.exists).toBe(true)
    expect(geass.content).toBe('REPO-Geass')
    expect(geass.defaultContent).toBe('DEFAULT-Geass')
    expect(geass.differs).toBe(true)
    expect(geass.hash).toMatch(/^[0-9a-f]{64}$/)
    expect(geass.defaultHash).toMatch(/^[0-9a-f]{64}$/)

    const homura = snap.families.find((entry) => entry.family === 'Homura')!
    expect(homura.content).toBe('custom homura 中文')
    expect(homura.differs).toBe(true)

    const gn = snap.families.find((entry) => entry.family === 'GN-004')!
    expect(gn.exists).toBe(false)
    expect(gn.content).toBe('')
    expect(gn.differs).toBe(true)
  })

  it('副本与默认逐字一致时 differs=false', () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('repo')
    for (const family of FAMILIES) {
      write(repoPrompt(root, family), `DEFAULT-${family}`)
    }
    const svc = makeService({ templateRoot })

    const snap = svc.read(root)
    for (const entry of snap.families) {
      expect(entry.exists).toBe(true)
      expect(entry.differs).toBe(false)
      expect(entry.hash).toBe(entry.defaultHash)
    }
  })
})

describe('write', () => {
  it('UTF-8 写入当前工程仓副本；不影响默认源与其他工程仓/其他族', () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('repo')
    seedRepo(root)
    const otherRepo = makeTemp('other-repo')
    seedRepo(otherRepo)
    const svc = makeService({ templateRoot })

    const content = '新的 Geass 提示词\n中文内容 UTF-8 ✓'
    const result = svc.write(root, 'Geass', content)

    expect(result.root).toBe(realPath.resolve(root))
    expect(result.entry.family).toBe('Geass')
    expect(result.entry.content).toBe(content)
    expect(result.entry.exists).toBe(true)
    expect(result.entry.differs).toBe(true)
    expect(read(repoPrompt(root, 'Geass'))).toBe(content)

    // 其他族 / 其他工程仓 / 默认源不变
    expect(read(repoPrompt(root, 'Homura'))).toBe('REPO-Homura')
    expect(read(repoPrompt(otherRepo, 'Geass'))).toBe('REPO-Geass')
    expect(read(realPath.join(templateRoot, '.eureka', 'agents', 'Geass', 'prompt.md'))).toBe(
      'DEFAULT-Geass'
    )
  })

  it('副本不存在时创建父目录并写入（工程仓已存在）', () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('repo-empty')
    const svc = makeService({ templateRoot })

    const result = svc.write(root, 'Homura', 'fresh')
    expect(result.entry.exists).toBe(true)
    expect(read(repoPrompt(root, 'Homura'))).toBe('fresh')
  })

  it('family 白名单：非法 family 一律拒绝且不落盘', () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('repo')
    seedRepo(root)
    const svc = makeService({ templateRoot })

    const before = read(repoPrompt(root, 'Geass'))
    for (const bad of ['geass', '../Geass', 'Geass/../Homura', 'Unknown', '', 42, null]) {
      expect(() => svc.write(root, bad, 'HACK')).toThrow(EurekaGovernancePromptError)
    }
    expect(read(repoPrompt(root, 'Geass'))).toBe(before)
  })

  it('content 非字符串拒绝', () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('repo')
    seedRepo(root)
    const svc = makeService({ templateRoot })
    for (const bad of [null, 123, {}, []]) {
      expect(() => svc.write(root, 'Geass', bad)).toThrow(EurekaGovernancePromptError)
    }
  })

  it('root 校验：相对路径 / 含 .. / 不存在 / 非目录 / 空串一律拒绝且不落盘', () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('repo')
    seedRepo(root)
    const file = realPath.join(root, 'not-a-dir.txt')
    write(file, 'x')
    const svc = makeService({ templateRoot })

    const badRoots: unknown[] = [
      'relative/root',
      realPath.join(root, 'a', '..', 'b'),
      realPath.join(root, 'does-not-exist'),
      file,
      '',
      '   ',
      null,
      42
    ]
    for (const bad of badRoots) {
      expect(() => svc.write(bad as string, 'Geass', 'HACK')).toThrow(EurekaGovernancePromptError)
      expect(() => svc.read(bad as string)).toThrow(EurekaGovernancePromptError)
    }
    expect(read(repoPrompt(root, 'Geass'))).toBe('REPO-Geass')
  })
})

describe('reset', () => {
  it('单族还原：仅该族副本覆盖为最新默认；其他族不变；默认源不变', () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('repo')
    seedRepo(root)
    const svc = makeService({ templateRoot })

    const result = svc.reset(root, 'Homura')
    expect(result.resetFamilies).toEqual(['Homura'])
    expect(read(repoPrompt(root, 'Homura'))).toBe('DEFAULT-Homura')
    expect(read(repoPrompt(root, 'Geass'))).toBe('REPO-Geass')
    expect(read(repoPrompt(root, 'GN-004'))).toBe('REPO-GN-004')
    expect(read(realPath.join(templateRoot, '.eureka', 'agents', 'Homura', 'prompt.md'))).toBe(
      'DEFAULT-Homura'
    )
    const homura = result.families.find((entry) => entry.family === 'Homura')!
    expect(homura.differs).toBe(false)
  })

  it('全部还原（all）：三族均覆盖为最新默认；非法 target 拒绝', () => {
    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('repo')
    seedRepo(root)
    const svc = makeService({ templateRoot })

    const result = svc.reset(root, 'all')
    expect(result.resetFamilies).toEqual([...FAMILIES])
    for (const family of FAMILIES) {
      expect(read(repoPrompt(root, family))).toBe(`DEFAULT-${family}`)
      const entry = result.families.find((item) => item.family === family)!
      expect(entry.differs).toBe(false)
    }

    const before = read(repoPrompt(root, 'Geass'))
    expect(() => svc.reset(root, 'Unknown' as never)).toThrow(EurekaGovernancePromptError)
    expect(() => svc.reset(root, '../Geass' as never)).toThrow(EurekaGovernancePromptError)
    expect(read(repoPrompt(root, 'Geass'))).toBe(before)
  })
})

describe('IPC 注册与信封', () => {
  it('注册四通道；read/write/reset/resolveDefault 返回 success 信封；错误返回 success:false', async () => {
    const { ipcMain } = await import('electron')
    const { registerEurekaGovernancePromptIpc } = await import('../eurekaGovernancePromptIpc')
    const handle = ipcMain.handle as unknown as {
      mock: { calls: Array<[string, (...args: unknown[]) => unknown]> }
      mockClear: () => void
    }
    handle.mockClear()

    const templateRoot = makeTemp('tpl')
    seedTemplate(templateRoot)
    const root = makeTemp('repo')
    seedRepo(root)
    const svc = makeService({ templateRoot })

    registerEurekaGovernancePromptIpc(svc)

    const registered = handle.mock.calls.map((call) => call[0])
    for (const channel of [
      EUREKA_GOVERNANCE_PROMPT_CHANNELS.resolveDefault,
      EUREKA_GOVERNANCE_PROMPT_CHANNELS.read,
      EUREKA_GOVERNANCE_PROMPT_CHANNELS.write,
      EUREKA_GOVERNANCE_PROMPT_CHANNELS.reset
    ]) {
      expect(registered).toContain(channel)
    }

    const callHandler = async (channel: string, ...args: unknown[]) => {
      const call = handle.mock.calls.find((item) => item[0] === channel)
      expect(call).toBeDefined()
      return call![1]({}, ...args) as Promise<{ success: boolean; data?: any; error?: { message: string } }>
    }

    const defEnv = await callHandler(EUREKA_GOVERNANCE_PROMPT_CHANNELS.resolveDefault, 'Geass')
    expect(defEnv.success).toBe(true)
    expect(defEnv.data.content).toBe('DEFAULT-Geass')

    const readEnv = await callHandler(EUREKA_GOVERNANCE_PROMPT_CHANNELS.read, root)
    expect(readEnv.success).toBe(true)
    expect(readEnv.data.families).toHaveLength(3)

    const writeEnv = await callHandler(
      EUREKA_GOVERNANCE_PROMPT_CHANNELS.write,
      root,
      'GN-004',
      'IPC-CONTENT'
    )
    expect(writeEnv.success).toBe(true)
    expect(writeEnv.data.family).toBe('GN-004')
    expect(read(repoPrompt(root, 'GN-004'))).toBe('IPC-CONTENT')

    const resetEnv = await callHandler(EUREKA_GOVERNANCE_PROMPT_CHANNELS.reset, root, 'all')
    expect(resetEnv.success).toBe(true)
    expect(resetEnv.data.resetFamilies).toEqual([...FAMILIES])

    // 错误信封：非法 family / 越界 root
    const badFamily = await callHandler(
      EUREKA_GOVERNANCE_PROMPT_CHANNELS.write,
      root,
      '../Geass',
      'HACK'
    )
    expect(badFamily.success).toBe(false)
    expect(badFamily.error?.message).toMatch(/invalid governance prompt family/)

    const badRoot = await callHandler(EUREKA_GOVERNANCE_PROMPT_CHANNELS.read, 'relative/root')
    expect(badRoot.success).toBe(false)
    expect(badRoot.error?.message).toMatch(/invalid project root/)

    const badReadRoot = await callHandler(EUREKA_GOVERNANCE_PROMPT_CHANNELS.read, 123)
    expect(badReadRoot.success).toBe(false)
  })
})

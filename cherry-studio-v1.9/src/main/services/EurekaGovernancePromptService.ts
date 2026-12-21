/**
 * EurekaGovernancePromptService（2026-12-14 · WP-D）
 *
 * 三族治理提示词（Geass / Homura / GN-004）深度设置的主进程服务：
 * - `resolveDefault(family)`：读取默认模板源 `<templateEureka>/agents/<family>/prompt.md`
 *   （模板源解析复用 `EurekaProjectInitService.resolveEurekaTemplateEurekaDir`：EUREKA_TEMPLATE_ROOT /
 *   packaged runtime templates / `<projectRoot>/.eureka`）。
 * - `read(root)`：读取「当前活动会话工程仓」root 下 `.eureka/agents/<family>/prompt.md` 三族副本，
 *   返回 path / content / defaultContent / differs / hash。
 * - `write(root, family, content)`：校验 family 白名单、root 绝对且存在为目录、目标路径解析后不得越界，
 *   UTF-8 写入当前工程仓副本（不改默认源、不写其他工程仓）。
 * - `reset(root, family | 'all')`：把当前工程仓副本覆盖还原为最新默认内容。
 *
 * 内部 IPC 通道为字面量常量（不改 IpcChannel 权威面），IPC 见 `eurekaGovernancePromptIpc.ts`。
 */
import crypto from 'node:crypto'
import fsDefault from 'node:fs'
import pathDefault from 'node:path'

import { app } from 'electron'

import { getProjectRoot } from '../apiServer/portSpectrum'
import {
  EUREKA_GOVERNANCE_PROMPT_FAMILIES,
  resolveEurekaTemplateEurekaDir,
  type EurekaGovernancePromptFamily
} from './EurekaProjectInitService'

export { EUREKA_GOVERNANCE_PROMPT_FAMILIES, type EurekaGovernancePromptFamily }

export const EUREKA_GOVERNANCE_PROMPT_CHANNELS = {
  resolveDefault: 'eureka-governance-prompt:resolve-default',
  read: 'eureka-governance-prompt:read',
  write: 'eureka-governance-prompt:write',
  reset: 'eureka-governance-prompt:reset'
} as const

/** 还原目标：单族或全部 */
export type EurekaGovernancePromptResetTarget = EurekaGovernancePromptFamily | 'all'

export interface EurekaGovernancePromptDefault {
  family: EurekaGovernancePromptFamily
  path: string
  content: string
  hash: string
}

export interface EurekaGovernancePromptEntry {
  family: EurekaGovernancePromptFamily
  path: string
  exists: boolean
  content: string
  defaultPath: string
  defaultExists: boolean
  defaultContent: string
  differs: boolean
  hash: string
  defaultHash: string
}

export interface EurekaGovernancePromptSnapshot {
  root: string
  families: EurekaGovernancePromptEntry[]
}

export interface EurekaGovernancePromptWriteResult {
  root: string
  entry: EurekaGovernancePromptEntry
}

export interface EurekaGovernancePromptResetResult {
  root: string
  resetFamilies: EurekaGovernancePromptFamily[]
  families: EurekaGovernancePromptEntry[]
}

export interface EurekaGovernancePromptDeps {
  fs?: typeof fsDefault
  path?: typeof pathDefault
  getProjectRoot?: () => string
  isPackaged?: () => boolean
  resourcesPath?: () => string
  env?: () => Record<string, string | undefined>
}

export class EurekaGovernancePromptError extends Error {
  readonly code = 'EUREKA_GOVERNANCE_PROMPT_FAILED'
  constructor(message: string) {
    super(message)
    this.name = 'EurekaGovernancePromptError'
  }
}

const sha256 = (content: string): string =>
  crypto.createHash('sha256').update(content, 'utf8').digest('hex')

const isEnoent = (error: unknown): boolean =>
  !!error && typeof error === 'object' && (error as { code?: unknown }).code === 'ENOENT'

export class EurekaGovernancePromptService {
  private readonly fsImpl: typeof fsDefault
  private readonly pathImpl: typeof pathDefault
  private readonly resolveProjectRoot: () => string
  private readonly isPackaged: () => boolean
  private readonly resourcesPath: () => string
  private readonly env: () => Record<string, string | undefined>

  constructor(deps: EurekaGovernancePromptDeps = {}) {
    this.fsImpl = deps.fs ?? fsDefault
    this.pathImpl = deps.path ?? pathDefault
    this.resolveProjectRoot = deps.getProjectRoot ?? (() => getProjectRoot())
    this.isPackaged = deps.isPackaged ?? (() => app.isPackaged)
    this.resourcesPath = deps.resourcesPath ?? (() => process.resourcesPath ?? '')
    this.env = deps.env ?? (() => process.env)
  }

  private assertFamily(family: unknown): EurekaGovernancePromptFamily {
    if (typeof family !== 'string' || !(EUREKA_GOVERNANCE_PROMPT_FAMILIES as readonly string[]).includes(family)) {
      throw new EurekaGovernancePromptError(
        `invalid governance prompt family: ${String(family)} (allowed: ${EUREKA_GOVERNANCE_PROMPT_FAMILIES.join(', ')})`
      )
    }
    return family as EurekaGovernancePromptFamily
  }

  private resolvesToExistingDir(target: string): boolean {
    try {
      return this.fsImpl.statSync(target).isDirectory()
    } catch {
      return false
    }
  }

  private resolveTemplateEurekaDir(): string {
    return resolveEurekaTemplateEurekaDir({
      path: this.pathImpl,
      exists: (target) => this.resolvesToExistingDir(target),
      projectRoot: this.resolveProjectRoot(),
      isPackaged: this.isPackaged(),
      resourcesPath: this.resourcesPath(),
      env: this.env()
    })
  }

  private validateRoot(root: unknown): string {
    if (typeof root !== 'string' || root.trim() === '' || root.includes('\0')) {
      throw new EurekaGovernancePromptError('invalid project root: expected non-empty absolute path')
    }
    if (root.split(/[\\/]+/).includes('..')) {
      throw new EurekaGovernancePromptError('invalid project root: path traversal is not allowed')
    }
    if (!this.pathImpl.isAbsolute(root)) {
      throw new EurekaGovernancePromptError('invalid project root: expected absolute path')
    }
    let abs: string
    try {
      abs = this.pathImpl.resolve(root)
    } catch {
      throw new EurekaGovernancePromptError('invalid project root: path cannot be resolved')
    }
    if (!this.resolvesToExistingDir(abs)) {
      throw new EurekaGovernancePromptError(`invalid project root: directory does not exist (${abs})`)
    }
    return abs
  }

  /** 解析当前工程仓副本路径，并保证解析结果严格位于 root 内。 */
  private resolveRepoPromptPath(absRoot: string, family: EurekaGovernancePromptFamily): string {
    const target = this.pathImpl.resolve(absRoot, '.eureka', 'agents', family, 'prompt.md')
    const rel = this.pathImpl.relative(absRoot, target)
    if (rel === '' || rel.startsWith('..') || this.pathImpl.isAbsolute(rel)) {
      throw new EurekaGovernancePromptError('invalid governance prompt path: target escapes project root')
    }
    return target
  }

  private resolveDefaultPromptPath(family: EurekaGovernancePromptFamily): string {
    return this.pathImpl.join(this.resolveTemplateEurekaDir(), 'agents', family, 'prompt.md')
  }

  private readFileUtf8(target: string): { exists: boolean; content: string } {
    try {
      const raw = this.fsImpl.readFileSync(target, 'utf8') as string | Buffer
      return { exists: true, content: typeof raw === 'string' ? raw : raw.toString('utf8') }
    } catch (error) {
      if (isEnoent(error)) return { exists: false, content: '' }
      throw error
    }
  }

  /** 读取默认模板源中的单族提示词。 */
  resolveDefault(family: unknown): EurekaGovernancePromptDefault {
    const safeFamily = this.assertFamily(family)
    const target = this.resolveDefaultPromptPath(safeFamily)
    let content: string
    try {
      const raw = this.fsImpl.readFileSync(target, 'utf8') as string | Buffer
      content = typeof raw === 'string' ? raw : raw.toString('utf8')
    } catch (error) {
      throw new EurekaGovernancePromptError(
        `failed to read default prompt for ${safeFamily} at ${target}: ${
          error instanceof Error ? error.message : String(error)
        }`
      )
    }
    return { family: safeFamily, path: target, content, hash: sha256(content) }
  }

  private buildEntry(absRoot: string, family: EurekaGovernancePromptFamily): EurekaGovernancePromptEntry {
    const target = this.resolveRepoPromptPath(absRoot, family)
    const current = this.readFileUtf8(target)
    const defaultPath = this.resolveDefaultPromptPath(family)
    const def = this.readFileUtf8(defaultPath)
    return {
      family,
      path: target,
      exists: current.exists,
      content: current.content,
      defaultPath,
      defaultExists: def.exists,
      defaultContent: def.content,
      differs: current.exists !== def.exists || current.content !== def.content,
      hash: sha256(current.content),
      defaultHash: sha256(def.content)
    }
  }

  /** 读取当前工程仓三族提示词副本及与默认的一致性。 */
  read(root: string): EurekaGovernancePromptSnapshot {
    const absRoot = this.validateRoot(root)
    return {
      root: absRoot,
      families: EUREKA_GOVERNANCE_PROMPT_FAMILIES.map((family) => this.buildEntry(absRoot, family))
    }
  }

  /** 写入当前工程仓单族提示词副本（UTF-8）。 */
  write(root: string, family: unknown, content: unknown): EurekaGovernancePromptWriteResult {
    const absRoot = this.validateRoot(root)
    const safeFamily = this.assertFamily(family)
    if (typeof content !== 'string') {
      throw new EurekaGovernancePromptError('invalid prompt content: expected string')
    }
    const target = this.resolveRepoPromptPath(absRoot, safeFamily)
    try {
      this.fsImpl.mkdirSync(this.pathImpl.dirname(target), { recursive: true })
      this.fsImpl.writeFileSync(target, content, 'utf8')
    } catch (error) {
      throw new EurekaGovernancePromptError(
        `failed to write governance prompt for ${safeFamily}: ${
          error instanceof Error ? error.message : String(error)
        }`
      )
    }
    return { root: absRoot, entry: this.buildEntry(absRoot, safeFamily) }
  }

  /** 将当前工程仓单族或全部三族提示词副本还原为最新默认内容。 */
  reset(root: string, target: EurekaGovernancePromptResetTarget = 'all'): EurekaGovernancePromptResetResult {
    const absRoot = this.validateRoot(root)
    let families: EurekaGovernancePromptFamily[]
    if (target === 'all') {
      families = [...EUREKA_GOVERNANCE_PROMPT_FAMILIES]
    } else {
      families = [this.assertFamily(target)]
    }

    const resetFamilies: EurekaGovernancePromptFamily[] = []
    for (const family of families) {
      const def = this.resolveDefault(family)
      const dest = this.resolveRepoPromptPath(absRoot, family)
      try {
        this.fsImpl.mkdirSync(this.pathImpl.dirname(dest), { recursive: true })
        this.fsImpl.writeFileSync(dest, def.content, 'utf8')
      } catch (error) {
        throw new EurekaGovernancePromptError(
          `failed to reset governance prompt for ${family}: ${
            error instanceof Error ? error.message : String(error)
          }`
        )
      }
      resetFamilies.push(family)
    }

    return {
      root: absRoot,
      resetFamilies,
      families: EUREKA_GOVERNANCE_PROMPT_FAMILIES.map((family) => this.buildEntry(absRoot, family))
    }
  }
}

export const eurekaGovernancePromptService = new EurekaGovernancePromptService()

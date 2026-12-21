/**
 * EurekaProjectInitService（f29 追加波 W6-B · 主进程工程仓初始化核心）
 *
 * 职责：
 * - `probe(root)`：只 stat 顶层 `.eureka` + 六对标物 + `.trae`/`.opencode`，不递归、不读内容；fail-closed。
 *   `exists` 表示 `.eureka` 目录存在（物理语义）；`initialized` 表示六对标物齐全且无 degraded
 *   （初始化完成判据；仅 `.eureka` 空壳如只有 sessions.index.db 时为 false）。
 * - `init(root,{force})`：建六对标物目录；首次从模板 `<templateRoot>/.eureka/{rules,skills,agents}` 只新增不覆盖；
 *   `force:true` 仅按模板清单覆盖刷新 rules/skills/agents 模板内文件，不删用户额外文件，不触碰
 *   `config/settings.json`、`sessions.index.*`、`documents/**`、`.eureka/.anchors/**` 等既有内容。
 * - 例外（三族治理提示词最新性）：`.eureka/agents/{Geass,Homura,GN-004}/prompt.md` 在每次 init（新初始化 /
 *   原地重新初始化，无论 force 与否）都从默认模板源写入/覆盖为最新默认值；其余模板文件保持原语义。
 * - 决策记忆：`<userData>/eureka-project-init-decisions.json`（规范化 root -> agent-only|initialized），原子写。
 *
 * 通道（内部 IPC，非 public 契约）：字面量常量，main 与 preload 两侧同值，不改 IpcChannel.ts/.js 权威面。
 * 边界：不碰 W6-A（核/桥/工程仓穿透）、W6-C（渲染层）、public/、.trae/rules/、AGENTS.md、current-note.md。
 */
import fsDefault from 'node:fs'
import type { Dirent } from 'node:fs'
import os from 'node:os'
import pathDefault from 'node:path'

import { app } from 'electron'

import { getProjectRoot } from '../apiServer/portSpectrum'
import { resolveDefaultPackagedProjectRoot } from './runtime/packagedPaths'

export type EurekaPairKey = 'rules' | 'skills' | 'agents' | 'specs' | 'config' | 'documents'
export type EurekaProjectDecision = 'agent-only' | 'initialized'
export type EurekaProjectProbeDegraded = 'timeout' | 'permission'

export interface EurekaProjectProbeResult {
  root: string
  exists: boolean
  /** 六对标物齐全且无 degraded（fail-closed）；`.eureka` 不存在或仅空壳时为 false。 */
  initialized: boolean
  pairs: Record<EurekaPairKey, boolean>
  legacy: { trae: boolean; opencode: boolean }
  degraded?: EurekaProjectProbeDegraded
  elapsedMs: number
}

export interface EurekaProjectInitFilesSummary {
  created: number
  refreshed: number
  skipped: number
  failed: number
}

export interface EurekaProjectInitStepResult {
  step: EurekaPairKey
  outcome: 'created' | 'present' | 'failed'
  durationMs: number
  elapsedMs: number
  files?: EurekaProjectInitFilesSummary
  reason?: string
}

export interface EurekaProjectInitProgressEvent {
  root: string
  kind: 'step' | 'done'
  step?: EurekaProjectInitStepResult
  elapsedMs: number
}

export interface EurekaProjectInitResult {
  ok: boolean
  root: string
  created: string[]
  refreshed: string[]
  skipped: string[]
  failed: Array<{ path: string; reason: string }>
  degraded?: string
  steps: EurekaProjectInitStepResult[]
  elapsedMs: number
}

export interface EurekaProjectInitOptions {
  force?: boolean
  onProgress?: (event: EurekaProjectInitProgressEvent) => void
}

/** IPC 统一信封（与既有主进程 IPC 风格一致） */
export interface EurekaProjectIpcEnvelope<T = unknown> {
  success: boolean
  data?: T
  error?: { message: string }
}

/** 内部 IPC 通道（字面量；preload 侧同值，f42/EurekaFiles 先例：不改 IpcChannel） */
export const EUREKA_PROJECT_CHANNELS = {
  probe: 'eureka-project:probe',
  init: 'eureka-project:init',
  initProgress: 'eureka-project:init-progress',
  getDecision: 'eureka-project:get-decision',
  setDecision: 'eureka-project:set-decision',
  clearDecision: 'eureka-project:clear-decision',
  defaultRoot: 'eureka-project:default-root'
} as const

export const EUREKA_PAIR_KEYS: readonly EurekaPairKey[] = [
  'rules',
  'skills',
  'agents',
  'specs',
  'config',
  'documents'
]

/** 需要 .gitkeep 占位的标物（rules/skills/agents 由模板内容填充） */
const GITKEEP_PAIRS = new Set<EurekaPairKey>(['specs', 'config', 'documents'])

/** 模板复制域（force 刷新仅限此三对标物） */
const TEMPLATE_PAIRS = ['rules', 'skills', 'agents'] as const

/** 三族治理提示词家族（白名单；每次 init 强制写为最新默认的副本） */
export const EUREKA_GOVERNANCE_PROMPT_FAMILIES = ['Geass', 'Homura', 'GN-004'] as const
export type EurekaGovernancePromptFamily = (typeof EUREKA_GOVERNANCE_PROMPT_FAMILIES)[number]

/** 禁止从模板复制的文件名（示例/契约 schema 之外一律不复制） */
const FORBIDDEN_TEMPLATE_FILES = new Set(['settings.json'])

const DECISIONS_FILE = 'eureka-project-init-decisions.json'
const DEFAULT_PROBE_TIMEOUT_MS = 2000

export interface EurekaProjectInitDeps {
  fs?: typeof fsDefault
  path?: typeof pathDefault
  getProjectRoot?: () => string
  getUserDataDir?: () => string
  now?: () => number
  probeTimeoutMs?: number
  /** packaged 判定（默认 `() => app.isPackaged`）；测试可注入 */
  isPackaged?: () => boolean
  /** resources 根（默认 `() => process.resourcesPath ?? ''`）；测试可注入 */
  resourcesPath?: () => string
  /** 用户文档目录（默认 `() => app.getPath('documents')`）；测试可注入 */
  getDocumentsDir?: () => string
}

interface StatOutcome {
  present: boolean
  dir: boolean
  error?: boolean
}

const errorReason = (error: unknown): string => {
  if (error instanceof Error && error.message) return error.message
  return String(error)
}

const isEnoent = (error: unknown): boolean =>
  !!error && typeof error === 'object' && (error as { code?: unknown }).code === 'ENOENT'

/**
 * 解析初始化模板骨 `.eureka` 目录（含 rules/skills/agents）。
 *
 * 优先级（保持向后兼容）：
 * 1. `EUREKA_TEMPLATE_ROOT` 非空 → 直接作为 `<...>/.eureka` 形态的模板根。
 * 2. packaged 且 `<resourcesPath>/runtime/templates/eureka` 存在 → 用打包模板（F44-E 布局）。
 * 3. 回落 `<projectRoot>/.eureka`（dev 现有行为）。
 *
 * 导出供 `EurekaGovernancePromptService` 共用同一默认源解析口径。
 */
export function resolveEurekaTemplateEurekaDir(args: {
  path: typeof pathDefault
  exists: (target: string) => boolean
  projectRoot: string
  isPackaged: boolean
  resourcesPath: string
  env: Record<string, string | undefined>
}): string {
  const fromEnv = args.env.EUREKA_TEMPLATE_ROOT
  if (typeof fromEnv === 'string' && fromEnv.trim() !== '') return fromEnv.trim()

  if (args.isPackaged) {
    const packaged = args.path.join(args.resourcesPath, 'runtime', 'templates', 'eureka')
    if (packaged && args.exists(packaged)) return packaged
  }

  return args.path.join(args.projectRoot, '.eureka')
}

export class EurekaProjectInitService {
  private readonly fsImpl: typeof fsDefault
  private readonly pathImpl: typeof pathDefault
  private readonly resolveProjectRoot: () => string
  private readonly resolveUserDataDir: () => string
  private readonly now: () => number
  private readonly probeTimeoutMs: number
  private readonly isPackaged: () => boolean
  private readonly resourcesPath: () => string
  private readonly resolveDocumentsDir: () => string
  private readonly rootLocks = new Map<string, Promise<unknown>>()

  constructor(deps: EurekaProjectInitDeps = {}) {
    this.fsImpl = deps.fs ?? fsDefault
    this.pathImpl = deps.path ?? pathDefault
    this.resolveProjectRoot = deps.getProjectRoot ?? (() => getProjectRoot())
    this.resolveUserDataDir = deps.getUserDataDir ?? (() => app.getPath('userData'))
    this.now = deps.now ?? (() => Date.now())
    this.probeTimeoutMs = deps.probeTimeoutMs ?? DEFAULT_PROBE_TIMEOUT_MS
    this.isPackaged = deps.isPackaged ?? (() => app.isPackaged)
    this.resourcesPath = deps.resourcesPath ?? (() => process.resourcesPath ?? '')
    this.resolveDocumentsDir = deps.getDocumentsDir ?? (() => app.getPath('documents'))
  }

  /**
   * 默认工程根：`EUREKA_PROJECT_ROOT` 优先；
   * packaged → `<documents>/EurekaProjects`（fallback `<homedir>/Documents/EurekaProjects`）；
   * dev → `getProjectRoot()`（现有仓库根语义）。
   */
  defaultRoot(): string {
    const fromEnv = process.env.EUREKA_PROJECT_ROOT
    if (typeof fromEnv === 'string' && fromEnv.trim() !== '') return fromEnv.trim()
    if (this.isPackaged()) {
      let documentsPath = ''
      try {
        documentsPath = this.resolveDocumentsDir() || ''
      } catch {
        documentsPath = ''
      }
      let homedir = ''
      try {
        homedir = os.homedir() || ''
      } catch {
        /* fallback handled by pure function */
      }
      return resolveDefaultPackagedProjectRoot({ documentsPath, homedir, pathImpl: this.pathImpl })
    }
    return this.resolveProjectRoot()
  }

  /**
   * 顶层 fast probe：只 stat，不递归、不读内容。
   * 根不存在（ENOENT）= 权威缺失（exists:false，无 degraded）；根不可读（EACCES 等）= degraded:'permission'。
   */
  async probe(root: string): Promise<EurekaProjectProbeResult> {
    const startedAt = this.now()
    const result: EurekaProjectProbeResult = {
      root: typeof root === 'string' ? root : '',
      exists: false,
      initialized: false,
      pairs: emptyPairs(),
      legacy: { trae: false, opencode: false },
      elapsedMs: 0
    }

    if (typeof root !== 'string' || root.trim() === '' || root.includes('\0')) {
      result.degraded = 'permission'
      result.elapsedMs = Math.max(0, this.now() - startedAt)
      return result
    }

    const work = this.settleProbe(root, result)
    let timedOut = false
    let timer: ReturnType<typeof setTimeout> | undefined
    const timeout = new Promise<void>((resolve) => {
      timer = setTimeout(() => {
        timedOut = true
        resolve()
      }, this.probeTimeoutMs)
    })

    try {
      await Promise.race([work, timeout])
    } finally {
      if (timer !== undefined) clearTimeout(timer)
      void work.catch(() => undefined)
    }

    if (timedOut) {
      return {
        root,
        exists: false,
        initialized: false,
        pairs: emptyPairs(),
        legacy: { trae: false, opencode: false },
        degraded: 'timeout',
        elapsedMs: Math.max(0, this.now() - startedAt)
      }
    }

    result.elapsedMs = Math.max(0, this.now() - startedAt)
    return result
  }

  private async settleProbe(root: string, out: EurekaProjectProbeResult): Promise<void> {
    const rootStat = await this.statEntry(root)
    if (rootStat.error) {
      out.degraded = 'permission'
      return
    }
    if (!rootStat.present || !rootStat.dir) {
      // 根不存在：.eureka 必然缺失（权威）
      return
    }

    const eurekaStat = await this.statEntry(this.pathImpl.join(root, '.eureka'))
    if (eurekaStat.error) {
      out.degraded = 'permission'
      return
    }
    out.exists = eurekaStat.present && eurekaStat.dir

    if (out.exists) {
      const pairStates = await Promise.all(
        EUREKA_PAIR_KEYS.map((key) => this.statEntry(this.pathImpl.join(root, '.eureka', key)))
      )
      EUREKA_PAIR_KEYS.forEach((key, index) => {
        const state = pairStates[index]
        if (state.error) {
          out.degraded = 'permission'
        }
        out.pairs[key] = state.present && state.dir
      })
    }

    const legacyStates = await Promise.all(
      (['trae', 'opencode'] as const).map((key) => this.statEntry(this.pathImpl.join(root, `.${key}`)))
    )
    ;(['trae', 'opencode'] as const).forEach((key, index) => {
      const state = legacyStates[index]
      if (state.error) {
        out.degraded = 'permission'
      }
      out.legacy[key] = state.present && state.dir
    })

    if (
      out.exists &&
      out.degraded === undefined &&
      EUREKA_PAIR_KEYS.every((key) => out.pairs[key] === true)
    ) {
      out.initialized = true
    }
  }

  private async statEntry(target: string): Promise<StatOutcome> {
    try {
      const stat = await this.fsImpl.promises.stat(target)
      return { present: true, dir: stat.isDirectory() }
    } catch (error) {
      if (isEnoent(error)) return { present: false, dir: false }
      return { present: false, dir: false, error: true }
    }
  }

  /**
   * 初始化工程仓。root 非法（非绝对 / 含 .. / 不存在 / 非目录）→ ok:false, degraded:'unsafe-root'，零落盘。
   * 同 root 进程内串行。
   */
  async init(root: string, options: EurekaProjectInitOptions = {}): Promise<EurekaProjectInitResult> {
    // 干净机首次初始化：目标根 == 默认工程根（如 Documents/EurekaProjects）且尚不存在时先创建。
    // 任意其他不存在目录仍走 validateRoot → unsafe-root（不静默创建）。
    if (
      typeof root === 'string' &&
      root.trim() !== '' &&
      !root.includes('\0') &&
      !root.split(/[\\/]+/).includes('..') &&
      this.pathImpl.isAbsolute(root)
    ) {
      let existsDir = false
      try {
        existsDir = this.fsImpl.statSync(root).isDirectory()
      } catch {
        existsDir = false
      }
      if (!existsDir) {
        try {
          const candidateKey = this.normalizeRootKey(this.pathImpl.resolve(root))
          const defaultKey = this.normalizeRootKey(this.pathImpl.resolve(this.defaultRoot()))
          if (candidateKey === defaultKey) {
            this.fsImpl.mkdirSync(this.pathImpl.resolve(root), { recursive: true })
          }
        } catch {
          /* validateRoot 会给出不安全根结论 */
        }
      }
    }
    const validation = this.validateRoot(root)
    if (!validation.ok) {
      return {
        ok: false,
        root: typeof root === 'string' ? root : '',
        created: [],
        refreshed: [],
        skipped: [],
        failed: [],
        degraded: 'unsafe-root',
        steps: [],
        elapsedMs: 0
      }
    }

    const absRoot = validation.abs
    return this.runExclusive(this.normalizeRootKey(absRoot), () => this.performInit(absRoot, options))
  }

  /**
   * 解析初始化模板骨 `.eureka` 目录（含 rules/skills/agents）。
   * 优先级实现见导出的 `resolveEurekaTemplateEurekaDir`（与治理提示词服务共用）。
   */
  private resolveTemplateEurekaDir(): string {
    return resolveEurekaTemplateEurekaDir({
      path: this.pathImpl,
      exists: (target) => this.exists(target),
      projectRoot: this.resolveProjectRoot(),
      isPackaged: this.isPackaged(),
      resourcesPath: this.resourcesPath(),
      env: process.env
    })
  }

  private performInit(absRoot: string, options: EurekaProjectInitOptions): Promise<EurekaProjectInitResult> {
    const force = options.force === true
    const start = this.now()
    const result: EurekaProjectInitResult = {
      ok: false,
      root: absRoot,
      created: [],
      refreshed: [],
      skipped: [],
      failed: [],
      steps: [],
      elapsedMs: 0
    }

    const emitProgress = (event: EurekaProjectInitProgressEvent): void => {
      try {
        options.onProgress?.(event)
      } catch {
        // 进度回调异常不影响 init 结果
      }
    }

    const eurekaDir = this.pathImpl.join(absRoot, '.eureka')
    this.ensureDir(eurekaDir, result)

    const templateEureka = this.resolveTemplateEurekaDir()

    // fail-closed：模板根缺失时明确失败（不得静默成功掩盖未同步/旧版本残留）
    if (!this.exists(templateEureka)) {
      result.failed.push({ path: templateEureka, reason: 'eureka template root missing' })
    }

    // 三族治理提示词：每次初始化（含原地/force 与否）都必须写为最新默认值
    const alwaysOverwriteFiles = new Set(
      EUREKA_GOVERNANCE_PROMPT_FAMILIES.map((family) =>
        this.pathImpl.resolve(eurekaDir, 'agents', family, 'prompt.md')
      )
    )

    // 按 EUREKA_PAIR_KEYS 固定空间序逐步执行，逐步计时并发出真实进度事件
    for (const key of EUREKA_PAIR_KEYS) {
      const stepStart = this.now()
      const failedBefore = result.failed.length
      const dir = this.pathImpl.join(eurekaDir, key)
      const created = this.ensureDir(dir, result)

      // 1) specs/config/documents 新建时写 .gitkeep
      if (created && GITKEEP_PAIRS.has(key)) {
        const marker = this.pathImpl.join(dir, '.gitkeep')
        try {
          if (!this.fsImpl.existsSync(marker)) {
            this.fsImpl.writeFileSync(marker, '', 'utf8')
            result.created.push(marker)
          }
        } catch (error) {
          result.failed.push({ path: marker, reason: errorReason(error) })
        }
      }

      // 2) 模板 rules/skills/agents：首次只新增不覆盖；force 覆盖刷新模板内文件
      let files: EurekaProjectInitFilesSummary | undefined
      if ((TEMPLATE_PAIRS as readonly string[]).includes(key)) {
        files = { created: 0, refreshed: 0, skipped: 0, failed: 0 }

        // fail-closed：三族默认 prompt 任一缺失 → 明确记录失败（不伪造空内容、不删除目标已有文件）
        if (key === 'agents') {
          for (const family of EUREKA_GOVERNANCE_PROMPT_FAMILIES) {
            const defaultPrompt = this.pathImpl.join(templateEureka, 'agents', family, 'prompt.md')
            if (!this.exists(defaultPrompt)) {
              result.failed.push({
                path: defaultPrompt,
                reason: 'governance prompt template missing'
              })
            }
          }
        }

        const srcDir = this.pathImpl.join(templateEureka, key)
        if (this.exists(srcDir)) {
          this.copyTemplateTree(srcDir, dir, result, force, files, alwaysOverwriteFiles)
        }
      }

      const stepFailures = result.failed.slice(failedBefore)
      const outcome: EurekaProjectInitStepResult['outcome'] =
        stepFailures.length > 0 ? 'failed' : created ? 'created' : 'present'
      const stepEnd = this.now()
      const durationMs = Math.max(0, stepEnd - stepStart)
      const elapsedMs = Math.max(0, stepEnd - start)
      const step: EurekaProjectInitStepResult = {
        step: key,
        outcome,
        durationMs,
        elapsedMs,
        ...(files ? { files } : {}),
        ...(outcome === 'failed' && stepFailures.length > 0 ? { reason: stepFailures[0].reason } : {})
      }
      result.steps.push(step)
      emitProgress({ root: absRoot, kind: 'step', step, elapsedMs })
    }

    const end = this.now()
    result.elapsedMs = Math.max(0, end - start)
    result.ok = result.failed.length === 0
    emitProgress({ root: absRoot, kind: 'done', elapsedMs: result.elapsedMs })
    return Promise.resolve(result)
  }

  private copyTemplateTree(
    srcDir: string,
    destDir: string,
    result: EurekaProjectInitResult,
    force: boolean,
    files?: EurekaProjectInitFilesSummary,
    alwaysOverwriteFiles?: ReadonlySet<string>
  ): void {
    let entries: Dirent[]
    try {
      entries = this.fsImpl.readdirSync(srcDir, { withFileTypes: true }) as Dirent[]
    } catch (error) {
      result.failed.push({ path: srcDir, reason: errorReason(error) })
      if (files) files.failed += 1
      return
    }

    this.ensureDir(destDir, result)

    for (const entry of entries) {
      const src = this.pathImpl.join(srcDir, entry.name)
      const dest = this.pathImpl.join(destDir, entry.name)

      if (FORBIDDEN_TEMPLATE_FILES.has(entry.name)) {
        result.skipped.push(dest)
        if (files) files.skipped += 1
        continue
      }

      if (entry.isDirectory()) {
        // 模板卫生：跳过 Python 缓存目录，不复制 pycache 产物
        if (entry.name === '__pycache__') {
          result.skipped.push(dest)
          if (files) files.skipped += 1
          continue
        }
        this.copyTemplateTree(src, dest, result, force, files, alwaysOverwriteFiles)
        continue
      }
      if (!entry.isFile()) {
        continue
      }

      // 模板卫生：跳过编译产物 *.pyc / *.pyo（不计 failed，计入 skipped）
      if (entry.name.endsWith('.pyc') || entry.name.endsWith('.pyo')) {
        result.skipped.push(dest)
        if (files) files.skipped += 1
        continue
      }

      const destExists = this.exists(dest)
      const mustOverwrite = alwaysOverwriteFiles?.has(this.pathImpl.resolve(dest)) === true
      if (destExists && !force && !mustOverwrite) {
        result.skipped.push(dest)
        if (files) files.skipped += 1
        continue
      }
      try {
        this.ensureDir(this.pathImpl.dirname(dest), result)
        this.fsImpl.copyFileSync(src, dest)
        if (destExists) {
          result.refreshed.push(dest)
          if (files) files.refreshed += 1
        } else {
          result.created.push(dest)
          if (files) files.created += 1
        }
      } catch (error) {
        result.failed.push({ path: dest, reason: errorReason(error) })
        if (files) files.failed += 1
      }
    }
  }

  /** 返回是否为本调用新建 */
  private ensureDir(dir: string, result: EurekaProjectInitResult): boolean {
    if (this.exists(dir)) return false
    try {
      this.fsImpl.mkdirSync(dir, { recursive: true })
      result.created.push(dir)
      return true
    } catch (error) {
      result.failed.push({ path: dir, reason: errorReason(error) })
      return false
    }
  }

  private validateRoot(root: unknown): { ok: true; abs: string } | { ok: false } {
    if (typeof root !== 'string' || root.trim() === '' || root.includes('\0')) {
      return { ok: false }
    }
    if (root.split(/[\\/]+/).includes('..')) {
      return { ok: false }
    }
    if (!this.pathImpl.isAbsolute(root)) {
      return { ok: false }
    }
    try {
      const stat = this.fsImpl.statSync(root)
      if (!stat.isDirectory()) return { ok: false }
    } catch {
      return { ok: false }
    }
    return { ok: true, abs: this.pathImpl.resolve(root) }
  }

  // ---------- 决策记忆 ----------

  getDecision(root: string): EurekaProjectDecision | null {
    const key = this.normalizeRootKey(root)
    const map = this.readDecisions()
    return map[key] ?? null
  }

  setDecision(root: string, value: EurekaProjectDecision): void {
    if (value !== 'agent-only' && value !== 'initialized') {
      throw new Error(`invalid eureka project decision: ${String(value)}`)
    }
    const map = this.readDecisions()
    map[this.normalizeRootKey(root)] = value
    this.writeDecisions(map)
  }

  clearDecision(root: string): void {
    const key = this.normalizeRootKey(root)
    const map = this.readDecisions()
    if (Object.prototype.hasOwnProperty.call(map, key)) {
      delete map[key]
    }
    this.writeDecisions(map)
  }

  /** win32：统一斜杠 + 盘符大写；其余保留（避免大小写折叠带来的歧义） */
  normalizeRootKey(root: string): string {
    let resolved: string
    try {
      resolved = this.pathImpl.resolve(typeof root === 'string' ? root : '')
    } catch {
      resolved = typeof root === 'string' ? root : ''
    }
    if (/^[a-zA-Z]:/.test(resolved) || this.pathImpl.sep === '\\') {
      resolved = resolved.replace(/\\/g, '/')
      resolved = resolved.replace(/^([a-zA-Z]):/, (_match, drive: string) => `${drive.toUpperCase()}:`)
    }
    resolved = resolved.replace(/\/{2,}/g, '/')
    if (resolved.length > 1) resolved = resolved.replace(/\/+$/, '')
    return resolved
  }

  private decisionsPath(): string {
    return this.pathImpl.join(this.resolveUserDataDir(), DECISIONS_FILE)
  }

  private readDecisions(): Record<string, EurekaProjectDecision> {
    try {
      const raw = this.fsImpl.readFileSync(this.decisionsPath(), 'utf8') as string | Buffer
      const text = typeof raw === 'string' ? raw : raw.toString('utf8')
      const parsed = JSON.parse(text) as unknown
      if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) return {}
      const out: Record<string, EurekaProjectDecision> = {}
      for (const [key, value] of Object.entries(parsed as Record<string, unknown>)) {
        if (value === 'agent-only' || value === 'initialized') out[key] = value
      }
      return out
    } catch {
      return {}
    }
  }

  private writeDecisions(map: Record<string, EurekaProjectDecision>): void {
    const file = this.decisionsPath()
    this.fsImpl.mkdirSync(this.pathImpl.dirname(file), { recursive: true })
    const tmp = `${file}.tmp-${process.pid}-${this.now().toString(36)}-${Math.random().toString(36).slice(2, 8)}`
    this.fsImpl.writeFileSync(tmp, JSON.stringify(map, null, 2), 'utf8')
    try {
      this.fsImpl.renameSync(tmp, file)
    } catch (error) {
      try {
        this.fsImpl.unlinkSync(tmp)
      } catch {
        // 清理临时文件失败不掩盖主错误
      }
      throw error
    }
  }

  // ---------- 并发锁 ----------

  private async runExclusive<T>(key: string, task: () => Promise<T>): Promise<T> {
    const previous = this.rootLocks.get(key) ?? Promise.resolve()
    let release!: () => void
    const gate = new Promise<void>((resolve) => {
      release = resolve
    })
    const chained = previous.then(() => gate)
    this.rootLocks.set(key, chained)
    await previous.catch(() => undefined)
    try {
      return await task()
    } finally {
      release()
      if (this.rootLocks.get(key) === chained) this.rootLocks.delete(key)
    }
  }

  private exists(target: string): boolean {
    try {
      return this.fsImpl.existsSync(target)
    } catch {
      return false
    }
  }
}

const emptyPairs = (): Record<EurekaPairKey, boolean> => ({
  rules: false,
  skills: false,
  agents: false,
  specs: false,
  config: false,
  documents: false
})

export const eurekaProjectInitService = new EurekaProjectInitService()

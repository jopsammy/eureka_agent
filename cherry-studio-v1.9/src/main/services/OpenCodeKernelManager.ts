// src/main/services/OpenCodeKernelManager.ts
// Eureka opencode 核进程托管 + provider 配置同步。
//
// 背景：opencode serve（4096）的 provider 只能通过全局 config
// （~/.config/opencode/opencode.json）注入，且核启动时加载、不热更新。
// 因此 Cherry 需要：
//   1. 把启用中的 provider 映射写入全局 config（幂等，合并保留用户配置）
//   2. config 变化时重启 serve 使新 provider 生效
//   3. serve 未运行时自动拉起
//
// 关键约束：本服务是 Cherry 对 opencode 核的"进程管家"——spawn/kill 仅在此处发生；
// EurekaAgentService 保持只走 HTTP API（禁止 spawn）。

import { type ChildProcess, execFileSync, execSync, spawn } from 'node:child_process'
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { loggerService } from '@logger'
import {
  findPortListenerPids,
  getProjectRoot,
  isSelfIteration,
  type KernelResolveDeps,
  resolveDataRoot,
  resolveInstanceKernelPort
} from '@main/apiServer/portSpectrum'
import { getAvailableProviders } from '@main/apiServer/utils'
import type { Provider } from '@types'

import { isMadokaEnabled } from './madokaActivity'
import { eurekaLocalFetch } from './eurekaLocalFetch'

const logger = loggerService.withContext('OpenCodeKernelManager')

// E59（F14d/SB8·L1）：核端口随端口谱（env EUREKA_KERNEL_PORT > offset + base 4096；
// free_scan 避保留段/在占口）——两实例各持本实例核口，消解「B 启动杀 A 的核」。
// D15（f36 W8，2026-10-20）：shared（含 baseline）核口改为 **lease 唯一权威**（guardian 写，
// kind=kernel_lease）；本文件不再 free_scan、不再读 runtime_ports 旧值；lease 缺失/失效时只
// 探测 canonical 4096 一次（身份谓词）。原文保留为历史说明。
// （2026-12-01）原 F14d/SB8·F-1 的 `resolveBridgeCheckpointPort()`（桥口插值供核内
// checkpoint 上报 URL）随 legacy eureka 默认提示词 prompt 一并删除——该 URL 仅由被删 prompt 使用。
//
// U-4b（R8-2b，2026-10-07）：shared 非基线实例（普通多开 offset≠0）核口**共享核**——
// 共享核（port_spectrum.json U-4b 声明落地）；自迭代保持 base+offset 独占；baseline（offset=0）
// 现状不变。共享语义配套守卫：健康即复用（不 spawn 第二核）/ 不 kill 非本实例核 / config
// 变更跳过重启（杀共享核=断他人会话）。权衡与变更档见
// .trae/documents/20261007_模块0_R8多开自迭代体验与资源优化.md。
// R8-2c（2026-10-07 收尾批 F1）：shared 核口不再恒钉 base——优先解析 dev-default 实际核口
// （test_reports/runtime_ports.json 的 ports.kernel，运行时权威；未漂移时即 base），
// 解析与兜底见 portSpectrum.resolveSharedKernelPort。变更档
// .trae/documents/20261007_模块0_R8收尾自迭代seed与核口对齐.md。
// **D15（2026-10-20）取代上述 R8-2c 链**：runtime_ports 只作 lease 投影；寻址只读 lease
// （失效 → canonical 4096 单次探测）。R8-2c 描述保留为历史引文。
// **f36 W3（2026-10-20，D4=A）**：所有非 SI 实例（含 baseline offset=0）**attach-only**——
// `ensureReady` 只读 lease（W8）/健康校验/attach；lease 缺失/失效 → 可行动错误（先启 guard），
// **不兜底 spawn**；config 变更只走 F4 `POST /config/reload`，**不再 kill+spawn**。
// `spawnKernel` / `killExisting` 仅保留给 SI（D12=A：SI 独占核，语义不变）。

/**
 * U-4b / D15：本实例托管的核口解析（可单测纯函数）。
 * shared（含 baseline 与 offset）→ `resolveInstanceKernelPort`：**lease 优先 + canonical 单次探测**；
 * 自迭代（SI）保持 base+offset 独占。**不再读 runtime_ports 旧值 / 不再 free_scan**。
 *
 * @param deps 测试注入面（透传 portSpectrum；默认真实 fs / curl / netstat）。
 */
export function resolveManagedKernelPort(deps?: KernelResolveDeps): number {
  return resolveInstanceKernelPort(deps)
}

// D15（f36 W8）：KERNEL_PORT 不再是模块顶层 const——改为**启动时（首次使用）解析**。
// 不在 import 期解析/抛错：主进程可能先于 guard 就绪（W3 的 attach-only 等待属后续 WP）。
// 解析顺序（唯一规则）= lease（健康校验）→ canonical 4096 单次探测（身份谓词）→ fail-loud；
// 不扫描、不读 runtime_ports。

const KERNEL_HEALTH_TIMEOUT_MS = 2000
const KERNEL_START_TIMEOUT_MS = 15_000
const KERNEL_START_POLL_MS = 250
// F4（D3-B）：共享核运行时配置 reload 超时——避免 config 变更必须重启核（断他人在飞会话）。
const KERNEL_RELOAD_TIMEOUT_MS = 10_000

// opencode serve 二进制发现：环境变量优先 → 运行时/工程根派生 → PATH fallback（不写死盘符）
function resolveDefaultKernelBin(env: NodeJS.ProcessEnv = process.env): string {
  const explicit = (env.EUREKA_KERNEL_BIN ?? '').trim()
  if (explicit) return explicit
  const binName = process.platform === 'win32' ? 'opencode.exe' : 'opencode'
  const runtimeRoot = (env.EUREKA_RUNTIME_ROOT ?? '').trim()
  if (runtimeRoot) return path.join(runtimeRoot, 'opencode', 'bin', binName)
  const projectRoot = (env.EUREKA_PROJECT_ROOT ?? '').trim() || getProjectRoot()
  const archDir =
    process.platform === 'win32'
      ? 'opencode-windows-x64'
      : process.platform === 'darwin'
        ? 'opencode-darwin-arm64'
        : 'opencode-linux-x64'
  return path.join(projectRoot, 'opencode', 'packages', 'opencode', 'dist', archDir, 'bin', binName)
}

// serve workspace 根目录：模型文件系统锚点（public/、sandbox/、.anchors/ 都在此）。
// 不能用 process.cwd()（Cherry 主进程 cwd = cherry-studio-v1.9），否则模型把
// sandbox/public 解析到 cherry-studio-v1.9/sandbox/public（错误位置）。
// packaged 由最早期 packagedBootstrap 注入 EUREKA_PROJECT_ROOT（Documents/EurekaProjects）。
function resolveKernelProjectRoot(env: NodeJS.ProcessEnv = process.env): string {
  const fromEnv = (env.EUREKA_PROJECT_ROOT ?? '').trim()
  if (fromEnv) return fromEnv
  return getProjectRoot()
}

function toPromptFileRef(target: string): string {
  return `{file:${target.replace(/\\/g, '/')}}`
}

/** 治理 subagent 提示词文件引用：由工程根 / 运行时 / 模板推导（不写死 D 盘）。 */
function resolveGovernancePromptRef(family: 'Homura' | 'GN-004' | 'Geass'): string {
  const projectRoot = resolveKernelProjectRoot()
  const runtimeRoot = (process.env.EUREKA_RUNTIME_ROOT ?? '').trim()
  const candidates: string[] = []
  if (family === 'Homura') {
    candidates.push(path.join(projectRoot, 'modules', '模块2_状态投影引擎', 'agent_config', 'Homura', 'Homura_prompt.md'))
    if (runtimeRoot) {
      candidates.push(path.join(runtimeRoot, 'modules', '模块2_状态投影引擎', 'agent_config', 'Homura', 'Homura_prompt.md'))
    }
    candidates.push(path.join(projectRoot, '.eureka', 'agents', 'Homura', 'prompt.md'))
    if (runtimeRoot) candidates.push(path.join(runtimeRoot, 'templates', 'eureka', 'agents', 'Homura', 'prompt.md'))
  } else if (family === 'GN-004') {
    candidates.push(path.join(projectRoot, '.trae', 'documents', 'AC核文件', 'words.md'))
    candidates.push(path.join(projectRoot, '.eureka', 'agents', 'GN-004', 'prompt.md'))
    if (runtimeRoot) candidates.push(path.join(runtimeRoot, 'templates', 'eureka', 'agents', 'GN-004', 'prompt.md'))
  } else {
    candidates.push(path.join(projectRoot, 'modules', '模块3_控制面闸门', 'agent_config', 'Geass', 'Geass_prompt.md'))
    if (runtimeRoot) {
      candidates.push(path.join(runtimeRoot, 'modules', '模块3_控制面闸门', 'agent_config', 'Geass', 'Geass_prompt.md'))
    }
    candidates.push(path.join(projectRoot, '.eureka', 'agents', 'Geass', 'prompt.md'))
    if (runtimeRoot) candidates.push(path.join(runtimeRoot, 'templates', 'eureka', 'agents', 'Geass', 'prompt.md'))
  }
  for (const candidate of candidates) {
    try {
      if (fs.existsSync(candidate)) return toPromptFileRef(candidate)
    } catch {
      /* ignore */
    }
  }
  return toPromptFileRef(candidates[0])
}

export const KERNEL_CONFIG_PATH = resolveDataRoot('kernel_config')

/**
 * 将 Cherry provider 映射为 opencode config 的 provider 片段（key + 配置）。
 * 导出供 EurekaAgentService 复用，避免两处映射逻辑漂移。
 */
export function buildKernelProviderConfig(provider: Provider): { key: string; config: Record<string, unknown> } {
  const key = provider.id
  const npm =
    provider.type === 'anthropic'
      ? '@ai-sdk/anthropic'
      : provider.type === 'openai-response'
        ? '@ai-sdk/openai'
        : '@ai-sdk/openai-compatible'

  const models: Record<string, { name: string }> = {}
  for (const m of provider.models ?? []) {
    if (m?.id) models[m.id] = { name: m.name || m.id }
  }
  if (Object.keys(models).length === 0) {
    // 该 provider 未拉取模型列表时至少允许绑定已选模型
    models['placeholder'] = { name: 'placeholder' }
  }

  return {
    key,
    config: {
      npm,
      name: key,
      options: {
        apiKey: typeof provider.apiKey === 'string' ? provider.apiKey.trim() : provider.apiKey,
        baseURL: typeof provider.apiHost === 'string' ? provider.apiHost.trim() : provider.apiHost
      },
      models
    }
  }
}

/** Cherry provider 是否适合同步到核：启用 + 支持类型 + 有效 apiKey（拒绝被污染的 URL key）。 */
function isSyncableProvider(provider: Provider): boolean {
  if (!provider.enabled) return false
  if (!provider.apiKey || typeof provider.apiKey !== 'string' || provider.apiKey.trim() === '') return false
  if (/^https?:\/\//i.test(provider.apiKey.trim())) return false
  return true
}

const sleep = (ms: number): Promise<void> => new Promise((resolve) => setTimeout(resolve, ms))

// F21 R9 si_cfg（2026-10-07，变更档 20261007_模块0_SI配置生成源修复.md）：
// 全新实例（自迭代/全新 userData）的核配置由 `{}` 生成，暴露两类生成源缺陷——
// ① 三族 fallback 的 webfetch/websearch 曾以对象形 `{"*":"allow"}` 落盘
//    （2026-10-06 O-CP2-2 引入）；核 schema 此二键仅接受 Action 字符串
//    （opencode/packages/core/src/v1/config/permission.ts:29-30），核校验直接拒绝
//    启动（`Configuration is invalid ... agent.Homura.permission.webfetch`，
//    实弹证据 test_reports/f21/r9/si_cfg/）⇒ fallback 字面量改为字符串 + 存量
//    对象形幂等自愈（normalizeGovernanceToolPermission）；
// ② 顶层 `model` 从不写出 ⇒ unbound session（eureka 行 model='' 的 F3 设计路径）
//    失去核内默认模型（config/plugin/provider.ts:45-48 → catalog.model.default；
//    session/runner/model.ts:188-203）⇒ syncAllProviders 缺省核模型注入（缺时才写）。
const GOVERNANCE_AGENT_NAMES = ['Homura', 'GN-004', 'Geass'] as const
const PERMISSION_ACTIONS = ['ask', 'allow', 'deny'] as const

/** 对象形 `{"*": action}` → action 字符串（幂等）。其余形状不擅动——核如实拒绝，不静默吞。 */
export function normalizeGovernanceToolPermission(permission: unknown): void {
  if (!permission || typeof permission !== 'object' || Array.isArray(permission)) return
  const record = permission as Record<string, unknown>
  for (const tool of ['webfetch', 'websearch'] as const) {
    const rule = record[tool]
    if (!rule || typeof rule !== 'object' || Array.isArray(rule)) continue
    const star = (rule as Record<string, unknown>)['*']
    if (typeof star === 'string' && (PERMISSION_ACTIONS as readonly string[]).includes(star)) {
      record[tool] = star
    }
  }
}

/** `providerKey/modelId` 引用是否可在本配置 provider 段落解析（model 条目必须在列）。 */
export function isResolvableKernelModelRef(config: Record<string, unknown>, ref: unknown): ref is string {
  if (typeof ref !== 'string' || ref.trim() === '') return false
  const slash = ref.indexOf('/')
  if (slash <= 0 || slash === ref.length - 1) return false
  const providerKey = ref.slice(0, slash)
  const modelId = ref.slice(slash + 1)
  const provider = (config.provider as Record<string, { models?: Record<string, unknown> }> | undefined)?.[providerKey]
  const models = provider?.models
  return Boolean(models && typeof models === 'object' && Object.prototype.hasOwnProperty.call(models, modelId))
}

/** 全局 canonical 核配置（~/.config/opencode/opencode.json）的顶层 model（缺失/损坏 → null）。 */
function readCanonicalGlobalKernelModel(): string | null {
  const file = path.join(os.homedir(), '.config', 'opencode', 'opencode.json')
  try {
    if (!fs.existsSync(file)) return null
    const parsed = JSON.parse(fs.readFileSync(file, 'utf8')) as { model?: unknown }
    return typeof parsed?.model === 'string' && parsed.model.trim() !== '' ? parsed.model : null
  } catch {
    return null
  }
}

// ---- F701 / R13.5 P3（2026-11-13）：显式 kernel backend 门（opencode | prokaryon） ----
// 缺陷锚：dev-51（bridge backend=prokaryon → 23336）下，EurekaAgentService 仍经 ensureReady
// 走 opencode 共享核 attach —— dev 日志
// `[OpenCodeKernelManager] shared kernel healthy — attached (attach-only; no spawn/kill) { port: 4096 }`
// （test_reports/f34/r11/harness/dev51_r11_stdout.log:1070210）。prokaryon 模式下 lease / canonical
// 4096 不在路径上，任何 spawn / attach / health 探测都是对旧核的越界触碰。
//
// 口径与 U0 `u0_kernel_adapter.kernel_backend()` 一致：`EUREKA_KERNEL_BACKEND` **trim + 小写**
// 后等于 `prokaryon` 才生效；缺省 / `opencode` / 未知值 → 既有 opencode 行为逐字不变。
export type KernelBackend = 'opencode' | 'prokaryon'

/** 当前 kernel backend（缺省/未知 = opencode；不抛——门控判定本身不得成为新失败源）。 */
export function resolveKernelBackend(): KernelBackend {
  return (process.env.EUREKA_KERNEL_BACKEND ?? '').trim().toLowerCase() === 'prokaryon' ? 'prokaryon' : 'opencode'
}

/** prokaryon 唯一端点源（`EUREKA_KERNEL_BASE_URL` trim + 去尾斜杠；缺省 = 空串 → fail-closed）。 */
export function resolveProkaryonKernelBaseUrl(): string {
  return (process.env.EUREKA_KERNEL_BASE_URL ?? '').trim().replace(/\/+$/, '')
}

/**
 * ensureReady 返回面（add-only）：opencode 路径只含 `restarted` / `providers`（形状逐字不变）；
 * prokaryon 路径额外带显式后端标记——**不得伪装成 opencode 已就绪**。
 */
export interface KernelReadyResult {
  restarted: boolean
  providers: number
  /** prokaryon 句柄标记（opencode 路径不设该字段）。 */
  backend?: 'prokaryon'
  /** prokaryon 显式 base URL（同一 `EUREKA_KERNEL_BASE_URL`）。 */
  baseUrl?: string
  /** prokaryon 后端门下 skip（未 spawn / 未 attach / 未探测 4096）。 */
  skipped?: boolean
}

/** 测试注入面（默认真身；惯例同 EurekaInstanceLauncherDeps）。 */
export interface OpenCodeKernelManagerDeps {
  /** canonical 全局配置 model 读取（对齐来源；单测注入，防读真实 HOME）。 */
  readCanonicalModel?: () => string | null
  /** D15 核口解析注入（单测/诊断；缺省 = portSpectrum.resolveInstanceKernelPort）。 */
  resolveKernelPort?: () => number
}

export class OpenCodeKernelManager {
  constructor(private readonly deps: OpenCodeKernelManagerDeps = {}) {}

  /** D15：首次使用时解析并缓存（“启动时解析”；失败 → fail-loud，不猜口）。 */
  private kernelPortCache: number | null = null

  private kernelPort(): number {
    if (this.kernelPortCache !== null) return this.kernelPortCache
    const resolve = this.deps.resolveKernelPort ?? resolveManagedKernelPort
    try {
      const port = resolve()
      this.kernelPortCache = port
      return port
    } catch (error) {
      throw new Error(
        '核地址不可解析（D15：lease 健康校验 + canonical 4096 单次探测均失败）。' +
          '请先启动 kernel guardian（STARTUP.md §二），不得扫描端口或读取 runtime_ports 旧值。' +
          `原因：${error instanceof Error ? error.message : String(error)}`
      )
    }
  }

  private kernelBaseUrl(): string {
    return `http://127.0.0.1:${this.kernelPort()}`
  }

  /** 诊断用口（解析失败返回 null，不抛——避免把「无 lease」错误从日志路径泄漏出去）。 */
  private tryKernelPort(): number | null {
    try {
      return this.kernelPort()
    } catch {
      return null
    }
  }

  private spawnedProc: ChildProcess | null = null
  // E59 护栏（A4）：本实例曾托管的核 pid 历史——扫杀时跳过，防谱口碰撞误杀。
  private spawnedPids = new Set<number>()
  // T-10 修复（2026-08-27）：ensureReady 单飞化——并发调用共享同一在飞 promise，
  // 完成后清除（串行调用不受影响，仍各自独立执行完整周期）。
  // 此前并发 invoke 可双路同时进入 restart()，双方各自 killExisting()
  // （按端口杀不分敌我）+ spawnKernel()，核被反复互杀。
  private inFlightReady: Promise<KernelReadyResult> | null = null
  /** DK-1（2026-09-26）：核就绪事件订阅者——ensureReady 成功后逐个通知。 */
  private readonly readyListeners = new Set<() => void>()

  /**
   * DK-1：订阅核就绪事件（ensureReady 成功 = 核可达的唯一权威判定点）。
   * 返回注销函数。监听者异常隔离（逐个 try——一个监听者失败不影响其余）。
   */
  onReady(listener: () => void): () => void {
    this.readyListeners.add(listener)
    return () => {
      this.readyListeners.delete(listener)
    }
  }

  private notifyReady(): void {
    for (const listener of [...this.readyListeners]) {
      try {
        listener()
      } catch (error) {
        logger.warn('Kernel ready listener failed', {
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
  }

  /**
   * 一键就绪：全量同步 provider → config 变化则重启 serve → 否则确保 serve 在跑。
   * F701 P3：backend=prokaryon → 显式门控短路（不 spawn / 不 attach / 不探测 4096）。
   */
  async ensureReady(): Promise<KernelReadyResult> {
    if (this.inFlightReady) return this.inFlightReady
    this.inFlightReady = this.ensureReadyInternal()
      .then((result) => {
        // DK-1：成功才通知（失败/异常不触发——核未就绪不得驱动回填再武装）
        this.notifyReady()
        return result
      })
      .finally(() => {
        this.inFlightReady = null
      })
    return this.inFlightReady
  }

  private async ensureReadyInternal(): Promise<KernelReadyResult> {
    // F701 P3：prokaryon 后端门——保证「旧核不在路径」：不 syncAllProviders（旧核全局 config）、
    // 不 applyMadokaProductionConfig、不 reload、不 spawn、不 attach、不探测 4096。
    // 放在 single-flight 内部（而非入口）：ready 监听者（DK-1 回填再武装）在 prokaryon 下仍收到
    // 一次就绪通知——prokaryon 即核，回填源（KERNEL_MIRROR_BASE_URL）同源 EUREKA_KERNEL_BASE_URL。
    if (resolveKernelBackend() === 'prokaryon') return this.skipForProkaryonBackend('ensureReady')
    const changed = await this.syncAllProviders()
    if (changed) {
      if (isSelfIteration()) {
        // SI 仍独占核：config 变更走既有 kill+spawn（D12=A：SI 不接共享 guard）。
        logger.info('Kernel config changed, restarting self-iteration serve', { providers: changed })
        await this.restart()
        return { restarted: true, providers: changed }
      }
      // F4（D3-B）/ f36 W3：非 SI（含 baseline）一律 attach-only——config 变更只通知核
      // 运行时 reload，**不得 kill+spawn**（共享核归属独立 guard，杀核 = 断他人会话）。
      this.applyMadokaProductionConfig()
      const reloaded = await this.reloadKernelConfig()
      if (!reloaded) {
        logger.warn('Kernel config reload failed — attach-only: shared kernel NOT killed; retry next ensureReady', {
          providers: changed
        })
      } else {
        logger.info('Kernel config reloaded at runtime (attach-only, no restart)', { providers: changed })
      }
      await this.ensureRunning()
      return { restarted: false, providers: changed }
    }
    await this.ensureRunning()
    return { restarted: false, providers: 0 }
  }

  /**
   * F701 P3：prokaryon 后端门——显式短路，返回 prokaryon 句柄/状态（不伪装 opencode 已就绪）。
   * - **不 spawn、不 attach、不探测 4096**（也不碰旧核全局 config / lease）；
   * - `EUREKA_KERNEL_BASE_URL` 缺失/空 → **fail-closed 抛错**，绝不回落 canonical 4096；
   * - 记一条 info 日志（含 backend / baseUrl / skipped=true）。
   */
  private skipForProkaryonBackend(stage: string): KernelReadyResult {
    const baseUrl = resolveProkaryonKernelBaseUrl()
    if (!baseUrl) {
      logger.error('kernel backend=prokaryon 缺少显式 EUREKA_KERNEL_BASE_URL（fail-closed：不回落 4096）', {
        backend: 'prokaryon',
        baseUrl,
        skipped: true,
        stage
      })
      throw new Error(
        'kernel backend=prokaryon 需要显式 EUREKA_KERNEL_BASE_URL（fail-closed：不得回落旧核 4096）。' +
          '请由启动器注入 prokaryon base（如 http://127.0.0.1:<port>）。'
      )
    }
    logger.info('kernel backend=prokaryon — skip opencode kernel spawn/attach/health probe (旧核 4096 不在路径)', {
      backend: 'prokaryon',
      baseUrl,
      skipped: true,
      stage
    })
    return { restarted: false, providers: 0, backend: 'prokaryon', baseUrl, skipped: true }
  }

  /** 同步所有可同步的 Cherry provider 到 opencode 全局 config。返回写入的 provider 数（0 = 无变化）。 */
  async syncAllProviders(): Promise<number> {
    let providers: Provider[]
    try {
      providers = await getAvailableProviders()
    } catch (error) {
      logger.error('Failed to read providers for kernel sync', {
        error: error instanceof Error ? error.message : String(error)
      })
      throw new Error(
        `Failed to read providers for kernel sync: ${error instanceof Error ? error.message : String(error)}`
      )
    }

    const syncable = providers.filter(isSyncableProvider)
    if (syncable.length === 0) {
      logger.warn('No syncable providers for opencode kernel', { total: providers.length })
    }

    const config = this.readConfig()
    const before = JSON.stringify(config)
    for (const provider of syncable) {
      const { key, config: providerConfig } = buildKernelProviderConfig(provider)
      config.provider = { ...(config.provider ?? {}), [key]: providerConfig }
    }
    // 注入 Eureka 专属核 agent：保留 description/mode/permission 注册。
    // 若完全不定义，会话 agent 参数（Cherry agent id）在核内不存在时会 fallback
    // 到默认 build（编码 agent）。
    // 2026-12-01：eureka 默认人设 prompt（含 EUREKA-4096 / 治理上交协议 / checkpoint 引导）已删除，
    // 不再向 opencode.json agent.eureka.prompt 写入任何内容。
    // 保留 Madoka 启动前收敛注入的 agent permission（编译产物，唯一真相在声明层）：
    // 此前整体替换会把 permission 剥掉，before/after 恒不等 → 每次 ensureReady 误判
    // "config changed" 重启核，杀死在飞的 Homura/Geass 子会话（2026-08-20 定位：
    // Case 6 Homura 在 19:52:15 被此类重启掐断生成流）。
    const existingAgents: Record<string, any> = config.agent ?? {}
    const homuraPromptRef = resolveGovernancePromptRef('Homura')
    const gn004PromptRef = resolveGovernancePromptRef('GN-004')
    const geassPromptRef = resolveGovernancePromptRef('Geass')
    // 三族标准名统一（2026-08-27）：显式删除旧小写键，禁止新旧并存（红线 3）——
    // ...existingAgents 展开会保留旧键，改名后旧键 spawn 会静默命中陈旧配置。
    delete existingAgents.homura
    delete existingAgents.gn004
    delete existingAgents.geass
    config.agent = {
      ...existingAgents,
      eureka: {
        description: 'Eureka Agent (Eukaryon-governed)',
        mode: 'all',
        // 2026-12-01（清理 legacy eureka 默认提示词）：原 `prompt` 大段（含 EUREKA-4096 身份码 /
        // 治理上交协议 / checkpoint webfetch 引导）已删除。prokaryon 活路径不读此处；legacy 路径
        // 也不再注入该默认人设。变更档：20261201_模块0_清理legacy-eureka默认提示词.md。
        // permission 由 Madoka 的声明 DSL 编译并在启动前收敛。此处绝不回写受保护
        // 路径 ask，避免覆盖核前 deny；保留已有 permission 的普通 ask 能力。
        ...(existingAgents.eureka?.permission ? { permission: existingAgents.eureka.permission } : {})
      },
      // 状态管理者 Homura：唯一被授权写入 .anchors/** 的治理 subagent。
      // ⚠️ 架构修复（2026-08-11）：此前 agent.Homura 仅依赖人手写 opencode.json，
      // Cherry 不写 → 配置重置/换环境后 spawn Homura 拉空。此处随 ensureReady 稳定
      // 注册（prompt/permission/mode），eureka 的"调 Homura"引导才有落点。
      Homura: {
        description: '状态管理者代理（Homura）——唯一授权写入 .anchors/ 锚点状态的治理 subagent',
        mode: 'subagent',
        // 2026-10-16（f23 E3 落点修正批）：内联提示词 → 文件引用（与 GN-004 同构——
        // 提示词正本落 modules/agent_config/Homura/Homura_prompt.md〔E3 融汇版：H1~H3 +
        // 锚点草稿冻结职责〕；eureka 形态留痕 .eureka/agents/Homura/prompt.md（以 modules 正本为准，留痕副本）。
        prompt: homuraPromptRef,
        permission: existingAgents.Homura?.permission ?? {
          edit: { '**': 'ask', '.anchors/**': 'allow' },
          read: { '**': 'allow' },
          glob: { '**': 'allow' },
          grep: { '**': 'allow' },
          list: { '**': 'allow' },
          // O-CP2-2 处置（2026-10-06，F20 E3 全平齐矩阵对齐——GN-004 CP-F20-2 观察项）：
          // fallback 四能力键不再削减（旧 bash/task/webfetch/websearch 全 deny = fresh-machine
          // 静默回退口）；bash 取「* allow + 红线基键 deny 前置」属主例外形（Homura 属主域
          // .anchors；变体键/完整键序由 Madoka 编译收敛补齐——fallback 仅窗口期兜底）。
          bash: { '*': 'allow', 'public/**': 'deny', 'sandbox/public/**': 'deny' },
          task: { '*': 'allow' },
          // F21 R9 si_cfg：核 schema 此二键仅接受 Action 字符串（见头注）——对象形被拒。
          webfetch: 'allow',
          websearch: 'allow'
        }
      },
      // 独立验证子代理：使用既有本义提示词文件，权限限制为只读、sandbox 验证与测试。
      // 与 Homura/Geass 同构：ensureReady 每次同步写入，避免配置重置后丢失。
      'GN-004': {
        description: 'GN-004 独立验证子代理（本义提示词经文件引用载入，本体不在调度面重写）',
        mode: 'subagent',
        prompt: gn004PromptRef,
        permission: existingAgents['GN-004']?.permission ?? {
          read: { '**': 'allow' },
          glob: { '**': 'allow' },
          grep: { '**': 'allow' },
          list: { '**': 'allow' },
          // 2026-08-25（④b 实锤修正）：opencode Permission.evaluate 为 findLast
          // 「末条命中者胜」——catch-all ** deny 必须在前，sandbox 例外 allow 在后
          // 才能压住兜底（此前 allow 在前被 ** deny 运行期反噬，sandbox 写全拒）
          write: { '**': 'deny', 'sandbox/**': 'allow' },
          edit: { '**': 'deny', 'sandbox/**': 'allow' },
          delete: 'deny',
          // O-CP2-2 处置（2026-10-06，同 Homura 注）：四能力键矩阵对齐；
          // GN-004 无 run 属主域——三红线基键 deny 全取，* allow 收尾（findLast 语义）。
          bash: { '*': 'allow', 'public/**': 'deny', '.anchors/**': 'deny', 'sandbox/public/**': 'deny' },
          task: { '*': 'allow' },
          // F21 R9 si_cfg：核 schema 此二键仅接受 Action 字符串（见头注）——对象形被拒。
          webfetch: 'allow',
          websearch: 'allow'
        }
      },
      // 契约管理者 Geass：唯一被授权写入 public/** 契约的治理 subagent。
      // 对齐 Homura 架构修复（2026-08-11）：此前 Geass 仅依赖 Python 侧
      // agent_config + 运行时 _geass_write_prompt 兜底，核内无 agent.Geass 定义
      // → spawn {"id": "Geass"} fallback 到默认编码 agent（无治理 prompt/permission）。
      // 此处随 ensureReady 稳定注册（prompt/permission/mode），prompt 对齐
      // geass_prompt.md 治理语义（EC-7 前置/软回滚可追溯/契约版本化/遵从校验），
      // permission 对齐声明层（Geass write public/** allow；.anchors/modules/** deny）。
      Geass: {
        description: '契约管理者代理（Geass）——唯一授权写入 public/ 契约的治理 subagent',
        mode: 'subagent',
        // 2026-10-16（f23 E3 落点修正批）：内联提示词 → 文件引用（与 GN-004 同构——
        // 提示词正本落 modules/agent_config/Geass/Geass_prompt.md〔E3 融汇版：G1~G4 +
        // 点名加载句 + 影响登记口径 + 编排移交声明〕；eureka 形态留痕 .eureka/agents/Geass/prompt.md（以 modules 正本为准，留痕副本）。
        prompt: geassPromptRef,
        permission: existingAgents.Geass?.permission ?? {
          // 同 ④b 修正：catch-all ** deny 前置，public 例外 allow 在后（末条命中者胜）
          write: { '**': 'deny', 'public/**': 'allow', 'sandbox/public/**': 'allow' },
          edit: { '**': 'deny', 'public/**': 'allow', 'sandbox/public/**': 'allow' },
          delete: 'deny',
          read: { '**': 'allow' },
          glob: { '**': 'allow' },
          grep: { '**': 'allow' },
          list: { '**': 'allow' },
          // O-CP2-2 处置（2026-10-06，同 Homura 注）：四能力键矩阵对齐；
          // Geass 属主域 public/sandbox-public（run 校验脚本）——仅 .anchors 红线。
          bash: { '*': 'allow', '.anchors/**': 'deny' },
          task: { '*': 'allow' },
          // F21 R9 si_cfg：核 schema 此二键仅接受 Action 字符串（见头注）——对象形被拒。
          webfetch: 'allow',
          websearch: 'allow'
        }
      }
    }

    // F21 R9 si_cfg：存量非法键自愈（幂等；旧实例下次 ensureReady 即收敛，无需人工清理）。
    const agentSection = config.agent as Record<string, { permission?: unknown }> | undefined
    for (const name of GOVERNANCE_AGENT_NAMES) {
      normalizeGovernanceToolPermission(agentSection?.[name]?.permission)
    }

    // F21 R9 si_cfg：缺省核模型注入——仅缺失/空才写；有值时从不覆盖（会话绑定优先语义不变）。
    if (!(typeof config.model === 'string' && config.model.trim() !== '')) {
      const canonical = (this.deps.readCanonicalModel ?? readCanonicalGlobalKernelModel)()
      const providerKey = syncable[0] ? syncable[0].id : null
      const providerModels = providerKey
        ? (config.provider as Record<string, { models?: Record<string, unknown> }> | undefined)?.[providerKey]?.models
        : undefined
      const fallbackRef =
        providerKey && providerModels && typeof providerModels === 'object'
          ? Object.keys(providerModels)
              .map((id) => `${providerKey}/${id}`)
              .find((ref) => isResolvableKernelModelRef(config, ref)) ?? null
          : null
      const chosen = isResolvableKernelModelRef(config, canonical) ? canonical : fallbackRef
      if (chosen) {
        config.model = chosen
        logger.info('Kernel default model ensured (missing in generated config)', {
          model: chosen,
          source: chosen === canonical ? 'canonical-global' : 'first-syncable-provider'
        })
      } else {
        logger.warn('Kernel config has no default model and no resolvable candidate', { canonical })
      }
    }

    // f26 W4-M1c（C5）：自迭代实例在 madoka 关闭时把 eureka 特有面从核配置投影剥离
    // （agent.eureka + 三族）。共享 / baseline 实例不改（全局配置，跨实例安全，见
    // applyMadokaProductionConfig 头注与 §4.15）；共享实例的 eureka 面不可达由路由层门控保证。
    if (isSelfIteration() && !isMadokaEnabled()) {
      const projectedAgent = config.agent as Record<string, unknown> | undefined
      if (projectedAgent && typeof projectedAgent === 'object') {
        for (const name of ['eureka', ...GOVERNANCE_AGENT_NAMES]) delete projectedAgent[name]
        if (Object.keys(projectedAgent).length === 0) delete config.agent
      }
    }

    const after = JSON.stringify(config)
    if (before === after) return 0

    this.writeConfig(config)
    return syncable.length
  }

  /**
   * f36 W3（D4=A / D8=A）：**非 SI 实例（含 baseline offset=0）一律 attach-only**。
   * - SI：保持既有语义（独占核，未健康则 spawn）；
   * - 非 SI：只读 lease（W8）→ 健康校验 → attach；**绝不 spawn/kill**共享核。
   *   未健康 → 有界等待 guard（KERNEL_START_TIMEOUT_MS）→ 仍失败则 fail-loud（附启动 guard 指引）。
   */
  async ensureRunning(): Promise<void> {
    // F701 P3：prokaryon 后端门（防御性——即使被直接调用也不得 spawn/attach/探测 4096）。
    if (resolveKernelBackend() === 'prokaryon') {
      this.skipForProkaryonBackend('ensureRunning')
      return
    }
    this.applyMadokaProductionConfig()
    if (isSelfIteration()) {
      if (await this.isHealthy()) return
      logger.info('self-iteration: opencode serve not running, starting it')
      await this.spawnKernel()
      return
    }
    await this.ensureAttachedSharedKernel()
  }

  /**
   * f36 W3：共享核 attach-only 守卫。
   * - 健康 → attach（不 spawn、不 kill）；
   * - 未健康 → 有界等待 kernel guardian 拉起/重起（每 poll 清除口缓存以重读 lease）；
   * - 窗口耗尽 → 可行动错误（提示先启 guard），**不兜底 spawn**。
   */
  private async ensureAttachedSharedKernel(): Promise<void> {
    const deadline = Date.now() + KERNEL_START_TIMEOUT_MS
    let lastError: Error | null = null
    let announced = false
    // eslint-disable-next-line no-constant-condition
    while (true) {
      try {
        if (await this.isHealthy()) {
          logger.info('shared kernel healthy — attached (attach-only; no spawn/kill)', {
            port: this.kernelPort()
          })
          return
        }
      } catch (error) {
        lastError = error instanceof Error ? error : new Error(String(error))
      }
      if (Date.now() >= deadline) break
      if (!announced) {
        announced = true
        logger.warn('shared kernel not ready — waiting for kernel guardian (attach-only; no spawn/kill)', {
          timeoutMs: KERNEL_START_TIMEOUT_MS,
          lease: 'modules/模块0_核适配层/data/logs/kernel_instance.json'
        })
      }
      // guard 重启/回退后 lease.actualPort 可能变化：清缓存，下一轮重读 lease。
      this.kernelPortCache = null
      await sleep(KERNEL_START_POLL_MS)
    }
    const detail = lastError ? `；最近解析错误：${lastError.message}` : ''
    const port = this.tryKernelPort()
    const portHint = port !== null ? `（当前解析口 ${port}）` : '（lease 不可解析）'
    throw new Error(
      `共享核不可用${portHint}（attach-only：本实例不 spawn / 不 kill 核）。` +
        '请先启动 kernel guardian（`python -m 模块0_核适配层.u0_kernel_standalone`，见 STARTUP.md §二），' +
        '并确认 lease（kernel_instance.json）state=ready、pid 存活且 /api/health 200。' +
        `lease 缺失/失效时仅允许 canonical 4096 单次探测（附身份谓词），不得扫描/猜口${detail}`
    )
  }

  /** f36 W3：非 SI 即 attach-only（baseline 与 offset 同语义）。 */
  private isAttachOnlyInstance(): boolean {
    return !isSelfIteration()
  }

  /** 核口是否被他进程监听（netstat 实时快照；排除本进程）。 */
  private isKernelPortOccupied(): boolean {
    return findPortListenerPids(this.kernelPort()).some((pid) => pid !== process.pid)
  }

  /**
   * f36 W3：非 SI 的 restart 语义 = **reload，不重启进程**（共享核归属 guard）。
   * SI 保持既有 kill+spawn（独占核）。
   */
  async restart(): Promise<void> {
    // F701 P3：prokaryon 后端门（防御性——prokaryon 不接旧核 reload / kill+spawn）。
    if (resolveKernelBackend() === 'prokaryon') {
      this.skipForProkaryonBackend('restart')
      return
    }
    this.applyMadokaProductionConfig()
    if (isSelfIteration()) {
      this.killExisting()
      await this.spawnKernel()
      return
    }
    // F4（D3-B）+ f36 W3：通知核运行时 reload config；失败仅 WARN，不杀共享核，下一次可重试。
    if (await this.reloadKernelConfig()) return
    logger.warn('shared kernel reload failed — attach-only: not killing shared kernel (retry next ensureReady)', {
      port: this.tryKernelPort()
    })
    await this.ensureRunning()
  }

  /**
   * F4（D3-B）：通知运行中的核运行时重读 config（provider/model/agent 等）。
   * 核侧 `POST /config/reload` 走轻量 InstanceState 失效，不处置实例、不中断在飞会话。
   */
  private async reloadKernelConfig(): Promise<boolean> {
    try {
      const res = await eurekaLocalFetch(`${this.kernelBaseUrl()}/config/reload`, {
        method: 'POST',
        signal: AbortSignal.timeout(KERNEL_RELOAD_TIMEOUT_MS)
      })
      if (res.ok) {
        logger.info('Kernel config reloaded at runtime', { port: this.kernelPort() })
        return true
      }
      logger.warn('Kernel config reload returned non-ok', { port: this.tryKernelPort(), status: res.status })
      return false
    } catch (error) {
      logger.warn('Kernel config reload request failed', {
        port: this.tryKernelPort(),
        error: error instanceof Error ? error.message : String(error)
      })
      return false
    }
  }

  /** 健康检查：GET /api/health。 */
  private async isHealthy(): Promise<boolean> {
    try {
      const res = await eurekaLocalFetch(`${this.kernelBaseUrl()}/api/health`, {
        signal: AbortSignal.timeout(KERNEL_HEALTH_TIMEOUT_MS)
      })
      return res.ok
    } catch {
      return false
    }
  }

  /** kill 当前占用**本实例核端口**的进程（含外部手动启动的 serve）。端口随谱走（E59）。 */
  private killExisting(): void {
    if (this.spawnedProc) {
      const pid = this.spawnedProc.pid
      try {
        if (pid) {
          // Windows：整树终止（serve 可能带子进程），确保端口及时释放
          execSync(`taskkill /F /T /PID ${pid}`, { stdio: 'ignore', windowsHide: true })
        } else {
          this.spawnedProc.kill()
        }
      } catch (error) {
        logger.warn('Failed to kill managed kernel process', {
          error: error instanceof Error ? error.message : String(error)
        })
      }
      this.spawnedProc = null
    }

    // E59 护栏（A4）：扫杀口随谱走 ⇒ 跨实例误杀消失；再跳过「本实例曾托管的核 pid」，
    // 防未来谱口碰撞时误杀/重复杀（记 WARN，不静默）。
    for (const pid of findPortListenerPids(this.kernelPort())) {
      if (pid === process.pid) continue
      // f36 W3：非 SI 一律 attach-only——不得 kill 共享核（归属独立 guard；杀 = 断他人会话）。
      // 本实例历史上 spawn 过的核（spawnedPids）仍允许清理（防未来谱口碰撞残留）。
      if (this.isAttachOnlyInstance() && !this.spawnedPids.has(pid)) {
        logger.warn('attach-only 实例跳过非本实例核（共享核归属 guard，不杀）', { pid, port: this.kernelPort() })
        continue
      }
      if (this.spawnedPids.has(pid)) {
        logger.warn('Skipped own managed kernel pid on kernel port', { pid, port: this.kernelPort() })
        continue
      }
      try {
        execSync(`taskkill /F /PID ${pid}`, { stdio: 'ignore', windowsHide: true })
        logger.info('Killed process occupying kernel port', { pid, port: this.kernelPort() })
      } catch (error) {
        logger.warn('Failed to kill process on kernel port', {
          pid,
          error: error instanceof Error ? error.message : String(error)
        })
      }
    }
  }

  /** 拉起 serve 进程并等待健康。 */
  private async spawnKernel(): Promise<void> {
    // f36 W3：非 SI 一律 attach-only——即使误入本路径也拒绝起第二核（口被占即 fail-loud）。
    if (this.isAttachOnlyInstance() && this.isKernelPortOccupied()) {
      throw new Error(`共享核口 ${this.kernelPort()} 已被占用——attach-only 实例拒绝起第二核（fail-loud）`)
    }
    // F21 R9-2β F8（2026-10-07）：核 plugin 依赖预置（自迭代谱系根因修复，见
    // preseedKernelPluginDeps 头注）。失败 fail-loud——不得静默 UnknownError。
    this.preseedKernelPluginDeps()
    const bin = this.resolveKernelBin()
    logger.info('Spawning opencode serve', { bin, port: this.kernelPort() })

    // 直连策略 env：剥离系统代理变量，强制 opencode 直连 LLM provider。
    // 若不剥离，Cherry 主进程注入的 HTTP_PROXY/HTTPS_PROXY/ALL_PROXY 会被
    // opencode（bun fetch 读 env 代理）继承，核经 Clash 等系统代理访问 LLM；
    // 代理持久连接失效时全量 503（KernelStepError）——核可用性被代理状态劫持。
    // 剥离后核网络路径与用户系统代理解耦：开/关 Clash 行为一致（2026-08-11 修复）。
    const kernelEnv = { ...process.env }
    for (const key of ['HTTP_PROXY', 'HTTPS_PROXY', 'ALL_PROXY', 'http_proxy', 'https_proxy', 'all_proxy']) {
      delete kernelEnv[key]
    }
    kernelEnv.NO_PROXY = '*'

    // f13 T7.5 / D9 裁决（2026-09-24 人类：「必须现阶段就把并行给搞通」）：开启子代理
    // 真并行（background）实验旗标——核侧 task 工具凭此放行 `background:true`
    // （opencode `src/tool/task.ts:97-101` 硬拒绝 + `src/effect/runtime-flags.ts:43` 解析）。
    // 属运行配置面（cherry 允许区，不改 opencode/**）；回滚=删本行 + 重启 dev。
    // 变更档：.trae/documents/20260925_模块0_真并行子代理旗标落地.md
    kernelEnv.OPENCODE_EXPERIMENTAL_BACKGROUND_SUBAGENTS = 'true'

    const proc = spawn(bin, ['serve', '--port', String(this.kernelPort())], {
      cwd: resolveKernelProjectRoot(),
      env: kernelEnv,
      windowsHide: true
    })
    this.spawnedProc = proc
    if (proc.pid) this.spawnedPids.add(proc.pid)
    proc.stdout?.on('data', (data: Buffer) => logger.debug(`[kernel] ${data.toString().trimEnd()}`))
    proc.stderr?.on('data', (data: Buffer) => logger.debug(`[kernel:err] ${data.toString().trimEnd()}`))
    proc.on('exit', (code) => {
      logger.warn('opencode serve exited', { code })
      if (this.spawnedProc === proc) this.spawnedProc = null
    })
    proc.on('error', (error) => {
      logger.error('opencode serve spawn failed', { error: error.message })
      if (this.spawnedProc === proc) this.spawnedProc = null
    })

    const deadline = Date.now() + KERNEL_START_TIMEOUT_MS
    while (Date.now() < deadline) {
      if (await this.isHealthy()) {
        logger.info('opencode serve healthy', { bin, port: this.kernelPort() })
        return
      }
      await sleep(KERNEL_START_POLL_MS)
    }
    throw new Error(`opencode serve failed to become healthy on port ${this.kernelPort()}`)
  }

  private applyMadokaProductionConfig(): void {
    // f26 W4-M1c（C5）：自迭代实例（per-instance 核配置，不共享）在 madoka 关闭时不注入
    // eureka 权限编译产物（纯 chatbox）。共享 / baseline 实例的核配置是全局
    // `~/.config/opencode/opencode.json`——按单实例 madoka 剥离会打掉其他仍在 eureka 的实例
    // （§4.15 共享核红线），故共享实例的「关」门控点在会话 / 路由层，不在此。
    if (isSelfIteration() && !isMadokaEnabled()) return
    const python = process.env.PYTHON || 'python'
    const projectRoot = resolveKernelProjectRoot()
    const runtimeRoot = (process.env.EUREKA_RUNTIME_ROOT ?? '').trim()
    const modulesRoot = runtimeRoot ? path.join(runtimeRoot, 'modules') : path.join(projectRoot, 'modules')
    try {
      execFileSync(
        python,
        ['-m', '模块3_控制面闸门.madoka_compiler', '--production-apply', '--config', KERNEL_CONFIG_PATH],
        {
          cwd: projectRoot,
          env: { ...process.env, PYTHONPATH: modulesRoot },
          stdio: 'pipe',
          windowsHide: true
        }
      )
    } catch (error) {
      const detail = error instanceof Error ? error.message : String(error)
      logger.error('Madoka production config convergence failed', { path: KERNEL_CONFIG_PATH, error: detail })
      throw new Error(`Madoka production config convergence failed: ${detail}`)
    }
  }

  private resolveKernelBin(): string {
    const envBin = process.env.EUREKA_KERNEL_BIN
    if (envBin && fs.existsSync(envBin)) return envBin
    const derived = resolveDefaultKernelBin()
    if (fs.existsSync(derived)) return derived
    return 'opencode' // PATH fallback
  }

  /**
   * F21 R9-2β F8（2026-10-07，变更档 20261007_模块0_桥过载与实例可用性修复.md）：
   * 核 plugin 依赖预置——自迭代实例「prompt 全部 Die(UnknownError)」根因修复。
   *
   * 机制（R9-2β 勘察定谳）：核启动 config.ts 对每个配置目录后台执行
   * `Npm.install(dir, add:[{@opencode-ai/plugin, version:<核版本>}])`（forkDetach，
   * 失败仅 logWarning）。npm.ts install 幂等短路条件 = `dir/node_modules` 存在
   * **且** package-lock.json root dependencies 键集覆盖声明依赖（checkDirty，只比
   * 依赖名不比版本）。自迭代实例 XDG_CONFIG_HOME 指向全新空目录 → node_modules
   * 缺失 → reify 拉取 `@opencode-ai/plugin@0.0.0-dev-202609241655`（dev 版不在
   * npm registry）→ InstallFailedError。
   *
   * 修复：spawn 前把**仓内 vendored 副本**（工程根 `.opencode/node_modules/
   * @opencode-ai/plugin`，随仓走、离线确定性）复制进核全局配置目录，并写
   * package.json/package-lock.json 声明该依赖——核 checkDirty 命中即跳过 reify，
   * 从不触网、从不失败。baseline/共享全局目录已含 node_modules（已装 1.17.9）→
   * 幂等跳过，零行为变化。
   *
   * fail-loud：预置路径存在但复制/写锁失败 → throw（经 ensureReady 既有错误面
   * surface 到实例 UI，不得静默留待 prompt 期 UnknownError）。
   */
  private preseedKernelPluginDeps(): void {
    const xdgConfig =
      process.env.XDG_CONFIG_HOME && process.env.XDG_CONFIG_HOME.trim() !== ''
        ? process.env.XDG_CONFIG_HOME
        : path.join(os.homedir(), '.config')
    const configDir = path.join(xdgConfig, 'opencode')
    const targetModules = path.join(configDir, 'node_modules', '@opencode-ai', 'plugin')
    if (fs.existsSync(targetModules)) return // 幂等：已预置/已由核安装（baseline 常态）
    const vendored = path.join(resolveKernelProjectRoot(), '.opencode', 'node_modules', '@opencode-ai', 'plugin')
    const vendoredPkg = path.join(vendored, 'package.json')
    if (!fs.existsSync(vendoredPkg)) {
      // 仓内 vendored 源缺席 = 本机工程形态异常（.opencode/node_modules 随仓存在）
      logger.warn('plugin vendored source missing, skip preseed（核将自行后台安装）', { vendored })
      return
    }
    try {
      let version = '0.0.0'
      try {
        version = (JSON.parse(fs.readFileSync(vendoredPkg, 'utf8')) as { version?: string }).version ?? '0.0.0'
      } catch {
        // 版本解析失败不阻断：checkDirty 只比依赖名
      }
      fs.mkdirSync(path.dirname(targetModules), { recursive: true })
      fs.cpSync(vendored, targetModules, { recursive: true })
      if (!fs.existsSync(path.join(configDir, 'package.json'))) {
        fs.writeFileSync(
          path.join(configDir, 'package.json'),
          JSON.stringify({ name: 'opencode-config', private: true, dependencies: { '@opencode-ai/plugin': version } }, null, 2),
          'utf8'
        )
      }
      if (!fs.existsSync(path.join(configDir, 'package-lock.json'))) {
        fs.writeFileSync(
          path.join(configDir, 'package-lock.json'),
          JSON.stringify(
            {
              name: 'opencode-config',
              lockfileVersion: 3,
              requires: true,
              packages: {
                '': { name: 'opencode-config', dependencies: { '@opencode-ai/plugin': version } },
                'node_modules/@opencode-ai/plugin': { resolved: 'file:vendored', version }
              }
            },
            null,
            2
          ),
          'utf8'
        )
      }
      logger.info('kernel plugin deps preseeded (vendored, offline)', { configDir, version })
    } catch (error) {
      throw new Error(
        `自迭代核 plugin 依赖预置失败（fail-loud，不静默 UnknownError）: ${
          error instanceof Error ? error.message : String(error)
        }（目标 ${targetModules}）`
      )
    }
  }

  private readConfig(): Record<string, any> {
    try {
      if (fs.existsSync(KERNEL_CONFIG_PATH)) {
        return JSON.parse(fs.readFileSync(KERNEL_CONFIG_PATH, 'utf8'))
      }
    } catch (error) {
      logger.warn('Failed to parse opencode config, starting fresh', {
        path: KERNEL_CONFIG_PATH,
        error: error instanceof Error ? error.message : String(error)
      })
    }
    return {}
  }

  private writeConfig(config: Record<string, any>): void {
    const directory = path.dirname(KERNEL_CONFIG_PATH)
    const temporaryPath = path.join(
      directory,
      `.opencode-${process.pid}-${Date.now()}-${Math.random().toString(16).slice(2)}.tmp`
    )
    try {
      fs.mkdirSync(directory, { recursive: true })
      fs.writeFileSync(temporaryPath, JSON.stringify(config, null, 2), 'utf8')
      fs.renameSync(temporaryPath, KERNEL_CONFIG_PATH)
      logger.info('Synced providers to opencode config', { path: KERNEL_CONFIG_PATH })
    } catch (error) {
      try {
        if (fs.existsSync(temporaryPath)) fs.unlinkSync(temporaryPath)
      } catch (cleanupError) {
        logger.warn('Failed to remove temporary opencode config', {
          path: temporaryPath,
          error: cleanupError instanceof Error ? cleanupError.message : String(cleanupError)
        })
      }
      logger.error('Failed to write opencode config', {
        path: KERNEL_CONFIG_PATH,
        error: error instanceof Error ? error.message : String(error)
      })
      throw error
    }
  }
}

export const openCodeKernelManager = new OpenCodeKernelManager()

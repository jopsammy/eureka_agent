// src/main/services/EurekaInstanceLauncher.ts
// F21 E4（2026-10-05，CP2 定稿 D1 dev v1）：E60 多开「产品内入口」主进程侧——
// 以浅隔离 env（EUREKA_SPECTRUM_OFFSET=N）spawn 第二个 dev 实例（python start_dev.py --no-kill）。
//
// 机制依据：test_reports/f21/e4/research_report.md（调研定稿）：
// - spawn 先例 = BridgeProcessManager.ts:62-106（custom env + windowsHide + exit/error 落日志）；
// - 最小 env = 2 变量（EUREKA_SPECTRUM_OFFSET + EUREKA_PROJECT_ROOT），其余由 start_dev.py 推导（P1 红绿复算）；
// - offset 选取 = 候选四口（vite/cdp/api/kernel = base+N）均空闲的最小 N（netstat LISTEN 快照）；
// - 单例锁粒度 = userData 目录（electron 源码 :1121-1146），dev 第二实例经 EUREKA_DEV_USER_DATA
//   天然分置不撞锁；**打包普通多开撞锁缺口已登记不做**（config.ts:7 重定向条件不含打包多开）。
//
// 安全红线（调研 §2.3 坐实）：
// - **offset 永不返回 0**——start_dev.py 清场面 = 本实例四口（api_candidates = base+offset 及 +1），
//   仅 offset=0 实例的清场含 23333（人类正式版 API 口）；候选从 100 起（结构性排除）+ 结果显式
//   校验非 0（防御性双保险）。
// - spawn 必带 --no-kill：端口被占 fail-loud 退出（exit 1），不清场、不杀伤既有实例。
//
// E5 接口预留：SpawnMode = 'regular' | 'self-iteration'。本期仅实现 regular 分支；
// self-iteration 分支由 E5（F21 批P3，Blackbox 藏式按钮）经同一 IPC 路径填充——
// 届期 spawn args = ['start_dev.py', '--self-iteration', '--no-kill']，offset 由编排层自推（20000+）。
//
// 【E5 已填充，2026-10-05】self-iteration 分支落地（变更档 20261005_模块0_E5自迭代藏式入口.md）：
// - spawn args = ['start_dev.py', '--self-iteration', '--no-kill']；flag 内部自设 EUREKA_SELF_ITERATION=1
//   （start_dev.py:240-241，先于 :242 offset 计算）⇒ spawn env 不注入该变量；
// - offset 由编排层选 suffix 槽位（注入 EUREKA_SELF_ITERATION_SUFFIX=i，谱原生旋钮 port_spectrum.json:9），
//   子进程自行推导 20000+100i（runtime_ports.py:61-67）——flag 路径单一真相源不被覆写；
// - env 消毒 = 全族（INSTANCE_STATE_ENV_KEYS）：dev 主进程 env 携带全套实例态变量
//   （start_dev.py:245-318 注入 + :443-446 dev 链继承），而 runtime_ports.py 对 offset（:54-68）/
//   tag（:76-85）/ per-service 口（:132-142）env 优先——不消毒 = 子实例被父值劫持
//   （含 EUREKA_SPECTRUM_OFFSET="0" 把自迭代 offset 劫回基线清场面）；
// - 端口谱 = 五口全偏移（bridge = base+offset 独占，对照 regular 钉 base 共享——U-4 完整两套）；
// - 槽位候选 = {20000, 20100, …} × 20 档（对齐 scan_limit），五口避占，结构性 ≥20000
//   ⇒ 永非 offset=0（0 档清场面含 23333 红线，E4 同款双保险）。
//
// 变更文档：.trae/documents/20261005_模块0_E4多开产品内入口.md
//          .trae/documents/20261007_模块0_R8多开自迭代体验与资源优化.md（R8-1a/1b/1c/2b）
//
// 【R8 修复批（2026-10-07，人类活测 OOM 连坐事故）】
// - R8-1a：spawnInstance 增 in-flight 守卫（EUREKA_SPAWN_IN_PROGRESS；TTL 210s 防死锁）——
//   90s 内连点 3 次 spawn 无守卫是 OOM 直接放行口（start_dev_latest.log 01:26:30 baseline OOM）。
// - R8-1b：awaitReady 就绪判定（runtime_ports_<tag>.json 出现 + vite/api 口 LISTENING，超时 180s）
//   ——spawn IPC 返回仅代表进程已拉，未就绪不得报「已拉起」（渲染层三段式 toast 消费本通道）。
// - R8-1c：previewSpawn 回显 runningInstances（runtime_ports*.json × vite 口 LISTENING）供资源护栏提示。
// - R8-2b：computeRegularPorts.kernel 钉 base（共享核 4096，U-4b 落地；preview/显示对齐）。
//
// 【R8 收尾批 F1（2026-10-07，R8 统一演示批观察项 1/4）】
// - R8-1c：awaitReady 期望口兜底——entry=null（后置调用）时由 tag/offset 推导期望 vite/api 口
//   （runtime_ports.ports.api 按设计回填 null ⇒ 原实现恒 timeout；见 20261007_模块0_R8收尾自迭代seed与核口对齐.md）。
// - R8-2c：shared 核口对齐 dev-default 实际核口（resolveSharedKernelPort，运行时权威 + base 兜底）——
//   computeRegularPorts.kernel 参数化（preview/spawn/getInstanceInfo 接线，deps.sharedKernelPort 注入）。

import { type ChildProcess, execSync, spawn } from 'node:child_process'
import fs from 'node:fs'
import path from 'node:path'

import { loggerService } from '@logger'
import { IpcChannel } from '@shared/IpcChannel'
import { app, ipcMain } from 'electron'

import {
  getOffset,
  getProjectRoot,
  instanceTag,
  isSelfIteration,
  PORT_SPECTRUM,
  resolveBridgeActualPort,
  resolvePort,
  resolveSharedKernelPort
} from '../apiServer/portSpectrum'
import { readMadokaEnabled } from './madokaActivity'
import { buildPackagedRuntimeEnvMap } from './runtime/packagedPaths'

const logger = loggerService.withContext('EurekaInstanceLauncher')

// ---- 公共类型（preload type-only 消费；内部 IPC 非 public 契约） --------------------------

export type EurekaSpawnMode = 'regular' | 'self-iteration'

/** 常规多开实例的端口谱（四口随 offset；桥钉 base 共享——U-4，start_dev.py:251-256 同构）。 */
export interface EurekaInstancePorts {
  vite: number
  cdp: number
  api: number
  /** U-4b（R8-2b）：shared（regular）= 共享核 base（4096）；self-iteration = base+offset 独占。 */
  kernel: number
  /** 桥期望口：regular = 钉 base（共享，attach 复用不起第二座）；self-iteration = base+offset（独占，U-4 完整两套）。 */
  bridge: number
  /** true = regular 共享桥（钉 base）；false = self-iteration 独占桥（随 offset 偏移）。E5 填充时由字面量 true 拓宽。 */
  bridgeShared: boolean
}

/** 确认弹层预览（不拉起，只选 offset 组装）。 */
export interface EurekaSpawnPreview {
  mode: EurekaSpawnMode
  offset: number
  instanceTag: string
  ports: EurekaInstancePorts
  /** start_dev.py 日志落点（start_dev_<tag>.log，对齐 start_dev.py:335-336 命名）。 */
  logFile: string
  pythonCmd: string
  /**
   * R8-1c：当前实际在跑的实例数（runtime_ports*.json × vite 口 LISTENING 判定；
   * 含基线与他实例 spawn 的实例——供确认层资源护栏提示，不阻断）。
   */
  runningInstances: number
  /** 打包态多开（浅隔离）标记；dev 路径不设置以保持既有输出兼容。 */
  packaged?: boolean
}

export interface EurekaSpawnResult extends EurekaSpawnPreview {
  pid: number | null
  /**
   * F21 R4-B：配置 seed 落盘路径（seed 在场且写盘成功时）；null = 未播种（不勾/无效/写失败）。
   * 显式回显而非静默——UI/日志可判别「这次多开是否携带了配置」。
   */
  seedFile?: string | null
}

/** R8-1b：就绪判定终态（三值——ready/timeout/failed；「等待中」由调用方轮询语义承载）。 */
export type EurekaReadyStatus = 'ready' | 'timeout' | 'failed'

/** R8-1b：awaitReady 结果（IPC 信封 data；未就绪不得被渲染层报「已拉起」）。 */
export interface EurekaAwaitReadyResult {
  status: EurekaReadyStatus
  instanceTag: string
  /** ready 时：实际就绪口（runtime_ports 优先，谱期望口兜底）；prebuilt chatbox 无 vite/api 语义 = null；非 ready = null。 */
  readyPorts: { vite?: number; api?: number } | null
  /** timeout/failed 原因（可行动文案：指向日志）；ready = null。 */
  error: string | null
  logFile: string
  waitedMs: number
}

/**
 * F21 R4-B（2026-10-06，人类裁决方案 B）：多开配置 seed 单向播种。
 *
 * seed = 父实例渲染层白名单收集（llm 7 字段 + onboarding 标志，见渲染层 ConfigSeedService——
 * 主进程不解释 llm 内容，只承载透传 + 最小结构校验）。数据流：导出（确认弹层勾选，默认勾）
 * → 落盘（spawn 前写 <新实例 userData>/eureka_config_seed.json，零时序竞态）→ 导入（新实例
 * 首启经 EurekaInstance_ReadSeed 一次性读）→ 即删（读后无论成败即删，单向一次性）。
 * 安全边界：key 仅同机父→子单向（无网络外发）；seed 即删不长期驻留；落 per_instance 域。
 * 变更档：.trae/documents/20261006_模块0_多开配置seed迁移.md
 */
export interface EurekaConfigSeedPayload {
  schemaVersion: number
  /** 白名单内容由渲染层构造/复核；主进程仅结构校验（schemaVersion + providers 数组）。 */
  llm: Record<string, unknown>
  onboardingCompleted?: boolean
}

export type EurekaSeedReadStatus = 'absent' | 'imported' | 'discarded'

export interface EurekaSeedReadResult {
  status: EurekaSeedReadStatus
  seed: EurekaConfigSeedPayload | null
}

/** 当前实例显式态（instanceTag/getOffset/resolvePort；不读 runtime_ports.ports.api——该字段会被回填 null，调研 §2.3）。 */
export interface EurekaInstanceInfo {
  instanceTag: string
  mode: 'dev' | 'self-iteration'
  spectrumOffset: number
  pid: number
  ports: { vite: number; kernel: number; bridge: number | null }
}

export type EurekaIpcEnvelope<T> =
  | { success: true; data: T }
  | { success: false; error: string; code?: string }

// ---- typed error ------------------------------------------------------------------------

export type EurekaSpawnErrorCode =
  | 'EUREKA_SPAWN_NO_FREE_OFFSET'
  /** E4→E5 占位期错误码（self-iteration 分支 2026-10-05 由 E5 填充后无触发路径，保留枚举位）。 */
  | 'EUREKA_SPAWN_MODE_NOT_IMPLEMENTED'
  | 'EUREKA_SPAWN_SPAWN_FAILED'
  /** R8-1a（2026-10-07）：in-flight 守卫——已有实例正在启动（就绪前禁止再次拉起，防连点风暴）。 */
  | 'EUREKA_SPAWN_IN_PROGRESS'
  /** f26 W4-M1c（C5）：madoka 关闭（chatbox）时多开 / 自迭代实例能力不可达。 */
  | 'EUREKA_SPAWN_MADOKA_INACTIVE'
  /** H2：打包态不支持 dev 多开/自迭代 spawn（不 spawn / 不读 test_reports）。 */
  | 'EUREKA_SPAWN_UNSUPPORTED_PACKAGED'

export class EurekaSpawnError extends Error {
  readonly code: EurekaSpawnErrorCode
  constructor(code: EurekaSpawnErrorCode, message: string) {
    super(message)
    this.name = 'EurekaSpawnError'
    this.code = code
  }
}

// ---- 常量（候选档：步长 100 × 20 档 = 100..2000，同 port_spectrum.json scan_limit=20 档） ----

const OFFSET_STEP = 100
const OFFSET_CANDIDATES = 20
const PER_INSTANCE_SERVICES = ['vite', 'cdp', 'api', 'kernel'] as const
type PerInstanceService = (typeof PER_INSTANCE_SERVICES)[number]
type FourBases = Record<PerInstanceService, number>

const DEFAULT_BASES: FourBases = {
  vite: PORT_SPECTRUM.services.vite.base,
  cdp: PORT_SPECTRUM.services.cdp.base,
  api: PORT_SPECTRUM.services.api.base,
  kernel: PORT_SPECTRUM.services.kernel.base
}

const BRIDGE_BASE = PORT_SPECTRUM.services.bridge.base

/** 打包态 prokaryon 默认核口（packagedBootstrap.ts / guardian_config.FULL_MODE_PORT_BASE.kernel）。 */
const PACKAGED_KERNEL_BASE = 23336

/** 打包态 HSG 默认口（guardian_config.FULL_MODE_PORT_BASE.hsg）。 */
const PACKAGED_HSG_BASE = 8779

/** 打包态 SI 槽位冲突检测用 bases：kernel 必须用实际 prokaryon 打包核口 23336（非 dev 谱 4096）。 */
const PACKAGED_SELF_ITERATION_BASES: FourBases & { bridge: number } = {
  ...DEFAULT_BASES,
  kernel: PACKAGED_KERNEL_BASE,
  bridge: BRIDGE_BASE
}

/** 自迭代谱基座（port_spectrum.json self_iteration.offset；随谱推导，不硬编码）。 */
const SELF_ITERATION_OFFSET_BASE = PORT_SPECTRUM.self_iteration.offset

/** 自迭代槽位步长（runtime_ports.py:67 `20000 + suffix*100` 同构）。 */
const SELF_ITERATION_SUFFIX_STEP = OFFSET_STEP

/** 自迭代槽位数（对齐 port_spectrum.json services scan_limit=20 档口径）。 */
const SELF_ITERATION_SLOTS = OFFSET_CANDIDATES

// ---- R8 常量（2026-10-07，人类活测 OOM 连坐事故修复批） --------------------------------------

/**
 * R8-1a：in-flight 守卫 TTL——awaitReady 上限 180s + 30s 余量。渲染层未回读就绪/超时未回读时，
 * 最长阻塞窗口到期自动放行（防「守卫变死锁」）；放行时 WARN 显式登记。
 */
const SPAWN_INFLIGHT_TTL_MS = 210_000

/**
 * R8-1b：就绪判定默认超时（指令口径 ~180s）。标定依据：offset 实例实测构建+引导
 * +25.7s（d1live）~ +55s（start_dev_self-iteration-20000.log 01:45 run），余量 >3×；
 * OOM 资源风暴下更慢——超时只影响 toast 相位，不阻断实例运行（fail-visible 非 fail-stop）。
 */
const AWAIT_READY_TIMEOUT_MS = 180_000

/** R8-1b：就绪轮询间隔（1s；测试经 deps.awaitReadyPollMs 注入小值/假钟驱动）。 */
const AWAIT_READY_POLL_MS = 1000

/** R8-1a：in-flight 窗口中的 spawn 记录（就绪/超时/退出三终态之一后清除）。 */
interface InFlightSpawn {
  tag: string
  offset: number
  mode: EurekaSpawnMode
  child: ChildProcess
  startedAt: number
  /** 子进程提前退出信号（exit/error 事件写入；awaitReady 失败快路径读）。 */
  exited: { code: number | null } | null
}

// ---- 纯函数（单测面） --------------------------------------------------------------------

/**
 * 解析 `netstat -ano` 输出中 LISTENING 行的本地端口（语义对齐 portSpectrum.listeningPorts()，
 * 该函数模块私有不可导入；此处自持纯函数以接受 fixture 注入）。
 */
export function parseNetstatListeningPorts(output: string): Set<number> {
  const ports = new Set<number>()
  for (const raw of output.split(/\r?\n/)) {
    const line = raw.trim()
    if (!line.toLowerCase().includes('listen')) continue
    const parts = line.split(/\s+/)
    const local = parts[1] || ''
    const m = local.match(/:(\d+)$/)
    if (m) ports.add(Number(m[1]))
  }
  return ports
}

/**
 * 常规多开端口谱：vite/cdp/api 三口 base+offset；**kernel = 共享核口**（U-4b，R8-2b 2026-10-07
 * 落地；**R8-2c 起由调用方传入 dev-default 实际核口**——运行时权威，缺省 base 兜底）；桥钉 base
 * （共享，start_dev.py:251-256 同构）。
 *
 * @param kernelPort R8-2c：共享核口（preview/spawn 回显对齐运行时权威；纯函数测试可显式注入）。
 */
export function computeRegularPorts(offset: number, kernelPort: number = DEFAULT_BASES.kernel): EurekaInstancePorts {
  return {
    vite: DEFAULT_BASES.vite + offset,
    cdp: DEFAULT_BASES.cdp + offset,
    api: DEFAULT_BASES.api + offset,
    kernel: kernelPort,
    bridge: BRIDGE_BASE,
    bridgeShared: true
  }
}

/**
 * 选下一个可用 offset：候选 N ∈ {step, 2·step, …}（默认 100..2000），N 视为占用 ⇔
 * 四口（vite/cdp/api/kernel = base+N）任一在 LISTEN 快照中；全占 → fail-loud。
 *
 * **永不返回 0**：候选从 step（100）起（结构性排除），结果再显式校验（防御性双保险）——
 * 0 档 = 基线实例清场面含 23333（人类正式版 API 口），绝不允许 spawn 走 0 档。
 */
export function selectNextFreeOffset(
  used: ReadonlySet<number>,
  bases: FourBases = DEFAULT_BASES,
  opts?: { step?: number; maxCandidates?: number }
): number {
  const step = opts?.step ?? OFFSET_STEP
  const max = opts?.maxCandidates ?? OFFSET_CANDIDATES
  for (let i = 1; i <= max; i++) {
    const n = step * i
    const conflicted = PER_INSTANCE_SERVICES.some((svc) => used.has(bases[svc] + n))
    if (!conflicted) {
      if (!Number.isInteger(n) || n === 0) {
        throw new EurekaSpawnError('EUREKA_SPAWN_NO_FREE_OFFSET', `选定 offset=${n} 非法（永不为 0）`)
      }
      return n
    }
  }
  throw new EurekaSpawnError(
    'EUREKA_SPAWN_NO_FREE_OFFSET',
    `候选 ${max} 档（${step}..${step * max}）四口均被占用（fail-loud，不清场）`
  )
}

/**
 * 构造常规多开 spawn env：继承父 env + **全族消毒**（INSTANCE_STATE_ENV_KEYS 全族——与
 * buildSelfIterationSpawnEnv 复用同一清单；父 dev 主进程 env 携带全套实例态变量，而
 * runtime_ports.py 对 offset（:54-68）/ tag（:76-85）/ per-service 口（:132-142）env 优先，
 * 任一泄漏 = 子实例被父值劫持——含 per-service 口解析到父端口 ⇒ fail-loud 端口冲突）
 * + 注入最小 2 变量（调研 P1：其余由 start_dev.py 推导）。
 *
 * 缺陷修复（2026-10-05，E5 批实读发现）：原实现仅删 EUREKA_SELF_ITERATION /
 * EUREKA_INSTANCE_TAG 两键（两键均在全族清单内，语义被全族消毒吸收），per-service 口等
 * 实例态泄漏缺口已由全族消毒闭合。证据 = test_reports/f21/e4/impl/fix_env_sanitize/。
 */
export function buildRegularSpawnEnv(
  offset: number,
  projectRoot: string,
  baseEnv: Record<string, string | undefined>
): Record<string, string | undefined> {
  const env: Record<string, string | undefined> = { ...baseEnv }
  for (const key of INSTANCE_STATE_ENV_KEYS) delete env[key]
  env.EUREKA_SPECTRUM_OFFSET = String(offset)
  env.EUREKA_PROJECT_ROOT = projectRoot
  return env
}

/** 自迭代端口谱：五口全偏移（bridge = base+offset 独占——U-4 完整两套；对照 regular 桥钉 base 共享）。 */
export function computeSelfIterationPorts(offset: number): EurekaInstancePorts {
  return {
    vite: DEFAULT_BASES.vite + offset,
    cdp: DEFAULT_BASES.cdp + offset,
    api: DEFAULT_BASES.api + offset,
    kernel: DEFAULT_BASES.kernel + offset,
    bridge: BRIDGE_BASE + offset,
    bridgeShared: false
  }
}

/**
 * 打包态深隔离自迭代端口谱：api=23333+offset、kernel=23336+offset（prokaryon 打包默认核口）、
 * bridge=8770+offset（独占，bridgeShared=false）；vite/cdp 按 SI 谱偏移仅作展示。
 */
export function computePackagedSelfIterationPorts(offset: number): EurekaInstancePorts {
  return {
    vite: DEFAULT_BASES.vite + offset,
    cdp: DEFAULT_BASES.cdp + offset,
    api: DEFAULT_BASES.api + offset,
    kernel: PACKAGED_KERNEL_BASE + offset,
    bridge: BRIDGE_BASE + offset,
    bridgeShared: false
  }
}

/**
 * 选自迭代槽位 offset：候选 N ∈ {SI_BASE, SI_BASE+step, …}（默认 20 档），N 视为占用 ⇔
 * **五口**（vite/cdp/api/kernel/bridge = base+N——完整两套，独占桥也须避让）任一在 LISTEN 快照中；
 * 全占 → fail-loud。
 *
 * **结构性 ≥ SELF_ITERATION_OFFSET_BASE（默认 20000）⇒ 永非 0**——0 档 = 基线实例清场面含
 * 23333（人类正式版 API 口）；自迭代候选与 regular 候选（100..2000）谱系互不侵扰。
 */
export function selectSelfIterationOffset(
  used: ReadonlySet<number>,
  bases: FourBases & { bridge: number } = { ...DEFAULT_BASES, bridge: BRIDGE_BASE },
  opts?: { slots?: number }
): number {
  const slots = opts?.slots ?? SELF_ITERATION_SLOTS
  for (let i = 0; i < slots; i++) {
    const n = SELF_ITERATION_OFFSET_BASE + SELF_ITERATION_SUFFIX_STEP * i
    const conflicted = PER_INSTANCE_SERVICES.some((svc) => used.has(bases[svc] + n)) || used.has(bases.bridge + n)
    if (!conflicted) {
      if (!Number.isInteger(n) || n === 0 || n < SELF_ITERATION_OFFSET_BASE) {
        throw new EurekaSpawnError(
          'EUREKA_SPAWN_NO_FREE_OFFSET',
          `选定 offset=${n} 非法（自迭代恒 ≥${SELF_ITERATION_OFFSET_BASE}，永不为 0）`
        )
      }
      return n
    }
  }
  throw new EurekaSpawnError(
    'EUREKA_SPAWN_NO_FREE_OFFSET',
    `自迭代候选 ${slots} 槽（${SELF_ITERATION_OFFSET_BASE}..${SELF_ITERATION_OFFSET_BASE + SELF_ITERATION_SUFFIX_STEP * (slots - 1)}）五口均被占用（fail-loud，不清场）`
  )
}

/**
 * 父实例实例态 env 全家桶（消毒面**实读推导**，非拍脑袋清单）：start_dev.py:245-318 注入并经
 * :443-446 dev 子进程链继承到本主进程 env；而 runtime_ports.py 对 offset（:54-68）/ tag（:76-85）/
 * per-service 口（:132-142）env 优先 ⇒ 任一泄漏 = 子实例被父值劫持（含 EUREKA_SPECTRUM_OFFSET="0"
 * 把自迭代 offset 劫回基线清场面）。EUREKA_SELF_ITERATION：flag 内部自设（start_dev.py:240-241），
 * 父值预置无意义且危险，删；EUREKA_SELF_ITERATION_SUFFIX：先删陈值，再由编排层注入选定槽位。
 */
const INSTANCE_STATE_ENV_KEYS = [
  'EUREKA_SPECTRUM_OFFSET',
  'EUREKA_INSTANCE_TAG',
  'EUREKA_SELF_ITERATION',
  'EUREKA_SELF_ITERATION_SUFFIX',
  'EUREKA_VITE_PORT',
  'EUREKA_CDP_PORT',
  'EUREKA_API_PORT',
  'EUREKA_KERNEL_PORT',
  'EUREKA_BRIDGE_PORT',
  'EUREKA_KERNEL_BASE_URL',
  'EUREKA_BRIDGE_HOST',
  'EUREKA_BRIDGE_BASE_URL',
  'EUREKA_LEDGER_PATH',
  'EUREKA_SUBMISSION_LEDGER_PATH',
  'EUREKA_BRIDGE_LOG_DIR',
  'EUREKA_BRIDGE_STDERR_PATH',
  'EUREKA_BRIDGE_GUARDIAN_EVENTS',
  // F21 M2（2026-10-08）：SI 治理锚点目录（<base>/.anchors，start_dev.py build_instance_env
  // 注入）——实例态 env，须全族消毒（防父 SI 实例值串染子实例 anchors 落点）。
  'EUREKA_BRIDGE_ANCHORS_DIR',
  'EUREKA_KERNEL_CONFIG_PATH',
  'EUREKA_DEV_USER_DATA',
  'EUREKA_BRIDGE_SIDECAR_PATH',
  'EUREKA_RUNTIME_PORTS_FILE',
  // 2026-12-15 多开修复批：full 隔离 / 守护 / 实例态键补齐（镜像 guardian_config.instance_guard_env
  // 全量 + isolation/prokaryon/hsg/model/provider 实例态键）——父实例值不得串染子实例。
  'EUREKA_ISOLATION',
  'EUREKA_PROKARYON_PORT',
  'EUREKA_HSG_PORT',
  'EUREKA_TRUTH_DB',
  'EUREKA_PROKARYON_LOG_DIR',
  'EUREKA_PROKARYON_SIDECAR',
  'EUREKA_LOCAL_MODEL_SIDECAR',
  'EUREKA_PROVIDER_KEYS_PATH',
  'EUREKA_KERNEL_LEASE_PATH',
  'EUREKA_KERNEL_STANDALONE_GUARD_PATH',
  'EUREKA_KERNEL_LOCK_PATH',
  'EUREKA_KERNEL_LAUNCH_LOCK_PATH',
  'EUREKA_KERNEL_RESET_FLAG_PATH',
  'EUREKA_KERNEL_EVENTS_PATH',
  'EUREKA_KERNEL_BIRTH_DIR',
  'EUREKA_KERNEL_STDOUT_PATH',
  'EUREKA_KERNEL_STDERR_PATH',
  'EUREKA_KERNEL_GUARD_STDOUT_PATH',
  'EUREKA_KERNEL_GUARD_STDERR_PATH',
  'EUREKA_BRIDGE_STANDALONE_GUARD_PATH',
  'EUREKA_BRIDGE_STANDALONE_EVENTS',
  'EUREKA_BRIDGE_STANDALONE_STDOUT',
  'EUREKA_BRIDGE_STANDALONE_STDERR',
  'EUREKA_F34_GUARD_PIDFILE_PATH',
  'EUREKA_F34_GUARD_HEARTBEAT_PATH',
  'EUREKA_F34_GUARD_EVENTS_PATH',
  'EUREKA_F34_GUARD_LOG_PATH',
  'EUREKA_F34_GUARD_SHARED_LOCK_PATH',
  'EUREKA_F34_AGENTS_DB',
  'EUREKA_TIME_WALL_GRANT_PATH',
  'EUREKA_BASH_KILL_AUDIT_PATH',
  'EUREKA_MADOKA_STATE_PATH',
  'EUREKA_MADOKA_AUDIT_PATH',
  'EUREKA_HSG_GUARD_PATH',
  'EUREKA_HSG_GUARD_LOCK_PATH',
  'EUREKA_HSG_GUARD_LAUNCH_LOCK_PATH',
  'EUREKA_HSG_GUARD_EVENTS_PATH',
  'EUREKA_HSG_WARD_STDOUT_PATH',
  'EUREKA_HSG_WARD_STDERR_PATH',
  'EUREKA_HSG_GUARD_STDOUT_PATH',
  'EUREKA_HSG_GUARD_STDERR_PATH',
  'EUREKA_CUI_GUARD_PATH',
  'EUREKA_CUI_GUARD_LOCK_PATH',
  'EUREKA_CUI_GUARD_LAUNCH_LOCK_PATH',
  'EUREKA_CUI_GUARD_EVENTS_PATH',
  'EUREKA_CUI_WARD_STDOUT_PATH',
  'EUREKA_CUI_WARD_STDERR_PATH',
  'EUREKA_CUI_GUARD_STDOUT_PATH',
  'EUREKA_CUI_GUARD_STDERR_PATH',
  'EUREKA_CUI_DATA_DIR',
  'XDG_DATA_HOME',
  'XDG_CACHE_HOME',
  'XDG_CONFIG_HOME',
  'XDG_STATE_HOME'
] as const

/**
 * 构造自迭代 spawn env：继承父 env + **全族消毒**（INSTANCE_STATE_ENV_KEYS 全族，防父实例
 * offset/tag/端口/数据面/XDG 根/隔离守护键串染子实例）+ 清除父 chatbox/prebuilt 标记
 * （EUREKA_TARGET/EUREKA_RENDERER/EUREKA_MADOKA_ENABLED）并强制 EUREKA_ISOLATION=full +
 * 注入 2 变量（EUREKA_PROJECT_ROOT + EUREKA_SELF_ITERATION_SUFFIX=槽位号）。子实例经
 * `--self-iteration` flag 自设 EUREKA_SELF_ITERATION=1 → `_rp.offset()` 自推 20000+suffix·100。
 */
export function buildSelfIterationSpawnEnv(
  suffix: number,
  projectRoot: string,
  baseEnv: Record<string, string | undefined>
): Record<string, string | undefined> {
  const env: Record<string, string | undefined> = { ...baseEnv }
  for (const key of INSTANCE_STATE_ENV_KEYS) delete env[key]
  // SI 子实例固定 target=full / renderer=dev / madoka 生效：父 chatbox/prebuilt 标记不得继承
  delete env.EUREKA_TARGET
  delete env.EUREKA_RENDERER
  delete env.EUREKA_MADOKA_ENABLED
  env.EUREKA_ISOLATION = 'full'
  env.EUREKA_PROJECT_ROOT = projectRoot
  env.EUREKA_SELF_ITERATION_SUFFIX = String(suffix)
  return env
}

/** 槽位号 ← offset（(N - SI_BASE)/step；selectSelfIterationOffset 的格点性质保证整除）。 */
function selfIterationSuffixOf(offset: number): number {
  return Math.round((offset - SELF_ITERATION_OFFSET_BASE) / SELF_ITERATION_SUFFIX_STEP)
}

/**
 * R8-1c（2026-10-07 收尾批 F1）：后置调用（entry=null）时由 tag 推导期望端口谱兜底。
 *
 * 形态：`dev-<offset>` / `self-iteration-<offset>`（自迭代 tag 内置完整 offset）/ `dev-default`（基线）；
 * 不可解析（既非本函数已知形态）→ null——**不伪造**（消融用例：无兜底来源仍走 timeout）。
 */
function expectedPortsFromTag(tag: string): EurekaInstancePorts | null {
  if (tag === 'dev-default') return computeRegularPorts(0)
  const si = /^self-iteration-(\d+)$/.exec(tag)
  if (si) return computeSelfIterationPorts(Number(si[1]))
  const dev = /^dev-(\d+)$/.exec(tag)
  if (dev) return computeRegularPorts(Number(dev[1]))
  return null
}

// ---- prebuilt chatbox 就绪真相源（start_dev_state.json；2026-12-15 多开修复批） -------------

/** start_dev_state.json 读取快照（raw + mtimeMs；供测试 DI 与新鲜度闸门）。 */
export interface StartDevStateSnapshot {
  raw: string
  mtimeMs: number
}

/** start_dev_state.json 解析投影（仅取判定所需字段；损坏/非对象 → null）。 */
export interface StartDevStateInfo {
  status: string | null
  phase: string | null
  error: string | null
}

/** 新鲜度容差（mtime 与 spawn startedAt 跨时钟/文件系统粒度的允许偏差）。 */
export const START_DEV_STATE_FRESH_TOLERANCE_MS = 2_000

/** 解析 start_dev_state.json（损坏 / 非对象 → null，不抛）。 */
export function parseStartDevState(raw: string): StartDevStateInfo | null {
  try {
    const parsed: unknown = JSON.parse(raw)
    if (parsed === null || typeof parsed !== 'object' || Array.isArray(parsed)) return null
    const obj = parsed as Record<string, unknown>
    return {
      status: typeof obj.status === 'string' ? obj.status : null,
      phase: typeof obj.phase === 'string' ? obj.phase : null,
      error: typeof obj.error === 'string' ? obj.error : null
    }
  } catch {
    return null
  }
}

/**
 * 新鲜度闸门：in-flight entry 存在时仅采信 mtimeMs ≥ startedAt − tolerance 的 state
 * （防旧 `chatbox_ready` 残留误判）；entry=null（后置调用）无起始时刻 → 在场即采信。
 */
export function isStartDevStateFresh(
  mtimeMs: number,
  startedAt: number | null,
  toleranceMs: number = START_DEV_STATE_FRESH_TOLERANCE_MS
): boolean {
  if (!Number.isFinite(mtimeMs)) return false
  if (startedAt === null || !Number.isFinite(startedAt)) return true
  return mtimeMs >= startedAt - toleranceMs
}

// ---- F21 R4-B：配置 seed 落点推导 / 校验 / 解析（纯函数，单测面） ---------------------------

/** seed 文件名（约定：新实例 userData 根下唯一播种文件）。 */
export const EUREKA_CONFIG_SEED_FILENAME = 'eureka_config_seed.json'

/**
 * seed 落点：新实例数据根约定路径（同构 start_dev.py:290-304 的 base_dir/userData 推导——
 * regular → <root>/runtime/instances/dev-<N>/userData/；self-iteration →
 * <root>/.eureka-self-iteration/self-iteration-<N>/userData/）。tag 拼法与本类 spawnInstance
 * 的 tag 派生一致（dev-<offset> / self-iteration-<offset>），子进程 userData 即该目录。
 */
export function instanceSeedPath(mode: EurekaSpawnMode, offset: number, projectRoot: string): string {
  const tag = mode === 'self-iteration' ? `self-iteration-${offset}` : `dev-${offset}`
  const base =
    mode === 'self-iteration'
      ? path.join(projectRoot, '.eureka-self-iteration', tag)
      : path.join(projectRoot, 'runtime', 'instances', tag)
  return path.join(base, 'userData', EUREKA_CONFIG_SEED_FILENAME)
}

/** 最小结构校验（主进程不解释 llm 内容——白名单责任在渲染层；此处只防垃圾透传落盘）。 */
export function isValidSeedPayload(x: unknown): x is EurekaConfigSeedPayload {
  if (x === null || typeof x !== 'object') return false
  const s = x as Record<string, unknown>
  if (s.schemaVersion !== 1) return false
  if (s.llm === null || typeof s.llm !== 'object' || Array.isArray(s.llm)) return false
  return Array.isArray((s.llm as Record<string, unknown>).providers)
}

/** 解析+校验（损坏 JSON / 版本不符 → null，不抛——fail-safe 全新引导）。 */
export function parseSeedPayload(raw: string): EurekaConfigSeedPayload | null {
  try {
    const parsed: unknown = JSON.parse(raw)
    return isValidSeedPayload(parsed) ? parsed : null
  } catch {
    return null
  }
}

export function packagedInstanceUserDataDir(parentUserData: string, tag: string): string {
  return path.join(parentUserData, 'instances', tag)
}

export function packagedSeedPath(parentUserData: string, tag: string): string {
  return path.join(packagedInstanceUserDataDir(parentUserData, tag), EUREKA_CONFIG_SEED_FILENAME)
}

export function packagedRuntimePortsPath(parentUserData: string, tag: string): string {
  return path.join(packagedInstanceUserDataDir(parentUserData, tag), 'eureka', 'runtime_ports.json')
}

export function packagedLogFilePath(parentUserData: string, tag: string): string {
  return path.join(packagedInstanceUserDataDir(parentUserData, tag), 'instance_launch.log')
}

export function parsePackagedRegularTag(tag: string): number | null {
  const m = /^dev-(\d+)$/.exec(tag)
  if (!m) return null
  const offset = Number(m[1])
  return Number.isInteger(offset) && offset > 0 ? offset : null
}

export function parsePackagedSelfIterationTag(tag: string): number | null {
  const m = /^self-iteration-(\d+)$/.exec(tag)
  if (!m) return null
  const offset = Number(m[1])
  return Number.isInteger(offset) && offset >= SELF_ITERATION_OFFSET_BASE ? offset : null
}

function trimmedEnvValue(value: string | undefined): string | undefined {
  if (typeof value !== 'string') return undefined
  const trimmed = value.trim()
  return trimmed.length > 0 ? trimmed : undefined
}

function positivePortNumber(value: unknown): number | null {
  const n = typeof value === 'number' ? value : Number(trimmedEnvValue(value as string | undefined) ?? '')
  return Number.isInteger(n) && n > 0 ? n : null
}

const PACKAGED_SHARED_ENV_KEYS = [
  'EUREKA_KERNEL_BACKEND',
  'EUREKA_KERNEL_BASE_URL',
  'EUREKA_KERNEL_PORT',
  'EUREKA_KERNEL_PORT_SOURCE',
  'EUREKA_KERNEL_LEASE_PATH',
  'EUREKA_KERNEL_STANDALONE_GUARD_PATH',
  'EUREKA_KERNEL_LOCK_PATH',
  'EUREKA_KERNEL_LAUNCH_LOCK_PATH',
  'EUREKA_KERNEL_RESET_FLAG_PATH',
  'EUREKA_KERNEL_EVENTS_PATH',
  'EUREKA_KERNEL_BIRTH_DIR',
  'EUREKA_KERNEL_STDOUT_PATH',
  'EUREKA_KERNEL_STDERR_PATH',
  'EUREKA_KERNEL_GUARD_STDOUT_PATH',
  'EUREKA_KERNEL_GUARD_STDERR_PATH',
  'EUREKA_KERNEL_CONFIG_PATH',
  'EUREKA_BRIDGE_SIDECAR_PATH',
  'EUREKA_BRIDGE_LOG_DIR',
  'EUREKA_BRIDGE_STDERR_PATH',
  'EUREKA_BRIDGE_GUARDIAN_EVENTS',
  'EUREKA_BRIDGE_STANDALONE_GUARD_PATH',
  'EUREKA_BRIDGE_STANDALONE_EVENTS',
  'EUREKA_BRIDGE_STANDALONE_STDOUT',
  'EUREKA_BRIDGE_STANDALONE_STDERR',
  'EUREKA_BRIDGE_BIND_MODE',
  'EUREKA_PROVIDER_CONTRACT',
  'EUREKA_PROVIDER_KEYS_PATH',
  'EUREKA_ANCHORS_STATE_DIR',
  'EUREKA_ANCHOR_INDEX_DIR',
  'EUREKA_B7_ANCHORS',
  // 1.0.0-k：regular 浅隔离子实例 attach 父共享桥，档位令牌/状态/审计实际落在父实例共享数据面；
  // 子实例 bootstrap 不得用 child userData 路径覆盖（否则切档读不到令牌失败关闭 → 前端回滚）。
  'EUREKA_MODE_TOKEN_PATH',
  'EUREKA_MODE_STATE_PATH',
  'EUREKA_MODE_AUDIT_PATH'
] as const

export interface BuildPackagedRegularSpawnEnvInput {
  offset: number
  tag: string
  projectRoot: string
  parentUserData: string
  parentEnv: Record<string, string | undefined>
  sharedKernelPort?: number
  bridgePort?: number | null
}

export function buildPackagedRegularSpawnEnv(
  input: BuildPackagedRegularSpawnEnvInput
): Record<string, string | undefined> {
  const { offset, tag, projectRoot, parentUserData, parentEnv } = input
  const env: Record<string, string | undefined> = {}
  for (const [key, value] of Object.entries(parentEnv)) {
    if (key.startsWith('EUREKA_') || key.startsWith('XDG_')) continue
    env[key] = value
  }
  const childUserData = packagedInstanceUserDataDir(parentUserData, tag)
  const parentDataBase = path.join(parentUserData, 'eureka')
  const fallbackMap = buildPackagedRuntimeEnvMap(parentDataBase, path, {
    projectRoot,
    userDataDir: parentUserData
  })
  for (const key of PACKAGED_SHARED_ENV_KEYS) {
    const value =
      trimmedEnvValue(parentEnv[key]) ??
      trimmedEnvValue((fallbackMap as Record<string, string>)[key])
    if (value) env[key] = value
  }
  if (!env.EUREKA_PROVIDER_KEYS_PATH) {
    env.EUREKA_PROVIDER_KEYS_PATH = path.join(parentDataBase, 'provider', 'provider_keys.json')
  }
  if (!env.EUREKA_PROVIDER_CONTRACT) {
    env.EUREKA_PROVIDER_CONTRACT = path.join(parentDataBase, 'provider', 'provider_contract.json')
  }
  env.EUREKA_KERNEL_BACKEND = trimmedEnvValue(parentEnv.EUREKA_KERNEL_BACKEND) ?? 'prokaryon'

  const fallbackKernelPort = (() => {
    const injected = positivePortNumber(input.sharedKernelPort)
    if (injected !== null) return injected
    try {
      return positivePortNumber(resolveSharedKernelPort()) ?? DEFAULT_BASES.kernel
    } catch {
      return DEFAULT_BASES.kernel
    }
  })()
  const kernelPort = positivePortNumber(parentEnv.EUREKA_KERNEL_PORT) ?? fallbackKernelPort
  env.EUREKA_KERNEL_PORT = String(kernelPort)
  env.EUREKA_KERNEL_BASE_URL =
    trimmedEnvValue(parentEnv.EUREKA_KERNEL_BASE_URL) ?? `http://127.0.0.1:${kernelPort}`

  const fallbackBridgePort = (() => {
    const injected = positivePortNumber(input.bridgePort)
    if (injected !== null) return injected
    try {
      return positivePortNumber(resolveBridgeActualPort()) ?? BRIDGE_BASE
    } catch {
      return BRIDGE_BASE
    }
  })()
  const bridgePort = positivePortNumber(parentEnv.EUREKA_BRIDGE_PORT) ?? fallbackBridgePort
  env.EUREKA_BRIDGE_HOST = '127.0.0.1'
  env.EUREKA_BRIDGE_PORT = String(bridgePort)
  env.EUREKA_BRIDGE_BASE_URL = `http://127.0.0.1:${bridgePort}`

  env.EUREKA_CACHE_DIR = childUserData
  env.EUREKA_PROJECT_ROOT = projectRoot
  env.EUREKA_SPECTRUM_OFFSET = String(offset)
  env.EUREKA_INSTANCE_TAG = tag
  env.EUREKA_API_PORT = String(DEFAULT_BASES.api + offset)
  env.EUREKA_IS_PACKAGED = '1'
  return env
}

export interface BuildPackagedSelfIterationSpawnEnvInput {
  offset: number
  tag: string
  projectRoot: string
  parentUserData: string
  parentEnv: Record<string, string | undefined>
}

/**
 * 打包态深隔离自迭代 spawn env：父 EUREKA_* / XDG_* 全量删除（零继承父实例状态，保留非 EUREKA
 * 环境），全部数据面指向 child 专属目录；端口五口独占（api=23333+offset、kernel=23336+offset、
 * bridge=8770+offset、hsg=8779+offset）；provider contract/keys 留空由 child packagedBootstrap
 * 从 bundled source copy（不引用父 provider）；anchors 三键指向 child 专属目录。
 */
export function buildPackagedSelfIterationSpawnEnv(
  input: BuildPackagedSelfIterationSpawnEnvInput
): Record<string, string | undefined> {
  const { offset, tag, projectRoot, parentUserData, parentEnv } = input
  const env: Record<string, string | undefined> = {}
  for (const [key, value] of Object.entries(parentEnv)) {
    if (key.startsWith('EUREKA_') || key.startsWith('XDG_')) continue
    env[key] = value
  }
  const childUserData = packagedInstanceUserDataDir(parentUserData, tag)
  const childDataBase = path.join(childUserData, 'eureka')
  const runtimeMap = buildPackagedRuntimeEnvMap(childDataBase, path, {
    projectRoot,
    userDataDir: childUserData
  })
  for (const [key, value] of Object.entries(runtimeMap)) env[key] = value
  // anchors 三键指向 child 专属目录（避免 buildPackagedRuntimeEnvMap 默认共享 projectRoot/.eureka）
  const childAnchorsDir = path.join(childDataBase, 'anchors')
  env.EUREKA_BRIDGE_ANCHORS_DIR = childAnchorsDir
  env.EUREKA_ANCHORS_STATE_DIR = childAnchorsDir
  env.EUREKA_B7_ANCHORS = childAnchorsDir
  // provider contract/keys 不继承父：留空由 child packagedBootstrap 从 bundled source copy 并设置
  delete env.EUREKA_PROVIDER_CONTRACT
  delete env.EUREKA_PROVIDER_KEYS_PATH

  const kernelPort = PACKAGED_KERNEL_BASE + offset
  const bridgePort = BRIDGE_BASE + offset
  env.EUREKA_CACHE_DIR = childUserData
  env.EUREKA_USER_DATA_DIR = childUserData
  env.EUREKA_DEV_USER_DATA = childUserData
  env.EUREKA_PROJECT_ROOT = projectRoot
  env.EUREKA_SPECTRUM_OFFSET = String(offset)
  env.EUREKA_INSTANCE_TAG = tag
  env.EUREKA_API_PORT = String(DEFAULT_BASES.api + offset)
  env.EUREKA_IS_PACKAGED = '1'
  env.EUREKA_SELF_ITERATION = '1'
  env.EUREKA_ISOLATION = 'full'
  env.EUREKA_KERNEL_BACKEND = 'prokaryon'
  env.EUREKA_PROKARYON_PORT = String(kernelPort)
  env.EUREKA_KERNEL_PORT = String(kernelPort)
  env.EUREKA_KERNEL_BASE_URL = `http://127.0.0.1:${kernelPort}`
  env.EUREKA_BRIDGE_HOST = '127.0.0.1'
  env.EUREKA_BRIDGE_PORT = String(bridgePort)
  env.EUREKA_BRIDGE_BASE_URL = `http://127.0.0.1:${bridgePort}`
  env.EUREKA_BRIDGE_BIND_MODE = 'strict'
  env.EUREKA_HSG_PORT = String(PACKAGED_HSG_BASE + offset)
  env.EUREKA_MADOKA_ENABLED = '1'
  env.XDG_DATA_HOME = path.join(childDataBase, 'opencode-data')
  env.XDG_CACHE_HOME = path.join(childDataBase, 'opencode-cache')
  env.XDG_CONFIG_HOME = path.join(childDataBase, 'opencode-config')
  env.XDG_STATE_HOME = path.join(childDataBase, 'opencode-state')
  env.EUREKA_KERNEL_CONFIG_PATH = path.join(childDataBase, 'opencode-config', 'opencode', 'opencode.json')
  return env
}

/** seed 文件操作注入面（默认真身 node:fs；测试注入 mem 实现——tests/main.setup 全局 mock node:fs）。 */
export interface EurekaSeedFileOps {
  /** 读文件内容；不存在 → null（ENOENT 归一，不抛）。 */
  read(file: string): string | null
  /** 删除文件；返回是否原本存在（幂等：不存在不抛）。 */
  remove(file: string): boolean
  /** 写 seed（含父目录 mkdir -p；失败抛——由调用方决定 fail-open 策略）。 */
  writeSeed(file: string, content: string): void
}

const realSeedOps: EurekaSeedFileOps = {
  read: (file) => {
    try {
      return fs.readFileSync(file, 'utf-8')
    } catch {
      return null
    }
  },
  remove: (file) => {
    try {
      if (!fs.existsSync(file)) return false
      fs.unlinkSync(file)
      return true
    } catch {
      return false
    }
  },
  writeSeed: (file, content) => {
    fs.mkdirSync(path.dirname(file), { recursive: true })
    fs.writeFileSync(file, content, 'utf-8')
  }
}

// ---- 服务类（IO 注入面） ------------------------------------------------------------------

export interface EurekaSpawnOptions {
  cwd: string
  env: Record<string, string | undefined>
  windowsHide: true
  detached: true
  stdio: 'ignore'
}

export interface EurekaInstanceLauncherDeps {
  /** netstat 输出来源（默认真实 execSync；测试注入 fixture）。 */
  netstat?: () => string
  /** spawn 注入点（默认真实 node:child_process.spawn；测试 mock，不真拉进程）。 */
  spawnChild?: (python: string, args: string[], opts: EurekaSpawnOptions) => ChildProcess
  projectRoot?: () => string
  pythonCmd?: () => string
  /** F21 R4-B：seed 文件操作（默认真身 node:fs；测试注入 mem 实现）。 */
  seedOps?: EurekaSeedFileOps
  /** F21 R4-B：本实例 userData 根（默认 app.getPath——dev/多开经 config.ts 重定向后即实例目录）。 */
  userDataDir?: () => string
  /** R8-1a：时钟（默认 Date.now；测试注入假钟驱动 TTL 判定）。 */
  nowFn?: () => number
  /** R8-1b：轮询 sleep（默认真实 setTimeout；测试注入即时/可控实现——无 sleep 撞概率）。 */
  sleepFn?: (ms: number) => Promise<void>
  /** R8-1b：runtime_ports 文件读取（默认真身 fs；测试注入 fixture）。返回 null = 缺席。 */
  runtimePortsRead?: (file: string) => string | null
  /** R8-1c：runtime_ports 文件清单（默认真身 fs.readdirSync；测试注入 fixture）。 */
  runtimePortsList?: () => string[]
  /** 2026-12-15：start_dev_state.json 读取（默认真身 fs.statSync/readFileSync；测试注入 fixture）。 */
  stateFileRead?: (file: string) => StartDevStateSnapshot | null
  /** R8-1b：就绪轮询间隔（默认 1000ms；测试注入小值）。 */
  awaitReadyPollMs?: number
  /** R8-2c：shared 核口解析（默认 portSpectrum.resolveSharedKernelPort——dev-default 运行时权威 + base 兜底；测试注入）。 */
  sharedKernelPort?: () => number
  /** H2：打包态识别（默认 env EUREKA_IS_PACKAGED/EUREKA_PACKAGED 或 electron app.isPackaged）。 */
  isPackaged?: () => boolean
  /** 打包态多开：spawn 可执行文件（默认 process.execPath；测试注入）。 */
  execPath?: () => string
  /** 打包态多开：<parentUserData>/instances 下实例名清单（默认真身 fs.readdirSync；测试注入）。 */
  packagedInstancesList?: (parentUserData: string) => string[]
  /** 打包态多开：instance_launch.log 追加（默认真身 fs.appendFileSync；fail-open，测试注入）。 */
  packagedLogAppend?: (file: string, line: string) => void
}

export class EurekaInstanceLauncher {
  private readonly children = new Map<number, ChildProcess>()
  /** R8-1a：当前 in-flight 的 spawn（就绪/超时/退出三终态之一后清除；TTL 到期兜底放行）。 */
  private inFlightSpawn: InFlightSpawn | null = null

  constructor(private readonly deps: EurekaInstanceLauncherDeps = {}) {}

  private now(): number {
    return (this.deps.nowFn ?? Date.now)()
  }

  private sleep(ms: number): Promise<void> {
    return this.deps.sleepFn
      ? this.deps.sleepFn(ms)
      : new Promise((resolve) => {
          setTimeout(resolve, ms)
        })
  }

  private snapshotPorts(): Set<number> {
    const run =
      this.deps.netstat ??
      (() => {
        try {
          return execSync('netstat -ano', { encoding: 'utf8', windowsHide: true })
        } catch {
          // netstat 不可用 → 空集（与 portSpectrum.listeningPorts 同口径：扫描 fail-open，bind 由编排层 fail-loud）
          return ''
        }
      })
    return parseNetstatListeningPorts(run())
  }

  /** R8-1b：实例 runtime_ports 落点（start_dev.py:337-340 同构：dev-default → 无 tag 后缀）。 */
  private runtimePortsFileFor(tag: string): string {
    const name = tag === 'dev-default' ? 'runtime_ports.json' : `runtime_ports_${tag}.json`
    return path.join(this.root(), 'runtime', name)
  }

  /** R8-1b：读实例 runtime_ports（缺席/半写/损坏 → null——不伪造；轮询下一拍重试）。 */
  private readRuntimePorts(tag: string): { ports?: { vite?: unknown; api?: unknown } } | null {
    const read =
      this.deps.runtimePortsRead ??
      ((file: string) => {
        try {
          return fs.readFileSync(file, 'utf-8')
        } catch {
          return null
        }
      })
    const raw = read(this.runtimePortsFileFor(tag))
    if (!raw) return null
    try {
      const parsed: unknown = JSON.parse(raw)
      return parsed !== null && typeof parsed === 'object'
        ? (parsed as { ports?: { vite?: unknown; api?: unknown } })
        : null
    } catch {
      return null
    }
  }

  /** 2026-12-15：实例 start_dev_state.json 落点（start_dev.py state_path：instances/<tag>/）。 */
  private stateFileFor(tag: string): string {
    return path.join(this.root(), 'runtime', 'instances', tag, 'start_dev_state.json')
  }

  /**
   * 2026-12-15：读实例 start_dev_state.json（raw + mtimeMs；缺席/半写/损坏 → null）。
   * 默认实现防御 tests/main.setup.ts 全局 node:fs mock（statSync/readFileSync 返回 undefined）
   * 与非预期异常 → 统一归一 null，不炸 awaitReady。
   */
  private readStartDevState(tag: string): StartDevStateSnapshot | null {
    const read =
      this.deps.stateFileRead ??
      ((file: string) => {
        try {
          const stat: unknown = fs.statSync(file)
          const raw: unknown = fs.readFileSync(file, 'utf-8')
          if (typeof raw !== 'string') return null
          const mtimeMs = Number((stat as { mtimeMs?: unknown } | null | undefined)?.mtimeMs)
          if (!Number.isFinite(mtimeMs)) return null
          return { raw, mtimeMs }
        } catch {
          return null
        }
      })
    try {
      const snap = read(this.stateFileFor(tag))
      if (!snap || typeof snap !== 'object') return null
      if (typeof snap.raw !== 'string' || !Number.isFinite(snap.mtimeMs)) return null
      return snap
    } catch {
      return null
    }
  }

  /**
   * R8-1c：当前实际在跑实例数（含基线与他实例 spawn 的）——runtime_ports*.json 逐个读，
   * 以其 `ports.vite` 是否在 LISTEN 快照中判存活（文件残留但口不监听 = 死实例，不计入）；
   * 按 vite 口去重。读取失败/目录不可用 → 0（护栏提示面 fail-safe，不影响 spawn 主功能）。
   */
  private countRunningInstances(): number {
    if (this.isPackagedMode()) return this.countPackagedRunningInstances()
    let names: unknown
    try {
      names = (this.deps.runtimePortsList ?? (() => fs.readdirSync(path.join(this.root(), 'runtime'))))()
    } catch {
      return 0
    }
    // 读取面异常（测试替身/目录不可用返回非数组）→ 0（护栏提示面 fail-safe，不影响 spawn 主功能）
    if (!Array.isArray(names)) return 0
    const used = this.snapshotPorts()
    const seen = new Set<number>()
    for (const name of names) {
      if (typeof name !== 'string' || !/^runtime_ports.*\.json$/.test(name)) continue
      const raw = this.deps.runtimePortsRead
        ? this.deps.runtimePortsRead(path.join(this.root(), 'runtime', name))
        : (() => {
            try {
              return fs.readFileSync(path.join(this.root(), 'runtime', name), 'utf-8')
            } catch {
              return null
            }
          })()
      if (!raw) continue
      try {
        const parsed: unknown = JSON.parse(raw)
        const vite = (parsed as { ports?: { vite?: unknown } } | null)?.ports?.vite
        if (typeof vite === 'number' && used.has(vite)) seen.add(vite)
      } catch {
        /* 半写/损坏 → 跳过（不伪造计数） */
      }
    }
    return seen.size
  }

  private readPackagedRuntimePorts(tag: string): { ports?: { api?: unknown } } | null {
    const read =
      this.deps.runtimePortsRead ??
      ((file: string) => {
        try {
          return fs.readFileSync(file, 'utf-8')
        } catch {
          return null
        }
      })
    const raw = read(packagedRuntimePortsPath(this.userDataDir(), tag))
    if (!raw) return null
    try {
      const parsed: unknown = JSON.parse(raw)
      return parsed !== null && typeof parsed === 'object'
        ? (parsed as { ports?: { api?: unknown } })
        : null
    } catch {
      return null
    }
  }

  private readPackagedRuntimePortsFile(file: string): string | null {
    if (this.deps.runtimePortsRead) return this.deps.runtimePortsRead(file)
    try {
      return fs.readFileSync(file, 'utf-8')
    } catch {
      return null
    }
  }

  private countPackagedRunningInstances(): number {
    const parentUserData = this.userDataDir()
    let names: unknown
    try {
      names = (
        this.deps.packagedInstancesList ??
        ((dir: string) => fs.readdirSync(path.join(dir, 'instances')))
      )(parentUserData)
    } catch {
      return 1
    }
    if (!Array.isArray(names)) return 1
    const used = this.snapshotPorts()
    const seen = new Set<number>()
    for (const name of names) {
      if (typeof name !== 'string' || name.length === 0) continue
      const raw = this.readPackagedRuntimePortsFile(packagedRuntimePortsPath(parentUserData, name))
      if (!raw) continue
      try {
        const parsed: unknown = JSON.parse(raw)
        const api = (parsed as { ports?: { api?: unknown } } | null)?.ports?.api
        if (typeof api === 'number' && used.has(api)) seen.add(api)
      } catch {
        /* 半写/损坏 → 跳过 */
      }
    }
    return seen.size + 1
  }

  private appendPackagedLaunchLog(file: string, line: string): void {
    try {
      const append =
        this.deps.packagedLogAppend ??
        ((target: string, content: string) => {
          fs.mkdirSync(path.dirname(target), { recursive: true })
          fs.appendFileSync(target, content, 'utf-8')
        })
      append(file, line)
    } catch (error) {
      const msg = error instanceof Error ? error.message : String(error)
      logger.warn('打包多开实例日志追加失败（fail-open）', { file, error: msg })
    }
  }

  private isPackagedMode(): boolean {
    if (this.deps.isPackaged) return this.deps.isPackaged()
    const env = process.env
    if ((env.EUREKA_IS_PACKAGED ?? '').trim() === '1' || (env.EUREKA_PACKAGED ?? '').trim() === '1') {
      return true
    }
    return Boolean((app as unknown as { isPackaged?: boolean } | undefined)?.isPackaged)
  }

  private assertSupportedInPackaged(action: string, mode: EurekaSpawnMode): void {
    if (!this.isPackagedMode()) return
    if (mode === 'regular' || mode === 'self-iteration') return
    throw new EurekaSpawnError(
      'EUREKA_SPAWN_UNSUPPORTED_PACKAGED',
      `打包态仅支持 mode=regular 与 mode=self-iteration（收到 ${String(mode)}）（${action}）：不 spawn start_dev.py、不读 test_reports`
    )
  }

  private rejectPackagedUnsupported(action: string, reason: string): never {
    throw new EurekaSpawnError(
      'EUREKA_SPAWN_UNSUPPORTED_PACKAGED',
      `打包态不支持该请求：${reason}（${action}）：不 spawn start_dev.py、不读 test_reports`
    )
  }

  private root(): string {
    return (this.deps.projectRoot ?? getProjectRoot)()
  }

  private python(): string {
    return (this.deps.pythonCmd ?? (() => process.env.PYTHON || 'python'))()
  }

  private executablePath(): string {
    return (this.deps.execPath ?? (() => process.execPath))()
  }

  /** R8-2c：shared 共享核口（dev-default 实际核口运行时权威；缺省解析在 portSpectrum）。 */
  private sharedKernelPort(): number {
    return (this.deps.sharedKernelPort ?? resolveSharedKernelPort)()
  }

  private logFileFor(tag: string): string {
    return path.join(this.root(), 'runtime', `start_dev_${tag}.log`)
  }

  private seedOps(): EurekaSeedFileOps {
    return this.deps.seedOps ?? realSeedOps
  }

  private userDataDir(): string {
    return (this.deps.userDataDir ?? (() => app.getPath('userData')))()
  }

  /** 当前实例显式态（入口回显；不读 runtime_ports.ports.api）。 */
  getInstanceInfo(): EurekaInstanceInfo {
    return {
      instanceTag: instanceTag(),
      mode: isSelfIteration() ? 'self-iteration' : 'dev',
      spectrumOffset: getOffset(),
      pid: process.pid,
      ports: {
        vite: resolvePort('vite'),
        // U-4b（R8-2b）+ R8-2c：shared 非基线实例核口显示共享核口（优先 dev-default 实际核口，
        // 运行时权威；未漂移时即 base）；基线/自迭代维持 resolvePort。
        kernel: !isSelfIteration() && getOffset() !== 0 ? this.sharedKernelPort() : resolvePort('kernel'),
        bridge: resolveBridgeActualPort()
      }
    }
  }

  /** 预览（不拉起）：选 offset + 组装端口谱/日志落点，供二次确认弹层展示。 */
  previewSpawn(mode: EurekaSpawnMode): EurekaSpawnPreview {
    this.assertSupportedInPackaged('previewSpawn', mode)
    const packaged = this.isPackagedMode()
    const selfIteration = mode === 'self-iteration'
    const used = this.snapshotPorts()
    const offset = selfIteration
      ? packaged
        ? selectSelfIterationOffset(used, PACKAGED_SELF_ITERATION_BASES)
        : selectSelfIterationOffset(used)
      : selectNextFreeOffset(used)
    const tag = selfIteration ? `self-iteration-${offset}` : `dev-${offset}`
    if (packaged) {
      return {
        mode,
        offset,
        instanceTag: tag,
        ports: selfIteration
          ? computePackagedSelfIterationPorts(offset)
          : computeRegularPorts(offset, this.sharedKernelPort()),
        logFile: packagedLogFilePath(this.userDataDir(), tag),
        pythonCmd: this.executablePath(),
        runningInstances: this.countRunningInstances(),
        packaged: true
      }
    }
    return {
      mode,
      offset,
      instanceTag: tag,
      ports: selfIteration ? computeSelfIterationPorts(offset) : computeRegularPorts(offset, this.sharedKernelPort()),
      logFile: this.logFileFor(tag),
      pythonCmd: this.python(),
      runningInstances: this.countRunningInstances()
    }
  }

  /**
   * 拉起新实例：regular → `python start_dev.py --no-kill`（浅隔离）；self-iteration →
   * `python start_dev.py --self-iteration --no-kill`（深隔离，E5 填充）。cwd=工程根；
   * detached + windowsHide + stdio ignore + unref——新实例独立于本实例生命周期（关本窗不杀兄弟实例）。
   *
   * F21 R4-B：req.seed 在场且结构合法时，**先于 spawnFn** 将 seed 写入新实例 userData 约定路径
   * （零时序竞态：子进程 leveldb 尚未打开；start_dev.py:304 makedirs exist_ok 不清场）。
   * 写失败 = 显式日志 + 继续 spawn（fail-open 到现状体验：新实例全新引导，不阻断多开主功能）。
   */
  spawnInstance(req: { mode: EurekaSpawnMode; seed?: EurekaConfigSeedPayload }): EurekaSpawnResult {
    this.assertSupportedInPackaged('spawnInstance', req.mode)
    // f26 W4-M1c（C5）：madoka 关闭 ⇒ 多开 / 自迭代实例能力不可达（fail-closed，带理由）。
    if (!readMadokaEnabled()) {
      throw new EurekaSpawnError(
        'EUREKA_SPAWN_MADOKA_INACTIVE',
        `madoka 未生效（chatbox）：${req.mode === 'self-iteration' ? '自迭代实例' : '多开实例'}能力不可达；请先在 UI 拨到 eureka`
      )
    }
    // R8-1a：in-flight 守卫（防连点风暴——OOM 事故直接放行口）。TTL 到期兜底放行（防守卫变死锁）。
    const now = this.now()
    if (this.inFlightSpawn) {
      const ageMs = now - this.inFlightSpawn.startedAt
      if (ageMs <= SPAWN_INFLIGHT_TTL_MS) {
        throw new EurekaSpawnError(
          'EUREKA_SPAWN_IN_PROGRESS',
          `已有实例正在启动（${this.inFlightSpawn.tag}，已等待 ${Math.round(ageMs / 1000)}s）——就绪前禁止再次拉起`
        )
      }
      logger.warn('多开 in-flight 守卫 TTL 到期放行（渲染层未回读就绪/超时）', {
        tag: this.inFlightSpawn.tag,
        ageMs
      })
      this.inFlightSpawn = null
    }
    // spawn 时点重选 offset（预览与确认之间的 TOCTOU 由 --no-kill fail-loud 兜底：端口被占即退出，不清场）
    const packaged = this.isPackagedMode()
    const selfIteration = req.mode === 'self-iteration'
    const used = this.snapshotPorts()
    const offset = selfIteration
      ? packaged
        ? selectSelfIterationOffset(used, PACKAGED_SELF_ITERATION_BASES)
        : selectSelfIterationOffset(used)
      : selectNextFreeOffset(used)
    const tag = selfIteration ? `self-iteration-${offset}` : `dev-${offset}`
    const parentUserData = this.userDataDir()
    const logFile = packaged ? packagedLogFilePath(parentUserData, tag) : this.logFileFor(tag)
    const env = packaged
      ? selfIteration
        ? buildPackagedSelfIterationSpawnEnv({
            offset,
            tag,
            projectRoot: this.root(),
            parentUserData,
            parentEnv: process.env
          })
        : buildPackagedRegularSpawnEnv({
            offset,
            tag,
            projectRoot: this.root(),
            parentUserData,
            parentEnv: process.env,
            sharedKernelPort: this.sharedKernelPort()
          })
      : selfIteration
        ? buildSelfIterationSpawnEnv(selfIterationSuffixOf(offset), this.root(), process.env)
        : buildRegularSpawnEnv(offset, this.root(), process.env)
    const args = packaged
      ? []
      : selfIteration
        ? ['start_dev.py', '--self-iteration', '--no-kill']
        : ['start_dev.py', '--no-kill']
    const executable = packaged ? this.executablePath() : this.python()
    // R4-B：seed 落盘（先于 spawn——见函数头注释）；不勾/无效/写失败 → seedFile=null 显式回退
    let seedFile: string | null = null
    if (req.seed !== undefined) {
      if (isValidSeedPayload(req.seed)) {
        seedFile = packaged
          ? packagedSeedPath(parentUserData, tag)
          : instanceSeedPath(req.mode, offset, this.root())
        try {
          this.seedOps().writeSeed(seedFile, JSON.stringify(req.seed))
          logger.info('配置 seed 已落盘（新实例首启导入后即删）', { seedFile, tag })
        } catch (error) {
          const msg = error instanceof Error ? error.message : String(error)
          logger.error('配置 seed 落盘失败（fail-open：新实例全新引导）', { seedFile, error: msg })
          seedFile = null
        }
      } else {
        logger.error('配置 seed 结构非法，拒绝落盘（schemaVersion/llm.providers 校验未过）', { tag })
      }
    }
    const spawnFn =
      this.deps.spawnChild ??
      ((python: string, args: string[], opts: EurekaSpawnOptions) =>
        spawn(python, args, opts as Parameters<typeof spawn>[2]))
    let child: ChildProcess
    try {
      child = spawnFn(executable, args, {
        cwd: this.root(),
        env: env as NodeJS.ProcessEnv,
        windowsHide: true,
        detached: true,
        stdio: 'ignore'
      })
    } catch (error) {
      const msg = error instanceof Error ? error.message : String(error)
      logger.error('多开实例 spawn 异常', { offset, error: msg })
      throw new EurekaSpawnError('EUREKA_SPAWN_SPAWN_FAILED', `spawn 异常：${msg}`)
    }
    if (child.pid === undefined || child.pid === null) {
      // 常见因 = python 不在 PATH（spawn 即败，error 事件随后也会落日志）；不静默假成功
      logger.error('多开实例 spawn 失败（无 pid）', { offset, python: executable })
      throw new EurekaSpawnError(
        'EUREKA_SPAWN_SPAWN_FAILED',
        packaged
          ? `spawn 未获得 pid（execPath 不可用？execPath=${executable}）`
          : `spawn 未获得 pid（python 不可用？python=${this.python()}）`
      )
    }
    child.unref?.()
    this.children.set(offset, child)
    // R8-1a：登记 in-flight（awaitReady 就绪/超时清除；exit/error 先标记失败信号供快路径读取）
    const entry: InFlightSpawn = { tag, offset, mode: req.mode, child, startedAt: now, exited: null }
    this.inFlightSpawn = entry
    child.on?.('exit', (code) => {
      logger.info('多开实例退出', { offset, tag, code })
      if (this.children.get(offset) === child) this.children.delete(offset)
      if (this.inFlightSpawn === entry) entry.exited = { code: code ?? null }
    })
    child.on?.('error', (error) => {
      logger.error('多开实例进程错误', { offset, tag, error: error.message })
      if (this.children.get(offset) === child) this.children.delete(offset)
      if (this.inFlightSpawn === entry) entry.exited = { code: null }
    })
    if (packaged) {
      this.appendPackagedLaunchLog(
        logFile,
        JSON.stringify({
          tag,
          offset,
          pid: child.pid,
          at: new Date(this.now()).toISOString()
        }) + '\n'
      )
    }
    logger.info('多开实例已 spawn', { offset, tag, pid: child.pid, logFile })
    return {
      mode: req.mode,
      offset,
      instanceTag: tag,
      ports: selfIteration
        ? packaged
          ? computePackagedSelfIterationPorts(offset)
          : computeSelfIterationPorts(offset)
        : computeRegularPorts(offset, this.sharedKernelPort()),
      logFile,
      pythonCmd: executable,
      pid: child.pid,
      seedFile,
      runningInstances: this.countRunningInstances(),
      ...(packaged ? { packaged: true } : {})
    }
  }

  /**
   * R8-1b：等待实例就绪（三段式反馈的判定面）——轮询 `runtime_ports_<tag>.json` 出现
   * **且** vite/api 口 LISTENING；prebuilt chatbox 以 `start_dev_state.json` 新鲜
   * `phase=chatbox_ready`（status ready/degraded）判 ready、新鲜 failed 快速 failed；
   * 子进程提前退出 → failed 快路径；超时（默认 180s）→ timeout。
   *
   * 语义纪律：本方法只回答「就绪 / 未就绪（超时/失败）」——渲染层据此报三段式 toast，
   * **不得**以 spawn IPC 返回冒充「已拉起」（人类 2026-10-07 活测「点开没有正确形成新实例」）。
   * 终态（含 timeout）一律清除 in-flight 守卫（用户可重试；实例进程继续运行不受影响）。
   *
   * 幂等/无副作用：不 spawn/kill 任何进程；只读文件 + netstat 快照。
   */
  async awaitReady(req: { instanceTag: string; timeoutMs?: number }): Promise<EurekaAwaitReadyResult> {
    const tag = req.instanceTag
    const timeoutMs = req.timeoutMs ?? AWAIT_READY_TIMEOUT_MS
    const pollMs = this.deps.awaitReadyPollMs ?? AWAIT_READY_POLL_MS
    if (this.isPackagedMode()) {
      const regularOffset = parsePackagedRegularTag(tag)
      const siOffset = parsePackagedSelfIterationTag(tag)
      if (regularOffset === null && siOffset === null) {
        this.rejectPackagedUnsupported(
          'awaitReady',
          `awaitReady 仅接受 dev-<offset>（offset>0）或 self-iteration-<offset>（offset≥${SELF_ITERATION_OFFSET_BASE}）实例 tag（收到 ${tag}）`
        )
      }
      return this.awaitReadyPackaged(tag, timeoutMs, pollMs)
    }
    const startedAt = this.now()
    const entry = this.inFlightSpawn && this.inFlightSpawn.tag === tag ? this.inFlightSpawn : null
    // R8-1c（收尾批 F1）：entry=null（后置调用，如实例页/探针）时由 tag/offset 推导期望口兜底——
    // runtime_ports.ports.api 为期望值语义且会被回填 null（演示 §4 M7：缺兜底 = 恒 timeout）。
    const expected = entry
      ? entry.mode === 'self-iteration'
        ? computeSelfIterationPorts(entry.offset)
        : computeRegularPorts(entry.offset)
      : expectedPortsFromTag(tag)
    const logFile = this.logFileFor(tag)
    const done = (
      status: EurekaReadyStatus,
      readyPorts: { vite?: number; api?: number } | null,
      error: string | null
    ): EurekaAwaitReadyResult => {
      if (this.inFlightSpawn?.tag === tag) this.inFlightSpawn = null
      return { status, instanceTag: tag, readyPorts, error, logFile, waitedMs: this.now() - startedAt }
    }

    for (;;) {
      // 失败快路径：子进程已退出（端口冲突 fail-loud exit 1 / 构建崩溃）——不等满超时
      if (entry?.exited) {
        return done('failed', null, `子进程已退出（exit=${entry.exited.code ?? 'signal/error'}）——见日志`)
      }
      // 2026-12-15：prebuilt chatbox 就绪真相源 = start_dev_state.json（无 vite dev server，
      // runtime_ports 仅 api；旧判据恒 timeout）。新鲜度闸门防旧 chatbox_ready 残留误判；
      // 未匹配（陈旧/损坏/缺席/中间 phase）回落既有 runtime_ports + vite/api LISTENING 判据。
      const stateSnap = this.readStartDevState(tag)
      if (stateSnap && isStartDevStateFresh(stateSnap.mtimeMs, entry ? entry.startedAt : null)) {
        const state = parseStartDevState(stateSnap.raw)
        if (state) {
          if (state.status === 'failed') {
            return done(
              'failed',
              null,
              `start_dev_state 报告启动失败（phase=${state.phase ?? 'unknown'}）：${state.error ?? '未提供错误信息'}——见日志`
            )
          }
          if (state.phase === 'chatbox_ready' && (state.status === 'ready' || state.status === 'degraded')) {
            return done('ready', null, null)
          }
        }
      }
      const snapshot = this.readRuntimePorts(tag)
      if (snapshot) {
        const vite =
          typeof snapshot.ports?.vite === 'number' ? (snapshot.ports.vite as number) : (expected?.vite ?? null)
        const api = typeof snapshot.ports?.api === 'number' ? (snapshot.ports.api as number) : (expected?.api ?? null)
        if (vite !== null && api !== null) {
          const used = this.snapshotPorts()
          if (used.has(vite) && used.has(api)) {
            return done('ready', { vite, api }, null)
          }
        }
      }
      if (this.now() - startedAt >= timeoutMs) {
        return done(
          'timeout',
          null,
          `等待就绪超时（${Math.round(timeoutMs / 1000)}s）——实例可能仍在构建，或启动失败，见日志`
        )
      }
      await this.sleep(pollMs)
    }
  }

  private async awaitReadyPackaged(
    tag: string,
    timeoutMs: number,
    pollMs: number
  ): Promise<EurekaAwaitReadyResult> {
    const startedAt = this.now()
    const entry = this.inFlightSpawn && this.inFlightSpawn.tag === tag ? this.inFlightSpawn : null
    const logFile = packagedLogFilePath(this.userDataDir(), tag)
    const done = (
      status: EurekaReadyStatus,
      readyPorts: { vite?: number; api?: number } | null,
      error: string | null
    ): EurekaAwaitReadyResult => {
      if (this.inFlightSpawn?.tag === tag) this.inFlightSpawn = null
      return { status, instanceTag: tag, readyPorts, error, logFile, waitedMs: this.now() - startedAt }
    }
    for (;;) {
      if (entry?.exited) {
        return done(
          'failed',
          null,
          `子进程已退出（exit=${entry.exited.code ?? 'signal/error'}）——请查看新实例日志/窗口（${logFile}）`
        )
      }
      const snapshot = this.readPackagedRuntimePorts(tag)
      if (snapshot) {
        const api = snapshot.ports?.api
        if (typeof api === 'number') {
          const used = this.snapshotPorts()
          if (used.has(api)) {
            return done('ready', { api }, null)
          }
        }
      }
      if (this.now() - startedAt >= timeoutMs) {
        return done(
          'timeout',
          null,
          `等待就绪超时（${Math.round(timeoutMs / 1000)}s）——实例可能仍在启动，或启动失败，请查看新实例日志/窗口（${logFile}）`
        )
      }
      await this.sleep(pollMs)
    }
  }

  /**
   * F21 R4-B：一次性读取本实例 userData 下的配置 seed（单向播种的导入面）。
   *
   * 语义：文件存在 ⇒ **读后即删**（无论解析成败——单向一次性；损坏/版本不符 = discarded +
   * 已删，fail-safe 全新引导）；文件不存在 ⇒ absent（全新引导现状，不炸）。
   * 渲染层首启经 EurekaInstance_ReadSeed 调用；应用失败亦无残留（删除发生在主进程侧）。
   */
  readConfigSeedOnce(): EurekaSeedReadResult {
    const file = path.join(this.userDataDir(), EUREKA_CONFIG_SEED_FILENAME)
    const raw = this.seedOps().read(file)
    if (raw === null) {
      return { status: 'absent', seed: null }
    }
    this.seedOps().remove(file)
    const seed = parseSeedPayload(raw)
    if (seed === null) {
      logger.error('配置 seed 损坏或版本不符，已删除（fail-safe 全新引导）', { file })
      return { status: 'discarded', seed: null }
    }
    logger.info('配置 seed 已读取并删除（单向一次性导入）', { file })
    return { status: 'imported', seed }
  }

  /** 内部 IPC 五通道（仿 ApiServerService.registerIpcHandlers 范式；信封失败不静默）。 */
  registerIpcHandlers(): void {
    ipcMain.handle(IpcChannel.EurekaInstance_GetInfo, (): EurekaInstanceInfo => this.getInstanceInfo())
    ipcMain.handle(
      IpcChannel.EurekaInstance_PreviewSpawn,
      (_e, req: { mode?: EurekaSpawnMode } | undefined): EurekaIpcEnvelope<EurekaSpawnPreview> => {
        try {
          return { success: true, data: this.previewSpawn(req?.mode ?? 'regular') }
        } catch (error) {
          return envelopeError(error)
        }
      }
    )
    ipcMain.handle(
      IpcChannel.EurekaInstance_Spawn,
      (
        _e,
        req: { mode?: EurekaSpawnMode; seed?: EurekaConfigSeedPayload } | undefined
      ): EurekaIpcEnvelope<EurekaSpawnResult> => {
        try {
          return { success: true, data: this.spawnInstance({ mode: req?.mode ?? 'regular', seed: req?.seed }) }
        } catch (error) {
          return envelopeError(error)
        }
      }
    )
    // F21 R4-B：seed 一次性读取（读后即删）；缺失/损坏 = 显式状态而非失败信封（fail-safe 不炸）
    ipcMain.handle(IpcChannel.EurekaInstance_ReadSeed, (): EurekaIpcEnvelope<EurekaSeedReadResult> => {
      try {
        return { success: true, data: this.readConfigSeedOnce() }
      } catch (error) {
        return envelopeError(error)
      }
    })
    // R8-1b：就绪判定（异步轮询——渲染层三段式 toast 的唯一就绪真相源；未就绪不得报「已拉起」）
    ipcMain.handle(
      IpcChannel.EurekaInstance_AwaitReady,
      async (
        _e,
        req: { instanceTag?: string; timeoutMs?: number } | undefined
      ): Promise<EurekaIpcEnvelope<EurekaAwaitReadyResult>> => {
        try {
          return {
            success: true,
            data: await this.awaitReady({ instanceTag: req?.instanceTag ?? '', timeoutMs: req?.timeoutMs })
          }
        } catch (error) {
          return envelopeError(error)
        }
      }
    )
  }

  // E5 填充（2026-10-05）：assertModeImplemented 占位已移除——regular 与 self-iteration 两分支
  // 均已实现；EUREKA_SPAWN_MODE_NOT_IMPLEMENTED 错误码保留在联合类型中（占位期历史 + 未知
  // mode 扩展时的保留位），不再有触发路径。
}

function envelopeError(error: unknown): { success: false; error: string; code?: string } {
  const msg =
    error instanceof EurekaSpawnError
      ? `${error.code}：${error.message}`
      : error instanceof Error
        ? error.message
        : String(error)
  logger.error('多开 IPC 失败', { error: msg })
  return error instanceof EurekaSpawnError
    ? { success: false, error: msg, code: error.code }
    : { success: false, error: msg }
}

export const eurekaInstanceLauncher = new EurekaInstanceLauncher()

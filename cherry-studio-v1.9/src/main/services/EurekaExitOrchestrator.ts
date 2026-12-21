/**
 * f48 C2 · EurekaExitOrchestrator —— 退出作用域决策 + 精确 kill 编排 + 证据日志。
 *
 * 核心 = **纯决策 + 可注入执行**：
 * - 决策树对 `census()`（C1）输出做判定，产出 `ExitPlan`（scope / killShared / targets / blockedReasons /
 *   toctou 标志），不自行触碰任何真实进程。
 * - 执行经 `ExitExecutionDeps.run` 注入 runner；TOCTOU 二次复核经 `rerunCensus` 注入。
 * - **禁止按进程名 kill**：target 只允许「精确 PID（`pids`）」或「既有 `--stop` 入口（带 args）」；
 *   构建与执行两处均有 `assertNoNameKill` 守卫。
 * - **失效安全优先（H1）**：`hasUnverifiable || self∉alive || candidateSetIncomplete` 任一成立 →
 *   一律判 multi、`killShared=false`、共享面不入 kill 集、记 blocked/当前不可判定；
 *   **禁止仅凭 aliveCount==1 判单实例**。
 * - shared + 唯一实例（C1 四条件 AND）→ 本实例栈全清 + 共享面按「实际使用」清理；
 *   共享面 kill 前 `toctouRecheckRequired=true`。
 * - SI(full) → 独占组件全停（ownership 门控：unverifiable / 非 owned → 该组件 blocked 不杀），
 *   共享面概念不触碰。
 * - multi → 只杀本实例自有，**共享面入 kill 集是不可能**（显式抛错守卫，J2）。
 * - opencode 4096 共享核无 standalone `--stop`：需注入 `disposeOwned` 能力，缺则 4096 路径
 *   **BLOCKED**，绝不用按名兜底（J1）。
 *
 * 变更档：.eureka/.anchors/specs/f48-gui-tray-lifecycle（C2 / FC6/7/8/13/14 / topology §六(d)(a)）。
 */
import type { CensusResult, Isolation } from './EurekaInstanceCensus'

export type ExitScope = 'single' | 'multi'

export interface StartDevEntry {
  /** `start_dev.py` 入口（或缺省命令名）。 */
  entry: string
  /** 附属前置参数（如解释器/模块前缀），排在最前；本编排固定追加 `--stop --exclude-pid <selfPid>`。 */
  baseArgs?: string[]
}

export interface KernelSurfaceSpec {
  /** 是否「实际使用」（J4）：未使用 → 不进 kill 集。缺省 false（保守不杀）。 */
  used?: boolean
  /** 共享核后端：prokaryon(23336) 有 standalone --stop；opencode(4096) 需 disposeOwned 能力。 */
  backend?: 'prokaryon' | 'opencode'
  /** opencode 4096 的精确停止能力（provider disposeOwned）是否可用；缺省 false → BLOCKED。 */
  disposeOwnedAvailable?: boolean
  /** 既有 `--stop` 入口的额外参数（如 --lease / --guard-path / --lock）。 */
  stopArgs?: string[]
  /**
   * 精确 stop 入口定位不可核实（sidecar/guard-path/pidfile 缺失）：used 但无安全停止入口 →
   * 记 blocked、**不**入 kill 集（禁静默留孤儿、禁按名兜底，J1/J2/§六(d)）。
   */
  stopUnavailable?: boolean
  /** `stopUnavailable` 时的 blocked 说明（缺省由编排生成）。 */
  blockedReason?: string
}

export interface SurfaceSpec {
  /** 是否「实际使用」：未使用 → 不进 kill 集。缺省 false。 */
  used?: boolean
  /** 既有 `--stop` 入口的额外参数（如 --guard-path / --pidfile）。 */
  stopArgs?: string[]
  /** 同 `KernelSurfaceSpec.stopUnavailable`：定位不可核实 → blocked、不杀、不按名兜底。 */
  stopUnavailable?: boolean
  /** `stopUnavailable` 时的 blocked 说明。 */
  blockedReason?: string
}

export interface ExitSurfacesInput {
  kernel?: KernelSurfaceSpec
  bridge?: SurfaceSpec
  /** f34 guardian / HSG / AEP（经 f34_eureka_guard_standalone --stop --pidfile）。 */
  guardian?: SurfaceSpec
}

export interface ExitPlanInput {
  /** C1 census 结果（决策唯一依据）。 */
  census: CensusResult
  /** 本实例 Electron 壳进程 PID（`--exclude-pid` 精确排除，避免连带自灭）。 */
  selfPid: number
  /** `start_dev` 入口描述。 */
  startDev?: StartDevEntry
  /** 共享 / 独占面入口参数（按实际使用）。 */
  surfaces?: ExitSurfacesInput
}

export type ExitTargetKind =
  | 'instance'
  | 'exclusive-kernel'
  | 'exclusive-bridge'
  | 'exclusive-guardian'
  | 'shared-kernel'
  | 'shared-bridge'
  | 'shared-guardian'

export interface ExitTarget {
  kind: ExitTargetKind
  /** 既有入口（命令 / 模块）名称；不得是「按名 kill」形态。 */
  entry: string
  args: string[]
  /** 精确 PID（如本实例壳 PID）；不做按名匹配。 */
  pids?: number[]
  /** 是否共享面 target：multi / fail-safe 下绝不允许出现。 */
  shared: boolean
  reason: string
}

export interface ExitPlan {
  scope: ExitScope
  isolation: Isolation
  /** 决策是否允许触碰共享面（仅 single + shared + 未失效安全时为 true）。 */
  killShared: boolean
  failSafe: boolean
  failSafeReasons: string[]
  targets: ExitTarget[]
  blockedReasons: string[]
  /** 共享面 kill 前是否必须 TOCTOU 二次复核（存在共享 target 即 true）。 */
  toctouRecheckRequired: boolean
  selfPid: number
  selfTag: string | null
  warnings: string[]
}

/** 既有入口名（集中单点，避免散落硬编码）。 */
export const EXIT_ENTRY = {
  startDev: 'start_dev.py',
  kernel: 'u0_kernel_standalone',
  bridge: 'u0_bridge_standalone',
  guardian: 'f34_eureka_guard_standalone',
  disposeOwned: 'opencode-dispose-owned'
} as const

/** 按名 kill 形态（J1 / FC13 静态审计口径）。命中即视为违规。 */
export const NAME_KILL_PATTERNS: ReadonlyArray<{ name: string; pattern: RegExp }> = [
  { name: 'taskkill /IM', pattern: /taskkill[^\n]*\/im\b/i },
  { name: 'Stop-Process -Name', pattern: /stop-process[^\n]*-name\b/i },
  { name: 'pkill -f', pattern: /pkill[^\n]*-f\b/i },
  { name: 'wmic process where name=', pattern: /wmic[^\n]*process[^\n]*where[^\n]*name\s*=/i },
  { name: 'Get-Process | Stop-Process', pattern: /get-process[^\n]*\|[^\n]*stop-process/i },
  { name: 'psutil name==', pattern: /psutil[^\n]*name\s*==/i },
  { name: 'killall', pattern: /killall\b/i }
]

/** 返回命中的按名 kill 违规描述；无命中返回 null。 */
export function findNameKillViolation(target: Pick<ExitTarget, 'entry' | 'args'>): string | null {
  const text = [target.entry, ...(target.args ?? [])].join(' ')
  for (const { name, pattern } of NAME_KILL_PATTERNS) {
    if (pattern.test(text)) return `按名 kill 形态命中「${name}」：${text}`
  }
  return null
}

/** 守卫：任一 target 命中按名 kill 形态即抛错（构建 / 执行两处复用）。 */
export function assertNoNameKill(targets: readonly ExitTarget[]): void {
  for (const target of targets) {
    const violation = findNameKillViolation(target)
    if (violation) throw new Error(violation)
  }
}

/** 失效安全四条件之三（scope/selfIsOnly 之外的独立诊断标志）。 */
function computeFailSafe(census: CensusResult): string[] {
  const reasons: string[] = []
  if (census.hasUnverifiable) reasons.push('hasUnverifiable=true（存在归属/存活不可核实候选）')
  if (!census.selfInAlive) reasons.push('self∉alive（本实例壳进程未判 alive）')
  if (!census.candidateSetComplete) reasons.push('candidateSetIncomplete=true（候选集枚举不完整）')
  return reasons
}

function addExclusive(
  targets: ExitTarget[],
  blockedReasons: string[],
  kind: ExitTargetKind,
  ownership: CensusResult['ownership']['kernel'],
  spec: SurfaceSpec | KernelSurfaceSpec | undefined,
  defaultArgs: string[]
): void {
  if (ownership === 'owned') {
    if (spec?.stopUnavailable) {
      blockedReasons.push(
        spec.blockedReason ?? `SI 独占组件 ${kind}：精确 stop 定位不可核实 → blocked 不杀（禁静默留孤儿/禁按名兜底）`
      )
      return
    }
    targets.push({
      kind,
      entry: kind === 'exclusive-kernel' ? EXIT_ENTRY.kernel : kind === 'exclusive-bridge' ? EXIT_ENTRY.bridge : EXIT_ENTRY.guardian,
      args: spec?.stopArgs ?? defaultArgs,
      shared: false,
      reason: `SI 独占组件 ${kind}：既有 --stop 精确入口（ownership=owned）`
    })
    return
  }
  if (ownership === 'unverifiable') {
    blockedReasons.push(`SI 独占组件 ${kind} ownership=unverifiable → blocked 不杀（fail-safe）`)
    return
  }
  // shared / 其他：SI 下不应出现，保守不杀。
  blockedReasons.push(`SI 独占组件 ${kind} ownership=${ownership}（非 owned）→ conservatively blocked 不杀`)
}

/**
 * 决策：census (+ 使用/入口注入) → `ExitPlan`。
 *
 * 优先级：FAIL-SAFE 优先 → SI(full) → shared(single/multi)。
 * 任一 target 含按名 kill 形态即抛错；multi 计划含共享面 target 即抛错（J2 不可能性守卫）。
 */
export function buildExitPlan(input: ExitPlanInput): ExitPlan {
  const { census, selfPid } = input
  if (!Number.isInteger(selfPid) || selfPid <= 0) {
    throw new Error(`selfPid 非法：${String(selfPid)}（必须为正整数精确 PID）`)
  }
  const surfaces = input.surfaces ?? {}
  const startDev: StartDevEntry = input.startDev ?? { entry: EXIT_ENTRY.startDev }
  const warnings = [...(census.warnings ?? [])]
  const blockedReasons: string[] = []
  const targets: ExitTarget[] = []

  const failSafeReasons = computeFailSafe(census)
  const failSafe = failSafeReasons.length > 0
  const singleOk = !failSafe && census.scope === 'single' && census.selfIsOnly
  const scope: ExitScope = singleOk ? 'single' : 'multi'

  // 4) 本实例自有栈一律 `start_dev --stop --exclude-pid <selfPid>`（精确 PID / 既有入口）。
  targets.push({
    kind: 'instance',
    entry: startDev.entry,
    args: [...(startDev.baseArgs ?? []), '--stop', '--exclude-pid', String(selfPid)],
    pids: [selfPid],
    shared: false,
    reason: '本实例自有栈：start_dev --stop --exclude-pid <selfPid>（精确 PID，排除发起退出的 Electron）'
  })

  let killShared = false
  let toctouRecheckRequired = false

  if (failSafe) {
    // 失效安全优先：视作 multi，只杀本实例自有，绝不动共享面 / 独占面（保守）。
    blockedReasons.push(...failSafeReasons)
    blockedReasons.push('失效安全：归属/存活不可核实 → 判 multi，绝不杀共享核/桥/guardian/AEP（J2/H1）')
  } else if (census.isolation === 'full') {
    // SI(full)：独占组件全停，ownership 门控；共享面概念不触碰。
    addExclusive(targets, blockedReasons, 'exclusive-kernel', census.ownership.kernel, surfaces.kernel, ['--stop'])
    addExclusive(targets, blockedReasons, 'exclusive-bridge', census.ownership.bridge, surfaces.bridge, ['--stop'])
    addExclusive(targets, blockedReasons, 'exclusive-guardian', census.ownership.hsg, surfaces.guardian, ['--stop'])
  } else if (scope === 'single') {
    // shared + 唯一实例（四条件 AND）→ 共享面按「实际使用」清理。
    killShared = true
    const kernel = surfaces.kernel
    if (kernel?.used) {
      if (kernel.backend === 'opencode') {
        if (kernel.disposeOwnedAvailable) {
          targets.push({
            kind: 'shared-kernel',
            entry: EXIT_ENTRY.disposeOwned,
            args: [],
            shared: true,
            reason: '共享核 opencode(4096)：注入 disposeOwned 精确停止（无 standalone --stop）'
          })
        } else {
          blockedReasons.push(
            '共享核 opencode(4096) 无 standalone --stop 且缺 disposeOwned 精确停止能力 → 该路径 BLOCKED；禁止按名兜底（J1）'
          )
        }
      } else {
        if (kernel.stopUnavailable) {
          blockedReasons.push(
            kernel.blockedReason ??
              '共享核 prokaryon(23336) 精确 stop 定位不可核实 → BLOCKED（不杀、不按名兜底）'
          )
        } else {
          targets.push({
            kind: 'shared-kernel',
            entry: EXIT_ENTRY.kernel,
            args: kernel.stopArgs ?? ['--stop'],
            shared: true,
            reason: '共享核 prokaryon(23336)：u0_kernel_standalone --stop（沿用 lease/guard-path/lock env）'
          })
        }
      }
    }
    if (surfaces.bridge?.used) {
      if (surfaces.bridge.stopUnavailable) {
        blockedReasons.push(
          surfaces.bridge.blockedReason ??
            '共享桥(8770) guard-path 不可核实 → BLOCKED（不杀、不按名兜底）'
        )
      } else {
        targets.push({
          kind: 'shared-bridge',
          entry: EXIT_ENTRY.bridge,
          args: surfaces.bridge.stopArgs ?? ['--stop'],
          shared: true,
          reason: '共享桥(8770)：u0_bridge_standalone --stop --guard-path'
        })
      }
    }
    if (surfaces.guardian?.used) {
      if (surfaces.guardian.stopUnavailable) {
        blockedReasons.push(
          surfaces.guardian.blockedReason ??
            'f34 guardian/HSG/AEP pidfile 不可核实 → BLOCKED（不杀、不按名兜底）'
        )
      } else {
        targets.push({
          kind: 'shared-guardian',
          entry: EXIT_ENTRY.guardian,
          args: surfaces.guardian.stopArgs ?? ['--stop'],
          shared: true,
          reason: 'f34 guardian/HSG/AEP：f34_eureka_guard_standalone --stop --pidfile'
        })
      }
    }
    toctouRecheckRequired = targets.some((t) => t.shared)
  } else {
    // multi：只杀本实例自有，绝不触碰共享面（J2）。
    blockedReasons.push('multi：仅杀本实例自有，绝不触碰共享核/桥/guardian/AEP（J2）')
  }

  // 守卫一：禁止按名 kill。
  assertNoNameKill(targets)
  // 守卫二：共享面在 multi 下入 kill 集必须不可能。
  if (scope === 'multi' && targets.some((t) => t.shared)) {
    throw new Error('invariant violated：multi 计划含共享面 target（J2/H1 失效安全被破坏）')
  }

  return {
    scope,
    isolation: census.isolation,
    killShared,
    failSafe,
    failSafeReasons,
    targets,
    blockedReasons,
    toctouRecheckRequired,
    selfPid,
    selfTag: census.selfTag ?? null,
    warnings
  }
}

// ---------------------------------------------------------------------------
// 执行（可注入 runner / rerunCensus；测试绝不真杀）
// ---------------------------------------------------------------------------

export interface TargetRunResult {
  ok: boolean
  exitCode?: number | null
  detail?: string
}

export interface ExitExecutionDeps {
  /** 执行单个 target（C4 接线为真实 `--stop` / disposeOwned；测试为记录 runner）。 */
  run: (target: ExitTarget) => Promise<TargetRunResult>
  /** TOCTOU 二次复核：census→kill 间重新取快照（缺省 → 共享 kill 直接中止，BLOCKED）。 */
  rerunCensus?: () => Promise<CensusResult> | CensusResult
}

export interface ExitExecutionResult {
  executed: Array<{ target: ExitTarget; result: TargetRunResult }>
  skippedShared: boolean
  blockedReasons: string[]
  toctou: { required: boolean; rechecked: boolean; aborted: boolean; detail?: string }
  /** 已执行 target 全部成功。 */
  ok: boolean
  /** 全量完成（已执行成功 + 无共享 kill 被 TOCTOU 中止）。 */
  complete: boolean
}

function recheckStillSingle(census: CensusResult): boolean {
  return (
    !census.hasUnverifiable &&
    census.selfInAlive &&
    census.candidateSetComplete &&
    census.scope === 'single' &&
    census.selfIsOnly
  )
}

/**
 * 执行 `ExitPlan`：
 * - 共享面 kill 前（`killShared && toctouRecheckRequired`）必须二次 census；不一致 → 中止共享 kill、
 *   重决策（丢弃共享 target）、记 blocked，不沿用旧「单实例」结论。
 * - 按 targets 顺序逐个经注入 runner 执行（tests 用记录 runner，绝不真杀）。
 */
export async function executeExitPlan(plan: ExitPlan, deps: ExitExecutionDeps): Promise<ExitExecutionResult> {
  assertNoNameKill(plan.targets)

  const blockedReasons = [...plan.blockedReasons]
  const toctou: ExitExecutionResult['toctou'] = {
    required: plan.toctouRecheckRequired,
    rechecked: false,
    aborted: false
  }
  let executable = plan.targets
  const hasSharedTarget = plan.targets.some((t) => t.shared)

  if (plan.killShared && plan.toctouRecheckRequired && hasSharedTarget) {
    if (!deps.rerunCensus) {
      toctou.aborted = true
      toctou.detail = 'rerunCensus 未注入'
      blockedReasons.push('TOCTOU 复核能力缺失（rerunCensus 未注入）→ 中止共享 kill、转 multi 重决策、记 blocked')
      executable = plan.targets.filter((t) => !t.shared)
    } else {
      const fresh = await deps.rerunCensus()
      toctou.rechecked = true
      if (!recheckStillSingle(fresh)) {
        toctou.aborted = true
        toctou.detail =
          `二次 census scope=${fresh.scope} selfIsOnly=${fresh.selfIsOnly} ` +
          `hasUnverifiable=${fresh.hasUnverifiable} selfInAlive=${fresh.selfInAlive} ` +
          `candidateSetComplete=${fresh.candidateSetComplete}`
        blockedReasons.push(
          'TOCTOU：census→kill 间二次复核不再满足单实例四条件 → 中止共享 kill、重决策、记 blocked（不沿用旧单实例结论）'
        )
        executable = plan.targets.filter((t) => !t.shared)
      }
    }
  }

  const executed: Array<{ target: ExitTarget; result: TargetRunResult }> = []
  for (const target of executable) {
    const result = await deps.run(target)
    executed.push({ target, result })
  }

  const skippedShared = executable.length < plan.targets.length
  const ok = executed.every((e) => e.result.ok)
  return {
    executed,
    skippedShared,
    blockedReasons,
    toctou,
    ok,
    complete: ok && !skippedShared
  }
}

// ---------------------------------------------------------------------------
// 证据日志（供 C4 MDLT 消费；本波不 live）
// ---------------------------------------------------------------------------

export function formatExitPlanLog(plan: ExitPlan): string {
  const lines = [
    'EurekaExitOrchestrator plan: ' +
      `scope=${plan.scope} isolation=${plan.isolation} killShared=${plan.killShared} ` +
      `failSafe=${plan.failSafe} toctouRecheckRequired=${plan.toctouRecheckRequired} ` +
      `selfPid=${plan.selfPid} selfTag=${plan.selfTag ?? 'null'}`
  ]
  plan.targets.forEach((t, i) => {
    lines.push(
      `  target[${i}] kind=${t.kind} shared=${t.shared} entry=${t.entry} ` +
        `args=${JSON.stringify(t.args)} pids=${JSON.stringify(t.pids ?? [])} reason=${t.reason}`
    )
  })
  plan.blockedReasons.forEach((r, i) => lines.push(`  blocked[${i}] ${r}`))
  plan.warnings.forEach((w, i) => lines.push(`  warn[${i}] ${w}`))
  return lines.join('\n')
}

export function formatExecutionLog(result: ExitExecutionResult): string {
  const lines = [
    `execute: ok=${result.ok} complete=${result.complete} skippedShared=${result.skippedShared} ` +
      `toctou=${JSON.stringify(result.toctou)}`
  ]
  result.executed.forEach((e, i) =>
    lines.push(
      `  ran[${i}] kind=${e.target.kind} ok=${e.result.ok} exit=${e.result.exitCode ?? 'null'} detail=${e.result.detail ?? ''}`
    )
  )
  result.blockedReasons.forEach((r, i) => lines.push(`  blocked[${i}] ${r}`))
  return lines.join('\n')
}

/** 结构化证据（C4 落 result.json / MDLT 消费）。 */
export function buildExitEvidence(plan: ExitPlan, result?: ExitExecutionResult): Record<string, unknown> {
  return {
    scope: plan.scope,
    isolation: plan.isolation,
    killShared: plan.killShared,
    failSafe: plan.failSafe,
    targets: plan.targets.map((t) => ({ kind: t.kind, shared: t.shared, entry: t.entry, args: t.args, pids: t.pids ?? [] })),
    blockedReasons: result ? result.blockedReasons : plan.blockedReasons,
    toctou: result
      ? result.toctou
      : { required: plan.toctouRecheckRequired, rechecked: false, aborted: false }
  }
}

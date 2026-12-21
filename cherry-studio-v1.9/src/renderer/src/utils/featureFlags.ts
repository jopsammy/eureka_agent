/**
 * T9-B.4 UPC 渲染侧 feature flag（fail-open 双轨闸）。
 *
 * 先例登记：settings/featureFlags 既有机制全仓不存在（grep 零命中），
 * 本模块为最小新建（变更档 20260927_模块0_UPC双路接入与rekey.md §二）。
 *
 * 语义：默认 ON；`off` 时 UPC 实时接入全部旁路（身份 FIFO/roleRegistry/
 * rekey-on-bind/块键派生/对账桥一律不生效），行为恒等于现状（A-3c diff=0 判据）。
 * 运行时回滚：localStorage `featureFlag.upcProjection = 'off'`。
 */
let override: boolean | null = null

export function isUpcProjectionEnabled(): boolean {
  if (override !== null) return override
  try {
    if (globalThis.localStorage?.getItem('featureFlag.upcProjection') === 'off') return false
  } catch {
    // localStorage 不可用（极端环境）→ 按默认 ON
  }
  return true
}

/** 测试/运行时回滚用：显式设置开关；传 null 恢复默认解析。 */
export function setUpcProjectionEnabled(value: boolean | null): void {
  override = value
}

// ===========================================================================
// F17 R4（2026-10-06）：超时收敛哨兵 + 帧预算哨兵 + F2 delta 计数强制提交。
// 语义：默认 ON；`off` 时对应机制全部旁路（行为恒等改前现状）——运行时消融/回滚
// 通道（Batch C 消融回红与盘上应急同用）。
// 变更档：.trae/documents/20261006_模块0_F17R4超时收敛与帧预算哨兵.md。
// ===========================================================================

let turnSentinelOverride: boolean | null = null

/** K-d 回合超时收敛哨兵总开关（localStorage `featureFlag.turnSentinel='off'` 关闭）。 */
export function isTurnSentinelEnabled(): boolean {
  if (turnSentinelOverride !== null) return turnSentinelOverride
  try {
    if (globalThis.localStorage?.getItem('featureFlag.turnSentinel') === 'off') return false
  } catch {
    // localStorage 不可用（极端环境）→ 按默认 ON
  }
  return true
}

export function setTurnSentinelEnabled(value: boolean | null): void {
  turnSentinelOverride = value
}

let frameBudgetSentinelOverride: boolean | null = null

/** K-c·F1 帧预算哨兵总开关（localStorage `featureFlag.frameBudgetSentinel='off'` 关闭）。 */
export function isFrameBudgetSentinelEnabled(): boolean {
  if (frameBudgetSentinelOverride !== null) return frameBudgetSentinelOverride
  try {
    if (globalThis.localStorage?.getItem('featureFlag.frameBudgetSentinel') === 'off') return false
  } catch {
    // localStorage 不可用 → 按默认 ON
  }
  return true
}

export function setFrameBudgetSentinelEnabled(value: boolean | null): void {
  frameBudgetSentinelOverride = value
}

let deltaForceCommitOverride: boolean | null = null

/**
 * K-c·F2 delta 计数强制提交开关。
 * F17 R6-B2-P3（2026-10-07）**退役**：显示职责已移交快车道（T-R1 + fastLane）；
 * F2 只余非 lane 路径保底。默认 **OFF（退役态）**；显式回退 =
 * localStorage `featureFlag.deltaForceCommit='on'`（旧世界）；setter 覆盖优先（测试/运行时）。
 */
export function isDeltaForceCommitEnabled(): boolean {
  if (deltaForceCommitOverride !== null) return deltaForceCommitOverride
  try {
    if (globalThis.localStorage?.getItem('featureFlag.deltaForceCommit') === 'on') return true
  } catch {
    // localStorage 不可用 → 退役态（OFF）
  }
  return false
}

export function setDeltaForceCommitEnabled(value: boolean | null): void {
  deltaForceCommitOverride = value
}

// ===========================================================================
// F17 R5（2026-10-06）：断线自愈协调器（M1 连接态消费 + M2 恢复协调器 + M4 断面续接）。
// 语义：默认 ON；`off` 时协调器全旁路（无连接态消费/无恢复 tick/无哨兵前拦截），
// 行为恒等 R4 现状（K-d 失败关闭）——运行时消融/回滚通道（B6 消融回红同用）。
// 变更档：.trae/documents/20261006_模块0_F17R5B2B3断线自愈核心.md。
// ===========================================================================

let connectionRecoveryOverride: boolean | null = null

/** R5 断线自愈协调器总开关（localStorage `featureFlag.connectionRecovery='off'` 关闭）。 */
export function isConnectionRecoveryEnabled(): boolean {
  if (connectionRecoveryOverride !== null) return connectionRecoveryOverride
  try {
    if (globalThis.localStorage?.getItem('featureFlag.connectionRecovery') === 'off') return false
  } catch {
    // localStorage 不可用（极端环境）→ 按默认 ON
  }
  return true
}

export function setConnectionRecoveryEnabled(value: boolean | null): void {
  connectionRecoveryOverride = value
}

// ===========================================================================
// F17 R6（2026-10-07）：clump 治理——突发到达分帧揭示（burst reveal）。
// 语义：默认 ON；`off` 时揭示包装纯透传（行为恒等 R5 现状——H2 塌缩形态保留），
// 与 `deltaForceCommit`（F2）正交组合出四象限消融（live 归因用）。
// 变更档：.trae/documents/20261007_模块0_F17R6分帧揭示与提交调度.md。
// ===========================================================================

let burstRevealOverride: boolean | null = null

/**
 * R6 分帧揭示总开关。
 * F17 R6-B2-P3（2026-10-07）**退役**：与 lane 帧合并功能重叠（残留 = 上游截断单任务
 * 工作量，退役后以长任务面专项验证兜底）。默认 **OFF（退役态）**；显式回退 =
 * localStorage `featureFlag.burstReveal='on'`；setter 覆盖优先（测试/运行时）。
 */
export function isBurstRevealEnabled(): boolean {
  if (burstRevealOverride !== null) return burstRevealOverride
  try {
    if (globalThis.localStorage?.getItem('featureFlag.burstReveal') === 'on') return true
  } catch {
    // localStorage 不可用 → 退役态（OFF）
  }
  return false
}

export function setBurstRevealEnabled(value: boolean | null): void {
  burstRevealOverride = value
}

// ===========================================================================
// F17 R6-St2b（2026-10-07）：渐进 markdown 块边界切分（增量渲染）。
// 语义：默认 ON；`off` 时恒等现状（整段 ReactMarkdown 全量解析每 tick）——
// 运行时消融/回滚通道（消融回红与盘上应急同用）。
// 变更档：.trae/documents/20261007_模块0_F17R6St2b渲染成本攻坚.md。
// ===========================================================================

let segmentedMarkdownOverride: boolean | null = null

/** R6-St2b 分段 markdown 开关（localStorage `featureFlag.segmentedMarkdown='off'` 关闭）。 */
export function isSegmentedMarkdownEnabled(): boolean {
  if (segmentedMarkdownOverride !== null) return segmentedMarkdownOverride
  try {
    if (globalThis.localStorage?.getItem('featureFlag.segmentedMarkdown') === 'off') return false
  } catch {
    // localStorage 不可用 → 按默认 ON
  }
  return true
}

export function setSegmentedMarkdownEnabled(value: boolean | null): void {
  segmentedMarkdownOverride = value
}

// ===========================================================================
// F17 R6-St2c（2026-10-07）：活跃段增量直写（fast tail write）。
// 语义：默认 ON；`off` 时恒等现状（每 tick setState 全量重渲染）——消融/回滚通道。
// 变更档：.trae/documents/20261007_模块0_F17R6St2c骑乘与活跃段攻坚.md。
// ===========================================================================

let fastTailWriteOverride: boolean | null = null

/** R6-St2c 活跃段直写开关（localStorage `featureFlag.fastTailWrite='off'` 关闭）。 */
export function isFastTailWriteEnabled(): boolean {
  if (fastTailWriteOverride !== null) return fastTailWriteOverride
  try {
    if (globalThis.localStorage?.getItem('featureFlag.fastTailWrite') === 'off') return false
  } catch {
    // localStorage 不可用 → 按默认 ON
  }
  return true
}

export function setFastTailWriteEnabled(value: boolean | null): void {
  fastTailWriteOverride = value
}

// ===========================================================================
// F17 R6-B2-P1（2026-10-07）：快车道显示道（双道解耦——显示道直投递）。
// 语义：默认 ON；`off` 时 `fastLane.publish` 恒等旁路 + Markdown 不订阅 +
// 首内容帧 mount 提交不生效 ⇒ 行为恒等现状（单道）。运行时消融/回滚通道。
// 变更档：.trae/documents/20261007_模块0_F17R6B2P1快车道实施.md。
// ===========================================================================

let fastLaneOverride: boolean | null = null

/** R6-B2-P1 快车道显示道开关（localStorage `featureFlag.fastLane='off'` 关闭）。 */
export function isFastLaneEnabled(): boolean {
  if (fastLaneOverride !== null) return fastLaneOverride
  try {
    if (globalThis.localStorage?.getItem('featureFlag.fastLane') === 'off') return false
  } catch {
    // localStorage 不可用（极端环境）→ 按默认 ON
  }
  return true
}

export function setFastLaneEnabled(value: boolean | null): void {
  fastLaneOverride = value
}

/**
 * 模块17 #8 · 会话双态显式徽标（生命周期徽标 + 传输标签，正交展示）。
 *
 * 契约：`.trae/documents/20261212_模块17_波动非死亡_连接韧性架构.md` §七 UI 双态、§二 2.3。
 *
 * 设计要点：
 * - 生命周期徽标**只**来自 run 生命周期（服务端 authoritative）；传输标签**只**来自 TransportHealth。
 * - 传输断开（reconnecting / abnormal / disconnected_confirmed）显示「连接波动/异常/断开…」横幅，
 *   **不得**渲染 failed / dead / 「失败」；恢复后无感续，**无「重来」入口**（红线）。
 * - 「中断（可续）」显式可见；仅当宿主提供 onResume（后端已有续跑入口）时才渲染续跑按钮，
 *   否则只显徽标（不伪造入口）。
 *
 * 纯展示组件：不自行探测、不本地判死、不改写生命周期——全部由入参决定（可被独立复算）。
 */
import styled from 'styled-components'

import {
  computeSessionStatusView,
  type CanonicalSessionAxes,
  type Liveness,
  type SessionLifecycle,
  type SuspendKind,
  type TransportHealth
} from '../domain/sessionStatusView'

export interface SessionStatusStripProps {
  /** legacy/top-level 生命周期；`axes` 在场时由 axes 优先。 */
  lifecycle?: SessionLifecycle
  /** 仅 `interrupted` 有意义：true=可续 / false=不可续 / null/undefined=未知。 */
  resumable?: boolean | null
  /** canonical 三态可续（snake/camel 键兼容；仅 interrupted 有意义）。 */
  terminalResumable?: boolean | null
  terminal_resumable?: boolean | null
  /** 传输轴；`axes` 在场时由 axes.transport 优先。 */
  transport?: TransportHealth
  /**
   * 传输轴是否已取得真实观测（additive；缺省 true）。
   * false = 首屏未观测/读取失败：中性显示「检测中…」，不显示「连接异常」也不伪造「连接正常」。
   */
  transportObserved?: boolean
  /**
   * 四轴 additive：进度子轴（仅 `lifecycle=running` 有意义）。
   * suspended=合法等待（"等待中"）/ stalled=真无进展；越域输入由 compute 保守归 null。
   */
  liveness?: Liveness | null
  /** 四轴 additive：合法等待种类（仅 `liveness=suspended` 有意义；task=同步等子叶）。 */
  suspendKind?: SuspendKind | null
  suspend_kind?: SuspendKind | null
  /**
   * canonical `axes` 快照（`session_state_view` 1.4.0）；在场优先于顶层 6 键。
   * canonical 轴缺失/越域归 null/unknown（不臆造，不压终态）。
   */
  axes?: CanonicalSessionAxes | null
  /** 后端续跑入口；缺省 = 仅显徽标（不伪造「重来/继续」按钮）。 */
  onResume?: () => void
  className?: string
}

export function SessionStatusStrip({
  lifecycle,
  resumable,
  terminalResumable,
  terminal_resumable,
  transport,
  transportObserved,
  liveness,
  suspendKind,
  suspend_kind,
  axes,
  onResume,
  className
}: SessionStatusStripProps) {
  const view = computeSessionStatusView({
    lifecycle,
    resumable,
    terminalResumable,
    terminal_resumable,
    transport,
    transportObserved,
    liveness,
    suspendKind,
    suspend_kind,
    axes
  })
  const showResume = view.canResume && typeof onResume === 'function'
  const terminalResumableAttr =
    view.terminalResumable === null ? 'null' : view.terminalResumable ? 'true' : 'false'
  const transportObservedNow = view.transportObserved
  const transportAttr = transportObservedNow ? view.transportKind : 'pending'
  const transportHealthAttr: TransportHealth | 'pending' = transportObservedNow
    ? view.transportKind
    : 'pending'

  return (
    <Strip
      className={className}
      data-session-status="true"
      data-lifecycle={view.lifecycleKind}
      data-transport={transportAttr}
      data-transport-observed={transportObservedNow ? 'true' : 'false'}
      data-session-liveness={view.livenessKind ?? undefined}
      data-session-suspend-kind={view.suspendKind ?? undefined}
      data-session-terminal-resumable={terminalResumableAttr}
      data-degraded={view.degraded ? 'true' : 'false'}>
      <Badges>
        <LifecycleChip data-session-lifecycle data-terminal={view.lifecycleTerminal ? 'true' : 'false'}>
          生命周期：{view.lifecycleLabel}
        </LifecycleChip>
        <TransportChip data-session-transport data-health={transportHealthAttr}>
          传输：{transportObservedNow ? view.transportLabel : '检测中…'}
        </TransportChip>
        {showResume && (
          <ResumeButton type="button" data-session-resume onClick={onResume}>
            继续
          </ResumeButton>
        )}
      </Badges>
      {view.banner && (
        <Banner role="status" aria-live="polite" data-session-status-banner>
          {view.banner}
        </Banner>
      )}
    </Strip>
  )
}

export default SessionStatusStrip

const Strip = styled.div`
  display: flex;
  flex-direction: column;
  gap: 4px;
  flex-shrink: 0;
  padding: 6px 12px;
  font-size: 12px;
  color: var(--color-text-2, #8a8f99);
`

const Badges = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
`

const LifecycleChip = styled.span<{ 'data-terminal': 'true' | 'false' }>`
  display: inline-flex;
  align-items: center;
  padding: 1px 8px;
  border-radius: 999px;
  border: 1px solid var(--color-border, rgba(128, 128, 128, 0.35));
  color: ${(p) => (p['data-terminal'] === 'true' ? 'var(--color-text-1, #1f2329)' : 'var(--color-text-2, #8a8f99)')};
  background: var(--color-background, transparent);
  white-space: nowrap;
`

const TransportChip = styled.span<{ 'data-health': TransportHealth | 'pending' }>`
  display: inline-flex;
  align-items: center;
  padding: 1px 8px;
  border-radius: 999px;
  border: 1px dashed var(--color-border, rgba(128, 128, 128, 0.35));
  color: ${(p) => {
    if (p['data-health'] === 'normal' || p['data-health'] === 'pending')
      return 'var(--color-text-3, #a0a4ab)'
    // 传输异常为观察性提示，使用中性强调色（非错误红）——「波动≠死亡」。
    return 'var(--color-warning, #d48806)'
  }};
  background: transparent;
  white-space: nowrap;
`

const ResumeButton = styled.button`
  font-size: 12px;
  color: var(--color-primary, #1677ff);
  background: none;
  border: none;
  padding: 0 2px;
  cursor: pointer;

  &:hover {
    text-decoration: underline;
  }
`

const Banner = styled.div`
  position: sticky;
  top: 0;
  z-index: 2;
  padding: 4px 12px;
  border-radius: 6px;
  background: var(--color-background-soft, rgba(212, 136, 6, 0.08));
  border: 0.5px dashed var(--color-border, rgba(128, 128, 128, 0.35));
  color: var(--color-text-2, #8a8f99);
`

/**
 * IDE 面板锁定/可编辑灯牌（F21-R5 灯牌化 · F21 R9-3 落位升级）。
 *
 * 变更文档：.trae/documents/20261006_模块8_锁定状态条精简修复.md（R5 灯牌化）+
 * 20261007_模块8_锁定徽标入标题行.md（R9-3 落位）。
 *
 * R9-3（2026-10-07 人类裁决）：徽标直接放「IDE面板」标题文字右侧内联，
 * 不再独占一整行——本组件原生于 IdeStatusBar（R5 期），落位升级后由
 * IdePanel 头部消费；状态条（IdeStatusBar）不再承载锁态。
 *
 * 语义保持（E8/E9/E17 + R5 全量不变）：
 * - E17 真锁态：idePanelStore.gate（getGateState 首拉 + gate-change 推送）；
 * - 单灯牌（activeRoot 优先）+ 字面短文案「锁定/可编辑/未挂载」；
 *   多 root 全量锁态与 cause 汇总进 title；
 * - fail-closed（source_unavailable）显式「状态未知→已锁定」；
 * - E9 锁即归属：锁定 = agent 所有（琥珀）/ 解锁 = 人类可编辑（绿）。
 */
import { Lock, Unlock } from 'lucide-react'
import { useMemo } from 'react'
import { styled } from 'styled-components'

import { useIdePanelStore } from './idePanelStore'

export function IdeGateBadge() {
  const { gate, roots, activeRoot } = useIdePanelStore()

  // F21-R5 灯牌化（人类裁决 2026-10-06）：锁定状态收敛为**恰好一个**灯牌——
  // activeRoot 优先（无 activeRoot 取首 root）；多 root 全量锁态不再逐条渲染
  // （原 per-root 多条 = 人类观察到的「二重渲染两条一模一样」），汇总进 title。
  const gateEntry = useMemo(() => {
    if (roots.length === 0) return null
    const target = activeRoot && roots.includes(activeRoot) ? activeRoot : roots[0]
    return { root: target, ...(gate[target] ?? { locked: false, reason: null }) }
  }, [gate, roots, activeRoot])

  const lockCause = (reason: { kind: string; sessions?: Array<{ session_id: string; agent: string; status: string }> } | null): string => {
    if (!reason) return ''
    if (reason.kind === 'source_unavailable') return '状态源不可达（fail-closed 已锁定）'
    const sessions = reason.sessions ?? []
    return sessions.map((s) => `${s.agent}:${s.status}`).join(', ')
  }

  // 多 root 全量锁态汇总（title 承载——hover 可见；E17.1「多 root 不串台」语义
  // 由本汇总 + 灯牌 data-root 保留，不随呈现形态收敛而丢失）。
  const allRootsTitle = useMemo(
    () =>
      roots
        .map((root) => {
          const g = gate[root]
          const cause = lockCause(g?.reason ?? null)
          return `${root} — ${g?.locked ? '锁定' : '可编辑'}${cause ? `（${cause}）` : ''}`
        })
        .join('\n'),
    // lockCause 为组件内纯函数（字面文案，无 props/闭包漂移面）
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [gate, roots]
  )

  if (gateEntry === null) {
    return (
      <GateUnknown data-testid="ide-panel-gate-unknown" title="门控：工作区未登记 root">
        未挂载
      </GateUnknown>
    )
  }
  if (gateEntry.locked) {
    return (
      <GateBadge
        data-testid="ide-panel-gate"
        data-root={gateEntry.root}
        data-locked="true"
        data-cause={lockCause(gateEntry.reason)}
        title={`${gateEntry.root} — 锁定${lockCause(gateEntry.reason) ? `（${lockCause(gateEntry.reason)}）` : ''}${roots.length > 1 ? `\n${allRootsTitle}` : ''}`}
        data-variant="locked">
        <Lock size={11} />
        <span>锁定</span>
      </GateBadge>
    )
  }
  return (
    <GateBadge
      data-testid="ide-panel-gate"
      data-root={gateEntry.root}
      data-locked="false"
      title={`${gateEntry.root} — 可编辑${roots.length > 1 ? `\n${allRootsTitle}` : ''}`}
      data-variant="unlocked">
      <Unlock size={11} />
      <span>可编辑</span>
    </GateBadge>
  )
}

/**
 * F21-R5 锁定灯牌（人类裁决 2026-10-06）：icon + 短字胶囊，单行不换行——
 * 不常驻渲染 cause 文本（进 title）。R9-3 落位升级：克制尺寸保持不变
 * （11px 字 / 1px 6px 胶囊），头部内联语境下无需再缩。
 * 色系语义不变（E9 锁即归属）：locked = 琥珀（agent 所有）/ unlocked = 绿（人类可编辑）。
 */
const GateBadge = styled.span<{ 'data-variant'?: string }>`
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 1px 6px;
  border-radius: 10px;
  font-size: 11px;
  white-space: nowrap;
  flex-shrink: 0;
  cursor: default;

  &[data-variant='locked'] {
    background: rgba(217, 119, 6, 0.12);
    border: 1px solid rgba(217, 119, 6, 0.4);
    color: #d97706;
  }

  &[data-variant='unlocked'] {
    background: rgba(82, 196, 26, 0.1);
    border: 1px solid rgba(82, 196, 26, 0.35);
    color: #52c41a;
  }
`

/** 无 root 时的显式未知态（不假装锁定/解锁——T13 占位纪律延续；F21-R5 精简为「未挂载」）。 */
const GateUnknown = styled.span`
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 1px 6px;
  border-radius: 10px;
  border: 1px dashed var(--color-border);
  color: var(--color-text-3, var(--color-text-2));
  font-size: 11px;
  white-space: nowrap;
  flex-shrink: 0;
`

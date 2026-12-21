/**
 * permissionModeTool —— f26 WP5：输入栏「贤者 | 指挥 | 指挥·议会 | 疯狂」四档拨动。
 *
 * 置换口径（topology §八 WP5 / spec I7）：
 * - 旧四模式权限下拉（config 中旧卡片表 + QuickPanel 列表）**整体移除**，
 *   不再有任何旧交互残留；旧卡片表的导出保留在 `config/agent.ts`
 *   （仍被 `PermissionModeSettings` / `PermissionModeDisplay` / `ToolsSettings` /
 *   `AgentModal` 消费，属既有权限模式面，本 WP 不改其接线）。
 * - 三档拨动**复用 WP4 同一组件** `<EurekaToggle>` 的三态形态（`value: TierValue`），
 *   过渡/锁定/失败回滚全部由 `useToggleTransition`（mode='three'）承载——
 *   **不新建第二套开关，不复制过渡状态机**。
 * - 「应用档位」= `requestApplyTier(tier)`（接口层占位，只传 tier id，由模块7 映射契约键）；
 *   applier 抛错 → `onCommit` 抛错 → hook 回滚到前档 + error 相位。
 */
import EurekaToggle from '@renderer/components/Eureka/EurekaToggle'
import type { EurekaTogglePhase } from '@renderer/components/Eureka/EurekaToggle'
import type { EurekaTier } from '@renderer/config/agent'
import {
  loadEurekaTier,
  loadEurekaTierFromBridge,
  applyTierViaBridge,
  interpretEurekaTierChangedEvent,
  requestApplyTier,
  saveEurekaTier,
  subscribeEurekaTierChanged,
  TIER_LABEL_KEY
} from '@renderer/config/agent'
import type { TierValue } from '@renderer/hooks/useToggleTransition'
import { useToggleTransition } from '@renderer/hooks/useToggleTransition'
import { useAppSelector } from '@renderer/store'
import { Tooltip } from 'antd'
import { useCallback, useEffect, useState } from 'react'
import styled from 'styled-components'

import { defineTool, registerTool, TopicType } from '../types'

const TIER_FALLBACK: Record<TierValue, string> = {
  sage: 'Sage',
  command: 'Command',
  council: 'Commander·Council',
  madness: 'Madness'
}

// 2026-12-01：纯图标化（问题 3 遮挡修复）——档位名不再作可见文字压邻（输入栏工具槽固定 30px），
// 改由 Tooltip + aria-label 呈现；内边距收紧使整体宽度落回 ≈26px。
const TierButton = styled.span<{ $tier: TierValue }>`
  display: inline-flex;
  align-items: center;
  padding: 2px;
  border-radius: 8px;
  cursor: pointer;
  -webkit-app-region: no-drag;
  user-select: none;

  &:hover {
    background: var(--color-bg-2);
  }
`

const permissionModeTool = defineTool({
  key: 'permission_mode',
  label: (t) => t('eureka.mode.title', 'Eureka mode'),
  visibleInScopes: [TopicType.Session],

  render: function PermissionModeRender(context) {
    const { t } = context
    const [initialTier] = useState<EurekaTier>(() => loadEurekaTier())
    const bridgeBaseURL = useAppSelector((s) => s.runtime?.bridgeBaseURL ?? null)

    const { value, phase, locked, select, sync } = useToggleTransition({
      mode: 'three',
      initialValue: initialTier,
      // 失败（applier reject/throw）→ hook 回滚前档并进入 error 相位。
      onCommit: async (next) => {
        const tierNext = next as EurekaTier
        // F3-A：始终经主进程 IPC 应用（`bridgeBaseURL` 仅作向后兼容占位，缺失也走 IPC）。
        // IPC 缺失 / reject / 非 2xx → 抛错 → hook 回滚前档 + error 相位。
        await applyTierViaBridge(bridgeBaseURL ?? '', tierNext)
        await requestApplyTier(tierNext)
      }
    })

    // F3-A：启动时从桥回读真实档位并同步 UI（不只信 localStorage）。
    useEffect(() => {
      let cancelled = false
      void loadEurekaTierFromBridge().then((tier) => {
        if (!cancelled && tier) sync(tier)
      })
      return () => {
        cancelled = true
      }
    }, [sync])

    // 1.0.0-k：跨窗口档位同步——其它窗口切档后更新本窗口显示并轻提示（共享桥档位）；
    // 本窗口自己发起的变更由 isSource 标注跳过（不重复闪烁/不重复 request）。
    useEffect(() => {
      const unsubscribe = subscribeEurekaTierChanged((payload) => {
        const change = interpretEurekaTierChangedEvent(payload)
        if (!change || !change.remote) return
        saveEurekaTier(change.tier)
        sync(change.tier)
        const label = t(TIER_LABEL_KEY[change.tier], TIER_FALLBACK[change.tier])
        const message = t('eureka.modeSync.changed', {
          tier: label,
          defaultValue: `Tier changed to ${label} in another window (windows share one tier)`
        })
        try {
          window.toast?.info?.(message)
        } catch {
          /* 提示失败不影响档位同步 */
        }
      })
      return unsubscribe
    }, [sync, t])

    const tier = (typeof value === 'string' ? value : initialTier) as EurekaTier
    const tierLabel = t(TIER_LABEL_KEY[tier], TIER_FALLBACK[tier])

    const handleTransition = useCallback(
      (direction: 1 | -1 = 1) => {
        select(direction)
      },
      [select]
    )

    return (
      <Tooltip placement="top" title={`${t('eureka.mode.title', 'Eureka mode')} · ${tierLabel}`}>
        <TierButton $tier={tier} data-eureka-tier={tier} data-eureka-mode-tool="">
          <EurekaToggle
            value={tier}
            phase={phase as EurekaTogglePhase}
            disabled={locked}
            ariaLabel={`${t('eureka.mode.title', 'Eureka mode')} · ${tierLabel}`}
            title={t('eureka.mode.tooltip', 'Click to switch between Sage / Command / Commander·Council / Madness')}
            size={22}
            onTransition={handleTransition}
          />
        </TierButton>
      </Tooltip>
    )
  }
})

registerTool(permissionModeTool)

export default permissionModeTool

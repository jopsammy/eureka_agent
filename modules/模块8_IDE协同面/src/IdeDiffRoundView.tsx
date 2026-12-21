/**
 * F21 R11 G-C2 —— #8「整轮合并看」轮模式 diff 视图（2026-10-10）。
 *
 * 变更档：.trae/documents/20261010_模块8_R11会话改动缓存与轮次diff.md（模块8-20261010-02）。
 * 人类裁决形态（登记档 §六-4）：「轮次折叠 + 顺序导航——单文件可点 + 整轮跨文件连续导航」。
 *
 * 受控组件（IdePanel 持 activeIndex 状态）：该轮全部文件按序进入跨文件导航——文件内
 * 差异导航沿用 IdeDiffView（上一处/下一处 + j/M 计数）；文件内边界点击经 onNavOverflow
 * 移交本视图 → 文件间流转（环回：末文件末处 next → 首文件；首文件首处 prev → 末文件——
 * 复盘场景的连续巡阅取向，登记变更档）；指示 =「第 i/N 文件 · 第 j/M 处」。
 * 单文件轮（N=1）不传 onNavOverflow——IdeDiffView 文件内 wrap 行为保持。
 */
import { useMemo } from 'react'
import styled from 'styled-components'

import { IdeDiffView } from './IdeDiffView'

export interface IdeDiffRoundFile {
  path: string
  baseline: string
  current: string
}

export interface IdeDiffRoundViewProps {
  files: IdeDiffRoundFile[]
  activeIndex: number
  onActiveIndexChange: (index: number) => void
  onExit: () => void
}

export function IdeDiffRoundView({ files, activeIndex, onActiveIndexChange, onExit }: IdeDiffRoundViewProps) {
  const count = files.length
  const safeIndex = Math.min(Math.max(activeIndex, 0), Math.max(count - 1, 0))
  const active = files[safeIndex] ?? null
  const fileIndicator = useMemo(() => `第 ${safeIndex + 1}/${count} 文件`, [safeIndex, count])

  // 跨文件流转（环回）；单文件轮不接 overflow（文件内 wrap 保持）
  const handleNavOverflow = useMemo(() => {
    if (count <= 1) return undefined
    return (direction: 'previous' | 'next') => {
      if (direction === 'next') onActiveIndexChange((safeIndex + 1) % count)
      else onActiveIndexChange((safeIndex - 1 + count) % count)
    }
  }, [count, safeIndex, onActiveIndexChange])

  if (!active) return null

  return (
    <RoundViewOuter data-testid="ide-panel-diff-round-view" data-file-count={count}>
      <RoundHeaderRow>
        <RoundTitle>
          <span className="label">整轮对比</span>
          <span className="indicator">{fileIndicator}</span>
          <span className="path" title={active.path}>
            {active.path}
          </span>
        </RoundTitle>
        <RoundExitButton
          type="button"
          data-testid="ide-panel-diff-round-exit"
          title="退出整轮（返回单文件模式）"
          aria-label="退出整轮（返回单文件模式）"
          onClick={onExit}>
          ×
        </RoundExitButton>
      </RoundHeaderRow>
      <RoundBody>
        {/* key=path：文件切换强制重挂（onDidUpdateDiff 首帧自动定位第一处差异——每文件一次） */}
        <IdeDiffView
          key={active.path}
          path={active.path}
          original={active.baseline}
          modified={active.current}
          onNavOverflow={handleNavOverflow}
          fileIndicator={fileIndicator}
        />
      </RoundBody>
    </RoundViewOuter>
  )
}

const RoundViewOuter = styled.div`
  display: flex;
  flex-direction: column;
  min-height: 0;
  flex: 1;
  overflow: hidden;
`

const RoundHeaderRow = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 2px 10px;
  font-size: 11px;
  color: var(--color-text-2);
  border-bottom: 0.5px solid var(--color-border);
  flex-shrink: 0;
  min-width: 0;
`

const RoundTitle = styled.span`
  display: inline-flex;
  align-items: center;
  gap: 6px;
  flex: 1;
  min-width: 0;

  .label {
    color: var(--color-primary);
    font-weight: 500;
    flex-shrink: 0;
  }
  .indicator {
    color: var(--color-text-3, var(--color-text-2));
    flex-shrink: 0;
    font-variant-numeric: tabular-nums;
  }
  .path {
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
`

const RoundExitButton = styled.button`
  flex-shrink: 0;
  min-width: 22px;
  min-height: 22px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: none;
  background: transparent;
  color: var(--color-text-2);
  font-size: 14px;
  cursor: pointer;
  border-radius: 4px;

  &:hover {
    background: var(--color-list-item-hover, rgba(0, 0, 0, 0.06));
  }
`

const RoundBody = styled.div`
  display: flex;
  flex: 1;
  min-height: 0;
`

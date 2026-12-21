/**
 * f27 R0（2026-10-25）：`ClusterTreeHud` 行为中性预拆——顶栏（40px 单行）。
 *
 * 信息预算（FIX_SPEC §2.1 / FIX_SPEC2 §C.1 / HUMANIZATION §3）：
 * - 顶栏 **40px 单行**：`Eukaryon Control`（无副标题 / 无版本号）｜`当前 / 归档` 真 tab（aria-selected）
 *   ｜`开始 HH:MM:SS` / `回合 mm:ss` / `工具 N`（宿主预格式化，缺省整项省略）
 *   ｜`全屏 / 紧凑` 单钮（`data-cluster-fs-toggle` + `data-cluster-fs-label` 文案随态）
 *   ｜右侧留 38px 给外壳关闭 `×`；
 *
 * 机器锚（add-only，未改）：`data-cluster-topbar` / `data-cluster-header-meta` /
 * `data-cluster-turn-start|-duration|-tools` / `data-cluster-fs-toggle` /
 * `data-cluster-fs-label` / `data-cluster-fs-state`（隐藏）。
 *
 * 本文件仅从原 `ClusterTreeHud.tsx` 原样搬移顶栏（DOM/样式/文案/事件零变化）。
 */
import type { ClusterTreeVM } from '../domain/clusterTree'
import { useEffect, useMemo } from 'react'
import styled from 'styled-components'

import { BrandMark } from './BrandMark'
import { CLUSTER_INSET_TOP, type ClusterScene, type ClusterTreeTurnMeta,hasText, headerMetaOf } from './ClusterTreeHudMeta'
import { toggleClusterFs, useBodyFullscreen } from './ClusterTreeHudStore'
import { G4_TOKENS } from './CubeNode'

export interface ClusterTreeTopBarProps {
  vm: ClusterTreeVM
  mode: 'iso' | 'large' | 'empty'
  /** 当前场景（真 tab）。 */
  scene: ClusterScene
  /** 场景切换（点 `当前` / `归档`；不再代理点击隐藏控件）。 */
  onSceneChange: (scene: ClusterScene) => void
  /** 治理物理剔除的成员数（真实：Panel 传入 `governanceIds`）。 */
  excludeIds?: readonly string[]
  /** 根回合信息（可选；缺省 = 三项全部省略）。 */
  turn?: ClusterTreeTurnMeta
}

export const ClusterTreeTopBar = ({ vm, mode, scene, onSceneChange, turn }: ClusterTreeTopBarProps) => {
  const meta = useMemo(() => headerMetaOf(vm), [vm])
  const fs = useBodyFullscreen()
  const turnStart = turn?.start
  const turnDuration = turn?.duration
  const turnWork = turn?.work
  const turnTools = turn?.tools

  // 材质语法标记（R4-1 不变量）：随顶栏挂载设置、卸载清理。
  useEffect(() => {
    document.body.setAttribute('data-state-grammar', 'material')
    return () => {
      document.body.removeAttribute('data-state-grammar')
    }
  }, [])

  return (
    <TopBar
      data-cluster-topbar="true"
      data-cluster-inset-top={CLUSTER_INSET_TOP}
      data-cluster-mode={mode}
      /* f27 R5 2B：浮窗拖拽热区 = 顶栏空白区（按钮/tab 由外壳排除，非按钮区域可拖）。
         纯机判锚，无视觉变化。 */
      data-cluster-drag-handle="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:55:5:TopBar" >
      <TopRow data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:62:7:TopRow">
        <Brand data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:63:9:Brand">
          <BrandMark size={18}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:64:11:BrandMark" />
          <BrandName data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:65:11:BrandName">Eukaryon Control</BrandName>
        </Brand>
        <Scenes aria-label="场景" role="tablist" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:67:9:Scenes" >
          <SceneButton
            type="button"
            role="tab"
            data-scene-btn="current"
            aria-selected={scene === 'current' ? 'true' : 'false'}
            className={scene === 'current' ? 'active' : undefined}
            title="当前回合的集群树"
            onClick={() => onSceneChange('current')} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:68:11:SceneButton" >
            当前
          </SceneButton>
          <SceneButton
            type="button"
            role="tab"
            data-scene-btn="archive"
            aria-selected={scene === 'archive' ? 'true' : 'false'}
            className={scene === 'archive' ? 'active' : undefined}
            title="回合归档（同区域切换，只读）"
            onClick={() => onSceneChange('archive')} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:78:11:SceneButton" >
            归档
          </SceneButton>
        </Scenes>
        {/* 深/宽/委派只保留数据锚（可见文本不上 chrome，图本身已表达）。 */}
        <HeaderMetaSpan
          hidden
          aria-hidden="true"
          data-cluster-header-meta="true"
          data-cluster-delegates={String(meta.delegates)}
          data-cluster-max-depth={String(meta.maxDepth)}
          data-cluster-leaf-width={String(meta.leaves)} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:90:9:HeaderMetaSpan" >
          {`${meta.delegates} 委派 · 深 ${meta.maxDepth} · 宽 ${meta.leaves}`}
        </HeaderMetaSpan>
        <TopActions data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:99:9:TopActions">
          {/* R5-01：无源/无法落回合的子会话计数（隐藏机判锚；可见 chrome 不增项）。 */}
          {typeof turn?.unassigned === 'number' ? (
            <TurnMeta
              hidden
              aria-hidden="true"
              data-cluster-unassigned-count={String(turn.unassigned)} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:102:13:TurnMeta" >
              {`未归属 ${turn.unassigned}`}
            </TurnMeta>
          ) : null}
          {/* 开始 / 耗时 / 工时 / 工具：宿主预格式化；缺省整项省略（不写 —）。 */}
          {hasText(turnStart) ? (
            <TurnMeta data-cluster-turn-start="true" title="最后一条用户消息时间" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:111:13:TurnMeta" >
              {`开始 ${turnStart}`}
            </TurnMeta>
          ) : null}
          {hasText(turnDuration) ? (
            <TurnMeta data-cluster-turn-duration="true" title="当前回合耗时（运行中走时）" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:116:13:TurnMeta" >
              {`耗时 ${turnDuration}`}
            </TurnMeta>
          ) : null}
          {hasText(turnWork) ? (
            <TurnMeta data-cluster-turn-work="true" title="工时：根回合耗时 + 当前回合全部子代理耗时" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:121:13:TurnMeta" >
              {`工时 ${turnWork}`}
            </TurnMeta>
          ) : null}
          {typeof turnTools === 'number' ? (
            <TurnMeta data-cluster-turn-tools="true" title="本回合工具调用数" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:126:13:TurnMeta" >
              {`工具 ${turnTools}`}
            </TurnMeta>
          ) : null}
          <FsButton
            type="button"
            data-cluster-fs-toggle="true"
            data-cluster-fs-label={fs ? '紧凑' : '全屏'}
            aria-pressed={fs}
            title={fs ? '回到紧凑浮窗' : '进入全屏'}
            onClick={() => toggleClusterFs()} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:130:11:FsButton" >
            {fs ? '紧凑' : '全屏'}
          </FsButton>
          <FsState hidden data-cluster-fs-state={fs ? 'true' : 'false'} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:139:11:FsState" >
            {fs ? 'true' : 'false'}
          </FsState>
        </TopActions>
      </TopRow>
    </TopBar>
  )
}

// ============ 既有导出（兼容；不再由 Iso 渲染） ============

/** @deprecated R5：顶栏已取代旧 header；保留导出以免下游断裂（不渲染"集群树"重复标题）。 */
export const ClusterTreeHeader = ({ mode }: { mode: 'iso' | 'large' | 'empty' }) => {
  useEffect(() => {
    document.body.setAttribute('data-state-grammar', 'material')
    return () => {
      document.body.removeAttribute('data-state-grammar')
    }
  }, [])
  return <LegacyMarker data-cluster-header-legacy={mode} hidden  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudTopBar.tsx:158:10:LegacyMarker" />
}

// ============ 样式 ============

const TopBar = styled.header`
  display: flex;
  flex: 0 0 ${CLUSTER_INSET_TOP}px;
  flex-direction: column;
  min-height: ${CLUSTER_INSET_TOP}px;
  max-height: ${CLUSTER_INSET_TOP}px;
  overflow: hidden;
  background: linear-gradient(180deg, rgba(243, 236, 223, 0.96), rgba(233, 222, 203, 0.88));
  border-bottom: 1px solid ${G4_TOKENS.line};
  color: ${G4_TOKENS.ink};
`

const TopRow = styled.div`
  display: flex;
  align-items: center;
  gap: 10px;
  height: ${CLUSTER_INSET_TOP}px;
  min-height: ${CLUSTER_INSET_TOP}px;
  min-width: 0;
  /* 右侧 38px 预留给外壳关闭 ×（面板右上角，两态同位置）。 */
  padding: 0 38px 0 12px;
  overflow: hidden;
`

const Brand = styled.div`
  display: flex;
  flex: none;
  align-items: center;
  gap: 7px;
  min-width: 0;
`

const BrandName = styled.span`
  font-size: 13px;
  font-weight: 700;
  letter-spacing: 0.06em;
  white-space: nowrap;
`

const Scenes = styled.nav`
  display: flex;
  gap: 2px;
  min-width: 0;
  margin-left: 6px;
  overflow: hidden;
`

const SceneButton = styled.button`
  border: 1px solid transparent;
  border-radius: 7px;
  background: transparent;
  color: ${G4_TOKENS.muted};
  font-size: 11px;
  padding: 4px 11px;
  white-space: nowrap;
  cursor: pointer;

  &:hover:not(:disabled) {
    background: ${G4_TOKENS.raised};
    color: ${G4_TOKENS.ink};
  }

  &[aria-selected='true'] {
    color: ${G4_TOKENS.ink};
    border-color: ${G4_TOKENS.lineStrong};
    background: ${G4_TOKENS.raised};
    font-weight: 600;
  }

  &:disabled {
    cursor: default;
    opacity: 0.55;
  }

  @media (max-width: 620px) {
    padding: 3px 7px;
    font-size: 9.5px;
  }
`

const TopActions = styled.div`
  display: flex;
  flex: none;
  align-items: center;
  gap: 4px;
  margin-left: auto;
`

const FsButton = styled(SceneButton)`
  font-size: 10.5px;
  padding: 4px 10px;
`

/** 顶部回合信息（只读文本；数据由宿主预格式化）。 */
const TurnMeta = styled.span`
  flex: none;
  color: ${G4_TOKENS.muted};
  font-size: 9.5px;
  font-variant-numeric: tabular-nums;
  white-space: nowrap;

  @media (max-width: 620px) {
    display: none;
  }
`

const HeaderMetaSpan = styled.span`
  display: none;
`

const FsState = styled.span`
  display: none;
`

const LegacyMarker = styled.span``

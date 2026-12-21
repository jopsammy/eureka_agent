/**
 * f27 R0（2026-10-25）：`ClusterTreeHud` 行为中性预拆——底栏（40px 单行）+ 6 桶计数。
 *
 * 信息预算（FIX_SPEC §2.1 / FIX_SPEC2 §C.1 / HUMANIZATION §3）：
 * - 底栏 **40px 单行**：筛选 + 6 桶（2 字 + 判据 title）+ **唯一**可见总数（`data-cluster-footer-total` / `总计 N`）
 *   + 治理 chip（**恒显示**，0 muted，开治理 dock）+ 异常文本（仅 N>0，单一义项）
 *   + `缩放 N% · 选中/未选中` + `− / + / 适配`；
 * - 归档场景（`scene='archive'`）：底栏换成单行只读条 + 真 `返回当前` 按钮。
 *
 * 机器锚（add-only，未改）：`data-cluster-bottombar` / `data-cluster-stats` /
 * `data-cluster-stat-*` / 6 个 `[data-status-count]` / `data-cluster-footer-total` /
 * `data-cluster-gov-chip` / `data-cluster-anomaly-chip`。
 *
 * 数据纪律：每个 chip 都取自真实 vm；异常 = blocked / failed / cancelled（单一义项）。
 * 本文件仅从原 `ClusterTreeHud.tsx` 原样搬移底栏（DOM/样式/文案/事件零变化）。
 */
import type { ClusterTreeVM } from '../domain/clusterTree'
import { useEffect, useMemo, useState, useSyncExternalStore } from 'react'
import styled, { createGlobalStyle } from 'styled-components'

import {
  anomalyCountOf,
  BUCKET_ORDER,
  BUCKET_TITLE,
  BUCKET_ZH,
  CLUSTER_INSET_BOTTOM,
  type ClusterScene,
  STAT_TOTAL_LABEL,
  type StatusBucket
} from './ClusterTreeHudMeta'
import {
  clusterCamSnapshot,
  EMPTY_CAM,
  fitClusterCam,
  subscribeClusterCam,
  useBodyFullscreen,
  zoomClusterCamBy
} from './ClusterTreeHudStore'
import { G4_TOKENS } from './CubeNode'

// ============ 6 桶计数（可独立渲染；R4-6 既有契约） ============

/**
 * 6 桶筛选样式（每桶一条）：立方体与**标签**同步压暗（P0-8：筛选不得只作用于节点）。
 * 语义 = 全局筛选，压暗到 0.22（0.08 等同消失，会让「筛掉」看起来像「没有」）。
 */
const StatusFilterGlobalStyle = createGlobalStyle`
  body[data-status-filter="running"] [data-cluster-node]:not([data-cluster-bucket="running"]),
  body[data-status-filter="running"] [data-label]:not([data-cluster-bucket="running"]) {
    opacity: 0.22;
  }
  body[data-status-filter="blocked"] [data-cluster-node]:not([data-cluster-bucket="blocked"]),
  body[data-status-filter="blocked"] [data-label]:not([data-cluster-bucket="blocked"]) {
    opacity: 0.22;
  }
  body[data-status-filter="completed"] [data-cluster-node]:not([data-cluster-bucket="completed"]),
  body[data-status-filter="completed"] [data-label]:not([data-cluster-bucket="completed"]) {
    opacity: 0.22;
  }
  body[data-status-filter="terminated"] [data-cluster-node]:not([data-cluster-bucket="terminated"]),
  body[data-status-filter="terminated"] [data-label]:not([data-cluster-bucket="terminated"]) {
    opacity: 0.22;
  }
  body[data-status-filter="requested"] [data-cluster-node]:not([data-cluster-bucket="requested"]),
  body[data-status-filter="requested"] [data-label]:not([data-cluster-bucket="requested"]) {
    opacity: 0.22;
  }
  body[data-status-filter="unknown"] [data-cluster-node]:not([data-cluster-bucket="unknown"]),
  body[data-status-filter="unknown"] [data-label]:not([data-cluster-bucket="unknown"]) {
    opacity: 0.22;
  }
`

export const ClusterTreeStatsRow = ({ vm }: { vm: ClusterTreeVM }) => {
  const [filter, setFilter] = useState<StatusBucket | null>(null)

  // 筛选标记挂在 body 上（冻结 index.html applyFilter 口径）；卸载即清。
  useEffect(() => {
    if (filter) document.body.setAttribute('data-status-filter', filter)
    else document.body.removeAttribute('data-status-filter')
    return () => {
      document.body.removeAttribute('data-status-filter')
    }
  }, [filter])

  const sum = BUCKET_ORDER.reduce((acc, bucket) => acc + vm.stats[bucket], 0)
  const total = vm.stats.total
  const mismatch = sum !== total

  return (
    <Stats
      data-cluster-stats="true"
      data-cluster-stat-total={vm.stats.total}
      data-cluster-stat-running={vm.stats.running}
      data-cluster-stat-blocked={vm.stats.blocked}
      data-cluster-stat-requested={vm.stats.requested}
      data-cluster-stat-completed={vm.stats.completed}
      data-cluster-stat-terminated={vm.stats.terminated}
      data-cluster-stat-unknown={vm.stats.unknown}
      data-status-count-sum={sum}
      data-status-total={total}
      data-status-count-mismatch={mismatch ? 'true' : undefined} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:91:5:Stats" >
      <StatusFilterGlobalStyle  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:103:7:StatusFilterGlobalStyle"/>
      <FilterCap data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:104:7:FilterCap">筛选</FilterCap>
      {BUCKET_ORDER.map((bucket) => (
        <StatusCount
          key={bucket}
          type="button"
          data-status-count={bucket}
          data-cluster-stat={bucket}
          data-zero={vm.stats[bucket] === 0 ? '1' : '0'}
          aria-pressed={filter === bucket ? 'true' : 'false'}
          title={BUCKET_TITLE[bucket]}
          onClick={() => setFilter((prev) => (prev === bucket ? null : bucket))} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:106:9:StatusCount" >
          <b data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:115:11:b">{vm.stats[bucket]}</b>
          <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:116:11:span">{BUCKET_ZH[bucket]}</span>
        </StatusCount>
      ))}
      {/* 唯一可见总数（一次且仅一次）：`总节点` / `求解器` / 重复 `总计` 全部删除。 */}
      <TotalItem data-cluster-footer-total={total} data-cluster-stat="total" title="主树子会话总数（不含根）" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:120:7:TotalItem" >
        {`${STAT_TOTAL_LABEL} ${total}`}
      </TotalItem>
      {mismatch ? (
        <MismatchNote data-status-mismatch-note="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:124:9:MismatchNote" >
          计数不守恒 · {sum} ≠ {total}
        </MismatchNote>
      ) : null}
    </Stats>
  )
}

// ============ 底栏（40px 单行） ============

export interface ClusterTreeBottomBarProps {
  vm: ClusterTreeVM
  mode: 'iso' | 'large' | 'empty'
  /** 当前场景：归档态 = 单行只读条 + `返回当前`。 */
  scene: ClusterScene
  onSceneChange: (scene: ClusterScene) => void
  excludeIds?: readonly string[]
  /** 治理成员数（真实；chip 恒显示，0 时 muted）。 */
  govCount?: number
  /** 治理 dock 是否展开。 */
  govOpen?: boolean
  onToggleGov?: () => void
}

export const ClusterTreeBottomBar = ({
  vm,
  mode,
  scene,
  onSceneChange,
  excludeIds,
  govCount = excludeIds?.length ?? 0,
  govOpen = false,
  onToggleGov
}: ClusterTreeBottomBarProps) => {
  const fs = useBodyFullscreen()
  const cam = useSyncExternalStore(subscribeClusterCam, clusterCamSnapshot, () => EMPTY_CAM)
  const anomalyTotal = useMemo(() => anomalyCountOf(vm), [vm])
  const zoomPercent = Math.round(cam.k * 100)
  const focus = cam.selectedName ? `选中 ${cam.selectedName}` : '未选中'

  if (scene === 'archive') {
    return (
      <BottomBar
        data-cluster-bottombar="true"
        data-cluster-inset-bottom={CLUSTER_INSET_BOTTOM}
        data-cluster-bottom-mode="archive" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:166:7:BottomBar" >
        <BottomRow data-cluster-bottom-row="archive" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:170:9:BottomRow" >
          <MetaText data-cluster-archive-readonly="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:171:11:MetaText" >回合归档 · 只读</MetaText>
          <Spacer  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:172:11:Spacer"/>
          <ReturnButton
            type="button"
            data-cluster-return-current="true"
            title="回到当前回合的集群树"
            onClick={() => onSceneChange('current')} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:173:11:ReturnButton" >
            返回当前
          </ReturnButton>
        </BottomRow>
      </BottomBar>
    )
  }

  return (
    <BottomBar
      data-cluster-bottombar="true"
      data-cluster-inset-bottom={CLUSTER_INSET_BOTTOM}
      data-cluster-bottom-mode={mode} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:186:5:BottomBar" >
      <BottomRow data-cluster-bottom-row="single" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:190:7:BottomRow" >
        <ClusterTreeStatsRow vm={vm}  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:191:9:ClusterTreeStatsRow" />
        {/* R5 第二批 #6：治理 chip 恒显示（0 也显示，muted）；不伪造成员。 */}
        <GovChip
          type="button"
          data-cluster-gov-chip={String(govCount)}
          data-gov-dock-toggle="true"
          data-zero={govCount === 0 ? '1' : '0'}
          aria-expanded={govOpen}
          title={`治理成员 ${govCount}（Geass / Homura / GN-004 / 未知）；点击展开/收起 dock`}
          onClick={onToggleGov} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:193:9:GovChip" >
          {`治理 ${govCount}`}
        </GovChip>
        {anomalyTotal > 0 ? (
          <AnomalyText
            data-cluster-anomaly-chip={String(anomalyTotal)}
            title="blocked / failed / cancelled 节点数（筛选请用左侧对应桶）" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:204:11:AnomalyText" >
            {`异常 ${anomalyTotal}`}
          </AnomalyText>
        ) : null}
        <Spacer  data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:210:9:Spacer"/>
        <MetaText data-cluster-zoom-percent={String(zoomPercent)} title="当前相机缩放（滚轮 / −/+ 实时更新）" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:211:9:MetaText" >
          {`缩放 ${zoomPercent}% · ${focus}`}
        </MetaText>
        <CamCtl data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:214:9:CamCtl">
          <CamButton type="button" data-cluster-zoom-out="true" title="缩小" onClick={() => zoomClusterCamBy(0.86)} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:215:11:CamButton" >
            −
          </CamButton>
          <CamButton type="button" data-cluster-zoom-in="true" title="放大" onClick={() => zoomClusterCamBy(1.16)} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:218:11:CamButton" >
            +
          </CamButton>
          <CamButton type="button" className="wide" data-cluster-fit="true" title="适配全图" onClick={() => fitClusterCam()} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:221:11:CamButton" >
            适配
          </CamButton>
        </CamCtl>
        <FsState hidden data-cluster-fs-state={fs ? 'true' : 'false'} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeHudBottomBar.tsx:225:9:FsState" >
          {fs ? 'true' : 'false'}
        </FsState>
      </BottomRow>
    </BottomBar>
  )
}

// ============ 样式 ============

const BottomBar = styled.footer`
  display: flex;
  flex: 0 0 ${CLUSTER_INSET_BOTTOM}px;
  flex-direction: column;
  min-height: ${CLUSTER_INSET_BOTTOM}px;
  max-height: ${CLUSTER_INSET_BOTTOM}px;
  overflow: hidden;
  background: linear-gradient(0deg, rgba(243, 236, 223, 0.96), rgba(233, 222, 203, 0.88));
  border-top: 1px solid ${G4_TOKENS.line};
  color: ${G4_TOKENS.ink};
`

const BottomRow = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  height: ${CLUSTER_INSET_BOTTOM}px;
  min-height: ${CLUSTER_INSET_BOTTOM}px;
  min-width: 0;
  padding: 0 12px;
  overflow: hidden;

  @media (max-width: 620px) {
    gap: 5px;
    padding: 0 7px;
  }
`

const Spacer = styled.span`
  flex: 1;
  min-width: 4px;
`

const MetaText = styled.span`
  overflow: hidden;
  color: ${G4_TOKENS.muted};
  font-size: 10px;
  text-overflow: ellipsis;
  white-space: nowrap;
  min-width: 0;

  b {
    color: ${G4_TOKENS.ink};
    font-weight: 600;
  }
`

const ChipBase = styled.button`
  display: inline-flex;
  flex: none;
  align-items: center;
  gap: 5px;
  border: 1px solid ${G4_TOKENS.line};
  border-radius: 7px;
  background: transparent;
  color: ${G4_TOKENS.muted};
  font-size: 10.5px;
  padding: 3px 8px;
  white-space: nowrap;
  cursor: pointer;

  &:hover:not(:disabled) {
    background: ${G4_TOKENS.raised};
    color: ${G4_TOKENS.ink};
  }
`

const GovChip = styled(ChipBase)`
  font-variant-numeric: tabular-nums;

  /* 0 成员：入口保留但 muted（诚实计数，不隐藏）。 */
  &[data-zero='1'] {
    color: ${G4_TOKENS.faint};
    opacity: 0.62;
  }

  &[aria-expanded='true'] {
    border-color: ${G4_TOKENS.lineStrong};
    background: ${G4_TOKENS.raised};
    color: ${G4_TOKENS.ink};
  }
`

/** 异常 = 单一义项（blocked / failed / cancelled）；只读文本，不是按钮。 */
const AnomalyText = styled.span`
  flex: none;
  color: ${G4_TOKENS.rust};
  font-size: 10px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
`

const ReturnButton = styled.button`
  flex: none;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 7px;
  background: ${G4_TOKENS.raised};
  color: ${G4_TOKENS.ink};
  font-size: 10.5px;
  padding: 4px 10px;
  cursor: pointer;
  white-space: nowrap;

  &:hover {
    background: ${G4_TOKENS.raised2};
  }
`

const CamCtl = styled.div`
  display: flex;
  flex: none;
  align-items: center;
  gap: 3px;
`

const CamButton = styled.button`
  width: 24px;
  height: 22px;
  border: 1px solid ${G4_TOKENS.line};
  border-radius: 6px;
  background: transparent;
  color: ${G4_TOKENS.muted};
  font-size: 11px;
  line-height: 1;
  cursor: pointer;

  &:hover {
    background: ${G4_TOKENS.raised};
    color: ${G4_TOKENS.ink};
  }

  &.wide {
    width: auto;
    padding: 0 8px;
    font-size: 10px;
  }

  @media (max-width: 620px) {
    &.wide {
      display: none;
    }
  }
`

const Stats = styled.div`
  display: flex;
  flex-wrap: nowrap;
  align-items: center;
  gap: 1px;
  flex: 0 1 auto;
  min-width: 0;
  overflow: hidden;
  color: ${G4_TOKENS.muted};
  font-size: 9px;
  line-height: 14px;
`

const FilterCap = styled.span`
  flex: none;
  color: ${G4_TOKENS.faint};
  font-size: 8.5px;
  letter-spacing: 0.1em;
  padding: 0 7px 0 1px;
  text-transform: uppercase;
`

/** 纯文字计数按钮（冻结 index.html:517-524）：无底色块 / 无 swatch / 无 glyph。 */
const StatusCount = styled.button`
  display: inline-flex;
  flex: none;
  align-items: baseline;
  gap: 4px;
  border: 1px solid transparent;
  border-radius: 6px;
  background: transparent;
  color: ${G4_TOKENS.muted};
  font-size: 9.5px;
  line-height: 1;
  padding: 3px 6px;
  cursor: pointer;
  white-space: nowrap;

  b {
    color: ${G4_TOKENS.ink};
    font-weight: 700;
    font-variant-numeric: tabular-nums;
    font-size: 11px;
  }

  &:hover {
    background: ${G4_TOKENS.raised};
  }

  &[aria-pressed='true'] {
    border-color: ${G4_TOKENS.lineStrong};
    background: ${G4_TOKENS.raised2};
    color: ${G4_TOKENS.ink};
  }

  &[data-zero='1'] {
    opacity: 0.46;
  }
`

/** 唯一可见总数（不是按钮：没有"总数筛选"这种动作）。 */
const TotalItem = styled.span`
  display: inline-flex;
  flex: none;
  align-items: baseline;
  gap: 4px;
  padding: 3px 6px;
  color: ${G4_TOKENS.muted};
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
`

const MismatchNote = styled.span`
  color: ${G4_TOKENS.danger};
  font-size: 8.5px;
  white-space: nowrap;
`

const FsState = styled.span`
  display: none;
`

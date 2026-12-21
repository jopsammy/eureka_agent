/**
 * f27 WP-B（R4-0 纯结构拆分 2026-10-23）：治理叠加层（现状 = 仲裁状态徽标）。
 *
 * 现有实现尚无独立治理 dock（V10.3 治理 dock 由 R4-5 落地）；本文件承载
 * 现有的治理语义呈现：`data-cluster-arbitration-badge` 徽标与语气色。
 * 组件签名、DOM 属性与拆分前逐字保持一致。
 */
import { useMemo } from 'react'
import styled from 'styled-components'

import { bucketOfState, type ClusterTreeVM } from '../domain/clusterTree'
import {
  buildGovernanceGroupVM,
  GOVERNANCE_FAMILIES,
  type GovernanceFamily,
  type GovernanceGroupVMResult,
  type GovernanceMemberVM
} from '../domain/governanceGroup'
import { ARBITRATION_STATUS_LABELS, type ArbitrationStatus } from '../domain/arbitration'

import { G4_TOKENS } from './CubeNode'

export const arbitrationTone = (status: ArbitrationStatus): string => {
  if (status === 'terminated') return '#c0392b'
  if (status === 'arbitrating') return '#8fa3c8'
  return '#b8862e'
}

/** 仲裁徽标文案：状态名 + 可选静默秒数（沿用拆分前格式）。 */
export const arbitrationTextOf = (arbitration: {
  status: ArbitrationStatus
  silenceMs?: number
}): string =>
  `${ARBITRATION_STATUS_LABELS[arbitration.status]}${
    arbitration.silenceMs !== undefined ? ` · ${Math.round(arbitration.silenceMs / 1000)}s` : ''
  }`

export const ArbitrationBadge = styled.span<{ $tone: ArbitrationStatus }>`
  flex-shrink: 0;
  padding: 0 4px;
  border: 1px solid ${(p) => arbitrationTone(p.$tone)};
  border-radius: 2px;
  color: ${(p) => arbitrationTone(p.$tone)};
  font-size: 8px;
  line-height: 12px;
  white-space: nowrap;
`

export const RootArbitrationBadge = styled.span<{ $tone: ArbitrationStatus }>`
  position: absolute;
  left: 42px;
  top: 34px;
  z-index: 4;
  padding: 0 4px;
  border: 1px solid ${(p) => arbitrationTone(p.$tone)};
  border-radius: 2px;
  background: #0b0b0c;
  color: ${(p) => arbitrationTone(p.$tone)};
  font-size: 8px;
  line-height: 13px;
  white-space: nowrap;
  pointer-events: none;
`

// ===== R4-5 治理 dock =====

export interface GovernanceDockViewProps {
  vm: ClusterTreeVM
  identityOf?: (id: string) => unknown
  classify?: (id: string) => GovernanceFamily | null | undefined
  result?: GovernanceGroupVMResult
  open?: boolean
  /** R5-13：治理成员详情（Panel 选中，不要求在主树）。 */
  onSelect?: (id: string) => void
  /** R5-13：跳转到真实子会话。 */
  onNavigate?: (id: string) => void
  /** R5-13：终止治理成员（Panel 统一确认弹层）。 */
  onTerminate?: (id: string) => void
}

const FAMILY_LABELS: Record<GovernanceFamily, string> = {
  geass: 'Geass',
  homura: 'Homura',
  gn004: 'GN-004',
  unknown: '未知'
}

const STATE_LABELS: Record<string, string> = {
  requested: '已请求',
  spawning: '启动',
  running: '运行',
  settling: '收束',
  blocked: '阻塞',
  succeeded: '完成',
  failed: '失败',
  cancelled: '终止',
  unknown: '未知'
}

const memberStateLabel = (member: GovernanceMemberVM): string => STATE_LABELS[member.state] ?? '未知'

const GovMemberRow = ({
  member,
  onSelect,
  onNavigate,
  onTerminate
}: {
  member: GovernanceMemberVM
  onSelect?: (id: string) => void
  onNavigate?: (id: string) => void
  onTerminate?: (id: string) => void
}) => (
  <GovMember
    data-gov-member={member.id}
    data-state={member.state}
    data-gov-family-of-member={member.family}
    data-gov-entry={member.entry}
    data-gov-rel-depth={member.relDepth}
    data-gov-abs-depth={member.absDepth}
    title={`${member.displayName} · rel ${member.relDepth} / abs ${member.absDepth}`}
   data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:113:3:GovMember" >
    <span className="nm" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:121:5:span" >{member.displayName}</span>
    <span className="dp" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:122:5:span" >r{member.relDepth}/a{member.absDepth}</span>
    <span className="en" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:123:5:span" >{member.entry}</span>
    <span className="st" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:123:5:span" >{memberStateLabel(member)}</span>
    <GovActions data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:124:5:GovActions">
      {onSelect ? (
        <GovAction
          type="button"
          data-gov-action="detail"
          title="查看详情"
          onClick={(event) => {
            event.stopPropagation()
            onSelect(member.id)
          }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:126:9:GovAction" >
          详情
        </GovAction>
      ) : null}
      {onNavigate ? (
        <GovAction
          type="button"
          data-gov-action="jump"
          title="跳转到该治理子会话"
          onClick={(event) => {
            event.stopPropagation()
            onNavigate(member.id)
          }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:138:9:GovAction" >
          跳转
        </GovAction>
      ) : null}
      {onTerminate && member.state !== 'succeeded' && member.state !== 'failed' && member.state !== 'cancelled' ? (
        <GovAction
          type="button"
          data-gov-action="terminate"
          $danger
          title="终止该治理子会话"
          onClick={(event) => {
            event.stopPropagation()
            onTerminate(member.id)
          }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:150:9:GovAction" >
          终止
        </GovAction>
      ) : null}
    </GovActions>
  </GovMember>
)

export const GovernanceDockView = ({
  vm,
  identityOf,
  classify,
  result,
  open = false,
  onSelect,
  onNavigate,
  onTerminate
}: GovernanceDockViewProps) => {
  const groupResult = useMemo(
    () => result ?? buildGovernanceGroupVM({ vm, identityOf, classify }),
    [result, vm, identityOf, classify]
  )

  const members = groupResult.members
  const running = members.filter((member: any) => bucketOfState(member.state) === 'running').length
  const blocked = members.filter((member: any) => bucketOfState(member.state) === 'blocked').length
  const maxDepth = members.reduce((max: number, member: any) => Math.max(max, member.absDepth), 0)

  const fields: Array<{ key: string; label: string; value: number }> = [
    { key: 'total', label: '治理', value: members.length },
    { key: 'running', label: '运行', value: running },
    { key: 'blocked', label: '阻塞', value: blocked },
    { key: 'max-depth', label: '最深', value: maxDepth }
  ]

  return (
    <GovDock
      data-gov-dock="true"
      data-gov-open={open ? 'true' : 'false'}
      data-gov-main-total={groupResult.main.order.length}
      data-gov-governance-count={groupResult.governanceIds.length}
      data-gov-unknown-count={groupResult.unknownFamilyIds.length}
     data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:194:5:GovDock" >
      <GovHead data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:201:7:GovHead">
        <span className="gt" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:202:9:span" >治理</span>
        <span className="gf" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:203:9:span" >{members.length} 成员</span>
      </GovHead>

      <GovFields data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:206:7:GovFields">
        {fields.map((field) => (
          <GovField key={field.key} data-gov-field={field.key} data-gov-value={String(field.value)} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:208:11:GovField" >
            <b data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:209:13:b">{field.value}</b>
            <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:210:13:span">{field.label}</span>
          </GovField>
        ))}
      </GovFields>

      <GovBody data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:215:7:GovBody">
        {GOVERNANCE_FAMILIES.map((family: GovernanceFamily) => {
          const group = groupResult.groups.find((item: any) => item.family === family)
          const familyMembers = group?.members ?? []
          return (
            <GovFamily key={family} data-gov-family={family} data-gov-family-count={familyMembers.length} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:220:13:GovFamily" >
              <GovFamilyHead title={`${FAMILY_LABELS[family]} 族成员`} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:221:15:GovFamilyHead" >
                <span data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:222:17:span">{FAMILY_LABELS[family]}</span>
                <span className="cnt" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:223:17:span" >{familyMembers.length}</span>
              </GovFamilyHead>
              {familyMembers.length === 0 ? (
                <GovFamilyEmpty data-gov-empty={family} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:226:17:GovFamilyEmpty" >无成员</GovFamilyEmpty>
              ) : (
                familyMembers.map((member: any) => (
                  <GovMemberRow
                    key={member.id}
                    member={member}
                    onSelect={onSelect}
                    onNavigate={onNavigate}
                    onTerminate={onTerminate}
                   data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:229:19:GovMemberRow" />
                ))
              )}
            </GovFamily>
          )
        })}
      </GovBody>

      <GovFoot data-gov-main-zero="true" data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/GovernanceDock.tsx:243:7:GovFoot" >
        主树 {groupResult.main.order.length} 节点 · 治理已分列
      </GovFoot>
    </GovDock>
  )
}

const GovDock = styled.aside`
  display: flex;
  flex-direction: column;
  gap: 6px;
  width: 300px;
  max-height: 360px;
  overflow: auto;
  padding: 7px 8px 8px;
  border: 1px solid ${G4_TOKENS.lineStrong};
  border-radius: 9px;
  background: ${G4_TOKENS.stageSolid};
  color: ${G4_TOKENS.ink};
  box-shadow: 0 4px 18px rgba(90, 74, 52, 0.12);
`

const GovHead = styled.div`
  display: flex;
  align-items: center;
  gap: 7px;
  font-size: 10px;
  color: ${G4_TOKENS.muted};

  .gt {
    font-weight: 700;
    letter-spacing: 0.06em;
    color: ${G4_TOKENS.ink};
  }

  .gf {
    font-variant-numeric: tabular-nums;
  }
`

const GovFields = styled.div`
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 4px;
`

const GovField = styled.div`
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 1px;
  padding: 3px 2px;
  border: 1px solid ${G4_TOKENS.line};
  border-radius: 6px;
  background: ${G4_TOKENS.raised};
  font-size: 9px;
  color: ${G4_TOKENS.muted};

  b {
    font-size: 12px;
    color: ${G4_TOKENS.ink};
    font-variant-numeric: tabular-nums;
  }
`

const GovBody = styled.div`
  display: flex;
  flex-direction: column;
  gap: 4px;
`

const GovFamily = styled.div`
  border-top: 1px solid ${G4_TOKENS.line};
  padding-top: 4px;
`

const GovFamilyHead = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 1px 3px;
  font-size: 9.5px;
  letter-spacing: 0.06em;
  color: ${G4_TOKENS.faint};

  .cnt {
    margin-left: auto;
    font-variant-numeric: tabular-nums;
  }
`

const GovFamilyEmpty = styled.div`
  padding: 2px 6px 3px;
  font-size: 9.5px;
  color: ${G4_TOKENS.faint};
`

const GovMember = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 3px 5px;
  border-radius: 5px;
  font-size: 10px;

  .nm {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .dp {
    margin-left: auto;
    font-size: 8.5px;
    color: ${G4_TOKENS.faint};
    font-variant-numeric: tabular-nums;
  }

  .st {
    font-size: 8.5px;
    color: ${G4_TOKENS.muted};
    border: 1px solid ${G4_TOKENS.line};
    border-radius: 4px;
    padding: 0 4px;
    white-space: nowrap;
  }

  &[data-state='running'] .st {
    color: ${G4_TOKENS.amber};
    border-color: ${G4_TOKENS.amber};
  }

  &[data-state='blocked'] .st {
    color: ${G4_TOKENS.rust};
    border-color: ${G4_TOKENS.rust};
  }

  &[data-state='succeeded'] .st {
    color: ${G4_TOKENS.ok};
    border-color: ${G4_TOKENS.ok};
  }

  .nm {
    min-width: 0;
    flex: 1 1 auto;
  }
`

const GovActions = styled.span`
  display: inline-flex;
  flex: none;
  gap: 3px;
`

const GovAction = styled.button<{ $danger?: boolean }>`
  height: 16px;
  padding: 0 4px;
  border: 1px solid ${(p) => (p.$danger ? G4_TOKENS.rust : G4_TOKENS.line)};
  border-radius: 4px;
  background: ${G4_TOKENS.raised};
  color: ${(p) => (p.$danger ? G4_TOKENS.rust : G4_TOKENS.muted)};
  font-size: 8.5px;
  line-height: 14px;
  cursor: pointer;

  &:hover {
    background: ${G4_TOKENS.raised2};
  }
`

const GovFoot = styled.div`
  font-size: 9px;
  color: ${G4_TOKENS.faint};
  font-variant-numeric: tabular-nums;
`

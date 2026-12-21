/** H-13a · 节点详情卡：claim / evidence / root（原样透传）+ state / owner / 成员 / meaning / action。 */
import styled from 'styled-components'
import { HSG, HSG_FONT, HSG_MONO } from '../theme'
import type { SceneDetail } from '../scene'

export interface DetailPanelProps {
  detail: SceneDetail | null
  onDrillMember: (id: string, label: string, kind: string) => void
  archived?: boolean
}

const FORBIDDEN_VIEW_LABELS = new Set(['active', 'supported'])

export function DetailPanel({ detail, onDrillMember, archived = false }: DetailPanelProps) {
  const labels = [...(detail?.labels ?? []), ...(detail?.conflict ? ['conflict'] : [])].filter(
    (label) => !FORBIDDEN_VIEW_LABELS.has(label.toLowerCase())
  )
  return (
    <Aside data-hsg-detail="true" data-hsg-detail-archived={archived ? 'true' : 'false'}>
      {archived ? (
        <ArchivedChip data-hsg-detail-archived-label="true">archived · 非活跃（只读）</ArchivedChip>
      ) : null}
      <Title data-hsg-detail-title="true">{detail ? detail.label : '未选择节点'}</Title>
      <Kind data-hsg-detail-kind="true">
        {detail ? `${detail.kindLabel} · ${detail.kind}` : '点击星团或宝石下钻'}
      </Kind>
      <State data-hsg-detail-state="true">
        {detail?.state
          ? `I=${detail.state.I} V=${detail.state.V} C=${detail.state.C} S=${detail.state.S}`
          : detail
            ? '无状态字段'
            : '—'}
      </State>
      <Proof data-hsg-proof="true">
        <dt>claim</dt>
        <dd data-hsg-claim="true">{detail?.claim ?? '—'}</dd>
        <dt>evidence</dt>
        <dd data-hsg-evidence="true">
          {detail && detail.evidence.length ? detail.evidence.join('\n') : '—'}
        </dd>
        <dt>root</dt>
        <dd data-hsg-root="true">{detail?.root ?? '—'}</dd>
      </Proof>
      <OwnerLine data-hsg-owner="true">
        owner: {detail?.owner ?? '—'} · at: {detail?.timestamp ?? '—'}
      </OwnerLine>
      <Chips data-hsg-labels="true">
        {labels.map((label, index) => (
          <Chip key={`${label}:${index}`}>{label}</Chip>
        ))}
      </Chips>
      {detail?.members.length ? (
        <Members data-hsg-members="true">
          {detail.members.map((member) => (
            <Member
              key={member.id}
              type="button"
              data-hsg-member={member.id}
              onClick={() => onDrillMember(member.id, member.label, member.kind)}>
              {member.kind} · {member.label}
            </Member>
          ))}
        </Members>
      ) : null}
      {detail?.meaning ? <Meaning data-hsg-meaning="true">meaning: {detail.meaning}</Meaning> : null}
      {detail?.action ? <ActionLine data-hsg-action="true">action: {detail.action}</ActionLine> : null}
      <Hint>远=簇 · 中=热锚点/异常 · 近=单宝石+卡+证明。指针下钻：按下→抬起→点击。</Hint>
    </Aside>
  )
}

const Aside = styled.aside`
  display: grid;
  align-content: start;
  gap: 6px;
  min-width: 0;
  width: 300px;
  flex: none;
  overflow: auto;
  padding: 12px 14px;
  border: 1px solid ${HSG.panelBorder};
  border-radius: 14px;
  background: ${HSG.panel};
  color: ${HSG.text};
  font-family: ${HSG_FONT};
`
const ArchivedChip = styled.div`
  justify-self: start;
  border: 1px solid rgba(251, 191, 36, 0.55);
  border-radius: 999px;
  padding: 1px 8px;
  color: ${HSG.warn};
  background: rgba(251, 191, 36, 0.08);
  font-size: 9.5px;
  letter-spacing: 0.05em;
`
const Title = styled.div`
  font-size: 14px;
  font-weight: 650;
  word-break: break-all;
`
const Kind = styled.div`
  font-size: 10.5px;
  color: ${HSG.muted};
`
const State = styled.div`
  padding: 6px 8px;
  border-radius: 7px;
  background: rgba(80, 120, 255, 0.12);
  color: #bcd2ff;
  font-family: ${HSG_MONO};
  font-size: 10px;
  word-break: break-all;
`
const Proof = styled.dl`
  display: grid;
  grid-template-columns: 58px 1fr;
  gap: 4px 8px;
  margin: 2px 0;
  font-size: 10.5px;

  dt {
    color: ${HSG.muted};
  }
  dd {
    margin: 0;
    word-break: break-all;
    white-space: pre-line;
    font-family: ${HSG_MONO};
    font-size: 10px;
  }
`
const OwnerLine = styled.div`
  font-size: 10px;
  color: ${HSG.muted};
  font-family: ${HSG_MONO};
  word-break: break-all;
`
const Chips = styled.div`
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
`
const Chip = styled.span`
  border: 1px solid rgba(255, 255, 255, 0.14);
  border-radius: 999px;
  padding: 1px 7px;
  color: ${HSG.muted};
  font-size: 9.5px;
`
const Members = styled.div`
  display: grid;
  gap: 3px;
`
const Member = styled.button`
  justify-self: start;
  border: 0;
  background: none;
  color: #c9d6f7;
  font: inherit;
  font-size: 10.5px;
  padding: 1px 0;
  cursor: pointer;
  text-align: left;
  &:hover {
    color: #fff;
    text-decoration: underline;
  }
`
const Meaning = styled.div`
  font-size: 11px;
  line-height: 1.5;
`
const ActionLine = styled.div`
  font-size: 11px;
  line-height: 1.5;
  color: #bfe0ff;
`
const Hint = styled.p`
  margin: 2px 0 0;
  font-size: 10.5px;
  color: ${HSG.muted};
  line-height: 1.5;
`

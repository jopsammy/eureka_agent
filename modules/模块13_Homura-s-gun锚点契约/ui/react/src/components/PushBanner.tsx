/** H-13a · push 卡：meaning/action 与热/关键簇 chips（点击下钻对应 cluster）。 */
import styled from 'styled-components'
import { HSG, HSG_FONT, HSG_MONO } from '../theme'
import type { ScenePush } from '../scene'

export interface PushBannerProps {
  push: ScenePush | null
  onItem: (key: string) => void
}

export function PushBanner({ push, onItem }: PushBannerProps) {
  if (!push) return null
  const attention = push.status === 'attention' || push.ok === false
  return (
    <Banner data-hsg-push="true" data-hsg-push-status={push.status} className={attention ? 'attention' : ''}>
      <Head>
        <strong data-hsg-push-status-text="true">闭合前信号 · {push.status}</strong>
        {push.note ? <Note>{push.note}</Note> : null}
        {push.remaining > 0 && !String(push.note ?? '').includes('还有') ? (
          <Remaining>还有 {push.remaining} 个簇未展开</Remaining>
        ) : null}
      </Head>
      <Line data-hsg-push-meaning="true">{push.meaning}</Line>
      <ActionLine data-hsg-push-action="true">{push.action}</ActionLine>
      {push.root ? <RootLine>root {push.root}</RootLine> : null}
      <Items>
        {push.items.map((item) => (
          <Chip
            key={item.key}
            type="button"
            data-hsg-push-item={item.key}
            data-hsg-push-critical={item.critical ? 'true' : 'false'}
            className={item.critical ? 'critical' : ''}
            title={`${item.meaning ?? ''}\n${item.action ?? ''}`}
            onClick={() => onItem(item.key)}>
            <ChipKey>{item.key}</ChipKey>
            <ChipCondition>{item.condition ?? ''}</ChipCondition>
          </Chip>
        ))}
      </Items>
    </Banner>
  )
}

const Banner = styled.section`
  display: grid;
  gap: 4px;
  flex: none;
  padding: 8px 12px;
  border: 1px solid ${HSG.panelBorder};
  border-radius: 12px;
  background: linear-gradient(100deg, rgba(20, 32, 66, 0.94), rgba(14, 22, 44, 0.9));
  color: ${HSG.text};
  font-family: ${HSG_FONT};
  font-size: 11px;

  &.attention {
    border-color: rgba(248, 113, 113, 0.5);
    box-shadow: inset 3px 0 0 ${HSG.critical};
  }
`
const Head = styled.div`
  display: flex;
  align-items: baseline;
  gap: 9px;
  flex-wrap: wrap;
  strong {
    color: ${HSG.warn};
    letter-spacing: 0.04em;
  }
  ${Banner}.attention & strong {
    color: ${HSG.critical};
  }
`
const Note = styled.span`
  color: ${HSG.muted};
`
const Remaining = styled.span`
  margin-left: auto;
  color: ${HSG.muted};
`
const Line = styled.p`
  margin: 0;
  line-height: 1.45;
`
const ActionLine = styled(Line)`
  color: #bfe0ff;
`
const RootLine = styled.div`
  font-family: ${HSG_MONO};
  font-size: 9px;
  color: rgba(142, 160, 200, 0.8);
  word-break: break-all;
`
const Items = styled.div`
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
`
const Chip = styled.button`
  display: inline-flex;
  gap: 5px;
  align-items: center;
  border: 1px solid rgba(255, 255, 255, 0.12);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.05);
  color: ${HSG.text};
  font: inherit;
  font-size: 9.5px;
  padding: 2px 8px;
  cursor: pointer;

  &.critical {
    border-color: rgba(248, 113, 113, 0.55);
    background: rgba(248, 113, 113, 0.12);
  }
  &:hover {
    border-color: ${HSG.accent};
  }
`
const ChipKey = styled.span`
  font-weight: 600;
`
const ChipCondition = styled.span`
  color: ${HSG.muted};
`

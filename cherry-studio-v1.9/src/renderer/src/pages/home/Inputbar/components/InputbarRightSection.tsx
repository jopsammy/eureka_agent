/**
 * 输入栏底栏右区（2026-12-09 人类位置修正）。
 *
 * 固定渲染顺序：`[rightToolbar…][contextUsageSlot][翻译][发送/停止]`。
 * 上下文用量小水杯从右数第三个，且与翻译/发送同处一个 flex row（不占额外行）。
 *
 * 抽为独立具名组件：① 使位置语义单一真相源；② 使 DOM 顺序可被测试直接钉住，
 * 无需挂载整个 InputbarCore 的重依赖。
 */
import type { FC, ReactNode } from 'react'
import styled from 'styled-components'

export interface InputbarRightSectionProps {
  rightToolbar?: ReactNode
  /** 右下角专用槽：位于 rightToolbar 之后、翻译/发送/停止之前。 */
  contextUsageSlot?: ReactNode
  extras: ReactNode
}

export const InputbarRightSection: FC<InputbarRightSectionProps> = ({ rightToolbar, contextUsageSlot, extras }) => (
  <RightSection data-testid="inputbar-right-section">
    {rightToolbar}
    {contextUsageSlot}
    {extras}
  </RightSection>
)

const RightSection = styled.div`
  display: flex;
  flex-direction: row;
  align-items: center;
  gap: 6px;
`

export default InputbarRightSection

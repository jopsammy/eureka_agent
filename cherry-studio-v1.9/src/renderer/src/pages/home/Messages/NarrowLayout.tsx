import { useSettings } from '@renderer/hooks/useSettings'
import type { FC, HTMLAttributes } from 'react'
import styled from 'styled-components'

interface Props extends HTMLAttributes<HTMLDivElement> {
  children: React.ReactNode
  /** F21 R14C：React 19 ref-as-prop 透传（滚动跟随的内容外壳 RO 观测目标；可选） */
  ref?: React.Ref<HTMLDivElement | null>
}

const NarrowLayout: FC<Props> = ({ children, ...props }) => {
  const { narrowMode } = useSettings()

  return (
    <Container className={`narrow-mode ${narrowMode ? 'active' : ''}`} {...props}>
      {children}
    </Container>
  )
}

const Container = styled.div`
  max-width: 100%;
  width: 100%;
  margin: 0 auto;
  position: relative;
  transition: max-width 0.3s ease-in-out;

  &.active {
    max-width: 800px;
  }
`

export default NarrowLayout

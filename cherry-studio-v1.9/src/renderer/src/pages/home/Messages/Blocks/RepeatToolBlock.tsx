import { ErrorBoundary } from '@renderer/components/ErrorBoundary'
import type { ToolMessageBlock } from '@renderer/types/newMessage'
import { Collapse, type CollapseProps } from 'antd'
import { ChevronRight } from 'lucide-react'
import React from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import MessageTools from '../Tools/MessageTools'
import ToolHeader from '../Tools/ToolHeader'
import BlockErrorFallback from './BlockErrorFallback'

const RepeatContainer = styled.div`
  width: 100%;
  max-width: 100%;

  /* Only style this nested collapse's direct children — outer ToolBlockGroup selectors
     are scoped to its own direct .ant-collapse, so no cross-pollution. */
  > .ant-collapse {
    background: transparent;
    border: none;
    width: 100%;

    > .ant-collapse-item {
      border: none !important;
      width: 100%;

      > .ant-collapse-header {
        box-sizing: border-box !important;
        height: 38px !important;
        min-height: 38px !important;
        padding: 0 !important;
        background: var(--color-background);
        border: 0.5px solid var(--color-border);
        border-radius: 10px !important;
        display: flex !important;
        align-items: center !important;

        .ant-collapse-expand-icon {
          width: 40px;
          height: 38px !important;
          padding: 0 !important;
          margin-inline-start: 0 !important;
          display: flex !important;
          align-items: center;
          justify-content: center;
        }

        .ant-collapse-header-text {
          height: 38px !important;
          min-width: 0;
          display: flex !important;
          align-items: center !important;
          flex: 1 !important;
        }
      }

      > .ant-collapse-content {
        border: none;
        background: transparent;
        width: 100%;

        > .ant-collapse-content-box {
          padding: 10px 0 0 0 !important;
          display: flex;
          flex-direction: column;
          gap: 10px;
          width: 100%;
        }
      }
    }
  }
`

const RepeatItem = styled.div<{ $isCompleted: boolean }>`
  opacity: ${(props) => (props.$isCompleted ? 0.7 : 1)};
  transition: opacity 0.2s;
  width: 100%;

  .message-thought-container {
    margin-bottom: 0;
  }
`

const ExpandIcon = styled(ChevronRight)<{ $isActive?: boolean }>`
  transition: transform 0.2s;
  transform: ${({ $isActive }) => ($isActive ? 'rotate(90deg)' : 'rotate(0deg)')};
`

interface Props {
  toolName: string
  blocks: ToolMessageBlock[]
}

const RepeatToolBlock: React.FC<Props> = ({ toolName, blocks }) => {
  const { t } = useTranslation()

  const items: CollapseProps['items'] = [
    {
      key: 'repeat-tool',
      label: (
        <ToolHeader
          toolName={toolName}
          variant="collapse-label"
          showStatus={false}
          stats={t('message.tools.repeatCount', { count: blocks.length })}
        />
      ),
      children: (
        <>
          {blocks.map((block) => (
            <RepeatItem key={block.id} data-block-id={block.id} $isCompleted>
              <ErrorBoundary fallbackComponent={BlockErrorFallback}>
                <MessageTools block={block} />
              </ErrorBoundary>
            </RepeatItem>
          ))}
        </>
      )
    }
  ]

  return (
    <RepeatContainer>
      <Collapse
        ghost
        size="small"
        expandIconPosition="end"
        items={items}
        expandIcon={({ isActive }) => (
          <ExpandIcon $isActive={isActive} size={18} color="var(--color-text-3)" strokeWidth={1.5} />
        )}
      />
    </RepeatContainer>
  )
}

export default React.memo(RepeatToolBlock)

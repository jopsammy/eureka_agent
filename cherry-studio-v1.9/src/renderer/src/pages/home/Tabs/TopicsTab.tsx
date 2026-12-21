import type { TopicSessionState } from '@renderer/hooks/useTopicState'
import type { Assistant, Topic } from '@renderer/types'
import type { FC } from 'react'

import { Topics } from './components/Topics'

interface Props {
  assistant: Assistant
  activeTopic: Topic
  setActiveTopic: (topic: Topic) => void
  position: 'left' | 'right'
  /** f28 C5（2026-11-03）：回滚/分叉态只读选择器（由 `Tabs/index.tsx` 透传）。 */
  getSessionState?: (topic: Topic) => TopicSessionState | null
}

const TopicsTab: FC<Props> = (props) => {
  return <Topics {...props} />
}

export default TopicsTab

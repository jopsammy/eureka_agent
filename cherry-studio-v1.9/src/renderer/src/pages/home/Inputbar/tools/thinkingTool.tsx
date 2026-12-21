import ThinkingButton from '@renderer/pages/home/Inputbar/tools/components/ThinkingButton'
import { defineTool, registerTool, TopicType } from '@renderer/pages/home/Inputbar/types'

const thinkingTool = defineTool({
  key: 'thinking',
  label: (t) => t('chat.input.thinking.label'),
  visibleInScopes: [TopicType.Chat, TopicType.Session],
  // 一般性（2026-12-10 实测修复）：显隐不再由 isReasoningModel / session 在场预先拦截，
  // 一律放行；实际是否显示由 ThinkingButton 依核 catalog 决定
  // （有合法档位 → 统一档位控件；无档 / 不可达 → Legacy 旧行为）。
  condition: () => true,
  render: ({ assistant, model, quickPanel, session, scope }) => (
    <ThinkingButton
      quickPanel={quickPanel}
      scope={scope}
      model={model}
      assistantId={assistant.id}
      reasoningEffort={session?.reasoningEffort}
      onReasoningEffortChange={session?.onReasoningEffortChange}
      reasoningLevel={session?.reasoningLevel}
      onReasoningLevelChange={session?.onReasoningLevelChange}
    />
  )
})

registerTool(thinkingTool)

export default thinkingTool

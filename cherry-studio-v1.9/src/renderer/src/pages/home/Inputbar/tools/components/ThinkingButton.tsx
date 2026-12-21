import { ActionIconButton } from '@renderer/components/Buttons'
import {
  MdiLightbulbAutoOutline,
  MdiLightbulbOffOutline,
  MdiLightbulbOn,
  MdiLightbulbOn30,
  MdiLightbulbOn50,
  MdiLightbulbOn80,
  MdiLightbulbOn90,
  MdiLightbulbQuestion
} from '@renderer/components/Icons/SVGIcon'
import { QuickPanelReservedSymbol, useQuickPanel } from '@renderer/components/QuickPanel'
import {
  getThinkModelType,
  isDoubaoThinkingAutoModel,
  isFixedReasoningModel,
  isGPT5SeriesReasoningModel,
  isOpenAIWebSearchModel,
  MODEL_SUPPORTED_OPTIONS
} from '@renderer/config/models'
import { useAssistant } from '@renderer/hooks/useAssistant'
import { type InputbarScope, type ToolQuickPanelApi, TopicType } from '@renderer/pages/home/Inputbar/types'
import {
  isReasoningLevel,
  loadProviderCatalog,
  parseModelRef,
  type ReasoningAvailability,
  type ReasoningAvailabilityStatus,
  type ReasoningCatalog,
  type ReasoningCatalogState,
  type ReasoningLevel,
  reasoningLevelToThinkingOption,
  type ResolvedReasoningCapability,
  resolveReasoningAvailability,
  thinkingOptionToReasoningLevel
} from '@renderer/services/agentReasoningLevel'
import type { Model, ThinkingOption } from '@renderer/types'
import { Tooltip } from 'antd'
import type { FC, ReactElement } from 'react'
import { useCallback, useEffect, useMemo, useState } from 'react'
import { useTranslation } from 'react-i18next'

interface Props {
  quickPanel: ToolQuickPanelApi
  /** 兼容 agent 会话（assistant.model 运行时可能是字符串 `provider:model`）与 Chat（Model 对象）。 */
  model: Model | string
  assistantId: string
  /** 输入栏 scope；agent 会话必须以它为准（不能只凭回调是否存在判断）。 */
  scope?: InputbarScope
  // Controlled mode: external state management (for agent sessions)
  reasoningEffort?: ThinkingOption
  onReasoningEffortChange?: (option: ThinkingOption) => void
  // eureka agent 会话：统一思考档位（catalog 驱动；缺省 = Chatbox 非受控）
  reasoningLevel?: ReasoningLevel
  onReasoningLevelChange?: (level: ReasoningLevel) => void
}

/**
 * 思考档位按钮（一般性入口，Chat / Agent 通用）。
 *
 * 可见性不再由 condition 预先拦截；本控件从核 catalog 取合法档位：
 * - 有合法档位 → 统一档位菜单（Chat 与 Agent 都显示）；
 * - 无档 / catalog 不可达 → `LegacyThinkingButton`（Chat 旧行为；字符串 model 即隐藏）。
 *
 * 两条语义分支（受控 agent / 非受控 chatbox）各自持有 hooks，避免 agent 会话调用
 * `useAssistant`（后端不存在对应 assistant 时会抛错）。不复制任何 provider 方言表。
 */
const ThinkingButton: FC<Props> = (props): ReactElement | null => {
  const isAgentScope = props.scope === TopicType.Session
  const hasControlledLevel = typeof props.onReasoningLevelChange === 'function'
  // agent 会话以 scope 为准：sessionData 未就绪时 onReasoningLevelChange 可能缺失，
  // 此时仍不得走 Chat 分支（会调用不存在的 assistant → useAssistant 抛错 → ErrorBoundary）。
  if (isAgentScope || (props.scope === undefined && hasControlledLevel)) {
    return <AgentReasoningControl {...props} />
  }
  return <ChatReasoningControl {...props} />
}

/** model → 稳定 modelKey（避免对象身份变化触发无限重拉）。 */
function toModelKey(model: Model | string | null | undefined): string {
  if (typeof model === 'string') return model.trim()
  if (model && typeof model === 'object') {
    const m = model as Model
    return `${m.provider ?? ''}:${m.id ?? ''}`
  }
  return ''
}

/**
 * 共享：拉核 catalog（有界重试 + 手动 refresh）→ 解析该 model 的五态可用性。
 * 失败后 1.5s 自动重试一次（有界）；点击灰色按钮经 `refresh` 手动重试。
 */
function useReasoningCapability(model: Model | string): { availability: ReasoningAvailability; refresh: () => void } {
  const modelKey = useMemo(() => toModelKey(model), [model])
  const [catalog, setCatalog] = useState<ReasoningCatalog | null>(null)
  const [catalogState, setCatalogState] = useState<ReasoningCatalogState>('loading')
  const [reloadToken, setReloadToken] = useState(0)
  const refresh = useCallback(() => setReloadToken((n) => n + 1), [])

  useEffect(() => {
    let alive = true
    setCatalogState('loading')
    const getter = window.api?.eurekaProviderCatalog?.get
    if (typeof getter !== 'function') {
      setCatalog(null)
      setCatalogState('unavailable')
      return () => {
        alive = false
      }
    }
    loadProviderCatalog(() => getter(), { retries: 1, retryDelayMs: 1500 })
      .then((value) => {
        if (!alive) return
        setCatalog(value)
        setCatalogState(value ? 'ready' : 'unavailable')
      })
      .catch(() => {
        if (!alive) return
        setCatalog(null)
        setCatalogState('unavailable')
      })
    return () => {
      alive = false
    }
  }, [reloadToken, modelKey])

  const identity = useMemo(() => parseModelRef(modelKey), [modelKey])
  const availability = useMemo(
    () => resolveReasoningAvailability(catalog, identity.providerId, identity.modelId, catalogState),
    [catalog, identity, catalogState]
  )

  return { availability, refresh }
}

/** Agent（受控）：档位来自 reasoningLevel prop；选择回调 onReasoningLevelChange。绝不返回 null（无档 → 灰色灯泡）。 */
const AgentReasoningControl: FC<Props> = (props): ReactElement | null => {
  const { availability, refresh } = useReasoningCapability(props.model)
  if (!availability.capability) {
    return <ReasoningUnavailableButton status={availability.status} onRetry={refresh} />
  }
  const currentLevel: ReasoningLevel = isReasoningLevel(props.reasoningLevel) ? props.reasoningLevel : 'auto'
  return (
    <ReasoningMenu
      quickPanel={props.quickPanel}
      capability={availability.capability}
      currentLevel={currentLevel}
      onSelect={(level) => props.onReasoningLevelChange?.(level)}
    />
  )
}

/** Chat（非受控）：真实 catalog 档位 → 统一菜单；fallback / 无档 → Legacy（旧行为，不空白）；无 model → 灰色。 */
const ChatReasoningControl: FC<Props> = ({ quickPanel, model, assistantId }): ReactElement | null => {
  const { availability, refresh } = useReasoningCapability(model)
  const { assistant, updateAssistantSettings } = useAssistant(assistantId)
  const capability = availability.capability
  if (!capability || capability.source === 'fallback') {
    if (availability.status === 'no-model') return <ReasoningUnavailableButton status="no-model" onRetry={refresh} />
    return <LegacyThinkingButton quickPanel={quickPanel} model={model} assistantId={assistantId} />
  }
  const currentLevel = thinkingOptionToReasoningLevel(assistant?.settings?.reasoning_effort)
  const onSelect = (level: ReasoningLevel) => {
    const option = reasoningLevelToThinkingOption(level)
    updateAssistantSettings({
      reasoning_effort: option,
      reasoning_effort_cache: option,
      qwenThinkMode: option !== 'none'
    })
  }
  return (
    <ReasoningMenu quickPanel={quickPanel} capability={capability} currentLevel={currentLevel} onSelect={onSelect} />
  )
}

/** 灰色灯泡（无档 / 加载 / 不可达 / 无 model / 未声明）：始终可见，点击 refresh。 */
const ReasoningUnavailableButton: FC<{
  status: ReasoningAvailabilityStatus
  onRetry: () => void
}> = ({ status, onRetry }): ReactElement => {
  const { t } = useTranslation()
  const title =
    status === 'loading'
      ? t('eureka.reasoning.loading')
      : status === 'no-model'
        ? t('eureka.reasoning.noModel')
        : status === 'unsupported'
          ? t('eureka.reasoning.unsupported')
          : t('eureka.reasoning.unavailable')
  return (
    <Tooltip placement="top" title={title} mouseLeaveDelay={0} arrow>
      <ActionIconButton
        onClick={onRetry}
        active={false}
        aria-label={title}
        aria-pressed={false}
        style={{ opacity: 0.5 }}>
        <MdiLightbulbQuestion className="icon" width={18} height={18} style={{ marginTop: -2 }} />
      </ActionIconButton>
    </Tooltip>
  )
}

interface MenuProps {
  quickPanel: ToolQuickPanelApi
  capability: ResolvedReasoningCapability
  currentLevel: ReasoningLevel
  onSelect: (level: ReasoningLevel) => void
}

/** 统一档位菜单（纯呈现；无 assistant/store 依赖）。 */
const ReasoningMenu: FC<MenuProps> = ({ quickPanel, capability, currentLevel, onSelect }): ReactElement => {
  const { t } = useTranslation()
  const quickPanelHook = useQuickPanel()
  const isFallback = capability.source === 'fallback'
  const menuTitle = isFallback
    ? `${t('eureka.reasoning.label')} · ${t('eureka.reasoning.fallback')}`
    : t('eureka.reasoning.label')

  const levels = useMemo<ReasoningLevel[]>(() => {
    return ['auto', ...capability.levels.filter((level) => level !== 'auto')]
  }, [capability])

  const levelLabel = useCallback(
    (level: ReasoningLevel): string => {
      switch (level) {
        case 'auto':
          return t('eureka.reasoning.auto')
        case 'off':
          return t('eureka.reasoning.off')
        case 'low':
          return t('eureka.reasoning.low')
        case 'medium':
          return t('eureka.reasoning.medium')
        case 'high':
          return t('eureka.reasoning.high')
        case 'max':
          return t('eureka.reasoning.max')
        default:
          return String(level)
      }
    },
    [t]
  )

  const panelItems = useMemo(() => {
    return levels.map((level) => {
      const annotations: string[] = []
      if (capability.approximate[level]) annotations.push(t('eureka.reasoning.approximate'))
      if (level === 'off' && !capability.closable) annotations.push(t('eureka.reasoning.notClosable'))
      if (isFallback) annotations.push(t('eureka.reasoning.fallback'))
      const baseDesc = levelLabel(level)
      return {
        level,
        label: levelLabel(level),
        description: annotations.length > 0 ? `${baseDesc} · ${annotations.join(' · ')}` : baseDesc,
        icon: ThinkingIcon({ option: level }),
        isSelected: currentLevel === level,
        action: () => onSelect(level)
      }
    })
  }, [levels, capability, currentLevel, onSelect, levelLabel, t, isFallback])

  const openQuickPanel = useCallback(() => {
    quickPanelHook.open({
      title: menuTitle,
      list: panelItems,
      symbol: QuickPanelReservedSymbol.Thinking
    })
  }, [quickPanelHook, panelItems, menuTitle])

  useEffect(() => {
    const disposeMenu = quickPanel.registerRootMenu([
      {
        label: menuTitle,
        description: '',
        icon: ThinkingIcon({ option: currentLevel }),
        isMenu: true,
        action: () => openQuickPanel()
      }
    ])
    const disposeTrigger = quickPanel.registerTrigger(QuickPanelReservedSymbol.Thinking, () => openQuickPanel())
    return () => {
      disposeMenu()
      disposeTrigger()
    }
  }, [currentLevel, openQuickPanel, quickPanel, menuTitle])

  return (
    <Tooltip placement="top" title={menuTitle} mouseLeaveDelay={0} arrow>
      <ActionIconButton
        onClick={openQuickPanel}
        active={currentLevel !== 'off'}
        aria-label={menuTitle}
        aria-pressed={currentLevel !== 'off'}>
        {ThinkingIcon({ option: currentLevel })}
      </ActionIconButton>
    </Tooltip>
  )
}

/**
 * Chat 旧行为回退（catalog 无档 / 不可达时）。字符串 model（agent 会话）直接隐藏，
 * 其余交给 `LegacyThinkingButtonInner`（既有实现，行为零变更）。
 */
const LegacyThinkingButton: FC<Props> = (props): ReactElement | null => {
  if (typeof props.model === 'string') return null
  return <LegacyThinkingButtonInner {...props} />
}

const LegacyThinkingButtonInner: FC<Props> = ({
  quickPanel,
  model,
  assistantId,
  reasoningEffort: controlledEffort,
  onReasoningEffortChange
}): ReactElement => {
  const { t } = useTranslation()
  const quickPanelHook = useQuickPanel()
  const isControlled = controlledEffort !== undefined
  const { assistant, updateAssistantSettings } = useAssistant(assistantId)
  // 旧路径仅在 Chat（model 为 Model 对象）使用；此处类型收窄（agent 会话走 catalog 路径）。
  const modelObj = model as Model

  const currentReasoningEffort = useMemo(() => {
    if (isControlled) return controlledEffort
    return assistant.settings?.reasoning_effort || 'none'
  }, [isControlled, controlledEffort, assistant.settings?.reasoning_effort])

  // 确定当前模型支持的选项类型
  const modelType = useMemo(() => getThinkModelType(modelObj), [modelObj])

  const isFixedReasoning = isFixedReasoningModel(modelObj)

  // 获取当前模型支持的选项
  const supportedOptions: ThinkingOption[] = useMemo(() => {
    if (modelType === 'doubao') {
      if (isDoubaoThinkingAutoModel(modelObj)) {
        return ['none', 'auto', 'high']
      }
      return ['none', 'high']
    }
    return MODEL_SUPPORTED_OPTIONS[modelType]
  }, [modelObj, modelType])

  const onThinkingChange = useCallback(
    (option: ThinkingOption) => {
      const isEnabled = option !== 'none'

      if (isControlled) {
        onReasoningEffortChange?.(option)
        return
      }

      if (!isEnabled) {
        updateAssistantSettings({
          reasoning_effort: option,
          reasoning_effort_cache: option,
          qwenThinkMode: false
        })
        return
      }
      if (
        isOpenAIWebSearchModel(modelObj) &&
        isGPT5SeriesReasoningModel(modelObj) &&
        assistant.enableWebSearch &&
        option === 'minimal'
      ) {
        window.toast.warning(t('chat.web_search.warning.openai'))
        return
      }
      updateAssistantSettings({
        reasoning_effort: option,
        reasoning_effort_cache: option,
        qwenThinkMode: true
      })
    },
    [isControlled, onReasoningEffortChange, updateAssistantSettings, assistant.enableWebSearch, modelObj, t]
  )

  const reasoningEffortOptionLabelMap = {
    default: t('assistants.settings.reasoning_effort.default'),
    none: t('assistants.settings.reasoning_effort.off'),
    minimal: t('assistants.settings.reasoning_effort.minimal'),
    high: t('assistants.settings.reasoning_effort.high'),
    low: t('assistants.settings.reasoning_effort.low'),
    medium: t('assistants.settings.reasoning_effort.medium'),
    auto: t('assistants.settings.reasoning_effort.auto'),
    xhigh: t('assistants.settings.reasoning_effort.xhigh')
  } as const satisfies Record<ThinkingOption, string>

  const reasoningEffortDescriptionMap = {
    default: t('assistants.settings.reasoning_effort.default_description'),
    none: t('assistants.settings.reasoning_effort.off_description'),
    minimal: t('assistants.settings.reasoning_effort.minimal_description'),
    low: t('assistants.settings.reasoning_effort.low_description'),
    medium: t('assistants.settings.reasoning_effort.medium_description'),
    high: t('assistants.settings.reasoning_effort.high_description'),
    xhigh: t('assistants.settings.reasoning_effort.xhigh_description'),
    auto: t('assistants.settings.reasoning_effort.auto_description')
  } as const satisfies Record<ThinkingOption, string>

  const panelItems = useMemo(() => {
    // 使用表中定义的选项创建UI选项
    return supportedOptions.map((option) => ({
      level: option,
      label: reasoningEffortOptionLabelMap[option],
      description: reasoningEffortDescriptionMap[option],
      icon: ThinkingIcon({ option }),
      isSelected: currentReasoningEffort === option,
      action: () => onThinkingChange(option)
    }))
  }, [
    supportedOptions,
    reasoningEffortOptionLabelMap,
    reasoningEffortDescriptionMap,
    currentReasoningEffort,
    onThinkingChange
  ])

  const isThinkingEnabled =
    currentReasoningEffort !== undefined && currentReasoningEffort !== 'none' && currentReasoningEffort !== 'default'

  // Check if model supports multiple thinking levels (more than one of: low, medium, high, xhigh, minimal)
  const hasMultipleLevels = useMemo(() => {
    return supportedOptions.filter((opt) => ['low', 'medium', 'high', 'xhigh', 'minimal'].includes(opt)).length > 1
  }, [supportedOptions])

  const disableThinking = useCallback(() => {
    onThinkingChange('none')
  }, [onThinkingChange])

  const openQuickPanel = useCallback(() => {
    quickPanelHook.open({
      title: t('assistants.settings.reasoning_effort.label'),
      list: panelItems,
      symbol: QuickPanelReservedSymbol.Thinking
    })
  }, [quickPanelHook, panelItems, t])

  const handleOpenQuickPanel = useCallback(() => {
    if (isFixedReasoning) return

    if (quickPanelHook.isVisible && quickPanelHook.symbol === QuickPanelReservedSymbol.Thinking) {
      quickPanelHook.close()
      return
    }

    // If model has only single level (doesn't support multiple levels), directly disable thinking
    if (isThinkingEnabled && supportedOptions.includes('none') && !hasMultipleLevels) {
      disableThinking()
      return
    }
    openQuickPanel()
  }, [
    openQuickPanel,
    quickPanelHook,
    isThinkingEnabled,
    supportedOptions,
    hasMultipleLevels,
    disableThinking,
    isFixedReasoning
  ])

  useEffect(() => {
    if (isFixedReasoning) return

    const disposeMenu = quickPanel.registerRootMenu([
      {
        label: t('assistants.settings.reasoning_effort.label'),
        description: '',
        icon: ThinkingIcon({ option: currentReasoningEffort }),
        isMenu: true,
        action: () => openQuickPanel()
      }
    ])

    const disposeTrigger = quickPanel.registerTrigger(QuickPanelReservedSymbol.Thinking, () => openQuickPanel())

    return () => {
      disposeMenu()
      disposeTrigger()
    }
  }, [currentReasoningEffort, openQuickPanel, quickPanel, t, isFixedReasoning])

  // Determine tooltip label, consistent with handleOpenQuickPanel behavior:
  // - Fixed reasoning models: always show "Thinking"
  // - Multi-level models: always show "Reasoning Effort" (opens panel)
  // - Single-level models: show "Close" when thinking enabled, otherwise "Reasoning Effort"
  const ariaLabel = isFixedReasoning
    ? t('chat.input.thinking.label')
    : hasMultipleLevels || !isThinkingEnabled
      ? t('assistants.settings.reasoning_effort.label')
      : t('common.close')

  return (
    <Tooltip placement="top" title={ariaLabel} mouseLeaveDelay={0} arrow>
      <ActionIconButton
        onClick={handleOpenQuickPanel}
        active={isFixedReasoning || currentReasoningEffort !== 'none'}
        aria-label={ariaLabel}
        aria-pressed={currentReasoningEffort !== 'none'}
        style={isFixedReasoning ? { cursor: 'default' } : undefined}>
        {ThinkingIcon({ option: currentReasoningEffort, isFixedReasoning })}
      </ActionIconButton>
    </Tooltip>
  )
}

const ThinkingIcon = (props: { option?: ThinkingOption | ReasoningLevel; isFixedReasoning?: boolean }) => {
  let IconComponent: React.FC<React.SVGProps<SVGSVGElement>> | null = null
  if (props.isFixedReasoning) {
    IconComponent = MdiLightbulbAutoOutline
  } else {
    switch (props.option) {
      case 'minimal':
        IconComponent = MdiLightbulbOn30
        break
      case 'low':
        IconComponent = MdiLightbulbOn50
        break
      case 'medium':
        IconComponent = MdiLightbulbOn80
        break
      case 'high':
        IconComponent = MdiLightbulbOn90
        break
      case 'xhigh':
        IconComponent = MdiLightbulbOn
        break
      case 'max':
        IconComponent = MdiLightbulbOn
        break
      case 'auto':
        IconComponent = MdiLightbulbAutoOutline
        break
      case 'none':
        IconComponent = MdiLightbulbOffOutline
        break
      case 'off':
        IconComponent = MdiLightbulbOffOutline
        break
      case 'default':
      default:
        IconComponent = MdiLightbulbQuestion
        break
    }
  }

  return <IconComponent className="icon" width={18} height={18} style={{ marginTop: -2 }} />
}

export default ThinkingButton

import { PlusOutlined } from '@ant-design/icons'
import { loggerService } from '@logger'
import { Sortable, useDndReorder } from '@renderer/components/dnd'
import EurekaMarkMini from '@renderer/components/Eureka/EurekaMarkMini'
import MadokaSwitch from '@renderer/components/Eureka/MadokaSwitch'
import ModelFallbackBanner from '@renderer/components/Eureka/ModelFallbackBanner'
import HorizontalScrollContainer from '@renderer/components/HorizontalScrollContainer'
import { isLinux, isMac } from '@renderer/config/constant'
import { allMinApps } from '@renderer/config/minapps'
import { useTheme } from '@renderer/context/ThemeProvider'
import { useCreateDefaultSession } from '@renderer/hooks/agents/useCreateDefaultSession'
import { useFullscreen } from '@renderer/hooks/useFullscreen'
import { useMinappPopup } from '@renderer/hooks/useMinappPopup'
import { useMinapps } from '@renderer/hooks/useMinapps'
import { useSettings } from '@renderer/hooks/useSettings'
import { getThemeModeLabel, getTitleLabel } from '@renderer/i18n/label'
import tabsService from '@renderer/services/TabsService'
import { useAppDispatch, useAppSelector } from '@renderer/store'
import { armPlanMode, disarmPlanMode, requestAutoSend } from '@renderer/store/runtime'
import type { Tab } from '@renderer/store/tabs'
import { addTab, removeTab, setActiveTab, setTabs } from '@renderer/store/tabs'
import type { MinAppType } from '@renderer/types'
import { ThemeMode } from '@renderer/types'
import { classNames } from '@renderer/utils'
import { Tooltip } from 'antd'
import type { LRUCache } from 'lru-cache'
import {
  Compass,
  FileSearch,
  Folder,
  Home,
  Languages,
  LayoutGrid,
  ListChecks,
  Monitor,
  Moon,
  NotepadText,
  Palette,
  Settings,
  Sparkle,
  Sun,
  X
} from 'lucide-react'
import { useCallback, useEffect, useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import { useLocation, useNavigate } from 'react-router-dom'
import styled from 'styled-components'

import MinAppIcon from '../Icons/MinAppIcon'
import MinAppTabsPool from '../MinApp/MinAppTabsPool'
import WindowControls from '../WindowControls'

interface TabsContainerProps {
  children: React.ReactNode
}

const logger = loggerService.withContext('TabContainer')

// GUI 2026-12-02：规划入口 = armed 态（凹入直到发送）；整理进展 = 一次性自动发送请求。
// 具体 prompt 组装 / 特殊块包裹 / 自动发送消费在 AgentSessionInputbar（L-Plan 写面）。
const makeAutoSendRequestId = (): string =>
  typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
    ? crypto.randomUUID()
    : `align-${Date.now()}-${Math.random().toString(36).slice(2)}`

const getTabIcon = (
  tabId: string,
  minapps: MinAppType[],
  minAppsCache?: LRUCache<string, MinAppType>
): React.ReactNode | undefined => {
  // Check if it's a minapp tab (format: apps:appId)
  if (tabId.startsWith('apps:')) {
    const appId = tabId.replace('apps:', '')
    let app = [...allMinApps, ...minapps].find((app) => app.id === appId)

    // If not found in permanent apps, search in temporary apps cache
    // The cache stores apps opened via openSmartMinapp() for top navbar mode
    // These are temporary MinApps that were opened but not yet saved to user's config
    // The cache is LRU (Least Recently Used) with max size from settings
    // Cache validity: Apps in cache are currently active/recently used, not outdated
    if (!app && minAppsCache) {
      app = minAppsCache.get(appId)

      // Defensive programming: If app not found in cache but tab exists,
      // the cache entry may have been evicted due to LRU policy
      // Log warning for debugging potential sync issues
      if (!app) {
        logger.warn(`MinApp ${appId} not found in cache, using fallback icon`)
      }
    }

    if (app) {
      return <MinAppIcon size={14} app={app} />
    }

    // Fallback: If no app found (cache evicted), show default icon
    return <LayoutGrid size={14} />
  }

  // TODO: Add TabId as type instead of string
  switch (tabId) {
    case 'home':
      return <Home size={14} />
    case 'agents':
      // f30 B6 D5b（U3b，人类「火箭弃用/从 logo 动手」）：工作区 tab 采用品牌 mini mark
      return <EurekaMarkMini size={14} />
    case 'store':
      return <Sparkle size={14} />
    case 'translate':
      return <Languages size={14} />
    case 'paintings':
      return <Palette size={14} />
    case 'apps':
      return <LayoutGrid size={14} />
    case 'notes':
      return <NotepadText size={14} />
    case 'knowledge':
      return <FileSearch size={14} />
    case 'files':
      return <Folder size={14} />
    case 'settings':
      return <Settings size={14} />
    default:
      return null
  }
}

let lastSettingsPath = '/settings/provider'
const specialTabs = ['launchpad', 'settings']

const TabsContainer: React.FC<TabsContainerProps> = ({ children }) => {
  const location = useLocation()
  const navigate = useNavigate()
  const dispatch = useAppDispatch()
  const tabs = useAppSelector((state) => state.tabs.tabs)
  const activeTabId = useAppSelector((state) => state.tabs.activeTabId)
  const activeAgentId = useAppSelector((state) => state.runtime.chat.activeAgentId)
  const activeSessionIdMap = useAppSelector((state) => state.runtime.chat.activeSessionIdMap)
  const planMode = useAppSelector((state) => state.runtime.planMode)
  const madokaEnabled = useAppSelector((state) => state.settings.madokaEnabled)
  const { createDefaultSession } = useCreateDefaultSession(activeAgentId)
  const activeSessionId = activeAgentId ? (activeSessionIdMap[activeAgentId] ?? null) : null
  const isFullscreen = useFullscreen()
  const { settedTheme, toggleTheme } = useTheme()
  const { hideMinappPopup, minAppsCache } = useMinappPopup()
  const { minapps } = useMinapps()
  const { useSystemTitleBar } = useSettings()
  const { t } = useTranslation()

  const getTabId = (path: string): string => {
    if (path === '/') return 'home'
    const segments = path.split('/')
    // Handle minapp paths: /apps/appId -> apps:appId
    if (segments[1] === 'apps' && segments[2]) {
      return `apps:${segments[2]}`
    }
    return segments[1] // 获取第一个路径段作为 id
  }

  const getTabTitle = (tabId: string): string => {
    // Check if it's a minapp tab
    if (tabId.startsWith('apps:')) {
      const appId = tabId.replace('apps:', '')
      let app = [...allMinApps, ...minapps].find((app) => app.id === appId)

      // If not found in permanent apps, search in temporary apps cache
      // This ensures temporary MinApps display proper titles while being used
      // The LRU cache automatically manages app lifecycle and prevents memory leaks
      if (!app && minAppsCache) {
        app = minAppsCache.get(appId)

        // Defensive programming: If app not found in cache but tab exists,
        // the cache entry may have been evicted due to LRU policy
        if (!app) {
          logger.warn(`MinApp ${appId} not found in cache, using fallback title`)
        }
      }

      // Return app name if found, otherwise use fallback with appId
      return app ? app.name : `MinApp-${appId}`
    }
    return getTitleLabel(tabId)
  }

  const shouldCreateTab = (path: string) => {
    if (path === '/') return false
    if (path === '/settings') return false
    return !tabs.some((tab) => tab.id === getTabId(path))
  }

  const removeSpecialTabs = useCallback(() => {
    specialTabs.forEach((tabId) => {
      if (activeTabId !== tabId) {
        dispatch(removeTab(tabId))
      }
    })
  }, [activeTabId, dispatch])

  useEffect(() => {
    const tabId = getTabId(location.pathname)
    const currentTab = tabs.find((tab) => tab.id === tabId)

    if (!currentTab && shouldCreateTab(location.pathname)) {
      dispatch(addTab({ id: tabId, path: location.pathname }))
    } else if (currentTab) {
      dispatch(setActiveTab(currentTab.id))
    }

    // 当访问设置页面时，记录路径
    if (location.pathname.startsWith('/settings/')) {
      lastSettingsPath = location.pathname
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [dispatch, location.pathname])

  useEffect(() => {
    removeSpecialTabs()
  }, [removeSpecialTabs])

  const closeTab = (tabId: string) => {
    tabsService.closeTab(tabId)
  }

  const handleAddTab = () => {
    hideMinappPopup()
    navigate('/launchpad')
  }

  const handleSettingsClick = () => {
    hideMinappPopup()
    navigate(lastSettingsPath)
  }

  const handleTabClick = (tab: Tab) => {
    hideMinappPopup()
    navigate(tab.path)
  }

  // GUI 2026-12-02：规划入口 = armed 态（点击后按钮凹入直到发送；再次点击可取消）。
  // 无活跃会话时先走既有 useCreateDefaultSession 建默认会话，保证输入栏可挂载。
  const handlePlanEntry = useCallback(async () => {
    if (planMode.armed) {
      dispatch(disarmPlanMode())
      return
    }
    if (!activeAgentId) {
      navigate('/agents')
      return
    }
    let sessionId = activeSessionId
    if (!sessionId) {
      const created = await createDefaultSession()
      sessionId = created?.id ?? null
    }
    dispatch(armPlanMode({ agentId: activeAgentId, sessionId }))
    navigate('/agents')
  }, [activeAgentId, activeSessionId, createDefaultSession, dispatch, navigate, planMode.armed])

  // GUI 2026-12-02：整理进展 = 点击后无需人类操作、直接自动发送（等同注入一次并 Enter）。
  // 不清 activeSessionId；无活跃会话时先建默认会话，再投递一次性自动发送请求。
  const handleAlignEntry = useCallback(async () => {
    if (!activeAgentId) {
      navigate('/agents')
      return
    }
    if (!activeSessionId) {
      await createDefaultSession()
    }
    dispatch(
      requestAutoSend({
        id: makeAutoSendRequestId(),
        agentId: activeAgentId,
        prompt: t('eureka.f25.alignEntry.prompt')
      })
    )
    navigate('/agents')
  }, [activeAgentId, activeSessionId, createDefaultSession, dispatch, navigate, t])

  const visibleTabs = useMemo(() => tabs.filter((tab) => !specialTabs.includes(tab.id)), [tabs])

  const { onSortEnd } = useDndReorder<Tab>({
    originalList: tabs,
    filteredList: visibleTabs,
    onUpdate: (newTabs) => dispatch(setTabs(newTabs)),
    itemKey: 'id'
  })

  return (
    <Container>
      <TabsBar $isFullscreen={isFullscreen}>
        {/* 左区：Madoka 开关 + f25 规划/对齐入口 + 分隔线 */}
        <LeftBarGroup>
          {/* f30 B6 D5b：Madoka 开关——顶栏模式落「全局左上区」（最左；f26 挂点登记口径 U13） */}
          <MadokaSwitch variant="tab" />
          {/* f25 H2/H3：规划入口 / 现状对齐——仅 eureka（madoka 开）态可见；chat 态回归纯 chatbox */}
          {madokaEnabled && (
            <>
              <Tooltip title={t('eureka.f25.planEntry.tooltip')} mouseEnterDelay={0.8} placement="bottom">
                <F25EntryButton
                  type="button"
                  data-f25-plan-entry
                  data-f25-plan-armed={planMode.armed ? 'true' : 'false'}
                  aria-pressed={planMode.armed}
                  $armed={planMode.armed}
                  aria-label={t('eureka.f25.planEntry.label')}
                  onClick={() => void handlePlanEntry()}>
                  <Compass size={16} />
                </F25EntryButton>
              </Tooltip>
              <Tooltip title={t('eureka.f25.alignEntry.tooltip')} mouseEnterDelay={0.8} placement="bottom">
                <F25EntryButton
                  type="button"
                  data-f25-align-entry
                  aria-label={t('eureka.f25.alignEntry.label')}
                  onClick={() => void handleAlignEntry()}>
                  <ListChecks size={16} />
                </F25EntryButton>
              </Tooltip>
            </>
          )}
          <TabBarDivider />
        </LeftBarGroup>
        <HorizontalScrollContainer dependencies={[tabs]} gap="6px" className="tab-scroll-container">
          <Sortable
            items={visibleTabs}
            itemKey="id"
            layout="list"
            horizontal
            gap={'6px'}
            onSortEnd={onSortEnd}
            className="tabs-sortable"
            renderItem={(tab) => {
              // f30 B6 D5b（U3a）：全切后 agents tab 不再常驻——随访问自动建、可关（仅 home 恒不可关）
              const isClosable = tab.id !== 'home'
              return (
                <Tab
                  key={tab.id}
                  data-tab-id={tab.id}
                  active={tab.id === activeTabId}
                  onClick={() => handleTabClick(tab)}
                  onAuxClick={(e) => {
                    if (e.button === 1 && isClosable) {
                      e.preventDefault()
                      e.stopPropagation()
                      closeTab(tab.id)
                    }
                  }}>
                  <TabHeader>
                    {tab.id && <TabIcon>{getTabIcon(tab.id, minapps, minAppsCache)}</TabIcon>}
                    <TabTitle>{getTabTitle(tab.id)}</TabTitle>
                  </TabHeader>
                  {isClosable && (
                    <CloseButton
                      className="close-button"
                      data-no-dnd
                      onPointerDown={(e) => {
                        // GUI 2026-12-02：标签 x 被 DnD / 滚动按钮抢事件 —— 指针按下即阻断冒泡
                        e.stopPropagation()
                      }}
                      onClick={(e) => {
                        e.stopPropagation()
                        closeTab(tab.id)
                      }}>
                      <X size={12} />
                    </CloseButton>
                  )}
                </Tab>
              )
            }}
          />
          <AddTabButton onClick={handleAddTab} className={classNames({ active: activeTabId === 'launchpad' })}>
            <PlusOutlined />
          </AddTabButton>
        </HorizontalScrollContainer>
        {/* f44 F44-A3（2026-12-04）：本地降级药丸——与 tab 条同处中心 grid 单元（重叠、居中）。
            药丸保持 in-flow（本 Electron 仅 in-flow 的 no-drag 可挖出可点击区），
            pointer-events:none 让开 tab 交互，仅药丸自身可点。 */}
        <CenterOverlay>
          <ModelFallbackBanner placement="tabs-bar" />
        </CenterOverlay>
        <RightBarGroup>
          <RightButtonsContainer style={{ paddingRight: isLinux && useSystemTitleBar ? '12px' : undefined }}>
            {/* f30 B6 D5b（U3d，人类裁决「火箭不要了」）：EurekaQuickStartButton 已退役——
                「进入 eureka」职责移交给全局左上区的 Madoka 开关（MadokaSwitch） */}
            <Tooltip
              title={t('settings.theme.title') + ': ' + getThemeModeLabel(settedTheme)}
              mouseEnterDelay={0.8}
              placement="bottom">
              <ThemeButton onClick={toggleTheme}>
                {settedTheme === ThemeMode.dark ? (
                  <Moon size={16} />
                ) : settedTheme === ThemeMode.light ? (
                  <Sun size={16} />
                ) : (
                  <Monitor size={16} />
                )}
              </ThemeButton>
            </Tooltip>
            <SettingsButton onClick={handleSettingsClick} $active={activeTabId === 'settings'}>
              <Settings size={16} />
            </SettingsButton>
          </RightButtonsContainer>
          <WindowControls />
        </RightBarGroup>
      </TabsBar>
      <TabContent>
        {/* MiniApp WebView 池（Tab 模式保活） */}
        <MinAppTabsPool />
        {children}
      </TabContent>
    </Container>
  )
}

const Container = styled.div`
  display: flex;
  flex-direction: column;
  height: 100%;
  width: 100%;
`

const TabsBar = styled.div<{ $isFullscreen: boolean }>`
  display: grid;
  grid-template-columns: auto 1fr auto;
  grid-template-rows: 1fr;
  align-items: center;
  gap: 5px;
  padding-left: ${({ $isFullscreen }) => (!$isFullscreen && isMac ? 'calc(env(titlebar-area-x) + 4px)' : '15px')};
  padding-right: ${({ $isFullscreen }) => ($isFullscreen ? '12px' : '0')};
  height: var(--navbar-height);
  min-height: ${({ $isFullscreen }) => (!$isFullscreen && isMac ? 'env(titlebar-area-height)' : '')};
  position: relative;
  -webkit-app-region: drag;

  /* 确保交互元素在拖拽区域之上 */
  > * {
    position: relative;
    z-index: 1;
    -webkit-app-region: no-drag;
  }

  /* 中间列：tab 条（drag 带 + 子项 no-drag）。f44 A3 药丸与它同处此单元（重叠居中）。 */
  .tab-scroll-container {
    grid-column: 2;
    grid-row: 1;
    min-width: 0;
    -webkit-app-region: drag;

    > * {
      -webkit-app-region: no-drag;
    }
  }
`

/** 顶栏左区（Madoka + f25 入口 + 分隔线），grid 第 1 列。 */
const LeftBarGroup = styled.div`
  grid-column: 1;
  grid-row: 1;
  display: flex;
  align-items: center;
  gap: 5px;
`

/** 顶栏右区（主题/设置 + 窗口控件），grid 第 3 列。 */
const RightBarGroup = styled.div`
  grid-column: 3;
  grid-row: 1;
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
`

/**
 * f44 F44-A3：降级药丸的居中承载——与 tab 条同处 grid 第 2 列第 1 行（重叠、居中）。
 * 保持 in-flow（本 Electron 下 absolute/transform 的 no-drag 不生效，只有 in-flow 能挖出可点击区）；
 * 外层 pointer-events:none 让开 tab 交互，仅药丸自身可点。
 */
const CenterOverlay = styled.div`
  grid-column: 2;
  grid-row: 1;
  justify-self: center;
  align-self: center;
  z-index: 2;
  pointer-events: none;
  display: flex;
  max-width: 100%;
`

const Tab = styled.div<{ active?: boolean }>`
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 4px 10px;
  padding-right: 8px;
  background: ${(props) => (props.active ? 'var(--color-list-item)' : 'transparent')};
  transition: background 0.2s;
  border-radius: var(--list-item-border-radius);
  user-select: none;
  height: 30px;
  min-width: 90px;

  .close-button {
    opacity: 0;
    transition: opacity 0.2s;
  }

  &:hover {
    background: ${(props) => (props.active ? 'var(--color-list-item)' : 'var(--color-list-item)')};
    .close-button {
      opacity: 1;
    }
  }
`

const TabHeader = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;
  flex: 1;
`

const TabIcon = styled.span`
  display: flex;
  align-items: center;
  color: var(--color-text-2);
  flex-shrink: 0;
`

const TabTitle = styled.span`
  color: var(--color-text);
  font-size: 13px;
  display: flex;
  align-items: center;
  margin-right: 4px;
  overflow: hidden;
  white-space: nowrap;
`

const CloseButton = styled.span`
  display: flex;
  align-items: center;
  justify-content: center;
  width: 14px;
  height: 14px;
  /* GUI 2026-12-02：即使滚动按钮可见，标签 x 也必须位于其上层可点 */
  position: relative;
  z-index: 2;
`

const AddTabButton = styled.div`
  display: flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  cursor: pointer;
  color: var(--color-text-2);
  border-radius: var(--list-item-border-radius);
  flex-shrink: 0;
  &.active {
    background: var(--color-list-item);
  }
  &:hover {
    background: var(--color-list-item);
  }
`

/** f25 H2/H3：顶栏图标按钮（与 ThemeButton / SettingsButton 同尺寸同风格） */
const F25EntryButton = styled.button<{ $armed?: boolean }>`
  display: flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  padding: 0;
  border: none;
  background: ${(p) => (p.$armed ? 'var(--color-list-item)' : 'transparent')};
  cursor: pointer;
  color: ${(p) => (p.$armed ? 'var(--color-primary)' : 'var(--color-text-2)')};
  border-radius: 8px;
  flex-shrink: 0;
  /* GUI 2026-12-02：规划 armed = 「凹进去」的按压态，直到发送 */
  box-shadow: ${(p) => (p.$armed ? 'inset 0 2px 4px rgba(0, 0, 0, 0.28)' : 'none')};
  transform: ${(p) => (p.$armed ? 'translateY(1px)' : 'none')};
  transition:
    background 0.15s ease,
    box-shadow 0.15s ease,
    transform 0.15s ease;

  &:hover {
    background: var(--color-list-item);
  }
`

/** f30 B6 D5b：Madoka 开关（顶栏最左）与会话 tab 的细分隔线 */
const TabBarDivider = styled.div`
  width: 1px;
  height: 18px;
  background: var(--color-border);
  margin: 0 3px;
  flex-shrink: 0;
`

const RightButtonsContainer = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  margin-left: auto;
  padding-right: ${isMac ? '12px' : '0'};
  flex-shrink: 0;
`

const ThemeButton = styled.div`
  display: flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  cursor: pointer;
  color: var(--color-text);

  &:hover {
    background: var(--color-list-item);
    border-radius: 8px;
  }
`

const SettingsButton = styled.div<{ $active: boolean }>`
  display: flex;
  align-items: center;
  justify-content: center;
  width: 30px;
  height: 30px;
  cursor: pointer;
  color: var(--color-text);
  border-radius: 8px;
  background: ${(props) => (props.$active ? 'var(--color-list-item)' : 'transparent')};
  &:hover {
    background: var(--color-list-item);
  }
`

const TabContent = styled.div`
  display: flex;
  flex: 1;
  overflow: hidden;
  width: calc(100vw - 12px);
  margin: 6px;
  margin-top: 0;
  border-radius: 8px;
  overflow: hidden;
  position: relative; /* 约束 MinAppTabsPool 绝对定位范围 */
`

export default TabsContainer

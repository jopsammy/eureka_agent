import { Navbar, NavbarCenter, NavbarHeader, NavbarLeft, NavbarRight } from '@renderer/components/app/Navbar'
import { HStack } from '@renderer/components/Layout'
import NavbarIcon from '@renderer/components/NavbarIcon'
import SearchPopup from '@renderer/components/Popups/SearchPopup'
import { modelGenerating } from '@renderer/hooks/useRuntime'
import { useNavbarPosition, useSettings } from '@renderer/hooks/useSettings'
import { useShortcut } from '@renderer/hooks/useShortcuts'
import { useShowAssistants, useShowTopics } from '@renderer/hooks/useStore'
import { useAppDispatch } from '@renderer/store'
import { setNarrowMode } from '@renderer/store/settings'
import { Tooltip } from 'antd'
import { t } from 'i18next'
import { Menu, PanelLeftClose, PanelRightClose, Search } from 'lucide-react'
import { AnimatePresence, motion } from 'motion/react'
import { lazy, Suspense } from 'react'

// f9-blackbox T5（2026-09-18，授权挂载点）：黑盒生命链 + 启动演出（装配在 blackboxHost.ts）
import { BlackboxCornerMount } from './blackboxHost'
// F21 R8-3（2026-10-07 人类裁决「顶栏实例徽标」）：常驻实例/状态指示器（dev-only 门控在组件内）
import InstanceBadge from './components/InstanceBadge'
// F21 E4（2026-10-05）：E60 多开产品内入口——顶栏一键 + 二次确认（dev-only 门控在组件内）
import SpawnInstanceButton from './components/SpawnInstanceButton'
// f42 P1.9（2026-11-26）：GUI 一键拉起 TUI（人类起源 · 可裁决 · 单击直接拉起；dev-only 门控在组件内）
import LaunchTuiButton from './components/LaunchTuiButton'

// f43 S3（2026-12-02）：重型顶栏挂件改异步加载——首屏 shell 只保留轻量按钮，
// 集群树/HSG/侧栏抽屉等重链不再卡首屏 eager 图（保 HMR；加载期由 Suspense null 占位）。
// BlackboxCornerMount 保持同步导入（SemGuiAgentNavbar.f702 同步断言其挂载点；
// @ide-panel 重包已在 blackboxHost 内部改为按需动态加载）。
const ClusterTreeEntry = lazy(() => import('./components/ClusterTreeTrigger'))
const HsgEntry = lazy(() => import('./components/HsgEntry'))
async function showSidePanelDrawer(): Promise<void> {
  const mod = await import('./components/AgentSidePanelDrawer')
  mod.default.show()
}

const AgentNavbar = () => {
  const { showAssistants, toggleShowAssistants } = useShowAssistants()
  const { showTopics, toggleShowTopics } = useShowTopics()
  const { narrowMode, topicPosition } = useSettings()
  const dispatch = useAppDispatch()
  // f9-blackbox T8 修复（2026-09-19）：顶栏置顶模式下 <Navbar> 按设计返回 null
  // （components/app/Navbar.tsx:20-22），会把本组件——连同其内的黑盒挂载点——
  // 整棵静默丢弃（无崩溃、无报错、无墓碑）。故 top 模式改用不受该守卫影响的
  // NavbarHeader 承载同一份 children（与 AgentChatNavbar 同款既有约定）。
  // 挂载点位置不变：仍在 <NavbarRight> HStack 内（T5 冻结定义）。
  // 变更文档：.trae/documents/20260919_模块10_顶栏置顶模式黑盒挂载点静默丢失修复.md
  const { isTopNavbar } = useNavbarPosition()

  useShortcut('search_message', () => {
    void SearchPopup.show()
  })

  const handleNarrowModeToggle = async () => {
    await modelGenerating()
    dispatch(setNarrowMode(!narrowMode))
  }

  const content = (
    <>
      <AnimatePresence initial={false}>
        {showAssistants && (
          <motion.div
            initial={{ width: 0, opacity: 0 }}
            animate={{ width: 'auto', opacity: 1 }}
            exit={{ width: 0, opacity: 0 }}
            transition={{ duration: 0.3, ease: 'easeInOut' }}
            style={{ overflow: 'hidden', display: 'flex', flexDirection: 'row' }}>
            <NavbarLeft style={{ justifyContent: 'space-between', borderRight: 'none', padding: 0 }}>
              <Tooltip title={t('navbar.hide_sidebar')} mouseEnterDelay={0.8}>
                <NavbarIcon onClick={toggleShowAssistants}>
                  <PanelLeftClose size={18} />
                </NavbarIcon>
              </Tooltip>
            </NavbarLeft>
          </motion.div>
        )}
      </AnimatePresence>
      {!showAssistants && (
        <NavbarLeft
          style={{
            justifyContent: 'flex-start',
            borderRight: 'none',
            paddingLeft: 0,
            paddingRight: 0,
            minWidth: 'auto'
          }}>
          <Tooltip title={t('navbar.show_sidebar')} mouseEnterDelay={0.8} placement="right">
            <NavbarIcon onClick={() => toggleShowAssistants()}>
              <PanelRightClose size={18} />
            </NavbarIcon>
          </Tooltip>
          <NavbarIcon onClick={() => void showSidePanelDrawer()} style={{ marginRight: 5 }}>
            <Menu size={18} />
          </NavbarIcon>
        </NavbarLeft>
      )}
      <NavbarCenter></NavbarCenter>
      <NavbarRight
        style={{
          justifyContent: 'flex-end',
          flex: 'none',
          position: 'relative',
          paddingRight: '15px',
          minWidth: 'auto'
        }}
        className="agent-navbar-right">
        <HStack alignItems="center" gap={6}>
          {/* F21 E4（2026-10-05）：E60 多开产品内入口（仅 dev 渲染；见 SpawnInstanceButton） */}
          <SpawnInstanceButton />
          {/* f42 P1.9（2026-11-26）：GUI 一键拉起 TUI（单击直接拉起·人类起源可裁决；仅 dev 渲染；见 LaunchTuiButton） */}
          <LaunchTuiButton />
          {/* F21 R8-3（2026-10-07 人类裁决）：顶栏实例徽标——常规/多开/自迭代常驻可辨（dev-only） */}
          <InstanceBadge />
          {/* f37 H-13b：Homura-s-gun 星座全局入口（任意页面 / 无会话可见） */}
          <Suspense fallback={null}>
            <HsgEntry />
          </Suspense>
          {/* f27 WP-C：集群树入口（灰度占位 / 运行呼吸；点击开关面板） */}
          <Suspense fallback={null}>
            <ClusterTreeEntry />
          </Suspense>
          {/* f9-blackbox T5：生命链挂载点（搜索图标之前，融合稿 §3.1） */}
          <Suspense fallback={null}>
            <BlackboxCornerMount />
          </Suspense>
          <Tooltip title={t('chat.assistant.search.placeholder')} mouseEnterDelay={0.8}>
            <NavbarIcon className="max-[1000px]:hidden" onClick={() => SearchPopup.show()}>
              <Search size={18} />
            </NavbarIcon>
          </Tooltip>
          <Tooltip title={t('navbar.expand')} mouseEnterDelay={0.8}>
            <NavbarIcon className="max-[1000px]:hidden" onClick={handleNarrowModeToggle}>
              <i className="iconfont icon-icon-adaptive-width"></i>
            </NavbarIcon>
          </Tooltip>
          {topicPosition === 'right' && !showTopics && (
            <Tooltip title={t('navbar.show_sidebar')} mouseEnterDelay={2}>
              <NavbarIcon onClick={toggleShowTopics}>
                <PanelLeftClose size={18} />
              </NavbarIcon>
            </Tooltip>
          )}
          {topicPosition === 'right' && showTopics && (
            <Tooltip title={t('navbar.hide_sidebar')} mouseEnterDelay={2}>
              <NavbarIcon onClick={toggleShowTopics}>
                <PanelRightClose size={18} />
              </NavbarIcon>
            </Tooltip>
          )}
        </HStack>
      </NavbarRight>
    </>
  )

  // 左模式：沿用原容器（渲染路径与行为不变）；top 模式：改用 NavbarHeader
  return isTopNavbar ? (
    <NavbarHeader className="agent-navbar">{content}</NavbarHeader>
  ) : (
    <Navbar className="agent-navbar">{content}</Navbar>
  )
}

export default AgentNavbar

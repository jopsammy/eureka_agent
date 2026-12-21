import '@renderer/databases'

import { Spin } from 'antd'
import type { FC } from 'react'
import { Suspense, useEffect, useMemo, useState } from 'react'
import { HashRouter, Route, Routes } from 'react-router-dom'

import Sidebar from './components/app/Sidebar'
import { ErrorBoundary } from './components/ErrorBoundary'
import MadokaRuntime from './components/Eureka/MadokaRuntime'
import TabsContainer from './components/Tab/TabContainer'
import NavigationHandler from './handler/NavigationHandler'
import { useNavbarPosition } from './hooks/useSettings'
import HomePage from './pages/home/HomePage'

import { lazyWithReload } from './utils/lazyWithReload'

// F11-A（2026-09-20）：非首屏页面全部 React.lazy——dev 按需转译无持久缓存，
// 同步 import 全部页面会迫使首屏转译全量依赖链（渲染段 ~23s 的主因之一）。
// HomePage 为启动直达页，保持同步（原引导页组件已随 D2 引导切除不再被 Router 引用，2026-10-19）。变更文档：
// .trae/documents/20260920_模块0_dev启动F11深度优化.md
// f43 S3 终局提速（2026-12-02）：AgentPage 改懒——默认路由 `/` 是 HomePage，原同步 import
// AgentPage 会把 Agents 整链（AgentNavbar→blackboxHost→@eureka/blackbox）拖进首屏 eager 图。
// 首屏诚实探针已迁至 App.tsx（首屏常驻），任一路由 shell/navbar 挂载即可发 module-top。
const AgentPage = lazyWithReload(() => import('./pages/agents/AgentPage'), 'agents')
// f13 T9-A.4（2026-09-26）：lazy → lazyWithReload——chunk 加载失败（dep 504/HMR 换代/
// 网络抖动）时一次性自动 reload 自愈（sessionStorage 防死循环），二次失败落 ErrorBoundary
// 并给出可读错误。12 个懒加载点同基座缺陷全量接入。
const FilesPage = lazyWithReload(() => import('./pages/files/FilesPage'), 'files')
const KnowledgePage = lazyWithReload(() => import('./pages/knowledge/KnowledgePage'), 'knowledge')
const LaunchpadPage = lazyWithReload(() => import('./pages/launchpad/LaunchpadPage'), 'launchpad')
const MinAppPage = lazyWithReload(() => import('./pages/minapps/MinAppPage'), 'minapp')
const MinAppsPage = lazyWithReload(() => import('./pages/minapps/MinAppsPage'), 'minapps')
const NotesPage = lazyWithReload(() => import('./pages/notes/NotesPage'), 'notes')
const PaintingsRoutePage = lazyWithReload(() => import('./pages/paintings/PaintingsRoutePage'), 'paintings')
const SettingsPage = lazyWithReload(() => import('./pages/settings/SettingsPage'), 'settings')
const AssistantPresetsPage = lazyWithReload(
  () => import('./pages/store/assistants/presets/AssistantPresetsPage'),
  'assistant-presets'
)
const TranslatePage = lazyWithReload(() => import('./pages/translate/TranslatePage'), 'translate')

const PageFallback = (
  <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%' }}>
    <Spin />
  </div>
)

// f43 收口（2026-12-03）：lazy 运行时下，持久 Madoka ON 的 boot-landing（navigate('/agents') + 静默 engage）
// 不得抢在 chatbox 首屏之前——否则 `/agents` 重型链（AgentChat/blackbox）在首屏同步求值触发 longtask-blocking。
// 仅 lazy 生效时把 MadokaRuntime 的挂载延后到 renderer 诚实首屏门 `__EUREKA_FIRST_SCREEN__.ready`
// （App.tsx 既有 strict 判定：2 帧 rAF + 输入 enabled + 无 longtask + settle）。lazy 缺省关闭 → 立即挂载，
// 行为不变；12s 兜底挂载保证 OFF 态路由守卫不会永久缺席（该兜底不冒充 ready）。
function isLazyRuntimeBoot(): boolean {
  const env =
    (window as unknown as { electron?: { process?: { env?: Record<string, string> } } }).electron?.process?.env || {}
  return env.EUREKA_LAZY_RUNTIME !== '0' && (env.EUREKA_TARGET === 'chatbox' || env.EUREKA_LAZY_RUNTIME === '1')
}

const DeferredMadokaRuntime: FC = () => {
  const [mounted, setMounted] = useState(() => !isLazyRuntimeBoot())
  useEffect(() => {
    if (mounted) return
    const win = window as unknown as { __EUREKA_FIRST_SCREEN__?: { ready?: boolean } }
    if (win.__EUREKA_FIRST_SCREEN__?.ready) {
      setMounted(true)
      return
    }
    const poll = setInterval(() => {
      if (win.__EUREKA_FIRST_SCREEN__?.ready) {
        clearInterval(poll)
        setMounted(true)
      }
    }, 200)
    const cap = setTimeout(() => {
      clearInterval(poll)
      setMounted(true)
    }, 12000)
    return () => {
      clearInterval(poll)
      clearTimeout(cap)
    }
  }, [mounted])
  return mounted ? <MadokaRuntime /> : null
}

const Router: FC = () => {
  const { navbarPosition } = useNavbarPosition()

  const routes = useMemo(() => {
    return (
      <ErrorBoundary>
        <Suspense fallback={PageFallback}>
          <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/agents" element={<AgentPage />} />
          <Route path="/store" element={<AssistantPresetsPage />} />
          <Route path="/paintings/*" element={<PaintingsRoutePage />} />
          <Route path="/translate" element={<TranslatePage />} />
          <Route path="/files" element={<FilesPage />} />
          <Route path="/notes" element={<NotesPage />} />
          <Route path="/knowledge" element={<KnowledgePage />} />
          <Route path="/apps/:appId" element={<MinAppPage />} />
          <Route path="/apps" element={<MinAppsPage />} />
          <Route path="/settings/*" element={<SettingsPage />} />
          <Route path="/launchpad" element={<LaunchpadPage />} />
          </Routes>
        </Suspense>
      </ErrorBoundary>
    )
  }, [])

  if (navbarPosition === 'left') {
    return (
      <HashRouter>
        <Sidebar />
        {routes}
        <NavigationHandler />
        {/* f30 B6 D5b：Madoka 守卫（OFF 态 /agents 不可达）+ 首启落位 */}
        <DeferredMadokaRuntime />
      </HashRouter>
    )
  }

  return (
    <HashRouter>
      <NavigationHandler />
      <TabsContainer>{routes}</TabsContainer>
      <DeferredMadokaRuntime />
    </HashRouter>
  )
}

export default Router

/**
 * f42 P1.9 / f42-BTN（2026-11-26 人类反馈「点击不好使 + 字太多，精简，直接拉起」）：
 * GUI 顶栏「拉起 TUI」按钮 —— **单击直接拉起** module16 Rust TUI（不再二次确认弹层）。
 *
 * 语义（人类裁决 2026-11-26）：GUI「人点拉起」= **人类起源**——
 * 传 `--surface-origin human:gui`，module16 判为 `root_gui`，**在 TUI 自身内裁决**
 * （普通 question 框，不新增 TUI→GUI 组件）。
 *
 * 设计（本次修订）：
 * - **直接拉起**：单击即 `window.api.eurekaTui.spawn()`（此前单击只弹二次确认弹层，
 *   需再点一次确认才拉起 → 用户感知为「不好使」；本次改为一次点击直达）。
 * - **文案精简**：按钮主文案「拉起 TUI」（≤6 字）；去掉长说明段/长角标，安全语义压进 tooltip。
 * - 三段式 toast 保留但短：「拉起中…」→「已拉起 TUI」（pid）／「拉起失败」（短原因）。
 * - 门控（f42 T0-R，2026-12-01）：dev 与生产构建（PROD）恒显示，打包形态不再隐藏；
 *   测试环境（PROD=false）下 dev={false} 仍不渲染（既有断言不变）。
 * - 护栏：**只读复用** `eurekaSpawnLatch` 的跨组件 latch（不改 `eurekaSpawnLatch.ts`）。
 *
 * 纯逻辑（launchTui / 文案常量 / 信封类型）抽至 `./eurekaTuiLaunch`（无 React/DOM 依赖，便于单测）。
 * 变更档：.trae/documents/20261126_模块0_f42cherry深链与一键拉起.md
 */
import { Terminal } from 'lucide-react'
import { useState } from 'react'

import NavbarIcon from '@renderer/components/NavbarIcon'
import { resolveWorkspaceListGating } from '@renderer/hooks/agents/agentWorkspace'
import { useAgent } from '@renderer/hooks/agents/useAgent'
import { useSession } from '@renderer/hooks/agents/useSession'
import { useRuntime } from '@renderer/hooks/useRuntime'
import { Tooltip } from 'antd'

import { launchTui, TUI_LABEL, TUI_TOOLTIP, type ToastLike, type TuiApiLike } from './eurekaTuiLaunch'
import { spawnLatch, useSpawnLatch } from './eurekaSpawnLatch'

const LaunchTuiButton = ({ dev = import.meta.env.DEV }: { dev?: boolean }) => {
  const [spawning, setSpawning] = useState(false)
  // 只读复用跨组件 latch（与多开/自迭代互斥——任一 spawn 进行中两侧拦截）
  const latch = useSpawnLatch()
  // 2026-12-17 BK：派生当前活动会话工程仓根（无活动会话/显式空根 → undefined，不传参）。
  // 活动会话加载中（activeSessionId 非空但 session 未就绪）按 pending 处理：不得回退 agent 默认根
  // （等价 resolveWorkspaceListGating.listReady=false → workspaceKey=undefined）。
  const runtime = useRuntime()
  const chat = runtime?.chat
  const activeAgentId = chat?.activeAgentId ?? null
  const activeSessionId = activeAgentId ? (chat?.activeSessionIdMap?.[activeAgentId] ?? null) : null
  const { session } = useSession(activeAgentId, activeSessionId ?? null)
  const { agent } = useAgent(activeAgentId)
  const workspaceRoot = resolveWorkspaceListGating({
    activeSession: session ?? null,
    activeSessionId,
    agent: agent ?? null
  }).workspaceKey

  const handleLaunch = async () => {
    if (latch.active || spawning) {
      window.toast?.info?.('正在拉起，请稍候')
      return
    }
    spawnLatch.begin()
    setSpawning(true)
    try {
      await launchTui(
        window.api?.eurekaTui as unknown as TuiApiLike,
        window.toast as unknown as ToastLike,
        { workspaceRoot, model: session?.model }
      )
    } finally {
      spawnLatch.end()
      setSpawning(false)
    }
  }

  // f42 T0-R（2026-12-01）：dev 与生产构建（PROD）恒显示；测试环境（PROD=false）下
  // dev={false} 仍不渲染 —— 故既有「dev=false 不渲染」断言在测试 env 仍绿。
  // 缺二进制时点击直接 spawn 返回失败，由 launchTui 的三段式 toast 明确报错。
  // 门控置于 hooks 之后，避免条件钩子。
  if (!(dev || import.meta.env.PROD)) return null

  return (
    <Tooltip title={TUI_TOOLTIP} mouseEnterDelay={0.6}>
      <NavbarIcon
        data-eureka="tui-launch-button"
        role="button"
        aria-label={TUI_LABEL}
        aria-busy={spawning}
        style={{ opacity: spawning ? 0.6 : 1, cursor: spawning ? 'progress' : 'pointer' }}
        onClick={() => void handleLaunch()}>
        <Terminal size={16} />
      </NavbarIcon>
    </Tooltip>
  )
}

export default LaunchTuiButton

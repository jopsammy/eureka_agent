/**
 * F21 E5（2026-10-05，CP2 终裁 K7 六点·人类四轮定稿）：E61 自迭代「产品内入口」——
 * **Blackbox 面板藏式暗红按钮**（深隔离自迭代工作台拉起入口）。
 *
 * K7 六点落点（登记档 .trae/documents/20261005_模块0_E4E5产品内入口取代f14不做GUI开关口径.md §二）：
 * ① 藏点 = Blackbox 面板内底部角落——本组件装配于 blackboxHost.ts 面板挂载 wrapper（BlackboxPanel
 *    兄弟元素，**不动模块10**）；定位 = 测量 `[data-blackbox="panel"]` rect（模块10 面板根锚点，
 *    BlackboxPanel.tsx:289）取右下角内缩位（fixed，zIndex 1201＞面板 1200）；事件驱动重测
 *    （open/full/panelPos 变化 + window resize），**零周期定时器**（对齐 f9 判据⑤纪律）；
 *    面板锚点缺席 → 按钮诚实不渲染（A3）。
 * ② 暗红小圆钮（14px，暗红 #7a2222 低调，非大红横幅）——刻意**不占用**模块10 观测域标记
 *    （data-blackbox）与告警赤 #B0362F（模块10 §3.3 视觉纪律：本钮是 E5 入口非观测元素）。
 * ③ hover 文案（R9-4 极简，2026-10-07 人类四轮活测第④项原话逐字）：单句「不要点这个按钮」
 *    ——副行梗/实例回显均已删（原「⛔ 千万不要点这个按钮」+ 副行 + 当前实例行）。
 * ④ 二次确认弹层（R9-4 极简）：标题「都说了不要点」+ 按钮「饶他一命」（取消）/「我就要按下去」
 *    （danger 确认）——正文长文/实例回显/latch hint 文案均已删（交互守卫 disabled/loading/latch 保留）。
 * ⑤ 点火 → `window.api.eurekaInstance.spawnInstance('self-iteration', seed)`（**与 E4 同一 spawn IPC
 *    代码路径**，仅 mode 不同；主进程 spawn `python start_dev.py --self-iteration --no-kill`，
 *    新窗口并行、零 relaunch、零打断）；成功/失败均显式反馈（失败不静默：toast.error + 弹层保留可重试）。
 *    **R8-2b（2026-10-07 收尾批 F1）**：seed = 与 regular R4-B 同款白名单（`buildSeedPayload`
 *    从 store 取 llm 快照）——fresh 数据根无 provider 会走 onboarding → 空 agents 页无导航条 →
 *    徽标/IDE 不可达（人类反馈根因）；store 不可用 = 显式失败（零 spawn），不静默退回无 seed 旧行为。
 * ⑥（R9-4 移除）原显式态（tooltip/弹层回显当前实例 tag·mode，IPC getInfo()）随文案极简删除——
 *    回显面与 getInfo effect 一并移除（实例标识由顶栏徽标 InstanceBadge 承载）。
 *
 * - **dev/prod 门控**（2026-12-15 多开修复）：dev 与生产构建（PROD）恒渲染，与 SpawnInstanceButton /
 *   LaunchTuiButton（f42 T0-R）同语义——prebuilt 生产构建下 import.meta.env.DEV=false、PROD=true ⇒
 *   按钮可见；测试环境（PROD=false）下 dev={false} 仍零渲染。prop 形态仅测试 seam（E4 同款）。
 * - 面板关闭（panelOpen=false）→ 整棵不渲染（「藏」= 须开 Blackbox 面板才可见）。
 *
 * 变更文档：.trae/documents/20261005_模块0_E5自迭代藏式入口.md
 *          .trae/documents/20261007_模块0_R8多开自迭代体验与资源优化.md（R8-2a：latch + 三段式）
 *          .trae/documents/20261007_模块8_红钮文案极简.md（R9-4：文案极简 + 显式态移除）
 */
import { buildSeedPayload } from '@renderer/services/ConfigSeedService'
import { Button, Modal, Tooltip } from 'antd'
import { useEffect, useState } from 'react'

import { spawnLatch, trackSpawnReady, useSpawnLatch } from './eurekaSpawnLatch'

interface SelfIterationTriggerProps {
  /** Blackbox 面板开合（false ⇒ 整棵零渲染——藏式入口仅在面板内可见）。 */
  panelOpen: boolean
  /** 面板全屏态（full 时 rect=inset:0，按钮自然落视口右下角——同一测量路径，无特判）。 */
  full: boolean
  /** 面板浮窗位置（宿主持有；拖拽逐帧回写 ⇒ 依赖驱动重测，按钮跟随）。 */
  panelPos: { x: number; y: number } | null
  /** dev 门控（缺省 = import.meta.env.DEV；测试 seam）。 */
  dev?: boolean
  /** prod 门控（缺省 = import.meta.env.PROD；生产构建下可见，测试 seam）。 */
  prod?: boolean
}

/** 暗红小圆钮几何（K7 ②：14px 圆钮 + 8px 内缩）。 */
const BTN_SIZE = 14
const BTN_INSET = 8

interface PanelAnchor {
  right: number
  bottom: number
}

/** 测量 Blackbox 面板锚点 rect（模块10 根锚点；缺席 → null，不伪造）。 */
const measurePanel = (): PanelAnchor | null => {
  if (typeof document === 'undefined') return null
  const el = document.querySelector('[data-blackbox="panel"]')
  if (!el) return null
  const r = el.getBoundingClientRect()
  return { right: r.right, bottom: r.bottom }
}

const SelfIterationTrigger = ({
  panelOpen,
  full,
  panelPos,
  dev = import.meta.env.DEV,
  prod = import.meta.env.PROD
}: SelfIterationTriggerProps) => {
  const [anchor, setAnchor] = useState<PanelAnchor | null>(null)
  const [confirmOpen, setConfirmOpen] = useState(false)
  const [spawning, setSpawning] = useState(false)
  // R8-2a：跨组件 latch（与 SpawnInstanceButton 共享——任一 spawn 进行中，两侧均拦）
  const latch = useSpawnLatch()

  // 定位：依赖驱动测量（open/full/panelPos 变化 + resize 事件）——零周期定时器（f9 判据⑤）
  useEffect(() => {
    if (!panelOpen) {
      setAnchor(null)
      return undefined
    }
    const remeasure = () => setAnchor(measurePanel())
    remeasure()
    if (typeof window === 'undefined') return undefined
    window.addEventListener('resize', remeasure)
    return () => {
      window.removeEventListener('resize', remeasure)
    }
  }, [panelOpen, full, panelPos])

  // 门控在 hooks 之后（避免条件钩子）：dev 与生产构建（prod）均可见 / 面板关闭 → 整棵零渲染
  if (!(dev || prod) || !panelOpen) return null
  // 面板锚点缺席（模块10 未挂载/未上屏）→ 诚实不渲染
  if (!anchor) return null

  const ignite = (): void => {
    const api = window.api?.eurekaInstance
    if (!api?.spawnInstance) {
      window.toast?.error?.('点火失败：IPC 面不可用（window.api.eurekaInstance 缺席）')
      return
    }
    // R8-2b（收尾批 F1）：按 regular 同款路径收集 seed（buildSeedPayload 白名单）——
    // store 经 window.store 取（store/index.ts 启动即挂的全局；静态引 @renderer/store 会把
    // store 全图拉进组件模块，browser ESM 序下触发已知 TDZ 环，AGENTS §4.8）。
    // store 不可用 = 显式失败（零 spawn）：不静默退回「无 seed 点火」的缺陷态。
    const state = window.store?.getState?.() as { llm?: Parameters<typeof buildSeedPayload>[0]['llm'] } | undefined
    if (!state?.llm) {
      window.toast?.error?.('点火失败：store 不可用（无法收集配置 seed）')
      return
    }
    const seed = buildSeedPayload({ llm: state.llm })
    // R8-2a：latch 先于 IPC（同帧防重；跨组件立即可见）
    spawnLatch.begin()
    setSpawning(true)
    void api
      .spawnInstance('self-iteration', seed)
      .then((res) => {
        if (res?.success) {
          const d = res.data
          spawnLatch.setTag(d.instanceTag)
          setConfirmOpen(false)
          // R8-1b/2a：三段式（启动中 → 已就绪/启动失败）——spawn 返回仅代表进程已拉
          void trackSpawnReady({ instanceTag: d.instanceTag, logFile: d.logFile }).finally(() => spawnLatch.end())
        } else {
          // 失败不静默：显式报错且弹层保留（可查看/重试）
          spawnLatch.end()
          window.toast?.error?.(`点火失败：${res?.error ?? '未知原因'}`)
        }
      })
      .catch((e: unknown) => {
        spawnLatch.end()
        window.toast?.error?.(`点火失败：${e instanceof Error ? e.message : String(e)}`)
      })
      .finally(() => {
        setSpawning(false)
      })
  }

  const button = (
    <button
      data-eureka="self-iteration-hidden-button"
      aria-label="self-iteration-trigger"
      onClick={() => {
        // R8-2a：latch 期前置拦截（不发 IPC、不开弹层；主进程 in-flight 守卫兜底）
        if (latch.active) {
          window.toast?.info?.(`已有实例正在启动（${latch.tag ?? '选取中'}）——请等待就绪后再点火`)
          return
        }
        setConfirmOpen(true)
      }}
      style={{
        position: 'fixed',
        left: `${anchor.right - BTN_SIZE - BTN_INSET}px`,
        top: `${anchor.bottom - BTN_SIZE - BTN_INSET}px`,
        width: BTN_SIZE,
        height: BTN_SIZE,
        borderRadius: '50%',
        border: '1px solid #4a1410',
        background: '#7a2222',
        padding: 0,
        cursor: 'pointer',
        zIndex: 1201,
        opacity: 0.55
      }}
    />
  )

  return (
    <>
      <Tooltip
        title={<div data-eureka="self-iteration-tooltip">不要点这个按钮</div>}
        mouseEnterDelay={0.4}
        // R3（2026-10-06 遮挡修复）：藏钮在面板 rect 内（K7 藏点），tooltip 必弹在面板内容区上方；
        // antd 默认 z=1070 < 面板 1200（BlackboxPanel.tsx:232）⇒ 梗弹层被面板整体压住（人类活测
        // 「悬浮窗在blackbox后面」）。显式抬到 1250：全序 chain 1000 < panel 1200 < 钮 1201 <
        // tooltip 1250 < modal 1300。变更档 20261006_模块8_自迭代按钮遮挡修复.md。
        zIndex={1250}>
        {button}
      </Tooltip>
      <Modal
        data-eureka="self-iteration-confirm"
        title="都说了不要点"
        open={confirmOpen}
        zIndex={1300}
        width={380}
        destroyOnHidden
        onCancel={() => setConfirmOpen(false)}
        footer={[
          <Button key="spare" data-eureka="self-iteration-spare" onClick={() => setConfirmOpen(false)}>
            饶他一命
          </Button>,
          <Button
            key="ignite"
            data-eureka="self-iteration-ignite"
            type="primary"
            danger
            loading={spawning}
            disabled={latch.active}
            onClick={ignite}>
            我就要按下去
          </Button>
        ]}
      />
    </>
  )
}

export default SelfIterationTrigger

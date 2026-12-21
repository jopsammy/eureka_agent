/**
 * F21 E4（2026-10-05，CP2 定稿 D1 dev v1）：E60 多开「产品内入口」——顶栏一键按钮 + 二次确认。
 *
 * - **dev/prod 门控**（2026-12-15 多开修复）：dev 与生产构建（PROD）恒渲染，与 LaunchTuiButton
 *   （f42 T0-R）同语义；测试环境（PROD=false）下 dev={false} 仍零渲染。
 * - **二次确认弹层**（CP2 要求）：当前实例显式态（tag/offset）+ 将占用的 offset/端口谱预览
 *  （四口随 offset，桥共享钉 base）+ 确认/取消；确认后经内部 IPC `eureka-instance:spawn`
 *   由主进程 spawn `python start_dev.py --no-kill`（浅隔离新实例，新窗口并行、零打断）。
 * - **失败不静默**：IPC 信封失败 / 异常均走 window.toast.error（弹层保留，可查看/重试）。
 * - **F21 R4-B（2026-10-06）**：确认弹层增「携带供应商配置」勾选框（默认勾——人类裁决方案 B）；
 *   确认时从 store 白名单收集 seed（llm 7 字段 + onboarding 标志，ConfigSeedService）随
 *   spawnInstance IPC 传主进程落盘新实例 userData（单向播种，导入即删；不勾 = 不播种）。
 *   变更档：.trae/documents/20261006_模块0_多开配置seed迁移.md
 *
 * 数据源纪律：实例态经主进程 IPC（instanceTag/getOffset/resolvePort/sidecar 桥实际口）；
 * 不读 runtime_ports.ports.api（该字段会被回填 null——调研 §2.3）。
 *
 * 变更文档：.trae/documents/20261005_模块0_E4多开产品内入口.md
 *          .trae/documents/20261007_模块0_R8多开自迭代体验与资源优化.md（R8-1a/1b/1c）
 */
import { CopyPlus } from 'lucide-react'
import { useState } from 'react'

import { HStack } from '@renderer/components/Layout'
import NavbarIcon from '@renderer/components/NavbarIcon'
import { buildSeedPayload } from '@renderer/services/ConfigSeedService'
import { Button, Checkbox, Popover, Tooltip } from 'antd'

import { spawnLatch, trackSpawnReady, useSpawnLatch } from './eurekaSpawnLatch'

interface SpawnPanelState {
  loading: boolean
  currentTag: string | null
  previewText: string | null
  error: string | null
  /** R8-1c：当前运行实例数（资源护栏提示面；null = 未取到）。 */
  runningInstances: number | null
}

/** spawn 信封最小消费面（成功 toast 回显字段 + 失败原因）。 */
type SpawnEnvelope = { success: boolean; data?: { instanceTag: string; pid?: number | null; logFile: string }; error?: string } | undefined

/** R8-1c：资源护栏警告阈值（≥3 给克制警告——不阻断，如实告知资源压力）。 */
const RESOURCE_WARN_THRESHOLD = 3

const IDLE: SpawnPanelState = { loading: false, currentTag: null, previewText: null, error: null, runningInstances: null }

/**
 * dev/prod 门控：`dev` 缺省 = import.meta.env.DEV；`prod` 缺省 = import.meta.env.PROD
 * （生产构建下可见；测试环境 PROD=false 下 dev={false} 仍零渲染）。prop 形态仅作测试 seam
 * （测试注入 dev/prod 组合断言分支），生产挂载点（AgentNavbar）不传这些 prop。
 */
const SpawnInstanceButton = ({ dev = import.meta.env.DEV, prod = import.meta.env.PROD }: { dev?: boolean; prod?: boolean }) => {
  const [open, setOpen] = useState(false)
  const [panel, setPanel] = useState<SpawnPanelState>(IDLE)
  const [spawning, setSpawning] = useState(false)
  // R4-B：默认勾选（人类裁决——摩擦最小）；不勾 = 不播种（新实例全新引导，旧行为）
  const [carrySeed, setCarrySeed] = useState(true)
  // R8-1a：跨组件 latch（与 SelfIterationTrigger 共享——任一 spawn 进行中，两侧均拦）
  const latch = useSpawnLatch()

  const handleOpenChange = (next: boolean) => {
    // R8-1a：latch 期不开新弹层（前置拦截，不发 IPC；主进程 in-flight 守卫兜底）
    if (next && latch.active) {
      window.toast?.info?.(`已有实例正在启动（${latch.tag ?? '选取中'}）——请等待就绪后再多开`)
      return
    }
    setOpen(next)
    if (!next) {
      setPanel(IDLE)
      return
    }
    void loadPanel()
  }

  const loadPanel = async () => {
    setPanel({ ...IDLE, loading: true })
    try {
      const api = window.api?.eurekaInstance
      if (!api) {
        setPanel({ ...IDLE, error: 'IPC 面不可用（window.api.eurekaInstance 缺席）' })
        return
      }
      const [infoRes, previewRes] = await Promise.all([api.getInfo(), api.previewSpawn('regular')])
      if (!infoRes || !previewRes) {
        setPanel({ ...IDLE, error: 'IPC 无应答' })
        return
      }
      if (!previewRes.success) {
        setPanel({ ...IDLE, currentTag: infoRes.instanceTag, error: previewRes.error })
        return
      }
      const p = previewRes.data
      const previewText = p.packaged
        ? `将拉起 ${p.instanceTag}（浅隔离，新窗口并行）：` +
          `api ${p.ports.api} / 共享核 ${p.ports.kernel} / 共享桥 ${p.ports.bridge}；日志 ${p.logFile}`
        : `将拉起 ${p.instanceTag}（offset ${p.offset}）：` +
          `vite ${p.ports.vite} / cdp ${p.ports.cdp} / api ${p.ports.api} / kernel ${p.ports.kernel}（共享核）；` +
          `桥共享 ${p.ports.bridge}（不随 offset 偏移）。日志 ${p.logFile}`
      setPanel({
        loading: false,
        currentTag: infoRes.instanceTag,
        previewText,
        error: null,
        runningInstances: typeof p.runningInstances === 'number' ? p.runningInstances : null
      })
    } catch (e) {
      setPanel({
        ...IDLE,
        error: e instanceof Error ? e.message : String(e)
      })
    }
  }

  const handleConfirm = async () => {
    const api = window.api?.eurekaInstance
    if (!api) {
      window.toast?.error?.('多开拉起失败：IPC 面不可用')
      return
    }
    // R8-1a：latch 先于 IPC（同帧防重；跨组件立即可见）
    spawnLatch.begin()
    setSpawning(true)
    try {
      let res: SpawnEnvelope
      // R4-B：勾选 = 白名单 seed 随 spawn IPC 携带（主进程落盘新实例 userData，单向播种）。
      // store 经 window.store 取（store/index.ts 启动即挂的全局）——静态引 @renderer/store
      // 会把 store/index 全图拉进本组件模块（vitest browser ESM 序下触发 assistants↔AssistantService
      // TDZ 已知环，AGENTS §4.8；且本组件只需点击时点的快照，无需订阅）。
      if (carrySeed) {
        const state = window.store?.getState?.() as { llm?: Parameters<typeof buildSeedPayload>[0]['llm'] } | undefined
        if (!state?.llm) {
          spawnLatch.end()
          window.toast?.error?.('多开拉起失败：store 不可用（无法收集配置 seed）')
          return
        }
        res = await api.spawnInstance('regular', buildSeedPayload({ llm: state.llm }))
      } else {
        res = await api.spawnInstance('regular', undefined)
      }
      if (res?.success && res.data) {
        const d = res.data
        spawnLatch.setTag(d.instanceTag)
        setOpen(false)
        setPanel(IDLE)
        // R8-1b：三段式（启动中 → 已就绪/启动失败）——spawn 返回仅代表进程已拉；
        // latch 覆盖整个等待窗（跨组件禁再 spawn），任一终态释放
        void trackSpawnReady({ instanceTag: d.instanceTag, logFile: d.logFile }).finally(() => spawnLatch.end())
      } else {
        // 失败不静默：显式报错且弹层保留（可查看上下文/重试）
        spawnLatch.end()
        window.toast?.error?.(`多开拉起失败：${res?.error ?? '未知原因'}`)
      }
    } catch (e) {
      spawnLatch.end()
      window.toast?.error?.(`多开拉起失败：${e instanceof Error ? e.message : String(e)}`)
    } finally {
      setSpawning(false)
    }
  }

  // dev/prod 门控（dev 或生产构建可见；置于 hooks 之后避免条件钩子）
  if (!(dev || prod)) return null

  const content = (
    <div data-eureka="spawn-confirm" style={{ maxWidth: 380 }}>
      <div style={{ marginBottom: 6 }}>
        当前实例：<b data-eureka="spawn-current-tag">{panel.currentTag ?? '…'}</b>
      </div>
      {panel.loading && <div>正在选取可用 offset…</div>}
      {panel.error && (
        <div data-eureka="spawn-preview-error" style={{ color: 'var(--color-error, #d4380d)' }}>
          预览失败：{panel.error}
        </div>
      )}
      {panel.previewText && <div data-eureka="spawn-preview">{panel.previewText}</div>}
      {panel.runningInstances !== null && (
        <div data-eureka="spawn-instance-count" style={{ marginTop: 6 }}>
          当前运行实例：{panel.runningInstances} 个
        </div>
      )}
      {panel.runningInstances !== null && panel.runningInstances >= RESOURCE_WARN_THRESHOLD && (
        <div data-eureka="spawn-resource-warning" style={{ color: 'var(--color-warning, #d48806)', marginTop: 4 }}>
          实例较多（≥{RESOURCE_WARN_THRESHOLD}）：每个实例需独立 Electron 与构建，资源紧张时可能卡顿——建议先关闭不用的实例。
        </div>
      )}
      {latch.active && (
        <div data-eureka="spawn-latch-hint" style={{ marginTop: 6, opacity: 0.85 }}>
          已有实例正在启动（{latch.tag ?? '…'}）——就绪前不可再次拉起
        </div>
      )}
      <div data-eureka="spawn-carry-seed" style={{ marginTop: 8 }}>
        <Checkbox
          checked={carrySeed}
          onChange={(e) => setCarrySeed(e.target.checked)}
          disabled={spawning}>
          携带供应商配置（供应商与 API Key；仅本机传给新实例，导入后即删）
        </Checkbox>
      </div>
      <HStack alignItems="center" gap={8} style={{ marginTop: 10, justifyContent: 'flex-end' }}>
        <Button data-eureka="spawn-confirm-cancel" size="small" onClick={() => handleOpenChange(false)} disabled={spawning}>
          取消
        </Button>
        <Button
          data-eureka="spawn-confirm-ok"
          size="small"
          type="primary"
          loading={spawning}
          disabled={panel.loading || !!panel.error || !panel.previewText || latch.active}
          onClick={() => void handleConfirm()}>
          拉起 {panel.previewText?.match(/dev-\d+/)?.[0] ?? '新实例'}
        </Button>
      </HStack>
    </div>
  )

  return (
    <Popover
      content={content}
      title="拉起多开实例（浅隔离，新窗口并行）"
      trigger="click"
      open={open}
      onOpenChange={handleOpenChange}
      // E4 同族修复（R3 移交）：antd 缺省 z≈1030 < blackbox 面板 1200 ⇒ 弹层与面板重叠时
      // 被整体压住（同 SelfIterationTrigger tooltip 病，见 20261006_模块8_自迭代按钮遮挡修复.md）。
      // 显式抬入 1250 档：全序 chain 1000 < panel 1200 < 钮 1201 < popover 1250 < modal 1300。
      zIndex={1250}
      destroyOnHidden>
      <Tooltip title="多开新实例" mouseEnterDelay={0.8}>
        <NavbarIcon data-eureka="spawn-instance-button" className="max-[1000px]:hidden">
          <CopyPlus size={18} />
        </NavbarIcon>
      </Tooltip>
    </Popover>
  )
}

export default SpawnInstanceButton

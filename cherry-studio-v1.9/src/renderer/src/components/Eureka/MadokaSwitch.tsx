/**
 * MadokaSwitch —— Madoka 开关装配件（f30 B6 D5b）。
 *
 * 定位（人类 2026-10-18 决议）：两模式同落「全局左上区」——左模式=左栏顶（variant='rail'）；
 * 顶栏模式=顶栏最左（variant='tab'，f26 挂点登记以本口径为准，U13）。
 * 交互：单击 = 翻转 + 落位（OFF→engage→/agents；ON→落位 /）；过渡期禁用（防双击）。
 * 机判锚：data-madoka-switch / -state（chatbox|eureka）/ -phase（idle|engaging|arriving|leaving|searching|to-chatbox|error）。
 */
import { useEurekaProjectInit } from '@renderer/hooks/agents/useEurekaProjectInit'
import { useLocalModelFallback } from '@renderer/hooks/useLocalModelFallback'
import { useMadokaMode } from '@renderer/hooks/useMadokaMode'
import { Modal } from 'antd'
import type { FC } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import EurekaForceInitButton from './EurekaForceInitButton'
import EurekaProjectInitDialog from './EurekaProjectInitDialog'
import EurekaProjectInitPerformance from './EurekaProjectInitPerformance'
import EurekaToggle from './EurekaToggle'
import { isEnterLocked, type MadokaPhase } from './madokaCore'

export type MadokaSwitchVariant = 'rail' | 'tab'

/**
 * 标题文案 key 选择（纯函数；f26 WP6 可测性导出——不改变默认行为）。
 * engaging/arriving（进入演出期）优先「启动中」；静息按启闭态。
 */
export function resolveSwitchTitleKey(phase: MadokaPhase, enabled: boolean): string {
  if (phase === 'engaging' || phase === 'arriving') return 'eureka.madoka.tooltip.engaging'
  return enabled ? 'eureka.madoka.tooltip.eureka' : 'eureka.madoka.tooltip.chatbox'
}

interface MadokaSwitchProps {
  variant?: MadokaSwitchVariant
}

const Wrap = styled.div<{ $variant: MadokaSwitchVariant }>`
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  -webkit-app-region: no-drag;
  ${(p) =>
    p.$variant === 'rail'
      ? `
    margin: 4px 0 10px;
  `
      : `
    margin-right: 6px;
    flex-shrink: 0;
  `}
`

/**
 * 尖状预 warm 提示层退役（f43 A+）：chatbox 内只允许一个预热面 —— 右下角的
 * `PrewarmIndicator`。此处保留 `data-prewarm` 事实锚，但不再渲染第二处错误提示。
 */
const MadokaSwitch: FC<MadokaSwitchProps> = ({ variant = 'rail' }) => {
  const { t } = useTranslation()
  const { enabled, phase, prewarm, toggle } = useMadokaMode()
  // 降级纯对话态：无标准 provider 且本地 running → 仅提示文案（2026-12-04 起不再冻结进入）。
  const { degraded } = useLocalModelFallback()
  // W6-C：工程仓检测/初始化接线（仅 eureka 启用时探测/弹窗；chatbox 不弹）。
  const projectInit = useEurekaProjectInit({ enabled })
  const initBusy = projectInit.state === 'initializing'
  // 进入冻结仅由过渡相位决定；降级态允许点击进入（进入后主进程降级为 local-chat）。
  const enterLocked = isEnterLocked(phase, degraded, enabled)

  const title = degraded
    ? t('eureka.localFallback.degradedNotice', '本地试用模型不支持任何 eureka 功能')
    : t(resolveSwitchTitleKey(phase, enabled))

  // GUI 2026-12-02 [10]：强制初始化 = 危险操作，点击二次确认后再走既有 forceInit。
  const handleForceInit = () => {
    Modal.confirm({
      title: t('eureka.forceInit.confirmTitle'),
      content: t('eureka.forceInit.tooltip'),
      okText: t('eureka.forceInit.confirmOk'),
      cancelText: t('eureka.forceInit.confirmCancel'),
      okButtonProps: { danger: true },
      onOk: () => {
        void projectInit.forceInit()
      }
    })
  }

  return (
    <>
      <Wrap
        $variant={variant}
        data-madoka-switch
        data-madoka-state={enabled ? 'eureka' : 'chatbox'}
        data-madoka-phase={phase}
        data-prewarm={prewarm}
        data-madoka-degraded={degraded ? 'on' : 'off'}>
        <EurekaToggle
          value={enabled}
          phase={phase}
          disabled={enterLocked}
          ariaLabel={t('eureka.madoka.aria')}
          title={title}
          onActivate={toggle}
        />
        {enabled ? (
          <EurekaForceInitButton onForceInit={handleForceInit} disabled={initBusy} />
        ) : null}
      </Wrap>
      {enabled ? (
        <>
          <EurekaProjectInitDialog
            open={projectInit.open}
            root={projectInit.root}
            pairs={projectInit.probeResult?.pairs ?? null}
            approveBusy={initBusy}
            error={projectInit.error}
            onApprove={() => {
              void projectInit.approveInit()
            }}
            onDecline={(options) => {
              void projectInit.declineInit(options)
            }}
            onClose={projectInit.close}
          />
          <EurekaProjectInitPerformance
            phase={projectInit.performance}
            root={projectInit.root}
            steps={projectInit.initSteps}
            initResult={projectInit.initResult}
            elapsedMs={projectInit.initElapsedMs}
            error={projectInit.error}
            skipped={projectInit.initSkipped}
            onSkip={() => projectInit.skipReveal()}
          />
        </>
      ) : null}
    </>
  )
}

export default MadokaSwitch

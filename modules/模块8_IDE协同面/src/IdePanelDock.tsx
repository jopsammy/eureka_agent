/**
 * IDE 面板 Dock（S4.5 T14 Batch 3 · store 化——折叠态常驻注册 host，
 * requestJump（E5）可在面板折叠时触发自动展开）。
 *
 * T13 纪律保持：React.lazy——面板 chunk 不进启动路径；折叠态仅渲染开关按钮
 * （零 IPC 调用零上下文订阅）。Batch 3 变化：开合状态从本地 state 迁
 * idePanelStore（Dock 常驻 → host 注册常在 → home 工作台无 Dock 时
 * ClickableFilePath 检测 isHostActive()=false 走原 openPath 行为）。
 */
import { ChevronsLeftRight, PanelRightClose, PanelRightOpen } from 'lucide-react'
import { lazy, Suspense, useEffect, useState } from 'react'
import { useTranslation } from 'react-i18next'
import { AnimatePresence, motion } from 'motion/react'
import styled from 'styled-components'

import { idePanelStore, useIdePanelStore } from './idePanelStore'

const IdePanel = lazy(() => import('./IdePanel').then((m) => ({ default: m.IdePanel })))

/**
 * E12（f13 T9-F.2）：面板宽度档位（窄 / 标准 / 宽）。
 * 零行为变更锚：默认档 [1] 恰为改前双处硬钉值 min(40vw, 640px)——
 * 未点击档位按钮时渲染输出与改前逐字节等价。宽度唯一承载点 =
 * motion.div animate（PanelFrame 改 100% 填满，消除双处硬钉）。
 */
export const IDE_PANEL_WIDTH_STAGES = ['min(32vw, 480px)', 'min(40vw, 640px)', 'min(56vw, 860px)'] as const

/** E12：档位中文标签（字面文案——cherry i18n 资源文件不在本模块可写范围）。 */
const WIDTH_STAGE_LABELS = ['窄', '标准', '宽'] as const

export interface IdePanelDockProps {
  agentId: string
  sessionId: string
}

export function IdePanelDock({ agentId, sessionId }: IdePanelDockProps) {
  const { t } = useTranslation()
  const { open } = useIdePanelStore()
  // E12：宽度档位（默认 1 = 标准 = 改前硬钉值）；折叠态常驻可预设（与开关按钮同轨可发现）
  const [widthStage, setWidthStage] = useState(1)

  // host 常驻注册（agents 工作台 Dock 在场即注册——折叠不卸载；E5 跳转可用性判据）
  useEffect(() => idePanelStore.registerHost(), [])

  return (
    <>
      <AnimatePresence initial={false}>
        {open && (
          <motion.div
            key="ide-panel"
            initial={{ width: 0, opacity: 0 }}
            animate={{ width: IDE_PANEL_WIDTH_STAGES[widthStage], opacity: 1 }}
            exit={{ width: 0, opacity: 0 }}
            transition={{ duration: 0.25, ease: 'easeInOut' }}
            className="overflow-hidden"
            data-width-stage={widthStage}>
            <PanelFrame>
              <Suspense fallback={<PanelLoading>{t('agent.idePanel.loading')}</PanelLoading>}>
                <IdePanel agentId={agentId} sessionId={sessionId} onClose={() => idePanelStore.setOpen(false)} />
              </Suspense>
            </PanelFrame>
          </motion.div>
        )}
      </AnimatePresence>
      <ToggleRail>
        <ToggleButton
          data-testid="ide-panel-toggle"
          onClick={() => idePanelStore.setOpen(!open)}
          title={open ? t('agent.idePanel.collapse') : t('agent.idePanel.expand')}
          aria-label={open ? t('agent.idePanel.collapse') : t('agent.idePanel.expand')}>
          {open ? <PanelRightClose size={14} /> : <PanelRightOpen size={14} />}
        </ToggleButton>
        {/* E12：宽度档位循环切换（窄→标准→宽；字面中文文案同 IdeEditorPane 先例） */}
        <ToggleButton
          data-testid="ide-panel-width-stage"
          data-stage={widthStage}
          onClick={() => setWidthStage((stage) => (stage + 1) % IDE_PANEL_WIDTH_STAGES.length)}
          title={`面板宽度：${WIDTH_STAGE_LABELS[widthStage]}（点击切换）`}
          aria-label={`面板宽度：${WIDTH_STAGE_LABELS[widthStage]}（点击切换）`}>
          <ChevronsLeftRight size={13} />
        </ToggleButton>
      </ToggleRail>
    </>
  )
}

const PanelFrame = styled.div`
  display: flex;
  flex-direction: column;
  height: 100%;
  /* E12：宽度唯一承载点上移 motion.div（档位驱动），frame 填满容器——消除双处硬钉 */
  width: 100%;
`

const PanelLoading = styled.div`
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
  font-size: 12px;
  color: var(--color-text-3, var(--color-text-2));
`

/** 开关轨道：消息流右缘窄条（常驻可发现，不遮挡内容）。 */
const ToggleRail = styled.div`
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  width: 26px;
  flex-shrink: 0;
  border-left: 0.5px solid var(--color-border);
  background: var(--color-background);
`

const ToggleButton = styled.button`
  width: 20px;
  height: 34px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--color-border);
  border-radius: 5px;
  background: var(--color-background-soft, var(--color-background));
  color: var(--color-text-2);
  cursor: pointer;
  padding: 0;

  &:hover {
    color: var(--color-primary);
    border-color: var(--color-primary);
  }
`

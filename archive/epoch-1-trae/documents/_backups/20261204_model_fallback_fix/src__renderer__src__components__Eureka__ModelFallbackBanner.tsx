/**
 * ModelFallbackBanner —— 本地降级模型持续横幅（f44 F44-A3，FC2）。
 *
 * 全局可见（chatbox + eureka）：挂载于 PersistGate 内 / U6Gate 附近。
 * 无标准 provider 时显示「本地降级模型（GPU/CPU）· 建议配置标准模型 · 去配置」；
 * 配置标准 provider 后由 hook 的 visible=false 使其消失（不抢占）。
 *
 * 机判锚：容器 `data-model-fallback-banner="on"` + `data-model-fallback-mode={mode}`；
 * 按钮 `data-model-fallback-configure="on"`。
 */
import { useLocalModelFallback } from '@renderer/hooks/useLocalModelFallback'
import type { FC } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

const ModelFallbackBanner: FC = () => {
  const { t } = useTranslation()
  const { visible, degraded, mode, openSettings } = useLocalModelFallback()

  if (!visible) return null

  return (
    <Banner
      role="status"
      data-testid="model-fallback-banner"
      data-model-fallback-banner="on"
      data-model-fallback-degraded={degraded ? 'on' : 'off'}
      data-model-fallback-mode={mode}>
      {degraded ? (
        <DegradedNotice data-model-fallback-degraded-notice="on">
          {t('eureka.localFallback.degradedNotice', '本地试用模型不支持任何 eureka 功能')}
        </DegradedNotice>
      ) : (
        <>
          <Label>{t('eureka.localFallback.label', { mode: t(`eureka.localFallback.mode.${mode}`) })}</Label>
          <Hint>{t('eureka.localFallback.hint')}</Hint>
        </>
      )}
      <ConfigureButton type="button" data-model-fallback-configure="on" onClick={openSettings}>
        {t('eureka.localFallback.configure')}
      </ConfigureButton>
    </Banner>
  )
}

export default ModelFallbackBanner

const Banner = styled.div`
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  z-index: 1000;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 10px;
  padding: 4px 12px;
  font-size: 12px;
  background: var(--color-warning-bg, rgba(250, 173, 20, 0.12));
  border-bottom: 1px solid var(--color-warning-border, rgba(250, 173, 20, 0.4));
  color: var(--color-text-1);
  /* 不遮挡关键交互：容器穿透点击，仅按钮可交互。 */
  pointer-events: none;
`

const Label = styled.span`
  font-weight: 600;
`

const Hint = styled.span`
  color: var(--color-text-2);
`

const DegradedNotice = styled.span`
  font-weight: 600;
  color: var(--color-error, #e5484d);
`

const ConfigureButton = styled.button`
  pointer-events: auto;
  cursor: pointer;
  border: 1px solid var(--color-border);
  border-radius: 6px;
  padding: 1px 10px;
  font-size: 12px;
  background: var(--color-background-soft);
  color: var(--color-text-1);
`

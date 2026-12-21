/**
 * ModelFallbackBanner —— 本地降级模型持续横幅（f44 F44-A3，FC2）。
 *
 * 全局可见（chatbox + eureka）：挂载于 PersistGate 内 / U6Gate 附近。
 * 无标准 provider 时显示「本地降级模型（GPU/CPU）· 建议配置标准模型 · 去配置」；
 * 配置标准 provider 后由 hook 的 visible=false 使其消失（不抢占）。
 *
 * 2026-12-04 人类指令：由整行横贯改为「顶部居中的半透明黄色药丸」——外层 full-width
 * 透明且 pointer-events:none（不拦左右、不遮交互），内层只兜住文字/按钮；去掉整行
 * border-bottom。
 *
 * 2026-12-04 根因更正（dev-313 实证）：真根因不是「缺 no-drag」，而是药丸原 `top:6px`
 * 整块落在 frameless 窗口顶部 44px 拖拽带内，OS `WM_NCHITTEST`@按钮中心返回 HTCAPTION，
 * 真实鼠标点击被当拖窗吞掉；fixed 兄弟层上的 `-webkit-app-region:no-drag` 对 Windows
 * 无效。修复 = 药丸下移到拖拽带之下（`top: var(--navbar-height)`，=44px）。外层
 * pointer-events:none 与内层 no-drag 保留作为防御。
 *
 * 2026-12-04 人类指令（top 模式）：药丸移入 TabsBar 行内居中——整个 GUI 最顶端。`placement`
 * 默认 `floating`（保持旧形态）；`tabs-bar` 时作为 TabsBar 中间 grid 单元（CenterOverlay）的
 * 重叠居中子元素，**保持 in-flow relative**（实测本 Electron 下 absolute/fixed/transform 元素的
 * no-drag 无效，只有 in-flow 的 no-drag 能挖出可点击区）。
 *
 * 机判锚：容器 `data-model-fallback-banner="on"` + `data-model-fallback-mode={mode}` +
 * `data-model-fallback-placement={placement}`；药丸 `data-model-fallback-pill="on"`；
 * 按钮 `data-model-fallback-configure="on"`。
 */
import { useLocalModelFallback } from '@renderer/hooks/useLocalModelFallback'
import type { CSSProperties, FC } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

export type ModelFallbackBannerPlacement = 'tabs-bar' | 'floating'

export interface ModelFallbackBannerProps {
  /**
   * `floating`（默认，兼容旧调用）= fixed 药丸，浮在顶栏下方。
   * `tabs-bar` = 作为 TabsBar 直接子元素，绝对定位到顶栏行内居中（整个 GUI 最顶端）。
   */
  placement?: ModelFallbackBannerPlacement
}

// tabs-bar 模式：**必须保持 in-flow**（position:relative，不用 absolute/fixed/transform）——
// 本 Electron 下 `-webkit-app-region:no-drag` 对 absolute/fixed/transform 元素不生效，只有
// in-flow 元素的 no-drag 能真正从 drag 带里挖出可点击区。居中由外层的 TabsBar grid 单元
// （CenterOverlay，justify-self:center）承担。外层 pointer-events:none 不拦 tab 交互，仅药丸可点。
const TABS_BAR_STYLE: CSSProperties = {
  position: 'relative',
  top: 'auto',
  left: 'auto',
  right: 'auto',
  transform: 'none',
  zIndex: 2,
  padding: 0,
  display: 'inline-flex',
  pointerEvents: 'none'
}

const ModelFallbackBanner: FC<ModelFallbackBannerProps> = ({ placement = 'floating' }) => {
  const { t } = useTranslation()
  const { visible, degraded, mode, openSettings } = useLocalModelFallback()

  if (!visible) return null

  return (
    <Banner
      style={placement === 'tabs-bar' ? TABS_BAR_STYLE : undefined}
      role="status"
      data-testid="model-fallback-banner"
      data-model-fallback-banner="on"
      data-model-fallback-placement={placement}
      data-model-fallback-degraded={degraded ? 'on' : 'off'}
      data-model-fallback-mode={mode}>
      <Pill data-model-fallback-pill="on">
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
      </Pill>
    </Banner>
  )
}

export default ModelFallbackBanner

// 外层：全宽、透明、只用于居中；pointer-events:none 不拦左右交互、不遮内容。
const Banner = styled.div`
  position: fixed;
  /* 下移到 frameless 顶部 44px 拖拽带之下，避免 OS 把按钮判定为 HTCAPTION 吞掉点击（dev-313 实证）。 */
  top: var(--navbar-height);
  left: 0;
  right: 0;
  z-index: 1000;
  display: flex;
  justify-content: center;
  padding: 0 12px;
  background: transparent;
  pointer-events: none;
`

// 内层药丸：半透明黄色衬底只兜住文字/按钮，整体居中，不横贯。
const Pill = styled.div`
  display: inline-flex;
  align-items: center;
  gap: 8px;
  max-width: 100%;
  padding: 3px 12px;
  border-radius: 8px;
  font-size: 12px;
  background: var(--color-warning-bg, rgba(250, 173, 20, 0.18));
  color: var(--color-text-1);
  /* 防御性 no-drag（真正修复是把药丸移出 drag 带，见 Banner top）。 */
  -webkit-app-region: no-drag;
  pointer-events: auto;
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
  -webkit-app-region: no-drag;
  cursor: pointer;
  border: 1px solid var(--color-border);
  border-radius: 6px;
  padding: 1px 10px;
  font-size: 12px;
  background: var(--color-background-soft);
  color: var(--color-text-1);
`

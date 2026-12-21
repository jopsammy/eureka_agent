/**
 * EurekaForceInitButton — W6-C（f29 追加波）强制初始化入口。
 *
 * 定位：eureka 启用时挂在 Madoka 开关右侧同一行；点击调用 hook 的 `forceInit()`
 *      ——`init(root, { force: true })`，**不因 .eureka 已存在而跳过**。
 * 边界：纯触发按钮；不自行判定是否已存在（控制器负责）。
 *
 * 2026-12-02 GUI 修复批 [10]（人类授权）：仅美术升级，位置不变。
 *  - 图标 RotateCcw → FolderCog（避免「普通刷新」误读）；
 *  - 警示色 + 右上角小徽标点（一眼可辨非普通刷新）；
 *  - tooltip 全文走既有 key `eureka.forceInit.tooltip`；
 *  - 点击二次确认由装配点 MadokaSwitch 经 Modal.confirm 承接（本组件保持纯触发）。
 * 机判锚：`[data-eureka-force-init]`。
 */
import { FolderCog } from 'lucide-react'
import type { FC } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

export interface EurekaForceInitButtonProps {
  onForceInit: () => void
  disabled?: boolean
  size?: number
}

const ForceButton = styled.button<{ $size: number }>`
  position: relative;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: ${(p) => p.$size}px;
  height: ${(p) => p.$size}px;
  margin-left: 4px;
  padding: 0;
  border: none;
  border-radius: 6px;
  background: transparent;
  color: var(--color-warning);
  cursor: pointer;
  -webkit-app-region: no-drag;

  &:hover {
    color: var(--color-error);
    background: var(--color-warning-bg);
  }

  &:disabled {
    opacity: 0.5;
    cursor: not-allowed;
  }
`

// 右上角小徽标点：提示这是「危险/非普通刷新」操作
const BadgeDot = styled.span`
  position: absolute;
  top: 1px;
  right: 1px;
  width: 5px;
  height: 5px;
  border-radius: 50%;
  background: var(--color-error);
  pointer-events: none;
`

const EurekaForceInitButton: FC<EurekaForceInitButtonProps> = ({ onForceInit, disabled = false, size = 16 }) => {
  const { t } = useTranslation()

  return (
    <ForceButton
      type="button"
      $size={size}
      data-eureka-force-init="true"
      title={t('eureka.forceInit.tooltip')}
      aria-label="强制初始化工程仓"
      disabled={disabled}
      onClick={() => onForceInit()}>
      <FolderCog size={size - 2} />
      {!disabled && <BadgeDot aria-hidden="true" />}
    </ForceButton>
  )
}

export default EurekaForceInitButton

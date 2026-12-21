/**
 * Eureka mini mark（f30 B6 D5b，U3b 图标项）——工作区 tab 图标。
 *
 * 决策记录（人类 2026-10-18「火箭不要了，直接从 logo 开始动手」）：
 * 弃用 Rocket / MousePointerClick；采用 A-sliced-e 品牌 mark（E 四 rect + accent 圆），
 * 几何与 `test_reports/f30/b2_logo/color_schemes/03-ember/mark.svg` 逐字一致（96 viewBox 缩放）。
 * 若 14px 下可辨性在 D5b 复验中不足，可在收敛段微调尺寸（不阻断）。
 */
import type { FC } from 'react'

interface EurekaMarkMiniProps {
  size?: number
}

const EurekaMarkMini: FC<EurekaMarkMiniProps> = ({ size = 14 }) => (
  <svg width={size} height={size} viewBox="0 0 96 96" aria-hidden="true" style={{ display: 'block' }}>
    <g fill="#C2410C">
      <rect x="14" y="14" width="16" height="68" rx="3" />
      <rect x="38" y="14" width="44" height="16" rx="3" />
      <rect x="38" y="40" width="26" height="16" rx="3" />
      <rect x="38" y="66" width="44" height="16" rx="3" />
    </g>
    <circle cx="75.5" cy="48" r="6.5" fill="#F5A623" />
  </svg>
)

export default EurekaMarkMini

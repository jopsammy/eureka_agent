/**
 * F21 R9-1（2026-10-07，人类裁决「顶栏徽标字太多，太啰嗦了」）：R8-3 徽标精简。
 *
 * 人类原话：「常规根本需要这么多字，部分信息也根本上是跟 blackbox 大量信息是重叠的。
 * 常规的就是一个点就行了。多开的时候有克制表达这是多开的实例就行……如果有（blackbox
 * 能识别实例——R9-1a 已落地：面板顶栏实例 tag 同源同值 + 导出 instance.json），则连
 * 编号都不需要。」——实例详情面由 blackbox 承载，徽标只留「一眼可辨形态」：
 *
 * - 常规（dev-default/baseline）= 纯色点，无文字；hover 极简 tooltip = tag 一词。
 * - 多开 = 点 +「多开」二字（克制小标签；不带编号/tag）。
 * - 自迭代 = 点（琥珀强调保留）+「自迭代」二字（同克制）。
 * - 端口谱/pid/offset 等长信息全部下线（blackbox 已承载）。
 * - 形态判读数据驱动（R8-3 语义不变）：mode==='self-iteration' → 自迭代；
 *   dev+offset>0 → 多开；dev+offset=0 → 常规。
 * - 探锚保留（不删旧锚）：data-eureka="instance-badge" / -tone / -mode / -dot /
 *   -label（多开·自迭代态）/ -tag（迁入 tooltip 内）+ -tooltip；新增根属性
 *   data-eureka-tag（零文字形态下 tag 机器可读——探针面，替代旧 tag 文本锚）。
 * - 数据源：既有 IPC `window.api.eurekaInstance.getInfo()`（不新增 IPC）。挂载时拉取
 *   一次即定；失败/缺席/形状不合 → 静默不渲染（A3 诚实缺席，不炸 UI、不补假数据）。
 * - dev-only 门控：import.meta.env.DEV（打包形态整棵不渲染且不发 IPC——门控先于观测）；
 *   prop 形态仅测试 seam（SpawnInstanceButton 同款）。
 * - TDZ 纪律：零 store 静态引用（不引 @renderer/store）——只用 window.api + 局部 state
 *   （AGENTS §4.8 已知环规避；同 SpawnInstanceButton:125-127 备注）。
 *
 * 变更文档：.trae/documents/20261007_模块8_顶栏实例徽标.md（R8-3）+
 * 20261007_模块8_顶栏徽标精简.md（R9-1，本批）。
 */
import { Tooltip } from 'antd'
import { t } from 'i18next'
import { useEffect, useState } from 'react'

/** 徽标消费面（getInfo 返回子集——渲染层不跨进程导入类型；形状守卫见 asBadgeInfo）。 */
interface InstanceBadgeInfo {
  instanceTag: string
  mode: 'dev' | 'self-iteration'
  spectrumOffset: number
  pid?: number
  ports?: { vite?: number; kernel?: number; bridge?: number | null }
}

type BadgeTone = 'regular' | 'multi' | 'self-iteration'

/** 形态判读（数据驱动，非 tag 硬编码）。 */
const toneOf = (info: InstanceBadgeInfo): BadgeTone =>
  info.mode === 'self-iteration' ? 'self-iteration' : info.spectrumOffset > 0 ? 'multi' : 'regular'

/** 克制调色（R8-3 人类裁定沿用：无伤大雅 + 明显 + 克制；仅自迭代给强调色）。 */
const TONE_PALETTE: Record<BadgeTone, { dot: string; text: string; border: string; bg: string }> = {
  regular: {
    dot: '#8a8f98',
    text: 'var(--color-text-2, #8a8f98)',
    border: 'rgba(127, 127, 127, 0.35)',
    bg: 'transparent'
  },
  multi: {
    dot: '#8a8f98',
    text: 'var(--color-text-2, #8a8f98)',
    border: 'rgba(127, 127, 127, 0.35)',
    bg: 'transparent'
  },
  'self-iteration': {
    dot: '#b45309',
    text: '#b45309',
    border: 'rgba(180, 83, 9, 0.45)',
    bg: 'rgba(180, 83, 9, 0.08)'
  }
}

const TONE_LABEL: Record<BadgeTone, [key: string, fallback: string]> = {
  regular: ['agent.instanceBadge.regular', '常规'],
  multi: ['agent.instanceBadge.multi', '多开'],
  'self-iteration': ['agent.instanceBadge.selfIteration', '自迭代']
}

/** getInfo 最小形状守卫（IPC 面不可直接采信；不合形状 = 视为缺席）。 */
const asBadgeInfo = (raw: unknown): InstanceBadgeInfo | null => {
  if (!raw || typeof raw !== 'object') return null
  const r = raw as Partial<InstanceBadgeInfo>
  if (typeof r.instanceTag !== 'string' || r.instanceTag.length === 0) return null
  if (r.mode !== 'dev' && r.mode !== 'self-iteration') return null
  if (typeof r.spectrumOffset !== 'number') return null
  return r as InstanceBadgeInfo
}

const InstanceBadge = ({ dev = import.meta.env.DEV }: { dev?: boolean }) => {
  const [info, setInfo] = useState<InstanceBadgeInfo | null>(null)

  // 挂载时拉取一次（实例身份进程内不变）；失败/缺席静默零渲染。门控先于观测（打包形态不发 IPC）。
  useEffect(() => {
    if (!dev) return undefined
    let cancelled = false
    const api = window.api?.eurekaInstance
    if (!api || typeof api.getInfo !== 'function') return undefined
    api
      .getInfo()
      .then((raw) => {
        if (!cancelled) setInfo(asBadgeInfo(raw))
      })
      .catch(() => {
        /* 失败静默：不渲染（不得炸 UI） */
      })
    return () => {
      cancelled = true
    }
  }, [dev])

  if (!dev || !info) return null

  const tone = toneOf(info)
  const palette = TONE_PALETTE[tone]
  // R9-1：常规 = 纯色点零文字（t() 不调用——i18n 缺 key 噪声随之消失）；多开/自迭代 = 点+二字
  const showLabel = tone !== 'regular'
  const label = showLabel ? t(TONE_LABEL[tone][0], TONE_LABEL[tone][1]) : ''

  // R9-1 极简 tooltip：仅 tag 一词（端口谱/pid/offset 下线——blackbox 承载）
  const tooltip = (
    <div data-eureka="instance-badge-tooltip">
      <span data-eureka="instance-badge-tag">{info.instanceTag}</span>
    </div>
  )

  return (
    <Tooltip title={tooltip} mouseEnterDelay={0.5}>
      <span
        data-eureka="instance-badge"
        data-eureka-tone={tone}
        data-eureka-mode={info.mode}
        data-eureka-tag={info.instanceTag}
        aria-label={info.instanceTag}
        style={
          showLabel
            ? {
                display: 'inline-flex',
                alignItems: 'center',
                gap: 5,
                padding: '1px 8px',
                borderRadius: 9,
                border: `1px solid ${palette.border}`,
                color: palette.text,
                background: palette.bg,
                fontSize: 12,
                lineHeight: '18px',
                whiteSpace: 'nowrap',
                userSelect: 'none'
              }
            : {
                // 纯色点形态：无胶囊无文字；微 padding 扩大 hover 命中区（点仅 6px）
                display: 'inline-flex',
                alignItems: 'center',
                padding: '3px 3px',
                lineHeight: 0,
                whiteSpace: 'nowrap',
                userSelect: 'none'
              }
        }>
        <span
          data-eureka="instance-badge-dot"
          aria-hidden="true"
          style={{ flex: 'none', width: 6, height: 6, borderRadius: '50%', background: palette.dot }}
        />
        {showLabel && <span data-eureka="instance-badge-label">{label}</span>}
      </span>
    </Tooltip>
  )
}

export default InstanceBadge

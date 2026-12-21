/**
 * EurekaProbeButton — f29 WP1 轻量入口（探测 + init 请示）
 *
 * 现状：**未挂载**。§4.2.1 D 组仅列本文件与 `useEurekaProbe`，不含任何宿主文件；
 *      挂点缺口见 `test_reports/f29/w1/wp1_gap_audit.md §三`（闸门包 §六）。
 * 约束：文案走 `settings.eureka.probe.*`（不触碰顶层 `eureka.*` 命名空间）；
 *      不依赖 styled-components（保持叶子最轻）。
 * 机判锚（供后续通道 B / MDLT 使用）：
 *   root[data-eureka-probe-state]
 *   [data-eureka-probe-trigger] / [data-eureka-probe-approve] / [data-eureka-probe-decline]
 *   [data-eureka-probe-result][data-exists][data-degraded]
 *   [data-eureka-pair-<key>]（六对标物）/ [data-eureka-probe-initialized]
 */
import type { CSSProperties, FC } from 'react'
import { useTranslation } from 'react-i18next'

import { EUREKA_PAIR_KEYS, isEurekaMissing, useEurekaProbe } from '@renderer/hooks/agents/useEurekaProbe'

export interface EurekaProbeButtonProps {
  /** 工程根绝对路径；由宿主注入（renderer 侧无工程根解析通道，见 gap audit G-1）。 */
  root: string
  className?: string
}

const wrapStyle: CSSProperties = {
  display: 'inline-flex',
  flexDirection: 'column',
  gap: 6,
  fontSize: 12,
  lineHeight: 1.5
}

const triggerStyle: CSSProperties = {
  display: 'inline-flex',
  alignItems: 'center',
  gap: 6,
  padding: '4px 10px',
  borderRadius: 6,
  border: '1px solid rgba(194, 65, 12, 0.35)',
  background: 'transparent',
  color: 'inherit',
  cursor: 'pointer'
}

const panelStyle: CSSProperties = {
  display: 'flex',
  flexDirection: 'column',
  gap: 4,
  padding: '6px 8px',
  borderRadius: 6,
  background: 'rgba(127, 127, 127, 0.08)'
}

const pairRowStyle: CSSProperties = { display: 'flex', flexWrap: 'wrap', gap: 6 }

const EurekaProbeButton: FC<EurekaProbeButtonProps> = ({ root, className }) => {
  const { t } = useTranslation()
  const { phase, result, initResult, error, probe, initSkeleton, decline } = useEurekaProbe(root)
  const busy = phase === 'probing' || phase === 'initializing'
  const missing = result !== null && isEurekaMissing(result)

  const pairLabel = (key: string): string =>
    t(`settings.eureka.probe.pair${key.charAt(0).toUpperCase()}${key.slice(1)}`)

  const degradedReason = (value: string): string => {
    if (value === 'timeout') return t('settings.eureka.probe.degradedTimeout')
    if (value === 'permission') return t('settings.eureka.probe.degradedPermission')
    return value
  }

  const describeError = (raw: string): string => {
    if (raw === 'init refused: probe result is not an authoritative missing state') {
      return t('settings.eureka.probe.initRefused')
    }
    if (raw === 'probe failed') return t('settings.eureka.probe.failed')
    if (raw === 'init failed') return t('settings.eureka.probe.initFailed')
    return t('settings.eureka.probe.failed')
  }

  return (
    <div className={className} data-eureka-probe-root={root} data-eureka-probe-state={phase} style={wrapStyle}>
      <button
        type="button"
        data-eureka-probe-trigger="true"
        disabled={busy}
        onClick={() => {
          void probe()
        }}
        style={triggerStyle}>
        {busy ? t('settings.eureka.probe.probing') : t('settings.eureka.probe.triggerLabel')}
      </button>

      {result ? (
        <div
          data-eureka-probe-result="true"
          data-exists={result.exists ? 'true' : 'false'}
          data-degraded={result.degraded ?? ''}
          data-elapsed-ms={String(result.elapsedMs)}>
          <div>
            {result.degraded
              ? t('settings.eureka.probe.degraded', { reason: degradedReason(result.degraded) })
              : result.exists
                ? t('settings.eureka.probe.exists')
                : t('settings.eureka.probe.missing')}
          </div>
          {result.exists ? (
            <div style={pairRowStyle}>
              {EUREKA_PAIR_KEYS.map((key) => (
                <span key={key} {...{ [`data-eureka-pair-${key}`]: result.pairs[key] ? 'true' : 'false' }}>
                  {pairLabel(key)}:
                  {result.pairs[key] ? t('settings.eureka.probe.pairYes') : t('settings.eureka.probe.pairNo')}
                </span>
              ))}
            </div>
          ) : null}
        </div>
      ) : null}

      {missing && phase === 'ready' ? (
        <div data-eureka-probe-confirm="true" style={panelStyle}>
          <span>{t('settings.eureka.probe.confirm')}</span>
          <div style={{ display: 'flex', gap: 6 }}>
            <button
              type="button"
              data-eureka-probe-approve="true"
              onClick={() => {
                void initSkeleton()
              }}>
              {t('settings.eureka.probe.approve')}
            </button>
            <button type="button" data-eureka-probe-decline="true" onClick={decline}>
              {t('settings.eureka.probe.decline')}
            </button>
          </div>
        </div>
      ) : null}

      {phase === 'declined' ? (
        <div data-eureka-probe-declined="true">{t('settings.eureka.probe.declined')}</div>
      ) : null}

      {phase === 'initialized' && initResult ? (
        <div data-eureka-probe-initialized={String(initResult.created.length)}>
          {t('settings.eureka.probe.initialized', { count: initResult.created.length })}
        </div>
      ) : null}

      {error ? (
        <div data-eureka-probe-error="true" data-eureka-probe-error-raw={error} title={error}>
          {describeError(error)}
        </div>
      ) : null}
    </div>
  )
}

export default EurekaProbeButton

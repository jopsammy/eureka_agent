/**
 * EurekaProjectInitPerformance — 初始化真实进度演出（2026-12-14 重写）。
 *
 * 设计理念（对齐 blackbox 启动演出，非视觉对标）：
 * - 一像素一真相：只渲染已揭示的真实步骤（不预铺 pending 行、不造步骤、无假百分比）；
 * - 走到哪列到哪：固定空间序（rules→skills→agents→specs→config→documents）；
 * - 实测耗时/计数：每步显示真实耗时与模板文件计数；
 * - 逐项低保由 useEurekaProjectInit 控制器驱动（本组件只按相位与已揭示 steps 呈现）；
 * - 诚实收束：摘要仅在 done/error 出现；error 绝不宣告完成。
 *
 * 白屏修复（2026-12-14）：彻底不使用 styled-components keyframes 对象做任何插值
 * （旧组件在未标记模板字符串中嵌入 keyframes 对象 → keyframes.toString() 抛 errors.md#12）。
 * 入场动效改用组件内 scoped `<style>` 声明 `@keyframes`，styled 组件只写静态字面动画名；
 * reduced-motion 通过 hook + CSS 媒体查询双降级。
 *
 * 机判锚：`[data-eureka-init-performance]` + `[data-eureka-init-phase="<phase>"]`
 *        + `[data-eureka-init-root]`
 *        + `[data-eureka-init-pair="<key>"]` + `[data-eureka-init-step-status]`
 *        + `[data-eureka-init-step-ms]`
 *        + `[data-eureka-init-summary]` + `[data-eureka-init-skip]`。
 */
import type {
  EurekaInitPerformancePhase,
  EurekaProjectInitOutcome,
  EurekaProjectInitStep
} from '@renderer/hooks/agents/useEurekaProjectInit'
import { EUREKA_PROJECT_PAIR_KEYS } from '@renderer/hooks/agents/useEurekaProjectInit'
import { usePrefersReducedMotion } from '@renderer/hooks/usePrefersReducedMotion'
import type { FC } from 'react'
import { createPortal } from 'react-dom'
import styled from 'styled-components'

export interface EurekaProjectInitPerformanceProps {
  phase: EurekaInitPerformancePhase
  root?: string | null
  /** 已揭示的真实步骤（按揭示游标切片；本组件不再过滤/预铺）。 */
  steps?: EurekaProjectInitStep[]
  initResult?: EurekaProjectInitOutcome | null
  elapsedMs?: number | null
  error?: string | null
  skipped?: boolean
  onSkip?: () => void
}

const Overlay = styled.div`
  position: fixed;
  inset: 0;
  z-index: 2990;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(120, 53, 15, 0.22);
  -webkit-app-region: no-drag;
`

const Stage = styled.div`
  position: relative;
  width: min(460px, calc(100vw - 48px));
  display: flex;
  flex-direction: column;
  gap: 12px;
  padding: 20px 20px 18px;
  border-radius: 14px;
  border: 1px solid rgba(234, 88, 12, 0.28);
  background: linear-gradient(180deg, #fffdf9 0%, #fff7ed 100%);
  color: #431407;
  box-shadow: 0 18px 48px rgba(124, 45, 18, 0.22);
  font-size: 13px;
  overflow: hidden;

  @media (prefers-reduced-motion: reduce) {
    & * {
      animation: none !important;
      transition: none !important;
    }
  }
`

const TitleRow = styled.div`
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 12px;
`

const Title = styled.strong`
  font-size: 15px;
  font-weight: 700;
  color: #9a3412;
  letter-spacing: 0.01em;
`

const Caption = styled.span`
  font-size: 11px;
  color: #b45309;
`

const RootRow = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 7px 10px;
  border-radius: 8px;
  border: 1px solid rgba(245, 166, 35, 0.28);
  background: rgba(245, 166, 35, 0.1);
  font-size: 11px;
  color: #78350f;
  min-width: 0;
`

const RootValue = styled.span`
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
`

const StepsArea = styled.div`
  display: flex;
  flex-direction: column;
  gap: 6px;
  min-height: 36px;
`

const EmptyHint = styled.div`
  padding: 8px 2px;
  font-size: 12px;
  color: #b45309;
`

const StepRow = styled.div<{ $failed: boolean; $reduced: boolean }>`
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px 8px;
  padding: 7px 10px;
  border-radius: 8px;
  border: 1px solid ${(p) => (p.$failed ? 'rgba(220, 38, 38, 0.4)' : 'rgba(194, 65, 12, 0.14)')};
  background: ${(p) => (p.$failed ? 'rgba(254, 226, 226, 0.7)' : 'rgba(255, 255, 255, 0.86)')};
  animation: eureka-init-row-in 200ms ease-out both;
  ${(p) => (p.$reduced ? 'animation: none;' : '')}
`

const StepDot = styled.span<{ $outcome: EurekaProjectInitStep['outcome']; $reduced: boolean }>`
  display: inline-block;
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
  background: ${(p) =>
    p.$outcome === 'failed' ? '#dc2626' : p.$outcome === 'present' ? '#b45309' : '#c2410c'};
  box-shadow: 0 0 0 2px ${(p) => (p.$outcome === 'failed' ? 'rgba(220,38,38,0.16)' : 'rgba(245,166,35,0.22)')};
  animation: eureka-init-dot-in 220ms ease-out both;
  ${(p) => (p.$reduced ? 'animation: none;' : '')}
`

const StepName = styled.span`
  font-weight: 600;
  color: #7c2d12;
  min-width: 58px;
`

const StepStatus = styled.span<{ $failed: boolean }>`
  font-size: 12px;
  color: ${(p) => (p.$failed ? '#b91c1c' : '#9a3412')};
`

const StepMeta = styled.span`
  font-size: 11px;
  color: #92400e;
`

const StepReason = styled.span`
  flex-basis: 100%;
  font-size: 11px;
  color: #b91c1c;
  line-height: 1.45;
  word-break: break-word;
`

const StepMs = styled.span`
  margin-left: auto;
  font-size: 11px;
  font-variant-numeric: tabular-nums;
  color: #a16207;
`

const SummaryRow = styled.div<{ $failed: boolean }>`
  padding: 8px 10px;
  border-radius: 8px;
  border: 1px solid ${(p) => (p.$failed ? 'rgba(220, 38, 38, 0.35)' : 'rgba(194, 65, 12, 0.24)')};
  background: ${(p) => (p.$failed ? 'rgba(254, 226, 226, 0.65)' : 'rgba(255, 237, 213, 0.75)')};
  color: ${(p) => (p.$failed ? '#b91c1c' : '#9a3412')};
  font-size: 12px;
  font-weight: 600;
  line-height: 1.5;
`

const Footer = styled.div`
  display: flex;
  justify-content: flex-end;
`

const SkipButton = styled.button`
  padding: 5px 12px;
  border-radius: 7px;
  border: 1px solid rgba(194, 65, 12, 0.28);
  background: rgba(255, 255, 255, 0.8);
  color: #9a3412;
  font-size: 12px;
  cursor: pointer;

  &:hover {
    background: rgba(255, 237, 213, 0.95);
    border-color: rgba(194, 65, 12, 0.5);
  }
`

const PHASE_CAPTIONS: Record<EurekaInitPerformancePhase, string> = {
  idle: '',
  scanning: '正在初始化工程仓…',
  lighting: '正在落定工程仓…',
  assembling: '正在收束…',
  done: '初始化完成',
  error: '初始化失败'
}

const OUTCOME_LABELS: Record<EurekaProjectInitStep['outcome'], string> = {
  created: '新建',
  present: '已存在',
  failed: '失败'
}

const ScopedKeyframes: FC = () => (
  <style>{`
    @keyframes eureka-init-row-in {
      from { opacity: 0; transform: translateY(4px); }
      to { opacity: 1; transform: translateY(0); }
    }
    @keyframes eureka-init-dot-in {
      0% { transform: scale(0.6); opacity: 0.4; }
      60% { transform: scale(1.15); opacity: 1; }
      100% { transform: scale(1); opacity: 1; }
    }
  `}</style>
)

const orderSteps = (steps: EurekaProjectInitStep[]): EurekaProjectInitStep[] =>
  [...steps]
    .filter((item) => Boolean(item) && EUREKA_PROJECT_PAIR_KEYS.includes(item.step))
    .sort((a, b) => EUREKA_PROJECT_PAIR_KEYS.indexOf(a.step) - EUREKA_PROJECT_PAIR_KEYS.indexOf(b.step))

const EurekaProjectInitPerformance: FC<EurekaProjectInitPerformanceProps> = ({
  phase,
  root,
  steps,
  initResult,
  elapsedMs,
  error,
  skipped = false,
  onSkip
}) => {
  const reduced = usePrefersReducedMotion()

  if (phase === 'idle' || typeof document === 'undefined') return null

  const visibleSteps = orderSteps(steps ?? [])
  const failedStep = visibleSteps.find((item) => item.outcome === 'failed')
  const showSkip = Boolean(onSkip) && (phase === 'scanning' || phase === 'lighting' || phase === 'assembling')
  const showSummary = phase === 'done' || phase === 'error'

  let summaryText = ''
  if (phase === 'done') {
    const createdCount = initResult?.created?.length ?? 0
    const refreshedCount = initResult?.refreshed?.length ?? 0
    const skippedCount = initResult?.skipped?.length ?? 0
    const elapsed = typeof elapsedMs === 'number' && Number.isFinite(elapsedMs) ? elapsedMs : 0
    summaryText = `初始化完成 · 新建 ${createdCount} 项 · 刷新 ${refreshedCount} 项 · 跳过 ${skippedCount} 项 · 用时 ${elapsed} ms`
  } else if (phase === 'error') {
    const reason = (typeof error === 'string' && error.trim() !== '' ? error : failedStep?.reason) ?? '未知错误'
    summaryText = `初始化失败 · ${reason}`
  }

  return createPortal(
    <>
      <ScopedKeyframes />
      <Overlay
        data-eureka-init-performance="true"
        data-eureka-init-phase={phase}
        data-eureka-init-skipped={skipped ? 'true' : 'false'}>
        <Stage>
          <TitleRow>
            <Title>初始化工程仓</Title>
            <Caption data-eureka-init-caption="true">{PHASE_CAPTIONS[phase]}</Caption>
          </TitleRow>

          <RootRow>
            <span>当前工程根：</span>
            <RootValue data-eureka-init-root={root ?? ''} title={root ?? ''}>
              {root ?? '（未解析）'}
            </RootValue>
          </RootRow>

          <StepsArea>
            {visibleSteps.length === 0 ? (
              phase === 'error' ? null : <EmptyHint>等待第一步落定…</EmptyHint>
            ) : (
              visibleSteps.map((item) => {
                const failed = item.outcome === 'failed'
                const files = item.files
                return (
                  <StepRow
                    key={item.step}
                    $failed={failed}
                    $reduced={reduced}
                    data-eureka-init-pair={item.step}
                    data-eureka-init-step-status={item.outcome}
                    data-eureka-init-step-ms={item.durationMs}>
                    <StepDot $outcome={item.outcome} $reduced={reduced} />
                    <StepName>{item.step}</StepName>
                    <StepStatus $failed={failed}>{OUTCOME_LABELS[item.outcome] ?? item.outcome}</StepStatus>
                    {files ? (
                      <StepMeta>
                        +{files.created} 文件 · 刷新 {files.refreshed} · 跳过 {files.skipped}
                      </StepMeta>
                    ) : null}
                    <StepMs>{item.durationMs}ms</StepMs>
                    {failed && item.reason ? <StepReason>{item.reason}</StepReason> : null}
                  </StepRow>
                )
              })
            )}
          </StepsArea>

          {showSummary ? (
            <SummaryRow
              $failed={phase === 'error'}
              data-eureka-init-summary="true"
              data-eureka-init-summary-status={phase === 'error' ? 'error' : 'done'}>
              {summaryText}
            </SummaryRow>
          ) : null}

          {showSkip ? (
            <Footer>
              <SkipButton
                type="button"
                data-eureka-init-skip="true"
                onClick={() => {
                  onSkip?.()
                }}>
                跳过演出
              </SkipButton>
            </Footer>
          ) : null}
        </Stage>
      </Overlay>
    </>,
    document.body
  )
}

export default EurekaProjectInitPerformance

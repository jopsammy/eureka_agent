// 五态判定断言（f9 P2）——融合稿 §2.1「判定区分表」逐条机械化覆盖。
// 核心红线 I3：探针失效/超时/源不可达 → UNKNOWN，绝不 fallback 到「健康」或「故障」。
import { describe, it, expect } from 'vitest'
import { classifyProbe, verdictFor } from '../states'
import { FIVE_STATE_CANONICAL_BOUNDARY } from '../types'

describe('§2.1 判定区分表（观测事实 → 五态，逐行）', () => {
  it('TCP 端口明确拒绝连接 → FAILED（确证：进程不存在）', () => {
    expect(verdictFor('tcp_refused')).toBe('FAILED')
  })

  it('TCP 连接超时无响应 → UNKNOWN（不敢断言死活）', () => {
    expect(verdictFor('tcp_timeout')).toBe('UNKNOWN')
  })

  it('HTTP 回复 5xx → FAILED（确证：服务存在但内部错了）', () => {
    expect(verdictFor('http_5xx')).toBe('FAILED')
  })

  it('探针自己没跑起来 → UNKNOWN（观测工具失效 ≠ 被观测对象失效）', () => {
    expect(verdictFor('probe_self_failure')).toBe('UNKNOWN')
  })

  it('字段缺失 → UNKNOWN', () => {
    expect(verdictFor('field_missing')).toBe('UNKNOWN')
  })

  it('尚未埋点 → UNKNOWN（"我还不知道" ≠ "它本就不该存在"）', () => {
    expect(verdictFor('not_instrumented')).toBe('UNKNOWN')
  })
})

describe('§2.1 ABSENT 纪律与 UNKNOWN 兜底', () => {
  it('enabledWhen 未满足且有声明源 → ABSENT（经声明的合法不存在）', () => {
    expect(
      classifyProbe({ enabledWhenMet: false, hasEnabledWhenDeclaration: true, observation: null })
    ).toBe('ABSENT')
  })

  it('enabledWhen 未满足但无声明源 → UNKNOWN（无声明源的探针不得判 ABSENT）', () => {
    expect(
      classifyProbe({ enabledWhenMet: false, hasEnabledWhenDeclaration: false, observation: null })
    ).toBe('UNKNOWN')
  })

  it('探针启用但尚未返回结果（observation=null）→ UNKNOWN（面②显示「尚未探测」，判定层为 UNKNOWN）', () => {
    expect(
      classifyProbe({ enabledWhenMet: true, hasEnabledWhenDeclaration: true, observation: null })
    ).toBe('UNKNOWN')
  })

  it('I3：超时不许错判 FAILED，拒连不许错判 UNKNOWN（两方向都不 fallback）', () => {
    expect(verdictFor('tcp_timeout')).not.toBe('FAILED')
    expect(verdictFor('tcp_refused')).not.toBe('UNKNOWN')
  })
})

describe('canonical 词汇边界对齐（2026-12-15 U1b）：五态是探针观测判定，不是会话 lifecycle/死亡证据', () => {
  it('UNKNOWN = 观测未知（unknown≠dead；不压终态）', () => {
    const b = FIVE_STATE_CANONICAL_BOUNDARY.UNKNOWN
    expect(b.domain).toBe('probe_observation')
    expect(b.canonicalLifecycle).toBe('not_applicable')
    expect(b.terminal).toBe(false)
    expect(b.deathEvidence).toBe(false)
    expect(b.note).toContain('unknown≠dead')
    expect(b.note).toContain('不压终态')
  })

  it('FAILED = 探针判定失败（不冒充 canonical lifecycle failed，且不是死亡证据）', () => {
    const b = FIVE_STATE_CANONICAL_BOUNDARY.FAILED
    expect(b.domain).toBe('probe_observation')
    expect(b.canonicalLifecycle).toBe('not_applicable')
    expect(b.terminal).toBe(false)
    expect(b.deathEvidence).toBe(false)
    expect(b.note).toContain('不冒充')
  })

  it('五态全部不承载 canonical lifecycle 终态/死亡证据语义', () => {
    for (const s of ['ACTIVE', 'IDLE', 'ABSENT', 'UNKNOWN', 'FAILED'] as const) {
      expect(FIVE_STATE_CANONICAL_BOUNDARY[s].canonicalLifecycle).toBe('not_applicable')
      expect(FIVE_STATE_CANONICAL_BOUNDARY[s].terminal).toBe(false)
      expect(FIVE_STATE_CANONICAL_BOUNDARY[s].deathEvidence).toBe(false)
    }
  })
})

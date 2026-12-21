import { act, cleanup, renderHook } from '@testing-library/react'
import { resolveEurekaSessionId, useEurekaSessionId } from '@renderer/hooks/useEurekaSessionId'
import { __clearKernelIdHintsForTest, rememberKernelIdHint } from '@renderer/store/kernelIdHints'
import { useMemo } from 'react'
import { afterEach, beforeEach, describe, expect, it } from 'vitest'

// 2026-12-10（压缩中状态跨会话感知修复）红先证资产（jsdom renderer / renderHook 纯接线，
// 属 AGENTS §4.8 U-3=A/U-5=A 纯逻辑 hook 例外）：
// 缺陷 = useEurekaSessionId 只 useMemo(...,[topicId])，核 id hint 常在后置 mount 探针写入，
// 不触发重算 ⇒ 首渲染 '' 冻结；压缩状态（useCompactionStatus('')）永远空、切换会话串态。
// 本文件锁死「hint 后置到达 → 无需 topicId 变化即重算」。

const TOPIC_A = 'agent-session:cherry-A'
const TOPIC_B = 'agent-session:cherry-B'
const SID_A = 'ses_A'
const SID_B = 'ses_B'

beforeEach(() => __clearKernelIdHintsForTest())
afterEach(() => {
  // 先卸载（移除订阅）再清缓存，避免 afterEach 的 emit 触发已挂载组件、产生 act 警告。
  cleanup()
  __clearKernelIdHintsForTest()
})

describe('useEurekaSessionId 反应核 id hint（压缩中状态跨会话感知修复）', () => {
  it('agent topic 首渲染 hint 为空 → ""；写入 hint 后无需 topicId 变化即重算为 ses_*', () => {
    const { result } = renderHook(() => useEurekaSessionId(TOPIC_A))
    // 首渲染：hint 未就绪 ⇒ 返回空串（不得凭空造 id）。
    expect(result.current).toBe('')
    // 后置写入（模拟 mount 探针 consumeKernelRunningState 到达）。
    act(() => {
      rememberKernelIdHint('cherry-A', SID_A)
    })
    // 关键断言：hint 到达即重算，无 topicId 变化。
    expect(result.current).toBe(SID_A)
  })

  it('区分力证明：修复前「useMemo([topicId])」形态对同一 hint 写入保持冻结（不改产品码，仅对照）', () => {
    // 复刻修复前的实现（旧 useMemo 只依赖 topicId）——它不是订阅任何 store，
    // 因此 hint 写入后既不重渲也不重算，永远停在首渲染的 ''。这条断言证明本文件
    // 首条用例具备区分力（旧形态必红、新形态必绿）。
    const useLegacy = (topicId?: string): string => useMemo(() => resolveEurekaSessionId(topicId), [topicId])
    const { result } = renderHook(() => useLegacy(TOPIC_A))
    expect(result.current).toBe('')
    act(() => {
      rememberKernelIdHint('cherry-A', SID_A)
    })
    expect(result.current).toBe('')
  })

  it('切换 A→B：B hint 未就绪 → ""（不复用 A）；B hint 到达 → ses_B；切回 A → ses_A（缓存就绪）', () => {
    act(() => {
      rememberKernelIdHint('cherry-A', SID_A)
    })
    const { result, rerender } = renderHook(({ t }: { t: string }) => useEurekaSessionId(t), {
      initialProps: { t: TOPIC_A }
    })
    expect(result.current).toBe(SID_A)

    // 切到 B（hint 未就绪）——必须返回 ''，绝不能复用 A 的会话 id（否则 B 会显示 A 的状态）。
    rerender({ t: TOPIC_B })
    expect(result.current).toBe('')

    // B hint 后置到达 ⇒ 重算为 B。
    act(() => {
      rememberKernelIdHint('cherry-B', SID_B)
    })
    expect(result.current).toBe(SID_B)

    // 切回 A（hint 已缓存）⇒ 立即回 A 的会话 id。
    rerender({ t: TOPIC_A })
    expect(result.current).toBe(SID_A)
  })

  it('非 agent topic 直接以 topicId 作会话 id（不依赖 hint 缓存）', () => {
    const { result } = renderHook(() => useEurekaSessionId('topic-home-1'))
    expect(result.current).toBe('topic-home-1')
  })
})

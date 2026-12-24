/**
 * 上下文用量「小水杯」纯逻辑测试（renderer / jsdom 纯逻辑例外，AGENTS §4.8 U-3=A）。
 *
 * 本文件**不挂载 React 树**——只测 `useSessionContextUsage` 导出的派生纯函数，钉死口径：
 * - 分子 = 最后一条带 token 的 assistant 消息 `usage.prompt_tokens`（不等于 output / reasoning / total）。
 * - 百分比 = round(input / limit.context * 100)；阈值 ≤30 淡绿 / >30 且 ≤70 淡黄 / >70 淡红。
 * - 未知 / 非法上限 → percent=null、level=unknown、degraded=true（绝不伪造）。
 * - 配色映射 low/mid/high/unknown。
 *
 * 红先证：本文件先于实现落地（导入即 RED），实现后 GREEN。
 */
import { describe, expect, it } from 'vitest'

import {
  computeContextUsage,
  contextColor,
  contextLevel,
  contextPercent,
  CONTEXT_THRESHOLDS,
  findLastAssistantUsage,
  findLastClearIndex,
  parseSessionModel,
  readUsageTokens,
  resolveLimitForMessage,
  resolveLimitForRef,
  type ContextUsageMessage,
  type ProviderLimitsMap
} from '../contextUsageModel'

function assistantMsg(usage: Record<string, unknown>, over: Partial<ContextUsageMessage> = {}): ContextUsageMessage {
  return {
    role: 'assistant',
    usage,
    model: { id: 'deepseek-flash', name: 'deepseek-flash', provider: 'deepseek' },
    createdAt: '2026-12-09T10:00:00.000Z',
    updatedAt: '2026-12-09T10:01:00.000Z',
    ...over
  }
}

const LIMITS: ProviderLimitsMap = {
  models: {
    'deepseek-flash': { context: 128000 },
    'deepseek-v4-pro': { context: 256000 }
  },
  asOf: 1
}

describe('contextPercent —— 分子/分母口径', () => {
  it('round(input/limit*100)，四舍五入', () => {
    expect(contextPercent(75000, 128000)).toBe(59) // 58.59 -> 59
    expect(contextPercent(300, 1000)).toBe(30)
    expect(contextPercent(0, 1000)).toBe(0)
    expect(contextPercent(1000, 1000)).toBe(100)
  })

  it('未知 / 非法上限（null / 0 / 负数 / 非有限）→ null（不伪造）', () => {
    expect(contextPercent(500, null)).toBeNull()
    expect(contextPercent(500, 0)).toBeNull()
    expect(contextPercent(500, -1)).toBeNull()
    expect(contextPercent(500, Number.NaN)).toBeNull()
    expect(contextPercent(null, 1000)).toBeNull()
  })
})

describe('contextLevel —— 配色阈值边界（≤30 / 31 / 70 / 71）', () => {
  it('≤30 → low', () => {
    expect(contextLevel(0)).toBe('low')
    expect(contextLevel(CONTEXT_THRESHOLDS.lowMax)).toBe('low') // 30
  })

  it('31 → mid；70 → mid；71 → high', () => {
    expect(contextLevel(31)).toBe('mid')
    expect(contextLevel(CONTEXT_THRESHOLDS.midMax)).toBe('mid') // 70
    expect(contextLevel(71)).toBe('high')
    expect(contextLevel(100)).toBe('high')
  })

  it('未知 → unknown', () => {
    expect(contextLevel(null)).toBe('unknown')
  })
})

describe('contextColor —— 三色映射', () => {
  it('low/mid/high/unknown 各自稳定且两两不同', () => {
    const colors = {
      low: contextColor('low'),
      mid: contextColor('mid'),
      high: contextColor('high'),
      unknown: contextColor('unknown')
    }
    expect(new Set(Object.values(colors)).size).toBe(4)
    expect(colors.low).toMatch(/^#/)
    expect(colors.mid).toMatch(/^#/)
    expect(colors.high).toMatch(/^#/)
    expect(colors.unknown).toMatch(/^#/)
  })
})

describe('findLastAssistantUsage —— 分子取最后一条带 token 的 assistant', () => {
  it('跳过 user 消息的 usage，取最后一条 assistant 的 prompt_tokens', () => {
    const messages: ContextUsageMessage[] = [
      assistantMsg({ prompt_tokens: 100, completion_tokens: 10, total_tokens: 110 }),
      { role: 'user', usage: { total_tokens: 9999 } },
      assistantMsg({ prompt_tokens: 75198, completion_tokens: 946, total_tokens: 76144, thoughts_tokens: 718 })
    ]
    const found = findLastAssistantUsage(messages)
    expect(found).not.toBeNull()
    expect((found!.usage as { prompt_tokens: number }).prompt_tokens).toBe(75198)
  })

  it('最后一条 assistant 无 usage（或无 prompt_tokens）→ 回退到更早的带 token assistant', () => {
    const messages: ContextUsageMessage[] = [
      assistantMsg({ prompt_tokens: 500, completion_tokens: 5, total_tokens: 505 }),
      { role: 'assistant', usage: undefined }
    ]
    const found = findLastAssistantUsage(messages)
    expect((found!.usage as { prompt_tokens: number }).prompt_tokens).toBe(500)
  })

  it('没有任何带 token 的 assistant → null', () => {
    expect(findLastAssistantUsage([])).toBeNull()
    expect(findLastAssistantUsage(undefined)).toBeNull()
    expect(findLastAssistantUsage([{ role: 'user', usage: { total_tokens: 1 } }])).toBeNull()
  })
})

describe('computeContextUsage —— 分子=prompt_tokens（非 output/reasoning/total）+ 百分比 + 降级', () => {
  const messages: ContextUsageMessage[] = [
    assistantMsg({
      prompt_tokens: 75198,
      completion_tokens: 946,
      total_tokens: 76144,
      thoughts_tokens: 718,
      prompt_tokens_details: { cached_tokens: 61440 }
    })
  ]

  it('分子恒取 prompt_tokens，不得取 output / reasoning / total', () => {
    const view = computeContextUsage(messages, LIMITS)
    expect(view.inputTokens).toBe(75198)
    expect(view.inputTokens).not.toBe(view.outputTokens) // 946
    expect(view.inputTokens).not.toBe(view.reasoningTokens) // 718
    expect(view.inputTokens).not.toBe(view.totalTokens) // 76144
    expect(view.outputTokens).toBe(946)
    expect(view.reasoningTokens).toBe(718)
    expect(view.totalTokens).toBe(76144)
    expect(view.cacheReadTokens).toBe(61440)
  })

  it('百分比与 level 用 prompt_tokens 派生', () => {
    const view = computeContextUsage(messages, LIMITS)
    expect(view.percent).toBe(59) // round(75198/128000*100)
    expect(view.level).toBe('mid')
    expect(view.degraded).toBe(false)
  })

  it('未知上限 → percent=null / level=unknown / degraded=true，但输入 tokens 仍在（优雅降级）', () => {
    const view = computeContextUsage(messages, null)
    expect(view.percent).toBeNull()
    expect(view.level).toBe('unknown')
    expect(view.degraded).toBe(true)
    expect(view.inputTokens).toBe(75198) // 仍然展示输入 tokens
  })

  it('无 usage → hasUsage=false，不伪造', () => {
    const view = computeContextUsage([{ role: 'user' }], LIMITS)
    expect(view.hasUsage).toBe(false)
    expect(view.inputTokens).toBeNull()
    expect(view.percent).toBeNull()
    expect(view.level).toBe('unknown')
  })
})

describe('resolveLimitForRef —— 分母解析', () => {
  const limits: ProviderLimitsMap = {
    models: {
      'deepseek-flash': { context: 128000 },
      unknownModel: { context: null },
      zeroModel: { context: 0 }
    },
    asOf: 1
  }

  it('命中合法 int>0 → 数值', () => {
    expect(resolveLimitForRef(limits, 'deepseek-flash')).toBe(128000)
  })

  it('缺失 / null / 非正 → null（降级）', () => {
    expect(resolveLimitForRef(limits, 'unknownModel')).toBeNull()
    expect(resolveLimitForRef(limits, 'zeroModel')).toBeNull()
    expect(resolveLimitForRef(limits, 'not-present')).toBeNull()
    expect(resolveLimitForRef(undefined, 'deepseek-flash')).toBeNull()
    expect(resolveLimitForRef(limits, undefined)).toBeNull()
  })
})

describe('parseSessionModel —— 会话模型串拆分', () => {
  it('provider:model → {provider, modelId}', () => {
    expect(parseSessionModel('deepseek:deepseek-flash')).toEqual({ provider: 'deepseek', modelId: 'deepseek-flash' })
  })

  it('无分隔 / 空 → 安全返回', () => {
    expect(parseSessionModel('deepseek-flash')).toEqual({ modelId: 'deepseek-flash' })
    expect(parseSessionModel(undefined)).toEqual({})
    expect(parseSessionModel('')).toEqual({})
  })
})


describe('模型归属分母 —— 分母按产生 usage 的消息模型，而非当前选中模型', () => {
  it('消息 model=A、选中 model=B：用 A 的窗口', () => {
    const messages = [
      assistantMsg(
        { prompt_tokens: 50000, completion_tokens: 10 },
        { model: { id: 'deepseek-flash' }, modelId: 'deepseek-flash' }
      )
    ]
    // 反事实红锚：若用选中模型 deepseek-v4-pro（256000）会得 20，而不是 39
    const view = computeContextUsage(messages, LIMITS, { selectedModelRef: 'deepseek-v4-pro' })
    expect(view.modelRef).toBe('deepseek-flash')
    expect(view.limitContext).toBe(128000)
    expect(view.percent).toBe(39)
  })

  it('历史消息只有扁平 modelId 也能归属', () => {
    const messages = [assistantMsg({ prompt_tokens: 50000 }, { model: undefined, modelId: 'deepseek-v4-pro' })]
    const view = computeContextUsage(messages, LIMITS, { selectedModelRef: 'deepseek-flash' })
    expect(view.modelRef).toBe('deepseek-v4-pro')
    expect(view.percent).toBe(20)
  })

  it('消息模型在 limits 缺失且无选中回退 → 降级（只显 tokens，不用错误分母）', () => {
    const messages = [assistantMsg({ prompt_tokens: 50000 }, { model: { id: 'unknown-model' } })]
    const view = computeContextUsage(messages, LIMITS)
    expect(view.modelRef).toBe('unknown-model')
    expect(view.limitContext).toBeNull()
    expect(view.percent).toBeNull()
    expect(view.inputTokens).toBe(50000)
  })

  it('消息模型在 limits 缺失 → 回退选中模型分母（复合→modelId→name→selected 末位兜底）', () => {
    const messages = [assistantMsg({ prompt_tokens: 50000 }, { model: { id: 'unknown-model' } })]
    const view = computeContextUsage(messages, LIMITS, { selectedModelRef: 'deepseek-flash' })
    expect(view.modelRef).toBe('unknown-model')
    expect(view.limitContext).toBe(128000)
    expect(view.percent).toBe(39)
  })
})

describe('压缩纪元 —— 只统计边界之后的 assistant', () => {
  const pre = assistantMsg({ prompt_tokens: 90000 }, { seq: 5 })
  const post = assistantMsg({ prompt_tokens: 30000 }, { seq: 12 })

  it('最后 assistant 在压缩边界之前 → compacted，无百分比（不回退旧大数）', () => {
    const view = computeContextUsage([pre], LIMITS, { epoch: { lastCompactedSeq: 8, hasAppliedCompaction: true } })
    expect(view.hasUsage).toBe(false)
    expect(view.compacted).toBe(true)
    expect(view.percent).toBeNull()
    expect(view.inputTokens).toBeNull()
  })

  it('边界后有带 token assistant → 用它恢复', () => {
    const view = computeContextUsage([pre, post], LIMITS, {
      epoch: { lastCompactedSeq: 8, hasAppliedCompaction: true }
    })
    expect(view.hasUsage).toBe(true)
    expect(view.inputTokens).toBe(30000)
    expect(view.compacted).toBe(false)
  })

  it('seq 缺失时用时间戳兜底', () => {
    const preNoSeq = assistantMsg(
      { prompt_tokens: 90000 },
      { seq: undefined, createdAt: '2026-12-09T10:00:00.000Z' }
    )
    const view = computeContextUsage([preNoSeq], LIMITS, {
      epoch: { lastCompactedAt: Date.parse('2026-12-09T11:00:00.000Z'), hasAppliedCompaction: true }
    })
    expect(view.compacted).toBe(true)
    expect(view.hasUsage).toBe(false)
  })

  it('已压缩但边界不可判定 → epoch_unknown，不以旧值冒充 ready（R1）', () => {
    const view = computeContextUsage([pre], LIMITS, { epoch: { hasAppliedCompaction: true } })
    // 新契约：边界不可判定绝不以 ready 呈现（旧实现显 ready 旧 90000/70% 必 FAIL）。
    expect(view.epochUnknown).toBe(true)
    expect(view.state).toBe('epoch_unknown')
    expect(view.percent).toBeNull()
    expect(view.level).toBe('unknown')
    expect(view.degraded).toBe(true)
    expect(view.compacted).toBe(false)
    // 可保留旧 tokens 供参考，但状态不得为 ready。
    expect(view.inputTokens).toBe(90000)
    // 红先证（反事实断言）：旧实现 ready 必炸。
    expect(view.state).not.toBe('ready')
    let red: unknown
    try {
      expect(view.state).toBe('ready')
    } catch (error) {
      red = error
    }
    expect(red).toBeInstanceOf(Error)
  })
})

// ============================================================================
// 2026-12-11 边界感知重构（清空 / 状态机 / provider 输入 / 复合模型）
// ============================================================================

function clearMsg(over: Partial<ContextUsageMessage> = {}): ContextUsageMessage {
  return { role: 'user', type: 'clear', createdAt: '2026-12-09T11:00:00.000Z', ...over }
}

describe('清空/新上下文边界 —— 只统计最后一条 clear 之后的 assistant', () => {
  it('findLastClearIndex 取最后一条 clear 的数组下标；无则 -1', () => {
    expect(findLastClearIndex([assistantMsg({ prompt_tokens: 1 })])).toBe(-1)
    const msgs = [assistantMsg({ prompt_tokens: 1 }), clearMsg(), { role: 'user' }]
    expect(findLastClearIndex(msgs)).toBe(1)
  })

  it('clear 之后无 assistant → cleared，绝不回退清空前旧值（防反事实：旧实现显示 90000）', () => {
    const msgs = [assistantMsg({ prompt_tokens: 90000 }), clearMsg()]
    const view = computeContextUsage(msgs, LIMITS)
    expect(view.state).toBe('cleared')
    expect(view.cleared).toBe(true)
    expect(view.hasUsage).toBe(false)
    expect(view.inputTokens).toBeNull()
    expect(view.percent).toBeNull()
  })

  it('clear 之后出现新 assistant → 恢复 ready 并取新值', () => {
    const msgs = [
      assistantMsg({ prompt_tokens: 90000 }),
      clearMsg(),
      assistantMsg({ prompt_tokens: 40000 }, { createdAt: '2026-12-09T12:00:00.000Z' })
    ]
    const view = computeContextUsage(msgs, LIMITS)
    expect(view.state).toBe('ready')
    expect(view.inputTokens).toBe(40000)
    expect(view.cleared).toBe(false)
  })

  it('清空 + 压缩同时存在：任一在边界之前即停（不串旧值）', () => {
    const msgs = [
      assistantMsg({ prompt_tokens: 90000 }, { seq: 3 }),
      clearMsg(),
      assistantMsg({ prompt_tokens: 50000 }, { seq: 7 }),
      clearMsg()
    ]
    const view = computeContextUsage(msgs, LIMITS, { epoch: { lastCompactedSeq: 5, hasAppliedCompaction: true } })
    expect(view.hasUsage).toBe(false)
    expect(view.state).toBe('cleared')
  })
})

describe('显式状态机 —— state 字段', () => {
  it('empty（无消息）/' + 'ready' + '（有 usage + 分母）', () => {
    expect(computeContextUsage([], LIMITS).state).toBe('empty')
    expect(computeContextUsage([assistantMsg({ prompt_tokens: 50000 })], LIMITS).state).toBe('ready')
  })

  it('degraded（有 usage 但分母未知）', () => {
    const view = computeContextUsage([assistantMsg({ prompt_tokens: 50000 }, { model: { id: 'nope' } })], LIMITS)
    expect(view.state).toBe('degraded')
    expect(view.percent).toBeNull()
    expect(view.inputTokens).toBe(50000)
  })

  it('compacted（压缩边界后无 assistant）', () => {
    const view = computeContextUsage([assistantMsg({ prompt_tokens: 90000 }, { seq: 5 })], LIMITS, {
      epoch: { lastCompactedSeq: 8, hasAppliedCompaction: true }
    })
    expect(view.state).toBe('compacted')
  })

  it('interrupted（最后 assistant 状态为中断）', () => {
    const view = computeContextUsage(
      [assistantMsg({ prompt_tokens: 50000 }, { status: 'interrupted' })],
      LIMITS
    )
    expect(view.state).toBe('interrupted')
    expect(view.interrupted).toBe(true)
    // 中断仍展示最后用量（不伪造）
    expect(view.inputTokens).toBe(50000)
  })

  it('stateHint 覆盖（hook 派生 no_session/loading/error）', () => {
    expect(computeContextUsage([], LIMITS, { stateHint: 'no_session' }).state).toBe('no_session')
    expect(computeContextUsage([], LIMITS, { stateHint: 'loading' }).state).toBe('loading')
    expect(computeContextUsage([], LIMITS, { stateHint: 'error' }).state).toBe('error')
    expect(
      computeContextUsage([assistantMsg({ prompt_tokens: 50000 })], LIMITS, { stateHint: 'error' }).state
    ).toBe('error')
  })
})

describe('provider-aware 真上传输入 —— prompt_tokens 优先，非 OpenAI 回退求和', () => {
  it('prompt_tokens 存在 → 直接用，绝不叠加 cache（防重复计）', () => {
    const fields = readUsageTokens({
      prompt_tokens: 1000,
      cache_read_input_tokens: 500,
      cache_creation_input_tokens: 200
    })
    expect(fields.input).toBe(1000)
    expect(fields.cacheRead).toBe(500)
    expect(fields.cacheWrite).toBe(200)
  })

  it('prompt_tokens 缺失、input_tokens + cache 分离 → 求和', () => {
    const fields = readUsageTokens({
      input_tokens: 1000,
      cache_read_input_tokens: 300,
      cache_creation_input_tokens: 200
    })
    expect(fields.input).toBe(1500)
  })

  it('inputTokens 驼峰变体同样兼容', () => {
    expect(readUsageTokens({ inputTokens: 800 }).input).toBe(800)
  })

  it('未知（无任何输入字段）→ null（降级不伪造）', () => {
    expect(readUsageTokens({ completion_tokens: 10 }).input).toBeNull()
    expect(readUsageTokens(undefined).input).toBeNull()
  })
})

describe('复合模型分母解析 —— provider:model 优先', () => {
  const compositeLimits: ProviderLimitsMap = {
    models: {
      'p1:m1': { context: 100000 },
      m1: { context: 999999 }, // 裸键错值，用于验证复合键优先
      'p2:m2': { context: 200000 }
    },
    asOf: 1
  }

  it('provider:model 复合键优先于裸 modelId', () => {
    const limit = resolveLimitForMessage(
      { model: { id: 'm1', provider: 'p1' }, modelId: 'm1' },
      compositeLimits,
      'm1'
    )
    expect(limit).toBe(100000)
  })

  it('无 provider → 用 modelId；无 modelId → 用 model.name；再退 selected', () => {
    expect(resolveLimitForMessage({ modelId: 'm1' }, compositeLimits, null)).toBe(999999)
    const byName: ProviderLimitsMap = { models: { 'My Model': { context: 1234 } }, asOf: 1 }
    expect(resolveLimitForMessage({ model: { name: 'My Model' } }, byName, null)).toBe(1234)
    expect(resolveLimitForMessage({}, compositeLimits, 'p2:m2')).toBe(200000)
  })

  it('都解析不到 → null（降级，不用错误分母）', () => {
    expect(resolveLimitForMessage({ model: { id: 'x' } }, compositeLimits, 'y')).toBeNull()
  })
})

// ============================================================================
// 2026-12-11 独立验证残差 R1–R4（红先证 → 绿）
// ============================================================================

describe('R4 —— readUsageTokens 对 0/非正数返回 null（不把 0 当有效 usage）', () => {
  it('prompt_tokens=0 → input=null（旧实现返回 0，靠 input>0 过滤兜底）', () => {
    expect(readUsageTokens({ prompt_tokens: 0, completion_tokens: 5 }).input).toBeNull()
  })

  it('input_tokens=0 且无 cache → null；负数 → null', () => {
    expect(readUsageTokens({ input_tokens: 0 }).input).toBeNull()
    expect(readUsageTokens({ prompt_tokens: -12 }).input).toBeNull()
  })

  it('input_tokens=0 但有 cache 分离字段 → 求和 >0 仍有效（不误杀真实 cache 输入）', () => {
    expect(readUsageTokens({ input_tokens: 0, cache_read_input_tokens: 300 }).input).toBe(300)
  })

  it('findLastAssistantUsage 跳过 token=0 的消息，回退到更早有效 usage', () => {
    const msgs = [
      assistantMsg({ prompt_tokens: 500 }),
      assistantMsg({ prompt_tokens: 0 }, { createdAt: '2026-12-09T10:02:00.000Z' })
    ]
    const found = findLastAssistantUsage(msgs)
    expect((found!.usage as { prompt_tokens: number }).prompt_tokens).toBe(500)
  })
})

describe('R2 —— 历史消息无 provider 时按同 topic provider 推导复合键', () => {
  const limits: ProviderLimitsMap = {
    models: {
      'p1:m1': { context: 100000 },
      m1: { context: 999999 }, // 裸键错值，验证复合键优先
      'p2:m2': { context: 200000 }
    },
    asOf: 1
  }

  it('resolveLimitForMessage 传 providerHint → 复合键优先于裸 modelId', () => {
    const limit = resolveLimitForMessage({ modelId: 'm1' }, limits, null, 'p1')
    expect(limit).toBe(100000)
  })

  it('历史消息仅扁平 modelId，同 topic 其他 assistant 有 provider → 取其复合分母', () => {
    // 关键：usage 消息只有 modelId（历史落库），provider 从同 topic 最近 assistant 推导。
    const msgs = [
      assistantMsg({ prompt_tokens: 1 }, { model: { id: 'm1', provider: 'p1' }, seq: 1 }),
      assistantMsg({ prompt_tokens: 50000 }, { model: undefined, modelId: 'm1', seq: 2 })
    ]
    const view = computeContextUsage(msgs, limits)
    expect(view.modelRef).toBe('m1')
    expect(view.limitContext).toBe(100000) // p1:m1，而非裸 m1=999999
    expect(view.percent).toBe(50)
  })

  it('无法推导 provider 且裸键解析不到 → 降级（不错误分母）', () => {
    const onlyComposite: ProviderLimitsMap = { models: { 'p9:m9': { context: 64000 } }, asOf: 1 }
    const view = computeContextUsage([assistantMsg({ prompt_tokens: 1000 }, { model: undefined, modelId: 'm9' })], onlyComposite)
    expect(view.limitContext).toBeNull()
    expect(view.percent).toBeNull()
    expect(view.inputTokens).toBe(1000)
  })
})

describe('R3 —— clear 与 compression 取较晚边界，标签不误导', () => {
  it('压缩边界晚于 clear、边界后无 usage → compacted（旧实现一律 cleared）', () => {
    const msgs = [
      assistantMsg({ prompt_tokens: 90000 }, { seq: 3 }),
      clearMsg(), // idx1
      { role: 'user', seq: 6, createdAt: '2026-12-09T11:30:00.000Z' } // idx2：clear 之后、压缩(seq8)之前
    ]
    const view = computeContextUsage(msgs, LIMITS, { epoch: { lastCompactedSeq: 8, hasAppliedCompaction: true } })
    expect(view.state).toBe('compacted')
    expect(view.compacted).toBe(true)
    expect(view.hasUsage).toBe(false)
    expect(view.percent).toBeNull()
    let red: unknown
    try {
      expect(view.state).toBe('cleared')
    } catch (error) {
      red = error
    }
    expect(red).toBeInstanceOf(Error) // 反事实：旧实现 cleared
  })

  it('clear 边界晚于压缩 → cleared（取较晚边界优先）', () => {
    const msgs = [assistantMsg({ prompt_tokens: 90000 }, { seq: 3 }), clearMsg()]
    const view = computeContextUsage(msgs, LIMITS, { epoch: { lastCompactedSeq: 5, hasAppliedCompaction: true } })
    expect(view.state).toBe('cleared')
    expect(view.cleared).toBe(true)
  })

  it('两边界之上出现新 assistant → ready 取新值（不被边界类型干扰）', () => {
    const msgs = [
      assistantMsg({ prompt_tokens: 90000 }, { seq: 3 }),
      clearMsg(),
      assistantMsg({ prompt_tokens: 40000 }, { seq: 9 })
    ]
    const view = computeContextUsage(msgs, LIMITS, { epoch: { lastCompactedSeq: 8, hasAppliedCompaction: true } })
    expect(view.state).toBe('ready')
    expect(view.inputTokens).toBe(40000)
  })
})


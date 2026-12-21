/**
 * F-04 G2（2026-11-09）：会话命名纪律校验器 + 有界重试 + 降级登记。
 *
 * 变更档：.trae/documents/20261109_模块0_f04_impl.md
 * 对端 = 命名接受判据（长度 / 单行 / 泛名 / 时间戳 / emoji / 重试与降级语义）。
 * 红先证：RED 反事实断言期望 AssertionError；GREEN 正向断言。
 */
import { describe, expect, it, vi } from 'vitest'

import {
  buildCorrectiveSuffix,
  defaultIsApiUnavailable,
  deriveContentSessionName,
  fallbackSessionName,
  isPlaceholderSessionName,
  normalizeSessionName,
  resolveValidatedSessionName,
  selectNamingContext,
  shouldAttemptAutoRename,
  SESSION_NAME_MAX,
  validateSessionName
} from '../sessionNaming'

describe('sessionNaming · validateSessionName（GREEN 正向）', () => {
  it('合规名通过（含子会话 / 治理同构形态）', () => {
    for (const name of ['修登录超时', 'f29: 校核 load-list', '迁移 rules 到 eureka', '写治理锚点（GN-004）']) {
      const v = validateSessionName(name)
      expect(v.ok, `${name} reason=${v.reason}`).toBe(true)
    }
  })

  it('泛名 / 核默认名 / 裸治理族名被拒', () => {
    for (const name of ['未命名', 'untitled', 'new session', '任务', 'subagent', 'GN-004', 'Geass', 'Homura']) {
      expect(validateSessionName(name).ok, name).toBe(false)
    }
    // 2026-12-10 GN-004 回修：占位形态统一 reason='generic'（仍拒绝；仅 reason 码变化）。
    expect(validateSessionName('New session - 2026-01-01T00:00:00Z').reason).toBe('generic')
    expect(validateSessionName('Child session - 2026-01-01T00:00:00Z').reason).toBe('generic')
  })

  it('长度边界：<4 拒、41–48 拒（产品口径 4–40）、>48 拒', () => {
    expect(validateSessionName('修').reason).toBe('too_short')
    expect(validateSessionName('修登录超').ok).toBe(true) // 4
    expect(validateSessionName('修登录超时治').ok).toBe(true) // 5
    expect(validateSessionName('一'.repeat(40)).ok).toBe(true)
    expect(validateSessionName('一'.repeat(41)).reason).toBe('too_long')
    expect(validateSessionName('一'.repeat(48)).reason).toBe('too_long')
    expect(validateSessionName('一'.repeat(49)).reason).toBe('too_long_hard')
  })

  it('控制符 / 换行被归一化，不产生多行名', () => {
    expect(normalizeSessionName('修\n登录\t超时')).toBe('修 登录 超时')
    const v = validateSessionName('修登录\r\n超时')
    expect(v.name).not.toContain('\n')
    expect(v.ok).toBe(true)
  })

  it('纯标点 / 时间戳 / emoji 过载被拒', () => {
    expect(validateSessionName('：：：：').reason).toBe('punct_only')
    expect(validateSessionName('2026-01-01T00:00:00Z').reason).toBe('timestamp')
    expect(validateSessionName('修登录超时😀😀😀').reason).toBe('emoji_overload')
  })
})

describe('sessionNaming · 降级与辅助', () => {
  it('fallbackSessionName：父任务 ≤12 + 序号，长度合法', () => {
    const name = fallbackSessionName('f29 运行时会话命名打通', 2)
    expect(name).toBe('f29 运行时会话命名打: 子任务 2')
    expect(validateSessionName(name).ok).toBe(true)
  })

  it('defaultIsApiUnavailable：仅通讯层失败判 true；no_response 判 false（可重试）', () => {
    expect(defaultIsApiUnavailable('fetch failed')).toBe(true)
    expect(defaultIsApiUnavailable('Failed to fetch')).toBe(true)
    expect(defaultIsApiUnavailable('TypeError: Failed to fetch')).toBe(true)
    expect(defaultIsApiUnavailable('Load failed')).toBe(true)
    expect(defaultIsApiUnavailable('NetworkError when attempting to fetch resource.')).toBe(true)
    expect(defaultIsApiUnavailable('Network request failed')).toBe(true)
    expect(defaultIsApiUnavailable('AbortError: timeout')).toBe(true)
    expect(defaultIsApiUnavailable('error.no_api_key')).toBe(true)
    expect(defaultIsApiUnavailable('HTTP 503 unavailable')).toBe(true)
    expect(defaultIsApiUnavailable('error.no_response')).toBe(false)
    expect(defaultIsApiUnavailable(undefined)).toBe(false)
  })

  it('RED 反事实（缺陷 B）：旧正则对 "Failed to fetch" 不命中，修复后命中', () => {
    // 旧正则（缺 failed to fetch / failed to fetch 词序）——对浏览器 TypeError 不命中。
    const legacy =
      /no_api_key|network|timeout|timed out|abort|fetch failed|econn|enotfound|eai_again|socket|unavailable|\b(401|403|429|500|502|503|504)\b/i
    expect(legacy.test('Failed to fetch')).toBe(false)
    expect(legacy.test('TypeError: Failed to fetch')).toBe(false)
    // 修复后必须命中（否则会被当空回复重试 3 次才降级）。
    expect(defaultIsApiUnavailable('Failed to fetch')).toBe(true)
    expect(defaultIsApiUnavailable('TypeError: Failed to fetch')).toBe(true)
    // 反写「修复后仍不命中」必须抛 AssertionError（判据非恒真）。
    expect(() => expect(defaultIsApiUnavailable('Failed to fetch')).toBe(false)).toThrow()
  })

  it('buildCorrectiveSuffix 含失败原因与纪律要点', () => {
    const s = buildCorrectiveSuffix('generic')
    expect(s).toContain('generic')
    expect(s).toContain('4–40')
  })
})

describe('sessionNaming · resolveValidatedSessionName（重试 / 降级）', () => {
  it('首次即合法：采用，不败耗', async () => {
    const outcome = await resolveValidatedSessionName({
      call: async () => ({ text: 'f29: 校核 load-list' }),
      fallback: () => 'x'
    })
    expect(outcome).toMatchObject({ ok: true, name: 'f29: 校核 load-list', attempts: 1, degraded: false })
  })

  it('先非法后合法：带纠正提示重试，第 2 次通过', async () => {
    const call = vi
      .fn()
      .mockResolvedValueOnce({ text: '未命名' })
      .mockResolvedValueOnce({ text: 'f29: 校核 load-list' })
    const outcome = await resolveValidatedSessionName({ call, fallback: () => 'x' })
    expect(outcome).toMatchObject({ ok: true, name: 'f29: 校核 load-list', attempts: 2 })
    // 首次 suffix = undefined；重试注入纠正提示
    expect(call.mock.calls[0][0]).toBeUndefined()
    expect(String(call.mock.calls[1][0])).toContain('未通过命名纪律校验')
  })

  it('API 通讯不可用：立即降级并登记（不重试）', async () => {
    const onDegrade = vi.fn()
    const call = vi.fn().mockResolvedValue({ text: null, error: 'fetch failed' })
    const outcome = await resolveValidatedSessionName({
      call,
      fallback: () => '会话: 子任务 1',
      onDegrade
    })
    expect(outcome).toMatchObject({ ok: false, degraded: true, name: '会话: 子任务 1', attempts: 1 })
    expect(onDegrade).toHaveBeenCalledTimes(1)
    expect(call).toHaveBeenCalledTimes(1)
  })

  it('no_response（模型空回复）非通讯问题：重试而非降级', async () => {
    const call = vi
      .fn()
      .mockResolvedValueOnce({ text: null, error: 'error.no_response' })
      .mockResolvedValueOnce({ text: 'f29: 校核 load-list' })
    const outcome = await resolveValidatedSessionName({ call, fallback: () => 'x' })
    expect(outcome).toMatchObject({ ok: true, attempts: 2 })
  })

  it('持续非法到耗尽：降级并登记 validator_exhausted', async () => {
    const onDegrade = vi.fn()
    const call = vi.fn().mockResolvedValue({ text: '未命名' })
    const outcome = await resolveValidatedSessionName({
      call,
      fallback: () => '会话: 子任务 1',
      maxAttempts: 3,
      onDegrade
    })
    expect(outcome).toMatchObject({ ok: false, degraded: true, attempts: 3 })
    expect(String((outcome as { reason: string }).reason)).toContain('validator_exhausted')
    expect(onDegrade).toHaveBeenCalledTimes(1)
    expect(call).toHaveBeenCalledTimes(3)
  })

  it('call 抛错：按通讯不可用降级并登记', async () => {
    const onDegrade = vi.fn()
    const outcome = await resolveValidatedSessionName({
      call: async () => {
        throw new Error('ECONNREFUSED')
      },
      fallback: () => '会话: 子任务 1',
      onDegrade
    })
    expect(outcome).toMatchObject({ ok: false, degraded: true, attempts: 1 })
    expect(onDegrade).toHaveBeenCalledTimes(1)
  })
})

describe('sessionNaming · fallback 幂等（缺陷 A 修复）', () => {
  it('已降级的父头不再叠加第二个「子任务」/ 不产生 `: :`', () => {
    const name = fallbackSessionName('未命名: 子任务 1', 1)
    expect((name.match(/子任务/g) ?? []).length).toBe(1)
    expect(name).not.toContain(': :')
    expect(name).not.toContain('：：')
    expect(name).toBe('未命名: 子任务 1')
  })

  it('双冒号历史坏名（eureka: 子任务 : 子任务 1）剥离为单层', () => {
    const name = fallbackSessionName('eureka: 子任务 : 子任务 1', 1)
    expect(name).toBe('eureka: 子任务 1')
    expect(name).not.toContain(': :')
    expect((name.match(/子任务/g) ?? []).length).toBe(1)
  })

  it('对同一输入重复调用结果稳定（幂等）', () => {
    const once = fallbackSessionName('未命名', 1)
    const twice = fallbackSessionName(once, 1)
    const thrice = fallbackSessionName(twice, 1)
    expect(once).toBe(twice)
    expect(twice).toBe(thrice)
  })

  it('合法父头行为不变（既有断言保真）', () => {
    expect(fallbackSessionName('f29 运行时会话命名打通', 2)).toBe('f29 运行时会话命名打: 子任务 2')
  })

  it('RED 反事实：旧累积形态（两个「子任务」）必须被断言拒绝', () => {
    const name = fallbackSessionName('未命名: 子任务 1', 1)
    expect(() => expect(name).toContain('子任务 1: 子任务')).toThrow()
  })
})

describe('sessionNaming · 手动路径走校验器（缺陷 B 修复 · 组合断言）', () => {
  // 手动「生成话题名」写入门（Topics.tsx 同构）：仅当 validateSessionName(name).ok 才写入。
  const writeGate = (name: string | undefined) => !!name && validateSessionName(name).ok

  it('模型返回带引号的合法名：归一化后写入（不原样保存引号）', async () => {
    const outcome = await resolveValidatedSessionName({
      call: async () => ({ text: '"修登录超时"' }),
      fallback: () => '新话题'
    })
    expect(outcome.ok).toBe(true)
    expect(outcome.name).toBe('修登录超时')
    expect(writeGate(outcome.name)).toBe(true)
    // 原样（带引号）不得被写入
    expect(() => expect(outcome.name).toBe('"修登录超时"')).toThrow()
  })

  it('模型持续返回泛名：降级到 fallback，非法 fallback 不写入', async () => {
    const onDegrade = vi.fn()
    const outcome = await resolveValidatedSessionName({
      call: async () => ({ text: '未命名' }),
      fallback: () => '新话题', // 3 字 < SESSION_NAME_MIN=4，非法
      maxAttempts: 2,
      onDegrade
    })
    expect(outcome.degraded).toBe(true)
    expect(onDegrade).toHaveBeenCalledTimes(1)
    expect(writeGate(outcome.name)).toBe(false)
  })
})

describe('sessionNaming · 内容兜底（缺陷 C1 修复 · 降级不得含 agentId）', () => {
  const AGENT_ID = 'agent_1796241309563_z77o6uhzj'
  const messages = [
    { id: 'm1', role: 'user' },
    { id: 'm2', role: 'assistant' }
  ]
  const blocks = [
    { messageId: 'm1', type: 'main_text', content: '帮我修复 Eureka 生成话题名这条链路' },
    { messageId: 'm2', type: 'main_text', content: '好的，我先看代码' }
  ]

  it('取首条 user 消息正文作为兜底名（内容相关）', () => {
    const name = deriveContentSessionName(messages, blocks)
    expect(name).toContain('修复 Eureka 生成话题名')
    expect(validateSessionName(name).ok).toBe(true)
  })

  it('RED 反事实：兜底名不得含 agent 编号（旧行为含 agent_179624）', () => {
    const name = deriveContentSessionName(messages, blocks)
    // 旧路径（agentId 当父头）会含 agent 标识——反事实证其不得出现在新兜底名中。
    expect(fallbackSessionName(AGENT_ID, 1)).toContain('agent_179624')
    expect(name).not.toContain(AGENT_ID)
    expect(name).not.toContain('agent_179624')
    expect(name).not.toContain('子任务')
    // 反写「兜底名含 agent 编号」必须抛 AssertionError（判据非恒真）。
    expect(() => expect(name).toContain('agent_179624')).toThrow()
  })

  it('无正文 / 空消息 → 返回空串（调用方据此不写、保持原名）', () => {
    expect(deriveContentSessionName([], blocks)).toBe('')
    expect(deriveContentSessionName(messages, [])).toBe('')
    expect(deriveContentSessionName(messages, [{ messageId: 'm1', type: 'thinking', content: '内部思考' }])).toBe('')
  })

  it('首条 user 无正文时回退到有正文的消息', () => {
    const msgs = [
      { id: 'u', role: 'user' },
      { id: 'a', role: 'assistant' }
    ]
    const blks = [{ messageId: 'a', type: 'main_text', content: '这是助手提供的有效内容名' }]
    expect(deriveContentSessionName(msgs, blks)).toContain('助手提供的有效内容名')
  })

  it('超长正文按 4–40 限长且结果合法', () => {
    const msg = [{ id: 'm1', role: 'user' }]
    const blk = [{ messageId: 'm1', type: 'main_text', content: '实'.repeat(120) }]
    const name = deriveContentSessionName(msg, blk)
    expect([...name].length).toBeLessThanOrEqual(SESSION_NAME_MAX)
    expect(validateSessionName(name).ok).toBe(true)
  })
})

describe('sessionNaming · RED 反事实（判据非恒真）', () => {
  it('反写「坏命名应通过」必须抛 AssertionError', () => {
    expect(() => expect(validateSessionName('未命名').ok).toBe(true)).toThrow()
  })

  it('反写「API 不可用应重试 3 次」必须抛 AssertionError', async () => {
    const call = vi.fn().mockResolvedValue({ text: null, error: 'fetch failed' })
    const outcome = await resolveValidatedSessionName({ call, fallback: () => 'x' })
    expect(() => expect(call).toHaveBeenCalledTimes(3)).toThrow()
    expect(outcome.attempts).toBe(1)
  })
})

// 2026-12-10：命名稳定 + 首轮问答命名（变更档 20261210_模块0_会话命名稳定与首轮命名.md）
describe('sessionNaming · 占位名判定 isPlaceholderSessionName（已命名即冻结）', () => {
  it('占位名 → true（空 / 泛名 / 核默认 / fork / 纯时间戳）', () => {
    for (const name of [
      '',
      '   ',
      '未命名',
      'eureka',
      '默认话题',
      'New session - 2026-01-01T00:00:00Z',
      'Child session - 2026-01-01T00:00:00Z',
      'fork #1',
      'fork #1 (fork #2)',
      '2026-01-01T00:00:00Z'
    ]) {
      expect(isPlaceholderSessionName(name), JSON.stringify(name)).toBe(true)
    }
  })

  it('正常名 / 历史坏名 → false（已命名即永久冻结，不再自动改）', () => {
    for (const name of ['修复登录超时', '主流智能体与用户心智', '未命名: 子任务 1']) {
      expect(isPlaceholderSessionName(name), name).toBe(false)
    }
  })

  it('options.defaultNames 传入的默认名视为占位（整串、trim、大小写不敏感）', () => {
    expect(isPlaceholderSessionName('Eureka Assistant', { defaultNames: ['Eureka Assistant'] })).toBe(true)
    expect(isPlaceholderSessionName(' Eureka Assistant ', { defaultNames: new Set(['Eureka Assistant']) })).toBe(true)
    expect(isPlaceholderSessionName('Eureka Assistant', { defaultNames: new Set(['eureka']) })).toBe(false)
  })

  it('RED 反事实：占位名判定非恒真', () => {
    expect(() => expect(isPlaceholderSessionName('修复登录超时')).toBe(true)).toThrow()
  })
})

describe('sessionNaming · selectNamingContext（首轮问答上下文）', () => {
  const six = [
    { id: 'u1', role: 'user' },
    { id: 'a1', role: 'assistant' },
    { id: 'u2', role: 'user' },
    { id: 'a2', role: 'assistant' },
    { id: 'u3', role: 'user' },
    { id: 'a3', role: 'assistant' }
  ]

  it('6 条消息 → 恰为 [首条 user, 其后首条 assistant]', () => {
    expect(selectNamingContext(six).map((m) => m.id)).toEqual(['u1', 'a1'])
  })

  it('仅 user1 → [user1]；user 后无 assistant → 只返回 user', () => {
    expect(selectNamingContext([{ id: 'u1', role: 'user' }]).map((m) => m.id)).toEqual(['u1'])
    expect(
      selectNamingContext([
        { id: 'u1', role: 'user' },
        { id: 'u2', role: 'user' }
      ]).map((m) => m.id)
    ).toEqual(['u1'])
  })

  it('无 user → 前 2 条；空 / null → []', () => {
    expect(
      selectNamingContext([
        { id: 'x', role: 'assistant' },
        { id: 'y', role: 'assistant' },
        { id: 'z', role: 'assistant' }
      ]).map((m) => m.id)
    ).toEqual(['x', 'y'])
    expect(selectNamingContext([])).toEqual([])
    expect(selectNamingContext(null)).toEqual([])
    expect(selectNamingContext(undefined)).toEqual([])
  })

  it('不修改入参', () => {
    const input = [
      { id: 'u1', role: 'user' },
      { id: 'a1', role: 'assistant' }
    ]
    const snapshot = JSON.stringify(input)
    selectNamingContext(input)
    expect(JSON.stringify(input)).toBe(snapshot)
  })
})

describe('sessionNaming · 占位名不得通过校验（GENERIC_NAMES 扩展）', () => {
  it('eureka / 默认话题 → ok=false', () => {
    expect(validateSessionName('eureka').ok).toBe(false)
    expect(validateSessionName('默认话题').ok).toBe(false)
    // 反事实：判据非恒真
    expect(() => expect(validateSessionName('eureka').ok).toBe(true)).toThrow()
  })
})

// 2026-12-10 GN-004 回修：校验器与占位集合对称（防「校验通过但判占位→再次改名」环）
describe('sessionNaming · 校验器与占位集合对称（防改名环 · GN-004 回修）', () => {
  it('validateSessionName 拒绝所有占位形态（fork / child session / 会话）', () => {
    for (const name of [
      'child session',
      'Child session - 2026-01-01T00:00:00Z',
      'fork #1',
      'fork #1 (fork #2)',
      '会话'
    ]) {
      expect(validateSessionName(name).ok, name).toBe(false)
    }
    // fork 形态此前是唯一「isPlaceholder=true 但 validate.ok=true」的缺口；本回修统一 reason=generic。
    expect(validateSessionName('fork #1').reason).toBe('generic')
  })

  it('对称性：isPlaceholderSessionName=true 的形态，validateSessionName 必 ok=false', () => {
    for (const name of [
      '未命名',
      'eureka',
      '默认话题',
      'New session - 2026-01-01T00:00:00Z',
      'Child session - 2026-01-01T00:00:00Z',
      'fork #1',
      'fork #1 (fork #2)',
      '2026-01-01T00:00:00Z'
    ]) {
      if (isPlaceholderSessionName(name)) {
        expect(validateSessionName(name).ok, name).toBe(false)
      }
    }
  })
})

// 2026-12-10 GN-004 回修：wiring（messageThunk 自动命名尝试门）提取为纯函数以便锁定
describe('sessionNaming · shouldAttemptAutoRename（自动命名尝试门 · GN-004 回修）', () => {
  it('named + force=false → false；named + force=true → true', () => {
    expect(shouldAttemptAutoRename('修复登录超时', { force: false })).toBe(false)
    expect(shouldAttemptAutoRename('修复登录超时', { force: true })).toBe(true)
  })

  it('占位 + force=false → true', () => {
    expect(shouldAttemptAutoRename('未命名', { force: false })).toBe(true)
    expect(shouldAttemptAutoRename('eureka', { force: false })).toBe(true)
  })

  it('自定义 defaultNames 命中 → true；未命中 → false', () => {
    expect(shouldAttemptAutoRename('Eureka Assistant', { defaultNames: ['Eureka Assistant'] })).toBe(true)
    expect(shouldAttemptAutoRename('Eureka Assistant', { defaultNames: ['eureka'] })).toBe(false)
  })

  it('RED 反事实：门非恒真', () => {
    expect(() => expect(shouldAttemptAutoRename('修复登录超时', { force: false })).toBe(true)).toThrow()
  })
})
describe('sessionNaming · 关闭 AI 命名分支写入门（validateSessionName 回归锁）', () => {
  it('非法首条名不写、合法名归一化后写', () => {
    expect(validateSessionName('你好').ok).toBe(false) // 2 字 < 4
    expect(validateSessionName('：：：').ok).toBe(false) // 纯标点 / 短
    const v = validateSessionName('"修复登录超时"')
    expect(v.ok).toBe(true)
    expect(v.name).toBe('修复登录超时')
  })
})

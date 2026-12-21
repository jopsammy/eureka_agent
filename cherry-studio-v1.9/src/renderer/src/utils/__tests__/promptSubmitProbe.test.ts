/**
 * E31（T9-O / OB-30 残留①）：promptSubmitProbe 状态机单测（cherry 渲染层 renderer project·jsdom）。
 *
 * 钉住三值语义 + 两条防假闭合不变量：
 * - 负例A（未提交）：无意图 → snapshot()=null——观测面不得报「已提交」（防假就绪）；
 * - 负例B（强制失败）：失败终态 accepted=false + error 类别词——不得报成功（防 fail-open）；
 * - 防污染：accepted 之后的流错误不得回写提交结果（OB-30 归因要求「提交成功但流静默」
 *   与「提交被拒」可分——若流错误覆盖 accepted，两情形将不可分）。
 *
 * 红先证：改前 utils/promptSubmitProbe.ts 不存在 → import 失败整文件红（归因 = 实现缺口）；
 * sanity 用例不依赖新模块（runner 正常性自证）。
 */
import { describe, expect, it } from 'vitest'

import { promptSubmitProbe } from '../promptSubmitProbe'

describe('sanity（不依赖新模块行为）', () => {
  it('Date.now 单调可用（测试基建自证）', () => {
    const a = Date.now()
    expect(typeof a).toBe('number')
  })
})

describe('E31：promptSubmitProbe 状态机（三值语义）', () => {
  it('红：负例A 初始无提交 → snapshot()=null（未提交不得呈现为已提交）', () => {
    promptSubmitProbe.resetForTest()
    expect(promptSubmitProbe.snapshot()).toBeNull()
  })

  it('红：意图 → 在途态（intent=true, accepted=null——诚实中间态）', () => {
    promptSubmitProbe.resetForTest()
    promptSubmitProbe.noteIntent(1_000)
    const s = promptSubmitProbe.snapshot()
    expect(s).not.toBeNull()
    expect(s?.intent).toBe(true)
    expect(s?.accepted).toBeNull()
    expect(s?.error).toBeNull()
    expect(s?.atMs).toBe(1_000)
    expect(s?.submitCount).toBe(1)
    expect(s?.failCount).toBe(0)
  })

  it('红：提交成功终态（accepted=true, error=null, failCount 不增）', () => {
    promptSubmitProbe.resetForTest()
    promptSubmitProbe.noteIntent(2_000)
    promptSubmitProbe.noteAccepted(2_050)
    const s = promptSubmitProbe.snapshot()
    expect(s?.intent).toBe(true)
    expect(s?.accepted).toBe(true)
    expect(s?.error).toBeNull()
    expect(s?.failCount).toBe(0)
  })

  it('红：负例B 强制失败终态（accepted=false + 类别词；不得报成功）', () => {
    promptSubmitProbe.resetForTest()
    promptSubmitProbe.noteIntent(3_000)
    promptSubmitProbe.noteFailed('api_disabled', 3_020)
    const s = promptSubmitProbe.snapshot()
    expect(s?.accepted).toBe(false)
    expect(s?.error).toBe('api_disabled')
    expect(s?.failCount).toBe(1)
  })

  it('红：http_<status> 类别词透传（内核拒绝保留 status 归因价值，无响应体内容）', () => {
    promptSubmitProbe.resetForTest()
    promptSubmitProbe.noteIntent(4_000)
    promptSubmitProbe.noteFailed('http_500', 4_010)
    expect(promptSubmitProbe.snapshot()?.error).toBe('http_500')
  })

  it('红：防污染——accepted 之后的流错误不覆盖提交结果（「提交成功但流静默」与「提交被拒」可分）', () => {
    promptSubmitProbe.resetForTest()
    promptSubmitProbe.noteIntent(5_000)
    promptSubmitProbe.noteAccepted(5_050)
    promptSubmitProbe.noteFailed('stream_error', 9_000) // 流中段错误（accepted 之后）
    const s = promptSubmitProbe.snapshot()
    expect(s?.accepted).toBe(true) // 提交结果不被流错误污染
    expect(s?.error).toBeNull()
    expect(s?.failCount).toBe(0) // 不计入提交失败
  })

  it('红：失败后新意图重置在途（最近一次语义）且计数累加', () => {
    promptSubmitProbe.resetForTest()
    promptSubmitProbe.noteIntent(6_000)
    promptSubmitProbe.noteFailed('http_500', 6_010)
    promptSubmitProbe.noteIntent(7_000) // 第二次提交
    const s = promptSubmitProbe.snapshot()
    expect(s?.accepted).toBeNull() // 新一次在途
    expect(s?.error).toBeNull()
    expect(s?.submitCount).toBe(2)
    expect(s?.failCount).toBe(1)
  })

  it('红：无意图先行的 accepted（重发等非输入栏入口）→ intent=false 诚实呈现', () => {
    promptSubmitProbe.resetForTest()
    promptSubmitProbe.noteAccepted(8_000)
    const s = promptSubmitProbe.snapshot()
    expect(s?.intent).toBe(false)
    expect(s?.accepted).toBe(true)
    expect(s?.submitCount).toBe(1) // 重发也是一次提交尝试（计数不丢）
  })
})

/**
 * E31（T9-O / OB-30 残留①）：渲染层接线静态断言 + 契约承认面——防「字段定义但未接线」假闭合。
 *
 * 三重钉住：
 * 1. **接线面**：promptSubmit 真值必须在 cherry 渲染层三处落点（blackboxHost 注入 /
 *    AgentSessionInputbar 意图点 / messageThunk 结果点）+ probe 单例文件在场且零周期定时器；
 * 2. **契约承认面**：snapshot.schema.json 1.6.0 承认 rendererProbe.promptSubmit
 *    （additionalProperties:false 下，未定义键 = 消费方拒收——改前 1.5.0 不承认 = 消费侧先红）；
 * 3. **required 零变更基线**：顶层与 rendererProbe 节的 required 数组与 1.5.0 基线逐字一致
 *    （旧消费者降级不破——MINOR add-only 的机械化钉死）。
 *
 * 红先证：改前 blackboxHost/Inputbar/messageThunk 无 promptSubmitProbe 标识、probe 文件不存在、
 * schema 无 promptSubmit 定义且 const=1.5.0 → 断言红。sanity 用例（HOST_FILE 存在）改前绿。
 */
import { describe, expect, it } from 'vitest'
import * as fs from 'node:fs'
import * as path from 'node:path'

const UI_ROOT = path.resolve(__dirname, '..')
const REPO_ROOT = path.resolve(UI_ROOT, '..', '..', '..', '..')
const CHERRY = path.join(REPO_ROOT, 'cherry-studio-v1.9', 'src', 'renderer', 'src')
const HOST_FILE = path.join(CHERRY, 'pages', 'agents', 'blackboxHost.ts')
const INPUTBAR_FILE = path.join(CHERRY, 'pages', 'agents', 'components', 'AgentSessionInputbar.tsx')
const THUNK_FILE = path.join(CHERRY, 'store', 'thunk', 'messageThunk.ts')
const PROBE_FILE = path.join(CHERRY, 'utils', 'promptSubmitProbe.ts')
const SCHEMA_FILE = path.join(REPO_ROOT, 'public', 'schema', 'blackbox', 'snapshot.schema.json')

/** 1.5.0 基线（required 零变更判据的对照值——MINOR add-only 不得触碰）。 */
const TOP_REQUIRED_150 = ['meta', 'processBus', 'chainLine', 'sessionRing', 'moduleMatrix', 'governance', 'eventTail', 'selfState']
const RENDERERPROBE_REQUIRED_150 = ['asOfMs']

describe('E31：渲染层接线静态断言（prompt 提交意图/结果三值）', () => {
  it('sanity：blackboxHost.ts / AgentSessionInputbar.tsx / messageThunk.ts 在场（改前绿——测试基建自证）', () => {
    expect(fs.existsSync(HOST_FILE)).toBe(true)
    expect(fs.existsSync(INPUTBAR_FILE)).toBe(true)
    expect(fs.existsSync(THUNK_FILE)).toBe(true)
  })

  it('红：promptSubmitProbe 单例文件在场（cherry 渲染层 utils/，纯 TS 零周期定时器）', () => {
    expect(fs.existsSync(PROBE_FILE)).toBe(true)
    const src = fs.readFileSync(PROBE_FILE, 'utf8')
    expect(src).not.toMatch(/setInterval|requestAnimationFrame/) // 链面零周期定时器纪律
    expect(src).toMatch(/noteIntent/)
    expect(src).toMatch(/noteAccepted/)
    expect(src).toMatch(/noteFailed/)
    expect(src).toMatch(/snapshot/)
  })

  it('红：blackboxHost.ts 经 readPromptSubmit 注入（反向 allowlist 唯一渲染层文件）', () => {
    const src = fs.readFileSync(HOST_FILE, 'utf8')
    expect(src).toMatch(/readPromptSubmit/)
    expect(src).toMatch(/promptSubmitProbe/)
  })

  it('红：AgentSessionInputbar.tsx 挂意图点 + 构造失败点（sendDisabled 短路不形成意图）', () => {
    const src = fs.readFileSync(INPUTBAR_FILE, 'utf8')
    expect(src).toMatch(/promptSubmitProbe\.noteIntent/) // 意图点（进入真实发送管线）
    expect(src).toMatch(/noteFailed\('build_error'/) // 同步构造失败类别
  })

  it('红：messageThunk.ts 挂提交结果点（accepted + 四失败类别 + 兜底）', () => {
    const src = fs.readFileSync(THUNK_FILE, 'utf8')
    expect(src).toMatch(/promptSubmitProbe\.noteAccepted/) // POST 2xx+body = accepted
    expect(src).toMatch(/noteFailed\('api_disabled'/) // agent server 禁用
    expect(src).toMatch(/noteFailed\(`http_\$\{response\.status\}`/) // 内核拒绝（保留 status 数字）
    expect(src).toMatch(/noteFailed\('no_body'/) // 2xx 无 body
    // 兜底（fetchAndProcessAgentResponseImpl catch：network/aborted/stream_error 归类）
    expect(src).toMatch(/noteFailed\(classifyStreamError/)
  })
})

describe('E31：契约承认面 + required 零变更基线（消费侧降级证明）', () => {
  const schema = JSON.parse(fs.readFileSync(SCHEMA_FILE, 'utf8')) as {
    properties: { meta: { properties: { schemaVersion: { const: string } } }; rendererProbe: { required?: string[]; properties: Record<string, unknown> } }
    required?: string[]
  }

  it('契约承认：当前版本（1.7.0，E50 版本演进连带）承认 rendererProbe.promptSubmit（1.6.0 引入；改前 1.5.0 无定义 → additionalProperties:false 下消费方拒收）', () => {
    expect(schema.properties.rendererProbe.properties.promptSubmit).toBeDefined()
    expect(schema.properties.meta.properties.schemaVersion.const).toBe('1.10.0')
  })

  it('required 零变更：顶层与 rendererProbe 的 required 与 1.5.0 基线逐字一致（旧消费者降级不破）', () => {
    expect(schema.required ?? []).toEqual(TOP_REQUIRED_150)
    expect(schema.properties.rendererProbe.required ?? []).toEqual(RENDERERPROBE_REQUIRED_150)
  })

  it('promptSubmit 节形态：required 五键 + error maxLength 兜底（#9 隐私防泄漏）', () => {
    const ps = schema.properties.rendererProbe.properties.promptSubmit as {
      required?: string[]
      properties: { error?: { maxLength?: number }; accepted?: { type?: unknown } }
    }
    expect(ps.required ?? []).toEqual(['intent', 'accepted', 'atMs', 'submitCount', 'failCount'])
    expect(ps.properties.error?.maxLength).toBe(32)
    expect(ps.properties.accepted?.type).toContain('null') // 在途中间态可表达
  })
})

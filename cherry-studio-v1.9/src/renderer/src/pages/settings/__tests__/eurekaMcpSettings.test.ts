/**
 * MCP 服务器设置页纯逻辑测试（2026-12-10，MCP 客户端前端管理面 F3/F5）。
 *
 * 纯逻辑（不挂载 React 树）→ jsdom `renderer` project（AGENTS §4.8 例外）。
 * 覆盖 parseJsonObject / validateServer / buildServerFromForm / toConfigServers 正常与非法用例。
 */
import { describe, expect, it } from 'vitest'

import {
  MCP_DEFAULT_TIMEOUT_MS,
  MCP_DIAGNOSTICS_LOG_TAIL,
  MCP_POLL_INTERVAL_MS,
  MCP_POLL_MAX_ATTEMPTS,
  artifactLabel,
  buildServerFromForm,
  capabilityEnabled,
  defaultMcpServerForm,
  formatAllowedAgents,
  formatDiagnostics,
  formatNormalizedResult,
  formatPrompt,
  formatPromptsResult,
  formatResource,
  formatResourcesResult,
  formFromServerEntry,
  hasAttachments,
  hasConnectingServers,
  isImageAttachment,
  nextPollDelayMs,
  normalizeAttachments,
  parseAllowedAgents,
  parseJsonObject,
  shouldContinuePolling,
  splitCommandLines,
  toConfigServers,
  validateAllowedAgents,
  validatePromptArgs,
  validateServer,
  type McpPromptView,
  type McpServerEntryView,
  type McpServerForm,
  type McpServerStateView
} from '../EurekaConfigSettings'

const localForm = (patch: Partial<McpServerForm> = {}): McpServerForm => ({
  ...defaultMcpServerForm(),
  id: 'filesystem',
  type: 'local',
  commandText: 'npx\n-y\n@modelcontextprotocol/server-filesystem\nD:/work',
  ...patch
})

const remoteForm = (patch: Partial<McpServerForm> = {}): McpServerForm => ({
  ...defaultMcpServerForm(),
  id: 'remote1',
  type: 'remote',
  url: 'https://example.com/mcp',
  ...patch
})

describe('parseJsonObject — 正常与非法', () => {
  it('空串视为空对象', () => {
    expect(parseJsonObject('')).toEqual({ ok: true, value: {} })
    expect(parseJsonObject('   ')).toEqual({ ok: true, value: {} })
  })

  it('合法字符串值对象', () => {
    expect(parseJsonObject('{"A":"b","C":"d"}')).toEqual({ ok: true, value: { A: 'b', C: 'd' } })
  })

  it('非 JSON → mcp_json_invalid', () => {
    const r = parseJsonObject('not-json')
    expect(r.ok).toBe(false)
    if (!r.ok) expect(r.error).toBe('mcp_json_invalid')
  })

  it('数组 / 标量 → mcp_json_not_object', () => {
    expect(parseJsonObject('[]')).toEqual({ ok: false, error: 'mcp_json_not_object' })
    expect(parseJsonObject('42')).toEqual({ ok: false, error: 'mcp_json_not_object' })
    expect(parseJsonObject('null')).toEqual({ ok: false, error: 'mcp_json_not_object' })
  })

  it('非字符串值 → mcp_json_value_not_string', () => {
    expect(parseJsonObject('{"A":1}')).toEqual({ ok: false, error: 'mcp_json_value_not_string' })
  })
})

describe('splitCommandLines', () => {
  it('按行去空行/去空白', () => {
    expect(splitCommandLines('npx\n  -y  \n\n server ')).toEqual(['npx', '-y', 'server'])
  })
})

describe('validateServer — local', () => {
  it('合法 local 表单 → null', () => {
    expect(validateServer(localForm())).toBeNull()
  })

  it('id 非法（空 / 首字符非字母数字）→ mcp_invalid_id', () => {
    expect(validateServer(localForm({ id: '' }))).toBe('mcp_invalid_id')
    expect(validateServer(localForm({ id: '-bad' }))).toBe('mcp_invalid_id')
  })

  it('command 为空 → mcp_command_required', () => {
    expect(validateServer(localForm({ commandText: '   \n  ' }))).toBe('mcp_command_required')
  })

  it('environment 非法 JSON → mcp_environment_invalid', () => {
    expect(validateServer(localForm({ environmentText: '{bad' }))).toBe('mcp_environment_invalid')
  })

  it('负 timeout → mcp_invalid_timeout', () => {
    expect(validateServer(localForm({ timeout: -1 }))).toBe('mcp_invalid_timeout')
  })
})

describe('validateServer — remote', () => {
  it('合法 https url → null', () => {
    expect(validateServer(remoteForm())).toBeNull()
  })

  it('非 http(s) url → mcp_url_invalid', () => {
    expect(validateServer(remoteForm({ url: 'ftp://x/mcp' }))).toBe('mcp_url_invalid')
    expect(validateServer(remoteForm({ url: 'not a url' }))).toBe('mcp_url_invalid')
    expect(validateServer(remoteForm({ url: '' }))).toBe('mcp_url_invalid')
  })

  it('headers 非法 JSON → mcp_headers_invalid', () => {
    expect(validateServer(remoteForm({ headersText: '[1]' }))).toBe('mcp_headers_invalid')
  })
})

describe('buildServerFromForm', () => {
  it('local：command 按行拆数组，environment 仅在非空时携带', () => {
    const cfg = buildServerFromForm(localForm({ environmentText: '{"KEY":"V"}', enabled: true, timeout: 5000 }))
    expect(cfg).toEqual({
      type: 'local',
      enabled: true,
      timeout: 5000,
      command: ['npx', '-y', '@modelcontextprotocol/server-filesystem', 'D:/work'],
      environment: { KEY: 'V' }
    })
  })

  it('local：空 environment 不写入字段', () => {
    const cfg = buildServerFromForm(localForm())
    expect(cfg.environment).toBeUndefined()
    expect('environment' in cfg).toBe(false)
  })

  it('remote：url + headers，仅在非空时携带 headers', () => {
    const cfg = buildServerFromForm(remoteForm({ headersText: '{"Authorization":"Bearer t"}', timeout: 1000 }))
    expect(cfg).toEqual({
      type: 'remote',
      enabled: false,
      timeout: 1000,
      url: 'https://example.com/mcp',
      headers: { Authorization: 'Bearer t' }
    })
  })

  it('round-trip：build → formFromServerEntry 归一化回相同输入', () => {
    const form = localForm({ enabled: true, timeout: 9000, environmentText: '{"A":"b"}' })
    const entry: McpServerEntryView = {
      id: form.id,
      type: form.type,
      enabled: form.enabled,
      config: buildServerFromForm(form),
      status: { state: 'disabled', tools: [] }
    }
    const back = formFromServerEntry(entry)
    expect(back.id).toBe(form.id)
    expect(back.type).toBe('local')
    expect(back.enabled).toBe(true)
    expect(back.timeout).toBe(9000)
    expect(back.commandText).toBe(form.commandText)
    expect(parseJsonObject(back.environmentText)).toEqual({ ok: true, value: { A: 'b' } })
  })
})

describe('toConfigServers', () => {
  it('按 id 组装 servers 记录；默认 timeout 常量 = 120000', () => {
    expect(MCP_DEFAULT_TIMEOUT_MS).toBe(120000)
    const record = toConfigServers([
      { id: 'a', config: { type: 'local', command: ['x'], enabled: true } },
      { id: 'b', config: { type: 'remote', url: 'https://h/mcp', enabled: false } }
    ])
    expect(Object.keys(record)).toEqual(['a', 'b'])
    expect(record.a.command).toEqual(['x'])
    expect(record.b.url).toBe('https://h/mcp')
  })
})

// 有界状态收敛（bounded poll）：纯逻辑判定，不挂载 React 树。
describe('hasConnectingServers — connecting 检测', () => {
  it('null/undefined/空数组 → false', () => {
    expect(hasConnectingServers(null)).toBe(false)
    expect(hasConnectingServers(undefined)).toBe(false)
    expect(hasConnectingServers([])).toBe(false)
  })

  it('无 connecting → false；含任一 connecting → true', () => {
    expect(hasConnectingServers([{ status: { state: 'connected' } }, { status: { state: 'disabled' } }])).toBe(false)
    expect(hasConnectingServers([{ status: { state: 'connected' } }, { status: { state: 'connecting' } }])).toBe(true)
    expect(hasConnectingServers([{ status: { state: 'connecting' } }])).toBe(true)
  })

  it('缺 status 的条目按未连接中处理', () => {
    expect(hasConnectingServers([{}, { status: null }])).toBe(false)
  })
})

describe('nextPollDelayMs / 常量 — 间隔与上限', () => {
  it('固定 750ms；20 次 ≈ 15s', () => {
    expect(nextPollDelayMs(0)).toBe(MCP_POLL_INTERVAL_MS)
    expect(nextPollDelayMs(5)).toBe(MCP_POLL_INTERVAL_MS)
    expect(nextPollDelayMs(19)).toBe(MCP_POLL_INTERVAL_MS)
    expect(MCP_POLL_INTERVAL_MS).toBe(750)
    expect(MCP_POLL_INTERVAL_MS * MCP_POLL_MAX_ATTEMPTS).toBe(15000)
  })
})

describe('shouldContinuePolling — 终止条件', () => {
  const connecting = (): Array<{ status: { state: McpServerStateView } }> => [
    { status: { state: 'connecting' } }
  ]

  it('无 connecting → 立即停止', () => {
    expect(shouldContinuePolling([{ status: { state: 'connected' } }], 0)).toBe(false)
    expect(shouldContinuePolling(null, 0)).toBe(false)
  })

  it('connecting 且未达上限 → 继续', () => {
    expect(shouldContinuePolling(connecting(), 0)).toBe(true)
    expect(shouldContinuePolling(connecting(), MCP_POLL_MAX_ATTEMPTS - 1)).toBe(true)
  })

  it('达到上限 → 即使仍 connecting 也停止（有界，不无限）', () => {
    expect(shouldContinuePolling(connecting(), MCP_POLL_MAX_ATTEMPTS)).toBe(false)
    expect(shouldContinuePolling(connecting(), MCP_POLL_MAX_ATTEMPTS + 5)).toBe(false)
  })
})

describe('轮询循环终止模拟（无无限循环）', () => {
  it('connecting → connected 在第 3 次后终止', () => {
    const seq: McpServerStateView[] = ['connecting', 'connecting', 'connecting', 'connected']
    let attempt = 0
    while (
      shouldContinuePolling(
        [{ status: { state: seq[Math.min(attempt, seq.length - 1)] } }],
        attempt
      )
    ) {
      attempt += 1
      if (attempt > MCP_POLL_MAX_ATTEMPTS + 5) throw new Error('unbounded poll')
    }
    expect(attempt).toBe(3)
  })

  it('始终 connecting → 在 MAX 次后强制停止（有界）', () => {
    let attempt = 0
    while (shouldContinuePolling([{ status: { state: 'connecting' } }], attempt)) {
      attempt += 1
      if (attempt > MCP_POLL_MAX_ATTEMPTS + 5) throw new Error('unbounded poll')
    }
    expect(attempt).toBe(MCP_POLL_MAX_ATTEMPTS)
    expect((attempt * MCP_POLL_INTERVAL_MS) / 1000).toBe(15)
  })
})

// MCP v2 自检 / artifact 预览：纯逻辑 helper（不挂载 React 树）。
describe('formatDiagnostics — 正常与非法', () => {
  it('完整快照 → 归一化字段；logs 取尾部上限', () => {
    const diag = formatDiagnostics({
      schema_version: '1.0.0',
      enabled: true,
      config_path: 'D:/repo/.eureka/config/mcp.json',
      repo_root: 'D:/repo',
      servers: [
        { id: 'everything', state: 'connected', tools: 16, last_error: null },
        { id: 'bad', state: 'weird', tools: 'x' }
      ],
      builtin_tools: ['read', 3, 'grep'],
      mcp_tools: ['mcp__everything__echo'],
      model_tool_count: 35,
      logs: Array.from({ length: 30 }, (_, i) => ({ level: 'info', message: `m${i}` })),
      counters: { calls: 4, errors: 1, artifacts: 2 },
      attachments: [{ kind: 'image', id: 'abc', mimeType: 'image/png', bytes: 10 }]
    })
    expect(diag.enabled).toBe(true)
    expect(diag.configPath).toBe('D:/repo/.eureka/config/mcp.json')
    expect(diag.servers[0]).toEqual({ id: 'everything', state: 'connected', tools: 16, lastError: null })
    // 非法 state 回落 disabled；非法 tools 回落 0
    expect(diag.servers[1]).toEqual({ id: 'bad', state: 'disabled', tools: 0, lastError: null })
    // 非字符串工具名被过滤
    expect(diag.builtinTools).toEqual(['read', 'grep'])
    expect(diag.mcpTools).toEqual(['mcp__everything__echo'])
    expect(diag.modelToolCount).toBe(35)
    expect(diag.logs).toHaveLength(MCP_DIAGNOSTICS_LOG_TAIL)
    expect(diag.logs[diag.logs.length - 1].message).toBe('m29')
    expect(diag.counters).toEqual({ calls: 4, errors: 1, artifacts: 2 })
    expect(diag.attachments).toHaveLength(1)
  })

  it('null / 非对象 / 缺字段 → 安全空默认（不抛）', () => {
    expect(formatDiagnostics(null).servers).toEqual([])
    expect(formatDiagnostics(42).enabled).toBe(false)
    const empty = formatDiagnostics({})
    expect(empty.builtinTools).toEqual([])
    expect(empty.mcpTools).toEqual([])
    expect(empty.modelToolCount).toBe(0)
    expect(empty.counters).toEqual({ calls: 0, errors: 0, artifacts: 0 })
  })
})

describe('normalizeAttachments / hasAttachments — 正常与非法', () => {
  it('合法项保留，非法项（无 id / 非对象）剔除', () => {
    const atts = normalizeAttachments([
      { kind: 'image', id: 'a1', mimeType: 'image/png', bytes: 5 },
      { kind: 'blob' },
      null,
      'x',
      { id: 'b2' }
    ])
    expect(atts.map((a) => a.id)).toEqual(['a1', 'b2'])
    expect(atts[0]).toEqual({ kind: 'image', id: 'a1', path: undefined, mimeType: 'image/png', bytes: 5, sha256: undefined })
  })

  it('hasAttachments：有合法 id → true；空/非法 → false', () => {
    expect(hasAttachments({ attachments: [{ id: 'a' }] })).toBe(true)
    expect(hasAttachments({ attachments: [] })).toBe(false)
    expect(hasAttachments({ attachments: [{ noId: true }] })).toBe(false)
    expect(hasAttachments({})).toBe(false)
    expect(hasAttachments(null)).toBe(false)
    expect(hasAttachments(undefined)).toBe(false)
  })
})

describe('artifactLabel / isImageAttachment — 正常与非法', () => {
  it('artifactLabel 组合 kind/mime/bytes', () => {
    expect(artifactLabel({ kind: 'image', id: 'a', mimeType: 'image/png', bytes: 1234 })).toBe(
      'image · image/png · 1234B'
    )
    expect(artifactLabel({ id: 'a' })).toBe('file · application/octet-stream')
  })

  it('artifactLabel 非法输入 → 稳定回退', () => {
    expect(artifactLabel(null)).toBe('artifact')
    expect(artifactLabel({})).toBe('artifact')
    expect(artifactLabel('x')).toBe('artifact')
  })

  it('isImageAttachment 仅 image/* 为真', () => {
    expect(isImageAttachment({ id: 'a', mimeType: 'image/png' })).toBe(true)
    expect(isImageAttachment({ id: 'a', mimeType: 'application/pdf' })).toBe(false)
    expect(isImageAttachment({ id: 'a' })).toBe(false)
    expect(isImageAttachment(null)).toBe(false)
  })
})

// ---------------------------------------------------- Wave B：allowedAgents（2026-12-10）
describe('parseAllowedAgents / formatAllowedAgents / validateAllowedAgents', () => {
  it('逗号分隔（含中文逗号）去空去重保序', () => {
    expect(parseAllowedAgents('eureka, general')).toEqual(['eureka', 'general'])
    expect(parseAllowedAgents('a，b, a ,  c ')).toEqual(['a', 'b', 'c'])
  })

  it('空串 / 仅分隔符 → 空数组', () => {
    expect(parseAllowedAgents('')).toEqual([])
    expect(parseAllowedAgents(' , ， ')).toEqual([])
  })

  it('formatAllowedAgents 数组合并为展示文本；非数组 → 空串', () => {
    expect(formatAllowedAgents(['eureka', ' general '])).toBe('eureka, general')
    expect(formatAllowedAgents([])).toBe('')
    expect(formatAllowedAgents(undefined)).toBe('')
    expect(formatAllowedAgents('eureka' as unknown)).toBe('')
    expect(formatAllowedAgents(['', '  '] as string[])).toBe('')
  })

  it('validateAllowedAgents：空合法；token 内含空白 → 错误', () => {
    expect(validateAllowedAgents('')).toBeNull()
    expect(validateAllowedAgents('eureka, general')).toBeNull()
    expect(validateAllowedAgents('eureka agent')).toBe('mcp_allowed_agents_invalid')
  })
})

describe('buildServerFromForm / formFromServerEntry — allowedAgents', () => {
  it('非空 allowedAgents 写入配置；空串不写字段（缺省 = 全部）', () => {
    const withAgents = buildServerFromForm(localForm({ allowedAgentsText: 'eureka, general' }))
    expect(withAgents.allowedAgents).toEqual(['eureka', 'general'])

    const noAgents = buildServerFromForm(localForm())
    expect('allowedAgents' in noAgents).toBe(false)
  })

  it('formFromServerEntry 读回 allowedAgents 为逗号文本', () => {
    const entry: McpServerEntryView = {
      id: 'srv',
      type: 'local',
      enabled: true,
      config: { type: 'local', command: ['x'], enabled: true, allowedAgents: ['eureka', 'general'] },
      status: { state: 'connected', tools: [] }
    }
    expect(formFromServerEntry(entry).allowedAgentsText).toBe('eureka, general')
  })

  it('validateServer 拒绝含空白的 agent token', () => {
    expect(validateServer(localForm({ allowedAgentsText: 'bad agent' }))).toBe('mcp_allowed_agents_invalid')
    expect(validateServer(localForm({ allowedAgentsText: 'eureka, general' }))).toBeNull()
  })
})

// ---------------------------------------------------- Wave B：resources / prompts 归一化
describe('capabilityEnabled', () => {
  it('对象 / truthy 视为声明；false / null / 缺失 → 未声明', () => {
    expect(capabilityEnabled({ resources: {} }, 'resources')).toBe(true)
    expect(capabilityEnabled({ resources: true }, 'resources')).toBe(true)
    expect(capabilityEnabled({ resources: false }, 'resources')).toBe(false)
    expect(capabilityEnabled({}, 'resources')).toBe(false)
    expect(capabilityEnabled(null, 'resources')).toBe(false)
    expect(capabilityEnabled('x', 'resources')).toBe(false)
  })
})

describe('formatResource / formatResourcesResult', () => {
  it('合法 resource 归一化；无 uri → null', () => {
    expect(formatResource({ uri: 'file:///a', name: 'a', mimeType: 'text/plain' })).toEqual({
      uri: 'file:///a',
      name: 'a',
      mimeType: 'text/plain',
      description: undefined
    })
    expect(formatResource({ name: 'no-uri' })).toBeNull()
    expect(formatResource(null)).toBeNull()
    expect(formatResource('x')).toBeNull()
  })

  it('resources 列表归一化；capability 或非空条目 → supported', () => {
    const bundle = formatResourcesResult({
      resources: [{ uri: 'file:///a' }, { name: 'bad' }],
      templates: [{ uriTemplate: 'file:///{p}' }],
      capabilities: { resources: {} }
    })
    expect(bundle.resources.map((r) => r.uri)).toEqual(['file:///a'])
    expect(bundle.templates[0].uriTemplate).toBe('file:///{p}')
    expect(bundle.supported).toBe(true)
  })

  it('无 capability 且无条目 → supported=false；兼容 resourceTemplates 键名', () => {
    expect(formatResourcesResult({ resources: [], templates: [] }).supported).toBe(false)
    const alt = formatResourcesResult({ resourceTemplates: [{ uriTemplate: 'x://{y}' }] })
    expect(alt.templates).toHaveLength(1)
    expect(alt.supported).toBe(true)
    expect(formatResourcesResult(null).resources).toEqual([])
  })
})

describe('formatPrompt / formatPromptsResult', () => {
  it('合法 prompt 归一化（arguments 归一化，required 默认 false）；无 name → null', () => {
    const prompt = formatPrompt({
      name: 'summarize',
      description: 'd',
      arguments: [{ name: 'text', required: true }, { name: 'lang' }, { noName: 1 }]
    })
    expect(prompt?.name).toBe('summarize')
    expect(prompt?.arguments).toEqual([
      { name: 'text', description: undefined, required: true },
      { name: 'lang', description: undefined, required: false }
    ])
    expect(formatPrompt({ description: 'no-name' })).toBeNull()
    expect(formatPrompt(null)).toBeNull()
  })

  it('prompts 列表归一化；capability 或非空条目 → supported', () => {
    const bundle = formatPromptsResult({ prompts: [{ name: 'a' }, { bad: true }] })
    expect(bundle.prompts.map((p) => p.name)).toEqual(['a'])
    expect(bundle.supported).toBe(true)
    expect(formatPromptsResult({ prompts: [] }).supported).toBe(false)
    expect(formatPromptsResult({ prompts: [], capabilities: { prompts: {} } }).supported).toBe(true)
  })
})

describe('validatePromptArgs / formatNormalizedResult', () => {
  const prompt: McpPromptView = {
    name: 'summarize',
    arguments: [
      { name: 'text', required: true },
      { name: 'lang', required: false }
    ]
  }

  it('必填缺失/空白 → 错误码；必填满足 / 可选缺失 → null', () => {
    expect(validatePromptArgs(prompt, {})).toBe('mcp_prompt_arg_required:text')
    expect(validatePromptArgs(prompt, { text: '   ' })).toBe('mcp_prompt_arg_required:text')
    expect(validatePromptArgs(prompt, { text: 'hi' })).toBeNull()
    expect(validatePromptArgs(prompt, { text: 'hi', lang: '' })).toBeNull()
  })

  it('无 prompt → mcp_prompt_invalid', () => {
    expect(validatePromptArgs(null, {})).toBe('mcp_prompt_invalid')
    expect(validatePromptArgs(undefined, {})).toBe('mcp_prompt_invalid')
  })

  it('formatNormalizedResult 提取 content + attachments；非法输入安全默认', () => {
    const result = formatNormalizedResult({
      content: 'hello',
      attachments: [{ id: 'a1', mimeType: 'image/png' }, { noId: true }]
    })
    expect(result.content).toBe('hello')
    expect(result.attachments.map((a) => a.id)).toEqual(['a1'])
    expect(formatNormalizedResult(null)).toEqual({ content: '', attachments: [] })
    expect(formatNormalizedResult(42)).toEqual({ content: '', attachments: [] })
  })
})

/**
 * 工具名小写别名归一 — 纯函数单测（通道 A）。
 *
 * 覆盖：
 * 1. `resolveAgentToolType`：核小写工具名 → 规范 `AgentToolsType`（7+ 名称）；
 * 2. 未知 / 非常规大小写 / 非字符串 → null；
 * 3. 已是规范名（大小写敏感）→ 原样返回；
 * 4. `traceKindOf`（main 聚合器）：新 kind（grep/glob/webfetch/websearch）识别，
 *    既有 edit/write/bash 不变，其余 null。
 *
 * 说明：本测试只验证「渲染解析层名字归一」，不触碰 block 上 `toolName` 原值。
 */
import { describe, expect, it } from 'vitest'

import { AgentToolsType, resolveAgentToolType } from '../MessageAgentTools/types'
import { traceKindOf } from '../../../../../../../main/services/idepanel/traceAggregator'

describe('resolveAgentToolType — 核小写工具名映射', () => {
  it.each([
    ['read', AgentToolsType.Read],
    ['write', AgentToolsType.Write],
    ['edit', AgentToolsType.Edit],
    ['bash', AgentToolsType.Bash],
    ['grep', AgentToolsType.Grep],
    ['glob', AgentToolsType.Glob],
    ['webfetch', AgentToolsType.WebFetch],
    ['websearch', AgentToolsType.WebSearch],
    ['task', AgentToolsType.Task],
    // X 组（2026-11-29）：补核原生工具小写别名解析
    ['skill', AgentToolsType.Skill],
    ['todowrite', AgentToolsType.TodoWrite],
    ['multiedit', AgentToolsType.MultiEdit],
    ['bashoutput', AgentToolsType.BashOutput],
    ['notebookedit', AgentToolsType.NotebookEdit],
    ['exitplanmode', AgentToolsType.ExitPlanMode],
    ['toolsearch', AgentToolsType.ToolSearch],
    ['powershell', AgentToolsType.PowerShell]
  ])('%s → %s', (raw, expected) => {
    expect(resolveAgentToolType(raw)).toBe(expected)
  })

  it('已是规范名（大小写敏感）原样返回', () => {
    expect(resolveAgentToolType(AgentToolsType.Grep)).toBe(AgentToolsType.Grep)
    expect(resolveAgentToolType(AgentToolsType.Read)).toBe(AgentToolsType.Read)
    expect(resolveAgentToolType(AgentToolsType.Task)).toBe(AgentToolsType.Task)
    expect(resolveAgentToolType(AgentToolsType.TodoWrite)).toBe(AgentToolsType.TodoWrite)
    expect(resolveAgentToolType(AgentToolsType.AskUserQuestion)).toBe(AgentToolsType.AskUserQuestion)
  })

  it('大小写边界：Grep / grep / GREP', () => {
    expect(resolveAgentToolType('Grep')).toBe(AgentToolsType.Grep)
    expect(resolveAgentToolType('grep')).toBe(AgentToolsType.Grep)
    expect(resolveAgentToolType('GREP')).toBeNull()
    expect(resolveAgentToolType('Read')).toBe(AgentToolsType.Read)
    expect(resolveAgentToolType('READ')).toBeNull()
  })

  it('未知工具 / 未定义枚举名（list/List）→ null', () => {
    expect(resolveAgentToolType('unknown_tool')).toBeNull()
    expect(resolveAgentToolType('')).toBeNull()
    // `List` 不在 AgentToolsType 中，故不映射
    expect(resolveAgentToolType('list')).toBeNull()
    expect(resolveAgentToolType('List')).toBeNull()
  })

  it('非字符串输入 → null', () => {
    expect(resolveAgentToolType(null)).toBeNull()
    expect(resolveAgentToolType(undefined)).toBeNull()
    expect(resolveAgentToolType(123)).toBeNull()
    expect(resolveAgentToolType({})).toBeNull()
  })
})

describe('traceKindOf — 面板 trace kind 扩展', () => {
  it('既有三类不变', () => {
    expect(traceKindOf('edit')).toBe('edit')
    expect(traceKindOf('write')).toBe('write')
    expect(traceKindOf('bash')).toBe('bash')
  })

  it('新 kind：grep/glob/webfetch/websearch', () => {
    expect(traceKindOf('grep')).toBe('grep')
    expect(traceKindOf('glob')).toBe('glob')
    expect(traceKindOf('webfetch')).toBe('webfetch')
    expect(traceKindOf('websearch')).toBe('websearch')
  })

  it('其余工具不产帧（read / 未知 / 大写名）', () => {
    expect(traceKindOf('read')).toBeNull()
    expect(traceKindOf('unknown_tool')).toBeNull()
    expect(traceKindOf('Grep')).toBeNull()
  })
})

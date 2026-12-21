/**
 * 三族治理提示词深度设置接线静态断言（2026-12-14 · WP-D）
 * 只读源码文本（不渲染组件），钉死：深入口位于 EurekaConfigSettings 靠下折叠区、不挂主菜单、
 * 独立覆盖面板、仅经 eurekaGovernancePrompt IPC、preload/main 注册、不改既有自定义代理页。
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import { describe, expect, it } from 'vitest'

const root = process.cwd()
const read = (p: string): string => readFileSync(join(root, p), 'utf-8')

const CONFIG = 'src/renderer/src/pages/settings/EurekaConfigSettings.tsx'
const SETTINGS_PAGE = 'src/renderer/src/pages/settings/SettingsPage.tsx'
const PANEL = 'src/renderer/src/pages/settings/GovernancePromptSettings.tsx'
const CORE = 'src/renderer/src/pages/settings/governancePromptCore.ts'
const PRELOAD = 'src/preload/index.ts'
const MAIN = 'src/main/index.ts'
const CUSTOM_AGENTS = 'src/renderer/src/pages/settings/CustomAgentsSettings/index.tsx'

describe('WP-D · EurekaConfigSettings 深入口', () => {
  const src = read(CONFIG)

  it('引入并渲染 GovernancePromptSettings（折叠深处入口，不挂主菜单）', () => {
    expect(src).toContain("import GovernancePromptSettings from './GovernancePromptSettings'")
    expect(src).toContain('data-eureka-governance-prompt-entry="true"')
    expect(src).toContain('data-eureka-governance-prompt-open="true"')
    expect(src).toContain('<GovernancePromptSettings')
    expect(src).toContain('setGovernancePromptOpen(true)')
  })

  it('入口位于既有区段之后（靠下）', () => {
    const anchor = src.indexOf('data-eureka-governance-prompt-entry')
    const council = src.indexOf('<CouncilPromptSettings')
    expect(anchor).toBeGreaterThan(council)
  })
})

describe('WP-D · 不挂主菜单、不改自定义代理页', () => {
  it('SettingsPage 未新增大菜单项/路由', () => {
    const src = read(SETTINGS_PAGE)
    expect(src).not.toContain('governance-prompt')
    expect(src).not.toContain('治理提示词')
  })

  it('CustomAgentsSettings 未被本次接线修改引用', () => {
    const src = read(CUSTOM_AGENTS)
    expect(src).not.toContain('GovernancePromptSettings')
    expect(src).not.toContain('eurekaGovernancePrompt')
  })
})

describe('WP-D · GovernancePromptSettings 覆盖面板', () => {
  const src = read(PANEL)

  it('使用当前活动会话工程仓 + 纯逻辑 core', () => {
    expect(src).toContain("from '@renderer/hooks/agents/useActiveSession'")
    expect(src).toContain('useActiveSession()')
    expect(src).toContain('resolveGovernancePromptRoot(activeSession.session ?? null)')
    expect(src).toContain("from './governancePromptCore'")
    expect(src).toContain('GOVERNANCE_PROMPT_FAMILIES')
  })

  it('左侧三族 + 右侧路径/编辑区/保存/还原当前族/全部还原/一致性/无工程仓提示锚点齐备', () => {
    for (const anchor of [
      'data-eureka-governance-prompt-overlay="true"',
      'data-eureka-governance-prompt-close="true"',
      'data-eureka-governance-prompt-no-root="true"',
      'data-eureka-governance-prompt-family={item}',
      'data-eureka-governance-prompt-root=',
      'data-eureka-governance-prompt-path=',
      'data-eureka-governance-prompt-differs=',
      'data-eureka-governance-prompt-textarea="true"',
      'data-eureka-governance-prompt-save="true"',
      'data-eureka-governance-prompt-reset="true"',
      'data-eureka-governance-prompt-reset-all="true"',
      'data-eureka-governance-prompt-refresh="true"',
      'data-eureka-governance-prompt-status=',
      'data-eureka-governance-prompt-error='
    ]) {
      expect(src).toContain(anchor)
    }
    expect(src).toContain('Geass')
    expect(src).toContain('Homura')
    expect(src).toContain('GN-004')
    expect(src).toContain('未选工程仓')
    expect(src).toContain('handleReset(family)')
    expect(src).toContain("handleReset('all')")
  })

  it('仅经治理提示词 IPC 读写（不直写 fs、不暴露默认源修改）', () => {
    expect(src).not.toContain('writeFile')
    expect(src).not.toContain('node:fs')
    expect(src).not.toContain('window.api.file')
    expect(src).toContain('runGovernancePromptRead')
    expect(src).toContain('runGovernancePromptWrite')
    expect(src).toContain('runGovernancePromptReset')
  })
})

describe('WP-D · core / preload / main 契约接线', () => {
  it('core 只操作当前活动会话工程仓（复用 agentWorkspace），IPC 缺失失败关闭', () => {
    const src = read(CORE)
    expect(src).toContain("from '@renderer/hooks/agents/agentWorkspace'")
    expect(src).toContain('resolveEffectiveWorkspaceRoot(session ?? null, null)')
    expect(src).toContain('eurekaGovernancePrompt')
    expect(src).toContain('governance prompt read returned invalid snapshot')
  })

  it('preload 暴露 eurekaGovernancePrompt（read/write/reset/resolveDefault + 稳定通道字面量）', () => {
    const src = read(PRELOAD)
    expect(src).toContain('eurekaGovernancePrompt: {')
    expect(src).toContain("ipcRenderer.invoke('eureka-governance-prompt:read', root)")
    expect(src).toContain("ipcRenderer.invoke('eureka-governance-prompt:write', root, family, content)")
    expect(src).toContain("ipcRenderer.invoke('eureka-governance-prompt:reset', root, target)")
    expect(src).toContain("ipcRenderer.invoke('eureka-governance-prompt:resolve-default', family)")
    expect(src).toContain('unwrapEurekaGovernancePrompt')
  })

  it('main 注册治理提示词 IPC（追加在既有 eureka IPC 之后）', () => {
    const src = read(MAIN)
    expect(src).toContain("import { registerEurekaGovernancePromptIpc } from './services/eurekaGovernancePromptIpc'")
    expect(src).toContain('registerEurekaGovernancePromptIpc()')
    const initIdx = src.indexOf('registerEurekaProjectInitIpc()')
    const hsgIdx = src.indexOf('registerEurekaHsgIpc()')
    const govIdx = src.indexOf('registerEurekaGovernancePromptIpc()')
    expect(initIdx).toBeGreaterThanOrEqual(0)
    expect(hsgIdx).toBeGreaterThan(initIdx)
    expect(govIdx).toBeGreaterThan(hsgIdx)
  })
})

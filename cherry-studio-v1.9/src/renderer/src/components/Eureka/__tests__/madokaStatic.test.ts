/**
 * f30 B6 D5b · Madoka 静态断言（通道 A-(c)）。
 *
 * 对「全切」关键不变量做源码级静态钉死（防回归复发）：
 * 1. config/sidebar.ts 默认图标不含 agents（U1）
 * 2. store/tabs.ts 初始 tabs 不含 agents（U2）
 * 3. TabContainer 无 EurekaQuickStartButton 挂载（U3d 火箭退役）；两模式落位含 MadokaSwitch
 * 4. Sidebar 渲染含 MadokaSwitch（左模式落位）且已去 agents 图标映射（U4）
 * 5. assistant.ts 导航白名单不含 /agents（§7-③②）
 * 6. migrate '210' 存在 + store persist version=210
 * 7. 页内「智能体」tab 退役（AgentSidePanel 不再引用 agents 列表组件 / 不再有双 TabButton）
 *
 * 说明：本文件为 jsdom 项目下 Node 文件读取断言（先例：CrossModuleImportGuard.test.ts）。
 */
import { readFileSync } from 'node:fs'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

const root = process.cwd()
const read = (p: string): string => readFileSync(join(root, p), 'utf-8')

describe('D5b 静态断言 · 清理面（U1/U2/U3d/U4）', () => {
  it('config/sidebar.ts 默认图标不含 agents', () => {
    const s = read('src/renderer/src/config/sidebar.ts')
    expect(s).not.toContain("'agents'")
    expect(s).toContain("'assistants'")
  })

  it('store/tabs.ts 初始 tabs 不含 agents', () => {
    const s = read('src/renderer/src/store/tabs.ts')
    expect(s).not.toContain("id: 'agents'")
    expect(s).toContain("id: 'home'")
  })

  it('TabContainer：火箭挂载退役 + 顶栏开关落位 + agents tab 可关（U3a/U3d）', () => {
    const s = read('src/renderer/src/components/Tab/TabContainer.tsx')
    // 精确口径：无导入、无挂载（注释中的历史提及不算）
    expect(s).not.toContain("from '@renderer/components/Eureka/EurekaQuickStartButton'")
    expect(s).not.toContain('<EurekaQuickStartButton')
    expect(s).toContain('MadokaSwitch')
    expect(s).toContain("tab.id !== 'home'")
  })

  it('Sidebar：左模式开关落位 + agents 图标映射退役（U4）', () => {
    const s = read('src/renderer/src/components/app/Sidebar.tsx')
    expect(s).toContain('MadokaSwitch')
    expect(s).not.toContain('-agents')
    expect(s).not.toContain("agents: '/agents'")
    expect(s).not.toContain('MousePointerClick')
  })
})

describe('D5b 静态断言 · 白名单/迁移（§7-③② / 迁移 210）', () => {
  it('assistant.ts 导航白名单不含 /agents', () => {
    const s = read('src/main/mcpServers/assistant.ts')
    expect(s).not.toContain("'/agents'")
    expect(s).toContain("'/settings/'")
  })

  it('migrate.ts 含 210 迁移且 store version=210', () => {
    expect(read('src/renderer/src/store/migrate.ts')).toContain("'210':")
    expect(read('src/renderer/src/store/index.ts')).toContain('version: 210')
  })
})

describe('D5b 静态断言 · 会话栏改写（U7/U8）', () => {
  it('AgentSidePanel：双 tab 退役 + AgentRow 在场（不再引用 agents 列表组件）', () => {
    const s = read('src/renderer/src/pages/agents/AgentSidePanel.tsx')
    expect(s).not.toContain("from './components/Agents'")
    expect(s).toContain('data-agent-row')
    expect(s).toContain('Sessions')
  })
})

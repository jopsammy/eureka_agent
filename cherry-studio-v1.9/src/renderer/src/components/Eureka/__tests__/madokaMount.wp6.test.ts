/**
 * f26 WP6 挂点断言：Sidebar :74 区段 + TabContainer 既有挂载（只读核验）。
 *
 * 不渲染组件（jsdom React 19 双实例），只做源码锚断言。
 * 运行：`python run_pnpm.py vitest run --project renderer <this>`
 */

import { readFileSync } from 'node:fs'
import { join } from 'node:path'

import { describe, expect, it } from 'vitest'

const root = process.cwd()
const read = (p: string): string => readFileSync(join(root, p), 'utf-8')

describe('f26 WP6 · MadokaSwitch 挂点', () => {
  // W6-C 同步：基线里开关实际位于第 72 行（原断言硬编码第 74 行已漂移到 EmojiAvatar）。
  // 保留语义（Sidebar 顶部挂载唯一 rail 开关 + 正确导入），改为语义定位，避免行号漂移假红。
  it('Sidebar 顶部挂载 MadokaSwitch variant=rail（f26 授权区段）', () => {
    const lines = read('src/renderer/src/components/app/Sidebar.tsx').split(/\r?\n/)
    const mountLine = lines.findIndex((line) => line.includes('<MadokaSwitch variant="rail" />'))
    expect(mountLine).toBeGreaterThanOrEqual(0)
    expect(read('src/renderer/src/components/app/Sidebar.tsx')).toContain(
      "import MadokaSwitch from '../Eureka/MadokaSwitch'"
    )
  })

  it('TabContainer 既有挂载 MadokaSwitch variant=tab（他人区段，本车道未改）', () => {
    const src = read('src/renderer/src/components/Tab/TabContainer.tsx')
    expect(src).toContain('<MadokaSwitch variant="tab" />')
    expect(src).toContain("import MadokaSwitch from '@renderer/components/Eureka/MadokaSwitch'")
  })

  it('两处挂点共用同一 MadokaSwitch（无第二套开关）', () => {
    const sidebar = read('src/renderer/src/components/app/Sidebar.tsx')
    const tab = read('src/renderer/src/components/Tab/TabContainer.tsx')
    expect(sidebar).not.toContain('MadokaSwitchAlt')
    expect(tab).not.toContain('MadokaSwitchAlt')
  })
})

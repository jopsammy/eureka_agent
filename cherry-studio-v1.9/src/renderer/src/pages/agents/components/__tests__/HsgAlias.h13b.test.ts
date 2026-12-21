/**
 * f37 H-13b · alias / 写面守卫（通道 A · renderer-browser）。
 *
 * 口径（CONTRACT.md §H-13b）：
 * - `@eureka/hsg-ui` 指向模块13 `ui/dist/index.js`（消费 H-13a 产物，不 import `ui/react/src`）；
 * - tsconfig paths → `ui/dist/index.d.ts`；vitest alias 同步；
 * - 新挂点文件不含绝对 `data-insp-path`；
 * - 旧入口（`AgentContent` 的 `hsg-constellation-trigger` / `window.open(8779)`）已移除，
 *   `AgentNavbar` 常驻挂载 `<HsgEntry />`。
 */
import { HSG_OVERLAY_Z, HsgEntry } from '@eureka/hsg-ui'
import { describe, expect, it } from 'vitest'

import agentContentRaw from '../AgentChatNavbar/AgentContent.tsx?raw'
import hsgEntryRaw from '../HsgEntry.tsx?raw'
import hsgHostRaw from '../hsgHost.ts?raw'
import agentNavbarRaw from '../../AgentNavbar.tsx?raw'
import electronViteRaw from '../../../../../../../electron.vite.config.ts?raw'
import tsconfigWebRaw from '../../../../../../../tsconfig.web.json?raw'
import vitestConfigRaw from '../../../../../../../vitest.config.ts?raw'

describe('H-13b alias 与消费面', () => {
  it('@eureka/hsg-ui alias 真正解析到 dist 产物', () => {
    expect(typeof HsgEntry).toBe('function')
    expect(HSG_OVERLAY_Z).toBe(2100)
  })

  it('electron.vite 渲染层 alias 指向模块13 ui/dist/index.js', () => {
    expect(electronViteRaw).toContain("'@eureka/hsg-ui'")
    expect(electronViteRaw).toContain('ui/dist/index.js')
    expect(electronViteRaw).toContain('模块13')

    expect(() => expect(electronViteRaw).toContain('ui/react/src')).toThrow()
  })

  it('tsconfig.web paths 指向 ui/dist/index.d.ts', () => {
    expect(tsconfigWebRaw).toContain('"@eureka/hsg-ui"')
    expect(tsconfigWebRaw).toContain('ui/dist/index.d.ts')
    expect(() => expect(tsconfigWebRaw).toContain('ui/react/src')).toThrow()
  })

  it('vitest alias 显式同步', () => {
    expect(vitestConfigRaw).toContain("'@eureka/hsg-ui'")
    expect(vitestConfigRaw).toContain('ui/dist/index.js')
  })

  it('新挂点不 import 模块13 src，且无绝对 data-insp-path', () => {
    // 只检测真实 import specifier（注释里的“不 import …”不算违规）。
    const module13SrcImport = /from\s+['"][^'"]*ui\/react\/src/
    for (const raw of [hsgEntryRaw, hsgHostRaw]) {
      expect(raw).not.toMatch(module13SrcImport)
      expect(raw).not.toMatch(/data-insp-path/)
    }
    expect(hsgEntryRaw).toContain("from '@eureka/hsg-ui'")
  })

  it('AgentNavbar 常驻挂载 HsgEntry；AgentContent 旧入口已移除', () => {
    expect(agentNavbarRaw).toContain('<HsgEntry />')

    expect(agentContentRaw).not.toContain('hsg-constellation-trigger')
    expect(agentContentRaw).not.toContain('8779')
    expect(agentContentRaw).not.toContain('Aperture')
    expect(agentContentRaw).not.toContain('window.open')
  })
})

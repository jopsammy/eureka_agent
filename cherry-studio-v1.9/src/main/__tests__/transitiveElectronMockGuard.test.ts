/**
 * 传递导入 electron 的 mock 拦截守卫（f13 B0 永久回归资产）
 *
 * 红锚：rolldown-vite 下「源码模块对 externalized 依赖的传递导入」走原生 import，
 * 绕过 vi.mock 拦截 → 真 electron（CJS，导出二进制路径串）被静态链接 →
 * 收集期 SyntaxError: Named export 'BrowserWindow' not found。
 * 表现：main 全量约 40 个文件收集失败 + 大量 app.getAppPath ./ store.get 运行期型失败。
 *
 * 修复：vitest.config.ts main project 加 `server: { deps: { inline: ['electron', '@electron-toolkit/utils'] } }`
 * 先红后绿闭环 + file:line 归因见变更档
 * `.trae/documents/20260923_模块0_vitest传递导入electron拦截失效修复.md`。
 *
 * 本用例即红锚守卫：移除上述 inline 配置后，本文件收集期即失败（红）。
 * 注意：仍有一层独立缺口（相对路径 specifier 的 mock 静默失效）在当前工具链下未闭合，
 * 见同变更档 §第〇章；本守卫只钉「传递导入」这一层。
 */
import { app } from 'electron'
import { describe, expect, it } from 'vitest'

import { WindowService } from '../services/WindowService'

describe('f13 守卫：源码模块传递导入 electron 的 mock 拦截', () => {
  it('WindowService（源码模块内 import electron）可被导入——传递导入未绕过拦截', () => {
    expect(WindowService).toBeDefined()
  })

  it('setup 注入的 electron mock 对该源码链可见（app.getPath 返回 mock 值）', () => {
    expect(app.getPath('userData')).toBe('/mock/userData')
  })
})

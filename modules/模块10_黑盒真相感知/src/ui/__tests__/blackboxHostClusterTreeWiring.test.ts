/**
 * 2026-10-25：渲染层接线静态断言——集群树 UI 观测面（防「探针定义但未接线」假闭合）。
 *
 * 钉住：blackboxHost.ts 必须从 @eureka/blackbox 导入 readClusterTree，并以
 * `readClusterTree: () => ... readClusterTree(document)` 注入 rendererReporter deps。
 * 仅实现探针而不接线 → 本断言红（通道 A 结构化拦截，不依赖活测）。
 *
 * 红先证：实现前 blackboxHost.ts 无 readClusterTree 导入/注入 → 断言红（同日实测）。
 */
import { describe, expect, it } from 'vitest'
import * as fs from 'node:fs'
import * as path from 'node:path'

const UI_ROOT = path.resolve(__dirname, '..')
const REPO_ROOT = path.resolve(UI_ROOT, '..', '..', '..', '..')
const HOST_FILE = path.join(
  REPO_ROOT,
  'cherry-studio-v1.9',
  'src',
  'renderer',
  'src',
  'pages',
  'agents',
  'blackboxHost.ts'
)

describe('集群树 UI 观测面：blackboxHost 接线静态断言', () => {
  it('blackboxHost.ts 从 @eureka/blackbox 导入 readClusterTree', () => {
    expect(fs.existsSync(HOST_FILE)).toBe(true)
    const src = fs.readFileSync(HOST_FILE, 'utf8')
    expect(src).toMatch(/from\s+['"]@eureka\/blackbox['"]/)
    expect(src).toMatch(/readClusterTree/)
  })

  it('blackboxHost.ts 经 readClusterTree dep 注入 rendererReporter（读数进上报帧）', () => {
    const src = fs.readFileSync(HOST_FILE, 'utf8')
    expect(src).toMatch(/readClusterTree:\s*\(\)\s*=>/)
    expect(src).toMatch(/readClusterTree\(document\)/)
  })
})

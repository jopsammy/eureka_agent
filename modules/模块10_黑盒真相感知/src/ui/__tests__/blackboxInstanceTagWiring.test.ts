/**
 * F21 R9-1a：实例标识渲染层接线静态断言——防「prop 定义但未接线」假闭合。
 *
 * 同 blackboxHostN6dWiring.test.ts 先例（跨仓静态断言读 blackboxHost.ts）：
 * 本批新面 = 面板顶栏实例 tag 显示，真值链 = window.api.eurekaInstance.getInfo()
 * （R8-3 徽标同源 IPC，不新增第二真相源）→ BlackboxHostRoot state → BlackboxPanel
 * instanceTag prop → 顶栏克制呈现。仅定义 prop 而不接线 → 本断言红。
 *
 * 红先证：改前 blackboxHost.ts 无 eurekaInstance getInfo 接线、BlackboxPanel.tsx
 * 无 instanceTag prop / 渲染锚 → 断言红。
 *
 * 变更档：.trae/documents/20261007_模块10_blackbox实例标识.md
 */
import { describe, expect, it } from 'vitest'
import * as fs from 'node:fs'
import * as path from 'node:path'

const UI_ROOT = path.resolve(__dirname, '..')
const REPO_ROOT = path.resolve(UI_ROOT, '..', '..', '..', '..')
const HOST_FILE = path.join(REPO_ROOT, 'cherry-studio-v1.9', 'src', 'renderer', 'src', 'pages', 'agents', 'blackboxHost.ts')
const PANEL_FILE = path.join(UI_ROOT, 'BlackboxPanel.tsx')

describe('F21 R9-1a：实例标识渲染层接线（getInfo 同源 → 面板顶栏）', () => {
  it('BlackboxPanel.tsx 声明 instanceTag 可选 prop（缺省不渲染——诚实缺席）', () => {
    const src = fs.readFileSync(PANEL_FILE, 'utf8')
    expect(src).toMatch(/instanceTag\??:/)
    expect(src).toMatch(/string \| null/)
  })

  it('BlackboxPanel.tsx 顶栏渲染锚存在（data-blackbox-instance-tag，克制 TEXT_DIM 形态）', () => {
    const src = fs.readFileSync(PANEL_FILE, 'utf8')
    expect(src).toMatch(/data-blackbox-instance-tag/)
  })

  it('blackboxHost.ts 经 window.api.eurekaInstance.getInfo 拉取并下传面板（徽标同源 IPC，零新通道）', () => {
    const src = fs.readFileSync(HOST_FILE, 'utf8')
    expect(fs.existsSync(HOST_FILE)).toBe(true)
    expect(src).toMatch(/eurekaInstance/)
    expect(src).toMatch(/getInfo/)
    expect(src).toMatch(/instanceTag/)
  })
})

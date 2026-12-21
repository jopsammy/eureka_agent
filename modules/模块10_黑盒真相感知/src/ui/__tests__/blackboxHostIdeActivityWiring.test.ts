/**
 * P0-B（f13 T9-N6b）：渲染层接线静态断言——防「计数器定义但未接线」假闭合。
 *
 * 直接钉住任务书假闭合风险面：「埋点是否真的接到渲染层上报链」。
 * ideActivityProbe 定义在模块8 内，但真实通路必须经 cherry 渲染层 blackboxHost.ts
 * （反向 allowlist 唯一渲染层文件）import 模块8 计数器 + 经 readIdeActivity 注入上报器。
 * 仅定义计数器而不接线 → 本断言红（通道 A 结构化拦截，不依赖活测）。
 *
 * 归模块10 侧（与 noPeriodicTimer.test.ts 同域：跨仓静态断言读 blackboxHost.ts——模块8
 * 测试链为 jsdom 无 @types/node，故落此）。
 *
 * 红先证：改前 blackboxHost.ts 无 @ide-panel/ideActivityProbe/readIdeActivity → 断言红
 * （红证据 = test_reports/f13_t9n6b_red_m8.txt 中同名断言）。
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

describe('P0-B：渲染层接线静态断言（模块8 计数器 → 上报器）', () => {
  it('blackboxHost.ts 存在且 import 模块8 计数器（@ide-panel）', () => {
    expect(fs.existsSync(HOST_FILE)).toBe(true)
    const src = fs.readFileSync(HOST_FILE, 'utf8')
    expect(src).toMatch(/import\(\s*['"]@ide-panel['"]\s*\)/) // 模块8 计数器来源（f43 S3 起按需动态加载）
    expect(src).toMatch(/ideActivityProbe/) // 计数器实体
  })

  it('blackboxHost.ts 经 readIdeActivity 注入 rendererReporter deps（计数器快照进上报帧）', () => {
    const src = fs.readFileSync(HOST_FILE, 'utf8')
    expect(src).toMatch(/readIdeActivity/) // 注入面
    expect(src).toMatch(/readIdeActivity:\s*\(\)\s*=>\s*getIdeActivityProbe\(\)\?\.snapshot\(\)\s*\?\?\s*null/) // 接线实体（f43 S3 动态探针）
  })
})

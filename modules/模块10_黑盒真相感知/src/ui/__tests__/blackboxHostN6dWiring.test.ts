/**
 * E29-β T9-N6d（#1/#4）：渲染层接线静态断言——防「字段定义但未接线」假闭合。
 *
 * 直接钉住任务书假闭合风险面：「新观测面是否真接到渲染层上报链」。
 * 本批新面（activeSessionId/messageCount/historyUnavailableBannerPresent/u6Card）的真值
 * 必须在 cherry 渲染层 blackboxHost.ts（反向 allowlist 唯一渲染层文件）经 store 读取 +
 * DOM 探测后注入上报器。仅定义 dep 而不接线 → 本断言红（通道 A 结构化拦截，不依赖活测）。
 *
 * 归模块10 侧（与 blackboxHostIdeActivityWiring.test.ts 同域：跨仓静态断言读 blackboxHost.ts）。
 *
 * 红先证：改前 blackboxHost.ts 无 @renderer/store / readSessionContext / readU6Card / 两 data-testid
 * → 断言红。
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

describe('T9-N6d：渲染层接线静态断言（会话上下文 + banner 位 + U6 卡态）', () => {
  it('blackboxHost.ts 存在且经 @renderer/store 读渲染层状态（不新增跨模块依赖边）', () => {
    expect(fs.existsSync(HOST_FILE)).toBe(true)
    const src = fs.readFileSync(HOST_FILE, 'utf8')
    expect(src).toMatch(/from\s+['"]@renderer\/store['"]/) // store 来源（cherry 内部，非 module8/模块10 直连）
    expect(src).toMatch(/activeSessionIdMap/) // 当前会话 id 真值源
  })

  it('blackboxHost.ts 经 readSessionContext 注入会话上下文（activeSessionId/messageCount 进上报帧）', () => {
    const src = fs.readFileSync(HOST_FILE, 'utf8')
    expect(src).toMatch(/readSessionContext/) // 注入面
    expect(src).toMatch(/messageCount/) // 消息计数（topic 级计数）
  })

  it('blackboxHost.ts 经 probeHistoryUnavailableBanner 探 banner DOM 真值', () => {
    const src = fs.readFileSync(HOST_FILE, 'utf8')
    expect(src).toMatch(/probeHistoryUnavailableBanner/)
    expect(src).toMatch(/history-unavailable-banner/) // DOM 真值锚（data-testid）
  })

  it('blackboxHost.ts 经 readU6Card 注入 U6 卡态（present/level/hidden 取 DOM 真值）', () => {
    const src = fs.readFileSync(HOST_FILE, 'utf8')
    expect(src).toMatch(/readU6Card/)
    expect(src).toMatch(/u6-adjudication-center/) // 在场 DOM 真值锚
    expect(src).toMatch(/u6-adjudication-restore|u6-adjudication-dot|u6-adjudication-queue/) // 收纳态 DOM 锚
  })
})

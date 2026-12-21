/**
 * F21 R1-A —— 终端折叠/最大化 纯逻辑层对抗测试（通道 A · 逻辑层）。
 *
 * 变更文档：.trae/documents/20261006_模块8_终端区折叠与最大化.md（模块8-20261006-03）。
 *
 * 分层说明（基建缺陷降级执行——见 test_reports/f21/r1a/infrastructure_defect.md）：
 * 模块8 vitest 对 src/*.tsx 组件渲染当前全炸（useState null——runner 解析层劣化，
 * 15:20-16:24 窗口发生，R6 批 15:19 同套件绿实证；E2/R5/R6 既有套件同炸）。
 * 本文件承载**纯逻辑层**断言（零组件渲染——纯 TS 测试域不受基建影响，实证
 * idePanelStore.test.ts 20/20 绿）：store 字段/setter/持久 + isTerminalFolded
 * 折叠判定矩阵（含最大化优先序）。组件 DOM 层断言在 r1aTerminalFold.test.tsx
 * （保留入库为永久回归资产——基建修复后自动生效）。
 *
 * 红先证（popper-sword-coding）：本文件对改前实现跑出 RED（证据
 * test_reports/f21/r1a/red_r1a_logic.txt）——改前 store 无 terminalCollapsed
 * 字段与 setter、无 isTerminalFolded 导出 ⇒ 机制缺位红；实施后转 GREEN
 * （green_r1a_logic.txt）。测试 import 面只用既有导出（新 API 经 unknown cast
 * 可选访问）⇒ 改前 collect 不炸，红全部来自断言——红可归因。
 */
import { describe, expect, it } from 'vitest'

import { idePanelStore, isTerminalFolded, resetIdePanelStoreForTest } from '../idePanelStore'

describe('R1A-L1：store.terminalCollapsed 字段与 setter（改前红：undefined）', () => {
  it('默认 false + setter 翻转 + 单例持久（reset 前保持）', () => {
    resetIdePanelStoreForTest()
    const s0 = idePanelStore.getState() as unknown as { terminalCollapsed?: boolean }
    expect(s0.terminalCollapsed, '改前红：字段不存在（undefined ≠ false）').toBe(false)
    const store = idePanelStore as unknown as { setTerminalCollapsed?(v: boolean): void }
    expect(store.setTerminalCollapsed, '改前红：setter 不存在').toBeTypeOf('function')
    store.setTerminalCollapsed!(true)
    expect(
      (idePanelStore.getState() as unknown as { terminalCollapsed?: boolean }).terminalCollapsed,
      'setter 生效'
    ).toBe(true)
    // 单例持久：无 reset 时态保持（「重开面板保持折叠」的 store 承载语义）
    expect(
      (idePanelStore.getState() as unknown as { terminalCollapsed?: boolean }).terminalCollapsed,
      '单例持久（无 reset 保持）'
    ).toBe(true)
    store.setTerminalCollapsed!(false)
    expect(
      (idePanelStore.getState() as unknown as { terminalCollapsed?: boolean }).terminalCollapsed,
      '翻回 false'
    ).toBe(false)
    resetIdePanelStoreForTest()
  })

  it('resetForTest 后回到默认 false（隔离完整）', () => {
    const store = idePanelStore as unknown as { setTerminalCollapsed?(v: boolean): void }
    store.setTerminalCollapsed?.(true)
    resetIdePanelStoreForTest()
    expect(
      (idePanelStore.getState() as unknown as { terminalCollapsed?: boolean }).terminalCollapsed,
      'reset 后默认 false'
    ).toBe(false)
  })
})

describe('R1A-L2：isTerminalFolded 折叠判定矩阵（改前红：导出不存在；最大化优先序）', () => {
  it('函数存在且为函数（改前红：undefined）', () => {
    expect(isTerminalFolded, '改前红：isTerminalFolded 未导出').toBeTypeOf('function')
  })

  it('四象限矩阵：折叠仅在「已折叠且未最大化」生效', () => {
    // (false, false)：默认展开态 → 不折叠
    expect(isTerminalFolded(false, false), '展开+未最大化 → 显示').toBe(false)
    // (true, false)：折叠记忆生效 → 折叠（藏 UI）
    expect(isTerminalFolded(true, false), '折叠+未最大化 → 折叠').toBe(true)
    // (true, true)：最大化优先于折叠记忆 → 强制显示（用户点最大化就是要看终端；
    //   折叠记忆位保持，还原后自然恢复折叠）
    expect(isTerminalFolded(true, true), '折叠+最大化 → 最大化优先（强制显示）').toBe(false)
    // (false, true)：未折叠+最大化 → 显示
    expect(isTerminalFolded(false, true), '展开+最大化 → 显示').toBe(false)
  })
})

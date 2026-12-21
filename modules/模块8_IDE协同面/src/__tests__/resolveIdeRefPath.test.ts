/**
 * resolveIdeRefPath（ref 相对路径 → 绝对路径根解析）判据（2026-12-07）。
 *
 * 背景：LLM 实测输出工作区根相对路径（如 `modules/模块14_崔判官系统/cui_contract.py`、
 * `.trae/documents/x.md`），requestJump 此前只做归一不解析 → reveal 收到相对路径 →
 * 主进程 stat（cwd=cherry 目录）→ missing。IDE 面板 roots = session.accessible_paths
 * （实测 `["D:\\eureka_agent"]`）。本函数在归一前把非绝对路径按 roots 解析为绝对路径。
 *
 * 纯逻辑（无 React 挂载）——jsdom renderer project 直跑。
 */
import { beforeEach, describe, expect, it } from 'vitest'

import { idePanelStore, normalizeIdeRefPath, resetIdePanelStoreForTest, resolveIdeRefPath } from '../idePanelStore'

describe('resolveIdeRefPath（相对路径 → 绝对路径）', () => {
  it('相对路径按 roots[0] 解析（Windows 反斜杠 root）', () => {
    expect(resolveIdeRefPath('modules/模块14_崔判官系统/cui_contract.py', ['D:\\eureka_agent'])).toBe(
      'D:\\eureka_agent/modules/模块14_崔判官系统/cui_contract.py'
    )
  })

  it('相对路径按 roots[0] 解析（正斜杠 root，去尾部分隔符）', () => {
    expect(resolveIdeRefPath('src/a.ts', ['D:/ws/main/'])).toBe('D:/ws/main/src/a.ts')
  })

  it('activeRoot 优先：activeRoot 非空且在 roots 内（归一后相等）→ 用 activeRoot', () => {
    expect(resolveIdeRefPath('a/b.ts', ['D:/ws/main', 'D:/ws/other'], 'D:/ws/other')).toBe('D:/ws/other/a/b.ts')
    // activeRoot 归一后匹配（反斜杠/尾斜杠形态差异不影响命中）
    expect(resolveIdeRefPath('a/b.ts', ['D:/ws/main', 'D:/ws/other'], 'D:\\ws\\other\\')).toBe('D:\\ws\\other/a/b.ts')
  })

  it('activeRoot 不在 roots 内 → 回退 roots[0]', () => {
    expect(resolveIdeRefPath('a/b.ts', ['D:/ws/main', 'D:/ws/other'], 'D:/ws/gone')).toBe('D:/ws/main/a/b.ts')
    expect(resolveIdeRefPath('a/b.ts', ['D:/ws/main'], null)).toBe('D:/ws/main/a/b.ts')
  })

  it('绝对路径透传：盘符 / Unix 绝对 / UNC', () => {
    expect(resolveIdeRefPath('D:\\ws\\x.ts', ['D:/other'])).toBe('D:\\ws\\x.ts')
    expect(resolveIdeRefPath('C:/ws/x.ts', ['D:/other'])).toBe('C:/ws/x.ts')
    expect(resolveIdeRefPath('/usr/local/x', ['D:/other'])).toBe('/usr/local/x')
    expect(resolveIdeRefPath('\\\\server\\share\\x', ['D:/other'])).toBe('\\\\server\\share\\x')
  })

  it('`./` 前缀去除后解析', () => {
    expect(resolveIdeRefPath('./src/a.ts', ['D:/ws'])).toBe('D:/ws/src/a.ts')
  })

  it('反斜杠相对路径（前导 .\\ 与内嵌 \\；分隔符归一交后续 normalizeIdeRefPath）', () => {
    expect(resolveIdeRefPath('.\\src\\a.ts', ['D:/ws'])).toBe('D:/ws/src\\a.ts')
    expect(resolveIdeRefPath('modules\\模块14\\cui.py', ['D:/ws'])).toBe('D:/ws/modules\\模块14\\cui.py')
    // 归一管线（requestJump 实际消费形态）
    expect(normalizeIdeRefPath(resolveIdeRefPath('.\\src\\a.ts', ['D:/ws']))).toBe('D:/ws/src/a.ts')
  })

  it('roots 为空 → 原样返回（降级不崩）', () => {
    expect(resolveIdeRefPath('src/a.ts', [])).toBe('src/a.ts')
    expect(resolveIdeRefPath('src/a.ts', [], 'D:/ws/main')).toBe('src/a.ts')
  })

  it('空串原样返回', () => {
    expect(resolveIdeRefPath('', ['D:/ws'])).toBe('')
  })
})

describe('resolveIdeRefPath（repoRoot 优先解析 · A2 契约）', () => {
  it('a) repoRoot 优先于 roots[0]', () => {
    expect(resolveIdeRefPath('.trae/documents/x.md', ['C:/Users/x/Data'], null, 'D:/eureka_agent')).toBe(
      'D:/eureka_agent/.trae/documents/x.md'
    )
  })

  it('b) repoRoot 优先于 activeRoot（activeRoot 在 roots 内也被 repoRoot 覆盖）', () => {
    expect(
      resolveIdeRefPath('a/b.ts', ['D:/ws/main', 'D:/ws/other'], 'D:/ws/other', 'D:/repo')
    ).toBe('D:/repo/a/b.ts')
  })

  it('c) 绝对路径 + repoRoot → 仍透传绝对路径（盘符 / Unix / UNC）', () => {
    expect(resolveIdeRefPath('D:\\ws\\x.ts', ['D:/other'], null, 'D:/repo')).toBe('D:\\ws\\x.ts')
    expect(resolveIdeRefPath('C:/ws/x.ts', ['D:/other'], null, 'D:/repo')).toBe('C:/ws/x.ts')
    expect(resolveIdeRefPath('/usr/local/x', ['D:/other'], null, 'D:/repo')).toBe('/usr/local/x')
    expect(resolveIdeRefPath('\\\\server\\share\\x', ['D:/other'], null, 'D:/repo')).toBe('\\\\server\\share\\x')
  })

  it('d) 无 repoRoot（undefined / null / 空串）→ 完全保持旧行为', () => {
    expect(resolveIdeRefPath('src/a.ts', ['D:/ws/main'], null, null)).toBe('D:/ws/main/src/a.ts')
    expect(resolveIdeRefPath('src/a.ts', ['D:/ws/main'], null, undefined)).toBe('D:/ws/main/src/a.ts')
    expect(resolveIdeRefPath('src/a.ts', ['D:/ws/main'], null, '')).toBe('D:/ws/main/src/a.ts')
    expect(resolveIdeRefPath('a/b.ts', ['D:/ws/main', 'D:/ws/other'], 'D:/ws/other', undefined)).toBe(
      'D:/ws/other/a/b.ts'
    )
  })

  it('repoRoot 归一（反斜杠 / 尾斜杠 / 盘符缺斜杠）', () => {
    expect(resolveIdeRefPath('src/a.ts', ['C:/x'], null, 'D:\\eureka_agent\\')).toBe('D:/eureka_agent/src/a.ts')
    expect(resolveIdeRefPath('src/a.ts', ['C:/x'], null, 'd:eureka_agent')).toBe('d:/eureka_agent/src/a.ts')
  })
})

describe('requestJump 相对路径解析接线', () => {
  beforeEach(() => {
    resetIdePanelStoreForTest()
  })

  it('相对路径 ref 按 roots 解析后写入 reveal', () => {
    idePanelStore.addRoot('D:\\eureka_agent')
    idePanelStore.requestJump({ path: 'modules/模块14_崔判官系统/cui_contract.py', source: 'chat_ref' })
    expect(idePanelStore.getState().reveal?.path).toBe('D:/eureka_agent/modules/模块14_崔判官系统/cui_contract.py')
  })

  it('绝对路径 ref 透传（归一形态）', () => {
    idePanelStore.addRoot('D:\\eureka_agent')
    idePanelStore.requestJump({ path: 'D:\\eureka_agent\\x.py', source: 'chat_ref' })
    expect(idePanelStore.getState().reveal?.path).toBe('D:/eureka_agent/x.py')
  })

  it('e) chat_ref: ref.repoRoot 优先解析 + addRoot 使资源树可定位该根', () => {
    idePanelStore.addRoot('C:\\Users\\x\\Data')
    idePanelStore.requestJump({ path: '.trae/documents/x.md', repoRoot: 'D:\\eureka_agent', source: 'chat_ref' })
    expect(idePanelStore.getState().reveal?.path).toBe('D:/eureka_agent/.trae/documents/x.md')
    expect(idePanelStore.getState().roots).toContain('D:/eureka_agent')
  })

  it('WP-A anchor_doc：repoRoot 只解析路径，不 addRoot / 不改写 roots', () => {
    idePanelStore.addRoot('D:/ws/main')
    idePanelStore.requestJump({ path: '.trae/x.md', repoRoot: 'D:\\ws\\main', source: 'anchor_doc' })
    expect(idePanelStore.getState().reveal?.path).toBe('D:/ws/main/.trae/x.md')
    expect(idePanelStore.getState().roots).toEqual(['D:/ws/main'])

    idePanelStore.requestJump({ path: 'D:/ws/main/a.md', repoRoot: 'D:/outside-repo', source: 'anchor_doc' })
    expect(idePanelStore.getState().reveal?.path).toBe('D:/ws/main/a.md')
    expect(idePanelStore.getState().roots, '不得把仓外 repoRoot 加进 roots').toEqual(['D:/ws/main'])
  })

  it('WP-A anchor_doc：目标不在当前根内 → 抛错且不改 roots / reveal / 不 emit', () => {
    idePanelStore.addRoot('D:/ws/main')
    idePanelStore.requestJump({ path: 'D:/ws/main/a.md', source: 'anchor_doc' })
    const afterSuccess = idePanelStore.getState()
    let notifications = 0
    const unsub = idePanelStore.subscribe(() => {
      notifications += 1
    })
    expect(() =>
      idePanelStore.requestJump({ path: 'D:/other/x.md', repoRoot: 'D:/other', source: 'anchor_doc' })
    ).toThrow(/anchor_doc/)
    expect(() =>
      idePanelStore.requestJump({ path: '../escape.md', source: 'anchor_doc' })
    ).toThrow(/anchor_doc/)
    unsub()
    expect(notifications, '失败跳转不得 emit').toBe(0)
    expect(idePanelStore.getState().roots).toEqual(['D:/ws/main'])
    expect(idePanelStore.getState().reveal).toEqual(afterSuccess.reveal)
  })

  it('WP-A anchor_doc：无 roots → 视为仓外失败抛错', () => {
    expect(() => idePanelStore.requestJump({ path: 'D:/ws/a.md', source: 'anchor_doc' })).toThrow(/anchor_doc/)
    expect(idePanelStore.getState().roots).toEqual([])
    expect(idePanelStore.getState().reveal).toBeNull()
  })
})

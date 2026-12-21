/**
 * idePanelStore 纯逻辑测试（S4.5 T14 Batch 3 · 渲染层面板派生态）。
 *
 * 设计书 v2/v2.1 出处：
 * - E6.1 follow 谓词（R8 裁决）：选定 > 主线程 > 第一个；
 *   activeSessions 按 started_at 升序（裁决-4：[0] = 最早动工者）；
 *   E6.4-④ follow 目标失效自动回退默认链。
 * - E6.2/E6.3 验收①⑥：event_id seen-set 去重（重复零重复条目）+ 200ms 批合并
 *   （100 事件/2s 突发 → 批次数上限，无逐帧 state 通知风暴）。
 * - E17：gate 状态按 root 独立消费（多 root 不串台）。
 * - E5.2：jumpToRef store action（面板未开先开 + reveal 记录 nonce 化去重）。
 * - E14：roots 增删。
 *
 * 纯逻辑（store 单例 + useSyncExternalStore 消费面不在此渲染）——jsdom
 * renderer project 直跑。
 */
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import type { IdePanelGateChangeFrame, IdePanelPanelTraceEvent, IdePanelTerminalStreamEvent } from '../types'

import {
  idePanelStore,
  isFileDirty,
  registerDirtySaver,
  resetIdePanelStoreForTest,
  resolveFollowTarget,
  type IdeFollowSession
} from '../idePanelStore'

const trace = (event_id: string, session_id: string, agent: string, ts: string): IdePanelPanelTraceEvent => ({
  kind: 'edit',
  path: `D:/ws/${session_id}.py`,
  agent,
  session_id,
  summary: `${agent} edit`,
  ts,
  event_id
})

const term = (event_id: string, session_id: string, agent: string): IdePanelTerminalStreamEvent => ({
  session_id,
  agent,
  command: 'echo hi',
  stream: 'stdout',
  ts: '2026-09-02T10:00:00Z',
  event_id
})

const ses = (session_id: string, agent: string, started_at: string): IdeFollowSession => ({
  session_id,
  agent,
  started_at
})

describe('resolveFollowTarget（E6.1 谓词：选定 > 主线程 > 第一个）', () => {
  const sessions = [
    ses('ses-a', 'GN-004', '2026-09-02T10:00:03Z'),
    ses('ses-main', 'main', '2026-09-02T10:00:02Z'),
    ses('ses-b', 'Homura', '2026-09-02T10:00:01Z')
  ]

  it('有选定 → 直接追踪该会话', () => {
    expect(resolveFollowTarget('ses-a', sessions)?.session_id).toBe('ses-a')
  })

  it('无选定 + 存在主线程 → 主线程', () => {
    expect(resolveFollowTarget(null, sessions)?.session_id).toBe('ses-main')
  })

  it('无选定 + 无主线程 → 第一个（started_at 升序最早动工者，裁决-4）', () => {
    const noMain = [ses('ses-a', 'GN-004', '2026-09-02T10:00:03Z'), ses('ses-b', 'Homura', '2026-09-02T10:00:01Z')]
    expect(resolveFollowTarget(null, noMain)?.session_id).toBe('ses-b')
  })

  it('E6.4-④ follow 失效回退链：选定会话不在存活集合 → 回退主线程/第一个', () => {
    expect(resolveFollowTarget('ses-gone', sessions)?.session_id).toBe('ses-main')
    const noMain = [ses('ses-a', 'GN-004', '2026-09-02T10:00:03Z'), ses('ses-b', 'Homura', '2026-09-02T10:00:01Z')]
    expect(resolveFollowTarget('ses-gone', noMain)?.session_id).toBe('ses-b')
  })

  it('空集合 → null（无跟随）', () => {
    expect(resolveFollowTarget(null, [])).toBeNull()
    expect(resolveFollowTarget('ses-a', [])).toBeNull()
  })

  it('activeSessions 排序按 started_at 升序（first-seen 代理）', () => {
    const sorted = resolveFollowTarget(null, [...sessions].reverse())
    expect(sorted?.session_id).toBe('ses-main') // 仍取主线程，排序不改变谓词
  })
})

describe('idePanelStore（面板派生态单例）', () => {
  beforeEach(() => {
    vi.useFakeTimers()
    resetIdePanelStoreForTest()
  })

  afterEach(() => {
    vi.useRealTimers()
  })

  it('E14 roots：addRoot/removeRoot/setActiveRoot', () => {
    idePanelStore.addRoot('D:/ws/main')
    idePanelStore.addRoot('D:/ws/external')
    expect(idePanelStore.getState().roots).toEqual(['D:/ws/main', 'D:/ws/external'])
    idePanelStore.removeRoot('D:/ws/main')
    expect(idePanelStore.getState().roots).toEqual(['D:/ws/external'])
    idePanelStore.setActiveRoot('D:/ws/external')
    expect(idePanelStore.getState().activeRoot).toBe('D:/ws/external')
  })

  it('E17 gate：onGateChange 按 root 独立更新（多 root 不串台）', () => {
    const lockedFrame: IdePanelGateChangeFrame = {
      root: 'D:/ws/main',
      locked: true,
      reason: { kind: 'sessions', sessions: [{ session_id: 'ses-1', agent: 'main', status: 'running' }] }
    }
    idePanelStore.onGateChange(lockedFrame)
    idePanelStore.onGateChange({ root: 'D:/ws/external', locked: false, reason: null })
    const gate = idePanelStore.getState().gate
    expect(gate['D:/ws/main']?.locked).toBe(true)
    expect(gate['D:/ws/main']?.reason?.kind).toBe('sessions')
    expect(gate['D:/ws/external']?.locked).toBe(false)
  })

  it('E6.3-① trace event_id 去重：重复投递零重复条目', () => {
    idePanelStore.addTraceEvent(trace('e1', 'ses-1', 'main', '2026-09-02T10:00:00Z'))
    idePanelStore.addTraceEvent(trace('e1', 'ses-1', 'main', '2026-09-02T10:00:00Z'))
    vi.advanceTimersByTime(300)
    expect(idePanelStore.getState().traces).toHaveLength(1)
  })

  it('E6.3-① terminal event_id 去重', () => {
    idePanelStore.addTerminalFrame(term('t1', 'ses-1', 'main'))
    idePanelStore.addTerminalFrame(term('t1', 'ses-1', 'main'))
    vi.advanceTimersByTime(300)
    expect(idePanelStore.getState().terminalFrames).toHaveLength(1)
  })

  it('E6.3-⑥ 批合并：同窗 10 事件 → 1 次 state 通知（非逐帧）', () => {
    let notifications = 0
    const unsub = idePanelStore.subscribe(() => {
      notifications += 1
    })
    for (let i = 0; i < 10; i++) {
      idePanelStore.addTraceEvent(trace(`e-${i}`, 'ses-1', 'main', '2026-09-02T10:00:00Z'))
    }
    vi.advanceTimersByTime(300)
    unsub()
    expect(idePanelStore.getState().traces).toHaveLength(10)
    expect(notifications).toBe(1)
  })

  it('跨窗事件分批通知（窗口间不合并）', () => {
    let notifications = 0
    const unsub = idePanelStore.subscribe(() => {
      notifications += 1
    })
    idePanelStore.addTraceEvent(trace('e-1', 'ses-1', 'main', '2026-09-02T10:00:00Z'))
    vi.advanceTimersByTime(300)
    idePanelStore.addTraceEvent(trace('e-2', 'ses-1', 'main', '2026-09-02T10:00:01Z'))
    vi.advanceTimersByTime(300)
    unsub()
    expect(notifications).toBe(2)
  })

  it('E6.1 follow 派生：无选定 + 双 agent 并行 → 主线程驱动；选定切换跟随', () => {
    idePanelStore.addTraceEvent(trace('e-1', 'ses-main', 'main', '2026-09-02T10:00:02Z'))
    idePanelStore.addTraceEvent(trace('e-2', 'ses-sub', 'GN-004', '2026-09-02T10:00:01Z'))
    vi.advanceTimersByTime(300)
    // 无选定 → 主线程
    expect(idePanelStore.getState().followSessionId).toBe('ses-main')
    // 时间线双 agent 条目均可见（全 agent 流不因 follow 折叠）
    expect(idePanelStore.getState().traces).toHaveLength(2)
    // 选定 GN-004 → 切换跟随
    idePanelStore.setFollowSelection('ses-sub')
    vi.advanceTimersByTime(300)
    expect(idePanelStore.getState().followSessionId).toBe('ses-sub')
  })

  it('E5 requestJump：面板未开 → 先开 + reveal 记录；重复跳转 nonce 递增', () => {
    expect(idePanelStore.getState().open).toBe(false)
    idePanelStore.requestJump({ path: 'D:/ws/main/app.py', line: 10, lineEnd: 20, source: 'chat_ref' })
    const s1 = idePanelStore.getState()
    expect(s1.open).toBe(true)
    expect(s1.reveal?.path).toBe('D:/ws/main/app.py')
    expect(s1.reveal?.line).toBe(10)
    const nonce1 = s1.reveal?.nonce
    idePanelStore.requestJump({ path: 'D:/ws/main/app.py', line: 12, source: 'chat_ref' })
    const s2 = idePanelStore.getState()
    expect(s2.reveal?.line).toBe(12)
    expect((s2.reveal?.nonce ?? 0)).toBeGreaterThan(nonce1 ?? 0)
  })

  it('E5 anchor_doc 分支同链（source 记录；WP-A：目标须在当前 roots 内）', () => {
    idePanelStore.addRoot('D:/ws/main')
    idePanelStore.requestJump({ path: 'D:/ws/main/.anchors/x.json', source: 'anchor_doc' })
    expect(idePanelStore.getState().reveal?.source).toBe('anchor_doc')
  })

  it('WP-A setRoots：整组重建 roots（去重归一 + activeRoot 失效回退 + 无变化零 emit）', () => {
    idePanelStore.setRoots(['D:\\ws\\new', 'D:/ws/new', 'D:/ws/extra/'])
    expect(idePanelStore.getState().roots).toEqual(['D:/ws/new', 'D:/ws/extra'])
    expect(idePanelStore.getState().activeRoot).toBe('D:/ws/new')

    idePanelStore.setActiveRoot('D:/ws/extra')
    let notifications = 0
    const unsub = idePanelStore.subscribe(() => {
      notifications += 1
    })
    idePanelStore.setRoots(['D:/ws/new', 'D:/ws/extra'])
    expect(notifications, '同集合重建不 emit').toBe(0)

    idePanelStore.setRoots(['D:/ws/only'])
    unsub()
    expect(idePanelStore.getState().roots).toEqual(['D:/ws/only'])
    expect(idePanelStore.getState().activeRoot).toBe('D:/ws/only')
  })

  it('E3 publishRef/consumeRefs：面板 → 输入框 chip 暂存与消费清空', () => {
    idePanelStore.publishRef({ path: 'D:/ws/main/app.py', type: 'file', snapshot: { mtime: 1, size: 2, content_hash: 'h' } })
    expect(idePanelStore.getState().pendingRefs).toHaveLength(1)
    const refs = idePanelStore.consumeRefs()
    expect(refs).toHaveLength(1)
    expect(idePanelStore.getState().pendingRefs).toHaveLength(0)
    // 二次消费为空（不重复注入）
    expect(idePanelStore.consumeRefs()).toHaveLength(0)
  })

  it('host 注册面：registerHost/isHostActive（home 工作台无 Dock → 未注册 → ClickableFilePath 降级原行为）', () => {
    expect(idePanelStore.isHostActive()).toBe(false)
    const unsub = idePanelStore.registerHost()
    expect(idePanelStore.isHostActive()).toBe(true)
    unsub()
    expect(idePanelStore.isHostActive()).toBe(false)
  })

  it('setOpen/dock 开关（Dock store 化——折叠态常驻注册不卸载）', () => {
    idePanelStore.setOpen(true)
    expect(idePanelStore.getState().open).toBe(true)
    idePanelStore.setOpen(false)
    expect(idePanelStore.getState().open).toBe(false)
  })

  it('文件视图：openFile/closeFile/setActiveFile', () => {
    idePanelStore.openFile({ path: 'D:/ws/main/app.py', content: 'x', hash: 'h1', mtimeMs: 1, size: 1 })
    idePanelStore.openFile({ path: 'D:/ws/main/b.py', content: 'y', hash: 'h2', mtimeMs: 2, size: 1 })
    expect(idePanelStore.getState().activeFile).toBe('D:/ws/main/b.py')
    idePanelStore.setActiveFile('D:/ws/main/app.py')
    expect(idePanelStore.getState().activeFile).toBe('D:/ws/main/app.py')
    idePanelStore.closeFile('D:/ws/main/app.py')
    expect(idePanelStore.getState().files['D:/ws/main/app.py']).toBeUndefined()
    // 关闭激活文件 → 回退到最后打开的剩余文件
    expect(idePanelStore.getState().activeFile).toBe('D:/ws/main/b.py')
  })

  it('trace 上限截断（长会话防膨胀——LRU 淘汰最旧）', () => {
    for (let i = 0; i < 620; i++) {
      idePanelStore.addTraceEvent(trace(`e-${i}`, 'ses-1', 'main', '2026-09-02T10:00:00Z'))
    }
    vi.advanceTimersByTime(300)
    expect(idePanelStore.getState().traces.length).toBeLessThanOrEqual(500)
    expect(idePanelStore.getState().traces[0].event_id).not.toBe('e-0')
  })
})

describe('renameTreePath（资源树重命名现有条目：路径级重写）', () => {
  beforeEach(() => {
    resetIdePanelStoreForTest()
  })

  afterEach(() => {
    resetIdePanelStoreForTest()
  })

  const open = (path: string): void => {
    idePanelStore.openFile({ path, content: 'x', hash: `h:${path}`, mtimeMs: 1, size: 1 })
  }

  it('目录前缀迁移：files 键/value.path/fileOrder/activeFile 全部随迁，兄弟文件不受影响', () => {
    open('D:/ws/dir/a.ts')
    open('D:/ws/dir/sub/b.ts')
    open('D:/ws/other.ts')
    idePanelStore.setActiveFile('D:/ws/dir/a.ts')

    idePanelStore.renameTreePath('D:/ws/dir', 'D:/ws/newdir')

    const s = idePanelStore.getState()
    const keys = Object.keys(s.files)
    expect(keys).toContain('D:/ws/newdir/a.ts')
    expect(keys).toContain('D:/ws/newdir/sub/b.ts')
    expect(keys).toContain('D:/ws/other.ts')
    expect(keys).not.toContain('D:/ws/dir/a.ts')
    expect(keys).not.toContain('D:/ws/dir/sub/b.ts')
    expect(s.files['D:/ws/newdir/a.ts'].path).toBe('D:/ws/newdir/a.ts')
    expect(s.files['D:/ws/newdir/sub/b.ts'].path).toBe('D:/ws/newdir/sub/b.ts')
    expect(s.files['D:/ws/other.ts'].path, '目录外文件不受影响').toBe('D:/ws/other.ts')
    expect(s.fileOrder, 'fileOrder 对应项替换且顺序保持').toEqual([
      'D:/ws/newdir/a.ts',
      'D:/ws/newdir/sub/b.ts',
      'D:/ws/other.ts'
    ])
    expect(s.activeFile, 'activeFile 迁移到新路径').toBe('D:/ws/newdir/a.ts')
  })

  it('大小写不敏感：小写形态 oldPath 仍命中大写已存路径', () => {
    open('D:/WS/Dir/a.ts')
    idePanelStore.renameTreePath('d:/ws/dir', 'd:/ws/newdir')

    const s = idePanelStore.getState()
    const keys = Object.keys(s.files)
    expect(keys).toContain('d:/ws/newdir/a.ts')
    expect(keys.some((k) => k.toLowerCase() === 'd:/ws/dir/a.ts')).toBe(false)
    expect(s.files['d:/ws/newdir/a.ts'].path).toBe('d:/ws/newdir/a.ts')
    expect(s.activeFile, 'activeFile 随大小写不敏感命中迁移').toBe('d:/ws/newdir/a.ts')
  })

  it('dirtySavers 键迁移：重命名后新路径为脏、旧路径不脏', () => {
    open('D:/ws/dir/a.ts')
    registerDirtySaver('D:/ws/dir/a.ts', async () => true)
    expect(isFileDirty('D:/ws/dir/a.ts')).toBe(true)

    idePanelStore.renameTreePath('D:/ws/dir', 'D:/ws/newdir')

    expect(isFileDirty('D:/ws/newdir/a.ts'), '新路径应为脏').toBe(true)
    expect(isFileDirty('D:/ws/dir/a.ts'), '旧路径应不脏').toBe(false)
  })
})

/**
 * ide-panel IPC handler 测试（S4.5 T13 · E1 载荷校验 + readFile/listTree/saveFile）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C1工作台面板落地.md §2.2/§3.4。
 *
 * 覆盖（E1.3 验收① 非法载荷显式错误码 + E1.4 翻车点① 大文件拒绝）：
 * - readFile：合法 → { content, stat, hash }（hash=MD5）；非法载荷 → INVALID_PAYLOAD；
 *   >2MB → FILE_TOO_LARGE；不存在 → NOT_FOUND；
 * - listTree：目录优先 + 名称升序 + ignore 生效 + depth 限深 + watcher 幂等；
 * - saveFile：落盘 + 返回 MD5；非法载荷 → INVALID_PAYLOAD。
 *
 * 环境注（rolldown-vite 7.3 实测坑，见变更文档 §5 排障记录）：
 * - idePanelIpc.ts 对 WindowService 必须走 '@main/services/WindowService' 别名
 *   import——相对路径 '../../WindowService' 在 vitest 模块图 rebase 时断裂
 *   （调用被测导出即触发 vite:oxc "Unexpected token" 假解析错）；
 * - vi.mock 同样用别名形态（AGENTS.md §4.8 先例）；
 * - chokidar 经 vi.mock 拦截（tests/main.setup.ts 的 node:fs 全局 mock 会污染
 *   chokidar 内部 fs 导入，真 watcher 不进单测——管道语义由 idePanelBridge.test.ts
 *   覆盖）；tmpdir 经 node:os 全局 mock 缺失，用 process.env.TEMP（Windows 形态）。
 */
import { mkdir, mkdtemp, readFile, readdir, rm, stat, writeFile } from 'node:fs/promises'
import { join } from 'node:path'

import { IpcChannel } from '@shared/IpcChannel'
import type { IpcMain, IpcMainInvokeEvent } from 'electron'
import { ipcMain } from 'electron'
import iconv from 'iconv-lite'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@main/services/WindowService', () => ({
  windowService: { getMainWindow: vi.fn(() => null) }
}))

const chokidarMocks = vi.hoisted(() => ({ watchCount: 0 }))

vi.mock('chokidar', () => {
  return {
    default: {
      watch: vi.fn(() => {
        chokidarMocks.watchCount += 1
        const instance = { on: vi.fn(() => instance), close: vi.fn(() => Promise.resolve()) }
        return instance
      })
    }
  }
})

import { md5OfContent } from '../fileFingerprint'
import { gateEvaluator, resetGateStateSource, setGateStateSource } from '../gateState'
import { IDE_PANEL_ERRORS, idePanelService, READ_FILE_MAX_BYTES, registerIdePanelIpc } from '../idePanelIpc'
import { resetBeforeFirstPromptHandlers } from '../sessionBaseline'

type Handler = (event: IpcMainInvokeEvent | null, payload: unknown) => unknown

function getHandler(channel: IpcChannel): Handler {
  const calls = vi.mocked((ipcMain as IpcMain).handle).mock.calls
  const found = [...calls].reverse().find(([ch]) => ch === channel)
  if (!found) throw new Error(`handler 未注册: ${String(channel)}`)
  return found[1] as Handler
}

const fakeEvent = null as unknown as IpcMainInvokeEvent

// tests/main.setup.ts 的 node:os 全局 mock 未提供 tmpdir——用环境变量（Windows TEMP）
const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

/** 注入「无活跃会话」解锁源（E17 生产接线在 EurekaAgentService；测试默认占位为 fail-closed）。 */
function injectUnlockedSource(): void {
  setGateStateSource(() => Promise.resolve({ available: true, sessions: [] }))
}

/** 注入「root 下存在指定状态会话」的锁定源。 */
function injectLockedSource(root: string, status = 'running'): void {
  setGateStateSource(() =>
    Promise.resolve({
      available: true,
      sessions: [{ session_id: 'sess-lock', agent: 'eureka', status, root }]
    })
  )
}

describe('ide-panel IPC handlers（E1 最小集 + 载荷显式错误码）', () => {
  let dir: string

  beforeEach(async () => {
    vi.mocked((ipcMain as IpcMain).handle).mockClear()
    chokidarMocks.watchCount = 0
    idePanelService.unwatchAll()
    injectUnlockedSource()
    registerIdePanelIpc()
    dir = await mkdtemp(join(tmpRoot, 'ide-panel-ipc-'))
  })

  afterEach(async () => {
    idePanelService.unwatchAll()
    resetGateStateSource()
    await rm(dir, { recursive: true, force: true })
  })

  it('readFile 合法载荷 → content + stat + MD5 hash', async () => {
    const file = join(dir, 'ok.txt')
    await writeFile(file, 'hello-panel\n', 'utf-8')
    const result = (await getHandler(IpcChannel.IdePanel_ReadFile)(fakeEvent, { path: file })) as {
      content: string
      stat: { mtimeMs: number; size: number }
      hash: string
    }
    expect(result.content).toBe('hello-panel\n')
    expect(result.stat.size).toBe('hello-panel\n'.length)
    expect(result.stat.mtimeMs).toBeGreaterThan(0)
    expect(result.hash).toBe(md5OfContent('hello-panel\n'))
  })

  it('readFile 非法载荷（缺失/非字符串/null）→ IDE_PANEL_INVALID_PAYLOAD', async () => {
    await expect(getHandler(IpcChannel.IdePanel_ReadFile)(fakeEvent, {})).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
    await expect(getHandler(IpcChannel.IdePanel_ReadFile)(fakeEvent, { path: 123 })).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
    await expect(getHandler(IpcChannel.IdePanel_ReadFile)(fakeEvent, null)).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
  })

  it('readFile E1.4-① >2MB → IDE_PANEL_FILE_TOO_LARGE', async () => {
    const big = join(dir, 'big.txt')
    await writeFile(big, 'x'.repeat(READ_FILE_MAX_BYTES + 1), 'utf-8')
    await expect(getHandler(IpcChannel.IdePanel_ReadFile)(fakeEvent, { path: big })).rejects.toThrow(
      IDE_PANEL_ERRORS.FILE_TOO_LARGE
    )
  })

  it('readFile 文件不存在 → IDE_PANEL_NOT_FOUND', async () => {
    await expect(getHandler(IpcChannel.IdePanel_ReadFile)(fakeEvent, { path: join(dir, 'nope.txt') })).rejects.toThrow(
      IDE_PANEL_ERRORS.NOT_FOUND
    )
  })

  it('listTree 枚举：目录优先 + 名称升序 + ignore + depth + watcher 幂等', async () => {
    await mkdir(join(dir, 'node_modules', 'pkg'), { recursive: true })
    await mkdir(join(dir, 'zeta'), { recursive: true })
    await mkdir(join(dir, 'alpha'), { recursive: true })
    await writeFile(join(dir, 'alpha', 'b.txt'), 'b', 'utf-8')
    await writeFile(join(dir, 'alpha', 'a.txt'), 'a', 'utf-8')
    await writeFile(join(dir, 'root.txt'), 'r', 'utf-8')

    const result = (await getHandler(IpcChannel.IdePanel_ListTree)(fakeEvent, { root: dir, depth: 2 })) as {
      tree: Array<{ name: string; type: string; children?: Array<{ name: string }> }>
    }
    const names = result.tree.map((n) => `${n.type}:${n.name}`)
    expect(names).toEqual(['directory:alpha', 'directory:zeta', 'file:root.txt'])
    expect(names.some((n) => n.includes('node_modules'))).toBe(false)
    const alpha = result.tree[0]
    expect(alpha.children?.map((c) => c.name)).toEqual(['a.txt', 'b.txt'])

    // depth=1 时目录不展开 children
    const shallow = (await getHandler(IpcChannel.IdePanel_ListTree)(fakeEvent, { root: dir, depth: 1 })) as {
      tree: Array<{ name: string; type: string; children?: Array<{ name: string }> }>
    }
    const shallowAlpha = shallow.tree.find((n) => n.name === 'alpha')
    expect(shallowAlpha?.children ?? []).toEqual([])

    // watcher 幂等：同 root 两次 listTree → chokidar.watch 只实例化一次
    expect(chokidarMocks.watchCount).toBe(1)
  })

  it('listTree 非法载荷 → INVALID_PAYLOAD；root 不存在 → NOT_FOUND', async () => {
    await expect(getHandler(IpcChannel.IdePanel_ListTree)(fakeEvent, { root: '' })).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
    await expect(getHandler(IpcChannel.IdePanel_ListTree)(fakeEvent, { root: 'x', depth: 'y' })).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
    await expect(getHandler(IpcChannel.IdePanel_ListTree)(fakeEvent, { root: join(dir, 'ghost') })).rejects.toThrow(
      IDE_PANEL_ERRORS.NOT_FOUND
    )
  })

  it('saveFile 落盘 + 返回 MD5 + 指纹同步（自身写入零伪重建）', async () => {
    const file = join(dir, 'save.txt')
    await writeFile(file, 'before\n', 'utf-8')
    await getHandler(IpcChannel.IdePanel_ReadFile)(fakeEvent, { path: file })

    const result = (await getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, {
      path: file,
      content: 'after-panel\n'
    })) as { hash: string }
    expect(result.hash).toBe(md5OfContent('after-panel\n'))
    expect(await readFile(file, 'utf-8')).toBe('after-panel\n')
    // 指纹同步：saveFile 后闸门指纹一致 → 零重建（chokidar 后续 change 被吸收）
    const r = await idePanelService.guard.maybeRefresh(file)
    expect(r.reloaded).toBe(false)
  })

  it('saveFile 非法载荷 → IDE_PANEL_INVALID_PAYLOAD', async () => {
    await expect(getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, { path: 'x' })).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
    await expect(getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, { path: 'x', content: 42 })).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
  })
})

describe('watcher 宿主不可用降级（f13 T9-A.5 · E1 W4 韧性加固：宿主死 → 降级可读不白屏）', () => {
  // 注入设计（手法5·服务接缝契约 mock）：readFile:292 seedFingerprint / listTree:308
  // watchRoot 内部均经 ensureHost()（idePanelIpc.ts:158-160）——宿主「构建抛错」与
  // 「宿主方法 reject」两形态均经服务方法接缝表面化为 rejection，单一注入点确定性
  // 覆盖。探头 = IPC handler 返回值两态 + degraded 标记；基线 = 改前行为（reject
  // IDE_PANEL_IO_ERROR → 渲染层 tree-empty + EditorEmpty + toast = 白屏路径）。
  // 无窗口常量：mock 同步拒绝，确定性时序，无需标定。
  let dir: string

  beforeEach(async () => {
    vi.mocked((ipcMain as IpcMain).handle).mockClear()
    chokidarMocks.watchCount = 0
    idePanelService.unwatchAll()
    injectUnlockedSource()
    registerIdePanelIpc()
    dir = await mkdtemp(join(tmpRoot, 'ide-panel-degrade-'))
  })

  afterEach(async () => {
    vi.restoreAllMocks()
    idePanelService.unwatchAll()
    resetGateStateSource()
    await rm(dir, { recursive: true, force: true })
  })

  it('readFile：seedFingerprint 宿主失败 → 仍返回内容 + degraded 标记（不 reject 致白）', async () => {
    const file = join(dir, 'degrade.txt')
    await writeFile(file, 'host-dead\n', 'utf-8')
    vi.spyOn(idePanelService, 'seedFingerprint').mockRejectedValueOnce(
      new Error('watcher host dead: utilityProcess exited')
    )
    const result = (await getHandler(IpcChannel.IdePanel_ReadFile)(fakeEvent, { path: file })) as {
      content: string
      stat: { mtimeMs: number; size: number }
      hash: string
      degraded?: { capability: string; reason: string }
    }
    // 降级可读：内容/指纹照常返回（阅读完整性优先于监听增强）
    expect(result.content).toBe('host-dead\n')
    expect(result.hash).toBe(md5OfContent('host-dead\n'))
    expect(result.stat.size).toBe('host-dead\n'.length)
    // 降级显式化（禁静默降级）：能力面 + 原因可供渲染层提示
    expect(result.degraded?.capability).toBe('fingerprint-seed')
    expect(result.degraded?.reason).toContain('watcher host dead')
  })

  it('listTree：watchRoot 宿主失败 → 仍返回目录树 + degraded 标记（不 reject 致白）', async () => {
    await writeFile(join(dir, 'a.txt'), 'a', 'utf-8')
    vi.spyOn(idePanelService, 'watchRoot').mockRejectedValueOnce(
      new Error('watcher host dead: utilityProcess fork failed')
    )
    const result = (await getHandler(IpcChannel.IdePanel_ListTree)(fakeEvent, { root: dir })) as {
      tree: Array<{ name: string; type: string }>
      degraded?: { capability: string; reason: string }
    }
    expect(result.tree.map((n) => `${n.type}:${n.name}`)).toEqual(['file:a.txt'])
    expect(result.degraded?.capability).toBe('watch')
    expect(result.degraded?.reason).toContain('watcher host dead')
  })

  it('reveal：watchRoot 宿主失败 → 仍返回三态结果 + degraded 标记（f13 T9-A.8 · GN-004 O-3 同法加固）', async () => {
    // 注入设计（手法5·服务接缝契约 mock，与 readFile/listTree 降级用例同型）：
    // reveal handler 内 watchRoot(parent) 经 ensureHost()——宿主死表面化为 rejection。
    // 探头 = IPC handler 返回值（status/opened/degraded）；基线 = 改前行为
    // （rejection 逃逸为 IPC 级失败 → 渲染层 toast/保留旧视图 = reveal 整体不可用）。
    // 无窗口常量：mock 同步拒绝，确定性时序，无需标定。
    const file = join(dir, 'reveal-degrade.txt')
    await writeFile(file, 'l1\nl2\n', 'utf-8')
    vi.spyOn(idePanelService, 'watchRoot').mockRejectedValueOnce(
      new Error('watcher host dead: utilityProcess exited')
    )
    const result = (await getHandler(IpcChannel.IdePanel_Reveal)(fakeEvent, { path: file, line: 2 })) as {
      status: string
      opened: boolean
      degraded?: { capability: string; reason: string }
    }
    // 降级可用：reveal 本体语义保留（行定位不受影响），监听能力显式降级
    expect(result.status).toBe('ok')
    expect(result.opened).toBe(true)
    expect(result.degraded?.capability).toBe('watch')
    expect(result.degraded?.reason).toContain('watcher host dead')
  })

  it('reveal：宿主正常时零降级标记（degraded 缺省）——正常路径行为不变', async () => {
    const file = join(dir, 'reveal-ok.txt')
    await writeFile(file, 'fine\n', 'utf-8')
    const result = (await getHandler(IpcChannel.IdePanel_Reveal)(fakeEvent, { path: file, line: 1 })) as {
      status: string
      degraded?: unknown
    }
    expect(result.status).toBe('ok')
    expect(result.degraded).toBeUndefined()
  })

  it('宿主正常时零降级标记（degraded 缺省）——正常路径行为不变', async () => {
    const file = join(dir, 'ok.txt')
    await writeFile(file, 'fine\n', 'utf-8')
    const read = (await getHandler(IpcChannel.IdePanel_ReadFile)(fakeEvent, { path: file })) as {
      degraded?: unknown
    }
    expect(read.degraded).toBeUndefined()
    const list = (await getHandler(IpcChannel.IdePanel_ListTree)(fakeEvent, { root: dir })) as {
      degraded?: unknown
    }
    expect(list.degraded).toBeUndefined()
    // 正常路径 watcher 仍挂载（幂等语义不变）
    expect(chokidarMocks.watchCount).toBe(1)
  })
})

describe('saveFile E17 门控 + baseHash（Batch 2：GateLockedError / HASH_MISMATCH，校验顺序契约）', () => {
  let dir: string

  beforeEach(async () => {
    vi.mocked((ipcMain as IpcMain).handle).mockClear()
    chokidarMocks.watchCount = 0
    idePanelService.unwatchAll()
    injectUnlockedSource()
    registerIdePanelIpc()
    dir = await mkdtemp(join(tmpRoot, 'ide-panel-gate-'))
  })

  afterEach(async () => {
    idePanelService.unwatchAll()
    resetGateStateSource()
    await rm(dir, { recursive: true, force: true })
  })

  it('E17 锁定（含 awaiting_human）→ GATE_LOCKED 且零写盘（磁盘内容不变）', async () => {
    const file = join(dir, 'locked.txt')
    await writeFile(file, 'agent-is-running\n', 'utf-8')
    injectLockedSource(dir.replaceAll('\\', '/'), 'awaiting_human')

    await expect(
      getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, { path: file, content: 'human-edit\n' })
    ).rejects.toThrow(IDE_PANEL_ERRORS.GATE_LOCKED)
    // 零写盘断言：磁盘仍是原内容
    expect(await readFile(file, 'utf-8')).toBe('agent-is-running\n')
  })

  it('校验顺序：GATE_LOCKED 先于 HASH_MISMATCH（锁定且 baseHash 不符 → GATE_LOCKED）', async () => {
    const file = join(dir, 'both.txt')
    await writeFile(file, 'v1\n', 'utf-8')
    injectLockedSource(dir.replaceAll('\\', '/'))
    await expect(
      getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, {
        path: file,
        content: 'v2\n',
        baseHash: md5OfContent('totally-stale\n')
      })
    ).rejects.toThrow(IDE_PANEL_ERRORS.GATE_LOCKED)
    expect(await readFile(file, 'utf-8')).toBe('v1\n')
  })

  it('状态源不可达（fail-closed）→ saveFile 同样拒绝（E17.1 编辑特权默认拒绝）', async () => {
    const file = join(dir, 'fc.txt')
    await writeFile(file, 'v1\n', 'utf-8')
    setGateStateSource(() => Promise.resolve({ available: false, cause: 'test' }))
    await expect(
      getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, { path: file, content: 'v2\n' })
    ).rejects.toThrow(IDE_PANEL_ERRORS.GATE_LOCKED)
    expect(await readFile(file, 'utf-8')).toBe('v1\n')
  })

  it('解锁窗口：baseHash 匹配 → 落盘成功（E7.3 验收②）', async () => {
    const file = join(dir, 'ok.txt')
    await writeFile(file, 'before\n', 'utf-8')
    const read = (await getHandler(IpcChannel.IdePanel_ReadFile)(fakeEvent, { path: file })) as { hash: string }
    const result = (await getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, {
      path: file,
      content: 'after\n',
      baseHash: read.hash
    })) as { hash: string }
    expect(result.hash).toBe(md5OfContent('after\n'))
    expect(await readFile(file, 'utf-8')).toBe('after\n')
  })

  it('baseHash 与磁盘现状不符 → HASH_MISMATCH 拒绝零写盘（E7.4 翻车点③）', async () => {
    const file = join(dir, 'mismatch.txt')
    await writeFile(file, 'disk-truth\n', 'utf-8')
    await expect(
      getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, {
        path: file,
        content: 'human-edit\n',
        baseHash: md5OfContent('stale-view\n')
      })
    ).rejects.toThrow(IDE_PANEL_ERRORS.HASH_MISMATCH)
    expect(await readFile(file, 'utf-8')).toBe('disk-truth\n')
  })

  it('外部路径（不在任何会话工作区）→ 解锁可保存（E14 阅读完整性）', async () => {
    const file = join(dir, 'outside.txt')
    await writeFile(file, 'v1\n', 'utf-8')
    injectLockedSource('D:/other-workspace/root')
    const result = (await getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, {
      path: file,
      content: 'v2\n'
    })) as { hash: string }
    expect(result.hash).toBe(md5OfContent('v2\n'))
  })
})

describe('Batch 2 新增 handler（search/reveal/getGateState/sessionDiff/watchRoots）', () => {
  let dir: string

  beforeEach(async () => {
    vi.mocked((ipcMain as IpcMain).handle).mockClear()
    chokidarMocks.watchCount = 0
    idePanelService.unwatchAll()
    injectUnlockedSource()
    resetBeforeFirstPromptHandlers()
    registerIdePanelIpc()
    dir = await mkdtemp(join(tmpRoot, 'ide-panel-b2-'))
  })

  afterEach(async () => {
    idePanelService.unwatchAll()
    resetGateStateSource()
    resetBeforeFirstPromptHandlers()
    await rm(dir, { recursive: true, force: true })
    await rm(`${dir}-baselines`, { recursive: true, force: true })
  })

  it('search：命中行级 {path,line,text}；root 不存在 → NOT_FOUND；非法载荷 → INVALID_PAYLOAD', async () => {
    await writeFile(join(dir, 'hit.ts'), 'const target = 1\n', 'utf-8')
    const result = (await getHandler(IpcChannel.IdePanel_Search)(fakeEvent, {
      root: dir,
      pattern: 'target'
    })) as { hits: Array<{ path: string; line: number; text: string }>; truncated: boolean }
    expect(result.truncated).toBe(false)
    expect(result.hits).toHaveLength(1)
    expect(result.hits[0].line).toBe(1)
    expect(result.hits[0].text).toContain('target')

    await expect(
      getHandler(IpcChannel.IdePanel_Search)(fakeEvent, { root: join(dir, 'ghost'), pattern: 'x' })
    ).rejects.toThrow(IDE_PANEL_ERRORS.NOT_FOUND)
    await expect(getHandler(IpcChannel.IdePanel_Search)(fakeEvent, { root: dir, pattern: '' })).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
  })

  it('reveal 三态：ok 正常定位 / clamped 行越界 / missing 文件不存在（missing 非 NOT_FOUND 错误）', async () => {
    const file = join(dir, 'reveal.txt')
    await writeFile(file, 'l1\nl2\nl3\n', 'utf-8')

    const ok = (await getHandler(IpcChannel.IdePanel_Reveal)(fakeEvent, { path: file, line: 2 })) as {
      status: string
      opened: boolean
    }
    expect(ok.status).toBe('ok')

    const clamped = (await getHandler(IpcChannel.IdePanel_Reveal)(fakeEvent, { path: file, line: 999 })) as {
      status: string
    }
    expect(clamped.status).toBe('clamped')

    const missing = (await getHandler(IpcChannel.IdePanel_Reveal)(fakeEvent, {
      path: join(dir, 'ghost.txt'),
      line: 1
    })) as { status: string; opened: boolean }
    expect(missing.status).toBe('missing')
    expect(missing.opened).toBe(false)

    await expect(getHandler(IpcChannel.IdePanel_Reveal)(fakeEvent, { path: file, line: 0 })).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
  })

  it('reveal opened 语义：目标不在已 watch root 下 → opened=true（并挂载其父目录）', async () => {
    await mkdir(join(dir, 'inner'), { recursive: true })
    const file = join(dir, 'inner', 'deep.txt')
    await writeFile(file, 'x\n', 'utf-8')
    // dir 未被 watch（无 listTree 调用）
    const r = (await getHandler(IpcChannel.IdePanel_Reveal)(fakeEvent, { path: file, line: 1 })) as {
      status: string
      opened: boolean
    }
    expect(r.status).toBe('ok')
    expect(r.opened).toBe(true)
    expect(idePanelService.listWatchedRoots().length).toBeGreaterThan(0)

    // 已 watch 后再次 reveal → opened=false
    const again = (await getHandler(IpcChannel.IdePanel_Reveal)(fakeEvent, { path: file, line: 1 })) as {
      opened: boolean
    }
    expect(again.opened).toBe(false)
  })

  it('getGateState：锁定 root → {locked:true, reason.kind=sessions}；解锁 → {locked:false, reason:null}', async () => {
    injectLockedSource(dir.replaceAll('\\', '/'), 'running')
    const locked = (await getHandler(IpcChannel.IdePanel_GetGateState)(fakeEvent, { root: dir })) as {
      locked: boolean
      reason: { kind: string; sessions?: Array<{ session_id: string; status: string }> }
    }
    expect(locked.locked).toBe(true)
    expect(locked.reason.kind).toBe('sessions')
    expect(locked.reason.sessions?.[0]).toMatchObject({ session_id: 'sess-lock', status: 'running' })

    injectUnlockedSource()
    const unlocked = (await getHandler(IpcChannel.IdePanel_GetGateState)(fakeEvent, { root: dir })) as {
      locked: boolean
      reason: unknown
    }
    expect(unlocked.locked).toBe(false)
    expect(unlocked.reason).toBeNull()
  })

  it('sessionDiff：基线在 → changed 与磁盘一致；无基线 → NOT_FOUND', async () => {
    await writeFile(join(dir, 'd.txt'), 'v1\n', 'utf-8')
    // 经 hooks 捕获基线（与生产 invoke 前置同路径）；baselines 目录放 root 外
    // 同级目录（生产落 userData——root 外；放 root 内会被基线清单自身污染）
    const { idePanelBaselineWiring, resetBaselinesDir, runBeforeFirstPrompt, setBaselinesDir } = await import(
      '../sessionBaseline'
    )
    setBaselinesDir(`${dir}-baselines`)
    const unwire = idePanelBaselineWiring()
    try {
      await runBeforeFirstPrompt({ sessionId: 'sess-diff-ipc', root: dir })
      // R17 lane S（变更档 20261011_模块8_R17发送入口基线异步化.md）：捕获异步化——
      // 等待后台完成再取 diff（改前 A/B 对照：导出不存在且 hook 已同步完成，跳过——双侧恒绿）
      const r17s = (await import('../sessionBaseline')) as unknown as {
        ensureBaselineCaptured?: (d: string, root: string, sid: string) => Promise<{ ok: boolean }>
      }
      if (typeof r17s.ensureBaselineCaptured === 'function') {
        const outcome = await r17s.ensureBaselineCaptured(`${dir}-baselines`, dir, 'sess-diff-ipc')
        expect(outcome.ok).toBe(true)
      }
      await writeFile(join(dir, 'd.txt'), 'v2-agent\n', 'utf-8')

      const result = (await getHandler(IpcChannel.IdePanel_SessionDiff)(fakeEvent, {
        sessionId: 'sess-diff-ipc'
      })) as { changed: Array<{ path: string; kind: string }>; baselineId: string }
      // W4：baselineId 语义升级 = 快照根回指（内容级 diff 素材读取入口）
      expect(result.baselineId.replaceAll('\\', '/')).toBe(`${dir}-baselines/sess-diff-ipc.snap`.replaceAll('\\', '/'))
      expect(result.changed).toHaveLength(1)
      expect(result.changed[0].kind).toBe('modified')

      await expect(
        getHandler(IpcChannel.IdePanel_SessionDiff)(fakeEvent, { sessionId: 'ghost' })
      ).rejects.toThrow(IDE_PANEL_ERRORS.NOT_FOUND)
    } finally {
      unwire()
      resetBeforeFirstPromptHandlers()
      resetBaselinesDir()
    }
  })

  it('watchRoots/unwatchRoots：幂等对账（watching 全量清单往返）', async () => {
    const sub1 = join(dir, 'w1')
    const sub2 = join(dir, 'w2')
    await mkdir(sub1, { recursive: true })
    await mkdir(sub2, { recursive: true })

    const w1 = (await getHandler(IpcChannel.IdePanel_WatchRoots)(fakeEvent, { roots: [sub1, sub2] })) as {
      watching: string[]
    }
    expect(w1.watching.sort()).toEqual([sub1, sub2].sort())

    // 幂等：重复 watch 同 root → 清单不变、chokidar 不重复实例化
    const w2 = (await getHandler(IpcChannel.IdePanel_WatchRoots)(fakeEvent, { roots: [sub1] })) as {
      watching: string[]
    }
    expect(w2.watching.sort()).toEqual([sub1, sub2].sort())
    expect(chokidarMocks.watchCount).toBe(2)

    const u1 = (await getHandler(IpcChannel.IdePanel_UnwatchRoots)(fakeEvent, { roots: [sub1] })) as {
      watching: string[]
    }
    expect(u1.watching).toEqual([sub2])
    // 未监听条目幂等忽略
    const u2 = (await getHandler(IpcChannel.IdePanel_UnwatchRoots)(fakeEvent, { roots: [sub1] })) as {
      watching: string[]
    }
    expect(u2.watching).toEqual([sub2])

    await expect(getHandler(IpcChannel.IdePanel_WatchRoots)(fakeEvent, { roots: [] })).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
    await expect(
      getHandler(IpcChannel.IdePanel_WatchRoots)(fakeEvent, { roots: [join(dir, 'ghost')] })
    ).rejects.toThrow(IDE_PANEL_ERRORS.NOT_FOUND)
  })

  it('gateEvaluator 与 watchRoots 联动：unwatchAll 清空门控登记', async () => {
    await mkdir(join(dir, 'g1'), { recursive: true })
    await getHandler(IpcChannel.IdePanel_WatchRoots)(fakeEvent, { roots: [join(dir, 'g1')] })
    expect(gateEvaluator.trackedRoots().length).toBe(1)
    idePanelService.unwatchAll()
    expect(gateEvaluator.trackedRoots()).toEqual([])
  })

  // D-B6-E（2026-09-24）：轮询兜底生命周期——watchRoot 挂 startPolling（E17.3 验收③
  // 接线，此前生产零调用），最后一个 root 移除/复位即停（无关注面零周期开销）。
  it('watchRoot → gateEvaluator 轮询启动；unwatchRoots 清空 → 轮询停止', async () => {
    await mkdir(join(dir, 'p1'), { recursive: true })
    await mkdir(join(dir, 'p2'), { recursive: true })
    expect(gateEvaluator.isPolling()).toBe(false)

    await getHandler(IpcChannel.IdePanel_WatchRoots)(fakeEvent, { roots: [join(dir, 'p1'), join(dir, 'p2')] })
    expect(gateEvaluator.isPolling()).toBe(true)

    // 部分移除：仍有 tracked root → 轮询保持
    await getHandler(IpcChannel.IdePanel_UnwatchRoots)(fakeEvent, { roots: [join(dir, 'p1')] })
    expect(gateEvaluator.isPolling()).toBe(true)

    // 最后一个移除 → 停
    await getHandler(IpcChannel.IdePanel_UnwatchRoots)(fakeEvent, { roots: [join(dir, 'p2')] })
    expect(gateEvaluator.isPolling()).toBe(false)
  })
})

// ---------------------------------------------------------------------------
// IDE 面板文件编码鲁棒性（2026-12-05，变更档 20261205_模块0_IDE面板文件编码鲁棒性.md）
// 红先证：读 GBK 得替换串 / 保存破坏原编码 / BOM 丢失——旧实现失败，修复后通过。
// ---------------------------------------------------------------------------
describe('IDE 文件编码鲁棒性（GBK 读 / 存 / BOM）', () => {
  let dir: string

  /** 真实批量脚本形态（ASCII 为主 + 中文）——chardet 整文件样本判 GB18030。 */
  function batchLikeContent(): string {
    const lines: string[] = ['@echo off', 'chcp 936 >nul', 'REM 座签活测一键启动', 'setlocal enabledelayedexpansion']
    for (let i = 0; i < 40; i++) lines.push(`set VAR${i}=D:\\\\eureka_agent\\\\sandbox\\\\probe${i}`)
    lines.push('echo 正在启动 Eureka 座签活测...', 'echo 完成')
    return `${lines.join('\r\n')}\r\n`
  }

  beforeEach(async () => {
    vi.mocked((ipcMain as IpcMain).handle).mockClear()
    chokidarMocks.watchCount = 0
    idePanelService.unwatchAll()
    injectUnlockedSource()
    registerIdePanelIpc()
    dir = await mkdtemp(join(tmpRoot, 'ide-panel-encoding-'))
  })

  afterEach(async () => {
    idePanelService.unwatchAll()
    resetGateStateSource()
    await rm(dir, { recursive: true, force: true })
  })

  it('readFile 读 GBK 夹具 → content 正确 + hash = md5OfContent(归一化文本)', async () => {
    const body = batchLikeContent()
    const file = join(dir, 'launcher.bat')
    await writeFile(file, iconv.encode(body, 'GB18030'))
    const result = (await getHandler(IpcChannel.IdePanel_ReadFile)(fakeEvent, { path: file })) as {
      content: string
      hash: string
    }
    expect(result.content).toBe(body)
    expect(result.content.includes('\uFFFD')).toBe(false)
    expect(result.hash).toBe(md5OfContent(body))
  })

  it('saveFile 保存 GBK 文件 → 磁盘字节仍为 GB18030 且内容正确', async () => {
    const file = join(dir, 'launcher.bat')
    await writeFile(file, iconv.encode(batchLikeContent(), 'GB18030'))
    const newContent = '座签活测一键启动（修改）\r\n第二行内容\r\n'

    const result = (await getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, {
      path: file,
      content: newContent
    })) as { hash: string }
    expect(result.hash).toBe(md5OfContent(newContent))

    const raw = await readFile(file)
    // 保持 GB18030（不是 UTF-8）：按 GB18030 解码得到新内容
    expect(iconv.decode(raw, 'GB18030')).toBe(newContent)
    // 不得写成 UTF-8：按 UTF-8 解码应出现替换符（GBK 中文非法 UTF-8 字节）
    expect(raw.toString('utf-8').includes('\uFFFD')).toBe(true)
    // 无 BOM
    expect([...raw.subarray(0, 3)]).not.toEqual([0xef, 0xbb, 0xbf])
  })

  it('saveFile 保存 UTF-8 BOM 文件 → 保留 BOM', async () => {
    const file = join(dir, 'bom.txt')
    await writeFile(file, Buffer.concat([Buffer.from([0xef, 0xbb, 0xbf]), Buffer.from('初始内容\n', 'utf-8')]))
    const newContent = '座签新内容\n'
    await getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, { path: file, content: newContent })
    const raw = await readFile(file)
    expect([...raw.subarray(0, 3)]).toEqual([0xef, 0xbb, 0xbf])
    expect(raw.subarray(3).toString('utf-8')).toBe(newContent)
  })

  it('saveFile 保存 UTF-8 无 BOM 文件 → 不新增 BOM', async () => {
    const file = join(dir, 'plain.txt')
    await writeFile(file, '初始内容\n', 'utf-8')
    const newContent = '座签新内容\n'
    await getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, { path: file, content: newContent })
    const raw = await readFile(file)
    expect([...raw.subarray(0, 3)]).not.toEqual([0xef, 0xbb, 0xbf])
    expect(raw.toString('utf-8')).toBe(newContent)
  })

  it('saveFile 写新文件 → UTF-8 无 BOM', async () => {
    const file = join(dir, 'brand-new.txt')
    const newContent = '新建文件内容\n'
    await getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, { path: file, content: newContent })
    const raw = await readFile(file)
    expect([...raw.subarray(0, 3)]).not.toEqual([0xef, 0xbb, 0xbf])
    expect(raw.toString('utf-8')).toBe(newContent)
  })

  it('F3 读取有损（含非法字节）的旧文件 → 拒绝保存（IO_ERROR）且磁盘字节不变', async () => {
    // GBK 正文 + 0xFF（GB18030/UTF-8/Big5 均无法干净解码）→ 读取必有损
    const body = iconv.encode(batchLikeContent(), 'GB18030')
    const lossyBytes = Buffer.concat([body, Buffer.from([0xff])])
    const file = join(dir, 'lossy.bin.txt')
    await writeFile(file, lossyBytes)
    const before = await readFile(file)

    await expect(
      getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, { path: file, content: 'new content\n' })
    ).rejects.toThrow(IDE_PANEL_ERRORS.IO_ERROR)

    const after = await readFile(file)
    expect(after.equals(before)).toBe(true) // 零写盘：原字节不丢
  })
})

// ---------------------------------------------------------------------------
// IDE 文件复制/粘贴 handler 接线（2026-12-05 叶 M2：file-copy schema + handler 集成）
// 真实临时目录 + 门控源注入（**不 mock fileCopy**——覆盖 FileCopyError→IdePanelError 真实映射）。
// 通道为字面量 'ide-panel:file-copy'（未进 IpcChannel 枚举），经局部 helper 反向查末次注册。
// ---------------------------------------------------------------------------
describe('IDE 文件复制 handler（ide-panel:file-copy 接线）', () => {
  let dir: string
  let dst: string
  const FILE_COPY_CHANNEL = 'ide-panel:file-copy' as unknown as IpcChannel

  function getFileCopyHandler(): Handler {
    return getHandler(FILE_COPY_CHANNEL)
  }

  beforeEach(async () => {
    vi.mocked((ipcMain as IpcMain).handle).mockClear()
    chokidarMocks.watchCount = 0
    idePanelService.unwatchAll()
    injectUnlockedSource()
    registerIdePanelIpc()
    dir = await mkdtemp(join(tmpRoot, 'ide-panel-filecopy-'))
    dst = join(dir, 'dst')
    await mkdir(dst)
  })

  afterEach(async () => {
    idePanelService.unwatchAll()
    resetGateStateSource()
    await rm(dir, { recursive: true, force: true })
  })

  it('合法 payload → { copied:[{source,dest}] }：目标收敛在 dst 下且真实落盘、内容一致', async () => {
    const file = join(dir, 'a.txt')
    await writeFile(file, 'copy-body', 'utf-8')

    const result = (await getFileCopyHandler()(fakeEvent, { sources: [file], destDir: dst })) as {
      copied: Array<{ source: string; dest: string }>
    }

    expect(result.copied).toHaveLength(1)
    expect(result.copied[0].source).toBe(file)
    const dest = result.copied[0].dest
    expect(dest.startsWith(`${dst}/`)).toBe(true) // 收敛在 dst 之下
    expect((await stat(dest)).isFile()).toBe(true) // 真实存在且为文件
    expect(await readFile(dest, 'utf-8')).toBe('copy-body') // 内容一致
  })

  it('非法 payload（sources:[] / sources:[""] / 缺 destDir）→ INVALID_PAYLOAD', async () => {
    const file = join(dir, 'a.txt')
    await writeFile(file, 'x', 'utf-8')

    await expect(getFileCopyHandler()(fakeEvent, { sources: [], destDir: dst })).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
    await expect(getFileCopyHandler()(fakeEvent, { sources: [''], destDir: dst })).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
    await expect(getFileCopyHandler()(fakeEvent, { sources: [file] })).rejects.toThrow(
      IDE_PANEL_ERRORS.INVALID_PAYLOAD
    )
  })

  it('FileCopyError → IdePanelError 映射：source 不存在 → [IDE_PANEL_NOT_FOUND]', async () => {
    const ghost = join(dir, 'ghost.txt')
    let caught: unknown
    try {
      await getFileCopyHandler()(fakeEvent, { sources: [ghost], destDir: dst })
    } catch (error) {
      caught = error
    }
    expect(caught).toBeInstanceOf(Error)
    expect(String(caught)).toContain(`[${IDE_PANEL_ERRORS.NOT_FOUND}]`)
    // 带 code 的 IdePanelError 形态：message 形如 `[IDE_PANEL_NOT_FOUND] ...`
    expect((caught as { code?: string }).code).toBe(IDE_PANEL_ERRORS.NOT_FOUND)
    expect((caught as Error).message.startsWith(`[${IDE_PANEL_ERRORS.NOT_FOUND}]`)).toBe(true)
  })

  it('门控锁定 → GATE_LOCKED 且零写入', async () => {
    const file = join(dir, 'a.txt')
    await writeFile(file, 'x', 'utf-8')
    injectLockedSource(dst) // root=dst → evaluateForPath(dst) 命中锁域
    const before = await readdir(dst)
    expect(before).toEqual([])

    await expect(getFileCopyHandler()(fakeEvent, { sources: [file], destDir: dst })).rejects.toThrow(
      IDE_PANEL_ERRORS.GATE_LOCKED
    )
    expect(await readdir(dst)).toEqual(before) // 零写入
  })

  it('.strict() 生效：载荷携带额外字段 → INVALID_PAYLOAD', async () => {
    const file = join(dir, 'a.txt')
    await writeFile(file, 'x', 'utf-8')

    await expect(
      getFileCopyHandler()(fakeEvent, { sources: [file], destDir: dst, extra: 1 })
    ).rejects.toThrow(IDE_PANEL_ERRORS.INVALID_PAYLOAD)
  })
})

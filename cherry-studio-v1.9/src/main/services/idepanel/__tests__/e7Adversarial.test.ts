/**
 * E7 面板端幂等对抗用例（S4.5 T14 · Batch 4，设计书 v2 E7.3/E7.4）。
 *
 * 变更文档：.trae/documents/20260903_模块0_T14Batch4对抗与三重闸门.md。
 *
 * 定位（与 Batch 2 功能测试的差异化——对抗视角，非正向重复）：
 * - idePanelIpc.test.ts 已测单点功能（单状态锁定/baseHash 单值不符）；本文件按
 *   E7.3 验收①②④组织**对抗矩阵**：
 *   A 组 锁全路径拒——非终态状态全枚举 × IPC 直调（绕过 UI readOnly 防线）×
 *      零写盘字节级断言；含「正确 baseHash 试图绕过闸门 2」「payload 校验先于
 *      门控」双注入路径对抗；锁域不串门（多 root 并存不过宽）；
 *   B 组 baseHash 闸门——解锁窗磁盘被外部编辑器改写后：旧 baseHash →
 *      HASH_MISMATCH 拒绝且磁盘保留外部内容（E7.4 翻车点：不静默覆盖）；
 *      缺省（不带 baseHash）→ 直写兼容（T13 契约缺省）；重读新 hash → 正常落盘；
 *   C 组 重放零副作用——整段核事件序列原样重放（SSE 重放/tap 重连形态）→
 *      聚合器 emit 零新增（主进程零重复动作）；fs 帧短窗重放吸收；重放不污染
 *      bashCommands 记忆。
 *
 * 环境怪癖（AGENTS.md §4.8/§4.9 + T13 §5.1）：vi.mock 用 alias；chokidar 拦截；
 * tmpdir 经 process.env.TEMP（node:os 全局 mock 缺失）。
 */
import { IpcChannel } from '@shared/IpcChannel'
import { mkdtemp, readFile, rm, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import type { IpcMain, IpcMainInvokeEvent } from 'electron'
import { ipcMain } from 'electron'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

vi.mock('@main/services/WindowService', () => ({
  windowService: { getMainWindow: vi.fn(() => null) }
}))

vi.mock('chokidar', () => {
  const instance = { on: vi.fn(() => instance), close: vi.fn(() => Promise.resolve()) }
  return { default: { watch: vi.fn(() => instance) } }
})

import { IDE_PANEL_ERRORS, idePanelService, registerIdePanelIpc } from '../idePanelIpc'
import { md5OfContent } from '../fileFingerprint'
import { TraceAggregator, type KernelEventLike } from '../traceAggregator'
import { resetGateStateSource, setGateStateSource } from '../gateState'

type Handler = (event: IpcMainInvokeEvent | null, payload: unknown) => unknown

function getHandler(channel: IpcChannel): Handler {
  const calls = vi.mocked((ipcMain as IpcMain).handle).mock.calls
  const found = [...calls].reverse().find(([ch]) => ch === channel)
  if (!found) throw new Error(`handler 未注册: ${String(channel)}`)
  return found[1] as Handler
}

const fakeEvent = null as unknown as IpcMainInvokeEvent
const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

const saveFile = (payload: unknown) => getHandler(IpcChannel.IdePanel_SaveFile)(fakeEvent, payload)

describe('E7-A 锁全路径拒（E7.3 验收①：锁定窗口 saveFile 全拒含 IPC 直调绕过 UI 对抗）', () => {
  let dir: string

  beforeEach(async () => {
    vi.mocked((ipcMain as IpcMain).handle).mockClear()
    idePanelService.unwatchAll()
    registerIdePanelIpc()
    dir = await mkdtemp(join(tmpRoot, 'e7-adv-'))
    await writeFile(join(dir, 'target.txt'), 'original-disk-content\n', 'utf-8')
  })

  afterEach(async () => {
    idePanelService.unwatchAll()
    resetGateStateSource()
    await rm(dir, { recursive: true, force: true })
  })

  it('A1 非终态状态全枚举 × IPC 直调 → GATE_LOCKED 且磁盘字节不变（零写盘）', async () => {
    const file = join(dir, 'target.txt')
    // 对抗点：谓词消费「快照非空」而非 status 值白名单——任一非终态状态（含
    // 未知新状态串）都必须锁。若未来改为白名单判定，未知状态将 fail-open，此锚红。
    const statuses = ['running', 'awaiting_human', 'blocked', 'governance_pending', 'some-future-unknown-status']
    for (const status of statuses) {
      setGateStateSource(() =>
        Promise.resolve({
          available: true,
          sessions: [{ session_id: `ses-${status}`, agent: 'eureka', status, root: dir }]
        })
      )
      // IPC 直调 = 绕过渲染层 readOnly 防线的对抗路径（恶意/异常客户端形态）
      await expect(saveFile({ path: file, content: 'attacker-write\n' })).rejects.toThrow(IDE_PANEL_ERRORS.GATE_LOCKED)
      const onDisk = await readFile(file, 'utf-8')
      expect(onDisk).toBe('original-disk-content\n')
    }
  })

  it('A2 锁定 + baseHash 为磁盘真值（绕过闸门 2 对抗）→ 仍 GATE_LOCKED（闸门 1 优先）', async () => {
    const file = join(dir, 'target.txt')
    const truthHash = md5OfContent('original-disk-content\n')
    setGateStateSource(() =>
      Promise.resolve({
        available: true,
        sessions: [{ session_id: 'ses-lock', agent: 'eureka', status: 'awaiting_human', root: dir }]
      })
    )
    // 攻击面：携带与磁盘一致的 baseHash 通过闸门 2——但闸门 1（E17）在顺序契约
    // 上先于 baseHash，锁定语义不被「合法 hash」稀释
    await expect(saveFile({ path: file, content: 'attack\n', baseHash: truthHash })).rejects.toThrow(
      IDE_PANEL_ERRORS.GATE_LOCKED
    )
    expect(await readFile(file, 'utf-8')).toBe('original-disk-content\n')
  })

  it('A3 顺序契约最前端：锁定窗口 + 非法载荷 → INVALID_PAYLOAD 先于 GATE_LOCKED', async () => {
    setGateStateSource(() =>
      Promise.resolve({
        available: true,
        sessions: [{ session_id: 'ses-lock', agent: 'eureka', status: 'running', root: dir }]
      })
    )
    // payload 校验在双闸门之前（契约顺序 payload → GATE_LOCKED → HASH_MISMATCH）：
    // 非法载荷在锁定窗口同样以 INVALID_PAYLOAD 显式拒绝，而非笼统锁定错误
    await expect(saveFile({ path: '' })).rejects.toThrow(IDE_PANEL_ERRORS.INVALID_PAYLOAD)
    await expect(saveFile({ content: 'x' })).rejects.toThrow(IDE_PANEL_ERRORS.INVALID_PAYLOAD)
  })

  it('A4 锁域不串门：会话 root 拒 + 外部 root 同测试窗口内成功（锁不过宽）', async () => {
    const sessionFile = join(dir, 'target.txt')
    const externalDir = await mkdtemp(join(tmpRoot, 'e7-adv-ext-'))
    const externalFile = join(externalDir, 'free.txt')
    await writeFile(externalFile, 'free-content\n', 'utf-8')
    try {
      setGateStateSource(() =>
        Promise.resolve({
          available: true,
          sessions: [{ session_id: 'ses-a', agent: 'eureka', status: 'running', root: dir }]
        })
      )
      await expect(saveFile({ path: sessionFile, content: 'nope\n' })).rejects.toThrow(IDE_PANEL_ERRORS.GATE_LOCKED)
      // E14：外部目录不在任何会话工作区 → 恒可编辑（锁谓词作用域=root）
      const result = (await saveFile({ path: externalFile, content: 'human-edit\n' })) as { hash: string }
      expect(result.hash).toBe(md5OfContent('human-edit\n'))
      expect(await readFile(externalFile, 'utf-8')).toBe('human-edit\n')
      // 会话 root 内容未被波及
      expect(await readFile(sessionFile, 'utf-8')).toBe('original-disk-content\n')
    } finally {
      await rm(externalDir, { recursive: true, force: true })
    }
  })

  it('A5 gate 源抛异常 → fail-closed 同样 GATE_LOCKED 零写盘（绝不 fail-open）', async () => {
    const file = join(dir, 'target.txt')
    setGateStateSource(() => {
      throw new Error('registry exploded')
    })
    await expect(saveFile({ path: file, content: 'attack\n' })).rejects.toThrow(IDE_PANEL_ERRORS.GATE_LOCKED)
    expect(await readFile(file, 'utf-8')).toBe('original-disk-content\n')
  })
})

describe('E7-B baseHash 闸门（E7.4 翻车点③：磁盘已变 → 显式拒绝静默覆盖）', () => {
  let dir: string
  let file: string

  beforeEach(async () => {
    vi.mocked((ipcMain as IpcMain).handle).mockClear()
    idePanelService.unwatchAll()
    registerIdePanelIpc()
    setGateStateSource(() => Promise.resolve({ available: true, sessions: [] }))
    dir = await mkdtemp(join(tmpRoot, 'e7-hash-'))
    file = join(dir, 'doc.txt')
    await writeFile(file, 'panel-loaded-content\n', 'utf-8')
  })

  afterEach(async () => {
    idePanelService.unwatchAll()
    resetGateStateSource()
    await rm(dir, { recursive: true, force: true })
  })

  it('B1 解锁窗磁盘被外部编辑器改写 + 旧 baseHash → HASH_MISMATCH 且磁盘保留外部内容（零覆盖）', async () => {
    const staleHash = md5OfContent('panel-loaded-content\n')
    // 面板打开后、保存前，人类第二个编辑器改写磁盘（E7.4 翻车点场景）
    await writeFile(file, 'external-editor-content\n', 'utf-8')
    await expect(saveFile({ path: file, content: 'panel-buffer\n', baseHash: staleHash })).rejects.toThrow(
      IDE_PANEL_ERRORS.HASH_MISMATCH
    )
    // 显式拒绝 ≠ 静默覆盖：磁盘保留外部编辑器内容
    expect(await readFile(file, 'utf-8')).toBe('external-editor-content\n')
  })

  it('B2 同场景缺省（不带 baseHash）→ 直写成功（T13 契约缺省兼容）+ 返回新内容 MD5', async () => {
    await writeFile(file, 'external-editor-content\n', 'utf-8')
    const result = (await saveFile({ path: file, content: 'panel-buffer\n' })) as { hash: string }
    expect(result.hash).toBe(md5OfContent('panel-buffer\n'))
    expect(await readFile(file, 'utf-8')).toBe('panel-buffer\n')
  })

  it('B3 重读后保存（baseHash = 磁盘新内容 hash）→ 正常落盘（E7.3 验收② hash 正确）', async () => {
    await writeFile(file, 'external-editor-content\n', 'utf-8')
    const freshHash = md5OfContent('external-editor-content\n')
    const result = (await saveFile({ path: file, content: 'human-merged\n', baseHash: freshHash })) as { hash: string }
    expect(result.hash).toBe(md5OfContent('human-merged\n'))
    expect(await readFile(file, 'utf-8')).toBe('human-merged\n')
  })

  it('B4 保存目标已被删除（外部 unlink）→ NOT_FOUND（不误报 HASH_MISMATCH）', async () => {
    const staleHash = md5OfContent('panel-loaded-content\n')
    await rm(file, { force: true })
    await expect(saveFile({ path: file, content: 'buffer\n', baseHash: staleHash })).rejects.toThrow(
      IDE_PANEL_ERRORS.NOT_FOUND
    )
  })
})

describe('E7-C 重放零副作用（E7.3 验收④：重复事件零重复副作用——主进程聚合器面）', () => {
  function makeAggregator() {
    const trace: Array<{ event_id: string; kind: string }> = []
    const terminal: Array<{ event_id: string }> = []
    const aggregator = new TraceAggregator({
      subscribeKernelEvents: () => () => undefined,
      emitTrace: (ev) => trace.push({ event_id: ev.event_id, kind: ev.kind }),
      emitTerminal: (ev) => terminal.push({ event_id: ev.event_id }),
      resolveAgent: () => 'eureka',
      now: () => '2026-09-03T00:00:00.000Z',
      newEventId: () => 'evt_fs'
    })
    return { aggregator, trace, terminal }
  }

  /** 固定核 id 的整段工具事件序列（SSE 重放形态：同 id 原样重投）。 */
  const segment = (): KernelEventLike[] => [
    {
      id: 'k-call-1',
      type: 'session.next.tool.called',
      data: { callID: 'c1', tool: 'bash', input: { command: 'pytest -q' } },
      sessionID: 'ses-main'
    },
    {
      id: 'k-succ-1',
      type: 'session.next.tool.success',
      data: { callID: 'c1', tool: 'bash', result: 'ok' },
      sessionID: 'ses-main'
    },
    {
      id: 'k-edit-1',
      type: 'session.next.tool.success',
      data: { callID: 'c2', tool: 'edit', input: { filePath: 'D:/ws/app.py' } },
      sessionID: 'ses-main'
    }
  ]

  it('C1 整段序列原样重放两遍 → emit 计数零新增（trace/terminal 双面）', () => {
    const { aggregator, trace, terminal } = makeAggregator()
    for (const ev of segment()) aggregator.handleKernelEvent(ev)
    const traceAfterFirst = trace.length
    const terminalAfterFirst = terminal.length
    expect(traceAfterFirst).toBe(2) // bash trace + edit trace
    // obs⑩ Fix-1 必然连带（变更档 Guardrail ⑥ 论证）：success 携带 result:'ok' →
    // 开始帧 + chunk 帧 + 结束帧 = 3（原 2 钉住的是 result 被无视的缺陷形态）
    expect(terminalAfterFirst).toBe(3)

    // 重放：同 id 整段再投两遍（SSE 重连重放/tap 双投递形态）——零新增副作用
    for (const ev of [...segment(), ...segment()]) aggregator.handleKernelEvent(ev)
    expect(trace).toHaveLength(traceAfterFirst)
    expect(terminal).toHaveLength(terminalAfterFirst)
  })

  it('C2 fs 帧同 path+kind 短窗重放 → 单条 fs trace（零重复动作）', async () => {
    const { aggregator, trace } = makeAggregator()
    aggregator.onFsFrame({ root: 'D:/ws', path: 'D:/ws/app.py', kind: 'change' })
    aggregator.onFsFrame({ root: 'D:/ws', path: 'D:/ws/app.py', kind: 'change' })
    aggregator.onFsFrame({ root: 'D:/ws', path: 'D:/ws/app.py', kind: 'change' })
    const fsCount = trace.filter((t) => t.kind === 'fs').length
    expect(fsCount).toBe(1)
    // 跨窗（>200ms）后新帧恢复投递——幂等窗不吞真事件
    await new Promise((r) => setTimeout(r, 250))
    aggregator.onFsFrame({ root: 'D:/ws', path: 'D:/ws/app.py', kind: 'change' })
    expect(trace.filter((t) => t.kind === 'fs').length).toBe(2)
  })

  it('C3 重放 called 事件不污染 bashCommands 记忆（重放后 success 仍回查到命令）', () => {
    const { aggregator, terminal } = makeAggregator()
    const [called, success] = segment()
    // 重放 called 三次（幂等吸收）后，success 事件仍能回查 command 并正常收口
    aggregator.handleKernelEvent(called)
    aggregator.handleKernelEvent(called)
    aggregator.handleKernelEvent(called)
    aggregator.handleKernelEvent(success)
    // 开始帧 + chunk 帧 + 结束帧（obs⑩ Fix-1：result:'ok' → chunk 帧在场），
    // 命令均正确回显；event_id 前缀断言覆盖 chunk 后缀形态（term:k-succ-1#c0）
    expect(terminal).toHaveLength(3)
    expect(terminal.every((f) => f.event_id.startsWith('term:'))).toBe(true)
  })
})

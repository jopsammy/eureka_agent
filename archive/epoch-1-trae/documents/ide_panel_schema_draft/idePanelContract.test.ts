/**
 * ide_panel 契约测试骨架（S4.5 T14 前置 · 双源防漂移闸门的执行载体）
 *
 * ⚠️ STAGED 状态：本文件暂存于 .trae/documents/ide_panel_schema_draft/，
 * 不在 cherry vitest include 树内（不入主测试树）。[V] 人类批准 + s0601
 * 流程走完后，随 public/schema/ide_panel/ 1.0.0 落盘迁入 cherry 主测试树
 * （建议 src/main/services/idepanel/__tests__/idePanelContract.test.ts，
 * 迁移点见文件尾「落地批迁移清单」注释）。
 *
 * 双源防漂移机制（schema 落位裁决 §3.2）：
 *   权威 = public/schema/ide_panel/*.schema.json（ajv 编译校验）
 *   投影 = packages/shared/agents/types.ts 的 IdePanel* 类型（编译期）
 *   本测试 = 两侧锁一致：TS 侧构造合法样例 → ajv 必须通过；
 *            构造非法样例 → ajv 必须拒绝（双向断言）。
 *
 * 依赖登记：ajv 不在 cherry 依赖树（package.json 无 ajv；zod ^4.1.5 在）——
 * 落地批 devDependency 新增 ajv ^8（提案文档 §2.8）。本骨架按 ajv v8 API 编写。
 *
 * 契约版本：ide_panel 1.0.0（草案 2026-09-02，设计书 v2/v2.1 冻结稿语义）。
 */
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { isAbsolute, join } from 'node:path'
import { describe, expect, it } from 'vitest'
import Ajv, { type ValidateFunction } from 'ajv'

import type {
  IdePanelFileStat,
  IdePanelFsEventFrame,
  IdePanelListTreeResult,
  IdePanelReadFileResult,
  IdePanelSaveFileResult,
  IdePanelTreeNode
} from '../../../../cherry-studio-v1.9/packages/shared/agents/types'

// ---- T14 新增类型的投影样例区（staged 本地声明；落地批改为 import from '@shared/agents'） ----
/** 投影自 public/schema/ide_panel/types.schema.json LockReason（推导项，见提案文档 §2.4）。 */
type LockReason =
  | { kind: 'sessions'; sessions: Array<{ session_id: string; agent: string; status: string }> }
  | { kind: 'source_unavailable' }

/** 投影自 types.schema.json SearchHit（推导项）。 */
interface SearchHit {
  path: string
  line: number
  text: string
}

/** 投影自 types.schema.json PanelTraceEvent（设计书 E6.2 原样）。 */
interface PanelTraceEvent {
  kind: 'edit' | 'write' | 'bash' | 'fs'
  path?: string
  agent: string
  session_id: string
  summary: string
  exit_code?: number
  ts: string
  event_id: string
}

/** 投影自 types.schema.json TerminalStreamEvent（E6.2 原样 + 三态互斥）。 */
interface TerminalStreamEvent {
  session_id: string
  agent: string
  command: string
  chunk?: string
  stream: 'stdout' | 'stderr'
  exit_code?: number
  ts: string
  event_id: string
}

// ---- schema 目录解析（T14 落地后默认指向 public/schema/ide_panel；staged 阶段经 env 指向 draft 目录） ----
const SCHEMA_DIR = process.env.IDE_PANEL_SCHEMA_DIR
  ? isAbsolute(process.env.IDE_PANEL_SCHEMA_DIR)
    ? process.env.IDE_PANEL_SCHEMA_DIR
    : join(process.cwd(), process.env.IDE_PANEL_SCHEMA_DIR)
  : fileURLToPath(new URL('../../../../public/schema/ide_panel/', import.meta.url))

const ajv = new Ajv({ allErrors: true, strict: false })

function loadSchema(file: string): Record<string, unknown> {
  return JSON.parse(readFileSync(join(SCHEMA_DIR, file), 'utf-8'))
}

// 编译顺序：types 先注册（ipc/frames 跨文件 $ref 依赖其 $id）
ajv.addSchema(loadSchema('types.schema.json'))
const ipcValidate: ValidateFunction = ajv.compile(loadSchema('ipc.schema.json'))
const framesValidate: ValidateFunction = ajv.compile(loadSchema('frames.schema.json'))

/** 合法载荷：ajv 必须通过。 */
function expectValid(v: ValidateFunction, payload: unknown): void {
  const ok = v(payload)
  const errors = (v.errors ?? []).map((e) => `${e.instancePath} ${e.message}`).join('; ')
  expect(ok, `expected VALID, ajv errors: ${errors}`).toBe(true)
}

/** 非法载荷：ajv 必须拒绝（双向断言的拒绝侧——zod 侧拒绝由 main 既有单测覆盖，本测试锁 ajv 权威侧）。 */
function expectInvalid(v: ValidateFunction, payload: unknown): void {
  const ok = v(payload)
  expect(ok, `expected INVALID but passed: ${JSON.stringify(payload)}`).toBe(false)
}

// ======== 合法样例区（TS 侧构造，字段与 shared 投影类型对齐） ========

const fileStat: IdePanelFileStat = { mtimeMs: 1783267200000.123, size: 1024 }
const readFileResult: IdePanelReadFileResult = {
  content: 'print("hello")\n',
  stat: fileStat,
  hash: 'd41d8cd98f00b204e9800998ecf8427e'
}
const treeNode: IdePanelTreeNode = {
  path: 'D:/ws/proj/src',
  name: 'src',
  type: 'directory',
  children: [{ path: 'D:/ws/proj/src/main.ts', name: 'main.ts', type: 'file' }]
}
const listTreeResult: IdePanelListTreeResult = { tree: [treeNode] }
const saveFileResult: IdePanelSaveFileResult = { hash: '900150983cd24fb0d6963f7d28e17f72' }
const lockReasonSessions: LockReason = {
  kind: 'sessions',
  sessions: [{ session_id: 'sess-001', agent: '主线程', status: 'running' }]
}
const searchHit: SearchHit = { path: 'D:/ws/proj/src/main.ts', line: 10, text: 'const answer = 42' }

const invokeCases: Array<{ name: string; envelope: unknown }> = [
  {
    name: 'readFile 请求+响应',
    envelope: { channel: 'ide-panel:read-file', payload: { path: 'D:/ws/proj/src/main.ts' }, result: readFileResult }
  },
  {
    name: 'listTree 请求+响应（depth 边界 1..8 内）',
    envelope: { channel: 'ide-panel:list-tree', payload: { root: 'D:/ws/proj', depth: 3 }, result: listTreeResult }
  },
  {
    name: 'saveFile 请求+响应（无 baseHash——T13 兼容形态）',
    envelope: { channel: 'ide-panel:save-file', payload: { path: 'D:/ws/proj/a.txt', content: 'x' }, result: saveFileResult }
  },
  {
    name: 'saveFile 请求带 baseHash（E7 面板侧 write-if-unchanged 承载，勘察结论③）',
    envelope: {
      channel: 'ide-panel:save-file',
      payload: { path: 'D:/ws/proj/a.txt', content: 'x', baseHash: 'd41d8cd98f00b204e9800998ecf8427e' },
      result: saveFileResult
    }
  },
  {
    name: 'search 请求+响应（truncated 标注）',
    envelope: {
      channel: 'ide-panel:search',
      payload: { root: 'D:/ws/proj', pattern: 'answer', opts: { glob: '*.ts', maxHits: 500 } },
      result: { hits: [searchHit], truncated: false }
    }
  },
  {
    name: 'reveal 请求+响应（三态 ok）',
    envelope: {
      channel: 'ide-panel:reveal',
      payload: { path: 'D:/ws/proj/src/main.ts', line: 10, lineEnd: 20 },
      result: { status: 'ok', opened: false }
    }
  },
  {
    name: 'reveal 响应 clamped / missing 亦合法（E5.1 降级态为响应非错误）',
    envelope: {
      channel: 'ide-panel:reveal',
      payload: { path: 'D:/ws/proj/src/gone.ts', line: 1 },
      result: { status: 'missing', opened: true }
    }
  },
  {
    name: 'getGateState 请求+响应（locked + sessions 形 LockReason）',
    envelope: {
      channel: 'ide-panel:get-gate-state',
      payload: { root: 'D:/ws/proj' },
      result: { locked: true, reason: lockReasonSessions }
    }
  },
  {
    name: 'getGateState 响应 fail-closed 形（source_unavailable → locked=true，E17.1）',
    envelope: {
      channel: 'ide-panel:get-gate-state',
      payload: { root: 'D:/ws/proj' },
      result: { locked: true, reason: { kind: 'source_unavailable' } }
    }
  },
  {
    name: 'getGateState 响应解锁（reason=null）',
    envelope: {
      channel: 'ide-panel:get-gate-state',
      payload: { root: 'D:/ws/proj' },
      result: { locked: false, reason: null }
    }
  },
  {
    name: 'sessionDiff 请求+响应（changed[].kind 三值之 modified/added）',
    envelope: {
      channel: 'ide-panel:session-diff',
      payload: { sessionId: 'sess-001' },
      result: {
        changed: [
          { path: 'D:/ws/proj/a.py', kind: 'modified' },
          { path: 'D:/ws/proj/b.py', kind: 'added' }
        ],
        baselineId: 'baseline-sess-001'
      }
    }
  },
  {
    name: 'watchRoots 请求+响应（幂等对账视图）',
    envelope: {
      channel: 'ide-panel:watch-roots',
      payload: { roots: ['D:/ws/proj'] },
      result: { watching: ['D:/ws/proj'] }
    }
  },
  {
    name: 'unwatchRoots 请求+响应',
    envelope: {
      channel: 'ide-panel:unwatch-roots',
      payload: { roots: ['D:/ws/proj'] },
      result: { watching: [] }
    }
  }
]

const frameCases: Array<{ name: string; frame: unknown }> = [
  {
    name: 'fs-event change 帧（content+hash 同现——T13 emit 约定）',
    frame: {
      root: 'D:/ws/proj',
      path: 'D:/ws/proj/a.txt',
      kind: 'change',
      content: 'new content',
      hash: '900150983cd24fb0d6963f7d28e17f72'
    } satisfies IdePanelFsEventFrame
  },
  { name: 'fs-event unlink 帧（无内容透传）', frame: { root: 'D:/ws/proj', path: 'D:/ws/proj/b.txt', kind: 'unlink' } },
  { name: 'fs-event add 帧可不带 content（仅指纹变化才附带）', frame: { root: 'D:/ws/proj', path: 'D:/ws/proj/c.txt', kind: 'add' } },
  { name: 'gate-change 锁定帧', frame: { root: 'D:/ws/proj', locked: true, reason: lockReasonSessions } },
  { name: 'gate-change 解锁帧（reason=null）', frame: { root: 'D:/ws/proj', locked: false, reason: null } },
  {
    name: 'trace-event（E6.2 原样字段）',
    frame: {
      kind: 'write',
      path: 'D:/ws/proj/a.txt',
      agent: '主线程',
      session_id: 'sess-001',
      summary: '写入 a.txt',
      ts: '2026-09-02T05:00:00.000Z',
      event_id: 'ev-001'
    } satisfies PanelTraceEvent
  },
  { name: 'trace-event bash 带 exit_code', frame: { kind: 'bash', agent: '主线程', session_id: 'sess-001', summary: 'rg 搜索完成', exit_code: 0, ts: '2026-09-02T05:00:01.000Z', event_id: 'ev-002' } },
  {
    name: 'terminal-event 命令开始帧（无 chunk 无 exit_code）',
    frame: {
      session_id: 'sess-001',
      agent: '主线程',
      command: 'rg -n answer .',
      stream: 'stdout',
      ts: '2026-09-02T05:00:00.000Z',
      event_id: 'te-001'
    } satisfies TerminalStreamEvent
  },
  {
    name: 'terminal-event 输出增量帧（带 chunk 无 exit_code）',
    frame: {
      session_id: 'sess-001',
      agent: '主线程',
      command: 'rg -n answer .',
      chunk: 'main.ts:10:const answer = 42\n',
      stream: 'stdout',
      ts: '2026-09-02T05:00:00.500Z',
      event_id: 'te-002'
    } satisfies TerminalStreamEvent
  },
  {
    name: 'terminal-event 结束帧（带 exit_code 无 chunk）',
    frame: {
      session_id: 'sess-001',
      agent: '主线程',
      command: 'rg -n answer .',
      stream: 'stderr',
      exit_code: 0,
      ts: '2026-09-02T05:00:01.000Z',
      event_id: 'te-003'
    } satisfies TerminalStreamEvent
  }
]

// ======== 契约测试：合法载荷 ajv 通过 ========

describe('ide_panel 契约 1.0.0 —— invoke 信封（合法载荷 ajv 必须通过）', () => {
  for (const c of invokeCases) {
    it(`invoke: ${c.name}`, () => expectValid(ipcValidate, c.envelope))
  }
})

describe('ide_panel 契约 1.0.0 —— 推送帧（合法载荷 ajv 必须通过）', () => {
  for (const c of frameCases) {
    it(`frame: ${c.name}`, () => expectValid(framesValidate, c.frame))
  }
})

// ======== 契约测试：非法载荷 ajv 拒绝（双向断言拒绝侧） ========

describe('ide_panel 契约 1.0.0 —— invoke 载荷（非法载荷 ajv 必须拒绝）', () => {
  it('readFile: path 空串（minLength 1）', () =>
    expectInvalid(ipcValidate, { channel: 'ide-panel:read-file', payload: { path: '' } }))
  it('readFile: 缺 path', () => expectInvalid(ipcValidate, { channel: 'ide-panel:read-file', payload: {} }))
  it('listTree: depth 0（越下界 1）', () =>
    expectInvalid(ipcValidate, { channel: 'ide-panel:list-tree', payload: { root: 'D:/ws', depth: 0 } }))
  it('listTree: depth 9（越上界 8）', () =>
    expectInvalid(ipcValidate, { channel: 'ide-panel:list-tree', payload: { root: 'D:/ws', depth: 9 } }))
  it('listTree: depth 非整数（T13 zod 边界同款）', () =>
    expectInvalid(ipcValidate, { channel: 'ide-panel:list-tree', payload: { root: 'D:/ws', depth: 'y' } }))
  it('saveFile: 缺 content', () =>
    expectInvalid(ipcValidate, { channel: 'ide-panel:save-file', payload: { path: 'D:/ws/a.txt' } }))
  it('saveFile: baseHash 空串（提供即须 minLength 1）', () =>
    expectInvalid(ipcValidate, {
      channel: 'ide-panel:save-file',
      payload: { path: 'D:/ws/a.txt', content: 'x', baseHash: '' }
    }))
  it('search: pattern 空串', () =>
    expectInvalid(ipcValidate, { channel: 'ide-panel:search', payload: { root: 'D:/ws', pattern: '' } }))
  it('search: maxHits 0（minimum 1）', () =>
    expectInvalid(ipcValidate, {
      channel: 'ide-panel:search',
      payload: { root: 'D:/ws', pattern: 'x', opts: { maxHits: 0 } }
    }))
  it('reveal: line 0（minimum 1）', () =>
    expectInvalid(ipcValidate, { channel: 'ide-panel:reveal', payload: { path: 'D:/ws/a.ts', line: 0 } }))
  it('reveal: 缺 line（E1.2 必填）', () =>
    expectInvalid(ipcValidate, { channel: 'ide-panel:reveal', payload: { path: 'D:/ws/a.ts' } }))
  it('getGateState: 缺 root', () => expectInvalid(ipcValidate, { channel: 'ide-panel:get-gate-state', payload: {} }))
  it('sessionDiff: sessionId 空串', () =>
    expectInvalid(ipcValidate, { channel: 'ide-panel:session-diff', payload: { sessionId: '' } }))
  it('watchRoots: roots 空数组（minItems 1）', () =>
    expectInvalid(ipcValidate, { channel: 'ide-panel:watch-roots', payload: { roots: [] } }))
  it('watchRoots: roots 元素空串', () =>
    expectInvalid(ipcValidate, { channel: 'ide-panel:watch-roots', payload: { roots: [''] } }))
  it('unwatchRoots: roots 非数组', () =>
    expectInvalid(ipcValidate, { channel: 'ide-panel:unwatch-roots', payload: { roots: 'D:/ws' } }))
  it('信封: 未知通道值（channel 判别失败）', () =>
    expectInvalid(ipcValidate, { channel: 'ide-panel:unknown', payload: { path: 'x' } }))
  it('信封: 缺 payload', () => expectInvalid(ipcValidate, { channel: 'ide-panel:read-file' }))
})

describe('ide_panel 契约 1.0.0 —— 推送帧（非法载荷 ajv 必须拒绝）', () => {
  it('terminal-event: chunk 与 exit_code 同帧（三态不可判别——E6.2 互斥钉死，销 O-4）', () =>
    expectInvalid(framesValidate, {
      session_id: 'sess-001',
      agent: '主线程',
      command: 'ls',
      chunk: 'tail output',
      stream: 'stdout',
      exit_code: 0,
      ts: '2026-09-02T05:00:00.000Z',
      event_id: 'te-bad-1'
    }))
  it('terminal-event: 缺 command', () =>
    expectInvalid(framesValidate, {
      session_id: 'sess-001',
      agent: '主线程',
      stream: 'stdout',
      ts: '2026-09-02T05:00:00.000Z',
      event_id: 'te-bad-2'
    }))
  it('terminal-event: stream 非法值', () =>
    expectInvalid(framesValidate, {
      session_id: 'sess-001',
      agent: '主线程',
      command: 'ls',
      stream: 'stdin',
      ts: '2026-09-02T05:00:00.000Z',
      event_id: 'te-bad-3'
    }))
  it('trace-event: kind 非法值', () =>
    expectInvalid(framesValidate, {
      kind: 'diff',
      agent: '主线程',
      session_id: 'sess-001',
      summary: 'x',
      ts: '2026-09-02T05:00:00.000Z',
      event_id: 'ev-bad-1'
    }))
  it('trace-event: 缺 event_id（幂等键）', () =>
    expectInvalid(framesValidate, {
      kind: 'edit',
      agent: '主线程',
      session_id: 'sess-001',
      summary: 'x',
      ts: '2026-09-02T05:00:00.000Z'
    }))
  it('fs-event: unlink 帧携带 content（T13 unlink 无内容语义）', () =>
    expectInvalid(framesValidate, { root: 'D:/ws', path: 'D:/ws/b.txt', kind: 'unlink', content: 'x' }))
  it('fs-event: content 出现而 hash 缺失（同现约束）', () =>
    expectInvalid(framesValidate, { root: 'D:/ws', path: 'D:/ws/a.txt', kind: 'change', content: 'x' }))
  it('fs-event: 缺 kind', () => expectInvalid(framesValidate, { root: 'D:/ws', path: 'D:/ws/a.txt' }))
  it('gate-change: 缺 locked', () =>
    expectInvalid(framesValidate, { root: 'D:/ws', reason: null }))
  it('gate-change: reason 非法形（kind 未知值）', () =>
    expectInvalid(framesValidate, { root: 'D:/ws', locked: true, reason: { kind: 'manual' } }))
})

describe('ide_panel 契约 1.0.0 —— 类型专项（LineRefResolution 四态 / DroppedRef / ChatRefJump / TreeNode）', () => {
  // LineRefResolution / DroppedRef / ChatRefJump 为纯类型（无独立帧/信封入口），
  // 经 types.schema.json 子 schema 定点校验；TreeNode 已由 listTree 响应样例覆盖，
  // 此处补负例。
  const lineRef = () => ajv.compile({ $ref: 'types.schema.json#/definitions/LineRefResolution' })
  const droppedRef = () => ajv.compile({ $ref: 'types.schema.json#/definitions/DroppedRef' })
  const chatRefJump = () => ajv.compile({ $ref: 'types.schema.json#/definitions/ChatRefJump' })
  const treeNode = () => ajv.compile({ $ref: 'types.schema.json#/definitions/TreeNode' })

  it('LineRefResolution 四态各合法（stable / reanchored / ambiguous / invalid）', () => {
    const v = lineRef()
    expectValid(v, { status: 'stable', lines: [10, 20] })
    expectValid(v, { status: 'reanchored', lines: [12, 22], match_count: 1 })
    expectValid(v, { status: 'reanchored_ambiguous', lines: [12, 22], match_count: 3, note: '取第 1 处' })
    expectValid(v, { status: 'invalid', snippet_text: 'const x = 1', reason: 'snippet_not_found' })
  })
  it('LineRefResolution 非法：ambiguous 缺 match_count', () => {
    const v = lineRef()
    expectInvalid(v, { status: 'reanchored_ambiguous', lines: [12, 22], note: '取第 1 处' })
  })
  it('LineRefResolution 非法：reanchored match_count=2（唯一匹配固定 1）', () => {
    const v = lineRef()
    expectInvalid(v, { status: 'reanchored', lines: [12, 22], match_count: 2 })
  })
  it('LineRefResolution 非法：invalid 缺 snippet_text（显式失效须返快照原文）', () => {
    const v = lineRef()
    expectInvalid(v, { status: 'invalid', reason: 'snippet_not_found' })
  })
  it('DroppedRef 合法（file + lines + snapshot——E3.2 原样）', () => {
    const v = droppedRef()
    expectValid(v, {
      path: 'D:/ws/proj/a.ts',
      type: 'file',
      lines: [10, 20],
      snapshot: { mtime: 1783267200000, size: 512, content_hash: 'abc123' }
    })
    expectValid(v, { path: 'D:/ws/proj/docs', type: 'directory' })
  })
  it('DroppedRef 非法：lines 单元素（二元组定形）', () => {
    const v = droppedRef()
    expectInvalid(v, { path: 'D:/ws/a.ts', type: 'file', lines: [10] })
  })
  it('DroppedRef 非法：type 非法值', () => {
    const v = droppedRef()
    expectInvalid(v, { path: 'D:/ws/a.ts', type: 'symlink' })
  })
  it('ChatRefJump 合法两来源（chat_ref / anchor_doc——E5.2）', () => {
    const v = chatRefJump()
    expectValid(v, { path: 'D:/ws/proj/a.ts', line: 10, lineEnd: 20, source: 'chat_ref' })
    expectValid(v, { path: 'D:/eureka_agent/.trae/documents/x.md', source: 'anchor_doc' })
  })
  it('ChatRefJump 非法：source 非法值', () => {
    const v = chatRefJump()
    expectInvalid(v, { path: 'D:/ws/a.ts', source: 'history' })
  })
  it('TreeNode 非法：type 非法值（symlink 不入树——T13 只读枚举）', () => {
    const v = treeNode()
    expectInvalid(v, { path: 'D:/ws/a.ts', name: 'a.ts', type: 'symlink' })
  })
})

/**
 * ====================== 落地批迁移清单（T14 执行时逐项替换，勿删） ======================
 * 1. 本文件迁至 cherry 主测试树（建议 src/main/services/idepanel/__tests__/，入 vitest
 *    main project include），文件头「STAGED」段删除。
 * 2. import type 六类型改别名 '@shared/agents/types'；T14 新类型（LockReason/SearchHit/
 *    PanelTraceEvent/TerminalStreamEvent/RevealResult/GateStateResult/SessionDiffResult/
 *    DroppedRef/LineRefResolution/ChatRefJump）随投影迁移进 shared 后改 import，
 *    删除本地「投影样例区」声明（保留 satisfies 双保险亦可）。
 * 3. SCHEMA_DIR 默认值生效（public/schema/ide_panel/）；IDE_PANEL_SCHEMA_DIR env 仅留
 *    调试用途。
 * 4. devDependencies 新增 ajv ^8（提案文档 §2.8 登记；pnpm add -D ajv）。
 * 5. zod 侧非法载荷拒绝断言在 idePanelIpc 既有单测补齐（双源双侧：zod + ajv）——
 *    本骨架锁 ajv 权威侧，zod 侧由 main 既有套件承接（裁决文档 §3.2）。
 * 6. CI：随 main 套件跑（pnpm test:main），断言数 = 本文件 it 总数（迁移时登记基线）。
 */

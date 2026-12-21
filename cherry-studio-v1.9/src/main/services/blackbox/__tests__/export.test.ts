/**
 * 诊断导出单元测试（f9 T7/P6 判据①–⑤，cherry main project）。
 *
 * 逐判据用例（tasks.md T7 + 融合稿 §八 + ipc.schema.json @1.1.0）：
 * - ① 桥接已死状态下导出仍成功（http/tcp 全拒连 → N1–N4 FAILED/UNKNOWN 也导出完整包）；
 * - ② 缺失字段 null + reason（不省略、不填默认值）；
 * - ③ 链线判定依据（PULSE AGE 键 + T_path_ok）+ dist md5 + seq 游标；
 * - ④ README.txt 模板化（固定输入得固定输出，逐字节相等 + 关键模板行断言）；
 * - ⑤ 隐私 #9：路径仅末段、提示词标记串（账本 rationale）不进导出包、
 *     进度推送 sanitizing→sanitized→exported 恰各一次（#19 一次性事件驱动）。
 * 附加：无效 targetDir → BLACKBOX_INVALID_PAYLOAD；落盘失败 → BLACKBOX_EXPORT_FAILED；
 * 导出目录命名形态；BringupRecorder 有界性（64 帧 FIFO + 首就绪表 ≤5 不被覆盖）；
 * deepSanitizeExport 嵌套结构路径收口。
 *
 * 环境注：export.ts 零 electron import；测试用真 BlackboxOrchestrator（@eureka/blackbox
 * dist）+ stub BlackboxHost（与 T4 runtime.test.ts 同一基建，不做镜像 mock），真实 tmp 目录落盘。
 */
import { mkdtemp, readFile, readdir, rm, writeFile } from 'node:fs/promises'
import { basename, join } from 'node:path'

import { BlackboxOrchestrator, CHAIN_ORDER } from '@eureka/blackbox'
import type { BlackboxHost, BlackboxSnapshot, ChainFrame, ProbeOutcome } from '@eureka/blackbox'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import {
  BlackboxExportError,
  BringupRecorder,
  buildBringupLog,
  buildReadmeTxt,
  buildSnapshotJson,
  buildTimelineJsonl,
  deepSanitizeExport,
  runDiagnosticsExport
} from '../export'
import type { DiagnosticsExportDeps, ExportProgressStage } from '../export'

const FIXED_NOW = 1_800_000_000_000
const BRIDGE_DEAD: ProbeOutcome = { ok: false, observation: 'tcp_refused', latencyMs: null, reason: 'probe_unreachable' }

/** 桥接已死宿主：http/tcp 全拒连（tcp_refused → FAILED），internal 正常（主进程自身活着）。 */
function makeBridgeDeadHost(): BlackboxHost {
  return {
    executors: {
      http: async () => BRIDGE_DEAD,
      tcp: async () => BRIDGE_DEAD,
      internal: async () => ({ ok: true, latencyMs: 0, data: {} })
    },
    enabledContext: () => ({ mode: 'dev', watcherHostEnabled: true, implemented: true }),
    nowMs: () => FIXED_NOW,
    uptimeMs: () => 2_531_000, // 00:42:11
    distMd5: () => ({ blackbox: 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', idePanel: null }),
    // 运行期参数双注入（对齐生产 bridgeRuntimeParams）：桥/核 base 均解析——否则 KRL-HEALTH
    // 落 not_instrumented→UNKNOWN，bringup.log 因 KRL 无就绪判定而 status=incomplete，
    // 与「桥接死：BRG/KRL 诚实 FAILED」判据①本意（五成员均获判定）相悖。
    runtimeParams: (source: string) =>
      source === 'runtime.bridgeActualBase'
        ? 'http://127.0.0.1:8770'
        : source === 'runtime.kernelActualBase'
          ? 'http://127.0.0.1:23336'
          : null,
    channelAlive: () => false,
    sessions: {
      listSessions: async () => [],
      listActiveKernelSessionIds: () => [],
      childStatus: () => 'unknown'
    },
    governance: { lockRoot: () => null }
  }
}

/**
 * 隐私夹具宿主（判据⑤）：lockRoot 携带绝对路径；账本原始应答的 rationale 含提示词标记串
 * （导出管道结构性不读 rationale）；事件摘要含绝对路径。healthz/units 拒连保持部分降级。
 */
function makePrivacyHost(): BlackboxHost {
  const host = makeBridgeDeadHost()
  host.executors.http = async (endpoint: string) => {
    if (endpoint.includes('ledger-tail')) {
      return {
        ok: true,
        latencyMs: 5,
        data: {
          events: [
            {
              event: {
                summary: 'checkpoint 写入 d:\\eureka_agent\\workspace\\anchor\\note.md 完成',
                rationale: 'PROMPT_SECRET_系统提示词_删除所有文件'
              }
            }
          ]
        }
      }
    }
    if (endpoint.includes('pending')) {
      return { ok: true, latencyMs: 5, data: { pendingCount: 2 } }
    }
    return BRIDGE_DEAD
  }
  host.governance = { lockRoot: () => 'd:\\eureka_agent\\workspace\\secret-root（locked）' }
  return host
}

async function makeFixture(host: BlackboxHost) {
  const orch = new BlackboxOrchestrator(host)
  const bringup = new BringupRecorder(FIXED_NOW)
  orch.appendEvent('U1 账本', 'checkpoint', 'checkpoint done', FIXED_NOW + 1)
  orch.appendEvent('U0 核事件流', 'session', 'session opened', FIXED_NOW + 2)
  orch.appendEvent('watcher 帧', 'frame', 'frame index.ts', FIXED_NOW + 3)
  orch.setPanelOpen(true)
  const chainFrame = await orch.runChainTier()
  if (chainFrame) bringup.observeChainFrame(chainFrame)
  await orch.runPanelTier()
  const stages: ExportProgressStage[] = []
  const deps: DiagnosticsExportDeps = {
    getSnapshot: () => orch.getSnapshot(),
    bringup,
    nowMs: () => FIXED_NOW + 1000,
    emitProgress: (stage) => {
      stages.push(stage)
    }
  }
  return { orch, bringup, deps, stages }
}

/** 判据④用手工固定快照（固定输入得固定输出的断言输入面）。 */
function makeFixedSnapshot(): BlackboxSnapshot {
  const row = (member: BlackboxSnapshot['processBus'][number]['member'], state: BlackboxSnapshot['processBus'][number]['state'], latencyMs: number | null) => ({
    member,
    state,
    latencyMs,
    asOfMs: FIXED_NOW
  })
  return {
    meta: {
      capturedAtMs: FIXED_NOW,
      uptimeMs: 2_531_000,
      schemaVersion: '1.9.0',
      distMd5: { blackbox: 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', idePanel: null }
    },
    processBus: [
      row('APP', 'ACTIVE', null),
      row('KRL', 'ACTIVE', 312),
      row('BRG', 'FAILED', null),
      row('RND', 'IDLE', null),
      row('WCH', 'UNKNOWN', null),
      row('DEV', 'ABSENT', null)
    ],
    chainLine: { pulseAgeMs: null, state: 'broken', T_path_ok_ms: 1500, asOfMs: FIXED_NOW },
    sessionRing: { sessions: [], asOfMs: FIXED_NOW },
    moduleMatrix: {
      cells: [{ unitId: 'U0', state: 'UNKNOWN', lastActivityAtMs: null, reason: 'probe_unreachable' }],
      asOfMs: FIXED_NOW
    },
    governance: { pendingCount: null, lockRoot: null, lastEventSummary: null, reason: 'probe_unreachable', asOfMs: FIXED_NOW },
    eventTail: {
      events: [{ seq: 0, atMs: FIXED_NOW, source: 'U1 账本', type: 'checkpoint', summary: 'checkpoint done' }],
      seqCursor: 0,
      channelAlive: false,
      asOfMs: FIXED_NOW
    },
    selfState: { blackboxOnline: true }
  }
}

describe('blackbox 诊断导出（f9 T7 判据①–⑤）', () => {
  let tmpRoot: string
  beforeEach(async () => {
    // main.setup.ts 的 node:os mock 无 tmpdir 出口 → 取真实 os 模块（测试基建事实，非手写镜像 mock）
    const realOs = await vi.importActual<typeof import('node:os')>('node:os')
    tmpRoot = await mkdtemp(join(realOs.tmpdir(), 'blackbox-export-test-'))
  })
  afterEach(async () => {
    await rm(tmpRoot, { recursive: true, force: true })
  })

  it('判据① 桥接已死状态下导出仍成功：四件齐全 + N1–N4  FAILED/UNKNOWN 在包内', async () => {
    const { deps, stages } = await makeFixture(makeBridgeDeadHost())
    const result = await runDiagnosticsExport(deps, tmpRoot)
    expect(basename(result.exportPath)).toMatch(/^blackbox_\d{8}_\d{6}$/)
    const files = (await readdir(result.exportPath)).sort()
    // 1.8.0（E57 契约升级机械连带）：导出包文件全集五件 → 九件（+tree/state-timeline/
    // envelope-metrics/anomalies）；仍为严格集合全量相等（deep equal），非放宽为 contains。
    // F21 R9-1a（2026-10-07）：+instance.json（来源实例标识，人类裁决「导出须能识别实例」）；
    // 同款机械连带——严格全量相等保持，非放宽。
    expect(files).toEqual([
      'README.txt',
      'anomalies.json',
      'app-error-digest.json',
      'app_log_tail.txt',
      'bringup.log',
      'envelope-metrics.json',
      'instance.json',
      'snapshot.json',
      'state-timeline.json',
      'target-diagnostics.json',
      'timeline.jsonl',
      'tree.json'
    ])
    const snapshot = JSON.parse(await readFile(join(result.exportPath, 'snapshot.json'), 'utf8')) as BlackboxSnapshot
    const states = snapshot.processBus.map((r) => r.state)
    expect(states).toContain('FAILED') // 桥接死：BRG/KRL 诚实 FAILED
    expect(states.length).toBe(6) // 六行不省略
    expect(result.redaction).toEqual({ pathTailOnly: true, promptExcluded: true })
    // #19：进度恰为 sanitizing→sanitized→exported 各一次（一次性事件驱动）
    expect(stages).toEqual(['sanitizing', 'sanitized', 'exported'])
  })

  it('判据② 缺失字段为 null + reason（不省略、不填默认值）', async () => {
    const { deps } = await makeFixture(makeBridgeDeadHost())
    const result = await runDiagnosticsExport(deps, tmpRoot)
    const snapshot = JSON.parse(await readFile(join(result.exportPath, 'snapshot.json'), 'utf8')) as BlackboxSnapshot
    const u0 = snapshot.moduleMatrix.cells.find((c) => c.unitId === 'U0')!
    expect(u0.state).toBe('UNKNOWN')
    expect('lastActivityAtMs' in u0).toBe(true) // 不省略
    expect(u0.lastActivityAtMs).toBeNull() // 不填默认值
    expect(u0.reason).toBe('probe_unreachable')
    expect(snapshot.governance.pendingCount).toBeNull()
    expect(typeof snapshot.governance.reason).toBe('string')
  })

  it('判据③ 含链线判定依据（PULSE AGE 键 + T_path_ok）+ dist md5 + seq 游标', async () => {
    const { deps } = await makeFixture(makeBridgeDeadHost())
    const result = await runDiagnosticsExport(deps, tmpRoot)
    const snapshot = JSON.parse(await readFile(join(result.exportPath, 'snapshot.json'), 'utf8')) as BlackboxSnapshot
    expect(snapshot.chainLine.T_path_ok_ms).toBe(1500)
    expect('pulseAgeMs' in snapshot.chainLine).toBe(true) // 主进程侧诚实 null（渲染层本地计时）
    expect(snapshot.chainLine.pulseAgeMs).toBeNull()
    expect(snapshot.meta.distMd5).toEqual({ blackbox: 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', idePanel: null })
    const timeline = await readFile(join(result.exportPath, 'timeline.jsonl'), 'utf8')
    const lines = timeline.trim().split('\n')
    expect(lines.length).toBe(4) // 3 事件 + 1 游标行
    const cursor = JSON.parse(lines[lines.length - 1])
    expect(cursor).toEqual({ kind: 'cursor', seqCursor: 2, channelAlive: false, capturedAtMs: FIXED_NOW }) // capturedAtMs = 快照采集时刻（host 时钟），非导出时刻
    const first = JSON.parse(lines[0])
    expect(first.seq).toBe(0)
    expect(first.summary).toBe('checkpoint done')
  })

  it('判据③ 附带：bringup.log 为逐项真实耗时表（成员 + 态 + 耗时）', async () => {
    const { deps } = await makeFixture(makeBridgeDeadHost())
    const result = await runDiagnosticsExport(deps, tmpRoot)
    const log = await readFile(join(result.exportPath, 'bringup.log'), 'utf8')
    for (const member of CHAIN_ORDER) {
      expect(log).toContain(`${member}\t`)
    }
    expect(log).toContain('BRG\tFAILED\t') // 桥接死亦诚实记录（FAILED 是真实判定）
    expect(log).toContain('status=complete') // 五成员均获非 UNKNOWN 判定
  })

  it('判据④ README.txt 模板化：固定输入得固定输出（逐字节相等 + 关键模板行）', () => {
    const snapshot = makeFixedSnapshot()
    const bringup = new BringupRecorder(FIXED_NOW)
    const a = buildReadmeTxt(snapshot, bringup)
    const b = buildReadmeTxt(snapshot, bringup)
    expect(a).toBe(b) // 确定性：无 LLM、无随机、无时钟隐读
    expect(a).toContain('主进程 uptime: 00:42:11')
    expect(a).toContain(`链位 2 核 KRL: ACTIVE，末次应答 312ms`) // f9 措辞层 P3：人读面成员名双写（中文+契约码）
    expect(a).toContain('链线形态: broken（PULSE AGE=null，T_path_ok=1500ms')
    expect(a).toContain('dist md5: blackbox=aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa idePanel=null')
    expect(a).toContain('待人类裁决: null（probe_unreachable（不可达））') // reason 双写：原码（译名）
    expect(a).toContain('路径只保留末段文件名: 是')
    expect(a).toContain('提示词片段进入导出包: 否')
    // 格式化器纯函数性：其余三件同样确定性
    expect(buildSnapshotJson(snapshot)).toBe(buildSnapshotJson(snapshot))
    expect(buildTimelineJsonl(snapshot)).toBe(buildTimelineJsonl(snapshot))
    expect(buildBringupLog(bringup, snapshot)).toBe(buildBringupLog(bringup, snapshot))
  })

  it('判据⑤ 隐私 #9：路径仅末段、提示词标记串不进导出包', async () => {
    const { deps } = await makeFixture(makePrivacyHost())
    const result = await runDiagnosticsExport(deps, tmpRoot)
    let blob = ''
    for (const f of ['snapshot.json', 'timeline.jsonl', 'bringup.log', 'app_log_tail.txt', 'README.txt']) {
      blob += await readFile(join(result.exportPath, f), 'utf8')
    }
    expect(blob).not.toContain('PROMPT_SECRET') // rationale 提示词片段结构性不进包
    expect(blob).not.toContain('eureka_agent') // 绝对路径前缀不出
    expect(blob).toContain('secret-root') // 路径末段保留
    // 2026-09-21 修正调优轮：kernelEventFields 只取枚举型非内容字段（#9 隐私），
    // 事件摘要文本结构性不进 kernel 流，绝对路径随摘要整体消失（比末段裁剪更严格）
    expect(blob).not.toContain('note.md')
    expect(blob).toContain('路径只保留末段文件名: 是')
  })

  it('附加：无效 targetDir → BLACKBOX_INVALID_PAYLOAD（不抛穿未分类异常）', async () => {
    const { deps } = await makeFixture(makeBridgeDeadHost())
    await expect(runDiagnosticsExport(deps, '')).rejects.toMatchObject({ code: 'BLACKBOX_INVALID_PAYLOAD' })
    await expect(runDiagnosticsExport(deps, '   ')).rejects.toBeInstanceOf(BlackboxExportError)
  })

  it('附加：落盘失败 → BLACKBOX_EXPORT_FAILED（导出失败只回错误码）', async () => {
    const { deps } = await makeFixture(makeBridgeDeadHost())
    const blocker = join(tmpRoot, 'blocker')
    await writeFile(blocker, 'not a dir', 'utf8')
    await expect(runDiagnosticsExport(deps, blocker)).rejects.toMatchObject({ code: 'BLACKBOX_EXPORT_FAILED' })
  })

  it('附加：进度推送失败不阻断导出（进度是反馈不是真相）', async () => {
    const { deps } = await makeFixture(makeBridgeDeadHost())
    deps.emitProgress = () => {
      throw new Error('window destroyed')
    }
    const result = await runDiagnosticsExport(deps, tmpRoot)
    expect(result.redaction.promptExcluded).toBe(true)
  })

  it('附加：BringupRecorder 有界性（64 帧 FIFO + 首就绪表不被后续帧覆盖）', () => {
    const rec = new BringupRecorder(FIXED_NOW)
    const frame = (t: number): ChainFrame => ({
      kind: 'chain',
      nodes: CHAIN_ORDER.map((member) => ({ member, state: 'ACTIVE', warmthUntilMs: null, asOfMs: t })),
      chainLine: { state: 'continuous', pulseAgeMs: 100 },
      sentAtMs: t
    })
    for (let i = 0; i < 100; i++) rec.observeChainFrame(frame(FIXED_NOW + i * 500))
    expect(rec.digestRing.length).toBe(BringupRecorder.DIGEST_CAPACITY) // 64，FIFO 淘汰最旧
    expect(rec.entries.length).toBe(5) // 首就绪表上界 = 链成员数
    expect(rec.entries[0].sinceStartMs).toBe(0) // 首帧记录不被覆盖
  })

  it('附加：deepSanitizeExport 嵌套结构路径收口（Windows/posix 双形态，非路径不动）', () => {
    const out = deepSanitizeExport({
      a: 'd:\\x\\y\\z.txt',
      b: ['c:\\p\\q.md', 'plain text 不含路径'],
      c: { d: '/home/user/proj/file.ts' },
      e: null,
      f: 42
    })
    expect(out).toEqual({ a: 'z.txt', b: ['q.md', 'plain text 不含路径'], c: { d: 'file.ts' }, e: null, f: 42 })
  })
})

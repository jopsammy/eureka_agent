/**
 * F21 R9-1a：blackbox 导出包实例标识 instanceTag 单元测试（cherry main project）。
 *
 * 人类裁决（2026-10-07）：「二次检查blackbox的导出，能否检查出来具体是什么实例……
 * 如果没有，则是blackbox的小缺陷，要增强。」——本文件红先证写在实现前：
 * 现状 runDiagnosticsExport 不写 instance.json、README 无实例行 → 全部用例红。
 *
 * 消费方契约（Guardrail：钉消费方而非实现细节）：
 * - ① 在场形态：宿主注入 instanceInfo → 导出包含 instance.json，present=true +
 *   instanceTag/mode/spectrumOffset 逐字段透传（多实例导出包可归属 = 本批目的）；
 * - ② 缺席形态：未注入 → instance.json 仍在场且 present=false + reason
 *   （诚实缺席，不静默缺文件——同 buildV2SectionJson absent 先例）；
 * - ③ README.txt 实例标识行（人读面）：在场/缺席两形态与 instance.json 同源同值；
 * - ④ 快照源零污染：instance.json 独立文件，snapshot.json 结构不变
 *   （snapshot.schema @1.8.0 冻结 additionalProperties:false——本批不触 public/ 契约）。
 *
 * 变更档：.trae/documents/20261007_模块10_blackbox实例标识.md
 */
import { mkdtemp, readFile, readdir, rm } from 'node:fs/promises'
import { join } from 'node:path'

import { BlackboxOrchestrator } from '@eureka/blackbox'
import type { BlackboxHost } from '@eureka/blackbox'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'

import { BringupRecorder, runDiagnosticsExport } from '../export'
import type { DiagnosticsExportDeps, ExportInstanceInfo, ExportProgressStage } from '../export'

const FIXED_NOW = 1_800_000_000_000

/** 最小桥接已死宿主（同 export.test.ts 基建形态：internal 正常、http/tcp 拒连）。 */
function makeBridgeDeadHost(): BlackboxHost {
  return {
    executors: {
      http: async () => ({ ok: false, observation: 'tcp_refused', latencyMs: null, reason: 'probe_unreachable' }),
      tcp: async () => ({ ok: false, observation: 'tcp_refused', latencyMs: null, reason: 'probe_unreachable' }),
      internal: async () => ({ ok: true, latencyMs: 0, data: {} })
    },
    enabledContext: () => ({ mode: 'dev', watcherHostEnabled: true, implemented: true }),
    nowMs: () => FIXED_NOW,
    uptimeMs: () => 2_531_000,
    distMd5: () => ({ blackbox: 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa', idePanel: null }),
    runtimeParams: () => null,
    channelAlive: () => false,
    sessions: { listSessions: async () => [], listActiveKernelSessionIds: () => [], childStatus: () => 'unknown' },
    governance: { lockRoot: () => null }
  }
}

function makeDeps(instanceInfo?: DiagnosticsExportDeps['instanceInfo']): { deps: DiagnosticsExportDeps; stages: ExportProgressStage[] } {
  const orch = new BlackboxOrchestrator(makeBridgeDeadHost())
  const bringup = new BringupRecorder(FIXED_NOW)
  const stages: ExportProgressStage[] = []
  const deps: DiagnosticsExportDeps = {
    getSnapshot: () => orch.getSnapshot(),
    bringup,
    nowMs: () => FIXED_NOW + 1000,
    emitProgress: (stage) => {
      stages.push(stage)
    },
    ...(instanceInfo !== undefined ? { instanceInfo } : {})
  }
  return { deps, stages }
}

/** R9 夹具实例信息（形态对齐 EurekaInstanceLauncher.getInstanceInfo 真身投影）。 */
const R9_INSTANCE: ExportInstanceInfo = {
  instanceTag: 'r9-dev-default',
  mode: 'dev',
  spectrumOffset: 0,
  pid: 4321,
  ports: { vite: 5173, kernel: 4096, bridge: 8770 }
}

describe('F21 R9-1a：导出包实例标识 instance.json + README 实例行', () => {
  let tmpRoot: string
  beforeEach(async () => {
    const realOs = await vi.importActual<typeof import('node:os')>('node:os')
    tmpRoot = await mkdtemp(join(realOs.tmpdir(), 'blackbox-r9-test-'))
  })
  afterEach(async () => {
    await rm(tmpRoot, { recursive: true, force: true })
  })

  it('① 在场形态：instance.json 存在且 present=true + 实例字段逐项透传', async () => {
    const { deps } = makeDeps(() => R9_INSTANCE)
    const result = await runDiagnosticsExport(deps, tmpRoot)
    const raw = await readFile(join(result.exportPath, 'instance.json'), 'utf8')
    const parsed = JSON.parse(raw) as Record<string, unknown>
    expect(parsed.present).toBe(true)
    expect(parsed.instanceTag).toBe('r9-dev-default')
    expect(parsed.mode).toBe('dev')
    expect(parsed.spectrumOffset).toBe(0)
    expect(parsed.pid).toBe(4321)
    expect(parsed.capturedAtMs).toBe(FIXED_NOW + 1000)
  })

  it('② 缺席形态：未注入 instanceInfo → instance.json 仍在且 present=false + reason（不静默缺文件）', async () => {
    const { deps } = makeDeps(undefined)
    const result = await runDiagnosticsExport(deps, tmpRoot)
    const raw = await readFile(join(result.exportPath, 'instance.json'), 'utf8')
    const parsed = JSON.parse(raw) as Record<string, unknown>
    expect(parsed.present).toBe(false)
    expect(parsed.reason).toBe('instance_info_not_injected')
  })

  it('③ README.txt 实例标识行与注入值同源（在场形态）', async () => {
    const { deps } = makeDeps(() => R9_INSTANCE)
    const result = await runDiagnosticsExport(deps, tmpRoot)
    const readme = await readFile(join(result.exportPath, 'README.txt'), 'utf8')
    expect(readme).toContain('实例标识')
    expect(readme).toContain('r9-dev-default')
  })

  it('③′ README.txt 缺席形态 fail-visible（null + reason，不冒充）', async () => {
    const { deps } = makeDeps(undefined)
    const result = await runDiagnosticsExport(deps, tmpRoot)
    const readme = await readFile(join(result.exportPath, 'README.txt'), 'utf8')
    expect(readme).toContain('实例标识')
    expect(readme).toContain('instance_info_not_injected')
    expect(readme).not.toContain('r9-dev-default')
  })

  it('④ snapshot.json 结构零污染（instanceTag 不进快照——snapshot.schema @1.8.0 冻结不触）', async () => {
    const { deps } = makeDeps(() => R9_INSTANCE)
    const result = await runDiagnosticsExport(deps, tmpRoot)
    const snapRaw = await readFile(join(result.exportPath, 'snapshot.json'), 'utf8')
    expect(snapRaw).not.toContain('r9-dev-default')
    const snap = JSON.parse(snapRaw) as { meta: Record<string, unknown> }
    expect(snap.meta.instanceTag).toBeUndefined()
    // 既有文件清单不受新增文件影响（四件 + v2 四节仍在）
    const files = (await readdir(result.exportPath)).sort()
    for (const f of ['README.txt', 'anomalies.json', 'app_log_tail.txt', 'bringup.log', 'envelope-metrics.json', 'snapshot.json', 'state-timeline.json', 'timeline.jsonl', 'tree.json']) {
      expect(files).toContain(f)
    }
  })
})

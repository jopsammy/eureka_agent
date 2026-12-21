/**
 * E31（T9-O / OB-30 残留①）消费侧测试（cherry blackbox 导出面）。
 *
 * 覆盖：
 * - 保真：rendererProbe.promptSubmit 三值载荷经导出全链（deepSanitizeExport →
 *   buildSnapshotJson）字段保真、类别词不被脱敏器改写（deepSanitize 只动 string 路径，
 *   键结构全保留——此处钉死该前提，防未来转白名单式重建时静默剥字段）；
 * - 降级容忍：无 promptSubmit 的旧形态快照（1.5.0 及更早）经导出全链不炸——旧消费者零破坏；
 * - 隐私 #9：promptSubmit 键集白名单（枚举+时间+计数，无 prompt 内容/会话 id/响应体）。
 *
 * 红先证说明：本文件消费面（导出器）对 add-only 字段本就宽容（deepSanitize 保留键），
 * 改前跑「保真/降级」用例即绿（消费面基线自证）；**契约承认面的先红** 在模块10
 * blackboxHostPromptSubmitWiring.test.ts（schema additionalProperties:false 下 1.5.0
 * 不承认 promptSubmit → 红；升 1.6.0 → 绿）——两文件合构成消费侧「先红后绿 + 降级不破」。
 */
import { describe, expect, it } from 'vitest'

import { BringupRecorder, buildReadmeTxt, buildSnapshotJson, deepSanitizeExport } from '../export'
import type { BlackboxSnapshot } from '@eureka/blackbox'

const T0 = 1_789_760_000_000

/** 最小快照骨架（rendererProbe 可注入）。 */
function baseSnap(rendererProbe: Record<string, unknown> | undefined, schemaVersion: string): BlackboxSnapshot {
  return {
    meta: { capturedAtMs: T0, uptimeMs: 1_000, schemaVersion, distMd5: { blackbox: null, idePanel: null } },
    processBus: [],
    chainLine: { pulseAgeMs: null, state: 'broken', T_path_ok_ms: 1500, asOfMs: T0 },
    sessionRing: { sessions: [], asOfMs: T0 },
    moduleMatrix: { cells: [], asOfMs: T0 },
    governance: { pendingCount: 0, lockRoot: null, lastEventSummary: null, asOfMs: T0 },
    eventTail: { events: [], seqCursor: null, channelAlive: true, asOfMs: T0 },
    ...(rendererProbe !== undefined ? { rendererProbe: { asOfMs: T0 - 400, ...rendererProbe } } : {}),
    selfState: { blackboxOnline: true }
  } as unknown as BlackboxSnapshot
}

describe('E31 消费侧：promptSubmit 三值载荷经导出全链保真', () => {
  it('成功态：accepted=true 载荷经 sanitize/JSON 保真（类别面 null 保留）', () => {
    const snap = baseSnap(
      { promptSubmit: { intent: true, accepted: true, error: null, atMs: T0 - 900, submitCount: 1, failCount: 0 } },
      '1.6.0'
    )
    const out = deepSanitizeExport(snap) as unknown as { rendererProbe: { promptSubmit: Record<string, unknown> } }
    expect(out.rendererProbe.promptSubmit).toEqual({
      intent: true,
      accepted: true,
      error: null,
      atMs: T0 - 900,
      submitCount: 1,
      failCount: 0
    })
    const text = buildSnapshotJson(snap)
    expect(text).toContain('"promptSubmit"')
    expect(text).toContain('"accepted": true')
  })

  it('失败态：accepted=false + http_<status> 类别词不被脱敏器改写（归因价值保留）', () => {
    const snap = baseSnap(
      { promptSubmit: { intent: true, accepted: false, error: 'http_500', atMs: T0 - 800, submitCount: 2, failCount: 1 } },
      '1.6.0'
    )
    const out = deepSanitizeExport(snap) as unknown as { rendererProbe: { promptSubmit: { error: string } } }
    expect(out.rendererProbe.promptSubmit.error).toBe('http_500') // 类别词非路径 → 原样
    expect(buildSnapshotJson(snap)).toContain('http_500')
  })

  it('降级容忍：无 promptSubmit 旧形态（1.5.0 及无 rendererProbe）经导出全链不炸', () => {
    const a = baseSnap(undefined, '1.5.0')
    expect(() => deepSanitizeExport(a)).not.toThrow()
    expect(() => buildReadmeTxt(a, new BringupRecorder(T0))).not.toThrow()
    const b = baseSnap({ pulseAgeMs: 420, lineState: 'continuous' }, '1.5.0')
    expect(() => buildSnapshotJson(b)).not.toThrow()
    expect(buildSnapshotJson(b)).not.toContain('promptSubmit') // 缺席即缺席（不伪造）
  })

  it('隐私 #9：promptSubmit 序列化文本不含 prompt 内容/会话 id/响应体载体键', () => {
    const snap = baseSnap(
      { activeSessionId: 'session_probe', promptSubmit: { intent: true, accepted: false, error: 'stream_error', atMs: T0 - 100, submitCount: 3, failCount: 2 } },
      '1.6.0'
    )
    const ps = JSON.parse(buildSnapshotJson(snap)).rendererProbe.promptSubmit as Record<string, unknown>
    expect(Object.keys(ps).sort()).toEqual(['accepted', 'atMs', 'error', 'failCount', 'intent', 'submitCount'])
    expect(JSON.stringify(ps)).not.toContain('session_probe') // 会话 id 不入 promptSubmit（归属另见 activeSessionId）
  })
})

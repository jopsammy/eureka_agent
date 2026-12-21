/**
 * eventPolicy 单测（2026-09-21 修正调优轮）——分类表 / 聚合状态机 / 直方图。
 * 覆盖人类裁决的核心行为：delta 聚合不逐条成行、未知类型默认成行、
 * 抑制组仅计直方图、定格行携带计数与时长（导出事实）。
 */
import { describe, expect, it } from 'vitest'

import {
  ActivityHistogram,
  HISTOGRAM_BUCKET_MS,
  HISTOGRAM_BUCKETS,
  STREAM_FREEZE_WINDOW_MS,
  StreamAggregator,
  TOOL_FREEZE_WINDOW_MS,
  aggregateRowSummary,
  classifyKernelEvent,
  milestoneSummary,
  shortSession,
  streamKey
} from '../eventPolicy'

describe('classifyKernelEvent（S1 三类 + 未知默认成行）', () => {
  it('delta 族 → stream', () => {
    expect(classifyKernelEvent('session.next.text.delta')).toBe('stream')
    expect(classifyKernelEvent('session.next.reasoning.delta')).toBe('stream')
    expect(classifyKernelEvent('session.next.compaction.delta')).toBe('stream')
  })
  it('ended 族 → streamEnd（冻结对齐行，不另成行）', () => {
    expect(classifyKernelEvent('session.next.text.ended')).toBe('streamEnd')
    expect(classifyKernelEvent('session.next.reasoning.ended')).toBe('streamEnd')
  })
  it('抑制组（承载面换位：通道活/会话现状/V1 兼容面）', () => {
    for (const t of ['server.heartbeat', 'session.updated', 'session.diff', 'message.updated', 'message.part.updated']) {
      expect(classifyKernelEvent(t)).toBe('suppress')
    }
  })
  it('批5 根因②：plugin.added 归抑制组（目录刷新全量重报；真值由 catalog.updated 承载）', () => {
    expect(classifyKernelEvent('plugin.added')).toBe('suppress')
    expect(classifyKernelEvent('catalog.updated')).toBe('milestone') // 目录变化真值仍成行
  })
  it('已知里程碑与未知类型一律 milestone（fail-visible 默认成行）', () => {
    expect(classifyKernelEvent('session.next.prompted')).toBe('milestone')
    expect(classifyKernelEvent('server.connected')).toBe('milestone')
    expect(classifyKernelEvent('brand.new.kernel.event.v9')).toBe('milestone')
  })
})

describe('milestoneSummary（行摘要只放该事件的增量事实）', () => {
  const base = { type: '', atMs: 0 }
  it('提示行带会话短 id，不含内容（#9）；1.4.0 起 admitted 与 prompted 可分', () => {
    expect(milestoneSummary({ ...base, type: 'session.next.prompt.admitted', sessionId: 'ses_f3d1914c2ffeZcw' })).toBe('内核收到提示 ses_eZcw')
    expect(milestoneSummary({ ...base, type: 'session.next.prompt.admitted' })).toBe('内核收到提示')
    expect(milestoneSummary({ ...base, type: 'session.next.prompted', sessionId: 'ses_f3d1914c2ffeZcw' })).toBe('提示送模型 ses_eZcw')
    expect(milestoneSummary({ ...base, type: 'session.next.prompted' })).toBe('提示送模型')
  })
  it('步完成带 token/费用收据', () => {
    expect(milestoneSummary({ ...base, type: 'session.next.step.ended', tokensIn: 1200, tokensOut: 300, cost: 0.123, finish: 'stop' })).toBe(
      '步完成 tokens=1200/300 cost=$0.12 finish=stop'
    )
    expect(milestoneSummary({ ...base, type: 'session.next.step.ended' })).toBe('步完成')
  })
  it('小费用保留有效位', () => {
    expect(milestoneSummary({ ...base, type: 'session.next.step.ended', tokensIn: 1, tokensOut: 1, cost: 0.0031 })).toContain('cost=$0.0031')
  })
  it('失败/重试/状态/通道', () => {
    expect(milestoneSummary({ ...base, type: 'session.next.step.failed', errorName: 'KernelStepError' })).toBe('步失败 KernelStepError')
    expect(milestoneSummary({ ...base, type: 'session.next.retried', attempt: 2, errorName: 'TimeoutError' })).toBe('重试 第2次 TimeoutError')
    expect(milestoneSummary({ ...base, type: 'session.status', status: 'idle' })).toBe('状态 idle')
    expect(milestoneSummary({ ...base, type: 'server.disconnected' })).toBe('通道断开')
  })
  it('批5 根因①配套：session.created 带会话短 id；缺 id 仅「新会话」', () => {
    expect(milestoneSummary({ ...base, type: 'session.created', sessionId: 'ses_f3d1914c2ffeZcw' })).toBe('新会话 ses_eZcw')
    expect(milestoneSummary({ ...base, type: 'session.created' })).toBe('新会话')
  })
  it('未列举类型摘要留空（type 即全部已知信息）', () => {
    expect(milestoneSummary({ ...base, type: 'brand.new.event' })).toBe('')
  })
})

describe('StreamAggregator · 流行（delta 聚合演出）', () => {
  it('开行→跳动→ended 定格（计数+时长封存）', () => {
    const agg = new StreamAggregator()
    const row = agg.openStream('生成中', 'ses_a', 1_000)
    row.count += 1
    row.lastAtMs = 1_050
    row.count += 1
    row.lastAtMs = 1_100
    const frozen = agg.freezeStream('生成中', 'ses_a', 6_200, 'ended')
    expect(frozen).not.toBeNull()
    expect(frozen!.count).toBe(2)
    expect(aggregateRowSummary(frozen!, false)).toBe('▪ 生成 ×2 · 5.2s')
  })
  it('live 行文案 = ▸ 计数在跳', () => {
    const agg = new StreamAggregator()
    const row = agg.openStream('思考中', null, 0)
    row.count = 37
    expect(aggregateRowSummary(row, false)).toBe('▸ 思考中 ×37')
  })
  it('超窗后 liveStream 返回 null（语义已定格）', () => {
    const agg = new StreamAggregator()
    const row = agg.openStream('生成中', 'ses_a', 0)
    row.lastAtMs = 1_000
    expect(agg.liveStream('生成中', 'ses_a', 1_000 + STREAM_FREEZE_WINDOW_MS)).not.toBeNull()
    expect(agg.liveStream('生成中', 'ses_a', 1_000 + STREAM_FREEZE_WINDOW_MS + 1)).toBeNull()
  })
  it('多会话并行检测：同类流行 >1 个不同会话', () => {
    const agg = new StreamAggregator()
    agg.openStream('生成中', 'ses_a', 0)
    expect(agg.isMultiSession('生成中')).toBe(false)
    agg.openStream('生成中', 'ses_b', 0)
    expect(agg.isMultiSession('生成中')).toBe(true)
    // 冻结其一后回落单会话
    agg.freezeStream('生成中', 'ses_b', 5_000, 'ended')
    expect(agg.isMultiSession('生成中')).toBe(false)
  })
  it('多会话标注进 live 文案', () => {
    const agg = new StreamAggregator()
    const a = agg.openStream('生成中', 'ses_a', 0)
    agg.openStream('生成中', 'ses_b', 0)
    a.count = 12
    expect(aggregateRowSummary(a, true)).toBe('▸ 生成中 ×12 ·多会话')
  })
})

describe('StreamAggregator · 工具行（生命周期一行）', () => {
  it('input.started → 输入态；called → 运行态；success → ✓ 定格', () => {
    const agg = new StreamAggregator()
    const row = agg.ensureTool('call_1', 'bash', 1_000, false)
    expect(aggregateRowSummary(row, false)).toBe('▸ bash 输入中')
    row.count = 3
    const running = agg.ensureTool('call_1', 'bash', 2_000, true)
    expect(running.label).toBe('@run:bash')
    expect(aggregateRowSummary(running, false)).toBe('▸ bash 运行中 ×3')
    const frozen = agg.freezeTool('call_1', 14_300, 'ok')
    expect(aggregateRowSummary(frozen!, false)).toBe('✓ bash · 13.3s')
  })
  it('failed 定格带错误名；called 缺 input.started 也能开行（事件序防御）', () => {
    const agg = new StreamAggregator()
    agg.ensureTool('call_9', 'grep', 0, true)
    const frozen = agg.freezeTool('call_9', 2_500, 'fail', 'ExitCodeError')
    expect(aggregateRowSummary(frozen!, false)).toBe('✗ grep · 2.5s ExitCodeError')
  })
  it('freezeExpired：流行超窗 / 工具行超长窗各自定格', () => {
    const agg = new StreamAggregator()
    const s = agg.openStream('生成中', null, 0)
    s.lastAtMs = 0
    const t = agg.ensureTool('call_1', 'bash', 0, true)
    t.lastAtMs = 0
    const frozen = agg.freezeExpired(STREAM_FREEZE_WINDOW_MS + 1)
    expect(frozen.map((r) => r.kind)).toEqual(['stream'])
    expect(aggregateRowSummary(s, false)).toContain('（未收尾）')
    const frozen2 = agg.freezeExpired(TOOL_FREEZE_WINDOW_MS + 1)
    expect(frozen2.map((r) => r.key)).toEqual([t.key])
    expect(aggregateRowSummary(t, false)).toBe('▪ bash（未收尾）')
  })
  it('pruneFrozen 出清定格态（有界纪律）', () => {
    const agg = new StreamAggregator()
    agg.openStream('生成中', 'ses_a', 0)
    agg.freezeStream('生成中', 'ses_a', 10, 'ended')
    agg.openStream('生成中', 'ses_b', 20)
    expect(agg.pruneFrozen()).toBe(1)
    expect(agg.liveCount).toBe(1)
  })
})

describe('ActivityHistogram（TIMELINE 独立强度真相）', () => {
  it('按底层发生数计数、零填充 30 桶、末桶 = 含 now 的桶', () => {
    const h = new ActivityHistogram()
    h.add(100_000, 'kernel', 5)
    h.add(104_999, 'kernel', 1) // 同桶（100s 桶）
    h.add(115_000, 'watcher', 2)
    const snap = h.snapshot(200_000)
    expect(snap).toHaveLength(HISTOGRAM_BUCKETS)
    expect(snap[snap.length - 1].startMs).toBe(190_000) // 含 now(200s) 的桶 [190s,200s)
    const b100 = snap.find((b) => b.startMs === 100_000)!
    expect(b100.total).toBe(6)
    expect(b100.bySource.kernel).toBe(6)
    const b110 = snap.find((b) => b.startMs === 110_000)!
    expect(b110.total).toBe(2)
    expect(b110.bySource.watcher).toBe(2)
    const empty = snap.find((b) => b.startMs === 120_000)!
    expect(empty.total).toBe(0)
  })
  it('滚动出窗：旧桶自动丢弃（与缓冲驱逐解耦的强度记忆）', () => {
    const h = new ActivityHistogram()
    h.add(0, 'kernel', 3)
    h.add(400_000, 'kernel', 1) // 400s 时 0s 桶已出 300s 窗
    const snap = h.snapshot(400_500)
    expect(snap.find((b) => b.startMs === 0)).toBeUndefined()
    expect(snap[snap.length - 1].startMs).toBe(400_000)
    expect(snap[snap.length - 1].total).toBe(1)
  })
  it('确定性：同一时刻两次快照逐字段相等', () => {
    const h = new ActivityHistogram()
    h.add(50_000, 'governance')
    h.add(52_000, 'gate')
    expect(h.snapshot(60_000)).toEqual(h.snapshot(60_000))
  })
})

describe('常量钉死（防双处漂移）', () => {
  it('streamKey 形态与窗口常量', () => {
    expect(streamKey('生成中', 'ses_a')).toBe('s:生成中:ses_a')
    expect(streamKey('生成中', null)).toBe('s:生成中:')
    expect(STREAM_FREEZE_WINDOW_MS).toBe(3_000)
    expect(HISTOGRAM_BUCKET_MS).toBe(10_000)
    expect(HISTOGRAM_BUCKETS).toBe(30)
  })
  it('shortSession 末 4 位', () => {
    expect(shortSession('ses_f3d1914c2ffeZcw')).toBe('eZcw')
    expect(shortSession('ab')).toBe('ab')
    expect(shortSession(null)).toBe('')
  })
})

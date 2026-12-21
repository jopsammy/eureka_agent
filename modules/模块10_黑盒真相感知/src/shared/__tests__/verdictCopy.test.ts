// 判词层六条机械断言（f9 措辞层 P2）——变更档 §2.3 分面判据 + §2.4 模板的可执行形态：
//   ① 同输入同输出（纯函数，R4 定格判据②）
//   ② 模板闭集快照（禁止自由拼接，措辞漂移即红）
//   ③ 禁用词正则（R5 措辞不得越界成建议）
//   ④ 面① 仅 UNKNOWN → 判词位 null（H-1：WCH 计划内惰性不得打成常态报警）
//   ⑤ 白名单外码必出判词且如实示人（H-2：命中翻译表示译名，未命中示原码）
//   ⑥ 链面/A 区判词不含成因词（高-1 成因中立机械钉死）
// 附：§2.4/§2.5 样张逐条对齐。样张勘误登记：§2.5 WCH 惰性行「5 项在位」为笔误——
// 链帧仅 5 席，WCH 不明时机制上为 4 项在位（FAILED 样张 4+1=5 自洽可证），本测试按机制钉 4。
import { describe, it, expect } from 'vitest'
import {
  chainJudgement,
  chainHeadline,
  areaAHeadline,
  areaBHeadline,
  areaCHeadline,
  areaDHeadline,
  gatePendingVerdict,
  gatePendingExtra,
  translateReason,
  VERDICT_TEMPLATES,
  VERDICT_LEXEMES,
  D_SILENT_REASONS,
  type ChainVerdictNode,
  type AreaVerdictRow,
  type ModuleVerdictCell
} from '../verdictCopy'
import { MEMBER_DISPLAY, REASON_ZH, VERDICT_FORBIDDEN_RE } from '../lexicon'
import type { ChainMember } from '../types'

// ---------- fixture ----------

const CHAIN_MEMBERS: readonly ChainMember[] = ['APP', 'KRL', 'BRG', 'RND', 'WCH']

const chain = (overrides: Partial<Record<ChainMember, 'ACTIVE' | 'IDLE' | 'UNKNOWN' | 'FAILED'>>): ChainVerdictNode[] =>
  CHAIN_MEMBERS.map((m) => ({ member: m, state: overrides[m] ?? 'ACTIVE' }))

const ALL_PRESENT = chain({})
const WCH_LAZY = chain({ WCH: 'UNKNOWN' })
const KRL_FAILED = chain({ KRL: 'FAILED' })

const busRow = (
  member: AreaVerdictRow['member'],
  state: AreaVerdictRow['state'],
  latencyMs: number | null
): AreaVerdictRow => ({ member, state, latencyMs })

/** A 区 6 行（主/核/桥/渲/监/启）；核 21ms 全场最慢 */
const A_ROWS_ALL: AreaVerdictRow[] = [
  busRow('APP', 'ACTIVE', 8),
  busRow('KRL', 'ACTIVE', 21),
  busRow('BRG', 'ACTIVE', 12),
  busRow('RND', 'ACTIVE', 9),
  busRow('WCH', 'ACTIVE', 15),
  busRow('DEV', 'ACTIVE', 5)
]
const A_ROWS_UNKNOWN: AreaVerdictRow[] = A_ROWS_ALL.map((r) =>
  r.member === 'BRG' ? busRow('BRG', 'UNKNOWN', null) : r
)
const A_ROWS_FAILED: AreaVerdictRow[] = [
  busRow('APP', 'ACTIVE', 8),
  busRow('KRL', 'FAILED', null),
  busRow('BRG', 'ACTIVE', 12),
  busRow('RND', 'ACTIVE', 9),
  busRow('WCH', 'ACTIVE', 15),
  busRow('DEV', 'ABSENT', null)
]

const UNIT_IDS = ['U0', 'U1', 'U2', 'U3', 'U4', 'U5', 'U5p', 'U6', 'U7', 'M8', 'M9'] as const

/** D 区 11 格基线：全 IDLE + reason=null（常态静默）；overrides 注入异常格 */
function dCells(overrides: Array<{ state: ModuleVerdictCell['state']; reason: string | null }> = []): ModuleVerdictCell[] {
  const cells: ModuleVerdictCell[] = UNIT_IDS.map(() => ({ state: 'IDLE' as const, reason: null }))
  overrides.forEach((o, i) => {
    cells[i] = o
  })
  return cells
}

/** 成因词全集正则（⑥ 扫描面 = 翻译表键 ∪ 译名；链面/A 区判词不得含其中任何一个） */
const CAUSE_RE = new RegExp(
  [...Object.keys(REASON_ZH), ...Object.values(REASON_ZH)]
    .map((w) => w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'))
    .join('|')
)

describe('① 同输入同输出（纯函数；两次求值逐字符相同）', () => {
  it('全部判词函数对同内容新实例输出一致', () => {
    expect(chainHeadline([...WCH_LAZY])).toBe(chainHeadline(WCH_LAZY))
    expect(chainJudgement([...KRL_FAILED])).toBe(chainJudgement(KRL_FAILED))
    expect(areaAHeadline([...A_ROWS_FAILED])).toBe(areaAHeadline(A_ROWS_FAILED))
    const cIn = { ratePerSec: 0, seqCursor: 7 as number | null, channelAlive: true as boolean | null, lastEventAtMs: 1000, capturedAtMs: 43000 }
    expect(areaCHeadline({ ...cIn })).toBe(areaCHeadline(cIn))
    expect(areaDHeadline(dCells([{ state: 'UNKNOWN', reason: 'field_missing' }]))).toBe(
      areaDHeadline(dCells([{ state: 'UNKNOWN', reason: 'field_missing' }]))
    )
    expect(gatePendingVerdict(2, null)).toBe(gatePendingVerdict(2, null))
  })
})

describe('② 模板闭集与白名单快照（措辞漂移即红）', () => {
  it('VERDICT_TEMPLATES 全量快照', () => {
    expect(VERDICT_TEMPLATES).toEqual({
      chainAllPresent: '全链在位',
      chainCount: '{p} 项在位 · {u} 项不明',
      chainFailed: '{p} 项在位 · {f} 项不在（{names}）',
      aRespond: '{p}/{t} 有应答',
      aFailed: '{names} 不在',
      aUnknown: '{names} 不明（问不到）',
      aSlowest: '最慢 {ms}ms（{zh}）',
      bRunning: '{n} 条会话在跑 RUNNING',
      cFlowing: '流入中 · {rate} 条/秒',
      cStatic: '静止 {sec}s',
      cStaticBare: '静止',
      cSeq: '已收 seq {seq}',
      cLast: '最近一条 {clock}',
      cChannelAlive: '通道活',
      cChannelDead: '通道断',
      cChannelUnknown: '通道 —',
      dActive: '{t} 格中 {a} 格近期有活动',
      dUnknown: '{n} 格不明（{items}）',
      ePending: '待你裁决 PENDING：{n} 件',
      eUnreadable: '待裁决不明（{reason}）',
      ePendingExtra: 'PENDING {n}',
      dash: '—'
    })
  })

  it('D 区常态白名单快照（§2.3 六码，静默侧穷举）', () => {
    expect(D_SILENT_REASONS).toEqual([
      'not_instrumented',
      'no_truth_surface_yet',
      'no_activity_truth_surface_yet',
      'no_heartbeat_surface_yet',
      'probe_not_run',
      'probe_disabled'
    ])
  })

  it('VERDICT_LEXEMES 快照（O-P1P2-3 收口：模板派生，措辞漂移即红）', () => {
    expect([...VERDICT_LEXEMES]).toEqual([
      '全链在位', '项在位 ·', '项不明', '项不在（', '）', '/', '有应答', '不在',
      '不明（问不到）', '最慢', 'ms（', '条会话在跑 RUNNING', '流入中 ·', '条/秒',
      '静止', 's', '已收 seq', '最近一条', '通道活', '通道断', '通道 —', '格中',
      '格近期有活动', '格不明（', '待你裁决 PENDING：', '件', '待裁决不明（',
      'PENDING', '—'
    ])
  })
})

describe('③ 禁用词正则（模板词与代表性输出零命中）', () => {
  it('模板静态词表逐词不命中', () => {
    for (const lex of VERDICT_LEXEMES) {
      expect(lex, `模板词「${lex}」命中禁用词`).not.toMatch(VERDICT_FORBIDDEN_RE)
    }
  })

  it('各面代表性输出不命中', () => {
    const t0 = Date.UTC(2026, 8, 22, 0, 0, 0)
    const outputs = [
      chainHeadline(ALL_PRESENT),
      chainHeadline(WCH_LAZY),
      chainJudgement(KRL_FAILED) ?? '',
      areaAHeadline(A_ROWS_ALL),
      areaAHeadline(A_ROWS_UNKNOWN),
      areaAHeadline(A_ROWS_FAILED),
      areaBHeadline(2),
      areaBHeadline(0),
      areaCHeadline({ ratePerSec: 0.4, seqCursor: 1234, channelAlive: true, lastEventAtMs: null, capturedAtMs: t0 }),
      areaCHeadline({ ratePerSec: 0, seqCursor: null, channelAlive: null, lastEventAtMs: null, capturedAtMs: t0 }),
      areaCHeadline({ ratePerSec: 0, seqCursor: null, channelAlive: false, lastEventAtMs: t0, capturedAtMs: t0 + 42_000 }),
      areaDHeadline(dCells()),
      areaDHeadline(dCells([{ state: 'UNKNOWN', reason: 'probe_unreachable' }])),
      gatePendingVerdict(2, null) ?? '',
      gatePendingVerdict(null, 'probe_not_run') ?? '',
      gatePendingExtra(0),
      gatePendingExtra(null)
    ]
    for (const o of outputs) {
      expect(o, `输出「${o}」命中禁用词`).not.toMatch(VERDICT_FORBIDDEN_RE)
    }
  })
})

describe('④ 面① 仅 UNKNOWN → 判词位 null（H-1 机械钉死）', () => {
  it('WCH 计划内惰性：判词 null，首行只余计数白描（读数）', () => {
    expect(chainJudgement(WCH_LAZY)).toBeNull()
    expect(chainHeadline(WCH_LAZY)).toBe('4 项在位 · 1 项不明')
  })

  it('全在位 / 全 UNKNOWN → 判词均 null', () => {
    expect(chainJudgement(ALL_PRESENT)).toBeNull()
    expect(chainJudgement(CHAIN_MEMBERS.map((m) => ({ member: m, state: 'UNKNOWN' as const })))).toBeNull()
  })
})

describe('⑤ 白名单外码必出判词且如实示人（H-2）', () => {
  it('白名单六码逐个静默 → D 区常态行', () => {
    for (const code of D_SILENT_REASONS) {
      const h = areaDHeadline(dCells([{ state: 'UNKNOWN', reason: code }]))
      expect(h, `白名单码 ${code} 不得触发判词`).not.toContain('格不明')
    }
  })

  it('表外/未预见码逐个必出判词：命中翻译表示译名，未命中原码示人', () => {
    const cases: Array<[string, string]> = [
      ['ECONNRESET', 'ECONNRESET'],
      ['Error: boom', 'Error: boom'],
      ['http_503', '服务端 503'],
      ['bad_endpoint:/healthz', '端点不合法'],
      ['json_parse_failed', '回包解析失败'],
      ['probe_unreachable', '不可达']
    ]
    for (const [code, shown] of cases) {
      const h = areaDHeadline(dCells([{ state: 'UNKNOWN', reason: code }]))
      expect(h, `${code} 必出判词`).toContain('格不明')
      expect(h, `${code} 须示「${shown}」`).toContain(shown)
    }
  })

  it('E 区 pendingCount===null：判词「待裁决不明（译名/原码）」——reason 透传 enabledWhen 原码时如实示原码', () => {
    expect(gatePendingVerdict(null, 'ECONNRESET')).toBe('待裁决不明（ECONNRESET）')
    expect(gatePendingVerdict(null, 'probe_not_run')).toBe('待裁决不明（探针未跑）')
    expect(gatePendingVerdict(null, null)).toBe('待裁决不明（—）')
  })
})

describe('⑥ 链面/A 区判词不含成因词（高-1 成因中立机械钉死）', () => {
  it('链面：单点/复合故障全席位遍历，判词零成因词', () => {
    const states: Array<'UNKNOWN' | 'FAILED'> = ['UNKNOWN', 'FAILED']
    for (const m of CHAIN_MEMBERS) {
      for (const s1 of states) {
        for (const m2 of CHAIN_MEMBERS) {
          for (const s2 of states) {
            const nodes = chain({ [m]: s1, [m2]: s2 })
            const j = chainJudgement(nodes)
            if (j !== null) {
              expect(j, `链判词「${j}」含成因词`).not.toMatch(CAUSE_RE)
              expect(chainHeadline(nodes)).not.toMatch(CAUSE_RE)
            }
          }
        }
      }
    }
  })

  it('A 区：单点/复合故障全成员遍历，headline 零成因词（成因只在有 reason 的面出现）', () => {
    const states: Array<'UNKNOWN' | 'FAILED' | 'ABSENT'> = ['UNKNOWN', 'FAILED', 'ABSENT']
    const members: AreaVerdictRow['member'][] = ['APP', 'KRL', 'BRG', 'RND', 'WCH', 'DEV']
    for (const m of members) {
      for (const s of states) {
        const rows = A_ROWS_ALL.map((r) => (r.member === m ? busRow(m, s, null) : r))
        const h = areaAHeadline(rows)
        expect(h, `A 区「${h}」含成因词`).not.toMatch(CAUSE_RE)
      }
    }
    // 复合：核 FAILED + 桥 UNKNOWN
    const rows = A_ROWS_ALL.map((r) =>
      r.member === 'KRL' ? busRow('KRL', 'FAILED', null) : r.member === 'BRG' ? busRow('BRG', 'UNKNOWN', null) : r
    )
    expect(areaAHeadline(rows)).not.toMatch(CAUSE_RE)
  })
})

describe('§2.4/§2.5 样张逐条对齐', () => {
  it('链首行三态', () => {
    expect(chainHeadline(ALL_PRESENT)).toBe('全链在位')
    expect(chainHeadline(WCH_LAZY)).toBe('4 项在位 · 1 项不明') // 样张勘误：机制 5 席，见文件头
    expect(chainJudgement(KRL_FAILED)).toBe('4 项在位 · 1 项不在（核 KRL）')
  })

  it('A 区三态（ABSENT 静默不计段；判词段存在时省略最慢段）', () => {
    expect(areaAHeadline(A_ROWS_ALL)).toBe('6/6 有应答 · 最慢 21ms（核）')
    expect(areaAHeadline(A_ROWS_UNKNOWN)).toBe('5/6 有应答 · 桥 BRG 不明（问不到）')
    expect(areaAHeadline(A_ROWS_FAILED)).toBe('4/6 有应答 · 核 KRL 不在')
  })

  it('B 区读数', () => {
    expect(areaBHeadline(2)).toBe('2 条会话在跑 RUNNING')
    expect(areaBHeadline(0)).toBe('0 条会话在跑 RUNNING')
  })

  it('C 区流动/静止（静止秒数 = 同快照内 capturedAtMs − lastEventAtMs 推导）', () => {
    expect(
      areaCHeadline({ ratePerSec: 0.4, seqCursor: 1234, channelAlive: true, lastEventAtMs: null, capturedAtMs: 0 })
    ).toBe('流入中 · 0.4 条/秒 · 已收 seq 1234 · 通道活')
    const last = new Date(2026, 8, 22, 2, 30, 25).getTime()
    expect(
      areaCHeadline({ ratePerSec: 0, seqCursor: null, channelAlive: true, lastEventAtMs: last, capturedAtMs: last + 42_000 })
    ).toBe('静止 42s · 最近一条 02:30:25 · 通道活')
    expect(
      areaCHeadline({ ratePerSec: 0, seqCursor: null, channelAlive: null, lastEventAtMs: null, capturedAtMs: 0 })
    ).toBe('静止 · 通道 —')
  })

  it('D 区常态/判词（译名去重 join " / "）', () => {
    const active3 = dCells([
      { state: 'ACTIVE', reason: null },
      { state: 'ACTIVE', reason: null },
      { state: 'ACTIVE', reason: null }
    ])
    expect(areaDHeadline(active3)).toBe('11 格中 3 格近期有活动')
    expect(areaDHeadline(dCells())).toBe('11 格中 0 格近期有活动')
    const flagged2 = dCells([
      { state: 'UNKNOWN', reason: 'field_missing' },
      { state: 'UNKNOWN', reason: 'probe_self_failure' }
    ])
    expect(areaDHeadline(flagged2)).toBe('2 格不明（字段缺 / 探针自败）')
  })

  it('E 区判词位与 extra 读数位分工（===0 判词位静默，读数照常）', () => {
    expect(gatePendingVerdict(2, null)).toBe('待你裁决 PENDING：2 件')
    expect(gatePendingVerdict(0, null)).toBeNull()
    expect(gatePendingExtra(0)).toBe('PENDING 0')
    expect(gatePendingExtra(null)).toBe('PENDING —')
  })

  it('translateReason：精确命中 / 前缀兜底 / 未命中原码', () => {
    expect(translateReason('probe_not_run')).toBe('探针未跑')
    expect(translateReason('http_503')).toBe('服务端 503')
    expect(translateReason('bad_endpoint:/x')).toBe('端点不合法')
    expect(translateReason('ECONNRESET')).toBe('ECONNRESET')
    expect(translateReason('http_5xx')).toBe('http_5xx') // 声明值不冒充实测值，未命中示原码
  })

  it('成因中立点名用显示名（MEMBER_DISPLAY 单源）', () => {
    expect(chainJudgement(KRL_FAILED)).toContain(MEMBER_DISPLAY.KRL)
    expect(areaAHeadline(A_ROWS_UNKNOWN)).toContain(MEMBER_DISPLAY.BRG)
  })
})

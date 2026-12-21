// 显示名词本契约断言（f9 措辞层 P1）——变更档 §2.2/§2.4 冻结物逐项钉死，缺一转红。
// 口径：契约侧事实（CHAIN_SEGMENTS / PROBES / VERDICT_RULE_SET）与词本独立对比，
// 防词本与契约漂移；本测试不 import collector（shared ← collector 单向边界）。
import { describe, it, expect } from 'vitest'
import {
  MEMBER_DISPLAY,
  PANEL_AREA_DISPLAY,
  SOURCE_DISPLAY,
  CHAIN_LINE_LABEL,
  TIMESTAMP_LABEL,
  TOPBAR_LABEL,
  SESSION_LABEL,
  GATE_LABEL,
  BRINGUP_LABEL,
  PROBE_ACTION_PHRASE,
  REASON_ZH,
  REASON_PREFIX_RULES,
  GLOSSARY,
  EVENT_TERM_ZH,
  eventTerm,
  VERDICT_FORBIDDEN_RE,
  BRG_MEANING_LABEL,
  BRG_ACTIVITY_WINDOW_NOTE
} from '../lexicon'
import { CHAIN_SEGMENTS, PROBES, VERDICT_RULE_SET } from '../probesRegistry'
import type { ActivitySource } from '../eventPolicy'
import type { ChainMember, BringupExtraItem } from '../types'

describe('§2.2 链成员显示名（契约逐项覆盖 + 双射）', () => {
  it('CHAIN_SEGMENTS 全部席位 + DEV 逐项有显示名（缺一转红）', () => {
    const ids: Array<ChainMember | BringupExtraItem> = [
      ...CHAIN_SEGMENTS.map((s) => s.member as ChainMember),
      'DEV'
    ]
    expect(ids.length).toBe(6)
    for (const id of ids) {
      expect(MEMBER_DISPLAY[id], `成员 ${id} 缺显示名`).toBeTruthy()
    }
  })

  it('显示名 ↔ 契约码双射：键集合与值集合均无重复', () => {
    const keys = Object.keys(MEMBER_DISPLAY)
    const values = Object.values(MEMBER_DISPLAY)
    expect(new Set(keys).size).toBe(keys.length)
    expect(new Set(values).size).toBe(values.length)
  })

  it('格式钉死：单个中文字 + 空格 + 三字母契约码；中文单字互不相同（主/核/桥/渲/监/启）', () => {
    for (const [code, name] of Object.entries(MEMBER_DISPLAY)) {
      expect(name, `${code} 显示名格式`).toMatch(/^[\u4e00-\u9fa5] [A-Z]{3}$/)
      expect(name.endsWith(` ${code}`), `${code} 显示名须以契约码收尾`).toBe(true)
    }
    const zhChars = Object.values(MEMBER_DISPLAY).map((v) => v.charAt(0))
    expect(new Set(zhChars).size).toBe(zhChars.length)
  })
})

describe('§2.2 面板五区名', () => {
  it('五区逐项双写：中文互异 + 英文互异；A/E 两区定稿抽查', () => {
    const areas = Object.values(PANEL_AREA_DISPLAY)
    expect(areas.length).toBe(5)
    const zh = areas.map((a) => a.zh)
    const en = areas.map((a) => a.en)
    expect(new Set(zh).size).toBe(5)
    expect(new Set(en).size).toBe(5)
    expect(PANEL_AREA_DISPLAY.A).toEqual({ zh: '链位', en: 'PROCESS BUS' })
    expect(PANEL_AREA_DISPLAY.E).toEqual({ zh: '闸门', en: 'GATE' }) // 现状 GATE/HUMAN 收紧为 GATE
  })
})

describe('§2.2 源标签（「察」统一为「监」的一致性修复钉死）', () => {
  it('ActivitySource 五源逐项有标签，格式 中文字/小写短码', () => {
    const sources: ActivitySource[] = ['kernel', 'watcher', 'governance', 'gate', 'session']
    for (const s of sources) {
      expect(SOURCE_DISPLAY[s], `源 ${s} 缺标签`).toMatch(/^[\u4e00-\u9fa5]\/[a-z]+$/)
    }
    expect(SOURCE_DISPLAY.watcher).toBe('监/watcher') // panelModel 现状「察」不得回流
    expect(SOURCE_DISPLAY.governance).toBe('治/gov') // 短码 gov，非全名 governance
    expect(SOURCE_DISPLAY.session).toBe('环/ses') // 短码 ses，非全名 session
  })
})

describe('§2.2 探针动作短语（PROBES 逐项覆盖）', () => {
  it('PROBES 十三条 probeId 逐项有短语（缺一转红），键集合与契约严格相等', () => {
    // 【Guardrail ⑥ 连带论证（probes 1.4.0）】计数锚 11→13 = 契约扩面（registry
    // probes 11→13，新增 HSG-HEALTH / CUI-PRODUCER 两条非链探针）的必然连带，
    // 非放宽——计数钉定本身保留（防止未来无词本增探针），双射断言（下两行）不变。
    const probeIds = PROBES.map((p) => p.id).sort()
    expect(probeIds.length).toBe(13)
    expect(Object.keys(PROBE_ACTION_PHRASE).sort()).toEqual(probeIds)
    for (const id of probeIds) {
      expect(PROBE_ACTION_PHRASE[id].length, `探针 ${id} 短语为空`).toBeGreaterThan(1)
    }
  })
})

describe('§2.4 成因码翻译表（冻结名册 + 实测值域覆盖）', () => {
  it('值集合互异（一码一译）', () => {
    const values = Object.values(REASON_ZH)
    expect(new Set(values).size).toBe(values.length)
  })

  it('覆盖 orchestrator 字面量产码 + verdictRuleSet 可直出 observation + executors HTTP 层 + 契约具名码', () => {
    const mustHave = [
      // orchestrator.ts:730/735/740/747/757/759/792/794/798/799 字面量产码
      'probe_not_run',
      'not_instrumented',
      'field_missing',
      'no_truth_surface_yet',
      'no_activity_truth_surface_yet',
      'no_heartbeat_surface_yet',
      'payload_shape_mismatch',
      'probe_no_data',
      'probe_disabled',
      // probes.registry.json verdictRuleSet 六 observation 中可作 reason 回落直出者
      'tcp_refused',
      'tcp_timeout',
      'probe_self_failure',
      // executors.ts:33/39/48 HTTP 层实测码（http_5xx 是声明值，实测形态为 http_<status>）
      'json_parse_failed',
      'payload_not_object',
      'http_500',
      // snapshot.schema.json:83 具名
      'probe_unreachable',
      // orchestrator.ts:168 竞速
      'collector_timeout_race'
    ]
    for (const code of mustHave) {
      expect(REASON_ZH[code], `成因码 ${code} 缺翻译`).toBeTruthy()
    }
  })

  it('verdictRuleSet 声明值全量核对：表外声明值仅允许 http_5xx（前缀规则不冒充实测值）', () => {
    const declared = Object.keys(VERDICT_RULE_SET)
    const uncovered = declared.filter((d) => !(d in REASON_ZH))
    expect(uncovered).toEqual(['http_5xx'])
    expect(REASON_PREFIX_RULES[0].re.test('http_5xx')).toBe(false)
  })

  it('前缀规则：http_<status> 与 bad_endpoint:* 兜底可译', () => {
    const http = REASON_PREFIX_RULES[0].re.exec('http_503')
    expect(http?.[1]).toBe('503')
    expect(REASON_PREFIX_RULES[0].zh(http as RegExpMatchArray)).toBe('服务端 503')
    expect(REASON_PREFIX_RULES[1].re.test('bad_endpoint:/healthz')).toBe(true)
  })
})

describe('§2.4 释文表（hover 词本，P4 消费）', () => {
  it('§2.4 八词逐项在册（缺一转红）', () => {
    const terms = [
      '脉距 PULSE AGE',
      '不明 UNKNOWN',
      '不在 FAILED',
      '不适用 ABSENT',
      '定格',
      'seq',
      '探于 / 采于',
      '没有在等你裁决的事'
    ]
    for (const term of terms) {
      expect(GLOSSARY[term], `释文缺「${term}」`).toBeTruthy()
    }
  })

  it('释文（键+值）不含禁用词——定稿文本与判词同纪律', () => {
    for (const [term, text] of Object.entries(GLOSSARY)) {
      expect(`${term}${text}`, `释文「${term}」命中禁用词`).not.toMatch(VERDICT_FORBIDDEN_RE)
    }
  })
})

describe('§2.2/§2.5 名词碎片（链线/时刻/顶栏/会话/闸门/卡题）', () => {
  it('链线三词逐字冻结（两态键与 ChainLineState 对齐）', () => {
    expect(CHAIN_LINE_LABEL).toEqual({
      pulseAge: '脉距 PULSE AGE',
      continuous: '通路连续 CONT.',
      broken: '通路断续 BROKEN'
    })
  })

  it('时刻/顶栏/会话/闸门/卡题逐字冻结', () => {
    expect(TIMESTAMP_LABEL).toEqual({ probedAt: '探于', capturedAt: '采于' })
    expect(TOPBAR_LABEL.uptime).toBe('已活 UPTIME')
    expect(SESSION_LABEL).toEqual({ main: '主会话 SES', child: '子会话 CHD' })
    expect(GATE_LABEL).toEqual({ lockRoot: '锁定根 LOCK ROOT', last: '末条 LAST' })
    expect(BRINGUP_LABEL).toEqual({ title: 'BLACK BOX · 亮灯 IGNITION', skip: '跳过 SKIP' })
  })
})

describe('事件词眼翻译表（人类指令 2026-09-22：长英文换中文，短词保留）', () => {
  it('快照钉死 + 值互异（一码一译）', () => {
    expect(Object.keys(EVENT_TERM_ZH).length).toBe(8)
    const values = Object.values(EVENT_TERM_ZH)
    expect(new Set(values).size).toBe(values.length)
    expect(EVENT_TERM_ZH).toEqual({
      permission_裁决: '裁决',
      状态_标注: '标注',
      'accepted:awaiting_human': '受理·待人裁',
      'human_decision:decision_approved': '人裁·已批',
      'dispatch:dispatching': '派发中',
      'execution_started:executing': '执行中',
      'execution_result:execution_succeeded': '执行成',
      'execution_result:execution_failed': '执行败'
    })
  })

  it('eventTerm 查表：命中译 / 表外原码（短词 allow/deny/stream/tool 不在表 = 保留）', () => {
    expect(eventTerm('permission_裁决')).toBe('裁决')
    expect(eventTerm('accepted:awaiting_human')).toBe('受理·待人裁')
    expect(eventTerm('allow')).toBe('allow')
    expect(eventTerm('deny')).toBe('deny')
    expect(eventTerm('stream')).toBe('stream')
    expect(eventTerm('unseen_future_value')).toBe('unseen_future_value')
  })
})

describe('§2.4 禁用词正则口径', () => {
  it('命中建议性措辞；不命中判词冻结用词', () => {
    for (const bad of ['建议检查', '应该重启', '请稍等', '危险', '恢复正常', '注意'])
      expect(bad, `${bad} 应命中`).toMatch(VERDICT_FORBIDDEN_RE)
    for (const ok of ['在位', '不在', '不明', '问不到', '待你裁决', '静止 42s'])
      expect(ok, `${ok} 不应命中`).not.toMatch(VERDICT_FORBIDDEN_RE)
  })
})

describe('BRG 活动窗注记词本（20261216 方案 A：ACTIVE/IDLE = 近 10s 活动窗，非桥存活判据）', () => {
  it('BRG 可读语义注记仅映射 ACTIVE/IDLE', () => {
    expect(BRG_MEANING_LABEL).toEqual({ ACTIVE: '在位·活跃', IDLE: '在位·空闲' })
  })

  it('活动窗说明进 GLOSSARY 且不含禁用词', () => {
    expect(BRG_ACTIVITY_WINDOW_NOTE).toContain('10s')
    expect(BRG_ACTIVITY_WINDOW_NOTE).toContain('桥存活')
    expect(BRG_ACTIVITY_WINDOW_NOTE).not.toMatch(VERDICT_FORBIDDEN_RE)
    expect(GLOSSARY['ACTIVE/IDLE 活动窗']).toBe(BRG_ACTIVITY_WINDOW_NOTE)
  })
})

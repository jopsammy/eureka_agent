/**
 * 显示名词本（f9 措辞层 P1）——人读面显示名唯一数据源。
 *
 * 冻结依据：变更档 20260922_模块10_blackbox措辞层设计.md §2.2 命名总表 + §2.4 词表
 * （P0 人类 [V] 批准冻结，GN-004 第 3 轮 H-1/H-2 闭合）。
 *
 * 纪律（depDag ① 边界 + M-3 主标识规则）：
 *  - 本文件 = 纯数据 + 纯正则常量：零 Electron / 零 Node API、零时钟、零 I/O。
 *  - 呈现层映射：public/schema/blackbox/probes.registry.json 的 chainSegments.label 与
 *    registry.contract.test.ts 一字不改；本词本只供人读面（界面 + 导出 README.txt），
 *    机器面（snapshot.json / timeline.jsonl / 契约本身）保持契约原值。
 *  - 三面态词不在本词本：面①/面② 压缩词沿用 compress.ts（FACE1_LABEL 等），
 *    面③ 状态列沿用五态英文原名——I4 三面词表的唯一权威在 compress.ts。
 *  - 逐项覆盖与双射由 src/shared/__tests__/lexicon.test.ts 钉死（缺一转红）。
 */
import type { ChainLineState, ChainMember, BringupExtraItem } from './types'
import type { ActivitySource } from './eventPolicy'

// ---------- §2.2 命名总表 ----------

/** 链成员 + A 区第 6 行（DEV）显示名：单个中文字 + 空格 + 三字母契约码（人读面双写） */
export const MEMBER_DISPLAY: Readonly<Record<ChainMember | BringupExtraItem, string>> = {
  APP: '主 APP',
  KRL: '核 KRL',
  BRG: '桥 BRG',
  RND: '渲 RND',
  WCH: '监 WCH',
  DEV: '启 DEV'
} as const

/** 面板五区名接口（拼接形态 `A · 链位 / PROCESS BUS`） */
export interface PanelAreaLabel {
  readonly zh: string
  readonly en: string
}

/** 面板五区名（区码 → 中文短名 + 英文名；E 区现状 GATE/HUMAN 定稿收紧为 GATE） */
export const PANEL_AREA_DISPLAY: Readonly<Record<'A' | 'B' | 'C' | 'D' | 'E', PanelAreaLabel>> = {
  A: { zh: '链位', en: 'PROCESS BUS' },
  B: { zh: '语环', en: 'SESSION RING' },
  C: { zh: '事件', en: 'EVENT FLOW' },
  D: { zh: '模块', en: 'MODULE MATRIX' },
  E: { zh: '闸门', en: 'GATE' }
} as const

/** 时间轴 / 直方图分源源标签（现状 核/察/治/阀/环 → 定稿中英双写；「察」统一为「监」） */
export const SOURCE_DISPLAY: Readonly<Record<ActivitySource, string>> = {
  kernel: '核/kernel',
  watcher: '监/watcher',
  governance: '治/gov',
  gate: '阀/gate',
  session: '环/ses'
} as const

/** 链线词表接口（脉距为量纲名；两态键与 ChainLineState 对齐） */
export interface ChainLineLabel {
  readonly pulseAge: string
  readonly continuous: string
  readonly broken: string
}

/** 链线三词（契约两态直译；判定阈值见 probesRegistry.THRESHOLDS.T_PATH_OK_MS） */
export const CHAIN_LINE_LABEL: ChainLineLabel = {
  pulseAge: '脉距 PULSE AGE',
  continuous: '通路连续 CONT.',
  broken: '通路断续 BROKEN'
} as const

/** 时刻词（值 + 值的时刻才是完整真相） */
export const TIMESTAMP_LABEL = {
  probedAt: '探于',
  capturedAt: '采于'
} as const

// ---------- BRG 桥态可读注记（2026-12-16 方案 A；契约/五态不变） ----------

/**
 * BRG 行面③ 可读语义注记（仅补注于五态原名之侧，不替换 state/label、不改底层数据链）：
 * N1 `T_idle_ms=10000` 决定 ACTIVE/IDLE 是「近 10s 有无核事件」的活动窗区分，
 * 不等于桥存活/故障。UNKNOWN/FAILED/ABSENT 不在此表（错就是错，不加存活美化）。
 */
export const BRG_MEANING_LABEL: Readonly<Partial<Record<'ACTIVE' | 'IDLE', string>>> = {
  ACTIVE: '在位·活跃',
  IDLE: '在位·空闲'
} as const

/** ACTIVE/IDLE 活动窗释文（外头链 tooltip 与面板 BRG 行 tooltip 共用唯一文本；禁含建议性措辞） */
export const BRG_ACTIVITY_WINDOW_NOTE =
  'ACTIVE/IDLE 按近 10s 内是否收到核事件判定（活动窗）；不等于桥存活。桥存活看 N1 /healthz 应答与 channel / checked 读数'

/** 顶栏词 */
export const TOPBAR_LABEL = {
  uptime: '已活 UPTIME'
} as const

/** B 区会话行词（七态英文名保留在态位，不在此表） */
export const SESSION_LABEL = {
  main: '主会话 SES',
  child: '子会话 CHD'
} as const

/** E 区 extra 读数名（锁定根值恒为 0/1 条治理事实，读数非判词） */
export const GATE_LABEL = {
  lockRoot: '锁定根 LOCK ROOT',
  last: '末条 LAST'
} as const

/** 启动演出卡题与按钮（样张逐字定稿） */
export const BRINGUP_LABEL = {
  title: 'BLACK BOX · 亮灯 IGNITION',
  skip: '跳过 SKIP'
} as const

/**
 * 探针动作短语（演出行 `桥 BRG · 桥接注册` 的动作段；P3 演出接线消费）。
 * 来源：N1「桥接注册」为样张定稿；其余八条按同风格新拟（phase 直译 / target 提炼），
 * P3 样张接线时随演出实测复核（变更档 §2.3 复核触发器同款纪律）。
 */
export const PROBE_ACTION_PHRASE: Readonly<Record<string, string>> = {
  N1: '桥接注册', // phase: BRIDGE REGISTERED（样张定稿）
  'KRL-HEALTH': '核就绪', // phase: KERNEL READY
  N5: 'API 监听', // phase: API LISTENING
  N6: '界面挂载', // phase: UI MOUNTED
  N7: 'VITE 就绪', // phase: VITE READY
  'WCH-HEARTBEAT': '监已上线', // phase: WATCHER ONLINE（演出不含监，供 A 区/导出消费）
  N2: '单元活动盘点', // target: 各 Unit 真实末次活动时间戳
  N3: '账本尾部', // target: 治理账本尾部最近 200 条
  N4: '裁决清单', // target: 待人类裁决清单
  'BRG-HIST-ERRSEM': '历史错误语义', // 1.1.0〔E35〕target: 桥历史端点错误语义分支（无效 id → 502/504 fail-closed）
  'BRG-ABORT-ERRSEM': '中断错误语义', // 1.1.0〔E35〕target: 桥中断（abort）端点错误语义分支
  'HSG-HEALTH': '星轨存活', // probes 1.4.0 非链探针（phase: HSG READY）
  'CUI-PRODUCER': '判官存活' // probes 1.4.0 非链探针（phase: CUI PRODUCER）
} as const

// ---------- §2.4 成因码翻译表 ----------

/**
 * 成因码中文翻译表（§2.4 冻结名册；可选翻译：命中则译，未命中一律示原码——fail-visible）。
 * 键值来源：orchestrator.ts 字面量产码 + verdictRuleSet observation + executors.ts HTTP 层
 * + snapshot.schema.json 具名 `probe_unreachable`。表外码（如 ECONNRESET / String(e)）不收，
 * 示原码即为正确行为。翻译函数本体在 verdictCopy.ts（P2）。
 */
export const REASON_ZH: Readonly<Record<string, string>> = {
  not_instrumented: '未自报',
  no_truth_surface_yet: '无真相面',
  no_activity_truth_surface_yet: '无活动面',
  no_heartbeat_surface_yet: '无心跳面',
  probe_not_run: '探针未跑',
  probe_disabled: '探针停用',
  probe_no_data: '无数据回包',
  payload_shape_mismatch: '回包形状不符',
  json_parse_failed: '回包解析失败',
  payload_not_object: '回包非对象',
  field_missing: '字段缺',
  probe_self_failure: '探针自败',
  probe_unreachable: '不可达',
  collector_timeout_race: '采集竞速超时',
  tcp_timeout: '超时未应答',
  tcp_refused: '拒绝连接',
  http_500: '服务端 500'
} as const

/** 前缀形态规则（表外兜底翻译；翻译函数本体在 verdictCopy.ts，P2） */
export interface ReasonPrefixRule {
  readonly re: RegExp
  readonly zh: (match: RegExpMatchArray) => string
}

export const REASON_PREFIX_RULES: readonly ReasonPrefixRule[] = [
  { re: /^http_(\d+)$/, zh: (m) => `服务端 ${m[1]}` },
  { re: /^bad_endpoint:/, zh: () => '端点不合法' }
] as const

// ---------- §2.4 释文表（仅 hover，P4 接线） ----------

/** hover 释文表（§2.4 逐条定稿；仅悬停就地消费，不常驻、不新增浮窗） */
export const GLOSSARY: Readonly<Record<string, string>> = {
  '脉距 PULSE AGE':
    '定义：距上一次心跳过去多久。量纲：秒（保留 0.1s）。真相源：本地计时，不采信被观测者自报。判定：≤1.5s（判据线 T_path_ok_ms）判通路连续 CONT.，否则通路断续 BROKEN。误读：脉距变大 ≠ 变慢，只说明心跳间隔变长',
  '不明 UNKNOWN': '问不到（超时 / 未启用 / 无暴露面 / 字段缺）。不等于它在，也不等于它坏了',
  '不在 FAILED':
    '确证失效（拒绝连接或服务端报错）。本系统唯一敢断言"它不在"的态。释：具体成因只在有成因字段的面（D 区 / E 区 / 导出包）出现，链面与 A 区不断言成因',
  '不适用 ABSENT': '按当前形态它本就不该参与（契约 enabledWhen 未满足）',
  定格: '视窗内没有新事件，画面停住。释：定格是"它没在动"的证据，不是卡死；通道死活由「通道 活/断」单独承担',
  seq: '治理事件流的递增游标，用于核对导出包覆盖到哪一帧',
  '探于 / 采于': '探于是该行探活的时刻；采于是该区快照的采集时刻。值 + 值的时刻才是完整真相',
  '没有在等你裁决的事': 'PENDING 0 的白话读法（E 区 hover 释文，非常驻）',
  'ACTIVE/IDLE 活动窗': BRG_ACTIVITY_WINDOW_NOTE
} as const

// ---------- C 区事件词眼（人类指令 2026-09-22：长英文换中文求干练，短词保留） ----------

/**
 * 事件词眼翻译表——确认会发生的值域（实机实证：治理账本 type/decision）。
 * 短英文（allow/deny/stream/tool/burst/gate/session）不入表 = 保留原样；
 * 表外一切值（含未预见的账本 decision）一律示原码（fail-visible，先例同成因码表）。
 * `execution_result:execution_failed` 为对称预置（succeeded 已实证，failed 未实证但同型）。
 */
export const EVENT_TERM_ZH: Readonly<Record<string, string>> = {
  // 治理账本 type（中英混合长词 → 单词中文）
  permission_裁决: '裁决',
  状态_标注: '标注',
  // 治理账本 decision 枚举（长英文 snake:camel → 紧凑中文）
  'accepted:awaiting_human': '受理·待人裁',
  'human_decision:decision_approved': '人裁·已批',
  'dispatch:dispatching': '派发中',
  'execution_started:executing': '执行中',
  'execution_result:execution_succeeded': '执行成',
  'execution_result:execution_failed': '执行败'
} as const

/** 事件词眼查表（表外示原码） */
export function eventTerm(term: string): string {
  return EVENT_TERM_ZH[term] ?? term
}

// ---------- §2.4 机械断言口径 ----------

/** 判词禁用词正则（§2.4 冻结口径；verdictCopy 全部判词文本不得命中，P2 钉死） */
export const VERDICT_FORBIDDEN_RE = /建议|应该|请|危险|正常|注意|抱歉|稍等/

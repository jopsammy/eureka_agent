/**
 * 模块10 shared/ 基础类型（f9 P2 骨架）。
 *
 * 纪律：shared/ 零 Electron、零 Node 特有 API（主进程/渲染层/测试三上下文通用），
 * 由 src/shared/__tests__/depDag.assert.test.ts 机械化钉死。
 * 语义唯一权威 = 融合稿 §2.1/§2.5/§4.3 + public/schema/blackbox/ 四契约 @1.0.0。
 */

/**
 * 五态词表（融合稿 §2.1 唯一权威；三面呈现不得另起词表）。
 *
 * canonical 词汇边界（2026-12-15 anyaforger-full-wiring U1b）：
 * - 五态是**探针/观测判定**词表，不是 canonical 四轴（lifecycle/liveness/suspend_kind/transport），
 *   也不承载 `terminal_resumable` 语义；
 * - `UNKNOWN` = 观测未知/不可判定（unknown≠dead；不是死亡证据，不压会话终态）；
 * - `FAILED` = 探针判定失败（`tcp_refused`/`http_5xx` 等；不冒充 canonical `lifecycle=failed`）；
 * - 模块10 黑盒仅观察/非关键路径，不参与运行期防呆，不构成死亡证据源。
 */
export type FiveState = 'ACTIVE' | 'IDLE' | 'ABSENT' | 'UNKNOWN' | 'FAILED'

/** 五态 canonical 边界声明（机判可读；每条均为非 lifecycle/非终态/非死亡证据）。 */
export interface FiveStateCanonicalBoundary {
  readonly domain: 'probe_observation'
  readonly canonicalLifecycle: 'not_applicable'
  readonly terminal: false
  readonly deathEvidence: false
  readonly note: string
}

/**
 * 五态 → canonical 边界说明表（仅声明/呈现对齐；不产生任何处置能力）。
 */
export const FIVE_STATE_CANONICAL_BOUNDARY: Readonly<Record<FiveState, FiveStateCanonicalBoundary>> = {
  ACTIVE: {
    domain: 'probe_observation',
    canonicalLifecycle: 'not_applicable',
    terminal: false,
    deathEvidence: false,
    note: '探针观测成功且活动（观测态；不是 canonical lifecycle）'
  },
  IDLE: {
    domain: 'probe_observation',
    canonicalLifecycle: 'not_applicable',
    terminal: false,
    deathEvidence: false,
    note: '探针观测成功但空闲（观测态；不是 canonical lifecycle）'
  },
  ABSENT: {
    domain: 'probe_observation',
    canonicalLifecycle: 'not_applicable',
    terminal: false,
    deathEvidence: false,
    note: 'enabledWhen 声明不适用（观测态；不是 canonical lifecycle）'
  },
  UNKNOWN: {
    domain: 'probe_observation',
    canonicalLifecycle: 'not_applicable',
    terminal: false,
    deathEvidence: false,
    note: '观测未知/不可判定（unknown≠dead；不是死亡证据，不压终态）'
  },
  FAILED: {
    domain: 'probe_observation',
    canonicalLifecycle: 'not_applicable',
    terminal: false,
    deathEvidence: false,
    note: '探针判定失败（tcp_refused/http_5xx 等；不冒充 canonical lifecycle failed）'
  }
}

/** 探针观测事实（probes.schema.json verdictRuleSet 的 observation 值域） */
export type Observation =
  | 'tcp_refused'
  | 'tcp_timeout'
  | 'http_5xx'
  | 'probe_self_failure'
  | 'field_missing'
  | 'not_instrumented'

/** 面① 链节点压缩词（§2.5 compress 值域；与五态不同词表，不得混写） */
export type ChainNodeVisual = 'present' | 'unknown' | 'failed'

/** 链线两态（§4.3：两态穷尽，不存在第三种链线形态；第三态登记为融合稿 §十二 #13 未来精化项） */
export type ChainLineState = 'continuous' | 'broken'

/** 链成员码（§4.2 权威链序；资格在编译期确定，永不为 ABSENT） */
export type ChainMember = 'APP' | 'KRL' | 'BRG' | 'RND' | 'WCH'

/** 演出第 6 项（非链成员，§5.3：DEV 追加末尾，不占链位、不计入分母） */
export type BringupExtraItem = 'DEV'

/** 探针种类（probes.schema.json kind 值域） */
export type ProbeKind = 'http' | 'tcp' | 'internal'

/** 节拍层级（融合稿 §九：三层级必须分开，不得混称） */
export type CadenceTier = 1 | 2 | 3

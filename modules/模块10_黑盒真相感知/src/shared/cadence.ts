/**
 * 节拍模型与性能预算常量（融合稿 §九 冻结值的可执行形态）。
 *
 * 三个节拍层级必须分开，不得混称（§九）：面板收起降频**不得**饿死常驻链——
 * 链在顶栏一直可见，不随面板收起而消失。
 *
 * | 层级 | 值         | 随面板开合变化？ |
 * | ① pulse 节拍（不可见） | 恒 500ms | 不变（一变即幂等自破） |
 * | ② 链层采样（5 个链成员探针） | 恒 500ms | 永不降频 |
 * | ③ 面板专属探针/细项 | 展开 500ms / 收起停采 | 可变 |
 *
 * 面板收起时释放的是「订阅」（snapshot 订阅归零），不是链层采样；
 * 收起后总订阅数 = 1（链层：chain 帧 + pulse 常驻），不是 0。
 */

/** ① pulse 节拍间隔（恒定；PULSE AGE 的基准源） */
export const PULSE_INTERVAL_MS = 500 as const
/** ② 链层采样间隔（恒定，永不降频） */
export const CHAIN_SAMPLE_INTERVAL_MS = 500 as const
/** ③ 面板专属探针采样间隔（仅展开时；收起停采） */
export const PANEL_SAMPLE_INTERVAL_MS = 500 as const

/** 常驻订阅（链层：pulse + chain，面板开合均不释放） */
export const RESIDENT_SUBSCRIPTIONS = ['pulse', 'chain'] as const
/** 面板专属订阅（收起即归零） */
export const PANEL_SUBSCRIPTION = 'snapshot' as const

/**
 * 当前应存活的订阅清单（纯函数）。
 * 收起 → 仅链层（总订阅数 = 1 个链层面）；展开 → 链层 + snapshot。
 */
export function activeSubscriptions(panelOpen: boolean): readonly string[] {
  return panelOpen ? [...RESIDENT_SUBSCRIPTIONS, PANEL_SUBSCRIPTION] : RESIDENT_SUBSCRIPTIONS
}

// ---------- 其余预算（§九；本批为常量钉死，逐项可断言判据在 T4/T5/T6 落地） ----------

/** HTTP 探针超时（registry probes 的 http 条目同为 300ms） */
export const HTTP_PROBE_TIMEOUT_MS = 300 as const
/** HTTP 探针并发上限（轮内串行分片，避免同时打） */
export const HTTP_PROBE_CONCURRENCY_MAX = 3 as const
/** TCP 探针超时（dev-only；生产该探针为 ABSENT，不执行） */
export const TCP_PROBE_TIMEOUT_MS = 200 as const
/** 事件缓冲：可见 200 行 / 内存 2000 行（有界环形——有界是硬要求，不是优化） */
export const EVENT_BUFFER_VISIBLE_LINES = 200 as const
export const EVENT_BUFFER_MEMORY_LINES = 2000 as const
/**
 * watcher 帧聚合窗（2026-09-20 人类指令，变更档 20260920_模块10_启动噪声与事件聚合.md §2.2）：
 * 窗口内连续帧原位合并为一行（×N 计数）；断流超窗后下一帧开新行。IDE 打开时事件流
 * 恒定只占 1 行，WCH 活跃真相由 heartbeat/M9/noteActivity 承载——事件流只留聚合摘要。
 */
export const WATCHER_COALESCE_WINDOW_MS = 3_000 as const
/**
 * 单帧 payload 哨兵上限（超限即说明设计跑偏——无界膨胀显著跳闸，空气开关语义）。
 *
 * 定标（20260921_模块10_帧预算哨兵值重设计 §一，2026-09-21 人类"空气开关"裁决）：
 * - 49152B = 48KB = 6×8192（旧哨兵 8192 因事件流升级为满窗瀑布演出后结构性超载而重定标）
 * - 正常负载结构性上界 ≈43.5KB = 200 行×176B 宽行上界（实测 max 147B×1.2 安全系数）
 *   + 会话环契约上界 30 行 ≈3.9KB + 直方图 30 桶全活跃 ≈2KB + 固定区 ≈2.5KB
 * - 哨兵 = 上界 × 1.10 余量：满载（200 宽行 + 全会话 + 直方图全活跃）通过，
 *   无界膨胀（事件内存窗 2000 行泄出 ≈170KB、sessionRing 失控、行宽超限）显著跳闸
 *   —— overBudget 上报 + top 分区自证链路（runtime.ts）不变。
 * 锚定纪律：本次重定标的锚 = 结构性上界算式（非负载观测值），防"哨兵值随负载追涨"。
 */
export const FRAME_PAYLOAD_MAX_BYTES = 49152 as const

// ---------- 会话环有界视图（snapshot 1.1.0，2026-09-20 人类裁决：计数=全量真相，行=窗口视图） ----------

/** 会话环总窗（条）：30×~132B ≈ 4KB（48KB 哨兵定标的会话环分项上界，见 FRAME_PAYLOAD_MAX_BYTES） */
export const SESSION_RING_WINDOW_MAX = 30 as const
/** A 层（在跑）上界：面向未来大规模多 agent 并行，帧体量与真实会话数解耦 */
export const SESSION_RING_ACTIVE_MAX = 64 as const
/** B 层（余温）上界 */
export const SESSION_RING_WARM_MAX = 16 as const
/** 余温窗：updated_at 距今 ≤5min 视为近期活跃过 */
export const SESSION_WARM_WINDOW_MS = 300_000 as const

// ---------- 治理待裁决新鲜窗（症状③根治，2026-09-21 人类裁决方案A：消费侧新鲜窗口过滤） ----------

/**
 * N4 待裁决清单的新鲜窗口（48h = 2×当日窗口余量）。
 *
 * 定标（air-gap 式成文，2026-09-21 人类裁决）：
 * - 锚点 1：人类对 L3 请示的合理响应上限——实测真实请示均当日闭环，48h = 2×当日窗口；
 * - 锚点 2：现存陈账（自动化测试遗留、状态机停在 awaiting_human 无消账出口）最新一条
 *   已 17 天，远超窗口——窗口只负责淡出「老而不决」，不会误伤任何真实请示；
 * - 窗口语义：只淡出「老而不决」，绝不抑制新请示显示（新请示必然新鲜）；
 *   顶栏 pendingCount>0 才显示，0 则自然消失（陈账不催办）。
 * 消费侧过滤（不动 u0、不动 public/ 契约、不动 snapshot schema）。
 */
export const GOVERNANCE_FRESH_WINDOW_MS = 172_800_000 as const // 48h = 48 * 60 * 60 * 1000

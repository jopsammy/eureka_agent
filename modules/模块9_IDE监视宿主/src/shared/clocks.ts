/**
 * clocks.ts——模块9 全部窗口常量单点（增强C §C2.2「常量集中 + 每条带依据注释是
 * 标定纪律的物理载体」；v3 §2.8 标定纪律：后续所有调窗只改这里）。
 *
 * 每条常量必须带设计档依据注释；无依据的拍脑袋常量按 popper-sword 退回。
 * 契约投影关系：带 [schema] 标记的常量是 host_protocol.schema.json ConfigPayload
 * default 的本地镜像（协议下发优先，本文件为缺省值/不经协议下发项的权威）。
 */

/** [schema ConfigPayload.debounceMs default=100, range 10-1000]
 *  子进程内 Debouncer 合批窗口。依据 = 现状 fsEventDebouncer 窗原样
 *  （cherry src/main/services/idepanel/fsEventDebouncer.ts FS_EVENT_DEBOUNCE_MS=100，
 *  设计书 v2 E1.3 验收②）；风暴期 fs.watch 降级形态由本窗吸收（增强B F-5）。 */
export const DEBOUNCE_MS = 100

/** [schema ConfigPayload.heartbeatIntervalMs default=2000, range 500-10000]
 *  心跳周期（子→主 heartbeat）。依据 = 看门狗判挂窗口的三等分（3×2s=6s 判挂）。 */
export const HEARTBEAT_INTERVAL_MS = 2000

/** 判挂阈值：连续 6s = 3×心跳周期无 heartbeat 判子进程挂死。
 *  [schema HeartbeatPayload.seq 描述「判挂 6s = 3 周期无心跳，看门狗标定」]
 *  不经协议下发（schema 原文：「看门狗侧标定，clocks.ts 单点」）。 */
export const WATCHDOG_HANG_THRESHOLD_MS = 3 * HEARTBEAT_INTERVAL_MS

/** [schema ConfigPayload.revalidateIntervalMs default=5000, range 1000-60000]
 *  InterestRevalidator 兴趣集电平复验周期。依据 = 增强B B1.4「5s 复验地板」兜底基线；
 *  G-1a 实测已回填（stat100.jsonl，真实树 100 路径 stat-only：顺序 4.19-8.22ms /
 *  并发 ~1ms / per-path 0.042-0.082ms）——T=5s 周期占空比 ~0.1%（≪2% 预算）成立，
 *  数值维持 5000 不调（baseline_table.md §四结论）。 */
export const REVALIDATE_INTERVAL_MS = 5000

/** [schema ConfigPayload.revalidateMaxPaths default=100, range 1-1000]
 *  兴趣集路径上限；超出截断 + log，截断部分退化到事件+消费即读盘口径
 *  （增强B B3.1 InterestRevalidator 行）。 */
export const REVALIDATE_MAX_PATHS = 100

/** ack 超时：主→子控制消息回执 5s 未达计入健康判定。
 *  [schema AckPayload 描述「主进程 ack 超时 5s 计入健康判定（增强B B3.1
 *  WatcherHostClient 行：无悬挂 await 是设计约束）」]。 */
export const ACK_TIMEOUT_MS = 5000

/** [schema ShutdownPayload.graceMs default=2000, range 0-30000]
 *  优雅退出宽限：子进程先 unwatchAll（增强B N-13 退出期路径）再 process.exit；
 *  超时主进程 kill() 强杀。 */
export const SHUTDOWN_GRACE_MS = 2000

/** 引擎自检 scanMs 拒绝窗：scanMs > 1s 判后端不可用（fail-visible）。
 *  [schema EngineSelfCheckPayload.scanMs 描述「标定依据 1s < 2.05s 实测拒绝窗，
 *  clocks.ts 单点，B0 断言『subscribe 生效后端』行为侧判据」]——2.05s 为 RC-3
 *  端点拒绝实测形态，1s 拒绝窗留足安全边。 */
export const ENGINE_SELF_CHECK_SCAN_REJECT_MS = 1000

/** 单帧 content 上限 2MB（既有闸门原样）。
 *  [schema FrameBatchPayload.frames 描述「单帧 content ≤2MB（既有闸门）」]。 */
export const FRAME_CONTENT_MAX_BYTES = 2 * 1024 * 1024

/** 单批 frame-batch 封送上限 2MB（增强B P-2「大帧封送成本随帧大可测」的显式
 *  策略载体）：与单帧 content 闸门同阈值——策略 = 超限分片（零截断零丢帧，
 *  单帧自身逼近上限时独占一批），实现与断言见 host/pipeline/frameEmitter.ts。 */
export const FRAME_BATCH_MAX_BYTES = 2 * 1024 * 1024

/** expectWrite 预期写吸收窗口：面板自身写盘登记后，窗口内该路径首个 fs-event
 *  被 Guard 吸收（不造成重建回环，设计书 v2 E2 语义）。依据 = G-1a M-d 帧延迟
 *  实测（C3 real p99=171.62ms / max 172.71ms）——2000ms ≈ 12× p99 余量，且 =
 *  1 个心跳周期量级，人类连续两次保存的间隔远超此窗（不误吸收真实外部变更）。 */
export const EXPECT_WRITE_WINDOW_MS = 2000

/** 崩溃签名连发阈值：连发 2 次 3221226505 触发看门狗自动切 js-early-exit。
 *  [schema ConfigPayload.ignoreMode 描述「#250 崩溃签名连发时看门狗自动切本档
 *  （B2.3-R2③）」；FaultReportPayload.kind=crash-signature 描述同口径]。 */
export const CRASH_SIGNATURE_SWITCH_THRESHOLD = 2

/** 看门狗重启退避基数：第 n 次连续失败的重启延迟 = BASE × 2^(n-1)（ capped 于
 *  MAX）。依据 = 1s 为半个心跳周期（2s），既避开崩溃后的即时反弹风暴，又不让
 *  恢复等待超过一个判挂窗（6s）量级；不经协议下发（看门狗侧标定，同
 *  WATCHDOG_HANG_THRESHOLD_MS 口径）。 */
export const WATCHDOG_RESTART_BACKOFF_BASE_MS = 1000

/** 看门狗重启退避封顶：防连续失败下指数退避无界增长（30s = 5×判挂窗，
 *  人类可感知的最大恢复等待量级内）。 */
export const WATCHDOG_RESTART_BACKOFF_MAX_MS = 30_000

/** QUIESCED 熔断阈值：连续重启失败达到 5 次进入熔断态（停止自动重启，显式
 *  上报等待人工/显式恢复）。依据 = 退避序列 1+2+4+8+16=31s 的重试风暴上限；
 *  与 CRASH_SIGNATURE_SWITCH_THRESHOLD=2 分层——崩溃签名连发 2 次先切
 *   js-early-exit（病因明确的定向处置），通用失败 5 次才熔断（病因不明的
 *  兜底止血）。不经协议下发。 */
export const WATCHDOG_QUIESCE_AFTER_CONSECUTIVE_FAILURES = 5

/** fingerprint-mirror 周期性快照间隔（G-5 标定回填，去占位措辞）。
 *  [schema FingerprintMirrorPayload.entries 描述「周期间隔为实现标定项，
 *  clocks.ts 单点」]。
 *  标定依据：镜像快照 = 对**兴趣集**（≤REVALIDATE_MAX_PATHS=100）逐路径 stat-only
 *  双键快照，与周期复验同量级成本。G-1a 实测（test_reports/f7_baseline_20260911/
 *  stat100.jsonl）：100 路径 stat-only 顺序 4.19-8.22ms（per-path 0.042-0.082ms）。
 *  取 30s（= 6× 复验周期 5000ms）：① 单次成本 ≤~8ms → 占空比 ~0.03%；
 *  ② 崩溃 recover 时镜像陈旧窗口 ≤30s（远小于人类可感知会话中断量级）；
 *  ③ 取更小值无必要（镜像只增 recover 精度不减周期复验兜底），取更大值徒增
 *  陈旧窗口与补帧量。数值 30_000 为标定结论，可作性能断言依据。 */
export const FINGERPRINT_MIRROR_SNAPSHOT_INTERVAL_MS = 30_000

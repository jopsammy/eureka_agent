/**
 * R1 migration shim (2026-10-25): cluster tree pure domain moved to
 * modules/模块12_集群树可视化/src/domain/turnTimeline.ts.
 *
 * R5-01 / R5-22 (2026-10-25): turn timeline recompute (messages + sessions.created_at)
 * and governance-continuation boundaries live in module 12 domain.
 *
 * Re-export only; existing import surface stays intact.
 */
export * from '../../../../../../modules/模块12_集群树可视化/src/domain/turnTimeline'

/**
 * R1 migration shim (2026-10-25): cluster tree pure domain moved to
 * modules/模块12_集群树可视化/src/domain/clusterIsoGeometry.ts.
 *
 * Re-export only; existing import surface stays intact.
 * Add new logic in module12 domain, not here.
 */
export * from '../../../../../../modules/模块12_集群树可视化/src/domain/clusterIsoGeometry'

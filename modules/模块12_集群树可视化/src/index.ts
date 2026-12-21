/**
 * Module 12 cluster-tree visualisation - public entry (recovered 2026-10-26).
 */
export const CLUSTER_TREE_MODULE_VERSION = '0.1.0'
export type ClusterTreeModuleStatus = 'skeleton' | 'migrating' | 'ready'
export const CLUSTER_TREE_MODULE_STATUS: ClusterTreeModuleStatus = 'ready'
export * from './domain'
export * from './view'

/**
 * R6 激活 / 版本握手（wave-3，2026-12-10）。
 *
 * 目的：让「源码已修但运行未加载」（activation skew）在 Cherry 主进程侧**可见**。
 * 连接桥后比对「本 app 期望的 terminal 契约版本」vs「桥 / 核 `/healthz` 报告的版本」；
 * 不一致 → 显式 warn（含双方版本 + 构建快照），**不阻断**（避免自锁）。
 *
 * 纯函数、无副作用（默认 warn 经 logger；测试可注入替身）。桥 `/healthz` 以
 * `{data: {...}}` 包裹，本模块同时兼容内层 / 顶层。
 */
import { loggerService } from '@logger'

const logger = loggerService.withContext('EurekaActivation')

/** 本 app 期望的 terminal 契约版本（与核 `activation.KERNEL_CONTRACT_VERSION` / 桥对齐）。 */
export const EXPECTED_TERMINAL_CONTRACT_VERSION = 'terminal_event@1.1.0'

export interface ActivationHandshakeFields {
  bridgeVersion: string | null
  kernelVersion: string | null
  build: Record<string, unknown> | null
  kernelBuild: Record<string, unknown> | null
}

export interface ActivationHandshakeReport extends ActivationHandshakeFields {
  expected: string
  consistent: boolean
  reason?: 'reported_missing' | 'bridge_mismatch' | 'kernel_mismatch'
}

type WarnFn = (message: string, meta?: Record<string, unknown>) => void

const asRecord = (value: unknown): Record<string, unknown> | null =>
  value && typeof value === 'object' ? (value as Record<string, unknown>) : null

const asVersion = (value: unknown): string | null =>
  typeof value === 'string' && value.length > 0 ? value : null

/** 从 `/healthz` 载荷提取桥 / 核握手字段（兼容 `{data:{...}}` 包裹与顶层）。 */
export function extractActivationHandshake(payload: unknown): ActivationHandshakeFields {
  const outer = asRecord(payload) ?? {}
  const data = asRecord(outer.data) ?? outer
  const bridgeVersion = asVersion(data.contract_version)
  const build = asRecord(data.build)
  const kernelHandshake = asRecord(data.kernel_handshake)
  const kernelVersion = kernelHandshake ? asVersion(kernelHandshake.contract_version) : null
  const kernelBuild = kernelHandshake ? asRecord(kernelHandshake.build) : null
  return { bridgeVersion, kernelVersion, build, kernelBuild }
}

/**
 * 比对并（不一致时）告警。返回报告对象供测试 / 诊断。
 *
 * 判定：桥报告缺失 ⇒ `reported_missing`；桥版本 ≠ 期望 ⇒ `bridge_mismatch`；
 * 核版本在场且 ≠ 期望 ⇒ `kernel_mismatch`；其余 ⇒ consistent。
 */
export function compareActivationHandshake(
  payload: unknown,
  warn: WarnFn = (message, meta) => logger.warn(message, meta),
  expected: string = EXPECTED_TERMINAL_CONTRACT_VERSION
): ActivationHandshakeReport {
  const fields = extractActivationHandshake(payload)
  let reason: ActivationHandshakeReport['reason']
  if (!fields.bridgeVersion) reason = 'reported_missing'
  else if (fields.bridgeVersion !== expected) reason = 'bridge_mismatch'
  else if (fields.kernelVersion && fields.kernelVersion !== expected) reason = 'kernel_mismatch'

  const consistent = reason === undefined
  if (!consistent) {
    warn('Eureka activation skew: contract_version mismatch (source/build may not be loaded)', {
      expected,
      bridgeVersion: fields.bridgeVersion,
      kernelVersion: fields.kernelVersion,
      reason,
      bridgeBuild: fields.build,
      kernelBuild: fields.kernelBuild
    })
  }
  return { expected, ...fields, consistent, reason }
}

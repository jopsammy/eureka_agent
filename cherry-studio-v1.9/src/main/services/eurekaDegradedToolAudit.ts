/**
 * f44-runtime-bundle / F44-A（A2 叶）：降级工具审计（JSONL，append-only，不阻断）。
 *
 * 设计要点：
 * - `isDegradedModelRef`：识别 `eureka-local:`（prokaryon 原生 id）与 `Cherry-eureka-local:`
 *   （legacy opencode）两种模型引用前缀。
 * - `appendDegradedToolAudit`：追加一条 JSONL；**写失败只 warn、绝不 throw**，不阻断工具。
 * - 路径：`process.env.EUREKA_DEGRADED_TOOL_AUDIT_PATH` 覆盖；packaged 缺省
 *   `<EUREKA_USER_DATA_DIR>/eureka/audit/degraded_tools.jsonl`；dev 保持可推导根（cwd）+
 *   `runtime/f44/a/audit/degraded_tools.jsonl`（不硬编码盘符、不写安装目录）。
 * - 依赖（env/cwd/join/append/mkdir/dirname/logger）可注入，便于主进程测试在
 *   `tests/main.setup.ts` 全局 mock `node:fs` 的前提下写真实临时路径。
 *
 * 变更档：.trae/documents/20261202_模块0_f44-runtime-bundle.md
 */
import fs from 'node:fs'
import path from 'node:path'

import { loggerService } from '@logger'

const logger = loggerService.withContext('EurekaDegradedToolAudit')

/** Cherry 侧本地降级 provider id（与 eurekaLocalProvider 同值；此处独立定义避免运行时依赖）。 */
const EUREKA_LOCAL_PROVIDER_ID = 'eureka-local'

/** 核内部 provider key（prokaryon 原生 `eureka-local`；不再生成 legacy `Cherry-` 前缀）。 */
export const EUREKA_LOCAL_KERNEL_PROVIDER_ID = 'eureka-local'

/** legacy 核内部 provider key 形态（历史 opencode.json / 旧数据；读取兼容保留）。 */
const LEGACY_EUREKA_LOCAL_KERNEL_PROVIDER_ID = 'Cherry-eureka-local'

export type DegradedToolKind = 'called' | 'succeeded' | 'failed'

export interface DegradedToolAuditRecord {
  ts: string
  sessionId: string
  kernelSessionId?: string
  toolCallId: string
  toolName?: string
  kind: DegradedToolKind
  ok: boolean
  degraded: true
}

export interface DegradedToolAuditLogger {
  warn: (message: string, meta?: Record<string, unknown>) => void
}

export interface DegradedToolAuditDeps {
  env?: () => Record<string, string | undefined>
  cwd?: () => string
  join?: (...parts: string[]) => string
  dirname?: (file: string) => string
  appendFileSync?: (file: string, data: string) => void
  mkdirSync?: (dir: string, options?: { recursive?: boolean }) => void
  logger?: DegradedToolAuditLogger
}

function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

/** 模型引用是否为本地降级模型（provider 前缀匹配）。 */
export function isDegradedModelRef(model?: string | null): boolean {
  if (!model || typeof model !== 'string') return false
  return model.startsWith(`${EUREKA_LOCAL_PROVIDER_ID}:`) ||
    model.startsWith(`${EUREKA_LOCAL_KERNEL_PROVIDER_ID}:`) ||
    model.startsWith(`${LEGACY_EUREKA_LOCAL_KERNEL_PROVIDER_ID}:`)
}

/** 解析审计文件路径（env 覆盖优先；否则 cwd 可推导根 + path.join）。 */
export function resolveDegradedToolAuditPath(deps: DegradedToolAuditDeps = {}): string {
  const env = deps.env ? deps.env() : process.env
  const override = env?.EUREKA_DEGRADED_TOOL_AUDIT_PATH
  if (typeof override === 'string' && override.trim().length > 0) return override
  const join = deps.join ?? path.join
  const packaged =
    (env?.EUREKA_IS_PACKAGED ?? env?.EUREKA_PACKAGED ?? '').toString().trim() === '1'
  if (packaged) {
    const userData = (env?.EUREKA_USER_DATA_DIR ?? '').toString().trim()
    if (userData) return join(userData, 'eureka', 'audit', 'degraded_tools.jsonl')
  }
  const cwd = deps.cwd ? deps.cwd() : process.cwd()
  return join(cwd, 'runtime', 'f44', 'a', 'audit', 'degraded_tools.jsonl')
}

/**
 * 追加一条降级工具审计（JSONL）。**绝不 throw**：任何写盘/序列化失败只 warn。
 * 返回是否成功写入（便于测试断言，不影响调用方——调用方无需关心）。
 */
export function appendDegradedToolAudit(record: DegradedToolAuditRecord, deps: DegradedToolAuditDeps = {}): boolean {
  try {
    const file = resolveDegradedToolAuditPath(deps)
    const append = deps.appendFileSync ?? fs.appendFileSync
    const mkdir = deps.mkdirSync ?? fs.mkdirSync
    const dirname = deps.dirname ?? path.dirname
    mkdir(dirname(file), { recursive: true })
    append(file, `${JSON.stringify(record)}\n`)
    return true
  } catch (error) {
    const log = deps.logger ?? logger
    try {
      log.warn('Eureka degraded tool audit append failed (non-blocking)', { error: errorMessage(error) })
    } catch {
      /* 日志失败也不能阻断工具 */
    }
    return false
  }
}

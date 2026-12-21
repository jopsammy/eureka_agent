/**
 * F14d/SB8·F-1·D8（probes registry 1.2.0 运行期参数化探针）——宿主探针层运行期参数解析。
 *
 * 纯 Node（不 import electron），可被 vitest 直接执行；契约见 public/schema/blackbox/
 * probes.registry.json `runtimeParams`。绑定产物（本实例实际桥口）只存在于宿主内存，
 * **永不回写 public/ 契约**（registry.runtimeParams.policy）。
 *
 * `runtime.bridgeActualBase` = 本实例桥**实际** base URL——读绑定者 sidecar
 * （`bridge_instance.json`，批1 落地；批2 `portSpectrum.resolveBridgeActualBase()`）。
 * offset≠0（多开 / 自迭代 +20000）下磁盘期望口与谱观察值均非实际口，故桥口寻址探针
 * 必须取此值；sidecar 缺席/未就绪 → **null**（不伪造、不静态兜底）→ 编排层落
 * `not_instrumented` → UNKNOWN（fail-closed，绝不静默回落静态默认口）。
 *
 * F21 R9-2β F9（2026-10-07，变更档 20261007_模块0_桥过载与实例可用性修复.md）：
 * sidecar 缺席时回退 env `EUREKA_BRIDGE_BASE_URL` **再直探**——shared attach 实例
 * 无自己的桥（sidecar MISSING 是常态），此前永久 not_instrumented → UNKNOWN＝观察面
 * 失明（R9-2α inv P1-5：人类在 blackbox 看到「桥 unknown」与桥实际健康相反）。
 * env base 是 start_dev 启动时注入的**本实例期望 base**（与 portSpectrum
 * resolveBridgeBaseUrl 解析链第①步同源双保险），**非静态默认口**——env 亦缺席才保持
 * null → not_instrumented（fail-closed 语义不变）。
 *
 * 1.3.0（2026-12-01，问题2修复）：新增 `runtime.kernelActualBase`——核口探针 KRL-HEALTH
 * 寻址（此前写死旧核 4096 → 恒探空 → 核不明）。来源 = env `EUREKA_KERNEL_BASE_URL` >
 * sidecar `kernelBaseUrl`；无则 null（fail-closed）。
 */
import { readBridgeSidecar, resolveBridgeActualBase } from '../../apiServer/portSpectrum'

/**
 * `runtime.kernelActualBase`（probes registry 1.3.0）：本实例**核实际** base URL——KRL-HEALTH
 * 核口探针寻址。来源优先级：① env `EUREKA_KERNEL_BASE_URL`（start_dev 注入，双保险）；
 * ② 绑定者 sidecar `bridge_instance.json.kernelBaseUrl`（桥记录其绑定核 base，如 23336）；
 * 无则 **null**（fail-closed：不伪造、不回落静态旧核 4096 → not_instrumented → UNKNOWN）。
 */
function resolveKernelActualBase(): string | null {
  const envBase = process.env.EUREKA_KERNEL_BASE_URL
  if (envBase && envBase.trim() !== '') return envBase.trim().replace(/\/+$/, '')
  const sc = readBridgeSidecar()
  const kb = sc?.kernelBaseUrl
  if (typeof kb === 'string' && kb.trim() !== '') return kb.trim().replace(/\/+$/, '')
  return null
}

export function bridgeRuntimeParams(source: string): string | null {
  if (source === 'runtime.kernelActualBase') return resolveKernelActualBase()
  if (source !== 'runtime.bridgeActualBase') return null
  const actual = resolveBridgeActualBase()
  if (actual !== null) return actual
  const envBase = process.env.EUREKA_BRIDGE_BASE_URL
  if (envBase && envBase.trim() !== '') {
    return envBase.trim().replace(/\/+$/, '') // 双保险回退：实例启动注入的期望 base（非静态默认口）
  }
  return null
}

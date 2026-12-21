/**
 * watcherHost.ts——utilityProcess 子进程薄入口（G-2 真身；v3 §2.8 自限 ≤100 行，
 * 静态断言钉死：src/host/__tests__/entryLineCount.assert.test.ts）。
 *
 * 入口只做三件事，其余全部下沉同目录 hostRuntime.ts：
 *  ① parentPort 解析（Electron utilityProcess 注入 process.parentPort）；
 *  ② 装配委托 createHostRuntimeFromEnv（引擎 I1 注入：G-2=StubEngine，G-3a 真引擎，
 *     入口零改动换引擎）；
 *  ③ main() 守卫自跑（fork/直跑上下文才执行；vitest import 不自跑）。
 *
 * 协议分发/心跳/shutdown/fault-report 语义见 hostRuntime.ts 头注。
 * parentPort 'close' 自退（增强B P-4 双保险②）由 HostRuntime 承担。
 *
 * 双形态消费（v3 §2.9，G-1b 打包链实证）：
 *  - dev：cherry fork 本文件编译产物 dist/host/watcherHost.js（.cjs 兜底）；
 *  - 生产：electron-builder extraResources 落 resources/watcher-host/ 后 fork。
 */
import { WATCHER_BACKEND } from './engine/backendPin'
import { createHostRuntimeFromEnv, type HostPortLike } from './hostRuntime'

/** fork 上下文解析 parentPort；plain node / vitest 无注入返回 null。 */
function resolveParentPort(): HostPortLike | null {
  const holder = process as unknown as { parentPort?: HostPortLike }
  const port = holder.parentPort
  return typeof port === 'object' && port !== null ? port : null
}

/** 装配钉死参数回报（backendPin.test.ts 断言面；引擎装配在 hostRuntime 工厂内）。 */
export function assembleHost(): { backend: typeof WATCHER_BACKEND } {
  return { backend: WATCHER_BACKEND }
}

/** 入口主流程：fork 上下文起 runtime；plain node 直跑打印自检行即返回（G-1b 冒烟口径）。 */
export function main(): void {
  const { backend } = assembleHost()
  const port = resolveParentPort()
  if (!port) {
    console.log(`[watcherHost] ready backend=${backend} pid=${process.pid} (no parentPort)`)
    return
  }
  const runtime = createHostRuntimeFromEnv(port)
  void runtime.start()
}

/**
 * 自跑守卫：utilityProcess fork（parentPort 存在）或入口文件直跑
 * （argv[1] 命中本入口文件名）时才执行 main()——vitest/backendPin 断言
 * import 本模块不得触发现场（定时器/process.exit）。
 */
const invokedAsEntry =
  typeof process.argv[1] === 'string' && /watcherHost\.(?:js|cjs|ts)$/.test(process.argv[1])
if (resolveParentPort() !== null || invokedAsEntry) {
  main()
}

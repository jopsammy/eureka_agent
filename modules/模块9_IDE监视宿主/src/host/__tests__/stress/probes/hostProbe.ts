/**
 * hostProbe.ts——G-6a 故障注入族真进程探针（popper-sword 手法 #3 真进程 kill 载体）。
 *
 * 定位：以真 Node 子进程跑 watcherHost 真身（经 vite-node 直跑 src TS，零镜像零
 * 复制——被测代码 = 生产同一份）。Node 无 Electron utilityProcess 的
 * process.parentPort 注入，本探针把 child_process IPC channel 桥成
 * HostPortLike 最小结构面后挂到 process.parentPort，再 dynamic import
 * watcherHost.ts 触发自跑守卫（parentPort 非空 → main()）。
 *
 * 形态映射登记（与 Electron 生产形态的差异，显式不掩盖）：
 * - Electron：parentPort 'close' 在父进程死亡/端口销毁时触发 → HostRuntime 自退
 *   （增强B P-4 第二保险，G-2 真机实测 519ms/400ms 自退）。
 * - 本探针：父进程死亡 → IPC 管道关闭 → 子侧 channel 'disconnect' → 桥接层触发
 *   port 'close' → 同一 HostRuntime.onParentClose 代码路径。差异仅在「端口关闭
 *   信号来源」，被测自退逻辑（gracefulShutdown/引擎关闭/exit）为同一份真代码。
 * - message 载荷：Electron 子侧收 {data,ports} 包装（hostRuntime.onMessage 有
 *   剥壳逻辑，G-2 单测已钉）；本探针直传裸消息（= utilityProcess 主侧直传形态），
 *   两形态均为契约合法输入。
 *
 * 探针档位（env，语义 = hostRuntime.createHostRuntimeFromEnv 头注）：
 * - WATCHER_HOST_ENGINE=stub|fswatch|parcel（本族默认 stub——故障注入观测的是
 *   宿主/信道行为，非引擎文件监视语义；引擎真身见断流/溢出注入项）；
 * - WATCHER_HOST_STUB_PERIODIC_FRAME_MS：周期模拟帧（活着但不报心跳形态）；
 * - WATCHER_HOST_STUB_SILENCE_AFTER_MS：到时全静默（假死对照臂）；
 * - WATCHER_HOST_HEARTBEAT_SILENCE_AFTER_MS：到时停发心跳（看门狗失效注入）。
 */

interface HostPortLikeBridge {
  on(event: 'close' | 'message', listener: (arg?: unknown) => void): void
  postMessage(message: unknown): void
}

function bridgeIpcToParentPort(): void {
  const closeListeners: Array<() => void> = []
  const port: HostPortLikeBridge = {
    on(event, listener) {
      if (event === 'message') {
        process.on('message', (m) => listener(m))
      } else {
        closeListeners.push(listener as () => void)
      }
    },
    postMessage(message) {
      // channel 已断开时 send 会抛/返回 false——死亡竞赛窗口内不得炸探针进程。
      // （G-6a 批次2 修：process.send 类型为可选——bind 后调用，语义不变。）
      try {
        const send = process.send?.bind(process)
        if (process.connected && send) send(message)
      } catch {
        /* 信道已死，丢弃（父进程死亡后自退路径上的残余发送） */
      }
    }
  }
  process.on('disconnect', () => {
    for (const cb of closeListeners) cb()
  })
  ;(process as unknown as { parentPort: HostPortLikeBridge }).parentPort = port
}

async function main(): Promise<void> {
  if (!process.send) {
    console.error('[hostProbe] 无 IPC channel（须以 stdio ipc spawn）')
    process.exit(2)
  }
  bridgeIpcToParentPort()
  if (process.env.WATCHER_HOST_DISABLE_PIPELINE === '1') {
    // 洪泛族专用分支：直通形态（enablePipeline=false = G-2/G-3a 行为）需要
    // deps 显式覆盖，走同一真工厂 createHostRuntimeFromEnv（生产代码零修改）。
    const { createHostRuntimeFromEnv } = await import('../../../hostRuntime')
    const holder = process as unknown as { parentPort: unknown }
    const runtime = createHostRuntimeFromEnv(holder.parentPort as never, { enablePipeline: false })
    await runtime.start()
  } else {
    // dynamic import 触发自跑守卫（parentPort 已注入 → watcherHost.main()）。
    await import('../../../watcherHost')
  }
  console.log(`[hostProbe] armed pid=${process.pid}`)
}

void main()

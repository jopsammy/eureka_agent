/**
 * fakeMainProbe.ts——G-6a「kill 主进程孤儿化」注入的中介假主进程探针。
 *
 * 结构：测试进程 → spawn fakeMain（本探针）→ spawn hostProbe（真 watcher 宿主）。
 * 测试 kill 本进程（SIGKILL）后，hostProbe 失去父进程：IPC 管道关闭 → 子侧
 * channel 'disconnect' → 桥接层 port 'close' → HostRuntime.onParentClose 自退
 * （增强B P-4 第二保险的 Node 等价形态，映射关系见 hostProbe.ts 头注）。
 *
 * 观测面（stdout 单行协议，测试侧解析）：
 * - `FAKE_MAIN_READY child_pid=<n>`：子进程已 spawn（pid 供测试侧探活轮询）；
 * - `CHILD_READY`：子进程首条协议消息（engine-self-check）到达 = 装配完毕；
 * - 其余子 stdout 行原样转发（[child] 前缀）。
 *
 * 本进程被 kill 后不执行任何清理（SIGKILL 不可捕获）——子进程生死完全由
 * 子侧自退逻辑决定，这正是被测不变量。
 */
import { spawn } from 'node:child_process'
import { createRequire } from 'node:module'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const MODULE_ROOT = join(HERE, '..', '..', '..', '..', '..')
const HOST_PROBE = join(HERE, 'hostProbe.ts')

function resolveViteNodeCli(): string {
  const req = createRequire(import.meta.url)
  const vitestPkg = req.resolve('vitest/package.json')
  return join(dirname(vitestPkg), '..', 'vite-node', 'dist', 'cli.mjs')
}

function main(): void {
  const child = spawn(process.execPath, [resolveViteNodeCli(), HOST_PROBE], {
    cwd: MODULE_ROOT,
    stdio: ['ignore', 'pipe', 'pipe', 'ipc'],
    env: {
      ...process.env,
      WATCHER_HOST_ENGINE: 'stub',
      // 周期模拟帧 = 活性证据（宿主活着的行为面；stub 帧路径不存在时 pipeline
      // flush 错误出口承担 ENOENT——fail-visible，非本注入观测面）
      WATCHER_HOST_STUB_PERIODIC_FRAME_MS: '100'
    }
  })
  console.log(`FAKE_MAIN_READY child_pid=${child.pid}`)
  let childReadyPrinted = false
  child.on('message', () => {
    if (!childReadyPrinted) {
      childReadyPrinted = true
      console.log('CHILD_READY')
    }
  })
  child.stdout?.on('data', (d) => {
    for (const line of String(d).split('\n')) {
      if (line.trim()) console.log(`[child] ${line.trim()}`)
    }
  })
  child.stderr?.on('data', (d) => {
    for (const line of String(d).split('\n')) {
      if (line.trim()) console.log(`[child-err] ${line.trim()}`)
    }
  })
  child.on('exit', (code, signal) => {
    console.log(`CHILD_EXITED code=${code} signal=${signal}`)
  })
  // 信道级注入命令：stdin 收 "DISCONNECT" → 仅断开 IPC channel（父进程不死），
  // 等价 parentPort close 信号；用于在「平台/job 收尸」污染存在时把子自退干净
  // 归因到 HostRuntime.onParentClose（diag_orphan_platform.py 实证见测试头注）。
  process.stdin.on('data', (d) => {
    if (String(d).includes('DISCONNECT')) {
      console.log('DISCONNECTING')
      child.disconnect()
    }
  })
  // 假主保持存活直到被 kill（无定时器以外的活跃句柄——保活靠子的 IPC 引用）。
  setInterval(() => {}, 60_000)
}

main()

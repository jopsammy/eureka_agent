// F21 R9-6（2026-10-07）dev origin 导航守卫——"自家 dev 页"判定。
//
// 背景（T1 定谳）：WindowService will-navigate 原判定
//   `url.includes('localhost:517') || url.includes('127.0.0.1:517')`
// 为硬编码前缀——baseline 5173 之外全部失配（实例 5273/5373/5573/25173…）。失配 ⇒
// preventDefault + shell.openExternal ⇒ 实例页任何整页重载（CDP Page.reload / vite
// full-reload）被弹进系统 Chrome（Chrome Profile2 历史 `127.0.0.1:5273/#/agents` 200 次）。
// 且 includes 形态有假阳性（`127.0.0.1:51730`、`http://evil.com/?u=127.0.0.1:5173` 均误放行）。
//
// 判定源（禁硬编码——谱/env/运行时登记驱动）：
//   ① 端口谱 base（port_spectrum.json `services.vite.base` = 5173，读自谱而非字面量）；
//   ② `resolvePort('vite')`——env `EUREKA_VITE_PORT` 优先，否则 base + offset（多开
//      100/200/400…、自迭代 20000 系）；
//   ③ 族内已登记实例口——`test_reports/runtime_ports*.json` 全量枚举的 `ports.vite`
//      （任一实例进程视角均可放行整族：baseline / dev-100 5273 / dev-200 5373 /
//      self-iteration-20000 25173 / f17 …）。
//
// 判定面：`decideWillNavigate` = `'allow'`（自家 dev 页：不 preventDefault、
// 不 openExternal）| `'external'`（非自家：preventDefault + `isSafeExternalUrl`
// 门控的 openExternal——见 WindowService.ts will-navigate 挂点，保持原外部逻辑）。
//
// 测试：src/main/services/__tests__/devOriginGuard.test.ts（红先证两跑证据见
// test_reports/f21/r9/console/red_r96.txt / green_r96.txt）。本模块保持纯 Node
// （零 electron 依赖），供主进程与单测直用。

import fs from 'node:fs'
import path from 'node:path'

import { getProjectRoot, PORT_SPECTRUM, resolvePort } from '@main/apiServer/portSpectrum'

const LOOPBACK_HOSTS = new Set(['localhost', '127.0.0.1', '::1', '[::1]'])
const RUNTIME_PORTS_FILE_RE = /^runtime_ports[\w.-]*\.json$/

export interface DevOriginGuardOptions {
  /** 环境变量源（缺省 process.env；测试注入面）。 */
  env?: Record<string, string | undefined>
  /** 目录枚举注入面（缺省 fs.readdirSync；测试免真实 IO）。 */
  readDir?: (dir: string) => string[]
  /** 文件读取注入面（缺省 fs.readFileSync 容错；返回 null = 不可读）。 */
  readFile?: (file: string) => string | null
}

function addPort(ports: Set<number>, value: unknown): void {
  const n = Number(value)
  if (Number.isInteger(n) && n > 0 && n <= 65535) ports.add(n)
}

/**
 * 自家 dev vite 口集合（端口谱 + env + 族内实例登记）。
 * 任何读取失败都不抛错（守卫不得因文件系统/谱异常 fail-open 到"全放行"，也不得炸掉导航链）。
 */
export function collectSpectrumDevPorts(opts: DevOriginGuardOptions = {}): number[] {
  const env = opts.env ?? process.env
  const ports = new Set<number>()

  // ① 谱 baseline base（数据驱动，非字面量）
  addPort(ports, PORT_SPECTRUM?.services?.vite?.base)

  // ② 本实例解析口（env 优先；否则 base + offset——多开/自迭代）
  try {
    addPort(ports, resolvePort('vite'))
  } catch {
    /* 谱异常：保持已收集口（不得因异常转成全拒或全放） */
  }
  addPort(ports, env.EUREKA_VITE_PORT)

  // ③ 族内已登记实例口（runtime_ports*.json 全量枚举）
  try {
    const dir = path.join(getProjectRoot(), 'runtime')
    const names = (opts.readDir ?? ((d: string) => fs.readdirSync(d)))(dir)
    const readFile =
      opts.readFile ??
      ((file: string) => {
        try {
          return fs.readFileSync(file, 'utf-8')
        } catch {
          return null
        }
      })
    for (const name of names) {
      if (!RUNTIME_PORTS_FILE_RE.test(name)) continue
      const raw = readFile(path.join(dir, name))
      if (!raw) continue
      try {
        addPort(ports, (JSON.parse(raw) as { ports?: { vite?: unknown } } | null)?.ports?.vite)
      } catch {
        /* 损坏 JSON 跳过（不阻断其余登记件） */
      }
    }
  } catch {
    /* 目录缺席/枚举失败：保持已收集口 */
  }

  return [...ports]
}

/**
 * 导航判定：`'allow'` = 自家 dev origin（不拦不弹）；`'external'` = 走原外部逻辑。
 * 严格解析：协议限 `http:`、host 限回环族、端口须在自家口集合（修掉 includes 假阳性）。
 */
export function decideWillNavigate(rawUrl: string, ports?: number[]): 'allow' | 'external' {
  let parsed: URL
  try {
    parsed = new URL(rawUrl)
  } catch {
    return 'external'
  }
  if (parsed.protocol !== 'http:') return 'external'
  if (!LOOPBACK_HOSTS.has(parsed.hostname.toLowerCase())) return 'external'
  const port = parsed.port === '' ? 80 : Number(parsed.port)
  if (!Number.isInteger(port)) return 'external'
  const own = ports ?? collectSpectrumDevPorts()
  return own.includes(port) ? 'allow' : 'external'
}

/** 语义便捷封装（等价 `decideWillNavigate(...) === 'allow'`）。 */
export function isOwnDevOriginUrl(rawUrl: string, ports?: number[]): boolean {
  return decideWillNavigate(rawUrl, ports) === 'allow'
}

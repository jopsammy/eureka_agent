/**
 * f48「GUI 托盘感知与退出治理」· E3（N5）：本地控制端点。
 *
 * 定位（`topology §九 E3`）：module16 TUI 与拥有该实例的 Electron 之间的**跨进程内部通道**
 * （非 `public/` 契约）。TUI 选「彻底关 eureka 系统」后，经本端点 `POST /control/system-quit`
 * 请求**拥有该实例的 Electron** 执行动态退出策略；具体 kill 由 C2/wiring 注入的
 * `onSystemQuit` 回调承载——**本端点不实现任何 kill**（J1/J2 精确停止语义归 C2/C3）。
 *
 * 不变量（spec J1/J2/FC10/FC12 + topology §九 E3）：
 * - 只绑 `127.0.0.1`（不对外暴露）；端口由系统随机分配空闲口（`listen(0)`）。
 * - token 鉴权：缺失/错误 → `401`；未授权一律不放行（fail-closed）。
 * - 合法请求 → 回调 `onSystemQuit()` **恰好一次**；端点自身不 kill。
 * - 端点失败/不可达**不回调 kill**（诚实返回；TUI 侧据失败仅关当前 TUI）。
 * - 测试自省钩子仅在 `EUREKA_TEST_HOOKS === '1'` 时注册，生产默认禁用（非 test env → 404）。
 *
 * descriptor（供 E2 TUI control client 读取）：`{ baseUrl, token, instanceTag, pid, schema }`
 * 落盘到可配置路径（默认 `<temp>/eureka-control/control-<tag>.json`，per-instance tag 由
 * 实例自身 env `EUREKA_INSTANCE_TAG` 推导——见 M6 判定：`EurekaInstanceLauncher` 无需改动）。
 *
 * 证据：`test_reports/gui-tray-lifecycle/fc10|fc12/`（RED/GREEN/result/notes）。
 * 变更档：.trae/documents/ 下 f48 执行期登记（E3 叶）。
 */
import { randomBytes, timingSafeEqual } from 'node:crypto'
import fs from 'node:fs'
import http from 'node:http'
import type { AddressInfo } from 'node:net'
import path from 'node:path'

import { loggerService } from '@logger'
import { app } from 'electron'

import { instanceTag as resolveInstanceTag } from '../apiServer/portSpectrum'

const logger = loggerService.withContext('EurekaControlEndpoint')

/** 本端点只允许绑定环回地址。 */
export const CONTROL_BIND_ADDRESS = '127.0.0.1'

/** 控制路径（TUI control client 契约面）。 */
export const CONTROL_SYSTEM_QUIT_PATH = '/control/system-quit'
/** 测试自省钩子路径（仅 `EUREKA_TEST_HOOKS=1` 注册；生产 404）。 */
export const CONTROL_TEST_DESCRIBE_PATH = '/control/test/describe'
/** 端点自身健康探针（无鉴权；供器械自检/可达性判定，不承载退出语义）。 */
export const CONTROL_HEALTH_PATH = '/control/health'
/** 自定义鉴权头（与 `Authorization: Bearer <token>` 二选一）。 */
export const CONTROL_TOKEN_HEADER = 'x-eureka-control-token'
/** descriptor schema 标识（版本化；载荷变更须上升版本）。 */
export const CONTROL_DESCRIPTOR_SCHEMA = 'eureka-tui-control/v1'

/** descriptor 落盘载荷（E2 消费）。 */
export interface EurekaControlDescriptor {
  baseUrl: string
  token: string
  instanceTag: string
  pid: number
  schema: string
}

/** 端点生命周期状态。 */
export type EurekaControlEndpointState = 'stopped' | 'starting' | 'started' | 'failed'

/** 端点运行态（器械自检 / 状态查询）。 */
export interface EurekaControlEndpointStatus {
  state: EurekaControlEndpointState
  baseUrl: string | null
  bindAddress: string | null
  port: number | null
  descriptorPath: string | null
  testHooksEnabled: boolean
}

/** TUI 注入面（EurekaTuiLauncher 消费；不含 descriptor 多余字段）。 */
export interface EurekaControlEnv {
  baseUrl: string
  token: string
  instanceTag: string
}

/** descriptor 文件操作注入面（默认 node:fs；测试注入内存实现）。 */
export interface EurekaControlFileOps {
  write(file: string, content: string): void
  remove(file: string): void
}

export interface EurekaControlEndpointDeps {
  /** 实例标识（默认 `portSpectrum.instanceTag()`：读 `EUREKA_INSTANCE_TAG` / offset 推导）。 */
  instanceTag?: () => string
  /** 本实例 Electron pid（descriptor 写入；默认 `process.pid`）。 */
  pid?: number
  /** 固定 token（测试/编排注入；缺省随机 32 字节）。 */
  token?: string
  /** token 生成器（默认 crypto.randomBytes(32).toString('hex')）。 */
  randomToken?: () => string
  /** descriptor 落盘路径（默认 `<temp>/eureka-control/control-<tag>.json`）。 */
  descriptorPath?: (tag: string) => string
  /** 「彻底关 eureka 系统」回调（C2/wiring 注入；**本端点不实现 kill**）。 */
  onSystemQuit?: () => void | Promise<void>
  /** descriptor 文件操作（默认真身 node:fs；测试注入内存实现）。 */
  fileOps?: EurekaControlFileOps
  /** 测试钩子开关（默认读 `process.env.EUREKA_TEST_HOOKS === '1'`；生产默认关闭）。 */
  testHooksEnabled?: () => boolean
}

const realFileOps: EurekaControlFileOps = {
  write(file, content) {
    fs.mkdirSync(path.dirname(file), { recursive: true })
    fs.writeFileSync(file, content, 'utf-8')
  },
  remove(file) {
    try {
      fs.unlinkSync(file)
    } catch {
      /* 不存在/无权限：清理尽力而为，不抛 */
    }
  }
}

/** 定长比较（长度不等直接 false；避免时序侧信道）。 */
function safeTokenEqual(provided: string, expected: string): boolean {
  const a = Buffer.from(provided, 'utf8')
  const b = Buffer.from(expected, 'utf8')
  if (a.length !== b.length) return false
  return timingSafeEqual(a, b)
}

function headerString(value: string | string[] | undefined): string | null {
  if (typeof value === 'string') return value
  if (Array.isArray(value) && value.length > 0) return value[0]
  return null
}

export class EurekaControlEndpoint {
  private server: http.Server | null = null
  private descriptor: EurekaControlDescriptor | null = null
  private descriptorPathValue: string | null = null
  private state: EurekaControlEndpointState = 'stopped'
  private bindAddressValue: string | null = null
  private portValue: number | null = null
  private startPromise: Promise<EurekaControlDescriptor> | null = null
  private tokenValue: string | null = null

  constructor(private readonly deps: EurekaControlEndpointDeps = {}) {}

  private token(): string {
    if (this.tokenValue === null) {
      this.tokenValue =
        this.deps.token ?? (this.deps.randomToken ? this.deps.randomToken() : randomBytes(32).toString('hex'))
    }
    return this.tokenValue
  }

  private tag(): string {
    return (this.deps.instanceTag ?? resolveInstanceTag)()
  }

  private pid(): number {
    return this.deps.pid ?? process.pid
  }

  private fileOps(): EurekaControlFileOps {
    return this.deps.fileOps ?? realFileOps
  }

  private testHooksEnabled(): boolean {
    if (this.deps.testHooksEnabled) return this.deps.testHooksEnabled()
    return process.env.EUREKA_TEST_HOOKS === '1'
  }

  private descriptorPath(tag: string): string {
    if (this.deps.descriptorPath) return this.deps.descriptorPath(tag)
    let base = ''
    try {
      base = app.getPath('temp')
    } catch {
      base = process.env.TEMP || process.env.TMP || '.'
    }
    return path.join(base, 'eureka-control', `control-${tag}.json`)
  }

  /**
   * 启动端点：绑 `127.0.0.1` 随机空闲口 → 生成 descriptor → 落盘。
   * 幂等：已启动直接返回现有 descriptor；并发调用复用同一 Promise。
   */
  start(): Promise<EurekaControlDescriptor> {
    if (this.state === 'started' && this.descriptor) {
      return Promise.resolve(this.descriptor)
    }
    if (this.startPromise) return this.startPromise
    this.startPromise = this.doStart().finally(() => {
      this.startPromise = null
    })
    return this.startPromise
  }

  private doStart(): Promise<EurekaControlDescriptor> {
    this.state = 'starting'
    return new Promise<EurekaControlDescriptor>((resolve, reject) => {
      const server = http.createServer((req, res) => this.handleRequest(req, res))
      let settled = false

      const fail = (error: Error): void => {
        if (settled) return
        settled = true
        this.state = 'failed'
        this.server = null
        this.bindAddressValue = null
        this.portValue = null
        try {
          server.close()
        } catch {
          /* 未监听：忽略 */
        }
        reject(error)
      }

      server.once('error', (error: Error) => {
        logger.error('控制端点启动失败', { error: error instanceof Error ? error.message : String(error) })
        fail(error instanceof Error ? error : new Error(String(error)))
      })

      server.listen(0, CONTROL_BIND_ADDRESS, () => {
        if (settled) return
        const address = server.address()
        if (!address || typeof address === 'string') {
          fail(new Error('控制端点未取得监听地址'))
          return
        }
        const info = address as AddressInfo
        // 只绑环回：listen 显式传 127.0.0.1；此处再断言，防回退到 0.0.0.0。
        if (info.address !== CONTROL_BIND_ADDRESS) {
          fail(new Error(`控制端点绑定地址异常：${info.address}（期望 ${CONTROL_BIND_ADDRESS}）`))
          return
        }
        const tag = this.tag()
        const descriptor: EurekaControlDescriptor = {
          baseUrl: `http://${CONTROL_BIND_ADDRESS}:${info.port}`,
          token: this.token(),
          instanceTag: tag,
          pid: this.pid(),
          schema: CONTROL_DESCRIPTOR_SCHEMA
        }
        const descriptorPath = this.descriptorPath(tag)
        try {
          this.fileOps().write(descriptorPath, JSON.stringify(descriptor, null, 2))
        } catch (error) {
          const msg = error instanceof Error ? error.message : String(error)
          logger.error('控制端点 descriptor 落盘失败', { descriptorPath, error: msg })
          fail(new Error(`descriptor 落盘失败：${msg}`))
          return
        }
        settled = true
        this.server = server
        this.descriptor = descriptor
        this.descriptorPathValue = descriptorPath
        this.bindAddressValue = info.address
        this.portValue = info.port
        this.state = 'started'
        logger.info('控制端点已启动（仅 127.0.0.1）', {
          baseUrl: descriptor.baseUrl,
          instanceTag: tag,
          descriptorPath
        })
        resolve(descriptor)
      })
    })
  }

  /** 停止端点：关闭监听 + 删除 descriptor（幂等；未启动安全返回）。 */
  async stop(): Promise<void> {
    const server = this.server
    const descriptorPath = this.descriptorPathValue
    this.server = null
    this.descriptor = null
    this.descriptorPathValue = null
    this.bindAddressValue = null
    this.portValue = null
    this.state = 'stopped'
    if (descriptorPath) {
      try {
        this.fileOps().remove(descriptorPath)
      } catch {
        /* 清理尽力而为 */
      }
    }
    if (!server) return
    await new Promise<void>((resolve) => {
      server.close(() => resolve())
      // 断开 keep-alive/挂起连接，确保 stop 后立即不可达（观测语义明确）。
      server.closeAllConnections?.()
    })
    logger.info('控制端点已停止')
  }

  /** 当前 descriptor 副本（未启动 → null）。 */
  getDescriptor(): EurekaControlDescriptor | null {
    return this.descriptor ? { ...this.descriptor } : null
  }

  /** TUI 注入面（未启动 → null；EurekaTuiLauncher 据此注入 env）。 */
  getControlEnv(): EurekaControlEnv | null {
    if (!this.descriptor) return null
    return {
      baseUrl: this.descriptor.baseUrl,
      token: this.descriptor.token,
      instanceTag: this.descriptor.instanceTag
    }
  }

  /** 运行态（器械自检用）。 */
  getState(): EurekaControlEndpointStatus {
    return {
      state: this.state,
      baseUrl: this.descriptor?.baseUrl ?? null,
      bindAddress: this.bindAddressValue,
      port: this.portValue,
      descriptorPath: this.descriptorPathValue,
      testHooksEnabled: this.testHooksEnabled()
    }
  }

  private handleRequest(req: http.IncomingMessage, res: http.ServerResponse): void {
    try {
      const pathname = (req.url ?? '/').split('?')[0]

      if (pathname === CONTROL_TEST_DESCRIBE_PATH) {
        if (!this.testHooksEnabled()) {
          this.writeJson(res, 404, { ok: false, error: 'not_found' })
          return
        }
        this.writeJson(res, 200, { ok: true, testHooks: true, ...this.getState() })
        return
      }

      if (pathname === CONTROL_HEALTH_PATH) {
        this.writeJson(res, 200, { ok: true })
        return
      }

      if (pathname === CONTROL_SYSTEM_QUIT_PATH) {
        if (req.method !== 'POST') {
          this.writeJson(res, 405, { ok: false, error: 'method_not_allowed' })
          return
        }
        if (!this.isAuthorized(req)) {
          this.writeJson(res, 401, { ok: false, error: 'unauthorized' })
          return
        }
        this.dispatchSystemQuit(req, res)
        return
      }

      this.writeJson(res, 404, { ok: false, error: 'not_found' })
    } catch (error) {
      logger.error('控制端点请求处理异常', { error: error instanceof Error ? error.message : String(error) })
      this.writeJson(res, 500, { ok: false, error: 'internal_error' })
    }
  }

  private isAuthorized(req: http.IncomingMessage): boolean {
    const auth = headerString(req.headers['authorization'])
    const custom = headerString(req.headers[CONTROL_TOKEN_HEADER])
    let provided: string | null = null
    if (auth) {
      const match = /^Bearer\s+(.+)$/i.exec(auth)
      provided = (match ? match[1] : auth).trim()
    } else if (custom) {
      provided = custom.trim()
    }
    if (!provided) return false
    return safeTokenEqual(provided, this.token())
  }

  /**
   * 合法请求 → 调用注入的退出回调（恰好一次）。
   * **本函数绝不 kill**：退出语义完全由 `onSystemQuit` 承载；失败如实返回，供 TUI 诚实提示。
   */
  private dispatchSystemQuit(req: http.IncomingMessage, res: http.ServerResponse): void {
    req.resume() // 排空请求体，避免连接悬挂
    const callback = this.deps.onSystemQuit
    if (typeof callback !== 'function') {
      // 消费方（C2/wiring）未接线：诚实拒绝，不静默假装已处理。
      this.writeJson(res, 503, { ok: false, error: 'no_system_quit_handler' })
      return
    }
    try {
      const result = callback()
      if (result && typeof (result as Promise<void>).then === 'function') {
        ;(result as Promise<void>).then(
          () => this.writeJson(res, 200, { ok: true }),
          (error) => {
            logger.error('系统退出回调失败', { error: error instanceof Error ? error.message : String(error) })
            this.writeJson(res, 500, { ok: false, error: 'system_quit_failed' })
          }
        )
      } else {
        this.writeJson(res, 200, { ok: true })
      }
    } catch (error) {
      logger.error('系统退出回调异常', { error: error instanceof Error ? error.message : String(error) })
      this.writeJson(res, 500, { ok: false, error: 'system_quit_failed' })
    }
  }

  private writeJson(res: http.ServerResponse, status: number, payload: unknown): void {
    if (res.writableEnded) return
    const body = JSON.stringify(payload)
    res.statusCode = status
    res.setHeader('content-type', 'application/json; charset=utf-8')
    res.setHeader('content-length', Buffer.byteLength(body))
    res.end(body)
  }
}

export const eurekaControlEndpoint = new EurekaControlEndpoint()

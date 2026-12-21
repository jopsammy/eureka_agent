/**
 * f48 E3（N5）：`EurekaControlEndpoint` 端点/故障源 — 通道 A 单测（main project）。
 *
 * 承载判据：FC10（E3 为端点/故障源；FC11=E1、FC12=E2 不单独由 E3 承载）。
 * 证据落点：`test_reports/gui-tray-lifecycle/fc10/` 与 `.../fc12/`（RED/GREEN/result/notes）。
 *
 * 纪律（popper-sword-coding / AGENTS §4.10/§4.13）：
 * - 真实 `node:http`（不被 setup mock）绑 127.0.0.1 随机口，真实请求打回；`node:fs` 被
 *   tests/main.setup 全局 mock → descriptor 文件操作经 `fileOps` 内存注入（不依赖假 fs）。
 * - **红先证（两跑制）**：`EUREKA_FC10_RED=1` 时启用下方反事实用例——断言「无 token 应允许（200）」，
 *   对正确实现（401）**必失败**；不设该 env 时跳过 → 常态套件全绿。两跑同时成立方判非恒真。
 * - 测试自省钩子门控经真实 `process.env.EUREKA_TEST_HOOKS` 切换（不注入 dep，证明生产默认禁用）。
 * - 只绑 127.0.0.1：断言 `getState().bindAddress === '127.0.0.1'` 且 descriptor baseUrl host 为 127.0.0.1
 *   （Windows 下 0.0.0.0 关键字访问会映射环回、无法作为负向探针，故以绑定地址为准）。
 */
import http from 'node:http'

import { afterEach, describe, expect, it, vi } from 'vitest'

import {
  CONTROL_DESCRIPTOR_SCHEMA,
  CONTROL_HEALTH_PATH,
  CONTROL_SYSTEM_QUIT_PATH,
  CONTROL_TEST_DESCRIBE_PATH,
  CONTROL_TOKEN_HEADER,
  EurekaControlEndpoint,
  type EurekaControlEndpointDeps,
  type EurekaControlFileOps
} from '../EurekaControlEndpoint'
import { buildTuiSpawnEnv } from '../EurekaTuiLauncher'

interface HttpResult {
  status: number
  body: string
  json: Record<string, unknown> | null
}

const SEED_TOKEN = 'secret-token-xyz'
const SEED_TAG = 'dev-100'
const SEED_PID = 4242
const SEED_DESCRIPTOR_PATH = 'C:/tmp/eureka-control/control-dev-100.json'

/** 真实 HTTP 请求（agent:false → 每次新连接；连接错误 → reject，用于「stop 后不可达」）。 */
function request(
  baseUrl: string,
  method: string,
  pathname: string,
  headers: Record<string, string> = {}
): Promise<HttpResult> {
  return new Promise<HttpResult>((resolve, reject) => {
    const url = new URL(baseUrl + pathname)
    const req = http.request(
      {
        hostname: url.hostname,
        port: Number(url.port),
        path: url.pathname,
        method,
        headers,
        agent: false
      },
      (res) => {
        const chunks: Buffer[] = []
        res.on('data', (chunk) => chunks.push(Buffer.from(chunk)))
        res.on('end', () => {
          const body = Buffer.concat(chunks).toString('utf8')
          let json: Record<string, unknown> | null = null
          try {
            json = JSON.parse(body) as Record<string, unknown>
          } catch {
            json = null
          }
          resolve({ status: res.statusCode ?? 0, body, json })
        })
      }
    )
    req.on('error', reject)
    req.setTimeout(5000, () => req.destroy(new Error('request timeout')))
    req.end()
  })
}

const activeEndpoints: EurekaControlEndpoint[] = []

interface Harness {
  endpoint: EurekaControlEndpoint
  files: Map<string, string>
  descriptorPath: string
  onSystemQuit: ReturnType<typeof vi.fn>
}

function makeEndpoint(over: Partial<EurekaControlEndpointDeps> = {}): Harness {
  const files = new Map<string, string>()
  const fileOps: EurekaControlFileOps = {
    write: (file, content) => {
      files.set(file, content)
    },
    remove: (file) => {
      files.delete(file)
    }
  }
  const onSystemQuit = vi.fn()
  const endpoint = new EurekaControlEndpoint({
    instanceTag: () => SEED_TAG,
    pid: SEED_PID,
    token: SEED_TOKEN,
    descriptorPath: () => SEED_DESCRIPTOR_PATH,
    fileOps,
    onSystemQuit,
    ...over
  })
  activeEndpoints.push(endpoint)
  return { endpoint, files, descriptorPath: SEED_DESCRIPTOR_PATH, onSystemQuit }
}

describe('f48-E3 EurekaControlEndpoint：start / descriptor 落盘', () => {
  afterEach(async () => {
    while (activeEndpoints.length) {
      const endpoint = activeEndpoints.pop()!
      await endpoint.stop()
    }
  })

  it('仅绑 127.0.0.1：随机空闲口 + descriptor 字段正确 + 文件落盘', async () => {
    const h = makeEndpoint()
    const descriptor = await h.endpoint.start()

    // 器械自检：端点确已监听（未监听时后续断言无意义）
    const status = h.endpoint.getState()
    expect(status.state).toBe('started')
    expect(status.bindAddress).toBe('127.0.0.1')
    expect(status.port).toBeGreaterThan(0)
    expect(descriptor.baseUrl).toBe(`http://127.0.0.1:${status.port}`)

    // descriptor 字段
    expect(descriptor.token).toBe(SEED_TOKEN)
    expect(descriptor.instanceTag).toBe(SEED_TAG)
    expect(descriptor.pid).toBe(SEED_PID)
    expect(descriptor.schema).toBe(CONTROL_DESCRIPTOR_SCHEMA)

    // descriptor 写盘（E2 消费）：文件内容 = descriptor
    const raw = h.files.get(h.descriptorPath)
    expect(raw, 'descriptor 文件应已落盘').toBeTypeOf('string')
    expect(JSON.parse(raw!)).toEqual(descriptor)

    // getControlEnv（M5 注入面）
    expect(h.endpoint.getControlEnv()).toEqual({
      baseUrl: descriptor.baseUrl,
      token: SEED_TOKEN,
      instanceTag: SEED_TAG
    })
  })

  it('start 幂等：重复调用返回同一 descriptor，不重复监听', async () => {
    const h = makeEndpoint()
    const first = await h.endpoint.start()
    const second = await h.endpoint.start()
    expect(second.baseUrl).toBe(first.baseUrl)
    expect(h.endpoint.getState().state).toBe('started')
  })

  it('健康探针（无鉴权）可达 200', async () => {
    const h = makeEndpoint()
    const d = await h.endpoint.start()
    const res = await request(d.baseUrl, 'GET', CONTROL_HEALTH_PATH)
    expect(res.status).toBe(200)
    expect(res.json).toMatchObject({ ok: true })
  })
})

describe('f48-E3 EurekaControlEndpoint：token 鉴权（FC10）', () => {
  afterEach(async () => {
    while (activeEndpoints.length) {
      const endpoint = activeEndpoints.pop()!
      await endpoint.stop()
    }
  })

  it('无 token → 401，且不回调（未授权不放行）', async () => {
    const h = makeEndpoint()
    const d = await h.endpoint.start()
    const res = await request(d.baseUrl, 'POST', CONTROL_SYSTEM_QUIT_PATH)
    expect(res.status).toBe(401)
    expect(h.onSystemQuit).not.toHaveBeenCalled()
  })

  it('错 token → 401，且不回调', async () => {
    const h = makeEndpoint()
    const d = await h.endpoint.start()
    const res = await request(d.baseUrl, 'POST', CONTROL_SYSTEM_QUIT_PATH, {
      authorization: 'Bearer wrong-token'
    })
    expect(res.status).toBe(401)
    expect(h.onSystemQuit).not.toHaveBeenCalled()
  })

  it('正确 token（Authorization: Bearer）→ 200 且回调恰好一次', async () => {
    const h = makeEndpoint()
    const d = await h.endpoint.start()
    const res = await request(d.baseUrl, 'POST', CONTROL_SYSTEM_QUIT_PATH, {
      authorization: `Bearer ${SEED_TOKEN}`
    })
    expect(res.status).toBe(200)
    expect(res.json).toMatchObject({ ok: true })
    expect(h.onSystemQuit).toHaveBeenCalledTimes(1)
  })

  it('正确 token（自定义 header）→ 200 且回调恰好一次', async () => {
    const h = makeEndpoint()
    const d = await h.endpoint.start()
    const res = await request(d.baseUrl, 'POST', CONTROL_SYSTEM_QUIT_PATH, {
      [CONTROL_TOKEN_HEADER]: SEED_TOKEN
    })
    expect(res.status).toBe(200)
    expect(h.onSystemQuit).toHaveBeenCalledTimes(1)
  })

  it('非 POST（GET）→ 405 且不回调', async () => {
    const h = makeEndpoint()
    const d = await h.endpoint.start()
    const res = await request(d.baseUrl, 'GET', CONTROL_SYSTEM_QUIT_PATH, {
      authorization: `Bearer ${SEED_TOKEN}`
    })
    expect(res.status).toBe(405)
    expect(h.onSystemQuit).not.toHaveBeenCalled()
  })
})

describe('f48-E3 EurekaControlEndpoint：失败/不可达诚实返回（FC12 故障源）', () => {
  afterEach(async () => {
    while (activeEndpoints.length) {
      const endpoint = activeEndpoints.pop()!
      await endpoint.stop()
    }
  })

  it('stop() 后端点不可达：请求失败且不回调（诚实返回，绝不 kill）', async () => {
    const h = makeEndpoint()
    const d = await h.endpoint.start()
    await h.endpoint.stop()

    // stop 后 descriptor 清理 + 状态归零
    expect(h.endpoint.getDescriptor()).toBeNull()
    expect(h.endpoint.getState().state).toBe('stopped')
    expect(h.files.has(h.descriptorPath)).toBe(false)

    // 端点不可达 → 请求 reject；回调绝不被调用
    await expect(request(d.baseUrl, 'POST', CONTROL_SYSTEM_QUIT_PATH, { authorization: `Bearer ${SEED_TOKEN}` })).rejects.toBeTruthy()
    expect(h.onSystemQuit).not.toHaveBeenCalled()
  })

  it('消费方未接线（无 onSystemQuit）→ 503 诚实拒绝，不静默假成功', async () => {
    const h = makeEndpoint({ onSystemQuit: undefined })
    const d = await h.endpoint.start()
    const res = await request(d.baseUrl, 'POST', CONTROL_SYSTEM_QUIT_PATH, {
      authorization: `Bearer ${SEED_TOKEN}`
    })
    expect(res.status).toBe(503)
    expect(res.json).toMatchObject({ ok: false, error: 'no_system_quit_handler' })
  })
})

describe('f48-E3 EurekaControlEndpoint：测试自省钩子门控（生产默认禁用）', () => {
  const prevHooks = process.env.EUREKA_TEST_HOOKS
  afterEach(async () => {
    while (activeEndpoints.length) {
      const endpoint = activeEndpoints.pop()!
      await endpoint.stop()
    }
    if (prevHooks === undefined) delete process.env.EUREKA_TEST_HOOKS
    else process.env.EUREKA_TEST_HOOKS = prevHooks
  })

  it('非 test env（EUREKA_TEST_HOOKS≠1）→ test-hook 不可达（404）', async () => {
    delete process.env.EUREKA_TEST_HOOKS
    const h = makeEndpoint()
    const d = await h.endpoint.start()
    expect(h.endpoint.getState().testHooksEnabled).toBe(false)
    const res = await request(d.baseUrl, 'GET', CONTROL_TEST_DESCRIBE_PATH)
    expect(res.status).toBe(404)
  })

  it('test env（EUREKA_TEST_HOOKS=1）→ test-hook 可达（200 + 自检状态）', async () => {
    process.env.EUREKA_TEST_HOOKS = '1'
    const h = makeEndpoint()
    const d = await h.endpoint.start()
    expect(h.endpoint.getState().testHooksEnabled).toBe(true)
    const res = await request(d.baseUrl, 'GET', CONTROL_TEST_DESCRIBE_PATH)
    expect(res.status).toBe(200)
    expect(res.json).toMatchObject({ ok: true, testHooks: true, bindAddress: '127.0.0.1' })
  })
})

describe('f48-E3 M5：EurekaTuiLauncher 控制端点 env 注入（buildTuiSpawnEnv）', () => {
  it('注入 EUREKA_CONTROL_BASE_URL / EUREKA_CONTROL_TOKEN / EUREKA_INSTANCE_TAG；父值先消毒再覆盖', () => {
    const env = buildTuiSpawnEnv(
      {
        PATH: 'C:/keep',
        EUREKA_INSTANCE_TAG: 'parent-stale-tag',
        EUREKA_CONTROL_BASE_URL: 'http://127.0.0.1:1/stale',
        EUREKA_CONTROL_TOKEN: 'stale-token'
      },
      { baseUrl: 'http://127.0.0.1:5555', token: 'fresh-token', instanceTag: 'dev-100' }
    )
    expect(env.EUREKA_CONTROL_BASE_URL).toBe('http://127.0.0.1:5555')
    expect(env.EUREKA_CONTROL_TOKEN).toBe('fresh-token')
    expect(env.EUREKA_INSTANCE_TAG).toBe('dev-100')
    expect(env.PATH).toBe('C:/keep') // 非实例态照常继承
  })

  it('control 缺席（端点未启动）→ 不注入控制三键，且父值已消毒（不伪造可用端点）', () => {
    const env = buildTuiSpawnEnv(
      {
        PATH: 'C:/keep',
        EUREKA_INSTANCE_TAG: 'parent-stale-tag',
        EUREKA_CONTROL_BASE_URL: 'http://127.0.0.1:1/stale',
        EUREKA_CONTROL_TOKEN: 'stale-token'
      },
      null
    )
    expect(env.EUREKA_CONTROL_BASE_URL).toBeUndefined()
    expect(env.EUREKA_CONTROL_TOKEN).toBeUndefined()
    expect(env.EUREKA_INSTANCE_TAG).toBeUndefined()
    expect(env.PATH).toBe('C:/keep')
  })
})

// ---- 红先证（两跑制）：EUREKA_FC10_RED=1 时启用；对正确实现必失败 ----
describe('f48-E3 红先证（反事实）', () => {
  afterEach(async () => {
    while (activeEndpoints.length) {
      const endpoint = activeEndpoints.pop()!
      await endpoint.stop()
    }
  })

  it.runIf(process.env.EUREKA_FC10_RED === '1')(
    'RED：无 token 应被允许（反事实——正确实现返回 401，此断言必须失败）',
    async () => {
      const h = makeEndpoint()
      const d = await h.endpoint.start()
      const res = await request(d.baseUrl, 'POST', CONTROL_SYSTEM_QUIT_PATH)
      // 反事实：若「无 token 放行」成立则 200；正确实现为 401 → RED 失败成立。
      expect(res.status).toBe(200)
    }
  )
})

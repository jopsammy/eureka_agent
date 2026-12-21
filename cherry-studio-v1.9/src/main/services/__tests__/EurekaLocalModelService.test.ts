/**
 * EurekaLocalModelService 单测（F44-A / A1）。
 *
 * 目标（通道 A）：不依赖真实 electron / llama.cpp / 网络，钉死：
 * - dev / packaged / env 路径解析；
 * - 后端顺序 cuda→vulkan→cpu + 失败回落（反事实：cuda 失败不得报 cuda）；
 * - 模型缺失 → 明确错误、不返回 running；
 * - 端口 / `/health` 轮询成功与超时（真本地假 HTTP server）；
 * - status().degraded === true 且字段完整。
 *
 * 注意：`tests/main.setup.ts` 全局 mock 了 node:fs / node:path.join，故这里通过依赖注入绕开真实 IO，
 * 期望值同样用 mock 后的 path.join 构造以保持一致。
 */
import http from 'node:http'
import path from 'node:path'

import { afterAll, describe, expect, it } from 'vitest'

import {
  buildLocalServerArgs,
  EUREKA_LOCAL_BACKENDS,
  EUREKA_LOCAL_MODEL_ID,
  EUREKA_LOCAL_MODEL_SHA256,
  EUREKA_LOCAL_MODEL_CHANNELS,
  EurekaLocalModelService,
  type EurekaLocalModelChild,
  type EurekaLocalModelServiceDeps,
  type EurekaLocalModelSidecar,
  type LocalModelProbe,
  resolveEurekaLocalModelPaths,
  resolveEurekaLocalSidecarPath
} from '../EurekaLocalModelService'

const servers: http.Server[] = []

afterAll(async () => {
  await Promise.all(
    servers.map(
      (server) =>
        new Promise<void>((resolve) => {
          server.close(() => resolve())
        })
    )
  )
})

interface FakeChildHandle {
  child: EurekaLocalModelChild
  exitCallbacks: Array<(code: number | null) => void>
  killed: () => boolean
}

function createFakeChild(pid: number): FakeChildHandle {
  const exitCallbacks: Array<(code: number | null) => void> = []
  let killed = false
  const child: EurekaLocalModelChild = {
    pid,
    kill: () => {
      killed = true
      for (const cb of exitCallbacks) cb(0)
      return true
    },
    onExit: (cb) => {
      exitCallbacks.push(cb)
    }
  }
  return { child, exitCallbacks, killed: () => killed }
}

function baseDeps(overrides: EurekaLocalModelServiceDeps = {}): EurekaLocalModelServiceDeps {
  return {
    isPackaged: () => false,
    resourcesPath: () => 'C:/app/resources',
    repoRoot: () => 'D:/repo',
    env: () => ({}),
    platform: () => 'win32',
    existsSync: () => true,
    mkdirSync: () => undefined,
    cpus: () => 8,
    ...overrides
  }
}

function probes(map: Record<string, boolean>): (backend: 'cuda' | 'vulkan' | 'cpu', exe: string) => Promise<LocalModelProbe> {
  return (backend) => Promise.resolve({ backend, available: map[backend] === true, reason: 'test' })
}

async function startHealthServer(status: number): Promise<{ port: number; server: http.Server }> {
  const server = http.createServer((_req, res) => {
    res.writeHead(status, { 'Content-Type': 'application/json' })
    res.end('{}')
  })
  await new Promise<void>((resolve) => server.listen(0, '127.0.0.1', resolve))
  const address = server.address()
  const port = typeof address === 'object' && address ? address.port : 0
  servers.push(server)
  return { port, server }
}

describe('resolveEurekaLocalModelPaths', () => {
  it('dev：repoRoot/resources/runtime + 默认日志目录', () => {
    const paths = resolveEurekaLocalModelPaths({
      isPackaged: false,
      resourcesPath: 'C:/app/resources',
      repoRoot: 'D:/repo',
      env: {},
      platform: 'win32'
    })
    expect(paths.runtimeRoot).toBe(path.join('D:/repo', 'resources', 'runtime'))
    expect(paths.modelPath).toBe(path.join('D:/repo', 'resources', 'runtime', 'models', `${EUREKA_LOCAL_MODEL_ID}.gguf`))
    expect(paths.backendDir('cpu')).toBe(path.join('D:/repo', 'resources', 'runtime', 'llama', 'cpu'))
    expect(paths.serverExe('cuda')).toBe(path.join('D:/repo', 'resources', 'runtime', 'llama', 'cuda', 'llama-server.exe'))
    expect(paths.logsDir).toBe(path.join('D:/repo', 'runtime', 'f44', 'a', 'logs'))
  })

  it('packaged：resourcesPath/runtime（只读模型/二进制）；日志回退用户数据根而非 runtime', () => {
    const paths = resolveEurekaLocalModelPaths({
      isPackaged: true,
      resourcesPath: 'C:/installed/resources',
      repoRoot: 'D:/repo',
      env: {},
      platform: 'win32'
    })
    expect(paths.runtimeRoot).toBe(path.join('C:/installed/resources', 'runtime'))
    expect(paths.modelPath).toBe(
      path.join('C:/installed/resources', 'runtime', 'models', `${EUREKA_LOCAL_MODEL_ID}.gguf`)
    )
    expect(paths.logsDir).toBe(
      path.join('/mock/home', '.eureka-cherry', 'eureka', 'model', 'logs')
    )
    expect(paths.logsDir).not.toContain(paths.runtimeRoot)
    expect(paths.writableDir('cpu', paths.serverExe('cpu'))).toBe(
      path.join('/mock/home', '.eureka-cherry', 'eureka', 'model', 'llama', 'cpu')
    )
  })

  it('env 覆盖：模型 / exe / 日志', () => {
    const paths = resolveEurekaLocalModelPaths({
      isPackaged: false,
      resourcesPath: 'C:/app/resources',
      repoRoot: 'D:/repo',
      env: {
        EUREKA_LOCAL_MODEL_PATH: 'E:/models/custom.gguf',
        EUREKA_LLAMA_SERVER: 'E:/llama/llama-server.exe',
        EUREKA_LOCAL_MODEL_LOG_DIR: 'E:/logs'
      },
      platform: 'win32'
    })
    expect(paths.modelPath).toBe('E:/models/custom.gguf')
    expect(paths.serverExe('cpu')).toBe('E:/llama/llama-server.exe')
    expect(paths.logsDir).toBe('E:/logs')
  })

  it('非 win32 平台后缀为空', () => {
    const paths = resolveEurekaLocalModelPaths({
      isPackaged: false,
      resourcesPath: 'C:/app/resources',
      repoRoot: '/repo',
      env: {},
      platform: 'linux'
    })
    expect(paths.serverExe('cpu')).toBe(path.join('/repo', 'resources', 'runtime', 'llama', 'cpu', 'llama-server'))
  })
})

describe('buildLocalServerArgs', () => {
  it('CPU：-ngl 0 + -t 线程数', () => {
    const args = buildLocalServerArgs({ backend: 'cpu', modelPath: 'm.gguf', port: 1234, cpuThreads: 3 })
    expect(args).toEqual([
      '-m', 'm.gguf', '-c', '2048', '-fa', 'on', '-ctk', 'q8_0', '-ctv', 'q8_0',
      '--host', '127.0.0.1', '--port', '1234', '-ngl', '0', '-t', '3'
    ])
  })

  it('GPU：-ngl 99（不带 -t）', () => {
    const args = buildLocalServerArgs({ backend: 'cuda', modelPath: 'm.gguf', port: 1234, cpuThreads: 3 })
    expect(args).toContain('-ngl')
    expect(args[args.indexOf('-ngl') + 1]).toBe('99')
    expect(args).not.toContain('-t')
  })
})

describe('resolveEurekaLocalSidecarPath', () => {
  it('EUREKA_LOCAL_MODEL_SIDECAR 覆盖优先（trim）', () => {
    expect(resolveEurekaLocalSidecarPath({ EUREKA_LOCAL_MODEL_SIDECAR: '  X:/custom/sidecar.json ' })).toBe(
      'X:/custom/sidecar.json'
    )
  })

  it('默认 <tmpdir>/eureka-local-model-<tag>.json（tag 缺省 default）', () => {
    const tmpdir = () => '/mock/tmp'
    expect(resolveEurekaLocalSidecarPath({}, tmpdir)).toBe(
      path.join('/mock/tmp', 'eureka-local-model-default.json')
    )
    expect(resolveEurekaLocalSidecarPath({ EUREKA_INSTANCE_TAG: 'dev268' }, tmpdir)).toBe(
      path.join('/mock/tmp', 'eureka-local-model-dev268.json')
    )
    expect(resolveEurekaLocalSidecarPath({ EUREKA_INSTANCE_TAG: '   ' }, tmpdir)).toBe(
      path.join('/mock/tmp', 'eureka-local-model-default.json')
    )
  })
})

describe('EurekaLocalModelService sidecar（端口契约 v1）', () => {
  function recordingService(overrides: EurekaLocalModelServiceDeps, writes: Array<{ path: string; payload: EurekaLocalModelSidecar }>) {
    return new EurekaLocalModelService(
      baseDeps({
        probeBackend: probes({ cuda: false, vulkan: false, cpu: true }),
        checkHealth: () => Promise.resolve(true),
        sidecarPath: () => 'X:/tmp/eureka-local-model-test.json',
        writeSidecar: (sidecarFile, payload) => writes.push({ path: sidecarFile, payload }),
        ...overrides
      })
    )
  }

  it('健康启动成功 → 原子写 running:true（port/base_url/backend/pid/updated_at）', async () => {
    const writes: Array<{ path: string; payload: EurekaLocalModelSidecar }> = []
    const service = recordingService(
      {
        allocatePort: () => Promise.resolve(50100),
        spawnServer: () => createFakeChild(9300).child,
        now: () => 1_700_000_000_000
      },
      writes
    )

    await service.ensure()

    expect(writes.length).toBeGreaterThan(0)
    const last = writes[writes.length - 1]
    expect(last.path).toBe('X:/tmp/eureka-local-model-test.json')
    expect(last.payload).toEqual({
      running: true,
      port: 50100,
      base_url: 'http://127.0.0.1:50100/v1',
      backend: 'cpu',
      pid: 9300,
      updated_at_ms: 1_700_000_000_000
    })
  })

  it('stop() → 写 running:false 且保留最后 port / updated_at', async () => {
    const writes: Array<{ path: string; payload: EurekaLocalModelSidecar }> = []
    let clock = 1_700_000_000_000
    const service = recordingService(
      {
        allocatePort: () => Promise.resolve(50101),
        spawnServer: () => createFakeChild(9301).child,
        now: () => {
          clock += 1000
          return clock
        }
      },
      writes
    )

    await service.ensure()
    const startWrite = writes[writes.length - 1]
    await service.stop()
    const stopWrite = writes[writes.length - 1]

    expect(stopWrite.payload.running).toBe(false)
    expect(stopWrite.payload.port).toBe(50101)
    expect(stopWrite.payload.base_url).toBe('http://127.0.0.1:50101/v1')
    expect(stopWrite.payload.backend).toBe('cpu')
    expect(stopWrite.payload.updated_at_ms).toBeGreaterThanOrEqual(startWrite.payload.updated_at_ms)
  })

  it('崩溃退出 → 反映真实 running:false（不重启时保持 false）', async () => {
    const writes: Array<{ path: string; payload: EurekaLocalModelSidecar }> = []
    const handle = createFakeChild(9302)
    const service = recordingService(
      {
        allocatePort: () => Promise.resolve(50102),
        spawnServer: () => handle.child,
        maxCrashRestarts: 0
      },
      writes
    )

    await service.ensure()
    expect(writes[writes.length - 1].payload.running).toBe(true)

    // 模拟 llama-server 异常退出
    for (const cb of handle.exitCallbacks) cb(1)

    const last = writes[writes.length - 1]
    expect(last.payload.running).toBe(false)
    expect(last.payload.port).toBe(50102)
    expect(service.status().running).toBe(false)
  })

  it('sidecar 写失败 → 主流程不崩（ensure 仍成功）', async () => {
    const service = new EurekaLocalModelService(
      baseDeps({
        probeBackend: probes({ cuda: false, vulkan: false, cpu: true }),
        allocatePort: () => Promise.resolve(50103),
        spawnServer: () => createFakeChild(9303).child,
        checkHealth: () => Promise.resolve(true),
        writeSidecar: () => {
          throw new Error('disk full')
        }
      })
    )

    const status = await service.ensure()
    expect(status.running).toBe(true)
  })
})

describe('EurekaLocalModelService', () => {
  it('后端顺序冻结为 cuda→vulkan→cpu', () => {
    expect([...EUREKA_LOCAL_BACKENDS]).toEqual(['cuda', 'vulkan', 'cpu'])
  })

  it('status()：degraded 恒 true 且字段完整', () => {
    const service = new EurekaLocalModelService(baseDeps())
    const status = service.status()
    expect(status).toEqual({
      running: false,
      backend: null,
      port: null,
      model: null,
      pid: null,
      degraded: true
    })
  })

  it('模型缺失 → ensure 明确报错，不返回 running', async () => {
    const service = new EurekaLocalModelService(
      baseDeps({
        existsSync: () => false,
        probeBackend: probes({ cuda: true, vulkan: true, cpu: true })
      })
    )
    await expect(service.ensure()).rejects.toThrow(/local model file missing/)
    expect(service.status().running).toBe(false)
    expect(service.status().model).toBeNull()
    expect(service.status().detail).toContain('missing')
  })

  it('反事实：cuda/vulkan 健康失败 → 回落 cpu，绝不报 cuda', async () => {
    const spawnOrder: Array<{ port: number; exe: string }> = []
    let pid = 4000
    let nextPort = 50001
    const service = new EurekaLocalModelService(
      baseDeps({
        probeBackend: probes({ cuda: true, vulkan: true, cpu: true }),
        allocatePort: () => Promise.resolve(nextPort++),
        spawnServer: (options) => {
          const port = Number(options.args[options.args.indexOf('--port') + 1])
          spawnOrder.push({ port, exe: options.exe })
          return createFakeChild(++pid).child
        },
        checkHealth: (baseUrl) => Promise.resolve(baseUrl.endsWith(':50003')),
        healthTimeoutMs: 200,
        healthPollIntervalMs: 20
      })
    )

    const status = await service.ensure()
    expect(spawnOrder.map((call) => call.port)).toEqual([50001, 50002, 50003])
    expect(status.running).toBe(true)
    expect(status.backend).toBe('cpu')
    expect(status.backend).not.toBe('cuda')
    expect(status.backend).not.toBe('vulkan')
    expect(status.pid).toBe(4003)
    expect(status.model).toBe(EUREKA_LOCAL_MODEL_ID)
    expect(status.degraded).toBe(true)
  })

  it('cuda 启动抛错 → 回落（vulkan 探测不可用 → cpu）', async () => {
    let pid = 7000
    const service = new EurekaLocalModelService(
      baseDeps({
        probeBackend: probes({ cuda: true, vulkan: false, cpu: true }),
        allocatePort: () => Promise.resolve(60000),
        spawnServer: (options) => {
          if (options.exe.includes('cuda')) throw new Error('cuda binary crashed')
          return createFakeChild(++pid).child
        },
        checkHealth: () => Promise.resolve(true)
      })
    )
    const status = await service.ensure()
    expect(status.running).toBe(true)
    expect(status.backend).toBe('cpu')
    expect(status.backend).not.toBe('cuda')
  })

  it('健康轮询成功：真本地假 HTTP server（/health 200）', async () => {
    const { port } = await startHealthServer(200)
    const service = new EurekaLocalModelService(
      baseDeps({
        probeBackend: probes({ cuda: false, vulkan: false, cpu: true }),
        allocatePort: () => Promise.resolve(port),
        spawnServer: () => createFakeChild(8123).child,
        healthTimeoutMs: 3_000,
        healthPollIntervalMs: 20
      })
    )
    const status = await service.ensure()
    expect(status.running).toBe(true)
    expect(status.port).toBe(port)
    expect(status.backend).toBe('cpu')
  })

  it('健康轮询超时：/health 非 200 → ensure 报错且不 running', async () => {
    const { port } = await startHealthServer(404)
    const service = new EurekaLocalModelService(
      baseDeps({
        probeBackend: probes({ cuda: false, vulkan: false, cpu: true }),
        allocatePort: () => Promise.resolve(port),
        spawnServer: () => createFakeChild(8124).child,
        healthTimeoutMs: 300,
        healthPollIntervalMs: 50
      })
    )
    await expect(service.ensure()).rejects.toThrow(/no local model backend available/)
    expect(service.status().running).toBe(false)
  })

  it('packaged ensure：cwd/mkdir 落 <userData>/eureka/**（不在 runtimeRoot），env 含 bundled PATH + PYTHONDONTWRITEBYTECODE', async () => {
    const mkdirs: string[] = []
    const captured: Array<{ cwd: string; env: NodeJS.ProcessEnv }> = []
    const service = new EurekaLocalModelService(
      baseDeps({
        isPackaged: () => true,
        env: () => ({
          EUREKA_IS_PACKAGED: '1',
          EUREKA_USER_DATA_DIR: 'C:/UD',
          EUREKA_RUNTIME_ROOT: 'C:/res/runtime',
          PATH: 'C:\\Windows'
        }),
        existsSync: () => true,
        mkdirSync: (dir) => {
          mkdirs.push(dir)
        },
        probeBackend: probes({ cuda: false, vulkan: false, cpu: true }),
        allocatePort: () => Promise.resolve(50111),
        spawnServer: (options) => {
          captured.push({ cwd: options.cwd, env: options.env })
          return createFakeChild(9311).child
        },
        checkHealth: () => Promise.resolve(true)
      })
    )

    const status = await service.ensure()
    expect(status.running).toBe(true)
    expect(captured.length).toBe(1)
    const writableCwd = path.join('C:/UD', 'eureka', 'model', 'llama', 'cpu')
    expect(captured[0].cwd).toBe(writableCwd)
    expect(captured[0].cwd).not.toContain('C:/res/runtime')
    expect(mkdirs).toContain(writableCwd)
    expect(mkdirs.every((dir) => !dir.includes('C:/res/runtime'))).toBe(true)
    const parts = String(captured[0].env.PATH).split(';')
    expect(parts).toContain('C:\\res\\runtime\\python')
    expect(parts).toContain('C:\\res\\runtime\\node')
    expect(parts).toContain('C:\\res\\runtime\\git\\cmd')
    expect(parts).toContain('C:\\res\\runtime\\git\\usr\\bin')
    expect(parts).toContain('C:\\Windows')
    expect(captured[0].env.PYTHONDONTWRITEBYTECODE).toBe('1')
  })

  it('ensure 并发幂等：共享同一 in-flight（spawn 仅一次）', async () => {
    let spawnCount = 0
    const service = new EurekaLocalModelService(
      baseDeps({
        probeBackend: probes({ cuda: false, vulkan: false, cpu: true }),
        allocatePort: () => Promise.resolve(50010),
        spawnServer: () => {
          spawnCount += 1
          return createFakeChild(9001).child
        },
        checkHealth: () => Promise.resolve(true)
      })
    )
    const [a, b] = await Promise.all([service.ensure(), service.ensure()])
    expect(spawnCount).toBe(1)
    expect(a.pid).toBe(9001)
    expect(b.pid).toBe(9001)
  })

  it('stop() 按自身 pid 清理并回到未 running', async () => {
    const handle = createFakeChild(9100)
    const service = new EurekaLocalModelService(
      baseDeps({
        probeBackend: probes({ cuda: false, vulkan: false, cpu: true }),
        allocatePort: () => Promise.resolve(50020),
        spawnServer: () => handle.child,
        checkHealth: () => Promise.resolve(true)
      })
    )
    await service.ensure()
    expect(service.status().running).toBe(true)
    await service.stop()
    expect(handle.killed()).toBe(true)
    expect(service.status().running).toBe(false)
    expect(service.status().pid).toBeNull()
  })

  it('公开常量/通道与契约一致', () => {
    expect(EUREKA_LOCAL_MODEL_SHA256).toBe('590D2479D401DB206FE12A4562294D2DE6211E06338A6E34FBAD64B32F1469D0')
    expect(EUREKA_LOCAL_MODEL_CHANNELS).toEqual({
      status: 'eureka-local-model:status',
      ensure: 'eureka-local-model:ensure',
      stop: 'eureka-local-model:stop',
      restart: 'eureka-local-model:restart',
      probe: 'eureka-local-model:probe'
    })
  })
})

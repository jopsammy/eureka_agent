import { vi } from 'vitest'

// D1（W4-07，F702 面-B）：核镜像基址现为 fail-closed —— EurekaAgentService.requireKernelMirrorBaseUrl()
// 在 env 未设/空/非法时抛错，不再静默回落 127.0.0.1:4096。既有主进程测试大量以
// `127.0.0.1:4096` 的 fetch mock 验证核镜像读面（list / children / 单会话反查 / stop 级联 kernel 腿）。
// 为使这些测试继续表达「核镜像可达」语义，此处显式提供测试基准基址（**测试夹具，非产品默认**；
// 产品代码路径无 4096 回落）。EurekaAgentService.d1KernelBaseUrl.test 自行 delete/set env 以验 fail-closed。
if (process.env.EUREKA_KERNEL_BASE_URL === undefined || process.env.EUREKA_KERNEL_BASE_URL === '') {
  process.env.EUREKA_KERNEL_BASE_URL = 'http://127.0.0.1:4096'
}

// 注意：不再在此处 `vi.mock('@logger')`。
// 本项目 vite 固定为 rolldown-vite（pnpm override），vi.mock 对 `@logger` 路径别名拦截失效，
// 真实 LoggerService 会被加载并抛 "NOT support worker thread yet"。
// 改由 vitest.config.ts 把 `@logger` 别名直接指向 tests/__mocks__/LoggerService.ts 替身。

// Mock electron modules that are commonly used in main process
vi.mock('electron', () => {
  const mock = {
    app: {
      getPath: vi.fn((key: string) => {
        switch (key) {
          case 'userData':
            return '/mock/userData'
          case 'temp':
            return '/mock/temp'
          case 'logs':
            return '/mock/logs'
          default:
            return '/mock/unknown'
        }
      }),
      getVersion: vi.fn(() => '1.0.0'),
      setPath: vi.fn()
    },
    ipcMain: {
      handle: vi.fn(),
      on: vi.fn(),
      once: vi.fn(),
      removeHandler: vi.fn(),
      removeAllListeners: vi.fn()
    },
    BrowserWindow: vi.fn(),
    dialog: {
      showErrorBox: vi.fn(),
      showMessageBox: vi.fn(),
      showOpenDialog: vi.fn(),
      showSaveDialog: vi.fn()
    },
    shell: {
      openExternal: vi.fn(),
      showItemInFolder: vi.fn()
    },
    session: {
      defaultSession: {
        clearCache: vi.fn(),
        clearStorageData: vi.fn()
      }
    },
    webContents: {
      getAllWebContents: vi.fn(() => [])
    },
    systemPreferences: {
      getMediaAccessStatus: vi.fn(),
      askForMediaAccess: vi.fn()
    },
    nativeTheme: {
      themeSource: 'system',
      shouldUseDarkColors: false,
      on: vi.fn(),
      removeListener: vi.fn()
    },
    screen: {
      getPrimaryDisplay: vi.fn(),
      getAllDisplays: vi.fn()
    },
    Notification: vi.fn(),
    net: {
      fetch: vi.fn()
    }
  }

  return { __esModule: true, ...mock, default: mock }
})

// Mock Winston for LoggerService dependencies
// （必须提供 default 导出：LoggerService 用 `import winston from 'winston'` 默认导入；
//   缺失 default 时 `pool: 'forks'` 下真实 LoggerService 会因 "No default export on winston mock" 崩溃）
// F20 批 3 实证：测试文件普遍在 afterEach 调 vi.restoreAllMocks()，会把 setup 级
// vi.fn 的 mockImplementation 一并重置 → 第二用例起 createLogger 返 undefined、
// Store/DailyRotateFile 实例缺方法全图崩。本组 mock 改用普通函数（非 vi.fn），
// 对 restoreAllMocks 免疫；无人对这些面做调用断言。
vi.mock('winston', () => {
  const makeLogger = () => ({
    log: () => {},
    error: () => {},
    warn: () => {},
    info: () => {},
    debug: () => {},
    level: 'info',
    on: () => {},
    end: () => {},
    // E32/OB-17 起真实 LoggerService 构造期经 TransportRecoveryGuard.attachAll()
    // 调用 logger.add(transport)（LoggerService.ts:126）；rolldown-vite 下别名/本地
    // 路径 vi.mock 拦截不可靠（§4.9），真实 LoggerService 可能进入模块图，
    // mock 必须覆盖构造期触达面，否则全图崩于 "this.logger.add is not a function"。
    add: () => {},
    remove: () => {},
    clear: () => {},
    close: () => {}
  })
  const winstonMock = {
    createLogger: makeLogger,
    format: {
      combine: vi.fn(),
      splat: vi.fn(),
      timestamp: vi.fn(),
      errors: vi.fn(),
      json: vi.fn()
    },
    transports: {
      Console: vi.fn(),
      File: vi.fn()
    }
  }
  return { __esModule: true, ...winstonMock, default: winstonMock }
})

// Mock winston-daily-rotate-file
vi.mock('winston-daily-rotate-file', () => {
  class FakeDailyRotateFile {
    on(): void {}
    log(): void {}
    logStream = { on: () => {} }
    close(): void {}
  }
  return {
    __esModule: true,
    default: FakeDailyRotateFile
  }
})

// Mock electron-store to avoid file system operations
vi.mock('electron-store', () => {
  class FakeStore {
    get(_key: string, defaultValue?: unknown): unknown {
      return defaultValue
    }
    set(): void {}
    delete(): void {}
    clear(): void {}
    has(): boolean {
      return false
    }
    store = {}
  }
  return {
    __esModule: true,
    default: FakeStore
  }
})

// Mock Node.js modules
vi.mock('node:os', () => {
  const mock = {
    platform: vi.fn(() => 'darwin'),
    arch: vi.fn(() => 'x64'),
    version: vi.fn(() => '20.0.0'),
    cpus: vi.fn(() => [{ model: 'Mock CPU' }]),
    homedir: vi.fn(() => '/mock/home'),
    totalmem: vi.fn(() => 8 * 1024 * 1024 * 1024) // 8GB
  }
  return { ...mock, default: mock }
})

vi.mock('node:path', async () => {
  const actual = await vi.importActual('node:path')
  return {
    ...actual,
    join: vi.fn((...args: string[]) => args.join('/')),
    resolve: vi.fn((...args: string[]) => args.join('/'))
  }
})

vi.mock('node:fs', () => {
  const mock = {
    promises: {
      access: vi.fn(),
      readFile: vi.fn(),
      writeFile: vi.fn(),
      mkdir: vi.fn(),
      readdir: vi.fn(),
      stat: vi.fn(),
      unlink: vi.fn(),
      rmdir: vi.fn()
    },
    existsSync: vi.fn(),
    readFileSync: vi.fn(),
    writeFileSync: vi.fn(),
    mkdirSync: vi.fn(),
    readdirSync: vi.fn(),
    statSync: vi.fn(),
    unlinkSync: vi.fn(),
    rmdirSync: vi.fn(),
    createReadStream: vi.fn(),
    createWriteStream: vi.fn()
  }

  return { ...mock, default: mock }
})

/* oslint-disable @typescript-eslint/no-empty-function */

// @logger 的测试替身（被 vitest.config.ts 的 `@logger` alias 直接指向）。
//
// 根因：本项目把 `vite` 固定为 rolldown-vite@7.3.0（pnpm override，vitest 也复用），
// 其 `vi.mock('@logger')` 对路径别名的拦截失效（bare 包如 winston/electron 可 mock，别名不行），
// 导致真实 LoggerService 被加载、在 threads 池里抛 "NOT support worker thread yet"。
//
// 因此不走 vi.mock，而是把 `@logger` 别名直接指向本替身：`import { loggerService } from '@logger'`
// 会解析到本文件，真实 LoggerService 永不加载，也无需完整 electron/winston mock。

class MockLoggerService {
  private static instance: MockLoggerService

  public static getInstance(): MockLoggerService {
    if (!MockLoggerService.instance) {
      MockLoggerService.instance = new MockLoggerService()
    }
    return MockLoggerService.instance
  }

  public withContext(): MockLoggerService {
    return this
  }
  public finish(): void {}
  public setLevel(): void {}
  public getLevel(): string {
    return 'silly'
  }
  public resetLevel(): void {}
  public getLogsDir(): string {
    return '/mock/logs'
  }
  public getBaseLogger(): unknown {
    return {}
  }
  public error(..._args: unknown[]): void {}
  public warn(..._args: unknown[]): void {}
  public info(..._args: unknown[]): void {}
  public verbose(..._args: unknown[]): void {}
  public debug(..._args: unknown[]): void {}
  public silly(..._args: unknown[]): void {}
}

export const loggerService = MockLoggerService.getInstance()

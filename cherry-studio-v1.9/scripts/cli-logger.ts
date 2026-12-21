/**
 * CLI 专用 @logger 替身（console 输出版）
 *
 * scripts/tsconfig.cli.json 把 `@logger` 别名钉到本文件，使 agents-data-migration-cli
 * 在纯 node/tsx 下（无 electron/winston 运行时）加载 DataMigrationService 时，
 * 日志链可用且**输出到 stdout**——迁移的「先重指后删除」日志证据从 CLI 输出采集。
 * 接口形状与 src/main/services/LoggerService 及 tests/__mocks__/LoggerService 对齐。
 */

class CliLoggerService {
  private static instance: CliLoggerService
  private ctx = ''

  public static getInstance(): CliLoggerService {
    if (!CliLoggerService.instance) {
      CliLoggerService.instance = new CliLoggerService()
    }
    return CliLoggerService.instance
  }

  public withContext(context: string): CliLoggerService {
    const next = new CliLoggerService()
    next.ctx = context
    return next
  }

  public finish(): void {}
  public setLevel(): void {}
  public getLevel(): string {
    return 'silly'
  }
  public resetLevel(): void {}
  public getLogsDir(): string {
    return process.cwd()
  }
  public getBaseLogger(): unknown {
    return {}
  }

  private emit(level: string, args: unknown[]): void {
    const line = args
      .map((a) => (typeof a === 'string' ? a : JSON.stringify(a)))
      .join(' ')
    // eslint-disable-next-line no-console
    console.log(`[cli][${level}]${this.ctx ? `[${this.ctx}]` : ''} ${line}`)
  }

  public error(...args: unknown[]): void {
    this.emit('ERROR', args)
  }
  public warn(...args: unknown[]): void {
    this.emit('WARN', args)
  }
  public info(...args: unknown[]): void {
    this.emit('INFO', args)
  }
  public verbose(...args: unknown[]): void {
    this.emit('VERBOSE', args)
  }
  public debug(...args: unknown[]): void {
    this.emit('DEBUG', args)
  }
  public silly(...args: unknown[]): void {
    this.emit('SILLY', args)
  }
}

export const loggerService = CliLoggerService.getInstance()

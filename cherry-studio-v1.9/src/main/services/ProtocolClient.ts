import { exec } from 'node:child_process'
import fs from 'node:fs/promises'
import path from 'node:path'
import { promisify } from 'node:util'

import { loggerService } from '@logger'
import { app } from 'electron'

import { handleProvidersProtocolUrl } from './urlschema/handle-providers'
import { handleMcpProtocolUrl } from './urlschema/mcp-install'
import { windowService } from './WindowService'

const logger = loggerService.withContext('ProtocolClient')

export const CHERRY_STUDIO_PROTOCOL = 'eurekaagent'

/**
 * f42 E1（2026-11-26）：协议注册分支决策（纯函数，可单测）。
 *
 * dev（`process.defaultApp`）= 由 `electron.exe <appPath>` 启动，OS 唤起必须带 execPath + app 入口路径，
 * 否则注册表会被写成裸 `electron.exe "%1"`（缺 app 路径、唤起失效）。
 * packaged = 可执行文件自身即入口，单参注册即可。
 *
 * 关键：**不得**在 dev 分支之后再无条件注册一次——原缺陷正是第二次无参注册覆盖了前一次带参注册。
 *
 * V23b（2026-11-26）：dev 注册参数追加 `--user-data-dir=<本实例 userData>`。
 * 多开浅隔离下各实例 userData 各异；OS 经注册表拉起的新 electron 若不带该开关，会落到默认 userData
 * 而**不加入运行中的本实例**（不触发 single-instance `second-instance` 转发），renderer 收不到
 * `protocol-data`。带上与本实例一致的 userData 后，唤起进程与本实例共用单例锁 → 行为回落到运行实例。
 */
export interface ProtocolClientPlan {
  /** 是否执行注册（dev 且 argv 不足时为 false：拿不到 app 路径，无法构造可用带参命令）。 */
  shouldRegister: boolean
  /** 传给 `setAsDefaultProtocolClient` 的第 2 参（execPath）；`null` = 单参注册。 */
  execPath: string | null
  /** 传给 `setAsDefaultProtocolClient` 的第 3 参（args）。 */
  args: string[]
}

export function resolveProtocolClientPlan(params: {
  defaultApp: boolean | undefined
  argv: readonly string[]
  execPath: string
  /** dev 分支追加的实例 userData（`--user-data-dir=<此值>`）；缺省/空 = 不追加（避免写死路径）。 */
  userDataDir?: string
}): ProtocolClientPlan {
  if (params.defaultApp) {
    // dev：必须显式带 execPath + app 入口路径；argv 不足则无法构造可用命令 → 不注册。
    if (params.argv.length >= 2) {
      const args = [params.argv[1]]
      // 带上本实例 userData：OS 唤起会复用本实例单例锁，深链转发到运行中的实例。
      if (params.userDataDir) {
        args.push(`--user-data-dir=${params.userDataDir}`)
      }
      return { shouldRegister: true, execPath: params.execPath, args }
    }
    return { shouldRegister: false, execPath: null, args: [] }
  }
  // packaged：单参注册，**不**再追加 execPath/args（避免覆盖/污染上次注册）。
  return { shouldRegister: true, execPath: null, args: [] }
}

/**
 * dev 注册时使用的本实例 userData 目录。
 * 首选 `app.getPath('userData')`——`@main/config`（index.ts 顶部 import，先于 whenReady）已把 userData
 * 重定向到实例目录（E59：`EUREKA_DEV_USER_DATA` 优先，否则 `<userData>Dev`），故注册时读到的是实例目录。
 * 仅在 getPath 抛错/为空时回退到等价的 `EUREKA_DEV_USER_DATA` env；两者皆缺 → `undefined`（不追加开关，
 * 绝不写死路径）。
 */
function resolveUserDataDir(app: Electron.App): string | undefined {
  try {
    const dir = app.getPath('userData')
    if (dir) return dir
  } catch {
    // 继续走 env 回退
  }
  const envDir = process.env.EUREKA_DEV_USER_DATA
  return envDir || undefined
}

export function registerProtocolClient(app: Electron.App) {
  const plan = resolveProtocolClientPlan({
    defaultApp: process.defaultApp,
    argv: process.argv,
    execPath: process.execPath,
    userDataDir: resolveUserDataDir(app)
  })
  if (!plan.shouldRegister) return
  if (plan.execPath !== null) {
    app.setAsDefaultProtocolClient(CHERRY_STUDIO_PROTOCOL, plan.execPath, plan.args)
  } else {
    app.setAsDefaultProtocolClient(CHERRY_STUDIO_PROTOCOL)
  }
}

export function handleProtocolUrl(url: string) {
  if (!url) return
  // Process the URL that was used to open the app
  // The url will be in the format: eurekaagent://data?param1=value1&param2=value2

  // Parse the URL and extract parameters
  const urlObj = new URL(url)
  const params = new URLSearchParams(urlObj.search)

  switch (urlObj.hostname.toLowerCase()) {
    case 'mcp':
      handleMcpProtocolUrl(urlObj)
      return
    case 'providers':
      void handleProvidersProtocolUrl(urlObj)
      return
  }

  // You can send the data to your renderer process
  const mainWindow = windowService.getMainWindow()

  if (mainWindow && !mainWindow.isDestroyed()) {
    mainWindow.webContents.send('protocol-data', {
      url,
      params: Object.fromEntries(params.entries())
    })
  }
}

const execAsync = promisify(exec)

const DESKTOP_FILE_NAME = 'eurekaagent-url-handler.desktop'

/**
 * Sets up deep linking for the AppImage build on Linux by creating a .desktop file.
 * This allows the OS to open eurekaagent:// URLs with this App.
 */
export async function setupAppImageDeepLink(): Promise<void> {
  // Only run on Linux and when packaged as an AppImage
  if (process.platform !== 'linux' || !process.env.APPIMAGE) {
    return
  }

  logger.debug('AppImage environment detected on Linux, setting up deep link.')

  try {
    const appPath = app.getPath('exe')
    if (!appPath) {
      logger.error('Could not determine App path.')
      return
    }

    const homeDir = app.getPath('home')
    const applicationsDir = path.join(homeDir, '.local', 'share', 'applications')
    const desktopFilePath = path.join(applicationsDir, DESKTOP_FILE_NAME)

    // Ensure the applications directory exists
    await fs.mkdir(applicationsDir, { recursive: true })

    // Content of the .desktop file
    // %U allows passing the URL to the application
    // NoDisplay=true hides it from the regular application menu
    const desktopFileContent = `[Desktop Entry]
Name=Eureka Agent
Exec=${escapePathForExec(appPath)} %U
Terminal=false
Type=Application
MimeType=x-scheme-handler/${CHERRY_STUDIO_PROTOCOL};
NoDisplay=true
`

    // Write the .desktop file (overwrite if exists)
    await fs.writeFile(desktopFilePath, desktopFileContent, 'utf-8')
    logger.debug(`Created/Updated desktop file: ${desktopFilePath}`)

    // Update the desktop database
    // It's important to update the database for the changes to take effect
    try {
      const { stdout, stderr } = await execAsync(`update-desktop-database ${escapePathForExec(applicationsDir)}`)
      if (stderr) {
        logger.warn(`update-desktop-database stderr: ${stderr}`)
      }
      logger.debug(`update-desktop-database stdout: ${stdout}`)
      logger.debug('Desktop database updated successfully.')
    } catch (updateError) {
      logger.error('Failed to update desktop database:', updateError as Error)
      // Continue even if update fails, as the file is still created.
    }
  } catch (error) {
    // Log the error but don't prevent the app from starting
    logger.error('Failed to setup AppImage deep link:', error as Error)
  }
}

/**
 * Escapes a path for safe use within the Exec field of a .desktop file
 * and for shell commands. Handles spaces and potentially other special characters
 * by quoting.
 */
function escapePathForExec(filePath: string): string {
  // Simple quoting for paths with spaces.
  return `'${filePath.replace(/'/g, "'\\''")}'`
}

/**
 * packagedBootstrap.ts — 打包态最早期的环境变量 / userData / 工程根初始化
 *
 * 执行时机（关键）：
 * - 必须在 `@main/config` 以及任何依赖 `app.getPath('userData')` 的模块初始化之前生效；
 * - 通过 `index.ts` 顶部副作用导入（早于 `./bootstrap` 与 `@main/config`）。
 *
 * 契约：
 * - 打包态设置 `EUREKA_IS_PACKAGED=1`、`EUREKA_RUNTIME_ROOT=<resourcesPath>/runtime`；
 * - 缓存目录：`EUREKA_CACHE_DIR` > `<dirname(execPath)>/eureka-cache-dir.txt` > Electron 默认 userData；
 * - 默认工程根：`EUREKA_PROJECT_ROOT` > `<documents>/EurekaProjects`（fallback `<homedir>/Documents/EurekaProjects`）；
 *   `documents` 取自 `app.getPath('documents')`（Windows `~\Documents` / macOS `~/Documents` / Linux XDG user-dirs，缺省 `~/Documents`）；
 * - 运行期可写数据统一到 `<EUREKA_USER_DATA_DIR>/eureka`，注入 env（为空才写）并创建全部目录；
 * - dev 不改变现有语义（apply 直接返回 packaged:false）。
 */

import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

import { app as electronApp } from 'electron'

import {
  buildPackagedRuntimeEnvMap,
  collectRuntimeDataDirs,
  resolveCacheDir,
  resolveDefaultPackagedProjectRoot,
  resolvePackagedRuntimeRoot,
  type EnvLike,
  type PathApi
} from './packagedPaths'

export interface PackagedBootstrapApp {
  isPackaged?: boolean
  getPath: (name: string) => string
  setPath: (name: string, target: string) => void
}

export interface PackagedBootstrapDeps {
  app?: PackagedBootstrapApp
  env?: EnvLike
  resourcesPath?: string
  execPath?: string
  platform?: string
  fs?: Pick<typeof fs, 'mkdirSync' | 'readFileSync' | 'existsSync' | 'copyFileSync'>
  path?: PathApi
  os?: { homedir: () => string }
}

export interface PackagedBootstrapInfo {
  packaged: boolean
  runtimeRoot?: string
  cacheDir?: string
  userDataDir?: string
  projectRoot?: string
  dataBase?: string
  envApplied: string[]
  dirsCreated: string[]
  errors: string[]
}

function trim(value: string | undefined): string {
  return (value ?? '').trim()
}

function errMsg(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}

function readTrimmed(env: EnvLike, key: string): string | undefined {
  const value = trim(env[key])
  return value.length > 0 ? value : undefined
}

function doApply(deps: PackagedBootstrapDeps): PackagedBootstrapInfo {
  const info: PackagedBootstrapInfo = {
    packaged: false,
    envApplied: [],
    dirsCreated: [],
    errors: []
  }
  const appLike = deps.app
  if (!appLike || appLike.isPackaged !== true) return info

  info.packaged = true
  const env: EnvLike = deps.env ?? process.env
  const p = deps.path ?? path
  // 合并默认 fs 与注入替身：旧测试只注入 mkdir/read，新增 exists/copy 调用不因缺键抛错。
  const fsImpl = { ...fs, ...(deps.fs ?? {}) } as NonNullable<PackagedBootstrapDeps['fs']>
  const osImpl = deps.os ?? os

  const setEnv = (key: string, value: string): void => {
    env[key] = value
    info.envApplied.push(key)
  }

  const setEnvIfEmpty = (key: string, value: string): void => {
    if (!readTrimmed(env, key)) setEnv(key, value)
  }

  const safeExists = (target: string): boolean => {
    try {
      return fsImpl.existsSync(target) === true
    } catch (error) {
      info.errors.push(`exists ${target}: ${errMsg(error)}`)
      return false
    }
  }

  const safeMkdir = (dir: string): boolean => {
    if (!dir) return false
    try {
      fsImpl.mkdirSync(dir, { recursive: true })
      if (!info.dirsCreated.includes(dir)) info.dirsCreated.push(dir)
      return true
    } catch (error) {
      info.errors.push(`mkdir ${dir}: ${errMsg(error)}`)
      return false
    }
  }

  // 1) packaged 标识 + 核启动编排 + 统一 runtime 根（<resourcesPath>/runtime）
  setEnv('EUREKA_IS_PACKAGED', '1')
  // 干净机首启 engage：prokaryon 核 + lazy runtime（chatbox→后台 prewarm，而非只起桥）。
  // 显式 env 优先（不覆盖用户已有值）。
  setEnvIfEmpty('EUREKA_KERNEL_BACKEND', 'prokaryon')
  setEnvIfEmpty('EUREKA_LAZY_RUNTIME', '1')
  const explicitKernelPort = readTrimmed(env, 'EUREKA_KERNEL_PORT')
  const prokaryonPort =
    explicitKernelPort && Number.isInteger(Number(explicitKernelPort)) && Number(explicitKernelPort) > 0
      ? explicitKernelPort
      : '23336'
  setEnvIfEmpty('EUREKA_KERNEL_BASE_URL', `http://127.0.0.1:${prokaryonPort}`)
  const resourcesPath = deps.resourcesPath ?? ((process as unknown as { resourcesPath?: string }).resourcesPath ?? '')
  const runtimeRoot = readTrimmed(env, 'EUREKA_RUNTIME_ROOT') || (resourcesPath ? resolvePackagedRuntimeRoot(resourcesPath, p) : '')
  if (runtimeRoot) {
    if (readTrimmed(env, 'EUREKA_RUNTIME_ROOT') !== runtimeRoot) setEnv('EUREKA_RUNTIME_ROOT', runtimeRoot)
    info.runtimeRoot = runtimeRoot
  }

  // 2) 缓存目录（env > 安装根配置文件 > Electron 默认 userData）
  let currentUserData = ''
  try {
    currentUserData = appLike.getPath('userData')
  } catch (error) {
    info.errors.push(`getPath(userData): ${errMsg(error)}`)
  }
  const execPath = deps.execPath ?? process.execPath
  const cacheDir = resolveCacheDir({
    env,
    execPath,
    pathImpl: p,
    readFileSync: (file) => fsImpl.readFileSync(file)
  })
  let userDataDir = currentUserData
  if (cacheDir) {
    const cacheMkdirOk = safeMkdir(cacheDir)
    if (!cacheMkdirOk) {
      // H6：缓存目录不可创建/不可写 → 回退 Electron 默认 userData（不得继续用坏路径）。
      info.errors.push(`cache dir unavailable, falling back to default userData: ${cacheDir}`)
    } else {
      let setPathOk = true
      try {
        if (!currentUserData || p.normalize(currentUserData) !== p.normalize(cacheDir)) {
          appLike.setPath('userData', cacheDir)
        }
      } catch (error) {
        setPathOk = false
        info.errors.push(`setPath(userData): ${errMsg(error)}`)
      }
      if (setPathOk) {
        userDataDir = cacheDir
        info.cacheDir = cacheDir
      } else {
        info.errors.push(`cache dir rejected, falling back to default userData: ${cacheDir}`)
      }
    }
  }
  if (userDataDir) {
    setEnv('EUREKA_USER_DATA_DIR', userDataDir)
    info.userDataDir = userDataDir
  }

  // 3) 默认用户工程根（不把应用根当工程根）
  let projectRoot = readTrimmed(env, 'EUREKA_PROJECT_ROOT')
  if (!projectRoot) {
    let documentsPath = ''
    try {
      documentsPath = appLike.getPath('documents') || ''
    } catch (error) {
      info.errors.push(`getPath(documents): ${errMsg(error)}`)
    }
    let homedir = ''
    try {
      homedir = osImpl.homedir() || ''
    } catch {
      /* fallback handled by pure function */
    }
    projectRoot = resolveDefaultPackagedProjectRoot({ documentsPath, homedir, pathImpl: p })
    setEnv('EUREKA_PROJECT_ROOT', projectRoot)
  }
  info.projectRoot = projectRoot
  if (p.isAbsolute(projectRoot)) safeMkdir(projectRoot)

  // 4) 运行期可写数据根 = <EUREKA_USER_DATA_DIR>/eureka
  if (userDataDir) {
    const dataBase = p.join(userDataDir, 'eureka')
    info.dataBase = dataBase
    safeMkdir(dataBase)
    const explicitAnchorsStateDir =
      readTrimmed(env, 'EUREKA_ANCHORS_STATE_DIR') ?? readTrimmed(env, 'EUREKA_BRIDGE_ANCHORS_DIR')
    const envOptions = {
      projectRoot,
      userDataDir,
      ...(explicitAnchorsStateDir ? { anchorsStateDir: explicitAnchorsStateDir } : {})
    }
    const envMap = buildPackagedRuntimeEnvMap(dataBase, p, envOptions)
    for (const [key, value] of Object.entries(envMap)) {
      if (!readTrimmed(env, key)) setEnv(key, value)
    }
    for (const dir of collectRuntimeDataDirs(dataBase, p, envOptions)) safeMkdir(dir)

    // 5) provider 契约种子（bundled source → userData dest；不覆盖用户已修改 dest）
    const providerDir = p.join(dataBase, 'provider')
    safeMkdir(providerDir)
    const destContract = p.join(providerDir, 'provider_contract.json')
    if (runtimeRoot) {
      const sourceContract = p.join(
        runtimeRoot,
        'modules',
        '模块i_EurekaProkaryon',
        'contracts',
        'provider_contract.json'
      )
      const sourceExists = safeExists(sourceContract)
      let destReady = safeExists(destContract)
      if (sourceExists && !destReady) {
        try {
          fsImpl.copyFileSync(sourceContract, destContract)
          destReady = true
        } catch (error) {
          info.errors.push(`copy provider_contract: ${errMsg(error)}`)
        }
      }
      if (!sourceExists) {
        // 随包种子缺失：只诊断、不伪造（dest 若已存在仍可继续用；不覆盖）。
        info.errors.push(`provider contract seed missing: ${sourceContract}`)
      }
      if (destReady) setEnvIfEmpty('EUREKA_PROVIDER_CONTRACT', destContract)
    }
    setEnvIfEmpty('EUREKA_PROVIDER_KEYS_PATH', p.join(providerDir, 'provider_keys.json'))
  }

  return info
}

let lastResult: PackagedBootstrapInfo | null = null

/** 应用打包态 bootstrap（纯副作用集中在此；可注入依赖便于单测）。 */
export function applyPackagedBootstrap(deps: PackagedBootstrapDeps = {}): PackagedBootstrapInfo {
  const result = doApply(deps)
  lastResult = result
  return result
}

export function getLastPackagedBootstrap(): PackagedBootstrapInfo | null {
  return lastResult
}

/** 是否已由缓存目录契约覆盖 userData（供 bootstrap.ts 的 initAppDataDir 让路）。 */
export function wasPackagedCacheDirApplied(): boolean {
  return lastResult?.packaged === true && typeof lastResult.cacheDir === 'string'
}

// 最早期的副作用入口：仅打包态（app.isPackaged === true）生效；dev/测试无副作用。
try {
  const appLike = electronApp as unknown as PackagedBootstrapApp | undefined
  if (appLike && appLike.isPackaged === true) {
    applyPackagedBootstrap({ app: appLike })
  }
} catch {
  /* bootstrap 失败不阻止模块加载（消费方 fail-loud / 诊断见 getLastPackagedBootstrap） */
}

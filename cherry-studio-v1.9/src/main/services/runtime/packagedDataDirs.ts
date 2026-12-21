/**
 * packagedDataDirs.ts — 打包态可写数据目录解析（纯路径 helper，无 Electron 依赖）
 *
 * 打包态安装目录（resources/runtime）可能只读；所有可写 cwd / 目录统一落
 * `<EUREKA_USER_DATA_DIR>/eureka/**`（未注入时回退 `<home>/.eureka-cherry`）。
 */
import fs from 'node:fs'
import os from 'node:os'
import path from 'node:path'

export type EnvLike = Record<string, string | undefined>

export const EUREKA_DATA_FALLBACK_DIR = '.eureka-cherry'

function trim(value: string | undefined): string {
  return (value ?? '').trim()
}

/** 解析 userData 根：显式注入 > env `EUREKA_USER_DATA_DIR` > `<home>/.eureka-cherry`。 */
export function resolveEurekaUserDataDir(env: EnvLike = {}, explicitUserDataDir?: string): string {
  const explicit = trim(explicitUserDataDir)
  if (explicit) return path.resolve(explicit)
  const fromEnv = trim(env.EUREKA_USER_DATA_DIR)
  if (fromEnv) return path.resolve(fromEnv)
  return path.join(os.homedir(), EUREKA_DATA_FALLBACK_DIR)
}

/** `<userData>/eureka/<parts...>`。 */
export function resolveEurekaDataSubdir(
  env: EnvLike = {},
  parts: readonly string[] = [],
  explicitUserDataDir?: string
): string {
  return path.join(resolveEurekaUserDataDir(env, explicitUserDataDir), 'eureka', ...parts)
}

/** 确保可写目录存在；失败返回 false（调用方决定告警/中止），不抛。 */
export function ensureWritableDir(
  dir: string,
  mkdirSync: (dir: string, options?: { recursive?: boolean }) => void = (target, options) =>
    fs.mkdirSync(target, options)
): boolean {
  try {
    mkdirSync(dir, { recursive: true })
    return true
  } catch {
    return false
  }
}

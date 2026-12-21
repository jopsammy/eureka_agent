import { win32 } from 'node:path'

import { afterEach, describe, expect, it, vi } from 'vitest'

import { resolveDegradedToolAuditPath } from '../../eurekaDegradedToolAudit'
import { resolveEurekaLocalModelPaths } from '../../EurekaLocalModelService'
import { resolveRuntimePortsPath } from '../../../apiServer/portSpectrum'
import {
  applyPackagedBootstrap,
  type PackagedBootstrapApp,
  type PackagedBootstrapDeps
} from '../packagedBootstrap'
import { buildPackagedRuntimeEnvMap, type CacheDirConfigContent } from '../packagedPaths'

const P = win32

function makeFakeApp(input: {
  isPackaged?: boolean
  userData?: string
  documents?: string
  setPathThrowFor?: string[]
} = {}): {
  app: PackagedBootstrapApp
  state: { userData: string; setPathCalls: Array<{ name: string; target: string }> }
} {
  const state = {
    userData: input.userData ?? 'C:\\Users\\u\\AppData\\Roaming\\Eureka',
    setPathCalls: [] as Array<{ name: string; target: string }>
  }
  const app: PackagedBootstrapApp = {
    isPackaged: input.isPackaged ?? true,
    getPath: (name: string) => {
      if (name === 'userData') return state.userData
      if (name === 'documents') return input.documents ?? 'C:\\Users\\u\\Documents'
      return ''
    },
    setPath: (name: string, target: string) => {
      state.setPathCalls.push({ name, target })
      if (name === 'userData' && input.setPathThrowFor?.includes(target)) {
        throw new Error(`setPath failed: ${target}`)
      }
      if (name === 'userData') state.userData = target
    }
  }
  return { app, state }
}

function makeFakeFs(
  configFiles: Record<string, CacheDirConfigContent> = {},
  options: { existing?: string[]; mkdirFail?: string[] } = {}
) {
  const mkdirCalls: Array<{ dir: string; recursive: boolean }> = []
  const copyCalls: Array<{ src: string; dst: string }> = []
  const existing = new Set(options.existing ?? [])
  const mkdirFail = new Set(options.mkdirFail ?? [])
  return {
    mkdirCalls,
    copyCalls,
    fs: {
      mkdirSync: (dir: string, opts?: { recursive?: boolean }) => {
        mkdirCalls.push({ dir, recursive: opts?.recursive === true })
        if (mkdirFail.has(dir)) throw new Error(`EACCES mkdir ${dir}`)
        return undefined
      },
      readFileSync: (file: string) => {
        if (Object.prototype.hasOwnProperty.call(configFiles, file)) return configFiles[file]
        throw new Error(`ENOENT ${file}`)
      },
      existsSync: (file: string) => existing.has(file),
      copyFileSync: (src: string, dst: string) => {
        copyCalls.push({ src, dst })
        existing.add(dst)
      }
    } as unknown as NonNullable<PackagedBootstrapDeps['fs']>
  }
}

const EXEC_PATH = 'C:\\Program Files\\Eureka\\Eureka Agent.exe'
const CACHE_CONFIG_PATH = P.join(P.dirname(EXEC_PATH), 'eureka-cache-dir.txt')

describe('packagedBootstrap.applyPackagedBootstrap', () => {
  it('dev（isPackaged=false）不改变 env、不 setPath、不 mkdir', () => {
    const env: Record<string, string | undefined> = { PATH: 'C:\\Windows' }
    const { app, state } = makeFakeApp({ isPackaged: false })
    const { fs, mkdirCalls } = makeFakeFs()
    const info = applyPackagedBootstrap({
      app,
      env,
      resourcesPath: 'C:\\Program Files\\Eureka\\resources',
      execPath: EXEC_PATH,
      path: P,
      fs,
      os: { homedir: () => 'C:\\Users\\u' }
    })
    expect(info.packaged).toBe(false)
    expect(env).toEqual({ PATH: 'C:\\Windows' })
    expect(state.setPathCalls.length).toBe(0)
    expect(mkdirCalls.length).toBe(0)
  })

  it('packaged：设置 IS_PACKAGED / runtime 根 / 缓存目录 / 默认工程根 / dataBase env 全量并 mkdir', () => {
    const env: Record<string, string | undefined> = {
      PATH: 'C:\\Windows\\System32',
      EUREKA_CACHE_DIR: 'D:\\cache\\eureka'
    }
    const { app, state } = makeFakeApp()
    const { fs, mkdirCalls } = makeFakeFs({ [CACHE_CONFIG_PATH]: 'E:\\file-cache' })
    const info = applyPackagedBootstrap({
      app,
      env,
      resourcesPath: 'C:\\Program Files\\Eureka\\resources',
      execPath: EXEC_PATH,
      path: P,
      fs,
      os: { homedir: () => 'C:\\Users\\u' }
    })

    expect(info.packaged).toBe(true)
    expect(env.EUREKA_IS_PACKAGED).toBe('1')
    expect(env.EUREKA_RUNTIME_ROOT).toBe('C:\\Program Files\\Eureka\\resources\\runtime')
    // env EUREKA_CACHE_DIR 优先于安装根配置文件
    expect(info.cacheDir).toBe(P.resolve('D:\\cache\\eureka'))
    expect(state.userData).toBe(P.resolve('D:\\cache\\eureka'))
    expect(state.setPathCalls).toEqual([{ name: 'userData', target: P.resolve('D:\\cache\\eureka') }])
    expect(env.EUREKA_USER_DATA_DIR).toBe(P.resolve('D:\\cache\\eureka'))
    // 默认工程根 = Documents/EurekaProjects（不是应用根 / D 盘）
    expect(env.EUREKA_PROJECT_ROOT).toBe('C:\\Users\\u\\Documents\\EurekaProjects')
    expect(info.projectRoot).toBe('C:\\Users\\u\\Documents\\EurekaProjects')

    const userDataDir = P.resolve('D:\\cache\\eureka')
    const dataBase = P.join(userDataDir, 'eureka')
    const anchorsStateDir = P.join('C:\\Users\\u\\Documents\\EurekaProjects', '.eureka', '.anchors', 'state')
    expect(env.EUREKA_BRIDGE_SIDECAR_PATH).toBe(P.join(dataBase, 'bridge', 'bridge_instance.json'))
    expect(env.EUREKA_TRUTH_DB).toBe(P.join(dataBase, 'kernel', 'truth_eureka.db'))
    expect(env.EUREKA_TERMINAL_TXN_DB).toBe(P.join(dataBase, 'kernel', 'terminal_txn.db'))
    expect(env.EUREKA_LEDGER_PATH).toBe(P.join(dataBase, 'ledger', 'events.jsonl'))
    expect(env.EUREKA_MODE_TOKEN_PATH).toBe(P.join(dataBase, 'mode', 'bridge_mode_token'))
    expect(env.EUREKA_F34_ACTION_PATH).toBe(P.join(dataBase, 'f34', 'f34e_main_action.json'))
    expect(env.EUREKA_F34_MAIN_ACTION_SIDECAR_PATH).toBe(env.EUREKA_F34_ACTION_PATH)
    expect(env.EUREKA_AGENTS_DB).toBe(P.join(userDataDir, 'Data', 'agents.db'))
    expect(env.EUREKA_F34_AGENTS_DB).toBe(env.EUREKA_AGENTS_DB)
    expect(env.EUREKA_ANCHOR_INDEX_DIR).toBe(P.join(dataBase, 'anchor-index'))
    expect(env.EUREKA_MCP_ARTIFACTS_DIR).toBe(P.join(dataBase, 'mcp_artifacts'))
    expect(env.EUREKA_BRIDGE_ANCHORS_DIR).toBe(anchorsStateDir)
    expect(env.EUREKA_ANCHORS_STATE_DIR).toBe(anchorsStateDir)
    expect(env.EUREKA_B7_DIR).toBe(P.join(dataBase, 'b7'))
    expect(env.EUREKA_B7_LOG_DIR).toBe(P.join(dataBase, 'b7', 'logs'))
    expect(env.EUREKA_B7_LEDGER).toBe(P.join(dataBase, 'ledger', 'events.jsonl'))
    expect(env.EUREKA_B7_ANCHORS).toBe(anchorsStateDir)
    expect(env.EUREKA_HSG_DATA_DIR).toBe(P.join(dataBase, 'hsg'))

    // 全局 PATH 不被修改
    expect(env.PATH).toBe('C:\\Windows\\System32')
    expect(info.envApplied).toContain('EUREKA_IS_PACKAGED')
    expect(info.envApplied).toContain('EUREKA_RUNTIME_ROOT')
    expect(info.envApplied).toContain('EUREKA_USER_DATA_DIR')
    expect(info.envApplied).toContain('EUREKA_PROJECT_ROOT')

    // mkdir：cache / projectRoot / dataBase / 关键子目录（全部 recursive）
    const dirs = mkdirCalls.map((c) => c.dir)
    expect(dirs).toContain(P.resolve('D:\\cache\\eureka'))
    expect(dirs).toContain('C:\\Users\\u\\Documents\\EurekaProjects')
    expect(dirs).toContain(dataBase)
    expect(dirs).toContain(P.join(dataBase, 'bridge', 'logs'))
    expect(dirs).toContain(P.join(dataBase, 'kernel', 'birth'))
    expect(dirs).toContain(P.join(dataBase, 'cui'))
    expect(dirs).toContain(P.join(dataBase, 'events'))
    expect(dirs).toContain(P.join(dataBase, 'anchor-index'))
    expect(dirs).toContain(P.join(dataBase, 'mcp_artifacts'))
    expect(dirs).toContain(P.join(dataBase, 'b7'))
    expect(dirs).toContain(P.join(dataBase, 'b7', 'logs'))
    expect(dirs).toContain(P.join('C:\\Users\\u\\Documents\\EurekaProjects', '.eureka', '.anchors', 'state'))
    expect(dirs).toContain(P.join(P.resolve('D:\\cache\\eureka'), 'Data'))
    expect(dirs).not.toContain(P.join(dataBase, 'ledger', 'events.jsonl'))
    expect(mkdirCalls.every((c) => c.recursive)).toBe(true)
  })

  it('packaged：无 env 时读取安装根配置文件；无配置文件时保持默认 userData 与 setPath 不调用', () => {
    const env1: Record<string, string | undefined> = {}
    const app1 = makeFakeApp()
    const fs1 = makeFakeFs({ [CACHE_CONFIG_PATH]: '  E:\\file-cache \n' })
    const info1 = applyPackagedBootstrap({
      app: app1.app,
      env: env1,
      resourcesPath: 'C:\\res',
      execPath: EXEC_PATH,
      path: P,
      fs: fs1.fs,
      os: { homedir: () => 'C:\\Users\\u' }
    })
    expect(info1.cacheDir).toBe(P.resolve('E:\\file-cache'))
    expect(app1.state.userData).toBe(P.resolve('E:\\file-cache'))
    expect(env1.EUREKA_USER_DATA_DIR).toBe(P.resolve('E:\\file-cache'))

    const env2: Record<string, string | undefined> = {}
    const app2 = makeFakeApp({ userData: 'C:\\Users\\u\\AppData\\Roaming\\Eureka' })
    const fs2 = makeFakeFs()
    const info2 = applyPackagedBootstrap({
      app: app2.app,
      env: env2,
      resourcesPath: 'C:\\res',
      execPath: EXEC_PATH,
      path: P,
      fs: fs2.fs,
      os: { homedir: () => 'C:\\Users\\u' }
    })
    expect(info2.cacheDir).toBeUndefined()
    expect(app2.state.setPathCalls.length).toBe(0)
    expect(env2.EUREKA_USER_DATA_DIR).toBe('C:\\Users\\u\\AppData\\Roaming\\Eureka')
    expect(env2.EUREKA_BRIDGE_SIDECAR_PATH).toBe(
      P.join('C:\\Users\\u\\AppData\\Roaming\\Eureka', 'eureka', 'bridge', 'bridge_instance.json')
    )
  })

  it('packaged：保留显式 env 覆盖（不为空不覆盖）与已有 EUREKA_PROJECT_ROOT', () => {
    const env: Record<string, string | undefined> = {
      EUREKA_LEDGER_PATH: 'X:\\custom\\events.jsonl',
      EUREKA_PROJECT_ROOT: 'X:\\my-project',
      EUREKA_RUNTIME_ROOT: 'X:\\custom-runtime',
      EUREKA_CACHE_DIR: 'X:\\cache',
      EUREKA_BRIDGE_ANCHORS_DIR: 'X:\\custom-anchors',
      EUREKA_ANCHORS_STATE_DIR: 'X:\\custom-anchor-state',
      EUREKA_B7_ANCHORS: 'X:\\custom-b7-anchors',
      EUREKA_AGENTS_DB: 'X:\\custom-agents.db',
      EUREKA_F34_AGENTS_DB: 'X:\\custom-f34-agents.db',
      EUREKA_F34_MAIN_ACTION_SIDECAR_PATH: 'X:\\custom-f34-action.json',
      EUREKA_B7_DIR: 'X:\\custom-b7'
    }
    const { app, state } = makeFakeApp()
    const { fs, mkdirCalls } = makeFakeFs()
    applyPackagedBootstrap({
      app,
      env,
      resourcesPath: 'C:\\res',
      execPath: EXEC_PATH,
      path: P,
      fs,
      os: { homedir: () => 'C:\\Users\\u' }
    })
    expect(env.EUREKA_LEDGER_PATH).toBe('X:\\custom\\events.jsonl')
    expect(env.EUREKA_PROJECT_ROOT).toBe('X:\\my-project')
    expect(env.EUREKA_RUNTIME_ROOT).toBe('X:\\custom-runtime')
    expect(env.EUREKA_BRIDGE_ANCHORS_DIR).toBe('X:\\custom-anchors')
    expect(env.EUREKA_ANCHORS_STATE_DIR).toBe('X:\\custom-anchor-state')
    expect(env.EUREKA_B7_ANCHORS).toBe('X:\\custom-b7-anchors')
    expect(env.EUREKA_AGENTS_DB).toBe('X:\\custom-agents.db')
    expect(env.EUREKA_F34_AGENTS_DB).toBe('X:\\custom-f34-agents.db')
    expect(env.EUREKA_F34_MAIN_ACTION_SIDECAR_PATH).toBe('X:\\custom-f34-action.json')
    expect(env.EUREKA_B7_DIR).toBe('X:\\custom-b7')
    expect(state.userData).toBe(P.resolve('X:\\cache'))
    expect(mkdirCalls.map((c) => c.dir)).toContain('X:\\my-project')
    // 未设置的键仍被注入
    expect(env.EUREKA_BRIDGE_SIDECAR_PATH).toBe(
      P.join(P.resolve('X:\\cache'), 'eureka', 'bridge', 'bridge_instance.json')
    )
    const dataBase = P.join(P.resolve('X:\\cache'), 'eureka')
    expect(env.EUREKA_F34_ACTION_PATH).toBe(P.join(dataBase, 'f34', 'f34e_main_action.json'))
    expect(env.EUREKA_B7_LEDGER).toBe(P.join(dataBase, 'ledger', 'events.jsonl'))
  })

  it('显式 EUREKA_ANCHORS_STATE_DIR → envMap 与 mkdir 使用 child anchors，不在工程根创建 .eureka/.anchors/state', () => {
    const childAnchors = 'D:\\cache\\eureka\\instances\\self-iteration-20000\\eureka\\anchors'
    const projectRoot = 'X:\\my-project'
    const env: Record<string, string | undefined> = {
      EUREKA_CACHE_DIR: 'D:\\cache\\eureka',
      EUREKA_PROJECT_ROOT: projectRoot,
      EUREKA_ANCHORS_STATE_DIR: childAnchors,
      EUREKA_BRIDGE_ANCHORS_DIR: childAnchors,
      EUREKA_B7_ANCHORS: childAnchors
    }
    const { app } = makeFakeApp()
    const { fs, mkdirCalls } = makeFakeFs()
    applyPackagedBootstrap({
      app,
      env,
      resourcesPath: 'C:\\res',
      execPath: EXEC_PATH,
      path: P,
      fs,
      os: { homedir: () => 'C:\\Users\\u' }
    })
    expect(env.EUREKA_ANCHORS_STATE_DIR).toBe(childAnchors)
    expect(env.EUREKA_BRIDGE_ANCHORS_DIR).toBe(childAnchors)
    expect(env.EUREKA_B7_ANCHORS).toBe(childAnchors)
    const dirs = mkdirCalls.map((c) => c.dir)
    expect(dirs).toContain(childAnchors)
    expect(dirs).not.toContain(P.join(projectRoot, '.eureka', '.anchors', 'state'))
  })

  it('仅显式 EUREKA_BRIDGE_ANCHORS_DIR → 作为 anchorsStateDir fallback；不在工程根创建 .eureka/.anchors/state', () => {
    const childAnchors = 'D:\\cache\\eureka\\instances\\self-iteration-20000\\eureka\\anchors'
    const projectRoot = 'X:\\my-project'
    const env: Record<string, string | undefined> = {
      EUREKA_CACHE_DIR: 'D:\\cache\\eureka',
      EUREKA_PROJECT_ROOT: projectRoot,
      EUREKA_BRIDGE_ANCHORS_DIR: childAnchors
    }
    const { app } = makeFakeApp()
    const { fs, mkdirCalls } = makeFakeFs()
    applyPackagedBootstrap({
      app,
      env,
      resourcesPath: 'C:\\res',
      execPath: EXEC_PATH,
      path: P,
      fs,
      os: { homedir: () => 'C:\\Users\\u' }
    })
    expect(env.EUREKA_BRIDGE_ANCHORS_DIR).toBe(childAnchors)
    expect(env.EUREKA_ANCHORS_STATE_DIR).toBe(childAnchors)
    expect(env.EUREKA_B7_ANCHORS).toBe(childAnchors)
    const dirs = mkdirCalls.map((c) => c.dir)
    expect(dirs).toContain(childAnchors)
    expect(dirs).not.toContain(P.join(projectRoot, '.eureka', '.anchors', 'state'))
  })

  it('packaged：缓存目录配置文件按 UTF-16LE BOM / GBK 字节解码（中文路径）', () => {
    const utf16Path = 'D:\\缓存\\eureka'
    const utf16Content = Buffer.concat([Buffer.from([0xff, 0xfe]), Buffer.from(utf16Path, 'utf16le')])
    const env1: Record<string, string | undefined> = {}
    const app1 = makeFakeApp()
    const fs1 = makeFakeFs({ [CACHE_CONFIG_PATH]: utf16Content })
    const info1 = applyPackagedBootstrap({
      app: app1.app,
      env: env1,
      resourcesPath: 'C:\\res',
      execPath: EXEC_PATH,
      path: P,
      fs: fs1.fs,
      os: { homedir: () => 'C:\\Users\\u' }
    })
    expect(info1.cacheDir).toBe(P.resolve(utf16Path))
    expect(env1.EUREKA_USER_DATA_DIR).toBe(P.resolve(utf16Path))

    let gbkOk = true
    try {
      new TextDecoder('gbk').decode(new Uint8Array([0xbb, 0xba]))
    } catch {
      gbkOk = false
    }
    if (gbkOk) {
      const gbkContent = Buffer.from([
        0x44, 0x3a, 0x5c, 0xbb, 0xba, 0xb4, 0xe6, 0x5c, 0x65, 0x75, 0x72, 0x65, 0x6b, 0x61
      ])
      const env2: Record<string, string | undefined> = {}
      const app2 = makeFakeApp()
      const fs2 = makeFakeFs({ [CACHE_CONFIG_PATH]: gbkContent })
      const info2 = applyPackagedBootstrap({
        app: app2.app,
        env: env2,
        resourcesPath: 'C:\\res',
        execPath: EXEC_PATH,
        path: P,
        fs: fs2.fs,
        os: { homedir: () => 'C:\\Users\\u' }
      })
      expect(info2.cacheDir).toBe(P.resolve('D:\\缓存\\eureka'))
      expect(env2.EUREKA_USER_DATA_DIR).toBe(P.resolve('D:\\缓存\\eureka'))
    }
  })

  it('packaged：注入 prokaryon 核启动编排 env（BACKEND/LAZY/BASE_URL），显式 env 优先', () => {
    const { app } = makeFakeApp()
    const { fs } = makeFakeFs()

    const env1: Record<string, string | undefined> = { PATH: 'C:\\Windows' }
    applyPackagedBootstrap({
      app,
      env: env1,
      resourcesPath: 'C:\\res',
      execPath: EXEC_PATH,
      path: P,
      fs,
      os: { homedir: () => 'C:\\Users\\u' }
    })
    expect(env1.EUREKA_KERNEL_BACKEND).toBe('prokaryon')
    expect(env1.EUREKA_LAZY_RUNTIME).toBe('1')
    expect(env1.EUREKA_KERNEL_BASE_URL).toBe('http://127.0.0.1:23336')

    const env2: Record<string, string | undefined> = { EUREKA_KERNEL_PORT: '24000' }
    applyPackagedBootstrap({
      app,
      env: env2,
      resourcesPath: 'C:\\res',
      execPath: EXEC_PATH,
      path: P,
      fs,
      os: { homedir: () => 'C:\\Users\\u' }
    })
    expect(env2.EUREKA_KERNEL_BASE_URL).toBe('http://127.0.0.1:24000')

    const env3: Record<string, string | undefined> = {
      EUREKA_KERNEL_BACKEND: 'opencode',
      EUREKA_LAZY_RUNTIME: '0',
      EUREKA_KERNEL_BASE_URL: 'http://127.0.0.1:9999'
    }
    applyPackagedBootstrap({
      app,
      env: env3,
      resourcesPath: 'C:\\res',
      execPath: EXEC_PATH,
      path: P,
      fs,
      os: { homedir: () => 'C:\\Users\\u' }
    })
    expect(env3.EUREKA_KERNEL_BACKEND).toBe('opencode')
    expect(env3.EUREKA_LAZY_RUNTIME).toBe('0')
    expect(env3.EUREKA_KERNEL_BASE_URL).toBe('http://127.0.0.1:9999')
  })

  it('缓存配置文件 __DEFAULT__ / 空白 → 走 Electron 默认 userData（不 setPath）', () => {
    for (const content of ['__DEFAULT__', '  __default__ \r\n', '   ']) {
      const env: Record<string, string | undefined> = {}
      const { app, state } = makeFakeApp({ userData: 'C:\\UD\\Eureka' })
      const { fs } = makeFakeFs({ [CACHE_CONFIG_PATH]: content })
      const info = applyPackagedBootstrap({
        app,
        env,
        resourcesPath: 'C:\\res',
        execPath: EXEC_PATH,
        path: P,
        fs,
        os: { homedir: () => 'C:\\Users\\u' }
      })
      expect(info.cacheDir, content).toBeUndefined()
      expect(state.setPathCalls.length, content).toBe(0)
      expect(env.EUREKA_USER_DATA_DIR, content).toBe('C:\\UD\\Eureka')
    }
  })

  it('非法缓存配置（相对路径/根目录/UNC 共享根）→ 忽略并回退默认 userData', () => {
    for (const content of ['relative\\cache', 'C:\\', '\\\\server\\share', '\\\\server\\share\\']) {
      const env: Record<string, string | undefined> = {}
      const { app, state } = makeFakeApp({ userData: 'C:\\UD\\Eureka' })
      const { fs, mkdirCalls } = makeFakeFs({ [CACHE_CONFIG_PATH]: content })
      const info = applyPackagedBootstrap({
        app,
        env,
        resourcesPath: 'C:\\res',
        execPath: EXEC_PATH,
        path: P,
        fs,
        os: { homedir: () => 'C:\\Users\\u' }
      })
      expect(info.cacheDir, content).toBeUndefined()
      expect(state.setPathCalls.length, content).toBe(0)
      expect(env.EUREKA_USER_DATA_DIR, content).toBe('C:\\UD\\Eureka')
      expect(mkdirCalls.map((c) => c.dir), content).not.toContain('relative\\cache')
    }
  })

  it('合法自定义缓存目录 → mkdir 成功才 setPath(userData) 并生效', () => {
    const cacheDir = 'D:\\cache\\eureka'
    const env: Record<string, string | undefined> = { EUREKA_CACHE_DIR: `${cacheDir}\\` }
    const { app, state } = makeFakeApp({ userData: 'C:\\UD\\Eureka' })
    const { fs, mkdirCalls } = makeFakeFs()
    const info = applyPackagedBootstrap({
      app,
      env,
      resourcesPath: 'C:\\res',
      execPath: EXEC_PATH,
      path: P,
      fs,
      os: { homedir: () => 'C:\\Users\\u' }
    })
    expect(mkdirCalls.map((c) => c.dir)).toContain(cacheDir)
    expect(info.cacheDir).toBe(cacheDir)
    expect(state.setPathCalls).toEqual([{ name: 'userData', target: cacheDir }])
    expect(state.userData).toBe(cacheDir)
    expect(env.EUREKA_USER_DATA_DIR).toBe(cacheDir)
    expect(env.EUREKA_BRIDGE_SIDECAR_PATH).toBe(P.join(cacheDir, 'eureka', 'bridge', 'bridge_instance.json'))
  })

  it('缓存目录 mkdir 失败（不可写/不可创建）→ 回退默认 userData + diagnostics，不 setPath', () => {
    const cacheDir = 'D:\\cache\\eureka'
    const env: Record<string, string | undefined> = { EUREKA_CACHE_DIR: cacheDir }
    const { app, state } = makeFakeApp({ userData: 'C:\\UD\\Eureka' })
    const { fs } = makeFakeFs({}, { mkdirFail: [cacheDir] })
    const info = applyPackagedBootstrap({
      app,
      env,
      resourcesPath: 'C:\\res',
      execPath: EXEC_PATH,
      path: P,
      fs,
      os: { homedir: () => 'C:\\Users\\u' }
    })
    expect(info.cacheDir).toBeUndefined()
    expect(state.setPathCalls.length).toBe(0)
    expect(state.userData).toBe('C:\\UD\\Eureka')
    expect(env.EUREKA_USER_DATA_DIR).toBe('C:\\UD\\Eureka')
    expect(env.EUREKA_AGENTS_DB).toBe(P.join('C:\\UD\\Eureka', 'Data', 'agents.db'))
    expect(info.errors.some((e) => e.includes(`mkdir ${cacheDir}`))).toBe(true)
    expect(info.errors.some((e) => e.includes('falling back to default userData'))).toBe(true)
  })

  it('setPath(userData) 失败 → 回退默认 userData + diagnostics，不沿用坏路径', () => {
    const cacheDir = 'D:\\cache\\eureka'
    const env: Record<string, string | undefined> = { EUREKA_CACHE_DIR: cacheDir }
    const { app, state } = makeFakeApp({ userData: 'C:\\UD\\Eureka', setPathThrowFor: [cacheDir] })
    const { fs } = makeFakeFs()
    const info = applyPackagedBootstrap({
      app,
      env,
      resourcesPath: 'C:\\res',
      execPath: EXEC_PATH,
      path: P,
      fs,
      os: { homedir: () => 'C:\\Users\\u' }
    })
    expect(info.cacheDir).toBeUndefined()
    expect(state.setPathCalls).toEqual([{ name: 'userData', target: cacheDir }])
    expect(state.userData).toBe('C:\\UD\\Eureka')
    expect(env.EUREKA_USER_DATA_DIR).toBe('C:\\UD\\Eureka')
    expect(env.EUREKA_BRIDGE_SIDECAR_PATH).toBe(
      P.join('C:\\UD\\Eureka', 'eureka', 'bridge', 'bridge_instance.json')
    )
    expect(info.errors.some((e) => e.includes('setPath(userData):'))).toBe(true)
    expect(info.errors.some((e) => e.includes('falling back to default userData'))).toBe(true)
  })

  it('provider 契约种子：source 存在 → 复制 + 设 env；dest 已存在 → 不覆盖；source 缺失 → 不设 contract', () => {
    const resources = 'C:\\res'
    const runtimeRoot = P.join(resources, 'runtime')
    const userData = P.resolve('C:\\UD')
    const dataBase = P.join(userData, 'eureka')
    const source = P.join(
      runtimeRoot,
      'modules',
      '模块i_EurekaProkaryon',
      'contracts',
      'provider_contract.json'
    )
    const dest = P.join(dataBase, 'provider', 'provider_contract.json')
    const keysPath = P.join(dataBase, 'provider', 'provider_keys.json')

    // 1) source 存在、dest 不存在 → 复制 + env
    {
      const env: Record<string, string | undefined> = { EUREKA_CACHE_DIR: userData }
      const { app } = makeFakeApp()
      const { fs, copyCalls, mkdirCalls } = makeFakeFs({}, { existing: [source] })
      applyPackagedBootstrap({
        app,
        env,
        resourcesPath: resources,
        execPath: EXEC_PATH,
        path: P,
        fs,
        os: { homedir: () => 'C:\\Users\\u' }
      })
      expect(copyCalls).toEqual([{ src: source, dst: dest }])
      expect(env.EUREKA_PROVIDER_CONTRACT).toBe(dest)
      expect(env.EUREKA_PROVIDER_KEYS_PATH).toBe(keysPath)
      expect(mkdirCalls.map((c) => c.dir)).toContain(P.join(dataBase, 'provider'))
    }

    // 2) dest 已存在 → 不覆盖（不 copy），仍设 env
    {
      const env: Record<string, string | undefined> = { EUREKA_CACHE_DIR: userData }
      const { app } = makeFakeApp()
      const { fs, copyCalls } = makeFakeFs({}, { existing: [source, dest] })
      applyPackagedBootstrap({
        app,
        env,
        resourcesPath: resources,
        execPath: EXEC_PATH,
        path: P,
        fs,
        os: { homedir: () => 'C:\\Users\\u' }
      })
      expect(copyCalls.length).toBe(0)
      expect(env.EUREKA_PROVIDER_CONTRACT).toBe(dest)
    }

    // 3) source 缺失 → 不 set EUREKA_PROVIDER_CONTRACT，不崩；keys 路径仍注入
    {
      const env: Record<string, string | undefined> = { EUREKA_CACHE_DIR: userData }
      const { app } = makeFakeApp()
      const { fs, copyCalls } = makeFakeFs({}, { existing: [] })
      const info = applyPackagedBootstrap({
        app,
        env,
        resourcesPath: resources,
        execPath: EXEC_PATH,
        path: P,
        fs,
        os: { homedir: () => 'C:\\Users\\u' }
      })
      expect(copyCalls.length).toBe(0)
      expect(env.EUREKA_PROVIDER_CONTRACT).toBeUndefined()
      expect(env.EUREKA_PROVIDER_KEYS_PATH).toBe(keysPath)
      expect(info.errors.some((e) => e.includes('provider contract seed missing:'))).toBe(true)
      expect(info.errors.some((e) => e.includes(source))).toBe(true)
    }
  })

  it('env map：只含路径键；新增 audit / runtime_ports；不含显式值/开关键', () => {
    const dataBase = P.join('C:\\UD', 'eureka')
    const map = buildPackagedRuntimeEnvMap(dataBase, P)
    expect(map.EUREKA_DEGRADED_TOOL_AUDIT_PATH).toBe(P.join(dataBase, 'audit', 'degraded_tools.jsonl'))
    expect(map.EUREKA_RUNTIME_PORTS_FILE).toBe(P.join(dataBase, 'runtime_ports.json'))
    for (const key of [
      'EUREKA_KERNEL_BACKEND',
      'EUREKA_KERNEL_BASE_URL',
      'EUREKA_LAZY_RUNTIME',
      'EUREKA_PROVIDER_CONTRACT',
      'EUREKA_PROVIDER_KEYS_PATH'
    ]) {
      expect(key in map, key).toBe(false)
    }
  })

  it('degraded audit / runtime_ports / local-model logs：packaged 落 EUREKA_USER_DATA_DIR', () => {
    const userData = 'C:\\UD'
    const audit = resolveDegradedToolAuditPath({
      env: () => ({ EUREKA_IS_PACKAGED: '1', EUREKA_USER_DATA_DIR: userData })
    })
    expect(audit).toBe(P.join(userData, 'eureka', 'audit', 'degraded_tools.jsonl'))
    const auditOverride = resolveDegradedToolAuditPath({
      env: () => ({
        EUREKA_IS_PACKAGED: '1',
        EUREKA_USER_DATA_DIR: userData,
        EUREKA_DEGRADED_TOOL_AUDIT_PATH: 'X:\\audit.jsonl'
      })
    })
    expect(auditOverride).toBe('X:\\audit.jsonl')

    const logs = resolveEurekaLocalModelPaths({
      isPackaged: true,
      resourcesPath: 'C:\\res',
      repoRoot: 'C:\\repo',
      env: { EUREKA_USER_DATA_DIR: userData },
      platform: 'win32'
    })
    expect(logs.logsDir).toBe(P.join(userData, 'eureka', 'model', 'logs'))
  })

  it('EurekaAgentService 治理 ledger 静态断言：packaged 分支使用 EUREKA_LEDGER_PATH / userData', async () => {
    const actualFs = await vi.importActual<typeof import('node:fs')>('node:fs')
    const source = actualFs.readFileSync(
      new URL('../../agents/services/EurekaAgentService.ts', import.meta.url),
      'utf8'
    ) as string
    expect(source).toContain('EUREKA_LEDGER_PATH')
    expect(source).toContain('EUREKA_IS_PACKAGED')
    expect(source).toContain("'eureka', 'ledger', 'events.jsonl'")
  })
})

const RUNTIME_PORTS_ENV_KEYS = [
  'EUREKA_IS_PACKAGED',
  'EUREKA_PACKAGED',
  'EUREKA_USER_DATA_DIR',
  'EUREKA_RUNTIME_PORTS_FILE',
  'EUREKA_SPECTRUM_OFFSET',
  'EUREKA_INSTANCE_TAG'
] as const
const ORIGINAL_RUNTIME_PORTS_ENV: Record<string, string | undefined> = {}
for (const key of RUNTIME_PORTS_ENV_KEYS) ORIGINAL_RUNTIME_PORTS_ENV[key] = process.env[key]

afterEach(() => {
  for (const key of RUNTIME_PORTS_ENV_KEYS) {
    if (ORIGINAL_RUNTIME_PORTS_ENV[key] === undefined) delete process.env[key]
    else process.env[key] = ORIGINAL_RUNTIME_PORTS_ENV[key]
  }
})

describe('portSpectrum.resolveRuntimePortsPath · packaged 缺省落用户数据根', () => {
  it('env 优先；packaged 缺省 <EUREKA_USER_DATA_DIR>/eureka/runtime_ports.json', () => {
    delete process.env.EUREKA_PACKAGED
    delete process.env.EUREKA_RUNTIME_PORTS_FILE
    delete process.env.EUREKA_SPECTRUM_OFFSET
    delete process.env.EUREKA_INSTANCE_TAG
    process.env.EUREKA_IS_PACKAGED = '1'
    process.env.EUREKA_USER_DATA_DIR = 'C:\\UD'
    expect(resolveRuntimePortsPath()).toBe(P.join('C:\\UD', 'eureka', 'runtime_ports.json'))

    process.env.EUREKA_RUNTIME_PORTS_FILE = 'X:\\rp.json'
    expect(resolveRuntimePortsPath()).toBe('X:\\rp.json')
  })
})

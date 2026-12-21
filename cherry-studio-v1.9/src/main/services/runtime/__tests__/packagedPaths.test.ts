import { win32 } from 'node:path'

import { describe, expect, it } from 'vitest'

import {
  buildPackagedRuntimeEnvMap,
  collectRuntimeDataDirs,
  decodeCacheDirConfigContent,
  DEFAULT_PACKAGED_PROJECT_DIR,
  normalizeCacheDirPath,
  readCacheDirFromConfigFile,
  resolveBootstrapProjectRoot,
  resolveCacheDir,
  resolveDefaultPackagedProjectRoot,
  resolvePackagedRuntimeRoot
} from '../packagedPaths'

const P = win32

function gbkDecodingSupported(): boolean {
  try {
    new TextDecoder('gbk').decode(new Uint8Array([0xbb, 0xba]))
    return true
  } catch {
    return false
  }
}

describe('packagedPaths · 纯函数', () => {
  it('resolvePackagedRuntimeRoot = <resourcesPath>/runtime（不使用 eureka-runtime）', () => {
    expect(resolvePackagedRuntimeRoot('C:\\Program Files\\Eureka\\resources', P)).toBe(
      'C:\\Program Files\\Eureka\\resources\\runtime'
    )
  })

  it('resolveCacheDir：env EUREKA_CACHE_DIR 优先于安装根配置文件', () => {
    const execPath = 'C:\\Install\\Eureka.exe'
    const configPath = P.join(P.dirname(execPath), 'eureka-cache-dir.txt')
    const resolved = resolveCacheDir({
      env: { EUREKA_CACHE_DIR: '  D:\\cache\\eureka  ' },
      execPath,
      pathImpl: P,
      readFileSync: (file) => {
        expect(file).toBe(configPath)
        return 'E:\\from-file'
      }
    })
    expect(resolved).toBe(P.resolve('D:\\cache\\eureka'))
  })

  it('resolveCacheDir：env 缺失时读 <dirname(execPath)>/eureka-cache-dir.txt（UTF-8 trim）', () => {
    const execPath = 'C:\\Install\\Eureka.exe'
    const resolved = resolveCacheDir({
      env: {},
      execPath,
      pathImpl: P,
      readFileSync: (file) => (file.endsWith('eureka-cache-dir.txt') ? '  E:\\from-file \r\n' : '')
    })
    expect(resolved).toBe(P.resolve('E:\\from-file'))
  })

  it('resolveCacheDir：env 与配置文件都缺失 → undefined（保持 Electron 默认 userData）', () => {
    expect(
      resolveCacheDir({
        env: {},
        execPath: 'C:\\Install\\Eureka.exe',
        pathImpl: P,
        readFileSync: () => {
          throw new Error('ENOENT')
        }
      })
    ).toBeUndefined()
    expect(
      resolveCacheDir({ env: {}, execPath: 'C:\\Install\\Eureka.exe', pathImpl: P, readFileSync: () => '   \n' })
    ).toBeUndefined()
  })

  it('normalizeCacheDirPath：仅接受绝对非根路径（盘符/UNC），规范化去尾斜杠', () => {
    expect(normalizeCacheDirPath('D:\\cache\\eureka\\', P)).toBe('D:\\cache\\eureka')
    expect(normalizeCacheDirPath('  D:\\cache\\eureka  ', P)).toBe('D:\\cache\\eureka')
    expect(normalizeCacheDirPath('\\\\server\\share\\cache\\', P)).toBe('\\\\server\\share\\cache')
    for (const bad of [
      '',
      '   ',
      '__DEFAULT__',
      ' __default__ ',
      'relative\\path',
      'C:',
      'C:\\',
      'C:\\/',
      '\\\\server\\share',
      '\\\\server\\share\\',
      '\\\\server',
      '\\foo',
      '/foo'
    ]) {
      expect(normalizeCacheDirPath(bad, P), bad).toBeUndefined()
    }
  })

  it('resolveCacheDir：配置文件相对/根/__DEFAULT__/UNC 共享根 → 忽略（回退默认）', () => {
    for (const content of ['relative\\eureka', 'C:\\', '__DEFAULT__', '\\\\server\\share', '\\\\server\\share\\']) {
      expect(
        resolveCacheDir({
          env: {},
          execPath: 'C:\\Install\\Eureka.exe',
          pathImpl: P,
          readFileSync: () => content
        }),
        content
      ).toBeUndefined()
    }
  })

  it('resolveCacheDir：EUREKA_CACHE_DIR 非法值被忽略（继续读配置/回退默认）', () => {
    const execPath = 'C:\\Install\\Eureka.exe'
    expect(
      resolveCacheDir({
        env: { EUREKA_CACHE_DIR: 'relative\\cache' },
        execPath,
        pathImpl: P,
        readFileSync: () => {
          throw new Error('ENOENT')
        }
      })
    ).toBeUndefined()
    expect(
      resolveCacheDir({
        env: { EUREKA_CACHE_DIR: 'C:\\' },
        execPath,
        pathImpl: P,
        readFileSync: () => {
          throw new Error('ENOENT')
        }
      })
    ).toBeUndefined()
    expect(
      resolveCacheDir({
        env: { EUREKA_CACHE_DIR: '__DEFAULT__' },
        execPath,
        pathImpl: P,
        readFileSync: () => 'E:\\from-file'
      })
    ).toBe(P.resolve('E:\\from-file'))
    expect(
      resolveCacheDir({
        env: { EUREKA_CACHE_DIR: 'D:\\' },
        execPath,
        pathImpl: P,
        readFileSync: () => 'E:\\from-file'
      })
    ).toBe(P.resolve('E:\\from-file'))
  })

  it('readCacheDirFromConfigFile：空 execPath → undefined', () => {
    expect(readCacheDirFromConfigFile({ execPath: '', pathImpl: P, readFileSync: () => 'x' })).toBeUndefined()
  })

  it('readCacheDirFromConfigFile：UTF-8 BOM / UTF-16LE BOM / 纯 UTF-8 解码', () => {
    const execPath = 'C:\\Install\\Eureka.exe'
    const utf8Path = 'D:\\缓存\\eureka'
    const utf8Bytes = Buffer.from(utf8Path, 'utf8')
    const utf8Bom = Buffer.concat([Buffer.from([0xef, 0xbb, 0xbf]), utf8Bytes])
    const utf16le = Buffer.concat([Buffer.from([0xff, 0xfe]), Buffer.from(utf8Path, 'utf16le')])
    const plainUtf8 = Buffer.from(utf8Bytes)
    for (const content of [utf8Bom, utf16le, plainUtf8]) {
      expect(
        readCacheDirFromConfigFile({
          execPath,
          pathImpl: P,
          readFileSync: () => content
        })
      ).toBe(P.resolve(utf8Path))
    }
    expect(decodeCacheDirConfigContent(new Uint8Array([0xef, 0xbb, 0xbf, 0x41]))).toBe('A')
    expect(decodeCacheDirConfigContent(new Uint8Array([0xff, 0xfe, 0x41, 0x00]))).toBe('A')
  })

  it('readCacheDirFromConfigFile：ANSI/GBK 字节路径可按 gbk 解码（环境不支持则跳过）', () => {
    if (!gbkDecodingSupported()) return
    const execPath = 'C:\\Install\\Eureka.exe'
    const gbkBytes = Buffer.from([
      0x44, 0x3a, 0x5c, 0xbb, 0xba, 0xb4, 0xe6, 0x5c, 0x65, 0x75, 0x72, 0x65, 0x6b, 0x61
    ])
    expect(
      readCacheDirFromConfigFile({
        execPath,
        pathImpl: P,
        readFileSync: () => gbkBytes
      })
    ).toBe(P.resolve('D:\\缓存\\eureka'))
  })

  it('resolveDefaultPackagedProjectRoot = <documents>/EurekaProjects；缺 documents 回退 homedir', () => {
    expect(
      resolveDefaultPackagedProjectRoot({
        documentsPath: 'C:\\Users\\u\\Documents',
        homedir: 'C:\\Users\\u',
        pathImpl: P
      })
    ).toBe(P.join('C:\\Users\\u\\Documents', DEFAULT_PACKAGED_PROJECT_DIR))
    expect(
      resolveDefaultPackagedProjectRoot({ documentsPath: '  ', homedir: 'C:\\Users\\u', pathImpl: P })
    ).toBe(P.join('C:\\Users\\u', 'Documents', DEFAULT_PACKAGED_PROJECT_DIR))
  })

  it('resolveBootstrapProjectRoot：env 优先；packaged 未设 → Documents/EurekaProjects；dev 未设 → undefined', () => {
    expect(
      resolveBootstrapProjectRoot({
        env: { EUREKA_PROJECT_ROOT: '  D:\\my-project  ' },
        isPackaged: true,
        documentsPath: 'C:\\Users\\u\\Documents',
        homedir: 'C:\\Users\\u',
        pathImpl: P
      })
    ).toBe('D:\\my-project')
    expect(
      resolveBootstrapProjectRoot({
        env: {},
        isPackaged: true,
        documentsPath: 'C:\\Users\\u\\Documents',
        homedir: 'C:\\Users\\u',
        pathImpl: P
      })
    ).toBe(P.join('C:\\Users\\u\\Documents', DEFAULT_PACKAGED_PROJECT_DIR))
    expect(
      resolveBootstrapProjectRoot({
        env: {},
        isPackaged: false,
        documentsPath: 'C:\\Users\\u\\Documents',
        homedir: 'C:\\Users\\u',
        pathImpl: P
      })
    ).toBeUndefined()
  })

  it('buildPackagedRuntimeEnvMap：全部契约键存在且位于 <dataBase> / 工程仓 / userData 派生位置', () => {
    const userDataDir = 'C:\\Users\\u\\AppData\\Roaming\\Eureka'
    const dataBase = P.join(userDataDir, 'eureka')
    const projectRoot = 'C:\\Users\\u\\Documents\\EurekaProjects'
    const anchorsStateDir = P.join(projectRoot, '.eureka', '.anchors', 'state')
    const map = buildPackagedRuntimeEnvMap(dataBase, P, { projectRoot, userDataDir })
    const contractKeys = [
      'EUREKA_BRIDGE_SIDECAR_PATH',
      'EUREKA_BRIDGE_LOG_DIR',
      'EUREKA_BRIDGE_STDERR_PATH',
      'EUREKA_KERNEL_LEASE_PATH',
      'EUREKA_TRUTH_DB',
      'EUREKA_TERMINAL_TXN_DB',
      'EUREKA_KERNEL_LOCK_PATH',
      'EUREKA_LEDGER_PATH',
      'EUREKA_SUBMISSION_LEDGER_PATH',
      'EUREKA_CAPABILITY_LEDGER_PATH',
      'EUREKA_PROMPT_SEGMENT_PATH',
      'EUREKA_MADOKA_STATE_PATH',
      'EUREKA_MODE_TOKEN_PATH',
      'EUREKA_MODE_AUDIT_PATH',
      'EUREKA_MODE_STATE_PATH',
      'EUREKA_CUI_DATA_DIR',
      'EUREKA_LOCAL_MODEL_LOG_DIR',
      'EUREKA_RUNTIME_EVENT_DIR',
      'EUREKA_INDEX_DIR',
      'EUREKA_ANCHOR_INDEX_DIR',
      'EUREKA_MCP_ARTIFACTS_DIR',
      'EUREKA_F34_ACTION_PATH',
      'EUREKA_F34_MAIN_ACTION_SIDECAR_PATH',
      'EUREKA_AGENTS_DB',
      'EUREKA_F34_AGENTS_DB',
      'EUREKA_B7_DIR',
      'EUREKA_B7_LOG_DIR',
      'EUREKA_B7_LEDGER',
      'EUREKA_HSG_DATA_DIR'
    ]
    for (const key of contractKeys) {
      expect(map[key], key).toBeDefined()
    }
    expect(map.EUREKA_BRIDGE_SIDECAR_PATH).toBe(P.join(dataBase, 'bridge', 'bridge_instance.json'))
    expect(map.EUREKA_BRIDGE_LOG_DIR).toBe(P.join(dataBase, 'bridge', 'logs'))
    expect(map.EUREKA_BRIDGE_STDERR_PATH).toBe(P.join(dataBase, 'bridge', 'logs', 'bridge_stderr.log'))
    expect(map.EUREKA_BRIDGE_ANCHORS_DIR).toBe(anchorsStateDir)
    expect(map.EUREKA_ANCHORS_STATE_DIR).toBe(anchorsStateDir)
    expect(map.EUREKA_B7_ANCHORS).toBe(anchorsStateDir)
    expect(map.EUREKA_KERNEL_LEASE_PATH).toBe(P.join(dataBase, 'kernel', 'kernel_instance.json'))
    expect(map.EUREKA_TRUTH_DB).toBe(P.join(dataBase, 'kernel', 'truth_eureka.db'))
    expect(map.EUREKA_TERMINAL_TXN_DB).toBe(P.join(dataBase, 'kernel', 'terminal_txn.db'))
    expect(map.EUREKA_KERNEL_LOCK_PATH).toBe(P.join(dataBase, 'kernel', 'kernel.lock'))
    expect(map.EUREKA_LEDGER_PATH).toBe(P.join(dataBase, 'ledger', 'events.jsonl'))
    expect(map.EUREKA_B7_LEDGER).toBe(P.join(dataBase, 'ledger', 'events.jsonl'))
    expect(map.EUREKA_SUBMISSION_LEDGER_PATH).toBe(P.join(dataBase, 'ledger', 'submission_events.jsonl'))
    expect(map.EUREKA_CAPABILITY_LEDGER_PATH).toBe(P.join(dataBase, 'ledger', 'capability_ledger.jsonl'))
    expect(map.EUREKA_PROMPT_SEGMENT_PATH).toBe(P.join(dataBase, 'prompt_segments', 'active.md'))
    expect(map.EUREKA_MADOKA_STATE_PATH).toBe(P.join(dataBase, 'madoka', 'madoka_state.json'))
    expect(map.EUREKA_MODE_TOKEN_PATH).toBe(P.join(dataBase, 'mode', 'bridge_mode_token'))
    expect(map.EUREKA_MODE_AUDIT_PATH).toBe(P.join(dataBase, 'mode', 'mode_switch.jsonl'))
    expect(map.EUREKA_MODE_STATE_PATH).toBe(P.join(dataBase, 'mode', 'bridge_mode.json'))
    expect(map.EUREKA_CUI_DATA_DIR).toBe(P.join(dataBase, 'cui'))
    expect(map.EUREKA_LOCAL_MODEL_LOG_DIR).toBe(P.join(dataBase, 'model', 'logs'))
    expect(map.EUREKA_RUNTIME_EVENT_DIR).toBe(P.join(dataBase, 'events'))
    expect(map.EUREKA_INDEX_DIR).toBe(P.join(dataBase, 'search-index'))
    expect(map.EUREKA_ANCHOR_INDEX_DIR).toBe(P.join(dataBase, 'anchor-index'))
    expect(map.EUREKA_MCP_ARTIFACTS_DIR).toBe(P.join(dataBase, 'mcp_artifacts'))
    expect(map.EUREKA_F34_ACTION_PATH).toBe(P.join(dataBase, 'f34', 'f34e_main_action.json'))
    expect(map.EUREKA_F34_MAIN_ACTION_SIDECAR_PATH).toBe(map.EUREKA_F34_ACTION_PATH)
    expect(map.EUREKA_AGENTS_DB).toBe(P.join(userDataDir, 'Data', 'agents.db'))
    expect(map.EUREKA_F34_AGENTS_DB).toBe(map.EUREKA_AGENTS_DB)
    expect(map.EUREKA_HSG_DATA_DIR).toBe(P.join(dataBase, 'hsg'))
    expect(map.EUREKA_B7_DIR).toBe(P.join(dataBase, 'b7'))
    expect(map.EUREKA_B7_LOG_DIR).toBe(P.join(dataBase, 'b7', 'logs'))
    const allowedPrefixes = [dataBase, projectRoot, userDataDir]
    for (const [key, value] of Object.entries(map)) {
      const ok = allowedPrefixes.some((prefix) => value.startsWith(prefix))
      expect(ok, `${key}=${value}`).toBe(true)
    }
    expect(map.EUREKA_KERNEL_STANDALONE_GUARD_PATH).toBe(
      P.join(dataBase, 'kernel', 'kernel_standalone_guard.json')
    )
    expect(map.EUREKA_AEP_SETTINGS_PATH).toBe(P.join(dataBase, 'aep', 'settings.json'))
    expect(map.EUREKA_HSG_GUARD_PATH).toBe(P.join(dataBase, 'hsg', 'hsg_standalone_guard.json'))
    expect(map.EUREKA_CUI_GUARD_PATH).toBe(P.join(dataBase, 'cui', 'cui_standalone_guard.json'))
    expect('PATH' in map).toBe(false)
  })

  it('buildPackagedRuntimeEnvMap：未传 options 时锚点回退 dataBase 下、agents DB 由 dataBase 上级派生', () => {
    const userDataDir = 'C:\\Users\\u\\AppData\\Roaming\\Eureka'
    const dataBase = P.join(userDataDir, 'eureka')
    const map = buildPackagedRuntimeEnvMap(dataBase, P)
    expect(map.EUREKA_BRIDGE_ANCHORS_DIR).toBe(P.join(dataBase, 'anchors', 'state'))
    expect(map.EUREKA_ANCHORS_STATE_DIR).toBe(map.EUREKA_BRIDGE_ANCHORS_DIR)
    expect(map.EUREKA_AGENTS_DB).toBe(P.join(userDataDir, 'Data', 'agents.db'))
    expect(map.EUREKA_F34_AGENTS_DB).toBe(map.EUREKA_AGENTS_DB)
  })

  it('buildPackagedRuntimeEnvMap / collectRuntimeDataDirs：显式 anchorsStateDir 优先（不落 projectRoot/.eureka）', () => {
    const userDataDir = 'C:\\Users\\u\\AppData\\Roaming\\Eureka'
    const dataBase = P.join(userDataDir, 'eureka')
    const projectRoot = 'C:\\Users\\u\\Documents\\EurekaProjects'
    const explicitAnchors = P.join(dataBase, 'anchors')
    const map = buildPackagedRuntimeEnvMap(dataBase, P, {
      projectRoot,
      userDataDir,
      anchorsStateDir: explicitAnchors
    })
    expect(map.EUREKA_BRIDGE_ANCHORS_DIR).toBe(explicitAnchors)
    expect(map.EUREKA_ANCHORS_STATE_DIR).toBe(explicitAnchors)
    expect(map.EUREKA_B7_ANCHORS).toBe(explicitAnchors)
    const dirs = collectRuntimeDataDirs(dataBase, P, {
      projectRoot,
      userDataDir,
      anchorsStateDir: explicitAnchors
    })
    expect(dirs).toContain(explicitAnchors)
    expect(dirs).not.toContain(P.join(projectRoot, '.eureka', '.anchors', 'state'))
  })

  it('buildPackagedRuntimeEnvMap / collectRuntimeDataDirs：anchorsStateDir 空白 → 回退 projectRoot 默认', () => {
    const userDataDir = 'C:\\Users\\u\\AppData\\Roaming\\Eureka'
    const dataBase = P.join(userDataDir, 'eureka')
    const projectRoot = 'C:\\Users\\u\\Documents\\EurekaProjects'
    const map = buildPackagedRuntimeEnvMap(dataBase, P, {
      projectRoot,
      userDataDir,
      anchorsStateDir: '   '
    })
    expect(map.EUREKA_ANCHORS_STATE_DIR).toBe(P.join(projectRoot, '.eureka', '.anchors', 'state'))
    const dirs = collectRuntimeDataDirs(dataBase, P, {
      projectRoot,
      userDataDir,
      anchorsStateDir: '   '
    })
    expect(dirs).toContain(P.join(projectRoot, '.eureka', '.anchors', 'state'))
  })

  it('collectRuntimeDataDirs：含 dataBase、目录型 env 值与文件型 env 值的 dirname（不含文件名误建）', () => {
    const userDataDir = 'C:\\Users\\u\\AppData\\Roaming\\Eureka'
    const dataBase = P.join(userDataDir, 'eureka')
    const projectRoot = 'C:\\Users\\u\\Documents\\EurekaProjects'
    const dirs = collectRuntimeDataDirs(dataBase, P, { projectRoot, userDataDir })
    expect(dirs).toContain(P.normalize(dataBase))
    expect(dirs).toContain(P.join(dataBase, 'bridge', 'logs'))
    expect(dirs).toContain(P.join(dataBase, 'cui'))
    expect(dirs).toContain(P.join(dataBase, 'events'))
    expect(dirs).toContain(P.join(dataBase, 'search-index'))
    expect(dirs).toContain(P.join(dataBase, 'anchor-index'))
    expect(dirs).toContain(P.join(dataBase, 'mcp_artifacts'))
    expect(dirs).toContain(P.join(dataBase, 'b7'))
    expect(dirs).toContain(P.join(dataBase, 'b7', 'logs'))
    expect(dirs).toContain(P.join(dataBase, 'kernel', 'birth'))
    expect(dirs).toContain(P.join(dataBase, 'kernel'))
    expect(dirs).toContain(P.join(dataBase, 'ledger'))
    expect(dirs).toContain(P.join(projectRoot, '.eureka', '.anchors', 'state'))
    expect(dirs).toContain(P.join(userDataDir, 'Data'))
    expect(dirs).not.toContain(P.join(dataBase, 'ledger', 'events.jsonl'))
    expect(dirs).not.toContain(P.join(dataBase, 'f34', 'f34e_main_action.json'))
    expect(new Set(dirs).size).toBe(dirs.length)
  })
})

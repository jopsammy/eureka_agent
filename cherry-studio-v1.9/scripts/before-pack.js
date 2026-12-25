const { Arch } = require('electron-builder')
const { execFileSync, execSync } = require('child_process')
const crypto = require('crypto')
const fs = require('fs')
const path = require('path')
const { parse, stringify } = require('yaml')
const platformAdapters = require('./platforms')
const platformShared = require('./platforms/shared')

const workspaceConfigPath = path.join(__dirname, '..', 'pnpm-workspace.yaml')

// if you want to add new prebuild binaries packages with different architectures, you can add them here
// please add to allX64 and allArm64 from pnpm-lock.yaml
const packages = [
  '@anthropic-ai/claude-agent-sdk-darwin-arm64',
  '@anthropic-ai/claude-agent-sdk-darwin-x64',
  '@anthropic-ai/claude-agent-sdk-linux-arm64',
  '@anthropic-ai/claude-agent-sdk-linux-arm64-musl',
  '@anthropic-ai/claude-agent-sdk-linux-x64',
  '@anthropic-ai/claude-agent-sdk-linux-x64-musl',
  '@anthropic-ai/claude-agent-sdk-win32-arm64',
  '@anthropic-ai/claude-agent-sdk-win32-x64',
  '@img/sharp-darwin-arm64',
  '@img/sharp-darwin-x64',
  '@img/sharp-libvips-darwin-arm64',
  '@img/sharp-libvips-darwin-x64',
  '@img/sharp-libvips-linux-arm64',
  '@img/sharp-libvips-linuxmusl-arm64',
  '@img/sharp-libvips-linux-x64',
  '@img/sharp-libvips-linuxmusl-x64',
  '@img/sharp-linux-arm64',
  '@img/sharp-linux-x64',
  '@img/sharp-linuxmusl-arm64',
  '@img/sharp-linuxmusl-x64',
  '@img/sharp-win32-arm64',
  '@img/sharp-win32-x64',
  '@libsql/darwin-arm64',
  '@libsql/darwin-x64',
  '@libsql/linux-arm64-gnu',
  '@libsql/linux-x64-gnu',
  '@libsql/linux-arm64-musl',
  '@libsql/linux-x64-musl',
  '@libsql/win32-x64-msvc',
  '@napi-rs/system-ocr-darwin-arm64',
  '@napi-rs/system-ocr-darwin-x64',
  '@napi-rs/system-ocr-win32-arm64-msvc',
  '@napi-rs/system-ocr-win32-x64-msvc',
  '@napi-rs/canvas-linux-x64-gnu',
  '@napi-rs/canvas-linux-x64-musl',
  '@napi-rs/canvas-linux-arm64-gnu',
  '@napi-rs/canvas-linux-arm64-musl',
  '@napi-rs/canvas-darwin-x64',
  '@napi-rs/canvas-darwin-arm64',
  '@napi-rs/canvas-win32-x64-msvc',
  '@napi-rs/canvas-win32-arm64-msvc',
  '@strongtz/win32-arm64-msvc'
]

const platformToArch = {
  mac: 'darwin',
  windows: 'win32',
  linux: 'linux',
  linuxmusl: 'linuxmusl'
}

const ripgrepTargets = ['arm64-darwin', 'arm64-linux', 'arm64-win32', 'x64-darwin', 'x64-linux', 'x64-win32']
const rtkTargets = ['darwin-arm64', 'darwin-x64', 'linux-x64', 'linux-arm64', 'win32-x64']

function getTargetPackageFilters({ platform, arch }, packageNames = packages) {
  const keepPackages = packageNames.filter(
    (packageName) => packageName.includes(arch) && packageName.includes(platform)
  )
  const excludePackageFilters = packageNames
    .filter((packageName) => !keepPackages.includes(packageName))
    .map((packageName) => '!node_modules/' + packageName + '/**')

  const excludeRipgrepFilters = ripgrepTargets
    .filter((target) => target !== `${arch}-${platform}`)
    .map((target) => '!node_modules/@cherrystudio/ripgrep/vendor/ripgrep/' + target + '/**')

  const currentPlatformKey = `${platform}-${arch}`
  const excludeRtkFilters = rtkTargets
    .filter((target) => target !== currentPlatformKey)
    .map((target) => '!resources/binaries/' + target + '/**')

  return [...excludePackageFilters, ...excludeRipgrepFilters, ...excludeRtkFilters]
}

exports.getTargetPackageFilters = getTargetPackageFilters

const NODE_PTY_PACKAGE = '@homebridge/node-pty-prebuilt-multiarch'

function resolveNodePtyPackageDir() {
  return path.join(__dirname, '..', 'node_modules', ...NODE_PTY_PACKAGE.split('/'))
}

function listPtyUnixPrebuilds(pkgDir, osName, arch) {
  const dir = path.join(pkgDir, 'prebuilds', `${osName}-${arch}`)
  try {
    return fs.readdirSync(dir).filter((name) => /^node\.abi\d+.*\.node$/.test(name))
  } catch {
    return []
  }
}

/**
 * fail-loud 守卫：打包前确认目标平台 node-pty 原生件就位。
 * 缺失时直接 throw，禁止静默产出「人类终端与 TUI 都不可用」的安装包。
 * - Windows：build/Release 下 pty.node / conpty.node / conpty_console_list.node
 *   + conpty/{conpty.dll,OpenConsole.exe}
 * - Unix：prebuilds/<linux|darwin>-<arch>/node.abi*.node 至少存在其一
 *   （另接受回退位 build/Release/pty.node，见 lib/prebuild-loader.js）
 */
function assertNodePtyNative(platformName, arch, pkgDir = resolveNodePtyPackageDir()) {
  if (platformName === 'windows') {
    const releaseDir = path.join(pkgDir, 'build', 'Release')
    const required = [
      path.join(releaseDir, 'pty.node'),
      path.join(releaseDir, 'conpty.node'),
      path.join(releaseDir, 'conpty_console_list.node'),
      path.join(releaseDir, 'conpty', 'conpty.dll'),
      path.join(releaseDir, 'conpty', 'OpenConsole.exe')
    ]
    const missing = required.filter((file) => !fs.existsSync(file))
    if (missing.length > 0) {
      console.error(
        `缺少 win32-x64 node-pty 原生件（${NODE_PTY_PACKAGE}）：\n` +
          missing.map((file) => `  - ${file}`).join('\n') +
          '\n修复：在目标 OS 联网执行 `pnpm install` 或 `npx prebuild-install` 使 node-pty build/Release 就位；' +
          'build/Release/conpty/{conpty.dll,OpenConsole.exe} 需来自含该产物的完整 node-pty 构建；' +
          '跨平台须在目标 OS/架构构建——禁止静默产出人类终端与 TUI 都不可用的安装包。'
      )
      throw new Error(`node-pty 原生件缺失（windows/${arch}）：${missing.length} 件缺失`)
    }
    console.log(
      'node-pty win32 native present: pty.node / conpty.node / conpty_console_list.node + conpty/{conpty.dll,OpenConsole.exe}'
    )
    return
  }

  const osName = platformName === 'mac' ? 'darwin' : 'linux'
  const found = listPtyUnixPrebuilds(pkgDir, osName, arch)
  const releasePty = path.join(pkgDir, 'build', 'Release', 'pty.node')
  if (found.length === 0 && !fs.existsSync(releasePty)) {
    console.error(
      `缺少 ${osName}-${arch} node-pty 原生件（${NODE_PTY_PACKAGE}）：\n` +
        `  - prebuilds/${osName}-${arch}/node.abi*.node（至少其一）\n` +
        `  - ${releasePty}（回退位）\n` +
        '修复：在目标 OS 联网执行 `pnpm install` 或 `npx prebuild-install` 生成对应平台 ABI prebuild；' +
        '跨平台须在目标 OS/架构构建——禁止静默产出人类终端与 TUI 都不可用的安装包。'
    )
    throw new Error(`node-pty 原生件缺失（${osName}/${arch}）：无 node.abi*.node 且无 build/Release/pty.node`)
  }
  console.log(
    found.length > 0
      ? `node-pty ${osName}-${arch} prebuild present: ${found.join(', ')}`
      : `node-pty ${osName}-${arch} native present via fallback: ${releasePty}`
  )
}

exports.assertNodePtyNative = assertNodePtyNative

// ─────────────────────────────────────────────────────────────────────────────
// F43/F44-P 打包运行时暂存（P0 脚手架，2026-12-03）
// 设计/缺口/[V] 分叉：test_reports/f44/f43_packaging/P0_AUDIT.md
// 变更档：.trae/documents/20261203_模块0_f43F44打包运行时.md
// 目标：把 Python / modules / public / Node / templates 暂存到 resources/runtime/**，
//       由 electron-builder.yml extraResources 落 process.resourcesPath/runtime/**。
// 原则：Windows-x64 先行；缺任一关键件 → throw（fail-loud，不产半包）。
//       EUREKA_SKIP_RUNTIME_STAGE=1 仅用于调试打包流程（跳过 ≠ 通过）。
// ─────────────────────────────────────────────────────────────────────────────

const RUNTIME_ROOT = path.join(__dirname, '..', 'resources', 'runtime')
const REPO_ROOT = path.join(__dirname, '..', '..')
const RUNTIME_MODULES = [
  '模块0_核适配层',
  '模块1_治理事件日志',
  '模块2_状态投影引擎',
  '模块3_控制面闸门',
  '模块5_独立评测调度',
  '模块5p_Subagent治理域',
  '模块6_人机信号网关',
  '模块7_档位配置器',
  '模块13_Homura-s-gun锚点契约',
  '模块14_崔判官系统',
  '模块17_anyaforger-system',
  '模块i_EurekaProkaryon'
]
const RUNTIME_TEMPLATE_DIRS = ['rules', 'skills', 'agents']
// 打包 skill 仅开发侧，不随包（源模板在 .eureka/skills，.opencode/skills 不在模板来源）
const RUNTIME_EXCLUDED_SKILL_DIRS = new Set(['X6-eureka-packaging-intent'])

// 随包 Python 三方依赖（F702 embeddable payload 缺 yaml/pydantic；vendor 为 staging 源）
const VENDOR_PYTHON_DEPS_DIR = path.join(__dirname, '..', 'resources', 'vendor', 'python-deps', 'site-packages')
const VENDOR_PYTHON_DEPS_REQUIRED = [
  'yaml/__init__.py',
  'yaml/_yaml.cp313-win_amd64.pyd',
  '_yaml/__init__.py',
  'pydantic/__init__.py',
  'pydantic_core/__init__.py',
  'pydantic_core/_pydantic_core.cp313-win_amd64.pyd',
  'typing_inspection/__init__.py',
  'annotated_types/__init__.py',
  'typing_extensions.py'
]

function runtimeEnsureDir(dir) {
  fs.mkdirSync(dir, { recursive: true })
}

function runtimeRmrf(p) {
  if (fs.existsSync(p)) fs.rmSync(p, { recursive: true, force: true })
}

function runtimeCopyTree(src, dest, filter) {
  if (!fs.existsSync(src)) throw new Error(`runtime stage：源不存在 ${src}`)
  runtimeEnsureDir(dest)
  fs.cpSync(src, dest, { recursive: true, force: true, dereference: false, filter })
}

// ── 运行时模块过滤（2026-12-15 收紧）────────────────────────────────────────────
// 排除任意层级 node_modules（含 junction/symlink）与测试/证据/构筑中间产物/运行态 data；
// 保留运行必需代码与静态资产。仅两处静态文件位于被排除目录名内，显式白名单保留。
const RUNTIME_STATIC_DATA_WHITELIST = new Set([
  'modules/模块3_控制面闸门/data/capability_semantics.projection.json',
  'modules/模块14_崔判官系统/cui/f1/snapshots/cold_start_v2.json'
])

const RUNTIME_EXCLUDED_DIR_SEGMENTS = new Set([
  'node_modules',
  'tests',
  'test',
  '__tests__',
  'evidence',
  'bench',
  'oracles',
  'snapshots',
  '__pycache__',
  '.pytest_cache',
  '_freeze',
  'target',
  'sandbox'
])

const RUNTIME_EXCLUDED_FILE_PATTERNS = [
  /\.(pyc|pyo|orig|log|tmp)$/i,
  /\.db(-wal|-shm)?$/i,
  /-(wal|shm)$/i,
  /\.bak([.-].*)?$/i,
  /^test_.*\.py$/i,
  /_test\.py$/i,
  /^conftest\.py$/i,
  /^m17_test_helpers\.py$/i,
  /\.(test|spec)\.[^.]+$/i
]

// ── P-31 B：只读模块镜像树（runtime-form mirror，不改变任何运行时加载路径）──────────────
// 目标：resources/runtime/modules/ 下覆盖仓库全部模块目录（20 个：模块0..模块17 含独立模块5p，+ 模块i），
//       运行形态存在（编译 dist / 运行 py / 品牌与音景资产 / TUI exe 镜像），不含源码/测试/证据/运行态数据。
// 说明：镜像只是只读一致性/巡检面，不是运行时加载源（Python 仍从 runtime/modules 运行，
//       前端/宿主仍走现有 app.asar/extraResources；electron-builder.yml 不改）。
const MIRROR_DIST_MODULES = ['模块8_IDE协同面', '模块9_IDE监视宿主', '模块10_黑盒真相感知', '模块12_集群树可视化']
const MIRROR_MODULE_NAMES = [
  '模块0_核适配层',
  '模块1_治理事件日志',
  '模块2_状态投影引擎',
  '模块3_控制面闸门',
  '模块4_契约与校验器',
  '模块5_独立评测调度',
  '模块5p_Subagent治理域',
  '模块6_人机信号网关',
  '模块7_档位配置器',
  '模块8_IDE协同面',
  '模块9_IDE监视宿主',
  '模块10_黑盒真相感知',
  '模块11_品牌资产',
  '模块12_集群树可视化',
  '模块13_Homura-s-gun锚点契约',
  '模块14_崔判官系统',
  '模块15_音景资产',
  '模块16_TUI终端面',
  '模块17_anyaforger-system',
  '模块i_EurekaProkaryon'
]
const MIRROR_MIN_FILES = {
  '模块0_核适配层': ['u0_http_bridge.py'],
  '模块1_治理事件日志': ['u1_governance_ledger.py'],
  '模块2_状态投影引擎': ['u2_state_projection.py'],
  '模块3_控制面闸门': ['capability_semantics.py'],
  '模块4_契约与校验器': ['u4_contract_validator.py'],
  '模块5_独立评测调度': ['u5_review_scheduler.py'],
  '模块5p_Subagent治理域': [],
  '模块6_人机信号网关': ['u6_human_signal_gateway.py'],
  '模块7_档位配置器': ['u7_mode_configurator.py'],
  '模块8_IDE协同面': ['dist/index.js'],
  '模块9_IDE监视宿主': ['dist/index.js'],
  '模块10_黑盒真相感知': ['dist/index.js'],
  '模块11_品牌资产': ['icon.ico', 'brand_assets/logo-mark-ember.svg', 'icons/icon_256.png', 'fonts/Inter-Bold.ttf'],
  '模块12_集群树可视化': ['dist/index.js'],
  '模块13_Homura-s-gun锚点契约': ['ui/dist/index.js'],
  '模块14_崔判官系统': ['cui/native/_cui_native.cp313-win_amd64.pyd'],
  '模块15_音景资产': ['assets/audio/f35_action_success.wav', 'manifest.json'],
  '模块16_TUI终端面': ['target/release/eureka-tui.exe'],
  '模块17_anyaforger-system': ['anyaforger_public.py', 'state_envelope.py'],
  '模块i_EurekaProkaryon': ['session/server.py']
}
// 模块镜像树「最小文件」清单的平台化：模块14 native 扩展与模块16 TUI 二进制的文件名随平台变化，
// 由 profile.runtime 的 python.nativeSuffix / tui.bin 推导（其余条目跨平台通用）。
// Windows 推导结果与上面的 MIRROR_MIN_FILES 逐条一致（selftest 钉死）；返回新对象，不改常量本身。
// nativeSuffix === '' ⇒ 该平台不要求模块14 native 扩展（纯 Python fallback），删去该条目。
function mirrorMinFilesFor(profile) {
  const rt = (profile && profile.runtime) || {}
  const out = { ...MIRROR_MIN_FILES }
  const nativeSuffix = rt.python && typeof rt.python.nativeSuffix === 'string' ? rt.python.nativeSuffix : ''
  if (nativeSuffix) out['模块14_崔判官系统'] = [`cui/native/_cui_native${nativeSuffix}`]
  else delete out['模块14_崔判官系统']
  const tuiBin = (rt.tui && typeof rt.tui.bin === 'string' && rt.tui.bin) || 'eureka-tui.exe'
  out['模块16_TUI终端面'] = [`target/release/${tuiBin}`]
  return out
}
const MIRROR_EXCLUDED_DIR_SEGMENTS = new Set([
  'node_modules',
  'tests',
  'test',
  '__tests__',
  'evidence',
  'bench',
  'oracles',
  'snapshots',
  '__pycache__',
  '.pytest_cache',
  '_freeze',
  'target',
  'data',
  'sandbox',
  'src'
])

function hasWhitelistedDescendant(rel) {
  const prefix = rel.endsWith('/') ? rel : rel + '/'
  for (const item of RUNTIME_STATIC_DATA_WHITELIST) {
    if (item.startsWith(prefix)) return true
  }
  return false
}

function runtimeModuleFilter(src) {
  let stat
  try {
    stat = fs.lstatSync(src)
  } catch {
    return false
  }
  // 显式跳过 symlink / junction（不跟随）：模块13 ui/node_modules 为指向模块12 的 junction
  if (stat.isSymbolicLink()) return false

  const rel = path.relative(REPO_ROOT, src).replace(/\\/g, '/')
  if (!rel || rel.startsWith('..')) return false
  if (RUNTIME_STATIC_DATA_WHITELIST.has(rel)) return true
  // P-31 B：模块13 的 React TS 源码（ui/react/**）不随运行镜像；运行面保留 ui/dist 与 ui/src/*.js、ui/*.py
  if (/^modules\/模块13_Homura-s-gun锚点契约\/ui\/react(\/|$)/.test(rel)) return false

  const parts = rel.split('/')
  const base = parts[parts.length - 1]
  let excluded = false

  // 任意层级 node_modules 及测试/证据/构筑中间产物目录段
  if (parts.length > 2) {
    for (const seg of parts.slice(2, stat.isDirectory() ? undefined : -1)) {
      if (RUNTIME_EXCLUDED_DIR_SEGMENTS.has(seg) || RUNTIME_EXCLUDED_SKILL_DIRS.has(seg)) {
        excluded = true
        break
      }
    }
  }
  // 所有模块顶层 data/ 为运行态（dev 首启重建）；白名单静态投影除外
  if (!excluded && parts.length >= 3 && parts[0] === 'modules' && parts[2] === 'data') {
    excluded = true
  }
  if (!excluded) {
    for (const pattern of RUNTIME_EXCLUDED_FILE_PATTERNS) {
      if (pattern.test(base)) {
        excluded = true
        break
      }
    }
  }

  // 允许遍历白名单文件的祖先目录，随后仅放行白名单文件本身
  if (excluded) return stat.isDirectory() && hasWhitelistedDescendant(rel)
  return true
}

function runtimeSizeStats(rootDir) {
  let files = 0
  let bytes = 0
  const stack = [rootDir]
  while (stack.length > 0) {
    const current = stack.pop()
    let entries
    try {
      entries = fs.readdirSync(current, { withFileTypes: true })
    } catch {
      continue
    }
    for (const entry of entries) {
      const full = path.join(current, entry.name)
      let lstat
      try {
        lstat = fs.lstatSync(full)
      } catch {
        continue
      }
      if (lstat.isSymbolicLink()) continue
      if (lstat.isDirectory()) stack.push(full)
      else if (lstat.isFile()) {
        files += 1
        bytes += lstat.size
      }
    }
  }
  return { files, bytes }
}

function inspectStagedRuntimeModules(modRoot) {
  const forbiddenHits = []
  const stats = []
  for (const mod of RUNTIME_MODULES) {
    const modDir = path.join(modRoot, mod)
    if (!fs.existsSync(modDir)) {
      forbiddenHits.push(`missing-module:${mod}`)
      continue
    }
    stats.push({ name: mod, ...runtimeSizeStats(modDir) })
    const stack = [modDir]
    while (stack.length > 0) {
      const current = stack.pop()
      for (const entry of fs.readdirSync(current, { withFileTypes: true })) {
        const full = path.join(current, entry.name)
        const lstat = fs.lstatSync(full)
        const rel = path.relative(modRoot, full).replace(/\\/g, '/')
        const sourceRel = `modules/${rel}`
        if (lstat.isSymbolicLink()) {
          forbiddenHits.push(`symlink:${rel}`)
          continue
        }
        if (lstat.isDirectory()) {
          if (entry.name === 'node_modules') forbiddenHits.push(`node_modules:${rel}`)
          if (entry.name === '__pycache__') forbiddenHits.push(`pycache:${rel}`)
          stack.push(full)
          continue
        }
        if (
          RUNTIME_EXCLUDED_FILE_PATTERNS.some((pattern) => pattern.test(entry.name)) &&
          !RUNTIME_STATIC_DATA_WHITELIST.has(sourceRel)
        ) {
          forbiddenHits.push(`excluded-file:${rel}`)
        }
        // 顶层 data/ 只允许白名单文件
        const relParts = rel.split('/')
        if (relParts.length >= 3 && relParts[1] === 'data' && !RUNTIME_STATIC_DATA_WHITELIST.has(sourceRel)) {
          forbiddenHits.push(`module-data:${rel}`)
        }
      }
    }
  }
  return { stats, forbiddenHits }
}

function stagePythonRuntime() {
  const pyDir = path.join(RUNTIME_ROOT, 'python')
  if (!fs.existsSync(path.join(pyDir, 'python.exe'))) {
    const payload =
      process.env.EUREKA_PYTHON_PAYLOAD ||
      path.join(REPO_ROOT, 'assets', 'build-assets', 'python-embed')
    if (!fs.existsSync(path.join(payload, 'python.exe'))) {
      throw new Error(
        `runtime stage：缺少 Python 运行时（${path.join(pyDir, 'python.exe')}）。` +
          `请提供 F702 1-01c embeddable payload（EUREKA_PYTHON_PAYLOAD 或默认 ${payload}）。`
      )
    }
    runtimeRmrf(pyDir)
    runtimeCopyTree(payload, pyDir, (src) => !src.includes('__pycache__'))
  }
  normalizePythonPth(path.join(pyDir, 'python313._pth'))
  stageVendorPythonDeps(pyDir)
}

// ── 根级运行依赖 staging（2026-12-19）──────────────────────────────────────────
// kernel_guardian / u0_bridge_standalone 顶层 `import bridge_guardian`；打包态
// kernel_guardian._ROOT = <runtime>（dirname(dirname(module_dir))），故必须暂存到
// resources/runtime/bridge_guardian.py。仅暂存实际运行依赖；start_dev.py /
// kill_eureka_dev.py / run_pnpm* 等 dev-only 根脚本不随包。
const RUNTIME_ROOT_DEP_FILES = ['bridge_guardian.py']

function stageRuntimeRootDeps() {
  runtimeEnsureDir(RUNTIME_ROOT)
  for (const name of RUNTIME_ROOT_DEP_FILES) {
    const src = path.join(REPO_ROOT, name)
    if (!fs.existsSync(src) || !fs.statSync(src).isFile()) {
      throw new Error(
        `runtime stage：缺少根级运行依赖 ${name}（${src}）。` +
          'kernel_guardian / u0_bridge_standalone 打包态以 <runtime> 为根 import bridge_guardian；fail-loud，不产半包。'
      )
    }
    const stat = fs.statSync(src)
    if (stat.size < 1024) {
      throw new Error(
        `runtime stage：根级运行依赖 ${name} 为空或过小（${stat.size} bytes，${src}），fail-loud，不产半包。`
      )
    }
    const dest = path.join(RUNTIME_ROOT, name)
    fs.copyFileSync(src, dest)
    console.log(`runtime stage：根级运行依赖 ${name} 已暂存（${stat.size} bytes -> ${dest}）`)
  }
}

/** 把随包 Python 三方依赖（yaml/pydantic 等）从 resources/vendor/python-deps 叠入 runtime/python/Lib/site-packages。 */
function stageVendorPythonDeps(pyDir) {
  if (!fs.existsSync(VENDOR_PYTHON_DEPS_DIR)) {
    throw new Error(
      `runtime stage：缺少随包 Python 三方依赖目录（${VENDOR_PYTHON_DEPS_DIR}）。` +
        '主程序将无法 import yaml/pydantic；请提供 resources/vendor/python-deps/site-packages 后重新打包。'
    )
  }
  const missing = VENDOR_PYTHON_DEPS_REQUIRED.filter(
    (rel) => !fs.existsSync(path.join(VENDOR_PYTHON_DEPS_DIR, rel.split('/').join(path.sep)))
  )
  if (missing.length > 0) {
    throw new Error(
      'runtime stage：随包 Python 三方依赖不完整（fail-loud）：\n' +
        missing.map((rel) => `  - ${rel}`).join('\n') +
        '\n主程序将无法 import yaml/pydantic；请补齐 resources/vendor/python-deps/site-packages。'
    )
  }
  const destSite = path.join(pyDir, 'Lib', 'site-packages')
  runtimeEnsureDir(destSite)
  let copied = 0
  let skippedExisting = 0
  const stack = [VENDOR_PYTHON_DEPS_DIR]
  while (stack.length > 0) {
    const current = stack.pop()
    for (const entry of fs.readdirSync(current, { withFileTypes: true })) {
      const srcPath = path.join(current, entry.name)
      const rel = path.relative(VENDOR_PYTHON_DEPS_DIR, srcPath)
      if (entry.name === '__pycache__') continue
      const lstat = fs.lstatSync(srcPath)
      if (lstat.isSymbolicLink()) continue
      if (lstat.isDirectory()) {
        stack.push(srcPath)
        continue
      }
      if (/\.(pyc|pyo)$/i.test(entry.name)) continue
      const destPath = path.join(destSite, rel)
      if (fs.existsSync(destPath)) {
        skippedExisting += 1
        continue
      }
      runtimeEnsureDir(path.dirname(destPath))
      fs.copyFileSync(srcPath, destPath)
      copied += 1
    }
  }
  console.log(
    `runtime stage：Python 三方依赖已叠入 ${destSite}（copied=${copied}, keptExisting=${skippedExisting}）`
  )
}

/**
 * 规范化随包 embeddable Python 的 python313._pth：
 * - `._pth` 存在时 CPython 进入隔离模式并忽略 PYTHONPATH/PYTHONHOME，模块路径必须写入 _pth；
 * - 保留/标准化标准项 python313.zip、.、Lib\site-packages，并补充相对模块路径 ..\modules
 *   （相对 runtime/python 指向 <runtime>/modules，打包态无盘符依赖）；
 * - 丢弃写死的绝对盘符路径（如 D:\eureka_agent\modules），禁止随包出现本机绝对路径。
 */
function normalizePythonPth(pthPath) {
  if (!fs.existsSync(pthPath)) return
  const lines = fs.readFileSync(pthPath, 'utf-8').split(/\r?\n/)
  const normalized = lines
    .map((line) => line.trim())
    .filter((line) => line.length > 0 && !line.startsWith('#'))
    .filter((line) => !/^[A-Za-z]:[\\/]/.test(line)) // 丢弃绝对盘符路径
    .filter((line) => !/^\\\\/.test(line)) // 丢弃 UNC 绝对路径
    .map((line) => line.replace(/\//g, '\\'))
  const kept = []
  for (const line of normalized) {
    if (!kept.includes(line)) kept.push(line)
  }
  for (const required of ['python313.zip', '.', 'Lib\\site-packages', '..\\modules']) {
    if (!kept.includes(required)) kept.push(required)
  }
  fs.writeFileSync(pthPath, kept.join('\r\n') + '\r\n', 'utf-8')
  console.log(`runtime stage：已规范化 ${pthPath} -> ${kept.join(' | ')}`)
}

function stageRuntimeModules() {
  const modRoot = path.join(RUNTIME_ROOT, 'modules')
  runtimeRmrf(modRoot)
  runtimeEnsureDir(modRoot)
  for (const mod of RUNTIME_MODULES) {
    runtimeCopyTree(path.join(REPO_ROOT, 'modules', mod), path.join(modRoot, mod), runtimeModuleFilter)
  }
  const { stats, forbiddenHits } = inspectStagedRuntimeModules(modRoot)
  const totalFiles = stats.reduce((sum, item) => sum + item.files, 0)
  const totalBytes = stats.reduce((sum, item) => sum + item.bytes, 0)
  console.log(
    `runtime stage：modules 暂存 ${stats.length} 模块 / ${totalFiles} 文件 / ${(totalBytes / 1e6).toFixed(2)}MB`
  )
  for (const item of stats) {
    console.log(`  - ${item.name}: ${item.files} files, ${(item.bytes / 1e6).toFixed(2)}MB`)
  }
  if (forbiddenHits.length > 0) {
    throw new Error(
      'runtime stage：暂存模块树含被排除内容（fail-loud）：\n' +
        forbiddenHits.slice(0, 40).map((hit) => `  - ${hit}`).join('\n') +
        (forbiddenHits.length > 40 ? `\n  ... 共 ${forbiddenHits.length} 条` : '')
    )
  }
}

function mirrorFormOf(name) {
  if (MIRROR_DIST_MODULES.includes(name)) return 'compiled-dist'
  if (name === '模块4_契约与校验器') return 'python-mirror'
  if (name === '模块11_品牌资产') return 'brand-assets'
  if (name === '模块15_音景资产') return 'sound-assets'
  if (name === '模块16_TUI终端面') return 'tui-exe'
  if (name === '模块13_Homura-s-gun锚点契约') return 'runtime-python+ui-dist'
  return 'runtime-python'
}

function makeMirrorFilter(baseRoot, options = {}) {
  const onlyPy = Boolean(options.onlyPy)
  return (src) => {
    let stat
    try {
      stat = fs.lstatSync(src)
    } catch {
      return false
    }
    if (stat.isSymbolicLink()) return false
    const rel = path.relative(baseRoot, src).replace(/\\/g, '/')
    if (!rel || rel === '.') return true
    if (rel.startsWith('..')) return false
    const parts = rel.split('/')
    const base = parts[parts.length - 1]
    const dirParts = stat.isDirectory() ? parts : parts.slice(0, -1)
    for (const seg of dirParts) {
      if (MIRROR_EXCLUDED_DIR_SEGMENTS.has(seg)) return false
      if (RUNTIME_EXCLUDED_SKILL_DIRS.has(seg)) return false
    }
    if (!stat.isDirectory()) {
      if (onlyPy && !/\.py$/i.test(base)) return false
      if (/\.md$/i.test(base)) return false
      if (/\.map$/i.test(base)) return false
      for (const pattern of RUNTIME_EXCLUDED_FILE_PATTERNS) {
        if (pattern.test(base)) return false
      }
    }
    return true
  }
}

function collectFilteredRelFiles(rootDir, filter) {
  const files = []
  if (!fs.existsSync(rootDir)) return files
  const stack = [rootDir]
  while (stack.length > 0) {
    const current = stack.pop()
    let entries
    try {
      entries = fs.readdirSync(current, { withFileTypes: true })
    } catch {
      continue
    }
    for (const entry of entries) {
      const full = path.join(current, entry.name)
      let lstat
      try {
        lstat = fs.lstatSync(full)
      } catch {
        continue
      }
      if (lstat.isSymbolicLink()) continue
      if (lstat.isDirectory()) {
        if (filter(full)) stack.push(full)
        continue
      }
      if (!lstat.isFile()) continue
      if (!filter(full)) continue
      files.push({
        src: full,
        rel: path.relative(rootDir, full).replace(/\\/g, '/'),
        size: lstat.size
      })
    }
  }
  files.sort((a, b) => a.rel.localeCompare(b.rel))
  return files
}

function collectMirrorEntries(moduleName) {
  const sourceModuleDir = path.join(REPO_ROOT, 'modules', moduleName)
  if (RUNTIME_MODULES.includes(moduleName)) {
    return collectFilteredRelFiles(sourceModuleDir, runtimeModuleFilter).map((entry) => ({
      src: entry.src,
      rel: entry.rel,
      size: entry.size
    }))
  }
  if (moduleName === '模块4_契约与校验器') {
    const filter = makeMirrorFilter(sourceModuleDir, { onlyPy: true })
    return collectFilteredRelFiles(sourceModuleDir, filter)
  }
  if (MIRROR_DIST_MODULES.includes(moduleName)) {
    const distSrc = path.join(sourceModuleDir, 'dist')
    const filter = makeMirrorFilter(distSrc)
    return collectFilteredRelFiles(distSrc, filter).map((entry) => ({
      src: entry.src,
      rel: `dist/${entry.rel}`,
      size: entry.size
    }))
  }
  if (moduleName === '模块11_品牌资产') {
    const entries = []
    const filter = makeMirrorFilter(sourceModuleDir)
    for (const dirName of ['brand_assets', 'icons', 'fonts']) {
      const dirPath = path.join(sourceModuleDir, dirName)
      for (const entry of collectFilteredRelFiles(dirPath, filter)) {
        entries.push({ src: entry.src, rel: `${dirName}/${entry.rel}`, size: entry.size })
      }
    }
    if (fs.existsSync(sourceModuleDir)) {
      for (const entry of fs.readdirSync(sourceModuleDir, { withFileTypes: true })) {
        if (!entry.isFile()) continue
        if (!/^(?:icon\.(?:ico|png|icns)|tray_icon[^/]*\.png)$/i.test(entry.name)) continue
        const full = path.join(sourceModuleDir, entry.name)
        if (!filter(full)) continue
        entries.push({ src: full, rel: entry.name, size: fs.statSync(full).size })
      }
    }
    entries.sort((a, b) => a.rel.localeCompare(b.rel))
    return entries
  }
  if (moduleName === '模块15_音景资产') {
    const entries = []
    const filter = makeMirrorFilter(sourceModuleDir)
    const assetsDir = path.join(sourceModuleDir, 'assets')
    for (const entry of collectFilteredRelFiles(assetsDir, filter)) {
      entries.push({ src: entry.src, rel: `assets/${entry.rel}`, size: entry.size })
    }
    const rootManifest = path.join(sourceModuleDir, 'manifest.json')
    if (fs.existsSync(rootManifest) && fs.lstatSync(rootManifest).isFile()) {
      entries.push({ src: rootManifest, rel: 'manifest.json', size: fs.statSync(rootManifest).size })
    }
    entries.sort((a, b) => a.rel.localeCompare(b.rel))
    return entries
  }
  if (moduleName === '模块16_TUI终端面') {
    const exe = path.join(sourceModuleDir, 'target', 'release', 'eureka-tui.exe')
    if (!fs.existsSync(exe)) {
      throw new Error(`runtime mirror：缺少模块16 TUI 可执行文件 ${exe}`)
    }
    return [{ src: exe, rel: 'target/release/eureka-tui.exe', size: fs.statSync(exe).size }]
  }
  throw new Error(`runtime mirror：模块 ${moduleName} 无镜像规格（fail-loud）`)
}

function inspectAddedMirrorForbidden(modRoot) {
  const hits = []
  for (const name of MIRROR_MODULE_NAMES) {
    if (RUNTIME_MODULES.includes(name)) continue
    const modDir = path.join(modRoot, name)
    if (!fs.existsSync(modDir)) continue
    const stack = [modDir]
    while (stack.length > 0) {
      const current = stack.pop()
      for (const entry of fs.readdirSync(current, { withFileTypes: true })) {
        const full = path.join(current, entry.name)
        const lstat = fs.lstatSync(full)
        const rel = path.relative(modDir, full).replace(/\\/g, '/')
        if (lstat.isSymbolicLink()) {
          hits.push(`symlink:${name}/${rel}`)
          continue
        }
        if (name === '模块16_TUI终端面') {
          if (lstat.isDirectory()) {
            if (rel === 'target' || rel === 'target/release') stack.push(full)
            else hits.push(`unexpected-dir:${name}/${rel}`)
            continue
          }
          if (rel !== 'target/release/eureka-tui.exe') hits.push(`unexpected-file:${name}/${rel}`)
          continue
        }
        if (lstat.isDirectory()) {
          if (MIRROR_EXCLUDED_DIR_SEGMENTS.has(entry.name) || RUNTIME_EXCLUDED_SKILL_DIRS.has(entry.name)) {
            hits.push(`excluded-dir:${name}/${rel}`)
          }
          stack.push(full)
          continue
        }
        if (
          /\.(md|map|pyc|pyo)$/i.test(entry.name) ||
          RUNTIME_EXCLUDED_FILE_PATTERNS.some((pattern) => pattern.test(entry.name))
        ) {
          hits.push(`excluded-file:${name}/${rel}`)
        }
      }
    }
  }
  return hits
}

function stageRuntimeModuleMirror() {
  const modRoot = path.join(RUNTIME_ROOT, 'modules')
  runtimeEnsureDir(modRoot)
  for (const name of MIRROR_MODULE_NAMES) {
    const destMod = path.join(modRoot, name)
    if (RUNTIME_MODULES.includes(name)) {
      if (!fs.existsSync(destMod)) {
        throw new Error(`runtime mirror：运行时模块目录缺失 ${destMod}（应由 stageRuntimeModules 提供）`)
      }
      continue
    }
    runtimeRmrf(destMod)
    const entries = collectMirrorEntries(name)
    if (entries.length === 0) {
      throw new Error(`runtime mirror：模块 ${name} 无可用运行形态文件（fail-loud）`)
    }
    for (const entry of entries) {
      const dest = path.join(destMod, entry.rel.split('/').join(path.sep))
      runtimeEnsureDir(path.dirname(dest))
      fs.copyFileSync(entry.src, dest)
    }
  }
  const hits = inspectAddedMirrorForbidden(modRoot)
  if (hits.length > 0) {
    throw new Error(
      'runtime stage：模块镜像树含被排除内容（fail-loud）：\n' +
        hits.slice(0, 40).map((hit) => `  - ${hit}`).join('\n') +
        (hits.length > 40 ? `\n  ... 共 ${hits.length} 条` : '')
    )
  }
  let totalFiles = 0
  let totalBytes = 0
  for (const name of MIRROR_MODULE_NAMES) {
    const stats = runtimeSizeStats(path.join(modRoot, name))
    totalFiles += stats.files
    totalBytes += stats.bytes
    console.log(
      `  - [mirror] ${name}: ${stats.files} files, ${(stats.bytes / 1e6).toFixed(2)}MB (${mirrorFormOf(name)})`
    )
  }
  console.log(
    `runtime stage：模块镜像树（${MIRROR_MODULE_NAMES.length} 模块 / ${totalFiles} 文件 / ${(totalBytes / 1e6).toFixed(2)}MB）`
  )
}

function analyzeModuleMirror() {
  const modules = []
  const violations = []
  let totalFiles = 0
  let totalBytes = 0
  for (const name of MIRROR_MODULE_NAMES) {
    let entries = []
    let error = null
    try {
      entries = collectMirrorEntries(name)
    } catch (err) {
      error = err.message
    }
    const files = entries.length
    const bytes = entries.reduce((sum, entry) => sum + entry.size, 0)
    totalFiles += files
    totalBytes += bytes
    const rels = entries.map((entry) => entry.rel)
    if (!RUNTIME_MODULES.includes(name) && name !== '模块16_TUI终端面') {
      for (const rel of rels) {
        const parts = rel.split('/')
        const dirParts = parts.slice(0, -1)
        if (dirParts.some((seg) => MIRROR_EXCLUDED_DIR_SEGMENTS.has(seg) || RUNTIME_EXCLUDED_SKILL_DIRS.has(seg))) {
          violations.push(`${name}/${rel}:excluded-dir`)
        }
        const base = parts[parts.length - 1]
        if (
          /\.(md|map|pyc|pyo)$/i.test(base) ||
          RUNTIME_EXCLUDED_FILE_PATTERNS.some((pattern) => pattern.test(base))
        ) {
          violations.push(`${name}/${rel}:excluded-file`)
        }
      }
    }
    if (name === '模块16_TUI终端面' && (rels.length !== 1 || rels[0] !== 'target/release/eureka-tui.exe')) {
      violations.push(`${name}:unexpected-tui-mirror`)
    }
    modules.push({ name, form: mirrorFormOf(name), files, bytes, error, entries: rels })
  }
  return { modules, totalFiles, totalBytes, violations }
}

function buildModulesMirrorManifest(minFiles = MIRROR_MIN_FILES) {
  const modRoot = path.join(RUNTIME_ROOT, 'modules')
  let totalFiles = 0
  let totalBytes = 0
  const modules = MIRROR_MODULE_NAMES.map((name) => {
    const modDir = path.join(modRoot, name)
    const stats = fs.existsSync(modDir) ? runtimeSizeStats(modDir) : { files: 0, bytes: 0 }
    totalFiles += stats.files
    totalBytes += stats.bytes
    return {
      name,
      form: mirrorFormOf(name),
      files: stats.files,
      size: stats.bytes,
      paths: [`modules/${name}`],
      keyFiles: minFiles[name] || []
    }
  })
  return {
    mode: 'read-only-runtime-form-mirror',
    description:
      '只读模块镜像树（非运行时加载源；Python 仍从 runtime/modules 运行，前端/宿主仍走现有 app.asar/extraResources）',
    moduleCount: MIRROR_MODULE_NAMES.length,
    totalFiles,
    totalBytes,
    modules
  }
}

// 运行时资产过滤（public / templates）：排除缓存、测试、证据、构筑产物与 symlink
function runtimeAssetFilter(src) {
  let stat
  try {
    stat = fs.lstatSync(src)
  } catch {
    return false
  }
  if (stat.isSymbolicLink()) return false
  const rel = path.relative(REPO_ROOT, src).replace(/\\/g, '/')
  if (!rel || rel.startsWith('..')) return false
  const parts = rel.split('/')
  const base = parts[parts.length - 1]
  const dirParts = stat.isDirectory() ? parts : parts.slice(0, -1)
  for (const seg of dirParts) {
    if (RUNTIME_EXCLUDED_DIR_SEGMENTS.has(seg)) return false
    if (RUNTIME_EXCLUDED_SKILL_DIRS.has(seg)) return false
  }
  if (!stat.isDirectory()) {
    for (const pattern of RUNTIME_EXCLUDED_FILE_PATTERNS) {
      if (pattern.test(base)) return false
    }
  }
  return true
}

function inspectStagedAssetTree(rootDir, label) {
  const hits = []
  const stack = [rootDir]
  while (stack.length > 0) {
    const current = stack.pop()
    let entries
    try {
      entries = fs.readdirSync(current, { withFileTypes: true })
    } catch {
      continue
    }
    for (const entry of entries) {
      const full = path.join(current, entry.name)
      let lstat
      try {
        lstat = fs.lstatSync(full)
      } catch {
        continue
      }
      const rel = path.relative(rootDir, full).replace(/\\/g, '/')
      if (lstat.isSymbolicLink()) {
        hits.push(`symlink:${rel}`)
        continue
      }
      if (lstat.isDirectory()) {
        if (RUNTIME_EXCLUDED_DIR_SEGMENTS.has(entry.name) || RUNTIME_EXCLUDED_SKILL_DIRS.has(entry.name)) {
          hits.push(`excluded-dir:${rel}`)
        }
        stack.push(full)
        continue
      }
      if (RUNTIME_EXCLUDED_FILE_PATTERNS.some((pattern) => pattern.test(entry.name))) {
        hits.push(`excluded-file:${rel}`)
      }
    }
  }
  const stats = runtimeSizeStats(rootDir)
  if (hits.length > 0) {
    throw new Error(
      `runtime stage：${label} 含被排除内容（fail-loud）：\n` +
        hits.slice(0, 40).map((hit) => `  - ${hit}`).join('\n') +
        (hits.length > 40 ? `\n  ... 共 ${hits.length} 条` : '')
    )
  }
  console.log(`runtime stage：${label} 暂存 ${stats.files} files / ${(stats.bytes / 1e6).toFixed(2)}MB`)
  return stats
}

function stageRuntimePublic() {
  const publicRoot = path.join(RUNTIME_ROOT, 'public')
  runtimeRmrf(publicRoot)
  runtimeCopyTree(path.join(REPO_ROOT, 'public'), publicRoot, runtimeAssetFilter)
  inspectStagedAssetTree(publicRoot, 'public')
}

function stageRuntimeTemplates() {
  const tplRoot = path.join(RUNTIME_ROOT, 'templates', 'eureka')
  runtimeRmrf(tplRoot)
  for (const sub of RUNTIME_TEMPLATE_DIRS) {
    runtimeCopyTree(path.join(REPO_ROOT, '.eureka', sub), path.join(tplRoot, sub), runtimeAssetFilter)
  }
  for (const sub of ['specs', 'config', 'documents']) {
    runtimeEnsureDir(path.join(tplRoot, sub))
  }
  for (const excludedSkill of RUNTIME_EXCLUDED_SKILL_DIRS) {
    const forbidden = path.join(tplRoot, 'skills', excludedSkill)
    if (fs.existsSync(forbidden)) {
      throw new Error(`runtime stage：templates/eureka 不得包含打包 skill（开发侧专用）：${forbidden}`)
    }
  }
  inspectStagedAssetTree(tplRoot, 'templates/eureka')
  // 注意：不复制 .eureka/config/settings.json（首启向导生成）。
}

function stageRuntimeNode() {
  const nodeDir = path.join(RUNTIME_ROOT, 'node')
  if (fs.existsSync(path.join(nodeDir, 'node.exe'))) return
  const zipPath = path.join(REPO_ROOT, '.nodejs', 'node-v24.11.1-win-x64.zip')
  if (!fs.existsSync(zipPath)) {
    throw new Error(`runtime stage：缺少 Node zip（${zipPath}）`)
  }
  // adm-zip 为 cherry devDependency（package.json），pack 期可用。
  const AdmZip = require('adm-zip')
  const zip = new AdmZip(zipPath)
  runtimeEnsureDir(nodeDir)
  for (const entry of zip.getEntries()) {
    if (entry.isDirectory) continue
    const rel = entry.entryName.replace(/^[^/]+\//, '') // 去掉 node-v24.11.1-win-x64/ 顶层
    if (!rel) continue
    const dest = path.join(nodeDir, rel)
    runtimeEnsureDir(path.dirname(dest))
    fs.writeFileSync(dest, entry.getData())
  }
  if (!fs.existsSync(path.join(nodeDir, 'node.exe'))) {
    throw new Error(`runtime stage：Node 解压后仍缺 node.exe（${zipPath}）`)
  }
}

const VENDOR_DIR = path.join(__dirname, '..', 'resources', 'vendor')
const STAGED_META = { gitVersion: null }

function listVendorFiles(pattern) {
  if (!fs.existsSync(VENDOR_DIR)) return []
  return fs
    .readdirSync(VENDOR_DIR)
    .filter((name) => pattern.test(name))
    .sort()
    .reverse()
    .map((name) => path.join(VENDOR_DIR, name))
}

function parseMinGitVersion(filePath) {
  const match = path.basename(filePath).match(/^MinGit-([^-]+(?:-[^-]+)*)-(?:64-bit|x64)\.zip$/i)
  return match ? match[1] : 'unknown'
}

/**
 * P-28 选 D：复用 MinGit 内已有 GNU bash（usr/bin/sh.exe 实为 bash），暴露 bash.exe + tmp 目录。
 * 不换完整 Git for Windows；usr/bin 的 POSIX 工具 + msys-2.0.dll 随 MinGit 自带。
 */
function ensureRuntimeGitBash(gitDir) {
  const gitExe = path.join(gitDir, 'cmd', 'git.exe')
  const binDir = path.join(gitDir, 'usr', 'bin')
  const shExe = path.join(binDir, 'sh.exe')
  const bashExe = path.join(binDir, 'bash.exe')
  const msysDll = path.join(binDir, 'msys-2.0.dll')
  const missing = [
    ['cmd/git.exe', gitExe],
    ['usr/bin/sh.exe', shExe],
    ['usr/bin/msys-2.0.dll', msysDll]
  ]
    .filter(([, abs]) => !fs.existsSync(abs))
    .map(([label, abs]) => `${label}: ${abs}`)
  if (missing.length > 0) {
    throw new Error(
      'runtime stage：MinGit 解压/暂存不完整（GNU bash/POSIX 工具链缺失，fail-loud）：\n' +
        missing.map((item) => `  - ${item}`).join('\n') +
        '\n请确认 bundled MinGit zip 完整（含 usr/bin/sh.exe 与 usr/bin/msys-2.0.dll）。'
    )
  }
  // usr/bin/sh.exe 实际是 GNU bash：普通 copy 暴露稳定文件名 bash.exe（已存在也覆盖以保持版本一致）
  fs.copyFileSync(shExe, bashExe)
  // MSYS /tmp：避免 bash 警告 could not find /tmp 与 heredoc 临时文件问题
  runtimeEnsureDir(path.join(gitDir, 'tmp'))
  // 占位文件：electron-builder extraResources 不丢弃空目录，写入占位确保 runtime/git/tmp 随包
  fs.writeFileSync(
    path.join(gitDir, 'tmp', 'KEEP.txt'),
    'MSYS/Git Bash /tmp 目录占位，请勿删除\n',
    'utf-8'
  )
  runtimeEnsureDir(path.join(gitDir, 'etc'))
  try {
    const out = execFileSync(bashExe, ['--version'], {
      cwd: gitDir,
      timeout: 15000,
      windowsHide: true,
      encoding: 'utf-8',
      env: {
        ...process.env,
        PATH: `${binDir}${path.delimiter}${process.env.PATH || ''}`
      }
    })
    const firstLine = String(out).split(/\r?\n/).find((line) => line.trim()) || ''
    if (!/GNU bash/i.test(firstLine)) {
      throw new Error(`输出非 GNU bash：${firstLine || '(empty)'}`)
    }
    console.log(`runtime stage：GNU bash 已暴露 ${bashExe}（${firstLine}）`)
  } catch (error) {
    throw new Error(
      `runtime stage：暴露后的 bash.exe 无法执行或输出非 GNU bash（${bashExe}）：${error.message}`
    )
  }
  return bashExe
}

function stageRuntimeGit() {
  const gitDir = path.join(RUNTIME_ROOT, 'git')
  const gitExe = path.join(gitDir, 'cmd', 'git.exe')
  if (fs.existsSync(gitExe)) {
    ensureRuntimeGitBash(gitDir)
    const vendorZip = listVendorFiles(/^MinGit-.*-(64-bit|x64)\.zip$/i).find((file) => fs.existsSync(file))
    const version = STAGED_META.gitVersion || (vendorZip ? parseMinGitVersion(vendorZip) : 'staged')
    console.log(`runtime stage：bundled Git 已存在（version=${version}）`)
    return { version, source: vendorZip || gitExe }
  }
  const candidates = []
  if (process.env.EUREKA_MIN_GIT_ZIP) candidates.push(path.resolve(process.env.EUREKA_MIN_GIT_ZIP))
  candidates.push(...listVendorFiles(/^MinGit-.*-(64-bit|x64)\.zip$/i))
  const sourceZip = candidates.find((file) => fs.existsSync(file))
  if (!sourceZip) {
    throw new Error(
      'runtime stage：缺少 bundled Git（resources/runtime/git/cmd/git.exe），且未找到 MinGit 离线包。\n' +
        '  - 期望：resources/vendor/MinGit-<version>-64-bit.zip（或 MinGit-<version>-x64.zip）\n' +
        '  - 或设置环境变量 EUREKA_MIN_GIT_ZIP=<zip 绝对路径>\n' +
        '  - 下载：https://github.com/git-for-windows/git/releases（选 MinGit-*-64-bit.zip；包内 LICENSE.txt 将随包保留）\n' +
        '  - 不得以 EUREKA_ALLOW_SYSTEM_GIT=1 作为默认绕过（目标为免装依赖）'
    )
  }
  const AdmZip = require('adm-zip')
  const zip = new AdmZip(sourceZip)
  const entries = zip.getEntries().filter((entry) => !entry.isDirectory)
  const names = entries.map((entry) => entry.entryName.replace(/\\/g, '/'))
  let topPrefix = ''
  if (!names.includes('cmd/git.exe')) {
    const gitEntry = names.find((name) => /^[^/]+\/cmd\/git\.exe$/i.test(name))
    if (gitEntry) topPrefix = gitEntry.slice(0, gitEntry.indexOf('/') + 1)
  }
  if (!names.includes(`${topPrefix}cmd/git.exe`)) {
    throw new Error(`runtime stage：MinGit zip 内未找到 cmd/git.exe（${sourceZip}）`)
  }
  runtimeRmrf(gitDir)
  runtimeEnsureDir(gitDir)
  const resolvedGitDir = path.resolve(gitDir)
  for (const entry of entries) {
    let rel = entry.entryName.replace(/\\/g, '/')
    if (topPrefix) {
      if (!rel.startsWith(topPrefix)) continue
      rel = rel.slice(topPrefix.length)
    }
    if (!rel) continue
    const dest = path.resolve(resolvedGitDir, rel)
    if (dest !== resolvedGitDir && !dest.startsWith(resolvedGitDir + path.sep)) continue
    runtimeEnsureDir(path.dirname(dest))
    fs.writeFileSync(dest, entry.getData())
  }
  if (!fs.existsSync(gitExe)) {
    throw new Error(`runtime stage：MinGit 解压后仍缺 cmd/git.exe（${sourceZip}）`)
  }
  ensureRuntimeGitBash(gitDir)
  const version = parseMinGitVersion(sourceZip)
  STAGED_META.gitVersion = version
  console.log(`runtime stage：已解压 MinGit ${version} -> ${gitDir}`)
  return { version, source: sourceZip }
}

function stageRuntimeVcRedist() {
  const binDir = path.join(RUNTIME_ROOT, 'bin')
  const dest = path.join(binDir, 'vc_redist.x64.exe')
  const candidates = []
  if (process.env.EUREKA_VC_REDIST_PATH) candidates.push(path.resolve(process.env.EUREKA_VC_REDIST_PATH))
  candidates.push(path.join(VENDOR_DIR, 'vc_redist.x64.exe'))
  const source = candidates.find((file) => fs.existsSync(file))
  if (source) {
    runtimeEnsureDir(binDir)
    const srcSize = fs.statSync(source).size
    const destExists = fs.existsSync(dest)
    if (!destExists || fs.statSync(dest).size !== srcSize) {
      fs.copyFileSync(source, dest)
    }
  }
  if (!fs.existsSync(dest)) {
    throw new Error(
      'runtime stage：缺少 VC++ Redistributable 随包离线安装器（resources/runtime/bin/vc_redist.x64.exe）。\n' +
        '  - 期望：resources/vendor/vc_redist.x64.exe 或设置环境变量 EUREKA_VC_REDIST_PATH=<exe 路径>\n' +
        '  - 官方下载：https://aka.ms/vs/17/release/vc_redist.x64.exe'
    )
  }
  const size = fs.statSync(dest).size
  if (size < 1024 * 1024) {
    throw new Error(`runtime stage：vc_redist.x64.exe 体积异常（${size} bytes），疑似损坏：${dest}`)
  }
  console.log(`runtime stage：VC++ Redistributable 已就位（${(size / 1e6).toFixed(2)}MB）`)
  return { source: source || dest }
}

const digestCache = new Map()

function cachedSha256(file) {
  const stat = fs.statSync(file)
  const key = `${file}|${stat.size}|${stat.mtimeMs}`
  if (digestCache.has(key)) return digestCache.get(key)
  const hash = crypto.createHash('sha256')
  const fd = fs.openSync(file, 'r')
  try {
    const buffer = Buffer.allocUnsafe(1024 * 1024)
    let bytesRead
    while ((bytesRead = fs.readSync(fd, buffer, 0, buffer.length, null)) > 0) {
      hash.update(buffer.subarray(0, bytesRead))
    }
  } finally {
    fs.closeSync(fd)
  }
  const digest = hash.digest('hex').toUpperCase()
  digestCache.set(key, digest)
  return digest
}

function treeDigest(rootDir) {
  const entries = []
  const stack = [rootDir]
  while (stack.length > 0) {
    const current = stack.pop()
    for (const entry of fs.readdirSync(current, { withFileTypes: true })) {
      const full = path.join(current, entry.name)
      const lstat = fs.lstatSync(full)
      if (lstat.isSymbolicLink()) continue
      if (lstat.isDirectory()) stack.push(full)
      else if (lstat.isFile()) {
        entries.push({ full, rel: path.relative(rootDir, full).replace(/\\/g, '/'), size: lstat.size })
      }
    }
  }
  entries.sort((a, b) => a.rel.localeCompare(b.rel))
  const hash = crypto.createHash('sha256')
  let size = 0
  for (const entry of entries) {
    size += entry.size
    hash.update(entry.rel)
    hash.update('\0')
    hash.update(cachedSha256(entry.full))
    hash.update('\n')
  }
  return { sha256: hash.digest('hex').toUpperCase(), size, fileCount: entries.length }
}

function componentFromFile(relPath, meta = {}, opts = {}) {
  const abs = path.join(RUNTIME_ROOT, relPath.split('/').join(path.sep))
  if (!fs.existsSync(abs)) return null
  const stat = fs.statSync(abs)
  return {
    version: meta.version ?? null,
    license: meta.license ?? null,
    sha256: cachedSha256(abs),
    size: stat.size,
    ...(meta.sourceUrl ? { sourceUrl: meta.sourceUrl } : {}),
    ...(opts.extra || {}),
    paths: [relPath]
  }
}

function componentFromDir(relDir, meta = {}, mainRel = null) {
  const abs = path.join(RUNTIME_ROOT, relDir.split('/').join(path.sep))
  if (!fs.existsSync(abs)) return null
  const digest = treeDigest(abs)
  const component = {
    version: meta.version ?? null,
    license: meta.license ?? null,
    sha256: digest.sha256,
    size: digest.size,
    fileCount: digest.fileCount,
    hashScope: 'tree-sha256',
    paths: [relDir]
  }
  if (mainRel) {
    const mainAbs = path.join(abs, mainRel.split('/').join(path.sep))
    if (fs.existsSync(mainAbs)) {
      component.mainBinary = {
        path: `${relDir}/${mainRel}`,
        sha256: cachedSha256(mainAbs),
        size: fs.statSync(mainAbs).size
      }
    }
  }
  return component
}

// ── 平台 profile 辅助（打包分支 platform profile 化；契约正本 scripts/platforms/README.md）──
// profile = scripts/platforms/<os>.js 的 module.exports（id/supported/missing/manifestPlatform/runtime/required/stage）。
function resolvePlatformProfile(platformName = 'windows') {
  const adapter = platformAdapters.get(platformName)
  if (adapter && adapter.runtime && Array.isArray(adapter.required)) return adapter
  // 未知 / 半成品 profile：写 manifest 时退回 Windows 布局兜底（staging 与断言仍由 supported 把关）
  return platformAdapters.get('windows')
}

function manifestPlatformOf(platformName, profile) {
  if (profile && typeof profile.manifestPlatform === 'string' && profile.manifestPlatform) {
    return profile.manifestPlatform
  }
  return platformName === 'windows' ? 'win32-x64' : `${platformName}-x64`
}

/** 组件主文件相对「组件目录」的路径（profile.bin 形如 'python/bin/python.exe' → 'python.exe'） */
function mainBinRel(dirRel, binRel) {
  const prefix = `${String(dirRel).replace(/\/+$/, '')}/`
  const bin = String(binRel)
  return bin.startsWith(prefix) ? bin.slice(prefix.length) : bin
}

function toRuntimeAbs(rel) {
  return path.join(RUNTIME_ROOT, String(rel).split('/').join(path.sep))
}

function buildLegacyBackends(backends) {
  const out = {}
  for (const backend of backends) out[backend] = { dir: `llama/${backend}`, staged: true }
  return out
}

function writeRuntimeManifest(platformName = 'windows') {
  const manifestPath = path.join(RUNTIME_ROOT, 'manifest.json')
  let existing = {}
  try {
    existing = JSON.parse(fs.readFileSync(manifestPath, 'utf-8'))
  } catch {
    existing = {}
  }
  let appVersion = '0.0.0'
  try {
    appVersion = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'package.json'), 'utf-8')).version
  } catch {
    appVersion = '0.0.0'
  }
  const modelName = existing.model?.file || 'qwen2.5-0.5b-instruct-q3_k_m.gguf'
  const modelAbs = path.join(RUNTIME_ROOT, 'models', modelName)
  const modelStat = fs.existsSync(modelAbs) ? fs.statSync(modelAbs) : null
  const llamaRelease = existing.llamaCppRelease || 'b12921'
  const gitVersion = STAGED_META.gitVersion || (() => {
    const vendorZip = listVendorFiles(/^MinGit-.*-(64-bit|x64)\.zip$/i).find((file) => fs.existsSync(file))
    return vendorZip ? parseMinGitVersion(vendorZip) : 'staged'
  })()

  const profile = resolvePlatformProfile(platformName)
  const rt = profile.runtime
  const llamaBackendNames =
    rt.llama && Array.isArray(rt.llama.backends) && rt.llama.backends.length > 0 ? rt.llama.backends : ['cpu', 'cuda', 'vulkan']
  const llamaBin = (rt.llama && rt.llama.bin) || 'llama-server.exe'
  const llamaBackends = {}
  for (const backend of llamaBackendNames) {
    const backendInfo = componentFromDir(`llama/${backend}`, { version: llamaRelease, license: 'MIT (llama.cpp) + LLVM-OpenMP' }, llamaBin)
    if (backendInfo) llamaBackends[backend] = backendInfo
  }
  const pyMainRel = mainBinRel(rt.python.dir, rt.python.bin)
  const nodeMainRel = mainBinRel(rt.node.dir, rt.node.bin)
  const gitMainRel = mainBinRel(rt.git.dir, rt.git.bin)
  const vcRedistCfg = rt.installer && rt.installer.vcRedist ? rt.installer.vcRedist : null
  const tuiBin = (rt.tui && rt.tui.bin) || 'eureka-tui.exe'

  const components = {
    python: componentFromDir(rt.python.dir, {
      version: '3.13 embeddable (F702 1-01c payload)',
      license: 'PSF-2.0 (see python/LICENSE.txt)'
    }, pyMainRel),
    bridge_guardian: componentFromFile('bridge_guardian.py', {
      version: appVersion,
      license: 'project-internal (Eureka Agent)'
    }),
    node: componentFromDir(rt.node.dir, {
      version: '24.11.1',
      license: 'MIT (see node/LICENSE)'
    }, nodeMainRel),
    git: componentFromDir(rt.git.dir, {
      version: gitVersion,
      license: 'GPL-2.0 (see git/LICENSE.txt and git/*/share/licenses/**)'
    }, gitMainRel),
    llama: {
      version: llamaRelease,
      license: 'MIT (llama.cpp) + LLVM-OpenMP (see llama/<backend>/LICENSE-LLVM-OpenMP)',
      ...(() => {
        const llamaDir = path.join(RUNTIME_ROOT, 'llama')
        if (!fs.existsSync(llamaDir)) {
          return { sha256: null, size: null, fileCount: 0, hashScope: 'tree-sha256', paths: ['llama'], backends: llamaBackends }
        }
        const digest = treeDigest(llamaDir)
        return {
          sha256: digest.sha256,
          size: digest.size,
          fileCount: digest.fileCount,
          hashScope: 'tree-sha256',
          paths: ['llama'],
          backends: llamaBackends
        }
      })()
    },
    models: {
      version: 'qwen2.5-0.5b-instruct (Q3_K_M)',
      license: existing.model?.license || 'Apache-2.0',
      sha256: modelStat ? cachedSha256(modelAbs) : null,
      size: modelStat ? modelStat.size : null,
      paths: [`models/${modelName}`]
    },
    templates: componentFromDir('templates/eureka', {
      version: appVersion,
      license: 'project-internal (Eureka Agent)'
    }),
    modules: componentFromDir('modules', {
      version: appVersion,
      license: 'project-internal (Eureka Agent); bundled third-party files keep their own licenses'
    }),
    public: componentFromDir('public', {
      version: appVersion,
      license: 'project-internal (Eureka Agent)'
    })
  }

  // vc_redist：仅当 profile 声明 runtime.installer.vcRedist 时登记（非 Windows 可省略 installer 内容）
  if (vcRedistCfg) {
    components.vc_redist = componentFromFile(vcRedistCfg.path, {
      version: 'VS 2015-2022 x64 (14.x)',
      license: 'Microsoft Visual C++ Redistributable EULA',
      sourceUrl: 'https://aka.ms/vs/17/release/vc_redist.x64.exe'
    })
  }

  const tuiExe = path.join(__dirname, '..', 'resources', 'eureka-tui', tuiBin)
  if (fs.existsSync(tuiExe)) {
    components.tui = {
      version: 'release',
      license: 'project-internal (Eureka Agent)',
      sha256: cachedSha256(tuiExe),
      size: fs.statSync(tuiExe).size,
      paths: [`eureka-tui/${tuiBin}`],
      pathBase: 'resources'
    }
  }

  const manifest = {
    ...existing,
    schemaVersion: '1.0.0',
    generatedAt: new Date().toISOString(),
    platform: manifestPlatformOf(platformName, profile),
    model: {
      ...(existing.model || {}),
      file: modelName,
      sha256: modelStat ? cachedSha256(modelAbs) : existing.model?.sha256 || null,
      license: existing.model?.license || 'Apache-2.0',
      bytes: modelStat ? modelStat.size : existing.model?.bytes || null
    },
    backends: existing.backends || buildLegacyBackends(llamaBackendNames),
    llamaCppRelease: llamaRelease,
    components,
    modulesMirror: buildModulesMirrorManifest(mirrorMinFilesFor(profile))
  }
  fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2) + '\n', 'utf-8')
  console.log(`runtime stage：已生成完整 manifest.json（components: ${Object.keys(components).join(', ')}）`)
  return manifest
}

function assertRuntimeBundle(platformName = 'windows') {
  const profile = resolvePlatformProfile(platformName)
  // 必检清单 = 跨平台共享（scripts/platforms/shared.js）+ 平台 profile.required，按 rel 去重。
  // Windows = shared 13 条 + windows.js 21 条 = 34 条（与迁移前内联清单逐条等价，scripts/platforms/selftest.js 钉死）。
  const required = platformShared.mergeRequired(platformShared.required, profile.required)
  const missing = required
    .map(([label, rel]) => [label, toRuntimeAbs(rel)])
    .filter(([, abs]) => !fs.existsSync(abs))
  // P-31 B：模块镜像树必检（全部模块目录 + 关键最小文件；缺任一 fail-loud）
  // 逐条判定与标签格式收在 shared.collectMirrorMissing（单点），此处只注入 runtimeSizeStats 与
  // profile 推导出的 minFiles（模块14 nativeSuffix / 模块16 tui.bin；Windows 结果与 MIRROR_MIN_FILES 逐条一致）。
  const mirrorMissing = platformShared.collectMirrorMissing({
    runtimeRoot: RUNTIME_ROOT,
    moduleNames: MIRROR_MODULE_NAMES,
    minFiles: mirrorMinFilesFor(profile),
    sizeStats: runtimeSizeStats
  })
  if (mirrorMissing.length > 0) missing.push(...mirrorMissing)
  if (missing.length > 0) {
    const mirrorMissingFlag = missing.some(([label]) => label.startsWith('mirror/'))
    const gitBashMissing = missing.some(([label]) => label === 'git' || label.startsWith('git '))
    const providerContractMissing = missing.some(([label]) => label === 'modules/模块i provider_contract')
    const pythonDepsMissing = missing.some(([label]) => label.startsWith('python '))
    const rootDepMissing = missing.some(([label]) => label.startsWith('runtime root '))
    const prefix = mirrorMissingFlag
      ? 'runtime stage：模块镜像树不完整（resources/runtime/modules 应存在全部模块运行形态目录与关键最小文件；' +
        'fail-loud，不产半包）。\n'
      : gitBashMissing
        ? 'runtime stage：bundled MinGit/GNU bash 不完整（git.exe / usr/bin/sh.exe / usr/bin/bash.exe / usr/bin/msys-2.0.dll / tmp 缺失；fail-loud，不产半包）。\n'
        : providerContractMissing
          ? 'runtime stage：缺少 packaged provider 契约种子来源（modules/模块i_EurekaProkaryon/contracts/provider_contract.json）；' +
            '主进程将无法种子化 provider contract（fail-loud，不产半包）。\n'
          : pythonDepsMissing
            ? 'runtime stage：缺少随包 Python 三方依赖（yaml/pydantic/_yaml/pydantic_core/typing_inspection/annotated_types/typing_extensions）；' +
              '主程序将无法 import yaml/pydantic（fail-loud，不产半包）。\n'
            : rootDepMissing
              ? 'runtime stage：缺少根级运行依赖 bridge_guardian.py（kernel_guardian / u0_bridge_standalone 打包态以 <runtime> 为根 import；' +
                'fail-loud，不产半包）。\n'
              : 'runtime bundle 不完整（fail-loud，不产半包）：\n'
    throw new Error(
      prefix +
        missing.map(([label, abs]) => `  - ${label}: ${abs}`).join('\n') +
        '\n请先完成 staging（Python/Node/modules/public/llama/models），再打包。'
    )
  }
  const bridgeGuardianAbs = path.join(RUNTIME_ROOT, 'bridge_guardian.py')
  const bridgeGuardianSize = fs.statSync(bridgeGuardianAbs).size
  if (bridgeGuardianSize < 1024) {
    throw new Error(
      `runtime stage：根级运行依赖 bridge_guardian.py 为空或过小（${bridgeGuardianSize} bytes，${bridgeGuardianAbs}），` +
        'fail-loud，不产半包。'
    )
  }
  const model = path.join(RUNTIME_ROOT, 'models', 'qwen2.5-0.5b-instruct-q3_k_m.gguf')
  const modelBytes = fs.statSync(model).size
  if (modelBytes !== 432041824) {
    throw new Error(`runtime stage：模型大小不符（期望 432041824，实际 ${modelBytes}）：${model}`)
  }
  // Git：Windows 需 MinGit 随包；专业用户 hybrid/system 可用系统 git（仅显式绕过）。
  // 非 Windows 若 profile.runtime.git.required === false ⇒ 不要求随包 git，跳过本断言。
  const gitCfg = profile.runtime && profile.runtime.git ? profile.runtime.git : null
  const gitBundledRequired = !(gitCfg && gitCfg.required === false)
  const gitExe = toRuntimeAbs((gitCfg && gitCfg.bin) || 'git/cmd/git.exe')
  if (gitBundledRequired && !fs.existsSync(gitExe) && process.env.EUREKA_ALLOW_SYSTEM_GIT !== '1') {
    throw new Error(
      'runtime stage：缺少 bundled Git（resources/runtime/git/cmd/git.exe）。' +
        '请放置 MinGit 离线包到 resources/vendor/MinGit-*-64-bit.zip（或设 EUREKA_MIN_GIT_ZIP），' +
        '或显式设 EUREKA_ALLOW_SYSTEM_GIT=1 走 system/hybrid（engage 链 F1 需 Git）。'
    )
  }
  // VC++ 随包离线安装器：仅当 profile 声明 runtime.installer.vcRedist 时断言
  // （安装器从 $INSTDIR\\resources\\runtime\\bin\\vc_redist.x64.exe 静默安装；非 Windows 无此件）。
  const vcRedistCfgForAssert = profile.runtime && profile.runtime.installer && profile.runtime.installer.vcRedist
  if (vcRedistCfgForAssert) {
    const vcRedist = toRuntimeAbs(vcRedistCfgForAssert.path)
    if (!fs.existsSync(vcRedist)) {
      throw new Error(
        'runtime stage：缺少随包 VC++ 离线安装器（resources/runtime/bin/vc_redist.x64.exe）。' +
          '请放置 resources/vendor/vc_redist.x64.exe（或设 EUREKA_VC_REDIST_PATH）后重新打包。'
      )
    }
    const vcRedistSize = fs.statSync(vcRedist).size
    const vcRedistMinBytes = vcRedistCfgForAssert.minBytes || 1024 * 1024
    if (vcRedistSize < vcRedistMinBytes) {
      throw new Error(`runtime stage：vc_redist.x64.exe 体积异常（${vcRedistSize} bytes）`)
    }
  }
  // 模板：首启初始化来源
  const tpl = path.join(RUNTIME_ROOT, 'templates', 'eureka')
  if (!fs.existsSync(path.join(tpl, 'rules'))) {
    throw new Error(`runtime stage：缺少 .eureka 模板（${tpl}/rules）`)
  }
  // 模板 agents：治理三族 prompt + 议会代表（lelouch-a / schneizel-b）fail-loud 钉名，
  // 防止模板 agents 被裁剪后在安装包内静默残缺。
  const templateAgentsRequired = [
    path.join(tpl, 'agents', 'Geass', 'prompt.md'),
    path.join(tpl, 'agents', 'Homura', 'prompt.md'),
    path.join(tpl, 'agents', 'GN-004', 'prompt.md'),
    path.join(tpl, 'agents', 'lelouch-a.md'),
    path.join(tpl, 'agents', 'schneizel-b.md')
  ]
  const missingAgents = templateAgentsRequired.filter((file) => !fs.existsSync(file))
  if (missingAgents.length > 0) {
    throw new Error(
      'runtime stage：模板 agents 不完整（治理三族/议会代表）：\n' +
        missingAgents.map((file) => `  - ${file}`).join('\n') +
        '\n请确认 .eureka/agents 含 Geass/Homura/GN-004 的 prompt.md 与 lelouch-a.md/schneizel-b.md 后再打包。'
    )
  }
  const okComponents =
    profile.id === 'windows'
      ? 'python/node/modules/public/llama/models/manifest/git/templates/vc_redist'
      : ['python', 'node', 'modules', 'public', 'llama', 'models', 'manifest', 'templates'].join('/') +
        (gitBundledRequired ? '/git' : '') +
        (vcRedistCfgForAssert ? '/vc_redist' : '')
  console.log(`runtime bundle 校验通过: ${okComponents}`)
  const total = runtimeSizeStats(RUNTIME_ROOT)
  console.log(`runtime bundle 总体积（暂存态）: ${total.files} files / ${(total.bytes / 1e6).toFixed(1)}MB`)
}

// ── stage(api) 契约（给平台适配者 / 其 Agent 用；契约正本 scripts/platforms/README.md）──────
// profile.stage 由 before-pack 以 stage(api) 调用；api 提供所有可复用 helper（无需适配者重复造轮子）。
// 键集合固定（selftest 断言 __stageApiKeys 与 createStageApi() 实返键一致）：
//   platformName          string           当前平台名
//   profile               object           本平台 profile（= platforms/<os>.js module.exports）
//   RUNTIME_ROOT          string           cherry-studio-v1.9/resources/runtime
//   REPO_ROOT             string           仓库根（eureka_agent）
//   ensureDir(dir)        void             mkdir -p
//   copyTree(src,dest,filter) void         递归复制（保留 node_modules 等符号链接语义）
//   rmrf(p)               void             递归删除（不存在即 no-op）
//   writeRuntimeManifest(platformName?)    生成 resources/runtime/manifest.json（profile 驱动）
//   assertRuntimeBundle(platformName?)     fail-loud 断言（shared.required + profile.required + 专门断言）
//   log(...args)          void             console.log 包装（统一日志出口）
const STAGE_API_KEYS = [
  'platformName',
  'profile',
  'RUNTIME_ROOT',
  'REPO_ROOT',
  'ensureDir',
  'copyTree',
  'rmrf',
  'writeRuntimeManifest',
  'assertRuntimeBundle',
  'log'
]

function createStageApi(platformName) {
  return {
    platformName,
    profile: resolvePlatformProfile(platformName),
    RUNTIME_ROOT,
    REPO_ROOT,
    ensureDir: runtimeEnsureDir,
    copyTree: runtimeCopyTree,
    rmrf: runtimeRmrf,
    writeRuntimeManifest: (name = platformName) => writeRuntimeManifest(name),
    assertRuntimeBundle: (name = platformName) => assertRuntimeBundle(name),
    log: (...args) => console.log(...args)
  }
}

function stageRuntimeBundle(platformName) {
  if (process.env.EUREKA_SKIP_RUNTIME_STAGE === '1') {
    console.warn(
      'runtime stage：EUREKA_SKIP_RUNTIME_STAGE=1 → 跳过暂存/校验（仅调试；跳过 ≠ 通过，安装包可能缺运行时）'
    )
    return
  }
  const adapter = platformAdapters.get(platformName)
  if (!adapter || !adapter.supported) {
    throw new Error(
      `runtime stage：${platformName} 尚未适配。缺：\n - ` + (adapter?.missing || ['未知平台']).join('\n - ') +
      '\n（可在 cherry-studio-v1.9/scripts/platforms/' + platformName + '.js 内实现 stage() 并置 supported:true；' +
      '仅调试时可 EUREKA_SKIP_RUNTIME_STAGE=1）'
    )
  }
  if (typeof adapter.stage === 'function') {
    adapter.stage(createStageApi(platformName))
    return
  }
  console.log('runtime stage：开始暂存 resources/runtime/**')
  // 可选/条件件目录先建空位，避免 extraResources 因目录缺失而报错；
  // 真正的必需性由 assertRuntimeBundle fail-loud 判定（如 bundled git）。
  runtimeEnsureDir(RUNTIME_ROOT)
  runtimeEnsureDir(path.join(RUNTIME_ROOT, 'bin'))
  runtimeEnsureDir(path.join(RUNTIME_ROOT, 'git'))
  stagePythonRuntime()
  stageRuntimeRootDeps()
  stageRuntimeModules()
  // P-31 B：在现有运行模块 staging 之后补只读模块镜像树（不改变 RUNTIME_MODULES/加载逻辑）
  stageRuntimeModuleMirror()
  stageRuntimePublic()
  stageRuntimeTemplates()
  stageRuntimeNode()
  stageRuntimeGit()
  stageRuntimeVcRedist()
  // 顺序：先 staged 全部素材 → 生成完整 manifest → 再断言（干净 checkout 无 manifest.json 也不 fail）
  writeRuntimeManifest(platformName)
  assertRuntimeBundle(platformName)
}

exports.stageRuntimeBundle = stageRuntimeBundle
exports.createStageApi = createStageApi
exports.__stageApiKeys = STAGE_API_KEYS
exports.writeRuntimeManifest = writeRuntimeManifest
exports.assertRuntimeBundle = assertRuntimeBundle
exports.stageRuntimeRootDeps = stageRuntimeRootDeps
exports.RUNTIME_ROOT_DEP_FILES = RUNTIME_ROOT_DEP_FILES
exports.runtimeModuleFilter = runtimeModuleFilter
exports.runtimeAssetFilter = runtimeAssetFilter
exports.RUNTIME_MODULES = RUNTIME_MODULES
exports.RUNTIME_STATIC_DATA_WHITELIST = RUNTIME_STATIC_DATA_WHITELIST
exports.MIRROR_MODULE_NAMES = MIRROR_MODULE_NAMES
exports.MIRROR_MIN_FILES = MIRROR_MIN_FILES
exports.mirrorMinFilesFor = mirrorMinFilesFor
exports.MIRROR_DIST_MODULES = MIRROR_DIST_MODULES
exports.analyzeModuleMirror = analyzeModuleMirror
exports.inspectStagedRuntimeModules = inspectStagedRuntimeModules
exports.analyzeRuntimeAssets = function analyzeRuntimeAssets() {
  function collect(rootDir) {
    let files = 0
    let bytes = 0
    const kept = []
    const stack = [rootDir]
    if (!fs.existsSync(rootDir)) return { files: 0, bytes: 0, kept }
    while (stack.length > 0) {
      const current = stack.pop()
      let entries
      try {
        entries = fs.readdirSync(current, { withFileTypes: true })
      } catch {
        continue
      }
      for (const entry of entries) {
        const full = path.join(current, entry.name)
        let lstat
        try {
          lstat = fs.lstatSync(full)
        } catch {
          continue
        }
        if (lstat.isSymbolicLink()) continue
        if (lstat.isDirectory()) {
          if (runtimeAssetFilter(full)) stack.push(full)
          continue
        }
        if (!lstat.isFile()) continue
        if (!runtimeAssetFilter(full)) continue
        files += 1
        bytes += lstat.size
        kept.push(path.relative(REPO_ROOT, full).replace(/\\/g, '/'))
      }
    }
    return { files, bytes, kept }
  }
  const publicInfo = collect(path.join(REPO_ROOT, 'public'))
  const templateSubdirs = {}
  let templateFiles = 0
  let templateBytes = 0
  const templateKept = []
  for (const sub of RUNTIME_TEMPLATE_DIRS) {
    const info = collect(path.join(REPO_ROOT, '.eureka', sub))
    templateSubdirs[sub] = { files: info.files, bytes: info.bytes }
    templateFiles += info.files
    templateBytes += info.bytes
    templateKept.push(...info.kept)
  }
  return {
    public: { files: publicInfo.files, bytes: publicInfo.bytes },
    templates: { files: templateFiles, bytes: templateBytes, subdirs: templateSubdirs },
    kept: { public: publicInfo.kept, templates: templateKept }
  }
}
exports.analyzeRuntimeStaging = function analyzeRuntimeStaging() {
  const modules = []
  let totalFiles = 0
  let totalBytes = 0
  for (const mod of RUNTIME_MODULES) {
    const modDir = path.join(REPO_ROOT, 'modules', mod)
    const keptFiles = []
    const stack = [modDir]
    if (fs.existsSync(modDir)) {
      while (stack.length > 0) {
        const current = stack.pop()
        const relCurrent = path.relative(REPO_ROOT, current).replace(/\\/g, '/')
        if (current !== modDir && !runtimeModuleFilter(current)) continue
        let entries
        try {
          entries = fs.readdirSync(current, { withFileTypes: true })
        } catch {
          continue
        }
        for (const entry of entries) {
          const full = path.join(current, entry.name)
          let lstat
          try {
            lstat = fs.lstatSync(full)
          } catch {
            continue
          }
          if (lstat.isSymbolicLink()) continue
          if (lstat.isDirectory()) {
            if (runtimeModuleFilter(full)) stack.push(full)
            continue
          }
          if (!lstat.isFile()) continue
          if (!runtimeModuleFilter(full)) continue
          keptFiles.push({ full, size: lstat.size })
        }
      }
    }
    const bytes = keptFiles.reduce((sum, item) => sum + item.size, 0)
    totalFiles += keptFiles.length
    totalBytes += bytes
    modules.push({ name: mod, files: keptFiles.length, bytes })
  }
  const whitelistStatus = [...RUNTIME_STATIC_DATA_WHITELIST].map((rel) => ({
    rel,
    existsInSource: fs.existsSync(path.join(REPO_ROOT, rel.split('/').join(path.sep)))
  }))
  return { modules, totalFiles, totalBytes, whitelistStatus }
}

exports.default = async function (context) {
  const arch = context.arch === Arch.arm64 ? 'arm64' : 'x64'
  const platformName = context.packager.platform.name
  const platform = platformToArch[platformName]

  // f43/F44-P：随包运行时暂存 + fail-loud（先于 eureka-tui / extraResources 处理）。
  stageRuntimeBundle(platformName)

  // 暂存目标平台 eureka-tui 二进制到 resources/eureka-tui/，随后由 electron-builder.yml 的
  // extraResources 落 process.resourcesPath/eureka-tui/（现代终端窗口运行体，不经 asar，可直接执行）。
  // 各平台须在目标 OS 各自 cargo build --release；跨机 Rust 交叉编译不在本任务范围。
  {
    const tuiExt = platformName === 'windows' ? '.exe' : ''
    const tuiSrc = path.join(
      __dirname,
      '..',
      '..',
      'modules',
      '模块16_TUI终端面',
      'target',
      'release',
      'eureka-tui' + tuiExt
    )
    if (!fs.existsSync(tuiSrc)) {
      throw new Error(
        `缺少目标平台 eureka-tui 二进制 ${tuiSrc}；须在目标 OS 于 modules/模块16_TUI终端面 ` +
          '执行 `cargo build --release` 后再打包（跨机 Rust 交叉编译不在本任务范围）'
      )
    }
    const tuiDestDir = path.join(__dirname, '..', 'resources', 'eureka-tui')
    fs.mkdirSync(tuiDestDir, { recursive: true })
    const tuiDest = path.join(tuiDestDir, 'eureka-tui' + tuiExt)
    fs.copyFileSync(tuiSrc, tuiDest)
    console.log(`Staged eureka-tui binary for ${platformName}: ${tuiSrc} -> ${tuiDest}`)
    if (process.env.EUREKA_SKIP_RUNTIME_STAGE !== '1') {
      writeRuntimeManifest(platformName)
    }
  }

  // fail-loud 守卫：目标平台 node-pty 原生件缺失 → 直接失败，避免产出终端不可用的安装包。
  // （人类终端 humanTerminalService 与现代 TUI 窗口均依赖 node-pty 原生件。）
  assertNodePtyNative(platformName, arch)

  // Download rtk binary for the target platform
  try {
    console.log(`Downloading rtk binary for ${platform}-${arch}...`)
    execSync(`node "${path.join(__dirname, 'download-rtk-binaries.js')}" ${platform} ${arch}`, { stdio: 'inherit' })
  } catch (error) {
    console.warn(`Warning: rtk binary download failed (non-fatal): ${error.message}`)
  }

  const downloadPackages = async () => {
    // Skip if target platform and architecture match current system
    if (platform === process.platform && arch === process.arch) {
      console.log(`Skipping install: target (${platform}/${arch}) matches current system`)
      return
    }

    console.log(`Installing packages for target platform=${platform} arch=${arch}...`)

    // Backup and modify pnpm-workspace.yaml to add target platform support
    const originalWorkspaceConfig = fs.readFileSync(workspaceConfigPath, 'utf-8')
    const workspaceConfig = parse(originalWorkspaceConfig)

    // Add target platform to supportedArchitectures.os
    if (!workspaceConfig.supportedArchitectures.os.includes(platform)) {
      workspaceConfig.supportedArchitectures.os.push(platform)
    }

    // Add target architecture to supportedArchitectures.cpu
    if (!workspaceConfig.supportedArchitectures.cpu.includes(arch)) {
      workspaceConfig.supportedArchitectures.cpu.push(arch)
    }

    const modifiedWorkspaceConfig = stringify(workspaceConfig)
    console.log('Modified workspace config:', modifiedWorkspaceConfig)
    fs.writeFileSync(workspaceConfigPath, modifiedWorkspaceConfig)

    try {
      execSync(`pnpm install`, { stdio: 'inherit' })
    } finally {
      // Restore original pnpm-workspace.yaml
      fs.writeFileSync(workspaceConfigPath, originalWorkspaceConfig)
    }
  }

  await downloadPackages()

  const excludePackages = async (packagesToExclude) => {
    // 从项目根目录的 electron-builder.yml 读取 files 配置，避免多次覆盖配置导致出错
    const electronBuilderConfigPath = path.join(__dirname, '..', 'electron-builder.yml')
    const electronBuilderConfig = parse(fs.readFileSync(electronBuilderConfigPath, 'utf-8'))
    let filters = electronBuilderConfig.files

    // add filters for other architectures (exclude them)
    filters.push(...packagesToExclude)

    context.packager.config.files[0].filter = filters
  }

  await excludePackages(getTargetPackageFilters({ platform, arch }))
}

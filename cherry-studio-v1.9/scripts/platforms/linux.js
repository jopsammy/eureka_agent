// Linux 平台 profile（2026-12-25 首次适配：supported:true）
//
// 契约正本见同目录 README.md。本文件是 Linux 适配者的独占写面。
//
// 本 profile 按「目标机（Ubuntu 22.04 / x86_64 / WSL2）实测」填写：
// - runtime.python：python-build-standalone CPython 3.13.18（linux-gnu install_only_stripped）
//   → python/bin/python3；sitePackages = python/lib/python3.13/site-packages；无 ._pth（pth:null）
// - runtime.node：node v24.11.1 linux-x64 → node/bin/node
// - runtime.git：required:false → 走系统 git（不随包 MinGit；Linux 无 MinGit）
// - runtime.llama：仅 cpu 后端随包（llama/cpu/llama-server）；cuda/vulkan 不在本适配范围
// - runtime.tui：eureka-tui（无扩展名）
// - runtime.installer：{} （无 vc_redist）
//
// 范围：仅 x86_64（amd64）。arm64（package.json 有 pack:linux:arm64）未适配——stage 里
//   当 process.arch !== 'x64' 直接 throw；要支持需先有 arm64 的 python/node/llama/模型与
//   node-pty prebuilds/linux-arm64，见 #39。
// 依赖关系：本 profile 的 stage 强校验 psutil/httpx/jsonschema/zstandard（运行时 kernel_guardian
//   POSIX 分支与 u0_kernel_adapter 需要）；与 PR #42（kernel_guardian POSIX default_port_scan）
//   配套——单独合 #41 而无 psutil 时，kernel_guardian 会 fail_loud('port_scan_unavailable')。
//
// stage(api)：把 Linux 运行时资产从 cherry-studio-v1.9/resources/vendor 与仓库树 staging 到
// RUNTIME_ROOT；顺序固定：先 staged 全部素材 → writeRuntimeManifest() → assertRuntimeBundle()。
// - 复用 before-pack.js 的过滤/断言 helper（require('../before-pack')）：runtimeModuleFilter /
//   runtimeAssetFilter / RUNTIME_MODULES / MIRROR_MODULE_NAMES。
// - 模块镜像树最小文件清单由 before-pack.js 的 mirrorMinFilesFor(profile) 按 profile 推导
//   （上游 2026-12-25 已平台化）：模块16 用 runtime.tui.bin、模块14 用 runtime.python.nativeSuffix。
//   本 profile 的 nativeSuffix = '.cpython-313-x86_64-linux-gnu.so'（Linux 上已 cargo 构建），
//   镜像清单自动按它推导 模块14 条目 —— 不需要在 stage 里改任何常量。
// 资产来源与校验值（评审口径要求；vendor 目录 .gitignore 不入库，按此可重现）：
//   python  3.13.18  ← python-build-standalone 20261215  cpython-3.13.18+20261215-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz
//                      URL https://github.com/astral-sh/python-build-standalone/releases/download/20261215/cpython-3.13.18%2B20261215-x86_64-unknown-linux-gnu-install_only_stripped.tar.gz
//                      sha256(archive)=ff74eb4cbfedf13968cb04545b4626bbcd1c05bf976f7dbaa625cb5143ef44b7
//                      sha256(python/bin/python3)=c8408e4906cc521fa62f2cf9f4ec3f180251027ed1afe76d7d6128bc9d4bf9b5
//   node    v24.11.1 ← node-v24.11.1-linux-x64.tar.xz（nodejs.org）
//                      sha256(node/bin/node)=5796fd9700e83170bc7ddfdf7f18858c794a9f91cb39dd6f9e95060b292f2563
//   llama   b13708   ← ggml-org/llama.cpp llama-b13708-bin-ubuntu-x64.tar.gz
//                      URL https://github.com/ggml-org/llama.cpp/releases/download/b13708/llama-b13708-bin-ubuntu-x64.tar.gz
//                      sha256(archive)=547db3d043ef0ceaebd7cd1712b47fdb7031659474bbc95c065efc0cba1a26b3
//                      sha256(llama/cpu/llama-server)=596937206e5811a481713858f03aee40727fde5b57c7c290eedbefcd1180330b
//   model   Qwen2.5-0.5B-Instruct-GGUF qwen2.5-0.5b-instruct-q3_k_m.gguf ← hf-mirror.com/Qwen/Qwen2.5-0.5B-Instruct-GGUF
//                      sha256=models/qwen2.5-0.5b-instruct-q3_k_m.gguf=590d2479d401db206fe12a4562294d2de6211e06338a6e34fbad64b32f1469d0
//   放置位置：cherry-studio-v1.9/resources/vendor/runtime/{python,node,llama,models}/（.gitignore 忽略、不入库）
//
const fs = require('fs')
const path = require('path')

/** 源目录相对 REPO_ROOT（vendor 只放「需额外下载」的资产；仓库树内已有的直接取）。 */
const VENDOR_PYTHON = 'cherry-studio-v1.9/resources/vendor/runtime/python'
const VENDOR_NODE = 'cherry-studio-v1.9/resources/vendor/runtime/node'
const VENDOR_LLAMA = 'cherry-studio-v1.9/resources/vendor/runtime/llama'
const VENDOR_MODEL = 'cherry-studio-v1.9/resources/vendor/runtime/models'

function existsOrThrow(p, hint) {
  if (!fs.existsSync(p)) {
    throw new Error(`runtime stage（linux）：缺少源 ${p}。${hint || ''}`)
  }
  return p
}

// 与 before-pack.js makeMirrorFilter 等价的排除段 / 文件模式（dist 镜像用）。
const DIST_EXCLUDED_DIRS = new Set([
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
function makeDistMirrorFilter(baseRoot) {
  const path = require('path')
  const fs = require('fs')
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
      if (DIST_EXCLUDED_DIRS.has(seg)) return false
    }
    if (!stat.isDirectory()) {
      if (/\.md$/i.test(base) || /\.map$/i.test(base)) return false
      if (/^test_.*\.py$/i.test(base) || /_test\.py$/i.test(base) || /^conftest\.py$/i.test(base)) return false
      if (/\.(test|spec)\.[^.]+$/i.test(base)) return false
      if (/\.(pyc|pyo|orig|log|tmp)$/i.test(base)) return false
    }
    return true
  }
}

/** 组装 stage(api)：只使用 api 提供的 helper（不直接触碰私有实现）。 */
function stage(api) {
  const beforePack = require('../before-pack')
  const {
    profile,
    RUNTIME_ROOT,
    REPO_ROOT,
    ensureDir,
    copyTree,
    rmrf,
    writeRuntimeManifest,
    assertRuntimeBundle,
    log
  } = api
  const rt = profile.runtime
  const runtimeMods = beforePack.RUNTIME_MODULES
  const mirrorNames = beforePack.MIRROR_MODULE_NAMES
  const moduleFilter = beforePack.runtimeModuleFilter
  const assetFilter = beforePack.runtimeAssetFilter

  // ── 0) 清场 + 建根 ──────────────────────────────────────────────────────────
  log('runtime stage（linux）：开始')
  rmrf(RUNTIME_ROOT)
  ensureDir(RUNTIME_ROOT)

  // ── 1) Python 运行时 ────────────────────────────────────────────────────────
  {
    const src = existsOrThrow(
      path.join(REPO_ROOT, VENDOR_PYTHON),
      '需 python-build-standalone（Linux x86_64，install_only）解压后的 python/ 树。'
    )
    const pyDir = path.join(RUNTIME_ROOT, rt.python.dir)
    copyTree(src, pyDir, (s) => !s.includes('__pycache__'))
    const pyBin = path.join(RUNTIME_ROOT, rt.python.bin)
    existsOrThrow(pyBin, 'python/bin/python3 必须在 python/ 树下（python-build-standalone 布局）。')
    fs.chmodSync(pyBin, 0o755)
    const sitePackages = path.join(RUNTIME_ROOT, rt.python.sitePackages)
    ensureDir(sitePackages)
    // site-packages 里需带 yaml/pydantic 等；缺失时直接失败（fail-loud，不产半包）。
    // 2026-12-29 评审（P0）：除 yaml / pydantic 外，运行时还要 psutil（kernel_guardian
    // 5 处 import、default_port_scan POSIX 分支）、httpx（u0_kernel_adapter 顶层 import）、
    // jsonschema / zstandard（校验器 / 压缩）。Windows 参考树（python-embed）有这四个；
    // Linux 的 vendor python 里也有，但旧清单只校验 9 条 yaml/pydantic → 缺 psutil 会静默过。
    const deps = [
      'yaml/__init__.py',
      'yaml/_yaml.cpython-313-x86_64-linux-gnu.so',
      '_yaml/__init__.py',
      'pydantic/__init__.py',
      'pydantic_core/__init__.py',
      'pydantic_core/_pydantic_core.cpython-313-x86_64-linux-gnu.so',
      'typing_inspection/__init__.py',
      'annotated_types/__init__.py',
      'typing_extensions.py',
      'psutil/__init__.py',
      'psutil/_psutil_linux.abi3.so',
      'httpx/__init__.py',
      'jsonschema/__init__.py',
      'zstandard/__init__.py',
      'zstandard/_cffi.cpython-313-x86_64-linux-gnu.so',
      'zstandard/backend_c.cpython-313-x86_64-linux-gnu.so'
    ]
    const missingDeps = deps.filter((rel) => !fs.existsSync(path.join(sitePackages, rel)))
    if (missingDeps.length > 0) {
      throw new Error(
        'runtime stage（linux）：随包 Python 三方依赖不完整（fail-loud）：\n' +
          missingDeps.map((r) => `  - python/${r}`).join('\n') +
          '\n需含 yaml / _yaml / pydantic_core / typing_inspection / annotated_types / typing_extensions / psutil / httpx / jsonschema / zstandard 的 Linux wheel。'
      )
    }
    // 启动前探针（评审建议）：真 import 一遍，避免「文件在但 import 链断」的静默半包。
    {
      const { spawnSync } = require('child_process')
      const probe = spawnSync(pyBin, ['-c', 'import yaml, pydantic, psutil, httpx, jsonschema, zstandard'], {
        encoding: 'utf8',
        timeout: 30000
      })
      if (probe.status !== 0) {
        throw new Error(
          `runtime stage（linux）：随包 python import 探针失败（rc=${probe.status}）：` +
            `${String(probe.stderr || probe.stdout || '').slice(0, 400)}`
        )
      }
    }
    log(`runtime stage（linux）：python 已暂存（site-packages 依赖 ${deps.length} 项齐全 + import 探针通过）`)
  }

  // ── 2) Node 运行时 ──────────────────────────────────────────────────────────
  {
    const src = existsOrThrow(
      path.join(REPO_ROOT, VENDOR_NODE),
      '需 node-v24.11.1-linux-x64.tar.xz 解压后的 node/ 树（含 bin/node）。'
    )
    const nodeDir = path.join(RUNTIME_ROOT, rt.node.dir)
    copyTree(src, nodeDir)
    const nodeBin = path.join(RUNTIME_ROOT, rt.node.bin)
    existsOrThrow(nodeBin, 'node/bin/node 必须在 node/ 树下。')
    fs.chmodSync(nodeBin, 0o755)
    log('runtime stage（linux）：node 已暂存')
  }

  // ── 3) 根级运行依赖（bridge_guardian.py）────────────────────────────────────
  {
    const src = existsOrThrow(path.join(REPO_ROOT, 'bridge_guardian.py'))
    fs.copyFileSync(src, path.join(RUNTIME_ROOT, 'bridge_guardian.py'))
    log('runtime stage（linux）：bridge_guardian.py 已暂存')
  }

  // ── 4) llama 运行时（只随包实际存在的 backend）──────────────────────────────
  {
    const llamaDir = path.join(RUNTIME_ROOT, 'llama')
    ensureDir(llamaDir)
    for (const backend of rt.llama.backends) {
      const srcBackend = path.join(REPO_ROOT, VENDOR_LLAMA, backend)
      const destBackend = path.join(llamaDir, backend)
      if (!fs.existsSync(srcBackend)) {
        throw new Error(
          `runtime stage（linux）：缺少 llama 后端 ${backend} 的源目录 ${srcBackend}。` +
            '若该后端不随包，请从 profile.runtime.llama.backends 移除并同步 required。'
        )
      }
      copyTree(srcBackend, destBackend)
      const binPath = path.join(destBackend, rt.llama.bin)
      existsOrThrow(binPath, `llama/${backend}/${rt.llama.bin} 必须存在。`)
      fs.chmodSync(binPath, 0o755)
    }
    log(`runtime stage（linux）：llama 已暂存（backends: ${rt.llama.backends.join(', ')}）`)
  }

  // ── 5) 模型 ─────────────────────────────────────────────────────────────────
  {
    const src = existsOrThrow(path.join(REPO_ROOT, VENDOR_MODEL, 'qwen2.5-0.5b-instruct-q3_k_m.gguf'))
    const destDir = path.join(RUNTIME_ROOT, 'models')
    ensureDir(destDir)
    fs.copyFileSync(src, path.join(destDir, 'qwen2.5-0.5b-instruct-q3_k_m.gguf'))
    const size = fs.statSync(path.join(destDir, 'qwen2.5-0.5b-instruct-q3_k_m.gguf')).size
    if (size !== 432041824) {
      throw new Error(`runtime stage（linux）：模型大小不符（期望 432041824，实际 ${size}）`)
    }
    log('runtime stage（linux）：模型已暂存（432041824 bytes）')
  }

  // ── 6) 运行时模块（非镜像：RUNTIME_MODULES，复用 before-pack 的 runtimeModuleFilter）──
  {
    const modRoot = path.join(RUNTIME_ROOT, 'modules')
    ensureDir(modRoot)
    for (const mod of runtimeMods) {
      const src = path.join(REPO_ROOT, 'modules', mod)
      existsOrThrow(src, `模块 ${mod} 不存在于仓库树。`)
      copyTree(src, path.join(modRoot, mod), moduleFilter)
    }
    log(`runtime stage（linux）：runtime 模块已暂存（${runtimeMods.length} 个）`)
  }

  // ── 7) 只读镜像树（其余模块的运行形态）──────────────────────────────────────
  {
    const modRoot = path.join(RUNTIME_ROOT, 'modules')
    for (const name of mirrorNames) {
      if (runtimeMods.includes(name)) continue
      const destMod = path.join(modRoot, name)
      const srcMod = path.join(REPO_ROOT, 'modules', name)
      if (name === '模块16_TUI终端面') {
        // 只有 eureka-tui 一个文件（Linux 形状，无 .exe）
        const tui = existsOrThrow(
          path.join(srcMod, 'target', 'release', 'eureka-tui'),
          '需在 Linux 上 cargo build --release 产出 eureka-tui。'
        )
        ensureDir(path.dirname(path.join(destMod, 'target', 'release', 'eureka-tui')))
        fs.copyFileSync(tui, path.join(destMod, 'target', 'release', 'eureka-tui'))
        fs.chmodSync(path.join(destMod, 'target', 'release', 'eureka-tui'), 0o755)
        continue
      }
      if (name === '模块4_契约与校验器') {
        // 只放 Py 文件（镜像形态）
        const dest = path.join(destMod)
        ensureDir(dest)
        for (const entry of fs.readdirSync(srcMod, { withFileTypes: true })) {
          if (!entry.isFile()) continue
          if (!entry.name.endsWith('.py')) continue
          // 与 before-pack.js 的 onlyPy / RUNTIME_EXCLUDED_FILE_PATTERNS 对齐：
          // 不把 test_u4.py / conftest.py / *_test.py 带进镜像。
          if (/^test_.*\.py$/i.test(entry.name) || /_test\.py$/i.test(entry.name) || /^conftest\.py$/i.test(entry.name)) {
            continue
          }
          fs.copyFileSync(path.join(srcMod, entry.name), path.join(dest, entry.name))
        }
        continue
      }
      if (['模块8_IDE协同面', '模块9_IDE监视宿主', '模块10_黑盒真相感知', '模块12_集群树可视化'].includes(name)) {
        const distSrc = existsOrThrow(path.join(srcMod, 'dist'), `需先在 modules/${name} 执行 pnpm build 产出 dist/。`)
        // 2026-12-29 评审：镜像过滤与 before-pack 的 makeMirrorFilter 对齐 ——
        // 排除 .md / .map 与排除段（node_modules / tests / test / __tests__ / evidence /
        // bench / oracles / snapshots / __pycache__ / .pytest_cache / _freeze / target / sandbox）。
        const distFilter = makeDistMirrorFilter(distSrc)
        copyTree(distSrc, path.join(destMod, 'dist'), distFilter)
        if (name === '模块9_IDE监视宿主') {
          // watcher-host 的 dist/host 也要（extraResources 同时消费）
          const hostSrc = path.join(srcMod, 'dist', 'host')
          if (fs.existsSync(hostSrc)) copyTree(hostSrc, path.join(destMod, 'dist', 'host'), distFilter)
        }
        continue
      }
      if (name === '模块11_品牌资产') {
        ensureDir(destMod)
        const files = ['icon.ico', 'icon.icns', 'tray_icon.png', 'tray_icon_dark.png', 'tray_icon_light.png']
        for (const f of files) {
          const s = path.join(srcMod, f)
          if (fs.existsSync(s)) fs.copyFileSync(s, path.join(destMod, f))
        }
        for (const dir of ['brand_assets', 'icons', 'fonts']) {
          const s = path.join(srcMod, dir)
          if (fs.existsSync(s)) copyTree(s, path.join(destMod, dir))
        }
        continue
      }
      if (name === '模块15_音景资产') {
        ensureDir(destMod)
        const assets = path.join(srcMod, 'assets')
        if (fs.existsSync(assets)) copyTree(assets, path.join(destMod, 'assets'))
        const mf = path.join(srcMod, 'manifest.json')
        if (fs.existsSync(mf)) fs.copyFileSync(mf, path.join(destMod, 'manifest.json'))
        continue
      }
      // 其余（模块13 已在 RUNTIME_MODULES；模块0/1/2/3/5/5p/6/7/17/i 亦在 RUNTIME_MODULES）
      log(`runtime stage（linux）：跳过未识别镜像模块 ${name}（应在 RUNTIME_MODULES 或显式处理）`)
    }
    log('runtime stage（linux）：模块镜像树已暂存')
  }

  // ── 8) public 契约 ──────────────────────────────────────────────────────────
  {
    const src = existsOrThrow(path.join(REPO_ROOT, 'public'))
    copyTree(src, path.join(RUNTIME_ROOT, 'public'), assetFilter)
    log('runtime stage（linux）：public 已暂存')
  }

  // ── 9) .eureka 模板（rules / skills / agents；排除开发侧打包 skill）────────
  {
    const tplRoot = path.join(RUNTIME_ROOT, 'templates', 'eureka')
    for (const sub of ['rules', 'skills', 'agents']) {
      copyTree(path.join(REPO_ROOT, '.eureka', sub), path.join(tplRoot, sub), assetFilter)
    }
    for (const sub of ['specs', 'config', 'documents']) ensureDir(path.join(tplRoot, sub))
    const forbidden = path.join(tplRoot, 'skills', 'X6-eureka-packaging-intent')
    if (fs.existsSync(forbidden)) {
      throw new Error(`runtime stage（linux）：templates/eureka 不得包含打包 skill：${forbidden}`)
    }
    log('runtime stage（linux）：templates/eureka 已暂存')
  }

  // ── 9c) node-pty 的 Electron ABI prebuild 补齐（Linux 打包态 TUI / 终端必需）──
  // 根因（2026-12-28 实测）：node-pty 的 lib/prebuild-file-path.js 在 Electron 下按
  //   prebuilds/<os>-<arch>/electron.abi<process.versions.modules>.node 找 prebuild；
  // 包内只自带 node.abi*.node（N-API，ABI 中立）→ 找不到就回落 ../build/Release/pty.node
  // （Linux 没这个文件）→ GUI 「新建 TUI」报 Cannot find module '../build/Release/pty.node'。
  // 修法：按本机 electron 的 modules ABI 复制一份 electron.abi<N>.node（内容取 node.abi*.node）。
  //   说明（2026-12-29 评审）：linux-x64 的 node.abi120..147 是同一份 N-API 二进制（sha256 相同，
  //   仅 abi111 不同）——「取最新」只是确定性取一个，不是 ABI 匹配；注释照实写。
  // 写入的是 node_modules 源（electron-builder 随后会把它打进 app.asar.unpacked）。
  // 2026-12-29 评审（P1 fail-closed）：探测失败 / 目录缺 / 无 abi 文件一律 throw（旧版只 log 跳过，
  // 下游 before-pack 的 assertNodePtyNative 只认 node.abi*.node，缺 electron.abi 的包照样绿）；
  // 目标 arch 非 x64 直接 throw（arm64 未适配，见 PR 描述 / #39）；重跑时先清旧 electron.abi*.node（幂等）。
  {
    if (process.arch !== 'x64') {
      throw new Error(
        `runtime stage（linux）：arm64 / ${process.arch} 未适配（本 profile 的 native 后缀与 electron ABI 补齐均为 x86_64）——见 PR 描述 / #39。`
      )
    }
    // REPO_ROOT = 仓库根；cherry-studio-v1.9/node_modules 是 App 依赖树（本文件在 cherry-studio-v1.9/scripts/platforms/）
    const appRoot = path.resolve(__dirname, '..', '..')
    const ptyPkg = path.join(appRoot, 'node_modules', '@homebridge', 'node-pty-prebuilt-multiarch')
    const prebuildDir = path.join(ptyPkg, 'prebuilds', 'linux-x64')
    if (!fs.existsSync(prebuildDir)) {
      throw new Error(`runtime stage（linux）：node-pty prebuilds 目录不存在：${prebuildDir}（先 pnpm install）`)
    }
    let electronAbi = null
    try {
      const { execFileSync } = require('child_process')
      const electronBin = require('electron')
      const out = execFileSync(String(electronBin), ['-e', 'process.stdout.write(String(process.versions.modules))'], {
        env: { ...process.env, ELECTRON_RUN_AS_NODE: '1' },
        encoding: 'utf8',
        timeout: 20000
      }).trim()
      if (/^[0-9]+$/.test(out)) electronAbi = out
    } catch (e) {
      throw new Error(
        `runtime stage（linux）：探测 electron ABI 失败（fail-closed，node-pty electron prebuild 不可省）：${e.message}`
      )
    }
    if (!electronAbi) {
      throw new Error('runtime stage（linux）：electron ABI 探测结果为空/非数字（fail-closed）')
    }
    const abiFiles = fs
      .readdirSync(prebuildDir)
      .filter((n) => /^node\.abi[0-9]+\.node$/.test(n))
    if (abiFiles.length === 0) {
      throw new Error(
        `runtime stage（linux）：${prebuildDir} 下没有 node.abi*.node（fail-closed，无法补 electron.abi${electronAbi}.node）`
      )
    }
    // 幂等：换 Electron 版本会留下旧 electron.abi*.node → 先清掉旧的再写当前 ABI 那份。
    for (const n of fs.readdirSync(prebuildDir)) {
      if (/^electron\.abi[0-9]+\.node$/.test(n)) {
        fs.unlinkSync(path.join(prebuildDir, n))
      }
    }
    const srcAbi = abiFiles.sort(
      (a, b) => parseInt(b.match(/[0-9]+/)[0], 10) - parseInt(a.match(/[0-9]+/)[0], 10)
    )[0]
    const target = path.join(prebuildDir, `electron.abi${electronAbi}.node`)
    fs.copyFileSync(path.join(prebuildDir, srcAbi), target)
    if (!fs.existsSync(target)) {
      throw new Error(`runtime stage（linux）：写 electron.abi${electronAbi}.node 失败：${target}`)
    }
    log(
      `runtime stage（linux）：node-pty electron prebuild 已补齐（${srcAbi} → electron.abi${electronAbi}.node；N-API 二进制 ABI 中立）`
    )
  }

  // ── 9d) HSG（星轨）默认快照种子 ─────────────────────────────────────────────
  // 根因（2026-12-28 实测）：ui/data/real_snapshot.json 被 .gitignore（modules/**/data/*）忽略，
  // 不在 git 里；Windows 包里是构建机本地生成后随包带的，Linux 打包时没有 → 打包态
  // `GET /api/summary`（默认 scope）返回 503 `real_snapshot.json missing or invalid`，
  // 前端 HsgEntry 收到非 200 判 unreachable → 星轨按钮显示「星轨页未启动：请运行 serve.py」。
  // 修法：stage 时用仓库里的 producer 现算一份（三语料 f701/legacy/h14 都在仓内），
  // 落到 runtime 模块目录的 ui/data/real_snapshot.json（serve.py 的 SNAPSHOT_TEMPLATE 候选）。
  {
    const modName = '模块13_Homura-s-gun锚点契约'
    const dataDir = path.join(RUNTIME_ROOT, 'modules', modName, 'ui', 'data')
    const seed = path.join(dataDir, 'real_snapshot.json')
    ensureDir(dataDir)
    if (fs.existsSync(seed)) {
      // 已在位也要核 schema（旧文件可能是坏/陈旧种子）
      let existing = null
      try {
        existing = JSON.parse(fs.readFileSync(seed, 'utf8'))
      } catch {
        existing = null
      }
      if (!existing || existing.schema !== 'hsg-real-snapshot/v3' || fs.statSync(seed).size === 0) {
        fs.unlinkSync(seed)
      } else {
        log('runtime stage（linux）：HSG 默认快照种子已在位（real_snapshot.json）')
      }
    }
    if (!fs.existsSync(seed)) {
      const producer = path.join(REPO_ROOT, 'modules', modName, 'ui', 'real_snapshot.py')
      const py = path.join(RUNTIME_ROOT, 'python', 'bin', 'python3')
      if (!fs.existsSync(producer)) {
        throw new Error(`runtime stage（linux）：缺少 HSG producer ${producer}`)
      }
      const { spawnSync } = require('child_process')
      const r = spawnSync(py, [producer, '--quiet', '--out', seed], {
        encoding: 'utf8',
        timeout: 180000,
        cwd: REPO_ROOT
      })
      if (r.status !== 0 || !fs.existsSync(seed)) {
        throw new Error(
          `runtime stage（linux）：HSG 默认快照生成失败（rc=${r.status}）: ${String(r.stdout || '').slice(0, 300)} ${String(r.stderr || '').slice(0, 300)}`
        )
      }
      // 2026-12-29 评审：断言非空 + schema（writer 写出的必须是 hsg-real-snapshot/v3）。
      let snapshot = null
      try {
        snapshot = JSON.parse(fs.readFileSync(seed, 'utf8'))
      } catch (e) {
        throw new Error(`runtime stage（linux）：HSG 默认快照不是合法 JSON：${e.message}`)
      }
      if (!snapshot || snapshot.schema !== 'hsg-real-snapshot/v3') {
        throw new Error(
          `runtime stage（linux）：HSG 默认快照 schema 不符（期望 hsg-real-snapshot/v3，实际 ${snapshot && snapshot.schema}）`
        )
      }
      log(`runtime stage（linux）：HSG 默认快照种子已生成（real_snapshot.json，${fs.statSync(seed).size} bytes）`)
    }
  }

  // ── 10) 固定顺序：写 manifest → 断言（fail-loud）─────────────────────────
  // 2026-12-29 评审：用 api.platformName（与 stage 的入参同源），不再硬编码 'linux'。
  const platformName = api.platformName || 'linux'
  writeRuntimeManifest(platformName)
  assertRuntimeBundle(platformName)
  log('runtime stage（linux）：完成（manifest + assertRuntimeBundle 通过）')
}

module.exports = {
  id: 'linux',
  supported: true,
  missing: [],
  manifestPlatform: 'linux-x64',
  runtime: {
    python: {
      dir: 'python',
      bin: 'python/bin/python3',
      sitePackages: 'python/lib/python3.13/site-packages',
      // 实测：Linux 上用 cargo build --release（pyo3 0.23）构建出 lib_cui_native.so，
      // 复制为 _cui_native.cpython-313-x86_64-linux-gnu.so（可被随包 python 3.13 导入：cui.native/1.0.0）。
      // mirrorMinFilesFor(profile) 用该值推导 模块14 镜像最小文件。
      nativeSuffix: '.cpython-313-x86_64-linux-gnu.so',
      pth: null
    },
    node: { dir: 'node', bin: 'node/bin/node' },
    git: { dir: 'git', bin: 'git/bin/git', required: false, extras: [] },
    llama: { backends: ['cpu'], bin: 'llama-server' },
    tui: { bin: 'eureka-tui' },
    installer: {}
  },
  // 与 windows.js 对齐：把随包 Python 依赖也列进 required（assertRuntimeBundle 单跑也能兜住）；
  // 2026-12-29 评审（P0）：补 psutil / httpx / jsonschema / zstandard。
  required: [
    ['python', 'python/bin/python3'],
    ['node', 'node/bin/node'],
    ['python yaml', 'python/lib/python3.13/site-packages/yaml/__init__.py'],
    ['python yaml native', 'python/lib/python3.13/site-packages/yaml/_yaml.cpython-313-x86_64-linux-gnu.so'],
    ['python _yaml', 'python/lib/python3.13/site-packages/_yaml/__init__.py'],
    ['python pydantic', 'python/lib/python3.13/site-packages/pydantic/__init__.py'],
    ['python pydantic_core', 'python/lib/python3.13/site-packages/pydantic_core/__init__.py'],
    [
      'python pydantic_core native',
      'python/lib/python3.13/site-packages/pydantic_core/_pydantic_core.cpython-313-x86_64-linux-gnu.so'
    ],
    ['python typing_inspection', 'python/lib/python3.13/site-packages/typing_inspection/__init__.py'],
    ['python annotated_types', 'python/lib/python3.13/site-packages/annotated_types/__init__.py'],
    ['python typing_extensions', 'python/lib/python3.13/site-packages/typing_extensions.py'],
    ['python psutil', 'python/lib/python3.13/site-packages/psutil/__init__.py'],
    ['python psutil native', 'python/lib/python3.13/site-packages/psutil/_psutil_linux.abi3.so'],
    ['python httpx', 'python/lib/python3.13/site-packages/httpx/__init__.py'],
    ['python jsonschema', 'python/lib/python3.13/site-packages/jsonschema/__init__.py'],
    ['python zstandard', 'python/lib/python3.13/site-packages/zstandard/__init__.py'],
    ['python zstandard native', 'python/lib/python3.13/site-packages/zstandard/_cffi.cpython-313-x86_64-linux-gnu.so'],
    ['llama/cpu', 'llama/cpu/llama-server'],
    [
      'modules/模块14 native so',
      'modules/模块14_崔判官系统/cui/native/_cui_native.cpython-313-x86_64-linux-gnu.so'
    ]
  ],
  stage
}

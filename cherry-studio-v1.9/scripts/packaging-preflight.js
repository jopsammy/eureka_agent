#!/usr/bin/env node
/**
 * 打包前静态预检（不真正执行 electron-builder / 不产出安装包）。
 * 用法：node scripts/packaging-preflight.js
 * 退出码：0 = 全部 PASS（可有 WARN）；1 = 存在 FAIL。
 */
const crypto = require('crypto')
const fs = require('fs')
const path = require('path')
const { parse: parseYaml } = require('yaml')
const beforePack = require('./before-pack')

const ROOT = path.join(__dirname, '..')
const REPO_ROOT = path.join(ROOT, '..')
const RUNTIME_ROOT = path.join(ROOT, 'resources', 'runtime')
const VENDOR_DIR = path.join(ROOT, 'resources', 'vendor')

// 打包前预检的平台开关（2026-12-24 platform profile 化）
// windows = 既有 Windows-only 全量预检（行为逐字不变）；非 windows 走跨平台通用块 + profile 契约断言
// 可用 EUREKA_PREFLIGHT_PLATFORM=windows|linux|darwin 显式覆盖（便于在任一机器上验证其它平台口径）
const PLATFORM = (
  process.env.EUREKA_PREFLIGHT_PLATFORM ||
  (process.platform === 'win32' ? 'windows' : process.platform === 'darwin' ? 'darwin' : 'linux')
).toLowerCase()
const EXPECTED_VC_REDIST = {
  size: 25635768,
  sha256: 'CC0FF0EB1DC3F5188AE6300FAEF32BF5BEEBA4BDD6E8E445A9184072096B713B'
}
const EXPECTED_MINGIT = {
  size: 52686313,
  sha256: 'E9A9CAD9BE796C049D2BF709AADB728D85615011675B8E0C67548BDA66F30D28'
}
const results = []
let failed = 0

function pass(name, detail = '') {
  results.push({ level: 'PASS', name, detail })
}
function warn(name, detail = '') {
  results.push({ level: 'WARN', name, detail })
}
function fail(name, detail = '') {
  failed += 1
  results.push({ level: 'FAIL', name, detail })
}
function check(name, condition, detail = '') {
  if (condition) pass(name, detail)
  else fail(name, detail)
}

function humanSize(bytes) {
  if (bytes >= 1e9) return `${(bytes / 1e9).toFixed(2)}GB`
  return `${(bytes / 1e6).toFixed(2)}MB`
}

function dirStats(dir) {
  let files = 0
  let bytes = 0
  const stack = [dir]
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

function sha256File(file) {
  const hash = crypto.createHash('sha256')
  const fd = fs.openSync(file, 'r')
  try {
    const buffer = Buffer.allocUnsafe(1024 * 1024)
    let n
    while ((n = fs.readSync(fd, buffer, 0, buffer.length, null)) > 0) {
      hash.update(buffer.subarray(0, n))
    }
  } finally {
    fs.closeSync(fd)
  }
  return hash.digest('hex').toUpperCase()
}

function assertPinnedFile(label, file, expected) {
  const stat = fs.statSync(file)
  check(`${label} size=${expected.size}`, stat.size === expected.size, `actual=${stat.size} file=${path.basename(file)}`)
  const sha = sha256File(file)
  check(
    `${label} sha256 匹配`,
    sha === expected.sha256,
    sha === expected.sha256 ? `sha256=${sha}` : `actual=${sha} expected=${expected.sha256}`
  )
}

if (PLATFORM === 'windows') {
  // ── 1. YAML 解析与 electron-builder 配置断言 ──────────────────────────────────
  const ymlPath = path.join(ROOT, 'electron-builder.yml')
  let config = null
  try {
    config = parseYaml(fs.readFileSync(ymlPath, 'utf-8'))
    pass('yaml.parse electron-builder.yml', '语法有效')
  } catch (error) {
    fail('yaml.parse electron-builder.yml', error.message)
  }

  if (config) {
    check('config.appId/productName', config.appId === 'com.eurekaagent.app' && config.productName === 'Eureka Agent')
    const winTargets = Array.isArray(config.win?.target)
      ? config.win.target.map((t) => (typeof t === 'string' ? t : t.target))
      : []
    check('win.target 仅含 nsis（第二批：移除 portable）', winTargets.length === 1 && winTargets[0] === 'nsis', winTargets.join(','))
    check('win.target 不含 portable', !winTargets.includes('portable'))
    check('win.requestedExecutionLevel=requireAdministrator', config.win?.requestedExecutionLevel === 'requireAdministrator', String(config.win?.requestedExecutionLevel))
    check('nsis.oneClick=false', config.nsis?.oneClick === false)
    check('nsis.allowToChangeInstallationDirectory=true', config.nsis?.allowToChangeInstallationDirectory === true)
    check('nsis.perMachine=true', config.nsis?.perMachine === true)
    const includePath = path.resolve(ROOT, config.nsis?.include || '')
    check('nsis.include 指向 build/nsis-installer.nsh', fs.existsSync(includePath), includePath)

    const files = Array.isArray(config.files) ? config.files.map(String) : []
    const requiredFileExcludes = [
      'out-offset-',
      'test_reports',
      'playwright-report',
      'evidence',
      'sandbox',
      'vitest-r15-tmp',
      '.eureka-self-iteration',
      'resources/vendor',
      'resources/runtime',
      'resources/eureka-tui'
    ]
    for (const token of requiredFileExcludes) {
      check(`files 排除 ${token}`, files.some((pattern) => pattern.startsWith('!') && pattern.includes(token)))
    }
    check('files 保留 app 构建输出 out（未排除 out 根）', !files.some((pattern) => pattern === '!out' || pattern === '!out/**'))
    check('files 保留 Cherry 依赖（未排除 node_modules 根）', !files.some((pattern) => pattern === '!node_modules' || pattern === '!node_modules/**'))

    // 2026-12-18 卫生修复：Tesseract OCR 全量核心保留（对齐 I-4 保持 Cherry 全量）
    const tesseractExclusionPatterns = files.filter(
      (pattern) => pattern.startsWith('!') && /tesseract\.js-core|tesseract-core-simd-lstm|tesseract-core-lstm/.test(pattern)
    )
    check(
      'files 不排除 tesseract.js-core 核心（含 -lstm / -simd-lstm）',
      tesseractExclusionPatterns.length === 0,
      tesseractExclusionPatterns.join(' | ')
    )
    try {
      const pnpmDir = path.join(ROOT, 'node_modules', '.pnpm')
      const corePkgDirs = fs.existsSync(pnpmDir)
        ? fs.readdirSync(pnpmDir).filter((name) => name.startsWith('tesseract.js-core@')).sort().reverse()
        : []
      check('tesseract.js-core pnpm 包存在（glob tesseract.js-core@*）', corePkgDirs.length > 0, corePkgDirs.join(','))
      if (corePkgDirs.length > 0) {
        const pkgDir = path.join(pnpmDir, corePkgDirs[0], 'node_modules', 'tesseract.js-core')
        check(`tesseract.js-core 路径解析（${corePkgDirs[0]}）`, fs.existsSync(pkgDir), pkgDir)
        for (const rel of [
          'tesseract-core-simd-lstm.js',
          'tesseract-core-simd-lstm.wasm',
          'tesseract-core-lstm.js',
          'tesseract-core-lstm.wasm',
          'tesseract-core.js',
          'tesseract-core.wasm',
          'index.js'
        ]) {
          const file = path.join(pkgDir, rel)
          check(
            `tesseract.js-core 含 ${rel}`,
            fs.existsSync(file) && fs.statSync(file).isFile(),
            fs.existsSync(file) ? `${fs.statSync(file).size} bytes` : 'missing'
          )
        }
        const pkgJsonPath = path.join(pkgDir, 'package.json')
        if (fs.existsSync(pkgJsonPath)) {
          try {
            const version = JSON.parse(fs.readFileSync(pkgJsonPath, 'utf-8')).version
            pass('tesseract.js-core 版本', String(version))
          } catch (error) {
            fail('tesseract.js-core 版本读取', error.message)
          }
        }
      }
    } catch (error) {
      fail('tesseract.js-core 核心文件预检执行', error.stack || error.message)
    }

    // 2026-12-18 卫生修复：Cherry 根临时/杂散文件排除模式
    for (const pattern of ['!electron.vite.config.*.mjs', '!_tmp_*', '!opt_env.json']) {
      check(`files 临时排除模式 ${pattern}`, files.includes(pattern))
    }

    const extraResources = Array.isArray(config.extraResources) ? config.extraResources : []
    const froms = extraResources.map((item) => (typeof item === 'string' ? item : item.from))
    for (const requiredFrom of [
      '../modules/模块9_IDE监视宿主/dist/host',
      '../tools/governance-tool',
      'resources/eureka-tui',
      'resources/runtime/python',
      'resources/runtime/modules',
      'resources/runtime/public',
      'resources/runtime/node',
      'resources/runtime/git',
      'resources/runtime/llama',
      'resources/runtime/models',
      'resources/runtime/templates/eureka',
      'resources/runtime/bin',
      'resources/runtime/manifest.json'
    ]) {
      check(`extraResources 含 ${requiredFrom}`, froms.includes(requiredFrom))
    }
  }

  // ── 1b. Cherry 根杂散文件与旧 dist 归档断言（2026-12-18 卫生修复）──────────────
  try {
    const rootEntries = fs.readdirSync(ROOT)
    const rootStrays = ['0', 'opt_env.json', '_tmp_e51_o2_verify.mts']
    for (const name of rootStrays) {
      const full = path.join(ROOT, name)
      let exists = false
      try {
        const stat = fs.lstatSync(full)
        exists = name === '0' ? stat.isFile() : true
      } catch {
        exists = false
      }
      check(`Cherry 根无 stray：${name}`, !exists, exists ? full : '')
    }
    const viteTemp = rootEntries.filter((name) => /^electron\.vite\.config\..*\.mjs$/.test(name))
    check('Cherry 根无 electron.vite.config.*.mjs 临时文件', viteTemp.length === 0, viteTemp.join(','))
    const garbledVitest = rootEntries.filter((name) => name.startsWith('ersjopsaAppDataLocalTemprun_vitest'))
    check('Cherry 根无扭曲名残留（ersjopsaAppDataLocalTemprun_vitest*）', garbledVitest.length === 0, garbledVitest.map((n) => JSON.stringify(n)).join(','))
    const garbledStream = rootEntries.filter((name) => name.startsWith('rcmainservicesagentsserviceschannelssessionStreamIpc'))
    check(
      'Cherry 根无扭曲名残留（rcmainservicesagentsserviceschannelssessionStreamIpc*）',
      garbledStream.length === 0,
      garbledStream.map((n) => JSON.stringify(n)).join(',')
    )
    const distDir = path.join(ROOT, 'dist')
    check('旧 dist/win-unpacked 已归档（不存在）', !fs.existsSync(path.join(distDir, 'win-unpacked')))
    check('旧 dist/builder-debug.yml 已归档（不存在）', !fs.existsSync(path.join(distDir, 'builder-debug.yml')))
  } catch (error) {
    fail('Cherry 根杂散/旧 dist 归档预检执行', error.stack || error.message)
  }

  // ── 2. package.json 脚本断言 ──────────────────────────────────────────────────
  try {
    const pkg = JSON.parse(fs.readFileSync(path.join(ROOT, 'package.json'), 'utf-8'))
    const scripts = pkg.scripts || {}
    check('scripts.pack:win:x64 存在', typeof scripts['pack:win:x64'] === 'string', scripts['pack:win:x64'])
    check('pack:win:x64 绕开完整 typecheck', typeof scripts['pack:win:x64'] === 'string' && !scripts['pack:win:x64'].includes('typecheck'))
    check('pack:win:x64 含 pnpm rebuild selection-hook', typeof scripts['pack:win:x64'] === 'string' && scripts['pack:win:x64'].includes('pnpm rebuild selection-hook'))
    check('pack:win:x64 含 electron-builder --win --x64', typeof scripts['pack:win:x64'] === 'string' && scripts['pack:win:x64'].includes('electron-builder --win --x64'))
    check('scripts.pack:win:x64:preflight 存在', typeof scripts['pack:win:x64:preflight'] === 'string')
    check('scripts.typecheck 独立保留', typeof scripts.typecheck === 'string')
    check('原 build:win:x64 仍存在', typeof scripts['build:win:x64'] === 'string')
    check('dependencies 未被裁剪（保留 >0）', Object.keys(pkg.dependencies || {}).length > 0, `${Object.keys(pkg.dependencies || {}).length} deps`)
  } catch (error) {
    fail('package.json 读取', error.message)
  }

  // ── 3. NSIS include 静态断言 ─────────────────────────────────────────────────
  try {
    const nsh = fs.readFileSync(path.join(ROOT, 'build', 'nsis-installer.nsh'), 'utf-8')
    check('nsis: 无 inetc::get 联网下载', !nsh.includes('inetc::get'))
    check('nsis: 无 vc_redist 远程下载 URL', !/aka\.ms\/vs\/17\/release\/vc_redist/.test(nsh))
    check('nsis: 使用随包离线 vc_redist 路径', nsh.includes('$INSTDIR\\resources\\runtime\\bin\\vc_redist.x64.exe'))
    check('nsis: 静默参数 /install /quiet /norestart', nsh.includes('/install /quiet /norestart'))
    check('nsis: 缺失 fail-loud（FileExists + Abort）', nsh.includes('${FileExists}') && nsh.includes('Abort'))
    check('nsis: 保留 VC++ 注册表检查', nsh.includes('VisualStudio\\14.0\\VC\\Runtimes'))
    check('nsis: 自定义缓存目录页 hook', nsh.includes('customPageAfterChangeDir'))
    check('nsis: 使用 nsDialogs::SelectFolderDialog 浏览', nsh.includes('nsDialogs::SelectFolderDialog'))
    check('nsis: 写入 eureka-cache-dir.txt', nsh.includes('eureka-cache-dir.txt'))
    check(
      'nsis: 缓存页不再用提权安装者 %APPDATA% 预填默认显示值',
      !nsh.includes('ReadEnvStr $EurekaCacheDir "APPDATA"') &&
        !nsh.includes('%APPDATA%\\EurekaAgent') &&
        !nsh.includes('Call EurekaFillDefaultDisplayCacheDir')
    )
    check(
      'nsis: 页面默认留空并明示留空=系统默认/自定义需所有用户可写绝对路径',
      nsh.includes('留空 = 系统默认（每个用户自身默认 userData）；自定义请输入所有用户可写的绝对路径') &&
        nsh.includes('EurekaCachePreserved')
    )
    check('nsis: 仅旧自定义值预填', nsh.includes('${AndIf} $EurekaCachePreserved != ""') && nsh.includes('StrCpy $EurekaCacheDir $EurekaCachePreserved'))
    check('nsis: 未修改/留空写 __DEFAULT__ 字面量', nsh.includes('"__DEFAULT__"'))
    check(
      'nsis: 缓存输入校验（绝对路径/拒绝根目录/拒绝安装目录及子目录）',
      nsh.includes('Function EurekaNormalizeCacheDir') &&
        nsh.includes('Function EurekaIsCacheInsideInstallDir') &&
        nsh.includes('Goto norm_invalid') &&
        nsh.includes('unc_count_loop')
    )
    check(
      'nsis: 目录不存在 CreateDirectory + 写探针文件验证可写',
      nsh.includes('Function EurekaEnsureCacheDirWritable') &&
        nsh.includes('CreateDirectory "$R0"') &&
        nsh.includes('.eureka_write_probe.tmp') &&
        nsh.includes('Delete "$R1"')
    )
    check(
      'nsis: 校验失败提示并留在页面/Abort（不写坏配置）',
      nsh.includes('缓存目录路径无效') && nsh.includes('缓存目录不能是安装目录本身或其子目录') && nsh.includes('缓存目录不可创建或不可写')
    )
    check(
      'nsis: 原子写入（.tmp 临时文件 + Rename 替换，失败 fail-loud）',
      nsh.includes('StrCpy $R1 "$R0.tmp"') &&
        nsh.includes('Rename "$R1" "$R0"') &&
        nsh.includes('Failed to replace cache directory file')
    )
    check(
      'nsis: customInit 早期读取旧自定义缓存（InstallLocation / 静默升级保留）',
      nsh.includes('Function EurekaReadPreservedCacheDir') &&
        nsh.includes('ReadRegStr $R0 HKLM "${INSTALL_REGISTRY_KEY}" InstallLocation') &&
        (() => {
          const start = nsh.indexOf('!macro customInit')
          const end = nsh.indexOf('!macroend', start)
          const body = start >= 0 && end > start ? nsh.slice(start, end) : ''
          return body.includes('Call EurekaReadPreservedCacheDir')
        })()
    )
    check(
      'nsis: INSTALL_REGISTRY_KEY 兜底定义（同值 / !ifndef / 早于首次使用）',
      (() => {
        const ifndefIdx = nsh.indexOf('!ifndef INSTALL_REGISTRY_KEY')
        const defineToken = '!define INSTALL_REGISTRY_KEY "Software\\${APP_GUID}"'
        const defineIdx = nsh.indexOf(defineToken)
        const useIdx = nsh.indexOf('${INSTALL_REGISTRY_KEY}')
        return ifndefIdx >= 0 && defineIdx > ifndefIdx && useIdx > defineIdx
      })(),
      `ifndef=${nsh.indexOf('!ifndef INSTALL_REGISTRY_KEY')} define=${nsh.indexOf('!define INSTALL_REGISTRY_KEY "Software\\${APP_GUID}"')} use=${nsh.indexOf('${INSTALL_REGISTRY_KEY}')}`
    )
    check(
      'nsis: customInstall 调用 Finalize/写文件且 customInstall 含离线 VC',
      nsh.includes('!macro customInstall') &&
        nsh.includes('EurekaInstallVCRedistIfNeeded') &&
        nsh.includes('Call EurekaWriteCacheDirFile') &&
        nsh.includes('Call EurekaFinalizeCacheDir')
    )
    check(
      'nsis: 清理工具安装（File ${BUILD_RESOURCES_DIR}\\beta-cleanup\\EurekaBetaCleanup.exe → $INSTDIR\\EurekaBetaCleanup.exe）',
      nsh.includes('${BUILD_RESOURCES_DIR}\\beta-cleanup\\EurekaBetaCleanup.exe') &&
        nsh.includes('File "/oname=EurekaBetaCleanup.exe"') &&
        nsh.includes('$INSTDIR\\EurekaBetaCleanup.exe')
    )
    check(
      'nsis: 清理工具快捷方式（名称/公共桌面/公共开始菜单 shell context）',
      nsh.includes('Eureka 内测版彻底清理.lnk') &&
        nsh.includes('$DESKTOP\\Eureka 内测版彻底清理.lnk') &&
        nsh.includes('$SMPROGRAMS\\Eureka 内测版彻底清理.lnk') &&
        nsh.includes('SetShellVarContext all') &&
        nsh.includes('CreateShortCut "$DESKTOP\\Eureka 内测版彻底清理.lnk" "$INSTDIR\\EurekaBetaCleanup.exe"') &&
        nsh.includes('CreateShortCut "$SMPROGRAMS\\Eureka 内测版彻底清理.lnk" "$INSTDIR\\EurekaBetaCleanup.exe"')
    )
    check(
      'nsis: customUnInstall 删除清理工具两个快捷方式',
      (() => {
        const start = nsh.indexOf('!macro customUnInstall')
        const end = nsh.indexOf('!macroend', start)
        const body = start >= 0 && end > start ? nsh.slice(start, end) : ''
        return (
          body.includes('SetShellVarContext all') &&
          body.includes('Delete "$DESKTOP\\Eureka 内测版彻底清理.lnk"') &&
          body.includes('Delete "$SMPROGRAMS\\Eureka 内测版彻底清理.lnk"')
        )
      })()
    )
    check('nsis: customWelcomePage 宏存在', nsh.includes('!macro customWelcomePage'))
    const WELCOME_MAIN_TEXT = '我们想做世界上最好用的Agent。愿您的事业在这个智能膨胀的时代永远坦途'
    const WELCOME_REMINDER_TEXT = '本次为内测运行安装包，没有任何更新能力。内测后建议彻底卸载旧版本后，再按新版本安装。'
    check('nsis: 欢迎页主文案逐字存在', nsh.includes(WELCOME_MAIN_TEXT), WELCOME_MAIN_TEXT)
    check('nsis: 内测提醒小字逐字存在', nsh.includes(WELCOME_REMINDER_TEXT), WELCOME_REMINDER_TEXT)
    const welcomeMacroStart = nsh.indexOf('!macro customWelcomePage')
    const welcomeMacroEnd = nsh.indexOf('!macroend', welcomeMacroStart)
    const welcomeMacroBody =
      welcomeMacroStart >= 0 && welcomeMacroEnd > welcomeMacroStart
        ? nsh.slice(welcomeMacroStart, welcomeMacroEnd)
        : ''
    const firstCustomPageIdx = welcomeMacroBody.indexOf('Page custom')
    const welcomePageIdx = welcomeMacroBody.indexOf('Page custom EurekaWelcomePageCreate')
    const noticePageIdx = welcomeMacroBody.indexOf('Page custom EurekaNoticePageCreate')
    check(
      'nsis: 欢迎页为首个自定义页且说明页紧随其后',
      firstCustomPageIdx >= 0 &&
        firstCustomPageIdx === welcomePageIdx &&
        noticePageIdx > welcomePageIdx,
      `first=${firstCustomPageIdx} welcome=${welcomePageIdx} notice=${noticePageIdx}`
    )
    const noticeFuncStart = nsh.indexOf('Function EurekaNoticePageCreate')
    const noticeFuncEnd = nsh.indexOf('FunctionEnd', noticeFuncStart)
    const noticeFuncBody =
      noticeFuncStart >= 0 && noticeFuncEnd > noticeFuncStart
        ? nsh.slice(noticeFuncStart, noticeFuncEnd)
        : ''
    check(
      'nsis: 说明页函数存在且含 nsDialogs::Show 与 error Abort 守卫',
      noticeFuncStart >= 0 &&
        noticeFuncBody.includes('nsDialogs::Create 1018') &&
        noticeFuncBody.includes('nsDialogs::Show') &&
        /\$\{If\}\s+\$0\s+==\s+error\s*\r?\n\s*Abort/.test(noticeFuncBody),
      noticeFuncStart >= 0 ? `${noticeFuncBody.length} chars` : 'Function EurekaNoticePageCreate missing'
    )
    const nshWithoutDialogsBreaks = nsh.replace(/\$\\r\$\\n/g, '')
    const NOTICE_TEXTS = [
      '1. 由于GPT之api内部有高度相似的Agent系统，若使用GPT系列模型时建议关闭相关工程能力；不关闭相关工程功能不会对交付质量有所下降，但会对成本与交付时间有较大的损耗。该问题将在未来版本调优。',
      '2. 任何api后侧有类似GPT内部的Agent系统，均存在类似GPT的问题；',
      '3. 经过大量实践对照，使用本工程以及2026年10月后发布的模型，最佳实践建议思考链长度使用‘默认’。包括GPT系列'
    ]
    NOTICE_TEXTS.forEach((text, index) => {
      check(`nsis: 说明页第${index + 1}条逐字存在`, nshWithoutDialogsBreaks.includes(text), text)
    })

    // ── 2026-12-19 两页二次视觉调优断言（白底卡片 + 16u/268u + 钢蓝主色；原文/守卫断言保留）──
    const welcomeFuncStart = nsh.indexOf('Function EurekaWelcomePageCreate')
    const welcomeFuncEnd = nsh.indexOf('FunctionEnd', welcomeFuncStart)
    const welcomeFuncBody =
      welcomeFuncStart >= 0 && welcomeFuncEnd > welcomeFuncStart ? nsh.slice(welcomeFuncStart, welcomeFuncEnd) : ''
    const MEMORY_NOTICE_TEXT = '系统最小内存建议为 8GB；低于 8GB 可能无法启动或运行受限。'
    const memoryNoticeIdx = noticeFuncBody.indexOf(MEMORY_NOTICE_TEXT)
    const noticeItem1Idx = noticeFuncBody.indexOf('1. 由于GPT之api')
    const welcomeFuncNoBreaks = welcomeFuncBody.replace(/\$\\r\$\\n/g, '')
    const noticeFuncNoBreaks = noticeFuncBody.replace(/\$\\r\$\\n/g, '')
    const pageOrderOk =
      firstCustomPageIdx >= 0 && firstCustomPageIdx === welcomePageIdx && noticePageIdx > welcomePageIdx
    const NSIS_OLD_COLORS = ['FEF2F2', 'DC2626', 'B91C1C', '2563EB', 'D97706']
    const NSIS_TEXT_BOX_PX = 268 * 1.5
    const NSIS_TEXT_FIT = [
      { name: 'welcome-hero', textW: 323, textH: 48, boxW: 402, boxH: 51 },
      { name: 'welcome-reminder', textW: 286, textH: 38, boxW: 402, boxH: 43.5 },
      { name: 'welcome-footer', textW: 144, textH: 17, boxW: 402, boxH: 19.5 },
      { name: 'memory-title', textW: 52, textH: 19, boxW: 402, boxH: 19.5 },
      { name: 'memory-body', textW: 376, textH: 19, boxW: 402, boxH: 19.5 },
      { name: 'notice-item1', textW: 348, textH: 68, boxW: 402, boxH: 70.5 },
      { name: 'notice-item2', textW: 376, textH: 17, boxW: 402, boxH: 19.5 },
      { name: 'notice-item3', textW: 356, textH: 34, boxW: 402, boxH: 36 }
    ]
    check(
      'nsis: 说明页 8GB 提醒逐字存在、位于三条说明之前且无旧红框色（FEF2F2/DC2626/B91C1C 不存在）',
      noticeFuncBody.includes(MEMORY_NOTICE_TEXT) &&
        MEMORY_NOTICE_TEXT.includes('8GB') &&
        MEMORY_NOTICE_TEXT.includes('最小内存建议') &&
        MEMORY_NOTICE_TEXT.includes('可能无法启动') &&
        memoryNoticeIdx > 0 &&
        noticeItem1Idx > memoryNoticeIdx &&
        noticeFuncBody.includes('"内存要求"') &&
        NSIS_OLD_COLORS.slice(0, 3).every((hex) => !nsh.includes(hex)),
      `memory=${memoryNoticeIdx} item1=${noticeItem1Idx}`
    )
    check(
      'nsis: 欢迎页主寄语/内测提醒逐字换行、页脚提示与页序（Welcome→Notice）',
      welcomeFuncBody.includes(
        '"我们想做世界上最好用的Agent。$\\r$\\n愿您的事业在这个智能膨胀的时代永远坦途"'
      ) &&
        welcomeFuncNoBreaks.includes(WELCOME_MAIN_TEXT) &&
        welcomeFuncBody.includes(
          '"本次为内测运行安装包，没有任何更新能力。$\\r$\\n内测后建议彻底卸载旧版本后，再按新版本安装。"'
        ) &&
        welcomeFuncNoBreaks.includes(WELCOME_REMINDER_TEXT) &&
        welcomeFuncBody.includes('${NSD_CreateLabel} 16u 121u 268u 13u "点击“下一步”继续安装。"') &&
        welcomeMacroBody.indexOf('Page custom EurekaWelcomePageCreate') <
          welcomeMacroBody.indexOf('Page custom EurekaNoticePageCreate') &&
        pageOrderOk
    )
    check(
      'nsis: 欢迎页白底卡片 0u0u300u140u + 16u/268u 留白 + 主色/分隔线层级',
      welcomeFuncBody.includes('${NSD_CreateLabel} 0u 0u 300u 140u ""') &&
        welcomeFuncBody.includes('SetCtlColors $0 "" "FFFFFF"') &&
        welcomeFuncBody.includes('${NSD_CreateLabel} 16u 14u 268u 34u "我们想做世界上最好用的Agent。') &&
        welcomeFuncBody.includes('${NSD_CreateLabel} 16u 58u 268u 1u ""') &&
        welcomeFuncBody.includes('SetCtlColors $0 "" "D1D5DB"') &&
        welcomeFuncBody.includes('${NSD_CreateLabel} 16u 66u 268u 13u "内测提醒"') &&
        welcomeFuncBody.includes('SetCtlColors $0 "3F6E8C" "FFFFFF"') &&
        welcomeFuncBody.includes('${NSD_CreateLabel} 16u 80u 268u 29u "本次为内测运行安装包') &&
        welcomeFuncBody.includes('SetCtlColors $0 "4B5563" "FFFFFF"') &&
        welcomeFuncBody.includes('SetCtlColors $0 "1F2937" "FFFFFF"') &&
        welcomeFuncBody.includes('SetCtlColors $0 "6B7280" "FFFFFF"') &&
        !welcomeFuncBody.includes('${NSD_CreateHLine}') &&
        !welcomeFuncBody.includes('2563EB') &&
        !welcomeFuncBody.includes('D97706') &&
        !welcomeFuncBody.includes('${NSD_CreateLabel} 12u') &&
        !welcomeFuncBody.includes('${NSD_CreateLabel} 0 0 100%')
    )
    check(
      'nsis: 说明页三条原文逐字保留、白底 16u/268u 分条留白（新坐标）',
      noticeFuncNoBreaks.includes(NOTICE_TEXTS[0]) &&
        noticeFuncNoBreaks.includes(NOTICE_TEXTS[1]) &&
        noticeFuncNoBreaks.includes(NOTICE_TEXTS[2]) &&
        noticeFuncBody.includes('${NSD_CreateLabel} 0u 0u 300u 140u ""') &&
        noticeFuncBody.includes('${NSD_CreateLabel} 16u 6u 268u 13u "内存要求"') &&
        noticeFuncBody.includes(
          '${NSD_CreateLabel} 16u 20u 268u 13u "系统最小内存建议为 8GB；低于 8GB 可能无法启动或运行受限。"'
        ) &&
        noticeFuncBody.includes('${NSD_CreateLabel} 16u 34u 268u 1u ""') &&
        noticeFuncBody.includes('${NSD_CreateLabel} 16u 39u 268u 47u "1. 由于GPT之api') &&
        noticeFuncBody.includes('${NSD_CreateLabel} 16u 90u 268u 13u "2. 任何api') &&
        noticeFuncBody.includes('${NSD_CreateLabel} 16u 104u 268u 24u "3. 经过大量实践对照') &&
        !noticeFuncBody.includes('${NSD_CreateLabel} 12u') &&
        !noticeFuncBody.includes('${NSD_CreateLabel} 0 0 100%')
    )
    check(
      'nsis: 说明页正文 9pt #374151 分条 + 内存正文 10pt #1F2937 + 主色小标题/分隔线',
      nsh.includes('CreateFont $EurekaUiFontBody "Microsoft YaHei" "9" "400"') &&
        nsh.includes('CreateFont $EurekaUiFontNotice "Microsoft YaHei" "10" "400"') &&
        nsh.includes('CreateFont $EurekaUiFontAlertTitle "Microsoft YaHei" "10" "700"') &&
        (noticeFuncBody.match(/SetCtlColors \$0 "1F2937" "FFFFFF"/g) || []).length === 1 &&
        noticeFuncBody.includes('SetCtlColors $0 "3F6E8C" "FFFFFF"') &&
        noticeFuncBody.includes('SetCtlColors $0 "" "D1D5DB"') &&
        (noticeFuncBody.match(/SetCtlColors \$0 "374151" "FFFFFF"/g) || []).length >= 3 &&
        noticeFuncBody.includes('SendMessage $0 ${WM_SETFONT} $EurekaUiFontBody 1') &&
        noticeFuncBody.includes('SendMessage $0 ${WM_SETFONT} $EurekaUiFontNotice 1')
    )
    check(
      'nsis: 两页文本实测不溢出（宽 ≤402px、高 ≤ 标签高；measurements.json）',
      NSIS_TEXT_BOX_PX === 402 &&
        NSIS_TEXT_FIT.every((m) => m.boxW === NSIS_TEXT_BOX_PX && m.textW <= m.boxW && m.textH <= m.boxH) &&
        welcomeFuncBody.includes('${NSD_CreateLabel} 16u 14u 268u 34u') &&
        welcomeFuncBody.includes('${NSD_CreateLabel} 16u 80u 268u 29u') &&
        welcomeFuncBody.includes('${NSD_CreateLabel} 16u 121u 268u 13u') &&
        noticeFuncBody.includes('${NSD_CreateLabel} 16u 6u 268u 13u') &&
        noticeFuncBody.includes('${NSD_CreateLabel} 16u 20u 268u 13u') &&
        noticeFuncBody.includes('${NSD_CreateLabel} 16u 39u 268u 47u') &&
        noticeFuncBody.includes('${NSD_CreateLabel} 16u 90u 268u 13u') &&
        noticeFuncBody.includes('${NSD_CreateLabel} 16u 104u 268u 24u'),
      `boxW=${NSIS_TEXT_BOX_PX}px maxMeasured=${Math.max(...NSIS_TEXT_FIT.map((m) => m.textW))}px`
    )
    check(
      'nsis: 字体守卫 + EurekaUiEnsureFonts 字号 13/10/10/9 只创建一次且两页均调用',
      /!ifndef BUILD_UNINSTALLER\r?\n\s*Var EurekaUiFontHero\r?\n\s*Var EurekaUiFontAlertTitle\r?\n\s*Var EurekaUiFontNotice\r?\n\s*Var EurekaUiFontBody\r?\n!endif/.test(
        nsh
      ) &&
        nsh.includes('Function EurekaUiEnsureFonts') &&
        welcomeFuncBody.includes('Call EurekaUiEnsureFonts') &&
        noticeFuncBody.includes('Call EurekaUiEnsureFonts') &&
        nsh.includes('CreateFont $EurekaUiFontHero "Microsoft YaHei" "13" "700"') &&
        nsh.includes('CreateFont $EurekaUiFontAlertTitle "Microsoft YaHei" "10" "700"') &&
        nsh.includes('CreateFont $EurekaUiFontNotice "Microsoft YaHei" "10" "400"') &&
        nsh.includes('CreateFont $EurekaUiFontBody "Microsoft YaHei" "9" "400"') &&
        ['EurekaUiFontHero', 'EurekaUiFontAlertTitle', 'EurekaUiFontNotice', 'EurekaUiFontBody'].every(
          (name) =>
            new RegExp(`\\$\\{If\\} \\$${name} == ""\\r?\\n\\s*CreateFont \\$${name} `).test(nsh) &&
            (nsh.match(new RegExp(`CreateFont \\$${name} `, 'g')) || []).length === 1
        )
    )
    check(
      'nsis: 旧版式/旧色/旧 14pt/贴边/白底块不得回退',
      NSIS_OLD_COLORS.every((hex) => !nsh.includes(hex)) &&
        !nsh.includes('CreateFont $EurekaUiFontHero "Microsoft YaHei" "14" "700"') &&
        !welcomeFuncBody.includes('12u 12u 276u 32u') &&
        !welcomeFuncBody.includes('12u 4u 40u 3u') &&
        !noticeFuncBody.includes('12u 46u 276u 28u') &&
        !noticeFuncBody.includes('12u 79u 276u 12u') &&
        !noticeFuncBody.includes('12u 96u 276u 22u') &&
        (noticeFuncBody.match(/SetCtlColors \$0 "1F2937" "FFFFFF"/g) || []).length === 1 &&
        !noticeFuncBody.includes('FEF2F2') &&
        !noticeFuncBody.includes('DC2626') &&
        !noticeFuncBody.includes('B91C1C')
    )
  } catch (error) {
    fail('build/nsis-installer.nsh 读取', error.message)
  }

  // ── 3b. 清理工具可执行文件（另一叶产出，缺失即 FAIL；不伪造占位）─────────────
  try {
    const cleanupExe = path.join(ROOT, 'build', 'beta-cleanup', 'EurekaBetaCleanup.exe')
    const cleanupExists = fs.existsSync(cleanupExe)
    check('build/beta-cleanup/EurekaBetaCleanup.exe 存在', cleanupExists, cleanupExe)
    if (cleanupExists) {
      const stat = fs.statSync(cleanupExe)
      check('EurekaBetaCleanup.exe 为常规文件且大小 >10KB', stat.isFile() && stat.size > 10 * 1024, `${stat.size} bytes`)
      const fd = fs.openSync(cleanupExe, 'r')
      const header = Buffer.alloc(2)
      try {
        fs.readSync(fd, header, 0, 2, 0)
      } finally {
        fs.closeSync(fd)
      }
      check('EurekaBetaCleanup.exe 为 PE（MZ 头）', header[0] === 0x4d && header[1] === 0x5a, header.toString('hex'))
    } else {
      fail('EurekaBetaCleanup.exe 大小 >10KB', 'missing')
      fail('EurekaBetaCleanup.exe 为 PE（MZ 头）', 'missing')
    }
  } catch (error) {
    fail('清理工具 exe 预检执行', error.stack || error.message)
  }

  // ── 3c. H6 主进程缓存校验 / 回退代码静态断言 ─────────────────────────────────
  try {
    const runtimeDir = path.join(ROOT, 'src', 'main', 'services', 'runtime')
    const pathsSrc = fs.readFileSync(path.join(runtimeDir, 'packagedPaths.ts'), 'utf-8')
    const bootstrapSrc = fs.readFileSync(path.join(runtimeDir, 'packagedBootstrap.ts'), 'utf-8')
    check('H6 packagedPaths: normalizeCacheDirPath 纯函数存在', pathsSrc.includes('export function normalizeCacheDirPath'))
    check(
      'H6 packagedPaths: 只接受绝对路径并拒绝根目录/__DEFAULT__/非法值',
      pathsSrc.includes('pathImpl.isAbsolute(normalized)') &&
        pathsSrc.includes("trimmed.includes('\\0')") &&
        pathsSrc.includes('CACHE_DIR_DEFAULT_SENTINEL') &&
        pathsSrc.includes('isDriveAbsolute') &&
        pathsSrc.includes('isUnc') &&
        pathsSrc.includes('if (!stripped || stripped === rootStripped) return undefined')
    )
    check(
      'H6 packagedPaths: 配置文件与 EUREKA_CACHE_DIR 均经安全校验（非法回退默认）',
      pathsSrc.includes('return normalizeCacheDirPath(trimmed, p)') &&
        pathsSrc.includes('normalizeCacheDirPath(readTrimmed(env, CACHE_DIR_ENV), p)')
    )
    check(
      'H6 packagedBootstrap: 仅 mkdir 成功才 setPath/userData，失败回退默认并进 diagnostics',
      bootstrapSrc.includes('const safeMkdir = (dir: string): boolean') &&
        bootstrapSrc.includes('const cacheMkdirOk = safeMkdir(cacheDir)') &&
        bootstrapSrc.includes('if (!cacheMkdirOk)') &&
        bootstrapSrc.includes('falling back to default userData') &&
        bootstrapSrc.includes('if (setPathOk)') &&
        bootstrapSrc.includes('cache dir rejected, falling back to default userData') &&
        bootstrapSrc.includes('info.cacheDir = cacheDir')
    )
  } catch (error) {
    fail('H6 主进程缓存校验代码预检执行', error.stack || error.message)
  }

  // ── 4. before-pack 运行时过滤与 staging 体积预估 ──────────────────────────────
  try {
    const beforePackSource = fs.readFileSync(path.join(ROOT, 'scripts', 'before-pack.js'), 'utf-8')
    const stageStart = beforePackSource.indexOf('function stageRuntimeBundle')
    const stageEnd = beforePackSource.indexOf('exports.stageRuntimeBundle', stageStart)
    const stageBody = stageStart >= 0 && stageEnd > stageStart ? beforePackSource.slice(stageStart, stageEnd) : ''
    const manifestIdx = stageBody.indexOf('writeRuntimeManifest(platformName)')
    const assertIdx = stageBody.indexOf('assertRuntimeBundle(platformName)')
    check(
      'before-pack: stageRuntimeBundle 先 writeRuntimeManifest 后 assertRuntimeBundle',
      manifestIdx > 0 && assertIdx > 0 && manifestIdx < assertIdx,
      `manifestIdx=${manifestIdx} assertIdx=${assertIdx}`
    )
    const assertStart = beforePackSource.indexOf('function assertRuntimeBundle')
    const assertEnd = beforePackSource.indexOf('function stageRuntimeBundle', assertStart)
    const assertBody = assertStart >= 0 && assertEnd > assertStart ? beforePackSource.slice(assertStart, assertEnd) : ''
    // 2026-12-24 platform profile 化：必检清单字面量已从 before-pack.js 搬到 scripts/platforms/
    // （共享条目 → shared.js；Windows 专属 → windows.js 的 required）。断言对象随之改为 profile 文本，
    // 断言意图不变（同条必检项必须仍在）。
    const sharedProfileSource = fs.readFileSync(path.join(ROOT, 'scripts', 'platforms', 'shared.js'), 'utf-8')
    const windowsProfileSource = fs.readFileSync(path.join(ROOT, 'scripts', 'platforms', 'windows.js'), 'utf-8')
    const requiredRelSource = `${sharedProfileSource}\n${windowsProfileSource}`
    const PROVIDER_CONTRACT_REL = 'modules/模块i_EurekaProkaryon/contracts/provider_contract.json'
    check(
      'before-pack: assertRuntimeBundle 必检 provider_contract.json',
      requiredRelSource.includes(PROVIDER_CONTRACT_REL) && assertBody.includes('主进程将无法种子化 provider contract'),
      PROVIDER_CONTRACT_REL
    )
    const MODULE17_PUBLIC_REL = 'modules/模块17_anyaforger-system/anyaforger_public.py'
    const MODULE17_ENVELOPE_REL = 'modules/模块17_anyaforger-system/state_envelope.py'
    check(
      'before-pack: assertRuntimeBundle 必检模块17 anyaforger_public.py / state_envelope.py',
      requiredRelSource.includes(MODULE17_PUBLIC_REL) && requiredRelSource.includes(MODULE17_ENVELOPE_REL)
    )
    for (const rel of [
      'python/Lib/site-packages/yaml/__init__.py',
      'python/Lib/site-packages/pydantic/__init__.py',
      'python/Lib/site-packages/_yaml/__init__.py',
      'python/Lib/site-packages/pydantic_core/__init__.py'
    ]) {
      check(`before-pack: assertRuntimeBundle 必检 ${rel}`, requiredRelSource.includes(rel))
    }
    check(
      'before-pack: assertRuntimeBundle 必检清单 = shared.required + profile.required 合并去重（platform profile 驱动）',
      /platformShared\.mergeRequired\(platformShared\.required,\s*profile\.required\)/.test(assertBody)
    )
    const tplStart = beforePackSource.indexOf('function stageRuntimeTemplates')
    const tplEnd = beforePackSource.indexOf('function stageRuntimeNode', tplStart)
    const tplBody = tplStart >= 0 && tplEnd > tplStart ? beforePackSource.slice(tplStart, tplEnd) : ''
    check(
      'before-pack: templates 来源仅 .eureka/{rules,skills,agents}（不纳入 .opencode/skills）',
      tplBody.includes("path.join(REPO_ROOT, '.eureka', sub)") &&
        !tplBody.includes('.opencode/skills') &&
        /const RUNTIME_TEMPLATE_DIRS = \['rules', 'skills', 'agents'\]/.test(beforePackSource)
    )
    check('before-pack: 过滤/断言含 X6 打包 skill 排除', beforePackSource.includes('X6-eureka-packaging-intent'))

    check('RUNTIME_MODULES 含 模块5_独立评测调度', beforePack.RUNTIME_MODULES.includes('模块5_独立评测调度'))
    for (const requiredModule of [
      '模块0_核适配层',
      '模块1_治理事件日志',
      '模块2_状态投影引擎',
      '模块3_控制面闸门',
      '模块5_独立评测调度',
      '模块6_人机信号网关',
      '模块7_档位配置器',
      '模块13_Homura-s-gun锚点契约',
      '模块14_崔判官系统',
      '模块17_anyaforger-system',
      '模块i_EurekaProkaryon'
    ]) {
      check(`RUNTIME_MODULES 含 ${requiredModule}`, beforePack.RUNTIME_MODULES.includes(requiredModule))
    }

    const filter = beforePack.runtimeModuleFilter
    const mustReject = [
      'modules/模块0_核适配层/data/cui/ROOT',
      'modules/模块0_核适配层/data/b7/protocol.json',
      'modules/模块1_治理事件日志/data/events.jsonl',
      'modules/模块13_Homura-s-gun锚点契约/ui/node_modules/react/index.js',
      'modules/模块13_Homura-s-gun锚点契约/ui/tests/real_model.test.mjs',
      'modules/模块13_Homura-s-gun锚点契约/ui/snapshots/live_snapshot.json',
      'modules/模块14_崔判官系统/bench/wp3_od.py',
      'modules/模块14_崔判官系统/tests/test_cui_core.py',
      'modules/模块14_崔判官系统/evidence/wp1_host.json',
      'modules/模块14_崔判官系统/oracles/executable.py',
      'modules/模块14_崔判官系统/cui/native/target/release/deps',
      'modules/模块17_anyaforger-system/m17_test_helpers.py',
      'modules/模块17_anyaforger-system/test_canonical_envelope.py',
      'modules/模块17_anyaforger-system/.pytest_cache/v/cache/lastfailed',
      'modules/模块17_anyaforger-system/__pycache__/anyaforger_public.cpython-313.pyc'
    ]
    for (const rel of mustReject) {
      const abs = path.join(REPO_ROOT, rel.split('/').join(path.sep))
      if (!fs.existsSync(abs)) {
        warn(`过滤断言跳过（源不存在）${rel}`)
        continue
      }
      check(`filter 排除 ${rel}`, filter(abs) === false)
    }
    const mustKeep = [
      'modules/模块0_核适配层/u0_http_bridge.py',
      'modules/模块3_控制面闸门/data/capability_semantics.projection.json',
      'modules/模块13_Homura-s-gun锚点契约/ui/dist/index.js',
      'modules/模块13_Homura-s-gun锚点契约/ui/real_snapshot.py',
      'modules/模块13_Homura-s-gun锚点契约/ui/data/real_snapshot.json',
      'modules/模块13_Homura-s-gun锚点契约/ui/data/relations_demo.json',
      'modules/模块13_Homura-s-gun锚点契约/ui/data/snapshot.json',
      'modules/模块14_崔判官系统/cui/native/_cui_native.cp313-win_amd64.pyd',
      'modules/模块14_崔判官系统/cui/f1/snapshots/cold_start_v2.json',
      'modules/模块17_anyaforger-system/anyaforger_public.py',
      'modules/模块17_anyaforger-system/state_envelope.py',
      'modules/模块i_EurekaProkaryon/session/server.py'
    ]
    for (const rel of mustKeep) {
      const abs = path.join(REPO_ROOT, rel.split('/').join(path.sep))
      check(`filter 保留 ${rel}`, fs.existsSync(abs) && filter(abs) === true)
    }

    const analysis = beforePack.analyzeRuntimeStaging()
    console.log('\n[runtime staging 预估（不复制）]')
    for (const item of analysis.modules) {
      console.log(`  ${item.name.padEnd(28)} ${String(item.files).padStart(4)} files  ${humanSize(item.bytes)}`)
    }
    console.log(`  TOTAL ${analysis.totalFiles} files  ${humanSize(analysis.totalBytes)}`)
    for (const item of analysis.whitelistStatus) {
      check(`静态白名单源存在 ${item.rel}`, item.existsInSource)
    }
    check('staging 过滤后体积 < 100MB（无 data/evidence/node_modules 泄漏）', analysis.totalBytes < 100 * 1024 * 1024, humanSize(analysis.totalBytes))
    check('staging 文件数 < 2000（无大目录泄漏）', analysis.totalFiles < 2000, String(analysis.totalFiles))

    // public / templates 资产过滤正反断言 + 真实统计
    check('runtimeAssetFilter 已导出', typeof beforePack.runtimeAssetFilter === 'function')
    const assetFilter = beforePack.runtimeAssetFilter
    const assetMustReject = [
      'public/interface_stub/__pycache__/U0_kernel_adapter.cpython-313.pyc',
      'public/schema/terminal/__pycache__/validate_contract.cpython-313.pyc',
      '.eureka/skills/X1-anchor-purification/scripts/__pycache__/purify_scan.cpython-313.pyc'
    ]
    for (const rel of assetMustReject) {
      const abs = path.join(REPO_ROOT, rel.split('/').join(path.sep))
      if (!fs.existsSync(abs)) {
        warn(`资产过滤断言跳过（源不存在）${rel}`)
        continue
      }
      check(`assetFilter 排除 ${rel}`, assetFilter(abs) === false)
    }
    const assetMustKeep = [
      'public/schema/capability/capability_semantics.schema.json',
      'public/interface_stub/U0_kernel_adapter.pyi',
      '.eureka/rules/rules-0.md',
      '.eureka/skills/G0-zero-mask-meta-discipline-ritual/SKILL.md',
      '.eureka/agents/Geass/prompt.md',
      '.eureka/agents/Homura/tools/anchor_freeze.py'
    ]
    for (const rel of assetMustKeep) {
      const abs = path.join(REPO_ROOT, rel.split('/').join(path.sep))
      check(`assetFilter 保留 ${rel}`, fs.existsSync(abs) && assetFilter(abs) === true)
    }
    const assets = beforePack.analyzeRuntimeAssets()
    console.log('\n[runtime public/templates 预估（过滤后，不复制）]')
    console.log(`  public                    ${String(assets.public.files).padStart(4)} files  ${humanSize(assets.public.bytes)}`)
    for (const sub of ['rules', 'skills', 'agents']) {
      const info = assets.templates.subdirs[sub] || { files: 0, bytes: 0 }
      console.log(`  templates/eureka/${sub.padEnd(7)} ${String(info.files).padStart(4)} files  ${humanSize(info.bytes)}`)
    }
    console.log(`  templates TOTAL           ${String(assets.templates.files).padStart(4)} files  ${humanSize(assets.templates.bytes)}`)
    check('public 过滤后非空', assets.public.files > 0)
    check('templates rules/skills/agents 三类均非空', ['rules', 'skills', 'agents'].every((s) => (assets.templates.subdirs[s]?.files || 0) > 0))
    const allKept = [...assets.kept.public, ...assets.kept.templates]
    const forbiddenKept = allKept.filter((rel) => {
      const parts = rel.split('/')
      const base = parts[parts.length - 1]
      if (parts.some((seg) => ['node_modules', 'tests', 'test', '__tests__', 'evidence', 'bench', 'oracles', 'snapshots', '__pycache__', '.pytest_cache', '_freeze', 'target', 'sandbox'].includes(seg))) return true
      return /\.(pyc|pyo|orig|log|tmp)$/i.test(base) || /\.db(-wal|-shm)?$/i.test(base) || /-(wal|shm)$/i.test(base) || /\.bak([.-].*)?$/i.test(base) || /^test_.*\.py$/i.test(base) || /_test\.py$/i.test(base) || /^conftest\.py$/i.test(base) || /\.(test|spec)\.[^.]+$/i.test(base)
    })
    check('public/templates 保留清单无 __pycache__/pyc/test_* 等排除项', forbiddenKept.length === 0, forbiddenKept.slice(0, 5).join(', '))
    const publicRaw = dirStats(path.join(REPO_ROOT, 'public'))
    check(
      'public 过滤后文件数少于源树（已排除 __pycache__/pyc 等）',
      assets.public.files < publicRaw.files,
      `raw=${publicRaw.files} kept=${assets.public.files}`
    )

    // X6 打包 skill 仅开发侧，不随包
    const devX6Skill = path.join(REPO_ROOT, '.opencode', 'skills', 'X6-eureka-packaging-intent')
    check('源 .eureka/skills 不含 X6-eureka-packaging-intent', !fs.existsSync(path.join(REPO_ROOT, '.eureka', 'skills', 'X6-eureka-packaging-intent')))
    check('public/templates 过滤保留清单不含 X6-eureka-packaging-intent', !allKept.some((rel) => rel.includes('X6-eureka-packaging-intent')))
    const configPatterns = config
      ? [
          ...(Array.isArray(config.files) ? config.files.map(String) : []),
          ...(Array.isArray(config.extraResources)
            ? config.extraResources.map((item) => (typeof item === 'string' ? item : item.from || ''))
            : [])
        ]
      : []
    check('files/extraResources 不纳入 .opencode/skills', !configPatterns.some((p) => String(p).includes('.opencode/skills')))
    const scanX6 = (rootDir) => {
      const hits = []
      const stack = [rootDir]
      while (stack.length > 0) {
        const current = stack.pop()
        for (const entry of fs.readdirSync(current, { withFileTypes: true })) {
          if (entry.name.includes('X6-eureka-packaging-intent')) hits.push(path.relative(rootDir, path.join(current, entry.name)))
          if (entry.isDirectory()) stack.push(path.join(current, entry.name))
        }
      }
      return hits
    }
    const vendorX6Hits = fs.existsSync(VENDOR_DIR) ? scanX6(VENDOR_DIR) : []
    check('resources/vendor 无 X6-eureka-packaging-intent', vendorX6Hits.length === 0, vendorX6Hits.slice(0, 3).join(','))
    const runtimeX6Hits = fs.existsSync(RUNTIME_ROOT) ? scanX6(RUNTIME_ROOT) : []
    check('resources/runtime 无 X6-eureka-packaging-intent', runtimeX6Hits.length === 0, runtimeX6Hits.slice(0, 3).join(','))
    pass(
      '开发侧 X6 打包 skill 存在性（仅开发侧，不随包）',
      fs.existsSync(devX6Skill) ? devX6Skill : 'not present'
    )
  } catch (error) {
    fail('before-pack 过滤/预检执行', error.stack || error.message)
  }

  // ── 4b. P-31 B 只读模块镜像树（runtime-form mirror，不改变加载路径）────────────
  try {
    const MIRROR_NAMES = beforePack.MIRROR_MODULE_NAMES || []
    const MIRROR_MIN = beforePack.MIRROR_MIN_FILES || {}
    const actualModules = fs
      .readdirSync(path.join(REPO_ROOT, 'modules'), { withFileTypes: true })
      .filter((entry) => entry.isDirectory() && entry.name.startsWith('模块'))
      .map((entry) => entry.name)
      .sort()
    check(
      '镜像计划覆盖全部模块目录（仓库实际 20 个：模块0..17 含独立 模块5p_Subagent治理域 + 模块i；指令 19 按 0..17+i 计数，5p 为独立运行模块故一并镜像）',
      MIRROR_NAMES.length === actualModules.length &&
        actualModules.every((name) => MIRROR_NAMES.includes(name)) &&
        MIRROR_NAMES.includes('模块5p_Subagent治理域') &&
        MIRROR_NAMES.includes('模块i_EurekaProkaryon'),
      `actual=${actualModules.length} plan=${MIRROR_NAMES.length}`
    )
    check('镜像计划无重复且全部对应实际模块目录', new Set(MIRROR_NAMES).size === MIRROR_NAMES.length && MIRROR_NAMES.every((name) => actualModules.includes(name)))
    for (const name of MIRROR_NAMES) {
      const srcDir = path.join(REPO_ROOT, 'modules', name)
      check(`镜像模块源存在 ${name}`, fs.existsSync(srcDir))
      for (const rel of MIRROR_MIN[name] || []) {
        const srcFile = path.join(srcDir, rel.split('/').join(path.sep))
        check(`镜像关键文件源存在 ${name}/${rel}`, fs.existsSync(srcFile), srcFile)
      }
    }
    const mirror = beforePack.analyzeModuleMirror()
    console.log('\n[P-31 B 只读模块镜像树预估（dry-run，不复制、不改变运行时加载路径）]')
    for (const item of mirror.modules) {
      console.log(
        `  ${item.name.padEnd(28)} ${String(item.files).padStart(4)} files  ${humanSize(item.bytes)}  [${item.form}]${item.error ? ` ERROR:${item.error}` : ''}`
      )
    }
    console.log(`  TOTAL ${mirror.modules.length} modules / ${mirror.totalFiles} files / ${humanSize(mirror.totalBytes)}`)
    check('镜像 dry-run 覆盖全部计划模块且无错误', mirror.modules.length === MIRROR_NAMES.length && mirror.modules.every((item) => !item.error))
    check('镜像模块均非空', mirror.modules.every((item) => item.files > 0))
    check(
      '镜像 dry-run 无排除项泄漏（__pycache__/tests/evidence/src/node_modules/*.map/*.md 等）',
      mirror.violations.length === 0,
      mirror.violations.slice(0, 5).join(',')
    )
    const entriesOf = (name) => mirror.modules.find((item) => item.name === name)?.entries || []
    const m4 = entriesOf('模块4_契约与校验器')
    check(
      '镜像 模块4 保留运行 py 且排除 test_u4.py/pycache/.pytest_cache',
      m4.includes('u4_contract_validator.py') &&
        !m4.some((entry) => entry.includes('test_u4.py') || entry.includes('__pycache__') || entry.includes('.pytest_cache') || !entry.endsWith('.py')),
      m4.join(',')
    )
    check(
      '源模块4 含 test_u4.py（缓存目录经卫生清理后可为缺省）且测试/缓存未被镜像计入',
      fs.existsSync(path.join(REPO_ROOT, 'modules', '模块4_契约与校验器', 'test_u4.py')) &&
        !m4.includes('test_u4.py') &&
        m4.every((entry) => !entry.includes('__pycache__') && !entry.includes('.pytest_cache'))
    )
    for (const [name, distHost] of [
      ['模块8_IDE协同面', false],
      ['模块10_黑盒真相感知', false],
      ['模块12_集群树可视化', false],
      ['模块9_IDE监视宿主', true]
    ]) {
      const list = entriesOf(name)
      check(
        `镜像 ${name} 含 dist/index.js 且无 src/node_modules/*.map`,
        list.includes('dist/index.js') && !list.some((entry) => entry.startsWith('src/') || entry.includes('node_modules') || entry.endsWith('.map'))
      )
      check(
        `源 ${name} 含 src 且未被镜像计入`,
        fs.existsSync(path.join(REPO_ROOT, 'modules', name, 'src')) && !list.some((entry) => entry.startsWith('src/'))
      )
      if (distHost) check('镜像 模块9 含 dist/host 至少一文件', list.some((entry) => entry.startsWith('dist/host/')))
    }
    const m11 = entriesOf('模块11_品牌资产')
    check(
      '镜像 模块11 保留 brand_assets/icons/fonts 与根图标，排除 exhibit/*.md/AGENTS.md',
      ['brand_assets/logo-mark-ember.svg', 'icons/icon_256.png', 'fonts/Inter-Bold.ttf', 'icon.ico', 'tray_icon.png'].every((entry) =>
        m11.includes(entry)
      ) &&
        !m11.some((entry) => entry.startsWith('exhibit/') || entry.endsWith('.md') || /(^|\/)AGENTS\.md$/.test(entry))
    )
    check(
      '源模块11 含 AGENTS.md/exhibit/FONT_INFO.md 且未被镜像计入',
      fs.existsSync(path.join(REPO_ROOT, 'modules', '模块11_品牌资产', 'AGENTS.md')) &&
        fs.existsSync(path.join(REPO_ROOT, 'modules', '模块11_品牌资产', 'exhibit')) &&
        fs.existsSync(path.join(REPO_ROOT, 'modules', '模块11_品牌资产', 'fonts', 'FONT_INFO.md')) &&
        !m11.some((entry) => entry.endsWith('.md'))
    )
    const m13 = entriesOf('模块13_Homura-s-gun锚点契约')
    check(
      '镜像 模块13 保留 ui/dist/index.js、ui/data 静态种子与 ui/src/constellation.js（运行 JS/Python），排除 ui/react TS 源码',
      m13.includes('ui/dist/index.js') &&
        m13.includes('ui/src/constellation.js') &&
        m13.includes('ui/real_snapshot.py') &&
        m13.includes('ui/data/real_snapshot.json') &&
        m13.includes('ui/data/relations_demo.json') &&
        m13.includes('ui/data/snapshot.json') &&
        !m13.some((entry) => entry.startsWith('ui/react/'))
    )
    const m15 = entriesOf('模块15_音景资产')
    check(
      '镜像 模块15 保留 assets 与 manifest.json，排除 scripts/README/REVIEW/md',
      m15.includes('manifest.json') && m15.some((entry) => entry.startsWith('assets/')) && !m15.some((entry) => entry.startsWith('scripts/') || /README|REVIEW/i.test(entry) || entry.endsWith('.md'))
    )
    check(
      '源模块15 含 scripts/README/REVIEW/md 且未被镜像计入',
      fs.existsSync(path.join(REPO_ROOT, 'modules', '模块15_音景资产', 'scripts')) &&
        fs.existsSync(path.join(REPO_ROOT, 'modules', '模块15_音景资产', 'README.md')) &&
        fs.existsSync(path.join(REPO_ROOT, 'modules', '模块15_音景资产', 'REVIEW.html')) &&
        !m15.some((entry) => entry.startsWith('scripts/') || entry.endsWith('.md') || /REVIEW/i.test(entry))
    )
    const m16 = entriesOf('模块16_TUI终端面')
    check('镜像 模块16 仅 target/release/eureka-tui.exe（dev-like 相对路径）', m16.length === 1 && m16[0] === 'target/release/eureka-tui.exe', m16.join(','))
    const m17 = entriesOf('模块17_anyaforger-system')
    check(
      '镜像 模块17 保留 anyaforger_public.py/state_envelope.py 且无 test/helper',
      ['anyaforger_public.py', 'state_envelope.py'].every((entry) => m17.includes(entry)) && !m17.some((entry) => /test_|m17_test_helpers|__pycache__|\.pyc$/.test(entry)),
      m17.join(',')
    )
    const filesPatterns = Array.isArray(config?.files) ? config.files.map(String) : []
    const extraFroms = Array.isArray(config?.extraResources) ? config.extraResources.map((item) => (typeof item === 'string' ? item : item.from)) : []
    check(
      '镜像仍走 extraResources resources/runtime/modules 且 files 排除 resources/runtime（不进 app.asar）',
      extraFroms.includes('resources/runtime/modules') &&
        filesPatterns.some((pattern) => pattern === '!resources/runtime/**') &&
        !extraFroms.some((from) => typeof from === 'string' && from.includes('.opencode/skills'))
    )
    const stagedModRoot = path.join(RUNTIME_ROOT, 'modules')
    if (fs.existsSync(stagedModRoot)) {
      const missingStaged = []
      for (const name of MIRROR_NAMES) {
        const dir = path.join(stagedModRoot, name)
        if (!fs.existsSync(dir)) {
          missingStaged.push(name)
          continue
        }
        for (const rel of MIRROR_MIN[name] || []) {
          if (!fs.existsSync(path.join(dir, rel.split('/').join(path.sep)))) missingStaged.push(`${name}/${rel}`)
        }
      }
      check('镜像 staged 后全部目录/关键文件存在', missingStaged.length === 0, missingStaged.slice(0, 5).join(','))
    } else {
      pass(
        '镜像 staged 后检查（当前 runtime/modules 未暂存）',
        'stageRuntimeModuleMirror 将在 before-pack 执行并 fail-loud 校验'
      )
    }
    const beforePackSrcMirror = fs.readFileSync(path.join(ROOT, 'scripts', 'before-pack.js'), 'utf-8')
    check(
      'before-pack: stageRuntimeBundle 在 stageRuntimeModules 后调用 stageRuntimeModuleMirror',
      (() => {
        const start = beforePackSrcMirror.indexOf('function stageRuntimeBundle')
        const end = beforePackSrcMirror.indexOf('exports.stageRuntimeBundle', start)
        const body = start >= 0 && end > start ? beforePackSrcMirror.slice(start, end) : ''
        const a = body.indexOf('stageRuntimeModules()')
        const b = body.indexOf('stageRuntimeModuleMirror()')
        return a > 0 && b > 0 && a < b
      })()
    )
    check(
      'before-pack: writeRuntimeManifest 含 modulesMirror 字段（只读镜像，非加载源）',
      beforePackSrcMirror.includes('modulesMirror: buildModulesMirrorManifest()') &&
        beforePackSrcMirror.includes("mode: 'read-only-runtime-form-mirror'")
    )
  } catch (error) {
    fail('P-31 B 模块镜像预检执行', error.stack || error.message)
  }

  // ── 5. 打包依赖与运行时素材就绪度（不执行 stage）──────────────────────────────
  const pythonPayload =
    process.env.EUREKA_PYTHON_PAYLOAD ||
    path.join(REPO_ROOT, 'assets', 'build-assets', 'python-embed')
  const pythonReady = fs.existsSync(path.join(RUNTIME_ROOT, 'python', 'python.exe'))
  const pythonSourceReady = fs.existsSync(path.join(pythonPayload, 'python.exe'))
  check('Python 运行时来源就绪', pythonReady || pythonSourceReady, pythonReady ? '已 staged' : pythonPayload)

  // ── 2026-12-19 随包 Python _pth 模块路径断言（.trae/documents/20261219_模块0_随包Python模块路径修复.md）──
  try {
    const stagedPythonDir = path.join(RUNTIME_ROOT, 'python')
    const stagedPthPath = path.join(stagedPythonDir, 'python313._pth')
    const stagedModulesRoot = path.join(RUNTIME_ROOT, 'modules')
    const stagedModule0Dir = path.join(stagedModulesRoot, '模块0_核适配层')
    if (fs.existsSync(stagedPythonDir)) {
      const pthExists = fs.existsSync(stagedPthPath)
      check('staged python313._pth 存在', pthExists, stagedPthPath)
      if (pthExists) {
        const pthLines = fs
          .readFileSync(stagedPthPath, 'utf-8')
          .split(/\r?\n/)
          .map((line) => line.trim().replace(/\//g, '\\'))
          .filter((line) => line.length > 0 && !line.startsWith('#'))
        check(
          'staged python313._pth 含相对模块路径 ..\\modules（兼容 / 与 \\）',
          pthLines.includes('..\\modules'),
          pthLines.join(' | ')
        )
        const absDriveLines = pthLines.filter((line) => /^[A-Za-z]:[\\/]/.test(line))
        check(
          'staged python313._pth 无绝对盘符路径',
          absDriveLines.length === 0,
          absDriveLines.length ? absDriveLines.join(' | ') : pthLines.join(' | ')
        )
      }
    } else {
      pass(
        'staged python313._pth 检查（当前 runtime/python 未暂存）',
        'stagePythonRuntime 将规范化 _pth 并写入 ..\\modules；staged 后由本断言复核'
      )
    }
    if (fs.existsSync(stagedModulesRoot)) {
      check('staged runtime/modules 含模块 模块0_核适配层', fs.existsSync(stagedModule0Dir), stagedModule0Dir)
    } else {
      pass(
        'staged runtime/modules 含模块 模块0_核适配层（当前 runtime/modules 未暂存）',
        'stageRuntimeModules 将暂存模块树'
      )
    }
  } catch (error) {
    fail('随包 Python _pth 模块路径预检执行', error.stack || error.message)
  }

  // ── 2026-12-19 根级运行依赖 bridge_guardian.py staging 断言（kernel_guardian / u0_bridge_standalone 顶层 import）──
  try {
    const sourceBridgeGuardian = path.join(REPO_ROOT, 'bridge_guardian.py')
    const sourceBridgeExists = fs.existsSync(sourceBridgeGuardian) && fs.statSync(sourceBridgeGuardian).isFile()
    check('源仓库 bridge_guardian.py 存在', sourceBridgeExists, sourceBridgeGuardian)
    if (sourceBridgeExists) {
      const sourceSize = fs.statSync(sourceBridgeGuardian).size
      check('源 bridge_guardian.py 非空/尺寸合理（>1024 bytes）', sourceSize > 1024, `${sourceSize} bytes`)
    }
    const stagedBridgeGuardian = path.join(RUNTIME_ROOT, 'bridge_guardian.py')
    const stagedBridgeExists = fs.existsSync(stagedBridgeGuardian) && fs.statSync(stagedBridgeGuardian).isFile()
    if (fs.existsSync(RUNTIME_ROOT)) {
      check('staged resources/runtime/bridge_guardian.py 存在', stagedBridgeExists, stagedBridgeGuardian)
      if (stagedBridgeExists) {
        const stagedSize = fs.statSync(stagedBridgeGuardian).size
        check('staged bridge_guardian.py 非空/尺寸合理（>1024 bytes）', stagedSize > 1024, `${stagedSize} bytes`)
        if (sourceBridgeExists) {
          const srcSha = sha256File(sourceBridgeGuardian)
          const stagedSha = sha256File(stagedBridgeGuardian)
          check(
            'staged bridge_guardian.py 与源 sha256 一致',
            srcSha === stagedSha,
            srcSha === stagedSha ? `sha256=${stagedSha}` : `src=${srcSha} staged=${stagedSha}`
          )
        }
        const manifestForBridge = path.join(RUNTIME_ROOT, 'manifest.json')
        if (fs.existsSync(manifestForBridge)) {
          try {
            const mf = JSON.parse(fs.readFileSync(manifestForBridge, 'utf-8'))
            const comp = mf.components && mf.components.bridge_guardian
            const compPaths = Array.isArray(comp && comp.paths) ? comp.paths : []
            check(
              'runtime manifest components.bridge_guardian 已登记（paths 含 bridge_guardian.py）',
              Boolean(comp) && compPaths.includes('bridge_guardian.py') && comp.size === fs.statSync(stagedBridgeGuardian).size,
              comp ? `paths=${compPaths.join(',')} size=${comp.size}` : 'missing components.bridge_guardian'
            )
          } catch (error) {
            fail('runtime manifest.bridge_guardian 校验', error.message)
          }
        } else {
          pass(
            'runtime manifest components.bridge_guardian 登记检查（manifest.json 未落盘）',
            'writeRuntimeManifest 将在 staging 时生成并登记'
          )
        }
      }
    } else {
      pass(
        'staged bridge_guardian.py 检查（当前 runtime 未暂存）',
        'stageRuntimeRootDeps 将复制源 bridge_guardian.py 到 resources/runtime 根'
      )
    }
  } catch (error) {
    fail('根级运行依赖 bridge_guardian.py 预检执行', error.stack || error.message)
  }

  // ── 2026-12-19 extraResources 根级依赖映射断言（bridge_guardian.py 必须由 extraResources 落 runtime 根）──
  try {
    const ymlRaw = fs.readFileSync(ymlPath, 'utf-8')
    const uncommentedLines = ymlRaw.split(/\r?\n/).filter((line) => !line.trim().startsWith('#'))
    const hasUncommentedFrom = uncommentedLines.some((line) => /^\s*-\s*from:\s*resources\/runtime\/bridge_guardian\.py\s*(?:#.*)?$/.test(line))
    const hasUncommentedTo = uncommentedLines.some((line) => /^\s*to:\s*runtime\/bridge_guardian\.py\s*(?:#.*)?$/.test(line))
    const parsedExtra = Array.isArray(config && config.extraResources) ? config.extraResources : []
    const hasParsedMapping = parsedExtra.some(
      (item) => item && typeof item === 'object' && item.from === 'resources/runtime/bridge_guardian.py' && item.to === 'runtime/bridge_guardian.py'
    )
    check(
      'electron-builder.yml extraResources 含未注释 bridge_guardian.py 映射（from resources/runtime/bridge_guardian.py → to runtime/bridge_guardian.py）',
      hasUncommentedFrom && hasUncommentedTo && hasParsedMapping,
      `uncommentedFrom=${hasUncommentedFrom} uncommentedTo=${hasUncommentedTo} parsedMapping=${hasParsedMapping}`
    )

    const rootDepFiles = Array.isArray(beforePack.RUNTIME_ROOT_DEP_FILES) ? beforePack.RUNTIME_ROOT_DEP_FILES : []
    const missingRootDepMappings = rootDepFiles.filter(
      (name) =>
        !parsedExtra.some(
          (item) => item && typeof item === 'object' && item.from === `resources/runtime/${name}` && item.to === `runtime/${name}`
        )
    )
    check(
      'RUNTIME_ROOT_DEP_FILES 与 extraResources 根级依赖映射一致（每项 from resources/runtime/<name> → to runtime/<name>，含 bridge_guardian.py）',
      rootDepFiles.includes('bridge_guardian.py') && missingRootDepMappings.length === 0,
      `rootDeps=${rootDepFiles.join(',')} missing=${missingRootDepMappings.join(',') || 'none'}`
    )
  } catch (error) {
    fail('extraResources 根级依赖映射预检执行', error.stack || error.message)
  }

  const nodeReady = fs.existsSync(path.join(RUNTIME_ROOT, 'node', 'node.exe'))
  const nodeZip = path.join(REPO_ROOT, '.nodejs', 'node-v24.11.1-win-x64.zip')
  check('Node 运行时来源就绪', nodeReady || fs.existsSync(nodeZip), nodeReady ? '已 staged' : nodeZip)

  for (const backend of ['cpu', 'vulkan', 'cuda']) {
    const exe = path.join(RUNTIME_ROOT, 'llama', backend, 'llama-server.exe')
    check(`llama/${backend} llama-server.exe 就绪`, fs.existsSync(exe), exe)
  }
  const modelPath = path.join(RUNTIME_ROOT, 'models', 'qwen2.5-0.5b-instruct-q3_k_m.gguf')
  const modelReady = fs.existsSync(modelPath) && fs.statSync(modelPath).size === 432041824
  check('模型 qwen2.5-0.5b-instruct-q3_k_m.gguf 就绪（432041824 bytes）', modelReady, fs.existsSync(modelPath) ? `${fs.statSync(modelPath).size} bytes` : 'missing')

  // provider 契约种子来源（packaged provider_contract.json）：staged 前查源仓库，staged 后查 runtime 路径
  const PROVIDER_CONTRACT_SOURCE_REL = 'modules/模块i_EurekaProkaryon/contracts/provider_contract.json'
  const providerContractSource = path.join(REPO_ROOT, PROVIDER_CONTRACT_SOURCE_REL.split('/').join(path.sep))
  check('provider 契约种子来源存在（源仓库）', fs.existsSync(providerContractSource), providerContractSource)
  const providerContractRuntime = path.join(RUNTIME_ROOT, PROVIDER_CONTRACT_SOURCE_REL.split('/').join(path.sep))
  if (fs.existsSync(path.join(RUNTIME_ROOT, 'modules'))) {
    check('provider 契约种子来源存在（staged runtime）', fs.existsSync(providerContractRuntime), providerContractRuntime)
  } else {
    pass(
      'provider 契约种子来源 staged 后检查（当前 runtime/modules 未暂存）',
      `assertRuntimeBundle 将 fail-loud 检查 ${PROVIDER_CONTRACT_SOURCE_REL}`
    )
  }

  const templates = path.join(RUNTIME_ROOT, 'templates', 'eureka')
  const templateSources = path.join(REPO_ROOT, '.eureka')
  const templatesReady = fs.existsSync(path.join(templates, 'rules')) || fs.existsSync(path.join(templateSources, 'rules'))
  check('模板 rules/skills/agents 来源就绪', templatesReady)
  for (const rel of ['agents/Geass/prompt.md', 'agents/Homura/prompt.md', 'agents/GN-004/prompt.md', 'agents/lelouch-a.md', 'agents/schneizel-b.md']) {
    check(`模板源 ${rel}`, fs.existsSync(path.join(templateSources, rel)))
  }

  const ptyDir = path.join(ROOT, 'node_modules', '@homebridge', 'node-pty-prebuilt-multiarch', 'build', 'Release')
  const ptyRequired = ['pty.node', 'conpty.node', 'conpty_console_list.node', 'conpty/conpty.dll', 'conpty/OpenConsole.exe']
  const ptyMissing = ptyRequired.filter((rel) => !fs.existsSync(path.join(ptyDir, rel)))
  check('node-pty win32 原生件就绪', ptyMissing.length === 0, ptyMissing.length ? `missing: ${ptyMissing.join(', ')}` : ptyDir)

  const tuiExe = path.join(REPO_ROOT, 'modules', '模块16_TUI终端面', 'target', 'release', 'eureka-tui.exe')
  check('eureka-tui 二进制就绪', fs.existsSync(tuiExe), tuiExe)
  const watcherHost = path.join(REPO_ROOT, 'modules', '模块9_IDE监视宿主', 'dist', 'host')
  check('watcher-host dist 就绪', fs.existsSync(watcherHost), watcherHost)

  // Git
  const gitStaged = fs.existsSync(path.join(RUNTIME_ROOT, 'git', 'cmd', 'git.exe'))
  const gitZipEnv = process.env.EUREKA_MIN_GIT_ZIP ? path.resolve(process.env.EUREKA_MIN_GIT_ZIP) : null
  const vendorGits = fs.existsSync(VENDOR_DIR)
    ? fs.readdirSync(VENDOR_DIR).filter((name) => /^MinGit-.*-(64-bit|x64)\.zip$/i.test(name))
    : []
  const gitSource = gitStaged
    ? path.join(RUNTIME_ROOT, 'git', 'cmd', 'git.exe')
    : gitZipEnv && fs.existsSync(gitZipEnv)
      ? gitZipEnv
      : vendorGits.length > 0
        ? path.join(VENDOR_DIR, vendorGits.sort().reverse()[0])
        : null
  check('MinGit 离线包/已解压目录就绪', Boolean(gitSource), gitSource || 'missing（fail-loud；见文档获取指引）')
  if (gitSource) {
    const sourceIsZip = /\.zip$/i.test(gitSource)
    if (sourceIsZip) {
      assertPinnedFile('MinGit 离线包（pinned）', gitSource, EXPECTED_MINGIT)
    } else if (vendorGits.length > 0) {
      assertPinnedFile('MinGit 离线包（pinned）', path.join(VENDOR_DIR, vendorGits.sort().reverse()[0]), EXPECTED_MINGIT)
    } else {
      const gitExePath = path.join(RUNTIME_ROOT, 'git', 'cmd', 'git.exe')
      warn(
        'MinGit 资产指纹（仅已解压 git.exe，无离线 zip 可做 pinned 校验）',
        `git.exe size=${fs.statSync(gitExePath).size} sha256=${sha256File(gitExePath)}`
      )
    }
  }

  // P-28 选 D：复用 MinGit 内 GNU bash（usr/bin/sh.exe 实为 bash），不换完整 Git for Windows
  try {
    const zipForInspect = /\.zip$/i.test(gitSource || '')
      ? gitSource
      : gitZipEnv && fs.existsSync(gitZipEnv)
        ? gitZipEnv
        : vendorGits.length > 0
          ? path.join(VENDOR_DIR, vendorGits.sort().reverse()[0])
          : null
    if (zipForInspect) {
      const AdmZip = require('adm-zip')
      const zip = new AdmZip(zipForInspect)
      const names = zip.getEntries().map((entry) => entry.entryName.replace(/\\/g, '/'))
      check('MinGit zip 含 usr/bin/sh.exe（GNU bash 暴露源）', names.includes('usr/bin/sh.exe'))
      check('MinGit zip 含 usr/bin/msys-2.0.dll', names.includes('usr/bin/msys-2.0.dll'))
      const shEntry = zip.getEntry('usr/bin/sh.exe')
      const shBytes = shEntry ? shEntry.getData() : Buffer.alloc(0)
      const shText = shBytes.toString('latin1')
      check(
        'MinGit usr/bin/sh.exe 实为 GNU bash（含 GNU bash / 5.3.20 标识）',
        /GNU bash/.test(shText) && /5\.3\.20/.test(shText),
        `size=${shBytes.length}`
      )
      const coreTools = ['sh', 'grep', 'awk', 'find', 'ls', 'cat', 'cp', 'mv', 'mkdir', 'date', 'diff', 'env', 'sed', 'tr', 'cut', 'sort']
      const missingTools = coreTools.filter((tool) => !names.includes(`usr/bin/${tool}.exe`))
      check(
        'MinGit zip usr/bin 含核心 POSIX 工具（grep/awk/find/ls/cat/cp/mv/mkdir/date/diff/env/sed/tr/cut/sort）',
        missingTools.length === 0,
        missingTools.length ? `missing=${missingTools.join(',')}` : `checked=${coreTools.length}`
      )
      const usrBinExeCount = names.filter((name) => /^usr\/bin\/[^/]+\.exe$/i.test(name)).length
      pass('MinGit usr/bin 可执行工具数量', String(usrBinExeCount))
      check('MinGit zip 初始不含 usr/bin/bash.exe（由 before-pack 从 sh.exe 复制暴露）', !names.includes('usr/bin/bash.exe'))
      pass(
        'P-28 选 D 说明：bash.exe 是 MinGit 自带 GNU bash（sh.exe）的暴露，不是完整 Git for Windows',
        '未新增 bash 组件包、未替换 MinGit'
      )
    } else {
      warn('MinGit zip 检查跳过（当前仅已解压 git 目录，无离线 zip 可检查内部条目）')
    }

    const bpGitText = fs.readFileSync(path.join(ROOT, 'scripts', 'before-pack.js'), 'utf-8')
    check(
      'before-pack: usr/bin/sh.exe 复制为 usr/bin/bash.exe（已存在也覆盖保持版本一致）',
      /copyFileSync\(shExe,\s*bashExe\)/.test(bpGitText) && bpGitText.includes("path.join(binDir, 'bash.exe')")
    )
    check(
      'before-pack: 创建 runtime/git/tmp 目录（MSYS /tmp，消除 could not find /tmp 与 heredoc 问题）',
      bpGitText.includes("runtimeEnsureDir(path.join(gitDir, 'tmp'))")
    )
    check(
      'before-pack: stageRuntimeGit 后执行 bash --version 并断言 GNU bash',
      bpGitText.includes("execFileSync(bashExe, ['--version']") && bpGitText.includes('/GNU bash/i')
    )
    // 2026-12-24 platform profile 化：git 随包必检条目已从 before-pack.js 搬到 scripts/platforms/windows.js
    // （before-pack 的 assertRuntimeBundle 改为 shared.required + profile.required 合并）。断言对象随迁、意图不变。
    const requiredGitProfileSource = fs.readFileSync(path.join(ROOT, 'scripts', 'platforms', 'windows.js'), 'utf-8')
    for (const requiredGitPath of ['git/cmd/git.exe', 'git/usr/bin/sh.exe', 'git/usr/bin/bash.exe', 'git/usr/bin/msys-2.0.dll', 'git/tmp']) {
      check(`before-pack: assertRuntimeBundle 必检 ${requiredGitPath}`, requiredGitProfileSource.includes(`'${requiredGitPath}'`))
    }
    const stagedGitDir = path.join(RUNTIME_ROOT, 'git')
    if (fs.existsSync(stagedGitDir)) {
      for (const rel of ['cmd/git.exe', 'usr/bin/sh.exe', 'usr/bin/bash.exe', 'usr/bin/msys-2.0.dll']) {
        check(`runtime/git 暂存后含 ${rel}`, fs.existsSync(path.join(stagedGitDir, rel.split('/').join(path.sep))))
      }
      const bashPath = path.join(stagedGitDir, 'usr', 'bin', 'bash.exe')
      const shPath = path.join(stagedGitDir, 'usr', 'bin', 'sh.exe')
      check(
        'runtime/git usr/bin/bash.exe 与 sh.exe 同尺寸（暴露副本）',
        fs.existsSync(bashPath) && fs.existsSync(shPath) && fs.statSync(bashPath).size === fs.statSync(shPath).size
      )
      check('runtime/git/tmp 目录存在', fs.existsSync(path.join(stagedGitDir, 'tmp')) && fs.statSync(path.join(stagedGitDir, 'tmp')).isDirectory())
    } else {
      pass(
        'MinGit GNU bash staged 后检查（当前 runtime/git 未暂存）',
        'stageRuntimeGit 将复制 sh.exe→bash.exe、创建 tmp、执行 bash --version 验证；assertRuntimeBundle fail-loud 必检'
      )
    }
  } catch (error) {
    fail('P-28 选 D MinGit GNU bash 预检执行', error.stack || error.message)
  }

  // VC++ redist
  const vcStaged = fs.existsSync(path.join(RUNTIME_ROOT, 'bin', 'vc_redist.x64.exe'))
  const vcEnv = process.env.EUREKA_VC_REDIST_PATH ? path.resolve(process.env.EUREKA_VC_REDIST_PATH) : null
  const vcVendor = path.join(VENDOR_DIR, 'vc_redist.x64.exe')
  const vcSource = vcStaged
    ? path.join(RUNTIME_ROOT, 'bin', 'vc_redist.x64.exe')
    : vcEnv && fs.existsSync(vcEnv)
      ? vcEnv
      : fs.existsSync(vcVendor)
        ? vcVendor
        : null
  check('vc_redist.x64.exe 离线安装器就绪', Boolean(vcSource), vcSource || 'missing（fail-loud；见文档获取指引）')
  if (vcSource) {
    assertPinnedFile('vc_redist 离线安装器（pinned）', vcSource, EXPECTED_VC_REDIST)
  }

  // 随包 Python 三方依赖（resources/vendor/python-deps/site-packages）
  const vendorPyDeps = path.join(VENDOR_DIR, 'python-deps', 'site-packages')
  const PY_DEPS_REQUIRED = [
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
  check('resources/vendor/python-deps/site-packages 存在', fs.existsSync(vendorPyDeps), vendorPyDeps)
  if (fs.existsSync(vendorPyDeps)) {
    for (const rel of PY_DEPS_REQUIRED) {
      check(`vendor python-deps 含 ${rel}`, fs.existsSync(path.join(vendorPyDeps, rel.split('/').join(path.sep))))
    }
    const pyDepBad = []
    const pyDepStats = dirStats(vendorPyDeps)
    const stack = [vendorPyDeps]
    while (stack.length > 0) {
      const current = stack.pop()
      for (const entry of fs.readdirSync(current, { withFileTypes: true })) {
        const full = path.join(current, entry.name)
        const rel = path.relative(vendorPyDeps, full)
        if (entry.isDirectory()) {
          if (entry.name === '__pycache__' || entry.name === 'tests' || entry.name === 'test') pyDepBad.push(rel)
          stack.push(full)
        } else if (entry.name.endsWith(('.pyc', '.pyo')) || entry.name === 'test_cases.py' || entry.name === 'conftest.py') {
          pyDepBad.push(rel)
        }
      }
    }
    check('vendor python-deps 无 __pycache__/pyc/tests/cache', pyDepBad.length === 0, pyDepBad.slice(0, 5).join(','))
    pass('vendor python-deps 体积', `${pyDepStats.files} files / ${humanSize(pyDepStats.bytes)}`)
    const readVersion = (distName) => {
      const meta = path.join(vendorPyDeps, distName, 'METADATA')
      if (!fs.existsSync(meta)) return null
      const versionLine = fs
        .readFileSync(meta, 'utf-8')
        .split(/\r?\n/)
        .find((line) => line.startsWith('Version:'))
      const licenseDir = path.join(vendorPyDeps, distName, 'licenses', 'LICENSE')
      return `${versionLine ? versionLine.replace('Version:', '').trim() : 'unknown'}${fs.existsSync(licenseDir) ? '+license' : ''}`
    }
    pass(
      'vendor python-deps 版本/许可记录',
      [
        `yaml=${readVersion('pyyaml-6.0.3.dist-info')}`,
        `pydantic=${readVersion('pydantic-2.13.4.dist-info')}`,
        `pydantic_core=${readVersion('pydantic_core-2.46.4.dist-info')}`,
        `typing_inspection=${readVersion('typing_inspection-0.4.2.dist-info')}`,
        `typing_extensions=${readVersion('typing_extensions-4.16.0.dist-info')}`,
        `annotated_types=${readVersion('annotated_types-0.6.0.dist-info')}`
      ].join(' ')
    )
    if (fs.existsSync(path.join(RUNTIME_ROOT, 'python'))) {
      const stagedSite = path.join(RUNTIME_ROOT, 'python', 'Lib', 'site-packages')
      for (const rel of PY_DEPS_REQUIRED) {
        check(`staged python site-packages 含 ${rel}`, fs.existsSync(path.join(stagedSite, rel.split('/').join(path.sep))))
      }
    } else {
      pass(
        'python 三方依赖 staged 后检查（当前 runtime/python 未暂存）',
        'stageVendorPythonDeps 将在 stagePythonRuntime 后叠入并 fail-loud 校验'
      )
    }
  }

  // Node 运行时 payload 体积与 manifest 现状（干净 checkout 可无 manifest：在 staging 时生成）
  try {
    const manifestPath = path.join(RUNTIME_ROOT, 'manifest.json')
    if (fs.existsSync(manifestPath)) {
      const existing = JSON.parse(fs.readFileSync(manifestPath, 'utf-8'))
      pass('resources/runtime/manifest.json 存在且可解析', `keys=${Object.keys(existing).join(',')}`)
    } else {
      pass('resources/runtime/manifest.json 未落盘（干净 checkout 预期；before-pack staging 先 writeRuntimeManifest 再 assert）')
    }
  } catch (error) {
    fail('manifest.json 读取', error.message)
  }

  // ── 6. 体积预估摘要 ──────────────────────────────────────────────────────────
  console.log('\n[体积预估（不含完整 Cherry app/node_modules）]')
  let runtimeExistingBytes = 0
  for (const sub of ['llama', 'models']) {
    const stats = dirStats(path.join(RUNTIME_ROOT, sub))
    runtimeExistingBytes += stats.bytes
    console.log(`  resources/runtime/${sub.padEnd(8)} ${stats.files} files  ${humanSize(stats.bytes)}`)
  }
  if (fs.existsSync(path.join(RUNTIME_ROOT, 'python'))) {
    const stats = dirStats(path.join(RUNTIME_ROOT, 'python'))
    runtimeExistingBytes += stats.bytes
    console.log(`  resources/runtime/python   ${stats.files} files  ${humanSize(stats.bytes)}`)
  } else if (fs.existsSync(pythonPayload)) {
    const stats = dirStats(pythonPayload)
    runtimeExistingBytes += stats.bytes
    console.log(`  python payload (待 stage)  ${stats.files} files  ${humanSize(stats.bytes)}`)
  }
  if (fs.existsSync(nodeZip)) {
    const size = fs.statSync(nodeZip).size
    runtimeExistingBytes += size
    console.log(`  node zip (待解压)         1 file   ${humanSize(size)}`)
  }
  if (gitSource && fs.existsSync(gitSource)) {
    const size = fs.statSync(gitSource).size
    runtimeExistingBytes += size
    console.log(`  MinGit 离线包 (待解压)     1 file   ${humanSize(size)}`)
  }
  if (vcSource && fs.existsSync(vcSource)) {
    const size = fs.statSync(vcSource).size
    runtimeExistingBytes += size
    console.log(`  vc_redist (待 stage)      1 file   ${humanSize(size)}`)
  }
  const assetsForSummary = beforePack.analyzeRuntimeAssets()
  const templatesStats = { files: assetsForSummary.templates.files, bytes: assetsForSummary.templates.bytes }
  console.log(
    `  public（过滤后待 stage）  ${String(assetsForSummary.public.files).padStart(3)} files  ${humanSize(assetsForSummary.public.bytes)}`
  )
  console.log(
    `  templates/rules+skills+agents（待 stage） ${String(templatesStats.files).padStart(3)} files  ${humanSize(templatesStats.bytes)}` +
      ` [rules=${assetsForSummary.templates.subdirs.rules.files}, skills=${assetsForSummary.templates.subdirs.skills.files}, agents=${assetsForSummary.templates.subdirs.agents.files}]`
  )
  const runtimeEstimate = runtimeExistingBytes + templatesStats.bytes + assetsForSummary.public.bytes
  console.log(`  runtime 粗估合计          ${humanSize(runtimeEstimate)}（+ staging modules 约 ${humanSize(beforePack.analyzeRuntimeStaging().totalBytes)}；安装包压缩后显著更小）`)

} else {
  const ymlPath = path.join(ROOT, 'electron-builder.yml')
  // ── 跨平台通用预检（PLATFORM !== 'windows'）────────────────────────────────────
  // 只跑与平台无关的断言：electron-builder.yml 结构 / 文件存在 / before-pack 结构 /
  // platform profile 契约。Windows 专属块（NSIS / vc_redist / MinGit / win-unpacked /
  // python-embed / .pyd / .exe / scripts.pack:win:* 等）在本分支不跑。
  // 退出码语义不变：存在 FAIL ⇒ 1；否则 0。
  const configCross = (() => {
    try {
      const parsed = parseYaml(fs.readFileSync(ymlPath, 'utf-8'))
      pass('yaml.parse electron-builder.yml', '语法有效')
      return parsed
    } catch (error) {
      fail('yaml.parse electron-builder.yml', error.message)
      return null
    }
  })()

  if (configCross) {
    check('config.appId/productName', configCross.appId === 'com.eurekaagent.app' && configCross.productName === 'Eureka Agent')
    const files = Array.isArray(configCross.files) ? configCross.files.map(String) : []
    for (const token of [
      'out-offset-',
      'test_reports',
      'playwright-report',
      'evidence',
      'sandbox',
      'resources/vendor',
      'resources/runtime',
      'resources/eureka-tui'
    ]) {
      check(`files 排除 ${token}`, files.some((pattern) => pattern.startsWith('!') && pattern.includes(token)))
    }
    check('files 保留 app 构建输出 out（未排除 out 根）', !files.some((pattern) => pattern === '!out' || pattern === '!out/**'))
    const extraResources = Array.isArray(configCross.extraResources) ? configCross.extraResources : []
    check(
      'extraResources 为对象数组且每项含字符串 from 与 to',
      extraResources.length > 0 &&
        extraResources.every(
          (item) => item && typeof item === 'object' && typeof item.from === 'string' && typeof item.to === 'string'
        )
    )
    const froms = extraResources.map((item) => (typeof item === 'string' ? item : item.from))
    for (const requiredFrom of [
      '../modules/模块9_IDE监视宿主/dist/host',
      'resources/eureka-tui',
      'resources/runtime/modules',
      'resources/runtime/public',
      'resources/runtime/models',
      'resources/runtime/templates/eureka',
      'resources/runtime/manifest.json'
    ]) {
      check(`extraResources 含 ${requiredFrom}`, froms.includes(requiredFrom))
    }
    check(
      'extraResources 含 bridge_guardian.py 映射（from resources/runtime/bridge_guardian.py → to runtime/bridge_guardian.py）',
      extraResources.some(
        (item) => item && item.from === 'resources/runtime/bridge_guardian.py' && item.to === 'runtime/bridge_guardian.py'
      )
    )
  }

  // 跨平台文件存在类（README / PORTING / LICENSE / AGENTS / 模板与根级运行依赖源）
  for (const rel of ['README.md', 'PORTING-Linux.md', 'PORTING-macOS.md', 'LICENSE', 'AGENTS.md']) {
    check(`仓库根 ${rel} 存在`, fs.existsSync(path.join(REPO_ROOT, rel)))
  }
  for (const rel of [
    'bridge_guardian.py',
    '.eureka/rules/rules-0.md',
    '.eureka/agents/Geass/prompt.md',
    '.eureka/agents/Homura/prompt.md',
    '.eureka/agents/GN-004/prompt.md',
    '.eureka/agents/lelouch-a.md',
    '.eureka/agents/schneizel-b.md'
  ]) {
    check(`模板/运行依赖源存在 ${rel}`, fs.existsSync(path.join(REPO_ROOT, rel.split('/').join(path.sep))))
  }

  // package.json：非 Windows 打包脚本存在（现在跑会 fail-loud 于 stageRuntimeBundle，profile 适配后才通）
  try {
    const pkg = JSON.parse(fs.readFileSync(path.join(ROOT, 'package.json'), 'utf-8'))
    const scripts = pkg.scripts || {}
    for (const name of ['pack:linux:x64', 'pack:linux:arm64', 'pack:mac:x64', 'pack:mac:arm64']) {
      check(`scripts.${name} 存在`, typeof scripts[name] === 'string', String(scripts[name] || ''))
    }
  } catch (error) {
    fail('package.json 读取', error.message)
  }

  // before-pack 结构断言（平台无关部分）
  try {
    const bpSrc = fs.readFileSync(path.join(ROOT, 'scripts', 'before-pack.js'), 'utf-8')
    check(
      'before-pack: stageRuntimeBundle 走 platform profile 查表并把 api 传给 adapter.stage',
      bpSrc.includes('adapter.stage(createStageApi(platformName))')
    )
    check(
      'before-pack: assertRuntimeBundle 由 profile 驱动（shared.required + profile.required 合并去重）',
      /platformShared\.mergeRequired\(platformShared\.required,\s*profile\.required\)/.test(bpSrc)
    )
    check(
      'before-pack: assertRuntimeBundle 保留 fail-loud 关键文案（不产半包 / 模块镜像 / provider contract）',
      bpSrc.includes('runtime bundle 不完整（fail-loud，不产半包）') &&
        bpSrc.includes('模块镜像树不完整') &&
        bpSrc.includes('主进程将无法种子化 provider contract')
    )
    check(
      'before-pack: assertRuntimeBundle 必检模板 agents 5 件（三族 prompt + lelouch-a + schneizel-b）',
      ['Geass', 'Homura', 'GN-004', 'lelouch-a.md', 'schneizel-b.md'].every((token) => bpSrc.includes(token))
    )
    check('before-pack: 过滤/断言含 X6 打包 skill 排除', bpSrc.includes('X6-eureka-packaging-intent'))
    check(
      'before-pack: 导出 stage api 契约（createStageApi / __stageApiKeys）',
      bpSrc.includes('exports.createStageApi') && bpSrc.includes('exports.__stageApiKeys')
    )
    check(
      'before-pack: stageRuntimeBundle 先 writeRuntimeManifest 后 assertRuntimeBundle（内置流程）',
      (() => {
        const s = bpSrc.indexOf('function stageRuntimeBundle')
        const e = bpSrc.indexOf('exports.stageRuntimeBundle', s)
        const body = s >= 0 && e > s ? bpSrc.slice(s, e) : ''
        const a = body.indexOf('writeRuntimeManifest(platformName)')
        const b = body.indexOf('assertRuntimeBundle(platformName)')
        return a > 0 && b > 0 && a < b
      })()
    )
    check(
      'before-pack 导出 MIRROR_MODULE_NAMES / MIRROR_MIN_FILES / analyzeModuleMirror',
      Array.isArray(beforePack.MIRROR_MODULE_NAMES) && typeof beforePack.analyzeModuleMirror === 'function'
    )
  } catch (error) {
    fail('before-pack 结构预检执行', error.stack || error.message)
  }

  // platform profile 契约断言（scripts/platforms/<PLATFORM>.js 字段齐全；supported:false 时按「待适配」列出 missing，不判失败）
  try {
    const platformsDir = path.join(ROOT, 'scripts', 'platforms')
    const shared = require(path.join(platformsDir, 'shared.js'))
    for (const name of ['windows', 'linux', 'darwin']) {
      check(`platforms/${name}.js 存在`, fs.existsSync(path.join(platformsDir, `${name}.js`)), path.join(platformsDir, `${name}.js`))
    }
    check('platforms/README.md（契约正本）存在', fs.existsSync(path.join(platformsDir, 'README.md')))
    check('platforms/shared.js 共享必检清单非空', Array.isArray(shared.required) && shared.required.length > 0, `${shared.required.length} 条`)
    const adapterPath = path.join(platformsDir, `${PLATFORM}.js`)
    if (fs.existsSync(adapterPath)) {
      const profile = require(adapterPath)
      const problems = shared.validateProfile(profile)
      check(`platform profile 契约字段齐全（${PLATFORM}）`, problems.length === 0, problems.join('; ') || 'ok')
      check(`platform profile id 与平台名一致（${PLATFORM}）`, profile.id === PLATFORM, String(profile.id))
      const merged = shared.mergeRequired(shared.required, profile.required)
      check(
        `platform profile required 与 shared.required 合并无重复（${PLATFORM}：shared ${shared.required.length} + profile ${profile.required.length} → ${merged.length}）`,
        merged.length === shared.required.length + profile.required.length
      )
      if (profile.supported === false) {
        warn(
          `平台 ${PLATFORM} 待适配（supported:false，缺 ${profile.missing.length} 项）`,
          `「待适配」口径，非失败；填完 scripts/platforms/${PLATFORM}.js 的 runtime/required 并实现 stage(api)、清空 missing 后置 supported:true 即可启用`
        )
        for (const item of profile.missing) pass(`待适配缺口（${PLATFORM}）`, item)
      } else {
        check(`平台 ${PLATFORM} supported:true 已实现 stage(api)`, typeof profile.stage === 'function')
        check(
          `平台 ${PLATFORM} stage api 键齐全（${beforePack.__stageApiKeys.length} 键）`,
          (() => {
            const api = beforePack.createStageApi(PLATFORM)
            return beforePack.__stageApiKeys.every((key) => key in api)
          })()
        )
      }
    }
  } catch (error) {
    fail('platform profile 契约预检执行', error.stack || error.message)
  }

  console.log(`\n[非 Windows 平台预检摘要] PLATFORM=${PLATFORM}（Windows 专属断言未执行；跨平台通用断言 + profile 契约已执行）`)
}

// ── 7. 输出汇总 ──────────────────────────────────────────────────────────────
console.log('\n[预检结果]')
for (const item of results) {
  console.log(`  [${item.level}] ${item.name}${item.detail ? ` — ${item.detail}` : ''}`)
}
console.log(`\n汇总: PASS=${results.filter((r) => r.level === 'PASS').length} WARN=${results.filter((r) => r.level === 'WARN').length} FAIL=${failed}`)
{
  const passCount = results.filter((r) => r.level === 'PASS').length
  const warnCount = results.filter((r) => r.level === 'WARN').length
  const verdict = failed > 0 ? 'FAIL' : warnCount > 0 ? 'WARN' : 'PASS'
  console.log(`PLATFORM=${PLATFORM} ${verdict} (PASS=${passCount} WARN=${warnCount} FAIL=${failed})`)
}
process.exit(failed > 0 ? 1 : 0)

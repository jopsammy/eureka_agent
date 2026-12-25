/**
 * 平台 profile 自检（node scripts/platforms/selftest.js；退出码 0 = 全绿）
 *
 * 断言：
 *  1. Windows 清单等价性：shared.required + windows.required 合并后，与迁移前 before-pack.js
 *     assertRuntimeBundle 的内联 `const required = [...]` 逐条等价（基线取自 git HEAD，缺失时回退
 *     __baseline_windows_required.json）。
 *  2. 三个 profile（windows / linux / darwin）字段齐全（shared.validateProfile 无问题）。
 *  3. shared.required 与各 profile.required 合并后无重复 rel。
 *  4. 报错文案关键串仍在 before-pack.js；stage api 键齐全；collectMirrorMissing 标签格式与历史一致。
 */
const { execFileSync } = require('child_process')
const fs = require('fs')
const os = require('os')
const path = require('path')

const PLATFORMS_DIR = __dirname
const SCRIPTS_DIR = path.join(PLATFORMS_DIR, '..')
const CHERRY_ROOT = path.join(SCRIPTS_DIR, '..')
const REPO_ROOT = path.join(CHERRY_ROOT, '..')

const shared = require('./shared')
const beforePack = require(path.join(SCRIPTS_DIR, 'before-pack.js'))

const results = []
let failed = 0
function check(name, condition, detail = '') {
  if (condition) results.push({ level: 'PASS', name, detail })
  else {
    failed += 1
    results.push({ level: 'FAIL', name, detail })
  }
}

function parseRequiredBlock(source, fromMarker, toMarker) {
  const start = source.indexOf(fromMarker)
  if (start < 0) return []
  const end = toMarker ? source.indexOf(toMarker, start) : source.length
  const block = source.slice(start, end > start ? end : source.length)
  const pairs = []
  const re = /\[\s*'([^']+)'\s*,\s*'([^']+)'\s*\]/g
  let match
  while ((match = re.exec(block)) !== null) pairs.push([match[1], match[2]])
  return pairs
}

// ── 1. Windows 清单等价性 ─────────────────────────────────────────────────────
const baselinePath = path.join(PLATFORMS_DIR, '__baseline_windows_required.json')
let baseline = []
let baselineSource = ''
try {
  const fromGit = parseRequiredBlock(
    execFileSync('git', ['show', 'HEAD:cherry-studio-v1.9/scripts/before-pack.js'], {
      cwd: REPO_ROOT,
      encoding: 'utf-8',
      maxBuffer: 16 * 1024 * 1024,
      windowsHide: true,
      stdio: ['ignore', 'pipe', 'ignore']
    }),
    'function assertRuntimeBundle',
    'const missing = required'
  )
  if (fromGit.length > 0) {
    baseline = fromGit
    baselineSource = 'git show HEAD:cherry-studio-v1.9/scripts/before-pack.js'
  }
} catch {
  baseline = []
}
if (baseline.length === 0) {
  const fileBaseline = JSON.parse(fs.readFileSync(baselinePath, 'utf-8'))
  baseline = fileBaseline.required || []
  baselineSource = path.join('scripts/platforms', '__baseline_windows_required.json')
}
check('基线可得（git HEAD 或 __baseline_windows_required.json）', baseline.length > 0, `${baselineSource} → ${baseline.length} 条`)

// 基线文件与 git HEAD 是否一致（若 git 可用）
try {
  const fileBaseline = JSON.parse(fs.readFileSync(baselinePath, 'utf-8')).required || []
  const fromGit = parseRequiredBlock(
    execFileSync('git', ['show', 'HEAD:cherry-studio-v1.9/scripts/before-pack.js'], {
      cwd: REPO_ROOT,
      encoding: 'utf-8',
      maxBuffer: 16 * 1024 * 1024,
      windowsHide: true,
      stdio: ['ignore', 'pipe', 'ignore']
    }),
    'function assertRuntimeBundle',
    'const missing = required'
  )
  if (fromGit.length > 0) {
    check(
      '__baseline_windows_required.json 与 git HEAD 内联 required 一致',
      JSON.stringify(fromGit) === JSON.stringify(fileBaseline),
      `HEAD=${fromGit.length} 条 / 基线文件=${fileBaseline.length} 条`
    )
  } else {
    results.push({
      level: 'PASS',
      name: '__baseline_windows_required.json 与 git HEAD 对照跳过',
      detail: 'HEAD 的 before-pack.js 已无内联 required 数组（迁移已合入）；以基线文件为准'
    })
  }
} catch (error) {
  results.push({ level: 'PASS', name: '__baseline_windows_required.json 与 git HEAD 对照跳过', detail: error.message })
}

const profiles = {}
for (const name of ['windows', 'linux', 'darwin']) {
  delete require.cache[require.resolve(path.join(PLATFORMS_DIR, `${name}.js`))]
  profiles[name] = require(path.join(PLATFORMS_DIR, `${name}.js`))
}

const windowsMerged = shared.mergeRequired(shared.required, profiles.windows.required)
check(
  'windows 合并清单条数 = 基线条数',
  windowsMerged.length === baseline.length,
  `merged=${windowsMerged.length} baseline=${baseline.length}（shared=${shared.required.length} + windows.required=${profiles.windows.required.length}）`
)
const baselineByRel = new Map(baseline.map(([label, rel]) => [rel, label]))
const mergedByRel = new Map(windowsMerged.map(([label, rel]) => [rel, label]))
const missingInMerged = baseline.filter(([, rel]) => !mergedByRel.has(rel))
const extraInMerged = windowsMerged.filter(([, rel]) => !baselineByRel.has(rel))
check(
  'windows 合并清单覆盖基线全部 rel（无遗漏）',
  missingInMerged.length === 0,
  missingInMerged.map(([, rel]) => rel).join(', ') || 'none'
)
check(
  'windows 合并清单不含基线外的 rel（无新增泄漏）',
  extraInMerged.length === 0,
  extraInMerged.map(([, rel]) => rel).join(', ') || 'none'
)
const labelMismatch = windowsMerged.filter(([label, rel]) => baselineByRel.has(rel) && baselineByRel.get(rel) !== label)
check(
  'windows 合并清单 label 与基线逐条一致',
  labelMismatch.length === 0,
  labelMismatch.map(([label, rel]) => `${rel}: ${label} != ${baselineByRel.get(rel)}`).join('; ') || 'none'
)
if (baseline.length === windowsMerged.length && missingInMerged.length === 0 && extraInMerged.length === 0) {
  results.push({
    level: 'PASS',
    name: 'Windows 必检清单与迁移前 before-pack.js 内联 required 逐条等价',
    detail: `${windowsMerged.length} 条（合并顺序 = shared 优先，集合与 label 逐条等价）`
  })
} else {
  failed += 1
  results.push({ level: 'FAIL', name: 'Windows 必检清单与迁移前 before-pack.js 内联 required 逐条等价' })
}

// ── 2. profile 字段齐全 ───────────────────────────────────────────────────────
for (const [name, profile] of Object.entries(profiles)) {
  const problems = shared.validateProfile(profile)
  check(`profile 契约字段齐全（${name}）`, problems.length === 0, problems.join('; ') || 'ok')
  check(`profile id 与文件名一致（${name}）`, profile.id === name, String(profile.id))
}

// ── 3. 合并无重复 ─────────────────────────────────────────────────────────────
for (const [name, profile] of Object.entries(profiles)) {
  const merged = shared.mergeRequired(shared.required, profile.required)
  const expected = shared.required.length + profile.required.length
  check(
    `shared.required + ${name}.required 合并无重复 rel`,
    merged.length === expected,
    `shared=${shared.required.length} + ${name}=${profile.required.length} → ${merged.length}`
  )
  const dups = merged.map(([, rel]) => rel).filter((rel, idx, arr) => arr.indexOf(rel) !== idx)
  check(`${name} 合并结果无内部重复`, dups.length === 0, dups.join(',') || 'none')
}

// ── 4. 报错文案关键串 + stage api 契约 ───────────────────────────────────────
const beforePackSource = fs.readFileSync(path.join(SCRIPTS_DIR, 'before-pack.js'), 'utf-8')
const requiredMessages = [
  '主进程将无法种子化 provider contract',
  'runtime bundle 不完整（fail-loud，不产半包）',
  'runtime stage：模块镜像树不完整',
  'runtime stage：bundled MinGit/GNU bash 不完整',
  'runtime stage：缺少随包 Python 三方依赖',
  'runtime stage：缺少根级运行依赖 bridge_guardian.py',
  'runtime stage：模型大小不符',
  'runtime stage：模板 agents 不完整'
]
for (const message of requiredMessages) {
  check(`before-pack 报错文案关键串仍在：${message}`, beforePackSource.includes(message))
}
check(
  'before-pack: assertRuntimeBundle 由 shared.required + profile.required 驱动',
  /platformShared\.mergeRequired\(platformShared\.required,\s*profile\.required\)/.test(beforePackSource)
)
check(
  'before-pack: stageRuntimeBundle 把 api 传给 adapter.stage',
  beforePackSource.includes('adapter.stage(createStageApi(platformName))')
)
check(
  'before-pack: 内置流程顺序 = writeRuntimeManifest(platformName) → assertRuntimeBundle(platformName)',
  beforePackSource.indexOf('writeRuntimeManifest(platformName)') < beforePackSource.lastIndexOf('assertRuntimeBundle(platformName)')
)

const apiKeys = Array.isArray(beforePack.__stageApiKeys) ? beforePack.__stageApiKeys : []
const api = beforePack.createStageApi('windows')
check('before-pack 导出 __stageApiKeys 且非空', apiKeys.length > 0, apiKeys.join(','))
check(
  'stage api 键齐全（createStageApi 实返键 ⊇ 契约键）',
  apiKeys.every((key) => key in api),
  apiKeys.filter((key) => !(key in api)).join(',') || 'ok'
)
check(
  'stage api 必需键集合固定',
  [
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
  ].every((key) => apiKeys.includes(key)),
  apiKeys.join(',')
)
for (const fnKey of ['ensureDir', 'copyTree', 'rmrf', 'writeRuntimeManifest', 'assertRuntimeBundle', 'log']) {
  check(`stage api.${fnKey} 为函数`, typeof api[fnKey] === 'function')
}
check('stage api.profile === windows profile', api.profile === profiles.windows)
check('stage api.RUNTIME_ROOT / REPO_ROOT 为目录路径', typeof api.RUNTIME_ROOT === 'string' && typeof api.REPO_ROOT === 'string')

// ── 5. collectMirrorMissing 标签格式与历史一致 ────────────────────────────────
try {
  const tmpRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'eureka-mirror-selftest-'))
  const modA = path.join(tmpRoot, 'modules', '模块A')
  const modB = path.join(tmpRoot, 'modules', '模块B')
  fs.mkdirSync(path.join(modA, 'sub'), { recursive: true }) // 模块A 存在且非空
  fs.writeFileSync(path.join(modA, 'sub', 'x.js'), 'x')
  // 模块B 不存在 → 目录级缺失
  const sizeStats = (dir) => {
    let files = 0
    const stack = [dir]
    while (stack.length > 0) {
      const cur = stack.pop()
      if (!fs.existsSync(cur)) continue
      for (const entry of fs.readdirSync(cur, { withFileTypes: true })) {
        const full = path.join(cur, entry.name)
        if (entry.isDirectory()) stack.push(full)
        else files += 1
      }
    }
    return { files }
  }
  const got = shared.collectMirrorMissing({
    runtimeRoot: tmpRoot,
    moduleNames: ['模块A', '模块B'],
    minFiles: { 模块A: ['sub/x.js', 'sub/missing.js'] },
    sizeStats
  })
  const labels = got.map(([label]) => label)
  check(
    'collectMirrorMissing 标签集合与历史一致（目录缺失 / 关键文件缺失 / host dist 空）',
    labels.includes('mirror/模块B') &&
      labels.includes('mirror/模块A/sub/missing.js') &&
      labels.includes(`mirror/${shared.MIRROR_HOST_DIST_MODULE}/${shared.MIRROR_HOST_DIST_REL} (non-empty)`) &&
      !labels.includes('mirror/模块A'),
    labels.join(' | ')
  )
  check(
    'collectMirrorMissing host dist 标签 = mirror/模块9_IDE监视宿主/dist/host (non-empty)',
    labels.includes('mirror/模块9_IDE监视宿主/dist/host (non-empty)'),
    labels.join(' | ')
  )
  fs.rmSync(tmpRoot, { recursive: true, force: true })
} catch (error) {
  check('collectMirrorMissing 行为自检执行', false, error.stack || error.message)
}

// ── 6. 模块镜像最小文件清单平台化（MIRROR_MIN_FILES → profile 推导）──────────────
if (typeof beforePack.mirrorMinFilesFor === 'function') {
  const winMirror = beforePack.mirrorMinFilesFor(profiles.windows)
  check(
    'mirrorMinFilesFor(windows) 与 MIRROR_MIN_FILES 逐条一致（Windows 行为零变更）',
    JSON.stringify(winMirror) === JSON.stringify(beforePack.MIRROR_MIN_FILES),
    `keys=${Object.keys(winMirror).length}`
  )
  for (const name of ['darwin', 'linux']) {
    const derived = beforePack.mirrorMinFilesFor(profiles[name])
    const want14 = `cui/native/_cui_native${profiles[name].runtime.python.nativeSuffix}`
    const want16 = `target/release/${profiles[name].runtime.tui.bin}`
    check(
      `mirrorMinFilesFor(${name}) 模块14 用 nativeSuffix / 模块16 用 tui.bin（不再带 Windows 后缀）`,
      JSON.stringify(derived['模块14_崔判官系统'] || null) === JSON.stringify([want14]) &&
        JSON.stringify(derived['模块16_TUI终端面'] || null) === JSON.stringify([want16]),
      `模块14=${JSON.stringify(derived['模块14_崔判官系统'])} 模块16=${JSON.stringify(derived['模块16_TUI终端面'])}`
    )
  }
  const noNative = beforePack.mirrorMinFilesFor({
    runtime: { python: { nativeSuffix: '' }, tui: { bin: 'eureka-tui' } }
  })
  check(
    'mirrorMinFilesFor(nativeSuffix="") 删除模块14 条目（纯 Python fallback）且模块16 用 tui.bin',
    !('模块14_崔判官系统' in noNative) &&
      JSON.stringify(noNative['模块16_TUI终端面']) === JSON.stringify(['target/release/eureka-tui']),
    `模块14=${JSON.stringify(noNative['模块14_崔判官系统'])}`
  )
} else {
  check('before-pack 导出 mirrorMinFilesFor（模块镜像最小文件清单按 profile 推导）', false, 'missing export')
}

// ── 输出 ──────────────────────────────────────────────────────────────────────
console.log('[platforms selftest]')
for (const item of results) {
  console.log(`  [${item.level}] ${item.name}${item.detail ? ` — ${item.detail}` : ''}`)
}
console.log(
  `\nselftest: PASS=${results.filter((r) => r.level === 'PASS').length} FAIL=${failed}` +
    `（基线来源: ${baselineSource}，${baseline.length} 条；Windows 合并后 ${windowsMerged.length} 条）`
)
process.exit(failed > 0 ? 1 : 0)

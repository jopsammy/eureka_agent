// 平台 profile —— 跨平台共享部分（scripts/platforms 契约正本见 README.md）
//
// 本文件只放「任何平台都必须随包」的条目与共用 helper；平台专属条目（解释器 / 可执行后缀 /
// native 包 / 安装器等）写在各平台 <os>.js 的 runtime 与 required 里。
//
// 条目格式（与 before-pack.js 的 assertRuntimeBundle 兼容）：
//   ['<label>', '<相对 RUNTIME_ROOT 的路径>']
// 路径一律用 '/' 分隔（before-pack 负责按平台 path.sep 转换）。
const fs = require('fs')
const path = require('path')

// ── 跨平台共享必检清单（RUNTIME_ROOT 相对路径）───────────────────────────────
// 这些条目与平台无关：缺任一条，任何平台的 runtime bundle 都是半包。
const required = [
  ['runtime root bridge_guardian', 'bridge_guardian.py'],
  ['modules/模块0', 'modules/模块0_核适配层/u0_http_bridge.py'],
  ['modules/模块i', 'modules/模块i_EurekaProkaryon/__init__.py'],
  ['modules/模块i server', 'modules/模块i_EurekaProkaryon/session/server.py'],
  ['modules/模块i provider_contract', 'modules/模块i_EurekaProkaryon/contracts/provider_contract.json'],
  ['modules/模块17 anyaforger_public', 'modules/模块17_anyaforger-system/anyaforger_public.py'],
  ['modules/模块17 state_envelope', 'modules/模块17_anyaforger-system/state_envelope.py'],
  ['modules/模块3 projection', 'modules/模块3_控制面闸门/data/capability_semantics.projection.json'],
  ['modules/模块13 ui dist', 'modules/模块13_Homura-s-gun锚点契约/ui/dist/index.js'],
  ['modules/模块14 cold_start_v2', 'modules/模块14_崔判官系统/cui/f1/snapshots/cold_start_v2.json'],
  ['public/schema', 'public/schema'],
  ['model', 'models/qwen2.5-0.5b-instruct-q3_k_m.gguf'],
  ['manifest', 'manifest.json']
]

// ── 模块镜像树必检（P-31 B：只读镜像，不改变运行时加载路径）────────────────────
// 单点 helper：条目名 / 单位 / 标签格式与历史 before-pack.js 内联实现逐字一致
// （label: `mirror/<模块>`、`mirror/<模块> (non-empty)`、`mirror/<模块>/<rel>`，末尾追加 host dist）。
const MIRROR_HOST_DIST_MODULE = '模块9_IDE监视宿主'
const MIRROR_HOST_DIST_REL = 'dist/host'

function collectMirrorMissing(opts = {}) {
  const {
    runtimeRoot,
    moduleNames = [],
    minFiles = {},
    sizeStats,
    hostDistModule = MIRROR_HOST_DIST_MODULE,
    hostDistRel = MIRROR_HOST_DIST_REL
  } = opts
  if (typeof sizeStats !== 'function') {
    throw new Error('collectMirrorMissing：缺少 sizeStats 函数（由 before-pack 注入 runtimeSizeStats）')
  }
  const missing = []
  const mirrorModulesRoot = path.join(runtimeRoot, 'modules')
  for (const name of moduleNames) {
    const modDir = path.join(mirrorModulesRoot, name)
    if (!fs.existsSync(modDir)) {
      missing.push([`mirror/${name}`, modDir])
      continue
    }
    const stats = sizeStats(modDir)
    if (stats.files === 0) missing.push([`mirror/${name} (non-empty)`, modDir])
    for (const rel of minFiles[name] || []) {
      const abs = path.join(modDir, rel.split('/').join(path.sep))
      if (!fs.existsSync(abs)) missing.push([`mirror/${name}/${rel}`, abs])
    }
  }
  const hostDistDir = path.join(mirrorModulesRoot, hostDistModule, ...hostDistRel.split('/'))
  if (!fs.existsSync(hostDistDir) || sizeStats(hostDistDir).files === 0) {
    missing.push([`mirror/${hostDistModule}/${hostDistRel} (non-empty)`, hostDistDir])
  }
  return missing
}

// ── profile 契约校验（preflight / selftest 共用判据）────────────────────────────
const PROFILE_FIELDS = ['id', 'supported', 'missing', 'manifestPlatform', 'runtime', 'required', 'stage']
const RUNTIME_FIELDS = ['python', 'node', 'git', 'llama', 'tui', 'installer']
const RUNTIME_SUB_FIELDS = {
  python: ['dir', 'bin', 'sitePackages', 'nativeSuffix', 'pth'],
  node: ['dir', 'bin'],
  git: ['dir', 'bin', 'required', 'extras'],
  llama: ['backends', 'bin'],
  tui: ['bin'],
  installer: [] // 允许 {}；vcRedist 为可选子字段（仅 Windows 等需要离线 VC++ 安装器的平台填）
}

function isStringArray(value) {
  return Array.isArray(value) && value.every((item) => typeof item === 'string')
}

/** 返回问题清单（空数组 = profile 契约齐备）。 */
function validateProfile(profile) {
  const problems = []
  if (!profile || typeof profile !== 'object') return ['profile 不是对象（module.exports 必须是对象）']
  for (const field of PROFILE_FIELDS) {
    if (!(field in profile)) problems.push(`缺字段 ${field}`)
  }
  if (typeof profile.id !== 'string' || !profile.id) problems.push('id 必须是非空字符串')
  if (typeof profile.supported !== 'boolean') problems.push('supported 必须是布尔值')
  if (!isStringArray(profile.missing)) problems.push('missing 必须是 string[]')
  else if (profile.supported === false && profile.missing.length === 0) problems.push('supported:false 时 missing 必须非空（列出缺口）')
  else if (profile.supported === true && profile.missing.length > 0) problems.push('supported:true 时 missing 必须清空')
  if (typeof profile.manifestPlatform !== 'string' || !profile.manifestPlatform) problems.push('manifestPlatform 必须是非空字符串')

  if (Array.isArray(profile.required)) {
    const seen = new Set()
    for (const entry of profile.required) {
      if (!Array.isArray(entry) || entry.length !== 2 || typeof entry[0] !== 'string' || typeof entry[1] !== 'string') {
        problems.push(`required 条目必须是 [label, rel] 二元字符串组：${JSON.stringify(entry)}`)
        continue
      }
      if (seen.has(entry[1])) problems.push(`required 内 rel 重复：${entry[1]}`)
      seen.add(entry[1])
    }
  } else if ('required' in profile) {
    problems.push('required 必须是 [label, rel][] 数组')
  }

  if (profile.stage !== null && typeof profile.stage !== 'function') problems.push('stage 必须是函数或 null')
  if (profile.supported === true && profile.stage === null && profile.id !== 'windows') {
    problems.push('supported:true 且 stage:null：非 Windows 平台必须实现 stage(api)（否则会走 before-pack 内置 Windows 流程）')
  }

  const runtime = profile.runtime
  if (!runtime || typeof runtime !== 'object') {
    problems.push('runtime 必须是对象')
    return problems
  }
  for (const key of RUNTIME_FIELDS) {
    if (!(key in runtime)) problems.push(`runtime.${key} 缺失`)
  }
  for (const [key, subFields] of Object.entries(RUNTIME_SUB_FIELDS)) {
    const sub = runtime[key]
    if (!sub) continue
    if (typeof sub !== 'object') {
      problems.push(`runtime.${key} 必须是对象`)
      continue
    }
    for (const field of subFields) {
      if (!(field in sub)) problems.push(`runtime.${key}.${field} 缺失`)
    }
  }
  const rt = runtime
  const requireString = (value, label) => {
    if (typeof value !== 'string' || !value) problems.push(`${label} 必须是非空字符串`)
  }
  if (rt.python && typeof rt.python === 'object') {
    requireString(rt.python.dir, 'runtime.python.dir')
    requireString(rt.python.bin, 'runtime.python.bin')
    requireString(rt.python.sitePackages, 'runtime.python.sitePackages')
    if (!('nativeSuffix' in rt.python) || typeof rt.python.nativeSuffix !== 'string') {
      problems.push('runtime.python.nativeSuffix 必须是字符串（无 native 后缀的运行时填 ""）')
    }
    if (!('pth' in rt.python) || (rt.python.pth !== null && typeof rt.python.pth !== 'string')) {
      problems.push('runtime.python.pth 必须是字符串或 null（无 ._pth 的运行时填 null）')
    }
  }
  if (rt.node && typeof rt.node === 'object') {
    requireString(rt.node.dir, 'runtime.node.dir')
    requireString(rt.node.bin, 'runtime.node.bin')
  }
  if (rt.git && typeof rt.git === 'object') {
    requireString(rt.git.dir, 'runtime.git.dir')
    requireString(rt.git.bin, 'runtime.git.bin')
    if (typeof rt.git.required !== 'boolean') problems.push('runtime.git.required 必须是布尔值（是否要求随包 git）')
    if (!isStringArray(rt.git.extras)) problems.push('runtime.git.extras 必须是 string[]（无附加随包目录填 []）')
  }
  if (rt.llama && typeof rt.llama === 'object') {
    if (!isStringArray(rt.llama.backends) || rt.llama.backends.length === 0) {
      problems.push('runtime.llama.backends 必须是非空 string[]（如 ["cpu","cuda","vulkan"]）')
    }
    requireString(rt.llama.bin, 'runtime.llama.bin')
  }
  if (rt.tui && typeof rt.tui === 'object') {
    requireString(rt.tui.bin, 'runtime.tui.bin')
  }
  if (rt.installer && typeof rt.installer === 'object') {
    const vc = rt.installer.vcRedist
    if (vc !== undefined) {
      if (!vc || typeof vc !== 'object') problems.push('runtime.installer.vcRedist 必须是对象或省略')
      else {
        requireString(vc.path, 'runtime.installer.vcRedist.path')
        if (typeof vc.minBytes !== 'number' || !(vc.minBytes > 0)) {
          problems.push('runtime.installer.vcRedist.minBytes 必须是正数（字节）')
        }
      }
    }
  }
  return problems
}

/**
 * 合并「共享必检 + 平台专属必检」并按 rel 去重（先出现者保留，顺序 = shared 优先）。
 * 返回新的 [label, rel][] 数组。
 */
function mergeRequired(...lists) {
  const out = []
  const seen = new Set()
  for (const list of lists) {
    for (const entry of list || []) {
      if (!Array.isArray(entry) || entry.length < 2) {
        throw new Error(`mergeRequired：条目必须是 [label, rel]：${JSON.stringify(entry)}`)
      }
      const rel = entry[1]
      if (seen.has(rel)) continue
      seen.add(rel)
      out.push([entry[0], rel])
    }
  }
  return out
}

module.exports = {
  required,
  MIRROR_HOST_DIST_MODULE,
  MIRROR_HOST_DIST_REL,
  collectMirrorMissing,
  PROFILE_FIELDS,
  RUNTIME_FIELDS,
  RUNTIME_SUB_FIELDS,
  validateProfile,
  mergeRequired
}

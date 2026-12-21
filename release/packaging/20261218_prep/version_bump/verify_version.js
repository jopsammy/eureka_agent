const fs = require('fs')
const path = require('path')

const root = process.argv[2] || process.cwd()
const semver = require(path.join(root, 'node_modules', 'semver'))
const pkgPath = path.join(root, 'package.json')
const raw = fs.readFileSync(pkgPath, 'utf-8')
const pkg = JSON.parse(raw)

const out = {
  semver_valid_100a: semver.valid('1.0.0-a'),
  semver_valid_10a: semver.valid('1.0.a'),
  semver_valid_new_version: semver.valid(pkg.version),
  name: pkg.name,
  version: pkg.version,
  packageManager: pkg.packageManager,
  json_parse_ok: true
}

const normPath = path.join(
  root,
  'node_modules',
  '.pnpm',
  'app-builder-lib@26.8.1_dmg-_0d3d1be713e47174c93fb8852dafbdd3',
  'node_modules',
  'app-builder-lib',
  'out',
  'util',
  'normalizePackageData.js'
)
const { normalizePackageData } = require(normPath)
try {
  const cloned = JSON.parse(raw)
  normalizePackageData(cloned)
  out.normalizePackageData_ok = true
  out.normalizePackageData_version = cloned.version
} catch (e) {
  out.normalizePackageData_ok = false
  out.normalizePackageData_error = String((e && e.stack) || e)
  process.exitCode = 1
}

console.log(JSON.stringify(out, null, 2))

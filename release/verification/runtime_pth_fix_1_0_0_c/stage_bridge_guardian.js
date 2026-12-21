const fs = require('fs')
const path = require('path')
const crypto = require('crypto')

const CHERRY = 'D:/eureka_agent/cherry-studio-v1.9'
const RUNTIME_ROOT = path.join(CHERRY, 'resources', 'runtime')
const bp = require(path.join(CHERRY, 'scripts', 'before-pack.js'))

if (typeof bp.stageRuntimeRootDeps !== 'function') {
  throw new Error('stageRuntimeRootDeps is not exported from before-pack.js')
}
bp.stageRuntimeRootDeps()

const staged = path.join(RUNTIME_ROOT, 'bridge_guardian.py')
const stat = fs.statSync(staged)
const sha256 = crypto.createHash('sha256').update(fs.readFileSync(staged)).digest('hex').toUpperCase()
const appVersion = JSON.parse(fs.readFileSync(path.join(CHERRY, 'package.json'), 'utf-8')).version
const component = {
  version: appVersion,
  license: 'project-internal (Eureka Agent)',
  sha256,
  size: stat.size,
  paths: ['bridge_guardian.py']
}
const manifestPath = path.join(RUNTIME_ROOT, 'manifest.json')
const manifest = JSON.parse(fs.readFileSync(manifestPath, 'utf-8'))
const next = {}
for (const [key, value] of Object.entries(manifest.components || {})) {
  next[key] = value
  if (key === 'python') next.bridge_guardian = component
}
if (!next.bridge_guardian) next.bridge_guardian = component
manifest.components = next
fs.writeFileSync(manifestPath, JSON.stringify(manifest, null, 2) + '\n', 'utf-8')
console.log(
  JSON.stringify(
    {
      staged,
      bytes: stat.size,
      sha256,
      version: appVersion,
      componentPaths: component.paths,
      manifestUpdated: true
    },
    null,
    2
  )
)

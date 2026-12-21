import test from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { dirname, join } from 'node:path'

const here = dirname(fileURLToPath(import.meta.url))
const uiRoot = join(here, '..')

function read(rel) {
  return readFileSync(join(uiRoot, rel), 'utf8')
}

test('constellation.js declares repo-root endpoint and forwards repo_root', () => {
  const src = read('src/constellation.js')
  assert.ok(
    src.includes('/api/hsg/repo-root'),
    'constellation.js must reference /api/hsg/repo-root'
  )
  assert.ok(
    src.includes('repo_root:'),
    'constellation.js must send repo_root in the open-document payload'
  )
})

test('serve.py exposes the repo-root endpoint', () => {
  const src = read('serve.py')
  assert.ok(
    src.includes('/api/hsg/repo-root'),
    'serve.py must expose GET /api/hsg/repo-root'
  )
})

test('HsgEntry.tsx reads data.repo_root and forwards it to onOpenDocument', () => {
  const src = read('react/src/components/HsgEntry.tsx')
  assert.ok(
    src.includes('data.repo_root'),
    'HsgEntry must read data.repo_root from the message'
  )
  assert.ok(
    src.includes('onOpenDocument(path, repoRoot'),
    'HsgEntry must call onOpenDocument(path, repoRoot)'
  )
})

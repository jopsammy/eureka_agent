// postMessage 唯一出口静态断言（v3 §一：frameEmitter 是 host 侧唯一 postMessage
// 调用点——任何旁路出口（直调 port.postMessage）即红，禁止合流）。
import { describe, expect, it } from 'vitest'
import * as fs from 'node:fs'
import * as path from 'node:path'

const HOST_ROOT = path.resolve(__dirname, '..')

function listTsFiles(dir: string): string[] {
  const out: string[] = []
  for (const entry of fs.readdirSync(dir, { withFileTypes: true })) {
    const full = path.join(dir, entry.name)
    if (entry.isDirectory()) {
      if (entry.name === '__tests__') continue
      out.push(...listTsFiles(full))
    } else if (/\.ts$/.test(entry.name)) {
      out.push(full)
    }
  }
  return out
}

describe('postMessage 唯一出口（frameEmitter）', () => {
  it('host/ 内除 pipeline/frameEmitter.ts 外零 postMessage 调用点', () => {
    const offenders: string[] = []
    for (const file of listTsFiles(HOST_ROOT)) {
      if (file.endsWith(path.join('pipeline', 'frameEmitter.ts'))) continue
      const lines = fs.readFileSync(file, 'utf8').split(/\r?\n/)
      lines.forEach((text, i) => {
        const trimmed = text.trim()
        if (trimmed.startsWith('//') || trimmed.startsWith('*')) return
        if (/\.postMessage\s*\(/.test(text)) offenders.push(`${file}:${i + 1} ${trimmed}`)
      })
    }
    expect(offenders).toEqual([])
  })

  it('检测能力自证：frameEmitter.ts 本身确实含 postMessage（断言非虚设）', () => {
    const content = fs.readFileSync(path.join(HOST_ROOT, 'pipeline', 'frameEmitter.ts'), 'utf8')
    expect(/\.postMessage\s*\(/.test(content)).toBe(true)
  })
})

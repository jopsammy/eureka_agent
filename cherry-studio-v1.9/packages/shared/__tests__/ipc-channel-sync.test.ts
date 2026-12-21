import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

import { describe, expect, it } from 'vitest'

const CHANNEL_KEY = 'EurekaApplyTier'
const CHANNEL_VALUE = 'eureka:apply-tier'

function readSibling(name: string): string {
  return readFileSync(fileURLToPath(new URL(`../${name}`, import.meta.url)), 'utf-8')
}

describe('IpcChannel generated .js stays in sync with .ts', () => {
  const tsSource = readSibling('IpcChannel.ts')
  const jsSource = readSibling('IpcChannel.js')

  it('both sources declare the EurekaApplyTier channel', () => {
    expect(tsSource).toContain(CHANNEL_KEY)
    expect(tsSource).toContain(CHANNEL_VALUE)
    expect(jsSource).toContain(CHANNEL_KEY)
    expect(jsSource).toContain(CHANNEL_VALUE)
  })

  it('the .js artifact contains every enum member declared in .ts', () => {
    const tsKeys = new Set(Array.from(tsSource.matchAll(/^\s*([A-Za-z0-9_]+)\s*=\s*['"]/gm), (m) => m[1]))
    const jsKeys = new Set(Array.from(jsSource.matchAll(/IpcChannel\["([^"]+)"\]/g), (m) => m[1]))
    const missing = [...tsKeys].filter((key) => !jsKeys.has(key))
    expect(missing).toEqual([])
  })

  it('the .ts enum contains every member emitted in .js (bidirectional sync)', () => {
    const tsKeys = new Set(Array.from(tsSource.matchAll(/^\s*([A-Za-z0-9_]+)\s*=\s*['"]/gm), (m) => m[1]))
    const jsKeys = new Set(Array.from(jsSource.matchAll(/IpcChannel\["([^"]+)"\]/g), (m) => m[1]))
    // 反向差集：.js 不得含 .ts 已删除/改名的多余键。
    const extra = [...jsKeys].filter((key) => !tsKeys.has(key))
    expect(extra).toEqual([])
  })
})

/**
 * f48 W4 / C4 · IpcChannel 双文件一致性（Vite 运行时权威 = `.js`；只改 `.ts` 会死键）。
 * 断言 `.ts` 枚举与 `.js` 枚举的全部键与值逐项相等（含本波新增 eureka tray/exit/test 键）。
 */
import { describe, expect, it } from 'vitest'

async function readSource(relative: string): Promise<string> {
  const fs = await vi.importActual<typeof import('node:fs')>('node:fs')
  const path = await vi.importActual<typeof import('node:path')>('node:path')
  return fs.readFileSync(path.resolve(process.cwd(), relative), 'utf8')
}

function parseTsEnum(source: string): Map<string, string> {
  const map = new Map<string, string>()
  const re = /^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*'([^']*)'\s*,?\s*$/gm
  let match: RegExpExecArray | null
  while ((match = re.exec(source)) !== null) {
    map.set(match[1], match[2])
  }
  return map
}

function parseJsEnum(source: string): Map<string, string> {
  const map = new Map<string, string>()
  const re = /^\s*IpcChannel\["([^"]+)"\]\s*=\s*"([^"]*)";\s*$/gm
  let match: RegExpExecArray | null
  while ((match = re.exec(source)) !== null) {
    map.set(match[1], match[2])
  }
  return map
}

const REQUIRED_NEW_KEYS = [
  'EurekaTray_GetHealth',
  'EurekaTray_HealthChanged',
  'EurekaTray_HideAll',
  'EurekaTray_ShowAll',
  'EurekaTest_RequestClose',
  'EurekaTest_TrayInvoke',
  'EurekaTest_ExitRequest',
  'EurekaTest_TrayDescribe',
  'EurekaTest_WindowDescribe',
  'EurekaTest_Describe'
]

describe('IpcChannel .ts / .js 双文件同步', () => {
  it('全部键与值逐项相等（含新增 eureka 键）', async () => {
    const [tsSource, jsSource] = await Promise.all([
      readSource('packages/shared/IpcChannel.ts'),
      readSource('packages/shared/IpcChannel.js')
    ])
    const ts = parseTsEnum(tsSource)
    const js = parseJsEnum(jsSource)

    expect(ts.size).toBeGreaterThan(0)
    // 键集合逐项相等（顺序不作要求：.ts/.js 既有 eureka 键插入位置不同属历史布局，非语义差异）
    expect(Array.from(js.keys()).sort()).toEqual(Array.from(ts.keys()).sort())
    for (const [key, value] of ts) {
      expect(js.get(key), `key ${key}`).toBe(value)
    }
  })

  it('本波新增 eureka tray/exit/test 键在两文件都存在且同值', async () => {
    const [tsSource, jsSource] = await Promise.all([
      readSource('packages/shared/IpcChannel.ts'),
      readSource('packages/shared/IpcChannel.js')
    ])
    const ts = parseTsEnum(tsSource)
    const js = parseJsEnum(jsSource)

    for (const key of REQUIRED_NEW_KEYS) {
      expect(ts.has(key), `ts missing ${key}`).toBe(true)
      expect(js.has(key), `js missing ${key}`).toBe(true)
      expect(js.get(key)).toBe(ts.get(key))
    }
  })
})

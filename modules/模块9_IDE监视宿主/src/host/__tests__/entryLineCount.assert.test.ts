// watcherHost.ts 薄入口 ≤100 行静态断言（v3 §2.8 防 P1 巨石复发；G-2 闭合判据③）。
// 双断言：① 行数 ≤100；② 入口只允许装配委托 import（backendPin + hostRuntime），
// 协议/引擎/管线逻辑必须下沉同目录其他文件（import 面扫描钉死）。
import { describe, expect, it } from 'vitest'
import * as fs from 'node:fs'
import * as path from 'node:path'

const ENTRY = path.resolve(__dirname, '..', 'watcherHost.ts')
const MAX_LINES = 100

describe('watcherHost 薄入口自限（v3 §2.8）', () => {
  it(`入口行数 ≤ ${MAX_LINES}`, () => {
    const lines = fs.readFileSync(ENTRY, 'utf8').split(/\r?\n/)
    // 末尾空行不计
    const effective = lines.length > 0 && lines[lines.length - 1].trim() === '' ? lines.length - 1 : lines.length
    expect(effective).toBeLessThanOrEqual(MAX_LINES)
  })

  it('入口 import 面 = 装配委托两件（逻辑下沉机械化钉死）', () => {
    const content = fs.readFileSync(ENTRY, 'utf8')
    const imports = [...content.matchAll(/^import\s.+from\s+['"]([^'"]+)['"]/gm)].map((m) => m[1])
    expect(imports.sort()).toEqual(['./engine/backendPin', './hostRuntime'].sort())
  })
})

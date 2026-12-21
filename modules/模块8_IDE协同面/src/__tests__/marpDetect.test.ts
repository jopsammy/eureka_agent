/**
 * 模块8 —— Marp 识别纯函数（通道 A）。
 *
 * 变更档：.trae/documents/20261207_模块8_Marp预览.md（模块8-20261207-01）。
 *
 * 红先证：改前无 `marpDetect` 模块 ⇒ 本文件 import 失败（RED）；实现后 GREEN。
 */
import { describe, expect, it } from 'vitest'

import { hasMarpFrontMatter, isMarpFilePath, isMarpSource } from '../marpDetect'

describe('MD-R1：路径识别 .marp.md', () => {
  it('.marp.md 命中（大小写不敏感）', () => {
    expect(isMarpFilePath('D:/ws/deck.marp.md')).toBe(true)
    expect(isMarpFilePath('D:/ws/DECK.MARP.MD')).toBe(true)
  })

  it('普通 .md / 其它扩展名 / 空路径不命中', () => {
    expect(isMarpFilePath('D:/ws/readme.md')).toBe(false)
    expect(isMarpFilePath('D:/ws/deck.marp.md.bak')).toBe(false)
    expect(isMarpFilePath('D:/ws/deck.marp')).toBe(false)
    expect(isMarpFilePath('')).toBe(false)
  })
})

describe('MD-R2：front-matter marp:true 识别（只在前导 --- 区块内）', () => {
  it('裸 true / 双引号 / 单引号 / 大写键值均命中', () => {
    expect(hasMarpFrontMatter('---\nmarp: true\n---\n\n# Slide')).toBe(true)
    expect(hasMarpFrontMatter('---\nmarp: "true"\n---\n# Slide')).toBe(true)
    expect(hasMarpFrontMatter("---\nmarp: 'true'\n---\n# Slide")).toBe(true)
    expect(hasMarpFrontMatter('---\nMARP: TRUE\n---\n# Slide')).toBe(true)
  })

  it('BOM / CRLF / 行尾注释兼容', () => {
    expect(hasMarpFrontMatter('\uFEFF---\r\nmarp: true\r\n---\r\n# Slide')).toBe(true)
    expect(hasMarpFrontMatter('---\nmarp: true # enable\n---\n# Slide')).toBe(true)
  })

  it('false / trueish / 非前导区块 / 无 front-matter 不命中', () => {
    expect(hasMarpFrontMatter('---\nmarp: false\n---\n# Slide')).toBe(false)
    expect(hasMarpFrontMatter('---\nmarp: trueish\n---\n# Slide')).toBe(false)
    expect(hasMarpFrontMatter('# Title\n\n---\nmarp: true\n---\n')).toBe(false)
    expect(hasMarpFrontMatter('---\ntheme: default\n---\n\nmarp: true\n')).toBe(false)
    expect(hasMarpFrontMatter('# just markdown\nmarp: true')).toBe(false)
    expect(hasMarpFrontMatter('')).toBe(false)
  })
})

describe('MD-R3：组合判定 isMarpSource', () => {
  it('路径或 front-matter 任一命中即为 Marp', () => {
    expect(isMarpSource('D:/ws/deck.marp.md', '# plain')).toBe(true)
    expect(isMarpSource('D:/ws/deck.md', '---\nmarp: true\n---\n# x')).toBe(true)
    expect(isMarpSource('D:/ws/deck.md', '# plain markdown')).toBe(false)
  })
})

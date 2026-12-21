/**
 * 模块8 —— 图片扩展名判定纯函数（通道 A）。
 *
 * 变更档：.trae/documents/20261205_模块8_IDE浏览图片.md（模块8-20261205-02）。
 * 口径：扩展名集合 png/jpg/jpeg/gif/webp/bmp/ico/avif/apng/svg（大小写不敏感）；
 * 去掉 path 的 `?`/`#` 查询后缀再取最后一段扩展名；空/无扩展名/点结尾 → false。
 *
 * 红先证：改前 `../imagePreview` 模块不存在 → 本文件 collect 失败。实现后转 GREEN。
 */
import { describe, expect, it } from 'vitest'

import { isImageFilePath } from '../imagePreview'

describe('imageExt-R1：受支持扩展名矩阵', () => {
  it.each([
    'a.png',
    'a.jpg',
    'a.jpeg',
    'a.gif',
    'a.webp',
    'a.bmp',
    'a.ico',
    'a.avif',
    'a.apng',
    'a.svg'
  ])('%s → true', (name) => {
    expect(isImageFilePath(name)).toBe(true)
  })
})

describe('imageExt-R2：大小写不敏感', () => {
  it.each(['A.PNG', 'A.JpG', 'a.JPEG', 'a.GIF', 'a.WebP', 'a.BMP', 'a.ICO', 'a.AVIF', 'a.APNG', 'a.SVG'])(
    '%s → true',
    (name) => {
      expect(isImageFilePath(name)).toBe(true)
    }
  )
})

describe('imageExt-R3：绝对路径 / 反斜杠 / 带目录', () => {
  it('Windows 反斜杠绝对路径 → true', () => {
    expect(isImageFilePath('D:\\ws21\\pic.png')).toBe(true)
  })
  it('正斜杠绝对路径 → true', () => {
    expect(isImageFilePath('D:/ws21/pic.jpeg')).toBe(true)
  })
  it('纯扩展名最后一段判定（目录名含点不干扰）', () => {
    expect(isImageFilePath('D:/a.b/c/image.webp')).toBe(true)
  })
})

describe('imageExt-R4：查询 / 哈希后缀剥离', () => {
  it('带 ? 查询 → true', () => {
    expect(isImageFilePath('D:/ws21/pic.png?v=2')).toBe(true)
  })
  it('带 # 锚点 → true', () => {
    expect(isImageFilePath('D:/ws21/pic.svg#icon')).toBe(true)
  })
  it('非图片带 ? 查询仍 false', () => {
    expect(isImageFilePath('D:/ws21/main.ts?x=1')).toBe(false)
  })
})

describe('imageExt-C1：非图片 / 边界', () => {
  it.each(['a.ts', 'a.md', 'a.html', 'a.txt', 'a.json', 'a.css'])('%s → false', (name) => {
    expect(isImageFilePath(name)).toBe(false)
  })
  it('无扩展名 → false', () => {
    expect(isImageFilePath('D:/ws21/Makefile')).toBe(false)
  })
  it('空路径 → false', () => {
    expect(isImageFilePath('')).toBe(false)
  })
  it('点结尾 → false', () => {
    expect(isImageFilePath('D:/ws21/weird.')).toBe(false)
  })
  it('目录名带图片扩展名但不是文件 → false（末段无扩展名）', () => {
    expect(isImageFilePath('D:/ws21/pic.png/readme')).toBe(false)
  })
})

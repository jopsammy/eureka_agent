/**
 * 模块8 HTML 预览 —— `toFileUrl` 纯函数单测（通道 A）。
 *
 * 变更档：.trae/documents/20261205_模块8_HTML预览.md（模块8-20261205-01）。
 * 口径（人类裁决 2026-12-05）：内容源 = 磁盘 file:// 绝对路径；逐段 encodeURIComponent
 * 编码特殊字符，盘符段（`D:`）保持原样；非绝对 / 空路径 → null（调用侧降级）。
 *
 * 红先证（popper-sword-coding）：本文件在改前实现上 import 失败
 * （`../htmlPreviewUrl` 模块不存在 → collect RED），改后转 GREEN。红源于
 * 「toFileUrl 机制缺位」，非测试基建缺陷——模块存在后断言均为行为断言。
 */
import { describe, expect, it } from 'vitest'

import { toFileUrl } from '../htmlPreviewUrl'

describe('HTML-R8：toFileUrl 纯函数', () => {
  it('Windows 盘符绝对路径 → file:///D:/...（反斜杠转正斜杠；盘符不编码）', () => {
    expect(toFileUrl('D:\\a\\b.html')).toBe('file:///D:/a/b.html')
    expect(toFileUrl('D:/a/b.html')).toBe('file:///D:/a/b.html')
    expect(toFileUrl('d:\\ws21\\index.htm')).toBe('file:///d:/ws21/index.htm')
  })

  it('空格 / 中文 / # / ? 逐段编码（盘符段不编码——不得出现 D%3A）', () => {
    const url = toFileUrl('D:\\my dir\\页面 #1?.html')
    expect(url).toBe('file:///D:/my%20dir/%E9%A1%B5%E9%9D%A2%20%231%3F.html')
    expect(url).not.toContain('D%3A')
  })

  it('POSIX 绝对路径正确处理为 file:///a/b', () => {
    expect(toFileUrl('/a/b.html')).toBe('file:///a/b.html')
    expect(toFileUrl('/a/my dir/b.html')).toBe('file:///a/my%20dir/b.html')
  })

  it('非绝对路径 / 空路径 → null（调用侧降级）', () => {
    expect(toFileUrl('')).toBeNull()
    expect(toFileUrl('a/b.html')).toBeNull()
    expect(toFileUrl('../x.html')).toBeNull()
    // 盘相对（盘符后非分隔符）非绝对路径 → null
    expect(toFileUrl('D:a/b.html')).toBeNull()
  })
})

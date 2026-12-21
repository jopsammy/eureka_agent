import { describe, expect, it } from 'vitest'
import {
  isUnderRoot,
  normalizePath,
  relativeToRoot,
  stripExtendedPathPrefix,
  toExtendedPathPrefixed
} from '../pathNorm'

describe('pathNorm（probe.js L52 同款 lower/正斜杠口径）', () => {
  it('反斜杠统一为正斜杠并小写化', () => {
    expect(normalizePath('D:\\Eureka_Agent\\SRC\\Main.TS')).toBe('d:/eureka_agent/src/main.ts')
  })

  it('幂等 + 折叠重复斜杠 + 去尾斜杠', () => {
    const once = normalizePath('D:/a//b/c/')
    expect(once).toBe('d:/a/b/c')
    expect(normalizePath(once)).toBe(once)
  })

  it('根盘符尾斜杠保留（C:/ 不剥成 C:）', () => {
    expect(normalizePath('C:\\')).toBe('c:/')
  })

  it('CJK 长路径纯字符串安全（无 fs 触雷面）', () => {
    const long = 'D:\\项目\\' + '很长很长的中文目录名'.repeat(30) + '\\文件.ts'
    const out = normalizePath(long)
    expect(out).toContain('项目')
    expect(out.endsWith('文件.ts')).toBe(true)
    expect(out).not.toContain('\\')
  })

  it('isUnderRoot 大小写不敏感 + 边界段不错配（root2 不属于 root）', () => {
    expect(isUnderRoot('D:\\Repo', 'd:/repo/src/a.ts')).toBe(true)
    expect(isUnderRoot('D:\\Repo', 'D:/Repo')).toBe(true)
    expect(isUnderRoot('D:\\Repo', 'd:/repo2/a.ts')).toBe(false)
  })

  it('relativeToRoot 截取相对段；不在 root 下返回 null；等于 root 返回空串', () => {
    expect(relativeToRoot('D:/Repo', 'd:\\repo\\src\\a.ts')).toBe('src/a.ts')
    expect(relativeToRoot('D:/Repo', 'd:/elsewhere/a.ts')).toBeNull()
    expect(relativeToRoot('D:/Repo', 'D:/Repo')).toBe('')
  })
})

describe('扩展长度路径前缀（路线 a：入引擎前缀 / 出引擎无前缀）', () => {
  it('toExtendedPathPrefixed：本地绝对路径加 \\\\?\\ 前缀并统一反斜杠；幂等', () => {
    expect(toExtendedPathPrefixed('d:/ws/a')).toBe('\\\\?\\d:\\ws\\a')
    expect(toExtendedPathPrefixed('D:\\ws\\a')).toBe('\\\\?\\D:\\ws\\a')
    expect(toExtendedPathPrefixed('\\\\?\\D:\\ws\\a')).toBe('\\\\?\\D:\\ws\\a')
  })

  it('toExtendedPathPrefixed：UNC 路径转 \\\\?\\UNC\\ 形态', () => {
    expect(toExtendedPathPrefixed('\\\\server\\share\\dir')).toBe('\\\\?\\UNC\\server\\share\\dir')
  })

  it('stripExtendedPathPrefix：剥前缀；UNC 还原；无前缀原样；幂等', () => {
    expect(stripExtendedPathPrefix('\\\\?\\D:\\ws\\a')).toBe('D:\\ws\\a')
    expect(stripExtendedPathPrefix('\\\\?\\UNC\\server\\share')).toBe('\\\\server\\share')
    expect(stripExtendedPathPrefix('D:\\ws\\a')).toBe('D:\\ws\\a')
    const once = stripExtendedPathPrefix('\\\\?\\D:\\ws\\a')
    expect(stripExtendedPathPrefix(once)).toBe(once)
  })

  it('出引擎组合：normalizePath(stripExtendedPathPrefix(p)) 得到契约归一形态', () => {
    const eventPath = '\\\\?\\D:\\WS\\A\\sub\\File.TXT'
    expect(normalizePath(stripExtendedPathPrefix(eventPath))).toBe('d:/ws/a/sub/file.txt')
  })
})

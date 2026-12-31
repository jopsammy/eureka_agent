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

  it('Linux 大小写敏感（2026-12-29）：POSIX 绝对路径保留大小写；Windows 盘符路径仍小写', () => {
    expect(normalizePath('/home/u/Repo/SRC/Main.ts')).toBe('/home/u/Repo/SRC/Main.ts')
    expect(normalizePath('/home/u/Repo/SRC/Main.ts/')).toBe('/home/u/Repo/SRC/Main.ts')
    // 大小写不同的两个 POSIX 路径视为不同（isUnderRoot 应区分）
    expect(isUnderRoot('/home/u/Repo', '/home/u/repo/a.ts')).toBe(false)
    expect(isUnderRoot('/home/u/Repo', '/home/u/Repo/a.ts')).toBe(true)
    expect(relativeToRoot('/home/u/Repo', '/home/u/Repo/Src/A.ts')).toBe('Src/A.ts')
    // Windows 盘符路径沿用原口径（小写归一）
    expect(normalizePath('D:\\Eureka_Agent\\SRC\\Main.TS')).toBe('d:/eureka_agent/src/main.ts')
  })

  it('根 '/' 边界（review #43）：isUnderRoot/relativeToRoot 对 root='/' 正确', () => {
    expect(normalizePath('/')).toBe('/')
    expect(isUnderRoot('/', '/home/u/a.ts')).toBe(true)
    expect(isUnderRoot('/', '/')).toBe(true)
    expect(isUnderRoot('/', '/home/u/Repo/A.ts')).toBe(true)
    expect(relativeToRoot('/', '/home/u/a.ts')).toBe('home/u/a.ts')
    expect(relativeToRoot('/', '/')).toBe('')
  })

  it('UNC（正斜杠 //server/share 与反斜杠 \\\\server\\share）按 Windows 形态小写归一', () => {
    expect(normalizePath('//Server/Share/Dir/File.TXT')).toBe('/server/share/dir/file.txt')
    expect(normalizePath('\\\\Server\\Share\\Dir\\File.TXT')).toBe('/server/share/dir/file.txt')
    expect(normalizePath('\\\\server\\share')).toBe('/server/share')
  })

  it('POSIX 相对路径保留大小写（形态因子不看是否以 / 开头）', () => {
    expect(normalizePath('Src/Components/App.tsx')).toBe('Src/Components/App.tsx')
    expect(normalizePath('src/./x/../y')).toBe('src/./x/../y')
    expect(normalizePath('Node_Modules/pkg')).toBe('Node_Modules/pkg')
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

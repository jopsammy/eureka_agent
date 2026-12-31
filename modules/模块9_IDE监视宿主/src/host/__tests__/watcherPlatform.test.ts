// watcherPlatform 平台单测（单点接缝：win32 vs posix 路径形态）。
// 口径：win32 期望与改前逐字一致；darwin/linux 为正斜杠无前缀、保留大小写（POSIX 大小写敏感）。
import { describe, expect, it } from 'vitest'

import { joinEnginePath, stripEngineRootPath, toEngineRootPath } from '../engine/watcherPlatform'

describe('toEngineRootPath（入引擎 root）', () => {
  it('win32：`\\\\?\\` 前缀 + 反斜杠（与 toExtendedPathPrefixed 既有行为一致；幂等）', () => {
    expect(toEngineRootPath('d:/ws/a', 'win32')).toBe('\\\\?\\d:\\ws\\a')
    expect(toEngineRootPath('D:\\ws\\a', 'win32')).toBe('\\\\?\\D:\\ws\\a')
    expect(toEngineRootPath('\\\\?\\D:\\ws\\a', 'win32')).toBe('\\\\?\\D:\\ws\\a')
  })

  it('linux：normalizePath 后正斜杠绝对路径、无前缀、去尾斜杠', () => {
    expect(toEngineRootPath('/home/me/ws', 'linux')).toBe('/home/me/ws')
    expect(toEngineRootPath('/home/me/ws/', 'linux')).toBe('/home/me/ws')
    expect(toEngineRootPath('/home/me/ws', 'linux').startsWith('\\\\?\\')).toBe(false)
  })

  it('darwin：同 posix 口径（正斜杠、无前缀、保留大小写）', () => {
    expect(toEngineRootPath('/Users/me/ws', 'darwin')).toBe('/Users/me/ws')
    expect(toEngineRootPath('/Users/me/ws', 'darwin').startsWith('\\\\?\\')).toBe(false)
  })

  it('posix 保留大小写（2026-12-29 已闭合原「小写化」已知偏差）', () => {
    expect(toEngineRootPath('/Home/Me/WS', 'linux')).toBe('/Home/Me/WS')
    expect(toEngineRootPath('/Home/Me/WS', 'darwin')).toBe('/Home/Me/WS')
  })
})

describe('stripEngineRootPath（出引擎路径）', () => {
  it('win32：剥 `\\\\?\\` 前缀 + normalizePath（与 normalizePath(stripExtendedPathPrefix(p)) 逐字等价）', () => {
    expect(stripEngineRootPath('\\\\?\\D:\\ws\\a\\sub\\File.TXT', 'win32')).toBe('d:/ws/a/sub/file.txt')
    expect(stripEngineRootPath('\\\\?\\UNC\\server\\share\\f.txt', 'win32')).toBe('/server/share/f.txt')
    expect(stripEngineRootPath('D:\\ws\\a', 'win32')).toBe('d:/ws/a')
  })

  it('linux / darwin：无前缀可剥，直接 normalizePath（保留大小写）', () => {
    expect(stripEngineRootPath('/home/me/ws/a.txt', 'linux')).toBe('/home/me/ws/a.txt')
    expect(stripEngineRootPath('/Users/Me/ws/A.txt', 'darwin')).toBe('/Users/Me/ws/A.txt')
    expect(stripEngineRootPath('/home/me/ws/a.txt', 'linux').startsWith('\\\\?\\')).toBe(false)
  })

  it('幂等：两平台下重复调用结果不变', () => {
    const winOnce = stripEngineRootPath('\\\\?\\D:\\ws\\a\\x.txt', 'win32')
    expect(stripEngineRootPath(winOnce, 'win32')).toBe(winOnce)
    const posixOnce = stripEngineRootPath('/home/me/ws/x.txt', 'linux')
    expect(stripEngineRootPath(posixOnce, 'linux')).toBe(posixOnce)
  })
})

describe('joinEnginePath（引擎级路径拼接）', () => {
  it('win32：反斜杠分隔（与改前 engineIgnorePaths 模板 `${prefixedDir}\\\\${name}` 一致）', () => {
    expect(joinEnginePath('\\\\?\\d:\\ws\\a', 'node_modules', 'win32')).toBe('\\\\?\\d:\\ws\\a\\node_modules')
  })

  it('linux / darwin：正斜杠分隔', () => {
    expect(joinEnginePath('/home/me/ws', 'node_modules', 'linux')).toBe('/home/me/ws/node_modules')
    expect(joinEnginePath('/Users/me/ws', 'node_modules', 'darwin')).toBe('/Users/me/ws/node_modules')
  })

  it('缺省 platform = process.platform（当前平台口径）', () => {
    expect(joinEnginePath('a', 'b')).toBe(process.platform === 'win32' ? 'a\\b' : 'a/b')
    expect(toEngineRootPath('d:/ws/a')).toBe(
      process.platform === 'win32' ? '\\\\?\\d:\\ws\\a' : 'd:/ws/a'
    )
  })
})

// glob 语义等价对拍（增强B N-7 / B2.3-R2，F7 G-1b）：
//   A 侧 = cpp-glob 形态的 JS 参考实现——picomatch.makeRe 同款编译参数
//          （wrapper.js v2.5.6 S-B9：{dot:true, windows:win32}，C++ 侧 std::regex_match
//          对该 regex source 求值，输入为剥离 mDir 后的相对路径）；
//   B 侧 = no-glob 退路的 O(1) 早退 matcher（shouldIgnoreEarlyExit）。
// 同一组正负样本双跑，逐样本断言等价；不等价样本即 N-7 两引擎边角差异的实证。
//
// 口径约定：两侧输入均为 normalizePath 归一后的相对路径（'/' 分隔小写）——
// 早退 matcher 的输入契约（ignoreRules.ts 头注）与 C++ 相对路径语义（S-B3）的公共基底。
// 未归一的大写原始路径会分歧（C++ regex 大小写敏感 / 早退小写归一），该分歧由
// 管线输入契约吸收（NTFS 大小写不敏感，归一即磁盘真值），见文末专项用例。
import { describe, expect, it } from 'vitest'
import picomatch from 'picomatch'

import { DEFAULT_IGNORE_GLOBS, shouldIgnoreEarlyExit } from '../ignoreRules'
import { normalizePath } from '../pathNorm'

const WRAPPER_OPTS = { dot: true, windows: true } as const

/** cpp-glob 参考：与 wrapper.js 同参数编译 8 条 glob，对相对路径求值。 */
function cppGlobReference(relNormalized: string): boolean {
  return picomatch([...DEFAULT_IGNORE_GLOBS], WRAPPER_OPTS)(relNormalized)
}

/** no-glob 早退：模块9 现成实现（其输入契约 = 归一化路径）。 */
function jsEarlyExit(relNormalized: string): boolean {
  return shouldIgnoreEarlyExit(relNormalized)
}

/** 正负样本语料：覆盖 8 条 glob 的命中/邻近不命中/后缀边界/CJK。 */
const CORPUS_RAW: readonly string[] = [
  // 目录型 7 条：命中
  'node_modules/foo/index.js',
  'packages/a/node_modules/b.js',
  'node_modules', // 目录自身事件路径
  '.git/HEAD',
  'a/.git/objects/ab/cd',
  'dist/main.js',
  'a/b/dist/c.js',
  'build/out/app.js',
  'out/main/index.js',
  'coverage/lcov.info',
  'a/coverage/html/index.html',
  '.next/cache/x.js',
  'proj/.next/static/y.js',
  // 文件型 '**/*.asar'：命中
  'resources/app.asar',
  'a/b/c.asar',
  '.asar', // 纯后缀名边界（'*' 匹配空串）
  // 邻近不命中（段名须整段相等 / 后缀须恰为 .asar）
  'src/main.ts',
  'mydist/a.js',
  'distutils/a.js',
  'a/buildx/b.js',
  'building/a.js',
  'out.txt',
  'a/out.txt/b.js', // out.txt 不是目录段名命中项
  'coverage-final.txt',
  'next/a.js', // '.next' ≠ 'next'
  'a/.nextjs/b.js',
  'foo.asar.bak',
  'x.asar2',
  // CJK 样本
  '文档/node_modules/包/索引.js',
  '项目/构建产物/main.js', // CJK 段名不在清单 → 不命中
  '输出/结果.asar',
  'a/封面图/dist/b.js',
  // 深层嵌套混合
  'w/x/y/z/node_modules/deep/file.ts',
  'w/x/y/z/src/deep/file.ts'
] as const

describe('glob 语义等价对拍（N-7：cpp-glob 参考 vs no-glob 早退）', () => {
  it('语料逐样本等价（归一化相对路径口径）', () => {
    const mismatches: Array<{ rel: string; cppGlob: boolean; earlyExit: boolean }> = []
    for (const raw of CORPUS_RAW) {
      const rel = normalizePath(raw)
      const a = cppGlobReference(rel)
      const b = jsEarlyExit(rel)
      if (a !== b) mismatches.push({ rel, cppGlob: a, earlyExit: b })
    }
    // 不等价样本必须显式列出（空数组 = 本语料上零差异）；差异即 N-7 实证落盘点。
    expect(mismatches).toEqual([])
  })

  it('语料覆盖面自证：命中与不命中双侧均非空（防全同向假绿）', () => {
    const hits = CORPUS_RAW.filter((r) => cppGlobReference(normalizePath(r)))
    expect(hits.length).toBeGreaterThan(0)
    expect(CORPUS_RAW.length - hits.length).toBeGreaterThan(0)
    // 8 条 glob 每条至少一个命中样本（覆盖完整性，防某条规则从未被验证）
    for (const glob of DEFAULT_IGNORE_GLOBS) {
      const re = new RegExp(picomatch.makeRe(glob, WRAPPER_OPTS).source)
      const hit = CORPUS_RAW.some((r) => re.test(normalizePath(r)))
      expect(hit, `glob ${glob} 在语料中无命中样本`).toBe(true)
    }
  })

  it('大小写口径（2026-12-29 起）：POSIX 保留大小写 → 两侧同为大小写敏感、一致不命中；Windows 形态小写归一同命中', () => {
    // POSIX 路径：normalizePath 保留大小写（形态因子），cpp-glob 参考与早退 matcher 同为大写敏感 →
    // 一致不命中（N-7 parity 保持；`Node_Modules` 这类大小写变体在 POSIX 下不忽略，与 glob 语义一致）。
    expect(normalizePath('BUILD/Output/App.JS')).toBe('BUILD/Output/App.JS')
    expect(cppGlobReference(normalizePath('BUILD/Output/App.JS'))).toBe(false)
    expect(jsEarlyExit(normalizePath('BUILD/Output/App.JS'))).toBe(false)
    // Windows 形态（盘符）路径：normalizePath 小写归一（NTFS 大小写不敏感）→ 两侧一致命中。
    const winNorm = normalizePath('D:\\BUILD\\Output\\App.JS')
    expect(winNorm).toBe('d:/build/output/app.js')
    expect(cppGlobReference(winNorm)).toBe(true)
    expect(jsEarlyExit(winNorm)).toBe(true)
  })
})

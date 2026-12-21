/**
 * 资源树新建条目纯函数测试（2026-12-05，变更档 20261205_模块8_资源树新建文件与文件夹.md）。
 * 覆盖：路径拼装/拆解、名字校验、右击位置 → 父目录解析、树排序/插入/重命名/删除。
 */
import { describe, expect, it } from 'vitest'

import {
  insertTreeNodeSorted,
  mergeTreeRoots,
  pathsEqual,
  posixDirname,
  posixJoin,
  removeTreeNode,
  renameNodeInTree,
  resolveCreateParentDir,
  sortIdeTreeNodes,
  treeHasPath,
  validateNewEntryName
} from '../newEntry'
import type { IdePanelTreeNode } from '../types'

const DIR = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'directory' })
const FILE = (path: string): IdePanelTreeNode => ({ path, name: path.split('/').pop() ?? path, type: 'file' })

const WS = 'D:/ws'

describe('posixJoin / posixDirname', () => {
  it('拼接补斜杠、保留盘根', () => {
    expect(posixJoin('D:/ws', 'a.ts')).toBe('D:/ws/a.ts')
    expect(posixJoin('D:/ws/', 'a.ts')).toBe('D:/ws/a.ts')
    expect(posixJoin('D:/', 'a.ts')).toBe('D:/a.ts')
    expect(posixJoin('d:\\ws', 'a.ts')).toBe('d:/ws/a.ts')
  })

  it('取父目录（盘根 D:/foo → D:/；普通路径 → 上层）', () => {
    expect(posixDirname('D:/ws/src/a.ts')).toBe('D:/ws/src')
    expect(posixDirname('D:/a.ts')).toBe('D:/')
    expect(posixDirname('D:\\ws\\b.ts')).toBe('D:/ws')
  })
})

describe('validateNewEntryName', () => {
  it('空 / 纯空白 → cancel', () => {
    expect(validateNewEntryName('')).toEqual({ kind: 'cancel' })
    expect(validateNewEntryName('   ')).toEqual({ kind: 'cancel' })
    expect(validateNewEntryName('\t\n')).toEqual({ kind: 'cancel' })
  })

  it('非法字符 / 控制字符 → invalid(illegal-char)', () => {
    for (const name of ['a/b', 'a\\b', 'a:b', 'a*b', 'a?b', 'a"b', 'a<b', 'a>b', 'a|b', 'a\u0001b']) {
      const result = validateNewEntryName(name)
      expect(result.kind, name).toBe('invalid')
      if (result.kind === 'invalid') expect(result.reason).toBe('illegal-char')
    }
  })

  it('`.` / `..` → invalid(dot)', () => {
    expect(validateNewEntryName('.').kind).toBe('invalid')
    expect(validateNewEntryName('..').kind).toBe('invalid')
  })

  it('末尾空格 / 点 → invalid(trailing)', () => {
    expect(validateNewEntryName('a ').kind).toBe('invalid')
    expect(validateNewEntryName('a.').kind).toBe('invalid')
    expect(validateNewEntryName('a.ts.').kind).toBe('invalid')
  })

  it('Windows 保留名 → invalid(reserved)（含带后缀）', () => {
    for (const name of ['CON', 'con', 'PRN', 'AUX', 'NUL', 'COM1', 'LPT9', 'CON.txt']) {
      const result = validateNewEntryName(name)
      expect(result.kind, name).toBe('invalid')
      if (result.kind === 'invalid') expect(result.reason).toBe('reserved')
    }
  })

  it('合法名字原样返回（不 trim、不改后缀）', () => {
    expect(validateNewEntryName('a.ts')).toEqual({ kind: 'ok', name: 'a.ts' })
    expect(validateNewEntryName('我的 文件.txt')).toEqual({ kind: 'ok', name: '我的 文件.txt' })
    expect(validateNewEntryName('no-ext')).toEqual({ kind: 'ok', name: 'no-ext' })
  })
})

describe('resolveCreateParentDir', () => {
  it('文件 → 父目录（兄弟）；目录 / root → 自身', () => {
    expect(resolveCreateParentDir(`${WS}/src/a.ts`, 'file', [WS], WS)).toBe(`${WS}/src`)
    expect(resolveCreateParentDir(`${WS}/src`, 'directory', [WS], WS)).toBe(`${WS}/src`)
    expect(resolveCreateParentDir(WS, 'root', [WS], WS)).toBe(WS)
  })

  it('空白区域 → activeRoot；无 activeRoot → 第一个 root；无 root → null', () => {
    expect(resolveCreateParentDir(null, null, [WS, 'D:/other'], WS)).toBe(WS)
    expect(resolveCreateParentDir(null, null, ['D:/first', 'D:/second'], null)).toBe('D:/first')
    expect(resolveCreateParentDir(null, null, [], null)).toBeNull()
  })
})

describe('树节点工具', () => {
  it('sortIdeTreeNodes：目录优先 + name 升序', () => {
    const nodes = [FILE(`${WS}/b.ts`), DIR(`${WS}/z`), FILE(`${WS}/a.ts`), DIR(`${WS}/m`)]
    const sorted = sortIdeTreeNodes(nodes)
    expect(sorted.map((n) => n.name)).toEqual(['m', 'z', 'a.ts', 'b.ts'])
  })

  it('insertTreeNodeSorted：插入目标目录并排序（add-only）', () => {
    const tree = [DIR(`${WS}/src`), FILE(`${WS}/a.ts`)]
    const withSrcChild = [
      { ...tree[0], children: [FILE(`${WS}/src/z.ts`)] },
      tree[1]
    ]
    const next = insertTreeNodeSorted(withSrcChild, `${WS}/src`, FILE(`${WS}/src/a.ts`))
    const src = next.find((n) => n.path === `${WS}/src`)!
    expect(src.children!.map((c) => c.name)).toEqual(['a.ts', 'z.ts'])
    // 重复插入不产生重复项
    const again = insertTreeNodeSorted(next, `${WS}/src`, FILE(`${WS}/src/a.ts`))
    expect(again.find((n) => n.path === `${WS}/src`)!.children!.length).toBe(2)
  })

  it('renameNodeInTree：目录重命名按前缀重写后代 path', () => {
    const tree = [
      {
        ...DIR(`${WS}/src`),
        children: [FILE(`${WS}/src/a.ts`), { ...DIR(`${WS}/src/deep`), children: [FILE(`${WS}/src/deep/x.ts`)] }]
      }
    ]
    const renamed = renameNodeInTree(tree, `${WS}/src`, `${WS}/lib`, 'lib')
    const lib = renamed.find((n) => n.path === `${WS}/lib`)!
    expect(lib.name).toBe('lib')
    expect(lib.children!.map((c) => c.path)).toContain(`${WS}/lib/a.ts`)
    const deep = lib.children!.find((c) => c.path === `${WS}/lib/deep`)!
    expect(deep.children![0].path).toBe(`${WS}/lib/deep/x.ts`)
  })

  it('removeTreeNode / treeHasPath / pathsEqual / mergeTreeRoots', () => {
    const tree = [
      { ...DIR(`${WS}/src`), children: [FILE(`${WS}/src/a.ts`)] },
      FILE(`${WS}/b.ts`)
    ]
    expect(treeHasPath(tree, `${WS}/src/a.ts`)).toBe(true)
    const removed = removeTreeNode(tree, `${WS}/src/a.ts`)
    expect(treeHasPath(removed, `${WS}/src/a.ts`)).toBe(false)
    expect(pathsEqual('D:/WS/A.ts', 'd:/ws/a.ts')).toBe(true)
    // root 级 add-only：保留既有子树的 children，只追加新路径
    const merged = mergeTreeRoots(tree, [FILE(`${WS}/b.ts`), FILE(`${WS}/c.ts`)])
    expect(merged.map((n) => n.path)).toEqual([`${WS}/src`, `${WS}/b.ts`, `${WS}/c.ts`])
    expect(merged.find((n) => n.path === `${WS}/src`)!.children!.length).toBe(1)
  })
})

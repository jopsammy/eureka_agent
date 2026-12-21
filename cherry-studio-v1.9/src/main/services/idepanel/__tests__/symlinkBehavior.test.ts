/**
 * symlink 外部 root 行为测试（S4.5 T14 · Batch 2，GN-004 O-6 承载——勘察 §10 注记
 * 「T13 只读枚举防循环跳过 symlink，O-6 登记 T14 验证」）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C2人机协同交互面落地.md §3.3（先红后绿）。
 *
 * 覆盖：
 * - 树枚举：symlink/junction 条目不进树（TreeNode.type 二值枚举契约，防循环）；
 * - 外部 root 为 junction（E14 阅读场景）：listTree/搜索/watchRoot 以 junction 路径
 *   为 root 正常工作（Node readdir/chokidar 默认跟随）；
 * - 环境：Windows 文件 symlink 需特权——EPERM 时 skip（环境条件性，integration
 *   先例「skip 环境条件性已归因」）；目录 junction 无需特权（filesystem 先例）。
 */
import { mkdir, mkdtemp, rm, symlink, writeFile } from 'node:fs/promises'
import { join } from 'node:path'
import { describe, expect, it } from 'vitest'

import { listTree } from '../treeList'
import { searchWorkspace } from '../ripgrepSearch'

const tmpRoot = process.env.TEMP || process.env.TMPDIR || '.'

describe('symlink 行为（O-6：树枚举防循环 + 外部 root 跟随）', () => {
  it('树枚举跳过 symlink 条目（TreeNode.type 二值枚举——目录链接不进树）', async () => {
    const root = await mkdtemp(join(tmpRoot, 'symlink-tree-'))
    try {
      await mkdir(join(root, 'real-dir'), { recursive: true })
      await writeFile(join(root, 'real.txt'), 'x', 'utf-8')
      // 目录 junction（Windows 无需特权）
      await symlink(join(root, 'real-dir'), join(root, 'link-dir'), 'junction')

      const tree = await listTree(root, 2)
      const names = tree.map((n) => n.name)
      expect(names).toContain('real-dir')
      expect(names).toContain('real.txt')
      expect(names).not.toContain('link-dir')
      expect(tree.every((n) => n.type === 'file' || n.type === 'directory')).toBe(true)
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })

  it('junction 作为外部 root（E14）：listTree 可枚举真实内容、路径以 root 前缀呈现', async () => {
    const target = await mkdtemp(join(tmpRoot, 'symlink-target-'))
    const container = await mkdtemp(join(tmpRoot, 'symlink-container-'))
    try {
      await writeFile(join(target, 'doc.md'), 'needle-in-junction\n', 'utf-8')
      const junctionRoot = join(container, 'ext-root')
      await symlink(target, junctionRoot, 'junction')

      const tree = await listTree(junctionRoot, 2)
      expect(tree.map((n) => n.name)).toEqual(['doc.md'])
      // 路径以 junction root 前缀（面板视角一致，不泄漏真实 target 路径）；
      // T13 树路径为 `${root}/${name}` 混合分隔形态——归一化后断言（E5.4 单点归一语义）
      expect(tree[0].path.replaceAll('\\', '/').startsWith(junctionRoot.replaceAll('\\', '/'))).toBe(true)
    } finally {
      await rm(target, { recursive: true, force: true })
      await rm(container, { recursive: true, force: true })
    }
  })

  it('junction root 搜索正常命中（E19 对 junction root 的行为）', async () => {
    const target = await mkdtemp(join(tmpRoot, 'symlink-search-target-'))
    const container = await mkdtemp(join(tmpRoot, 'symlink-search-outer-'))
    try {
      await writeFile(join(target, 'a.txt'), 'needle junction search\n', 'utf-8')
      const junctionRoot = join(container, 'search-root')
      await symlink(target, junctionRoot, 'junction')

      const { hits } = await searchWorkspace(junctionRoot, 'needle')
      expect(hits.length).toBeGreaterThanOrEqual(1)
      expect(hits[0].path.replaceAll('\\', '/')).toContain('search-root')
    } finally {
      await rm(target, { recursive: true, force: true })
      await rm(container, { recursive: true, force: true })
    }
  })

  it('文件 symlink（特权环境）被枚举跳过；EPERM 环境 skip（条件性登记）', async () => {
    const root = await mkdtemp(join(tmpRoot, 'symlink-file-'))
    try {
      await writeFile(join(root, 'real.txt'), 'content', 'utf-8')
      try {
        await symlink(join(root, 'real.txt'), join(root, 'link.txt'), 'file')
      } catch (error) {
        const code = (error as NodeJS.ErrnoException)?.code
        if (code === 'EPERM' || code === 'EACCES') {
          // Windows 非特权环境文件 symlink 需开发者模式/管理员——环境条件性 skip
          expect(code).toBeTruthy()
          return
        }
        throw error
      }
      const tree = await listTree(root, 1)
      expect(tree.map((n) => n.name)).toEqual(['real.txt'])
    } finally {
      await rm(root, { recursive: true, force: true })
    }
  })

  it('junction 互指不形成枚举循环（real-dir ↔ link-dir 双向 junction 防循环验证）', async () => {
    const root = await mkdtemp(join(tmpRoot, 'symlink-cycle-'))
    try {
      await mkdir(join(root, 'a'), { recursive: true })
      await writeFile(join(root, 'a', 'inner.txt'), 'x', 'utf-8')
      // a/link-b → b（b 不存在则先建）+ b/link-a → a —— 双向链接，树枚举须不爆炸
      await mkdir(join(root, 'b'), { recursive: true })
      await symlink(join(root, 'b'), join(root, 'a', 'link-b'), 'junction')
      await symlink(join(root, 'a'), join(root, 'b', 'link-a'), 'junction')

      const tree = await listTree(root, 8)
      const paths = tree.map((n) => n.path)
      const unique = new Set(paths)
      expect(unique.size).toBe(paths.length)
      expect(paths.some((p) => p.includes('link-a') || p.includes('link-b'))).toBe(false)
      // 深度上限保护下完成（不死循环即通过——超时由 testTimeout 兜底）
      expect(paths.some((p) => p.includes('inner.txt')) || tree.length >= 2).toBe(true)
    } finally {
      // rm 顺序：先删链接再删目标（Windows junction 删除语义）
      await rm(join(root, 'a', 'link-b'), { force: true }).catch(() => undefined)
      await rm(join(root, 'b', 'link-a'), { force: true }).catch(() => undefined)
      await rm(root, { recursive: true, force: true })
    }
  })
})

/**
 * 面板资源树枚举（S4.5 T13 · E1.2 listTree，设计书 v2 E14 多 root 单 root 枚举单元）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C1工作台面板落地.md §2.2。
 *
 * ignore 规则（E1.4 翻车点②：chokidar 事件风暴——node_modules/构建产物）；
 * 目录优先 + 名称升序（rules-0 §三 sorting: ascending）；路径统一 '/' 拼接
 * （tests/main.setup.ts mock 了 path.join 为 '/'，Windows 下 Node API 接受正斜杠）。
 */
import type { IdePanelTreeNode } from '@ide-panel/governance'
import { readdir } from 'node:fs/promises'

/** 资源树节点（契约类型唯一真相在 @shared/agents/types，此处局部名沿用）。 */
export type TreeNode = IdePanelTreeNode

/**
 * ignore 目录名清单（E1.2 契约：node_modules/.git/dist/build 等）。
 *
 * F21 R11 G-C1（2026-10-10，P5 忽略集补口，变更档
 * .trae/documents/20261010_模块8_R11搜索限线程与防抖加固.md）：补语言工具链公认
 * 生成物目录——__pycache__/.venv/.pytest_cache/.mypy_cache/.ruff_cache。调研依据
 * （test_reports/f21/r11/r11_perf_report.md 案1）：root 树 317,996 文件中 Python
 * 缓存占大头（测量期 TREE_IGNORED_DIRS 仅 7 项不含 __pycache__ 等），搜索/树枚举/
 * 基线/watcher 四消费面同受益。先例 = mcpServers/filesystem grep.ts 已忽略
 * __pycache__。保守边界：只加公认生成物目录，不动用户业务目录（tmp 等不在此列）。
 */
export const TREE_IGNORED_DIRS = new Set([
  'node_modules',
  '.git',
  'dist',
  'build',
  'out',
  'coverage',
  '.next',
  '__pycache__',
  '.venv',
  '.pytest_cache',
  '.mypy_cache',
  '.ruff_cache'
])

export const TREE_DEFAULT_DEPTH = 3

export async function listTree(root: string, depth: number = TREE_DEFAULT_DEPTH): Promise<TreeNode[]> {
  if (depth < 1) return []
  const entries = await readdir(root, { withFileTypes: true })
  const nodes: TreeNode[] = []
  for (const entry of entries) {
    if (entry.isDirectory()) {
      if (TREE_IGNORED_DIRS.has(entry.name)) continue
      const childPath = `${root}/${entry.name}`
      nodes.push({
        path: childPath,
        name: entry.name,
        type: 'directory',
        children: await listTree(childPath, depth - 1)
      })
    } else if (entry.isFile()) {
      nodes.push({ path: `${root}/${entry.name}`, name: entry.name, type: 'file' })
    }
    // symlink 等其他类型跳过（T13 只读枚举；防循环）
  }
  nodes.sort((a, b) => (a.type === b.type ? a.name.localeCompare(b.name) : a.type === 'directory' ? -1 : 1))
  return nodes
}

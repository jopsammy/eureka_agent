/**
 * 资源树「新建文件 / 新建文件夹」纯函数工具（2026-12-05）。
 *
 * 变更档：.trae/documents/20261205_模块8_资源树新建文件与文件夹.md（模块8-20261205-01）。
 *
 * 设计：占位物 + 原位重命名。本文件只承载可单测的纯逻辑——路径拼装/拆解、名字校验、
 * 右击位置 → 父目录解析、树节点排序/插入/重命名/删除；宿主 IO 与 React 状态在
 * IdeFileTree.tsx 承载。
 */
import type { IdePanelTreeNode } from './types'

const INVALID_NAME_CHARS = /[\\/:*?"<>|]/ // Windows 文件名非法字符
const CONTROL_CHARS = /[\x00-\x1f\x7f]/
const RESERVED_NAME = /^(CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])$/i

/** 反斜杠归一 + 盘符缺斜杠归一（与 idePanelStore 同款语义，保持本文件可独立单测）。 */
function toPosix(path: string): string {
  return path.replace(/\\/g, '/').replace(/^([a-zA-Z]):(?!\/)/, '$1:/')
}

/** 去尾部分隔符（盘根 `D:/` 保留——不能退化成 `D:`）。 */
function trimTrailingSlash(path: string): string {
  if (/^[a-zA-Z]:\/$/.test(path)) return path
  return path.replace(/\/+$/, '')
}

/** POSIX 风格拼接目录与名字（父目录无尾斜杠时补一个；盘根 `D:/` 不重复斜杠）。 */
export function posixJoin(dir: string, name: string): string {
  const d = trimTrailingSlash(toPosix(dir))
  if (!d) return name
  return d.endsWith('/') ? `${d}${name}` : `${d}/${name}`
}

/** POSIX 风格取父目录（盘根 `D:/foo` → `D:/`；根外无分隔符 → ''）。 */
export function posixDirname(path: string): string {
  const p = trimTrailingSlash(toPosix(path))
  const idx = p.lastIndexOf('/')
  if (idx < 0) return ''
  if (idx === 2 && /^[a-zA-Z]:\//.test(p)) return p.slice(0, 3)
  return p.slice(0, idx)
}

export type NewEntryNameResult =
  | { kind: 'cancel' }
  | { kind: 'invalid'; reason: 'illegal-char' | 'reserved' | 'trailing' | 'dot' }
  | { kind: 'ok'; name: string }

/**
 * 校验用户输入的名字（不做 trim——末尾空格/点是 Windows 非法形态，须显式拒绝）。
 * - 空 / 纯空白 → cancel（调用方删除占位物，视为取消）；
 * - 非法字符 / 控制字符 / `.` `..` / 末尾空格或点 / Windows 保留名 → invalid；
 * - 其余 → ok（name 原样返回，允许含空格；用户自填后缀）。
 */
export function validateNewEntryName(raw: string): NewEntryNameResult {
  if (raw.trim() === '') return { kind: 'cancel' }
  if (CONTROL_CHARS.test(raw) || INVALID_NAME_CHARS.test(raw)) return { kind: 'invalid', reason: 'illegal-char' }
  if (raw === '.' || raw === '..') return { kind: 'invalid', reason: 'dot' }
  if (/[ .]$/.test(raw)) return { kind: 'invalid', reason: 'trailing' }
  const base = raw.split('.')[0]
  if (RESERVED_NAME.test(base)) return { kind: 'invalid', reason: 'reserved' }
  return { kind: 'ok', name: raw }
}

export type CreateNodeType = 'file' | 'directory' | 'root' | null

/**
 * 右击位置 → 新建父目录：
 * - 文件 → 其父目录（兄弟）；
 * - 目录 / root → 自身；
 * - 空白（nodeType null / 无路径）→ activeRoot，缺省第一个 root；无 root → null。
 */
export function resolveCreateParentDir(
  nodePath: string | null | undefined,
  nodeType: CreateNodeType,
  roots: string[],
  activeRoot: string | null | undefined
): string | null {
  if (nodePath) {
    const p = trimTrailingSlash(toPosix(nodePath))
    if (nodeType === 'file') return posixDirname(p)
    if (nodeType === 'directory' || nodeType === 'root') return p
  }
  if (activeRoot) return trimTrailingSlash(toPosix(activeRoot))
  if (roots.length > 0) return trimTrailingSlash(toPosix(roots[0]))
  return null
}

/** 大小写不敏感路径相等（Windows 语义；尾斜杠忽略）。 */
export function pathsEqual(a: string, b: string): boolean {
  return trimTrailingSlash(toPosix(a)).toLowerCase() === trimTrailingSlash(toPosix(b)).toLowerCase()
}

/** 目录优先 + name 排序（返回新数组，不就地修改）。 */
export function sortIdeTreeNodes(nodes: IdePanelTreeNode[]): IdePanelTreeNode[] {
  return [...nodes].sort((a, b) => {
    if (a.type !== b.type) return a.type === 'directory' ? -1 : 1
    return a.name.localeCompare(b.name)
  })
}

/** 在 dirPath 目录内按排序插入 child（add-only；已存在同路径则跳过）。 */
export function insertTreeNodeSorted(
  nodes: IdePanelTreeNode[],
  dirPath: string,
  child: IdePanelTreeNode
): IdePanelTreeNode[] {
  return sortIdeTreeNodes(
    nodes.map((node) => {
      if (pathsEqual(node.path, dirPath) && node.type === 'directory') {
        const children = node.children ?? []
        if (children.some((c) => pathsEqual(c.path, child.path))) return { ...node, children }
        return { ...node, children: sortIdeTreeNodes([...children, child]) }
      }
      if (node.children?.length) return { ...node, children: insertTreeNodeSorted(node.children, dirPath, child) }
      return node
    })
  )
}

/** 目录内 children 排序（递归定位 dirPath；非目录/未命中 no-op）。 */
export function sortDirChildren(nodes: IdePanelTreeNode[], dirPath: string): IdePanelTreeNode[] {
  return nodes.map((node) => {
    if (pathsEqual(node.path, dirPath) && node.type === 'directory') {
      return { ...node, children: sortIdeTreeNodes(node.children ?? []) }
    }
    if (node.children?.length) return { ...node, children: sortDirChildren(node.children, dirPath) }
    return node
  })
}

function rewriteDescendant(node: IdePanelTreeNode, oldPrefix: string, newPrefix: string): IdePanelTreeNode {
  const rel = node.path.startsWith(`${oldPrefix}/`) ? `${newPrefix}/${node.path.slice(oldPrefix.length + 1)}` : node.path
  return {
    ...node,
    path: rel,
    children: node.children?.map((c) => rewriteDescendant(c, oldPrefix, newPrefix))
  }
}

/** 树中就地重命名节点（目录按 `oldPath/` → `newPath/` 前缀重写后代），并排序。 */
export function renameNodeInTree(
  nodes: IdePanelTreeNode[],
  oldPath: string,
  newPath: string,
  newName: string
): IdePanelTreeNode[] {
  return sortIdeTreeNodes(
    nodes.map((node) => {
      if (pathsEqual(node.path, oldPath)) {
        return {
          ...node,
          path: newPath,
          name: newName,
          children: node.children?.map((c) => rewriteDescendant(c, oldPath, newPath))
        }
      }
      if (node.children?.length) {
        return { ...node, children: renameNodeInTree(node.children, oldPath, newPath, newName) }
      }
      return node
    })
  )
}

/** 从树中移除节点（递归）。 */
export function removeTreeNode(nodes: IdePanelTreeNode[], targetPath: string): IdePanelTreeNode[] {
  return nodes
    .filter((node) => !pathsEqual(node.path, targetPath))
    .map((node) => (node.children?.length ? { ...node, children: removeTreeNode(node.children, targetPath) } : node))
}

/** 树中是否存在指定路径（递归，大小写不敏感）。 */
export function treeHasPath(nodes: IdePanelTreeNode[], targetPath: string): boolean {
  for (const node of nodes) {
    if (pathsEqual(node.path, targetPath)) return true
    if (node.children?.length && treeHasPath(node.children, targetPath)) return true
  }
  return false
}

/** root 级 add-only 合并（保留既有子树的 children，不整体替换）。 */
export function mergeTreeRoots(
  existing: IdePanelTreeNode[],
  incoming: IdePanelTreeNode[]
): IdePanelTreeNode[] {
  const seen = new Set(existing.map((n) => n.path.toLowerCase()))
  return [...existing, ...incoming.filter((n) => !seen.has(n.path.toLowerCase()))]
}

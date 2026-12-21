/**
 * IDE 面板资源树（S4.5 T14 Batch 3 升级 · E14 多 root 交互补全 + E3 引用）。
 *
 * 变更文档：.trae/documents/20260902_模块0_C1工作台面板落地.md §2.3 +
 * 20260903_模块0_T14Batch3渲染层落地.md。
 *
 * T13 骨架（多 root 并列 + affected 徽标 + listTree IPC）原样保留；Batch 3 补全：
 * - E14「添加外部 root」交互（tasks T13 行括注遗留——输入路径 → 校验 →
 *   idePanelStore.addRoot + watchRoots IPC 挂载；移除 root = unwatchRoots）；
 * - E3 树节点引用（「+」按钮 = DroppedRef 命令形态 → idePanelStore.publishRef；
 *   HTML5 dragstart 自定义 MIME 为增强通道，drop 端在输入框包裹层）；
 * - 文件节点点击 → 打开到编辑器面（onOpenFile）。
 * - E21（f13 T9-J）：reveal 接线——expandedKeys 受控 + selectedKeys 由
 *   selectedFile（= idePanelStore.activeFile）派生（单一真相源，本地 selectedPath
 *   双状态源已删除）；reveal nonce 驱动祖先链展开（缺失目录逐级 listTree(1) 补载）。
 * - OB-28（f13 T9-J.4）：截断语义修复——dirChildrenLoaded 以「children 非空」为已加载
 *   判据（children=[] = 首载深度截断/空目录，一律重验），深链 reveal 数据进场；walk 后
 *   对补载的非 roots 目录 unwatchRoots 回收（listTree 在主进程侧的 watcher 挂载副作用）。
 * - R8-4（F21，2026-10-07 人类活测「ide内明显不能添加其他的root」）：
 *   ① 入口明显化——有 root 时入口迁移至树区头部右侧（TreeHeader，标准位置；空态 CTA 保留）；
 *   ② 浏览…接线——宿主既有 window.api.file.selectFolder（cherry preload 零新增 IPC），
 *      无此 API 时按钮隐藏（fail-soft）；
 *   ③ 路径校验——空/相对路径 inline 拒绝（归一走 normalizeIdeRootPath，畸形盘符
 *      `d:sandbox` 不再直送宿主）；失败原因（onAddRoot 返回串）Modal 内联展示、保持打开。
 *   变更档：.trae/documents/20261007_模块8_IDE添加root可达性修复.md。
 */
import type { DataNode } from 'antd/es/tree'
import { Clipboard, Copy, FilePlus, FolderOpen, FolderPlus, Pencil, Plus, X } from 'lucide-react'
import { Input, message, Modal, Tree } from 'antd'
import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  memo,
  useSyncExternalStore,
  type ComponentRef,
  type KeyboardEvent as ReactKeyboardEvent,
  type MouseEvent as ReactMouseEvent,
  type ReactNode
} from 'react'
import { createPortal } from 'react-dom'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import type { IdePanelTreeNode } from './types'

import { getHostLogger } from './deps'
import { FileTypeIcon } from './fileTreeIcons'
import { getFileClipboard, setFileClipboard, subscribeFileClipboard, type FileClipboardEntry } from './fileClipboard'
import { hostFileApi, hostShowInFolder, idePanelApi } from './hostApi'
import { idePanelStore, normalizeIdeRefPath, normalizeIdeRootPath } from './idePanelStore'
import {
  insertTreeNodeSorted,
  mergeTreeRoots,
  pathsEqual,
  posixDirname,
  posixJoin,
  removeTreeNode,
  renameNodeInTree,
  resolveCreateParentDir,
  sortDirChildren,
  sortIdeTreeNodes,
  treeHasPath,
  validateNewEntryName,
  type CreateNodeType,
  type NewEntryNameResult
} from './newEntry'
import { ideActivityProbe } from './activityProbe'

export interface IdeFileTreeProps {
  /** 多 root 列表（E14：会话工作区 + 外部目录并列——idePanelStore.roots）。 */
  roots: string[]
  /** 文件节点点击 → 编辑器面打开（E5 openFile 入口之一）。 */
  onOpenFile?: (path: string) => void
  /** E3：节点引用回调（DroppedRef 命令形态 → 输入框 chip）。 */
  onRefNode?: (path: string, type: 'file' | 'directory') => void
  /**
   * E14：添加外部 root（路径校验与 watcher 挂载在调用方）。
   * R8-4：返回串 = 失败原因（Modal 内联展示且保持打开）；null/void = 成功。
   */
  onAddRoot?: (root: string) => Promise<string | null | void> | string | null | void
  /** E14：移除 root。 */
  onRemoveRoot?: (root: string) => void
  /** 激活 root（点击 root 标题切换——搜索/gate 呈现锚）。 */
  activeRoot?: string | null
  onActiveRootChange?: (root: string) => void
  /** E21：当前激活文件路径（= idePanelStore.activeFile——树选中态单一真相源，派生 selectedKeys；
   *  宿主不传（旧 dist 兼容期）= 恒无选中，与旧版本地态初值行为等价）。 */
  selectedFile?: string | null
  /** E21：reveal 目标（= idePanelStore.reveal 的 {path, nonce} 子集——nonce 驱动展开链计算）。 */
  reveal?: { path: string; nonce: number } | null
  /**
   * 2026-12-07：树区是否可见（宿主在最大化/全屏时 CSS 隐藏树但保挂载）。
   * 由 false→true（恢复可见）时，按 selectedFile 重新定位——保证「编辑器显示什么，
   * 资源树就幂等定位到那里」。缺省 true（旧宿主/直调兼容）。
   */
  active?: boolean
}

/** 面板内拖放引用 MIME（E3 dragstart 增强通道；drop 端在输入框包裹层）。 */
export const IDE_REF_DRAG_MIME = 'application/x-ide-ref'

// ---- F21 R12 案1（2026-10-11，变更档 20261011_模块8_R12案1会话改动性能.md）----------------
// 受影响徽标数据面**外置订阅**：改前 affectedPaths 经 IdePanel→MemoFileTree props 传递，
// sessionDiff 结果更新即新 Set 引用 → `dataNodes` 全量重建 → antd Tree 全树重渲（真实 dev
// 实测单次全树重渲触发 React dev 性能轨 props 深 diff 达 ~3s 主线程阻断，probe4 A/B：树
// 卸载时同点击 0 长任务）。现改为模块级快照 + 节点级订阅（useSyncExternalStore）：affected
// 变化只重渲徽标小件，treeData 身份稳定、全树零重渲。快照内容由 IdePanel 经
// `setTreeAffectedPaths` 发布（ctx.affectedFiles ∪ diffResult.changed，语义同改前）。
let treeAffectedSnapshot: ReadonlySet<string> = new Set()
const treeAffectedListeners = new Set<() => void>()

/** 发布 affected 集合（同内容跳发——重复点击零徽标重渲）。 */
export function setTreeAffectedPaths(next: ReadonlySet<string>): void {
  if (next.size === treeAffectedSnapshot.size) {
    let same = true
    for (const p of next) {
      if (!treeAffectedSnapshot.has(p)) {
        same = false
        break
      }
    }
    if (same) return
  }
  treeAffectedSnapshot = next
  for (const listener of [...treeAffectedListeners]) listener()
}

/** 测试隔离（生产不调用）。 */
export function resetTreeAffectedPathsForTest(): void {
  treeAffectedSnapshot = new Set()
  for (const listener of [...treeAffectedListeners]) listener()
}

function subscribeTreeAffected(listener: () => void): () => void {
  treeAffectedListeners.add(listener)
  return () => {
    treeAffectedListeners.delete(listener)
  }
}

function usePathAffected(path: string): boolean {
  return useSyncExternalStore(subscribeTreeAffected, () => treeAffectedSnapshot.has(path))
}

function useRootAffected(root: string): boolean {
  const prefix = `${root}/`
  return useSyncExternalStore(subscribeTreeAffected, () => {
    for (const p of treeAffectedSnapshot) {
      if (p === root || p.startsWith(prefix)) return true
    }
    return false
  })
}

/**
 * 节点/根徽标订阅小件（F21 R12 案1）：affected 快照变化只重渲本组件，不触 treeData 重建。
 * `data-testid` 为测试/定位锚（仅命中时在场）。
 */
const NodeAffectedDot = memo(function NodeAffectedDot({ path }: { path: string }) {
  return usePathAffected(path) ? <AffectedDot data-testid="ide-panel-tree-affected-dot" /> : null
})

const RootAffectedDot = memo(function RootAffectedDot({ root }: { root: string }) {
  return useRootAffected(root) ? <AffectedDot data-testid="ide-panel-tree-affected-dot" /> : null
})

/**
 * R8-4：绝对路径判定（输入侧最小校验——拒绝明显相对路径）。
 * 归一后判定：盘符形态（含畸形 `d:sandbox`——E49 语义解释为盘根）或 `/` 开头（POSIX/UNC）。
 * 相对路径（`sandbox` / `./x`）在 IDE 面板绝对路径生态中不可用（宿主 stat 会按主进程 cwd
 * 解析——可能误命中，收编出相对形态 root 污染树 key 生态）。
 */
export function isAbsoluteIdeRootPath(path: string): boolean {
  const p = path.replace(/\\/g, '/')
  return /^[a-zA-Z]:/.test(p) || p.startsWith('/')
}

/**
 * R8-4：宿主文件夹选择器（cherry preload `window.api.file.selectFolder` 既有通道——
 * 零新增 IPC；FileStorage.selectFolder = openDirectory 对话框）。宿主未提供时返回 null
 * （浏览按钮 fail-soft 隐藏，退化为手工输入）。
 */
type HostSelectFolder = (options?: unknown) => Promise<string | null>
export function hostSelectFolder(): HostSelectFolder | null {
  const file = (window as unknown as { api?: { file?: { selectFolder?: HostSelectFolder } } }).api?.file
  return typeof file?.selectFolder === 'function' ? file.selectFolder : null
}

/**
 * E25：reveal 目标所属 root（Windows 大小写不敏感语义——roots 形态由
 * session.accessible_paths 生产者决定，入口归一化（normalizeIdeRefPath）无法单侧对齐
 * 盘符大小写；`d:/ws` 与 `D:/ws` 须命中同一 root）。与 ideTreeAncestorChain 同源判定，
 * 消除「链计算/补载 root find」双处匹配逻辑分叉。
 *
 * E49（f14 SB7+ · OB-50）：匹配前对候选 root 做盘符缺斜杠归一（`d:sandbox` →
 * `d:/sandbox`）——防御 props 直调绕过 store addRoot 收口的畸形 roots（store 侧
 * normalizeIdeRootPath 已收口；本层双保险）。命中返回**归一形态**，与树侧
 * normalizedRoots 的 key 生态（root::前缀 / `${root}/` 拼接）一致。
 */
function findIdeTreeRoot(path: string, roots: string[]): string | undefined {
  const lower = normalizeIdeRefPath(path).toLowerCase()
  return roots
    .map((r) => normalizeIdeRootPath(r))
    .find((r) => lower === r.toLowerCase() || lower.startsWith(`${r.toLowerCase()}/`))
}

/**
 * E21：reveal 目标的祖先展开键链（`root::` 前缀 + 逐级目录 path；目标文件自身不入链——
 * 它由 selectedKeys 高亮而非 expandedKeys 展开）。目标不在任何 root 下 = 空链（调用方不展开）。
 *
 * E25（f13 T9-N3）：root 命中改大小写不敏感（Windows 语义），链 key 以 **root 侧形态**
 * 前缀 + 目标原样相对段生成——与树节点 key 生态（treeList 以 root 前缀 `/` 拼接）一致。
 * 改前缺陷：前斜杠严格 startsWith → 反斜杠/盘符大小写漂移形态 root 不命中 → 链空 →
 * reveal effect :203 早退 → 树不定位/不展开/无高亮（入口路径归一化缺失的二次复发面）。
 *
 * E49（f14 SB7+ · OB-50）：未命中 root 时链空语义保持（调用方显式交代，见组件 outside
 * 提示条），但命中判定经 findIdeTreeRoot 携带盘符缺斜杠归一——畸形 root（`d:sandbox`）
 * 不再产生空链。
 */
export function ideTreeAncestorChain(path: string, roots: string[]): string[] {
  // E25：形态归一双保险（入口 requestJump 已收口；本函数防御直调方喂入反斜杠形态——
  // 大小写折叠不改变长度，归一化后按前缀切片等长安全，相对段保留原样）
  const norm = normalizeIdeRefPath(path)
  const root = findIdeTreeRoot(norm, roots)
  if (!root) return []
  const prefix = root.endsWith('/') ? root : `${root}/`
  const rel = norm.length >= prefix.length ? norm.slice(prefix.length) : ''
  if (!rel) return [`root::${root}`]
  const parts = rel.split('/')
  const chain: string[] = [`root::${root}`]
  let current = root
  for (let i = 0; i < parts.length - 1; i += 1) {
    current = `${current}/${parts[i]}`
    chain.push(current)
  }
  return chain
}

/**
 * E21：dir 节点的 children 是否已加载且**已验证非空**。
 *
 * OB-28① 修复语义（f13 T9-J.4）：主进程 treeList 深度耗尽时子目录 children=[]（空数组
 * 截断，非 undefined）——首载 listTree(root,3) 的第 3 层目录 children=[] 表示「截断」
 * 而非「真空目录」，二者在数据上不可区分。故 children=[] 一律视为「未验证」：reveal
 * 展开链对其重新 listTree(dir,1)（真空目录返回 [] 幂等无害，正确性优先）——否则深链
 * （depth≥4）在第 3 层截断处断裂，treeData 永不进场（改前缺陷：children !== undefined
 * 误判已加载 + mergeTreeChildren 对缺席深层节点恒 no-op）。
 */
function dirChildrenLoaded(nodes: IdePanelTreeNode[], dirPath: string): boolean {
  for (const node of nodes) {
    if (node.path === dirPath) return node.type === 'directory' && (node.children?.length ?? 0) > 0
    if (node.children?.length && dirChildrenLoaded(node.children, dirPath)) return true
  }
  return false
}

/** E21：把 dirPath 的 children 合并进树（按 path 去重——已有同名子节点保留原位，增量 add-only）。 */
export function mergeTreeChildren(
  nodes: IdePanelTreeNode[],
  dirPath: string,
  children: IdePanelTreeNode[]
): IdePanelTreeNode[] {
  return nodes.map((node) => {
    if (pathsEqual(node.path, dirPath) && node.type === 'directory') {
      const existing = node.children ?? []
      const seen = new Set(existing.map((c) => c.path))
      return { ...node, children: [...existing, ...children.filter((c) => !seen.has(c.path))] }
    }
    if (node.children?.length) return { ...node, children: mergeTreeChildren(node.children, dirPath, children) }
    return node
  })
}

/**
 * E25（f13 T9-N3）：selectedFile → 树中实际节点 key（大小写不敏感映射）。
 * selectedFile（=store.activeFile，入口归一化后的 reveal.path）与树节点 key（treeList
 * 磁盘枚举形态）在盘符大小写上可能漂移（roots 形态由生产者决定）——antd Tree
 * selectedKeys 精确匹配下漂移即无高亮。未命中（树数据未进场/目标不在场）返回 null，
 * 调用方保留原值（旧行为：antd 忽略不存在 key）。
 */
function treeKeyFor(selected: string, nodes: IdePanelTreeNode[]): string | null {
  const lower = selected.toLowerCase()
  for (const node of nodes) {
    if (node.path.toLowerCase() === lower) return node.path
    if (node.children?.length) {
      const hit = treeKeyFor(selected, node.children)
      if (hit) return hit
    }
  }
  return null
}


/** P0-B（T9-N6b）：树节点总数（当前已加载节点——含各 root 子树，深度优先）。 */
function countTreeNodes(nodes: IdePanelTreeNode[]): number {
  let total = 0
  for (const node of nodes) {
    total += 1
    if (node.children?.length) total += countTreeNodes(node.children)
  }
  return total
}

/**
 * 2026-12-07（视觉滚动定位）：把树节点滚到**树滚动容器**（TreeContainer，overflow:auto）
 * 的可视区中央——同时处理纵向与横向（深链缩进会把文件名推到右侧，需横向滚入）。
 *
 * 改前用 `el.scrollIntoView({block:'center'})`：① 依赖 React 已提交节点（rAF 时机可能早于
 * 展开后的深链渲染）；② 对嵌套滚动容器的行为在长缩进/双轴场景不稳定（人类活测：退出全屏
 * 后需手工上下/左右滚动才看得到选中文件）。此处直接以容器矩形换算 scrollTop/scrollLeft，
 * 结果确定，不依赖浏览器对 scrollIntoView 的祖先滚动实现。
 */
export function scrollNodeIntoTreeContainer(container: HTMLElement | null, el: HTMLElement | null): void {
  if (!container || !el) return
  const cRect = container.getBoundingClientRect()
  const eRect = el.getBoundingClientRect()
  const targetTop = container.scrollTop + (eRect.top - cRect.top) - (container.clientHeight - eRect.height) / 2
  const targetLeft = container.scrollLeft + (eRect.left - cRect.left) - (container.clientWidth - eRect.width) / 2
  container.scrollTop = Math.max(0, targetTop)
  container.scrollLeft = Math.max(0, targetLeft)
}

/**
 * CSS 属性选择器值转义。真浏览器用 `CSS.escape`；jsdom / 无 CSS 全局环境回退为
 * 最小转义（引号与反斜杠）——避免 `CSS.escape` 未定义时抛错（滚动定位在 jsdom 测试/
 * 退化环境不炸）。路径已归一为 `/` 分隔，实际极少含需转义字符。
 */
function escapeAttrValue(value: string): string {
  const css = (globalThis as { CSS?: { escape?: (v: string) => string } }).CSS
  if (typeof css?.escape === 'function') return css.escape(value)
  return value.replace(/(["\\])/g, '\\$1')
}

/** 资源树标题渲染扩展点（2026-12-05 新建条目：右键 + 原位重命名输入框）。 */
export interface TreeTitleOptions {
  /** 节点右键：文件/目录节点（空白区/root 由 IdeFileTree 直接挂）。 */
  onNodeContextMenu?: (event: ReactMouseEvent, node: IdePanelTreeNode) => void
  /** 标题替换（在重命名态把默认标题换成输入框）。 */
  renderTitle?: (node: IdePanelTreeNode, defaultTitle: ReactNode) => ReactNode
}

/** IdePanelTreeNode[] → antd Tree DataNode[]（受影响节点标 affected=true 徽标位）。
 *  F21 R12 案1：affectedPaths 参数已移除——徽标改由 NodeAffectedDot 订阅小件承载
 *  （affected 变化不再重建 treeData）。 */
export function treeNodesToDataNodes(
  nodes: IdePanelTreeNode[],
  onRefNode?: (path: string, type: 'file' | 'directory') => void,
  options?: TreeTitleOptions
): DataNode[] {
  return nodes.map((node) => {
    const title = (
      <NodeTitle data-path={node.path} draggable onContextMenu={(e) => options?.onNodeContextMenu?.(e, node)} onDragStart={(e) => {
        e.dataTransfer.setData(IDE_REF_DRAG_MIME, JSON.stringify({ path: node.path, type: node.type }))
        e.dataTransfer.effectAllowed = 'copy'
      }}>
        {node.type === 'file' && <FileTypeIcon name={node.name} />}
        <NodeAffectedDot path={node.path} />
        <NodeName>{node.name}</NodeName>
        <RefButton
          data-testid={`ide-panel-tree-ref-${node.type}`}
          title="引用"
          onClick={(e) => {
            e.stopPropagation()
            onRefNode?.(node.path, node.type)
          }}>
          <Plus size={10} />
        </RefButton>
      </NodeTitle>
    )
    return {
      key: node.path,
      title: options?.renderTitle ? options.renderTitle(node, title) : title,
      isLeaf: node.type === 'file',
      children: node.children?.length ? treeNodesToDataNodes(node.children, onRefNode, options) : undefined,
      selectable: node.type === 'file'
    }
  })
}

/** IDE 面板错误码提取（`[IDE_PANEL_GATE_LOCKED]` 等——与 IdePanel.tsx同口径）。 */
function ideErrorCode(error: unknown): string {
  const text = error instanceof Error ? error.message : String(error)
  const match = text.match(/\[IDE_PANEL_[A-Z_]+\]/)
  return match ? match[0] : ''
}

/** 新建条目非法名 reason → 本地化文案（NewEntryInput 内联错误）。 */
type InvalidNameReason = Extract<NewEntryNameResult, { kind: 'invalid' }>['reason']
function newEntryInvalidMessage(reason: InvalidNameReason, t: (key: string, fallback: string) => string): string {
  switch (reason) {
    case 'illegal-char':
      return t('agent.idePanel.newEntryIllegal', '名称包含非法字符')
    case 'reserved':
      return t('agent.idePanel.newEntryReserved', '该名称是系统保留名')
    case 'trailing':
      return t('agent.idePanel.newEntryTrailing', '名称不能以空格或点结尾')
    case 'dot':
    default:
      return t('agent.idePanel.newEntryInvalid', '名称无效')
  }
}

interface NewEntryInputProps {
  initialName: string
  kind: 'file' | 'directory'
  onCommit: (name: string) => Promise<string | null>
  onCancel: () => void
  invalidMessage: (reason: InvalidNameReason) => string
}

/**
 * 新建条目原位重命名输入框（独立本地 state——每次按键不触 IdeFileTree 顶层重渲）。
 * Enter/blur 提交；空/纯空白 Enter/blur、Esc 取消（父层删除占位物）；非法名内联错误保持输入态。
 */
const NewEntryInput = memo(function NewEntryInput({ initialName, kind, onCommit, onCancel, invalidMessage }: NewEntryInputProps) {
  const [value, setValue] = useState(initialName)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)
  const inputRef = useRef<HTMLInputElement>(null)
  /** 已结算（提交成功/取消）后忽略后续 blur ——防 Enter 后 blur 二次触发。 */
  const settledRef = useRef(false)

  useEffect(() => {
    const input = inputRef.current
    if (!input) return
    input.focus()
    input.select()
  }, [])

  const submit = useCallback(async () => {
    if (settledRef.current) return
    const check = validateNewEntryName(value)
    if (check.kind === 'cancel') {
      settledRef.current = true
      onCancel()
      return
    }
    if (check.kind === 'invalid') {
      setError(invalidMessage(check.reason))
      return
    }
    settledRef.current = true
    setSubmitting(true)
    try {
      const failure = await onCommit(check.name)
      if (failure) {
        settledRef.current = false
        setSubmitting(false)
        setError(failure)
        inputRef.current?.focus()
        inputRef.current?.select()
      }
      // null = 成功：父层清 renaming 卸载本组件
    } catch (err) {
      settledRef.current = false
      setSubmitting(false)
      setError(String((err as Error)?.message ?? err))
    }
  }, [value, onCommit, onCancel, invalidMessage])

  const cancel = useCallback(() => {
    if (settledRef.current) return
    settledRef.current = true
    onCancel()
  }, [onCancel])

  return (
    <NewEntryInputWrap>
      <NewEntryField
        ref={inputRef}
        type="text"
        data-testid="ide-panel-tree-new-entry-input"
        data-kind={kind}
        value={value}
        disabled={submitting}
        onChange={(e) => {
          setValue(e.target.value)
          setError(null)
        }}
        onKeyDown={(e) => {
          // 输入框位于 antd/rc-tree 节点 title 内：统一阻止键盘事件冒泡——方向键不触树级
          // 导航/全局快捷键，避免与光标移动、树 activeKey 移动、节点选择竞争。rc-tree
          // 5.13.1 的键盘处理挂在独立隐藏屏幕阅读器 input 上（NodeList.js），本不会收到
          // 该事件；此处为防御性收敛，保证真实 UI 与未来 rc-tree 结构变化下行为稳定。
          e.stopPropagation()
          // IME 组合期（中文输入法回车确认候选词）不提交/取消：`isComposing` 或
          // keyCode 229（部分平台的组合中标记）。
          if ((e.nativeEvent as KeyboardEvent).isComposing || e.keyCode === 229) return
          if (e.key === 'Enter') {
            e.preventDefault()
            void submit()
          } else if (e.key === 'Escape') {
            e.preventDefault()
            cancel()
          }
        }}
        onBlur={() => void submit()}
        onClick={(e) => e.stopPropagation()}
        onMouseDown={(e) => e.stopPropagation()}
        onContextMenu={(e) => {
          e.preventDefault()
          e.stopPropagation()
        }}
      />
      {error && <NewEntryError data-testid="ide-panel-tree-new-entry-error">{error}</NewEntryError>}
    </NewEntryInputWrap>
  )
})

export function IdeFileTree({ roots, onOpenFile, onRefNode, onAddRoot, onRemoveRoot, activeRoot, onActiveRootChange, selectedFile = null, reveal = null, active = true }: IdeFileTreeProps) {
  const { t } = useTranslation()
  /**
   * E49（f14 SB7+ · OB-50）：组件入口 roots 归一（与 store addRoot 收口同款规则）。
   * 防御 props 直调（测试替身/宿主旧 dist）绕过 store 的畸形形态——组件内一切
   * root 消费点（树 key 生态 `root::` 前缀、loadRoot 拉取、findIdeTreeRoot 匹配、
   * watcher 回收判定）统一走本形态，畸形 root（`d:sandbox`）不再分裂树与链。
   */
  const normalizedRoots = useMemo(() => roots.map((root) => normalizeIdeRootPath(root)), [roots.join('|')])
  const rootsKey = normalizedRoots.join('|')
  const [trees, setTrees] = useState<Record<string, IdePanelTreeNode[]>>({})
  const [errors, setErrors] = useState<Record<string, string>>({})
  /** E48（OB-49）：listTree 降级标记消费面（watch 降级 = 无 fs-event 推送——渲染降级条）。 */
  const [degradedInfo, setDegradedInfo] = useState<Record<string, string>>({})
  /** E49（OB-50）：reveal 目标在 roots 外的显式交代（null = 无待交代；roots 空窗口不置位防 C3 误报）。 */
  const [outsideReveal, setOutsideReveal] = useState<{ dir: string; tail: string } | null>(null)
  const [addOpen, setAddOpen] = useState(false)
  const [addPath, setAddPath] = useState('')
  /** R8-4：Modal 内联错误（校验/宿主失败原因——失败保持打开可修正）。 */
  const [addError, setAddError] = useState<string | null>(null)
  // E21：expandedKeys 受控（初值 = 旧 defaultExpandedKeys 等价——roots 顶层展开）
  const [expandedKeys, setExpandedKeys] = useState<string[]>(() => roots.map((root) => `root::${normalizeIdeRootPath(root)}`))
  const treeRef = useRef<ComponentRef<typeof Tree>>(null)
  /** 2026-12-07：树滚动容器（TreeContainer，overflow:auto）——视觉滚动定位的直接目标。 */
  const treeContainerRef = useRef<HTMLDivElement>(null)
  /** 2026-12-07：挂载还原后待滚动的树节点 key（提交后再滚，避免与展开渲染竞态）。 */
  const [restoreScrollTarget, setRestoreScrollTarget] = useState<string | null>(null)
  const rootsRef = useRef(normalizedRoots)
  rootsRef.current = normalizedRoots
  const treesRef = useRef(trees)
  treesRef.current = trees

  // ---- 2026-12-05：右键新建 / 复制 / 粘贴 / 重命名 / 在资源管理器中显示 ----------------
  /** 右键菜单（fixed 坐标 + 目标父目录 + 右击节点信息；父目录在打开时即解析完毕）。 */
  const [contextMenu, setContextMenu] = useState<{
    x: number
    y: number
    parentDir: string
    nodePath: string | null
    nodeType: CreateNodeType
  } | null>(null)
  /** 原位重命名态（mode=create 为新建占位物；mode=existing 为重命名现有条目，取消不删除原物）。 */
  const [renaming, setRenaming] = useState<{
    path: string
    kind: 'file' | 'directory'
    mode: 'create' | 'existing'
  } | null>(null)
  const renamingRef = useRef(renaming)
  renamingRef.current = renaming
  const creatingRef = useRef(false)
  const menuRef = useRef<HTMLDivElement>(null)
  /** 最近右击的节点（键盘快捷键无选中文件时的回退目标）。 */
  const lastNodeRef = useRef<{ path: string; type: 'file' | 'directory' } | null>(null)
  /** 内部剪贴板快照（菜单「粘贴」可用性 / 重渲驱动——模块级 store 订阅）。 */
  const fileClipboard = useSyncExternalStore<FileClipboardEntry | null>(subscribeFileClipboard, getFileClipboard)

  /** 打开右键菜单：按右击位置解析父目录（文件→父目录/目录→自身/root→root/空白→activeRoot）。 */
  const openContextMenu = useCallback(
    (event: ReactMouseEvent, nodePath: string | null, nodeType: CreateNodeType) => {
      event.preventDefault()
      event.stopPropagation()
      const parentDir = resolveCreateParentDir(nodePath, nodeType, rootsRef.current, activeRoot)
      if (!parentDir) return
      if (nodePath && (nodeType === 'file' || nodeType === 'directory')) {
        lastNodeRef.current = { path: nodePath, type: nodeType }
      }
      setContextMenu({ x: event.clientX, y: event.clientY, parentDir, nodePath, nodeType })
    },
    [activeRoot]
  )

  // 菜单关闭策略：外部 mousedown / Esc / scroll / resize（菜单内部交互不关闭）。
  useEffect(() => {
    if (!contextMenu) return
    const close = () => setContextMenu(null)
    const onPointerDown = (event: MouseEvent) => {
      if (menuRef.current && event.target instanceof Node && menuRef.current.contains(event.target)) return
      close()
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') close()
    }
    document.addEventListener('mousedown', onPointerDown, true)
    document.addEventListener('keydown', onKeyDown)
    document.addEventListener('scroll', close, true)
    window.addEventListener('resize', close)
    return () => {
      document.removeEventListener('mousedown', onPointerDown, true)
      document.removeEventListener('keydown', onKeyDown)
      document.removeEventListener('scroll', close, true)
      window.removeEventListener('resize', close)
    }
  }, [contextMenu])

  /**
   * 占位物创建后刷新目标目录：优先 listTree(parentDir, 1) 取完整一层再 add-only 合并
   * （root 用 root 级合并、普通目录用 mergeTreeChildren），排序后进入重命名态；
   * 刷新失败写 errors（既有错误条可重试）并本地插入占位节点兜底。
   */
  const refreshDirAfterCreate = useCallback(
    async (parentDir: string, placeholderPath: string, kind: 'file' | 'directory') => {
      const root = findIdeTreeRoot(parentDir, rootsRef.current)
      if (!root) return
      const isRoot = parentDir === root
      let fetched: IdePanelTreeNode[] | null = null
      try {
        const result = await idePanelApi().listTree(parentDir, 1)
        fetched = result.tree
      } catch (error) {
        getHostLogger().warn('新建后刷新目录失败', { parentDir, error })
        setErrors((prev) => ({ ...prev, [parentDir]: String((error as Error)?.message ?? error) }))
      }
      const slash = placeholderPath.lastIndexOf('/')
      const placeholder: IdePanelTreeNode = {
        path: placeholderPath,
        name: slash >= 0 ? placeholderPath.slice(slash + 1) : placeholderPath,
        type: kind,
        ...(kind === 'directory' ? { children: [] } : {})
      }
      setTrees((prev) => {
        const current = prev[root] ?? []
        let next = fetched
          ? isRoot
            ? mergeTreeRoots(current, fetched)
            : mergeTreeChildren(current, parentDir, fetched)
          : current
        if (isRoot) {
          if (!treeHasPath(next, placeholderPath)) next = [...next, placeholder]
          next = sortIdeTreeNodes(next)
        } else if (!treeHasPath(next, placeholderPath)) {
          next = insertTreeNodeSorted(next, parentDir, placeholder)
        } else {
          next = sortDirChildren(next, parentDir)
        }
        return { ...prev, [root]: next }
      })
    },
    []
  )

  /**
   * 刷新目标目录（粘贴 / 重命名现有条目后）：listTree(parentDir, 1) → add-only 合并
   * （root 用 root 级合并、普通目录用 mergeTreeChildren）→ 排序。**不插占位物、不进入重命名**。
   * 刷新失败写 errors（既有错误条可重试）——不阻断已完成的落盘操作。
   */
  const refreshDirOnly = useCallback(async (parentDir: string) => {
    const root = findIdeTreeRoot(parentDir, rootsRef.current)
    if (!root) return
    const isRoot = pathsEqual(parentDir, root)
    const dirKey = isRoot ? root : parentDir
    let fetched: IdePanelTreeNode[] | null = null
    try {
      const result = await idePanelApi().listTree(dirKey, 1)
      fetched = result.tree
    } catch (error) {
      getHostLogger().warn('刷新目录失败', { parentDir: dirKey, error })
      setErrors((prev) => ({ ...prev, [dirKey]: String((error as Error)?.message ?? error) }))
    }
    if (!fetched) return
    setTrees((prev) => {
      const current = prev[root] ?? []
      const merged = isRoot ? mergeTreeRoots(current, fetched!) : mergeTreeChildren(current, dirKey, fetched!)
      const next = isRoot ? sortIdeTreeNodes(merged) : sortDirChildren(merged, dirKey)
      return { ...prev, [root]: next }
    })
  }, [])

  /** 新建条目：门控预检 → 生成无冲突占位名 → 创建占位物 → 刷新 → 进入原位重命名。 */
  const beginCreate = useCallback(
    async (parentDir: string, kind: 'file' | 'directory') => {
      setContextMenu(null)
      if (creatingRef.current) return
      const host = hostFileApi()
      if (!host) {
        message.error(t('agent.idePanel.newEntryHostUnavailable', '宿主文件能力不可用，无法新建'))
        return
      }
      const root = findIdeTreeRoot(parentDir, rootsRef.current)
      if (!root) {
        message.error(t('agent.idePanel.newEntryFailed', '新建失败'))
        return
      }
      // root 大小写/形态归一：右击空白回退的 activeRoot 盘符大小写可能与 normalizedRoots
      // 漂移（`d:/ws` vs `D:/ws`）。findIdeTreeRoot 命中后，若 parentDir 即 root（大小写
      // 不敏感）则统一为 root 的 canonical 形态——否则 refreshDirAfterCreate 的严格相等
      // `parentDir === root` 会把 root 内创建误判为非 root，占位物已落盘却不插入树、输入框
      // 不出现。
      const targetDir = pathsEqual(parentDir, root) ? root : parentDir
      creatingRef.current = true
      try {
        setExpandedKeys((prev) => (prev.includes(targetDir) ? prev : [...prev, targetDir]))
        if (kind === 'directory') {
          try {
            const gate = await idePanelApi().getGateState(root)
            if (gate.locked) {
              message.error(t('agent.idePanel.saveGateLocked', '目录已锁定，无法保存'))
              return
            }
          } catch (error) {
            getHostLogger().warn('新建文件夹门控查询失败', { root, error })
            message.error(t('agent.idePanel.newEntryFailed', '新建失败'))
            return
          }
        }
        const base =
          kind === 'file'
            ? t('agent.idePanel.newFilePlaceholder', '新建文件')
            : t('agent.idePanel.newFolderPlaceholder', '新建文件夹')
        let placeholderPath = posixJoin(targetDir, base)
        let suffix = 2
        // 存在性查询失败（IO/权限）→ 显式反馈并中止；此阶段尚未创建任何占位物，
        // 无需回滚（防未处理 rejection、用户无反馈）。
        try {
          while (await host.get(placeholderPath)) {
            placeholderPath = posixJoin(targetDir, `${base} ${suffix}`)
            suffix += 1
            if (suffix > 500) {
              message.error(t('agent.idePanel.newEntryFailed', '新建失败'))
              return
            }
          }
        } catch (error) {
          getHostLogger().warn('新建占位名存在性查询失败', { placeholderPath, error })
          message.error(t('agent.idePanel.newEntryFailed', '新建失败'))
          return
        }
        if (kind === 'file') {
          try {
            await idePanelApi().saveFile(placeholderPath, '')
          } catch (error) {
            message.error(
              ideErrorCode(error) === '[IDE_PANEL_GATE_LOCKED]'
                ? t('agent.idePanel.saveGateLocked', '目录已锁定，无法保存')
                : t('agent.idePanel.newEntryFailed', '新建失败')
            )
            return
          }
        } else {
          try {
            await host.mkdir(placeholderPath)
          } catch (error) {
            getHostLogger().warn('新建文件夹失败', { placeholderPath, error })
            message.error(t('agent.idePanel.newEntryFailed', '新建失败'))
            return
          }
        }
        await refreshDirAfterCreate(targetDir, placeholderPath, kind)
        setRenaming({ path: placeholderPath, kind, mode: 'create' })
      } finally {
        creatingRef.current = false
      }
    },
    [t, refreshDirAfterCreate]
  )

  /** 提交重命名（返回 null=成功；字符串=内联错误）。按 mode 分支：create=占位物改名+打开；existing=现有条目改名（不删除、不打开）。 */
  const commitRename = useCallback(
    async (name: string): Promise<string | null> => {
      const current = renamingRef.current
      if (!current) return null
      const host = hostFileApi()
      if (!host) return t('agent.idePanel.newEntryHostUnavailable', '宿主文件能力不可用，无法新建')
      const parentDir = posixDirname(current.path)
      const finalPath = posixJoin(parentDir, name)
      const isCreate = current.mode === 'create'
      if (pathsEqual(finalPath, current.path)) {
        setRenaming(null)
        if (isCreate && current.kind === 'file') onOpenFile?.(current.path)
        return null
      }
      if (!isCreate) {
        // 现有条目重命名：门控预检 → 存在性 → move/moveDir → 树 + store 更新 → 刷新父目录。
        const owner = findIdeTreeRoot(current.path, rootsRef.current)
        if (!owner) return t('agent.idePanel.fileRenameFailed', '重命名失败')
        try {
          const gate = await idePanelApi().getGateState(owner)
          if (gate.locked) return t('agent.idePanel.fileGateLocked', '目录已锁定')
        } catch (error) {
          getHostLogger().warn('重命名门控查询失败', { root: owner, error })
          return t('agent.idePanel.fileRenameFailed', '重命名失败')
        }
        let exists: unknown
        try {
          exists = await host.get(finalPath)
        } catch (error) {
          getHostLogger().warn('重命名存在性查询失败', { finalPath, error })
          return t('agent.idePanel.fileRenameFailed', '重命名失败')
        }
        if (exists) return t('agent.idePanel.newEntryExists', '同名文件或文件夹已存在')
        try {
          if (current.kind === 'file') await host.move(current.path, finalPath)
          else await host.moveDir(current.path, finalPath)
        } catch (error) {
          getHostLogger().warn('重命名现有条目失败', { from: current.path, to: finalPath, error })
          return t('agent.idePanel.fileRenameFailed', '重命名失败')
        }
        setTrees((prev) => ({ ...prev, [owner]: renameNodeInTree(prev[owner] ?? [], current.path, finalPath, name) }))
        idePanelStore.renameTreePath(current.path, finalPath)
        // 目录重命名后迁移展开键（大小写不敏感前缀）——否则旧展开键失配，目录折叠、
        // 其后代（子文件/子目录）从渲染中消失（数据虽已随 renameNodeInTree 重写）。
        if (current.kind === 'directory') {
          setExpandedKeys((prev) =>
            prev.map((k) => {
              const kl = k.toLowerCase()
              const ol = current.path.toLowerCase()
              if (kl === ol) return finalPath
              if (kl.startsWith(`${ol}/`)) return finalPath + k.slice(current.path.length)
              return k
            })
          )
        }
        setRenaming(null)
        await refreshDirOnly(parentDir)
        return null
      }
      let exists: unknown
      try {
        exists = await host.get(finalPath)
      } catch (error) {
        getHostLogger().warn('新建重命名存在性查询失败', { finalPath, error })
        return t('agent.idePanel.newEntryFailed', '新建失败')
      }
      if (exists) return t('agent.idePanel.newEntryExists', '同名文件或文件夹已存在')
      try {
        if (current.kind === 'file') await host.move(current.path, finalPath)
        else await host.moveDir(current.path, finalPath)
      } catch (error) {
        getHostLogger().warn('新建重命名失败', { from: current.path, to: finalPath, error })
        return t('agent.idePanel.newEntryFailed', '新建失败')
      }
      setTrees((prev) => {
        const root = findIdeTreeRoot(current.path, rootsRef.current) ?? findIdeTreeRoot(finalPath, rootsRef.current)
        if (!root) return prev
        return { ...prev, [root]: renameNodeInTree(prev[root] ?? [], current.path, finalPath, name) }
      })
      setRenaming(null)
      if (current.kind === 'file') onOpenFile?.(finalPath)
      return null
    },
    [onOpenFile, t, refreshDirOnly]
  )

  /** 取消重命名：create 删除占位物；existing 仅退出（不删除原文件/目录）。 */
  const cancelRename = useCallback(() => {
    const current = renamingRef.current
    if (!current) return
    setRenaming(null)
    if (current.mode !== 'create') return
    setTrees((prev) => {
      const root = findIdeTreeRoot(current.path, rootsRef.current)
      if (!root) return prev
      return { ...prev, [root]: removeTreeNode(prev[root] ?? [], current.path) }
    })
    const host = hostFileApi()
    if (!host) return
    const removal =
      current.kind === 'file' ? host.deleteExternalFile(current.path) : host.deleteExternalDir(current.path)
    removal.catch((error) => {
      getHostLogger().warn('取消新建删除占位物失败', { path: current.path, error })
    })
  }, [])

  // ---- 2026-12-05：复制 / 粘贴 / 在资源管理器中显示 ----

  /** 复制：把右击节点写入内部剪贴板（仅单个 file/directory），关闭菜单。 */
  const copyNode = useCallback((nodePath: string | null, nodeType: CreateNodeType) => {
    setContextMenu(null)
    if (!nodePath || (nodeType !== 'file' && nodeType !== 'directory')) return
    setFileClipboard({ path: nodePath, type: nodeType })
  }, [])

  /**
   * 粘贴：内部剪贴板源实体复制到目标目录（右击目录→该目录；文件→父目录；空白→activeRoot）。
   * 调 copyEntries([source], destDir)；成功后刷新目标目录（不插占位、不进入重命名）。
   */
  const pasteClipboard = useCallback(
    async (parentDir: string) => {
      setContextMenu(null)
      const entry = getFileClipboard()
      if (!entry) return
      const root = findIdeTreeRoot(parentDir, rootsRef.current)
      if (!root) {
        message.error(t('agent.idePanel.filePasteFailed', '粘贴失败'))
        return
      }
      const destDir = pathsEqual(parentDir, root) ? root : parentDir
      try {
        await idePanelApi().copyEntries([entry.path], destDir)
      } catch (error) {
        getHostLogger().warn('粘贴失败', { source: entry.path, destDir, error })
        message.error(
          ideErrorCode(error) === '[IDE_PANEL_GATE_LOCKED]'
            ? t('agent.idePanel.fileGateLocked', '目录已锁定')
            : t('agent.idePanel.filePasteFailed', '粘贴失败')
        )
        return
      }
      setExpandedKeys((prev) => (prev.includes(destDir) ? prev : [...prev, destDir]))
      await refreshDirOnly(destDir)
    },
    [t, refreshDirOnly]
  )

  /** 在文件资源管理器中显示（宿主 showInFolder；fail-soft）。 */
  const revealNode = useCallback((nodePath: string | null, nodeType: CreateNodeType) => {
    setContextMenu(null)
    if (!nodePath || (nodeType !== 'file' && nodeType !== 'directory')) return
    void hostShowInFolder(nodePath)
  }, [])

  /** 开始重命名现有条目（复用 NewEntryInput；取消不删除原物）。 */
  const beginRenameExisting = useCallback((nodePath: string | null, nodeType: CreateNodeType) => {
    setContextMenu(null)
    if (!nodePath || (nodeType !== 'file' && nodeType !== 'directory')) return
    setRenaming({ path: nodePath, kind: nodeType, mode: 'existing' })
  }, [])

  /** 键盘快捷键目标：选中文件优先，回退最近右击节点。 */
  const keyboardTarget = useCallback((): { path: string; type: 'file' | 'directory' } | null => {
    if (selectedFile) return { path: selectedFile, type: 'file' }
    return lastNodeRef.current
  }, [selectedFile])

  /** 树容器快捷键（菜单为主入口；Ctrl+C / Ctrl+V / F2）。 */
  const handleTreeKeyDown = useCallback(
    (event: ReactKeyboardEvent<HTMLDivElement>) => {
      if (renamingRef.current) return
      const mod = event.ctrlKey || event.metaKey
      const key = event.key.toLowerCase()
      if (mod && key === 'c') {
        const target = keyboardTarget()
        if (!target) return
        event.preventDefault()
        setFileClipboard({ path: target.path, type: target.type })
        return
      }
      if (mod && key === 'v') {
        if (!getFileClipboard()) return
        event.preventDefault()
        const target = keyboardTarget()
        const parentDir = target
          ? resolveCreateParentDir(target.path, target.type, rootsRef.current, activeRoot)
          : resolveCreateParentDir(null, null, rootsRef.current, activeRoot)
        if (parentDir) void pasteClipboard(parentDir)
        return
      }
      if (event.key === 'F2') {
        const target = keyboardTarget()
        if (!target) return
        event.preventDefault()
        beginRenameExisting(target.path, target.type)
      }
    },
    [keyboardTarget, activeRoot, pasteClipboard, beginRenameExisting]
  )

  const invalidMessage = useCallback(
    (reason: InvalidNameReason) => newEntryInvalidMessage(reason, t),
    [t]
  )

  const renderTreeTitle = useCallback(
    (node: IdePanelTreeNode, defaultTitle: ReactNode): ReactNode => {
      if (renaming && pathsEqual(renaming.path, node.path)) {
        return (
          <NewEntryInput
            initialName={node.name}
            kind={node.type === 'directory' ? 'directory' : 'file'}
            onCommit={commitRename}
            onCancel={cancelRename}
            invalidMessage={invalidMessage}
          />
        )
      }
      return defaultTitle
    },
    [renaming, commitRename, cancelRename, invalidMessage]
  )

  const handleNodeContextMenu = useCallback(
    (event: ReactMouseEvent, node: IdePanelTreeNode) => openContextMenu(event, node.path, node.type),
    [openContextMenu]
  )

  const loadRoot = useCallback(async (root: string) => {
    try {
      const result = await idePanelApi().listTree(root, 3)
      setTrees((prev) => ({ ...prev, [root]: result.tree }))
      // E48（OB-49）：降级可观测——主进程 watchRoot 失败时降级为可读（不 reject），
      // 经契约字段显式消费（改前：result.degraded 不被读取 → 静默降级）。
      if (result.degraded) {
        setDegradedInfo((prev) => ({ ...prev, [root]: result.degraded!.reason }))
      } else {
        setDegradedInfo((prev) => {
          if (!(root in prev)) return prev
          const next = { ...prev }
          delete next[root]
          return next
        })
      }
    } catch (error) {
      getHostLogger().warn('listTree 失败', { root, error })
      setTrees((prev) => ({ ...prev, [root]: [] }))
      setErrors((prev) => ({ ...prev, [root]: String((error as Error)?.message ?? error) }))
    }
  }, [])

  /**
   * E48（OB-49）核心：目录补载器（「展开即加载」）。
   * 主进程 treeList 首载 depth=3，截断处目录 children 恒 `[]`（depth<1 → return []）——
   * 本函数按需 listTree(dir, 1) 增量合并（与 E21 reveal 走链同款语义：OB-28
   * 「children 空一律视为未验证」，真空目录返回 [] 幂等无害）。失败进 errors
   * （渲染面可见，不静默）；watcher 回收限定非 roots 成员（reveal 链同款）。
   */
  const loadDir = useCallback(async (dir: string) => {
    const owner = findIdeTreeRoot(dir, rootsRef.current)
    if (!owner) return
    try {
      const result = await idePanelApi().listTree(dir, 1)
      setTrees((prev) => ({ ...prev, [owner]: mergeTreeChildren(prev[owner] ?? [], dir, result.tree) }))
      if (result.degraded) setDegradedInfo((prev) => ({ ...prev, [dir]: result.degraded!.reason }))
      if (!rootsRef.current.includes(dir)) {
        idePanelApi()
          .unwatchRoots([dir])
          .catch((error) => {
            getHostLogger().warn('展开补载 watcher 回收失败', { dir, error })
          })
      }
    } catch (error) {
      getHostLogger().warn('listTree 补载失败', { dir, error })
      setErrors((prev) => ({ ...prev, [dir]: String((error as Error)?.message ?? error) }))
    }
  }, [])

  useEffect(() => {
    for (const root of normalizedRoots) {
      if (!(root in trees) && !(root in errors)) void loadRoot(root)
    }
    // trees/errors 变化不重触发（按 root 首载幂等）
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [rootsKey])

  // E21：roots 增删同步展开键（保留用户手动展开的目录键；移除的 root 键清理）
  useEffect(() => {
    setExpandedKeys((prev) => {
      const dirKeys = prev.filter((key) => !key.startsWith('root::'))
      return [...dirKeys, ...normalizedRoots.map((root) => `root::${root}`)]
    })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [rootsKey])

  // P0-B（T9-N6b）：活动面埋点——树节点加载数快照（树态变化事件驱动，随 1Hz 上报帧采样；
  // 非周期探测）。仅统计已加载节点（当前真相，非累计）。
  useEffect(() => {
    let total = 0
    for (const key of Object.keys(trees)) total += countTreeNodes(trees[key] ?? [])
    ideActivityProbe.setTreeNodesLoaded(total)
  }, [trees])

  // E21 reveal 展开链（nonce 驱动，同 nonce 不重放）：计算祖先链 → 缺失目录逐级
  // listTree(1) 增量补载（收集后以最新 prev 为底重放合并，防执行期首载覆盖竞态）→
  // expandedKeys 并集展开（保留用户手动态）→ scrollTo 定位（E25 C2：挪至提交后 effect）。
  // 失败降级：单级 listTree 失败 warn 后停止补载，已就位链路照常展开（可见性优先，不炸树）。
  // E25 C3（f13 T9-N3）：deps 追加 roots——reveal 先于 roots 就绪到达时链空早退，nonce
  // 驱动不重放会静默丢失（悬挂）；roots 后到重放幂等（dirChildrenLoaded 已载即跳过、
  // expandedKeys 并集、scrollTo 重定位无害），roots 移除后链空自然早退。
  // E49（f14 SB7+ · OB-50）：链空不再静默——roots 非空而链空 = 目标在 roots 外
  // （结构前提缺失，合法输入），置 outsideReveal 渲染显式提示条（禁静默早退）；
  // roots 空窗口（E25 C3 悬挂格）不置位——结构前提缺失 ≠ 目标在范围外，防重放期误报闪烁。
  // 走链补载的 degraded 同 E48 消费（降级条可见）。
  const revealNonce = reveal?.nonce ?? 0
  // 2026-12-07（最大化/全屏还原定位）：记录已消费的 reveal nonce——首次运行（nonce 未变）
  // = 挂载期；点击文件只更新 activeFile 不更新 reveal，重挂时陈旧 reveal 会把树带到旧目标。
  // 若此时已有选中文件且与 reveal 不同，跳过本次陈旧 reveal，交给下方「挂载还原」按
  // selectedFile 定位（显式 reveal 的 nonce 变化路径不受影响）。
  const lastRevealNonceRef = useRef(revealNonce)
  useEffect(() => {
    if (!reveal) return
    const nonceChanged = reveal.nonce !== lastRevealNonceRef.current
    lastRevealNonceRef.current = reveal.nonce
    if (!nonceChanged && selectedFile && !pathsEqual(selectedFile, reveal.path)) return
    let cancelled = false
    void (async () => {
      const currentRoots = rootsRef.current
      const chain = ideTreeAncestorChain(reveal.path, currentRoots)
      if (chain.length === 0) {
        if (currentRoots.length > 0) {
          const norm = normalizeIdeRefPath(reveal.path)
          const lastSlash = norm.lastIndexOf('/')
          setOutsideReveal({ dir: lastSlash > 0 ? norm.slice(0, lastSlash) : norm, tail: norm.slice(lastSlash + 1) || norm })
        } else {
          setOutsideReveal(null)
        }
        return
      }
      setOutsideReveal(null)
      const root = findIdeTreeRoot(reveal.path, currentRoots)
      if (!root) return
      const dirs = chain.filter((key) => !key.startsWith('root::'))
      const loaded: Array<[string, IdePanelTreeNode[]]> = []
      let snapshot = treesRef.current[root] ?? []
      for (const dir of dirs) {
        if (cancelled) return
        if (dirChildrenLoaded(snapshot, dir)) continue
        try {
          const result = await idePanelApi().listTree(dir, 1)
          if (cancelled) return
          snapshot = mergeTreeChildren(snapshot, dir, result.tree)
          loaded.push([dir, result.tree])
          if (result.degraded) setDegradedInfo((prev) => ({ ...prev, [dir]: result.degraded!.reason }))
        } catch (error) {
          getHostLogger().warn('reveal 展开链加载失败', { dir, error })
          setErrors((prev) => ({ ...prev, [dir]: String((error as Error)?.message ?? error) }))
          break
        }
      }
      if (cancelled) return
      if (loaded.length > 0) {
        setTrees((prev) => {
          let next = prev[root] ?? []
          for (const [dir, children] of loaded) next = mergeTreeChildren(next, dir, children)
          return { ...prev, [root]: next }
        })
      }
      setExpandedKeys((prev) => Array.from(new Set([...prev, ...chain])))
      // OB-28② 回收（f13 T9-J.4）：walk 的 listTree(dir,1) 在主进程（idePanelIpc listTree
      // handler → watchRoot）对被列目录无条件挂 watcher + gateEvaluator.trackRoot 门控登记
      // ——reveal 链目录非 roots 成员，不回收则随 reveal 永久累积（chokidar 句柄 + 门控
      // 轮询面扩张）。仅回收本 walk 实际补载且非 roots 的目录（roots 成员的 watcher 由
      // 面板挂载期 watchRoots 域管理，不得触碰）；失败 warn 降级不阻断 reveal。
      const recycle = loaded.map(([dir]) => dir).filter((dir) => !currentRoots.includes(dir))
      if (recycle.length > 0) {
        idePanelApi()
          .unwatchRoots(recycle)
          .catch((error) => {
            getHostLogger().warn('reveal 展开链 watcher 回收失败', { dirs: recycle, error })
          })
      }
    })()
    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [revealNonce, rootsKey])

  // E25：selectedKeys 派生（selectedFile → 树侧实际 key 大小写不敏感映射；未映射到树
  // 数据时保留原值——antd 忽略不存在 key，与旧行为等价）。声明先于 scrollTo effect——
  // 其 deps 同步求值引用本 memo。
  const selectedKeys = useMemo<string[]>(() => {
    if (!selectedFile) return []
    for (const root of normalizedRoots) {
      const hit = treeKeyFor(selectedFile, trees[root] ?? [])
      if (hit) return [hit]
    }
    return [selectedFile]
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedFile, rootsKey, trees])

  // E25 C2（f13 T9-N3）：scrollTo 挪至提交后——原实现在 walk 内 setTrees/setExpandedKeys
  // 之后同步调用，React 18 批处理下此刻 treeData/expandedKeys 尚未提交，rc-virtual-list
  // 按旧数据定位 → 深层补载目标不在场 → 滚动 no-op。本 effect 体在提交后运行（deps 含
  // trees/expandedKeys——数据/展开态进场后重定位；key 用 selectedKeys 映射结果——树侧
  // 实际 key，入口形态大小写漂移时 reveal.path 直查不命中）。
  // E25 C2-②（通道B 活测取证）：antd Tree 的实例 scrollTo 仅**虚拟滚动**（设 height）生效，
  // 本树未设 height → scrollTo 静默 no-op（E21 以来即如此，jsdom try-catch 掩盖）——补 DOM
  // 兜底：selectedKeys[0] 即树节点 path（=NodeTitle data-path），scrollIntoView(block:center)
  // 达成「滚动到位」。rAF 等展开渲染落帧后再滚。
  useEffect(() => {
    if (!reveal) return
    const scrollToKey = selectedKeys[0] ?? reveal.path
    try {
      treeRef.current?.scrollTo({ key: scrollToKey })
    } catch {
      // jsdom/无测量环境 scrollTo 不可用——降级不炸
    }
    const raf = requestAnimationFrame(() => {
      try {
        const container = treeRef.current as unknown as { nativeElement?: HTMLElement } | null
        const root = container?.nativeElement ?? (treeRef.current as unknown as HTMLElement | null)
        const host = (root instanceof HTMLElement ? root : null) ?? document
        const el = host.querySelector(`[data-path="${escapeAttrValue(scrollToKey)}"]`)
        el?.scrollIntoView({ block: 'center' })
      } catch {
        // DOM 查询失败降级不炸（高亮已由 selectedKeys 承载）
      }
    })
    return () => cancelAnimationFrame(raf)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [revealNonce, trees, expandedKeys, selectedKeys])

  // ---- 2026-12-07：资源树 ⇄ 编辑器 **幂等定位**（人类核心诉求：编辑器显示什么，右侧树就
  // 定位到那里）。驱动源 = selectedFile（= idePanelStore.activeFile，单一真相源）+ active
  // （树区可见）。触发：
  //   ① selectedFile 变化（打开/跳转/切换文件）——即使 reveal 不 bump 也定位；
  //   ② active 由 false→true（退出最大化/全屏、树重新可见）；
  //   ③ 首挂载（active=true 起步）。
  // 动作：按 selectedFile 展开祖先链（缺失目录逐级 listTree 补载）→ expandedKeys 并集 →
  // 把待滚动目标交给提交后 effect 做视觉定位。不改 store、不计 reveal 埋点。
  // 未就绪（roots/root 首载未结算）时提前返回，等 trees/rootsKey 变化再试。
  const prevActiveRef = useRef(false)
  const lastSyncedFileRef = useRef<string | null>(null)
  useEffect(() => {
    const becameActive = active && !prevActiveRef.current
    prevActiveRef.current = active
    if (!active) return
    if (!selectedFile) {
      lastSyncedFileRef.current = null
      return
    }
    const currentRoots = rootsRef.current
    if (currentRoots.length === 0) return
    const ownerRoot = findIdeTreeRoot(selectedFile, currentRoots)
    if (!ownerRoot) {
      // 文件不在任何 root（合法外部文件）——树无法定位，标记已处理避免空转
      lastSyncedFileRef.current = selectedFile
      return
    }
    // root 首载未结算（loadRoot 尚未 setTrees）→ 等 trees 变化（避开首载覆盖竞态）
    if (treesRef.current[ownerRoot] === undefined) return
    if (!becameActive && lastSyncedFileRef.current === selectedFile) return
    lastSyncedFileRef.current = selectedFile
    let cancelled = false
    void (async () => {
      const chain = ideTreeAncestorChain(selectedFile, currentRoots)
      if (chain.length === 0) return
      const dirs = chain.filter((key) => !key.startsWith('root::'))
      const loaded: Array<[string, IdePanelTreeNode[]]> = []
      let snapshot = treesRef.current[ownerRoot] ?? []
      for (const dir of dirs) {
        if (cancelled) return
        if (dirChildrenLoaded(snapshot, dir)) continue
        try {
          const result = await idePanelApi().listTree(dir, 1)
          if (cancelled) return
          snapshot = mergeTreeChildren(snapshot, dir, result.tree)
          loaded.push([dir, result.tree])
          if (result.degraded) setDegradedInfo((prev) => ({ ...prev, [dir]: result.degraded!.reason }))
        } catch (error) {
          getHostLogger().warn('资源树定位展开链加载失败', { dir, error })
          break
        }
      }
      if (cancelled) return
      if (loaded.length > 0) {
        setTrees((prev) => {
          let next = prev[ownerRoot] ?? []
          for (const [dir, children] of loaded) next = mergeTreeChildren(next, dir, children)
          return { ...prev, [ownerRoot]: next }
        })
      }
      setExpandedKeys((prev) => Array.from(new Set([...prev, ...chain])))
      // 待滚动目标交给提交后 effect（用当时最新 trees 解析真实 key；命中前保留 pending 重试）
      setRestoreScrollTarget(selectedFile)
      // OB-28② 回收：walk 的 listTree(dir,1) 会在主进程挂 watcher——非 roots 成员须回收。
      const recycle = loaded.map(([dir]) => dir).filter((dir) => !currentRoots.includes(dir))
      if (recycle.length > 0) {
        idePanelApi()
          .unwatchRoots(recycle)
          .catch((error) => {
            getHostLogger().warn('资源树定位 watcher 回收失败', { dirs: recycle, error })
          })
      }
    })()
    return () => {
      cancelled = true
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [selectedFile, active, rootsKey, trees])

  // 2026-12-07：挂载还原后的**视觉**定位。等目标节点真实渲染（deps 含 trees/expandedKeys，
  // 在展开链提交后运行）再定位；key 在**滚动时**用最新 trees 解析（selectedFile 与树节点
  // 大小写/时序漂移时仍能命中）。未命中则保留 pending，下一次提交再试。
  // 优先对树滚动容器做纵向+横向矩形换算；若该容器实际不可滚（滚动在别的祖先），回退
  // `scrollIntoView(center)` 兜底。
  useEffect(() => {
    if (!restoreScrollTarget) return
    const container = treeContainerRef.current
    if (!container) return
    const ownerRoot = findIdeTreeRoot(restoreScrollTarget, rootsRef.current)
    if (!ownerRoot) return
    const key = treeKeyFor(restoreScrollTarget, trees[ownerRoot] ?? []) ?? restoreScrollTarget
    const el = container.querySelector(`[data-path="${escapeAttrValue(key)}"]`) as HTMLElement | null
    if (!el) return
    // ① 先 scrollIntoView：由浏览器滚动「真正可滚的祖先」——不预设滚动容器一定是 TreeContainer
    //    （实测退出全屏时若外层才是滚动体，仅改容器 scrollTop 会 clamp 到 0）。
    try {
      el.scrollIntoView({ block: 'center', inline: 'center' })
    } catch {
      // 退化环境无 scrollIntoView——继续走容器换算
    }
    // ② 再对树滚动容器做纵向+横向矩形换算（容器为滚动体时精确居中；非滚动体时为 no-op）。
    scrollNodeIntoTreeContainer(container, el)
    setRestoreScrollTarget(null)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [restoreScrollTarget, trees, expandedKeys])

  const dataNodes = useMemo<DataNode[]>(() => {
    const normActiveRoot = activeRoot ? normalizeIdeRootPath(activeRoot) : null
    return normalizedRoots.map((root) => {
      const rootName = root.split('/').pop() ?? root
      const children = trees[root]
        ? treeNodesToDataNodes(trees[root], onRefNode, { onNodeContextMenu: handleNodeContextMenu, renderTitle: renderTreeTitle })
        : []
      return {
        key: `root::${root}`,
        title: (
          <RootTitle
            data-testid="ide-panel-tree-root"
            data-root={root}
            data-active={normActiveRoot === root ? 'true' : 'false'}
            onContextMenu={(e) => openContextMenu(e, root, 'root')}
            onClick={() => onActiveRootChange?.(root)}>
            <RootAffectedDot root={root} />
            <RootName title={root}>{rootName}</RootName>
            <RootRemove
              title={t('agent.idePanel.removeRoot')}
              onClick={(e) => {
                e.stopPropagation()
                onRemoveRoot?.(root)
              }}>
              <X size={10} />
            </RootRemove>
          </RootTitle>
        ),
        children
      }
    })
    // F21 R12 案1：affectedPaths 已移出依赖——affected 变化不再重建 dataNodes（徽标订阅小件承载）
  }, [rootsKey, trees, onRefNode, handleNodeContextMenu, renderTreeTitle, openContextMenu, activeRoot, onActiveRootChange, onRemoveRoot, t])

  /**
   * R8-4：确认添加——归一（normalizeIdeRootPath：反斜杠/尾斜杠/盘符缺斜杠统一）→ 最小校验
   * （空/相对路径 inline 拒绝）→ onAddRoot（失败串 = 原因内联展示且保持打开；成功关闭）。
   * 改前：先关 Modal 再裸调 onAddRoot（畸形形态直送宿主 + 失败静默关闭）。
   */
  const confirmAddRoot = async () => {
    const normalized = normalizeIdeRootPath(addPath.trim())
    if (!normalized) {
      setAddError(t('agent.idePanel.addRootEmpty', '请输入目录路径'))
      return
    }
    if (!isAbsoluteIdeRootPath(normalized)) {
      setAddError(t('agent.idePanel.addRootAbsolute', '请输入绝对路径（如 D:/workspace）'))
      return
    }
    const failure = await onAddRoot?.(normalized)
    if (typeof failure === 'string') {
      setAddError(failure)
      return
    }
    setAddOpen(false)
    setAddPath('')
    setAddError(null)
  }

  /** R8-4：浏览…——宿主文件夹选择器（既有通道）；选中回填归一形态，无 API 时按钮不渲染。 */
  const handleBrowse = async () => {
    const selectFolder = hostSelectFolder()
    if (!selectFolder) return
    try {
      const picked = await selectFolder()
      if (picked) {
        setAddPath(picked.replace(/\\/g, '/'))
        setAddError(null)
      }
    } catch (error) {
      getHostLogger().warn('目录选择失败', { error })
    }
  }

  const openAddModal = () => {
    setAddError(null)
    setAddOpen(true)
  }

  /** R8-4：Modal 单点定义（空态/有 root 双分支共用——防两处漂移）。 */
  const addRootModal = (
    <AddRootModal
      open={addOpen}
      title={t('agent.idePanel.addRootTitle')}
      okText={t('agent.idePanel.addRootConfirm')}
      cancelText={t('agent.idePanel.addRootCancel')}
      onOk={() => void confirmAddRoot()}
      onCancel={() => {
        setAddOpen(false)
        setAddError(null)
      }}>
      <AddRootRow>
        <AddRootInput
          data-testid="ide-panel-add-root-input"
          value={addPath}
          onChange={(e) => {
            setAddPath(e.target.value)
            setAddError(null)
          }}
          placeholder={t('agent.idePanel.addRootPlaceholder', 'D:/workspace（如 D:\\workspace）')}
          onPressEnter={() => void confirmAddRoot()}
        />
        {hostSelectFolder() && (
          <AddRootBrowse data-testid="ide-panel-add-root-browse" onClick={() => void handleBrowse()}>
            {t('agent.idePanel.addRootBrowse', '浏览…')}
          </AddRootBrowse>
        )}
      </AddRootRow>
      {addError && <AddRootError data-testid="ide-panel-add-root-error">{addError}</AddRootError>}
    </AddRootModal>
  )

  if (roots.length === 0) {
    return (
      <TreeColumn>
        <EmptyState data-testid="ide-panel-tree-empty">{t('agent.idePanel.treeEmpty')}</EmptyState>
        <AddRootButton data-testid="ide-panel-add-root" onClick={openAddModal}>
          <FolderPlus size={12} />
          <span>{t('agent.idePanel.addRoot')}</span>
        </AddRootButton>
        {addRootModal}
      </TreeColumn>
    )
  }

  return (
    <TreeColumn>
      {/* R8-4：入口明显化——树区头部常驻入口（改前仅树列底部一处，人类活测「明显不能添加」）。
          标准位置（树动作区头）+ 单一入口（避免同视图双同名 testid 破坏消费方唯一性断言）。 */}
      <TreeHeader data-testid="ide-panel-tree-header">
        <HeaderAddRoot
          data-testid="ide-panel-add-root"
          title={t('agent.idePanel.addRoot')}
          onClick={openAddModal}>
          <FolderPlus size={11} />
          <span>{t('agent.idePanel.addRoot')}</span>
        </HeaderAddRoot>
      </TreeHeader>
      {/* E49（OB-50）：roots 外显式交代——编辑器照常打开而树零反馈的不对称收敛面。 */}
      {outsideReveal && (
        <OutsideBanner data-testid="ide-panel-tree-reveal-outside" data-dir={outsideReveal.dir}>
          <OutsideText>
            {t('agent.idePanel.revealOutside', '跳转目标不在资源树根范围')} · {outsideReveal.tail}
          </OutsideText>
          {onAddRoot && (
            <OutsideMount
              data-testid="ide-panel-tree-outside-mount"
              onClick={() => {
                void onAddRoot?.(outsideReveal.dir)
              }}>
              {t('agent.idePanel.revealOutsideMount', '挂载该目录为根')}
            </OutsideMount>
          )}
        </OutsideBanner>
      )}
      {/* E48（OB-49）：降级可观测——watch 降级 = 无 fs-event 推送，须手动刷新（非错误）。 */}
      {Object.keys(degradedInfo).length > 0 && (
        <DegradedBanner data-testid="ide-panel-tree-degraded">
          {Object.keys(degradedInfo).map((dir) => (
            <span key={dir}>
              {t('agent.idePanel.treeDegraded', '目录监听不可用，变更不自动刷新')} · {dir}
            </span>
          ))}
        </DegradedBanner>
      )}
      {/* E48（OB-49）：失败可见——listTree 失败显式渲染（改前 errors 只写不读 = 静默）。 */}
      {Object.keys(errors).length > 0 && (
        <ErrorBanner data-testid="ide-panel-tree-error">
          {Object.entries(errors).map(([key, msg]) => (
            <ErrorRow key={key}>
              <span>
                {t('agent.idePanel.treeLoadFailed', '加载失败')} · {key} — {msg}
              </span>
              <RetryButton
                data-testid="ide-panel-tree-retry"
                onClick={() => {
                  setErrors((prev) => {
                    const next = { ...prev }
                    delete next[key]
                    return next
                  })
                  // 重试路由：root 本体失败 → loadRoot（mergeTreeChildren 对树外路径 no-op，
                  // 不能代劳）；目录补载失败 → loadDir
                  if (rootsRef.current.some((r) => r === key)) void loadRoot(key)
                  else void loadDir(key)
                }}>
                {t('agent.idePanel.treeRetry', '重试')}
              </RetryButton>
            </ErrorRow>
          ))}
        </ErrorBanner>
      )}
      <TreeContainer
        ref={treeContainerRef}
        data-testid="ide-panel-tree"
        tabIndex={0}
        onKeyDown={handleTreeKeyDown}
        onContextMenu={(e) => openContextMenu(e, null, null)}>
        <TreeWrapper
          ref={treeRef}
          /* F21 R14 Lane B（热点⑤，2026-10-11）：关 Tree motion——antd 默认折叠动画
             （rc-tree MotionTreeNode 过渡记账）随选择态提交产生额外重渲成本（L3 剖面
             ×147/~60ms）；motion=false 直通 rc-tree（展开/折叠即时，选择/展开语义不变）。
             标定/验证：r14bTreeMotion.test.tsx（props 直通）+ 收口批 live 点文件长任务判据。 */
          motion={false}
          treeData={dataNodes}
          expandedKeys={expandedKeys}
          onExpand={(keys) => {
            const next = keys.map((key) => String(key))
            setExpandedKeys(next)
            // E48（OB-49）核心：展开即加载——新增展开的目录若 children 未验证（首载
            // depth3 截断处 children=[]）→ listTree(dir,1) 增量补载（OB-28 语义：空 =
            // 未验证，一律重验）。root:: 前缀不经此路（roots 首载由 loadRoot 覆盖）。
            // 承重验证（手法 #7）：摘除本段补载循环 → R1 两用例红重现
            // （red_ablation_e48_onExpand.txt），还原后绿恢复——深层到场确由本段承载。
            for (const key of next) {
              if (expandedKeys.includes(key) || key.startsWith('root::')) continue
              const owner = findIdeTreeRoot(key, rootsRef.current)
              if (!owner) continue
              if (!dirChildrenLoaded(treesRef.current[owner] ?? [], key)) void loadDir(key)
            }
          }}
          selectedKeys={selectedKeys}
          onSelect={(_keys, info) => {
            // E21：受控选中态由 selectedFile（store.activeFile）派生——onSelect 只转发
            // 打开意图（点击已选中文件经 info.node.key 仍触发，可切回 active）。
            // F21 R14 Lane B（热点⑤，2026-10-11）：先**乐观激活**（点击即选中——不等
            // handleOpenFile 的 IPC 回执；内容经 openFile 同键后到补齐），再转发打开。
            const key = String(info.node.key ?? '')
            if (key && !key.startsWith('root::')) {
              idePanelStore.optimisticActivateFile(key)
              onOpenFile?.(key)
            }
          }}
          blockNode
          showIcon
        />
      </TreeContainer>
      {addRootModal}
      {contextMenu &&
        createPortal(
          <ContextMenu
            ref={menuRef}
            role="menu"
            data-testid="ide-panel-tree-context-menu"
            style={{
              left: Math.min(contextMenu.x, Math.max(0, window.innerWidth - 172)),
              top: Math.min(contextMenu.y, Math.max(0, window.innerHeight - 240))
            }}
            onContextMenu={(e) => {
              e.preventDefault()
              e.stopPropagation()
            }}>
            <ContextMenuItem
              type="button"
              role="menuitem"
              data-testid="ide-panel-tree-menu-new-file"
              onClick={() => void beginCreate(contextMenu.parentDir, 'file')}>
              <FilePlus size={12} />
              <span>{t('agent.idePanel.newFile', '新建文件')}</span>
            </ContextMenuItem>
            <ContextMenuItem
              type="button"
              role="menuitem"
              data-testid="ide-panel-tree-menu-new-folder"
              onClick={() => void beginCreate(contextMenu.parentDir, 'directory')}>
              <FolderPlus size={12} />
              <span>{t('agent.idePanel.newFolder', '新建文件夹')}</span>
            </ContextMenuItem>
            <ContextMenuItem
              type="button"
              role="menuitem"
              data-testid="ide-panel-tree-menu-copy"
              disabled={!(contextMenu.nodePath && (contextMenu.nodeType === 'file' || contextMenu.nodeType === 'directory'))}
              onClick={() => copyNode(contextMenu.nodePath, contextMenu.nodeType)}>
              <Copy size={12} />
              <span>{t('agent.idePanel.fileCopy', '复制')}</span>
            </ContextMenuItem>
            <ContextMenuItem
              type="button"
              role="menuitem"
              data-testid="ide-panel-tree-menu-paste"
              disabled={!fileClipboard}
              onClick={() => void pasteClipboard(contextMenu.parentDir)}>
              <Clipboard size={12} />
              <span>{t('agent.idePanel.filePaste', '粘贴')}</span>
            </ContextMenuItem>
            <ContextMenuItem
              type="button"
              role="menuitem"
              data-testid="ide-panel-tree-menu-rename"
              disabled={!(contextMenu.nodePath && (contextMenu.nodeType === 'file' || contextMenu.nodeType === 'directory'))}
              onClick={() => beginRenameExisting(contextMenu.nodePath, contextMenu.nodeType)}>
              <Pencil size={12} />
              <span>{t('agent.idePanel.fileRename', '重命名')}</span>
            </ContextMenuItem>
            <ContextMenuItem
              type="button"
              role="menuitem"
              data-testid="ide-panel-tree-menu-reveal"
              disabled={!(contextMenu.nodePath && (contextMenu.nodeType === 'file' || contextMenu.nodeType === 'directory'))}
              onClick={() => revealNode(contextMenu.nodePath, contextMenu.nodeType)}>
              <FolderOpen size={12} />
              <span>{t('agent.idePanel.fileRevealInExplorer', '在资源管理器中显示')}</span>
            </ContextMenuItem>
          </ContextMenu>,
          document.body
        )}
    </TreeColumn>
  )
}

const TreeColumn = styled.div`
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
`

const TreeContainer = styled.div`
  flex: 1;
  min-height: 0;
  overflow: auto;
  padding: 4px 0;
`

/** R8-4：树区头部行（常驻入口落点——区头右侧，标准树动作位）。 */
const TreeHeader = styled.div`
  display: flex;
  align-items: center;
  justify-content: flex-end;
  padding: 2px 8px 0;
  flex-shrink: 0;
`

/** R8-4：头部「添加 root」入口（紧凑常驻；与空态 CTA 同 testid 语义）。 */
const HeaderAddRoot = styled.button`
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 6px;
  border: 1px dashed var(--color-border);
  border-radius: 5px;
  background: transparent;
  color: var(--color-text-2);
  font-size: 11px;
  cursor: pointer;

  &:hover {
    color: var(--color-primary);
    border-color: var(--color-primary);
  }
`

/** E49（OB-50）：roots 外交代条——琥珀色调（与 AffectedDot 语义同族：非错误、需注意）。 */
const OutsideBanner = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  margin: 4px 8px 0;
  padding: 3px 8px;
  border: 1px dashed #d97706;
  border-radius: 5px;
  color: #d97706;
  font-size: 11px;
  flex-shrink: 0;
`

const OutsideText = styled.span`
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

const OutsideMount = styled.button`
  border: 1px solid #d97706;
  border-radius: 4px;
  background: transparent;
  color: #d97706;
  font-size: 10px;
  padding: 1px 6px;
  cursor: pointer;
  flex-shrink: 0;
`

/** E48（OB-49）：降级条——蓝色系（降级为可读，非错误）。 */
const DegradedBanner = styled.div`
  margin: 4px 8px 0;
  padding: 3px 8px;
  border: 1px solid var(--color-primary, #1677ff);
  border-radius: 5px;
  color: var(--color-primary, #1677ff);
  font-size: 11px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex-shrink: 0;

  span {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
`

/** E48（OB-49）：错误条——红色系 + 行级重试。 */
const ErrorBanner = styled.div`
  margin: 4px 8px 0;
  padding: 3px 8px;
  border: 1px solid var(--color-error, #e5484d);
  border-radius: 5px;
  color: var(--color-error, #e5484d);
  font-size: 11px;
  display: flex;
  flex-direction: column;
  gap: 2px;
  flex-shrink: 0;
`

const ErrorRow = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  min-width: 0;

  > span {
    flex: 1;
    min-width: 0;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
`

const RetryButton = styled.button`
  border: 1px solid var(--color-error, #e5484d);
  border-radius: 4px;
  background: transparent;
  color: var(--color-error, #e5484d);
  font-size: 10px;
  padding: 1px 6px;
  cursor: pointer;
  flex-shrink: 0;
`

const TreeWrapper = styled(Tree)`
  background: transparent;
  font-size: 12px;

  .ant-tree-node-content-wrapper {
    font-size: 12px;
  }
`

const NodeTitle = styled.span`
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-width: 0;

  .ant-tree-title & {
    max-width: 100%;
  }
`

const NodeName = styled.span`
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

const AffectedDot = styled.span`
  color: #d97706;
  font-size: 10px;

  &::after {
    content: '●';
  }
`

const RefButton = styled.button`
  display: none;
  border: none;
  background: transparent;
  color: var(--color-primary);
  cursor: pointer;
  padding: 0 2px;
  flex-shrink: 0;

  .ant-tree-node-content-wrapper:hover & {
    display: inline-flex;
  }
`

const RootTitle = styled.span`
  display: inline-flex;
  align-items: center;
  gap: 4px;
  min-width: 0;

  &[data-active='true'] {
    color: var(--color-primary);
  }
`

const RootName = styled.span`
  font-weight: 600;
  color: inherit;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

const RootRemove = styled.button`
  display: none;
  border: none;
  background: transparent;
  color: var(--color-text-3, var(--color-text-2));
  cursor: pointer;
  padding: 0 2px;
  flex-shrink: 0;

  .ant-tree-node-content-wrapper:hover & {
    display: inline-flex;
  }
`

const AddRootButton = styled.button`
  display: flex;
  align-items: center;
  gap: 5px;
  margin: 4px 8px;
  padding: 3px 8px;
  border: 1px dashed var(--color-border);
  border-radius: 5px;
  background: transparent;
  color: var(--color-text-2);
  font-size: 11px;
  cursor: pointer;
  flex-shrink: 0;

  &:hover {
    color: var(--color-primary);
    border-color: var(--color-primary);
  }
`

const AddRootModal = styled(Modal)`
  .ant-modal-content {
    padding: 16px;
  }
`

/** R8-4：输入行（输入框 + 浏览按钮并排）。 */
const AddRootRow = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
`

const AddRootInput = styled(Input)`
  font-size: 12px;
  flex: 1;
  min-width: 0;
`

/** R8-4：浏览…按钮（宿主 selectFolder 既有通道；无 API 时不渲染）。 */
const AddRootBrowse = styled.button`
  flex-shrink: 0;
  padding: 4px 8px;
  border: 1px solid var(--color-border);
  border-radius: 5px;
  background: transparent;
  color: var(--color-text-2);
  font-size: 12px;
  cursor: pointer;

  &:hover {
    color: var(--color-primary);
    border-color: var(--color-primary);
  }
`

/** R8-4：Modal 内联错误（校验/宿主失败原因——失败保持打开可修正）。 */
const AddRootError = styled.div`
  margin-top: 6px;
  color: var(--color-error, #e5484d);
  font-size: 11px;
`

const EmptyState = styled.div`
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 1;
  min-height: 60px;
  color: var(--color-text-3, var(--color-text-2));
  font-size: 12px;
`

/** 2026-12-05：资源树右键上下文菜单（portal 到 body，fixed 坐标——避开 TreeContainer overflow 裁剪）。 */
const ContextMenu = styled.div`
  position: fixed;
  z-index: 2200;
  min-width: 150px;
  padding: 4px;
  border: 1px solid var(--color-border);
  border-radius: 6px;
  background: var(--modal-background, var(--color-background, #1f1f1f));
  box-shadow: 0 6px 20px rgba(0, 0, 0, 0.28);
  display: flex;
  flex-direction: column;
  gap: 2px;
`

const ContextMenuItem = styled.button`
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  padding: 5px 8px;
  border: none;
  border-radius: 4px;
  background: transparent;
  white-space: nowrap;
  color: var(--color-text-1, var(--color-text-2));
  font-size: 12px;
  text-align: left;
  cursor: pointer;

  &:hover {
    background: var(--color-hover, var(--color-background-soft));
    color: var(--color-primary);
  }

  &:disabled {
    opacity: 0.45;
    cursor: default;
  }

  &:disabled:hover {
    background: transparent;
    color: var(--color-text-1, var(--color-text-2));
  }
`

/** 2026-12-05：新建条目原位输入（独立组件局部态——逐字符不触顶层重渲）。 */
const NewEntryInputWrap = styled.span`
  display: inline-flex;
  flex-direction: column;
  gap: 2px;
  min-width: 120px;
  max-width: 100%;
`

const NewEntryField = styled.input`
  width: 150px;
  max-width: 100%;
  padding: 1px 4px;
  border: 1px solid var(--color-primary);
  border-radius: 4px;
  background: var(--color-background-soft, var(--color-background));
  color: var(--color-text-1, inherit);
  font-size: 12px;
  outline: none;
`

const NewEntryError = styled.span`
  color: var(--color-error, #e5484d);
  font-size: 10px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
`

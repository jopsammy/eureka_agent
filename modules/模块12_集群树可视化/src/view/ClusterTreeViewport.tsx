/**
 * f27 WP-E（B2/IS2）：集群树性能跟手路径——窗口容器（虚拟化）。
 *
 * 契约冻结（C2，2026-10-17 主线程冻结，逐字为准；topology §6.1）：
 *   `ClusterTreeViewport({ vm, layout, renderItem, windowLimit })`
 * 消费者：WP-B（以 `ClusterTreeNode` 作 `renderItem` 注入）/ WP-F（大 N 基准）。
 *
 * 纪律（WP-E brief，topology §八）：
 * - 只改渲染层：**不改变树的语义数据**（`vm` / `layout` 只读，不重排、不改序、不丢节点语义）；
 * - 硬上限：DOM 渲染节点数 ≤ `windowLimit`（`data-cluster-window-count` 与 DOM 计数一致）；
 * - omitted **显式**：省略数常驻属性（`data-cluster-omitted` 含 0）+ 可读文案，绝不静默丢节点；
 * - 窗口计算稳定：纯函数 `computeClusterWindow`（同输入同输出；滚动不足一行不跳窗）。
 *
 * 虚拟化选型（先查既有轮子，2026-10-20 结论）：
 * - Existing renderer virtual-list (@tanstack/react-virtual, measure-driven + overscan) and
 *   fixed-overscan=5 list wrappers both **lack an absolute window cap**,
 *   其渲染量随视口/测量浮动，无法钉「DOM 节点数 ≤ 窗上限」这一硬判据；
 * - 且复用需改共享组件（超出 WP-E 写面：只允许本文件 + browser 测试）。
 * ⇒ 本文件实现聚焦窗口容器：固定行高（布局已给 `rowHeight`）+ rAF 节流 + 纯函数窗口计算。
 * 待 WP-F 基准标定后，阈值与窗上限口径由基准钉死（本文件不预设性能通过）。
 *
 * 证据：test_reports/f27/wp-e/**（WP-F 汇总；本叶运行日志另见交付报告）。
 */
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode, type UIEvent } from 'react'

import type {
  ClusterTreeLayout,
  ClusterTreeLayoutNode,
  ClusterTreeNodeVM,
  ClusterTreeVM
} from '../domain/clusterTree'

/** 窗上限默认值（夹具/默认渲染口径；真实口径由 WP-F 基准标定）。 */
export const DEFAULT_CLUSTER_WINDOW_LIMIT = 40
/** 视口高度默认值（px）；调用方可覆写。 */
export const DEFAULT_CLUSTER_VIEWPORT_HEIGHT = 320

export interface ClusterWindowInput {
  /** 布局节点总数（= `layout.nodes.length`，顺序即先序序位）。 */
  total: number
  /** 当前滚动偏移（px）。 */
  scrollTop: number
  /** 视口高度（px）。 */
  viewportHeight: number
  /** 固定行高（px，来自布局）。 */
  rowHeight: number
  /** 窗上限（DOM 渲染节点数硬上限）。 */
  windowLimit: number
}

export interface ClusterWindowRange {
  /** 窗口首行（0 基；空树 = 0）。 */
  start: number
  /** 窗口末行（0 基，闭区间；空树 = -1）。 */
  end: number
  /** 窗口节点数（≤ windowLimit；空树 = 0）。 */
  count: number
  /** 窗口前被省略的节点数。 */
  omittedBefore: number
  /** 窗口后被省略的节点数。 */
  omittedAfter: number
}

const clamp = (value: number, min: number, max: number): number => Math.min(Math.max(value, min), max)

/**
 * 窗口计算（纯函数：零 I/O、零时间/随机源、不改输入）。
 *
 * 口径：
 * - `count = min(total, windowLimit)` —— 硬上限；若 `windowLimit < 可见行数`，视口允许留白
 *   （硬约束优先，不静默扩窗）；
 * - `start` 以首个可见行为锚并居中留出上下 overhang，再夹到 `[0, total - count]`；
 * - 滚动不足一行时 `start` 不变（行栅格稳定）。
 */
export const computeClusterWindow = (input: ClusterWindowInput): ClusterWindowRange => {
  const total = Number.isFinite(input.total) ? Math.max(0, Math.floor(input.total)) : 0
  const rowHeight = Number.isFinite(input.rowHeight) && input.rowHeight > 0 ? input.rowHeight : 1
  const viewportHeight = Number.isFinite(input.viewportHeight) ? Math.max(0, input.viewportHeight) : 0
  const requestedLimit = Number.isFinite(input.windowLimit)
    ? Math.floor(input.windowLimit)
    : DEFAULT_CLUSTER_WINDOW_LIMIT
  const limit = clamp(requestedLimit, 1, Math.max(1, total))

  if (total === 0) {
    return { start: 0, end: -1, count: 0, omittedBefore: 0, omittedAfter: 0 }
  }

  const count = Math.min(total, limit)
  const scrollTop = Number.isFinite(input.scrollTop) ? Math.max(0, input.scrollTop) : 0
  const firstVisible = clamp(Math.floor(scrollTop / rowHeight), 0, total - 1)
  const visibleRows = Math.max(1, Math.ceil(viewportHeight / rowHeight))
  const overhang = Math.max(0, Math.floor((count - visibleRows) / 2))
  const start = clamp(firstVisible - overhang, 0, total - count)
  const end = start + count - 1

  return { start, end, count, omittedBefore: start, omittedAfter: total - 1 - end }
}

export interface ClusterTreeViewportProps {
  /** C1 树视图模型（只读；窗口化不改语义数据）。 */
  vm: ClusterTreeVM
  /** C1 布局（只读；`rowHeight` / 行序 / 坐标为窗口计算唯一来源）。 */
  layout: ClusterTreeLayout
  /** 行渲染（WP-B 注入 `ClusterTreeNode`；本组件不感知节点视觉）。 */
  renderItem: (node: ClusterTreeNodeVM, layoutNode: ClusterTreeLayoutNode) => ReactNode
  /** 窗上限（DOM 渲染节点数硬上限）；缺省 `DEFAULT_CLUSTER_WINDOW_LIMIT`。 */
  windowLimit?: number
  /** 视口高度（px）；缺省 `DEFAULT_CLUSTER_VIEWPORT_HEIGHT`。 */
  height?: number
  className?: string
}

/**
 * 集群树窗口容器：固定行高窗口化渲染。
 *
 * - 只渲染 `[start, end]` 区间行（绝对定位到布局坐标 `y`，缩进取布局 `x`）；
 * - 滚动经 rAF 节流合并，避免高频滚动逐事件重渲染；
 * - 显式 omitted：根属性 + 状态条文案；`count + omitted = total` 恒成立（可复算）；
 * - 布局引用缺失节点时**显式标记**（`data-cluster-missing="true"`），不静默丢行。
 */
const ClusterTreeViewport = ({
  vm,
  layout,
  renderItem,
  windowLimit = DEFAULT_CLUSTER_WINDOW_LIMIT,
  height = DEFAULT_CLUSTER_VIEWPORT_HEIGHT,
  className
}: ClusterTreeViewportProps) => {
  const total = layout.nodes.length
  const scrollerRef = useRef<HTMLDivElement | null>(null)
  const rafRef = useRef<number | null>(null)
  const pendingScrollTopRef = useRef(0)
  const [scrollTop, setScrollTop] = useState(0)

  const windowRange = useMemo(
    () =>
      computeClusterWindow({
        total,
        scrollTop,
        viewportHeight: height,
        rowHeight: layout.rowHeight,
        windowLimit
      }),
    [total, scrollTop, height, layout.rowHeight, windowLimit]
  )

  const onScroll = useCallback((event: UIEvent<HTMLDivElement>) => {
    pendingScrollTopRef.current = event.currentTarget.scrollTop
    if (rafRef.current !== null) return
    rafRef.current = requestAnimationFrame(() => {
      rafRef.current = null
      setScrollTop(pendingScrollTopRef.current)
    })
  }, [])

  useEffect(() => {
    return () => {
      if (rafRef.current !== null) cancelAnimationFrame(rafRef.current)
      rafRef.current = null
    }
  }, [])

  // 布局变短（收拢/裁剪）时把滚动位置夹回合法区间：只修滚动位置，不动语义数据。
  useEffect(() => {
    const el = scrollerRef.current
    if (!el) return
    const maxTop = Math.max(0, layout.height - height)
    if (el.scrollTop > maxTop) {
      el.scrollTop = maxTop
      setScrollTop(maxTop)
    }
  }, [layout.height, height])

  const visibleNodes = windowRange.count > 0 ? layout.nodes.slice(windowRange.start, windowRange.end + 1) : []
  const omitted = total - windowRange.count
  const omittedLabel =
    total === 0
      ? '集群树：无节点'
      : omitted === 0
        ? `全部显示 ${total} / ${total}`
        : `省略 ${omitted} 个节点（窗口 ${windowRange.start + 1}–${windowRange.end + 1} / 共 ${total}）`

  return (
    <div
      className={className}
      data-cluster-viewport=""
      data-cluster-window-limit={windowRange.count > 0 ? Math.min(windowLimit, total) : windowLimit}
      data-cluster-window-count={windowRange.count}
      data-cluster-window-total={total}
      data-cluster-window-start={windowRange.start}
      data-cluster-window-end={windowRange.end} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeViewport.tsx:184:5:div" >
      <div
        data-cluster-omitted={omitted}
        data-cluster-omitted-before={windowRange.omittedBefore}
        data-cluster-omitted-after={windowRange.omittedAfter}
        data-cluster-omitted-explicit="true"
        style={{
          padding: '2px 8px',
          fontSize: 11,
          lineHeight: '16px',
          opacity: 0.7,
          userSelect: 'none'
        }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeViewport.tsx:192:7:div" >
        {omittedLabel}
      </div>
      <div
        ref={scrollerRef}
        data-cluster-viewport-scroller=""
        onScroll={onScroll}
        style={{ height, overflowY: 'auto', overflowX: 'hidden', position: 'relative' }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeViewport.tsx:206:7:div" >
        {total === 0 ? (
          <div data-cluster-empty="true" style={{ padding: '8px', fontSize: 12, opacity: 0.6 }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeViewport.tsx:212:11:div" >
            集群树：无节点
          </div>
        ) : (
          <div
            data-cluster-canvas=""
            style={{ position: 'relative', height: layout.height, width: '100%', minWidth: layout.width }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeViewport.tsx:216:11:div" >
            {visibleNodes.map((layoutNode: any) => {
              const node = vm.nodes[layoutNode.id]
              return (
                <div
                  key={layoutNode.id}
                  data-cluster-node={layoutNode.id}
                  data-cluster-row={layoutNode.row}
                  data-cluster-depth={layoutNode.depth}
                  data-cluster-missing={node ? 'false' : 'true'}
                  style={{
                    position: 'absolute',
                    top: layoutNode.y,
                    left: 0,
                    right: 0,
                    height: layout.rowHeight,
                    overflow: 'hidden'
                  }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeViewport.tsx:222:17:div" >
                  <div style={{ paddingLeft: layoutNode.x }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeViewport.tsx:236:19:div" >
                    {node ? (
                      renderItem(node, layoutNode)
                    ) : (
                      <span data-cluster-missing-node={layoutNode.id} style={{ fontSize: 12, opacity: 0.7 }} data-insp-path="D:/eureka_agent/modules/模块12_集群树可视化/src/view/ClusterTreeViewport.tsx:240:23:span" >
                        节点缺失：{layoutNode.id}
                      </span>
                    )}
                  </div>
                </div>
              )
            })}
          </div>
        )}
      </div>
    </div>
  )
}

export default ClusterTreeViewport

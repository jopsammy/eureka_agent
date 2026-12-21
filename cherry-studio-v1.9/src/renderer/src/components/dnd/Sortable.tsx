import type { Active, DropAnimation, Modifier, Over, UniqueIdentifier } from '@dnd-kit/core'
import {
  defaultDropAnimationSideEffects,
  DndContext,
  DragOverlay,
  KeyboardSensor,
  TouchSensor,
  useSensor,
  useSensors
} from '@dnd-kit/core'
import {
  restrictToFirstScrollableAncestor,
  restrictToHorizontalAxis,
  restrictToVerticalAxis,
  restrictToWindowEdges
} from '@dnd-kit/modifiers'
import {
  horizontalListSortingStrategy,
  rectSortingStrategy,
  SortableContext,
  sortableKeyboardCoordinates,
  verticalListSortingStrategy
} from '@dnd-kit/sortable'
import React, { useCallback, useMemo, useState } from 'react'
import { createPortal } from 'react-dom'
import styled from 'styled-components'

import { ItemRenderer } from './ItemRenderer'
import { SortableItem } from './SortableItem'
import type { RenderItemType } from './types'
import { PortalSafePointerSensor } from './utils'

interface SortableProps<T> {
  /** Array of sortable items */
  items: T[]
  /** Function or key to get unique identifier for each item */
  itemKey: keyof T | ((item: T) => string | number)
  /** Callback when sorting is complete, receives old and new indices */
  onSortEnd: (event: { oldIndex: number; newIndex: number }) => void
  /** Callback when drag starts, will be passed to dnd-kit's onDragStart */
  onDragStart?: (event: { active: Active }) => void
  /** Callback when drag ends, will be passed to dnd-kit's onDragEnd */
  onDragEnd?: (event: { over: Over }) => void
  /** Function to render individual item, receives item data and drag state */
  renderItem: RenderItemType<T>
  /** Layout type - 'list' for vertical/horizontal list, 'grid' for grid layout */
  layout?: 'list' | 'grid'
  /** Whether sorting is horizontal */
  horizontal?: boolean
  /** Whether to use drag overlay
   * If you want to hide ghost item, set showGhost to false rather than useDragOverlay.
   */
  useDragOverlay?: boolean
  /** Whether to show ghost item, only works when useDragOverlay is true */
  showGhost?: boolean
  /** Item list class name */
  className?: string
  /** Item list style */
  listStyle?: React.CSSProperties
  /** Item style */
  itemStyle?: React.CSSProperties
  /** Item gap */
  gap?: number | string
  /** Restrictions, shortcuts for some modifiers */
  restrictions?: {
    /** Add modifier restrictToWindowEdges */
    windowEdges?: boolean
    /** Add modifier restrictToFirstScrollableAncestor */
    scrollableAncestor?: boolean
  }
  /** Additional modifiers */
  modifiers?: Modifier[]
}

// F17 R7-B3-ABL：DndContext 消融直通替身（仅当 window.__b3_ablate_dnd===1 时启用）。
// 带命中计数（window.__b3_abl_hit_dnd）供器械自检：证明消融路径确实被渲染（非静默未生效）。
const B3DndPassThrough: React.FC<{ children?: React.ReactNode }> = ({ children }) => {
  ;(globalThis as { __b3_abl_hit_dnd?: number }).__b3_abl_hit_dnd =
    ((globalThis as { __b3_abl_hit_dnd?: number }).__b3_abl_hit_dnd ?? 0) + 1
  return <>{children}</>
}

function Sortable<T>({
  items,
  itemKey,
  onSortEnd,
  onDragStart: customOnDragStart,
  onDragEnd: customOnDragEnd,
  renderItem,
  layout = 'list',
  horizontal = false,
  useDragOverlay = true,
  showGhost = false,
  className,
  listStyle,
  itemStyle,
  gap,
  restrictions,
  modifiers: customModifiers
}: SortableProps<T>) {
  const sensors = useSensors(
    useSensor(PortalSafePointerSensor, {
      activationConstraint: {
        distance: 8
      }
    }),
    useSensor(TouchSensor, {
      activationConstraint: {
        delay: 100,
        tolerance: 5
      }
    }),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates
    })
  )

  const getId = useCallback(
    (item: T) => (typeof itemKey === 'function' ? itemKey(item) : (item[itemKey] as string | number)),
    [itemKey]
  )

  const itemIds = useMemo(() => items.map(getId), [items, getId])

  const [activeId, setActiveId] = useState<UniqueIdentifier | null>(null)

  const activeItem = activeId ? items.find((item) => getId(item) === activeId) : null

  // F17 R7-B3-ABL（2026-10-09）：波普尔消融开关（仅测量用，默认关、零行为变更、可回退）。
  // window.__b3_ablate_dnd === 1 ⇒ 以直通替身顶替 @dnd-kit DndContext：其 context value 每渲染换
  // 身份、消费者横跨整壳；替身使子树读取 @dnd-kit 模块级默认 context（身份稳定），用于判定
  // 「放大器 vs 触发源」。undefined（默认）⇒ 与改前逐字一致。
  const __b3AblateDnd = (globalThis as { __b3_ablate_dnd?: number }).__b3_ablate_dnd === 1
  const Dnd: typeof DndContext = __b3AblateDnd
    ? (B3DndPassThrough as unknown as typeof DndContext)
    : DndContext

  const getIndex = (id: UniqueIdentifier) => itemIds.indexOf(id)

  const activeIndex = activeId ? getIndex(activeId) : -1

  const handleDragStart = ({ active }) => {
    customOnDragStart?.({ active })
    if (active) {
      setActiveId(active.id)
    }
  }

  const handleDragEnd = ({ over }) => {
    setActiveId(null)

    customOnDragEnd?.({ over })
    if (over) {
      const overIndex = getIndex(over.id)
      if (activeIndex !== overIndex) {
        onSortEnd({ oldIndex: activeIndex, newIndex: overIndex })
      }
    }
  }

  const handleDragCancel = () => {
    setActiveId(null)
  }

  const strategy =
    layout === 'list' ? (horizontal ? horizontalListSortingStrategy : verticalListSortingStrategy) : rectSortingStrategy

  const { windowEdges = false, scrollableAncestor = false } = restrictions ?? {}

  const modifiers = useMemo<Modifier[]>(
    () => [
      ...(layout === 'list' ? [horizontal ? restrictToHorizontalAxis : restrictToVerticalAxis] : []),
      ...(windowEdges ? [restrictToWindowEdges] : []),
      ...(scrollableAncestor ? [restrictToFirstScrollableAncestor] : []),
      ...(customModifiers ?? [])
    ],
    [layout, horizontal, windowEdges, scrollableAncestor, customModifiers]
  )

  const dropAnimation: DropAnimation = useMemo(
    () => ({
      sideEffects: defaultDropAnimationSideEffects({
        styles: {
          active: { opacity: showGhost ? '0.25' : '0' }
        }
      })
    }),
    [showGhost]
  )

  return (
    <Dnd
      sensors={sensors}
      onDragStart={handleDragStart}
      onDragEnd={handleDragEnd}
      onDragCancel={handleDragCancel}
      modifiers={modifiers}>
      <SortableContext items={itemIds} strategy={strategy}>
        <ListWrapper
          className={className}
          data-layout={layout}
          data-direction={horizontal ? 'horizontal' : 'vertical'}
          $gap={gap}
          style={listStyle}>
          {items.map((item, index) => (
            <SortableItem
              key={itemIds[index]}
              id={itemIds[index]}
              index={index}
              item={item}
              renderItem={renderItem}
              useDragOverlay={useDragOverlay}
              showGhost={showGhost}
              itemStyle={itemStyle}
            />
          ))}
        </ListWrapper>
      </SortableContext>

      {useDragOverlay &&
        createPortal(
          <DragOverlay adjustScale dropAnimation={dropAnimation}>
            {activeItem && <ItemRenderer item={activeItem} renderItem={renderItem} itemStyle={itemStyle} dragOverlay />}
          </DragOverlay>,
          document.body
        )}
    </Dnd>
  )
}

const ListWrapper = styled.div<{ $gap?: number | string }>`
  gap: ${({ $gap }) => $gap};

  &[data-layout='grid'] {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    width: 100%;

    @media (max-width: 768px) {
      grid-template-columns: 1fr;
    }
  }

  &[data-layout='list'] {
    display: flex;
    align-items: center;
  }

  &[data-layout='list'][data-direction='horizontal'] {
    flex-direction: row;
  }

  &[data-layout='list'][data-direction='vertical'] {
    flex-direction: column;
  }
`

export default Sortable

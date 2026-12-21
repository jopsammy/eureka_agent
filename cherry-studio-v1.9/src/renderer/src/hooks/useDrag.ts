// import { loggerService } from '@logger'
import { useCallback, useState } from 'react'

// const logger = loggerService.withContext('useDrag')

export interface UseDragOptions {
  /**
   * 放行 MIME 白名单（E13）：drop 的 dataTransfer.types 命中任一 MIME 时，
   * 本层不拦截（不 preventDefault/stopPropagation）、不消费（不调 onDrop），
   * 事件自然冒泡到外层 handler（如 InputbarShell 的 handleIdeRefDrop）。
   * 缺省 = 旧行为（无条件拦截），既有使用者零劣化。
   */
  passthroughMimeTypes?: readonly string[]
}

export const useDrag = <T extends HTMLElement>(
  onDrop?: (e: React.DragEvent<T>) => Promise<void> | void,
  options?: UseDragOptions
) => {
  const [isDragging, setIsDragging] = useState(false)

  const handleDragOver = useCallback((e: React.DragEvent<T>) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragging(true)
  }, [])

  const handleDragEnter = useCallback((e: React.DragEvent<T>) => {
    e.preventDefault()
    e.stopPropagation()
    setIsDragging(true)
  }, [])

  const handleDragLeave = useCallback((e: React.DragEvent<T>) => {
    e.preventDefault()
    e.stopPropagation()
    // 确保是离开当前元素，而不是进入子元素
    // logger.debug('drag leave', { currentTarget: e.currentTarget, relatedTarget: e.relatedTarget })
    if (e.currentTarget.contains(e.relatedTarget as Node)) {
      return
    }
    setIsDragging(false)
  }, [])

  const handleDrop = useCallback(
    async (e: React.DragEvent<T>) => {
      // E13 放行：命中 passthroughMimeTypes 的 drop 不由本层消费——仅复位拖拽视觉态，
      // 不拦截事件，使其冒泡到外层 handler（断链修复：x-ide-ref 须到达 InputbarShell）
      if (options?.passthroughMimeTypes?.some((mime) => e.dataTransfer.types.includes(mime))) {
        setIsDragging(false)
        return
      }
      e.preventDefault()
      e.stopPropagation()
      setIsDragging(false)
      await onDrop?.(e)
    },
    [onDrop, options]
  )

  return { isDragging, setIsDragging, handleDragOver, handleDragEnter, handleDragLeave, handleDrop }
}

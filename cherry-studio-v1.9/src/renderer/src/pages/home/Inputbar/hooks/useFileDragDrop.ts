import { loggerService } from '@logger'
import { useDrag } from '@renderer/hooks/useDrag'
import type { FileMetadata } from '@renderer/types'
import { filterSupportedFiles } from '@renderer/utils'
import { getFilesFromDropEvent, getTextFromDropEvent } from '@renderer/utils/input'
import type { TFunction } from 'i18next'
import { useCallback } from 'react'

const logger = loggerService.withContext('useFileDragDrop')

/**
 * E13：IDE 面板引用拖放 MIME（契约值只读引用——权威源 = 模块8 IdeFileTree.tsx:46
 * IDE_REF_DRAG_MIME；cherry 侧先例 = AgentSessionInputbar.tsx:572 同款字面量）。
 * 内层（本 hook）不认 x-ide-ref——命中时放行冒泡到外层 InputbarShell 的
 * handleIdeRefDrop（与加号路径同入 addRefs，幂等同效）。
 */
const IDE_REF_DRAG_MIME = 'application/x-ide-ref'

/** 模块级常量（静态引用，避免每次 render 重建 options 致 useDrag 的 useCallback 失效） */
const DRAG_PASSTHROUGH_OPTIONS = { passthroughMimeTypes: [IDE_REF_DRAG_MIME] } as const

export interface UseFileDragDropOptions {
  supportedExts: string[]
  setFiles: (updater: (prevFiles: FileMetadata[]) => FileMetadata[]) => void
  onTextDropped?: (text: string) => void
  enabled?: boolean
  t: TFunction
}

/**
 * Inputbar 文件拖拽上传 Hook
 *
 * 处理文件拖拽、文本拖拽，支持文件类型过滤和错误提示
 *
 * @param options - 拖拽配置选项
 * @returns 拖拽状态和事件处理函数
 *
 * @example
 * ```tsx
 * const dragDrop = useFileDragDrop({
 *   supportedExts: ['.png', '.jpg', '.pdf'],
 *   setFiles: (updater) => setFiles(updater),
 *   onTextDropped: (text) => setText(text),
 *   enabled: true,
 *   t: useTranslation().t
 * })
 *
 * <div
 *   onDragEnter={dragDrop.handleDragEnter}
 *   onDragLeave={dragDrop.handleDragLeave}
 *   onDragOver={dragDrop.handleDragOver}
 *   onDrop={dragDrop.handleDrop}
 *   className={dragDrop.isDragging ? 'dragging' : ''}
 * >
 *   Drop files here
 * </div>
 * ```
 */
export function useFileDragDrop(options: UseFileDragDropOptions) {
  const handleDrop = useCallback(
    async (event: React.DragEvent<HTMLDivElement>) => {
      if (!options.enabled) {
        return
      }

      // 处理文本拖拽
      const droppedText = await getTextFromDropEvent(event)
      if (droppedText) {
        options.onTextDropped?.(droppedText)
      }

      // 处理文件拖拽
      const droppedFiles = await getFilesFromDropEvent(event).catch((err) => {
        logger.error('handleDrop:', err)
        return null
      })

      if (droppedFiles) {
        const supportedFiles = await filterSupportedFiles(droppedFiles, options.supportedExts)
        if (supportedFiles.length > 0) {
          options.setFiles((prevFiles) => [...prevFiles, ...supportedFiles])
        }

        // 如果有不支持的文件，显示提示
        if (droppedFiles.length > 0 && supportedFiles.length !== droppedFiles.length) {
          window.toast.info(
            options.t('chat.input.file_not_supported_count', {
              count: droppedFiles.length - supportedFiles.length
            })
          )
        }
      }
    },
    [options]
  )

  // E13：x-ide-ref drop 放行（不拦截、不消费）→ 冒泡至外层 InputbarShell.handleIdeRefDrop
  const dragState = useDrag(handleDrop, DRAG_PASSTHROUGH_OPTIONS)

  return {
    isDragging: options.enabled ? dragState.isDragging : false,
    setIsDragging: dragState.setIsDragging,
    handleDragOver: options.enabled ? dragState.handleDragOver : undefined,
    handleDragEnter: options.enabled ? dragState.handleDragEnter : undefined,
    handleDragLeave: options.enabled ? dragState.handleDragLeave : undefined,
    handleDrop: options.enabled ? dragState.handleDrop : undefined
  }
}

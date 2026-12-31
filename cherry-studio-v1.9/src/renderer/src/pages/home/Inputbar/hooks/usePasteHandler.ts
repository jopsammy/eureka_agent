import PasteService from '@renderer/services/PasteService'
import type { FileMetadata } from '@renderer/types'
import type { TFunction } from 'i18next'
import { useCallback } from 'react'

export interface UsePasteHandlerOptions {
  supportedExts: string[]
  setFiles: (updater: (prevFiles: FileMetadata[]) => FileMetadata[]) => void
  t: TFunction
}

/**
 * Inputbar 专用粘贴处理 Hook（文件 / 图片 / 短文本）。
 *
 * 长文本折叠为胶囊由输入框的 CapsuleEditor 自己处理（都在文字流里）；这里只负责
 * 文件 / 图片粘贴（PasteService）与短文本的浏览器默认行为。
 */
export function usePasteHandler(options: UsePasteHandlerOptions) {
  const handlePaste = useCallback(
    async (event: ClipboardEvent) => {
      return await PasteService.handlePaste(event, options.supportedExts, options.setFiles, options.t)
    },
    [options]
  )

  return { handlePaste }
}

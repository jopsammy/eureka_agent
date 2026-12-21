/**
 * IDE 资源树内部剪贴板（2026-12-05 复制/粘贴）。
 *
 * 设计裁决（变更档 .trae/documents/20261205_模块8_IDE文件复制粘贴重命名.md §2.1）：
 * **内部剪贴板**——模块级内存，不碰系统剪贴板（不用 navigator.clipboard / Electron
 * clipboard / PowerShell）。复制仅记录单个节点；粘贴时把该源路径实体复制到目标目录
 * （实际复制落盘由主进程 `ide-panel:file-copy` 通道完成）。
 *
 * API（冻结）：
 * - `getFileClipboard()`：当前剪贴板条目（null = 空）；
 * - `setFileClipboard(entry)`：写入/清空（通知订阅者）；
 * - `subscribeFileClipboard(listener)`：订阅变更（返回退订函数）；
 * - `resetFileClipboardForTest()`：测试隔离（清空 + 通知）。
 */

export type FileClipboardEntry = { path: string; type: 'file' | 'directory' }

let current: FileClipboardEntry | null = null
const listeners = new Set<() => void>()

/** 读取当前剪贴板条目（引用稳定——未变更时同一引用，供 useSyncExternalStore 消费）。 */
export function getFileClipboard(): FileClipboardEntry | null {
  return current
}

/** 写入/清空剪贴板（set(null) = 清空），并通知所有订阅者。 */
export function setFileClipboard(entry: FileClipboardEntry | null): void {
  current = entry
  for (const listener of [...listeners]) listener()
}

/** 订阅剪贴板变更；返回退订函数。 */
export function subscribeFileClipboard(listener: () => void): () => void {
  listeners.add(listener)
  return () => {
    listeners.delete(listener)
  }
}

/** 测试隔离（生产不调用）：清空并通知现有订阅者。 */
export function resetFileClipboardForTest(): void {
  current = null
  for (const listener of [...listeners]) listener()
}

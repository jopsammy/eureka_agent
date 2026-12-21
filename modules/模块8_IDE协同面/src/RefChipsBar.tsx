/**
 * E3/E4 引用 chip 条（S4.5 T14 Batch 3 · agents 工作台输入框）。
 *
 * 设计书出处：E3.1「树/编辑器 dragstart → 聊天框 drop 生成引用 chip」+
 * 勘察 R-06 重心校正（真实缺口 = DroppedRef chip 模型 + sendMessage 拼接改造，
 * OS 拖放附件模型已由 InputbarCore 的 useFileDragDrop 承接——两模型并存：
 * 附件走 files、引用走 chips）；E4.1 `@path#L10-20` chip。
 *
 * 数据流：idePanelStore.pendingRefs（面板树「+」/编辑器「引用选中行」发布）→
 * 本组件消费合并进本地 chips；面板内 HTML5 拖放（IDE_REF_DRAG_MIME）drop
 * 亦并入（与 OS 文件拖放互不干扰——自定义 MIME 与 dataTransfer.files 正交）。
 */
import { X } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import { IDE_REF_DRAG_MIME } from './IdeFileTree'
import { idePanelStore, useIdePanelStore } from './idePanelStore'
import { REF_MAX_COUNT, formatRefChipLabel, type DroppedRef } from './refChip'

export interface IdeRefChips {
  chips: DroppedRef[]
  addRefs: (refs: DroppedRef[]) => void
  removeAt: (index: number) => void
  clear: () => void
  handleIdeRefDrop: (event: React.DragEvent) => void
  ChipsBar: React.ReactNode
}

/** chip 状态 hook（AgentSessionInputbar 消费——pendingRefs 订阅 + drop 合并）。 */
export function useIdeRefChips(onTooMany?: () => void): IdeRefChips {
  const { t } = useTranslation()
  const { pendingRefs } = useIdePanelStore()
  const [chips, setChips] = useState<DroppedRef[]>([])
  const onTooManyRef = useRef(onTooMany)
  onTooManyRef.current = onTooMany

  // 面板发布 → 消费合并（pendingRefs 变化即消费——consumeRefs 清零防重放）
  useEffect(() => {
    if (pendingRefs.length === 0) return
    const refs = idePanelStore.consumeRefs()
    if (refs.length === 0) return
    setChips((prev) => {
      const next = [...prev, ...refs]
      if (next.length > REF_MAX_COUNT) {
        onTooManyRef.current?.()
        return next.slice(0, REF_MAX_COUNT)
      }
      return next
    })
  }, [pendingRefs])

  const addRefs = useCallback((refs: DroppedRef[]) => {
    setChips((prev) => {
      const next = [...prev, ...refs]
      return next.length > REF_MAX_COUNT ? next.slice(0, REF_MAX_COUNT) : next
    })
  }, [])

  const removeAt = useCallback((index: number) => {
    setChips((prev) => prev.filter((_, i) => i !== index))
  }, [])

  const clear = useCallback(() => setChips([]), [])

  // 面板内拖放（IDE_REF_DRAG_MIME——与 OS 文件拖放正交，互不干扰）
  const handleIdeRefDrop = useCallback(
    (event: React.DragEvent) => {
      const raw = event.dataTransfer.getData(IDE_REF_DRAG_MIME)
      if (!raw) return
      event.preventDefault()
      event.stopPropagation()
      try {
        const parsed = JSON.parse(raw) as { path?: unknown; type?: unknown }
        if (typeof parsed.path === 'string' && (parsed.type === 'file' || parsed.type === 'directory')) {
          addRefs([{ path: parsed.path, type: parsed.type }])
        }
      } catch {
        // 非 JSON 载荷忽略
      }
    },
    [addRefs]
  )

  const ChipsBar =
    chips.length > 0 ? (
      <ChipsContainer data-testid="ide-ref-chips" data-count={chips.length}>
        {chips.map((ref, index) => (
          <Chip key={`${ref.path}-${ref.lines?.[0] ?? ''}-${index}`} data-testid="ide-ref-chip" data-type={ref.type}>
            <ChipLabel title={ref.path}>{formatRefChipLabel(ref)}</ChipLabel>
            <ChipRemove data-testid="ide-ref-chip-remove" onClick={() => removeAt(index)}>
              <X size={9} />
            </ChipRemove>
          </Chip>
        ))}
        <ChipHint>{t('agent.idePanel.chipHint')}</ChipHint>
      </ChipsContainer>
    ) : null

  return { chips, addRefs, removeAt, clear, handleIdeRefDrop, ChipsBar }
}

const ChipsContainer = styled.div`
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  padding: 4px 8px 0;
`

const Chip = styled.span`
  display: inline-flex;
  align-items: center;
  gap: 3px;
  padding: 1px 6px;
  border: 1px solid var(--color-primary);
  border-radius: 4px;
  font-size: 11px;
  color: var(--color-primary);
  background: rgba(24, 144, 255, 0.05);
  max-width: 220px;
`

const ChipLabel = styled.span`
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

const ChipRemove = styled.button`
  display: inline-flex;
  align-items: center;
  border: none;
  background: transparent;
  color: var(--color-primary);
  cursor: pointer;
  padding: 0;

  &:hover {
    color: #ff4d4f;
  }
`

const ChipHint = styled.span`
  align-self: center;
  font-size: 10px;
  color: var(--color-text-3, var(--color-text-2));
`

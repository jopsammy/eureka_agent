/**
 * IDE 面板 diff 视图（S4.5 T14 Batch 3 · 裁决-2：diff 载体升级 Monaco DiffEditor
 * 统一——FileDiff（@pierre/diffs）从 idepanel 退役，Cherry 其他区域不动）。
 *
 * 数据源（E18 + 场③ ③-1）：
 * - EC-7 上下文 affectedFiles（baseline vs current 字符串对——T13 数据源原样）；
 * - E18 sessionDiff 为清单级（{path, kind}——基线只存指纹不存内容，契约
 *   ipc.schema SessionDiffResponse 无 baseline 内容字段；单文件内容级 diff 由
 *   EC-7 双内容源承载，会话 diff 清单呈现 + 点击打开当前版本，登记变更文档）。
 */
import { useMemo } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import type { Ec7AffectedFile } from './idePanelContext'
import { IdeDiffView } from './IdeDiffView'

export interface IdeDiffPanelProps {
  /** 受影响文件列表（EC-7 上下文；空时呈现空态提示）。 */
  files: Ec7AffectedFile[]
  /** 当前选中的文件路径（缺省取第一个）。 */
  selectedPath?: string
}

export function IdeDiffPanel({ files, selectedPath }: IdeDiffPanelProps) {
  const { t } = useTranslation()

  const active = useMemo(() => {
    if (files.length === 0) return null
    return files.find((f) => f.path === selectedPath) ?? files[0]
  }, [files, selectedPath])

  if (!active) {
    return <EmptyState data-testid="ide-panel-diff-empty">{t('agent.idePanel.diffEmpty')}</EmptyState>
  }

  return (
    <DiffContainer data-testid="ide-panel-diff" data-path={active.path}>
      <DiffFilePath title={active.path}>{active.path}</DiffFilePath>
      <DiffBody>
        <IdeDiffView path={active.path} original={active.baseline} modified={active.current} />
      </DiffBody>
    </DiffContainer>
  )
}

const DiffContainer = styled.div`
  display: flex;
  flex-direction: column;
  min-height: 0;
  flex: 1;
  overflow: hidden;
`

const DiffFilePath = styled.div`
  padding: 4px 10px;
  font-size: 11px;
  color: var(--color-text-2);
  border-bottom: 0.5px solid var(--color-border);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex-shrink: 0;
`

const DiffBody = styled.div`
  display: flex;
  flex: 1;
  min-height: 0;
`

const EmptyState = styled.div`
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 1;
  min-height: 80px;
  color: var(--color-text-3, var(--color-text-2));
  font-size: 12px;
`

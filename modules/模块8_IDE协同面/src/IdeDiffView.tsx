/**
 * Monaco DiffEditor 统一 diff 视图（S4.5 T14 Batch 3 · 裁决-2：diff 载体终局
 * = Monaco DiffEditor 统一，FileDiff 从 idepanel 退役——GN-004 O-7 防双轨）。
 *
 * 设计书出处：E18「单文件 Monaco DiffEditor 对比（Monaco 自带）」；承载输入 =
 * EC-7 上下文 affectedFiles（baseline vs current，T13 数据源原样）。
 * 只读对比面（编辑在 IdeEditorPane；Monaco 侧禁持久化 worker/TS worker）。
 *
 * F21 R10 M3-B（2026-10-08，变更档 20261008_模块8_时间线下线与diff认知重造.md）——
 * 「diff 认知重造」（人类反馈 #2「只是把之前和之后的文件摆在面前，没有对比自动跟随，
 * 没有高亮」；受控 Monaco 复现诊断：差异管线正常，根因 = 视口停在首屏 + 无位置轨/
 * 统计/导航，大文件差异在远处时首屏零可见 decoration）：
 * - (a) 打开即自动定位第一处差异（onDidUpdateDiff 就绪 + revealFirstDiff——每内容
 *   身份恰一次）；
 * - (b) 头部统计 `+a −b · k 处差异`（summarizeLineChanges 纯函数）；
 * - (c) 上一处/下一处导航（goToDiff previous/next）+ i/k 位置计数（resolveChangeIndex）；
 * - (d) 差异感知信号：renderOverviewRuler=true（变动位置轨）+ renderIndicators +
 *   diffAlgorithm='advanced'；只读性保持。
 */
import type * as MonacoNS from 'monaco-editor'
import { ChevronDown, ChevronUp } from 'lucide-react'
import { useCallback, useEffect, useRef, useState } from 'react'
import styled from 'styled-components'

import { loadMonaco, getMonacoLoadState, recoverMonacoByReload, subscribeMonacoLoadState, type MonacoLoadState, type MonacoModule } from './monacoLoader'

export interface IdeDiffViewProps {
  path: string
  original: string
  modified: string
  /**
   * F21 R11 G-C2（#8 轮模式跨文件顺序导航）：在场时，文件内差异边界点击（首处 prev /
   * 末处 next）移交父级（轮视图在文件间流转）而非 monaco 文件内 wrap；缺省（单文件
   * 模式）行为与改前逐字节一致（边界点击走 goToDiff——现状保持）。
   */
  onNavOverflow?: (direction: 'previous' | 'next') => void
  /** 轮模式文件指示（如「第 2/3 文件」）——渲染于位置计数前缀；缺省不渲染。 */
  fileIndicator?: string
}

/** Monaco LineChange 结构等价形（纯函数输入——组件与单测同源消费）。 */
export interface DiffLineChange {
  originalStartLineNumber: number
  originalEndLineNumber: number
  modifiedStartLineNumber: number
  modifiedEndLineNumber: number
}

export interface DiffStats {
  insertions: number
  deletions: number
  changes: number
}

export const EMPTY_DIFF_STATS: DiffStats = { insertions: 0, deletions: 0, changes: 0 }

/**
 * 差异汇总（M3-B b）：Monaco getLineChanges 口径——原/改末行 = 0 表示该侧纯插入/纯删除；
 * 其余按行区间计数。changes = hunk 数。
 */
export function summarizeLineChanges(lineChanges: ReadonlyArray<DiffLineChange> | null | undefined): DiffStats {
  if (!lineChanges || lineChanges.length === 0) return { ...EMPTY_DIFF_STATS }
  let insertions = 0
  let deletions = 0
  for (const change of lineChanges) {
    if (change.originalEndLineNumber > 0 && change.originalEndLineNumber >= change.originalStartLineNumber) {
      deletions += change.originalEndLineNumber - change.originalStartLineNumber + 1
    }
    if (change.modifiedEndLineNumber > 0 && change.modifiedEndLineNumber >= change.modifiedStartLineNumber) {
      insertions += change.modifiedEndLineNumber - change.modifiedStartLineNumber + 1
    }
  }
  return { insertions, deletions, changes: lineChanges.length }
}

/**
 * 位置行 → 差异序号反解（M3-B c）：返回 0-based hunk 序号（最后一个 modified 起始行
 * ≤ 位置行者）；位置在首处差异之前（含导航前初始位）→ 0；无差异 → -1。
 */
export function resolveChangeIndex(lineChanges: ReadonlyArray<DiffLineChange> | null | undefined, modifiedLine: number | null): number {
  if (!lineChanges || lineChanges.length === 0 || modifiedLine === null || modifiedLine === undefined) return -1
  let index = -1
  for (let i = 0; i < lineChanges.length; i += 1) {
    if (lineChanges[i].modifiedStartLineNumber <= modifiedLine) index = i
  }
  if (index === -1) return 0
  return index
}

export function IdeDiffView({ path, original, modified, onNavOverflow, fileIndicator }: IdeDiffViewProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const editorRef = useRef<MonacoNS.editor.IDiffEditor | null>(null)
  const modelsRef = useRef<{ original: MonacoNS.editor.ITextModel; modified: MonacoNS.editor.ITextModel } | null>(null)
  // M3-B：差异就绪与导航状态（lineChanges 为导航计数唯一来源）
  const lineChangesRef = useRef<DiffLineChange[] | null>(null)
  const pendingRevealRef = useRef(false)
  const prevContentRef = useRef<{ path: string; original: string; modified: string } | null>(null)
  const [stats, setStats] = useState<DiffStats>(EMPTY_DIFF_STATS)
  const [currentIndex, setCurrentIndex] = useState(-1)
  // C3 错误面（f13 T9-A.3）：monaco 加载失败渲染错误面（含重试入口），不再静默空白
  const [monacoLoad, setMonacoLoad] = useState<MonacoLoadState>(getMonacoLoadState)
  useEffect(() => subscribeMonacoLoadState(setMonacoLoad), [])
  // T9-A.8：手工重试升级为 reload 级（同 IdeEditorPane——梯度自愈由 loader 自动承担）
  const handleMonacoRetry = () => recoverMonacoByReload()

  /** 内容身份变化才换 model + 置「待定位首处差异」（同内容重渲染不重复定位）。 */
  const applyContent = useCallback(
    (monaco: MonacoModule) => {
      if (!editorRef.current) return
      const prev = prevContentRef.current
      const changed = !prev || prev.path !== path || prev.original !== original || prev.modified !== modified
      if (!changed) return
      prevContentRef.current = { path, original, modified }
      pendingRevealRef.current = true
      applyModels(monaco, original, modified, editorRef, modelsRef)
    },
    [path, original, modified]
  )

  useEffect(() => {
    let disposed = false
    void loadMonaco().then((monaco) => {
      if (disposed || !containerRef.current) return
      const editor = monaco.editor.createDiffEditor(containerRef.current, {
        readOnly: true,
        renderSideBySide: true,
        automaticLayout: true,
        ignoreTrimWhitespace: false,
        // M3-B (d)：变动位置轨 + 指示标记 + advanced 差分（感知差异的空间线索）
        renderOverviewRuler: true,
        renderIndicators: true,
        diffAlgorithm: 'advanced',
        scrollBeyondLastLine: false,
        fontSize: 12,
        minimap: { enabled: false }
      })
      editorRef.current = editor
      // M3-B：差异就绪 → 统计/位置刷新 + 首次自动定位（每内容身份一次）
      editor.onDidUpdateDiff(() => {
        const changes = editor.getLineChanges() as DiffLineChange[] | null
        lineChangesRef.current = changes
        setStats(summarizeLineChanges(changes))
        if (pendingRevealRef.current) {
          pendingRevealRef.current = false
          if (changes && changes.length > 0) {
            try {
              editor.revealFirstDiff()
            } catch {
              // dispose 竞态（编辑器已销毁）——定位为增强面，不炸渲染
            }
          }
        }
        const line = editor.getModifiedEditor().getPosition()?.lineNumber ?? null
        setCurrentIndex(resolveChangeIndex(changes, line))
      })
      applyContent(monaco)
    }).catch(() => {
      // C3：失败已由 loader 状态机发布并渲染错误面（含重试入口），此处不再静默吞错
    })
    return () => {
      disposed = true
      editorRef.current?.dispose()
      editorRef.current = null
      const models = modelsRef.current
      models?.original.dispose()
      models?.modified.dispose()
      modelsRef.current = null
      lineChangesRef.current = null
    }
    // 编辑器实例只在挂载时创建一次（路径/内容变化经第二个 effect 换 model；
    // T9-A.8：重试已升级为整页刷新，无需 retryNonce 重跑创建）
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  useEffect(() => {
    let cancelled = false
    void loadMonaco().then((monaco) => {
      if (cancelled || !editorRef.current) return
      applyContent(monaco)
    }).catch(() => {
      // C3：加载失败由 loader 状态机统一发布错误面；本 effect 无编辑器可操作，直接返回
    })
    return () => {
      cancelled = true
    }
  }, [applyContent])

  /**
   * M3-B (c)：差异导航（goToDiff 驱动滚动/光标；位置行反解序号刷新计数）。
   * F21 R11 G-C2（#8）：onNavOverflow 在场（轮模式）时，文件内边界（首处/末处）点击
   * 移交父级文件流转，不调 monaco goToDiff（防文件内 wrap 吞掉跨文件意图）；缺省
   * （单文件模式）行为与改前逐字节一致。
   */
  const goToDiff = useCallback(
    (direction: 'previous' | 'next') => {
      const editor = editorRef.current
      if (!editor) return
      if (onNavOverflow) {
        const changes = lineChangesRef.current
        const line = editor.getModifiedEditor().getPosition()?.lineNumber ?? null
        const idx = resolveChangeIndex(changes, line)
        if (changes && changes.length > 0) {
          if (direction === 'next' && idx >= changes.length - 1) {
            onNavOverflow('next')
            return
          }
          if (direction === 'previous' && idx <= 0) {
            onNavOverflow('previous')
            return
          }
        }
      }
      editor.goToDiff(direction)
      const line = editor.getModifiedEditor().getPosition()?.lineNumber ?? null
      setCurrentIndex(resolveChangeIndex(lineChangesRef.current, line))
    },
    [onNavOverflow]
  )

  // 字面中文文案——cherry 侧 i18n 资源文件不在本模块可写范围内（同 IdeEditorPane 注释）
  if (monacoLoad.status === 'error') {
    return (
      <DiffContainer data-testid="ide-panel-diff-load-error" data-path={path}>
        <DiffErrorBox>
          <span>Monaco 加载失败，无法渲染对比</span>
          <DiffErrorDetail>{monacoLoad.error}</DiffErrorDetail>
          <DiffRetryButton data-testid="ide-panel-diff-load-retry" onClick={handleMonacoRetry}>
            重试（整页刷新）
          </DiffRetryButton>
        </DiffErrorBox>
      </DiffContainer>
    )
  }

  const displayIndex = stats.changes === 0 ? 0 : Math.max(currentIndex, 0) + 1

  return (
    <DiffViewOuter data-testid="ide-panel-diff-view">
      {/* M3-B (b)(c)：统计 + 导航（打开即见「有多少处、在第几处」，一键跳差异） */}
      <DiffToolbar data-testid="ide-panel-diff-toolbar">
        <DiffStatsText
          data-testid="ide-panel-diff-stats"
          data-insertions={stats.insertions}
          data-deletions={stats.deletions}
          data-changes={stats.changes}>
          <span className="plus">+{stats.insertions}</span>
          <span className="minus">−{stats.deletions}</span>
          <span className="sep">·</span>
          <span className="count">{stats.changes} 处差异</span>
        </DiffStatsText>
        <DiffNavGroup>
          <DiffNavButton
            type="button"
            data-testid="ide-panel-diff-prev"
            disabled={stats.changes === 0}
            title="上一处差异"
            aria-label="上一处差异"
            onClick={() => goToDiff('previous')}>
            <ChevronUp size={12} />
          </DiffNavButton>
          <DiffPositionText data-testid="ide-panel-diff-position" data-file-indicator={fileIndicator ?? ''}>
            {fileIndicator ? `${fileIndicator} · ` : ''}
            {displayIndex}/{stats.changes}
          </DiffPositionText>
          <DiffNavButton
            type="button"
            data-testid="ide-panel-diff-next"
            disabled={stats.changes === 0}
            title="下一处差异"
            aria-label="下一处差异"
            onClick={() => goToDiff('next')}>
            <ChevronDown size={12} />
          </DiffNavButton>
        </DiffNavGroup>
      </DiffToolbar>
      <DiffContainer ref={containerRef} data-testid="ide-panel-diff-editor" data-path={path} />
    </DiffViewOuter>
  )
}

function applyModels(
  monaco: MonacoModule,
  original: string,
  modified: string,
  editorRef: React.MutableRefObject<MonacoNS.editor.IDiffEditor | null>,
  modelsRef: React.MutableRefObject<{ original: MonacoNS.editor.ITextModel; modified: MonacoNS.editor.ITextModel } | null>
): void {
  const editor = editorRef.current
  if (!editor) return
  const nextOriginal = monaco.editor.createModel(original)
  const nextModified = monaco.editor.createModel(modified)
  editor.setModel({ original: nextOriginal, modified: nextModified })
  const prev = modelsRef.current
  prev?.original.dispose()
  prev?.modified.dispose()
  modelsRef.current = { original: nextOriginal, modified: nextModified }
}

/** M3-B：外层（工具栏 + 编辑器容器纵排）。 */
const DiffViewOuter = styled.div`
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;
  width: 100%;
`

/** M3-B：diff 工具栏（统计 + 导航——紧凑小字，与面板工具条视觉同族）。 */
const DiffToolbar = styled.div`
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 2px 8px;
  font-size: 11px;
  color: var(--color-text-3, var(--color-text-2));
  border-bottom: 0.5px solid var(--color-border);
  flex-shrink: 0;
`

const DiffStatsText = styled.span`
  display: inline-flex;
  align-items: center;
  gap: 5px;
  min-width: 0;
  white-space: nowrap;

  .plus {
    color: #52c41a;
    font-weight: 500;
  }
  .minus {
    color: #ff4d4f;
    font-weight: 500;
  }
`

const DiffNavGroup = styled.span`
  display: inline-flex;
  align-items: center;
  gap: 4px;
  flex-shrink: 0;
`

const DiffNavButton = styled.button`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 20px;
  height: 20px;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  background: transparent;
  color: var(--color-text-1);
  cursor: pointer;
  padding: 0;

  &:hover:not(:disabled) {
    color: var(--color-primary);
    border-color: var(--color-primary);
  }

  &:disabled {
    opacity: 0.4;
    cursor: default;
  }
`

const DiffPositionText = styled.span`
  min-width: 32px;
  text-align: center;
  font-variant-numeric: tabular-nums;
`

const DiffContainer = styled.div`
  flex: 1;
  min-height: 0;
  width: 100%;
`

const DiffErrorBox = styled.div`
  height: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 6px;
  color: var(--color-text-3, var(--color-text-2));
  font-size: 12px;
`

const DiffErrorDetail = styled.span`
  font-size: 10px;
  max-width: 360px;
  word-break: break-all;
`

const DiffRetryButton = styled.button`
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--color-primary);
  border-radius: 4px;
  background: transparent;
  color: var(--color-primary);
  font-size: 11px;
  padding: 2px 12px;
  cursor: pointer;
`

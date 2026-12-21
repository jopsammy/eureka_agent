/**
 * IDE 面板搜索面（S4.5 T14 Batch 3 · E19 工作区内全局搜索——阅读器完整性 R5 裁决）。
 *
 * 设计书出处：E19「结果列面前板（文件分组 + 行级命中 + 点击跳转 E5 同链路）；
 * 防抖 300ms；maxHits 默认 1000 截断标注」；翻车点「rg 缺失环境 → 降级 Node
 * 遍历 + 性能警示横幅（不静默慢）」——降级引擎不在契约响应（hits/truncated）内，
 * 渲染层以耗时阈值提示（响应 >2s 显示警示，不静默慢）。
 *
 * F21 R10-W5（2026-10-08，多 root 联合搜索）：人类活测缺陷——多 root 会话
 * （[工作目录, sandbox]）中文件（sandbox/eureka_probe_note.md）位于非 active root 时
 * 搜 probe_note 永远未命中（旧实现只搜 activeRoot ?? roots[0] 单 root）。修复 =
 * props 升级为 roots: string[]，全量 fan-out + 合并（跨 root 文件名命中置首 =
 * R6 语义在合并面的推广；truncated 任一聚合；单 root 失败不拖垮全量）。
 *
 * F21 R11 G-C1（2026-10-10，变更档 .trae/documents/20261010_模块8_R11搜索限线程与防抖加固.md，
 * 调研依据 test_reports/f21/r11/r11_perf_report.md 案1 M2/M3 + P2/P3 设计）：
 * 「一输入整个 IDE 卡」渲染层放大面修复——① P2 防抖自适应：上一笔结果 truncated/
 * slow（重负载信号）后防抖 300ms→800ms（打字中途半词少触发全树扫描；干净结果自动
 * 回落）；② P3 memo：组件 memo 化（对齐 IdePanel.tsx:67-73 重子树先例）+ 结果项抽
 * memo 组件（props 全值稳定：hit 引用 / matcher 缓存引用 / rootsKey 值键 / 稳定
 * onJump 转发）+ pattern→RegExp 缓存（改前每项每次渲染 new RegExp，200 项 × 每键）
 * + fileCount useMemo（改前每次渲染全量 Set 重算）。主进程侧限线程/门槛见
 * ripgrepSearch.ts 同批。
 */
import { Search } from 'lucide-react'
import { memo, useCallback, useEffect, useMemo, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'
import styled from 'styled-components'

import type { IdePanelSearchHit } from './types'

import type { ChatRefJump } from './idePanelStore'

/** 基础防抖（E19 产品常量）。 */
export const SEARCH_DEBOUNCE_BASE_MS = 300
/** F21 R11 G-C1 P2：重载档防抖——上一笔 truncated/slow 后升档（报告 P2 建议 600-800ms，
 * 取上界 800ms：318K 文件树稀疏 pattern 单笔全扫 76.7s~120s+，半词连发的间隔代价
 * 应显著高于基础档；干净结果自动回落基础档）。 */
export const SEARCH_DEBOUNCE_HEAVY_MS = 800

export interface IdeSearchBarProps {
  /** 搜索 roots（面板全部工作区 root——多 root 联合搜索；空数组 = 无工作区禁用）。 */
  roots: string[]
  /** 搜索执行（window.api.idePanel.search——单 root 契约，组件内 fan-out）。 */
  onSearch: (root: string, pattern: string) => Promise<{ hits: IdePanelSearchHit[]; truncated: boolean }>
  /** 点击命中跳转（E5 同链路）。 */
  onJump: (ref: ChatRefJump) => void
}

interface SearchState {
  hits: IdePanelSearchHit[]
  truncated: boolean
  slow: boolean
  searching: boolean
  /** 搜索已执行完成（区分「未搜索」与「0 命中」——F21 R6：0 命中须显式反馈不静默）。 */
  searched: boolean
}

/** root 相对路径（目录上下文——F21 R6：裸 basename 同名命中不可辨认；多 root 取首个包含者）。 */
function toRelativePath(path: string, roots: string[]): string {
  const norm = path.replaceAll('\\', '/')
  for (const root of roots) {
    const rn = (root ?? '').replaceAll('\\', '/').replace(/\/+$/, '')
    if (rn && norm.toLowerCase().startsWith(`${rn.toLowerCase()}/`)) {
      return norm.slice(rn.length + 1)
    }
  }
  return norm
}

/**
 * F21 R11 G-C1 P3：pattern → 高亮 matcher 缓存。改前 splitHighlight 每次调用
 * `new RegExp(pattern, 'i')`（200 项 × 每次渲染/每键一次构造）；缓存后每 pattern
 * 至多构造一次（同一 pattern 跨项复用同引用——SearchResultItem memo 判据）。
 * JS RegExp 不支持的 rg 语法 → null（不高亮，内容命中仍显示——既有降级语义）。
 * 粗容量上限 64（超限整体清空）：防逐键演化 pattern 无界累积。
 */
const matcherCache = new Map<string, RegExp | null>()
function matcherFor(pattern: string): RegExp | null {
  if (!matcherCache.has(pattern)) {
    if (matcherCache.size >= 64) matcherCache.clear()
    try {
      matcherCache.set(pattern, new RegExp(pattern, 'i'))
    } catch {
      matcherCache.set(pattern, null)
    }
  }
  return matcherCache.get(pattern) ?? null
}

/** 命中行文本的关键词高亮段（matcher 经 matcherFor 缓存构造；构造失败/无匹配优雅降级）。 */
function splitHighlight(text: string, matcher: RegExp | null): { before: string; match: string | null; after: string } {
  const m = matcher?.exec(text) ?? null
  if (m && m.index >= 0 && m[0].length > 0) {
    return { before: text.slice(0, m.index), match: m[0], after: text.slice(m.index + m[0].length) }
  }
  return { before: text, match: null, after: '' }
}

/** F21 R11 G-C1 P3：结果项 memo 组件——props 全值稳定（hit 引用来自 state.hits、
 * matcher 引用来自缓存、rootsKey/文件名文案为字符串、onJump 为稳定转发），背景
 * 重渲（store 风暴/父行内箭头）下 200 项零重渲；pattern 变化时 matcher 引用同变、
 * 项随新 pattern 重渲（高亮语义正确性）。零 hook——useTranslation 不进项内
 * （文件名 chip 文案经 props，t() 在 bar 层解析）。 */
interface SearchResultItemProps {
  hit: IdePanelSearchHit
  matcher: RegExp | null
  /** roots 值键（'|" join——数组引用不进 props 保 memo 命中）。 */
  rootsKey: string
  /** 文件名命中 chip 文案（bar 层 t() 解析）。 */
  filenameLabel: string
  /** 稳定跳转回调（onJumpRef 转发——bar 每次渲染同身份）。 */
  onJump: (ref: ChatRefJump) => void
}

const SearchResultItem = memo(function SearchResultItem({ hit, matcher, rootsKey, filenameLabel, onJump }: SearchResultItemProps) {
  const rel = toRelativePath(hit.path, rootsKey ? rootsKey.split('|') : [])
  const isFilenameHit = hit.text === ''
  const hl = splitHighlight(hit.text.trim().slice(0, 120), matcher)
  return (
    <ResultItem
      data-testid="ide-panel-search-hit"
      data-filename-hit={String(isFilenameHit)}
      onClick={() => onJump({ path: hit.path, line: hit.line, source: 'chat_ref' })}>
      <HitPath title={rel}>{rel}</HitPath>
      {!isFilenameHit && <HitLine>{hit.line}</HitLine>}
      {isFilenameHit ? (
        <FilenameChip data-testid="ide-panel-search-hit-filename">{filenameLabel}</FilenameChip>
      ) : (
        <HitText>
          {hl.before}
          {hl.match !== null && <HitHighlight data-testid="ide-panel-search-highlight">{hl.match}</HitHighlight>}
          {hl.after}
        </HitText>
      )}
    </ResultItem>
  )
})

function IdeSearchBarImpl({ roots, onSearch, onJump }: IdeSearchBarProps) {
  const { t } = useTranslation()
  const [pattern, setPattern] = useState('')
  const [state, setState] = useState<SearchState>({ hits: [], truncated: false, slow: false, searching: false, searched: false })
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null)
  const seqRef = useRef(0)
  // F21 M3-A：onSearch 经 ref 收口——父组件 IdePanel.tsx:563 以行内箭头传入（每次渲染
  // 新身份），不得作 effect deps（否则父重渲染会重置 300ms 防抖并重复触发搜索）。
  const onSearchRef = useRef(onSearch)
  useEffect(() => {
    onSearchRef.current = onSearch
  }, [onSearch])
  // F21 R11 G-C1 P3：onJump 同法 ref 收口——handleJump 恒定身份经 useMemo 语义
  // （useCallback 空依赖）转发给 SearchResultItem（项 memo 判据；父行内箭头不传导）。
  const onJumpRef = useRef(onJump)
  useEffect(() => {
    onJumpRef.current = onJump
  }, [onJump])
  const handleJump = useCallback((ref: ChatRefJump) => onJumpRef.current(ref), [])
  // F21 R11 G-C1 P2：自适应防抖档位（ref 承载——不入 effect deps，结果返回不重置
  // 防抖定时器）：上一笔 truncated/slow（重负载信号）→ 下一笔 800ms；干净 → 300ms。
  const heavyRef = useRef(false)

  // roots 值键：deps 稳定锚（数组引用随渲染变化，join 后按值比较）
  const rootsKey = roots.join('|')

  // 防抖（E19 基础 300ms；F21 R11 G-C1 截断/慢后升 800ms）；
  // F21 R10-W5：全部 roots fan-out（多 root 联合）
  useEffect(() => {
    if (timerRef.current) clearTimeout(timerRef.current)
    const trimmed = pattern.trim()
    const rootsList = rootsKey ? rootsKey.split('|') : []
    if (!trimmed || rootsList.length === 0) {
      // F21 M3-A：清空/禁用态递进 seq——在飞旧搜索的结果不得回填（searching 不悬挂）
      seqRef.current += 1
      setState({ hits: [], truncated: false, slow: false, searching: false, searched: false })
      return
    }
    timerRef.current = setTimeout(async () => {
      const seq = ++seqRef.current
      const startedAt = Date.now()
      setState((prev) => ({ ...prev, searching: true }))
      try {
        // F21 R10-W5：单 root 失败不拖垮全量（allSettled）；全失败 = 既有失败态
        const results = await Promise.allSettled(rootsList.map((root) => onSearchRef.current(root, trimmed)))
        if (seq !== seqRef.current) return
        const fulfilled = results
          .filter((r): r is PromiseFulfilledResult<{ hits: IdePanelSearchHit[]; truncated: boolean }> => r.status === 'fulfilled')
          .map((r) => r.value)
        if (fulfilled.length === 0) throw new Error('所有 root 搜索均失败')
        const merged = fulfilled.flatMap((r) => r.hits)
        // 跨 root 文件名命中置首（R6 语义推广；stable 过滤保持 root 内既有顺序）
        const hits = [...merged.filter((h) => h.text === ''), ...merged.filter((h) => h.text !== '')]
        const truncated = fulfilled.some((r) => r.truncated)
        const elapsed = Date.now() - startedAt
        // F21 R11 G-C1 P2：档位更新（截断或慢 = 重负载信号 → 下一笔升档）
        heavyRef.current = truncated || elapsed > 2000
        setState({ hits, truncated, slow: elapsed > 2000, searching: false, searched: true })
      } catch {
        if (seq !== seqRef.current) return
        setState({ hits: [], truncated: false, slow: false, searching: false, searched: true })
      }
    }, heavyRef.current ? SEARCH_DEBOUNCE_HEAVY_MS : SEARCH_DEBOUNCE_BASE_MS)
    return () => {
      if (timerRef.current) clearTimeout(timerRef.current)
    }
  }, [pattern, rootsKey])

  // F21 R11 G-C1 P3：派生值 memo 化（改前 fileCount 每次渲染全量 Set 重算）
  const fileCount = useMemo(() => new Set(state.hits.map((h) => h.path)).size, [state.hits])
  const matcher = useMemo(() => matcherFor(pattern.trim()), [pattern])
  const filenameLabel = t('agent.idePanel.searchFilenameHit')

  return (
    <SearchContainer data-testid="ide-panel-search">
      <SearchInputRow>
        <Search size={12} />
        <SearchInput
          data-testid="ide-panel-search-input"
          value={pattern}
          placeholder={roots.length > 0 ? t('agent.idePanel.searchPlaceholder') : t('agent.idePanel.searchNoRoot')}
          disabled={roots.length === 0}
          onChange={(e) => setPattern(e.target.value)}
        />
        {state.searching && <SearchingTag>{t('agent.idePanel.searching')}</SearchingTag>}
      </SearchInputRow>
      {state.searched && state.hits.length > 0 && (
        <>
          {state.truncated && <TruncatedTag data-testid="ide-panel-search-truncated">{t('agent.idePanel.searchTruncated')}</TruncatedTag>}
          {state.slow && <SlowTag data-testid="ide-panel-search-slow">{t('agent.idePanel.searchSlow')}</SlowTag>}
          <CountHeader
            data-testid="ide-panel-search-count"
            data-files={fileCount}
            data-count={state.hits.length}
            data-truncated={String(state.truncated)}>
            {fileCount}
            {t('agent.idePanel.searchCountFiles')} · {state.hits.length}
            {t('agent.idePanel.searchCountHits')}
          </CountHeader>
          <ResultList data-testid="ide-panel-search-results" data-count={state.hits.length}>
            {state.hits.slice(0, 200).map((hit, index) => (
              <SearchResultItem
                key={`${hit.path}:${hit.line}:${index}`}
                hit={hit}
                matcher={matcher}
                rootsKey={rootsKey}
                filenameLabel={filenameLabel}
                onJump={handleJump}
              />
            ))}
          </ResultList>
        </>
      )}
      {state.searched && !state.searching && state.hits.length === 0 && (
        <EmptyTag data-testid="ide-panel-search-empty">{t('agent.idePanel.searchNoResult')}</EmptyTag>
      )}
    </SearchContainer>
  )
}

/**
 * F21 R11 G-C1 P3：组件 memo 化（对齐 IdePanel.tsx:67-73 重子树 memo 先例）。
 * 缺省浅比较——安全边界：父行内箭头（IdePanel.tsx:716-717）身份每渲染必变时
 * memo 不命中、组件照常重渲（onSearchRef/onJumpRef 同步刷新，无陈旧闭包风险），
 * 项级 memo（SearchResultItem）独立兜住 200 项重渲成本；父回调 useCallback 化
 * （G-C2 组文件面）后本层 memo 自动生效。
 */
export const IdeSearchBar = memo(IdeSearchBarImpl)

const SearchContainer = styled.div`
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  border-bottom: 0.5px solid var(--color-border);
`

const SearchInputRow = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  color: var(--color-text-3, var(--color-text-2));
`

const SearchInput = styled.input`
  flex: 1;
  min-width: 0;
  border: none;
  background: transparent;
  color: var(--color-text-1);
  font-size: 12px;
  outline: none;

  &::placeholder {
    color: var(--color-text-3, var(--color-text-2));
  }
`

const SearchingTag = styled.span`
  font-size: 10px;
  color: var(--color-primary);
  flex-shrink: 0;
`

const TruncatedTag = styled.div`
  padding: 0 10px 2px;
  font-size: 10px;
  color: #d97706;
`

const SlowTag = styled.div`
  padding: 0 10px 2px;
  font-size: 10px;
  color: #d97706;
`

const ResultList = styled.div`
  max-height: 200px;
  overflow-y: auto;
  border-top: 0.5px solid var(--color-border);
`

const CountHeader = styled.div`
  padding: 2px 10px;
  font-size: 10px;
  color: var(--color-text-3, var(--color-text-2));
  border-top: 0.5px solid var(--color-border);
`

const ResultItem = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 2px 10px;
  font-size: 11px;
  cursor: pointer;

  &:hover {
    background: var(--color-list-item-hover, rgba(0, 0, 0, 0.04));
  }
`

const HitPath = styled.span`
  flex-shrink: 0;
  max-width: 160px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--color-text-1);
`

const HitLine = styled.span`
  flex-shrink: 0;
  font-size: 10px;
  color: var(--color-primary);
`

const FilenameChip = styled.span`
  flex-shrink: 0;
  font-size: 10px;
  padding: 0 4px;
  border-radius: 3px;
  background: var(--color-primary-background, rgba(22, 119, 255, 0.1));
  color: var(--color-primary);
`

const HitHighlight = styled.span`
  background: rgba(245, 158, 11, 0.35);
  border-radius: 2px;
`

const EmptyTag = styled.div`
  padding: 4px 10px 6px;
  font-size: 10px;
  color: var(--color-text-3, var(--color-text-2));
`

const HitText = styled.span`
  flex: 1;
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  color: var(--color-text-3, var(--color-text-2));
  font-family: 'Menlo', 'Monaco', 'Courier New', monospace;
`

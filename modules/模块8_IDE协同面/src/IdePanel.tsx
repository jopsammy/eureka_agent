/**
 * IDE 面板容器（S4.5 T14 Batch 3 · C1→C2 升级——Monaco 编辑面 / E3 chip /
 * E5 跳转降级 / E6 follow+流式+xterm / E8-E9 锁态 / E14 多 root / E19 搜索）。
 *
 * 变更文档：.trae/documents/20260903_模块0_T14Batch3渲染层落地.md +
 * .trae/documents/20261008_模块8_时间线下线与diff认知重造.md（M3-B：时间线下线 +
 * diff 认知增强——人类 dev-300 实机反馈「时间线阉掉 / diff 无高亮没法用」）。
 *
 * 四要素同屏纪律保持（T13 13.5，M3-B 调整）：状态条 + 文件树 + diff + 终端同屏可见；
 * 时间线区整体下线（数据面 traces/watcherHealth 保留于 store；F7 §七 降级可见性
 * 改由 IdeStatusBar 治理信号条承接）。
 *
 * IPC 订阅（面板展开时挂载一次）：
 * - fs-event（E2 电平帧；activeFile 且带 content → 实时刷写——E6 流式档）；
 * - gate-change（E17 电平推送 → store per-root 锁态）；
 * - trace-event（E6 聚合器 trace 源 → store 数据面保留，无 UI 消费者）；
 * - watcher-health（F7 §七 → store；IdeStatusBar 消费）；
 * - terminal-event（E6 聚合器 terminal 源 → xterm）。
 */
import { Expand, FileDiff as FileDiffIcon, FileEdit, FilePlus, FileX, Maximize2, Minimize2, Shrink } from 'lucide-react'
import { Button } from 'antd'
import type { TFunction } from 'i18next'
import { useCallback, useEffect, useMemo, useRef, useState, memo } from 'react'
import { createGlobalStyle } from 'styled-components'
import { useTranslation } from 'react-i18next'
import { message } from 'antd'
import styled from 'styled-components'

import { getIdePanelHostDeps, emptyUseChildSessions } from './deps'
import { idePanelApi } from './hostApi'
import type { IdePanelSessionDiffEntry, IdePanelSessionDiffResult, IdePanelTerminalStreamEvent } from './types'

import { IDE_REVEAL_LINE_CLASS, IdeEditorPane } from './IdeEditorPane'
import { IdeDiffPanel } from './IdeDiffPanel'
import { IdeDiffRoundView, type IdeDiffRoundFile } from './IdeDiffRoundView'
import { IdeFileTree, setTreeAffectedPaths } from './IdeFileTree'
import { IdeGateBadge } from './IdeGateBadge'
import { IdeHumanTerminal } from './IdeHumanTerminal'
import { IdeSearchBar } from './IdeSearchBar'
import { IdeStatusBar } from './IdeStatusBar'
import { IdeTerminal } from './IdeTerminal'
import { IdeTerminalTabs } from './IdeTerminalTabs'
import { idePanelContextBus, type Ec7AffectedFile, type Ec7PanelContext } from './idePanelContext'
import {
  buildTerminalScope,
  findIdeFileKey,
  HUMAN_TERMINAL_LIMIT,
  idePanelStore,
  isFileDirty,
  isTerminalFolded,
  normalizeIdeRootPath,
  resolveActiveTerminalKey,
  useIdePanelStore,
  type ChatRefJump
} from './idePanelStore'
import { loadMonaco } from './monacoLoader'
import { formatRefChipLabel, validateDirectoryRef, validateFileRef, type DroppedRef, validateRefBatch } from './refChip'
import { clusterDiffRounds, formatRoundClock, type DiffRoundGroup } from './diffRounds'
import { isPdfFilePath } from './pdfViewMath'

export interface IdePanelProps {
  agentId: string
  sessionId: string
  onClose?: () => void
}

/**
 * C 项（2026-09-14 renderer OOM 收口，见变更文档 20260914_模块0_OOM消融测量方法修复.md §6.4）：
 * 面板任一 store 变化都会让 IdePanel 整体重渲染；此前每次重渲染都会重建内联回调与
 * `dataNodes`，使整棵 antd Tree 被判「props 变化」而全量重渲染（实测展开期约 345 次
 * 组件渲染/秒的埋点条目主要来自这里）。此处把重子树 memo 化 + 回调稳定化，切断放大链。
 */
const MemoFileTree = memo(IdeFileTree)
const MemoEditorPane = memo(IdeEditorPane)
const MemoDiffPanel = memo(IdeDiffPanel)
const MemoTerminal = memo(IdeTerminal)
const MemoTerminalTabs = memo(IdeTerminalTabs)
// F21 M4-B2：人类终端体（xterm 交互模式——与 agent 只读 MemoTerminal 并列）
const MemoHumanTerminal = memo(IdeHumanTerminal)

/** 稳定空数组（`?? []` 字面量每次新建引用，会永久破坏下游 memo 化）。 */
const EMPTY_AFFECTED_FILES: Ec7AffectedFile[] = []
const EMPTY_TERMINAL_FRAMES: IdePanelTerminalStreamEvent[] = []

const IDE_PANEL_ERRORS_PREFIX = '[IDE_PANEL_'

function errorCodeOf(error: unknown): string {
  const text = error instanceof Error ? error.message : String(error)
  const match = text.match(/\[IDE_PANEL_[A-Z_]+\]/)
  return match ? match[0] : ''
}

/**
 * R8-4（2026-10-07）：添加 root 失败分类文案——路径问题与宿主问题可辨。
 * 改前一律吞成通用文案（「root 不可用（路径不存在或不可枚举）」），watcher 故障场景下
 * 主动误导（路径明明有效——人类 dev-100 实测：watch-roots handler 三连败 + 该文案）。
 */
function addRootFailureText(error: unknown, t: TFunction): string {
  const code = errorCodeOf(error)
  if (code === `${IDE_PANEL_ERRORS_PREFIX}NOT_FOUND]`) {
    return t('agent.idePanel.addRootFailedNotFound', '路径不存在或不是文件夹')
  }
  if (code === `${IDE_PANEL_ERRORS_PREFIX}IO_ERROR]`) {
    return t('agent.idePanel.addRootFailedIo', '无法访问该路径（权限或 IO 错误）')
  }
  return t('agent.idePanel.addRootFailedUnknown', '添加 root 失败（详情见日志）')
}

/**
 * F21 R10 W4：基线快照条目路径（内容级 diff 素材读取入口）。
 * baselineId 新形态 = 快照根绝对路径（sessionBaseline.ts captureBaseline——公式
 * 双侧同构：`toPosix(path).replaceAll(':', '')`，改动须双侧同步）；存量基线
 * baselineId = 会话 id（无分隔符）→ null（无快照，渲染层回退提示）。
 * M4-S：主进程侧 `sessionBaseline.ts` 有同名同义函数（diffable 预判 stat 目标）——
 * 两处公式逐字同构，**改动须双侧同步**（W4 纪律）。
 */
function baselineSnapshotEntryPath(baselineId: string, filePath: string): string | null {
  if (!baselineId) return null
  const isPathRef = baselineId.includes('/') || baselineId.includes('\\')
  if (!isPathRef) return null
  const rel = filePath.replaceAll('\\', '/').replaceAll(':', '')
  return `${baselineId.replaceAll('\\', '/')}/${rel}`
}

/**
 * F21 R14D（2026-10-11，变更档 20261011_模块8_R14D_diff按轮快照.md）：轮快照条目路径
 * （「该轮净变化」前态素材读取入口——零契约：轮根由 `baselineId` 后缀替换推导，
 * 读取复用既有 readFile 通道）。
 * 轮根公式 = 基线快照根同级替换：`…/<sessionId>.snap` → `…/<sessionId>.round.snap`
 * （主进程 `roundSnapshotRoot` 双侧同构——**改动须双侧同步**〔W4 纪律〕）；存量基线
 * （无路径分隔符 / 非 `.snap` 后缀）→ null（无轮快照，走回退链）。
 */
function roundSnapshotEntryPath(baselineId: string, filePath: string): string | null {
  if (!baselineId) return null
  const norm = baselineId.replaceAll('\\', '/')
  if (!norm.includes('/')) return null
  if (!norm.endsWith('.snap')) return null
  const root = `${norm.slice(0, -'.snap'.length)}.round.snap`
  const rel = filePath.replaceAll('\\', '/').replaceAll(':', '')
  return `${root}/${rel}`
}

/**
 * M4-S（2026-10-09，变更档 20261009_模块8_缺快照预判与清单降噪.md）：会话改动清单
 * 降噪排序的**保守噪声扩展名集**——仅排序降权（不隐藏不删除）；`.json`（证据 JSON）
 * 与源码扩展名刻意排除（不得误伤）。
 */
export const DIFF_NOISE_EXTENSIONS: ReadonlySet<string> = new Set([
  '.log',
  '.jsonl',
  '.tmp',
  '.dbg',
  '.cache',
  '.pyc',
  '.pyo',
  '.zip'
])

/** 噪声路径判定（扩展名集 + `__pycache__` 段名；保守——无扩展名/证据 JSON/源码不命中）。 */
export function isDiffNoisePath(path: string): boolean {
  const norm = path.replaceAll('\\', '/')
  if (norm.split('/').includes('__pycache__')) return true
  const base = norm.slice(norm.lastIndexOf('/') + 1)
  const dot = base.lastIndexOf('.')
  if (dot <= 0) return false
  return DIFF_NOISE_EXTENSIONS.has(base.slice(dot).toLowerCase())
}

/** kind 排序权重（M4-S 裁定：modified 双侧素材最完整 < added 构造上必可对比 < deleted 命中率最低）。 */
const DIFF_KIND_ORDER = { modified: 0, added: 1, deleted: 2 } as const

/**
 * M4-S：会话改动清单排序（切片前；纯函数——测试直钉）。
 * 键序：diffable（=== true 优先）→ 噪声降权 → kind → 路径升序；同键保持输入相对序（稳定排序）。
 * 旧响应（diffable 全 undefined）首键退化为恒等——噪声/kind/路径分层仍生效（显示面改进）。
 */
export function orderDiffEntries(entries: IdePanelSessionDiffEntry[]): IdePanelSessionDiffEntry[] {
  return [...entries].sort((a, b) => {
    const ad = a.diffable === true ? 1 : 0
    const bd = b.diffable === true ? 1 : 0
    if (ad !== bd) return bd - ad
    const an = isDiffNoisePath(a.path) ? 1 : 0
    const bn = isDiffNoisePath(b.path) ? 1 : 0
    if (an !== bn) return an - bn
    const ak = DIFF_KIND_ORDER[a.kind]
    const bk = DIFF_KIND_ORDER[b.kind]
    if (ak !== bk) return ak - bk
    return a.path.localeCompare(b.path)
  })
}

/**
 * F21 R11 G-C2（#7-A4）：渲染层缓存重挂 revalidate 门槛（>30s 陈旧 → 后台一笔）。
 * 与主进程缓存 TTL 60s（fs 标脏优先失效）分层——渲染层只管「跨开合存活 + 温和再验证」。
 */
export const SESSION_DIFF_REVALIDATE_MS = 30_000

/**
 * F21 R11 G-C2（#8）：轮分组 mtime 采集批大小（readFile 并发上限——分组探测为后台
 * 增强面，限并发防冲击主进程；≤50 条可见条目 × ≤2MB 有界）。
 */
const ROUND_MTIME_CONCURRENCY = 8

export function IdePanel({ agentId, sessionId, onClose }: IdePanelProps) {
  const { t } = useTranslation()
  // 宿主注入（T14.5 解耦裁决）：主题/会话 hook 由 cherry 挂点提供（上下文单例不可随包）
  const { useTheme, useSession } = getIdePanelHostDeps()
  const { theme } = useTheme()
  const { session } = useSession(agentId, sessionId)
  // F21 R10 W3：子会话链（终端归属分区数据源）——旧宿主未注入时以 stable 空实现降级平铺。
  const useChildSessions = getIdePanelHostDeps().useChildSessions ?? emptyUseChildSessions
  const { childSessions } = useChildSessions(agentId, sessionId)
  const terminalScope = useMemo(() => buildTerminalScope(session, childSessions), [session, childSessions])
  const [ctx, setCtx] = useState<Ec7PanelContext | null>(() => idePanelContextBus.snapshot())
  // F21 R11 G-C2（#7-A2）：diffResult 迁 idePanelStore 会话键控缓存（sessionDiffCache ×
  // sessionDiffOpen）——面板折叠即卸载（IdePanelDock AnimatePresence）不再丢清单，回来
  // 命中即显；本组件只保留视图级派生态（diffPreview/roundPreview）。
  // F21 R10 W4：会话改动条目 → 内容级 diff 预览（纯本地视图态；baseline = 基线快照
  // 内容（经 baselineId 回指 + readFile），current = 当前内容（readFile），喂既有
  // MemoDiffPanel（Monaco DiffEditor）。originalMissing = 存量基线/超预算快照缺失时
  // 不渲染 diff（回退打开当前版本），不伪造。
  const [diffPreview, setDiffPreview] = useState<{
    path: string
    baseline: string
    current: string
  } | null>(null)
  // F21 R11 G-C2（#8）：「整轮合并看」轮模式态（该轮全部文件按序跨文件导航——
  // IdeDiffRoundView；与 diffPreview 互斥，开一方清对方）。
  const [roundPreview, setRoundPreview] = useState<{ files: IdeDiffRoundFile[]; activeIndex: number } | null>(null)
  const [roundLoading, setRoundLoading] = useState(false)
  // E12（f13 T9-F.2）：编辑器最大化态（占满整个 IDE 面板——隐藏树/diff/终端区；
  // 纯本地视图态不入 store，EditorPane 本体始终挂载故 monaco 实例不因切换重建）
  const [editorMaximized, setEditorMaximized] = useState(false)
  // F21 R1-A：终端最大化态（对称 editorMaximized——终端独占面板；纯本地视图态不入
  // store〔E12 先例〕。与 editorMaximized 互斥：任一最大化清对方——UI 可达性上对方
  // 区已隐藏，清零是防御性一致（状态残留兜底）；编辑器区在终端最大化时以 CSS 藏保
  // 挂载（卸载会销毁 monaco 实例 + dirty 缓冲丢失——E12「EditorPane 始终挂载」理由
  // 的反向应用），diff/树为轻组件按 E12 同款条件渲染卸载（M3-B：时间线已下线）。
  const [terminalMaximized, setTerminalMaximized] = useState(false)
  // M4-A：diff 区最大化态（三轴最大化第三轴——对称 editorMaximized/terminalMaximized；
  // 纯本地视图态不入 store〔E12 先例〕。三区互斥：任一最大化清另两者。编辑器区以 CSS
  // 藏保挂载（monaco 实例 + dirty 缓冲——E12 理由原样适用）；终端区隐藏但保挂载
  // （TerminalFoldBody 恒挂载——滚动/buffer 连续性，与 E12 对终端的卸载/重放处置
  // 刻意分叉，见变更档 §1.3 决策 2）；树区按 E12/R1-A 先例卸载。
  // 变更档 = .trae/documents/20261008_模块8_diff区全屏最大化.md）。
  const [diffMaximized, setDiffMaximized] = useState(false)
  // fs1（2026-12-04，变更档 20261204_模块8_编辑器终端全屏按钮.md）：编辑器/终端全屏态。
  // 全屏 = IDE 面板从右侧栏扩展为覆盖整个 Electron 窗口内容区（应用内 overlay，不调 OS
  // 原生全屏 IPC）；纯本地视图态不入 store（E12 先例，remount 复位）。与三轴最大化构成
  // 五轴互斥：进入全屏同时置对应 maximized=true（独占语义复用），退出回普通全布局。
  const [editorFullscreen, setEditorFullscreen] = useState(false)
  const [terminalFullscreen, setTerminalFullscreen] = useState(false)
  const { roots, activeRoot, files, activeFile, gate, terminalFrames, terminalBuckets, activeTerminalKey, terminalGroupCollapsed, reveal, pendingRefs: pendingChips, diffCollapsed, terminalCollapsed, sessionDiffCache, sessionDiffLoading, sessionDiffOpen } = useIdePanelStore()
  const sessionsRef = useRef<string[]>([])
  // 2026-12-05 PDF：fs-event 订阅（deps=[]）需要调用 handleOpenFile 重读二进制——
  // 经 ref 持有最新回调，规避声明顺序 / 依赖风暴（订阅期始终调用当前实现）。
  const handleOpenFileRef = useRef<(path: string) => Promise<void>>(async () => undefined)
  // GN-004 SOFT-1：PDF 后台刷新单独 ref——走「不改 activeFile」的 refreshPdfContent，
  // 不能复用 handleOpenFile（那会激活被外部改动的非活动 PDF）。
  const refreshOpenPdfRef = useRef<(path: string) => Promise<void>>(async () => undefined)

  // F21 R11 G-C2（#7-A2）：清单派生——展示态（sessionDiffOpen）与当前会话一致才显示
  // （顺带修复 sessionId 切换旧清单残留〔调研 §2.2-3〕）；loading 态仅在首开无缓存时呈现。
  const diffResult: IdePanelSessionDiffResult | null =
    sessionDiffOpen === sessionId ? (sessionDiffCache[sessionId]?.result ?? null) : null
  const diffLoadingVisible = sessionDiffOpen === sessionId && sessionDiffLoading === sessionId && !diffResult

  // F21 R11 G-C2（#7-A4）：重挂 revalidate——缓存 >30s 陈旧时后台一笔静默刷新（stale-
  // while-revalidate：清单先显旧值）；新鲜缓存零 IPC；无缓存不冷预热（冷预热 = 全量 BFS
  // 走查的非用户意图负载，不做——登记变更档 §二）。
  useEffect(() => {
    const cached = idePanelStore.getState().sessionDiffCache[sessionId]
    if (!cached || Date.now() - cached.fetchedAt <= SESSION_DIFF_REVALIDATE_MS) return
    let cancelled = false
    void idePanelApi()
      .sessionDiff(sessionId)
      .then((result) => {
        if (!cancelled) idePanelStore.setSessionDiff(sessionId, result)
      })
      .catch(() => undefined)
    return () => {
      cancelled = true
    }
  }, [sessionId])

  useEffect(() => idePanelContextBus.subscribe(setCtx), [])

  // EC-7 上下文终端帧汇入 store（与真 IPC terminal-event 双源合流——event_id
  // 去重天然防重；T13 场③ 回放语义保留，终端区单一数据面）
  useEffect(() => {
    if (!ctx) return
    for (const frame of ctx.terminalFrames) idePanelStore.addTerminalFrame(frame)
  }, [ctx])

  // Monaco 主题跟随宿主（vs / vs-dark——面板跟随 Cherry 明暗）
  useEffect(() => {
    void loadMonaco().then((monaco) => {
      monaco.editor.setTheme(theme === 'dark' ? 'vs-dark' : 'vs')
    }).catch(() => {
      // C3（f13 T9-A.3）：加载失败已由 loader 状态机统一发布，错误面在
      // IdeEditorPane/IdeDiffView 渲染；主题设置为增强面，此处不静默——失败可诊断
    })
  }, [theme])

  // E14 roots 初始化：会话 accessible_paths（登记工作区）+ EC-7 上下文 roots
  useEffect(() => {
    const sessionRoots = (session?.accessible_paths as string[] | undefined) ?? []
    const ec7Roots = idePanelContextBus.snapshot()?.workspaceRoots ?? []
    for (const root of [...sessionRoots, ...ec7Roots]) {
      if (root) idePanelStore.addRoot(root.replaceAll('\\', '/'))
    }
  }, [session?.accessible_paths, ctx?.workspaceRoots])

  // roots 变化：显式 watchRoots（E14 挂载）+ gate 首拉（E17 消费面）
  useEffect(() => {
    if (roots.length === 0) return
    void idePanelApi().watchRoots(roots).catch(() => undefined)
    for (const root of roots) {
      if (sessionsRef.current.includes(root)) continue
      sessionsRef.current.push(root)
      void idePanelApi()
        .getGateState(root)
        .then((state) => idePanelStore.setGate(root, state))
        .catch(() => undefined)
    }
  }, [roots])

  // IPC 推送订阅（E17 电平 / E6 双源 / E2 电平——面板挂载期常驻）
  useEffect(() => {
    const api = idePanelApi()
    const unsubs = [
      api.onFsEvent((frame) => {
        // R13B 案2（2026-10-11）：fs 内容帧刷新**任意已打开文件**——改前仅当
        // frame.path === activeFile 时刷写（E6 流式档），已打开但非 active 的文件被
        // 外部改写时内容帧被丢弃 → 再点开回放「改动前画面」（F21 R13 案2 根因）。
        // E2 闸门已保证帧为磁盘真变化；未打开文件无缓存条目（refreshFileContent
        // no-op——不误建缓存）；oversize 排除在 store 内收口。
        if (typeof frame.content === 'string') {
          idePanelStore.refreshFileContent(frame.path, frame.content, frame.hash)
        }
        // 2026-12-05 PDF：pdf 不走文本刷新（refreshFileContent 内已 no-op）；已打开 pdf
        // 命中即 best-effort 重新 readFileBinary 刷新（无 content 帧也应触发）。
        if (isPdfFilePath(frame.path) && findIdeFileKey(idePanelStore.getState().files, frame.path) !== null) {
          // SOFT-1（GN-004）：后台刷新用 refreshPdfContent 语义（不动 activeFile/fileOrder）。
          void refreshOpenPdfRef.current(frame.path)
        }
      }),
      api.onGateChange((frame) => idePanelStore.onGateChange(frame)),
      api.onTraceEvent((event) => idePanelStore.addTraceEvent(event)),
      api.onTerminalEvent((event) => idePanelStore.addTerminalFrame(event)),
      // F21 M4-B2：人类终端帧订阅（独立通道——agent 帧管线零混流；桶路由在 store 内分道）
      api.onHumanTerminalEvent((event) => idePanelStore.addHumanTerminalEvent(event)),
      // F7 §七 降级可见性：watcher 宿主健康/降级事件 → store（M3-B：IdeStatusBar
      // 治理信号条承接呈现——时间线呈现面已下线）
      api.onWatcherHealth((event) => idePanelStore.addWatcherHealth(event))
    ]
    return () => {
      for (const unsub of unsubs) unsub()
    }
  }, [])

  // E5 reveal 三态（ok/clamped/missing——missing 是响应态不是错误）
  const revealNonce = reveal?.nonce ?? 0
  useEffect(() => {
    if (!reveal) return
    void (async () => {
      const result = await idePanelApi().reveal(reveal.path, reveal.line ?? 1, reveal.lineEnd).catch(() => null)
      if (!result) {
        message.error(t('agent.idePanel.jumpFailed'))
        return
      }
      if (result.status === 'missing') {
        // E5.1 降级：toast + 保留当前视图（不清空不导航）
        message.warning(t('agent.idePanel.jumpMissing'))
        return
      }
      // R13B 案2（2026-10-11）：已打开文件不得只切 active 而回放陈旧缓存——统一走
      // handleOpenFile（磁盘核对：重读真值 + 键收敛；dirty 缓冲守卫在内）。
      // 未打开文件由 handleOpenFile 的 readFile 路径承接（原分支合并单源）。
      await handleOpenFile(reveal.path)
      if (result.status === 'clamped') {
        message.info(t('agent.idePanel.jumpClamped'))
      }
    })()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [revealNonce])

  // 文件树点击 → 编辑器打开
  // R13B 案2（2026-10-11）：打开路径**磁盘核对**——改前缓存命中即 setActiveFile 返回
  // （不重读磁盘），曾打开后被外部改写（子代理覆盖 / 他工具编辑）再点开 → 编辑器
  // 回放「改动前画面」（F21 R13 案2 根因之一，live 实锤）。修复：命中缓存仍以
  // readFile 核对当下磁盘真值（键收敛见 store.openFile）；读失败降级保缓存展示
  // （最小侵入——NOT_FOUND/IO 不新增失败面）；dirty 缓冲守卫（未保存编辑不冲击）。
  // 2026-12-05 PDF：二进制读入（readFileBinary）——pdf 不走 readFile 文本通路。
  // 成功 → openFile 带 pdfBase64；FILE_TOO_LARGE → 复用 oversize 视图；其它 → 报错。
  // cached=true 时其它错误保缓存展示（保持既有「已打开不因一次失败清空」语义）。
  const openPdfFile = useCallback(async (path: string, cached: boolean) => {
    try {
      const resp = await idePanelApi().readFileBinary(path)
      idePanelStore.openFile({
        path,
        content: '',
        hash: resp.hash,
        mtimeMs: resp.stat.mtimeMs,
        size: resp.stat.size,
        pdfBase64: resp.dataBase64
      })
    } catch (error) {
      if (errorCodeOf(error) === `${IDE_PANEL_ERRORS_PREFIX}FILE_TOO_LARGE]`) {
        idePanelStore.openFile({ path, content: '', hash: '', mtimeMs: 0, size: 0, oversize: true })
        return
      }
      message.error(t('agent.idePanel.openFailed'))
      if (cached) idePanelStore.setActiveFile(path)
    }
  }, [t])

  // GN-004 SOFT-1：PDF 后台刷新（fs 帧专用）——只重读二进制并原地更新缓存（refreshPdfContent），
  // 不激活文件、不报 toast（best-effort）；用户主动点击/跳转仍走 handleOpenFile（激活语义）。
  const refreshOpenPdf = useCallback(async (path: string) => {
    try {
      const resp = await idePanelApi().readFileBinary(path)
      idePanelStore.refreshPdfContent(path, {
        pdfBase64: resp.dataBase64,
        hash: resp.hash,
        mtimeMs: resp.stat.mtimeMs,
        size: resp.stat.size
      })
    } catch {
      // 后台刷新失败：保持现有缓存与视图（不清空、不抢 activeFile、不打扰用户）
    }
  }, [])

  const handleOpenFile = useCallback(async (path: string) => {
    const cachedKey = findIdeFileKey(idePanelStore.getState().files, path)
    if (cachedKey !== null) {
      const cached = idePanelStore.getState().files[cachedKey]
      if (cached.oversize || isFileDirty(cachedKey)) {
        // oversize（无全文可读）/ dirty（编辑器内未保存缓冲）→ 仅激活，不重读
        idePanelStore.setActiveFile(cachedKey)
        return
      }
      if (isPdfFilePath(cachedKey)) {
        await openPdfFile(cachedKey, true)
        return
      }
      try {
        const read = await idePanelApi().readFile(cachedKey)
        idePanelStore.openFile({ path: cachedKey, content: read.content, hash: read.hash, mtimeMs: read.stat.mtimeMs, size: read.stat.size })
      } catch (error) {
        if (errorCodeOf(error) === `${IDE_PANEL_ERRORS_PREFIX}FILE_TOO_LARGE]`) {
          idePanelStore.openFile({ path: cachedKey, content: '', hash: '', mtimeMs: 0, size: 0, oversize: true })
        } else {
          // 读失败（不存在/IO 错误）→ 保缓存展示（既有已打开语义不变）
          idePanelStore.setActiveFile(cachedKey)
        }
      }
      return
    }
    if (isPdfFilePath(path)) {
      await openPdfFile(path, false)
      return
    }
    try {
      const read = await idePanelApi().readFile(path)
      idePanelStore.openFile({ path, content: read.content, hash: read.hash, mtimeMs: read.stat.mtimeMs, size: read.stat.size })
    } catch (error) {
      if (errorCodeOf(error) === `${IDE_PANEL_ERRORS_PREFIX}FILE_TOO_LARGE]`) {
        idePanelStore.openFile({ path, content: '', hash: '', mtimeMs: 0, size: 0, oversize: true })
      } else {
        message.error(t('agent.idePanel.openFailed'))
      }
    }
  }, [t, openPdfFile])

  // fs-event 订阅（deps=[]）经 ref 调用最新 handleOpenFile（声明顺序解耦）。
  handleOpenFileRef.current = handleOpenFile
  refreshOpenPdfRef.current = refreshOpenPdf

  // E3 引用：树节点（文件读全文校验 / 目录直通）
  const handleRefNode = useCallback(
    async (path: string, type: 'file' | 'directory') => {
      if (type === 'directory') {
        const dir = validateDirectoryRef(path)
        if (dir.ok) idePanelStore.publishRef(dir.ref)
        return
      }
      const opened = idePanelStore.getState().files[path]
      if (opened && !opened.oversize) {
        const result = validateFileRef({
          path,
          mtime: opened.mtimeMs,
          size: opened.size,
          content_hash: opened.hash,
          content: opened.content
        })
        if (result.ok) {
          idePanelStore.publishRef(result.ref)
        } else {
          message.warning(t(`agent.idePanel.refReject.${result.reason}`))
        }
        return
      }
      try {
        const read = await idePanelApi().readFile(path)
        const result = validateFileRef({
          path,
          mtime: read.stat.mtimeMs,
          size: read.stat.size,
          content_hash: read.hash,
          content: read.content
        })
        if (result.ok) {
          idePanelStore.publishRef(result.ref)
        } else {
          message.warning(t(`agent.idePanel.refReject.${result.reason}`))
        }
      } catch {
        message.warning(t('agent.idePanel.refReject.not_text'))
      }
    },
    [t]
  )

  // E4 引用：编辑器选中行（buildLineRef 已构造——直接发布）
  const handleLineRef = useCallback((ref: DroppedRef) => {
    idePanelStore.publishRef(ref)
  }, [])

  // E3 批量上限防线（pendingRefs 超限消费时拒绝——双保险与即时提示）
  useEffect(() => {
    const pending = idePanelStore.getState().pendingRefs
    if (pending.length === 0) return
    const check = validateRefBatch(pending)
    if (!check.ok) {
      message.warning(t('agent.idePanel.refReject.too_many'))
      idePanelStore.consumeRefs()
    }
  }, [revealNonce, t])

  // 编辑器保存（E7：baseHash 闸门在主进程双闸门 GATE_LOCKED→HASH_MISMATCH→写盘）
  // E7.2：返回 boolean（true=已落盘）供 saveAllDirty 顺序消费（O-3=A 补实现）
  const handleSave = useCallback(
    async (file: { path: string; content: string; hash: string }, nextContent: string): Promise<boolean> => {
      try {
        const result = await idePanelApi().saveFile(file.path, nextContent, file.hash)
        idePanelStore.openFile({ path: file.path, content: nextContent, hash: result.hash, mtimeMs: Date.now(), size: nextContent.length })
        message.success(t('agent.idePanel.saveSuccess'))
        return true
      } catch (error) {
        const code = errorCodeOf(error)
        if (code === `${IDE_PANEL_ERRORS_PREFIX}GATE_LOCKED]`) {
          message.error(t('agent.idePanel.saveGateLocked'))
        } else if (code === `${IDE_PANEL_ERRORS_PREFIX}HASH_MISMATCH]`) {
          message.error(t('agent.idePanel.saveHashMismatch'))
        } else {
          message.error(t('agent.idePanel.saveFailed'))
        }
        return false
      }
    },
    [t]
  )

  // C 项：传给重子树的内联箭头一律改为稳定引用（否则每次重渲染都破坏下游 memo/useMemo）
  const openFileProp = useCallback((path: string) => void handleOpenFile(path), [handleOpenFile])
  const refNodeProp = useCallback(
    (path: string, type: 'file' | 'directory') => void handleRefNode(path, type),
    [handleRefNode]
  )
  const activeRootChangeProp = useCallback((root: string) => idePanelStore.setActiveRoot(root), [])
  // E12：最大化切换（C 项纪律——稳定引用，不破坏 MemoEditorPane 记忆化）
  // F21 R1-A / M4-A：三区互斥清零——激活任一最大化清另两者（防御性一致见上方头注）
  const toggleEditorMaximized = useCallback(() => {
    setEditorMaximized((v) => !v)
    setTerminalMaximized(false)
    setDiffMaximized(false)
    // fs1：任何 maximize 切换同时清全屏轴——脏组合（fullscreen=true 但 maximized=false）零容忍
    setEditorFullscreen(false)
    setTerminalFullscreen(false)
  }, [])
  // F21 R1-A：终端最大化切换（对称 toggleEditorMaximized——互斥清零编辑器/diff 最大化）
  const toggleTerminalMaximized = useCallback(() => {
    setTerminalMaximized((v) => !v)
    setEditorMaximized(false)
    setDiffMaximized(false)
    setEditorFullscreen(false)
    setTerminalFullscreen(false)
  }, [])
  // M4-A：diff 最大化切换（对称——互斥清零编辑器/终端最大化）
  const toggleDiffMaximized = useCallback(() => {
    setDiffMaximized((v) => !v)
    setEditorMaximized(false)
    setTerminalMaximized(false)
    setEditorFullscreen(false)
    setTerminalFullscreen(false)
  }, [])
  // fs1：编辑器全屏切换——进入时置 editorMaximized=true（独占语义复用 editorMaximized 的
  // 「树卸载 + 终端/diff 不渲染」），退出回普通全布局（maximized=false）。同时清其余四轴。
  const toggleEditorFullscreen = useCallback(() => {
    const next = !editorFullscreen
    setEditorFullscreen(next)
    setTerminalFullscreen(false)
    setEditorMaximized(next)
    if (next) {
      setTerminalMaximized(false)
      setDiffMaximized(false)
    }
  }, [editorFullscreen])
  // fs1：终端全屏切换——进入时置 terminalMaximized=true（复用「编辑器 CSS 藏保挂载 + 树卸载
  // + tabs 保留」），退出回普通全布局。同时清其余四轴。
  const toggleTerminalFullscreen = useCallback(() => {
    const next = !terminalFullscreen
    setTerminalFullscreen(next)
    setEditorFullscreen(false)
    setTerminalMaximized(next)
    if (next) {
      setEditorMaximized(false)
      setDiffMaximized(false)
    }
  }, [terminalFullscreen])
  // F21-E2：折叠切换（C 项纪律——稳定引用；翻转读 store 当前值，不闭包组件态）
  const toggleDiffCollapsed = useCallback(
    () => idePanelStore.setDiffCollapsed(!idePanelStore.getState().diffCollapsed),
    []
  )
  // F21 R1-A：终端折叠切换（同 E2 模式——store 承载折叠记忆）
  const toggleTerminalCollapsed = useCallback(
    () => idePanelStore.setTerminalCollapsed(!idePanelStore.getState().terminalCollapsed),
    []
  )
  // F21 R1-A：终端折叠体显示判定（最大化优先于折叠记忆——单点收口见 isTerminalFolded）
  // M4-A：diff 最大化时终端体一并隐藏（display:none 保挂载通道）
  const terminalFolded = isTerminalFolded(terminalCollapsed, terminalMaximized) || diffMaximized
  // M4-A：diff 折叠体显示判定——复用 isTerminalFolded 同一规则（折叠记忆 × 最大化
  // 优先序；纯函数语义域不特指终端——执行面登记见变更档 §1.3 决策 4）
  const diffFolded = isTerminalFolded(diffCollapsed, diffMaximized)

  // F21 B1：多终端派生（选定桶解析单点收口 + 当前桶帧）与交互回调（C 项纪律——稳定引用）
  // F21 R10 W3：链集传入——回退优先本会话链（其他会话终端不抢占终端体）
  const terminalChain = useMemo(() => {
    if (!terminalScope) return null
    const chain: string[] = []
    if (terminalScope.root_session_id) chain.push(terminalScope.root_session_id)
    for (const child of terminalScope.children) chain.push(child.session_id)
    return chain
  }, [terminalScope])
  const resolvedTerminalKey = resolveActiveTerminalKey(activeTerminalKey, terminalBuckets, terminalChain)
  const activeTerminalBucket =
    resolvedTerminalKey === null ? null : (terminalBuckets.find((b) => b.key === resolvedTerminalKey) ?? null)
  const activeTerminalFrames = activeTerminalBucket?.frames ?? EMPTY_TERMINAL_FRAMES
  const selectTerminalBucketProp = useCallback((key: string) => idePanelStore.setActiveTerminalKey(key), [])
  // F21 M4-B2：human 桶关闭 = 先 kill（主进程 PTY）再移除视图（用户「关终端」直觉 = 杀进程）；
  // kill 先序发出不 await（进程终结归主进程；UI 不等回执——失败由主进程日志留痕）。
  const closeTerminalBucketProp = useCallback((key: string) => {
    const bucket = idePanelStore.getState().terminalBuckets.find((b) => b.key === key)
    if (bucket?.source === 'human' && bucket.terminal_id) {
      void idePanelApi()
        .humanTerminalKill(bucket.terminal_id)
        .catch(() => undefined)
    }
    idePanelStore.closeTerminalBucket(key)
  }, [])
  // F21 R10 W3：组折叠切换（session_id → collapsed 覆盖入 store——跨面板开合记忆）
  const toggleTerminalGroupProp = useCallback(
    (sid: string, collapsed: boolean) => idePanelStore.setTerminalGroupCollapsed(sid, collapsed),
    []
  )
  // F21 B1：每终端最大化（tab 钮）——该桶 active + 终端区最大化（覆盖整个 IDE 面板，复用
  // R1-A terminalMaximized 语义）；与 editorMaximized/diffMaximized 互斥（M4-A 三轴扩展）；
  // 不做分屏（人类否决）。
  const maximizeTerminalBucketProp = useCallback((key: string) => {
    idePanelStore.setActiveTerminalKey(key)
    setTerminalMaximized(true)
    setEditorMaximized(false)
    setDiffMaximized(false)
    // fs1：互斥——tab 最大化同时清全屏轴（防脏组合）
    setEditorFullscreen(false)
    setTerminalFullscreen(false)
  }, [])
  const restoreTerminalFromTabProp = useCallback(() => {
    setTerminalMaximized(false)
    setTerminalFullscreen(false)
  }, [])

  // F21 R11 G-C1 移交项（#6 P3 收口）：搜索回调 useCallback 化——IdeSearchBar 已 memo 化
  // （G-C1 批），行内箭头 props 每次渲染破坏其 memo 生产；稳定引用后背景重渲不再传导搜索面。
  const searchProp = useCallback(
    (root: string, pattern: string) => idePanelApi().search(root, pattern, { maxHits: 200 }),
    []
  )
  const searchJumpProp = useCallback((ref: ChatRefJump) => idePanelStore.requestJump(ref, 'search'), [])

  // F21 M4-B2：存活人类终端数（+ 按钮置灰判据——与主进程 HUMAN_TERMINAL_MAX 同口径 8）。
  const humanAliveCount = terminalBuckets.filter((b) => b.source === 'human' && !b.finished).length
  // F21 M4-B2：新建人类终端（+ 按钮）——cwd 缺省 = 面板 activeRoot（renderer 传入；主进程
  // 校验绝对路径 + 存在目录，缺省兜底 homedir）；cols/rows 常规缺省，FitAddon 挂载后 resize 收敛。
  const spawnHumanTerminalProp = useCallback(async () => {
    const state = idePanelStore.getState()
    const alive = state.terminalBuckets.filter((b) => b.source === 'human' && !b.finished).length
    if (alive >= HUMAN_TERMINAL_LIMIT) {
      message.warning(
        t('agent.idePanel.humanTerminalLimit', '已达人类终端上限（{{limit}}）', { limit: HUMAN_TERMINAL_LIMIT })
      )
      return
    }
    const root = state.activeRoot
    try {
      const result = await idePanelApi().humanTerminalSpawn({
        cols: 80,
        rows: 24,
        ...(root ? { cwd: root } : {})
      })
      idePanelStore.addHumanTerminal(result)
    } catch {
      message.error(t('agent.idePanel.humanTerminalSpawnFailed', '新建终端失败'))
    }
  }, [t])

  /**
   * F21 R10 W4：清单条目点击 → 内容级 diff（人类口径 #3：点条目出 diff）。
   * F21 R14D（2026-10-11，变更档 20261011_模块8_R14D_diff按轮快照.md）：**源序升级为
   * 轮快照优先**（B2——「该轮净变化」= 轮起点内容 ↔ 轮终点〔当前〕内容；人类第九轮案1）：
   * - 级联 1：轮快照（`baselineId` 推导同级轮根 + 同构镜像——零契约，readFile 通道复用）
   *   → original = 该文件本轮起点内容；
   * - 级联 2：轮快照缺 → added 以空前态进入全新增 diff（2026-11-27 GUI-116）；
   *   modified/deleted → 回退基线快照（旧会话/超预算/二进制路径）；
   * - 级联 3：基线快照亦缺 → 既有回退（显式提示 + 仅打开当前版本，不伪造 diff）。
   * deleted：original = 前态（轮/基线快照）↔ current = ''。
   * 同步打开当前版本：编辑器/资源树与 diff 同视（人类「编辑区和资源树选着的文件」口径联动）。
   *
   * M3-B（人类反馈 #2）：base 显式传参（不再闭包 diffResult）——「会话改动」点击后
   * 自动打开首条条目 diff（一键即见差异）需要以新取回的清单立即求值，规避 setState 竞态。
   */
  const openDiffEntry = useCallback(
    async (entry: IdePanelSessionDiffEntry, base: IdePanelSessionDiffResult) => {
      const openCurrent = () => {
        if (entry.kind !== 'deleted') void handleOpenFile(entry.path)
      }
      let baseline = ''
      let sourceRead = false
      // 级联 1：轮快照（该轮净变化——轮起点内容）
      const roundPath = roundSnapshotEntryPath(base.baselineId, entry.path)
      if (roundPath) {
        try {
          const read = await idePanelApi().readFile(roundPath)
          baseline = read.content
          sourceRead = true
        } catch {
          sourceRead = false
        }
      }
      if (!sourceRead && entry.kind === 'added') {
        // 2026-11-27 GUI-116：新增文件 = 「空前态 ↔ 当前全文」——这是**可读的全新增 diff**，
        // 不是无意义全绿（旧 R14D 默认停 diff 导致新建文件永远看不到差异）。
        // 以空基线进入内容级 diff；若当前版本不可读仍按下方既有回退提示。
        baseline = ''
        sourceRead = true
      }
      if (!sourceRead && entry.diffable === false) {
        // M4-S：主进程已预判不可对比（diffable=false——快照缺/存量基线/预算/stat 异常）
        // → 直接走既有回退（提示 + 打开当前版本），不盲试基线快照读取（不伪造 diff）
        message.info(
          t('agent.idePanel.diffBaselineMissing', '基线内容未捕获（旧基线或大文件），仅打开当前版本')
        )
        openCurrent()
        return
      }
      if (!sourceRead) {
        // 级联 2：基线快照（modified/deleted——轮快照缺；未脏文件基线内容 ≡ 轮起点内容）
        const snapshotPath = baselineSnapshotEntryPath(base.baselineId, entry.path)
        if (snapshotPath) {
          try {
            const read = await idePanelApi().readFile(snapshotPath)
            baseline = read.content
            sourceRead = true
          } catch {
            sourceRead = false
          }
        }
        if (!sourceRead) {
          // 不伪造：无内容快照（存量基线/超预算/二进制/已清理）→ 提示并回退打开当前版本
          message.info(
            t('agent.idePanel.diffBaselineMissing', '基线内容未捕获（旧基线或大文件），仅打开当前版本')
          )
          openCurrent()
          return
        }
      }
      let current = ''
      if (entry.kind !== 'deleted') {
        try {
          const read = await idePanelApi().readFile(entry.path)
          current = read.content
        } catch {
          message.warning(t('agent.idePanel.diffCurrentUnavailable', '无法读取当前文件内容（可能超过 2MB）'))
          openCurrent()
          return
        }
      }
      setDiffPreview({ path: entry.path, baseline, current })
      // R11 G-C2 #8：单文件点击与轮模式互斥（后开者胜）
      setRoundPreview(null)
      openCurrent()
    },
    [handleOpenFile, t]
  )

  /**
   * F21 R14D：自动打开判据（点击「会话改动」后一键即见**本轮净变化**）——按序取首个可产出
   * **非空** diff 的条目（探测上限 = 排序后前 50 条，与可见清单同界——防病态清单放大读盘）：
   * - 轮快照可读：modified/deleted/added 均以「轮起点内容 ≠ 当前内容」为净变化判据
   *   （相同 = 本轮无变化 → 跳过；added 有轮快照 = 先建后改场景）；
   * - 轮快照缺：**added → 空前态全新增 diff**（2026-11-27 GUI-116 反转 R14D 停 diff 默认：
   *   新建文件正是人类最需要看的改动）；modified/deleted → `diffable !== false`
   *   （基线回退，旧响应 undefined 视为可尝试）；
   * - 当前内容不可读（超限/IO）→ 该条不可判决，跳过。
   * 全无命中 → 返回 null（调用方显式提示，不静默）。
   */
  const pickAutoOpenEntry = useCallback(
    async (result: IdePanelSessionDiffResult): Promise<IdePanelSessionDiffEntry | null> => {
      const candidates = orderDiffEntries(result.changed).slice(0, 50)
      for (const entry of candidates) {
        const roundPath = roundSnapshotEntryPath(result.baselineId, entry.path)
        let roundContent: string | null = null
        if (roundPath) {
          try {
            roundContent = (await idePanelApi().readFile(roundPath)).content
          } catch {
            roundContent = null
          }
        }
        if (roundContent !== null) {
          let currentContent = ''
          if (entry.kind !== 'deleted') {
            try {
              currentContent = (await idePanelApi().readFile(entry.path)).content
            } catch {
              continue // 当前内容不可读 → 不可判决，试下一条
            }
          }
          if (roundContent !== currentContent) return entry
          continue // 本轮无净变化 → 跳过
        }
        // 2026-11-27 GUI-116：added 无轮快照 = 本会话首现，空前态即为可读的全新增 diff。
        if (entry.diffable !== false) return entry // 基线回退（旧响应/轮快照缺）
      }
      return null
    },
    []
  )

  // E18 会话改动清单（M3-B：非空清单 → 自动打开首条条目 diff——一键即见差异而非只见清单）
  // F21 R11 G-C2（#7-A1/A2）：loading 态 + 结果迁 store 缓存（在飞去重——重复点击不重发）。
  // F21 R14D：自动打开判据升级为 pickAutoOpenEntry（轮快照优先 + 非空净变化——见其注释）。
  const handleSessionDiff = useCallback(async () => {
    if (idePanelStore.getState().sessionDiffLoading === sessionId) return
    idePanelStore.setSessionDiffOpen(sessionId)
    idePanelStore.setSessionDiffLoading(sessionId)
    try {
      const result = await idePanelApi().sessionDiff(sessionId)
      idePanelStore.setSessionDiff(sessionId, result)
      setDiffPreview(null)
      setRoundPreview(null)
      // F21 R10 W4：空清单显式反馈（改前 0 条目 = 空白框——「点了没反应」观感来源之一）
      if (result.changed.length === 0) {
        message.info(t('agent.idePanel.diffNoChanges', '本次会话未检测到改动（基线覆盖范围内）'))
      } else {
        // F21 R14D：自动打开 = 首个可产出非空 diff 的条目（轮快照优先；added 无轮快照跳过）
        const first = await pickAutoOpenEntry(result)
        if (first) {
          void openDiffEntry(first, result)
        } else {
          // 全无可对比净变化：不自动打开（不静默——清单内联提示 + toast 双通道）
          message.info(
            t(
              'agent.idePanel.diffNoRoundNetChange',
              '本轮无可对比净变化（本会话新建文件无前态；清单为会话累计改动）'
            )
          )
        }
      }
    } catch (error) {
      if (errorCodeOf(error) === `${IDE_PANEL_ERRORS_PREFIX}NOT_FOUND]`) {
        message.info(t('agent.idePanel.diffNoBaseline'))
      } else {
        message.error(t('agent.idePanel.diffFailed'))
      }
    } finally {
      if (idePanelStore.getState().sessionDiffLoading === sessionId) {
        idePanelStore.setSessionDiffLoading(null)
      }
    }
  }, [sessionId, t, openDiffEntry, pickAutoOpenEntry])

  const handleDiffEntry = useCallback(
    (entry: IdePanelSessionDiffEntry) => {
      if (!diffResult) return
      void openDiffEntry(entry, diffResult)
    },
    [diffResult, openDiffEntry]
  )

  // ---- F21 R11 G-C2（#8）：轮次分组数据面 + 「整轮合并看」 --------------------------------

  // 轮分组（null=未就绪/不可分组——平铺现状；groups>=2 → 分组呈现）
  const [roundGroups, setRoundGroups] = useState<DiffRoundGroup[] | null>(null)
  const [roundCollapsed, setRoundCollapsed] = useState<Record<string, boolean>>({})

  // mtime 采集（零契约源：readFile stat.mtimeMs；deleted/不可读 → 时间未知尾组）× 时间窗聚类
  useEffect(() => {
    setRoundGroups(null)
    setRoundCollapsed({})
    const changed = diffResult?.changed
    if (!changed || changed.length === 0) return
    let cancelled = false
    const visible = orderDiffEntries(changed).slice(0, 50)
    void (async () => {
      const timed: Array<{ entry: IdePanelSessionDiffEntry; mtimeMs: number }> = []
      const untimed: IdePanelSessionDiffEntry[] = []
      for (let i = 0; i < visible.length; i += ROUND_MTIME_CONCURRENCY) {
        if (cancelled) return
        const chunk = visible.slice(i, i + ROUND_MTIME_CONCURRENCY)
        const probed = await Promise.all(
          chunk.map(async (entry) => {
            if (entry.kind === 'deleted') return { entry, mtimeMs: null }
            try {
              const read = await idePanelApi().readFile(entry.path)
              return { entry, mtimeMs: read.stat.mtimeMs }
            } catch {
              // oversize/IO 失败 → 时间未知（不伪造）
              return { entry, mtimeMs: null }
            }
          })
        )
        for (const p of probed) {
          if (p.mtimeMs === null) untimed.push(p.entry)
          else timed.push({ entry: p.entry, mtimeMs: p.mtimeMs })
        }
      }
      if (!cancelled) setRoundGroups(clusterDiffRounds(timed, untimed))
    })()
    return () => {
      cancelled = true
    }
  }, [diffResult])

  /** 分组显示判据：≥2 轮才分组（单轮/全未知 → 现状平铺——优雅降级）。 */
  const roundGroupsVisible = roundGroups !== null && roundGroups.length >= 2
  /** 呈现序：轮组最新在前（复盘取向）+ 时间未知尾组殿后。 */
  const displayRoundGroups = useMemo(() => {
    if (!roundGroups) return []
    const rounds = roundGroups.filter((g) => g.kind === 'round').reverse()
    const unknown = roundGroups.filter((g) => g.kind !== 'round')
    return [...rounds, ...unknown]
  }, [roundGroups])
  /** 默认展开 = 最新轮（呈现序最新在前；折叠显式覆盖优先）。 */
  const latestRoundKey = useMemo(() => {
    if (!roundGroupsVisible) return null
    let latest: string | null = null
    let maxIndex = -1
    for (const g of roundGroups!) {
      if (g.kind !== 'round' || g.roundIndex === null) continue
      if (g.roundIndex > maxIndex) {
        maxIndex = g.roundIndex
        latest = `round:${g.roundIndex}`
      }
    }
    return latest
  }, [roundGroupsVisible, roundGroups])
  const isRoundGroupCollapsed = useCallback(
    (key: string) => roundCollapsed[key] ?? key !== latestRoundKey,
    [roundCollapsed, latestRoundKey]
  )
  const isRoundGroupCollapsedRef = useRef(isRoundGroupCollapsed)
  useEffect(() => {
    isRoundGroupCollapsedRef.current = isRoundGroupCollapsed
  }, [isRoundGroupCollapsed])
  const toggleRoundGroup = useCallback((key: string) => {
    setRoundCollapsed((prev) => ({ ...prev, [key]: !isRoundGroupCollapsedRef.current(key) }))
  }, [])

  /** 单条目渲染（平铺与轮组内共用——data-path 为测试/定位锚）。 */
  const renderDiffEntry = useCallback(
    (entry: IdePanelSessionDiffEntry) => (
      <DiffListItem
        key={entry.path}
        data-path={entry.path}
        data-kind={entry.kind}
        data-diffable={entry.diffable === true ? 'true' : entry.diffable === false ? 'false' : 'unknown'}
        data-selected={diffPreview?.path === entry.path ? 'true' : 'false'}
        title={
          entry.diffable === false
            ? t('agent.idePanel.diffItemNoBaseline', '无基线快照（仅可打开当前版本）')
            : t('agent.idePanel.diffItemHint', '点击查看本轮净变化（当前版本同步打开）')
        }
        onClick={() => {
          handleDiffEntry(entry)
        }}>
        <KindIcon data-testid="ide-panel-diff-kind-icon" data-kind={entry.kind}>
          {entry.kind === 'added' ? <FilePlus size={11} /> : entry.kind === 'deleted' ? <FileX size={11} /> : <FileEdit size={11} />}
        </KindIcon>
        <KindTag data-kind={entry.kind}>{entry.kind}</KindTag>
        <span>{entry.path}</span>
      </DiffListItem>
    ),
    [diffPreview?.path, t, handleDiffEntry]
  )

  /** 「整轮合并看」：该轮全部可对比条目按序载入轮模式（快照缺失/不可读跳过并计数，不伪造）。 */
  const openRoundMerge = useCallback(
    async (group: DiffRoundGroup) => {
      const base = idePanelStore.getState().sessionDiffCache[sessionId]?.result
      if (!base || roundLoading) return
      const candidates = group.entries.filter((e) => e.diffable !== false)
      if (candidates.length === 0) {
        message.info(t('agent.idePanel.diffNoDiffable', '改动均无基线快照（点击条目可打开当前版本）'))
        return
      }
      setRoundLoading(true)
      setDiffPreview(null)
      try {
        const files: IdeDiffRoundFile[] = []
        let skipped = 0
        for (const entry of candidates) {
          let baseline = ''
          if (entry.kind !== 'added') {
            const snapshotPath = baselineSnapshotEntryPath(base.baselineId, entry.path)
            let snapshotRead = false
            if (snapshotPath) {
              try {
                const read = await idePanelApi().readFile(snapshotPath)
                baseline = read.content
                snapshotRead = true
              } catch {
                snapshotRead = false
              }
            }
            if (!snapshotRead) {
              skipped += 1
              continue
            }
          }
          let current = ''
          if (entry.kind !== 'deleted') {
            try {
              const read = await idePanelApi().readFile(entry.path)
              current = read.content
            } catch {
              skipped += 1
              continue
            }
          }
          files.push({ path: entry.path, baseline, current })
        }
        if (files.length === 0) {
          message.warning(t('agent.idePanel.diffRoundLoadFailed', '本轮内容均不可读，无法合并对比'))
          return
        }
        if (skipped > 0) {
          message.info(t('agent.idePanel.diffRoundSkipped', '{{count}} 个文件无基线快照或不可读，已跳过', { count: skipped }))
        }
        setRoundPreview({ files, activeIndex: 0 })
      } finally {
        setRoundLoading(false)
      }
    },
    [sessionId, t, roundLoading]
  )

  /**
   * R8-4（2026-10-07 人类活测「ide内明显不能添加其他的root」）：
   * 添加 root 以 **listTree 可读性** 为校验（不存在的路径 → NOT_FOUND 具体原因透出），
   * **移除 watchRoots 硬闸门**——watcher 宿主不可用时主进程 listTree 降级为可读
   * （degraded 标记，不 reject；人类 dev-100 实证形态：watch-roots handler 三连败而
   * listTree 照常降级），不得因 watch 面故障阻断 root 挂载（改前：watchRoots 失败即弃，
   * 人类三次尝试全部失败）。watch 挂载由 listTree handler 副作用 + roots 变化 effect 双保险。
   * 返回：null = 成功；字符串 = 失败原因（IdeFileTree Modal 内联展示且保持打开）。
   */
  const handleAddRoot = useCallback(
    async (root: string): Promise<string | null> => {
      const normalized = normalizeIdeRootPath(root)
      if (!normalized) return t('agent.idePanel.addRootEmpty', '请输入目录路径')
      try {
        const result = await idePanelApi().listTree(normalized, 1)
        idePanelStore.addRoot(normalized)
        if (result.degraded) {
          message.warning(
            t('agent.idePanel.addRootWatchDegraded', '已添加 root，但目录监听不可用（变更不会自动刷新）')
          )
        }
        return null
      } catch (error) {
        const reason = `${addRootFailureText(error, t)} · ${normalized}`
        message.error(reason)
        return reason
      }
    },
    [t]
  )

  const handleRemoveRoot = useCallback(
    (root: string) => {
      void idePanelApi().unwatchRoots([root]).catch(() => undefined)
      idePanelStore.removeRoot(root)
    },
    []
  )

  const affectedPaths = useMemo(() => {
    const set = new Set((ctx?.affectedFiles ?? []).map((f) => f.path))
    for (const entry of diffResult?.changed ?? []) set.add(entry.path)
    return set
  }, [ctx, diffResult])

  // F21 R12 案1（2026-10-11，变更档 20261011_模块8_R12案1会话改动性能.md）：affected 集合
  // **发布**至文件树模块级快照（不再经 MemoFileTree props 下发）——改前 sessionDiff 结果更新
  // 即新 Set 引用 → dataNodes 全量重建 → antd Tree 全树重渲（真实 dev 实测单次 ~3s 主线程
  // 阻断，probe4 A/B：树卸载时 0 长任务）。发布后仅徽标订阅小件（NodeAffectedDot/
  // RootAffectedDot）按需重渲，treeData 身份稳定。同内容跳发在 setTreeAffectedPaths 内。
  useEffect(() => {
    setTreeAffectedPaths(affectedPaths)
  }, [affectedPaths])

  // M4-S：清单可用性分层——排序（切片前；diffable 优先 → 噪声降权 → kind → 路径升序，
  // 纯函数 orderDiffEntries）+ 计数拆分元信息（旧响应无 diffable 元信息 → 原文案回退）。
  const orderedDiffEntries = useMemo(() => orderDiffEntries(diffResult?.changed ?? []), [diffResult])
  const hasDiffableMeta = useMemo(
    () => (diffResult?.changed ?? []).some((entry) => typeof entry.diffable === 'boolean'),
    [diffResult]
  )
  const diffableCount = useMemo(
    () => (diffResult?.changed ?? []).filter((entry) => entry.diffable === true).length,
    [diffResult]
  )

  const activeFileView = activeFile ? (files[activeFile] ?? null) : null
  const gateLockedForActive = activeRoot ? Boolean(gate[activeRoot]?.locked) : false
  // fs1：全屏轴派生（互斥保证最多一个为 true——防御性取 editor 优先）。全屏时 PanelContainer
  // 以 inline style 覆盖整个窗口（应用内 overlay；fixed/inset/100vw/100vh/z-index=1200），
  // 隐藏 PanelHeader/ToolbarRow/ChipLegend，编辑器自身 toolbar 与终端头行保留（退出按钮可达）。
  const fullscreenAxis: 'editor' | 'terminal' | 'none' = editorFullscreen ? 'editor' : terminalFullscreen ? 'terminal' : 'none'
  const isFullscreen = fullscreenAxis !== 'none'
  const fullscreenOverlayStyle = isFullscreen
    ? { position: 'fixed' as const, inset: 0, top: 0, left: 0, right: 0, bottom: 0, width: '100vw', height: '100vh', zIndex: 1200 }
    : undefined

  return (
    <PanelContainer
      data-testid="ide-panel"
      data-question-id={ctx?.questionId ?? ''}
      data-fullscreen={fullscreenAxis}
      style={fullscreenOverlayStyle}>
      <GlobalStyles />
      {!isFullscreen && (
        <PanelHeader data-testid="ide-panel-header">
          <PanelTitle data-testid="ide-panel-title">{ctx ? t('agent.idePanel.titleWithContext', { id: ctx.questionId }) : t('agent.idePanel.title')}</PanelTitle>
          {/* F21 R9-3（2026-10-07 人类裁决）：锁定/可编辑灯牌内联于标题右侧，
              不再独占一整行（原 IdeStatusBar 承载期被裁决推翻）；语义/测试锚
              （ide-panel-gate* / data-locked / data-root / data-cause / title）不变。 */}
          <IdeGateBadge />
          {ctx && <SummaryText title={ctx.summary}>{ctx.summary}</SummaryText>}
          {onClose && (
            <CloseButton onClick={onClose} title={t('agent.idePanel.collapse')}>
              ×
            </CloseButton>
          )}
        </PanelHeader>
      )}
      <IdeStatusBar />
      <IdeSearchBar roots={roots} onSearch={searchProp} onJump={searchJumpProp} />
      {!isFullscreen && (
        <ToolbarRow>
          {/* M3-B：FollowSelect 随「显式跟随=时间线过滤」一并下线（人类 2026-10-08 裁决
              「时间线阉掉」；W4 的显示面语义随之退役——数据面 selectedSessionId/
              followSessionId 保留于 store，见变更档 §2.1）。 */}
          <DiffButton data-testid="ide-panel-session-diff" size="small" onClick={() => void handleSessionDiff()}>
            <FileDiffIcon size={12} />
            <span>{t('agent.idePanel.sessionDiff')}</span>
          </DiffButton>
          {pendingChips.length > 0 && (
            <PendingChipTag data-testid="ide-panel-pending-chips" data-count={pendingChips.length}>
              {t('agent.idePanel.pendingChips', { count: pendingChips.length })}
            </PendingChipTag>
          )}
        </ToolbarRow>
      )}
      {(diffResult || diffLoadingVisible) && (
        <DiffList data-testid="ide-panel-diff-list" data-count={diffResult?.changed.length ?? 0} data-loading={diffLoadingVisible ? 'true' : 'false'}>
          <DiffListHeader>
            {/* M4-S：计数拆分（最小实现）——携 diffable 元信息时「可对比 X / 共 Y」；旧响应原文案。
                R11 G-C2 #7-A1：首开在飞（无缓存）→ 标题呈现比对中文案。 */}
            <span data-testid="ide-panel-diff-list-title">
              {diffLoadingVisible && !diffResult
                ? t('agent.idePanel.diffLoadingShort', '正在比对…')
                : hasDiffableMeta
                  ? t('agent.idePanel.diffListTitleDiffable', '可对比 {{x}} / 共 {{y}}', {
                      x: diffableCount,
                      y: diffResult!.changed.length
                    })
                  : t('agent.idePanel.diffListTitle', '本次会话改动（{{count}}）', { count: diffResult!.changed.length })}
            </span>
            <DiffListClose
              type="button"
              aria-label={t('agent.idePanel.diffClose', '关闭改动清单')}
              title={t('agent.idePanel.diffClose', '关闭改动清单')}
              onClick={() => {
                idePanelStore.setSessionDiffOpen(null)
                setDiffPreview(null)
                setRoundPreview(null)
              }}>
              ×
            </DiffListClose>
          </DiffListHeader>
          <DiffListBody>
            {/* R11 G-C2 #7-A1：首开在飞 → loading 骨架（spinner + 文案——「点了没反应」观感修复） */}
            {diffLoadingVisible && !diffResult ? (
              <DiffLoading data-testid="ide-panel-diff-loading">
                <DiffSpinner aria-hidden />
                {t('agent.idePanel.diffLoading', '正在比对会话改动…')}
              </DiffLoading>
            ) : (
              <>
                {/* F21 R10 W4：0 条目内联空态（改前空白框——「无法从 UI 分辨」观感来源之一） */}
                {diffResult!.changed.length === 0 && (
                  <DiffListEmpty data-testid="ide-panel-diff-empty-hint">
                    {t('agent.idePanel.diffNoChanges', '本次会话未检测到改动（基线覆盖范围内）')}
                  </DiffListEmpty>
                )}
                {/* M4-S：全无 diffable（新响应）内联提示（不静默；M3-B「0 条目内联空态」姊妹态） */}
                {hasDiffableMeta && diffableCount === 0 && diffResult!.changed.length > 0 && (
                  <DiffListEmpty data-testid="ide-panel-diff-nodiff-hint">
                    {t('agent.idePanel.diffNoDiffableHint', '改动均无基线快照（点击条目可打开当前版本）')}
                  </DiffListEmpty>
                )}
                {/* R11 G-C2 #8：轮分组呈现（≥2 轮；最新轮在前 + 时间未知尾组；组可折叠、
                    默认最新轮展开；组头「整轮合并看」入口）。单轮/全未知 → 现状平铺（优雅降级）。
                    M4-S 排序语义保持（切片前 diffable 优先/噪声降权/kind/路径升序）。 */}
                {roundGroupsVisible ? (
                  displayRoundGroups.map((g) => {
                    const key = g.kind === 'round' ? `round:${g.roundIndex}` : 'unknown'
                    const collapsed = isRoundGroupCollapsed(key)
                    const mergeable = g.entries.some((e) => e.diffable !== false)
                    return (
                      <div
                        key={key}
                        data-testid="ide-panel-diff-round-group"
                        data-round={g.kind === 'round' ? g.roundIndex : 'unknown'}
                        data-count={g.entries.length}
                        data-added={g.addedCount}
                        data-collapsed={collapsed ? 'true' : 'false'}>
                        <RoundGroupHeader
                          role="button"
                          data-testid="ide-panel-diff-round-toggle"
                          data-collapsed={collapsed ? 'true' : 'false'}
                          onClick={() => toggleRoundGroup(key)}
                          title={
                            g.kind === 'round'
                              ? t('agent.idePanel.diffRoundTitle', '第 {{n}} 轮', { n: g.roundIndex })
                              : t('agent.idePanel.diffRoundUnknownTime', '时间未知')
                          }>
                          <CollapseArrow $collapsed={collapsed}>▾</CollapseArrow>
                          <span>
                            {g.kind === 'round'
                              ? t('agent.idePanel.diffRoundTitle', '第 {{n}} 轮', { n: g.roundIndex })
                              : t('agent.idePanel.diffRoundUnknownTime', '时间未知')}
                          </span>
                          {g.kind === 'round' && <RoundClock>{formatRoundClock(g.fromMs, g.toMs)}</RoundClock>}
                          <span>{t('agent.idePanel.diffRoundFiles', '{{count}} 文件', { count: g.entries.length })}</span>
                          {g.addedCount > 0 && <RoundAddedBadge>+{g.addedCount}</RoundAddedBadge>}
                          <RoundMergeButton
                            type="button"
                            data-testid="ide-panel-diff-round-merge"
                            data-round={g.kind === 'round' ? g.roundIndex : 'unknown'}
                            disabled={!mergeable || roundLoading}
                            onClick={(e) => {
                              e.stopPropagation()
                              void openRoundMerge(g)
                            }}>
                            {t('agent.idePanel.diffRoundMerge', '整轮合并看')}
                          </RoundMergeButton>
                        </RoundGroupHeader>
                        {!collapsed && g.entries.map(renderDiffEntry)}
                      </div>
                    )
                  })
                ) : (
                  orderedDiffEntries.slice(0, 50).map(renderDiffEntry)
                )}
              </>
            )}
          </DiffListBody>
        </DiffList>
      )}
      <BodySplit data-editor-maximized={editorMaximized ? 'true' : 'false'} data-terminal-maximized={terminalMaximized ? 'true' : 'false'} data-diff-maximized={diffMaximized ? 'true' : 'false'} data-editor-fullscreen={editorFullscreen ? 'true' : 'false'} data-terminal-fullscreen={terminalFullscreen ? 'true' : 'false'}>
        {/* T15：工作区语义标记（区隔负向断言面——工作区 zone 不携带治理标记/色系） */}
        {/* E37（f13 T9-P，人类裁定 H）：树 zone 移至最右——设计意图 = 中央恒为内容面
            （会话流 / IDE 编辑器·终端 / 放大聚焦的编辑器），资源树不得占据中央。 */}
        <ContentZone data-workspace-zone="editor-diff-terminal">
          {/* F21 R1-A / M4-A：编辑器区包装层——终端或 diff 最大化时 CSS 藏保挂载（卸载
              会销毁 monaco 实例 + dirty 缓冲丢失；data-hidden 为测试锚——jsdom 无布局，
              属性迁移为 DOM 快照波形）。包装层 flex:1 承接原 ContentZone 直接子项布局语义。 */}
          <EditorZone data-testid="ide-panel-editor-zone" data-hidden={terminalMaximized || diffMaximized ? 'true' : 'false'} $hidden={terminalMaximized || diffMaximized}>
            <ZoneLabel>{t('agent.idePanel.zoneEditor')}</ZoneLabel>
            <MemoEditorPane
              file={activeFileView}
              gateLocked={gateLockedForActive}
              reveal={reveal}
              onLineRef={handleLineRef}
              onSave={handleSave}
              maximized={editorMaximized}
              onToggleMaximize={toggleEditorMaximized}
              fullscreen={editorFullscreen}
              onToggleFullscreen={toggleEditorFullscreen}
            />
          </EditorZone>
          {!editorMaximized && (
            <>
              {/* F21-E2（B3 按需浮现，CP2 定稿）：diff 区仅在 affectedFiles 非空时浮现——
                  无数据不再以空态占位（子组件空态保留兜底不动）；判据取 ctx 通道
                  （idePanelContextBus——diff 数据不走 store，调研 §1.3 判据精化）。
                  B2 辅：有数据时 ZoneLabel 升级为可点击折叠头（折叠态入 store 纯 UI 态）。
                  F21 R1-A：终端最大化时 diff 随区卸载（轻组件——E12 卸树同款；M3-B 时间线已下线）。
                  F21 R10 W4：diffPreview（会话改动条目点击产物）亦驱动本区浮现——
                  优先级高于 ctx.affectedFiles（显式会话改动 = 用户当前意图面）。
                  M4-A：diffMaximized 亦维持本区在场（最大化态下数据面瞬时消失时还原
                  入口可达）；头部升级为 DiffHeaderRow（折叠头 flex:1 + 最大化按钮并排——
                  结构镜像 TerminalHeaderRow；button 嵌套 button 非法故分立）；折叠联动 =
                  diffFolded（最大化优先于折叠记忆）。 */}
              {!terminalMaximized && ((ctx?.affectedFiles?.length ?? 0) > 0 || diffPreview !== null || diffMaximized || roundPreview !== null || roundLoading) && (
                <>
                  <DiffHeaderRow>
                    <DiffCollapseHeader
                      data-testid="ide-panel-diff-collapse"
                      data-collapsed={diffCollapsed ? 'true' : 'false'}
                      onClick={toggleDiffCollapsed}
                      title={t('agent.idePanel.zoneDiff')}>
                      <CollapseArrow $collapsed={diffCollapsed}>▾</CollapseArrow>
                      <span>{t('agent.idePanel.zoneDiff')}</span>
                    </DiffCollapseHeader>
                    <DiffMaximizeButton
                      data-testid="ide-panel-diff-maximize"
                      data-maximized={diffMaximized ? 'true' : 'false'}
                      onClick={toggleDiffMaximized}
                      title={diffMaximized ? t('agent.idePanel.diffRestore', '还原 diff') : t('agent.idePanel.diffMaximize', '最大化 diff')}
                      aria-label={diffMaximized ? t('agent.idePanel.diffRestore', '还原 diff') : t('agent.idePanel.diffMaximize', '最大化 diff')}>
                      {diffMaximized ? <Minimize2 size={12} /> : <Maximize2 size={12} />}
                    </DiffMaximizeButton>
                  </DiffHeaderRow>
                  {/* R11 G-C2 #8：轮模式优先（整轮合并看）> 单文件预览（diffPreview）> EC-7
                      上下文 affectedFiles——三级互斥呈现。 */}
                  {!diffFolded &&
                    (roundPreview ? (
                      <IdeDiffRoundView
                        files={roundPreview.files}
                        activeIndex={roundPreview.activeIndex}
                        onActiveIndexChange={(i) => setRoundPreview((p) => (p ? { ...p, activeIndex: i } : p))}
                        onExit={() => setRoundPreview(null)}
                      />
                    ) : roundLoading ? (
                      <RoundLoading data-testid="ide-panel-diff-round-loading">
                        {t('agent.idePanel.diffRoundLoadingArea', '正在载入整轮对比内容…')}
                      </RoundLoading>
                    ) : diffPreview ? (
                      <MemoDiffPanel
                        files={[
                          { path: diffPreview.path, baseline: diffPreview.baseline, current: diffPreview.current }
                        ]}
                        selectedPath={diffPreview.path}
                      />
                    ) : (
                      <MemoDiffPanel files={ctx?.affectedFiles ?? EMPTY_AFFECTED_FILES} selectedPath={activeFile ?? undefined} />
                    ))}
                </>
              )}
              {/* F21 R1-A：终端区头（折叠头 + 最大化按钮并排——button 嵌套 button 非法
                  HTML 故不内嵌；折叠头 = E2 同款视觉 + 帧计数；折叠语义 = 保挂载藏 UI
                  ≠ E2 卸载式——订阅/数据流不断，xterm 实例不 dispose〔容器结构恒定
                  纪律〕，还原后滚动位置与 buffer 原样）。
                  M4-A：data-hidden/$hidden——diff 最大化时整行 display:none（终端区
                  隐藏但保挂载；data-testid 为测试锚）。 */}
              <TerminalHeaderRow
                data-testid="ide-panel-terminal-header"
                data-hidden={diffMaximized ? 'true' : 'false'}
                $hidden={diffMaximized}>
                <TerminalCollapseHeader
                  data-testid="ide-panel-terminal-collapse"
                  data-collapsed={terminalCollapsed ? 'true' : 'false'}
                  data-count={terminalFrames.length}
                  onClick={toggleTerminalCollapsed}
                  title={t('agent.idePanel.zoneTerminal')}>
                  <CollapseArrow $collapsed={terminalCollapsed}>▾</CollapseArrow>
                  <span>{t('agent.idePanel.zoneTerminal')}</span>
                  {terminalFrames.length > 0 && (
                    <TerminalCount data-testid="ide-panel-terminal-count">{terminalFrames.length}</TerminalCount>
                  )}
                </TerminalCollapseHeader>
                <TerminalNewButton
                  data-testid="ide-panel-terminal-new-human"
                  data-alive={humanAliveCount}
                  disabled={humanAliveCount >= HUMAN_TERMINAL_LIMIT}
                  onClick={() => void spawnHumanTerminalProp()}
                  title={
                    humanAliveCount >= HUMAN_TERMINAL_LIMIT
                      ? `已达人类终端上限（${HUMAN_TERMINAL_LIMIT}）`
                      : '新建人类终端'
                  }
                  aria-label="新建人类终端">
                  +
                </TerminalNewButton>
                <TerminalMaximizeButton
                  data-testid="ide-panel-terminal-maximize"
                  data-maximized={terminalMaximized ? 'true' : 'false'}
                  onClick={toggleTerminalMaximized}
                  title={terminalMaximized ? '还原终端' : '最大化终端'}
                  aria-label={terminalMaximized ? '还原终端' : '最大化终端'}>
                  {terminalMaximized ? <Minimize2 size={12} /> : <Maximize2 size={12} />}
                </TerminalMaximizeButton>
                {/* fs1：全屏终端 / 退出（紧邻最大化按钮；全屏时 PanelHeader 隐藏，终端头行
                    保留故此为可达退出入口。字面中文文案——同最大化按钮先例）。 */}
                <TerminalFullscreenButton
                  data-testid="ide-panel-terminal-fullscreen"
                  data-fullscreen={terminalFullscreen ? 'true' : 'false'}
                  onClick={toggleTerminalFullscreen}
                  title={terminalFullscreen ? '退出全屏终端' : '全屏终端'}
                  aria-label={terminalFullscreen ? '退出全屏终端' : '全屏终端'}>
                  {terminalFullscreen ? <Shrink size={12} /> : <Expand size={12} />}
                </TerminalFullscreenButton>
              </TerminalHeaderRow>
              {/* 折叠体容器：$folded 切 display（MemoTerminal 恒挂载——隐藏/零尺寸容器
                  下 FitAddon proposeDimensions 按设计返回 undefined 静默早退不炸）。 */}
              <TerminalFoldBody
                data-testid="ide-panel-terminal-fold-body"
                data-folded={terminalFolded ? 'true' : 'false'}
                $folded={terminalFolded}>
                {/* F21 B1：多终端标签条（会话分组 + 调用级 tab）——折叠=随折叠体藏（区级
                    语义不变，R1-A）；最大化时保留（V2 §5.4 交点①：否则无法切换实例）。 */}
                <MemoTerminalTabs
                  buckets={terminalBuckets}
                  activeKey={resolvedTerminalKey}
                  terminalMaximized={terminalMaximized}
                  scope={terminalScope}
                  collapsedOverrides={terminalGroupCollapsed}
                  onToggleGroup={toggleTerminalGroupProp}
                  onSelect={selectTerminalBucketProp}
                  onClose={closeTerminalBucketProp}
                  onMaximize={maximizeTerminalBucketProp}
                  onRestore={restoreTerminalFromTabProp}
                />
                {/* B1：key=activeKey 强制切换重挂载（replayFrames 全量重放兜底——增量游标不跨桶复用）。
                    F21 M4-B2：human 桶（source 判别）→ MemoHumanTerminal（xterm 交互模式，并列新面）。 */}
                {activeTerminalBucket?.source === 'human' && activeTerminalBucket.terminal_id ? (
                  <MemoHumanTerminal
                    key={resolvedTerminalKey ?? '__none__'}
                    terminalId={activeTerminalBucket.terminal_id}
                    frames={activeTerminalFrames}
                    finished={activeTerminalBucket.finished}
                  />
                ) : (
                  <MemoTerminal key={resolvedTerminalKey ?? '__none__'} frames={activeTerminalFrames} />
                )}
              </TerminalFoldBody>
              {/* M3-B：时间线区已下线（组件 IdeTraceTimeline 删除；traces/watcherHealth
                  数据面保留于 store——F7 §七 降级可见性由 IdeStatusBar 承接）。 */}
            </>
          )}
        </ContentZone>
        {/* 2026-12-07（人类活测：退出最大化/全屏后资源树停在顶端/最左端、丢失定位）：
            树区改为 **CSS 藏保挂载**（与编辑器/终端「藏保」同族），不再条件卸载。
            E12/R1-A/M4-A 原设计卸载树是为独占布局；但卸载会丢失 expandedKeys/滚动位置，
            重挂后无法可靠「回到我选中的文件」。藏保挂载让展开态/选中项/上下左右滚动位置
            天然原样保留，退出瞬间即在原位置，零竞态（且避免每次切换重拉整棵 root 树）。
            display:none 使其不占布局——独占语义与卸载时一致。 */}
        <TreeZone
          data-workspace-zone="tree"
          data-hidden={editorMaximized || terminalMaximized || diffMaximized ? 'true' : 'false'}
          $hidden={editorMaximized || terminalMaximized || diffMaximized}>
          <ZoneLabel>{t('agent.idePanel.zoneTree')}</ZoneLabel>
          <MemoFileTree
            roots={roots}
            activeRoot={activeRoot}
            onActiveRootChange={activeRootChangeProp}
            onOpenFile={openFileProp}
            onRefNode={refNodeProp}
            onAddRoot={handleAddRoot}
            onRemoveRoot={handleRemoveRoot}
            selectedFile={activeFile}
            reveal={reveal}
            active={!editorMaximized && !terminalMaximized && !diffMaximized}
          />
        </TreeZone>
      </BodySplit>
      {!isFullscreen && (
        <ChipLegend data-testid="ide-panel-chip-legend">
          {pendingChips.slice(0, 3).map((ref, i) => (
            <span key={`${ref.path}-${i}`}>{formatRefChipLabel(ref)}</span>
          ))}
        </ChipLegend>
      )}
    </PanelContainer>
  )
}

/** E5 行高亮 + Monaco 容器最小样式（decoration class 注入）。 */
const GlobalStyles = createGlobalStyle`
  .${IDE_REVEAL_LINE_CLASS} {
    background: rgba(255, 213, 0, 0.18) !important;
  }
`

const PanelContainer = styled.aside`
  display: flex;
  flex-direction: column;
  height: 100%;
  width: 100%;
  overflow: hidden;
  background: var(--color-background);
  border-left: 0.5px solid var(--color-border);
`

/**
 * F21 R9-3：头部窄空间防御——标题/徽标/关闭钮均 nowrap + 不收缩（标题完整性
 * 优先），SummaryText 为唯一弹性吸收器（flex:1 + min-width:0 + ellipsis）；
 * overflow:hidden 兜底极端窄宽（溢出裁切不破相、不外溢面板）。
 */
const PanelHeader = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-bottom: 0.5px solid var(--color-border);
  flex-shrink: 0;
  min-width: 0;
  overflow: hidden;
`

const PanelTitle = styled.span`
  font-size: 13px;
  font-weight: 600;
  color: var(--color-text-1);
  white-space: nowrap;
  flex-shrink: 0;
`

const SummaryText = styled.span`
  flex: 1;
  min-width: 0;
  font-size: 11px;
  color: var(--color-text-3, var(--color-text-2));
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
`

const CloseButton = styled.button`
  flex-shrink: 0;
  width: 22px;
  height: 22px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: none;
  background: transparent;
  color: var(--color-text-2);
  font-size: 16px;
  cursor: pointer;
  border-radius: 4px;

  &:hover {
    background: var(--color-list-item-hover, rgba(0, 0, 0, 0.06));
  }
`

const ToolbarRow = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 3px 10px;
  border-bottom: 0.5px solid var(--color-border);
  flex-shrink: 0;
`

const DiffButton = styled(Button)`
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 11px;
`

const PendingChipTag = styled.span`
  margin-left: auto;
  font-size: 10px;
  color: var(--color-primary);
  border: 1px solid var(--color-primary);
  border-radius: 8px;
  padding: 0 6px;
  flex-shrink: 0;
`

const DiffList = styled.div`
  max-height: 130px;
  display: flex;
  flex-direction: column;
  border-bottom: 0.5px solid var(--color-border);
  flex-shrink: 0;
`

const DiffListHeader = styled.div`
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 2px 10px;
  font-size: 10px;
  color: var(--color-text-3, var(--color-text-2));
`

const DiffListClose = styled.button`
  border: none;
  background: transparent;
  color: var(--color-text-2);
  cursor: pointer;
  font-size: 12px;
  /* F21 R10 W4：× 命中面积放大（16→22px；「点了半天不给反应」的观感改善面之一） */
  min-width: 22px;
  min-height: 22px;
  border-radius: 4px;

  &:hover {
    background: var(--color-list-item-hover, rgba(0, 0, 0, 0.06));
  }
`

const DiffListBody = styled.div`
  overflow-y: auto;
`

/** F21 R10 W4：0 条目内联空态（改前空白框）。 */
const DiffListEmpty = styled.div`
  padding: 6px 10px;
  font-size: 11px;
  color: var(--color-text-3, var(--color-text-2));
`

/** F21 R11 G-C2 #7-A1：清单区在飞 loading（spinner + 文案——点击即时反馈）。 */
const DiffLoading = styled.div`
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 12px;
  font-size: 11px;
  color: var(--color-text-3, var(--color-text-2));
`

const DiffSpinner = styled.span`
  display: inline-block;
  width: 12px;
  height: 12px;
  flex-shrink: 0;
  border: 2px solid var(--color-border);
  border-top-color: var(--color-primary);
  border-radius: 50%;
  animation: ide-diff-spin 0.8s linear infinite;

  @keyframes ide-diff-spin {
    to {
      transform: rotate(360deg);
    }
  }
`

/** F21 R11 G-C2 #8：轮组头（折叠切换 + 轮序/时间窗/文件数/新增徽标 + 整轮合并入口）。
 *  div 而非 button——内嵌「整轮合并看」按钮（button 嵌套 button 非法——DiffHeaderRow 先例）。 */
const RoundGroupHeader = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  padding: 3px 10px 3px 6px;
  font-size: 11px;
  color: var(--color-text-2);
  border: none;
  background: transparent;
  cursor: pointer;
  text-align: left;

  &:hover {
    background: var(--color-list-item-hover, rgba(0, 0, 0, 0.04));
  }
`

/** 轮组头时间窗（HH:mm–HH:mm——轮发生的时间线索）。 */
const RoundClock = styled.span`
  font-size: 9px;
  color: var(--color-text-3, var(--color-text-2));
  font-variant-numeric: tabular-nums;
`

/** 轮组新增数徽标（+N——added 计数）。 */
const RoundAddedBadge = styled.span`
  font-size: 9px;
  color: #52c41a;
  border: 1px solid rgba(82, 196, 26, 0.45);
  border-radius: 8px;
  padding: 0 4px;
  flex-shrink: 0;
`

/** 「整轮合并看」入口（组头右侧——margin-left:auto 推至行尾）。 */
const RoundMergeButton = styled.button`
  margin-left: auto;
  display: inline-flex;
  align-items: center;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  background: transparent;
  color: var(--color-text-1);
  font-size: 10px;
  padding: 1px 6px;
  cursor: pointer;
  flex-shrink: 0;

  &:hover:not(:disabled) {
    color: var(--color-primary);
    border-color: var(--color-primary);
  }

  &:disabled {
    opacity: 0.4;
    cursor: default;
  }
`

/** F21 R11 G-C2 #8：整轮内容载入中（diff 区占位）。 */
const RoundLoading = styled.div`
  display: flex;
  align-items: center;
  justify-content: center;
  flex: 1;
  min-height: 80px;
  font-size: 12px;
  color: var(--color-text-3, var(--color-text-2));
`

const DiffListItem = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 1px 10px;
  font-size: 11px;
  cursor: pointer;

  &:hover {
    background: var(--color-list-item-hover, rgba(0, 0, 0, 0.04));
  }

  /* M3-B：当前选中态高亮（diffPreview.path = 正在展示的条目） */
  &[data-selected='true'] {
    background: rgba(24, 144, 255, 0.1);
  }

  /* M4-S：不可对比条目（缺快照）置灰——点击仍走既有回退（打开当前版本） */
  &[data-diffable='false'] {
    opacity: 0.5;
  }
`

/** M3-B：kind 图标区分（added/FilePlus 绿 · modified/FileEdit 琥珀 · deleted/FileX 红）。 */
const KindIcon = styled.span`
  display: inline-flex;
  flex-shrink: 0;

  &[data-kind='modified'] {
    color: #d97706;
  }
  &[data-kind='added'] {
    color: #52c41a;
  }
  &[data-kind='deleted'] {
    color: #ff4d4f;
  }
`

const KindTag = styled.span`
  font-size: 9px;
  border-radius: 3px;
  padding: 0 4px;
  background: var(--color-background-soft, rgba(0, 0, 0, 0.04));

  &[data-kind='modified'] {
    color: #d97706;
  }
  &[data-kind='added'] {
    color: #52c41a;
  }
  &[data-kind='deleted'] {
    color: #ff4d4f;
  }
`

const BodySplit = styled.div`
  display: flex;
  flex: 1;
  min-height: 0;
`

const TreeZone = styled.div<{ $hidden?: boolean }>`
  display: flex;
  flex-direction: column;
  width: 38%;
  min-width: 140px;
  min-height: 0;
  /* E37：树移至最右 → 分隔线改落树左侧（内容面与树之间） */
  border-left: 0.5px solid var(--color-border);

  /* 2026-12-07：最大化/全屏时 CSS 藏保挂载（保留展开/选中/滚动位置，退出即回原位）。 */
  ${({ $hidden }) => $hidden && 'display: none;'}
`

const ContentZone = styled.div`
  display: flex;
  flex-direction: column;
  flex: 1;
  min-width: 0;
  min-height: 0;
`

const ZoneLabel = styled.div`
  padding: 4px 10px 2px;
  font-size: 10px;
  letter-spacing: 0.4px;
  text-transform: uppercase;
  color: var(--color-text-3, var(--color-text-2));
  flex-shrink: 0;
`

/** F21-E2（B2 辅）：可折叠区头——ZoneLabel 同款视觉 + 可点击（diff/时间线区）。 */
const CollapseHeader = styled.button`
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 10px 2px;
  font-size: 10px;
  letter-spacing: 0.4px;
  text-transform: uppercase;
  color: var(--color-text-3, var(--color-text-2));
  flex-shrink: 0;
  border: none;
  background: transparent;
  cursor: pointer;
  text-align: left;
  width: 100%;

  &:hover {
    background: var(--color-list-item-hover, rgba(0, 0, 0, 0.04));
  }
`

const CollapseArrow = styled.span<{ $collapsed: boolean }>`
  display: inline-block;
  font-size: 9px;
  transform: rotate(${(props) => (props.$collapsed ? '-90deg' : '0deg')});
  transition: transform 0.12s ease;
`

/** F21 R1-A：编辑器区包装层——终端最大化时 CSS 藏保挂载（见组件内注释；flex:1 承接
 *  原 ContentZone 直接子项布局语义，内部 EditorPaneContainer flex:2 相对本层生效）。 */
const EditorZone = styled.div<{ $hidden: boolean }>`
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;

  ${({ $hidden }) => $hidden && 'display: none;'}
`

/** F21 R1-A：终端区头行——折叠头（flex:1）+ 最大化按钮并排（button 嵌套非法故分立）。
 *  M4-A：$hidden——diff 最大化时整行 display:none（终端区隐藏但保挂载）。 */
const TerminalHeaderRow = styled.div<{ $hidden?: boolean }>`
  display: flex;
  align-items: center;
  gap: 6px;
  padding-right: 10px;
  flex-shrink: 0;

  ${({ $hidden }) => $hidden && 'display: none;'}
`

/** M4-A：diff 区头行——折叠头（flex:1）+ 最大化按钮并排（结构镜像 TerminalHeaderRow）。 */
const DiffHeaderRow = styled.div`
  display: flex;
  align-items: center;
  gap: 6px;
  padding-right: 10px;
  flex-shrink: 0;
`

/** M4-A：diff 折叠头（E2 CollapseHeader 同族视觉 + flex:1 拉伸适配行布局）。 */
const DiffCollapseHeader = styled(CollapseHeader)`
  flex: 1;
  width: auto;
`

/** M4-A：diff 最大化/还原按钮（TerminalMaximizeButton 同族风格）。 */
const DiffMaximizeButton = styled.button`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  background: transparent;
  color: var(--color-text-1);
  padding: 2px 4px;
  cursor: pointer;
  flex-shrink: 0;

  &:hover {
    color: var(--color-primary);
    border-color: var(--color-primary);
  }
`

/** F21 R1-A：终端折叠头（E2 CollapseHeader 同族视觉 + flex:1 拉伸适配行布局）。 */
const TerminalCollapseHeader = styled(CollapseHeader)`
  flex: 1;
  width: auto;
`

/** F21 R1-A：终端帧计数（折叠头内小字——折叠态可窥活性）。 */
const TerminalCount = styled.span`
  font-size: 9px;
  color: var(--color-text-3, var(--color-text-2));
`

/** F21 M4-B2：新建人类终端按钮（TerminalMaximizeButton 同族风格；达上限置灰 + title 说明）。 */
const TerminalNewButton = styled.button`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  background: transparent;
  color: var(--color-text-1);
  padding: 0 5px;
  font-size: 12px;
  line-height: 1;
  height: 20px;
  cursor: pointer;
  flex-shrink: 0;

  &:hover:not(:disabled) {
    color: var(--color-primary);
    border-color: var(--color-primary);
  }

  &:disabled {
    opacity: 0.4;
    cursor: not-allowed;
  }
`

/** F21 R1-A：终端最大化/还原按钮（IdeEditorPane MaximizeButton 同族风格）。 */
const TerminalMaximizeButton = styled.button`
  display: inline-flex;
  align-items: center;
  justify-content: center;
  border: 1px solid var(--color-border);
  border-radius: 4px;
  background: transparent;
  color: var(--color-text-1);
  padding: 2px 4px;
  cursor: pointer;
  flex-shrink: 0;

  &:hover {
    color: var(--color-primary);
    border-color: var(--color-primary);
  }
`

/** fs1：终端全屏/退出按钮（TerminalMaximizeButton 同族风格，紧邻最大化按钮）。 */
const TerminalFullscreenButton = styled(TerminalMaximizeButton)``

/** F21 R1-A：终端折叠体容器——$folded 切 display:none（保挂载藏 UI：MemoTerminal
 *  恒挂载、订阅/数据流不断；flex:1 使最大化/展开态终端区获得剩余空间）。 */
const TerminalFoldBody = styled.div<{ $folded: boolean }>`
  display: flex;
  flex-direction: column;
  flex: 1;
  min-height: 0;

  ${({ $folded }) => $folded && 'display: none;'}
`

const ChipLegend = styled.div`
  display: flex;
  gap: 6px;
  padding: 2px 10px;
  font-size: 10px;
  color: var(--color-primary);
  border-top: 0.5px solid var(--color-border);
  flex-shrink: 0;
  overflow: hidden;
`

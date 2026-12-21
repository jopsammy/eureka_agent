/**
 * IDE 面板派生态单例（S4.5 T14 Batch 3 · 渲染层，设计书 v2/v2.1 E5/E6/E14/E17）。
 *
 * 变更文档：.trae/documents/20260903_模块0_T14Batch3渲染层落地.md。
 *
 * 职责（面板唯一状态源——组件经 useIdePanelStore 消费，非 Redux slice）：
 * - E6 follow 谓词（R8 裁决：选定 > 主线程 > 第一个；activeSessions 按
 *   started_at 升序——裁决-4「[0] = 最早动工者」；E6.4-④ 选定失效回退默认链）；
 * - E6.2 trace/terminal 帧入口（event_id seen-set 去重——E6.3 验收①；
 *   200ms 批合并——E6.3 验收⑥「100 事件/2s 突发 → 批次数上限」）；
 * - E17 gate 状态消费（per-root 独立——E17.1 作用域=root；推送/首拉共用入口）；
 * - E5 jumpToRef（面板未开先开 + reveal nonce 化记录；IPC 副作用归组件 effect）；
 * - E14 roots 管理（多 root 增删/激活）；
 * - E3 pendingRefs（面板 → 输入框 chip 暂存，consumeRefs 消费清空）；
 * - F21 B1 多终端：终端实例分桶（bash called 开桶 / exit 完成不关 / 手动关 /
 *   超限淘汰最旧已完成；每桶 ring 200 / 桶上限 50——原 TERMINAL_MAX=1000 全局尾窗
 *   退役），invocation_id 缺失帧归「未标注」兼容桶；
 *   terminalFrames 降级为跨桶派生兼容视图（r1a/R5/R6 既有断言保护）。
 *   变更档 = .trae/documents/20261006_模块8_多终端标签页与invocation契约.md；
 *   契约 = public/schema/ide_panel/types.schema.json 1.1.0（invocation_id，s0601 MINOR）。
 * - host 注册面（IdePanelDock 常驻注册——home 工作台无 Dock 时
 *   ClickableFilePath 检测 isHostActive()=false 降级原 openPath 行为）。
 *
 * 纯逻辑零 React 组件依赖（React hook 仅 useSyncExternalStore 消费面导出）。
 */
import { useCallback, useRef, useSyncExternalStore } from 'react'

import type {
  IdePanelGateChangeFrame,
  IdePanelHumanTerminalDataEvent,
  IdePanelHumanTerminalExitEvent,
  IdePanelHumanTerminalSpawnResult,
  IdePanelHumanTerminalStreamEvent,
  IdePanelLockReason,
  IdePanelPanelTraceEvent,
  IdePanelSessionDiffResult,
  IdePanelTerminalStreamEvent,
  IdePanelWatcherHealthFrame
} from './types'

import type { DroppedRef } from './refChip'
import { ideActivityProbe, type IdeRevealOrigin } from './activityProbe'
import { isPdfFilePath } from './pdfViewMath'

/** follow 会话（trace/terminal 帧派生——agent 名 + 首见时间）。 */
export interface IdeFollowSession {
  session_id: string
  agent: string
  started_at: string
}

/** E5.2 ChatRefJump（对话流 → 面板跳转载荷）。 */
export interface ChatRefJump {
  path: string
  line?: number
  lineEnd?: number
  source: 'chat_ref' | 'anchor_doc'
  /**
   * A2（2026-12-08）：可选仓库根（absolute 文件/目录路径）。非空时作为相对路径解析的
   * 首选根（优先于 roots/activeRoot）。chat_ref 在 requestJump 时 addRoot 使资源树可定位；
   * WP-A（2026-12-14）：anchor_doc 仅用于解析路径，不得 addRoot/改写 roots，且必须落在当前根内。
   */
  repoRoot?: string
}

/** reveal 状态（nonce 化——同目标重复跳转可区分）。 */
export interface IdeRevealState extends ChatRefJump {
  nonce: number
}

/** 面板文件视图（E2 磁盘真相快照；oversize = >2MB stat-only 无全文）。 */
export interface IdePanelFileView {
  path: string
  content: string
  hash: string
  mtimeMs: number
  size: number
  oversize?: boolean
  /** 2026-12-05 PDF 只读浏览：原文件二进制（base64）。仅 pdf 文件存在；关闭条目即自然清缓存。 */
  pdfBase64?: string
}

/**
 * R13B 案2（2026-10-11，变更档 20261011_模块8_R13B_编辑器陈旧缓存.md）：文件缓存键
 * 不敏感查找（Windows 语义——同一文件的大小写变体视为同一条目）。改前 files 以
 * 进入路径原样为键：reveal（消息区引用 `D:\…` 归一 `D:/…`）与树点击（roots 形态
 * `d:/…`）产生**双键分裂**，同文件两份内容分叉（live 实锤：大写键停留初版、小写
 * 键=中二版）。查找序：精确 → 大小写不敏感（首个命中，保持插入序稳定）。
 */
export function findIdeFileKey(files: Record<string, unknown>, path: string): string | null {
  if (path in files) return path
  const lower = path.toLowerCase()
  for (const key of Object.keys(files)) {
    if (key.toLowerCase() === lower) return key
  }
  return null
}

/** 长会话防膨胀上限（trace 摘要档）。 */
export const TRACE_MAX = 500
/**
 * F21 B1：终端帧配额（多终端分桶——原 TERMINAL_MAX=1000 全局尾窗语义退役，
 * 拆分至 每桶 ring 200 帧 + 桶数上限 50；总量上界 50×200=10k，与聚合器
 * SEEN_SET_MAX=10k 同数量级）。退役登记见变更档 20261006_模块8_多终端标签页与invocation契约.md §2.2。
 */
export const TERMINAL_BUCKET_MAX = 200
export const TERMINAL_BUCKET_LIMIT = 50
/** 未标注兼容桶键段（无 invocation_id 旧帧——同会话并入一桶）。 */
export const TERMINAL_UNLABELED_KEY = '__unlabeled__'
/**
 * F21 M4-B2（2026-10-09）：人类终端哨兵 session_id（human 桶归属——与核 ses_* 命名
 * 空间天然隔离；organize 分区以 source 判别，本哨兵仅作桶字段填充与色标输入）。
 */
export const HUMAN_TERMINAL_SESSION_ID = '__human__'
/** F21 M4-B2：人类终端上限（与主进程 HUMAN_TERMINAL_MAX 同源口径 8——UI 置灰用；
 *  主进程为权威 enforce，UI 为可用性前置）。 */
export const HUMAN_TERMINAL_LIMIT = 8
/** F7 §七：watcher 健康/降级条目上限（低产事件，仅保尾部）。 */
export const WATCHER_HEALTH_MAX = 100
/** E6.2 面板端批合并窗口（与主进程 fs 去重窗同款 200ms）。 */
export const BATCH_WINDOW_MS = 200

/**
 * F21 R11 G-C2（2026-10-10，#7-A2）：会话改动结果缓存条目（sessionId 键控）。
 * 纯 UI 派生态（E2 先例——不入 public 契约）；store 单例跨面板开合存活 ⇒ 面板折叠
 * （IdePanelDock AnimatePresence 卸载）/换文件回来命中即显，不再全价重取。
 * 失效矩阵（与主进程缓存 A3 分层——本层只管「跨开合存活」，新鲜度归主进程 fs 标脏
 * +TTL 60s + 重挂 30s revalidate 兜底；见变更档 §二）。
 */
export interface IdePanelSessionDiffCacheEntry {
  result: IdePanelSessionDiffResult
  fetchedAt: number
}

/** F21 R11 G-C2：渲染层缓存容量上限（会话数；超限最旧淘汰——防长会话跨日膨胀）。 */
export const SESSION_DIFF_CACHE_LIMIT = 16

/**
 * E11（f13 T9-F.1）roots 归一化收口：`\` → `/` + 去尾部分隔符。
 * 单一真相源（session.accessible_paths ↔ roots）双向幂等同步要求 store 内
 * roots 为唯一归一形态——旧实现信任调用方归一化（IdePanel/IdeFileTree 各自
 * replaceAll），收口点上移到 addRoot/removeRoot 内部。
 *
 * E49（f14 SB7+ · OB-50 第 3 次复发残面）：补**盘符缺斜杠归一**——
 * `^([a-zA-Z]):(?!/)` → `$1:/`（`d:sandbox` → `d:/sandbox`）。E11 只覆盖反斜杠/
 * 尾斜杠，畸形盘符形态原样透传 ⇒ findIdeTreeRoot 前缀匹配恒不命中 → 链空 →
 * reveal 静默早退（SA0 实证：watchedRoots 分叉源即 `d:sandbox` 形态）。
 * 语义裁决：Windows `d:foo`「盘相对当前目录」语义在 IDE 面板绝对路径生态
 * （accessible_paths / reveal 目标）中不可用，按笔误解释为盘根。
 */
export function normalizeIdeRootPath(path: string): string {
  return path.replace(/\\/g, '/').replace(/\/+$/, '').replace(/^([a-zA-Z]):(?!\/)/, '$1:/')
}

/**
 * E25（f13 T9-N3）：reveal 入口路径形态归一化（`\` → `/`——仅形态归一，不去尾部分隔符：
 * ref 是文件路径语义，与 normalizeIdeRootPath 的 root 语义分离）。
 * 单点收口 = requestJump：三个 reveal 入口（chat_ref 对话流 ClickableFilePath / 搜索命中
 * IdeSearchBar / trace 条目 IdeTraceTimeline）的唯一汇聚点。E11 先例（roots 收口）已证明
 * 「信任调用方归一化」会随入口形态漂移再次复发——本函数即二次复发（反斜杠形态树不定位）
 * 的修复收口。盘符/段大小写对齐不在本层（roots 形态由 session.accessible_paths 生产者
 * 决定，入口侧无法单侧对齐）——树侧 ideTreeAncestorChain 大小写不敏感匹配兜底。
 * 主进程消费面等价性：Windows Node fs 双分隔符宽容（treeList.ts:8 先例），reveal/readFile
 * 收到正斜杠路径行为不变。
 *
 * E49（f14 SB7+）：同步补盘符缺斜杠归一（`d:sandbox/x` → `d:/sandbox/x`）——与
 * normalizeIdeRootPath 侧对称，目标畸形形态不再依赖 root 侧单侧兜底（双保险）。
 */
export function normalizeIdeRefPath(path: string): string {
  return path.replace(/\\/g, '/').replace(/^([a-zA-Z]):(?!\/)/, '$1:/')
}

/**
 * WP-A（2026-12-14）：目标路径是否位于当前 IDE roots 任一仓内。
 * 归一化 + 去尾斜杠 + 大小写不敏感比较（Windows 语义）；根边界按 `/` 判定防同前缀误命中。
 */
function collapseIdePathForContainment(path: string): string {
  const norm = normalizeIdeRefPath(path)
  const unc = norm.startsWith('//')
  const parts = norm.split('/')
  const out: string[] = []
  const minDepth = unc ? 2 : 1
  for (const part of parts) {
    if (!part || part === '.') continue
    if (part === '..') {
      if (out.length > minDepth) out.pop()
      continue
    }
    out.push(part)
  }
  const prefix = unc ? '//' : norm.startsWith('/') ? '/' : ''
  return `${prefix}${out.join('/')}`
}

/**
 * WP-A（2026-12-14）：目标路径是否位于当前 IDE roots 任一仓内。
 * 归一化（含 `.`/`..` 折叠）+ 去尾斜杠 + 大小写不敏感比较（Windows 语义）；
 * 根边界按 `/` 判定防同前缀误命中。
 */
export function isIdePathWithinRoots(path: string, roots: ReadonlyArray<string>): boolean {
  const normPath = collapseIdePathForContainment(path).replace(/\/+$/, '').toLowerCase()
  if (!normPath) return false
  return roots.some((root) => {
    const normRoot = collapseIdePathForContainment(normalizeIdeRootPath(root)).replace(/\/+$/, '').toLowerCase()
    if (!normRoot) return false
    if (normPath === normRoot) return true
    return normPath.startsWith(`${normRoot}/`)
  })
}

/**
 * 2026-12-07：ref 路径根解析（相对路径 → 绝对路径，收口在 requestJump 归一之前）。
 *
 * 背景：LLM 实测输出**工作区根相对路径**（如 `modules/模块14_崔判官系统/cui_contract.py`、
 * `.trae/documents/x.md`），而 requestJump 此前只做形态归一、不解析相对路径 → reveal 收到
 * 相对路径 → 主进程 stat（cwd=cherry 目录）→ missing。IDE 面板 roots = session.accessible_paths
 * （实测 `["D:\\eureka_agent"]`），故按 roots 将相对路径解析为绝对路径后再归一。
 *
 * 语义（纯函数——无 stat / 存在性判断，分隔符归一交给后续 normalizeIdeRefPath）：
 * - 输入 trim；空串原样返回；
 * - 绝对路径原样返回：盘符形态 `^[a-zA-Z]:[\\/]`、Unix 绝对 `^/`、UNC `^\\\\`；
 * - 相对路径：去掉前导 `./` 或 `.\`；root 选取优先级
 *   ① repoRoot 非空（trim 后）→ normalizeIdeRootPath(repoRoot)（A2 契约，优先于 roots/activeRoot）；
 *   ② activeRoot 非空且 roots 内含 activeRoot 归一后相等 → activeRoot；
 *   ③ roots[0]；无 root → 原样返回（降级不崩）；
 *   否则 `root 去尾分隔符 + '/' + relative`。
 */
export function resolveIdeRefPath(
  path: string,
  roots: string[],
  activeRoot?: string | null,
  repoRoot?: string | null
): string {
  const trimmed = path.trim()
  if (trimmed === '') return path
  // 绝对路径原样返回（盘符 / Unix 绝对 / UNC）——repoRoot 不覆盖绝对路径。
  if (/^[a-zA-Z]:[\\/]/.test(trimmed)) return trimmed
  if (/^\//.test(trimmed)) return trimmed
  if (/^\\\\/.test(trimmed)) return trimmed
  // 相对路径：去前导 ./ 或 .\
  let relative = trimmed
  if (relative.startsWith('./')) relative = relative.slice(2)
  else if (relative.startsWith('.\\')) relative = relative.slice(2)
  // root 选取：repoRoot 优先；否则 activeRoot（须在 roots 内）；否则 roots[0]。
  const trimmedRepoRoot = repoRoot ? repoRoot.trim() : ''
  let root: string | null = null
  if (trimmedRepoRoot !== '') {
    root = normalizeIdeRootPath(trimmedRepoRoot)
  } else {
    const normalizedActive = activeRoot ? normalizeIdeRootPath(activeRoot) : null
    if (activeRoot && normalizedActive !== null && roots.some((r) => normalizeIdeRootPath(r) === normalizedActive)) {
      root = activeRoot
    } else {
      root = roots[0] ?? null
    }
  }
  if (root === null) return trimmed
  const rootTrimmed = root.replace(/[\\/]+$/, '')
  return `${rootTrimmed}/${relative}`
}

export interface IdePanelState {
  open: boolean
  roots: string[]
  activeRoot: string | null
  files: Record<string, IdePanelFileView>
  fileOrder: string[]
  activeFile: string | null
  gate: Record<string, { locked: boolean; reason: IdePanelLockReason | null }>
  traces: IdePanelPanelTraceEvent[]
  terminalFrames: IdePanelTerminalStreamEvent[]
  /** F21 B1：终端实例桶（多终端 tab——terminalFrames 为其跨桶派生兼容视图）。 */
  terminalBuckets: IdeTerminalBucket[]
  /** F21 B1：选定桶键（失效由 resolveActiveTerminalKey 派生回退最新——勿在该字段外重复回退）。 */
  activeTerminalKey: string | null
  /** F21 R10 W3：终端组折叠态显式覆盖（session_id → collapsed；缺省 = 组默认——self/child 展开、other 折叠）。
   *  纯 UI 态不入 public 契约（E2 先例）；store 单例跨面板开合存活 ⇒ 折叠记忆「重开面板保持」。 */
  terminalGroupCollapsed: Record<string, boolean>
  /** F7 §七 降级可见性：watcher 宿主健康/降级事件（时间线显式条目源）。 */
  watcherHealth: IdePanelWatcherHealthFrame[]
  selectedSessionId: string | null
  followSessionId: string | null
  pendingRefs: DroppedRef[]
  reveal: IdeRevealState | null
  /** F21-E1：.md 预览态开关（CP2 定稿默认预览；纯 UI 态不入 public 契约——
   *  store 单例跨面板开合存活 ⇒ 「重开面板保持」语义天然成立）。 */
  markdownPreview: boolean
  /** 2026-12-05 HTML 预览态开关（人类裁决：默认预览；纯 UI 态不入 public 契约——
   *  与 markdownPreview 正交，独立承载 .html/.htm 的预览/源码切换；store 单例跨面板
   *  开合存活 ⇒ 「重开面板保持」）。变更档 20261205_模块8_HTML预览.md。 */
  htmlPreview: boolean
  /** 2026-12-07 Marp 幻灯片预览态开关（默认预览；纯 UI 态不入 public 契约——与
   *  markdownPreview / htmlPreview 正交，独立承载 .marp.md / marp:true 文件的幻灯片/源码
   *  切换；store 单例跨面板开合存活 ⇒ 「重开面板保持」）。变更档 20261207_模块8_Marp预览.md。 */
  marpPreview: boolean
  /** F21-E2：diff 区折叠态（B2 辅——有数据时的二级治理；纯 UI 态不入 public 契约；
   *  默认 false 展开；store 单例跨面板开合存活 ⇒ 折叠记忆「重开面板保持」天然成立）。 */
  diffCollapsed: boolean
  /** F21-E2：时间线区折叠态（语义同 diffCollapsed）。 */
  timelineCollapsed: boolean
  /** F21 R1-A：终端区折叠态（纯 UI 态不入 public 契约，语义同 diffCollapsed——
   *  折叠记忆跨面板开合；与 E2 卸载式折叠不同：终端折叠 = 保挂载藏 UI，
   *  订阅/数据流不断——见 isTerminalFolded 与变更档 20261006_模块8_终端区折叠与最大化.md）。 */
  terminalCollapsed: boolean
  /** F21 R11 G-C2（#7-A2）：会话改动结果缓存（sessionId → {result, fetchedAt}）。
   *  面板折叠/换文件回来的「命中即显」数据面；清单在否展示另由 sessionDiffOpen 承载。 */
  sessionDiffCache: Record<string, IdePanelSessionDiffCacheEntry>
  /** F21 R11 G-C2（#7-A1）：在飞取数会话（loading 态数据源；null=无在飞）。 */
  sessionDiffLoading: string | null
  /** F21 R11 G-C2（#7-A2）：当前展示清单的会话（关闭 × 置 null；≠ 当前 sessionId 时不展示
   *  ——顺带修复 sessionId 切换旧清单残留〔调研 §2.2-3 登记〕）。 */
  sessionDiffOpen: string | null
}

/**
 * E6.1 follow 谓词（设计书 v2.1 R8 裁决原文语义 + E6.4-④ 失效回退）：
 * 有选定且命中 → 选定；否则主线程（agent='main'——聚合器主会话缺省名）；
 * 否则第一个（activeSessions 按 started_at 升序——最早动工者）。
 *
 * F21 R10 W4（人类 #4）：默认链**剔除 filesystem 伪会话**（chokidar 帧源 agent=
 * 'filesystem'，session_id=root 路径——非会话；dev 实证其先入场使默认跟随值显示为
 * 路径「跟随 d:/eureka_ag」，人类观感「这标签是干嘛的」）。显式选定不受影响
 * （命中即用）；无真实会话时兜底回退原序（不空转）。
 */
export function resolveFollowTarget(
  selectedSessionId: string | null,
  activeSessions: IdeFollowSession[]
): IdeFollowSession | null {
  if (selectedSessionId) {
    const hit = activeSessions.find((s) => s.session_id === selectedSessionId)
    if (hit) return hit
    // E6.4-④：选定失效（不在存活集合）→ 回退默认链，不悬挂
  }
  const realSessions = activeSessions.filter((s) => s.agent !== 'filesystem')
  const main = realSessions.find((s) => s.agent === 'main')
  if (main) return main
  // 裁决-4：「第一个」= started_at 升序最早动工者——谓词内排序，不依赖调用方纪律
  const ordered = [...realSessions].sort((a, b) => (a.started_at < b.started_at ? -1 : a.started_at > b.started_at ? 1 : 0))
  if (ordered[0]) return ordered[0]
  // 全为 filesystem 伪会话（无真实活动）→ 保持原兜底语义（不空转）
  const fallback = [...activeSessions].sort((a, b) => (a.started_at < b.started_at ? -1 : a.started_at > b.started_at ? 1 : 0))
  return fallback[0] ?? null
}

/**
 * F21 R1-A：终端折叠体显示判定（折叠记忆 × 最大化优先序的单点收口）。
 * 最大化时折叠体强制显示（maximized 优先于折叠记忆——用户点最大化就是要看终端，
 * 折叠记忆位保持不破坏，还原后折叠记忆自然恢复生效）。纯函数供组件与测试同源消费。
 */
export function isTerminalFolded(collapsed: boolean, maximized: boolean): boolean {
  return collapsed && !maximized
}

/**
 * F21 B1：终端实例桶（多终端调用级 tab 的存储单元——设计 v2 §5.2）。
 * key = 唯一桶键（`${session_id}::${invocation_id}`；未标注 = `…::__unlabeled__`；
 * 同基键完成后重开 = `…::g${seq}` 世代后缀）；base_key = 无世代基键（重开判定）。
 *
 * F21 M4-B2：`source`/`terminal_id` 为**可选新增字段**——缺省 = agent 桶（旧构造/
 * 旧测试零破坏；human 桶 key = `__human__::<terminal_id>`）。
 */
export interface IdeTerminalBucket {
  key: string
  base_key: string
  session_id: string
  agent: string
  invocation_id: string | null
  command: string
  seq: number
  frames: IdePanelTerminalStreamEvent[]
  finished: boolean
  exitCode: number | null
  /** F21 M4-B2：桶来源判别（缺省 'agent'——向后兼容）。 */
  source?: 'agent' | 'human'
  /** F21 M4-B2：human 专有——主进程 PTY id（ht- 前缀；agent 桶缺省）。 */
  terminal_id?: string
}

/** 三态判别（与契约 oneOf 互斥同口径）：无 chunk 且无 exit_code = 开始帧。 */
function isTerminalStartFrame(frame: IdePanelTerminalStreamEvent): boolean {
  return typeof frame.chunk !== 'string' && typeof frame.exit_code !== 'number'
}

/** 桶基键（invocation_id 空值归一为「未标注」——空串违反契约 minLength，同样归未标注）。 */
function terminalBucketBaseKey(frame: IdePanelTerminalStreamEvent): string {
  const inv = typeof frame.invocation_id === 'string' && frame.invocation_id.length > 0 ? frame.invocation_id : null
  return `${frame.session_id}::${inv ?? TERMINAL_UNLABELED_KEY}`
}

function makeTerminalBucket(key: string, baseKey: string, frame: IdePanelTerminalStreamEvent, seq: number): IdeTerminalBucket {
  const invocation = typeof frame.invocation_id === 'string' && frame.invocation_id.length > 0 ? frame.invocation_id : null
  const isExit = typeof frame.exit_code === 'number'
  return {
    key,
    base_key: baseKey,
    session_id: frame.session_id,
    agent: frame.agent,
    invocation_id: invocation,
    command: frame.command,
    seq,
    frames: [frame],
    finished: isExit,
    exitCode: isExit ? (frame.exit_code as number) : null
  }
}

/** 超限淘汰：>TERMINAL_BUCKET_LIMIT 时自最旧（seq 升序）已完成桶淘汰；运行中永不淘汰（全运行中允许超限）。 */
function evictTerminalBuckets(buckets: IdeTerminalBucket[]): IdeTerminalBucket[] {
  if (buckets.length <= TERMINAL_BUCKET_LIMIT) return buckets
  const out = [...buckets]
  while (out.length > TERMINAL_BUCKET_LIMIT) {
    let oldest: number | null = null
    for (let i = 0; i < out.length; i += 1) {
      if (!out[i].finished) continue
      if (oldest === null || out[i].seq < out[oldest].seq) oldest = i
    }
    if (oldest === null) break
    out.splice(oldest, 1)
  }
  return out
}

/**
 * F21 B1 帧路由（纯函数——先红后绿承重逻辑）：
 * - 开始帧：无同基键桶 → 开桶；已有未完成桶 → 追加（命令更新）；已有已完成桶 → 世代新桶；
 * - chunk/exit：追加至同基键最新桶；无桶（孤儿——手动关后尾帧/异常路径）→ 丢弃（不复活）；
 * - 追加时每桶 ring 200 尾窗；exit 帧落 finished/exitCode（不关闭）。
 */
export function routeTerminalFrames(
  buckets: IdeTerminalBucket[],
  frames: IdePanelTerminalStreamEvent[],
  startSeq: number
): { buckets: IdeTerminalBucket[]; nextSeq: number } {
  let list = buckets
  let seq = startSeq
  for (const frame of frames) {
    const baseKey = terminalBucketBaseKey(frame)
    const isStart = isTerminalStartFrame(frame)
    let latest: IdeTerminalBucket | null = null
    for (const b of list) {
      if (b.base_key !== baseKey) continue
      if (latest === null || b.seq > latest.seq) latest = b
    }
    if (!isStart && latest === null) continue // 孤儿帧丢弃
    if (isStart && (latest === null || latest.finished)) {
      seq += 1
      const key = latest === null ? baseKey : `${baseKey}::g${seq}`
      list = evictTerminalBuckets([...list, makeTerminalBucket(key, baseKey, frame, seq)])
      continue
    }
    // 追加（开始帧更新命令；exit 帧落完成态——不关闭）
    const target = latest as IdeTerminalBucket
    const updated: IdeTerminalBucket = {
      ...target,
      command: isStart ? frame.command : target.command,
      frames: [...target.frames, frame].slice(-TERMINAL_BUCKET_MAX),
      finished: target.finished || typeof frame.exit_code === 'number',
      exitCode: typeof frame.exit_code === 'number' ? (frame.exit_code as number) : target.exitCode
    }
    list = list.map((b) => (b === target ? updated : b))
  }
  return { buckets: list, nextSeq: seq }
}

/**
 * F21 M4-B2：human 帧追加（纯函数——红先证承重逻辑）。
 * - data 帧 → 合成 agent 形 chunk 帧（session_id='__human__'/agent='human'/
 *   invocation_id=terminal_id/stream='stdout'）追加桶 frames（ring 200 尾窗）——
 *   `writeTerminalFrame` 渲染管线零改复用（agent 只读面零触碰）；
 * - exit 帧 → 合成 exit 帧 + 桶 finished/exitCode（不自动移除——用户手动关）；
 * - terminal_id 无对应 human 桶（桶已关/reload 后迟到帧）→ 丢弃（不复活）。
 */
export function appendHumanTerminalFrames(
  buckets: IdeTerminalBucket[],
  frames: IdePanelHumanTerminalStreamEvent[]
): IdeTerminalBucket[] {
  let list = buckets
  for (const frame of frames) {
    const target = list.find((b) => b.source === 'human' && b.terminal_id === frame.terminal_id)
    if (!target) continue
    const isExit = 'exit_code' in frame
    const synthesized: IdePanelTerminalStreamEvent = {
      session_id: HUMAN_TERMINAL_SESSION_ID,
      agent: 'human',
      command: target.command,
      invocation_id: frame.terminal_id,
      stream: 'stdout',
      ts: new Date().toISOString(),
      event_id: frame.event_id,
      ...(isExit
        ? { exit_code: (frame as IdePanelHumanTerminalExitEvent).exit_code }
        : { chunk: (frame as IdePanelHumanTerminalDataEvent).data })
    }
    const updated: IdeTerminalBucket = {
      ...target,
      frames: [...target.frames, synthesized].slice(-TERMINAL_BUCKET_MAX),
      finished: target.finished || isExit,
      exitCode: isExit ? (frame as IdePanelHumanTerminalExitEvent).exit_code : target.exitCode
    }
    list = list.map((b) => (b === target ? updated : b))
  }
  return list
}

/**
 * F21 B1：选定桶解析（单点收口——选定存在即用；失效/未选定回退最新（seq 最大）桶；空集 null）。
 * 供组件与测试同源消费（isTerminalFolded 同款收口纪律）。
 *
 * F21 R10 W3（2026-10-08）：第三参 `sessionChain`（可选——本会话链核 id 集）——
 * 回退时**优先链内最新桶**（其他会话终端不得抢占终端体=「泄露」观感修复）；
 * 链内无桶 / 未传链 → 全局最新（旧 2 参调用行为逐字节不变）。显式选定永远优先。
 */
export function resolveActiveTerminalKey(
  activeKey: string | null,
  buckets: IdeTerminalBucket[],
  sessionChain?: readonly string[] | null
): string | null {
  if (buckets.length === 0) return null
  if (activeKey !== null && buckets.some((b) => b.key === activeKey)) return activeKey
  if (sessionChain && sessionChain.length > 0) {
    const chain = new Set(sessionChain)
    const inChain = buckets.filter((b) => chain.has(b.session_id))
    if (inChain.length > 0) return inChain.reduce((a, b) => (b.seq > a.seq ? b : a)).key
  }
  return buckets.reduce((a, b) => (b.seq > a.seq ? b : a)).key
}

/** F21 B1：按会话分组（首见序 = 桶 seq 序；组内桶保 seq 序）——tab 分组呈现派生。 */
export function groupTerminalBucketsBySession(
  buckets: IdeTerminalBucket[]
): Array<{ session_id: string; agent: string; buckets: IdeTerminalBucket[] }> {
  const groups = new Map<string, { session_id: string; agent: string; buckets: IdeTerminalBucket[] }>()
  for (const b of buckets) {
    let g = groups.get(b.session_id)
    if (!g) {
      g = { session_id: b.session_id, agent: b.agent, buckets: [] }
      groups.set(b.session_id, g)
    }
    g.buckets.push(b)
  }
  return [...groups.values()]
}

/**
 * F21 R10 W3（2026-10-08，F21 五轮不通过 #2 修复）：终端会话归属 scope——
 * 宿主注入（module8 与 cherry 解耦）：本会话根核 id + 子会话链（BFS 序，父先于孙）。
 * 判定事实源：cherry sessions 表 `agent_session_id`（根/子核 id）与
 * `parent_session_id` 链（渲染层 `useChildSessions` 全子树）；模块8 只消费结构。
 */
export interface IdeTerminalScopeChild {
  /** 子会话核 id（sessions.agent_session_id）。 */
  session_id: string
  /** 子会话显示名（sessions.name）。 */
  name: string
  /** 来源（delegation/governance/...——呈现分组语义可用，可空）。 */
  source?: string | null
}

export interface IdeTerminalScope {
  /** 本会话（IDE 面板绑定会话）核 id——可能暂缺（未落库/旧宿主）。 */
  root_session_id: string | null
  /** 本会话显示名（sessions.name——self 组标签）。 */
  root_name: string
  /** 子会话链（BFS 序 = useChildSessions 返回序；过滤空核 id）。 */
  children: IdeTerminalScopeChild[]
}

/**
 * F21 R10 W3：从宿主会话对象 + 子会话链构建终端归属 scope（纯函数——红先证承重面）。
 * - 根：session.agent_session_id（agent_session_id 已由 cherry AgentSessionEntitySchema
 *   透传；旧宿主/无核 id 时 null）；
 * - 子链：childSessions[].agent_session_id 非空者收录（保持 BFS 序）；
 * - 无可归属信息（根缺 + 子链空）→ null（组件降级原平铺行为，零回归）。
 */
export function buildTerminalScope(
  session: { agent_session_id?: unknown; name?: unknown } | null | undefined,
  childSessions:
    | ReadonlyArray<{ name?: unknown; agent_session_id?: unknown; source?: unknown }>
    | null
    | undefined
): IdeTerminalScope | null {
  const sessionObj = session ?? null
  const rootId =
    sessionObj && typeof sessionObj.agent_session_id === 'string' && sessionObj.agent_session_id.length > 0
      ? sessionObj.agent_session_id
      : null
  const rootName = sessionObj && typeof sessionObj.name === 'string' ? sessionObj.name : ''
  const children: IdeTerminalScopeChild[] = []
  for (const c of childSessions ?? []) {
    if (!c) continue
    const sid = typeof c.agent_session_id === 'string' ? c.agent_session_id : ''
    if (!sid) continue
    children.push({
      session_id: sid,
      name: typeof c.name === 'string' ? c.name : '',
      source: typeof c.source === 'string' ? c.source : null
    })
  }
  if (!rootId && children.length === 0) return null
  return { root_session_id: rootId, root_name: rootName, children }
}

/** F21 R10 W3：归属分区色板（8 色循环；session_id 稳定哈希取色——跨断面同会话恒同色）。 */
export const IDE_TERMINAL_SESSION_COLORS: readonly string[] = [
  '#1677ff',
  '#52c41a',
  '#faad14',
  '#eb2f96',
  '#722ed1',
  '#13c2c2',
  '#fa541c',
  '#2f54eb'
]

/** F21 R10 W3：会话归属色标（djb2 变体——纯函数、确定性；解码面只作视觉区分不作语义）。 */
export function sessionColor(sessionId: string): string {
  let hash = 5381
  for (let i = 0; i < sessionId.length; i += 1) {
    hash = ((hash << 5) + hash + sessionId.charCodeAt(i)) >>> 0
  }
  return IDE_TERMINAL_SESSION_COLORS[hash % IDE_TERMINAL_SESSION_COLORS.length]
}

/** F21 R10 W3：归属分区的组视图（呈现层消费——分区/排序/色标/折叠默认的单点收口）。
 *  F21 M4-B2：+kind='human'（人类终端专用组——置顶/默认展开，见 organizeTerminalBuckets）。 */
export type IdeTerminalGroupKind = 'self' | 'child' | 'other' | 'unknown' | 'human'

export interface IdeTerminalGroupView {
  session_id: string
  kind: IdeTerminalGroupKind
  /** 组标签（self=会话名 / child=子会话名 / other=agent 名；缺省回落短 id）。 */
  label: string
  /** 归属色标（sessionColor——稳定哈希）。 */
  color: string
  buckets: IdeTerminalBucket[]
  /** 组内最新桶 seq（活跃度排序键）。 */
  latestSeq: number
  /** 默认折叠态（self/child=false；other=true；unknown=false）——显式覆盖优先。 */
  defaultCollapsed: boolean
}

export interface IdeTerminalOrganizedView {
  hasScope: boolean
  /** F21 M4-B2：人类终端组（source='human' 桶；恒置顶 + 默认展开；无 human 桶 → null）。 */
  human: IdeTerminalGroupView | null
  /** 无 scope 的降级平铺（首见序；kind='unknown'；默认展开）——B1 既有行为（不含 human 桶）。 */
  flat: IdeTerminalGroupView[]
  /** 本会话链分区：根在前（如在场）→ 子链 BFS 序（仅含有桶者）。 */
  self: IdeTerminalGroupView[]
  /** 其他会话分区：活跃度降序（latestSeq desc）。 */
  others: IdeTerminalGroupView[]
}

function makeGroupView(
  sessionId: string,
  kind: IdeTerminalGroupKind,
  label: string,
  buckets: IdeTerminalBucket[]
): IdeTerminalGroupView {
  return {
    session_id: sessionId,
    kind,
    label: label || sessionId.slice(0, 10),
    color: sessionColor(sessionId),
    buckets,
    latestSeq: buckets.reduce((max, b) => (b.seq > max ? b.seq : max), -1),
    defaultCollapsed: kind === 'other'
  }
}

/**
 * F21 R10 W3：终端桶归属分区（纯函数——红先证承重逻辑）。
 * 规则（人类反馈 2026-10-08 口径）：
 * - scope=null → flat 平铺（首见序、unknown、默认展开——旧行为逐字节等价）；
 * - scope 在场 → self 分区 = 根组（在场时恒列首位，即便首见更晚）+ 子链 BFS 序组；
 *   others 分区 = 其余会话组（活跃度降序 = latestSeq desc）；组标签/色标/折叠默认同组视图。
 *
 * F21 M4-B2（2026-10-09）：human 桶（source='human'）从 agent 分组集合中分离，产出一个
 * 固定组（kind='human'、label「人终端」、**置顶 + 默认展开**）——scope 有/无两形态均置顶；
 * agent 侧分组逻辑零变更（human 不混入 self/other/flat）。
 */
export function organizeTerminalBuckets(
  buckets: IdeTerminalBucket[],
  scope: IdeTerminalScope | null
): IdeTerminalOrganizedView {
  const humanBuckets = buckets.filter((b) => b.source === 'human')
  const agentBuckets = buckets.filter((b) => b.source !== 'human')
  const human = humanBuckets.length > 0 ? makeGroupView(HUMAN_TERMINAL_SESSION_ID, 'human', '人终端', humanBuckets) : null
  const bySession = groupTerminalBucketsBySession(agentBuckets)
  if (!scope) {
    return {
      hasScope: false,
      human,
      flat: bySession.map((g) => makeGroupView(g.session_id, 'unknown', g.agent, g.buckets)),
      self: [],
      others: []
    }
  }
  const groupMap = new Map(bySession.map((g) => [g.session_id, g]))
  const self: IdeTerminalGroupView[] = []
  const taken = new Set<string>()
  const root = scope.root_session_id ? groupMap.get(scope.root_session_id) : undefined
  if (root) {
    self.push(makeGroupView(root.session_id, 'self', scope.root_name || root.agent, root.buckets))
    taken.add(root.session_id)
  }
  for (const child of scope.children) {
    if (taken.has(child.session_id)) continue
    const g = groupMap.get(child.session_id)
    if (!g) continue
    self.push(makeGroupView(g.session_id, 'child', child.name || g.agent, g.buckets))
    taken.add(child.session_id)
  }
  const others = bySession
    .filter((g) => !taken.has(g.session_id))
    .map((g) => makeGroupView(g.session_id, 'other', g.agent, g.buckets))
    .sort((a, b) => b.latestSeq - a.latestSeq)
  return { hasScope: true, human, flat: [], self, others }
}

interface SessionLikeEvent {
  session_id: string
  agent: string
  ts: string
}

class IdePanelStore {
  private listeners = new Set<() => void>()
  private state: IdePanelState = {
    open: false,
    roots: [],
    activeRoot: null,
    files: {},
    fileOrder: [],
    activeFile: null,
    gate: {},
    traces: [],
    terminalFrames: [],
    terminalBuckets: [],
    activeTerminalKey: null,
    terminalGroupCollapsed: {},
    watcherHealth: [],
    selectedSessionId: null,
    followSessionId: null,
    pendingRefs: [],
    reveal: null,
      markdownPreview: true,
      htmlPreview: true,
      marpPreview: true,
      diffCollapsed: false,
      timelineCollapsed: false,
      terminalCollapsed: false,
      sessionDiffCache: {},
      sessionDiffLoading: null,
      sessionDiffOpen: null
  }

  /** event_id seen-set（入口去重——E6.3 验收①；超限最旧淘汰）。 */
  private seenTrace = new Set<string>()
  private seenTerminal = new Set<string>()
  /** F21 B1：桶开桶序号（单调递增——淘汰序与世代键源）。 */
  private bucketSeq = 0
  /** F21 M4-B2：human 桶开桶序号（「人终端 N」命令名——独立于 agent 桶 seq）。 */
  private humanSeq = 0
  /** 会话首见登记（Map 保持插入序 = started_at 升序的 first-seen 代理）。 */
  private sessionsFirst = new Map<string, IdeFollowSession>()
  private pendingTrace: IdePanelPanelTraceEvent[] = []
  private pendingTerminal: IdePanelTerminalStreamEvent[] = []
  /** F21 M4-B2：human 帧小批（与 agent 路由分道——200ms 批窗复用）。 */
  private pendingHumanTerminal: IdePanelHumanTerminalStreamEvent[] = []
  private batchTimer: ReturnType<typeof setTimeout> | null = null
  private hostCount = 0

  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener)
    return () => this.listeners.delete(listener)
  }

  getState = (): IdePanelState => this.state

  private emit(): void {
    for (const listener of this.listeners) listener()
  }

  private setState(patch: Partial<IdePanelState>): void {
    this.state = { ...this.state, ...patch }
    this.emit()
  }

  // ---- E14 多 root ----

  addRoot(root: string): void {
    const normalized = normalizeIdeRootPath(root)
    if (!normalized || this.state.roots.includes(normalized)) return
    this.setState({ roots: [...this.state.roots, normalized], activeRoot: this.state.activeRoot ?? normalized })
  }

  /**
   * WP-A（2026-12-14）：整组重建 roots（会话级工程仓跟随当前活动会话——切会话不残留旧根）。
   * 归一化 + 去重保序；activeRoot 仍在新集合内则保留，否则回退首根；集合无变化时不 emit。
   */
  setRoots(roots: string[]): void {
    const normalized: string[] = []
    for (const root of roots) {
      const next = normalizeIdeRootPath(root ?? '')
      if (!next || normalized.includes(next)) continue
      normalized.push(next)
    }
    const current = this.state.roots
    if (normalized.length === current.length && normalized.every((root, index) => root === current[index])) return
    const activeRoot =
      this.state.activeRoot && normalized.includes(this.state.activeRoot)
        ? this.state.activeRoot
        : (normalized[0] ?? null)
    this.setState({ roots: normalized, activeRoot })
  }

  removeRoot(root: string): void {
    const normalized = normalizeIdeRootPath(root)
    const roots = this.state.roots.filter((r) => r !== normalized)
    this.setState({ roots, activeRoot: this.state.activeRoot === normalized ? (roots[0] ?? null) : this.state.activeRoot })
  }

  setActiveRoot(root: string): void {
    if (!this.state.roots.includes(root)) return
    this.setState({ activeRoot: root })
  }

  // ---- E17 gate（推送帧与首拉共用入口；per-root 独立） ----

  onGateChange(frame: IdePanelGateChangeFrame): void {
    this.setGate(frame.root, { locked: frame.locked, reason: frame.reason })
  }

  setGate(root: string, gate: { locked: boolean; reason: IdePanelLockReason | null }): void {
    this.setState({ gate: { ...this.state.gate, [root]: gate } })
  }

  // ---- E6 trace / terminal 帧入口 ----

  private noteSession(event: SessionLikeEvent): void {
    if (event.session_id && !this.sessionsFirst.has(event.session_id)) {
      this.sessionsFirst.set(event.session_id, {
        session_id: event.session_id,
        agent: event.agent,
        started_at: event.ts
      })
    }
  }

  addTraceEvent(event: IdePanelPanelTraceEvent): void {
    if (this.seenTrace.has(event.event_id)) return
    this.seenTrace.add(event.event_id)
    if (this.seenTrace.size > TRACE_MAX * 2) {
      const oldest = this.seenTrace.values().next().value
      if (oldest !== undefined) this.seenTrace.delete(oldest)
    }
    this.noteSession(event)
    this.pendingTrace.push(event)
    this.scheduleBatch()
  }

  /**
   * F7 §七 降级可见性：watcher 宿主健康/降级事件入态。
   *
   * 与 trace/terminal 的 200ms 批合并**刻意分叉**——降级可见性的价值在「即时不静默」
   * （spec §七：显式条目，不是死寂），批窗延迟与可见性目标相悖，故直通 setState。
   */
  addWatcherHealth(frame: IdePanelWatcherHealthFrame): void {
    this.setState({ watcherHealth: [...this.state.watcherHealth, frame].slice(-WATCHER_HEALTH_MAX) })
  }

  addTerminalFrame(event: IdePanelTerminalStreamEvent): void {
    if (this.seenTerminal.has(event.event_id)) return
    this.seenTerminal.add(event.event_id)
    if (this.seenTerminal.size > TERMINAL_BUCKET_LIMIT * TERMINAL_BUCKET_MAX) {
      const oldest = this.seenTerminal.values().next().value
      if (oldest !== undefined) this.seenTerminal.delete(oldest)
    }
    this.noteSession(event)
    this.pendingTerminal.push(event)
    this.scheduleBatch()
  }

  /**
   * F21 M4-B2：建 human 桶（spawn 成功后调用）——置 active + 终端区折叠自动展开
   * （用户点了 + 就是要看终端；折叠记忆位被清除为展开态）。frames 空起步，
   * 输出经 addHumanTerminalEvent 批窗写入（首帧竞速 v1：spawn 响应毫秒级先于
   * PS 提示符 ~300-500ms 到达，实际丢帧窗口极小——登记）。
   */
  addHumanTerminal(spawn: IdePanelHumanTerminalSpawnResult): void {
    if (this.state.terminalBuckets.some((b) => b.source === 'human' && b.terminal_id === spawn.terminal_id)) {
      return
    }
    this.humanSeq += 1
    this.bucketSeq += 1
    const key = `${HUMAN_TERMINAL_SESSION_ID}::${spawn.terminal_id}`
    const bucket: IdeTerminalBucket = {
      key,
      base_key: key,
      session_id: HUMAN_TERMINAL_SESSION_ID,
      agent: 'human',
      invocation_id: spawn.terminal_id,
      command: `人终端 ${this.humanSeq}`,
      seq: this.bucketSeq,
      frames: [],
      finished: false,
      exitCode: null,
      source: 'human',
      terminal_id: spawn.terminal_id
    }
    this.setState({
      terminalBuckets: [...this.state.terminalBuckets, bucket],
      activeTerminalKey: key,
      terminalCollapsed: false
    })
  }

  /**
   * F21 M4-B2：human 帧入口（订阅回调直接调用）——event_id 去重（复用 seenTerminal
   * 集——event_id 空间与 agent 帧天然隔离），200ms 批窗与 agent 同窗但分道处理
   * （appendHumanTerminalFrames 纯函数）。
   */
  addHumanTerminalEvent(event: IdePanelHumanTerminalStreamEvent): void {
    if (this.seenTerminal.has(event.event_id)) return
    this.seenTerminal.add(event.event_id)
    if (this.seenTerminal.size > TERMINAL_BUCKET_LIMIT * TERMINAL_BUCKET_MAX) {
      const oldest = this.seenTerminal.values().next().value
      if (oldest !== undefined) this.seenTerminal.delete(oldest)
    }
    this.pendingHumanTerminal.push(event)
    this.scheduleBatch()
  }

  private scheduleBatch(): void {
    if (this.batchTimer) return
    this.batchTimer = setTimeout(() => this.flushBatch(), BATCH_WINDOW_MS)
  }

  /** 批 flush（E6.3 验收⑥：同窗事件合并为一次 state 通知；上限截断保尾部）。
   *  F21 B1：终端帧经分桶路由（routeTerminalFrames）+ 淘汰；terminalFrames 为跨桶派生兼容视图。
   *  F21 M4-B2：human 帧分道（appendHumanTerminalFrames——agent 路由零混流），同窗合并派生重算。 */
  private flushBatch(): void {
    this.batchTimer = null
    const pendingTrace = this.pendingTrace
    const pendingTerminal = this.pendingTerminal
    const pendingHumanTerminal = this.pendingHumanTerminal
    this.pendingTrace = []
    this.pendingTerminal = []
    this.pendingHumanTerminal = []
    const traces = [...this.state.traces, ...pendingTrace].slice(-TRACE_MAX)
    let terminalBuckets = this.state.terminalBuckets
    let terminalFrames = this.state.terminalFrames
    let activeTerminalKey = this.state.activeTerminalKey
    let bucketsChanged = false
    if (pendingTerminal.length > 0) {
      const routed = routeTerminalFrames(terminalBuckets, pendingTerminal, this.bucketSeq)
      terminalBuckets = routed.buckets
      this.bucketSeq = routed.nextSeq
      bucketsChanged = true
    }
    if (pendingHumanTerminal.length > 0) {
      terminalBuckets = appendHumanTerminalFrames(terminalBuckets, pendingHumanTerminal)
      bucketsChanged = true
    }
    if (bucketsChanged) {
      terminalFrames = terminalBuckets.flatMap((b) => b.frames)
      if (activeTerminalKey !== null && !terminalBuckets.some((b) => b.key === activeTerminalKey)) {
        activeTerminalKey = null
      }
    }
    const activeSessions = [...this.sessionsFirst.values()]
    const follow = resolveFollowTarget(this.state.selectedSessionId, activeSessions)
    this.setState({ traces, terminalFrames, terminalBuckets, activeTerminalKey, followSessionId: follow?.session_id ?? null })
  }

  /** 人类切换选定（E6.1：切换即切换跟随——立即重算，不等批窗）。 */
  setFollowSelection(sessionId: string | null): void {
    this.setState({ selectedSessionId: sessionId })
    const activeSessions = [...this.sessionsFirst.values()]
    const follow = resolveFollowTarget(sessionId, activeSessions)
    this.setState({ followSessionId: follow?.session_id ?? null })
  }

  /** 派生会话清单（started_at 升序 = 首见序）。 */
  getActiveSessions(): IdeFollowSession[] {
    return [...this.sessionsFirst.values()]
  }

  // ---- E5 跳转 ----

  requestJump(ref: ChatRefJump, origin?: IdeRevealOrigin): void {
    const nonce = (this.state.reveal?.nonce ?? 0) + 1
    // A2（2026-12-08）：chat_ref 的 ref.repoRoot 非空 → 先 addRoot 使资源树可定位该根
    // （归一/去重由 addRoot 收口）；随后按 repoRoot 优先解析（resolveIdeRefPath 第 4 参）。
    // WP-A（2026-12-14）：anchor_doc 不得 addRoot / 改写 roots / 回写会话——
    // repoRoot 仅用于相对路径解析，且解析目标必须落在当前 roots 内，否则抛错给调用方。
    const isAnchorDoc = ref.source === 'anchor_doc'
    if (!isAnchorDoc && ref.repoRoot && ref.repoRoot.trim() !== '') {
      this.addRoot(ref.repoRoot)
    }
    // 2026-12-07：先把相对路径按 roots 解析为绝对路径（LLM 实测输出工作区根相对路径——
    // 直接 reveal 相对路径 → 主进程 stat（cwd=cherry 目录）→ missing）。绝对路径透传。
    const resolved = resolveIdeRefPath(ref.path, this.state.roots, this.state.activeRoot, ref.repoRoot)
    // E25：入口归一化收口——树侧 key 生态（treeList `/` 拼接 + 前缀匹配）唯一消费形态。
    // 改前原样透传 ref.path：对话流入口（agent 工具输出反斜杠形态）直达
    // ideTreeAncestorChain 前斜杠严格匹配 → 链空 → 树不定位/不展开/无高亮（二次复发主根因）。
    const normalized = normalizeIdeRefPath(resolved)
    if (isAnchorDoc && !isIdePathWithinRoots(normalized, this.state.roots)) {
      throw new Error(`anchor_doc 跳转目标不在当前工程仓根内：${normalized}`)
    }
    // R13B 案2：已打开文件**键形态对齐**（大小写变体收敛）——点消息区文件引用不得与
    // 缓存键分裂（改前 `D:/` 请求与 `d:/` 缓存并存 → 同一文件两份内容分叉）；
    // 未打开文件保持归一形态（原语义——树侧大小写不敏感匹配兜底 E25 不变）。
    const existing = findIdeFileKey(this.state.files, normalized)
    const path = existing ?? normalized
    this.setState({
      open: true,
      reveal: { path, line: ref.line, lineEnd: ref.lineEnd, source: ref.source, nonce }
    })
    // P0-B（T9-N6b）：活动面埋点——reveal 请求累计 + 末次来源/路径末段（#9 脱敏）。
    // origin = 调用入口显式声明（search/trace 由容器注入；缺省回落契约级 ref.source）。
    ideActivityProbe.noteReveal(origin ?? ref.source, ref.path)
  }

  // ---- E3 chip 暂存 ----

  publishRef(ref: DroppedRef): void {
    this.setState({ pendingRefs: [...this.state.pendingRefs, ref] })
  }

  consumeRefs(): DroppedRef[] {
    const refs = this.state.pendingRefs
    if (refs.length > 0) this.setState({ pendingRefs: [] })
    return refs
  }

  // ---- Dock / host ----

  setOpen(open: boolean): void {
    this.setState({ open })
  }

  /** Dock 常驻注册（挂载计数——agents 工作台 Dock 在场即注册，折叠不卸载）。 */
  registerHost = (): (() => void) => {
    this.hostCount += 1
    return () => {
      this.hostCount -= 1
    }
  }

  isHostActive = (): boolean => this.hostCount > 0

  // ---- 文件视图 ----

  openFile(view: IdePanelFileView): void {
    // P0-B（T9-N6b）：editorOpenCount = 编辑器打开次数——仅新文件路径计一次；
    // 同路径内容刷写（E6 流式档上屏 / 保存回写）不重复计（打开次数语义，非变更次数）。
    // R13B 案2：大小写变体视为同一文件（不重复计数）+ 键合并（见下方收口）。
    const lower = view.path.toLowerCase()
    const existing = findIdeFileKey(this.state.files, view.path)
    if (existing === null) ideActivityProbe.noteEditorOpen()
    // R13B 案2：变体键收敛为单键（保留首个已存在键形态——插入序稳定；其余变体
    // 键丢弃，防同文件两份内容分叉——改前 `D:/` 与 `d:/` 双键 live 实锤）。
    const key = existing ?? view.path
    const files: Record<string, IdePanelFileView> = {}
    for (const [k, v] of Object.entries(this.state.files)) {
      if (k.toLowerCase() === lower) continue
      files[k] = v
    }
    files[key] = { ...view, path: key }
    const fileOrder = [...this.state.fileOrder.filter((p) => p.toLowerCase() !== lower), key]
    this.setState({ files, fileOrder, activeFile: key })
  }

  closeFile(path: string): void {
    // R13B 案2：关闭以键收口（大小写变体等价命中）。
    const key = findIdeFileKey(this.state.files, path)
    if (key === null) return
    const files = { ...this.state.files }
    delete files[key]
    const fileOrder = this.state.fileOrder.filter((p) => p !== key)
    const activeFile = this.state.activeFile === key ? (fileOrder[fileOrder.length - 1] ?? null) : this.state.activeFile
    this.setState({ files, fileOrder, activeFile })
  }

  setActiveFile(path: string): void {
    // R13B 案2：激活以键收口（大小写变体等价命中——activeFile 恒为已存在键形态）。
    const key = findIdeFileKey(this.state.files, path)
    if (key === null) return
    this.setState({ activeFile: key })
  }

  /**
   * 2026-12-05 资源树重命名现有条目：路径级重写（files 键 / fileOrder / activeFile /
   * dirty 缓冲键）。
   *
   * - 命中判据（Windows 大小写不敏感，仿 findIdeFileKey）：键 === oldPath 或位于
   *   `oldPath/` 前缀下（目录重命名时其后代全部随迁）；
   * - files 键重写并把 value.path 同步为新键（打开中文件重命名后仍可保存到新路径）；
   * - dirtySavers 键迁移（未保存编辑缓冲不得因重命名丢失——E7.2 saveAllDirty 语义）；
   * - 未命中任何键 = no-op（仍触发一次 setState 无副作用）。
   */
  renameTreePath(oldPath: string, newPath: string): void {
    const oldLower = oldPath.toLowerCase()
    const oldPrefix = `${oldLower}/`
    const matches = (p: string): boolean => {
      const lower = p.toLowerCase()
      return lower === oldLower || lower.startsWith(oldPrefix)
    }
    const rewrite = (p: string): string => {
      const lower = p.toLowerCase()
      if (lower === oldLower) return newPath
      if (lower.startsWith(oldPrefix)) return `${newPath}${p.slice(oldPath.length)}`
      return p
    }

    const files: Record<string, IdePanelFileView> = {}
    for (const [k, v] of Object.entries(this.state.files)) {
      const nk = matches(k) ? rewrite(k) : k
      files[nk] = nk === k ? v : { ...v, path: nk }
    }
    const fileOrder = this.state.fileOrder.map((p) => (matches(p) ? rewrite(p) : p))
    const activeFile = this.state.activeFile && matches(this.state.activeFile) ? rewrite(this.state.activeFile) : this.state.activeFile

    // dirty 缓冲键迁移（先收集再改——避免遍历期删/增 Map）。
    const moved: Array<[string, () => Promise<boolean>]> = []
    for (const [k, saver] of [...dirtySavers]) {
      if (matches(k)) {
        dirtySavers.delete(k)
        moved.push([rewrite(k), saver])
      }
    }
    for (const [k, saver] of moved) dirtySavers.set(k, saver)

    this.setState({ files, fileOrder, activeFile })
  }

  /**
   * F21 R14 Lane B（热点⑤，2026-10-11，变更档 20261011_模块8_R14B_IDE卡顿性能.md）：
   * 点击乐观选中——树点击**即时**置 activeFile（不等 IPC 回执），内容经
   * `handleOpenFile → openFile` 同键后到补齐。
   *
   * 与 `setActiveFile` 的严格语义（仅已存在键——activeFile 恒为已存在键形态）**刻意分离**：
   * 本方法允许「尚未打开」路径占位（activeFile 可短暂指向 files 外键 ⇒ IdePanel 派生
   * file=null → 空态 ~5ms 直至内容到达；不放开 setActiveFile 的不变式，避免影响
   * reveal 等既有路径）。键收口：已存在（大小写不敏感）键优先，否则以原样路径占位——
   * 内容到达时 openFile 的键合并保证与占位键一致（同键无跳变）。
   */
  optimisticActivateFile(path: string): void {
    const key = findIdeFileKey(this.state.files, path) ?? path
    if (this.state.activeFile === key) return
    this.setState({ activeFile: key })
  }

  /**
   * R13B 案2（2026-10-11）：fs 事件内容刷新——更新**任意已打开文件**的缓存视图
   * （改前 IdePanel onFsEvent 仅认 activeFile：已打开但非 active 的文件被外部改写时
   * 内容帧被丢弃，再点开回放「改动前画面」——F21 R13 案2 根因之一）。
   * 语义边界：不改 activeFile/fileOrder；oversize / 未打开路径 no-op（不误建缓存）；
   * 内容与 hash 均未变时跳发（防无谓渲染）。mtimeMs/size 不更新——fs 帧契约无此
   * 字段（不伪造 stat；打开路径的磁盘核对会带回真值）。
   */
  refreshFileContent(path: string, content: string, hash?: string): void {
    const key = findIdeFileKey(this.state.files, path)
    if (key === null) return
    const view = this.state.files[key]
    if (view.oversize) return
    // 2026-12-05 PDF：fs 内容帧不得注入文本（pdf 走二进制；后台刷新由 IdePanel.refreshOpenPdf
    // 经 refreshPdfContent 承担——不改 activeFile，见 fs-event 订阅的 pdf 分支）。此处无副作用。
    if (isPdfFilePath(view.path)) return
    const nextHash = hash ?? view.hash
    if (view.content === content && view.hash === nextHash) return
    this.setState({ files: { ...this.state.files, [key]: { ...view, content, hash: nextHash } } })
  }

  /**
   * 2026-12-05 PDF 后台刷新（GN-004 SOFT-1 修复）：已打开 PDF 被外部改动时，fs 帧走
   * 此方法**原地更新缓存**，**不改变 activeFile、不重排 fileOrder**（仿 refreshFileContent
   * 的后台语义）——避免后台刷新把视图切到被改动的非活动 PDF。用户主动点击打开仍走
   * openFile（activate 语义）。
   * - 未打开路径 no-op（不误建缓存）；
   * - pdfBase64 + hash 均未变时跳发（防无谓渲染）。
   */
  refreshPdfContent(
    path: string,
    patch: { pdfBase64: string; hash: string; mtimeMs: number; size: number }
  ): void {
    const key = findIdeFileKey(this.state.files, path)
    if (key === null) return
    const view = this.state.files[key]
    if (view.pdfBase64 === patch.pdfBase64 && view.hash === patch.hash) return
    this.setState({
      files: {
        ...this.state.files,
        [key]: {
          ...view,
          pdfBase64: patch.pdfBase64,
          hash: patch.hash,
          mtimeMs: patch.mtimeMs,
          size: patch.size
        }
      }
    })
  }

  /** F21-E1：预览/原始态切换（纯 UI 态——见 IdePanelState.markdownPreview 注释）。 */
  setMarkdownPreview(open: boolean): void {
    this.setState({ markdownPreview: open })
  }

  /** 2026-12-05：HTML 预览/原始态切换（纯 UI 态——见 IdePanelState.htmlPreview 注释）。 */
  setHtmlPreview(open: boolean): void {
    this.setState({ htmlPreview: open })
  }

  /** 2026-12-07：Marp 幻灯片预览/源码态切换（纯 UI 态——见 IdePanelState.marpPreview 注释）。 */
  setMarpPreview(open: boolean): void {
    this.setState({ marpPreview: open })
  }

  /** F21-E2：diff 区折叠切换（纯 UI 态——见 IdePanelState.diffCollapsed 注释）。 */
  setDiffCollapsed(collapsed: boolean): void {
    this.setState({ diffCollapsed: collapsed })
  }

  /** F21-E2：时间线区折叠切换（纯 UI 态——见 IdePanelState.timelineCollapsed 注释）。 */
  setTimelineCollapsed(collapsed: boolean): void {
    this.setState({ timelineCollapsed: collapsed })
  }

  /** F21 R1-A：终端区折叠切换（纯 UI 态——见 IdePanelState.terminalCollapsed 注释）。 */
  setTerminalCollapsed(collapsed: boolean): void {
    this.setState({ terminalCollapsed: collapsed })
  }

  // ---- F21 R11 G-C2（#7-A1/A2）：会话改动缓存 / loading / 展示态 ----

  /** 缓存写入（超限最旧淘汰——fetchedAt 升序逐条）。 */
  setSessionDiff(sessionId: string, result: IdePanelSessionDiffResult): void {
    const sessionDiffCache = { ...this.state.sessionDiffCache, [sessionId]: { result, fetchedAt: Date.now() } }
    while (Object.keys(sessionDiffCache).length > SESSION_DIFF_CACHE_LIMIT) {
      let oldest: string | null = null
      let oldestAt = Infinity
      for (const [sid, entry] of Object.entries(sessionDiffCache)) {
        if (entry.fetchedAt < oldestAt) {
          oldest = sid
          oldestAt = entry.fetchedAt
        }
      }
      if (oldest === null) break
      delete sessionDiffCache[oldest]
    }
    this.setState({ sessionDiffCache })
  }

  /** 在飞标记（null=清空；IdePanel finally 清零与防重入共用）。 */
  setSessionDiffLoading(sessionId: string | null): void {
    this.setState({ sessionDiffLoading: sessionId })
  }

  /** 清单展示态（点击开 / × 关——跨开合记忆「回来看见上次清单」）。 */
  setSessionDiffOpen(sessionId: string | null): void {
    this.setState({ sessionDiffOpen: sessionId })
  }

  /** F21 B1：选定当前查看的终端实例桶（null=清空——派生回退见 resolveActiveTerminalKey）。 */
  setActiveTerminalKey(key: string | null): void {
    this.setState({ activeTerminalKey: key })
  }

  /** F21 R10 W3：终端组折叠态显式覆盖（session_id → collapsed；见 terminalGroupCollapsed 注释）。 */
  setTerminalGroupCollapsed(sessionId: string, collapsed: boolean): void {
    this.setState({ terminalGroupCollapsed: { ...this.state.terminalGroupCollapsed, [sessionId]: collapsed } })
  }

  /**
   * F21 B1：手动关闭实例桶（tab ×）。运行中关闭后同调用尾帧为孤儿帧（routeTerminalFrames
   * 丢弃）——不复活 tab；新开始帧正常开新桶。关闭激活桶 → active 清空（派生回退最新）。
   */
  closeTerminalBucket(key: string): void {
    if (!this.state.terminalBuckets.some((b) => b.key === key)) return
    const terminalBuckets = this.state.terminalBuckets.filter((b) => b.key !== key)
    const activeTerminalKey = this.state.activeTerminalKey === key ? null : this.state.activeTerminalKey
    this.setState({ terminalBuckets, activeTerminalKey })
  }

  /** 测试隔离（生产不调用）。 */
  resetForTest(): void {
    if (this.batchTimer) {
      clearTimeout(this.batchTimer)
      this.batchTimer = null
    }
    this.seenTrace.clear()
    this.seenTerminal.clear()
    this.sessionsFirst.clear()
    this.pendingTrace = []
    this.pendingTerminal = []
    this.pendingHumanTerminal = []
    this.hostCount = 0
    this.bucketSeq = 0
    this.humanSeq = 0
    this.state = {
      open: false,
      roots: [],
      activeRoot: null,
      files: {},
      fileOrder: [],
      activeFile: null,
      gate: {},
      traces: [],
      terminalFrames: [],
      terminalBuckets: [],
      activeTerminalKey: null,
      terminalGroupCollapsed: {},
      watcherHealth: [],
      selectedSessionId: null,
      followSessionId: null,
      pendingRefs: [],
      reveal: null,
      markdownPreview: true,
      htmlPreview: true,
      marpPreview: true,
      diffCollapsed: false,
      timelineCollapsed: false,
      terminalCollapsed: false,
      sessionDiffCache: {},
      sessionDiffLoading: null,
      sessionDiffOpen: null
    }
  }
}

export const idePanelStore = new IdePanelStore()

/** E7.2 dirty 缓冲登记（人类裁决 O-3=A 补实现，2026-09-03）：saver = 保存该文件当前编辑缓冲，返回 true=已保存。 */
const dirtySavers = new Map<string, () => Promise<boolean>>()

export function registerDirtySaver(path: string, saver: () => Promise<boolean>): void {
  dirtySavers.set(path, saver)
}

export function unregisterDirtySaver(path: string): void {
  dirtySavers.delete(path)
}

/**
 * R13B 案2（2026-10-11）：脏缓冲查询——打开路径磁盘核对（handleOpenFile / reveal）
 * 的**前置守卫**：该文件存在未保存编辑缓冲时跳过重读（编辑器内未保存内容不得被
 * 磁盘核对冲击——E7.2 saveAllDirty 语义的邻居约束）。
 */
export function isFileDirty(path: string): boolean {
  return dirtySavers.has(path)
}

/**
 * E7.2：launchAgent()/sendMessage 前置自动保存全部 dirty 缓冲——
 * 保证 agent 读到的磁盘内容 = 人类在编辑器看到的缓冲内容
 * （T17 场④ 案 ④-5 硬门槛判据「再启动时缓冲已自动 saveAll」承载）。
 * 逐文件顺序 await；单文件失败降级不阻断（Batch 4 D2 先例），结果收集返回。
 */
export async function saveAllDirty(): Promise<{ saved: string[]; failed: string[] }> {
  const saved: string[] = []
  const failed: string[] = []
  for (const [path, saver] of [...dirtySavers]) {
    try {
      if (await saver()) saved.push(path)
      else failed.push(path)
    } catch {
      failed.push(path)
    }
  }
  return { saved, failed }
}

/** 测试隔离导出（语义化命名防生产误用）。 */
export function resetIdePanelStoreForTest(): void {
  idePanelStore.resetForTest()
  ideActivityProbe.resetForTest()
  dirtySavers.clear()
}

/** 组件消费面（全量 state 引用稳定——setState 每次新对象，无 selector 快照抖动）。 */
export function useIdePanelStore(): IdePanelState {
  return useSyncExternalStore(idePanelStore.subscribe, idePanelStore.getState)
}

/**
 * F21 R14 Lane B（热点③，2026-10-11，变更档 20261011_模块8_R14B_IDE卡顿性能.md）：
 * 细粒度 selector 订阅变体——只订所需字段/派生值，store 无关 setState 零重渲。
 *
 * 机制：`useSyncExternalStore` + 选择缓存（R12A 案1「订阅小件」先例的通用化）——
 * - state 同引用且 selector 同引用 → 直接复用缓存选择（零重算）；
 * - 新 state 下选择经 `isEqual` 判定相等 → 复用旧引用返回（快照恒等 → React 零重渲）；
 * - 不等 → 新选择（重渲）。
 * 缺省 `Object.is`（原语字段选择器足够）；对象选择器传入 `shallowEqualSelection`
 * （或自定义比较）。全量 `useIdePanelStore` 保留（存量消费者迁移可增量进行）。
 */
export function useIdePanelStoreSelector<T>(
  selector: (state: IdePanelState) => T,
  isEqual: (a: T, b: T) => boolean = Object.is
): T {
  const cacheRef = useRef<{ state: IdePanelState; selector: (state: IdePanelState) => T; selection: T } | null>(null)
  const getSelection = useCallback(() => {
    const state = idePanelStore.getState()
    const cache = cacheRef.current
    if (cache !== null && cache.state === state && cache.selector === selector) return cache.selection
    const next = selector(state)
    if (cache !== null && isEqual(cache.selection, next)) {
      cacheRef.current = { state, selector, selection: cache.selection }
      return cache.selection
    }
    cacheRef.current = { state, selector, selection: next }
    return next
  }, [selector, isEqual])
  return useSyncExternalStore(idePanelStore.subscribe, getSelection)
}

/** 对象选择器浅比较助手（selector 变体 `isEqual` 参数用——每字段 Object.is）。 */
export function shallowEqualSelection<T extends Record<string, unknown>>(a: T, b: T): boolean {
  if (Object.is(a, b)) return true
  if (typeof a !== 'object' || a === null || typeof b !== 'object' || b === null) return false
  const keysA = Object.keys(a)
  const keysB = Object.keys(b)
  if (keysA.length !== keysB.length) return false
  for (const key of keysA) {
    if (!Object.is((a as Record<string, unknown>)[key], (b as Record<string, unknown>)[key])) return false
  }
  return true
}

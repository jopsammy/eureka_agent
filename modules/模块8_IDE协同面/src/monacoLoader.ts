/**
 * Monaco 动态加载单例（S4.5 T14 Batch 3 · C2 裁决-1：Monaco = 唯一编辑器载体）。
 *
 * 载体纪律（C2 施工设计 §2.1）：
 * - lazy chunk——本模块只被 IdePanel 系组件动态引用，不进启动路径（对齐 T13
 *   Dock 纪律：折叠态零 IPC 零 lazy import）；
 * - 最小面——入口 = editor.api.js（standalone editor/diff API + 基础组装，
 *   **不注册任何语言 tokenizer**——0.56 起全语言入口 esm/vs/index.js /
 *   editor.main.js 会加载 150+ 语言定义，与「纯阅读 + 行定位 + diff」的最小面
 *   纪律冲突）；无 TS 语言服务、无持久化 worker；
 * - editor worker（diff 计算）经「相对路径 + ?worker&inline」静态内联
 *   （rolldown-vite 对裸包 + ?worker 不解析——见 monacoEditorWorker.ts 头注）。
 *
 * f13-infra-sweep T9-A.3 加固（C3/C6 失败面收口，红绿证据 evidence/T9A/a3_*）：
 * - C3 可诊断化：加载状态机（idle/loading/ready/error + 语义化错误）经订阅发布，
 *   消费点统一渲染错误面，杜绝「rejected 永驻 + 零 catch」静默白屏；
 * - C3 可自愈：失败后越过冷却窗自动重置缓存重试；retryMonacoLoad 旁路冷却窗；
 * - C6 worker 失败面：worker 包装静态导入（inline 内容随 index chunk 分发，
 *   消除独立 chunk 404 面）；worker 构造失败（如 CSP 拦截 blob:）降级为
 *   无 worker 模式并标记 workerDegraded（monaco 内部回退主线程同步计算），不静默。
 *
 * f13-infra-sweep T9-A.8 梯度自愈（人类裁决 2026-09-26：自愈必须自动，手工重试
 * 只是最后一级；梯度、智能、条件级设计；红绿证据 evidence/T9A/a8_*）：
 * - 失败分类：import-fetch 类（Chromium module map 缓存失败条目，同文档重试 0ms
 *   缓存 reject——A.6 J5 实锤）vs 非 import-fetch 类（worker/初始化瞬态异常，
 *   同文档重试可能有效）；
 * - L1 自动同文档退避重试（仅非 import-fetch 类，MONACO_L1_RETRY_DELAYS_MS）；
 * - L2 自动整页 reload 一次（L1 耗尽或 import-fetch 类；sessionStorage 防循环
 *   标记，键含失败签名；reload 后加载成功则清标记 + 锚行留痕「已自动恢复」）；
 * - L3 人类可读错误面（标记已在且再次失败 → 不再 reload，错误文案升级为完整
 *   诊断）；手工重试入口 = reload 级（recoverMonacoByReload：清标记 + 整页刷新）。
 * - 全部梯度动作 console 锚行 [IDE_PANEL_MONACO_RECOVERY] L1/L2/L3，禁止静默。
 */

// C6：静态导入使 vite/rollup 将 inline worker 包装并入 index chunk——
// 实例化仍按需（getWorker 回调），仅代码不再独立分发。
import EditorWorker from './monacoEditorWorker?worker&inline'

export type MonacoModule = typeof import('monaco-editor/editor/editor.api.js')

/** 加载状态机——C3 错误面的唯一真相源（消费点经 subscribeMonacoLoadState 渲染）。 */
export interface MonacoLoadState {
  status: 'idle' | 'loading' | 'ready' | 'error'
  /** 最近一次失败的语义化错误（[IDE_PANEL_MONACO_LOAD_FAILED] 前缀 + 原始原因）。 */
  error: string | null
  /** worker 构造曾失败 → 当前为无 worker 降级模式（diff 主线程同步计算）。 */
  workerDegraded: boolean
  /** 累计真实加载尝试次数（冷却窗内的防抖命中不计入）。 */
  attempts: number
}

/**
 * 失败后自动重试冷却窗（防抖）。标定依据：dev 期 monaco chunk（本地磁盘 +
 * optimizeDeps 命中）实测加载在百毫秒级；取 2000ms ≈ 底噪 6 倍安全系数——足以
 * 阻断「多个 effect 并发重试 → import 热循环」，又不拖延下一次用户动作的自然重试。
 * 显式重试（retryMonacoLoad）旁路本窗口，不受限。
 */
export const MONACO_RETRY_COOLDOWN_MS = 2000

/**
 * T9-A.8 L1 自动同文档重试退避序列（仅对非 import-fetch 类失败启用）。
 * 标定依据：dev 期 monaco chunk（本地磁盘 + optimizeDeps 命中）实测加载在百毫秒级
 * （A.6 案卷 §⑥）；瞬态初始化/worker 异常的自然恢复窗口经验为秒级。取 [1000, 3000]ms
 * ≈ 底噪 ×10/×30 安全系数——给瞬时抖动留恢复空间，又不拖延 L2/L3 升级时机。
 * 次数上限 = 序列长度（2 次）；耗尽后升级 L2。
 */
export const MONACO_L1_RETRY_DELAYS_MS = [1000, 3000] as const

/** T9-A.8 L2 防循环标记前缀（sessionStorage；键 = 前缀 + 失败签名，签名隔离不同故障）。 */
export const MONACO_RECOVERY_FLAG_PREFIX = 'ide-panel-monaco-recovery:'

/**
 * import-fetch 类失败特征（Chromium module map 缓存失败条目，同文档重试平台层无效
 * ——A.6 J5 实锤：0ms 缓存 reject、零网络请求）。命中即跳 L2，不浪费 L1 窗口。
 * 覆盖 Chromium 'Failed to fetch dynamically imported module'、Webpack 系
 * 'Loading chunk N failed'、vite 阻断/404 经 fetch 表面化的 TypeError fetch 系。
 */
const FETCH_FAILURE_PATTERN =
  /failed to fetch dynamically imported module|error loading dynamically imported module|loading chunk|chunk load failed|failed to fetch/i

type FailureKind = 'import-fetch' | 'other'

function classifyFailure(message: string): FailureKind {
  return FETCH_FAILURE_PATTERN.test(message) ? 'import-fetch' : 'other'
}

/**
 * 失败签名（djb2）：归一化剥离 URL 查询串（vite ?v=hash 随 dev 重启/depend 换代变化）
 * 与数字（端口/行号/hash），防止易变因子导致签名漂移、防循环失效。
 */
function failureSignature(kind: FailureKind, message: string): string {
  const norm = `${kind}|${message}`.replace(/\?[^\s)]*/g, '').replace(/\d+/g, '#').slice(0, 200)
  let h = 5381
  for (let i = 0; i < norm.length; i++) h = ((h << 5) + h + norm.charCodeAt(i)) >>> 0
  return h.toString(36)
}

function hasRecoveryFlag(sig: string): boolean {
  try {
    return window.sessionStorage.getItem(MONACO_RECOVERY_FLAG_PREFIX + sig) === '1'
  } catch {
    return false
  }
}

/** 置防循环标记；sessionStorage 不可用（隐私模式等）→ 返回 false（放弃 reload 自愈）。 */
function setRecoveryFlag(sig: string): boolean {
  try {
    window.sessionStorage.setItem(MONACO_RECOVERY_FLAG_PREFIX + sig, '1')
    return true
  } catch {
    return false
  }
}

/** 清除全部自愈标记；返回是否曾有标记（用于「已自动恢复」锚行留痕）。 */
function clearAllRecoveryFlags(): boolean {
  try {
    const keys: string[] = []
    for (let i = 0; i < window.sessionStorage.length; i++) {
      const k = window.sessionStorage.key(i)
      if (k?.startsWith(MONACO_RECOVERY_FLAG_PREFIX)) keys.push(k)
    }
    for (const k of keys) window.sessionStorage.removeItem(k)
    return keys.length > 0
  } catch {
    return false
  }
}

/** 整页 reload 注入点（生产 = window.location.reload；测试经 __setMonacoReloadHookForTest 替换）。 */
const defaultReloadHook = (): void => {
  try {
    window.location.reload()
  } catch (err) {
    // jsdom 等无导航环境：reload 不可用 → 留锚行后落 L3 错误面（状态已由调用方发布）
    console.error('[IDE_PANEL_MONACO_RECOVERY] reload 不可用（非浏览器导航环境）', err)
  }
}
let reloadHook: () => void = defaultReloadHook

/** 测试专用注入点：替换/恢复整页 reload 实现（__tests__ 计数观测梯度动作）。 */
export function __setMonacoReloadHookForTest(fn: (() => void) | null): void {
  reloadHook = fn ?? defaultReloadHook
}

let monacoPromise: Promise<MonacoModule> | null = null
let state: MonacoLoadState = { status: 'idle', error: null, workerDegraded: false, attempts: 0 }
let lastFailureAt = 0
const listeners = new Set<(state: MonacoLoadState) => void>()

/**
 * F21-E1（CP2 定稿纳入）：markdown-only 语言注册——单语言独立贡献
 * `languages/definitions/markdown/register.js`（269B，仅登记定义；tokenizer 6.6KB
 * 由 monaco 按 tokenize 需求惰性加载），不违最小面纪律（非 editor.main 全量 150+ 语言）。
 * 源码态（Monaco 原始文本）获得 .md 语法高亮。
 * 失败语义 = 失败关闭降级：注册失败仅高亮缺失（回退纯文本，即改前行为），console
 * 锚行留痕，不阻断 monaco ready。幂等：已注册（getLanguages 含 markdown）短路。
 * cherry 侧前置 = electron.vite.config.ts 两个深路径精确 alias 键（缺失即
 * rolldown ENOENT——调研 probe_run1 实证；register.js 内部 './markdown.js' 相对
 * 导入经 vite fs.allow ../modules 覆盖解析，无需另钉）。
 */
async function registerMarkdownLanguage(monaco: MonacoModule): Promise<void> {
  try {
    if (monaco.languages.getLanguages().some((l) => l.id === 'markdown')) return
    await import('monaco-editor/languages/definitions/markdown/register.js')
  } catch (err) {
    console.warn('[IDE_PANEL_MONACO_MARKDOWN_REGISTER_FAILED] markdown 语法高亮不可用，源码态回退纯文本', err)
  }
}

/** T9-A.8 L1 梯度态：已用自动重试次数 + 待触发定时器（单实例，防并发重入）。 */
let l1RetriesUsed = 0
let l1Timer: ReturnType<typeof setTimeout> | null = null

/** 错误消息沿 cause 链拼平——包装层（bundler/运行时桥接）常把真实原因藏进 cause。 */
function flattenErrorMessage(err: unknown): string {
  const parts: string[] = []
  let cur: unknown = err
  while (cur) {
    parts.push(cur instanceof Error ? cur.message : String(cur))
    cur = (cur as { cause?: unknown }).cause
  }
  return parts.join(' <- ')
}

function setState(patch: Partial<MonacoLoadState>): void {
  state = { ...state, ...patch }
  for (const listener of listeners) listener(state)
}

export function getMonacoLoadState(): MonacoLoadState {
  return state
}

/** 订阅加载状态（React 侧 useEffect(() => subscribeMonacoLoadState(setX), [])）。 */
export function subscribeMonacoLoadState(listener: (state: MonacoLoadState) => void): () => void {
  listeners.add(listener)
  return () => listeners.delete(listener)
}

export function loadMonaco(): Promise<MonacoModule> {
  if (monacoPromise) {
    // 失败自愈：rejected 不永驻——越过冷却窗后清空缓存、重新发起加载；
    // 窗内返回同一 rejected Promise（防抖，避免 effect 风暴触发热循环）。
    if (state.status === 'error' && Date.now() - lastFailureAt >= MONACO_RETRY_COOLDOWN_MS) {
      monacoPromise = null
    } else {
      return monacoPromise
    }
  }
  setState({ status: 'loading', error: null, attempts: state.attempts + 1 })
  monacoPromise = (async () => {
    try {
      const monaco = await import('monaco-editor/editor/editor.api.js')
      const scope = self as unknown as { MonacoEnvironment?: unknown }
      if (!scope.MonacoEnvironment) {
        scope.MonacoEnvironment = {
          // editor worker 仅供 diff 计算按需使用；无 TS worker / 无持久化 worker
          getWorker: () => {
            try {
              return new EditorWorker()
            } catch (err) {
              // C6 降级：worker 构造失败（CSP 拦截 blob: 等）→ 标记降级面并抛出，
              // monaco 捕获后回退主线程同步模式；不静默吞掉。
              setState({ workerDegraded: true })
              console.error('[IDE_PANEL_MONACO_WORKER_DEGRADED]', err)
              throw err
            }
          }
        }
      }
      // T9-A.8 梯度收敛：成功即复位 L1 梯度态；若携带自愈标记（上一轮 L2 reload
      // 后恢复）→ 清标记 + 锚行留痕「已自动恢复」（禁止静默恢复）。
      cancelL1()
      l1RetriesUsed = 0
      if (clearAllRecoveryFlags()) {
        console.info('[IDE_PANEL_MONACO_RECOVERY] 已自动恢复：Monaco 加载成功，自愈标记已清除')
      }
      // F21-E1：markdown-only 语言注册（await——register.js 仅 269B 登记定义，
      // 成本极低；失败在内部 catch 降级，不影响 ready 发布）
      await registerMarkdownLanguage(monaco)
      setState({ status: 'ready', error: null })
      return monaco
    } catch (err) {
      // C3 可诊断化：失败落到状态面（UI 错误面 + 控制台语义化前缀），不静默
      lastFailureAt = Date.now()
      const message = flattenErrorMessage(err)
      // T9-A.8 梯度自愈：分类施策——非 import-fetch 类先走 L1 自动退避重试；
      // L1 耗尽或 import-fetch 类升级 L2 自动整页 reload 一次；标记已在则 L3 诊断。
      const l3Diagnostic = escalateRecovery(classifyFailure(message), message)
      const suffix = l3Diagnostic ? `（${l3Diagnostic}）` : ''
      setState({ status: 'error', error: `[IDE_PANEL_MONACO_LOAD_FAILED] ${message}${suffix}` })
      console.error('[IDE_PANEL_MONACO_LOAD_FAILED]', err)
      throw err
    }
  })()
  return monacoPromise
}

function cancelL1(): void {
  if (l1Timer) {
    clearTimeout(l1Timer)
    l1Timer = null
  }
}

/**
 * T9-A.8 梯度升级决策（失败时调用一次）：
 * - 返回 null = 已安排自动动作（L1 定时器或 L2 reload），状态面保持基础错误文案；
 * - 返回 string = L3 终态诊断（已自动尝试的梯度 + 建议动作），并入错误面文案。
 */
function escalateRecovery(kind: FailureKind, message: string): string | null {
  // L1：仅非 import-fetch 类（import-fetch 类同文档重试平台层无效，直接跳 L2）
  if (kind === 'other' && l1RetriesUsed < MONACO_L1_RETRY_DELAYS_MS.length) {
    const delay = MONACO_L1_RETRY_DELAYS_MS[l1RetriesUsed]
    l1RetriesUsed += 1
    console.warn(
      `[IDE_PANEL_MONACO_RECOVERY] L1 自动同文档重试 ${l1RetriesUsed}/${MONACO_L1_RETRY_DELAYS_MS.length}，` +
        `${delay}ms 后触发（非 import-fetch 类瞬态失败）`,
      { reason: message }
    )
    cancelL1()
    l1Timer = setTimeout(() => {
      l1Timer = null
      // 自动重试旁路冷却窗；失败由 loadMonaco catch 统一再走梯度，不逃逸
      void forceReload().catch(() => {
        // 重试失败已由状态机发布并走下一级梯度，此处不再重复处理
      })
    }, delay)
    return null
  }

  // L2：L1 耗尽或 import-fetch 类 → 自动整页 reload 一次（防循环标记含失败签名）
  const sig = failureSignature(kind, message)
  if (hasRecoveryFlag(sig)) {
    console.error(
      '[IDE_PANEL_MONACO_RECOVERY] L3 自愈耗尽：同签名失败已自动整页刷新一次仍未恢复，转人工诊断',
      { signature: sig, kind, reason: message }
    )
    return (
      `失败类别：${kind === 'import-fetch' ? '模块加载请求失败（网络/chunk 类）' : '初始化/worker 异常'}；` +
      '已自动尝试恢复（含整页刷新一次）仍失败。建议检查网络连接或重启应用；' +
      '点击下方「重试」将整页刷新再试一轮。'
    )
  }
  if (!setRecoveryFlag(sig)) {
    console.error(
      '[IDE_PANEL_MONACO_RECOVERY] L3 自愈不可用：sessionStorage 不可写（隐私模式等），放弃自动刷新',
      { signature: sig, kind, reason: message }
    )
    return '自愈标记不可用（浏览器存储受限），未执行自动刷新；请手动刷新页面或重启应用。'
  }
  console.warn(
    '[IDE_PANEL_MONACO_RECOVERY] L2 自动整页刷新一次：' +
      (kind === 'import-fetch'
        ? 'import-fetch 类失败同文档不可恢复（Chromium module map 缓存失败条目），刷新重建模块表'
        : 'L1 自动重试耗尽，升级整页刷新'),
    { signature: sig, kind }
  )
  reloadHook()
  return null
}

/** 内部强制重载（L1 自动重试/显式重试共用）：旁路冷却窗，重置缓存后重新加载。 */
function forceReload(): Promise<MonacoModule> {
  if (state.status === 'error') {
    monacoPromise = null
  }
  return loadMonaco()
}

/** 显式重试入口：旁路冷却窗，立即重置并重新加载。 */
export function retryMonacoLoad(): Promise<MonacoModule> {
  return forceReload()
}

/**
 * T9-A.8 L3 手工重试入口（错误面「重试」按钮）= reload 级：
 * 清防循环标记（允许下一轮自动自愈）+ 整页刷新。import-fetch 类失败同文档重试
 * 平台层无效（A.6 J5），手工按钮若停在同文档重试等于给人类假希望——升级为刷新。
 */
export function recoverMonacoByReload(): void {
  cancelL1()
  clearAllRecoveryFlags()
  console.warn('[IDE_PANEL_MONACO_RECOVERY] L3 手工刷新：清标记并整页刷新（人类触发的再试一轮）')
  reloadHook()
}

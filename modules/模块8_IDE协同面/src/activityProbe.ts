/**
 * IDE 活动面计数器（f13 T9-N6b / E29-β P0-B M8 真相面）。
 *
 * 职责：为「模块8（IDE 协同面）」建立**事件驱动**的活动面埋点——五指标
 * （revealRequests / treeNodesLoaded / editorOpenCount / lastRevealPathTail /
 * lastRevealSource），供渲染层上报器（模块10 rendererReporter，经 cherry 渲染层
 * blackboxHost.ts 注入）随 1Hz 上报帧采样，最终落 snapshot.rendererProbe 节。
 *
 * 纪律：
 * - **零周期定时器**：本模块只含同步计数方法，无 setInterval/rAF/setTimeout；
 *   采样由上报器节拍（pulse 帧到达）驱动（循 noPeriodicTimer 先例）。
 * - **零 React 依赖**：纯 TS 单例，可被 cherry 渲染层（blackboxHost.ts）与
 *   模块8 组件共同消费，不引入 React 双实例风险。
 * - **#9 脱敏**：lastRevealPathTail 只保留路径末段文件名（不含目录）。
 * - **诚实缺口**：未发生的活动不编造（计数从 0 起，last* 初始 null）。
 *
 * 依赖边界（模块10 AGENTS.md §3.2）：模块10 与模块8 零依赖边——本计数器定义在
 * 模块8 内，模块10 侧只以**同形可选 dep**（各自类型定义）消费，二者零 import。
 *
 * 本文件不 import idePanelStore（后者反向 import 本文件——避免循环依赖）；
 * 路径形态归一在此内联（与 idePanelStore.normalizeIdeRefPath 同义：`\` → `/`）。
 */

/** 活动面快照（五指标；与 snapshot.rendererProbe 五字段同形）。 */
export interface IdeActivitySnapshot {
  revealRequests: number
  treeNodesLoaded: number
  editorOpenCount: number
  lastRevealPathTail: string | null
  lastRevealSource: string | null
}

/** reveal 触发来源入口（观测面口径：搜索/对话流引用/trace 时间线/anchor 文档）。 */
export type IdeRevealOrigin = 'search' | 'chat_ref' | 'trace' | 'anchor_doc'

/**
 * 路径末段（#9 脱敏：只留文件名本身，不含任何目录）。
 * 形态归一（`\` → `/`）后取最后一个非空段；空路径 → null。
 */
export function revealPathTail(path: string): string | null {
  const norm = path.replace(/\\/g, '/').replace(/\/+$/, '')
  if (!norm) return null
  const seg = norm.split('/').filter((s) => s.length > 0)
  return seg.length > 0 ? seg[seg.length - 1] : null
}

class IdeActivityProbe {
  private revealRequests = 0
  private treeNodesLoaded = 0
  private editorOpenCount = 0
  private lastRevealPathTail: string | null = null
  private lastRevealSource: string | null = null

  /** reveal 请求（三入口单点收口 = idePanelStore.requestJump）。 */
  noteReveal(origin: IdeRevealOrigin, path: string): void {
    this.revealRequests += 1
    this.lastRevealSource = origin
    this.lastRevealPathTail = revealPathTail(path)
  }

  /** 编辑器打开一次（store.openFile 新文件路径——同路径刷新不计）。 */
  noteEditorOpen(): void {
    this.editorOpenCount += 1
  }

  /** 树节点加载数（当前已加载节点总数——树态变化时由 IdeFileTree 快照）。 */
  setTreeNodesLoaded(count: number): void {
    this.treeNodesLoaded = Number.isFinite(count) && count > 0 ? Math.floor(count) : 0
  }

  snapshot(): IdeActivitySnapshot {
    return {
      revealRequests: this.revealRequests,
      treeNodesLoaded: this.treeNodesLoaded,
      editorOpenCount: this.editorOpenCount,
      lastRevealPathTail: this.lastRevealPathTail,
      lastRevealSource: this.lastRevealSource
    }
  }

  /** 测试隔离（生产不调用）。 */
  resetForTest(): void {
    this.revealRequests = 0
    this.treeNodesLoaded = 0
    this.editorOpenCount = 0
    this.lastRevealPathTail = null
    this.lastRevealSource = null
  }
}

export const ideActivityProbe = new IdeActivityProbe()

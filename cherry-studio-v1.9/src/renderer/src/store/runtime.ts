/**
 * @deprecated Scheduled for removal in v2.0.0
 * --------------------------------------------------------------------------
 * ⚠️ NOTICE: V2 DATA&UI REFACTORING (by 0xfullex)
 * --------------------------------------------------------------------------
 * STOP: Feature PRs affecting this file are currently BLOCKED.
 * Only critical bug fixes are accepted during this migration phase.
 *
 * This file is being refactored to v2 standards.
 * Any non-critical changes will conflict with the ongoing work.
 *
 * 🔗 Context & Status:
 * - Contribution Hold: https://github.com/CherryHQ/cherry-studio/issues/10954
 * - v2 Refactor PR   : https://github.com/CherryHQ/cherry-studio/pull/10162
 * --------------------------------------------------------------------------
 */
import type { PayloadAction } from '@reduxjs/toolkit'
import { createSlice } from '@reduxjs/toolkit'
import { AppLogo, UserAvatar } from '@renderer/config/env'
import type { MinAppRegion, MinAppType, Topic, WebSearchStatus } from '@renderer/types'
import type { UpdateInfo } from 'builder-util-runtime'

/**
 * Madoka 启闭瞬态相位（f30 B6 D5b；人类 2026-10-18 批准）。
 * 'idle' = 静息（启闭态由 settings.madokaEnabled 展示）；其余 = 过渡相位（视觉/锁定由 phase 驱动）。
 */
export type MadokaPhase = 'idle' | 'engaging' | 'arriving' | 'leaving' | 'searching' | 'to-chatbox' | 'error'

export interface ChatState {
  isMultiSelectMode: boolean
  selectedMessageIds: string[]
  activeTopic: Topic | null
  /** UI state. null represents no active agent */
  activeAgentId: string | null
  /** UI state. Map agent id to active session id.
   *  null represents no active session  */
  activeSessionIdMap: Record<string, string | null>
  /** topic ids that are currently being renamed */
  renamingTopics: string[]
  /** topic ids that are newly renamed */
  newlyRenamedTopics: string[]
}

export interface WebSearchState {
  activeSearches: Record<string, WebSearchStatus>
}

/**
 * GUI 2026-12-02：规划模式 armed 态（瞬态；runtime 已在 persist blacklist）。
 * 点击顶栏规划按钮 → armed + 导航 /agents；发送成功后 disarm；切 agent/session 时 disarm。
 */
export interface PlanModeState {
  armed: boolean
  agentId: string | null
  sessionId: string | null
  armedAt: number | null
}

/**
 * GUI 2026-12-02：「整理进展」点击后的一次性自动发送请求（请求 id 幂等）。
 * AgentSessionInputbar 挂载后消费并直接发送 prompt，不把 activeSessionId 置 null。
 */
export interface AutoSendRequest {
  id: string
  agentId: string | null
  prompt: string
}

export interface UpdateState {
  info: UpdateInfo | null
  checking: boolean
  downloading: boolean
  downloaded: boolean
  downloadProgress: number
  available: boolean
  ignore: boolean
  /** Whether the update check was manually triggered by user clicking the button */
  manualCheck: boolean
}

export interface RuntimeState {
  avatar: string
  generating: boolean
  translating: boolean
  translateAbortKey?: string
  /** whether the minapp popup is shown */
  minappShow: boolean
  /** the minapps that are opened and should be keep alive */
  openedKeepAliveMinapps: MinAppType[]
  /** the minapp that is opened for one time */
  openedOneOffMinapp: MinAppType | null
  /** the current minapp id */
  currentMinappId: string
  searching: boolean
  filesPath: string
  resourcesPath: string
  update: UpdateState
  export: ExportState
  chat: ChatState
  websearch: WebSearchState
  /** Detected region from IP lookup (not persisted, re-detected on each app start) */
  detectedRegion: MinAppRegion | null
  /** Query whether a task is processing or not. undefined and false share same semantics.  */
  loadingMap: Record<string, boolean>
  // Migrated from useApiServer, it's global state now
  /** Is the api server running */
  apiServerRunning: boolean
  /**
   * E60（F14d/SB8·L3，2026-10-02）：本实例 API Server 的**运行时实际监听口**。
   * 源 = `ApiServer_GetStatus` 返回的 `config.port`（主进程 `syncRuntimePort` 在顺延后
   * 把内存 `_config.port` 更新为实际口）。为**瞬态覆盖层**——runtime 已在 persist
   * blacklist，不落盘、不写穿持久化期望口（遵守 E34「不写穿」纪律）。
   * null = 尚未回填（回退 `settings.apiServer.port`）。
   * 变更文档：.trae/documents/20261002_模块0_多开浅隔离与自迭代模式E60E61.md
   */
  apiServerActualPort: number | null
  /**
   * F14d/SB8·F-1（D3）：本实例**桥实际 base URL**（瞬态，不落盘）。
   * 源 = `ApiServer_GetStatus` 返回的 `bridgeBaseURL`（主进程经 sidecar 解析实际口）。
   * 渲染层 U6 hook 据此寻址——**不得**硬编码 8770。null = 尚未回填 / 不可解析
   * （渲染层失败关闭：当轮不请求，下轮重试）。runtime 已在 persist blacklist，不落盘。
   * 变更文档：.trae/documents/20261003_模块0_桥口寻址消费方改造.md
   */
  bridgeBaseURL: string | null
  /**
   * f30 B6 D5b：Madoka 启闭瞬态相位（runtime 在 persist blacklist，不落盘）。
   */
  madoka: {
    phase: MadokaPhase
  }
  /** GUI 2026-12-02：规划模式 armed 态（瞬态，不落盘）。 */
  planMode: PlanModeState
  /** GUI 2026-12-02：「整理进展」自动发送请求（瞬态，不落盘）。 */
  pendingAutoSend: AutoSendRequest | null
}

export interface ExportState {
  isExporting: boolean
}

const initialState: RuntimeState = {
  avatar: UserAvatar,
  generating: false,
  translating: false,
  minappShow: false,
  openedKeepAliveMinapps: [],
  openedOneOffMinapp: null,
  currentMinappId: '',
  searching: false,
  filesPath: '',
  resourcesPath: '',
  update: {
    info: null,
    checking: false,
    downloading: false,
    downloaded: false,
    downloadProgress: 0,
    available: false,
    ignore: false,
    manualCheck: false
  },
  export: {
    isExporting: false
  },
  chat: {
    isMultiSelectMode: false,
    selectedMessageIds: [],
    activeTopic: null,
    activeAgentId: null,
    activeSessionIdMap: {},
    renamingTopics: [],
    newlyRenamedTopics: []
  },
  websearch: {
    activeSearches: {}
  },
  detectedRegion: null,
  loadingMap: {},
  apiServerRunning: false,
  // E60：运行时实际口（瞬态，回填前为 null → 渲染寻址回退持久化期望口）
  apiServerActualPort: null,
  // F14d/SB8·F-1（D3）：桥实际 base URL（瞬态，回填前为 null → 渲染层失败关闭）
  bridgeBaseURL: null,
  // f30 B6 D5b：Madoka 启闭瞬态相位（静息起步）
  madoka: { phase: 'idle' },
  // GUI 2026-12-02：规划模式 / 整理进展自动发送（瞬态）
  planMode: { armed: false, agentId: null, sessionId: null, armedAt: null },
  pendingAutoSend: null
}

const runtimeSlice = createSlice({
  name: 'runtime',
  initialState,
  reducers: {
    setAvatar: (state, action: PayloadAction<string | null>) => {
      state.avatar = action.payload || AppLogo
    },
    setGenerating: (state, action: PayloadAction<boolean>) => {
      state.generating = action.payload
    },
    setTranslating: (state, action: PayloadAction<boolean>) => {
      state.translating = action.payload
    },
    setTranslateAbortKey: (state, action: PayloadAction<string>) => {
      state.translateAbortKey = action.payload
    },
    setMinappShow: (state, action: PayloadAction<boolean>) => {
      state.minappShow = action.payload
    },
    setOpenedKeepAliveMinapps: (state, action: PayloadAction<MinAppType[]>) => {
      state.openedKeepAliveMinapps = action.payload
    },
    setOpenedOneOffMinapp: (state, action: PayloadAction<MinAppType | null>) => {
      state.openedOneOffMinapp = action.payload
    },
    setCurrentMinappId: (state, action: PayloadAction<string>) => {
      state.currentMinappId = action.payload
    },
    setSearching: (state, action: PayloadAction<boolean>) => {
      state.searching = action.payload
    },
    setFilesPath: (state, action: PayloadAction<string>) => {
      state.filesPath = action.payload
    },
    setResourcesPath: (state, action: PayloadAction<string>) => {
      state.resourcesPath = action.payload
    },
    setUpdateState: (state, action: PayloadAction<Partial<UpdateState>>) => {
      state.update = { ...state.update, ...action.payload }
    },
    setExportState: (state, action: PayloadAction<Partial<ExportState>>) => {
      state.export = { ...state.export, ...action.payload }
    },
    // Chat related actions
    toggleMultiSelectMode: (state, action: PayloadAction<boolean>) => {
      state.chat.isMultiSelectMode = action.payload
      if (!action.payload) {
        state.chat.selectedMessageIds = []
      }
    },
    setSelectedMessageIds: (state, action: PayloadAction<string[]>) => {
      state.chat.selectedMessageIds = action.payload
    },
    setActiveTopic: (state, action: PayloadAction<Topic>) => {
      // @ts-ignore ts2589 false positive
      state.chat.activeTopic = action.payload
    },
    setActiveAgentId: (state, action: PayloadAction<string | null>) => {
      state.chat.activeAgentId = action.payload
    },
    setActiveSessionIdAction: (state, action: PayloadAction<{ agentId: string; sessionId: string | null }>) => {
      const { agentId, sessionId } = action.payload
      state.chat.activeSessionIdMap[agentId] = sessionId
    },
    setRenamingTopics: (state, action: PayloadAction<string[]>) => {
      state.chat.renamingTopics = action.payload
    },
    setNewlyRenamedTopics: (state, action: PayloadAction<string[]>) => {
      state.chat.newlyRenamedTopics = action.payload
    },
    // WebSearch related actions
    setActiveSearches: (state, action: PayloadAction<Record<string, WebSearchStatus>>) => {
      state.websearch.activeSearches = action.payload
    },
    setWebSearchStatus: (state, action: PayloadAction<{ requestId: string; status: WebSearchStatus }>) => {
      const { requestId, status } = action.payload
      if (status.phase === 'default') {
        delete state.websearch.activeSearches[requestId]
      }
      state.websearch.activeSearches[requestId] = status
    },
    startLoadingAction: (state, action: PayloadAction<{ id: string }>) => {
      const { id } = action.payload
      state.loadingMap[id] = true
    },
    finishLoadingAction: (state, action: PayloadAction<{ id: string }>) => {
      const { id } = action.payload
      delete state.loadingMap[id]
    },
    setDetectedRegion: (state, action: PayloadAction<MinAppRegion | null>) => {
      state.detectedRegion = action.payload
    },
    setApiServerRunningAction: (state, action: PayloadAction<boolean>) => {
      state.apiServerRunning = action.payload
    },
    // E60：回填本实例 API Server 运行时实际监听口（瞬态覆盖层，不落盘）
    setApiServerActualPortAction: (state, action: PayloadAction<number | null>) => {
      state.apiServerActualPort = action.payload
    },
    // F14d/SB8·F-1（D3）：回填本实例桥实际 base URL（瞬态覆盖层，不落盘）
    setBridgeBaseURLAction: (state, action: PayloadAction<string | null>) => {
      state.bridgeBaseURL = action.payload
    },
    // f30 B6 D5b：Madoka 启闭瞬态相位
    setMadokaPhase: (state, action: PayloadAction<MadokaPhase>) => {
      state.madoka.phase = action.payload
    },
    // GUI 2026-12-02：规划模式 armed（点击顶栏规划按钮 → 凹入直到发送）
    armPlanMode: (state, action: PayloadAction<{ agentId: string | null; sessionId: string | null }>) => {
      state.planMode = {
        armed: true,
        agentId: action.payload.agentId,
        sessionId: action.payload.sessionId,
        armedAt: Date.now()
      }
    },
    disarmPlanMode: (state) => {
      state.planMode = { armed: false, agentId: null, sessionId: null, armedAt: null }
    },
    // GUI 2026-12-02：「整理进展」自动发送请求（同 id 幂等，防重复入队）
    requestAutoSend: (state, action: PayloadAction<AutoSendRequest>) => {
      if (state.pendingAutoSend?.id === action.payload.id) return
      state.pendingAutoSend = action.payload
    },
    consumeAutoSend: (state, action: PayloadAction<string>) => {
      if (state.pendingAutoSend?.id === action.payload) {
        state.pendingAutoSend = null
      }
    }
  }
})

export const {
  setAvatar,
  setGenerating,
  setTranslating,
  setTranslateAbortKey,
  setMinappShow,
  setOpenedKeepAliveMinapps,
  setOpenedOneOffMinapp,
  setCurrentMinappId,
  setSearching,
  setFilesPath,
  setResourcesPath,
  setUpdateState,
  setExportState,
  // Chat related actions
  toggleMultiSelectMode,
  setSelectedMessageIds,
  setActiveTopic,
  setActiveAgentId,
  setActiveSessionIdAction,
  setRenamingTopics,
  setNewlyRenamedTopics,
  startLoadingAction,
  finishLoadingAction,
  // WebSearch related actions
  setActiveSearches,
  setWebSearchStatus,
  // Region detection
  setDetectedRegion,
  setApiServerRunningAction,
  // E60：运行时实际口
  setApiServerActualPortAction,
  // F14d/SB8·F-1（D3）：桥实际 base URL
  setBridgeBaseURLAction,
  // f30 B6 D5b：Madoka 瞬态相位
  setMadokaPhase,
  // GUI 2026-12-02：规划模式 / 整理进展自动发送
  armPlanMode,
  disarmPlanMode,
  requestAutoSend,
  consumeAutoSend
} = runtimeSlice.actions

export default runtimeSlice.reducer

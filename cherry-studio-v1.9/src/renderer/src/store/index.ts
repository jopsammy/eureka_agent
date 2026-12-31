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
import { loggerService } from '@logger'
import { combineReducers, configureStore } from '@reduxjs/toolkit'
import { IpcChannel } from '@shared/IpcChannel'
import { useDispatch, useSelector, useStore } from 'react-redux'
import { FLUSH, PAUSE, PERSIST, persistReducer, persistStore, PURGE, REGISTER, REHYDRATE } from 'redux-persist'
import storage from 'redux-persist/lib/storage'

import storeSyncService from '../services/StoreSyncService'
import assistants from './assistants'
import backup from './backup'
import copilot from './copilot'
import inputToolsReducer from './inputTools'
import knowledge from './knowledge'
import llm from './llm'
import mcp from './mcp'
import memory from './memory'
import messageBlocksReducer from './messageBlock'
import migrate from './migrate'
import minapps from './minapps'
import newMessagesReducer from './newMessage'
import { setNotesPath } from './note'
import note from './note'
import nutstore from './nutstore'
import ocr from './ocr'
import paintings from './paintings'
import preprocess from './preprocess'
import runtime from './runtime'
import selectionStore from './selectionStore'
import { installSoundscape } from '@renderer/services/soundscape'
import { soundscapeActionMiddleware } from '@renderer/services/soundscape/actionBus'
import settings from './settings'
import shortcuts from './shortcuts'
import tabs from './tabs'
import toolPermissions from './toolPermissions'
import translate from './translate'
import u6Adjudication from './u6Adjudication'
import u6Signal from './u6Signal'
import websearch from './websearch'

const logger = loggerService.withContext('Store')

const rootReducer = combineReducers({
  assistants,
  backup,
  nutstore,
  paintings,
  llm,
  settings,
  runtime,
  shortcuts,
  knowledge,
  minapps,
  websearch,
  mcp,
  memory,
  copilot,
  selectionStore,
  tabs,
  preprocess,
  messages: newMessagesReducer,
  messageBlocks: messageBlocksReducer,
  inputTools: inputToolsReducer,
  translate,
  ocr,
  note,
  toolPermissions,
  u6Signal,
  u6Adjudication
})

const persistedReducer = persistReducer(
  {
    key: 'cherry-studio',
    storage,
    // E36（f13 T9-P）：208→209——'209' 迁移收口 topicPosition='left'（eureka 约定会话栏最左）
    // f30 B6 D5b（2026-10-18）：209→210——'210' 清理存量「智能体」图标/tab + backfill madokaEnabled=false
    // f35 D2（2026-11-08）：210→211——'211' backfill settings.soundscape（默认 100% 全开）
    // f35 V4（2026-11-09）：211→212——'212' 补 question_asked / root_pacing 事件键（不覆盖用户值）
    // 2026-12-04：212→213——'213' 未配置的 CherryIN 默认关闭（apiKey 为空才关）
    // 2026-12-15：213→214——'214' 新增内置 provider opencode / opencode-go（默认 disabled）
    // 2026-12-28(#29)：214→215——'215' 长文本粘贴胶囊化（删 pasteLongTextAsFile/Threshold + pasteCapsuleEnabled；补 pasteCapsuleMaxChars/Lines）
    version: 215,
    // u6Signal 瞬态（会话级信号不持久化）；u6Adjudication 不入 blacklist——
    // 裁决中心条目状态机持久化（S4.5 T7 F-H 原则⑤：重启后 pending 恢复待裁决）。
    blacklist: ['runtime', 'messages', 'messageBlocks', 'tabs', 'toolPermissions', 'u6Signal'],
    migrate
  },
  rootReducer
)

/**
 * Configures the store sync service to synchronize specific state slices across all windows.
 * For detailed implementation, see @renderer/services/StoreSyncService.ts
 *
 * Usage:
 * - 'xxxx/' - Synchronizes the entire state slice
 * - 'xxxx/sliceName' - Synchronizes a specific slice within the state
 *
 * To listen for store changes in a window:
 * Call storeSyncService.subscribe() in the window's entryPoint.tsx
 */
storeSyncService.setOptions({
  syncList: ['assistants/', 'settings/', 'llm/', 'selectionStore/', 'note/']
})

const store = configureStore({
  // @ts-ignore store type is unknown
  reducer: persistedReducer as typeof rootReducer,
  middleware: (getDefaultMiddleware) => {
    return getDefaultMiddleware({
      serializableCheck: {
        ignoredActions: [FLUSH, REHYDRATE, PAUSE, PERSIST, PURGE, REGISTER]
      }
    })
      .concat(storeSyncService.createMiddleware())
      .concat(soundscapeActionMiddleware())
  },
  devTools: true
})

export type RootState = ReturnType<typeof rootReducer>
export type AppDispatch = typeof store.dispatch

// f35（W4-P4）：音景单点安装——唯一 AudioContext / 唯一事件适配器入口。
// 只在 renderer store 初始化时调用一次；失败即静默（不阻塞启动）。
try {
  installSoundscape(store as unknown as { getState: () => any; subscribe: (fn: () => void) => () => void })
} catch {
  // fail-safe: soundscape unavailable must not affect app startup
}

export const persistor = persistStore(store, undefined, () => {
  // Initialize notes path after rehydration if empty
  const state = store.getState()
  if (!state.note.notesPath) {
    // Use setTimeout to ensure this runs after the store is fully initialized
    setTimeout(async () => {
      try {
        const info = await window.api.getAppInfo()
        store.dispatch(setNotesPath(info.notesPath))
        logger.info('Initialized notes path on startup:', info.notesPath)
      } catch (error) {
        logger.error('Failed to initialize notes path on startup:', error as Error)
      }
    }, 0)
  }

  // Notify main process that Redux store is ready
  void window.electron?.ipcRenderer?.invoke(IpcChannel.ReduxStoreReady)
  logger.info('Redux store ready, notified main process')
})

export const useAppDispatch = useDispatch.withTypes<AppDispatch>()
export const useAppSelector = useSelector.withTypes<RootState>()
export const useAppStore = useStore.withTypes<typeof store>()
window.store = store

export async function handleSaveData() {
  logger.info('Flushing redux persistor data')
  await persistor.flush()
  logger.info('Flushed redux persistor data')
}

export default store

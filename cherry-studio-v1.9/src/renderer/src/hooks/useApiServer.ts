import { loggerService } from '@logger'
import { useAppDispatch, useAppSelector } from '@renderer/store'
import {
  setApiServerActualPortAction,
  setApiServerRunningAction,
  setBridgeBaseURLAction
} from '@renderer/store/runtime'
import { setApiServerEnabled as setApiServerEnabledAction } from '@renderer/store/settings'
import { useCallback, useEffect, useRef, useState } from 'react'
import { useTranslation } from 'react-i18next'

const logger = loggerService.withContext('useApiServer')

// Module-level single instance subscription to prevent EventEmitter memory leak
// Only one IPC listener will be registered regardless of how many components use this hook
const onReadyCallbacks = new Set<() => void>()
let removeIpcListener: (() => void) | null = null

const ensureIpcSubscribed = () => {
  if (!removeIpcListener) {
    removeIpcListener = window.api.apiServer.onReady(() => {
      onReadyCallbacks.forEach((cb) => cb())
    })
  }
}

const cleanupIpcIfEmpty = () => {
  if (onReadyCallbacks.size === 0 && removeIpcListener) {
    removeIpcListener()
    removeIpcListener = null
  }
}

export const useApiServer = () => {
  const { t } = useTranslation()
  // FIXME: We currently store two copies of the config data in both the renderer and the main processes,
  // which carries the risk of data inconsistency. This should be modified so that the main process stores
  // the data, and the renderer retrieves it.
  const apiServerConfig = useAppSelector((state) => state.settings.apiServer)
  const dispatch = useAppDispatch()

  const apiServerRunning = useAppSelector((state) => state.runtime.apiServerRunning)
  // E60（F14d/SB8·L3）：本实例 API Server 运行时实际口（顺延后的真实绑定口）。
  const apiServerActualPort = useAppSelector((state) => state.runtime.apiServerActualPort)
  // F14d/SB8·F-1（D3）：本实例桥实际 base URL（主进程经 sidecar 解析；渲染层 U6 hook 据此寻址）。
  const bridgeBaseURL = useAppSelector((state) => state.runtime?.bridgeBaseURL ?? null)
  // Is checking the API server status
  const [apiServerLoading, setApiServerLoading] = useState(true)

  const setApiServerRunning = useCallback(
    (running: boolean) => {
      dispatch(setApiServerRunningAction(running))
    },
    [dispatch]
  )

  const setApiServerEnabled = useCallback(
    (enabled: boolean) => {
      dispatch(setApiServerEnabledAction(enabled))
    },
    [dispatch]
  )

  // E60：回填运行时实际口（瞬态覆盖层，不 dispatch settings —— 不写穿持久化期望口）
  const setApiServerActualPort = useCallback(
    (port: number | null) => {
      dispatch(setApiServerActualPortAction(port))
    },
    [dispatch]
  )

  // F14d/SB8·F-1（D3）：回填桥实际 base URL（瞬态覆盖层，不落盘）
  const setBridgeBaseURL = useCallback(
    (url: string | null) => {
      dispatch(setBridgeBaseURLAction(url))
    },
    [dispatch]
  )

  // API Server functions
  const checkApiServerStatus = useCallback(async () => {
    setApiServerLoading(true)
    try {
      const status = await window.api.apiServer.getStatus()
      setApiServerRunning(status.running)
      // E60：`status.config.port` = 主进程 ConfigManager 内存中的**运行时实际口**
      // （syncRuntimePort 在顺延后已更新）；回填为渲染寻址覆盖层，堵「打错口」根因。
      // 未运行时置 null（渲染寻址回退持久化期望口）。
      setApiServerActualPort(status.running ? (status.config?.port ?? null) : null)
      // F14d/SB8·F-1（D3）：回填桥实际 base URL（主进程经 sidecar 解析；null → 渲染层失败关闭）
      setBridgeBaseURL(status.bridgeBaseURL ?? null)
      if (status.running && !apiServerConfig.enabled) {
        setApiServerEnabled(true)
      }
    } catch (error: any) {
      logger.error('Failed to check API server status:', error)
      // 失败关闭：桥 base URL 不可判定 → 置 null（渲染层当轮不请求，下轮重试）
      setBridgeBaseURL(null)
    } finally {
      setApiServerLoading(false)
    }
  }, [
    apiServerConfig.enabled,
    setApiServerEnabled,
    setApiServerActualPort,
    setBridgeBaseURL,
    setApiServerLoading,
    setApiServerRunning
  ])

  const startApiServer = useCallback(async () => {
    if (apiServerLoading) return
    setApiServerLoading(true)
    try {
      const result = await window.api.apiServer.start()
      if (result.success) {
        setApiServerRunning(true)
        setApiServerEnabled(true)
        window.toast.success(t('apiServer.messages.startSuccess'))
      } else {
        window.toast.error(t('apiServer.messages.startError') + result.error)
      }
    } catch (error: any) {
      window.toast.error(t('apiServer.messages.startError') + (error.message || error))
    } finally {
      setApiServerLoading(false)
    }
  }, [apiServerLoading, setApiServerEnabled, setApiServerLoading, setApiServerRunning, t])

  const stopApiServer = useCallback(async () => {
    if (apiServerLoading) return
    setApiServerLoading(true)
    try {
      const result = await window.api.apiServer.stop()
      if (result.success) {
        setApiServerRunning(false)
        setApiServerEnabled(false)
        window.toast.success(t('apiServer.messages.stopSuccess'))
      } else {
        window.toast.error(t('apiServer.messages.stopError') + result.error)
      }
    } catch (error: any) {
      window.toast.error(t('apiServer.messages.stopError') + (error.message || error))
    } finally {
      setApiServerLoading(false)
    }
  }, [apiServerLoading, setApiServerEnabled, setApiServerLoading, setApiServerRunning, t])

  const restartApiServer = useCallback(async () => {
    if (apiServerLoading) return
    setApiServerLoading(true)
    try {
      const result = await window.api.apiServer.restart()
      setApiServerEnabled(result.success)
      if (result.success) {
        await checkApiServerStatus()
        window.toast.success(t('apiServer.messages.restartSuccess'))
      } else {
        window.toast.error(t('apiServer.messages.restartError') + result.error)
      }
    } catch (error) {
      window.toast.error(t('apiServer.messages.restartFailed') + (error as Error).message)
    } finally {
      setApiServerLoading(false)
    }
  }, [apiServerLoading, checkApiServerStatus, setApiServerEnabled, setApiServerLoading, t])

  useEffect(() => {
    void checkApiServerStatus()
  }, [checkApiServerStatus])

  // Use ref to keep the latest checkApiServerStatus without causing re-subscription
  const checkStatusRef = useRef(checkApiServerStatus)
  useEffect(() => {
    checkStatusRef.current = checkApiServerStatus
  })

  // Create stable callback for the single instance subscription
  const handleReady = useCallback(() => {
    logger.info('API server ready event received, checking status')
    void checkStatusRef.current()
  }, [])

  // Listen for API server ready event using single instance subscription
  useEffect(() => {
    ensureIpcSubscribed()
    onReadyCallbacks.add(handleReady)

    return () => {
      onReadyCallbacks.delete(handleReady)
      cleanupIpcIfEmpty()
    }
  }, [handleReady])

  return {
    apiServerConfig,
    apiServerRunning,
    /** E60：本实例运行时实际口（null = 未回填） */
    apiServerActualPort,
    /** F14d/SB8·F-1（D3）：本实例桥实际 base URL（null = 未回填/不可解析） */
    bridgeBaseURL,
    apiServerLoading,
    startApiServer,
    stopApiServer,
    restartApiServer,
    checkApiServerStatus,
    setApiServerEnabled
  }
}

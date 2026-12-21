import { AgentApiClient } from '@renderer/api/agent'
import { useAppSelector } from '@renderer/store'
import { resolveAgentBaseURL } from '@renderer/utils/agentBaseURL'
import { useEffect, useMemo, useState } from 'react'

import { useSettings } from '../useSettings'

/**
 * WP1a（2026-12-02）：apiServer 单一真相源 = 主进程 config。
 *
 * 首启曾出现 renderer store key ≠ 主进程 config key（服务端鉴权读主进程 config）→
 * AgentApiClient 全 403（见 test_reports/ui_trial_20261202/DIAGNOSIS.md §1）。
 * 模块级缓存保存权威 key：init.ts 对账成功后写入；若本 hook 先于对账挂载，则自行
 * 经既有 `apiServer.getStatus` 拉取权威 key 并触发 client 重建（不新增 IPC 通道）。
 * 权威 key 解析前以 store 现值兜底（保持 AgentApiClient 返回类型不变）。
 */
let authoritativeApiKey: string | null = null

export function setAuthoritativeApiServerApiKey(key: string | null): void {
  authoritativeApiKey = key
}

/** 仅测试用：重置模块级权威 key，保证用例隔离。 */
export function resetAuthoritativeApiServerApiKeyForTest(): void {
  authoritativeApiKey = null
}

export const useAgentClient = () => {
  const { apiServer } = useSettings()
  // E60（F14d/SB8·L3）：优先用本实例运行时实际口（顺延后真实绑定口）；缺席回退持久化期望口。
  const actualPort = useAppSelector((state) => state.runtime.apiServerActualPort)
  const [resolvedKey, setResolvedKey] = useState<string | null>(authoritativeApiKey)

  useEffect(() => {
    if (resolvedKey) return
    let alive = true
    void (async () => {
      try {
        const status = await window.api?.apiServer?.getStatus?.()
        const authoritative = status?.config?.apiKey
        if (!alive || !authoritative) return
        setAuthoritativeApiServerApiKey(authoritative)
        setResolvedKey(authoritative)
      } catch {
        // 拉取失败：保留 store 现值（init.ts 对账成功后会再次回写 store）
      }
    })()
    return () => {
      alive = false
    }
  }, [resolvedKey])

  const apiKey = resolvedKey ?? authoritativeApiKey ?? apiServer.apiKey
  return useMemo(
    () =>
      new AgentApiClient({
        baseURL: resolveAgentBaseURL(apiServer, actualPort),
        headers: {
          Authorization: `Bearer ${apiKey}`
        }
      }),
    [apiServer, actualPort, apiKey]
  )
}

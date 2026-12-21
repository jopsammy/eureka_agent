/**
 * f37 H-13b（2026-10-31，V2a 更新；2026-12-14 repo/多实例跟随更新）· Homura-s-gun 薄挂点。
 *
 * - 只读 `settings.madokaEnabled`，交给 `@eureka/hsg-ui` 的 `HsgEntry` 做门控；
 * - trigger（`[data-hsg-trigger]`）与 overlay（`[data-hsg-overlay]`）全部由库负责；
 * - 外层 `HsgHost` 提供 portal host + 局部 error boundary（错误不炸主聊天）；
 * - 不 import 模块13 `ui/react/src`，只经 `@eureka/hsg-ui` alias 消费 dist。
 * - V2a：把「打开锚点文档」交给 IDE 面板（`requestJump({source:'anchor_doc'})`）；
 *   面板未激活时返回 ok:false，页面保持打开并复制路径。
 * - 2026-12-14：当前工程仓 = 活动会话 `accessible_paths[0]`；本实例 HSG baseUrl/port 经
 *   `window.api.eurekaHsg.getInfo()` 获取（多实例 offset），一并传给 `@eureka/hsg-ui`。
 */
import { useCallback, useEffect, useState } from 'react'
import { HsgEntry as HsgUiEntry } from '@eureka/hsg-ui'
import { idePanelStore } from '@ide-panel'
import { useActiveSession } from '@renderer/hooks/agents/useActiveSession'
import { useAppSelector } from '@renderer/store'

import { HsgHost } from './hsgHost'

export interface HsgEntryProps {
  className?: string
}

interface HsgInfoApi {
  getInfo?: () => Promise<{ baseUrl?: string; port?: number }>
}

function readHsgInfoApi(): HsgInfoApi | undefined {
  const api = (window as unknown as { api?: { eurekaHsg?: HsgInfoApi } }).api
  return api?.eurekaHsg
}

const HsgEntry = ({ className }: HsgEntryProps) => {
  const madokaEnabled = useAppSelector((state) => state.settings.madokaEnabled)
  const { session } = useActiveSession()
  const currentRepoRoot = session?.accessible_paths?.[0]?.trim() || undefined
  const [hsgBaseUrl, setHsgBaseUrl] = useState<string | undefined>(undefined)

  useEffect(() => {
    let cancelled = false
    const getInfo = readHsgInfoApi()?.getInfo
    if (typeof getInfo !== 'function') return
    getInfo()
      .then((info) => {
        if (cancelled) return
        if (info && typeof info.baseUrl === 'string' && info.baseUrl.trim()) {
          setHsgBaseUrl(info.baseUrl.trim())
        }
      })
      .catch(() => {
        // 获取失败保持缺省 8779（@eureka/hsg-ui 的向后兼容默认）。
      })
    return () => {
      cancelled = true
    }
  }, [])

  const handleOpenDocument = useCallback((path: string, repoRoot?: string) => {
    if (!idePanelStore.isHostActive()) {
      return { ok: false, reason: 'ide_unavailable' }
    }
    try {
      idePanelStore.requestJump({ path, source: 'anchor_doc', repoRoot })
    } catch {
      return { ok: false, reason: 'jump_failed' }
    }
    return { ok: true }
  }, [])

  return (
    <HsgHost>
      <HsgUiEntry
        madokaEnabled={madokaEnabled}
        className={className}
        onOpenDocument={handleOpenDocument}
        repoRoot={currentRepoRoot}
        hsgBaseUrl={hsgBaseUrl}
      />
    </HsgHost>
  )
}

export default HsgEntry

import type { ApiServerConfig } from '@renderer/types'

/**
 * E60（F14d/SB8·L3，2026-10-02）：渲染层「智能体 API」寻址基址解析。
 *
 * 缺陷背景：dev 实例 API Server 因 23333 被正式版占用而顺延到 23334 后，渲染层仍按
 * Redux 持久化「期望口」（23333）寻址 ⇒ 打错口 ⇒ 智能体页报「Failed to list agents.」。
 *
 * 修复：**优先取本实例运行时实际口**（`apiServerActualPort`，源 = 主进程
 * `ApiServer_GetStatus` 的 `config.port`）；持久化期望口仅作缺省回退。
 * 纯函数、无副作用；`actualPort` 为 null/undefined 时逐位等价改前行为（不劣化）。
 *
 * 变更文档：.trae/documents/20261002_模块0_多开浅隔离与自迭代模式E60E61.md
 */
export const resolveAgentBaseURL = (apiServer: ApiServerConfig, actualPort?: number | null): string => {
  const hasProtocol = apiServer.host.startsWith('http://') || apiServer.host.startsWith('https://')
  const baseHost = hasProtocol ? apiServer.host : `http://${apiServer.host}`
  const port = actualPort ?? apiServer.port
  const portSegment = port ? `:${port}` : ''
  return `${baseHost}${portSegment}`
}

/**
 * DK-2 残余修复（2026-09-26，变更档 20260926_模块0_OB9信号呈现链未随D1归零.md 步骤5）：
 * useU6AwaitingPull 原挂 AgentChat 页面级——UI 停在首页（/）时组件未挂载，
 * 源② publish 帧无订阅者丢失（webContents.send 无监听即丢），面3 r3 非激活档仍红。
 * 本组件把订阅提升到 App 全局层：渲染进程启动即常驻，publish 帧任何页面世界线可达；
 * activeSessionId 从 store 直选（与 AgentChat 原传参同源：runtime.activeAgentId +
 * activeSessionIdMap），「激活时重拉」语义不变。
 */
import { useAppSelector } from '@renderer/store'

import { useU6AwaitingPull } from './useU6AwaitingPull'

export function U6AwaitingGlobalMount(): null {
  const activeSessionId = useAppSelector((state) => {
    const chat = state.runtime.chat
    const agentId = chat.activeAgentId
    return agentId ? (chat.activeSessionIdMap[agentId] ?? null) : null
  })
  useU6AwaitingPull(activeSessionId)
  return null
}

export default U6AwaitingGlobalMount

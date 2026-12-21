import { NotificationQueue } from '@renderer/queue/NotificationQueue'
import type { Notification } from '@renderer/types/notification'
import { isFocused } from '@renderer/utils/window'
import { notification } from 'antd'
import React, { createContext, use, useEffect, useMemo } from 'react'

type NotificationContextType = {
  open: typeof notification.open
  destroy: typeof notification.destroy
}

const typeMap: Record<string, 'info' | 'success' | 'warning' | 'error'> = {
  error: 'error',
  success: 'success',
  warning: 'warning',
  info: 'info',
  progress: 'info',
  action: 'info'
}

const NotificationContext = createContext<NotificationContextType | undefined>(undefined)

export const NotificationProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  // F17 R7-B3 第三枪（2026-10-09）：波普尔消融开关（仅测量用，默认关、零行为变更、可回退）。
  // window.__b3_ablate_notif === 1 ⇒ 不渲染 antd Notifications(rc-notification) contextHolder，且关 showProgress，
  // 用于判定「NotificationProvider/Notifications 是否为常驻整壳重渲基线的承重 setter」。
  // undefined（默认）⇒ 与改前逐字一致（showProgress:true + 渲染 contextHolder）。
  const __b3AblateNotif = (globalThis as { __b3_ablate_notif?: number }).__b3_ablate_notif === 1
  if (__b3AblateNotif) {
    ;(globalThis as { __b3_abl_hit_notif?: number }).__b3_abl_hit_notif =
      ((globalThis as { __b3_abl_hit_notif?: number }).__b3_abl_hit_notif ?? 0) + 1
  }
  const [api, contextHolder] = notification.useNotification({
    stack: {
      threshold: 3
    },
    showProgress: !__b3AblateNotif
  })

  useEffect(() => {
    const queue = NotificationQueue.getInstance()
    const listener = async (notification: Notification) => {
      // 判断是否需要系统通知
      if (notification.channel === 'system' || !isFocused()) {
        void window.api.notification.send(notification)
        return
      }
      return new Promise<void>((resolve) => {
        api.open({
          message: notification.title,
          description:
            notification.message.length > 50 ? notification.message.slice(0, 47) + '...' : notification.message,
          duration: 3,
          placement: 'topRight',
          type: typeMap[notification.type] || 'info',
          key: notification.id,
          onClose: resolve
        })
      })
    }
    queue.subscribe(listener)
    return () => queue.unsubscribe(listener)
  }, [api])

  const value = useMemo(
    () => ({
      open: api.open,
      destroy: api.destroy
    }),
    [api]
  )

  return (
    <NotificationContext value={value}>
      {__b3AblateNotif ? null : contextHolder}
      {children}
    </NotificationContext>
  )
}

export const useNotification = () => {
  const ctx = use(NotificationContext)
  if (!ctx) throw new Error('useNotification must be used within a NotificationProvider')
  return ctx
}

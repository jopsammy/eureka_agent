import { isDev, isWin } from '@main/constant'
import { app } from 'electron'

import { ensureSelfIterationEnv, isSelfIteration, resolveDataRoot } from './apiServer/portSpectrum'
import { getDataPath } from './utils'

// 2026-12-15：prebuilt/生产多开——start_dev.py 对非基线实例（offset≠0/SI）注入
// EUREKA_DEV_USER_DATA，但 prebuilt 非 dev 非 SI 走不进来 → 子与父共用默认 userData
// （单例锁 index.ts 失败退出）。条件补「显式 EUREKA_DEV_USER_DATA 非空」；dev-default/
// 常规启动无该 env ⇒ 基线 userData 不迁移；dev / SI 既有重定向不变。
const explicitDevUserData = (process.env.EUREKA_DEV_USER_DATA ?? '').trim()
if (isDev || isSelfIteration() || explicitDevUserData !== '') {
  // E59（F14d/SB8·L1）：userData 落点交由端口谱解析——env `EUREKA_DEV_USER_DATA` 优先，
  // 否则 default `<userData>Dev`（与改前逐位等价）。E34 多开钩子语义保留。
  // E61（F14d/SB8·L3）：发行版（非 dev）在自迭代模式下**也必须**重定向 userData——
  // 否则与正常实例共用同一 userData（单例锁 index.ts 冲突）。故条件扩为 isDev || 自迭代，
  // 并在重定向前把自迭代数据落点 env 在进程内自应用（保证打包路径也完整两套）。
  // 变更文档：.trae/documents/20261002_模块0_多开浅隔离与自迭代模式E60E61.md
  ensureSelfIterationEnv()
  const baseUserData = app.getPath('userData')
  app.setPath('userData', resolveDataRoot('user_data', { userData: baseUserData }))
}

export const DATA_PATH = getDataPath()

export const titleBarOverlayDark = {
  height: 42,
  color: isWin ? 'rgba(0,0,0,0.02)' : 'rgba(255,255,255,0)',
  symbolColor: '#fff'
}

export const titleBarOverlayLight = {
  height: 42,
  color: 'rgba(255,255,255,0)',
  symbolColor: '#000'
}

global.CHERRYAI_CLIENT_SECRET = import.meta.env.MAIN_VITE_CHERRYAI_CLIENT_SECRET

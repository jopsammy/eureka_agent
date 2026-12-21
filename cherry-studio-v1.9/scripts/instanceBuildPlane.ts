// F21 K5（2026-10-05）：多开实例构建面隔离——env → 构建面派生纯函数。
//
// 根因（.trae/documents/20261005_模块0_多开实例构建面隔离修复.md 第一章）：
// 同仓第二 `npm run dev` 与在跑实例共享两块构建写面——① `out/`（main/preload/proxy
// 一次性构建，emptyOutDir 清空重写）；② renderer deps 缓存 `node_modules/.vite`
// （优化提交改名互换协议）。本模块把「EUREKA_SPECTRUM_OFFSET → per-instance 构建面」
// 的推导收敛为唯一真相源（纯函数，零副作用，可单测），electron.vite.config.ts 消费。
//
// 硬约束：offset 缺失 / 非数 / 为 0（基线实例，start_dev.py 恒注入 '0'）⇒ isolated=false
// 且全部路径字段 undefined —— 消费方按「键不存在」条件 spread，保证默认分支与历史行为
// 逐字节一致（out/ + 默认 cacheDir node_modules/.vite）。
// E5 自迭代无特例：--self-iteration 经 _rp.offset() 推 20000+100i 注入同一 env。
import { resolve } from 'path'

export const INSTANCE_BUILD_PLANE_OFFSET_ENV = 'EUREKA_SPECTRUM_OFFSET'

export interface InstanceBuildPlane {
  /** 解析出的整体偏移（非隔离时恒 0） */
  readonly offset: number
  /** 是否 per-instance 隔离（offset 为非 0 有限整数） */
  readonly isolated: boolean
  /** abs `<rootDir>/out-offset-<N>`——main/preload/renderer/proxy 构建根（隔离时存在） */
  readonly outDir?: string
  /** abs `<rootDir>/node_modules/.vite-offset-<N>`——renderer dev server deps 缓存根（隔离时存在） */
  readonly cacheDir?: string
  /** abs `<outDir>/main/index.js`——electron-vite ELECTRON_ENTRY 覆盖口（隔离时存在） */
  readonly electronEntry?: string
}

export function resolveInstanceBuildPlane(
  env: NodeJS.ProcessEnv,
  rootDir: string
): InstanceBuildPlane {
  const raw = env[INSTANCE_BUILD_PLANE_OFFSET_ENV]
  const offset = raw === undefined ? 0 : Number.parseInt(raw, 10)
  if (!Number.isFinite(offset) || offset === 0) {
    return { offset: 0, isolated: false }
  }
  const outDir = resolve(rootDir, `out-offset-${offset}`)
  return {
    offset,
    isolated: true,
    outDir,
    cacheDir: resolve(rootDir, 'node_modules', `.vite-offset-${offset}`),
    electronEntry: resolve(outDir, 'main', 'index.js')
  }
}

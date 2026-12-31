// Linux 移植补充（2026-12-25）：`clusterIsoLayout` 原为 R9 扁平化后留下的窄 shim，引用
// `../../dist/index.js`（R9 冻结基线，未入库）。仓库无 `dist/index.js`，导致 `pnpm build` 在
// 模块12 失败（Could not resolve "../../dist/index.js"）。
//
// 本实现 = 依据 Windows 1.0.0-o 安装包 `resources/app.asar` → `out/renderer/assets/`
// ClusterTreeTrigger-*.js 中同一函数的冻结实现（minified，语义逐条还原）转写为 TypeScript。
// 输入 VM 结构（`ClusterTreeVM`）与几何常量取自 `clusterIsoGeometry.ts`（与之同批冻结）；
// 标签求解与障碍盒复用 `labelSolver.solveLabelPlacement` / `clusterIsoGeometry.buildClusterIsoObstacles`
// （2026-12-29 review #42：不再保留第二份同算法实现，golden 测试守住逐点一致）。
// 纯函数：零 I/O、零随机/时间源；同输入同输出。
import type { ClusterTreeVM } from './clusterTree'
import { buildClusterIsoObstacles, projectClusterIso } from './clusterIsoGeometry'
import type {
  ClusterIsoBounds,
  ClusterIsoLayout,
  ClusterIsoPoint,
  ClusterIsoProjection
} from './clusterIsoGeometry'
import { solveLabelPlacement } from './labelSolver'

/** 与 base 版 shim 同形：保留公开命名类型（含索引签名），避免破坏性 d.ts 变更。 */
export interface ClusterIsoLayoutOptions {
  baseL?: number
  leafGap?: number
  depthGap?: number
  top?: number
  left?: number
  [key: string]: unknown
}

/**
 * 集群等轴测布局 + 标签求解（R9 冻结 `layoutClusterIso` 的 TS 转写）。
 *
 * 返回与 `ClusterIsoLayout` 同形的对象：`nodes` 含 `ClusterIsoPoint` 全字段（含 labelX/Y/Width），
 * `bounds` 为 cube 与标签的联合包围盒。
 */
export const layoutClusterIso = (
  vm: ClusterTreeVM,
  options?: ClusterIsoLayoutOptions
): ClusterIsoLayout => {
  const projection: ClusterIsoProjection = projectClusterIso(vm, options ?? {})
  const { ordered, raw, leafGap, depthGap, baseL } = projection
  const obstacles = buildClusterIsoObstacles(raw)
  const placed: ClusterIsoPoint[] = []
  const nodes: ClusterIsoPoint[] = ordered.map((id, index) => {
    const rawPoint = raw[index]
    const placement = solveLabelPlacement(
      rawPoint,
      id === vm.rootId,
      obstacles,
      placed,
      obstacles[index]
    )
    const point: ClusterIsoPoint = {
      ...rawPoint,
      ...placement
    }
    placed.push(point)
    return point
  })

  let minX = Infinity
  let minY = Infinity
  let maxX = -Infinity
  let maxY = -Infinity
  for (const p of nodes) {
    const half = 0.866 * p.worldL
    minX = Math.min(minX, p.x - half)
    maxX = Math.max(maxX, p.x + half)
    minY = Math.min(minY, p.y - 1.5 * p.worldL)
    maxY = Math.max(maxY, p.y + 0.5 * p.worldL)
    if (p.labelWidth > 0) {
      minX = Math.min(minX, p.labelX)
      maxX = Math.max(maxX, p.labelX + p.labelWidth)
      minY = Math.min(minY, p.labelY)
      maxY = Math.max(maxY, p.labelY + 16)
    }
  }
  if (!Number.isFinite(minX)) {
    minX = 0
    minY = 0
    maxX = 0
    maxY = 0
  }
  const maxDepth = nodes.reduce((acc, n) => Math.max(acc, n.depth), 0)
  const bounds: ClusterIsoBounds = { minX, minY, maxX, maxY }
  return {
    rootId: vm.rootId,
    nodes,
    maxDepth,
    width: Math.max(1, maxX - minX),
    height: Math.max(1, maxY - minY),
    bounds,
    baseL,
    leafGap,
    depthGap
  }
}

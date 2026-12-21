/**
 * E11 工作根目录路径同步纯函数（f13 T9-F.1）。
 *
 * 单一真相源 = session.accessible_paths；本模块承载两侧写回的纯计算：
 * - normalizeWorkspacePath：路径归一化（\\ → / + 去尾部分隔符），与模块8
 *   idePanelStore.normalizeIdeRootPath 同语义（两侧各自实现，batch5c 合流时可收敛）；
 * - replaceAccessiblePath：顶部标签「切换工程仓」回写——替换当前会话主根
 *   （`accessible_paths = [selected]`，不保留旧 root）；
 * - computeAccessiblePathsWriteback：IDE roots 差集 → accessible_paths 写回
 *   （added 追加 / removed 移除 / EC-7 上下文 roots 排除 / 归一化无差异 = null 不写）。
 */
export function normalizeWorkspacePath(path: string): string {
  return path.replace(/\\/g, '/').replace(/\/+$/, '')
}

/** WP-A（2026-12-14）：切换工程仓 = 替换当前会话主根（不再保留旧 root）。 */
export function replaceAccessiblePath(selected: string): string[] {
  return [selected]
}

/**
 * IDE roots 差集 → accessible_paths 写回计算。
 *
 * @returns 需要写回的新数组；归一化对账无差异（或无可写差异）时返回 null（不写）。
 */
export function computeAccessiblePathsWriteback(
  current: string[],
  prevRoots: string[],
  nextRoots: string[],
  ec7Roots: string[]
): string[] | null {
  const normCur = current.map(normalizeWorkspacePath)
  const ec7 = ec7Roots.map(normalizeWorkspacePath)
  const added = nextRoots.map(normalizeWorkspacePath).filter((r) => !prevRoots.map(normalizeWorkspacePath).includes(r))
  const removed = prevRoots.map(normalizeWorkspacePath).filter((r) => !nextRoots.map(normalizeWorkspacePath).includes(r))
  if (added.length === 0 && removed.length === 0) return null

  // EC-7 上下文 roots 是问答上下文临时面，不回写进权限清单；已在清单中的不重复追加
  const toAppend = added.filter((r) => r && !ec7.includes(r) && !normCur.includes(r))
  const afterRemoval = current.filter((p) => !removed.includes(normalizeWorkspacePath(p)))
  const next = [...afterRemoval, ...toAppend]

  // 幂等断循环：归一化对账与现状一致 → 不写
  const nextNorm = next.map(normalizeWorkspacePath)
  if (nextNorm.length === normCur.length && nextNorm.every((p, i) => p === normCur[i])) return null
  return next
}

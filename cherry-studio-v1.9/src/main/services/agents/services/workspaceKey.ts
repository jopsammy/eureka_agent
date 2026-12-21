/**
 * E62（F14d/SB8/L4）会话工程仓维度——workspace_key 归一化纯函数。
 *
 * 变更档：.trae/documents/20261002_模块0_会话工程仓维度E62.md。
 *
 * 语义（plans/02 §四 T-10 的落地）：
 * - workspace_key = 会话工程根目录指纹 = 归一化后的 accessible_paths[0]；
 * - 归一化 = trim + 反斜杠转正斜杠 + 去尾部多余分隔符 + 盘符小写；
 * - win32 下全路径小写（Windows 文件系统大小写不敏感，`D:\Foo` 与 `d:/foo`
 *   必须归并为同仓）；非 win32 保留路径段大小写（POSIX 大小写敏感，全小写会
 *   误并不同目录），仅盘符字母归一（ POSIX 实无盘符，此分支恒为 no-op）。
 * - 单一真相源在主进程：渲染层/查询侧传原始路径，服务端经本函数归一后比较。
 *
 * 与渲染层 workspacePathsSync.normalizeWorkspacePath 的关系：后者仅做
 * `\\→/` + 去尾分隔符（E11 语义，服务于显示与写回对账），不承担仓指纹职责；
 * 本函数是其超集，两者不合并（合并会把显示路径小写化）。
 */

const WIN32 = process.platform === 'win32'

export function workspaceKeyOf(input: string): string {
  let s = (input ?? '').trim()
  if (s === '') return ''
  // 反斜杠 → 正斜杠（Windows 形态统一）
  s = s.replace(/\\/g, '/')
  // 去尾部多余分隔符（保留 UNC 前导 //：仅去尾）
  s = s.replace(/\/+$/, '')
  // 盘符字母小写（`D:/x` 与 `d:/x` 同仓）
  if (/^[A-Za-z]:($|\/)/.test(s)) {
    s = s[0].toLowerCase() + s.slice(1)
  }
  // win32：文件系统大小写不敏感 → 全路径小写（同仓一致鲁棒性）
  if (WIN32) s = s.toLowerCase()
  return s
}

/** 从 accessible_paths 数组提取工程仓键；空数组/空串 → null（= 默认仓）。 */
export function workspaceKeyFromPaths(paths: string[] | null | undefined): string | null {
  if (!Array.isArray(paths) || paths.length === 0) return null
  const first = (paths[0] ?? '').trim()
  if (first === '') return null
  return workspaceKeyOf(first)
}

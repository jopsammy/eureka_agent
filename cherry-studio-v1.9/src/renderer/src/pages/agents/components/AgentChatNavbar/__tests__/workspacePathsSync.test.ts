/**
 * E11 工作根目录路径同步纯函数判据（f13 T9-F.1 通道 A · 红先证→绿）。
 *
 * 判据覆盖：
 * - normalizeWorkspacePath：\\ → / + 去尾部分隔符；
 * - replaceAccessiblePath：切换工程仓 = 替换当前会话主根（不保留旧 root）；
 * - computeAccessiblePathsWriteback：added 追加 / removed 移除 / EC-7 roots 排除 /
 *   归一化无差异 = null 不写（幂等断循环）。
 */
import { describe, expect, it } from 'vitest'

import {
  computeAccessiblePathsWriteback,
  normalizeWorkspacePath,
  replaceAccessiblePath
} from '../workspacePathsSync'

describe('normalizeWorkspacePath', () => {
  it('反斜杠归一为正斜杠', () => {
    expect(normalizeWorkspacePath('D:\\ws\\proj')).toBe('D:/ws/proj')
  })

  it('去尾部分隔符', () => {
    expect(normalizeWorkspacePath('D:/ws/proj/')).toBe('D:/ws/proj')
    expect(normalizeWorkspacePath('D:\\ws\\proj\\')).toBe('D:/ws/proj')
  })
})

describe('replaceAccessiblePath（WP-A：切换工程仓 = 替换当前会话主根）', () => {
  it('新目录替换为唯一根，不保留旧 root', () => {
    expect(replaceAccessiblePath('D:\\ws\\b')).toEqual(['D:\\ws\\b'])
    expect(replaceAccessiblePath('D:/ws/b')).not.toContain('D:/eureka_agent')
  })
})

describe('computeAccessiblePathsWriteback（IDE roots 差集 → accessible_paths）', () => {
  it('added 追加到尾部', () => {
    expect(computeAccessiblePathsWriteback(['D:/ws/a'], ['D:/ws/a'], ['D:/ws/a', 'D:/ws/ext'], [])).toEqual([
      'D:/ws/a',
      'D:/ws/ext'
    ])
  })

  it('removed 归一化命中即移除', () => {
    expect(
      computeAccessiblePathsWriteback(['D:\\ws\\a', 'D:/ws/ext'], ['D:/ws/a', 'D:/ws/ext'], ['D:/ws/a'], [])
    ).toEqual(['D:\\ws\\a'])
  })

  it('EC-7 上下文 roots 不回写进权限清单', () => {
    expect(computeAccessiblePathsWriteback(['D:/ws/a'], ['D:/ws/a'], ['D:/ws/a', 'D:/ctx/tmp'], ['D:/ctx/tmp'])).toBeNull()
  })

  it('added 已在清单（归一化命中）→ 不写', () => {
    expect(computeAccessiblePathsWriteback(['D:\\ws\\a'], [], ['D:/ws/a'], [])).toBeNull()
  })

  it('无差集 → null（不写）', () => {
    expect(computeAccessiblePathsWriteback(['D:/ws/a'], ['D:/ws/a'], ['D:/ws/a'], [])).toBeNull()
  })
})

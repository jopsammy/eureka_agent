/**
 * soak Wave2a L-BM 纯逻辑单测：SubagentForest 审计日志有界。
 *
 * RED  = 修前：连续 assertCanObserve N(>AUDIT_MAX) 次后 auditLog().length == N（无界）
 * GREEN= 修后：auditLog().length <= AUDIT_MAX
 *
 * 依赖注入全局（config globals:true），不 import vitest，避免 L-BM 无 node_modules 解析问题。
 */
import { SubagentForest } from '../../../../modules/模块12_集群树可视化/src/domain/forest.ts'

// 期望上限（与 forest.ts 的 AUDIT_MAX 对齐）；用本地常量使 RED 是对「无界」的
// 反事实断言，而非修前缺失导出导致的 undefined 错误。
const CAP = 1000

test('forest audit bounded under repeated observe asserts', () => {
  const forest = new SubagentForest()
  forest.register({ id: 'root', parentId: null })
  forest.register({ id: 'child', parentId: 'root' })
  const n = 1500
  for (let i = 0; i < n; i += 1) {
    forest.assertCanObserve('root', 'child')
  }
  const retained = forest.auditLog().length
  expect(retained).toBeLessThanOrEqual(CAP)
  expect(retained).toBeGreaterThan(0)
})

test('forest audit clears on clear()', () => {
  const forest = new SubagentForest()
  forest.register({ id: 'root', parentId: null })
  forest.register({ id: 'child', parentId: 'root' })
  for (let i = 0; i < 10; i += 1) forest.assertCanObserve('root', 'child')
  expect(forest.auditLog().length).toBe(10)
  forest.clear()
  expect(forest.auditLog().length).toBe(0)
})

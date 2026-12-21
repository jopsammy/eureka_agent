/**
 * Verifier's OWN independent forest audit-bound test (not the leaf test).
 * Uses N=2500 (> AUDIT_MAX=1000) and asserts the audit log settles at EXACTLY
 * the cap, plus clear() empties it.
 */
import { SubagentForest } from '../../../modules/模块12_集群树可视化/src/domain/forest.ts'

test('verifier: forest audit settles at exactly AUDIT_MAX under 2500 observes', () => {
  const forest = new SubagentForest()
  forest.register({ id: 'root', parentId: null })
  forest.register({ id: 'child', parentId: 'root' })
  for (let i = 0; i < 2500; i += 1) {
    forest.assertCanObserve('root', 'child')
  }
  const retained = forest.auditLog().length
  expect(retained).toBe(1000)
})

test('verifier: forest audit clears on clear()', () => {
  const forest = new SubagentForest()
  forest.register({ id: 'root', parentId: null })
  forest.register({ id: 'child', parentId: 'root' })
  for (let i = 0; i < 10; i += 1) forest.assertCanObserve('root', 'child')
  expect(forest.auditLog().length).toBe(10)
  forest.clear()
  expect(forest.auditLog().length).toBe(0)
})

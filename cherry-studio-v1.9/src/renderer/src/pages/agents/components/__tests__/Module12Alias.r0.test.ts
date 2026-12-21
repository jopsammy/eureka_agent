import { CLUSTER_TREE_MODULE_STATUS, CLUSTER_TREE_MODULE_VERSION } from '@eureka/cluster-tree'
import { describe, expect, it } from 'vitest'

describe('R0 模块12 薄挂点 alias', () => {
  it('cherry 可解析 @eureka/cluster-tree 源码入口', () => {
    expect(CLUSTER_TREE_MODULE_VERSION).toBe('0.1.0')
    expect(CLUSTER_TREE_MODULE_STATUS).toBe('ready')
  })
})

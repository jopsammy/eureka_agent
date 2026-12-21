// F21 R10 / W9（2026-10-08）【先红后绿】eureka 会话 model 空绑定豁免——
// `CreateSessionRequestSchema`（会话建行校验，main API 边界）与 `CreateAgentRequestSchema`
// （建 agent 校验，已显式豁免 eureka）语义对齐。
//
// 缺陷背景（R10 立案 / W2 finding⑤ + W3 §四-2）：
// 全新实例 eureka agent 行 model=''（F3 设计：核驱动，空绑定合法）→ UI「新建会话」
// 展开 agent（model:''）→ POST 被 `model: z.string().min(1,'Model is required')` 拒绝 400
// → 人类观感「点了半天不给反应」。核 invoke 侧走「kernel fall back to default」（R9-S5
// 已保证核 config 默认模型确定性），Cherry API 层不应成为阻断点。
//
// 判据：
//  - 空 model 的会话建行请求通过 shape 校验（本文件 RED：改前 min(1) 拒绝）；
//  - 非空 model 照常通过；
//  - model 类型缺失仍被拒（string 约束保留，非退化为可选）；
//  - 非 eureka 的空 model 拒绝语义由下游 `BaseService.validateAgentModels → validateModelId('')`
//    保留（见 AgentService.w9model.test.ts 邻域 + SessionService 既有回归面）。
import { describe, expect, it } from 'vitest'

import { CreateSessionRequestSchema } from '../agent'

describe('F21 R10 W9 · eureka 会话 model 空绑定豁免（先红后绿）', () => {
  it('新建会话：空 model 请求通过 shape 校验（eureka 豁免；改前 RED）', () => {
    const result = CreateSessionRequestSchema.safeParse({ model: '', accessible_paths: [] })
    expect(result.success).toBe(true)
  })

  it('新建会话：非空 model 照常通过（不回归）', () => {
    const result = CreateSessionRequestSchema.safeParse({
      model: 'deepseek:deepseek-flash',
      accessible_paths: []
    })
    expect(result.success).toBe(true)
  })

  it('新建会话：model 类型缺失仍被拒（string 约束保留，非可选化）', () => {
    const result = CreateSessionRequestSchema.safeParse({ accessible_paths: [] } as never)
    expect(result.success).toBe(false)
  })
})

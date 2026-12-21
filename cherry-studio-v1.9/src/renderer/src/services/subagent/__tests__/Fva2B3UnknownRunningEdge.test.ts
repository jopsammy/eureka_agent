/**
 * F20 批4-0 通道 A（FV-2）——B3 断点证伪记录：状态机契约无 unknown→running 边。
 *
 * 主档：.trae/documents/20261013_模块0_F20UNKNOWN栖息不达本质调查.md §三 P0（B3）
 * 变更档：.trae/documents/20261013_模块0_F20批4_0通道A证伪测试.md
 *
 * 证伪结构（popper-sword-coding，先红资产）：
 *   - 被证对象 = 真 SubagentStateRegistry（driveTo/ingestBlockStatus/ingestMadokaStatus 真函数，
 *     零 mock）+ 真转移表谓词 isLegalTransition。
 *   - 证伪输入 = cur=unknown（restored 块出生路径经 ingestBlockStatus('unknown') 真实建立）
 *     + 权威 running（反查 {ok:true,status:'running'} 的 ingest 真入口 ingestMadokaStatus）。
 *   - 反事实断言 = 「转移到 running」——现状：契约转移表（subagentState.ts:92，
 *     正本 public/schema/subagent/subagent_state.schema.json）from:['unknown'] 只容
 *     {succeeded,failed,cancelled}；driveTo（:468-473）把 unknown 判终态且 to∉重结算集 ⇒
 *     静默 return cur ⇒ ingestMadokaStatus('running') = 静默 no-op——委派区行投影恒 false。
 *   - 预期 AssertionError（红）= B3 契约无边证伪记录。
 *   - **本文件是批4 修复（刀1③ 契约 s0601 变更）的 RED 基线：契约补边后应翻绿。**
 *
 * 对照锚（证判据非恒真）：unknown→succeeded 边在场（表工作正常、unknown 可逆终态语义成立）
 * ——红不是「unknown 永不可转移」，恰是「唯独缺 running 边」。
 */
import { describe, expect, it } from 'vitest'

import { isLegalTransition, SubagentStateRegistry } from '@renderer/services/subagent/subagentState'

describe('FV-2（B3）：契约无 unknown→running 边——权威 running 注入 = 静默 no-op', () => {
  it('FV-2a 契约层：isLegalTransition(unknown → running) 应为 true——预期红（转移表无该边）', () => {
    // 器械自检（对照锚）：unknown → succeeded 边在场 = 表工作正常、unknown 可逆终态成立
    expect(isLegalTransition('unknown', 'succeeded'), '自检：unknown→succeeded 边在场').toBe(true)

    // ── 反事实断言（B3 契约层证伪记录本体）──────────────────────────────────
    // subagentState.ts:92：from:['unknown'] to:['succeeded','failed','cancelled']——无 running。
    // 正本 = public/schema/subagent/subagent_state.schema.json（SB0① 冻结，只读消费）。
    // 若边存在：未知态获得新权威运行证据应可回运行态（批4 刀1③ 语义）。
    expect(isLegalTransition('unknown', 'running'), 'B3 反事实：unknown→running 应为合法转移').toBe(true)
  })

  it('FV-2b 运行层：ingestMadokaStatus(running) 自 unknown 应转移到 running——预期红（driveTo 静默 return）', () => {
    const reg = new SubagentStateRegistry()
    const sid = 'child-fva2-unknown'

    // cur=unknown 经真实出生路径建立（restored 块 ingest 面，subagentCallbacks:740 同入口）
    reg.ingestBlockStatus(sid, 'unknown')

    // 器械自检（观测先于判定）：记录确实已处于 unknown
    expect(reg.project(sid).state, '自检：记录已为 unknown').toBe('unknown')

    // 权威 running 注入（reconcile/卫生反查/D-4 hook 的同一 ingest 真函数）
    reg.ingestMadokaStatus(sid, 'running')

    // ── 反事实断言（B3 运行层证伪记录本体）──────────────────────────────────
    // subagentState.ts:468-473：isTerminalState('unknown')=true 且 to='running'∉
    // {succeeded,failed,cancelled} ⇒ return cur（静默 no-op）。若断点不存在：
    // 状态应转移到 running、投影回运行桶。
    expect(reg.project(sid).state, 'B3 反事实：权威 running 应驱动 unknown→running').toBe('running')
    expect(reg.isRunning(sid), 'B3 反事实：投影应回运行桶（委派区行读面）').toBe(true)
  })
})

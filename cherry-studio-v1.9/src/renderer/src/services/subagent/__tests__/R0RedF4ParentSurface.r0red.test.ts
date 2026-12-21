/**
 * R0-2（W1-β / G0）红基线：F4 旧「父会话 user 消息」通道 = **违规证据**（R-01/R-02/R-03）。
 *
 * ⚠️ 口径（契约 §1.3 / §5 / §7 G-25）：
 *   旧 F4 曾以「父会话 kernel user 消息命中」判通过 —— 该判据已作废，**只能作违规证据**。
 *   本文件断言的是「终止新路径上父留言通道命中数 = 0」；命中即当前生产违规（RED），
 *   **不存在**「父 user 消息命中 = 通过」的相反判据。
 *
 * 契约真相源：test_reports/f27/v10_3_contract/contract.md §5 R-01/R-02/R-03、
 * fixtures.json F-CORE-C2-SENDPARENT-NEG-01 / F-CORE-C1-CHILD-PARENT-PROMPT-NEG-01。
 *
 * 扫描对象（只读，经 Vite ?raw 载入，不执行）：
 *   - cherry-studio-v1.9/src/renderer/src/pages/agents/hooks/useClusterTreeActions.ts
 *   - cherry-studio-v1.9/src/main/services/agents/services/EurekaAgentService.ts（**终止链 terminateClusterNode 段**）
 *   - modules/模块0_核适配层/f34_eureka_guard.py（parent fallback 段）
 *
 * 口径更新（f24 R9 / 2026-11-07）：`subagent_cluster_actions` 2.0.0 仍把
 * `cluster-send-parent-message` 列为独立合法 invoke（契约 §invokeHandlers / §1.2.0→2.0.0），
 * 只禁止**终止路径**使用它（R-M13-01/02）。旧实现误把 `sendClusterParentMessage` 函数体当
 * 终止段扫描 → 会把合法通道判成违规（stale）。本文件改为只扫描 `terminateClusterNode` 段。
 */
import { describe, expect, it } from 'vitest'

import actionsSrc from '../../../pages/agents/hooks/useClusterTreeActions.ts?raw'
import eurekaSrc from '../../../../../../src/main/services/agents/services/EurekaAgentService.ts?raw'
import guardSrc from '../../../../../../../modules/模块0_核适配层/f34_eureka_guard.py?raw'

const countMatches = (src: string, re: RegExp): number => (src.match(re) ?? []).length

/** 去 TS 注释（只去注释，不改代码——避免注释里的术语把命中数灌水）。 */
const stripTsComments = (src: string): string =>
  src.replace(/\/\*[\s\S]*?\*\//g, '').replace(/^\s*\/\/.*$/gm, '')

/** 去 Python 行注释（保留 docstring；本扫描 token 为标识符，注释去留不改变结论口径）。 */
const stripPyComments = (src: string): string => src.replace(/^\s*#.*$/gm, '')

/** EurekaAgentService 终止链段（terminateClusterNode 函数边界内；不含合法 legacy 父留言通道）。 */
const extractEurekaTerminationRegion = (src: string): string => {
  const start = src.indexOf('export async function terminateClusterNode')
  const end = src.indexOf('export function getRootTerminalRecord')
  if (start < 0 || end <= start) return ''
  return src.slice(start, end)
}

// ============ 断言组（RED 与 GREEN 共用） ============

function assertNoParentMessageSurface(hits: {
  actionsSendParent: number
  eurekaParentPrompt: number
  guardParentFallback: number
}): void {
  expect(hits.actionsSendParent, 'R-01：终止动作面不得有 sendParentMessage / clusterSendParentMessage').toBe(0)
  expect(hits.eurekaParentPrompt, 'R-02：终止父级信号不得走 /api/session/<parent>/prompt').toBe(0)
  expect(hits.guardParentFallback, 'R-01/R-02：f34 parent fallback 通道必须拆除').toBe(0)
}

const observeProduction = () => {
  const actionsCode = stripTsComments(actionsSrc)
  const eurekaRegion = extractEurekaTerminationRegion(stripTsComments(eurekaSrc))
  const guardCode = stripPyComments(guardSrc)
  return {
    hits: {
      actionsSendParent: countMatches(actionsCode, /sendParentMessage|clusterSendParentMessage|parent-message/g),
      eurekaParentPrompt: countMatches(
        eurekaRegion,
        /sendClusterParentMessage|\/api\/session\/[^\s`'"]*\/prompt|parent-message/g
      ),
      guardParentFallback: countMatches(guardCode, /send_parent_message|parent_notification_fallback/g)
    },
    regionLength: eurekaRegion.length
  }
}

const COMPLIANT_HITS = { actionsSendParent: 0, eurekaParentPrompt: 0, guardParentFallback: 0 }

describe('R0-2 红基线：F4 父留言通道（违规证据，非通过判据）', () => {
  it('R0RED-F4-01 F-CORE-C2-SENDPARENT-NEG-01（R-01）：useClusterTreeActions 终止动作面不得暴露父留言', () => {
    const { hits } = observeProduction()
    expect(hits.actionsSendParent, 'R-01：生产仍暴露 sendParentMessage（useClusterTreeActions.ts）').toBe(0)
  })

  it('R0RED-F4-02 F-CORE-C1-CHILD-PARENT-PROMPT-NEG-01（R-02）：EurekaAgentService 终止段不得向父会话 /prompt', () => {
    const { hits, regionLength } = observeProduction()
    expect(regionLength, '自检：terminateClusterNode 终止段确实被提取（观测目标存在）').toBeGreaterThan(0)
    expect(hits.eurekaParentPrompt, 'R-02：终止链仍 POST 父会话 /prompt').toBe(0)
  })

  it('R0RED-F4-03 F-CORE-C2-SENDPARENT-NEG-01（R-01/R-02）：f34 guard 不得有 parent_notification_fallback / send_parent_message', () => {
    const { hits } = observeProduction()
    expect(hits.guardParentFallback, 'R-01/R-02：f34 仍以父 user message 兜底').toBe(0)
  })
})

describe('GREEN 对照：同一扫描断言 + 合规源码（判据可满足）', () => {
  it('R0GREEN-F4-01 零命中断言可满足（无父留言通道的合规实现）', () => {
    assertNoParentMessageSurface(COMPLIANT_HITS)
  })
})

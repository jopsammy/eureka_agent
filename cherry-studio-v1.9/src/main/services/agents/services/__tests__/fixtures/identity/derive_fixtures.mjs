// T9-B.3 A-2 派生脚本：identity 透传测试 fixture 机械派生（禁手写镜像，可复跑）。
//
// 运行：node src/main/services/agents/services/__tests__/fixtures/identity/derive_fixtures.mjs
// 输入（只读实帧资产）：.trae/documents/f13-infra-sweep/evidence/T9B/forensics_frames_round1.json
// 输出：同目录 mapped_frames_round1.json
//
// 派生规则（全部机械变换，逐条可审）：
//  1. 从 bridge_mapped 取每类事件首帧为基底（真实 U0 改前输出形态）。
//  2. 按事件 id 回联 kernel_raw 同 id 帧（U0 _mk_mapped_event 沿用源事件 id，
//     u0_kernel_adapter.py:904-906），把核侧身份字段并入 data——模拟 B.3 修复后
//     U0 的供给形态：part.updated 系取 properties.part.messageID / part.id；
//     delta 系取 properties.messageID / properties.partID。
//  3. tool.failed 实帧缺席（本回合工具成功）——由 tool.success 基底帧做字段级
//     变换（type→tool.failed，data.result→data.error），callID/身份字段保持。
//  4. message.updated 两帧（user + assistant 各一）原样裁剪（properties→data
//     已由桥归一，直接取 bridge_mapped 形态）。

import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
// HERE = cherry-studio-v1.9/src/main/services/agents/services/__tests__/fixtures/identity
// W4 归档迁移（2026-12-22）：f13 raw 证据已外置到仓库外归档根。
const EVIDENCE = 'D:/eureka_agent_archive_20261222/external/archive-raw/trae-documents/f13-infra-sweep/evidence/T9B'
const round1 = JSON.parse(readFileSync(resolve(EVIDENCE, 'forensics_frames_round1.json'), 'utf-8'))

const kernelById = new Map()
for (const entry of round1.kernel_raw) {
  const f = entry.frame
  if (f && f.id) kernelById.set(f.id, f)
}

const bridgeFrames = round1.bridge_mapped.map((e) => e.frame).filter((f) => f && f.type)

function firstOf(type, pred = () => true) {
  const f = bridgeFrames.find((x) => x.type === type && pred(x))
  if (!f) throw new Error(`实帧缺席: ${type}`)
  return structuredClone(f)
}

/** 规则 2：按事件 id 回联核帧，并入身份字段（模拟修复后 U0 供给）。 */
function augmentFromKernel(mapped) {
  const kernel = kernelById.get(mapped.id)
  if (!kernel) throw new Error(`核帧回联失败: ${mapped.id} ${mapped.type}`)
  const props = kernel.properties || {}
  if (kernel.type === 'message.part.updated') {
    const part = props.part || {}
    mapped.data.messageID = part.messageID
    if (part.id) mapped.data.partID = part.id
  } else if (kernel.type === 'message.part.delta') {
    mapped.data.messageID = props.messageID
    mapped.data.partID = props.partID
  }
  return mapped
}

const textStarted = augmentFromKernel(firstOf('session.next.text.started'))
const textEnded = augmentFromKernel(firstOf('session.next.text.ended'))
const reasoningStarted = augmentFromKernel(firstOf('session.next.reasoning.started'))
const reasoningEnded = augmentFromKernel(firstOf('session.next.reasoning.ended'))
const textDelta = augmentFromKernel(firstOf('session.next.text.delta'))
const reasoningDelta = augmentFromKernel(firstOf('session.next.reasoning.delta'))
const toolCalled = augmentFromKernel(firstOf('session.next.tool.called'))
const toolSuccess = augmentFromKernel(firstOf('session.next.tool.success'))

// 规则 3：tool.failed 由 tool.success 基底字段级变换（实帧缺席形态）
const toolFailed = structuredClone(toolSuccess)
toolFailed.type = 'session.next.tool.failed'
toolFailed.data = {
  sessionID: toolSuccess.data.sessionID,
  callID: toolSuccess.data.callID,
  tool: toolSuccess.data.tool,
  input: toolSuccess.data.input,
  error: String(toolSuccess.data.result ?? ''),
  messageID: toolSuccess.data.messageID,
  partID: toolSuccess.data.partID
}
delete toolFailed.data.result

const stepEnded = augmentFromKernel(firstOf('session.next.step.ended'))
const messageUpdatedUser = firstOf('message.updated', (f) => f.data?.info?.role === 'user')
const messageUpdatedAssistant = firstOf('message.updated', (f) => f.data?.info?.role === 'assistant')

const fixture = {
  derivation:
    'derive_fixtures.mjs 机械派生自 forensics_frames_round1.json（规则见脚本头注释 1-4）；禁止手改本文件，改动请改脚本后重跑',
  frames: {
    textStarted,
    textEnded,
    reasoningStarted,
    reasoningEnded,
    textDelta,
    reasoningDelta,
    toolCalled,
    toolSuccess,
    toolFailed,
    stepEnded,
    messageUpdatedUser,
    messageUpdatedAssistant
  }
}

writeFileSync(resolve(HERE, 'mapped_frames_round1.json'), JSON.stringify(fixture, null, 1))
console.log('fixture written:', Object.keys(fixture.frames).length, 'frames')

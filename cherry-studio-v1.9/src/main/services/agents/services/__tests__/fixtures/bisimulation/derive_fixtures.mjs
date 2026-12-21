// T9-B.4 A-3 派生脚本：对拍/竞态/fail-open 测试 fixture 机械派生（禁手写镜像，可复跑）。
//
// 运行：node src/main/services/agents/services/__tests__/fixtures/bisimulation/derive_fixtures.mjs
// 输入（只读实帧资产）：
//   .trae/documents/f13-infra-sweep/evidence/T9B/forensics_frames_round1.json   （实时流实帧）
//   .trae/documents/f13-infra-sweep/evidence/T9B/forensics_frames_history.json  （历史快照实帧）
// 输出（同目录）：
//   mapped_sequence_round1.json            —— 实时腿 mapped 帧序列（身份已回联，模拟 B.3 后 U0 供给）
//   mapped_sequence_noidentity_round1.json —— 同序列机械摘除身份字段（A-3c fail-open 输入，= B.3 前形态）
//   history_records_round1.json            —— 历史腿桥投影响应 {data:[...]}（身份已回联，模拟 B.3 后 _project_message 供给）
//   history_records_noidentity_round1.json —— 原样桥投影（A-3c 历史腿输入，零改写）
//   expected_keys_round1.json              —— 独立反查源：由核实帧机械派生的期望键集（assistant 域 + user 域）
//
// 派生规则（全部机械变换，逐条可审）：
//  1. 实时序列：从 bridge_mapped 取白名单类型帧（message.updated / session.next.text.* /
//     reasoning.* / tool.called|success / step.started|ended），按事件 id 回联 kernel_raw
//     同 id 帧并入身份字段（B.3 同规：part.updated 系取 properties.part.messageID/part.id；
//     delta 系取 properties.messageID/partID）。
//  2. 历史记录：bridge_raw_head 逐记录回联 kernel_raw_head（按 record.id == info.id）；
//     kernel_raw_head 缺席的记录（msg_…dad6b001）回联 round1 kernel_raw 流帧（part.updated
//     携带 part.id/messageID/callID/text）。part 级 join 键：text=text 全文相等、
//     reasoning=id、tool=callID、step-*=type+同型序号。
//  3. noidentity 变体：实时 = 不回联（原始 bridge_mapped 白名单帧，messageID/partID 天然缺席）
//     + message.updated 帧 data.info 内 id/parentID/role 三键机械删除；历史 = bridge_raw_head
//     原样包 {data:[...]} 零改写。
//  4. expected 键集：assistant 域 = 回合消息键 round_<首条 assistant record.id> + 全部
//     assistant part 经 L1 同式派生（text→blk_text_<part.id>、reasoning→blk_thinking_<part.id>、
//     tool→blk_tool_<callID>，step 不产块）；user 域 = user 消息 record.id + user 文本块键
//     （对拍归因登记用，不进 assistant 域判据）。

import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
// HERE = cherry-studio-v1.9/src/main/services/agents/services/__tests__/fixtures/bisimulation
// W4 归档迁移（2026-12-22）：f13 raw 证据已外置到仓库外归档根。
const EVIDENCE = 'D:/eureka_agent_archive_20261222/external/archive-raw/trae-documents/f13-infra-sweep/evidence/T9B'
const round1 = JSON.parse(readFileSync(resolve(EVIDENCE, 'forensics_frames_round1.json'), 'utf-8'))
const history = JSON.parse(readFileSync(resolve(EVIDENCE, 'forensics_frames_history.json'), 'utf-8'))

// ---- 规则 1：实时序列 + 身份回联 --------------------------------------------------

const kernelById = new Map()
for (const entry of round1.kernel_raw) {
  const f = entry.frame
  if (f && f.id) kernelById.set(f.id, f)
}

const LIVE_TYPES = new Set([
  'message.updated',
  'session.next.text.started',
  'session.next.text.delta',
  'session.next.text.ended',
  'session.next.reasoning.started',
  'session.next.reasoning.delta',
  'session.next.reasoning.ended',
  'session.next.tool.called',
  'session.next.tool.success',
  'session.next.step.started',
  'session.next.step.ended'
])

const mappedFrames = round1.bridge_mapped
  .map((e) => e.frame)
  .filter((f) => f && f.type && LIVE_TYPES.has(f.type))

function augmentFromKernel(mapped) {
  const kernel = kernelById.get(mapped.id)
  if (!kernel) throw new Error(`核帧回联失败: ${mapped.id} ${mapped.type}`)
  const props = kernel.properties || {}
  const data = { ...mapped.data }
  if (kernel.type === 'message.part.updated') {
    const part = props.part || {}
    if (part.messageID) data.messageID = part.messageID
    if (part.id && !('textID' in data) && !('reasoningID' in data) && !('callID' in data)) {
      data.partID = part.id
    } else if (part.id && 'callID' in data) {
      data.partID = part.id
    }
  } else if (kernel.type === 'message.part.delta') {
    data.messageID = props.messageID
    data.partID = props.partID
  }
  return { id: mapped.id, type: mapped.type, data }
}

const liveSequence = mappedFrames.map((f) => augmentFromKernel(structuredClone(f)))

// ---- 规则 3a：实时 noidentity 变体 -------------------------------------------------

const liveSequenceNoIdentity = mappedFrames.map((f) => {
  const data = { ...f.data }
  delete data.messageID
  delete data.partID
  if (f.type === 'message.updated' && data.info && typeof data.info === 'object') {
    const info = { ...data.info }
    delete info.id
    delete info.parentID
    delete info.role
    data.info = info
  }
  return { id: f.id, type: f.type, data }
})

// ---- 规则 2：历史记录身份回联 ------------------------------------------------------

const kernelHistoryById = new Map()
for (const rec of history.kernel_raw_head) {
  if (rec?.info?.id) kernelHistoryById.set(rec.info.id, rec)
}

// round1 流帧 part.updated 终态表（part.id → part 载荷；同 id 多帧取后者=更终态）
const streamPartById = new Map()
for (const entry of round1.kernel_raw) {
  const f = entry.frame
  if (f && f.type === 'message.part.updated' && f.properties?.part?.id) {
    streamPartById.set(f.properties.part.id, f.properties.part)
  }
}

/** 在核历史记录 + 流帧两源中查找与桥 content part 对应的核 part（join 键见头注释规则 2）。 */
function joinKernelPart(bridgePart, kernelParts, streamParts, usedKernelIds) {
  const candidates = [...kernelParts, ...streamParts]
  if (bridgePart.type === 'text') {
    return (
      candidates.find(
        (p) => p.type === 'text' && typeof p.text === 'string' && p.text === bridgePart.text && !usedKernelIds.has(p.id)
      ) ?? null
    )
  }
  if (bridgePart.type === 'reasoning') {
    return candidates.find((p) => p.type === 'reasoning' && p.id === bridgePart.id) ?? null
  }
  if (bridgePart.type === 'tool') {
    return candidates.find((p) => p.type === 'tool' && p.callID === bridgePart.id) ?? null
  }
  return null // step-start/step-finish 由调用方按 type+序号补 id/messageID
}

const bridgeRecords = structuredClone(history.bridge_raw_head)
for (const rec of bridgeRecords) {
  const kernelRec = kernelHistoryById.get(rec.id)
  const kernelParts = kernelRec?.parts ?? []
  const streamParts = [...streamPartById.values()].filter((p) => p.messageID === rec.id)
  const usedKernelIds = new Set()
  const stepOrdinal = { 'step-start': 0, 'step-finish': 0 }
  for (const part of rec.content) {
    if (part.type === 'step-start' || part.type === 'step-finish') {
      const sameType = [...kernelParts, ...streamParts].filter((p) => p.type === part.type)
      const k = sameType[stepOrdinal[part.type]++]
      if (k) {
        part.id = k.id
        part.messageID = k.messageID
      }
      continue
    }
    const k = joinKernelPart(part, kernelParts, streamParts, usedKernelIds)
    if (!k) throw new Error(`历史 part 回联失败: record=${rec.id} part=${part.type} id=${part.id ?? '(无)'}`)
    usedKernelIds.add(k.id)
    if (part.type === 'text') {
      part.id = k.id
      part.messageID = k.messageID
    } else if (part.type === 'reasoning') {
      part.messageID = k.messageID
    } else if (part.type === 'tool') {
      part.partID = k.id
      part.messageID = k.messageID
    }
  }
}

const historyRecords = { data: bridgeRecords }
const historyRecordsNoIdentity = { data: structuredClone(history.bridge_raw_head) }

// ---- 规则 4：expected 键集（独立反查源） --------------------------------------------

// 机械派生：首条 assistant / user 消息 id 取自 kernel_raw_head（不硬编码）
const firstAssistantId = history.kernel_raw_head.find((r) => r?.info?.role === 'assistant')?.info?.id
const userId = history.kernel_raw_head.find((r) => r?.info?.role === 'user')?.info?.id
if (!firstAssistantId || !userId) throw new Error('kernel_raw_head 缺 assistant/user 记录')
// user 文本 part（对拍归因登记用）：取自核历史记录 parts（桥投影 fixture 仅含 assistant 头两条）
const kernelUserTextPart = history.kernel_raw_head
  .find((r) => r?.info?.role === 'user')
  ?.parts?.find((p) => p.type === 'text')

const assistantBlockKeys = []
for (const rec of bridgeRecords) {
  if (rec.type !== 'assistant') continue
  for (const part of rec.content) {
    if (part.type === 'text') assistantBlockKeys.push(`blk_text_${part.id}`)
    else if (part.type === 'reasoning') assistantBlockKeys.push(`blk_thinking_${part.id}`)
    else if (part.type === 'tool') assistantBlockKeys.push(`blk_tool_${part.id}`) // id=callID（B-12 归一）
  }
}
const expectedKeys = {
  derivation:
    'derive_fixtures.mjs 机械派生（规则 4：assistant 域=round_<首条 assistant record.id>+part 级 L1 同式键；user 域仅归因登记；legacy=改前公式机械重放）',
  assistantDomain: {
    messageKeys: [`round_${firstAssistantId}`],
    blockKeys: [...assistantBlockKeys].sort()
  },
  userDomain: {
    messageKeys: [userId],
    blockKeys: kernelUserTextPart ? [`blk_text_${kernelUserTextPart.id}`] : []
  },
  kernelMessageIds: {
    user: userId,
    firstAssistant: firstAssistantId,
    secondAssistant: 'msg_0deddad6b0011KkTzPX7W3HxAQ'
  },
  // user 回声块内容真值（实时腿 uuid 残留归因判据；= user 消息 text part 全文）
  userEchoText: kernelUserTextPart?.text ?? null
}

// ---- 规则 5：legacy（改前公式）历史期望——A-3c 历史腿 fail-open 判据 ------------------
// 机械重放改前 kernelMessagesToPersisted 派生公式（round_<r.id> / blk_<r.id>_t<i> /
// blk_tool_<part.id=callID> / blk_thinking_<part.id>，两条 user 间 assistant 合并），
// 输入 = history_records_noidentity（= 改前桥投影形态）。复现口径来源 = 改前代码
// EurekaAgentService.ts:2117/:2086/:2073/:2181（b4_presnap 指纹钉定）。
const legacyMessageKeys = []
const legacyBlockKeys = []
{
  const asc = [...historyRecordsNoIdentity.data].reverse() // 桥投影倒序 → 时间正序
  let roundId = null
  for (const rec of asc) {
    if (rec.type === 'user') {
      roundId = null
      legacyMessageKeys.push(rec.id)
    } else if (rec.type === 'assistant') {
      if (!roundId) {
        roundId = `round_${rec.id}`
        legacyMessageKeys.push(roundId)
      }
      let textIndex = 0
      for (const part of rec.content) {
        if (part.type === 'reasoning') legacyBlockKeys.push(`blk_thinking_${part.id ?? `${rec.id}_r${textIndex}`}`)
        else if (part.type === 'tool') legacyBlockKeys.push(`blk_tool_${part.id}`)
        else if (part.type === 'text') legacyBlockKeys.push(`blk_${rec.id}_t${textIndex++}`)
      }
    }
  }
}
expectedKeys.legacyHistoryExpectation = {
  messageKeys: legacyMessageKeys,
  blockKeys: [...legacyBlockKeys].sort()
}

// ---- 落盘 --------------------------------------------------------------------------

const outs = {
  'mapped_sequence_round1.json': {
    derivation: 'derive_fixtures.mjs 规则 1/3a 机械派生自 forensics_frames_round1.json；禁止手改，改动请改脚本后重跑',
    frames: liveSequence
  },
  'mapped_sequence_noidentity_round1.json': {
    derivation: 'derive_fixtures.mjs 规则 3a：白名单帧不回联 + message.updated info 三键机械删除（= B.3 前供给形态）',
    frames: liveSequenceNoIdentity
  },
  'history_records_round1.json': {
    derivation: 'derive_fixtures.mjs 规则 2：bridge_raw_head 回联 kernel_raw_head + round1 流帧（join 键见脚本头注释）',
    ...historyRecords
  },
  'history_records_noidentity_round1.json': {
    derivation: 'derive_fixtures.mjs 规则 3b：bridge_raw_head 原样零改写',
    ...historyRecordsNoIdentity
  },
  'expected_keys_round1.json': expectedKeys
}

for (const [name, payload] of Object.entries(outs)) {
  writeFileSync(resolve(HERE, name), JSON.stringify(payload, null, 1))
  console.log('written:', name)
}
console.log('assistant block keys:', expectedKeys.assistantDomain.blockKeys)
console.log('live frames:', liveSequence.length, '/ noidentity:', liveSequenceNoIdentity.length)

// T9-B.5 A-4 派生脚本：E6 块序测试 fixture 机械派生（禁手写镜像，可复跑）。
//
// 运行：node src/main/services/agents/services/__tests__/fixtures/blockorder/derive_blockorder_fixtures.mjs
// 输入（只读实帧派生资产， custody chain：forensics_frames_round1.json →
//   fixtures/bisimulation/derive_fixtures.mjs → mapped_sequence_round1.json → 本脚本）：
//   src/main/services/agents/services/__tests__/fixtures/bisimulation/mapped_sequence_round1.json
// 输出（同目录）：
//   mapped_sequence_fail_b5.json    —— 失败实例注入序列（test_design §一 A-4 设计原文：
//                                     text.started A → delta A → tool.called → text.started B →
//                                     delta B，中间无 text.ended A）
//   mapped_sequence_control_b5.json —— 对照序列（含 text.ended A/B 的正常序，修前即绿=器械自检）
//   expected_blockorder_b5.json     —— 独立反查源：期望块序/块键/段局部内容真值
//
// 派生规则（全部机械变换，逐条可审）：
//  1. 模板帧选取（按 type+身份谓词从 mapped_sequence_round1.json 取实帧，禁手写）：
//     MU       = 首条 message.updated 且 info.role==='assistant'（实帧 idx 2 形态）
//     startA   = text.started 且 textID===段一 part.id
//     deltasA  = text.delta 且 partID===段一 part.id（全量 6 帧保序）
//     toolCall = 首帧 tool.called 且 callID===实帧 callID
//     startB   = text.started 且 textID===段三 part.id
//     deltasB  = text.delta 且 partID===段三 part.id（全量 6 帧保序）
//     endA/endB= text.ended 且 textID 分别匹配
//  2. 字段变换（唯一变换，登记在案）：段三（B）实帧归属第二条 assistant 消息
//     （msg_…dad6b001，step 边界后），本批合成**单消息**交错场景（test_design A-4
//     序列不含 step 帧），故 B 系帧 messageID 机械改写为首条 assistant 消息 id；
//     part.id/callID/delta 文本等其余字段原样保留。
//  3. 失败序列 = [MU, startA, deltasA…, toolCall, startB, deltasB…]（删 text.ended A——
//     结构性制造「段 B 到达时段 A 未 ended」的失败时序，forensics §4.3 末段设计）；
//     对照序列 = [MU, startA, deltasA…, endA, toolCall, startB, deltasB…, endB]。
//  4. expected：块键按 L1 同式重述（text→blk_text_<part.id>、tool→blk_tool_<callID>），
//     消息键 round_<首条 assistant record.id>；段局部内容真值 = 各段 delta 机械拼接
//     （= 实帧 text.ended 的 text 全文，双源互证）。

import { readFileSync, writeFileSync } from 'node:fs'
import { dirname, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const HERE = dirname(fileURLToPath(import.meta.url))
const SRC = resolve(HERE, '../bisimulation/mapped_sequence_round1.json')
const frames = JSON.parse(readFileSync(SRC, 'utf-8')).frames

const isType = (f, t) => f.type === t
const A_PART = 'prt_0dedda7730016ivR9h0xPXtT1q' // 实帧段一 part.id
const B_PART = 'prt_0deddb18100162WOurW5y2UTqK' // 实帧段三 part.id
const CALL_ID = 'call_00_efvNKhmkfPdSKMthjkKn6047'

const MU = frames.find(
  (f) => isType(f, 'message.updated') && f.data?.info?.role === 'assistant' && typeof f.data?.info?.id === 'string'
)
if (!MU) throw new Error('assistant message.updated 模板帧缺席')
const FIRST_ASSISTANT_ID = MU.data.info.id

const startA = frames.find((f) => isType(f, 'session.next.text.started') && f.data?.textID === A_PART)
const deltasA = frames.filter((f) => isType(f, 'session.next.text.delta') && f.data?.partID === A_PART)
const toolCall = frames.find((f) => isType(f, 'session.next.tool.called') && f.data?.callID === CALL_ID)
const startB0 = frames.find((f) => isType(f, 'session.next.text.started') && f.data?.textID === B_PART)
const deltasB0 = frames.filter((f) => isType(f, 'session.next.text.delta') && f.data?.partID === B_PART)
const endA = frames.find((f) => isType(f, 'session.next.text.ended') && f.data?.textID === A_PART)
const endB0 = frames.find((f) => isType(f, 'session.next.text.ended') && f.data?.textID === B_PART)

for (const [name, f] of Object.entries({ startA, toolCall, startB0, endA, endB0 })) {
  if (!f) throw new Error(`模板帧缺席: ${name}`)
}
if (deltasA.length === 0 || deltasB0.length === 0) throw new Error('delta 模板帧缺席')

// 规则 2：B 系帧 messageID 归一到首条 assistant 消息（唯一字段变换）
const rehome = (f) => ({ id: f.id, type: f.type, data: { ...f.data, messageID: FIRST_ASSISTANT_ID } })
const startB = rehome(startB0)
const deltasB = deltasB0.map(rehome)
const endB = rehome(endB0)

const partAText = deltasA.map((f) => f.data.delta).join('')
const partBText = deltasB.map((f) => f.data.delta).join('')
// 双源互证：拼接结果须与实帧 text.ended 全文相等
if (endA.data.text !== partAText) throw new Error(`段 A delta 拼接 ≠ text.ended 全文: ${partAText} vs ${endA.data.text}`)
if (endB0.data.text !== partBText) throw new Error(`段 B delta 拼接 ≠ text.ended 全文: ${partBText} vs ${endB0.data.text}`)

const failSeq = [MU, startA, ...deltasA, toolCall, startB, ...deltasB]
const controlSeq = [MU, startA, ...deltasA, endA, toolCall, startB, ...deltasB, endB]

const expected = {
  derivation:
    'derive_blockorder_fixtures.mjs 机械派生（规则 4：L1 同式块键重述 + delta 拼接段内容真值，与实帧 text.ended 双源互证）；禁止手改',
  sessionID: MU.data.sessionID,
  firstAssistantId: FIRST_ASSISTANT_ID,
  messageKey: `round_${FIRST_ASSISTANT_ID}`,
  partA: { partId: A_PART, blockId: `blk_text_${A_PART}`, text: partAText },
  tool: { callID: CALL_ID, partID: toolCall.data.partID, blockId: `blk_tool_${CALL_ID}` },
  partB: { partId: B_PART, blockId: `blk_text_${B_PART}`, text: partBText },
  expectedOrder: [`blk_text_${A_PART}`, `blk_tool_${CALL_ID}`, `blk_text_${B_PART}`]
}

const outs = {
  'mapped_sequence_fail_b5.json': {
    derivation:
      'derive_blockorder_fixtures.mjs 规则 1/2/3：实帧模板裁剪 + B 系 messageID 归一变换 + 删 text.ended A（失败实例结构性构造）；禁止手改',
    frames: failSeq
  },
  'mapped_sequence_control_b5.json': {
    derivation: 'derive_blockorder_fixtures.mjs 规则 1/2/3：实帧模板裁剪 + B 系 messageID 归一变换（含 text.ended A/B 正常序，器械自检对照）；禁止手改',
    frames: controlSeq
  },
  'expected_blockorder_b5.json': expected
}

for (const [name, payload] of Object.entries(outs)) {
  writeFileSync(resolve(HERE, name), JSON.stringify(payload, null, 1))
  console.log('written:', name)
}
console.log('expectedOrder:', expected.expectedOrder)
console.log('fail frames:', failSeq.length, '/ control frames:', controlSeq.length)

/**
 * A-2【T9-B.3】UPC L1 契约层纯函数饱和单测
 *
 * 设计档：.trae/documents/f13-infra-sweep/evidence/T9B/test_design.md §一 A-2
 * 手法库：#5（schema 生成载荷——合法/非法/边界三族全部从核 openapi schema 与实帧
 *   机械派生，禁手写镜像；派生方式 = 本文件运行时读取归档实帧 JSON 并做字段级
 *   裁剪/变换，变换规则逐条注释，可复跑）。
 * 观测面：纯函数输出快照（vitest 断言本身）。基线 = L1 契约定义（期望终态）+
 *   实帧派生期望值（独立反查源 = 核快照 part 集合 forensics_frames_history.json）。
 * 窗口常量：无（同步纯函数，无时间维度断言）。
 *
 * 实帧资产（只读）：
 *   - round1：.trae/documents/f13-infra-sweep/evidence/T9B/forensics_frames_round1.json
 *   - history：.trae/documents/f13-infra-sweep/evidence/T9B/forensics_frames_history.json
 */
import { readFileSync, writeFileSync, mkdirSync } from 'fs';
import { resolve } from 'path';
import { describe, expect, it } from 'vitest';
import { compareBlockOrder, deriveBlockId, deriveBlockOrderAnchor, deriveTurnMessageId, isSameTurnAfterStep, ProjectionContractError, shouldOpenAssistantBlock, STEP_MERGE_FINISH_REASON } from '@shared/projection';
// ---- 实帧资产加载（机械派生源，只读） ------------------------------------------
const EVIDENCE_DIR = resolve(__dirname, '../../../../../.trae/documents/f13-infra-sweep/evidence/T9B');
const ROUND1 = JSON.parse(readFileSync(resolve(EVIDENCE_DIR, 'forensics_frames_round1.json'), 'utf-8'));
const HISTORY = JSON.parse(readFileSync(resolve(EVIDENCE_DIR, 'forensics_frames_history.json'), 'utf-8'));
/** 从 round1 kernel_raw 提取 message.part.updated 帧的 part 载荷（机械裁剪，零改写）。 */
function kernelPartUpdatedParts() {
    return ROUND1.kernel_raw
        .filter((f) => f.frame?.type === 'message.part.updated')
        .map((f) => f.frame.properties.part);
}
/** 从 round1 kernel_raw 提取 message.updated 帧的 info 载荷（role 真值源）。 */
function kernelMessageUpdatedInfos() {
    return ROUND1.kernel_raw
        .filter((f) => f.frame?.type === 'message.updated')
        .map((f) => f.frame.properties.info);
}
/** history 侧核快照 part 集合（独立反查源）：kernel_raw_head[*].parts 拉平。 */
function historySnapshotParts() {
    return HISTORY.kernel_raw_head.flatMap((m) => m.parts);
}
const allStreamParts = kernelPartUpdatedParts();
const msgInfos = kernelMessageUpdatedInfos();
const snapshotParts = historySnapshotParts();
// 实帧锚点（forensics_report §4.2/§4.5 终判值，派生自此处的 part 载荷本身）：
const userEchoPart = allStreamParts.find((p) => p.type === 'text' && p.messageID === 'msg_0dedd9fa0001asbY2vbF4EsRS4');
const textPartA = allStreamParts.find((p) => p.id === 'prt_0dedda7730016ivR9h0xPXtT1q');
const reasoningPart = snapshotParts.find((p) => p.type === 'reasoning');
const toolPart = snapshotParts.find((p) => p.type === 'tool');
const firstAssistantRecordId = 'msg_0dedd9fbd001UiBbhuVad4Oulk';
// 器械自检（I7 等价）：实帧资产形态就位，否则测试本身失效而非产品红。
describe('A-2 器械自检：实帧资产形态', () => {
    it('round1/history 实帧含所需 part 与 message.updated info', () => {
        expect(userEchoPart).toBeTruthy();
        expect(textPartA.type).toBe('text');
        expect(reasoningPart.messageID).toMatch(/^msg/);
        expect(toolPart.callID).toBeTruthy();
        expect(msgInfos.some((i) => i.role === 'user')).toBe(true);
        expect(msgInfos.some((i) => i.role === 'assistant')).toBe(true);
    });
});
// ---- ① 合法族：实帧派生 part 集合的输出矩阵 ------------------------------------
describe('合法族（实帧派生）', () => {
    it('B-8 口径：deriveTurnMessageId = round_<首条 assistant record.id>', () => {
        expect(deriveTurnMessageId(firstAssistantRecordId)).toBe(`round_${firstAssistantRecordId}`);
        // 确定性：同一 record.id 恒同键（双路径对账的单点定义）
        expect(deriveTurnMessageId(firstAssistantRecordId)).toBe(deriveTurnMessageId(firstAssistantRecordId));
    });
    it('B-12 口径：text/reasoning/tool 块键派生（tool 用 callID）', () => {
        expect(deriveBlockId(textPartA)).toBe(`blk_text_${textPartA.id}`);
        expect(deriveBlockId(reasoningPart)).toBe(`blk_thinking_${reasoningPart.id}`);
        expect(deriveBlockId(toolPart)).toBe(`blk_tool_${toolPart.callID}`);
    });
    it('块顺序比较器：按核 part 时间序（含 step 占位的消息 part 序列下标）', () => {
        const assistantParts = HISTORY.kernel_raw_head.find((m) => m.info.role === 'assistant')
            .parts;
        const aText = deriveBlockOrderAnchor(assistantParts, textPartA.id);
        const aTool = deriveBlockOrderAnchor(assistantParts, toolPart.id);
        // 实帧核 part 序：step-start → reasoning → text → tool → step-finish
        expect(compareBlockOrder(aText, aTool)).toBeLessThan(0);
        expect(compareBlockOrder(aTool, aText)).toBeGreaterThan(0);
        expect(compareBlockOrder(aText, deriveBlockOrderAnchor(assistantParts, textPartA.id))).toBe(0);
    });
    it('user 回声口径：role=user 不开 assistant 块；role=assistant 开块', () => {
        // 实帧 user 回声 part 归属 messageID 的 message.updated info.role = user
        const userInfo = msgInfos.find((i) => i.id === userEchoPart.messageID);
        expect(userInfo.role).toBe('user');
        expect(shouldOpenAssistantBlock(userInfo.role)).toBe(false);
        const assistantInfo = msgInfos.find((i) => i.role === 'assistant');
        expect(shouldOpenAssistantBlock(assistantInfo.role)).toBe(true);
    });
    it('turn 粒度单点：step 合并规则（finish=tool-calls 续回合，其余收口）', () => {
        expect(STEP_MERGE_FINISH_REASON).toBe('tool-calls');
        expect(isSameTurnAfterStep('tool-calls')).toBe(true);
        expect(isSameTurnAfterStep('stop')).toBe(false);
        expect(isSameTurnAfterStep('error')).toBe(false);
    });
});
// ---- ② 非法族：schema 违反载荷 → typed error 拒绝（禁静默兜底） -----------------
// 派生规则：对实帧 part 做字段级机械变换（删字段/改前缀/越界），逐条注释。
describe('非法族（实帧机械变换 → typed error）', () => {
    it('缺 messageID → MISSING_MESSAGE_ID', () => {
        const broken = { ...textPartA };
        delete broken.messageID; // 变换：删 required 字段
        expect(() => deriveBlockId(broken)).toThrowError(ProjectionContractError);
        expect(() => deriveBlockId(broken)).toThrowError(expect.objectContaining({ code: 'MISSING_MESSAGE_ID' }));
    });
    it('part.id 前缀不符 ^prt → BAD_ID_PREFIX', () => {
        const broken = { ...textPartA, id: `xxx${textPartA.id.slice(3)}` }; // 变换：毁前缀
        expect(() => deriveBlockId(broken)).toThrowError(expect.objectContaining({ code: 'BAD_ID_PREFIX' }));
    });
    it('messageID 前缀不符 ^msg → BAD_ID_PREFIX', () => {
        const broken = { ...textPartA, messageID: `prt${textPartA.messageID.slice(3)}` };
        expect(() => deriveBlockId(broken)).toThrowError(expect.objectContaining({ code: 'BAD_ID_PREFIX' }));
    });
    it('deriveTurnMessageId：record.id 前缀不符/缺失 → typed error', () => {
        expect(() => deriveTurnMessageId('prt_not_a_message')).toThrowError(expect.objectContaining({ code: 'BAD_ID_PREFIX' }));
        expect(() => deriveTurnMessageId('')).toThrowError(ProjectionContractError);
    });
    it('B-12 边界：tool part 缺 callID → MISSING_CALL_ID 显式拒绝（不降级 part.id）', () => {
        const broken = { ...toolPart };
        delete broken.callID; // 变换：删 callID——历史侧 id=callID 优先双源的病灶形态
        expect(() => deriveBlockId(broken)).toThrowError(expect.objectContaining({ code: 'MISSING_CALL_ID' }));
        // 显式拒绝 ≠ 降级：绝不产出 blk_tool_<part.id> 形态的双源键
        try {
            deriveBlockId(broken);
            expect.unreachable('缺 callID 的 tool part 必须拒绝');
        }
        catch (e) {
            expect(e.code).toBe('MISSING_CALL_ID');
        }
    });
    it('step-start/step-finish 不产块 → NON_BLOCK_PART_KIND', () => {
        const stepStart = snapshotParts.find((p) => p.type === 'step-start');
        const stepFinish = snapshotParts.find((p) => p.type === 'step-finish');
        for (const p of [stepStart, stepFinish]) {
            expect(() => deriveBlockId(p)).toThrowError(expect.objectContaining({ code: 'NON_BLOCK_PART_KIND' }));
        }
    });
    it('field 越界：partIndex 负/非整数 → FIELD_OUT_OF_RANGE', () => {
        expect(() => compareBlockOrder({ partIndex: -1 }, { partIndex: 0 })).toThrowError(expect.objectContaining({ code: 'FIELD_OUT_OF_RANGE' }));
        expect(() => compareBlockOrder({ partIndex: 0.5 }, { partIndex: 0 })).toThrowError(expect.objectContaining({ code: 'FIELD_OUT_OF_RANGE' }));
    });
    it('role 缺失/未知 → UNKNOWN_ROLE（user 回声过滤不得静默放行）', () => {
        expect(() => shouldOpenAssistantBlock(undefined)).toThrowError(expect.objectContaining({ code: 'UNKNOWN_ROLE' }));
        expect(() => shouldOpenAssistantBlock('system')).toThrowError(expect.objectContaining({ code: 'UNKNOWN_ROLE' }));
    });
});
// ---- ③ 边界族 ------------------------------------------------------------------
describe('边界族', () => {
    it('空 part 集：锚定查找 → PART_NOT_FOUND（非静默兜底）', () => {
        expect(() => deriveBlockOrderAnchor([], 'prt_any')).toThrowError(expect.objectContaining({ code: 'PART_NOT_FOUND' }));
    });
    it('单 part：锚定下标 0，与自身比较 = 0', () => {
        const single = [textPartA];
        const a = deriveBlockOrderAnchor(single, textPartA.id);
        expect(a.partIndex).toBe(0);
        expect(compareBlockOrder(a, a)).toBe(0);
    });
    it('同 messageID 多 turn：不同首条 record.id → 不同 round 键；同 id → 恒同键', () => {
        const otherRecordId = 'msg_0deddad6b0011KkTzPX7W3HxAQ'; // 实帧第二条 assistant record
        expect(deriveTurnMessageId(firstAssistantRecordId)).not.toBe(deriveTurnMessageId(otherRecordId));
        expect(deriveTurnMessageId(otherRecordId)).toBe(`round_${otherRecordId}`);
    });
    it('无 time.end 的 text part：键派生与 time 无关（流式开始态合法）', () => {
        const startedOnly = allStreamParts.find((p) => p.type === 'text' && p.id === textPartA.id && !(p.time && 'end' in p.time));
        expect(startedOnly).toBeTruthy();
        expect(deriveBlockId(startedOnly)).toBe(`blk_text_${textPartA.id}`);
    });
});
// ---- 输入矩阵×输出矩阵落盘（A-2 第二落点） ----------------------------------------
describe('饱和矩阵落盘', () => {
    it('写 evidence/T9B/a2_l1_saturation_result.json', () => {
        const matrix = {
            generated_by: 'packages/shared/projection/__tests__/projection.test.ts',
            rerun: 'pnpm vitest run --project shared packages/shared/projection',
            inputs: {
                text_part_id: textPartA.id,
                reasoning_part_id: reasoningPart.id,
                tool_part_id: toolPart.id,
                tool_callID: toolPart.callID,
                first_assistant_record_id: firstAssistantRecordId,
                user_echo_part_id: userEchoPart.id,
                user_echo_role: 'user'
            },
            outputs: {
                turn_message_id: deriveTurnMessageId(firstAssistantRecordId),
                block_id_text: deriveBlockId(textPartA),
                block_id_reasoning: deriveBlockId(reasoningPart),
                block_id_tool: deriveBlockId(toolPart),
                user_echo_opens_block: shouldOpenAssistantBlock('user'),
                assistant_opens_block: shouldOpenAssistantBlock('assistant'),
                step_merge_finish_reason: STEP_MERGE_FINISH_REASON,
                same_turn_after_tool_calls: isSameTurnAfterStep('tool-calls'),
                same_turn_after_stop: isSameTurnAfterStep('stop')
            }
        };
        mkdirSync(EVIDENCE_DIR, { recursive: true });
        writeFileSync(resolve(EVIDENCE_DIR, 'a2_l1_saturation_result.json'), JSON.stringify(matrix, null, 1));
        expect(matrix.outputs.block_id_tool).toBe(`blk_tool_${toolPart.callID}`);
    });
});

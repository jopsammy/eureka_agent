# -*- coding: utf-8 -*-
"""Assemble q3_gap/gap_analysis.json from per-source outputs + manual estimates."""
import json, os

BASE = r'D:\eureka_agent\test_reports\promo_research\q3_gap'
OUT = os.path.join(BASE, 'out')

def load(name):
    with open(os.path.join(OUT, name), encoding='utf-8') as f:
        return json.load(f)

a = load('source_a_v.json')
b = load('source_b_gov.json')
c = load('source_c_coding.json')
d = load('source_d_docs.json')
dc = load('source_d_coding.json')
q = load('source_q_questions.json')
cs = load('source_c_sessions_summary.json')

trae = a['bases']['trae_specs']
eure = a['bases']['eureka_specs']

sources = [
    {
        'id': 'A1_spec_V_dev',
        'name': '开发侧 spec.md 正式 [V] 决策点',
        'total_raw': '1,388 处 [V] 字样 / 257 文件（全 .trae/specs 全部文件，含引用/重复）',
        'total_mid': '252 处 [V] 字样 / 28 个 spec.md',
        'denoised': trae['A_points_total'],
        'denoised_detail': {'A1_table_rows': trae['A1_table_total'], 'A2_inline_gates': trae['A2_inline_total']},
        'estimated_decisions': {'point': trae['A_points_total'], 'range': [60, 80]},
        'method': '解析 spec.md 的 [V] 节点表（表头含 [V]）+ 手工补内联 [V] 闸门；按 spec 去重',
        'confidence': 'high（声明级机器计数）；执行级需再判"已发生/未发生"',
        'note': '1,388→252→69 是"字样→spec.md→唯一决策点"的三级去噪；38 个 spec.md 无 [V]',
    },
    {
        'id': 'A2_spec_V_product',
        'name': '产品侧 .eureka/specs spec.md 正式 [V] 决策点',
        'total_raw': '428 处 / 74 文件（全文件）；.eureka/.anchors/specs 另有 543/62（固定副本，未直读）',
        'total_mid': '54 个 [V] 节点行 / 11 个 spec.md',
        'denoised': 50,
        'denoised_detail': {'excluded_template': 1, 'A1_table_rows': eure['A1_table_total'], 'F701_dual_version_dedupe_est': 6},
        'estimated_decisions': {'point': 50, 'range': [47, 53]},
        'method': '同 A1；剔除 _template；F701 双版本（eureka-prokaryon / F701_eureka-prokaryon）V1/V2/V6 重复，去重后约 47–53',
        'confidence': 'high（声明级）；.anchors 副本未直读（bash 保护），按基线 543/62 记，去重后视为与 .eureka/specs 同源',
    },
    {
        'id': 'B_gov_human',
        'name': '治理台账 human 批准/否决',
        'total_raw': {'ledger_lines': b['ledger_lines'], 'submissions': b['all_submissions'], 'human_event_submissions': b['human_event_submissions'], 'human_events': b['human_events_raw']},
        'denoised': b['funnel']['genuine_nontest'],
        'denoised_detail': b['funnel'],
        'estimated_decisions': {'point': 12, 'range': [8, 20]},
        'method': '按 submission 去重；剔除 skip_human_review(230)/非 human source(28)/机制探针(558)；再对 44 条逐条人工判读（仍含 f13/f42w8/E27/宇宙学等探针）',
        'confidence': 'high（机器漏斗）；genuine 点估计为 medium（人工判读）',
        'note': '860 human 事件 ≈ 885 基线的同口径；绝大多数是机制探针，不构成项目决策',
    },
    {
        'id': 'C1_session_user_msgs',
        'name': '会话库 user 角色消息（top-level 人类面 agent）',
        'total_raw': {'user_role_msgs': c['total_user_role_msgs'], 'top_level_human_sessions': cs['top_level_human_sessions']},
        'denoised': c['extrapolated_real_turns']['point'],
        'denoised_detail': {
            'sample_n': c['sample_n'], 'real_ratio': c['real_ratio'], 'real_ratio_ci95': c['real_ratio_ci95'],
            'probe_ratio': 1 - c['real_ratio'],
            'regex_real_rate_upper': 0.355,
            'regex_crosscheck_note': '强探针正则粗筛 71/200=35.5% 视为真实；人工判读 25% 为下界，故点数偏保守',
            'L2_point': c['extrapolated_L2']['point'], 'L3_point': c['extrapolated_L3']['point'],
        },
        'estimated_decisions': {'point': c['extrapolated_real_turns']['point'], 'range': c['extrapolated_real_turns']['ci95']},
        'method': 'sqlite mode=ro；D:/eureka_agent；parent_id IS NULL；agent∈{eureka,build,Lelouch*,Entelechy,...}；按 session/message id 跨两库去重；200 条随机抽样语义判读（seed=20261207）',
        'confidence': 'medium（抽样外推）；原始计数 high',
        'note': '原始 7,384 中约 75% 是机械活测注入/填充文/治理回传/工具结果回显，非人类决策；另有 300 条 top-level agent=null 的 user 消息未计入（约 +75 真实回合，CI 内）',
    },
    {
        'id': 'Q_question_tool',
        'name': 'question 工具（显式人类裁决卡）',
        'total_raw': {'calls': q['calls'], 'sub_questions_raw': q['sub_questions_raw'], 'distinct_question_texts': q['distinct_question_texts']},
        'denoised': q['distinct_question_texts'],
        'denoised_detail': q,
        'estimated_decisions': {'point': 638, 'range': [550, 900]},
        'method': 'sqlite mode=ro；part.data 含 "tool":"question"；1021 次调用全部 top-level；按问题文本去重 638；子问题 2,531（均值 2.48）',
        'confidence': 'high（机器计数）；L1/L2 语义拆分 medium',
        'note': '该通道 2026-10 才出现（Oct 205 / Nov 723 / Dec 90；Aug+Sep 仅 3）——早期正式裁决不在其中',
    },
    {
        'id': 'D_trae_documents',
        'name': '.trae/documents 变更档',
        'total_raw': {'md': d['total_md'], 'dated': 1396, 'human_marker': d['files_with_human_decision_marker'], 'V_mark': d['files_with_V_mark']},
        'denoised': {'human_led_dated_est': 981, 'docs_per_decision_assumed': [2.4, 3.1]},
        'estimated_decisions': {'point': 330, 'range': [300, 450]},
        'method': '正则（人类主体×决策动词）+ 40 篇抽样人工判读；dated 样本 23/27 为人类主导变更档（85%）；按 2.4–3.1 文档/决策折算',
        'confidence': 'medium',
        'note': '文档层与 314 基本吻合（2.4 doc/决策→409；3.1→316）；不是量级缺口，最多 1.3x',
    },
    {
        'id': 'E_documented_final',
        'name': '现有 Q3 定稿（基线）',
        'total_raw': 314,
        'denoised': 314,
        'estimated_decisions': {'point': 300, 'range': [296, 314]},
        'method': '8 分片 + Phase-1 注册表；独立盲抽验校正 296–307',
        'confidence': 'high（结构自洽、证据 96.3%）；口径=文档化事件，非全人类决策',
    },
]

# contract aliases (source / total / denoised / estimated_decisions / method / confidence)
for _s in sources:
    _s['source'] = _s['id']
    _s['total'] = _s.get('total_raw')

layers = {    'L1_formal': {
        'definition': '[V] 裁决 + 治理事务批准 + 阶段/主线闭合 + 显式裁决卡（approve/choose/authorize）',
        'point': 550, 'range': [420, 750],
        'components': {
            'documented_314': 314,
            'gov_genuine': [8, 20],
            'spec_V_declared': [116, 122],
            'question_calls_formal_share': [0.40, 0.55],
            'question_formal_unlogged_est': [150, 350],
        },
        'precision': '部分精确（314 / 121 [V] / 1,021 calls / 44 gov 可精确）；去重与 formal-share 为估计',
    },
    'L2_directional': {
        'definition': '对话/文档中的人类方向性指令、重定向、否决、范围/优先级裁决（非正式裁决卡）',
        'point': 950, 'range': [650, 1400],
        'components': {
            'conversation_L2_gross': [1152, 1857],
            'overlap_with_L1_assumed': [0.30, 0.45],
            'docs_only_L2': [50, 150],
        },
        'precision': '外推（200 样本；月分层样本不足，Aug/Dec 各仅 1–3 条）',
    },
    'L3_micro': {
        'definition': '单次选择 / 回答 / 确认 / 短问 / 子问题级裁决',
        'point': 1150, 'range': [700, 1650],
        'components': {
            'conversation_L3_gross': [288, 464],
            'question_subquestions_raw': 2531,
            'question_unique_subq_est': [1400, 1800],
            'L3_share_of_question_subq': [0.35, 0.50],
            'documented_sub_options_319': 319,
        },
        'precision': '外推（子问题级语义拆分未逐条判读）',
    },
}

layers['total'] = {
    'point': layers['L1_formal']['point'] + layers['L2_directional']['point'] + layers['L3_micro']['point'],
    'range': [sum(x['range'][0] for x in [layers['L1_formal'], layers['L2_directional'], layers['L3_micro']]),
              sum(x['range'][1] for x in [layers['L1_formal'], layers['L2_directional'], layers['L3_micro']])],
    'multiple_of_314': [round(sum(x['range'][0] for x in [layers['L1_formal'], layers['L2_directional'], layers['L3_micro']]) / 314, 1),
                        round(sum(x['range'][1] for x in [layers['L1_formal'], layers['L2_directional'], layers['L3_micro']]) / 314, 1)],
    'gross_no_dedupe_ceiling': 314 + c['extrapolated_real_turns']['point'] + q['sub_questions_raw'],
    'key_estimate': {'documented_key_41': 41, 'if_sub_decision_granularity': [80, 150],
                     'basis': 'question 卡中建筑级分叉（f39 Q1-Q6 / f26 V3 / f34 A3-E1 / f27 CP-V）被 314 压成少数事件'},
}

gap_structure = [
    {'rank': 1, 'layer': 'L2 对话方向性指令未计入', 'magnitude': '~650–1,400 net', 'evidence': '1,846 genuine human turns (95% CI 1,440–2,321) vs 314'},
    {'rank': 2, 'layer': 'L3 question 子问题级裁决未计入', 'magnitude': '~700–1,650 net', 'evidence': '2,531 sub-questions in 1,021 question calls (Oct–Dec)'},
    {'rank': 3, 'layer': 'L1 question 卡正式裁决未计入/被批压缩', 'magnitude': '~150–350', 'evidence': '83-question single session compressed into few docs events'},
    {'rank': 4, 'layer': '治理批准未计入', 'magnitude': '~8–20', 'evidence': '44 non-probe submissions → ~12 genuine after manual read'},
    {'rank': 5, 'layer': '正式 [V] 未计入/未区分已执行', 'magnitude': '~20–40', 'evidence': '121 declared [V] vs 41 key; many pending, some executed but not in docs'},
    {'rank': 6, 'layer': '文档粒度合并 / 314 本身', 'magnitude': '~300–450 documented', 'evidence': '981 human-led dated docs ÷ 2.4–3.1 ≈ 316–409; 314 is consistent'},
    {'rank': 7, 'layer': '早期时段缺失（Jul31–Aug13 无 session DB）', 'magnitude': '~50–150', 'evidence': 'dev.db starts 2026-08-14; opencode.db 2026-10-04; 314 starts 2026-08-04'},
]

out = {
    'as_of': '2026-12-07',
    'audit_scope': 'independent gap audit of Q3 314 documented decisions',
    'baseline_314': {'total': 314, 'key': 41, 'important': 210, 'routine': 63, 'verified_corrected': [296, 314]},
    'sources': sources,
    'layers': layers,
    'gap_structure': gap_structure,
    'resample_plan': {
        'leaf_count': 8,
        'leaves': [
            {'id': 'R1', 'name': 'question 卡全量去重与 L1/L2/L3 分级', 'input': '1,021 calls / 2,531 sub-q / 638 texts', 'sample': '150 calls', 'criterion': '每条含 date+question+answer+落点；同 session 同主题 ±3d 合并'},
            {'id': 'R2', 'name': '对话 L2 方向性指令', 'input': '1,846 genuine turns (1,440–2,321)', 'sample': '200 (month-stratified)', 'criterion': '指令/重定向/否决/范围；排除探针/填充/治理回显'},
            {'id': 'R3', 'name': '对话 L3 微决策', 'input': '~369 genuine micro turns', 'sample': '150', 'criterion': '确认/单次选择/短问；与 R2 去重'},
            {'id': 'R4', 'name': '治理 genuine 全读', 'input': '44 non-probe submissions', 'sample': '44（全量）', 'criterion': '人工判是否为项目决策；探针剔除'},
            {'id': 'R5', 'name': 'spec [V] 声明 vs 执行', 'input': '121 declared nodes', 'sample': '121（全量）', 'criterion': '状态=已批准/已执行/未发生/不适用'},
            {'id': 'R6', 'name': '变更档 314 对账', 'input': '981 human-led dated docs', 'sample': '100', 'criterion': '文档/决策比；与 314 逐条对账，找漏项'},
            {'id': 'R7', 'name': '早期时段补漏', 'input': 'Jul31–Aug13', 'sample': 'archive/ANCHORSHISTORY/current-note', 'criterion': '日期<2026-08-14 的人类决策'},
            {'id': 'R8', 'name': '跨源统一去重', 'input': 'R1–R7 合并', 'sample': '全量', 'criterion': 'key=(date±3d, topic-signature, object)；L1/L2/L3 标注'},
        ],
        'dedupe_key': 'date±3d + topic signature + object/path',
        'acceptance': '每层给 point + 95% CI；L1 可精确，L2/L3 抽样外推；红先证（同判据能红能绿）',
    },
}

json.dump(out, open(os.path.join(BASE, 'gap_analysis.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('written', os.path.join(BASE, 'gap_analysis.json'))
print('L1', layers['L1_formal']['point'], 'L2', layers['L2_directional']['point'], 'L3', layers['L3_micro']['point'])
print('total', layers['total'])

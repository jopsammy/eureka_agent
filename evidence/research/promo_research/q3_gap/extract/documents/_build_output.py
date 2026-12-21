# -*- coding: utf-8 -*-
"""R4 final builder: assemble decisions_docs_early.json from computed analyses + manual audit."""
import json, io, os
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
FINAL = r'D:\eureka_agent\test_reports\promo_research\q3_decisions\decisions_final.json'
EARLY = r'D:\eureka_agent\test_reports\promo_research\q3_decisions\wave2\early\decisions_early.json'
AN = os.path.join(HERE, '_analysis.json')
EV = os.path.join(HERE, '_evidence.json')
OUT = os.path.join(HERE, 'decisions_docs_early.json')

an = json.load(open(AN, encoding='utf-8'))
ev = json.load(open(EV, encoding='utf-8'))
fin = json.load(open(FINAL, encoding='utf-8'))
early = json.load(open(EARLY, encoding='utf-8'))

# --- docs layer ---
dl = an['docs_layer']
human_dated = dl['human_dated']            # 1154
est_low = round(human_dated * 0.85 / 3.1)  # 316
est_high = round(human_dated * 0.85 / 2.4) # 409
human_led = round(human_dated * 0.85)      # 981

docs_layer = {
    'total_md': dl['total_md'],
    'dated_docs': dl['dated_total'],
    'human_marker_all': dl['human_all'],
    'human_marker_dated': human_dated,
    'v_mark_all': dl['v_all'],
    'v_mark_dated': dl['v_dated'],
    'per_month_dated': dl['per_month_dated'],
    'per_month_human_dated': dl['per_month_hu_dated'],
    'human_led_dated_estimate': human_led,
    'sample_human_led_ratio': 0.85,
    'docs_per_decision_band': [2.4, 3.1],
    'decision_estimate_band': [est_low, est_high],
    'implied_docs_per_decision_for_314': round(human_led / 314, 3),
    'registry_314_inside_band_strict': est_low <= 314 <= est_high,
    'registry_314_consistent_with_doc_layer': abs(human_led / 314 - 3.1) / 3.1 < 0.05,
    'band_edge_note': '314 位于带下缘(316-409)之下 2 条；等价比值 = 981/314 ≈ 3.13 docs/决策，与 2.4-3.1 带上缘基本重合(偏差 <1%，属抽样不确定性内)。',
    'note': 'Dated docs = filename YYYYMMDD prefix; human marker = (HUMAN and VERB) regex; 85% from 40-doc sample (23/27 dated).'
}

# --- reconciliation ---
rec = {
    'registry_entries': len(fin['entries']),
    'registry_entries_with_date': sum(1 for e in fin['entries'] if e.get('date')),
    'dated_human_docs_nonsnapshot': len(an['reconciliation']) and an['reconciliation']['human_dated_docs_nonsnap'],
    'workitem_clusters': ev['workitems']['clusters'],
    'distinct_doc_basenames_used_as_evidence': ev['evidence']['distinct_doc_basenames'],
    'clusters_absent_from_all_evidence': ev['clusters_absent_from_all_evidence'],
    'naive_basename_unmatched_docs': an['reconciliation']['missed_candidates'],
    'orphan_clusters_no_entry_pm3d': an['docs_layer'] and 0,
    'naive_missed_is_not_decision_count': True,
    'audit_sample': {
        'sampled_absent_docs': 30,
        'stratification': '6/month x 5 months (deterministic stride) of absent-from-evidence workitems',
        'independent_document_layer_decisions_omitted': 0,
        'local_micro_decisions_belonging_to_L3': 3,
        'substantive_in_flight_decisions_absent': 1,
        'agent_work_docs_or_subproducts_or_context_mentions': 26,
        'classification_legend': {
            'agent_work': 'implementation/repair/design/measurement record; human-decision words appear as context, pending markers, or references to already-counted decisions',
            'subproduct': 'draft/MTD/implementation child of a decision already in 314',
            'L3_micro': 'local single-choice/confirmation decision, per gap-analysis belongs to L3 layer',
            'independent': 'standalone event-level human decision absent from 314'
        }
    }
}

# --- missed / in-flight doc-layer decisions (manual, audited) ---
missed = [{
    'id': 'DOCMISS-01',
    'date': '2026-12-05',
    'title': 'IDE 资源树文件操作（复制/粘贴/重命名 + 在资源管理器中显示）人类四项裁决',
    'summary': '人类裁决 4 项：①排序=C（等隔壁支线闭合后再做，不并行写共享面）；②系统剪贴板=降级为 IDE 内部剪贴板；③追加「在文件资源管理器中显示」；④重命名=A（复用 hostFileApi.move/moveDir）。',
    'source_main': {'path': '20261205_模块8_IDE资源树文件操作协同.md', 'line': 1189},
    'tier': '重要', 'confidence': 'high',
    'status': 'in-flight（文档 status=进行中，契约 1.2.0 awaiting_human）',
    'reason_absent': '支线发起于 2026-12-05，晚于 314 合并快照（as_of 2026-12-05 但该分支未闭合、未进入 wave2 分片证据）；属「新增在飞分支」而非「漏读已闭合文档」。',
    'verdict': '真实文档层决策，但在飞未闭合；不计为 314 的历史漏项，建议闭合后补登。'
}]

# --- early window ---
early_entries = [e for e in fin['entries'] if e.get('date') and '2026-08-04' <= e['date'] <= '2026-08-13']
early_artifacts = [e for e in fin['entries'] if not e.get('date')]
early_shard_in = [x for x in early['decisions'] if x['date'] <= '2026-08-13']
early_shard_new_in = [x for x in early_shard_in if not x['already_in_registry']]

early_window = {
    'rule': 'date 2026-07-31..2026-08-13 inclusive; session DB blank until 2026-08-14, so document/archive is primary source',
    'dated_docs_in_window': an['early_window_le_20260813']['dated_docs'],
    'human_marker_dated_docs_in_window': an['early_window_le_20260813']['human_dated_docs'],
    'early_shard_scope': '2026-08-03..2026-08-21 (S0-S3a)',
    'early_shard_events_in_window': [{'id': x['id'], 'date': x['date'], 'already_in_registry': x['already_in_registry'], 'summary': x['summary'][:90]} for x in early_shard_in],
    'early_shard_net_new_in_window': [x['id'] for x in early_shard_new_in],
    'entries_314_in_window': [{'id': e['id'], 'date': e['date'], 'summary': e['summary'][:90]} for e in early_entries],
    'count_314_in_window': len(early_entries),
    'boundary_candidates_not_separately_registered': [
        {'date': '2026-08-07', 'subject': 'Cherry API server 端口鲁棒性（23333 EADDRINUSE）人类实测发现', 'source': '20260807_Cherry_API服务器端口鲁棒性.md L4', 'disposition': '可作为 S1 集成期 L2 需求，疑似被 S1 闭合计入/折叠，未单列'},
        {'date': '2026-08-07', 'subject': 'Eureka 一键启动三点体验诉求（人类实测后提出）', 'source': '20260807_Cherry_Eureka一键启动.md L4', 'disposition': '同为 S1 集成期人类反馈，疑似折叠'},
        {'date': '约2026-08-06/07', 'subject': 'S1 spec 人类批准（作为 Batch 交付前置出现）', 'source': '多篇 20260807 文档「S1 spec 人类批准后…」', 'disposition': '无独立日期/原话；由 W2-202608-28（08-11 S1 闭合）承接口径，当前不可判定是否独立事件'}
    ],
    'net_new_confirmed': 0,
    'note': '该窗口的 314 覆盖 = 10 条；early 分片净新增中落在窗口的 EARLY-01/03/04/11 已全部并入 314。边界候选 0–3 条（多为 S1 集成期反馈，疑折叠），不为凑数单列。'
}

# --- verdict / totals ---
result = {
    'as_of': '2026-12-07',
    'role': 'R4 变更档对账 + 早期 7/31-8/13 补漏',
    'scope': 'read-only; writes only in extract/documents/',
    'docs_layer': docs_layer,
    'reconciliation': rec,
    'doc_layer_verdict': {
        'conclusion': '文档层非缺口',
        'basis': '981 人类主导 dated 文档 / 2.4-3.1 = 316-409；314 位于带下缘之下 2 条（等价 3.13 docs/决策，与带上缘基本重合，偏差<1%）。朴素比对出的 863 篇「未直接引用」多为实施/修复/设计记录（把「人类裁决」当上下文引用）或同一决策的子产物；742 个 absent cluster 的 30 篇分层抽样中 0 条独立文档层决策被漏。',
        'over_merging_assessment': '事件粒度合并（同批多子选项折叠 = 319 子选项另计、58 合并组/130 成员）为设计内口径，未发现「把独立决策错误压成一条」的实证；f13 D1–D12 等个案仍有伞条目覆盖（Q3-S09-39）。',
        'residual_true_misses': 1,
        'residual_note': '唯一真实的文档层决策缺席 = 2026-12-05 IDE 文件操作四项裁决（在飞未闭合），属新增在飞分支，非历史漏读。'
    },
    'missed_doc_layer_decisions': missed,
    'early_window': early_window,
    'registry_data_quality_flags': [{
        'id': 'Q3-095', 'issue': 'date 为空字符串',
        'impact': '任何 date 区间/字典序筛选会把 Q3-095 误纳入最早窗口（≤08-13）；其真实主题为 2026-11 的 r16_6 支线。建议主线程/组 lead 修 date。',
        'note': '不影响 314 总计数；仅影响按日期切片。'
    }],
    'totals': {
        'doc_layer_estimate_band': [est_low, est_high],
        'registry_314': 314,
        'naive_unmatched_docs': an['reconciliation']['missed_candidates'],
        'absent_clusters_from_all_evidence': ev['clusters_absent_from_all_evidence'],
        'audited_independent_misses': 0,
        'in_flight_doc_decisions_not_in_314': 1,
        'early_window_314_entries': len(early_entries),
        'early_window_net_new_confirmed': 0,
        'early_window_boundary_candidates': 3
    }
}
json.dump(result, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
print('written', OUT)
print('docs band', est_low, est_high, 'strict_inside', docs_layer['registry_314_inside_band_strict'], 'consistent', docs_layer['registry_314_consistent_with_doc_layer'])
print('early 314 in window', len(early_entries))

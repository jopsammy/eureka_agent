# -*- coding: utf-8 -*-
"""R4 (docs reconciliation + early 7/31-8/13) - read-only analysis.

Outputs:
  - _analysis.json (machine)
  - _analysis_readable.txt (human)
Only reads .trae/documents, .trae/documents/archive, decisions_final.json, decisions_early.json.
Writes only inside this dir.
"""
import glob, os, re, json, datetime

BASE = r'D:\eureka_agent\.trae\documents'
EARLY_DATE_MAX = '20260813'
OUTJ = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_analysis.json')
OUTT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '_analysis_readable.txt')
FINAL = r'D:\eureka_agent\test_reports\promo_research\q3_decisions\decisions_final.json'
EARLY = r'D:\eureka_agent\test_reports\promo_research\q3_decisions\wave2\early\decisions_early.json'
DRAFT = r'D:\eureka_agent\test_reports\promo_research\q3_decisions\decisions_draft.json'

HUMAN = re.compile(r'(人类|用户|使用者|甲方|owner|需求方)')
VERB = re.compile(r'(裁决|批准|授权|否决|驳回|退回|指令|指示|要求修正|要求|决定|拍板|同意|确认|签收|签字|立项|闭合批准|重定向|叫停)')
V_MARK = re.compile(r'\[V\]')
DATE_RE = re.compile(r'^(\d{8})')


def file_date(f):
    m = DATE_RE.match(os.path.basename(f))
    return m.group(1) if m else None


def read(f):
    try:
        return open(f, encoding='utf-8', errors='replace').read()
    except Exception:
        return ''


def first_human_line(t):
    for l in t.splitlines():
        s = l.strip()
        if s and HUMAN.search(s) and VERB.search(s):
            return s[:220]
    return ''


def is_snapshot(f):
    p = f.replace('\\', '/').lower()
    keys = ['/archive/assets/', '/skills_pre/', 'purification_', '/branches/', '/legacy/',
            '/methodology/', 'userdata/', '/baselines/', '_pre_snapshot', '_backup',
            '_pre.md', '.snap']
    return any(k in p for k in keys)


def main():
    files = sorted(glob.glob(BASE + r'\**\*.md', recursive=True))
    total_md = len(files)

    human_all, human_dated, v_all, v_dated, both_dated = [], [], [], [], []
    per_month_all, per_month_dated, per_month_hu = {}, {}, {}
    dated_docs = []  # (date, path, human_led, hasV, snapshot)
    for f in files:
        t = read(f)
        base = os.path.basename(f)
        d = file_date(f)
        if d:
            month = d[:4] + '-' + d[4:6]
            per_month_all[month] = per_month_all.get(month, 0) + 1
        h = bool(HUMAN.search(t) and VERB.search(t))
        v = bool(V_MARK.search(t))
        snap = is_snapshot(f)
        if h:
            human_all.append(f)
            if d:
                human_dated.append(f)
                per_month_hu[d[:4] + '-' + d[4:6]] = per_month_hu.get(d[:4] + '-' + d[4:6], 0) + 1
        if v:
            v_all.append(f)
            if d:
                v_dated.append(f)
        if d:
            per_month_dated[d[:4] + '-' + d[4:6]] = per_month_dated.get(d[:4] + '-' + d[4:6], 0) + 1
            dated_docs.append({'date': d, 'path': f, 'base': base, 'human': h, 'V': v, 'snap': snap})

    dated_total = len(dated_docs)
    hu_dated_nonsnap = [x for x in dated_docs if x['human'] and not x['snap']]
    hu_dated = [x for x in dated_docs if x['human']]

    # ---- decisions_final reference set ----
    fin = json.load(open(FINAL, encoding='utf-8'))
    entries = fin['entries']
    ref_basenames = set()
    ref_paths = []
    for e in entries:
        sm = e.get('source_main') or {}
        p = sm.get('path') or ''
        ref_paths.append(p)
        if p:
            ref_basenames.add(os.path.basename(p.replace('\\', '/')))
    # also count entries whose source_main points into .trae/documents
    doc_backed = [e for e in entries if (e.get('source_main') or {}).get('path', '').endswith('.md')]

    # ---- missed docs: dated human-led docs whose basename not referenced ----
    missed = []
    referenced_hit = []
    for x in hu_dated:
        if x['snap']:
            continue
        if x['base'] in ref_basenames:
            referenced_hit.append(x)
        else:
            t = read(x['path'])
            missed.append({'date': x['date'], 'base': x['base'], 'path': x['path'],
                           'hasV': x['V'], 'quote': first_human_line(t)})

    # monthly breakdown of missed
    missed_by_month = {}
    for m in missed:
        mo = m['date'][:4] + '-' + m['date'][4:6]
        missed_by_month[mo] = missed_by_month.get(mo, 0) + 1

    # ---- early window <= 20260813 ----
    early_dated = [x for x in dated_docs if x['date'] <= EARLY_DATE_MAX]
    early_human = [x for x in early_dated if x['human']]
    early_rows = []
    for x in sorted(early_dated, key=lambda z: (z['date'], z['base'])):
        t = read(x['path'])
        early_rows.append({'date': x['date'], 'base': x['base'], 'human': x['human'],
                           'V': x['V'], 'quote': first_human_line(t) if x['human'] else ''})

    # archive <= window (date in filename)
    archive_files = sorted(glob.glob(BASE + r'\archive\**\*.md', recursive=True))
    arch_early = []
    for f in archive_files:
        d = file_date(f)
        if d and d <= EARLY_DATE_MAX:
            t = read(f)
            if HUMAN.search(t) and VERB.search(t):
                arch_early.append({'date': d, 'base': os.path.basename(f),
                                   'path': f, 'quote': first_human_line(t)})

    early_shard = json.load(open(EARLY, encoding='utf-8'))
    early_decisions = early_shard['decisions']
    early_in_window = [x for x in early_decisions if x['date'].replace('-', '') <= EARLY_DATE_MAX]
    early_out_window = [x for x in early_decisions if x['date'].replace('-', '') > EARLY_DATE_MAX]

    # draft registry (107)
    try:
        draft = json.load(open(DRAFT, encoding='utf-8'))
        draft_n = len(draft.get('entries', draft)) if isinstance(draft, dict) else len(draft)
    except Exception:
        draft_n = None

    result = {
        'as_of': '2026-12-07',
        'docs_layer': {
            'total_md': total_md,
            'human_all': len(human_all),
            'human_dated': len(human_dated),
            'dated_total': dated_total,
            'human_dated_nonsnap': len(hu_dated_nonsnap),
            'v_all': len(v_all),
            'v_dated': len(v_dated),
            'per_month_all': dict(sorted(per_month_all.items())),
            'per_month_dated': dict(sorted(per_month_dated.items())),
            'per_month_hu_dated': dict(sorted(per_month_hu.items())),
            'ratio_human_over_total': round(len(human_all) / max(1, total_md), 4),
        },
        'registry': {
            'final_entries': len(entries),
            'draft_entries': draft_n,
            'entries_doc_md_backed': len(doc_backed),
            'unique_ref_basenames': len(ref_basenames),
        },
        'reconciliation': {
            'human_dated_docs_nonsnap': len(hu_dated_nonsnap),
            'referenced_by_registry': len(referenced_hit),
            'missed_candidates': len(missed),
            'missed_by_month': dict(sorted(missed_by_month.items())),
            'ratio_decisions_per_referenced_doc': round(len(entries) / max(1, len(referenced_hit)), 3),
        },
        'early_window_le_20260813': {
            'dated_docs': len(early_dated),
            'human_dated_docs': len(early_human),
            'dated_doc_rows': early_rows,
            'archive_dated_human_rows': arch_early,
            'early_shard_in_window': early_in_window,
            'early_shard_out_window': [{'id': x['id'], 'date': x['date'], 'summary': x['summary'][:80]} for x in early_out_window],
        },
        'missed_candidates': missed,
    }
    json.dump(result, open(OUTJ, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)

    # readable
    L = []
    L.append('=== DOCS LAYER ===')
    for k, v in result['docs_layer'].items():
        L.append('%s: %s' % (k, v))
    L.append('')
    L.append('=== REGISTRY ===')
    for k, v in result['registry'].items():
        L.append('%s: %s' % (k, v))
    L.append('')
    L.append('=== RECONCILIATION ===')
    for k, v in result['reconciliation'].items():
        if k == 'missed_by_month':
            L.append('missed_by_month: %s' % json.dumps(v, ensure_ascii=False))
        else:
            L.append('%s: %s' % (k, v))
    L.append('')
    L.append('=== EARLY <= 2026-08-13 ===')
    ew = result['early_window_le_20260813']
    L.append('dated_docs: %d ; human_dated_docs: %d' % (ew['dated_docs'], ew['human_dated_docs']))
    L.append('-- dated doc rows --')
    for r in ew['dated_doc_rows']:
        L.append('[%s] human=%s V=%s %s | %s' % (r['date'], r['human'], r['V'], r['base'], r['quote'][:110]))
    L.append('-- archive dated human rows --')
    for r in ew['archive_dated_human_rows']:
        L.append('[%s] %s | %s' % (r['date'], r['base'], r['quote'][:110]))
    L.append('-- early shard in window --')
    for x in ew['early_shard_in_window']:
        L.append('%s %s | %s' % (x['id'], x['date'], x['summary'][:100]))
    L.append('-- early shard out of window --')
    for x in ew['early_shard_out_window']:
        L.append('%s %s | %s' % (x['id'], x['date'], x['summary']))
    L.append('')
    L.append('=== MISSED CANDIDATES (%d) ===' % len(missed))
    for m in missed:
        L.append('[%s] V=%s %s | %s' % (m['date'], m['hasV'], m['base'], m['quote'][:120]))
    open(OUTT, 'w', encoding='utf-8').write('\n'.join(L))
    print('written', OUTJ)
    print('written', OUTT)


if __name__ == '__main__':
    main()

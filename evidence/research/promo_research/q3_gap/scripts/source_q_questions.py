# -*- coding: utf-8 -*-
"""Source Q: explicit question-tool decision prompts (read-only).

The eureka 'question' tool blocks on a human answer; each call = a formal human
decision prompt, each sub-question = a decision point. This channel only appears
from 2026-10 onward (Aug/Sep used docs + chat instead).

Outputs: out/source_q_questions.json
"""
import sqlite3, os, json, collections, hashlib, datetime, time

OUT = r'D:\eureka_agent\test_reports\promo_research\q3_gap\out\source_q_questions.json'
DBS = ['opencode-dev.db', 'opencode.db']
MAX_SECONDS = 240  # code-level wall for read-only audit queries

def ro(name):
    db = os.path.expanduser('~\\.local\\share\\opencode\\' + name)
    con = sqlite3.connect('file:%s?mode=ro' % db.replace('\\', '/'), uri=True, timeout=120)
    con.execute('PRAGMA query_only=1')
    con.execute('PRAGMA busy_timeout=120000')
    t0 = time.time()
    con.set_progress_handler(lambda: 1 if time.time() - t0 > MAX_SECONDS else 0, 10000)
    return con

def main():
    calls = []
    for name in DBS:
        con = ro(name); cur = con.cursor()
        q = ("SELECT p.session_id, p.time_created, p.data, s.agent, s.parent_id "
             "FROM part p JOIN session s ON p.session_id=s.id "
             "WHERE s.directory LIKE 'D:/eureka_agent%' AND p.data LIKE '%\"tool\":\"question\"%'")
        for sid, tc, data, agent, parent in cur.execute(q):
            try:
                o = json.loads(data)
            except Exception:
                continue
            inp = (o.get('state') or {}).get('input') or {}
            qs = inp.get('questions')
            if isinstance(qs, list):
                sub = [(x.get('question', '') if isinstance(x, dict) else str(x)) for x in qs]
            elif qs:
                sub = [str(qs)]
            else:
                sub = []
            calls.append({'session': sid, 'time': tc, 'agent': agent, 'parent': parent,
                          'sub': sub, 'text': ' | '.join(sub)})
        con.close()

    by_month = collections.defaultdict(lambda: {'calls': 0, 'sub': 0, 'texts': set()})
    for c in calls:
        m = datetime.datetime.fromtimestamp(c['time'] / 1000, datetime.timezone.utc).strftime('%Y-%m')
        by_month[m]['calls'] += 1
        by_month[m]['sub'] += len(c['sub'])
        by_month[m]['texts'].add(hashlib.md5(c['text'].encode('utf-8')).hexdigest())

    def dist(k):
        return len({hashlib.md5(c['text'].encode('utf-8')).hexdigest() for c in calls if len(c['sub']) == k})

    subdist = collections.Counter(len(c['sub']) for c in calls)
    result = {
        'calls': len(calls),
        'sub_questions_raw': sum(len(c['sub']) for c in calls),
        'sub_questions_avg': round(sum(len(c['sub']) for c in calls) / max(1, len(calls)), 2),
        'distinct_question_texts': len({hashlib.md5(c['text'].encode('utf-8')).hexdigest() for c in calls}),
        'top_level_calls': sum(1 for c in calls if c['parent'] is None),
        'child_calls': sum(1 for c in calls if c['parent'] is not None),
        'agents': dict(collections.Counter(c['agent'] for c in calls).most_common()),
        'subq_per_call_distribution': dict(sorted(subdist.items())),
        'by_month': {m: {'calls': v['calls'], 'sub_questions': v['sub'], 'distinct_texts': len(v['texts'])}
                     for m, v in sorted(by_month.items())},
        'first_time': min((c['time'] for c in calls), default=None),
        'last_time': max((c['time'] for c in calls), default=None),
    }
    json.dump(result, open(OUT, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
    print(json.dumps(result, ensure_ascii=False, indent=2))

if __name__ == '__main__':
    main()

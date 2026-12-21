import sqlite3, os, json, sys, hashlib

DB = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', 'modules', '模块i_EurekaProkaryon', 'data', 'truth_eureka.db'))
SIDS = ['ses_stoj5bnniesvawpdxjpmjhig', 'ses_wdculmifrxouosqkgpo565da', 'ses_yecuh3uee76auioggggrl7u5']

def load(con, s):
    rows = con.execute("SELECT seq,type,data,appended_at_ms,event_id FROM event WHERE aggregate_id=? ORDER BY seq", (s,)).fetchall()
    return rows

def analyze_session(con, s):
    rows = load(con, s)
    parts = {}   # part_id -> dict
    order = []
    for seq, typ, djson, ts, eid in rows:
        try:
            d = json.loads(djson)
        except Exception:
            continue
        pid = d.get('part_id')
        if not pid:
            continue
        kind = 'text' if 'text' in typ else ('reasoning' if 'reasoning' in typ else typ)
        p = parts.get(pid)
        if p is None:
            p = {'part_id': pid, 'kind': kind, 'deltas': [], 'ended': None,
                 'started_ts': None, 'ended_ts': None}
            parts[pid] = p
            order.append(pid)
        if typ.endswith('.delta'):
            p['deltas'].append({'index': d.get('index'), 'len': len(d.get('text') or ''),
                                'ts': ts, 'seq': seq})
        elif typ.endswith('.started'):
            p['started_ts'] = ts
        elif typ.endswith('.ended'):
            p['ended'] = d
            p['ended_ts'] = ts
    return parts, order

def summarize(parts, order):
    out = []
    for pid in order:
        p = parts[pid]
        ds = sorted(p['deltas'], key=lambda x: (x['index'] if x['index'] is not None else 0, x['seq']))
        n = len(ds)
        lens = [x['len'] for x in ds]
        idxs = [x['index'] for x in ds]
        # interval between 8th and 9th delta (index 7 -> 8)
        gap_8_9 = None
        if n >= 9:
            gap_8_9 = ds[8]['ts'] - ds[7]['ts']
        # also first->last
        span = (ds[-1]['ts'] - ds[0]['ts']) if n >= 1 else None
        ended = p['ended'] or {}
        ended_len = len(ended.get('text') or '')
        ended_chunks = ended.get('chunks')
        sum_delta = sum(lens)
        out.append({
            'part_id': pid, 'kind': p['kind'], 'n_delta': n, 'indexes': idxs,
            'lens': lens, 'gap_8_9_ms': gap_8_9, 'span_ms': span,
            'ended_chunks': ended_chunks, 'ended_len': ended_len,
            'sum_delta': sum_delta, 'sum_eq_ended': (sum_delta == ended_len),
            'first_delta_ts': ds[0]['ts'] if ds else None,
            'last_delta_ts': ds[-1]['ts'] if ds else None,
            'started_ts': p['started_ts'], 'ended_ts': p['ended_ts'],
        })
    return out

def main():
    con = sqlite3.connect('file:' + DB + '?mode=ro', uri=True)
    result = {'db': DB, 'db_size': os.path.getsize(DB), 'sessions': {}}
    for s in SIDS:
        parts, order = analyze_session(con, s)
        sums = summarize(parts, order)
        result['sessions'][s] = sums
    con.close()
    print(json.dumps(result, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()

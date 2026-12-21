import os, json, glob, datetime, csv

rd = os.path.join(os.environ['APPDATA'], 'EurekaAgent', 'blackbox_ring')
rows = []
for f in sorted(glob.glob(os.path.join(rd, 'ring_*.json'))):
    raw = open(f, 'rb').read()
    txt = raw.decode('utf-8-sig', 'replace')
    j = json.loads(txt)
    pb = j.get('processBus') or []
    rnd = next((x for x in pb if isinstance(x, dict) and x.get('member') == 'RND'), None)
    detail = (rnd or {}).get('detail') or {}
    mem = detail.get('memoryKB') or {}
    prob = j.get('rendererProbe') or {}
    meta = j.get('meta') or {}
    tsms = int(os.path.basename(f)[5:-5])
    ts = datetime.datetime.fromtimestamp(tsms / 1000).strftime('%Y-%m-%d %H:%M:%S')
    rows.append({
        'ts': ts, 'ts_ms': tsms, 'file': os.path.basename(f),
        'wsKB': mem.get('workingSetSizeKB'),
        'peakWSKB': mem.get('peakWorkingSetSizeKB'),
        'privateKB': mem.get('privateBytesKB'),
        'rendererCount': detail.get('rendererCount'),
        'activeSessionId': prob.get('activeSessionId'),
        'hydratedAtMs': prob.get('hydratedAtMs'),
        'treePresent': (prob.get('clusterTree') or {}).get('present'),
        'treeOpen': (prob.get('clusterTree') or {}).get('open'),
        'treeNodeCount': (prob.get('clusterTree') or {}).get('nodeCount'),
        'treeNodesLoaded': prob.get('treeNodesLoaded'),
        'editorOpenCount': prob.get('editorOpenCount'),
        'longTaskCount': prob.get('longTaskCount'),
        'longTaskMaxMs': prob.get('longTaskMaxMs'),
        'blankSuspected': prob.get('blankSuspected'),
        'anomalies': [a.get('kind') for a in (((j.get('anomalies') or {}).get('items')) or [])],
        'sessionRingTotalCount': ((j.get('sessionRing') or {}).get('totalCount') if isinstance(j.get('sessionRing'), dict) else None),
        'eventTailDroppedCount': (j.get('eventTail') or {}).get('droppedCount'),
        'envelopeTotalEvents': ((j.get('envelopeMetrics') or {}).get('byteMetric') or {}).get('totalEvents'),
        'metaCapturedAtMs': meta.get('capturedAtMs'),
        'uptimeMs': meta.get('uptimeMs'),
    })

outdir = os.path.dirname(os.path.abspath(__file__))
json_path = os.path.join(outdir, 'ring_memory_series.json')
csv_path = os.path.join(outdir, 'ring_memory_series.csv')
json.dump(rows, open(json_path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2)
cols = list(rows[0].keys()) if rows else []
with open(csv_path, 'w', encoding='utf-8', newline='') as f:
    w = csv.DictWriter(f, fieldnames=cols)
    w.writeheader()
    for r in rows:
        rr = dict(r)
        if isinstance(rr.get('anomalies'), list): rr['anomalies'] = ';'.join(str(x) for x in rr['anomalies'])
        w.writerow(rr)
print('wrote', json_path, csv_path, 'rows', len(rows))
for r in rows:
    if r['wsKB'] is not None and r['ts'] >= '2026-12-17 23:25:00':
        print(r['ts'], 'wsKB=', r['wsKB'], 'peak=', r['peakWSKB'], 'priv=', r['privateKB'], 'rc=', r['rendererCount'],
              'tree=', r['treePresent'], r['treeOpen'], 'nodes=', r['treeNodesLoaded'], 'editor=', r['editorOpenCount'],
              'active=', r['activeSessionId'], 'uptime=', r['uptimeMs'])

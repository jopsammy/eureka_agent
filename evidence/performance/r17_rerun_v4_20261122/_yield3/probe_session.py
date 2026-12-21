import sqlite3, json
db = r'D:\eureka_agent\test_reports\r17\arms\clean\kernel-data-70\truth_eureka.db'
c = sqlite3.connect(db)
sid = 'ses_w4xvbebboosxpykoshygkumx'  # S8-03 tree_short root
print("=== events for", sid, "===")
for r in c.execute("SELECT seq,type,data,appended_at_ms FROM event WHERE aggregate_id=? ORDER BY seq", (sid,)):
    seq, typ, data, ts = r
    d = json.loads(data)
    keys = list(d.keys())
    print(f"\nseq={seq} type={typ} ts={ts} keys={keys}")
    print(json.dumps(d, ensure_ascii=False)[:1200])

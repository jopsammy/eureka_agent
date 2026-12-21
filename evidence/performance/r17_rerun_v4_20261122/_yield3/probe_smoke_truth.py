import json, sqlite3
DB = r'D:\eureka_agent\test_reports\r17\arms\clean\kernel-data-70\truth_eureka.db'
c = sqlite3.connect(DB)
def evs(sid):
    return [(t, json.loads(d), ts) for t, d, ts in c.execute(
        "SELECT type,data,appended_at_ms FROM event WHERE aggregate_id=? ORDER BY seq", (sid,))]
def report(sid, label):
    print("\n=====", label, sid)
    if not c.execute("SELECT 1 FROM event WHERE aggregate_id=? LIMIT 1",(sid,)).fetchone():
        print("  (no events)"); return
    first_task = None
    kids = []
    asst = []
    for t,d,ts in evs(sid):
        if t=='message.assistant':
            names=[x.get('name') for x in (d.get('tool_calls') or [])]
            asst.append((round(ts/1000.0,1), names))
            if first_task is None and 'task' in names: first_task=names.count('task')
        if t=='tool.result' and d.get('name')=='task':
            cc=d.get('content') or {}
            kids.append((d.get('ok'), d.get('error_code'), cc.get('child_session_id')))
    print("  first_turn_task_calls=", first_task)
    print("  asst_msgs(names)=", asst[:8])
    print("  child_results=", kids)
    # children created (parentID==sid)
    nchild = c.execute("SELECT COUNT(*) FROM event WHERE type='session.created' AND json_extract(data,'$.parentID')=?",(sid,)).fetchone()[0]
    print("  session.created with parentID==sid:", nchild)

report('ses_n5irju67x2nun7tcerqqs6ka','SMOKE S1-02 tree_short (node=2@60s)')
report('ses_a7xfpfxed3kebmhaokbv6c2x','SMOKE S2-01 tree_short (node=6@60s)')
report('ses_723fwrc6p7nr2ubzqbgxjftd','SMOKE S1-03 dom_flip (node=10)')

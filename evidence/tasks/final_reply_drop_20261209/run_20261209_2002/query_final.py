# -*- coding: utf-8 -*-
"""Read-only: final run ordering of 2 most recent sessions + readmodel (rm_*) final assistant text."""
import json, sqlite3, io

DB = r"D:\eureka_agent\modules\模块i_EurekaProkaryon\data\truth_eureka.db"
OUT = r"D:\eureka_agent\test_reports\final_reply_drop_20261209\run_20261209_2002\final_run_dump.txt"
uri = "file:" + DB.replace("\\", "/") + "?mode=ro"
con = sqlite3.connect(uri, uri=True, timeout=15); con.row_factory = sqlite3.Row
cur = con.cursor(); buf = io.StringIO()
def p(*a): print(*a, file=buf)

sessions = ["ses_awomc6g3b2yuo5aoainonjsk", "ses_7twusixqewqnzjnddhofu2vg", "ses_slncyg5a6lqkpkwmumla4udh"]
for agg in sessions:
    p(f"\n############ LAST 30 events of {agg} ############")
    evs = list(cur.execute("""SELECT seq,type,appended_at_ms,data FROM event WHERE aggregate_id=? ORDER BY seq DESC LIMIT 30""",(agg,)))
    for e in reversed(evs):
        try: d=json.loads(e['data'])
        except: d={}
        extra=""
        if e['type'] in ('part.text.ended','part.text','message.assistant','session.terminal'):
            t=d.get('text',''); extra=f"text_len={len(t) if isinstance(t,str) else '?'} reason={d.get('reason','')}"
        elif e['type']=='part.text.delta':
            t=d.get('text',''); extra=f"delta_len={len(t) if isinstance(t,str) else '?'}"
        elif e['type']=='session.status': extra=f"status={d.get('status')}"
        p(f"  seq={e['seq']:<5} {e['type']:<22} {e['appended_at_ms']}  {extra}")

p("\n\n=== readmodel tables schema ===")
for t in ('rm_session','rm_message','rm_part','rm_terminal','rm_watermark'):
    p(f"\n-- {t} --")
    cols=[r['name'] for r in cur.execute(f"PRAGMA table_info({t})")]
    p("  cols="+",".join(cols))
    try:
        n=cur.execute(f"SELECT COUNT(*) c FROM {t}").fetchone()['c']; p(f"  rows={n}")
    except Exception as e: p("  err "+repr(e))

p("\n=== rm_part final assistant text per recent session (role=assistant, longest text) ===")
cols=[r['name'] for r in cur.execute("PRAGMA table_info(rm_part)")]
p("  rm_part cols="+",".join(cols))
for agg in sessions:
    try:
        rows=list(cur.execute("SELECT * FROM rm_part WHERE session_id=? ORDER BY rowid DESC LIMIT 6",(agg,)))
        p(f"\n-- {agg} last rm_part rows={len(rows)} --")
        for r in rows:
            d=dict(r)
            t=d.get('text') or ''
            p(f"  part={d.get('part_id')} type={d.get('part_type',d.get('type'))} text_len={len(t) if isinstance(t,str) else '?'} msg={d.get('message_id')}")
    except Exception as e:
        p(f"  query err: {e!r}")
        break

con.close(); open(OUT,'w',encoding='utf-8').write(buf.getvalue()); print("WROTE",OUT)

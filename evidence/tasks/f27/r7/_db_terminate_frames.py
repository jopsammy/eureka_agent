import sqlite3, os, json, datetime, re
p=os.path.expanduser('~/.local/share/opencode/opencode-dev.db')
c=sqlite3.connect('file:'+p+'?mode=ro',uri=True); c.row_factory=sqlite3.Row

def iso(ms):
    if not ms: return None
    return datetime.datetime.fromtimestamp(ms/1000).astimezone().isoformat(timespec="milliseconds")

frames=[]
rows=c.execute("SELECT id,session_id,time_created,data FROM part WHERE data LIKE '%cancelReason%' ORDER BY time_created").fetchall()
print("cancelReason parts:",len(rows))
for r in rows:
    d=json.loads(r['data']); st=d.get('state',{}) if d.get('type')=='tool' else {}
    cr=st.get('metadata',{}).get('cancelReason') if isinstance(st.get('metadata'),dict) else None
    if not cr:
        # sometimes cancelReason nested directly
        cr=st.get('cancelReason')
    term=(cr or {}).get('terminal') if isinstance(cr,dict) else None
    rec={
      "part_id": r['id'], "parent_session": r['session_id'], "part_time_created": iso(r['time_created']),
      "tool": d.get('tool'), "status": st.get('status'),
      "state_time_start": iso((st.get('time') or {}).get('start')),
      "state_time_end": iso((st.get('time') or {}).get('end')),
      "child_session": (st.get('metadata') or {}).get('sessionId'),
      "cancel_reason": cr.get('reason') if isinstance(cr,dict) else None,
      "source": cr.get('source') if isinstance(cr,dict) else None,
      "terminal": term,
      "terminal_confirmedAt_iso_local": None,
    }
    if term and term.get('confirmedAt'):
        try:
            dt=datetime.datetime.fromisoformat(term['confirmedAt'].replace('Z','+00:00')).astimezone()
            rec['terminal_confirmedAt_iso_local']=dt.isoformat(timespec="milliseconds")
            rec['terminal_confirmedAt_ms']=int(dt.timestamp()*1000)
        except Exception as e: rec['parse_err']=str(e)
    frames.append(rec)

with open(r"d:/eureka_agent/test_reports/f27/r7/_db_terminate_frames.json","w",encoding="utf-8") as f:
    json.dump(frames,f,ensure_ascii=False,indent=2)
for fr in frames:
    print(fr['state_time_start'], "end=",fr['state_time_end'], "conf=",fr['terminal_confirmedAt_iso_local'], fr['status'], fr['cancel_reason'], fr['source'])
    print("   parent=",fr['parent_session'],"child=",fr['child_session'],"frame=",(fr['terminal'] or {}).get('frameId'),"note=",(fr['terminal'] or {}).get('note'),"cause=",(fr['terminal'] or {}).get('cause'))

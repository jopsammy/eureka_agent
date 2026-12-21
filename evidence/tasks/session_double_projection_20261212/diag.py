import sqlite3, json, os
BASE=os.path.dirname(os.path.abspath(__file__))
AG=os.path.join(BASE,"db_copies","agents_copy.db"); DI=os.path.join(BASE,"db_copies","sessions_index_copy.db")
la=sqlite3.connect(f"file:{AG}?mode=ro",uri=True); la.row_factory=sqlite3.Row
loc={r["id"]:dict(r) for r in la.execute("SELECT id,agent_session_id,configuration,workspace_key,name FROM sessions").fetchall()}
la.close()
d=sqlite3.connect(f"file:{DI}?mode=ro",uri=True); d.row_factory=sqlite3.Row
live=[dict(r) for r in d.execute("SELECT id,name,workspace_key,agent_session_id,deleted,created_at FROM root_sessions WHERE deleted=0").fetchall()]
allrows=[dict(r) for r in d.execute("SELECT id,name,workspace_key,agent_session_id,deleted FROM root_sessions").fetchall()]
d.close()
def ks(r):
    v=r["agent_session_id"]; return v.strip() if isinstance(v,str) else ""
print("live rows:",len(live),"| all rows:",len(allrows))
print("live with nonempty ks:",sum(1 for r in live if ks(r)))
from collections import Counter
g=Counter(ks(r) for r in live if ks(r))
print("ks present in live:",len(g),"| group size dist:",dict(Counter(g.values())))
dups=[k for k,v in g.items() if v>=2]
print("dup ks groups (>=2):",len(dups))
orphan=[r for r in live if r["id"] not in loc and ks(r)]
print("orphan live rows (id not local, ks nonempty):",len(orphan))
print("orphan names:",Counter((r["name"] or "") for r in orphan))
eureka_live=[r for r in live if (r["name"] or "")=="eureka"]
print("live name=eureka:",len(eureka_live),"| eureka in local:",sum(1 for r in eureka_live if r["id"] in loc))
# deleted eureka rows
de=[r for r in allrows if r["deleted"]==1 and (r["name"] or "")=="eureka"]
print("deleted name=eureka rows:",len(de))
# local mirror rows count, local nonempty ks dup
lks=Counter(ks(r) for r in loc.values() if ks(r))
print("local rows with ks:",sum(1 for r in loc.values() if ks(r)),"| local ks groups>=2:",sum(1 for v in lks.values() if v>=2))
print("local total:",len(loc))
# show dup group memberships
for k in dups:
    mem=[ (r['id'], r['name']) for r in live if ks(r)==k]
    print("DUP", k, mem)

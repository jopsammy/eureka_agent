# -*- coding: utf-8 -*-
import json, os, io, re, difflib
from datetime import date
BASE = r"D:\eureka_agent"
Q3 = os.path.join(BASE, "test_reports", "promo_research", "q3_decisions")
d = json.load(open(os.path.join(Q3, "decisions_final.json"), encoding="utf-8"))
ents = d["entries"]
by = {e["id"]: e for e in ents}

def loose(s):
    s = (s or "").lower()
    return re.sub(r"[`*_#>\[\]\(\)\|—–\-·\s,，。.;；:：/\\]+", "", s)

def bg(x):
    return set(x[k:k+2] for k in range(max(1, len(x)-1)))

ids = sorted(by)
sd = {i: loose(by[i]["summary"]) for i in ids}
dates = {i: by[i].get("date") or "" for i in ids}
pairs = []
for a in range(len(ids)):
    for b in range(a+1, len(ids)):
        ia, ib = ids[a], ids[b]
        sa, sb = sd[ia], sd[ib]
        if len(sa) < 6 or len(sb) < 6:
            continue
        A, B = bg(sa), bg(sb)
        jac = len(A & B)/len(A | B) if (A | B) else 0
        ratio = difflib.SequenceMatcher(None, sa, sb).ratio()
        dd = 999
        try:
            d1 = date(*map(int, dates[ia].split("-"))); d2 = date(*map(int, dates[ib].split("-")))
            dd = abs((d1-d2).days)
        except Exception:
            dd = 999
        samefile = by[ia]["source_main"].get("path") == by[ib]["source_main"].get("path")
        if (dd <= 3 and (jac >= 0.45 or ratio >= 0.55)) or (samefile and (jac >= 0.4 or ratio >= 0.5)) or (jac >= 0.62):
            pairs.append({"a": ia, "b": ib, "dd": dd, "jac": round(jac,3), "ratio": round(ratio,3),
                          "samefile": samefile, "ta": by[ia]["tier"], "tb": by[ib]["tier"],
                          "sum_a": by[ia]["summary"][:100], "sum_b": by[ib]["summary"][:100]})
pairs.sort(key=lambda x: -(x["jac"]+x["ratio"]))
io.open(os.path.join(Q3, "verify", "_dup_relaxed.json"), "w", encoding="utf-8").write(
    json.dumps({"n_pairs": len(pairs), "pairs": pairs}, ensure_ascii=False, indent=1))
print("pairs", len(pairs))
for p in pairs[:25]:
    print(round(p["jac"],2), round(p["ratio"],2), "dd",p["dd"], p["a"],"~",p["b"])

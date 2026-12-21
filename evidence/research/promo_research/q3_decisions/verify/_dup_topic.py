# -*- coding: utf-8 -*-
import json, os, io, re, difflib
BASE = r"D:\eureka_agent"
Q3 = os.path.join(BASE, "test_reports", "promo_research", "q3_decisions")
d = json.load(open(os.path.join(Q3, "decisions_final.json"), encoding="utf-8"))
ents = d["entries"]
by = {e["id"]: e for e in ents}

def normdate(s):
    try:
        from datetime import date
        return date(*map(int, s.split("-")))
    except Exception:
        return None

TOKEN = re.compile(r"(f\d+-?[a-z0-9\-]*|F\d+-?[A-Za-z0-9\-]*|Q3-[A-Za-z0-9\-]+|W2[AB]?-[A-Za-z0-9\-]+|S\d+(?:\.\d+)?|EARLY-\d+)")
# distinctive chinese phrases >=4 chars: extract 4-grams of CJK
CJK = re.compile(r"[\u4e00-\u9fff]{4,}")

def toks(e):
    s = e["summary"] + " " + (e.get("rationale") or "")
    return set(m.group(0) for m in TOKEN.finditer(s))

def cjk_bigrams(e):
    s = re.sub(r"[^\u4e00-\u9fff]", "", e["summary"])
    return set(s[k:k+4] for k in range(max(1, len(s)-3)))

ids = sorted(by)
dt = {i: normdate(by[i].get("date") or "") for i in ids}
TK = {i: toks(by[i]) for i in ids}
CG = {i: cjk_bigrams(by[i]) for i in ids}

cands = []
for a in range(len(ids)):
    for b in range(a+1, len(ids)):
        ia, ib = ids[a], ids[b]
        if dt[ia] is None or dt[ib] is None:
            continue
        dd = abs((dt[ia]-dt[ib]).days)
        if dd > 2:
            continue
        shared_tok = TK[ia] & TK[ib]
        # ignore generic tokens like F-column-only? keep all but require specific
        shared_tok = set(t for t in shared_tok if len(t) >= 3)
        shared_cg = CG[ia] & CG[ib]
        # require either a shared specific token or >=2 shared 4-grams
        if not shared_tok and len(shared_cg) < 2:
            continue
        score = len(shared_tok)*3 + len(shared_cg) + (3 if dd == 0 else 1)
        cands.append({"a": ia, "b": ib, "dd": dd, "score": score,
                      "shared_tok": sorted(shared_tok)[:8],
                      "shared_cg": sorted(shared_cg)[:8],
                      "ta": by[ia]["tier"], "tb": by[ib]["tier"],
                      "sum_a": by[ia]["summary"][:110], "sum_b": by[ib]["summary"][:110]})
cands.sort(key=lambda x: -x["score"])
io.open(os.path.join(Q3, "verify", "_dup_topic.json"), "w", encoding="utf-8").write(
    json.dumps({"n": len(cands), "cands": cands}, ensure_ascii=False, indent=1))
print("topic-candidates:", len(cands))
for c in cands[:30]:
    print(c["score"], "dd", c["dd"], c["a"], "~", c["b"], "|tok:", ",".join(c["shared_tok"][:4]))

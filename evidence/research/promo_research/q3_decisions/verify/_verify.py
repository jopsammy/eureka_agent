# -*- coding: utf-8 -*-
"""Q3 independent blind spot-check: resolve sources, sample, locate quotes, screen duplicates.
Read-only against target artifacts. Writes only into verify/ (scratch + final).
"""
import json, os, io, re, random, collections, difflib

BASE = r"D:\eureka_agent"
Q3 = os.path.join(BASE, "test_reports", "promo_research", "q3_decisions")
VER = os.path.join(Q3, "verify")
os.makedirs(VER, exist_ok=True)
d = json.load(open(os.path.join(Q3, "decisions_final.json"), encoding="utf-8"))
ents = d["entries"]

# ---------- file index (basename -> candidate fullpaths) ----------
ROOTS = [
    os.path.join(BASE, ".trae", "documents"),
    os.path.join(BASE, ".eureka", "documents"),
    os.path.join(BASE, ".trae", "specs"),
    os.path.join(BASE, ".eureka", "specs"),
    os.path.join(BASE, ".eureka", ".anchors", "specs"),
    os.path.join(BASE, "test_reports"),
]
INDEX = collections.defaultdict(list)
for root in ROOTS:
    if not os.path.isdir(root):
        continue
    for dp, dn, fns in os.walk(root):
        if "promo_research" in dp.replace("\\", "/"):
            continue
        for fn in fns:
            if fn.lower().endswith((".md", ".json", ".jsonl")):
                INDEX[fn].append(os.path.join(dp, fn))
# root docs
for rn in ("current-note.md", "ANCHORSHISTORY.md"):
    p = os.path.join(BASE, rn)
    if os.path.exists(p):
        INDEX[rn].append(p)


def resolve(path):
    """Return (fullpath|None, note)."""
    p = path.strip()
    # absolute
    if re.match(r"^[A-Za-z]:[\\/]", p):
        return (p, "absolute") if os.path.exists(p) else (None, "absolute_missing")
    pl = p.replace("\\", "/")
    # directory-ish / doc reference forms
    m = re.search(r"(current-note\.(?:md)?|current-note)", pl)
    if pl.lower().startswith("current-note"):
        fp = os.path.join(BASE, "current-note.md")
        return (fp, "current-note") if os.path.exists(fp) else (None, "cn_missing")
    if pl.lower().startswith("anchorshistory"):
        fp = os.path.join(BASE, "ANCHORSHISTORY.md")
        return (fp, "anchorshistory") if os.path.exists(fp) else (None, "ah_missing")
    # embedded doc name "doc YYYYMMDD_..." or bare basename
    m2 = re.search(r"(20\d{6}[^\s/\"'|]+?\.md)", p)
    if m2:
        name = m2.group(1)
        cand = INDEX.get(name, [])
        if cand:
            return (cand[0], "basename(%d)" % len(cand))
        return (None, "basename_missing:%s" % name)
    # relative path
    if "/" in pl or "\\" in p:
        fp = os.path.join(BASE, pl)
        if os.path.exists(fp):
            return (fp, "relative")
        # fallback basename
        name = os.path.basename(pl)
        cand = INDEX.get(name, [])
        if cand:
            return (cand[0], "rel_fallback_basename(%d)" % len(cand))
        return (None, "relative_missing")
    # bare basename .md
    name = os.path.basename(pl)
    cand = INDEX.get(name, [])
    if cand:
        return (cand[0], "bare_basename(%d)" % len(cand))
    return (None, "bare_missing:%s" % name)


def parse_line(entry):
    ln = entry["source_main"].get("line")
    if isinstance(ln, int):
        return ln
    if isinstance(ln, str):
        m = re.search(r"L?\s*(\d+)", ln)
        if m:
            return int(m.group(1))
    # try embedded in path
    p = entry["source_main"].get("path") or ""
    m = re.search(r"L(\d+)", p)
    if m:
        return int(m.group(1))
    return None


def loose(s):
    s = (s or "").lower()
    s = re.sub(r"[`*_#>\[\]\(\)\|—–\-·\s]+", "", s)
    return s


def read_lines(fp):
    try:
        with io.open(fp, encoding="utf-8", errors="ignore") as f:
            return f.read().splitlines()
    except Exception:
        return None


def locate(entry):
    path = entry["source_main"].get("path") or ""
    quote = entry["source_main"].get("quote") or ""
    target = parse_line(entry)
    fp, note = resolve(path)
    rec = {
        "id": entry["id"], "tier": entry["tier"], "path": path, "line_field": entry["source_main"].get("line"),
        "target_line": target, "quote": quote, "resolve": note, "resolved_file": fp,
        "match_status": None, "matched_lines": [], "closest_line": None,
        "context": "",
    }
    if fp is None:
        rec["match_status"] = "UNRESOLVED"
        return rec
    lines = read_lines(fp)
    if lines is None:
        rec["match_status"] = "UNREADABLE"
        return rec
    lq = loose(quote)
    if not lq:
        rec["match_status"] = "QUOTE_EMPTY"
        if target and 1 <= target <= len(lines):
            rec["context"] = lines[target - 1].strip()[:300]
            rec["closest_line"] = target
        return rec
    matched = []
    for i, ln in enumerate(lines, 1):
        ll = loose(ln)
        if not ll:
            continue
        if lq in ll or (len(ll) >= 10 and ll in lq):
            matched.append(i)
    rec["matched_lines"] = matched
    if matched:
        if target:
            rec["closest_line"] = min(matched, key=lambda x: abs(x - target))
            if any(abs(m - target) <= 3 for m in matched):
                rec["match_status"] = "AT_LINE"
            else:
                rec["match_status"] = "LINE_OFF"
        else:
            rec["closest_line"] = matched[0]
            rec["match_status"] = "LINE_OFF"
        cl = rec["closest_line"]
        lo = max(1, cl - 1); hi = min(len(lines), cl + 1)
        rec["context"] = " || ".join(lines[j - 1].strip() for j in range(lo, hi + 1))[:600]
    else:
        rec["match_status"] = "QUOTE_MISSING"
        if target and 1 <= target <= len(lines):
            rec["closest_line"] = target
            lo = max(1, target - 1); hi = min(len(lines), target + 1)
            rec["context"] = "TARGET~: " + " || ".join(lines[j - 1].strip() for j in range(lo, hi + 1))[:600]
    return rec


# ---------- sampling ----------
key_ids = [e["id"] for e in ents if e["tier"] == "关键"]
other_ids = [e["id"] for e in ents if e["tier"] != "关键"]
random.seed(20261205)
picked_other = sorted(random.sample(sorted(other_ids), 40))
SAMPLE = set(key_ids) | set(picked_other)

by_id = {e["id"]: e for e in ents}
sample_recs = [locate(by_id[i]) for i in sorted(SAMPLE)]

# ---------- duplicate screening (all 314) ----------
def summ(s):
    return loose(s)

dates = {}
for e in ents:
    dates[e["id"]] = e.get("date") or ""

dup_pairs = []
ids = sorted(by_id)
sd = {i: summ(e["summary"]) for i, e in by_id.items()}
for a in range(len(ids)):
    ia = ids[a]
    for b in range(a + 1, len(ids)):
        ib = ids[b]
        da, db_ = dates[ia], dates[ib]
        near = False
        if da and db_ and len(da) == 10 and len(db_) == 10:
            try:
                from datetime import date
                d1 = date(*map(int, da.split("-"))); d2 = date(*map(int, db_.split("-")))
                near = abs((d1 - d2).days) <= 3
            except Exception:
                near = False
        # same source file
        samefile = (by_id[ia]["source_main"].get("path") == by_id[ib]["source_main"].get("path"))
        if not near and not samefile:
            continue
        sa2, sb2 = sd[ia], sd[ib]
        if not sa2 or not sb2:
            continue
        ratio = difflib.SequenceMatcher(None, sa2, sb2).ratio()
        # bigram jaccard
        def bg(x):
            return set(x[k:k + 2] for k in range(max(1, len(x) - 1)))
        A, B = bg(sa2), bg(sb2)
        jac = len(A & B) / len(A | B) if (A | B) else 0
        if ratio >= 0.62 or jac >= 0.55:
            dup_pairs.append({
                "a": ia, "b": ib, "dA": da, "dB": db_, "samefile": samefile,
                "ratio": round(ratio, 3), "jaccard": round(jac, 3),
                "summary_a": by_id[ia]["summary"][:90], "summary_b": by_id[ib]["summary"][:90],
            })

dup_pairs.sort(key=lambda x: -(x["ratio"] + x["jaccard"]))

out = {
    "sample_method": "all 41 key-tier + random.sample(seed=20261205, 40 of 273 non-key); sorted ids",
    "n_key": len(key_ids), "n_other": len(other_ids), "n_sampled": len(SAMPLE),
    "key_ids": sorted(key_ids), "picked_other": picked_other,
    "status_counts": dict(collections.Counter(r["match_status"] for r in sample_recs)),
    "sample_recs": sample_recs,
    "dup_pairs_candidates": dup_pairs,
}
io.open(os.path.join(VER, "_locate_out.json"), "w", encoding="utf-8").write(
    json.dumps(out, ensure_ascii=False, indent=1))
print("sample", len(SAMPLE), "status", out["status_counts"], "dup_pairs", len(dup_pairs))

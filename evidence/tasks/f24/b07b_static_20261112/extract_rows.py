import json, os, re, sys

ROOT = r"D:\eureka_agent"
MAP = os.path.join(ROOT, r".trae\specs\f24-dual-channel-suite\ledger\semantic_map.md")
AUDIT = os.path.join(ROOT, r"test_reports\f24\channelB\m06\audit_result.json")

text = open(MAP, encoding="utf-8").read().split("\n")
rows = {}
cur = None
for line in text:
    if not line.startswith("|"):
        continue
    cells = [c.strip() for c in line.strip().strip("|").split("|")]
    if len(cells) < 10:
        continue
    if cells[0] in ("id",) or set(cells[0]) <= set("-: "):
        continue
    rows[cells[0]] = {
        "id": cells[0], "semantic": cells[1], "type": cells[2], "source": cells[3],
        "channel": cells[4], "criterion": cells[5], "cmd": cells[6],
        "baseline": cells[7], "append": cells[8], "unattributed": cells[9],
    }

audit = json.load(open(AUDIT, encoding="utf-8"))
ids = audit["mapping"]["execution_uncovered_ids"]
print("uncovered ids:", len(ids))
missing_from_map = [i for i in ids if i not in rows]
print("missing from semantic_map:", missing_from_map)

def paths_in(s):
    out = []
    for m in re.finditer(r"`([^`]+)`", s):
        tok = m.group(1).strip()
        if "/" in tok or "\\" in tok:
            out.append(tok)
    return out

def exists_path(p):
    p = p.replace("/", "\\").strip()
    if p.startswith("modules\\") or p.startswith("tests\\") or p.startswith("test_reports\\") or p.startswith("cherry") or p.startswith("public\\") or p.startswith(".trae\\"):
        return os.path.exists(os.path.join(ROOT, p))
    return None

report = []
for i in ids:
    r = rows.get(i)
    if not r:
        report.append({"id": i, "error": "not_in_map"})
        continue
    ps = paths_in(r["source"]) + paths_in(r["cmd"])
    ex = {}
    for p in ps:
        e = exists_path(p)
        if e is not None:
            ex[p] = e
    report.append({
        "id": i, "type": r["type"], "channel": r["channel"],
        "semantic": r["semantic"][:60], "cmd": r["cmd"],
        "criterion": r["criterion"][:180],
        "paths": ex,
        "missing_paths": [k for k, v in ex.items() if not v],
    })

json.dump(report, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rows_raw.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

for x in report:
    if x.get("error"):
        print("ERR", x["id"]); continue
    cmd = x["cmd"]
    kind = "pytest" if "pytest" in cmd else ("vitest" if "vitest" in cmd or "run_suite" in cmd else ("pyprobe" if "python " in cmd else ("read" if "打开" in cmd else "other")))
    print("%-12s %-5s %-3s %-8s missing=%s" % (x["id"], x["channel"], x["type"], kind, x["missing_paths"][:3]))

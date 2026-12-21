import glob, os, json, hashlib, psutil, time

TR = r"D:\eureka_agent\test_reports"
OUT = r"D:\eureka_agent\test_reports\dev_restore"
KEEP_PID_ALIVE = {"runtime_ports_dev-12-d3a2.json", "runtime_ports_dev-78.json"}

def sha(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()

files = sorted(glob.glob(os.path.join(TR, "runtime_ports*.json")))
manifest = []
for f in files:
    name = os.path.basename(f)
    rec = {"file": name, "sha256": sha(f), "size": os.path.getsize(f)}
    try:
        j = json.load(open(f, encoding="utf-8"))
        rec["pid"] = j.get("pid")
        rec["offset"] = j.get("offset")
        rec["tag"] = j.get("tag")
        rec["asOf"] = j.get("asOf") or j.get("startedAt")
        rec["pid_exists"] = isinstance(rec["pid"], int) and psutil.pid_exists(rec["pid"])
    except Exception as e:
        rec["parse_error"] = str(e)
        rec["pid_exists"] = False
    if name in KEEP_PID_ALIVE:
        rec["verdict"] = "KEEP_ALIVE" if rec.get("pid_exists") else "KEEP_WHITELIST"
    elif rec.get("pid_exists"):
        rec["verdict"] = "KEEP_ALIVE"
    else:
        rec["verdict"] = "DELETE_DEAD"
    manifest.append(rec)

json.dump(manifest, open(os.path.join(OUT, "p8_projection_manifest.json"), "w", encoding="utf-8"),
          ensure_ascii=False, indent=1)

deleted, kept = [], []
for rec in manifest:
    p = os.path.join(TR, rec["file"])
    if rec["verdict"] == "DELETE_DEAD":
        os.remove(p)
        deleted.append(rec["file"])
    else:
        kept.append(rec)

print("deleted", len(deleted), "kept", len(kept))
for k in kept:
    print("KEPT", k["file"], "pid", k.get("pid"), k["verdict"], "asOf", k.get("asOf"))
print("remaining files:", [os.path.basename(x) for x in sorted(glob.glob(os.path.join(TR, "runtime_ports*.json")))])
json.dump({"deleted": deleted, "kept": kept, "ts": time.strftime("%Y-%m-%d %H:%M:%S")},
          open(os.path.join(OUT, "p8_result.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

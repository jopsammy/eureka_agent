# -*- coding: utf-8 -*-
"""Part A: hash V1/V2/V3 WAVs vs their manifests; check REVIEW sizes."""
import hashlib, json, os, sys

MODULE = r"D:\eureka_agent\modules\模块15_音景资产"
AUDIO = os.path.join(MODULE, "assets", "audio")

def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(65536), b""):
            h.update(c)
    return h.hexdigest().upper()

def check(manifest_path, base):
    d = json.load(open(manifest_path, "r", encoding="utf-8"))
    rows = d["sounds"]
    ok = 0; bad = []
    for r in rows:
        p = os.path.join(base, r["asset"])
        actual = sha(p) if os.path.exists(p) else "<missing>"
        if actual == r["sha256"]:
            ok += 1
        else:
            bad.append({"id": r["id"], "expected": r["sha256"], "actual": actual})
    return {"manifest": manifest_path, "count": len(rows), "ok": ok, "bad": bad}

res = {}
res["V1"] = check(os.path.join(AUDIO, "manifest.json"), AUDIO)
res["V2"] = check(os.path.join(AUDIO, "v2", "manifest_v2.json"), os.path.join(AUDIO, "v2"))
res["V3"] = check(os.path.join(AUDIO, "v3", "manifest_v3.json"), os.path.join(AUDIO, "v3"))

sizes = {}
for name, expect in [("REVIEW.html", 730710), ("REVIEW_V2.html", 1696772), ("REVIEW_V3.html", 2558569)]:
    p = os.path.join(MODULE, name)
    actual = os.path.getsize(p) if os.path.exists(p) else -1
    sizes[name] = {"exists": os.path.exists(p), "actual": actual, "expect": expect, "match": actual == expect}

print(json.dumps({"sha": res, "sizes": sizes}, ensure_ascii=False, indent=2))

verdict = all(r["ok"] == r["count"] for r in res.values()) and all(s["match"] for s in sizes.values())
print("PART_A_VERDICT:", "PASS" if verdict else "FAIL")

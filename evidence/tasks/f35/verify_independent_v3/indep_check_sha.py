# -*- coding: utf-8 -*-
"""Independent re-verification leaf: compute SHA-256 for V1/V2/V3 and compare
against the respective manifests. Does NOT import or trust the deliverable
verify_repro_v3.py."""
import hashlib, json, os, sys

BASE = r"D:\eureka_agent\modules\模块15_音景资产\assets\audio"

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()

def check(manifest_path, base_dir, label):
    d = json.load(open(manifest_path, encoding="utf-8"))
    rows = d["sounds"]
    ok = 0
    bad = []
    for row in rows:
        p = os.path.join(base_dir, row["asset"])
        actual = sha256_file(p) if os.path.exists(p) else "<MISSING>"
        if actual == row["sha256"]:
            ok += 1
        else:
            bad.append((row["id"], row["sha256"], actual, p))
    print("[%s] manifest=%s count=%d match=%d/%d" % (label, os.path.basename(manifest_path), len(rows), ok, len(rows)))
    for b in bad:
        print("   MISMATCH id=%s expected=%s actual=%s path=%s" % b)
    return ok, len(rows), bad

print("=== A/B/C manifest-vs-disk SHA comparison ===")
r1 = check(os.path.join(BASE, "manifest.json"), BASE, "V1")
r2 = check(os.path.join(BASE, "v2", "manifest_v2.json"), os.path.join(BASE, "v2"), "V2")
r3 = check(os.path.join(BASE, "v3", "manifest_v3.json"), os.path.join(BASE, "v3"), "V3")
allok = (r1[0] == r1[1] == 20) and (r2[0] == r2[1] == 22) and (r3[0] == r3[1] == 22)
print("RESULT", "PASS" if allok else "FAIL")
sys.exit(0 if allok else 1)

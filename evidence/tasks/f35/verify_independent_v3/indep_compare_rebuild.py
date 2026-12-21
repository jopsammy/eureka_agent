# -*- coding: utf-8 -*-
"""Independent comparison: my own full rebuild output dir vs reference manifest_v3."""
import hashlib, json, os, sys

REF = r"D:\eureka_agent\modules\模块15_音景资产\assets\audio\v3\manifest_v3.json"
OUT = sys.argv[1] if len(sys.argv) > 1 else r"D:\eureka_agent\test_reports\f35\verify_independent_v3\_tmp_full_rebuild"

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest().upper()

ref = json.load(open(REF, encoding="utf-8"))
rows = ref["sounds"]
ok = 0
bad = []
for row in rows:
    p = os.path.join(OUT, row["asset"])
    actual = sha256_file(p) if os.path.exists(p) else "<MISSING>"
    if actual == row["sha256"]:
        ok += 1
    else:
        bad.append((row["id"], row["sha256"], actual))
print("INDEP-FULL-REBUILD match=%d/%d" % (ok, len(rows)))
for b in bad:
    print("  MISMATCH id=%s expected=%s actual=%s" % b)

# compare generated manifest too
gm = os.path.join(OUT, "manifest_v3.json")
if os.path.exists(gm):
    g = json.load(open(gm, encoding="utf-8"))
    print("GENERATED-MANIFEST-IDENTICAL:", g == ref)
else:
    print("GENERATED-MANIFEST-IDENTICAL: MISSING")

# extra: list unexpected/extra wav files in my rebuild
wavs = sorted(f for f in os.listdir(OUT) if f.endswith(".wav"))
print("REBUILD WAV COUNT:", len(wavs))
allok = (ok == len(rows) == 22) and (os.path.exists(gm) and json.load(open(gm, encoding='utf-8')) == ref)
print("RESULT", "PASS" if allok else "FAIL")
sys.exit(0 if allok else 1)

# f13 统一 MDLT 批 · 阶段0 —— dist 重建前指纹（先例 T9-F.4a 形态）
import hashlib
import json
import os
import time

DIST = r"d:/eureka_agent/modules/模块8_IDE协同面/dist"
OUT = r"d:/eureka_agent/test_reports/f13_t9mdlt_dist_pre.json"


def fingerprint(root):
    manifest = {}
    for dirpath, dirs, files in os.walk(root):
        dirs.sort()
        for f in sorted(files):
            p = os.path.join(dirpath, f)
            rel = os.path.relpath(p, root).replace("\\", "/")
            with open(p, "rb") as fh:
                manifest[rel] = {
                    "sha256": hashlib.sha256(fh.read()).hexdigest(),
                    "size": os.path.getsize(p),
                }
    return manifest


m = fingerprint(DIST)
rec = {
    "phase": "pre_rebuild",
    "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "dist_dir": DIST,
    "file_count": len(m),
    "manifest": m,
}
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(rec, fh, ensure_ascii=False, indent=1)
print(json.dumps({"file_count": len(m), "out": OUT}, ensure_ascii=False))

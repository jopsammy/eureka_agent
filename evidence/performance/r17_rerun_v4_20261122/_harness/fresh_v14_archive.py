# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf FRESH-RUN (A1): archive (MOVE, never delete) offset-70 dirs -> V14.

Old `userData-70` / `kernel-data-70` are renamed `<name>.archived-<UTCstamp>`.
Nothing is deleted. Only offset 70 arm dirs are touched.
Evidence: runs/_FRESH_V14/archive.json (run-scoped).
"""
import json
import os
import pathlib
import shutil
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
ARMS = ROOT / "test_reports" / "r17" / "arms" / "clean"
OUT_DIR = ROOT / "test_reports" / "r17_rerun_v4_20261122" / "runs" / "_FRESH_V14"
OUT = OUT_DIR / "archive.json"
TS = time.strftime("%Y%m%dT%H%M%S")
TARGETS = ["userData-70", "kernel-data-70"]


def dirstats(path):
    p = pathlib.Path(path)
    if not p.exists():
        return {"path": str(p), "exists": False, "files": 0, "bytes": 0}
    files = 0
    total = 0
    for root, _dirs, names in os.walk(p):
        for n in names:
            fp = os.path.join(root, n)
            files += 1
            try:
                total += os.path.getsize(fp)
            except OSError:
                pass
    return {"path": str(p), "exists": True, "files": files, "bytes": total,
            "mb": round(total / (1 << 20), 1)}


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    rec = {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "stamp": TS,
           "value": "STARTED", "moves": []}
    for name in TARGETS:
        src = ARMS / name
        before = dirstats(src)
        if not src.exists():
            rec["moves"].append({"name": name, "src": str(src),
                                 "status": "absent_skip", "before": before})
            continue
        dst = ARMS / ("%s.archived-%s" % (name, TS))
        if dst.exists():
            rec["moves"].append({"name": name, "src": str(src), "dest": str(dst),
                                 "status": "refused_dest_exists", "before": before})
            continue
        shutil.move(str(src), str(dst))
        after = dirstats(dst)
        rec["moves"].append({
            "name": name, "src": str(src), "dest": str(dst), "status": "moved",
            "before": before, "after": after,
            "verified": (not src.exists()) and dst.exists()
                        and before["files"] == after["files"]
                        and before["bytes"] == after["bytes"],
        })
    ok = all(m["status"] != "moved" or m.get("verified") for m in rec["moves"])
    rec["all_verified"] = ok
    rec["value"] = "ARCHIVED" if ok else "VERIFY_FAILED"
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(rec, ensure_ascii=False, indent=1))
    return 0 if ok else 3


if __name__ == "__main__":
    raise SystemExit(main())

# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf UD-SAMPLE: archive (MOVE, never delete) old offset-70 dirs.

Fresh-userData mandate: the old `userData-70` / `kernel-data-70` are renamed to
`.archived-20261122T<HHMMSS>`. Nothing is deleted. Only offset 70 is touched.
"""
import json
import os
import pathlib
import shutil
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
ARMS = ROOT / "test_reports" / "r17" / "arms" / "clean"
OUT = ROOT / "test_reports" / "r17_rerun_v4_20261122" / "_harness" / "fresh_v8_archive.json"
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
            raise SystemExit("archive target already exists: %s" % dst)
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

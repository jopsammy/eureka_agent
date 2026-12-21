import datetime
import json
import os
import shutil

CH = r"D:\eureka_agent\cherry-studio-v1.9"
EVID = r"D:\eureka_agent\test_reports\packaging_run_20261218"
A3 = os.path.join(EVID, "attempt3")
os.makedirs(A3, exist_ok=True)

src = os.path.join(CH, "dist")


def tree_stats(root):
    out = {"exists": os.path.exists(root), "files": 0, "bytes": 0, "top": []}
    if not os.path.exists(root):
        return out
    out["top"] = sorted(os.listdir(root))
    for dp, dn, fn in os.walk(root):
        for f in fn:
            fp = os.path.join(dp, f)
            out["files"] += 1
            try:
                out["bytes"] += os.path.getsize(fp)
            except OSError:
                pass
    return out


before = tree_stats(src)
lines = []
lines.append(f"attempt2 success dist archive record @ {datetime.datetime.now().isoformat(timespec='seconds')}")
lines.append("BEFORE: " + json.dumps(before, ensure_ascii=False))

if not before["exists"]:
    lines.append("dist missing; nothing to move")
else:
    target = os.path.join(EVID, "attempt2_dist_success")
    if os.path.exists(target):
        suffix = 1
        while os.path.exists(f"{target}_{suffix}"):
            suffix += 1
        target = f"{target}_{suffix}"
    try:
        os.rename(src, target)
        how = "os.rename"
    except OSError:
        shutil.move(src, target)
        how = "shutil.move"
    after_src = tree_stats(src)
    after_dst = tree_stats(target)
    lines.append(f"MOVE: {how} {src} -> {target}")
    lines.append("AFTER_SRC: " + json.dumps(after_src, ensure_ascii=False))
    lines.append("AFTER_DST: " + json.dumps(after_dst, ensure_ascii=False))

rec = os.path.join(A3, "dist_archive_record.txt")
with open(rec, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
print("WROTE", rec)

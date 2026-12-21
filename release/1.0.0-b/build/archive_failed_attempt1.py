import datetime
import hashlib
import json
import os
import shutil

CH = r"D:\eureka_agent\cherry-studio-v1.9"
REL = r"D:\eureka_agent\test_reports\release_1_0_0_b"
BUILD = os.path.join(REL, "build")
os.makedirs(BUILD, exist_ok=True)
src = os.path.join(CH, "dist")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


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
top_meta = []
if before["exists"]:
    for name in before["top"]:
        p = os.path.join(src, name)
        if os.path.isfile(p):
            top_meta.append({"name": name, "size": os.path.getsize(p), "mtime": datetime.datetime.fromtimestamp(os.stat(p).st_mtime).isoformat(timespec="seconds"), "sha256": sha256(p)})
        else:
            n = 0
            b = 0
            for dp, dn, fn in os.walk(p):
                for f in fn:
                    n += 1
                    try:
                        b += os.path.getsize(os.path.join(dp, f))
                    except OSError:
                        pass
            top_meta.append({"name": name, "type": "dir", "files": n, "bytes": b})

lines = [f"failed attempt1 dist archive record @ {datetime.datetime.now().isoformat(timespec='seconds')}"]
lines.append("BEFORE: " + json.dumps(before, ensure_ascii=False))
lines.append("BEFORE_TOP_META: " + json.dumps(top_meta, ensure_ascii=False))

if not before["exists"]:
    lines.append("dist missing; nothing to move")
else:
    target = os.path.join(REL, "dist_failed_attempt1_fontvars")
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
    lines.append(f"MOVE: {how} {src} -> {target}")
    lines.append("AFTER_SRC: " + json.dumps(tree_stats(src), ensure_ascii=False))
    lines.append("AFTER_DST: " + json.dumps(tree_stats(target), ensure_ascii=False))

rec = os.path.join(BUILD, "dist_failed_attempt1_archive_record.txt")
with open(rec, "w", encoding="utf-8") as f:
    f.write("\n".join(lines) + "\n")
print("\n".join(lines))
print("WROTE", rec)

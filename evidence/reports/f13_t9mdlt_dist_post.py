# f13 统一 MDLT 批 · 阶段0 —— 重建后指纹 + 前后对比 + 功能锚核验
import hashlib
import json
import os
import time

DIST = r"d:/eureka_agent/modules/模块8_IDE协同面/dist"
PRE = r"d:/eureka_agent/test_reports/f13_t9mdlt_dist_pre.json"
OUT = r"d:/eureka_agent/test_reports/f13_t9mdlt_dist_post.json"
TXT = r"d:/eureka_agent/test_reports/f13_t9mdlt_dist_verify.txt"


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


post = fingerprint(DIST)
pre_rec = json.load(open(PRE, encoding="utf-8"))
pre = pre_rec["manifest"]

changed, added, removed, unchanged = [], [], [], []
all_keys = sorted(set(pre) | set(post))
for k in all_keys:
    if k not in pre:
        added.append(k)
    elif k not in post:
        removed.append(k)
    elif pre[k]["sha256"] != post[k]["sha256"]:
        changed.append({"file": k, "pre": pre[k], "post": post[k]})
    else:
        unchanged.append(k)

# 功能锚核验：dist 产物特征字面量
anchors = {}
with open(os.path.join(DIST, "index.js"), "r", encoding="utf-8", errors="replace") as fh:
    index_js = fh.read()
for a in ["ideTreeAncestorChain", "ide-panel-editor-maximize", "normalizeIdeRootPath", "mergeTreeChildren", "dirChildrenLoaded"]:
    anchors[a] = {"in_index_js": a in index_js, "count": index_js.count(a)}
# d.ts 侧锚（E21 触点产物）
tree_dts = os.path.join(DIST, "IdeFileTree.d.ts")
if os.path.isfile(tree_dts):
    with open(tree_dts, "r", encoding="utf-8", errors="replace") as fh:
        td = fh.read()
    anchors["IdeFileTree.d.ts"] = {"ideTreeAncestorChain": "ideTreeAncestorChain" in td}

rec = {
    "phase": "post_rebuild",
    "captured_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    "file_count": len(post),
    "diff": {
        "changed": changed,
        "added": added,
        "removed": removed,
        "unchanged_count": len(unchanged),
    },
    "anchors": anchors,
}
with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(rec, fh, ensure_ascii=False, indent=1)

lines = [
    f"dist 重建核验 @ {time.strftime('%Y-%m-%dT%H:%M:%S%z')}",
    f"pre={len(pre)} files / post={len(post)} files",
    f"CHANGED ({len(changed)}): {[c['file'] for c in changed]}",
    f"ADDED ({len(added)}): {added}",
    f"REMOVED ({len(removed)}): {removed}",
    f"UNCHANGED: {len(unchanged)}",
    "",
    "功能锚核验（E21 特征字面量 + 既有锚）：",
]
for a, v in anchors.items():
    if a == "IdeFileTree.d.ts":
        lines.append(f"  IdeFileTree.d.ts.ideTreeAncestorChain = {v}")
    else:
        lines.append(f"  index.js:{a} count={v['count']}")
with open(TXT, "w", encoding="utf-8") as fh:
    fh.write("\n".join(lines))
print("\n".join(lines))

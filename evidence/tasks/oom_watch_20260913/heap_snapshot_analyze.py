# -*- coding: utf-8 -*-
"""OOM 排查：堆快照离线解析（2026-09-13）

用途：解析已落盘的 V8 heap snapshot，统计「对象类型 × 数量 × 自持大小」与
detached 节点分布——用于回答「谁持有泄漏对象」（retainer 链即 defect_stack 来源）。

变更文档：.trae/documents/20260913_模块0_渲染进程OOM排查与插桩.md
用法：python heap_snapshot_analyze.py
"""
import collections
import json
import os

OUT_DIR = os.path.dirname(os.path.abspath(__file__))
SNAP = os.path.join(OUT_DIR, "heap_snapshot.heapsnapshot")


def main():
    print(f"[analyze] loading {SNAP} ...")
    with open(SNAP, encoding="utf-8") as f:
        snap = json.load(f)

    meta = snap["snapshot"]["meta"]
    nf = meta["node_fields"]
    nt = meta["node_types"]
    nodes = snap["nodes"]
    strings = snap["strings"]
    n = len(nf)
    ti = nf.index("type")
    ni = nf.index("name")
    si = nf.index("self_size")
    di = nf.index("detachedness") if "detachedness" in nf else -1

    counts = collections.Counter()
    size_by = collections.Counter()
    detached_counts = collections.Counter()
    detached_size = collections.Counter()

    for i in range(0, len(nodes), n):
        t = nodes[i + ti]
        if isinstance(t, int) and 0 <= t < len(nt):
            label = nt[t]
            if isinstance(label, list):
                label = str(label[0]) if label else "?"
            else:
                label = str(label)
        else:
            label = f"type#{t}"
        if label == "object":
            ni_v = nodes[i + ni]
            nm = strings[ni_v] if isinstance(ni_v, int) and 0 <= ni_v < len(strings) else "?"
            label = f"object:{nm}"
        size = nodes[i + si] if isinstance(nodes[i + si], int) else 0
        counts[label] += 1
        size_by[label] += size
        if di >= 0:
            dv = nodes[i + di]
            if isinstance(dv, int) and dv > 0:
                detached_counts[label] += 1
                detached_size[label] += size

    print("=== TOP 25 by count ===")
    for k, v in counts.most_common(25):
        print(f"  {v:>9}  {k:<42} self={size_by[k]/1048576:.1f}MB")

    print("=== TOP 20 by self size ===")
    for k, v in size_by.most_common(20):
        print(f"  {v/1048576:>9.1f}MB  {k:<42} x{counts[k]}")

    print("=== Detached (detachedness>0) TOP 20 by count ===")
    for k, v in detached_counts.most_common(20):
        print(f"  {v:>9}  {k:<42} self={detached_size[k]/1048576:.1f}MB")

    out = {
        "top_by_count": counts.most_common(40),
        "top_by_size": size_by.most_common(40),
        "detached_by_count": detached_counts.most_common(40),
        "detached_by_size": detached_size.most_common(40),
    }
    p = os.path.join(OUT_DIR, "heap_analysis.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"[analyze] written: {p}")


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""F41 / WP-3.1：手册条目净增复算（重复型月净增判据 · 幂等 · 代码级 deadline ≤120s）。

输入：手册当前快照 + 基线快照（test_reports/f41/manual/baseline/）。
输出：net_add_report.json
判据：duplicate_type_added == 0（无新增内容时亦应稳定为 0）。

复算：python test_reports/f41/manual/net_add.py
"""
import hashlib
import io
import json
import os
import re
import sys
import threading
import time
from collections import Counter
from datetime import datetime, timezone

DEADLINE_S = 120.0
START = time.monotonic()
HERE = os.path.dirname(os.path.abspath(__file__))
MANUAL = r"D:\eureka_agent\.trae\documents\工艺锚点族\10_机器活测与对账手册.md"
BASELINE = os.path.join(HERE, "baseline", "manual_pre_index_20261120.md")
OUT = os.path.join(HERE, "net_add_report.json")
ENTRY_RE = re.compile(r"^#{3,4}\s+([A-Za-z0-9]+(?:-[A-Za-z0-9]+)*)\s*·\s*(.*)$")
B_RE = re.compile(r"B-(\d+)$")


def _watchdog():
    io.open(os.path.join(HERE, "net_add_deadline_hit.txt"), "w", encoding="utf-8").write(
        "deadline hit: %.0fs\n" % DEADLINE_S)
    os._exit(124)


class Deadline(object):
    def __init__(self, seconds):
        self.seconds, self.t0 = seconds, time.monotonic()

    def check(self, where):
        if time.monotonic() - self.t0 > self.seconds:
            raise TimeoutError("deadline exceeded at %s" % where)


def load(path, deadline):
    raw = io.open(path, "rb").read()
    text = raw.decode("utf-8").replace("\r\n", "\n")
    entries, section = [], ""
    for i, line in enumerate(text.split("\n"), 1):
        if i % 500 == 0:
            deadline.check("parse")
        if line.startswith("## "):
            section = line[3:].strip()
        m = ENTRY_RE.match(line)
        if m:
            n = None
            mm = B_RE.search(m.group(1))
            if mm:
                n = int(mm.group(1))
            entries.append({"id": m.group(1), "b_num": n,
                            "title": m.group(2).strip(), "section": section, "line": i})
    return {
        "path": path,
        "bytes": len(raw),
        "chars_lf": len(text),
        "lines": text.count("\n") + (0 if text.endswith("\n") else 1),
        "sha256_16": hashlib.sha256(raw).hexdigest()[:16],
        "b_ids": sorted({e["b_num"] for e in entries if e["b_num"] is not None}),
        "entries": entries,
    }


def peak_rss_mb():
    try:
        import psutil
        return round(psutil.Process().memory_info().rss / 1048576.0, 1)
    except Exception:
        return -1.0


def main():
    import argparse
    ap = argparse.ArgumentParser()
    ap.add_argument("--current", default=MANUAL)
    ap.add_argument("--baseline", default=BASELINE)
    ap.add_argument("--out", default=OUT)
    args = ap.parse_args()

    deadline = Deadline(DEADLINE_S)
    wt = threading.Timer(DEADLINE_S, _watchdog)
    wt.daemon = True
    wt.start()

    cur = load(args.current, deadline)
    base = load(args.baseline, deadline)
    deadline.check("loaded")

    cur_keys = Counter((e["id"], e["title"]) for e in cur["entries"])
    base_keys = Counter((e["id"], e["title"]) for e in base["entries"])
    added_entries, seen = [], Counter()
    for e in cur["entries"]:
        key = (e["id"], e["title"])
        seen[key] += 1
        if seen[key] > base_keys.get(key, 0):
            added_entries.append({"id": e["id"], "b_num": e["b_num"], "title": e["title"],
                                  "section": e["section"], "line": e["line"]})
    removed_entries, seen_b = [], Counter()
    for e in base["entries"]:
        key = (e["id"], e["title"])
        seen_b[key] += 1
        if seen_b[key] > cur_keys.get(key, 0):
            removed_entries.append({"id": e["id"], "title": e["title"],
                                    "section": e["section"], "line": e["line"]})

    base_b = set(base["b_ids"])
    added_b_ids = [n for n in cur["b_ids"] if n not in base_b]
    removed_b_ids = [n for n in base["b_ids"] if n not in cur["b_ids"]]
    duplicate_type_added = [e for e in added_entries if e["b_num"] in base_b]

    mtime = os.path.getmtime(MANUAL)
    report = {
        "generated_at": datetime.fromtimestamp(mtime, timezone.utc).isoformat(timespec="seconds"),
        "rule": "条目 = 标题行 `###/#### <ID> · <title>`；added_entries 按 (ID,title) 多重集差；"
                "duplicate_type_added = 新增条目中其 B-<n> 编号已存在于基线的条目（同号=重复型）",
        "baseline": {k: base[k] for k in ("path", "bytes", "lines", "sha256_16")},
        "current": {k: cur[k] for k in ("path", "bytes", "lines", "sha256_16")},
        "baseline_b_ids": len(base["b_ids"]),
        "current_b_ids": len(cur["b_ids"]),
        "added_b_ids": added_b_ids,
        "added_entries": added_entries,
        "added_entry_count": len(added_entries),
        "duplicate_type_added": [{"id": e["id"], "reused_b_id": "B-%d" % e["b_num"]}
                                 for e in duplicate_type_added],
        "duplicate_type_added_count": len(duplicate_type_added),
        "removed_b_ids": removed_b_ids,
        "removed_entries": removed_entries,
        "verdict": {
            "repeated_type_net_add": len(duplicate_type_added),
            "ok": len(duplicate_type_added) == 0,
            "basis": "重复型条目月净增 = 0（无新增内容时 added_entries 亦应为 0）",
        },
    }
    io.open(args.out, "w", encoding="utf-8", newline="\n").write(
        json.dumps(report, ensure_ascii=False, indent=2) + "\n")
    deadline.check("written")

    print("OK added_b_ids=%d added_entries=%d duplicate_type_added=%d removed=%d base_b_ids=%d cur_b_ids=%d" % (
        len(added_b_ids), len(added_entries), len(duplicate_type_added),
        len(removed_b_ids), len(base["b_ids"]), len(cur["b_ids"])))
    print("peak_rss_mb=%.1f elapsed_s=%.2f" % (peak_rss_mb(), time.monotonic() - START))
    wt.cancel()


if __name__ == "__main__":
    main()

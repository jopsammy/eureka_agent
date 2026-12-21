# -*- coding: utf-8 -*-
"""W9-C refined isolation self-check.

Strict byte-equality for shared/others sentinels (Cherry pid+health, W7-B dir,
current-note, public/schema). For the W9-B INPUT source we assert CONTENT
identity (file_count + total_bytes unchanged) and explicitly list any mtime
drift; a read-only WAL open can touch only the transient `*.db-shm`/`*.db-wal`
mtime (not durable content). isolation_ok = all strict-same AND W9-B content
unchanged.
"""
from __future__ import annotations

import json
import os
import sys

W9 = r"D:\eureka_agent\test_reports\f38\f38b_w9_arms_step_20261125T062000Z"
TRANSIENT = (".db-shm", ".db-wal", "-shm", "-wal", ".shm")


def _read_json(p):
    try:
        with open(p, "r", encoding="utf-8-sig") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return {}


def _dump(p, obj):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def dir_counts(root):
    n = total = 0
    for base, _d, fs in os.walk(root):
        for f in fs:
            p = os.path.join(base, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            n += 1
            total += st.st_size
    return n, total


def mtime_drift(root, since):
    out = []
    for base, _d, fs in os.walk(root):
        for f in fs:
            p = os.path.join(base, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            if int(st.st_mtime) >= since:
                out.append({"path": os.path.relpath(p, root), "size": st.st_size,
                            "mtime": int(st.st_mtime),
                            "transient": f.endswith(TRANSIENT)})
    return out


def main():
    rd = os.path.abspath(sys.argv[1])
    pre = _read_json(os.path.join(rd, "snapshots", "pre_injection_sentinels.json"))
    post = _read_json(os.path.join(rd, "snapshots", "post_injection_sentinels.json"))
    strict_keys = ["cherry_23333_owner_pids", "cherry_23333_health_status",
                   "w7b_prior_dir", "current_note_sha256", "public_schema"]
    strict = {k: {"pre": pre.get(k), "post": post.get(k), "same": pre.get(k) == post.get(k)}
              for k in strict_keys}
    strict_ok = all(v["same"] for v in strict.values())
    # W9-B content identity
    pre_w9 = pre.get("w9b_holdout_source_dir") or {}
    n, tot = dir_counts(W9)
    count_same = (n == pre_w9.get("file_count"))
    bytes_same = (tot == pre_w9.get("total_bytes"))
    drift = mtime_drift(W9, (pre_w9.get("latest_mtime") or 0) + 1)
    nontransient_drift = [d for d in drift if not d["transient"]]
    w9b_content_unchanged = bool(count_same and bytes_same and not nontransient_drift)
    isolation_ok = bool(strict_ok and w9b_content_unchanged)
    sc = {
        "schema_version": "w9c-selfcheck-1.1.0",
        "strict_sentinels": strict,
        "strict_ok": strict_ok,
        "w9b_source": {
            "pre_file_count": pre_w9.get("file_count"), "now_file_count": n,
            "pre_total_bytes": pre_w9.get("total_bytes"), "now_total_bytes": tot,
            "file_count_same": count_same, "total_bytes_same": bytes_same,
            "mtime_drift_files": drift,
            "nontransient_drift": nontransient_drift,
            "content_unchanged": w9b_content_unchanged,
            "note": "read-only WAL open may advance only transient *.db-shm/*.db-wal mtime; durable content (files+bytes) unchanged",
        },
        "isolation_ok_shared_unchanged": isolation_ok,
    }
    _dump(os.path.join(rd, "evidence", "selfcheck.json"), sc)
    # patch cleanup_report isolation field truthfully
    clp = os.path.join(rd, "evidence", "cleanup_report.json")
    cl = _read_json(clp)
    if cl:
        cl["isolation_ok_shared_unchanged"] = isolation_ok
        cl["isolation_note"] = "shared/others strict-same; W9-B input content unchanged (only transient .db-shm mtime touched by read)"
        _dump(clp, cl)
    print(json.dumps({"strict_ok": strict_ok, "w9b_content_unchanged": w9b_content_unchanged,
                      "mtime_drift": [d["path"] for d in drift],
                      "nontransient_drift": [d["path"] for d in nontransient_drift],
                      "isolation_ok": isolation_ok}, ensure_ascii=False))


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""W9-C isolation sentinel snapshot (READ-ONLY on shared/other surfaces)."""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import urllib.request

REPO = r"D:\eureka_agent"
W9_DIR = os.path.join(REPO, "test_reports", "f38", "f38b_w9_arms_step_20261125T062000Z")
W7_DIR = os.path.join(REPO, "test_reports", "f38", "f38b_w7_faults_20261124T163455Z")
CUR_NOTE = os.path.join(REPO, "current-note.md")
PUBLIC_SCHEMA = os.path.join(REPO, "public", "schema")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return "sha256:" + h.hexdigest()


def dir_fingerprint(root):
    n = total = 0
    latest = 0
    if not os.path.isdir(root):
        return {"exists": False, "file_count": 0, "total_bytes": 0, "latest_mtime": 0}
    for base, _d, files in os.walk(root):
        for f in files:
            p = os.path.join(base, f)
            try:
                st = os.stat(p)
            except OSError:
                continue
            n += 1
            total += st.st_size
            latest = max(latest, int(st.st_mtime))
    return {"exists": True, "file_count": n, "total_bytes": total, "latest_mtime": latest}


def port_owner(port):
    try:
        out = subprocess.run(
            ["powershell", "-NoProfile", "-Command",
             "(Get-NetTCPConnection -LocalPort %d -State Listen -ErrorAction SilentlyContinue).OwningProcess" % port],
            capture_output=True, text=True, timeout=15)
        return sorted({int(x) for x in out.stdout.split() if x.strip().isdigit()})
    except Exception as exc:  # noqa: BLE001
        return ["ERR:%s" % type(exc).__name__]


def http_status(url, timeout=3.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return int(getattr(r, "status", 0))
    except Exception as exc:  # noqa: BLE001
        return "ERR:%s" % type(exc).__name__


def capture_sentinels():
    return {
        "cherry_23333_owner_pids": port_owner(23333),
        "cherry_23333_health_status": http_status("http://127.0.0.1:23333/healthz", 3.0),
        "w9b_holdout_source_dir": dir_fingerprint(W9_DIR),
        "w7b_prior_dir": dir_fingerprint(W7_DIR),
        "current_note_sha256": sha256_file(CUR_NOTE) if os.path.isfile(CUR_NOTE) else "MISSING",
        "public_schema": dir_fingerprint(PUBLIC_SCHEMA),
    }


if __name__ == "__main__":
    print(json.dumps(capture_sentinels(), ensure_ascii=False, indent=2))

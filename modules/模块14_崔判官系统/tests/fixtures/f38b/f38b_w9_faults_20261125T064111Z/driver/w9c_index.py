# -*- coding: utf-8 -*-
"""W9-C holdout index builder (READ-ONLY on W9-B; writes only the run dir).

- build the 12 W9-B holdout windows (4 arms x 3) from step_trace.jsonl.
- for each window: record its checkpoint (checkpoints.jsonl) + its REAL DUT files
  (step_trace `paths`), read real sha/size, and copy them into the run dir
  (private_data/holdout_dut/<arm>/) so injections target byte-identical copies
  of the real holdout window outputs.
- copy each arm data/ dir (CAS: content/objects/checkpoints/journal + ROOT) into
  the run dir for storage_window corruption.
- copy the W9-B truth DB (sqlite online backup, includes WAL) into the run dir
  for event_loss on the real holdout sessions.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import sqlite3
import sys

W9 = r"D:\eureka_agent\test_reports\f38\f38b_w9_arms_step_20261125T062000Z"
REPO = r"D:\eureka_agent"
ARMS = ["s0", "s2k1", "s2k3", "s3"]


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as fh:
        for c in iter(lambda: fh.read(1 << 20), b""):
            h.update(c)
    return "sha256:" + h.hexdigest()


def load_jsonl(p):
    out = []
    if not os.path.isfile(p):
        return out
    with open(p, "r", encoding="utf-8-sig") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    out.append(json.loads(line))
                except ValueError:
                    pass
    return out


def backup_db(src_db, dst_db):
    src = sqlite3.connect("file:%s?mode=ro" % src_db.replace("\\", "/"), uri=True)
    dst = sqlite3.connect(dst_db)
    src.backup(dst); dst.close(); src.close()


def main():
    run_dir = os.path.abspath(sys.argv[1])
    hold_root = os.path.join(run_dir, "private_data", "holdout")
    dut_root = os.path.join(run_dir, "private_data", "holdout_dut")
    os.makedirs(hold_root, exist_ok=True); os.makedirs(dut_root, exist_ok=True)
    windows = []
    for arm in ARMS:
        src_data = os.path.join(W9, arm, "data")
        dst_data = os.path.join(hold_root, arm, "data")
        if os.path.isdir(dst_data):
            shutil.rmtree(dst_data, ignore_errors=True)
        shutil.copytree(src_data, dst_data)
        st = load_jsonl(os.path.join(W9, arm, "step_trace.jsonl"))
        cps = {c.get("session_id"): c for c in load_jsonl(os.path.join(src_data, "checkpoints.jsonl"))}
        dut_out = os.path.join(dut_root, arm)
        os.makedirs(dut_out, exist_ok=True)
        seen = {}
        for r in st:
            sid = r.get("session_id"); wi = r.get("window_index")
            k = (sid, wi)
            if k in seen:
                continue
            seen[k] = True
            duts = []
            for rel in (r.get("paths") or []):
                src_abs = os.path.join(REPO, rel.replace("/", os.sep))
                if not os.path.isfile(src_abs):
                    continue
                base = os.path.basename(rel)
                cp = os.path.join(dut_out, "%s_%s" % (sid[:12], base))
                shutil.copyfile(src_abs, cp)
                duts.append({"orig_path": rel, "copy_path": cp,
                             "sha256": sha256_file(cp), "size": os.path.getsize(cp)})
            windows.append({
                "arm": arm, "session_id": sid, "window_index": wi, "arm_id": r.get("arm_id"),
                "decision_event": r.get("decision_event"), "decision_rule": r.get("decision_rule"),
                "checkpoint": cps.get(sid), "copied_data_dir": dst_data, "dut_files": duts,
            })
    src_db = os.path.join(W9, "kernel", "truth_eureka.db")
    dst_db = os.path.join(run_dir, "private_data", "holdout_truth", "truth_eureka.db")
    os.makedirs(os.path.dirname(dst_db), exist_ok=True)
    if os.path.isfile(dst_db):
        os.remove(dst_db)
    backup_db(src_db, dst_db)
    holdout_sids = sorted({w["session_id"] for w in windows})
    idx = {"schema_version": "w9c-holdout-index-1.1.0", "source_w9": W9, "arms": ARMS,
           "window_count": len(windows), "holdout_session_ids": holdout_sids,
           "truth_db_copy": dst_db, "windows": windows}
    with open(os.path.join(run_dir, "holdout_index.json"), "w", encoding="utf-8") as fh:
        json.dump(idx, fh, ensure_ascii=False, indent=2)
    per_arm = {}
    dut_counts = {}
    for w in windows:
        per_arm[w["arm"]] = per_arm.get(w["arm"], 0) + 1
        dut_counts[w["arm"]] = dut_counts.get(w["arm"], 0) + len(w["dut_files"])
    print(json.dumps({"window_count": len(windows), "per_arm": per_arm,
                      "holdout_sessions": len(holdout_sids), "dut_files_per_arm": dut_counts,
                      "truth_db_copy_bytes": os.path.getsize(dst_db)}, ensure_ascii=False))


if __name__ == "__main__":
    main()

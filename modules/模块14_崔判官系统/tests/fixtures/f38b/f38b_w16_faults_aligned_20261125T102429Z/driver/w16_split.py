# -*- coding: utf-8 -*-
"""W16-B2 reproduce v6.1 deterministic hash split and extract the 31 holdout windows.

v6.1 prereg [W4]/[V5]: for each pooled window
  h = sha256("FIXTURE-V6|arm|session|window"); bucket = int(h) % 100
  bucket < 60 -> calibration ; else -> holdout.
Expected: calib=41, holdout=31 (validates reproduction).  Read-only on inputs.
"""
import hashlib
import json
import os
import sys

POOLED = r"D:\eureka_agent\test_reports\f38\f38b_w15_calib_20261125T101155Z\pooled_windows.jsonl"
RUN_DIR = os.path.abspath(sys.argv[1])


def load_pooled():
    out = []
    with open(POOLED, "r", encoding="utf-8-sig") as fh:
        for line in fh:
            line = line.strip()
            if line:
                out.append(json.loads(line))
    return out


def bucket_be(row):
    key = "FIXTURE-V6|%s|%s|%s" % (row["arm"], row["session"], row["window"])
    h = hashlib.sha256(key.encode("utf-8")).hexdigest()
    return int(h, 16) % 100, key


def main():
    pooled = load_pooled()
    calib, holdout = [], []
    for row in pooled:
        b, key = bucket_be(row)
        (calib if b < 60 else holdout).append({"arm": row["arm"], "session": row["session"],
                                                "window": row["window"], "bucket": b, "key": key,
                                                "logical_cost": row.get("logical_cost"),
                                                "n_writes": row.get("n_writes"),
                                                "per_write_logical": row.get("per_write_logical"),
                                                "tools": row.get("tools"),
                                                "is_empty_window": row.get("is_empty_window"),
                                                "source_run": row.get("source_run"), "case": row.get("case")})
    repro = {"pooled_n": len(pooled), "calib_n": len(calib), "holdout_n": len(holdout),
             "expected": {"calib_n": 41, "holdout_n": 31},
             "matches_expected": (len(calib) == 41 and len(holdout) == 31)}
    out = {"schema_version": "w16b2-split-repro-1.0.0",
           "method": "sha256('FIXTURE-V6|arm|session|window') int(hex,16)%100; <60 calib else holdout",
           "repro": repro, "calib": calib, "holdout": holdout}
    with open(os.path.join(RUN_DIR, "holdout_index.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=2)
    print(json.dumps({"repro": repro,
                      "holdout_arms": {a: sum(1 for w in holdout if w["arm"] == a) for a in ("S0", "S2", "S3")},
                      "holdout_empty": sum(1 for w in holdout if w.get("is_empty_window"))}, ensure_ascii=False))


if __name__ == "__main__":
    main()

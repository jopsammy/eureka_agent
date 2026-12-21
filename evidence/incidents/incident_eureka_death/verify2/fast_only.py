# -*- coding: utf-8 -*-
"""Second fast-only isolated sample (verify2). Reuses measure_verify2 helpers."""

import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import measure_verify2 as mv  # noqa: E402

OUT = os.path.join(HERE, "verify_fast2.json")
DB = os.path.join(HERE, "db", "truth_fast2.db")


def main():
    result = {"role": "verify2-fast-second-sample"}
    result["snapshot"] = mv.snapshot_db(mv.BASELINE_DB, DB)
    result["fast"] = mv.measure_fast(24190, DB)
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print(OUT)
    print(json.dumps(result["fast"].get("summary"), ensure_ascii=False))


if __name__ == "__main__":
    main()

# -*- coding: utf-8 -*-
"""F41 / G-D / WP-2.4 —— 配对非劣检验（FC11）。

- 输入：账本（默认 ledger.jsonl，可多值），筛 phase=="WP-2.4"，按 pair_id 配对 arm A/B。
- 成功值：case_verdict == "PASS" → 1，其余 → 0（预注册 metric）；case_verdict 为 null 的对 → 该对不可用于判定。
- 统计：paired bootstrap percentile，one-sided 95% 下界（5th percentile of mean diffs），
  resamples / seed / threshold / min_pairs 全部从 pairing_preregistration.json 读取（不在此硬编码）。
- 判定（严格按预注册）：
    n <  min_pairs_for_bound           -> UNDECIDABLE(insufficient_pairs)
    lb >= threshold_pp                 -> PASS_non_inferior
    lb <  threshold_pp                 -> FAIL_inferior
- 代码级 deadline ≤120s；幂等（不改输入）。

退出码：0 PASS_non_inferior / 1 FAIL_inferior / 2 参数或输入不可用 / 3 UNDECIDABLE / 4 deadline
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
ADOPTION = Path(__file__).resolve().parent
PREREG = ADOPTION / "pairing_preregistration.json"
DEFAULT_LEDGER = ADOPTION / "ledger.jsonl"
DEADLINE_S = 120.0
FOUR = ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE")


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def read_json(p, default=None):
    try:
        with open(p, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:
        return default


def read_rows(paths):
    rows = []
    bad = []
    for p in paths:
        p = Path(p)
        if not p.exists():
            continue
        with open(p, "r", encoding="utf-8") as fh:
            for i, line in enumerate(fh, 1):
                line = line.strip()
                if not line:
                    continue
                try:
                    rows.append(json.loads(line))
                except Exception as exc:
                    bad.append({"path": str(p), "line": i, "error": type(exc).__name__})
    return rows, bad


def sign_test_two_sided(pos, neg):
    n = pos + neg
    if n == 0:
        return 1.0
    k = min(pos, neg)
    tail = sum(math.comb(n, i) for i in range(0, k + 1)) / float(2 ** n)
    return min(1.0, 2.0 * tail)


def bootstrap_lower(diffs, resamples, seed):
    """one-sided 95% lower bound = 5th percentile of bootstrap means."""
    rng = random.Random(seed)
    n = len(diffs)
    means = []
    for _ in range(resamples):
        s = 0.0
        for _ in range(n):
            s += diffs[rng.randrange(n)]
        means.append(s / n)
    means.sort()
    idx = max(0, min(len(means) - 1, int(math.floor(0.05 * len(means)))))
    return round(means[idx], 4), round(sum(means) / len(means), 4)


def analyse(rows, prereg, elapsed_guard):
    stat = prereg.get("statistics") or {}
    sample = prereg.get("sample") or {}
    threshold = float(stat.get("threshold_pp", -5.0))
    min_pairs = int(sample.get("min_pairs_for_bound", 5))
    resamples = int(stat.get("resamples", 10000))
    seed = int(stat.get("rng_seed", 0))

    by_pair = {}
    excluded = []
    for r in rows:
        if r.get("phase") != "WP-2.4":
            continue
        pid = r.get("pair_id")
        arm = r.get("arm")
        if not pid or arm not in ("A", "B"):
            excluded.append({"run_id": r.get("run_id"), "reason": "missing_pair_or_arm"})
            continue
        v = r.get("case_verdict")
        if v not in FOUR:
            excluded.append({"run_id": r.get("run_id"), "pair_id": pid, "arm": arm,
                             "reason": "case_verdict_null_or_invalid:%r" % (v,)})
            continue
        by_pair.setdefault(pid, {})[arm] = {"value": 1 if v == "PASS" else 0, "verdict": v, "row": r}

    pairs = []
    for pid in sorted(by_pair):
        cell = by_pair[pid]
        if "A" not in cell or "B" not in cell:
            excluded.append({"pair_id": pid, "reason": "incomplete_pair"})
            continue
        a, b = cell["A"], cell["B"]
        pairs.append({
            "pair_id": pid, "A": a["value"], "B": b["value"],
            "A_verdict": a["verdict"], "B_verdict": b["verdict"],
            "diff_pp": round((b["value"] - a["value"]) * 100.0, 4),
            "A_run_id": (a["row"] or {}).get("run_id"),
            "B_run_id": (b["row"] or {}).get("run_id"),
            "A_evidence_dir": (a["row"] or {}).get("evidence_dir"),
            "B_evidence_dir": (b["row"] or {}).get("evidence_dir"),
        })

    if time.monotonic() > elapsed_guard:
        return {"status": "STALL", "reason": "deadline"}, 4

    n = len(pairs)
    if n == 0:
        return {"status": "UNDECIDABLE(insufficient_pairs)", "n_pairs": 0, "threshold_pp": threshold,
                "min_pairs_for_bound": min_pairs, "pairs": [], "excluded": excluded,
                "decision": "UNDECIDABLE(insufficient_pairs)", "generated_at": now()}, 3

    diffs = [p["diff_pp"] for p in pairs]
    lb, mean = bootstrap_lower(diffs, resamples, seed)
    degenerate = len(set(diffs)) == 1
    pos = sum(1 for d in diffs if d > 0)
    neg = sum(1 for d in diffs if d < 0)
    sign_p = sign_test_two_sided(pos, neg) if degenerate else None

    if n < min_pairs:
        status = "UNDECIDABLE(insufficient_pairs)"
        rc = 3
    elif lb >= threshold:
        status = "PASS_non_inferior"
        rc = 0
    else:
        status = "FAIL_inferior"
        rc = 1

    report = {
        "schema": "eureka-f41-wp24-noninf/v1",
        "status": status,
        "phase": "WP-2.4",
        "n_pairs": n,
        "pairs": pairs,
        "mean_diff_pp": mean,
        "lower_bound_pp": lb,
        "threshold_pp": threshold,
        "min_pairs_for_bound": min_pairs,
        "resamples": resamples,
        "seed": seed,
        "degenerate": degenerate,
        "sign_test_p": sign_p,
        "decision": status,
        "excluded": excluded,
        "excluded_rule": (
            "excluded = rows with phase==WP-2.4 but (a) missing pair_id/arm, (b) case_verdict not in "
            "{PASS,FAIL,BLOCKED,UNDECIDABLE} (e.g. null), or (c) a pair_id that lacks the other arm. "
            "Excluded rows never enter n_pairs / bootstrap."
        ),
        "canonical_selection": (
            "canonical rows = the explicit --ledger inputs (default: ledger.jsonl). Duplicate pair_ids from "
            "earlier failed attempts must NOT be merged; only one canonical run per pair_id is allowed. "
            "Rows carry run_id/evidence_dir so each pair is traceable to its run."
        ),
        "registered_at": prereg.get("registered_at"),
        "registered_before_runs": prereg.get("registered_before_runs"),
        "generated_at": now(),
        "note": ("n < min_pairs_for_bound：下界无统计意义，不得判 PASS/FAIL；仅描述性。"
                 if n < min_pairs else "n >= min_pairs_for_bound：下界判定有效。"),
    }
    return report, rc


def _rows_from_pairs(pairs):
    rows = []
    for i, (a, b) in enumerate(pairs, 1):
        for arm, v in (("A", a), ("B", b)):
            rows.append({"phase": "WP-2.4", "pair_id": "S%d" % i, "arm": arm,
                         "case_verdict": "PASS" if v else "FAIL", "run_id": "synthetic-%d-%s" % (i, arm)})
    return rows


def self_test(prereg):
    out = {"generated_at": now(), "red": [], "green": [], "insufficient": []}
    # RED（反事实）：错误期望 "劣化对也非劣" 必须抛 AssertionError；同时要求判定=FAIL_inferior
    r, rc = analyse(_rows_from_pairs([(1, 0)] * 6), prereg, time.monotonic() + DEADLINE_S)
    try:
        assert r["lower_bound_pp"] >= -5.0, "counterfactual: -100pp must NOT satisfy non-inferiority"
        out["red"].append({"name": "all_A_pass_B_fail", "ok": False, "error_type": None,
                           "detail": "counterfactual failed to raise (bad)"})
    except AssertionError:
        out["red"].append({"name": "all_A_pass_B_fail", "ok": (r["status"] == "FAIL_inferior"), "error_type": "AssertionError",
                           "detail": "raised as expected; decision=%s lb=%s" % (r["status"], r["lower_bound_pp"]),
                           "report": r})
    # GREEN: 6 pairs all pass -> lb >= -5
    g, rc2 = analyse(_rows_from_pairs([(1, 1)] * 6), prereg, time.monotonic() + DEADLINE_S)
    ok_green = g["status"] == "PASS_non_inferior" and g["lower_bound_pp"] >= -5.0
    out["green"].append({"name": "all_pass", "ok": bool(ok_green), "report": g})
    # insufficient: 2 pairs
    ins, rc3 = analyse(_rows_from_pairs([(1, 1)] * 2), prereg, time.monotonic() + DEADLINE_S)
    out["insufficient"].append({"name": "n2_must_be_undecidable",
                                "ok": ins["status"] == "UNDECIDABLE(insufficient_pairs)", "report": ins})
    # mixed RED (directional): 6 pairs A=1,B=0 but only via excluded-null check
    out["deadline_branch"] = {"note": "DEADLINE guard verified by passing an already-expired guard", }
    r_dead, _ = analyse(_rows_from_pairs([(1, 1)]), prereg, time.monotonic() - 1)
    out["deadline_branch"]["status"] = r_dead.get("status")
    out["deadline_branch"]["ok"] = r_dead.get("status") == "STALL"
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--ledger", action="append", default=[])
    ap.add_argument("--json-out", default=str(ADOPTION / "noninf_report.json"))
    ap.add_argument("--prereg", default=str(PREREG))
    ap.add_argument("--self-test", action="store_true")
    args = ap.parse_args(argv)

    t0 = time.monotonic()
    prereg = read_json(args.prereg)
    if not prereg:
        print(json.dumps({"status": "BLOCKED", "reason": "prereg_missing"}, ensure_ascii=False))
        return 2
    if args.self_test:
        st = self_test(prereg)
        (ADOPTION / "noninf_redfirst.json").write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")
        (ADOPTION / "noninf_selftest.json").write_text(
            json.dumps({"mode": "synthetic", "generated_at": now(), "result": st}, ensure_ascii=False, indent=2),
            encoding="utf-8")
        print(json.dumps(st, ensure_ascii=False, indent=2))
        ok = all(x.get("ok") for x in st["red"] + st["green"] + st["insufficient"]) and st["deadline_branch"]["ok"]
        return 0 if ok else 1

    paths = args.ledger or [str(DEFAULT_LEDGER)]
    rows, bad = read_rows(paths)
    report, rc = analyse(rows, prereg, t0 + DEADLINE_S)
    report["ledgers"] = [str(Path(p)) for p in paths]
    report["read_errors"] = bad
    Path(args.json_out).write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return rc


if __name__ == "__main__":
    sys.exit(main())

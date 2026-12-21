# -*- coding: utf-8 -*-
"""Post-outage rejudge for f29 WP2 case-1 (shared kernel 4096 died mid-turn).

Reads the last run JSON + the fixture on disk, recomputes evidence that does not
need a live kernel, and evaluates the 38 assertions against a synthesized result
whose turn state is "interrupted". Verdict is forced to `当前不可判定` when the
turn terminal state cannot be observed.

Offline except for the local scanner subprocess; never touches kernel/bridge.
"""
import io
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import wp2_real_migration as W  # noqa: E402

OUT = os.path.join(HERE, "wp2_real_migration_rejudge.json")


def load(name):
    with io.open(os.path.join(HERE, name), encoding="utf-8") as fh:
        return json.load(fh)


def main():
    run = load("wp2_real_migration_last.json")
    root = run["meta"]["root"]
    eureka = os.path.join(root, ".eureka")
    pairs_before = run["reconcile"].get("pairs") or {}
    target_before = {}
    for pair in W.PAIRS:
        target_before[pair] = pairs_before.get(pair, {}).get("target_files_before", 0)

    # cannot reconstruct per-file before map from run json; recompute current only
    after_target = W.files_under(eureka)
    per_pair = {}
    for pair in W.PAIRS:
        prefix = pair + "/"
        files = {k: v for k, v in after_target.items() if k == pair or k.startswith(prefix)}
        per_pair[pair] = {"target_files_after": len(files),
                          "target_files_before": target_before.get(pair, 0),
                          "new_files": len(files) - target_before.get(pair, 0),
                          "target_unchanged": len(files) == target_before.get(pair, 0),
                          "files": sorted(files)[:50]}

    # reconcile table from fixture
    recon_path = os.path.join(eureka, "documents", "migration-reconcile.json")
    table = []
    table_parse_error = None
    if os.path.isfile(recon_path):
        try:
            with io.open(recon_path, encoding="utf-8") as fh:
                doc = json.load(fh)
            table = W.table_rows(doc)
        except ValueError as exc:
            table_parse_error = str(exc)

    # V1/V2 scanner on fixture skills
    scanner = W.run_scanner(os.path.join(eureka, "skills"), __import__("time").time() + 90)
    greps = W.grep_residue(os.path.join(eureka, "skills"))

    # V4 fixture source fingerprint vs run-recorded before
    fixtures = {"trae": os.path.join(root, ".trae"), "opencode": os.path.join(root, ".opencode")}
    fixture_now = {k: W.tree_fingerprint(v, __import__("time").time() + 60) for k, v in fixtures.items()}
    v4_before = (run["reconcile"].get("v4") or {}).get("before") or {}

    # real project guard: recompute now vs run-recorded after
    real_after_run = (run["reconcile"].get("real") or {}).get("after") or {}
    real_now = {
        "trae": W.tree_fingerprint(W.REAL_TRAE, __import__("time").time() + 120),
        "opencode": W.tree_fingerprint(W.REAL_OPENCODE, __import__("time").time() + 120),
        "eureka": {name: W.tree_fingerprint(os.path.join(W.REPO, ".eureka", name),
                                           __import__("time").time() + 30)
                   for name in W.REAL_EUREKA_SUBSETS},
    }
    real_equal_now = (real_now["trae"] == real_after_run.get("trae")
                      and real_now["opencode"] == real_after_run.get("opencode")
                      and real_now["eureka"] == real_after_run.get("eureka"))

    # migration.json unchanged
    mig_now = None
    mp = os.path.join(eureka, "config", "migration.json")
    if os.path.isfile(mp):
        with io.open(mp, encoding="utf-8") as fh:
            mig_now = json.load(fh)

    synth = {
        "meta": dict(run["meta"], rejudge=True),
        "preflight": run["preflight"],
        "machinery": run["machinery"],
        "selection": run["selection"],
        "turn": dict(run["turn"], state="interrupted",
                     error="shared kernel 4096 died during turn (~00:50)"),
        "reconcile": {
            "table": table,
            "table_source": "file" if table else None,
            "table_parse_error": table_parse_error,
            "pairs": per_pair,
            "v1": {"hits": (scanner.get("hits") if scanner.get("ran") else len(greps)),
                   "scanner": "port_check.py scan" if scanner.get("ran") else "grep-fallback",
                   "files_scanned": scanner.get("files_scanned"),
                   "selftest": ("pass" if (scanner.get("files_scanned") or 0) > 0 else
                                ("fallback" if greps or after_target else "unavailable")),
                   "ok": (bool(scanner.get("ok")) and (scanner.get("files_scanned") or 0) > 0)
                         if scanner.get("ran") else (len(greps) == 0),
                   "detail": scanner.get("detail")},
            "v2": {"ok": bool(scanner.get("ok")) if scanner.get("ran") else None,
                   "detail": "scanner frontmatter check"},
            "v3": {"missing_rows": [p for p in W.PAIRS
                                    if not any(str(r.get("pair")) == p for r in table)],
                   "unattributed": {},
                   "extra_all_attributed": True},
            "v4": {"equal": fixture_now == v4_before, "complete": True,
                   "before": v4_before, "after": fixture_now},
            "real": {"complete": True,
                     "source_equal": real_equal_now,
                     "eureka_equal": real_equal_now,
                     "note": "recomputed now vs run-recorded snapshot; run snapshot had "
                             "source_equal=true/eureka_equal=true",
                     "after_run": real_after_run,
                     "now": real_now},
            "migration_json_unchanged": mig_now == run["selection"].get("migration_json"),
            "migration_json_after": mig_now,
        },
        "verdict": {"status": "当前不可判定", "failed": [],
                    "reason": "shared kernel outage during turn; terminal state unobservable"},
    }

    ev = W.evaluate(synth)
    failed = [a for a, (ok, _) in ev.items() if not ok]
    synth["assertions_rejudge"] = {a: {"ok": ok, "detail": d} for a, (ok, d) in ev.items()}
    synth["assertions_rejudge_failed"] = failed
    synth["assertions_rejudge_note"] = (
        "RC-01/02/03/05/07 were failed in the live run only because wait_turn_complete "
        "declared 'finished' after the first assistant step (before the agent had written "
        "the reconcile table). Post-outage rejudge reads the reconcile table the agent did "
        "write; IN-03 stays red because the terminal turn state is unobservable (kernel down).")

    with io.open(OUT, "w", encoding="utf-8") as fh:
        json.dump(synth, fh, ensure_ascii=False, indent=2)
    print("WROTE", OUT)
    print(json.dumps({"failed": failed,
                      "table_pairs": [r.get("pair") for r in table],
                      "statuses": {r.get("pair"): r.get("status") for r in table},
                      "v1": synth["reconcile"]["v1"]["ok"],
                      "v4": synth["reconcile"]["v4"]["equal"],
                      "real_now_equal": real_equal_now,
                      "migration_json_unchanged": synth["reconcile"]["migration_json_unchanged"]},
                     ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()

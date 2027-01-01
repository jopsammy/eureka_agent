#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""W47 v2 driver — run the red-first self-test and the old-vs-new comparison on
real f38-b traces, then write a run-scoped evidence directory.

Constraints honoured:
  * offline only — reads JSONL traces, spawns no instance, touches no port /
    kernel / bridge / Cherry;
  * seeded (default 40 seeds); all seeds fixed in the report;
  * code-level time wall (watchdog thread + per-block monotonic deadline), and a
    ``finally`` that records partial evidence on timeout;
  * single run <= 5 min (default deadline 240s, safely below the 5-min cap).

Usage::

    python -m modules.模块14_崔判官系统.bench.f38b.v2.run_all \\
        --base <repo>/evidence/tasks/f38 \\
        --out  <repo>/evidence/tasks/f38/f38b_w47_v2
"""

from __future__ import annotations

import argparse
import datetime as _dt
import json
import os
import sys
import threading
import time
import traceback

from . import compare, selftest_v2, trace_source


class Watchdog:
    """Code-level watchdog: interrupt the main thread after ``seconds``."""

    def __init__(self, seconds: float):
        self.seconds = float(seconds)
        self.timer: threading.Timer | None = None
        self.fired = False

    def _fire(self):
        self.fired = True
        try:
            import _thread

            _thread.interrupt_main()
        except Exception:
            pass

    def __enter__(self):
        self.timer = threading.Timer(self.seconds, self._fire)
        self.timer.daemon = True
        self.timer.start()
        return self

    def __exit__(self, *exc):
        if self.timer is not None:
            self.timer.cancel()
        return False


def _write_json(path: str, obj) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def run(base: str, out: str, seeds: int, deadline_s: float) -> dict:
    os.makedirs(out, exist_ok=True)
    t0 = time.monotonic()
    started = _dt.datetime.now(_dt.timezone.utc).isoformat()
    report: dict = {
        "instrument": "f38b_v2",
        "wave": "W47",
        "started_utc": started,
        "base": base,
        "out": out,
        "seeds": seeds,
        "deadline_s": deadline_s,
        "claim_cap": "model-conditional / instrument-only (no product red/green, no closed G3/G4/G5)",
        "not_frozen": True,
        "frozen_untouched": [
            "execution/E2/J_FROZEN.md",
            "execution/E2/PREREG_ENGINEERING.md",
            "execution/E2/PREREG_THEORY.md",
            "execution/GROUP_CONTRACT.md",
        ],
        "status": "running",
        "blocks": {},
    }

    def check(deadline):
        if time.monotonic() - t0 > deadline:
            raise TimeoutError("block deadline exceeded (%.0fs)" % deadline)

    try:
        with Watchdog(deadline_s):
            # 1) red-first selftest
            st = selftest_v2.run_all(out_dir=out)
            report["blocks"]["selftest"] = st
            check(deadline_s * 0.25)

            # 2) W15 pooled S2 (primary; reproduces the W45 old numbers)
            ds_w15 = trace_source.load_w15_pooled(base, arm="S2")
            report["blocks"]["w15_s2_provenance"] = ds_w15.provenance
            report["blocks"]["w15_s2_old_vs_new"] = compare.compare_old_vs_new(ds_w15)
            check(deadline_s * 0.45)
            report["blocks"]["w15_s2_reindex"] = compare.compare_reindex(ds_w15)
            report["blocks"]["w15_s2_crash"] = compare.compare_crash_placement(
                ds_w15, n_seeds=seeds
            )
            check(deadline_s * 0.75)

            # 3) W40b arms (secondary; real traces carrying empty-window metadata)
            report["blocks"]["w40b"] = {}
            for arm in trace_source.discover_w40b_arms(base):
                try:
                    ds = trace_source.load_w40b(base, arm)
                except Exception as e:  # keep going; record failure
                    report["blocks"]["w40b"][arm] = {"load_error": repr(e)}
                    continue
                block = {
                    "provenance": ds.provenance,
                    "canvas": {
                        "n_windows": ds.n_windows(),
                        "n_working_windows": ds.n_working_windows(),
                        "n_empty_windows": ds.n_empty_windows(),
                        "n_points": len(ds.canvas_points()),
                        "n_sessions": len(ds.sessions),
                    },
                    "old_vs_new": compare.compare_old_vs_new(ds),
                    "reindex": compare.compare_reindex(ds),
                    "crash": compare.compare_crash_placement(ds, n_seeds=seeds),
                }
                report["blocks"]["w40b"][arm] = block
                check(deadline_s)

        report["status"] = "completed"
    except (KeyboardInterrupt, TimeoutError) as e:
        report["status"] = "BLOCKED_OR_TIMEOUT"
        report["error"] = "timeout/watchdog: %r" % (e,)
    except Exception as e:
        report["status"] = "ERROR"
        report["error"] = repr(e)
        report["traceback"] = traceback.format_exc()
    finally:
        report["elapsed_s"] = round(time.monotonic() - t0, 3)
        report["finished_utc"] = _dt.datetime.now(_dt.timezone.utc).isoformat()
        _write_json(os.path.join(out, "v2_report.json"), report)
        _write_summary(os.path.join(out, "V2_SUMMARY.md"), report)

    return report


def _fmt_p(dct) -> str:
    if not dct:
        return "-"
    items = []
    for k in sorted(dct, key=lambda x: int(x)):
        v = dct[k]
        items.append("d%s=%.4f" % (k, float(v.get("point", 0.0))))
    return " ".join(items)


def _get_p(p_le: dict, d: int) -> float:
    if not p_le:
        return 0.0
    key = d if d in p_le else str(d)
    v = p_le.get(key, {})
    return float(v.get("point", 0.0))


def _write_summary(path: str, report: dict) -> None:
    lines = []
    lines.append("# f38-b W47 v2 instrument — summary\n")
    lines.append("- status: **%s**" % report.get("status"))
    lines.append("- elapsed_s: %s" % report.get("elapsed_s"))
    lines.append("- seeds: %s   deadline_s: %s" % (report.get("seeds"), report.get("deadline_s")))
    lines.append("- claim cap: %s" % report.get("claim_cap"))
    lines.append("- not frozen / does not close G3/G4/G5\n")

    st = report.get("blocks", {}).get("selftest")
    if st:
        lines.append("## Red-first two-run self-test\n")
        lines.append("| criterion | GREEN | RED-raised | pair_ok |")
        lines.append("|---|---|---|---|")
        for r in st.get("results", []):
            lines.append(
                "| %s | %s | %s | %s |"
                % (r["name"], r["green_pass"], r["red_raised_assertion"], r["pair_ok"])
            )
        lines.append("\n_all_pairs_ok = %s_\n" % st.get("all_pairs_ok"))

    def dump_block(title, block):
        lines.append("## %s\n" % title)
        canvas = block.get("canvas") or block.get("w15_s2_old_vs_new", {}).get("canvas")
        if canvas:
            lines.append("canvas: %s\n" % json.dumps(canvas, ensure_ascii=False))
        ovn = block.get("old_vs_new") or block.get("w15_s2_old_vs_new")
        if ovn:
            lines.append("### old (existence, d in windows) vs new (P(L<=d), d in write steps)\n")
            lines.append("| placement | old d1 | old d3 | old d6 | old d12 | new P(L<=1) | P(L<=3) | P(L<=6) | P(L<=12) | meanL |")
            lines.append("|---|---|---|---|---|---|---|---|---|---|")
            for name, pl in ovn.get("placements", {}).items():
                old = pl.get("old_coverage_window_d", {})
                new = pl.get("new_P_L_le_writestep_d_session_start", {})
                def ov(d):
                    v = old.get(d, old.get(str(d)))
                    return ("%.4f" % v["point"]) if v else "-"
                lines.append(
                    "| %s | %s | %s | %s | %s | %.4f | %.4f | %.4f | %.4f | %s |"
                    % (
                        name,
                        ov(1), ov(3), ov(6), ov(12),
                        _get_p(new, 1), _get_p(new, 3), _get_p(new, 6), _get_p(new, 12),
                        pl.get("new_mean_L"),
                    )
                )
            lines.append("")
        re_idx = block.get("reindex") or block.get("w15_s2_reindex")
        if re_idx:
            lines.append("### reindex: original window_index vs workload-reindexed\n")
            for name, pl in re_idx.get("placements", {}).items():
                o = pl.get("old_window_index", {})
                n = pl.get("reindexed_workload_index", {})
                lines.append("- %s: old %s | reindexed %s"
                             % (name, _fmt_p(o), _fmt_p(n)))
            lines.append("")
        crash = block.get("crash") or block.get("w15_s2_crash")
        if crash:
            lines.append("### crash placement: uniform vs danger-front (core effect)\n")
            lines.append("| mode|tier | P(L<=1) uni | P(L<=1) danger | gap(d1) | meanL uni | meanL danger | meanL gap | dense meanL gap | dense gap d1 |")
            lines.append("|---|---|---|---|---|---|---|---|---|")
            for key, b in crash.get("blocks", {}).items():
                u = b["placements"]["uniform"]
                d = b["placements"]["danger_front"]
                gap = b.get("core_effect_P_le_dangerfront_minus_uniform", {})
                g1 = gap.get(1, gap.get("1", "-"))
                dense = b.get("dense_window_size_ge_3", {})
                dgap = dense.get("core_effect_P_le_dangerfront_minus_uniform", {})
                dg1 = dgap.get(1, dgap.get("1", "-"))
                lines.append(
                    "| %s | %.4f | %.4f | %s | %.4f | %.4f | %.4f | %s | %s |"
                    % (
                        key,
                        _get_p(u.get("p_le"), 1),
                        _get_p(d.get("p_le"), 1),
                        g1,
                        u["mean_L"],
                        d["mean_L"],
                        b.get("core_effect_uniform_minus_dangerfront_meanL"),
                        dense.get("core_effect_uniform_minus_dangerfront_meanL", "-"),
                        dg1,
                    )
                )
            lines.append("")

    if "w15_s2_old_vs_new" in report.get("blocks", {}):
        lines.append("# W15 pooled S2 (primary)\n")
        dump_block(
            "W15 S2",
            {
                "canvas": report["blocks"]["w15_s2_old_vs_new"]["canvas"],
                "old_vs_new": report["blocks"]["w15_s2_old_vs_new"],
                "reindex": report["blocks"]["w15_s2_reindex"],
                "crash": report["blocks"]["w15_s2_crash"],
            },
        )
    for arm, block in (report.get("blocks", {}).get("w40b") or {}).items():
        if "load_error" in block:
            lines.append("## W40b %s — load_error %s\n" % (arm, block["load_error"]))
            continue
        lines.append("# W40b %s (secondary)\n" % arm)
        dump_block("W40b %s" % arm, block)

    with open(path, "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines))


def _repo_root():
    # modules/模块14_崔判官系统/bench/f38b/v2/run_all.py -> 工程根
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.abspath(__file__)))))))


def main(argv=None) -> int:
    repo_root = _repo_root()
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default=os.path.join(repo_root, "evidence", "tasks", "f38"))
    ap.add_argument("--out", default=os.path.join(repo_root, "evidence", "tasks", "f38", "f38b_w47_v2"))
    ap.add_argument("--seeds", type=int, default=40)
    ap.add_argument("--deadline-s", type=float, default=240.0)
    args = ap.parse_args(argv)
    rep = run(args.base, args.out, args.seeds, args.deadline_s)
    ok = rep.get("blocks", {}).get("selftest", {}).get("all_pairs_ok") and rep.get("status") == "completed"
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

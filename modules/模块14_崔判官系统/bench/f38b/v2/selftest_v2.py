#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Red-first two-run self-test for the v2 instrument.

Every new criterion is proven *non-tautological* with a two-run pair:

  * **RED**   — a counterfactual assertion built on the same fixture that must
                raise ``AssertionError`` (proves the criterion can fail / is not
                always-true);
  * **GREEN** — the positive assertion that must pass.

Both runs must behave as expected for the criterion to count. Results are written
as JSON so the W47 report can cite them. std-lib only, seeded, offline.
"""

from __future__ import annotations

import json
import os
import time

from . import crash_model, loss_metric, reindex, trace_source


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _p(sid: str, wi: int, seq: int, b: int = 10) -> loss_metric.Point:
    return loss_metric.Point(sid, wi, seq, b)


def _feat(sid, wi, seq, pos, size, b, bn, run) -> crash_model.StepFeature:
    return crash_model.StepFeature(sid, wi, seq, pos, size, b, bn, run)


# ---------------------------------------------------------------------------
# Harness
# ---------------------------------------------------------------------------


class RedGreenHarness:
    def __init__(self, deadline_s: float = 60.0):
        self.t0 = time.time()
        self.deadline_s = deadline_s
        self.results: list[dict] = []

    def check(self, name: str, green, red, note: str = "") -> dict:
        if time.time() - self.t0 > self.deadline_s:
            raise TimeoutError("selftest deadline exceeded (%.0fs)" % self.deadline_s)
        green_ok = False
        green_err = None
        try:
            green()
            green_ok = True
        except AssertionError as e:
            green_err = "green raised: %s" % (e,)
        red_raised = False
        red_err = None
        try:
            red()
        except AssertionError as e:
            red_raised = True
            red_err = str(e)
        except Exception as e:  # non-assertion error is not a valid RED
            red_err = "red raised non-AssertionError %r" % (e,)
            red_raised = False
        ok = green_ok and red_raised
        rec = {
            "name": name,
            "green_pass": green_ok,
            "red_raised_assertion": red_raised,
            "pair_ok": ok,
            "red_assertion_message": red_err,
            "note": note,
        }
        if not green_ok:
            rec["green_error"] = green_err
        self.results.append(rec)
        return rec

    def all_ok(self) -> bool:
        return all(r["pair_ok"] for r in self.results)

    def dump(self) -> dict:
        return {
            "n_checks": len(self.results),
            "all_pairs_ok": self.all_ok(),
            "results": self.results,
        }


# ---------------------------------------------------------------------------
# Criteria
# ---------------------------------------------------------------------------


def run_all(out_dir: str | None = None) -> dict:
    h = RedGreenHarness(deadline_s=60.0)
    sid = "ses_fixture"

    # --- C1: loss measures magnitude (write steps), not existence ----------
    def c1_green():
        safe = [_p(sid, 1, 1)]
        sess = [_p(sid, 1, 1), _p(sid, 1, 42)]
        L_far = loss_metric.loss_for_crash(_p(sid, 1, 42), safe, sess)
        L_near = loss_metric.loss_for_crash(_p(sid, 1, 2), safe, sess)
        assert L_far == 41, "L must be 42-1=41, got %r" % (L_far,)
        assert L_near == 1, "L must be 2-1=1, got %r" % (L_near,)
        assert loss_metric.p_loss_le([L_far, L_near], 1) == 0.5

    def c1_red():
        safe = [_p(sid, 1, 1)]
        sess = [_p(sid, 1, 1), _p(sid, 1, 42)]
        L_far = loss_metric.loss_for_crash(_p(sid, 1, 42), safe, sess)
        # counterfactual: existence-style claim that "any earlier safe => lost 1"
        assert L_far == 1, "COUNTERFACTUAL: far crash collapses to L=1"

    h.check(
        "C1_loss_magnitude_not_existence",
        c1_green,
        c1_red,
        note="L(seq42)=41 vs L(seq2)=1; P(L<=1)=0.5 not 1.0",
    )

    # --- C2: session-start fallback vs ceiling caliber ---------------------
    def c2_green():
        sess = [_p(sid, 1, 5), _p(sid, 1, 6)]
        crash = _p(sid, 1, 5)  # first step, no earlier safe
        L_ss = loss_metric.loss_for_crash(crash, [], sess, loss_metric.CALIBER_SESSION_START)
        L_ce = loss_metric.loss_for_crash(crash, [], sess, loss_metric.CALIBER_CEILING)
        assert L_ss == 1, "first step session-start L must be 1, got %r" % (L_ss,)
        assert L_ce == loss_metric.L_CEILING
        assert loss_metric.p_loss_le([L_ce], 12) == 0.0

    def c2_red():
        sess = [_p(sid, 1, 5), _p(sid, 1, 6)]
        crash = _p(sid, 1, 5)
        L_ss = loss_metric.loss_for_crash(crash, [], sess, loss_metric.CALIBER_SESSION_START)
        # counterfactual: session-start must NOT equal the ceiling sentinel
        assert L_ss == loss_metric.L_CEILING, "COUNTERFACTUAL: fallback==ceiling"

    h.check(
        "C2_two_calibers_session_start_vs_ceiling",
        c2_green,
        c2_red,
        note="no-safe -> session_start L=1 vs ceiling L=L_CEILING (never <=d)",
    )

    # --- C3: reindex collapses empty-window gaps ---------------------------
    win = [
        reindex.WindowMeta(sid, 1, False),
        reindex.WindowMeta(sid, 2, True),   # empty
        reindex.WindowMeta(sid, 3, False),
    ]

    def c3_green():
        g = reindex.gap_report(win)
        rmap = g["reindex_map"]
        old = reindex.window_distance_old(1, 3)
        new = reindex.window_distance_new(1, 3, rmap)
        assert old == 2, "old distance 1..3 must be 2, got %r" % (old,)
        assert new == 1, "reindexed distance must be 1, got %r" % (new,)
        assert new < old
        assert g["n_empty"] == 1

    def c3_red():
        rmap = reindex.gap_report(win)["reindex_map"]
        new = reindex.window_distance_new(1, 3, rmap)
        # counterfactual: claim the gap survives reindex (new == old == 2)
        assert new == 2, "COUNTERFACTUAL: empty window still inflates distance"

    h.check(
        "C3_reindex_empty_window_zero_distance",
        c3_green,
        c3_red,
        note="windows 1,(empty 2),3 -> old dist 2, new dist 1",
    )

    # --- C4: risk-conditioned hazard is feature-monotone -------------------
    low_risk = _feat(sid, 1, 1, pos=0, size=6, b=10, bn=0.05, run=0.0)
    high_risk = _feat(sid, 1, 6, pos=5, size=6, b=1000, bn=1.0, run=1.0)

    def c4_green():
        for tier in ("low", "medium", "high"):
            hh = crash_model.hazard(high_risk, tier)
            hl = crash_model.hazard(low_risk, tier)
            assert hh >= hl, "high-risk hazard must be >= low-risk hazard in %s (%.3f vs %.3f)" % (tier, hh, hl)
        assert crash_model.hazard(high_risk, "high") > crash_model.hazard(high_risk, "low")

    def c4_red():
        # counterfactual: early small write is *riskier* than tail big-write run
        assert crash_model.hazard(low_risk, "high") > crash_model.hazard(high_risk, "high"), \
            "COUNTERFACTUAL: early small write has higher hazard"

    h.check(
        "C4_risk_conditioned_hazard_monotone",
        c4_green,
        c4_red,
        note="tail+big+run step has >= hazard of early small step; high tier > low tier",
    )

    # --- C5: Y_phys is sparse (not constant label) -------------------------
    feats = [
        _feat(sid, 1, s + 1, pos=s, size=8, b=(200 if s >= 6 else 10), bn=(0.9 if s >= 6 else 0.05), run=(1.0 if s >= 6 else 0.0))
        for s in range(8)
    ]

    def _phys_counts(tier="high", n=60):
        total_steps = 0
        total_crash = 0
        never = None
        per_step = {}
        for seed in range(n):
            cs = crash_model.generate_crashes(feats, "risk_conditioned", tier, seed)
            total_steps += len(feats)
            total_crash += len(cs.y_phys)
            for f in cs.y_phys:
                per_step[f.seq] = per_step.get(f.seq, 0) + 1
            for f in feats:
                per_step.setdefault(f.seq, 0)
        never = sum(1 for f in feats if per_step.get(f.seq, 0) == 0)
        return total_steps, total_crash, never

    def _crash_per_step(tier="high", n=60):
        d = {}
        for seed in range(n):
            cs = crash_model.generate_crashes(feats, "risk_conditioned", tier, seed)
            for f in cs.y_phys:
                d.setdefault(f.seq, [f.pos_in_window, 0])
                d[f.seq][1] += 1
        return d

    def c5_green():
        total_steps, total_crash, _ = _phys_counts()
        # label not constant: sparse crashes, well below "every tool_event"
        rate = total_crash / float(total_steps)
        assert 0.0 < rate < 0.5, "Y_phys must be sparse (rate %.3f in (0,0.5))" % (rate,)
        # most seeds are NOT "every step is a disaster"
        mixed = 0
        for seed in range(60):
            n = len(crash_model.generate_crashes(feats, "risk_conditioned", "high", seed).y_phys)
            if 0 <= n < len(feats):
                mixed += 1
        assert mixed > 30, "most seeds must not label every step a disaster (%d/60)" % (mixed,)
        # risk conditioning: tail/big steps crash more often than early small steps
        per = _crash_per_step()
        low = [per[s.seq][1] for s in feats if s.pos_in_window < 6]
        high = [per[s.seq][1] for s in feats if s.pos_in_window >= 6]
        low_avg = sum(low) / len(low)
        high_avg = sum(high) / len(high)
        assert high_avg > low_avg, "tail/big crash rate %.2f must exceed early/small %.2f" % (high_avg, low_avg)

    def c5_red():
        # counterfactual: digest the claim that *every* step is a disaster (old defect)
        cs = crash_model.generate_crashes(feats, "risk_conditioned", "high", 0)
        assert len(cs.y_phys) == len(feats), "COUNTERFACTUAL: every tool_event is a disaster (label=1)"

    h.check(
        "C5_y_phys_non_degenerate_label",
        c5_green,
        c5_red,
        note="Y_phys sparse & risk-skewed; not every tool_event is a disaster",
    )

    # --- C6: old existence vs new magnitude diverge -----------------------
    def c6_green():
        safe = [(sid, 1, 1)]
        dis = [(sid, 1, 2), (sid, 1, 42)]
        # old: both covered at d=1 (same window, strictly earlier safe)
        old = sum(_w16_ind(safe, dis, 1)) / len(dis)
        # new: P(L<=1) = 1/2
        losses = [loss_metric.loss_for_crash(_p(*c), [_p(*s) for s in safe], [_p(*x) for x in dis]) for c in dis]
        new = loss_metric.p_loss_le(losses, 1)
        assert old == 1.0, "old existence must cover both, got %r" % (old,)
        assert new == 0.5, "new magnitude must cover one, got %r" % (new,)
        assert old != new

    def c6_red():
        safe = [(sid, 1, 1)]
        dis = [(sid, 1, 2), (sid, 1, 42)]
        old = sum(_w16_ind(safe, dis, 1)) / len(dis)
        # counterfactual: old existence == new magnitude (the defect we are fixing)
        assert old == 0.5, "COUNTERFACTUAL: old existence metric already discriminates magnitude"

    h.check(
        "C6_old_vs_new_discriminate",
        c6_green,
        c6_red,
        note="existence covers 2/2 at d=1; magnitude P(L<=1)=1/2",
    )

    # --- C7: placement leak guard -----------------------------------------
    def c7_green():
        chosen = crash_model.place_uniform(feats, 1, 0)
        assert len(chosen) > 0
        crash_model.LeakGuard.assert_placement_blind(None, [feats])  # features-only is fine

    def c7_red():
        cs = crash_model.generate_crashes(feats, "risk_conditioned", "high", 0)
        # counterfactual: passing crash truth into placement must raise
        crash_model.LeakGuard.assert_placement_blind(cs, [cs])

    h.check(
        "C7_placement_truth_leak_guard",
        c7_green,
        c7_red,
        note="placement only receives features; passing CrashSet raises",
    )

    result = h.dump()
    result["deadline_s"] = h.deadline_s
    result["elapsed_s"] = round(time.time() - h.t0, 3)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
        with open(os.path.join(out_dir, "selftest_results.json"), "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
    return result


# local copy so C6 can use the exact old indicator without importing compare
def _w16_ind(safe, dis, d):
    out = []
    for (s, wi, seq) in dis:
        ok = False
        for (s2, w2, q2) in safe:
            if s2 != s:
                continue
            if not ((w2, q2) < (wi, seq)):
                continue
            dw = 0 if w2 == wi else (wi - w2)
            if dw <= d:
                ok = True
                break
        out.append(1 if ok else 0)
    return out


if __name__ == "__main__":
    res = run_all()
    print(json.dumps(res, ensure_ascii=False, indent=2))
    raise SystemExit(0 if res["all_pairs_ok"] else 1)

# -*- coding: utf-8 -*-
"""f24 B2 static rescan (2026-11-10) -- STATIC EVIDENCE ONLY.

Hard constraints (self-imposed, code level):
  * whole-script hard deadline = 110s (< 120s); every loop tick checks it
  * no dev instance, no CDP, no shared kernel/bridge/23333, no process kill
  * pure read-only JSON / text parsing; no product or test code is executed
  * resource gate: RSS < 1024MB and system avail >= 6144MB, else abort
  * finally: writes static_wall.json (wall values + cleanup note), closes handles

Outputs (all under this directory only):
  rescan.json            per-item static rescan (paths + points + D10 + caveats)
  counts_recompute.json  derived 65/136 counts + stale-chain comparison
  APPENDIX_POINTS.md     full per-point table (136 rows)
  static_wall.json       wall / resource / integrity trail

Never overwrites authoritative chains.
"""
import hashlib
import json
import os
import sys
import textwrap
import time
import traceback

START = time.monotonic()
DEADLINE_S = 110.0
STEP_S = 30.0
OUTDIR = os.path.dirname(os.path.abspath(__file__))
REPO = r"D:\eureka_agent"
CH = os.path.join(REPO, "test_reports", "f24gb", "channelB", "live", "chains")
W6SL = os.path.join(REPO, "test_reports", "f24gb", "w6_shardlive")
W6K = os.path.join(REPO, "test_reports", "f24gb", "w6_g1k")
D10R = os.path.join(REPO, "test_reports", "f24gb", "w6_d10_review")
D10FIX = os.path.join(REPO, "test_reports", "f24", "d10_fix")
D10RES = os.path.join(REPO, "test_reports", "f24gb", "channelB", "live",
                      "f13_evidence", "B_47", "cases", "f13_t9n_e28_live", "recheck_result.json")

WALL = {
    "schema": "f24gb.static_rescan.wall.v1",
    "case_id": "f24-b2-static-rescan-20261110",
    "case_timeout_s": 120,
    "whole_timeout_s": 300,
    "step_timeout_s": 30,
    "stall_s": 30,
    "mode": "pure_static_json_parse",
    "execution_path": "direct python (allowed: non-test static evidence; no product/test code executed)",
    "adapter_required": False,
    "adapter_reason": "static JSON/text parsing only; no product/test code execution, no dev/CDP/shared surface",
    "started_at": time.strftime("%Y-%m-%d %H:%M:%S"),
}
WALL_OUT = {}
RES = {
    "schema": "f24gb.static_rescan.v1",
    "generated_at": time.strftime("%Y-%m-%d %H:%M:%S"),
    "scope": "f24 B2 BLOCKED/UNDECIDABLE/TIMEOUT static rescan; paths 65 + points 136",
    "mode": "static-only (no live, no dev, no CDP, no shared surface)",
    "four_anchors_read": {
        "spec.md": os.path.join(REPO, ".trae", "specs", "f24-golden-baseline", "spec.md"),
        "topology.md": os.path.join(REPO, ".trae", "specs", "f24-golden-baseline", "topology.md"),
        "tasks.md": os.path.join(REPO, ".trae", "specs", "f24-golden-baseline", "tasks.md"),
        "checklist.md": os.path.join(REPO, ".trae", "specs", "f24-golden-baseline", "checklist.md"),
        "read_date": "2026-11-10",
        "granularity": "full text (all 4 anchors + note.md + 6 briefs + chains/w6_shardlive/GB1_STATIC_SUMMARY)",
    },
}


def tick(where):
    el = time.monotonic() - START
    if el > DEADLINE_S:
        raise TimeoutError("whole_script_deadline_exceeded at %s (%.3fs > %.1fs)" % (where, el, DEADLINE_S))
    if el > STEP_S and where.endswith(":start"):
        raise TimeoutError("step_budget_exceeded at %s (%.3fs)" % (where, el))


def jload(path):
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def resource_gate():
    out = {"psutil": False, "avail_mb": None, "rss_mb": None, "blocked_reason": None}
    try:
        import psutil  # type: ignore
        out["psutil"] = True
        proc = psutil.Process()
        out["rss_mb"] = round(proc.memory_info().rss / 1048576.0, 1)
        out["avail_mb"] = round(psutil.virtual_memory().available / 1048576.0, 1)
    except Exception as exc:  # measurement unavailable -> honest record, no fabricated pass
        out["error"] = "resource measurement unavailable: %r" % (exc,)
        return out
    if out["rss_mb"] is not None and out["rss_mb"] > 1024:
        out["blocked_reason"] = "rss>1024MB"
    if out["avail_mb"] is not None and out["avail_mb"] < 6144:
        out["blocked_reason"] = "avail<6144MB"
    return out


# --------------------------------------------------------------------------- #
# Authoritative basis (provenance, not chains six_value)
#   PASS/UND/BLOCKED/dash lists = ledger/b2_run_20261108_brief.md 5.1 (W6-G1k authoritative re-derivation)
#   deltas = F24-SHARDLIVE 2026-11-08 (w6_shardlive/counts_recompute.json) + D10 review (no further delta)
# --------------------------------------------------------------------------- #
PASS_B = """B01-G01 B01-G02 B01-G03 B01-G04 B01-G05 B01-G06 B01-G08 B01-G09
B02-V02 B02-V03 B02-V05 B02-V06 B02-V07 B02-V09 B02-V10 B02-V12 B02-V13 B02-V14
B03-D01 B03-D04 B03-D05 B03-D08 B03-D09 B03-D10
B04-F14
B05-E01 B05-E02 B05-E04 B05-E06 B05-E08 B05-E09 B05-E14""".split()
UND_B = "B01-G07 B02-V04 B02-V08 B03-D02 B03-D03 B03-D06 B03-D07".split()
BLK_B = """B02-V01 B03-D11
B04-F01 B04-F02 B04-F03 B04-F04 B04-F05 B04-F06 B04-F07 B04-F08 B04-F10 B04-F11
B04-F12 B04-F13 B04-F15 B04-F16
B05-E03 B05-E05 B05-E07 B05-E10 B05-E11 B05-E12 B05-E13 B05-E15""".split()
DASH_B = "B02-V11 B04-F09".split()

DELTA = {
    "B04-F12": "PASS",          # BLOCKED -> PASS (chain counterfactual)
    "B03-D10": "FAIL",          # PASS -> FAIL (real oracle; D10 review confirmed)
    "B04-F01": "UNDECIDABLE", "B04-F02": "UNDECIDABLE", "B04-F03": "UNDECIDABLE",
    "B04-F04": "UNDECIDABLE", "B04-F05": "UNDECIDABLE", "B04-F06": "UNDECIDABLE",
    "B05-E12": "UNDECIDABLE", "B05-E13": "UNDECIDABLE", "B05-E15": "UNDECIDABLE",
}

# --------------------------------------------------------------------------- #
# Curated static classification of every non-PASS path (reason / owner / path-out / live?)
# --------------------------------------------------------------------------- #
GBB = "GB-B lead"
GBL = "GB-LIVE lead"
RT = "GB-RT lead / cross-branch-coordination"
U0 = "modules/模块0_核适配层 u0_governance_consumer._backfill_ownership_publish + cherry EurekaAgentService.handleSubagentStart (settle gate)"

CAT = {
    "B03-D10": dict(cat="product_red", owner=U0, live=True, static_doable=False, human=True,
        elim="F05-D10 combo fix already landed statically (channel A 2/2 PASS; MDLT v2/v4/v6 3/3 PASS on delivered path). NOT live-effective: shared bridge 8770 not restarted -> sync backfill not loaded (R1); post-fix DROPPED(settled) live PASS not captured (R2). Verdict flip requires a live rerun after a coordinated bridge restart; chain stays FAIL until then.",
        evidence=["test_reports/f24gb/w6_d10_review/**", "test_reports/f24gb/channelB/live/f13_evidence/B_47/cases/f13_t9n_e28_live/recheck_result.json", "test_reports/f24/d10_fix/**", "ledger/f05_d10_brief.md"]),
    "B01-G07": dict(cat="no_binary_oracle", owner=GBB, live=True, static_doable=True, human=False,
        elim="Design binary oracle: export-package integrity boolean + session admission boolean; then run live.",
        evidence=["ledger/b2_run_20261108_brief.md 7.1"]),
    "B02-V04": dict(cat="fixture_legal_domain", owner=GBB + " / cross-branch", live=True, static_doable=False, human=True,
        elim="Contract target currently lands in sandbox/public (outside legal domain, governance correctly rejects). Needs an authorized legal-domain fixture (public/ write -> s0601 / human authorization), then live rerun.",
        evidence=["ledger/b2_brief.md 12.2", "ledger/b2_run_20261108_brief.md 7.1"]),
    "B02-V08": dict(cat="fixture_legal_domain", owner=GBB + " / cross-branch", live=True, static_doable=False, human=True,
        elim="Same as B02-V04 (Geass structurally unreachable with out-of-domain target); needs authorized legal-domain fixture + live.",
        evidence=["ledger/b2_brief.md 12.2"]),
    "B03-D02": dict(cat="no_binary_oracle", owner=GBB, live=True, static_doable=True, human=True,
        elim="Observation-only case; needs a dedicated binary oracle (static design) OR human authorization for a ~700s window; then live.",
        evidence=["ledger/b2_run_20261108_brief.md 7.1"]),
    "B03-D03": dict(cat="no_binary_oracle", owner=GBB, live=True, static_doable=True, human=False,
        elim="Observation without verdict + panel not mounted; define P1-P4 binary predicate + panel read-back, then live.",
        evidence=["ledger/b2_run_20261108_brief.md 7.1"]),
    "B03-D06": dict(cat="fixture_onboarding", owner=GBL, live=True, static_doable=True, human=False,
        elim="onboarding fixture barrier; add f24gb-local fixture_prepare (no shared pw_e2lib change) and rerun live.",
        evidence=["ledger/f24_d10_review_brief.md 9 X2"]),
    "B03-D07": dict(cat="partial_subpath", owner=GBB, live=True, static_doable=False, human=False,
        elim="e19: B1 PASS, B2 not reached. Add B2 reconcile/click sub-shard and rerun live.",
        evidence=["ledger/b2_run_20261108_brief.md 7.1"]),
    "B04-F01": dict(cat="fixture_onboarding", owner=GBL, live=True, static_doable=True, human=False,
        elim="onboarding-completed=null blocks prepare(); f24gb-local fixture_prepare then live (staged act/settle already built).",
        evidence=["test_reports/f24gb/w6_shardlive/case_verdicts.json"]),
    "B04-F02": dict(cat="fixture_onboarding", owner=GBL, live=True, static_doable=True, human=False,
        elim="Same onboarding fixture barrier; bounded runner already built; fix fixture then live.",
        evidence=["test_reports/f24gb/w6_shardlive/case_verdicts.json"]),
    "B04-F03": dict(cat="fixture_onboarding", owner=GBL, live=True, static_doable=True, human=False,
        elim="Same onboarding fixture barrier; staged act/settle built; fix fixture then live.",
        evidence=["test_reports/f24gb/w6_shardlive/case_verdicts.json"]),
    "B04-F04": dict(cat="fixture_onboarding", owner=GBL, live=True, static_doable=True, human=False,
        elim="Same onboarding fixture barrier; staged act/settle built; fix fixture then live.",
        evidence=["test_reports/f24gb/w6_shardlive/case_verdicts.json"]),
    "B04-F05": dict(cat="fixture_onboarding", owner=GBL, live=True, static_doable=True, human=False,
        elim="Same onboarding fixture barrier; staged act/settle built; fix fixture then live.",
        evidence=["test_reports/f24gb/w6_shardlive/case_verdicts.json"]),
    "B04-F06": dict(cat="no_binary_oracle", owner=GBB, live=True, static_doable=True, human=False,
        elim="Passive-SSE observation only: no binary product oracle + case-id collision (B05-E06 vs B04-F06, D-T2). Unify case-id and define binary oracle, else accept permanent UNDECIDABLE at V-GB-2.",
        evidence=["ledger/f24_shardlive_brief.md X4", "test_reports/f24gb/w6_shardlive/case_verdicts.json"]),
    "B05-E12": dict(cat="fixture_model_unbound", owner=GBL, live=True, static_doable=True, human=False,
        elim="Injection not established: instance active session model='' (unbound). Zero-DB-write path = f24gb fixture creating a session with explicit model (proved by D10); instance-userData UPDATE alternative needs human authorization. Then live.",
        evidence=["ledger/f24_d10_review_brief.md 9 X1", "test_reports/f24gb/w6_shardlive/edge/E12/probe_result.json"]),
    "B05-E13": dict(cat="fixture_model_unbound", owner=GBL, live=True, static_doable=True, human=False,
        elim="Same model-unbound injection barrier as E12 (ledger readable: U1 10930 rows / submission 3411 rows). Same fix then live.",
        evidence=["ledger/f24_d10_review_brief.md 9 X1", "test_reports/f24gb/w6_shardlive/edge/E13/probe_result.json"]),
    "B05-E15": dict(cat="no_binary_oracle_by_design", owner=GBB + " / human (V-GB-2)", live=False, static_doable=False, human=True,
        elim="By design permanently UNDECIDABLE: machine checklist only, human final disposition required. Needs explicit per-item acceptance at V-GB-2; no live can flip it.",
        evidence=["ledger/f24_shard_static_brief.md 2", "test_reports/f24gb/w6_shardlive/edge/E15/probe_result.json"]),
    "B02-V01": dict(cat="resource", owner=GBB, live=True, static_doable=False, human=False,
        elim="Resource gate (avail<6144/7000). Rerun in a window with avail>=7000MB; heavy shard.",
        evidence=["ledger/b2_brief.md 9.3"]),
    "B03-D11": dict(cat="host_oracle_in_aggregate", owner=GBB, live=True, static_doable=False, human=True,
        elim="Probe has no oracle; verdict lives in w4prime_aggregate (>=3 rounds) + watchdog 135/150s. Design fork: aggregate oracle vs exclude from single-case six-value (human/spec decision), then aggregate live run.",
        evidence=["ledger/f24_shard_static_brief.md 一"]),
    "B04-F07": dict(cat="decompose_manifest", owner=GBB, live=True, static_doable=False, human=False,
        elim="Manifest with 11 sub-cases already generated (static done); execute sub-cases live, <=2 per batch, case46 excluded.",
        evidence=["test_reports/f24gb/w6_shardlive/manifests/B04-F07.json"]),
    "B04-F08": dict(cat="shared_surface_restricted", owner=RT, live=True, static_doable=False, human=True,
        elim="Needs self-managed bridge 8775 (SI private surface) + cross-branch coordination; not executable on the shared 8770.",
        evidence=["test_reports/f24gb/channelB/live/chains/long_shards.json"]),
    "B04-F10": dict(cat="shared_surface_restricted", owner=RT, live=True, static_doable=False, human=True,
        elim="Would kill shared bridge 8770; requires SI private bridge (28770) provisioning or coordination authorization.",
        evidence=["test_reports/f24gb/channelB/live/chains/shared_surface_plan.json"]),
    "B04-F11": dict(cat="shared_surface_restricted", owner=RT, live=True, static_doable=False, human=True,
        elim="Would kill shared kernel 4096; requires SI private kernel (24096) provisioning or coordination authorization.",
        evidence=["test_reports/f24gb/channelB/live/chains/shared_surface_plan.json"]),
    "B04-F13": dict(cat="shared_surface_restricted", owner=RT, live=True, static_doable=False, human=True,
        elim="6 scenarios require SI bridge != 8770; manifest emits BLOCKED(si_bridge_not_provisioned) until SI is provisioned.",
        evidence=["test_reports/f24gb/w6_shardlive/manifests/B04-F13.json"]),
    "B04-F15": dict(cat="fixture_path_leaves", owner=GBB, live=True, static_doable=True, human=False,
        elim="Oracle precondition pathLeaves=0; needs a dedicated prompt fixture that forces a clickable leaf, then live.",
        evidence=["ledger/f24_shard_static_brief.md 三"]),
    "B04-F16": dict(cat="decompose_manifest", owner=GBB, live=True, static_doable=False, human=False,
        elim="d4b_live not yet run (delegate path); heavy f13_d4b_regress (14 files/900s) belongs to channel A, not MDLT. Run d4b_live live; regress via channel A.",
        evidence=["test_reports/f24gb/w6_shardlive/manifests/B04-F16.json"]),
    "B05-E03": dict(cat="fixed_session_shared_side_effect", owner=GBB, live=True, static_doable=False, human=False,
        elim="Override v2 fail-closed + explicit --sid gate already built (case61 BLOCKED without sid). Run live with a sandboxed instance session and explicit sid.",
        evidence=["ledger/f24_shard_static_brief.md 三"]),
    "B05-E05": dict(cat="stale_baseline_port_oracle", owner=GBB, live=True, static_doable=False, human=True,
        elim="case64 asserts baseline 5173/9333 (D-T5 stale) + case65-67 long window. Design fork: update oracle + dedicated window (human/spec decision), then live.",
        evidence=["ledger/f24_shard_static_brief.md 一"]),
    "B05-E07": dict(cat="non_mdlt_analysis", owner=GBB, live=True, static_doable=False, human=False,
        elim="Read-only analysis scripts; the long window lives in upstream shared-bridge collection. Needs a dedicated-stack collection run, not a single MDLT case.",
        evidence=["ledger/f24_shard_static_brief.md 一"]),
    "B05-E10": dict(cat="dedicated_stack", owner=GBB, live=True, static_doable=False, human=True,
        elim="Each tag self-starts a dev stack + 40min arm (>5min). Requires a dedicated-stack lane and per-round human authorization for the >5min window.",
        evidence=["ledger/f24_shard_static_brief.md 一"]),
    "B05-E11": dict(cat="shared_surface_restricted", owner=RT, live=True, static_doable=False, human=True,
        elim="SI-only source substitution already built (fail-closed: no SI / SI=8770 -> BLOCKED). Needs SI private bridge provisioning, then live.",
        evidence=["ledger/f24_shard_static_brief.md 三"]),
    "B02-V11": dict(cat="not_executed", owner=GBB, live=True, static_doable=False, human=False,
        elim="Not executed (kernel 4096 + shared bridge + ~270s). Needs offset-wired phase sharding with --approved-overrun (<=300s); no verdict yet.",
        evidence=["ledger/b2_run_20261108_brief.md 7.3"]),
    "B04-F09": dict(cat="not_executed", owner=GBB + " / coordination", live=True, static_doable=False, human=True,
        elim="Probe self-starts a dev instance; dual-instance safety boundary not confirmed. Needs safety-boundary decision/coordination or SI, then live.",
        evidence=["ledger/b2_run_20261108_brief.md 7.3"]),
}

WEAK_PASS = [
    dict(id="B05-E06", why="PASS inherited from W6-G1g repaired oracle; not re-run in W6-G1k. chains/path_status still records TIMEOUT. Accepted because b2_run_20261108 5.1 is the newest authoritative re-derivation; carries env-drift (GB-I5) and oracle-repair (D-T1) caveats."),
    dict(id="B03-D09", why="PASS covers f19_case1 only; case2/3/4 were extra_scripts stubs not executed (live delegation fixture). Path-level PASS is therefore sub-path scoped."),
    dict(id="B05-E14", why="PASS shares the same f19_live asset as B03-D09 (case1 only); same sub-path caveat."),
    dict(id="B03-D08", why="PASS after D-T5 instrument repair (TA_SEL placeholder); oracle semantics unchanged but the repaired instrument is not independently re-validated in G1k."),
    dict(id="B02-V06", why="PASS is under C2'/C3' instrument-modified oracle (D-T1: raw 'exactly 1 row' oracle is always-false); raw oracle still records failure."),
    dict(id="B02-V02", why="chains/path_status shows FAIL (fixture D-T3 / weak oracle D-T1); b2_run 5.1 counts PASS after W6-G1a repair. Classification change, not a product-green proof."),
    dict(id="B02-V03", why="chains/path_status shows FAIL (D-T5 stale SUB_ID); b2_run 5.1 counts PASS after W6-G1a stale-fixture repair. Classification change, not a product-green proof."),
    dict(id="B03-D08-inject", why="b2_run notes B03-D08 PASS is the inject segment; the turn-completion sub-path remains unexecuted."),
]


def worst(vals):
    for v in ("FAIL", "TIMEOUT", "STALL", "UNDECIDABLE", "BLOCKED", "—"):
        if v in vals:
            return v
    return "PASS"


def derive(mapping, points, ticker):
    cov, strict, detail = {}, {}, []
    for p in points:
        ticker("points")
        ids = [x.get("id") if isinstance(x, dict) else x for x in (p.get("path_ids") or [])]
        ids = [x for x in ids if x]
        vals = [mapping.get(i, "—") for i in ids]
        if not vals:
            cv = sv = "—"
            cdrive = sdrive = []
        else:
            cv = "PASS" if ("PASS" in vals and "FAIL" not in vals) else worst(vals)
            sv = worst(vals)
            if cv == "PASS":
                cdrive = [i for i, v in zip(ids, vals) if v == "PASS"]
            else:
                cdrive = [i for i, v in zip(ids, vals) if v == cv]
                # presence-order: if cv is UNDECIDABLE because any UND present, include all non-PASS minimal set
                if cv == "UNDECIDABLE":
                    cdrive = [i for i, v in zip(ids, vals) if v == "UNDECIDABLE"]
            sdrive = [i for i, v in zip(ids, vals) if v == sv]
        cov[cv] = cov.get(cv, 0) + 1
        strict[sv] = strict.get(sv, 0) + 1
        drv = cdrive if cv != "PASS" else []
        cat = None
        if cv != "PASS" and drv:
            cat = CAT.get(drv[0], {}).get("cat")
        detail.append(dict(
            id=p.get("id"), semantic=p.get("semantic"), type=p.get("type"), channel=p.get("channel"),
            f24_status=p.get("f24_status"), f24_audit_state=p.get("f24_audit_state"),
            paths=ids, path_values=dict(zip(ids, vals)),
            coverage_verdict=cv, strict_verdict=sv,
            coverage_driving_paths=cdrive, strict_driving_paths=sdrive,
            coverage_category=cat,
            owner=CAT.get(drv[0], {}).get("owner") if drv else None,
        ))
    return cov, strict, detail


def fill(c):
    for k in ("PASS", "FAIL", "BLOCKED", "UNDECIDABLE", "TIMEOUT", "STALL", "—"):
        c.setdefault(k, 0)
    return dict(c)


def main():
    wall = dict(WALL)
    WALL_OUT.clear()
    WALL_OUT.update(wall)
    rgate = resource_gate()
    wall["resource"] = rgate
    WALL_OUT.update(wall)
    if rgate.get("blocked_reason"):
        wall["status"] = "BLOCKED(resource)"
        raise RuntimeError("resource gate blocked: %s" % rgate["blocked_reason"])

    path_status = jload(os.path.join(CH, "path_status.json"))
    point_chains = jload(os.path.join(CH, "point_chains.json"))
    chains_counts = jload(os.path.join(CH, "counts.json"))
    sl_counts = jload(os.path.join(W6SL, "counts_recompute.json"))
    sl_verdicts = jload(os.path.join(W6SL, "case_verdicts.json"))
    g1k_verdicts = jload(os.path.join(W6K, "case_verdicts.json"))
    d10 = jload(D10RES)
    tick("load")

    baseline = {}
    for x in PASS_B:
        baseline[x] = "PASS"
    for x in UND_B:
        baseline[x] = "UNDECIDABLE"
    for x in BLK_B:
        baseline[x] = "BLOCKED"
    for x in DASH_B:
        baseline[x] = "—"
    after = dict(baseline)
    applied = {}
    for k, v in DELTA.items():
        applied[k] = {"before": baseline.get(k), "after": v}
        after[k] = v

    if set(after) != set(path_status):
        raise RuntimeError("path id set mismatch vs path_status: missing=%r extra=%r" % (
            sorted(set(path_status) - set(after)), sorted(set(after) - set(path_status))))

    tick("derive-start")
    cov_b, strict_b, _ = derive(baseline, point_chains["points"], tick)
    cov_a, strict_a, point_detail = derive(after, point_chains["points"], tick)
    tick("derive")

    counts_after = fill(__import__("collections").Counter(after.values()))
    counts_before = fill(__import__("collections").Counter(baseline.values()))

    # validations
    val = {
        "paths_total_65": len(after) == 65,
        "points_total_136": len(point_chains["points"]) == 136,
        "paths_after_expected": counts_after == {"PASS": 32, "FAIL": 1, "UNDECIDABLE": 16, "BLOCKED": 14, "TIMEOUT": 0, "STALL": 0, "—": 2},
        "cov_baseline_reproduces_b2run": fill(cov_b) == {"PASS": 73, "UNDECIDABLE": 19, "BLOCKED": 44, "FAIL": 0, "TIMEOUT": 0, "STALL": 0, "—": 0},
        "strict_baseline_reproduces_b2run": fill(strict_b) == {"PASS": 53, "UNDECIDABLE": 31, "BLOCKED": 52, "FAIL": 0, "TIMEOUT": 0, "STALL": 0, "—": 0},
        "cov_after_matches_shardlive": fill(cov_a) == {"PASS": 71, "FAIL": 2, "UNDECIDABLE": 28, "BLOCKED": 35, "TIMEOUT": 0, "STALL": 0, "—": 0},
        "strict_after_matches_shardlive": fill(strict_a) == {"PASS": 51, "FAIL": 2, "UNDECIDABLE": 43, "BLOCKED": 40, "TIMEOUT": 0, "STALL": 0, "—": 0},
        "matches_w6_shardlive_counts_recompute": (
            sl_counts.get("paths_after") == counts_after
            and sl_counts.get("points_coverage_after") == fill(cov_a)
            and sl_counts.get("points_strict_after") == fill(strict_a)
            and sl_counts.get("validation", {}).get("derived_matches_expected") is True),
    }

    # stale-chain difference table
    chains_paths = chains_counts.get("paths", {}).get("six_value", {})
    chains_points = chains_counts.get("points", {}).get("six_value", {})
    ps_counts = {}
    for v in path_status.values():
        sv = v.get("six_value")
        ps_counts[sv] = ps_counts.get(sv, 0) + 1
    diffs = []
    for pid in sorted(after):
        old = path_status.get(pid, {}).get("six_value")
        new = after[pid]
        if old != new:
            diffs.append({"id": pid, "chains_path_status": old,
                          "chains_reason_code": path_status.get(pid, {}).get("reason_code"),
                          "adopted": new,
                          "superseded_by": ("F24-SHARDLIVE 2026-11-08 / F24-D10 review" if pid in DELTA else "W6-G1a..G1k live reclassification (b2_run 5.1)")})
    tick("diff")

    # D10 static re-adjudication
    d10_recheck = {
        "authoritative_chain_verdict": {"six_value": "FAIL", "source": "chains + F24-SHARDLIVE + F24-D10 review", "product_red": True},
        "evidence_file": D10RES,
        "evidence_sha256": sha256_file(D10RES),
        "recheck_path_verdict": d10.get("path_verdict"),
        "oracle_verdict": d10.get("oracle_verdict"),
        "t_decide_s": d10.get("t_decide"),
        "t_kernel_s": d10.get("t_kernel"),
        "t_record": d10.get("t_record"),
        "t_ui": d10.get("t_ui"),
        "agent_completed": d10.get("agent_completed"),
        "elapsed_s": d10.get("elapsed_s"),
        "poll_s": d10.get("poll_s"),
        "poll_samples": len(d10.get("polls") or []),
        "reason": d10.get("reason"),
        "main_session_parent_after": (d10.get("main_session_row_after") or {}).get("parent_session_id"),
        "db_children_for_session": d10.get("db_children_for_session"),
        "db_new_governance_after_live": d10.get("db_new_governance_after_live"),
    }
    # independent oracle-block hash recomputation (static; no oracle execution)
    orig = os.path.join(REPO, "test_reports", "f13_t9n_e28_live.py")
    lines = open(orig, "r", encoding="utf-8").read().splitlines()
    start = end = None
    for i, ln in enumerate(lines):
        if ln.strip() == "# ---- 判定 ----":
            start = i
        if start is not None and 'result["verdict"]["GREEN"] =' in ln:
            end = i
            break
    if start is None or end is None:
        raise RuntimeError("oracle block not found")
    block = textwrap.dedent("\n".join(lines[start:end + 1])) + "\n"
    sha16 = hashlib.sha256(block.encode("utf-8")).hexdigest()[:16]
    d10_recheck["oracle_block_sha16_recomputed"] = sha16
    d10_recheck["oracle_block_sha16_recorded"] = d10.get("oracle_block_sha16")
    d10_recheck["oracle_block_hash_match"] = (sha16 == d10.get("oracle_block_sha16"))
    d10_recheck["oracle_block_lines"] = [start + 1, end + 1]
    # red-first evidence
    rf = os.path.join(D10R, "static", "d10_redfirst_f40.json")
    d10_recheck["red_first_present"] = os.path.exists(rf)
    if os.path.exists(rf):
        r = jload(rf)
        d10_recheck["red_first_pair_ok"] = r.get("pair_ok")
        d10_recheck["red_first_sha16"] = r.get("oracle_block_sha16")
    # fix presence (read-only text search; product code NOT executed)
    u0 = os.path.join(REPO, "modules", "模块0_核适配层", "u0_governance_consumer.py")
    ea = os.path.join(REPO, "cherry-studio-v1.9", "src", "main", "services", "agents", "services", "EurekaAgentService.ts")
    u0t = open(u0, "r", encoding="utf-8", errors="replace").read()
    eat = open(ea, "r", encoding="utf-8", errors="replace").read()
    d10_recheck["fix_present"] = {
        "u0_publish_subagent_event_sync": "_publish_subagent_event_sync" in u0t,
        "u0_bus_publish_sync_fn": "bus_publish_sync_fn" in u0t,
        "cherry_reconcileSubagentStart": "reconcileSubagentStart" in eat,
        "f24_d10_fix_evidence_dir": os.path.isdir(D10FIX),
        "f05_d10_brief": os.path.exists(os.path.join(REPO, ".trae", "specs", "f24-golden-baseline", "ledger", "f05_d10_brief.md")),
    }
    d10_recheck["fix_live_effective"] = False
    d10_recheck["fix_live_blockers"] = [
        "R1: production-side sync backfill not live-effective -- shared bridge 8770 was NOT restarted, so the running bridge still loads the old async path.",
        "R2: post-fix settled-drop live PASS not captured -- MDLT v2/v4/v6 all landed on the 'delivered' path; the fix on the settled-drop path is proven only by channel A deterministic red->green.",
    ]
    d10_recheck["adjudication"] = ("Chain verdict remains FAIL (product red, 2/2 reproduction). "
        "A repair leaf (F05-D10) landed statically and passes channel A + delivered-path MDLT, but is not live-effective and "
        "has not re-run the settled-drop path; therefore this static rescan does NOT flip the verdict. "
        "B03-D10 is registered as live-needed / not scheduled this round.")
    d10_recheck["counts_impact"] = {"paths_fail": 1, "points_fail_coverage": 2, "points_fail_strict": 2}

    # non-PASS path records
    path_rows = []
    for pid in sorted(after):
        if after[pid] == "PASS":
            continue
        c = CAT.get(pid, {})
        ps = path_status.get(pid, {})
        row = {
            "id": pid, "six_value": after[pid], "adopted_from": applied.get(pid, {}).get("after", None),
            "category": c.get("cat", "UNCLASSIFIED"),
            "owner": c.get("owner", ps.get("owner")),
            "elimination_path": c.get("elim"),
            "live_needed": c.get("live", True),
            "static_doable": c.get("static_doable", False),
            "needs_human": c.get("human", False),
            "chains_six_value": ps.get("six_value"),
            "chains_reason_code": ps.get("reason_code"),
            "chains_reason": ps.get("reason"),
            "script": ps.get("script"),
            "preflight_evidence": ps.get("preflight_evidence"),
            "evidence": c.get("evidence", []),
        }
        path_rows.append(row)
        tick("path-rows")

    cat_counts = {}
    for r in path_rows:
        cat_counts[r["category"]] = cat_counts.get(r["category"], 0) + 1
    verdict_counts = {}
    for r in path_rows:
        verdict_counts[r["six_value"]] = verdict_counts.get(r["six_value"], 0) + 1

    # lists
    live_needed = [r["id"] for r in path_rows if r["live_needed"]]
    static_doable = [r["id"] for r in path_rows if r["static_doable"]]
    needs_human = [r["id"] for r in path_rows if r["needs_human"]]
    points_nonpass_cov = [p["id"] for p in point_detail if p["coverage_verdict"] != "PASS"]
    points_nonpass_strict = [p["id"] for p in point_detail if p["strict_verdict"] != "PASS"]
    point_cat_counts = {}
    for p in point_detail:
        if p["coverage_verdict"] != "PASS":
            k = p["coverage_category"] or "PASS_orphan"
            point_cat_counts[k] = point_cat_counts.get(k, 0) + 1

    # previous round / brief reconciliation
    encoded = {
        "b2_run_20261108_brief_5_1": {"PASS": 32, "FAIL": 0, "UNDECIDABLE": 7, "BLOCKED": 24, "TIMEOUT": 0, "—": 2},
        "f24_shardlive_brief": {"PASS": 32, "FAIL": 1, "UNDECIDABLE": 16, "BLOCKED": 14, "TIMEOUT": 0, "—": 2},
        "f24_d10_review_brief": {"PASS": 32, "FAIL": 1, "UNDECIDABLE": 16, "BLOCKED": 14, "TIMEOUT": 0, "—": 2},
        "chains_counts_json": chains_paths,
        "path_status_six_value": ps_counts,
        "this_rescan": counts_after,
    }
    points_encoded = {
        "b2_run_20261108_brief_5_2_coverage": {"PASS": 73, "FAIL": 0, "UNDECIDABLE": 19, "BLOCKED": 44},
        "f24_shardlive_brief_coverage": {"PASS": 71, "FAIL": 2, "UNDECIDABLE": 28, "BLOCKED": 35},
        "f24_shardlive_brief_strict": {"PASS": 51, "FAIL": 2, "UNDECIDABLE": 43, "BLOCKED": 40},
        "this_rescan_coverage": fill(cov_a),
        "this_rescan_strict": fill(strict_a),
        "chains_counts_json_points": chains_points,
    }

    RES["counts"] = {
        "paths_total": 65, "points_total": 136,
        "paths_before": counts_before, "paths_after": counts_after,
        "path_deltas": applied,
        "points_coverage_before": fill(cov_b), "points_coverage_after": fill(cov_a),
        "points_strict_before": fill(strict_b), "points_strict_after": fill(strict_a),
        "points_coverage_nonpass_count": len(points_nonpass_cov),
        "points_strict_nonpass_count": len(points_nonpass_strict),
        "validations": val,
        "reconciliation": {"paths": encoded, "points": points_encoded},
    }
    RES["path_nonpass"] = path_rows
    RES["path_category_counts"] = cat_counts
    RES["path_verdict_counts"] = verdict_counts
    RES["point_category_counts_coverage"] = point_cat_counts
    RES["point_nonpass_coverage_ids"] = points_nonpass_cov
    RES["point_nonpass_strict_ids"] = points_nonpass_strict
    RES["d10_static_recheck"] = d10_recheck
    RES["weak_pass_caveats"] = WEAK_PASS
    RES["lists"] = {
        "live_needed": live_needed,
        "static_doable": static_doable,
        "needs_human": needs_human,
    }
    RES["live_window_groups"] = {
        "standard_offset_window": {
            "requirement": "own offset dev (per OFFSET_REGISTRY), shared kernel 4096 / bridge 8770 read-only, preflight 14/14, avail>=6144MB, RSS<1024MB, case<=120s, whole<=300s, exact PID cleanup",
            "ids": ["B01-G07", "B02-V04", "B02-V08", "B03-D02", "B03-D03", "B03-D06", "B03-D07",
                    "B04-F01", "B04-F02", "B04-F03", "B04-F04", "B04-F05", "B04-F06", "B04-F07",
                    "B04-F15", "B04-F16", "B05-E03", "B05-E12", "B05-E13"],
        },
        "standard_plus_overrun": {
            "requirement": "same as standard + adapter --approved-overrun --approval-ref (single case >120s but <300s)",
            "ids": ["B02-V11"],
        },
        "resource_heavy": {
            "requirement": "same as standard but avail>=7000MB before spawn (heavy shard)",
            "ids": ["B02-V01"],
        },
        "si_private_surface": {
            "requirement": "SI private bridge 28770 / kernel 24096 provisioning or cross-branch authorization; NEVER touch shared 8770/4096; evidence must state 'substitute coverage, not shared-surface execution'",
            "ids": ["B04-F08", "B04-F10", "B04-F11", "B04-F13", "B05-E11"],
        },
        "dedicated_stack_or_long_window": {
            "requirement": "dedicated stack/window lane (not a single MDLT case); >5min arms need per-round human authorization; B05-E05 also needs the stale baseline-port oracle design fork resolved first",
            "ids": ["B05-E05", "B05-E07", "B05-E10"],
        },
        "shared_bridge_restart_coordination": {
            "requirement": "coordinated controlled restart of shared bridge 8770 so the F05-D10 sync publisher is live; then rerun the settled-drop path (case<=120s) and capture post-fix DROPPED(settled)=0",
            "ids": ["B03-D10"],
        },
        "aggregate_multi_round": {
            "requirement": ">=3 rounds with an aggregate oracle (design fork / spec decision) + 135-150s per-round watchdog; single-case six-value cannot express it today",
            "ids": ["B03-D11"],
        },
        "dual_instance_safety": {
            "requirement": "explicit dual-instance safety-boundary decision/coordination (probe self-starts a dev stack) or SI private surface",
            "ids": ["B04-F09"],
        },
        "no_live_possible": {
            "requirement": "no live can change the verdict; requires per-item V-GB-2 human acceptance as permanent UNDECIDABLE",
            "ids": ["B05-E15"],
        },
    }
    grouped = [x for k, g in RES["live_window_groups"].items() if k != "no_live_possible" for x in g["ids"]]
    RES["live_window_groups_validation"] = {
        "live_needed_all_grouped": sorted(grouped) == sorted(live_needed),
        "no_duplicate_grouping": len(grouped) == len(set(grouped)),
        "grouped_count": len(grouped),
        "live_needed_count": len(live_needed),
    }
    RES["stale_chains_differences"] = diffs
    RES["notes"] = {
        "chains_untouched": True,
        "derived_view_only": True,
        "timeout_stall_latest": "0 / 0; historical chains TIMEOUT 4 (B03-D02, B03-D10, B05-E04, B05-E06) all superseded by later rounds (-> UND / FAIL / PASS / PASS).",
        "mapping_verified": False,
        "b2_gb1_136_closed": False,
    }

    # point appendix
    lines_out = ["# APPENDIX · per-point rescan (136 points, derived view)", "",
                 "> Generated by `static_rescan.py` (static only). Coverage = any mapped path PASS and no FAIL; strict = worst mapped path.",
                 "> For PASS rows the two path columns list the supporting PASS paths; for non-PASS rows they list the driving worst paths.",
                 "> `—` never appears at point level (all '—' paths are isolated paths with no point mapping).", "",
                 "| # | point | type | coverage | strict | coverage driving paths | strict driving paths | category | owner |",
                 "|---|---|---|---|---|---|---|---|---|"]
    for i, p in enumerate(point_detail, 1):
        tick("appendix")
        lines_out.append("| %d | `%s` | %s | %s | %s | %s | %s | %s | %s |" % (
            i, p["id"], p.get("type") or "",
            p["coverage_verdict"], p["strict_verdict"],
            ", ".join("`%s`" % x for x in p["coverage_driving_paths"]) or "—",
            ", ".join("`%s`" % x for x in p["strict_driving_paths"]) or "—",
            p["coverage_category"] or "—", p["owner"] or "—"))

    os.makedirs(OUTDIR, exist_ok=True)
    with open(os.path.join(OUTDIR, "rescan.json"), "w", encoding="utf-8") as fh:
        json.dump(RES, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(OUTDIR, "counts_recompute.json"), "w", encoding="utf-8") as fh:
        json.dump({"schema": "f24gb.static_rescan.counts.v1", "generated_at": RES["generated_at"],
                   "authoritative_basis": "b2_run_20261108_brief 5.1 + F24-SHARDLIVE deltas (documented, re-validated)",
                   "paths_before": counts_before, "paths_after": counts_after,
                   "points_coverage_before": fill(cov_b), "points_coverage_after": fill(cov_a),
                   "points_strict_before": fill(strict_b), "points_strict_after": fill(strict_a),
                   "validations": val,
                   "reconciliation": {"paths": encoded, "points": points_encoded},
                   "path_deltas": applied,
                   "nonpass_paths": [r["id"] for r in path_rows],
                   "notes": RES["notes"]}, fh, ensure_ascii=False, indent=1)
    with open(os.path.join(OUTDIR, "APPENDIX_POINTS.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines_out) + "\n")

    # path appendix (full per-item detail)
    lp = ["# APPENDIX · per-path rescan (65 paths; all 32 non-PASS + 1 FAIL + 2 not-executed)",
          "",
          "> Verdict basis = b2_run_20261108_brief 5.1 + F24-SHARDLIVE deltas (re-validated). `chains_six_value` is the stale ctx value.",
          "",
          "| id | six_value | category | owner | live | static | human | elimination path | chains six_value | chains reason_code | evidence |",
          "|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in path_rows:
        lp.append("| `%s` | **%s** | %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            r["id"], r["six_value"], r["category"], r["owner"] or "—",
            "yes" if r["live_needed"] else "no",
            "yes" if r["static_doable"] else "no",
            "yes" if r["needs_human"] else "no",
            (r["elimination_path"] or "—").replace("|", "/"),
            r["chains_six_value"] or "—", r["chains_reason_code"] or "—",
            ", ".join(r["evidence"]) or "—"))
    with open(os.path.join(OUTDIR, "APPENDIX_PATHS.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lp) + "\n")

    # compact summary for console
    summary = {
        "paths_after": counts_after,
        "points_coverage_after": fill(cov_a),
        "points_strict_after": fill(strict_a),
        "validations": val,
        "nonpass_paths": len(path_rows),
        "point_nonpass_coverage": len(points_nonpass_cov),
        "point_nonpass_strict": len(points_nonpass_strict),
        "d10": {"verdict": d10.get("path_verdict"), "oracle": d10.get("oracle_verdict"),
                "sha16_match": d10_recheck["oracle_block_hash_match"],
                "red_first_pair_ok": d10_recheck.get("red_first_pair_ok"),
                "fix_present": d10_recheck["fix_present"]},
    }
    wall["status"] = "PASS"
    wall["summary"] = summary
    WALL_OUT.update(wall)
    return summary


if __name__ == "__main__":
    rc = 0
    try:
        summary = main()
        print(json.dumps(summary, ensure_ascii=False, indent=1))
    except Exception as exc:
        rc = 1
        wall = dict(WALL)
        wall["status"] = "FAIL" if not isinstance(exc, TimeoutError) else "TIMEOUT"
        wall["error"] = "%s: %s" % (type(exc).__name__, exc)
        wall["traceback"] = traceback.format_exc()
        print(wall["error"], file=sys.stderr)
    finally:
        wall = dict(WALL_OUT) if WALL_OUT else dict(WALL)
        wall["finished_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
        wall["wall_actual_s"] = round(time.monotonic() - START, 3)
        wall["wall_limit_s"] = DEADLINE_S
        wall["wall_violation"] = wall["wall_actual_s"] > DEADLINE_S
        wall["wall_trigger"] = "whole" if wall["wall_violation"] else None
        wall["cleanup"] = "no child processes spawned; no dev/CDP/shared surface touched; handles closed by context manager"
        try:
            with open(os.path.join(OUTDIR, "static_wall.json"), "w", encoding="utf-8") as fh:
                json.dump(wall, fh, ensure_ascii=False, indent=1)
        except Exception:
            pass
    sys.exit(rc)

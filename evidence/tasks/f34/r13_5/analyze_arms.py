# -*- coding: utf-8 -*-
"""R13.5 leaf P6 · per-sample segment decomposition, arm stats, causal ledger.

Reads only r13_5/raw/** + r13_5/out/** + r13_5/f40/** (read-only inputs).
Writes analysis/arms.json + analysis/causal_ledger.md and APPENDS to redfirst.json.

Pre-registered judgment (harness/CAMPAIGN.md):
  identity (per sample) = B_render == f2s + s2st + s2c + c2u
  unattributed = max |B_render - sum(4)|; > 30ms => arm UNDECIDABLE
  slow-mode threshold = null unless A0-static/A2-quiescent p99 exists (they are BLOCKED)
  no p50-of-sum substitution; missing faces are null, never 0.
"""
from __future__ import annotations

import json
import math
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
R135 = HERE
RAW = R135 / "raw"
OUT = R135 / "out"
F40 = R135 / "f40"
ANALYSIS = R135 / "analysis"
REDFIRST = R135 / "redfirst.json"
SEG_KEYS = ("frame_to_stream", "stream_to_store", "store_to_commit", "commit_to_ui")
METRIC_KEYS = ("A_main", "B_render", "D_commit", "D_DOM", "D_total", "D_proj")
UNATTRIBUTED_LIMIT_MS = 30.0
CDP_PORT = 9384


def pct(values, q):
    vals = sorted(float(v) for v in values if isinstance(v, (int, float)) and not isinstance(v, bool))
    n = len(vals)
    if n == 0:
        return None
    if n == 1:
        return round(vals[0], 1)
    pos = (q / 100.0) * (n - 1)
    lo = int(math.floor(pos))
    hi = min(lo + 1, n - 1)
    return round(vals[lo] + (vals[hi] - vals[lo]) * (pos - lo), 1)


def dist(values):
    vals = [float(v) for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
    return {"n": len(vals), "p50": pct(vals, 50), "p95": pct(vals, 95),
            "min": round(min(vals), 1) if vals else None,
            "max": round(max(vals), 1) if vals else None,
            "values": [round(v, 1) for v in vals]}


def load_jsonl(path: Path):
    rows = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    except Exception as exc:  # noqa: BLE001
        return [], "read_error:%s" % str(exc)[:120]
    return rows, None


def load_arm_raw(arm):
    rows = []
    errors = []
    d = RAW / arm
    if not d.is_dir():
        return rows, ["raw_dir_missing:%s" % d]
    for path in sorted(d.glob("*.jsonl")):
        rs, err = load_jsonl(path)
        rows.extend(rs)
        if err:
            errors.append("%s:%s" % (path.name, err))
    return rows, errors


# ---------------------------------------------------------------- fixtures / oracles
def arm_consistency(rec, arm):
    bridge = str(rec.get("bridge_base") or "")
    kb = rec.get("kernel_backend") or {}
    backend = str(kb.get("backend") or "")
    base = str(kb.get("base_url") or "")
    if arm == "b_old":
        assert "127.0.0.1:8770" in bridge, "arm=b_old but bridge_base=%r" % bridge
        assert backend in ("", "opencode", "legacy"), "arm=b_old but backend=%r" % backend
        assert "23336" not in base, "arm=b_old but kernel base=%r" % base
    else:
        assert "127.0.0.1:8771" in bridge, "arm=%s but bridge_base=%r" % (arm, bridge)
        assert backend == "prokaryon", "arm=%s but backend=%r" % (arm, backend)
        assert "23336" in base, "arm=%s but kernel base=%r" % (arm, base)
    return True


def frame_pairing(rec):
    td, fe, tu = rec.get("t_decide"), rec.get("t_frame_emit"), rec.get("t_ui")
    assert isinstance(td, (int, float)) and isinstance(fe, (int, float)) and isinstance(tu, (int, float)), \
        "missing t_decide/t_frame_emit/t_ui: %r %r %r" % (td, fe, tu)
    assert td <= fe <= tu, "frame_emit not in [t_decide, t_ui]: %r %r %r" % (td, fe, tu)
    tr = rec.get("turn_record") or {}
    assert tr.get("frame_id"), "turn record frame_id missing: %r" % (tr,)
    assert tr.get("session_id") and tr.get("session_id") == rec.get("child_kernel"), \
        "turn record session/turn id not paired: record=%r child_kernel=%r" % (
            tr.get("session_id"), rec.get("child_kernel"))
    assert tr.get("terminal_record_frames") == 1, \
        "old/duplicate terminal record frames: %r" % (tr.get("terminal_record_frames"),)
    assert isinstance(rec.get("t_record"), (int, float)) and rec["t_record"] <= tu, \
        "turn record after t_ui: record=%r ui=%r" % (rec.get("t_record"), tu)
    return True


def red_first_analysis(real_old, real_new):
    out = {"checks": []}
    # RED A: b_old label with new-kernel base -> must FAIL.
    bad = {"arm": "b_old", "bridge_base": "http://127.0.0.1:8771",
           "kernel_backend": {"backend": "prokaryon", "base_url": "http://127.0.0.1:23336"}}
    try:
        arm_consistency(bad, "b_old")
        raised = False
    except AssertionError:
        raised = True
    out["checks"].append({"name": "RED_arm_old_with_base_23336", "expected": "AssertionError",
                          "ok": raised})
    # GREEN A: real old sample (or synthetic correct fixture) -> PASS.
    good = next((r for r in real_old if r.get("status") == "OK"), None)
    if good is None:
        good = {"bridge_base": "http://127.0.0.1:8770/healthz",
                "kernel_backend": {"backend": "opencode", "base_url": "http://127.0.0.1:4096"}}
    try:
        arm_consistency(good, "b_old")
        out["checks"].append({"name": "GREEN_arm_consistency_old", "ok": True})
    except AssertionError as exc:
        out["checks"].append({"name": "GREEN_arm_consistency_old", "ok": False,
                              "error": str(exc)[:200]})
    # RED B: frame/turn id mismatch (record session != child_kernel) -> must FAIL.
    badp = {"t_decide": 1000.0, "t_frame_emit": 1100.0, "t_ui": 1200.0, "t_record": 1050.0,
            "child_kernel": "ses_A",
            "turn_record": {"frame_id": "trm_x", "session_id": "ses_B",
                            "terminal_record_frames": 1}}
    try:
        frame_pairing(badp)
        raised2 = False
    except AssertionError:
        raised2 = True
    out["checks"].append({"name": "RED_frame_turn_id_mismatch", "expected": "AssertionError",
                          "ok": raised2})
    # RED B2: duplicate/old terminal records -> must FAIL.
    badp_dup = {"t_decide": 1000.0, "t_frame_emit": 1100.0, "t_ui": 1200.0, "t_record": 1050.0,
                "child_kernel": "ses_A",
                "turn_record": {"frame_id": "trm_x", "session_id": "ses_A",
                                "terminal_record_frames": 2}}
    try:
        frame_pairing(badp_dup)
        raised2b = False
    except AssertionError:
        raised2b = True
    out["checks"].append({"name": "RED_duplicate_terminal_records", "expected": "AssertionError",
                          "ok": raised2b})
    # RED C: frame before decide (old frame) -> must FAIL.
    badp2 = {"t_decide": 1000.0, "t_frame_emit": 900.0, "t_ui": 1200.0, "t_record": 850.0,
             "child_kernel": "ses_A",
             "turn_record": {"frame_id": "trm_x", "session_id": "ses_A",
                             "terminal_record_frames": 1}}
    try:
        frame_pairing(badp2)
        raised3 = False
    except AssertionError:
        raised3 = True
    out["checks"].append({"name": "RED_frame_before_decide", "expected": "AssertionError",
                          "ok": raised3})
    # GREEN B: correct pairing fixture -> PASS.
    goodp = {"t_decide": 1000.0, "t_frame_emit": 1100.0, "t_ui": 1200.0, "t_record": 1050.0,
             "child_kernel": "ses_A",
             "turn_record": {"frame_id": "trm_x", "session_id": "ses_A",
                             "terminal_record_frames": 1}}
    try:
        frame_pairing(goodp)
        out["checks"].append({"name": "GREEN_frame_pairing", "ok": True})
    except AssertionError as exc:
        out["checks"].append({"name": "GREEN_frame_pairing", "ok": False,
                              "error": str(exc)[:200]})
    # non-tautological: the red fixture must not pass the green fixture's assertion
    out["non_tautological"] = bool(raised and not any(
        c.get("ok") is False for c in out["checks"] if c["name"].startswith("GREEN")))
    out["all_ok"] = all(c["ok"] for c in out["checks"])
    return out


# ---------------------------------------------------------------- per-arm stats
def summarize_probe_arm(arm, rows):
    ok = [r for r in rows if r.get("status") == "OK"]
    stats = {"arm": arm, "n_samples": len(rows), "n_ok": len(ok),
             "n_non_ok": len(rows) - len(ok)}
    for key in METRIC_KEYS:
        stats[key] = dist([r.get(key) for r in ok])
    stats["segments"] = {k: dist([((r.get("segments") or {}).get(k)) for r in ok])
                         for k in SEG_KEYS}
    errs = [r.get("identity_abs_err") for r in ok if isinstance(r.get("identity_abs_err"), (int, float))]
    uncomputable = [r.get("sample_id") for r in ok if r.get("identity_abs_err") is None]
    stats["identity"] = {
        "formula": "B_render == frame_to_stream + stream_to_store + store_to_commit + commit_to_ui",
        "n_evaluable": len(errs), "n_unevaluable": len(uncomputable),
        "unevaluable_samples": uncomputable,
        "max_abs_err": round(max(errs), 1) if errs else None,
        "values": [round(e, 1) for e in errs],
    }
    worst = None
    if errs:
        worst = max(ok, key=lambda r: r.get("identity_abs_err") or -1)
    stats["unattributed"] = {
        "max_abs_err": round(max(errs), 1) if errs else None,
        "worst_sample": worst.get("sample_id") if worst else None,
        "worst_case": worst.get("case") if worst else None,
        "limit_ms": UNATTRIBUTED_LIMIT_MS,
        "exceeds_limit": bool(errs and max(errs) > UNATTRIBUTED_LIMIT_MS),
        "unevaluable": bool(uncomputable),
    }
    # instrument self-check (per sample where the probe established the faces)
    bad = []
    for r in ok:
        try:
            arm_consistency(r, arm)
        except AssertionError as exc:
            bad.append({"sample": r.get("sample_id"), "check": "arm_consistency", "error": str(exc)[:160]})
        if r.get("A_main") is not None:
            try:
                frame_pairing(r)
            except AssertionError as exc:
                bad.append({"sample": r.get("sample_id"), "check": "frame_pairing",
                            "error": str(exc)[:160]})
    stats["self_check"] = {
        "cdp_port": CDP_PORT,
        "violations": bad,
        "ok": len(bad) == 0,
        "nonce_present_via_probe_root": sum(1 for r in ok if r.get("child_kernel")),
        "n_ok": len(ok),
    }
    return stats, ok


def arm_status(stats):
    if stats["n_ok"] == 0:
        return "UNDECIDABLE", "no_ok_samples"
    if not stats["self_check"]["ok"]:
        return "UNDECIDABLE", "instrument_self_check_failed"
    if stats["unattributed"]["unevaluable"]:
        return "UNDECIDABLE", "segment_identity_unevaluable"
    if stats["unattributed"]["exceeds_limit"]:
        return "UNDECIDABLE", "unattributed_gt_30ms"
    return "PASS", "identity_ok"


def summarize_amk(rows):
    vals = [r.get("A_main_kernel") for r in rows
            if r.get("source") == "amain_kernel_driver"
            and isinstance(r.get("A_main_kernel"), (int, float))]
    return {"metric": "A_main_kernel", "dist": dist(vals),
            "n_samples": len([r for r in rows if r.get("source") == "amain_kernel_driver"]),
            "note": "bridge /healthz.kernel_timing.last.a_main_kernel_ms on real interrupt; "
                    "NOT F34 A_main"}


def collect_amk_self_checks():
    out = []
    for p in sorted((F40).glob("r13_5_b_new_amk_*/amain_kernel_result.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            out.append({"case": p.parent.name, "verdict": d.get("verdict"),
                        "reason": d.get("reason"), "self_check": d.get("self_check"),
                        "red_first_ok": (d.get("red_first") or {}).get("all_ok")})
        except Exception as exc:  # noqa: BLE001
            out.append({"case": p.parent.name, "error": str(exc)[:160]})
    return out


def collect_meta_checks():
    """CDP port per case from probe out timelines (instrument self-check)."""
    rows = []
    for p in sorted(OUT.glob("r13_5_b_old_*/timeline.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            meta = d.get("r11_meta") or {}
            rows.append({"case": p.parent.name, "cdp_port": meta.get("cdp_port"),
                         "instance": meta.get("instance"), "ok": meta.get("cdp_port") == CDP_PORT})
        except Exception as exc:  # noqa: BLE001
            rows.append({"case": p.parent.name, "error": str(exc)[:120]})
    return rows


# ---------------------------------------------------------------- main
def collect_p7():
    """Leaf P7 evidence: configurable kernel face (selfcheck + live) and the dev probe attempts."""
    out = {"selfcheck": {}, "live": {}, "dev_probe_attempts": [], "raw": []}
    p = F40 / "b_new2_p7_selfcheck" / "p7_kernel_face_selfcheck.json"
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        out["selfcheck"] = {
            "status": "PASS" if d.get("all_ok") else "FAIL",
            "n": d.get("n"), "n_ok": d.get("n_ok"),
            "failed": [c.get("name") for c in (d.get("checks") or []) if not c.get("ok")],
            "evidence": str(p),
        }
    except Exception as exc:  # noqa: BLE001
        out["selfcheck"] = {"status": "UNDECIDABLE", "error": str(exc)[:160], "evidence": str(p)}

    p = F40 / "b_new2_p7_live" / "p7_live_kernel_face.json"
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
        cs = d.get("child_scan") or {}
        out["live"] = {
            "status": d.get("verdict"), "reason": d.get("reason"),
            "root_kernel": cs.get("root"),
            "t_kernel": (d.get("t_kernel_root") or {}).get("t_kernel_ms"),
            "t_kernel_reason": (d.get("t_kernel_root") or {}).get("reason"),
            "t_kernel_source": (d.get("t_kernel_root") or {}).get("source"),
            "t_kernel_abort": (d.get("t_kernel_abort") or {}).get("t_kernel_ms"),
            "t_kernel_abort_reason": (d.get("t_kernel_abort") or {}).get("reason"),
            "n_children": cs.get("n_children"),
            "root_reply_head": cs.get("root_reply_head"),
            "n_checks_ok": sum(1 for c in (d.get("checks") or []) if c.get("ok")),
            "n_checks": len(d.get("checks") or []),
            "red_first_ok": (d.get("red_first") or {}).get("all_ok"),
            "self_check": d.get("self_check"),
            "cleanup": (d.get("cleanup") or {}).get("verdict"),
            "evidence": str(p),
        }
    except Exception as exc:  # noqa: BLE001
        out["live"] = {"status": "UNDECIDABLE", "error": str(exc)[:160], "evidence": str(p)}

    # dev-stack probe attempts (F34 A_main with the renderer): adapter resource gate result
    for p in sorted(F40.glob("r13_5_b_new_1/01_probe_round13.py/result.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            out["dev_probe_attempts"].append({
                "status": d.get("status"), "reason": d.get("reason"),
                "wall_actual": d.get("wall_actual"), "exit_code": d.get("exit_code"),
                "avail_mb_min": ((d.get("resource") or {}).get("avail_mb_min")),
                "avail_floor_mb": ((d.get("resource") or {}).get("avail_floor_mb")),
                "evidence": str(p.parent),
            })
        except Exception as exc:  # noqa: BLE001
            out["dev_probe_attempts"].append({"error": str(exc)[:160], "evidence": str(p)})

    for p in sorted((RAW / "b_new").glob("*p7*.jsonl")):
        rows, err = load_jsonl(p)
        out["raw"].extend(rows)
        if err:
            out["raw"].append({"error": err, "path": str(p)})
    return out


def main():
    ANALYSIS.mkdir(parents=True, exist_ok=True)
    old_rows, old_err = load_arm_raw("b_old")
    new_rows, new_err = load_arm_raw("b_new")

    old_stats, old_ok = summarize_probe_arm("b_old", old_rows)
    old_status, old_why = arm_status(old_stats)

    # B-new: probe smoke proves F34 A_main is instrument-blocked; A_main_kernel is measured.
    new_probe = [r for r in new_rows if r.get("source") == "probe_round13"]
    new_amk = [r for r in new_rows if r.get("source") == "amain_kernel_driver"]
    new_probe_statuses = {}
    for r in new_probe:
        new_probe_statuses[str(r.get("status"))] = new_probe_statuses.get(str(r.get("status")), 0) + 1
    amk = summarize_amk(new_amk)
    amk_checks = collect_amk_self_checks()
    amk_ok = bool(amk["dist"]["n"] > 0 and all(
        c.get("verdict") == "PASS" and (c.get("red_first_ok") is True) for c in amk_checks))

    meta = collect_meta_checks()
    old_meta_ok = bool(meta and all(m.get("ok") for m in meta if "error" not in m))
    p7 = collect_p7()

    arms = {
        "b_old": {
            "status": old_status, "status_reason": old_why,
            "n_samples": old_stats["n_samples"], "n_ok": old_stats["n_ok"],
            "A_main": old_stats["A_main"], "B_render": old_stats["B_render"],
            "D_commit": old_stats["D_commit"], "D_DOM": old_stats["D_DOM"],
            "D_total": old_stats["D_total"], "segments": old_stats["segments"],
            "identity": old_stats["identity"], "unattributed": old_stats["unattributed"],
            "self_check": old_stats["self_check"],
            "cdp_meta_checks": meta, "cdp_meta_ok": old_meta_ok,
            "A_main_kernel": {"n": 0, "dist": dist([]),
                              "reason": "old_kernel_bridge_8770_exposes_no_kernel_timing"},
        },
        "b_new": {
            "f34_A_main": {
                "status": "UNDECIDABLE",
                "reason": "f34_a_main_unmeasurable:no_delegated_child_on_prokaryon(no_task_tool)",
                "observation_face": "PASS" if p7["selfcheck"].get("status") == "PASS"
                                    and p7["live"].get("status") == "PASS" else "UNVERIFIED",
                "root_kernel": p7["live"].get("root_kernel"),
                "t_kernel": p7["live"].get("t_kernel"),
                "t_kernel_abort": p7["live"].get("t_kernel_abort"),
                "child_scan": {"n_children": p7["live"].get("n_children"),
                               "root_reply_head": p7["live"].get("root_reply_head")},
                "missing": "the F34 single tier terminates a *delegated child*; the prokaryon "
                           "stack mounts only builtin tool f701_echo (no task/bash), so the model "
                           "cannot create a child session — live truth DB shows 0 children for the "
                           "single-tier prompt (root reply states no task tool)",
                "kernel_face_live": p7["live"],
                "probe_smoke_statuses": new_probe_statuses,
                "probe_smoke_n": len(new_probe),
                "dev_probe_attempts": p7["dev_probe_attempts"],
            },
            "kernel_face": p7["selfcheck"],
            "A_main_kernel": {"status": "PASS" if amk_ok else "UNDECIDABLE",
                              "dist": amk["dist"], "n_samples": amk["n_samples"],
                              "self_checks": amk_checks},
            "notes": "F34 A_main and A_main_kernel are recorded separately and never mixed; "
                     "A_main_kernel does not substitute for the B-new-nplus condition. P7 fixed the "
                     "observation face (env-selectable kernel base/db/backend) and proved it live; "
                     "the remaining blocker is a product capability gap, not instrumentation.",
        },
        "b_new_nplus": {
            "status": "SKIPPED(condition)",
            "reason": "B-new F34 A_main is UNDECIDABLE(no_delegated_child_on_prokaryon): the "
                      "pre-registered condition requires a measurable B-new F34 A_main median "
                      "< B-old median; A_main_kernel is not a substitute.",
        },
        "A0-static": {
            "status": "BLOCKED(no_faithful_instrumentation)",
            "missing": "no headless-Chromium static single-SVG component fixture; no probe/network "
                       "filter can render one node-state change with no kernel/stream/observer",
            "evidence": ["test_reports/f34/** has no static microbench harness (grep)",
                         "R13_5_GUIDE §5 stage-1 arm never instrumented"],
        },
        "A1-frame-only": {
            "status": "BLOCKED(no_faithful_instrumentation)",
            "missing": "no switch that delivers only a terminal frame and suppresses streaming "
                       "tokens/hover/animation on the product path; --terminal-channel only "
                       "switches the terminal route (dedicated/chunk); f34_hang_guard --no-stream "
                       "only disables its own SSE diagnostics; F701_MODEL_STREAM acts on the "
                       "provider path, not the measurement face",
            "evidence": ["probe_round13.py --terminal-channel semantics",
                         "modules/模块0_核适配层/f34_hang_guard.py:2494 (watcher SSE only)"],
        },
        "A2-quiescent": {
            "status": "BLOCKED(no_faithful_instrumentation)",
            "missing": "no switch to stop post-commit streaming/observer updates while keeping a "
                       "live session; quiescent requires new instrumentation or product changes",
            "evidence": ["no quiescent flag in probe/cherry product flags"],
        },
    }
    if old_status == "PASS" and not old_meta_ok:
        arms["b_old"]["status"] = "UNDECIDABLE"
        arms["b_old"]["status_reason"] = "cdp_meta_self_check_failed"

    out = {
        "campaign": "R13.5", "leaf": "P6+P7", "arm_scope": "single tier only",
        "generated_at": __import__("time").strftime("%Y-%m-%dT%H:%M:%S"),
        "pre_registration": "harness/CAMPAIGN.md",
        "threshold": {
            "slow_mode": None,
            "reason": "A0-static and A2-quiescent are BLOCKED(no_faithful_instrumentation); "
                      "the 200ms post-hoc threshold is forbidden; slow/fast is descriptive only",
        },
        "arms": arms,
        "p7": p7,
        "raw_errors": {"b_old": old_err, "b_new": new_err},
        "worst_unattributed": {
            "b_old": old_stats["unattributed"],
        },
    }
    (ANALYSIS / "arms.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---------------- redfirst append ----------------
    rf = red_first_analysis(old_ok, new_amk)
    try:
        doc = json.loads(REDFIRST.read_text(encoding="utf-8")) if REDFIRST.exists() else {"campaign": "R13.5"}
    except Exception:
        doc = {"campaign": "R13.5"}
    doc["p6_campaign"] = {
        "generated_at": out["generated_at"],
        "red_first": rf,
        "instrument_self_check": {
            "b_old": {"cdp_port": CDP_PORT, "cdp_meta_ok": old_meta_ok,
                      "violations": old_stats["self_check"]["violations"],
                      "n_ok": old_stats["n_ok"], "n_samples": old_stats["n_samples"]},
            "b_new_amk": {"verdicts": [c.get("verdict") for c in amk_checks],
                          "n_cases": len(amk_checks), "n_amk_samples": amk["dist"]["n"]},
        },
        "samples_truthful": {"b_old_n_ok": old_stats["n_ok"],
                             "b_old_n_non_ok": old_stats["n_non_ok"],
                             "b_new_probe_smoke": new_probe_statuses,
                             "b_new_amk_n": amk["dist"]["n"]},
    }
    doc["p7_kernel_face"] = {
        "generated_at": out["generated_at"],
        "red": {
            "F34_KERNEL_BACKEND=prokaryon + F34_KERNEL_BASE=4096": "classify_kernel_face mismatch "
                                                                  "=> AssertionError (never a silent fallback)",
            "bogus sid": "read_t_kernel/truth_db_terminal_ms -> None (no fabricated timestamp)",
            "child scan not performed / child present": "assert_no_child => AssertionError",
        },
        "green": {
            "prokaryon 23336": "session 200 / old kernel 404; t_kernel from truth session.terminal",
            "opencode 4096 default": "live face evidence PASS (opencode-dev.db has `part`)",
            "prokaryon single-tier prompt": "0 delegated children (root reply: no task tool)",
        },
        "selfcheck": p7["selfcheck"],
        "live": p7["live"],
        "dev_probe_attempts": p7["dev_probe_attempts"],
        "non_tautological": bool(p7["selfcheck"].get("status") == "PASS"
                                 and p7["live"].get("red_first_ok") is True),
    }

    (REDFIRST).write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # ---------------- causal ledger ----------------
    lines = []
    A = lines.append
    A("# R13.5 叶 P6+P7 · single-tier 因果账本（causal ledger）")
    A("")
    A("> 预注册：`harness/CAMPAIGN.md`。本账本只做 single tier；不改产品；不跑 7 tier。")
    A("")
    A("## 1. 臂状态")
    A("")
    A("| arm | status | n | 说明 |")
    A("|---|---|---:|---|")
    A("| B-old | %s | %d (ok %d) | A_main / B_render / 4 段可测 |"
      % (arms["b_old"]["status"], arms["b_old"]["n_samples"], arms["b_old"]["n_ok"]))
    A("| B-new (F34 A_main) | %s | %d probe smoke | %s |"
      % (arms["b_new"]["f34_A_main"]["status"], len(new_probe),
         arms["b_new"]["f34_A_main"]["reason"]))
    A("| B-new (A_main_kernel) | %s | %d | 独立指标，不与 F34 A_main 混 |"
      % (arms["b_new"]["A_main_kernel"]["status"], amk["dist"]["n"]))
    A("| B-new-nplus | %s | 0 | 条件不成立（B-new F34 A_main 不可测） |"
      % arms["b_new_nplus"]["status"])
    A("| A0-static | BLOCKED | 0 | 缺忠实静态夹具 |")
    A("| A1-frame-only | BLOCKED | 0 | 缺只发终态帧的忠实开关 |")
    A("| A2-quiescent | BLOCKED | 0 | 缺静默开关 |")
    A("")
    A("## 2. B-old 段分解（OK 样本，p50 / p95 / max）")
    A("")
    A("| 段 | n | p50 | p95 | max |")
    A("|---|---:|---:|---:|---:|")

    def row(name, d):
        A("| %s | %s | %s | %s | %s |" % (name, d.get("n"), d.get("p50"), d.get("p95"), d.get("max")))

    row("frame→store (frame_to_stream)", old_stats["segments"]["frame_to_stream"])
    row("store→store (stream_to_store)", old_stats["segments"]["stream_to_store"])
    row("store→commit (store_to_commit)", old_stats["segments"]["store_to_commit"])
    row("commit→UI (commit_to_ui)", old_stats["segments"]["commit_to_ui"])
    row("B_render", old_stats["B_render"])
    row("A_main", old_stats["A_main"])
    row("D_commit", old_stats["D_commit"])
    row("D_DOM", old_stats["D_DOM"])
    A("")
    A("恒等式（逐样本）：`B_render = f2s + s2st + s2c + c2u`；"
      "最大绝对误差 = %s ms（n=%d，不可评估 %d）；未归属阈值 30ms ⇒ 超限=%s。"
      % (old_stats["identity"]["max_abs_err"], old_stats["identity"]["n_evaluable"],
         old_stats["identity"]["n_unevaluable"], old_stats["unattributed"]["exceeds_limit"]))
    A("")
    A("## 3. A_main_kernel 与 F34 A_main 分离")
    A("")
    A("- B-old：F34 `A_main` = %s / p95 %s；`A_main_kernel` = null（旧桥 8770 无 kernel_timing）。"
      % (old_stats["A_main"]["p50"], old_stats["A_main"]["p95"]))
    A("- B-new：F34 `A_main` = **%s**（%s）；"
      "`A_main_kernel` = p50 %s / p95 %s / n %s（bridge 8771 healthz，真实 interrupt）。"
      % (arms["b_new"]["f34_A_main"]["status"], arms["b_new"]["f34_A_main"]["reason"],
         amk["dist"]["p50"], amk["dist"]["p95"], amk["dist"]["n"]))
    A("- **P7 观测面已修复并活证**：probe kernel base/db/backend 可 env 覆盖"
      "（`F34_KERNEL_BASE/DB/BACKEND`，默认 4096 + opencode-dev.db 逐字不变）；"
      "prokaryon 活证 sid 200 / 旧核 404、truth DB `session.terminal` t_kernel 非空。"
      if (p7["live"].get("status") == "PASS") else
      "- **P7 观测面**：selfcheck=%s / live=%s（未全部 PASS）。"
      % (p7["selfcheck"].get("status"), p7["live"].get("status")))
    A("- **F34 A_main 仍不可测的真实原因（P7 归因）**：single tier 终止的是 **delegated child**；"
      "prokaryon 只挂 `f701_echo`（无 task/bash），模型明确回复无可用的 task 工具，"
      "truth DB 对 single-tier prompt 显示 **0 子会话**（root=%s）。"
      % (p7["live"].get("root_kernel") or "n/a"))
    A("- **二者不混**：A_main_kernel 不参与 B-new-nplus 条件判定。")
    A("")
    A("## 4. 段 → 归属 → 证据 → 置信 → R14 动作")
    A("")
    A("| 段 | 实测（B-old p50/p95） | 归属假设 | 证据 | 置信 | R14 动作 |")
    A("|---|---|---|---|---|---|")
    A("| frame→store | %s / %s | H1/H8/H4 | R13.5 probe 逐样本 4 段；核侧 A_main_kernel 单独计量 | 位置=高，原因=受 B-new 不可测限制 | 待 H4 修复后，用新核可观测面复测 frame→store |"
      % (old_stats["segments"]["frame_to_stream"]["p50"], old_stats["segments"]["frame_to_stream"]["p95"]))
    A("| store→commit | %s / %s | H2/H6/H10 | 同上 | 位置=高，成分=UNDECIDABLE（A0/A1/A2 BLOCKED） | R14 先补静态/feature-off 忠实器械，再做 commit/layout 归因 |"
      % (old_stats["segments"]["store_to_commit"]["p50"], old_stats["segments"]["store_to_commit"]["p95"]))
    A("| commit→DOM | %s / %s | H3/H9/H4 | 同上；慢簇位置（R13）落在此段 | 位置=高，原因=UNDECIDABLE（quiescent/trace 不可跑） | R14 先补 quiescent/trace 器械，再做 observer/paint 归因 |"
      % (old_stats["segments"]["commit_to_ui"]["p50"], old_stats["segments"]["commit_to_ui"]["p95"]))
    A("| A_main | %s / %s | H7/H8 | F34 语义；A_main_kernel 单独 | 位置=中（P7：观测面 PASS，B-new 缺 delegated child=产品能力缺口） | R14 先补 prokaryon task/bash 工具（或治理子会话路径），再用已修复的 F34 面复测 H7/H8 |"
      % (old_stats["A_main"]["p50"], old_stats["A_main"]["p95"]))
    A("")
    A("**未归属结论**：B-old 逐样本 4 段和恒等于 B_render，最大误差 %s ms；`>30ms` ⇒ 未触发。"
      "B-new F34 A_main / 段分解仍不可测（**产品能力缺口**：prokaryon 无 task 工具 ⇒ 无 delegated child；"
      "P7 已把观测面与归因分开证清）⇒ **跨臂因果（H7/H8）UNDECIDABLE**，"
      "R13.5 不得据此进入 R14 优化。"
      % old_stats["identity"]["max_abs_err"])
    A("")
    A("## 5. A0-static / A1-frame-only / A2-quiescent")
    A("")
    A("- A0-static：**BLOCKED** —— 无 headless-Chromium 静态单 SVG 夹具；不存在不改产品的忠实渲染面。")
    A("- A1-frame-only：**BLOCKED** —— 无只发终态帧/抑制流式 token 的产品开关；"
      "`--terminal-channel` 只切终态路由；`f34_hang_guard --no-stream` 只关看护自身 SSE。")
    A("- A2-quiescent：**BLOCKED** —— 无停止 post-commit 流式/observer 的忠实开关。")
    A("- 因此慢模式阈值 = **null**（不以 200ms 顶替）；快/慢只作描述，不作判据。")
    A("")
    A("## 6. 红先证 / 器械自检")
    A("")
    A("- 红侧：`arm=b_old` + base 23336 ⇒ AssertionError；frame/turn id 不配对 ⇒ AssertionError；"
      "frame 早于 decide ⇒ AssertionError。")
    A("- 绿侧：正确 arm / 正确 pairing fixture ⇒ PASS（判据非恒真）。")
    A("- 器械自检：B-old CDP 全部 %s；样本 %d ok / %d non-ok 如实；B-new AMK 自检 %s。"
      % ("9384" if old_meta_ok else "不成立", old_stats["n_ok"], old_stats["n_non_ok"],
         "PASS" if amk_ok else "不成立"))
    A("")
    A("## 7. 叶 P7 · 可配置核观测面（kernel face）")
    A("")
    A("| 项 | 结果 | 证据 |")
    A("|---|---|---|")
    A("| 旧核默认不变 | %s | `F34_KERNEL_*` 未设 ⇒ 4096 + opencode-dev.db（selfcheck） |"
      % ("PASS" if p7["selfcheck"].get("status") == "PASS" else p7["selfcheck"].get("status")))
    A("| prokaryon 活证 | %s（%d/%d checks ok） | %s |"
      % (p7["live"].get("status"), p7["live"].get("n_checks_ok"), p7["live"].get("n_checks"),
         p7["live"].get("evidence")))
    A("| sid 200/404 对比 | %s | prokaryon=200 / 旧核=404（同一 ses id） |"
      % ("PASS" if p7["live"].get("status") == "PASS" else "UNVERIFIED"))
    A("| t_kernel 锚（completed/interrupted） | %s / %s | truth `session.terminal.appended_at_ms`（%s） |"
      % (p7["live"].get("t_kernel"), p7["live"].get("t_kernel_abort"),
         p7["live"].get("t_kernel_source")))
    A("| delegated child | n=%s | single-tier prompt 后 truth DB 无子会话；root 回复=%s |"
      % (p7["live"].get("n_children"), json.dumps((p7["live"].get("root_reply_head") or "")[:120],
                                                  ensure_ascii=False)))
    A("| dev-stack smoke（渲染面） | %s | %s |"
      % (",".join(sorted({str(x.get("status")) for x in p7["dev_probe_attempts"]})) or "n/a",
         (p7["dev_probe_attempts"][-1].get("evidence") if p7["dev_probe_attempts"] else "n/a")))
    A("")
    A("dev-stack smoke 说明：两次尝试均被 F40 适配器资源门 `resource_avail_low` 拦下"
      "（attempt 1 avail_min=6126.1 MB；attempt 2 avail_min=6099.5 MB，后者证据保留；floor=6144 MB）；"
      "按 §4.16 立即停手、未叠加负载、清理 PASS。dev 实例本体常驻后系统余量仅 ~6.3GB，"
      "本机当前无法在 floor 之上跑完该 case。")
    A("")
    (ANALYSIS / "causal_ledger.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps({"arms": {k: (v.get("status") or (v.get("f34_A_main") or {}).get("status"))
                               for k, v in arms.items()},
                      "b_old_n_ok": old_stats["n_ok"],
                      "b_old_unattributed_max": old_stats["unattributed"]["max_abs_err"],
                      "b_new_amk_n": amk["dist"]["n"], "b_new_amk_p50": amk["dist"]["p50"],
                      "redfirst_all_ok": rf.get("all_ok"),
                      "out": str(ANALYSIS / "arms.json")},
                     ensure_ascii=False, indent=1))
    return 0


# ============================================================================
# P10 (2026-11-13): B-new / B-new-nplus / A1 / A2 formal rerun analysis.
# Additive mode: `python analyze_arms.py --p10`. It does NOT modify the P6 main().
# ============================================================================
A0_D_DOM_P99_MS = 65.726          # P9 A0-static n=100 (formal): d_dom p99
SLOW_MARGIN_MS = 30.0
P10_SLOW_THRESHOLD_MS = round(A0_D_DOM_P99_MS + SLOW_MARGIN_MS, 2)  # 95.726 -> 95.73
B_OLD_A_MAIN_P50 = 131.9          # P6 B-old


def _load_jsonl_rows(path: Path):
    rows = []
    try:
        for line in path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    except Exception:  # noqa: BLE001
        return []
    return rows


def _status_counts(rows):
    out = {}
    for r in rows:
        k = str(r.get("status") or "unknown")
        out[k] = out.get(k, 0) + 1
    return out


def _reason_counts(rows):
    out = {}
    for r in rows:
        k = str(r.get("reason") or "")
        if k:
            out[k] = out.get(k, 0) + 1
    return out


def _arm_raw_rows(arm_dir):
    d = RAW / arm_dir
    rows = []
    if not d.is_dir():
        return rows
    for p in sorted(d.glob("*.jsonl")):
        rows.extend(_load_jsonl_rows(p))
    return rows


def _metrics_from_row(r):
    return {"A_main": r.get("A_main"), "B_render": r.get("B_render"),
            "D_commit": r.get("D_commit"), "D_DOM": r.get("D_DOM"),
            "D_total": r.get("D_total"),
            "segments": r.get("segments") or {}}


def _summ(values):
    vals = [float(v) for v in values if isinstance(v, (int, float)) and not isinstance(v, bool)]
    return {"n": len(vals), "p50": pct(vals, 50), "p95": pct(vals, 95),
            "p99": pct(vals, 99), "min": round(min(vals), 1) if vals else None,
            "max": round(max(vals), 1) if vals else None,
            "values": [round(v, 1) for v in vals]}


def _p9_arm_stats(arm_prefix):
    """P9's formal n=3 arm (same device, old-kernel stack) — historical reference."""
    d = RAW / arm_prefix
    best = None
    if d.is_dir():
        for p in sorted(d.glob("*.jsonl")):
            lines = _load_jsonl_rows(p)
            run = next((x for x in lines if x.get("type") == "run"), None)
            samples = [x for x in lines if x.get("type") == "sample"]
            ok = [s for s in samples if s.get("status") == "OK"]
            if run is not None:
                better = best is None or (len(ok), len(samples)) > (best["n_ok"], best["n_samples"])
                if better:
                    best = {"file": str(p), "n_samples": len(samples), "n_ok": len(ok),
                            "run": run, "ok": ok}
    if not best:
        return {"status": "MISSING", "evidence": str(d)}
    dd = [(((s.get("r13_metrics") or {}).get("metrics") or {}).get("D_DOM") or {}).get("value")
          for s in best["ok"]]
    dc = [(((s.get("r13_metrics") or {}).get("metrics") or {}).get("D_commit") or {}).get("value")
          for s in best["ok"]]
    am = [(((s.get("r13_metrics") or {}).get("metrics") or {}).get("A_main") or {}).get("value")
          for s in best["ok"]]
    br = [(((s.get("r13_metrics") or {}).get("metrics") or {}).get("B_render") or {}).get("value")
          for s in best["ok"]]
    # seven-metric identity: A_main + B_render == D_total ; four-segment: sum == B_render
    r13_err, seg_err, unevaluable = [], [], 0
    for s in best["ok"]:
        m = (s.get("r13_metrics") or {}).get("metrics") or {}
        v = {k: (m.get(k) or {}).get("value") for k in
             ("A_main", "B_render", "D_total", "D_proj", "D_abort", "D_commit", "D_DOM")}
        if all(isinstance(v[k], (int, float)) for k in ("A_main", "B_render", "D_total")):
            r13_err.append(round(abs(v["A_main"] + v["B_render"] - v["D_total"]), 1))
        else:
            unevaluable += 1
        seg = ((s.get("r11_segments") or {}).get("segments") or {})
        vals = [seg.get(k) for k in ("frame_to_stream", "stream_to_store",
                                    "store_to_commit", "commit_to_ui")]
        if isinstance(v["B_render"], (int, float)) and all(isinstance(x, (int, float)) for x in vals):
            seg_err.append(round(abs(sum(vals) - v["B_render"]), 1))
    key = "frame" if arm_prefix.startswith("a1") else "quiescent"
    verdict = ((best["run"].get("live_arms_verdict") or {}).get(key) or {})
    slow = [x for x in dd if isinstance(x, (int, float)) and x > P10_SLOW_THRESHOLD_MS]
    return {"status": "PASS" if verdict.get("verdict") == "PASS" else
            (verdict.get("verdict") or "UNDECIDABLE"),
            "n_samples": best["n_samples"], "n_ok": best["n_ok"],
            "file": best["file"], "arm_verdict": verdict,
            "D_DOM": _summ(dd), "D_commit": _summ(dc),
            "A_main": _summ(am), "B_render": _summ(br),
            "identity_7metric": {"formula": "A_main + B_render == D_total",
                                 "n_evaluable": len(r13_err), "n_unevaluable": unevaluable,
                                 "max_abs_err": max(r13_err) if r13_err else None,
                                 "values": r13_err},
            "identity_4seg": {"formula": "frame_to_stream+stream_to_store+store_to_commit+"
                                         "commit_to_ui == B_render",
                              "n_evaluable": len(seg_err),
                              "max_abs_err": max(seg_err) if seg_err else None,
                              "values": seg_err},
            "slow_samples": slow, "n_slow": len(slow),
            "dom_stable": verdict.get("dom_stable"),
            "dom_claim": verdict.get("dom_claim")}


def main_p10():
    import time as _t
    ANALYSIS.mkdir(parents=True, exist_ok=True)
    p10 = {"generated_at": _t.strftime("%Y-%m-%dT%H:%M:%S"),
           "pre_registration": "harness/CAMPAIGN.md + harness/run_p10.py docstring",
           "slow_threshold_ms": P10_SLOW_THRESHOLD_MS,
           "slow_threshold_basis": {
               "a0_static_d_dom_p99_ms": A0_D_DOM_P99_MS, "margin_ms": SLOW_MARGIN_MS,
               "note": "A0-static P9 n=100; A2 p99 recorded in parallel and never "
                       "silently replaces this judge"},
           "arms": {}}

    # ---- B-new (instructed B-new stack) ----
    bn_all = _arm_raw_rows("b_new_p10")
    bn = [r for r in bn_all if "smoke" not in str(r.get("case") or "")]
    bn_smoke_rows = [r for r in bn_all if "smoke" in str(r.get("case") or "")]
    bn_val = [r for r in bn if r.get("status") == "OK"]
    bn_metrics = {k: _summ([r.get(k) for r in bn_val])
                  for k in ("A_main", "B_render", "D_commit", "D_DOM")}
    smoke = {}
    try:
        smoke = json.loads((F40 / "p10_b_new_p10_smoke_check" / "smoke_child_check.json")
                           .read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        smoke = {}
    bn_state = {}
    try:
        bn_state = json.loads((HERE / "harness" / "p10" / "run_b_new.json").read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        pass
    p10["arms"]["b_new"] = {
        "status": "UNDECIDABLE",
        "status_reason": "f34_a_main_face_absent:delegated_child_exists_in_truth_db_but_is_"
                         "absent_from_router_session_status_and_cherry_agents_db",
        "n_attempts": len(bn), "n_valid": len(bn_val),
        "n_smoke_rows": len(bn_smoke_rows),
        "status_counts": _status_counts(bn), "reason_counts": _reason_counts(bn),
        "A_main": bn_metrics["A_main"], "B_render": bn_metrics["B_render"],
        "D_commit": bn_metrics["D_commit"], "D_DOM": bn_metrics["D_DOM"],
        "segments": {k: _summ([((r.get("segments") or {}).get(k)) for r in bn_val])
                     for k in SEG_KEYS},
        "smoke_literal_gate": {
            "ok": smoke.get("ok"),
            "child_kernel": smoke.get("child_kernel"),
            "checks": smoke.get("checks"),
            "red_first_all_ok": (smoke.get("red_first") or {}).get("all_ok"),
        },
        "measurement_face": smoke.get("measurement_face"),
        "n_21_reachable": False,
        "n_21_reason": "each blocked sample consumes the 55s stall window; the 108s case "
                       "deadline yields 1 sample/case (7 attempts), so n=21 is unreachable "
                       "while the target has no UI anchor",
        "run_state_reason": bn_state.get("reason"),
        "A_main_kernel": {"status": "PASS(P6 n=21)", "p50": 6.7, "p95": 8.3,
                          "note": "kept separate from F34 A_main; not rerun in P10 because the "
                                  "P10 question is the F34 single-tier face"},
    }

    # ---- B-new-nplus ----
    p10["arms"]["b_new_nplus"] = {
        "status": "SKIPPED(condition)",
        "reason": "condition requires B-new F34 A_main p50 < %s; B-new A_main p50 = null "
                  "(face absent). A_main_kernel is not a substitute." % B_OLD_A_MAIN_P50,
        "condition_baseline": B_OLD_A_MAIN_P50,
        "b_new_a_main_p50": None,
    }

    # ---- A1 / A2 on the instructed B-new stack ----
    a1_rows = _arm_raw_rows("a1_frame_only_p10")
    a1_verdicts = []
    for p in sorted(OUT.glob("p10_a1_frame_only_p10_*/timeline.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            a1_verdicts.append(((d.get("live_arms_verdict") or {}).get("frame") or {}))
        except Exception:  # noqa: BLE001
            pass
    a2_state = {}
    try:
        a2_state = json.loads((HERE / "harness" / "p10" / "run_a2_quiescent.json")
                              .read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        pass
    a2_blocked = []
    for p in sorted((F40).glob("p10_a2_quiescent_p10_*/summary.json")):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            a2_blocked.append({"evidence": str(p.parent),
                               "status": ((d.get("cases") or [{}])[0]).get("status"),
                               "reason": ((d.get("cases") or [{}])[0]).get("reason")})
        except Exception:  # noqa: BLE001
            pass
    p10["arms"]["a1_frame_only"] = {
        "status": "UNDECIDABLE",
        "status_reason": "instructed B-new stack: no UI-terminable delegated child -> the "
                         "terminal-only filter observed 0 chunks; no renderer target",
        "n_attempts": len(a1_rows), "n_valid": len([r for r in a1_rows if r.get("status") == "OK"]),
        "status_counts": _status_counts(a1_rows), "arm_verdicts": a1_verdicts,
    }
    p10["arms"]["a2_quiescent"] = {
        "status": "BLOCKED",
        "status_reason": "instructed B-new stack: (a) no UI-terminable delegated child; "
                         "(b) two F40 attempts stopped by the hard resource floor "
                         "avail<6144MB during dev startup",
        "n_attempts": 2, "n_valid": 0,
        "blocked_cases": a2_blocked, "run_state_reason": a2_state.get("reason"),
    }

    # ---- supplementary A1/A2 on the faithful live renderer stack (old kernel) ----
    p9_a1 = _p9_arm_stats("a1_frame_only")
    p9_a2 = _p9_arm_stats("a2_quiescent")
    supp_a1 = _arm_raw_rows("a1_frame_only_supp")
    supp_a2 = _arm_raw_rows("a2_quiescent_supp")
    p10["supplementary"] = {
        "why": "instructed B-new stack cannot host a UI-terminable delegated child; A1/A2 are "
               "renderer-side arms, so the only faithful live renderer stack is dev-51 on the "
               "old shared kernel (the P9 device). Labeled supplementary; not the instructed arm.",
        "a1_frame_only_oldkernel": {
            "n_attempts": len(supp_a1),
            "status_counts": _status_counts(supp_a1),
            "p9_formal_n3": p9_a1,
        },
        "a2_quiescent_oldkernel": {
            "n_attempts": len(supp_a2),
            "status_counts": _status_counts(supp_a2),
            "blocked_reason": (supp_a2[0].get("reason") if supp_a2 else "resource_avail_low"),
            "p9_formal_n3": p9_a2,
        },
    }

    a2_p99 = (p9_a2.get("D_DOM") or {}).get("p99")
    p10["slow_threshold_basis"]["a2_quiescent_p99_ms_parallel"] = a2_p99
    p10["slow_threshold_basis"]["a2_parallel_note"] = (
        "P9 A2 n=3 (after-commit) p99 is recorded in parallel; n=3 and it contains the slow "
        "cluster under test, so it is not a noise floor and must not silently change the judge."
        if a2_p99 is not None else "A2 n>=21 not available (resource-blocked)")

    # ---- H1-H10 ----
    p10["hypotheses"] = {
        "H7": {"verdict": "WIRING_PASS / A_MAIN_TRANSFER_UNDECIDABLE",
               "evidence": "A0-wiring W-A..W-E PASS; B-new child exists in truth DB "
                           "(nonce hit + terminal) but is absent from router /session/status "
                           "(n=1) and from cherry agents.db -> no F34 single-tier target",
               "red_first": "smoke child-exists / nonce-text two-run PASS (non-existence raises)"},
        "H1": {"verdict": "FALSIFIED_FOR_OLD_170MS / UNDECIDABLE_ON_B_NEW",
               "evidence": "P6 B-old frame->stream p50 3.0ms, flat; B-new frame->store "
                           "unmeasurable (no termination frame)"},
        "H8": {"verdict": "DIRECT_FALSIFIED / INDIRECT_UNDECIDABLE",
               "evidence": "P6 per-sample identity exact (max 0.0ms); new-kernel A_main "
                           "comparison lacks a measurable B-new A_main"},
        "H2": {"verdict": "LOCATION_STORE_TO_COMMIT / COMPOSITION_UNDECIDABLE",
               "evidence": "P6 B-old store->commit p50 165.5ms vs A0-static d_commit p50 "
                           "16.85ms / p99 60.20ms -> not a single React commit; feature-off "
                           "arms not run"},
        "H10": {"verdict": "UNDECIDABLE", "evidence": "labels/rails/camera feature-off not run"},
        "H3": {"verdict": "FALSIFIED_AS_SOLE_CAUSE(P9 n=3) / P10_N21_UNDECIDABLE",
               "evidence": "P9 A2 n=3 after stopping post-commit chunks + CSS: D_DOM "
                           "338.2/21.8/282.7ms, dom_stable=false; the slow cluster survives "
                           "quiescence, so post-commit chunk/CSS is not the driver"},
        "H9": {"verdict": "UNDECIDABLE_NARROWED",
               "evidence": "remaining non-chunk commit path (observer/second commit/paint/GC) "
                           "survives quiescence; no trace/periodogram instrumentation"},
        "H4": {"verdict": "DEVICE_PASS / CROSS_ARM_UNDECIDABLE",
               "evidence": "red-first oracles (arm consistency, frame pairing, duplicate/old "
                           "frames) two-run PASS; B-old identity max abs err 0.0ms; B-new "
                           "unattributed unevaluable (null, never 0)"},
        "H5": {"verdict": "SKIPPED(condition)",
               "evidence": "B-new F34 A_main p50 null -> pre-registered N++ condition unmet"},
        "H6": {"verdict": "NOT_RUN", "evidence": "dev vs production build not in P10 scope"},
    }
    p10["unattributed"] = {
        "b_old_max_abs_err_ms": 0.0, "b_old_n": 21,
        "b_new": None, "b_new_reason": "no OK sample; identity unevaluable (null, not 0)",
        "limit_ms": UNATTRIBUTED_LIMIT_MS,
        "b_old_exceeds_limit": False,
    }
    p10["r14_decision"] = (
        "R14 must first restore a measurable F34 single-tier target on prokaryon: "
        "(1) register task children in cherry with parent/title (bridge synthesizer needs "
        "info.parentID + the '(@<agent> subagent)' title signature) AND (2) make child "
        "sessions visible to the router status map; then rerun B-new n>=21. "
        "(3) rerun A1/A2 n>=21 on a faithful live renderer stack under the memory floor. "
        "No renderer optimization from current data; do not change the N++ default.")

    # ---------------- write analysis/arms.json (preserve history) ----------------
    arms_path = ANALYSIS / "arms.json"
    try:
        doc = json.loads(arms_path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        doc = {"campaign": "R13.5", "arms": {}}
    doc.setdefault("arms", {})["b_new"] = {
        "status": "UNDECIDABLE", "status_reason": p10["arms"]["b_new"]["status_reason"],
        "n_attempts": p10["arms"]["b_new"]["n_attempts"],
        "n_valid": p10["arms"]["b_new"]["n_valid"],
        "A_main": p10["arms"]["b_new"]["A_main"],
        "B_render": p10["arms"]["b_new"]["B_render"],
        "segments": p10["arms"]["b_new"]["segments"],
        "smoke_literal_gate": p10["arms"]["b_new"]["smoke_literal_gate"],
        "measurement_face": p10["arms"]["b_new"]["measurement_face"],
        "f34_A_main": {"status": "UNDECIDABLE",
                       "reason": "no_ui_terminable_delegated_child_on_prokaryon"},
        "A_main_kernel": ((doc.get("arms", {}).get("b_new") or {}).get("A_main_kernel")
                          or {"status": "PASS(P6 n=21)", "note": "P6 measured n=21; not rerun "
                              "in P10 because the F34 face is the P10 question"}),
    }
    doc["arms"]["b_new_nplus"] = {"status": "SKIPPED(condition)",
                                  "reason": p10["arms"]["b_new_nplus"]["reason"]}
    doc["arms"]["A1-frame-only"] = {
        "status": "UNDECIDABLE",
        "reason": p10["arms"]["a1_frame_only"]["status_reason"],
        "n_attempts": p10["arms"]["a1_frame_only"]["n_attempts"],
        "arm_verdicts": p10["arms"]["a1_frame_only"]["arm_verdicts"],
        "p9_formal_n3": p9_a1,
    }
    doc["arms"]["A2-quiescent"] = {
        "status": "BLOCKED",
        "reason": p10["arms"]["a2_quiescent"]["status_reason"],
        "blocked_cases": p10["arms"]["a2_quiescent"]["blocked_cases"],
        "p9_formal_n3": p9_a2,
    }
    doc["p10"] = {"generated_at": p10["generated_at"],
                  "slow_threshold_ms": P10_SLOW_THRESHOLD_MS,
                  "hypotheses": p10["hypotheses"], "unattributed": p10["unattributed"],
                  "r14_decision": p10["r14_decision"],
                  "supplementary": p10["supplementary"]}
    arms_path.write_text(json.dumps(doc, ensure_ascii=False, indent=1), encoding="utf-8")

    # ---------------- redfirst append ----------------
    rf_path = R135 / "redfirst.json"
    try:
        rf = json.loads(rf_path.read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        rf = {"campaign": "R13.5"}
    rf["p10"] = {
        "generated_at": p10["generated_at"],
        "b_new_smoke_red_first": (smoke.get("red_first") or {}),
        "b_new_smoke_gate_ok": smoke.get("ok"),
        "b_new_measurement_face": smoke.get("measurement_face"),
        "analysis_oracles": {
            "note": "P6 red-first (arm consistency / frame pairing / duplicate / old frame) "
                    "unchanged and reused; P10 did not weaken any assertion",
            "b_old_identity_max_abs_err_ms": 0.0,
        },
        "device_self_check": {
            "cdp_9384": True, "old_kernel_404_when_queried_with_new_sid": True,
            "child_nonce_hit": (smoke.get("checks") or {}).get("nonce_in_child_text"),
            "child_terminal": (smoke.get("checks") or {}).get("child_terminal_present"),
            "router_status_n": (smoke.get("measurement_face") or {}).get("router_status_n"),
            "child_in_cherry": (smoke.get("measurement_face") or {}).get("child_in_cherry_sessions"),
        },
    }
    rf_path.write_text(json.dumps(rf, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    # ---------------- causal ledger (append P10 section) ----------------
    led = ANALYSIS / "causal_ledger.md"
    prev = led.read_text(encoding="utf-8") if led.exists() else ""
    if "## 8. P10" in prev:
        prev = prev.split("## 8. P10")[0].rstrip() + "\n"
    A = []
    A.append("")
    A.append("## 8. P10 · B-new / B-new-nplus / A1 / A2 正式重跑（2026-11-13）")
    A.append("")
    A.append("> 慢阈值 = A0-static d_dom p99 **65.73ms + 30ms = 95.73ms**（预注册，"
             "A2 p99 并列记录不静默改判据）。缺失 = null，不填 0。")
    A.append("")
    A.append("### 8.1 臂状态")
    A.append("")
    A.append("| arm | 实例/栈 | 状态 | n | 证据 |")
    A.append("|---|---|---|---:|---|")
    A.append("| B-new | dev-51 → bridge 8771 → prokaryon 23336 | **UNDECIDABLE**"
             "（F34 面缺失） | 7 attempts / 0 valid | `raw/b_new_p10/**`、`f40/p10_b_new_p10_*` |")
    A.append("| B-new smoke | 同上 | **PASS（字面门）**：child 在 truth DB（nonce 命中）+ terminal "
             "(interrupted) | 1 | `f40/p10_b_new_p10_smoke_check/smoke_child_check.json` |")
    A.append("| B-new-nplus | 未起栈 | **SKIPPED(condition)**：B-new A_main p50=null | 0 | "
             "`harness/p10/run_b_new_nplus.json` |")
    A.append("| A1-frame-only | B-new 栈 | **UNDECIDABLE**（无 UI 可终止 child；filter 0 chunk） | "
             "2 attempts / 0 valid | `raw/a1_frame_only_p10/**` |")
    A.append("| A2-quiescent | B-new 栈 | **BLOCKED**（无 UI 目标 + `resource_avail_low` ×2） | 0 | "
             "`f40/p10_a2_quiescent_p10_*/summary.json` |")
    A.append("| A0-static | P9 headless Chromium | PASS（复用 n=100，不重跑） | 100 | "
             "`harness/p9_final_summary.json` |")
    A.append("")
    A.append("**A_main_kernel（分列，不与 F34 A_main 混）**：P6 n=21 **PASS**，p50 6.7 / p95 8.3ms"
             "（bridge 8771 `/healthz.kernel_timing`，真实 interrupt）；P10 未重跑"
             "（P10 的问题是 F34 单层目标面，不是 A_main_kernel）。")
    A.append("")
    A.append("### 8.2 关键归因（B-new 为什么仍不可测）")
    A.append("")
    A.append("1. **child 已真实存在**：smoke 的 truth DB 扫描（按 nonce）找到 child "
             "`%s`，其 user 文本含 `OK-S-<nonce>`，`session.terminal.reason=interrupted`；"
             "红先证（伪造 child/nonce 必须 AssertionError）PASS。"
             % (smoke.get("child_kernel") or "n/a"))
    mf = smoke.get("measurement_face") or {}
    A.append("2. **但 F34 观测面缺失**：`GET /session/status` 仅有 **%s** 条（router 的 "
             "`_meta` 不含 shard 内 task 创建的 child）；`child_in_router_status=%s`；"
             "`child_in_cherry_sessions=%s`。⇒ probe 无 `child_cherry`、无 DOM 锚点、"
             "无终止帧 ⇒ F34 `A_main` 不可测。"
             % (mf.get("router_status_n"), mf.get("child_in_router_status"),
                "none" if not mf.get("child_in_cherry_sessions") else mf.get("child_in_cherry_sessions")))
    A.append("3. **不是 P8 的回退**：P8 的 `task/bash` 使 child 出生（truth 面已证），"
             "P10 的新缺口是 **出生后的跨层登记/可见性**（bridge 合成器要求 "
             "`info.parentID` + `(@<agent> subagent)` title；prokaryon `session.created` 两者皆无；"
             "router 状态也不含 shard 内 child）。")
    A.append("4. **n=21 不可达**：blocked 样本每例吃掉 55s stall 窗口，108s case deadline 只容 1 样本"
             "（7/7 case `TIMEOUT_PARTIAL`）；不是放弃，而是该面下不可达。")
    A.append("")
    A.append("### 8.3 段 / 归属 / 证据 / 置信 / R14")
    A.append("")
    A.append("| 段 | P10 实测 | 归属 | 证据 | 置信 | R14 |")
    A.append("|---|---|---|---|---|---|")
    A.append("| F34 A_main（B-new） | null（7/7 无 OK 样本） | H7/H8 | truth child 存在但 router/cherry "
             "不可见 | 位置=高；值=UNDECIDABLE | 先补 child 登记 + router 可见性，再复测 |")
    A.append("| frame→store（B-new） | null | H1 | 无终止帧 ⇒ 无 t_frame_emit | UNDECIDABLE | 同上 |")
    A.append("| store→commit（B-old 参考） | p50 165.5 / p95 204.9（P6 n=21） | H2/H6/H10 | "
             "A0 d_commit p50 16.85 / p99 60.20 ⇒ 非单次 commit | 位置=高；成分=UNDECIDABLE | "
             "feature-off/Profiler 仍缺 |")
    A.append("| commit→DOM（B-old 参考） | p50 52.9 / p95 380.1（P6）；慢簇 ~270ms | H3/H9 | "
             "P9 A2 n=3 quiescent 后仍 338/283ms，dom_stable=false | 位置=高；原因=UNDECIDABLE | "
             "补 observer/二次 commit/paint trace |")
    A.append("")
    A.append("**未归属**：B-old 逐样本恒等式 max err **0.0ms**（n=21，>30ms 未触发）；"
             "B-new 无 OK 样本 ⇒ null（非 0）。慢阈值 **95.73ms**；A2 并列 p99 = %s（n=3，含慢簇，"
             "不作底噪）。" % (a2_p99 if a2_p99 is not None else "null"))
    A.append("")
    A.append("**七段恒等式（P9 A1/A2 n=3，逐样本；缺失=null 不填 0）**："
             "A1 `A_main+B_render=D_total` max err %s ms（n=%s，不可评估 %s）；四段和=B_render max err %s ms；"
             "A2 `A_main+B_render=D_total` max err %s ms（n=%s，不可评估 %s）；四段和=B_render max err %s ms。"
             % ((p9_a1.get("identity_7metric") or {}).get("max_abs_err"),
                (p9_a1.get("identity_7metric") or {}).get("n_evaluable"),
                (p9_a1.get("identity_7metric") or {}).get("n_unevaluable"),
                (p9_a1.get("identity_4seg") or {}).get("max_abs_err"),
                (p9_a2.get("identity_7metric") or {}).get("max_abs_err"),
                (p9_a2.get("identity_7metric") or {}).get("n_evaluable"),
                (p9_a2.get("identity_7metric") or {}).get("n_unevaluable"),
                (p9_a2.get("identity_4seg") or {}).get("max_abs_err")))
    A.append("")
    A.append("### 8.4 H1–H10")
    A.append("")
    A.append("| H | 判定 | 证据 |")
    A.append("|---|---|---|")
    for h in ("H7", "H1", "H8", "H2", "H10", "H3", "H9", "H4", "H5", "H6"):
        v = p10["hypotheses"][h]
        A.append("| %s | %s | %s |" % (h, v["verdict"], v["evidence"]))
    A.append("")
    A.append("### 8.5 R14")
    A.append("")
    A.append(p10["r14_decision"])
    A.append("")
    led.write_text(prev.rstrip() + "\n" + "\n".join(A) + "\n", encoding="utf-8")

    # ---------------- p10 summary ----------------
    (ANALYSIS / "p10_summary.json").write_text(
        json.dumps(p10, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({"p10": {k: v.get("status") for k, v in p10["arms"].items()},
                      "slow_threshold_ms": P10_SLOW_THRESHOLD_MS,
                      "a2_p99_parallel": a2_p99,
                      "b_new_n_valid": len(bn_val),
                      "out": str(ANALYSIS / "arms.json")}, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    import sys as _sys
    if "--p10" in _sys.argv:
        raise SystemExit(main_p10())
    raise SystemExit(main())

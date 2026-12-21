# -*- coding: utf-8 -*-
"""R17-RERUN-V4 leaf F1 -- root-stop preBusy ordering red-first proof (static + existing live evidence).

Fix under test (main-process, minimal, no protocol/contract/schema change):
  In EurekaAgentService.ts the abort catch path currently does
    interruptKernelSession(kernelSessionId)  ->  finalizeHumanGlobalStop({...})
  WITHOUT preBusyKernelIds. Because `finalizeHumanGlobalStopInner` only lazily collects busy
  AFTER abort has already cascaded the kernel, the busy set is empty -> `activity` inactive ->
  fresh-busy recheck also empty -> `R-ALL-SILENT-NOOP` -> `return null` -> root record missing
  (upstream of B-class "kernel terminal=interrupted but root DOM does not flip to cancelled").

Required fix shape (mirrors the already-correct IPC path in sessionStreamIpc.ts:548-577):
  1) capture `getKernelBusySessionIdsCoalesced()` BEFORE `interruptKernelSession(...)` (try/catch -> null);
  2) pass `preBusyKernelIds: <capture>` into `finalizeHumanGlobalStop({...})`.

What this proves
  STATIC (deterministic, no dev stack):
    RED   : on the pre-fix code the fix criterion is false (no preBusy pass-through; no busy
            capture before interrupt). A counterfactual `assert fix_criterion(snap) is True`
            MUST raise AssertionError -> criterion can go red for the right reason.
    GREEN : on the post-fix code the same criterion is true (order + pass-through), while the
            no-op safety invariants stay intact (fresh recheck + R-ALL-SILENT-NOOP + no fabricated
            record in the abort path).
  LIVE EVIDENCE (reused, not newly sampled): the two B-class stop_pilot.json samples show
    kernel terminal reason=interrupted with root DOM node_terminal=null / run_id=null / no flip,
    i.e. the downstream manifestation of the missing root record.

What this does NOT prove (must not be reported as proven)
  * That the whole B-class is eliminated end-to-end. The runtime RED->GREEN pair needs a live dev
    stack; this leaf is `UNDECIDABLE(runtime)` for that step. Static order + reused live evidence
    only. Do not fabricate a runtime PASS.

Run:
  python test_reports/r17_rerun_v4_20261122/_harness/f1_redfirst.py --label RED-before-fix
  python test_reports/r17_rerun_v4_20261122/_harness/f1_redfirst.py --label GREEN-after-fix
  # appends to f1_redfirst.json (RECORD runs) and writes f1_redfirst.<label>.json
"""
from __future__ import annotations

import datetime
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.abspath(os.path.join(HERE, ".."))  # test_reports/r17_rerun_v4_20261122
SRC = os.path.abspath(os.path.join(
    BASE, "..", "..",
    "cherry-studio-v1.9", "src", "main", "services", "agents", "services", "EurekaAgentService.ts"))
SRC_ROOT = os.path.abspath(os.path.join(BASE, "..", "..", "cherry-studio-v1.9", "src"))

LIVE_SAMPLES = {
    "PROBE10B": os.path.join(
        BASE, "runs", "R17_ORACLE_PROBE10B",
        "R17ROOTV4-S2-01-20261122T121700Z", "run", "stop_pilot.json"),
    "SMOKE-185516-01": os.path.join(
        BASE, "runs", "ORACLE_SMOKE",
        "SMOKE-185516-01_a1_20261122T105516Z", "SMOKE-185516-01", "run", "stop_pilot.json"),
}


def _brace_block(text: str, open_brace_idx: int) -> str:
    """Return the substring of a balanced {...} block starting at open_brace_idx."""
    depth = 0
    for j in range(open_brace_idx, len(text)):
        c = text[j]
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return text[open_brace_idx:j + 1]
    return text[open_brace_idx:]


def _abort_block(text: str) -> str:
    anchor = text.find("if (isAborted) {")
    if anchor < 0:
        return ""
    open_idx = text.find("{", anchor)
    return _brace_block(text, open_idx)


def _object_literal_after(text: str, call: str) -> str:
    """Return the {...} argument object right after `<call>(` if present."""
    idx = text.find(call)
    if idx < 0:
        return ""
    open_idx = text.find("{", idx + len(call))
    if open_idx < 0:
        return ""
    return _brace_block(text, open_idx)


def snapshot(path: str) -> dict:
    text = open(path, encoding="utf-8").read()
    blk = _abort_block(text)

    interrupt_pos = blk.find("interruptKernelSession(")
    busy_hits = [m.start() for m in re.finditer(r"getKernelBusySessionIdsCoalesced\s*\(", blk)]
    # pre-interrupt capture: at least one busy read strictly before the interrupt call
    prebusy_before_interrupt = bool(busy_hits) and interrupt_pos >= 0 and min(busy_hits) < interrupt_pos
    # try/catch degrade (the capture must be null-tolerant)
    cap_start = max(0, min(busy_hits) - 120) if busy_hits else 0
    cap_region = blk[cap_start:min(busy_hits) + 260] if busy_hits else ""
    capture_has_try_catch = ("try {" in cap_region and "catch" in cap_region) if busy_hits else False

    fin_obj = _object_literal_after(blk, "finalizeHumanGlobalStop(")
    finalize_has_prebusy = "preBusyKernelIds" in fin_obj
    finalize_passes_capture = bool(re.search(r"preBusyKernelIds\s*:\s*preBusy", fin_obj))

    # same-file presence of the busy reader (no new import/dependency)
    same_file_reader = ("function getKernelBusySessionIdsCoalesced" in text)

    # safety invariants inside finalizeHumanGlobalStopInner (must NOT be removed by the fix)
    inner_idx = text.find("async function finalizeHumanGlobalStopInner")
    inner = text[inner_idx:] if inner_idx >= 0 else ""
    invariant_fresh_recheck = 'getKernelBusySessionIdsCoalesced({ fresh: true })' in inner
    invariant_all_silent_noop = "R-ALL-SILENT-NOOP" in inner
    invariant_return_null = "return null" in inner

    # no fabricated record/terminal inside the abort path
    abort_has_build_record = "buildRootTerminalRecord(" in blk
    abort_has_emit = "emitTerminalRecord(" in blk
    abort_has_completed = "state: 'completed'" in blk or 'state: "completed"' in blk

    fix_criterion = bool(prebusy_before_interrupt and finalize_has_prebusy)

    return {
        "path": path,
        "abort_block_len": len(blk),
        "interrupt_pos_in_block": interrupt_pos,
        "busy_read_positions": busy_hits,
        "prebusy_before_interrupt": prebusy_before_interrupt,
        "capture_has_try_catch": capture_has_try_catch,
        "finalize_has_prebusy": finalize_has_prebusy,
        "finalize_passes_capture": finalize_passes_capture,
        "same_file_busy_reader": same_file_reader,
        "fix_criterion": fix_criterion,
        "invariants": {
            "fresh_recheck_present": invariant_fresh_recheck,
            "all_silent_noop_present": invariant_all_silent_noop,
            "return_null_present": invariant_return_null,
            "no_fabricated_record_in_abort_path": not (abort_has_build_record or abort_has_emit or abort_has_completed),
        },
    }


def survey_production_callsites() -> list:
    """List finalizeHumanGlobalStop( production call sites and whether each passes preBusyKernelIds."""
    out = []
    for dp, dn, fn in os.walk(SRC_ROOT):
        dn[:] = [d for d in dn if d not in ("__tests__", "node_modules")]
        for f in fn:
            if not f.endswith((".ts", ".tsx")):
                continue
            if ".test." in f or ".spec." in f:
                continue
            fp = os.path.join(dp, f)
            try:
                txt = open(fp, encoding="utf-8").read()
            except Exception:
                continue
            for m in re.finditer(r"finalizeHumanGlobalStop\s*\(", txt):
                # skip the exported definition itself
                pre = txt[max(0, m.start() - 40):m.start()]
                if "function" in pre:
                    continue
                obj = _object_literal_after(txt[m.start():], "finalizeHumanGlobalStop(")
                line = txt[:m.start()].count("\n") + 1
                out.append({
                    "file": os.path.relpath(fp, SRC_ROOT),
                    "line": line,
                    "passes_prebusy": "preBusyKernelIds" in obj,
                })
    out.sort(key=lambda r: (r["file"], r["line"]))
    return out


def live_evidence() -> dict:
    ev = {}
    for name, p in LIVE_SAMPLES.items():
        rec = {"path": os.path.relpath(p, BASE), "exists": os.path.exists(p)}
        if os.path.exists(p):
            d = json.load(open(p, encoding="utf-8"))
            term = d.get("terminal") or {}
            events = term.get("events") or []
            rde = d.get("root_dom_at_end") or {}
            flip = d.get("dom_flip") or {}
            rec.update({
                "verdict": d.get("verdict"),
                "reason": d.get("reason"),
                "kernel_terminal_reason": (events[0].get("reason") if events else None),
                "kernel_terminal_seq": (events[0].get("terminal_seq") if events else None),
                "root_dom_state": rde.get("state"),
                "root_dom_activity": rde.get("activity"),
                "root_dom_node_terminal": rde.get("node_terminal"),
                "root_dom_run_id": rde.get("run_id"),
                "dom_flip_root": flip.get("root"),
                "dom_flip_count": flip.get("flip_count"),
                "b_class_manifestation": (
                    (events[0].get("reason") if events else None) == "interrupted"
                    and rde.get("node_terminal") is None
                    and flip.get("root") is False
                ),
            })
        ev[name] = rec
    return ev


def main(argv):
    label = "run"
    if "--label" in argv:
        label = argv[argv.index("--label") + 1]

    snap = snapshot(SRC)
    callsites = survey_production_callsites()
    live = live_evidence()

    # --- static red-first (two-run style): factual + counterfactual ---
    factual = snap["fix_criterion"]
    counterfactual_raised = False
    try:
        assert snap["fix_criterion"] is True, (
            "RED counterfactual: abort-path fix criterion must hold (preBusy captured before "
            "interrupt AND passed to finalizeHumanGlobalStop)")
    except AssertionError:
        counterfactual_raised = True

    # If the code is already fixed, the counterfactual naturally does NOT raise; that is the GREEN arm.
    fixed_now = bool(snap["fix_criterion"])
    phase = "GREEN" if fixed_now else "RED"
    # pair_ok: criterion observed both red (before) and green (after) across recorded runs is
    # validated by the combined record; here we attest this run's arm is self-consistent.
    self_consistent = (fixed_now and not counterfactual_raised) or ((not fixed_now) and counterfactual_raised)

    invariants_ok = all(snap["invariants"].values())
    callsites_ok = all(c["passes_prebusy"] for c in callsites)

    run_rec = {
        "label": label,
        "at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "phase": phase,
        "fix_criterion": snap["fix_criterion"],
        "counterfactual_assert_raised": counterfactual_raised,
        "self_consistent": self_consistent,
        "snapshot": snap,
        "invariants_ok": invariants_ok,
        "production_callsites": callsites,
        "production_callsites_all_pass": callsites_ok,
        "live_evidence": live,
    }

    combined_path = os.path.join(HERE, "f1_redfirst.json")
    combined = {"runs": []}
    if os.path.exists(combined_path):
        try:
            combined = json.load(open(combined_path, encoding="utf-8"))
        except Exception:
            combined = {"runs": []}
    combined.setdefault("runs", []).append(run_rec)
    combined["leaf"] = "R17-RERUN-V4 F1 root-stop preBusy"
    combined["source"] = SRC
    combined["updated_at"] = run_rec["at"]

    # overall pair judged across recorded arms
    phases = {r.get("phase") for r in combined["runs"]}
    combined["pair"] = {
        "has_red_arm": "RED" in phases,
        "has_green_arm": "GREEN" in phases,
        "pair_ok": ("RED" in phases and "GREEN" in phases),
        "note": "pair_ok only says both arms were recorded; runtime end-to-end stays UNDECIDABLE here.",
    }
    combined["runtime_end_to_end"] = {
        "status": "UNDECIDABLE(no_live_stack_in_leaf)",
        "why": "static order + reused B-class stop_pilot evidence only; no live dev stack used in F1.",
        "do_not_fabricate": True,
    }

    with open(combined_path, "w", encoding="utf-8") as fh:
        json.dump(combined, fh, ensure_ascii=False, indent=1)
    per_label = os.path.join(HERE, "f1_redfirst.%s.json" % re.sub(r"[^A-Za-z0-9_.-]", "_", label))
    with open(per_label, "w", encoding="utf-8") as fh:
        json.dump(run_rec, fh, ensure_ascii=False, indent=1)

    print(json.dumps({
        "label": label,
        "phase": phase,
        "fix_criterion": snap["fix_criterion"],
        "counterfactual_assert_raised": counterfactual_raised,
        "self_consistent": self_consistent,
        "invariants_ok": invariants_ok,
        "production_callsites_all_pass": callsites_ok,
        "combined": combined_path,
        "per_label": per_label,
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))

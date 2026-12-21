# -*- coding: utf-8 -*-
"""R16.5 C4 -- read-only preparation of the R13.5 terminal/idle replay cases.

Role: R16.5 leaf N4e (C4 replay leaf). New file (N2 harness files are NOT modified).

What it does (read-only over R13.5b evidence):
  * truth.db  -> child `session.terminal` rows (reason / terminal_seq / appended_at_ms)
  * *.frame_delta.log -> child `F02R9B mirror_event ... status:'idle'` lines (sid + t)
  * out/<case>/timeline.json -> renderer_flags (terminal_channel=off fact) + child ids
  * raw/<case>.jsonl -> child_kernel / child_cherry mapping per case

It pairs (terminal, idle) into ONE ordered sequence per case and writes the first N
paired cases to `arms/C4/replay/r13_5_replay_cases.json`. If fewer than N can be
paired it writes verdict `UNDECIDABLE(no_single_source)` (N3 H-3) -- never a hard splice.

No product code is written; no live stack is touched.
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sqlite3
import sys
import time

ROOT = pathlib.Path(r"D:\eureka_agent")
R165 = ROOT / "test_reports" / "r16_5"
ARMS_C4 = R165 / "arms" / "C4"
REPLAY_DIR = ARMS_C4 / "replay"

R135B = ROOT / "test_reports" / "f34" / "r13_5b"
TRUTH_DB = R135B / "harness" / "arms_p10" / "b_new" / "truth.db"
RAW_DIR = R135B / "raw" / "b_new_r135b"
OUT_DIR = R135B / "out"

CASE_RE = re.compile(r"^p10_b_new_r135b_(\d+)\.jsonl$")
MIRROR_RE = re.compile(r"F02R9B\s+(\{.*\})\s*$")


def write_json(path, payload):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = str(path) + ".tmp"
    with open(tmp, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=1, default=str)
    os.replace(tmp, str(path))


def read_json(path, default=None):
    try:
        return json.loads(pathlib.Path(path).read_text(encoding="utf-8"))
    except Exception:  # noqa: BLE001
        return default


# ------------------------------------------------------------------ pure helpers
def parse_idle_lines(lines, child_kernel):
    """Return ordered idle events for `child_kernel` parsed from dev console lines.

    Pure function (offline red-first testable). A line is used only when it carries the
    structured F02R9B mirror_event JSON with status == 'idle' and sid == child_kernel.
    Unknown/absent -> [] (caller records null + reason, never a fabricated 0).
    """
    hits = []
    for ln, text in enumerate(lines):
        if "F02R9B" not in text or '"status":"idle"' not in text.replace(" ", ""):
            continue
        m = MIRROR_RE.search(text.rstrip("\r\n"))
        if not m:
            continue
        try:
            obj = json.loads(m.group(1))
        except Exception:  # noqa: BLE001
            continue
        if obj.get("stage") != "mirror_event":
            continue
        if obj.get("sid") != child_kernel:
            continue
        if obj.get("status") != "idle":
            continue
        t = obj.get("t")
        if isinstance(t, (int, float)) and not isinstance(t, bool):
            hits.append({"sid": child_kernel, "status": "idle", "t": float(t),
                         "line": ln + 1})
    return hits


def pair_sequence(terminal, idle):
    """Merge one terminal record and an optional idle record into one ordered sequence.

    Returns (sequence, paired). `paired` requires a usable terminal; idle may be None
    for a later `idle=null + null_reason` (no fail-open).
    """
    if not terminal or terminal.get("appended_at_ms") is None:
        return [], False
    seq = [{"type": "session.terminal", "t": float(terminal["appended_at_ms"]),
            "src": "truth.db", "reason": terminal.get("reason")}]
    paired = True
    if idle and idle.get("t") is not None:
        seq.append({"type": "session.status", "status": "idle",
                    "t": float(idle["t"]), "src": "frame_delta.log",
                    "line": idle.get("line")})
    seq.sort(key=lambda e: e["t"])
    return seq, paired


def state_for_reason(reason):
    """R13.5 reason -> P1 terminal-fact state vocabulary (interrupted == human abort)."""
    return "cancelled" if reason in ("interrupted", "cancelled") else "failed"


# ------------------------------------------------------------------ sources
def truth_terminal_rows():
    if not TRUTH_DB.is_file():
        return None, "truth_db_missing"
    try:
        con = sqlite3.connect("file:" + str(TRUTH_DB).replace("\\", "/") + "?mode=ro", uri=True)
    except Exception as exc:  # noqa: BLE001
        return None, "truth_db_open_error:%s" % str(exc)[:120]
    out = {}
    try:
        for (agg, seq, data, app) in con.execute(
                "select aggregate_id, seq, data, appended_at_ms from event "
                "where type='session.terminal'"):
            try:
                d = json.loads(data)
            except Exception:  # noqa: BLE001
                d = {}
            out[agg] = {"event_id": None, "terminal_seq": seq,
                        "reason": d.get("reason"),
                        "interrupt_id": d.get("interrupt_id"),
                        "final_message_id": d.get("final_message_id"),
                        "appended_at_ms": app}
    finally:
        con.close()
    return out, None


def discover_cases():
    cases = []
    for p in sorted(RAW_DIR.glob("p10_b_new_r135b_*.jsonl")):
        m = CASE_RE.match(p.name)
        if not m:
            continue
        cases.append((int(m.group(1)), p))
    cases.sort()
    return cases


def build(max_n=9):
    rows, terr = truth_terminal_rows()
    cases_out = []
    unpaired = []
    source = {"truth_db": {"path": str(TRUTH_DB), "exists": TRUTH_DB.is_file(),
                           "bytes": TRUTH_DB.stat().st_size if TRUTH_DB.is_file() else None,
                           "error": terr},
              "raw_dir": str(RAW_DIR), "raw_dir_exists": RAW_DIR.is_dir(),
              "out_dir": str(OUT_DIR), "out_dir_exists": OUT_DIR.is_dir()}
    if rows is None:
        return {"verdict": "UNDECIDABLE(no_single_source)", "reason": terr,
                "sources": source, "cases": [], "unpaired": []}
    source["truth_db"]["terminal_rows"] = len(rows)

    terminal_total = 0
    idle_total = 0
    for idx, jp in discover_cases():
        case = "p10_b_new_r135b_%d" % idx
        meta = read_json(jp, {}) or {}
        child_kernel = meta.get("child_kernel")
        child_cherry = meta.get("child_cherry")
        if not child_kernel:
            unpaired.append({"case": case, "reason": "child_kernel_missing_in_jsonl"})
            continue
        term = rows.get(child_kernel)
        if term:
            terminal_total += 1
        logp = jp.with_name(jp.name.replace(".jsonl", ".frame_delta.log"))
        idles = []
        if logp.is_file():
            try:
                text = logp.read_text(encoding="utf-8", errors="replace").splitlines()
            except Exception as exc:  # noqa: BLE001
                text = []
                unpaired.append({"case": case, "reason": "log_read_error:%s" % str(exc)[:100]})
            idles = parse_idle_lines(text, child_kernel)
        if idles:
            idle_total += 1
        tl = read_json(OUT_DIR / case / "timeline.json", {}) or {}
        rf = tl.get("renderer_flags") or {}
        seq, paired = pair_sequence(term, idles[0] if idles else None)
        if not paired:
            unpaired.append({"case": case, "reason": "terminal_row_missing",
                             "child_kernel": child_kernel})
            continue
        idle = idles[0] if idles else None
        if not idle:
            unpaired.append({"case": case, "reason": "idle_line_missing",
                             "child_kernel": child_kernel})
        cases_out.append({
            "case": case, "replay_index": len(cases_out) + 1, "source_case_number": idx,
            "child_kernel": child_kernel, "child_cherry": child_cherry,
            "terminal": {"reason": term.get("reason"),
                         "terminal_seq": term.get("terminal_seq"),
                         "appended_at_ms": term.get("appended_at_ms"),
                         "event_source": "truth.db:event.session.terminal"},
            "terminal_state": state_for_reason(term.get("reason")),
            "idle": ({"sid": idle["sid"], "t": idle["t"], "status": "idle",
                      "source": "frame_delta.log", "line": idle["line"]} if idle else None),
            "idle_null_reason": None if idle else "idle_line_missing",
            "sequence": seq,
            "paired": bool(paired),
            "r13_5b_renderer_flags": rf,
            "r13_5b_source_metrics": {"D_commit": meta.get("D_commit"),
                                      "D_DOM": meta.get("D_DOM"),
                                      "D_total": meta.get("D_total")},
        })
        if len(cases_out) >= max_n:
            break

    source["counts"] = {"cases_seen": len(discover_cases()),
                        "child_terminal_rows_matched": terminal_total,
                        "cases_with_child_idle": idle_total,
                        "paired_selected": len(cases_out)}
    rf_off = None
    for c in cases_out:
        if (c.get("r13_5b_renderer_flags") or {}).get("terminal_channel"):
            rf_off = (c["r13_5b_renderer_flags"]).get("terminal_channel")
            break
    verdict = ("REPLAY_CASES_READY" if len(cases_out) >= max_n
               else "UNDECIDABLE(no_single_source)")
    return {
        "round": "R16.5", "node": "N4e", "arm": "C4", "kind": "r13_5_replay_cases",
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "sources": source,
        "r13_5b_terminal_channel": rf_off,
        "limitation": ("R13.5b renderer_flags.terminal_channel='off' => replay answers "
                       "'event vocabulary vs current renderer' only; NOT same-stack paired; "
                       "NOT an R13.5 reproduction; NOT a product closure claim."),
        "n_target": max_n, "n_paired": len(cases_out),
        "verdict": verdict,
        "cases": cases_out, "unpaired": unpaired,
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=9)
    ap.add_argument("--out", default=str(REPLAY_DIR / "r13_5_replay_cases.json"))
    ns = ap.parse_args(argv)
    payload = build(ns.n)
    write_json(ns.out, payload)
    print(json.dumps({"verdict": payload["verdict"], "n_paired": payload["n_paired"],
                      "sources": payload["sources"], "out": ns.out},
                     ensure_ascii=False, indent=1))
    return 0 if payload["verdict"] == "REPLAY_CASES_READY" else 2


if __name__ == "__main__":
    raise SystemExit(main())

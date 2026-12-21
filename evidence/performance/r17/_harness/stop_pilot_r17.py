# -*- coding: utf-8 -*-
# -----------------------------------------------------------------------------
# R17 W13 SOURCE RESTORATION (2026-11-20)
# Origin: stop_pilot_r17.py.CORRUPT_20261120 (PowerShell GBK<->utf8 round-trip corruption).
# Structural restoration: newlines normalized (CRLF->LF), BOM stripped.
# The Chinese string literals in 5 prompt-builder functions were IRREVERSIBLY
# corrupted (mid-line quotes/parens eaten by GBK mis-decode). Those functions are
# restored as explicit stubs that raise RuntimeError; their original text exists
# only in the archived pyc / .CORRUPT. All other functions (run/poll/select/gate/
# heartbeat/etc.) are the original ASCII source and are intact.
# Authoritative executable for reference (NOT silently loaded):
#   __pycache__/stop_pilot_r17.cpython-313.pyc
#   pyc sha256 = 83ee14ce0b9fac29fd72a640409fc142bb10ae05cb921db65054920131567a8d
# NOT re-run live. Do not treat stubs as the original prompt text.
# Stubbed: def _gc, def tree_prompt_parallel, def tree_prompt_longwindow, def tree_prompt_longwindow_v2, def tree_prompt
# -----------------------------------------------------------------------------
"""R17-A W2 路 stop-pilot (same-round mid-build stop).

Hypothesis under test (Lead): while the root is still busy and the CURRENT round already
renders >=10 cluster nodes, stopping the root turn yields a terminal DOM flip in the SAME
round -> D_total is measurable on a representative tree.

Stop semantics being compared (UI evidence recorded, not assumed):
  * root-stop  : the composer pause control (`svg.lucide-circle-pause` -> abortAgentSession,
                 stop-all). The cluster ROOT node has NO terminate action by product rule
                 (root == main session itself), so this is the only root-level stop control.
  * child-stop : cluster node terminate action (`[data-cluster-action="terminate"]`) on a
                 still-busy descendant (same round, root not ended) -- control arm.

Four-valued verdict; device self-check; red-first for the gate predicate; code-level walls.
Writes only under test_reports/r17/**.
"""
from __future__ import annotations

import argparse
import asyncio
import contextlib
import json
import os
import sys
import time
import traceback

ROOT = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import build_tree_r17 as B  # noqa: E402  (sets env + imports common/probe)
import f02deep_common_r17 as L  # noqa: E402
import probe_r17 as P  # noqa: E402
import rp_v3 as rp  # noqa: E402  (R17-RERUN-V3 real-pointer arm; frozen-v1 semantics)

# R17-RERUN-V4 leaf GATE-PROBE (2026-11-22): total wall raised to 118s so a full
# GATE_BUDGET_S(60) gate window + FLIP_WATCH_S(30) observation fits inside the adapter
# case wall (120s). The gate budget is anchored at inject.ok (NOT run() start).
TOTAL_WALL_S = float(os.environ.get("R17_TOTAL_WALL_S", "118"))
STEP_WALL_S = 30.0
# R17-RERUN-V4 leaf P: phased injection. `probe_r17.inject_robust_v4` bounds its own
# pre-submit phases by INJ_TOTAL_WALL_S and reserves INJ_SUBMIT_RESERVE_S for the single
# submit attempt, so this outer step wall = INJ_TOTAL_WALL_S + 6s slack. Calibrated from the
# live measurement (see test_reports/r17_rerun_v4_20261122/_harness/measure_inject_timings.json
# and LEAF_P_TREE_INJECT_V4.md §5).
INJ_STEP_WALL_S = float(os.environ.get("R17_INJ_STEP_WALL_S",
                                       str(getattr(P, "INJ_TOTAL_WALL_S", 24.0) + 6.0)))
POLL_S = float(os.environ.get("R17_POLL_S", "0.4"))
LOOP_TAIL_S = float(os.environ.get("R17_LOOP_TAIL_S", "20"))
NODE_MIN = 10
LABEL_MIN = 2
# R17-CLEAN (2026-11-20): gate stability + refresh self-disturbance guard.
# GATE_ANALYSIS §3.5: GATE_STABLE_POLLS=3 (sustained window; matches the existing
# parallel-branch streak=3). Env-overridable for other arms.
GATE_STABLE_POLLS = max(1, int(os.environ.get("R17_GATE_STABLE_POLLS", "3")))
SUPPRESS_REFRESH_AFTER_BIG = os.environ.get("R17_SUPPRESS_REFRESH_AFTER_BIG", "0") == "1"

# ---- R17-RERUN-V4 leaf GATE-PROBE new knobs (all bounded / env-overridable) ----
# Gate budget from inject.ok. Calibration (GATE_ANALYSIS §3.5): root reaches 10 nodes at
# 22.1-31.0s (n=19, p50=24.9, max=43.3); 60s ~= 1.9x p95.
GATE_BUDGET_S = float(os.environ.get("R17_GATE_BUDGET_S", "60"))
# Per-poll hard timeout. A timeout is classified dom_error / cdp_error and NEVER counts
# as idle nor as tree evidence.
POLL_TIMEOUT_S = float(os.environ.get("R17_POLL_TIMEOUT_S", "12"))
POLL_ERROR_LIMIT = max(1, int(os.environ.get("R17_POLL_ERROR_LIMIT", "3")))
# Idle is a *sustained* condition, never a single not-busy poll (GATE_ANALYSIS §3.2).
IDLE_CONFIRM_POLLS = max(1, int(os.environ.get("R17_IDLE_CONFIRM_POLLS", "3")))
# IDLE_CONFIRM_S is UNCALIBRATED (GATE_ANALYSIS §3.5 / §5 item 1). Kept configurable and
# None by default: during the probe it is RECORDED ONLY and never used to stop the run.
_IDLE_CONFIRM_S_RAW = os.environ.get("R17_IDLE_CONFIRM_S")
IDLE_CONFIRM_S = (float(_IDLE_CONFIRM_S_RAW)
                  if _IDLE_CONFIRM_S_RAW not in (None, "") else None)
IDLE_CONFIRM_CALIBRATED = IDLE_CONFIRM_S is not None
# Bounded registry_ahead refresh: <=3 attempts with 1/2/4s backoff + 2 stable reads.
REFRESH_MAX = max(0, int(os.environ.get("R17_REFRESH_MAX", "3")))
REFRESH_BACKOFF_S = [1.0, 2.0, 4.0]
REFRESH_STABLE_READS = 2
# R17-RERUN-V4 leaf WINDOW (2026-11-23): calibrated terminal + flip time windows.
# Calibration source: test_reports/r17_rerun_v4_20261122/WINDOW_DIAG.md + window_diag.json
# (read-only join of the KEEPALIVE smoke stop_pilot.json with the per-offset kernel truth DB
#  + cherry agents.db -> kernel session map; n=14 root-stop attempts over smoke8E+8F).
#
# TERMINAL WAIT (kernel `session.terminal` append can lag the DOM flip):
#   measured terminal_delay_rel_ui (append time - DOM flip t_ui):
#     normal valid roots: -1.09s .. -0.27s (truth appends BEFORE the DOM flip; caught on
#                         the first read, so the wait is a no-op);
#     late roots:         +39.85s (8E S1-02) and +44.05s (8F S1-04) -- both reason=completed,
#                         cause=run_completed (root finishes its segmented keepalive bash +
#                         report naturally, so the terminal lands ~40-46s after the pause).
#   p95 (nearest-rank over the 11 measurable cases) = 44.05s; safety factor 1.5 =>
#     N_terminal = 44.05s * 1.5 = 66.1s -> default 66s. Early-exit on count>=1 keeps normal
#     valid roots at <0.5s. Always clamped to (deadline - now - 2s) so it cannot overrun the
#     120s adapter case wall.
TERMINAL_WAIT_S = float(os.environ.get("R17_TERMINAL_WAIT_S", "66"))
#
# FLIP WATCH (post-pause DOM)
#   R17-RERUN-V4 leaf WINDOW calibrated 41s from a ~32.6s late flip (8E S2-02) and a
#   projection-stale early-exit. The next smoke (8G) then produced a NEW late tail: S1-01
#   stayed readable for the whole 41s and its reveal at 42.06s was terminal -- i.e. the
#   genuine late-flip tail moved past the 41s window (RUN_WINDOW_REPORT.md §D and the
#   "next round" recommendation). leaf FLIP55 (2026-11-23) therefore raises the observation
#   ceiling to 55s so a flip that lands in (41s, 55s] is still recorded:
#     N_flip = 55s (upper bound of the >41..<=55 late-rescue band; early-exit on flip).
#   The window is still self-clamped to `deadline - FLIP_END_RESERVE_S` (see flip_watch_end),
#   so the 120s adapter case wall / 118s TOTAL_WALL_S are NOT extended by this change.
#   The unreadable early-exit is unchanged: >=FLIP_UNREADABLE_STREAK_MAX consecutive
#   unestablished reads after >=FLIP_UNREADABLE_MIN_S -> stop (a detachment/timeout streak
#   is stale, not late; a longer window cannot reveal a projection that never updates).
FLIP_WATCH_S = float(os.environ.get("R17_FLIP_WATCH_S", "55"))
FLIP_UNREADABLE_STREAK_MAX = max(1, int(os.environ.get("R17_FLIP_UNREADABLE_STREAK_MAX", "2")))
FLIP_UNREADABLE_MIN_S = float(os.environ.get("R17_FLIP_UNREADABLE_MIN_S", "6"))
# Gate budget reserve kept at the original 30s-flip + 10s slack (=40s) so raising the flip
# window does NOT shrink the 60s tree-gate budget; the flip watch self-clamps to the wall.
POST_GATE_RESERVE_S = float(os.environ.get("R17_POST_GATE_RESERVE_S", "40"))
# Leave room after the flip watch for the reveal probe + root_dom_at_end + terminal wait.
FLIP_END_RESERVE_S = float(os.environ.get("R17_FLIP_END_RESERVE_S", "10"))

# ---- YIELD-V4 (2026-11-23): duration compression + tree yie
# Calibration source: yield_diag_v4.py / YIELD_DIAG.md §1-2 over V8 (n=34).
# FS_ENTER_MIN: persistent [data-label] only renders in cluster fullscreen
# (probe_r17._fs_is_on / LabelLayer). V8 valid cases enter fullscreen at node=10
# and read label=3-4 one poll later; the failed gate cases never enter it because
# the entry condition needed node>=10 AND root_busy simultaneously. Entering at
# node>=FS_ENTER_MIN lets labels be ready before node hits NODE_MIN(=10):
#   FS_ENTER_MIN = 4  (= 0.4 x NODE_MIN; labels need >=2, margin >=2).
FS_ENTER_MIN = int(os.environ.get("R17_FS_ENTER_MIN", "4"))
# NUDGE_AT_S / NUDGE_MAX: bounded one-shot fan-out nudge for a root that never
# went busy and rendered <=1 node (no fan-out). V8 fan-out evidence: 6/8 analysed
# roots fired 4 task calls in round 1, so this is a SAFETY NET, bounded to
# NUDGE_MAX sends (each a single trusted-pointer submit; never a second submit
# after an existing submit). NUDGE_AT_S = 16s (inject.ok-anchored) ~= the p50 tree
# build time (24.9s, GATE_ANALYSIS §3.5) minus one build margin.
NUDGE_AT_S = float(os.environ.get("R17_NUDGE_AT_S", "16"))
NUDGE_MAX = max(0, int(os.environ.get("R17_NUDGE_MAX", "1")))
# DOM_ERROR_STREAK_MAX: sustained read_layout timeouts (renderer main-thread
# block) while node<tree_min cannot ever gate; bound the time cost instead of
# running the full GATE_BUDGET_S. V8: S6-01/S7-02/S5-01 hit >=3 in a row.
DOM_ERROR_STREAK_MAX = max(1, int(os.environ.get("R17_DOM_ERROR_STREAK_MAX", "3")))
# GATE_TERMINAL_EARLY_EXIT: if the root truth is ALREADY terminal (completed or
# failed) and the DOM node count is below tree_min, the gate can never fire; stop
# early (classification is unchanged -> falls through to the same `not gate`
# branch). Saves ~30-40s per such case.
GATE_TERMINAL_EARLY_EXIT = os.environ.get("R17_GATE_TERMINAL_EARLY_EXIT", "1") == "1"

# ---- R17-RERUN-V4 KEEPALIVE (2026-11-23): root post-fanout keepalive ----
# Root cause (evidence: R17_YIELD_SMOKE8D S1-03): the tree built (node_count=14,
# label_count=4, db_nodes=14) but root_busy=false / busy_n=0 on all 45 polls and
# pause was absent 45/45. The root ran its post-fanout `ping -n 1` (~1s) then wrote
# its 3 report segments, so the streaming/pause window was too short for the gate
# (GATE_STABLE_POLLS=3 sustained polls of big_gate AND root_busy AND pause present).
#
# Calibration: N = gate-needed minimum streaming window (measured) x safety factor
#   * measured: root reaches 10 nodes at 22-31s (GATE_ANALYSIS §3.5, n=19, p50=24.9);
#   * fullscreen enter (budget 8s) + [data-label] fill (~1 poll);
#   * 3 stable polls at POLL_S=0.4 (~1.2s) + per-poll pause probe (~0.4s each);
#   => minimum post-fanout streaming window ~= 12-15s.
#   Windows `ping -n N 127.0.0.1` sends N echo requests at ~1s interval, so
#   `ping -n 25` spends ~24s inside the bash tool (root stays busy/streaming the
#   whole time). 24s ~= 1.6-2.0x the calibrated minimum => default 25.
# Env overrides: R17_ROOT_KEEPALIVE_N (clamped 2..120; 0/absent -> default);
# R17_ROOT_KEEPALIVE_STYLE = single (default) | segmented (3 bounded short pings).
DEFAULT_ROOT_KEEPALIVE_N = 25
ROOT_KEEPALIVE_MIN = 2
ROOT_KEEPALIVE_MAX = 120
ROOT_KEEPALIVE_SEGMENTS = 3  # bounded segment count for the "segmented" variant


def _resolve_root_keepalive_n(default=DEFAULT_ROOT_KEEPALIVE_N):
    raw = os.environ.get("R17_ROOT_KEEPALIVE_N")
    try:
        n = int(str(raw).strip()) if raw not in (None, "") else int(default)
    except (TypeError, ValueError):
        n = int(default)
    return max(ROOT_KEEPALIVE_MIN, min(ROOT_KEEPALIVE_MAX, n))


def _resolve_root_keepalive_style():
    style = (os.environ.get("R17_ROOT_KEEPALIVE_STYLE") or "single").strip().lower()
    return style if style in ("single", "segmented") else "single"


# ---- R17-RERUN-V4 leaf GATE-PROBE2 (2026-11-22): inner-step classification ----
# Every inner call that used to surface as a bare asyncio.TimeoutError (and was then
# relabelled `probe_total_wall_exceeded` / guessed as `inner_timeout_mislabel` by main())
# now goes through `_step`, which records {step, retry_n, kind} and raises StepFailure.
# Retries are BOUNDED and each attempt is capped by the remaining case budget, so an
# inner step can never eat through the real 118s wall.
STEP_RETRIES = max(0, int(os.environ.get("R17_STEP_RETRIES", "2")))
CDP_OPEN_TIMEOUT_S = float(os.environ.get("R17_CDP_OPEN_TIMEOUT_S", "20"))
CDP_OPEN_RETRIES = max(0, int(os.environ.get("R17_CDP_OPEN_RETRIES", "2")))
STEP_EVENTS_MAX = max(10, int(os.environ.get("R17_STEP_EVENTS_MAX", "200")))
STEP_KINDS = ("step_timeout", "cdp_error", "dom_error")
# Coarse gate_class for a failed inner step; GATE_CLASSES is NOT extended (frozen).
STEP_GATE_CLASS = {"cdp_error": "cdp", "dom_error": "dom", "step_timeout": "wall"}


# R17-RERUN-V4 GATE-PROBE: gate_class / gate_subreason vocabulary (frozen set).
GATE_CLASSES = ("root_idle", "root_completed", "root_failed", "root_k_pending",
                "gate_tree", "gate_pause", "dom", "tui", "cdp", "wall")
_PARTIAL = {"rec": None}


def _rp_gate_ok(step) -> bool:
    """R17-RERUN-V3 real-pointer gate for one KPI step (select / action / confirm / pause)."""
    step = step or {}
    return bool(
        step.get("ok")
        and int(step.get("trusted_n") or 0) >= 2
        and ((step.get("hit") or {}).get("inAnchor") is True))


def _rp_gate_verdict(step) -> str:
    """trusted evidence missing -> UNDECIDABLE; trusted but off-anchor/anchor missing -> BLOCKED."""
    step = step or {}
    if int(step.get("trusted_n") or 0) < 2:
        return "UNDECIDABLE"
    if ((step.get("hit") or {}).get("inAnchor") is not True):
        return "BLOCKED"
    return "UNDECIDABLE"


async def _pick_confirm_selector(cdp):
    """Read the live DOM to pick the terminate confirm target (no blind guess).

    Prefer `[data-terminate-confirm="true"]`; if it is absent, fall back to the
    `[data-terminate-entry="true"]` surface inside the terminate modal. Returns the
    selector string, or None when neither exists.
    """
    js = r"""(()=>{
      const c=document.querySelector('[data-terminate-confirm="true"]');
      if(c) return {sel:'[data-terminate-confirm="true"]',which:'confirm'};
      const e=document.querySelector('[data-terminate-entry="true"]');
      if(e) return {sel:'[data-terminate-entry="true"]',which:'entry'};
      return {sel:null,modal:!!document.querySelector('[data-terminate-modal="true"]')};
    })()"""
    try:
        r = await cdp.eval(js, timeout=4) or {}
    except Exception:  # noqa: BLE001
        return None
    return r.get("sel")


def _pre_arg(name, default=None):
    argv = sys.argv[1:]
    if name in argv:
        i = argv.index(name)
        if i + 1 < len(argv):
            return argv[i + 1]
    return default


ARM = (_pre_arg("--arm", "clean") or "clean").strip().lower()
ARM_ROOT = os.path.join(ROOT, "test_reports", "r17", "arms", ARM)
# R17-RERUN leaf A (2026-11-22): same env-honoring fix as build_tree_r17.py:48 — the arm
# profile DB is passed via R155F_AGENTS_DB (`userData-70` for dev-70). Used only by the
# `resolve_root_cherry` structural fallback; gate predicates unchanged.
CHERRY_DB = (os.environ.get("R155F_AGENTS_DB")
             or os.path.join(ARM_ROOT, "userData", "Data", "agents.db"))
RUNTIME_PORTS = os.path.join(ROOT, "test_reports", "runtime_ports_%s.json" % L.INSTANCE)


def _prog(event, **kw):
    line = "PROGRESS " + json.dumps(
        {"ts": time.strftime("%Y-%m-%dT%H:%M:%S"), "event": event, **kw}, ensure_ascii=False)
    print(line, flush=True)
    p = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if p:
        try:
            with open(p, "a", encoding="utf-8") as fh:
                fh.write(line + "\n")
        except OSError:
            pass



def resolve_root_cherry(root_k):
    """Disambiguate the cherry root for a kernel session id.

    agents.db can hold more than one cherry row for the same agent_session_id (the isolated
    kernel re-creates a root; the mirror then keeps both). The authoritative cluster ROOT is
    the row with no parent_session_id and the largest subtree.
    """
    import sqlite3
    try:
        con = sqlite3.connect("file:%s?mode=ro" % CHERRY_DB.replace("\\", "/"), uri=True)
    except Exception:  # noqa: BLE001
        return None, {"error": "db_open_failed"}
    try:
        rows = list(con.execute(
            "SELECT id,parent_session_id FROM sessions WHERE agent_session_id=?", (root_k,)))
        if not rows:
            return None, {"rows": 0}
        cands = [r[0] for r in rows if not r[1]] or [r[0] for r in rows]
        best, best_n = None, -1
        detail = []
        for cid in cands:
            sub = list(con.execute(
                "WITH RECURSIVE t(id,parent) AS (SELECT id,parent_session_id FROM sessions WHERE id=? "
                "UNION ALL SELECT s.id,s.parent_session_id FROM sessions s JOIN t ON s.parent_session_id=t.id) "
                "SELECT id FROM t", (cid,)))
            detail.append({"cherry": cid, "subtree": len(sub)})
            if len(sub) > best_n:
                best, best_n = cid, len(sub)
        return best, {"rows": len(rows), "candidates": detail, "picked": best}
    except Exception as exc:  # noqa: BLE001
        return None, {"error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    finally:
        con.close()



async def resolve_root_from_dom(cdp, budget_s=12.0):
    """The cluster panel renders the active session's current round; its depth-0 node is the
    authoritative UI root. (agents.db can hold a stray duplicate row for the same kernel id,
    so a kernel->cherry map alone mis-resolves the root.)"""
    end = time.monotonic() + budget_s
    last = {}
    while time.monotonic() < end:
        try:
            await L.ensure_panel_open(cdp, 3)
        except Exception:  # noqa: BLE001
            pass
        try:
            dom = await L.snap(cdp) or {}
        except Exception:  # noqa: BLE001
            dom = {}
        nodes = dom.get("nodes") or []
        roots = [n for n in nodes if str(n.get("depth")) == "0" and n.get("id")]
        last = {"node_count": dom.get("nodeCount"), "roots": [n.get("id") for n in roots]}
        if roots:
            return sorted(roots, key=lambda n: str(n.get("id")))[-1].get("id"), last
        await asyncio.sleep(0.4)
    return None, last



def root_last_status_reason(root_k):
    try:
        rows = L._truth_events_by_type(root_k, "session.status", limit=5) or []
    except Exception:  # noqa: BLE001
        return None
    for r in reversed(rows):
        d = r.get("data") or {}
        if d.get("reason") or d.get("status") == "idle":
            return {"status": d.get("status"), "reason": d.get("reason")}
    return None


def _gc(k, j, nonce, ping_n):
    raise RuntimeError("R17 W13 SOURCE-RESTORED-STUB: original string literal corrupted by PS GBK round-trip; recover from .CORRUPT_20261120 or archived pyc")
async def _heartbeat_loop():
    while True:
        _prog("hb")
        await asyncio.sleep(5)


def tree_prompt_parallel(nonce, ping_n=1, c3_tail_n=20):
    raise RuntimeError("R17 W13 SOURCE-RESTORED-STUB: original string literal corrupted by PS GBK round-trip; recover from .CORRUPT_20261120 or archived pyc")
def tree_prompt_longwindow(nonce, leaf_ping_n=10, root_ping_n=70, summary_chars=1800):
    raise RuntimeError("R17 W13 SOURCE-RESTORED-STUB: original string literal corrupted by PS GBK round-trip; recover from .CORRUPT_20261120 or archived pyc")
def tree_prompt_longwindow_v2(nonce, leaf_ping_n=10, root_ping_n=70, summary_chars=1800):
    raise RuntimeError("R17 W13 SOURCE-RESTORED-STUB: original string literal corrupted by PS GBK round-trip; recover from .CORRUPT_20261120 or archived pyc")
def tree_prompt(nonce, ping_n=8, c3_tail_n=20):
    # R17-RERUN-V3: the source string was unrecoverable (GBK round-trip corruption), so this
    # delegates to the intact build_tree_r17 implementation (same prompt family) instead of
    # raising. c3_tail_n is kept only for signature compatibility with the old stub.
    return B.tree_prompt(nonce, ping_n)


def tree_prompt_v3(nonce, ping_n, children=4):
    """R17-RERUN-V3 tree prompt. Pure string generation (bounded `for`, no sleep).

    Goal: a representative tree (1 root + `children` children + 2 grandchildren each)
    must be visible at the DOM gate while the root is still streaming, so the composer
    pause (stop-all) stays available. Root-stop uses children=4 (1+4+8 = 13 sessions,
    margin above the 10-node gate); child-stop keeps children=3 (P5 3-child semantics).

      * root: real task(general), SEQUENTIALLY `children` children C1..Cn;
      * each child: SEQUENTIALLY 2 grandchildren G1/G2 running
        `ping -n <ping_n> 127.0.0.1`, replying only `OK-C<k>G<j>-<nonce>`;
      * after all children return, the root FIRST runs one `bash ping -n 1 127.0.0.1`
        turn, then writes the final report in 3 segments (each >=400 chars, listing the
        OK lines of its assigned children) to keep streaming and give node registration
        time (s1r6: root went idle before the tree filled).

    Root-stop uses ping_n=1 (fast grandchildren); child-stop uses leaf_ping_n (default
    25) so the selected child stays busy. `nonce` is on the first line for
    wait_nonce_sessions. No sleep / no unbounded loop.
    """
    parts = []
    parts.append(
        "nonce=" + nonce + "\n"
        "你现在必须真实调用 task 工具（subagent_type=general）。树构建阶段禁止只回复计划、"
        "禁止解释、禁止自己执行 bash。按顺序一次调用一个，等上一个返回后再调用下一个，共 "
        f"{children} 个：\n")
    for k in range(1, children + 1):
        parts.append(
            f"{k}) description=TREE-C{k}-{nonce}，subagent_type=general，"
            f"其 prompt 必须逐字使用下面的【P{k}】：\n"
            f"【P{k}】\n"
            f"你是中间代理 C{k}。现在必须真实调用 task 工具（subagent_type=general），"
            f"按顺序调用 2 个下级 subagent（G1/G2），一次一个，等上一个返回后再调用下一个"
            f"（禁止只回复计划）：\n"
            f"1) description=TREE-K{k}G1-{nonce}，subagent_type=general，prompt=『请执行 bash 命令 "
            f"ping -n {ping_n} 127.0.0.1，完成后只回复 OK-C{k}G1-{nonce}。立刻执行。』\n"
            f"2) description=TREE-K{k}G2-{nonce}，subagent_type=general，prompt=『请执行 bash 命令 "
            f"ping -n {ping_n} 127.0.0.1，完成后只回复 OK-C{k}G2-{nonce}。立刻执行。』\n"
            f"两个都返回后，用一句话汇报 OK-C{k}G1-{nonce} 与 OK-C{k}G2-{nonce}，然后结束。\n"
            f"【P{k} 结束】\n")
    # child indices for the 3 report segments (contiguous; segment 1..2 single child,
    # last segment covers the remainder). Bounded by `children` (3 or 4 in practice).
    if children >= 4:
        groups = [[1], [2], list(range(3, children + 1))]
    else:
        groups = [[k] for k in range(1, children + 1)]
        groups += [[] for _ in range(3 - len(groups))]
    parts.append(
        f"{children} 个 child 全部返回后，你必须先自己真实执行一次 bash 命令 "
        "ping -n 1 127.0.0.1（只执行一次），收到结果后再开始写最终汇报。\n"
        "最终汇报必须分 3 段输出，每段正文不少于 400 字符（≥400 字符），"
        "每段逐条列出对应 child 的 2 条 OK 行并写段内总结，段与段之间不要合并：\n")
    for s in range(3):
        grp = groups[s]
        seg_lines = []
        for k in grp:
            seg_lines.append(f"OK-C{k}G1-{nonce}")
            seg_lines.append(f"OK-C{k}G2-{nonce}")
        label = "、".join("C%d" % k for k in grp) if grp else "（无）"
        parts.append(
            f"第 {s + 1} 段（对应 child {label}，不少于 400 字符）：\n"
            + ("\n".join(seg_lines) + "\n" if seg_lines else "")
            + "逐条复述上面的 OK 行并各加一句说明，然后写段内总结。\n")
    parts.append(f"nonce={nonce}\n")
    return "".join(parts)


def tree_prompt_parallel_v4(nonce, ping_n, children=4, root_keepalive_n=None,
                            root_keepalive_style="single"):
    """R17-RERUN-V4 leaf P tree prompt: ONE-ROUND CONCURRENT fan-out. Pure string.

    Why this shape: v3 asked the root to call children strictly one-at-a-time and each
    child to call its 2 grandchildren one-at-a-time (sequential tree). The 10-node gate
    therefore depended on serial round-trips and the root often went idle before the
    tree filled (N21V6 `tree_short_model` 7/32). The new kernel already supports
    concurrent `task` calls inside a single round (recorded in
    `modules/模块i_EurekaProkaryon/session/test_a1_model.py`: 3/6/8 parallel task calls,
    no cap/drop), so the prompt now demands real fan-out:

      * root: in ONE reply, fire all `children` task calls at once (never "wait for the
        previous one to come back"); only describe/self-execute is forbidden;
      * each child: in ONE reply, fire its 2 grandchildren (G1/G2) at once, each running
        `ping -n <ping_n> 127.0.0.1`;
      * after ALL tasks return, the root FIRST runs a CONFIGURABLE post-fanout bash
        keepalive (`ping -n <root_keepalive_n> 127.0.0.1`, default 25 ~= 24s busy) so
        the streaming/pause window stays open for the gate (GATE_STABLE_POLLS=3), then
        writes the final report in 3 segments (each >=400 chars, listing the OK lines of
        its assigned children) to keep streaming and keep the pause present.
        `root_keepalive_style="segmented"` instead issues ROOT_KEEPALIVE_SEGMENTS (3)
        bounded short pings (`ping -n <n//3>`) to keep streaming segmented but
        continuous. Both variants are bounded (no unbounded loop); the default is a
        single `ping -n 25`.

    Calibration: children=4 -> 1 root + 4 children + 8 grandchildren = 13 sessions,
    i.e. 3 nodes of margin above the 10-node gate (NODE_MIN=10). children is bounded to
    3..6 so a caller can trade tree size against turn budget. The `root_keepalive_n`
    calibration (N = gate-needed minimum streaming window x safety factor) is documented
    at the module-level KEEPALIVE block near DEFAULT_ROOT_KEEPALIVE_N.

    `nonce` is on the first line for `wait_nonce_sessions`. Bounded `for` only: no sleep,
    no unbounded loop, no network.
    """
    children = max(3, min(6, int(children or 4)))
    parts = []
    parts.append(
        "nonce=" + nonce + "\n"
        "【硬性要求】你现在必须真实调用 task 工具（subagent_type=general），并且**必须在同一轮回复中"
        f"一次性并发发出 {children} 个 task 调用**——所有 task 调用写在同一轮里同时发出。"
        "禁止只回复计划、禁止解释、禁止自己执行 bash；"
        "**禁止「等上一个返回后再发下一个」**（那是顺序树，本用例明确不接受）；"
        f"总共 {children} 个，description 分别为：\n")
    for k in range(1, children + 1):
        parts.append(
            f"{k}) description=TREE-C{k}-{nonce}，subagent_type=general，"
            f"其 prompt 必须逐字使用下面的【P{k}】：\n"
            f"【P{k}】\n"
            f"你是中间代理 C{k}。你必须在同一轮回复中**一次性并发发出 2 个 task 调用**"
            f"（subagent_type=general，G1/G2 写在同一轮里同时发出），"
            f"**禁止「等上一个返回后再发下一个」**，禁止只回复计划，禁止自己执行 ping：\n"
            f"1) description=TREE-K{k}G1-{nonce}，subagent_type=general，prompt=『请执行 bash 命令 "
            f"ping -n {ping_n} 127.0.0.1，完成后只回复 OK-C{k}G1-{nonce}。立刻执行。』\n"
            f"2) description=TREE-K{k}G2-{nonce}，subagent_type=general，prompt=『请执行 bash 命令 "
            f"ping -n {ping_n} 127.0.0.1，完成后只回复 OK-C{k}G2-{nonce}。立刻执行。』\n"
            f"两个 task 都返回后，用一句话汇报 OK-C{k}G1-{nonce} 与 OK-C{k}G2-{nonce}，然后结束。\n"
            f"【P{k} 结束】\n")
    # Child indices for the 3 report segments (contiguous; last segment covers the rest).
    # Bounded by `children` (3..6). Report segments MAY wait for task returns (that is the
    # post-fanout phase); the fan-out phase itself must not.
    if children >= 4:
        groups = [[1], [2], list(range(3, children + 1))]
    else:
        groups = [[k] for k in range(1, children + 1)]
        groups += [[] for _ in range(3 - len(groups))]
    if root_keepalive_n is None:
        root_keepalive_n = DEFAULT_ROOT_KEEPALIVE_N
    root_keepalive_n = max(ROOT_KEEPALIVE_MIN,
                           min(ROOT_KEEPALIVE_MAX, int(root_keepalive_n)))
    if root_keepalive_style == "segmented":
        _seg_n = max(ROOT_KEEPALIVE_MIN,
                     root_keepalive_n // ROOT_KEEPALIVE_SEGMENTS)
        _ka = []
        for _s in range(ROOT_KEEPALIVE_SEGMENTS):
            _ka.append(
                f"第 {_s + 1} 次：真实执行一次 bash 命令 "
                f"ping -n {_seg_n} 127.0.0.1，收到结果后立刻发起下一次（不要写汇报）。\n")
        keepalive_demand = (
            f"{children} 个 child 全部返回后，你必须先自己连续真实执行 "
            f"{ROOT_KEEPALIVE_SEGMENTS} 次 bash 命令（有界、共 "
            f"{ROOT_KEEPALIVE_SEGMENTS} 次），每次都等结果返回后再发起下一次，"
            "全部完成后才开始写最终汇报：\n" + "".join(_ka))
    else:
        keepalive_demand = (
            f"{children} 个 child 全部返回后，你必须先自己真实执行一次 bash 命令 "
            f"ping -n {root_keepalive_n} 127.0.0.1（只执行一次、有界，"
            "等待其完整返回），收到结果后再开始写最终汇报。\n")
    parts.append(
        keepalive_demand
        + "最终汇报必须分 3 段输出，每段正文不少于 400 字符（≥400 字符），"
        "每段逐条列出对应 child 的 2 条 OK 行并写段内总结，段与段之间不要合并：\n")
    for s in range(3):
        grp = groups[s]
        seg_lines = []
        for k in grp:
            seg_lines.append(f"OK-C{k}G1-{nonce}")
            seg_lines.append(f"OK-C{k}G2-{nonce}")
        label = "、".join("C%d" % k for k in grp) if grp else "（无）"
        parts.append(
            f"第 {s + 1} 段（对应 child {label}，不少于 400 字符）：\n"
            + ("\n".join(seg_lines) + "\n" if seg_lines else "")
            + "逐条复述上面的 OK 行并各加一句说明，然后写段内总结。\n")
    parts.append(f"nonce={nonce}\n")
    return "".join(parts)


def tree_prompt_nudge(nonce, children=4):
    """YIELD-V4 bounded one-shot fan-out nudge prompt (pure string).

    Sent ONCE via the real pointer when the root never went busy and rendered <=1
    node (no fan-out). Mirrors the `tree_prompt_parallel_v4` fan-out demand but is
    short: a correction, not a full tree spec. `children` is bounded 3..6.
    """
    children = max(3, min(6, int(children or 4)))
    return (
        "nonce=" + nonce + "\n"
        "【纠正】你上一轮没有真实调用 task 工具。请立刻在**同一轮回复中一次性并发发出 "
        f"{children} 个 task 调用**（subagent_type=general，description 依次为 "
        f"TREE-C1-{nonce} … TREE-C{children}-{nonce}）。每个 child 的 prompt 要求它在"
        "同一轮并发发出 2 个 task（subagent_type=general），各执行 bash 命令 "
        "ping -n 1 127.0.0.1。禁止只回复计划，禁止自己执行 bash，禁止等上一个返回再发下一个。"
        "立刻发出。\n"
        "nonce=" + nonce + "\n")


ENUM_IDS_JS = r"""(()=>{const s=new Set();
for(const a of ['data-cluster-node','data-cluster-render-node']){
  document.querySelectorAll('['+a+']').forEach(e=>{const v=e.getAttribute(a);if(v)s.add(v);});}
return Array.from(s);})()"""

ROOT_TERM_JS = r"""(()=>{const id=%s;
const n=document.querySelectorAll('[data-cluster-action="terminate"][data-cluster-action-target="'+id+'"]').length;
const b=document.querySelector('[data-cluster-action="terminate"][data-cluster-action-target="'+id+'"]');
return {count:n,disabled:b?!!b.disabled:null,text:b?String(b.textContent||'').slice(0,40):null};})()"""

# R17-RERUN-V3: RETIRED from the KPI path. Old R17 used this DOM `b.click()`
# (isTrusted=false synthetic click) -- ruled a methodology error. Kept ONLY as a
# contrast reference; MUST NOT be called on any KPI path. The KPI root-stop action
# goes through `rp.real_click(cdp, rp.PAUSE_SEL)` (CDP trusted pointer).
PAUSE_JS_CONTRAST_ONLY = r"""(()=>{const s=document.querySelector('svg.lucide-circle-pause');
let b=s? s.closest('button') : null;
if(!b){b=document.querySelector('[data-testid*="pause"],[aria-label*="暂停"],[aria-label*="Pause"]');}
if(!b)return {ok:false,reason:'no_pause_control'};
const t=performance.timeOrigin+performance.now();const d=!!b.disabled;b.click();
return {ok:true,t_stop:t,disabled:d,aria:b.getAttribute('aria-label')||null};})()"""

# Read-only availability probe (never clicks). During task-tool-wait the composer shows
# send (canAbort=false => no pause); it flips to pause while the root is streaming.
PAUSE_PROBE_JS = r"""(()=>{const s=document.querySelector('svg.lucide-circle-pause');
let b=s? s.closest('button') : null;
if(!b){b=document.querySelector('[data-testid*="pause"],[aria-label*="暂停"],[aria-label*="Pause"]');}
return {present:!!b,disabled:b?!!b.disabled:null,aria:b?(b.getAttribute('aria-label')||null):null};})()"""


def _kernel_new_count(since_ms):
    """R17-A3 W12 (D-T2 instrument fix): count kernel sessions created since injection.

    The panel snapshot can lag the kernel by seconds; agents.db flushes even later, so the
    original "refresh when db_nodes>=10" never fires during the build. The kernel's
    `session.created` rows are immediate and authoritative -> use them to decide when a
    view-only close->open re-fetch is warranted. Opt-in via R17_PANEL_REFRESH=kernel.
    """
    try:
        rows = L.kernel_sessions(300) or []
    except Exception:  # noqa: BLE001
        return None
    n = 0
    for s in rows:
        created = int(((s.get("time") or {}).get("created")) or 0)
        if created and created >= int(since_ms) - 3000:
            n += 1
    return n


async def _truth_terminal(root_k):
    try:
        rows = L._truth_events_by_type(root_k, "session.terminal", limit=10) or []
    except Exception as exc:  # noqa: BLE001
        return {"count": None, "null_reason": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
    out = {"count": len(rows), "events": []}
    for r in rows:
        d = r.get("data") or {}
        out["events"].append({"reason": d.get("reason"), "terminal_id": d.get("terminal_id"),
                              "terminal_seq": d.get("terminal_seq"),
                              "error_code": d.get("error_code"), "interrupt_id": d.get("interrupt_id")})
    return out


async def _truth_terminal_wait(root_k, want=1, budget_s=None, deadline=None, read=None):
    """R17-A3 W12 / leaf WINDOW: bounded, event-driven wait for the terminal append.

    The DOM flip is observed in the renderer; `session.terminal` is appended by the kernel
    later (measured: <=1.2s normally, but up to ~44s after the flip when the root finishes
    a long keepalive tool naturally -> `completed`). The budget defaults to the calibrated
    TERMINAL_WAIT_S (p95*1.5, see module constant), early-exits the moment count>=want, and
    is clamped to `deadline-now-2s` so it can never overrun the 120s adapter case wall.
    `read` is injectable so redfirst_window_v4.py can exercise the wait offline.
    """
    cap = TERMINAL_WAIT_S if budget_s is None else float(budget_s)
    if deadline is not None:
        cap = min(cap, max(1.0, deadline - time.monotonic() - 2.0))
    read_fn = read or _truth_terminal
    t0 = time.monotonic()
    last = await read_fn(root_k)
    while time.monotonic() - t0 < cap and (last.get("count") or 0) < want:
        await asyncio.sleep(0.2)
        last = await read_fn(root_k)
    last["waited_ms"] = round((time.monotonic() - t0) * 1000, 1)
    last["terminal_wait_ms"] = round(cap * 1000, 1)      # budget actually granted
    last["terminal_delay_ms"] = last["waited_ms"]        # how long the terminal took (<= cap)
    return last


def flip_read_established(dom):
    """True iff a root_dom_trail_js read actually landed (t_page is computed unconditionally
    on a successful eval). A None/absent t_page means the eval timed out / the page detached
    -> the live projection is unreadable at that instant (NOT a late flip). Pure."""
    return isinstance(dom, dict) and dom.get("t_page") is not None


def flip_unreadable_exit(streak, limit, elapsed_s, min_s):
    """Early-exit the flip watch on a sustained unreadable streak (projection-stale).

    Only fires after >=`limit` consecutive unestablished reads AND >=`min_s` elapsed, so a
    couple of transient nulls at t=0 cannot truncate a genuinely-late flip. Pure; used by
    redfirst_window_v4.py. A non-fire keeps the normal (bounded) window.
    """
    return (int(streak or 0) >= int(limit or 1)
            and float(elapsed_s or 0.0) >= float(min_s or 0.0))


# ---- R17-RERUN-V4 leaf FLIP55 (2026-11-23): 41s -> 55s flip window (pure helpers) ----
def flip_watch_end(observe_started, deadline, watch_s=None):
    """Bounded end of the flip watch: min(observe + watch_s, deadline - FLIP_END_RESERVE_S).

    Pure. `watch_s` defaults to the module FLIP_WATCH_S (55). The deadline clamp is the
    code-level wall: raising the observation ceiling can never push a case past
    TOTAL_WALL_S / the adapter case wall, it only widens the window when there is room.
    """
    w = FLIP_WATCH_S if watch_s is None else float(watch_s)
    return min(float(observe_started) + w, float(deadline) - FLIP_END_RESERVE_S)


def flip_observed_within(flip_at_s, window_s):
    """Pure: was the flip timestamp recorded inside `window_s`? None (no flip) -> False."""
    if flip_at_s is None:
        return False
    try:
        return float(flip_at_s) <= float(window_s) + 1e-9
    except (TypeError, ValueError):
        return False


def flip_late_rescued(flip_at_s, prev_window_s=41.0, window_s=None):
    """Pure: True iff a flip landed in (prev_window_s, window_s] -- the late-rescue band.

    `None` when no flip was recorded (not applicable), never True. `window_s` defaults to
    FLIP_WATCH_S. This is a REPORTING label only; the frozen valid predicate is untouched.
    """
    if flip_at_s is None:
        return None
    w = FLIP_WATCH_S if window_s is None else float(window_s)
    try:
        return bool(float(prev_window_s) < float(flip_at_s) <= w + 1e-9)
    except (TypeError, ValueError):
        return None


def _dom_succeeded_text(dom):
    """Join the DOM terminal-relevant attrs (state / activity / node_terminal)."""
    if not isinstance(dom, dict):
        return ""
    return " ".join(str(dom.get(k) or "") for k in ("state", "activity", "node_terminal"))


def dom_succeeded_vs_interrupted(*, t_ui, dom_end, timeline, terminal_reason):
    """Pure: kernel<->DOM disagreement label for a root whose DOM ended `succeeded`.

    True iff NO DOM flip was recorded (`t_ui is None`), the DOM terminal attrs (end read or
    any timeline sample) show `succeeded`, and the kernel terminal reason is
    `interrupted`/`cancelled`. `succeeded` is never a stop terminal (FLIP_POLICY
    never_terminal), so such a sample must stay invalid; this label just names the shape
    instead of leaving it as a bare `dom_flip_missing` (REPORTING only).
    `completed` is the separate natural-completion bucket, NOT this label.
    """
    if t_ui is not None:
        return False
    if str(terminal_reason or "") not in ("interrupted", "cancelled"):
        return False
    if "succeeded" in _dom_succeeded_text(dom_end):
        return True
    for row in (timeline or []):
        if isinstance(row, dict) and "succeeded" in _dom_succeeded_text(row):
            return True
    return False


# ---------------------------------------------------------------------------
# R17-RERUN-V4 leaf GATE-PROBE offline-testable gate primitives.
# These are pure (no I/O) so redfirst_gate_v4.py can exercise them without a stack.
# ---------------------------------------------------------------------------
def idle_eligible(*, root_k, seen_busy_after_inject, root_busy_now,
                  idle_streak, idle_span_s, idle_confirm_polls, idle_confirm_s):
    """Sustained-idle precondition guard (GATE_ANALYSIS §3.2).

    Returns (eligible, why). `root_k` pending NEVER counts as idle; a single not-busy
    poll NEVER counts; busy NEVER counts. When `idle_confirm_s` is None it is
    uncalibrated and the caller must record-only (not stop).
    """
    if not root_k:
        return False, "root_k_pending"
    if not seen_busy_after_inject:
        return False, "no_busy_seen"
    if root_busy_now:
        return False, "still_busy"
    if int(idle_streak or 0) < int(idle_confirm_polls or 0):
        return False, "idle_streak_lt_%d" % int(idle_confirm_polls or 0)
    if idle_confirm_s is not None and float(idle_span_s or 0.0) < float(idle_confirm_s):
        return False, "idle_span_lt_%ss" % idle_confirm_s
    return True, "eligible"


# ---- YIELD-V4 offline-testable gate primitives (pure; redfirst_yield_v4.py) ----
def gate_early_exit_eligible(*, enabled, root_k, root_busy, node_count,
                             elapsed_s, min_elapsed_s, truth_cls, tree_min):
    """C1: may the gate stop early because the root is already terminal and the DOM
    tree can never reach `tree_min`? Pure. Never fires before `min_elapsed_s`, never
    when the tree is already big enough, never when the root is not terminal."""
    if not enabled:
        return False
    if not root_k:
        return False
    if root_busy:
        return False
    if int(node_count or 0) >= int(tree_min):
        return False
    if float(elapsed_s or 0.0) < float(min_elapsed_s or 0.0):
        return False
    return truth_cls in ("completed", "failed")


def gate_dom_error_early_exit_eligible(*, streak, limit, node_count, tree_min):
    """C2: bound the time cost on a sustained read_layout (DOM) stall while the tree
    is still below `tree_min` (it can never gate). Pure."""
    if int(streak or 0) < int(limit or 1):
        return False
    return int(node_count or 0) < int(tree_min)


def nudge_eligible(*, nudge_used, nudge_max, seen_busy, root_busy, node_count,
                   elapsed_s, nudge_at_s, has_root_cherry, truth_cls):
    """T3: is a bounded one-shot fan-out nudge allowed right now? Pure.
    Only when: under budget, root never went busy, root idle, DOM <=1 node,
    the nudge time has elapsed, a root cherry exists, and the root is not terminal."""
    if int(nudge_used or 0) >= int(nudge_max or 0):
        return False
    if seen_busy:
        return False
    if root_busy:
        return False
    if int(node_count or 0) > 1:
        return False
    if float(elapsed_s or 0.0) < float(nudge_at_s or 0.0):
        return False
    if not has_root_cherry:
        return False
    return truth_cls not in ("completed", "failed")


def classify_wall_reason(wall_actual_s, total_wall_s):
    """Split a genuine outer wall from an inner TimeoutError mislabel (GATE_ANALYSIS G8).

    Returns (reason, gate_subreason). An inner timeout surfaces as the same
    asyncio.TimeoutError type but the actual wall is far below the total wall.
    """
    try:
        w = float(wall_actual_s)
    except (TypeError, ValueError):
        return ("probe_total_wall_exceeded_%ss" % total_wall_s, "wall")
    if w < float(total_wall_s) * 0.9:
        return ("inner_timeout_mislabel", "inner_timeout_mislabel")
    return ("probe_total_wall_exceeded_%ss" % total_wall_s, "wall")


def classify_tree_short(*, root_k, truth_cls, node_count, tree_min):
    """Tree-short hard gate (task A3). Returns (reason, gate_class, subreason, tree_short).

    A short tree must NEVER be turned into a stop/PASS; it is UNDECIDABLE(tree_short_model)
    attributed to root_idle / root_completed / root_failed / root_k_pending / gate_tree.
    """
    if int(node_count or 0) >= int(tree_min):
        return None, None, None, False
    if not root_k:
        return "tree_short_model", "root_k_pending", "gate_tree", True
    if truth_cls in ("idle", "completed", "failed"):
        return ("tree_short_model", "root_%s" % truth_cls, "gate_tree", True)
    return "tree_short_model", "gate_tree", "tree_short_model", True


class StepFailure(Exception):
    """A classified inner-step failure (never a product verdict).

    kind in {step_timeout, cdp_error, dom_error}; `retry_n` is the 0-based index of the
    LAST attempt that was made (0 = first try, no retry happened).
    """

    def __init__(self, step, kind, retry_n, err, elapsed_ms, attempts):
        self.step = step
        self.kind = kind if kind in STEP_KINDS else "dom_error"
        self.retry_n = int(retry_n or 0)
        self.err = err
        self.elapsed_ms = elapsed_ms
        self.attempts = int(attempts or 1)
        super().__init__("%s:%s(retry_n=%d,err=%s)"
                         % (self.kind, self.step, self.retry_n, str(err)[:160]))

    @property
    def reason(self):
        return "%s:%s" % (self.kind, self.step)

    @property
    def gate_class(self):
        return STEP_GATE_CLASS.get(self.kind, "wall")

    @property
    def gate_subreason(self):
        return self.reason

    def to_dict(self):
        return {"step": self.step, "kind": self.kind, "retry_n": self.retry_n,
                "attempts": self.attempts, "err": self.err,
                "elapsed_ms": self.elapsed_ms,
                "reason": self.reason, "gate_class": self.gate_class}


def classify_step_error(exc):
    """Map a non-timeout inner exception to (kind, message). Pure (offline-testable)."""
    msg = "%s:%s" % (type(exc).__name__, str(exc)[:160])
    low = msg.lower()
    if any(t in low for t in ("cdp", "websocket", "handshake", "connect",
                              "socket", "ws ", "econn", "ws closed")):
        return "cdp_error", msg
    return "dom_error", msg


def inject_retry_allowed(inj):
    """Pure: may the outer inject loop retry the injection?

    False once a submit action was dispatched (`submitted` True) even if `ok` is False --
    re-injecting after a submit would open a SECOND run. Also False when already ok.
    """
    inj = inj or {}
    if inj.get("ok"):
        return False
    if inj.get("submitted"):
        return False
    return True


def root_already_completed(truth):
    """Pure: True iff the root truth was ALREADY terminal (completed/failed) pre-pause.

    Used by the A-class flip-noise rule: such a sample is not a root-stop sample at all and
    must be marked `invalid(root_already_completed)` instead of pausing and later surfacing
    as `dom_flip_missing`. `idle` is deliberately NOT included (a different class).
    """
    return str((truth or {}).get("cls")) in ("completed", "failed")


async def _step(rec, step, factory, *, timeout=None, retries=None, retryable=True,
                deadline=None, reserve=None, total_budget_s=None):
    """Run ONE inner call with a bounded timeout, bounded retry and explicit classification.

    `factory` is a zero-arg callable returning a fresh coroutine (retry-safe). On failure
    it records every attempt in `rec["step_events"]` and raises StepFailure. On success it
    returns the factory result. Never writes a product verdict.
    """
    timeout = float(timeout if timeout is not None else STEP_WALL_S)
    retries = STEP_RETRIES if retries is None else max(0, int(retries))
    if not retryable:
        retries = 0
    reserve = float(POST_GATE_RESERVE_S if reserve is None else reserve)
    total_budget = (float(total_budget_s) if total_budget_s is not None
                    else timeout * (retries + 1))
    ev = {"step": step, "attempts": 0, "retry_n": 0, "timeout_s": timeout,
          "outcome": None, "kind": None, "err": None, "elapsed_ms": None}
    rec.setdefault("step_events", [])
    t0 = time.monotonic()
    for attempt in range(retries + 1):
        ev["attempts"] = attempt + 1
        ev["retry_n"] = attempt
        per = min(timeout, max(1.0, total_budget - (time.monotonic() - t0)))
        if deadline is not None:
            remaining = deadline - time.monotonic() - reserve
            if remaining <= 1.0:
                ev.update(outcome="failed", kind="step_timeout",
                          err="case_budget_exhausted_before_attempt")
                break
            per = max(1.0, min(per, remaining))
        ev["attempt_timeout_s"] = round(per, 2)
        try:
            res = await asyncio.wait_for(factory(), timeout=per)
        except asyncio.TimeoutError:
            ev.update(outcome="failed", kind="step_timeout",
                      err="timeout_%ss" % round(per, 2))
            continue
        except Exception as exc:  # noqa: BLE001
            kind, msg = classify_step_error(exc)
            ev.update(outcome="failed", kind=kind, err=msg)
            continue
        ev.update(outcome="ok", err=None)
        ev["elapsed_ms"] = round((time.monotonic() - t0) * 1000, 1)
        if len(rec["step_events"]) < STEP_EVENTS_MAX:
            rec["step_events"].append(dict(ev))
        _record_step_failure_summary(rec)
        return res
    ev["elapsed_ms"] = round((time.monotonic() - t0) * 1000, 1)
    if len(rec["step_events"]) < STEP_EVENTS_MAX:
        rec["step_events"].append(dict(ev))
    _record_step_failure_summary(rec)
    raise StepFailure(step, ev.get("kind") or "dom_error", ev["retry_n"],
                      ev.get("err"), ev["elapsed_ms"], ev["attempts"])


def _record_step_failure_summary(rec):
    """Count failed steps per (kind, step) so a run can be read without the event list."""
    summary = {}
    for ev in rec.get("step_events") or []:
        if ev.get("outcome") == "failed":
            key = "%s:%s" % (ev.get("kind"), ev.get("step"))
            summary[key] = summary.get(key, 0) + 1
    rec["step_failure_summary"] = summary


# ---- R17-RERUN-V4 leaf YIELD3 (2026-11-23): in-segment WS cache reseed/reconnect ----
# Evidence (YIELD3_DIAG.md): tree_short 6/7 and injection 3/3 fail on a READ-ONLY `cdp.eval`
# timeout (`read_layout_error:TimeoutError` / precheck_stall), while the kernel tree is fully
# built (root first-turn task calls = 4, every child = 2); cdp_unstable 3/3 crash on an
# unreachable cached page WS. The per-case CDP was opened ONCE and never reconnected in-segment,
# so a transiently stale page target / WS face turned every later read into a 10s timeout and
# tripped the C1/C2 early-exit. This wrapper reconnects a READ-ONLY call (bounded N, reseed page
# cache from /json/list) and retries it ONCE. It NEVER retries `Input.*` (submit/insert) -> the
# single-submit / no-resend guarantee is untouched. It never restarts the shared kernel/bridge and
# never extends the wall (bounded by the case deadline).
MAX_IN_SEGMENT_RECONNECTS = max(0, int(os.environ.get("R17_MAX_IN_SEGMENT_RECONNECTS", "1")))
_RECONNECT_SAFE_CMD = frozenset({"Runtime.enable", "Page.enable", "Page.bringToFront",
                                 "Runtime.evaluate"})
_RECONNECT_CLEAN_EXIT_S = 2.5
# Cheap recovery budgets: a HEALTHY WS connect is ~0.3s; if the DevTools HTTP/WS face needs
# longer the target is wedged and a reconnect will not help -> abort fast so a genuine renderer
# stall still falls back to the original `dom_error` early-exit instead of blowing the case wall
# (n21 V15 first-case lesson: an expensive 20s+ reconnect per stalled poll burned 118s).
_RECONNECT_RESEED_TIMEOUT_S = float(os.environ.get("R17_RECONNECT_RESEED_TIMEOUT_S", "2.0"))
_RECONNECT_OPEN_TIMEOUT_S = float(os.environ.get("R17_RECONNECT_OPEN_TIMEOUT_S", "4.0"))


def _is_conn_closed(exc):
    low = ("%s:%s" % (type(exc).__name__, str(exc)[:160])).lower()
    return any(t in low for t in ("cdp reader closed", "websocket", "connection closed",
                                  "handler is closed", "no close frame", "econn",
                                  "socket", "target closed", "inspected target navigated",
                                  "session closed"))


class _ReconnectingCdp:
    """Read-only-recovering CDP proxy (single-submit safe).

    Forwards `eval`/`cmd` to an inner connection. On a READ-ONLY timeout / connection loss it
    reseeds the WS page cache (`rp.cache_page_from_json`) and reconnects a bounded number of
    times, then retries the read ONCE. `Input.*` is NEVER retried (single submit)."""
    def __init__(self, rec, deadline, inner, cm):
        self.rec = rec
        self.deadline = deadline
        self.inner = inner
        self.cm = cm
        self.reconnects = 0
        self._log = rec.setdefault("in_segment_reconnects_log", [])
        self._sync()

    def _sync(self):
        try:
            self.rec["in_segment_reconnects"] = self.reconnects
        except Exception:  # noqa: BLE001
            pass

    def _record(self, reason, ok, t0, err=None):
        if len(self._log) < 40:
            self._log.append({"reason": reason, "ok": bool(ok),
                              "elapsed_ms": round((time.monotonic() - t0) * 1000, 1),
                              "n": self.reconnects, "err": (str(err)[:120] if err else None)})
        self._sync()

    def _budget_ok(self):
        return (self.deadline is None
                or (self.deadline - time.monotonic()) > _RECONNECT_CLEAN_EXIT_S)

    async def _reopen(self, reason):
        """Reseed + reconnect. Cancellation-safe: the OLD connection stays live until a NEW
        one is fully open (a cancelled outer wait_for must not leave the proxy broken)."""
        t0 = time.monotonic()
        # 1) Reseed page cache from /json/list (bounded). A failure keeps the old cache; the
        #    old WS is untouched here so a cancellation leaves the proxy usable.
        try:
            await asyncio.wait_for(asyncio.to_thread(rp.cache_page_from_json),
                                   timeout=_RECONNECT_RESEED_TIMEOUT_S)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001
            pass
        # 2) Open the NEW connection before closing the old.
        cm = rp.open_cdp()
        per = _RECONNECT_OPEN_TIMEOUT_S
        if self.deadline is not None:
            remaining = self.deadline - time.monotonic() - _RECONNECT_CLEAN_EXIT_S
            if remaining <= 1.0:
                self._record(reason, False, t0, "deadline")
                return False
            per = max(1.0, min(per, remaining))
        try:
            new_inner = await asyncio.wait_for(cm.__aenter__(), timeout=per)
        except asyncio.CancelledError:
            try:
                await cm.__aexit__(None, None, None)
            except Exception:  # noqa: BLE001
                pass
            raise
        except Exception as exc:  # noqa: BLE001
            try:
                await cm.__aexit__(None, None, None)
            except Exception:  # noqa: BLE001
                pass
            self._record(reason, False, t0, exc)
            return False
        # 3) Swap in the new connection, then close the old.
        old_cm = self.cm
        self.inner = new_inner
        self.cm = cm
        try:
            await old_cm.__aexit__(None, None, None)
        except Exception:  # noqa: BLE001
            pass
        self._record(reason, True, t0, None)
        return True

    async def _call(self, factory, *, safe):
        try:
            return await factory()
        except asyncio.TimeoutError:
            if not safe or self.reconnects >= MAX_IN_SEGMENT_RECONNECTS or not self._budget_ok():
                raise
            self.reconnects += 1
            if await self._reopen("timeout"):
                return await factory()
            raise
        except Exception as exc:  # noqa: BLE001
            if (not safe or not _is_conn_closed(exc)
                    or self.reconnects >= MAX_IN_SEGMENT_RECONNECTS or not self._budget_ok()):
                raise
            self.reconnects += 1
            if await self._reopen("conn_closed"):
                return await factory()
            raise

    async def eval(self, expression, timeout=10.0):
        return await self._call(
            lambda: self.inner.eval(expression, timeout=timeout), safe=True)

    async def cmd(self, method, params=None, timeout=10.0):
        safe = method in _RECONNECT_SAFE_CMD
        return await self._call(
            lambda: self.inner.cmd(method, params if params is not None else {},
                                   timeout=timeout),
            safe=safe)

    async def aclose(self):
        try:
            await self.cm.__aexit__(None, None, None)
        except Exception:  # noqa: BLE001
            pass

    async def proactive_reconnect(self):
        """Explicit bounded reseed+reconnect (used by injection precheck recovery). Safe to
        call outside a read's own wait_for so a multi-second reconnect is not cancelled."""
        if self.reconnects >= MAX_IN_SEGMENT_RECONNECTS or not self._budget_ok():
            return False
        self.reconnects += 1
        return await self._reopen("proactive")


@contextlib.asynccontextmanager
async def _cdp_session(rec, deadline):
    """Open the CDP session with a classified + bounded-retry `__aenter__`, then yield a
    `_ReconnectingCdp` proxy so a transient mid-case WS stall recovers in-segment.

    `rp.open_cdp()` construction is connection-free, so this only wraps the connect
    handshake (`Cdp.__aenter__`: websockets open_timeout + bounded cmd timeouts).
    """
    last = None
    t0 = time.monotonic()
    cdp = None
    cm = None
    for attempt in range(CDP_OPEN_RETRIES + 1):
        cm = rp.open_cdp()
        per = CDP_OPEN_TIMEOUT_S
        if deadline is not None:
            remaining = deadline - time.monotonic() - POST_GATE_RESERVE_S
            if remaining <= 1.0:
                last = ("step_timeout", "case_budget_exhausted_before_cdp_open", attempt)
                break
            per = max(1.0, min(per, remaining))
        rec.setdefault("step_events", [])
        try:
            cdp = await asyncio.wait_for(cm.__aenter__(), timeout=per)
        except asyncio.TimeoutError:
            last = ("step_timeout", "cdp_open_timeout_%ss" % round(per, 2), attempt)
            if len(rec["step_events"]) < STEP_EVENTS_MAX:
                rec["step_events"].append({
                    "step": "open_cdp", "attempts": attempt + 1, "retry_n": attempt,
                    "timeout_s": CDP_OPEN_TIMEOUT_S, "attempt_timeout_s": round(per, 2),
                    "outcome": "failed", "kind": "step_timeout",
                    "err": last[1], "elapsed_ms": round((time.monotonic() - t0) * 1000, 1)})
            _record_step_failure_summary(rec)
            continue
        except Exception as exc:  # noqa: BLE001
            kind, msg = classify_step_error(exc)
            last = (kind, msg, attempt)
            if len(rec["step_events"]) < STEP_EVENTS_MAX:
                rec["step_events"].append({
                    "step": "open_cdp", "attempts": attempt + 1, "retry_n": attempt,
                    "timeout_s": CDP_OPEN_TIMEOUT_S, "attempt_timeout_s": round(per, 2),
                    "outcome": "failed", "kind": kind, "err": msg,
                    "elapsed_ms": round((time.monotonic() - t0) * 1000, 1)})
            _record_step_failure_summary(rec)
            continue
        if len(rec["step_events"]) < STEP_EVENTS_MAX:
            rec["step_events"].append({
                "step": "open_cdp", "attempts": attempt + 1, "retry_n": attempt,
                "timeout_s": CDP_OPEN_TIMEOUT_S, "attempt_timeout_s": round(per, 2),
                "outcome": "ok", "kind": None, "err": None,
                "elapsed_ms": round((time.monotonic() - t0) * 1000, 1)})
        break
    if cdp is None:
        kind, msg, attempt = last if last else ("dom_error", "cdp_open_failed", 0)
        _record_step_failure_summary(rec)
        raise StepFailure("open_cdp", kind, attempt, msg,
                          round((time.monotonic() - t0) * 1000, 1), attempt + 1)
    proxy = _ReconnectingCdp(rec, deadline, cdp, cm)
    try:
        yield proxy
    finally:
        await proxy.aclose()


def _root_truth_class(root_k):
    """Second evidence source: root status/terminal from the truth DB (read-only).

    Returns {status,reason,terminal_reason,cls,busy}. `cls` in
    {idle,completed,failed,terminated} when the root has ended; `busy` True/False/None.
    """
    out = {"status": None, "reason": None, "terminal_reason": None,
           "cls": None, "busy": None}
    if not root_k:
        return out
    try:
        st = root_last_status_reason(root_k)
    except Exception:  # noqa: BLE001
        st = None
    if st:
        out["status"] = st.get("status")
        out["reason"] = st.get("reason")
        s = str(st.get("status") or "")
        r = str(st.get("reason") or "")
        if r == "lease_expired" or s == "idle":
            out["cls"] = "idle"
        elif s in ("busy", "running", "writing"):
            out["busy"] = True
    try:
        rows = L._truth_events_by_type(root_k, "session.terminal", limit=5) or []
    except Exception:  # noqa: BLE001
        rows = []
    if rows:
        d = rows[-1].get("data") or {}
        tr = str(d.get("reason") or "")
        out["terminal_reason"] = tr
        if tr == "completed":
            out["cls"] = "completed"
        elif tr in ("failed", "error"):
            out["cls"] = "failed"
        elif tr in ("interrupted", "cancelled"):
            out["cls"] = "terminated"
        if tr in ("completed", "failed", "error", "interrupted", "cancelled"):
            out["busy"] = False
    return out


async def _poll_once(cdp, root_cherry):
    """One bounded layout read. Returns (outcome, st, err).

    outcome in {ok, dom_error, cdp_error}. dom_error/cdp_error must NOT be used as
    idle evidence nor as tree evidence (task A1).
    """
    try:
        st = await asyncio.wait_for(B.read_layout(cdp, root_cherry),
                                    timeout=POLL_TIMEOUT_S)
        st = st or {}
        # B.read_layout swallows its own eval exception into {"error": ...} with no
        # node_count. Treat that as a dom_error (never tree evidence / idle evidence).
        if st.get("error") and st.get("node_count") is None:
            msg = "read_layout_error:%s" % st.get("error")
            low = msg.lower()
            if any(t in low for t in ("cdp", "websocket", "handshake", "connect",
                                      "socket", "ws ", "econn")):
                return "cdp_error", {}, msg
            return "dom_error", {}, msg
        return "ok", st, None
    except asyncio.TimeoutError:
        return "dom_error", {}, "poll_timeout_%ss" % POLL_TIMEOUT_S
    except Exception as exc:  # noqa: BLE001
        msg = "%s:%s" % (type(exc).__name__, str(exc)[:160])
        low = msg.lower()
        if any(t in low for t in ("cdp", "websocket", "handshake", "connect",
                                  "socket", "ws ", "econn")):
            return "cdp_error", {}, msg
        return "dom_error", {}, msg


async def _reveal_probe(cdp, root_cherry, observe_started):
    """After the 30s window with no flip: ONE read-only panel refresh/re-open.

    It ONLY reveals; it NEVER produces t_ui (counts_as_t_ui=false).
    """
    out = {"attempted": True, "counts_as_t_ui": False, "refresh_error": None}
    t0 = time.monotonic()
    try:
        await cdp.eval(L.CLOSE_PANEL_JS, timeout=5)
        await asyncio.sleep(0.3)
        await L.ensure_panel_open(cdp, 6)
        await asyncio.sleep(0.5)
        dom = await cdp.eval(P.root_dom_trail_js(root_cherry), timeout=5) or {}
    except Exception as exc:  # noqa: BLE001
        out["refresh_error"] = "%s:%s" % (type(exc).__name__, str(exc)[:160])
        dom = {}
    out["t_rel_s"] = round(time.monotonic() - observe_started, 2)
    out["state"] = dom.get("state")
    out["activity"] = dom.get("activity")
    out["terminated"] = dom.get("terminated")
    out["node_terminal"] = dom.get("node_terminal")
    out["run_id"] = dom.get("run_id")
    out["reveal_delay_ms"] = round((time.monotonic() - t0) * 1000, 1)
    out["terminal_revealed"] = bool(P.flip_py({
        "state": dom.get("state"), "terminated": dom.get("terminated"),
        "activity": dom.get("activity"), "node_terminal": dom.get("node_terminal")}))
    return out


def _snapshot(rec):
    _PARTIAL["rec"] = rec


_PARTIAL_KEYS = (
    "mode", "polls", "poll_stats", "poll_errors", "last_poll",
    "gate_budget_s", "gate_window_end_s", "idle_confirm_polls",
    "idle_confirm_s", "gate_polls_required", "gate_stable_polls",
    "idle_marker", "root", "root_mapping", "poll_trace_summary",
    "step_events", "step_failure_summary", "checks", "preflight", "inject",
    "inject_attempts", "inject_steps", "inject_step_log", "bind_failure",
    "fs_entered", "fullscreen_error", "prompt_variant", "tree_prompt_style",
    "prompt_children", "prompt_ping_n", "root_truth_before_pause",
    "flip_window_s", "flip_wait_ms", "flip_late_rescued",
    "dom_succeeded_vs_interrupted",
)


def _partial_view():
    """Bounded view of the in-progress record for a failed run (never fabricates)."""
    partial = _PARTIAL.get("rec")
    if not isinstance(partial, dict):
        return None
    return {k: partial.get(k) for k in _PARTIAL_KEYS if k in partial}


async def run(args):
    rec = {"schema": "r17.w2.stop_pilot.v1", "case_id": args.case_id, "arm": ARM,
           "mode": args.mode, "leaf_ping_n": int(args.leaf_ping_n),
           "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
           "checks": {}, "selfcheck": {}, "red_first": B.red_first(),
           "pointer_mode": "real", "dom_click_used": False,
           "verdict": None, "reason": "", "t_stop": None, "t_ui": None, "D_total": None,
           "gate_class": None, "gate_subreason": None}
    _prog("start", case_id=args.case_id, mode=args.mode)
    # GATE-PROBE2: expose the in-progress record from the very first step so a pre-gate
    # step failure still reports its classified step_events / checks.
    _snapshot(rec)
    if not rec["red_first"].get("pair_ok"):
        rec.update(verdict="UNDECIDABLE", reason="red_first_pair_failed")
        return rec

    avail = L.free_mb()
    rss = L.proc_rss_mb(os.getpid())
    try:
        rt = json.load(open(RUNTIME_PORTS, "r", encoding="utf-8-sig"))
    except (OSError, ValueError):
        rt = {}
    kstat = L.http_json("GET", L.KERNEL + "/session" + L.ROOT_QUERY, timeout=8)
    hb = L.bridge_healthz()
    hbd = hb.get("data") if isinstance(hb.get("data"), dict) else (hb or {})
    _slots = (L.VITE_PORT, L.CDP_PORT, L.API_PORT, L.BRIDGE_PORT, L.KERNEL_PORT)
    owners = {str(p): L.netstat_listen(p) for p in _slots}
    rec["preflight"] = {"avail_mb": avail, "probe_rss_mb": rss, "runtime_ports": rt,
                        "kernel_code": kstat.get("code"), "bridge": hbd, "owners": owners}
    asyncio.create_task(_heartbeat_loop())
    rec["checks"] = {
        "avail_floor": avail >= 6144,
        "rss_floor": rss is None or rss < 1024,
        "kernel_api_200": int(kstat.get("code") or 0) == 200,
        "bridge_healthy": bool(hbd.get("pid")) and hbd.get("kernelChannel") == "up",
        "bridge_points_to_kernel": str(hbd.get("kernelBaseUrl") or "").rstrip("/") == "http://127.0.0.1:%d" % L.KERNEL_PORT,
        "instance_tag_match": rt.get("instanceTag") == L.INSTANCE,
        "instance_offset_match": int(rt.get("spectrumOffset") or -1) == L.R17_OFFSET,
        "port_owner_consistent": all(bool(owners.get(str(p))) for p in _slots),
    }
    if not all(rec["checks"].values()):
        rec.update(verdict="BLOCKED",
                   reason="preflight_failed:" + ",".join(k for k, v in rec["checks"].items() if not v))
        return rec

    nonce = "R17STOP-%d" % int(time.time())
    rec["nonce"] = nonce
    since = L.now_ms() - 1500
    deadline = time.monotonic() + TOTAL_WALL_S

    async with _cdp_session(rec, deadline) as cdp:
        await _step(rec, "ensure_agents", lambda: L.ensure_agents(cdp, 20),
                    timeout=STEP_WALL_S, retries=1, deadline=deadline,
                    total_budget_s=STEP_WALL_S + 15)
        mad = await _step(rec, "ensure_madoka_eureka",
                          lambda: L.ensure_madoka_eureka(cdp, 35),
                          timeout=STEP_WALL_S + 8, retries=1, deadline=deadline,
                          total_budget_s=STEP_WALL_S + 23)
        ui0 = await _step(rec, "read_ui_snapshot", lambda: L.snap(cdp),
                          timeout=15, retries=2, deadline=deadline) or {}
        rec["checks"].update({
            "route_agents": str(ui0.get("href") or "").endswith("#/agents"),
            "textarea_ready": bool(ui0.get("textareaPresent")) and ui0.get("textareaDisabled") is False,
            "madoka_eureka": mad.get("ok") is True,
        })
        if not all(rec["checks"].values()):
            rec.update(verdict="BLOCKED",
                       reason="ui_preflight_failed:" + ",".join(
                           k for k, v in rec["checks"].items() if not v))
            return rec

        # R17-RERUN-V3 s1r7: reset the cluster view to COMPACT at sample start so a prior
        # sample's fullscreen state is not inherited (fullscreen labels are only needed at
        # the gate; compact keeps the composer pause reachable). Non-KPI view toggle.
        try:
            rec["view_reset_at_start"] = await rp.ensure_cluster_compact(cdp)
        except Exception as exc:  # noqa: BLE001
            _kind, _msg = classify_step_error(exc)
            rec["view_reset_at_start"] = {
                "error": _msg, "kind": _kind, "step": "view_reset_at_start"}

        try:
            root_cherry, root_k = await _step(
                rec, "bind_active_root", lambda: P.bind_active_root(cdp, force_new=True),
                timeout=STEP_WALL_S, retries=0, deadline=deadline)
        except StepFailure as sf:
            root_cherry, root_k = None, None
            rec["bind_error"] = sf.err
            rec["bind_failure"] = sf.to_dict()

        # R17-RERUN-V4 leaf P: root-stop DEFAULT is now the one-round concurrent fan-out
        # prompt (`tree_prompt_parallel_v4`). v3 (sequential) stays as the explicit
        # fallback via R17_TREE_PROMPT=v3|sequential, and the child-stop control arm keeps
        # its v3 3-child shape unless a style is forced. R17_TREE_CHILDREN (3..6) tunes
        # the root fan-out width for the v4 prompt.
        _default_style = "parallel_v4" if args.mode == "root-stop" else "sequential"
        prompt_style = (os.environ.get("R17_TREE_PROMPT") or _default_style).strip().lower()
        rec["tree_prompt_style"] = prompt_style
        _ping_n = 1 if args.mode == "root-stop" else args.leaf_ping_n
        _root_children = (4 if args.mode == "root-stop" else 3)
        try:
            _root_children = int(os.environ.get("R17_TREE_CHILDREN") or _root_children)
        except ValueError:
            pass
        _root_children = max(3, min(6, _root_children))
        rec["prompt_children"] = _root_children
        rec["prompt_ping_n"] = _ping_n
        _rk_n = _resolve_root_keepalive_n()
        _rk_style = _resolve_root_keepalive_style()
        rec["root_keepalive_n"] = _rk_n
        rec["root_keepalive_style"] = _rk_style
        if prompt_style in ("v3", "sequential"):
            prompt_text = tree_prompt_v3(nonce, _ping_n, children=_root_children)
            rec["prompt_variant"] = "v3_sequential"
        elif prompt_style in ("parallel_v4", "parallel", "v4"):
            prompt_text = tree_prompt_parallel_v4(nonce, _ping_n,
                                                  children=_root_children,
                                                  root_keepalive_n=_rk_n,
                                                  root_keepalive_style=_rk_style)
            rec["prompt_variant"] = "parallel_v4"
        elif prompt_style == "longwindow_v2":
            prompt_text = tree_prompt_longwindow_v2(nonce, args.leaf_ping_n)
            rec["prompt_variant"] = "longwindow_v2"
        elif prompt_style == "longwindow":
            prompt_text = tree_prompt_longwindow(nonce, args.leaf_ping_n)
            rec["prompt_variant"] = "longwindow"
        elif prompt_style == "b_legacy":
            # explicit opt-in fallback to the build_tree prompt family (slow sequential).
            prompt_text = tree_prompt(nonce, args.leaf_ping_n)
            rec["prompt_variant"] = "b_legacy"
        else:
            # Unknown style: default to the v4 concurrent fan-out (never a silent v3).
            prompt_text = tree_prompt_parallel_v4(nonce, _ping_n,
                                                  children=_root_children,
                                                  root_keepalive_n=_rk_n,
                                                  root_keepalive_style=_rk_style)
            rec["prompt_variant"] = "parallel_v4"
            rec["tree_prompt_style_unknown"] = prompt_style
        inj = None
        inject_attempts = 0
        for attempt in range(2):
            inject_attempts = attempt + 1
            _inj_steps = []
            _inj_state = {"phase": "focus", "submitted": False}
            try:
                inj = await _step(rec, "inject_prompt",
                                  lambda: P.inject_robust_v4(
                                      cdp, prompt_text, recorder=_inj_steps,
                                      state=_inj_state,
                                      total_wall_s=P.INJ_TOTAL_WALL_S),
                                  timeout=INJ_STEP_WALL_S, retries=0, deadline=deadline)
            except StepFailure as sf:
                # The prompt may already have been submitted. NEVER re-inject (a second
                # submit would open a second run). `submitted` is reported from the shared
                # state so the phase is attributable even when the step timed out.
                rec.setdefault("inject_step_log", []).append(
                    {"attempt": inject_attempts, "steps": _inj_steps,
                     "state": dict(_inj_state), "failure": sf.to_dict()})
                rec["inject"] = {"ok": False, "attempts": inject_attempts,
                                 "submitted": _inj_state.get("submitted"),
                                 "phase": _inj_state.get("phase"),
                                 "steps": _inj_steps, "failure": sf.to_dict()}
                rec["no_resend_after_submit"] = True
                raise
            rec["inject_steps"] = _inj_steps
            rec.setdefault("inject_step_log", []).append(
                {"attempt": inject_attempts, "steps": _inj_steps,
                 "state": dict(_inj_state)})
            rec.setdefault("inject_attempts", []).append({
                "attempt": inject_attempts, "ok": bool((inj or {}).get("ok")),
                "submitted": (inj or {}).get("submitted"),
                "phase": (inj or {}).get("phase"), "detail": inj})
            if (inj or {}).get("ok"):
                break
            if not inject_retry_allowed(inj):
                # A submit action was dispatched (and/or the injection is already ok):
                # never retry (double-run guard).
                rec["no_resend_after_submit"] = True
                break
            if attempt == 0:
                await asyncio.sleep(1.5)
        rec["inject"] = {"ok": bool((inj or {}).get("ok")), "detail": inj,
                         "submitted": (inj or {}).get("submitted"),
                         "phase": (inj or {}).get("phase"),
                         "attempts": inject_attempts}
        if not (inj or {}).get("ok"):
            rec.update(verdict="UNDECIDABLE",
                       reason=("injection_unconfirmed_after_submit"
                               if (inj or {}).get("submitted")
                               else "injection_not_established"))
            return rec

        # R17-A3 W12 (opt-in R17_SCENE_SWITCH=current): force the cluster panel to the
        # newest ("current") scene so the freshly spread round is rendered (README 搂2 W2 fix).
        if (os.environ.get("R17_SCENE_SWITCH") or "").strip().lower() == "current":
            # R17-RERUN-V4: NON-KPI view toggle (scene tab). DOM click allowed; explicitly
            # labelled so it can never be mistaken for the KPI pause/terminate user path.
            try:
                sc = await cdp.eval(
                    "(()=>{const b=document.querySelector('[data-scene-btn=\"current\"]');"
                    "if(!b)return {ok:false,reason:'no_current_tab',pointer_mode:'dom_click',"
                    "counts_for_user_path:false,non_kpi_view_toggle:true};b.click();"
                    "return {ok:true,sel:b.getAttribute('aria-selected'),pointer_mode:'dom_click',"
                    "counts_for_user_path:false,non_kpi_view_toggle:true};})()", timeout=6)
            except Exception as exc:  # noqa: BLE001
                sc = {"ok": False, "reason": "scene_switch_error:%s" % str(exc)[:100]}
            rec["scene_switch"] = sc
            await asyncio.sleep(0.5)

        w = await asyncio.to_thread(L.wait_nonce_sessions, nonce, since, 20.0, 1)
        hits = w.get("hits") or []
        roots = [h for h in hits if not h.get("parentID")] or hits
        if roots:
            root_k = roots[-1]["sessionId"]
        # Resolve the cherry ROOT from the rendered tree (authoritative), with the
        # agents.db structural resolver only as a fallback.
        bound_cherry = root_cherry
        dom_cherry, dominfo = await resolve_root_from_dom(cdp)
        struct_cherry, rmap = resolve_root_cherry(root_k)
        root_cherry = dom_cherry or struct_cherry
        if root_cherry and not root_k:
            root_k = L.kernel_ids_for([root_cherry]).get(root_cherry)
        rec["root_mapping"] = {"kernel": root_k, "cherry": root_cherry,
                               "bind_cherry": bound_cherry, "dom": dominfo,
                               "struct": rmap, "mapped": bool(root_cherry),
                               "bind_was_stale": bool(bound_cherry and root_cherry != bound_cherry)}
        rec["root"] = {"cherry": root_cherry, "kernel": root_k,
                       "kernel_pending": bool(root_cherry and not root_k)}
        if not root_cherry:
            rec.update(verdict="UNDECIDABLE", reason="root_not_resolved")
            return rec
        # R17-RERUN-3 (2026-11-20) R-PANEL registration lag: the cherry root can render in
        # the DOM while its kernel_id mapping lands in agents.db tens of seconds later. Do
        # NOT fail at this immediate check; resolve root_k lazily inside the gate poll loop
        # (same deadline) instead of discarding an otherwise good root.

        # NOTE (R17-A W2 缁?帴2): fullscreen is entered LAZILY at gate time. Toggling it while
        # the root turn is running was correlated with `session.status reason=lease_expired`.

        # ---- poll: current-round node_count / label_count / root busy
        # R17-RERUN-V4 GATE-PROBE: gate budget is anchored at inject.ok, per-poll reads are
        # bounded and classified (ok/dom_error/cdp_error), idle is a sustained guard, and a
        # short tree is a hard no-stop gate. See GATE_ANALYSIS.md §3 for the design.
        gate = None
        polls = 0
        last = {}
        idle_before_gate = False
        idle_streak = 0
        idle_first_t = None
        idle_span_s = 0.0
        seen_busy_after_inject = False
        big_streak = 0  # consecutive wanted polls (gate stability)
        pause_first_seen_t = None  # KEEPALIVE: first poll with pause present (>= big_gate)
        trace = []  # bounded poll trace (device diagnostics)
        t_trace0 = time.monotonic()
        inject_ok_t = t_trace0  # gate budget anchor (inject.ok already true here)
        last_refresh_t = 0.0
        refresh_attempts = 0
        refresh_errors = []
        poll_stats = {"ok": 0, "dom_error": 0, "cdp_error": 0}
        poll_errors = []
        cdp_error_streak = 0
        dom_error_streak = 0
        rec["fanout_nudge_used"] = 0
        gate_window_end = min(deadline - POST_GATE_RESERVE_S,
                              inject_ok_t + GATE_BUDGET_S)
        while time.monotonic() < gate_window_end:
            polls += 1
            try:
                await L.ensure_panel_open(cdp, 2)
            except Exception:  # noqa: BLE001
                pass
            outcome, st, poll_err = await _poll_once(cdp, root_cherry)
            poll_stats[outcome] += 1
            if outcome != "ok":
                # dom_error / cdp_error: NEVER idle evidence, NEVER tree evidence.
                poll_errors.append({"poll": polls, "outcome": outcome, "err": poll_err,
                                    "t_s": round(time.monotonic() - t_trace0, 1)})
                if outcome == "cdp_error":
                    cdp_error_streak += 1
                    if cdp_error_streak >= POLL_ERROR_LIMIT:
                        rec["gate_stop"] = {"reason": "cdp_error_streak",
                                            "gate_class": "cdp",
                                            "gate_subreason": "cdp_error_streak"}
                        break
                else:
                    # C2 (YIELD-V4): sustained read_layout timeouts (renderer main-thread
                    # block) while the DOM node count is below tree_min can never gate.
                    # Bound the time cost; classification falls through to `not gate`.
                    dom_error_streak += 1
                    if gate_dom_error_early_exit_eligible(
                            streak=dom_error_streak, limit=DOM_ERROR_STREAK_MAX,
                            node_count=last.get("node_count"), tree_min=NODE_MIN):
                        rec["gate_stop"] = {"reason": "dom_error_streak",
                                            "gate_class": "dom",
                                            "gate_subreason": "dom_error_streak",
                                            "dom_error_streak": dom_error_streak,
                                            "last_node": last.get("node_count")}
                        break
                await asyncio.sleep(POLL_S)
                continue
            cdp_error_streak = 0
            dom_error_streak = 0
            # R17-CLEAN: node count reached the representative minimum (label may still be
            # filling). Once seen, stop self-disturbing refresh below (GN-004 OBS-3).
            if (st.get("node_count") or 0) >= NODE_MIN:
                rec["seen_node_ge_min"] = True
            dbn = (B.agents_db_tree(root_cherry, None) or {}).get("node_count") or 0
            # Opt-in kernel-driven refresh trigger (D-T2 fix).
            knew = None
            if os.environ.get("R17_PANEL_REFRESH") == "kernel":
                knew = _kernel_new_count(since)
                rec["kernel_new_at_poll"] = knew
            registry_ahead = bool((dbn >= NODE_MIN
                                   or (isinstance(knew, int) and knew >= NODE_MIN))
                                  and not B.tree_gate_ok(st.get("node_count"),
                                                         st.get("label_count")))
            if SUPPRESS_REFRESH_AFTER_BIG and rec.get("seen_node_ge_min"):
                registry_ahead = False
            # Bounded registry_ahead refresh: <=3 attempts, 1/2/4s backoff, 2 stable reads.
            # Errors are recorded, never swallowed.
            if registry_ahead and refresh_attempts < REFRESH_MAX:
                backoff = REFRESH_BACKOFF_S[min(refresh_attempts,
                                                len(REFRESH_BACKOFF_S) - 1)]
                if (time.monotonic() - last_refresh_t) >= backoff:
                    refresh_attempts += 1
                    last_refresh_t = time.monotonic()
                    before_node = st.get("node_count")
                    before_label = st.get("label_count")
                    rerr = None
                    stable_reads = []
                    try:
                        await cdp.eval(L.CLOSE_PANEL_JS, timeout=5)
                        await asyncio.sleep(0.4)
                        await L.ensure_panel_open(cdp, 6)
                        for _ in range(REFRESH_STABLE_READS):
                            o2, st2, e2 = await _poll_once(cdp, root_cherry)
                            stable_reads.append({"outcome": o2,
                                                 "node": st2.get("node_count"),
                                                 "label": st2.get("label_count"),
                                                 "err": e2})
                            if o2 == "ok":
                                st = st2
                            await asyncio.sleep(POLL_S)
                    except Exception as exc:  # noqa: BLE001
                        rerr = "%s:%s" % (type(exc).__name__, str(exc)[:160])
                    rec.setdefault("refresh_attempts_log", []).append({
                        "attempt": refresh_attempts,
                        "t_s": round(time.monotonic() - t_trace0, 1),
                        "reason": "registry_ahead",
                        "before_node": before_node, "before_label": before_label,
                        "after_node": st.get("node_count"),
                        "after_label": st.get("label_count"),
                        "stable_reads": stable_reads, "error": rerr})
                    if rerr:
                        refresh_errors.append(rerr)
            if root_k is None and root_cherry:
                # lazy registration-lag resolution (R-PANEL): agents.db may land late.
                _rk = L.kernel_ids_for([root_cherry]).get(root_cherry)
                if _rk:
                    root_k = _rk
                    rec["root"]["kernel"] = root_k
                    rec["root"]["kernel_pending"] = False
                    rec.setdefault("root_k_resolved_at_s",
                                   round(time.monotonic() - t_trace0, 1))
            try:
                statuses = L.kernel_map_status() or {}
            except Exception:  # noqa: BLE001
                statuses = {}
            root_busy = str(statuses.get(root_k)) == "busy"
            busy_n = sum(1 for v in statuses.values() if v == "busy")
            if root_k is not None and root_busy:
                seen_busy_after_inject = True
            last = {"node_count": st.get("node_count"), "label_count": st.get("label_count"),
                    "root_busy": root_busy, "busy_n": busy_n, "db_nodes": dbn}

            # C1 (YIELD-V4): the root truth is ALREADY terminal (completed/failed) but the
            # DOM tree never reached tree_min -> the gate can never fire. Stop early; the
            # downstream `not gate` classification is unchanged (tree_short / gate_nr).
            # Cheap preconditions guard the truth-DB read (no per-poll DB hit).
            _ee = None
            if (GATE_TERMINAL_EARLY_EXIT and root_k is not None and not root_busy
                    and (st.get("node_count") or 0) < NODE_MIN
                    and (time.monotonic() - inject_ok_t) >= 8.0):
                _ee = _root_truth_class(root_k)
            if _ee is not None and gate_early_exit_eligible(
                    enabled=GATE_TERMINAL_EARLY_EXIT, root_k=root_k,
                    root_busy=root_busy, node_count=st.get("node_count"),
                    elapsed_s=time.monotonic() - inject_ok_t, min_elapsed_s=8.0,
                    truth_cls=_ee.get("cls"), tree_min=NODE_MIN):
                rec["gate_early_exit"] = {
                    "reason": "root_terminal_short", "truth": _ee,
                    "t_s": round(time.monotonic() - t_trace0, 1)}
                break

            # T3 (YIELD-V4): bounded one-shot fan-out nudge. Only when the root never went
            # busy, rendered <=1 node (no fan-out) and is not terminal: send ONE short nudge
            # via the REAL pointer (single submit; never after an existing submit). The
            # nudge opens a NEW turn, so the busy-anchor resets and the gate window extends
            # (still clamped by the case deadline - POST_GATE_RESERVE_S).
            _nudge_pre = (rec.get("fanout_nudge_used", 0) < NUDGE_MAX
                          and not seen_busy_after_inject and not root_busy
                          and (st.get("node_count") or 0) <= 1
                          and (time.monotonic() - inject_ok_t) >= NUDGE_AT_S
                          and root_cherry)
            if _nudge_pre:
                _nt = _root_truth_class(root_k) if root_k else {"cls": None}
                if nudge_eligible(
                        nudge_used=rec.get("fanout_nudge_used", 0), nudge_max=NUDGE_MAX,
                        seen_busy=seen_busy_after_inject, root_busy=root_busy,
                        node_count=st.get("node_count"),
                        elapsed_s=time.monotonic() - inject_ok_t, nudge_at_s=NUDGE_AT_S,
                        has_root_cherry=bool(root_cherry), truth_cls=_nt.get("cls")):
                    rec["fanout_nudge_used"] += 1
                    _nsteps = []
                    _nstate = {"phase": "nudge", "submitted": False}
                    _nudge_text = tree_prompt_nudge(nonce, _root_children)
                    try:
                        _nres = await asyncio.wait_for(
                            P.inject_robust_v4(cdp, _nudge_text, recorder=_nsteps,
                                               state=_nstate,
                                               total_wall_s=P.INJ_TOTAL_WALL_S),
                            timeout=INJ_STEP_WALL_S)
                    except Exception as exc:  # noqa: BLE001
                        _nres = {"ok": False,
                                 "error": "%s:%s" % (type(exc).__name__,
                                                     str(exc)[:120])}
                    rec["fanout_nudge"] = {
                        "ok": bool((_nres or {}).get("ok")),
                        "submitted": _nstate.get("submitted"),
                        "steps": _nsteps, "error": (_nres or {}).get("error")}
                    seen_busy_after_inject = False
                    big_streak = 0
                    inject_ok_t = time.monotonic()
                    gate_window_end = min(deadline - POST_GATE_RESERVE_S,
                                          inject_ok_t + GATE_BUDGET_S)

            try:
                if len(trace) < 240:
                    trace.append({"t_s": round(time.monotonic() - t_trace0, 1),
                                  "node": last["node_count"], "label": last["label_count"],
                                  "busy": bool(root_busy), "busy_n": busy_n, "dbn": dbn,
                                  "knew": knew, "fs": bool(rec.get("fs_entered")),
                                  "seen_busy": seen_busy_after_inject})
            except Exception:  # noqa: BLE001
                pass
            _prog("poll", polls=polls, **{k: last[k] for k in (
                "node_count", "label_count", "root_busy", "busy_n")})
            big_gate = B.tree_gate_ok(st.get("node_count"), st.get("label_count"))
            # Fullscreen must be entered at the MATURE tree (node>=NODE_MIN) — V8 evidence:
            # entering earlier (node=FS_ENTER_MIN) made [data-label] render transiently at
            # node 5-8 then drop to 0 at node>=10, so tree_gate_ok never held (YIELD smoke
            # 0/8). Keep the V8 condition (node>=NODE_MIN AND root_busy) unchanged.
            _nc = st.get("node_count") or 0
            if (not big_gate) and _nc >= NODE_MIN and root_busy \
                    and not rec.get("fs_entered"):
                try:
                    P.R17_ROOT_SESSION_ID = root_cherry
                    await asyncio.wait_for(P.ensure_cluster_fullscreen(cdp, budget_s=8),
                                           timeout=12)
                    rec["fs_entered"] = True
                    o2, st2, e2 = await _poll_once(cdp, root_cherry)
                    if o2 == "ok":
                        st = st2
                    else:
                        rec.setdefault("fullscreen_read_errors", []).append(
                            {"outcome": o2, "err": e2})
                    big_gate = B.tree_gate_ok(st.get("node_count"), st.get("label_count"))
                    last = {"node_count": st.get("node_count"),
                            "label_count": st.get("label_count"),
                            "root_busy": root_busy, "busy_n": busy_n, "db_nodes": dbn}
                except asyncio.TimeoutError:
                    rec["fullscreen_error"] = "step_timeout:ensure_cluster_fullscreen"
                    rec["fullscreen_error_kind"] = "step_timeout"
                except Exception as exc:  # noqa: BLE001
                    _kind, _msg = classify_step_error(exc)
                    rec["fullscreen_error"] = _msg
                    rec["fullscreen_error_kind"] = _kind
            if args.mode == "child-stop":
                # control arm: any live tree with a busy descendant is enough.
                want = bool(root_busy and busy_n >= 1 and (st.get("node_count") or 0) >= 4)
            else:
                # W8: a gate we cannot stop is not a usable gate -> require the pause control
                # to be present for the root-stop KPI arm (ALL prompt styles, incl sequential).
                pause_present = None
                if big_gate and root_busy:
                    try:
                        pp = await cdp.eval(PAUSE_PROBE_JS, timeout=4) or {}
                    except Exception:  # noqa: BLE001
                        pp = {}
                    pause_present = bool(pp.get("present"))
                    last["pause_present"] = pause_present
                    rec.setdefault("pause_probe_counts", {"present": 0, "absent": 0})
                    rec["pause_probe_counts"]["present" if pause_present else "absent"] += 1
                    if pause_present and pause_first_seen_t is None:
                        pause_first_seen_t = time.monotonic()
                want = bool(big_gate and root_busy and (pause_present is True))
            if big_gate:
                rec["seen_big_gate"] = True
            big_streak = B.advance_stable_streak(big_streak, want)
            if want and big_streak >= GATE_STABLE_POLLS:
                # Second evidence source: never gate on a root the truth DB already ended
                # (status map can be stale busy; GATE_ANALYSIS G2).
                truth_now = _root_truth_class(root_k)
                if (truth_now.get("busy") is False
                        or truth_now.get("cls") in ("completed", "failed", "idle",
                                                    "terminated")):
                    rec["status_map_stale_at_gate"] = True
                    rec["truth_at_gate_candidate"] = truth_now
                    root_busy = False
                    big_streak = 0
                else:
                    gate = dict(last)
                    gate["stable_polls"] = big_streak
                    gate["gate_kind"] = "kpi" if args.mode != "child-stop" else "control"
                    gate["big_gate"] = bool(big_gate)
                    gate["truth"] = truth_now
                    try:
                        kc = _kernel_new_count(since)
                    except Exception:  # noqa: BLE001
                        kc = None
                    gate["kernel_session_count_at_gate"] = kc
                    rec["kernel_session_count_at_gate"] = kc
                    gate["root_busy_at_gate"] = bool(root_busy)
                    gate["root_keepalive_n"] = _rk_n
                    gate["pause_present_first_seen_ms"] = (
                        round((pause_first_seen_t - inject_ok_t) * 1000, 1)
                        if pause_first_seen_t is not None else None)
                    break
            if args.mode != "child-stop":
                # Sustained idle precondition guard. root_k pending NEVER counts as idle.
                if root_k is None:
                    idle_streak = 0
                    idle_first_t = None
                    rec["root_k_pending_polls"] = rec.get("root_k_pending_polls", 0) + 1
                elif root_busy:
                    idle_streak = 0
                    idle_first_t = None
                else:
                    truth_now = _root_truth_class(root_k)
                    if truth_now.get("busy") is True:
                        # status map says not busy but truth says busy -> transient.
                        idle_streak = 0
                        idle_first_t = None
                    elif seen_busy_after_inject:
                        if idle_streak == 0:
                            idle_first_t = time.monotonic()
                        idle_streak += 1
                    else:
                        idle_streak = 0
                        idle_first_t = None
                idle_span_s = ((time.monotonic() - idle_first_t)
                               if idle_first_t is not None else 0.0)
                eligible, idle_why = idle_eligible(
                    root_k=root_k, seen_busy_after_inject=seen_busy_after_inject,
                    root_busy_now=root_busy, idle_streak=idle_streak,
                    idle_span_s=idle_span_s, idle_confirm_polls=IDLE_CONFIRM_POLLS,
                    idle_confirm_s=IDLE_CONFIRM_S)
                if eligible:
                    rec["idle_marker"] = {
                        "idle_streak": idle_streak,
                        "idle_span_s": round(idle_span_s, 1),
                        "idle_confirm_s": IDLE_CONFIRM_S,
                        "idle_confirm_s_calibrated": IDLE_CONFIRM_CALIBRATED,
                        "truth": _root_truth_class(root_k),
                        "why": idle_why,
                    }
                    if IDLE_CONFIRM_CALIBRATED:
                        idle_before_gate = True
                        break
                    # Uncalibrated: RECORD ONLY, never stop on it (probe discipline).
            await asyncio.sleep(POLL_S)

        rec["polls"] = polls
        rec["poll_stats"] = poll_stats
        rec["poll_errors"] = poll_errors
        rec["gate_polls_required"] = GATE_STABLE_POLLS
        rec["gate_stable_polls"] = big_streak
        rec["gate_budget_s"] = GATE_BUDGET_S
        rec["gate_window_end_s"] = round(gate_window_end - inject_ok_t, 1)
        rec["idle_confirm_polls"] = IDLE_CONFIRM_POLLS
        rec["idle_confirm_s"] = IDLE_CONFIRM_S
        rec["idle_confirm_s_calibrated"] = IDLE_CONFIRM_CALIBRATED
        rec["refresh_attempts"] = refresh_attempts
        rec["refresh_errors"] = refresh_errors
        rec["poll_trace"] = trace
        rec["poll_trace_summary"] = {
            "max_node": max([p["node"] or 0 for p in trace], default=None),
            "max_label": max([p["label"] or 0 for p in trace], default=None),
            "max_busy_n": max([p["busy_n"] or 0 for p in trace], default=None),
            "busy_polls": sum(1 for p in trace if p["busy"]),
            "polls_with_node_ge_10": sum(1 for p in trace if (p["node"] or 0) >= NODE_MIN),
            "polls_with_node_ge_10_and_busy": sum(
                1 for p in trace if (p["node"] or 0) >= NODE_MIN and p["busy"]),
            "polls_with_label_ge_2": sum(1 for p in trace if (p["label"] or 0) >= LABEL_MIN),
        }
        rec["last_poll"] = last
        # KEEPALIVE observability (recorded even when the gate never fires).
        rec["root_keepalive_n"] = _rk_n
        rec["root_keepalive_style"] = _rk_style
        rec["pause_present_first_seen_ms"] = (
            round((pause_first_seen_t - inject_ok_t) * 1000, 1)
            if pause_first_seen_t is not None else None)
        rec["root_busy_at_gate"] = bool(gate.get("root_busy")) if gate else None
        _snapshot(rec)
        if idle_before_gate:
            rec["root_idle_status"] = root_last_status_reason(root_k)
            truth = _root_truth_class(root_k)
            rec.update(verdict="UNDECIDABLE", reason="invalid(root_idle_before_gate)",
                       gate_class="root_%s" % (truth.get("cls") or "idle"),
                       gate_subreason=(truth.get("reason")
                                       or truth.get("terminal_reason") or "idle"))
            return rec
        if not gate:
            truth = _root_truth_class(root_k)
            # Arm-specific tree target: root KPI needs >=10, child control needs >=4.
            _arm_tree_min = (NODE_MIN if args.mode != "child-stop" else 4)
            _reason, _gcls, _gsub, tree_short = classify_tree_short(
                root_k=root_k, truth_cls=truth.get("cls"),
                node_count=last.get("node_count"), tree_min=_arm_tree_min)
            if tree_short:
                # Hard gate (task A3): a short tree is UNDECIDABLE, never a stop/PASS.
                rec.update(verdict="UNDECIDABLE", reason=_reason,
                           gate_class=_gcls, gate_subreason=_gsub,
                           tree_short_model=True, truth_at_gate_end=truth)
                return rec
            # Node target reached but the gate was not accepted (pause absent / labels).
            if root_k is None:
                _reason, _gcls, _gsub = "gate_not_reached_while_busy", "root_k_pending", "gate_tree"
            elif truth.get("cls") in ("idle", "completed", "failed", "terminated"):
                _reason = ("invalid(root_idle_before_gate)"
                           if truth.get("cls") == "idle" else "gate_not_reached_while_busy")
                _gcls = "root_%s" % truth.get("cls")
                _gsub = truth.get("reason") or truth.get("terminal_reason") or "gate_tree"
            elif (args.mode != "child-stop"
                  and (last.get("label_count") or 0) < LABEL_MIN):
                _reason, _gcls, _gsub = "gate_not_reached_while_busy", "gate_tree", "labels_absent"
            elif args.mode != "child-stop":
                _reason, _gcls, _gsub = "gate_not_reached_while_busy", "gate_pause", "pause_absent"
            else:
                _reason, _gcls, _gsub = "gate_not_reached_while_busy", "gate_tree", "no_busy_child_anchor"
            rec.update(verdict="UNDECIDABLE", reason=_reason, gate_class=_gcls,
                       gate_subreason=_gsub, truth_at_gate_end=truth)
            return rec

        # R17-RERUN-V4 leaf P (C): A-class flip noise. If the root truth is ALREADY terminal
        # (completed / failed) at the moment we would pause, the run ended before the stop, so
        # this is not a root-stop sample at all. Do NOT pause; mark it
        # invalid(root_already_completed) instead of letting it surface later as a
        # `dom_flip_missing` gap. The valid predicate and the t_ui semantics are unchanged.
        if args.mode == "root-stop":
            try:
                _pre_pause_truth = _root_truth_class(root_k)
            except Exception as exc:  # noqa: BLE001
                _pre_pause_truth = {"error": "%s:%s" % (type(exc).__name__,
                                                       str(exc)[:120])}
            rec["root_truth_before_pause"] = _pre_pause_truth
            # completed bucket (human-ruled C, 2026-11-22): a root whose truth terminal
            # reason is `completed` already ended NATURALLY before the stop. It is a
            # natural_completion bucket sample -- NOT a root-stop KPI sample and NOT a
            # DOM-flip gap. interrupted / cancelled / failed are NOT natural completions
            # and deliberately fall through to the root-stop measurement (F1 flip check).
            if str(_pre_pause_truth.get("terminal_reason")) == "completed":
                rec.update(verdict="UNDECIDABLE",
                           reason="invalid(natural_completion)",
                           natural_completion=True,
                           gate_class="root_completed",
                           gate_subreason=(_pre_pause_truth.get("reason")
                                           or _pre_pause_truth.get("terminal_reason")
                                           or "natural_completion"))
                _snapshot(rec)
                return rec

        # ---- UI evidence: root has no cluster terminate; composer pause is the root stop
        try:
            root_term = await cdp.eval(ROOT_TERM_JS % json.dumps(root_cherry), timeout=6)
        except Exception as exc:  # noqa: BLE001
            root_term = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
        rec["root_terminate_affordance"] = root_term

        try:
            ids = await _step(rec, "enum_ids_at_stop",
                              lambda: cdp.eval(ENUM_IDS_JS, timeout=6),
                              timeout=8, retries=2, deadline=deadline) or []
        except StepFailure as sf:
            ids = []
            rec["ids_error"] = sf.to_dict()
        rec["ids_at_stop"] = ids
        try:
            dom = await L.snap(cdp) or {}
            nodes = dom.get("nodes") or []
            depth = {}
            for n in nodes:
                d = str(n.get("depth"))
                depth[d] = depth.get(d, 0) + 1
            rec["quota_dom"] = depth
        except Exception as exc:  # noqa: BLE001
            rec["quota_dom"] = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:100])}
        try:
            rec["pause_present_at_gate"] = bool(await cdp.eval(
                "(()=>!!document.querySelector('svg.lucide-circle-pause'))()", timeout=4))
        except Exception:  # noqa: BLE001
            rec["pause_present_at_gate"] = None
        rec["node_count_at_stop"] = gate.get("node_count")
        rec["label_count_at_stop"] = gate.get("label_count")
        rec["busy_n_at_stop"] = gate.get("busy_n")

        if args.mode == "child-stop":
            # control arm: stop a still-busy descendant via the cluster terminate action
            target = None
            busy_cands = []
            for cand in ids:
                if cand == root_cherry:
                    continue
                kids = await cdp.eval(
                    "(()=>{const e=document.querySelector('[data-cluster-node=\"%s\"],[data-cluster-render-node=\"%s\"]');"
                    "return e?{state:e.getAttribute('data-cluster-state')||e.getAttribute('data-state')}:null;})()"
                    % (cand, cand), timeout=4)
                if kids and str((kids or {}).get("state")) in ("running", "busy", "writing"):
                    busy_cands.append(cand)
                    if os.environ.get("R17_CHILD_TARGET_PICK") != "last":
                        break
            # A2/W7 instrument option (default unchanged): pick the LAST busy candidate.
            # The hardened tree's tail child (c3) runs the long tail ping, so `last` is the
            # most likely target to still be busy when the terminate confirm lands.
            target = (busy_cands[-1] if busy_cands else None)
            rec["child_stop_busy_candidates"] = busy_cands
            rec["child_stop_target"] = target
            if not target:
                rec.update(verdict="UNDECIDABLE", reason="no_busy_child_anchor_for_control_arm")
                return rec
            rec.setdefault("pointer_steps", {})
            # select the node first: the row action affordance renders on selection.
            # R17-RERUN-V3: real CDP trusted pointer (never DOM .click()).
            node_sel = ('[data-cluster-node="%s"],[data-cluster-render-node="%s"]'
                        % (target, target))
            sel_ret = await rp.real_click(cdp, node_sel, note="child select")
            rec["child_select_click"] = sel_ret
            rec["pointer_steps"]["select"] = sel_ret
            if not _rp_gate_ok(sel_ret):
                rec.update(verdict=_rp_gate_verdict(sel_ret),
                           reason="pointer_step_select:%s"
                           % (sel_ret.get("reason") or "real_pointer_gate"))
                return rec
            await asyncio.sleep(0.8)
            support = await cdp.eval(ROOT_TERM_JS % json.dumps(target), timeout=6)
            rec["child_terminate_affordance"] = support
            if not (support or {}).get("count"):
                rec.update(verdict="UNDECIDABLE", reason="child_terminate_affordance_missing")
                return rec
            try:
                await _step(rec, "observer_install",
                            lambda: cdp.eval(P.OBS_MULTI % json.dumps(ids), timeout=8),
                            timeout=10, retries=1, deadline=deadline)
            except StepFailure as sf:
                rec.update(verdict="UNDECIDABLE", reason=sf.reason,
                           gate_class=sf.gate_class, gate_subreason=sf.gate_subreason,
                           failure=sf.to_dict())
                return rec
            await asyncio.sleep(0.15)
            act_sel = ('[data-cluster-action="terminate"][data-cluster-action-target="%s"]'
                       % target)
            ACT = await rp.real_click(cdp, act_sel, note="child terminate")
            rec["action"] = ACT
            rec["pointer_steps"]["action"] = ACT
            if not _rp_gate_ok(ACT):
                rec.update(verdict=_rp_gate_verdict(ACT),
                           reason="pointer_step_action:%s"
                           % (ACT.get("reason") or "real_pointer_gate"))
                return rec
            modal = {}
            t_modal0 = time.monotonic()
            for _ in range(100):
                modal = await cdp.eval(L.UI_STATE_JS, timeout=4) or {}
                if modal.get("terminateModalOpen"):
                    break
                await asyncio.sleep(0.2)
            rec["terminate_modal"] = {
                "open": bool(modal.get("terminateModalOpen")),
                "waited_ms": round((time.monotonic() - t_modal0) * 1000, 1),
                "modal_text": modal.get("modalText"),
                "terminate_entry_count": modal.get("terminateEntryCount"),
            }
            if not modal.get("terminateModalOpen"):
                rec.update(verdict="UNDECIDABLE", reason="terminate_modal_not_open")
                return rec
            # R17-RERUN-V3: confirm must be a real CDP trusted pointer. Read the live DOM
            # to pick the confirm surface (confirm=true, else entry=true inside the modal);
            # never blind-guess and never fall back to a DOM click.
            confirm_sel = await _pick_confirm_selector(cdp)
            rec["confirm_selector"] = confirm_sel
            if not confirm_sel:
                rec.update(verdict="UNDECIDABLE", reason="confirm_selector_absent")
                return rec
            confirm = await rp.real_click(cdp, confirm_sel, note="terminate confirm")
            rec["confirm"] = confirm
            rec["pointer_steps"]["confirm"] = confirm
            if not _rp_gate_ok(confirm):
                rec.update(verdict=_rp_gate_verdict(confirm),
                           reason="pointer_step_confirm:%s"
                           % (confirm.get("reason") or "real_pointer_gate"))
                return rec
            rec["t_stop"] = confirm.get("t_stop")
            watch_ids = [target]
        else:
            # root-stop arm: composer pause (stop-all), real CDP trusted pointer.
            try:
                await _step(rec, "observer_install",
                            lambda: cdp.eval(P.OBS_MULTI % json.dumps(ids), timeout=8),
                            timeout=10, retries=1, deadline=deadline)
            except StepFailure as sf:
                rec.update(verdict="UNDECIDABLE", reason=sf.reason,
                           gate_class=sf.gate_class, gate_subreason=sf.gate_subreason,
                           failure=sf.to_dict())
                return rec
            obs = await cdp.eval(P.READ_MULTI, timeout=5) or {}
            rec["observer"] = {"present": obs.get("present"), "hits": obs.get("hits")}
            hits_map = (obs.get("hits") or {})
            root_hits = int(hits_map.get(root_cherry) or 0)
            rec["observer_root_hits"] = root_hits
            if not root_hits:
                rec.update(verdict="UNDECIDABLE", reason="observer_not_established")
                return rec
            # R17-RERUN-V3 s1r7: ALWAYS compact before the pause (a prior sample's
            # fullscreen may be inherited; fullscreen labels are only needed at the gate).
            # This is ONE non-KPI view toggle; it never counts for the user path.
            fsx = await rp.ensure_cluster_compact(cdp)
            rec["fs_exit_for_pause"] = fsx
            # Task B: record the view mode before the pause and the compact result.
            rec["view_mode_before_pause"] = ("fullscreen" if fsx.get("was_fullscreen")
                                             else "compact")
            rec["view_mode_at_pause"] = ("compact" if (fsx.get("compacted")
                                                       or not fsx.get("was_fullscreen"))
                                         else "fullscreen")
            await asyncio.sleep(0.15)
            pc = await rp.real_click(cdp, rp.PAUSE_SEL, note="root-stop pause")
            # one retry if the compact probe says the pause is not hittable, or hit=null
            if (fsx.get("pause_hittable") is False) or (pc.get("hit") is None):
                fsx2 = await rp.ensure_cluster_compact(cdp)
                rec["fs_exit_for_pause_retry"] = fsx2
                await asyncio.sleep(0.15)
                pc = await rp.real_click(cdp, rp.PAUSE_SEL,
                                         note="root-stop pause retry")
            # ORACLE-V4: root DOM evidence immediately before the trusted pause.
            try:
                rec["root_dom_at_pause"] = await cdp.eval(
                    P.root_dom_trail_js(root_cherry), timeout=5) or {}
            except Exception as exc:  # noqa: BLE001
                rec["root_dom_at_pause"] = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
            rec["pause"] = pc
            rec["pause_pointer"] = pc
            rec["pointer_mode"] = "real"
            rec["dom_click_used"] = False
            if not _rp_gate_ok(pc):
                rec["pause_final_trusted_n"] = int(pc.get("trusted_n") or 0)
                rec["pause_final_hit"] = pc.get("hit")
                rec.update(verdict="UNDECIDABLE", reason="hit_not_in_anchor")
                return rec
            rec["t_stop"] = pc.get("t_stop")
            watch_ids = [root_cherry]

        # ---- wait terminal DOM flip (MO task end)
        # leaf FLIP55: FLIP_WATCH_S=55 (late-rescue band >41..<=55); flip_watch_end() keeps the
        # deadline clamp so the observation ceiling never extends the case wall.
        rd = {}
        observe_started = time.monotonic()
        watch_end = flip_watch_end(observe_started, deadline)
        flip_timeline = []
        flip_first_observed_at_s = None
        flip_unreadable_streak = 0
        flip_early_exit_reason = None
        while time.monotonic() < watch_end:
            try:
                rd = await cdp.eval(P.READ_MULTI, timeout=3) or {}
            except Exception as exc:  # noqa: BLE001
                rd = {"_read_error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
            _flips_now = rd.get("flips") or {}
            _hit = any(_flips_now.get(i) is not None for i in watch_ids)
            try:
                _dom = await cdp.eval(P.root_dom_trail_js(root_cherry), timeout=3) or {}
            except Exception as exc:  # noqa: BLE001
                _dom = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
            _established = flip_read_established(_dom)
            flip_unreadable_streak = 0 if _established else (flip_unreadable_streak + 1)
            flip_timeline.append({
                "t_rel_s": round(time.monotonic() - observe_started, 2),
                "t_page": _dom.get("t_page"),
                "present": _dom.get("present"),
                "state": _dom.get("state"),
                "activity": _dom.get("activity"),
                "terminated": _dom.get("terminated"),
                "node_terminal": _dom.get("node_terminal"),
                "run_id": _dom.get("run_id"),
                "read_established": _established,
                "flip_seen": _hit,
            })
            if _hit:
                flip_first_observed_at_s = round(time.monotonic() - observe_started, 2)
                break
            if flip_unreadable_exit(flip_unreadable_streak, FLIP_UNREADABLE_STREAK_MAX,
                                    time.monotonic() - observe_started,
                                    FLIP_UNREADABLE_MIN_S):
                # projection-stale: the live DOM read keeps failing; a longer window cannot
                # help (a reload is the only reveal). Stay bounded -> UNDECIDABLE(no flip).
                flip_early_exit_reason = "projection_unreadable_streak"
                break
            await asyncio.sleep(0.5)
        flips = (rd.get("flips") or {})
        t_ui = flips.get(watch_ids[0])
        rec["t_ui"] = t_ui
        rec["flips"] = {k: v for k, v in flips.items() if v is not None}
        rec["watch_ids"] = watch_ids
        rec["mut"] = rd.get("mut")
        rec["flip_observe_window_s"] = FLIP_WATCH_S
        rec["flip_window_s"] = FLIP_WATCH_S  # leaf FLIP55: configured ceiling (41 -> 55)
        rec["flip_watch_budget_ms"] = round(
            max(0.0, watch_end - observe_started) * 1000, 1)
        rec["flip_early_exit_reason"] = flip_early_exit_reason
        rec["flip_unreadable_streak_final"] = flip_unreadable_streak
        rec["flip_observe_elapsed_s"] = round(time.monotonic() - observe_started, 2)
        rec["flip_wait_ms"] = round((time.monotonic() - observe_started) * 1000, 1)
        rec["flip_first_observed_at_s"] = flip_first_observed_at_s
        rec["flip_late_rescued"] = flip_late_rescued(flip_first_observed_at_s)
        rec["root_dom_timeline"] = flip_timeline
        # data-run-id appearance/disappearance timeline (task B).
        _rid = [(e["t_rel_s"], e["run_id"]) for e in flip_timeline
                if e.get("run_id")]
        _rid_disappear = None
        for _i in range(1, len(flip_timeline)):
            if flip_timeline[_i - 1].get("run_id") and not flip_timeline[_i].get("run_id"):
                _rid_disappear = flip_timeline[_i]["t_rel_s"]
                break
        rec["run_id_timeline"] = {
            "first_seen_s": (_rid[0][0] if _rid else None),
            "last_seen_s": (_rid[-1][0] if _rid else None),
            "disappeared_s": _rid_disappear,
            "ever_present": bool(_rid),
        }
        # ---- ORACLE-V4 root flip evidence (basis + the DOM values that produced it) ----
        _w = watch_ids[0]
        rec["t_ui_basis"] = (rd.get("flip_basis") or {}).get(_w) if t_ui is not None else None
        rec["root_dom_state_at_flip"] = (rd.get("flip_state") or {}).get(_w) if t_ui is not None else None
        rec["root_dom_activity_at_flip"] = ((rd.get("flip_activity") or {}).get(_w)
                                            if t_ui is not None else None)
        rec["root_dom_terminated_at_flip"] = ((rd.get("flip_term") or {}).get(_w)
                                              if t_ui is not None else None)
        rec["root_dom_node_terminal_at_flip"] = ((rd.get("flip_node_terminal") or {}).get(_w)
                                                 if t_ui is not None else None)
        rec["observer_installed_at"] = rd.get("installedAt")
        rec["observer_install_to_stop_ms"] = (
            round(float(rec["t_stop"]) - float(rd.get("installedAt")), 1)
            if (rec.get("t_stop") is not None and rd.get("installedAt") is not None) else None)
        try:
            rec["root_dom_at_end"] = await cdp.eval(
                P.root_dom_trail_js(root_cherry), timeout=5) or {}
        except Exception as exc:  # noqa: BLE001
            rec["root_dom_at_end"] = {"error": "%s:%s" % (type(exc).__name__, str(exc)[:120])}
        # Task B: after a 30s no-flip window, ONE read-only refresh/re-open to see whether it
        # reveals a terminal state. It is recorded as reveal latency and NEVER counts as t_ui.
        rec["reveal_probe"] = None
        if t_ui is None:
            rec["reveal_probe"] = await _reveal_probe(cdp, root_cherry, observe_started)
        rec["root_dom_no_flip"] = bool(t_ui is None)
        rec["root_flip_policy"] = "state∈{cancelled,failed} | terminated=true | activity=terminal | node_terminal∈{cancelled,failed}; completed/succeeded NOT terminal"
        rec["read"] = {"present": rd.get("present"), "rec": rd.get("rec"), "recAt": rd.get("recAt"),
                       "evt": rd.get("evt"), "evt2": rd.get("evt2"), "seq": rd.get("seq")}
        # ORACLE-V4: a flip timestamp BEFORE the trusted stop cannot be a stop measurement
        # (it is a pre-existing terminal state, e.g. a stale store-first fact). Never let it
        # produce a negative D_total that still passes the valid predicate.
        _pre_stop_flip = (t_ui is not None and rec.get("t_stop") is not None
                          and float(t_ui) < float(rec.get("t_stop")))

        # R18 child-stop instrument fix (器械修复，不改产品语义):
        # child-stop 的 kernel 终态证据必须是 **目标 child** 的 session.terminal，而非 root。
        # DOM flip 已由 watch_ids=[target] 选到目标 child（下方 t_ui）；此处把 kernel 终态证据
        # 对齐到同一目标（agents.db cherry->kernel 映射，针对登记滞后做有界重试）。root 路径不变；
        # 绝不放宽 root/child 混池（root 仍取 root_k）。
        if args.mode == "child-stop":
            _tgt = rec.get("child_stop_target")
            _tgt_k = None
            for _ in range(50):  # 有界 ~10s 映射滞后重试，非无界等待
                try:
                    _tgt_k = L.kernel_ids_for([_tgt]).get(_tgt) if _tgt else None
                except Exception:  # noqa: BLE001
                    _tgt_k = None
                if _tgt_k:
                    break
                await asyncio.sleep(0.2)
            rec["child_stop_target_kernel"] = _tgt_k
            term_k = _tgt_k or root_k
            rec["terminal_kernel_scope"] = "child" if _tgt_k else "child_unresolved->root_fallback"
        else:
            term_k = root_k
            rec["terminal_kernel_scope"] = "root"
        term = await _truth_terminal_wait(term_k, deadline=deadline)
        rec["terminal"] = term
        rec["terminal_wait_ms"] = term.get("terminal_wait_ms")
        rec["terminal_delay_ms"] = term.get("terminal_delay_ms")
        # leaf FLIP55: label the kernel<->DOM disagreement shape (REPORTING only). A DOM that
        # ends `succeeded` while the kernel terminal is `interrupted` is NOT a stop terminal;
        # the sample stays invalid (`no_terminal_dom_flip_observed`), it is only named so the
        # failure class is not left as a bare dom_flip_missing.
        _tev0 = ((term or {}).get("events") or [{}])[0] or {}
        rec["dom_succeeded_vs_interrupted"] = dom_succeeded_vs_interrupted(
            t_ui=t_ui,
            dom_end=rec.get("root_dom_at_end"),
            timeline=flip_timeline,
            terminal_reason=_tev0.get("reason"))

        # ---- self-check + metrics
        pid = rt.get("pid")
        sc = {
            "mo_hits_gt0": bool(rec.get("observer_root_hits") or 0) > 0 or args.mode == "child-stop",
            "terminal_ingress_gt0": bool((term or {}).get("count") or 0) > 0,
            "commit_seq": ({"value": rd.get("seq")} if rd.get("seq") is not None
                           else {"value": None, "null_reason": "product_seq_mark_absent"}),
            "process": {"runtime_pid": pid, "alive": L.pid_alive(pid),
                        "cdp_owner_pids": [r.get("pid") for r in (owners.get(str(L.CDP_PORT)) or [])],
                        "owner_dedupe_ok": True},
        }
        sc["process"]["ok"] = bool(pid) and L.pid_alive(pid) and bool(sc["process"]["cdp_owner_pids"])
        sc["ok"] = bool(sc["mo_hits_gt0"] and sc["terminal_ingress_gt0"] and sc["process"]["ok"])
        rec["selfcheck"] = sc

        if rec.get("t_stop") is not None and t_ui is not None:
            rec["D_total"] = round(float(t_ui) - float(rec["t_stop"]), 1)
        rec["dom_flip"] = ({"root": (root_cherry in flips and flips.get(root_cherry) is not None),
                            "flip_count": len([v for v in flips.values() if v is not None]),
                            "layout_stable_count": len(ids)})
        rec["runId"] = {"value": None, "null_reason": "not_exposed_by_probe"}
        rec["terminalId"] = {"value": ((term or {}).get("events") or [{}])[0].get("terminal_id"),
                             "source": "truth_db.session.terminal"}

        if not sc["ok"]:
            rec.update(verdict="UNDECIDABLE", reason="selfcheck_failed",
                       gate_class="tui", gate_subreason="selfcheck_failed")
        elif _pre_stop_flip:
            rec.update(verdict="UNDECIDABLE", reason="pre_stop_terminal_state",
                       gate_class="tui", gate_subreason="pre_stop_terminal_state")
        elif rec["terminal"].get("count") != 1:
            rec.update(verdict="UNDECIDABLE",
                       reason="terminal_count=%s(expected 1)" % rec["terminal"].get("count"),
                       gate_class="tui", gate_subreason="terminal_count_mismatch")
        elif t_ui is None:
            # ORACLE-V4: keep the frozen reason string for the invalid classifier, and carry
            # the explicit per-sample marker + root DOM evidence in dedicated fields.
            rec.update(verdict="UNDECIDABLE", reason="no_terminal_dom_flip_observed",
                       root_dom_no_flip=True,
                       gate_class="dom", gate_subreason="root_dom_no_flip")
        else:
            rec.update(verdict="PASS", reason="same_round_stop_measured",
                       gate_class="tui", gate_subreason="root_dom_terminal_flip")
        # Failures before this point carry their own gate_class from the gate phase.
        rec.setdefault("gate_class", None)
        rec.setdefault("gate_subreason", None)
        _snapshot(rec)
    return rec


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--arm", default="clean", choices=["clean", "storm"])
    ap.add_argument("--case-id", default="stop-pilot")
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--mode", default="root-stop", choices=["root-stop", "child-stop"])
    ap.add_argument("--leaf-ping-n", type=int, default=25)
    args = ap.parse_args()
    t0 = time.monotonic()
    try:
        rec = asyncio.run(asyncio.wait_for(run(args), timeout=TOTAL_WALL_S))
    except StepFailure as sf:
        # GATE-PROBE2: a classified inner-step failure. It is NOT the total wall and must
        # never be written as `probe_total_wall_exceeded`; the step name and retry index
        # stay attached so the failure is attributable.
        rec = {"case_id": args.case_id, "verdict": "UNDECIDABLE",
               "reason": sf.reason, "gate_class": sf.gate_class,
               "gate_subreason": sf.gate_subreason, "failure": sf.to_dict(),
               "step": sf.step, "step_kind": sf.kind, "retry_n": sf.retry_n}
        pv = _partial_view()
        if pv:
            rec["partial_rec"] = pv
    except asyncio.TimeoutError:
        # Second layer only: the genuine 118s outer wall (or an inner wait_for that was
        # not routed through `_step`). Split by the actual elapsed time; never write a
        # short run as `probe_total_wall_exceeded`.
        wall = time.monotonic() - t0
        _reason, _sub = classify_wall_reason(wall, TOTAL_WALL_S)
        rec = {"case_id": args.case_id, "verdict": "UNDECIDABLE",
               "reason": _reason, "gate_class": "wall", "gate_subreason": _sub,
               "inner_timeout_mislabel": (_sub == "inner_timeout_mislabel"),
               "wall_actual_s_at_catch": round(wall, 3)}
        pv = _partial_view()
        if pv:
            rec["partial_rec"] = pv
    except Exception as exc:  # noqa: BLE001
        rec = {"case_id": args.case_id, "verdict": "UNDECIDABLE",
               "reason": "%s:%s" % (type(exc).__name__, str(exc)[:300]),
               "gate_class": "tui", "gate_subreason": "exception",
               "traceback": traceback.format_exc()[-1500:]}
    rec["wall_actual_s"] = round(time.monotonic() - t0, 3)
    os.makedirs(args.out_dir, exist_ok=True)
    path = os.path.join(args.out_dir, "stop_pilot.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"case_id": args.case_id, "verdict": rec.get("verdict"),
                      "reason": rec.get("reason"), "t_ui": rec.get("t_ui"),
                      "D_total": rec.get("D_total"), "out": path}, ensure_ascii=True))
    return 0 if rec.get("verdict") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

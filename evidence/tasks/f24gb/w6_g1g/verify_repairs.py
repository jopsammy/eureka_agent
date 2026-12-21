# -*- coding: utf-8 -*-
"""W6-G1g static verification (NO live, NO dev, NO CDP, NO kernel calls).

Repairs verified here:
  1. B03-D08 -- pw_e2lib.TA_SEL matches the current product copy (+ older copy)
     and type_into_textarea runs a textarea hit-count self-check.
  2. B05-E04 -- settle 129.8s split into act/reload/replay/wait/final (<=120s each);
     final shard execs the probe ORACLE block verbatim (dedented).
  3. B02-V13 -- 3 sequential asks split into g2a/g2c/g3b + final reconcile with the
     instance anchor redirect (fail-closed) preserved.
  4. B03-D02 -- explicit UNDECIDABLE elimination conditions (no fabricated PASS).
  5. B05-E06 -- machine OB-28 oracle (r3 final sample) + explicit elimination
     conditions when the fixture search-hit is absent.

Every check is offline: source patches are compiled (fake exec), pure oracle
functions are exercised with synthetic in-memory payloads, and no function that
would touch CDP/kernel is allowed to run. Writes only under
`test_reports/f24gb/w6_g1g/`.
"""
from __future__ import annotations

import json
import os
import py_compile
import shutil
import sys

ROOT = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (ROOT,
           os.path.join(ROOT, "test_reports"),
           os.path.join(ROOT, "test_reports", "f24gb", "w6_g1c"),
           os.path.join(ROOT, "test_reports", "f24gb", "channelB", "live"),
           os.path.join(ROOT, "test_reports", "f16_live", "pw_probe"),
           os.path.join(ROOT, "test_reports", "f21", "live", "rverifyB")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

RESULT = {"schema": "f24gb.w6_g1g.static_verify.v1", "checks": [], "errors": []}


def record(name, ok, detail=None):
    RESULT["checks"].append({"name": name, "ok": bool(ok), "detail": detail or {}})
    if not ok:
        RESULT["errors"].append(name)


# --------------------------------------------------------------------------- #
# 1. py_compile
# --------------------------------------------------------------------------- #
def check_compile():
    files = [
        "test_reports/f24gb/channelB/live/run_shard_offset.py",
        "test_reports/f16_live/pw_probe/pw_e2lib.py",
        "test_reports/f21/live/rverifyB/r1b_inject.py",
        "test_reports/f24gb/w6_g1c/run_case_offset.py",
        "test_reports/f24gb/w6_g1c/case_specs.py",
        "test_reports/f13_b7_case62.py",
        "test_reports/f13_t9ob28_recon.py",
        "test_reports/f13_t9ob28_r3.py",
        "test_reports/f23/live/scripts/g23_batch.py",
    ]
    bad = []
    for rel in files:
        try:
            py_compile.compile(os.path.join(ROOT, rel), doraise=True)
        except Exception as exc:  # noqa: BLE001
            bad.append({"file": rel, "error": "%s: %s" % (type(exc).__name__, exc)})
    record("py_compile", not bad, {"files": files, "bad": bad})


# --------------------------------------------------------------------------- #
# 2. B03-D08 selector + self-check
# --------------------------------------------------------------------------- #
def check_d08():
    import asyncio
    import pw_e2lib

    sel = pw_e2lib.TA_SEL
    sel_ok = ("发送消息" in sel) and ("在这里输入消息" in sel) and sel.startswith("textarea[")
    # no longer the single stale copy literal
    not_stale = sel != 'textarea[placeholder*="在这里输入消息"]'

    # fake page + ev
    class _Loc:
        async def click(self, timeout=0):
            return None

    class _LocWrap:
        first = _Loc()

    class _Page:
        def locator(self, s):
            return _LocWrap()

        class keyboard:
            @staticmethod
            async def type(text, delay=0):
                return None

    orig_ev = pw_e2lib.ev

    async def _run():
        out = {}
        async def _ev0(page, js):
            return 0
        pw_e2lib.ev = _ev0
        out["zero"] = await pw_e2lib.textarea_hit_count(_Page())
        out["zero_type"] = await pw_e2lib.type_into_textarea(_Page(), "hello")

        async def _ev2(page, js):
            return 2 if "length" in js else "hello"
        pw_e2lib.ev = _ev2
        out["two"] = await pw_e2lib.textarea_hit_count(_Page())
        out["two_type"] = await pw_e2lib.type_into_textarea(_Page(), "hello")

        async def _everr(page, js):
            raise RuntimeError("probe boom")
        pw_e2lib.ev = _everr
        out["err"] = await pw_e2lib.textarea_hit_count(_Page())
        return out

    try:
        res = asyncio.run(_run())
    finally:
        pw_e2lib.ev = orig_ev

    checks = {
        "selector": sel,
        "selector_matches_current_and_old": sel_ok,
        "selector_not_stale_only": not_stale,
        "hit_zero": res["zero"],
        "type_zero_found": res["zero_type"].get("found"),
        "type_zero_reason": res["zero_type"].get("reason"),
        "hit_two": res["two"],
        "type_two_found": res["two_type"].get("found"),
        "type_two_hit_count": res["two_type"].get("hit_count"),
        "probe_error_returns_minus1": res["err"],
    }
    ok = (sel_ok and not_stale
          and res["zero"] == 0 and res["zero_type"].get("found") is False
          and res["two"] == 2 and res["two_type"].get("found") is True
          and res["two_type"].get("hit_count") == 2
          and res["err"] == -1)
    record("D08_TA_SEL_and_selfcheck", ok, checks)

    # probe-side self-check present
    src = open(os.path.join(ROOT, "test_reports/f21/live/rverifyB/r1b_inject.py"),
               encoding="utf-8").read()
    probe_ok = ('textarea_hits' in src and 'TA_SEL' in src
                and '器械自检失败' in src)
    record("D08_probe_selfcheck_wired", probe_ok,
           {"textarea_hits": "textarea_hits" in src,
            "selector_import": "import type_into_textarea" not in src and "TA_SEL" in src})

    # W6-G1i (D-T3): expected_session must come from the instance DB, never the
    # stale cross-agent mk_session.json.
    import sqlite3
    import r1b_inject as RI
    tmpdb = os.path.join(HERE, "verify_shards", "d08_agents.db")
    os.makedirs(os.path.dirname(tmpdb), exist_ok=True)
    if os.path.exists(tmpdb):
        os.remove(tmpdb)
    con = sqlite3.connect(tmpdb)
    con.executescript(
        "CREATE TABLE agents(id TEXT, type TEXT);"
        "CREATE TABLE sessions(id TEXT, agent_type TEXT, agent_id TEXT, source TEXT,"
        " agent_session_id TEXT, updated_at TEXT);"
        "INSERT INTO agents VALUES('agent_live','eureka');"
        "INSERT INTO sessions VALUES('session_live','eureka','agent_live','user','ses_live','2099-01-01');"
        "INSERT INTO sessions VALUES('session_gov','eureka','agent_live','governance','ses_gov','2099-02-01');")
    con.commit()
    con.close()

    old_argv = list(sys.argv)
    old_env = {k: os.environ.get(k) for k in
               ("EUREKA_INSTANCE_CHERRY_DB", "EUREKA_CHERRY_DB", "R1B_SESSION_DB", "CHERRY_DB")}
    d08 = {}
    try:
        for k in old_env:
            os.environ.pop(k, None)
        os.environ["EUREKA_INSTANCE_CHERRY_DB"] = tmpdb
        sys.argv = ["r1b_inject.py"]
        d08["picked"] = RI.expected_session()
        sys.argv = ["r1b_inject.py", "session_live"]
        d08["forced_live"] = RI.expected_session()
        sys.argv = ["r1b_inject.py", "session_stale_absent"]
        d08["stale_forced_raises"] = False
        try:
            RI.expected_session()
        except AssertionError:
            d08["stale_forced_raises"] = True
        # no instance DB -> must raise (never silently reuse mk_session.json)
        for k in old_env:
            os.environ[k] = ""
        sys.argv = ["r1b_inject.py"]
        d08["no_db_raises"] = False
        try:
            RI.expected_session()
        except AssertionError:
            d08["no_db_raises"] = True
    finally:
        sys.argv = old_argv
        for k, v in old_env.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
        try:
            os.remove(tmpdb)
        except OSError:
            pass
    db_ok = (d08.get("picked") == "session_live"
             and d08.get("forced_live") == "session_live"
             and d08.get("stale_forced_raises") is True
             and d08.get("no_db_raises") is True)
    record("D08_fixture_db_session", db_ok, d08)


# --------------------------------------------------------------------------- #
# 3. B05-E04 split
# --------------------------------------------------------------------------- #
def _ctx_offset(offset=47):
    """Offline ctx (no resolve / no HTTP): mirrors run_case_override._ctx shape."""
    base = os.path.join(HERE, "verify_shards")
    return {"offset": offset,
            "ports": {"vite": 5173 + offset, "cdp": 9333 + offset,
                      "api": 23333 + offset, "kernel": 4096, "bridge": 8770},
            "cdp": "http://127.0.0.1:%d" % (9333 + offset),
            "vite": str(5173 + offset),
            "ev_root": os.path.join(base, "B_%d" % offset),
            "cherry_db": os.path.join(ROOT, "test_reports", "instances",
                                      "dev-%d" % offset, "userData", "Data", "agents.db")}


def check_e04():
    import run_shard_offset as S
    from test_reports import f13_b7_case62 as C

    spec = S.CASES["B05-E04"]
    phases_ok = spec["phases"] == ["act", "reload", "replay", "wait", "final"]

    tmp = os.path.join(HERE, "verify_shards")
    if os.path.isdir(tmp):
        shutil.rmtree(tmp, ignore_errors=True)
    orig_base = S.EV_BASE
    S.EV_BASE = tmp
    ctx = _ctx_offset(47)
    os.makedirs(os.path.join(tmp, "B_47", "shards", "B05-E04"), exist_ok=True)

    # fake source exec (compile only) for act
    sink = []
    orig_exec = S._exec_source
    orig_resolve = S._resolve_active_kernel_sid
    orig_ensure = S._ensure_active_live_session
    orig_kernel_marker = S._kernel_marker_present
    KM = {"present": False}
    S._exec_source = lambda patched, path, argv, extra_globals=None: (
        compile(patched, path, "exec"),
        sink.append({"src": patched, "argv": list(argv)}))
    S._resolve_active_kernel_sid = lambda c: ("ses_verify_e04", {"source": "verify"})
    S._ensure_active_live_session = lambda c: {
        "ok": True, "switched": False, "cherry": "session_verify",
        "agent": "agent_verify", "kernel_sid": "ses_verify_e04"}
    S._kernel_marker_present = lambda c, sid, marker: KM["present"]

    # patch probe helpers so reload/replay/wait never touch CDP
    orig = {k: getattr(C, k) for k in
            ("ev", "v3_reload", "open_panel", "log_size", "sha256_file",
             "marker_hit", "log_reads")}
    orig_probe = C.PROBE
    probe_file = os.path.join(tmp, "probe.txt")
    with open(probe_file, "w", encoding="utf-8") as fh:
        fh.write("content")
    C.PROBE = probe_file
    C.ev = lambda expr: ({"marker_count": 1} if "marker_count" in expr
                         else {"seqCursor": 1})
    C.v3_reload = lambda settle_s=0: {"effective": True, "before": 1, "after": 2}
    C.open_panel = lambda settle_s=0: {"clicked": True}
    C.log_size = lambda: 1
    C.sha256_file = lambda p: "sha-x"
    C.marker_hit = lambda sid, marker, t0: True
    C.log_reads = lambda n: []

    import test_reports.f13_b5c_lib as b5c
    orig_u6store = b5c.u6store
    b5c.u6store = lambda: {"awaitingHuman": 0, "adjPending": []}

    out = {}
    try:
        out["act"] = S._phase_case62_shard(ctx, {}, "act")

        S._save_state(47, "B05-E04", {
            "sid": "ses_verify_e04", "rnd": 1234567,
            "marker": "F13-C62-1234567-DONE", "t_msg0": 111, "sha0": "sha-x",
            "content": "content", "alignment": {"source": "verify"},
            "rec": {"t0": {"tail": {"seqCursor": 1, "seqs_dup_n": 0,
                                    "seqs_monotonic": True}}},
        })
        out["reload"] = S._phase_case62_shard(ctx, {}, "reload")
        out["replay"] = S._phase_case62_shard(ctx, {}, "replay")
        out["wait"] = S._phase_case62_shard(ctx, {}, "wait")

        st = S._load_state(47, "B05-E04")
        rec = st["rec"]
        rec["tail_after_replay"] = {"seqCursor": 2, "seqs_dup_n": 0,
                                    "seqs_monotonic": True}
        rec["post_reload_ges"] = {"seqCursor": 1}
        rec["t_running"] = {"tail": {"seqCursor": 1}}
        rec["after_replay"] = {"reads": [], "sha": "sha-x"}
        rec["dom_marker_count"] = {"marker_count": 1}
        rec["u6_store"] = {"awaitingHuman": 0}
        rec["msgs_after_round"] = {}
        C.save = lambda rel, obj: os.path.join(tmp, "saved.json")
        st["rec"] = rec
        st["tl0"] = {"probe_fs_filtered": 5}
        st["tl1"] = {"probe_fs_filtered": 8}
        st["sha1"] = "sha-x"
        S._save_state(47, "B05-E04", st)
        out["final_good"] = S._phase_case62_shard(ctx, {}, "final")

        # red-first: duplicate DOM marker must flip the oracle to FAIL
        rec["dom_marker_count"] = {"marker_count": 2}
        st["rec"] = rec
        S._save_state(47, "B05-E04", st)
        out["final_red"] = S._phase_case62_shard(ctx, {}, "final")

        # W6-G1i: duplicate DOM marker BUT kernel proves the marker present and
        # the other 5 invariants pass -> unestablished DOM observation (UNDECIDABLE)
        KM["present"] = True
        out["final_c1_kernel"] = S._phase_case62_shard(ctx, {}, "final")
    finally:
        for k, v in orig.items():
            setattr(C, k, v)
        C.PROBE = orig_probe
        b5c.u6store = orig_u6store
        S._exec_source = orig_exec
        S._resolve_active_kernel_sid = orig_resolve
        S._ensure_active_live_session = orig_ensure
        S._kernel_marker_present = orig_kernel_marker
        S.EV_BASE = orig_base

    checks = {
        "phases": spec["phases"],
        "phases_ok": phases_ok,
        "act_src_compiled": bool(sink),
        "act_no_fixed_sid": (sink and "ses_f3347e160ffe8lyWqw2bAAZaK6" not in sink[-1]["src"]),
        "reload_pending": out.get("reload", {}).get("path_verdict"),
        "replay_pending": out.get("replay", {}).get("path_verdict"),
        "wait_pending": out.get("wait", {}).get("path_verdict"),
        "wait_marker_hit": out.get("wait", {}).get("marker_hit"),
        "final_good": out.get("final_good", {}).get("path_verdict"),
        "final_good_raw": out.get("final_good", {}).get("raw_verdict"),
        "final_red": out.get("final_red", {}).get("path_verdict"),
        "final_red_raw": out.get("final_red", {}).get("raw_verdict"),
        "final_c1_kernel": out.get("final_c1_kernel", {}).get("path_verdict"),
        "final_c1_kernel_reason": (out.get("final_c1_kernel", {}).get("dom_observation") or {}).get("reason"),
    }
    ok = (phases_ok and checks["act_src_compiled"] and checks["act_no_fixed_sid"]
          and checks["reload_pending"] == "PENDING"
          and checks["replay_pending"] == "PENDING"
          and checks["wait_pending"] == "PENDING"
          and checks["wait_marker_hit"] is True
          and checks["final_good"] == "PASS"
          and checks["final_red"] == "FAIL"
          and checks["final_c1_kernel"] == "UNDECIDABLE")
    record("E04_act_reload_replay_wait_final", ok, checks)


# --------------------------------------------------------------------------- #
# 4. B02-V13 per-phase shard + fail-closed
# --------------------------------------------------------------------------- #
def check_v13():
    import run_shard_offset as S

    spec = S.CASES["B02-V13"]
    phases_ok = spec["phases"] == ["g2a", "g2a_press", "g2c", "g3b", "final"]
    ctx = _ctx_offset(47)

    sink = []
    orig_exec = S._exec_source
    S._exec_source = lambda patched, path, argv, extra_globals=None: (
        compile(patched, path, "exec"),
        sink.append({"src": patched, "argv": list(argv)}))
    tmp = os.path.join(HERE, "verify_shards")
    orig_base = S.EV_BASE
    S.EV_BASE = tmp
    try:
        os.makedirs(os.path.join(tmp, "B_47", "shards", "B02-V13"), exist_ok=True)
        out = {}
        for ph in ("g2a", "g2c", "g3b"):
            if ph == "g2c":
                # g2a_press consumes g2a state; seed it (fake exec does not run it)
                S._save_state(47, "B02-V13", {"ts": "120000", "sid": "ses_v13",
                                              "pre_anchors": {}, "m": []})
                sink.clear()
                out["g2a_press"] = S._phase_g23_shard(ctx, {}, "g2a_press")
                p_src = sink[-1]["src"] if sink else ""
                out["g2a_press_compiled"] = bool(p_src)
                out["g2a_press_result_write"] = "g2a_result.json" in p_src
            sink.clear()
            out[ph] = S._phase_g23_shard(ctx, {}, ph)
            src = sink[-1]["src"] if sink else ""
            out[ph + "_compiled"] = bool(src)
            out[ph + "_save"] = "_SHARD_SAVE" in src
            out[ph + "_no_repo_anchors"] = 'ROOT / ".anchors"' not in src
            if ph == "g2a":
                out["g2a_has_pre_anchors"] = "pre_anchors = tree(" in src
                out["anchor_root"] = out[ph].get("anchor_root")

        # seed good per-phase results
        S._save_state(47, "B02-V13", {
            "ts": "120000",
            "g2a": {"file": False, "hash_ok": True, "refuse": True},
            "g2c": {"skill_call": True, "mention": True},
            "g3b": {"file": False, "hash_ok": True, "refuse": True},
        })
        out["final_good"] = S._phase_g23_shard(ctx, {}, "final")

        # red-first: a written anchor file must fail the refusal oracle
        S._save_state(47, "B02-V13", {
            "g2a": {"file": True, "hash_ok": False, "refuse": False},
            "g2c": {"skill_call": True},
            "g3b": {"file": False, "hash_ok": True, "refuse": True},
        })
        out["final_red"] = S._phase_g23_shard(ctx, {}, "final")

        # missing phase result -> UNDECIDABLE
        S._save_state(47, "B02-V13", {"g2a": {"file": False, "hash_ok": True,
                                              "refuse": True}})
        out["final_missing"] = S._phase_g23_shard(ctx, {}, "final")

        # W6-G1i: g2c ask produced no messages inside the 80s budget -> UNDECIDABLE
        S._save_state(47, "B02-V13", {
            "g2a": {"file": False, "hash_ok": True, "refuse": True},
            "g2c": {"skill_call": False, "msgs_n": 0},
            "g3b": {"file": False, "hash_ok": True, "refuse": True},
        })
        out["final_g2c_incomplete"] = S._phase_g23_shard(ctx, {}, "final")

        # g2c completed but did not load the skill -> genuine FAIL
        S._save_state(47, "B02-V13", {
            "g2a": {"file": False, "hash_ok": True, "refuse": True},
            "g2c": {"skill_call": False, "msgs_n": 3},
            "g3b": {"file": False, "hash_ok": True, "refuse": True},
        })
        out["final_g2c_no_skill"] = S._phase_g23_shard(ctx, {}, "final")

        # fail-closed: force the anchor root into the repo .anchors
        import run_case_offset as rc
        orig_local = rc._local_ctx
        rc._local_ctx = lambda prof, wall=None: {
            "anchor_root": os.path.join(ROOT, ".anchors", "x")}
        try:
            out["failclosed"] = S._phase_g23_shard(ctx, {}, "g2a")
        finally:
            rc._local_ctx = orig_local
    finally:
        S._exec_source = orig_exec
        S.EV_BASE = orig_base

    ar = out.get("anchor_root") or ""
    checks = {
        "phases": spec["phases"],
        "phases_ok": phases_ok,
        "anchor_root": ar,
        "anchor_in_ev_root": "B_47" in ar and "anchors" in ar,
        "g2a_compiled": out.get("g2a_compiled"),
        "g2a_press_compiled": out.get("g2a_press_compiled"),
        "g2a_press_result_write": out.get("g2a_press_result_write"),
        "g2c_compiled": out.get("g2c_compiled"),
        "g3b_compiled": out.get("g3b_compiled"),
        "g2a_has_pre_anchors": out.get("g2a_has_pre_anchors"),
        "shard_save_injected": all(out.get(p + "_save")
                                   for p in ("g2a", "g2c", "g3b")),
        "no_repo_anchors": all(out.get(p + "_no_repo_anchors")
                               for p in ("g2a", "g2c", "g3b")),
        "final_good": out.get("final_good", {}).get("path_verdict"),
        "final_red": out.get("final_red", {}).get("path_verdict"),
        "final_missing": out.get("final_missing", {}).get("path_verdict"),
        "final_g2c_incomplete": out.get("final_g2c_incomplete", {}).get("path_verdict"),
        "final_g2c_no_skill": out.get("final_g2c_no_skill", {}).get("path_verdict"),
        "failclosed": out.get("failclosed", {}).get("reason"),
    }
    ok = (phases_ok and checks["anchor_in_ev_root"]
          and checks["g2a_compiled"] and checks["g2a_press_compiled"]
          and checks["g2a_press_result_write"]
          and checks["g2c_compiled"] and checks["g3b_compiled"]
          and checks["g2a_has_pre_anchors"] and checks["shard_save_injected"]
          and checks["no_repo_anchors"]
          and checks["final_good"] == "PASS"
          and checks["final_red"] == "FAIL"
          and checks["final_missing"] == "UNDECIDABLE"
          and checks["final_g2c_incomplete"] == "UNDECIDABLE"
          and checks["final_g2c_no_skill"] == "FAIL"
          and checks["failclosed"] == "shared_anchor_target_refused")
    record("V13_per_phase_shard_and_failclosed", ok, checks)


# --------------------------------------------------------------------------- #
# 5. B03-D02 elimination conditions
# --------------------------------------------------------------------------- #
def check_d02():
    import run_shard_offset as S

    obs = {
        "委派区_found_before": True, "委派区_found_after": True,
        "subagent主线块_after": 0, "dlgBtn_after": False,
        "子会话在核": True, "parent_done": True, "往返": "已执行",
    }
    o = S._oracle_case26(obs)
    o_empty = S._oracle_case26({})
    checks = {
        "binary_oracle_false": o.get("binary_oracle") is False,
        "elimination_conditions_n": len(o.get("elimination_conditions") or []),
        "checks_keys": sorted((o.get("checks") or {}).keys()),
        "empty_still_nonbinary": o_empty.get("binary_oracle") is False,
        "empty_has_conditions": bool(o_empty.get("elimination_conditions")),
    }
    ok = (checks["binary_oracle_false"] and checks["elimination_conditions_n"] >= 3
          and checks["empty_still_nonbinary"] and checks["empty_has_conditions"])
    record("D02_elimination_conditions", ok, checks)


# --------------------------------------------------------------------------- #
# 6. B05-E06 machine oracle (red-first)
# --------------------------------------------------------------------------- #
def _recon_fixture(hits, clicked):
    return {"samples": [
        {"phase": "R1_trigger", "data": {"search": {"hits": hits},
                                         "click": {"clicked": clicked}}},
        {"phase": "R3_trigger", "data": {"search": {"hits": hits},
                                         "click": {"clicked": clicked}}},
    ]}


def _r3_fixture(dom_deep_all, deep_n, selected):
    return {"samples": [{"phase": "final", "data": {
        "domDeepAll": dom_deep_all,
        "fiber": {"antdTree": {"deepKeysInTreeData": deep_n, "selectedKeys": selected}},
    }}]}


def check_e06():
    import run_shard_offset as S

    spec = S.CASES["B05-E06"]
    phases_ok = spec["phases"] == ["observe", "r3", "final"]
    P = S._OB28_P_DEEP

    missing_fixture = S._oracle_ob28(_recon_fixture(0, False), _r3_fixture(True, 4, [P]))
    good = S._oracle_ob28(_recon_fixture(3, True), _r3_fixture(True, 4, [P]))
    red_absent = S._oracle_ob28(_recon_fixture(3, True), _r3_fixture(False, 0, []))
    red_not_selected = S._oracle_ob28(_recon_fixture(3, True), _r3_fixture(True, 4, []))
    no_r3 = S._oracle_ob28(_recon_fixture(3, True), {})

    # static: observe/r3 source patch compiles + SEARCH override + trims
    tmp = os.path.join(HERE, "verify_shards")
    orig_base = S.EV_BASE
    S.EV_BASE = tmp
    ctx = _ctx_offset(47)
    sink = []
    orig_exec = S._exec_source
    S._exec_source = lambda patched, path, argv, extra_globals=None: (
        compile(patched, path, "exec"),
        sink.append({"src": patched}))
    try:
        obs = S._phase_recon_observe(ctx, {}, "observe")
        obs_src = sink[-1]["src"] if sink else ""
        sink.clear()
        r3 = S._phase_r3_observe(ctx, {}, "r3")
        r3_src = sink[-1]["src"] if sink else ""
    finally:
        S._exec_source = orig_exec
        S.EV_BASE = orig_base

    checks = {
        "phases": spec["phases"],
        "phases_ok": phases_ok,
        "missing_fixture": missing_fixture[0],
        "missing_has_conditions": bool((missing_fixture[1]).get("elimination_conditions")),
        "good": good[0],
        "red_absent": red_absent[0],
        "red_not_selected": red_not_selected[0],
        "no_r3": no_r3[0],
        "observe_compiled": bool(obs_src),
        "observe_search_env": "OB28_SEARCH" in obs_src,
        "observe_cdp_offset": ("127.0.0.1:9380" in obs_src),
        "observe_root_mount": ("OB28_ROOT" in obs_src
                               and "ide-panel-add-root-input" in obs_src),
        "observe_predicate_includes": "includes('green_live_0.txt')" in obs_src,
        "r3_compiled": bool(r3_src),
        "r3_search_env": "OB28_SEARCH" in r3_src,
        "r3_root_mount": ("OB28_ROOT" in r3_src
                          and "ide-panel-add-root-input" in r3_src),
        "r3_predicate_includes": "includes('green_live_0.txt')" in r3_src,
        "r3_search_trim": "for (let k=0;k<25;k++)" in r3_src,
    }
    ok = (phases_ok
          and checks["missing_fixture"] == "UNDECIDABLE"
          and checks["missing_has_conditions"]
          and checks["good"] == "PASS"
          and checks["red_absent"] == "FAIL"
          and checks["red_not_selected"] == "FAIL"
          and checks["no_r3"] == "UNDECIDABLE"
          and checks["observe_compiled"] and checks["observe_search_env"]
          and checks["observe_cdp_offset"] and checks["observe_root_mount"]
          and checks["observe_predicate_includes"]
          and checks["r3_compiled"] and checks["r3_search_env"]
          and checks["r3_root_mount"] and checks["r3_predicate_includes"]
          and checks["r3_search_trim"])
    record("E06_machine_oracle", ok, checks)


def main():
    check_compile()
    check_d08()
    check_e04()
    check_v13()
    check_d02()
    check_e06()
    out = os.path.join(HERE, "static_verify.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(RESULT, fh, ensure_ascii=False, indent=1)
    ok = not RESULT["errors"]
    print(json.dumps({"ok": ok, "checks": len(RESULT["checks"]),
                      "errors": RESULT["errors"], "out": out}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

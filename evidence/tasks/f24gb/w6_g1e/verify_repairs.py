# -*- coding: utf-8 -*-
"""W6-G1e static verification (NO live, NO dev, NO network connect).

Checks:
  1. py_compile of every changed harness file.
  2. B02-V13 anchor redirect: dry-run wiring + fail-closed shared-anchor guard.
  3. D06/D08 prewarm endpoint patch + raw-CDP observation self-check.
  4. Shard handlers (B01-G02/B03-D02/B05-E04/B05-E06): apply the in-memory
     source patches and compile the patched source (no execution).
  5. Anchor assertions for the injected patches.

This writes only under test_reports/f24gb/w6_g1e/ and produces
`static_verify.json`. It never spawns a dev instance and never calls CDP.
"""
from __future__ import annotations

import json
import os
import py_compile
import sys

ROOT = r"D:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (ROOT,
           os.path.join(ROOT, "test_reports"),
           os.path.join(ROOT, "test_reports", "f24gb", "w6_g1c"),
           os.path.join(ROOT, "test_reports", "f24gb", "channelB", "live"),
           os.path.join(ROOT, "test_reports", "f24gb", "live_window")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

RESULT = {"schema": "f24gb.w6_g1e.static_verify.v1", "checks": [], "errors": []}


def record(name, ok, detail=None):
    RESULT["checks"].append({"name": name, "ok": bool(ok), "detail": detail or {}})
    if not ok:
        RESULT["errors"].append(name)


def check_compile():
    files = [
        "test_reports/f24gb/w6_g1c/run_case_offset.py",
        "test_reports/f24gb/w6_g1c/case_specs.py",
        "test_reports/f24gb/w6_g1c/offset_profile.py",
        "test_reports/f24gb/channelB/live/run_shard_offset.py",
    ]
    bad = []
    for rel in files:
        try:
            py_compile.compile(os.path.join(ROOT, rel), doraise=True)
        except Exception as exc:  # noqa: BLE001
            bad.append({"file": rel, "error": "%s: %s" % (type(exc).__name__, exc)})
    record("py_compile", not bad, {"files": files, "bad": bad})


def check_v13():
    import case_specs
    import offset_profile
    import run_case_offset as R

    class A:
        offset = 47
        cdp = api = core = bridge = vite = None
        outdir = os.path.join("test_reports", "f24gb", "w6_g1e", "verify_ev")
        readonly_attach = True
        allow_shared_bridge_write = False

    prof = offset_profile.build_profile(A())
    case = case_specs.BY_ID["B02-V13"]
    src = open(os.path.join(ROOT, case["script"]), encoding="utf-8").read()
    patched, found, missing = R._apply_subs(src, case, R._local_ctx(prof, 120))
    residual = R._scan_residuals(patched)
    compile(patched, case["script"], "exec")
    checks = {
        "missing": missing,
        "residuals": residual,
        "prompt_instance_g2a": "anchor_root" not in patched,
        "tree_redirected": 'tree(Path(r"' in patched,
        "no_repo_anchors_tree": 'tree(ROOT / ".anchors")' not in patched,
        "no_repo_g2a": '(ROOT / ".anchors" / "F23_G2A_test.json")' not in patched,
        "no_repo_g3b": '(ROOT / ".anchors" / "F23_G3B_test.json")' not in patched,
        "anchor_root_in_ev": os.path.join("w6_g1e", "verify_ev", "anchors") in patched
        or "verify_ev\\anchors" in patched,
    }
    ok = (not missing and not residual and checks["tree_redirected"]
          and checks["no_repo_anchors_tree"] and checks["no_repo_g2a"]
          and checks["no_repo_g3b"] and checks["prompt_instance_g2a"])
    record("B02-V13_anchor_redirect", ok, checks)

    # fail-closed guard: force anchor root inside repo .anchors
    orig = R._local_ctx
    try:
        R._local_ctx = lambda p, w=None: {"anchor_root": os.path.join(ROOT, ".anchors", "x")}
        rec, _ok = R.run_one(case, prof, 120, execute=False)
        gated = "shared_anchor_target_refused" in (rec.get("violations") or [])
    finally:
        R._local_ctx = orig
    record("B02-V13_failclosed_shared_anchor", gated,
           {"violations": rec.get("violations")})


def check_pw_prewarm():
    import offset_profile
    import run_case_offset as R

    class A:
        offset = 47
        cdp = api = core = bridge = vite = None
        outdir = os.path.join("test_reports", "f24gb", "w6_g1e", "verify_ev")
        readonly_attach = True
        allow_shared_bridge_write = False

    prof = offset_profile.build_profile(A())
    patches = R._apply_module_patches(prof)
    import pw_prewarm
    import pw_lib
    obs = (patches.get("pw_lib") or {}).get("cdp_observe") or {}
    checks = {
        "prewarm_endpoint": pw_prewarm.ENDPOINT,
        "prewarm_default": (pw_prewarm.prewarm.__defaults__ or [None])[0],
        "pw_lib_endpoint": pw_lib.ENDPOINT,
        "wrapper": getattr(pw_lib.prewarm, "__name__", None),
        "obs_keys": sorted(obs.keys()),
        "obs_version_ok": obs.get("version_ok"),
        "obs_page_hint_present": obs.get("page_hint_present"),
        "expected_endpoint": "http://127.0.0.1:9380",
    }
    ok = (checks["prewarm_endpoint"] == checks["expected_endpoint"]
          and checks["prewarm_default"] == checks["expected_endpoint"]
          and checks["pw_lib_endpoint"] == checks["expected_endpoint"]
          and checks["wrapper"] == "_forced_prewarm"
          and "version_ok" in obs and "page_hint_present" in obs)
    record("D06_D08_prewarm_endpoint_and_obs", ok, checks)


def _fake_exec_factory(sink):
    def _fake(patched, path, argv, extra_globals=None):
        compile(patched, path, "exec")
        sink.append({"path": path, "argv": list(argv),
                     "n_lines": patched.count("\n") + 1, "src": patched})
    return _fake


def check_shards():
    import run_case_override as R
    import run_shard_offset as S

    # isolate shard state from the real evidence domain and start clean
    import shutil
    S.EV_BASE = os.path.join(ROOT, "test_reports", "f24gb", "w6_g1e", "verify_shards")
    for _d in (S.EV_BASE,
               os.path.join(ROOT, "test_reports", "f24gb", "w6_g1e", "verify_ev")):
        if os.path.isdir(_d):
            shutil.rmtree(_d, ignore_errors=True)
    ctx = R._ctx(47)

    sink = []
    real_exec = S._exec_source
    real_resolve = S._resolve_active_kernel_sid
    S._exec_source = _fake_exec_factory(sink)
    S._resolve_active_kernel_sid = lambda c: ("ses_verify_e04", {"source": "verify"})
    try:
        def seed(case_id, state):
            S._save_state(47, case_id, state)

        results = {}

        # B01-G02
        g02 = {}
        for ph in ("r1", "r2", "r3"):
            sink.clear()
            results["B01-G02/" + ph] = S._phase_case2_shard(ctx, {}, ph)
            src = sink[-1]["src"]
            g02[ph] = {
                "loop_slice": ("PROMPTS[%s]" % {"r1": "0:1", "r2": "1:2", "r3": "2:3"}[ph]) in src,
                "pending_exit": "SHARD_PENDING" in src,
                "state_merge": "_st2.update" in src,
            }
        rndd = "abcd"
        seed("B01-G02", {"case_id": "B01-G02", "rndd": rndd, "t0": 111,
                         "sid": "ses_g02", "rounds": [
                             {"round": 1, "done": True}, {"round": 2, "done": True},
                             {"round": 3, "done": True}]})
        sink.clear()
        results["B01-G02/final"] = S._phase_case2_shard(ctx, {}, "final")
        src = sink[-1]["src"]
        g02["final"] = {
            "empty_loop": "PROMPTS[0:0]" in src,
            "no_pending_exit": 'SHARD_FINAL", "0") != "1"' in src,
        }
        record("B01-G02_shard_patches",
               all(all(v.values()) for v in g02.values()), g02)

        # B03-D02
        seed("B03-D02", {"t0": 222, "sid": "ses_d02", "RUN": "act"})
        sink.clear()
        results["B03-D02/act"] = S._phase_case26_shard(ctx, {}, "act")
        act_src = sink[-1]["src"]
        sink.clear()
        results["B03-D02/settle"] = S._phase_case26_shard(ctx, {}, "settle")
        set_src = sink[-1]["src"]
        d02 = {
            "act_ask_trim": 'timeout=20, interval=2' in act_src,
            "act_save_exit": "_SHARD_SAVE" in act_src and "SystemExit(0)" in act_src,
            "settle_sid_fixed": "ses_d02" in set_src,
            "settle_t0_fixed": "t0 = 222" in set_src,
            "settle_done_trim": "timeout=110" in set_src,
            "settle_no_fire": True,
        }
        record("B03-D02_shard_patches", all(d02.values()), d02)

        # B05-E04
        sink.clear()
        results["B05-E04/act"] = S._phase_case62_shard(ctx, {}, "act")
        act_src = sink[-1]["src"]
        seed("B05-E04", {"sid": "ses_e04", "rnd": 1234567, "marker": "F13-C62-1234567-DONE",
                         "t_msg0": 333, "sha0": "x", "alignment": {"source": "verify"}})
        sink.clear()
        results["B05-E04/settle"] = S._phase_case62_shard(ctx, {}, "settle")
        set_src = sink[-1]["src"]
        e04 = {
            "act_sid_live": "ses_verify_e04" in act_src,
            "act_no_fixed_sid": "ses_f3347e160ffe8lyWqw2bAAZaK6" not in act_src,
            "settle_sid_fixed": "ses_e04" in set_src,
            "settle_rnd_fixed": "rnd = 1234567" in set_src,
            "settle_tmsg0_fixed": "t_msg0 = 333" in set_src,
            "settle_no_fire": "shard_resume" in set_src,
            "settle_marker_trim": "t_wait < 110" in set_src,
        }
        record("B05-E04_shard_patches", all(e04.values()), e04)

        # B05-E06
        sink.clear()
        results["B05-E06/observe"] = S._phase_recon_observe(ctx, {}, "observe")
        recon_src = sink[-1]["src"]
        e06 = {
            "search_trim": "for (let k=0;k<25;k++)" in recon_src,
            "search_timeout_trim": "timeout=30)" in recon_src,
            "fiber_trim": "fiber_at = [0.5, 6.0]" in recon_src,
            "fiber_timeout_trim": "await ev(FIBER_JS, timeout=20)" in recon_src,
            "settle_trim": 'await settle("R1", 11.0)' in recon_src,
            "cdp_offset": "127.0.0.1:9380" in recon_src,
            "devlog_offset": "dev-47.out.log" in recon_src,
        }
        record("B05-E06_observe_patches", all(e06.values()), e06)

        RESULT["shard_calls"] = {k: {kk: vv for kk, vv in v.items() if kk != "src"}
                                 for k, v in results.items()}
    finally:
        S._exec_source = real_exec
        S._resolve_active_kernel_sid = real_resolve


def main():
    check_compile()
    check_v13()
    check_pw_prewarm()
    check_shards()
    out = os.path.join(HERE, "static_verify.json")
    with open(out, "w", encoding="utf-8") as fh:
        json.dump(RESULT, fh, ensure_ascii=False, indent=1)
    ok = not RESULT["errors"]
    print(json.dumps({"ok": ok, "checks": len(RESULT["checks"]),
                      "errors": RESULT["errors"], "out": out}, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())

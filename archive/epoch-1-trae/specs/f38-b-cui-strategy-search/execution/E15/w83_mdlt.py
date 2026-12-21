# -*- coding: utf-8 -*-
"""W83 MDLT (channel B) — B4 independent-process learning + F1-v2 product default
on the REAL shared kernel/bridge (headless producer path).

P0 preflight (identity / agent API / provider-model / resource) -> P1 real bridge
prompt injection through a real ``u0_cui_producer --f1-arch b4`` -> P2 per-ring
judgement (step points / arm / learner liveness / snapshot version / no dup /
no drop / fixed points not reduced / red-first) -> P3 closeout.

Reuses the proven live helpers from ``w81_b4_e2e.py`` (request/SSE helpers, red-first
pairs, dense/sparse fixtures) but implements its own P0 gate: the shared bridge's
``/healthz`` flaps under external load while the **data path** (``/api/session``)
keeps serving, so P0 gates on an actual session creation (with bounded retry) and
records ``healthz_degraded`` instead of mislabeling a healthy data path BLOCKED.

Claim ceiling ``model-conditional``; not a closed / product-usable claim.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
import shutil
from urllib.parse import quote

REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
E15_DIR = os.path.join(REPO, ".trae", "specs", "f38-b-cui-strategy-search", "execution", "E15")
for _p in (E15_DIR, MODULES, REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import w81_b4_e2e as W  # noqa: E402  (proven live helpers; no side effects on import)

MODEL = W.MODEL
WRITE_DIR = W.WRITE_DIR
NO_WINDOW = W.NO_WINDOW
PROMPT = W.PROMPT
req = W.req
healthz_rtt = W.healthz_rtt
free_mem_mb = W.free_mem_mb
is_boundary = W.is_boundary
count_boundaries = W.count_boundaries
count_tool_results = W.count_tool_results
read_marker = W.read_marker
_kill_own = W._kill_own
red_first_pairs = W.red_first_pairs
_dense_snapshot_path = W._dense_snapshot_path
_sparse_snapshot_path = W._sparse_snapshot_path

AVAIL_FLOOR_MB = 6144
RSS_LIMIT_MB = 1024
_PROGRESS = os.environ.get("TEST_WALL_PROGRESS_FILE", "")
_CASE_RESULT = os.environ.get("TEST_WALL_CASE_RESULT_FILE", "")


def progress(stage, **detail):
    if not _PROGRESS:
        return
    try:
        with open(_PROGRESS, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps({"stage": stage, "ts": time.time(), **detail},
                                              ensure_ascii=False) + "\n")
    except OSError:
        pass


def dump(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def write_case_result(status, **extra):
    if not _CASE_RESULT:
        return
    try:
        dump(_CASE_RESULT, {"status": status, **extra})
    except Exception:  # noqa: BLE001
        pass


def _rss_mb():
    try:
        import psutil
        return round(psutil.Process().memory_info().rss / (1024 * 1024), 1)
    except Exception:  # noqa: BLE001
        return None


def _get_json(url, timeout=5):
    try:
        st, body = req("GET", url, timeout=timeout)
        return st, body if isinstance(body, dict) else None
    except Exception:  # noqa: BLE001
        return None, None


def _listen_owner(port):
    try:
        import psutil
        for c in psutil.net_connections(kind="tcp"):
            if c.status == psutil.CONN_LISTEN and c.laddr and c.laddr.port == port:
                return c.pid
    except Exception:  # noqa: BLE001
        pass
    return None


def p0_preflight(out, bridge, kernel, retry_s=30.0):
    """Six-check-adapted headless P0. Returns (preflight_dict, create(sid,status))."""
    checks = {}
    avail0 = free_mem_mb()
    # --- target identity / agent api (kernel) ---
    k_st, k_body = _get_json(kernel + "/healthz")
    b_st, b_body = _get_json(bridge + "/healthz")
    kernel_ok = (k_st == 200 and isinstance(k_body, dict) and k_body.get("ok") is True)
    k_pid = (k_body or {}).get("pid")
    owner = _listen_owner(23336)
    checks["kernel_healthz_ok"] = bool(kernel_ok)
    checks["kernel_pid_matches_listen_owner"] = bool(k_pid is not None and owner == k_pid)
    bridge_healthz_ok = (b_st == 200)
    checks["bridge_healthz_ok"] = bool(bridge_healthz_ok)
    checks["healthz_degraded"] = (not bridge_healthz_ok)  # recorded, not fatal
    kb_url = ((b_body or {}).get("data") or {}).get("kernelBaseUrl") if isinstance(b_body, dict) else None
    checks["bridge_kernelbase_23336"] = bool(kb_url and ("23336" in str(kb_url)))

    # --- data-path liveness + provider/model: create a real session (bounded retry) ---
    sid, st_sess, create_err, tries = None, None, None, 0
    deadline = time.monotonic() + retry_s
    while sid is None and time.monotonic() < deadline:
        tries += 1
        try:
            st_sess, body = req("POST", bridge + "/api/session", {"agent": "eureka", "model": MODEL}, timeout=15)
            d = body.get("data") if isinstance(body, dict) and isinstance(body.get("data"), dict) else body
            sid = (d or {}).get("session_id") or (d or {}).get("sessionID") or (d or {}).get("id")
        except Exception as exc:  # noqa: BLE001
            create_err = "%s: %s" % (type(exc).__name__, exc)
        if sid is None:
            progress("p0_create_retry", tries=tries, err=create_err)
            time.sleep(3.0)
    checks["create_session_200"] = bool(st_sess == 200 and sid)

    # --- provider/model binding: bridge kernel_backend healthy + hsg wired ---
    kb_backend = ((b_body or {}).get("data") or {}).get("kernel_backend") if isinstance(b_body, dict) else None
    hsg = ((b_body or {}).get("data") or {}).get("hsg") if isinstance(b_body, dict) else None
    checks["provider_backend_health"] = bool(isinstance(kb_backend, dict) and kb_backend.get("health") is True)
    checks["hsg_leaf_provider_wired"] = bool(isinstance(hsg, dict) and hsg.get("leaf_provider") == "wired")
    # provider is *proven* by the successful session creation with the model
    checks["provider_model_create_ok"] = bool(sid)
    checks["route_agents"] = "headless_producer"  # headless: producer bridge path
    checks["resource"] = bool((avail0 is None or avail0 >= AVAIL_FLOOR_MB)
                              and ((_rss_mb() or 0) < RSS_LIMIT_MB))

    essential = [
        checks["kernel_healthz_ok"],
        checks["create_session_200"],
        checks["resource"],
    ]
    # bridge healthz may be degraded while data path works -> not essential
    verdict = "PASS" if all(essential) else "BLOCKED"
    pre = {
        "verdict": verdict,
        "checks": checks,
        "avail_mb": avail0, "rss_mb": _rss_mb(),
        "model": MODEL,
        "kernel": {"pid": k_pid, "listen_owner": owner, "kernelBaseUrl": kb_url},
        "bridge_healthz": b_st, "bridge_healthz_rtt": None,
        "create": {"status": st_sess, "sid": sid, "tries": tries, "error": create_err},
        "read_only_note": "attach shared kernel/bridge; no restart",
    }
    dump(os.path.join(out, "preflight.json"), pre)
    return pre, sid


def run_drive(out, bridge, kernel, sid, max_turn_s, max_total_s):
    """P1 drive: real prompt through a real B4 producer; returns live dict + control."""
    t_start = time.monotonic()
    deadline = t_start + max_total_s
    dense = _dense_snapshot_path(out)
    wdir = os.path.join(REPO, WRITE_DIR.replace("/", os.sep))
    os.makedirs(wdir, exist_ok=True)
    for f in os.listdir(wdir):
        try:
            os.remove(os.path.join(wdir, f))
        except OSError:
            pass
    raw_path = os.path.join(out, "raw_f1v2.jsonl")
    report_path = os.path.join(out, "report_f1v2.json")
    stop_path = os.path.join(out, "STOP")
    data_dir = os.path.join(out, "data_f1v2")
    env = dict(os.environ)
    env["PYTHONPATH"] = MODULES
    env.pop("EUREKA_F1_DISABLE", None)
    env.pop("EUREKA_F1_ARCH", None)
    argv_p = [sys.executable, "-m", "模块0_核适配层.u0_cui_producer",
              "--bridge-url", bridge, "--workspace", REPO,
              "--data-dir", data_dir, "--session-id", sid,
              "--baseline-prefix", "sandbox",
              "--arm", "F1-v2", "--f1-arch", "b4",
              "--f1-snapshot", dense,
              "--seed", "20261201", "--timeout", "170", "--idle-timeout", "70",
              "--step-timeout", "4", "--stop-file", stop_path,
              "--report", report_path, "--capture-raw", raw_path, "--quiet"]
    proc = subprocess.Popen(argv_p, cwd=REPO, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    live = {"producer_pid": proc.pid}
    try:
        time.sleep(1.5)
        st2, _ = req("POST", bridge + "/api/session/" + quote(sid, safe="") + "/prompt",
                     {"prompt": {"text": PROMPT}, "agent": "eureka"}, timeout=30)
        live["prompt_status"] = st2
        t0 = time.monotonic()
        saw = 0
        while (time.monotonic() - t0 < max_turn_s) and (time.monotonic() < deadline):
            if count_boundaries(raw_path) >= 1:
                break
            saw = count_tool_results(raw_path)
            if saw >= 4:
                time.sleep(2.0)
                break
            progress("live_wait", tool_results=saw, boundaries=count_boundaries(raw_path))
            time.sleep(1.0)
        live["tool_results_seen"] = saw
        live["boundaries"] = count_boundaries(raw_path)
    finally:
        try:
            open(stop_path, "w").close()
        except OSError:
            pass
        try:
            proc.wait(timeout=45)
        except subprocess.TimeoutExpired:
            _kill_own(proc)
    report = {}
    if os.path.isfile(report_path):
        try:
            report = json.load(open(report_path, encoding="utf-8"))
        except Exception:  # noqa: BLE001
            report = {}
    prod = report.get("producer") or {}
    decisions = [h for h in (prod.get("history") or []) if h.get("kind") == "f1_decision"]
    published = prod.get("published") or []
    step_points = [p for p in published if str(p.get("trigger_id", "")).startswith("step:")]
    trigger_ids = [p.get("trigger_id") for p in published]
    live.update({
        "arm_state": report.get("f1_arm_state"),
        "decisions": len(decisions),
        "decision_arm_ids": sorted({d.get("arm_id") for d in decisions if d.get("arm_id")}),
        "step_points": len(step_points),
        "published_trigger_ids": trigger_ids,
        "duplicate_trigger_ids": len(trigger_ids) - len(set(trigger_ids)),
        "learner": report.get("f1_learner") or {},
    })
    control = _fixed_point_replay(out, bridge, raw_path)
    return live, control


def _fixed_point_replay(out, bridge, raw_path):
    try:
        from 模块14_崔判官系统.cui.producer import CheckpointProducer
    except Exception as exc:  # noqa: BLE001
        return {"error": "%s: %s" % (type(exc).__name__, exc)}
    if not os.path.isfile(raw_path):
        return {"error": "no_raw"}
    raws = []
    for ln in open(raw_path, encoding="utf-8"):
        ln = ln.strip()
        if ln:
            try:
                raws.append(json.loads(ln))
            except Exception:  # noqa: BLE001
                pass
    content = {"w81_a.txt": "W81_A", "w81_b.txt": "W81_B", "w81_c.txt": "W81_C"}
    call_paths = {}
    for r in raws:
        if r.get("type") == "tool.call":
            dd = r.get("data") or {}
            try:
                args = json.loads(dd.get("arguments") or "{}")
            except Exception:  # noqa: BLE001
                args = {}
            cid = dd.get("tool_call_id")
            if cid and dd.get("name") in ("write", "edit") and args.get("path"):
                call_paths[cid] = str(args["path"])
    control = {}
    tmpws = tempfile.mkdtemp(prefix="w83-s0-")
    try:
        s0 = CheckpointProducer(tmpws, os.path.join(out, "data_s0"), bridge_url=bridge,
                                baseline_prefixes=[WRITE_DIR])
        for r in raws:
            if r.get("type") == "tool.result":
                dd = r.get("data") or {}
                rel = call_paths.get(dd.get("tool_call_id"))
                if rel and os.path.basename(rel) in content:
                    tgt = os.path.join(tmpws, rel.replace("/", os.sep))
                    os.makedirs(os.path.dirname(tgt), exist_ok=True)
                    with open(tgt, "w", encoding="utf-8") as fh:
                        fh.write(content[os.path.basename(rel)])
            s0.feed(r)
        s0.mark_disconnected("replay_end")
        pubs0 = s0.snapshot().get("published") or []
        s0_turn = sorted(p["trigger_id"] for p in pubs0 if str(p["trigger_id"]).startswith("turn:"))
    finally:
        shutil.rmtree(tmpws, ignore_errors=True)
    tmpws2 = tempfile.mkdtemp(prefix="w83-b4replay-")
    b4r = None
    try:
        b4r = CheckpointProducer(tmpws2, os.path.join(out, "data_b4_sparse"), bridge_url=bridge,
                                 baseline_prefixes=[WRITE_DIR], strategy_enabled=True, arm="F1-v2",
                                 f1_snapshot_path=_sparse_snapshot_path(out), f1_arch="b4", live_learning=True)
        for r in raws:
            if r.get("type") == "tool.result":
                dd = r.get("data") or {}
                rel = call_paths.get(dd.get("tool_call_id"))
                if rel and os.path.basename(rel) in content:
                    tgt = os.path.join(tmpws2, rel.replace("/", os.sep))
                    os.makedirs(os.path.dirname(tgt), exist_ok=True)
                    with open(tgt, "w", encoding="utf-8") as fh:
                        fh.write(content[os.path.basename(rel)])
            b4r.feed(r)
        b4r.mark_disconnected("replay_end")
        pubs = b4r.snapshot().get("published") or []
        b4_turn = sorted(p["trigger_id"] for p in pubs if str(p["trigger_id"]).startswith("turn:"))
    finally:
        if b4r is not None:
            b4r.close_learner()
        shutil.rmtree(tmpws2, ignore_errors=True)
    control = {"replayed_frames": len(raws), "s0_turn_points": s0_turn,
               "b4_sparse_turn_points": b4_turn,
               "fixed_points_preserved": set(s0_turn).issubset(set(b4_turn))}
    return control


def judge(live, control, redfirst):
    arm = (live.get("arm_state") or {}).get("arm")
    arch = (live.get("arm_state") or {}).get("f1_arch")
    lr = live.get("learner") or {}
    selfcheck = {
        "observation_happened": bool((live.get("tool_results_seen") or 0) >= 1),
        "prompt_200": bool(live.get("prompt_status") == 200),
        "decisions_gt0": bool((live.get("decisions") or 0) > 0),
    }
    checks = {
        "inject_ring_prompt_200": bool(live.get("prompt_status") == 200),
        "inject_ring_tool_results": bool((live.get("tool_results_seen") or 0) >= 1),
        "arm_f1v2": arm == "F1-v2",
        "arch_b4": arch == "b4",
        "decisions_gt0": bool((live.get("decisions") or 0) > 0),
        "all_decisions_f1v2": bool(live.get("decision_arm_ids") == ["F1-v2"]),
        "step_points_gt0": bool((live.get("step_points") or 0) > 0),
        "learner_published": bool(lr.get("published")),
        "learner_errors_zero": int(lr.get("errors", 1) or 0) == 0,
        "snapshot_version_incremented": int(lr.get("snapshot_version", 0) or 0) >= 2,
        "no_duplicate_trigger_ids": int(live.get("duplicate_trigger_ids", 0) or 0) == 0,
        "ring_dropped_zero": int(lr.get("dropped", 1) or 0) == 0,
        "fixed_points_preserved": bool(control.get("fixed_points_preserved")),
        "red_first_all_ok": bool(redfirst.get("all_ok")),
    }
    if not all(selfcheck.values()):
        verdict = "UNDECIDABLE"
        reason = "observation_missing"
    elif all(checks.values()):
        verdict = "PASS"
        reason = "all_rings_true"
    else:
        verdict = "FAIL"
        reason = "rings_failed:" + ",".join(k for k, v in checks.items() if not v)
    return {"verdict": verdict, "reason": reason, "checks": checks,
            "selfcheck": {"ok": all(selfcheck.values()), "checks": selfcheck}}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--bridge", default="http://127.0.0.1:8770")
    ap.add_argument("--kernel", default="http://127.0.0.1:23336")
    ap.add_argument("--max-turn-wait-s", type=float, default=70.0)
    ap.add_argument("--max-total-s", type=float, default=95.0)
    ap.add_argument("--preflight-retry-s", type=float, default=30.0)
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    t_start = time.monotonic()
    progress("p0_start")

    pre, sid = p0_preflight(out, a.bridge, a.kernel, a.preflight_retry_s)
    progress("p0_done", verdict=pre["verdict"])
    if pre["verdict"] != "PASS" or not sid:
        res = {"verdict": "BLOCKED", "reason": "p0_preflight:%s" % pre["checks"],
               "preflight": pre}
        dump(os.path.join(out, "mdlt_result.json"), res)
        write_case_result("BLOCKED", reason="p0_preflight")
        print("BLOCKED p0", json.dumps(pre["checks"], ensure_ascii=False), flush=True)
        return 2

    # P1 drive
    progress("p1_drive")
    live, control = run_drive(out, a.bridge, a.kernel, sid, a.max_turn_wait_s, a.max_total_s)
    progress("p1_done", decisions=live.get("decisions"), steps=live.get("step_points"))
    # P2 red-first + judge
    rf = red_first_pairs()
    dump(os.path.join(out, "red_first.json"), rf)
    j = judge(live, control, rf)
    summary = {"run": "w83-b4-f1v2-mdlt", "preflight": pre, "live": live,
               "fixed_points_control": control, "redfirst": {"n": rf.get("n"), "all_ok": rf.get("all_ok")},
               "judge": j, "elapsed_s": round(time.monotonic() - t_start, 2)}
    dump(os.path.join(out, "summary.json"), summary)
    dump(os.path.join(out, "selfcheck.json"), j["selfcheck"])
    dump(os.path.join(out, "mdlt_result.json"), {"verdict": j["verdict"], "reason": j["reason"],
                                                 "checks": j["checks"], "selfcheck": j["selfcheck"]})
    dump(os.path.join(out, "resources.json"),
         {"avail_mb_after": free_mem_mb(), "rss_mb": _rss_mb(),
          "avail_floor_mb": AVAIL_FLOOR_MB, "rss_limit_mb": RSS_LIMIT_MB})
    write_case_result(j["verdict"], reason=j["reason"])
    print("VERDICT", j["verdict"], "::", j["reason"], flush=True)
    print("live", json.dumps({k: live.get(k) for k in
          ("sid", "boundaries", "decisions", "step_points", "decision_arm_ids")}, ensure_ascii=False),
          flush=True)
    print("learner", json.dumps(live.get("learner") or {}, ensure_ascii=False), flush=True)
    print("control", json.dumps(control, ensure_ascii=False), flush=True)
    print("redfirst", json.dumps({"n": rf.get("n"), "all_ok": rf.get("all_ok")}, ensure_ascii=False), flush=True)
    return 0 if j["verdict"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

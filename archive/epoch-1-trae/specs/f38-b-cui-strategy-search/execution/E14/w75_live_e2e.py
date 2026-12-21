# -*- coding: utf-8 -*-
"""W75 live E2E harness — v2 live-learning thread in producer + a REAL agent turn.

What it does (bounded, deadline-guarded, <= ~4 min):
  1. preflight (avail / bridge / kernel health / offset note)
  2. create a real kernel session via the shared bridge (agent=eureka)
  3. spawn the producer as a hidden subprocess: --arm F1 --f1-v2 --session-id <sid>
     -> live B3 learner consumes real SSE frames and updates q online
  4. send ONE real prompt asking for multiple tools (writes + non-zero bash + read)
  5. wait for the turn boundary, stop the producer by its OWN pid, read report
  6. restore q from the persisted snapshot; replay the captured frames through a
     fresh S0 producer for the density / fixed-point control
  7. red-first >= 5 pairs + density + perf samples -> evidence dir

Nothing here restarts the shared kernel/bridge; it only attaches read-only.
"""
from __future__ import annotations

import argparse, json, os, socket, subprocess, sys, threading, time
import http.client
from urllib.parse import quote, urlsplit

REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
if MODULES not in sys.path:
    sys.path.insert(0, MODULES)

from 模块14_崔判官系统.cui.f1.policy_v2 import F1PolicyV2  # noqa: E402
from 模块14_崔判官系统.cui.f1_strategy import (  # noqa: E402
    assert_fixed_points_not_reduced,
    F1InvariantError,
    load_f1_policy,
)
from 模块14_崔判官系统.cui.producer import CheckpointProducer  # noqa: E402
from 模块14_崔判官系统 import cui_contract  # noqa: E402
from 模块14_崔判官系统.cui.f1.features_v2 import S3FeatureForbiddenError  # noqa: E402

MODEL = {"providerID": "Cherry-deepseek", "id": "deepseek-v4-flash"}
WRITE_DIR = "sandbox/undo_turn_e2e/f38_w75_live"


def _now() -> str:
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


def dump(path: str, obj) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def req(method, url, body=None, timeout=25):
    p = urlsplit(url)
    conn = http.client.HTTPConnection(p.hostname or "127.0.0.1", int(p.port or 80), timeout=timeout)
    path = p.path or "/"
    if p.query:
        path += "?" + p.query
    payload = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"Accept": "application/json"}
    if payload:
        headers["Content-Type"] = "application/json"
    conn.request(method, path, body=payload, headers=headers)
    r = conn.getresponse()
    raw = r.read()
    conn.close()
    try:
        return r.status, json.loads(raw)
    except Exception:
        return r.status, raw[:300]


def healthz_rtt(url, timeout=4.0):
    t0 = time.perf_counter()
    try:
        st, _ = req("GET", url, timeout=timeout)
        return (time.perf_counter() - t0) * 1000.0 if st == 200 else None
    except Exception:
        return None


def free_mem_mb():
    try:
        import ctypes
        class _MS(ctypes.Structure):
            _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                        ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                        ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                        ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                        ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
        ms = _MS(); ms.dwLength = ctypes.sizeof(_MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms))
        return int(ms.ullAvailPhys // (1024 * 1024))
    except Exception:
        return None


def port_free(port):
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        s.bind(("127.0.0.1", port)); return True
    except OSError:
        return False
    finally:
        s.close()


def sample_thread(urls, stop, out, interval=0.3):
    while not stop.is_set():
        row = {"t": round(time.time(), 3)}
        for name, u in urls.items():
            row[name] = healthz_rtt(u)
        out.append(row)
        stop.wait(interval)


def rss_of(pid):
    try:
        import psutil
        return int(psutil.Process(pid).memory_info().rss)
    except Exception:
        return None


def cpu_of(pid):
    try:
        import psutil
        return float(psutil.Process(pid).cpu_percent(interval=0.0))
    except Exception:
        return None


def is_boundary(frame):
    t = str(frame.get("type"))
    if t in ("session.idle", "session.terminal"):
        return True
    if t == "session.status":
        d = frame.get("data") or {}
        if str(d.get("status") or d.get("state") or "") in ("idle", "terminal"):
            return True
    return False


def pct(vals, q):
    if not vals:
        return None
    s = sorted(vals)
    idx = min(len(s) - 1, int(round((len(s) - 1) * q)))
    return round(s[idx], 3)


PROMPT = (
    "这是端到端观测任务。请在【本条回复内】一次性、真实执行下列步骤，不要只输出文字：\n"
    "1) 用 write 工具创建文件 D:\\eureka_agent\\sandbox\\undo_turn_e2e\\f38_w75_live\\w75_a.txt，内容 W75_A\n"
    "2) 用 write 工具创建文件 D:\\eureka_agent\\sandbox\\undo_turn_e2e\\f38_w75_live\\w75_b.txt，内容 W75_B\n"
    "3) 用 write 工具创建文件 D:\\eureka_agent\\sandbox\\undo_turn_e2e\\f38_w75_live\\w75_c.txt，内容 W75_C\n"
    "4) 用 bash 工具运行命令：python -c \"import time,sys;time.sleep(3);sys.exit(1)\"  "
    "（该命令约 3 秒后以非零码退出；请如实执行，不要改成会成功的命令）\n"
    "5) 用 read 工具读取 w75_a.txt\n"
    "只做上述 5 步，不要创建其它文件。"
)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--bridge", default="http://127.0.0.1:8770")
    ap.add_argument("--kernel", default="http://127.0.0.1:23336")
    ap.add_argument("--max-turn-wait-s", type=float, default=150.0)
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    t_start = time.monotonic()

    # ---------------- preflight ----------------
    avail = free_mem_mb()
    preflight = {
        "avail_mb": avail,
        "avail_gate_6144": bool(avail is None or avail >= 6144),
        "bridge_health": healthz_rtt(a.bridge + "/healthz"),
        "kernel_health": healthz_rtt(a.kernel + "/healthz"),
        "model": MODEL,
        "own_offset_instance": {
            "started": False,
            "reason": ("self-owned Cherry dev stack intentionally not spawned: the three "
                       "validations (signals / q update / density+perf) do not need the "
                       "renderer UI, so the real agent turn + producer attach run against the "
                       "shared kernel/bridge (read-only, no restart). avail=%.0fMB." % (avail or -1)),
        },
        "other_instances_note": "ports 5287/5295/9455/23336/8770 owned by other branches (untouched)",
    }
    if not preflight["avail_gate_6144"]:
        preflight["verdict"] = "BLOCKED(avail<6144)"
        dump(os.path.join(out, "preflight.json"), preflight)
        print("BLOCKED avail", avail); return 0
    if preflight["bridge_health"] is None or preflight["kernel_health"] is None:
        preflight["verdict"] = "BLOCKED(bridge/kernel unhealthy)"
        dump(os.path.join(out, "preflight.json"), preflight)
        print("BLOCKED upstream"); return 0
    preflight["verdict"] = "PASS"
    dump(os.path.join(out, "preflight.json"), preflight)

    # warm-started v2 snapshot: base-rate calibrated (~2-3% arrival) so the live
    # decisions are SPARSE like the offline trace (a cold 1:1 prior would give p=0.5).
    snap_path = os.path.join(out, "f1_v2_snapshot_warm.json")
    _warm = F1PolicyV2()
    _feat_lo = {"kept_fail_rate": 0.0, "dur_anom_recent": 0, "hawkes_lambda": 0.02}
    _feat_hi = {"kept_fail_rate": 0.6, "dur_anom_recent": 2, "hawkes_lambda": 0.4}
    for i in range(1960):
        _warm.observe(_feat_lo if i % 2 else {"kept_fail_rate": 0.2, "dur_anom_recent": 0, "hawkes_lambda": 0.05}, False)
    for i in range(40):
        _warm.observe(_feat_hi, True)
    dump(snap_path, _warm.snapshot())
    q_before = F1PolicyV2(); q_before.load(json.load(open(snap_path, encoding="utf-8")))
    q_before_global = q_before.estimator_snapshot()["global_counts"]
    q_before_p = q_before.p(_feat_lo)  # base-rate point probability at an unseen/low bucket

    # ensure the eureka-sanctioned write prefix exists (sandbox/undo_turn_e2e/)
    # and start from a clean prefix so the writes are real adds (not same-content
    # overwrites that would yield zero changed bytes).
    _wdir = os.path.join(REPO, WRITE_DIR.replace("/", os.sep))
    os.makedirs(_wdir, exist_ok=True)
    for _f in os.listdir(_wdir):
        try:
            os.remove(os.path.join(_wdir, _f))
        except OSError:
            pass

    # ---------------- create real session ----------------
    st, body = req("POST", a.bridge + "/api/session", {"agent": "eureka", "model": MODEL})
    d = body.get("data") if isinstance(body, dict) and isinstance(body.get("data"), dict) else body
    sid = (d or {}).get("session_id") or (d or {}).get("sessionID") or (d or {}).get("id")
    if st != 200 or not sid:
        preflight["verdict"] = "BLOCKED(create_session status=%s)" % st
        dump(os.path.join(out, "preflight.json"), preflight)
        print("BLOCKED create_session", st, str(body)[:200]); return 0
    print("PROGRESS sid", sid, flush=True)

    # ---------------- spawn producer (live, own pid) ----------------
    raw_path = os.path.join(out, "raw_f1v2.jsonl")
    report_path = os.path.join(out, "report_f1v2.json")
    stop_path = os.path.join(out, "STOP")
    data_dir = os.path.join(out, "data_f1v2")
    env = dict(os.environ); env["PYTHONPATH"] = MODULES
    argv_p = [sys.executable, "-m", "模块0_核适配层.u0_cui_producer",
              "--bridge-url", a.bridge,
              "--workspace", REPO,
              "--data-dir", data_dir,
              "--session-id", sid,
              "--baseline-prefix", WRITE_DIR,
              "--arm", "F1",
              "--f1-snapshot", snap_path,
              "--f1-v2",
              "--seed", "20261201",
              "--timeout", "240",
              "--idle-timeout", "90",
              "--step-timeout", "4",
              "--stop-file", stop_path,
              "--report", report_path,
              "--capture-raw", raw_path,
              "--quiet"]
    NO_WINDOW = 0x08000000
    proc = subprocess.Popen(argv_p, cwd=REPO, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    time.sleep(1.5)  # let the SSE subscribe land before the prompt

    # perf sampling (bridge/kernel healthz RTT) across the turn
    stop = threading.Event(); samples = []
    th = threading.Thread(target=sample_thread, args=({"bridge": a.bridge + "/healthz",
                                                       "kernel": a.kernel + "/healthz"}, stop, samples), daemon=True)
    th.start()

    # ---------------- send the real prompt ----------------
    st2, b2 = req("POST", a.bridge + "/api/session/" + quote(sid, safe="") + "/prompt",
                  {"prompt": {"text": PROMPT}, "agent": "eureka"}, timeout=30)
    print("PROGRESS prompt status", st2, flush=True)

    # wait for the turn to finish (idle boundary) with a bounded loop
    boundary_seen = 0
    last_seen = 0

    def _count_boundaries(path):
        try:
            return sum(1 for ln in open(path, encoding="utf-8")
                       if ln.strip() and is_boundary(json.loads(ln)))
        except Exception:
            return 0

    def _count_tool_results(path):
        try:
            return sum(1 for ln in open(path, encoding="utf-8")
                       if ln.strip() and json.loads(ln).get("type") == "tool.result")
        except Exception:
            return 0

    # Phase 1: wait for the REAL turn boundary (idle/terminal) to appear in the
    # captured stream.  The prokaryon /api/session/status busy list is not a
    # reliable completion signal here, so we only trust the captured boundary.
    t0 = time.monotonic()
    while time.monotonic() - t0 < a.max_turn_wait_s:
        if _count_boundaries(raw_path) >= 1:
            break
        time.sleep(1.5)
    time.sleep(2.5)
    stop.set(); th.join(timeout=3)

    # ---------------- stop the producer by its OWN pid ----------------
    open(stop_path, "w").close()
    try:
        proc.wait(timeout=45)
    except subprocess.TimeoutExpired:
        proc.terminate()
        try:
            proc.wait(timeout=10)
        except subprocess.TimeoutExpired:
            proc.kill()
    rss_mb = None
    rss = rss_of(proc.pid)
    if rss:
        rss_mb = round(rss / (1024 * 1024), 1)

    report = {}
    if os.path.isfile(report_path):
        report = json.load(open(report_path, encoding="utf-8"))
    learner = report.get("f1_learner") or {}
    q_after = report.get("f1_live_snapshot") or {}
    decisions = [h for h in (report.get("producer", {}).get("history") or []) if h.get("kind") == "f1_decision"]
    signals = [h for h in (report.get("producer", {}).get("history") or []) if h.get("kind") == "f1_v2_signal"]
    published = report.get("producer", {}).get("published") or []

    # ---------------- restore q from persisted snapshot ----------------
    snap_after_path = os.path.join(out, "f1_v2_snapshot_after.json")
    dump(snap_after_path, q_after)
    restore_ok = False
    try:
        arm_r = load_f1_policy(snap_after_path, use_v2=True)
        restore_ok = arm_r.snapshot() == q_after
    except Exception as exc:
        restore_ok = "ERR:%s" % exc
    q_after_global = (q_after.get("estimator") or {}).get("global_counts")

    # ---------------- S0 control: replay captured frames ----------------
    control = {}
    f1_turn_pts = sorted(p["trigger_id"] for p in published if str(p.get("trigger_id", "")).startswith("turn:"))
    f1_step_pts = sorted(p["trigger_id"] for p in published if str(p.get("trigger_id", "")).startswith("step:"))
    if os.path.isfile(raw_path):
        # S0 control on the SAME captured real-turn frames, replayed into a TEMP
        # workspace so the prokaryon post-exec before/after disk timing is faithfully
        # reconstructed (create the file between tool.call and tool.result).  The
        # contents are the exact strings the live agent wrote (confirmed 5 bytes each).
        import tempfile as _tf
        _content = {"w75_a.txt": "W75_A", "w75_b.txt": "W75_B", "w75_c.txt": "W75_C"}
        raws = []
        for ln in open(raw_path, encoding="utf-8"):
            ln = ln.strip()
            if ln:
                try:
                    raws.append(json.loads(ln))
                except Exception:
                    pass
        call_paths = {}
        for r in raws:
            if r.get("type") == "tool.call":
                d = r.get("data") or {}
                try:
                    args = json.loads(d.get("arguments") or "{}")
                except Exception:
                    args = {}
                cid = d.get("tool_call_id")
                if cid and d.get("name") in ("write", "edit") and args.get("path"):
                    call_paths[cid] = str(args["path"])
        tmpws = _tf.mkdtemp(prefix="w75-s0-")
        s0 = CheckpointProducer(tmpws, os.path.join(out, "data_s0"), bridge_url=a.bridge,
                                baseline_prefixes=[WRITE_DIR])
        n = 0
        for r in raws:
            if r.get("type") == "tool.result":
                d = r.get("data") or {}
                cid = d.get("tool_call_id")
                rel = call_paths.get(cid)
                if rel and os.path.basename(rel) in _content:
                    tgt = os.path.join(tmpws, rel.replace("/", os.sep))
                    os.makedirs(os.path.dirname(tgt), exist_ok=True)
                    with open(tgt, "w", encoding="utf-8") as fh:
                        fh.write(_content[os.path.basename(rel)])
            s0.feed(r); n += 1
        # match the F1 run's end-of-stream semantics (F1 published its window-close
        # on producer disconnect); otherwise S0 replay would silently hold pending.
        s0.mark_disconnected("replay_end")
        pubs0 = s0.snapshot().get("published") or []
        import shutil as _sh2
        _sh2.rmtree(tmpws, ignore_errors=True)
        s0_turn_pts = sorted(p["trigger_id"] for p in pubs0 if str(p.get("trigger_id", "")).startswith("turn:"))
        s0_step_pts = sorted(p["trigger_id"] for p in pubs0 if str(p.get("trigger_id", "")).startswith("step:"))
        control = {
            "replayed_frames": n,
            "s0_turn_points": len(s0_turn_pts),
            "f1_turn_points": len(f1_turn_pts),
            "s0_step_points": len(s0_step_pts),
            "f1_step_points": len(f1_step_pts),
            "fixed_points_preserved": set(s0_turn_pts).issubset(set(f1_turn_pts)),
            "f1_extra_step_points": sorted(set(f1_step_pts) - set(s0_step_pts)),
            "s0_turn_set": s0_turn_pts,
            "f1_turn_set": f1_turn_pts,
        }

    # ---------------- perf summary ----------------
    br = [s["bridge"] for s in samples if s.get("bridge") is not None]
    kn = [s["kernel"] for s in samples if s.get("kernel") is not None]
    perf = {
        "samples": len(samples),
        "bridge_rtt_ms": {"p50": pct(br, .5), "p99": pct(br, .99), "max": round(max(br), 2) if br else None},
        "kernel_rtt_ms": {"p50": pct(kn, .5), "p99": pct(kn, .99), "max": round(max(kn), 2) if kn else None},
        "learner_cpu_s": learner.get("cpu_s"),
        "producer_rss_mb": rss_mb,
        "note": "kernel 'step p99' proxied by /healthz RTT (no per-step kernel latency endpoint); see report §7 boundary",
    }

    # ---------------- red-first >= 5 pairs ----------------
    rf = []
    def add(name, red_ok, green_ok, detail):
        rf.append({"name": name, "red_ok": bool(red_ok), "green_ok": bool(green_ok),
                   "passed": bool(red_ok and green_ok), "detail": detail})

    # 1) v2 forbids an S3-derived feature (must raise) / clean passes
    red1 = False
    try:
        F1PolicyV2().p({"s3_fail_rate": 0.3, "hawkes_lambda": 0.1})
    except S3FeatureForbiddenError:
        red1 = True
    green1 = True
    try:
        F1PolicyV2().p({"kept_fail_rate": 0.2, "dur_anom_recent": 0, "hawkes_lambda": 0.1})
    except AssertionError:
        green1 = False
    add("s3_feature_forbidden", red1, green1, "red raises S3FeatureForbiddenError; green clean")

    # 2) live learner actually updates q (frozen = no submit => no change)
    def _obs_run(submit):
        from 模块14_崔判官系统.cui.f1.live_learning import LiveLearner
        from 模块14_崔判官系统.cui.f1_strategy import F1Arm
        p = F1PolicyV2(); arm = F1Arm(p); L = LiveLearner(arm); L.start()
        if submit:
            for i in range(8):
                L.submit({"kept_fail_rate": 0.6, "dur_anom_recent": 2, "hawkes_lambda": 0.4}, i % 2 == 0)
        time.sleep(0.25); L.close()
        return arm.snapshot()["estimator"]["global_counts"]
    frozen = _obs_run(False); live = _obs_run(True)
    add("live_update_direction", red_ok=(frozen == [0.0, 0.0]),
        green_ok=(live != [0.0, 0.0]), detail="frozen=%r live=%r" % (frozen, live))

    # 3) fixed points must not be reduced
    base = tuple(cui_contract.FIVE_TIMEPOINTS)
    red3 = False
    try:
        assert_fixed_points_not_reduced(base, base[:-1])
    except F1InvariantError:
        red3 = True
    green3 = True
    try:
        assert_fixed_points_not_reduced(base, base + ("turn:1",))
    except F1InvariantError:
        green3 = False
    add("fixed_points_not_reduced", red3, green3, "red=drop raises; green=superset passes")

    # 4) snapshot version guard (v2 into v1 path must fail-closed) + roundtrip
    red4 = False
    try:
        load_f1_policy(snap_after_path, use_v2=False)
    except Exception:
        red4 = True
    add("snapshot_version_guard", red4, bool(restore_ok is True),
        "red=v1 rejects v2 snapshot; green=v2 roundtrip equal=%r" % (restore_ok,))

    # 5) v2 must not learn from pure S3 tool error (no exit!=0): kept flag absent
    from 模块14_崔判官系统.cui.producer import _SessionBuffer
    p5 = CheckpointProducer(REPO, os.path.join(out, "data_rf5"), strategy_enabled=True,
                            arm="F1", f1_snapshot_path=snap_path, f1_v2=True, live_learning=False)
    b5 = p5._session("ses_rf5")
    p5._v2_observe_tool(b5, {"status": "error", "error_text": "boom", "exit_code": None, "duration_ms": 10}, "bash", "error")
    kept_after_s3 = b5.v2_interval_kept
    p5._v2_observe_tool(b5, {"status": "completed", "exit_code": 2, "duration_ms": 10}, "bash", "completed")
    kept_after_s2 = b5.v2_interval_kept
    add("no_learning_from_s3", red_ok=(kept_after_s3 == 0), green_ok=(kept_after_s2 == 1),
        detail="kept(S3error)=%d kept(S2exit)=%d" % (kept_after_s3, kept_after_s2))

    redfirst = {"pairs": rf, "all_ok": all(x["passed"] for x in rf), "n": len(rf)}

    # ---------------- density ----------------
    n_dec = len(decisions)
    n_emit = len(f1_step_pts)
    density = {
        "decisions": n_dec,
        "step_points_emitted": n_emit,
        "emit_rate": (round(n_emit / n_dec, 6) if n_dec else None),
        "turn_points_f1": len(f1_turn_pts),
        "fixed_points_reduced": (not control.get("fixed_points_preserved", True)) if control else None,
        "s0_vs_f1": control,
    }

    # ---------------- summary ----------------
    signal_types = sorted({s.get("signal_type") for s in signals})
    summary = {
        "run": "w75-live-e2e",
        "sid": sid,
        "prompt_status": st2,
        "elapsed_s": round(time.monotonic() - t_start, 2),
        "preflight_verdict": preflight["verdict"],
        "signals_observed": [{"type": s.get("signal_type"), "tool": s.get("tool"),
                              "exit": s.get("exit"), "duration_ms": s.get("duration_ms")} for s in signals],
        "signal_types": signal_types,
        "learner": learner,
        "q_before_global": q_before_global,
        "q_before_p_unseen": round(float(q_before_p), 6),
        "q_after_global": q_after_global,
        "q_updated": (q_before_global != q_after_global),
        "propensities": [d.get("propensity") for d in decisions],
        "turn_boundary_observed": len(f1_turn_pts) > 0,
        "restore_ok": restore_ok,
        "density": density,
        "perf": perf,
        "redfirst": redfirst,
        "verdict": None,
    }
    ok = bool(signal_types and learner.get("observed", 0) > 0 and summary["q_updated"]
              and redfirst["all_ok"] and restore_ok is True
              and control.get("fixed_points_preserved") is True)
    summary["verdict"] = "PASS(model-conditional)" if ok else "FAIL/UNDECIDABLE(See fields)"
    dump(os.path.join(out, "summary.json"), summary)
    dump(os.path.join(out, "redfirst.json"), redfirst)
    with open(os.path.join(out, "density.json"), "w", encoding="utf-8") as fh:
        json.dump(density, fh, ensure_ascii=False, indent=2)
    print("SUMMARY", json.dumps({k: summary[k] for k in
          ("sid", "signal_types", "q_updated", "restore_ok", "verdict")}, ensure_ascii=False))
    print("LEARNER", json.dumps(learner, ensure_ascii=False))
    print("DENSITY", json.dumps({k: density[k] for k in ("decisions", "step_points_emitted", "turn_points_f1")}, ensure_ascii=False))
    print("PERF", json.dumps(perf.get("bridge_rtt_ms")), json.dumps(perf.get("kernel_rtt_ms")))
    print("REDFIRST n=%d all_ok=%s" % (redfirst["n"], redfirst["all_ok"]))
    print("ELAPSED", summary["elapsed_s"], "s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

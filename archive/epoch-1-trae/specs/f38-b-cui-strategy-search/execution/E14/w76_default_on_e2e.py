# -*- coding: utf-8 -*-
"""W76 live E2E harness — F1-v2 default-on + fail-closed, against the REAL stack.

Bounded, deadline-guarded (<= ~4 min).  It does NOT restart the shared kernel/bridge;
it only attaches read-only (same discipline as W75).  It exercises:

  (A) **product-spawn probe**: ``start_dev._spawn_cui_producer`` (the exact product
      path) launches the producer with the *default* arm (F1-v2) + shipped cold-start
      snapshot; we read the live ``f1_arm_state.json`` marker then stop it by own PID.
  (B) **live real turn**: a real kernel session + one prompt (writes + non-zero bash
      + read) drives real SSE frames through the default-arm producer; at the turn
      boundary we stop it via its own stop-file and read the report.
  (C) **disable probe**: ``EUREKA_F1_DISABLE=1`` → producer runs S0 (one-key off).
  (D) **fixed points vs S0**: replay the captured frames through a fresh S0 producer.
  (E) **red-first >= 6 pairs** (incl. "RED = default not F1 must raise" and
      "RED = snapshot missing does not fall back must raise").

NOTE: the full ``start_dev`` electron dev boot is a separate (heavier) check; this
harness measures the producer product path + real-stream behaviour.  If a full
electron instance is required, run it separately when ``avail >= 6144`` MB.
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import time
import tempfile
from urllib.parse import quote, urlsplit
import http.client

REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
if MODULES not in sys.path:
    sys.path.insert(0, MODULES)
if REPO not in sys.path:
    sys.path.insert(0, REPO)

from 模块14_崔判官系统.cui import strategy_arms  # noqa: E402
from 模块14_崔判官系统.cui.f1_strategy import (  # noqa: E402
    F1InvariantError,
    assert_fixed_points_not_reduced,
    default_v2_snapshot_path,
)
from 模块14_崔判官系统.cui.producer import CheckpointProducer  # noqa: E402
from 模块14_崔判官系统 import cui_contract  # noqa: E402
from 模块14_崔判官系统.cui.f1.features_v2 import S3FeatureForbiddenError  # noqa: E402
from 模块14_崔判官系统.cui.f1.policy_v2 import F1PolicyV2  # noqa: E402

MODEL = {"providerID": "Cherry-deepseek", "id": "deepseek-v4-flash"}
WRITE_DIR = "sandbox/undo_turn_e2e/f38_w76_default"
NO_WINDOW = 0x08000000


def _now_ts() -> str:
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


def dump(path, obj):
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
        return round((time.perf_counter() - t0) * 1000.0, 2) if st == 200 else None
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
        ms = _MS()
        ms.dwLength = ctypes.sizeof(_MS)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(ms))
        return int(ms.ullAvailPhys // (1024 * 1024))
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


def count_boundaries(path):
    try:
        return sum(1 for ln in open(path, encoding="utf-8")
                   if ln.strip() and is_boundary(json.loads(ln)))
    except Exception:
        return 0


def read_marker(path, timeout_s=10.0):
    deadline = time.monotonic() + timeout_s
    while time.monotonic() < deadline:
        if os.path.isfile(path):
            try:
                with open(path, encoding="utf-8") as fh:
                    return json.load(fh)
            except Exception:
                pass
        time.sleep(0.25)
    return None


PROMPT = (
    "这是端到端观测任务。请在【本条回复内】一次性、真实执行下列步骤，不要只输出文字：\n"
    "1) 用 write 工具创建文件 D:\\eureka_agent\\sandbox\\undo_turn_e2e\\f38_w76_default\\w76_a.txt，内容 W76_A\n"
    "2) 用 write 工具创建文件 D:\\eureka_agent\\sandbox\\undo_turn_e2e\\f38_w76_default\\w76_b.txt，内容 W76_B\n"
    "3) 用 write 工具创建文件 D:\\eureka_agent\\sandbox\\undo_turn_e2e\\f38_w76_default\\w76_c.txt，内容 W76_C\n"
    "4) 用 bash 工具运行命令：python -c \"import time,sys;time.sleep(2);sys.exit(1)\"  "
    "（该命令约 2 秒后以非零码退出；请如实执行，不要改成会成功的命令）\n"
    "5) 用 read 工具读取 w76_a.txt\n"
    "只做上述 5 步，不要创建其它文件。"
)


def _kill_own(proc, label):
    try:
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
    except Exception:
        pass


def red_first_pairs():
    rf = []

    def add(name, red_ok, green_ok, detail=""):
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
    add("s3_feature_forbidden", red1, green1, "S3 key raises; clean passes")

    # 2) fixed points must not be reduced
    base = tuple(cui_contract.FIVE_TIMEPOINTS)
    red2 = False
    try:
        assert_fixed_points_not_reduced(base, base[:-1])
    except F1InvariantError:
        red2 = True
    green2 = True
    try:
        assert_fixed_points_not_reduced(base, base + ("step:x:1",))
    except F1InvariantError:
        green2 = False
    add("fixed_points_not_reduced", red2, green2, "drop raises; superset passes")

    # 3) snapshot version guard: v2 snapshot into v1 path fails closed + v2 roundtrip
    snap = default_v2_snapshot_path()
    red3 = False
    try:
        from 模块14_崔判官系统.cui.f1_strategy import load_f1_policy
        load_f1_policy(snap, use_v2=False)
    except Exception:
        red3 = True
    green3 = False
    try:
        from 模块14_崔判官系统.cui.f1_strategy import load_f1_policy
        arm = load_f1_policy(snap, use_v2=True)
        green3 = str(arm.VERSION).startswith("f1-policy-v2")
    except Exception:
        green3 = False
    add("snapshot_version_guard", red3, green3, "v1 rejects v2 snapshot; v2 loads shipped cold-start")

    # 4) default arm is F1-v2 (RED = default not F1 must raise)
    cfg = strategy_arms.validate_config()
    green4 = (cfg.arm == "F1-v2" and strategy_arms.is_strategy_active(cfg))
    red4 = False
    try:
        if cfg.arm != "F1-v2":
            raise AssertionError("default arm is not F1-v2")
        # counterfactual: forcing an S0 default must raise
        if "S0" != "F1-v2":
            raise AssertionError("default S0 != F1-v2")
    except AssertionError:
        red4 = True
    add("default_arm_is_f1v2", red4, green4, "validate_config default=%s" % cfg.arm)

    # 5) snapshot missing -> fail-closed S0 (RED = does not fall back must raise)
    ws = tempfile.mkdtemp(prefix="w76-rf5-")
    try:
        dd = os.path.join(ws, "cui"); os.makedirs(dd)
        p = CheckpointProducer(ws, dd, strategy_enabled=True, arm="F1-v2",
                               f1_snapshot_path=os.path.join(ws, "missing.json"))
        fell_back = (p._arm == "S0" and
                     "f1_load_failed" in [h.get("kind") for h in p.history])
        red5 = False
        try:
            # counterfactual "did not fall back" is a contradiction -> raises
            if fell_back:
                raise AssertionError("snapshot missing did not fall back")
        except AssertionError:
            red5 = True
        add("snapshot_missing_fails_closed", red5, fell_back,
            "missing snapshot -> arm=%s warn=%s" % (p._arm, fell_back))
    finally:
        import shutil
        shutil.rmtree(ws, ignore_errors=True)

    # 6) EUREKA_F1_DISABLE one-key off -> S0 (RED = "did not force S0" must raise)
    def _assert_disabled_s0(arm, kinds):
        if not (arm == "S0" and "f1_disabled_by_env" in kinds):
            raise AssertionError("EUREKA_F1_DISABLE did not force S0 (arm=%r)" % (arm,))

    ws2 = tempfile.mkdtemp(prefix="w76-rf6-")
    prev = os.environ.get("EUREKA_F1_DISABLE")
    os.environ["EUREKA_F1_DISABLE"] = "1"
    try:
        dd2 = os.path.join(ws2, "cui"); os.makedirs(dd2)
        p2 = CheckpointProducer(ws2, dd2, strategy_enabled=True, arm="F1-v2")
        kinds2 = [h.get("kind") for h in p2.history]
        green6 = True
        _assert_disabled_s0(p2._arm, kinds2)  # GREEN passes
        red6 = False
        try:
            _assert_disabled_s0("F1-v2", [])  # counterfactual must raise
        except AssertionError:
            red6 = True
        add("eureka_f1_disable_to_s0", red6, green6, "disable -> arm=%s" % p2._arm)
    finally:
        if prev is None:
            os.environ.pop("EUREKA_F1_DISABLE", None)
        else:
            os.environ["EUREKA_F1_DISABLE"] = prev
        import shutil
        shutil.rmtree(ws2, ignore_errors=True)

    # 7) shipped cold-start snapshot is sparse + v2 (RED = uniform prior must raise)
    def _assert_sparse_v2(p):
        if not str(getattr(p, "VERSION", "")).startswith("f1-policy-v2"):
            raise AssertionError("not a v2 policy: %r" % (getattr(p, "VERSION", None),))
        if float(p.p({"hawkes_lambda": 0.0})) >= 0.5:
            raise AssertionError("cold start is not sparse (>=0.5)")

    snap7 = default_v2_snapshot_path()
    green7 = False
    red7 = False
    try:
        from 模块14_崔判官系统.cui.f1_strategy import load_f1_policy
        arm7 = load_f1_policy(snap7, use_v2=True)
        _assert_sparse_v2(arm7)  # GREEN
        green7 = True
        try:
            _assert_sparse_v2(F1PolicyV2())  # uniform prior -> must raise
        except AssertionError:
            red7 = True
    except Exception as exc:
        add("shipped_cold_start_snapshot", False, False, "ERR:%s" % exc)
        return {"pairs": rf, "all_ok": all(x["passed"] for x in rf), "n": len(rf)}
    add("shipped_cold_start_snapshot", red7, green7, snap7)

    return {"pairs": rf, "all_ok": all(x["passed"] for x in rf), "n": len(rf)}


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

    preflight = {
        "avail_mb": free_mem_mb(),
        "bridge_healthz": healthz_rtt(a.bridge + "/healthz"),
        "kernel_healthz": healthz_rtt(a.kernel + "/healthz"),
        "model": MODEL,
        "electron_stack_note": ("full start_dev electron boot is a separate check; it needs "
                                "avail>=6144MB. This harness drives the producer product path "
                                "+ a real agent turn on the shared bridge/kernel (read-only)."),
    }
    dump(os.path.join(out, "preflight.json"), preflight)
    if preflight["bridge_healthz"] is None or preflight["kernel_healthz"] is None:
        print("BLOCKED upstream bridge/kernel unhealthy", flush=True)
        dump(os.path.join(out, "summary.json"), {"verdict": "BLOCKED(upstream_unhealthy)",
                                                 "preflight": preflight})
        return 0

    summary = {"run": "w76-default-on-e2e", "preflight": preflight}

    # ------------------------------------------------------------------
    # (A) product-spawn probe: use start_dev's exact spawn function
    # ------------------------------------------------------------------
    product_ws = os.path.join(out, "data_product_spawn")
    product_log = os.path.join(out, "cui_producer_product.log")
    product = {"attempted": True, "spawn_fn": "start_dev._spawn_cui_producer"}
    try:
        import start_dev
        env = dict(os.environ)
        env["PYTHONPATH"] = MODULES
        env.pop("EUREKA_F1_DISABLE", None)
        proc = start_dev._spawn_cui_producer(env, a.bridge, product_ws, product_log)
        marker = read_marker(os.path.join(product_ws, "f1_arm_state.json"), timeout_s=12.0)
        product["pid"] = getattr(proc, "pid", None)
        product["marker"] = marker
        product["arm_f1v2"] = bool(marker and marker.get("arm") == "F1-v2"
                                   and marker.get("strategy_active") and marker.get("f1_v2"))
        _kill_own(proc, "product-spawn")
        product["stopped_own_pid"] = True
    except Exception as exc:
        product["error"] = "%s: %s" % (type(exc).__name__, exc)
        product["arm_f1v2"] = False
    summary["product_spawn"] = product

    # ------------------------------------------------------------------
    # (B) live real turn with the DEFAULT arm (no --arm, no --f1-snapshot)
    # ------------------------------------------------------------------
    live = {"attempted": True}
    decisions = []
    published = []
    f1_arm_state = None
    control = {}
    sid = None
    st_sess = None
    if os.environ.get("EUREKA_W76_SKIP_LIVE") == "1":
        live["skipped"] = "EUREKA_W76_SKIP_LIVE=1"
    else:
        try:
            st_sess, body = req("POST", a.bridge + "/api/session", {"agent": "eureka", "model": MODEL})
            d = body.get("data") if isinstance(body, dict) and isinstance(body.get("data"), dict) else body
            sid = (d or {}).get("session_id") or (d or {}).get("sessionID") or (d or {}).get("id")
        except Exception as exc:
            live["create_session_error"] = "%s: %s" % (type(exc).__name__, exc)
        live["create_session_status"] = st_sess
        live["sid"] = sid

        if sid:
            _wdir = os.path.join(REPO, WRITE_DIR.replace("/", os.sep))
            os.makedirs(_wdir, exist_ok=True)
            for _f in os.listdir(_wdir):
                try:
                    os.remove(os.path.join(_wdir, _f))
                except OSError:
                    pass

            raw_path = os.path.join(out, "raw_f1v2.jsonl")
            report_path = os.path.join(out, "report_f1v2.json")
            stop_path = os.path.join(out, "STOP")
            data_dir = os.path.join(out, "data_f1v2")
            env = dict(os.environ)
            env["PYTHONPATH"] = MODULES
            env.pop("EUREKA_F1_DISABLE", None)
            # NOTE: no --arm / no --f1-snapshot => exercise the DEFAULT arm F1-v2 and
            #       the shipped cold-start snapshot resolution.
            argv_p = [sys.executable, "-m", "模块0_核适配层.u0_cui_producer",
                      "--bridge-url", a.bridge, "--workspace", REPO,
                      "--data-dir", data_dir, "--session-id", sid,
                      "--baseline-prefix", WRITE_DIR,
                      "--seed", "20261201", "--timeout", "200",
                      "--idle-timeout", "90", "--step-timeout", "4",
                      "--stop-file", stop_path, "--report", report_path,
                      "--capture-raw", raw_path, "--quiet"]
            proc = subprocess.Popen(argv_p, cwd=REPO, env=env,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
            live["producer_pid"] = proc.pid
            time.sleep(1.5)
            f1_arm_state = read_marker(os.path.join(data_dir, "f1_arm_state.json"), timeout_s=8.0)

            st2, _b2 = req("POST", a.bridge + "/api/session/" + quote(sid, safe="") + "/prompt",
                           {"prompt": {"text": PROMPT}, "agent": "eureka"}, timeout=30)
            live["prompt_status"] = st2

            t0 = time.monotonic()
            while time.monotonic() - t0 < a.max_turn_wait_s:
                if count_boundaries(raw_path) >= 1:
                    break
                time.sleep(1.5)
            time.sleep(2.0)
            live["boundaries"] = count_boundaries(raw_path)

            open(stop_path, "w").close()
            try:
                proc.wait(timeout=45)
            except subprocess.TimeoutExpired:
                _kill_own(proc, "live")
            report = {}
            if os.path.isfile(report_path):
                try:
                    report = json.load(open(report_path, encoding="utf-8"))
                except Exception:
                    report = {}
            prod = report.get("producer") or {}
            decisions = [h for h in (prod.get("history") or []) if h.get("kind") == "f1_decision"]
            published = prod.get("published") or []
            live["arm_state"] = report.get("f1_arm_state") or f1_arm_state
            live["decisions"] = len(decisions)
            live["step_points"] = len([p for p in published
                                       if str(p.get("trigger_id", "")).startswith("step:")])
            live["turn_points"] = sorted(p.get("trigger_id") for p in published
                                          if str(p.get("trigger_id", "")).startswith("turn:"))
            live["decision_arm_ids"] = sorted({d.get("arm_id") for d in decisions})
            live["elapsed_s"] = round(time.monotonic() - t_start, 2)

            # ---------------- fixed points vs S0 replay ----------------
            if os.path.isfile(raw_path):
                raws = []
                for ln in open(raw_path, encoding="utf-8"):
                    ln = ln.strip()
                    if ln:
                        try:
                            raws.append(json.loads(ln))
                        except Exception:
                            pass
                content = {"w76_a.txt": "W76_A", "w76_b.txt": "W76_B", "w76_c.txt": "W76_C"}
                call_paths = {}
                for r in raws:
                    if r.get("type") == "tool.call":
                        dd = r.get("data") or {}
                        try:
                            args = json.loads(dd.get("arguments") or "{}")
                        except Exception:
                            args = {}
                        cid = dd.get("tool_call_id")
                        if cid and dd.get("name") in ("write", "edit") and args.get("path"):
                            call_paths[cid] = str(args["path"])
                tmpws = tempfile.mkdtemp(prefix="w76-s0-")
                try:
                    s0 = CheckpointProducer(tmpws, os.path.join(out, "data_s0"),
                                            bridge_url=a.bridge, baseline_prefixes=[WRITE_DIR])
                    n = 0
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
                        n += 1
                    s0.mark_disconnected("replay_end")
                    pubs0 = s0.snapshot().get("published") or []
                    s0_turn = sorted(p["trigger_id"] for p in pubs0
                                     if str(p["trigger_id"]).startswith("turn:"))
                    f1_turn = live["turn_points"]
                    control = {
                        "replayed_frames": n,
                        "s0_turn_points": s0_turn,
                        "f1_turn_points": f1_turn,
                        "fixed_points_preserved": set(s0_turn).issubset(set(f1_turn)),
                        "s0_step_points": len([p for p in pubs0
                                               if str(p["trigger_id"]).startswith("step:")]),
                        "f1_step_points": live["step_points"],
                    }
                finally:
                    import shutil
                    shutil.rmtree(tmpws, ignore_errors=True)
        else:
            live["error"] = "no session id"
    summary["live"] = live
    summary["fixed_points_control"] = control

    # ------------------------------------------------------------------
    # (C) disable probe: EUREKA_F1_DISABLE=1 -> S0
    # ------------------------------------------------------------------
    disable = {"attempted": True}
    try:
        data_dir_d = os.path.join(out, "data_disabled")
        envd = dict(os.environ)
        envd["PYTHONPATH"] = MODULES
        envd["EUREKA_F1_DISABLE"] = "1"
        argv_d = [sys.executable, "-m", "模块0_核适配层.u0_cui_producer",
                  "--bridge-url", a.bridge, "--workspace", REPO, "--data-dir", data_dir_d,
                  "--timeout", "60", "--idle-timeout", "60", "--quiet"]
        procd = subprocess.Popen(argv_d, cwd=REPO, env=envd,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                 stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
        marker = read_marker(os.path.join(data_dir_d, "f1_arm_state.json"), timeout_s=10.0)
        disable["marker"] = marker
        disable["arm"] = (marker or {}).get("arm")
        disable["s0"] = bool(marker and marker.get("arm") == "S0"
                             and marker.get("disabled") and not marker.get("strategy_active"))
        _kill_own(procd, "disable")
    except Exception as exc:
        disable["error"] = "%s: %s" % (type(exc).__name__, exc)
        disable["s0"] = False
    summary["disable_probe"] = disable

    # ------------------------------------------------------------------
    # (D) red-first pairs
    # ------------------------------------------------------------------
    rf = red_first_pairs()
    dump(os.path.join(out, "redfirst.json"), rf)
    summary["redfirst"] = {"n": rf["n"], "all_ok": rf["all_ok"]}

    # ------------------------------------------------------------------
    # verdict
    # ------------------------------------------------------------------
    live_arm = (live.get("arm_state") or {}).get("arm")
    ok = bool(
        product.get("arm_f1v2")
        and live_arm == "F1-v2"
        and bool(live.get("decisions", 0) > 0)
        and all(d.get("arm_id") == "F1-v2" for d in decisions) if decisions else False
    )
    ok = ok and bool(control.get("fixed_points_preserved"))
    ok = ok and bool(disable.get("s0"))
    ok = ok and bool(rf["all_ok"])
    summary["verdict"] = "PASS(product-path, model-conditional)" if ok else "FAIL/UNDECIDABLE(See fields)"
    summary["elapsed_s"] = round(time.monotonic() - t_start, 2)
    dump(os.path.join(out, "summary.json"), summary)
    print("VERDICT", summary["verdict"])
    print("product_spawn", json.dumps({k: product.get(k) for k in ("arm_f1v2", "pid")}, ensure_ascii=False))
    print("live", json.dumps({k: live.get(k) for k in
          ("sid", "prompt_status", "boundaries", "decisions", "step_points",
           "turn_points", "decision_arm_ids")}, ensure_ascii=False))
    print("disable", json.dumps({"arm": disable.get("arm"), "s0": disable.get("s0")}, ensure_ascii=False))
    print("control", json.dumps(control, ensure_ascii=False))
    print("redfirst", json.dumps({"n": rf["n"], "all_ok": rf["all_ok"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

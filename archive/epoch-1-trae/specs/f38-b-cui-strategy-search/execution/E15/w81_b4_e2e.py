# -*- coding: utf-8 -*-
"""W81 live E2E harness — B4 independent-process learning on the REAL stack.

Bounded / deadline-guarded (<= ~4 min; formal runs go through
``test_reports/_harness/test_entry_adapter.py``).  It does **not** restart the
shared kernel/bridge — it only attaches read-only (same discipline as W75/W76).

What it exercises
-----------------
(A) **product-spawn probe**: ``start_dev._spawn_cui_producer`` (the exact product
    path) launches the producer with the *default* arm (F1-v2) + *default* B4 arch
    + shipped cold-start snapshot; we read the live ``f1_arm_state.json`` marker
    (arm=F1-v2, f1_arch=b4) then stop it by its own PID.
(B) **live real turn**: a real kernel session + one prompt (writes + non-zero bash
    + read) drives real SSE frames through a B4 producer.  A dense v2 snapshot is
    supplied **only to make the ~6% base-rate step event observable in one turn**;
    the arm stays the product default F1-v2 and the learner is the B4 process.
    We stop it via its own stop-file and read the report (decisions / steps /
    learner stats).
(C) **fixed points**: replay the captured frames through a fresh S0 producer and a
    sparse B4 producer; S0 turn/window fixed points must be preserved.
(D) **fail-closed probe**: a real ``ProcessLearner`` is crashed mid-life → the
    decision side falls back to the last snapshot; a no-snapshot learner → S0
    fail-closed (raises ``LearnerUnavailable``).
(E) **red-first >= 6 pairs** (incl. "RED = dead learner does not fall back must
    raise" and "RED = torn snapshot accepted must raise").

Claim ceiling ``model-conditional`` — not a closed / product-usable claim.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote, urlsplit
import http.client

REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
for _p in (MODULES, REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from 模块14_崔判官系统.cui import strategy_arms  # noqa: E402
from 模块14_崔判官系统 import cui_contract  # noqa: E402
from 模块14_崔判官系统.cui.f1_strategy import (  # noqa: E402
    F1_ARCH_B4,
    F1InvariantError,
    assert_fixed_points_not_reduced,
    default_v2_snapshot_path,
    resolve_f1_arch,
)
from 模块14_崔判官系统.cui.f1.policy_v2 import F1PolicyV2  # noqa: E402
from 模块14_崔判官系统.cui.producer import CheckpointProducer  # noqa: E402
from 模块14_崔判官系统.cui.f1.concurrency.b4 import (  # noqa: E402
    BUCKET_SPACE,
    LearnerUnavailable,
    ProcessLearner,
    QSnapshot,
    SharedRing,
    TornSnapshotError,
    bucket_id_from_features,
    feature_for_bucket,
)
from 模块14_崔判官系统.cui.f1.features_v2 import bucket_key_v2  # noqa: E402
from 模块14_崔判官系统.cui.f1.live_learning import _bucket_id  # noqa: E402

MODEL = {"providerID": "Cherry-deepseek", "id": "deepseek-v4-flash"}
WRITE_DIR = "sandbox/undo_turn_e2e/f38_w81_b4"
NO_WINDOW = 0x08000000


def _ts() -> str:
    return time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())


_PROGRESS_FILE = os.environ.get("TEST_WALL_PROGRESS_FILE", "")
_CASE_RESULT_FILE = os.environ.get("TEST_WALL_CASE_RESULT_FILE", "")


def progress(stage, **detail):
    """Adapter heartbeat: append a ``PROGRESS <json>`` line (stall-safe)."""

    if not _PROGRESS_FILE:
        return
    try:
        with open(_PROGRESS_FILE, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps(
                {"stage": stage, "ts": time.time(), **detail}, ensure_ascii=False) + "\n")
    except OSError:
        pass


def write_case_result(status, **extra):
    """Adapter semantic verdict (four-value), written for ``case_verdict``."""

    if not _CASE_RESULT_FILE:
        return
    try:
        dump(_CASE_RESULT_FILE, {"status": status, **extra})
    except Exception:  # noqa: BLE001
        pass


def dump(path, obj):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(obj, fh, ensure_ascii=False, indent=2)


def req(method, url, body=None, timeout=25):
    p = urlsplit(url)
    conn = http.client.HTTPConnection(p.hostname or "127.0.0.1", int(p.port or 80),
                                      timeout=timeout)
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


def count_tool_results(path):
    try:
        return sum(1 for ln in open(path, encoding="utf-8")
                   if ln.strip() and str(json.loads(ln).get("type")) == "tool.result")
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


def _kill_own(proc):
    try:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
    except Exception:
        pass


PROMPT = (
    "这是端到端观测任务。请在【本条回复内】一次性、真实执行下列步骤，不要只输出文字：\n"
    "1) 用 write 工具创建文件 D:\\eureka_agent\\sandbox\\undo_turn_e2e\\f38_w81_b4\\w81_a.txt，内容 W81_A\n"
    "2) 用 write 工具创建文件 D:\\eureka_agent\\sandbox\\undo_turn_e2e\\f38_w81_b4\\w81_b.txt，内容 W81_B\n"
    "3) 用 write 工具创建文件 D:\\eureka_agent\\sandbox\\undo_turn_e2e\\f38_w81_b4\\w81_c.txt，内容 W81_C\n"
    "4) 用 bash 工具运行命令：python -c \"import time,sys;time.sleep(2);sys.exit(1)\"  "
    "（该命令约 2 秒后以非零码退出；请如实执行，不要改成会成功的命令）\n"
    "5) 用 read 工具读取 w81_a.txt\n"
    "只做上述 5 步，不要创建其它文件。"
)


# ---------------------------------------------------------------------------
# red-first helpers (RED must raise)
# ---------------------------------------------------------------------------
def _assert_codec_consistent(mapper=bucket_id_from_features):
    for rate in (0.0, 0.05, 0.2, 0.4, 0.8):
        for dur in (0, 1, 3):
            for lam in (0.0, 0.05, 0.2, 0.5, 2.0):
                feats = {"kept_fail_rate": rate, "dur_anom_recent": dur,
                         "hawkes_lambda": lam}
                if mapper(feats) != _bucket_id(*bucket_key_v2(feats)):
                    raise AssertionError("codec mismatch %r" % (feats,))
    for bid in range(BUCKET_SPACE):
        if mapper(feature_for_bucket(bid)) != bid:
            raise AssertionError("bucket %d round-trip failed" % bid)


def _assert_torn_rejected(read_callable):
    try:
        read_callable()
    except TornSnapshotError:
        return
    raise AssertionError("torn snapshot was accepted (no TornSnapshotError)")


class _FlipVersions:
    def __init__(self):
        self.n = 0

    def __getitem__(self, idx):
        self.n += 1
        return self.n


def _assert_fallback_to_last_snapshot(learner, pre_version, pre_vals):
    try:
        version, vals = learner.read_q()
    except Exception as exc:  # noqa: BLE001
        raise AssertionError("dead learner did NOT fall back: %s: %s"
                             % (type(exc).__name__, exc))
    if int(version) != int(pre_version) or list(vals) != list(pre_vals):
        raise AssertionError("fallback snapshot differs from last snapshot")


def _assert_failclosed_s0(learner):
    if learner.is_ready():
        raise AssertionError("no-snapshot dead learner reported ready")
    try:
        learner.read_q_bucket(0)
    except LearnerUnavailable:
        return
    raise AssertionError("no-snapshot dead learner still returned q")


def red_first_pairs():
    rf = []

    def add(name, red_ok, green_ok, detail=""):
        rf.append({"name": name, "red_ok": bool(red_ok), "green_ok": bool(green_ok),
                   "passed": bool(red_ok and green_ok), "detail": detail})

    # 1) codec parity (RED = wrong mapper must raise)
    g1 = True
    try:
        _assert_codec_consistent()
    except AssertionError:
        g1 = False
    r1 = False
    try:
        _assert_codec_consistent(lambda feats: 0)
    except AssertionError:
        r1 = True
    add("b4_codec_parity", r1, g1, "bucket id == v2 bucket")

    # 2) ring publish order (RED = unpublished payload leak must raise)
    def _assert_payload_hidden(ring):
        h = int(ring.head.value)
        ring.buf[h & ring.mask] = 123  # store payload, do NOT publish head
        out = []
        n = ring.pop_batch(8, out)
        if n != 0 or out:
            raise AssertionError("unpublished payload leaked to consumer: %r" % (out,))
        ring.head.value = h + 1  # publish
        out = []
        n = ring.pop_batch(8, out)
        if n != 1 or out != [123]:
            raise AssertionError("published payload not delivered exactly once")

    class _LeakyRing:
        capacity = 8
        mask = 7

        class _V:
            def __init__(self, value=0):
                self.value = value

        def __init__(self):
            self.buf = [0] * 8
            self.head = self._V()
            self.tail = self._V()

        def pop_batch(self, max_n, out):
            out.append(self.buf[int(self.tail.value) & self.mask])
            return 1

    g2 = True
    try:
        _assert_payload_hidden(SharedRing.create(16))
    except AssertionError:
        g2 = False
    r2 = False
    try:
        _assert_payload_hidden(_LeakyRing())
    except AssertionError:
        r2 = True
    add("b4_ring_publish_order", r2, g2, "payload before head invisible until publish")

    # 3) torn snapshot must be rejected (RED = accepted torn must raise)
    good = QSnapshot.create([0.5] * BUCKET_SPACE)
    g3 = False
    try:
        v, vals = good.read()
        g3 = (v >= 1 and len(vals) == BUCKET_SPACE)
    except Exception:
        g3 = False
    torn = QSnapshot.create([0.5] * BUCKET_SPACE)
    torn._versions = _FlipVersions()
    r3 = False
    try:
        _assert_torn_rejected(lambda: torn.read_bucket(0))
        _assert_torn_rejected(lambda: torn.read())
        try:
            _assert_torn_rejected(lambda: (0, 0.5))
        except AssertionError:
            r3 = True
    except TornSnapshotError:
        r3 = False
    add("b4_torn_snapshot_rejected", r3, g3, "version fence rejects torn read")

    # 4) dead learner falls back to last snapshot (MANDATED RED)
    snap = F1PolicyV2().snapshot()
    lr = ProcessLearner(snap, spawn=True, wake_interval_s=0.01, max_restarts=0)
    g4 = r4 = False
    try:
        t0 = time.time()
        while time.time() - t0 < 8 and not lr.published():
            time.sleep(0.02)
        pv, pvals = lr.read_q()
        lr.simulate_crash()
        time.sleep(0.1)
        try:
            _assert_fallback_to_last_snapshot(lr, pv, pvals)
            g4 = not lr.health().get("alive")
        except AssertionError:
            g4 = False
        try:
            _assert_fallback_to_last_snapshot(
                type("X", (), {"read_q": lambda self: (_ for _ in ()).throw(
                    LearnerUnavailable("no fallback")), "is_ready": lambda self: False})(),
                pv, pvals)
        except AssertionError:
            r4 = True
    finally:
        lr.close()
    add("b4_dead_learner_falls_back", r4, g4, "last snapshot served after crash")

    # 5) no snapshot -> S0 fail-closed (RED = ready-despite-no-snapshot must raise)
    nr = ProcessLearner(F1PolicyV2().snapshot(), spawn=False)
    g5 = False
    try:
        _assert_failclosed_s0(nr)
        g5 = not nr.is_ready()
    finally:
        nr.close()

    class _ReadyNoSnap:
        def is_ready(self):
            return True

        def read_q_bucket(self, bucket_id):
            return 0.5

    r5 = False
    try:
        _assert_failclosed_s0(_ReadyNoSnap())
    except AssertionError:
        r5 = True
    add("b4_no_snapshot_failclosed_s0", r5, g5, "dead + no snapshot -> S0")

    # 6) learner process actually learns (RED = frozen learner must raise)
    lr2 = ProcessLearner(snap, spawn=True, wake_interval_s=0.01, max_restarts=0)
    g6 = False
    try:
        t0 = time.time()
        while time.time() - t0 < 8 and not lr2.published():
            time.sleep(0.02)
        before = lr2.read_q_bucket(0)
        for _ in range(400):
            lr2.submit({"kept_fail_rate": 0.0, "dur_anom_recent": 0,
                        "hawkes_lambda": 0.0}, True)
        t0 = time.time()
        after = before
        while time.time() - t0 < 8:
            after = lr2.read_q_bucket(0)
            if after > before + 1e-3:
                break
            time.sleep(0.02)
        g6 = (after > before + 1e-3) and lr2.health().get("alive")
    finally:
        lr2.close()

    class _Frozen:
        def read_q_bucket(self, bucket_id):
            return 0.5

        def submit(self, features, hit):
            return True

    r6 = False
    try:
        before = 0.5
        if not (_Frozen().read_q_bucket(0) > before + 1e-3):
            raise AssertionError("frozen learner was not caught")
    except AssertionError:
        r6 = True
    add("b4_learner_process_learns", r6, bool(g6), "q rises under hits")

    # 7) fixed-point invariant (RED = drop a fixed point must raise)
    base = tuple(cui_contract.FIVE_TIMEPOINTS)
    g7 = True
    try:
        assert_fixed_points_not_reduced(base, base + ("step:x:1",))
    except F1InvariantError:
        g7 = False
    r7 = False
    try:
        assert_fixed_points_not_reduced(base, base[:-1])
    except F1InvariantError:
        r7 = True
    add("b4_fixed_points_not_reduced", r7, g7, "superset ok / drop raises")

    # 8) arch resolution (RED = unknown/b3 default mistaken for b4 must raise)
    def _assert_b4(arch):
        if arch != F1_ARCH_B4:
            raise AssertionError("arch %r is not b4" % (arch,))

    g8 = True
    try:
        _assert_b4(resolve_f1_arch("b4"))
    except AssertionError:
        g8 = False
    r8 = False
    try:
        _assert_b4(resolve_f1_arch("b3"))
    except AssertionError:
        r8 = True
    add("b4_arch_resolution", r8, g8, "b4 explicit; b3 distinct")

    return {"pairs": rf, "all_ok": all(x["passed"] for x in rf), "n": len(rf)}


def _dense_snapshot_path(out):
    path = os.path.join(out, "dense_v2_fixture.json")
    dump(path, F1PolicyV2(global_prior=(1000.0, 1e-6)).snapshot())
    return path


def _sparse_snapshot_path(out):
    path = os.path.join(out, "sparse_v2_fixture.json")
    dump(path, F1PolicyV2(global_prior=(1e-6, 1000.0)).snapshot())
    return path


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--bridge", default="http://127.0.0.1:8770")
    ap.add_argument("--kernel", default="http://127.0.0.1:23336")
    ap.add_argument("--max-turn-wait-s", type=float, default=150.0)
    ap.add_argument("--max-total-s", type=float, default=240.0)
    ap.add_argument("--preflight-retry-s", type=float, default=12.0)
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    t_start = time.monotonic()
    deadline = t_start + float(a.max_total_s)

    preflight = {
        "avail_mb": free_mem_mb(),
        "bridge_healthz": healthz_rtt(a.bridge + "/healthz"),
        "kernel_healthz": healthz_rtt(a.kernel + "/healthz"),
        "model": MODEL,
        "arch_default": "b4",
        "read_only_note": "attaches shared kernel/bridge; does not restart them",
    }
    # bounded retry: a transient health blip should not masquerade as BLOCKED.
    deadline_pre = time.monotonic() + float(a.preflight_retry_s)
    while (preflight["bridge_healthz"] is None or preflight["kernel_healthz"] is None) \
            and time.monotonic() < deadline_pre:
        progress("preflight_retry", bridge=preflight["bridge_healthz"],
                 kernel=preflight["kernel_healthz"])
        time.sleep(2.0)
        preflight["bridge_healthz"] = healthz_rtt(a.bridge + "/healthz")
        preflight["kernel_healthz"] = healthz_rtt(a.kernel + "/healthz")
    dump(os.path.join(out, "preflight.json"), preflight)
    progress("preflight", avail_mb=preflight["avail_mb"],
             bridge=preflight["bridge_healthz"], kernel=preflight["kernel_healthz"])
    if preflight["bridge_healthz"] is None or preflight["kernel_healthz"] is None:
        dump(os.path.join(out, "summary.json"),
             {"verdict": "BLOCKED(upstream_unhealthy)", "preflight": preflight})
        write_case_result("BLOCKED", reason="upstream_unhealthy")
        print("BLOCKED upstream bridge/kernel unhealthy", flush=True)
        return 1

    summary = {"run": "w81-b4-e2e", "preflight": preflight}

    # (A) product-spawn probe (default arm + default B4 arch)
    product = {"attempted": True, "spawn_fn": "start_dev._spawn_cui_producer"}
    try:
        import start_dev
        env = dict(os.environ)
        env["PYTHONPATH"] = MODULES
        env.pop("EUREKA_F1_DISABLE", None)
        pdir = os.path.join(out, "data_product_spawn")
        plog = os.path.join(out, "cui_producer_product.log")
        proc = start_dev._spawn_cui_producer(env, a.bridge, pdir, plog)
        marker = read_marker(os.path.join(pdir, "f1_arm_state.json"), timeout_s=12.0)
        product["pid"] = getattr(proc, "pid", None)
        product["marker"] = marker
        product["arm_f1v2"] = bool(marker and marker.get("arm") == "F1-v2")
        product["arch_b4"] = bool(marker and marker.get("f1_arch") == "b4")
        _kill_own(proc)
        product["stopped_own_pid"] = True
    except Exception as exc:
        product["error"] = "%s: %s" % (type(exc).__name__, exc)
        product["arm_f1v2"] = False
        product["arch_b4"] = False
    summary["product_spawn"] = product
    progress("product_spawn", arm_f1v2=product.get("arm_f1v2"),
             arch_b4=product.get("arch_b4"))

    # (B) live real turn through a B4 producer (dense fixture for observable density)
    dense = _dense_snapshot_path(out)
    live = {"attempted": True, "snapshot_fixture": "dense_v2_fixture (verification only)"}
    control = {}
    sid = None
    if time.monotonic() >= deadline:
        live["skipped"] = "deadline"
    else:
        try:
            st_sess, body = req("POST", a.bridge + "/api/session",
                                {"agent": "eureka", "model": MODEL})
            d = body.get("data") if isinstance(body, dict) and isinstance(body.get("data"), dict) else body
            sid = (d or {}).get("session_id") or (d or {}).get("sessionID") or (d or {}).get("id")
            live["create_session_status"] = st_sess
            live["sid"] = sid
        except Exception as exc:
            live["create_session_error"] = "%s: %s" % (type(exc).__name__, exc)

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
            argv_p = [sys.executable, "-m", "模块0_核适配层.u0_cui_producer",
                      "--bridge-url", a.bridge, "--workspace", REPO,
                      "--data-dir", data_dir, "--session-id", sid,
                      "--baseline-prefix", "sandbox",
                      "--arm", "F1-v2", "--f1-arch", "b4",
                      "--f1-snapshot", dense,
                      "--seed", "20261201", "--timeout", "200", "--idle-timeout", "90",
                      "--step-timeout", "4", "--stop-file", stop_path,
                      "--report", report_path, "--capture-raw", raw_path, "--quiet"]
            proc = subprocess.Popen(argv_p, cwd=REPO, env=env,
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                    stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
            live["producer_pid"] = proc.pid
            try:
                time.sleep(1.5)
                st2, _b2 = req("POST",
                               a.bridge + "/api/session/" + quote(sid, safe="") + "/prompt",
                               {"prompt": {"text": PROMPT}, "agent": "eureka"}, timeout=30)
                live["prompt_status"] = st2
                t0 = time.monotonic()
                saw_results = 0
                while (time.monotonic() - t0 < a.max_turn_wait_s
                       and time.monotonic() < deadline):
                    if count_boundaries(raw_path) >= 1:
                        break
                    saw_results = count_tool_results(raw_path)
                    if saw_results >= 4:  # 3 writes + bash (+ optional read)
                        time.sleep(2.0)  # grace for the producer to publish
                        break
                    progress("live_wait", tool_results=saw_results,
                             boundaries=count_boundaries(raw_path))
                    time.sleep(1.0)
                live["tool_results_seen"] = saw_results
                live["boundaries"] = count_boundaries(raw_path)
            finally:
                open(stop_path, "w").close()
                try:
                    proc.wait(timeout=45)
                except subprocess.TimeoutExpired:
                    _kill_own(proc)
            report = {}
            if os.path.isfile(report_path):
                try:
                    report = json.load(open(report_path, encoding="utf-8"))
                except Exception:
                    report = {}
            prod = report.get("producer") or {}
            decisions = [h for h in (prod.get("history") or [])
                         if h.get("kind") == "f1_decision"]
            published = prod.get("published") or []
            learner_stats = report.get("f1_learner") or {}
            live["arm_state"] = report.get("f1_arm_state")
            live["decisions"] = len(decisions)
            live["step_points"] = len([p for p in published
                                       if str(p.get("trigger_id", "")).startswith("step:")])
            live["turn_points"] = sorted(p.get("trigger_id") for p in published
                                         if str(p.get("trigger_id", "")).startswith("turn:"))
            live["decision_arm_ids"] = sorted({d.get("arm_id") for d in decisions})
            live["learner"] = learner_stats
            live["learner_alive_during_run"] = bool(
                learner_stats.get("spawn_count", 0) >= 1
                and learner_stats.get("published")
                and learner_stats.get("errors", 1) == 0)
            live["elapsed_s"] = round(time.monotonic() - t_start, 2)

            # (C) fixed points: S0 replay vs sparse B4 replay of the captured frames
            if os.path.isfile(raw_path):
                raws = []
                for ln in open(raw_path, encoding="utf-8"):
                    ln = ln.strip()
                    if ln:
                        try:
                            raws.append(json.loads(ln))
                        except Exception:
                            pass
                content = {"w81_a.txt": "W81_A", "w81_b.txt": "W81_B", "w81_c.txt": "W81_C"}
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
                tmpws = tempfile.mkdtemp(prefix="w81-s0-")
                try:
                    s0 = CheckpointProducer(tmpws, os.path.join(out, "data_s0"),
                                            bridge_url=a.bridge,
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
                    s0_turn = sorted(p["trigger_id"] for p in pubs0
                                     if str(p["trigger_id"]).startswith("turn:"))
                finally:
                    shutil.rmtree(tmpws, ignore_errors=True)
                # sparse B4 replay: p~0 -> turn/window fixed points preserved
                tmpws2 = tempfile.mkdtemp(prefix="w81-b4replay-")
                b4r = None
                try:
                    b4r = CheckpointProducer(
                        tmpws2, os.path.join(out, "data_b4_sparse"),
                        bridge_url=a.bridge, baseline_prefixes=[WRITE_DIR],
                        strategy_enabled=True, arm="F1-v2",
                        f1_snapshot_path=_sparse_snapshot_path(out),
                        f1_arch="b4", live_learning=True)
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
                    b4_turn = sorted(p["trigger_id"] for p in pubs
                                     if str(p["trigger_id"]).startswith("turn:"))
                    b4_steps = sorted(p["trigger_id"] for p in pubs
                                      if str(p["trigger_id"]).startswith("step:"))
                    control = {
                        "replayed_frames": len(raws),
                        "s0_turn_points": s0_turn,
                        "b4_sparse_turn_points": b4_turn,
                        "b4_sparse_step_points": b4_steps,
                        "fixed_points_preserved": set(s0_turn).issubset(set(b4_turn)),
                    }
                finally:
                    if b4r is not None:
                        b4r.close_learner()
                    shutil.rmtree(tmpws2, ignore_errors=True)
    summary["live"] = live
    summary["fixed_points_control"] = control
    progress("live_done", decisions=live.get("decisions"),
             step_points=live.get("step_points"),
             fixed=control.get("fixed_points_preserved"))

    # (E) red-first pairs
    rf = red_first_pairs()
    dump(os.path.join(out, "redfirst.json"), rf)
    summary["redfirst"] = {"n": rf["n"], "all_ok": rf["all_ok"]}
    progress("redfirst", n=rf["n"], all_ok=rf["all_ok"])

    # verdict
    live_arm = (live.get("arm_state") or {}).get("arm")
    ok = bool(
        product.get("arm_f1v2")
        and product.get("arch_b4")
        and live_arm == "F1-v2"
        and int(live.get("decisions", 0)) > 0
        and int(live.get("step_points", 0)) > 0
        and bool(live.get("learner_alive_during_run"))
        and bool(control.get("fixed_points_preserved"))
        and bool(rf["all_ok"])
    )
    summary["verdict"] = "PASS(b4-real-turn, model-conditional)" if ok else \
        "FAIL/UNDECIDABLE(See fields)"
    summary["elapsed_s"] = round(time.monotonic() - t_start, 2)
    dump(os.path.join(out, "summary.json"), summary)
    if ok:
        write_case_result("PASS", verdict=summary["verdict"])
    else:
        write_case_result("FAIL", verdict=summary["verdict"])
    print("VERDICT", summary["verdict"], flush=True)
    print("product", json.dumps({k: product.get(k) for k in
          ("arm_f1v2", "arch_b4", "pid")}, ensure_ascii=False), flush=True)
    print("live", json.dumps({k: live.get(k) for k in
          ("sid", "boundaries", "decisions", "step_points", "turn_points",
           "decision_arm_ids", "learner_alive_during_run")}, ensure_ascii=False), flush=True)
    print("learner", json.dumps(live.get("learner") or {}, ensure_ascii=False), flush=True)
    print("control", json.dumps(control, ensure_ascii=False), flush=True)
    print("redfirst", json.dumps({"n": rf["n"], "all_ok": rf["all_ok"]},
                                 ensure_ascii=False), flush=True)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())

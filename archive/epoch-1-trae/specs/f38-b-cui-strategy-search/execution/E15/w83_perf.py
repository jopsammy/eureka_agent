# -*- coding: utf-8 -*-
"""W83 performance harness — B4 (independent-process learning) vs native / B3,
and the real-stack end-to-end turn latency.

Two modes (each run formally via ``test_reports/_harness/test_entry_adapter.py``)::

    python w83_perf.py --mode micro --out <dir> [--n 20000] [--rounds 3]
    python w83_perf.py --mode e2e   --out <dir> --arch b4 [--bridge URL]

Claim ceiling ``model-conditional``; not a product-usable / closed claim.

micro
-----
Measures the **product** per-step decision hot path for every arm (same feature
sequence, deterministic), using the *real* product classes:

* ``native``  = ``F1Arm(F1PolicyV2).p`` only  (no learning hand-off)   — baseline
* ``inline``  = ``F1Arm(F1PolicyV2).p`` + ``arm.observe`` (sync in-loop)
* ``b3``      = ``F1Arm(F1PolicyV2).p`` + ``LiveLearner.submit`` (SPSC ring, thread)
* ``b4``      = ``F1Arm(B4PolicyView(ProcessLearner)).p`` + ``ProcessLearner.submit``
                (real shared-memory ring + real B4 learner **process**)

Reported per arm: p50/p99/p999 µs, throughput, and (b4) live learner-process
CPU%/RSS + IPC (pushed / dropped / snapshot_version).  Judge: **B4/native p99
ratio**; >2x is a significant regression, <=1.2x is "close to native".

Honest note: the real kernel feeds F1 a *sparse* step cadence (a handful of
decisions per turn, seconds apart); the dense synthetic loop here is a **stress
upper bound**, not the real cadence.

e2e
---
Drives a real bridge prompt through a real ``u0_cui_producer --f1-arch <arch>``
consuming real SSE frames (same path as W81).  Measures end-to-end turn latency,
and for b4 the live learner-process CPU%/RSS sampled from the producer's child
tree, plus the report's ring/IPC stats.  Model /provider are fixed
(``deepseek-v4-flash`` under ``Cherry-deepseek`` = the task's "deepseek-flash").
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from array import array
from urllib.parse import quote, urlsplit
import http.client

REPO = r"D:\eureka_agent"
MODULES = os.path.join(REPO, "modules")
for _p in (MODULES, REPO):
    if _p not in sys.path:
        sys.path.insert(0, _p)

MODEL = {"providerID": "Cherry-deepseek", "id": "deepseek-v4-flash"}
NO_WINDOW = 0x08000000
AVAIL_FLOOR_MB = 6144
RSS_LIMIT_MB = 1024

_PROGRESS = os.environ.get("TEST_WALL_PROGRESS_FILE", "")
_CASE_RESULT = os.environ.get("TEST_WALL_CASE_RESULT_FILE", "")


def progress(stage, **detail):
    if not _PROGRESS:
        return
    try:
        with open(_PROGRESS, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps(
                {"stage": stage, "ts": time.time(), **detail}, ensure_ascii=False) + "\n")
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


def req(method, url, body=None, timeout=25):
    p = urlsplit(url)
    conn = http.client.HTTPConnection(p.hostname or "127.0.0.1", int(p.port or 80), timeout=timeout)
    path = (p.path or "/") + (("?" + p.query) if p.query else "")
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
    except Exception:  # noqa: BLE001
        return r.status, raw[:300]


def healthz_rtt(url, timeout=4.0):
    t0 = time.perf_counter()
    try:
        st, _ = req("GET", url, timeout=timeout)
        return round((time.perf_counter() - t0) * 1000.0, 2) if st == 200 else None
    except Exception:  # noqa: BLE001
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
    except Exception:  # noqa: BLE001
        return None


def rss_mb():
    try:
        import psutil
        return round(psutil.Process().memory_info().rss / (1024 * 1024), 1)
    except Exception:  # noqa: BLE001
        return None


def percentiles_us(samples_ns):
    if not samples_ns:
        return {"p50": None, "p99": None, "p999": None, "max": None, "n": 0}
    xs = sorted(samples_ns)
    n = len(xs)

    def _pct(p):
        idx = min(n - 1, max(0, int(round((p / 100.0) * n)) - 1))
        return round(xs[idx] / 1000.0, 3)

    return {"p50": _pct(50), "p99": _pct(99), "p999": _pct(99.9),
            "max": round(xs[-1] / 1000.0, 3), "n": n,
            "mean": round((sum(xs) / n) / 1000.0, 3)}


# ---------------------------------------------------------------------------
# deterministic v2 feature workload (same sequence for every arm)
# ---------------------------------------------------------------------------
_RATES = (0.0, 0.05, 0.2, 0.45, 0.8)
_DURS = (0, 1, 2, 3)
_HAWKES = (0.0, 0.1, 0.5, 1.0, 2.0)


def make_workload(n, seed=20261201):
    feats = [None] * n
    hits = [0] * n
    for i in range(n):
        feats[i] = {
            "kept_fail_rate": _RATES[i % len(_RATES)],
            "dur_anom_recent": _DURS[(i // 3) % len(_DURS)],
            "hawkes_lambda": _HAWKES[(i // 5) % len(_HAWKES)],
        }
        # ~6% hit rate, deterministic (LCG) so every arm sees the identical stream
        hits[i] = 1 if ((i * 2654435761 + seed) & 0xFFFF) < int(0.06 * 0xFFFF) else 0
    return feats, hits


# ---------------------------------------------------------------------------
# micro arms (all use the real product classes)
# ---------------------------------------------------------------------------
def _time_loop(n, step_fn):
    samples = array("q", bytes(8 * n))
    pc = time.perf_counter_ns
    t0w = time.perf_counter()
    for i in range(n):
        t0 = pc()
        step_fn(i)
        samples[i] = pc() - t0
    wall = time.perf_counter() - t0w
    return samples, wall


def arm_native(feats, hits, n):
    from 模块14_崔判官系统.cui.f1_strategy import F1Arm
    from 模块14_崔判官系统.cui.f1.policy_v2 import F1PolicyV2
    arm = F1Arm(F1PolicyV2())
    samples, wall = _time_loop(n, lambda i: arm.p(feats[i]))
    return samples, {"wall_s": wall, "throughput": n / wall if wall else None, "mode": "native/no-learning"}


def arm_inline(feats, hits, n):
    from 模块14_崔判官系统.cui.f1_strategy import F1Arm
    from 模块14_崔判官系统.cui.f1.policy_v2 import F1PolicyV2
    arm = F1Arm(F1PolicyV2())

    def step(i):
        arm.p(feats[i])
        arm.observe(feats[i], hits[i])

    samples, wall = _time_loop(n, step)
    return samples, {"wall_s": wall, "throughput": n / wall if wall else None, "mode": "inline/sync-observe"}


def arm_b3(feats, hits, n):
    from 模块14_崔判官系统.cui.f1_strategy import F1Arm
    from 模块14_崔判官系统.cui.f1.policy_v2 import F1PolicyV2
    from 模块14_崔判官系统.cui.f1.live_learning import LiveLearner
    arm = F1Arm(F1PolicyV2())
    learner = LiveLearner(arm)
    learner.start()

    def step(i):
        arm.p(feats[i])
        learner.submit(feats[i], hits[i])

    try:
        samples, wall = _time_loop(n, step)
    finally:
        stats = learner.close()
    return samples, {"wall_s": wall, "throughput": n / wall if wall else None,
                     "mode": "b3/ring-thread", "learner": {k: stats.get(k) for k in
                     ("form", "observed", "dropped", "cpu_s", "error")}}


def _wait_published(learner, timeout=8.0):
    t0 = time.time()
    while time.time() - t0 < timeout:
        if learner.published():
            return True
        time.sleep(0.02)
    return False


def arm_b4(feats, hits, n):
    from 模块14_崔判官系统.cui.f1_strategy import F1Arm
    from 模块14_崔判官系统.cui.f1.policy_v2 import F1PolicyV2
    from 模块14_崔判官系统.cui.f1.concurrency.b4 import ProcessLearner, B4PolicyView
    learner = ProcessLearner(F1PolicyV2().snapshot(), spawn=True)
    view = B4PolicyView(learner)
    arm = F1Arm(view)
    published = _wait_published(learner)
    pid = learner.health().get("pid")
    pchild = None
    try:
        import psutil
        pchild = psutil.Process(pid) if pid else None
    except Exception:  # noqa: BLE001
        pchild = None
    c0 = r0 = None
    if pchild is not None:
        try:
            ct = pchild.cpu_times()
            c0 = ct.user + ct.system
            r0 = pchild.memory_info().rss
        except Exception:  # noqa: BLE001
            pass
    pushed = 0

    def step(i):
        nonlocal pushed
        arm.p(feats[i])
        if learner.submit(feats[i], hits[i]):
            pushed += 1

    try:
        samples, wall = _time_loop(n, step)
        health = learner.health()
        c1 = r1 = None
        if pchild is not None:
            try:
                ct = pchild.cpu_times()
                c1 = ct.user + ct.system
                r1 = pchild.memory_info().rss
            except Exception:  # noqa: BLE001
                pass
    finally:
        learner.close()
    cpu_s = None if (c0 is None or c1 is None) else round(c1 - c0, 4)
    cpu_pct = None if (cpu_s is None or wall <= 0) else round(100.0 * cpu_s / wall, 1)
    meta = {
        "wall_s": wall, "throughput": n / wall if wall else None,
        "mode": "b4/process",
        "published": published,
        "learner_pid": pid,
        "learner_child_cpu_s": cpu_s,
        "learner_child_cpu_pct": cpu_pct,
        "learner_child_rss_mb": None if r1 is None else round(r1 / (1024 * 1024), 1),
        "ipc": {"pushed": pushed, "attempted": n,
                "dropped": health.get("dropped"), "snapshot_version": health.get("snapshot_version"),
                "errors": health.get("errors"), "spawn_count": health.get("spawn_count")},
    }
    return samples, meta


ARM_FUNCS = {"native": arm_native, "inline": arm_inline, "b3": arm_b3, "b4": arm_b4}


def _merge(sample_lists):
    merged = array("q")
    for s in sample_lists:
        merged.extend(s)
    return merged


def run_micro(n, rounds, out):
    from 模块14_崔判官系统.cui.f1_strategy import F1Arm
    from 模块14_崔判官系统.cui.f1.policy_v2 import F1PolicyV2

    avail0 = free_mem_mb()
    if avail0 is not None and avail0 < AVAIL_FLOOR_MB:
        res = {"mode": "micro", "verdict": "BLOCKED", "reason": "avail<%d" % AVAIL_FLOOR_MB,
               "avail_mb": avail0}
        dump(os.path.join(out, "perf_detail.json"), res)
        write_case_result("BLOCKED", reason=res["reason"])
        return res

    feats, hits = make_workload(n)
    arms = ("native", "inline", "b3", "b4")
    per_arm_samples = {a: [] for a in arms}
    per_arm_meta = {a: [] for a in arms}
    per_round_p99 = []
    # round-outer so all four arms are measured back-to-back within a round
    # (controls cross-round load drift, which moved the raw ratio 0.7x..1.5x).
    for r in range(rounds):
        row = {}
        for arm in arms:
            samples, meta = ARM_FUNCS[arm](feats, hits, n)
            per_arm_samples[arm].append(samples)
            per_arm_meta[arm].append(meta)
            row[arm] = percentiles_us(samples)["p99"]
            progress("micro_round", arm=arm, round=r, p99=row[arm])
        per_round_p99.append(row)
    per_arm = {}
    for arm in arms:
        merged = _merge(per_arm_samples[arm])
        metas = per_arm_meta[arm]
        per_arm[arm] = {"percentiles_us": percentiles_us(merged),
                        "throughput_median": _median([m.get("throughput") for m in metas]),
                        "mode": metas[-1].get("mode"),
                        "p99_rounds": [per_round_p99[k][arm] for k in range(rounds)]}
        if arm == "b4":
            per_arm[arm]["learner_child_cpu_pct_median"] = _median([m.get("learner_child_cpu_pct") for m in metas])
            per_arm[arm]["learner_child_rss_mb_median"] = _median([m.get("learner_child_rss_mb") for m in metas])
            ipc = dict(metas[-1].get("ipc") or {})
            ipc["dropped_rounds"] = [ (m.get("ipc") or {}).get("dropped") for m in metas ]
            per_arm[arm]["ipc"] = ipc
            per_arm[arm]["published"] = all(bool(m.get("published")) for m in metas)
        if arm == "b3":
            per_arm[arm]["learner"] = metas[-1].get("learner")

    native_p99 = per_arm["native"]["percentiles_us"]["p99"]
    b4_p99 = per_arm["b4"]["percentiles_us"]["p99"]
    b3_p99 = per_arm["b3"]["percentiles_us"]["p99"]
    merged_ratio = (float(b4_p99) / float(native_p99)) if (native_p99 and b4_p99) else None
    per_round_ratio = [per_round_p99[k]["b4"] / per_round_p99[k]["native"]
                       for k in range(rounds)
                       if per_round_p99[k].get("native") and per_round_p99[k].get("b4")]
    ratio = _median(per_round_ratio) if per_round_ratio else merged_ratio
    ratio_b3 = _median([per_round_p99[k]["b3"] / per_round_p99[k]["native"]
                        for k in range(rounds)
                        if per_round_p99[k].get("native") and per_round_p99[k].get("b3")]) if rounds else None

    # ---- red-first: the "no significant regression" assertion can fail ----
    class _SlowView:
        VERSION = "slow"

        def p(self, features):
            time.sleep(0.0004)
            return 0.5

        def observe(self, features, hit):
            return None

        def snapshot(self):
            return {}

        def load(self, snap):
            return None

    slow_arm = F1Arm(_SlowView())
    slow_samples, _ = _time_loop(min(n, 4000), lambda i: slow_arm.p(feats[i]))
    slow_p99 = percentiles_us(slow_samples)["p99"]
    red_ok = bool(slow_p99 is not None and native_p99 is not None and slow_p99 > 2.0 * native_p99)
    green_ok = bool(ratio is not None and ratio <= 2.0)
    instr_ok = bool(percentiles_us(list(range(1, 101)))["p50"] is not None)

    red_first = {
        "pairs": [
            {"name": "regression_assertion_can_fail",
             "detail": "slow view (sleep 0.4ms/step) must exceed 2x native p99 (proves the judge can red)",
             "red_ok": red_ok, "green_ok": green_ok, "passed": bool(red_ok)},
            {"name": "percentile_instrument", "red_ok": True, "green_ok": instr_ok, "passed": instr_ok},
        ],
        "slow_p99_us": slow_p99, "native_p99_us": native_p99,
        "all_ok": bool(red_ok and instr_ok),
    }

    if ratio is None:
        verdict, reason = "UNDECIDABLE", "missing p99"
    elif ratio <= 1.2:
        verdict, reason = "PASS", "B4 p99 <= 1.2x native (close to native)"
    elif ratio <= 2.0:
        verdict, reason = "PASS", "B4 p99 in (1.2x,2.0x] native (within tolerance)"
    else:
        verdict, reason = "FAIL", "B4 p99 > 2x native -> tuning required"

    result = {
        "mode": "micro", "n": n, "rounds": rounds,
        "verdict": verdict, "reason": reason,
        "arms": per_arm,
        "ratio_b4_over_native_p99": None if ratio is None else round(ratio, 4),
        "ratio_b4_over_native_p99_merged": None if merged_ratio is None else round(merged_ratio, 4),
        "ratio_b4_over_native_p99_per_round": [round(x, 4) for x in per_round_ratio],
        "ratio_b3_over_native_p99": None if ratio_b3 is None else round(ratio_b3, 4),
        "per_round_p99_us": per_round_p99,
        "tuning_required": bool(ratio is not None and ratio > 2.0),
        "red_first": red_first,
        "selfcheck": {"passed": bool(instr_ok and per_arm["b4"].get("published") is not False
                                     and (per_arm["b4"].get("ipc", {}).get("attempted") or 0) > 0),
                      "b4_published": per_arm["b4"].get("published"),
                      "b4_ipc_attempted": per_arm["b4"].get("ipc", {}).get("attempted")},
        "resource": {"avail_mb_before": avail0, "avail_mb_after": free_mem_mb(), "rss_mb": rss_mb()},
    }
    # NOTE: write detail to perf_detail.json, NOT result.json — the F40 adapter
    # writes its own aggregate result.json into the case dir and would clobber it.
    dump(os.path.join(out, "perf_detail.json"), result)
    dump(os.path.join(out, "preflight.json"),
         {"mode": "micro", "avail_mb": avail0, "rss_mb": rss_mb(),
          "avail_floor_mb": AVAIL_FLOOR_MB, "rss_limit_mb": RSS_LIMIT_MB,
          "verdict": "PASS" if (avail0 is None or avail0 >= AVAIL_FLOOR_MB) else "BLOCKED"})
    dump(os.path.join(out, "red_first.json"), red_first)
    write_case_result("PASS" if verdict == "PASS" else ("FAIL" if verdict == "FAIL" else "UNDECIDABLE"),
                      reason=reason, ratio=result["ratio_b4_over_native_p99"])
    return result


def _median(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    return xs[len(xs) // 2]


# ---------------------------------------------------------------------------
# e2e (real stack: bridge prompt -> real producer -> real B4 learner process)
# ---------------------------------------------------------------------------
PROMPT_TMPL = (
    "这是端到端性能观测任务。请在【本条回复内】一次性、真实执行下列步骤，不要只输出文字：\n"
    "1) 用 write 工具创建文件 D:\\eureka_agent\\sandbox\\undo_turn_e2e\\f38_w83\\{arch}_a.txt，内容 W83_A\n"
    "2) 用 read 工具读取该文件 {arch}_a.txt\n"
    "只做上述 2 步，不要创建其它文件。"
)


def _dense_snapshot_path(out):
    from 模块14_崔判官系统.cui.f1.policy_v2 import F1PolicyV2
    path = os.path.join(out, "dense_v2_fixture.json")
    dump(path, F1PolicyV2(global_prior=(1000.0, 1e-6)).snapshot())
    return path


def _count_type(path, typ):
    try:
        return sum(1 for ln in open(path, encoding="utf-8") if ln.strip()
                   and str(json.loads(ln).get("type")) == typ)
    except Exception:  # noqa: BLE001
        return 0


def _kill_own(proc):
    try:
        if proc is not None and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)
    except Exception:  # noqa: BLE001
        pass


def run_e2e(arch, out, bridge, max_turn_s=90.0, max_total_s=110.0):
    arch = arch.lower()
    t_start = time.monotonic()
    deadline = t_start + max_total_s
    avail0 = free_mem_mb()
    # The real dependency for a turn is the DATA path (session create + prompt),
    # not /healthz: on this host /healthz can be stuck/slow while /api/session
    # still serves in ~100ms. Probe healthz briefly for the record, then gate on
    # an actual session creation (bounded).
    bridge_rtt = healthz_rtt(bridge + "/healthz")
    retry_deadline = time.monotonic() + 8.0
    tries = 0
    while bridge_rtt is None and time.monotonic() < retry_deadline:
        tries += 1
        progress("e2e_preflight_retry", arch=arch, tries=tries)
        time.sleep(2.0)
        bridge_rtt = healthz_rtt(bridge + "/healthz")

    # data-path liveness = create a real session (also the session we drive);
    # bounded retry so a flapping shared bridge is waited out, not mislabeled.
    t_live = time.perf_counter()
    st_sess, body = None, None
    sid = None
    pre_err = None
    create_deadline = time.monotonic() + 30.0
    create_tries = 0
    while sid is None and time.monotonic() < create_deadline:
        create_tries += 1
        try:
            st_sess, body = req("POST", bridge + "/api/session", {"agent": "eureka", "model": MODEL}, timeout=15)
            d = body.get("data") if isinstance(body, dict) and isinstance(body.get("data"), dict) else body
            sid = (d or {}).get("session_id") or (d or {}).get("sessionID") or (d or {}).get("id")
        except Exception as exc:  # noqa: BLE001
            pre_err = "%s: %s" % (type(exc).__name__, exc)
        if sid is None:
            progress("e2e_create_retry", arch=arch, tries=create_tries)
            time.sleep(3.0)
    liveness_ms = round((time.perf_counter() - t_live) * 1000.0, 1)
    pre = {"mode": "e2e", "arch": arch, "avail_mb": avail0,
           "bridge_healthz": bridge_rtt, "bridge_retry_tries": tries,
           "healthz_degraded": bridge_rtt is None,
           "data_path_ok": bool(sid), "create_status": st_sess, "liveness_ms": liveness_ms,
           "create_tries": create_tries, "create_error": pre_err,
           "sid": sid, "model": MODEL,
           "read_only_note": "attach shared kernel/bridge; no restart"}
    dump(os.path.join(out, "preflight.json"), pre)
    if sid is None:
        if avail0 is not None and avail0 < AVAIL_FLOOR_MB:
            reason = "avail<%d" % AVAIL_FLOOR_MB
        elif bridge_rtt is None:
            reason = "upstream_unhealthy(healthz_down+create_failed)"
        else:
            reason = "create_session_failed"
        res = {"mode": "e2e", "arch": arch, "verdict": "BLOCKED", "reason": reason,
               "preflight": pre}
        dump(os.path.join(out, "perf_detail.json"), res)
        write_case_result("BLOCKED", reason=reason)
        return res

    dense = _dense_snapshot_path(out)
    raw_path = os.path.join(out, "raw.jsonl")
    report_path = os.path.join(out, "report.json")
    stop_path = os.path.join(out, "STOP")
    data_dir = os.path.join(out, "data")
    wdir = os.path.join(REPO, "sandbox", "undo_turn_e2e", "f38_w83")
    os.makedirs(wdir, exist_ok=True)
    for f in os.listdir(wdir):
        try:
            os.remove(os.path.join(wdir, f))
        except OSError:
            pass

    env = dict(os.environ)
    env["PYTHONPATH"] = MODULES
    env.pop("EUREKA_F1_DISABLE", None)
    env.pop("EUREKA_F1_ARCH", None)
    argv_p = [sys.executable, "-m", "模块0_核适配层.u0_cui_producer",
              "--bridge-url", bridge, "--workspace", REPO,
              "--data-dir", data_dir, "--session-id", sid,
              "--baseline-prefix", "sandbox",
              "--arm", "F1-v2", "--f1-arch", arch,
              "--f1-snapshot", dense,
              "--seed", "20261201", "--timeout", "150", "--idle-timeout", "60",
              "--step-timeout", "4", "--stop-file", stop_path,
              "--report", report_path, "--capture-raw", raw_path, "--quiet"]
    proc = subprocess.Popen(argv_p, cwd=REPO, env=env,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    progress("e2e_producer", arch=arch, pid=proc.pid)

    # live learner-child sampling (b4 learner is a child of the producer)
    try:
        import psutil
        pprod = psutil.Process(proc.pid)
    except Exception:  # noqa: BLE001
        pprod = None
    child_rss_max = 0.0
    child_cpu0 = None
    child_cpu1 = None

    def _sample_children(first):
        nonlocal child_rss_max, child_cpu0, child_cpu1
        if pprod is None:
            return
        try:
            kids = pprod.children(recursive=True)
        except Exception:  # noqa: BLE001
            return
        tot_cpu = 0.0
        tot_rss = 0.0
        try:
            for k in kids:
                try:
                    ct = k.cpu_times()
                    tot_cpu += ct.user + ct.system
                    tot_rss += k.memory_info().rss
                except Exception:  # noqa: BLE001
                    pass
        except Exception:  # noqa: BLE001
            pass
        child_rss_max = max(child_rss_max, tot_rss / (1024 * 1024))
        if first:
            child_cpu0 = tot_cpu
        child_cpu1 = tot_cpu

    prompt_status = None
    t_prompt = None
    t_first_tool = None
    t_done = None
    expected_tools = 2
    try:
        time.sleep(1.5)
        _sample_children(first=True)
        t_prompt = time.monotonic()
        st2, _ = req("POST", bridge + "/api/session/" + quote(sid, safe="") + "/prompt",
                     {"prompt": {"text": PROMPT_TMPL.format(arch=arch)}, "agent": "eureka"}, timeout=30)
        prompt_status = st2
        while time.monotonic() < deadline and (time.monotonic() - t_prompt) < max_turn_s:
            tools = _count_type(raw_path, "tool.result")
            if tools >= 1 and t_first_tool is None:
                t_first_tool = time.monotonic()
            _sample_children(first=False)
            progress("e2e_wait", arch=arch, tools=tools)
            if tools >= expected_tools:
                time.sleep(1.5)  # grace for the producer to publish
                t_done = time.monotonic()
                _sample_children(first=False)
                break
            time.sleep(1.0)
        if t_done is None:
            t_done = time.monotonic()
    finally:
        try:
            open(stop_path, "w").close()
        except OSError:
            pass
        try:
            proc.wait(timeout=45)
        except subprocess.TimeoutExpired:
            _kill_own(proc)

    turn_latency = None if t_prompt is None else round(t_done - t_prompt, 3)
    first_tool_latency = None if (t_prompt is None or t_first_tool is None) else round(t_first_tool - t_prompt, 3)
    learner_cpu_s = None if (child_cpu0 is None or child_cpu1 is None) else round(child_cpu1 - child_cpu0, 4)
    learner_cpu_pct = None if (learner_cpu_s is None or not turn_latency) else round(100.0 * learner_cpu_s / turn_latency, 1)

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
    arm_state = report.get("f1_arm_state") or {}
    f1_learner = report.get("f1_learner") or {}
    tool_results = _count_type(raw_path, "tool.result")

    result = {
        "mode": "e2e", "arch": arch, "sid": sid,
        "preflight": pre,
        "create_session_status": st_sess,
        "prompt_status": prompt_status,
        "tool_results_seen": tool_results,
        "end_to_end_turn_latency_s": turn_latency,
        "first_tool_latency_s": first_tool_latency,
        "decisions": len(decisions),
        "decision_arm_ids": sorted({d.get("arm_id") for d in decisions if d.get("arm_id")}),
        "step_points": len(step_points),
        "arm_state": {"arm": arm_state.get("arm"), "f1_arch": arm_state.get("f1_arch")},
        "f1_learner": {k: f1_learner.get(k) for k in
                       ("form", "spawn_count", "published", "snapshot_version",
                        "heartbeat", "errors", "dropped", "observed") if k in f1_learner},
        # b4 learner process is a distinct child; b3 learner is a thread; inline has none
        "learner_child_rss_mb_max": round(child_rss_max, 1),
        "learner_child_cpu_s": learner_cpu_s,
        "learner_child_cpu_pct": learner_cpu_pct,
        "learner_cpu_note": ("process-child" if arch == "b4" else
                             ("thread-in-producer" if arch == "b3" else "none/inline")),
        "resource": {"avail_mb_before": avail0, "avail_mb_after": free_mem_mb()},
        "elapsed_s": round(time.monotonic() - t_start, 2),
    }
    ok = bool(prompt_status == 200 and tool_results >= 1 and len(decisions) > 0
              and turn_latency is not None)
    if arch == "b4":
        ok = ok and bool(f1_learner.get("published")) and int(f1_learner.get("errors", 1)) == 0
        ok = ok and len(step_points) > 0
    result["verdict"] = "PASS" if ok else ("BLOCKED" if prompt_status is None else "FAIL")
    result["reason"] = ("ok arch=%s turn=%.2fs decisions=%d" % (arch, turn_latency or -1, len(decisions))
                        if ok else "see fields")
    dump(os.path.join(out, "perf_detail.json"), result)
    write_case_result(result["verdict"], reason=result["reason"], arch=arch)
    return result


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["micro", "e2e"], required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--n", type=int, default=20000)
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--arch", default="b4")
    ap.add_argument("--bridge", default="http://127.0.0.1:8770")
    ap.add_argument("--max-turn-s", type=float, default=90.0)
    ap.add_argument("--max-total-s", type=float, default=110.0)
    ap.add_argument("--quick", action="store_true")
    a = ap.parse_args(argv)
    out = os.path.abspath(a.out)
    os.makedirs(out, exist_ok=True)
    if a.quick:
        a.n = min(a.n, 8000)
    progress("start", mode=a.mode)
    if a.mode == "micro":
        res = run_micro(a.n, a.rounds, out)
    else:
        res = run_e2e(a.arch, out, a.bridge, a.max_turn_s, a.max_total_s)
    print("VERDICT", res.get("verdict"), "::", res.get("reason"), flush=True)
    dump(os.path.join(out, "selfcheck.json"), {"mode": a.mode, "verdict": res.get("verdict")})
    return 0 if res.get("verdict") == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

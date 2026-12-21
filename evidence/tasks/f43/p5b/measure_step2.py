"""f43 P5b 分段测量批跑：Step2 (click->eureka_ready) 与端到端 (launcher->eureka_ready)。

每样本独立 e2e_run.py 子进程（fresh userData + self-iteration → 干净 home 启动），
串行（单栈，避免资源/端口冲突）；失败单列、不混均值；代码级 deadline 由 e2e_run 内部保证。
"""
from __future__ import annotations
import argparse
import json
import os
import statistics
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
P5B = os.path.join(ROOT, "test_reports", "f43", "p5b")
E2E = os.path.join(P5B, "e2e_run.py")
PY = sys.executable
NO_WINDOW = 0x08000000


def avail_mb():
    import ctypes

    class M(ctypes.Structure):
        _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]

    m = M(); m.dwLength = ctypes.sizeof(M)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / (1024 * 1024)


def pct(xs, p):
    if not xs:
        return None
    if len(xs) == 1:
        return xs[0]
    xs = sorted(xs)
    k = (len(xs) - 1) * (p / 100.0)
    f = int(k)
    c = min(f + 1, len(xs) - 1)
    return xs[f] + (xs[c] - xs[f]) * (k - f)


def boot_ci(xs, stat=statistics.median, iters=2000, seed=43):
    import random
    if len(xs) < 2:
        return [None, None]
    rng = random.Random(seed)
    vals = []
    n = len(xs)
    for _ in range(iters):
        s = [xs[rng.randrange(n)] for _ in range(n)]
        vals.append(stat(s))
    vals.sort()
    return [vals[int(0.025 * iters)], vals[int(0.975 * iters) - 1]]


def summarize(name, xs):
    if not xs:
        return {"name": name, "n": 0}
    return {
        "name": name, "n": len(xs),
        "p50": round(pct(xs, 50), 1), "p95": round(pct(xs, 95), 1),
        "mean": round(statistics.mean(xs), 1), "std": round(statistics.pstdev(xs), 1),
        "ci95_median": [round(v, 1) if v is not None else None for v in boot_ci(xs)],
        "min": round(min(xs), 1), "max": round(max(xs), 1),
    }


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=9)
    ap.add_argument("--start-index", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(P5B, "STEP2_STATS.json"))
    ap.add_argument("--ready-timeout", type=float, default=90.0)
    args = ap.parse_args(argv[1:])

    samples = []
    failures = []
    t_batch = time.time()
    for i in range(args.start_index, args.start_index + args.n):
        if avail_mb() < 6144:
            failures.append({"index": i, "status": "BLOCKED", "reason": f"avail<6144 ({round(avail_mb(),0)}MB)"})
            break
        tag = f"p5b-m{i}"
        run_dir = os.path.join(P5B, "runs", tag)
        started = time.time()
        try:
            proc = subprocess.run([PY, E2E, "--offset", "0", "--tag", tag, "--run-dir", run_dir,
                                   "--ready-timeout", str(args.ready_timeout)],
                                  cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                                  text=True, encoding="utf-8", errors="replace",
                                  timeout=220, creationflags=NO_WINDOW)
        except subprocess.TimeoutExpired:
            failures.append({"index": i, "tag": tag, "status": "FAIL", "reason": "sample timeout(220s)"})
            continue
        try:
            r = json.load(open(os.path.join(run_dir, "result.json"), encoding="utf-8"))
        except Exception as exc:
            failures.append({"index": i, "tag": tag, "status": "FAIL", "reason": f"no result.json: {exc}"})
            continue
        rec = {"index": i, "tag": tag, "status": r.get("status"),
               "step2_ms": r.get("step2_click_to_ready_ms"),
               "e2e_ms": r.get("e2e_launch_to_ready_ms"),
               "start_dev_s": r.get("start_dev_elapsed_s"),
               "event_count": r.get("event_count"), "seq_contiguous": r.get("seq_contiguous"),
               "reason": r.get("reason"), "wall_s": round(time.time() - started, 1)}
        samples.append(rec)
        if r.get("status") != "PASS":
            failures.append({"index": i, "tag": tag, "status": r.get("status"), "reason": r.get("reason")})
        print(json.dumps(rec, ensure_ascii=False), flush=True)

    step2 = [s["step2_ms"] for s in samples if s["status"] == "PASS" and isinstance(s.get("step2_ms"), int)]
    e2e = [s["e2e_ms"] for s in samples if s["status"] == "PASS" and isinstance(s.get("e2e_ms"), int)]
    summary = {
        "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "batch_wall_s": round(time.time() - t_batch, 1),
        "n_requested": args.n, "n_pass": len(step2),
        "step2_click_to_ready": summarize("step2_click_to_ready", step2),
        "e2e_launcher_to_ready": summarize("e2e_launcher_to_ready", e2e),
        "samples": samples,
        "failures": failures,
        "note": "Step1/prewarm 沿用 P5 数据，不在此测；仅 Step2/端到端。失败单列，不混均值。",
    }
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(summary, fh, ensure_ascii=False, indent=2)
    print(json.dumps({k: summary[k] for k in ("n_pass", "step2_click_to_ready", "e2e_launcher_to_ready", "failures")}, ensure_ascii=False))
    return 0 if len(step2) >= 1 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

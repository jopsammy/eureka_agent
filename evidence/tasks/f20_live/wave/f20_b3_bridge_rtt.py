# -*- coding: utf-8 -*-
"""F20 刺探B · ③ interrupt 桥内占比：桥路径内在 RTT 实测（只读、非破坏）。

目的：把 ③ interrupt（t_sc → 核 cancel）的「桥内」成分从「核内 abort 处理」中分离。
方法（全部非破坏，不改产品/桥）：
  A) 经桥 GET /api/session/status            —— confirm/预检腿同端点的桥往返（N 次）
  B) 经桥 POST /api/session/<bogus>/interrupt —— interrupt 端点的桥往返（A 的 kernel abort 无副作用路径；N 次）
  C) 直连核 GET /session/status              —— 核端 HTTP 底噪（对照，N 次）
  D) 直连核 POST /session/<bogus>/abort      —— 核端 abort 底噪（对照，N 次）
并快照 /healthz bridgeCounters 前后差（accepted/rejected/queueDepth/workerBusy）。

判读：桥 RTT ≈ 桥收→转发核→核回 的 client 侧观测；若其 << ③ 总时长，则 ③ 主体在核内 abort 处理（
被中断会话真实收尾）而非桥。bogus id 只走 bridge→kernel 一次 HTTP 调用，不触及真实会话（安全）。

纪律：不新增产品/桥代码；单次 ≤5min；收尾即清（无 spawn）。红先证见 f20_b3_redfirst.py。
用法: python -X utf8 f20_b3_bridge_rtt.py
"""
from __future__ import annotations

import json
import os
import statistics as st
import sys
import time
import urllib.error
import urllib.request

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))

BRG = "http://127.0.0.1:8770"
KRN = "http://127.0.0.1:4096"
BOGUS = "ses_00000000ffffB3B0GUS00000000"  # 形态合法、必不存在


def timed(method, url, body=None, timeout=20):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    t0 = time.perf_counter()
    try:
        r = urllib.request.urlopen(req, timeout=timeout)
        r.read()
        return (time.perf_counter() - t0) * 1000.0, r.status
    except urllib.error.HTTPError as e:
        try:
            e.read()
        except Exception:  # noqa: BLE001
            pass
        return (time.perf_counter() - t0) * 1000.0, e.code
    except Exception as e:  # noqa: BLE001
        return (time.perf_counter() - t0) * 1000.0, f"ERR:{type(e).__name__}"


def healthz_counters():
    try:
        with urllib.request.urlopen(f"{BRG}/healthz", timeout=8) as r:
            j = json.loads(r.read().decode())
        return (j.get("data") or {}).get("bridgeCounters") or {}
    except Exception as e:  # noqa: BLE001
        return {"_err": str(e)[:120]}


def run_batch(name, method, url, n):
    # 预热 3（消冷启动；本地连接池/线程池首跳）
    for _ in range(3):
        timed(method, url)
    xs, codes = [], []
    t0 = time.perf_counter()
    for _ in range(n):
        dt, code = timed(method, url)
        xs.append(round(dt, 2))
        codes.append(code)
    wall = (time.perf_counter() - t0) * 1000.0
    xs_sorted = sorted(xs)
    return {
        "name": name, "method": method, "url": url, "n": n,
        "median_ms": round(st.median(xs), 2),
        "p90_ms": round(xs_sorted[int(0.9 * (len(xs_sorted) - 1))], 2),
        "min_ms": round(min(xs), 2), "max_ms": round(max(xs), 2),
        "mean_ms": round(sum(xs) / len(xs), 2),
        "codes": sorted(set(str(c) for c in codes)),
        "rtts_ms": xs,
    }


def main():
    out = {"started": time.strftime("%Y-%m-%d %H:%M:%S"), "bogus": BOGUS, "batches": []}
    c0 = healthz_counters()
    out["counters_before"] = c0
    print("[counters] before:", json.dumps(c0, ensure_ascii=False))

    N = 30
    out["batches"].append(run_batch("bridge_status", "GET", f"{BRG}/api/session/status", N))
    out["batches"].append(run_batch("bridge_bogus_interrupt", "POST",
                                    f"{BRG}/api/session/{BOGUS}/interrupt", N))
    out["batches"].append(run_batch("kernel_status_direct", "GET", f"{KRN}/session/status", N))
    out["batches"].append(run_batch("kernel_bogus_abort_direct", "POST",
                                    f"{KRN}/session/{BOGUS}/abort", N))

    c1 = healthz_counters()
    out["counters_after"] = c1
    out["counters_delta"] = {k: (c1.get(k, 0) - c0.get(k, 0))
                             for k in ("accepted", "rejected", "queueDepth", "queueDepthMax")}
    out["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")

    print("\n=== bridge-path RTT (client-side, warm) ===")
    for b in out["batches"]:
        print(f"  {b['name']:28} median={b['median_ms']:8.2f}ms p90={b['p90_ms']:8.2f}ms "
              f"min={b['min_ms']:6.2f} max={b['max_ms']:8.2f} codes={b['codes']}")
    print("[counters] after:", json.dumps(c1, ensure_ascii=False))
    print("[counters] delta:", json.dumps(out["counters_delta"], ensure_ascii=False))

    p = os.path.join(HERE, "f20_b3_bridge_rtt_out.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print("\n[saved]", p)


if __name__ == "__main__":
    main()

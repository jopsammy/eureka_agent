# -*- coding: utf-8 -*-
"""D-B6-F busy 端点中途观测：桥接直驱 15s 回合期间核真相端点的电平。

观测面（四面）：桥接 /api/session/status（新端点）/ 核直连 /session/status（原始真相）/
回合终态（wait_done）/ 回合前后 idle 对照。证据 → evidence/B6/d_b6ef_fix/busy_endpoint_obs.json
"""
import json
import sys
import time

sys.path.insert(0, r"d:\eureka_agent")
import urllib.request

from test_reports.f13_b3_lib import now_ms, wait_done
from test_reports.f13_b4b_lib import active_eureka_session
from test_reports.f13_b5c_lib import fire_prompt_async
from test_reports.f13_b6_lib import save

SH = "d:/eureka_agent/sandbox/b6_case45_run.sh"
PROMPT = f"用 bash 工具运行命令：bash {SH} ，等待它运行结束后，回复 DONE-B6EF-BUSYOBS"


def _get(url, timeout=3):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return json.loads(r.read().decode("utf-8"))
    except Exception as e:  # noqa: BLE001 —— 观测面失败记录原样
        return {"err": f"{type(e).__name__}: {e}"}


def main():
    sid = active_eureka_session()
    rec = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "sid": sid}
    rec["pre_round"] = {
        "bridge": _get("http://127.0.0.1:8770/api/session/status"),
        "kernel": _get("http://127.0.0.1:4096/session/status"),
    }
    t0 = now_ms()
    rec["fire"] = fire_prompt_async(sid, PROMPT)
    samples = []
    deadline = time.time() + 40
    saw_busy = False
    while time.time() < deadline:
        b = _get("http://127.0.0.1:8770/api/session/status")
        k = _get("http://127.0.0.1:4096/session/status")
        busy_hit = sid in (b.get("data") or []) if isinstance(b, dict) else False
        samples.append({
            "t": round(time.time() % 100000, 1),
            "bridge_busy_ids": b.get("data") if isinstance(b, dict) else b,
            "kernel_busy_ids": sorted([s for s, v in (k or {}).items()
                                       if isinstance(v, dict) and v.get("type") != "idle"])
            if isinstance(k, dict) else k,
            "sid_busy_in_bridge": busy_hit,
        })
        if busy_hit:
            saw_busy = True
            # 采到忙碌电平后继续采几拍（终态翻转观察）
            for _ in range(3):
                time.sleep(2)
                b2 = _get("http://127.0.0.1:8770/api/session/status")
                samples.append({"t": round(time.time() % 100000, 1),
                                "bridge_busy_ids": b2.get("data") if isinstance(b2, dict) else b2,
                                "sid_busy_in_bridge": sid in (b2.get("data") or [])
                                if isinstance(b2, dict) else False})
            break
        time.sleep(1)
    rec["samples"] = samples
    rec["saw_busy_electron_level"] = saw_busy
    msgs, done, _ = wait_done(sid, t0, timeout=180)
    rec["round_done"] = done
    rec["post_round"] = _get("http://127.0.0.1:8770/api/session/status")
    rec["verdict"] = "busy电平在场且回合终态后回落" if (saw_busy and done
                      and (rec["post_round"].get("data") == [])) else "观测未闭合"
    path = save("d_b6ef_fix/busy_endpoint_obs.json", rec)
    print(json.dumps({k: rec[k] for k in ("sid", "saw_busy_electron_level", "round_done",
                                          "post_round", "verdict")}, ensure_ascii=False, indent=1))
    print("samples:", json.dumps(samples[:8], ensure_ascii=False))
    print("saved:", path)


if __name__ == "__main__":
    main()

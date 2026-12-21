import sys, os, json, time, threading, urllib.request, math, datetime

sys.stdout.reconfigure(encoding="utf-8")
# reuse proven low-level helpers (CDP connect, textarea, enter, recorder, run_turn)
AFTER = r"D:\eureka_agent\test_reports\perf_resp_20261130\wave4\gui\after"
sys.path.insert(0, AFTER)
sys.path.insert(0, r"D:\eureka_agent\test_reports\perf_resp_20261130\wave3\gui")
import _after_measure as M  # noqa
from _cdp import CDP  # noqa

OUT = os.path.dirname(os.path.abspath(__file__))
CDP_PORT = 9333
BRIDGE = "http://127.0.0.1:8770"
KERNEL = "http://127.0.0.1:23336"
KLOG = r"D:\eureka_agent\test_reports\logs\prokaryon_kernel_dev-default.log"

PROMPTS = [
    "用一个日常生活的比喻说明为什么需要独立的裁判，两句话。",
    "为什么长任务需要检查点？一句话回答。",
    "举例说明提示词规则和物理闸门的区别，两三句。",
]


def avail_mb():
    import ctypes
    class MS(ctypes.Structure):
        _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                    ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                    ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                    ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                    ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]
    m = MS(); m.dwLength = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys // 1024 // 1024


def get(url, timeout=6):
    try:
        r = urllib.request.urlopen(url, timeout=timeout)
        return {"ok": True, "status": r.status, "body": r.read(2000).decode("utf-8", "replace")}
    except Exception as e:
        return {"ok": False, "err": repr(e)[:200]}


class SSETap(threading.Thread):
    """旁路只读：抓桥 /api/event 帧类型，判断 reasoning 是 session.next.* 还是 part.reasoning.*。"""
    def __init__(self, seconds=90):
        super().__init__(daemon=True)
        self.seconds = seconds
        self.stop_flag = False
        self.type_counts = {}
        self.reason_samples = []
        self.reasoning_delta_count = 0

    def run(self):
        try:
            req = urllib.request.Request(BRIDGE + "/api/event", headers={
                "Accept": "text/event-stream", "Cache-Control": "no-cache"})
            resp = urllib.request.urlopen(req, timeout=10)
            end = time.time() + self.seconds
            buf = b""
            while time.time() < end and not self.stop_flag:
                line = resp.readline()
                if not line:
                    break
                line = line.strip()
                if not line.startswith(b"data:"):
                    continue
                try:
                    o = json.loads(line[5:].strip())
                except Exception:
                    continue
                t = o.get("type", "")
                self.type_counts[t] = self.type_counts.get(t, 0) + 1
                if t.startswith("session.next.reasoning") or t.startswith("part.reasoning"):
                    self.reasoning_delta_count += 1
                    if len(self.reason_samples) < 6:
                        self.reason_samples.append({"type": t, "data_keys": sorted((o.get("data") or {}).keys()),
                                                    "has_text": "text" in (o.get("data") or {}),
                                                    "has_delta": "delta" in (o.get("data") or {}),
                                                    "has_part_id": "part_id" in (o.get("data") or {}),
                                                    "has_partID": "partID" in (o.get("data") or {})})
        except Exception as e:
            self.type_counts["__tap_err__"] = str(e)[:120]


def pct(vals, q):
    v = sorted(vals)
    if not v:
        return None
    if len(v) == 1:
        return v[0]
    k = (len(v) - 1) * q; f = math.floor(k); c = math.ceil(k)
    return round(v[f] + (v[c] - v[f]) * (k - f), 1) if f != c else round(v[int(k)], 1)


def summ(vals):
    vals = [float(x) for x in vals if isinstance(x, (int, float))]
    if not vals:
        return {"n": 0, "p50": None, "p95": None, "min": None, "max": None}
    return {"n": len(vals), "p50": pct(vals, .5), "p95": pct(vals, .95),
            "min": round(min(vals), 1), "max": round(max(vals), 1)}


def cherry_of(sid):
    return (sid or "").replace("session-item-", "")


def main():
    t_start = time.time()
    deadline = t_start + 280
    ev = {"meta": {"started_at": datetime.datetime.now().isoformat(timespec="seconds"),
                   "cdp_port": CDP_PORT, "bridge": BRIDGE, "kernel": KERNEL},
          "cold": [], "warm": [], "probes": {}, "tap": None, "klog": {}}
    ev["meta"]["avail_mb_start"] = avail_mb()
    try:
        ev["klog"]["size_start"] = os.path.getsize(KLOG)
    except Exception:
        ev["klog"]["size_start"] = None

    tap = SSETap(seconds=180)
    tap.start()

    c = M.connect_agents()
    rec = M.install(c)
    ev["meta"]["recorder"] = rec
    ev["meta"]["preflight"] = M.preflight(c)

    # ---- cold: 3 fresh sessions ----
    for i in range(3):
        if time.time() > deadline:
            break
        ns = M.new_session(c)
        if not ns.get("switched"):
            ev["cold"].append({"tag": f"cold_{i+1}", "setup_fail": ns})
            continue
        cherry = cherry_of(ns.get("sid_after"))
        t = M.run_turn(c, PROMPTS[i % len(PROMPTS)], i, 45.0, f"cold_{i+1}", cherry,
                       max_no_output=30.0)
        t["new_session"] = ns
        ev["cold"].append(t)
        print(json.dumps({"phase": "cold", "tag": t["tag"], "ok": t.get("success"),
                          "first_answer": t.get("first_answer_ms"), "first_think": t.get("first_think_ms"),
                          "fail": t.get("fail_reason")}, ensure_ascii=False), flush=True)

    # ---- warm: 1 fresh session, 3 consecutive turns ----
    warm_ns = {"switched": False}
    if time.time() < deadline:
        warm_ns = M.new_session(c)
    warm_cherry = cherry_of(warm_ns.get("sid_after"))
    warm_kid = None
    seen = set()
    for i in range(3):
        if time.time() > deadline or not warm_ns.get("switched"):
            break
        t = M.run_turn(c, PROMPTS[(i) % len(PROMPTS)], i, 45.0, f"warm_{i+1}", warm_cherry,
                       max_no_output=30.0, seen_tails=seen)
        if t.get("answer_tail_full"):
            seen.add(t["answer_tail_full"])
        seg = t.get("segments") or {}
        tr = seg.get("trace") or {}
        if tr.get("kernelSessionId"):
            warm_kid = tr["kernelSessionId"]
        t["new_session"] = warm_ns if i == 0 else None
        ev["warm"].append(t)
        print(json.dumps({"phase": "warm", "tag": t["tag"], "ok": t.get("success"),
                          "first_answer": t.get("first_answer_ms"), "first_think": t.get("first_think_ms"),
                          "fail": t.get("fail_reason"), "send_registered": t.get("send_registered"),
                          "error_hits": t.get("error_hits")}, ensure_ascii=False), flush=True)

    ev["meta"]["warm_kernel_sid"] = warm_kid
    ev["meta"]["warm_cherry_sid"] = warm_cherry

    # ---- live probes: bridge <-> kernel connectivity ----
    ev["probes"]["bridge_healthz"] = get(BRIDGE + "/healthz")
    ev["probes"]["kernel_session_list"] = get(KERNEL + "/session?limit=3")
    ev["probes"]["kernel_status"] = get(KERNEL + "/session/status")
    ev["probes"]["bridge_status"] = get(BRIDGE + "/api/session/status")
    if warm_kid:
        ev["probes"]["bridge_msg_warm"] = get(BRIDGE + f"/api/session/{warm_kid}/message")
        ev["probes"]["kernel_msg_warm"] = get(KERNEL + f"/session/{warm_kid}/message")
        ev["probes"]["bridge_state_warm"] = get(BRIDGE + f"/api/session/{warm_kid}/state")

    # ---- kernel log new region: ConnectionReset / OverflowError during window ----
    try:
        size_end = os.path.getsize(KLOG)
        start = ev["klog"]["size_start"] or 0
        with open(KLOG, "rb") as f:
            f.seek(start)
            raw = f.read(max(0, size_end - start))
        txt = raw.decode("utf-8", "replace")
        ev["klog"]["size_end"] = size_end
        ev["klog"]["new_bytes"] = size_end - start
        ev["klog"]["connection_reset"] = txt.count("ConnectionResetError")
        ev["klog"]["overflow"] = txt.count("OverflowError")
        ev["klog"]["tail_new"] = txt[-1500:]
    except Exception as e:
        ev["klog"]["err"] = str(e)[:160]

    tap.stop_flag = True
    try:
        tap.join(timeout=3)
    except Exception:
        pass
    ev["tap"] = {"type_counts": tap.type_counts,
                 "reasoning_frame_total": tap.reasoning_delta_count,
                 "reason_samples": tap.reason_samples}

    cold_ok = [t for t in ev["cold"] if t.get("success")]
    warm_ok = [t for t in ev["warm"] if t.get("success")]
    ev["summary"] = {
        "cold": {"n_attempt": len(ev["cold"]), "n_ok": len(cold_ok),
                 "first_answer": summ([t.get("first_answer_ms") for t in cold_ok]),
                 "first_think": summ([t.get("first_think_ms") for t in cold_ok]),
                 "incremental_ok": sum(1 for t in cold_ok if t.get("incremental"))},
        "warm": {"n_attempt": len(ev["warm"]), "n_ok": len(warm_ok),
                 "first_answer": summ([t.get("first_answer_ms") for t in warm_ok]),
                 "first_think": summ([t.get("first_think_ms") for t in warm_ok]),
                 "fails": [{"tag": t["tag"], "fail": t.get("fail_reason"),
                            "send_registered": t.get("send_registered"),
                            "local_echo": t.get("local_echo_ms"),
                            "error_hits": t.get("error_hits"),
                            "last_tail": (t.get("last_asst_tail") or "")[-80:]} for t in ev["warm"] if not t.get("success")]},
        "avail_mb_end": avail_mb(),
        "elapsed_s": round(time.time() - t_start, 1),
    }
    json.dump(ev, open(os.path.join(OUT, "evidence.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(json.dumps(ev["summary"], ensure_ascii=False, indent=1), flush=True)
    print("TAP", json.dumps(ev["tap"], ensure_ascii=False), flush=True)
    c.close()


if __name__ == "__main__":
    main()

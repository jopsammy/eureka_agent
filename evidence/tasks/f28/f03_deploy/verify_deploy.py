"""F03-DEPLOY post-deploy verification probe (READ-ONLY except one temp session best-effort).

Runs under F40 adapter. Verifies the shared bridge 8770 now serves the current head
(W4-M2 + F05-D10) and that shared surfaces are intact:
  - healthz 200 + kernelChannel up (warms channel via a routed read if needed)
  - capability semantics 200 / 12 / 1.0.0 / 1.1.0
  - Q3 error semantics payload (revert, body {}) has code/category/retryable/message/internal
  - Q6 migration idempotent: active legacy compact == 0 ; migrate() == [] ; raw lines unchanged
  - Q6 live (best-effort): create temp session -> summarize -> look for content-v2 ledger key -> delete
  - madoka eureka (enabled=true/phase=eureka); Q3 not 503 (gate passes)
  - multi-UI: 3 concurrent SSE attaches to /api/event get HTTP 200
  - kernel routing via f36 lease (kernel_instance.json state=ready, actualPort=4096)
  - shared kernel 4096 owner unchanged (single listener in 4096..4115)
  - 23333 absent
  - static head markers (W4-M2 + F05-D10)
Exit 0 = all core checks PASS (best-effort Q6-live may be UNDECIDABLE but reported).
"""
import os, sys, json, time, threading, importlib, urllib.request, urllib.error

PROJ = r"d:\eureka_agent"
MOD0 = os.path.join(PROJ, "modules", "\u6a21\u57570_\u6838\u9002\u914d\u5c42")
OUT = os.path.join(PROJ, "test_reports", "f28", "f03_deploy")
VDIR = os.path.join(OUT, "verify")
os.makedirs(VDIR, exist_ok=True)
LEASE = os.path.join(MOD0, "data", "logs", "kernel_instance.json")
MADOKA = os.path.join(PROJ, "modules", "\u6a21\u57573_\u63a7\u5236\u9762\u95f8\u95e8", "data", "logs", "madoka_state.json")
BRIDGE = os.path.join(MOD0, "u0_http_bridge.py")
GOVC = os.path.join(MOD0, "u0_governance_consumer.py")


def prog(msg):
    print("PROGRESS " + json.dumps({"t": time.strftime("%H:%M:%S"), "msg": msg}, ensure_ascii=False))
    sys.stdout.flush()


def http(method, url, body=None, timeout=10):
    data = None
    headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            raw = r.read().decode("utf-8", "replace")
            try:
                return {"status": r.status, "json": json.loads(raw), "raw": raw}
            except Exception:
                return {"status": r.status, "json": None, "raw": raw}
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", "replace")
        try:
            j = json.loads(raw)
        except Exception:
            j = None
        return {"status": e.code, "json": j, "raw": raw}
    except Exception as e:
        return {"status": None, "json": None, "raw": "", "error": repr(e)}


def listeners():
    out = {}
    try:
        import psutil
        for c in psutil.net_connections(kind="tcp"):
            if c.status in ("LISTEN", "LISTENING") and c.laddr:
                out.setdefault(c.laddr.port, []).append(c.pid)
    except Exception:
        pass
    return out


def read_json(p):
    try:
        with open(p, encoding="utf-8") as f:
            return json.load(f)
    except Exception as e:
        return {"error": repr(e)}


def sse_attach(timeout=5.0):
    """Open one SSE attach to /api/event; return status (or None)."""
    import http.client
    try:
        conn = http.client.HTTPConnection("127.0.0.1", 8770, timeout=timeout)
        conn.request("GET", "/api/event", headers={"Accept": "text/event-stream"})
        resp = conn.getresponse()
        status = resp.status
        # best-effort read a small chunk (may be heartbeat); do not hang
        try:
            sock = conn.sock
            if sock is not None:
                sock.settimeout(2.0)
            resp.read(32)
        except Exception:
            pass
        try:
            conn.close()
        except Exception:
            pass
        return status
    except Exception as e:
        return None


def main():
    res = {"started_at": time.strftime("%Y-%m-%dT%H:%M:%S"), "checks": {}}
    core_fail = []

    def check(name, ok, detail, core=True):
        res["checks"][name] = {"ok": bool(ok), "detail": detail}
        prog(name + "=" + ("PASS" if ok else ("FAIL" if core else "UNDECIDABLE")))
        if core and not ok:
            core_fail.append(name)

    # 1 healthz + warm channel
    h = http("GET", "http://127.0.0.1:8770/healthz")
    hd = (h.get("json") or {}).get("data") or {}
    if h.get("status") == 200 and hd.get("kernelChannel") != "up":
        prog("warming kernel channel via GET /api/session/status")
        http("GET", "http://127.0.0.1:8770/api/session/status", timeout=10)
        time.sleep(0.3)
        h = http("GET", "http://127.0.0.1:8770/healthz")
        hd = (h.get("json") or {}).get("data") or {}
    bridge_pid = hd.get("pid")
    check("healthz_200", h.get("status") == 200, {"status": h.get("status")})
    check("kernelChannel_up", hd.get("kernelChannel") == "up",
          {"kernelChannel": hd.get("kernelChannel"), "kernelBaseUrl": hd.get("kernelBaseUrl"),
           "checkedAtMs": hd.get("kernelCheckedAtMs")})
    check("bridge_pid_matches_listener", listeners().get(8770) == [bridge_pid],
          {"healthz_pid": bridge_pid, "8770_owners": listeners().get(8770)})

    # 2 semantics
    s = http("GET", "http://127.0.0.1:8770/api/capability/semantics")
    sd = (s.get("json") or {}).get("data") or {}
    check("semantics_200_12", s.get("status") == 200 and sd.get("count") == 12,
          {"status": s.get("status"), "count": sd.get("count"),
           "schemaVersion": sd.get("schemaVersion"), "semanticVersion": sd.get("semanticVersion")})
    check("semantics_versions", sd.get("schemaVersion") == "1.0.0" and sd.get("semanticVersion") == "1.1.0",
          {"schemaVersion": sd.get("schemaVersion"), "semanticVersion": sd.get("semanticVersion")})

    # 3 Q3
    q3 = http("POST", "http://127.0.0.1:8770/api/session/ses_deadbeefdeadbeefdeadbeef00/revert", body={})
    err = (q3.get("json") or {}).get("error") or {}
    need = {"code", "category", "retryable", "message", "internal"}
    have = set(err.keys())
    check("q3_semantic_payload", need.issubset(have),
          {"status": q3.get("status"), "error_keys": sorted(have)})
    check("q3_not_503_madoka_gate_pass", q3.get("status") != 503, {"status": q3.get("status")})

    # 4 Q6 migration idempotent (module-level, same file the bridge loaded)
    sys.path.insert(0, os.path.join(PROJ, "modules"))
    q6 = {}
    try:
        led = importlib.import_module("\u6a21\u57570_\u6838\u9002\u914d\u5c42.u0_capability_ledger")
        led.reset_cache()
        rows = led.active_rows()
        active_legacy = [k for k in rows if k.startswith("cap.compact") and led.is_legacy_compact_key(k)]
        path = led.ledger_path()
        raw_before = len(open(path, encoding="utf-8").read().splitlines()) if os.path.isfile(path) else 0
        mig1 = led.migrate_legacy_compact_keys()
        mig2 = led.migrate_legacy_compact_keys()
        raw_after = len(open(path, encoding="utf-8").read().splitlines()) if os.path.isfile(path) else 0
        q6 = {"active_legacy": len(active_legacy), "mig1": mig1, "mig2": mig2,
              "raw_before": raw_before, "raw_after": raw_after, "ledger_path": path}
    except Exception as e:
        q6 = {"error": repr(e)}
    res["q6_module"] = q6
    check("q6_active_legacy_zero", q6.get("active_legacy") == 0, q6)
    check("q6_migration_idempotent", q6.get("mig1") == [] and q6.get("mig2") == [],
          {"mig1": q6.get("mig1"), "mig2": q6.get("mig2")})
    check("q6_no_ledger_growth", q6.get("raw_before") == q6.get("raw_after"),
          {"raw_before": q6.get("raw_before"), "raw_after": q6.get("raw_after")})

    # 4b Q6 live best-effort: temp session -> summarize -> v2 key -> delete
    q6live = {"attempted": True}
    try:
        cr = http("POST", "http://127.0.0.1:8770/api/session", body={})
        crd = (cr.get("json") or {}).get("data") or {}
        sid = crd.get("id") or crd.get("sessionID") or crd.get("session_id")
        q6live["create_status"] = cr.get("status")
        q6live["session_id"] = sid
        if sid:
            sm = http("POST", "http://127.0.0.1:8770/api/session/%s/summarize" % sid, body={})
            q6live["summarize_status"] = sm.get("status")
            q6live["summarize_body"] = sm.get("json")
            time.sleep(0.3)
            try:
                led.reset_cache()
                rows2 = led.active_rows()
                v2 = [k for k in rows2 if k.startswith("cap.compact") and "content-v2" in k]
                q6live["v2_keys"] = v2
            except Exception as e:
                q6live["v2_keys_error"] = repr(e)
            http("DELETE", "http://127.0.0.1:8770/api/session/%s" % sid)
            q6live["deleted"] = True
    except Exception as e:
        q6live["error"] = repr(e)
    res["q6_live"] = q6live
    # Q6 live is best-effort: PASS if v2 key observed; else UNDECIDABLE (not core fail)
    if q6live.get("v2_keys"):
        check("q6_live_v2_key", True, {"v2_keys": q6live["v2_keys"]})
    else:
        res["checks"]["q6_live_v2_key"] = {"ok": None, "detail": q6live,
                                           "note": "UNDECIDABLE (best-effort empty-session summarize)"}
        prog("q6_live_v2_key=UNDECIDABLE")

    # 5 madoka eureka
    mad = read_json(MADOKA)
    check("madoka_eureka", mad.get("enabled") is True and mad.get("phase") == "eureka",
          {"enabled": mad.get("enabled"), "phase": mad.get("phase"), "revision": mad.get("revision")})

    # 6 multi-UI SSE attach
    before = http("GET", "http://127.0.0.1:8770/healthz")
    acc_before = ((before.get("json") or {}).get("data") or {}).get("bridgeCounters", {}).get("accepted")
    statuses = []
    threads = []
    lock = threading.Lock()

    def worker():
        st = sse_attach(5.0)
        with lock:
            statuses.append(st)

    for _ in range(3):
        t = threading.Thread(target=worker)
        t.start()
        threads.append(t)
    for t in threads:
        t.join(timeout=8)
    after = http("GET", "http://127.0.0.1:8770/healthz")
    acc_after = ((after.get("json") or {}).get("data") or {}).get("bridgeCounters", {}).get("accepted")
    ok200 = sum(1 for st in statuses if st == 200)
    check("multi_ui_sse_3", ok200 >= 3,
          {"statuses": statuses, "accepted_before": acc_before, "accepted_after": acc_after})

    # 7 lease routing + kernel single listener + unchanged pid
    lease = read_json(LEASE)
    hs = http("GET", "http://127.0.0.1:8770/healthz")
    hsd = (hs.get("json") or {}).get("data") or {}
    check("lease_ready_4096", lease.get("state") == "ready" and lease.get("actualPort") == 4096 and
          lease.get("canonicalPort") == 4096,
          {"state": lease.get("state"), "actualPort": lease.get("actualPort"),
           "canonicalPort": lease.get("canonicalPort"), "leaseId": lease.get("leaseId"),
           "guardPid": lease.get("guardPid"), "pid": lease.get("pid")})
    check("bridge_uses_lease_baseurl", hsd.get("kernelBaseUrl") == lease.get("kernelBaseUrl"),
          {"healthz_kernelBaseUrl": hsd.get("kernelBaseUrl"), "lease_kernelBaseUrl": lease.get("kernelBaseUrl")})
    ls = listeners()
    kr = sorted([p for p in ls if 4096 <= p <= 4115])
    check("single_kernel_listener_4096", kr == [4096] and ls.get(4096) == [lease.get("pid")],
          {"kernel_range_listeners": {p: ls.get(p) for p in kr}, "lease_pid": lease.get("pid")})
    check("kernel_health_200", http("GET", "http://127.0.0.1:4096/api/health").get("status") == 200,
          {"status": http("GET", "http://127.0.0.1:4096/api/health").get("status")})
    check("23333_absent", 23333 not in ls, {"23333_owner": ls.get(23333)})

    # 8 static head markers (deployed head content)
    try:
        bsrc = open(BRIDGE, encoding="utf-8", errors="replace").read()
        gsrc = open(GOVC, encoding="utf-8", errors="replace").read()
        marks = {
            "w4m2_q3": "_capability_error_payload" in bsrc,
            "w4m2_q6_v2": "content-v2" in bsrc,
            "w4m2_migrate_main": "migrate_legacy_compact_keys" in bsrc,
            "w4m2_madoka_gate": "_madoka_gate" in bsrc,
            "f05d10_sync_publish_wire": "bus_publish_sync_fn" in bsrc,
            "f05d10_sync_publish_impl": "_publish_subagent_event_sync" in gsrc,
        }
        check("head_markers", all(marks.values()), marks)
    except Exception as e:
        check("head_markers", False, {"error": repr(e)})

    res["bridge_pid"] = bridge_pid
    res["finished_at"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    res["core_fail"] = core_fail
    res["verdict"] = "PASS" if not core_fail else "FAIL"
    with open(os.path.join(VDIR, "verify_result.json"), "w", encoding="utf-8") as f:
        json.dump(res, f, ensure_ascii=False, indent=2)
    prog("VERDICT=" + res["verdict"] + " core_fail=" + ",".join(core_fail))
    print(json.dumps(res, ensure_ascii=False, indent=2))
    return 0 if res["verdict"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())

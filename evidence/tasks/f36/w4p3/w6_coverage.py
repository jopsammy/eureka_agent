# -*- coding: utf-8 -*-
"""f36 W4-P3｜W6 共享 4096 覆盖证据（只读 attach，实例 dev-45）。

覆盖项（W6）：租约 / 端口 / 身份 / 会话面 / 桥路由 / 无崩溃。
红先证（同进程内，判据非恒真）：每类主判据先以反事实断言确认可红，再正向断言。
器械自检：owners(4096) 命中>0、bridge healthz 可读、实例 runtime_ports 可读。

约束：只读；不启停/不杀共享核·桥·guard；不写产品/契约/锚点。
"""
from __future__ import annotations

import ctypes
import json
import os
import subprocess
import sys
import time
import urllib.request

ROOT = r"D:\eureka_agent"
LEASE = os.path.join(ROOT, "modules", "模块0_核适配层", "data", "logs", "kernel_instance.json")
GUARD = os.path.join(ROOT, "test_reports", "kernel_standalone_guard.json")
RP = os.path.join(ROOT, "test_reports", "runtime_ports_dev-45.json")
LOG_OUT = os.path.join(ROOT, "test_reports", "f36", "w4p3", "logs", "dev-45.out.log")
LOG_ERR = os.path.join(ROOT, "test_reports", "f36", "w4p3", "logs", "dev-45.err.log")
OUT = os.path.join(ROOT, "test_reports", "f36", "w4p3", "w6_coverage_45.json")
CRASH_MARKERS = ["-2147483645", "render-process-gone", "renderer crash", "Renderer process gone"]


def progress(msg):
    path = os.environ.get("TEST_WALL_PROGRESS_FILE")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as fh:
            fh.write("PROGRESS " + json.dumps({"t": round(time.time(), 3), "msg": msg}, ensure_ascii=False) + "\n")
    except Exception:  # noqa: BLE001
        pass


def netstat_owners():
    out = {}
    try:
        raw = subprocess.run(["netstat", "-ano"], capture_output=True, text=True,
                             encoding="utf-8", errors="replace").stdout
    except Exception:  # noqa: BLE001
        return out
    for line in raw.splitlines():
        p = line.split()
        if len(p) >= 5 and p[0] == "TCP" and p[3] == "LISTENING":
            try:
                lp = int(p[1].rsplit(":", 1)[1])
            except Exception:  # noqa: BLE001
                continue
            out.setdefault(lp, set()).add(int(p[4]))
    return {k: sorted(v) for k, v in out.items()}


def read_json(path):
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except Exception:  # noqa: BLE001
        return None


def http_json(url, timeout=8.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            body = resp.read().decode("utf-8", "replace")
            return {"code": resp.status, "body": body}
    except urllib.error.HTTPError as exc:
        return {"code": exc.code, "body": ""}
    except Exception as exc:  # noqa: BLE001
        return {"code": 0, "body": "", "error": str(exc)[:200]}


def proc_info(pid):
    try:
        import psutil
        p = psutil.Process(int(pid))
        return {"pid": int(pid), "ppid": p.ppid(), "name": p.name(), "exe": p.exe() or ""}
    except Exception as exc:  # noqa: BLE001
        return {"pid": int(pid) if pid else None, "error": str(exc)[:160]}


def is_eureka_kernel(pid):
    info = proc_info(pid)
    exe = (info.get("exe") or "").lower()
    return "eureka_agent" in exe and "opencode" in exe


def red_first(false_claim) -> bool:
    """反事实断言：断言一个应为假的命题；若确实抛 AssertionError => 判据可红。"""
    try:
        assert false_claim, "red counterfactual"
    except AssertionError:
        return True
    return False


def main() -> int:
    progress("start w6_coverage")
    lease = read_json(LEASE) or {}
    guard = read_json(GUARD) or {}
    rp = read_json(RP) or {}
    owners = netstat_owners()

    lease_pid = lease.get("pid")
    guard_pid = lease.get("guardPid") or guard.get("pid")
    kernel = proc_info(lease_pid) if lease_pid else {"error": "no lease.pid"}
    inst_pid = rp.get("pid")
    ports_rp = rp.get("ports") or {}

    checks = {}
    red = {}
    detail = {"lease": {k: lease.get(k) for k in ("kind", "state", "actualPort", "canonicalPort",
                                                  "pid", "guardPid", "generation", "adopted",
                                                  "fallback", "leaseId")},
              "guard": {k: guard.get(k) for k in ("pid", "state", "asOf", "pollIntervalMs", "quiesced")},
              "kernel": kernel, "runtime_ports": rp, "owners": {str(k): owners.get(k, [])
                                                               for k in (4096, 8770, 23333, 5218, 9378, 23378)},
              "instance_pid": inst_pid}

    # ---- 器械自检（观测动作确实发生）----
    selfcheck = {
        "owners_4096_hit": len(owners.get(4096, [])) > 0,
        "owners_8770_hit": len(owners.get(8770, [])) > 0,
        "runtime_ports_readable": bool(rp),
        "lease_readable": bool(lease.get("kind")),
    }
    detail["selfcheck"] = selfcheck

    # ---- 1. 租约（lease）----
    red["lease_valid"] = red_first(lease.get("actualPort") == 4097)
    checks["lease_kind_lease"] = lease.get("kind") == "kernel_lease"
    checks["lease_state_ready"] = lease.get("state") == "ready"
    checks["lease_actualPort_4096"] = lease.get("actualPort") == 4096
    checks["lease_canonical_4096"] = lease.get("canonicalPort") == 4096
    checks["lease_fallback_unused"] = (lease.get("fallback") or {}).get("used") is False
    checks["lease_pid_alive"] = bool(lease_pid) and "error" not in (kernel or {})

    # ---- 2. 端口（port）----
    red["port_owner_neq"] = red_first(owners.get(4096, []) == [])
    checks["port_4096_single_owner"] = owners.get(4096, []) == [lease_pid] if lease_pid else False
    checks["port_4098_empty"] = owners.get(4098, []) == []
    # 4097..4115 本工程核计数 == 0
    foreign_kernels = []
    for port in range(4097, 4116):
        for pid in owners.get(port, []):
            if is_eureka_kernel(pid):
                foreign_kernels.append({"port": port, "pid": pid})
    detail["foreign_kernels_4097_4115"] = foreign_kernels
    checks["port_no_second_kernel_range"] = len(foreign_kernels) == 0

    # ---- 3. 身份（identity）----
    red["identity_parent_is_instance"] = red_first(kernel.get("ppid") == inst_pid) if inst_pid else True
    checks["identity_parent_eq_guard"] = bool(guard_pid) and kernel.get("ppid") == guard_pid
    checks["identity_parent_neq_instance"] = kernel.get("ppid") != inst_pid
    checks["identity_exe_eureka_opencode"] = is_eureka_kernel(lease_pid) if lease_pid else False
    khealth = http_json("http://127.0.0.1:4096/api/health")
    detail["kernel_health"] = {"code": khealth.get("code"), "body": str(khealth.get("body"))[:120]}
    checks["identity_healthz_200"] = khealth.get("code") == 200

    # ---- 4. 会话面（session face）----
    red["session_kernel_port_neq"] = red_first(ports_rp.get("kernel") == 4097)
    checks["instance_tag_dev45"] = rp.get("instanceTag") == "dev-45"
    checks["instance_offset_45"] = int(rp.get("spectrumOffset", -1)) == 45
    checks["instance_source_lease"] = rp.get("source") == "lease"
    checks["instance_kernel_4096"] = ports_rp.get("kernel") == 4096
    checks["instance_pid_alive"] = bool(inst_pid) and "error" not in (proc_info(inst_pid) if inst_pid else {"error": "none"})
    sinfo = http_json("http://127.0.0.1:4096/session/status")
    if sinfo.get("code") != 200:
        sinfo = http_json("http://127.0.0.1:4096/session")
    detail["session_endpoint"] = {"code": sinfo.get("code"), "body": str(sinfo.get("body"))[:200]}
    checks["session_endpoint_200"] = sinfo.get("code") == 200
    # 会话面单一核：全区间本工程核计数==1（仅 4096）
    all_kernels = []
    for port, pids in owners.items():
        for pid in pids:
            if is_eureka_kernel(pid):
                all_kernels.append({"port": port, "pid": pid})
    detail["eureka_kernels_all_ports"] = all_kernels
    checks["single_eureka_kernel"] = len(all_kernels) == 1 and all_kernels[0]["port"] == 4096

    # ---- 5. 桥路由（bridge routing）----
    bridge = http_json("http://127.0.0.1:8770/healthz")
    bbody = {}
    try:
        bbody = json.loads(bridge.get("body") or "{}").get("data") or {}
    except Exception:  # noqa: BLE001
        bbody = {}
    detail["bridge_healthz"] = {"code": bridge.get("code"),
                                "kernelChannel": bbody.get("kernelChannel"),
                                "kernelBaseUrl": bbody.get("kernelBaseUrl"),
                                "pid": bbody.get("pid")}
    red["bridge_channel_down"] = red_first(bbody.get("kernelChannel") == "down")
    checks["bridge_healthz_200"] = bridge.get("code") == 200
    checks["bridge_kernelChannel_up"] = bbody.get("kernelChannel") == "up"
    checks["bridge_kernelBaseUrl_4096"] = bbody.get("kernelBaseUrl") == "http://127.0.0.1:4096"

    # ---- 6. 无崩溃 / Redux timeout ----
    log_hits = {}
    for path in (LOG_OUT, LOG_ERR):
        hits = []
        if os.path.isfile(path):
            try:
                with open(path, "r", encoding="utf-8", errors="replace") as fh:
                    text = fh.read()
                for marker in CRASH_MARKERS:
                    if marker in text:
                        hits.append(marker)
            except Exception as exc:  # noqa: BLE001
                hits.append("read_error:%s" % str(exc)[:80])
        log_hits[os.path.basename(path)] = hits
    detail["log_crash_hits"] = log_hits
    checks["no_renderer_crash_markers"] = all(len(v) == 0 for v in log_hits.values())

    ok = all(checks.values()) and all(selfcheck.values()) and all(red.values())
    value = "PASS" if ok else ("UNDECIDABLE" if not all(selfcheck.values()) else "FAIL")
    res = {"value": value, "checks": checks, "red_first": red, "selfcheck": selfcheck,
           "detail": detail, "ts": time.strftime("%Y-%m-%dT%H:%M:%S")}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as fh:
        json.dump(res, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"value": value, "checks": checks, "red_first": red, "out": OUT}, ensure_ascii=False))
    progress("done w6_coverage value=%s" % value)
    return 0 if value == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

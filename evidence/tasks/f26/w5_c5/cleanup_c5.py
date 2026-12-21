# -*- coding: utf-8 -*-
"""W5-C5 precise cleanup of dev-45 (offset 45).

Kill ONLY own recorded PID tree + this instance's port owners (cmdline guarded).
Never kill by process name / wildcard. Verify instance ports closed and shared
faces' owners unchanged. Writes cleanup.json.
"""
import json
import pathlib
import subprocess
import time

import psutil

OUT = pathlib.Path(r"D:\eureka_agent\test_reports\f26\w5_c5")
INST = (5218, 9378, 23378)
SHARED = (4096, 8770, 23333)
ALLP = INST + SHARED


def owners(ports):
    out = {}
    for c in psutil.net_connections(kind="inet"):
        if c.laddr and c.laddr.port in ports and c.status == psutil.CONN_LISTEN:
            out.setdefault(str(c.laddr.port), []).append(c.pid)
    return out


def cmdline(pid):
    try:
        return " ".join(psutil.Process(pid).cmdline() or [])
    except Exception:
        return ""


def kill_tree(pid, why, expect_substr):
    rec = {"pid": pid, "why": why, "expected": expect_substr}
    cl = cmdline(pid)
    rec["cmd"] = cl[:160]
    if not cl:
        rec["result"] = "already_gone"
        return rec
    if expect_substr and expect_substr not in cl:
        rec["result"] = "skipped_cmdline_mismatch"
        return rec
    try:
        r = subprocess.run(["taskkill", "/PID", str(pid), "/T", "/F"], capture_output=True, text=True, timeout=30)
        rec["result"] = "killed"
        rec["rc"] = r.returncode
        rec["out"] = (r.stdout or "").strip()[:200]
    except Exception as e:  # noqa: BLE001
        rec["result"] = "error:" + str(e)[:120]
    return rec


def main():
    launch = json.loads((OUT / "launch.json").read_text(encoding="utf-8"))
    launcher = launch.get("launcher_pid")
    pre = owners(ALLP)
    kills = []
    if launcher:
        kills.append(kill_tree(launcher, "launcher start_dev.py", "start_dev.py"))
    time.sleep(3)
    for p, why, exp in ((5218, "vite owner", "electron-vite"),
                        (9378, "cdp owner", "electron"),
                        (23378, "api owner", "electron")):
        cur = owners({p}).get(str(p), [])
        for pid in cur:
            # guard: must look like this instance's electron/vite tree
            cl = cmdline(pid)
            if ("dev-45" in cl) or ("out-offset-45" in cl) or (exp in cl):
                kills.append(kill_tree(pid, why, exp))
            else:
                kills.append({"pid": pid, "why": why, "result": "skipped_not_ours", "cmd": cl[:160]})
    deadline = time.time() + 30
    post = owners(ALLP)
    while time.time() < deadline:
        post = owners(ALLP)
        if not any(post.get(str(p)) for p in INST):
            break
        time.sleep(2)
    inst_closed = {str(p): (not post.get(str(p))) for p in INST}
    shared_same = {str(p): (pre.get(str(p)) == post.get(str(p))) for p in SHARED}
    out = {
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "launcher_pid": launcher, "kills": kills,
        "owners_pre": {str(k): v for k, v in pre.items()},
        "owners_post": {str(k): v for k, v in post.items()},
        "instance_ports_closed": inst_closed,
        "shared_owners_unchanged": shared_same,
        "verdict": "PASS" if all(inst_closed.values()) and all(shared_same.values()) else "FAIL",
    }
    (OUT / "cleanup.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: out[k] for k in ("verdict", "instance_ports_closed", "shared_owners_unchanged")},
                     ensure_ascii=False))
    print(json.dumps(out["owners_pre"], ensure_ascii=False))
    print(json.dumps(out["owners_post"], ensure_ascii=False))


if __name__ == "__main__":
    main()

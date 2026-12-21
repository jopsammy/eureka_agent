"""f36 B-11 strict: tamper the offset instance's own runtime_ports projection, restart instance, verify lease."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import psutil

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(r"D:\eureka_agent")
OUT = ROOT / "test_reports" / "f36" / "b11_strict"
OUT.mkdir(parents=True, exist_ok=True)
EVID = OUT / "b11_strict.json"
LOG = OUT / "run.log"
PROJ = ROOT / "test_reports" / "runtime_ports_dev-41.json"
LEASE = ROOT / "modules" / "模块0_核适配层" / "data" / "logs" / "kernel_instance.json"
VITE, CDP, API = 5214, 9374, 23374
ENV = dict(os.environ)
ENV.update({"EUREKA_SPECTRUM_OFFSET": "41", "EUREKA_INSTANCE_TAG": "dev-41",
            "PYTHONPATH": str(ROOT / "modules")})


def now():
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def log(msg):
    line = f"[{now()}] {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def owners(port):
    out = []
    try:
        for c in psutil.net_connections(kind="tcp"):
            if not c.laddr or c.laddr.port != port or c.status != psutil.CONN_LISTEN or not c.pid:
                continue
            p = psutil.Process(c.pid)
            out.append({"pid": c.pid, "name": p.name(), "ppid": p.ppid(),
                        "cmdline": " ".join(p.cmdline())[:300]})
    except Exception:
        pass
    seen, uniq = set(), []
    for x in out:
        if x["pid"] in seen:
            continue
        seen.add(x["pid"])
        uniq.append(x)
    return uniq


def read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception:
        return None


def wait(pred, timeout, label):
    end = time.time() + timeout
    last = None
    while time.time() < end:
        try:
            last = pred()
            if last:
                return last
        except Exception as exc:
            last = exc
        time.sleep(0.5)
    raise TimeoutError(f"{label} timeout {timeout}s last={last!r}")


def run(cmd, timeout=60):
    return subprocess.run(cmd, cwd=str(ROOT), env=ENV, capture_output=True, text=True,
                          encoding="utf-8", errors="replace", timeout=timeout,
                          creationflags=0x08000000)


def stop_instance():
    # kill Electron tree first, then vite owner; never global names.
    for port in (VITE, CDP, API):
        for o in owners(port):
            if o["name"].lower() == "electron.exe":
                run(["taskkill", "/PID", str(o["pid"]), "/T", "/F"])
    for port in (VITE, CDP, API):
        for o in owners(port):
            run(["taskkill", "/PID", str(o["pid"]), "/T", "/F"])
    wait(lambda: not owners(VITE) and not owners(CDP) and not owners(API), 30, "instance ports released")


def start_instance():
    logf = open(OUT / "dev41.log", "a", encoding="utf-8", errors="replace")
    p = subprocess.Popen([sys.executable, str(ROOT / "start_dev.py"), "--no-kill"],
                         cwd=str(ROOT), env=ENV, stdout=logf, stderr=subprocess.STDOUT,
                         creationflags=0x08000000)
    log(f"start_dev pid={p.pid}")
    wait(lambda: owners(VITE), 120, "vite 5214")
    wait(lambda: owners(CDP), 90, "cdp 9374")
    wait(lambda: owners(API), 90, "api 23374")
    wait(lambda: read_json(PROJ), 60, "projection file")
    return p


def main():
    result = {"case": "f36 B-11 strict", "startedAt": now(), "steps": {}, "ok": False}
    proc = None
    try:
        lease0 = read_json(LEASE)
        result["preconditions"] = {
            "lease": lease0, "owners4096": owners(4096), "owners8770": owners(8770),
            "projectionBefore": read_json(PROJ),
        }
        if not lease0 or int(lease0.get("actualPort") or 0) != 4096:
            raise RuntimeError("lease not on 4096 before B-11")
        kernel_before = owners(4096)
        bridge_before = owners(8770)
        if not kernel_before or not bridge_before:
            raise RuntimeError("kernel/bridge not listening")

        # clean any stale offset-41 instance first
        for p in (VITE, CDP, API):
            for o in owners(p):
                run(["taskkill", "/PID", str(o["pid"]), "/T", "/F"])
        wait(lambda: not owners(VITE) and not owners(CDP) and not owners(API), 20, "offset41 free")

        proc = start_instance()
        proj1 = wait(lambda: read_json(PROJ), 60, "projection1")
        result["steps"]["first_start"] = {
            "at": now(), "projection": proj1,
            "kernelOwners": owners(4096), "bridgeOwners": owners(8770),
        }
        log(f"first projection={json.dumps(proj1,ensure_ascii=False)[:500]}")
        if int((proj1.get("ports") or {}).get("kernel") or 0) != 4096:
            raise RuntimeError(f"projection kernel != 4096: {proj1}")

        # stop instance, tamper its own projection while no writer is alive
        stop_instance()
        tampered = json.loads(PROJ.read_text(encoding="utf-8"))
        tampered.setdefault("ports", {})["kernel"] = 4097
        tampered["tamperedAt"] = now()
        tampered["tamperedBy"] = "f36 B-11 strict"
        PROJ.write_text(json.dumps(tampered, ensure_ascii=False, indent=2), encoding="utf-8")
        result["steps"]["tamper"] = {"at": now(), "projection": read_json(PROJ)}
        log("projection tampered to 4097")

        # restart instance; must resolve lease 4096 and rewrite projection
        proc = start_instance()
        proj2 = wait(lambda: (lambda x: x if x and int((x.get("ports") or {}).get("kernel") or 0) == 4096 else None)(read_json(PROJ)), 90, "projection repaired")
        result["steps"]["restart"] = {
            "at": now(), "projection": proj2,
            "kernelOwners": owners(4096), "bridgeOwners": owners(8770),
            "kernelUnchanged": owners(4096) == kernel_before,
            "bridgeUnchanged": owners(8770) == bridge_before,
        }
        log(f"restart projection kernel={proj2.get('ports',{}).get('kernel')}")

        # instance log must show attach to 4096 (not 4097/null)
        logs = sorted((ROOT / "test_reports" / "instances" / "dev-41" / "userData" / "logs").glob("app*.log"))
        hits = []
        if logs:
            text = logs[-1].read_text(encoding="utf-8", errors="replace")
            for line in text.splitlines():
                if "attach-only" in line or "shared kernel" in line.lower() or "4097" in line:
                    hits.append(line[:300])
        result["steps"]["restart"]["logHits"] = hits[-20:]

        result["ok"] = (
            owners(4096) == kernel_before and owners(8770) == bridge_before
            and int((proj2.get("ports") or {}).get("kernel") or 0) == 4096
            and not any("4097" in h for h in hits[-5:])
        )
        return 0 if result["ok"] else 1
    except Exception as exc:
        result["error"] = repr(exc)
        log(f"ERROR {exc!r}")
        return 1
    finally:
        try:
            stop_instance()
        except Exception as exc:
            result.setdefault("cleanupErrors", []).append(repr(exc))
        result["finishedAt"] = now()
        result["final"] = {
            "lease": read_json(LEASE), "owners4096": owners(4096),
            "owners4097": owners(4097), "owners8770": owners(8770),
        }
        EVID.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        log(f"evidence -> {EVID} ok={result.get('ok')}")


if __name__ == "__main__":
    sys.exit(main())

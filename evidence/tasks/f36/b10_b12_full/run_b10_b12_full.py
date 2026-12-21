"""f36 B-10 / B-12: canonical fallback + guard restart adoption, full owner/count evidence."""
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
MOD = ROOT / "modules" / "模块0_核适配层"
OUT = ROOT / "test_reports" / "f36" / "b10_b12_full"
OUT.mkdir(parents=True, exist_ok=True)
LEASE = MOD / "data" / "logs" / "kernel_instance.json"
GUARD_RECORD = ROOT / "test_reports" / "kernel_standalone_guard.json"
EVID = OUT / "b10_b12_full.json"
LOG = OUT / "run.log"

ENV = dict(os.environ)
ENV["PYTHONPATH"] = str(ROOT / "modules")


def now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def log(msg: str) -> None:
    line = f"[{now()}] {msg}"
    print(line, flush=True)
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def owners(port: int) -> list[dict]:
    out = []
    try:
        for c in psutil.net_connections(kind="tcp"):
            if not c.laddr or c.laddr.port != port or c.status != psutil.CONN_LISTEN or not c.pid:
                continue
            p = psutil.Process(c.pid)
            out.append({"pid": c.pid, "name": p.name(), "ppid": p.ppid(),
                        "cmdline": " ".join(p.cmdline())[:300]})
    except Exception as exc:
        log(f"owners({port}) error {exc!r}")
    seen, uniq = set(), []
    for x in out:
        if x["pid"] in seen:
            continue
        seen.add(x["pid"])
        uniq.append(x)
    return uniq


def all_range_owners() -> dict[str, list[dict]]:
    return {str(p): owners(p) for p in range(4096, 4116)}


def count_opencode() -> list[dict]:
    """Count OUR kernel processes only (exclude unrelated global opencode.exe)."""
    out = []
    for p in psutil.process_iter(["pid", "name", "cmdline"]):
        try:
            if (p.info.get("name") or "").lower() != "opencode.exe":
                continue
            cmd = " ".join(p.info.get("cmdline") or [])
            low = cmd.lower()
            if "eureka_agent" not in low or " serve" not in low:
                continue
            out.append({"pid": p.info["pid"], "cmdline": cmd[:300]})
        except Exception:
            pass
    return out


def alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        p = psutil.Process(pid)
        return p.is_running() and p.status() != psutil.STATUS_ZOMBIE
    except Exception:
        return False


def read_json(path: Path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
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


def stop_all():
    r = run([sys.executable, "-m", "模块0_核适配层.u0_kernel_standalone", "--stop"], timeout=60)
    log(f"stop_flow rc={r.returncode} {r.stdout.strip()[:500]} {r.stderr.strip()[:300]}")
    return r


def start_guard(wait_ready=40):
    r = run([sys.executable, "-m", "模块0_核适配层.u0_kernel_standalone", "--wait-ready", str(wait_ready)], timeout=90)
    log(f"start_guard rc={r.returncode} {r.stdout.strip()[:500]} {r.stderr.strip()[:300]}")
    return r


def main() -> int:
    result = {"case": "f36 B-10/B-12 full", "startedAt": now(), "steps": {}, "ok": False}
    dummy = None
    try:
        # preconditions
        pre_lease = read_json(LEASE)
        pre_guard = read_json(GUARD_RECORD)
        result["preconditions"] = {
            "lease": pre_lease,
            "guardPid": (pre_guard or {}).get("pid"),
            "owners4096": owners(4096),
            "owners8770": owners(8770),
            "opencodeCount": count_opencode(),
        }
        if not result["preconditions"]["owners4096"]:
            raise RuntimeError("4096 not listening before test")
        if not owners(8770):
            raise RuntimeError("bridge 8770 not listening before test")
        log("preconditions ok; stopping guard+kernel")

        # 1) stop shared kernel; 4096 free
        stop_all()
        wait(lambda: not owners(4096), 30, "4096 released")
        result["steps"]["stop"] = {"owners4096": owners(4096), "at": now()}

        # 2) dummy non-kernel on canonical
        dummy = subprocess.Popen(
            [sys.executable, "-m", "http.server", "4096", "--bind", "127.0.0.1"],
            cwd=str(OUT), env=ENV, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            creationflags=0x08000000,
        )
        wait(lambda: owners(4096), 20, "dummy 4096")
        result["steps"]["dummy"] = {"pid": dummy.pid, "owners4096": owners(4096), "at": now()}
        log(f"dummy pid={dummy.pid} on 4096")

        # 3) start guard -> fallback 4097
        start_guard()
        lease = wait(lambda: (lambda x: x if x and x.get("actualPort") else None)(read_json(LEASE)), 90, "lease fallback")
        kernel_owner = wait(lambda: owners(int(lease["actualPort"])), 90, "fallback kernel listen")
        guard = read_json(GUARD_RECORD) or {}
        result["steps"]["fallback"] = {
            "at": now(), "lease": lease, "guard": guard,
            "owners4096": owners(4096), "owners4097": owners(4097), "owners4098": owners(4098),
            "rangeOwners": all_range_owners(), "opencode": count_opencode(),
            "kernelOwner": kernel_owner,
        }
        log(f"fallback lease={lease.get('actualPort')} guard={guard.get('pid')}")
        if int(lease["actualPort"]) != 4097:
            raise RuntimeError(f"expected 4097 fallback, got {lease['actualPort']}")
        if len(count_opencode()) != 1:
            raise RuntimeError(f"opencode count != 1: {count_opencode()}")
        if owners(4098):
            raise RuntimeError("4098 unexpectedly listening")
        kp = int(kernel_owner[0]["pid"])
        gp = int(guard.get("pid") or 0)
        if not gp or not alive(gp):
            raise RuntimeError("guard pid not alive")
        if psutil.Process(kp).ppid() != gp:
            raise RuntimeError(f"kernel parent {psutil.Process(kp).ppid()} != guard {gp}")
        result["steps"]["fallback"]["kernelPid"] = kp
        result["steps"]["fallback"]["guardPid"] = gp

        # 4) B-12: kill guard only, delete lease, restart -> adopt 4097
        run(["taskkill", "/PID", str(gp), "/F"])
        wait(lambda: not alive(gp), 15, "guard dead")
        try:
            LEASE.unlink()
        except FileNotFoundError:
            pass
        result["steps"]["guard_killed"] = {
            "at": now(), "guardPid": gp, "guardAlive": alive(gp),
            "leaseExists": LEASE.exists(), "kernelAlive": alive(kp),
            "owners4097": owners(4097), "opencode": count_opencode(),
        }
        log(f"guard {gp} killed; lease deleted; kernel {kp} alive={alive(kp)}")
        if not alive(kp):
            raise RuntimeError("kernel died with guard; adoption impossible")
        start_guard()
        lease2 = wait(lambda: (lambda x: x if x and x.get("actualPort") else None)(read_json(LEASE)), 90, "lease adopt")
        guard2 = read_json(GUARD_RECORD) or {}
        result["steps"]["adopt"] = {
            "at": now(), "lease": lease2, "guard": guard2,
            "owners4097": owners(4097), "owners4098": owners(4098),
            "rangeOwners": all_range_owners(), "opencode": count_opencode(),
            "kernelPid": kp,
        }
        log(f"adopt lease={lease2.get('actualPort')} adopted={lease2.get('adopted')} guard={guard2.get('pid')}")
        if int(lease2["actualPort"]) != 4097:
            raise RuntimeError(f"adopt expected 4097, got {lease2['actualPort']}")
        if lease2.get("adopted") is not True:
            raise RuntimeError(f"adopt flag not true: {lease2}")
        if lease2.get("pid") != kp or not alive(kp):
            raise RuntimeError("kernel pid changed/died during adoption")
        if len(count_opencode()) != 1 or owners(4098):
            raise RuntimeError("adoption produced extra kernel")
        if guard2.get("pid") == gp:
            raise RuntimeError("guard pid did not change")

        # 5) restore canonical: stop, release dummy, start -> 4096
        stop_all()
        wait(lambda: not owners(4097), 30, "4097 released")
        if dummy and dummy.poll() is None:
            run(["taskkill", "/PID", str(dummy.pid), "/F"])
            try:
                dummy.wait(timeout=5)
            except Exception:
                pass
        wait(lambda: not owners(4096), 20, "dummy 4096 released")
        start_guard()
        lease3 = wait(lambda: (lambda x: x if x and x.get("actualPort") else None)(read_json(LEASE)), 90, "lease canonical")
        result["steps"]["restore"] = {
            "at": now(), "lease": lease3, "owners4096": owners(4096),
            "owners4097": owners(4097), "opencode": count_opencode(),
        }
        log(f"restore lease={lease3.get('actualPort')}")
        if int(lease3["actualPort"]) != 4096:
            raise RuntimeError(f"restore expected 4096, got {lease3['actualPort']}")
        if len(count_opencode()) != 1:
            raise RuntimeError(f"restore opencode count != 1: {count_opencode()}")

        result["ok"] = True
        return 0
    except Exception as exc:
        result["error"] = repr(exc)
        log(f"ERROR {exc!r}")
        return 1
    finally:
        # Ensure guard/kernel is running; do not leave shared face down.
        try:
            lease = read_json(LEASE)
            if not lease or not owners(int(lease.get("actualPort") or 0)):
                log("finally: guard/kernel missing -> start_guard")
                start_guard()
        except Exception as exc:
            result.setdefault("recovery_errors", []).append(repr(exc))
        if dummy and dummy.poll() is None:
            try:
                run(["taskkill", "/PID", str(dummy.pid), "/F"])
            except Exception:
                pass
        result["finishedAt"] = now()
        result["final"] = {
            "lease": read_json(LEASE),
            "guard": read_json(GUARD_RECORD),
            "owners4096": owners(4096),
            "owners4097": owners(4097),
            "owners8770": owners(8770),
            "opencode": count_opencode(),
        }
        EVID.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        log(f"evidence -> {EVID} ok={result.get('ok')}")


if __name__ == "__main__":
    sys.exit(main())

"""B2-0 RED: reconstruct pre-W3 ownership topology (kernel is a child of the dev instance).

Safety:
- Uses a dedicated offset 40 and a dedicated, free kernel port 4124.
- Does NOT touch shared kernel 4096 / bridge 8770 / guard.
- Backs up and restores OpenCodeKernelManager.ts + global opencode config in finally.
- Single-shot with deadlines; no unbounded loop.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import psutil

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.stderr.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = Path(r"D:\eureka_agent")
PRE = ROOT / "test_reports" / "f36" / "pre"
PRE.mkdir(parents=True, exist_ok=True)
MANAGER = ROOT / "cherry-studio-v1.9" / "src" / "main" / "services" / "OpenCodeKernelManager.ts"
OLD_SRC = ROOT / "test_reports" / "f36" / "w3" / "pre_change_OpenCodeKernelManager.ts"
MANAGER_BACKUP = PRE / "OpenCodeKernelManager.current.ts"
OLD_PATCHED = PRE / "OpenCodeKernelManager.oldpath.patched.ts"
LOG = PRE / "b2_0_dev40.log"
EVID = PRE / "A-12_red.json"
WINDOW = PRE / "window.md"
GLOBAL_CFG = Path(os.path.expanduser("~")) / ".config" / "opencode" / "opencode.json"
GLOBAL_BACKUP = PRE / "opencode_config_before.json"

KERNEL_PORT = 4124
OFFSET = 40
VITE_PORT = 5173 + OFFSET
CDP_PORT = 9333 + OFFSET
API_PORT = 23333 + OFFSET


def now() -> str:
    return datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds")


def log(msg: str) -> None:
    print(f"[{now()}] {msg}", flush=True)


def port_owner(port: int) -> list[dict]:
    out = []
    try:
        for c in psutil.net_connections(kind="tcp"):
            if not c.laddr or c.laddr.port != port:
                continue
            if c.status != psutil.CONN_LISTEN:
                continue
            pid = c.pid
            if not pid:
                continue
            try:
                p = psutil.Process(pid)
                out.append({"pid": pid, "name": p.name(), "ppid": p.ppid(),
                            "cmdline": " ".join(p.cmdline())[:300]})
            except Exception:
                out.append({"pid": pid, "name": "?", "ppid": None, "cmdline": ""})
    except Exception as exc:
        log(f"port_owner({port}) error: {exc!r}")
    # de-dup by pid (IPv4/IPv6)
    seen = set()
    uniq = []
    for x in out:
        if x["pid"] in seen:
            continue
        seen.add(x["pid"])
        uniq.append(x)
    return uniq


def pid_alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        p = psutil.Process(pid)
        return p.is_running() and p.status() != psutil.STATUS_ZOMBIE
    except Exception:
        return False


def wait_for(pred, timeout_s: float, label: str):
    deadline = time.time() + timeout_s
    last = None
    while time.time() < deadline:
        try:
            last = pred()
            if last:
                return last
        except Exception as exc:
            last = exc
        time.sleep(0.5)
    raise TimeoutError(f"{label} timeout after {timeout_s}s (last={last!r})")


def http_ok(url: str, timeout=2) -> bool:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return 200 <= r.status < 300
    except Exception:
        return False


def run(cmd: list[str], **kw):
    return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", **kw)


def build_old_manager() -> None:
    raw = OLD_SRC.read_text(encoding="utf-8")
    needle = "export function resolveManagedKernelPort(deps?: KernelResolveDeps): number {\n  return resolveInstanceKernelPort(deps)\n}"
    repl = (
        "export function resolveManagedKernelPort(deps?: KernelResolveDeps): number {\n"
        "  // B2-0 TEST SEAM ONLY: force the pre-W3 old path onto an isolated port.\n"
        "  const testPort = Number(process.env.EUREKA_F36_PRE_KERNEL_PORT || '')\n"
        "  if (Number.isFinite(testPort) && testPort > 0) return testPort\n"
        "  return resolveInstanceKernelPort(deps)\n"
        "}"
    )
    if needle not in raw:
        raise RuntimeError("test seam anchor not found in pre_change manager")
    patched = raw.replace(needle, repl, 1)
    # B2-0 test hook: trigger the old manager's spawn path without UI/CDP.
    hook = (
        "\n// B2-0 TEST HOOK ONLY: auto-trigger the pre-W3 spawn path on an isolated port.\n"
        "if (process.env.EUREKA_F36_PRE_KERNEL_PORT) {\n"
        "  setTimeout(() => {\n"
        "    void openCodeKernelManager.ensureRunning().catch((e) =>\n"
        "      console.error('[f36-b2-0] old-path ensureRunning failed', e))\n"
        "  }, 5000)\n"
        "}\n"
    )
    if "B2-0 TEST HOOK ONLY" not in patched:
        patched += hook
    OLD_PATCHED.write_text(patched, encoding="utf-8")
    log(f"old manager patched -> {OLD_PATCHED}")


def main() -> int:
    result = {
        "case": "B2-0 / A-12 core RED",
        "startedAt": now(),
        "offset": OFFSET,
        "kernelPort": KERNEL_PORT,
        "ports": {"vite": VITE_PORT, "cdp": CDP_PORT, "api": API_PORT},
        "preconditions": {},
        "launch": {},
        "owner": {},
        "kill": {},
        "post": {},
        "recovery": {},
        "ok": False,
        "notes": [],
    }
    manager_swapped = False
    global_backed_up = False
    proc = None
    electron_pid = None
    kernel_pid = None

    try:
        # -------- clean stale offset-40 leftovers (precise PIDs only) --------
        for p in (VITE_PORT, CDP_PORT, API_PORT, KERNEL_PORT):
            for owner in port_owner(p):
                log(f"cleaning stale port {p} owner {owner['pid']}")
                run(["taskkill", "/PID", str(owner["pid"]), "/T", "/F"])
                time.sleep(0.5)

        # -------- preconditions --------
        for p in (KERNEL_PORT, VITE_PORT, CDP_PORT, API_PORT):
            owners = port_owner(p)
            result["preconditions"][str(p)] = owners
            if owners:
                raise RuntimeError(f"port {p} already occupied: {owners}")
        for p in (4096, 8770):
            result["preconditions"][str(p)] = port_owner(p)
        if not http_ok("http://127.0.0.1:4096/api/health"):
            raise RuntimeError("shared kernel 4096 not healthy before RED")
        if not http_ok("http://127.0.0.1:8770/healthz"):
            raise RuntimeError("bridge 8770 not healthy before RED")
        result["preconditions"]["sharedKernelHealthy"] = True
        result["preconditions"]["bridgeHealthy"] = True
        avail_mb = int(psutil.virtual_memory().available / 1048576)
        result["preconditions"]["availMB"] = avail_mb
        if avail_mb < 6144:
            raise RuntimeError(f"avail {avail_mb}MB < 6144MB spawn gate")

        WINDOW.write_text(
            "# B2-0 协同窗口记录\n\n"
            f"- 时间：{now()}\n"
            "- 人类裁决（2026-10-21）：隔壁 W1 已批准闭合；当前不存在任何阻碍；C-1/C-2 直接做。\n"
            "- 涉争面：**不触碰共享核 4096 / 桥 8770 / guard**；旧路径 RED 使用独立 offset=40、独立核口 4124。\n"
            "- 目的：重建 pre-W3「核为实例子进程」拓扑，停实例树 → 断言核 owner 消失（B2-0 核心 RED）。\n"
            "- 回滚：脚本 finally 恢复 OpenCodeKernelManager.ts 与全局 opencode 配置；单 PID 树清理；单次 ≤5min。\n",
            encoding="utf-8",
        )

        # -------- swap manager (backup first) --------
        shutil.copy2(MANAGER, MANAGER_BACKUP)
        if GLOBAL_CFG.exists():
            shutil.copy2(GLOBAL_CFG, GLOBAL_BACKUP)
            global_backed_up = True
        build_old_manager()
        shutil.copy2(OLD_PATCHED, MANAGER)
        manager_swapped = True
        log("manager swapped to pre-W3 old path + test seam")

        # -------- launch dev offset 40 --------
        env = dict(os.environ)
        env.update({
            "EUREKA_SPECTRUM_OFFSET": str(OFFSET),
            "EUREKA_INSTANCE_TAG": "dev-f36-pre",
            "EUREKA_F36_PRE_KERNEL_PORT": str(KERNEL_PORT),
            "PYTHONPATH": str(ROOT / "modules"),
        })
        logf = open(LOG, "w", encoding="utf-8", errors="replace")
        proc = subprocess.Popen(
            [sys.executable, str(ROOT / "start_dev.py"), "--no-kill"],
            cwd=str(ROOT), env=env, stdout=logf, stderr=subprocess.STDOUT,
            creationflags=0x08000000,
        )
        result["launch"]["launcherPid"] = proc.pid
        log(f"start_dev pid={proc.pid}; waiting for CDP {CDP_PORT} + vite {VITE_PORT}")

        wait_for(lambda: port_owner(VITE_PORT), 120, "vite listen")
        wait_for(lambda: http_ok(f"http://127.0.0.1:{CDP_PORT}/json/version"), 90, "CDP ready")
        log("dev UI is up; triggering window.api.kernel.ensureReady() via CDP")

        # -------- old manager auto-trigger (test hook) --------
        log("waiting for old-path auto-trigger to spawn kernel 4124")
        # -------- owner precondition: kernel parent == Electron pid --------
        def kernel_owner():
            owners = port_owner(KERNEL_PORT)
            return owners[0] if owners else None

        owner = wait_for(kernel_owner, 90, f"kernel {KERNEL_PORT} owner")
        kernel_pid = int(owner["pid"])
        parent = psutil.Process(kernel_pid).ppid()
        electron_pid = int(parent)
        try:
            electron = psutil.Process(electron_pid)
            electron_name = electron.name()
            electron_cmd = " ".join(electron.cmdline())
        except Exception:
            electron_name, electron_cmd = "?", ""
        result["owner"] = {
            "kernel": owner,
            "kernelPid": kernel_pid,
            "parentPid": electron_pid,
            "parentName": electron_name,
            "parentCmdline": electron_cmd[:500],
            "ownerIsInstanceElectron": electron_name.lower().startswith("electron"),
        }
        log(f"kernel pid={kernel_pid} parent={electron_pid} name={electron_name}")
        if not result["owner"]["ownerIsInstanceElectron"]:
            raise RuntimeError("owner precondition failed: kernel parent is not Electron")
        if not http_ok(f"http://127.0.0.1:{KERNEL_PORT}/api/health"):
            raise RuntimeError("old-path kernel not healthy on 4124")
        result["owner"]["kernelHealthy"] = True
        result["owner"]["guard4096Owner"] = port_owner(4096)
        result["owner"]["bridge8770Owner"] = port_owner(8770)

        # -------- kill instance tree --------
        kill_cmd = ["taskkill", "/PID", str(electron_pid), "/T", "/F"]
        t0 = time.time()
        kr = run(kill_cmd)
        result["kill"] = {
            "command": " ".join(kill_cmd),
            "at": now(),
            "returncode": kr.returncode,
            "stdout": kr.stdout.strip(),
            "stderr": kr.stderr.strip(),
        }
        log(f"kill tree rc={kr.returncode}: {kr.stdout.strip()} {kr.stderr.strip()}")

        # -------- post: kernel must be gone; shared owner unchanged --------
        def kernel_gone():
            return not pid_alive(kernel_pid) and not port_owner(KERNEL_PORT)

        wait_for(kernel_gone, 15, "kernel death after tree kill")
        result["post"] = {
            "at": now(),
            "elapsedMs": int((time.time() - t0) * 1000),
            "kernelAlive": pid_alive(kernel_pid),
            "kernelPortOwners": port_owner(KERNEL_PORT),
            "shared4096Owner": port_owner(4096),
            "shared8770Owner": port_owner(8770),
            "instanceElectronAlive": pid_alive(electron_pid),
        }
        log(f"post: kernel alive={result['post']['kernelAlive']} owners={result['post']['kernelPortOwners']}")
        result["ok"] = (
            result["owner"]["ownerIsInstanceElectron"]
            and not result["post"]["kernelAlive"]
            and not result["post"]["kernelPortOwners"]
            and result["post"]["shared4096Owner"] == result["owner"]["guard4096Owner"]
            and result["post"]["shared8770Owner"] == result["owner"]["bridge8770Owner"]
        )
        return 0 if result["ok"] else 1
    except Exception as exc:
        result["error"] = repr(exc)
        log(f"ERROR: {exc!r}")
        return 1
    finally:
        # stop dev tree (precise PIDs only)
        try:
            if electron_pid and pid_alive(electron_pid):
                run(["taskkill", "/PID", str(electron_pid), "/T", "/F"])
                time.sleep(1)
        except Exception:
            pass
        try:
            for p in (VITE_PORT, CDP_PORT, API_PORT, KERNEL_PORT):
                for owner in port_owner(p):
                    log(f"cleanup killing port {p} owner {owner['pid']}")
                    run(["taskkill", "/PID", str(owner["pid"]), "/T", "/F"])
        except Exception:
            pass
        try:
            if proc and proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=10)
                except Exception:
                    run(["taskkill", "/PID", str(proc.pid), "/T", "/F"])
        except Exception:
            pass
        # restore manager/config
        try:
            if manager_swapped and MANAGER_BACKUP.exists():
                shutil.copy2(MANAGER_BACKUP, MANAGER)
                result["recovery"]["managerRestored"] = True
            if global_backed_up and GLOBAL_BACKUP.exists():
                shutil.copy2(GLOBAL_BACKUP, GLOBAL_CFG)
                result["recovery"]["globalConfigRestored"] = True
            result["recovery"]["at"] = now()
            result["recovery"]["shared4096Owner"] = port_owner(4096)
            result["recovery"]["shared8770Owner"] = port_owner(8770)
            result["recovery"]["kernelPort4124Owners"] = port_owner(KERNEL_PORT)
            result["recovery"]["instancePorts"] = {
                str(p): port_owner(p) for p in (VITE_PORT, CDP_PORT, API_PORT)
            }
        except Exception as exc:
            result["recovery"]["error"] = repr(exc)
        result["finishedAt"] = now()
        EVID.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        log(f"evidence -> {EVID} ok={result.get('ok')}")


if __name__ == "__main__":
    sys.exit(main())

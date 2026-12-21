"""f43 robustness3 冷机真实 E2E（bat 等价路径）。

前置：共享核 23336 / 桥 8770 / vite 5173 / cdp 9333 均 FREE（冷机）。
驱动：start_dev --target chatbox --renderer prebuilt（= bat 默认路径）→ 真实首屏 chatbox_ready
      → Cherry prewarm 冷启 kernel(23336)+bridge(8770) → prewarm_done
      → CDP 点击 Madoka → eureka_ready（handshake + first prompt）。
判定：PASS/FAIL/BLOCKED/UNDECIDABLE 四值；不假绿。
清理：finally 内 start_dev --stop；再核端口 free；仅 owned 冷启守卫残留时精确 --stop（单 PID）。
"""
from __future__ import annotations

import asyncio
import glob
import json
import os
import socket
import subprocess
import sys
import time
import urllib.request

ROOT = r"D:\eureka_agent"
PY = sys.executable
START_DEV = os.path.join(ROOT, "start_dev.py")
MODULES = os.path.join(ROOT, "modules")
NO_WINDOW = 0x08000000
CDP_PORT, VITE_PORT, API_PORT, KERNEL_PORT, BRIDGE_PORT = 9333, 5173, 23333, 23336, 8770
DEADLINE_S = 260.0


def now() -> float:
    return time.time()


def avail_mb() -> float:
    try:
        import ctypes

        class M(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]

        st = M()
        st.dwLength = ctypes.sizeof(M)
        ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
        return st.ullAvailPhys / (1024 * 1024)
    except Exception:
        return -1.0


def listening(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, int(port))) == 0


def read_jsonl(path: str) -> list[dict]:
    out: list[dict] = []
    try:
        with open(path, "r", encoding="utf-8", errors="replace") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                try:
                    out.append(json.loads(line))
                except json.JSONDecodeError:
                    pass
    except OSError:
        pass
    return out


def load_events(event_dir: str) -> list[dict]:
    best = None
    for path in sorted(glob.glob(os.path.join(event_dir, "*.jsonl"))):
        evs = read_jsonl(path)
        if any(e.get("event") == "prewarm_started" for e in evs):
            if best is None or len(evs) > len(best):
                best = evs
    if best is None:
        merged: list[dict] = []
        for path in sorted(glob.glob(os.path.join(event_dir, "*.jsonl"))):
            merged.extend(read_jsonl(path))
        best = merged
    best.sort(key=lambda e: e.get("seq", 0))
    return best


def wait_event(event_dir: str, types: set[str], timeout_s: float, deadline: float):
    end = min(now() + timeout_s, deadline)
    last_hb = 0.0
    while now() < end:
        for e in load_events(event_dir):
            if e.get("event") in types:
                return e
        # 心跳：避免适配器 stall 看门狗把长时间静默（prebuilt 构建 + 冷启）误判 STALL。
        if now() - last_hb >= 8:
            last_hb = now()
            seen = sorted({e.get("event") for e in load_events(event_dir) if e.get("event")})
            print(json.dumps({"hb": "wait_event", "want": sorted(types), "seen": seen[-6:],
                              "elapsed_s": round(now() - (deadline - DEADLINE_S), 1)}, ensure_ascii=False),
                  flush=True)
        time.sleep(0.25)
    return None


def http_json(url: str, timeout: float = 3.0):
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def cdp_ws(deadline: float):
    while now() < deadline:
        try:
            targets = http_json(f"http://127.0.0.1:{CDP_PORT}/json")
            pages = [t for t in targets if t.get("type") == "page"]
            for t in pages:
                url = str(t.get("url", ""))
                if "index.html" in url or url.startswith("file:"):
                    return t.get("webSocketDebuggerUrl")
            if pages:
                return pages[0].get("webSocketDebuggerUrl")
        except Exception:
            pass
        time.sleep(0.3)
    raise RuntimeError("cdp page target unavailable")


async def _eval(ws_url: str, expr: str):
    import websockets

    async with websockets.connect(ws_url, max_size=2 ** 23, open_timeout=10) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.enable"}))
        await ws.send(
            json.dumps(
                {
                    "id": 2,
                    "method": "Runtime.evaluate",
                    "params": {"expression": expr, "awaitPromise": True, "returnByValue": True},
                }
            )
        )
        end = now() + 20
        while now() < end:
            raw = await asyncio.wait_for(ws.recv(), timeout=max(1.0, end - now()))
            msg = json.loads(raw)
            if msg.get("id") == 2:
                return msg
        raise TimeoutError("cdp eval timeout")


CLICK_EXPR = r"""
(async () => {
  const sels = ['#app-sidebar [data-madoka-switch] [role="switch"]',
                '[data-madoka-switch][data-madoka-state="chatbox"] [role="switch"]',
                '[data-madoka-switch] [role="switch"]', '[data-madoka-switch]'];
  let el=null, used=null;
  for (const s of sels){const c=document.querySelector(s); if(c){el=c;used=s;break;}}
  if(!el) return {ok:false, reason:'no-button',
    hasApi: !!(window.api && window.api.eurekaRuntime && window.api.eurekaRuntime.ensure),
    firstScreen: window.__EUREKA_FIRST_SCREEN__||null};
  const w=el.closest('[data-madoka-switch]');
  const phase=w?w.getAttribute('data-madoka-phase'):null;
  const state=w?w.getAttribute('data-madoka-state'):null;
  if(phase && phase!=='idle') return {ok:false, reason:'locked:'+phase, phase, state};
  if(state==='eureka') return {ok:false, reason:'already-eureka', phase, state};
  el.click();
  return {ok:true, reason:'clicked', phase, state, used,
    hasApi: !!(window.api && window.api.eurekaRuntime && window.api.eurekaRuntime.ensure)};
})()
"""


def cdp_click(deadline: float) -> dict:
    ws = cdp_ws(deadline)
    msg = asyncio.run(_eval(ws, CLICK_EXPR))
    res = msg.get("result", {}).get("result", {})
    return res.get("value") if isinstance(res, dict) else res


def start_dev_stop(tag: str, offset: int):
    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = str(offset)
    env["EUREKA_INSTANCE_TAG"] = tag
    try:
        p = subprocess.run(
            [PY, START_DEV, "--stop"],
            cwd=ROOT,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=90,
            creationflags=NO_WINDOW,
        )
        return {"rc": p.returncode, "tail": p.stdout[-500:]}
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def kernel_guard_stop():
    try:
        p = subprocess.run(
            [PY, "-m", "模块0_核适配层.u0_kernel_standalone", "--stop"],
            cwd=MODULES,
            env={**os.environ, "PYTHONPATH": MODULES},
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            creationflags=NO_WINDOW,
        )
        return {"rc": p.returncode, "tail": (p.stdout or "")[-300:]}
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def main(run_dir: str, tag: str = "f43r3cold", offset: int = 0) -> int:
    started = now()
    deadline = started + DEADLINE_S
    os.makedirs(run_dir, exist_ok=True)
    event_dir = os.path.join(run_dir, "runtime")
    os.makedirs(event_dir, exist_ok=True)
    # 清掉上一轮残留事件文件（防 load_events 读到旧 prewarm/ready 假绿）与自迭代 userData。
    for old in glob.glob(os.path.join(event_dir, "*.jsonl")):
        try:
            os.remove(old)
        except OSError:
            pass
    import shutil as _shutil

    _shutil.rmtree(os.path.join(ROOT, ".eureka-self-iteration", tag), ignore_errors=True)
    log_path = os.path.join(run_dir, "start_dev.log")
    result: dict = {"tag": tag, "offset": offset, "run_dir": run_dir, "avail_mb_start": round(avail_mb())}

    # P0 preflight: cold + resources
    occupied = [p for p in (KERNEL_PORT, BRIDGE_PORT, VITE_PORT, CDP_PORT) if listening(p)]
    result["preflight_occupied"] = occupied
    if occupied or avail_mb() < 6144:
        result["status"] = "BLOCKED"
        result["reason"] = f"cold preflight failed occupied={occupied} avail={avail_mb():.0f}"
        _write_result(run_dir, result)
        print(json.dumps(result, ensure_ascii=False))
        return 2

    env = dict(os.environ)
    env.update(
        {
            "EUREKA_TARGET": "chatbox",
            "EUREKA_RENDERER": "prebuilt",
            "EUREKA_LAZY_RUNTIME": "1",
            "EUREKA_PREWARM": "1",
            "EUREKA_E2E_CDP": "1",
            "EUREKA_SPECTRUM_OFFSET": str(offset),
            "EUREKA_INSTANCE_TAG": tag,
            "EUREKA_RUNTIME_TAG": tag,
            "EUREKA_RUNTIME_EVENT_DIR": event_dir,
            "EUREKA_DEV_USER_DATA": os.path.join(run_dir, "userData"),
            "EUREKA_SELF_ITERATION": "1",
            "EUREKA_KERNEL_ALLOW_COLD_START": "1",
            "EUREKA_BRIDGE_ALLOW_COLD_START": "1",
            "EUREKA_PREBUILT_AUTO_BUILD": "1",
        }
    )
    env.pop("EUREKA_ISOLATION", None)
    env.pop("EUREKA_PREBUILT_STALENESS", None)

    logfh = open(log_path, "w", encoding="utf-8", errors="replace")
    proc = subprocess.Popen(
        [PY, START_DEV, "--target", "chatbox", "--renderer", "prebuilt"],
        cwd=ROOT,
        env=env,
        stdout=logfh,
        stderr=subprocess.STDOUT,
        creationflags=NO_WINDOW,
    )
    result["start_dev_pid"] = proc.pid
    print(json.dumps({"hb": "start_dev_launched", "pid": proc.pid, "log": log_path}, ensure_ascii=False), flush=True)
    try:
        chatbox = wait_event(event_dir, {"chatbox_ready"}, 120, deadline)
        result["chatbox_ready"] = bool(chatbox)
        if not chatbox:
            result["status"] = "FAIL"
            result["reason"] = "no chatbox_ready within window"
            return 1

        pre = wait_event(event_dir, {"prewarm_done", "prewarm_degraded", "prewarm_skipped"}, 120, deadline)
        result["prewarm_terminal"] = pre
        result["prewarm_terminal_event"] = pre.get("event") if pre else None
        if not pre or pre.get("event") != "prewarm_done":
            result["status"] = "FAIL"
            result["reason"] = f"prewarm not done: {pre.get('event') if pre else 'none'}"
            return 1

        events = load_events(event_dir)
        result["event_types"] = [e.get("event") for e in events]
        steps = {}
        for e in events:
            if e.get("event") == "prewarm_step":
                steps[e.get("phase_id")] = {
                    "status": e.get("status"),
                    "detail": e.get("detail"),
                    "evidence_ref": e.get("evidence_ref"),
                }
        result["prewarm_steps"] = steps
        kernel_ok = steps.get("kernel", {}).get("status") == "ok"
        bridge_ok = steps.get("bridge", {}).get("status") == "ok"
        kernel_cold = any("cold-start" in str(r) for r in (steps.get("kernel", {}).get("evidence_ref") or []))
        bridge_cold = any(("spawn" in str(r)) for r in (steps.get("bridge", {}).get("evidence_ref") or []))
        result["kernel_ok"] = kernel_ok
        result["bridge_ok"] = bridge_ok
        result["kernel_cold_start"] = kernel_cold
        result["bridge_cold_start"] = bridge_cold
        fetch_failed = [e for e in events if "fetch failed" in str(e.get("detail", "")).lower()]
        result["fetch_failed_events"] = len(fetch_failed)
        if not (kernel_ok and bridge_ok and kernel_cold and bridge_cold):
            result["status"] = "FAIL"
            result["reason"] = "prewarm steps not cold-start ok"
            return 1

        # CDP up + click
        cdp_deadline = min(now() + 40, deadline)
        last_hb = 0.0
        while now() < cdp_deadline and not listening(CDP_PORT):
            if now() - last_hb >= 8:
                last_hb = now()
                print(json.dumps({"hb": "wait_cdp", "port": CDP_PORT}, ensure_ascii=False), flush=True)
            time.sleep(0.3)
        result["cdp_listening"] = listening(CDP_PORT)
        if not result["cdp_listening"]:
            result["status"] = "BLOCKED"
            result["reason"] = "cdp not listening"
            return 2
        try:
            result["click"] = cdp_click(min(now() + 20, deadline))
        except Exception as exc:
            result["click"] = {"error": f"{type(exc).__name__}: {exc}"}
        if not (result.get("click") or {}).get("ok"):
            result["status"] = "FAIL"
            result["reason"] = f"click not accepted: {result.get('click')}"
            return 1

        ready = wait_event(event_dir, {"eureka_ready"}, min(120, max(20, deadline - now())), deadline)
        result["eureka_ready"] = bool(ready)
        if ready:
            result["ready_detail"] = ready.get("detail")
            result["status"] = "PASS"
        else:
            err = wait_event(event_dir, {"eureka_error"}, 3, deadline)
            result["eureka_error"] = err
            result["status"] = "FAIL"
            result["reason"] = "no eureka_ready"
        return 0 if result.get("status") == "PASS" else 1
    finally:
        try:
            logfh.close()
        except Exception:
            pass
        # cleanup
        result["cleanup_start_dev"] = start_dev_stop(tag, offset)
        try:
            proc.wait(timeout=30)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
        # wait kernel/bridge ports free
        for _ in range(20):
            if not listening(KERNEL_PORT) and not listening(BRIDGE_PORT):
                break
            time.sleep(0.5)
        result["post_stop_ports"] = {
            "kernel": listening(KERNEL_PORT),
            "bridge": listening(BRIDGE_PORT),
            "vite": listening(VITE_PORT),
            "cdp": listening(CDP_PORT),
        }
        # owned 冷启守卫若仍存活（脱离进程树的共享 runtime），走单 PID --stop（用户停止等价路径）。
        if result["post_stop_ports"]["kernel"]:
            result["kernel_guard_stop"] = kernel_guard_stop()
            for _ in range(20):
                if not listening(KERNEL_PORT):
                    break
                time.sleep(0.5)
            result["post_stop_ports"]["kernel_after_guard_stop"] = listening(KERNEL_PORT)
        result["avail_mb_end"] = round(avail_mb())
        _write_result(run_dir, result)
        print(json.dumps(result, ensure_ascii=False, indent=2))


def _write_result(run_dir: str, result: dict) -> None:
    try:
        with open(os.path.join(run_dir, "result.json"), "w", encoding="utf-8") as fh:
            json.dump(result, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    rd = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "test_reports", "f43", "robustness3", "e2e_cold")
    sys.exit(main(os.path.abspath(rd)))

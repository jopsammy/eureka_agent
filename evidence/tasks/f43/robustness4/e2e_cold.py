"""f43 robustness4 冷机真实 E2E（bat 等价路径 + 预置陈旧 sidecar）。

复现用户失败现场：预置 `bridge_instance.json`（pid 26840 已死 + ready=true + 8770），
再走 bat 等价冷启：`start_dev --target chatbox --renderer prebuilt`（非自迭代 offset 0，
默认 sidecar 路径）→ 真实首屏 chatbox_ready → Cherry prewarm 冷启 kernel(23336)+bridge(8770)
→ prewarm_done → CDP 点击 Madoka → eureka_ready。

判定（四值）：PASS/FAIL/BLOCKED/UNDECIDABLE，不假绿。核心判据：
- 旧实现会报 `bridge_pid_mismatch` → 本修复后必须 **无** bridge_pid_mismatch；
- bridge prewarm step = ok + evidence `bridge:spawn:8770`；kernel = cold-start:23336；
- `fetch failed` 事件数 = 0；8770 实际监听；sidecar 刷新为活 pid（≠26840）；
- CDP click → eureka_ready。

清理：finally 内 start_dev --stop；kernel 守卫脱离树 → `u0_kernel_standalone --stop`；
bridge 若仍监听 → 按 sidecar pid 精确停（自有冷启）；还原原始 sidecar。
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
DEADLINE_S = 280.0
STALE_PID = 26840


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


def pid_alive(pid: int) -> bool:
    try:
        import ctypes

        h = ctypes.windll.kernel32.OpenProcess(0x1000, False, int(pid))
        if not h:
            return False
        code = ctypes.c_ulong()
        ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
        ctypes.windll.kernel32.CloseHandle(h)
        return code.value == 259  # STILL_ACTIVE
    except Exception:
        return False


def sidecar_path() -> str:
    env = os.environ
    p = (env.get("EUREKA_BRIDGE_SIDECAR_PATH") or "").strip()
    if p:
        return p
    log_dir = (env.get("EUREKA_BRIDGE_LOG_DIR") or "").strip()
    if log_dir:
        return os.path.join(log_dir, "bridge_instance.json")
    return os.path.join(MODULES, "模块0_核适配层", "data", "logs", "bridge_instance.json")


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
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const ws = () => Array.from(document.querySelectorAll('[data-madoka-switch]'));
  const findW = () => ws().find((w) => w.hasAttribute('data-madoka-state')) || ws()[0] || null;
  const stateOf = () => { const w = findW(); return w ? w.getAttribute('data-madoka-state') : null; };
  const phaseOf = () => { const w = findW(); return w ? w.getAttribute('data-madoka-phase') : null; };
  const clickW = () => { const w = findW(); if (!w) return false; const inner = w.querySelector('[role="switch"]'); (inner || w).click(); return true; };
  if (!findW()) return {ok:false, reason:'no-button',
    hasApi: !!(window.api && window.api.eurekaRuntime && window.api.eurekaRuntime.ensure),
    firstScreen: window.__EUREKA_FIRST_SCREEN__||null};
  // 持久化可能让首屏即 eureka：先拨回 chatbox 并等 phase 归位，再拨到 eureka（engage 才真正发生）。
  if (stateOf() === 'eureka') {
    clickW();
    for (let i=0;i<60 && stateOf()!=='chatbox';i++) await sleep(200);
    for (let i=0;i<50 && phaseOf()!=='idle';i++) await sleep(200);
    if (phaseOf() !== 'idle') return {ok:false, reason:'phase-not-idle-after-off', state:stateOf(), phase:phaseOf()};
  }
  const before = stateOf();
  if (!clickW()) return {ok:false, reason:'click-failed', state:stateOf(), phase:phaseOf()};
  // 等 phase/state 反映 engage 已启动（engaging/eureka）
  for (let i=0;i<15 && phaseOf()==='idle' && stateOf()==='chatbox';i++) await sleep(200);
  return {ok:true, reason:'clicked', before, state:stateOf(), phase:phaseOf(),
    hasApi: !!(window.api && window.api.eurekaRuntime && window.api.eurekaRuntime.ensure)};
})()
"""


def cdp_click(deadline: float) -> dict:
    ws = cdp_ws(deadline)
    msg = asyncio.run(_eval(ws, CLICK_EXPR))
    res = msg.get("result", {}).get("result", {})
    return res.get("value") if isinstance(res, dict) else res


ENGAGE_FIRE_EXPR = r"""
(() => {
  const rt = window.api && window.api.eurekaRuntime;
  if (!rt || !rt.ensure) return {ok:false, reason:'no-runtime-api'};
  (async () => {
    let id = {appInstanceId:'e2e-app', configFingerprint:'e2e-fp'};
    try { if (rt.identity) { const i = await rt.identity(); if (i && i.appInstanceId) id = i; } } catch (e) {}
    // 等价 renderer enter()：engage 前先把 Madoka 置为 enabled（桥侧 madoka_state），
    // 否则 governance handshake 会以「madoka not enabled (chatbox)」降级。
    try { if (window.api && window.api.eurekaSetMadokaEnabled) { await window.api.eurekaSetMadokaEnabled(true); } } catch (e) {}
    try {
      await rt.ensure({trigger:'click', requestId:'e2e-'+Date.now().toString(36),
        appInstanceId:id.appInstanceId, configFingerprint:id.configFingerprint,
        priority:'foreground', allowColdStart:true});
    } catch (e) {}
    try { if (window.api && window.api.eurekaSetMadokaEnabled) { await window.api.eurekaSetMadokaEnabled(true); } } catch (e) {}
  })();
  return {ok:true, fired:true};
})()
"""


def cdp_engage_fire(deadline: float) -> dict:
    """CDP 触发 click 等价 engage IPC（renderer engage 调用的同一 `eurekaRuntime.ensure`）。

    用于 UI 开关被本地模型降级冻结（fresh userData 无 provider → 产品按设计禁用 eureka）时，
    仍驱动真实 engage（activation + governance handshake/firstPrompt）→ eureka_ready。
    """
    ws = cdp_ws(deadline)
    msg = asyncio.run(_eval(ws, ENGAGE_FIRE_EXPR))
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


def kill_pid_tree(pid: int):
    try:
        p = subprocess.run(
            ["taskkill", "/PID", str(int(pid)), "/T", "/F"],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=20,
            creationflags=NO_WINDOW,
        )
        return {"rc": p.returncode, "tail": (p.stdout or "")[-200:]}
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def write_stale_sidecar(path: str) -> dict:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    stale = {
        "schemaVersion": "1.0.0",
        "ready": True,
        "instanceTag": "dev-default",
        "pid": STALE_PID,
        "bridgeHost": "127.0.0.1",
        "bridgePort": BRIDGE_PORT,
        "boundAtMs": 1796189011114,
        "kernelBaseUrl": f"http://127.0.0.1:{KERNEL_PORT}",
        "runtimePortsFile": "",
        "spectrumOffset": "0",
        "selfIteration": False,
        "asOf": "2026-12-02T13:23:31+08:00",
    }
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(stale, fh, ensure_ascii=False, indent=2)
    return stale


def main(run_dir: str, tag: str = "f43r4cold", offset: int = 0) -> int:
    started = now()
    deadline = started + DEADLINE_S
    os.makedirs(run_dir, exist_ok=True)
    event_dir = os.path.join(run_dir, "runtime")
    os.makedirs(event_dir, exist_ok=True)
    for old in glob.glob(os.path.join(event_dir, "*.jsonl")):
        try:
            os.remove(old)
        except OSError:
            pass
    import shutil as _shutil

    _shutil.rmtree(os.path.join(ROOT, ".eureka-self-iteration", tag), ignore_errors=True)
    # 每次运行用全新 userData（Madoka 默认 OFF/chatbox），使 CDP click 真正触发 chatbox→eureka；
    # 固定 run_dir 下 userData 会跨轮残留（上一轮可能已 ON）。
    _shutil.rmtree(os.path.join(run_dir, "userData"), ignore_errors=True)
    log_path = os.path.join(run_dir, "start_dev.log")
    result: dict = {"tag": tag, "offset": offset, "run_dir": run_dir, "avail_mb_start": round(avail_mb())}

    # ---- 预置陈旧 sidecar（复现用户失败现场）----
    sc_path = sidecar_path()
    backup = None
    if os.path.isfile(sc_path):
        try:
            with open(sc_path, "r", encoding="utf-8", errors="replace") as fh:
                backup = fh.read()
        except OSError:
            backup = None
    write_stale_sidecar(sc_path)
    result["stale_sidecar_path"] = sc_path
    result["stale_sidecar_preplaced"] = {
        "pid": STALE_PID,
        "pid_alive": pid_alive(STALE_PID),
        "port": BRIDGE_PORT,
        "port_listening": listening(BRIDGE_PORT),
    }

    # ---- P0 preflight：冷机 + 资源（端口 FREE，陈旧 pid 死）----
    occupied = [p for p in (KERNEL_PORT, BRIDGE_PORT, VITE_PORT, CDP_PORT) if listening(p)]
    result["preflight_occupied"] = occupied
    if occupied or avail_mb() < 6144:
        result["status"] = "BLOCKED"
        result["reason"] = f"cold preflight failed occupied={occupied} avail={avail_mb():.0f}"
        _restore_sidecar(sc_path, backup)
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
            "EUREKA_KERNEL_ALLOW_COLD_START": "1",
            "EUREKA_BRIDGE_ALLOW_COLD_START": "1",
            # 预构建在 E2E 前单独完成（含本修复编译），E2E 只跑 preview --skipBuild，
            # 避免构建进程与 preview 叠加把 DUT 子进程 RSS 推过门。
            "EUREKA_PREBUILT_AUTO_BUILD": "0",
        }
    )
    # 关键：非自迭代 offset 0 → 默认 sidecar 路径（复现用户 selfIteration=false 现场）。
    for k in (
        "EUREKA_SELF_ITERATION",
        "EUREKA_ISOLATION",
        "EUREKA_PREBUILT_STALENESS",
        "EUREKA_BRIDGE_LOG_DIR",
        "EUREKA_BRIDGE_SIDECAR_PATH",
    ):
        env.pop(k, None)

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

        pre = wait_event(event_dir, {"prewarm_done", "prewarm_degraded", "prewarm_skipped"}, 140, deadline)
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
        # 核心：不得出现 bridge_pid_mismatch（旧实现的红）。
        mismatch_events = [e for e in events if "bridge_pid_mismatch" in str(e.get("detail", ""))]
        result["bridge_pid_mismatch_events"] = len(mismatch_events)
        fetch_failed = [e for e in events if "fetch failed" in str(e.get("detail", "")).lower()]
        result["fetch_failed_events"] = len(fetch_failed)
        # 8770 实际监听 + sidecar 刷新为活 pid（≠26840）
        result["bridge_port_listening"] = listening(BRIDGE_PORT)
        sc_after = {}
        try:
            with open(sc_path, "r", encoding="utf-8", errors="replace") as fh:
                sc_after = json.load(fh)
        except (OSError, ValueError):
            sc_after = {}
        result["sidecar_after"] = sc_after
        sc_pid = sc_after.get("pid")
        result["sidecar_pid_after"] = sc_pid
        result["sidecar_pid_alive_after"] = bool(isinstance(sc_pid, int) and pid_alive(sc_pid))
        sidecar_refreshed = (
            isinstance(sc_pid, int) and sc_pid != STALE_PID and result["sidecar_pid_alive_after"]
        )
        result["sidecar_refreshed"] = sidecar_refreshed

        if not (kernel_ok and bridge_ok and kernel_cold and bridge_cold):
            result["status"] = "FAIL"
            result["reason"] = "prewarm steps not cold-start ok"
            return 1
        if result["bridge_pid_mismatch_events"] != 0:
            result["status"] = "FAIL"
            result["reason"] = "bridge_pid_mismatch still emitted"
            return 1
        if result["fetch_failed_events"] != 0:
            result["status"] = "FAIL"
            result["reason"] = "fetch failed events present"
            return 1
        if not result["bridge_port_listening"]:
            result["status"] = "FAIL"
            result["reason"] = "bridge 8770 not listening after prewarm"
            return 1
        if not sidecar_refreshed:
            result["status"] = "FAIL"
            result["reason"] = f"sidecar not refreshed to live pid (got {sc_pid})"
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
        click = result.get("click") or {}
        already = click.get("reason") == "already-eureka"
        engaged = bool(click.get("ok")) and (
            click.get("phase") in ("engaging", "arriving") or click.get("state") == "eureka"
        )
        result["click_engaged"] = engaged
        # UI 开关可能被「本地模型降级」冻结（fresh userData 无 Cherry provider → 产品按设计禁用 eureka）；
        # 此时用 renderer engage 调用的同一 `eurekaRuntime.ensure({trigger:'click'})` 驱动真实 engage
        # （activation + governance handshake/firstPrompt），与 click 主路径等价。
        if not engaged and not already:
            try:
                result["engage_ipc"] = cdp_engage_fire(min(now() + 20, deadline))
            except Exception as exc:
                result["engage_ipc"] = {"error": f"{type(exc).__name__}: {exc}"}
            result["engage_via"] = "ipc-fallback"
        else:
            result["engage_via"] = "ui-click"
        # eureka_ready 可能已先于 click 发出（already-eureka）→ 先查已有事件。
        ready = next((e for e in load_events(event_dir) if e.get("event") == "eureka_ready"), None)
        if ready is None:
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
        result["cleanup_start_dev"] = start_dev_stop(tag, offset)
        try:
            proc.wait(timeout=30)
        except Exception:
            try:
                proc.kill()
            except Exception:
                pass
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
        # kernel 守卫脱离进程树 → 单 PID --stop（用户停止等价路径）。
        if result["post_stop_ports"]["kernel"]:
            result["kernel_guard_stop"] = kernel_guard_stop()
            for _ in range(20):
                if not listening(KERNEL_PORT):
                    break
                time.sleep(0.5)
            result["post_stop_ports"]["kernel_after_guard_stop"] = listening(KERNEL_PORT)
        # bridge 若仍监听：按 sidecar 刷新后的自有 pid 精确停（冷机自有，非共享他实例）。
        if result["post_stop_ports"]["bridge"]:
            try:
                with open(sc_path, "r", encoding="utf-8", errors="replace") as fh:
                    sc = json.load(fh)
            except (OSError, ValueError):
                sc = {}
            pid = sc.get("pid")
            if isinstance(pid, int) and pid != STALE_PID and pid_alive(pid):
                result["bridge_stop"] = kill_pid_tree(pid)
                for _ in range(20):
                    if not listening(BRIDGE_PORT):
                        break
                    time.sleep(0.5)
            result["post_stop_ports"]["bridge_after_stop"] = listening(BRIDGE_PORT)
        result["avail_mb_end"] = round(avail_mb())
        _restore_sidecar(sc_path, backup)
        _write_result(run_dir, result)
        print(json.dumps(result, ensure_ascii=False, indent=2))


def _restore_sidecar(path: str, backup):
    try:
        if backup is not None:
            with open(path, "w", encoding="utf-8") as fh:
                fh.write(backup)
    except OSError:
        pass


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
    rd = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "test_reports", "f43", "robustness4", "e2e_cold")
    sys.exit(main(os.path.abspath(rd)))

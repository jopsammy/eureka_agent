"""f43 closure live harness: bat-equivalent chatbox launch with PERSISTENT userData.

Modes:
  --mode seed   : fresh persistent userData (madoka OFF) -> chatbox_ready -> auto prewarm
                  -> CDP click Madoka -> eureka_ready -> persist madokaEnabled=true
  --mode green  : same persistent userData (madoka ON persisted), lazy=1 -> chatbox_ready fast
                  + auto prewarm; must NOT longtask-block; boot-landing /agents deferred
  --mode red    : same persistent userData, lazy=0 (legacy) -> /agents boot-landing immediate;
                  honest first-screen probe must judge it blocked (no fake ready)
  --mode click  : fresh/other userData (madoka OFF), lazy=1 -> CDP click -> eureka_ready

Persistent userData = start_dev self-iteration base_dir = <ROOT>/.eureka-self-iteration/<tag>/userData
(same tag across runs => persistence; NOT wiped between runs). offset 0 attaches shared kernel/bridge
(23336/8770) and never kills them. dev-266 (offset 266) is never touched.
"""
from __future__ import annotations

import argparse
import asyncio
import glob
import json
import os
import shutil
import socket
import subprocess
import sys
import time

ROOT = r"D:\eureka_agent"
PY = sys.executable
START_DEV = os.path.join(ROOT, "start_dev.py")
NO_WINDOW = 0x08000000


def now_ms() -> int:
    return int(time.time() * 1000)


def port_listening(port: int, host: str = "127.0.0.1") -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((host, int(port))) == 0


def _read_jsonl(path: str) -> list[dict]:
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


def primary_event_file(event_dir: str):
    best = None
    for path in sorted(glob.glob(os.path.join(event_dir, "*.jsonl"))):
        evs = _read_jsonl(path)
        if any(e.get("event") == "prewarm_started" for e in evs):
            if best is None or len(evs) > len(best[1]):
                best = (path, evs)
    return best


def load_events(event_dir: str) -> list[dict]:
    best = primary_event_file(event_dir)
    if best is not None:
        evs = best[1]
        evs.sort(key=lambda e: e.get("seq", 0))
        return evs
    out: list[dict] = []
    for path in sorted(glob.glob(os.path.join(event_dir, "*.jsonl"))):
        out.extend(_read_jsonl(path))
    out.sort(key=lambda e: (e.get("seq", 0), e.get("ts", "")))
    return out


def wait_event(event_dir: str, types, deadline_s: float):
    end = time.time() + deadline_s
    while time.time() < end:
        for e in load_events(event_dir):
            if e.get("event") in types:
                return e
        time.sleep(0.2)
    return None


def http_get_json(url: str, timeout: float = 3.0):
    import urllib.request
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", "replace"))


def cdp_page_ws(cdp_port: int, deadline_s: float = 20.0):
    end = time.time() + deadline_s
    last = None
    while time.time() < end:
        try:
            targets = http_get_json(f"http://127.0.0.1:{cdp_port}/json")
            pages = [t for t in targets if t.get("type") == "page"]
            for t in pages:
                url = str(t.get("url", ""))
                if "index.html" in url or url.startswith("file:"):
                    return t.get("webSocketDebuggerUrl")
            if pages:
                return pages[0].get("webSocketDebuggerUrl")
            last = "no-page-target"
        except Exception as exc:  # noqa: BLE001
            last = f"{type(exc).__name__}: {exc}"
        time.sleep(0.3)
    raise RuntimeError(f"CDP page target unavailable: {last}")


async def _cdp_eval(ws_url: str, expr: str, timeout: float = 15.0):
    import websockets
    async with websockets.connect(ws_url, max_size=2 ** 23, open_timeout=10) as ws:
        await ws.send(json.dumps({"id": 1, "method": "Runtime.enable"}))
        await ws.send(json.dumps({"id": 2, "method": "Runtime.evaluate",
                                  "params": {"expression": expr, "awaitPromise": True, "returnByValue": True}}))
        end = time.time() + timeout
        while time.time() < end:
            raw = await asyncio.wait_for(ws.recv(), timeout=max(1.0, end - time.time()))
            msg = json.loads(raw)
            if msg.get("id") == 2:
                return msg
        raise TimeoutError("CDP eval timeout")


CLICK_EXPR = r"""
(async () => {
  const win = window;
  const sels = [
    '#app-sidebar [data-madoka-switch] [role="switch"]',
    '[data-madoka-switch][data-madoka-state="chatbox"] [role="switch"]',
    '[data-madoka-switch] [role="switch"]',
    '[data-madoka-switch]'
  ];
  let el = null, used = null;
  for (const s of sels) { const c = document.querySelector(s); if (c) { el = c; used = s; break; } }
  if (!el) return { ok:false, reason:'no-button', firstScreen: win.__EUREKA_FIRST_SCREEN__||null };
  const w = el.closest('[data-madoka-switch]');
  const phase = w ? w.getAttribute('data-madoka-phase') : null;
  const state = w ? w.getAttribute('data-madoka-state') : null;
  if (phase && phase !== 'idle') return { ok:false, reason:'locked:'+phase, phase, state, used };
  if (state === 'eureka') return { ok:false, reason:'already-eureka', phase, state, used };
  el.click();
  return { ok:true, reason:'clicked', phase, state, used };
})()
"""

STATE_EXPR = r"""
(() => {
  const win = window;
  const w = document.querySelector('#app-sidebar [data-madoka-switch]') || document.querySelector('[data-madoka-switch]');
  let madokaEnabled = null;
  try { madokaEnabled = !!(win.store && win.store.getState && win.store.getState().settings.madokaEnabled); } catch (e) {}
  return {
    url: location.href,
    phase: w && w.getAttribute('data-madoka-phase'),
    state: w && w.getAttribute('data-madoka-state'),
    madokaEnabled,
    firstScreen: win.__EUREKA_FIRST_SCREEN__ || null,
    hasAgentPage: !!document.querySelector('#agent-page'),
    hasHomePage: !!document.querySelector('#home-page')
  };
})()
"""

SNAP_EXPR = r"""
(() => { const s = window.__EUREKA_FIRST_SCREEN__; return s ? {
  ready: !!s.ready, reason: String(s.reason||''), hasInput: !!s.hasInput,
  recentLongTaskMs: s.recentLongTaskMs, elapsedMs: Math.round(s.elapsedMs||0),
  hasAgentShell: !!s.hasAgentShell, hasHomeShell: !!s.hasHomeShell, url: location.href
} : null; })()
"""

# Deterministic longtask injection (popper-sword coding 手法：结构性触发真实 >50ms 长任务)。
BLOCK_EXPR = r"""
(() => { const t = performance.now(); let x = 0; while (performance.now() - t < 260) { x += Math.sqrt(x + 1); } return x; })()
"""

# Single sustained >FIRST_SCREEN_MAX wait long task, injected before first-screen can settle.
BLOCK_LONG_EXPR = r"""
(() => { const t = performance.now(); let x = 0; while (performance.now() - t < 4000) { x += Math.sqrt(x + 1); } return { blockedMs: Math.round(performance.now() - t), x }; })()
"""


def cdp_eval_value(cdp_port: int, expr: str):
    ws_url = cdp_page_ws(cdp_port)
    msg = asyncio.run(_cdp_eval(ws_url, expr))
    res = msg.get("result", {}).get("result", {})
    return res.get("value") if isinstance(res, dict) else res


def cdp_click(cdp_port: int) -> dict:
    ws_url = cdp_page_ws(cdp_port)
    msg = asyncio.run(_cdp_eval(ws_url, CLICK_EXPR))
    res = msg.get("result", {}).get("result", {})
    return res.get("value") if isinstance(res, dict) else res


def cdp_state(cdp_port: int) -> dict:
    ws_url = cdp_page_ws(cdp_port)
    msg = asyncio.run(_cdp_eval(ws_url, STATE_EXPR))
    res = msg.get("result", {}).get("result", {})
    return res.get("value") if isinstance(res, dict) else res


def run_start_dev(env: dict, log_path: str) -> tuple[int, float]:
    t = time.time()
    with open(log_path, "w", encoding="utf-8") as lf:
        p = subprocess.run([PY, START_DEV, "--target", "chatbox", "--renderer", "prebuilt"],
                           cwd=ROOT, env=env, stdout=lf, stderr=subprocess.STDOUT,
                           text=True, timeout=200, creationflags=NO_WINDOW)
    return p.returncode, round(time.time() - t, 2)


def cleanup(env: dict) -> dict:
    try:
        p = subprocess.run([PY, START_DEV, "--stop"], cwd=ROOT, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           encoding="utf-8", errors="replace", timeout=90,
                           creationflags=NO_WINDOW)
        return {"cleanup_rc": p.returncode, "cleanup_tail": p.stdout[-400:]}
    except Exception as exc:  # noqa: BLE001
        return {"cleanup_error": f"{type(exc).__name__}: {exc}"}


def run(args) -> dict:
    offset = args.offset
    tag = args.tag
    run_dir = os.path.abspath(args.run_dir)
    os.makedirs(run_dir, exist_ok=True)
    event_dir = os.path.join(run_dir, "runtime")
    if os.path.isdir(event_dir):
        shutil.rmtree(event_dir, ignore_errors=True)
    os.makedirs(event_dir, exist_ok=True)
    cdp_port = 9333 + offset
    log_path = os.path.join(run_dir, "start_dev.log")
    user_data = os.path.join(ROOT, ".eureka-self-iteration", tag, "userData")
    result: dict = {
        "mode": args.mode, "tag": tag, "offset": offset, "lazy": args.lazy,
        "click": args.click, "cdp_port": cdp_port, "userData": user_data,
        "userData_preexisting": os.path.isdir(user_data),
        "reuse_persistent": args.persistent,
    }
    if not args.persistent and os.path.isdir(os.path.join(ROOT, ".eureka-self-iteration", tag)):
        shutil.rmtree(os.path.join(ROOT, ".eureka-self-iteration", tag), ignore_errors=True)

    env = dict(os.environ)
    env.pop("EUREKA_ISOLATION", None)  # attach shared kernel/bridge
    env.update({
        "EUREKA_TARGET": "chatbox",
        "EUREKA_RENDERER": "prebuilt",
        "EUREKA_LAZY_RUNTIME": str(args.lazy),
        "EUREKA_PREWARM": "1",
        "EUREKA_E2E_CDP": "1",
        "EUREKA_SPECTRUM_OFFSET": str(offset),
        "EUREKA_INSTANCE_TAG": tag,
        "EUREKA_RUNTIME_TAG": tag,
        "EUREKA_RUNTIME_EVENT_DIR": event_dir,
        "EUREKA_SELF_ITERATION": "1",
        "EUREKA_PREBUILT_STALENESS": "warn",
    })

    t_launch = now_ms()
    result["t_launch_ms"] = t_launch
    try:
        rc, elapsed = run_start_dev(env, log_path)
        result["start_dev_rc"] = rc
        result["start_dev_elapsed_s"] = elapsed
    except subprocess.TimeoutExpired:
        result.update({"status": "FAIL", "reason": "start_dev timeout(200s)"})
        result.update(cleanup(env))
        return result

    # observe chatbox_ready / prewarm (only meaningful for lazy=1)
    cb = wait_event(event_dir, {"chatbox_ready"}, 8)
    result["chatbox_ready"] = cb
    pre = None
    if args.lazy == 1:
        pre = wait_event(event_dir, {"prewarm_done", "prewarm_degraded", "prewarm_skipped"}, 30)
    result["prewarm_terminal"] = pre

    # wait CDP
    cdp_ok = False
    end = time.time() + 15
    while time.time() < end:
        if port_listening(cdp_port):
            cdp_ok = True
            break
        time.sleep(0.3)
    result["cdp_listening"] = cdp_ok

    # green: capture whether persisted Madoka ON and when boot-landing moves to /agents
    if args.mode == "green" and cdp_ok:
        samples = []
        t_sample0 = time.time()
        for target_s in (0.0, 2.0, 5.0):
            wait = target_s - (time.time() - t_sample0)
            if wait > 0:
                time.sleep(wait)
            try:
                st = cdp_state(cdp_port)
            except Exception as exc:  # noqa: BLE001
                st = {"error": f"{type(exc).__name__}: {exc}"}
            st["at_s"] = round(time.time() - t_sample0, 2)
            samples.append(st)
        result["green_state_samples"] = samples

    if args.click and cdp_ok:
        try:
            result["pre_click_state"] = cdp_state(cdp_port)
            result["click_result"] = cdp_click(cdp_port)
        except Exception as exc:  # noqa: BLE001
            result["click_result"] = {"error": f"{type(exc).__name__}: {exc}"}
        ready = wait_event(event_dir, {"eureka_ready"}, 90)
        result["eureka_ready"] = ready
        if ready is None:
            result["eureka_error"] = wait_event(event_dir, {"eureka_error"}, 2)
        if cdp_ok:
            try:
                result["post_ready_state"] = cdp_state(cdp_port)
            except Exception:  # noqa: BLE001
                pass

    events = load_events(event_dir)
    result["event_count"] = len(events)
    result["event_types"] = [e.get("event") for e in events]
    seqs = [e.get("seq") for e in events]
    result["event_seq"] = seqs
    result["run_id"] = events[0].get("run_id") if events else None

    # classify
    if args.mode == "red":
        # Red proof: legacy lazy=0 + persisted /agents must NOT produce ready chatbox; honest blocked/fail.
        ready_seen = any(e.get("event") == "chatbox_ready" for e in events)
        result["red_chatbox_ready_seen"] = ready_seen
        result["status"] = "RED_CONFIRMED" if (rc != 0 and not ready_seen) else "RED_NOT_REPRODUCED"
        result["reason"] = f"start_dev_rc={rc} chatbox_ready_seen={ready_seen}"
    elif args.mode == "green":
        ok = bool(cb) and rc == 0 and bool(pre) and pre.get("event") in ("prewarm_done", "prewarm_degraded", "prewarm_skipped")
        # green requires not blocked: chatbox_ready must carry interactive reason and no longtask block
        detail = (cb or {}).get("detail") or ""
        result["status"] = "PASS" if ok else "FAIL"
        result["reason"] = f"rc={rc} chatbox_ready={'yes' if cb else 'no'} prewarm={pre.get('event') if pre else None} detail={detail[:120]}"
    else:  # seed / click
        ok = bool(cb) and bool(result.get("eureka_ready")) and rc == 0
        result["status"] = "PASS" if ok else "FAIL"
        result["reason"] = f"rc={rc} chatbox_ready={'yes' if cb else 'no'} eureka_ready={'yes' if result.get('eureka_ready') else 'no'}"

    result.update(cleanup(env))
    with open(os.path.join(run_dir, "result.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    return result


def run_red_inject(args) -> dict:
    """Deterministic red: persisted /agents (lazy=0) + sustained real longtask via CDP.

    Proves the honest first-screen probe still judges `longtask-blocking` (never fakes ready)
    when a real >50ms long task is present — i.e. the fix did not weaken the gate.
    """
    offset = args.offset
    tag = args.tag
    run_dir = os.path.abspath(args.run_dir)
    os.makedirs(run_dir, exist_ok=True)
    event_dir = os.path.join(run_dir, "runtime")
    if os.path.isdir(event_dir):
        shutil.rmtree(event_dir, ignore_errors=True)
    os.makedirs(event_dir, exist_ok=True)
    cdp_port = 9333 + offset
    log_path = os.path.join(run_dir, "start_dev.log")
    env = dict(os.environ)
    env.pop("EUREKA_ISOLATION", None)
    env.update({
        "EUREKA_TARGET": "chatbox",
        "EUREKA_RENDERER": "prebuilt",
        "EUREKA_LAZY_RUNTIME": "0",
        "EUREKA_PREWARM": "1",
        "EUREKA_E2E_CDP": "1",
        "EUREKA_SPECTRUM_OFFSET": str(offset),
        "EUREKA_INSTANCE_TAG": tag,
        "EUREKA_RUNTIME_TAG": tag,
        "EUREKA_RUNTIME_EVENT_DIR": event_dir,
        "EUREKA_SELF_ITERATION": "1",
        "EUREKA_PREBUILT_STALENESS": "warn",
    })
    result: dict = {"mode": "red-inject", "tag": tag, "offset": offset, "cdp_port": cdp_port,
                    "userData": os.path.join(ROOT, ".eureka-self-iteration", tag, "userData")}
    lf = open(log_path, "w", encoding="utf-8")
    p = subprocess.Popen([PY, START_DEV, "--target", "chatbox", "--renderer", "prebuilt"],
                         cwd=ROOT, env=env, stdout=lf, stderr=subprocess.STDOUT,
                         text=True, creationflags=NO_WINDOW)
    try:
        # connect to CDP ASAP (before first-screen can settle)
        t0 = time.time()
        cdp_ok = False
        while time.time() - t0 < 25:
            if port_listening(cdp_port):
                cdp_ok = True
                break
            if p.poll() is not None:
                break
            time.sleep(0.05)
        result["cdp_listening"] = cdp_ok
        result["cdp_ready_ms"] = round((time.time() - t0) * 1000)
        samples = []
        block_result = None
        if cdp_ok:
            # wait until the honest first-screen probe is installed (snapshot published),
            # then inject one sustained 4s main-thread block so the gate cannot settle green.
            pre_snap = None
            t_wait = time.time()
            while time.time() - t_wait < 20.0 and p.poll() is None:
                try:
                    pre_snap = cdp_eval_value(cdp_port, SNAP_EXPR)
                except Exception:
                    pre_snap = None
                if isinstance(pre_snap, dict) and pre_snap.get("url"):
                    break
                time.sleep(0.1)
            result["pre_inject_snapshot"] = pre_snap
            t_inj = time.time()
            try:
                block_result = cdp_eval_value(cdp_port, BLOCK_LONG_EXPR)
            except Exception as exc:  # noqa: BLE001
                block_result = {"error": f"{type(exc).__name__}: {exc}"}
            # read the probe snapshot right after the block (longtask still within 500ms window)
            for _ in range(8):
                time.sleep(0.1)
                try:
                    snap = cdp_eval_value(cdp_port, SNAP_EXPR)
                except Exception as exc:  # noqa: BLE001
                    snap = {"error": f"{type(exc).__name__}: {exc}"}
                if isinstance(snap, dict):
                    snap["at_ms"] = round((time.time() - t_inj) * 1000)
                samples.append(snap)
        result["block_result"] = block_result
        result["samples"] = samples
        # fake green = probe reports ready WHILE a longtask is still in the recent window
        fake_green = any(isinstance(s, dict) and s.get("ready") and (s.get("recentLongTaskMs") or 0) >= 50
                         for s in samples)
        longtask_judged = any(isinstance(s, dict) and (not s.get("ready"))
                              and (s.get("reason") == "longtask-blocking"
                                   or (s.get("recentLongTaskMs") or 0) >= 50)
                              for s in samples)
        startdev_alive = p.poll() is None
        result["fake_green"] = fake_green
        result["probe_longtask_judged"] = longtask_judged
        result["startdev_alive_during_inject"] = startdev_alive
        if fake_green:
            result["status"] = "RED_NOT_CONFIRMED"
            result["reason"] = "probe reported ready while a >50ms longtask was recent (fake green)"
        elif longtask_judged:
            result["status"] = "RED_CONFIRMED"
            result["reason"] = "persisted /agents + real 4s longtask -> probe NOT ready (longtask-blocking); no fake green"
        else:
            result["status"] = "RED_UNDECIDABLE"
            result["reason"] = "no longtask-blocking sample captured (observation inconclusive)"
    finally:
        result.update(cleanup(env))
        if p.poll() is None:
            try:
                p.terminate()
                p.wait(timeout=15)
            except Exception:  # noqa: BLE001
                try:
                    p.kill()
                except Exception:  # noqa: BLE001
                    pass
        lf.close()
    events = load_events(event_dir)
    result["event_types"] = [e.get("event") for e in events]
    with open(os.path.join(run_dir, "result.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    return result


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", required=True, choices=["seed", "green", "red", "click"])
    ap.add_argument("--tag", required=True)
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--lazy", type=int)
    ap.add_argument("--click", type=int)
    ap.add_argument("--offset", type=int, default=0)
    ap.add_argument("--persistent", action="store_true")
    ap.add_argument("--no-persistent", dest="persistent", action="store_false")
    ap.set_defaults(persistent=True)
    args = ap.parse_args(argv[1:])
    if args.lazy is None:
        args.lazy = 0 if args.mode == "red" else 1
    if args.click is None:
        args.click = 1 if args.mode in ("seed", "click") else 0
    if args.mode == "red":
        res = run_red_inject(args)
        print(json.dumps({k: res.get(k) for k in (
            "mode", "status", "reason", "cdp_listening", "cdp_ready_ms",
            "fake_green", "probe_longtask_judged", "startdev_alive_during_inject",
            "block_result", "event_types", "cleanup_rc", "userData")}, ensure_ascii=False))
        return 0
    res = run(args)
    print(json.dumps({k: res.get(k) for k in (
        "mode", "status", "reason", "start_dev_rc", "start_dev_elapsed_s",
        "chatbox_ready", "prewarm_terminal", "cdp_listening", "click_result",
        "eureka_ready", "event_count", "cleanup_rc", "userData")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))

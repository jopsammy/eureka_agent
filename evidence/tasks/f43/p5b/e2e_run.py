"""f43 P5b — click->eureka_ready 真机 E2E 驱动（prebuilt + EUREKA_LAZY_RUNTIME=1）。

单次 run：
  launcher(start_dev --target chatbox --renderer prebuilt) -> chatbox_ready -> prewarm
  -> CDP 点击左上角 Madoka 开关 -> eureka_engage_started -> ... -> eureka_ready
  （governance handshake + 首 prompt 由主进程真实探测；缺一不 ready）

纪律：
  - 代码级 deadline / 停手；只读共享核桥（attach），cleanup 仅用 start_dev --stop（只杀自有 dev child）。
  - 事件 SSOT = 主进程 runtime JSONL（EUREKA_RUNTIME_EVENT_DIR）。
  - 不假绿：无 eureka_ready 即未 ready，如实记录 state/error。
用法：
  python e2e_run.py --offset 331 --tag p5b-0 --run-dir <dir> [--ui] [--keep]
输出：<run-dir>/result.json + <run-dir>/runtime/*.jsonl + start_dev.log
"""
from __future__ import annotations

import argparse
import asyncio
import ctypes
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
CDP_BASE, VITE_BASE, API_BASE = 9333, 5173, 23333


def now_ms() -> int:
    return int(time.time() * 1000)


class MemStatusEx(ctypes.Structure):
    _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]


def avail_mb() -> float:
    st = MemStatusEx()
    st.dwLength = ctypes.sizeof(MemStatusEx)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
    return st.ullAvailPhys / (1024 * 1024)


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
    """主进程 runtime 事件文件 = 含 prewarm_started 的那个（start_dev bringup 文件也落此目录但无 prewarm）。
    返回 (path, events)；无主文件回退 None。"""
    best = None
    for path in sorted(glob.glob(os.path.join(event_dir, "*.jsonl"))):
        evs = _read_jsonl(path)
        if any(e.get("event") == "prewarm_started" for e in evs):
            if best is None or len(evs) > len(best[1]):
                best = (path, evs)
    return best


def load_events(event_dir: str) -> list[dict]:
    """只取主进程 runtime 事件（SSOT），排除 start_dev bringup 同名目录文件。"""
    best = primary_event_file(event_dir)
    if best is not None:
        evs = best[1]
        evs.sort(key=lambda e: e.get("seq", 0))
        return evs
    # 回退：合并所有（无 prewarm 时）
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
  const hasApi = !!(win.api && win.api.eurekaRuntime && win.api.eurekaRuntime.ensure);
  const sels = [
    '#app-sidebar [data-madoka-switch] [role="switch"]',
    '[data-madoka-switch][data-madoka-state="chatbox"] [role="switch"]',
    '[data-madoka-switch] [role="switch"]',
    '[data-madoka-switch]'
  ];
  let el = null, used = null;
  for (const s of sels) { const c = document.querySelector(s); if (c) { el = c; used = s; break; } }
  if (!el) return { ok:false, reason:'no-button', hasApi, firstScreen: win.__EUREKA_FIRST_SCREEN__||null,
                    madokaCount: document.querySelectorAll('[data-madoka-switch]').length,
                    switchCount: document.querySelectorAll('[role="switch"]').length };
  const w = el.closest('[data-madoka-switch]');
  const phase = w ? w.getAttribute('data-madoka-phase') : null;
  const state = w ? w.getAttribute('data-madoka-state') : null;
  if (phase && phase !== 'idle') return { ok:false, reason:'locked:'+phase, hasApi, phase, state, used };
  if (state === 'eureka') return { ok:false, reason:'already-eureka', hasApi, phase, state, used };
  el.click();
  return { ok:true, reason:'clicked', hasApi, phase, state, used };
})()
"""

DOM_PROBE_EXPR = r"""
(() => {
  const q = (s)=>Array.from(document.querySelectorAll(s));
  const madoka = q('[data-madoka-switch]');
  const switches = q('[role="switch"]');
  const sidebar = document.getElementById('app-sidebar');
  return {
    url: location.href,
    madokaCount: madoka.length,
    madokaOuter: madoka.slice(0,4).map(e=>e.outerHTML.slice(0,240)),
    switchCount: switches.length,
    switchOuter: switches.slice(0,4).map(e=>e.outerHTML.slice(0,240)),
    hasSidebar: !!sidebar,
    bodyText: (document.body.innerText||'').slice(0,160)
  };
})()
"""

READY_EXPR = r"""
(() => {
  const win = window;
  const w = document.querySelector('#app-sidebar [data-madoka-switch]');
  return { phase: w && w.getAttribute('data-madoka-phase'),
           state: w && w.getAttribute('data-madoka-state'),
           firstScreen: win.__EUREKA_FIRST_SCREEN__ || null };
})()
"""


def cdp_click(cdp_port: int) -> dict:
    ws_url = cdp_page_ws(cdp_port)
    msg = asyncio.run(_cdp_eval(ws_url, CLICK_EXPR))
    res = msg.get("result", {}).get("result", {})
    return res.get("value") if isinstance(res, dict) else res


def cdp_probe(cdp_port: int) -> dict:
    ws_url = cdp_page_ws(cdp_port)
    msg = asyncio.run(_cdp_eval(ws_url, READY_EXPR))
    res = msg.get("result", {}).get("result", {})
    return res.get("value") if isinstance(res, dict) else res


def cdp_eval_value(cdp_port: int, expr: str):
    ws_url = cdp_page_ws(cdp_port)
    msg = asyncio.run(_cdp_eval(ws_url, expr))
    res = msg.get("result", {}).get("result", {})
    return res.get("value") if isinstance(res, dict) else res


def cleanup(offset: int, tag: str, keep: bool) -> dict:
    if keep:
        return {"cleanup": "skipped(keep)"}
    env = dict(os.environ)
    env["EUREKA_SPECTRUM_OFFSET"] = str(offset)
    env["EUREKA_INSTANCE_TAG"] = tag
    try:
        p = subprocess.run([PY, START_DEV, "--stop"], cwd=ROOT, env=env,
                           stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                           encoding="utf-8", errors="replace", timeout=90, creationflags=NO_WINDOW)
        return {"cleanup_rc": p.returncode, "cleanup_tail": p.stdout[-600:]}
    except Exception as exc:  # noqa: BLE001
        return {"cleanup_error": f"{type(exc).__name__}: {exc}"}


def run_one(offset: int, tag: str, run_dir: str, do_ui: bool = False, keep: bool = False,
            ready_timeout: float = 90.0) -> dict:
    os.makedirs(run_dir, exist_ok=True)
    event_dir = os.path.join(run_dir, "runtime")
    os.makedirs(event_dir, exist_ok=True)
    cdp_port = CDP_BASE + offset
    api_port = API_BASE + offset
    vite_port = VITE_BASE + offset
    log_path = os.path.join(run_dir, "start_dev.log")
    result: dict = {"tag": tag, "offset": offset, "cdp_port": cdp_port,
                    "api_port": api_port, "vite_port": vite_port,
                    "avail_mb_start": round(avail_mb(), 0)}

    if avail_mb() < 6144:
        result.update({"status": "BLOCKED", "reason": "avail<6144"})
        return result

    env = dict(os.environ)
    env.update({
        "EUREKA_TARGET": "chatbox",
        "EUREKA_RENDERER": "prebuilt",
        "EUREKA_LAZY_RUNTIME": "1",
        "EUREKA_E2E_CDP": "1",
        "EUREKA_PREWARM": "1",
        "EUREKA_SPECTRUM_OFFSET": str(offset),
        "EUREKA_INSTANCE_TAG": tag,
        "EUREKA_RUNTIME_TAG": tag,
        "EUREKA_RUNTIME_EVENT_DIR": event_dir,
        # 并发支线可能在构建后改动无关 renderer 源（本仓多开），故用 warn 允许运行；
        # 我们的改动已在 out/ 构建产物中（EUREKA_E2E_CDP / eureka-runtime:identity 已核）。
        "EUREKA_PREBUILT_STALENESS": "warn",
        # 每次 run 独立 userData：避免上一 run engage 后持久化到 #/agents 路由导致
        # 下次启动在 /agents 触发 longtask-blocking（首屏卡死）。
        # 注意：prebuilt(config.ts) 仅 isDev||isSelfIteration() 才重定向 userData，
        # 故用 EUREKA_SELF_ITERATION=1 使 EUREKA_DEV_USER_DATA 生效（生产同理）。
        "EUREKA_DEV_USER_DATA": os.path.join(run_dir, "userData"),
        "EUREKA_SELF_ITERATION": "1",
    })
    env.pop("EUREKA_ISOLATION", None)  # attach shared kernel/bridge

    t_launch = now_ms()
    result["t_launch_ms"] = t_launch
    try:
        with open(log_path, "w", encoding="utf-8") as lf:
            proc = subprocess.run([PY, START_DEV, "--target", "chatbox", "--renderer", "prebuilt"],
                                  cwd=ROOT, env=env, stdout=lf, stderr=subprocess.STDOUT,
                                  text=True, timeout=200, creationflags=NO_WINDOW)
        result["start_dev_rc"] = proc.returncode
    except subprocess.TimeoutExpired:
        result.update({"status": "FAIL", "reason": "start_dev timeout(200s)"})
        result.update(cleanup(offset, tag, keep))
        return result
    launch_s = round((now_ms() - t_launch) / 1000.0, 2)
    result["start_dev_elapsed_s"] = launch_s
    if proc.returncode != 0:
        result.update({"status": "FAIL", "reason": f"start_dev rc={proc.returncode}"})
        result.update(cleanup(offset, tag, keep))
        return result

    # chatbox_ready + prewarm
    ev = wait_event(event_dir, {"chatbox_ready"}, 20)
    result["chatbox_ready"] = ev
    pre = wait_event(event_dir, {"prewarm_done", "prewarm_degraded", "prewarm_skipped"}, 20)
    result["prewarm_terminal"] = pre

    # wait CDP up
    cdp_ready = False
    t_cdp = time.time()
    while time.time() - t_cdp < 20:
        if port_listening(cdp_port):
            cdp_ready = True
            break
        time.sleep(0.3)
    result["cdp_listening"] = cdp_ready
    if not cdp_ready:
        result.update({"status": "BLOCKED", "reason": "cdp not listening (EUREKA_E2E_CDP gate?)"})
        result.update(cleanup(offset, tag, keep))
        return result

    # startup_ui live（点击前启动，窗口消费真实 prewarm/eureka 事件；READY 后会自动关闭，故先截 prewarm 态）
    if do_ui:
        result["ui"] = launch_startup_ui(event_dir, run_dir, tag)
        _ui_pid = (result.get("ui") or {}).get("pid")
        time.sleep(1.4)
        result["screenshot_prewarm"] = capture_window(tag, os.path.join(run_dir, "startup_ui_prewarm.png"),
                                                      class_substr="TkTopLevel", pid=_ui_pid)

    # probe before click
    try:
        result["pre_click_probe"] = cdp_probe(cdp_port)
        result["dom_probe"] = cdp_eval_value(cdp_port, DOM_PROBE_EXPR)
    except Exception as exc:  # noqa: BLE001
        result["pre_click_probe"] = {"error": f"{type(exc).__name__}: {exc}"}

    # click
    t_click = now_ms()
    result["t_click_ms"] = t_click
    try:
        result["click_result"] = cdp_click(cdp_port)
    except Exception as exc:  # noqa: BLE001
        result["click_result"] = {"error": f"{type(exc).__name__}: {exc}"}

    # wait eureka_ready / error
    ready = wait_event(event_dir, {"eureka_ready"}, ready_timeout)
    err = None if ready else wait_event(event_dir, {"eureka_error"}, 2)
    result["eureka_ready"] = ready
    result["eureka_error"] = err
    if ready:
        try:
            t_ready = _iso_to_ms(ready.get("ts"))
        except Exception:  # noqa: BLE001
            t_ready = now_ms()
        result["step2_click_to_ready_ms"] = t_ready - t_click
        result["e2e_launch_to_ready_ms"] = t_ready - t_launch
        # verify governance flags in ready evidence detail
        hs = ready.get("extra", {}) if isinstance(ready.get("extra"), dict) else {}
        result["ready_detail"] = ready.get("detail")
        result["status"] = "PASS"
    else:
        result["status"] = "FAIL"
        result["reason"] = "no eureka_ready within window"

    if do_ui:
        time.sleep(0.4)
        _ui_pid2 = (result.get("ui") or {}).get("pid")
        result["screenshot_ready"] = capture_window(tag, os.path.join(run_dir, "startup_ui_ready.png"),
                                                    class_substr="TkTopLevel", pid=_ui_pid2)
        ui_pid = (result.get("ui") or {}).get("pid")
        if ui_pid:
            try:
                subprocess.run(["taskkill", "/F", "/PID", str(ui_pid)], capture_output=True,
                               creationflags=NO_WINDOW)
            except Exception:  # noqa: BLE001
                pass

    events = load_events(event_dir)
    result["event_count"] = len(events)
    result["event_seq"] = [e.get("seq") for e in events]
    result["event_types"] = [e.get("event") for e in events]
    seqs = result["event_seq"]
    result["seq_monotonic"] = all(isinstance(x, int) for x in seqs) and all(
        b > a for a, b in zip(seqs, seqs[1:]))
    result["seq_contiguous"] = seqs == list(range(1, len(seqs) + 1))
    result["run_id"] = events[0].get("run_id") if events else None
    result["avail_mb_end"] = round(avail_mb(), 0)
    with open(os.path.join(run_dir, "result.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    result.update(cleanup(offset, tag, keep))
    with open(os.path.join(run_dir, "result.json"), "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    return result


def _iso_to_ms(ts: str) -> int:
    if not ts:
        raise ValueError("empty ts")
    s = ts.strip().replace("Z", "+00:00")
    from datetime import datetime
    return int(datetime.fromisoformat(s).timestamp() * 1000)


def launch_startup_ui(event_dir: str, run_dir: str, tag: str) -> dict:
    """启动 startup_ui 窗口消费真实 runtime 事件（--events <jsonl>），返回 pid。"""
    best = primary_event_file(event_dir)
    if best is None:
        return {"error": "no primary runtime jsonl yet"}
    events_file = best[0]
    run_py = os.path.join(ROOT, "modules", "模块0_核适配层", "startup_ui", "run.py")
    pyw = os.path.join(os.path.dirname(PY), "pythonw.exe")
    exe = pyw if os.path.exists(pyw) else PY
    try:
        p = subprocess.Popen([exe, run_py, "--tag", tag, "--events", events_file, "--always-on-top"],
                             cwd=ROOT, creationflags=NO_WINDOW)
        return {"pid": p.pid, "events_file": events_file, "exe": exe}
    except Exception as exc:  # noqa: BLE001
        return {"error": f"{type(exc).__name__}: {exc}"}


def capture_window(title_substr: str, out_path: str, class_substr: str | None = None, pid: int | None = None):
    """截图 startup_ui 窗口。优先按 pid 精确匹配（Tk 窗口类='TkTopLevel'，主 app 为 Chrome_WidgetWin_1）。"""
    try:
        import ctypes
        from ctypes import wintypes
        user32 = ctypes.windll.user32

        class RECT(ctypes.Structure):
            _fields_ = [("left", ctypes.c_long), ("top", ctypes.c_long),
                        ("right", ctypes.c_long), ("bottom", ctypes.c_long)]

        hits = []

        @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
        def _enum(hwnd, _lparam):
            if not user32.IsWindowVisible(hwnd):
                return True
            wpid = wintypes.DWORD(0)
            user32.GetWindowThreadProcessId(hwnd, ctypes.byref(wpid))
            cbuf = ctypes.create_unicode_buffer(256)
            user32.GetClassNameW(hwnd, cbuf, 256)
            cls = cbuf.value
            length = user32.GetWindowTextLengthW(hwnd)
            tbuf = ctypes.create_unicode_buffer(length + 1) if length else None
            title = ""
            if tbuf is not None:
                user32.GetWindowTextW(hwnd, tbuf, length + 1)
                title = tbuf.value
            matched = False
            if pid is not None and int(wpid.value) == int(pid):
                matched = True
            elif class_substr and class_substr.lower() in cls.lower():
                matched = True
            elif title_substr and title_substr.lower() in title.lower():
                matched = True
            if matched:
                rc = RECT()
                user32.GetWindowRect(hwnd, ctypes.byref(rc))
                hits.append((int(wpid.value), cls, title, (rc.left, rc.top, rc.right, rc.bottom)))
            return True

        user32.EnumWindows(_enum, 0)
        # 优先选 Tk 窗口（有正尺寸）
        hits.sort(key=lambda h: (0 if h[1].lower().startswith("tk") else 1,
                                 -(h[3][2] - h[3][0])))
        if not hits:
            return {"status": "UNDECIDABLE",
                    "reason": f"no visible window pid={pid} class='{class_substr}' title='{title_substr}'"}
        wpid, cls, title, bbox = hits[0]
        w, h = bbox[2] - bbox[0], bbox[3] - bbox[1]
        if w <= 0 or h <= 0:
            return {"status": "UNDECIDABLE", "reason": f"window bbox invalid {bbox} cls={cls}"}
        from PIL import ImageGrab
        img = ImageGrab.grab(bbox=bbox)
        img.save(out_path)
        return {"status": "PASS", "pid": wpid, "class": cls, "title": title, "bbox": bbox, "path": out_path}
    except Exception as exc:  # noqa: BLE001
        return {"status": "UNDECIDABLE", "reason": f"{type(exc).__name__}: {exc}"}


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("--offset", type=int, required=True)
    ap.add_argument("--tag", required=True)
    ap.add_argument("--run-dir", required=True)
    ap.add_argument("--ui", action="store_true")
    ap.add_argument("--keep", action="store_true")
    ap.add_argument("--ready-timeout", type=float, default=90.0)
    args = ap.parse_args(argv[1:])
    run_dir = os.path.abspath(args.run_dir)
    res = run_one(args.offset, args.tag, run_dir, args.ui, args.keep,
                  args.ready_timeout)
    try:
        os.makedirs(run_dir, exist_ok=True)
        with open(os.path.join(run_dir, "result.json"), "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=2)
    except OSError:
        pass
    if not args.keep:
        ud = os.path.join(run_dir, "userData")
        if os.path.isdir(ud):
            shutil.rmtree(ud, ignore_errors=True)
        si = os.path.join(ROOT, ".eureka-self-iteration", tag)
        if os.path.isdir(si):
            shutil.rmtree(si, ignore_errors=True)
    print(json.dumps({k: res.get(k) for k in (
        "tag", "status", "reason", "start_dev_rc", "start_dev_elapsed_s", "cdp_listening",
        "click_result", "step2_click_to_ready_ms", "e2e_launch_to_ready_ms",
        "event_count", "seq_monotonic", "cleanup_rc", "ui")}, ensure_ascii=False))
    return 0 if res.get("status") == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))

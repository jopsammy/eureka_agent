# -*- coding: utf-8 -*-
"""T-12 证成小实测（E51-b 第一阶段 · 前置闸门；零产品代码改动）。

命题：**E51-b 仅依赖 L1**——探针级端口自对齐即可起跑，不必等 E60（渲染寻址修复）。

证成要素（小实测，非 A/B 实验本体）：
  1. L1 端口自对齐：自带 CDP 口（free_scan 避开被占的 9333）→ 自有实例可独立起跑；
  2. 实际口可发现：runtime_ports.json 落盘且 CDP 口可达（/json/version + /json/list page target）；
  3. 探针级端口自对齐（option (i)）：经 CDP eval 把 settings.apiServer.port 改为运行时实际 API 口
     （SB-2 第二重）——证明「不必等 E60 渲染寻址修复」；
  4. 破坏性检查：本实例核口 free_scan ≠ 被占的 4096（不杀共享核）。

产物：test_reports/e51b_live/t12_evidence.json（+ dev_T12.log）
用法：python t12_justify.py
"""
import asyncio
import json
import os
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
import websockets

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from lib import runtime_ports as rp  # noqa: E402

HERE = Path(r"d:\eureka_agent\test_reports\e51b_live")
PY = sys.executable
EVID = HERE / "t12_evidence.json"


def listening(port: int) -> bool:
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.settimeout(1.5)
    try:
        return s.connect_ex(("127.0.0.1", port)) == 0
    finally:
        s.close()


def log(msg: str):
    print(f"[{datetime.now().strftime('%H:%M:%S')}] {msg}", flush=True)


def get_page_ws(cdp_port: int):
    try:
        tabs = requests.get(f"http://127.0.0.1:{cdp_port}/json/list", timeout=5).json()
    except Exception:  # noqa: BLE001
        return None
    for t in tabs:
        if t.get("type") == "page" and "127.0.0.1:517" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    return None


class Cdp:
    def __init__(self, port):
        self.port = port
        self._id = 0

    async def __aenter__(self):
        ws = get_page_ws(self.port)
        if not ws:
            raise RuntimeError("page target 未找到")
        self.ws = await websockets.connect(ws, max_size=80 * 1024 * 1024)
        return self

    async def __aexit__(self, *a):
        await self.ws.close()

    async def call(self, method, params=None, timeout=60):
        self._id += 1
        mid = self._id
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        while True:
            msg = json.loads(await asyncio.wait_for(self.ws.recv(), timeout))
            if msg.get("id") == mid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error: {msg['error']}")
                return msg.get("result", {})

    async def ev(self, expr, timeout=45):
        res = await self.call("Runtime.evaluate",
                              {"expression": expr, "awaitPromise": True, "returnByValue": True},
                              timeout=timeout + 15)
        if res.get("exceptionDetails"):
            return {"__js_exception__": json.dumps(res["exceptionDetails"], ensure_ascii=False)[:400]}
        return res.get("result", {}).get("value")


READ_JS = r"""
(() => {
  const s = window.store && window.store.getState ? window.store.getState() : null;
  let prov = null;
  try {
    const p = (s && s.llm && s.llm.providers) || [];
    prov = { total: p.length, enabled: p.filter(x => x.enabled).length,
             ids: p.filter(x => x.enabled).map(x => x.id).slice(0, 12) };
  } catch (e) { prov = { err: String(e) }; }
  return {
    rs: document.readyState,
    store: !!s,
    ta: document.querySelectorAll('textarea').length,
    settings_api: s ? JSON.parse(JSON.stringify(s.settings.apiServer)) : null,
    runtime: s ? JSON.parse(JSON.stringify(s.runtime || {})) : null,
    providers: prov,
    topic: s && s.messages ? s.messages.currentTopicId : null
  };
})()
"""

START_API_JS = r"""
(async () => {
  try {
    const r = await window.api.apiServer.start();
    return JSON.stringify({ start: r });
  } catch (e) { return JSON.stringify({ start_err: String(e) }); }
})()
"""

STATUS_JS = r"""
(async () => {
  try {
    const st = await window.api.apiServer.getStatus();
    return JSON.stringify({ running: st.running, port: st.config ? st.config.port : null, enabled: st.config ? st.config.enabled : null });
  } catch (e) { return JSON.stringify({ err: String(e) }); }
})()
"""

ALIGN_JS = r"""
(async () => {
  const s = window.store.getState();
  const before = JSON.parse(JSON.stringify(s.settings.apiServer));
  const actual = %d;
  if (before.port !== actual) {
    window.store.dispatch({ type: 'settings/setApiServerPort', payload: actual });
  }
  await new Promise(r => setTimeout(r, 500));
  const after = JSON.parse(JSON.stringify(window.store.getState().settings.apiServer));
  return JSON.stringify({ before, after });
})()
"""


async def main():
    rec = {
        "started_at": datetime.now().isoformat(timespec="seconds"),
        "env_before": {
            "base": {k: rp.base(k) for k in ("vite", "cdp", "api", "kernel", "bridge")},
            "listening": {str(k): listening(rp.base(k)) for k in ("vite", "cdp", "api", "kernel", "bridge")},
            "runtime_file": rp.runtime_ports_path(),
            "runtime_file_exists_pre": os.path.exists(rp.runtime_ports_path()),
        },
        "checks": {},
        "anomalies": [],
    }
    log(f"env_before = {json.dumps(rec['env_before'], ensure_ascii=False)}")

    try:
        os.remove(rp.runtime_ports_path())
    except OSError:
        pass

    log("launch dev T12 ...")
    subprocess.run([PY, str(HERE / "e51b_launch_dev.py"), "T12"], check=True)

    # 等 runtime_ports.json 落盘 + CDP 可达
    cdp_port = None
    t0 = time.time()
    while time.time() - t0 < 300:
        p = rp.runtime_ports_path()
        if os.path.exists(p):
            try:
                data = json.loads(Path(p).read_text(encoding="utf-8"))
                cp = (data.get("ports") or {}).get("cdp")
                if cp and get_page_ws(int(cp)):
                    cdp_port = int(cp)
                    rec["runtime_after"] = data
                    break
            except (OSError, ValueError):
                pass
        await asyncio.sleep(4)

    if cdp_port is None:
        rec["checks"]["launch_ok"] = False
        rec["anomalies"].append("runtime_ports.json 未落盘或 CDP 不可达（300s 超时）")
        EVID.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        log("FAIL: CDP 未就绪")
        subprocess.run([PY, str(HERE / "e51b_shutdown_own.py"), "T12"], check=False)
        return 1

    rec["checks"]["launch_ok"] = True
    rec["checks"]["cdp_port_private"] = (cdp_port != rp.base("cdp"))
    log(f"CDP ready on {cdp_port} (base={rp.base('cdp')}, private={cdp_port != rp.base('cdp')})")

    rt = rec["runtime_after"]
    rec["checks"]["kernel_port_not_killed_target"] = ((rt.get("ports") or {}).get("kernel") != rp.base("kernel"))

    async with Cdp(cdp_port) as cdp:
        await cdp.call("Page.enable")
        # 等渲染层 store 就绪
        page = None
        t1 = time.time()
        while time.time() - t1 < 90:
            v = await cdp.ev(READ_JS)
            if isinstance(v, dict) and v.get("store"):
                page = v
                break
            await asyncio.sleep(3)
        rec["page"] = page
        if not page:
            rec["checks"]["store_ready"] = False
            rec["anomalies"].append("渲染层 store 未就绪（90s）")
        else:
            rec["checks"]["store_ready"] = True
            rec["align_before_port"] = (page.get("settings_api") or {}).get("port")
            rec["apiServer_enabled_before"] = (page.get("settings_api") or {}).get("enabled")
            rec["providers"] = page.get("providers")

            # 探针级启动 API Server（经 preload IPC，零产品代码改动）
            st0 = await cdp.ev(STATUS_JS)
            rec["status_before"] = st0
            api_actual = None
            if isinstance(st0, str) and json.loads(st0).get("running"):
                api_actual = json.loads(st0).get("port")
            else:
                sres = await cdp.ev(START_API_JS)
                rec["start_raw"] = sres
                t2 = time.time()
                while not api_actual and time.time() - t2 < 45:
                    await asyncio.sleep(3)
                    stx = await cdp.ev(STATUS_JS)
                    if isinstance(stx, str):
                        d = json.loads(stx)
                        if d.get("running"):
                            api_actual = d.get("port")
                rec["status_after"] = await cdp.ev(STATUS_JS)
            rec["api_actual"] = api_actual
            rec["checks"]["api_discovered"] = bool(api_actual)
            rec["checks"]["api_differs_from_base"] = bool(api_actual and api_actual != rp.base("api"))

            if api_actual:
                aligned = await cdp.ev(ALIGN_JS % int(api_actual))
                rec["align_raw"] = aligned
                if isinstance(aligned, dict):
                    rec["checks"]["probe_alignment_ok"] = False
                    rec["anomalies"].append(f"alignment js exception: {aligned}")
                else:
                    av = json.loads(aligned)
                    rec["align_after_port"] = av["after"]["port"]
                    rec["checks"]["probe_alignment_ok"] = (av["after"]["port"] == int(api_actual))
            else:
                rec["checks"]["probe_alignment_ok"] = False
                rec["anomalies"].append("无实际 API 口可对齐（apiServer 未启用或未落盘）")

    rec["finished_at"] = datetime.now().isoformat(timespec="seconds")
    core = ("launch_ok", "cdp_port_private", "kernel_port_not_killed_target",
            "store_ready", "api_discovered", "probe_alignment_ok")
    rec["verdict"] = all(rec["checks"].get(k) for k in core)
    EVID.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"verdict={rec['verdict']} checks={json.dumps(rec['checks'], ensure_ascii=False)}")

    log("shutdown own T12 ...")
    subprocess.run([PY, str(HERE / "e51b_shutdown_own.py"), "T12"], check=False)
    return 0 if rec["verdict"] else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

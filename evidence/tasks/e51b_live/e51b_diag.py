# -*- coding: utf-8 -*-
"""E51-b 诊断探针：定位「页面在超时内未就绪（store/textarea 缺席）」的真实门控分量。

观测面（新增，相对 e51b_run_arm.wait_page_ready 只查 ok/ta）：
  - store 在场性 + settings.apiServer.enabled/port + runtime.apiServerRunning/actualPort
  - agents 数（store s.agents）
  - document.body.innerText 前 200 字（识别 AgentServerDisabled/Stopped/AgentEmpty/正常 UI 哪个空态）
动作时序（复刻 run_arm 手法，仅加观测）：
  - t≈10s：hash → #/agents（若缺席）
  - t≈20s：BOOTSTRAP_JS（dispatch enabled=true + apiServer.start()）——与 run_arm 相同
产物：diag_{TAG}.json
用法：python e51b_diag.py [TAG]
"""
import asyncio
import json
import os
import shutil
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
USER_DATA = Path(r"d:\eureka_agent\test_reports\e51_userdata")
TAG = (sys.argv[1] if len(sys.argv) > 1 else "DIAG").upper()
OUT = HERE / f"diag_{TAG}.json"


def get_page_ws():
    for t in requests.get(rp.cdp_url("/json/list"), timeout=5).json():
        if t.get("type") == "page" and "127.0.0.1:517" in t.get("url", ""):
            return t["webSocketDebuggerUrl"]
    raise RuntimeError("渲染页 target 未找到")


class Cdp:
    def __init__(self):
        self._id = 0

    async def __aenter__(self):
        self.ws = await websockets.connect(get_page_ws(), max_size=80 * 1024 * 1024)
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


DIAG_JS = r"""
(() => {
  try {
    const out = { rs: document.readyState, hash: location.hash,
                  ta: document.querySelectorAll('textarea').length, store: false };
    if (window.store && window.store.getState) {
      out.store = true;
      const s = window.store.getState();
      const st = s.settings || {};
      out.enabled = st.apiServer ? st.apiServer.enabled : null;
      out.port = st.apiServer ? st.apiServer.port : null;
      const rt = s.runtime || {};
      out.running = rt.apiServerRunning === undefined ? null : rt.apiServerRunning;
      out.actualPort = rt.apiServerActualPort === undefined ? null : rt.apiServerActualPort;
      try {
        out.agentsN = (s.agents && Array.isArray(s.agents.agents)) ? s.agents.agents.length
          : (s.agents && s.agents.entities) ? Object.keys(s.agents.entities).length : null;
      } catch (e) { out.agentsN = 'err'; }
      out.topic = s.messages ? (s.messages.currentTopicId || null) : null;
      if (!out._keys_done) { out.keys = Object.keys(s).slice(0, 40); }
    }
    out.bodyText = ((document.body && document.body.innerText) || '').replace(/\s+/g, ' ').slice(0, 200);
    return out;
  } catch (e) { return { __err__: String(e) }; }
})()
"""

HASH_JS = "(() => { if (!location.hash.includes('/agents')) location.hash = '#/agents'; return location.hash; })()"

BOOTSTRAP_JS = r"""
(async () => {
  const out = {};
  try {
    const s = window.store.getState();
    if (!s.settings.apiServer.enabled) {
      window.store.dispatch({ type: 'settings/setApiServerEnabled', payload: true });
      out.enabled_dispatched = true;
    }
  } catch (e) { out.dispatch_err = String(e); }
  try {
    const st = await window.api.apiServer.getStatus();
    if (!st.running) { await window.api.apiServer.start(); out.started = true; }
    const st2 = await window.api.apiServer.getStatus();
    out.running = st2.running; out.actual = st2.config ? st2.config.port : null;
  } catch (e) { out.start_err = String(e); }
  return JSON.stringify(out);
})()
"""


def reset_db():
    d = USER_DATA / "Data"
    seed = USER_DATA / "Data_seed"
    if seed.exists():
        if d.exists():
            shutil.rmtree(d, ignore_errors=True)
        shutil.copytree(seed, d)
    elif d.exists():
        shutil.rmtree(d, ignore_errors=True)


async def main():
    rec = {"tag": TAG, "started_at": datetime.now().isoformat(timespec="seconds"), "samples": [], "actions": []}
    reset_db()
    try:
        os.remove(rp.runtime_ports_path())
    except OSError:
        pass
    subprocess.run([sys.executable, str(HERE / "e51b_launch_dev.py"), TAG], check=True)

    t0 = time.time()
    ws = None
    while time.time() - t0 < 300 and not ws:
        try:
            ws = get_page_ws()
        except Exception:
            await asyncio.sleep(4)
    if not ws:
        rec["error"] = "CDP target 300s 未就绪"
        OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
        subprocess.run([sys.executable, str(HERE / "e51b_shutdown_own.py"), TAG], check=False)
        return 1

    async with Cdp() as cdp:
        await cdp.call("Page.enable")
        boot_at, hash_at = None, None
        for i in range(42):  # 42 × 5s = 210s
            v = await cdp.ev(DIAG_JS)
            rec["samples"].append({"t": round(time.time() - t0, 1), "v": v})
            if hash_at is None and time.time() - t0 > 10:
                hash_at = await cdp.ev(HASH_JS)
                rec["actions"].append({"t": round(time.time() - t0, 1), "hash": hash_at})
            if (boot_at is None and time.time() - t0 > 20
                    and isinstance(v, dict) and v.get("store")):
                boot_at = await cdp.ev(BOOTSTRAP_JS)
                rec["actions"].append({"t": round(time.time() - t0, 1), "bootstrap": boot_at})
            if isinstance(v, dict) and v.get("ta", 0) > 0:
                rec["textarea_seen_at_s"] = round(time.time() - t0, 1)
                break
            await asyncio.sleep(5)

    rec["finished_at"] = datetime.now().isoformat(timespec="seconds")
    OUT.write_text(json.dumps(rec, ensure_ascii=False, indent=2), encoding="utf-8")
    last = rec["samples"][-1]["v"] if rec["samples"] else {}
    print(json.dumps({"textarea_seen_at_s": rec.get("textarea_seen_at_s"),
                      "n_samples": len(rec["samples"]), "last": last,
                      "actions": rec["actions"]}, ensure_ascii=False, indent=1))
    subprocess.run([sys.executable, str(HERE / "e51b_shutdown_own.py"), TAG], check=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

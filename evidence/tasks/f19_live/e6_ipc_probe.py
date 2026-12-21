# -*- coding: utf-8 -*-
"""F19 Task6 E6 · IPC 落库通道探针（case3 空 store 诊断 + case4 通道复用）。"""
import asyncio
import json
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live")

from e1_cdp_lib import connect_page, log  # noqa: E402
from e1_r1_live_red2 import acquire_lock_cautious  # noqa: E402
import e3_lock  # noqa: E402

TARGET = "session_1791118518465_sdseqj234"

JS = """(async () => {
  const out = {};
  try {
    const raw = await window.electron.ipcRenderer.invoke('agent-message:get-history', { sessionId: __SID__ });
    if (Array.isArray(raw)) {
      out.envelope = 'legacy-array'; out.count = raw.length;
      out.head = raw.slice(0, 3).map(r => ({ role: (r.message || r).role, blocks: ((r.message || r).blocks || []).length }));
    } else if (raw && typeof raw === 'object') {
      out.envelope = raw.status; out.reason = raw.reason || null;
      out.count = Array.isArray(raw.messages) ? raw.messages.length : null;
      if (Array.isArray(raw.messages)) {
        out.head = raw.messages.slice(0, 3).map(r => ({ role: (r.message || r).role, blocks: ((r.message || r).blocks || []).length }));
        out.tail = raw.messages.slice(-2).map(r => ({ role: (r.message || r).role, blocks: ((r.message || r).blocks || []).length }));
      }
    } else out.envelope = 'malformed';
  } catch (e) { out.err = String(e).slice(0, 200); }
  return out;
})()"""


async def main():
    if not acquire_lock_cautious("f19-task6-e6-ipc-probe", expected_s=60)[0]:
        print("lock unavailable")
        return
    try:
        async with connect_page() as cdp:
            res = await cdp.eval_js(JS.replace("__SID__", json.dumps(TARGET)))
            print(json.dumps(res, ensure_ascii=False, indent=1))
    finally:
        e3_lock.release()


asyncio.run(main())

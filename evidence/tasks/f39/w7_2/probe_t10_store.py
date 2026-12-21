# -*- coding: utf-8 -*-
"""W7-2 f39 T10: terminalRecordStore persistence observation (runtime surface).

The spec T10 old-record sub-item requires a `terminalRecordStore` with get/list/getByFrameId
and persistence. This probe observes the *actual* renderer surface after previous real
terminations: does any record-store API exist? Are old records queryable? If the store is
absent, the observation is UNDECIDABLE (implementation absent), never a fake PASS.

Also reports the renderer-level terminal-facts localStorage (a different, existing store).
Writes only test_reports/f39/w7_2/.
"""
from __future__ import annotations

import asyncio
import json
import os
import sys
import time

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
HERE = os.path.dirname(os.path.abspath(__file__))
LIVE = r"D:\eureka_agent\test_reports\f39\w7\live_20261105"
sys.path.insert(0, LIVE)
import live_common as L  # noqa: E402

OUT = os.path.join(HERE, "case_t10_store.json")

SURFACE_JS = r"""
(() => {
  const out = { apiKeys: [], streamMethods: [], storeCandidates: [], storageKeys: [], factCount: 0 };
  try { out.apiKeys = Object.keys(window.api || {}).sort(); } catch(e){}
  try {
    const st = window.api && window.api.agentSessionStream;
    if (st) out.streamMethods = Object.keys(st).sort();
  } catch(e){}
  const hits = [];
  for (const src of [window.api || {}, (window.api && window.api.agentSessionStream) || {}]) {
    for (const k of Object.keys(src)) {
      if (/terminal|record|history|getByFrame|store/i.test(k)) hits.push(k);
    }
  }
  out.storeCandidates = hits;
  try {
    for (let i=0;i<localStorage.length;i++){
      const k = localStorage.key(i) || '';
      if (k.indexOf('eureka:cluster-terminal-facts:') === 0) {
        out.storageKeys.push(k);
        try { out.factCount += Object.keys(JSON.parse(localStorage.getItem(k) || '{}') || {}).length; } catch(e){}
      }
    }
  } catch(e){}
  return out;
})()
"""


def red_first_store():
    def oracle(present):
        return present is True
    assert oracle(False) is False   # absent -> red (not tautological)
    assert oracle(True) is True
    return {"ok": True, "negative_cases": ["store_api_absent"]}


async def main() -> int:
    started = time.time()
    res = {"case": "T10_terminalRecordStore", "asOf": time.strftime("%Y-%m-%d %H:%M:%S"),
           "red_first": red_first_store()}
    try:
        async with L.C.Cdp() as cdp:
            await L.ensure_agents(cdp, 20)
            await L.ensure_madoka_eureka(cdp, 60)
            surf = await cdp.eval(SURFACE_JS) or {}
            res["surface"] = surf
            methods = surf.get("streamMethods") or []
            api_keys = surf.get("apiKeys") or []
            store_hits = [m for m in (surf.get("storeCandidates") or [])
                          if re_store(m)]
            present = bool(store_hits)
            res["store_api_present"] = present
            res["store_api_candidates"] = store_hits
            # required methods for the spec store
            res["has_getByFrameId"] = any("getByFrameId" in m or "byFrame" in m for m in methods)
            res["has_list"] = any(m in ("list", "listRecords", "listTerminalRecords", "get") or m.startswith("list") for m in methods)
            res["renderer_terminal_facts_localstorage"] = {
                "keys": surf.get("storageKeys"), "factCount": surf.get("factCount")}
            if present:
                res["value"] = "UNDECIDABLE"
                res["reason"] = "store_api_present_but_query_semantics_not_exercised"
                return 3
            res["value"] = "UNDECIDABLE"
            res["reason"] = "terminalRecordStore_absent_not_implemented (static grep=0; preload has no get/list/getByFrameId)"
            return 3
    except Exception as exc:  # noqa: BLE001
        res["value"] = "UNDECIDABLE"
        res["error"] = "%s: %s" % (type(exc).__name__, str(exc)[:400])
        return 3
    finally:
        res["elapsed_s"] = round(time.time() - started, 1)
        with open(OUT, "w", encoding="utf-8") as fh:
            json.dump(res, fh, ensure_ascii=False, indent=1)
        print(json.dumps({"value": res.get("value"), "reason": res.get("reason"),
                          "store_api_present": res.get("store_api_present"),
                          "store_api_candidates": res.get("store_api_candidates"),
                          "elapsed_s": res.get("elapsed_s")}, ensure_ascii=False))


def re_store(name: str) -> bool:
    n = name.lower()
    # exclude unrelated renderer helpers that merely contain 'record'
    if "recorder" in n or "recording" in n:
        return False
    return ("terminalrecordstore" in n) or ("recordstore" in n) or ("byframeid" in n) or ("recordhistory" in n)


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))

# -*- coding: utf-8 -*-
"""R17-RERUN leaf A · read-only P0 preflight probe (per batch).

Checks (read-only, no prompt injection, no product writes):
  1. kernel /api/health == 200 and ready == true            (port 23342)
  2. bridge /healthz -> kernelChannel=up,
     kernelBaseUrl=http://127.0.0.1:23342,
     kernel_backend.backend=prokaryon,
     kernel_backend.default_model=deepseek:deepseek-flash
  3. agent API: bridge /api/session/status == 200
  4. CDP #/agents route + madoka=eureka/idle + textarea present
     (if madoka is chatbox/idle we click the switch once, as the readiness probe does;
      this never injects a prompt)
  5. avail_mb >= 6144
  6. /aep/leases read (informational at P0; TTL>30000 is asserted at gate time by the case)

Writes only the P0 JSON under --out (run-scoped). Exit 0 = PASS, 1 = BLOCKED, 2 = UNDECIDABLE.
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import time
import urllib.request

ROOT = r"D:\eureka_agent"
HARNESS = os.path.join(ROOT, "test_reports", "r17", "_harness")
if HARNESS not in sys.path:
    sys.path.insert(0, HARNESS)

os.environ.setdefault("R17_OFFSET", "70")
os.environ.setdefault("R17_INSTANCE_TAG", "dev-70")
os.environ.setdefault("F34_KERNEL_BACKEND", "prokaryon")
os.environ.setdefault("F34_KERNEL_BASE", "http://127.0.0.1:23342")
os.environ.setdefault("F34_KERNEL_DB",
                      os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                                   "kernel-data-70", "truth_eureka.db"))
os.environ.setdefault("R155F_AGENTS_DB",
                      os.path.join(ROOT, "test_reports", "r17", "arms", "clean",
                                   "userData-70", "Data", "agents.db"))
os.environ.setdefault("R9_CDP_PORT", "9403")
os.environ.setdefault("R9_VITE_PORT", "5243")

import f02deep_common_r17 as L  # noqa: E402

KERNEL_PORT = 23342
BRIDGE_PORT = 8781


def _get(url, timeout=8.0):
    try:
        with urllib.request.urlopen(url, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8", "replace")
            try:
                body = json.loads(raw)
            except ValueError:
                body = raw[:400]
            return {"code": int(resp.status), "body": body}
    except Exception as exc:  # noqa: BLE001
        return {"code": "ERR", "error": "%s:%s" % (type(exc).__name__, str(exc)[:200])}


async def _cdp_checks():
    out = {}
    try:
        async with L.C.Cdp() as cdp:
            mad = await L.ensure_agents(cdp, 15)
            out["ensure_agents"] = {"ok": mad.get("ok"), "waited_ms": mad.get("waited_ms")}
            eur = await L.ensure_madoka_eureka(cdp, 25)
            out["ensure_madoka"] = {"ok": eur.get("ok"), "clicked": bool(eur.get("clicked")),
                                    "after": {k: (eur.get("after") or {}).get(k)
                                              for k in ("state", "phase", "href", "textareas")}}
            ui = await L.snap(cdp) or {}
            mad_now = await cdp.eval(L.MADOKA_JS, timeout=6) or {}
            out["ui"] = {"href": ui.get("href"), "textareaPresent": ui.get("textareaPresent"),
                         "textareaDisabled": ui.get("textareaDisabled"),
                         "madokaState": mad_now.get("state"),
                         "madokaPhase": mad_now.get("phase")}
    except Exception as exc:  # noqa: BLE001
        out["error"] = "%s:%s" % (type(exc).__name__, str(exc)[:300])
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", default="p0")
    args = ap.parse_args()
    t0 = time.time()

    kh = _get("http://127.0.0.1:%d/api/health" % KERNEL_PORT)
    bh = _get("http://127.0.0.1:%d/healthz" % BRIDGE_PORT)
    agent = _get("http://127.0.0.1:%d/api/session/status" % BRIDGE_PORT)
    leases = _get("http://127.0.0.1:%d/aep/leases" % KERNEL_PORT)

    bbody = bh.get("body") if isinstance(bh.get("body"), dict) else {}
    bdata = bbody.get("data") if isinstance(bbody.get("data"), dict) else bbody
    kback = bdata.get("kernel_backend") or {}
    avail = L.free_mb()

    cdp = asyncio.run(_cdp_checks())
    ui = cdp.get("ui") or {}

    checks = {
        "kernel_health_200": kh.get("code") == 200,
        "kernel_ready": bool((kh.get("body") or {}).get("ready")) if isinstance(kh.get("body"), dict) else False,
        "bridge_health_200": bh.get("code") == 200,
        "bridge_kernel_channel_up": str(bdata.get("kernelChannel")) == "up",
        "bridge_points_to_23342": str(bdata.get("kernelBaseUrl") or "").rstrip("/")
        == "http://127.0.0.1:%d" % KERNEL_PORT,
        "bridge_backend_prokaryon": str(kback.get("backend")) == "prokaryon",
        "model_deepseek_flash": str(kback.get("default_model")) == "deepseek:deepseek-flash",
        "agent_api_200": agent.get("code") == 200,
        "route_agents": str(ui.get("href") or "").endswith("#/agents"),
        "madoka_eureka_idle": (str(ui.get("madokaState")) == "eureka"
                               and str(ui.get("madokaPhase")) == "idle"),
        "textarea_ready": bool(ui.get("textareaPresent")) and ui.get("textareaDisabled") is False,
        "avail_ge_6144": bool(avail is not None and avail >= 6144),
    }
    lease_rows = leases.get("body") if isinstance(leases.get("body"), list) else []
    ttls = []
    for row in lease_rows:
        try:
            ttls.append(int(row.get("expires_at_ms")) - int(row.get("acquired_at_ms")))
        except (TypeError, ValueError):
            continue

    hard_fail = [k for k, v in checks.items() if not v]
    verdict = "PASS" if not hard_fail else ("BLOCKED" if kh.get("code") == 200 and bh.get("code") == 200
                                            else "BLOCKED")
    rec = {
        "schema": "r17rerun.leafA.p0.v1",
        "tag": args.tag,
        "ts": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "instance": {"offset": 70, "tag": os.environ.get("R17_INSTANCE_TAG"),
                     "ports": {"vite": 5243, "cdp": 9403, "api": 23403,
                               "bridge": BRIDGE_PORT, "kernel": KERNEL_PORT}},
        "checks": checks,
        "failed_checks": hard_fail,
        "kernel": {"code": kh.get("code"), "pid": (kh.get("body") or {}).get("pid")
                   if isinstance(kh.get("body"), dict) else None},
        "bridge": {"code": bh.get("code"), "pid": bdata.get("pid"),
                   "kernelChannel": bdata.get("kernelChannel"),
                   "kernelBaseUrl": bdata.get("kernelBaseUrl"),
                   "kernel_backend": kback},
        "agent_api": {"code": agent.get("code")},
        "leases": {"code": leases.get("code"), "rows": len(lease_rows),
                   "max_ttl_ms": (max(ttls) if ttls else None),
                   "ttl_gt_30000": (max(ttls) > 30000 if ttls else None),
                   "note": "idle stack has no live lease; TTL is asserted at gate time"},
        "cdp": cdp,
        "avail_mb": avail,
        "wall_s": round(time.time() - t0, 2),
        "verdict": verdict,
        "reason": ("all_p0_checks_true" if verdict == "PASS"
                   else "p0_failed:" + ",".join(hard_fail)),
    }
    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    with open(args.out, "w", encoding="utf-8") as fh:
        json.dump(rec, fh, ensure_ascii=False, indent=1)
    print(json.dumps({"verdict": verdict, "reason": rec["reason"], "avail_mb": avail,
                      "out": args.out}, ensure_ascii=True))
    return 0 if verdict == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())

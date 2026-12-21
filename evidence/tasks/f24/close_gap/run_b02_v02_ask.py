# -*- coding: utf-8 -*-
"""f24 close_gap: B02-V02 (EC-7 ask) — f13 case18 复用 + dev-11 适配。只写 f24 close_gap。"""
import importlib.util, json, os, sys, time
sys.path.insert(0, r"d:\eureka_agent")
import test_reports.f13_b3_lib as b3
import test_reports.f13_b4_lib as b4

CDP_PORT = 9344
PAGE_HINT = "5184"

def f24_cdp_page():
    import urllib.request
    tabs = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{CDP_PORT}/json", timeout=5).read())
    pages = [t for t in tabs if t.get("type") == "page" and PAGE_HINT in t.get("url", "")]
    if not pages:
        raise RuntimeError("no dev-11 page at CDP %s" % CDP_PORT)
    return pages[0]

b3.cdp_page = f24_cdp_page
b4.cdp_page = f24_cdp_page
EV = r"d:\eureka_agent\test_reports\f24\close_gap\b02\evidence"
os.makedirs(EV, exist_ok=True)
b4.EV_ROOT = EV
inst_u1 = r"d:\eureka_agent\test_reports\instances\dev-11\events.jsonl"
if os.path.exists(inst_u1):
    b4.U1 = inst_u1

spec = importlib.util.spec_from_file_location("f13_case18", r"d:\eureka_agent\test_reports\f13_b4_case18_ask.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
t0 = time.time()
res = mod.run(1)
res["_elapsed_s"] = round(time.time() - t0, 1)
res["_env"] = {"cdp": CDP_PORT, "page_hint": PAGE_HINT, "u1": b4.U1, "ledger": b4.LEDGER, "ev": EV}
out = os.path.join(EV, "b02_v02_run1.json")
json.dump(res, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("verdict=", res.get("verdict"), "elapsed=", res["_elapsed_s"])
print("criteria=", json.dumps(res.get("criteria"), ensure_ascii=False)[:1200])
print("chain=", json.dumps(res.get("ledger_chain"), ensure_ascii=False)[:400])
print("out=", out)

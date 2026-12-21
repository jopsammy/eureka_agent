# f24 close_gap V02 adapter: install dev-11 patches before f13 case import
import json, os, sys
sys.path.insert(0, r"d:\eureka_agent")
_installed = False
def install():
    global _installed
    if _installed: return
    _installed = True
    import test_reports.f13_b3_lib as b3
    import test_reports.f13_b4_lib as b4
    def f24_cdp_page():
        import urllib.request
        tabs = json.loads(urllib.request.urlopen("http://127.0.0.1:9344/json", timeout=5).read())
        pages = [t for t in tabs if t.get("type") == "page" and "5184" in t.get("url", "")]
        if not pages: raise RuntimeError("no dev-11 page at CDP 9344")
        return pages[0]
    b3.cdp_page = f24_cdp_page
    b4.cdp_page = f24_cdp_page
    ev = r"d:\eureka_agent\test_reports\f24\close_gap\b02\evidence"
    os.makedirs(ev, exist_ok=True)
    b4.EV_ROOT = ev
    inst_u1 = r"d:\eureka_agent\test_reports\instances\dev-11\events.jsonl"
    if os.path.exists(inst_u1): b4.U1 = inst_u1

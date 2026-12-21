# -*- coding: utf-8 -*-
import sys, json, base64, os
sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3")
import cdp, drive, ui

HERE = r"D:\eureka_agent\test_reports\longrun_soak\wave4\L-R3"
ui.ensure_eureka()
# ensure representative panels present (light)
ui.open_ide(); ui.open_cluster(); ui.open_gov()

# screenshot
r = cdp.call("Page.captureScreenshot", {"format": "png"}, port=ui.CDP_PORT, match=ui.MATCH, timeout=15)
data = (r.get("result", {}) or {}).get("data")
if data:
    with open(os.path.join(HERE, "evidence_panels.png"), "wb") as fh:
        fh.write(base64.b64decode(data))
    print("SCREENSHOT saved bytes=", len(data))
else:
    print("SCREENSHOT error", json.dumps(r)[:200])

m = ui.metrics()
mm = ui.monaco_models()
dom = {
    "state": ui.state(),
    "metrics": {k: m.get(k) for k in ("nodes","msgLike","cluster","clusterNodeCount","blackbox",
                                      "govDock","govOpen","govFams","govMembers","govEmpty",
                                      "ideTree","monaco","viewLines","xterm","u6Cards")},
    "monacoModels": mm,
    "gov_dock_text": drive.ev(r"""(()=>{const e=document.querySelector('[data-gov-dock]');return e?e.innerText.replace(/\n+/g,' | ').slice(0,240):null;})()"""),
    "ide_header": drive.ev(r"""(()=>{const e=document.querySelector('[data-testid=ide-panel]');return e?e.innerText.replace(/\n+/g,' | ').slice(0,220):null;})()"""),
    "cluster_text": drive.ev(r"""(()=>{const e=document.querySelector('[data-cluster-panel-root]');return e?e.innerText.replace(/\n+/g,' | ').slice(0,200):null;})()"""),
}
with open(os.path.join(HERE, "evidence_dom.json"), "w", encoding="utf-8") as fh:
    json.dump(dom, fh, ensure_ascii=False, indent=2)
print(json.dumps(dom, ensure_ascii=False, indent=1))

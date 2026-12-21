# -*- coding: utf-8 -*-
"""F21 试用实例：以 UI「多开」路径 spawn 一个携带 seed 的浅隔离实例，并保持存活（交人类试用）。

- 不重启 baseline、不清场、不动并行分支。
- 复用 r4s_lib 的 CDP 连接件；不 cleanup（实例保留）。
"""
import asyncio
import glob
import json
import os
import re
import sys
import time

sys.path.insert(0, r"d:\eureka_agent\test_reports\f21\live\r4seed")
from r4s_lib import connect_cdp, dump_json, ev, log, wait_ports  # noqa: E402

ROOT = r"d:\eureka_agent"
HERE = os.path.dirname(os.path.abspath(__file__))
R = {"case": "f21-trial-spawn", "ts": time.strftime("%Y-%m-%d %H:%M:%S")}


async def main():
    pw, browser, page = await connect_cdp(9333, 5173, timeout_ms=30000)
    try:
        h = await ev(page, "location.hash")
        if h != "#/agents":
            await page.goto("http://127.0.0.1:5173/#/agents")
            await asyncio.sleep(3)
        hits = await ev(page, "document.querySelectorAll('[data-eureka=\"spawn-instance-button\"]').length")
        log(f"spawn button hits={hits} hash={await ev(page, 'location.hash')}")
        if hits != 1:
            raise SystemExit("spawn button not found (baseline UI not ready)")
        clickable = await ev(page, r"""(() => { const b=document.querySelector('[data-eureka="spawn-instance-button"]');
          if(!b) return {ok:false}; const r=b.getBoundingClientRect();
          const el=document.elementFromPoint(r.x+r.width/2, r.y+r.height/2);
          return {ok: !!(el && (el===b || b.contains(el))), top: el ? el.tagName : null}; })()""")
        log(f"clickable={clickable}")
        R["clickable"] = clickable
        if not clickable.get("ok"):
            raise SystemExit("spawn button not clickable (occluded?)")

        await page.click('[data-eureka="spawn-instance-button"]')
        pop = None
        for _ in range(60):
            pop = await ev(page, r"""(() => { const w=document.querySelector('[data-eureka="spawn-carry-seed"]');
              const i=w?w.querySelector('input[type="checkbox"]'):null;
              const ok=document.querySelector('[data-eureka="spawn-confirm-ok"]');
              return {wrap:!!w, chk: i?i.checked:null,
                      preview:(document.querySelector('[data-eureka="spawn-preview"]')||{}).innerText||'',
                      ok:!!ok, okDisabled: ok?!!ok.disabled:null}; })()""")
            if pop.get("wrap") and pop.get("ok") and not pop.get("okDisabled"):
                break
            await asyncio.sleep(0.5)
        R["popover"] = pop
        log(f"popover wrap={pop.get('wrap')} chk={pop.get('chk')} ok={pop.get('ok')}")
        log(f"preview={pop.get('preview')!r}")
        if not (pop.get("wrap") and pop.get("ok")):
            raise SystemExit("popover not ready")

        m = re.search(r"dev-(\d+)", pop.get("preview") or "")
        N = int(m.group(1)) if m else None
        pm = re.search(r"vite\s+(\d+)\s*/\s*cdp\s+(\d+)\s*/\s*api\s+(\d+)\s*/\s*kernel\s+(\d+)",
                       pop.get("preview") or "")
        ports = ({"vite": int(pm.group(1)), "cdp": int(pm.group(2)),
                  "api": int(pm.group(3)), "kernel": int(pm.group(4))} if pm else None)
        R["target"] = {"offset": N, "ports": ports}
        log(f"target: dev-{N} ports={ports}")

        if pop.get("chk") is not True:
            await page.click('[data-eureka="spawn-carry-seed"] input[type="checkbox"]')
            await asyncio.sleep(0.4)
            pop2 = await ev(page, "(() => { const i=document.querySelector('[data-eureka=\"spawn-carry-seed\"] input[type=\"checkbox\"]'); return i?i.checked:null; })()")
            R["checkbox_after_fix"] = pop2
            log(f"checkbox re-check -> {pop2}")
            if pop2 is not True:
                raise SystemExit("seed checkbox not checked")

        t_click = time.monotonic()
        await page.click('[data-eureka="spawn-confirm-ok"]')
        log("confirm clicked")
        toast = ""
        for _ in range(90):
            toast = await ev(page, "Array.from(document.querySelectorAll('*')).filter(e=>e.children.length===0&&/已拉起|拉起失败|多开/.test(e.textContent||'')).map(e=>e.textContent).join(' | ')")
            if re.search(r"pid \d+", toast or ""):
                break
            await asyncio.sleep(0.4)
        R["toast"] = toast
        log(f"toast: {toast}")

        if ports:
            res = wait_ports(list(ports.values()), True, timeout=300, poll=2.0)
            R["ports_wait"] = res
            log(f"ports wait: all={res['all']} elapsed={res['elapsed_s']} {json.dumps(res['ports'])}")

        import glob as _g
        rps = sorted(_g.glob(os.path.join(ROOT, "test_reports", "runtime_ports*.json")),
                     key=lambda p: os.path.getmtime(p), reverse=True)
        R["runtime_ports_recent"] = []
        for c in rps[:3]:
            try:
                R["runtime_ports_recent"].append({"file": c, "mtime": time.strftime("%H:%M:%S", time.localtime(os.path.getmtime(c))),
                                                  "content": open(c, encoding="utf-8", errors="replace").read()[:600]})
            except OSError:
                pass
        seed_path = os.path.join(ROOT, "test_reports", "instances", f"dev-{N}", "userData", "eureka_config_seed.json") if N else None
        R["seed_file_final_exists"] = os.path.isfile(seed_path) if seed_path else None
        log(f"seed file exists at end? {R.get('seed_file_final_exists')} ({seed_path})")
        log(f"elapsed since confirm: {round(time.monotonic() - t_click, 1)}s")
    finally:
        try:
            await browser.close()
        except Exception:
            pass
        try:
            await pw.stop()
        except Exception:
            pass
        dump_json(R, "spawn_trial_result.json")
        print("TRIAL_READY:", json.dumps({"offset": (R.get("target") or {}).get("offset"),
                                          "ports": (R.get("target") or {}).get("ports"),
                                          "error": R.get("error")}, ensure_ascii=False))


asyncio.run(main())

# -*- coding: utf-8 -*-
"""W5-L1b: configure renderer/chatbox deepseek provider + model via REAL UI.

Rules honored:
  - key is read from D:\\eureka_agent\\deepseekapi.md at runtime; never printed and
    never written to evidence (only length / presence recorded);
  - no direct localStorage / redux store writes; all changes go through real UI
    controls (native input setter + input/blur events, DOM clicks);
  - navigation uses the sanctioned route #/settings/provider (+ id=deepseek).

Phases:
  1. open settings via sidebar settings click (#/settings/provider)
  2. select deepseek provider (real route + real list/setting render)
  3. fill API key + API host, enable provider switch
  4. add custom model 'deepseek-flash' if absent
  5. switch the active assistant model to deepseek/deepseek-flash via model picker
  6. verify read-only store snapshot (redacted)

Exit 0 = configured & verified; 3 = BLOCKED (ui/product); 4 = exception/UNDECIDABLE.
"""
import asyncio
import io
import json
import os
import re
import sys
import time

CDP = "http://127.0.0.1:9378"
VITE = "5218"
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "config_evidence.json")
KEY_FILE = r"D:\eureka_agent\deepseekapi.md"
T0 = time.time()

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright  # noqa: E402
from pw_prewarm import prewarm  # noqa: E402


def el():
    return round(time.time() - T0, 1)


def progress(phase, **kw):
    print("PROGRESS", json.dumps({"phase": phase, "at": el(), **kw}, ensure_ascii=False), flush=True)


def read_key_config():
    """Return url/apiHost/model/key WITHOUT logging the key."""
    info = {"path": KEY_FILE, "exists": os.path.exists(KEY_FILE), "url": None, "modelid": None,
            "key_present": False, "key_len": 0}
    if not info["exists"]:
        return info, ""
    key = ""
    for raw in io.open(KEY_FILE, "r", encoding="utf-8", errors="replace"):
        line = raw.strip()
        if not line:
            continue
        if line.lower().startswith("url:"):
            info["url"] = line.split(":", 1)[1].strip()
        elif line.lower().startswith("modelid:"):
            info["modelid"] = line.split(":", 1)[1].strip()
        elif line.lower().startswith("key:"):
            key = line.split(":", 1)[1].strip()
    info["key_present"] = bool(key)
    info["key_len"] = len(key)
    hosts = []
    if info["url"]:
        m = re.match(r"^(https?://[^/]+)", info["url"])
        if m:
            hosts.append(m.group(1))
    for h in ("https://api.deepseek.com", "https://api.deepseek.cn"):
        if h not in hosts:
            hosts.append(h)
    info["candidate_hosts"] = hosts
    return info, key


def probe_host(base, key, model_id):
    """Minimal connectivity probe; key never logged. Returns status/error only."""
    import urllib.request
    url = base.rstrip("/") + "/v1/chat/completions"
    body = json.dumps({"model": model_id, "messages": [{"role": "user", "content": "ping"}],
                       "max_tokens": 1, "stream": False}).encode()
    req = urllib.request.Request(url, data=body,
                                 headers={"Content-Type": "application/json", "Authorization": "Bearer " + key})
    try:
        r = urllib.request.urlopen(req, timeout=20)
        return {"host": base, "url": url, "status": r.status, "ok": 200 <= r.status < 300,
                "body_head": r.read(200).decode("utf-8", "replace")}
    except Exception as e:  # noqa: BLE001
        return {"host": base, "url": url, "ok": False, "error": type(e).__name__ + ": " + str(e)[:180]}


STORE_EXPR = r"""(() => {
  try {
    const s = window.store.getState();
    const src = (s.llm && (s.llm.providers || s.llm.provider)) || s.providers || [];
    const arr = Array.isArray(src) ? src : Object.values(src || {});
    const pick = (p) => p ? {id:p.id, name:p.name, enabled:p.enabled!==false,
      hasKey: !!(p.apiKey && String(p.apiKey).length), keyLen: (p.apiKey?String(p.apiKey).length:0),
      apiHost: p.apiHost||null, models: (p.models||[]).map(m=>m.id)} : null;
    const d = arr.find(p => p && p.id === 'deepseek');
    const aroot = s.assistants || {};
    const alist = aroot.assistants || aroot.list || [];
    const aarr = Array.isArray(alist) ? alist : Object.values(alist || {});
    const all = [aroot.defaultAssistant, ...aarr].filter(Boolean);
    const apick = (a) => a ? {id:a.id, name:a.name,
      model: a.model ? {id:a.model.id, provider:a.model.provider, name:a.model.name} : null} : null;
    const activeId = aroot.activeAssistantId || (s.runtime && s.runtime.activeAssistantId) || null;
    const cur = all.find(a => a && (a.id === activeId)) || all.find(a => a && a.active) || all[0] || null;
    return {ok:true, hash: location.hash,
      providers: arr.map(pick),
      deepseek: pick(d),
      assistant: apick(cur),
      assistants: all.map(apick)};
  } catch (e) { return {ok:false, error:String(e)}; }
})()"""


async def close_open_modals(page):
    """Close any stale overlays (e.g. leftover AddProvider / governance card) without confirming."""
    closed = 0
    for _ in range(4):
        n = await page.evaluate(r"""(() => {
          let n=0;
          for (const m of [...document.querySelectorAll('.ant-modal')].filter(e=>e.offsetParent!==null)) {
            const cancel=[...m.querySelectorAll('button')].find(b=>/取\s*消|Cancel/i.test(b.innerText||''));
            if(cancel){cancel.click(); n++;}
          }
          return n;
        })()""")
        closed += n or 0
        if n:
            await asyncio.sleep(0.6)
        await page.keyboard.press("Escape")
        await asyncio.sleep(0.4)
        remain = await page.evaluate("() => [...document.querySelectorAll('.ant-modal')].filter(e=>e.offsetParent!==null).length")
        if remain == 0:
            break
    return {"closed_clicks": closed,
            "modals_remaining": await page.evaluate("() => [...document.querySelectorAll('.ant-modal')].filter(e=>e.offsetParent!==null).length")}


async def click_settings_icon(page):
    return await page.evaluate(r"""(() => {
      const side = document.querySelector('#app-sidebar') || document.body;
      const svgs = [...side.querySelectorAll('svg')];
      const gear = svgs.find(s => (s.getAttribute('class')||'').includes('lucide-settings'));
      if (!gear) return {found:false};
      const target = gear.closest('a') || gear.closest('[role="button"]') || gear.parentElement || gear;
      target.click();
      return {found:true, tag: target.tagName};
    })()""")


async def set_input_value(page, selector_or_js, value):
    return await page.evaluate(
        """(args) => {
          const {mode, sel, value} = args;
          let el = null;
          if (mode === 'selector') el = document.querySelector(sel);
          else el = (new Function('return ' + sel))();
          if (!el) return {ok:false, reason:'not_found'};
          const proto = el.tagName === 'TEXTAREA' ? window.HTMLTextAreaElement.prototype : window.HTMLInputElement.prototype;
          const setter = Object.getOwnPropertyDescriptor(proto, 'value').set;
          setter.call(el, value);
          el.dispatchEvent(new Event('input', {bubbles:true}));
          el.dispatchEvent(new Event('change', {bubbles:true}));
          return {ok:true, tag: el.tagName, valueLen: (el.value||'').length};
        }""",
        {"mode": "selector", "sel": selector_or_js, "value": value},
    )


async def main():
    ev = {"phase": "config", "started_at": time.strftime("%Y-%m-%d %H:%M:%S"), "steps": [],
          "console_errors": [], "page_errors": [], "request_failed": []}
    keyinfo, key = read_key_config()
    ev["key_config"] = keyinfo  # redacted: no key value
    model_id = keyinfo.get("modelid") or "deepseek-flash"
    candidates = keyinfo.get("candidate_hosts") or ["https://api.deepseek.com"]
    host_probes = [probe_host(h, key, model_id) for h in candidates] if keyinfo.get("key_present") else []
    ev["host_probes"] = host_probes
    reachable = [p for p in host_probes if p.get("ok")]
    api_host = reachable[0]["host"] if reachable else candidates[0]
    ev["api_host_selected"] = api_host
    if not keyinfo.get("key_present"):
        ev["verdict"] = "BLOCKED"
        ev["blocked_code"] = "root_key_missing"
        open(OUT, "w", encoding="utf-8").write(json.dumps(ev, ensure_ascii=False, indent=2))
        return 3

    async with async_playwright() as pw:
        try:
            await asyncio.wait_for(prewarm(CDP), timeout=15)
        except Exception:
            pass
        b = await pw.chromium.connect_over_cdp(CDP, timeout=15000)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if VITE in p.url), pages[0])
        page.on("console", lambda m: ev["console_errors"].append({"type": m.type, "text": (m.text or "")[:300]})
                if m.type == "error" else None)
        page.on("pageerror", lambda e: ev["page_errors"].append(str(e)[:300]))
        page.on("requestfailed", lambda r: ev["request_failed"].append(
            {"url": r.url[:200], "err": (r.failure or "")[:160]}) if len(ev["request_failed"]) < 20 else None)
        try:
            await page.bring_to_front()
        except Exception:
            pass

        # 0) close stale overlays from previous runs (no confirm; Escape/Cancel only)
        ev["steps"].append({"step": "close_stale_modals", "at": el(), "result": await close_open_modals(page)})

        # 1) open settings via real UI click
        progress("open_settings")
        base = await page.evaluate("() => ({url:location.href, hash:location.hash, bodyTail:(document.body.innerText||'').slice(-300)})")
        ev["initial"] = base
        clicked = await click_settings_icon(page)
        ev["steps"].append({"step": "click_settings_icon", "at": el(), "result": clicked})
        rendered = False
        for _ in range(20):
            await asyncio.sleep(1)
            chk = await page.evaluate(r"""(() => {
              const inputs=[...document.querySelectorAll('input')].filter(e=>e.offsetParent!==null);
              return {hash:location.hash, inputCount:inputs.length,
                hasProviderSearch: inputs.some(i=>/搜索模型平台|Search provider/i.test(i.getAttribute('placeholder')||'')),
                bodyHead:(document.body.innerText||'').slice(0,160)};
            })()""")
            if "/settings" in (chk.get("hash") or "") and (chk.get("hasProviderSearch") or chk.get("inputCount", 0) > 0):
                rendered = True
                ev["settings_render"] = chk
                break
        if not rendered:
            ev["settings_render"] = await page.evaluate(r"""(() => ({hash:location.hash,
              body:(document.body.innerText||'').slice(-1200),
              bodyLen:(document.body.innerText||'').length,
              inputs:[...document.querySelectorAll('input')].filter(e=>e.offsetParent!==null).length,
              hasSpin: !!document.querySelector('.ant-spin')}))()""")
            # fallback: direct deep link once (sanctioned route)
            await page.evaluate("() => { location.hash = '#/settings/provider?id=deepseek'; }")
            await asyncio.sleep(6)
            chk2 = await page.evaluate(r"""(() => ({hash:location.hash,
              bodyTail:(document.body.innerText||'').slice(-600),
              inputs:[...document.querySelectorAll('input')].filter(e=>e.offsetParent!==null).length}))()""")
            ev["settings_render_fallback"] = chk2
            if chk2.get("inputs", 0) == 0:
                ev["verdict"] = "BLOCKED"
                ev["blocked_code"] = "settings_provider_blank_render"
                open(OUT, "w", encoding="utf-8").write(json.dumps(ev, ensure_ascii=False, indent=2))
                return 3

        # 2) deep link selects deepseek deterministically (route is the sanctioned entry)
        progress("open_deepseek")
        await page.evaluate("() => { location.hash = '#/settings/provider?id=deepseek'; }")
        try:
            await page.wait_for_selector('input[type="password"]', timeout=25000)
        except Exception:
            ev["deepseek_render"] = await page.evaluate(r"""(() => ({hash:location.hash,
              bodyTail:(document.body.innerText||'').slice(-1200),
              hasPassword: !!document.querySelector('input[type=password]')}))()""")
            ev["verdict"] = "BLOCKED"
            ev["blocked_code"] = "deepseek_provider_setting_not_rendered"
            open(OUT, "w", encoding="utf-8").write(json.dumps(ev, ensure_ascii=False, indent=2))
            return 3

        ev["deepseek_render"] = await page.evaluate(r"""(() => ({hash:location.hash,
          bodyHead:(document.body.innerText||'').slice(0,400),
          hasPassword: !!document.querySelector('input[type=password]')}))()""")

        # 3a) API key via native setter (never logged)
        progress("fill_key")
        r = await set_input_value(page, 'input[type="password"]', key)
        ev["steps"].append({"step": "fill_api_key", "at": el(), "ok": r.get("ok"), "valueLen": r.get("valueLen"),
                            "note": "key value never recorded"})
        await asyncio.sleep(0.5)

        # 3b) API host (active host field = apiHost by default)
        progress("fill_host")
        host_res = await page.evaluate(
            """(host) => {
              const inputs=[...document.querySelectorAll('input')].filter(e=>e.offsetParent!==null);
              const el=inputs.find(i=>/API 地址|API host/i.test(i.getAttribute('placeholder')||'')) ||
                       inputs.find(i=>i.type==='text' && /deepseek/i.test(i.value||''));
              if(!el) return {found:false};
              const setter=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
              setter.call(el, host);
              el.dispatchEvent(new Event('input',{bubbles:true}));
              el.dispatchEvent(new Event('change',{bubbles:true}));
              el.focus(); el.blur();
              return {found:true, placeholder:el.getAttribute('placeholder'), valueLen:(el.value||'').length};
            }""",
            api_host,
        )
        ev["steps"].append({"step": "fill_api_host", "at": el(), "apiHost": api_host, "result": host_res})
        await asyncio.sleep(0.6)

        # 3c) enable provider switch (first visible switch in provider setting)
        progress("enable_provider")
        sw = await page.evaluate(r"""(() => {
          const sw=[...document.querySelectorAll('button[role="switch"]')].find(e=>e.offsetParent!==null);
          if(!sw) return {found:false};
          const before=sw.getAttribute('aria-checked');
          if(before!=='true') sw.click();
          return {found:true, before};
        })()""")
        ev["steps"].append({"step": "enable_provider_switch", "at": el(), "result": sw})
        await asyncio.sleep(0.8)

        # 4) model presence check + add via UI if absent
        progress("ensure_model")
        models = await page.evaluate("() => (window.store.getState().llm.providers||[]).find(p=>p.id==='deepseek')?.models?.map(m=>m.id) || []")
        ev["models_before"] = models
        if model_id not in models:
            # The MODEL add button is icon-only; the provider-list add button carries text "添加".
            plus = await page.evaluate(r"""(() => {
              const btns=[...document.querySelectorAll('button')].filter(e=>e.offsetParent!==null && !e.closest('.ant-modal'));
              const cands=btns.filter(x=>x.querySelector('svg.lucide-plus') && !(x.innerText||'').trim());
              const b=cands.find(x=>x.getBoundingClientRect().x>300) || cands[0];
              if(!b) return {found:false, total:btns.length};
              b.click();
              const r=b.getBoundingClientRect();
              return {found:true, x:Math.round(r.x), y:Math.round(r.y)};
            })()""")
            ev["steps"].append({"step": "open_add_model", "at": el(), "result": plus})
            if plus.get("found"):
                await asyncio.sleep(1.0)
                modal_info = await page.evaluate(r"""(() => {
                  const mods=[...document.querySelectorAll('.ant-modal')].filter(e=>e.offsetParent!==null);
                  const m=mods[mods.length-1];
                  if(!m) return {found:false};
                  return {found:true, text:(m.innerText||'').slice(0,120),
                    inputs:[...m.querySelectorAll('input')].map(i=>i.getAttribute('placeholder')),
                    buttons:[...m.querySelectorAll('button')].map(b=>({type:b.getAttribute('type'), text:(b.innerText||'').trim().slice(0,30)}))};
                })()""")
                ev["steps"].append({"step": "add_model_modal", "at": el(), "result": modal_info})
                mid = await page.evaluate(
                    """(mid) => {
                      const mods=[...document.querySelectorAll('.ant-modal')].filter(e=>e.offsetParent!==null);
                      const modal=mods[mods.length-1];
                      if(!modal) return {ok:false, reason:'no_modal'};
                      const inp=[...modal.querySelectorAll('input')].find(i=>/gpt-3.5-turbo|模型 ID/i.test(i.getAttribute('placeholder')||'')) || modal.querySelector('input');
                      if(!inp) return {ok:false, reason:'no_input'};
                      const setter=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
                      setter.call(inp, mid);
                      inp.dispatchEvent(new Event('input',{bubbles:true}));
                      inp.dispatchEvent(new Event('change',{bubbles:true}));
                      return {ok:true, valueLen:(inp.value||'').length};
                    }""",
                    model_id,
                )
                await asyncio.sleep(0.5)
                submit = await page.evaluate(r"""(() => {
                  const mods=[...document.querySelectorAll('.ant-modal')].filter(e=>e.offsetParent!==null);
                  const modal=mods[mods.length-1];
                  if(!modal) return {ok:false};
                  const btn=modal.querySelector('button[type="submit"]') ||
                            [...modal.querySelectorAll('button')].find(b=>/添加模型|Add model/i.test(b.innerText||''));
                  if(!btn) return {ok:false, reason:'no_submit',
                    buttons:[...modal.querySelectorAll('button')].map(b=>({type:b.getAttribute('type'), text:(b.innerText||'').trim().slice(0,30)}))};
                  btn.click(); return {ok:true, clicked:(btn.innerText||'').trim().slice(0,30)};
                })()""")
                ev["steps"].append({"step": "add_model", "at": el(), "model_id": model_id, "fill": mid, "submit": submit})
                await asyncio.sleep(1.8)
                ev["modal_after_add"] = await page.evaluate("() => [...document.querySelectorAll('.ant-modal')].filter(e=>e.offsetParent!==null).length")
                if ev["modal_after_add"]:
                    ev["steps"].append({"step": "close_add_model_modal", "at": el(), "result": await close_open_modals(page)})
        models_after = []
        for _ in range(8):
            models_after = await page.evaluate("() => (window.store.getState().llm.providers||[]).find(p=>p.id==='deepseek')?.models?.map(m=>m.id) || []")
            if model_id in models_after:
                break
            await asyncio.sleep(0.5)
        ev["models_after"] = models_after

        # snapshot provider state before leaving settings
        st_provider = await page.evaluate(STORE_EXPR)
        ev["provider_state"] = {"deepseek": (st_provider or {}).get("deepseek")}

        # 5) switch active assistant model via real model picker
        progress("select_assistant_model")
        await page.evaluate("() => { location.hash = '#/'; }")
        await asyncio.sleep(2.5)
        opened = await page.evaluate(r"""(() => {
          const btns=[...document.querySelectorAll('button')].filter(e=>e.offsetParent!==null);
          const b=btns.find(x=>x.querySelector('svg.lucide-chevrons-up-down'));
          if(!b) return {found:false};
          b.click(); return {found:true, text:(b.innerText||'').trim().slice(0,60)};
        })()""")
        ev["steps"].append({"step": "open_model_picker", "at": el(), "result": opened})
        if opened.get("found"):
            try:
                await page.wait_for_selector('div.ant-modal input', timeout=8000)
            except Exception:
                pass
            await asyncio.sleep(0.5)
            searched = await page.evaluate(
                """(mid) => {
                  const modal=[...document.querySelectorAll('div.ant-modal')].find(e=>e.offsetParent!==null);
                  if(!modal) return {ok:false, reason:'no_modal'};
                  const inp=[...modal.querySelectorAll('input')].find(i=>/搜索模型|Search model/i.test(i.getAttribute('placeholder')||'')) || modal.querySelector('input');
                  if(!inp) return {ok:false, reason:'no_search'};
                  const setter=Object.getOwnPropertyDescriptor(window.HTMLInputElement.prototype,'value').set;
                  setter.call(inp, mid);
                  inp.dispatchEvent(new Event('input',{bubbles:true}));
                  inp.dispatchEvent(new Event('change',{bubbles:true}));
                  return {ok:true};
                }""",
                model_id,
            )
            await asyncio.sleep(1.8)
            ev["model_picker_modal"] = await page.evaluate(r"""(() => {
              const mods=[...document.querySelectorAll('.ant-modal')].filter(e=>e.offsetParent!==null);
              const m=mods[mods.length-1];
              if(!m) return {found:false};
              return {found:true, text:(m.innerText||'').slice(0,300),
                modals:mods.length};
            })()""")
            rowrect = await page.evaluate(
                """(mid) => {
                  const mods=[...document.querySelectorAll('.ant-modal')].filter(e=>e.offsetParent!==null);
                  const modal=mods[mods.length-1];
                  if(!modal) return {ok:false, reason:'no_modal'};
                  const cands=[...modal.querySelectorAll('div')].filter(e=>{
                    if(e.offsetParent===null) return false;
                    if((e.textContent||'').trim()!==mid) return false;
                    const r=e.getBoundingClientRect();
                    return r.height>=30 && r.height<=44 && r.width>200;
                  });
                  if(!cands.length) return {ok:false, reason:'no_item', text:(modal.innerText||'').slice(0,300)};
                  const row=cands[cands.length-1];
                  const r=row.getBoundingClientRect();
                  return {ok:true, tag:row.tagName, cls:(row.className&&row.className.toString?row.className.toString():'').slice(0,60),
                    x:Math.round(r.x+r.width/2), y:Math.round(r.y+r.height/2)};
                }""",
                model_id,
            )
            picked = {"ok": False, "reason": "no_row"}
            if rowrect.get("ok"):
                await page.mouse.click(rowrect["x"], rowrect["y"])
                picked = {"ok": True, "via": "mouse_click", "rect": rowrect}
            ev["pick_row"] = rowrect
            ev["steps"].append({"step": "pick_model", "at": el(), "search": searched, "result": picked})
            await asyncio.sleep(1.2)

        # 6) verify
        progress("verify")
        st = await page.evaluate(STORE_EXPR)
        ev["store_after"] = st
        prov = (st or {}).get("deepseek") or {}
        asst_list = (st or {}).get("assistants") or []
        target_hit = [a for a in asst_list
                      if ((a.get("model") or {}).get("id") == model_id and (a.get("model") or {}).get("provider") == "deepseek")]
        dom_model = await page.evaluate(r"""(() => {
          const b=[...document.querySelectorAll('button')].find(x=>x.querySelector('svg.lucide-chevrons-up-down'));
          return b ? (b.innerText||'').trim().slice(0,80) : null;
        })()""")
        ev["dom_model_button"] = dom_model
        checks = {
            "provider_has_key": bool(prov.get("hasKey")),
            "provider_enabled": prov.get("enabled") is True,
            "host_set": (prov.get("apiHost") or "").startswith(api_host),
            "model_present": model_id in (prov.get("models") or []),
            "assistant_model_is_target": len(target_hit) > 0 and model_id in (dom_model or ""),
        }
        ev["checks"] = checks
        ev["verdict"] = "PASS" if all(checks.values()) else "BLOCKED"
        if ev["verdict"] != "PASS":
            ev["blocked_code"] = "configure_incomplete"
        try:
            await page.screenshot(path=os.path.join(HERE, "provider_configured.png"))
        except Exception:
            pass
        open(OUT, "w", encoding="utf-8").write(json.dumps(ev, ensure_ascii=False, indent=2))
        print("CONFIG_VERDICT", json.dumps({"verdict": ev["verdict"], "checks": checks, "elapsed": el()},
                                           ensure_ascii=False), flush=True)
        return 0 if ev["verdict"] == "PASS" else 3


if __name__ == "__main__":
    try:
        rc = asyncio.run(main())
    except Exception as e:  # noqa: BLE001
        print("CONFIG_EXCEPTION", type(e).__name__, str(e)[:300])
        rc = 4
    sys.exit(rc)

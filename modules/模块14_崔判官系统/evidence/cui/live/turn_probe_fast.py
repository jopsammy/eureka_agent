# -*- coding: utf-8 -*-
"""F38/WP13 MDLT live — turn_probe 快速克隆（带硬 deadline）。

克隆自 test_reports/f21/r10/w10_3/scripts/turn_probe.py（原文不改）。
相对原版仅改超时/上限（归因：原版 DB 360s + DOM 60s = 420s > §4.16 单次≤300s；
connect_over_cdp 20s 无兜底 → 上一叶卡死。这是器械/方法论问题，不是产品红）。

用法：python turn_probe_fast.py <cdp> <vite_marker> <needle> <other_needle|-> <out_json>
观测链：① POST /messages content 非空 ② 核 DB 三件套 ③ DOM needle>0 且 other=0 ④ 器械自检。
纪律：只读 DB；不 spawn 进程；不 kill 任何进程；总脚本 hard deadline 180s 内落盘。
"""
import asyncio
import json
import os
import sqlite3
import sys
import time

sys.path.insert(0, r"D:\eureka_agent\test_reports\f16_live\pw_probe")
from playwright.async_api import async_playwright  # noqa: E402
from pw_prewarm import prewarm  # noqa: E402

CDP = int(sys.argv[1]) if len(sys.argv) > 1 else 9553
VITE = sys.argv[2] if len(sys.argv) > 2 else "5393"
NEEDLE = sys.argv[3] if len(sys.argv) > 3 else "W10-3-X-" + time.strftime("%H%M%S")
OTHER = sys.argv[4] if len(sys.argv) > 4 else "-"
OUT = sys.argv[5] if len(sys.argv) > 5 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "turn_fast_%d.json" % CDP)
DB = os.path.expanduser("~/.local/share/opencode/opencode-dev.db")

# ---- fast/deterministic limits (only diffs vs original) ----
HARD_DEADLINE_S = 180      # 总脚本上限（§4.16 ≤300s 之内）
DB_POLL_S = 90             # 原 360
DOM_POLL_S = 30            # 原 60
CONNECT_TIMEOUT_MS = 15000 # 原 20000
PREWARM_TIMEOUT_S = 15     # 原无兜底

res = {"asOf": time.strftime("%Y-%m-%d %H:%M:%S"), "cdp": CDP, "vite": VITE,
       "needle": NEEDLE, "other_needle": OTHER, "steps": [], "posts": [], "db": {}, "dom": {},
       "limits": {"hard_deadline_s": HARD_DEADLINE_S, "db_poll_s": DB_POLL_S,
                  "dom_poll_s": DOM_POLL_S, "connect_timeout_ms": CONNECT_TIMEOUT_MS,
                  "prewarm_timeout_s": PREWARM_TIMEOUT_S}}


def _ts(t=None):
    t = t if t is not None else time.time()
    lt = time.localtime(t)
    return "%02d:%02d:%02d.%03d" % (lt.tm_hour, lt.tm_min, lt.tm_sec, int((t % 1) * 1000))


def step(k, v, t=None):
    if isinstance(v, dict):
        e = {"step": k, "t": t or _ts(), **v}
    else:
        e = {"step": k, "t": t or _ts(), "v": v}
    res["steps"].append(e)
    print("[step]", CDP, k, json.dumps(v, ensure_ascii=False)[:220], flush=True)


def db_classify(needle):
    """返回 needle 在核 DB 的命中分类（user_text/tool/assistant_text + 会话/时间）。"""
    out = {"user_text": [], "tool": [], "assistant_text": [], "error": None}
    try:
        c = sqlite3.connect("file:%s?mode=ro" % DB, uri=True, timeout=5)
        rows = list(c.execute(
            "SELECT p.session_id, p.message_id, p.time_created, p.data, m.data "
            "FROM part p JOIN message m ON p.message_id = m.id "
            "WHERE p.data LIKE ? ORDER BY p.time_created ASC", ("%" + needle + "%",)))
        c.close()
    except Exception as e:  # noqa: BLE001
        out["error"] = str(e)[:160]
        return out
    for sid, mid, tcr, pdata, mdata in rows:
        try:
            p = json.loads(pdata)
            m = json.loads(mdata)
        except Exception:
            continue
        ptype = p.get("type")
        role = m.get("role")
        rec = {"session": sid, "message": mid, "t": tcr, "type": ptype, "role": role}
        if ptype == "tool":
            rec["tool"] = p.get("tool")
            out["tool"].append(rec)
        elif ptype == "text" and role == "user":
            out["user_text"].append(rec)
        elif ptype == "text" and role == "assistant":
            out["assistant_text"].append(rec)
    return out


async def main():
    steps_t0 = time.time()
    try:
        pw_res = await asyncio.wait_for(prewarm("http://127.0.0.1:%d" % CDP), timeout=PREWARM_TIMEOUT_S)
        res["prewarm"] = {"ok": bool(pw_res.get("ok")), "targets": len(pw_res.get("targets") or []),
                          "woken": len(pw_res.get("woken") or []), "errors": pw_res.get("errors")}
    except Exception as e:  # noqa: BLE001
        res["prewarm"] = {"ok": False, "error": "%s: %s" % (type(e).__name__, str(e)[:200])}
    step("prewarm", {"elapsed_s": round(time.time() - steps_t0, 1), **(res.get("prewarm") or {})})
    async with async_playwright() as pw:
        b = await pw.chromium.connect_over_cdp("http://127.0.0.1:%d" % CDP, timeout=CONNECT_TIMEOUT_MS)
        pages = [p for ctx in b.contexts for p in ctx.pages]
        page = next((p for p in pages if VITE in p.url), pages[0])
        step("page", {"url": page.url, "n_pages": len(pages)})
        try:
            await page.bring_to_front()
            step("bring_to_front", {"ok": True})
        except Exception as e:  # noqa: BLE001
            step("bring_to_front", {"ok": False, "err": str(e)[:80]})

        # W9-B 网络捕获：渲染层 POST .../messages
        def on_request(req):
            try:
                if req.method == "POST" and "/messages" in req.url:
                    body = None
                    try:
                        body = req.post_data
                    except Exception:
                        body = None
                    entry = {"t": _ts(), "url": req.url,
                             "body": (body or "")[:400], "len": len(body) if body else 0}
                    if body:
                        try:
                            j = json.loads(body)
                            c = j.get("content")
                            entry["content_len"] = len(c) if isinstance(c, str) else -1
                            entry["content_head"] = (c or "")[:120] if isinstance(c, str) else None
                            entry["has_needle"] = bool(isinstance(c, str) and NEEDLE in c)
                        except Exception:
                            entry["parse"] = "fail"
                    res["posts"].append(entry)
            except Exception:
                pass
        page.on("request", on_request)
        page.on("response", lambda r: res["posts"].append({"t": _ts(), "resp_url": r.url[:160], "status": r.status}) if r.request.method == "POST" and "/messages" in r.url else None)

        # 0) onboarding 状态（先只读）
        ob0 = await page.evaluate("(() => ({flag: localStorage.getItem('onboarding-completed'), hash: location.hash}))()")
        step("onboarding_before", ob0)
        if (ob0 or {}).get("flag") != "true":
            # 器械修正：原版 setTimeout(reload)+立刻 evaluate 在全新实例上会撞
            # "Execution context was destroyed"（导航竞态）。改为受控 reload + 有界重试。
            t_origin = await page.evaluate("performance.timeOrigin")
            await page.evaluate("localStorage.setItem('onboarding-completed','true')")
            try:
                await page.reload(wait_until="domcontentloaded", timeout=15000)
            except Exception as e:  # noqa: BLE001
                step("onboarding_reload", {"err": str(e)[:140]})
            ob1 = None
            for _ in range(10):
                try:
                    await page.wait_for_load_state("domcontentloaded", timeout=5000)
                except Exception:
                    pass
                try:
                    ob1 = await page.evaluate("(() => ({flag: localStorage.getItem('onboarding-completed'), hash: location.hash, to: performance.timeOrigin}))()")
                    break
                except Exception as e:  # noqa: BLE001
                    step("onboarding_readback_retry", {"err": str(e)[:100]})
                    await asyncio.sleep(1.2)
            if ob1 is None:
                ob1 = {"flag": "unknown", "hash": "", "to": None, "readback": "failed"}
            step("onboarding_after", {**ob1, "timeOrigin_changed": ob1.get("to") != t_origin})
            await asyncio.sleep(1.5)
        else:
            step("onboarding_after", {"skipped": True})

        # 1) 确保 #/agents
        if "/agents" not in (await page.evaluate("location.hash") or ""):
            await page.evaluate("location.hash = '#/agents'")
            await asyncio.sleep(2.5)

        # 2) 找 textarea；无则走「新建 Agent」流（t6c4 配方）
        async def visible_textareas():
            return await page.evaluate("(() => Array.from(document.querySelectorAll('textarea')).filter(t => t.offsetParent !== null).length)()")

        n_ta = await visible_textareas()
        step("textarea_probe", {"n": n_ta})
        if not n_ta:
            click_new = r"""(() => {
              const bs = Array.from(document.querySelectorAll('button'));
              const b = bs.find(x => /(新建|添加|创建)\s*Agent/.test((x.textContent || '')));
              if (!b) return { found: false, texts: bs.map(x => (x.textContent || '').trim()).filter(Boolean).slice(0, 30) };
              b.click(); return { found: true, text: (b.textContent || '').trim() };
            })()"""
            r1 = {"found": False}
            for _ in range(12):
                r1 = await page.evaluate(click_new)
                if r1.get("found"):
                    break
                await asyncio.sleep(1.0)
            step("click_new_agent", r1)
            if r1.get("found"):
                try:
                    await page.wait_for_selector(".ant-modal-content", timeout=8000)
                    await page.locator(".ant-modal-content .ant-select").first.click(timeout=5000)
                    await asyncio.sleep(0.6)
                    r2 = await page.evaluate("""(() => {
                      const items = Array.from(document.querySelectorAll('.ant-select-item-option'));
                      const it = items.find(x => /Eureka/i.test(x.textContent || ''));
                      if (!it) return { ok: false, opts: items.map(x => (x.textContent||'').trim()).slice(0,10) };
                      it.click(); return { ok: true, picked: (it.textContent||'').trim() };
                    })()""")
                    step("pick_eureka", r2)
                except Exception as e:  # noqa: BLE001
                    step("pick_eureka", {"err": str(e)[:140]})
                await asyncio.sleep(0.4)
                r3 = await page.evaluate("""(() => {
                  const btns = Array.from(document.querySelectorAll('.ant-modal button'));
                  const ok = btns.find(x => x.classList.contains('ant-btn-primary')) || btns[btns.length-1];
                  if (!ok) return { ok: false };
                  ok.click(); return { ok: true, text: (ok.textContent||'').trim() };
                })()""")
                step("submit_agent", r3)
                for _ in range(20):
                    if await visible_textareas():
                        break
                    await asyncio.sleep(1.5)
            step("textarea_ready", {"n": await visible_textareas()})

        # 3) TRUSTED 注入（键盘）
        prompt = "请用 bash 工具执行命令: echo %s 然后把命令的原始输出原样告诉我。" % NEEDLE
        ta = page.locator("textarea[placeholder*='输入消息']").last
        if await ta.count() == 0:
            ta = page.locator("textarea:visible").last
        try:
            await ta.click(timeout=4000)
            step("click_input", {"ok": True, "mode": "normal"})
        except Exception as e:  # noqa: BLE001 —— 失焦窗 rAF 节流致 stability 检查超时 → JS focus 回退
            try:
                await ta.evaluate("el => { el.focus(); }")
                step("click_input", {"ok": True, "mode": "js_focus_fallback", "err": str(e)[:80]})
            except Exception as e2:  # noqa: BLE001
                step("click_input", {"ok": False, "err": str(e2)[:120]})
        active = await page.evaluate("(() => { const a = document.activeElement; return a ? (a.tagName + ':' + (a.getAttribute('placeholder')||'').slice(0,20)) : 'none'; })()")
        step("active_element", {"el": active})
        await page.keyboard.type(prompt, delay=8)
        val = ""
        try:
            val = await ta.evaluate("el => el.value") or ""
        except Exception:
            pass
        inj_mode = "keyboard_type"
        if val != prompt:
            # 回退 1：insert_text（IME 路径）
            try:
                await ta.evaluate("el => { el.value = ''; el.dispatchEvent(new Event('input', {bubbles:true})); }")
                await ta.evaluate("el => el.focus()")
                await page.keyboard.insert_text(prompt)
                val = await ta.evaluate("el => el.value") or ""
                inj_mode = "insert_text_fallback"
            except Exception:
                pass
        if val != prompt:
            # 回退 2：原生 setter + input 事件（t6c4 配方）
            try:
                val = await page.evaluate("""(el) => {
                  const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, 'value').set;
                  setter.call(el, %s);
                  el.dispatchEvent(new Event('input', { bubbles: true }));
                  return el.value;
                }""" % json.dumps(prompt), await ta.element_handle()) or ""
                inj_mode = "native_setter_fallback"
            except Exception:
                pass
        step("typed", {"len": len(prompt), "readback_len": len(val), "readback_match": val == prompt, "mode": inj_mode})
        res["injection_readback"] = {"len": len(val), "match": val == prompt, "active": active, "mode": inj_mode}
        await asyncio.sleep(0.3)
        t_enter = time.time()
        await page.keyboard.press("Enter")
        step("enter", {"pressed": True, "t_epoch": round(t_enter, 3)})
        res["t_enter_epoch"] = t_enter

        # 4) 核 DB 三件套轮询（至多 90s）
        first = {"user_text": None, "tool": None, "assistant_text": None}
        cls = {}
        t0 = time.time()
        while time.time() - t0 < DB_POLL_S:
            cls = db_classify(NEEDLE)
            for k in first:
                if first[k] is None and cls.get(k):
                    first[k] = round(time.time() - t_enter, 1)
            if first["user_text"] is not None and first["tool"] is not None and first["assistant_text"] is not None:
                break
            await asyncio.sleep(3)
        res["db"] = {"first_seen_s": first, "counts": {k: len(cls.get(k) or []) for k in first},
                     "sessions": sorted({r["session"] for kk in first for r in (cls.get(kk) or [])}),
                     "error": cls.get("error")}
        step("db_triple", res["db"])

        # 5) DOM 检查（needle 命中 >0；other needles 全 0）
        dom = {"needle_count": None, "other_counts": {}, "other_total": None, "anchor_ok": False}
        t_dom = time.time()
        while time.time() - t_dom < DOM_POLL_S:
            d = await page.evaluate("""(args) => {
              const esc = s => s.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&');
              const txt = document.body ? document.body.innerText : '';
              const cnt = s => (txt.match(new RegExp(esc(s), 'g')) || []).length;
              const n = cnt(args[0]);
              const others = args[1] ? args[1].split(',').filter(Boolean) : [];
              const oc = {};
              let ot = 0;
              for (const o of others) { oc[o] = cnt(o); ot += oc[o]; }
              return { n, oc, ot, tail: txt.replace(/\\s+/g, ' ').slice(-260), len: txt.length };
            }""", [NEEDLE, OTHER])
            dom["needle_count"] = d.get("n")
            dom["other_counts"] = d.get("oc")
            dom["other_total"] = d.get("ot")
            dom["tail"] = d.get("tail")
            dom["body_len"] = d.get("len")
            if (d.get("n") or 0) > 0:
                break
            await asyncio.sleep(3)
        dom["anchor_ok"] = (dom.get("needle_count") or 0) > 0
        res["dom"] = dom
        step("dom_check", {k: dom[k] for k in ("needle_count", "other_total", "anchor_ok", "body_len")})

        try:
            await b.close()
        except Exception as e:  # noqa: BLE001
            step("browser_close", {"ok": False, "err": str(e)[:120]})

    # 6) 判定
    db_ok = all((res["db"].get("counts") or {}).get(k, 0) > 0 for k in ("user_text", "tool", "assistant_text"))
    posts_c = [p for p in res["posts"] if "content_len" in p]
    post_ok = any(p.get("content_len", -1) > 0 and p.get("has_needle") for p in posts_c)
    dom_ok = res["dom"].get("anchor_ok") and res["dom"].get("other_total") == 0
    res["checks"] = {"db_triple": db_ok, "post_content_nonempty": post_ok,
                     "post_count": len(posts_c), "dom_present": res["dom"].get("anchor_ok"),
                     "dom_other_absent": res["dom"].get("other_total") == 0,
                     "injection_readback_ok": bool((res.get("injection_readback") or {}).get("match"))}
    if db_ok and post_ok and dom_ok:
        res["verdict"] = "PASS"
    elif (res["db"].get("counts") or {}).get("user_text", 0) > 0 and (res["db"].get("counts") or {}).get("tool", 0) > 0:
        res["verdict"] = "PARTIAL"
    else:
        res["verdict"] = "FAIL"
    return res


t_start = time.time()
try:
    r = asyncio.run(asyncio.wait_for(main(), timeout=HARD_DEADLINE_S))
except asyncio.TimeoutError:
    r = res
    r["verdict"] = "BLOCKED"
    r["blocked_reason"] = "hard_deadline_%ds_exceeded" % HARD_DEADLINE_S
except Exception as e:  # noqa: BLE001 —— 异常也落盘（部分证据保真）
    r = res
    r["verdict"] = "ERROR"
    r["error"] = "%s: %s" % (type(e).__name__, str(e)[:300])
r["total_elapsed_s"] = round(time.time() - t_start, 1)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
try:
    with open(OUT, "w", encoding="utf-8") as f:
        json.dump(r, f, ensure_ascii=False, indent=1, default=str)
    print("verdict:", r.get("verdict"), "| checks:", json.dumps(r.get("checks"), ensure_ascii=False),
          "| elapsed_s:", r.get("total_elapsed_s"))
except Exception as e:  # noqa: BLE001
    print("WRITE_FAILED:", e)
sys.exit(0 if r.get("verdict") == "PASS" else 1)

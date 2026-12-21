# -*- coding: utf-8 -*-
"""f13 T9-A.4 MDLT：lazyWithReload 真实 dev 机械活测（案卷 = evidence/T9A/a4_mdlt_case.md）。

环境：electron-vite dev @ 5173，CDP @ 9333。注入 = CDP Fetch 域拦截
`/src/pages/settings/SettingsPage.tsx` 并 failRequest（fail-once / fail-always 两场景）。
结果落盘：evidence/T9A/a4_mdlt_result.json + 本脚本 stdout（重定向到 a4_mdlt_stdout.txt）。
"""
import asyncio
import json
import time
import urllib.request

import websockets

CDP_HTTP = "http://127.0.0.1:9333/json"
EV = r"d:\eureka_agent\.trae\documents\f13-infra-sweep\evidence\T9A"
MARKER_EXPR = "sessionStorage.getItem('lazy-reload:settings')"
SETTINGS_FEATURE = "!!document.querySelector('a[href*=\"#/settings/provider\"]')"
ERR_TEXT = "已自动刷新一次仍未恢复"

# 窗口标定（案卷 §3）：DOM/导航等待 30s = 实测暖态 reload+引导+重试 3~8s × 4~6 安全系数；
# 不循环静默窗 12s ≥ 2× 首个 reload 后重试周期。
NAV_WAIT_S = 30
DOM_WAIT_S = 30
QUIET_S = 12


class CDP:
    def __init__(self):
        self.mid = 0
        self.pending = {}
        self.nav_events = []      # 主框 frameNavigated 时间戳
        self.fail_count = 0
        self.continue_count = 0
        self.fail_mode = "once"   # 'once' | 'always'
        self.failed_once = False
        self.log = []

    async def connect(self):
        targets = json.loads(urllib.request.urlopen(CDP_HTTP, timeout=5).read())
        page = next(t for t in targets if t["type"] == "page" and "5173" in t["url"])
        self.target_url = page["url"]
        self.ws = await websockets.connect(page["webSocketDebuggerUrl"], max_size=50 * 1024 * 1024)
        self.reader = asyncio.create_task(self._read())

    async def _read(self):
        async for raw in self.ws:
            msg = json.loads(raw)
            if "id" in msg:
                fut = self.pending.pop(msg["id"], None)
                if fut and not fut.done():
                    fut.set_result(msg)
                continue
            m = msg.get("method")
            if m == "Page.frameNavigated":
                f = msg["params"]["frame"]
                if not f.get("parentId"):
                    self.nav_events.append(time.time())
                    self.log.append({"t": time.time(), "ev": "frameNavigated", "url": f.get("url", "")[:120]})
            elif m == "Fetch.requestPaused":
                asyncio.create_task(self._handle_paused(msg["params"]))

    async def _handle_paused(self, p):
        rid = p["requestId"]
        url = p["request"]["url"]
        should_fail = self.fail_mode == "always" or (self.fail_mode == "once" and not self.failed_once)
        if self.fail_mode == "off":
            should_fail = False
        try:
            if should_fail:
                self.failed_once = True
                self.fail_count += 1
                await self.call("Fetch.failRequest", {"requestId": rid, "errorReason": "Failed"})
                self.log.append({"t": time.time(), "ev": "failRequest", "url": url[:140]})
            else:
                self.continue_count += 1
                await self.call("Fetch.continueRequest", {"requestId": rid})
                self.log.append({"t": time.time(), "ev": "continueRequest", "url": url[:140]})
        except Exception as e:  # 目标可能在 reload 中短暂断开
            self.log.append({"t": time.time(), "ev": "paused_handle_err", "err": str(e)[:200], "url": url[:140]})

    async def call(self, method, params=None):
        self.mid += 1
        mid = self.mid
        fut = asyncio.get_event_loop().create_future()
        self.pending[mid] = fut
        await self.ws.send(json.dumps({"id": mid, "method": method, "params": params or {}}))
        msg = await asyncio.wait_for(fut, timeout=30)
        if "error" in msg:
            raise RuntimeError(f"{method}: {msg['error']}")
        return msg.get("result", {})

    async def eval(self, expr):
        r = await self.call("Runtime.evaluate", {"expression": expr, "returnByValue": True, "awaitPromise": True})
        if "exceptionDetails" in r:
            raise RuntimeError(json.dumps(r["exceptionDetails"], ensure_ascii=False)[:300])
        return r["result"].get("value")


async def wait_true(fn, timeout, interval=0.5):
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            v = await fn()
            if v:
                return True, v
        except Exception:
            pass  # reload 中途 evaluate 可能瞬时失败
        await asyncio.sleep(interval)
    return False, None


async def reset_state(cdp):
    """整页 reload 到 #/，得到未加载 SettingsPage 的新 JS 会话（React.lazy 模块级缓存
    只在成功加载后缓存，同一会话内已加载页面不再 refetch——必须先换新会话再注入）。
    全放行模式下若引导期仍触碰到 SettingsPage（应用自恢复），判污染并重试一轮。"""
    cdp.fail_mode = "off"
    clean = False
    for _ in range(2):
        cdp.continue_count = 0
        await cdp.eval("location.hash='#/'")
        await asyncio.sleep(0.5)
        await cdp.eval("location.reload()")
        await wait_true(lambda: _nav_at_least(cdp, len(cdp.nav_events) + 1), NAV_WAIT_S, 0.2)
        ok_boot, _ = await wait_true(
            lambda: cdp.eval("document.readyState==='complete' && location.hash==='#/'"), DOM_WAIT_S, 0.5)
        if ok_boot and cdp.continue_count == 0:
            clean = True
            break
    try:
        await cdp.eval(f"sessionStorage.removeItem('lazy-reload:settings'); 'cleared:'+({MARKER_EXPR}===null)")
    except Exception:
        pass
    cdp.nav_events.clear()
    cdp.fail_count = 0
    cdp.continue_count = 0
    cdp.failed_once = False
    return clean


async def scenario1(cdp):
    """自愈闭环：fail-once → 首次失败 → reload 恰好一次 → 恢复渲染 → 标记复位。"""
    r = {"scenario": "s1_selfheal"}
    await reset_state(cdp)
    cdp.fail_mode = "once"
    t0 = time.time()
    await cdp.eval("location.hash='#/settings'")

    # R1+R2b：等待恰好一次整页 reload
    ok_nav, _ = await wait_true(lambda: _nav_at_least(cdp, 1), NAV_WAIT_S, 0.2)
    r["R1_fail_injected"] = cdp.fail_count >= 1
    r["R2b_nav_occurred"] = ok_nav

    # R2a：reload commit 后立即采样标记（模块重试成功前应为 '1'）
    ok_m, marker = await wait_true(lambda: cdp.eval(MARKER_EXPR), 10, 0.2)
    r["R2a_marker_at_reload"] = marker
    r["R2a_pass"] = marker == "1"

    # R3a：恢复渲染（设置页特征锚点出现且无错误面文案）
    feat_expr = f"location.hash.startsWith('#/settings') && {SETTINGS_FEATURE} && !document.body.innerText.includes('{ERR_TEXT}')"
    ok_render, _ = await wait_true(lambda: cdp.eval(feat_expr), DOM_WAIT_S, 0.5)
    r["R3a_render_recovered"] = ok_render

    # R3b：成功加载后标记清除
    marker_after = await cdp.eval(MARKER_EXPR)
    r["R3b_marker_cleared"] = marker_after is None

    await asyncio.sleep(1.0)  # 收尾确认无二次导航
    r["R2b_nav_count"] = len(cdp.nav_events)
    r["R2b_exactly_once"] = len(cdp.nav_events) == 1
    r["fail_count"] = cdp.fail_count
    r["continue_count"] = cdp.continue_count
    r["elapsed_s"] = round(time.time() - t0, 1)
    r["pass"] = all([
        r["R1_fail_injected"], r["R2b_nav_occurred"], r["R2b_exactly_once"],
        r["R2a_pass"], r["R3a_render_recovered"], r["R3b_marker_cleared"],
    ])
    return r


async def scenario2(cdp):
    """二次失败：fail-always → reload 一次后重试仍失败 → 不再 reload + 可读错误面。"""
    r = {"scenario": "s2_failclosed"}
    r["fresh_session_clean"] = await reset_state(cdp)
    cdp.fail_mode = "always"
    t0 = time.time()
    await cdp.eval("location.hash='#/settings'")

    # R1+R2：等待首次（且应唯一一次）reload
    ok_nav, _ = await wait_true(lambda: _nav_at_least(cdp, 1), NAV_WAIT_S, 0.2)
    r["R2_nav_occurred"] = ok_nav

    # R3：reload 后重试再次失败 → ErrorBoundary 可读错误面
    err_expr = f"document.body.innerText.includes('{ERR_TEXT}') && document.body.innerText.includes('settings')"
    ok_err, _ = await wait_true(lambda: cdp.eval(err_expr), DOM_WAIT_S, 0.5)
    r["R3_readable_error_surface"] = ok_err
    if ok_err:
        r["error_text_excerpt"] = await cdp.eval(
            f"(()=>{{const t=document.body.innerText; const i=t.indexOf('{ERR_TEXT}'); return t.slice(Math.max(0,i-60), i+120)}})()")

    # R2：静默窗内不得有第二次 reload（防死循环）
    await asyncio.sleep(QUIET_S)
    r["R2_nav_count"] = len(cdp.nav_events)
    r["R2_no_loop"] = len(cdp.nav_events) == 1

    # R1：首次 + reload 后重试，两次均被注入失败
    r["R1_fail_count"] = cdp.fail_count
    r["R1_fail_both_attempts"] = cdp.fail_count >= 2
    marker = await cdp.eval(MARKER_EXPR)
    r["marker_stays_set"] = marker == "1"
    r["elapsed_s"] = round(time.time() - t0, 1)
    r["pass"] = all([
        r["R1_fail_both_attempts"], r["R2_nav_occurred"], r["R2_no_loop"],
        r["R3_readable_error_surface"], r["marker_stays_set"],
    ])
    return r


async def _nav_at_least(cdp, n):
    return len(cdp.nav_events) >= n


async def main():
    out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "checks": {}}
    cdp = CDP()
    await cdp.connect()
    out["target_url"] = cdp.target_url

    # I7 器械自检：CDP 通路 + Fetch 域可用 + HMR 已把 lazyWithReload 送达页面
    out["checks"]["eval_1plus1"] = await cdp.eval("1+1")
    await cdp.call("Page.enable")
    await cdp.call("Fetch.enable", {"patterns": [{"urlPattern": "*SettingsPage.tsx*", "requestStage": "Request"}]})
    out["checks"]["fetch_enabled"] = True
    served = await cdp.eval("fetch('/src/Router.tsx').then(r=>r.text()).then(t=>t.includes('lazyWithReload'))")
    out["checks"]["hmr_serves_lazyWithReload"] = served
    if not served:
        # HMR 未送达 → 整页 reload 一次后复验
        await cdp.eval("location.reload()")
        await asyncio.sleep(5)
        served = await cdp.eval("fetch('/src/Router.tsx').then(r=>r.text()).then(t=>t.includes('lazyWithReload'))")
        out["checks"]["hmr_serves_after_manual_reload"] = served
    if not served:
        out["fatal"] = "dev 伺服源码不含 lazyWithReload，HMR 未生效，终止"
        _dump(out, cdp)
        return

    out["s1"] = await scenario1(cdp)
    _dump(out, cdp)  # 增量落盘：防长跑被外部中断后证据丢失
    out["s2"] = await scenario2(cdp)

    # 清理：关拦截、清标记、回首页
    try:
        await cdp.call("Fetch.disable")
        await cdp.eval("sessionStorage.removeItem('lazy-reload:settings'); location.hash='#/'")
    except Exception as e:
        out["cleanup_err"] = str(e)[:200]

    out["overall_pass"] = bool(out["s1"].get("pass") and out["s2"].get("pass"))
    _dump(out, cdp)


def _dump(out, cdp):
    out["event_log"] = cdp.log[-80:]
    path = EV + r"\a4_mdlt_result.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False, indent=1))
    print("saved:", path)


if __name__ == "__main__":
    asyncio.run(main())

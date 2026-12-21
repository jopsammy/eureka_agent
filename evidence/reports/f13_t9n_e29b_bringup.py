# -*- coding: utf-8 -*-
"""T9-N6a/E29-β：CDP 路径拉起 opencode 核（4096）——等价「一键启动 Eureka Agent」。

先例 = evidence/B0/13_证据通道自检.md §5 + f13_kernel_ensure.py（window.api.kernel.ensureReady）。
本脚本先切 agent 路由，再 ensureReady，再等 4096 /api/health。
"""
import json
import sys
import time
import urllib.request

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, r"d:\eureka_agent\test_reports")
from f13_t9n_e29b_cdp import ev  # noqa: E402

GOTO = r"""(async () => {
  if (!location.hash.includes('/agents')) location.hash = '#/agents';
  await new Promise(r => setTimeout(r, 4500));
  return JSON.stringify({
    href: location.href,
    navPresent: !!document.querySelector('.agent-navbar'),
    bbNodes: document.querySelectorAll('[data-blackbox]').length,
    inputShell: !!document.querySelector('[data-testid=agent-session-inputbar-shell]'),
    kernelApi: !!(window.api && window.api.kernel),
    kernelKeys: window.api && window.api.kernel ? Object.keys(window.api.kernel) : null
  });
})()"""

ENSURE = r"""(async () => {
  const t0 = Date.now();
  const out = { api: typeof (window.api && window.api.kernel) };
  try {
    const r = await window.api.kernel.ensureReady();
    out.ok = true; out.ms = Date.now() - t0; out.result = r === undefined ? null : r;
  } catch (e) { out.ok = false; out.ms = Date.now() - t0; out.err = String(e && e.message ? e.message : e); }
  return JSON.stringify(out);
})()"""


def health(port):
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/api/health", timeout=2) as r:
            return r.status, r.read().decode("utf-8", "replace")[:200]
    except Exception as e:
        return None, str(e)


if __name__ == "__main__":
    out = {"ts": time.strftime("%Y-%m-%d %H:%M:%S")}
    out["goto"] = ev(GOTO, timeout=60)
    print("goto ->", json.dumps(out["goto"], ensure_ascii=False))
    out["ensure"] = ev(ENSURE, timeout=180)
    print("ensure ->", json.dumps(out["ensure"], ensure_ascii=False))
    ready = False
    for _ in range(60):
        st, body = health(4096)
        if st == 200:
            ready = True
            out["health"] = {"status": st, "body": body}
            break
        out["health"] = {"status": st, "err": body}
        time.sleep(2)
    out["kernel_ready"] = ready
    print("kernel_ready =", ready, "health =", out.get("health"))
    with open(r"d:\eureka_agent\evidence\T9N\e29\beta\bringup.json", "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

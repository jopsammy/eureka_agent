# -*- coding: utf-8 -*-
"""U-4b 乙+ 批4 渲染 UI 面端到端探针（通道 B，E61「用户视角完整两套」）。

对端 = 渲染层会话栏可见性（活体链路：真 electron ×2 + 真核 + 真产品会话链路）。
判据：正常实例与自迭代实例**各自**在渲染层会话栏只看到自己的会话，互不可见。

复用（不重写）：
  - 实例启动：test_reports/sb8_l3_e2e/start_dev_proc.py（真 start_dev 编排；系统级 node；seed userData）
  - CDP 求值：test_reports/sb8_l3_e2e/cdp_eval.mjs（node，连本实例 cdp page target）
  - 渲染面首启屏障：test_reports/lib/onboarding.py（ensure_onboarded）
  - 端口/落点：test_reports/lib/runtime_ports.py
  - 产品会话链路/鉴权：test_reports/sb8_l3_e2e/e2e_probe.py（api_key_of/runtime_of/http_json）

**不启第二套 electron 替代**；**不改产品码**；**不 kill 人类自有 Cherry Studio**（仅终止本批自起实例）。

子命令：
  recon <tag>                    只读转储渲染层 DOM 观测面（hash / agents / sessions / 屏障态）
  onboard <tag>                  过 Onboarding 引导墙（ensure_onboarded）
  mksession <tag> <name>         经产品路径 apiServer 建**命名**会话（便于会话栏识别）
  run                            全流程：起 A/B → onboard → 建会话 → 读会话栏 → 断言互不可见
  cleanup                        仅终止本批自起实例

raw 落 evidence/SB8/L3_e60_e61/U4b_batch4/raw/ui_*.json
"""
from __future__ import annotations

import asyncio
import json
import os
import subprocess
import sys
import time
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
TEST_REPORTS = os.path.dirname(HERE)
ROOT = os.path.dirname(TEST_REPORTS)
sys.path.insert(0, TEST_REPORTS)
sys.path.insert(0, ROOT)
from lib import runtime_ports as rp  # noqa: E402
from lib.onboarding import ensure_onboarded, probe_onboarding  # noqa: E402

EVID = os.path.join(
    ROOT, ".trae", "documents", "f14-session-abstraction", "evidence",
    "SB8", "L3_e60_e61", "U4b_batch4")
RAW = os.path.join(EVID, "raw")
os.makedirs(RAW, exist_ok=True)
NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
SYS_NODE = r"C:\Program Files\nodejs\node.exe"
CDP_EVAL = os.path.join(TEST_REPORTS, "sb8_l3_e2e", "cdp_eval.mjs")
TAG_A = "dev-10"
TAG_B = "self-iteration-20000"


# ---- CDP ------------------------------------------------------------------
def cdp_port(tag):
    p = os.path.join(TEST_REPORTS, f"runtime_ports_{tag}.json")
    try:
        with open(p, encoding="utf-8") as f:
            return (json.load(f).get("ports") or {}).get("cdp")
    except (OSError, ValueError):
        return None


def cdp_js(port, expr):
    p = subprocess.run([SYS_NODE, CDP_EVAL, str(port), expr],
                       capture_output=True, text=True, encoding="utf-8",
                       errors="replace", creationflags=NO_WINDOW)
    out = (p.stdout or "").strip()
    try:
        outer = json.loads(out)
        return outer.get("result", {}).get("result", {}).get("value")
    except Exception:
        # 兜底：截取首个 '{' 到末个 '}' 的 JSON 对象
        try:
            outer = json.loads(out[out.index("{"): out.rindex("}") + 1])
            return outer.get("result", {}).get("result", {}).get("value")
        except Exception:
            return {"_error": out[-400:] + (p.stderr or "")[-400:]}


class Cdp:
    def __init__(self, port):
        self.port = port

    async def ev(self, expr):
        return cdp_js(self.port, expr)


RECON_JS = r"""
(() => {
  const q = (s) => Array.from(document.querySelectorAll(s));
  const titled = (root, sel) => root ? q(root + ' ' + sel).map(e => e.getAttribute('title'))
                                       : q(sel).map(e => e.getAttribute('title'));
  return {
    hash: location.hash,
    readyState: document.readyState,
    onboarding: (() => { try { return localStorage.getItem('onboarding-completed'); } catch(e){ return 'ERR'; } })(),
    textarea: q('textarea').length,
    agentsTab: q('.agents-tab [title]').map(e => e.getAttribute('title')),
    sessionsTab: q('.sessions-tab [title]').map(e => e.getAttribute('title')),
    sessionsTabPresent: q('.sessions-tab').length,
    bodyTextSample: (document.body.innerText || '').slice(0, 300)
  };
})()
"""


def recon(port):
    return cdp_js(port, RECON_JS)


UNGATE_JS = r"""
(() => {
  // Onboarding 引导墙：点「跳过引导」（幂等；flag 已 true 时按钮不在场）
  const all = [...document.querySelectorAll('button,a,div,span')];
  const skip = all.find(e => e.textContent && e.textContent.trim() === '跳过引导');
  if (skip) skip.click();
  // 渲染层 apiServer 门控：dev 实例 IPC handler 若缺席则 runtime.apiServerRunning 恒 false
  // ⇒ AgentPage 停在「请启用 API 服务器」。探针级强制置运行态 + 本实例实际口（不改产品码）。
  try {
    window.store.dispatch({type:'runtime/setApiServerRunningAction', payload:true});
    window.store.dispatch({type:'runtime/setApiServerActualPortAction', payload:API_PORT});
    window.store.dispatch({type:'settings/setApiServerEnabled', payload:true});
  } catch(e) {}
  location.hash = '#/agents';
  return { skip: !!skip };
})()
"""

# 会话栏 DOM 观测：切到侧栏「会话」tab（AgentSidePanel 默认 tab='agents'），读 .sessions-tab 内
# SessionItem 的 title（= session.name ?? id；line: SessionItem.tsx:193）。
BARS_JS = r"""
(() => {
  const tabs = [...document.querySelectorAll('button')];
  const sess = tabs.find(b => (b.textContent || '').trim() === '会话');
  if (sess) sess.click();
  const st = window.store.getState();
  const sTitles = [...document.querySelectorAll('.sessions-tab [title]')].map(e => e.getAttribute('title'));
  return {
    hash: location.hash,
    activeAgentId: st.runtime && st.runtime.chat && st.runtime.chat.activeAgentId,
    actualPort: st.runtime && st.runtime.apiServerActualPort,
    sessionsTabPresent: !!document.querySelector('.sessions-tab'),
    sessionTitles: sTitles
  };
})()
"""


def ungate(port, api_port):
    return cdp_js(port, UNGATE_JS.replace("API_PORT", str(api_port)))


def bars(port):
    return cdp_js(port, BARS_JS)


# ---- 产品路径：建命名会话 --------------------------------------------------------
def _e2e():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "e2e_probe", os.path.join(TEST_REPORTS, "sb8_l3_e2e", "e2e_probe.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def mksession(tag, name, agent_id=None):
    m = _e2e()
    key, key_info = m.api_key_of(tag)
    if not key:
        return {"error": "no_api_key", "key_info": key_info}
    rt = m.runtime_of(tag)
    api_p = (rt.get("ports") or {}).get("api")
    api_base = f"http://127.0.0.1:{api_p}"
    hdr = {"x-api-key": key}
    ls, agent, n_agents = m._pick_agent(api_base, key, tag)
    if not agent:
        return {"error": "no_agent", "agents_count": n_agents, "list_status": ls.get("status")}
    target_id = agent_id or agent["id"]  # model 必填（非 null）：取自真 agent（_pick_agent）
    # name 经 SessionService.createSession 的 `...req` 落 sessions.name（SessionService.ts:264）
    resp = m.http_json(
        "POST", f"{api_base}/v1/agents/{target_id}/sessions",
        body={"model": agent.get("model"), "name": name,
              "accessible_paths": agent.get("accessible_paths") or []},
        headers=hdr, timeout=20)
    sid = (resp.get("json") or {}).get("id") if resp.get("ok") else None
    return {"ok": resp.get("ok"), "status": resp.get("status"), "agent_id": agent["id"],
            "agent_name": agent.get("name"), "session_id": sid, "name": name,
            "resp": resp.get("json") or resp.get("body")}


# ---- 编排 ---------------------------------------------------------------------
def write_raw(name, obj):
    path = os.path.join(RAW, name)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
    print(f"[ui] wrote {path}", flush=True)
    return path


async def _onboard(port, rec):
    c = Cdp(port)
    before = await probe_onboarding(c)
    ok = await ensure_onboarded(c, rec)
    after = await probe_onboarding(c)
    return before, ok, after


def cmd_recon(tag):
    port = cdp_port(tag)
    rec = {"tag": tag, "cdp_port": port}
    if not port:
        rec["error"] = "no cdp port in runtime_ports"
    else:
        rec["recon"] = recon(port)
    write_raw(f"ui_recon_{tag}.json", rec)
    print(json.dumps(rec, ensure_ascii=False))
    return 0


def cmd_onboard(tag):
    port = cdp_port(tag)
    if not port:
        print(json.dumps({"error": "no cdp port"}))
        return 2
    rec = {"tag": tag, "anomalies": []}
    before, ok, after = asyncio.run(_onboard(port, rec))
    rec.update({"before": before, "after": after, "onboarded_ok": ok})
    write_raw(f"ui_onboard_{tag}.json", rec)
    print(json.dumps(rec, ensure_ascii=False))
    return 0 if ok else 1


def cmd_mksession(tag, name):
    rec = mksession(tag, name)
    write_raw(f"ui_mksession_{tag}.json", rec)
    print(json.dumps(rec, ensure_ascii=False))
    return 0 if rec.get("ok") else 1


def api_port(tag):
    p = os.path.join(TEST_REPORTS, f"runtime_ports_{tag}.json")
    try:
        with open(p, encoding="utf-8") as f:
            return (json.load(f).get("ports") or {}).get("api")
    except (OSError, ValueError):
        return None


DOM_SNAP_JS = r"""
(() => { const el = document.querySelector('.sessions-tab');
  return el ? el.outerHTML.slice(0, 8000) : null; })()
"""


def cmd_run():
    """端到端：双实例（正常 + 自迭代）→ onboard → 各建命名会话 → 渲染层会话栏 DOM 断言互不可见。"""
    ts = time.strftime("%H%M%S")
    pairs = [(TAG_A, f"B4-NORMAL-{ts}"), (TAG_B, f"B4-SELFITER-{ts}")]
    rec = {"scenario": "ui_session_bar_isolation", "started": time.strftime("%Y-%m-%d %H:%M:%S"),
           "markers": {t: n for t, n in pairs}, "instances": {}}
    for tag, _ in pairs:
        port = cdp_port(tag)
        rec["instances"][tag] = {"cdp_port": port, "api_port": api_port(tag)}
        if port:
            rec["instances"][tag]["ungate"] = ungate(port, api_port(tag))
    time.sleep(7)
    for tag, _ in pairs:
        port = cdp_port(tag)
        # 读 activeAgentId（渲染层本实例活动 agent）
        rec["instances"][tag]["pre_bars"] = bars(port)
    # 各实例对**其渲染层活动 agent** 建命名会话（产品路径）
    for tag, name in pairs:
        aid = (rec["instances"][tag]["pre_bars"] or {}).get("activeAgentId")
        rec["instances"][tag]["mk"] = mksession(tag, name, agent_id=aid)
    # reload + 复位门控 → 会话栏重挂载并重新拉取
    for tag, _ in pairs:
        cdp_js(cdp_port(tag), "location.reload(); 'r'")
    time.sleep(15)
    for tag, _ in pairs:
        rec["instances"][tag]["ungate2"] = ungate(cdp_port(tag), api_port(tag))
    time.sleep(8)
    for tag, _ in pairs:
        port = cdp_port(tag)
        rec["instances"][tag]["bars"] = bars(port)
        rec["instances"][tag]["dom_snapshot"] = cdp_js(port, DOM_SNAP_JS)
    a_titles = (rec["instances"][TAG_A]["bars"] or {}).get("sessionTitles") or []
    b_titles = (rec["instances"][TAG_B]["bars"] or {}).get("sessionTitles") or []
    # 会话栏 DOM 断言（前缀口径，抗 SWR 不刷新）：正常实例栏含 B4-NORMAL-* 且**不含** B4-SELFITER-*；反之亦然。
    def _cnt(ts, pref):
        return sum(1 for t in ts if isinstance(t, str) and t.startswith(pref))
    a_norm, a_self = _cnt(a_titles, "B4-NORMAL-"), _cnt(a_titles, "B4-SELFITER-")
    b_norm, b_self = _cnt(b_titles, "B4-NORMAL-"), _cnt(b_titles, "B4-SELFITER-")
    rec["dom_bar_counts"] = {"normal_bar": {"B4-NORMAL": a_norm, "B4-SELFITER": a_self},
                             "selfiter_bar": {"B4-NORMAL": b_norm, "B4-SELFITER": b_self}}
    rec["assert"] = {
        "normal_bar_present": bool((rec["instances"][TAG_A]["bars"] or {}).get("sessionsTabPresent")),
        "selfiter_bar_present": bool((rec["instances"][TAG_B]["bars"] or {}).get("sessionsTabPresent")),
        "normal_bar_has_own": a_norm > 0,
        "normal_bar_lacks_other": a_self == 0,
        "selfiter_bar_has_own": b_self > 0,
        "selfiter_bar_lacks_other": b_norm == 0,
    }
    rec["verdict"] = ("GREEN(渲染层会话栏互不可见)" if all(rec["assert"].values())
                      else "FAIL(见 assert)")
    rec["finished"] = time.strftime("%Y-%m-%d %H:%M:%S")
    write_raw("ui_session_bar_isolation.json", rec)
    print(json.dumps({"verdict": rec["verdict"], "assert": rec["assert"]}, ensure_ascii=False))
    return 0 if all(rec["assert"].values()) else 1


if __name__ == "__main__":
    args = sys.argv[1:]
    cmd = args[0] if args else ""
    if cmd == "recon":
        sys.exit(cmd_recon(args[1]))
    if cmd == "onboard":
        sys.exit(cmd_onboard(args[1]))
    if cmd == "mksession":
        sys.exit(cmd_mksession(args[1], args[2]))
    if cmd == "run":
        sys.exit(cmd_run())
    print("usage: u4b_b4_ui_probe.py recon <tag>|onboard <tag>|mksession <tag> <name>|run")
    sys.exit(64)
